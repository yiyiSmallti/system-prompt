"""头：曲面由一张环表定形，眼睛和嘴另外布环线，所以眨眼、口型都是同一套拓扑算出来的形态键。

内部用厘米，原点在下巴尖；d 朝脸前为正。world() 换成世界坐标（米，面朝 -Y）。
环是斜着绕的：正前低、耳下高，所以下颌线本身就是一圈（r=0），下巴不是极点。
"""
from dataclasses import dataclass, field, replace

import numpy as np
from scipy.interpolate import CubicSpline, PchipInterpolator
from scipy.spatial import cKDTree

# 环表：前点(zF,dF) 侧点(zS,w,dS) 后点(zB,dB)，nF / nB 是前后半圈的超椭圆指数，pF 是前半圈的 z 怎么从侧面落到正前，
# eF 是正前那个顶点收圆多少（指数小于 2 时没有它下巴会成一条棱）。
# 圈号 r：头三行是下颌底面（r=-3..-1），r=0 是下颌线，往上 17 圈到头顶。头发按圈号找头皮，r>=5 的圈号别挪。
RINGS = np.array([
    # zF    dF    zS    w     dS    zB    dB    nF    nB   pF   eF
    [1.50, 2.65, 3.30, 1.80, 0.40, 2.60, -0.50, 1.80, 2.00, 1.40, 0.40],
    [0.98, 3.70, 4.10, 3.36, 0.06, 3.30, -1.70, 1.52, 2.00, 1.30, 0.50],
    [0.46, 4.75, 4.16, 4.50, 0.02, 3.80, -2.70, 1.30, 2.00, 1.21, 0.52],
    [0.23, 5.52, 4.14, 5.00, 0.14, 4.02, -3.50, 1.21, 2.00, 1.17, 0.52],
    [0.62, 6.12, 4.44, 5.22, 0.38, 4.14, -4.05, 1.36, 2.00, 1.16, 0.52],
    [1.17, 6.40, 4.78, 5.43, 0.58, 4.30, -4.55, 1.64, 2.00, 1.18, 0.48],
    [1.80, 6.68, 5.12, 5.615, 0.74, 4.48, -5.00, 1.96, 2.01, 1.23, 0.40],
    [2.46, 6.95, 5.46, 5.785, 0.84, 4.72, -5.45, 2.26, 2.04, 1.30, 0.32],
    [3.12, 7.29, 5.82, 5.94, 0.86, 5.02, -5.95, 2.48, 2.08, 1.39, 0.27],
    [3.95, 7.42, 6.24, 6.08, 0.82, 5.46, -6.60, 2.66, 2.12, 1.48, 0.25],
    [4.80, 7.50, 6.76, 6.24, 0.72, 6.10, -7.45, 2.80, 2.16, 1.55, 0.25],
    [5.80, 7.54, 7.40, 6.43, 0.52, 6.95, -8.35, 2.92, 2.18, 1.60, 0.25],
    [7.00, 7.55, 8.16, 6.63, 0.24, 7.95, -9.15, 3.02, 2.20, 1.60, 0.25],
    [8.20, 7.62, 9.02, 6.84, -0.08, 9.05, -9.70, 3.00, 2.20, 1.60, 0.25],
    [9.50, 7.84, 9.98, 7.05, -0.46, 10.30, -9.98, 2.70, 2.20, 1.60, 0.25],
    [11.00, 8.08, 11.30, 7.27, -0.88, 11.80, -9.95, 2.48, 2.20, 1.60, 0.25],
    [12.80, 8.08, 12.90, 7.41, -1.12, 13.40, -9.55, 2.30, 2.15, 1.60, 0.25],
    [14.80, 7.52, 14.90, 7.18, -1.10, 15.10, -8.65, 2.18, 2.10, 1.60, 0.25],
    [17.00, 6.15, 17.10, 6.28, -1.05, 17.00, -7.15, 2.08, 2.00, 1.60, 0.25],
    [19.00, 4.05, 19.00, 4.66, -1.00, 18.95, -5.15, 2.00, 2.00, 1.60, 0.25],
    [20.35, 1.75, 20.35, 2.70, -0.95, 20.35, -3.15, 2.00, 2.00, 1.60, 0.25],
])
POLE_LOW = (0.0, 1.15, 1.95)      # x, d, z：下颌底面中间，藏在脖子里
POLE_TOP = (0.0, -0.82, 20.86)


@dataclass
class Eye:
    """眼眶开口，单位厘米。t 从内眼角 0 到外眼角 1。"""
    inner: tuple = (1.92, 7.26)
    outer: tuple = (5.64, 7.72)
    upper: tuple = ((0.06, 7.74), (0.17, 8.06), (0.34, 8.24), (0.56, 8.28), (0.77, 8.19), (0.91, 7.98))   # (t, z)
    lower: tuple = ((0.10, 6.97), (0.30, 6.75), (0.55, 6.69), (0.78, 6.86), (0.92, 7.22))
    close: float = 0.0        # 0 睁 1 闭
    closed: tuple = ((0.0, 7.24), (0.22, 6.98), (0.52, 6.86), (0.80, 6.97), (1.0, 7.26))  # 闭眼线（弧朝下）
    smile: float = 0.0        # 1 时闭眼线变成弯弯的笑眼（弧朝上）
    wide: float = 0.0         # 睁大
    tilt: float = 0.0         # 上眼睑斜过去：正数内低外高（凶），负数内高外低（难过）
    squint: float = 0.0       # 下眼睑往上顶


@dataclass
class Mouth:
    half: float = 0.74        # 半宽
    z: float = 2.90
    curve: float = -0.06      # 嘴角比中间高多少
    open_up: float = 0.0
    open_down: float = 0.0
    round: float = 0.0        # 嘴角收圆
    push: float = 0.0         # 嘟起
    puff: float = 0.0         # 鼓腮


@dataclass
class Face:
    rings: np.ndarray = field(default_factory=lambda: RINGS.copy())
    eye: Eye = field(default_factory=Eye)
    mouth: Mouth = field(default_factory=Mouth)
    nose: float = 1.0
    socket: float = 1.0
    cheek: float = 1.0
    chin: float = 1.0         # 下巴尖多尖
    brow_z: float = 10.35
    jaw_drop: float = 0.0


def _pow(v, n, e):
    """v^(2/n)，e > 0 时靠近 0 的一段改成直线。"""
    return v * (np.maximum(v * v + e * e, 1e-18) / (1 + e * e)) ** (1 / n - .5)


class Surface:
    """环表插值出来的光滑头形。参数 th 是绕头的角度（0 正前，180 正后），r 是圈号（可为小数，lo 到 hi）。"""
    lo = 0

    @property
    def hi(self):
        return self.lo + self.n - 1

    def __init__(self, rings):
        rings = np.asarray(rings, float)
        self.n = len(rings)
        self.lo = 18 - self.n
        k = np.arange(self.lo, self.hi + 1)
        self.s = CubicSpline(k, rings, axis=0, bc_type="natural")
        # 反查用的密网格（只要前半圈、下颌线以上）
        th = np.linspace(0, 100, 201)
        r = np.linspace(max(self.lo, 0), self.hi, 361)
        T, R = np.meshgrid(th, r, indexing="ij")
        P = self.base(T.ravel(), R.ravel())
        self._g = (T.ravel(), R.ravel(), cKDTree(P[:, [0, 2]]))

    def base(self, th, r):
        th, r = np.broadcast_arrays(np.asarray(th, float), np.asarray(r, float))
        q = self.s(np.clip(r, self.lo, self.hi))
        zF, dF, zS, w, dS, zB, dB, nF, nB = np.moveaxis(q[..., :9], -1, 0)
        pF, eF, eB = (q[..., 9], q[..., 10], .25) if q.shape[-1] > 9 else (1.6, 0, 0)
        a = np.radians(np.abs(th))
        s, c = np.abs(np.sin(a)), np.abs(np.cos(a))
        front = np.abs(th) <= 90
        n = np.where(front, nF, nB)
        e = np.where(front, eF, eB)
        x = w * _pow(s, n, e)
        cc = _pow(c, n, e)
        d = np.where(front, dS + (dF - dS) * cc, dS + (dB - dS) * cc)
        g = np.clip((1.3 - pF) / .3, 0, 1) * (zS - zF) * (dS - dB) / (dF - dS) * ((1 + e * e) / np.maximum(e * e, 1e-9)) ** np.clip(1 / nF - .5, 0, 1) if q.shape[-1] > 9 else 0
        z = np.where(front, zS + (zF - zS) * c ** pF, zS + (zB - zS) * c ** 1.6 + g * c * (1 - c) ** 3)     # 耳后顺着下颌线接着往上一点再落
        return np.stack([x * np.sign(np.where(th == 0, 1, th)), d, z], -1)

    def find(self, x, z):
        """正面投影 (x,z) -> (th, r)。x >= 0。"""
        x, z = np.atleast_1d(np.asarray(x, float)), np.atleast_1d(np.asarray(z, float))
        gT, gR, tree = self._g
        k = tree.query(np.stack([x, z], -1))[1]
        th, r = gT[k].copy(), gR[k].copy()
        for _ in range(12):
            p = self.base(th, r)
            e = np.stack([x - p[:, 0], z - p[:, 2]], -1)
            h = 1e-3
            pt, pr = self.base(th + h, r), self.base(th, r + h)
            J = np.stack([np.stack([(pt[:, 0] - p[:, 0]) / h, (pr[:, 0] - p[:, 0]) / h], -1),
                          np.stack([(pt[:, 2] - p[:, 2]) / h, (pr[:, 2] - p[:, 2]) / h], -1)], 1)
            det = J[:, 0, 0] * J[:, 1, 1] - J[:, 0, 1] * J[:, 1, 0]
            det = np.where(np.abs(det) < 1e-9, 1e-9, det)
            dt = (J[:, 1, 1] * e[:, 0] - J[:, 0, 1] * e[:, 1]) / det
            dr = (-J[:, 1, 0] * e[:, 0] + J[:, 0, 0] * e[:, 1]) / det
            th = np.clip(th + np.clip(dt, -6, 6), 0, 100)
            r = np.clip(r + np.clip(dr, -.6, .6), max(self.lo, 0), self.hi)
        return th, r

    def normal(self, th, r):
        h = 0.05
        th, r = np.asarray(th, float), np.clip(r, self.lo, self.hi)
        a = self.base(np.minimum(th + h, 180), r) - self.base(np.maximum(th - h, 0), r)
        b = self.base(th, np.minimum(r + h, self.hi)) - self.base(th, np.maximum(r - h, self.lo))
        n = np.cross(b, a)
        n[..., 0] = np.where((th <= 0) | (th >= 180), 0, n[..., 0])                 # 中线上不许偏，不然左右两半合不上
        n /= np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-9)
        return n


def bump(x, s):
    return np.exp(-(x / s) ** 2)


NOSE = np.array([       # 鼻梁：z, 比脸面高多少, 半宽
    [4.42, 0.00, .46], [4.62, 0.10, .47], [4.82, 0.46, .48], [5.02, 0.86, .47], [5.20, 1.12, .45], [5.34, 1.22, .42], [5.52, 1.20, .41],
    [5.86, 0.88, .42], [6.35, 0.54, .44], [7.00, 0.28, .50], [7.72, 0.10, .62], [8.40, 0.02, .80], [9.40, 0.00, 1.0]])


def features(f, p):
    """鼻、眼窝、脸颊、唇的起伏，返回沿法线的厘米数和沿 d 的厘米数。"""
    x, z = np.abs(p[:, 0]), p[:, 2]
    front = np.clip((p[:, 1] - 1.0) / 3.0, 0, 1)
    q = np.clip(z, NOSE[0, 0], NOSE[-1, 0])
    ridge = PchipInterpolator(NOSE[:, 0], NOSE[:, 1])(q)
    wide = PchipInterpolator(NOSE[:, 0], NOSE[:, 2])(q)
    dd = f.nose * ridge * np.exp(-np.abs(x / wide) ** 1.75)
    dd += f.nose * 0.10 * bump(x - 0.46, 0.24) * bump(z - 5.02, 0.26)          # 鼻翼
    m = f.mouth
    dd -= 0.05 * bump(z - (m.z + 0.78), 0.26) * bump(x, 0.60)                    # 人中
    dd += 0.15 * bump(z - (m.z + 0.20), 0.22) * bump(x, 0.80)                    # 上唇
    dd += 0.13 * bump(z - (m.z - 0.27), 0.22) * bump(x, 0.70)                    # 下唇
    dd -= 0.07 * bump(z - m.z, 0.09) * bump(x, 0.9)
    dd -= 0.13 * bump(z - (m.z - 0.98), 0.40) * bump(x, 1.1)                     # 唇下
    dd += 0.12 * bump(z - 0.74, 0.46) * bump(x, 0.9)                             # 下巴尖
    dd += 0.12 * bump(z - (m.z + 0.70), 0.60) * bump(x, 1.4)                     # 上唇整个往前一点
    dd -= 0.14 * bump(z - m.z, 0.55) * _step(.25, 1.0, x) * _step(2.6, 1.0, x)   # 嘴角往后收
    dd -= 0.40 * bump(z - 7.9, 1.9) * _step(4.8, 1.5, x)                         # 眼窝连鼻梁根一起退
    dd -= 0.06 * bump(z - 8.0, 1.55) * bump(x, 1.25)
    dn = -0.26 * f.socket * bump(x - 3.7, 2.0) * bump(z - 8.35, 1.15)           # 眼窝
    dn += (0.26 * f.cheek + 0.50 * m.puff) * bump(x - 4.3, 1.8) * bump(z - 4.45, 1.60)   # 脸颊
    dn += 0.08 * bump(z - 10.3, 0.9) * bump(x - 2.6, 2.4)                        # 眉弓
    return dn * front, dd * front


def lid_curves(e, n):
    """上下眼睑的 (x,z)，各 n+1 个点，都是从内眼角到外眼角。"""
    t = np.linspace(0, 1, n + 1)
    # 两头密一点
    t = 0.5 - 0.5 * np.cos(np.pi * (0.12 + 0.76 * t))
    t = (t - t[0]) / (t[-1] - t[0])
    x = e.inner[0] + (e.outer[0] - e.inner[0]) * t
    ku = [(0, e.inner[1]), *e.upper, (1, e.outer[1])]
    kl = [(0, e.inner[1]), *e.lower, (1, e.outer[1])]
    up = PchipInterpolator(*np.array(ku).T)(t)
    lo = PchipInterpolator(*np.array(kl).T)(t)
    mid = 4 * t * (1 - t)
    up = up + 0.56 * e.wide * mid
    lo = lo - 0.10 * e.wide * mid + e.squint * mid
    if e.tilt:
        up = up + e.tilt * (t - .55) * 2 * np.clip(mid * 1.6, 0, 1) - abs(e.tilt) * .25 * mid
    line = CubicSpline(*np.array(e.closed).T, bc_type="natural")(t)
    if e.smile:
        arc = e.inner[1] - 0.12 + (e.outer[1] - e.inner[1] - 0.15) * t + 0.95 * 4 * t * (1 - t) * (1 - 0.10 * t)
        line = line + (arc - line) * e.smile
    c, over = e.close, 0.05 * np.sqrt(mid)                                       # 闭上时上下眼皮搭过一点，不留缝
    up2 = up + (line - over - up) * c
    lo2 = lo + (line + over - lo) * c
    return x, up2, lo2, t


def mouth_curves(m, n):
    """半张嘴（x>=0）的上下唇线，从嘴角到中线各 n+1 点。"""
    t = np.linspace(0, 1, n + 1)            # 0 嘴角 1 中线
    half = m.half * (1 - 0.34 * m.round)
    x = half * np.cos(t * np.pi / 2) ** (1.0 - 0.15 * m.round)
    x[-1] = 0
    u = (x / half)
    base = m.z + m.curve * u ** 2 * 1.0
    arch = np.sqrt(np.clip(1 - u ** 2, 0, 1))
    up = base + 0.012 * arch ** .5 + m.open_up * arch
    lo = base - 0.012 * arch ** .5 - m.open_down * arch
    # 上唇中间微微下压的唇峰
    up = up - 0.02 * np.exp(-(x / 0.18) ** 2)
    return x, up, lo


# ---- 拓扑 -------------------------------------------------------------------------------------------
XCOL = [0, .42, .90, 1.42, 1.98, 2.54, 3.10, 3.66, 4.22, 4.76, 5.26, 5.70, 6.06, 6.34]     # 眼睛高度处的列
BACK = [90, 101, 113, 126, 140, 153, 167, 180]
RLOW = [-3.0, -2.1, -1.3, -.65, -.25]                                                        # 下颌底面的行（圈号）
ZROW = [.17, .44, .88, 1.36, 1.88, 2.40, 2.92, 3.44, 3.96, 4.42, 4.88, 5.36, 5.84, 6.32, 6.88, 7.44, 8.02, 8.66, 9.36]   # 脸上的行（正中的 z）
ZTOP = [10.05, 10.8, 11.6, 12.5, 13.5, 14.5, 15.5, 16.5, 17.4, 18.2, 18.95, 19.55, 20.02, 20.35]               # 头顶的行，被头发盖着，疏一点
EYE_COL_, EYE_ROW_ = (3, 12), (12, 18)       # 眼眶占的格子（列、行，含端点；行从 ZROW 数起）
MOUTH_COL_, MOUTH_ROW_ = 4, (3, 8)            # 嘴占的格子
RIM_ = 3                                    # 眼周环数
LIP_ = 3


def dense(a, k):
    """在相邻两项之间各插 k-1 个点。"""
    if k <= 1:
        return list(a)
    a = np.asarray(a, float)
    t = np.linspace(0, len(a) - 1, (len(a) - 1) * k + 1)
    return list(PchipInterpolator(np.arange(len(a)), a)(t))


def relax(xz, faces, move, slide, rounds=14):
    """正面投影里把布线抹匀。move 能动的点，slide 只许沿 z 动的点（中线）。"""
    a, b = [], []
    for q in faces:
        for i in range(len(q)):
            a.append(q[i]), b.append(q[(i + 1) % len(q)])
    a, b = np.array(a + b), np.array(b + a)
    deg = np.maximum(np.bincount(a, minlength=len(xz)), 1)[:, None]
    xz = xz.copy()
    for _ in range(rounds):
        s = np.zeros_like(xz)
        np.add.at(s, a, xz[b])
        q = xz + (s / deg - xz) * .6
        q[slide, 0] = 0
        xz[move] = q[move]
    return xz


def untangle(xz, faces, move, rounds=24, eps=.012):
    """把翻折的格子理顺：坏格子上的点挪到一圈邻点围成的多边形正中，旁边的点跟着抹匀，但不许再抹出翻折。"""
    F = np.array([q for q in faces if len(q) == 4])
    F = F[move[F].any(1)]
    xz = xz.copy()
    side = lambda q, a, d: d[:, 0] * (q[..., 1, None] - a[:, 1]) - d[:, 1] * (q[..., 0, None] - a[:, 0])    # 点在每条边内侧多远
    v = xz[F]
    e, g = np.roll(v, -1, 1) - v, np.roll(v, 1, 1) - v
    b = ((e[..., 0] * g[..., 1] - e[..., 1] * g[..., 0] < 0) & move[F]).any(1)
    if not b.any():
        return xz
    ids = np.unique(F[b])
    for _ in range(2):
        ids = np.unique(F[np.isin(F, ids).any(1)])
    star = {v: [] for v in ids if move[v]}
    for q in F[np.isin(F, ids).any(1)].tolist():
        for i, v in enumerate(q):
            if v in star:
                star[v] += [(q[(i + 1) % 4], q[(i + 2) % 4]), (q[(i + 2) % 4], q[(i + 3) % 4])]
    star = {v: np.array(e).T for v, e in star.items()}
    k = np.stack(np.meshgrid([-1, -.5, 0, .5, 1], [-1, -.5, 0, .5, 1]), -1).reshape(-1, 2)
    for r in range(rounds):
        for v, (i, j) in star.items():
            a, d = xz[i], xz[j] - xz[i]
            d = d / np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-6)
            c, h = xz[v], side(xz[v], a, d).min()
            if h < eps:
                s = .5 * np.abs(a - c).max()
                for _ in range(5):
                    q = c + k * s
                    c = q[np.argmax(side(q, a, d).min(1))]
                    s *= .4
                xz[v] = c
            else:
                for t in (.6, .3):
                    q = c + (a.mean(0) - c) * t
                    if side(q, a, d).min() >= max(eps, .4 * h):
                        xz[v] = q
                        break
    return xz


def spread(faces, pin, d, zero_x, hold=.03):
    """钉住的点位移已知，其余的点取邻居的平均：皮肤顺着眼睑、嘴唇带过去。hold 越大影响的范围越小。"""
    from scipy.sparse import csr_matrix, diags
    from scipy.sparse.linalg import splu
    n = len(d)
    a = np.array([(q[i], q[(i + 1) % len(q)]) for q in faces for i in range(len(q))])
    a = np.unique(np.sort(a, axis=1), axis=0)
    w = np.ones(len(a))
    A = csr_matrix((np.concatenate([w, w]), (np.concatenate([a[:, 0], a[:, 1]]), np.concatenate([a[:, 1], a[:, 0]]))), shape=(n, n))
    L = (diags(np.asarray(A.sum(1)).ravel() * (1 + hold) + 1e-9) - A).tocsr()
    out = d.copy()
    for k, fix in ((0, pin | zero_x), (1, pin)):
        m = np.where(~fix)[0]
        q = np.where(fix)[0]
        out[m, k] = splu(L[m][:, m].tocsc()).solve(-(L[m][:, q] @ d[q, k]))
    return out


def build(face=None, dens=2):
    """返回 dict：p(厘米，右半 x>=0)、parts、各环。拓扑只跟常量有关，改 Face 参数时顶点一一对应。"""
    f = face or Face()
    # 布线按睁眼闭嘴的样子铺一次，表情再把眼睑、嘴唇的位移摊到周围
    f0 = replace(f, eye=replace(f.eye, close=0.0, smile=0.0, wide=0.0, tilt=0.0, squint=0.0), mouth=Mouth(z=f.mouth.z))
    S = Surface(f.rings)
    XC, ZR = dense(XCOL, dens), dense(ZROW, dens)
    low = len(RLOW)
    EYE_COL, EYE_ROW = tuple(k * dens for k in EYE_COL_), tuple(k * dens + low for k in EYE_ROW_)
    MOUTH_COL, MOUTH_ROW = MOUTH_COL_ * dens, tuple(k * dens + low for k in MOUTH_ROW_)
    RIM, LIP = RIM_ + dens, LIP_ + dens - 1
    thF, _ = S.find(np.array(XC[1:]), np.full(len(XC) - 1, 8.0))
    th = np.concatenate([[0], thF, BACK])
    # 正中的 z -> 圈号
    rr = np.linspace(0, S.hi, 2000)
    rows = np.concatenate([RLOW, np.interp(ZR + ZTOP, S.s(rr)[:, 0], rr)])
    nc, nr = len(th), len(rows)

    P2, faces = [], []                # P2: (th, r)
    idx = -np.ones((nc, nr), int)
    a, b = EYE_COL
    c, d = EYE_ROW
    for i in range(nc):
        for j in range(nr):
            if (a < i < b and c < j < d) or (i < MOUTH_COL and MOUTH_ROW[0] < j < MOUTH_ROW[1]):
                continue
            idx[i, j] = len(P2)
            P2.append((th[i], rows[j]))
    for i in range(nc - 1):
        for j in range(nr - 1):
            if (a <= i < b and c <= j < d) or (i < MOUTH_COL and MOUTH_ROW[0] <= j < MOUTH_ROW[1]):
                continue
            faces.append([idx[i, j], idx[i + 1, j], idx[i + 1, j + 1], idx[i, j + 1]])
    P2 = np.array(P2)
    xz = S.base(P2[:, 0], P2[:, 1])[:, [0, 2]]
    ngrid = len(P2)

    # 眼：外圈 = 格子边界，内圈 = 眼睑线
    mid = (c + d) // 2
    loop = [(a, j) for j in range(mid, d)] + [(i, d) for i in range(a, b)] + [(b, j) for j in range(d, mid, -1)] \
        + [(b, j) for j in range(mid, c, -1)] + [(i, c) for i in range(b, a, -1)] + [(a, j) for j in range(c, mid)]
    n_up = (d - mid) + (b - a) + (d - mid)
    n_lo = len(loop) - n_up

    def lids(e):
        x, up, _, _ = lid_curves(e, n_up)
        x2, _, lo, _ = lid_curves(e, n_lo)
        return np.concatenate([np.stack([x, up], -1)[:-1], np.stack([x2, lo], -1)[::-1][:-1]])

    def rings_in(ids, inner, n, wrap):
        """从格子边界往里铺 n 圈到 inner。"""
        nonlocal xz
        out, outer = [list(ids)], xz[ids]
        for k in range(1, n + 1):
            q = outer + (inner - outer) * (k / n) ** .8
            out.append(list(range(len(xz), len(xz) + len(q))))
            xz = np.concatenate([xz, q])
        m = len(ids)
        for A, B in zip(out[:-1], out[1:]):
            for q in range(m if wrap else m - 1):
                faces.append([B[q], B[(q + 1) % m], A[(q + 1) % m], A[q]])
        return out[-1]
    eye_loop = rings_in([idx[i, j] for i, j in loop], lids(f0.eye), RIM, True)

    # 嘴（半边）：外圈从上中线走到嘴角再到下中线
    j0, j1 = MOUTH_ROW
    mj = (j0 + j1 + 1) // 2
    up_path = [(i, j1) for i in range(0, MOUTH_COL)] + [(MOUTH_COL, j) for j in range(j1, mj - 1, -1)]
    lo_path = [(MOUTH_COL, j) for j in range(mj - 1, j0, -1)] + [(i, j0) for i in range(MOUTH_COL, -1, -1)]
    n_u = len(up_path) - 1
    n_l = len(lo_path)

    def lips(m):
        x, up, _ = mouth_curves(m, n_u)
        x2, _, lo = mouth_curves(m, n_l)
        return np.concatenate([np.stack([x, up], -1)[::-1], np.stack([x2, lo], -1)[1:]])
    mouth_loop = rings_in([idx[i, j] for i, j in up_path + lo_path], lips(f0.mouth), LIP, False)

    # 抹匀：只动脸正面，眼睑线、唇线、鼻梁以外的边界都钉住
    grid = np.zeros(len(xz), bool)
    grid[ngrid:] = True
    facing = S.normal(P2[:, 0], P2[:, 1])[:, 1]
    for i in range(nc):
        for j in range(nr):
            k = idx[i, j]
            if k >= 0 and i < len(XC) - 1 and low + 2 * dens <= j < low + len(ZR) - 1 and facing[k] > .45:
                grid[k] = True
    fixed = np.where(~grid[:ngrid])[0]
    grid[eye_loop] = grid[mouth_loop] = False
    slide = np.where(grid & (np.abs(xz[:, 0]) < 1e-9))[0]
    xz = relax(xz, faces, grid, slide)
    d = np.zeros_like(xz)
    d[eye_loop], d[mouth_loop] = lids(f.eye) - lids(f0.eye), lips(f.mouth) - lips(f0.mouth)
    if np.abs(d).max() > 1e-9:
        zero = np.zeros(len(xz), bool)
        zero[slide] = True
        free = grid.copy()
        free[slide] = False
        xz = untangle(xz + spread(faces, ~grid, d, zero), faces, free)
    t2, r2 = S.find(xz[:, 0], xz[:, 1])
    t2[slide] = 0
    t2[[mouth_loop[0], mouth_loop[-1]]] = 0
    t2[fixed], r2[fixed] = P2[fixed, 0], P2[fixed, 1]
    P2 = np.stack([t2, r2], -1)

    p = S.base(P2[:, 0], P2[:, 1])
    nrm = S.normal(P2[:, 0], P2[:, 1])
    dn, dd = features(f, p)
    p = p + nrm * dn[:, None]
    p[:, 1] += dd
    p = pose(f, p)

    # 眼睑、嘴唇往里翻的厚度
    def lip_in(ids, depth, n):
        nonlocal p
        prev = list(ids)
        for k in range(1, n + 1):
            q = p[ids].copy()
            q[:, 1] -= depth * k / n
            cur = list(range(len(p), len(p) + len(ids)))
            p = np.concatenate([p, q])
            yield prev, cur
            prev = cur

    parts = {}
    rim, m = [], len(eye_loop)
    for A, B in lip_in(eye_loop, 0.45, 1):
        for q in range(m):
            rim.append([B[q], B[(q + 1) % m], A[(q + 1) % m], A[q]])
    cav = []
    L = len(mouth_loop)
    last = None
    for A, B in lip_in(mouth_loop, 1.6, 2):
        for q in range(L - 1):
            cav.append([B[q], B[q + 1], A[q + 1], A[q]])
        last = B
    # 口腔往里往下鼓开，舌根处封口
    back = len(p)
    c0 = p[last].mean(0)
    p[last, 2] = p[last, 2] + np.where(np.arange(L) > n_u, -0.10, 0.10)
    p = np.concatenate([p, [[0, p[last, 1].min() - 0.5, c0[2]]]])
    for q in range(L - 1):
        cav.append([back, last[q + 1], last[q]])

    # 上下极点；头顶多补一圈，免得成尖锥
    top = len(p)
    rim_top = p[[idx[i, nr - 1] for i in range(nc)]]
    q = np.array(POLE_TOP) + (rim_top - POLE_TOP) * [.52, .52, .27]
    p = np.concatenate([p, q, [POLE_TOP], [POLE_LOW]])
    for i in range(nc - 1):
        faces.append([idx[i, nr - 1], idx[i + 1, nr - 1], top + i + 1, top + i])
        faces.append([top + i, top + i + 1, top + nc])
        faces.append([idx[i + 1, 0], idx[i, 0], top + nc + 1])
    parts["skin"] = faces + rim
    parts["mouth"] = cav
    return dict(p=p, parts=parts, eye_loop=eye_loop, mouth_loop=mouth_loop, surface=S, face=f, n_up=n_up, n_lo=n_lo, th=P2, cols=th,
                center=[k for k in range(len(p)) if abs(p[k, 0]) < 1e-6])


def pose(f, p):
    """下巴尖；嘟嘴往前送；张嘴时下巴跟着往下走。皮肤和贴在脸上的线条都要过一遍。"""
    p = p.copy()
    p[:, 2] -= f.chin * .23 * np.exp(-np.abs(p[:, 0] / .95) ** 1.7) * _step(2.0, .2, p[:, 2]) * _step(3.2, 5.8, p[:, 1])
    p[:, 1] += f.mouth.push * bump(p[:, 0], 0.9) * bump(p[:, 2] - f.mouth.z, 0.8)
    k = np.clip((f.mouth.z + .03 - p[:, 2]) / 1.6, 0, 1)
    k = k * k * (3 - 2 * k) * np.clip((p[:, 1] + .5) / 5.0, 0, 1)
    p[:, 2] -= f.jaw_drop * k
    return p


def _step(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


# 脸的明暗法线（度），按圈号给。不照真实起伏走：正面摊平，到脸边才转过去；朝下的角度顺着下颌线一圈圈变，光从哪边来影子边界都是弧线。
SHADE = np.array([
    # r   正中朝上/下  侧面朝上/下  横向圆度(越大影子越早进来)
    [-1.0, -88, -90, .62],                # 下颌底面一律朝下：仰头遇上低光也整片是暗的
    [-0.35, -82, -88, .62],
    [0.0, -56, -62, .62],
    [0.6, -27, -36, .62],
    [1.4, -10, -22, .60],
    [2.4, -5, -15, .60],
    [3.6, -4, -11, .62],
    [5.0, -4, -8, .60],
    [6.5, -3, -6, .54],
    [8.0, -1, -3.5, .52],
    [9.5, 2, 0, .56],
    [11.0, 8, 4.5, .66],
    [12.0, 14, 9, .74],
    [13.0, 21, 14.5, .84],
    [14.0, 31, 22.5, .96],
    [15.0, 45, 35, 1.10],
    [16.0, 62, 53, 1.25],
    [17.0, 78, 72, 1.40],
])


def contour(S):
    """正面轮廓：高度 z -> 脸有多宽（光滑）。"""
    t, r = np.meshgrid(np.linspace(0, 90, 181), np.concatenate([np.linspace(0, 5, 60), np.linspace(5, 15, 160)]), indexing="ij")
    P = S.base(t.ravel(), r.ravel())
    z = np.linspace(.2, 14, 140)
    w = np.array([P[np.abs(P[:, 2] - a) < .08, 0].max() for a in z])
    from scipy.ndimage import gaussian_filter1d
    w = gaussian_filter1d(w, 2.0, mode="nearest")
    return lambda q: (np.interp(q, np.concatenate([[0, .1], z]), np.concatenate([[.02, .45], w])) ** 4 + 1) ** .25     # 下巴尖不窄于 1 厘米，明暗才不会在正中跳一下


def shading(h):
    """每个顶点的明暗法线，(n,3)，坐标同 p。按 SHADE，头顶尖和脑后用光滑曲面的法线。"""
    S, P2, f = h["surface"], h["th"], h["face"]
    th, r = P2[:, 0], P2[:, 1]
    n0 = S.normal(th, r)
    b = S.base(th, r)
    w = _step(9, 11, r)
    q = np.clip(np.abs(b[:, 0]) / (contour(S)(b[:, 2]) * (1 - w) + S.s(np.clip(r, S.lo, S.hi))[:, 3] * w), 0, .9995)
    q = np.where(th > 88, .9995, q)
    c, e, k = [PchipInterpolator(SHADE[:, 0], SHADE[:, j])(np.clip(r, -1, 17)) for j in (1, 2, 3)]
    al = np.degrees(np.arctan(k * q ** 1.35 / np.sqrt(1 - q * q)))
    w = _step(66, 96, th)                                                       # 往后接到绕头的角度
    al = al * (1 - w) + np.maximum(th, 82) * w
    be = c + (np.minimum(e, c) - c) * _step(.60, 1.0, q) ** 1.2
    al, be = np.radians(al), np.radians(be)
    n = np.stack([np.sin(al) * np.cos(be), np.cos(al) * np.cos(be), np.sin(be)], -1)
    # 鼻尖：只留一小块，正面基本看不见，侧光时在背光侧落一个小三角
    x, zz = b[:, 0], b[:, 2]
    up = PchipInterpolator([4.70, 5.02, 5.4, 5.9, 6.58, 7.52], [0, .5, 1, .62, .22, 0])
    zc = np.clip(zz, 4.70, 7.52)
    g = np.exp(-(x / .40) ** 2)
    n[:, 0] += f.nose * 1.15 * up(zc) * g * 2 * x / .40 ** 2 * .40
    n[:, 2] -= f.nose * .16 * up.derivative()(zc) * g * ((zz > 4.70) & (zz < 7.52))
    n /= np.linalg.norm(n, axis=1, keepdims=True)
    w = _step(17.5, 15.5, r) * _step(150, 110, th)
    n = n * w[:, None] + n0 * (1 - w)[:, None]
    n /= np.linalg.norm(n, axis=1, keepdims=True)
    out = np.zeros_like(h["p"])
    out[:len(n)] = n
    m, k = len(h["eye_loop"]), len(h["mouth_loop"])          # 眼睑和嘴唇往里翻的那几圈跟着边上的点
    i = len(n)
    out[i:i + m] = n[h["eye_loop"]]
    i += m
    for _ in range(2):
        out[i:i + k] = n[h["mouth_loop"]]
        i += k
    out[i] = (0, 1, 0)
    q = h["p"][i + 1:] - np.array([0, -1.0, 12.0])
    q[-1] = (0, 0, -1)
    out[i + 1:] = q / np.linalg.norm(q, axis=1, keepdims=True)
    return out


def mirror(p, faces, flip=True):
    """左右镜像并在中线合并。返回 (verts, faces, 左侧索引映射)。"""
    on = np.abs(p[:, 0]) < 1e-5
    m = np.where(on, np.arange(len(p)), -1)
    extra = np.where(~on)[0]
    m[extra] = np.arange(len(extra)) + len(p)
    q = p[extra].copy()
    q[:, 0] *= -1
    f2 = [[int(m[i]) for i in fc][::-1] for fc in faces]
    return np.concatenate([p, q]), faces + f2, m


def world(p, chin_z, chin_y=0.0):
    """厘米 (x, d, z) -> 米 (x, y, z)，面朝 -Y。"""
    p = np.asarray(p, float)
    return np.stack([p[..., 0], -(p[..., 1]) + chin_y, p[..., 2]], -1) * 0.01 + np.array([0, 0, chin_z])


# ---- 眼睛、睫毛、眉毛 --------------------------------------------------------------------------------
def eye_plane(S, f, cx=3.78, cz=7.92, back=0.50, R=5.2):
    """眼白和虹膜所在的浅球面：(x,z) -> d。跟着脸的弧度斜过去，但比脸平。"""
    t, r = S.find(np.array([cx, cx - 1.2, cx + 1.2]), np.array([cz] * 3))
    q = S.base(t, r)
    slope = (q[2, 1] - q[1, 1]) / 2.4 * 0.80
    d0 = q[0, 1] - back - 0.34 * f.socket

    def d(x, z):
        return d0 + slope * (x - cx) - ((x - cx) ** 2 + (z - cz) ** 2) / (2 * R)
    return d


def on_face(S, f, x, z, lift):
    """正面投影点落到带起伏的脸面上，再抬高 lift 厘米。"""
    t, r = S.find(x, z)
    p = S.base(t, r)
    n = S.normal(t, r)
    dn, dd = features(f, p)
    p = p + n * (dn + lift)[:, None]
    p[:, 1] += dd
    return p


def ribbon(S, f, line, width, lift=0.05, up=1.0, both=False, bulge=.035):
    """沿 line（(n,2) 的 x,z）铺一条宽度渐变的带子，往法线 up 侧长。返回 (p, faces)。"""
    line = np.asarray(line, float)
    n = len(line)
    tan = np.gradient(line, axis=0)
    tan /= np.maximum(np.linalg.norm(tan, axis=1, keepdims=True), 1e-9)
    nor = np.stack([-tan[:, 1], tan[:, 0]], -1) * up
    w = np.asarray(width)[:, None]
    lo = line - nor * (w * 0.5 if both else 0.02)
    hi = line + nor * (w * 0.5 if both else w)
    md = (lo + hi) / 2
    lift = np.broadcast_to(lift, (n,))
    P = np.concatenate([on_face(S, f, lo[:, 0], lo[:, 1], lift), on_face(S, f, md[:, 0], md[:, 1], lift + bulge),
                        on_face(S, f, hi[:, 0], hi[:, 1], lift)])
    F = []
    for k in range(n - 1):
        for a in (0, 1):
            q = [a * n + k, a * n + k + 1, (a + 1) * n + k + 1, (a + 1) * n + k]
            F.append(q if up > 0 else q[::-1])
    return P, F
