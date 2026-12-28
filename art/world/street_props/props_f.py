"""神社长桌饭的桌子：桌布、旧木头桌面、小碎花油布、课桌涂鸦。约定同 props_a、props_e，印刷面在 atlas_f。
桌面高度就是清单里的高度：人坐长边两侧，腿那一块（离地 0.55 米以内）没有横档。"""

import math
from functools import lru_cache
import numpy as np
from mathutils import Vector
import atlas_f
from kit import C, P, S, T, circle, fillet, rect, rrect
from props_a import prop

SIN, COS = (lambda a: math.sin(math.radians(a))), (lambda a: math.cos(math.radians(a)))
GAP = 0.0016  # 布贴着桌板的距离


# ---------------------------------------------------------------- 桌布：先算布怎么垂，再照着铺一层省面的网格
@lru_cache(None)
def hang(W, D, ov, rc, tb, wall, bend, steps, seed, clips=(), ripple=(0, 1), cell=0.0125, knob=0.010, pair=False):
    """W×D 的桌板铺一张四边各长出 ov 的布。位置约束法，写法同 props_e.drape：只有加减乘除和开方，每步取整。
    桌面那一块钉住不动；wall 是四边最多能飘出去多远（外框的一半）；clips 是夹子夹住的地方 [(x, y)]。
    pair：前后两边各挑折得干净的那个角（左前、右后），左右镜像着用，右前角例外。返回 (布边半宽, 半深, 网格)，高度从桌面算。"""
    A, B = W / 2 + ov, D / 2 + ov
    nu, nv = round(2 * A / cell), round(2 * B / cell)
    X, Y = np.meshgrid(np.linspace(-A, A, nu + 1), np.linspace(-B, B, nv + 1))
    rng = np.random.default_rng(seed)
    Q = np.stack([X, Y, 0.003 * rng.random(X.shape)], -1)
    pin = (np.abs(X) <= W / 2 - 0.013) & (np.abs(Y) <= D / 2 - 0.013)
    home = np.stack([X, Y, 0 * X], -1)
    Q[pin] = home[pin]
    pn = pin[..., None]
    lu, lv = 2 * A / nu, 2 * B / nv
    dg = math.sqrt(lu * lu + lv * lv)
    al, BN = slice, []
    n, m = nu + 1, nv + 1

    def pairs(axis_len, d, p, step):  # 起点切片，两头都不出界
        cnt = (axis_len - d - p + step - 1) // step
        return al(p, p + cnt * step, step), al(p + d, p + d + cnt * step, step)

    al_ = al(None)
    for p in (0, 1):
        i0, i1 = pairs(n, 1, p, 2)
        j0, j1 = pairs(m, 1, p, 2)
        BN += [((al_, i0), (al_, i1), lu, 1.0), ((j0, al_), (j1, al_), lv, 1.0)]
        BN += [((j0, al(0, n - 1)), (j1, al(1, n)), dg, 0.35), ((j0, al(1, n)), (j1, al(0, n - 1)), dg, 0.35)]
    for p in range(4):
        i0, i1 = pairs(n, 2, p, 4)
        j0, j1 = pairs(m, 2, p, 4)
        BN += [((al_, i0), (al_, i1), 2 * lu, bend), ((j0, al_), (j1, al_), 2 * lv, bend)]
    ro, hz = 0.007, tb / 2
    pinch = np.zeros(X.shape, bool)
    for cx, cy in clips:
        far_ = np.abs(X - cx) if abs(cy) > abs(cx) else np.abs(Y - cy)
        out = np.abs(Y) - D / 2 if abs(cy) > abs(cx) else np.abs(X) - W / 2
        same = Y * cy > 0 if abs(cy) > abs(cx) else X * cx > 0
        pinch |= (far_ < 0.021) & same & (out > -0.02) & (out < 0.046)
    corner = [(al(0, k_), al(0, q_)) for k_, q_ in ((round((ov + 0.02) / lv), round((ov + 0.02) / lu)),)]
    k_, q_ = corner[0][0].stop, corner[0][1].stop
    corner = [(sj, si) for sj in (al(0, k_), al(m - k_, m)) for si in (al(0, q_), al(n - q_, n))]
    gi, gj = [g.reshape(-1) for g in np.meshgrid(al and np.arange(q_), np.arange(k_))]
    apart = np.maximum(np.abs(gi[:, None] - gi), np.abs(gj[:, None] - gj)) > 1
    old = Q.copy()
    for step in range(steps):
        t = min(1, max(0, step / steps * 2.4 - 0.7))  # 先让布自然垂下来，再从外往里收到外框
        wx, wy = A + (wall[0] - A) * t, B + (wall[1] - B) * t
        vel = (Q - old) * 0.955
        old = Q.copy()
        Q = Q + vel
        Q[..., 2] -= 9.8 / 14400
        for it in range(12):
            for a, b, ln, w_ in BN:
                e = Q[b] - Q[a]
                l = np.sqrt((e * e).sum(-1)) + 1e-12
                g = (0.5 * w_ * (l - ln) / l)[..., None] * e
                Q[a] += g
                Q[b] -= g
            # 桌板：平面是圆角矩形，上下棱倒圆
            px, py = np.abs(Q[..., 0]) - (W / 2 - rc), np.abs(Q[..., 1]) - (D / 2 - rc)
            ox, oy = np.maximum(px, 0), np.maximum(py, 0)
            ln = np.sqrt(ox * ox + oy * oy)
            in_ = ln < 1e-9
            l1 = np.where(in_, 1, ln)
            nx, ny = np.where(in_, px > py, ox / l1), np.where(in_, px <= py, oy / l1)
            a_ = ln + np.minimum(np.maximum(px, py), 0) - rc + ro
            b_ = np.abs(Q[..., 2] + GAP + hz) - hz + ro
            pa, pb = np.maximum(a_, 0), np.maximum(b_, 0)
            l2 = np.sqrt(pa * pa + pb * pb)
            deep = l2 < 1e-9
            l3 = np.where(deep, 1, l2)
            dist = l2 + np.minimum(np.maximum(a_, b_), 0) - ro
            na, nb = np.where(deep, a_ > b_, pa / l3), np.where(deep, a_ <= b_, pb / l3)
            hit = np.maximum(GAP - dist, 0)[..., None]
            N_ = np.stack([na * nx * np.sign(Q[..., 0]), na * ny * np.sign(Q[..., 1]), nb * np.sign(Q[..., 2] + GAP + hz)], -1)
            Q += N_ * hit
            old = np.where(hit > 0, old + (Q - old) * 0.3, old)
            if clips:  # 夹子压着的地方不许离开桌边
                lim = np.stack([np.minimum(np.abs(Q[..., 0]), W / 2 + GAP) * np.sign(Q[..., 0]), np.minimum(np.abs(Q[..., 1]), D / 2 + GAP) * np.sign(Q[..., 1])], -1)
                Q[..., :2] = np.where(pinch[..., None], lim, Q[..., :2])
            Q[..., 0] = np.clip(Q[..., 0], -wx, wx)
            Q[..., 1] = np.clip(Q[..., 1], -wy, wy)
            if it % 6 == 5:  # 角上的布折过来不穿过自己
                for sl in corner:
                    R_ = Q[sl].reshape(-1, 3)
                    e = R_[:, None] - R_
                    l = np.sqrt((e * e).sum(-1)) + 1e-12
                    Q[sl] += (e * (np.where(apart, np.maximum(knob - l, 0), 0) / l * 0.35)[..., None]).sum(1).reshape(Q[sl].shape)
            Q = np.where(pn, home, Q)
        Q = np.round(Q, 9)
    if pair:
        M_ = Q[:, ::-1] * (-1, 1, 1)
        t = np.clip(Y / 0.16 + 0.5, 0, 1)
        t = (t * t * (3 - 2 * t))[..., None]  # 短边正中是直着垂的，两半在这儿接上
        at, Q = sampler(A, B, Q), np.where((X > 0)[..., None], M_ + (Q - M_) * t, Q + (M_ - Q) * t)
        near = np.maximum(W / 2 - X, D / 2 + Y)  # 右前角改用左前角转 90 度的，折口朝前，背光面里不会漏进一条碎光
        for j, i in zip(*np.where(near < 0.22)):
            g = at(-(W / 2 - Y[j, i] - D / 2), -(D / 2 + X[j, i] - W / 2))
            t = min(1, max(0, (near[j, i] - 0.11) / 0.11))
            g = np.array((W / 2 - g.y - D / 2, g.x + W / 2 - D / 2, g.z))
            Q[j, i] = g + (Q[j, i] - g) * t * t * (3 - 2 * t)
    for ax, U_, C_, half in ((1, X, Y, D / 2), (0, Y, X, W / 2)):  # 直着垂的那几段，布边轻轻起伏
        o_ = (W if ax else D) / 2
        t = np.clip((np.abs(C_) - half) / ov, 0, 1)
        mid = np.clip((o_ - 0.10 - np.abs(U_)) / 0.10, 0, 1)
        s_ = U_ / ripple[1] + np.where(C_ > 0, 0.37, 0)
        s_ = 2 * np.abs(s_ - np.floor(s_ + 0.5))
        Q[..., ax] += np.sign(C_) * ripple[0] * t * mid * mid * (3 - 2 * mid) * s_ * s_ * (3 - 2 * s_)
    return A, B, np.round(Q, 5)


def sampler(A, B, Q):
    """布上任意一点（摊平时的坐标）现在在哪儿：网格上做 Catmull-Rom 插值。"""
    m, n = Q.shape[:2]

    def w(t):
        return (-0.5 * t + t * t - 0.5 * t**3, 1 - 2.5 * t * t + 1.5 * t**3, 0.5 * t + 2 * t * t - 1.5 * t**3, -0.5 * t * t + 0.5 * t**3)

    def at(x, y):
        u, v = (x + A) / (2 * A) * (n - 1), (y + B) / (2 * B) * (m - 1)
        i, j = min(n - 2, max(0, int(u))), min(m - 2, max(0, int(v)))
        wu, wv = w(u - i), w(v - j)
        out = np.zeros(3)
        for b in range(4):
            for a in range(4):
                out += wu[a] * wv[b] * Q[min(m - 1, max(0, j - 1 + b)), min(n - 1, max(0, i - 1 + a))]
        return Vector(map(float, out))

    return at


def spread_cloth(k, sk, W, D, H, args, rows, nl, ns, nc, th=0.0016, under=1, turn=False):
    """铺桌布。rows 是一圈圈的位置（前几圈按米，从桌边算；后面按剩下的比例），nl/ns/nc 是半条长边、半条短边、一个角分几段。
    花样是四分之一张：默认左右上下对称着拼，turn 是转着拼（方布用，看不出对称）。"""
    ov, rc = args[0], args[1]
    A, B = W / 2 + ov, D / 2 + ov
    if k.far:  # 远景：桌面四块，四边各垂一片
        for sx in (-1, 1):
            for sy in (-1, 1):
                with k.at(0, 0, H, s=(sx, sy, 1)):
                    a, b, h = W / 2 + 0.008, D / 2 + 0.008, ov
                    uv = lambda x, y: (x / A, y / B)
                    k.quad([(0, 0, 0), (a, 0, 0), (a, b, 0), (0, b, 0)], sk, [uv(0, 0), uv(a, 0), uv(a, b), uv(0, b)], f=1)
                    k.quad([(a, 0, 0), (a + 0.006, 0, -h), (a + 0.006, b + 0.006, -h), (a, b, 0)], sk, [uv(a, 0), uv(A, 0), uv(A, b), uv(a, b)], f=1)
                    k.quad([(a, b, 0), (a + 0.006, b + 0.006, -h), (0, b + 0.006, -h), (0, b, 0)], sk, [uv(a, b), uv(a, B), uv(0, B), uv(0, b)], f=1)
        return
    at = sampler(*hang(W, D, *args))
    IN = 0.014  # 第一圈在桌边往里这么多，正好还平着
    cx, cy = W / 2 - rc, D / 2 - rc
    col = []  # 一整圈的列：(内圈点, 布边点)，逆时针，从右边中点起
    grade = lambda i, n: 1 - (1 - i / n) ** 1.5  # 越靠角越密

    def quarter():
        q = [((W / 2 - IN, cy * grade(i, ns)), (A, cy * grade(i, ns))) for i in range(ns)]
        for i in range(nc + 1):
            a = math.pi / 2 * i / nc
            t = 2 * i / nc
            hem = (A, cy + (B - cy) * t) if t <= 1 else (cx + (A - cx) * (2 - t), B)
            q.append(((cx + (rc - IN) * math.cos(a), cy + (rc - IN) * math.sin(a)), hem))
        return q + [((cx * grade(i, nl), D / 2 - IN), (cx * grade(i, nl), B)) for i in range(nl - 1, -1, -1)]

    q1 = quarter()
    col += q1
    col += [((-a[0], a[1]), (-b[0], b[1])) for a, b in q1[::-1]][1:]
    col += [((-a[0], -a[1]), (-b[0], -b[1])) for a, b in q1][1:]
    col += [((a[0], -a[1]), (b[0], -b[1])) for a, b in q1[::-1]][1:-1]
    n, nq = len(col), len(q1) - 1
    V, flat = [], []
    for r in rows:
        for a, b in col:
            L_ = math.hypot(b[0] - a[0], b[1] - a[1])
            t = (r[0] / L_) if isinstance(r, tuple) else (0.045 / L_) + (1 - 0.045 / L_) * r
            p = (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)
            flat.append(p)
            V.append(at(*p) + Vector((0, 0, H)))
    for i in range(n):
        V[i].z = H
    m = len(rows)

    def uv(i, sx, sy):
        x, y = sx * flat[i][0] / A, sy * flat[i][1] / B
        if turn and sx * sy < 0:
            x, y = y, x
        return min(1, max(0, x)), min(1, max(0, y))

    F = []
    quad = [(1, 1), (-1, 1), (-1, -1), (1, -1)]
    o = len(V)
    V.append(Vector((0, 0, H)))
    flat.append((0, 0))
    for c in range(4):  # 桌面平的一块，按四分之一张来贴
        idx = [o] + [(c * nq + i) % n for i in range(nq + 1)]
        F.append((idx, sk, [uv(i, *quad[c]) for i in idx], (1, 1), False))
    for j in range(m - 1):
        for i in range(n):
            q = [j * n + i, (j + 1) * n + i, (j + 1) * n + (i + 1) % n, j * n + (i + 1) % n]
            F.append((q, sk, [uv(a, *quad[i // nq]) for a in q], (1, 1), False))
    # 里面只做靠下边的几圈
    base = len(V)
    for j in range(m - 1 - under, m):
        for i in range(n):
            a, b = V[j * n + (i + 1) % n] - V[j * n + i - 1 + (n if i == 0 else 0)], V[min(m - 1, j + 1) * n + i] - V[(j - 1) * n + i]
            V.append(V[j * n + i] - b.cross(a).normalized() * th)
    for j in range(under):
        for i in range(n):
            q = [base + j * n + i, base + j * n + (i + 1) % n, base + (j + 1) * n + (i + 1) % n, base + (j + 1) * n + i]
            f0 = [(m - 1 - under + j + e) * n + g for e, g in ((0, i), (0, (i + 1) % n), (1, (i + 1) % n), (1, i))]
            F.append((q, sk, [uv(a, *quad[i // nq]) for a in f0], (1, 1), False))
    for i in range(n):
        a, b = (m - 1) * n + i, (m - 1) * n + (i + 1) % n
        F.append(([a, base + under * n + i, base + under * n + (i + 1) % n, b], sk, [(0, 0)] * 4, (th, th), True))
    k.emit(V, F, sm=80)


def foot(k, x, y, r, sk="black"):
    k.lathe(x, y, 0, [(r, 0), (r + 0.0015, 0.004), (r + 0.0005, 0.022), (r - 0.003, 0.026)], sk, 8, cap=(False, True))


# ---------------------------------------------------------------- 折叠长桌
@prop("table_fold", "折叠长桌（格子桌布）", (1.80, 0.60, 0.70), "mid")
def _(k):
    H, W, D = 0.700, 1.756, 0.556
    k.rbox(0, 0, H - 0.0420, W - 0.012, D - 0.012, 0.038, "offwhite", 0.030, 3, 0.006, skip="t", f=1)
    k.ext(rrect(W - 0.09, D - 0.09, 0.02, 2), H - 0.0440, H - 0.040, "grey_l", 0, "z", skip="t")  # 板底一圈加强筋
    spread_cloth(k, P("tf_cloth"), W, D, H, (0.132, 0.032, 0.036, (0.900, 0.300), 0.035, 330, 3, (), (0.009, 0.36), 0.0125, 0.010, True), [(0,), (0.010,), (0.018,), (0.026,), 0.0, 0.32, 0.66, 1.0], 9, 3, 16)
    Z = H - 0.044
    for s in (-1, 1):
        with k.at(0, 0, 0, mx=s < 0):
            top, bot = 0.640, 0.722  # 腿往外撇一点
            at = lambda z: bot + (top - bot) * z / Z
            for y in (-0.205, 0.205):
                k.tube([(at(0.012), y, 0.012), (at(Z - 0.012), y, Z - 0.012)], 0.0145, "offwhite", 8, f=1, fn=4)
                foot(k, at(0), y, 0.0175)
                k.tube([(at(0.575), y, 0.575), (at(0.612), y, 0.612)], 0.0170, "steel_d", 8)  # 接头的套箍
            k.rod((at(0.594), -0.205, 0.594), (at(0.594), 0.205, 0.594), 0.0115, "offwhite", 6, caps=False, f=1)
            k.rod((top, -0.232, Z - 0.014), (top, 0.232, Z - 0.014), 0.0085, "steel_d", 6)  # 转轴，两头穿在底板的耳朵里
            for y in (-0.205, 0.205):
                for q in (-1, 1):
                    k.plate(rrect(0.050, 0.042, 0.010, 2, top, Z - 0.019), y + q * 0.0215 - 0.002, y + q * 0.0215 + 0.002, "zinc", 0)
            # 撑杆：两根斜着收到中间的滑扣上，扣松开腿就能折进去
            for q in (-1, 1):
                k.tube([(at(0.594), q * 0.110, 0.594), (0.430, q * 0.030, 0.634), (0.330, q * 0.030, 0.6395)], 0.0070, "steel", 5)
                k.tube([(at(0.594), q * 0.110 - 0.013, 0.594), (at(0.594), q * 0.110 + 0.013, 0.594)], 0.0150, "steel_d", 6)
            k.box(0.405, 0, 0.621, 0.040, 0.092, 0.024, "blue", 0.005)
            k.box(0.310, 0, Z - 0.0275, 0.052, 0.110, 0.028, "zinc", 0.004, "t")


# ---------------------------------------------------------------- 老木饭桌
def straw_runner(k, L_, B, z, th, sk):
    """草编桌旗：平铺，四个四分之一拼成一条，两头带草穗。"""
    for sx in (-1, 1):
        for sy in (-1, 1):
            with k.at(0, 0, z, s=(sx, sy, 1)):
                a, b = L_ / 2, B / 2
                k.quad([(0, 0, th), (a, 0, th), (a, b, th), (0, b, th)], sk, f=1)
                k.quad([(a, 0, 0), (a, b, 0), (a, b, th), (a, 0, th)], "straw", dims=(B, th))
                k.quad([(a, b, 0), (0, b, 0), (0, b, th), (a, b, th)], "straw", dims=(L_, th))
        n = 17
        for i in range(n):
            y = (i - (n - 1) / 2) * (B - 0.012) / (n - 1)
            g, tw = 0.030 + k.rng.uniform(-0.004, 0.005), k.rng.uniform(-0.005, 0.005)
            x0, x1 = sx * L_ / 2, sx * (L_ / 2 + g)
            q = [(x0, y - 0.0036, z + th * 0.9), (x1, y - 0.0026 + tw, z + th * 0.55), (x1, y + 0.0026 + tw, z + th * 0.55), (x0, y + 0.0036, z + th * 0.9)]
            if sx < 0:
                q = q[::-1]
            k.quad(q, C("straw" if i % 3 else "kraft_l"))


@prop("table_home", "老木饭桌（草编桌旗）", (1.20, 0.80, 0.74), "mid")
def _(k):
    H, th = 0.740, 0.0016
    Z = H - th  # 木头桌面；桌旗再高出这一点点
    WD, WM, WL = T("t_wood_d"), T("t_wood"), T("t_wood_l")
    k.ext(rrect(1.20, 0.80, 0.055, 5), Z - 0.034, Z, WM, 0.009, "z", seg=2, b0=0.006, on={"t": P("tf_home")}, f=1)
    straw_runner(k, 1.000, 0.280, Z, th, P("tf_run"))
    # 裙板：下沿起一道弧
    zt, zb = Z - 0.034, 0.602
    arch = lambda w: [(-w / 2, zt), (-w / 2, zb), (-w / 2 + 0.06, zb), (-w / 2 + 0.13, zb + 0.022), (w / 2 - 0.13, zb + 0.022), (w / 2 - 0.06, zb), (w / 2, zb), (w / 2, zt)]
    LX, LY = 0.520, 0.322
    for s in (-1, 1):
        k.plate(arch(0.980), s * LY - 0.011, s * LY + 0.011, WD, 0.003, skip="t", f=1)
        with k.at(s * LX, 0, 0, rz=90):
            k.plate(arch(0.584), -0.011, 0.011, WD, 0.003, skip="t", f=1)
    # 正面一只小抽屉
    y = -LY - 0.011
    k.box(0, y + 0.004, 0.6315, 0.330, 0.016, 0.0665, WM, 0.004, "k")
    k.box(0, y + 0.0005, 0.6265, 0.342, 0.002, 0.0755, "cocoa", 0, "k")
    with k.at(0, y - 0.0040, 0.6650, rx=90):
        k.lathe(0, 0, 0, [(0.0095, 0), (0.0070, 0.004), (0.0070, 0.009), (0.0135, 0.014), (0.0135, 0.019), (0.0085, 0.024)], "brass", 10, cap=(False, True))
    # 四条腿：上粗下细，脚磨圆了；有一条垫着折起来的硬纸
    for sx in (-1, 1):
        for sy in (-1, 1):
            shim = sx > 0 and sy < 0
            z0 = 0.0075 if shim else 0
            with k.at(sx * LX, sy * LY, zt, s=(1, 1, -1)):
                k.box(0, 0, 0, 0.072, 0.072, zt - z0, WM, 0.008, "b", tx=0.026, ty=0.026, f=1)
            for ax in (0, 1):  # 榫头的木销，露在腿外侧
                for q in (0.625, 0.678):
                    t = 0.0360 - 0.013 * (zt - q) / zt
                    if ax:
                        k.bolt("l" if sx < 0 else "r", sx * (LX + t - 0.0010), sy * LY, q, 0.0062, "wood_l", 0.0024)
                    else:
                        k.bolt("f" if sy < 0 else "k", sx * LX, sy * (LY + t - 0.0010), q, 0.0062, "wood_l", 0.0024)
            if shim:
                with k.at(sx * LX + 0.004, sy * LY - 0.006, 0, rz=14):
                    k.box(0, 0, 0, 0.078, 0.062, 0.0040, "kraft_l", 0.0008)
                    k.box(0.004, 0.002, 0.0038, 0.068, 0.056, 0.0040, "kraft", 0.0008, "b")


# ---------------------------------------------------------------- 方桌：小碎花油布，不锈钢夹子
def clip(k, H, edge, w=0.036):
    """桌布夹：一条厚钢片弯过桌沿，两侧折起一道亮的翻边，下口往外撇，末端卷成小圆筒。局部坐标：桌边朝 -y，边在 y=-edge。"""
    if k.far:
        return
    e, t0, t1, rim = -edge - 0.0030, 0.0013, 0.0030, 0.0036  # 中间薄，两侧翻边高
    path = [(e + 0.036, H), (e + 0.006, H), (e + 0.0015, H - 0.002), (e - 0.0005, H - 0.007), (e - 0.0030, H - 0.020), (e + 0.0004, H - 0.040), (e - 0.0085, H - 0.0535)]
    n = len(path)

    def out(t):
        q = []
        for i, p in enumerate(path):  # 往外加厚
            a, b = path[max(0, i - 1)], path[min(n - 1, i + 1)]
            dy, dz = b[0] - a[0], b[1] - a[1]
            l = math.hypot(dy, dz)
            q.append((p[0] + dz / l * t, p[1] - dy / l * t))
        return q

    lo, hi, x = out(t0), out(t1), w / 2
    V = [Vector((a, y, z)) for a, q in ((-x, path), (-x, hi), (rim - x, lo), (x - rim, lo), (x, hi), (x, path)) for y, z in q]
    F, deep, lite = [], C("steel_d"), C("steel")
    for i in range(n - 1):
        for j in range(6):  # 左侧面、左翻边、中间、右翻边、右侧面、贴布的里面
            a, b = j * n + i, (j + 1) % 6 * n + i
            F.append(([a, a + 1, b + 1, b], lite if j in (1, 3) else deep, None, (0.01, 0.01), j in (1, 3)))
    F.append(([j * n for j in range(6)], lite, None, (w, t1), True))
    k.emit(V, F, sm=24)
    y, z = path[-1][0] - 0.0030, path[-1][1] - 0.0028
    k.rod((-x - 0.0015, y, z), (x + 0.0015, y, z), 0.0046, "steel", 6)


CLIPS = [(-0.235, -1), (0.235, -1), (-0.235, 1), (0.235, 1)]


@prop("table_oil", "方桌（小碎花油布）", (0.90, 0.90, 0.78), "mid")
def _(k):
    W = 0.858
    H = 0.780 - 0.0020  # 油布面；夹子的翻边再高 3 毫米
    WD, WM = T("t_wood_d"), T("t_wood")
    k.rbox(0, 0, H - 0.0300, W - 0.012, W - 0.012, 0.026, WM, 0.026, 3, 0.005, skip="t", f=1)
    h = W / 2
    pins = tuple((x, s * h) for x, s in CLIPS) + tuple((s * h, y) for y, s in CLIPS)
    spread_cloth(k, P("tf_oil"), W, W, H, (0.121, 0.028, 0.026, (0.450, 0.450), 0.16, 330, 8, pins, (0, 1), 0.0125, 0.010, True), [(0,), (0.010,), (0.018,), (0.026,), 0.0, 0.34, 0.67, 1.0], 6, 6, 14, under=2, turn=True)
    zt = H - 0.0300
    for a in range(4):
        with k.at(0, 0, 0, rz=90 * a):
            for x in (-0.235, 0.235):
                with k.at(x, 0, 0):
                    clip(k, H, h)
            k.box(0, -0.352, zt - 0.074, 0.660, 0.020, 0.074, WD, 0.003, "lrt", f=1)  # 裙板，藏在油布后面
    for sx in (-1, 1):
        for sy in (-1, 1):
            x, y = sx * 0.357, sy * 0.357
            with k.at(x, y, zt, s=(1, 1, -1)):
                k.box(0, 0, 0, 0.058, 0.058, zt - (0 if k.far else 0.060), WM, 0.006, "b", tx=0.0165, ty=0.0165, f=1)
            with k.at(x, y, 0.112, s=(1, 1, -1)):  # 腿脚蘸过一截白漆，和小板凳是一家的
                k.box(0, 0, 0, 0.0465, 0.0465, 0.112, "offwhite", 0.005, "b", tx=0.0025, ty=0.0025, f=1)
            for q in (0.560, 0.615):
                k.bolt("f" if sy < 0 else "k", x, y + sy * (0.0282 - 0.009 * (zt - q) / zt), q, 0.0058, "wood_d", 0.0024)


# ---------------------------------------------------------------- 两张旧课桌拼的矮桌
def school_desk(k, face, body, frame, stuff):
    """一张课桌：木桌面、铁皮桌肚（口朝 +y，也就是背面）、方管腿。"""
    H, WL = 0.620, T("t_wood_l")
    k.ext(rrect(0.5470, 0.5940, 0.020, 3), H - 0.021, H, WL, 0.004, "z", on={"t": P(face)}, f=1)
    LX, LY = 0.243, 0.262
    for sx in (-1, 1):
        for sy in (-1, 1):
            k.box(sx * LX, sy * LY, 0.020, 0.027, 0.027, H - 0.041, frame, 0.004, "tb", f=1)
            k.box(sx * LX, sy * LY, 0, 0.034, 0.034, 0.036, "black", 0.005)  # 橡胶脚套
        k.box(sx * LX, 0, 0.572, 0.024, 0.498, 0.027, frame, 0.003, "fkt")
    k.box(0, -LY, 0.572, 0.460, 0.024, 0.027, frame, 0.003, "lrt")
    # 桌肚：薄铁皮折的，口沿卷了一道边
    x, y0, y1, z0, z1, t = 0.2270, -0.2440, 0.2560, 0.4640, 0.5985, 0.0050
    k.box(0, (y0 + y1) / 2, z0, 2 * x, y1 - y0, t, body, 0.002, f=1)
    for s in (-1, 1):
        k.box(s * (x - t / 2), (y0 + y1) / 2, z0 + 0.002, t, y1 - y0 - 0.0006, z1 - z0 - 0.002, body, 0, "tb", f=1)
    k.box(0, y0 + t / 2 + 0.0003, z0 + 0.002, 2 * x - 0.002, t, z1 - z0 - 0.002, body, 0, "lrtb", f=1)
    k.tube(fillet([(-x + 0.003, y1, z1 - 0.002), (-x + 0.003, y1, z0 + 0.003), (x - 0.003, y1, z0 + 0.003), (x - 0.003, y1, z1 - 0.002)], 0.014, 3), 0.0052, "steel", 6, caps=False)
    for i in range(5):  # 正面冲出来的一排透气槽
        k.decal("f", (i - 2) * 0.066, y0 - 0.0004, 0.5300, 0.040, 0.011, "void", poly=rrect(1, 1, 0.24, 2))
    for sx in (-1, 1):  # 铆钉
        for z in (0.488, 0.556):
            k.bolt("f", sx * 0.205, y0 + 0.0004, z, 0.0052, "steel", 0.0022)
    stuff(z0 + t)


@prop("table_low", "两张旧课桌拼的矮桌", (1.10, 0.60, 0.62), "mid")
def _(k):
    def left(z):
        with k.at(-0.070, 0.090, z, rz=172):
            k.box(0, 0, 0, 0.180, 0.240, 0.012, "paper", 0.0015, on={"t": P("tf_note")})
        with k.at(-0.060, 0.082, z + 0.012, rz=190):
            k.box(0, 0, 0, 0.180, 0.240, 0.010, "paper", 0.0015, "b", on={"t": P("tf_note")})
        with k.at(0.125, 0.130, z + 0.0225, rz=8):  # 铅笔盒
            k.rbox(0, 0, -0.0225, 0.072, 0.200, 0.045, "coral", 0.016, 3, 0.006)
            k.box(0, 0, 0.0215, 0.006, 0.160, 0.002, "cream", 0, "b")

    def right(z):
        with k.at(0.080, 0.080, z, rz=184):
            k.box(0, 0, 0, 0.180, 0.240, 0.014, "paper", 0.0015, on={"t": P("tf_note")})
        for a, c, y in ((78, "yellow", 0.200), (84, "green", 0.160)):  # 两支铅笔
            with k.at(-0.110, y, z + 0.0046, rz=a, rx=90):
                k.lathe(0, 0, -0.075, [(0, 0), (0.0044, 0.016), (0.0044, 0.140), (0.0044, 0.152)], c, 6, cap=(False, True), on=[C("kraft_l"), None, C("pink")])
        with k.at(-0.060, 0.120, z, rz=20):  # 橡皮
            k.box(0, 0, 0, 0.046, 0.024, 0.015, "white", 0.003, "b")
            k.box(-0.006, 0, 0, 0.030, 0.0266, 0.0166, "blue", 0.001, "b")

    with k.at(-0.2757, -0.0030, 0):
        school_desk(k, "tf_desk_a", "sky", "steel_d", left)
    with k.at(0.2757, 0.0030, 0):
        school_desk(k, "tf_desk_b", "mint", "steel_d", right)
    # 靠在一起的两条腿拿麻绳捆住，免得坐下时走开
    for y in (-0.262, 0.262):
        for i, z in enumerate((0.300, 0.3085, 0.317)):
            d = 0.0022 * (i - 1)
            pts = [(-0.0490, y - 0.0195, z), (0.0490, y - 0.0195, z + d), (0.0490, y + 0.0195, z), (-0.0490, y + 0.0195, z - d)]
            k.tube(pts, 0.0044, "kraft_l", 5, closed=True)
    k.ball(0.004, -0.2860, 0.3085, 0.0095, "kraft_l", 7, 5)
    for s in (-1, 1):
        k.tube([(0.004, -0.2880, 0.3080), (0.004 + s * 0.016, -0.2920, 0.297), (0.004 + s * 0.022, -0.2900, 0.268)], 0.0036, "kraft_l", 5)
