"""ChatGPT 的龙的部分：两只角、两只尖耳朵、背后两大两小的蝠翼、一条长尾巴。

    closet.outfit(dragon={}, ...)                   # 全套
    dragon.ears(st=脸的 Style)                      # 单要耳朵，接口同 ear.build；换上它就不要再留 ear 的两只

形状、线条、颜色都照 art/chatgpt/ 里的拆层图：角的中轴、粗细、环线是沿 horns、horn_side 量的；翅膀的边是照 wings 描的，贴图就是那张画；尾巴的鳞从 tail_l、tail_b 上拉直了贴。
坐标一律是头的坐标 (x 人物左侧, d 朝前, z 从下巴尖往上)，厘米，量的是设定图上的成品。翅膀跟胸口、尾巴跟骨盆走，穿到她身上还要按体型放缩一次，onto() 先反着算回母版。
"""
import functools
import os
from dataclasses import dataclass

import numpy as np
from PIL import Image, ImageDraw
from scipy.interpolate import CubicSpline, PchipInterpolator, RBFInterpolator
from scipy.ndimage import binary_dilation, binary_erosion, distance_transform_edt, gaussian_filter, map_coordinates

import art_chatgpt as ART
import ear as E
import head as H
import mesh
import parts as PT
from parts import Mat, Part

CHIN = 1.409
# 左角的中轴：x, d, z, 半径。根埋在鬓发里
HORN = np.array([(6.6, -.6, 14.4, 2.6), (7.9, -1.5, 15.9, 2.85), (9.1, -2.7, 17.1, 2.9), (10.1, -4.0, 18.5, 2.78), (10.6, -5.0, 20.1, 2.62), (10.4, -5.45, 21.6, 2.38),
                 (9.75, -5.6, 23.1, 2.05), (8.95, -5.6, 24.8, 1.72), (8.55, -5.75, 26.5, 1.40), (8.95, -6.3, 28.2, 1.0), (9.95, -7.3, 29.6, .58), (11.4, -8.8, 30.7, .05)])
RINGS = (.155, .267, .388, .484, .568, .658, .744, .828, .898)                  # 环线在全长的几成
# 尾巴的中轴：d, z, 左右半径, 前后半径，和它在 tail_l.jpg 上对着的一处（像素 x, y, 半宽）。从裙子后面出来往后荡，到脚跟后面折向后，贴着地翘起尖
TAIL = np.array([(-9.0, -57.0, 3.6, 4.0, 566, -30, 72), (-10.9, -61.0, 4.0, 4.5, 574, 5, 72), (-11.9, -66.7, 4.2, 5.1, 594, 100, 88), (-12.7, -72.8, 4.25, 5.5, 613, 200, 98), (-14.1, -78.8, 4.3, 5.5, 643, 300, 97),
                 (-16.0, -84.9, 4.3, 5.3, 679, 400, 90), (-17.8, -90.9, 4.3, 5.15, 710, 500, 86), (-19.2, -97.0, 4.3, 5.0, 735, 600, 83), (-20.0, -103.0, 4.25, 4.9, 749, 700, 81), (-20.2, -109.0, 4.2, 4.85, 750, 800, 80),
                 (-19.3, -115.1, 4.2, 4.8, 732, 900, 80), (-17.2, -120.8, 4.15, 4.8, 694, 995, 80), (-14.6, -125.2, 4.1, 4.7, 650, 1065, 80), (-12.5, -129.5, 4.0, 4.4, 600, 1105, 82), (-12.6, -133.6, 3.9, 3.9, 578, 1160, 70),
                 (-15.4, -136.4, 3.6, 3.4, 640, 1190, 60), (-19.5, -137.2, 3.2, 2.9, 720, 1200, 50), (-24.0, -137.0, 2.7, 2.4, 800, 1204, 44), (-28.5, -135.7, 2.2, 1.9, 880, 1194, 36), (-32.0, -133.0, 1.6, 1.4, 945, 1152, 26),
                 (-34.0, -129.2, 1.0, .8, 983, 1095, 9), (-34.0, -124.8, .05, .05, 979, 1066, 3)])
TAIL[2:, 2:4] *= 1.07
# 左边两片翅膀，像素都是 wings.jpg 的：edge 外形；bones 骨头的走线 (x, y, 半径)；depth 几处的 (x, z, d)，中间光滑地接过去；joints 飘动链的三个点 (x, z)；stalk 从翼根埋进背里的一截 (x, d, z)
WINGS = {
    "big": dict(edge=((460, 179), (453, 181), (438, 195), (420, 219), (404, 246), (384, 287), (364, 329), (352, 365), (343, 398), (334, 440), (327, 490), (323, 535), (323, 581), (327, 625), (332, 662), (340, 691), (345, 698), (347, 655), (352, 630), (358, 609), (367, 588),
                      (378, 571), (387, 562), (397, 557), (409, 559), (419, 567), (429, 577), (451, 612), (474, 648), (489, 665), (483, 645), (477, 625), (472, 595), (472, 553), (478, 516), (489, 479), (498, 458), (508, 440), (521, 422), (545, 402), (550, 392), (550, 381),
                      (546, 372), (538, 366), (523, 362), (506, 348), (491, 327), (480, 304), (469, 270), (467, 247), (463, 233), (462, 218), (466, 186)),
                bones=(((459, 188, 3), (455, 222, 9), (444, 258, 13), (400, 330, 10), (364, 420, 9), (344, 520, 8), (337, 610, 7), (344, 690, 2)), ((446, 262, 9), (437, 350, 6), (437, 450, 6), (449, 560, 5), (486, 660, 1.5)),
                       ((452, 252, 12), (476, 312, 9), (506, 360, 10), (533, 382, 15)), ((528, 398, 12), (527, 399, 12))),
                depth=((5.0, -17.0, -25.2), (10.7, -5.0, -19.6), (11.5, -9.5, -20.4), (7.7, -33.6, -27.0), (16.6, -35.6, -23.4), (17.8, -25.0, -21.8), (12.0, -20.0, -23.6), (15.6, -14.0, -20.2)),
                joints=((5.6, -17.0), (11.0, -9.0), (12.6, -34.0)), stalk=((5.6, -24.6, -17.0), (5.4, -9.0, -15.0)), box=(316, 172, 558, 704)),
    "small": dict(edge=((290, 189), (282, 192), (266, 210), (251, 227), (227, 267), (204, 317), (191, 361), (186, 396), (186, 433), (188, 449), (191, 453), (194, 452), (201, 428), (210, 409), (216, 400), (229, 390), (237, 389), (246, 394), (255, 410), (263, 425),
                        (271, 413), (280, 403), (296, 392), (315, 389), (343, 398), (372, 392), (396, 376), (402, 360), (396, 345), (382, 338), (364, 329), (339, 314), (323, 297), (311, 278), (304, 263), (301, 246), (297, 236), (295, 193)),
                  bones=(((290, 196, 3), (292, 230, 7), (284, 256, 9), (238, 316, 7), (208, 390, 6), (192, 446, 2)), ((283, 262, 6), (264, 340, 4.5), (263, 418, 1.5)), ((290, 250, 9), (318, 302, 8), (362, 338, 8), (392, 356, 10))),
                  depth=((14.0, -15.0, -7.4), (17.5, -13.0, -6.4), (20.4, -5.4, -5.0), (20.4, -9.0, -4.8), (22.0, -19.0, -4.8), (23.5, -12.0, -5.2), (26.3, -20.6, -6.6)),
                  joints=((14.4, -15.2), (20.8, -9.2), (24.0, -20.0)), stalk=((14.4, -7.4, -15.2), (7.6, -6.6, -12.0)), box=(180, 182, 408, 462))}


# 坐着时尾巴每节绕 X 轴再转多少度（正数往后抬）：不转的话尾巴会从椅面下插进地里。飘动链以这个姿势为静止位置
SIT = (6, 14, 18, 20, 18, 6, -34, -28)


@dataclass(frozen=True)
class Style:
    horns: bool = True
    ears: bool = True
    wings: bool = True
    tail: bool = True
    skin: str = "#FFF5F1"                # 耳朵的肤色、背光色、墨线，和脸的 Style 保持一致
    skin_shade: str = "#FDEDE8"
    skin_ink: str = "#84464A"
    pale: str = "#F8F5FE"                # 角、刺的本色，往下依次是转过去的地方、环沟和暗处、线，都是从画上取的
    lilac: str = "#D6CCF7"
    deep: str = "#C0B1EF"
    line: str = "#A294DA"
    shade: str = "#D8D0EF"               # 背光色（乘在贴图上）
    ink: str = "#3D3473"
    spikes: int = 12                     # 背脊的刺
    spike: float = 5.6                   # 最长的刺（厘米）
    fins: float = 3.9                    # 背脊两侧那两排小刺的长度，0 不做
    chain: int = 8                       # 尾巴的飘动链几节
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


@functools.lru_cache(None)
def _body():
    import shape as SH
    import stage
    return SH.Fit(stage.WHO["chatgpt"].shape)


def onto(bone, q):
    """成品上的头坐标（厘米）-> 母版的世界坐标（厘米）。骨头那一节怎么放缩、挪到哪，这里反着来一遍。"""
    f, q = _body(), np.asarray(q, float) * .01
    S, a, b = f._affine(bone)
    chin = f.points(np.array([0, 0, CHIN]), "Head")
    return (a + (np.stack([q[..., 0], chin[1] - q[..., 1], chin[2] + q[..., 2]], -1) - b) / S) * 100


# ---- 角 ----------------------------------------------------------------------------------------------
@functools.lru_cache(None)
def horn_line():
    C, s = along(HORN, 400)
    return (C, s, *frames(C[:, :3], (1, 0, 0)))


def horns(st):
    """一节套一节：每节越往上越鼓一点，到环线收进去。环线朝外的那面高、贴着头的那面低，正面侧面看都是往上拱的弧。"""
    C, s, T, N, B = horn_line()
    L, seg = s[-1], 16
    g = [0, *RINGS]
    rows = [(0, 0), (.08, 0)]
    for lo, hi in zip(g[1:], [*g[2:], 1.0]):
        rows += [(lo - .0008, .034), (lo + .0008, .0), (lo + (hi - lo) * .14, .008)] + ([(lo + (hi - lo) * u, h) for u, h in ((.48, .022), (.84, .034))] if hi < 1 else [(.93, 0), (.965, 0), (.99, 0)])
    t, lift = np.array(rows).T
    a = np.linspace(0, 2 * np.pi, seg + 1)
    r = np.interp(t * L, s, C[:, 3])
    S = np.clip((t * L)[:, None] + .40 * (r * ramp(t, 0, .12) * ramp(t, 1, .90))[:, None] * np.cos(a - np.pi / 4)[None], 0, L)
    at = lambda A: np.stack([np.interp(S, s, A[:, k]) for k in range(A.shape[1])], -1)
    c = at(C)
    R = c[..., :3] + (at(N) * np.cos(a)[None, :, None] + at(B) * np.sin(a)[None, :, None]) * (c[..., 3] * (1 + lift[:, None]))[..., None]
    R[:, -1] = R[:, 0]
    v, f = skin_rings(R)
    uv = np.stack(np.broadcast_arrays(a / (2 * np.pi), t[:, None]), -1).reshape(-1, 2)
    v, f, uv = close(v, f, uv, len(t), seg, -1)
    v, f = outward(v, f)
    q, g = mesh.mirror_x(v, f)
    V, F = mesh.join([(v, f), (q, g)])
    return Part("dragon_horns", H.world(V, CHIN), flip_d(F), "dragon_horn", np.concatenate([uv, uv]), .0014, st.ink, bones={"Head": np.ones(len(V))})


def flip_d(F):
    """(x, d, z) 换成 (x, -y, z) 是一次镜像，面要跟着翻。"""
    return mesh.flip(F)


def paint_horn(st, path, n=1024):
    """横着绕一圈（0 朝外，1/4 朝前），竖着从根到尖。中间亮、两边转过去发紫；每节底下压着上一节的影子，环线一道细紫线，线底下是一道亮边。"""
    y, x = np.mgrid[0:n, 0:n].astype(np.float32)
    a, t, L = (x + .5) / n * 2 * np.pi, 1 - (y + .5) / n, horn_line()[1][-1]
    g = np.array([0, *RINGS, 1.0])
    i = np.clip(np.searchsorted(g, t.ravel(), side="right").reshape(t.shape) - 1, 0, len(g) - 2)
    up, down, tall = (t - g[i]) * L, (g[i + 1] - t) * L, (g[i + 1] - g[i]) * L                      # 离下面、上面那道环线多少厘米，这一节多高
    c, ring = np.maximum(np.cos(a - np.radians(66)), .92 * np.cos(a - np.radians(250))), i > 0
    col = np.ones((n, n, 3), np.float32) * rgb(st.pale)

    def lay(m, h):
        nonlocal col
        col = col + (rgb(h) - col) * np.clip(m, 0, 1)[..., None]
    lay(.72 * ramp(c, .72, .10), st.lilac)
    lay(.5 * ramp(c, .28, -.02), st.deep)
    lay(.55 * ramp(c, .93, .985) * ramp(up / tall, .15, .5), "#FFFFFF")
    lay(.34 * ring * ramp(up / tall, .40, .02), st.lilac)
    lay(.30 * ring * ramp(up, .34, .06), st.deep)
    lay(.5 * (i < len(g) - 2) * ramp(down, .60, .30) * ramp(down, .05, .14), "#FFFFFF")
    lay((.40 + .45 * ramp(c, .85, .3)) * ring * ramp(up, .10, .05), st.line)
    lay(.55 * ramp(t, .17, .02), st.deep)
    lay(.55 * ramp(t, .90, 1.0), st.deep)
    return save(col, path)


# ---- 尾巴 --------------------------------------------------------------------------------------------
@functools.lru_cache(None)
def tail_keys():
    """TAIL 换到母版上：y, z, 左右半径, 前后半径。"""
    P, S = onto("Hips", np.column_stack([np.zeros(len(TAIL)), TAIL[:, :2]])), _body()._affine("Hips")[0]
    return np.column_stack([np.zeros(len(TAIL)), P[:, 1], P[:, 2], TAIL[:, 2] / S[0], TAIL[:, 3] * 2 / (S[1] + S[2])])


def tail_curve(n=240):
    return along(tail_keys(), n)


def tail_rows():
    """网格的 70 圈，和贴图断开的那一圈。拐弯那段密一点。"""
    q, s = along(tail_keys(), 70, lambda t: 1 + 1.1 * ramp(t, .56, .64) * ramp(t, .86, .78) + .5 * ramp(t, .84, .95))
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
    s = tail_curve()[1]
    return np.linspace(4.0, s[-1], st.chain + 1), s[-1]                         # 链子从裙子里起


def tail(st):
    seg = 20
    q, s, cut = tail_rows()
    n = len(q)
    P, L = q[:, :3], s[-1]
    T = unit(np.gradient(P, axis=0))
    X, D = np.array([1.0, 0, 0]), np.stack([0 * T[:, 0], -T[:, 2], T[:, 1]], -1)       # D：背脊那面
    a = np.linspace(-np.pi, np.pi, seg + 1)                                     # 0 是背脊，接缝在肚子上
    rx, ry = np.maximum(q[:, 3], .05), np.maximum(q[:, 4], .05)
    up = np.where(np.cos(a) > 0, 1 + .06 * np.exp(-(a / .38) ** 2), .95)        # 背脊微微起棱，肚子略平
    R = P[:, None] + X * (rx[:, None] * np.sin(a))[..., None] + D[:, None] * (ry[:, None] * np.cos(a) * up)[..., None]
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
    keys = np.array([s[np.linalg.norm(q[:, 1:3] - k[1:3], axis=1).argmin()] for k in tail_keys()])
    at = np.linspace(keys[2] + 1, keys[13], st.spikes)                          # 第一根刚好露在裙摆下面，最后一根在拐弯前
    big = PchipInterpolator([0, .2, .55, .85, 1], [.85, 1.0, 1.0, .85, .6])
    for k, x in enumerate(at):
        g = float(big(k / (st.spikes - 1))) * (1 + .05 * np.sin(k * 2.3))
        one(x, 0, st.spike * g, 2.2 * g ** .7, .34)
    if st.fins:
        m = int(st.spikes * 1.35)
        for k, x in enumerate(np.linspace(keys[2] + 3, keys[13] + 3, m)):
            g = float(big(k / (m - 1))) * (1 + .06 * np.sin(k * 1.7))
            for e in (1, -1):
                one(x, e * 1.28, st.fins * g, 1.6 * g ** .6, .30)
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
    """两侧贴 tail_l 沿中轴拉直的那一条，背脊和肚子贴 tail_b 正中那一条；尾巴细下去的地方鳞跟着变小。"""
    n, g = st.size, tail_uv(st)
    q, s = tail_curve(1200)
    side = ART.strip("tail_l", TAIL[:, 4:7], 220, 2400, .93)                    # 第一列是肚子，最后一列是背脊
    keys = np.array([s[np.linalg.norm(q[:, 1:3] - k[1:3], axis=1).argmin()] for k in tail_keys()])
    lat = np.concatenate([[0], np.cumsum(np.diff(s) / np.maximum(q[1:, 3], 1.0))]) * 4.3 * 16.53
    back = np.asarray(Image.open(ART.HERE + "/tail_b.jpg").convert("RGB"), np.float32) / 255
    take = lambda a, y, x: np.stack([map_coordinates(a[..., c], [y, x], order=1, mode="nearest") for c in range(3)], -1)
    img = np.ones((n, n, 3), np.float32) * rgb(st.lilac)
    y = (np.arange(n) + .5) / n
    for two in (False, True):
        x0, x1 = int(g["u"](-np.pi, two) * n) - 5, int(g["u"](np.pi, two) * n) + 5
        a = np.clip(((np.arange(x0, x1) + .5) / n - g["u"](-np.pi, two)) / g["w"] * 2 * np.pi - np.pi, -np.pi, np.pi)[None]
        S = np.clip(((y - g["m"]) / (1 - 2 * g["m"]) * g["K"] + g["C"] * two) * g["L"], 0, g["L"])[:, None]
        S, A = np.broadcast_arrays(S, a)
        c = np.cos(A)
        one = take(side, np.interp(S, keys, np.arange(len(keys))) / (len(keys) - 1) * 2399, (1 + c) / 2 * 219)
        z = 130 + np.abs((np.interp(S, s, lat) + 0) % 1900 - 950)                               # tail_b 从 130 行到 1080 行，来回地用
        two_ = take(back, z, 641 + 58 * np.sin(A))
        w = np.maximum(ramp(np.abs(A), 1.02, .84), ramp(np.abs(A), 2.12, 2.30))[..., None]
        col = one * (1 - w) + two_ * w
        for m, h in ((.40 * ramp(np.abs(A), 1.9, 2.8), st.lilac), (.45 * ramp(S / g["L"], .10, .03), st.deep)):      # 肚子、裙子里
            col = col + (rgb(h) - col) * m[..., None]
        img[:, x0:x1] = ART.Layer.clean(col)
    # 刺：根部浅，尖和两边深一点，中间一道脊
    x0, y0, x1, y1 = (int(v * n) for v in (SPIKE_UV[0], 1 - SPIKE_UV[3], SPIKE_UV[2], 1 - SPIKE_UV[1]))
    Y, X = np.mgrid[y0 - 6:y1 + 6, x0 - 6:x1 + 6]
    z, u = 1 - (Y + .5 - y0) / (y1 - y0), (X + .5 - x0) / (x1 - x0)
    c = np.ones((*z.shape, 3), np.float32) * rgb(st.pale)
    for m, h in ((.7 * ramp(z, .30, .10), st.lilac), (.7 * ramp(z, .60, 1.0), st.lilac), (.55 * ramp(u, .52, .60), st.lilac), (.8 * ramp(np.abs(u - .5), .05, .02) * ramp(z, .95, .5), "#FFFFFF")):
        c = c + (rgb(h) - c) * np.clip(m, 0, 1)[..., None]
    img[y0 - 6:y1 + 6, x0 - 6:min(x1 + 6, n)] = c[:, :min(x1 + 6, n) - x0 + 6]
    return save(img, path)


# ---- 翅膀 --------------------------------------------------------------------------------------------
GRAIN = 16.532                                                                  # wings.jpg 一厘米几个像素
SHEET = {"big": (8, 8), "small": (500, 8)}                                      # 两片在贴图里的左上角（1024 见方），都放大 1.9 倍
ZOOM = 1.9


def inside(edge, shape=(1254, 1254)):
    im = Image.new("L", shape[::-1])
    ImageDraw.Draw(im).polygon([tuple(p) for p in edge], fill=1)
    return np.asarray(im) > 0


def outline(edge, step=11.0):
    """描的那圈点连成顺的边：拐得急的地方是尖，尖和尖之间走样条。"""
    P = np.array(edge, float)
    a, b = unit(P - np.roll(P, 1, 0)), unit(np.roll(P, -1, 0) - P)
    sharp = np.flatnonzero((a * b).sum(1) < .62)
    P = np.roll(P, -sharp[0], 0)
    cut = [*(sharp - sharp[0]), len(P)]
    out = []
    for i, j in zip(cut, cut[1:]):
        q = np.concatenate([P, P[:1]])[i:j + 1]
        s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))])
        n = max(int(np.ceil(s[-1] / step)), 1)
        t = np.linspace(0, s[-1], n + 1)[:-1]
        out.append(np.stack([PchipInterpolator(s, q[:, k])(t) if len(q) < 4 else CubicSpline(s, q[:, k])(t) for k in (0, 1)], -1))
    return np.concatenate(out)


def span(name):
    """一片翅膀照画铺成的薄壳：(像素坐标, 面, 离正中的面多厚, 前几个点是边)。骨头鼓起来，膜是薄薄一层，边上最薄。"""
    from scipy.spatial import Delaunay
    from skimage.measure import points_in_poly
    w = WINGS[name]
    rim = outline(w["edge"])
    m = inside(rim)
    far = distance_transform_edt(m)
    lines = [along(np.column_stack([np.array(b)[:, :2], np.zeros(len(b)), np.array(b)[:, 2]]), max(int(np.linalg.norm(np.diff(np.array(b)[:, :2], axis=0), axis=1).sum() / 24) + 2, 2))[0][:, [0, 1, 3]] for b in w["bones"]]
    want = []
    for q in lines:
        t = unit(np.gradient(q[:, :2], axis=0)) if len(q) > 2 else np.zeros((len(q), 2))
        k = np.stack([-t[:, 1], t[:, 0]], -1) * q[:, 2:] * .8
        want += [*(q[:, :2]), *(q[:, :2] + k), *(q[:, :2] - k)]
    gx, gy = np.meshgrid(np.arange(170, 560, 27.0), np.arange(170, 710, 24.0))
    gx[1::2] += 13
    kept = list(rim)
    for p in [*want, *np.stack([gx.ravel(), gy.ravel()], -1)]:
        i = np.round(p[::-1]).astype(int)
        if (i >= 0).all() and (i < 1254).all() and far[tuple(i)] > 4 and np.linalg.norm(np.array(kept) - p, axis=1).min() > 6.5:
            kept.append(p)
    P = np.array(kept)
    F = Delaunay(P).simplices
    a = np.cross(np.column_stack([P[F[:, 1]] - P[F[:, 0]], np.zeros(len(F))]), np.column_stack([P[F[:, 2]] - P[F[:, 0]], np.zeros(len(F))]))[:, 2]
    F = [list(map(int, f if s > 0 else f[::-1])) for f, s, ok in zip(F, a, points_in_poly(P[F].mean(1), rim)) if ok]
    thick = .09 * np.clip(far[tuple(np.round(P[:, ::-1]).astype(int).T)] / 6, 0, 1)
    for b in w["bones"]:
        q = along(np.column_stack([np.array(b)[:, :2], np.zeros(len(b)), np.array(b)[:, 2]]), 160)[0]
        d = np.linalg.norm(P[:, None] - q[None, :, :2], axis=2)
        thick = np.maximum(thick, (np.sqrt(np.clip(q[None, :, 3] ** 2 - d ** 2, 0, None)) / GRAIN).max(1))
    thick[:len(rim)] = .03
    return P, F, thick, len(rim)


def wing(st):
    """大翼搭在背后长发外面，小翼从手臂后面往两边伸出去；各有一条飘动链，翼根埋进背里跟胸口走。"""
    V, F, U, S, spine, chains = [], [], [], [], [], []
    for name, w in WINGS.items():
        P, f, thick, nb = span(name)
        n, o = len(P), sum(len(v) for v in V)
        xz = np.stack([-(P[:, 0] - 627) / GRAIN, (101.5 - P[:, 1]) / GRAIN], -1)
        K = np.array(w["depth"], float)
        deep = RBFInterpolator(K[:, :2], K[:, 2], kernel="thin_plate_spline", smoothing=.2)
        d, e = deep(xz), .1
        N = unit(np.stack([-(deep(xz + [e, 0]) - deep(xz - [e, 0])) / (2 * e), np.ones(n), -(deep(xz + [0, e]) - deep(xz - [0, e])) / (2 * e)], -1))
        C = np.stack([xz[:, 0], d, xz[:, 1]], -1)
        v = np.concatenate([C + N * thick[:, None], C - N * thick[:, None]])                        # 朝前一层，朝后一层，边上一条窄带接起来
        loop = np.sum(P[:nb, 0] * np.roll(P[:nb, 1], -1) - np.roll(P[:nb, 0], -1) * P[:nb, 1])
        turn = np.arange(nb) if loop > 0 else np.arange(nb)[::-1]                                      # 和正面那些三角绕得一致
        q = [list(k) for k in f] + [[i + n for i in k][::-1] for k in f] + [[int(b), int(a), int(a) + n, int(b) + n] for a, b in zip(turn, np.roll(turn, -1))]
        (sv, sf), _, _, _ = tube(np.column_stack([bezier(w["stalk"][0], (np.array(w["stalk"][0]) + w["stalk"][1]) / 2, w["stalk"][1], 4), np.full(4, .62)]), 4, 6, (0, 0, 1), (0, 0, 1, 1), cap=(True, True))
        J = np.array([[x, float(deep([[x, z]])[0]), z] for x, z in w["joints"]])
        bone = J[1] - J[0]
        far = lambda x: np.linalg.norm(x - (J[0] + np.clip(((x - J[0]) @ bone) / (bone @ bone), 0, 1)[:, None] * bone), axis=1)
        k0, k1 = ramp(np.linalg.norm(v - J[0], axis=1), 5.0, 2.0), ramp(far(v), 1.5, 9.0)
        w0, w1 = np.concatenate([(1 - k0) * (1 - k1), np.zeros(len(sv))]), np.concatenate([(1 - k0) * k1, np.zeros(len(sv))])
        at = np.array(SHEET[name]) - np.array(w["box"][:2]) * ZOOM
        uv = lambda p: np.stack([(p[:, 0] * ZOOM + at[0]) / 1024, 1 - (p[:, 1] * ZOOM + at[1]) / 1024], -1)
        V += [v, sv]
        e = np.roll(xz[:nb], -1, 0) - np.roll(xz[:nb], 1, 0)
        e = np.stack([e[:, 1], -e[:, 0]], -1) * np.sign(np.sum(xz[:nb, 0] * np.roll(xz[:nb, 1], -1) - np.roll(xz[:nb, 0], -1) * xz[:nb, 1]))
        e = unit(np.stack([e[:, 0], np.zeros(nb), e[:, 1]], -1)) * .8
        S.append(np.concatenate([e + [0, .6, 0], N[nb:], e - [0, .6, 0], -N[nb:], unit(sv - sv.mean(0))]))      # 边上往外张一点，描边才包得住
        F += [[i + o for i in k] for k in outward(v, q)[1]] + [[i + o + len(v) for i in k] for k in outward(sv, sf)[1]]
        U += [uv(np.concatenate([P, P])), uv(np.repeat(np.array(w["bones"][2][-2])[None, :2], len(sv), 0))]
        spine.append(1 - w0 - w1), chains.append((name, J, w0, w1))
    V, U = np.concatenate(V), np.concatenate(U)
    sizes = np.cumsum([0] + [len(s) for s in spine])
    out = []
    for sgn, tag in ((1, "l"), (-1, "r")):
        m, sp = np.array([sgn, 1, 1]), []
        for i, (name, J, w0, w1) in enumerate(chains):
            full = np.zeros((2, len(V)))
            full[:, sizes[i]:sizes[i + 1]] = w0, w1
            sp.append(dict(name=("wing_" if name == "big" else "wing2_") + tag, parent="Spine2", points=[tuple(map(float, x)) for x in onto("Spine2", J * m) * .01], w={0: full[0], 1: full[1]},
                           feel=dict(kind="ribbon", stiff=.93, drag=.55, gravity=.0, radius=.012, limit=12)))
        out.append(Part("dragon_wing_" + tag, onto("Spine2", V * m) * .01, flip_d(F) if sgn > 0 else F, "dragon_wing", U.copy(), .0010, st.ink, bones={"Spine2": np.concatenate(spine)}, springs=sp))
        out[-1].normals = np.concatenate(S) * m * [1, -1, 1]
    return out


def paint_wing(st, path, n=1024):
    """画上那一片原样搬过来，边外面接着用边上的颜色铺开；小翼被大翼挡住的一角照旁边补上。"""
    a = np.asarray(Image.open(ART.HERE + "/wings.jpg").convert("RGB"), np.float32) / 255
    big, small = (inside(WINGS[k]["edge"]) for k in ("big", "small"))
    out = np.ones((n, n, 3), np.float32) * rgb(st.lilac)
    for name, ok in (("big", big), ("small", small & ~binary_dilation(big, iterations=7))):
        core = binary_erosion(ok, iterations=9)                                     # 画里的描边不要，边线由模型自己描
        far, i = distance_transform_edt(~core, return_indices=True)
        q, k = a[tuple(i)], np.clip(far / 6, 0, 1)[..., None]
        q = q * (1 - k) + gaussian_filter(q, (7, 7, 0)) * k
        x0, y0, x1, y1 = WINGS[name]["box"]
        c = ART.Layer.clean(q[y0:y1, x0:x1])
        c = np.asarray(Image.fromarray((np.clip(c, 0, 1) * 255 + .5).astype("uint8")).resize((round((x1 - x0) * ZOOM), round((y1 - y0) * ZOOM)), Image.LANCZOS), np.float32) / 255
        X, Y = SHEET[name]
        c = c[:n - Y, :n - X]
        out[Y:Y + c.shape[0], X:X + c.shape[1]] = c
    return save(out, path)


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
    at: tuple = (6.74, -2.3, 6.62)       # 耳甲腔口的中心，同 ear.Ear
    tilt: float = 3.5                    # 正数：耳尖往下落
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
        r = Part(name, H.world(v * [sg, 1, 1], CHIN), F if sg > 0 else mesh.flip(F), "dragon_ear", uv.copy(), .0010, ink, bones={"Head": np.ones(len(v))})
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
    tint(face, front * ramp(do, .50, .0) * (.18 + .24 * far), "#F8B2A4")
    tint(face, .35 * ramp(a, 7.0, 11.8), "#FAC6BB")
    tint(face, front * .34 * ramp(dg, -px, px), "#F7CBC0")
    up = ramp(b - .27 * a, .55, .95)                                            # 上半边耳轮在沟里投的影子
    tint(face, front * .62 * ramp(dg, -px, px) * ramp(dg, .40 + .12 * up, .36 + .12 * up) * (.35 + .65 * up), "#EAA296")
    fold = np.abs(b - (.10 + .222 * a) + .10 * np.sin(a * .9))                  # 对耳轮：从耳甲腔往耳尖去的一道长折
    tint(face, .75 * np.clip((.055 * ramp(a, 7.8, 3.0) + px - fold) / (2 * px), 0, 1) * ramp(a, 1.1, 1.8) * ramp(a, 7.8, 6.5), "#C46E66")
    tint(face, .32 * ramp(fold, .30, .26) * (b < .10 + .222 * a - .02) * ramp(a, 1.3, 2.2) * ramp(a, 7.0, 5.0), "#F0B0A4")
    tint(face, .62 * np.clip(hole / (2.5 * px) + .5, 0, 1), "#ECAA9E")
    tint(face, .24 * np.clip(hole / (2.5 * px) + .5, 0, 1) * ramp(np.hypot((a + .62) / 1.0, (b + .22) / 1.25), .95, .30), "#CF8074")
    tint(face, .85 * np.clip((.020 + px - np.abs(hole)) / (2 * px), 0, 1) * ramp(np.abs(ph - 15), 80, 40), "#B8625A")
    w = .012 + .030 * ramp(a, .5, 3.5) * ramp(a, 9.5, 7.0)
    tint(face, front * .92 * np.clip((w + px - np.abs(dg)) / (2 * px), 0, 1) * np.where(up > .5, 1, ramp(a, 1.0, 3.0)), "#B8625A")
    tint(rear, .40 * ramp(do, .9, .1) + .3 * far, "#F6D0CB")
    return save(np.concatenate([1 - (1 - face) * .85, 1 - (1 - rear) * .6]), path)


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
        out["dragon_horn"] = Mat("#FFFFFF", "#E6DFF8", paint_horn(st, texdir + "/dragon_horn.png"), kind="leather")
    if st.ears:
        out["dragon_ear"] = Mat(st.skin, st.skin_shade, paint_ear(st, texdir + "/dragon_ear.png"), kind="skin")
    if st.wings:
        out["dragon_wing"] = Mat("#FFFFFF", "#F0EBFB", paint_wing(st, texdir + "/dragon_wing.png"), kind="leather")
    if st.tail:
        out["dragon_tail"] = Mat("#FFFFFF", st.shade, paint_tail(st, texdir + "/dragon_tail.png"), kind="leather")
    return out
