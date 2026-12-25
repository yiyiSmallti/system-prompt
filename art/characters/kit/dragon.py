"""ChatGPT 的龙的部分：两只角、两只尖耳朵、一对半收的小蝠翼、一条长尾巴。

    closet.outfit(dragon={}, ...)                   # 全套
    dragon.ears(st=脸的 Style)                      # 单要耳朵，接口同 ear.build；换上它就不要再留 ear 的两只

内部用厘米。角和耳朵用头的坐标 (x, d, z)（原点在下巴尖，d 朝前）；翅膀和尾巴用世界坐标 (x, y, z)，y 朝后。
"""
import os
from dataclasses import dataclass

import numpy as np
from PIL import Image, ImageDraw
from scipy.interpolate import CubicSpline, PchipInterpolator
from scipy.ndimage import distance_transform_edt, gaussian_filter

import ear as E
import head as H
import mesh
import parts as PT
from parts import Mat, Part

CHIN = 1.409
# 角的中轴：x, d, z, 前后左右的半径。根部埋进头里 2 厘米多
HORN = np.array([(6.4, -3.2, 13.8, 2.0), (8.9, -3.8, 15.6, 2.45), (10.75, -4.25, 17.8, 2.70), (11.15, -4.75, 20.2, 2.30),
                 (10.55, -5.35, 22.9, 1.85), (10.05, -6.05, 25.4, 1.42), (10.35, -7.0, 27.7, .95), (12.15, -8.6, 30.3, .0)])
# 尾巴的中轴：y, z, 左右半径, 前后半径。根在骨盆里，最低处离地 7 厘米多；末段压扁变宽，是箭头形的尖
TAIL = np.array([(3.0, 94.0, 2.7, 3.0), (6.8, 89.6, 3.7, 4.6), (10.6, 83.0, 4.3, 5.7), (14.8, 74.0, 4.7, 6.5), (18.8, 63.5, 4.9, 6.9), (21.4, 52.5, 4.95, 7.0),
                 (22.4, 42.0, 4.9, 6.9), (21.0, 32.0, 4.8, 6.6), (17.8, 23.6, 4.5, 5.9), (15.2, 16.4, 4.0, 4.7), (16.8, 10.9, 3.3, 3.5), (22.0, 9.4, 2.8, 2.7),
                 (27.4, 10.7, 2.2, 2.05), (30.8, 13.2, 3.85, 1.6), (33.6, 17.2, 2.5, 1.0), (34.2, 22.0, 0, 0)])
# 左翅的骨点（世界坐标厘米）：肩胛上的根、肘、腕、四根指骨的尖
WING = dict(root=(5.8, 7.4, 122.4), knob=(6.4, 12.0, 124.2), elbow=(12.0, 18.6, 135.6), wrist=(22.2, 18.6, 135.4),
            f1=(9.4, 20.0, 107.0), f2=(17.8, 27.6, 103.4), f3=(24.0, 26.0, 112.6), f4=(28.4, 21.0, 119.4))


# 坐着时尾巴每节绕 X 轴再转多少度（正数往后抬）：不转的话尾巴会从椅面下插进地里。飘动链以这个姿势为静止位置
SIT = (6, 14, 18, 20, 18, 6, -34, -28)


@dataclass(frozen=True)
class Style:
    horns: bool = True
    ears: bool = True
    wings: bool = True
    tail: bool = True
    skin: str = "#FFF5F1"                # 耳朵的肤色、背光色、墨线，和脸的 Style 保持一致
    skin_shade: str = "#EFCFD0"
    skin_ink: str = "#8C5A66"
    pale: str = "#F9F7FE"                # 鳞片、角、翼骨的本色
    lilac: str = "#EAE4F9"               # 折进去、转过去的地方
    deep: str = "#CDC2EA"                # 鳞缝、环沟
    line: str = "#AEA2D6"
    film: str = "#E7E0F8"                # 翼膜
    film_low: str = "#F0EBFC"
    shade: str = "#D8D0EF"               # 背光色（乘在贴图上）
    ink: str = "#5B5392"
    ridges: int = 10                     # 角上有几圈棱
    ridge: float = .085                  # 棱多高，占半径的比例
    spikes: int = 15                     # 背脊的刺
    spike: float = 6.0                   # 最长的刺（厘米）
    fins: float = 3.3                    # 背脊两侧那两排小刺的长度，0 不做
    chain: int = 8                       # 尾巴的飘动链几节
    wing: float = 1.0                    # 翅膀大小
    size: int = 2048


def rgb(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], np.float32) / 255


def ramp(x, a, b):
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def unit(v):
    v = np.asarray(v, float)
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)


def along(keys, n, dens=None):
    """过关键点的光滑曲线（前三列是位置，其余列跟着插值），按弧长取 n 行；dens(s) 给疏密。返回 (行, 每行的弧长)。"""
    K = np.asarray(keys, float)
    d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(K[:, :3], axis=0), axis=1) ** .7)])
    u = np.linspace(0, d[-1], 1200)
    P = np.column_stack([CubicSpline(d, K[:, :3], bc_type="natural")(u), PchipInterpolator(d, K[:, 3:])(u)])
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P[:, :3], axis=0), axis=1))])
    w = np.ones_like(s) if dens is None else dens(s / s[-1])
    c = np.concatenate([[0], np.cumsum(.5 * (w[1:] + w[:-1]) * np.diff(s))])
    t = np.interp(np.linspace(0, c[-1], n) if np.isscalar(n) else np.asarray(n) * c[-1], c, s)
    return np.column_stack([np.interp(t, s, P[:, i]) for i in range(P.shape[1])]), t


def frames(P, first):
    """沿曲线平行移动的标架：切向 T、法向 N（从 first 起）、副法向 B。"""
    T = unit(np.gradient(P, axis=0))
    N = np.zeros_like(P)
    n = np.asarray(first, float)
    for i in range(len(P)):
        n = unit(n - T[i] * (n @ T[i]))
        N[i] = n
    return T, N, np.cross(T, N)


def skin_rings(R):
    """(m, n+1, 3) 的圈（首尾同位，贴图在那里断开）铺成面，两头收成点或者敞着。法线朝外。"""
    m, n = R.shape[:2]
    n -= 1
    F = [[i * (n + 1) + j, i * (n + 1) + j + 1, (i + 1) * (n + 1) + j + 1, (i + 1) * (n + 1) + j] for i in range(m - 1) for j in range(n)]
    v = R.reshape(-1, 3)
    c = v[np.array(F)]
    a = np.cross(c[:, 2] - c[:, 0], c[:, 3] - c[:, 1])
    mid = np.repeat(R[:-1, :-1].mean(1) + R[1:, :-1].mean(1), n, 0) / 2
    return v, F if (a * (c.mean(1) - mid)).sum() > 0 else mesh.flip(F)


def close(v, f, uv, m, n, end):
    """把首圈（end=0）或末圈（-1）收到圈心一个点，稍微往外探一点。"""
    o, k = (m - 1) * (n + 1) if end else 0, len(v)
    near = o - n - 1 if end else n + 1
    c = v[o:o + n].mean(0)
    way = any(q[i] == o and q[i + 1] == o + 1 for q in f for i in range(len(q) - 1))
    g = [[o + j + 1, o + j, k] if way else [o + j, o + j + 1, k] for j in range(n)]
    return np.concatenate([v, (c + (c - v[near:near + n].mean(0)) * .3)[None]]), f + g, np.concatenate([uv, uv[o:o + n + 1].mean(0)[None]])


def tube(keys, n, seg, first, uvbox, dens=None, bump=None, cap=(False, True)):
    """粗细渐变的管子。keys 每行 (x,y,z,r)。uvbox 是贴图里的 (u0,v0,u1,v1)，u 绕圈、v 沿长。"""
    q, s = along(keys, n, dens)
    P, r = q[:, :3], np.maximum(q[:, 3], .02)
    T, N, B = frames(P, first)
    a = np.linspace(0, 2 * np.pi, seg + 1)
    k = r[:, None] * (np.ones((len(q), seg + 1)) if bump is None else bump(s / s[-1], a))
    R = P[:, None] + (N[:, None] * np.cos(a)[None, :, None] + B[:, None] * np.sin(a)[None, :, None]) * k[..., None]
    R[:, -1] = R[:, 0]
    v, f = skin_rings(R)
    u0, v0, u1, v1 = uvbox
    uv = np.stack(np.broadcast_arrays(u0 + (u1 - u0) * a / (2 * np.pi), (v0 + (v1 - v0) * s / s[-1])[:, None]), -1).reshape(-1, 2)
    for on, end in zip(cap, (0, -1)):
        if on:
            v, f, uv = close(v, f, uv, len(q), seg, end)
    return outward(v, f), uv, s, q


def outward(v, f):
    import body
    return v, body.outward(v, f)


def bezier(a, c, b, n):
    t = np.linspace(0, 1, n)[:, None] if np.isscalar(n) else np.asarray(n)[:, None]
    a, b, c = (np.asarray(x, float) for x in (a, b, c))
    return (1 - t) ** 2 * a + 2 * t * (1 - t) * c + t * t * b


# ---- 角 ----------------------------------------------------------------------------------------------
HORN_END = .80                                                                  # 棱做到全长的几成，往上是光滑的尖


def horn_rows(st):
    """每圈棱四行：沟、鼓起、最高、沿。棱越往上越密。"""
    g = np.linspace(0, 1, st.ridges + 1) ** .90 * (HORN_END - .10) + .10
    rows, lift = [0, .05], [0, 0]
    for a, b in zip(g[:-1], g[1:]):
        for u, h in ((0, -.75), (.22, .35), (.62, 1.0), (.90, .80)):
            rows.append(a + (b - a) * u), lift.append(h)
    return np.array(rows + [g[-1], .85, .90, .94, .975, 1.0]), np.array(lift + [-.5, 0, 0, 0, 0, 0]), g


def horns(st):
    rows, lift, _ = horn_rows(st)
    K = HORN.copy()
    K[-1, 3] = .10

    def bump(t, a):                                                             # 棱朝外、朝后那面高，贴着头那面平
        side = .62 + .38 * np.cos(a - .35)
        return 1 + (lift * ramp(t, 0, .16) * st.ridge * (1.15 - .4 * t))[:, None] * side[None]
    (v, f), uv, _, _ = tube(K, rows, 16, (1, 0, 0), (0, 0, 1, 1), bump=bump)
    q, g = mesh.mirror_x(v, f)
    V, F = mesh.join([(v, f), (q, g)])
    return Part("dragon_horns", H.world(V, CHIN), flip_d(F), "dragon_horn", np.concatenate([uv, uv]), .0011, st.ink, bones={"Head": np.ones(len(V))})


def flip_d(F):
    """(x, d, z) 换成 (x, -y, z) 是一次镜像，面要跟着翻。"""
    return mesh.flip(F)


def paint_horn(st, path, n=1024):
    y, x = np.mgrid[0:n, 0:n].astype(np.float32)
    a, t = (x + .5) / n * 2 * np.pi, 1 - (y + .5) / n
    _, _, g = horn_rows(st)
    rng = np.random.default_rng(3)
    t = t + .006 * np.sin(a + .6) + .0025 * np.sin(3 * a)                       # 环线微微歪，不像车出来的
    i = np.clip(np.searchsorted(g, t.ravel()).reshape(t.shape) - 1, 0, len(g) - 2)
    u = (t - g[i]) / (g[i + 1] - g[i])
    on = (t > g[0]) & (t < g[-1])
    col = np.ones((n, n, 3), np.float32) * rgb(st.pale)

    def lay(m, c):
        nonlocal col
        col = col + (rgb(c) - col) * np.clip(m, 0, 1)[..., None]
    lay(.75 * ramp(t, .22, .02), st.lilac)
    lay(.85 * ramp(t, .74, 1.0), st.deep)
    wave = .30 + .07 * np.sin(5 * a + i * 2.1) + .05 * np.sin(9 * a + i)
    lay(on * .80 * ramp(u, wave, wave - .05), st.lilac)                         # 每圈下半截压在上一圈的影子里
    lay(on * .55 * ramp(u, .12, .05), st.deep)
    lay(on * .9 * np.clip(1.4 - np.minimum(u, 1 - u) * (g[i + 1] - g[i]) * n / 2.2, 0, 1), st.line)
    lay(on * .45 * ramp(u, .60, .68) * ramp(u, .90, .84) * (np.sin(4 * a + i * 1.7) > .1), "#FFFFFF")
    for _ in range(46):                                                         # 竖着的短裂纹
        a0, t0, l = rng.uniform(0, 2 * np.pi), rng.uniform(.02, .9), rng.uniform(.02, .055)
        d = np.abs(np.angle(np.exp(1j * (a - a0 - (t - t0) * 2)))) * n / 6.28
        lay(.55 * np.clip(1.2 - d / 1.3, 0, 1) * (t > t0) * (t < t0 + l), st.line)
    return save(col, path)


# ---- 尾巴 --------------------------------------------------------------------------------------------
SCALES = 10                                                                     # 绕一圈几片鳞


def tail_curve(n=240):
    K = np.column_stack([np.zeros(len(TAIL)), TAIL])
    return along(K, n)


def tail_rows():
    """网格的 76 圈，和贴图断开的那一圈。拐弯和箭头那段密一点。"""
    n = 76
    q, s = along(np.column_stack([np.zeros(len(TAIL)), TAIL]), n, lambda t: 1 + .7 * ramp(t, .60, .72) + .5 * ramp(t, .82, .95))
    return q, s, int(np.argmin(np.abs(s / s[-1] - .5)))


def tail_weights(s, st):
    """沿长度的位置 -> {第几节: 权重}，和骨盆那份。相邻两节在关节前后各半节里过渡。"""
    s0, L = tail_joints(st)
    q = np.clip((s - s0[0]) / (s0[1] - s0[0]) + .5, 0, st.chain)
    lo = np.clip(np.floor(q), 0, st.chain - 1).astype(int)
    k = ramp(q - lo, 0, 1)
    W = np.zeros((len(s), st.chain + 1))
    i = np.arange(len(s))
    W[i, lo] += 1 - k
    W[i, np.minimum(lo + 1, st.chain)] += k
    return W


def tail_joints(st):
    q, s = tail_curve()
    a = np.interp(-88.5, -q[:100, 2], s[:100])                                  # 链子从裙子里、骨盆下沿起
    return np.linspace(a, s[-1], st.chain + 1), s[-1]


def tail(st):
    seg = 20
    q, s, cut = tail_rows()
    n = len(q)
    P, L = q[:, :3], s[-1]
    T = unit(np.gradient(P, axis=0))
    X, D = np.array([1.0, 0, 0]), np.stack([0 * T[:, 0], -T[:, 2], T[:, 1]], -1)       # D：背脊那面
    a = np.linspace(-np.pi, np.pi, seg + 1)                                     # 0 是背脊，接缝在肚子上
    rx, ry = np.maximum(q[:, 3], .05), np.maximum(q[:, 4], .05)
    flat = ramp(s / L, .86, .92)
    sn, cs = np.sin(a), np.cos(a)
    # 背脊微微起棱，肚子略平；箭头那段两侧收成薄刃
    up = np.where(cs > 0, 1 + .07 * np.exp(-(a / .38) ** 2), .93)
    side = np.repeat(sn[None], n, 0)
    high = np.sign(cs) * np.abs(cs) ** (1 + .7 * flat[:, None])
    R = P[:, None] + X * (rx[:, None] * side)[..., None] + D[:, None] * (ry[:, None] * high * up)[..., None]
    R[:, -1] = R[:, 0]
    g = tail_uv(st)
    V, F, U, S = [], [], [], []
    for i0, i1 in ((0, cut), (cut, n - 1)):
        o = sum(len(x) for x in V)
        r = R[i0:i1 + 1]
        v, f = skin_rings(r)
        uv = np.stack(np.broadcast_arrays(g["u"](a, i0 == cut), g["v"](s[i0:i1 + 1, None], i0 == cut)), -1).reshape(-1, 2)
        sv = np.repeat(s[i0:i1 + 1], seg + 1)
        if i0 == cut:
            v, f, uv = close(v, f, uv, len(r), seg, -1)
            sv = np.append(sv, L)
        V.append(v), F.extend([[k + o for k in x] for x in f]), U.append(uv), S.append(sv)
    V, U, S = np.concatenate(V), np.concatenate(U), np.concatenate(S)
    W = tail_weights(S, st)
    out = [chained("dragon_tail", V, F, U, W, st, .0011)]
    v, f, uv, w = spikes(st, q, s, D)
    out.append(chained("dragon_spikes", v, f, uv, w, st, .0009))
    return out


def pose_tail(arm, turns=SIT):
    """给尾巴的飘动骨摆姿势，坐姿用。"""
    from mathutils import Matrix
    import bpy
    for i, a in enumerate(turns):
        b = arm.pose.bones[f"tail_{i}"]
        h = b.head.copy()
        b.matrix = Matrix.Translation(h) @ Matrix.Rotation(np.radians(a), 4, "X") @ Matrix.Translation(-h) @ b.matrix
        bpy.context.view_layer.update()


def chained(name, v, f, uv, W, st, ink):
    s0, _ = tail_joints(st)
    q, s = tail_curve()
    pts = np.column_stack([np.interp(s0, s, q[:, i]) for i in range(3)]) * .01
    sp = dict(name="tail", parent="Hips", points=[tuple(map(float, p)) for p in pts], w={i: W[:, i + 1] for i in range(st.chain)},
              feel=dict(kind="tail", stiff=.62, drag=.34, gravity=.05, radius=.045, limit=24))
    return Part(name, v * .01, f, "dragon_tail", uv, ink, st.ink, bones={"Hips": W[:, 0]}, springs=[sp])


def spikes(st, q, s, D):
    """背脊的刺：扁扁的弯刃，底边埋进皮里，往后倒。中间一排大的，两侧各一排小的，和大的错开半格。"""
    L = s[-1]
    out = []

    def one(at, ang, length, half, wide):
        i = lambda c: np.array([np.interp(at, s, c[:, k]) for k in range(c.shape[1])])
        c, d = i(q), unit(i(D))
        t = np.array([0, d[2], -d[1]])                                          # 沿尾巴往尖上
        n = unit(d * np.cos(ang) / c[4] + np.array([1.0, 0, 0]) * np.sin(ang) / c[3])
        base = c[:3] + d * c[4] * np.cos(ang) * (1.04 if ang == 0 else 1) + np.array([1.0, 0, 0]) * c[3] * np.sin(ang)
        b = np.cross(n, t)
        rows, uv = [], []
        for k, z in enumerate((0, .32, .72)):
            m = base - n * .45 + (n * .74 * z + t * (.10 * z + .62 * z * z)) * length * (1.06)
            h, w = half * (1 - z) ** .82 + .02, wide * (1 - z) ** .7 + .02
            lean = t * half * .15 * z
            rows.append(np.stack([m - t * h + lean, m + b * w, m + t * h * .86 + lean, m - b * w, m - t * h + lean]))
            uv.append(np.stack([[0, .5, 1, .5, 0], np.full(5, z)], -1))
        v, f = skin_rings(np.array(rows))
        tip = base - n * .45 + (n * .74 + t * .72) * length * 1.06 + t * half * .15
        v, f, uv = close(v, f, np.concatenate(uv), 3, 4, -1)
        v[-1], uv[-1] = tip, (.5, 1)
        v, f = outward(v, f)
        x0, y0, x1, y1 = SPIKE_UV
        uv = uv * [x1 - x0, y1 - y0] + [x0, y0]
        out.append((v, f, uv, np.full(len(v), at)))
    z0 = np.interp(-74.6, -q[:40, 2], s[:40])                                   # 第一根刚好在裙摆上沿里面
    z1 = L * .735
    at = np.linspace(z0, z1, st.spikes)
    big = PchipInterpolator([0, .12, .45, .75, 1], [.62, .95, 1.0, .72, .30])
    for k, x in enumerate(at):
        g = float(big(k / (st.spikes - 1))) * (1 + .05 * np.sin(k * 2.3))
        one(x, 0, st.spike * g, 2.35 * g ** .7, .62)
    if st.fins:
        step = at[1] - at[0]
        grow = PchipInterpolator([0, .35, .62, .85, 1], [.0, .40, 1.0, .90, .40])
        for k, x in enumerate(at[:-1] + step / 2):
            g = float(grow(k / (st.spikes - 2)))
            if g < .5:                                                          # 太小的看着像沾上去的碎屑
                continue
            for e in (1, -1):
                one(x, e * .92, st.fins * g, 1.6 * g ** .6, .42)
    n = np.cumsum([0] + [len(o[0]) for o in out])
    return (np.concatenate([o[0] for o in out]), [[i + k for i in x] for o, k in zip(out, n) for x in o[1]], np.concatenate([o[2] for o in out]),
            tail_weights(np.concatenate([o[3] for o in out]), st))


SPIKE_UV = (.930, .860, .995, .995)


def tail_uv(st):
    """两条竖着并排：前半条在左、后半条在右，u 绕圈、v 沿长。每条都占满高度的 K。"""
    _, s, c = tail_rows()
    L, C = s[-1], s[c] / s[-1]
    K = max(C, 1 - C)
    w, m = .452, .004
    return dict(u=lambda a, two: m + (w + 2 * m) * two + (a + np.pi) / (2 * np.pi) * w,
                v=lambda s, two: 1 - m - (np.asarray(s) / L - C * two) / K * (1 - 2 * m), w=w, m=m, L=L, C=C, K=K)


def paint_tail(st, path):
    n = st.size
    g = tail_uv(st)
    q, s = tail_curve(1200)
    r = np.maximum((q[:, 3] + q[:, 4]) / 2, 1.1)
    lat = np.concatenate([[0], np.cumsum(np.diff(s) / (r[1:] * .98))])          # 鳞的长度跟着粗细走，菱形的胖瘦才一致
    img = np.ones((n, n, 3), np.float32) * rgb(st.lilac)
    rng = np.random.default_rng(8)
    tint = rng.uniform(0, 1, (64, 512)).astype(np.float32)
    y = (np.arange(n, dtype=np.float32) + .5) / n
    for two in (False, True):
        x0, x1 = int(g["u"](-np.pi, two) * n) - 5, int(g["u"](np.pi, two) * n) + 5
        X = (np.arange(x0, x1) + .5) / n
        a = ((X - g["u"](-np.pi, two)) / g["w"] * 2 * np.pi - np.pi)[None].astype(np.float32)
        S = ((y - g["m"]) / (1 - 2 * g["m"]) * g["K"] + g["C"] * two) * g["L"]
        S = np.clip(S, 0, g["L"])
        A, Z = a / (2 * np.pi) * SCALES, np.interp(S, s, lat)[:, None].astype(np.float32)
        rr = np.interp(S, s, r)[:, None]
        wob = .035 * np.sin(A * 4.1 + Z * 2.7)
        p, k = A + Z + wob, A - Z + wob
        i, j = np.floor(p), np.floor(k)
        fp, fk = p - i, k - j
        cm = rr * .62                                                           # 一格大约多少厘米（垂直鳞边量）
        e = np.minimum(np.minimum(fp, 1 - fp), np.minimum(fk, 1 - fk)) * cm      # 离鳞边多少厘米
        down = np.minimum(1 - fp, fk) * cm                                      # 离这片鳞朝尾尖那两条边
        top = np.minimum(fp, 1 - fk) * cm                                       # 离被上一片压住的那两条边
        t = (S / g["L"])[:, None]
        col = np.ones((n, x1 - x0, 3), np.float32) * rgb(st.pale)

        def lay(m, c):
            nonlocal col
            m = np.broadcast_to(np.clip(m, 0, 1), col.shape[:2])
            col = col + (rgb(c) - col) * m[..., None]
        key = tint[(i.astype(int) % SCALES + 40) % 64, (i - j).astype(int) % 512]
        lay(.55 * ramp(np.abs(a), 1.25, 2.6) * np.ones_like(t), st.lilac)       # 两侧往肚子转过去的地方
        lay(.35 * (key > .62), st.lilac)
        lay(.40 * (key < .16), "#FFFFFF")
        lay(.62 * ramp(top, .42 + .22 * key, .36 + .22 * key), st.lilac)        # 上一片鳞压下来的影子，边是硬的
        lay(.55 * ramp(down, .30, .24) * ramp(down, .09, .13), "#FFFFFF")       # 鳞尖内侧一线亮边
        lay(.95 * ramp(e, .085, .030), st.deep)
        lay(.55 * ramp(e, .040, .010) * ramp(down, .08, .04), st.line)
        lay(.75 * ramp(np.abs(a), .50, .36) * ramp(np.abs(fp - .5) + np.abs(fk - .5), .52, .40) * (t < .70), "#FFFFFF")
        lay(.42 * ramp(t, .16, .04), st.deep)                                   # 裙子里
        lay(.30 * ramp(t, .84, 1.0), st.deep)
        img[:, x0:x1] = col
    # 刺：根部浅，尖和两边深一点，中间一道脊
    x0, y0, x1, y1 = (int(v * n) for v in (SPIKE_UV[0], 1 - SPIKE_UV[3], SPIKE_UV[2], 1 - SPIKE_UV[1]))
    Y, X = np.mgrid[y0 - 6:y1 + 6, x0 - 6:x1 + 6]
    z, u = 1 - (Y + .5 - y0) / (y1 - y0), (X + .5 - x0) / (x1 - x0)
    c = np.ones((*z.shape, 3), np.float32) * rgb(st.pale)
    for m, h in ((.8 * ramp(z, .30, .16), st.lilac), (.75 * ramp(z, .62, .95), st.deep), (.45 * (u > .5), st.lilac), (.8 * ramp(np.abs(u - .5), .05, .02) * ramp(z, .95, .5), "#FFFFFF")):
        c = c + (rgb(h) - c) * np.clip(m, 0, 1)[..., None]
    img[y0 - 6:y1 + 6, x0 - 6:min(x1 + 6, n)] = c[:, :min(x1 + 6, n) - x0 + 6]
    return save(img, path)


# ---- 翅膀 --------------------------------------------------------------------------------------------
PANEL = {"a": (.008, .508, .492, .992), "b": (.508, .508, .992, .992), "c": (.008, .008, .492, .492), "d": (.508, .128, .992, .492)}
BONE = (.508, .008, .992, .110)


def wing_bones(st):
    """左翅的骨点和指骨曲线。指骨都往后鼓，收着也有张力。"""
    k = {n: np.array(v, float) for n, v in WING.items()}
    r = k["root"]
    k = {n: r + (v - r) * st.wing for n, v in k.items()}
    e, w = k["elbow"], k["wrist"]
    bow = dict(f1=(e, (9.8, 24.4, 125.0), k["f1"]), f2=(e, (20.2, 31.0, 125.0), k["f2"]), f3=(w, (25.6, 27.4, 126.0), k["f3"]), f4=(w, (30.4, 21.6, 129.5), k["f4"]))
    return k, {n: (a, r + (np.array(c, float) - r) * st.wing, b) for n, (a, c, b) in bow.items()}


def wing(st):
    k, fing = wing_bones(st)
    e, w = k["elbow"], k["wrist"]
    z = st.wing
    M = []                                                                      # (v, f, uv, 属于哪块：0 臂 1 肘以外)

    def rod(keys, n, seg, first=(0, 1, 0), dens=None, cap=(True, True), part=1):
        (v, f), uv, s, q = tube(keys, n, seg, first, BONE, dens, cap=cap)
        M.append((v, f, uv, np.full(len(v), part)))
    mid = (k["knob"] + e) / 2 + np.array([-.7, 1.5, .2]) * z
    arm = [(*k["root"], 2.9 * z), (*(k["root"] * .5 + k["knob"] * .5), 2.25 * z), (*k["knob"], 1.62 * z), (*(k["knob"] * .7 + mid * .3), 1.30 * z), (*mid, 1.02 * z), (*(mid * .25 + e * .75), 1.0 * z), (*e, 1.20 * z), (*(e + (e - mid) * .16), .55 * z)]
    rod(arm, 17, 10, part=0)
    top = (e + w) / 2 + np.array([0, .6, -1.5]) * z
    rod([(*(e - (w - e) * .05), .5 * z), (*(e * .9 + w * .1), .98 * z), (*top, .74 * z), (*(e * .14 + w * .86), .86 * z), (*w, 1.05 * z), (*(w + (w - top) * .13), .5 * z)], 12, 8)
    for p, d, r in ((e, (-.4, .9, 3.6), .86), (w, (1.0, .3, 3.5), .80)):       # 肘和腕上各一只弯爪，根上带一圈节
        d = np.array(d) * z
        rod([(*(p - d * .10), r * z * .8), (*(p + d * .22), r * z * 1.05), (*(p + d * .34), r * z * .74), (*(p + d * .72 + np.array([.25, .0, 0])), r * z * .42), (*(p + d + np.array([1.0, .5, 0]) * z), .05)], 9, 7, first=(0, 1, 0))
    for n, (a, c, b) in fing.items():
        q = bezier(a, c, b, 9)
        rad = np.interp(np.linspace(0, 1, 9), [0, .06, .16, .5, .9, 1], [.75, .74, .46, .34, .18, .05]) * z
        rod(np.column_stack([q, rad]), 12, 7, first=(0, 1, 0))
    # 翼膜：四片，每片在两根骨之间，下沿是往上拱的弧
    armq = bezier(e, mid, k["knob"], 9)
    side = {n: bezier(*v, 9) for n, v in fing.items()}
    bar = bezier(e, top, w, 9)
    apex = {"a": e, "b": e, "c": (e + w) / 2, "d": w}
    for name, A, B, arch, topline, puff in (("a", armq, side["f1"], .36, None, .8), ("b", side["f1"], side["f2"], .30, None, 1.3), ("c", side["f2"], side["f3"], .30, bar, 1.1), ("d", side["f3"], side["f4"], .30, None, .7)):
        M.append((*film(name, A, B, arch, topline, puff * z, apex[name]), None))
    V = np.concatenate([m[0] for m in M])
    n = np.cumsum([0] + [len(m[0]) for m in M])
    F = [[i + o for i in x] for m, o in zip(M, n) for x in m[1]]
    U = np.concatenate([m[2] for m in M])
    # 权重：根埋在背里跟胸口，臂一节，肘以外一节；臂上那片膜跟着离哪根骨近
    axis, a0 = e - k["knob"], k["knob"]
    t = ((V - a0) @ axis) / (axis @ axis)
    far = np.linalg.norm(V - (a0 + np.clip(t, 0, 1)[:, None] * axis), axis=1)
    W1 = np.concatenate([np.full(len(m[0]), -1.0) if m[3] is None else m[3] for m in M])
    loose = ramp(far, .8 * z, 7 * z)
    W1 = np.where(W1 < 0, loose, np.where(W1 == 0, ramp(t, .90, 1.10), 1.0))
    root = ramp(np.linalg.norm(V - k["root"], axis=1), 4.2 * z, 2.2 * z) * (W1 < .5)
    out = []
    for sgn, tag in ((1, "l"), (-1, "r")):
        v, f = (V, F) if sgn > 0 else mesh.mirror_x(V, F)
        m = np.array([sgn, 1, 1])
        pts = [tuple(map(float, x * m * .01)) for x in (k["root"], e, (k["f2"] + k["f3"]) / 2)]
        sp = dict(name="wing_" + tag, parent="Spine2", points=pts, w={0: (1 - W1) * (1 - root), 1: W1 * (1 - root)},
                  feel=dict(kind="ribbon", stiff=.93, drag=.55, gravity=.0, radius=.012, limit=12))
        out.append(Part("dragon_wing_" + tag, v * .01, f, "dragon_wing", U.copy(), .0010, st.ink, bones={"Spine2": root}, springs=[sp]))
    return out


def film(name, A, B, arch, topline, puff, apex, nu=8, nv=8, thick=.12):
    """两根骨之间的一片膜，前后两层合成一个薄壳。A、B 从上到下；往身前那侧鼓，骨头因此凸在背后。"""
    v = np.linspace(.05 if topline is None else 0, 1, nv + 1)
    u = np.linspace(0, 1, nu + 1)
    u = .5 + .5 * np.sign(2 * u - 1) * np.abs(2 * u - 1) ** .75      # 两头密，弧脚才利落
    at = lambda C: np.stack([np.interp(v, np.linspace(0, 1, len(C)), C[:, i]) for i in range(3)], -1)
    a, b = at(A), at(B)
    P = a[:, None] * (1 - u)[None, :, None] + b[:, None] * u[None, :, None]
    low = P[-1]
    lift = (apex - (A[-1] + B[-1]) / 2) * (arch * np.clip(1 - (2 * u - 1) ** 2, 0, 1) ** .62)[:, None]
    P = P + (v[:, None] ** 1.35)[..., None] * lift[None]
    if topline is not None:
        q = np.stack([np.interp(u, np.linspace(0, 1, len(topline)), topline[:, i]) for i in range(3)], -1)
        P = P + (1 - v)[:, None, None] ** 1.5 * (q - (topline[:1] * (1 - u)[:, None] + topline[-1:] * u[:, None]))[None]
    N = unit(np.cross(np.gradient(P, axis=1), np.gradient(P, axis=0)))
    N *= np.sign((N * [0, 1.0, 0]).sum()) or 1
    P = P - N * (puff * np.sin(np.pi * u)[None] ** .8 * np.sin(np.pi * np.clip(v, 0, 1) ** .8 * .93)[:, None])[..., None]
    N = unit(np.cross(np.gradient(P, axis=1), np.gradient(P, axis=0)))
    N *= np.sign((N * [0, 1.0, 0]).sum()) or 1
    m, n = len(v), len(u)
    V = np.concatenate([(P + N * thick / 2).reshape(-1, 3), (P - N * thick / 2).reshape(-1, 3)])
    q = [[i * n + j, i * n + j + 1, (i + 1) * n + j + 1, (i + 1) * n + j] for i in range(m - 1) for j in range(n - 1)]
    c = V[np.array(q)]
    if (np.cross(c[:, 2] - c[:, 0], c[:, 3] - c[:, 1]) * N[:-1, :-1].reshape(-1, 3)).sum() < 0:
        q = mesh.flip(q)
    o = m * n
    F = q + [[k + o for k in x][::-1] for x in q]
    seen = {}
    for x in q:
        for i in range(4):
            seen[(x[i], x[(i + 1) % 4])] = 1
    F += [[b_, a_, a_ + o, b_ + o] for a_, b_ in seen if (b_, a_) not in seen]
    x0, y0, x1, y1 = PANEL[name]
    uv = np.stack(np.broadcast_arrays(x0 + (x1 - x0) * u[None], y1 - (y1 - y0) * v[:, None]), -1).reshape(-1, 2)
    return V, F, np.concatenate([uv, uv])


def paint_wing(st, path, n=1024):
    img = np.ones((n, n, 3), np.float32) * rgb(st.film)
    rng = np.random.default_rng(12)
    for name, (x0, y0, x1, y1) in PANEL.items():
        X0, X1, Y0, Y1 = int(x0 * n) - 5, int(x1 * n) + 5, int((1 - y1) * n) - 5, int((1 - y0) * n) + 5
        Y, X = np.mgrid[Y0:Y1, X0:X1].astype(np.float32)
        u, v = np.clip(((X + .5) / n - x0) / (x1 - x0), 0, 1), np.clip((y1 - 1 + (Y + .5) / n) / (y1 - y0), 0, 1)
        col = np.ones((*u.shape, 3), np.float32) * rgb(st.film)

        def lay(m, c):
            nonlocal col
            col = col + (rgb(c) - col) * np.clip(m, 0, 1)[..., None]
        lay(ramp(v, .22, 1.0), st.film_low)
        e = np.minimum(u, 1 - u)
        w = .13 + .05 * np.sin(v * 9 + ord(name))
        lay(.55 * ramp(e, w, w - .025) * ramp(v, 1.0, .55), st.deep)            # 骨头两侧往里凹的影子
        lay(.60 * ramp(v, .20, .04), st.deep)
        lay(.40 * ramp(np.abs(u - .47 - .10 * v), .16, .13) * ramp(v, .25, .45) * ramp(v, .95, .75), "#F6F2FD")       # 鼓起来的一片受光
        for _ in range(5):                                                      # 细细的筋，从骨头往外斜着分出去
            s0, v0, way = rng.choice([-1, 1]), rng.uniform(.18, .7), rng.uniform(.25, .5)
            d = u if s0 > 0 else 1 - u
            c = v0 + way * d + .03 * np.sin(d * 11)
            lay(.50 * np.clip(1.3 - np.abs(v - c) * n * (y1 - y0) / 1.6, 0, 1) * ramp(d, .48, .05), st.line)
        lay(.9 * ramp(v, .984, .994), st.line)
        img[Y0:Y1, X0:X1] = col
    x0, y0, x1, y1 = BONE
    X0, X1, Y0, Y1 = int(x0 * n) - 5, int(x1 * n) + 5, int((1 - y1) * n) - 4, int((1 - y0) * n) + 5
    Y, X = np.mgrid[Y0:Y1, X0:X1].astype(np.float32)
    u, t = ((X + .5) / n - x0) / (x1 - x0), np.clip((1 - (Y + .5) / n - y0) / (y1 - y0), 0, 1)
    a = u * 2 * np.pi                                                           # 0 朝后
    col = np.ones((*u.shape, 3), np.float32) * rgb(st.pale)
    for m, c in ((.8 * ramp(np.cos(a), .1, -.05), st.lilac), (.7 * ramp(np.abs(np.angle(np.exp(1j * (a - .25)))), .42, .34) * ramp(t, .02, .12), "#FFFFFF"),
                 (.55 * ramp(np.abs(t - .19), .018, .010), st.deep), (.45 * ramp(np.abs(t - .27), .014, .007), st.deep), (.5 * ramp(t, .86, 1.0), st.deep)):
        col = col + (rgb(c) - col) * np.clip(m, 0, 1)[..., None]
    img[Y0:Y1, X0:X1] = col
    return save(img, path)


# ---- 尖耳朵 ------------------------------------------------------------------------------------------
# 局部坐标同 ear.py：a 朝后、b 朝上、c 朝外（厘米）。每行：对应人耳轮廓上的角度, 外轮廓 (a,b), 耳轮里侧那条沟 (a,b)；从耳尖起绕一圈
RIM = np.array([(18, 11.8, 2.95, 9.0, 2.15), (26, 10.2, 2.93, 8.2, 2.27), (34, 8.2, 2.98, 6.8, 2.36), (43, 6.2, 3.04, 5.2, 2.43), (53, 4.2, 3.10, 3.6, 2.50), (66, 2.2, 3.10, 1.9, 2.52),
                (80, .7, 2.96, .6, 2.40), (92, -.3, 2.66, -.15, 2.12), (108, -.88, 2.06, -.62, 1.66), (128, -1.24, 1.2, -.94, .97), (165, -1.40, .2, -1.12, .17), (196, -1.34, -.45, -1.08, -.39),
                (230, -1.12, -1.2, -.92, -1.0), (248, -.92, -1.80, -.68, -1.42), (257, -.70, -2.12, -.50, -1.64), (270, -.20, -2.26, -.14, -1.74), (289, .60, -2.06, .50, -1.56),
                (304, 1.7, -1.68, 1.45, -1.18), (320, 3.5, -1.02, 2.95, -.58), (336, 5.7, -.16, 4.75, .12), (354, 8.1, .98, 6.8, 1.06), (371, 10.4, 2.16, 8.35, 1.80), (378, 11.8, 2.95, 9.0, 2.15)])
EARBOX = (-1.7, 12.1, -2.65, 3.45)                                              # 贴图范围；正面在上半张，背面在下半张
INNER = ((.18, .57), (.38, .625), (.60, .69), (.82, .755), (1.0, .80))          # 从耳甲腔边到沟：走几成、按人耳剖面算第几圈
OUTER = ((.38, .87), (.72, .94), (1.0, 1.0))


@dataclass(frozen=True)
class Ear:
    at: tuple = (6.74, -1.0, 6.62)       # 耳甲腔口的中心，同 ear.Ear
    tilt: float = -2                     # 负数：耳尖往上翘
    flare: float = 45                    # 往外张
    lean: float = 13
    relief: float = 1.0
    size: float = .88
    seg: int = 36


def _contours(phi):
    k = CubicSpline(RIM[:, 0], RIM[:, 1:])(phi)
    return k[:, :2], k[:, 2:]


def _phis(n):
    """按弧长和弯度分的角度，第一个正好是耳尖；贴着脸的前缘稀。"""
    p = np.linspace(RIM[0, 0], RIM[-1, 0], 2000)
    o, _ = _contours(p)
    d = np.gradient(o, axis=0)
    t = np.unwrap(np.arctan2(d[:, 1], d[:, 0]))
    s = .55 * np.linalg.norm(np.diff(o, axis=0), axis=1) + .75 * np.abs(np.diff(t))
    s *= 1 - .4 * E._span(p % 360)[2][1:]
    s = np.concatenate([[0], np.cumsum(s)])
    return np.interp(np.arange(n) / n * s[-1], s, p)


def _ear_grid(e):
    """局部坐标 (n,3)、面、(rho, phi, 背面吗)、朝外缘的方向。拓扑同 ear.grid，只是圈数多、外圈拉成尖的。"""
    phi = _phis(e.seg)
    n, W = e.seg, E._span(phi % 360)
    O, G = _contours(phi)
    d = np.stack([np.cos(np.radians(phi)), np.sin(np.radians(phi))], -1)
    C = E.MID + d * (E.outline(phi % 360) * .53)[:, None]                       # 耳甲腔的边，和人耳一样
    rings = [(E.MID + (C - E.MID) * r / .53, r) for r in (.20, .40, .53)]
    rings += [(C + (G - C) * t, r) for t, r in INNER] + [(G + (O - G) * t, r) for t, r in OUTER]
    share = np.stack([W[0], W[1] + W[2] + W[3]])
    pr = lambda r: np.array([np.interp(r, E.RHO, E.PROFILE[k]) for k in ("helix", "lobe")]) @ share
    far = lambda q: ramp(q[:, 0], .8, 11.8)
    bend = lambda q: -.55 * np.sin(np.pi * np.clip(q[:, 0] / 11.8, 0, 1)) + .25 * far(q)       # 整片往后兜一点，耳尖再翻出来
    P, tag = [np.array([[*E.MID, E.PROFILE["helix"][0]]])], [(0, 0, 0)]
    for q, r in rings:
        h = pr(r) * (1 - .35 * far(q)) * e.relief
        P.append(np.column_stack([q, h + bend(q)]))
        tag += [(r, a, 0) for a in phi]
    edge = P[-1][:, 2] - bend(O)
    for t, r, low in ((.10, .99, -.13), (.75, .85, -.30), (1.0, .75, -.46)):
        q = O + (G - O) * t
        P.append(np.column_stack([q, edge + low * (1 - .35 * far(q)) + bend(q)]))
        tag += [(r, a, 1) for a in phi]
    q = C + (G - C) * .15
    P.append(np.column_stack([q, edge - .80 + bend(q)]))
    tag += [(.52, a, 1) for a in phi]
    F = [[0, 1 + k, 1 + (k + 1) % n] for k in range(n)]
    for i in range(len(P) - 2):
        A, B = 1 + i * n, 1 + (i + 1) * n
        F += [[A + k, B + k, B + (k + 1) % n, A + (k + 1) % n] for k in range(n)]
    out = unit(O - G)
    return np.concatenate(P) * e.size, F, np.array(tag, float), np.concatenate([np.zeros((1, 2)), np.tile(out, (len(P) - 1, 1))]), len(rings)


def ear_point(a, b, c=0.0, e=None, side=1):
    """耳朵局部坐标 -> 世界坐标（米），给耳坠找位置。"""
    e = e or Ear()
    p = np.array(e.at) + np.array([a, b, c - .55 * np.sin(np.pi * np.clip(a / 11.8, 0, 1))]) * e.size @ E.axes(e)
    return H.world(p * [side, 1, 1], CHIN)


def _ear_uv(q, back):
    a0, a1, b0, b1 = EARBOX
    u, v = (q[:, 0] - a0) / (a1 - a0), (q[:, 1] - b0) / (b1 - b0) * .5
    return np.stack([u, v + (0 if back else .5)], -1)


def ears(b=None, st=None, ear=None):
    """[ear_L, ear_R]。接法照 ear.shape：前半边贴着脸长、外缘埋进去，背面的根埋进头里。st 给脸的 Style。"""
    import face as FC
    e = ear or Ear()
    fc = st if hasattr(st, "face") else FC.Style()
    ink = getattr(st, "skin_ink", None) or getattr(st, "ink", Style.skin_ink)
    L, F, tag, rim, m = _ear_grid(e)
    A = E.axes(e)
    p = np.array(e.at) + L @ A
    side = E.Side(fc.face)
    x = side.at(p[:, 1:])
    rho, phi, back = tag.T
    W = E._span(phi % 360)
    front, on, k = W[2] + W[3], back == 0, back > 0
    lift = W[2] * np.interp(rho, E.RHO, E.PROFILE["tragus"]) + W[3] * np.interp(rho, E.RHO, E.PROFILE["crus"])
    g = front * H._step(.18, .53, rho)
    p[:, 0] = np.where(on, p[:, 0] * (1 - g) + (x + lift / np.maximum(front, 1e-6)) * g, p[:, 0])
    low = x + .07
    p[:, 0] = np.where(on & (rho < .56), low + np.logaddexp(0, (p[:, 0] - low) / .05) * .05, p[:, 0])
    p[k, 0] = np.where(rho[k] < .7, np.minimum(p[k, 0], x[k] - .35), p[k, 0])
    p[k, 0] = p[k, 0] * (1 - front[k]) + np.minimum(p[k, 0], x[k] - .45) * front[k]
    # 明暗法线同 ear.py：正面当一片朝外的薄片，边上往外转，翻到背后接着转过去；贴脸的前缘用脸的法线
    rad = rim[:, :1] * A[0] + rim[:, 1:] * A[1]
    turn = np.radians(np.where(k, np.interp(rho, [.52, .80, .99], [150, 150, 95]), 34 * rho ** 3))[:, None]
    n = np.cos(turn) * A[2] + np.sin(turn) * rad
    g = (H._step(.45, .85, rho) * front)[:, None]
    n = unit(n * (1 - g) + side.normal(p[:, 1:]) * g)
    # 正面背面在外缘分成两片贴图
    s = e.seg
    a, c = 1 + (m - 1) * s, 1 + m * s
    v, nn, q = np.concatenate([p, p[a:a + s]]), np.concatenate([n, n[a:a + s]]), L[:, :2] / e.size
    F = [[len(p) + i - a if a <= i < c else i for i in f] if max(f) >= c else f for f in F]
    uv = np.concatenate([_ear_uv(q[:c], 0), _ear_uv(q[c:], 1), _ear_uv(q[a:c], 1)])
    out = []
    for sg, name in ((1, "ear_L"), (-1, "ear_R")):
        r = Part(name, H.world(v * [sg, 1, 1], CHIN), F if sg > 0 else mesh.flip(F), "dragon_ear", uv.copy(), .0007, ink, bones={"Head": np.ones(len(v))})
        r.normals = np.stack([sg * nn[:, 0], -nn[:, 1], nn[:, 2]], -1)
        out.append(r)
    return out


def paint_ear(st, path, n=1024):
    """乘在肤色上。贴脸的前缘是纯白，和脸皮接得上；耳轮里侧一道线，沟里、耳甲腔压一层红，耳尖透红。"""
    a0, a1, b0, b1 = EARBOX
    h = n // 2
    Y, X = np.mgrid[0:h, 0:n]
    a, b = a0 + (X + .5) / n * (a1 - a0), b1 - (Y + .5) / h * (b1 - b0)
    phi = np.linspace(RIM[0, 0], RIM[-1, 0], 600)
    O, G = _contours(phi)
    kx, ky = n / (a1 - a0), h / (b1 - b0)

    def dist(q):
        """到一条闭合轮廓的有号距离（厘米，里面为正）。"""
        im = Image.new("L", (n, h))
        ImageDraw.Draw(im).polygon([((x - a0) * kx, (b1 - y) * ky) for x, y in q], fill=255)
        m = np.array(im) > 127
        sp = (1 / ky, 1 / kx)
        return gaussian_filter(distance_transform_edt(m, sp) - distance_transform_edt(~m, sp), 1.2)
    do, dg = dist(O), dist(G)
    ph = np.degrees(np.arctan2(b - E.MID[1], a - E.MID[0]))
    R = E.outline(ph)
    hole = (E._curve(E.HOLE, ph) - np.hypot(a - E.MID[0], b - E.MID[1]) / R) * R
    px = 1 / kx
    face = np.ones((h, n, 3), np.float32)
    rear = np.ones((h, n, 3), np.float32)

    def tint(col, m, c):
        col *= 1 + (rgb(c) - 1) * np.clip(m, 0, 1)[..., None].astype(np.float32)
    front = ramp(a, .2, 1.4) + ramp(b, 1.3, 2.3) * ramp(a, -1.0, -.4) + ramp(b, -1.3, -1.9)        # 0：贴着脸的地方什么都不画
    front = np.clip(front, 0, 1)
    far = ramp(a, 3.0, 11.0)
    tint(face, front * ramp(do, .50, .0) * (.18 + .24 * far), "#F7BFB9")
    tint(face, .35 * ramp(a, 7.0, 11.8), "#F9CDC8")
    tint(face, front * .34 * ramp(dg, -px, px), "#F6D3CE")
    up = ramp(b - .27 * a, .55, .95)                                            # 上半边耳轮在沟里投的影子
    tint(face, front * .62 * ramp(dg, -px, px) * ramp(dg, .40 + .12 * up, .36 + .12 * up) * (.35 + .65 * up), "#EDBDBB")
    fold = np.abs(b - (.10 + .222 * a) + .10 * np.sin(a * .9))                  # 对耳轮：从耳甲腔往耳尖去的一道长折
    tint(face, .75 * np.clip((.055 * ramp(a, 7.8, 3.0) + px - fold) / (2 * px), 0, 1) * ramp(a, 1.1, 1.8) * ramp(a, 7.8, 6.5), "#C98A88")
    tint(face, .32 * ramp(fold, .30, .26) * (b < .10 + .222 * a - .02) * ramp(a, 1.3, 2.2) * ramp(a, 7.0, 5.0), "#EFC4C0")
    tint(face, .62 * np.clip(hole / (2.5 * px) + .5, 0, 1), "#EDC1BD")
    tint(face, .24 * np.clip(hole / (2.5 * px) + .5, 0, 1) * ramp(np.hypot((a + .62) / 1.0, (b + .22) / 1.25), .95, .30), "#D3978F")
    tint(face, .85 * np.clip((.020 + px - np.abs(hole)) / (2 * px), 0, 1) * ramp(np.abs(ph - 15), 80, 40), "#BE7E7C")
    w = .012 + .030 * ramp(a, .5, 3.5) * ramp(a, 9.5, 7.0)
    tint(face, front * .92 * np.clip((w + px - np.abs(dg)) / (2 * px), 0, 1) * np.where(up > .5, 1, ramp(a, 1.0, 3.0)), "#BE7C7E")
    tint(rear, .40 * ramp(do, .9, .1) + .3 * far, "#F6D0CB")
    return save(np.concatenate([1 - (1 - face) * .45, 1 - (1 - rear) * .6]), path)          # 耳朵里常在背光里，两层红叠起来会发橘


# ---- 对外 --------------------------------------------------------------------------------------------
def save(a, path):
    Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype("uint8"), "RGB").save(path)
    return path


def build(b=None, st=None, face=None):
    """face 给脸的 Style，耳朵就按那张脸的侧面贴合；不给用母版的脸（ChatGPT 的头形和母版一样）。"""
    st = st or Style()
    out = []
    if st.horns:
        out.append(horns(st))
    if st.ears:
        out += ears(st=face)
        for p in out[-2:]:
            p.ink_color = st.skin_ink
    if st.wings:
        out += wing(st)
    if st.tail:
        out += tail(st)
    return out


def mats(texdir, st=None):
    st = st or Style()
    os.makedirs(texdir, exist_ok=True)
    out = {}
    if st.horns:
        out["dragon_horn"] = Mat("#FFFFFF", st.shade, paint_horn(st, texdir + "/dragon_horn.png"), kind="leather")
    if st.ears:
        out["dragon_ear"] = Mat(st.skin, st.skin_shade, paint_ear(st, texdir + "/dragon_ear.png"), kind="skin")
    if st.wings:
        out["dragon_wing"] = Mat("#FFFFFF", st.shade, paint_wing(st, texdir + "/dragon_wing.png"), kind="leather")
    if st.tail:
        out["dragon_tail"] = Mat("#FFFFFF", st.shade, paint_tail(st, texdir + "/dragon_tail.png"), kind="leather")
    return out
