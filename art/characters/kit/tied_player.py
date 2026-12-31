"""女主角在家的头发：校服那身的短发，脑后和两边往后颈收，拢到左耳后下方扎一小束，搭过左肩垂到锁骨下面。

cut_player_female 的 Style(tied=True) 用它；照 turnarounds/protagonist-female/4-lounge 做的。单位、坐标和 cut_player_female 一样。

    pulled(m)      这一片收进去以后的顶点
    gathers()      后颈那几绺，从发际线绕到皮筋
    tail()         皮筋下面那一束
    band()         皮筋
    chain(ms)      那一束的飘动链
"""
import numpy as np
from scipy.interpolate import PchipInterpolator, RegularGridInterpolator

import head as H
import mesh
from hair import CHIN, smooth, unit

MID = -1.5                                                                   # 和 cut_player_female 的一样：绕着它量方位
TIE = np.array([7.3, -6.0, 2.6])                                             # 皮筋的中心
GREEN = "#24473D"
# 扎紧以后离中轴多远：行是高度，列是方位（两边一样）。底下贴着脖子
AZ = (0, 80, 90, 120, 150, 180)
PULL = {-6: (9, 9, 4.2, 4.7, 5.3, 5.4), -2: (9, 9, 4.2, 4.7, 5.3, 5.4), 0: (9, 9, 4.3, 4.9, 5.4, 5.5), 2: (9, 9, 5.0, 5.7, 6.3, 6.4), 4: (9, 9, 6.3, 7.3, 8.1, 8.1), 6: (9, 9, 7.6, 9.2, 10.1, 10.0), 8: (9, 9, 8.5, 10.8, 11.9, 11.8), 10: (9, 9, 9.0, 11.8, 13.0, 12.9)}
_z = np.array(sorted(PULL), float)
_pull = RegularGridInterpolator((_z, AZ), np.array([PULL[k] for k in _z.astype(int)]))


def radius(az, z):
    return _pull(np.stack(np.broadcast_arrays(np.clip(z, _z[0], _z[-1]), np.abs((np.asarray(az, float) + 180) % 360 - 180)), -1))


def pulled(m, full):
    """耳朵往后、十厘米往下的收到扎紧的那个形上；外层还在外、里层还在里，下沿跟着提起来。full(方位, 高度) 是没扎时离中轴多远。"""
    v = m["v"].copy()
    x, d, z = v[:, 0], v[:, 1] - MID, v[:, 2]
    r, az = np.hypot(x, d), np.abs(np.degrees(np.arctan2(x, d)))
    k = smooth((az - 84) / 20) * smooth((11.5 - z) / 5)
    up = np.where(z < 5, 5 - (5 - z) * .55, z)
    want = radius(az, up) + (.8 if m["name"].startswith(("flick", "wisp", "back_")) else .35) * np.clip(r - full(az, z), -2.2, 5)      # 翘出去的尖照样翘
    r1 = np.where(r > want, r + (want - r) * k, r)
    v[:, 0], v[:, 1], v[:, 2] = x * r1 / r, MID + d * r1 / r, z + (up - z) * smooth((az - 84) / 20)
    return v


def on(az, z, off):
    """扎紧的那个形上的点和朝外的方向。"""
    at = lambda a, h, o=0.: np.stack([np.sin(np.radians(a)) * (radius(a, h) + o), np.cos(np.radians(a)) * (radius(a, h) + o) + MID, h], -1)
    n = unit(np.cross(at(az, z + .4) - at(az, z - .4), at(az + 3, z) - at(az - 3, z)))
    return at(az, z) + n * np.asarray(off)[..., None], n


# 往皮筋拢的几绺：沿途 (方位, 高度)，方位超过 180 是从她右边绕过来的；根藏在上面那层底下。从下往上排，上面的压着下面的
GATHER = (
    (((254, 6.0), (236, 3.6), (210, 1.9), (182, 1.2), (154, 1.4), (134, 2.0)), "cheek_c"), (((242, 8.6), (226, 5.8), (202, 3.6), (176, 2.4), (150, 2.2), (133, 2.4)), "cheek_b"),
    (((222, 10.6), (208, 7.8), (190, 5.4), (168, 3.8), (146, 3.0), (131, 2.8)), "cheek_d"), (((196, 11.8), (188, 9.0), (175, 6.6), (158, 4.8), (141, 3.7), (129, 3.1)), "cheek_a"),
    (((168, 12.0), (166, 9.4), (159, 7.0), (148, 5.2), (136, 4.0), (127, 3.4)), "cheek_c"), (((145, 11.6), (143, 9.0), (138, 6.8), (132, 5.0), (126, 3.8)), "cheek_b"),
    (((122, 11.0), (123, 8.6), (123, 6.4), (122, 4.8), (121, 3.7)), "cheek_d"), (((104, 9.4), (107, 7.4), (111, 5.6), (115, 4.3), (118, 3.4)), "cheek_b"))


def gathers(lock):
    out = []
    for i, (q, art) in enumerate(GATHER):
        a, z = PchipInterpolator(np.linspace(0, 1, len(q)), np.array(q, float))(np.linspace(0, 1, 40)).T
        t = np.linspace(0, 1, 40)
        P, n = on(a, z, -.9 + (1.15 + .05 * i) * smooth(t / .35))
        k = smooth((t - .55) / .45)[:, None]
        go = unit(np.cross(AXIS, n[-1]))
        end = TIE + n[-1] * .30 + go * (.16 * (i - 3.5) / 3.5)
        P = np.concatenate([P + (end - P[-1]) * k, [end + (TAIL[1] - TAIL[0]) * .2]])
        out.append(lock(f"gather_{i}", P, 3.3, np.concatenate([n, n[-1:]]), art, "gather", prof=(.6, 1, 1, .8, .42), curl=.97, tail=3, cap=.2, thick=.34))
    return out


# 那一束的中线：从皮筋垂下来，搭过肩膀，落到胸前。离衣服多远是照居家那件 T 恤量的；梢子多留一厘米，平时头略低着，贴着做就陷进衣服里
TAIL = np.array([TIE, (8.3, -6.2, .3), (9.0, -5.2, -1.9), (9.0, -2.8, -3.0), (8.8, .3, -3.2), (8.5, 3.9, -4.7), (8.1, 7.2, -7.5), (7.6, 9.8, -10.9), (7.1, 11.6, -14.3)])
AXIS = unit(TAIL[1] - TAIL[0])
GIRTH = PchipInterpolator((0, .05, .16, .40, .70, .9, 1), (.62, .95, 1.75, 2.1, 1.65, 1.0, .4))
# (绕着中线的方位, 从哪起, 到哪止, 梢子往外甩多远, 多宽, 画)
STRANDS = tuple((a, 0, e, f, w, k) for a, e, f, w, k in (
    (0, 1.0, .2, 2.7, "cheek_b"), (45, .93, .6, 2.6, "cheek_d"), (90, .97, .5, 2.7, "cheek_c"), (135, .88, .5, 2.6, "cheek_a"), (180, 1.0, .1, 2.7, "cheek_d"), (225, .90, .5, 2.6, "cheek_b"), (270, .95, .6, 2.7, "cheek_c"), (315, .86, .7, 2.6, "cheek_a"),
    (22, .70, 2.0, 1.8, "cheek_c"), (110, .60, 2.2, 1.7, "cheek_d"), (292, .76, 2.0, 1.8, "cheek_b"), (338, .54, 2.4, 1.5, "cheek_d"), (8, .42, 2.0, 1.3, "cheek_a"), (60, .84, 1.7, 1.6, "cheek_b")))


# 后颈发际线上没拢进去的碎发：(方位, 从多高起, 垂到多高, 往外翘多少, 多宽, 画)
STRAY = ((-104, 5.2, .4, .5, 1.3, "cheek_a"), (-116, 4.6, -1.2, .7, 1.5, "cheek_c"), (-131, 3.8, -1.6, .4, 1.6, "cheek_b"), (-147, 3.2, -1.0, .5, 1.4, "cheek_d"), (-164, 2.8, -1.9, .3, 1.6, "cheek_c"), (178, 2.6, -1.4, .3, 1.5, "cheek_a"), (163, 2.6, -2.1, .4, 1.5, "cheek_b"))


def strays(lock):
    out = []
    for i, (a, z0, z1, far, w, art) in enumerate(STRAY):
        t = np.linspace(0, 1, 32)
        P, n = on(a + (6 if a < 0 else -6) * t ** 2, z0 + (z1 - z0) * t, -.7 + .75 * smooth(t / .4) + far * t ** 3)
        out.append(lock(f"stray_{i}", P, w, n, art, "gather", prof=(.6, 1, .9), curl=.35, tail=.95, cap=.2, thick=.3))
    return out


def spine(n=161):
    C = mesh.catmull(TAIL, n)
    T = unit(np.gradient(C, axis=0))
    N = np.zeros_like(C) + [1.0, 0, .25]                                         # 朝外的那一面，不会和走向平行
    N = unit(N - T * (N * T).sum(1, keepdims=True))
    return C, T, N, np.cross(T, N)


def tail(lock):
    C, _, N, B = spine()
    s = np.linspace(0, 1, len(C))
    out = []
    for i, (a, u0, u1, far, w, art) in enumerate(STRANDS):
        u = np.linspace(u0, u1, 48)
        g = np.radians(a + 26 * u)                                               # 整束带一点拧
        at = lambda Q: np.stack([np.interp(u, s, Q[:, k]) for k in range(3)], -1)
        go = unit(at(N) * np.cos(g)[:, None] + at(B) * np.sin(g)[:, None])
        P = at(C) + go * (GIRTH(u) * (1 if i < 8 else 1.12) + far * ((u - u0) / (u1 - u0)) ** 4)[:, None]
        out.append(lock(f"tail_{i}", P, w, go, art, "tail", prof=(.34, .8, 1, 1, .9), curl=.55, tail=1.2, cap=.6, thick=.40, step=1.9))
    return out


def band(rows=18, cols=8, R=.98, r=.34):
    a, b = np.meshgrid(np.linspace(0, 2 * np.pi, rows + 1), np.linspace(0, 2 * np.pi, cols + 1), indexing="ij")
    X = unit(np.cross(AXIS, [0, 1.0, 0]))
    go = X * np.cos(a)[..., None] + np.cross(AXIS, X) * np.sin(a)[..., None]
    n = go * np.cos(b)[..., None] + AXIS * np.sin(b)[..., None]
    V = (TIE + AXIS * .15 + go * R + n * r * np.array([1.0])).reshape(-1, 3)
    k = cols + 1
    F = [[i * k + j, i * k + j + 1, (i + 1) * k + j + 1, (i + 1) * k + j] for i in range(rows) for j in range(cols)]
    q = F[0]
    if np.cross(V[q[1]] - V[q[0]], V[q[3]] - V[q[0]]) @ n.reshape(-1, 3)[q[0]] < 0:
        F = mesh.flip(F)
    return dict(name="tie", key="tie", layer="tie", v=V, f=F, xv=np.stack([a / (2 * np.pi), b / (2 * np.pi)], -1).reshape(-1, 2), n=n.reshape(-1, 3))


def paint_band(rgb):
    """皮筋：上下两道暗边，中间一道亮。"""
    y = np.linspace(0, 1, 32)[:, None, None]
    c = np.array(rgb, float) * (1 + .55 * np.cos(2 * np.pi * y)) * np.ones((1, 64, 1))
    return np.concatenate([np.clip(c, 0, 1), np.ones((32, 64, 1))], -1).astype(np.float32)


FEEL = dict(kind="hair", stiff=.60, drag=.50, gravity=.24, radius=.024, limit=26)


def chain(ms, n=5):
    """五节，从皮筋下面一点起。"""
    C, *_ = spine()
    s = np.linspace(0, 1, len(C))
    k = np.linspace(.06, .97, n + 1)
    pts = np.stack([np.interp(k, s, C[:, i]) for i in range(3)], -1)
    v = np.concatenate([m["v"] for m in ms])
    near = np.array([((C - p) ** 2).sum(1).argmin() for p in v]) / (len(C) - 1)
    q = np.interp(near, k, np.arange(n + 1.0))
    w = np.array([np.clip(q - j + (.5 if j else 0), 0, 1) for j in range(n)] + [0 * q])
    return [dict(name="hair_tail", parent="Head", points=[tuple(map(float, p)) for p in H.world(pts, CHIN)], w={j: w[j] - w[j + 1] for j in range(n)}, feel=FEEL)]
