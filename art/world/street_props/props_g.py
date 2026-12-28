"""神社长桌饭的饭菜、碗、米饭和镜原币。约定同 props_a、props_e，印刷面在 atlas_g。"""

import math
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
from mathutils.geometry import intersect_ray_tri
import kit
from kit import C, T, circle
from props_a import prop
from props_b import crate
from atlas_g import FOLD

SIN, COS = (lambda a: math.sin(math.radians(a))), (lambda a: math.cos(math.radians(a)))
TAU = math.tau
P = lambda n, sub=None: kit.P("gd_" + n, sub)  # 印刷面都在图集 G，名字带前缀


# ---------------------------------------------------------------- 工具
def bumps(rng, amp, freq, n=4):
    """圆润的起伏：几道方向随机的正弦叠起来。"""
    w = [(Vector([rng.gauss(0, 1) for _ in range(3)]).normalized() * freq * rng.uniform(0.7, 1.3), rng.uniform(0, TAU)) for _ in range(n)]
    return lambda d: 1 + amp / math.sqrt(n) * sum(math.sin(q.dot(d) + p) for q, p in w)


def knobs(rng, amp, n=16, w=0.42):
    """疙瘩：球面上随机长几个小包。"""
    q = [(Vector([rng.gauss(0, 1) for _ in range(3)]).normalized(), rng.uniform(0.4, 1.0)) for _ in range(n)]
    return lambda d: 1 + amp * max(a * max(0, 1 - ((d - p).length / w) ** 2) for p, a in q)


def rigid(V, F, st, c, it=100):
    """把曲面摊平：每个三角形尽量只转不拉（局部求转角、整体解位置，来回一百遍）。c 是一米对应多少格。"""
    P_ = np.array(V, float) * c
    T_ = np.array([t for q in F for t in ([q] if len(q) == 3 else [(q[0], q[1], q[2]), (q[0], q[2], q[3])])])
    a, b, d = (P_[T_[:, i]] for i in range(3))
    x = np.linalg.norm(b - a, axis=1)
    ex = (b - a) / x[:, None]
    qx = ((d - a) * ex).sum(1)
    X = np.zeros((len(T_), 3, 2))
    X[:, 1, 0], X[:, 2, 0], X[:, 2, 1] = x, qx, np.linalg.norm(d - a - ex * qx[:, None], axis=1)
    pr = ((0, 1, 2), (1, 2, 0), (2, 0, 1))
    w = []
    for i, j, o in pr:  # 对角的余切当权重
        u, v = X[:, i] - X[:, o], X[:, j] - X[:, o]
        w.append(np.clip((u * v).sum(1) / np.maximum(np.abs(u[:, 0] * v[:, 1] - u[:, 1] * v[:, 0]), 1e-12), 0.05, 8))
    n = len(V)
    L = np.zeros((n, n))
    for (i, j, _), g in zip(pr, w):
        for p, q, s_ in ((i, i, 1), (j, j, 1), (i, j, -1), (j, i, -1)):
            np.add.at(L, (T_[:, p], T_[:, q]), s_ * g)
    L[0] = 0
    L[0, 0] = 1
    inv = np.linalg.inv(L)
    U = np.array(st, float)
    for _ in range(it):
        A = sum(np.einsum("t,ti,tj->tij", g, U[T_[:, i]] - U[T_[:, j]], X[:, i] - X[:, j]) for (i, j, _), g in zip(pr, w))
        t = np.arctan2(A[:, 1, 0] - A[:, 0, 1], A[:, 0, 0] + A[:, 1, 1])
        R_ = np.stack([np.stack([np.cos(t), -np.sin(t)], -1), np.stack([np.sin(t), np.cos(t)], -1)], 1)
        B = np.zeros((n, 2))
        for (i, j, _), g in zip(pr, w):
            e = g[:, None] * np.einsum("tij,tj->ti", R_, X[:, i] - X[:, j])
            np.add.at(B, T_[:, i], e)
            np.add.at(B, T_[:, j], -e)
        B[0] = 0.5
        U = inv @ B
    return np.round(U, 6).tolist()


def blob(k, r, sk, n=12, m=7, f=None, lo=135, sq=1.0, spin=0, sm=70, box=0):
    """食物团块。r 三轴半径；lo 是往下做到多少度（再往下看不见，不封口）；sq<1 往方里走。
    贴图默认从正上方摊开（中心是顶，离中心 0.34 是腰）；box 给一个米数就按六个方向平贴，一张图盖这么大，颗粒感的食物用。"""
    f = f or (lambda d: 1)
    e = lambda v: math.copysign(abs(v) ** sq, v)
    V, D = [(0, 0, r[2] * f(Vector((0, 0, 1))))], []
    for j in range(1, m + 1):
        t = lo * j / m
        for i in range(n):
            a = 360 * i / n
            d = Vector((SIN(t) * COS(a), SIN(t) * SIN(a), COS(t)))
            g = f(d)
            V.append((r[0] * e(d.x) * g, r[1] * e(d.y) * g, r[2] * e(d.z) * g))
    st = [(0.5, 0.5)] + [None] * (m * n)  # 沿经线实际走过的长度就是离中心的距离，起褶的地方也不拉长
    ln = [[0.0] for _ in range(n)]
    for i in range(n):
        for j in range(1, m + 1):
            ln[i].append(ln[i][-1] + math.dist(V[1 + (j - 1) * n + i], V[1 + (j - 2) * n + i] if j > 1 else V[0]))
    u = 90 / lo * m
    mid = sum(q[int(u)] + (q[int(u) + 1] - q[int(u)]) * (u - int(u)) for q in ln) / n
    for i in range(n):
        for j in range(1, m + 1):
            q = min(0.495, 0.33 * ln[i][j] / mid)
            p = V[1 + (j - 1) * n + i]
            a = math.degrees(math.atan2(p[1], p[0])) + spin
            st[1 + (j - 1) * n + i] = (0.5 + q * COS(a), 0.5 + q * SIN(a))
    sk = skin_(sk)
    F = [(0, 1 + i, 1 + (i + 1) % n) for i in range(n)]
    F += [(1 + j * n + i, 1 + (j + 1) * n + i, 1 + (j + 1) * n + (i + 1) % n, 1 + j * n + (i + 1) % n) for j in range(m - 1) for i in range(n)]

    if not box:
        st = [(min(0.997, max(0.003, x)), min(0.997, max(0.003, y))) for x, y in rigid(V, F, st, 0.33 / mid)]

    def uv(q):
        if not box:
            return [st[i] for i in q]
        P_ = [Vector(V[i]) for i in q]
        nn = (P_[1] - P_[0]).cross(P_[2] - P_[0]) if len(q) == 3 else (P_[2] - P_[0]).cross(P_[3] - P_[1])
        c = max(range(3), key=lambda i: abs(nn[i]))
        u, w = [(1, 2), (0, 2), (0, 1)][c]
        cl = lambda x: min(1, max(0, x))
        return [(cl(0.5 + p[u] / box), cl(0.5 + p[w] / box)) for p in P_]

    k.emit(V, [(list(q), sk, uv(q), (1, 1), False) for q in F], sm=sm)


def skin_(s):
    return C(s) if isinstance(s, str) else s


def rings(k, prof, sk, n, R=None, sm=60, x=0, y=0, z=0):
    """旋转面，贴图按俯视平铺：prof 从外往里 [(半径, 高)]，R 是贴图边缘对应的半径。"""
    R = R or max(r for r, _ in prof)
    V, st, L_ = [], [], []
    for r, h in prof:
        if r < 1e-6:
            L_.append([len(V)] * n)
            V.append((x, y, z + h))
            st.append((0.5, 0.5))
            continue
        L_.append([len(V) + i for i in range(n)])
        for i in range(n):
            a = TAU * i / n
            V.append((x + r * math.sin(a), y - r * math.cos(a), z + h))
            st.append((0.5 + 0.5 * r / R * math.sin(a), 0.5 - 0.5 * r / R * math.cos(a)))
    sk = skin_(sk)
    F = []
    for a, b in zip(L_, L_[1:]):
        for i in range(n):
            q = [a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]]
            q = [v for j, v in enumerate(q) if v not in q[:j]]
            F.append((q, sk, [st[v] for v in q], (1, 1), False))
    if prof[-1][0] > 1e-6:
        F.append((L_[-1], sk, [st[v] for v in L_[-1]], (1, 1), False))
    k.emit(V, F, sm=sm)


def height(prof):
    """盘面在半径 r 处的高度。"""
    q = sorted(prof)

    def h(r):
        for (r0, h0), (r1, h1) in zip(q, q[1:]):
            if r <= r1:
                return h0 + (h1 - h0) * max(0, r - r0) / max(r1 - r0, 1e-9)
        return q[-1][1]

    return h


def dish(k, R, H, sk, out, n=36):
    """圈足浅盘：外面纯色，里面印花。返回盘面高度函数。"""
    ft = R * 0.60
    k.lathe(0, 0, 0, [(ft - 0.006, 0), (ft, 0.0050), (R * 0.80, H * 0.44), (R, H - 0.0014)], out, n, cap=(True, False), sm=70)
    top = [(R, H - 0.0014), (R - 0.0022, H), (R * 0.90, H - 0.0050), (R * 0.70, H * 0.42), (R * 0.62, 0.0092), (R * 0.30, 0.0085)]
    rings(k, top, sk, n, R)
    return height(top + [(0, 0.0085)])


def ring_cut(k, x, y, z, r, h, rx=0, ry=0, sk="leaf", n=6):
    """一圈葱花。"""
    with k.at(x, y, z, rx=rx, ry=ry):
        k.lathe(0, 0, 0, [(r, 0), (r, h), (r * 0.52, h), (r * 0.46, h * 0.3)], sk, n, cap=(False, False), on=[C(sk), C("leaf_l"), C("leaf_d")], ph=k.rng.uniform(0, 60))


def sticks(k, p, d, L_, sk, tip, r=(0.0024, 0.0040), n=5):
    """一根筷子：从 p 往 d 方向，前细后粗。"""
    p, d = Vector(p), Vector(d).normalized()
    a = p + d * L_ * 0.62
    k.tube([p, a], [r[0], r[0] + (r[1] - r[0]) * 0.62], sk, n, caps=False)
    k.tube([a, p + d * L_], [r[0] + (r[1] - r[0]) * 0.66, r[1]], tip, n)


def tree(k, a=0, b=None):
    """已经摆好的一段面，做成可以打光线的树。"""
    F = [f.idx for f in k.buf.F[a:b]]
    return BVHTree.FromPolygons(k.buf.V, F) if F else None


def settle(k, fn, base, sink=0.002, off=0.0004, tilt=0):
    """把 fn 画出来的一块往下放，放到刚好碰上为止：盘子（前 base 个面）上只留 off 的缝，压在别的块上陷进去 sink；sink 给 None 就只认盘子。
    tilt 给一个度数，就在这个范围里前后左右歪一歪，挑躺得最低的那个姿势。"""
    B = k.buf
    v0, f0 = len(B.V), len(B.F)
    fn()
    up, dn, far = Vector((0, 0, 1)), Vector((0, 0, -1)), 0.6
    last = max(i for f in B.F[:base] for i in f.idx)  # 盘子的点到这里为止
    olds = [(t, s_) for t, s_ in ((tree(k, 0, base), -off), (tree(k, base, f0), sink)) if t and s_ is not None]
    W0, tri = B.V[v0:], [[i - v0 for i in f.idx] for f in B.F[f0:]]
    c = sum(W0, Vector()) / len(W0)
    R = max((p - c).length for p in W0) + 0.002
    under = [(i, p) for i, p in enumerate(B.V[: last + 1 if sink is None else v0]) if math.hypot(p.x - c.x, p.y - c.y) < R]
    best = None
    for ax in ((-1, -0.66, -0.33, 0, 0.33, 0.66, 1) if tilt else (0,)):
        for ay in ((-1, -0.66, -0.33, 0, 0.33, 0.66, 1) if tilt else (0,)):
            if math.hypot(ax, ay) > 1.01:
                continue
            Q = Matrix.Rotation(math.radians(ax * tilt), 3, "X") @ Matrix.Rotation(math.radians(ay * tilt), 3, "Y")
            W = [c + Q @ (p - c) for p in W0]
            new, dz = BVHTree.FromPolygons(W, tri), -9.0
            for t, s_ in olds:
                for p in W:
                    h = t.ray_cast(Vector((p.x, p.y, far)), dn)[0]
                    if h is not None:
                        dz = max(dz, h.z - p.z - s_)
            for i, p in under:  # 反过来：下面的尖角顶着上面这块的肚子
                h = new.ray_cast(Vector((p.x, p.y, -far)), up)[0]
                if h is not None:
                    dz = max(dz, p.z - h.z - (sink if i > last else -off))
            e = c.z + dz + 0.00004 * tilt * math.hypot(ax, ay)
            if best is None or e < best[0] - 1e-7:
                best = e, [p + Vector((0, 0, dz)) for p in W]
    B.V[v0:] = best[1]


# ---------------------------------------------------------------- 大饭锅
def rice_hill(rng, R, z0, z1):
    """饭堆：中间高，表面一坨一坨，靠前被挖过两勺。"""
    lum = [(rng.uniform(0, 360), R * math.sqrt(rng.uniform(0.02, 0.86)), rng.uniform(0.026, 0.052), rng.uniform(0.004, 0.012)) for _ in range(46)]
    lum = [(r * COS(a), r * SIN(a), w, h) for a, r, w, h in lum]

    def h(x, y):
        q = min(1, math.hypot(x, y) / R)
        z = z0 + (z1 - z0) * (1 - q**1.9) ** 1.15
        z += max([0] + [b * (1 - ((x - u) ** 2 + (y - v) ** 2) / w**2) for u, v, w, b in lum]) * (1 - q**6)
        for u, v, w, b in ((-0.105, -0.120, 0.074, 0.034), (0.02, -0.155, 0.058, 0.022)):
            z -= b * max(0, 1 - ((x - u) ** 2 + (y - v) ** 2) / w**2) ** 0.8
        return z

    return h


@prop("rice_pot", "大饭锅", (None, None, None), "big")
def _(k):
    k.aod = 0.30
    B, YAW = 0.215, 4
    for i in (1, 2):  # 两只啤酒箱倒扣着叠起来，标牌也跟着倒过来；上面那只摆歪一点
        with k.at(0, 0, B * i, rx=180, rz=YAW * (i - 1)):
            crate(k, 0, 0, 0, "amber", "brass", "gd_crate_mug", H=B)
    Z, H, R, n = 2 * B, 0.318, 0.260, 32
    st, IN = P("tub_stave"), C("kraft_d")
    k.lathe(0, 0, Z, [(R - 0.026, 0), (R - 0.020, 0.004), (R, H)], C("kraft_l"), n, cap=(True, False), on=[None, st], rep=4, f=1, fn=10, sm=40)
    k.lathe(0, 0, Z, [(R, H), (R - 0.004, H + 0.005), (R - 0.018, H + 0.005), (R - 0.022, H), (R - 0.025, H - 0.075)], C("kraft_l"), n, cap=(False, False), on=[C("straw"), C("straw"), C("straw"), IN], f=1, fn=10, sm=40, tol=0.004)
    for z, t in ((0.050, 0.020), (0.088, 0.012), (0.250, 0.022)):  # 铜箍
        r = R - 0.020 + 0.020 * z / H
        k.lathe(0, 0, Z + z, [(r - 0.004, 0), (r + 0.0050, 0.001), (r + 0.0050 + 0.02 * t / H, t - 0.001), (r - 0.004, t)], C("brass"), n, cap=(False, False), on=[C("gold"), C("gold"), C("yellow")], sm=30)
    for s in (-1, 1):  # 两只高出桶沿的耳朵，穿绳子的孔
        with k.at(0, 0, 0, rz=s * 90):
            ear = [(x, Z + z) for x, z in ((-0.040, 0.284), (0.040, 0.284), (0.040, 0.336), (0.030, 0.356), (0.012, 0.364), (-0.012, 0.364), (-0.030, 0.356), (-0.040, 0.336))]
            k.plate(ear, -0.2585, -0.2375, C("kraft_l"), 0.004, holes=[circle(0.0095, 8, 0, Z + 0.338)], f=1)
    top = Z + 0.428  # 饭尖离地 0.858，盛饭的动作按这个高度做
    h = rice_hill(k.rng, 0.236, Z + 0.276, top)
    if k.far:
        k.lathe(0, 0, 0, [(0.236, Z + 0.276), (0.17, Z + 0.365), (0.08, Z + 0.418), (0, top)], "rice", 10, cap=(False, False), f=2, fn=10, tol=0.002)
    else:
        N, M_ = 40, 11
        V, sts = [(0, 0, h(0, 0))], [(0.5, 0.5)]
        for j in range(1, M_ + 1):
            for i in range(N):
                r, a = 0.2365 * j / M_, TAU * i / N + 0.08 * (j % 2)
                x, y = r * math.cos(a), r * math.sin(a)
                V.append((x, y, h(x, y)))
                sts.append((0.5 + 0.485 * x / 0.2365, 0.5 + 0.485 * y / 0.2365))
        F = [[0, 1 + i, 1 + (i + 1) % N] for i in range(N)]
        F += [[1 + j * N + i, 1 + (j + 1) * N + i, 1 + (j + 1) * N + (i + 1) % N, 1 + j * N + (i + 1) % N] for j in range(M_ - 1) for i in range(N)]
        k.emit(V, [(f, P("rice_top"), [sts[q] for q in f], (1, 1), False) for f in F], sm=75)
        for i in range(74):  # 翘在外面的饭粒
            r, a = 0.222 * math.sqrt(k.rng.random()), k.rng.uniform(0, 360)
            x, y = r * COS(a), r * SIN(a)
            with k.at(x, y, h(x, y) + 0.0004, rz=k.rng.uniform(0, 360), ry=k.rng.uniform(-32, 32)):
                grain(k)
    # 木饭勺，斜插在饭里
    with k.at(0.070, 0.030, top - 0.046, rz=-28):
        with k.at(0, 0, 0, ry=24, rx=-14):
            pad = [(-0.034, -0.040), (0.034, -0.040), (0.041, 0.010), (0.037, 0.048), (0.020, 0.074), (0.0125, 0.094), (0.0125, 0.190), (0.0160, 0.208), (0.010, 0.222), (-0.010, 0.222), (-0.0160, 0.208), (-0.0125, 0.190), (-0.0125, 0.094), (-0.020, 0.074), (-0.037, 0.048), (-0.041, 0.010)]
            k.plate(pad, -0.0050, 0.0050, T("t_wood_l"), 0.0028, f=1, tol=0.012)
            for x, z in ((0.012, 0.030), (-0.018, 0.052), (0.004, 0.058), (-0.010, 0.018), (0.024, 0.044), (-0.026, 0.028)):
                with k.at(x, -0.0062, z, rz=k.rng.uniform(-20, 20), ry=k.rng.uniform(0, 180)):
                    grain(k)
    # 盖子立在箱子背后，提梁朝外，往里倒 15 度，搭在上面那只箱子的后沿上，偏右露一条边
    t, x = 15, 0.100
    edge = 0.290 + 0.0100  # 箱沿离箱心多远（带加强箍）
    with k.at(0, 0, 0, rz=180 + YAW):
        with k.at(-x, -(edge + (2 * B - 0.018) * math.tan(math.radians(t)) + 0.0118 / COS(t)), 0.0105 * SIN(t)):
            with k.at(0, 0, 0, rx=-t):
                lid(k)
    k.hook(0, 0, top + 0.052)


def grain(k):
    """一粒米：两头尖的小八面体。"""
    a, b, c = 0.0074, 0.0031, 0.0027
    V = [(a, 0, 0), (0, b, 0), (-a, 0, 0), (0, -b, 0), (0, 0, c), (0, 0, -c)]
    F = [[0, 1, 4], [1, 2, 4], [2, 3, 4], [3, 0, 4], [1, 0, 5], [2, 1, 5], [3, 2, 5], [0, 3, 5]]
    k.emit(V, [(f, C("rice"), None, (0.01, 0.01), False) for f in F], sm=85)


def lid(k, R=0.268):
    """木盖：立着，外面朝 -y，底边落在 z=0。"""
    n = 32
    if k.far:
        return k.plate(circle(R, 10, 0, R), -0.012, 0.012, C("kraft_l"), 0, f=1, tol=0)
    pts = circle(R, n, 0, R, a0=-90 + 360 / n / 2)
    lo = min(p[1] for p in pts)
    pts = [(x, z - lo) for x, z in pts]
    k.plate(pts, -0.0105, 0.0105, C("kraft_l"), 0.004, on={"f": P("lid_wood"), "k": P("lid_wood")})
    for z in (R - 0.105, R + 0.105):  # 两道提梁
        k.box(0, -0.0225, z - 0.016, 0.330, 0.026, 0.032, T("t_wood"), 0.006, "k")
        for s in (-1, 1):
            k.bolt("f", s * 0.135, -0.0355, z, 0.0050, "wood_d", 0.0012)


# ---------------------------------------------------------------- 五摞饭碗
WALL = 0.0056


def bowl(k, i, R, H, pw, full=True, top=True, step=0.024, n=18, inn="white", rim="white"):
    """一只碗。full 画整个外壁，否则只画露在下面那只外面的一截；top 画完整的内壁。"""
    ft = R * 0.46
    ext = lambda z: ft + (R - ft) * max(0, (z - 0.008) / (H - 0.008)) ** pw  # 外壁半径
    # 摞着的碗，内壁收到贴住上面那只的外壁，缝里看不进去
    sk = P(f"bw_{i}")
    if full:
        k.lathe(0, 0, 0, [(ft - 0.004, 0), (ft - 0.001, 0.0002), (ft - 0.003, 0.008)], inn, n, cap=(False, False))
    zs = [0.008, H * 0.30, H * 0.62, H - 0.0014] if full else [H - step - 0.022, H - 0.0014]
    g = [0.0]
    for q in range(40):  # 越往碗底一圈越短，竖向也跟着收，花纹不拉长
        z0, z1 = (0.008 + (H - 0.008) * t / 40 for t in (q, q + 1))
        g.append(g[-1] + math.hypot(z1 - z0, ext(z1) - ext(z0)) / ext((z0 + z1) / 2))
    v = lambda z: g[max(0, min(40, round((z - 0.008) / (H - 0.008) * 40)))] / g[-1]
    if full:
        zs = [0.0075, 0.0135, H * 0.42, H * 0.70, H - 0.0014]
    V, F, sts = [], [], []
    for z in zs:
        r = ext(z)
        for j in range(n + 1):
            a = TAU * j / n
            V.append((r * math.sin(a), -r * math.cos(a), z))
    for a in range(len(zs) - 1):
        for j in range(n):
            u0 = (j % 6) / 6
            q = [a * (n + 1) + j, a * (n + 1) + j + 1, (a + 1) * (n + 1) + j + 1, (a + 1) * (n + 1) + j]
            va, vb = max(0, v(zs[a])), v(zs[a + 1])
            F.append((q, sk, [(u0, va), (u0 + 1 / 6, va), (u0 + 1 / 6, vb), (u0, vb)], (1, 1), False))
    k.emit(V, F, sm=70)
    r0 = lambda z: max(0.004, ext(z) - WALL)
    e = [(ext(H - 0.0014), H - 0.0014), (R - WALL * 0.5, H), (r0(H - 0.0014), H - 0.0014)]
    if top:
        pro = e + [(r0(H * 0.62), H * 0.62), (r0(H * 0.30), H * 0.30), (r0(0.010) * 0.72, 0.0125)]
        k.lathe(0, 0, 0, pro, inn, n, cap=(False, True), on=[C(rim), C(rim)], sm=70)
    else:
        k.lathe(0, 0, 0, e + [(ext(H - 1.9 * step) - 0.0016, H - step * 0.9)], inn, n, cap=(False, False), on=[C(rim), C(rim)], sm=70)


@prop("bowls_five", "五摞饭碗", (0.95, 0.24, 0.20), "big", "none", far=False)
def _(k):
    k.aod = 0.07
    r = k.rng
    # x, y, 半径, 高, 外撇, 每只往上错开多少, 花色（从下往上）, 碗里的颜色
    ROW = (
        (-0.398, 0.034, 0.0760, 0.062, 0.42, 0.0215, (0, 0, 0, 6, 0, 0), "white"),
        (-0.232, -0.046, 0.0705, 0.060, 0.45, 0.0230, (1, 1, 2, 1, 1), "cream"),
        (-0.072, 0.045, 0.0740, 0.058, 0.40, 0.0215, (4, 4, 4, 4, 4, 4), "mint"),
        (0.092, -0.044, 0.0735, 0.066, 0.44, 0.0245, (5, 5, 3, 5, 5), "milk"),
        (0.254, 0.040, 0.0720, 0.060, 0.42, 0.0225, (6, 7, 3, 2, 3, 7), "white"),
    )
    for x, y, R, H, pw, st, pat, inn in ROW:
        for i, p in enumerate(pat):
            j = 0.0010 if i else 0
            top = i == len(pat) - 1
            with k.at(x + r.uniform(-j, j), y + r.uniform(-j, j), i * st, rz=r.uniform(0, 360), rx=r.uniform(-0.7, 0.7) if i else 0, ry=r.uniform(-0.7, 0.7) if i else 0):
                rim = {0: "white", 1: "milk", 2: "white", 3: "rose", 4: "mint", 5: "kraft_d", 6: "white", 7: "milk"}[p]
                bowl(k, p, R * r.uniform(0.990, 1.0), H, pw, i == 0, top, st, inn=inn, rim=rim)
    # 竹筒里插满筷子
    X, Y = 0.420, -0.052
    k.lathe(X, Y, 0, [(0.0400, 0), (0.0415, 0.002), (0.0415, 0.112)], C("straw"), 18, cap=(True, False), on=[None, P("bamboo")], ph=-30)
    k.lathe(X, Y, 0, [(0.0415, 0.112), (0.0400, 0.1138), (0.0360, 0.1138), (0.0345, 0.112), (0.0345, 0.070)], "straw", 18, cap=(False, False), on=[None, None, None, C("olive")])
    k.lathe(X, Y, 0.071, [(0.0350, 0), (0, 0.001)], "cocoa", 10, cap=(False, False))
    COL = (("red_d", "gold"), ("wood_l", "wood_d"), ("iron", "red"), ("kraft_l", "blue"), ("wood_d", "straw"), ("wood_l", "green_d"), ("navy", "white"), ("kraft_l", "rose"))
    for i in range(19):
        a = 137.5 * i
        q = 0.0262 * math.sqrt((i + 0.5) / 19)
        lean = 0.0205 * q / 0.0262
        hz = 0.1975 + r.uniform(-0.013, 0.0)
        p0 = Vector((X + q * COS(a), Y + q * SIN(a), 0.0725))
        p1 = Vector((X + (q + lean) * COS(a + 14), Y + (q + lean) * SIN(a + 14), hz))
        s, t = COL[(i // 2) % 8]
        m = p0.lerp(p1, 0.72)
        k.tube([p0, m], [0.0026, 0.0034], s, 4, caps=False, roll=45)
        k.tube([m, p1], [0.0035, 0.0038], t, 4, roll=45)


# ---------------------------------------------------------------- 炒鸡蛋
def curd(k, R, H, m, g):
    """一大块炒蛋：半凝的蛋皮推起来折了 m 道，一层搭着一层，边薄而皱。g 是贴图格，单数格 -y 那条边是焦的。"""
    r = k.rng
    big = R > 0.040
    us = (-1, -0.86, -0.60, -0.30, 0, 0.30, 0.60, 0.86, 1) if big else (-1, -0.84, -0.44, 0, 0.44, 0.84, 1)
    hp = (0, 0.0), (0.15, 0.72), (0.45, 1.0), (0.78, 0.80)  # 一道褶的断面：前面陡、后面缓
    cut = FOLD[m]
    vs = [((cut[i] + t * (cut[i + 1] - cut[i])) * 2 - 1, p) for i in range(m) for t, p in hp] + [(1, 0.0)]
    p1, p2, p3 = (r.uniform(0, 360) for _ in range(3))
    nx, ny = len(us), len(vs)
    V = []
    for j, (v, p) in enumerate(vs):
        for i, u in enumerate(us):
            rim = i in (0, nx - 1) or j in (0, ny - 1)
            w = v + 0.20 * SIN(125 * u + 35) * (1 - v * v)  # 折痕是弯的，和贴图上画的一致
            x, y = u * math.sqrt(1 - 0.58 * w * w), w * math.sqrt(1 - 0.58 * u * u)
            a, q = math.degrees(math.atan2(y, x)), min(1, math.hypot(x, y))
            e = 1 + q * q * (0.08 * SIN(2 * a + p1) + 0.09 * SIN(3 * a + p2) + 0.05 * SIN(5 * a + p3) + (0.045 * SIN(9 * a + p1) + 0.03 * SIN(13 * a + p3) if rim else 0))
            d = max(0, 1 - q**2.4) ** 0.6
            e += 0.26 * (p - 0.6) * abs(u) ** 3 * (1 - v * v)  # 两头跟着褶子一鼓一收，边是波浪形的
            f = 0.35 + 0.65 * min(1, max(0, (0.95 - u) / 1.1))  # 折痕往右头慢慢没了
            z = H * (0.13 + d * (0.87 - 0.56 * (1 - p) * f + 0.20 * p * SIN(290 * u + 40 * j + p1))) if not rim else H * (0.08 + 0.26 * p * math.sqrt(1 - v * v) + 0.06 * SIN(5 * a + p2))
            V.append((R * x * e, R * (y * e - 0.14 * p * (d if not rim else 0.4) * f), z))
    F = [(j * nx + i, j * nx + i + 1, (j + 1) * nx + i + 1, (j + 1) * nx + i) for j in range(ny - 1) for i in range(nx - 1)]
    st = np.array(rigid(V, F, [(0.5 + q[0], 0.5 + q[1]) for q in V], 4.0, 60))
    st = (st - (st.min(0) + st.max(0)) / 2) * 0.93 / (st.max(0) - st.min(0)).max() + 0.5
    sk = P("egg", (0.5 * (g % 2), 0.5 * (1 - g // 2), 0.5 + 0.5 * (g % 2), 1 - 0.5 * (g // 2)))
    G = [(list(q), sk, [tuple(st[c]) for c in q], (1, 1), False) for q in F]
    # 边往里卷到肚子底下
    rim = [i for i in range(nx)] + [j * nx + nx - 1 for j in range(1, ny)] + [(ny - 1) * nx + i for i in range(nx - 2, -1, -1)] + [j * nx for j in range(ny - 2, 0, -1)]
    o, n = len(V), len(rim)
    V += [(V[c][0] * 0.70, V[c][1] * 0.70, -H * 0.24) for c in rim]
    for i in range(n):
        j = (i + 1) % n
        G.append(([o + i, o + j, rim[j], rim[i]], C("wood" if g % 2 and 1 <= i < nx - 2 else "lemon"), None, (0.01, 0.01), False))
    k.emit(V, G, sm=72)


@prop("dish_egg", "炒鸡蛋", (None, None, None), "mid", "none", far=False)
def _(k):
    k.aod = 0.08
    r = k.rng
    dish(k, 0.150, 0.026, P("pl_blue"), "white", 32)
    base = len(k.buf.F)
    # x, y, 半径, 高, 折几道, 朝向, 贴图格（单数格 -y 那边煎焦了）, 压进去多少（None 只认盘子，底下几块互相挤着）
    for x, y, R, H, m, rz, g, sink in (
        (-0.048, -0.030, 0.054, 0.029, 3, -74, 1, None), (0.046, -0.036, 0.053, 0.028, 3, 14, 1, None), (0.032, 0.052, 0.053, 0.030, 3, 98, 0, None), (-0.050, 0.044, 0.048, 0.028, 3, 210, 0, None),
        (-0.010, -0.070, 0.037, 0.025, 2, -18, 2, None), (0.090, 0.022, 0.027, 0.020, 2, 80, 3, None), (-0.098, 0.006, 0.024, 0.018, 2, -72, 2, None), (-0.010, 0.094, 0.026, 0.019, 2, 200, 2, None),
        (-0.004, 0.000, 0.050, 0.030, 3, 74, 0, 0.012), (0.040, 0.012, 0.036, 0.025, 2, 128, 2, 0.013), (-0.036, 0.022, 0.035, 0.024, 2, 60, 2, 0.013), (0.002, -0.020, 0.036, 0.026, 2, -20, 3, 0.012),
    ):
        def one():
            with k.at(x, y, 0, rz=rz):
                with k.lit(0.86):
                    curd(k, R, H, m, g)

        settle(k, one, base, sink, tilt=16)
    for i in range(11):  # 葱花
        a, q = r.uniform(0, 360), 0.085 * math.sqrt(r.random())
        drop(k, q * COS(a), q * SIN(a), lambda z: ring_cut(k, q * COS(a), q * SIN(a), z - 0.0014, r.uniform(0.0042, 0.0056), 0.0042, r.uniform(-24, 24), r.uniform(-24, 24), "leaf" if i % 3 else "green"))


def drop(k, x, y, fn, up=0.6):
    """从上面落到已经摆好的东西上，再交给 fn(高度)。"""
    best = None
    o, d = k.M[-1] @ Vector((x, y, up)), Vector((0, 0, -1))
    for F in k.buf.F:
        for i in range(1, len(F.idx) - 1):
            a, b, c = (k.buf.V[F.idx[q]] for q in (0, i, i + 1))
            if min(a.x, b.x, c.x) > o.x or max(a.x, b.x, c.x) < o.x or min(a.y, b.y, c.y) > o.y or max(a.y, b.y, c.y) < o.y:
                continue
            h = intersect_ray_tri(a, b, c, d, o, True)
            if h is not None and (best is None or h.z > best):
                best = h.z
    if best is not None:
        fn(best)
    return best


# ---------------------------------------------------------------- 土豆炖肉
@prop("dish_stew", "土豆炖肉", (None, None, None), "mid", "none", far=False)
def _(k):
    k.aod = 0.09
    r = k.rng
    R, H, n = 0.140, 0.104, 32
    k.lathe(0, 0, 0, [(0.064, 0), (0.068, 0.0010), (0.066, 0.012)], "terra_d", n, cap=(True, False))
    ext = [(0.066, 0.0115), (0.094, 0.026), (0.122, 0.054), (0.135, 0.082), (R, H - 0.003)]
    ln = [0.0]
    for a, b in zip(ext, ext[1:]):
        ln.append(ln[-1] + math.hypot(b[0] - a[0], b[1] - a[1]))
    V = [(p[0] * (1 + 0.008 * (j < 4) * SIN(3 * 360 * i / n + 40 * j)) * SIN(360 * i / n), -p[0] * COS(360 * i / n), p[1]) for j, p in enumerate(ext) for i in range(n)]
    F = []
    for j in range(len(ext) - 1):
        for i in range(n):
            u = (i % 16) / 16
            F.append(([j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i], P("stew_out"), [(u, ln[j] / ln[-1]), (u + 1 / 16, ln[j] / ln[-1]), (u + 1 / 16, ln[j + 1] / ln[-1]), (u, ln[j + 1] / ln[-1])], (1, 1), False))
    k.emit(V, F, sm=70)
    k.lathe(0, 0, 0, [(R, H - 0.003), (R - 0.0010, H), (R - 0.0080, H), (R - 0.0100, H - 0.003), (R - 0.0190, 0.070)], "terra", n, cap=(False, False), on=[C("terra"), C("terra"), C("terra_d"), C("teal")], sm=50)
    Z = 0.082
    rings(k, [(R - 0.0135, Z + 0.0006), (R - 0.022, Z), (0.06, Z)], P("broth"), n, R - 0.012)
    it = []
    for a, q, z, kind in (  # 角度、离中心、高出汤面、样子
        (10, 0.092, 0.004, "p"), (52, 0.090, 0.004, "b"), (95, 0.091, 0.003, "c"), (134, 0.090, 0.004, "p"), (176, 0.092, 0.003, "b"),
        (214, 0.090, 0.005, "p"), (252, 0.092, 0.003, "c"), (290, 0.089, 0.005, "b"), (328, 0.092, 0.004, "p"),
        (30, 0.047, 0.013, "c"), (88, 0.048, 0.016, "p"), (150, 0.046, 0.015, "b"), (204, 0.050, 0.013, "c"), (262, 0.047, 0.017, "p"), (322, 0.049, 0.016, "b"),
        (120, 0.004, 0.029, "p"), (300, 0.026, 0.028, "b"),
    ):
        it.append((a + r.uniform(-5, 5), q, z, kind))
    for a, q, z, kind in it:
        with k.at(q * COS(a), q * SIN(a), Z + z, rz=r.uniform(0, 360)):
            with k.at(0, 0, 0, rx=r.uniform(-16, 16), ry=r.uniform(-16, 16)):
                f = bumps(r, 0.10, 2.4)
                if kind == "p":
                    blob(k, (r.uniform(0.027, 0.032), r.uniform(0.024, 0.027), 0.022), P("potato"), 10, 6, f, 118, 0.72, 0, 50, box=0.074)
                elif kind == "b":
                    blob(k, (r.uniform(0.027, 0.032), r.uniform(0.020, 0.024), 0.019), P("beef"), 10, 6, bumps(r, 0.16, 3.4), 118, 0.62, 0, 45, box=0.074)
                else:  # 滚刀胡萝卜
                    with k.at(0, 0, 0, ry=r.uniform(24, 50)):
                        k.lathe(0, 0, -0.022, [(0.0200, 0), (0.0208, 0.004), (0.0186, 0.034), (0.0166, 0.0365)], "orange", 11, cap=(False, False), on=[None, None, C("amber")])
                        k.decal("t", 0, 0, 0.0145, 0.0332, 0.0332, P("carrot"), poly=circle(0.5, 11, a0=-90))
    for i in range(16):
        a, q = r.uniform(0, 360), 0.095 * math.sqrt(r.random())
        x, y = q * COS(a), q * SIN(a)
        drop(k, x, y, lambda z: ring_cut(k, x, y, z - 0.0014, r.uniform(0.0044, 0.0060), 0.0044, r.uniform(-22, 22), r.uniform(-22, 22)))


# ---------------------------------------------------------------- 拍黄瓜和毛豆
def cuke(k, L_, R, arc):
    """拍开的一段黄瓜：一面是带刺的皮，另一面是裂开的瓤。沿 x，皮朝上。"""
    r = k.rng
    ns, na = 3, 6
    V, F = [], []
    ph, u0 = r.uniform(0, 360), r.uniform(0, 0.38)
    for i in range(ns + 1):
        t = i / ns
        x = (t - 0.5) * L_
        q = R * (0.93 + 0.07 * math.sin(math.pi * t)) * r.uniform(0.98, 1.02)
        for j in range(na + 1):
            a = 90 - arc / 2 + arc * j / na
            V.append((x, q * COS(a), q * SIN(a) - R * 0.35))
        for u in (0.34, -0.34):  # 瓤面往里凹、不平
            V.append((x, -u * R * 1.6 * SIN(arc / 2) + 0, -R * 0.35 + R * r.uniform(-0.16, 0.16) + R * 0.30 * COS(arc / 2)))
    w = na + 3
    for i in (0, ns):  # 两头是斜着断开的，茬口有点毛
        b = ph + 100 * i
        for c in range(i * w, i * w + w):
            x, y, z = V[c]
            V[c] = (x + 0.34 * (y * COS(b) + z * SIN(b)) + R * r.uniform(-0.05, 0.05), y, z)
    fl = [i * w + j for i in range(ns + 1) for j in (0, w - 1, w - 2, na)]  # 瓤面：摊平了贴，拍歪的地方也不拉长
    q4 = [(4 * i + j, 4 * i + j + 1, 4 * i + j + 5, 4 * i + j + 4) for i in range(ns) for j in range(3)]
    uv = np.array(rigid([V[c] for c in fl], q4, [(V[c][0] * 1450, j % 4 * 20) for j, c in enumerate(fl)], 1450, 40))
    uv = np.clip((uv - (uv.min(0) + uv.max(0)) / 2) / (96, 64) + 0.5, 0, 1)
    fst = {c: tuple(p) for c, p in zip(fl, uv)}
    for i in range(ns):
        for j in range(w):
            a, b = i * w + j, i * w + (j + 1) % w
            q = [a, a + w, b + w, b]
            skn = j < na
            if skn:
                v0, v1 = j / na, (j + 1) / na
            else:
                F.append((q[::-1], P("cuke_flesh", (min(u0, 0.25), 0, min(u0, 0.25) + 0.75, 1)), [fst[c] for c in q[::-1]], (1, 1), False))
                continue
            st = [(min(1, max(0, V[c][0] / L_ + 0.5)), g_) for c, g_ in zip((a, a + w, b + w, b), (v0, v0, v1, v1))]
            F.append((q[::-1], P("cuke_skin", (u0, 0, u0 + 0.52, 1)), st[::-1], (1, 1), False))
    for e in (0, 1):
        idx = [e * ns * w + j for j in range(w)]
        idx = idx if e else idx[::-1]
        Q = np.array([V[q] for q in idx])
        Q = Q - Q.mean(0)
        ax = np.linalg.svd(Q)[2][:2]  # 断面是斜的，顺着它自己的平面贴
        F.append((idx, P("cuke_flesh", (0.2, 0.1, 0.6, 0.9)), [tuple(np.clip(p / R * 0.42 + 0.5, 0, 1)) for p in Q @ ax.T], (1, 1), False))
    k.emit(V, F, sm=42)


def pod(k, L_, W, bend):
    """一只毛豆：三粒豆子把豆荚撑出三个包。"""
    n, m = 6, 10
    V, st = [], []
    for i in range(m):
        t = i / (m - 1)
        env = max(0.10, math.sin(math.pi * min(1, max(0, t * 0.94 + 0.03))) ** 0.55)
        b = 0.80 + 0.20 * math.cos((t - 0.22) / 0.28 * TAU)
        w, h = W * env * (0.5 + 0.5 * b), W * 0.74 * env * b
        x, y = (t - 0.5) * L_, bend * (1 - (2 * t - 1) ** 2)
        for j in range(n):
            a = 360 * j / n
            V.append((x, y + w * COS(a), h * SIN(a)))
            st.append((t, j / n))
    F = []
    sk = P("pod")
    for i in range(m - 1):
        for j in range(n):
            q = [i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j]
            uv = [(i / (m - 1), 1 - j / n), (i / (m - 1), 1 - (j + 1) / n), ((i + 1) / (m - 1), 1 - (j + 1) / n), ((i + 1) / (m - 1), 1 - j / n)]
            F.append((q, sk, uv, (1, 1), False))
    F.append((list(range(n))[::-1], C("leaf_d"), None, (1, 1), False))
    F.append((list(range((m - 1) * n, m * n)), C("leaf_d"), None, (1, 1), False))
    k.emit(V, F, sm=70)


@prop("dish_greens", "拍黄瓜和毛豆", (None, None, None), "mid", "none", far=False)
def _(k):
    k.aod = 0.07
    r = k.rng
    dish(k, 0.145, 0.025, P("pl_brush"), "cream", 28)
    base = len(k.buf.F)

    def lay(x, y, rz, rx, ry, fn, sink):
        """放一块，让它自己歪到躺得住。"""

        def one():
            with k.at(x, y, 0, rz=rz):
                with k.at(0, 0, 0, rx=rx, ry=ry):
                    fn()

        settle(k, one, base, sink, tilt=24)

    # 左半盘：黄瓜，先铺底再往上摞
    for n, (x, y, rz, rx) in enumerate((
        (-0.090, -0.018, 74, -22), (-0.086, 0.038, 116, 20), (-0.054, -0.064, 24, -22), (-0.040, 0.076, -20, 24),
        (-0.046, -0.020, 12, 164), (-0.012, -0.046, 96, 16), (-0.046, 0.026, 40, 166), (-0.010, 0.012, 100, 18),
        (-0.070, 0.008, 60, 20), (-0.036, -0.044, -30, 156), (-0.050, 0.052, 10, -22), (-0.026, 0.002, 78, 22),
        (-0.050, -0.012, -16, -16), (-0.040, 0.026, 42, 10),
    )):
        lay(x, y, rz + r.uniform(-8, 8), rx, 0, lambda: cuke(k, r.uniform(0.044, 0.054), r.uniform(0.0165, 0.0185), r.uniform(150, 176)), None if n < 8 else 0.0060)
    # 右半盘：毛豆
    for n, (x, y, rz, rx) in enumerate((
        (0.088, -0.034, 28, 12), (0.100, 0.012, 70, -10), (0.078, 0.052, 104, 0), (0.046, -0.064, -14, 0), (0.030, 0.072, 168, 6),
        (0.062, -0.024, 100, 0), (0.068, 0.020, 48, 8), (0.024, -0.030, 66, 0), (0.030, 0.030, 112, 0), (0.012, 0.002, 94, 0),
        (0.074, -0.004, 18, 0), (0.044, -0.040, -30, 0), (0.052, 0.044, 4, 0), (0.036, 0.000, 84, 0), (0.056, 0.004, 130, 0),
    )):
        lay(x, y, rz + r.uniform(-9, 9), rx, 0, lambda: pod(k, r.uniform(0.064, 0.076), r.uniform(0.0098, 0.0112), r.uniform(0.004, 0.010) * r.choice((-1, 1))), None if n < 10 else 0.0040)
    for i in range(9):  # 蒜末、辣椒圈
        a, q = r.uniform(100, 260), 0.092 * math.sqrt(r.uniform(0.05, 1))
        x, y = -0.030 + q * 0.72 * COS(a), q * 0.72 * SIN(a)
        if i % 3 == 0:
            drop(k, x, y, lambda z: ring_cut(k, x, y, z - 0.0010, 0.0050, 0.0030, r.uniform(-20, 20), r.uniform(-20, 20), "red"))
        else:
            drop(k, x, y, lambda z: chip(k, x, y, z))


def chip(k, x, y, z):
    with k.at(x, y, z - 0.0008, rz=k.rng.uniform(0, 90), rx=k.rng.uniform(-18, 18)):
        s = k.rng.uniform(0.0045, 0.0066)
        k.box(0, 0, 0, s, s * 0.8, 0.0032, "milk", 0, "b")


# ---------------------------------------------------------------- 炸鸡块
@prop("dish_fried", "炸鸡块", (None, None, None), "mid", "none", far=False)
def _(k):
    k.aod = 0.09
    r = k.rng
    R = 0.145
    top = dish(k, R, 0.024, P("pl_navy"), "blue", 30)
    for w, rz, up, dy in ((0.232, 9, 0.0022, 0.004), (0.226, 52, 0.0046, -0.002)):  # 两张吸油纸错开叠着，角翘在盘沿外面
        ph = r.uniform(0, 360)

        def f(u, v):
            x, y = (u - 0.5) * w, (v - 0.5) * w
            q = math.hypot(x, y)
            e = max(0, q / (0.62 * w) - 0.45)
            return x, y, top(min(q, R)) + up + 0.030 * e * e + 0.0045 * e * SIN(5 * math.degrees(math.atan2(y, x)) + ph) + 0.10 * max(0, q - R)

        with k.at(0, dy, 0, rz=rz):
            k.grid(f, 6, 6, P("oil_paper"), 0.0010, "paper")
    wrap = len(k.buf.F)
    L_ = [(a, 0.076, 0.041, 0) for a in range(12, 372, 52)] + [(0, 0.004, 0.044, 0)]
    L_ += [(a, 0.046, 0.076, 1) for a in (40, 112, 184, 256, 328)] + [(70, 0.020, 0.106, 2), (250, 0.022, 0.104, 2)]
    for i, (a, q, z, lv) in enumerate(L_):
        a += r.uniform(-8, 8)
        q *= r.uniform(0.95, 1.06)
        g, s = bumps(r, 0.20, 2.6), knobs(r, 0.24, 18, 0.40)
        s0 = r.uniform(0.94, 1.06)
        u, v = r.uniform(0, 0.45), r.uniform(0, 0.45)
        with k.at(q * COS(a), q * SIN(a), z + r.uniform(-0.002, 0.002), rz=r.uniform(0, 360)):
            with k.at(0, 0, 0, rx=r.uniform(-14, 14), ry=r.uniform(-14, 14)):
                blob(k, (0.035 * s0, 0.028 * s0, 0.0245 * s0), P("karaage", (u, v, u + 0.52, v + 0.52)), 12, 7, lambda d: g(d) * s(d), 140, 0.90, 0, 52, box=0.092)
    # 柠檬片，圆边朝上靠着炸鸡，切面朝外朝上：从盘沿往里推，推到碰着鸡块为止
    hen, a = tree(k, wrap), -114
    for q in range(125, 70, -1):
        B = k.buf
        v0, f0 = len(B.V), len(B.F)

        def one():
            with k.at(q / 1000 * COS(a), q / 1000 * SIN(a), 0, rz=a + 90):
                with k.at(0, 0, 0, rx=-38):
                    half(k, 0.0235)

        settle(k, one, wrap, None, 0.0002)
        if tree(k, f0).overlap(hen):
            break
        if q > 71:
            keep = B.V[v0:], B.F[f0:]
            del B.V[v0:], B.F[f0:]
    B.V[v0:], B.F[f0:] = keep
    # 两把公筷，斜插在山上
    for x, y, d, c, t in ((-0.018, 0.012, (-0.52, 0.22, 0.86), "wood_l", "red"), (0.024, 0.022, (0.58, 0.34, 0.80), "iron", "gold")):
        d = Vector(d).normalized()
        s = d.cross(Vector((0, 0, 1))).normalized()
        for e in (-1, 1):
            p = Vector((x, y, 0.094)) + s * e * 0.0042
            sticks(k, p, d + s * e * 0.022, 0.215, c, t, (0.0022, 0.0040), 5)


def half(k, r):
    """半片柠檬：切面朝前后，直边落在 z=0，皮朝上。"""
    n = 8
    a = [180 * i / n for i in range(n + 1)]
    w = 0.0065
    F_ = [(r * COS(t), -w, r * SIN(t) * 0.92) for t in a]
    B = [(r * COS(t), w, r * SIN(t) * 0.92) for t in a]
    st = [(0.5 + 0.47 * COS(t), 0.5 + 0.47 * SIN(t)) for t in a]
    m = n + 1
    F = [(list(range(m)), P("lemon"), st, (1, 1), False), (list(range(m, 2 * m))[::-1], P("lemon"), st[::-1], (1, 1), False)]
    F += [([i + 1, i, m + i, m + i + 1], C("yellow"), None, (0.02, 0.02), False) for i in range(n)]
    F.append(([0, n, m + n, m], C("lemon"), None, (0.02, 0.02), False))
    k.emit(F_ + B, F, sm=50)


# ---------------------------------------------------------------- 红绒布上的五十枚镜原币
@prop("coin_cloth", "红绒布上的镜原币", (0.98, 0.34, None), "big", "none", far=False)
def _(k):
    k.aod = 0.03
    r = k.rng
    W, D, nx, ny, t = 0.976, 0.336, 30, 10, 0.0034

    def f(u, v):
        x, y = (u - 0.5) * W, (v - 0.5) * D
        ex, ey = abs(2 * u - 1), abs(2 * v - 1)
        x += 0.0030 * SIN(300 * v + 40) * ex**8
        y += 0.0030 * SIN(700 * u) * ey**6
        e = max(0, (max(1 - (1 - ex) * W / 2 / 0.040, 1 - (1 - ey) * D / 2 / 0.026, 0)))  # 只有边上起一点波
        z = t + 0.0030 * e * (0.5 + 0.5 * SIN(1500 * u + 260 * v)) * (0.35 + 0.65 * e)
        return x, y, z

    V, F, m = [], [], nx + 1
    for j in range(ny + 1):
        V += [f(i / nx, j / ny) for i in range(m)]
    st = lambda q: ((q % m) / nx, (q // m) / ny)
    for j in range(ny):
        for i in range(nx):
            q = [j * m + i, j * m + i + 1, (j + 1) * m + i + 1, (j + 1) * m + i]
            F.append((q, P("velvet"), [st(p) for p in q], (1, 1), False))
    rim = [i for i in range(nx)] + [j * m + nx for j in range(ny)] + [ny * m + i for i in range(nx, 0, -1)] + [j * m for j in range(ny, 0, -1)]
    o = len(V)
    V += [(V[q][0], V[q][1], 0) for q in rim]
    for i in range(len(rim)):
        j = (i + 1) % len(rim)
        F.append(([o + i, o + j, rim[j], rim[i]], C("red_d"), None, (0.01, 0.01), False))
    F.append(([o + i for i in range(len(rim))][::-1], C("red_d"), None, (1, 1), False))
    k.emit(V, F, sm=60)
    R, n = 0.0182, 17
    for row, cnt in enumerate((17, 17, 16)):
        y0 = 0.090 - 0.090 * row
        for i in range(cnt):
            x = (i - (cnt - 1) / 2) * 0.0530 + r.uniform(-0.0028, 0.0028)
            y = y0 + r.uniform(-0.0042, 0.0042)
            with k.at(x, y, t, rz=r.uniform(-16, 16)):
                k.lathe(0, 0, 0, [(R, 0.0001), (R, 0.0022), (R - 0.0010, 0.0030), (R - 0.0028, 0.0024)], "steel", n, cap=(False, False), on=[C("steel_d"), C("white"), C("steel")], sm=30)
                with k.lit(0.92):
                    k.decal("t", 0, 0, 0.0024, 2 * (R - 0.0028), 2 * (R - 0.0028), P("coin"), poly=circle(0.5, n, a0=-90))
