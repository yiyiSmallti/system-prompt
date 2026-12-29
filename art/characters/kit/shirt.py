"""衬衫、翻领、蝴蝶结、口袋、徽章。

    import shirt
    parts = shirt.build(b)            # [Part]，参数见 Style
    specs = shirt.mats(texdir)        # 同一套 Style 要传同一个 st

内部用厘米。只做母版身体；别的体型由 shape.py 拉伸。
身体和袖子是一张网：先铺在离身体一定松量的等距面上，展平成纸样，再按纸样上的折痕表同时推形体、画影子。
"""
import os
from dataclasses import dataclass, field

import numpy as np
from scipy.interpolate import CubicSpline, PchipInterpolator
from scipy.ndimage import map_coordinates

import body as B
import mesh
import parts as PT


@dataclass
class Style:
    white: str = "#FFFFFF"
    white_shade: str = "#D0D1E6"
    white_ink: str = "#57536F"
    bow: str = "#9CC8EE"
    bow_deep: str = "#7FB4F2"
    bow_shade: str = "#B0C0F0"
    bow_ink: str = "#33457A"
    badge: str = "#3FBF7F"
    badge_ink: str = "#1D5A41"
    ease: float = 1.0                 # 松量倍数
    shoulder: float = .5              # 肩头垫高几厘米，手臂垂下来肩更方。.5 能穿在开衫里；不穿外衣时给 1.2 更像夏装设定图
    pouch: float = 1.0                # 腰上鼓出多少
    fold: float = 1.0                 # 折痕起伏
    vee: float = 131.75               # 领口敞到多低
    cuff_end: float = 56.6            # 袖口到哪（沿手臂，离中线的距离）；开衫的袖口在 55.7
    cuff_len: float = 5.6
    cuff: tuple = (3.33, .90)         # 袖口的前后半深：上口、往下口再张开多少
    buttons: tuple = (125.3, 120.7, 116.1, 111.6, 107.6)
    bow_size: float = 1.0
    bow_z: float = 130.55             # 结心高度
    bow_up: float = 0.0               # 两片翼往上抬几度
    bow_tail: float = 1.0             # 两条垂带的长短
    leaf: float = 1.0                 # 领面多长，1 是普通学生领
    stand: float = 0.0                # 领口前面那头再高几厘米
    sleeve_ease: tuple = ()           # 袖子的松量自己给：((离中线, 厘米), …)，不写用 Ease.SLEEVE 乘 ease
    with_bow: bool = True
    with_pocket: bool = True
    with_badge: bool = True


# ---- 小工具 -----------------------------------------------------------------------------------------
PAD = .2                                 # 垫肩留几成：垫足了，手臂垂下来肩头鼓成圆包，显得大一号；设定图是一条斜线顺下来
CALM = .55                               # 折痕的起伏和深浅留几成，又深又多像布堆在身上


def step(a, b, x):
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def table(xs, ys):
    f = PchipInterpolator(xs, ys)
    return lambda x: f(np.clip(x, xs[0], xs[-1]))


def smin(a, b, k):
    h = np.clip(.5 + .5 * (b - a) / k, 0, 1)
    return b + (a - b) * h - k * h * (1 - h)


def smax(a, b, k):
    return -smin(-a, -b, k)


def unit(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


def arclen(p):
    return np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])


def along(p, t):
    """折线上按弧长比例 t 取点。"""
    s = arclen(p)
    t = np.asarray(t) * s[-1]
    return np.stack([np.interp(t, s, p[:, i]) for i in range(p.shape[1])], -1)


def spline(pts, t):
    """过点的光滑曲线，t 是弧长比例。"""
    return along(mesh.catmull(np.asarray(pts, float), 240), t)


def normals(v, f):
    """顶点法线（面积加权）。"""
    v = np.asarray(v, float)
    n = np.zeros_like(v)
    q = np.array([list(k) + [k[-1]] * (4 - len(k)) for k in f])
    c = np.cross(v[q[:, 2]] - v[q[:, 0]], v[q[:, 3]] - v[q[:, 1]])
    t = q[:, 2] == q[:, 3]
    c[t] = np.cross(v[q[t, 1]] - v[q[t, 0]], v[q[t, 2]] - v[q[t, 0]])
    for i in range(4):
        m = ~t if i == 3 else slice(None)
        np.add.at(n, q[m, i], c[m])
    return unit(n)


# ---- 身体的距离场 -----------------------------------------------------------------------------------
class Form:
    """躯干、手臂、脖子圆滑并成的距离场（厘米）。腋下并得宽，布横跨过去；肩头并得窄。"""
    LO, HI, H = np.array([-3., -18., 96.]), np.array([60., 18., 146.]), .5

    def __init__(self, b):
        self.b = b
        self.top = b.torso[:, 0].max()
        lo, hi = self.LO.copy(), self.HI.copy()
        lo[2], hi[2] = b.torso[:, 0].min() + 18, self.top + 10
        hi[0] = b.arm[:, 0].max() + 8
        self.lo = lo
        P = np.stack(np.meshgrid(*[np.arange(l, h + 1e-6, self.H) for l, h in zip(lo, hi)], indexing="ij"), -1)
        ax, az = b.arm[:, 0].min(), b.joints["Arm"][2] * 100
        t = smax(self._dist(self._torso, P), P[..., 2] - self.top + .1, 1.2)
        a = smax(self._dist(self._arm, P), ax - np.abs(P[..., 0]), 1.)
        n = smax(self._dist(self._neck, P), b.neck[:, 0].min() - P[..., 2], 1.)
        k = 1.4 + 3.8 * step(az + 1, az - 6, P[..., 2])
        self.D = smin(smin(t, a, k), n, 2.2)
        self.G = np.stack(np.gradient(self.D, self.H), 0)

    def _torso(self, p):
        q = self.b._t(np.clip(p[..., 2], self.b.torso[:, 0].min(), self.top))
        w, f, bk, y0 = np.moveaxis(q, -1, 0)
        dy = p[..., 1] - y0
        return ((np.abs(p[..., 0]) / w) ** 2.25 + (np.abs(dy) / np.where(dy < 0, f, bk)) ** 2.25 + 1e-9) ** (1 / 2.25)

    def _arm(self, p):
        a = self.b.arm[:, 0]
        rz, ry, cz, cy = np.moveaxis(self.b._a(np.clip(np.abs(p[..., 0]), a.min(), a.max())), -1, 0)
        return np.sqrt(((p[..., 1] - cy) / ry) ** 2 + ((p[..., 2] - cz) / rz) ** 2 + 1e-9)

    def _neck(self, p):
        a = self.b.neck[:, 0]
        rx, ry, cy = np.moveaxis(self.b._n(np.clip(p[..., 2], a.min(), a.max())), -1, 0)
        return np.sqrt((p[..., 0] / rx) ** 2 + ((p[..., 1] - cy) / ry) ** 2 + 1e-9)

    @staticmethod
    def _dist(fn, P, h=.06):
        g = 0
        for i in range(3):
            e = np.zeros(3)
            e[i] = h
            g = g + ((fn(P + e) - fn(P - e)) / (2 * h)) ** 2
        return (fn(P) - 1) / np.sqrt(g + 1e-12)

    def at(self, p):
        """返回 (离身体多远, 朝外方向)。"""
        x = np.asarray(p, float).copy()
        sg = np.where(x[..., 0] < 0, -1., 1.)
        x[..., 0] = np.abs(x[..., 0])
        c = ((x - self.lo) / self.H).reshape(-1, 3).T
        get = lambda a: map_coordinates(a, c, order=1, mode="nearest").reshape(x.shape[:-1])
        g = np.stack([get(self.G[i]) for i in range(3)], -1)
        g[..., 0] *= sg
        return get(self.D), g

    def put(self, p, off, n=8, free=(1, 1, 1)):
        """把点沿梯度推到离身体 off 厘米处；free 限制能动的轴。"""
        p = np.asarray(p, float).copy()
        for _ in range(n):
            d, g = self.at(p)
            g = g * np.array(free, float)
            p += (((off(p) if callable(off) else off) - d) / np.maximum((g * g).sum(-1), .08))[..., None] * g
        return p

    def front(self, x, z, off=.9):
        """正面投影 (x,z) 处、离身体 off 的 y。"""
        x, z = np.broadcast_arrays(np.asarray(x, float), np.asarray(z, float))
        a, c = np.full(x.shape, -17.5), np.full(x.shape, 1.0)
        for _ in range(26):
            m = (a + c) / 2
            d, _ = self.at(np.stack([x, m, z], -1))
            a, c = np.where(d > off, m, a), np.where(d > off, c, m)
        return (a + c) / 2


# ---- 展平：把一片布摊成纸样（厘米），折痕和贴图都在纸样上画 -------------------------------------------
def flatten(v, f, init, rounds=24):
    """ARAP 展平。init 是 (n,2) 初值。"""
    from scipy.sparse import coo_matrix
    from scipy.sparse.linalg import splu
    v = np.asarray(v, float)
    T = []
    for q in f:
        if len(q) == 3:
            T.append(q)
        else:
            a, b, c, d = q
            T += [[a, b, c], [a, c, d], [a, b, d], [b, c, d]]
    T = np.array(T)
    e1 = v[T[:, 1]] - v[T[:, 0]]
    e2 = v[T[:, 2]] - v[T[:, 0]]
    x = unit(e1)
    nn = unit(np.cross(e1, e2))
    y = np.cross(nn, x)
    L = np.zeros((len(T), 3, 2))
    L[:, 1, 0] = (e1 * x).sum(1)
    L[:, 2, 0], L[:, 2, 1] = (e2 * x).sum(1), (e2 * y).sum(1)
    n, I, J, W, own = len(v), [], [], [], []
    for k in range(3):
        a, b, c = k, (k + 1) % 3, (k + 2) % 3
        u, w = L[:, a] - L[:, c], L[:, b] - L[:, c]
        cot = (u * w).sum(1) / np.maximum(np.abs(u[:, 0] * w[:, 1] - u[:, 1] * w[:, 0]), 1e-9)
        I.append(T[:, a]), J.append(T[:, b]), W.append(np.clip(cot, .05, 6)), own.append((a, b))
    A = coo_matrix((np.concatenate([w for w in W] * 2), (np.concatenate(I + J), np.concatenate(J + I))), (n, n)).tocsr()
    lap = -A
    lap.setdiag(np.asarray(A.sum(1)).ravel() + 1e-6)
    lu = splu(lap.tocsc())
    q = np.asarray(init, float).copy()
    for _ in range(rounds):
        S = np.zeros((len(T), 2, 2))
        for (a, b), w in zip(own, W):
            S += w[:, None, None] * (L[:, a] - L[:, b])[:, :, None] * (q[T[:, a]] - q[T[:, b]])[:, None, :]
        ang = np.arctan2(S[:, 0, 1] - S[:, 1, 0], S[:, 0, 0] + S[:, 1, 1])
        c, s = np.cos(ang), np.sin(ang)
        rhs = 1e-6 * q
        for (a, b), w, i, j in zip(own, W, I, J):
            d = L[:, a] - L[:, b]
            r = np.stack([c * d[:, 0] - s * d[:, 1], s * d[:, 0] + c * d[:, 1]], -1) * w[:, None]
            np.add.at(rhs, i, r), np.add.at(rhs, j, -r)
        q = np.stack([lu.solve(rhs[:, 0]), lu.solve(rhs[:, 1])], -1)
    return q


# ---- 有厚度的片：领子、蝴蝶结都用它 ----------------------------------------------------------------
def sheet(G, th, uv, wrap=False, borders=(1, 1, 1, 1), N=None, hem=0.):
    """中面 G (m,n,3)，朝外是 di x dj -> 外面 + 里面 + 圆边。uv (m,n,2)，厘米。
    borders: i=0, i=m-1, j=0, j=n-1 四条边要不要收口；hem：不做里面，边直接往下插这么深（贴着别的布的细带用）。返回 (v, f, uv, 是不是里面)。"""
    m, n, _ = G.shape
    di = (np.roll(G, -1, 0) - np.roll(G, 1, 0)) / 2 if wrap else np.gradient(G, axis=0)
    dj = np.gradient(G, axis=1)
    N = unit(np.cross(di, dj)) if N is None else N
    th, drop = [np.broadcast_to(np.asarray(a, float), (m, n))[..., None] for a in (th, hem)]
    low = drop.any()
    v, u = [(G + N * th / 2).reshape(-1, 3), (G - N * th / 2).reshape(-1, 3)], [uv.reshape(-1, 2)] * 2
    k, F = [np.zeros(m * n), np.ones(m * n)], []
    ids = [np.arange(m * n).reshape(m, n), np.arange(m * n).reshape(m, n) + m * n]
    cnt = 2 * m * n
    for lay in (0, 1)[:1 if low else 2]:
        I = ids[lay]
        for i in range(m if wrap else m - 1):
            for j in range(n - 1):
                q = [I[i, j], I[(i + 1) % m, j], I[(i + 1) % m, j + 1], I[i, j + 1]]
                F.append(q[::-1] if lay else q)
    # 收边是连着外面的一条：外沿 -> 正中 -> 里沿。接缝留在里沿，描边和高光在外面看不到断口
    end = {}
    for e, sl in enumerate(((0, slice(None)), (-1, slice(None)), (slice(None), 0), (slice(None), -1))):
        if not borders[e] or (wrap and e < 2):
            continue
        out = unit((di if e < 2 else dj)[sl]) * (1 if e % 2 else -1)
        t = th[sl]
        du = np.zeros((len(t), 2))
        du[:, e // 2] = (1 if e % 2 else -1) * t[:, 0]
        col = [ids[0][sl], np.arange(cnt, cnt + len(t)), np.arange(cnt + len(t), cnt + 2 * len(t))]
        cnt += 2 * len(t)
        v += [G[sl] + out * t * .5, G[sl] - N[sl] * drop[sl] if low else (G - N * th / 2)[sl]]
        u += [uv[sl] + du * .3, uv[sl] + du * .5]
        k.append(np.zeros(2 * len(t)))
        for p, q in zip(col[:-1], col[1:]):
            for a in range(len(t) if (wrap and e > 1) else len(t) - 1):
                b = (a + 1) % len(t)
                r = [p[a], p[b], q[b], q[a]]
                F.append(r if e in (0, 3) else r[::-1])
        end[e] = col[1:]
    v = np.concatenate(v)
    for a in (0, 1):
        for b in (2, 3):
            if a in end and b in end:
                ci, cj = -1 if a else 0, -1 if b == 3 else 0
                for lay, tip in ((0, ids[0][ci, cj]), (1, end[a][1][cj])):
                    q = [tip, end[a][0][cj], end[b][0][ci]]
                    way = di[ci, cj] * (1 if a else -1) + dj[ci, cj] * (1 if b == 3 else -1) + N[ci, cj] * (-1 if lay else 1)
                    F.append(q if np.cross(v[q[1]] - v[q[0]], v[q[2]] - v[q[0]]) @ way > 0 else q[::-1])
    return v, F, np.concatenate(u), np.concatenate(k)


# ---- 折痕 -------------------------------------------------------------------------------------------
@dataclass
class Fold:
    """一块折影：坐标系 at 里的多边形，第一个点是根（布被扯住、最深的一头）。形体也按它往里凹。
    at：f 正面投影 (x,z)；b 背面投影 (x,z)；p 腰上的鼓包 (绕身体的角度, 第几行)，右半身角度写负的，行 2 是收进裙腰的地方、5 是脊线；s 袖子 (离中线距离, 绕手臂的角度)。"""
    at: str
    pts: tuple
    tone: float = .5                  # 根部深浅
    to: float = None                  # 最远处的深浅，不写就和根部一样
    line: float = 0.0                 # 从根起描多长一笔线（厘米）；正的沿 pts 的顺序，负的走另一边
    h: float = 0.0                    # 往里凹多少厘米
    soft: float = .10                 # 边缘晕开多少厘米
    open: bool = False                # 根不挨着缝或转折，落在空处：根那头也收细、淡掉


def drop(p0, p1, w, bend=0.):
    """一头尖一头圆的折影：从根 p0 到圆头 p1；w 是最宽处的半宽（向量），bend 是往 w 那边弯出去几倍半宽。"""
    p0, p1, w = [np.asarray(a, float) for a in (p0, p1, w)]
    s = np.array([[.20, .20], [.42, .52], [.64, .84], [.82, 1.0], [.94, .76]])
    mid = [p0 + (p1 - p0) * t + w * bend * np.sin(np.pi * t) for t, _ in s]
    return np.array([p0, *(m + w * k for m, (_, k) in zip(mid, s)), p1, *(m - w * k for m, (_, k) in list(zip(mid, s))[::-1])])


# 位置和形状照着短袖那版设定图描的：大块淡影做体积，少数几块深的收成一笔线
# 袖子角度：0 朝身体（手臂放下时的内侧），90 朝前，180 朝外（肩头那一面），270 朝后
FOLDS = [
    # ---- 前面，她的右半边（-X）----
    Fold("f", ((-12.2, 110.6), (-10.7, 113.3), (-9.7, 115.4), (-8.6, 117.5), (-7.7, 119.5), (-7.4, 120.9), (-8.0, 122.0), (-8.7, 121.2),
               (-9.2, 119.5), (-9.9, 117.2), (-10.8, 114.8), (-11.5, 112.4)), .95, .30, 7.0, .30),
    Fold("f", ((-9.9, 107.9), (-7.8, 109.2), (-6.2, 110.6), (-4.9, 111.8), (-4.9, 114.5), (-5.1, 118.2), (-5.4, 120.6), (-5.9, 119.5), (-6.8, 117.2),
               (-7.9, 114.5), (-9.1, 111.6), (-9.8, 109.2)), .30, .18, 0, .20),
    Fold("f", ((-7.0, 108.9), (-5.2, 109.9), (-3.2, 111.1), (-1.4, 112.4), (-1.4, 113.4), (-2.0, 113.9), (-2.8, 113.3), (-4.3, 111.7), (-5.6, 110.2)),
         .34, .54, 0, .18),
    Fold("f", ((-3.5, 119.4), (-2.8, 119.9), (-1.6, 119.2), (-1.4, 117.6), (-2.0, 116.5), (-2.8, 115.2), (-3.3, 116.5), (-3.7, 118.1)), .18),
    Fold("f", ((-11.7, 114.6), (-11.0, 115.0), (-10.7, 117.2), (-9.9, 119.7), (-10.0, 121.3), (-11.8, 120.1), (-12.1, 117.7)), .20, .12),
    Fold("f", ((-12.7, 108.4), (-11.6, 108.3), (-10.2, 110.0), (-10.6, 111.2), (-11.9, 109.9)), .16),
    # ---- 前面，她的左半边（+X）----
    Fold("f", ((1.4, 108.8), (2.6, 109.6), (3.9, 110.5), (5.6, 111.5), (6.6, 112.2), (7.2, 113.7), (8.2, 115.4), (9.4, 117.6), (10.2, 120.6), (10.1, 122.2),
               (9.0, 121.4), (7.6, 119.4), (6.2, 117.4), (5.1, 115.0), (4.2, 113.1), (3.2, 112.0), (1.4, 111.0)), .52, .13, 0, .16),
    Fold("f", ((2.3, 115.1), (3.0, 115.4), (4.3, 117.0), (5.4, 119.2), (5.6, 120.6), (3.7, 120.0), (2.5, 118.0), (2.2, 116.6)), .18),
    Fold("f", ((1.4, 118.4), (2.4, 119.1), (3.0, 120.3), (1.4, 119.4)), .20),
    Fold("f", ((8.0, 111.7), (8.9, 110.3), (9.9, 109.1), (11.2, 108.0), (11.8, 108.2), (11.2, 109.1), (10.3, 110.1), (9.6, 111.1), (9.4, 111.8), (10.0, 113.1),
               (11.0, 114.7), (11.8, 116.4), (11.1, 116.7), (10.2, 115.6), (9.2, 113.8), (8.5, 112.7)), .85, .22, 1.8, .20),
    Fold("f", ((11.3, 108.7), (11.7, 110.0), (12.2, 111.8), (12.5, 114.0), (12.0, 112.6), (11.3, 110.6)), .75, .35, 3.0),
    Fold("f", ((3.8, 108.7), (4.6, 108.4), (6.7, 108.1), (9.0, 108.0), (9.2, 108.6), (8.2, 109.4), (7.1, 110.7), (5.4, 109.7)), .48, .16, 0, .12),
    Fold("f", ((10.0, 117.6), (11.8, 117.6), (12.2, 120.8), (11.2, 121.8), (10.6, 119.8)), .26, .12),
    # ---- 前胸上方、袖窿边 ----
    Fold("f", ((-12.4, 124.2), (-11.7, 126.4), (-11.1, 128.6), (-10.9, 130.6), (-11.2, 132.0), (-11.8, 132.2), (-12.1, 131.0), (-12.2, 128.8), (-12.3, 126.5)),
         .90, .34, 4.2, .16),
    Fold("f", ((12.4, 124.2), (12.2, 126.6), (12.3, 129.0), (12.2, 130.8), (11.9, 132.2), (11.3, 131.6), (10.9, 129.4), (11.6, 127.0)), .85, .32, -4.2, .16),
    Fold("f", ((-8.2, 128.4), (-7.2, 128.8), (-6.6, 131.0), (-5.9, 133.0), (-7.2, 133.4), (-8.4, 131.6)), .16),
    Fold("f", ((8.2, 134.4), (9.3, 134.3), (10.6, 132.4), (10.9, 130.2), (9.7, 130.4), (8.7, 132.4)), .16),
    # ---- 背：腰中间往肩胛撑开，左右两块形状不同 ----
    Fold("b", ((-2.4, 111.6), (-3.0, 110.2), (-4.4, 109.4), (-7.1, 108.5), (-9.4, 108.2), (-7.9, 109.7), (-6.0, 111.2), (-5.2, 112.1), (-6.0, 114.5),
               (-6.9, 116.7), (-7.6, 115.2), (-8.2, 113.4), (-8.8, 112.3), (-9.0, 113.9), (-8.8, 117.7), (-8.5, 120.4), (-8.0, 122.4), (-7.1, 120.4),
               (-6.0, 118.0), (-4.5, 115.2), (-3.2, 112.9)), .56, .20, 2.2, .20),
    Fold("b", ((1.6, 111.2), (3.2, 112.6), (4.3, 115.0), (5.6, 118.0), (7.0, 121.0), (7.8, 122.4), (8.2, 119.8), (7.6, 116.4), (6.2, 113.4), (4.4, 111.4)),
         .52, .18, 0, .20),
    Fold("b", ((2.6, 109.6), (5.4, 110.6), (7.6, 112.2), (8.9, 113.8), (9.2, 111.8), (10.6, 108.6), (7.6, 108.3), (4.6, 108.7)), .40, .16, 0, .14),
    Fold("b", ((11.1, 109.7), (10.3, 111.2), (9.4, 113.4), (9.3, 117.2), (9.6, 123.2), (10.2, 121.2), (10.9, 119.5), (11.7, 118.8), (12.6, 120.9), (12.4, 117.2),
               (12.0, 113.4)), .85, .22, 4.6, .22),
    Fold("b", ((-11.7, 109.1), (-12.2, 112.9), (-12.6, 119.3), (-12.6, 124.1), (-11.4, 120.4), (-10.3, 121.8), (-9.5, 125.2), (-9.4, 121.4), (-9.6, 118.0),
               (-10.0, 113.4), (-11.0, 110.6)), .85, .22, -5.0, .22),
    Fold("b", ((-.9, 109.4), (-2.0, 109.4), (-2.4, 111.2), (-2.0, 112.0)), .36, .5),
    Fold("b", ((7.8, 128.6), (5.1, 128.6), (5.3, 124.6), (5.7, 121.8), (6.8, 124.4)), .32, .14),
    Fold("b", ((-4.0, 128.55), (-6.1, 128.6), (-5.7, 126.2), (-4.9, 124.0), (-4.2, 126.2)), .32, .14),
    Fold("b", ((-9.8, 128.6), (-11.0, 128.6), (-10.9, 126.2), (-10.5, 124.2), (-10.0, 126.4)), .40, .2),
    Fold("b", ((4.1, 135.2), (2.3, 133.2), (1.1, 130.2), (1.9, 129.9), (3.1, 132.2), (4.6, 134.5)), .16, .10),
    Fold("b", ((-4.1, 134.9), (-2.4, 132.4), (-1.0, 130.2), (-1.8, 129.8), (-3.2, 131.8), (-4.6, 134.3)), .12, .16),
    Fold("b", ((-7.1, 135.2), (-8.4, 134.0), (-10.2, 131.0), (-9.3, 130.6), (-8.0, 132.6)), .16, .08),
    Fold("b", ((7.0, 135.2), (8.0, 134.4), (9.9, 132.4), (10.2, 130.6), (8.6, 131.5)), .10, .18),
    Fold("b", ((12.5, 124.6), (12.2, 127.0), (12.0, 129.6), (11.9, 131.8), (11.3, 132.2), (11.0, 131.0), (11.3, 129.0), (11.9, 126.8)), .85, .3, 4.2, .14),
    Fold("b", ((-12.4, 124.8), (-12.2, 127.6), (-11.8, 129.8), (-11.6, 131.8), (-10.9, 131.9), (-10.4, 130.4), (-10.8, 128.8), (-11.6, 127.0)), .85, .3, 4.2, .14),
    # ---- 腰上鼓包：布在脊线底下往里收，露出一块块背光的小三角 ----
    Fold("p", ((29, 4.2), (22, 4.9), (16, 5.0), (12, 5.15), (8, 5.0), (4.5, 4.9), (4.5, 2.4), (18, 2.4)), 1., .85, 6.5),
    Fold("p", ((46, 4.3), (53, 4.9), (59, 5.2), (65, 4.9), (75, 4.3), (66, 3.5), (54, 3.5)), .85, .45),
    Fold("p", ((97, 4.2), (105, 4.9), (111, 5.2), (117, 4.9), (127, 4.2), (117, 3.4), (105, 3.4)), .85, .45),
    Fold("p", ((143, 4.1), (152, 4.8), (161, 5.15), (168, 4.9), (178, 4.8), (178, 2.4), (156, 2.4)), .95, .85, 6.5),
    Fold("p", ((-33, 4.0), (-25, 4.8), (-20, 5.0), (-14, 5.2), (-9, 5.0), (-4.5, 4.8), (-4.5, 3.6), (-14, 3.7), (-24, 3.7)), .60, .85, 3.0),
    Fold("p", ((-46, 4.2), (-54, 4.9), (-61, 5.2), (-67, 4.9), (-77, 4.3), (-69, 3.5), (-56, 3.4)), .85, .45),
    Fold("p", ((-100, 4.2), (-107, 4.9), (-114, 5.2), (-120, 4.9), (-130, 4.2), (-121, 3.4), (-108, 3.4)), .85, .45),
    Fold("p", ((-145, 4.1), (-154, 4.8), (-163, 5.15), (-170, 4.9), (-178, 4.8), (-178, 2.4), (-158, 2.4)), .95, .85, 6.0),
    # ---- 袖子：袖窿前后各一块，尖头顺着胳膊收到腋下 ----
    Fold("s", ((27.4, 84), (23.6, 96), (19.8, 110), (17.0, 124), (15.4, 138), (15.2, 150), (16.4, 154), (18.4, 143), (21.4, 125), (24.6, 105)), .80, .28, 6.5, .22, open=True),
    Fold("s", ((26.4, 276), (23.0, 262), (19.4, 250), (16.9, 236), (15.4, 222), (15.2, 210), (16.4, 206), (18.4, 215), (21.0, 233), (23.8, 253)), .78, .28, 6.5, .20, open=True),
    Fold("s", ((15.4, 36), (18.4, 54), (22.4, 65), (26.4, 73), (28.0, 70), (26.8, 60), (22.6, 47), (18.6, 34)), .80, .26, 4.5, .24),
    Fold("s", ((16.0, 322), (18.8, 304), (22.6, 295), (26.0, 289), (27.4, 293), (26.2, 303), (22.6, 313), (19.0, 324)), .75, .26, -4.0, .22),
    Fold("s", ((18.2, 186), (22.4, 189), (28.2, 196), (29.0, 186), (24.0, 180)), .16, .20),
    Fold("s", ((18.8, 172), (24.0, 172), (28.4, 164), (27.6, 154), (23.0, 160)), .16, .14),
    # 肘：内侧上下各一块往外散，外侧横着一道，左右错开，不要排成一圈放射
    Fold("s", ((31.0, 4), (30.4, 36), (29.4, 66), (28.4, 90), (27.2, 104), (26.2, 98), (27.0, 68), (29.0, 32)), .95, .28, 4.6, .32),
    Fold("s", ((33.4, 6), (34.6, 34), (36.4, 60), (38.4, 84), (40.0, 96), (40.6, 86), (39.2, 60), (36.2, 28)), .90, .26, 4.2, .30),
    Fold("s", ((35.0, 262), (34.4, 226), (33.6, 190), (32.8, 156), (32.0, 124), (31.4, 98), (30.8, 128), (31.2, 160), (32.2, 196), (33.6, 232)), .72, .40, 5.0, .22, open=True),
    Fold("s", ((36.8, 258), (36.0, 230), (35.4, 206), (35.0, 186), (34.6, 206), (35.2, 232)), .50, .24, 2.6, .10, open=True),
    Fold("s", ((31.2, 354), (30.4, 326), (29.2, 300), (28.2, 278), (27.0, 268), (26.6, 280), (27.6, 306), (29.6, 334)), .85, .26, 3.6, .26),
    Fold("s", ((34.2, 352), (35.6, 326), (37.2, 302), (38.6, 284), (40.0, 276), (40.2, 290), (38.6, 314), (36.4, 336)), .80, .26, 3.4, .26),
    # 小臂：两块淡的，一条从外侧斜着绕进来
    Fold("s", ((36.6, 176), (39.6, 190), (44.4, 200), (46.4, 192), (43.4, 178), (39.6, 168)), .18, .16),
    Fold("s", ((40.8, 60), (43.6, 78), (46.6, 84), (47.4, 72), (45.6, 56), (42.6, 50)), .18, .16),
    Fold("s", ((39.6, 176), (41.2, 152), (43.4, 128), (45.6, 108), (47.2, 104), (46.8, 118), (45.0, 138), (42.6, 160)), .62, .22, 0, .24, open=True),
    Fold("s", ((40.0, 346), (42.0, 320), (44.6, 298), (46.8, 284), (48.0, 288), (46.8, 304), (44.6, 324), (42.2, 344)), .62, .22, 3.0, .22),
    # 袖口收进去的抽褶，长短错开
    Fold("s", drop((51.0, 32), (44.6, 40), (0, 13), .2), .95, .28, 3.0, .34),
    Fold("s", drop((51.0, 88), (46.6, 84), (0, 11), .2), .90, .26, 2.0, .28),
    Fold("s", drop((51.0, 138), (43.4, 146), (0, 14), .2), .95, .28, 3.4, .36),
    Fold("s", drop((51.0, 192), (46.4, 190), (0, 11), .2), .90, .26, 2.0, .28),
    Fold("s", drop((51.0, 226), (43.8, 222), (0, 13), -.2), .95, .28, -3.2, .34),
    Fold("s", drop((51.0, 284), (45.6, 288), (0, 12), .2), .92, .26, 2.6, .30),
    Fold("s", drop((51.0, 334), (46.0, 330), (0, 12), .2), .92, .26, 2.6, .30),
]


def rounded(p, to=None):
    """多边形的边细分（再经 to 映射），拐角倒圆；第一个点（根）留尖。"""
    p = np.asarray(p, float)
    q = np.concatenate([np.linspace(a, b, 10, endpoint=False) for a, b in zip(p, np.roll(p, -1, 0))])
    q = to(q) if to else q
    for _ in range(5):
        r = (np.roll(q, 1, 0) + 2 * q + np.roll(q, -1, 0)) / 4
        r[0] = q[0]
        q = r
    return q


def inside(q, p):
    """点 q (n,2) 到闭合折线 p 的距离，里面为正。"""
    a, b = p, np.roll(p, -1, 0)
    d, r = b - a, q[:, None] - a[None]
    t = np.clip((r * d).sum(-1) / np.maximum((d * d).sum(-1), 1e-12), 0, 1)
    e = np.sqrt(((r - t[..., None] * d) ** 2).sum(-1).min(1))
    y = q[:, None, 1]
    hit = ((a[:, 1] > y) != (b[:, 1] > y)) & (q[:, None, 0] < d[:, 0] * (y - a[:, 1]) / np.where(np.abs(d[:, 1]) < 1e-12, 1e-12, d[:, 1]) + a[:, 0])
    return np.where(hit.sum(1) % 2, e, -e)


def near(q, line):
    """点到折线的距离。"""
    a, d = line[:-1], np.diff(line, axis=0)
    r = q[:, None] - a[None]
    t = np.clip((r * d).sum(-1) / np.maximum((d * d).sum(-1), 1e-12), 0, 1)
    return np.sqrt(((r - t[..., None] * d) ** 2).sum(-1).min(1))


def axis(p):
    """多边形从根到最远点的向量除以长度平方：点乘它得到 0..1 的位置。"""
    d = p[np.argmax(((p - p[0]) ** 2).sum(1))] - p[0]
    return d / (d @ d)


# ---- 衬衫壳：身体和袖子一张网 -----------------------------------------------------------------------
NF = NB = 16                          # 前、后半圈各几列
NR = 12                               # 腋下到肩几行
NK = 7                                # 前领口占几列，其余是肩缝
SX = (19.0, 20.3, 21.6, 22.9, 24.2, 25.5, 26.7, 27.9, 29.0, 30.0, 31.0, 31.9, 32.8, 33.8, 34.9, 36.1, 37.4, 38.7, 40.0, 41.3, 42.6,
      43.9, 45.1, 46.3, 47.4, 48.4, 49.2, 49.9, 50.5, 51.1, 52.0)
# 腰上的鼓包，一圈的起伏：方位角、脊线高度、松量。脊线高的地方下面是一块往里收的斜面，低的地方盖过裙腰
PUFF = {
    1: ((0, 107.0, 1.7), (6, 107.5, 1.95), (12, 109.1, 2.25), (19, 107.5, 2.3), (27, 106.3, 2.2), (38, 105.8, 2.1), (49, 106.6, 2.05),
        (59, 108.4, 2.1), (71, 106.7, 1.95), (85, 105.8, 1.8), (99, 106.3, 1.8), (111, 107.9, 1.95), (123, 106.5, 2.05), (137, 105.9, 2.15),
        (150, 107.0, 2.2), (161, 108.9, 2.3), (172, 107.5, 2.15), (180, 107.0, 1.95)),
    -1: ((0, 107.0, 1.7), (6, 107.3, 1.95), (14, 108.7, 2.25), (22, 107.4, 2.3), (30, 106.1, 2.2), (41, 105.8, 2.1), (52, 107.0, 2.05),
         (61, 108.0, 2.1), (74, 106.5, 1.95), (88, 105.8, 1.8), (102, 106.6, 1.8), (114, 108.1, 1.95), (127, 106.3, 2.05), (140, 105.9, 2.15),
         (151, 106.8, 2.2), (163, 108.4, 2.3), (173, 107.3, 2.15), (180, 107.0, 1.95)),
}


class Ease:
    """离身体多远：躯干按高度和方位给，袖子按离中线的距离给。"""
    Z = (108.6, 110.5, 113, 116, 120, 124, 128, 132, 137)
    FRONT = staticmethod(table(Z, (2.2, 1.95, 1.6, 1.2, .82, .75, .72, .65, .5)))
    SIDE = staticmethod(table(Z, (1.75, 1.35, 1.0, .85, .8, .8, .8, .7, .5)))
    BACK = staticmethod(table(Z, (2.2, 2.0, 1.75, 1.5, 1.2, .95, .75, .65, .5)))
    SLEEVE = staticmethod(table((12, 15, 20, 26, 31, 34, 38, 42, 45, 47.5, 49, 50.2, 51, 52), (.75, .85, 1.0, 1.15, 1.0, 1.1, 1.5, 1.95, 2.1, 1.85, 1.45, .95, .45, .30)))

    def __init__(self, b, st):
        self.b, self.k, self.cap = b, st.ease, st.shoulder * PAD
        self.arm = table(*zip(*st.sleeve_ease)) if st.sleeve_ease else lambda x: self.SLEEVE(x) * st.ease

    def angle(self, p):
        q = self.b._t(np.clip(p[..., 2], self.b.torso[:, 0].min(), self.b.torso[:, 0].max()))
        dy = p[..., 1] - q[..., 3]
        return np.arctan2(np.abs(p[..., 0]) / q[..., 0], -dy / np.where(dy < 0, q[..., 1], q[..., 2]))

    def __call__(self, p):
        x, z = p[..., 0], p[..., 2]
        c = np.cos(self.angle(p))
        o = self.SIDE(z) + (np.where(c > 0, self.FRONT(z), self.BACK(z)) - self.SIDE(z)) * c * c
        ax = np.abs(x)
        w = step(12.5, 17.5, ax)
        # 肩头和上臂外侧多给一点：手臂垂下来以后，肩是方的、外轮廓从肩头直直往下走。朝身体那一侧收紧，不去顶开衫的袖子
        cap = self.cap * step(5.0, 12.0, ax) * step(27.0, 13.5, ax) * step(124.0, 133.0, z) * np.exp(-((p[..., 1] - 1.6) / 4.2) ** 2)
        down = np.clip((128.5 - z) / 3.0, 0, 1) * step(24, 32, ax)
        return o * (1 - w) * self.k + self.arm(ax) * w * (1 - .5 * down) + cap


def cuff_ring(t, wide=Style.cuff):
    """袖口外表面那一圈的 (中心 y, 中心 z, 前后半深, 上下半高)。t 0 是上口，1 是下口；往拇指那边张开，手掌根比手腕宽。"""
    return 1.72 - .60 * t * wide[1] / .90, 128.5 - .25 * t, wide[0] + wide[1] * t, 2.75


def _half(b, F, st, side):
    """半边（x>=0）的壳。side 只决定腰上鼓包的样子；布线两边完全一样。"""
    off = Ease(b, st)
    P, n = [], 0

    def add(q):
        nonlocal n
        q = np.asarray(q, float).reshape(-1, 3)
        P.append(q)
        n += len(q)
        return np.arange(n - len(q), n)
    ring = lambda th, z, o: b.torso_at(th, z * .01, o * .01) * 100
    # 下半圈：列按弧长均分，门襟下面那列在 x=0.8
    fine = np.linspace(0, np.pi, 400)
    q = ring(fine, 117., 1.1)
    L = arclen(q)
    a0, mid = np.interp(np.interp(.8, q[:200, 0], fine[:200]), fine, L), np.interp(np.pi / 2, fine, L)
    th = np.interp(np.concatenate([np.linspace(a0, mid, NF + 1), np.linspace(mid, L[-1], NB + 1)[1:]]), L, fine)
    deg = np.degrees(th)
    puff = np.array(PUFF[side], float)
    zc, oc = [PchipInterpolator(puff[:, 0], puff[:, k])(deg) for k in (1, 2)]
    oc = .2 + (oc - .2) * st.pouch
    zt = np.minimum(105.45, zc - .95)                                # 收进裙腰的地方
    # 腰头以下往身体里收：外衣会把裙腰往里推，下摆贴着身体就会翻到裙腰外面来
    rows = [(np.full_like(zc, 103.3), -1.8), (np.full_like(zc, 104.4), -.95), (zt - .15, .10), (zt + .10 * (zc - zt), .2 + .62 * (oc - .2)),
            (zt + .50 * (zc - zt), .2 + .92 * (oc - .2)), (zc, oc), (zc + .45 * (110.0 - zc), oc * .985)]
    low = [add(ring(th, z, o)) for z, o in rows]
    top = np.array([110.3, 111.5, 112.7, 113.9, 115.1, 116.3, 117.5, 118.7, 119.8])
    for z in top:
        low.append(add(F.put(ring(th, (z), 1.), off, 8, (1, 1, 0))))
    # 腋下那一圈，两侧抬到腋窝
    q = ring(th, 120.9 + .7 * np.sin(th) ** 6, 1.2)
    q[NF, 0] = 14.6
    low = np.array(low + [add(F.put(q, off, 12, (1, 1, 0)))])
    Q = np.concatenate(P)
    J = len(low) - 1

    def on(*pts):
        return F.put(pts, off)

    def curve(pts, t):
        return along(F.put(mesh.catmull(np.asarray(pts, float), 200), off), t)
    U, S, N = Q[low[J][NF]], on((13.4, 2.0, 133.6))[0], on((5.6, 3.3, 136.7))[0]
    V, C = on((0, -5.8, st.vee))[0], on((0, 8.8, 136.7))[0]
    lin = lambda k: np.linspace(0, 1, k + 1)
    hf = curve([U, *on((12.9, -2.4, 123.2), (12.15, -3.6, 127.0), (12.5, -2.0, 131.3)), S], lin(NR))
    hb = curve([U, *on((13.1, 6.0, 123.2), (12.5, 7.4, 127.0), (12.9, 6.0, 131.3)), S], lin(NR))
    sh = curve([S, *on((11.4, 2.2, 134.4), (9.0, 2.6, 135.4), (7.2, 3.0, 136.2)), N], lin(NF - NK))
    nf = curve([V, *on((1.25, -4.6, 133.4), (2.55, -3.0, 135.25), (4.2, -.6, 136.6)), N], lin(NK))
    nb = curve([N, *on((4.8, 6.2, 137.0), (2.6, 8.3, 136.8)), C], lin(NB - NF + NK))
    cf = curve([Q[low[J][0]], *on((.8, -10.2, 124), (.8, -8.4, 128)), V], lin(NR))
    cb = curve([Q[low[J][-1]], *on((0, 10.6, 125), (0, 10.4, 130)), C], lin(NR))
    cf[:, 0], cb[:, 0] = .8 * step(st.vee, st.vee - 2.2, cf[:, 2]).clip(.09), 0
    cf[-1, 0] = 0

    def coons(bot, tp, lf, rt):
        t, u = lin(len(lf) - 1)[:, None, None], lin(len(bot) - 1)[None, :, None]
        return (1 - t) * bot[None] + t * tp[None] + (1 - u) * lf[:, None] + u * rt[:, None] - (
            (1 - t) * ((1 - u) * bot[0] + u * bot[-1]) + t * ((1 - u) * tp[0] + u * tp[-1]))
    gf = coons(Q[low[J][:NF + 1]], np.concatenate([nf, sh[::-1][1:]]), cf, hf)
    gb = coons(Q[low[J][NF:]], np.concatenate([sh, nb[1:]]), hb, cb)
    FU, BU = np.zeros((NR + 1, NF + 1), int), np.zeros((NR + 1, NB + 1), int)
    FU[0], BU[0] = low[J][:NF + 1], low[J][NF:]
    for j in range(1, NR + 1):
        FU[j] = add(gf[j])
    for j in range(1, NR):
        BU[j] = add(gb[j])
    m = NF - NK
    BU[NR][:m + 1] = FU[NR][NK:][::-1]
    BU[NR][m + 1:] = add(gb[NR][m + 1:])
    loop = np.concatenate([[low[J][NF]], FU[1:NR, NF], [FU[NR, NF]], BU[1:NR, 0][::-1]])
    # 袖子：从袖窿一圈圈过渡到垂直手臂的圈
    M = 2 * NR
    A = np.concatenate(P)[loop]
    cy, cz = 1.95, 127.6
    a0 = np.unwrap(np.arctan2(-(A[:, 1] - cy), -(A[:, 2] - cz)))
    a1 = np.arange(M) * 2 * np.pi / M
    rings, pre, X = [loop], 5, np.array(SX)
    X = np.where(X > 30, 30 + (X - 30) * (22 + st.cuff_end - Style.cuff_end) / 22, X)      # 袖子收在袖口里头，袖口短了跟着短，不从下沿露出来
    lim = b.arm[:, 0]
    for k in range(1, pre + len(X)):
        t = min(k / pre, 1.)
        x = A[:, 0] + (X[0] - A[:, 0]) * t if k < pre else np.full(M, X[k - pre])
        a = a0 + (a1 - a0) * step(0, 1.2, t)
        rz, ry, z0, y0 = np.moveaxis(b._a(np.clip(x, lim.min(), lim.max())), -1, 0)
        r = np.hypot(ry * np.sin(a), rz * np.cos(a)) + 1.
        q = F.put(np.stack([x, y0 - r * np.sin(a), z0 - r * np.cos(a)], -1), off, 10, (0, 1, 1) if k >= pre else (.3, 1, 1))
        c = step(-1.0, -.02, x[0] - st.cuff_end + st.cuff_len)           # 末端收进袖口里
        if k >= pre and c > 0:
            cy_, cz_, ry, rz = cuff_ring(0, st.cuff)
            r = -.24 - .06 * step(.1, .8, x[0] - st.cuff_end + st.cuff_len)
            q[:, 1:] += (np.stack([cy_ - (ry + r) * np.sin(a), cz_ - (rz + r) * np.cos(a)], -1) - q[:, 1:]) * c
        rings.append(add(q))
    rings = np.array(rings)
    Q = np.concatenate(P)
    # 布线匀开，再贴回松量面
    fc = _faces(low, FU, BU, rings)
    e = np.array([(f[i], f[(i + 1) % 4]) for f in fc for i in range(4)])
    e = np.concatenate([e, e[:, ::-1]])
    deg = np.bincount(e[:, 0], minlength=len(Q))[:, None]
    fix = np.zeros(len(Q), bool)
    for g in (low[:9], loop, FU[NR], BU[NR], FU[:, 0], low[:, 0], rings[8:]):
        fix[np.ravel(g)] = True
    mid = np.concatenate([low[:, -1], BU[:, -1]])
    for it in range(60):
        g = np.zeros_like(Q)
        np.add.at(g, e[:, 0], Q[e[:, 1]])
        g /= deg
        g[mid, 0] = 0
        Q = np.where(fix[:, None], Q, (Q + g) / 2)
        if it % 6 == 5:
            Q[~fix] = F.put(Q[~fix], off, 3)
            Q[mid, 0] = 0
    # 领口往里翻一道边，敞开的 V 领看得到厚度
    lips = []
    for ed, pv in ((FU[NR][:NK + 1], FU[NR - 1][:NK + 1]), (BU[NR][m:], BU[NR - 1][m:])):
        d = unit(Q[pv] - Q[ed])
        o = off(Q[ed])
        l1 = F.put(Q[ed] - d * .05, o - .17, 4)
        l2 = F.put(Q[ed] + d * 1.3, .2, 4)
        lips.append((l1, l2))
    ids = []
    for l1, l2 in lips:
        ids.append(np.stack([np.arange(n, n + len(l1)), np.arange(n + len(l1), n + 2 * len(l1))]))
        n += 2 * len(l1)
        Q = np.concatenate([Q, l1, l2])
    ids[1][:, 0] = ids[0][:, -1]                                     # 肩颈点前后共用
    return Q, dict(low=low, FU=FU, BU=BU, rings=rings, lf=ids[0], lb=ids[1])


def _quads(G, wrap=False):
    G = np.asarray(G)
    n = G.shape[1]
    return [[G[j][i], G[j][(i + 1) % n], G[j + 1][(i + 1) % n], G[j + 1][i]] for j in range(len(G) - 1) for i in range(n if wrap else n - 1)]


def _faces(low, FU, BU, rings):
    f = _quads(low) + _quads(FU) + _quads(BU)
    return f + [q[::-1] for q in _quads(rings, True)]


# ---- 贴图排版：每块布占一格，格子里仍按厘米（纸样坐标）说话 ------------------------------------------------
SIZE = 2048


class Cell:
    """贴图上的一格。x, y 是左上角像素，s 是每厘米几像素；q 是要放进来的纸样点。"""

    def __init__(self, x, y, s, q, size=SIZE, pad=.12):
        self.x, self.y, self.s, self.size = x, y, s, size
        self.u0, self.v1 = q[:, 0].min() - pad, q[:, 1].max() + pad
        self.w, self.h = int(np.ceil((q[:, 0].max() + pad - self.u0) * s)), int(np.ceil((self.v1 - q[:, 1].min() + pad) * s))

    def uv(self, q):
        q = np.asarray(q, float)
        return np.stack([(self.x + (q[:, 0] - self.u0) * self.s) / self.size, 1 - (self.y + (self.v1 - q[:, 1]) * self.s) / self.size], -1)

    def grid(self, k=2):
        """k 倍采样下每个像素的纸样坐标 (U, V)。"""
        a = self.u0 + (np.arange(self.w * k) + .5) / k / self.s
        c = self.v1 - (np.arange(self.h * k) + .5) / k / self.s
        return np.meshgrid(a, c)


class Surf:
    """衬衫表面：给纸样坐标，取三维位置、法线、权重。口袋、徽章、领结都靠它贴在布上。"""

    def __init__(self, q, f, v, w):
        self.q, self.v, self.w, self.n = q, v, w, normals(v, f)
        self.t = np.array([t for a in f for t in ((a[0], a[1], a[2]), (a[0], a[2], a[3]))])
        a, b, c = [q[self.t[:, k]] for k in range(3)]
        self.a, e1, e2 = a, b - a, c - a
        d = e1[:, 0] * e2[:, 1] - e1[:, 1] * e2[:, 0]
        d = np.where(np.abs(d) < 1e-9, 1e-9, d)
        self.m = np.stack([np.stack([e2[:, 1], -e2[:, 0]], -1), np.stack([-e1[:, 1], e1[:, 0]], -1)], 1) / d[:, None, None]

    def at(self, q):
        """返回 (位置, 法线, 权重)。"""
        out = []
        for p in np.atleast_2d(q):
            k = np.einsum("tij,tj->ti", self.m, p - self.a)
            bad = np.maximum(np.maximum(-k[:, 0], -k[:, 1]), k.sum(1) - 1)
            t = int(np.argmin(bad))
            b = np.clip([1 - k[t].sum(), k[t, 0], k[t, 1]], 0, 1)
            out.append((self.t[t], b / b.sum()))
        i, k = np.array([o[0] for o in out]), np.array([o[1] for o in out])
        get = lambda a: np.einsum("nk,nkj->nj", k, a[i])
        return get(self.v), unit(get(self.n)), get(self.w)


def _lookup(key, val):
    """散点插值：设计坐标 -> 纸样坐标；点落在外面时取最近的。"""
    from scipy.interpolate import LinearNDInterpolator, NearestNDInterpolator
    lin, near = LinearNDInterpolator(key, val), NearestNDInterpolator(key, val)

    def f(p):
        p = np.atleast_2d(np.asarray(p, float))
        r = lin(p)
        bad = np.isnan(r[:, 0])
        r[bad] = near(p[bad])
        return r
    return f


class Shell:
    """衬衫壳：三维网、纸样、权重。"""

    def __init__(self, b, st):
        self.b, self.st, self.F = b, st, Form(b)
        self.off = Ease(b, st)
        Q, g = _half(b, self.F, st, 1)
        Q2, _ = _half(b, self.F, st, -1)
        mid = np.unique(np.concatenate([g["low"][:, -1], g["BU"][:, -1], g["lb"][:, -1]]))
        other = np.setdiff1d(np.arange(len(Q)), mid)
        to = np.arange(len(Q))
        to[other] = len(Q) + np.arange(len(other))
        q = Q2[other] * [-1, 1, 1]
        Q[mid] = (Q[mid] + Q2[mid]) / 2
        Q[mid, 0] = 0
        self.base = np.concatenate([Q, q])
        self.g = {1: g, -1: {k: to[a] for k, a in g.items()}}
        self._fold = {}
        self._cut()
        self.v = self.base + self._folds()
        low = np.array([[g["FU"][NR][0], *g["lf"][:, 0]] for g in self.g.values()])
        self.v[low] = self.v[low].mean(0) * [0, 1, 1]                    # V 领最低点左右两半接在一起
        self.w, self.names = skin_weights(self)

    def _cut(self):
        """剪成纸样并展平：躯干一片（前中和肩缝剪开），袖子一片（内侧剪开，左右共用）。"""
        m, M = NF - NK, 2 * NR
        src, f, q0, key = [], [], [], {}

        def vid(w, tag, q):
            if (w, tag) not in key:
                key[w, tag] = len(src)
                src.append(w)
                q0.append(q)
            return key[w, tag]

        def piece(G, U, V, tag, flip):
            I = [[vid(int(w), t, (u, v)) for w, t, u, v in zip(*r)] for r in zip(G, tag, U, V)]
            f.extend(k[::-1] if flip else k for k in _quads(I))
        weld = []
        for sd in (1, -1):
            g, P = self.g[sd], self.base
            low, FU, BU = g["low"], g["FU"], g["BU"]
            FU = np.concatenate([FU, np.pad(g["lf"], ((0, 0), (0, m)), constant_values=-1)])
            BU = np.concatenate([BU, np.pad(g["lb"], ((0, 0), (m, 0)), constant_values=-1)])
            cum = lambda G, ax: np.concatenate([np.zeros_like(np.take(G, [0], ax), float), np.cumsum(np.linalg.norm(np.diff(P[G], axis=ax), axis=-1), ax)], ax)
            s = cum(low, 1)
            A = s[-1, -1]
            put = lambda u: (u - A) * sd                               # 后中在 0，人物左半边在负侧（从外面看不镜像）
            v0 = cum(low, 0).mean(1)
            piece(low, put(s / s[:, -1:] * A), np.repeat(v0[:, None], low.shape[1], 1), low * 0, sd < 0)
            for G, back in ((FU, 0), (BU, 1)):
                H = np.where(G < 0, G[[NR] * len(G)], G)
                sf = cum(H, 1)
                u, v = put(A - (sf[:, -1:] - sf)) if back else put(sf), v0[-1] + cum(H, 0)
                for cols in ((slice(0, None), slice(0, NR + 1)), ((slice(m, None) if back else slice(0, NK + 1)), slice(NR, NR + 3))):
                    c, r = cols
                    piece(G[r, c], u[r, c], v[r, c], np.where(np.isin(G[r, c], g["FU"][NR][NK:]) | np.isin(G[r, c], g["lf"][:, -1]), back, 0), sd < 0)
            r = _faces(g["low"], g["FU"], g["BU"], g["rings"]) + _quads(np.concatenate([g["FU"][-1:, :NK + 1], g["lf"]])) + _quads(np.concatenate([g["BU"][-1:, m:], g["lb"]]))
            weld += r if sd > 0 else [k[::-1] for k in r]
        self.weld_faces = weld
        self.src, self.f, self.at = np.array(src), f, key
        q = flatten(self.base[self.src], f, np.array(q0))
        c = np.array([key[int(w), 0] for w in np.concatenate([self.g[1]["low"][:, -1], self.g[1]["BU"][1:NR, -1]])])
        d = q[c[-1]] - q[c[0]]
        a = np.arctan2(d[0], d[1])
        R = np.array([[np.cos(a), np.sin(a)], [-np.sin(a), np.cos(a)]])     # 后中转竖直
        self.q = (q - q[c[0]]) @ R
        # 袖子
        g = self.g[1]["rings"]
        G = np.concatenate([g, g[:, :1]], 1)
        k, n = G.shape
        P = self.base[G]
        cu = np.cumsum(np.concatenate([np.zeros((1, n)), np.linalg.norm(np.diff(P, axis=0), axis=-1)]), 0)
        rr = np.linalg.norm(np.diff(P, axis=1), axis=-1).sum(1).mean()
        q0 = np.stack([P[..., 0], np.repeat(np.linspace(0, rr, n)[None], k, 0)], -1)
        I = np.arange(k * n).reshape(k, n)
        self.sf = [q[::-1] for q in _quads(I)]
        q = flatten(P.reshape(-1, 3), self.sf, q0.reshape(-1, 2))
        a, c = q[I[8:, 0]].mean(0), q[I[8:, -1]].mean(0)
        d = q[I[-1]].mean(0) - q[I[8]].mean(0)
        t = np.arctan2(d[1], d[0])
        R = np.array([[np.cos(t), -np.sin(t)], [np.sin(t), np.cos(t)]])
        self.sq = (q - q[0]) @ R
        self.sG = {1: G, -1: np.concatenate([self.g[-1]["rings"], self.g[-1]["rings"][:, :1]], 1)}
        # 设计坐标 -> 纸样坐标
        P = self.base[self.src]
        xz = P[:, [0, 2]]
        th = np.degrees(self.off.angle(P))
        face = ~np.isin(self.src, np.concatenate([g[k].ravel() for g in self.g.values() for k in ("lf", "lb")]))   # 领口翻进去的边和布面叠着，不能算进来
        self.map = {}
        for sd in (1, -1):
            on = (P[:, 0] * sd > -.01) & face
            self.map["f", sd] = _lookup(xz[on & (th < 97)], self.q[on & (th < 97)])
            low = self.g[sd]["low"][:9]
            a = np.degrees(self.off.angle(self.base[low[5]]))
            self.map["p", sd] = _lookup(np.stack(np.meshgrid(a, np.arange(9.)), -1).reshape(-1, 2), self.q[[self.at[int(i), 0] for i in low.ravel()]])
        self.map["b", 1] = self.map["b", -1] = _lookup(xz[(th > 83) & face], self.q[(th > 83) & face])
        al = np.arange(G.shape[1]) * 360 / M
        X = self.base[G][..., 0]
        self.map["s", 1] = self.map["s", -1] = _lookup(np.stack([X, np.repeat(al[None], len(G), 0)], -1).reshape(-1, 2), self.sq)

    def line(self, at, pts, n=28):
        """设计坐标里的曲线 -> 纸样上的折线。"""
        q = mesh.catmull(np.asarray(pts, float), 80) if len(pts) > 2 else along(np.asarray(pts, float), np.linspace(0, 1, 80))
        sd = 1 if q[:, 0].mean() >= 0 else -1
        r = self.map[at, sd](q)
        for _ in range(2):
            r[1:-1] = (r[:-2] + 2 * r[1:-1] + r[2:]) / 4
        return along(r, np.linspace(0, 1, n))

    def poly(self, at, pts):
        """设计坐标里的多边形 -> 纸样上的闭合折线。"""
        m = self.map[at, 1 if np.mean([p[0] for p in pts]) >= 0 else -1]
        return rounded(pts, lambda q: m(np.abs(q) if at == "p" else q))

    def folds(self, sleeve=False):
        """[(折痕, 纸样上的多边形)]"""
        if sleeve not in self._fold:
            self._fold[sleeve] = [(d, self.poly(d.at, d.pts)) for d in FOLDS if (d.at == "s") == sleeve]
        return self._fold[sleeve]

    def _bump(self, q, sleeve):
        """折影里面往下凹，贴着外边垫起一道棱。"""
        h = np.zeros(len(q))
        for d, p in self.folds(sleeve):
            i = np.flatnonzero(((q > p.min(0) - 1.6) & (q < p.max(0) + 1.6)).all(1))
            if d.h and len(i):
                e = inside(q[i], p)
                t = np.clip((q[i] - p[0]) @ axis(p), 0, 1)
                h[i] += d.h * (1 - .45 * t) * (.55 * np.exp(-((e + .55) / .55) ** 2) - step(-.25, .95, e))
        return h * self.st.fold * CALM

    def _folds(self):
        n = normals(self.base, self.weld_faces)
        top = self.st.cuff_end - self.st.cuff_len
        flat = step(top - .5, top - 1.7, np.abs(self.base[:, 0]))         # 贴近袖口的几圈不起伏，不然会从袖口上沿顶出来
        h, c = np.zeros(len(self.base)), np.zeros(len(self.base))
        for idx, a in ((self.src, self._bump(self.q, False)), *((self.sG[k].ravel(), self._bump(self.sq, True)) for k in (1, -1))):
            np.add.at(h, idx, a), np.add.at(c, idx, 1)
        return n * (h / np.maximum(c, 1) * flat)[:, None]


def _geodesic(v, f, start):
    """沿网面到 start 这些点的距离。"""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import dijkstra
    q = np.array(f)
    e = np.concatenate([q[:, [0, 1]], q[:, [1, 2]], q[:, [2, 3]], q[:, [3, 0]], q[:, [0, 2]], q[:, [1, 3]]])
    L = np.linalg.norm(v[e[:, 0]] - v[e[:, 1]], axis=1)
    n = len(v)
    A = coo_matrix((np.concatenate([L, L]), (np.concatenate([e[:, 0], e[:, 1]]), np.concatenate([e[:, 1], e[:, 0]]))), (n, n)).tocsr()
    A = A.maximum(A.T)
    return dijkstra(A, indices=start, min_only=True)


def skin_weights(sh):
    """蒙皮权重。躯干、肘、腕的分法和开衫一致，两层衣服一起动、不互相穿；塞进裙腰的那截全归胯，弯腰时不从腰头里顶出来。
    上臂的份额按离袖窿的远近给：缝子以里基本留在肩上，弯折都放在袖山里，手臂垂下来袖窿线才立在肩头、不会滑到胳膊上。"""
    v = sh.base
    x, z = np.abs(v[:, 0]), v[:, 2]
    J = lambda k, i=2: sh.b.joints[k][i] * 100
    names = ["Hips", "Spine", "Spine1", "Spine2", "Neck"] + [s + k for s in ("Left", "Right") for k in ("Shoulder", "Arm", "ForeArm", "Hand")]
    w = np.zeros((len(v), len(names)))
    s1 = step(104.8, 109.6, z)
    s2 = np.minimum(s1, step(J("Spine1") - 5, J("Spine1") + 5, z))                 # 不超过下一节，份额才不会变负
    s3 = np.minimum(s2, step(J("Spine2") - 5, J("Spine2") + 5, z))
    nk = .45 * step(133.5, 139.5, z) * step(9, 5, x)
    sh_ = s3 * _girdle(x, v[:, 1], z)
    w[:, 0], w[:, 1], w[:, 2], w[:, 3], w[:, 4] = 1 - s1, s1 - s2, s2 - s3, s3 * (1 - nk) - sh_ * (1 - nk), nk
    for sd, o in ((1, 5), (-1, 9)):
        on = v[:, 0] * sd > 0
        w[on, o] = (sh_ * (1 - nk))[on]
        r = sh.g[sd]["rings"]
        n = r.shape[1]
        d = _geodesic(v, sh.weld_faces, r[0])
        out = np.zeros(len(v), bool)
        out[r[1:].ravel()] = True
        d[~out] *= -1
        # 袖窿上每个点离腋底多远：0 腋底，1 肩头
        up = np.zeros(len(v))
        hgt = (1 - np.cos(np.arange(n) * 2 * np.pi / n)) / 2
        up[r] = hgt
        near = v[r[0]]
        bodyside = np.flatnonzero((d > -9) & ~out & on)
        up[bodyside] = hgt[np.argmin(((v[bodyside][:, None] - near[None]) ** 2).sum(-1), 1)]
        lo, hi = -(1.6 - .9 * up), 6.2 + 1.8 * up
        a = step(0, 1, (d - lo) / (hi - lo)) * ((d > lo) & on)
        fo = step(J("ForeArm", 0) - 5, J("ForeArm", 0) + 5, x)
        w *= (1 - a)[:, None]
        w[:, o + 1] += a * (1 - fo)
        w[:, o + 2] += a * (fo - _wrist(sh.b, x))
        w[:, o + 3] += a * _wrist(sh.b, x)
    import rig
    return rig.smooth(w, sh.weld_faces, len(v), 4), names


def _girdle(x, y, z):
    """肩骨管几成。走路跑步时肩骨会往后收二十来度，前胸在口袋那一段给平的，拉伸让给门襟边和袖窿前，口袋才不会一走路就变宽；后背是一条匀坡。"""
    back = step(3.5, 11, x) * step(117, 128, z)
    front = (.5 * step(.8, 5.0, x) + .5 * step(11.3, 15.5, x)) * step(112, 128, z)
    k = step(-3.5, 3.0, y)
    return front * (1 - k) + back * k


def _wrist(b, x):
    """袖口跟着手走几成。"""
    h = b.joints["Hand"][0] * 100
    return .4 * step(h - 2, h + 5, x)


# ---- 门襟、扣子、口袋、袖口、徽章 --------------------------------------------------------------------------
class Bag:
    """攒零件：点、面、纸样坐标（按格子换成贴图坐标）、权重。"""

    def __init__(self):
        self.v, self.f, self.u, self.w, self.t, self.n = [], [], [], [], [], 0

    def add(self, v, f, uv, w, flip=False, thin=1.):
        v = np.asarray(v, float)
        self.v.append(v), self.u.append(uv), self.w.append(np.broadcast_to(w, (len(v), np.shape(w)[-1]))), self.t.append(np.full(len(v), thin))
        self.f += [[int(i) + self.n for i in (q[::-1] if flip else q)] for q in f]
        self.n += len(v)

    def part(self, name, mat, names, ink, color, **kw):
        w = np.concatenate(self.w)
        on = w.max(0) > .004
        t = np.concatenate(self.t)
        if (t < 1).any():
            kw["thin"] = t
        return PT.Part(name, np.concatenate(self.v) * .01, self.f, mat, np.concatenate(self.u), ink, color,
                       bones={n: w[:, k] for k, n in enumerate(names) if on[k]}, **kw)


def _placket(sh):
    """门襟：压在前中开缝上的一条布，比衣身高 2 毫米，跟着衣身的行走。返回点 (行, 列, 3)、法线、离衣身多高、纸样坐标、权重。"""
    X = np.array([-1.27, -1.22, -1.10, 0, 1.10, 1.22, 1.27])
    H = np.array([-.06, .10, .17, .185, .17, .10, -.06])
    c = [np.concatenate([g["low"][:, k], g["FU"][1:, k]]) for g, k in ((sh.g[-1], 1), (sh.g[-1], 0), (sh.g[1], 0), (sh.g[1], 1))]
    c = [i[sh.base[i, 2] < sh.st.vee - .6] for i in c]                  # 再往上是敞开的 V 领，藏在结后面
    n = min(len(i) for i in c)
    P = np.stack([sh.v[i[:n]] for i in c], 1)
    W = np.stack([sh.w[i[:n]] for i in c], 1)
    x = P[..., 0]
    G, Wt = np.zeros((n, len(X), 3)), np.zeros((n, len(X), W.shape[-1]))
    for j, a in enumerate(X):
        L = np.stack([np.prod([(a - x[:, m]) / (x[:, k] - x[:, m]) for m in range(4) if m != k], 0) for k in range(4)], -1)
        G[:, j] = np.einsum("rk,rkc->rc", L, P)
        G[:, j, 0] = a
        t = np.clip((a + .8) / 1.6, 0, 1)
        Wt[:, j] = W[:, 1] * (1 - t) + W[:, 2] * t
    y = np.repeat(arclen(G[:, 3])[:, None], len(X), 1)
    H = np.repeat(H[None], n, 0)
    if not sh.st.with_bow:                                              # 没有结挡着：一直接到领口，顶边跟着 V 领剪，再往下折一道收边
        from scipy.interpolate import LinearNDInterpolator
        full = np.concatenate([sh.v, sh.w], 1)
        near_, rim = np.concatenate([full[g["FU"][-6:, :4].ravel()] for g in sh.g.values()]), full[sh.g[1]["FU"][NR][:NK + 1]]
        top = np.stack([np.interp(abs(X), rim[:, 0], c) for c in rim.T], -1)
        get = LinearNDInterpolator(near_[:, [0, 2]], near_)
        a = np.concatenate([G[-1], Wt[-1]], 1)
        more = [get(X, a[:, 2] * (1 - t) + top[:, 2] * t) for t in (.34, .67)] + [top]
        more = np.stack(more)
        more[..., 0] = X
        G, Wt = np.concatenate([G, more[..., :3]]), np.concatenate([Wt, more[..., 3:]])
        y = np.concatenate([y, y[-1] + np.cumsum(np.linalg.norm(np.diff(G[n - 1:], axis=0), axis=-1), 0)])
        H = np.concatenate([H, H[:3]])
    N = unit(np.cross(np.gradient(G, axis=1), np.gradient(G, axis=0)))
    if not sh.st.with_bow:
        G, N, Wt = np.concatenate([G, G[-1:] - .2 * unit(G[-1:] - G[-2:-1])]), np.concatenate([N, N[-1:]]), np.concatenate([Wt, Wt[-1:]])
        y, H = np.concatenate([y, y[-1:] + .25]), np.concatenate([H, H[:1] * 0 - .06])
    return G, N, H[..., None], np.stack([np.repeat(X[None], len(y), 0), y], -1), Wt


def _button(n=10, r=.47):
    """小扣：平放，朝 +z。返回 (v, f, uv)，uv 是俯视的厘米坐标。"""
    prof = ((1, 0, 1), (1, .09, .97), (.84, .145, .82), (.60, .100, .60))
    a = np.arange(n) * 2 * np.pi / n
    v = [np.stack([r * k * np.cos(a), r * k * np.sin(a), np.full(n, h)], -1) for k, h, _ in prof] + [np.array([[0, 0, .100]])]
    uv = [np.stack([r * q * np.cos(a), r * q * np.sin(a)], -1) for _, _, q in prof] + [np.zeros((1, 2))]
    f = [[i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j] for i in range(3) for j in range(n)]
    f += [[3 * n + j, 3 * n + (j + 1) % n, 4 * n] for j in range(n)]
    return np.concatenate(v), f, np.concatenate(uv)


def _frame(p, n, up):
    """把平放的小件立到布面上：法线朝 n，y 轴朝 up。"""
    x = unit(np.cross(up, n))
    return lambda v: p + v[:, :1] * x + v[:, 1:2] * np.cross(n, x) + v[:, 2:] * n


POCKET = (7.5, 8.5, 1.6)                # 宽、高、下面尖出来多少


def _pocket(sh, surf):
    """左胸口袋：在纸样上是端正的五边形，贴回布面。返回 (v, f, uv, w, 原点, 右, 上)。"""
    w, h, tip = POCKET
    c = sh.map["f", 1]([[8.4, 121.6]])[0]
    up = unit(sh.map["f", 1]([[8.4, 124.5]])[0] - sh.map["f", 1]([[8.4, 118.5]])[0])
    rt = np.array([up[1], -up[0]])
    xs = np.array([-.5, -.485, -.40, -.2, 0, .2, .40, .485, .5]) * w
    xs[0] -= .05
    xs[-1] += .05
    ys = [(-.04, -.03), (0, .21), (.22, .235), (1.75, .20), (1.92, .15), (3.1, .15), (4.5, .15), (5.9, .15), (7.2, .15), (h - .2, .14), (h - .06, .08), (h, -.05)]
    G, U = np.zeros((len(ys), len(xs), 3)), np.zeros((len(ys), len(xs), 2))
    q = []
    for i, (y, _) in enumerate(ys):
        k = step(3, h, y)
        q.append(np.stack([xs, h / 2 - y - k * tip * (1 - np.abs(xs) / (w / 2)).clip(0)], -1))
    q = np.array(q)
    P, N, W = surf.at((c + q[..., :1] * rt + q[..., 1:] * up).reshape(-1, 2))
    H = np.repeat(np.array([a[1] for a in ys])[:, None], len(xs), 1)
    H[1:-1, [0, -1]] = -.05
    H[1:-1, [1, -2]] = np.minimum(H[1:-1, [1, -2]], .16) * .8
    I = np.arange(H.size).reshape(H.shape)
    return P + N * H.reshape(-1, 1), _quads(I[::-1]), q.reshape(-1, 2), W, c, rt, up


def _cuff(sh, sd):
    """袖口：绕手腕一圈多一点的硬布，叠过来的一头钉一颗扣。先按左手做，右手镜像。"""
    e, L = sh.st.cuff_end, sh.st.cuff_len
    prof = ((-L + .05, -.30), (-L, -.14), (-L + .10, -.03), (-L + .55, 0), (-L * .5, 0), (-.5, 0), (-.12, -.03), (0, -.14), (-.10, -.27), (-1.9, -.30), (-3.4, -1.9))
    n = 23
    a = np.radians(np.linspace(236, 236 + 386, n))                      # 从外后侧起，多出来 26 度叠在上面
    lift = .20 * step(n - 3.2, n - 1.6, np.arange(n))                   # 叠在上面的那头垫高
    G, C = np.zeros((len(prof), n, 3)), []
    for i, (x, h) in enumerate(prof):
        t = x / L + 1
        cy, cz, ry, rz = cuff_ring(t, sh.st.cuff)
        C.append((cy, cz))
        xx = e + x - .42 * np.sin(a) * max(t, 0)                         # 袖口斜一点：虎口那边短，小指那边长
        if 0 < i < 8:                                                     # 叠片的两个角斜掉一点
            xx[-1] += np.clip(x, -L + .55, -.55) - x
        rr = h + lift * (h > -.20) + .32 * sh.st.cuff[1] / .90 * max(t, 0) * np.exp(-((np.degrees(a) % 360 - 62) / 27) ** 2)
        G[i] = np.stack([xx, cy - (ry + rr) * np.sin(a), cz - (rz + rr) * np.cos(a)], -1)
    G[..., 0] *= sd
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(G[4], axis=0), axis=-1))])
    t = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(np.array(prof), axis=0).T))])
    uv = np.stack(np.meshgrid(t, s, indexing="ij"), -1)
    I = np.arange(G[..., 0].size).reshape(G.shape[:2])
    f = [q[::-1] for q in _quads(I)]
    j = n - 1                                                            # 叠片的端面
    P = G.reshape(-1, 3)
    end = G[1:8, j].copy()
    end[:, 1:] += unit(np.array(C[1:8]) - end[:, 1:]) * .34             # 插进底下那一层，叠片下面不留缝
    k = len(P)
    f += [[I[i + 1, j], I[i + 2, j], k + i + 1, k + i] for i in range(6)]
    P = np.concatenate([P, end])
    U = np.concatenate([uv.reshape(-1, 2), uv[1:8, j] + [0, .2]])
    # 扣子
    m = n - 2.7
    q = np.array([np.interp(m, np.arange(n), G[4, :, c]) for c in range(3)])
    nn = unit(q - np.array([q[0], *C[4]]))
    return P, f, U, q, nn


def _badge():
    """圆角方徽章，平放朝 +z，边长 2.4、厚 0.3。uv 是俯视坐标。"""
    a = 1.2
    r = .42
    pts = np.array([[sx * (a - r) + r * np.cos(t), sy * (a - r) + r * np.sin(t)] for sx, sy, t0 in ((1, 1, 0), (-1, 1, .5), (-1, -1, 1), (1, -1, 1.5))
                    for t in np.pi * (t0 + np.array([0, 1 / 6, 1 / 3, .5]))])
    n = len(pts)
    lay = ((1, 0), (1, .22), (.93, .30), (.80, .30), (.76, .265))
    v = np.concatenate([np.c_[pts * k, np.full(n, h)] for k, h in lay])
    f = [[i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j] for i in range(len(lay) - 1) for j in range(n)]
    o = (len(lay) - 1) * n
    f += [[o + i, o + i + 1, o + n - 2 - i, o + n - 1 - i] for i in range(n // 2 - 1)]
    return v, f, v[:, :2]


# ---- 领子 -------------------------------------------------------------------------------------------
# 半边三条线（后中 -> 前）：领脚缝、翻折线、领面外沿；最后一点是领尖
SEAM = ((0, 8.3, 136.1), (3.0, 7.5, 136.5), (4.85, 4.7, 136.7), (5.0, 2.0, 136.5), (4.5, -.3, 135.9), (3.5, -2.0, 134.9), (2.8, -3.0, 134.2))
ROLL = ((0, 7.2, 139.7), (2.5, 6.4, 139.6), (4.05, 4.1, 139.2), (4.3, 1.5, 138.3), (3.95, -1.0, 137.1), (3.35, -2.9, 136.0), (2.75, -4.15, 135.3))
EDGE = ((0, 10.0, 135.6), (3.5, 9.2, 135.8), (6.0, 6.6, 136.1), (6.9, 3.2, 136.2), (6.85, .2, 135.5), (6.6, -2.8, 133.7), (6.15, -5.7, 131.1))
BAND = ((0, 8.7, 137.0), (3.2, 7.8, 137.1), (5.2, 4.8, 137.0), (5.45, 1.6, 136.6), (4.85, -1.2, 135.5), (3.6, -4.0, 133.5), (2.1, -6.2, 131.8), (.5, -7.4, 130.8))
CT = np.array([0, .065, .13, .195, .26, .325, .39, .455, .52, .58, .64, .70, .755, .81, .86, .905, .945, .98, 1.0])


def _nearest_weights(sh, p, k=6):
    from scipy.spatial import cKDTree
    d, i = cKDTree(sh.v).query(p, k)
    w = 1 / np.maximum(d, .15) ** 2
    return np.einsum("nk,nkb->nb", w / w.sum(1, keepdims=True), sh.w[i])


def _collar(sh, th=.30):
    """翻领：领脚从领口立起来，翻过去，领面搭在肩和胸上。中面 (沿领子, 从领脚到领尖外沿)。"""
    F = sh.F
    A, R, E = [spline(c, CT) for c in (SEAM, ROLL, EDGE)]
    st, fr = sh.st, step(.45, 1, CT)[:, None]
    A, R = A + [0, 0, st.stand] * fr, R + [0, 0, st.stand] * fr
    E = R + (E + [0, 0, st.stand] * fr - R) * (1 - (1 - st.leaf) * step(.2, .7, CT)[:, None])      # 领面短一截：沿着原来的方向往翻折线收
    A = F.put(A, .30, 4)                                                # 领脚藏进领口里面，前端才不露毛边
    E = F.put(E, 1.05 + .16 * step(.8, 1, CT), 4)
    nk = np.array([0, sh.b._n(137.)[2]])
    out = unit(np.c_[R[:, :2] - nk, np.zeros(len(R))])
    up = np.array([0, 0, 1.])
    r = .27
    k = (1 - .88 * step(.74, 1, CT))[:, None]                           # 领脚往前收窄，在翻折角里收掉，前端不露一截毛边
    J = [R + (A - up * .5 - R) * k, R + ((A - R) * .5 + out * .04) * k, R - (up * .32 + out * r) * (.35 + .65 * k), R, R - up * .30 + out * r]
    t = unit(np.gradient(R, axis=0) + np.gradient(E, axis=0))
    p4 = J[-1]
    nl = unit(np.cross(E - p4, t))
    nl *= np.sign((nl * (out + up)).sum(1, keepdims=True))
    c = (p4 + E) / 2 + nl * (.62 - .22 * step(.5, 1, CT))[:, None]
    for f in (.30, .62, .90, 1.0):
        J.append((1 - f) ** 2 * p4 + 2 * f * (1 - f) * c + f * f * E)
    H = np.stack(J, 1)                                                  # (沿, 剖面, 3)，左半边（x>=0）
    G = np.concatenate([H[:0:-1] * [-1, 1, 1], H])
    d = np.linalg.norm(np.diff(H, axis=1), axis=-1).mean(0)
    y = -np.concatenate([[0], np.cumsum(d)])
    x = CT * (arclen(R)[-1] * .4 + arclen(E)[-1] * .6)
    x = np.concatenate([x[:0:-1], x])                                   # 左右共用一半贴图
    uv = np.stack(np.broadcast_arrays(x[:, None], y[None]), -1)
    thin = th * (1 - .56 * step(.74, 1, CT))[:, None] * (np.arange(H.shape[1]) < 3) + th * (np.arange(H.shape[1]) >= 3)
    v, f, u, back = sheet(G, np.concatenate([thin[:0:-1], thin]), uv, borders=(1, 1, 0, 1))
    seam = np.concatenate([A[:0:-1] * [-1, 1, 1], A])
    ws, wn = _nearest_weights(sh, seam), _nearest_weights(sh, v)
    i = np.argmin(((v[:, None] - np.concatenate([G[:, 3], ])[None]) ** 2).sum(-1), 1)
    k = step(.35, 1.0, (-u[:, 1] + y[4]) / (y[4] - y[-1]))[:, None]
    return v, f, u, back, ws[i] * (1 - k) + wn * k, y[3]


# ---- 蝴蝶结 -----------------------------------------------------------------------------------------
SPAN = 6.6                           # 翼尖离结心多远
WU = ((0, 0), (.07, 0), (.16, 0), (.28, 0), (.41, 0), (.55, 0), (.70, 0), (.84, 0), (.95, 0), (1, .28), (1, .72), (.94, 1), (.74, 1), (.48, 1), (.22, 1), (0, 1))
WV = np.array([-1, -.90, -.62, -.32, 0, .30, .60, .90, 1])


class Bow:
    """领结：两片翼是绕回来的布圈，两条垂带，中间一个包起来的结，脖子上一圈细带。相对结心的厘米数。"""

    def __init__(self, sh):
        self.sh, self.k = sh, sh.st.bow_size
        self.z = sh.st.bow_z
        self.y = float(self.chest(0., self.z))

    def chest(self, x, z):
        """胸前布面（含门襟）的 y；结以上按斜率顺延，不去追脖子。"""
        F, zz = self.sh.F, self.z - .3
        x, z = np.broadcast_arrays(np.asarray(x, float), np.asarray(z, float))
        y0, y1 = F.front(x, np.full(x.shape, zz), .98), F.front(x, np.full(x.shape, zz - 1.2), .98)
        return np.where(z < zz, F.front(x, np.minimum(z, zz), .98), y0 + (z - zz) * (y0 - y1) / 1.2)

    def place(self, dx, dz, c):
        x, z = dx * self.k, self.z + dz * self.k
        return np.stack([x, self.chest(x, z) - c * self.k, z], -1)

    def wing(self, sd):
        """一片翼：前片从结出来，在外沿折回去，后片回到结里。(绕圈, 上下, 3)，按左边（+X）做。"""
        a = np.radians((0 if sd > 0 else -2.5) + self.sh.st.bow_up)
        top = ((.30, .46), (1.5, .98), (3.5, 1.15), (6.5, .30))
        bot = ((.30, -.52), (1.45, -1.62), (3.1, -2.85), (4.95, -3.95))
        u, bk = np.array(WU).T
        T, L = [spline(np.c_[np.array(q), np.zeros(4)], u)[:, :2] for q in (top, bot)]
        h = (WV + 1) / 2
        xz = L[:, None] * (1 - h)[None, :, None] + T[:, None] * h[None, :, None]
        ax = unit((T + L)[8] - (T + L)[2])                              # 翼的轴向
        f = u[:, None]
        v = WV[None]
        xz = xz + ax * (.16 * (1 - v ** 2) * f ** 3)[..., None]         # 外沿微微鼓
        arc = np.sin(np.pi * np.where((bk > 0) & (bk < 1), .5 - abs(bk - .5) * .6, 0))
        xz = xz + ax * (.26 * arc)[:, None, None]
        puff = np.sin(np.pi * np.clip(u, 0, 1) ** .95) ** 1.2 * step(-.10, .34, u)
        cf = .82 + 1.25 * puff[:, None] * (1 - .32 * v ** 2) + .08 * f
        # 从结放射的折：两条谷，上面那条走得远，下面那条短；谷边各垫起一道棱，影子才是一头宽一头尖的楔形
        g = lambda c, w: np.exp(-((v - c) / w) ** 2)
        H = np.linalg.norm(T - L, axis=-1)[:, None]
        e1, e2 = [(1 - step(.10, k, u))[:, None] * H for k in (.64, .46)]
        cf = cf - e1 * (.20 * g(.28, .22) - .10 * g(.66, .22) - .07 * g(-.04, .20)) - e2 * (.17 * g(-.36, .22) - .09 * g(-.70, .20))
        cb = np.full_like(cf, .50) + .10 * puff[:, None]
        c = np.where(bk[:, None] >= 1, cb, np.where(bk[:, None] <= 0, cf, .90 * (1 - bk[:, None]) + .5 * bk[:, None]))
        x, z = xz[..., 0], xz[..., 1]
        x, z = x * np.cos(a) - z * np.sin(a), x * np.sin(a) + z * np.cos(a)
        return self.place(x, z, c)

    def tail(self, sd):
        """一条垂带：贴着胸口往外下方走，末端斜切。(从上到下, 内到外, 3)"""
        inn = ((.10, -.35), (.42, -2.3), (.95, -5.4), (1.75, -8.75)) if sd > 0 else ((.10, -.35), (.45, -2.4), (1.05, -5.6), (1.95, -8.95))
        ext = ((.55, -.30), (2.3, -2.75), (3.95, -4.65), (5.45, -5.85)) if sd > 0 else ((.55, -.30), (2.35, -2.85), (4.05, -4.75), (5.6, -5.95))
        u = np.array([0, .10, .22, .35, .48, .61, .74, .86, .965, 1])
        v = np.array([0, .06, .28, .5, .72, .94, 1])
        I, X = [spline(np.c_[np.array(q), np.zeros(4)], u)[:, :2] for q in (inn, ext)]
        xz = (I[:, None] * (1 - v)[None, :, None] + X[:, None] * v[None, :, None]) * self.sh.st.bow_tail
        U, V = u[:, None], v[None]
        c = .16 + .85 * step(.30, 1, U) + .30 * step(.1, .5, U) * np.sin(np.pi * V)
        c = c + .30 * step(.05, .3, U) * (1 - step(.5, 1.05, U)) * (np.exp(-((V - .70) / .16) ** 2) - np.exp(-((V - .42) / .16) ** 2))
        c = c + .22 * step(.6, 1, U) * np.cos(2.2 * np.pi * V)
        return self.place(xz[..., 0], xz[..., 1], c)

    def knot(self):
        """结：绕着翼根包一圈的布，两侧收进去。(左右, 绕圈, 3)"""
        n = 14
        X = np.array([-.70, -.86, -.80, -.46, -.14, .18, .50, .80, .86, .70])
        S = np.array([.60, .88, 1.0, 1.05, .90, 1.03, 1.06, 1.0, .88, .60])   # 中间一道裹出来的折
        a = np.arange(n) * 2 * np.pi / n
        G = np.zeros((len(X), n, 3))
        for i, (x, k) in enumerate(zip(X, S)):
            c = .86 + 1.0 * k * np.sign(np.sin(a)) * np.abs(np.sin(a)) ** .7
            z = .92 * k * np.sign(np.cos(a)) * np.abs(np.cos(a)) ** .8
            G[i] = self.place(x * (1 + .10 * z) + (.13 * np.cos(a) if abs(x) < .6 else 0), z, c)
        return G

    def band(self):
        """脖子上的细带，压在领面底下。(沿带子, 宽, 3)"""
        sh = self.sh
        t = np.concatenate([np.linspace(0, .5, 5)[:-1], np.linspace(.5, 1, 9)])
        p = spline(BAND, t)
        fr = step(.55, .72, t)
        p = p + (sh.F.put(p, .95, 5) - p) * fr[:, None]
        p[-1] = [.3, self.y - .5, self.z + .1]
        q = np.concatenate([p[:0:-1] * [-1, 1, 1], p])
        fr = np.concatenate([fr[:0:-1], fr])
        _, g = sh.F.at(q)
        c = q - [0, sh.b._n(sh.b.neck[2, 0])[2], 0]
        c[:, 2] = 0
        n = unit(unit(g) * fr[:, None] + unit(c) * (1 - fr)[:, None])
        d = unit(np.cross(n, np.gradient(q, axis=0)))
        w = .46 + .26 * fr
        v = np.array([-1, 0, 1])
        return q[:, None] + d[:, None] * (w[:, None] * v)[..., None] + n[:, None] * (.05 * (1 - v ** 2))[None, :, None]


def _measure(G, wrap=False):
    """格子的纸样坐标：i 方向按中线弧长，j 方向按离中线的真实距离。"""
    m = G.shape[1] // 2
    a = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(G, axis=0), axis=-1).mean(1))])
    d = np.concatenate([np.zeros((len(G), 1)), np.cumsum(np.linalg.norm(np.diff(G, axis=1), axis=-1), 1)], 1)
    d = d - (d[:, m:m + 1] if G.shape[1] % 2 else d[:, -1:] / 2)
    return np.stack([np.repeat(a[:, None], G.shape[1], 1), d], -1)


# ---- 组装 -------------------------------------------------------------------------------------------
class Make:
    """一套衬衫的全部零件和贴图排版。"""

    def __init__(self, b, st):
        self.b, self.st = b, st
        sh = self.sh = Shell(b, st)
        self.cells, self.parts, self.info, self.cloth = {}, [], {}, {}
        C = self.cells
        C["body"] = Cell(8, 8, min(24.5, 2028 / (np.ptp(sh.q[:, 0]) + .24), 1096 / (np.ptp(sh.q[:, 1]) + .24)), sh.q)
        C["sleeve"] = Cell(8, 1112, min(24., 926 / (np.ptp(sh.sq[:, 1]) + .24), 992 / (np.ptp(sh.sq[:, 0]) + .24)), sh.sq)
        nm = sh.names
        # 衣身、袖子、袖口
        g = Bag()
        g.add(sh.v[sh.src], sh.f, C["body"].uv(sh.q), sh.w[sh.src])
        self.cloth["body"] = sh.q, sh.v[sh.src], sh.f
        for sd in (1, -1):
            i = sh.sG[sd].ravel()
            g.add(sh.v[i], sh.sf, C["sleeve"].uv(sh.sq), sh.w[i], flip=sd < 0)
        cf = [_cuff(sh, sd) for sd in (1, -1)]
        C["cuff"] = Cell(1706, 1480, 22., cf[0][2])
        def arm(v, sd):                                                  # 袖口的权重：小臂，加一点手
            w = np.zeros((len(v), len(nm)))
            k = "Left" if sd > 0 else "Right"
            h = _wrist(b, np.abs(v[:, 0]))
            w[:, nm.index(k + "ForeArm")], w[:, nm.index(k + "Hand")] = 1 - h, h
            return w
        for (v, f, u, *_), sd in zip(cf, (1, -1)):
            g.add(v, f, C["cuff"].uv(u), arm(v, sd), flip=sd < 0)
        # 门襟、扣子、口袋也并在这一件里，只是描边细一半：穿外衣时衬衫会按动作往里收、换权重，分开做的话口袋会浮在原处
        trim = .55
        G, N, H, q, W = _placket(sh)
        u = q.reshape(-1, 2)
        C["placket"] = Cell(1960, 1112, min(26., 924 / u[:, 1].max()), u)
        self.cloth["placket"] = u, (G + N * H).reshape(-1, 3), _quads(np.arange(len(u)).reshape(q.shape[:2]))
        g.add(self.cloth["placket"][1], self.cloth["placket"][2], C["placket"].uv(u), W.reshape(-1, W.shape[-1]), thin=trim)
        bv, bf, bu = _button()
        C["button"] = Cell(1960, 2048 - 80, 62., bu * 1.0)
        G, N, W, y = G[:-1, 3], N[:-1, 3], W[:-1, 3], q[:-1, 3, 1]          # 中线，不算顶上那一行
        self.info["buttons"], self.info["placket"], self.info["brim"] = [], (G[:, 2], y), None if st.with_bow else q[-2]
        for z in st.buttons:
            c, nn, w = [np.stack([np.interp(z, G[:, 2], a) for a in A.T]) for A in (G, N, W)]
            nn[0] = 0
            up = np.cross([1., 0, 0], nn)
            g.add(_frame(c + unit(nn) * .185, unit(nn), up * np.sign(up[2]))(bv), bf, C["button"].uv(bu), w, thin=trim)
            self.info["buttons"].append(float(np.interp(z, G[:, 2], y)))
        for (_, _, _, q, nn), sd in zip(cf, (1, -1)):
            v = bv * [.82, .82, .9]
            g.add(_frame(q - nn * .01, nn, np.array([1., 0, 0]))(v), bf, C["button"].uv(bu), arm(q[None], sd)[0], thin=trim)
        surf = self.surf = Surf(sh.q, sh.f, sh.v[sh.src], sh.w[sh.src])
        if st.with_pocket:
            v, f, u, w, c, rt, up = _pocket(sh, surf)
            C["pocket"] = Cell(1402, 1480, 34., u)
            g.add(v, f, C["pocket"].uv(u), w, thin=trim)
            self.cloth["pocket"] = u, v, f
            self.info["pocket"] = (c, rt, up)
        self.parts.append(g.part("shirt", "shirt", nm, .0011, st.white_ink))
        if st.with_badge and st.with_pocket:                             # 徽章是硬的，整块一个权重，单独一件
            bv, bf, bu = _badge()
            c, rt, up = self.info["pocket"]
            p3, n3, w3 = surf.at([c + rt * -.85 + up * 2.25])
            q3, _, _ = surf.at([c + rt * -.85 + up * 3.25])
            C["badge"] = Cell(1012, 1700, 128 / 2.4, bu)
            g = Bag()
            g.add(_frame(p3[0] + n3[0] * .10, n3[0], unit(q3[0] - p3[0]))(bv), bf, C["badge"].uv(bu), w3)
            self.parts.append(g.part("badge", "shirt", nm, .0005, st.badge_ink))
        # 领子
        g = Bag()
        v, f, u, back, w, roll = _collar(sh)
        C["collar"], C["collar_in"] = Cell(1012, 1112, 44., u), Cell(1012, 1500, 19., u)
        g.add(v, f, np.where(back[:, None] > 0, C["collar_in"].uv(u), C["collar"].uv(u)), w)
        self.cloth["collar"] = u[back < 1], v[back < 1], None
        self.info["roll"] = roll
        self.parts.append(g.part("collar", "shirt", nm, .0011, st.white_ink))
        if st.with_bow:
            self._bow()

    def _bow(self):
        sh, st, C = self.sh, self.st, self.cells
        bw, g = Bow(sh), Bag()
        one = 1024
        p, _, w = self.surf.at(sh.map["f", 1]([[1.0, st.bow_z]]))
        # 领结整体跟着胸口走，左右肩的权重取平均，免得抬手时歪
        w = w[0]
        nm = sh.names
        flip = [nm.index(n.replace("Left", "Right") if "Left" in n else n.replace("Right", "Left")) for n in nm]
        w = (w + w[flip]) / 2
        W = {sd: bw.wing(sd) for sd in (1, -1)}
        T = {sd: bw.tail(sd) for sd in (1, -1)}
        self.info["bow"] = (W, T)
        mw, mt = _measure(W[1]), _measure(T[1])
        big = np.concatenate([m.reshape(-1, 2) for m in (mw, _measure(W[-1]))])
        long = np.concatenate([m.reshape(-1, 2) for m in (mt, _measure(T[-1]))])
        d = 1 / max(bw.k, 1)                                             # 结做大时格子不跟着变大
        for k, (nk, sd) in enumerate((("L", 1), ("R", -1))):
            C["wing" + nk] = Cell(6, 6 + k * 276, 48. * d, big, one)
            C["tail" + nk] = Cell(6 + k * 420, 562, 44. * d, long, one)
        own = []

        def shut(G, *rows):                                              # 藏在结里的那几行厚度收到 0，断口合拢
            k = np.ones((len(G), 1))
            k[list(rows)] = 0
            return k
        C["wing_in"], C["tail_in"] = Cell(668, 6, 24. * d, big, one), Cell(668, 146, 22. * d, long, one)
        for nk, sd in (("L", 1), ("R", -1)):
            for G, m, key, bd, th in ((W[sd], _measure(W[sd]), "wing", (0, 0, 1, 1), shut(W[sd], 0, -1) * (.30 + .14 * (1 - WV ** 4))), (T[sd], _measure(T[sd]), "tail", (0, 1, 1, 1), shut(T[sd], 0) * .30)):
                v, f, u, back = sheet(G, th, m, borders=bd)
                uv = np.where(back[:, None] > 0, C[key + "_in"].uv(u), C[key + nk].uv(u))
                own.append((key, nk, g.n, len(v), u))
                k = m[..., 0].size
                self.cloth[key + nk] = u[:k], v[:k] * [sd, 1, 1], [q[::sd] for q in f if max(q) < k]
                g.add(v * [sd, 1, 1], f, uv, w, flip=sd < 0)
        G = bw.knot()
        n = G.shape[1]
        G = np.concatenate([G, G[:, :1]], 1)
        a = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(G[2], axis=0), axis=1))])
        u = np.stack(np.broadcast_arrays(np.array([-1.3, -1.02, -.80, -.46, -.14, .18, .50, .80, 1.02, 1.3])[:, None], a[None]), -1).reshape(-1, 2)
        C["knot"] = Cell(880, 146, 48. * d, u, one)
        self.cloth["knot"] = u, G.reshape(-1, 3), _quads(np.arange(G[..., 0].size).reshape(-1, n + 1))
        g.add(G.reshape(-1, 3), _quads(np.arange(G[..., 0].size).reshape(-1, n + 1)), C["knot"].uv(u), w)
        G = bw.band()
        m = _measure(G)
        h = m[len(m) // 2, 0, 0]
        m[..., 0] = np.abs(m[..., 0] - h)                               # 左右共用
        v, f, u, back = sheet(G, shut(G, 0, -1) * .16, m, borders=(0, 0, 1, 1), hem=shut(G, 0, -1) * .30)
        k = m[..., 0].size
        half = v[:k, 0] > -1e-6                                          # 贴图左右共用，影子按左半边算
        self.cloth["band"] = u[:k], np.where(half[:, None], v[:k], np.nan), [q for q in f if max(q) < k and half[q].all()]
        used = np.unique(np.concatenate(f))
        to = np.zeros(len(v), int)
        to[used] = np.arange(len(used))
        v, u, back, f = v[used], u[used], back[used], [to[q].tolist() for q in f]
        u = np.stack([np.abs(u[:, 0]), u[:, 1]], -1)
        C["band"] = Cell(6, 806, 42., u, one)
        ww = _nearest_weights(sh, v)
        k = step(3.5, .8, np.abs(v[:, 0]))[:, None] * (v[:, 1:2] < 0)
        g.add(v, f, C["band"].uv(u), ww * (1 - k) + w * k)
        self.parts.append(g.part("bow", "bow", nm, .0010, st.bow_ink, springs=self._sway(bw, W, T, own, g)))

    def _sway(self, bw, W, T, own, g):
        """飘动链：两条垂带各两节，两片翼各一节（只动外面大半截）。"""
        V, out = np.concatenate(g.v), []
        for key, nk, o, n, u in own:
            sd = 1 if nk == "L" else -1
            if key == "tail":
                G, t = T[sd], np.clip(u[:, 0] / u[:, 0].max(), 0, 1)
                pts = [G[i, 3] * [sd, 1, 1] for i in (0, 5, -1)]
                k1 = step(.40, .78, t)
                w = [step(.04, .42, t) * (1 - k1), k1]
            else:
                G, d = W[sd], np.abs(V[o:o + n, 0]) / (SPAN * bw.k)
                pts = [(G[1, 4] + G[-2, 4]) / 2 * [sd, 1, 1], (G[8, 4] + G[9, 4]) / 2 * [sd, 1, 1]]
                w = [.85 * step(.16, .85, d)]
            full = {}
            for i, a in enumerate(w):
                full[i] = np.zeros(len(V))
                full[i][o:o + n] = a
            out.append(dict(name="bow_" + key + nk, parent="Spine2", points=[tuple(float(c) * .01 for c in p) for p in pts], w=full))
        return out


# ---- 贴图 -------------------------------------------------------------------------------------------
# 白布的几档颜色（乘在布的本色上）：亮边、本色、淡影、中影、最深的影（折影按浓度盖它）、线、针脚
HI, BASE, SOFT, FOLD, DEEP, LINE, SEW = "#FFFFFF", "#F8F8FC", "#ECEDF6", "#D9DBEB", "#ABAFCE", "#7E819F", "#C2C5DA"
SUN = np.array([.24, -.62, .75])         # 画投影用的光：正前上方，略偏她的左边


def rgb(h):
    return np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)], np.float32) / 255


def ribbon(p, w):
    """折线加宽成多边形，w 可以逐点给。"""
    t = unit(np.gradient(p, axis=0))
    n = np.stack([-t[:, 1], t[:, 0]], -1) * np.broadcast_to(np.asarray(w, float), len(p))[:, None] / 2
    return np.concatenate([p + n, (p - n)[::-1]])


def dashes(p, on=.24, off=.15):
    """折线切成一针一针。"""
    L = arclen(p)
    out = []
    for a in np.arange(off / 2, L[-1] - on * .6, on + off):
        t = np.linspace(a, min(a + on, L[-1]), 3)
        out.append(np.stack([np.interp(t, L, p[:, k]) for k in (0, 1)], -1))
    return out


def offset(p, d):
    """折线往行进方向左手边平移 d。"""
    t = unit(np.gradient(p, axis=0))
    return p + np.stack([-t[:, 1], t[:, 0]], -1) * d


class Canvas:
    """一格画布，按 2 倍画，最后缩小。坐标一律是纸样厘米。"""
    K = 2

    def __init__(self, cell, color):
        self.c, self.s = cell, cell.s * self.K
        self.U, self.V = [a.astype(np.float32) for a in cell.grid(self.K)]
        self.a = np.broadcast_to(rgb(color), (*self.U.shape, 3)).copy()

    def box(self, pts, r):
        """点集外扩 r 厘米的像素范围。"""
        pts = np.asarray(pts)
        x, y = (pts[:, 0] - self.c.u0) * self.s, (self.c.v1 - pts[:, 1]) * self.s
        r, (h, w) = r * self.s, self.U.shape
        lim = lambda lo, hi, n: slice(int(np.clip(lo, 0, n)), int(np.clip(hi + 1, 0, n)))
        return lim(y.min() - r, y.max() + r, h), lim(x.min() - r, x.max() + r, w)

    def lay(self, color, m, at=...):
        """盖一层颜色，m 是不透明度。"""
        a = self.a[at]
        a += (rgb(color) - a) * np.clip(m, 0, 1).astype(np.float32)[..., None]

    def mask(self, polys, blur=0.0):
        """多边形填成 0–1 的遮罩，边缘抗锯齿；blur 是晕开多少厘米。返回 (像素范围, 遮罩)。"""
        from PIL import Image, ImageDraw
        from scipy.ndimage import gaussian_filter
        at = self.box(np.concatenate(polys), .15 + blur * 3)
        h, w = at[0].stop - at[0].start, at[1].stop - at[1].start
        if h < 1 or w < 1:
            return at, None
        im = Image.new("L", (w * 2, h * 2))
        d = ImageDraw.Draw(im)
        for p in polys:
            x, y = (p[:, 0] - self.c.u0) * self.s - at[1].start, (self.c.v1 - p[:, 1]) * self.s - at[0].start
            d.polygon((np.stack([x, y], -1).ravel() * 2).tolist(), fill=255)
        m = np.asarray(im.reduce(2), np.float32) / 255
        return at, gaussian_filter(m, blur * self.s) if blur else m

    def shape(self, polys, color, a=1.0, blur=0.0):
        at, m = self.mask(polys, blur)
        if m is not None:
            self.lay(color, m * a, at)

    def line(self, ps, color, w, a=1.0, blur=0.0):
        self.shape([ribbon(np.asarray(p, float), w) for p in ps], color, a, blur)

    def sew(self, p, a=.9, w=.06):
        """一行针脚：先压一道浅沟，再点上线。"""
        self.line([p], SOFT, .16, .7, .03)
        self.line(dashes(p), SEW, w, a)

    def seam(self, p, a=.8, w=.055, lit=.09):
        """一道缝：细线，旁边一线亮。lit 的正负决定亮线在哪边，0 不画。"""
        if lit:
            self.line([offset(p, lit)], HI, .07, .8)
        self.line([p], LINE, w, a)

    def fold(self, p, tone, to=None, line=0., soft=.10, color=DEEP, ink=LINE, open=False):
        """一块折影：p 是闭合折线，第一个点是根，深浅从根到最远处由 tone 变到 to。line 是描线长度，线那边最深、另一边化开一点。"""
        p = p if len(p) > 30 else rounded(p)
        at, m = self.mask([p], soft)
        if m is None:
            return
        U, V = self.U[at], self.V[at]
        k, to = axis(p), tone if to is None else to
        t = (U - p[0, 0]) * k[0] + (V - p[0, 1]) * k[1]
        a = tone + (to - tone) * step(0, 1, t)
        if open:
            a = a * (.35 + .65 * step(0, .30, t))
        if line:
            q = p if line > 0 else np.concatenate([p[:1], p[:0:-1]])
            q = q[:max(int((arclen(q) < abs(line)).sum()), 3)]
            on = m > .01
            e = np.zeros_like(m)
            e[on] = near(np.stack([U[on], V[on]], -1), q[::3] if len(q) > 6 else q)
            a = a * (1 - .45 * step(.1, 1.3, e))
        self.lay(color, m * a, at)
        if line:
            s = np.linspace(0, 1, len(q))
            w = .015 + .07 * np.sin(np.pi * s ** .7) if open else .10 - .075 * s
            self.line([q], ink, w, .9 * min(1, tone * 1.15))

    def folds(self, fs):
        """[(Fold, 多边形)] 一次画完。"""
        for f, p in fs:
            self.fold(p, f.tone * CALM, f.to and f.to * CALM, f.line * CALM, f.soft, open=f.open)

    def field(self, q, val, g=.3):
        """顶点上的量铺满整格：粗格子插值再放大。val (n, k)。"""
        from scipy.interpolate import LinearNDInterpolator, NearestNDInterpolator
        G = self._coarse(g)
        r = LinearNDInterpolator(q, val)(G)
        bad = np.isnan(r[..., 0])
        r[bad] = NearestNDInterpolator(q, val)(G[bad])
        return [self._up(r[..., k]) for k in range(r.shape[-1])]

    def _coarse(self, g):
        h, w = self.U.shape
        n, m = max(int(h / self.s / g), 2), max(int(w / self.s / g), 2)
        u = self.c.u0 + (np.arange(m) + .5) / m * w / self.s
        v = self.c.v1 - (np.arange(n) + .5) / n * h / self.s
        return np.stack(np.meshgrid(u, v), -1)

    def _up(self, r):
        from PIL import Image
        return np.asarray(Image.fromarray(r.astype(np.float32)).resize(self.U.shape[::-1], Image.BILINEAR))

    def cast(self, cloth, tree, keep=None, g=.16, reach=7.0):
        """布面朝光打光线，返回 (投影, 贴近处的遮挡)，都是 0–1。keep(位置) 挑出要算的地方。"""
        from mathutils import Vector
        from scipy.interpolate import LinearNDInterpolator, NearestNDInterpolator
        from scipy.ndimage import gaussian_filter, median_filter
        q, v, f = cloth
        ok = ~np.isnan(v[:, 0])
        G = self._coarse(g)
        n = normals(np.nan_to_num(v), f)
        P = LinearNDInterpolator(q[ok], np.c_[v, n][ok])(G)
        on = ~np.isnan(P[..., 0])
        if keep is not None:
            on &= keep(np.nan_to_num(P[..., :3]))
        sun, k = unit(SUN), np.arange(9) + .5
        side = unit(np.cross(sun, [0, 0, 1.]))
        rays = [sun, *(unit(sun + (side * a + np.cross(side, sun) * c) * .09) for a, c in ((1, 0), (-1, 0), (0, 1), (0, -1)))]
        z, a = np.sqrt(1 - k / 9), np.pi * (1 + 5 ** .5) * k
        dome = np.stack([np.sqrt(1 - z * z) * np.cos(a), np.sqrt(1 - z * z) * np.sin(a), z], -1)
        out = np.zeros((2, *on.shape))
        for i, j in np.argwhere(on):
            p, m = P[i, j, :3], unit(P[i, j, 3:])
            o = Vector(p + m * .07)
            out[0, i, j] = sum(tree.ray_cast(o, Vector(r), reach)[0] is not None for r in rays) / len(rays)
            t = unit(np.cross(m, [1., 0, .2]))
            for r in dome @ np.stack([t, np.cross(m, t), m]):
                h = tree.ray_cast(o, Vector(r), 1.6)
                out[1, i, j] += 0 if h[0] is None else (1 - h[3] / 1.6) / 9
        if (~on).any() and on.any():                                    # 没算的地方按最近的填，缩小时才不串色
            for r in out:
                r[~on] = NearestNDInterpolator(np.argwhere(on), r[on])(np.argwhere(~on)) if keep is None else 0
        return [self._up(gaussian_filter(median_filter(r, 3), .7)) for r in out]

    def weave(self, a=.007, p=.16):
        """细而规整的平纹。"""
        self.a *= (1 + a * (np.sin(2 * np.pi * self.U / p) * np.sin(2 * np.pi * self.V / p)))[..., None]

    def put(self, img):
        """缩小，贴进整张图。"""
        h, w = self.U.shape
        a = self.a.reshape(h // 2, 2, w // 2, 2, 3).mean((1, 3))
        img[self.c.y:self.c.y + h // 2, self.c.x:self.c.x + w // 2] = np.clip(a, 0, 1)


def _tree(parts):
    """几件零件并成一棵光线树（厘米）。"""
    from mathutils.bvhtree import BVHTree
    v, f = mesh.join([(p.v * 100, p.f) for p in parts])
    return BVHTree.FromPolygons(v.tolist(), f)


def _paint_body(mk, tree):
    sh, g = mk.sh, mk.sh.g
    c = Canvas(mk.cells["body"], BASE)
    v = sh.base[sh.src]
    deg, z = c.field(sh.q, np.stack([np.degrees(sh.off.angle(v)), v[:, 2]], -1))
    left = c.U < 0
    F = lambda at, pts, *a, **k: c.fold(sh.poly(at, pts), *a, **k)
    # 上下渐变，两侧收一点
    c.lay(SOFT, .60 * (1 - step(104, 122, z)) + .35 * np.exp(-((deg - 92) / 22) ** 2) * (1 - step(118, 130, z)))
    # 领子和蝴蝶结落在胸前的影子
    cast, ao = c.cast(mk.cloth["body"], tree, lambda p: (p[..., 2] > 113) & (p[..., 1] < 6))
    c.lay(FOLD, .85 * step(.30, .70, cast))
    c.lay(DEEP, .7 * ao)
    # 鼓包底下往里收的斜面，贴着裙腰的一线最深
    zc = np.where(left, *[PchipInterpolator(*np.array(PUFF[k], float).T[:2])(deg) for k in (1, -1)])
    c.lay(FOLD, .55 * (1 - step(-1.5, -.2, z - zc)))
    c.folds(sh.folds())
    c.lay(DEEP, .9 * (1 - step(105.25, 105.75, z)))
    # 敞开的 V 领：沿边一条门襟翻边，里面朝里的那道边在暗处
    for sd in (1, -1):
        G = g[sd]
        at = lambda w, t=0: sh.q[[sh.at[int(i), t] for i in w]]
        J, m = len(G["low"]) - 1, NF - NK
        sg = 1 if sd > 0 else -1
        edge = at(G["FU"][NR][:NK + 1])
        lip = [sh.q[[sh.at[int(i), 0] for i in r]] for r in G["lf"][:, :NK]]
        c.shape([np.concatenate([edge[:NK], lip[1][::-1]])], DEEP, .55, .05)
        c.line([offset(edge, -sg * 1.9)], SOFT, 1.3, .9, .22)
        c.seam(offset(edge, -sg * 2.35), .55, lit=0)
        c.sew(offset(edge, -sg * .42), .7)
        # 袖窿：压线在衣身这边
        hf = at([G["low"][J][NF], *G["FU"][1:NR + 1, NF]])
        hb = np.concatenate([at([G["low"][J][NF], *G["BU"][1:NR, 0]]), at([G["BU"][NR][0]], 1)])
        for p, w in ((hf, sg), (hb, -sg)):
            p = along(p, np.linspace(0, 1, 60))
            c.line([p], FOLD, .34, .45, .10)
            c.line([p], LINE, .065, .8)
            c.sew(offset(p, w * .42), .5)
        # 肩缝、侧缝
        for p, w in ((at(G["FU"][NR][NK:]), -sg), (at(G["BU"][NR][:m + 1], 1), -sg)):
            c.line([p], LINE, .08, .7)
            c.sew(offset(p, w * .35), .5)
        c.seam(along(at(G["low"][4:, NF]), np.linspace(0, 1, 40)), .5, .06, 0)
        # 后领口一道深影，领子压在上面
        c.line([at([*G["BU"][NR][m + 1:]])], FOLD, 1.6, .8, .3)
        hole = np.concatenate([hb[1:4][::-1], hf[:4]])
        d = np.full(c.U.shape, 9., np.float32)
        b = c.box(hole, 2.4)
        d[b] = near(np.stack([c.U[b].ravel(), c.V[b].ravel()], -1), hole).reshape(d[b].shape)
        c.lay(DEEP, .60 * step(1.3, .1, d))
        # 后袖窿夹进去的那一条，朝侧面的窄边会接到正面的光；手臂垂下时靠下一段连着旁边一格也翻过来
        c.line([along(hb[1:9], np.linspace(0, 1, 40))], DEEP, 1.1, .85, .12)
        s = np.linspace(0, 1, 40)
        c.line([offset(along(hb[1:7], s), -sg * .7)], DEEP, 1.5 * np.sin(np.pi * s) ** .6 + .02, .85, .12)
    # 过肩的横缝，后中一道长褶、一道短褶
    B_ = lambda pts: sh.line("b", pts, 40)
    # 手臂垂下来肩会往下带，T 姿里两端先抬一点，站着才接近一条横线
    yoke = np.concatenate([B_(((12.55, 128.9), (6.4, 128.85), (.02, 128.7)))[:-1], B_(((-.02, 128.7), (-6.4, 128.85), (-12.55, 128.9)))])
    c.line([offset(yoke, -.30)], FOLD, .55, .5, .10)
    c.seam(yoke, .9, .07, lit=.10)
    c.sew(offset(yoke, .42), .5)
    a, e = B_(((.75, 128.6), (.75, 118), (.75, 103))), B_(((-1.45, 128.6), (-1.4, 125.4), (-1.3, 121.2)))
    c.line([offset(a, .30)], FOLD, .55, .5, .10)
    c.seam(a, .9, .08, lit=-.10)
    c.line([e], LINE, np.linspace(.09, .01, len(e)), .85)
    c.shape([np.concatenate([e[:26], (e[:26] + np.linspace(.55, 0, 26)[:, None] * [1, 0])[::-1]])], DEEP, .40, .06)
    # 门襟在衣身上压出来的影：她的左手边（+X）深一条
    for sd, w, k in ((1, .42, .75), (-1, .25, .45)):
        p = sh.line("f", ((1.30 * sd, 130.4 if mk.st.with_bow else mk.st.vee + 1.6), (1.30 * sd, 118), (1.30 * sd, 103.6)), 50)
        c.line([p], FOLD, w, k, .06)
        c.line([p], LINE, .10, .75 * k)
    # 扣子扯出来的几道短横褶
    for x, y, w in ((-1.35, 116.3, -2.9), (1.35, 107.3, 2.6), (1.35, 121.1, 2.4)):
        F("f", drop((x, y), (x + w, y - .35), (0, .24)), .55, .10, 1.6)
    if "pocket" in mk.info:                                             # 口袋落在衣身上的影
        p, rt, up = mk.info["pocket"]
        w, h, tip = POCKET
        q = np.array([(-w / 2, h / 2), (-w / 2, -h / 2), (0, -h / 2 - tip), (w / 2, -h / 2), (w / 2, h / 2)]) + [-.05, -.12]
        c.shape([p + q[:, :1] * rt + q[:, 1:] * up], DEEP, .60, .05)
    c.weave()
    return c


def _paint_sleeve(mk):
    sh = mk.sh
    c = Canvas(mk.cells["sleeve"], BASE)
    P, n = sh.base[sh.sG[1]], 2 * NR
    ang = np.repeat(np.arange(n + 1)[None] * 360 / n, len(P), 0)
    x, a = c.field(sh.sq, np.stack([P[..., 0].ravel(), ang.ravel()], -1))
    c.lay(SOFT, .45 * step(38, 52, x) + .75 * np.cos(np.radians(a)).clip(0) ** 1.5 * step(14, 20, x))
    c.folds(sh.folds(True))
    c.lay(DEEP, .75 * step(50.35, 51.0, x))                             # 收进袖口的地方
    c.lay(DEEP, .60 * step(17.2, 14.8, x) * step(70, 30, np.minimum(a, 360 - a)))      # 腋窝里
    I = np.arange(P[..., 0].size).reshape(P.shape[:2])
    cap = along(sh.sq[I[0]], np.linspace(0, 1, 100))
    c.line([cap], FOLD, .55, .5, .12)
    c.line([along(sh.sq[I[0, 15:]], np.linspace(0, 1, 40))], DEEP, .9, .8, .12)
    c.line([cap], LINE, .065, .8)
    for j, w in ((0, 1), (-1, -1)):                                     # 袖底缝，两边各画一半
        p = sh.sq[I[:, j]]
        c.line([p], LINE, .08, .7)
        c.sew(offset(p, .32 * w), .5)
    # 袖衩：袖口上面开的一道口，压一条窄边
    s = sh.map["s", 1]
    for da, w in ((0, .07), (11, .05)):
        c.seam(along(s([(51.0, 246 + da), (47, 246 + da), (43.6, 246 + da)]), np.linspace(0, 1, 30)), .75, w, .08)
    c.seam(s([(43.6, 246), (43.1, 251.5), (43.6, 257)]), .75, .05, 0)
    c.weave()
    return c


def _paint_cuff(mk):
    c = Canvas(mk.cells["cuff"], BASE)
    U, V = c.U, c.V
    L, t0 = mk.st.cuff_len, .20                                         # 外面那一段从 t0 到 t0 + L
    c.lay(SOFT, .6 * step(t0 + 1.5, t0, U) + .35 * step(t0 + L - 2.2, t0 + L, U))
    top = V.max()
    c.lay(FOLD, .5 * step(1.0, 0, V) * (U < t0 + L))                    # 压在叠片底下的那头
    y = np.linspace(.1, top - .2, 90)
    for x in (t0 + .42, t0 + L - .42):
        c.sew(np.stack([np.full(90, x), y], -1), .85)
    e = top - .50
    c.line([np.array([(t0 + .5, e), (t0 + L - .5, e)])], SOFT, .5, .6, .1)
    c.sew(np.stack([np.linspace(t0 + .45, t0 + L - .45, 30), np.full(30, e)], -1), .7)
    c.weave()
    c.lay(LINE, .80 * step(t0 + L + .05, t0 + L + .25, U))              # 里面：背着光，比外面暗得多，才看得出是袖口里头
    return c


def _paint_placket(mk, tree):
    c = Canvas(mk.cells["placket"], "#FAFAFD")
    q = mk.cloth["placket"][0]
    c.lay(SOFT, .8 * step(q[:, 1].max() * .45, 0, c.V))
    cast, ao = c.cast(mk.cloth["placket"], tree, g=.2)
    c.lay(FOLD, .85 * step(.25, .75, cast) + .4 * ao)
    c.lay(SOFT, .6 * step(.35, 1.2, c.U))
    c.lay(FOLD, .8 * step(1.04, 1.16, abs(c.U)))
    y = np.linspace(.2, q[:, 1].max(), 160)
    zs, ys = mk.info["placket"]
    Y = lambda z: np.interp(z, zs, ys)
    for z0, z1, k, t in ((118.4, 120.3, 1.1, .20), (113.0, 116.0, .7, .22), (108.6, 110.2, .7, .42), (105.4, 106.9, .2, .85)):
        c.fold(np.array([(-1.0, Y(z0)), (1.0, Y(z0 + k)), (1.0, Y(z1 + k * .6)), (0, Y(z1 + k * .1)), (-1.0, Y(z1))]), t, soft=.10)
    for x in (-.88, .88):
        c.sew(np.stack([np.full(160, x), y], -1), .75)
    if mk.info["brim"] is not None:                                     # 顶上那条 V 边，压线接着衣身领口的走
        p = mk.info["brim"]
        c.shape([np.concatenate([p, p[::-1] + [0, .5]])], DEEP, .8)
        c.sew(offset(p, -.42), .7)
    a = np.linspace(0, 2 * np.pi, 25)
    for b in mk.info["buttons"]:
        c.line([np.array([(0, b - .68), (0, b), (0, b + .68)])], LINE, .06, .55)
        c.shape([np.stack([.50 * np.cos(a) - .07, b + .50 * np.sin(a) - .13], -1)], DEEP, .75, .03)
    c.weave()
    return c


def _paint_button(mk):
    c = Canvas(mk.cells["button"], "#FBFBFE")
    r = np.hypot(c.U, c.V)
    c.lay(SOFT, step(.25, -.35, c.U * .4 + c.V))
    a = np.linspace(0, 2 * np.pi, 33)
    ring = lambda k: np.stack([k * np.cos(a), k * np.sin(a)], -1)
    c.line([ring(.335)], DEEP, .055, .75)
    c.line([ring(.30) + [.012, .03]], HI, .035, .9)
    c.shape([ring(.042) + [x, y] for x in (-.085, .085) for y in (-.085, .085)], "#7B80A8", .9)
    c.lay(FOLD, .7 * step(.41, .47, r))
    return c


def _paint_pocket(mk):
    c = Canvas(mk.cells["pocket"], "#FAFAFD")
    w, h, tip = POCKET
    top = h / 2
    c.lay(SOFT, .5 * step(1.5, -h / 2, c.V))
    o, rt, up = mk.info["pocket"]                                       # 衣身上的折影接着画过来
    c.folds([(f, np.stack([(p - o) @ rt, (p - o) @ up], -1)) for f, p in mk.sh.folds() if f.at == "f"])
    out = np.array([(-w / 2, top), (-w / 2, -top), (0, -top - tip), (w / 2, -top), (w / 2, top)])
    ins = np.array([(-w / 2 + .28, top - 1.9), (-w / 2 + .28, -top + .16), (0, -top - tip + .32), (w / 2 - .28, -top + .16), (w / 2 - .28, top - 1.9)])
    c.line([out[k:k + 2] for k in range(4)], FOLD, .20, .8, .03)
    c.line([out[k:k + 2] for k in range(1, 3)], LINE, .07, .5)
    for k in range(4):
        c.sew(np.linspace(ins[k], ins[k + 1], 20), .8)
    hem = lambda y: np.stack([np.linspace(-w / 2 + .05, w / 2 - .05, 40), np.full(40, y)], -1)
    c.line([hem(top - 1.98)], FOLD, .34, .7, .08)                       # 袋口的宽边
    c.seam(hem(top - 1.86), .75, lit=.10)
    c.sew(hem(top - 1.62), .7)
    for s in (-1, 1):                                                   # 袋口两角的三角加固
        t = np.array([(s * (w / 2 - .22), top - .2), (s * (w / 2 - .22), top - 1.25), (s * (w / 2 - .85), top - .2)])
        c.line(dashes(np.concatenate([t, t[:1]]), .16, .10), SEW, .055, .8)
    if mk.st.with_badge:                                                # 徽章的影子
        a = np.radians(np.arange(0, 360, 10))
        r = lambda t: np.sign(t) * abs(t) ** .45
        c.shape([np.stack([-.85 + 1.24 * r(np.cos(a)) - .12, 2.25 + 1.24 * r(np.sin(a)) - .22], -1)], DEEP, .8, .05)
    c.weave()
    return c


def _paint_collar(mk):
    c = Canvas(mk.cells["collar"], BASE)
    q = mk.cloth["collar"][0]
    x1, y0, y1, roll = q[:, 0].max(), q[:, 1].max(), q[:, 1].min(), mk.info["roll"]
    U, V = c.U, c.V
    c.lay(HI, .9 * np.exp(-((V - roll + .5) / .7) ** 2))                 # 翻折处一道亮
    c.lay(SOFT, .9 * step(roll - 1.4, y1, V) * step(1, x1, U) + .5 * step(6, 0, U) * step(roll, y1, V))
    c.lay(FOLD, .85 * step(roll - .15, roll + .5, V))                    # 立起来的领脚朝里，在暗处
    c.lay(DEEP, .55 * step(roll + .6, y0, V))
    # 领面上两道淡淡的斜影
    for pts, t in ((((-4.6, .5), (-2.6, .3), (-2.0, 1.6), (-3.0, 3.0), (-4.3, 2.6)), .22), (((-9.6, .4), (-7.4, .3), (-7.0, 2.0), (-8.4, 3.2)), .20),
                   (((-13.2, .3), (-11.8, .3), (-11.2, 2.4), (-12.4, 3.4)), .18)):
        c.fold(np.array(pts, float) + [x1, y1], t, t * .4, soft=.14)
    k = .42
    c.sew(np.stack([np.linspace(0, x1 - k, 120), np.full(120, y1 + k)], -1), .9)
    c.sew(np.stack([np.full(40, x1 - k), np.linspace(y1 + k, roll - .2, 40)], -1), .9)
    c.lay(FOLD, .8 * np.maximum(step(y1 + .03, y1 - .05, V), step(x1 - .03, x1 + .05, U)))     # 布边
    c.weave()
    return c


def _paint_inside(cell, color, deep, y, a=.8):
    """朝里的那面：一块平色，y 两端之间加深。"""
    c = Canvas(cell, color)
    c.lay(deep, a * step(*y, c.V))
    return c


def _paint_shirt(mk, path):
    from PIL import Image
    img = np.broadcast_to(rgb("#F0F0F8"), (SIZE, SIZE, 3)).copy()
    by = {p.name: p for p in mk.parts}
    tree = _tree([by[k] for k in ("collar", "bow") if k in by])
    todo = [_paint_body(mk, tree), _paint_sleeve(mk), _paint_cuff(mk), _paint_placket(mk, tree), _paint_button(mk), _paint_collar(mk)]
    todo += [paint(mk) for k, paint in (("pocket", _paint_pocket), ("badge", _paint_badge)) if k in mk.cells]
    r = mk.info["roll"]
    todo.append(_paint_inside(mk.cells["collar_in"], "#C4C6E0", "#9A9FC6", (r - .2, r - 2.5)))
    for c in todo:
        c.put(img)
    Image.fromarray((img * 255 + .5).astype(np.uint8)).save(path)
    return path


def mix(a, b, t):
    """两个十六进制颜色按 t 混合。"""
    c = rgb(a) * (1 - t) + rgb(b) * t
    return "#%02X%02X%02X" % tuple(int(round(float(x) * 255)) for x in c)


def leaf(p0, p1, w, bend=0.):
    """两头尖的叶形折影，w 是最宽处。"""
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
    t = np.linspace(0, 1, 19)[1:-1, None]
    d = unit(p1 - p0)
    n = np.array([-d[1], d[0]])
    mid, k = p0 + (p1 - p0) * t + n * bend * np.sin(np.pi * t), np.sin(np.pi * t ** .8) * w / 2 * n
    return np.concatenate([p0[None], mid + k, p1[None], (mid - k)[::-1]])


def _edges(q):
    """格子点里 V 最大、最小的两条边。"""
    u = q[:, 0].round(2)
    pick = lambda y: np.array([q[u == a][np.argmax(q[u == a][:, 1] * y)] for a in np.unique(u)])
    return pick(1), pick(-1)


def _paint_bow(mk, path):
    from PIL import Image
    st = mk.st
    base, deep = mix(st.bow, st.bow_deep, .62), mix(st.bow_deep, "#6C92EC", .45)
    hi, near_, dark, ink = mix(st.bow, "#FFFFFF", .45), mix(deep, "#4A72D0", .42), mix(deep, "#2F54AE", .62), mix(st.bow_ink, deep, .22)
    img = np.broadcast_to(rgb(base), (1024, 1024, 3)).copy()
    by = {p.name: p for p in mk.parts}
    all_ = _tree([by["bow"], by["collar"]])
    curve = lambda pts: spline(pts, np.linspace(0, 1, 28))
    pen = lambda c, pts, w, a=.9: c.line([curve(pts)], ink, np.linspace(w, .02, 28), a)

    def almond(c, p0, p1, w, bend, tone, lw=.075):
        """结边上那块杏仁形的折影：芯子深，上下各一笔线，上面那笔重。"""
        p = leaf(p0, p1, w, bend)
        c.fold(p, tone, tone * .55, 0, .06, near_)
        c.fold(leaf(p0, np.asarray(p0) + (np.asarray(p1) - p0) * .72, w * .55, bend * .6), tone * .8, tone * .2, 0, .07, dark)
        n = len(p) // 2
        c.line([p[:n + 1]], ink, np.linspace(lw, .025, n + 1), .85)
        c.line([np.concatenate([p[:1], p[:n - 1:-1]])[:int(n * .8)]], ink, np.linspace(lw * .7, .015, int(n * .8)), .65)

    for nk, sd in (("L", 1), ("R", -1)):
        j = .14 if sd < 0 else 0                                         # 两边不要一模一样
        # ---- 翼 ----
        c = Canvas(mk.cells["wing" + nk], base)
        q = mk.cloth["wing" + nk][0]
        half = q[:, 0].max() * .5
        U, V = c.U, c.V
        c.lay(deep, .80 * step(3.4, .2, U) + .30 * step(half - 1.6, half, U))
        c.fold(leaf((1.5, 1.05), (half - .5, 1.25), .85, .12), .50, .25, 0, .12, hi)
        c.fold(np.array([(.15, -.10), (1.3, -.50), (3.1, -1.0 - j), (half - .7, -1.25), (half - .2, -1.75), (half - 1.2, -2.3), (2.7, -2.2), (1.2, -1.5), (.15, -.6)]),
               .62, .18, 0, .10, near_)
        almond(c, (.42, .12), (2.95 - j, .10 + j), .80, .10, .95)
        pen(c, ((.15, .40), (.9, .78), (1.9 + j, 1.02)), .07)
        pen(c, ((.15, -.42), (.9, -.86), (2.0, -1.28 - j)), .07)
        c.fold(leaf((half - .15, -.95 + j), (half - 1.9, -.45 + j), .55, .06), .45, .12, 0, .10, near_)
        for e, y in zip(_edges(q), (1, -1)):                             # 两条长边各一线亮
            c.line([offset(e, -y * .10)], hi, .08, .7)
        c.lay(near_, .6 * step(half + .15, half + .9, U))                # 折到后面去的那片
        c.weave(.006, .13)
        c.put(img)
        # ---- 垂带 ----
        c = Canvas(mk.cells["tail" + nk], base)
        q = mk.cloth["tail" + nk][0]
        end = q[:, 0].max()
        U, V = c.U, c.V
        c.lay(deep, .85 * step(end * .70, .5, U))
        c.fold(np.array([(2.0, .75), (3.6, .95), (end * .72, 1.35), (end * .93, 1.95), (end * .86, 1.2), (end * .62, .75), (3.4, .45)]), .60, .16, 0, .10, near_)
        almond(c, (2.35, -.05), (4.75 - j, -.12 - j), .72, -.10, .70, .06)
        c.fold(leaf((end * .97, -.6 - j), (end * .62, -.75), .50, .05), .34, .10, 0, .10, near_)
        cast, ao = c.cast(mk.cloth["tail" + nk], all_, g=.12)
        c.lay(near_, .95 * step(.38, .62, cast))
        c.lay(dark, .7 * step(.38, .62, cast) * step(3.4, .6, U) + .5 * ao)
        for e, y in zip(_edges(q), (1, -1)):
            c.line([offset(e, -y * .10)], hi, .08, .65)
        c.weave(.006, .13)
        c.put(img)
    # ---- 结 ----
    c = Canvas(mk.cells["knot"], mix(base, deep, .35))
    U, V = c.U, c.V
    n = V.max()
    c.lay(near_, .75 * step(.60, .95, abs(U)))
    c.lay(hi, .45 * np.exp(-((U - .10) / .30) ** 2 - ((V - n * .13) / .55) ** 2))
    c.fold(drop((-.30, .15), (-.18, n * .46), (-.17, 0), .3), .85, .35, 1.6, .05, near_, ink)
    c.fold(drop((.42, .30), (.36, n * .30), (.10, 0), -.3), .60, .2, 0, .05, near_)
    c.weave(.006, .13)
    c.put(img)
    # ---- 领口的带子 ----
    c = Canvas(mk.cells["band"], mix(base, deep, .45))
    cast, ao = c.cast(mk.cloth["band"], all_, g=.12)
    c.lay(near_, .95 * step(.35, .65, cast))
    c.lay(dark, .6 * ao)
    c.lay(hi, .55 * step(.52, .58, abs(c.V)) * step(.70, .64, abs(c.V)))
    c.weave(.006, .13)
    c.put(img)
    for k in ("wing_in", "tail_in"):
        _paint_inside(mk.cells[k], near_, dark, (2, -2), .35).put(img)
    Image.fromarray((np.clip(img, 0, 1) * 255 + .5).astype(np.uint8)).save(path)
    return path


def _paint_badge(mk):
    st = mk.st
    c = Canvas(mk.cells["badge"], st.badge)
    c.lay("#FFFFFF", .20 * step(-.4, 1.2, c.V))
    c.lay(st.badge_ink, .22 * step(.2, -1.2, c.V))
    a = np.radians(np.arange(0, 361, 5))
    r = lambda t: np.sign(t) * abs(t) ** .38
    c.line([np.stack([.90 * r(np.cos(a)), .90 * r(np.sin(a))], -1)], "#FFFFFF", .05, .55)
    white = "#F4FFF9"
    cap = lambda x, y, k=.105: np.stack([x + k * np.cos(a), y + k * np.sin(a)], -1)
    P = np.array([(-.52, .40), (-.08, .02), (-.52, -.36)])
    for dx, dy, col, al in ((-.05, -.07, st.badge_ink, .55), (0, 0, white, 1)):       # 终端光标 >_
        o = np.array([dx, dy])
        c.shape([ribbon(P[:2] + o, .21), ribbon(P[1:] + o, .21), *(cap(*(p + o)) for p in P)], col, al)
        c.shape([ribbon(np.array([(.10, -.38), (.56, -.38)]) + o, .19), cap(.10 + dx, -.38 + dy, .095), cap(.56 + dx, -.38 + dy, .095)], col, al)
    return c


_cache = {}


def _make(b=None, st=None, **kw):
    b, st = b or B.Body(), st or Style(**kw)
    key = (b.torso.tobytes(), b.neck.tobytes(), b.arm.tobytes(), repr(sorted(b.joints.items())), repr(st))
    if key not in _cache:
        _cache.clear()
        _cache[key] = Make(b, st)
    return _cache[key]


def build(b=None, st=None, **kw):
    """返回 [Part]：shirt（衣身、袖子、袖口、门襟、扣子、口袋）、badge、collar、bow。kw 是 Style 的字段。"""
    return _make(b, st, **kw).parts


def mats(tex, b=None, st=None, **kw):
    """画贴图，返回 {"shirt", "bow"} 的材质。参数要和 build 用同一套。"""
    mk = _make(b, st, **kw)
    st = mk.st
    os.makedirs(tex, exist_ok=True)
    M = PT.Mat
    out = {"shirt": M(st.white, st.white_shade, _paint_shirt(mk, tex + "/shirt.png"))}
    if st.with_bow:
        out["bow"] = M("#FFFFFF", st.bow_shade, _paint_bow(mk, tex + "/bow.png"))
    return out
