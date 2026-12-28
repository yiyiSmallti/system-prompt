"""神社长桌饭的大锅、法棍筐、关东煮、玉米、麦茶壶和拖鞋。约定同 props_a、props_e，印刷面在 atlas_h。"""

import math
import numpy as np
from mathutils import Vector
import atlas_h
from kit import C, P, S, T, circle, rect, rrect
from props_a import prop
from kit import G, TREAT, Skin
from paint import spline

SIN, COS = (lambda a: math.sin(math.radians(a))), (lambda a: math.cos(math.radians(a)))
TL = lambda n: Skin(TREAT, "tile", n, None)  # 图集 H 里按真实尺寸取一块的料：魔芋、豆腐、不锈钢


# ---------------------------------------------------------------- 小工具
def loft(k, R, sk, uv, ring=True, sm=50, cap=None, alt=None, ao=None):
    """一圈圈点（从上往下看逆时针）往上叠成的面，法线朝外。sk(j) 每层的皮肤；uv(j, i, f)：第 j 圈第 i 点、属于第 f 格。
    cap=(皮肤, st 函数)：把最后一圈封上。alt=(m, uv2)：从第 m 层起换一套贴图位置，中间不断开。"""
    n = len(R[0])
    V = [Vector(p) for r in R for p in r]
    F = []
    for j in range(len(R) - 1):
        for f in range(n if ring else n - 1):
            g = (f + 1) % n
            uv_ = alt[1] if alt and j >= alt[0] else uv
            F.append(
                ([j * n + f, j * n + g, (j + 1) * n + g, (j + 1) * n + f], sk(j), [uv_(j, f, f), uv_(j, f + 1, f), uv_(j + 1, f + 1, f), uv_(j + 1, f, f)], (1, 1), False)
            )
    if cap:
        o = (len(R) - 1) * n
        F.append((list(range(o, o + n)), cap[0], [cap[1](V[o + i]) for i in range(n)], (1, 1), False))
    k.emit(V, F, sm=sm, ao=ao)


def sheet(k, A, sk, back, th, st, rim="btlr", sm=80):
    """点阵布面：A[j][i]，法线 = du×dv，背面往里退 th，rim 里的边封口。st(j, i) 给贴图位置。"""
    m, n = len(A), len(A[0])
    A = [[Vector(p) for p in r] for r in A]
    V = [p for r in A for p in r]
    for j in range(m):
        for i in range(n):
            du = A[j][min(n - 1, i + 1)] - A[j][max(0, i - 1)]
            dv = A[min(m - 1, j + 1)][i] - A[max(0, j - 1)][i]
            V.append(A[j][i] - du.cross(dv).normalized() * th)
    o = m * n
    F = []
    for j in range(m - 1):
        for i in range(n - 1):
            q = [(j, i), (j, i + 1), (j + 1, i + 1), (j + 1, i)]
            F.append(([a * n + b for a, b in q], sk, [st(*p) for p in q], (1, 1), False))
            F.append(([o + a * n + b for a, b in q[::-1]], back, [st(*p) for p in q[::-1]], (1, 1), False))
    E = {
        "b": [((0, i), (0, i + 1)) for i in range(n - 1)],
        "r": [((j, n - 1), (j + 1, n - 1)) for j in range(m - 1)],
        "t": [((m - 1, i + 1), (m - 1, i)) for i in range(n - 1)],
        "l": [((j + 1, 0), (j, 0)) for j in range(m - 1)],
    }
    for e in rim:
        for a, b in E[e]:
            p, q = a[0] * n + a[1], b[0] * n + b[1]
            F.append(([o + p, o + q, q, p], sk, [st(*a), st(*b), st(*b), st(*a)], (th, th), True))
    k.emit(V, F, sm=sm)


def dome(k, x, y, z, a, b, c, sk, n=10, m=4, low=95, wob=None, tw=0):
    """半椭球：顶上看是一整张圆图，按离顶的角度均匀铺开，不拉伸。low 是往下盖到多少度。"""
    R = []
    for j in range(m):
        t = low * (1 - j / m)
        r = []
        for i in range(n):
            p = 360 * i / n + tw
            q = 1 + (wob(t, p) if wob else 0)
            r.append((x + a * SIN(t) * COS(p) * q, y + b * SIN(t) * SIN(p) * q, z + c * COS(t) * q))
        R.append(r)
    top = (x, y, z + c)
    V = [Vector(p) for r in R for p in r] + [Vector(top)]
    st = lambda j, i: (0.5 + 0.48 * (1 - j / m) * COS(360 * i / n + tw), 0.5 + 0.48 * (1 - j / m) * SIN(360 * i / n + tw))
    F = []
    for j in range(m - 1):
        for i in range(n):
            g = (i + 1) % n
            F.append(([j * n + i, j * n + g, (j + 1) * n + g, (j + 1) * n + i], sk, [st(j, i), st(j, i + 1), st(j + 1, i + 1), st(j + 1, i)], (1, 1), False))
    o = (m - 1) * n
    for i in range(n):
        F.append(([o + i, o + (i + 1) % n, m * n], sk, [st(m - 1, i), st(m - 1, i + 1), (0.5, 0.5)], (1, 1), False))
    k.emit(V, F, sm=70)


def face(k, pts, sk):
    """一整块多边形，只用颜色带。"""
    k.emit(pts, [(list(range(len(pts))), C(sk), None, (0.1, 0.1), False)])


def strap(k, pts, w, t, sk):
    """扁带子，在 xz 面里弯，宽度沿 y：宽面铺贴图，窄边只取一条。"""
    p = [Vector(q) for q in pts]
    R_, ln = [], [0.0]
    for i, q in enumerate(p):
        d = (p[min(i + 1, len(p) - 1)] - p[max(i - 1, 0)]).normalized()
        o = Vector((-d.z, 0, d.x)) * (t / 2)
        h = Vector((0, w / 2, 0))
        R_.append([q - h - o, q + h - o, q + h + o, q - h + o])
        ln.append(ln[-1] + (p[i + 1] - q).length if i + 1 < len(p) else 0)
    V = [v for r in R_ for v in r]
    F = []
    for i in range(len(p) - 1):
        a, b = ln[i] / max(0.060, ln[-1]), ln[i + 1] / max(0.060, ln[-1])
        for f, u in enumerate((w / 0.055, 0.03, w / 0.055, 0.03)):
            g = (f + 1) % 4
            F.append(([4 * i + f, 4 * i + g, 4 * i + 4 + g, 4 * i + 4 + f], sk, [(0.2, a), (0.2 + u, a), (0.2 + u, b), (0.2, b)], (1, 1), False))
    F += [([3, 2, 1, 0], sk, [(0.2, 0), (0.2 + w / 0.055, 0), (0.2 + w / 0.055, 0.05), (0.2, 0.05)], (1, 1), False)]
    n = 4 * len(p) - 4
    F += [([n, n + 1, n + 2, n + 3], sk, [(0.2, 0), (0.2 + w / 0.055, 0), (0.2 + w / 0.055, 0.05), (0.2, 0.05)], (1, 1), False)]
    k.emit(V, F, sm=50)


def around(r, z, n, a0=0):
    """一圈点：从正面 -y 起往右转，和 kit.lathe 同向。"""
    return [(r * SIN(a0 + 360 * i / n), -r * COS(a0 + 360 * i / n), z) for i in range(n)]


def plan(R, x=0, y=0):
    """圆盘俯视贴图。"""
    return lambda p: (0.5 + (p[0] - x) / (2 * R), 0.5 + (p[1] - y) / (2 * R))


# ---------------------------------------------------------------- 一大锅热汤菜
# 磕出来的凹，只在模型上：(朝向，0 是正面、往右为正, 高, 深, 半宽角, 半高)，大小高低都不一样，正面只有一处
DENT = [(-17, 0.214, 0.029, 8.5, 0.043), (117, 0.128, 0.014, 6.0, 0.030), (171, 0.256, 0.020, 7.5, 0.040), (256, 0.168, 0.011, 5.0, 0.026)]
SOUP = 0.338


def pot_wall(k):
    """锅身：角度和高度在磕凹的地方加密，凹进去的一块才看得出来。四分之一圈重复一次外壁贴图。"""
    A = {q * 90 for q in range(5)} | {i * 18 for i in range(20)}
    for a, _, _, w, _ in DENT:  # 先腾开，再按凹的宽度插几列
        A = {q for q in A if q % 90 == 0 or abs((q - a + 180) % 360 - 180) > w * 2.0}
        A |= {(a + d * w) % 360 for d in (-1.7, -0.8, 0, 0.8, 1.7)}
    A = sorted(A)
    flip = lambda a, q: (a / 90 - q) if q % 2 == 0 else 1 - (a / 90 - q)
    prof = [(0.462, 0), (0.484, 0.010), (0.4935, 0.030), (0.4950, 0.090), (0.4963, 0.128), (0.4967, 0.160), (0.4971, 0.190), (0.4974, 0.214), (0.4977, 0.240), (0.4982, 0.274), (0.5000, 0.386)]
    ln = [0.0]
    for a, b in zip(prof, prof[1:]):
        ln.append(ln[-1] + math.dist(a, b))

    def shade(p):  # 凹里朝下的上半坡压暗一点，朝天的下半坡提亮一点，边缘自然淡开
        a, v = math.degrees(math.atan2(p.x, -p.y)), 0.93 - 0.18 * math.exp(-p.z / 0.025)
        for a0, z0, dp, wa, wz in DENT:
            d = (a - a0 + 180) % 360 - 180
            v -= 5.0 * dp * math.exp(-((d / wa / 1.35) ** 2) - ((p.z - z0 - 0.55 * wz) / (0.70 * wz)) ** 2)
            v += 3.0 * dp * math.exp(-((d / wa / 1.1) ** 2) - ((p.z - z0 + 0.65 * wz) / (0.60 * wz)) ** 2)
        return v

    R = []
    for r, z in prof:
        ring = []
        for a in A[:-1]:
            q = r
            for a0, z0, dp, wa, wz in DENT:
                d = (a - a0 + 180) % 360 - 180
                q -= dp * math.exp(-((d / wa) ** 2) - ((z - z0) / wz) ** 2)
            ring.append((q * SIN(a), -q * COS(a), z))
        R.append(ring)
    loft(k, R, lambda j: P("al_wall"), lambda j, i, f: (flip(A[i], A[f] // 90), ln[j] / ln[-1]), sm=60, ao=shade)


def spots(k, kinds, R):
    """往汤里摆料：先乱撒，再互相推开，摊匀了为止。返回 [(种类, x, y, 半径)]。"""
    q = [[nm, *(R * 0.9 * math.sqrt(k.rng.random()) * f(a) for f in (COS, SIN)), r] for nm, r, n in kinds for _ in range(n) for a in (k.rng.uniform(0, 360),)]
    for step in range(260):
        for i, a in enumerate(q):
            for b in q[:i]:
                dx, dy = b[1] - a[1], b[2] - a[2]
                d = math.hypot(dx, dy) + 1e-6
                over = (a[3] + b[3]) * 1.12 - d
                if over > 0:
                    w = over / d * 0.25
                    a[1], a[2], b[1], b[2] = a[1] - dx * w, a[2] - dy * w, b[1] + dx * w, b[2] + dy * w
            d = math.hypot(a[1], a[2])
            if d > R - a[3]:
                a[1], a[2] = a[1] * (R - a[3]) / d, a[2] * (R - a[3]) / d
    return [tuple(a) for a in q]


PETAL = [(0.0405 * (1 + 0.21 * COS(5 * a)) * SIN(a), 0.0405 * (1 + 0.21 * COS(5 * a)) * COS(a)) for a in range(0, 360, 24)]


@prop("pot_huge", "一大锅热汤菜", (1.20, 1.02, 0.40), "big")
def _(k):
    k.aod = 0.16
    ST = C("steel")
    if k.far:
        prof = [(0.480, 0), (0.500, 0.392)]
        loft(k, [around(r, z, 16) for r, z in prof], lambda j: P("al_wall"), lambda j, i, f: ((i - f // 4 * 4) / 4, j))
        loft(k, [around(0.500, 0.392, 16), around(0.480, 0.392, 16), around(0.478, 0.336, 16)], lambda j: C("white") if j == 0 else ST, lambda j, i, f: (i % 2, j / 2))
        k.decal("t", 0, 0, SOUP, 0.974, 0.974, P("soup"), poly=circle(0.5, 14), f=2)
        for x, y, w, s in ((-0.2, -0.15, 0.10, "milk"), (0.1, -0.25, 0.09, "orange"), (0.24, 0.02, 0.10, "milk"), (-0.05, 0.08, 0.09, "rice"), (-0.27, 0.16, 0.08, "orange"), (0.12, 0.26, 0.10, "milk")):
            with k.at(x, y, SOUP - 0.01, rz=x * 200):
                k.box(0, 0, 0, w, w, 0.032, s, 0, "b", f=2)
    else:
        pot_wall(k)
        N = 36
        loft(k, [around(r, z, N) for r, z in ((0.4965, 0.386), (0.4860, SOUP - 0.012))], lambda j: C("grey_l"), lambda j, i, f: ((i - f), j))
        with k.lit(0.86):
            k.decal("t", 0, 0, SOUP, 0.980, 0.980, P("soup"), poly=circle(0.5, N, a0=-90))
        k.ring(0, 0, 0.3850, 0.5000, 0.0095, ST, 36, 5)
        k.decal("b", 0, 0, 0, 0.924, 0.924, "steel_d", poly=circle(0.5, 24))
    for s in (-1, 1):  # 两只大把手，铆在锅壁上
        with k.at(0, 0, 0, mx=s < 0):
            path = [(0.488, -0.092, 0.290), (0.545, -0.088, 0.294), (0.580, -0.068, 0.297), (0.589, -0.035, 0.298)]
            path += [(x, -y, z) for x, y, z in path[::-1]]
            k.tube(path, 0.011, ST, 6, f=1, fn=3, tol=0.012)
            for t in (-1, 1):
                with k.at(rz=t * 10.7):
                    k.box(0.4985, 0, 0.262, 0.010, 0.050, 0.060, "steel_d", 0.004, "l")
                    [k.bolt("r", 0.5030, q * 0.0165, 0.292 + q * 0.018, 0.0055, "white", 0.004) for q in (-1, 1)]
    if not k.far:
        kinds = (("daikon", 0.060, 11), ("half", 0.046, 6), ("tofu", 0.044, 13), ("konjac", 0.044, 11), ("carrot", 0.042, 14))
        put = spots(k, kinds, 0.480)
        u = lambda q: k.rng.uniform(-q, q)
        lift = lambda x, y: SOUP + 0.012 * max(0, 1 - math.hypot(x, y) / 0.42)  # 中间堆得高一点
        for nm, x, y, _ in put:
            with k.at(x, y, lift(x, y), rx=u(12), ry=u(12), rz=k.rng.uniform(0, 360)):
                if nm == "daikon":
                    k.ext(circle(0.060, 14), -0.026, 0.016, "cream", 0.0050, on={"t": P("daikon")}, skip="b")
                elif nm == "half":
                    k.ext([(0.060 * COS(a), 0.060 * SIN(a) - 0.024) for a in range(0, 181, 30)], -0.026, 0.015, "cream", 0.0045, on={"t": P("daikon", (0, 0.5, 1, 1))}, skip="b")
                elif nm == "carrot":
                    k.ext(PETAL, -0.022, 0.015, "orange", 0, on={"t": P("carrot")}, skip="b")
                elif nm == "konjac":
                    k.ext([(-0.044, -0.030), (0.044, -0.030), (0.049, -0.021), (0.006, 0.044), (-0.006, 0.044), (-0.049, -0.021)], -0.024, 0.016, TL("konjac"), 0.0050, skip="b")
                else:
                    k.box(0, 0, -0.028, 0.070, 0.062, 0.047, TL("tofu"), 0.0050, "b")

        def bit(x, y, z):  # 一圈葱花
            r = k.rng.uniform(0.0095, 0.0125)
            with k.at(x, y, z, rx=u(12), ry=u(12), rz=u(60)):
                k.lathe(0, 0, 0, [(r, -0.0020), (r, 0.0060), (r * 0.46, 0.0050)], "leaf_l", 6, cap=(False, False), on=[C("leaf"), C("leaf_l")])
                k.decal("t", 0, 0, 0.0050, r * 0.92, r * 0.92, "leaf_d", poly=circle(0.5, 6, a0=-90))

        n = 0
        while n < 13:  # 浮在汤上的
            a, d = k.rng.uniform(0, 360), 0.465 * math.sqrt(k.rng.random())
            x, y = d * COS(a), d * SIN(a)
            if all(math.hypot(x - p, y - q) > r * 0.92 + 0.012 for _, p, q, r in put):
                bit(x, y, SOUP - 0.0010)
                n += 1
        for i, (nm, x, y, r) in enumerate(put):  # 落在菜上的
            if i % 5 == 1 and nm != "carrot":
                a = k.rng.uniform(0, 360)
                bit(x + 0.014 * COS(a), y + 0.014 * SIN(a), lift(x, y) + (0.0160 if nm != "tofu" else 0.0190) - 0.0005)
    # 长柄汤勺：钩在锅沿上，整把挂在外面
    with k.at(rz=43):
        k.bar([(0, -0.4860, 0.374), (0, -0.4870, 0.392), (0, -0.4960, 0.3985), (0, -0.5080, 0.3985), (0, -0.5175, 0.390), (0, -0.5190, 0.340), (0, -0.5190, 0.066)], 0.014, 0.0040, ST, f=1, tol=0.010)
        k.rbox(0, -0.5190, 0.205, 0.024, 0.017, 0.150, T("t_wood_l"), 0.008, 2, 0.003)
        [k.bolt("f", 0, -0.5275, z, 0.0040, "brass", 0.0012) for z in (0.228, 0.332)]
        with k.at(0, -0.5660, 0.012, rx=5):
            q = lambda r, a: (r * SIN(a), 0.056 - r * COS(a))
            k.lathe(
                0,
                0,
                0,
                [(0.012, 0.0006)] + [q(0.055, a) for a in (30, 50, 70, 90)] + [(0.0565, 0.0585)] + [q(0.0515, a) for a in (90, 68, 45, 20)] + [(0, 0.0045)],
                ST,
                14,
                cap=(True, False),
                on=[None] * 4 + [C("white"), C("white")],
                f=1,
                fn=5,
                tol=0.012,
            )
    k.hook(0, 0, SOUP + 0.07)


# ---------------------------------------------------------------- 一筐法棍
def even(poly, n):
    """把一圈折线重新取成等距的 n 个点，从正面中间起逆时针。"""
    q = [Vector((*p, 0)) for p in poly]
    s = min(range(len(q)), key=lambda i: (round(q[i].y, 4), abs(q[i].x)))
    q = q[s:] + q[:s]
    q = [Vector((0, q[0].y, 0))] + ([p for p in q if not (p.y == q[0].y and abs(p.x) < 1e-6)] if q[0].x > 0 else q[1:] + q[:1])
    q.append(q[0])
    ln = [0.0]
    for a, b in zip(q, q[1:]):
        ln.append(ln[-1] + (b - a).length)
    out = []
    for i in range(n):
        d = ln[-1] * i / n
        j = max(p for p in range(len(q) - 1) if ln[p] <= d + 1e-9)
        out.append(q[j].lerp(q[j + 1], (d - ln[j]) / max(ln[j + 1] - ln[j], 1e-9)))
    return out


def oval(t, n, grow=0.0):
    return even(rrect(0.390 + 0.052 * t + grow, 0.292 + 0.050 * t + grow, 0.120, 6), n)


def loaf(k, L_, turn, broken=False, r=0.036):
    """一根法棍，从筐里往上长；turn 是刀口朝哪边。broken：掰断的，断面毛毛的露着白瓤。"""
    n = 9
    if k.far:
        n, T_ = 4, [(0, 1), (0.8, 1.0), (1, 0.25)]
    elif broken:
        T_ = [(0, 1), (0.30, 1.03), (0.66, 1.03), (1, 1.0)]
    else:
        T_ = [(0, 1), (0.36, 1.03), (0.72, 1.0), (0.88, 0.86), (0.955, 0.64), (0.99, 0.34), (1, 0.12)]
    v0, v1 = 1 - L_ / 0.80, 1.0
    if broken:
        v0, v1 = 0.12, 0.12 + L_ / 0.80
    R = []
    for j, (t, q) in enumerate(T_):
        ring = []
        for i in range(n):
            a = 360 * i / n
            w = r * q * (1 + 0.035 * math.cos(math.radians(a * 2)) + (0.030 * math.sin(j * 2.6 + i * 1.7) if not k.far else 0))
            z = L_ * t + (0.008 * math.sin(i * 2.4 + 1) + 0.006 * math.cos(i * 4.1) if broken and j == len(T_) - 1 else 0)
            ring.append((w * SIN(a), -w * COS(a) * 0.94, z))
        R.append(ring)
    ln = [0.0]  # 竖着按面上的长度走，尖头那几圈不会被拉长
    for a, b in zip(T_, T_[1:]):
        ln.append(ln[-1] + math.hypot((b[0] - a[0]) * L_, (b[1] - a[1]) * r))
    uv = lambda j, i, f: (0.5 + (i / n - 0.5) * (1 if j < 4 else 0.86), v0 + (v1 - v0) * ln[j] / ln[-1] * 0.992)
    with k.at(rz=turn + 180):
        if not broken:
            c = 5 if not k.far else len(R)  # 最后三圈是尖头，换成从顶上看的一张，接口同色
            q = lambda j: 0.49 * ((ln[-1] + 0.004 - ln[j]) / 0.041) ** 1.2
            tip = lambda j, i, f: (0.5 + q(j) * SIN(360 * i / n), 0.5 - q(j) * COS(360 * i / n))
            loft(k, R, lambda j: P("baguette") if j < c - 1 else P("heel"), uv, sm=60, cap=(P("heel"), lambda p: (0.5 + p.x / 0.14, 0.5 + p.y / 0.14)), alt=(c - 1, tip))
            return
        loft(k, R, lambda j: P("baguette"), uv, sm=60)
        m = 6 if not k.far else 0
        V = [Vector(p) for p in R[-1]]
        F = []
        st = plan(0.041)
        if m:  # 瓤：一圈往里收，再鼓起几个疙瘩
            V += [Vector((p[0] * 0.66, p[1] * 0.66, L_ + 0.006 * math.sin(i * 1.9 + 2) + 0.015)) for i, p in enumerate(R[-1])] + [Vector((0.003, -0.002, L_ + 0.023))]
            for i in range(n):
                g = (i + 1) % n
                F.append(([i, g, n + g, n + i], P("crumb"), [st(V[q]) for q in (i, g, n + g, n + i)], (1, 1), False))
                F.append(([n + i, n + g, 2 * n], P("crumb"), [st(V[q]) for q in (n + i, n + g, 2 * n)], (1, 1), False))
        else:
            F.append((list(range(n)), P("crumb"), [st(p) for p in V], (1, 1), False))
        k.emit(V, F, sm=35)


@prop("basket_bread", "一筐法棍", (0.46, 0.36, 0.85), "big")
def _(k):
    k.aod = 0.16
    H = 0.290
    N, M = (40, 8) if not k.far else (10, 1)
    # 筐身：一上一下鼓出来，和贴图里的藤条对齐（每十列重复一次）
    R = []
    for j in range(M + 1):
        r = oval(j / M, N)
        ring = []
        for i, p in enumerate(r):
            a, b = r[i - 1], r[(i + 1) % N]
            nn = Vector((b.y - a.y, a.x - b.x, 0)).normalized()
            d = 0.0026 * (1 if (i + j) % 2 else -1) if not k.far and 0 < j < M else 0
            ring.append((p.x + nn.x * d, p.y + nn.y * d, H * j / M))
        R.append(ring)
    loft(k, R, lambda j: P("wicker"), lambda j, i, f: ((i - f // 10 * 10) / 10 if not k.far else (i - f // 3 * 3) / 3, j / M), sm=70)
    n = 24 if not k.far else 10
    lo, hi = [[(p.x, p.y, z) for p in oval(t, n, -0.016)] for t, z in ((0.40, 0.120), (1, H))]
    loft(k, [hi, lo], lambda j: C("kraft_d"), lambda j, i, f: (i - f, 1 - j), sm=70)
    face(k, lo, "cocoa")
    if k.far:
        loft(k, [[(p.x, p.y, H) for p in oval(1, n, 0.008)], hi], lambda j: C("straw"), lambda j, i, f: (i - f, j))
    else:
        face(k, [(p.x, p.y, 0) for p in oval(0, 20)][::-1], "wood_d")
        path = even(rrect(0.438, 0.338, 0.118, 6), 54)
        for s in (0, 1):  # 筐沿：两股藤拧在一起
            q = []
            for i, p in enumerate(path):
                a, b = path[i - 1], path[(i + 1) % 54]
                nn = Vector((b.y - a.y, a.x - b.x, 0)).normalized()
                t = 360 * i * 13 / 54 + 180 * s
                q.append(p + nn * 0.0052 * COS(t) + Vector((0, 0, H + 0.0052 * SIN(t))))
            k.tube(q, 0.0073, ("straw", "kraft")[s], 5, closed=True)
        base = even(rrect(0.402, 0.304, 0.118, 6), 32)
        k.tube([p + Vector((0, 0, 0.0085)) for p in base], 0.0085, "kraft", 5, closed=True)
        for s in (-1, 1):  # 两头的提手
            with k.at(0, 0, 0, mx=s < 0):
                pts = [(0.206 + 0.006 * SIN(a), -0.070 * COS(a), H - 0.012 + 0.074 * SIN(a) ** 0.8) for a in (0, 14, 36, 62, 90, 118, 144, 166, 180)]
                k.tube(pts, 0.0082, "kraft", 6)
                for i in (3, 4, 5):
                    p, q = Vector(pts[i]), Vector(pts[i + 1])
                    k.tube([p.lerp(q, 0.02), p.lerp(q, 0.55)], 0.0100, "straw", 6)
        # 垫着的红格子布：搭在前沿，一角垂在外面
        A, W = [], 9
        prof = [(-0.128, 0.235), (-0.142, 0.285), (-0.153, 0.3035), (-0.168, 0.3075), (-0.1835, 0.3010), (-0.1905, 0.2820), (-0.1885, 0.250), (-0.1830, 0.216), (-0.1790, 0.186)]
        for j, (y, z) in enumerate(prof[::-1]):
            row = []
            d = max(0, 1 - j / 4)  # 越靠垂下来的一头越尖、褶子越大
            for i in range(W):
                u = i / (W - 1)
                row.append((-0.055 + (u - 0.5) * (0.190 - 0.075 * d * d), y - d * (0.0035 + 0.0045 * SIN(u * 720 + 40)), z + d * 0.075 * abs(2 * u - 1) ** 1.3))
            A.append(row)
        row_z = [z for _, z in prof[::-1]]
        ln = [0.0]
        for a, b in zip(prof[::-1], prof[-2::-1]):
            ln.append(ln[-1] + math.dist(a, b))
        sheet(k, A, P("check"), P("check"), 0.0022, lambda j, i: (min(1, max(0, 0.5 + (A[j][i][0] + 0.055) / 0.27)), min(1, (ln[j] + A[j][i][2] - row_z[j]) / 0.27)), rim="blr")
    slots = [(-0.126, -0.084, 0.70), (-0.042, -0.090, 0.635), (0.044, -0.086, 0.0), (0.128, -0.080, 0.665)]
    slots += [(-0.150, 0.000, 0.665), (-0.076, -0.006, 0.725), (0.000, 0.004, 0.690), (0.076, -0.004, 0.655), (0.150, 0.002, 0.715)]
    slots += [(-0.112, 0.082, 0.660), (-0.030, 0.086, 0.708), (0.054, 0.084, 0.735), (0.130, 0.080, 0.640)]
    for i, (x, y, L_) in enumerate(slots):
        if k.far and i == 6:
            continue
        lean = Vector((x * 0.42, y * 0.44, 0.70))
        with k.at(x, y, 0.112, ry=math.degrees(math.atan2(lean.x, lean.z)), rx=-math.degrees(math.atan2(lean.y, lean.z))):
            turn = 0 if y < -0.03 else 180 if y > 0.03 else (-90 if x < -0.1 else 90 if x > 0.1 else 0)
            turn += k.rng.uniform(-28, 28)
            loaf(k, L_ or 0.420, turn if L_ else 6, not L_)


# ---------------------------------------------------------------- 跑丢的三只拖鞋
FOOT = [(0.000, -0.130), (0.030, -0.124), (0.045, -0.098), (0.049, -0.060), (0.046, -0.015), (0.039, 0.030), (0.0385, 0.075), (0.034, 0.110), (0.018, 0.128)]
FOOT += [(0.000, 0.130), (-0.018, 0.127), (-0.033, 0.108), (-0.0375, 0.072), (-0.036, 0.025), (-0.040, -0.020), (-0.0455, -0.065), (-0.042, -0.102), (-0.026, -0.125)]


def slipper(k, sole, top, bot, h, upper, lining, trim, rise=0.050, long=0.122, puff=0.70):
    """一只拖鞋：鞋头朝 -y。sole 鞋底边的颜色，top / bot 鞋垫和鞋底的印刷面，h 鞋底厚。"""
    out = spline(FOOT, True, 2)
    k.ext(out, 0, h, sole, 0.004, on={"t": P(top) if isinstance(top, str) else top, "b": P(bot) if isinstance(bot, str) else bot}, b0=0)
    dense = spline(FOOT, True, 12)

    def edge(y, s):  # 鞋底轮廓在 y 处的左右边
        q = [a[0] + (b[0] - a[0]) * (y - a[1]) / (b[1] - a[1]) for a, b in zip(dense, dense[1:] + dense[:1]) if (a[1] - y) * (b[1] - y) <= 0 and a[1] != b[1]]
        return max(q) if s > 0 else min(q)

    NU, NV, A, S_ = 10, 6, [], []
    for j in range(NV + 1):
        v = (j / NV) ** 1.25
        y = -0.110 + (long - 0.0175) * v
        a, b = edge(y, -1) - 0.0028, edge(y, 1) + 0.0028
        up = 0.007 + rise * (1 - (1 - v) ** 2.4) ** 0.62
        row = []
        for i in range(NU + 1):
            t = 180 * i / NU
            row.append(Vector(((a + b) / 2 - (b - a) / 2 * (1 if COS(t) > 0 else -1) * abs(COS(t)) ** 0.82, y - 0.0205 * (1 - v) ** 2 * SIN(t) + 0.010 * v * SIN(t), h - 0.006 + up * SIN(t) ** puff)))
        A.append(row)
        ln = [0.0]
        for p, q in zip(row, row[1:]):
            ln.append(ln[-1] + (q - p).length)
        S_.append([q - ln[-1] / 2 for q in ln])
    tl = [[0.0] * (NU + 1)]
    for j in range(NV, 0, -1):  # 从鞋口往鞋头量
        tl.append([t + 0.4 * (A[j][i] - A[j - 1][i]).length + 0.6 * (A[j][NU // 2] - A[j - 1][NU // 2]).length for i, t in enumerate(tl[-1])])
    st = lambda j, i: (min(1, max(0, 0.5 + S_[j][i] / 0.180)), min(1, max(0, 1 - tl[NV - j][i] / 0.139)))
    sheet(k, A, upper, C(lining), 0.0045, st, rim="b")
    k.tube([p - Vector((0, 0.0005, 0.0018)) for p in A[-1]], 0.0040, trim, 5)


def settle(k, n0, sink=0.0004):
    """从第 n0 个点起的东西整体放到地上。"""
    V = k.buf.V
    d = min(v.z for v in V[n0:]) + sink
    for v in V[n0:]:
        v.z -= d


@prop("slippers_lost", "跑丢的三只拖鞋", (1.6, 1.1, None), "mid", "none", far=False)
def _(k):
    k.aod = 0.10
    n0 = len(k.buf.V)
    with k.at(-0.690, 0.395, 0.2, rz=-38, ry=180):  # 蓝塑料的：底朝天，鞋面拱着，跟翘不起来
        with k.at(rx=-16.5):
            slipper(k, C("phone"), C("sky"), "sole_blue", 0.020, C("blue"), "blue_d", "sky", 0.047, 0.118, 0.62)
    settle(k, n0)
    n0 = len(k.buf.V)
    with k.at(0.040, -0.420, 0, rz=24):  # 绣花布的：好好地站着
        slipper(k, C("cream"), "in_flower", C("kraft_d"), 0.017, P("up_flower"), "cream", "gold", 0.047, 0.124)
    settle(k, n0)
    n0 = len(k.buf.V)
    with k.at(0.690, 0.330, 0.2, rz=-68, ry=85):  # 印小熊的：侧躺着，鞋面朝人
        slipper(k, C("peach"), "in_bear", C("salmon"), 0.022, P("up_bear"), "milk", "rose", 0.054, 0.122)
    settle(k, n0)


# ---------------------------------------------------------------- 麦茶壶和搪瓷杯
def mug(k, x, y, z, rim, turn, tea=None, top=True):
    """搪瓷杯：口上一圈蓝边。tea 是茶面高度。"""
    H, n = 0.070, 14
    r = lambda q: 0.0355 + 0.0065 * q / H
    with k.at(x, y, z, rz=turn):
        R = [around(q, h, n) for q, h in ((0.0325, 0), (r(0.003), 0.004), (r(H), H))]
        if z == 0:
            face(k, R[0][::-1], "white")
        loft(k, R, lambda j: C("offwhite") if j == 0 else P("mug"), lambda j, i, f: (i / n, 0 if j < 2 else 1))
        k.tube(around(r(H) + 0.0006, H, n), 0.0022, rim, 4, closed=True, roll=45)  # 口沿的顶点和杯身对齐，整圈露在外面
        b = tea or 0.006
        inn = [around(q, h, n) for q, h in ((r(H) - 0.0007, H), (r(b) - 0.0014, b))]
        loft(k, inn, lambda j: C("white"), lambda j, i, f: (i - f, 1 - j))
        if top:  # 被上面那只盖住的不做杯底
            k.decal("t", 0, 0, b, 2 * r(b) - 0.0028, 2 * r(b) - 0.0028, P("tea_top") if tea else C("white"), poly=circle(0.5, n, a0=-90))
        # 把手两头平着扎进杯壁，不穿到里面；下端在下面那只的口沿之上
        k.tube([(0.0394, 0, 0.0590), (0.0560, 0, 0.0595), (0.0635, 0, 0.0480), (0.0575, 0, 0.0318), (0.0367, 0, 0.0300)], 0.0037, rim, 4, caps=False)


@prop("tea_jug", "一壶麦茶和搪瓷杯", (0.36, 0.20, 0.30), "mid", "none", far=False)
def _(k):
    k.aod = 0.08
    with k.at(-0.054, 0.030, 0):
        n = 20
        body = [(0.056, 0), (0.0650, 0.014), (0.0665, 0.075), (0.0640, 0.140), (0.0565, 0.195), (0.0510, 0.228), (0.0510, 0.2560)]
        k.lathe(0, 0, 0, body, G, n, cap=(True, False))
        k.lathe(0, 0, 0.0025, [(0.052, 0), (0.0590, 0.003)], "sky_l", n, cap=(True, False))  # 厚玻璃底
        tea = [(0.0590, 0.0055), (0.0628, 0.021), (0.0638, 0.075), (0.0614, 0.139), (0.0560, 0.182)]
        loft(k, [around(r, z, n) for r, z in tea], lambda j: P("tea"), lambda j, i, f: ((i - f // 5 * 5) / 5, (tea[j][1] - 0.0055) / 0.1765), sm=70)
        k.decal("t", 0, 0, 0.182, 0.112, 0.112, P("tea_top"), poly=circle(0.5, n, a0=-90))
        for x, y, a, b, c_ in ((-0.018, -0.022, 14, 9, 20), (0.022, -0.010, -12, 16, 52), (0.000, 0.024, 10, -18, 8)):  # 冰块
            with k.at(x, y, 0.176, rx=a, ry=b, rz=c_):
                k.box(0, 0, -0.008, 0.026, 0.026, 0.024, "sky_l", 0.0035, "b")
        k.lathe(0, 0, 0.2430, [(0.0512, 0.0110), (0.0504, 0), (0.0555, 0), (0.0555, 0.0110), (0.0504, 0.0110)], "sky", n, cap=(False, False))
        # 蓝盖子，一边是壶嘴
        k.lathe(
            0,
            0,
            0.2545,
            [(0.0500, 0), (0.0575, 0.001), (0.0588, 0.004), (0.0580, 0.0130), (0.0530, 0.0180), (0.0180, 0.0215), (0.0140, 0.0270), (0.0185, 0.0370), (0.0170, 0.0425), (0.0110, 0.0450)],
            "phone",
            15,
            on=[None, None, C("phone"), C("sky"), C("phone"), None, None, C("sky"), C("sky")],
        )
        k.ext([(0.040, -0.017), (0.066, -0.010), (0.0725, 0), (0.066, 0.010), (0.040, 0.017)], 0.2565, 0.2655, "phone", 0.002, "z")
        k.tube([(-0.0520, 0, 0.2470), (-0.0820, 0, 0.2460), (-0.1020, 0, 0.2240), (-0.1130, 0, 0.1980), (-0.1130, 0, 0.1500), (-0.1030, 0, 0.1160), (-0.0860, 0, 0.0980), (-0.0620, 0, 0.0930)], 0.0072, "phone", 7, caps=False)
        k.lathe(0, 0, 0, [(0.0690, 0.0880), (0.0686, 0.0980)], "sky", n, cap=(False, False))
        for z, r0, r1 in ((0.0880, 0.0655, 0.0690), (0.0980, 0.0686, 0.0650)):  # 箍的厚度
            k.lathe(0, 0, 0, [(r0, z), (r1, z)], "sky", n, cap=(False, False))
    for i, (rim, turn) in enumerate((("blue", -38), ("red", 62), ("blue", 8), ("green_d", -72))):  # 一摞四只，花色各家的
        mug(k, 0.124, 0.042, 0.0452 * i, rim, turn, None, i == 3)
    mug(k, 0.058, -0.056, 0, "blue", -14, 0.056)


# ---------------------------------------------------------------- 关东煮格子锅
def shirataki(k, ph):
    """魔芋结，长向沿 x：两头蓬、中间勒细的一束丝，再缠一小卷，两头支出几根丝头。"""
    n = 8
    prof = [(-0.0245, 0.0105, 0.0090), (-0.0195, 0.0140, 0.0165), (-0.0110, 0.0125, 0.0180), (0, 0.0060, 0.0110), (0.0110, 0.0130, 0.0175), (0.0195, 0.0145, 0.0160), (0.0245, 0.0100, 0.0085)]
    R = []
    for j, (x, w, h) in enumerate(prof):
        row = []
        for i in range(n + 1):
            t = 8 + 164 * i / n - 4 * (i == 0) + 4 * (i == n)
            q = 1 + (0.045 if i % 2 else -0.045) * (j != 3)  # 一缕一缕的高低
            row.append((x + 0.0014 * math.sin(i * 2.3 + ph) * (j in (0, 6)), w * COS(t) * q, -0.004 + (h + 0.004) * SIN(t) * q))
        R.append(row)
    ln = [0.0]
    for a, b in zip(prof, prof[1:]):
        ln.append(ln[-1] + math.hypot(b[0] - a[0], 0.75 * (b[1] - a[1]), 0.75 * (b[2] - a[2])))
    un = [0.0]  # 横着也按弧长分
    for a, b in zip(R[2], R[2][1:]):
        un.append(un[-1] + math.dist(a, b))
    st = lambda j, i, f: (0.5 + (0.98 if j in (0, 6) else 0.90) * (un[i] / un[-1] - 0.5), 0.02 + abs(ln[j] - ln[3]) / 0.040)  # 从中间往两头各铺一遍
    loft(k, R, lambda j: P("shirataki"), st, ring=False, sm=65)
    for s in (-1, 1):  # 两头往汤里收
        x = [Vector(p) for p in R[0 if s < 0 else -1]]
        V = x + [Vector((p.x + s * 0.0035, p.y * 0.9, -0.004)) for p in x]
        F = []
        for i in range(n):
            q = [i, i + 1, n + 2 + i, n + 1 + i] if s > 0 else [i + 1, i, n + 1 + i, n + 2 + i]
            a = lambda p: st(0, p % (n + 1), 0)[0]
            F.append((q, P("shirataki"), [(a(p), 0.68 + ((x[p - n - 1].z + 0.004) / 0.045 if p > n else 0)) for p in q], (1, 1), False))
        k.emit(V, F, sm=65)
    R = []  # 缠的一小卷
    for j in range(8):
        t = 188 - 196 * j / 7
        row = []
        for i in range(5):
            b = 180 - 180 * i / 4
            q = 0.0032 * SIN(b)
            row.append((0.0058 * COS(b) + 0.0022 * COS(t), (0.0072 + q) * COS(t), -0.002 + (0.0118 + q) * SIN(t)))
        R.append(row)
    loft(k, R, lambda j: P("shirataki"), lambda j, i, f: (0.30 + 0.075 * i, j / 7 * 0.66), ring=False, sm=60)
    for x, y, a, l in ((0.0225, 0.0045, 22, 0.0085), (0.0225, -0.0050, -34, 0.0070), (-0.0225, 0.0030, 158, 0.0075), (-0.0225, -0.0060, 214, 0.0085)):  # 散出来的丝头
        d = Vector((COS(a), SIN(a), 0))
        p = Vector((x, y, 0.0052))
        k.tube([p, p + d * l * 0.62 + Vector((0, 0, 0.0008)), p + d * l + Vector((0, 0, -0.0068))], 0.0013, "milk", 3, caps=False)


def kombu(k, ph):
    """海带结，长向沿 x：中间一个鼓结斜着勒一道，两条尾巴扁扁地摊在汤面上，末端没进汤里。"""
    th = 0.0018
    for s in (-1, 1):
        A = []
        for j, (x, w, z) in enumerate(((0.0040, 0.0105, 0.0070), (0.0100, 0.0135, 0.0046), (0.0185, 0.0205, 0.0034), (0.0270, 0.0250, 0.0028), (0.0355, 0.0245, -0.0030))):
            row = []
            for i in range(4):
                v = i / 3 - 0.5
                e = 0.0011 * math.sin(j * 2.1 + i * 1.7 + ph + s) * min(1, j / 2)  # 边上一点起伏
                row.append((s * (x + 0.0016 * math.sin(i * 2 + ph) * (j == 4)), s * v * w + 0.0030 * s * (x / 0.03) ** 2, z + 0.0012 * (1 - 4 * v * v) + e))
            A.append(row)
        st = lambda j, i: (0.5 + A[j][i][0] / 0.074, 0.5 + A[j][i][1] / 0.049)
        T_ = [[A[j][i] for j in range(5)] for i in range(4)]  # 让法线朝上：横着一排排数
        sheet(k, T_, P("kombu"), P("kombu"), th, lambda i, j: st(j, i), rim="btr")
    with k.at(0, 0, 0.0010, rz=8):
        dome(k, 0, 0, 0, 0.0094, 0.0092, 0.0112, P("kombu", (0.33, 0.25, 0.67, 0.75)), 8, 3, 84)
    with k.at(0, 0, 0.0004, rz=-32):  # 斜着勒的那一道
        R = []
        for j in range(8):
            t = 190 - 200 * j / 7
            row = []
            for x, q in ((-0.0062, -0.0024), (-0.0050, 0.0010), (0, 0.0019), (0.0050, 0.0010), (0.0062, -0.0024)):
                row.append((x, (0.0088 + q) * COS(t), (0.0112 + q) * SIN(t)))
            R.append(row)
        loft(k, R, lambda j: P("kombu"), lambda j, i, f: (0.12 + 0.72 * j / 7, 0.58 + 0.055 * i), ring=False, sm=60)


@prop("pot_oden", "关东煮格子锅", (0.42, 0.30, 0.16), "mid", "none", far=False)
def _(k):
    k.aod = 0.08
    IX = TL("inox")
    CX, CY, W, D = 0.1190, 0.1270, 0.1110, 0.1190
    SOUPZ, TOP = 0.1345, 0.1510
    k.ext(rrect(0.3640, 0.2680, 0.020, 3), 0.010, 0.123, IX, 0.003, skip="t")
    for x in (-1, 1):  # 四只橡胶脚
        [k.cyl(x * 0.150, y * 0.105, 0, 0.012, 0.0120, "rubber", 8, 0.002) for y in (-1, 1)]
    holes = [rect((i - 1) * CX - W / 2, (j - 0.5) * CY - D / 2, (i - 1) * CX + W / 2, (j - 0.5) * CY + D / 2) for j in (0, 1) for i in range(3)]
    k.ext(rrect(0.3880, 0.2960, 0.022, 4), 0.1210, TOP, IX, 0.0030, holes=holes, b0=0)
    for i in range(6):
        with k.lit(0.95):
            k.decal("t", (i % 3 - 1) * CX, (i // 3 - 0.5) * CY, SOUPZ, W + 0.003, D + 0.003, P("broth"))
    for s in (-1, 1):  # 两头的提手
        x = s * 0.1935
        k.tube([(x - s * 0.004, -0.045, 0.137), (s * 0.2055, -0.045, 0.137), (s * 0.2060, -0.036, 0.137), (s * 0.2060, 0.036, 0.137), (s * 0.2055, 0.045, 0.137), (x - s * 0.004, 0.045, 0.137)], 0.0042, "iron", 6)
    # 正面：旋钮和小红灯
    with k.at(0.120, -0.1335, 0.064, rx=90):
        k.lathe(0, 0, 0, [(0.0235, 0), (0.0235, 0.0020), (0.0165, 0.0022), (0.0150, 0.0130), (0.0132, 0.0145)], "iron", 14, cap=(False, True), on=[C("white"), C("white")])
        k.box(0, 0.0080, 0.0140, 0.0030, 0.0100, 0.0014, "white", 0, "b")
    with k.at(0.070, -0.1335, 0.064, rx=90):
        k.lathe(0, 0, 0, [(0.0075, 0), (0.0075, 0.0025), (0.0055, 0.0030), (0.0040, 0.0060)], "red", 10, cap=(False, True), on=[C("steel_d"), C("steel_d")])
    k.box(-0.060, -0.1325, 0.034, 0.150, 0.006, 0.056, IX, 0.002, "k")  # 接油抽屉的面板
    k.bar([(-0.090, -0.1335, 0.066), (-0.090, -0.1440, 0.066), (-0.030, -0.1440, 0.066), (-0.030, -0.1335, 0.066)], 0.010, 0.0035, "iron", up=(0, 0, 1))
    cell = lambda i: k.at((i % 3 - 1) * CX, (i // 3 - 0.5) * CY, SOUPZ)
    u = lambda q: k.rng.uniform(-q, q)
    with cell(0):  # 萝卜
        for x, y, rx, ry in ((-0.027, -0.030, 6, -5), (0.027, -0.018, -8, 7), (-0.012, 0.030, 10, 6)):
            with k.at(x, y, 0.0030, rx=rx, ry=ry, rz=u(60)):
                k.ext(circle(0.0265, 14), -0.016, 0.0125, "cream", 0.0030, on={"t": P("daikon")}, skip="b")
    with cell(1):  # 蛋
        for x, y in ((-0.0275, -0.030), (0.0270, -0.026), (-0.0250, 0.028), (0.0285, 0.030)):
            with k.at(x + u(0.001), y, 0.0010, rz=u(22), ry=u(8)):
                dome(k, 0, 0, 0, 0.0205, 0.0265, 0.0215, P("egg"), 12, 5)
    with cell(2):  # 竹轮，并排躺着，一根翘在上面
        for x, y, z, rx, rz in ((-0.031, 0.002, 0.0030, 3, 4), (0.004, -0.002, 0.0040, -4, -3), (0.036, 0.003, 0.0030, 4, 2)):
            with k.at(x, y, z, rx=90 + rx, rz=rz):
                k.lathe(0, 0, -0.0480, [(0.0150, 0), (0.0165, 0.0030), (0.0165, 0.0930), (0.0150, 0.0960)], P("chikuwa"), 10, cap=(False, False), ph=k.rng.uniform(0, 90))
                for z0, s in ((-0.0480, 1), (0.0480, -1)):  # 两头：白边中间一个洞
                    for q, sk in ([(0.0150, z0), (0.0070, z0)], "cream"), ([(0.0070, z0), (0, z0 + s * 0.011)], "wood_d"):
                        k.lathe(0, 0, 0, q if s < 0 else q[::-1], sk, 10, cap=(False, False))
    with cell(3):  # 魔芋结：一束细丝，中间用同样的丝缠一圈
        for x, y, a in ((-0.028, -0.029, 24), (0.027, -0.027, -52), (-0.026, 0.029, -28), (0.029, 0.029, 66)):
            with k.at(x, y, 0.0010, rz=a):
                shirataki(k, x * 900)
    with cell(4):  # 烤过的豆腐
        for x, y, z, rx, ry in ((-0.027, -0.029, 0, 2, -3), (0.028, -0.027, 0, -3, 4), (-0.026, 0.030, 0, 4, 2), (0.027, 0.029, 0.004, -8, -7)):
            with k.at(x, y, z, rx=rx, ry=ry, rz=u(7)):
                k.box(0, 0, -0.020, 0.045, 0.047, 0.035, TL("tofu"), 0.0035, "b", on={"t": P("tofu_g")})
    with cell(5):  # 海带结
        for x, y, a in ((-0.027, -0.031, 14), (0.028, -0.024, -58), (-0.024, 0.027, 66), (0.028, 0.034, -8)):
            with k.at(x, y, 0.0006, rz=a):
                kombu(k, x * 700)


# ---------------------------------------------------------------- 两根煮玉米
def corn(k, L_=0.172, r=0.0235):
    """躺着的玉米，沿 x；大头在 -x，尖头朝 +x。两列一组，行间有沟。"""
    n = 28
    prof = [(0.70, 0), (0.93, 0.05), (1.0, 0.16), (1.0, 0.40), (0.97, 0.60), (0.90, 0.76), (0.77, 0.89), (0.58, 0.97)]
    R = []
    for q, t in prof:
        R.append([(L_ * (t - 0.5), r * q * (1.03 if i % 2 else 0.945) * SIN(360 * i / n), -r * q * (1.03 if i % 2 else 0.945) * COS(360 * i / n)) for i in range(n)])
    loft(k, R, lambda j: P("corn"), lambda j, i, f: ((i + 0.5) / n if i < n else 1.0, prof[j][1]), sm=45)
    face(k, R[0][::-1], "straw")
    face(k, R[-1], "lemon")
    x0, x1 = -L_ / 2, L_ / 2
    k.tube([(x1 - L_ * 0.03, 0, 0), (x1 + 0.004, 0, 0), (x1 + 0.009, 0, 0)], [r * 0.50, r * 0.36, r * 0.12], "straw", 8)
    k.tube([(x0 + 0.002, 0, 0), (x0 - 0.006, 0, 0)], [r * 0.52, r * 0.46], "leaf_l", 8)
    k.tube([(x0 - 0.002, 0, 0), (x0 - 0.050, 0, 0), (x0 - 0.054, 0, 0)], [0.0029, 0.0029, 0.0016], "wood_l", 6)


@prop("dish_corn", "两根煮玉米", (0.26, 0.26, None), "mid", "none", far=False)
def _(k):
    k.aod = 0.07
    n = 32
    up = [(0.0000, 0.0085), (0.0880, 0.0085), (0.0960, 0.0100), (0.1270, 0.0205)]
    dn = [(0.0620, 0.0000), (0.0660, 0.0000), (0.0680, 0.0045), (0.0960, 0.0070), (0.1290, 0.0180), (0.1300, 0.0200), (0.1270, 0.0205)]
    R = [around(r, z, n) for r, z in up[:0:-1]]
    st = plan(0.130)
    loft(k, R, lambda j: P("plate"), lambda j, i, f: st(R[j][i % n]), cap=(P("plate"), st), sm=60)
    k.lathe(0, 0, 0, dn, "white", n, cap=(True, False), on=[None, None, None, None, C("blue"), C("blue")])
    for x, y, a, L_, w in ((-0.020, 0.040, 158, 0.110, 0.040), (0.018, -0.052, -20, 0.115, 0.042), (0.040, 0.034, 28, 0.100, 0.036)):  # 垫着的玉米叶
        d = Vector((COS(a), SIN(a), 0))
        k.leaf(Vector((x, y, 0.0125)) - d * L_ / 2, d + Vector((0, 0, 0.03)), L_, w, "leaf_l", 0.02)
    with k.at(0.016, 0.031, 0.0345, rz=-10, ry=1.5):
        corn(k)
    with k.at(0.012, -0.036, 0.0340, rz=13, ry=1.5):
        corn(k, 0.166, 0.0228)
