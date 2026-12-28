"""毛线：针织部件表面的高斯，真按针法织。平地是一列一列的 V 字针脚，几列一道沟；绞花是三股辫，每股三列针，一股压一股；领口、袖口、下摆是一道凸一道凹的罗纹；最外面一层绒毛。

    Look(..., strands={"knit_vest": yarn.Knit(paint=…, cables=(yarn.Cable(0), yarn.Cable(.058), yarn.Cable(-.058)))})
    grow(p, mat, st) -> splat.Fur         由 splat.grow 调
    bake(p, mat, st, F, out)              把同一套针脚印进贴图：毛线底下垫的、远处不画毛线时看到的都是它

先把布摊平成一张图纸（横、竖都是米），在图纸上排针脚，再放回三角形上，所以每一针大小一样，布怎么弯都不断。颜色从 paint 那张画里取，只取大片的明暗，画上去的针脚和墨线抹掉。
"""
from dataclasses import dataclass

import numpy as np
from scipy.ndimage import gaussian_filter, grey_closing, map_coordinates

import splat

CELL = .4e-3                                  # 图纸上一格多大（米）


@dataclass(frozen=True)
class Cable:
    """一条绞花。at 是中线离正中多远（米，摊平的布上，往她左手为正）；lobe 是同一边一瓣到下一瓣多长。"""
    at: float
    wide: float = .0225
    lobe: float = .0165
    back: bool = False
    start: float = 0.0                        # 花样上下错开多少


@dataclass(frozen=True)
class Knit:
    paint: str = None                         # 取颜色的画；不给就用材质自己的贴图
    tones: tuple = None                       # (亮处, 影子) 两个颜色：画里只取哪里是影子；不给就把画抹平了直接用
    cables: tuple = ()
    wide: float = 3.6e-3                      # 一针多宽、多高（米）
    tall: float = 3.1e-3
    group: int = 3                            # 平地几列一道沟
    ditch: float = 1.9e-3                     # 沟多宽
    rib: tuple = (3.8e-3, 2.9e-3)             # 罗纹：凸的一列多宽、凹的多宽
    thick: float = .47e-3                     # 毛线的粗细（σ）
    alpha: float = .92
    vary: float = .022                        # 一针一针的深浅差
    lean: float = .42                         # 一针左右两股各往外歪多少
    round: float = .85                        # 绞花的股、罗纹的棱有多圆
    high: float = 1.5e-3                      # 绞花一股压一股差多高
    puff: float = 1.3e-3                      # 一股中间比边上高多少
    gap: tuple = (.915, .855, .815)            # 针脚之间的缝是布色的几成
    seam: tuple = (.76, .63, .56)             # 罗纹和大片之间那道缝
    deep: tuple = (.80, .69, .62)             # 绞花压在下面的那股靠边的颜色
    bright: float = 1.0
    soft: float = .34                         # 明暗交界的宽度
    relief: float = .30                       # 针脚、绞花的圆面自己有多少深浅（不靠明暗交界，亮处也看得出鼓起来）
    fuzz: float = 3.5                         # 每平方厘米几根绒毛
    fuzz_wide: float = .085e-3
    fuzz_long: float = .0045                  # 一根绒毛半截多长
    fuzz_lift: float = .0022
    fuzz_alpha: float = .42
    seed: int = 11


# ---------- 摊平 ----------
def flatten(v, T, down):
    """每个顶点给 (横, 竖) 米。down 是每个三角形里竖的方向。最小二乘：竖着走一米 y 长一米、x 不变，横着反过来。"""
    from scipy.sparse import coo_matrix, eye
    from scipy.sparse.linalg import spsolve
    P = v[T]
    n = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])
    a2 = np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-14)
    n = n / a2
    g = np.stack([np.cross(n, P[:, (i + 2) % 3] - P[:, (i + 1) % 3]) / a2 for i in range(3)], 1)      # (m,3 个角,3) 梯度
    down = down - n * (down * n).sum(1, keepdims=True)
    down /= np.maximum(np.linalg.norm(down, axis=1, keepdims=True), 1e-9)
    w = a2[:, 0] / 2
    m = len(v)
    I, J = np.repeat(T, 3, 1).ravel(), np.tile(T, (1, 3)).ravel()
    L = coo_matrix(((np.einsum("tic,tjc->tij", g, g) * w[:, None, None]).ravel(), (I, J)), (m, m)).tocsc() + eye(m, format="csc") * 1e-12
    out = []
    for h in (np.cross(down, n), down):
        b = np.zeros(m)
        np.add.at(b, T.ravel(), ((g * h[:, None]).sum(2) * w[:, None]).ravel())
        out.append(spsolve(L, b))
    return np.stack(out, -1)


class Sheet:
    """一片摊平的布：图纸上的点落在哪个三角形、贴图的哪个像素。"""

    def __init__(self, g, me, C):
        self.g, self.me, T = g, me, g.T
        Q = C[T[me]] / CELL
        self.lo, hi = Q.reshape(-1, 2).min(0) - 4, Q.reshape(-1, 2).max(0) + 4
        self.box = np.stack([self.lo + 4, hi - 4]) * CELL
        self.ids = splat.stamp(Q, self.lo, tuple(np.ceil((hi - self.lo) / 2).astype(int)[::-1] + 1))
        self.at0, D = Q[:, 0] * CELL, np.stack([Q[:, 1] - Q[:, 0], Q[:, 2] - Q[:, 0]], -1) * CELL
        det = D[:, 0, 0] * D[:, 1, 1] - D[:, 0, 1] * D[:, 1, 0]
        det = np.where(np.abs(det) < 1e-14, 1e-14, det)
        self.inv = np.stack([np.stack([D[:, 1, 1], -D[:, 0, 1]], -1), np.stack([-D[:, 1, 0], D[:, 0, 0]], -1)], 1) / det[:, None, None]

    def find(self, c):
        """图纸上的点 -> 第几个三角形（me 里的序号），布外面是 -1。"""
        i = np.floor((c / CELL - self.lo) / 2 + .5).astype(int)
        on = (i >= 0).all(1) & (i[:, 0] < self.ids.shape[1]) & (i[:, 1] < self.ids.shape[0])
        t = np.full(len(c), -1)
        t[on] = self.ids[i[on, 1], i[on, 0]]
        return t

    def part(self, t, d):
        """图纸上的一段位移 = 两条边各走多少。"""
        return np.einsum("nij,nj->ni", self.inv[t], d)


# ---------- 针脚怎么排（都在图纸上，单位米） ----------
def rows(a, b, step):
    return np.arange(np.ceil(a / step), np.floor(b / step) + 1) * step


def cable(c, y0, y1, st):
    """一条三股辫上的针脚：[(位置, 往下的方向, 一针多宽, 抬多高, 圆面歪向哪, 暗几成)]。"""
    r, L = c.wide * .225, c.lobe * 3
    A, k = c.wide / 2 - r, 2 * np.pi / L
    y = np.arange(y0 - .02, y1 + .02, .1e-3)
    out = []
    X = lambda i, s: A * np.sin(k * (s - c.start) + 2 * np.pi * i / 3)
    Z = lambda i, s: -np.sin(2 * (k * (s - c.start) + 2 * np.pi * i / 3))                  # 从外边往中间走的压在上面
    slope = lambda i, s: A * k * np.cos(k * (s - c.start) + 2 * np.pi * i / 3)
    for i in range(3):
        run = np.cumsum(np.hypot(1, slope(i, y))) * .1e-3
        s = np.interp(np.arange(0, run[-1], st.tall), run, y)
        d = np.stack([slope(i, s), np.ones(len(s))], -1)
        d /= np.linalg.norm(d, axis=1, keepdims=True)
        a = np.stack([d[:, 1], -d[:, 0]], -1)                                            # 横着，往 x 正
        for u in (-1, 0, 1):
            off = u * r * 2 / 3
            p = np.stack([X(i, s), s], -1) + a * off
            h = Z(i, p[:, 1]) * st.high + (1 - (off / r) ** 2) * st.puff
            dark, show = np.full(len(s), .10 * abs(u)), np.ones(len(s), bool)
            for j in range(3):
                if j == i:
                    continue
                e = np.abs(p[:, 0] - X(j, p[:, 1])) / np.hypot(1, slope(j, p[:, 1]))      # 离那一股的中线多远
                over = Z(j, p[:, 1]) > Z(i, p[:, 1])
                show &= ~(over & (e < r * .72))
                dark = np.maximum(dark, over * np.clip(1.25 - (e - r * .72) / .0026, 0, 1))
            p[:, 0] += c.at
            q = show & (p[:, 1] > y0) & (p[:, 1] < y1)
            out.append((p[q], d[q], np.full(q.sum(), 2 * r / 3), h[q] + st.high, (a * (off / r) * st.round)[q], dark[q]))
    return [np.concatenate(x) for x in zip(*out)]


def plain(x, y, st, wide=None, high=0.0, lean=0.0):
    """竖直的几列针脚。x 是每列的中心。"""
    X, Y = [q.ravel() for q in np.meshgrid(x, y)]
    n = len(X)
    return [np.stack([X, Y], -1), np.tile([0.0, 1.0], (n, 1)), np.full(n, wide or st.wide), np.full(n, high), np.zeros((n, 2)), np.zeros(n)]


def panel(box, cables, st):
    """一大片：绞花放好，中间按几列一道沟排满，沟对着绞花的边。"""
    (x0, y0), (x1, y1) = box
    y = rows(y0, y1, st.tall)
    out = [cable(c, y0, y1, st) for c in cables]
    walls = sorted([(c.at - c.wide / 2 - .4e-3, c.at + c.wide / 2 + .4e-3) for c in cables])
    if not walls:
        walls = [(0, 0)]
    x, pitch = [], st.group * st.wide + st.ditch
    for a, b in [(None, walls[0][0])] + [(p[1], q[0]) for p, q in zip(walls, walls[1:])] + [(walls[-1][1], None)]:
        if a is None or b is None:                                                       # 最外面一直排到侧缝
            n = int(np.ceil(((x1 - a) if b is None else (b - x0)) / pitch)) + 1
            at = [st.ditch + i * pitch + (j + .5) * st.wide for i in range(n) for j in range(st.group)]
            x += [a + q if b is None else b - q for q in at]
        else:                                                                            # 两条绞花之间：凑整，两头都是沟
            n = max(1, round((b - a - st.ditch) / pitch))
            w = (b - a - (n + 1) * st.ditch) / (n * st.group)
            x += [a + st.ditch + i * (st.group * w + st.ditch) + (j + .5) * w for i in range(n) for j in range(st.group)]
    out.append(plain(np.array(x), y, st))
    return [np.concatenate(q) for q in zip(*out)]


def ribbing(box, st):
    """一条翻边：凸的列数凑整，左右两半拼起来间隔不变。"""
    (x0, y0), (x1, y1) = box
    n = max(1, round((x1 - x0) / sum(st.rib)))
    return plain(x0 + (np.arange(n) + .5) * (x1 - x0) / n, rows(y0, y1, st.tall), st, st.rib[0], st.puff * .7)


# ---------- 放回布上 ----------
def grow(p, mat, st=Knit(), seen=None, paint=None):
    """一件针织部件上的毛线 -> splat.Fur。"""
    rng = np.random.default_rng(st.seed)
    g, low, sheets = pieces(p, mat, st, seen)
    out = []
    from scipy.spatial import cKDTree

    def spot(s, c):
        """图纸上的点在布的哪里（立体），布外面是很远的地方。"""
        t = s.find(c)
        b = s.part(t, c - s.at0[t])
        return np.where(t[:, None] >= 0, (g.v[g.T[s.me[t]]] * np.c_[1 - b.sum(1), b][..., None]).sum(1), 9.0)
    rims = {k: border(g, [s.me for s, q, _ in sheets if q == k]) for k in {q for _, q, _ in sheets}}      # 布边。两片拼着的地方不算
    rim = {k: cKDTree(q[0]) for k, q in rims.items()}
    clear = lambda s, k, c: rim[k].query(spot(s, c))[0]
    band = []                                                                            # 罗纹边盖着的地方：大片上的针脚让开，边上那道线才干净
    for s, kind, _ in sheets:
        if kind == "rib":
            t = np.repeat(np.arange(len(s.me)), np.maximum(1, (g.area[s.me] / 1.5e-6).astype(int)))
            r = rng.random((len(t), 2))
            r = np.where(r.sum(1, keepdims=True) > 1, 1 - r, r)
            q = g.v[g.T[s.me[t]]]
            band.append(q[:, 0] + (q[:, 1] - q[:, 0]) * r[:, :1] + (q[:, 2] - q[:, 0]) * r[:, 1:])
    band = cKDTree(np.concatenate(band)) if band else None

    def place(s, t, c, d, lift, up, w, tint, dens, lean=None):
        """图纸上 c 处搁一节：d 是一个 σ 长的方向，up 是它往外翘多少。"""
        tri = s.me[t]
        a = s.part(t, d)
        real = np.linalg.norm(a[:, :1] * g.E1[tri] + a[:, 1:] * g.E2[tri], axis=1) / np.maximum(np.linalg.norm(d, axis=1), 1e-9)
        ok = real < 1.8                                                                  # 摊平时压扁了的三角形，放回去会拉成长条
        t, c, d, a, tri, tint = t[ok], c[ok], d[ok], a[ok], tri[ok], tint[ok]
        lift, up, w, dens = (np.broadcast_to(q, len(ok))[ok] for q in (lift, up, w, dens))
        lean = None if lean is None else lean[ok]
        b = s.part(t, c - s.at0[t])
        n = len(t)
        out.append((g.T[tri].astype(np.int32), np.c_[1 - b.sum(1), b].astype("f4"), lift.astype("f4"), np.c_[a, up].astype("f4"),
                    w.astype("f4"), np.clip(tint, 0, 1).astype("f4"), dens.astype("f4"), np.zeros(n, "f4"), np.ones(n, "f4"),
                    np.zeros(n, np.int32), (np.zeros((n, 2)) if lean is None else s.part(t, lean)).astype("f4")))

    def color(s, t, c):
        b = s.part(t, c - s.at0[t])
        T = g.T[s.me[t]]
        q = (g.U[T] * np.c_[1 - b.sum(1), b][..., None]).sum(1)
        return np.stack([map_coordinates(low[..., i], [q[:, 1], q[:, 0]], order=1, mode="nearest") for i in range(3)], -1)
    for s, kind, cables in sheets:
        c, d, wide, high, lean, dark = panel(s.box, cables, st) if kind == "panel" else ribbing(s.box, st)
        ok = s.find(c) >= 0
        c, d, wide, high, lean, dark = (q[ok] for q in (c, d, wide, high, lean, dark))
        a = np.stack([d[:, 1], -d[:, 0]], -1)
        tone = 1 + rng.normal(0, st.vary, len(c))
        for k in (1, -1):                                                                # 一针两股，往下并到一个尖
            foot, head = d * .34 * st.tall + a * (k * .06 * wide)[:, None], -d * .84 * st.tall + a * (k * .41 * wide)[:, None]
            m, half = c + (foot + head) / 2, (head - foot) * .30
            t, room = s.find(m), clear(s, kind, m)
            i = (t >= 0) & (room > .5e-3)
            if kind == "panel" and band is not None:
                room = np.minimum(room, band.query(spot(s, m))[0])
            i &= room > .5e-3
            half = half * np.minimum(1, np.maximum(room * .7, .3e-3) / np.maximum(np.linalg.norm(half, axis=1), 1e-9))[:, None]      # 挨着布边的收短，不戳到边外面去
            tint = color(s, t[i], m[i]) * st.bright * tone[i, None] * (1 - dark[i, None] * (1 - np.array(st.deep)))
            place(s, t[i], m[i], half[i], .3e-3 + high[i] * np.clip(room[i] / 4e-3, 0, 1), 0, st.thick * (wide[i] / 3.6e-3) ** .5 * rng.uniform(.92, 1.08, i.sum()), tint, st.alpha, (a * (k * st.lean) + lean)[i])
        area = g.area[s.me]                                                              # 绒毛：什么方向都有，越长越往外翘
        n = rng.poisson(area.sum() * 1e4 * st.fuzz)
        t = rng.choice(len(s.me), n, p=area / area.sum())
        r = rng.random((n, 2))
        r = np.where(r.sum(1, keepdims=True) > 1, 1 - r, r)
        D = np.linalg.inv(s.inv[t])
        m = s.at0[t] + np.einsum("nij,nj->ni", D, r)
        ok = clear(s, kind, m) > 2.5e-3
        t, m, n = t[ok], m[ok], ok.sum()
        w = rng.uniform(0, 2 * np.pi, n)
        up, long = rng.random(n) ** 2, rng.uniform(.4, 1, n) * st.fuzz_long * .5
        place(s, t, m, np.stack([np.cos(w), np.sin(w)], -1) * long[:, None], .8e-3 + up * st.fuzz_lift, up * rng.uniform(-.5, 1, n) * st.fuzz_long * .4,
              st.fuzz_wide * rng.uniform(.7, 1.3, n), color(s, t, m) * 1.03 + .015, st.fuzz_alpha * rng.uniform(.5, 1, n))
    # 布边：罗纹和大片之间一道缝，罗纹朝外的边收一圈粗线
    if "rib" in rims:
        X, tri, at, way = rims["rib"]
        seam = rim["panel"].query(X)[0] < 2.5e-3 if "panel" in rim else np.zeros(len(X), bool)
        q = (g.U[g.T[tri]] * at[..., None]).sum(1)
        tint = np.stack([map_coordinates(low[..., i], [q[:, 1], q[:, 0]], order=1, mode="nearest") for i in range(3)], -1)
        tint = np.where(seam[:, None], tint * np.array(st.seam), tint * rng.normal(1, st.vary * 1.5, (len(X), 1)))
        n, z = len(X), np.zeros(len(X), "f4")
        out.append((g.T[tri].astype(np.int32), at.astype("f4"), np.where(seam, 1.0e-3, .35e-3).astype("f4"), np.c_[way * np.where(seam, 1.6e-3, 1.1e-3)[:, None], z].astype("f4"),
                    np.where(seam, .30e-3, .62e-3).astype("f4"), np.clip(tint, 0, 1).astype("f4"), np.where(seam, .8, .95).astype("f4"), z, z + 1, z.astype(np.int32), np.zeros((n, 2), "f4")))
    cols = [np.concatenate([x[i] for x in out]) for i in range(11)]
    return splat.Fur(*cols[:10], lean=cols[10], mat=p.mat, st=st)


def border(g, groups, step=1.5e-3):
    """这几组三角形合起来的边，每 step 米一个点；位置重合的边当成连着的。返回 (位置, 三角形, 重心坐标, 顺着边走一米 = 两条边各走多少)。"""
    me = np.concatenate(groups)
    T = g.T[me]
    _, to = np.unique(np.round(g.v * 2e4).astype(int), axis=0, return_inverse=True)
    e = np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]])
    _, i, n = np.unique(np.sort(to.ravel()[e], 1), axis=0, return_index=True, return_counts=True)
    i = i[n == 1]
    a, b = g.v[e[i]].transpose(1, 0, 2)
    long = np.linalg.norm(b - a, axis=1)
    many = np.maximum(1, np.round(long / step).astype(int))
    r = np.repeat(np.arange(len(i)), many)
    k = (np.arange(many.sum()) - np.repeat(np.cumsum(many) - many, many) + .5) / many[r]
    side, tri = i[r] // len(T), me[i[r] % len(T)]
    at = np.zeros((len(r), 3))
    at[np.arange(len(r)), side], at[np.arange(len(r)), (side + 1) % 3] = 1 - k, k
    return a[r] * (1 - k[:, None]) + b[r] * k[:, None], tri, at, np.array([(1, 0), (-1, 1), (0, -1)])[side] / long[r, None]


def pieces(p, mat, st, seen=None):
    """部件拆成一片片摊平的布。返回 (Ground, 抹平的底色, [(Sheet, "panel" / "rib", 绞花)])。"""
    from PIL import Image
    img = np.asarray(Image.open(st.paint or mat.image).convert("RGB"), np.float32) / 255
    A = type("A", (), dict(h=img.shape[0], w=img.shape[1]))
    g = splat.Ground(p, A)
    v, T, U = g.v, g.T, g.U
    P = v[T]
    n = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-15)
    c = P.mean(1)
    pale = np.stack([grey_closing(img[..., i], (15, 15)) for i in range(3)], -1)         # 画上去的针脚、墨线抹掉，大片的明暗留着
    bright = map_coordinates(pale.mean(-1), [U[T].mean(1)[:, 1], U[T].mean(1)[:, 0]], order=1, mode="nearest")
    r = c[:, :2] / np.maximum(np.linalg.norm(c[:, :2], axis=1, keepdims=True), 1e-9)
    out_ = g.ok & ((n[:, :2] * r).sum(1) > -.15) & (True if seen is None else np.asarray(seen) > .02)      # 朝里的是里子，不织
    turn = np.sign((g.D1[:, 0] * g.D2[:, 1] - g.D1[:, 1] * g.D2[:, 0]))
    # 贴图上拼得起来的两片（中缝两边）当一片
    many = g.isle.max() + 1
    side = [np.sign(turn[g.isle == k].sum()) for k in range(many)]                       # 左右对称共用一块贴图的不能拼
    key, to = {}, list(range(many))

    def root(k):
        while to[k] != k:
            k = to[k]
        return k
    for k in range(many):
        for i in np.unique(T[g.isle == k]):
            key.setdefault((*np.round(v[i] * 1e4).astype(int), *np.round(U[i] / 2).astype(int), side[k]), []).append(k)
    for ks in key.values():
        for b in ks[1:]:
            to[root(b)] = root(ks[0])
    isle = np.array([root(k) for k in range(many)])[g.isle]
    sheets, on, plait = [], np.zeros(img.shape[:2], np.float32), np.zeros(img.shape[:2], np.float32)
    for k in np.unique(isle):
        me = np.flatnonzero((isle == k) & out_)
        if g.area[me].sum() < 4e-4:
            continue
        q = U[T[me]].reshape(-1, 2)
        size = q.max(0) - q.min(0)
        strip = max(size) / max(min(size), 1) > 3.5
        if strip:                                                                        # 翻边：里子那一半画得暗
            me = np.flatnonzero((isle == k) & g.ok & (bright > .86))
        use, back = np.unique(T[me], return_inverse=True)
        w, weld = np.unique(np.c_[np.round(v[use] * 2e4), np.round(U[use] / 2)].astype(int), axis=0, return_inverse=True)      # 中缝两边的点焊在一起再摊；一圈的头尾不焊
        weld = weld.ravel()
        V = np.zeros((len(w), 3))
        V[weld] = v[use]
        F = weld[back.reshape(-1, 3)]
        if strip:                                                                        # 罗纹：竖的方向是横过这一条
            y = np.zeros(2)
            y[int(np.argmin(size))] = 1
            down = g.edges(np.broadcast_to(y, (len(me), 2)), me)[1]
        else:
            down = np.broadcast_to([0.0, 0.0, -1.0], (len(me), 3))
        C = flatten(V, F, down)[weld]
        x = v[use][:, 0]
        if not strip:                                                                    # 正中是 0，往她左手为正
            C[:, 0] *= np.sign(((C[:, 0] - C[:, 0].mean()) * (x - x.mean())).sum())
            mid = np.abs(x) < 1e-3
            C[:, 0] -= C[mid, 0].mean() if mid.any() else 0
        full = np.zeros((len(v), 2))
        full[use] = C
        rear = (n[me, 1] * g.area[me]).sum() > 0
        cables = () if strip else tuple(q for q in st.cables if q.back == rear)
        sheets.append((Sheet(g, me, full), "rib" if strip else "panel", cables))
        _print(on, U, T[me])
        x = full[T[me], 0]
        for q in cables:                                                                 # 画里绞花的一瓣一瓣有自己的明暗，不拿它认影子
            _print(plait, U, T[me], (x - q.at) / (q.wide * .62))
    ground = on * (1 - plait) + 1e-4 * on
    for sig in (7, 18):                                                                  # 绞花底下的颜色从两边接过来
        k = np.maximum(gaussian_filter(ground, sig), 1e-7)
        wide = np.stack([gaussian_filter(pale[..., i] * ground, sig) / k for i in range(3)], -1)
        low = wide if sig == 7 else low + (wide - low) * gaussian_filter(plait, 5)[..., None]
    if st.tones:                                                                         # 只问哪里是影子，颜色用设定的两个
        a, b = (np.array([int(q[i:i + 2], 16) / 255 for i in (1, 3, 5)], np.float32) for q in st.tones)
        L = np.array([.299, .587, .114], np.float32)
        s = np.clip(((low @ L) - b @ L) / ((a - b) @ L) * 1.5 - .3, 0, 1)
        s = np.clip((gaussian_filter(s, 9) - .5) * 2.6 + .5, 0, 1)                            # 先抹开再收紧：影子边是顺的，不带画里的毛刺
        s = (s * s * (3 - 2 * s))[..., None]
        for sh, kind, _ in sheets:
            if kind == "rib":
                m = np.zeros(img.shape[:2], np.float32)
                _print(m, U, T[sh.me])
                s[m > 0] = 1
        low = b + (a - b) * s
    return g, low, sheets


def _print(on, U, T, x=None):
    """这些三角形盖住的像素标成 1。x 是三个角上的数，给了就只标插出来在 -1 到 1 之间的那一段。"""
    from PIL import Image, ImageDraw
    m = Image.new("L", on.shape[::-1])
    d = ImageDraw.Draw(m)
    for i, t in enumerate(T):
        q = U[t]
        if x is not None:
            q = _cut(q, x[i])
            if len(q) < 3:
                continue
        d.polygon([tuple(k) for k in q], fill=1, outline=1)
    on[np.asarray(m) > 0] = 1


def _cut(q, x):
    """多边形里 -1 <= x <= 1 的那一块。"""
    for s in (1, -1):
        out, z = [], []
        for (a, u), (b, w) in zip(zip(q, x), zip(np.roll(q, -1, 0), np.roll(x, -1))):
            if s * u <= 1:
                out.append(a), z.append(u)
            if (s * u - 1) * (s * w - 1) < 0:
                k = (s - u) / (w - u)
                out.append(a + (b - a) * k), z.append(u + (w - u) * k)
        if len(out) < 3:
            return []
        q, x = np.array(out), np.array(z)
    return q


# ---------- 印进贴图 ----------
def bake(p, mat, st, F, out):
    """把针脚印进贴图：缝是布色乘 gap，针脚一节节盖上去。里子、接缝照原来的画。"""
    from PIL import Image
    img = np.asarray(Image.open(st.paint or mat.image).convert("RGB"), np.float32) / 255
    g, low, sheets = pieces(p, mat, st)
    H, W = img.shape[:2]
    keep = F.wide > st.fuzz_wide * 2
    T, at, ax, w, tint, dens, lift = (q[keep] for q in (F.tri, F.at, F.axis, F.wide, F.tint, F.dens, F.lift))
    Q = g.U[T]
    c = (Q * at[..., None]).sum(1)
    a = (Q[:, 1] - Q[:, 0]) * ax[:, :1] + (Q[:, 2] - Q[:, 0]) * ax[:, 1:2]
    la = np.maximum(np.linalg.norm(a, axis=1), 1e-6)
    v = g.v[T]
    m3 = np.linalg.norm((v[:, 1] - v[:, 0]) * ax[:, :1] + (v[:, 2] - v[:, 0]) * ax[:, 1:2], axis=1)
    s = np.maximum(w * la / np.maximum(m3, 1e-9), .8)                                      # 粗细换成像素
    e = a / la[:, None]
    la = np.maximum(la, .8)
    acc, sum_, cover = np.zeros((H * W, 3)), np.zeros(H * W), np.zeros(H * W)
    i0 = np.round(c).astype(int)
    up = np.exp(np.minimum(lift, 5e-3) * 1.6e3)
    R = int(np.ceil(min(12, 2.2 * la.max())))
    for dy in range(-R, R + 1):
        for dx in range(-R, R + 1):
            q = i0 + (dx, dy)
            o = q - c
            x, y = (o * e).sum(1), o[:, 0] * -e[:, 1] + o[:, 1] * e[:, 0]
            z = dens * np.exp(-.5 * ((x / la) ** 2 + (y / s) ** 2))
            ok = (z > .01) & (q >= 0).all(1) & (q[:, 0] < W) & (q[:, 1] < H)
            j = q[ok, 1] * W + q[ok, 0]
            np.add.at(cover, j, z[ok])
            np.add.at(sum_, j, z[ok] * up[ok])
            np.add.at(acc, j, (z[ok] * up[ok])[:, None] * tint[ok])
    on = np.zeros((H, W), np.float32)
    for sh, *_ in sheets:
        _print(on, g.U, g.T[sh.me])
    k = (1 - np.exp(-1.5 * cover)).reshape(H, W, 1)
    yarn_ = (acc / np.maximum(sum_, 1e-6)[:, None]).reshape(H, W, 3)
    new = low * np.array(st.gap) * (1 - k) + yarn_ * k
    ink = np.clip((low.mean(-1) - img.mean(-1) - .16) / .1, 0, 1) * (gaussian_filter(on, 2) < .93)      # 片边上的接缝线留着
    new = new * (1 - ink[..., None]) + img * ink[..., None]
    Image.fromarray((np.clip(np.where(on[..., None] > 0, new, img), 0, 1) * 255 + .5).astype("u1")).save(out)
    return out
