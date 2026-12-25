"""高斯细丝：头发表面长出一根根细长的高斯，颜色和走向从贴图里读，长在三角形上，跟着骨头和飘动链走。

    Look(..., strands={"claude_hair": splat.Style(), "knit_vest": yarn.Knit()})       哪几件长丝、怎么长，键是部件名的开头
    splat.grow(parts, mats, strands)      一个人身上全部的丝 -> {部件名: Fur}（每一节高斯长在哪个三角形、朝哪、多长多粗、什么颜色），算过的存缓存
    splat.WORN[部件名] = F                 挂到预览里的物体上，look.shoot 出图时自己画出来
    splat.draw(cam)                       按这台镜头把每一节摊成一张正对镜头的小片（look.shoot 里调）

和照片训练出来的高斯泼溅是同一种画法：每一节是一个拉长的三维高斯，按 exp(-r²/2) 的浓淡叠在一起。区别是这里不训练，直接从原画的发丝里长出来，所以颜色、束形和原画一致，还能跟着动作走、照样受光。
底下的头发网格留着当不透明的底，细丝只负责表面这一层：一根根的丝、丝和丝之间的深浅、顺着发丝移动的高光、边上散出去的碎发。
"""
import hashlib
import math
import os
from dataclasses import dataclass, field

import numpy as np
from scipy.ndimage import binary_erosion, gaussian_filter, grey_closing, grey_opening, map_coordinates
from scipy.spatial import cKDTree

REACH = 2.6                                   # 小片画到几个 σ


@dataclass(frozen=True)
class Style:
    fine: float = .22e-3                      # 脸周围一根丝的粗细（σ，米）
    coarse: float = .48e-3                    # 长发的
    step: float = .009                        # 一节多长（米），粗的丝跟着长一些
    links: int = 9                            # 一根丝几节
    sag: float = .30e-3                       # 一节的中间最多离弯道多远（米），决定拐弯处一节多短
    cover: float = 1.7                        # 看得见的表面平均盖几层
    near: tuple = (.16, .34)                  # 离脸多远（米）以内按 fine，多远以外按 coarse
    lift: float = .9e-3                       # 离开表面最多多高
    stray: float = .012                       # 散出去的碎发占几成
    stray_lift: float = .075                  # 梢上翘起多高：占这根丝长度的几成
    over: int = 0                             # 发尖伸出画边外最多几个半节
    alpha: float = .85
    vary: float = .05                         # 一根一根的深浅差
    clump: tuple = (.0035, .07)               # 一小绺多宽（米）、绺和绺的深浅差
    deep: float = .16                         # 贴着底的丝比浮在上面的暗多少
    calm: float = .35                         # 墨线淡掉几成（真头发没有勾线，束和束之间是阴影）
    shine: float = .5
    soft: float = .16                         # 明暗交界的宽度：底下是硬边两段，丝上过渡开
    seed: int = 7


@dataclass
class Fur:
    tri: np.ndarray                           # (n,3) 三角形的三个顶点号
    at: np.ndarray                            # (n,3) 重心坐标，发尖可以在三角形外面
    lift: np.ndarray                          # (n,) 沿法线抬起多少，米
    axis: np.ndarray                          # (n,3) 沿两条边走多少、沿法线走多少米：合起来是一个 σ 长的方向
    wide: np.ndarray                          # (n,) σ，米
    tint: np.ndarray                          # (n,3) 固有色，sRGB 0–1
    dens: np.ndarray                          # (n,) 最浓处的不透明度
    shine: np.ndarray                         # (n,)
    dim: np.ndarray                           # (n,) 露在外面多少
    strand: np.ndarray                        # (n,) 第几根
    inner: np.ndarray = None                  # (n,) 两面都看得见的发片，从背面看时暗几成；不给就只有正面有
    lean: np.ndarray = None                   # (n,2) 法线往两条边歪多少：毛线是圆的，左右两股的受光不一样
    mat: str = ""
    st: Style = field(default_factory=Style)

    def __len__(self):
        return len(self.tri)


def _cache(key):
    d = os.environ.get("SP_KIT_CACHE") or os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".cache")
    os.makedirs(d, exist_ok=True)
    return os.path.join(d, key)


# ---------- 贴图里的走向 ----------
class Paint:
    """一张发片贴图：颜色、透明、每个像素上发丝朝哪走。走向用结构张量量：顺着发丝颜色不变，横着变得最快。"""

    def __init__(self, path, calm=0.0, spans=(40.0, 14.0, 5.0)):
        """calm：墨线淡掉几成；spans：定走向时看多大一片（半分辨率的像素），从远到近三档。"""
        from PIL import Image
        a = np.asarray(Image.open(path).convert("RGBA"), np.float32) / 255
        self.h, self.w = a.shape[:2]
        self.alpha = a[..., 3]
        self.soft, self.broad = gaussian_filter(self.alpha, 3), gaussian_filter(self.alpha, 16)
        key = hashlib.sha1(open(path, "rb").read() + open(__file__, "rb").read()[:0] + b"flow6" + repr(spans).encode()).hexdigest()[:16]
        file = _cache(f"flow_{key}.npz")
        if os.path.exists(file):
            z = np.load(file)
            self.dir = z["dir"].astype(np.float32)
        else:
            self.dir = self._flow(a, spans)
            np.savez(file[:-4] + f".{os.getpid()}.npz", dir=self.dir.astype(np.float16))
            os.replace(file[:-4] + f".{os.getpid()}.npz", file)
        self.rgb = self._calm(a, calm) if calm else a[..., :3]
        self.palette = self._palette(a)

    @staticmethod
    def _flow(a, spans):
        """半分辨率的 (cos 2θ, sin 2θ)，θ 是发丝的方向（贴图像素，y 朝下）。"""
        lum = a[..., :3] @ np.array([.299, .587, .114], np.float32)
        on = (a[..., 3] > .5).astype(np.float32)
        far = np.where(on > 0, lum, 0)
        k = gaussian_filter(on, 5)
        lum = np.where(on > 0, lum, gaussian_filter(far, 5) / np.maximum(k, 1e-3))      # 画外面接上边里的颜色，边上不冒假线
        lum = gaussian_filter(lum, .7)
        lum = np.minimum(grey_closing(lum, (13, 13)) - lum, .25) - np.minimum(lum - grey_opening(lum, (13, 13)), .25)      # 只留细线（暗的亮的都算）：色块、高光带的边是横的，会把方向带偏
        gx, gy = gaussian_filter(lum, 1.2, order=(0, 1)), gaussian_filter(lum, 1.2, order=(1, 0))
        half = lambda q: q[:q.shape[0] // 2 * 2, :q.shape[1] // 2 * 2].reshape(q.shape[0] // 2, 2, q.shape[1] // 2, 2).mean((1, 3))
        w = half(on)
        xx, yy, xy = half(gx * gx * on), half(gy * gy * on), half(gx * gy * on)
        # 横向变化最快的方向转 90° 就是发丝方向：cos 2θ、sin 2θ 都反号
        c, s, e = -(xx - yy), -2 * xy, xx + yy
        out = np.zeros((*c.shape, 2), np.float32)
        for sig, much in zip(spans, (1.0, 2.0, 3.0)):                     # 先定大方向，近处的线只许在大方向左右摆
            C, S, E, W = (gaussian_filter(q, sig) for q in (c, s, e, w))
            size = np.maximum(np.hypot(C, S), 1e-12)
            k = much * (size / np.maximum(E, 1e-9)) ** 2 * (W > .02)
            n = np.stack([C, S], -1) / size[..., None]
            if sig < spans[0]:
                was = out / np.maximum(np.linalg.norm(out, axis=-1, keepdims=True), 1e-9)
                k = k * np.clip(((n * was).sum(-1) - .1) / .5, 0, 1)                    # 差过四十度的当是画里的横道，不听
            out += n * k[..., None]
        out[..., 0] -= .004                                                          # 什么线都没有的地方竖着
        for i in range(2):
            out[..., i] = gaussian_filter(out[..., i], 1.5)
        return out / np.maximum(np.linalg.norm(out, axis=-1, keepdims=True), 1e-9)

    @staticmethod
    def _calm(a, k):
        """把细的墨线调浅：比周围暗一截的细线按 k 往周围的颜色靠。"""
        rgb, on = a[..., :3], (a[..., 3] > .5).astype(np.float32)
        w = np.maximum(gaussian_filter(on, 7), 1e-3)
        around = np.stack([gaussian_filter(rgb[..., i] * on, 7) / w for i in range(3)], -1)
        L = np.array([.299, .587, .114], np.float32)
        dark = np.clip((around @ L - rgb @ L) / .25, 0, 1)[..., None] * k
        return rgb * (1 - dark) + around * dark

    @staticmethod
    def _palette(a):
        """画里真用到的颜色：每种用得够多的留一个。"""
        c = a[..., :3][binary_erosion(a[..., 3] > .95, iterations=3)]
        i = (c * 31.99).astype(int) @ np.array([1024, 32, 1])
        n = np.bincount(i, minlength=32768)
        on = n > 2e-4 * len(c)
        return np.stack([np.bincount(i, c[:, k], 32768)[on] / n[on] for k in range(3)], -1)

    def tame(self, col, much=.9):
        """明暗不动，颜色换成画里这么亮的地方用的那种：深浅一调、几处一平均，高光会变成灰土色，画里没有这种颜色。"""
        def place(c):
            y = c @ np.array([.299, .587, .114])
            return np.stack([y * 6, c[:, 0] - y, c[:, 2] - y], -1)
        d, i = cKDTree(place(self.palette)).query(place(col), k=6)
        w = np.exp(-(d / np.maximum(d[:, :1] + .06, 1e-6)) ** 2)[..., None]
        near = (self.palette[i] * w).sum(1) / w.sum(1)
        lum = lambda c: (c @ np.array([.299, .587, .114]))[:, None]
        near = near + (lum(col) - lum(near))
        return np.clip(col + (near - col) * much, 0, 1)

    def flow(self, q):
        """贴图像素处的发丝方向（没有正反）。"""
        p = [np.clip(q[:, 1] / 2 - .25, 0, self.dir.shape[0] - 1), np.clip(q[:, 0] / 2 - .25, 0, self.dir.shape[1] - 1)]
        c, s = (map_coordinates(self.dir[..., i], p, order=1, mode="nearest") for i in (0, 1))
        t = .5 * np.arctan2(s, c)
        return np.stack([np.cos(t), np.sin(t)], -1)

    def inward(self, q):
        """画边往里的方向：越往里 soft 越大。"""
        g = np.stack([self._at(self.soft, q + [d, 0]) - self._at(self.soft, q - [d, 0]) for d in (3,)] + [self._at(self.soft, q + [0, d]) - self._at(self.soft, q - [0, d]) for d in (3,)], -1)
        return g / np.maximum(np.linalg.norm(g, axis=1, keepdims=True), 1e-6)

    @staticmethod
    def _at(img, q):
        return map_coordinates(img, [q[:, 1], q[:, 0]], order=1, mode="constant")

    def seen(self, q):
        """透明度。"""
        return map_coordinates(self.alpha, [q[:, 1], q[:, 0]], order=1, mode="constant")

    def color(self, q):
        p = [q[:, 1], q[:, 0]]
        w = np.maximum(self.seen(q), 1e-3)
        return np.stack([map_coordinates(self.rgb[..., i], p, order=1, mode="nearest") for i in range(3)], -1), w


# ---------- 网格 ----------
def triangles(f):
    return np.array([(q[0], q[i], q[i + 1]) for q in f for i in range(1, len(q) - 1)], int)


def islands(T, n):
    """三角形按连着的一片一片分开。"""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    e = np.concatenate([T[:, [0, 1]], T[:, [1, 2]]])
    _, lab = connected_components(coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), (n, n)), directed=False)
    return np.unique(lab[T[:, 0]], return_inverse=True)[1]


def stamp(Q, lo, shape):
    """把三角形（贴图像素坐标）印成一张编号图，格子两个像素一格，没有的地方 -1。"""
    out = np.full(shape, -1, np.int32)
    for i, q in enumerate((Q - lo) / 2):
        (x0, y0), (x1, y1) = np.floor(q.min(0) - .5).astype(int), np.ceil(q.max(0) + .5).astype(int)
        x0, y0, x1, y1 = max(x0, 0), max(y0, 0), min(x1, shape[1] - 1), min(y1, shape[0] - 1)
        if x1 < x0 or y1 < y0:
            continue
        y, x = np.mgrid[y0:y1 + 1, x0:x1 + 1]
        a, b, c = q
        d = (b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1])
        if abs(d) < 1e-9:
            continue
        u = ((x - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (y - a[1])) / d
        v = ((b[0] - a[0]) * (y - a[1]) - (x - a[0]) * (b[1] - a[1])) / d
        m = (u >= -.02) & (v >= -.02) & (u + v <= 1.02)
        out[y0:y1 + 1, x0:x1 + 1][m] = i
    return out


def open_air(parts, first=None, both=False, off=.0004):
    """每个三角形从外面看得见几成：从中心往四周看，挡住的不长丝。parts 是 [(v, T, 三角形算不算挡光)]，返回前 first 件的 [(m,)]，不给就是全部。off：从离表面多远的地方看出去，贴得比它还近的不算挡着。both：两面都算，取看得见多的那一面。"""
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    V = np.concatenate([v for v, _, _ in parts])
    ofs = np.cumsum([0] + [len(v) for v, _, _ in parts])
    F = np.concatenate([T[k] + o for (_, T, k), o in zip(parts, ofs)])
    tree = BVHTree.FromPolygons(V.tolist(), F.tolist())
    az = np.radians(np.arange(0, 360, 30))
    dirs = np.concatenate([[(math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e)) for a in az] for e in np.radians((-12, 12, 40))] + [[(0, 0, 1)]])
    out = []
    for v, T, _ in parts[:first]:
        P = v[T]
        c, n = P.mean(1), np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])
        n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-15)
        got = np.zeros((2, len(T)))
        for d in dirs:
            D = Vector(d)
            for k, m in enumerate((n, -n) if both else (n,)):
                for i in np.flatnonzero(m @ d > .1):
                    if tree.ray_cast(Vector(c[i] + m[i] * off), D, 1.5)[0] is None:
                        got[k, i] += 1
        out.append(got.max(0) / len(dirs) * 2)
    return out


def under(F, v, parts, gap=.004):
    """哪几节上面紧贴着盖了一层（gap 米以内）：它们会从那一层里戳出来，不要。parts 同 open_air，v 是这件自己的点。"""
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    V, n = np.concatenate([q for q, _, _ in parts]), np.cumsum([0] + [len(q) for q, _, _ in parts])
    tree = BVHTree.FromPolygons(V.tolist(), np.concatenate([T[k] + o for (_, T, k), o in zip(parts, n)]).tolist())
    Q = v[F.tri]
    up = np.cross(Q[:, 1] - Q[:, 0], Q[:, 2] - Q[:, 0])
    up /= np.maximum(np.linalg.norm(up, axis=1, keepdims=True), 1e-15)
    P = (Q * F.at[..., None]).sum(1) + up * .0001
    return np.array([tree.ray_cast(Vector(p), Vector(d), gap)[0] is not None for p, d in zip(P, up)], bool)


# ---------- 长头发 ----------
class Views:
    """披着的长发、头顶这种包着人的大片，贴图是把正侧背几张画按正对的程度贴上去的：侧过去的地方画里的一束被横着拉长好几倍，在贴图上量走向会偏到横里去。
    所以按原来看它的几个方向把它摆平，在那上面量，再换算回来。"""
    ALL = (((1, 0, 0), (0, 0, 1)), ((0, 1, 0), (0, 0, 1)), ((-1, 0, 0), (0, 0, 1)), ((0, -1, 0), (0, 0, 1)), ((1, 0, 0), (0, 1, 0)))      # (画面右, 画面上)：正、左、背、右、顶

    def __init__(self, g, me, px=.45e-3, spans=(24.0, 9.0, 3.5)):
        A, T = g.A, g.T[me]
        n = np.cross(g.E1[me], g.E2[me])
        n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-15)
        n *= np.sign((n * (g.v[T].mean(1) - g.v[T].mean((0, 1)))).sum())                # 朝外
        axes = np.array(self.ALL, float)
        face = n @ np.cross(axes[:, 0], axes[:, 1]).T
        self.W = np.clip(face, 0, None) ** 6                                           # 换画的地方两边的走向按正对的程度混
        self.W /= np.maximum(self.W.max(1, keepdims=True), 1e-9)
        self.dir, self.lo, K = [], [], len(axes)
        self.R0, self.M = np.zeros((len(me), K, 2)), np.zeros((len(me), K, 2, 2))
        for k, (r, u) in enumerate(axes):
            see = np.flatnonzero(face[:, k] > .2)
            if not (self.W[:, k] > .03).any():
                self.dir.append(None), self.lo.append(None)
                continue
            Q = np.stack([g.v[T[see]] @ r, -(g.v[T[see]] @ u)], -1) / px
            lo, hi = Q.reshape(-1, 2).min(0) - 4, Q.reshape(-1, 2).max(0) + 4
            deep = np.argsort((g.v[T[see]].mean(1)) @ np.cross(r, u))
            ids = stamp(Q[deep] * 2, lo * 2, tuple(np.ceil(hi - lo).astype(int)[::-1] + 1))
            y, x = np.nonzero(ids >= 0)
            t = see[deep[ids[y, x]]]
            q = np.stack([x, y], -1) + lo
            a, b, c = Q[deep[ids[y, x]]].transpose(1, 0, 2)
            D = np.stack([b - a, c - a], -1)
            w = np.linalg.solve(D, (q - a)[..., None])[..., 0]
            at = g.U[g.T[me[t], 0]] + g.D1[me[t]] * w[:, :1] + g.D2[me[t]] * w[:, 1:]
            pic = np.zeros((*ids.shape, 4), np.float32)
            rgb, _ = A.color(at)
            pic[y, x] = np.c_[rgb, A.seen(at)]
            self.dir.append(Paint._flow(pic, spans)), self.lo.append(lo)
            e = np.stack([np.stack([g.E1[me] @ r, -(g.E1[me] @ u)], -1), np.stack([g.E2[me] @ r, -(g.E2[me] @ u)], -1)], -1) / px      # 两条边 -> 画面
            self.M[:, k] = e @ g.inv[me]                                                  # 贴图 -> 画面
            self.R0[:, k] = np.stack([g.v[T[:, 0]] @ r, -(g.v[T[:, 0]] @ u)], -1) / px
        det = np.linalg.det(self.M)
        bad = np.abs(det) < 1e-6
        self.W[bad] = 0
        self.back = np.linalg.inv(np.where(bad[..., None, None], np.eye(2), self.M))

    def flow(self, d, q, i):
        """d 是贴图上量的走向；i 是这一片里的第几个三角形。"""
        sum_ = np.zeros((len(i), 2))
        for k, D in enumerate(self.dir):
            on = np.flatnonzero(self.W[i, k] > .03)
            if D is None or not len(on):
                continue
            j = i[on]
            at = (self.R0[j, k] + np.einsum("nij,nj->ni", self.M[j, k], q[on]) - self.lo[k]) / 2 - .25
            at = [np.clip(at[:, 1], 0, D.shape[0] - 1), np.clip(at[:, 0], 0, D.shape[1] - 1)]
            c, s = (map_coordinates(D[..., j_], at, order=1, mode="nearest") for j_ in (0, 1))
            a = .5 * np.arctan2(s, c)
            e = np.einsum("nij,nj->ni", self.back[j, k], np.stack([np.cos(a), np.sin(a)], -1))
            e /= np.maximum(np.linalg.norm(e, axis=1, keepdims=True), 1e-12)
            sum_[on] += self.W[j, k, None] * np.stack([e[:, 0] ** 2 - e[:, 1] ** 2, 2 * e[:, 0] * e[:, 1]], -1)
        a, on = .5 * np.arctan2(sum_[:, 1], sum_[:, 0]), np.abs(sum_).max(1) > 1e-6
        d[on] = np.stack([np.cos(a), np.sin(a)], -1)[on]
        return d


class Ground:
    """一件部件的表面：贴图像素和立体之间怎么换算。step、wide 是每个三角形上一节多长、多粗。"""

    def __init__(self, p, A, views=False):
        self.A, self.v, self.T = A, np.asarray(p.v, float), triangles(p.f)
        T = self.T
        U = np.asarray(p.uv, float) * [A.w, A.h]
        U[:, 1] = A.h - U[:, 1]
        self.U = U = U - .5
        self.E1, self.E2 = self.v[T[:, 1]] - self.v[T[:, 0]], self.v[T[:, 2]] - self.v[T[:, 0]]
        self.D1, self.D2 = U[T[:, 1]] - U[T[:, 0]], U[T[:, 2]] - U[T[:, 0]]
        D1, D2 = self.D1, self.D2
        det = D1[:, 0] * D2[:, 1] - D2[:, 0] * D1[:, 1]
        self.area = np.linalg.norm(np.cross(self.E1, self.E2), axis=1) / 2
        self.ok = ok = (np.abs(det) > 1e-6) & (self.area > 1e-10)
        self.inv = np.zeros((len(T), 2, 2))                                          # 贴图方向 -> 两条边各走多少
        self.inv[ok] = np.stack([np.stack([D2[ok, 1], -D2[ok, 0]], -1), np.stack([-D1[ok, 1], D1[ok, 0]], -1)], 1) / det[ok, None, None]
        self.isle = islands(T, len(self.v))
        # 弯面侧过去的地方，贴图上偏一个像素，立体上就横着跑出去一大截：比这一片平常的尺度拉长了几倍，那个方向就收几倍的平方
        _, sv, vt = np.linalg.svd(np.where(ok[:, None, None], np.stack([self.E1, self.E2], -1) @ self.inv, 0), full_matrices=False)
        usual = np.array([np.percentile(sv[(self.isle == k) & ok, 0], 40) if ((self.isle == k) & ok).any() else 1 for k in range(self.isle.max() + 1)])
        self.long, self.much = vt[:, 0], 1 - np.minimum(1, (1.6 * usual[self.isle] / np.maximum(sv[:, 0], 1e-12)) ** 2)
        self.views, self.nth = {}, np.zeros(len(T), int)
        n = np.cross(self.E1, self.E2) / 2
        for k in range(self.isle.max() + 1) if views else ():                         # 朝向散得开的就是包着人的大片
            me = np.flatnonzero(self.isle == k)
            if len(me) > 300 and np.linalg.norm(n[me].sum(0)) < .78 * self.area[me].sum():
                self.views[k], self.nth[me] = Views(self, me), np.arange(len(me))
                self.much[me] = 0

    def enter(self, k):
        """只看第 k 片。"""
        self.me = np.flatnonzero(self.isle == k)
        Q = self.U[self.T[self.me]]
        self.lo, hi = Q.reshape(-1, 2).min(0) - 4, Q.reshape(-1, 2).max(0) + 4
        self.ids = stamp(Q, self.lo, tuple(np.ceil((hi - self.lo) / 2).astype(int)[::-1] + 1))
        return self.me

    def find(self, q):
        i = np.floor((q - self.lo) / 2 + .5).astype(int)
        on = (i >= 0).all(1) & (i[:, 0] < self.ids.shape[1]) & (i[:, 1] < self.ids.shape[0])
        t = np.full(len(q), -1)
        t[on] = self.ids[i[on, 1], i[on, 0]]
        return np.where(t >= 0, self.me[t], -1)

    def edges(self, d, t):
        """贴图上走 d 个像素：两条边各走多少，立体上往哪走多少米。"""
        c = np.einsum("nij,nj->ni", self.inv[t], d)
        return c, c[:, :1] * self.E1[t] + c[:, 1:] * self.E2[t]

    def lead(self, q, t):
        """贴图上 q 处的发丝方向。"""
        d = self.A.flow(q)
        for k, V in self.views.items():
            on = np.flatnonzero(self.isle[t] == k)
            if len(on):
                d[on] = V.flow(d[on], q[on] - self.U[self.T[t[on], 0]], self.nth[t[on]])
        d = d - self.long[t] * ((d * self.long[t]).sum(1) * self.much[t])[:, None]
        return d / np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-9)

    def reach(self, X, chord, lift, t, q, d, slack=.6e-3, out=1.7):
        """直直的一节两头离表面多远、有没有伸出画边：返回该缩成几成，0 是不要。out 是量到几个 σ 的地方。"""
        from mathutils import Vector
        from mathutils.bvhtree import BVHTree
        tree = BVHTree.FromPolygons(self.v.tolist(), self.T.tolist())
        size = np.maximum(np.linalg.norm(self.edges(d, t)[1], axis=1), 1e-9)                # 一个像素多少米
        go = d * (np.linalg.norm(chord, axis=1) / size)[:, None]
        fit, todo = np.zeros(len(X)), np.arange(len(X))
        for f in (1, .75, .55, .4, .28):
            good = np.ones(len(todo), bool)
            for s in (-out * f, out * f):
                good &= self.A.seen(q[todo] + go[todo] * s) > .3
                P = X[todo] + chord[todo] * s
                on = np.flatnonzero(good)
                near = [tree.find_nearest(Vector(p))[3] for p in P[on]]
                good[on] = np.asarray(near, float) < lift[todo[on]] + slack
            fit[todo[good]] = f
            todo = todo[~good]
        return fit

    def bend(self, t, reach=.003):
        """三角形中心处发丝弯得多急（1/米）：往两头各走三毫米，看立体上的方向差多少。"""
        q = self.U[self.T[t]].mean(1)
        d = self.lead(q, t)
        _, x = self.edges(d, t)
        m = np.maximum(np.linalg.norm(x, axis=1), 1e-9)
        way = []
        for s in (1, -1):
            q1 = q + d * (s * reach / m)[:, None]
            t1 = self.find(q1)
            t1 = np.where(t1 >= 0, t1, t)
            d1 = self.lead(q1, t1)
            d1 *= np.sign((d1 * d).sum(1, keepdims=True) + 1e-9)
            _, y = self.edges(d1, t1)
            way.append(y / np.maximum(np.linalg.norm(y, axis=1, keepdims=True), 1e-9))
        return np.arccos(np.clip((way[0] * way[1]).sum(1), -1, 1)) / (2 * reach)


def hair(p, mat, st=Style(), face=(0, -.07, 1.47), seen=None, rng=None, paint=None):
    """一件头发部件上的细丝。face 是脸的位置（部件自己的坐标），离它近的细、远的粗；seen 是每个三角形露在外面几成。"""
    rng = rng or np.random.default_rng(st.seed)
    A = paint or Paint(mat.image, st.calm)
    g = Ground(p, A, views=True)
    T, v = g.T, g.v
    air = np.ones(len(T)) if seen is None else np.asarray(seen)
    far = np.clip((np.linalg.norm(v[T].mean(1) - np.array(face), axis=1) - st.near[0]) / (st.near[1] - st.near[0]), 0, 1)
    wide = st.fine + (st.coarse - st.fine) * far
    step = st.step * (1 + (wide / st.fine - 1) * .6)
    got, roots = [], 0
    for k in range(g.isle.max() + 1):
        me = g.enter(k)
        step[me] = np.clip(np.sqrt(8 * st.sag / np.maximum(g.bend(me), 1e-6)), .0022, step[me])      # 拐得急的地方一节短一些：高斯是直的，长了会戳出去
        w = np.where(g.ok[me], g.area[me] * np.clip(air[me] / .15, 0, 1) * st.cover / (wide[me] * 2.5 * step[me] * st.links), 0)      # 每个三角形几根
        n = rng.poisson(w.sum())
        if n < 1:
            continue
        t0 = me[rng.choice(len(me), n, p=w / w.sum())]
        r = rng.random((n, 2))
        r = np.where(r.sum(1, keepdims=True) > 1, 1 - r, r)
        q = g.U[T[t0, 0]] + g.D1[t0] * r[:, :1] + g.D2[t0] * r[:, 1:]
        q, t0 = (x[A.seen(q) > .5] for x in (q, t0))
        if len(q):
            got.append(_run(g, st, rng, q, t0, wide[t0], step[t0], roots, p))
            roots += len(q)
    F = Fur(*[np.concatenate([x[i] for x in got]) for i in range(10)], mat=p.mat, st=st)
    if mat.blend == "cutout":
        F.inner = np.zeros(len(F), "f4") if p.inner is None else (np.asarray(p.inner)[F.tri] * np.clip(F.at, 0, 1)).sum(1).astype("f4")
    return F


def bumps(P, rng):
    """空间里一团一团的起伏，大小约 1，均值 0。"""
    out = 0
    for _ in range(6):
        k = rng.normal(0, 1, 3)
        out = out + np.sin(P @ k + rng.uniform(0, 6.28))
    return out / 1.73


def _run(g, st, rng, q0, t0, wide, step, first, p):
    """从种子往两头顺着发丝走。返回 Fur 的十列。"""
    A, T, U, inv = g.A, g.T, g.U, g.inv
    n, half = len(q0), st.links                                                      # 半节半节地走：一节的两头和正中都有点，高斯搁在正中，朝着两头连成的弦
    wide, step = wide * rng.uniform(.75, 1.3, n), step * rng.uniform(.8, 1.2, n)
    size = lambda d, t: np.maximum(np.linalg.norm(g.edges(d, t)[1], axis=1), 1e-9)
    d0 = g.lead(q0, t0)
    good = size(d0, t0) > 1e-8
    rows = {0: (q0, t0, d0, good, np.zeros(n))}
    for way in (1, -1):
        q, t, d, live, out = q0.copy(), t0.copy(), d0 * way, good.copy(), np.zeros(n)
        for j in range(1, half + 1):
            hop = d * (step / 2 / size(d, t))[:, None]
            q1 = q + hop
            side = np.zeros(n, bool)
            for _ in range(4):                                                        # 从侧边冲出去的拉回来，沿着边走；只有从发尖出去的才放它出去
                off = (A._at(A.soft, q1) < .6) & live & (out == 0)
                if not off.any():
                    break
                g1 = A.inward(q1[off])
                side[off] = np.abs((g1 * d[off]).sum(1)) < .75
                q1[off] += g1 * np.where(side[off], 2.5, 0)[:, None]
            t1 = g.find(q1)
            inside = (t1 >= 0) & (A.seen(q1) > .5) & (out == 0)
            d1 = g.lead(q1, np.where(t1 >= 0, t1, t))
            d1 *= np.sign((d1 * d).sum(1, keepdims=True) + 1e-9)
            inside &= (d1 * d).sum(1) > .5                                             # 急转弯说明走到别的一束去了
            d1 = d1 * .65 + d * .35                                                    # 带一点惯性，一根丝是顺的
            d1 /= np.maximum(np.linalg.norm(d1, axis=1, keepdims=True), 1e-9)
            tip = (hop[:, 1] > 0) & (A._at(A.broad, q) < .62)                          # 只有往下、收窄了的发尖才伸出去；发根和整片的切口不伸
            out = np.where(inside, 0, np.where(side | ~tip & (out == 0), 99, out + 1))
            live = live & (out <= st.over)
            t = np.where(inside, t1, t)
            d = np.where(inside[:, None], d1, d)
            q = q1
            rows[way * j] = (q.copy(), t.copy(), d * way, live.copy(), out.copy())
    J = sorted(rows)
    Q, t, d, live, out = (np.stack([rows[j][i] for j in J], 1) for i in range(5))
    k = Q.shape[1]
    c = np.einsum("nkij,nkj->nki", inv[t], Q - U[T[t, 0]])
    at = np.concatenate([1 - c.sum(2, keepdims=True), c], 2)
    # 一根丝的样子：两头细、淡，中间实；从大片头发里散出来的那几根越往梢越翘，细绺和呆毛上不长
    x = np.arange(k) / (k - 1)
    stray = (rng.random(n) < st.stray) & (A._at(A.broad, q0) > .97)
    y = np.where((d0[:, 1] >= 0)[:, None], x, 1 - x)
    high = rng.random(n)
    lift = (high ** 1.5 * st.lift)[:, None] + (stray * rng.uniform(.3, 1, n) * st.stray_lift * step * st.links)[:, None] * y ** 2
    flat = np.cross(g.E1, g.E2)
    flat /= np.maximum(np.linalg.norm(flat, axis=1, keepdims=True), 1e-15)
    X = (g.v[T[t]] * at[..., None]).sum(2) + flat[t] * lift[..., None]                 # 每个点的立体位置
    mid = np.arange(1, k - 1, 2)
    ok = live[:, mid - 1] & live[:, mid] & live[:, mid + 1]
    who, link = np.nonzero(ok)
    j = mid[link]
    tt, last = t[who, j], ((j + 2 >= k) | ~live[who, np.minimum(j + 2, k - 1)]).astype(float) + ((j < 2) | ~live[who, np.maximum(j - 2, 0)])
    chord = (X[who, j + 1] - X[who, j - 1]) * (.5 - .12 * np.minimum(last, 1))[:, None]
    fit = g.reach(X[who, j], chord, np.maximum(lift[who, j - 1], lift[who, j + 1]), tt, Q[who, j], d[who, j])      # 高斯是直的：两头翘离表面、伸出画边的缩短，缩到头还翘的不要
    chord *= fit[:, None]
    keep = fit > 0
    who, j, tt, chord = who[keep], j[keep], tt[keep], chord[keep]
    at, lift, dd, oo, x, q = at[who, j], lift[who, j], d[who, j], out[who, j], x[j], Q[who, j]
    e1, e2, nn = g.E1[tt], g.E2[tt], flat[tt]
    rise = (chord * nn).sum(1)
    e11, e22, e12, c1, c2 = (e1 * e1).sum(1), (e2 * e2).sum(1), (e1 * e2).sum(1), (chord * e1).sum(1), (chord * e2).sum(1)
    det = np.maximum(e11 * e22 - e12 ** 2, 1e-20)
    a = np.stack([(c1 * e22 - c2 * e12) / det, (c2 * e11 - c1 * e12) / det], -1)
    lon, m = np.linalg.norm(chord, axis=1), size(dd, tt)
    stray, high = stray[who], high[who]
    ends = np.clip(np.minimum(x, 1 - x) * 5 + .25, 0, 1)
    w = wide[who] * (.5 + .5 * ends) * np.where(stray, .55, 1) * .8 ** oo
    # 颜色：顺着这一节取五下平均
    col, sum_ = 0, 0
    for s in (-.8, -.4, 0, .4, .8):
        cc, ww = A.color(q + dd * (s * lon / np.maximum(m, 1e-9))[:, None])
        col, sum_ = col + cc * ww[:, None], sum_ + ww
    col = col / np.maximum(sum_, 1e-3)[:, None]
    lost = sum_ < .5                                                                   # 伸出画边的那几节用同一根里面的颜色
    if lost.any():
        keep = np.zeros((n, 3))
        cnt = np.zeros(n)
        np.add.at(keep, who[~lost], col[~lost]), np.add.at(cnt, who[~lost], 1)
        col[lost] = (keep / np.maximum(cnt, 1)[:, None])[who[lost]]
    tone = (rng.normal(0, st.vary, n) + st.clump[1] * bumps(X[:, half] / st.clump[0], rng))[who] + st.deep * (high - .85)
    warm = rng.normal(0, st.vary * .25, n)[who]
    white = np.clip((col @ np.array([.299, .587, .114]) - .86) / .08, 0, 1)            # 画里的白高光是最后一笔，盖在最上面：这几节浮到外层，也不跟着深浅乱变
    col = np.clip(A.tame(col * (1 + tone * (1 - white))[:, None]) * (1 + warm[:, None] * np.array([1, 0, -1.2])), 0, 1)
    dens = st.alpha * (.35 + .65 * ends) * np.where(stray, .75, 1) * .8 ** oo * rng.uniform(.75, 1, n)[who]
    lift = lift + white * .5 * st.lift
    dim = np.ones(len(who)) if p.dim is None else (np.asarray(p.dim)[T[tt]] * np.clip(at, 0, 1)).sum(1)
    return (T[tt].astype(np.int32), at.astype("f4"), lift.astype("f4"), np.c_[a, rise].astype("f4"), w.astype("f4"), col.astype("f4"), dens.astype("f4"),
            (st.shine * rng.uniform(.4, 1.3, n)[who]).astype("f4"), np.clip(dim, 0, 1).astype("f4"), (who + first).astype(np.int32))


# ---------- 整个人 ----------
def grow(parts, mats, strands):
    """strands 是 {部件名的开头: Style（头发）或 yarn.Knit（毛线）}。返回 {部件名: Fur}；毛线部件的贴图同时换成印了同一套针脚的（改 mats）。
    parts 用母版尺寸的那一份：丝记的都是相对三角形的位置，体型调过、动起来都跟着走。"""
    import pickle
    from dataclasses import fields, replace
    import yarn
    want = {p.name: next(st for k, st in strands.items() if p.name.startswith(k)) for p in parts if any(p.name.startswith(k) for k in strands)}
    if not want:
        return {}
    h = hashlib.sha1(b"".join(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), k), "rb").read() for k in ("splat.py", "yarn.py")) + repr(sorted(want.items())).encode())
    for p in parts:
        h.update(p.name.encode() + repr(p.f).encode())
        for x in (p.v, p.uv, p.dim):
            h.update(b"-" if x is None else np.round(np.asarray(x, float), 6).astype("f4").tobytes())
        if p.name in want:
            h.update(open(getattr(want[p.name], "paint", None) or mats[p.mat].image, "rb").read())
    file = _cache(f"splat_{h.hexdigest()[:16]}.pkl")
    printed = {p.mat: f"{file[:-4]}_{p.name}.png" for p in parts if p.name in want and not isinstance(want[p.name], Style)}
    if os.path.exists(file):
        mats.update({k: replace(mats[k], image=q) for k, q in printed.items()})
        return pickle.load(open(file, "rb"))
    T = {p.name: triangles(p.f) for p in parts}
    paint, solid = {}, {}
    for p in parts:
        m, t = mats[p.mat], T[p.name]
        if p.name in want and isinstance(want[p.name], Style):
            A = paint[m.image] = paint.get(m.image) or Paint(m.image, want[p.name].calm)
            U = np.asarray(p.uv) * [A.w, A.h]
            U[:, 1] = A.h - U[:, 1]
            solid[p.name] = A.seen(U[t].mean(1) - .5) > .5
        else:
            solid[p.name] = np.full(len(t), not m.alpha and m.blend != "cutout")
    out = {}
    for hairy in (True, False):                                                        # 衣服被头发盖住的地方也要织：头发会飘开
        now = [p for p in parts if p.name in want and isinstance(want[p.name], Style) == hairy]
        rest = [p for p in parts if p not in now and mats[p.mat].kind != "hair" and solid[p.name].any()]
        if now:
            near = [(np.asarray(p.v, float), T[p.name], solid[p.name]) for p in now + rest]
            air = open_air(near, len(now), both=hairy, off=.0004 if hairy else .02)      # 里面的衬衫这时候还没收进毛衣里，会戳出来一点
            for p, a in zip(now, air):
                m = mats[p.mat]
                out[p.name] = hair(p, m, want[p.name], seen=a, paint=paint[m.image]) if hairy else yarn.grow(p, m, want[p.name], seen=a)
                if hairy:
                    F = out[p.name]
                    keep = ~under(F, np.asarray(p.v, float), near)
                    out[p.name] = replace(F, **{k.name: getattr(F, k.name)[keep] for k in fields(F) if isinstance(getattr(F, k.name), np.ndarray)})
                else:
                    yarn.bake(p, m, want[p.name], out[p.name], printed[p.mat])
    mats.update({k: replace(mats[k], image=q) for k, q in printed.items()})
    pickle.dump(out, open(f"{file}.{os.getpid()}", "wb"), 4)
    os.replace(f"{file}.{os.getpid()}", file)
    return out


# ---------- 预览 ----------
WORN = {}                                                                              # 物体名 -> Fur


def linear(c):
    return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)


def shaded(F, dim, N, A, view, key, base, shade, under, flat):
    """每一节的颜色（线性）：和 toon() 一样乘明暗两色，交界放宽，再加顺着发丝的高光。"""
    unit = lambda x: x / np.maximum(np.linalg.norm(x, axis=1, keepdims=True), 1e-12)
    s = np.clip(((N @ key) + F.st.soft) / (2 * F.st.soft), 0, 1)
    s = (s * s * (3 - 2 * s))[:, None]
    c = linear(F.tint) * (shade * (1 - s) + base * s) * (under * (1 - dim[:, None]) + dim[:, None])
    if F.lean is not None:                                                                  # 圆的毛线：朝光那边亮一点，背光那边暗一点
        c = c * (1 + F.st.relief * ((N - flat) @ key))[:, None]
    h = np.random.default_rng(3).normal(0, 1, F.strand.max() + 1)[F.strand]
    t = unit(unit(A) + N * (.10 + .07 * h)[:, None])
    th = (t * unit(key + view)).sum(1)
    glow = np.clip(1 - th * th, 0, 1) ** 90 * np.clip((N * view).sum(1) * 1.6, 0, 1) * s[:, 0] * F.shine * dim * np.clip(.35 + .8 * h, 0, 1.6)
    hue = linear(F.tint)
    top = np.maximum(hue ** .7 * 1.05, c)                                                   # 高光是同一个颜色亮上去，不是盖一层白
    return c + np.clip(glow, 0, .75)[:, None] * (top - c)


def quads(P, A, W, view):
    """每一节摊成一张小片：长边顺着发丝，短边和视线垂直。返回 (4n,3) 顶点。"""
    side = np.cross(A, view)
    side /= np.maximum(np.linalg.norm(side, axis=1, keepdims=True), 1e-12)
    a, b = A * REACH, side * (W * REACH)[:, None]
    return np.stack([P - a - b, P + a - b, P + a + b, P - a + b], 1).reshape(-1, 3)


def draw(cam, bias=.0012):
    """把 WORN 里的细丝按这台镜头画成临时物体，返回这些物体，出完图删。"""
    import bpy
    import look
    made = []
    if not WORN:
        return made
    deps = bpy.context.evaluated_depsgraph_get()
    M = np.array(cam.matrix_world)
    back, eye = M[:3, 2], M[:3, 3]
    s = bpy.context.scene
    px = (cam.data.ortho_scale if cam.data.type == "ORTHO" else 0) / max(s.render.resolution_x, s.render.resolution_y)
    for name, F in WORN.items():
        ob = bpy.data.objects.get(name)
        if ob is None or ob.hide_render:
            continue
        e = ob.evaluated_get(deps)
        me = e.to_mesh()
        n = len(ob.data.vertices)
        v = np.empty(len(me.vertices) * 3, "f4")
        me.vertices.foreach_get("co", v)
        nl = np.empty(len(me.loops) * 3, "f4")
        me.corner_normals.foreach_get("vector", nl)
        vi = np.empty(len(me.loops), "i4")
        me.loops.foreach_get("vertex_index", vi)
        e.to_mesh_clear()
        L = len(ob.data.loops)
        nv = np.zeros((n, 3))
        nv[vi[:L]] = nl.reshape(-1, 3)[:L]
        if ob.data.attributes.get("stand"):                                            # 预览里切细过的发片，见 parts.sift
            stand = np.empty(n, "i4")
            ob.data.attributes["stand"].data.foreach_get("value", stand)
            nv = nv[stand]
        W4 = np.array(ob.matrix_world)
        v = v.reshape(-1, 3)[:n] @ W4[:3, :3].T + W4[:3, 3]
        nv = nv @ W4[:3, :3].T
        Q = v[F.tri]
        N = (nv[F.tri] * np.clip(F.at, 0, 1)[..., None]).sum(1)
        N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9)
        P = (Q * F.at[..., None]).sum(1)
        view = np.broadcast_to(back, P.shape) if cam.data.type == "ORTHO" else (eye - P) / np.linalg.norm(eye - P, axis=1, keepdims=True)
        e1, e2, flat = Q[:, 1] - Q[:, 0], Q[:, 2] - Q[:, 0], N
        up = N                                                                         # 毛线绕着平滑的法线起伏；发丝记的是三角面自己的法线，弯折的地方两条差得很远
        if F.lean is None:
            up = np.cross(e1, e2)
            up /= np.maximum(np.linalg.norm(up, axis=1, keepdims=True), 1e-15)
        two = F.inner is not None
        away = (N * view).sum(1) < 0 if two else np.zeros(len(P), bool)
        P = P + up * (F.lift * (np.where((up * view).sum(1) < 0, -1, 1) if two else 1))[:, None]
        if F.lean is not None:
            N = N + e1 * F.lean[:, :1] + e2 * F.lean[:, 1:]
            N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9)
        A = e1 * F.axis[:, :1] + e2 * F.axis[:, 1:2] + up * F.axis[:, 2:]
        size = px if px else np.linalg.norm(eye - P, axis=1) * (cam.data.sensor_width / cam.data.lens) / s.render.resolution_x
        m = bpy.data.materials[F.mat]
        key = np.array(m.node_tree.nodes["key"].inputs[1].default_value)
        dim = np.where(away, np.minimum(F.dim, 1 - F.inner), F.dim) if F.inner is not None else F.dim
        col = shaded(F, dim, N, A, view, key, *(np.array(look.srgb(m[k])[:3]) for k in ("base", "shade")), np.array(look.srgb(m.get("under") or "#FFFFFF")[:3]), flat)
        wide = np.maximum(F.wide, .45 * size)                                          # 比像素还细的丝画成一个像素粗，按比例淡掉
        face = (N * view).sum(1)
        dens = F.dens * F.wide / wide * np.clip(((np.abs(face) if two else face) + .25) / .3, 0, 1)
        o = np.lexsort((F.lift, np.zeros(len(P))))
        o = o[dens[o] > .01]
        made.append(_mesh(quads(P[o] + view[o] * bias, A[o], wide[o], view[o]), col[o], dens[o], "splat_" + name))
    return made


def _mesh(v, col, dens, name):
    import bpy
    n = len(col)
    me = bpy.data.meshes.new(name)
    me.vertices.add(4 * n), me.loops.add(4 * n), me.polygons.add(n)
    me.vertices.foreach_set("co", v.astype("f4").ravel())
    me.loops.foreach_set("vertex_index", np.arange(4 * n, dtype="i4"))
    me.polygons.foreach_set("loop_start", np.arange(0, 4 * n, 4, dtype="i4"))
    me.update(calc_edges=True)
    uv = np.tile(np.array([(-1, -1), (1, -1), (1, 1), (-1, 1)], "f4") * REACH, (n, 1))
    me.uv_layers.new(name="r").data.foreach_set("uv", uv.ravel())
    at = me.attributes.new("tint", "FLOAT_COLOR", "POINT")
    at.data.foreach_set("color", np.repeat(np.c_[col, dens], 4, 0).astype("f4").ravel())
    me.materials.append(_material())
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def _material():
    import bpy
    m = bpy.data.materials.get("splat")
    if m:
        return m
    m = bpy.data.materials.new("splat")
    m.use_nodes = True
    m.use_fake_user = True
    nt = m.node_tree
    nt.nodes.clear()
    new = lambda k: nt.nodes.new("ShaderNode" + k)
    uv, r2, half, bell, tint, a, em, tr, ms, out = new("UVMap"), new("VectorMath"), new("Math"), new("Math"), new("Attribute"), new("Math"), new("Emission"), new("BsdfTransparent"), new("MixShader"), new("OutputMaterial")
    uv.uv_map, tint.attribute_name, r2.operation = "r", "tint", "DOT_PRODUCT"
    half.operation, half.inputs[1].default_value, bell.operation, a.operation = "MULTIPLY", -.5, "EXPONENT", "MULTIPLY"
    nt.links.new(uv.outputs[0], r2.inputs[0]), nt.links.new(uv.outputs[0], r2.inputs[1])
    nt.links.new(r2.outputs["Value"], half.inputs[0]), nt.links.new(half.outputs[0], bell.inputs[0])
    nt.links.new(bell.outputs[0], a.inputs[0]), nt.links.new(tint.outputs["Alpha"], a.inputs[1])
    nt.links.new(tint.outputs["Color"], em.inputs["Color"])
    nt.links.new(a.outputs[0], ms.inputs["Fac"]), nt.links.new(tr.outputs[0], ms.inputs[1]), nt.links.new(em.outputs[0], ms.inputs[2])
    nt.links.new(ms.outputs[0], out.inputs["Surface"])
    m.surface_render_method = "BLENDED"
    m.use_transparency_overlap = True
    return m
