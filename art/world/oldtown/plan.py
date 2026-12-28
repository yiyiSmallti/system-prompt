"""老街夜市的平面规划：街道、水道、山坡、地块。所有坐标为 (x 东, y 北)，单位米，相对街区中心。"""
import math
import numpy as np

H0, H1, H2 = 0.12, 2.62, 5.12      # 街面、半山、山顶平台
WATER, BED = -0.92, -1.45          # 水面、河床
R = 73.0
# 剧情要用、必须一直空着的地方：中心 (x, y, 底面高度)、yaw、半宽、半深（圆形只给半径；wall 是一侧墙面的距离，墙不算）、要空出的高度
KEEP = dict(chip_cloth=dict(c=(5.6, -10.0, .865), yaw=49.4, half=(.30, .225), h=.6), roof_cats=dict(c=(15.0, 23.05, 6.14), yaw=215.5, r=.8, h=1.5, wall=.72), shrine_mask=dict(c=(-25.765, -18.636, 5.30), yaw=51.8, half=(.25, .24), h=.8))


# ---------------------------------------------------------------- 二维小工具
def spline(pts, step=1.0):
    """Catmull-Rom 过点曲线，按弧长均匀取样。"""
    p = np.asarray(pts, float)
    p = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]])
    out = []
    for i in range(1, len(p) - 2):
        a, b, c, d = p[i - 1:i + 3]
        for t in np.linspace(0, 1, 24, endpoint=False):
            out.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3))
    out.append(p[-2])
    return resample(np.array(out), step)


def resample(p, step):
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])
    n = max(2, int(round(s[-1] / step)) + 1)
    q = np.linspace(0, s[-1], n)
    return np.stack([np.interp(q, s, p[:, 0]), np.interp(q, s, p[:, 1])], 1)


class Path:
    def __init__(self, pts, width, step=1.0, smooth=True):
        self.p = spline(pts, step) if smooth else resample(np.asarray(pts, float), step)
        self.w = width
        d = np.diff(self.p, axis=0)
        self.seg = np.linalg.norm(d, axis=1)
        self.s = np.concatenate([[0], np.cumsum(self.seg)])
        self.len = self.s[-1]
        t = np.vstack([d[:1], d[:-1] / self.seg[:-1, None] + d[1:] / self.seg[1:, None], d[-1:]])
        self.t = t / np.linalg.norm(t, axis=1)[:, None]
        self.n = np.stack([-self.t[:, 1], self.t[:, 0]], 1)      # 左手法线

    def at(self, s):
        x = np.interp(s, self.s, self.p[:, 0]); y = np.interp(s, self.s, self.p[:, 1])
        tx = np.interp(s, self.s, self.t[:, 0]); ty = np.interp(s, self.s, self.t[:, 1])
        l = math.hypot(tx, ty)
        return np.array([x, y]), np.array([tx / l, ty / l])

    def offset(self, d):
        """左正右负。"""
        d = np.broadcast_to(d, len(self.p))
        return self.p + self.n * np.asarray(d)[:, None]

    def poly(self, left=None, right=None):
        l = self.w / 2 if left is None else left
        r = self.w / 2 if right is None else right
        return np.vstack([self.offset(l), self.offset(-r)[::-1]])

    def project(self, q):
        """返回 (沿程 s, 横向 d 左正)，q 可为 (n,2)。"""
        q = np.atleast_2d(q)
        a = self.p[:-1]; d = np.diff(self.p, axis=0); L2 = (d ** 2).sum(1)
        t = np.clip(((q[:, None] - a[None]) * d[None]).sum(2) / L2[None], 0, 1)
        c = a[None] + d[None] * t[..., None]
        dist = np.linalg.norm(q[:, None] - c, axis=2)
        k = dist.argmin(1); i = np.arange(len(q))
        v = q - c[i, k]
        side = np.sign(d[k, 0] * v[:, 1] - d[k, 1] * v[:, 0])
        return self.s[k] + t[i, k] * self.seg[k], dist[i, k] * side

    def near(self, q):
        s, _ = self.project(np.atleast_2d(q))
        return float(s[0])


def inside(poly, q):
    """点在多边形内（偶奇），q (n,2)。"""
    poly = np.asarray(poly, float); q = np.atleast_2d(q)
    x, y = q[:, 0], q[:, 1]
    x0, y0 = poly[:, 0], poly[:, 1]; x1, y1 = np.roll(x0, -1), np.roll(y0, -1)
    c = np.zeros(len(q), bool)
    for a, b, d, e in zip(x0, y0, x1, y1):
        if b == e: continue
        c ^= ((b > y) != (e > y)) & (x < (d - a) * (y - b) / (e - b) + a)
    return c


def rect(cx, cy, w, d, yaw):
    """正面朝 yaw（0 北 90 东）的矩形；(cx,cy) 是正面中点，向后延伸 d。返回左前、右前、右后、左后（从正面看）。"""
    a = math.radians(yaw); n = np.array([math.sin(a), math.cos(a)]); u = np.array([-n[1], n[0]])
    c = np.array([cx, cy], float)
    return np.array([c - u * w / 2, c + u * w / 2, c + u * w / 2 - n * d, c - u * w / 2 - n * d])


def convex_overlap(a, b, eps=0.0):
    """两个凸多边形的最小分离深度，<=eps 视为不相交。"""
    best = 1e9
    for p in (a, b):
        e = np.roll(p, -1, 0) - p
        n = np.stack([-e[:, 1], e[:, 0]], 1); n /= np.linalg.norm(n, axis=1)[:, None]
        for k in n:
            pa, pb = a @ k, b @ k
            best = min(best, min(pa.max(), pb.max()) - max(pa.min(), pb.min()))
    return best


# ---------------------------------------------------------------- 街道
MAIN = Path([(73, 0), (66, 0), (57, -1.5), (47, -6), (37, -9), (27, -7.5), (18.5, -2), (8, 4), (3, 14), (1.5, 21), (-3.0, 30), (-5.5, 40), (-3.5, 51), (0, 61), (0, 73)], 5.6)
CANAL = Path([(-50, 51), (-41, 41.5), (-31, 31), (-22, 20.5), (-14, 7.6), (-5.2, -3.6), (3.0, -14.0), (12, -22.0), (21, -30), (28, -40), (31, -50), (32, -62)], 3.0)
B0 = np.array([-5.2, -3.6])                                  # 拱桥中心
_, _bt = CANAL.at(CANAL.near(B0))
BB = _bt                                                     # 沿水流（东南）
AA = np.array([_bt[1], -_bt[0]])                             # 过桥上山方向（西南）


def bs(s, t):
    """拱桥坐标系：s 上山为正，t 顺水（东南）为正。"""
    return B0 + AA * s + BB * t


PLAZA_C = np.array([6.0, 6.0])
PLAZA = np.array([(21.5, -3.8), (22.2, 3), (20.8, 9.8), (17.2, 15.6), (11.5, 19.4), (4.6, 21.4), (-1.9, 20.2), (-7.4, 17.4), (-12.2, 14.2)] +
                 [tuple(q) for q in CANAL.offset(2.0)[(CANAL.s > CANAL.near((-14.5, 8.6))) & (CANAL.s < CANAL.near((9.5, -20)))]] +
                 [(13.2, -15.2), (18.0, -9.0)])

LANES = {
    'west':   Path([(-73, 0), (-60, 0), (-46, 1.2), (-33, 5.0), (-24, 9.0), (-19.6, 11.4)], 4.0),
    'south':  Path([(0, -73), (0, -62), (0.2, -48), (1.8, -37), (6.4, -26.4)], 3.6),
    'cross':  Path([(16.4, -19.6), (21.4, -15.6), (26.0, -10.6)], 2.6),            # 板桥到主街
    'inner':  Path([(46.2, -3.4), (45.2, 6), (42.5, 17), (43, 28), (37, 38), (25, 43.5), (11, 45), (-2.4, 45.6)], 2.8),
    'lamp':   Path([(17.4, 13.6), (25, 19.0), (33, 21.6), (42.4, 21.6)], 2.6),      # 广场东北小巷（猫道在这里）
    'bath':   Path([(57.4, -4.2), (58.6, -14), (58.4, -28), (55, -41), (46, -47), (34.6, -47.4)], 2.8),
    'nw':     Path([(-8.0, 36.5), (-18, 39.6), (-29, 45.0), (-40, 54.0), (-50, 57.6), (-58, 52), (-58.5, 38), (-53, 22), (-49.5, 3.0)], 2.8),
    'bankN':  Path([(-11.2, 14.6), (-19.2, 24.6), (-28.4, 35.0), (-35.5, 42.2), (-38.6, 50.5)], 2.5),
    'bankE':  Path([(13.8, -17.6), (23.2, -26.2), (31.2, -38.4), (34.6, -47.4), (35.4, -59.5)], 2.6),
    # 山上（高度见 HGT）
    'hillW':  Path([(-24.8, -14.6), (-30.6, -18.6), (-35.4, -24.4), (-42.5, -26.9), (-51, -27.6), (-66, -27.6)], 3.0),
    'hillS':  Path([(-20.0, -19.0), (-19.4, -26.0), (-17.4, -34.0), (-15.2, -48.0), (-15.2, -69.5)], 3.0),
    'half':   Path([tuple(bs(13.0, -2.2)), tuple(bs(17.4, -5.6)), tuple(bs(17.4, -13.0)), (-32.4, -3.4), (-40.0, -4.6), (-46.4, -7.6), (-50.0, -10.2), (-54.0, -7.0), (-71.0, -6.8)], 2.6),
    'stairE': Path([(-17.2, -36.4), (-10.0, -37.2), (-4.4, -37.2)], 2.6),
}

# ---------------------------------------------------------------- 山坡
W_ST = 2.1                                                   # 石阶半宽
S1A, S1B, S2A, S2B = 5.6, 11.2, 14.8, 20.4                   # 两段石阶
BASTION = np.array([bs(5.3, W_ST + .25), bs(5.3, 17.0), (1.0, -26.0), (-3.4, -34.0)])
HILL = np.array([(-72.6, -3.0), (-60, -3.0), (-46, -1.8), (-34.2, 1.4), (-26.4, 4.6), tuple(bs(5.3, -15.5)), tuple(bs(5.3, -W_ST - .25)),
                 tuple(bs(5.3, W_ST + .25)), tuple(bs(5.3, 17.0)), (0.2, -28.0), (-1.8, -36.0), (-2.6, -48.0), (-2.8, -60.0), (-3.4, -72.6), (-72.6, -72.6)])
TOP = np.array([(-72.6, -17.0), (-50, -16.4), (-36, -14.0), tuple(bs(S2B - .2, -9.0)), tuple(bs(S2B - .2, -W_ST - .25)), tuple(bs(S2B - .2, W_ST + .25)), tuple(bs(S2A, W_ST + .25)),
                tuple(bs(S1A - .3, W_ST + .25)), tuple(bs(5.3, 17.0)), (0.2, -28.0), (-1.8, -36.0), (-2.6, -48.0), (-2.8, -60.0), (-3.4, -72.6), (-72.6, -72.6)])

# 其余石阶：(下端中点, 上端中点, 宽, 低处高度, 高处高度)
STAIRS = {
    'grand1': (bs(S1A, 0), bs(S1B, 0), 2 * W_ST, H0, H1),
    'grand2': (bs(S2A, 0), bs(S2B, 0), 2 * W_ST, H1, H2),
    'west1':  (np.array([-50.0, -3.2]), np.array([-50.0, -8.8]), 3.0, H0, H1),
    'west2':  (np.array([-50.0, -11.6]), np.array([-50.0, -17.2]), 3.0, H1, H2),
    'east':   (np.array([-4.3, -50.4]), np.array([-4.3, -38.6]), 2.6, H0, H2),
}
SLAB = (np.array([8.6, -25.2]), np.array([15.4, -18.4]))      # 石板桥两端


# ---------------------------------------------------------------- 地块
def line_of(path, side, s0, s1, gap=.45):
    """街边前沿线；side='L'/'R' 相对 path 方向。返回 (线, 正面朝向的符号)。"""
    k = (path.s >= s0 - 1e-6) & (path.s <= s1 + 1e-6)
    d = (path.w / 2 + gap) * (1 if side == 'L' else -1)
    return path.offset(d)[k]


class Lots:
    def __init__(self):
        self.L = []; self.msg = []

    def put(self, id, cx, cy, w, d, yaw, h=H0, **kw):
        self.L.append(dict(id=id, c=(float(cx), float(cy)), w=w, d=d, yaw=yaw % 360, h=h, poly=rect(cx, cy, w, d, yaw), **kw))

    def row(self, line, items, toward, h=H0, start=0.0, gap=.12, d=9.0, **kw):
        """沿前沿线依次放房子：两前角落在线上。items: (id, w[, d[, 前置间隙]])；toward: 街中任一点的函数或坐标，用来定朝向。"""
        P_ = Path(line, 1, step=.25, smooth=False); s = start
        for it in items:
            id, w = it[0], it[1]; dd = it[2] if len(it) > 2 and it[2] else d; s += it[3] if len(it) > 3 else 0
            for _ in range(80):
                a, _t = P_.at(s)
                e = s + w
                for _k in range(4):
                    b, _t = P_.at(min(e, P_.len)); r = np.linalg.norm(b - a)
                    if r < 1e-6: break
                    e += w - r
                    if e > P_.len: break
                b, _t = P_.at(min(e, P_.len)); u = (b - a) / max(np.linalg.norm(b - a), 1e-9)
                if e > P_.len: b = a + u * w
                n = np.array([-u[1], u[0]]); m = (a + b) / 2
                q = np.asarray(toward, float)
                if ((q - m) @ n) < 0: n = -n
                yaw = math.degrees(math.atan2(n[0], n[1])); poly = rect(m[0], m[1], w, dd, yaw)
                if any(convex_overlap(poly, l['poly']) > .02 for l in self.L[-14:]): s += .12; continue
                break
            self.put(id, m[0], m[1], w, dd, yaw, h, **kw)
            if e > P_.len + .3: self.msg.append(f'{id}: 超出前沿线 {e - P_.len:.1f}m')
            s = e + gap


def _prow(self, path, side, start, items, end=None, gap=.45, h=H0, d=9.0, space=.1, **kw):
    """沿路放一排房子。items: (id, w, d[, yaw])。不给 yaw 就正对街道；给了就按它朝向，并往后退到不压街。"""
    sg = 1 if side == 'L' else -1; s0 = path.near(start); first = True; s = s0
    for it in items:
        id, w, dd = it[:3]; yaw = it[3] if len(it) > 3 else None
        s += w / 2 if first else w / 2 * .8
        for _ in range(140):
            c, t = path.at(s); o = np.array([-t[1], t[0]]) * sg
            n = -o if yaw is None else np.array([math.sin(math.radians(yaw)), math.cos(math.radians(yaw))])
            Y = math.degrees(math.atan2(n[0], n[1])); dist = path.w / 2 + gap; m = c + o * dist
            for _k in range(6):
                q = rect(m[0], m[1], w, dd, Y); sm = np.vstack([q[0] + (q[1] - q[0]) * f for f in np.linspace(0, 1, 9)] + [q[0] + (q[3] - q[0]) * .3, q[1] + (q[2] - q[1]) * .3])
                _, dv = path.project(sm); need = (path.w / 2 + gap) - (dv * sg).min()
                if need < .004: break
                m = m - n * need
            sf, _ = path.project(rect(m[0], m[1], w, dd, Y)[:2])
            if first and sf.min() < s0 - .15: s += .1; continue
            if any(convex_overlap(q, l['poly']) > .02 for l in self.L): s += .1; continue
            break
        self.put(id, m[0], m[1], w, dd, Y, h, **kw); first = False
        s = sf.max() + space
    if end is not None:
        e = path.near(end)
        if sf.max() > e + .3: self.msg.append(f'{id}: 超出路段 {sf.max() - e:.1f}m')
        self.msg.append(f'   [{items[0][0]}..{id}] 余 {e - sf.max():.1f}m')


Lots.prow = _prow


def build_lots():
    A = Lots(); M = MAIN; L = LANES
    # —— 主街南侧（弯道内侧朝向给定，前后错落）
    A.prow(M, 'L', (71.8, 0), [('c1', 6.0, 9, 0), ('c2', 4.9, 8.5, 356)], end=(59.4, -1))
    A.prow(M, 'L', (53.7, -3.0), [('m3', 4.9, 7.2, 352)], end=(48.8, -5))
    A.put('bath', 42.2, -17.0, 14.5, 12.0, 4)
    A.prow(M, 'L', (34.2, -9), [('m4', 5.0, 7.5, 356)], end=(28, -8))
    # —— 主街北侧
    A.prow(M, 'R', (71.8, 0), [('r1', 6.6, 10, 180), ('r2', 5.0, 9), ('r3', 4.7, 9), ('r4', 4.3, 7.5, 192)], end=(48.2, -5))
    A.prow(M, 'R', (43.4, -7), [('r5', 6.4, 8, 184), ('r6', 5.2, 7.5, 180), ('r7', 6.0, 7, 173)], end=(23.0, -4.6))
    # —— 广场
    A.row([(22.7, 4.3), (20.7, 11.6)], [('p1', 6.8, 7)], (6, 6))
    A.row([(16.3, 16.8), (11.7, 20.1), (5.2, 22.3)], [('p3', 5.6, 7), ('p4', 5.8, 7.5)], (6, 6))
    A.put('ramen', -6.75, 18.75, 8.6, 7.2, 149.7)
    # —— 北段东侧、西侧
    A.prow(M, 'R', (1.4, 23.8), [('n1', 5.0, 6.6, 255), ('n2', 5.3, 6.6, 261), ('n3', 4.7, 6.6, 265)], end=(-5.5, 44))
    A.prow(M, 'R', (-4.2, 48.7), [('n4', 5.6, 8.2, 274), ('n5', 5.0, 8.5, 280), ('n6', 5.0, 8, 286), ('n7', 5.8, 9, 270)], end=(0, 71.8))
    A.prow(M, 'L', (-3, 28.6), [('w2', 5.6, 6.5, 74)], end=(-6, 35))
    A.prow(M, 'L', (-6, 39.2), [('w3', 6.0, 6.4, 104), ('w4', 5.6, 7.5, 102), ('w5', 6.4, 8.5, 101), ('w6', 5.4, 7.5, 95), ('w7', 7.0, 8.5, 90)], end=(0, 71.8))
    # —— 沿外路（正面朝外的长排）
    A.row([(72.2, 14.0), (72.2, 71.9)], [('e1', 11.0, 10.5), ('e2', 10.6, 11), ('e3', 12.0, 10.5), ('e4', 11.0, 11), ('e5', 12.4, 10.5)], (80, 40))
    A.row([(72.2, -13.2), (72.2, -71.9)], [('f1', 11.4, 10.5), ('f2', 11.0, 10.5), ('f3', 12.0, 10.5), ('f4', 11.2, 10.5), ('f5', 12.2, 10.5)], (80, -40))
    A.row([(12.6, 72.2), (61.4, 72.2)], [('g1', 11.6, 10), ('g2', 12.2, 11), ('g3', 12.4, 10), ('g4', 11.8, 10.5)], (30, 80))
    A.row([(-12.4, 72.2), (-71.9, 72.2)], [('g5', 11.6, 10), ('g6', 12.4, 9.5), ('g7', 11.0, 10), ('g8', 12.4, 9), ('g9', 11.2, 9)], (-30, 80))
    # —— 内巷
    I = L['inner']
    A.prow(I, 'R', (45.8, 3.4), [('i1', 7.0, 8, 265), ('i2', 7.4, 8), ('i3', 6.6, 8), ('i4', 7.2, 8), ('i5', 6.4, 8), ('i6', 7.0, 8), ('i7', 6.6, 8), ('i8', 6.8, 8)], end=(3.6, 45.4), gap=.55)
    A.prow(I, 'L', (42.6, 24.6), [('j1', 6.6, 6.5, 85), ('j2', 6.4, 7, 58), ('j3', 7.0, 7, 30), ('j4', 6.8, 7, 12)], end=(7.6, 45), gap=.55)
    A.prow(L['lamp'], 'R', (25.4, 19.0), [('k1', 6.2, 6.5, 338), ('k2', 6.4, 6.6, 356)], end=(41, 21.6), gap=.5)
    A.put('k3', 27.2, 24.9, 7.0, 5.6, 160)
    # —— 西北片
    N = L['nw']
    A.prow(N, 'R', (-14.6, 38.4), [('h1', 7.4, 8), ('h2', 7.0, 8), ('h3', 7.4, 7.5)], end=(-48, 58), gap=.55)
    A.prow(N, 'R', (-60, 47), [('v1', 7.6, 9), ('v2', 8.0, 9), ('v3', 7.2, 10), ('v4', 7.4, 10), ('v5', 7.0, 10, 98)], end=(-50, 3.6), gap=.55)
    A.prow(N, 'L', (-58.4, 41), [('u1', 7.0, 6.5, 266), ('u2', 7.4, 8, 282), ('u3', 7.0, 8, 284), ('u4', 6.6, 8, 278)], end=(-50, 9), gap=.55)
    A.prow(L['bankN'], 'R', (-19.6, 24.8), [('q1', 6.4, 6.5), ('q2', 6.2, 5.4)], end=(-31, 38), gap=.5)
    A.prow(L['west'], 'L', (-45.6, 1.2), [('t1', 6.8, 7), ('t2', 7.4, 7.5)], end=(-22, 10), gap=.55)
    # —— 东南片
    A.prow(L['bankE'], 'L', (23.4, -26.4), [('o1', 7.2, 5.2), ('o2', 6.6, 4.8), ('o3', 5.4, 6)], end=(34, -46), gap=.5)
    A.prow(L['bath'], 'R', (58.6, -15.2), [('l1', 6.8, 6.5), ('l2', 6.4, 7), ('l3', 6.4, 7)], end=(56.6, -37), gap=.5)
    A.put('l4', 44.2, -44.2, 7.6, 5.4, 182)
    A.row([(38.4, -49.8), (60.4, -49.8)], [('z1', 7.2, 9), ('z2', 7.4, 9), ('z3', 7.0, 9)], (50, -44))
    A.row([(38.4, -72.2), (61.4, -72.2)], [('z4', 11.2, 9), ('z5', 11.4, 9)], (50, -80))
    # —— 南巷东侧，与背靠水道的一排
    A.put('y1', 3.0, -67.9, 7.6, 9, 270)
    A.prow(L['south'], 'R', (0, -63.8), [('y2', 7.4, 9, 270), ('y3', 7.6, 9, 270), ('y4', 7.0, 8.5, 272)], end=(0.4, -40), gap=.55)
    A.prow(CANAL, 'R', (18.6, -28.0), [('x3', 7.4, 7.5), ('x2', 7.2, 8), ('x1', 7.6, 8.5, 86)], end=(32, -61), gap=.55)
    A.put('x4', 18.2, -72.2, 9.6, 9, 180); A.put('x5', 30.6, -72.2, 10.4, 7.5, 180)
    # —— 半山一排（朝北，俯瞰西巷）
    A.row([(-53.0, -9.6), (-71.8, -9.8)], [('a1', 8.0, 6.4), ('a2', 8.6, 6.4)], (-60, 0), h=H1)
    A.row([(-45.0, -8.8), (-35.0, -7.0)], [('a3', 9.6, 5.8)], (-40, 0), h=H1)
    A.put('tea', *(bs(8.6, -9.6)), 8.4, 6.6, math.degrees(math.atan2(-AA[0], -AA[1])), h=H1)
    # —— 山顶
    HW = L['hillW']; HS = L['hillS']
    A.prow(HW, 'R', (-36.6, -26), [('b1', 9.4, 7.2, 180)], end=(-48.4, -27.6), h=H2)
    A.prow(HW, 'R', (-52.8, -27.6), [('b2', 12.6, 7.6)], end=(-66, -27.6), h=H2)
    A.prow(HW, 'L', (-33.4, -24.6), [('b3', 7.6, 7.5, 345), ('b4', 11.0, 7, 0), ('b5', 11.4, 7, 0)], end=(-66, -27.6), h=H2, gap=.55)
    A.prow(HS, 'R', (-18.4, -34), [('d1', 8.0, 7, 78), ('d2', 7.6, 7, 86), ('d3', 10.0, 7.4, 90)], end=(-15.2, -66), h=H2, gap=.55)
    A.prow(HS, 'L', (-15.2, -41.6), [('d4', 7.6, 6.4, 270), ('d5', 8.4, 6.6, 270)], end=(-15.2, -66), h=H2)
    A.row([(-34.0, -51.0), (-70.5, -51.0)], [('d6', 11.0, 7.5), ('d7', 11.4, 7.5)], (-45, -45), h=H2)
    return A


def check(A):
    L = A.L; out = list(A.msg)
    for i in range(len(L)):
        for j in range(i):
            o = convex_overlap(L[i]['poly'], L[j]['poly'])
            if o > .03: out.append(f"{L[j]['id']} x {L[i]['id']} 重叠 {o:.2f}")
        p = L[i]['poly']
        edge = np.vstack([p + (np.roll(p, -1, 0) - p) * t for t in np.linspace(0, 1, 9)[:-1]] + [p.mean(0)[None]])
        if np.abs(edge).max() > 72.4: out.append(f"{L[i]['id']} 出界 {np.abs(edge).max():.1f}")
        for n, pa in [('MAIN', MAIN), ('CANAL', CANAL)] + list(LANES.items()):
            lim = pa.w / 2 + (.38 if n != 'CANAL' else .45)
            _, dd = pa.project(edge); m = np.abs(dd).min()
            if m < lim: out.append(f"{L[i]['id']} 压到 {n}: 差 {lim - m:.2f}")
        if inside(PLAZA, edge).any(): out.append(f"{L[i]['id']} 压到广场")
        for n, (a, b, w, _, _) in STAIRS.items():
            t = (b - a) / np.linalg.norm(b - a); q = np.array([a - t * .8 + np.array([-t[1], t[0]]) * w / 2, b + t * .8 + np.array([-t[1], t[0]]) * w / 2, b + t * .8 - np.array([-t[1], t[0]]) * w / 2, a - t * .8 - np.array([-t[1], t[0]]) * w / 2])
            if convex_overlap(p, q) > .02: out.append(f"{L[i]['id']} 压到石阶 {n}")
        if L[i]['h'] == H0 and inside(HILL, edge).any(): out.append(f"{L[i]['id']} 压到山坡")
        if L[i]['h'] == H1 and (inside(TOP, edge).any() or not inside(HILL, edge).all()): out.append(f"{L[i]['id']} 半山越界")
        if L[i]['h'] == H2 and not inside(TOP, edge).all(): out.append(f"{L[i]['id']} 山顶越界")
    return out


if __name__ == '__main__':
    import sys
    import plan_draw as D
    A = build_lots()
    for m in check(A): print(m)
    print(len(A.L), '栋；占地', round(sum(l['w'] * l['d'] for l in A.L)), 'm2')
    D.draw(sys.argv[1], A.L)
