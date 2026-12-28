"""剧情小道具：照片展架、小座钟、盖着茶巾的座钟、小黑板、旧纸回收箱、三脚架上的手机。约定同 props_a，印刷面在 atlas_e。"""

import math
import numpy as np
from mathutils import Vector
import atlas_e
from kit import C, P, S, T, circle, rect, rrect
from props_a import prop
from props_b import sakura

SIN, COS = (lambda a: math.sin(math.radians(a))), (lambda a: math.cos(math.radians(a)))


# ---------------------------------------------------------------- 八景照片展架
PEG = [(-0.0048, -0.018), (0.0048, -0.018), (0.0058, 0.021), (0.0020, 0.021), (0, 0.006), (-0.0020, 0.021), (-0.0058, 0.021)]  # 木夹子侧面


def photo_side(k):
    """展架的一面，局部坐标：x 往右，z 沿着斜面往上，朝 -y。"""
    for s in (-1, 1):
        a, b = sorted((s * 0.555, s * 0.600))
        k.side([(-0.015, -0.00275), (0.015, 0.00275), (0.015, 1.47275), (-0.015, 1.46725)], a, b, T("t_wood_d"), 0.005, f=1)
    k.box(0, 0, 1.395, 1.118, 0.026, 0.055, T("t_wood_d"), 0.005, "lr", f=1)
    k.box(0, 0, 0.395, 1.118, 0.026, 0.045, T("t_wood_d"), 0.005, "lr", f=1)
    k.box(0, 0.002, 0.150, 1.118, 0.020, 0.036, T("t_wood_d"), 0.004, "lr", f=1)
    with k.lit(0.90):
        for i in range(7):
            k.box(0, 0.004, 0.4405 + i * 0.13643, 1.110, 0.012, 0.1354, T("t_wood_l"), 0.0025, "lr")
    k.box(0, 0.004, 0.440, 1.110, 0.012, 0.955, T("t_wood_l"), 0, "lrtb", f=2)
    [k.bolt("f", x, -0.013, 1.4225, 0.0065, "brass", 0.004) for x in (-0.190, 0.190)]
    CW, CH = 0.246, 0.3444
    for r, z0 in enumerate((1.366, 0.920)):  # 两根麻绳，中间微微坠下去
        sag = lambda x: z0 - 0.015 * (1 - (x / 0.5775) ** 2)
        k.tube([(x, -0.0185, sag(x)) for x in [0.5775 * (i / 5 - 1) for i in range(11)]], 0.0017, "kraft", 4)
        for s in (-1, 1):
            k.bolt("f", s * 0.5775, -0.015, z0, 0.0062, "brass", 0.007)
        for c in range(4):
            x, i = (c - 1.5) * 0.2725, r * 4 + c
            z = sag(x)
            tilt, curl, tw = k.rng.uniform(-1.3, 1.3), k.rng.uniform(0.006, 0.013), k.rng.uniform(-0.004, 0.004)
            k.decal("f", x, -0.006, z - 0.006 - CH / 2, CW, CH, P(f"ph_{i}"), f=2)
            with k.at(x, 0, z, ry=tilt):
                k.grid(
                    lambda u, v: (
                        (u - 0.5) * CW,
                        -0.0045 - 0.0118 * v**1.4 - (curl + tw * (2 * u - 1)) * (1 - v) ** 3 - 0.0016 * (1 - v) * (2 * u - 1) ** 2,
                        -0.006 - CH * (1 - v),
                    ),
                    2,
                    3,
                    P(f"ph_{i}"),
                    0.0011,
                    "paper",
                )
            for u in (-0.26, 0.26):
                with k.at(x + u * CW, -0.0166, sag(x + u * CW), ry=tilt + k.rng.uniform(-5, 5)):
                    k.side(PEG, -0.0052, 0.0052, "wood_l", 0)
                    k.box(0, 0, 0.0005, 0.0124, 0.0132, 0.0030, "steel", 0, "k")


@prop("photo_easel", "镜原八景展架", (1.2, None, 1.6), "mid")
def _(k):
    for rz in (0, 180):
        with k.at(0, 0, 0, rz=rz):
            with k.at(0, -0.290, 0, rx=-10.4):
                photo_side(k)
    for s in (-1, 1):
        x = s * 0.5775
        k.box(x, 0, 1.4459, 0.034, 0.062, 0.0030, "brass", 0.001, "b")  # 合页
        k.rod((x - 0.0188, 0, 1.4490), (x + 0.0188, 0, 1.4490), 0.0060, "brass", 8)
        [k.bolt("t", x, q * 0.021, 1.4487, 0.0042, "gold", 0.0014) for q in (-1, 1)]
        k.tube([(x, 0.216 * (i / 4 - 1), 0.330 - 0.060 * (1 - (i / 4 - 1) ** 2)) for i in range(9)], 0.0040, "kraft_l", 5)  # 限位绳
        [k.ball(x, q * 0.210, 0.3275, 0.0085, "kraft_l", 6, 4) for q in (-1, 1)]
        k.box(s * 0.190, 0, 1.352, 0.026, 0.028, 0.1155, T("t_wood_d"), 0.003, f=1)
        k.rod((s * 0.190, -0.040, 1.3991), (s * 0.190, 0.040, 1.3991), 0.0045, "brass", 6, caps=False)  # 对穿的螺杆，把小牌的立柱夹在两面之间
    k.box(0, 0, 1.4665, 0.470, 0.020, 0.115, "wood_l", 0.005, on={"fk": P("ph_plaque")}, f=1)
    k.box(0, 0, 1.5810, 0.506, 0.046, 0.019, T("t_wood_d"), 0.005, f=1)


# ---------------------------------------------------------------- 小座钟
ZC = 0.062  # 表壳圆心的高度
KEY = [
    (0.0022, -0.0024),
    (0.0050, -0.0056),
    (0.0105, -0.0058),
    (0.0130, -0.0026),
    (0.0130, 0.0026),
    (0.0105, 0.0058),
    (0.0050, 0.0056),
    (0.0022, 0.0024),
]


def feet(k):
    """两只小脚：圆头朝前，脚踝往里收，接到表壳底下。"""
    for s in (-1, 1):
        with k.at(s * 0.0290, -0.0070, 0, rz=s * 7, s=(1, 3.0, 0.86)):
            k.ball(0, 0, 0.0063, 0.0082, "gold", 10, 4, lo=-50)
        k.tube([(s * 0.0292, 0, 0.0085), (s * 0.0262, 0, 0.0165), (s * 0.0240, 0, 0.0275)], [0.0050, 0.0036, 0.0046], "brass", 7, caps=False)


@prop("clock_small", "黄铜小座钟", (None, None, 0.14), "small", "none", far=False)
def _(k):
    k.aod = 0.07
    N = 30
    feet(k)
    GO, HI, DK = C("gold"), C("straw"), C("wood_d")
    with k.at(0, 0, ZC, rx=90):  # 局部 z 朝前，y 朝上
        prof = [
            (0.0300, -0.0196),
            (0.0318, -0.0186),
            (0.0362, -0.0186),
            (0.0372, -0.0150),
            (0.0440, -0.0140),
            (0.0465, -0.0112),
            (0.0465, 0.0088),
            (0.0450, 0.0104),
            (0.0490, 0.0124),
            (0.0500, 0.0150),
            (0.0482, 0.0180),
            (0.0462, 0.0188),
            (0.0424, 0.0176),
            (0.0405, 0.0120),
        ]
        k.lathe(0, 0, 0, prof, "brass", N, cap=(True, False), on=[HI, GO, DK, None, HI, None, DK, GO, GO, GO, HI, GO, DK])
        k.decal("t", 0, 0, 0.0120, 0.081, 0.081, P("ck_face"), poly=circle(0.5, N, a0=-90))
        for ang, pts, z in (  # 三点零五：时针 92.5 度，分针 30 度
            (
                92.5,
                [(-0.0055, 0.0013), (0.0110, 0.0015), (0.0150, 0.0040), (0.0225, 0), (0.0150, -0.0040), (0.0110, -0.0015), (-0.0055, -0.0013)],
                0.0128,
            ),
            (30.0, [(-0.0075, 0.0011), (0.0250, 0.0012), (0.0350, 0), (0.0250, -0.0012), (-0.0075, -0.0011)], 0.0142),
        ):
            k.ext([(p * SIN(ang) + q * COS(ang), p * COS(ang) - q * SIN(ang)) for p, q in pts], z, z + 0.0008, "navy_d", 0, "z", skip="b")
        k.lathe(0, 0, 0.0120, [(0.0031, 0), (0.0031, 0.0034), (0.0022, 0.0042)], "gold", 8, cap=(False, True))
    with k.at(0, 0, ZC, rx=-90):  # 背面：上弦的钥匙
        k.lathe(0, 0, 0.0190, [(0.0052, 0), (0.0046, 0.0016), (0.0028, 0.0018), (0.0028, 0.0070)], "gold", 8, cap=(False, True))
    for s in (-1, 1):
        with k.at(0, 0.0222, ZC, mx=s < 0):
            k.plate(KEY, 0.0005, 0.0029, "gold", 0)
    k.lathe(0, 0, 0.1068, [(0.0082, 0), (0.0082, 0.0024), (0.0050, 0.0040), (0.0034, 0.0094)], "gold", 9, cap=(False, True), on=[None, HI])
    k.ring(0, 0, 0.1256, 0.0124, 0.0020, "gold", 16, 5, axis="y")


# ---------------------------------------------------------------- 盖着茶巾的同一只座钟
SOLID = ((ZC, 0.0503, 0.0196, 0.0060),)  # 表壳：(圆心高, 半径, 半厚, 倒圆)


def _disc(Q, zc, R, h, ro):
    """横放的圆饼（轴沿 y，外沿倒圆）：每个点到表面的距离，和朝外的方向。"""
    x, y, z = Q[..., 0], Q[..., 1], Q[..., 2] - zc
    r = np.sqrt(x * x + z * z) + 1e-9
    a, b = r - (R - ro), np.abs(y) - (h - ro)
    pa, pb = np.maximum(a, 0), np.maximum(b, 0)
    ln = np.sqrt(pa * pa + pb * pb)
    deep = ln < 1e-9
    ln1 = np.where(deep, 1, ln)
    na, nb = np.where(deep, a > b, pa / ln1), np.where(deep, a <= b, pb / ln1)
    return ln + np.minimum(np.maximum(a, b), 0) - ro, np.stack([na * x / r, nb * np.sign(y), na * z / r], -1)


def drape(nu, nv, w, d, rot, steps=420, bend=0.05, shear=0.05, knob=0.1110, gap=0.0090):
    """茶巾落到钟上：位置约束法，全程只有逐元素的加减乘除和开方，每步都取整，哪台机器算出来都一样。"""
    n, m = nu + 1, nv + 1
    u, v = np.meshgrid(np.arange(n) / nu - 0.5, np.arange(m) / nv - 0.5)
    c, s = COS(rot), SIN(rot)
    Q = np.stack([u * w * c - v * d * s, u * w * s + v * d * c, 0.1460 + 0.004 * u * v + 0.002 * u * u * u], -1)
    lu, lv = w / nu, d / nv
    dg = math.sqrt(lu * lu + lv * lv)
    B = []  # (一组互不相干的点对, 原长, 劲度)
    al = np.arange
    for p in (0, 1):
        i, j = al(p, n - 1, 2), al(p, m - 1, 2)
        B += [((al(m), i), (0, 1), lu, 1.0), ((j, al(n)), (1, 0), lv, 1.0)]
        B += [((j, al(n - 1)), (1, 1), dg, shear), ((j, al(1, n)), (1, -1), dg, shear)]
    for p in range(4):  # 隔一个点的约束，管抗弯：折子圆，不起碎褶
        i, j = al(p, n - 2, 4), al(p, m - 2, 4)
        B += [((al(m), i), (0, 2), 2 * lu, bend), ((j, al(n)), (2, 0), 2 * lv, bend)]
    B = [(np.ix_(j, i), np.ix_(j + dj, i + di), ln, k_) for (j, i), (dj, di), ln, k_ in B]
    gi, gj = np.meshgrid(al(n), al(m))
    gi, gj = gi.reshape(-1), gj.reshape(-1)
    apart = np.maximum(np.abs(gi[:, None] - gi), np.abs(gj[:, None] - gj)) > 1
    old = Q.copy()
    for step in range(steps):
        vel = (Q - old) * 0.96
        old = Q.copy()
        Q = Q + vel
        Q[..., 2] -= 9.8 / 14400
        for it in range(16):
            for a, b, ln, w_ in B:
                e = Q[b] - Q[a]
                l = np.sqrt(e[..., 0] * e[..., 0] + e[..., 1] * e[..., 1] + e[..., 2] * e[..., 2]) + 1e-12
                g = (0.5 * w_ * (l - ln) / l)[..., None]
                Q[a] = Q[a] + e * g
                Q[b] = Q[b] - e * g
            for zc, R, h, ro in SOLID:
                dist, nn = _disc(Q, zc, R, h, ro)
                hit = np.maximum(0.0024 - dist, 0)
                Q = Q + nn * hit[..., None]
                old = np.where((hit > 0)[..., None], old + (Q - old) * 0.30, old)  # 布在金属上有摩擦
            x, y = Q[..., 0], Q[..., 1]  # 提环歪倒在布下面：只往上托，不往两边推，顶出一个圆头
            top = knob + np.sqrt(np.maximum(0.0160**2 - x * x, 0)) - 0.010 * (y / 0.013) ** 2
            Q[..., 2] = np.where((np.abs(x) < 0.0160) & (np.abs(y) < 0.013), np.maximum(Q[..., 2], top), Q[..., 2])
            Q[nv // 2, nu // 2, :2] = 0  # 正中一点挂在上面，布不会滑下来
            low = Q[..., 2] < 0.0022
            Q[..., 2] = np.where(low, 0.0022, Q[..., 2])
            old = np.where(low[..., None], old + (Q - old) * 0.5, old)
            if it % 8 == 7:  # 布不穿过自己：离得太近的两点互相推开
                R_ = Q.reshape(-1, 3)
                e = R_[:, None] - R_
                l = np.sqrt(e[..., 0] * e[..., 0] + e[..., 1] * e[..., 1] + e[..., 2] * e[..., 2]) + 1e-12
                Q = Q + (e * (np.where(apart, np.maximum(gap - l, 0), 0) / l * 0.35)[..., None]).sum(1).reshape(Q.shape)
        Q = np.round(Q, 9)
    return np.round(Q, 5)


def cloth(k, Q, sk, th, rings):
    """双面布：外面整张，里面只做靠边的几圈（再往里从哪儿都看不见），边上封口。"""
    m, n = Q.shape[:2]
    V = [Vector(map(float, p)) for p in Q.reshape(-1, 3)]
    at = lambda i, j: j * n + i
    inn = []
    for j in range(m):
        for i in range(n):
            a = V[at(min(n - 1, i + 1), j)] - V[at(max(0, i - 1), j)]
            b = V[at(i, min(m - 1, j + 1))] - V[at(i, max(0, j - 1))]
            q = V[at(i, j)] - a.cross(b).normalized() * th
            q.z = max(q.z, 0.0004)
            inn.append(q)
    o = len(V)
    uv = lambda i, j: (i / (n - 1), j / (m - 1))
    F = []
    for j in range(m - 1):
        for i in range(n - 1):
            q = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]
            F.append(([at(*p) for p in q], sk, [uv(*p) for p in q], (1, 1), False))
            if min(i, j, n - 2 - i, m - 2 - j) < rings:
                F.append(([o + at(*p) for p in q[::-1]], sk, [uv(*p) for p in q[::-1]], (1, 1), False))
    rim = (
        [(i, 0) for i in range(n - 1)]
        + [(n - 1, j) for j in range(m - 1)]
        + [(i, m - 1) for i in range(n - 1, 0, -1)]
        + [(0, j) for j in range(m - 1, 0, -1)]
    )
    for a, b in zip(rim, rim[1:] + rim[:1]):
        F.append(([o + at(*a), o + at(*b), at(*b), at(*a)], sk, [uv(*a), uv(*b), uv(*b), uv(*a)], (th, th), True))
    k.emit(V + inn, F, sm=80)


@prop("clock_cloth", "盖着茶巾的座钟", (None, None, None), "small", "none", far=False)
def _(k):
    k.aod = 0.07
    feet(k)
    with k.at(0, 0, ZC, rx=90):  # 布底下是真的表壳，只是分段少
        k.lathe(
            0,
            0,
            0,
            [(0.0360, -0.0178), (0.0452, -0.0130), (0.0462, 0.0090), (0.0490, 0.0130), (0.0450, 0.0185)],
            "brass",
            14,
            on=[None, None, C("gold"), C("gold")],
        )
    cloth(k, drape(18, 18, 0.198, 0.190, 42), P("tea_towel"), 0.0013, 2)


# ---------------------------------------------------------------- 小黑板：今晚的 → 新菜
def moulding(k, W, H, prof, sk):
    """斜接的画框：prof 从后外沿绕到前内沿 [(离外沿, y, 这一段是不是棱边)]。四根料各取一段木纹，斜接缝看得出来。"""
    o = [(-W / 2, 0, 1, 1), (W / 2, 0, -1, 1), (W / 2, H, -1, -1), (-W / 2, H, 1, -1)]
    ln = [0.0]
    for (d0, y0, _), (d1, y1, _) in zip(prof, prof[1:]):
        ln.append(ln[-1] + math.hypot(d1 - d0, y1 - y0))
    for i in range(4):
        a, b = o[i], o[(i + 1) % 4]
        L_ = W if i % 2 == 0 else H
        V = [(c[0] + c[2] * d, y, c[1] + c[3] * d) for d, y, _ in prof for c in (a, b)]
        F = []
        for j in range(len(prof) - 1):
            (d0, _, _), (d1, _, e) = prof[j], prof[j + 1]
            st = [(d0 / L_, ln[j] / ln[-1]), (1 - d0 / L_, ln[j] / ln[-1]), (1 - d1 / L_, ln[j + 1] / ln[-1]), (d1 / L_, ln[j + 1] / ln[-1])]
            F.append(([2 * j, 2 * j + 1, 2 * j + 3, 2 * j + 2], sk, st, (L_, ln[-1]), e))
        k.emit(V, F)


@prop("slate_rice", "小黑板（新菜）", (0.432, 0.03, 0.524), "small", "none", far=False)
def _(k):
    k.aod = 0.10
    Y = 0.0142
    moulding(
        k,
        0.432,
        0.524,
        [
            (0, 0.015, False),
            (0, -0.0110, False),
            (0.0030, -Y, True),
            (0.0165, -Y, False),
            (0.0190, -0.0122, True),
            (0.0226, -0.0116, False),
            (0.0250, -0.0085, True),
        ],
        T("t_wood"),
    )
    k.decal("f", 0, -0.0085, 0.262, 0.382, 0.474, P("slate", atlas_e.SLATE))
    k.decal("k", 0, 0.015, 0.262, 0.432, 0.524, T("t_wood_d"))
    for sx in (-1, 1):
        for sz in (-1, 1):
            for a, b in ((0.0060, 0.0145), (0.0145, 0.0060)):  # 拼角上的木销
                k.bolt("f", sx * (0.216 - a), -Y, 0.262 + sz * (0.262 - b), 0.0024, "wood_d", 0.0008)


# ---------------------------------------------------------------- 旧纸回收箱
def paper_stack(k, x, y, z, items, w, d, rz, hs, jit=0.006, twist=4):
    """一摞平放的报纸杂志，每本错开一点。返回顶面高度。"""
    for i, nm in enumerate(items):
        h = hs[i % len(hs)]
        with k.at(x + k.rng.uniform(-jit, jit), y + k.rng.uniform(-jit, jit), z, rz=rz + k.rng.uniform(-twist, twist)):
            k.box(0, 0, 0, w, d, h + 0.0005, "paper", 0, "" if i else "b", on={"t": P(nm)})
        z += h
    return z


@prop("paper_box", "旧纸回收箱", (0.7, 0.5, 0.8), "mid")
def _(k):
    WD, WL, WM = T("t_wood_d"), T("t_wood_l"), T("t_wood")
    for sx in (-1, 1):
        for sy in (-1, 1):
            k.box(sx * 0.316, sy * 0.216, 0, 0.050, 0.050, 0.720, WM, 0.007, f=1)
    BH = 0.1296
    for i in range(5):  # 四面横板，压在立柱中间
        z = 0.0500 + i * 0.1326
        for s in (-1, 1):
            k.box(0, s * 0.2290, z, 0.594, 0.016, BH, WL, 0.004, "lr")
            if i < 4:
                k.box(s * 0.3290, 0, z, 0.016, 0.394, BH, WL, 0.004, "fk")
            for a in (-1, 1):
                [
                    k.decal("f" if s < 0 else "k", a * 0.278, s * 0.2374, z + BH * q, 0.0085, 0.0085, "wood_d", poly=circle(0.5, 6))
                    for q in (0.26, 0.74)
                ]
                if i < 4:
                    [
                        k.decal("l" if s < 0 else "r", s * 0.3374, a * 0.178, z + BH * q, 0.0085, 0.0085, "wood_d", poly=circle(0.5, 6))
                        for q in (0.26, 0.74)
                    ]
    slot = rrect(0.120, 0.038, 0.0185, 4, 0, 0.6500)
    for s in (-1, 1):  # 两侧最上面一块板挖了提手
        a, b = sorted((s * 0.3210, s * 0.3370))
        k.side(rect(-0.197, 0.5804, 0.197, 0.5804 + BH), a, b, WL, 0.004, skip="fk", holes=[slot])
    # 远景：每块板只留朝外的一面，背后垫一层深色当板缝；箱里留内壁和书报的大块
    k.box(0, 0, 0.0500, 0.632, 0.444, 0.6630, "wood_d", 0, "tb", f=2)
    for s in (-1, 1):
        for i in range(5):
            z = 0.0500 + i * 0.1326
            k.box(0, s * 0.2290, z, 0.594, 0.016, BH, WL, 0, "lrtb" + "fk"[s < 0], f=2)
            k.box(s * 0.3290, 0, z, 0.016, 0.394, BH, WL, 0, "fktb" + "lr"[s < 0], f=2)
        k.box(0, s * 0.2290, 0.5600, 0.632, 0.016, 0.1640, WL, 0, "lrtb" + "kf"[s < 0], f=2)
        k.box(s * 0.3290, 0, 0.5600, 0.016, 0.442, 0.1640, WL, 0, "fktb" + "rl"[s < 0], f=2)
        k.box(s * 0.2110, 0, 0.5680, 0.2110, 0.442, 0.0020, "paper", 0, "blrfk", on={"t": P("np_school")}, f=2)
        k.decal("l" if s < 0 else "r", s * 0.3378, 0, 0.6500, 0.112, 0.034, "cocoa", f=2)
    k.box(0, 0, 0.5680, 0.2110, 0.442, 0.0020, "paper", 0, "blrfk", on={"t": P("np_daily")}, f=2)
    with k.at(-0.150, -0.045, 0.5700, rz=5):
        k.box(0, 0, 0, 0.202, 0.302, 0.1845, "paper", 0, "b", on={"t": P("np_school")}, f=2)
    with k.at(0.120, -0.078, 0.5700, rz=-7):
        k.box(0, 0, 0, 0.162, 0.215, 0.1185, "paper", 0, "b", on={"t": P("mg_cat")}, f=2)
    # 箱口一圈压边
    for s in (-1, 1):
        k.box(0, s * 0.2225, 0.7140, 0.700, 0.055, 0.0240, WD, 0.006, f=1)
        k.box(s * 0.3225, 0, 0.7140, 0.0545, 0.404, 0.0236, WD, 0.006, "fk", f=1)
        k.box(0, s * 0.150, 0.0220, 0.600, 0.040, 0.0320, WD, 0.004)
    k.box(0, 0, 0.0520, 0.640, 0.442, 0.012, WM, 0, "tlrfk")
    k.box(0, 0, 0.560, 0.640, 0.442, 0.008, "kraft_d", 0, "blrfk")
    for i, (x, y, rz, nm) in enumerate(  # 垫底的一层，横七竖八摊着
        (
            (-0.205, 0.045, 3, "np_school"),
            (0.020, 0.080, -8, "np_daily"),
            (0.205, 0.070, 5, "np_school"),
            (0.150, -0.055, 84, "np_daily"),
            (-0.040, -0.110, 97, "np_school"),
        )
    ):
        with k.at(x, y, 0.5682 + 0.0011 * i, rz=rz):
            k.box(0, 0, 0, 0.200, 0.300 if abs(rz) < 60 else 0.270, 0.0010, "paper", 0, "b", on={"t": P(nm)})
    # 牌子
    k.box(0, -0.2425, 0.2850, 0.316, 0.013, 0.228, "wood_l", 0.006, "k", on={"f": P("pb_label")}, f=1)
    [k.bolt("f", a * 0.146, -0.249, 0.399 + b * 0.102, 0.0045, "brass", 0.001) for a in (-1, 1) for b in (-1, 1)]
    # 一捆扎好的报纸
    with k.at(-0.150, -0.045, 0.5745, rz=5):
        top = paper_stack(k, 0, 0, 0, ["np_daily", "np_school"] * 5, 0.200, 0.300, 0, (0.019, 0.015, 0.021, 0.017), 0.0025, 0.8)
        for pts, at in (
            ([(-0.1035, 0, 0.002), (0.1035, 0, 0.002), (0.1035, 0, top + 0.0010), (-0.1035, 0, top + 0.0010)], (0, 0.012)),
            ([(0, -0.1535, 0.002), (0, 0.1535, 0.002), (0, 0.1535, top + 0.0010), (0, -0.1535, top + 0.0010)], (0.010, 0)),
        ):
            k.tube([(p[0] + at[0], p[1] + at[1], p[2]) for p in pts], 0.0025, "kraft_l", 5, closed=True)
        k.ball(0.010, 0.012, top + 0.0030, 0.0070, "kraft_l", 6, 4)
        for a in (28, 208):
            q = Vector((COS(a), SIN(a), 0))
            r = Vector((-q.y, q.x, 0))
            p = Vector((0.010, 0.012, top + 0.0040))
            k.tube(
                [
                    p,
                    p + q * 0.030 + r * 0.016 + Vector((0, 0, 0.006)),
                    p + q * 0.050 + Vector((0, 0, 0.002)),
                    p + q * 0.030 - r * 0.016 + Vector((0, 0, 0.005)),
                ],
                0.0022,
                "kraft_l",
                4,
                closed=True,
            )
    # 一摞杂志，旁边一叠散的
    paper_stack(
        k,
        0.120,
        -0.078,
        0.5745,
        ["mg_travel", "mg_tech", "mg_food", "mg_cat", "mg_tech", "mg_travel", "mg_food", "mg_cat"],
        0.160,
        0.2133,
        -7,
        (0.013, 0.017, 0.012, 0.015),
        0.007,
    )
    # 搭在左边箱沿上的一张，半截垂在外面
    path = [Vector((x, 0, z)) for x, z in ((-0.3590, 0.5930), (-0.3570, 0.6500), (-0.3565, 0.7120), (-0.3545, 0.7360), (-0.3440, 0.7425))]
    path += [Vector((x, 0, z)) for x, z in ((-0.3100, 0.7412), (-0.2890, 0.7330), (-0.2760, 0.7040), (-0.2700, 0.6500))]
    ln = [0.0]
    for a, b in zip(path, path[1:]):
        ln.append(ln[-1] + (b - a).length)

    def sheet(u, v):
        i = max(q for q in range(len(path) - 1) if ln[q] <= v * ln[-1] + 1e-9)
        p = path[i].lerp(path[i + 1], (v * ln[-1] - ln[i]) / (ln[i + 1] - ln[i]))
        return p.x - 0.010 * max(0, 1 - 4 * v) ** 2 * (0.4 + 0.6 * u), 0.190 - 0.200 * u - 0.020 * (1 - v), p.z + 0.0012 * SIN(720 * u)

    k.grid(sheet, 2, 12, P("np_daily"), 0.0010, "paper", f=1, fu=1, fv=4)
    # 卷起来的两卷
    for x, y, rx, ry, h, r, nm in ((0.215, 0.130, 6, 7, 0.262, 0.0235, "np_daily"), (0.150, 0.150, 9, -8, 0.236, 0.0205, "np_school")):
        with k.at(x, y, 0.5400, rx=rx, ry=ry):
            k.lathe(0, 0, 0, [(r, 0), (r, h)], "paper", 12, cap=(False, False), on=[P(nm)], ph=20, f=1, fn=6)
            k.lathe(0, 0, h - 0.0010, [(r, 0), (0, 0)], "grey", 6, cap=(False, False), ph=20, f=2)
            k.lathe(0, 0, h, [(r, 0), (r * 0.62, -0.0006), (r * 0.62, -0.060)], "paper", 12, cap=(False, False))
            k.lathe(0, 0, h - 0.050, [(r * 0.60, 0), (0, 0)], "grey", 12, cap=(False, False))
            k.lathe(0, 0, h * 0.62, [(r + 0.0012, 0), (r + 0.0012, 0.0045)], "red", 12, cap=(False, False))


# ---------------------------------------------------------------- 小三脚架夹着一部旧手机
JAW = [
    (0.0240, 0.0140),
    (0.0240, 0.0072),
    (0.0359, 0.0072),
    (0.0359, -0.0052),
    (0.0328, -0.0052),
    (0.0328, -0.0080),
    (0.0390, -0.0080),
    (0.0405, -0.0064),
    (0.0405, 0.0122),
    (0.0388, 0.0140),
]


@prop("phone_tripod", "三脚架上的旧手机", (None, None, 0.35), "small", "none", far=False)
def _(k):
    k.aod = 0.12
    hub = Vector((0, 0, 0.1130))
    for a in (-52, 52, 180):  # 两腿朝前，一腿朝后
        d = Vector((SIN(a), -COS(a), 0))
        p0, p1 = hub + d * 0.0105, Vector((0, 0, 0.0065)) + d * 0.0920
        ax = (p1 - p0).normalized()
        mid = p0.lerp(p1, 0.56)
        k.tube([p0, mid], 0.0056, "iron", 7)
        k.tube([mid - ax * 0.006, mid + ax * 0.004], 0.0068, "steel", 7)
        k.tube([mid, p1], 0.0042, "steel_d", 7, caps=False)
        k.tube([p1 - ax * 0.010, p1 + ax * 0.0010], 0.0064, "green", 7)
        k.ball(p1.x, p1.y, 0.0064, 0.0064, "green", 7, 3)
        k.rod((0, 0, 0.0640), p0.lerp(p1, 0.50), 0.0017, "steel", 4, caps=False)
    k.lathe(0, 0, 0.0560, [(0.0050, 0), (0.0068, 0.003), (0.0068, 0.012), (0.0052, 0.015), (0.0052, 0.045)], "steel", 9, cap=(True, False))
    k.lathe(0, 0, 0.1000, [(0.0130, 0), (0.0165, 0.004), (0.0165, 0.017), (0.0125, 0.022), (0.0060, 0.0245)], "iron", 12, cap=(True, False))
    k.lathe(
        0,
        0,
        0.1230,
        [(0.0060, 0), (0.0060, 0.034), (0.0110, 0.040), (0.0118, 0.044), (0.0118, 0.058), (0.0098, 0.062)],
        "iron",
        12,
        cap=(False, True),
        on=[C("steel")],
    )
    k.ball(0, 0, 0.1895, 0.0092, "steel", 10, 5)
    k.rod((0.010, 0, 0.1710), (0.021, 0, 0.1710), 0.0030, "steel", 6, caps=False)
    with k.at(0.0205, 0, 0.1710, ry=90):
        k.lathe(0, 0, 0, [(0.0068, 0), (0.0080, 0.0015), (0.0080, 0.0085), (0.0066, 0.0100)], "green", 9)
    with k.at(0, -0.0105, 0.2080, rx=-10):  # 手机往后仰 10 度
        PW, PH = 0.0704, 0.1415
        k.plate(rrect(PW, PH, 0.0100, 4, 0, PH / 2), -0.0043, 0.0043, "white", 0.0016)
        k.decal("f", 0, -0.0047, 0.0728, 0.0612, 0.1078, "black")
        with k.lit(0.90):
            k.decal("f", 0, -0.0051, 0.0728, 0.0596, 0.1061, S("ph_screen"))
        k.decal("f", 0, -0.0048, 0.0098, 0.0118, 0.0118, "grey", poly=circle(0.5, 12))
        k.decal("f", 0, -0.0052, 0.0098, 0.0094, 0.0094, "offwhite", poly=circle(0.5, 12))
        k.decal("f", 0, -0.0056, 0.0098, 0.0036, 0.0036, "grey", poly=rrect(1, 1, 0.25, 1))
        k.decal("f", 0, -0.0048, 0.1342, 0.0140, 0.0022, "slate", poly=rrect(1, 1, 0.16, 1))
        k.decal("f", -0.0128, -0.0048, 0.1342, 0.0026, 0.0026, "void", poly=circle(0.5, 6))
        k.box(PW / 2 + 0.0004, 0, 0.1010, 0.0016, 0.0034, 0.0110, "steel", 0, "l")
        [k.box(-PW / 2 - 0.0004, 0, z, 0.0016, 0.0034, 0.0088, "steel", 0, "r") for z in (0.0960, 0.1080)]
        with k.at(-0.0225, 0.0043, 0.1275, rx=-90):
            k.lathe(0, 0, 0, [(0.0058, 0), (0.0058, 0.0014), (0.0044, 0.0017)], "steel", 10, cap=(False, True))
            k.decal("t", 0, 0, 0.0022, 0.0072, 0.0072, "void", poly=circle(0.5, 10))
            k.decal("t", 0.0006, 0.0008, 0.0027, 0.0026, 0.0026, "blue", poly=circle(0.5, 6))
        k.decal("k", -0.0110, 0.0048, 0.1275, 0.0034, 0.0034, "lemon", poly=circle(0.5, 6))
        sakura(k, "k", 0.0190, 0.0049, 0.0260, 0.0115, "pink", "rose", 10)
        # 夹子：两边的钩子包住手机，中间一根横梁
        for s in (-1, 1):
            with k.at(0, 0, 0, mx=s < 0):
                k.ext(JAW, 0.0560, 0.0820, "iron", 0.0014, "z")
                k.box(0.0366, -0.0088, 0.0590, 0.0066, 0.0018, 0.0200, "green", 0.0004, "k")
        k.box(0, 0.0104, 0.0590, 0.0500, 0.0072, 0.0200, "iron", 0.0020, "lr")
        k.box(0, 0.0125, -0.0040, 0.0110, 0.0080, 0.0650, "iron", 0.0020, "t")
        k.lathe(0, 0.0125, -0.0135, [(0.0036, 0), (0.0036, 0.0040), (0.0056, 0.0070), (0.0056, 0.0105)], "steel", 8, cap=(False, True))
    k.lamp(0, -0.10, 0.27, "#CFE6FF", 0.9)
