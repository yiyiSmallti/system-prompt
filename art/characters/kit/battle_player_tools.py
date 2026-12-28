"""战斗服共用的缝纫工具：带属性的网格、按场裁切、贴着布走的带子和扣件、图集和画布。

和开衫一样，形体直接在垂手站姿里做（厘米），出口处按自己的权重反推回 T 姿、换成米。
裁切 cut() 是主力：滚边、腰带、臂带、披肩都是从大身上按一个标量场裁下来再垫高的，位置、权重和大身一模一样，怎么动都不会分家。
"""
import importlib.util
import os
import sys
from types import SimpleNamespace

import numpy as np
from PIL import Image
from scipy.ndimage import distance_transform_edt

import cardigan
from parts import Part

unit, step, arc, along, curve = cardigan.unit, cardigan.step, cardigan.arc, cardigan.along, cardigan.curve


def own(name):
    """kit 模块的私有副本：版型表写在模块顶上，要换一套纸样又不能影响别人，就各拿各的。"""
    key = "battle_player_" + name
    if key not in sys.modules:
        spec = importlib.util.spec_from_file_location(key, os.path.join(os.path.dirname(os.path.abspath(__file__)), name + ".py"))
        m = importlib.util.module_from_spec(spec)
        sys.modules[key] = m
        spec.loader.exec_module(m)
        if name == "shirt":                                # 翻领后来要从 sh.st 里拿领脚、领面的长短，战斗装借用时没带这一项：按普通学生领补上
            f, plain = m._collar, m.Style()
            m._collar = lambda sh, *a: f(sh if hasattr(sh, "st") else SimpleNamespace(**vars(sh), st=plain), *a)
    return sys.modules[key]


def swap(b):
    """左右换名：骨头和飘动链。"""
    if ":" in b:
        n, i = b.split(":")
        return (n[:-1] + ("r" if n.endswith("l") else "l") if n[-2:] in ("_l", "_r") else n) + ":" + i
    return cardigan.other(b)


class Mesh:
    """P 站姿位置，N 打光用的法线，F 面，a {属性: (n,)}，w {骨名: (n,)}；飘动链的骨写成 "链名:节号"。"""

    def __init__(self, P, N, F, a=None, w=None):
        self.P, self.F = np.asarray(P, float), [list(map(int, q)) for q in F]
        self.N = cardigan.vnormals(self.P, tris(self.F)) if N is None else unit(np.asarray(N, float))
        self.a = {k: np.broadcast_to(np.asarray(v, float), (len(self.P),)).copy() for k, v in (a or {}).items()}
        self.w = {k: np.broadcast_to(np.asarray(v, float), (len(self.P),)).copy() for k, v in (w or {}).items()}
        self.edge = np.zeros(len(self.P), bool)              # 裁出来的边

    def copy(self):
        m = Mesh(self.P.copy(), self.N.copy(), self.F, self.a, self.w)
        m.edge = self.edge.copy()
        return m

    def pick(self, ids):
        """只留 ids 这些点（顺序照给的来），面不动。"""
        g = lambda x: x[ids]
        m = Mesh(g(self.P), g(self.N), [], {k: g(v) for k, v in self.a.items()}, {k: g(v) for k, v in self.w.items()})
        m.edge = g(self.edge)
        return m

    def tidy(self):
        used = np.unique(np.concatenate([np.array(q) for q in self.F])) if self.F else np.zeros(0, int)
        at = -np.ones(len(self.P), int)
        at[used] = np.arange(len(used))
        m = self.pick(used)
        m.F = [[int(at[i]) for i in q] for q in self.F]
        return m

    def take(self, ok):
        m = self.copy()
        m.F = [q for q, k in zip(self.F, ok) if k]
        return m.tidy()

    def cut(self, s, c=0.0, tol=2e-3):
        """只留 s >= c 的部分，边上按直线插出新点。"""
        d = np.asarray(s, float) - c
        d = np.where(np.abs(d) < tol, 0, d)
        new, I, J, T, F = {}, [], [], [], []
        n = len(self.P)

        def on(i, j):
            k = (min(i, j), max(i, j))
            if k not in new:
                new[k] = n + len(I)
                I.append(k[0]), J.append(k[1]), T.append(d[k[0]] / (d[k[0]] - d[k[1]]))
            return new[k]
        for q in self.F:
            v = d[q]
            if (v >= 0).all():
                if (v > 0).any():
                    F.append(q)
                continue
            if (v <= 0).all():
                continue
            out = []
            for x, i in enumerate(q):
                j = q[(x + 1) % len(q)]
                if d[i] >= 0:
                    out.append(i)
                if d[i] * d[j] < 0:
                    out.append(on(i, j))
            if len(out) > 2:
                F.append(out)
        if I:
            I, J, T = np.array(I), np.array(J), np.array(T)
            mix = lambda x: np.concatenate([x, x[I] * (1 - T).reshape(-1, *[1] * (x.ndim - 1)) + x[J] * T.reshape(-1, *[1] * (x.ndim - 1))])
        else:
            mix = lambda x: x
        m = Mesh(mix(self.P), mix(self.N), F, {k: mix(v) for k, v in self.a.items()}, {k: mix(v) for k, v in self.w.items()})
        m.edge = np.concatenate([self.edge | (d == 0), np.ones(len(I), bool)]) if len(I) else self.edge | (d == 0)
        return m.tidy()

    def raised(self, lift, wall=True, sink=.03):
        """整片往外垫高 lift；裁出来的边接一圈侧壁落回布面。"""
        lift = np.broadcast_to(np.asarray(lift, float), (len(self.P),))
        m = self.copy()
        m.P = self.P + self.N * lift[:, None]
        if not wall:
            return m
        seen = {}
        for q in self.F:
            for x, i in enumerate(q):
                seen[(i, q[(x + 1) % len(q)])] = 1
        rim = [(i, j) for i, j in seen if (j, i) not in seen and self.edge[i] and self.edge[j]]
        if not rim:
            return m
        ids = np.unique(np.array(rim))
        at = {int(i): len(self.P) + k for k, i in enumerate(ids)}
        out = np.zeros((len(self.P), 3))
        for i, j in rim:
            o = np.cross(self.P[j] - self.P[i], self.N[i])
            out[i] += o
            out[j] += o
        out = unit(out)
        low = self.pick(ids)
        low.P, low.N = self.P[ids] - self.N[ids] * sink, unit(out[ids] + self.N[ids] * .25)
        m.N[ids] = unit(self.N[ids] + out[ids] * .55)
        m = join([m, low])
        m.F += [[j, i, at[i], at[j]] for i, j in rim]
        return m

    def moved(self, d):
        m = self.copy()
        m.P = m.P + d
        return m


def tris(F):
    return [t for q in F for t in ([q] if len(q) <= 4 else [[q[0], q[i], q[i + 1]] for i in range(1, len(q) - 1)])]


def join(ms):
    keys, bones = dict.fromkeys(k for m in ms for k in m.a), dict.fromkeys(k for m in ms for k in m.w)
    ofs = np.cumsum([0] + [len(m.P) for m in ms])
    cat = lambda f: np.concatenate([f(m) for m in ms])
    out = Mesh(cat(lambda m: m.P), cat(lambda m: m.N), [[i + int(o) for i in q] for m, o in zip(ms, ofs) for q in m.F],
               {k: cat(lambda m: m.a.get(k, np.zeros(len(m.P)))) for k in keys}, {k: cat(lambda m: m.w.get(k, np.zeros(len(m.P)))) for k in bones})
    out.edge = cat(lambda m: m.edge)
    return out


def sheet(G, a=None, w=None, close=False, flip=False, N=None):
    """(行, 列, 3) 的格子。行往上、列绕身体逆时针（从上往下看，背后 -> 左侧 -> 身前）时法线朝外；反了给 flip。"""
    m, n, _ = G.shape
    F = [[i * n + j, (i + 1) * n + j, (i + 1) * n + (j + 1) % n, i * n + (j + 1) % n] for i in range(m - 1) for j in range(n if close else n - 1)]
    if flip:
        F = [q[::-1] for q in F]
    flat = lambda d: {k: np.broadcast_to(np.asarray(v, float), (m, n)).ravel() for k, v in (d or {}).items()}
    return Mesh(G.reshape(-1, 3), None if N is None else N.reshape(-1, 3), F, flat(a), flat(w))


def lengths(G, mid=0):
    """格子的纸样坐标：横着是到第 mid 列的弧长，竖着是各列弧长的平均。"""
    a = np.concatenate([np.zeros((len(G), 1)), np.cumsum(np.linalg.norm(np.diff(G, axis=1), axis=-1), 1)], 1)
    b = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(G, axis=0), axis=-1).mean(1))])
    return a - a[:, mid:mid + 1], np.repeat(b[:, None], G.shape[1], 1)


class Ride:
    """贴着布走：给一个点，返回布面上最近（或沿射线碰到）的位置、法线、权重。"""

    def __init__(self, m):
        from mathutils.bvhtree import BVHTree
        self.m = m
        self.T = np.array([t for q in m.F for t in ([q[0], q[i], q[i + 1]] for i in range(1, len(q) - 1))])
        self.tree = BVHTree.FromPolygons(m.P.tolist(), self.T.tolist())

    def _hit(self, c, t):
        i = self.T[t]
        A, B, D = self.m.P[i]
        v0, v1, v2 = B - A, D - A, np.array(c) - A
        d00, d01, d11, d20, d21 = v0 @ v0, v0 @ v1, v1 @ v1, v2 @ v0, v2 @ v1
        q = max(d00 * d11 - d01 * d01, 1e-12)
        b, d = (d11 * d20 - d01 * d21) / q, (d00 * d21 - d01 * d20) / q
        k = np.clip([1 - b - d, b, d], 0, 1)
        k /= k.sum()
        return np.array(c), unit((self.m.N[i] * k[:, None]).sum(0)), {n: float(w[i] @ k) for n, w in self.m.w.items() if w[i].any()}

    def near(self, p):
        c, _, t, _ = self.tree.find_nearest(tuple(map(float, p)))
        return self._hit(c, t)

    def ray(self, o, d):
        c, _, t, _ = self.tree.ray_cast(tuple(map(float, o)), tuple(map(float, d)))
        return self.near(o) if c is None else self._hit(c, t)


def bag_w(ws):
    """一串 {骨: 权重} 摞成数组。"""
    keys = dict.fromkeys(k for w in ws for k in w)
    return {k: np.array([w.get(k, 0.) for w in ws]) for k in keys}


def ribbon(ride, path, width, lift=.35, thick=.22, side=None, taper=None, a0=0.):
    """贴在布面上的一条皮带。path 是一串大致的位置，width 总宽；横截面是倒了角的扁盒子。"""
    hits = [ride.near(p) for p in path]
    P, N = np.array([h[0] for h in hits]), unit(np.array([h[1] for h in hits]))
    for _ in range(2):
        N[1:-1] = unit(N[:-2] + 2 * N[1:-1] + N[2:])
    P = P + N * lift
    T = unit(np.gradient(P, axis=0))
    S = unit(np.cross(N, T)) if side is None else unit(np.broadcast_to(side, P.shape))
    w = np.broadcast_to(np.asarray(width, float), len(P)) / 2
    if taper:                                                # 带头收成尖
        w = w.copy()
        w[-1] *= taper
    c = [(-1, -thick * .9, -.75, -.25), (-1, -.03, -.55, .6), (-.86, .05, -.15, 1), (.86, .05, .15, 1), (1, -.03, .55, .6), (1, -thick * .9, .75, -.25)]
    G = np.stack([P + S * (x * w)[:, None] + N * h for x, h, _, _ in c], 1)
    M = np.stack([unit(S * p + N * q) for _, _, p, q in c], 1)
    G, M = np.concatenate([G, G[-1:] - N[-1:, None] * thick + T[-1:, None] * .06]), np.concatenate([M, unit(M[-1:] * .4 + T[-1:, None])])
    G = np.concatenate([G[:1] - N[:1, None] * thick - T[:1, None] * .06, G])
    M = np.concatenate([unit(M[:1] * .4 - T[:1, None]), M])
    L = arc(P)
    L = np.concatenate([[L[0] - .12], L, [L[-1] + .12]]) + a0
    W = bag_w([hits[0][2]] + [h[2] for h in hits] + [hits[-1][2]])
    b = np.array([-1.25, -1, -.86, .86, 1, 1.25])
    w = np.concatenate([w[:1], w, w[-1:]])
    m = sheet(G, dict(a=L[:, None], b=b[None] * w[:, None], across=b[None] * w[:, None], half=w[:, None], along=L[:, None], left=(L[-1] - L)[:, None]), {k: v[:, None] for k, v in W.items()}, N=M)
    m.spine = P, T, N, S, [h[2] for h in hits]
    return m if outward(m) else flipped(m)


def lipped(m, depth=.055):
    """给贴在布面上的窄条加一点立起来的边。除了有厚度，整身剪掉藏着的面时也靠它认：平贴在大衣上的面会被当成从里面戳出来的，
    朝旁边立着的不会，两厘米以内的邻面跟着它一起留下。"""
    side = {}
    for q in m.F:
        for x, i in enumerate(q):
            side[(i, q[(x + 1) % len(q)])] = 1
    P, N, F, at = list(m.P), list(m.N), list(map(list, m.F)), []
    for q in m.F:
        e = [(i, q[(x + 1) % len(q)]) for x, i in enumerate(q)]
        e = [(i, j) for i, j in e if (j, i) not in side]
        n = unit(np.cross(m.P[q[1]] - m.P[q[0]], m.P[q[2]] - m.P[q[0]]))
        for i, j in e:
            if np.linalg.norm(m.P[i] - m.P[j]) > .5:
                F.append([j, i, len(P)])
                P.append((m.P[i] + m.P[j]) / 2 - n * depth), N.append(m.N[i]), at.append((i, j))
    if not at:
        return m
    I, J = np.array(at).T
    mix = lambda d: {k: np.concatenate([v, (v[I] + v[J]) / 2]) for k, v in d.items()}
    return Mesh(np.array(P), np.array(N), F, mix(m.a), mix(m.w))


def apart(cloth, strips, sides=(1, -1)):
    """贴在布面上的荧光条分成两份 (露着的, 前面有布的)。整身剪掉藏着的面时按部件认里外：只要有一小片前面隔着几厘米就是同一件衣服，
    整个部件都会被当成垫在衣服底下，剪得一点不剩。所以这样的面另放一份，再立一圈边。cloth 是衬底的 Part。"""
    from mathutils.bvhtree import BVHTree
    tree = BVHTree.FromPolygons((np.asarray(cloth.v) * 100).tolist(), cloth.f)
    out = [], []
    for m in strips:
        hid = np.zeros(len(m.F), bool)
        for s in sides:
            v = unpose(m)[0] * [s, 1, 1]
            for j, f in enumerate(m.F):
                f = f[::s]
                k = unit(np.cross(v[f[1]] - v[f[0]], v[f[2]] - v[f[0]]))
                hid[j] |= any(tree.ray_cast((v[f].mean(0) + k * o).tolist(), k.tolist(), 11.)[0] is not None for o in (.07, .15, .25))
        for q, ok in zip(out, (~hid, hid)):
            if ok.any():
                q.append(m.take(ok))
    return out[0], [lipped(m) for m in out[1]]


def outward(m):
    q = [f for f in m.F if len(f) > 2]
    s = 0.
    for f in q:
        s += np.cross(m.P[f[1]] - m.P[f[0]], m.P[f[2]] - m.P[f[0]]) @ m.N[f].sum(0)
    return s > 0


def flipped(m):
    m.F = [q[::-1] for q in m.F]
    return m


def buckle(at, T, N, w, long, w8, wire=.32, prong=True):
    """方扣：圆角方框，截面是压扁的菱形；中间一根扣针。整只硬的。"""
    T = unit(T - N * (T @ N))
    S = np.cross(N, T)
    r = .22 * min(w, long)
    q = []
    for sx, sy in ((1, -1), (1, 1), (-1, 1), (-1, -1)):
        c = np.array([sx * (w / 2 - r), sy * (long / 2 - r)])
        a0 = {(1, -1): -90, (1, 1): 0, (-1, 1): 90, (-1, -1): 180}[(sx, sy)]
        for a in (a0 + 15, a0 + 75):
            q.append(c + r * np.array([np.cos(np.radians(a)), np.sin(np.radians(a))]))
    q = np.array(q)
    o = unit(q * [1 / w, 1 / long])
    ring = lambda k, h: at + (q + o * k * wire)[:, :1] * S + (q + o * k * wire)[:, 1:] * T + N * h
    n3 = lambda k, h: unit(o[:, :1] * S * k + o[:, 1:] * T * k + N * h)
    G = np.stack([ring(-.5, .0), ring(-.24, .20), ring(.26, .20), ring(.5, -.10)], 0)
    M = np.stack([n3(-1, .5), n3(-.4, 1), n3(.4, 1), n3(1, .1)], 0)
    out = [sheet(G, None, None, close=True, N=M)]
    if not outward(out[0]):
        flipped(out[0])
    if prong:
        e = np.array([[-.09, -long / 2], [.09, -long / 2], [.07, long / 2 + .1], [-.07, long / 2 + .1]])
        P = at + e[:, :1] * S + e[:, 1:] * T
        G = np.stack([P + N * .05, P + N * .24])
        p = Mesh(np.concatenate(G), np.tile(N, (8, 1)) + np.concatenate([e[:, :1] * S * 6, e[:, :1] * S * 4]), [[4, 5, 6, 7], [0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7]])
        out.append(p if outward(p) else flipped(p))
    m = join(out)
    m.w = {k: np.full(len(m.P), v) for k, v in w8.items()}
    return m


def stud(at, N, r, w8, n=10, dome=.42):
    """金属扣：一圈细边托着鼓起来的圆面。"""
    x = unit(np.cross([0, 0, 1.], N) if abs(N[2]) < .9 else np.cross([1., 0, 0], N))
    y = np.cross(N, x)
    th = np.arange(n) * 2 * np.pi / n
    d = np.cos(th)[:, None] * x + np.sin(th)[:, None] * y
    # 边是直立的，还要高出布面：道理见 lipped
    prof = ((1.0, -.04, 1.0), (1.0, .14, .8), (.80, .20, .3), (.70, .27, .9), (.36, dome * r + .18, .4)) if r > .4 else ((1.0, -.02, 1.0), (1.0, .12, .9), (.70, .18, .4))
    G = np.stack([at + d * (k * r) + N * h for k, h, _ in prof])
    M = np.stack([unit(d * s + N * (1.05 - s * .8)) for _, _, s in prof])
    m = sheet(G, None, None, close=True, N=M)
    top = Mesh([at + N * (dome * r + .20)], [N], [])
    m = join([m, top])
    o = (len(prof) - 1) * n
    m.F += [[o + (j + 1) % n, o + j, len(m.P) - 1] for j in range(n)]
    if not outward(m):
        flipped(m)
    # 顶盖的绕向单独对一下
    for i in range(len(m.F) - n, len(m.F)):
        q = m.F[i]
        if np.cross(m.P[q[1]] - m.P[q[0]], m.P[q[2]] - m.P[q[0]]) @ N < 0:
            m.F[i] = q[::-1]
    m.w = {k: np.full(len(m.P), v) for k, v in w8.items()}
    return m


# ---- 图集 --------------------------------------------------------------------------------------------
class Suit:
    """一种材质的全部布片。add 一片就登记一格纸样；左右共用一格。最后 pack 排版、part 出部件、paint 画贴图。"""

    def __init__(self, mat, size=2048, dens=30., ink=.0011, ink_color="#16151B", part=None):
        self.mat, self.size, self.dens, self.ink, self.ink_color = mat, size, dens, ink, ink_color
        self.part = part or mat
        self.items, self.cells = [], {}

    def add(self, m, chart=None, sides=(1, -1), k=1.0, ink=1.0, brush=None, **kw):
        """m.a 里要有 a、b（厘米）。chart 同名的共用一格；brush(I, A) 画这一格；k 是精细程度。sides 给 (1,) 只有左边，(-1,) 只有右边（m 照左边的写法给）。"""
        self.items.append(dict(m=m, chart=chart or f"_{len(self.items)}", sides=sides, k=k, ink=ink, brush=brush, kw=kw))
        return m

    def pack(self):
        if self.cells:
            return self
        box = {}
        for q in self.items:
            if q["brush"] is None and q["kw"].get("same"):
                continue
            u = np.stack([q["m"].a["a"], q["m"].a["b"]], 1)
            lo, hi, k = box.get(q["chart"], (np.full(2, np.inf), np.full(2, -np.inf), q["k"]))
            box[q["chart"]] = np.minimum(lo, u.min(0)), np.maximum(hi, u.max(0)), max(k, q["k"])
        order = sorted(box, key=lambda c: -max(box[c][1] - box[c][0]) * box[c][2])
        for dens in np.arange(self.dens, 4, -.25):
            sky, cells = np.zeros(self.size, int), {}
            for c in order:
                lo, hi, k = box[c]
                w, h = [int(np.ceil(v * dens * k)) + 8 for v in hi - lo]
                best = None
                for turn in (0, 1):
                    x, y = (h, w) if turn else (w, h)
                    if x > self.size or y > self.size:
                        continue
                    top = np.array([sky[i:i + x].max() for i in range(0, self.size - x + 1, 8)])
                    i = int(np.argmin(top))
                    if top[i] + y <= self.size and (best is None or top[i] + y < best[0]):
                        best = top[i] + y, i * 8, int(top[i]), bool(turn), x, y
                if best is None:
                    break
                _, x, y, turn, a, b = best
                sky[x:x + a] = y + b
                cells[c] = cardigan.Cell(lo, (w, h), dens * k, x, y, turn)
            else:
                self.cells = cells
                return self
        raise ValueError(self.mat + " 的布片塞不进一张图")

    def parts(self, springs=None, **kw):
        """拼成一个 Part。springs: {链名: dict(parent, points(米), feel)}（左边的，右边自动镜像）。"""
        self.pack()
        V, N, F, U, K, W, n = [], [], [], [], [], [], 0
        for q in self.items:
            m = q["m"]
            uv = self.cells[q["chart"]].px(np.stack([m.a["a"], m.a["b"]], 1)) / self.size
            uv[:, 1] = 1 - uv[:, 1]
            v, nn = unpose(m)
            for s in q["sides"]:
                V.append(v * [s, 1, 1] * .01), N.append(nn * [s, 1, 1]), U.append(uv)
                F += [[i + n for i in (f if s > 0 else f[::-1])] for f in m.F]
                W.append((n, {k if s > 0 else swap(k): x for k, x in m.w.items()}))
                K.append(np.full(len(v), q["ink"]) * m.a.get("thin", 1.))
                n += len(v)
        bones = {}
        for o, w in W:
            for k, x in w.items():
                bones.setdefault(k, np.zeros(n))[o:o + len(x)] += x
        ch = []
        for name, c in (springs or {}).items():
            for s in ((1, -1) if name.endswith("_l") else (1,)):
                nm = name if s > 0 else name[:-1] + "r"
                w = {int(k.split(":")[1]): x for k, x in bones.items() if ":" in k and k.split(":")[0] == nm}
                if w:
                    ch.append(dict(name=nm, parent=c["parent"] if s > 0 else cardigan.other(c["parent"]), points=[tuple(np.array(p) * [s, 1, 1]) for p in c["points"]], w=w, feel=c.get("feel")))
        return Part(self.part, np.concatenate(V), F, self.mat, np.concatenate(U), ink=self.ink, ink_color=self.ink_color, bones={k: x for k, x in bones.items() if ":" not in k},
                    springs=ch, normals=np.concatenate(N), thin=np.concatenate(K), **kw)

    def paint(self, path, colors):
        """colors 是默认配色；每格的 brush(I, A) 往画布上画，返回值可以是换一套配色的字典，或者一张画好的图。"""
        self.pack()
        T = self.size
        atlas = np.empty((T, T, 3), np.float32)
        atlas[:] = rgb(colors["main"])
        done = set()
        for q in self.items:
            c = q["chart"]
            if c in done or q["brush"] is None:
                continue
            done.add(c)
            cell, ms = self.cells[c], [p["m"] for p in self.items if p["chart"] == c and p["brush"] is q["brush"] or p is q]
            m = join(ms) if len(ms) > 1 else ms[0]
            w, h = cell.size
            keys = [k for k in m.a if k not in ("a", "b")]
            tri = np.array([[f[0], f[i], f[i + 1]] for f in m.F for i in range(1, len(f) - 1)])
            uv = np.stack([m.a["a"], m.a["b"]], 1)
            px = np.stack([(uv[:, 0] - cell.lo[0]) * cell.k + 4, h - (uv[:, 1] - cell.lo[1]) * cell.k - 4], -1)
            A, hit = cardigan.raster(px, tri, np.concatenate([m.P, m.N, *[m.a[k][:, None] for k in keys]], 1), w, h)
            if hit.any() and not hit.all():                   # 布边以外照最近的布画，缩小时不漏底
                i = distance_transform_edt(~hit, return_distances=False, return_indices=True)
                A = A[i[0], i[1]]
            x, y = np.meshgrid(np.arange(w) + .5, np.arange(h) + .5)
            I = cardigan.Ink(cell.lo[0] + (x - 4) / cell.k, cell.lo[1] + (h - y - 4) / cell.k, cell.k)
            at = {k: A[..., 6 + i].astype(float) for i, k in enumerate(keys)}
            at.update(a=I.a, b=I.b, x=A[..., 0].astype(float), y=A[..., 1].astype(float), z=A[..., 2].astype(float), n=A[..., 3:6])
            r = q["brush"](I, at, **{k: v for k, v in q["kw"].items() if k != "same"})
            if isinstance(r, np.ndarray):
                col = r
            else:
                cs = {**colors, **(r or {})}
                col = I.color({k: rgb(v) if isinstance(v, str) else v for k, v in cs.items()})
                for mask, tint in getattr(I, "tints", ()):
                    col = col + (rgb(tint) - col) * np.clip(mask, 0, 1)[..., None]
            if cell.turn:
                col = np.rot90(col, -1)
            atlas[cell.y:cell.y + col.shape[0], cell.x:cell.x + col.shape[1]] = col
        Image.fromarray((np.clip(atlas, 0, 1) * 255 + .5).astype("uint8"), "RGB").save(path)
        return path


rgb = cardigan.rgb


def tint(I, mask, color):
    """在画好的布上再盖一层别的颜色（荧光映在布上的那圈光）。"""
    I.__dict__.setdefault("tints", []).append((mask, color))


def unpose(m):
    """站姿倒回 T 姿：(位置, 法线)。链骨挂在胯上，站姿里不动。"""
    keys = [k for k, x in m.w.items() if k in cardigan._S and x.any()]
    if not keys:
        return m.P, m.N
    tot = np.maximum(sum(m.w.values()), 1e-9)
    M = np.tile(np.eye(4), (len(m.P), 1, 1))
    for k in keys:
        M += (m.w[k] / tot)[:, None, None] * (cardigan._S[k] - np.eye(4))
    v = np.linalg.solve(M, np.concatenate([m.P, np.ones((len(m.P), 1))], 1)[..., None])[:, :3, 0]
    return v, unit(np.linalg.solve(M[:, :3, :3], m.N[..., None])[..., 0])


def few(w, k=4):
    """每个顶点最多留 k 根骨。"""
    keys = list(w)
    W = np.stack([w[b] for b in keys], 1)
    np.put_along_axis(W, np.argsort(-W, 1)[:, k:], 0, 1)
    W[W < .01] = 0
    W /= np.maximum(W.sum(1, keepdims=True), 1e-9)
    return {b: W[:, i] for i, b in enumerate(keys) if W[:, i].any()}


# ---- 画 ----------------------------------------------------------------------------------------------
def slash(I, X, Y, nodes, hard=0, soft=1., lit=.28, line=0., tone=1.):
    """一片形状利落的折影。nodes 每行 (x, y, 齐边宽, 软边宽, 影)；hard 是齐边在走向的哪侧，0 两边都软。X、Y 和 nodes 同一套坐标（厘米）。"""
    q = np.array(nodes, float)
    n = max(int(arc(q[:, :2])[-1] / .25), 12)
    p, e = curve(q[:, :2], n, q[:, 2:])
    r = e[:, :2].max() * 1.15 + .8
    near = np.nonzero(((X > p[:, 0].min() - r) & (X < p[:, 0].max() + r) & (Y > p[:, 1].min() - r) & (Y < p[:, 1].max() + r)).ravel())[0]
    if not len(near):
        return
    p, z = np.concatenate([p, np.zeros((n, 1))], 1), np.tile([0, 0, 1.0], (n, 1))
    T = unit(np.gradient(p, axis=0))
    e = np.concatenate([e[:, :2], e[:, 2:] * 0, e[:, 2:]], 1)
    ok, d, e = cardigan.across((p, z, T, np.cross(z, T) * (hard or 1), e), np.stack([X.ravel()[near], Y.ravel()[near], 0 * near], -1), reach=r)
    i, aa = near[ok], I.aa
    wa, wb, _, t = e.T
    fall = lambda d, w, s: 1 - step(d, w * (1 - .95 * s) - aa, w * (1 + .08 * s) + aa)
    m = t * tone * np.where(d > 0, fall(d, wa, 0 if hard else 1), fall(-d, wb, soft)) * step(np.maximum(wa, wb), .02, .10)
    dark, up, ink = [np.zeros(X.size, np.float32) for _ in range(3)]
    dark[i] = m
    if hard:
        up[i] = t * tone * step(d, wa, wa + .1) * np.exp(-((d - wa) / .45) ** 2) * step(wa + wb, .2, 1.2)
        ink[i] = line * step(t, .3, .9) * cardigan.bump(d - wa + .02, .05, aa)
    I.cover(dark.reshape(X.shape)), I.add(lit, (up * (1 - dark)).reshape(X.shape))
    if line:
        I.ink = np.maximum(I.ink, ink.reshape(X.shape))


def seam(I, d, k=.8, stitch=0.):
    """一条拼缝：细暗线、一侧亮边；stitch 给了就在旁边那么远再压一道明线。"""
    I.sew(d, k)
    I.add(.50 * k, step(d, .12, .2) * np.exp(-np.clip(d - .15, 0, 9) / .45))
    if stitch:
        I.draw(np.where(d > 0, d - stitch, 9), .035, .5)


def patches(I, X, Y, seed=1, n=9, k=.10, size=(7, 16)):
    """大面上几片利落的浅色斜光和深色斜影，平涂的布才不空。"""
    g = np.random.default_rng(seed)
    x0, x1, y0, y1 = X.min(), X.max(), Y.min(), Y.max()
    for i in range(n):
        c = g.uniform([x0, y0], [x1, y1])
        a = np.radians(g.normal(78, 16) * g.choice([-1, 1]))
        L, w = g.uniform(*size), g.uniform(1.0, 2.6)
        u = (X - c[0]) * np.cos(a) + (Y - c[1]) * np.sin(a)
        v = -(X - c[0]) * np.sin(a) + (Y - c[1]) * np.cos(a)
        t = np.clip(1 - np.abs(u) / L * 2, 0, None)
        m = step(w * t ** .7 - np.abs(v + .10 * u), -.05, .12) * (t > 0)
        if i % 3:
            I.add(k * 2.2, m)
        else:
            I.cover(k * 1.6 * m)
