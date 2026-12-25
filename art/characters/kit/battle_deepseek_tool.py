"""DeepSeek 战斗装的缝纫工具：图集和画笔、曲面、带厚度的布片、荷叶边、蝴蝶结、金属件。

内部一律用厘米，出部件时换成米。网格的约定：行从上往下，列从外面看是从左往右，这样法线朝外。
左半边做完用 Piece.mirror() 翻出右半边，贴图共用，权重和飘动链左右互换。
"""
from dataclasses import dataclass

import numpy as np
from PIL import Image, ImageDraw
from scipy.interpolate import CubicSpline
from scipy.ndimage import map_coordinates

import mesh
import parts as PT

# ---- 小工具 ------------------------------------------------------------------------------------------


def rgb(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], np.float32) / 255


def ramp(x, a, b):
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def mix(a, b, t):
    return a + (b - a) * t


def bell(x, c, w):
    return np.exp(-((np.asarray(x, float) - c) / w) ** 2)


def unit(v):
    v = np.asarray(v, float)
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


def arc(p):
    p = np.asarray(p, float)
    return np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])


def smooth(pts, n):
    """过点的光滑曲线，等弧长 n 点。"""
    return mesh.catmull(np.asarray(pts, float), n)


def along(p, s):
    """折线上按弧长比例取点。"""
    L = arc(p)
    s = np.asarray(s, float) * L[-1]
    return np.stack([np.interp(s, L, p[:, i]) for i in range(p.shape[1])], -1)


# ---- 权重：全部零件共用一张列表，最后再拆成身体的骨和飘动链 --------------------------------------------------------
BONES = ["Hips", "Spine", "Spine1", "Spine2", "Neck", "Head"] + [s + b for s in ("Left", "Right") for b in
         ("Shoulder", "Arm", "ForeArm", "Hand", "UpLeg", "Leg", "Foot", "ToeBase")]
HANGS = [("cape_b", 2), ("cape_l", 2), ("cape_r", 2), ("bow_neck_l", 2), ("bow_neck_r", 2), ("bow_head_l", 2), ("bow_head_r", 2)]
COLS = BONES + [f"skirt{j:02d}:{i}" for j in range(12) for i in range(3)] + [f"{n}:{i}" for n, k in HANGS for i in range(k)]
AT = {k: i for i, k in enumerate(COLS)}


def swap(k):
    if k.startswith("Left"):
        return "Right" + k[4:]
    if k.startswith("Right"):
        return "Left" + k[5:]
    if k.startswith("skirt"):
        return f"skirt{(12 - int(k[5:7])) % 12:02d}" + k[7:]
    n, *i = k.split(":")
    if n.endswith(("_l", "_r")):
        n = n[:-1] + ("r" if n[-1] == "l" else "l")
    return ":".join([n, *i])


SWAP = np.array([AT[swap(k)] for k in COLS])


def weigh(n, **w):
    W = np.zeros((n, len(COLS)))
    for k, a in w.items():
        W[:, AT[k]] = a
    return W


def top4(W):
    W = np.array(W, float)
    k = np.argsort(-W, axis=1)[:, 4:]
    np.put_along_axis(W, k, 0, axis=1)
    W[W < .012] = 0
    return W / np.maximum(W.sum(1, keepdims=True), 1e-9)


# ---- 图集 --------------------------------------------------------------------------------------------
class Cell:
    """图上一块：宽 w、高 h（自己的单位），一个单位 kx、ky 像素，paint(ink) 来画。"""

    def __init__(self, w, h, kx, paint, ky=None):
        self.w, self.h, self.kx, self.ky, self.paint = w, h, kx, ky or kx, paint
        self.at = None


class Atlas:
    GAP = 5

    def __init__(self, size):
        self.size, self.cells = size, {}

    def cell(self, name, w, h, k, paint, ky=None):
        self.cells[name] = Cell(w, h, k, paint, ky)

    def pack(self):
        """高的先放，一层层码；放不下就整体缩小。"""
        z = 1.0
        while True:
            x = y = row = 0
            for c in sorted(self.cells.values(), key=lambda c: -c.h * c.ky):
                w, h = int(np.ceil(c.w * c.kx * z)) + 2 * self.GAP, int(np.ceil(c.h * c.ky * z)) + 2 * self.GAP
                if x + w > self.size:
                    x, y, row = 0, y + row, 0
                c.at, c.px = (x, y), (w, h)
                x, row = x + w, max(row, h)
                if x > self.size:
                    y = 9e9
            if y + row <= self.size:
                break
            z *= .97
        self.z = z
        return self

    def uv(self, name, a, b):
        c = self.cells[name]
        x = c.at[0] + self.GAP + np.clip(a, -.0, c.w) * c.kx * self.z
        y = c.at[1] + self.GAP + np.clip(b, -.0, c.h) * c.ky * self.z
        return np.stack([x / self.size, 1 - y / self.size], -1)

    def save(self, path, ss=3):
        img = np.full((self.size, self.size, 3), 128, np.uint8)
        for c in self.cells.values():
            k = Ink(c, self.z, self.GAP, ss)
            c.paint(k)
            im = Image.fromarray((np.clip(k.col, 0, 1) * 255 + .5).astype(np.uint8)).resize(c.px, Image.LANCZOS)
            x, y = c.at
            img[y:y + c.px[1], x:x + c.px[0]] = np.asarray(im)
        Image.fromarray(img).save(path)
        return path


class Ink:
    """一块格子上的画笔。坐标是格子自己的单位，a 往右、b 往下。"""

    def __init__(self, c, z, gap, ss):
        self.kx, self.ky, self.o, self.w, self.h = c.kx * z * ss, c.ky * z * ss, gap * ss, c.w, c.h
        W, H = c.px[0] * ss, c.px[1] * ss
        self.col = np.zeros((H, W, 3), np.float32)
        y, x = np.mgrid[0:H, 0:W].astype(np.float32)
        self.A, self.B = (x + .5 - self.o) / self.kx, (y + .5 - self.o) / self.ky
        self.A, self.B = np.clip(self.A, 0, c.w), np.clip(self.B, 0, c.h)

    def fill(self, c):
        self.col[:] = rgb(c)
        return self

    def lay(self, c, m):
        c = rgb(c) if isinstance(c, str) else np.asarray(c, np.float32)
        self.col += (c - self.col) * np.clip(m, 0, 1)[..., None].astype(np.float32)

    def poly(self, pts, c, a=1.0):
        P = np.asarray(pts, float) * [self.kx, self.ky] + self.o
        lo = np.maximum(np.floor(P.min(0)).astype(int) - 1, 0)
        hi = np.minimum(np.ceil(P.max(0)).astype(int) + 2, [self.col.shape[1], self.col.shape[0]])
        if (hi <= lo).any():
            return
        m = Image.new("L", tuple(int(q) for q in hi - lo))
        ImageDraw.Draw(m).polygon([tuple(q) for q in (P - lo)], fill=255)
        s = np.s_[lo[1]:hi[1], lo[0]:hi[0]]
        c = rgb(c) if isinstance(c, str) else c
        self.col[s] += (c - self.col[s]) * (np.asarray(m, np.float32)[..., None] / 255 * a)

    def stroke(self, pts, w, c, a=1.0, ends=(.35, .5), curve=True):
        """一笔：w 是最宽处的宽度，两头按 ends 的比例收尖；ends=(0, 0) 是等宽的线。"""
        P = np.asarray(pts, float)
        if curve and len(P) > 2:
            P = smooth(P, 40)
        else:
            P = along(P, np.linspace(0, 1, 24))
        t = np.linspace(0, 1, len(P))
        k = np.ones(len(P))
        if ends[0]:
            k = np.minimum(k, np.clip(t / ends[0], 0, 1) ** .75)
        if ends[1]:
            k = np.minimum(k, np.clip((1 - t) / ends[1], 0, 1) ** .75)
        d = unit(np.gradient(P, axis=0))
        n = np.stack([-d[:, 1], d[:, 0]], -1) * (w * k / 2 + 1e-4)[:, None]
        self.poly(np.concatenate([P + n, (P - n)[::-1]]), c, a)

    def line(self, pts, w, c, a=1.0, curve=False):
        self.stroke(pts, w, c, a, (0, 0), curve)

    def disc(self, p, r, c, a=1.0, n=20):
        t = np.linspace(0, 2 * np.pi, n + 1)[:-1]
        r = np.broadcast_to(r, 2)
        self.poly(np.stack([p[0] + r[0] * np.cos(t), p[1] + r[1] * np.sin(t)], -1), c, a)

    def stitch(self, pts, w, c, a=1.0, on=.26, off=.16):
        P = np.asarray(pts, float)
        L = arc(P)
        for s in np.arange(0, L[-1] - on, on + off):
            q = along(P, np.array([s, s + on]) / L[-1])
            self.line(q, w, c, a)

    def twill(self, a=.012, p=.22):
        self.col *= (1 + a * np.sin((self.A + self.B) * 2 * np.pi / p))[..., None].astype(np.float32)


# ---- 网格件 -------------------------------------------------------------------------------------------
def grid_faces(m, n, o=0, back=False):
    f = [[o + i * n + j, o + (i + 1) * n + j, o + (i + 1) * n + j + 1, o + i * n + j + 1] for i in range(m - 1) for j in range(n - 1)]
    return [q[::-1] for q in f] if back else f


def grid_normals(G, close=False, sym=(0, 0)):
    """sym: 左、右边缘落在身体正中（x=0），等着和镜像的那半拼上：法线照拼好的样子算，厚度才不会在中缝错开。"""
    G = np.asarray(G, float)
    if any(sym):
        M = G * [-1, 1, 1]
        H = np.concatenate([M[:, 1:2]] * bool(sym[0]) + [G] + [M[:, -2:-1]] * bool(sym[1]), 1)
        dc = np.gradient(H, axis=1)[:, int(bool(sym[0])):][:, :G.shape[1]]
    elif close:
        H = np.concatenate([G[:, -2:-1], G, G[:, 1:2]], 1)
        dc = np.gradient(H, axis=1)[:, 1:-1]
    else:
        dc = np.gradient(G, axis=1)
    return unit(np.cross(np.gradient(G, axis=0), dc))


class Piece:
    """一个部件：一堆小片攒在一起，同一张图集、同一种描边。"""

    def __init__(self, name, atlas, mat, ink=.0010, color="#14142B"):
        self.name, self.atlas, self.mat, self.ink, self.color = name, atlas, mat, ink, color
        self.V, self.F, self.U, self.W, self.T, self.n = [], [], [], [], [], 0

    def add(self, v, f, cell, a, b, W, thin=1.0):
        v = np.asarray(v, float).reshape(-1, 3)
        n = len(v)
        W = np.asarray(W, float)
        self.V.append(v), self.F.extend([[int(i) + self.n for i in q] for q in f])
        self.U.append((cell, np.broadcast_to(a, n).astype(float).copy(), np.broadcast_to(b, n).astype(float).copy()))
        self.W.append(np.broadcast_to(W, (n, W.shape[-1])).copy()), self.T.append(np.broadcast_to(thin, n).astype(float).copy())
        self.n += n
        return self.n - n

    def mark(self):
        return len(self.V), len(self.F), self.n

    def mirror(self, since=(0, 0, 0)):
        i, j, n0 = since
        V, F, U, W, T = self.V[i:], self.F[j:], self.U[i:], self.W[i:], self.T[i:]
        shift = self.n - n0
        self.F += [[k + shift for k in q[::-1]] for q in F]
        for v, u, w, t in zip(V, U, W, T):
            self.V.append(v * [-1, 1, 1]), self.U.append(u), self.W.append(w[:, SWAP]), self.T.append(t)
            self.n += len(v)

    def unpose(self, M):
        """站着的样子按权重倒回 T 姿。M: {骨名: 4×4（厘米）}，没写的骨不动。"""
        T = np.stack([M.get(k, np.eye(4)) for k in COLS])
        for i, (v, w) in enumerate(zip(self.V, self.W)):
            w = self.W[i] = top4(w)
            A = np.einsum("nb,bij->nij", w, T)
            self.V[i] = np.linalg.solve(A[:, :3, :3], (v - A[:, :3, 3])[..., None])[..., 0]

    def part(self, chains):
        """chains: {链名: {"parent", "points", "feel"}}。"""
        v, W = np.concatenate(self.V) * .01, top4(np.concatenate(self.W))
        uv = np.concatenate([self.atlas.uv(*u) for u in self.U])
        nb = len(BONES)
        bones = {k: W[:, i] for i, k in enumerate(BONES) if W[:, i].max() > 0}
        sp = []
        for n in dict.fromkeys(k.split(":")[0] for k, c in zip(COLS[nb:], W[:, nb:].T) if c.max() > 0):
            c = chains[n]
            k = len(c["points"]) - 1
            sp.append(dict(name=n, parent=c["parent"], points=c["points"], feel=c.get("feel"), w={i: W[:, AT[f"{n}:{i}"]] for i in range(k)}))
        T = np.concatenate(self.T)
        return PT.Part(self.name, v, self.F, self.mat, uv, self.ink, self.color, bones=bones, springs=sp, thin=None if (T == 1).all() else T)

    # ---- 布片 ----------------------------------------------------------------------------------------
    def sheet(self, G, W, cell, A, B, back=None, th=.12, close=False, rims=(1, 1, 1, 1), N=None, thin=1.0, puff=.5, deep=None, sym=(0, 0)):
        """一张带厚度的布：G (行, 列, 3)，A、B 是贴图坐标；back = (格子, A, B) 是里子，不给就和面子一样。
        rims 是上、下、左、右四边要不要包边；包边中间鼓出 puff 倍厚度，描边在边上才不断。deep: 里子离面子多远。"""
        G = np.asarray(G, float)
        m, n = G.shape[:2]
        N = grid_normals(G, close, sym) if N is None else N
        A, B = (np.broadcast_to(x, (m, n)) for x in (A, B))
        W = np.array(np.broadcast_to(W, (m, n, W.shape[-1])))
        for on, j in zip(sym, (0, -1)):
            if on:
                W[:, j] = (W[:, j] + W[:, j][:, SWAP]) / 2
        thin = np.broadcast_to(thin, (m, n))
        bc, bA, bB = back or (cell, A, B)
        bA, bB = (np.broadcast_to(x, (m, n)) for x in (bA, bB))
        lift = np.broadcast_to(th / 2 if np.isscalar(th) else np.asarray(th) / 2, (m, n))[..., None]
        low = lift if deep is None else np.broadcast_to(deep, (m, n))[..., None]
        O, I = G + N * lift, G - N * low
        self.add(O, grid_faces(m, n), cell, A.ravel(), B.ravel(), W.reshape(m * n, -1), thin.ravel())
        self.add(I, grid_faces(m, n, back=True), bc, bA.ravel(), bB.ravel(), W.reshape(m * n, -1), 0)
        out = np.zeros_like(G)
        if rims[0]:
            out[0] += unit(G[0] - G[1])
        if rims[1]:
            out[-1] += unit(G[-1] - G[-2])
        if rims[2]:
            out[:, 0] += unit(G[:, 0] - G[:, 1])
        if rims[3]:
            out[:, -1] += unit(G[:, -1] - G[:, -2])
        M = (O + I) / 2 + out * (lift + low) * puff
        ix = np.arange(m * n).reshape(m, n)
        for on, path in zip(rims, (ix[0, ::-1], ix[-1], ix[:, 0], ix[::-1, -1])):
            if not on:
                continue
            k = len(path)
            g = lambda X: X.reshape(m * n, -1)[path]
            P = np.concatenate([g(O), g(M), g(I)])
            F = []
            for i in range(k - 1):
                F += [[i + 1, i, k + i, k + i + 1], [k + i + 1, k + i, 2 * k + i, 2 * k + i + 1]] if puff else [[i + 1, i, k + i, k + i + 1]]
            if not puff:                                                         # 小荷叶边：薄，包边一道就够
                P = np.concatenate([g(O), g(I)])
                a, b, t = A.ravel()[path], B.ravel()[path], thin.ravel()[path]
                self.add(P, F, cell, np.tile(a, 2), np.tile(b, 2), np.tile(g(W), (2, 1)), np.concatenate([t, t * 0]))
                continue
            a, b, t = A.ravel()[path], B.ravel()[path], thin.ravel()[path]
            self.add(P, F, cell, np.tile(a, 3), np.tile(b, 3), np.tile(g(W), (3, 1)), np.concatenate([t, t, t * 0]))
        return O

    def ruffle(self, place, weights, cell, folds, amp, rows=(0, .35, .7, 1), cols=6, omega=.30, th=.09, seed=1, close=False, per=8,
               wild=.22, back=None, hem=0.0, inner=True, thin=1.0, top=True, dip=0.0, puff=0, fade=None):
        """荷叶边。place(s, r) 给出还没起褶的光滑面上的 (点, 法线)，s 是 0–1 沿缝线，r 是 0–1 离缝线；amp(r) 是褶子多高（厘米）。
        褶峰左右撑圆、褶腰收窄（omega），下摆从正下方看是一串 S。贴图格子横着是 per 道褶、竖着 0–1；首尾相接（close）时 folds 要是 per 的整数倍。"""
        n = folds * cols + 1
        x = np.linspace(0, folds, n)
        g = np.random.default_rng(seed)
        j1, j2, j3 = (np.interp(x, np.arange(folds + 1), np.append(q[:-1], q[0]) if close else q) for q in g.uniform(-1, 1, (3, folds + 1)))
        x0 = x + 1 / (2 * cols) * (cols % 4 != 0)                                 # 采样点正好落在褶峰和褶谷上
        ph = x0 + wild * .6 * j1 * np.sin(np.pi * x / per) ** 2
        wave, side = np.sin(2 * np.pi * ph) * (1 + wild * j2), np.sin(4 * np.pi * ph)
        if fade is not None:                                                     # 两头的褶子收小
            k = fade(x / folds)
            wave, side = wave * k, side * k
        G, Pn = [], []
        for r in rows:
            P, N = place(x / folds, r)
            T = unit(np.gradient(P, axis=0))
            a = amp(r)
            if close:
                T[0] = T[-1] = unit(T[0] + T[-1])
            D = np.zeros(3)
            G.append(P + N * (a * wave)[:, None] - T * (a * omega * side)[:, None]), Pn.append(P)
        G, Pn = np.array(G), np.array(Pn)
        if hem:                                                                  # 各道褶长短不一
            k = np.array([ramp(r, .3, 1) for r in rows])[:, None, None]
            G = G + unit(G[-1] - G[0]) * k * (hem * j3)[None, :, None]
        if dip:                                                                  # 往外拱的褶压得低，陷进去的褶缩得高：下沿是一串波浪
            G = G + unit(Pn[-1] - Pn[0]) * np.array([amp(r) for r in rows])[:, None, None] * (dip * wave)[None, :, None]
        W = np.array([weights(P) for P in Pn])
        N = grid_normals(G, close)
        R = np.asarray(rows, float)[:, None]
        for s in range(0, folds, per):
            e = min(s + per, folds)
            q = slice(s * cols, e * cols + 1)
            A = np.clip(ph[q] - s, 0, per)
            c = dict(puff=puff, rims=(top, 1, s == 0 and not close, e == folds and not close), N=N[:, q], th=th, thin=thin)
            if inner:
                self.sheet(G[:, q], W[:, q], cell, A[None], R, back=back and (back, A[None], R), **c)
            else:
                m, k = len(rows), e * cols + 1 - s * cols
                self.add(G[:, q].reshape(-1, 3), grid_faces(m, k), cell, np.tile(A, m), np.repeat(R[:, 0], k), W[:, q].reshape(m * k, -1), thin)
        return G

    def braid(self, P, N, W, width, cell, b=(0, 1), h=.10, kx=1.0, ends=(1, 1), close=False, bury=.05, thin=.6):
        """贴在布面上的一条窄带（金边、皮带、织带）：P 中线、N 朝外，横截面是带倒角的扁台子。"""
        P, N = np.asarray(P, float), unit(N)
        T = np.gradient(P, axis=0)
        if close:
            T[0] = T[-1] = T[0] + T[-1]
        mid = [j for j, on in zip((0, -1), ends) if not on and not close and abs(P[j, 0]) < 1e-6]      # 停在身体正中、等着和镜像那半拼上
        for j in mid:
            T[j] = [T[j, 0], 0, 0]
        S = unit(np.cross(N, unit(T)))
        w = np.broadcast_to(width, len(P))[:, None] / 2
        c = min(.35, h / float(np.mean(w)) * .8)
        prof = [(-1, -bury), (-1, h * .55), (-(1 - c), h), (1 - c, h), (1, h * .55), (1, -bury)]
        G = np.array([P + S * w * a + N * q for a, q in prof])                      # 行：从一侧到另一侧
        G[:, mid, 0] = 0
        L = arc(P) * kx
        bb = np.array([0, .04, .12, .88, .96, 1.0]) * (b[1] - b[0]) + b[0]
        m, n = len(prof), len(P)
        W = np.broadcast_to(W, (n, W.shape[-1]))
        nn = grid_normals(G, close)
        k = np.sign((nn[2:4] * N).sum()) < 0
        o = self.add(G, grid_faces(m, n, back=k), cell, np.tile(L, m), np.repeat(bb, n), np.tile(W, (m, 1)), thin)
        if not close:
            for j, on in ((0, ends[0]), (n - 1, ends[1])):
                if on:
                    q = [o + i * n + j for i in range(m)]
                    q = q if (j == 0) else q[::-1]
                    f = [[q[0], q[1], q[4], q[5]][::-1], [q[1], q[2], q[3], q[4]][::-1]]
                    self.F += [x[::-1] for x in f] if k else f
        return G

    def tube(self, P, r, W, cell, a=(0, 1), b=.5, sides=5, close=False, thin=.5):
        """细管子：链子、滚边。r 可以逐点给。"""
        P = np.asarray(P, float)
        T = np.gradient(P, axis=0)
        if close:
            T[0] = T[-1] = T[0] + T[-1]
        T = unit(T)
        up = np.zeros_like(P)
        u = np.cross(T[0], [0.31, .2, .93])
        for i, t in enumerate(T):
            u = unit(u - t * (u @ t))
            up[i] = u
        S = np.cross(T, up)
        th = np.linspace(0, 2 * np.pi, sides + 1)
        r = np.broadcast_to(r, len(P))[:, None]
        G = np.array([P + (up * np.cos(t) + S * np.sin(t)) * r for t in th])
        if close:
            G[:, -1] = G[:, 0]
        G[-1] = G[0]
        n = len(P)
        W = np.broadcast_to(W, (n, W.shape[-1]))
        A = np.repeat(mix(a[0], a[1], np.abs(np.linspace(-1, 1, sides + 1))), n)
        o = self.add(G, grid_faces(sides + 1, n), cell, b, A, np.tile(W, (sides + 1, 1)), thin)
        if not close:
            self.F += [[o + i * n for i in range(sides)][::-1], [o + i * n + n - 1 for i in range(sides)]]

    # ---- 蝴蝶结 ---------------------------------------------------------------------------------------
    def bow(self, at, W, loop, tails=(), knot=(1.6, 1.6, .9), cells=("loop", "tail", "knot"), wt=None, th=.10, tilt=.12, pinch=.35, sides=(1, -1), rows=7, steps=13, sweep=0.0, droop=0.0):
        """at = (原点, 右, 上, 外) 四个向量。loop = (长, 半高, 往外鼓多少)；tails = [(中线上的点（右, 上, 外）, 宽窄两头, 剪口斜多少)]，
        wt(点) 给垂带自己的权重。每只耳朵是一根绕回来的丝带，正反都看得见。"""
        O, R, U, D = (np.asarray(x, float) for x in at)
        put = lambda q: O + q[..., :1] * R + q[..., 1:2] * U + q[..., 2:3] * D
        L, H, deep = loop
        for s in sides:
            p, q = np.meshgrid(np.linspace(0, 1, steps), np.linspace(1, -1, rows))
            k = np.sin(np.pi * p)
            hh = mix(knot[1] * .36, H, ramp(k, .0, .80) ** .9) * (1 + .05 * np.sin(3 * np.pi * p))
            x = L * k ** .82 * (1 - .17 * (1 - q ** 2) * k ** 2)
            z = deep * (np.cos(np.pi * p) * (.45 + .75 * np.sin(np.pi * p) + .55 * (1 - q ** 2) * k)) + pinch * np.cos(q * np.pi * 1.5) * np.exp(-x / (.32 * L)) * np.cos(np.pi * p)
            y = hh * q + tilt * x * (1 + .2 * np.cos(np.pi * p)) - droop * H * (x / L) ** 2 - .10 * deep * np.cos(np.pi * p)
            G = put(np.stack([x * s + s * knot[0] * .15, y, z + .15 + sweep * x ** 1.4 / L ** .4], -1))     # sweep：耳朵尖往外翘多少
            if s < 0:
                G = G[:, ::-1]
            l = L * 2.3 * p
            self.sheet(G, W, cells[0], (l if s > 0 else l[:, ::-1]), (q * -.5 + .5) * 2 * H, th=th, rims=(1, 1, 1, 1), puff=.35)
        for pts, wide, cut in tails:
            C = smooth(pts, 9)
            t = np.linspace(0, 1, 9)
            q = np.linspace(-1, 1, 6)
            d = unit(np.gradient(C, axis=0))
            side = unit(np.cross([0, 0, 1.], d))
            side = side * np.sign(side[:, :1] + 1e-9)
            w = mix(wide[0], wide[1], t ** .9)[:, None, None] / 2
            G = C[:, None] + side[:, None] * q[None, :, None] * w
            G[..., 2] += .16 * np.sin(q * np.pi * 1.4 + 1)[None] * ramp(t, 0, .5)[:, None] * min(1, wide[1] / 3)
            G = G + d[-1] * (cut * q)[None, :, None] * ramp(t, .55, 1)[:, None, None]
            G = put(G)
            Wt = W if wt is None else wt(G.reshape(-1, 3), np.repeat(t, 6), pts[-1][0]).reshape(9, 6, -1)
            ln = arc(C)[-1]
            self.sheet(G, Wt, cells[1], (q[None] * .5 + .5) * 1.0, t[:, None], th=th, rims=(1, 1, 1, 1))
        a = np.linspace(0, 2 * np.pi, 13)
        v = np.linspace(1, -1, 6)
        w = np.array([.62, .94, 1.0, 1.0, .94, .62])
        kx, ky, kz = knot
        se = lambda c, e: np.sign(c) * np.abs(c) ** e
        G = np.stack([np.stack([se(np.sin(a), .75) * kx / 2 * k, np.full(13, y * ky / 2), .25 + (np.cos(a)) * kz * k], -1) for y, k in zip(v, w)])
        o = self.add(put(G), grid_faces(6, 13), cells[2], np.tile(a / (2 * np.pi), 6), np.repeat((1 - v) / 2, 13), W, .8)
        self.F += [[o + i for i in range(12)], [o + 5 * 13 + i for i in range(12)][::-1]]

    # ---- 硬件 ---------------------------------------------------------------------------------------
    def dome(self, at, line, W, cell, prof=((1, 0), (1, .5), (.82, .85), (.45, 1)), h=.3, thin=.6, flat=None):
        """扣子、宝石：轮廓 line (n,2) 一圈圈往里收着往上长。cell 横竖 0–1 是正面看到的图。"""
        O, R, U, D = (np.asarray(x, float) for x in at)
        line = np.asarray(line, float)
        a = np.roll(line, -1, 0)
        if (line[:, 0] * a[:, 1] - a[:, 0] * line[:, 1]).sum() < 0:
            line = line[::-1]
        c = line.mean(0)
        size = np.abs(line - c).max(0)
        n = len(line)
        G, A, B = [], [], []
        for i, (k, z) in enumerate(prof):
            q = c + (line - c) * k
            z = min(z, -.16 / h) if i == 0 else z                                # 底边埋下去一点，不和托它的那件挤在一处
            G.append(O + q[:, :1] * R + q[:, 1:] * U + D * z * h)
            uv = (q - c) / size
            A.append(.5 + .5 * uv[:, 0]), B.append(.5 - .5 * uv[:, 1])
        F = [[i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j] for i in range(len(prof) - 1) for j in range(n)]
        G.append((O + c[0] * R + c[1] * U + D * prof[-1][1] * h)[None]), A.append([.5]), B.append([.5])
        m = (len(prof) - 1) * n
        F += [[m + j, m + (j + 1) % n, len(prof) * n] for j in range(n)]
        flip = np.dot(np.cross(R, U), D) < 0
        self.add(np.concatenate(G), [q[::-1] for q in F] if flip else F, cell, np.concatenate(A), np.concatenate(B), W, thin)

    def frame(self, at, line, W, cell="gold", width=.3, h=.25, base=0.0, thin=.6):
        """框子：沿轮廓走一圈的方条，带倒角。扣带的扣、宝石的托都用它。"""
        O, R, U, D = (np.asarray(x, float) for x in at)
        line = np.asarray(line, float)
        a = np.roll(line, -1, 0)
        if (line[:, 0] * a[:, 1] - a[:, 0] * line[:, 1]).sum() < 0:
            line = line[::-1]
        e0, e1 = unit(line - np.roll(line, 1, 0)), unit(np.roll(line, -1, 0) - line)
        t = unit(e0 + e1)
        nrm = np.stack([t[:, 1], -t[:, 0]], -1) / np.maximum((unit(e0 + e1) * e1).sum(-1), .45)[:, None]
        prof = [(1, 0), (1, .6), (.55, 1), (-.55, 1), (-1, .6), (-1, 0)]
        n = len(line)
        G = []
        for k, z in prof:
            q = line + nrm * k * width / 2
            G.append(O + q[:, :1] * R + q[:, 1:] * U + D * (base + z * h))
        G = np.array(G)
        G = np.concatenate([G, G[:, :1]], 1)
        F = [[i * (n + 1) + j, i * (n + 1) + j + 1, (i + 1) * (n + 1) + j + 1, (i + 1) * (n + 1) + j] for i in range(len(prof) - 1) for j in range(n)]
        if np.dot(np.cross(R, U), D) < 0:
            F = [q[::-1] for q in F]
        self.add(G, F, cell, .5, np.repeat([.95, .8, .25, .1, .6, .9], n + 1), W, thin)


# ---- 平面轮廓 -----------------------------------------------------------------------------------------
def oval(w, h, n=16):
    t = np.linspace(0, 2 * np.pi, n + 1)[:-1]
    return np.stack([w / 2 * np.cos(t), h / 2 * np.sin(t)], -1)


def box(w, h, r=.15):
    c = []
    for sx, sy, a0 in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)):
        for a in (0, 90):
            t = np.radians(a0 + a)
            c.append([sx * (w / 2 - r) + r * np.cos(t), sy * (h / 2 - r) + r * np.sin(t)])
    return np.array(c)


def heart(w, h, n=18):
    t = np.linspace(0, 2 * np.pi, n + 1)[:-1]
    x = 16 * np.sin(t) ** 3
    y = 13 * np.cos(t) - 5 * np.cos(2 * t) - 2 * np.cos(3 * t) - np.cos(4 * t)
    return np.stack([x / 32 * w, (y + 2.5) / 29 * h], -1)


def diamond(w, h, waist=.0):
    return np.array([[0, -h / 2], [w * .30, -h * .12], [w / 2, waist * h], [w * .24, h * .22], [0, h / 2], [-w * .24, h * .22], [-w / 2, waist * h], [-w * .30, -h * .12]])


# ---- 曲面 --------------------------------------------------------------------------------------------
class Surf:
    """由一张密网格定义的曲面，带权重。at(u, v, off) 取点、法线、权重，u 横 v 竖都是 0–1。贴花、扣带、褶边都长在它上面。"""

    def __init__(self, G, W, N=None):
        self.G, self.W = np.asarray(G, float), W
        self.N = grid_normals(self.G) if N is None else N
        self.m, self.n = self.G.shape[:2]

    def _get(self, X, u, v):
        u, v = np.broadcast_arrays(np.asarray(u, float), np.asarray(v, float))
        c = [np.clip(v, 0, 1) * (self.m - 1), np.clip(u, 0, 1) * (self.n - 1)]
        return np.stack([map_coordinates(X[..., i], c, order=1, mode="nearest") for i in range(X.shape[-1])], -1)

    def at(self, u, v, off=0.0):
        n = unit(self._get(self.N, u, v))
        return self._get(self.G, u, v) + n * np.asarray(off, float)[..., None], n

    def w(self, u, v):
        return self._get(self.W, u, v)

    def frame(self, u, v, off=0.0, up=(0, 0, 1)):
        """在曲面上立一个小坐标架：(原点, 右, 上, 外)。右是从外面看的右。"""
        p, n = self.at(np.array([u]), np.array([v]), off)
        n = n[0]
        r = unit(np.cross(np.asarray(up, float), n))
        return p[0], r, np.cross(n, r), n


def net(rows, us, vs, u0):
    """控制点网 (行, 列, 3) 用三次样条铺成密网格。最后一列在身体正中，照镜像接过去再算，中缝两边才是平顺的。"""
    P = np.asarray(rows, float)
    m = len(P)
    a, b = np.linspace(0, 1, m), np.asarray(u0, float)
    P = np.concatenate([P, P[:, -2:-4:-1] * [-1, 1, 1]], 1)
    b = np.concatenate([b, 2 - b[-2:-4:-1]])
    Q = CubicSpline(a, P, axis=0, bc_type="natural")(vs)
    return CubicSpline(b, Q, axis=1, bc_type="natural")(us)


# ---- 省面 --------------------------------------------------------------------------------------------
def slim(p, ratio):
    """把一个部件减到几成面，左右对称着减。先把叠在一起的点焊上，减的时候 UV 接缝和布边才不会裂开；
    法线按面角带着走，减完明暗还是原来的，不会露出三角面。权重和飘动链照插值。"""
    if ratio >= 1:
        return p
    from dataclasses import replace

    import bmesh
    import bpy
    v, n = np.asarray(p.v, float), len(p.v)
    k = np.unique(np.round(v / 2e-6).astype(np.int64), axis=0, return_index=True, return_inverse=True)
    at, to = k[1], k[2].ravel()
    nm = np.asarray(p.normals if p.normals is not None else PT.normals(p.v, p.f), float)
    thin = np.ones(n) if p.thin is None else np.asarray(p.thin, float)
    gloss = np.ones(n) if p.gloss is None else np.asarray(p.gloss, float)
    layers = [np.asarray(p.uv, float), nm[:, :2], np.stack([nm[:, 2], thin], -1), np.stack([gloss, gloss], -1)]
    sets = {("b", b): w for b, w in (p.bones or {}).items()}
    sets.update({("s", c["name"], i): w for c in p.springs for i, w in c["w"].items()})
    keys, S = list(sets), np.array([sets[q] for q in sets]).reshape(len(sets), n)[:, at]
    bm = bmesh.new()
    uvs = [bm.loops.layers.uv.new(f"q{i}") for i in range(4)]
    dv = bm.verts.layers.deform.new()
    vs = []
    for i, q in enumerate(v[at] * 100):                                            # 按厘米算，减面的误差阈值才分得清薄布
        a = bm.verts.new(q)
        for g in np.nonzero(S[:, i] > 1e-5)[0]:
            a[dv][int(g)] = float(S[g, i])
        vs.append(a)
    for f in p.f:
        c = [int(to[i]) for i in f]
        keep = [j for j in range(len(c)) if c[j] != c[j - 1]]
        if len({c[j] for j in keep}) < 3:
            continue
        try:
            a = bm.faces.new([vs[c[j]] for j in keep])
        except ValueError:                                                         # 正反两面贴在同样几个点上：另起一份点
            own = [bm.verts.new(vs[c[j]].co) for j in keep]
            for o, j in zip(own, keep):
                for g, w in vs[c[j]][dv].items():
                    o[dv][g] = w
            a = bm.faces.new(own)
        for l, j in zip(a.loops, keep):
            for u, d in zip(uvs, layers):
                l[u].uv = d[f[j]]
    me = bpy.data.meshes.new("slim")
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new("slim", me)
    bpy.context.scene.collection.objects.link(ob)
    for q in keys:
        ob.vertex_groups.new(name="_".join(map(str, q)))
    m = ob.modifiers.new("d", "DECIMATE")
    m.ratio, m.use_symmetry, m.symmetry_axis = ratio, True, "X"
    q = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
    V = np.array([a.co[:] for a in q.vertices]) / 100
    G = np.zeros((len(keys), len(V)))
    for i, a in enumerate(q.vertices):
        for g in a.groups:
            G[g.group, i] = g.weight
    L = np.concatenate([np.array([d.uv[:] for d in q.uv_layers[f"q{i}"].data]) for i in range(4)], 1)
    vi = np.array([l.vertex_index for l in q.loops])
    code = np.concatenate([vi[:, None], np.round(L[:, :2] * 8192), np.round(L[:, 2:5] * 6)], 1).astype(np.int64)
    _, first, inv = np.unique(code, axis=0, return_index=True, return_inverse=True)
    inv = inv.ravel()
    F = [[int(inv[i]) for i in f.loop_indices] for f in q.polygons]
    bpy.data.objects.remove(ob)
    bpy.data.meshes.remove(me)
    src, L = vi[first], L[first]
    nn = L[:, 2:5] / np.maximum(np.linalg.norm(L[:, 2:5], axis=1, keepdims=True), 1e-9)
    G = G[:, src]
    uv = np.clip(L[:, :2], layers[0].min(0), layers[0].max(0))
    out = replace(p, v=V[src], f=F, uv=uv, normals=nn, thin=None if p.thin is None else L[:, 5], gloss=None if p.gloss is None else L[:, 6],
                  bones=None if p.bones is None else {q[1]: G[i] for i, q in enumerate(keys) if q[0] == "b"},
                  springs=[{**c, "w": {i: G[keys.index(("s", c["name"], i))] for i in c["w"]}} for c in p.springs])
    return out
