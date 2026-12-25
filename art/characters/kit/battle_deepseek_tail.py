"""DeepSeek 战斗服的鲸尾：从腰后蝴蝶结底下出来，嵌在裙子后中的凹槽里垂到小腿，尾梢往前兜，尾叶是贴着地面往两边、往后展开的一大片。

轮廓照分层原画 tail_l、tail_b 量的，数字都是人物站好以后的厘米，made() 换回制作坐标；星空直接取自这两张画。
whale.py 里那条是校服和普通战斗装用的，这里只借它给尾叶骨头起名的办法。

    build(b=None, st=Style()) -> [battle_tail]
    mats(texdir, st=Style()) -> {"battle_deepseek_tail": Mat}
"""
import functools
import os
from dataclasses import dataclass

import numpy as np
from PIL import Image
from scipy.interpolate import CubicSpline, PchipInterpolator, RegularGridInterpolator
from scipy.ndimage import distance_transform_edt, map_coordinates

import whale
from battle_deepseek_tool import grid_normals, ramp, slim, unit
from parts import Mat, Part

HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "art", "deepseek_battle")
CM, TOP, COL_B, COL_L = 17.466, 70.76, 616.3, 441.9      # 原画一厘米几个像素、第 0 行多高、背面图的中轴列、侧面图 y = 0 的列
# 尾柄：高度、前沿 y、后沿 y、半宽
STEM = np.array([
    [98.6, 9.2, 10.0, .8], [96, 8.8, 11.0, 2.5], [93, 9.0, 12.2, 3.4], [90, 9.6, 13.6, 4.0], [86, 10.2, 15.8, 4.5], [82, 10.6, 18.0, 4.9], [78, 11.2, 20.0, 5.3], [74, 12.0, 21.4, 5.5],
    [70.5, 12.8, 22.2, 5.5], [64.6, 13.9, 23.6, 5.3], [58.6, 15.7, 24.5, 4.85], [52.7, 17.1, 25.2, 4.5], [46.7, 18.0, 25.8, 4.25], [40.8, 18.2, 26.7, 4.4], [35.5, 17.8, 27.6, 4.8]])
# 尾叶：中线 y、z、半厚、半宽、外沿 y、z，再加原画里中线、外沿各在多高，半宽多少
FLUKE = np.array([
    [23.0, 29.6, 5.4, 6.2, 24.0, 28.6, 29.4, 28.6, 6.0], [22.2, 26.0, 5.6, 9.4, 24.8, 25.2, 26.2, 25.2, 7.6], [20.4, 23.0, 5.7, 14.0, 24.6, 22.4, 23.4, 22.6, 10.6], [17.4, 20.6, 4.8, 18.8, 24.2, 20.2, 20.6, 20.6, 15.2],
    [14.0, 19.0, 4.2, 23.0, 24.8, 17.9, 17.8, 18.5, 20.6], [10.8, 16.9, 3.2, 26.2, 28.8, 15.9, 15.0, 15.3, 25.8], [8.2, 14.6, 1.8, 28.2, 34.6, 14.3, 12.2, 10.6, 29.4], [6.8, 12.5, .35, 29.0, 39.2, 11.6, 9.7, 5.4, 31.2]])
SAG = PchipInterpolator((0, .10, .26, .48, .70, .90, 1), (0, -2.1, -2.5, -.9, .9, 1.1, 0))     # 后缘两瓣的弧线：离中间缺口多远 -> 往下多少
DRAWN = PchipInterpolator((0, .10, .26, .48, .70, .90, 1), (0, -2.2, -2.6, -.7, 1.0, 1.0, 0))      # 同一条弧线在原画里
LINKS, ROWS, AROUND = 8, 46, 36
SIZE = 2048


def made(P):
    """站好以后的厘米 -> 制作坐标（跟胯走的点，体型只是缩放）。"""
    return (np.asarray(P, float) + [0, .012, 2.575]) / [.91, .95, .9356]


@dataclass(frozen=True)
class Style:
    shade: str = "#DCE0FB"
    ink: str = "#0E1645"
    rim: str = "#5CCBFF"


@functools.lru_cache(1)
def grid():
    """(行, 一圈, 3) 的网，行从腰后到尾叶后缘；另给每行走了多长、中线、尾叶从哪开始、原画里对应的 (x, z)。"""
    s = STEM
    c = np.concatenate([np.stack([(s[:, 1] + s[:, 2]) / 2, s[:, 0]], -1), FLUKE[:, :2]])
    lean = np.abs(unit(np.gradient(c, axis=0))[:, 1])
    hd = np.concatenate([(s[:, 2] - s[:, 1]) / 2 * lean[:len(s)], FLUKE[:, 2]])
    x = np.concatenate([s[:, 3], FLUKE[:, 3]])
    e = np.concatenate([c[:len(s)], FLUKE[:, 4:6]])
    za, ze, xa = np.concatenate([s[:, 0], FLUKE[:, 6]]), np.concatenate([s[:, 0], FLUKE[:, 7]]), np.concatenate([s[:, 3], FLUKE[:, 8]])
    q = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1) * .5 + np.sqrt(np.diff(x) ** 2 + (np.diff(e, axis=0) ** 2).sum(1)) * .5)])
    r = np.linspace(0, q[-1], ROWS)
    C, E = CubicSpline(q, c)(r), CubicSpline(q, e)(r)
    hd, x, za, ze, xa = (PchipInterpolator(q, v)(r)[:, None] for v in (hd, x, za, ze, xa))
    root, a = q[len(s)], np.linspace(0, 2 * np.pi, AROUND + 1)
    a[-1] = 0
    sn, cs = np.sin(a), np.cos(a)
    sn[AROUND // 2] = 0
    k, g = np.abs(sn), unit(np.gradient(C, axis=0))
    fin = ramp(r, root, q[-1])[:, None]
    h = hd * np.sign(cs) * np.abs(cs) ** (1 + .3 * fin) * (1 - .5 * fin * k)
    P = np.zeros((ROWS, AROUND + 1, 3))
    P[..., 0] = x * sn
    P[..., 1] = C[:, :1] * (1 - k) + E[:, :1] * k - h * g[:, 1:]
    P[..., 2] = C[:, 1:] * (1 - k) + E[:, 1:] * k + h * g[:, :1] + SAG(k) * fin ** 1.5
    flat = np.stack([xa * sn, za * (1 - k) + ze * k + DRAWN(k) * fin ** 1.5], -1)
    pair = (AROUND // 2 - np.arange(AROUND + 1)) % AROUND
    tip = (P[-1:] + P[-1:, pair]) / 2                                            # 后缘收成一条线，根上收成一点
    first = np.broadcast_to(P[0].mean(0), P[:1].shape)
    P, flat, r, C = np.concatenate([first, P, tip]), np.concatenate([flat[:1], flat, flat[-1:]]), np.concatenate([[0], r, [r[-1]]]), np.concatenate([C[:1], C, C[-1:]])
    P[:, -1], flat[:, -1] = P[:, 0], flat[:, 0]
    return P, r, np.stack([np.zeros(len(C)), C[:, 0], C[:, 1]], -1), root, flat


def spread(r, root):
    """贴图上每一行占多宽：尾柄细，只占中间一段，像素才匀。"""
    return np.interp(r, [0, root, r.max()], [.30, .34, 1.0])


def tail(st):
    P, r, axis, root, _ = grid()
    m, n = P.shape[:2]
    s = np.linspace(0, 1, n)
    uv = np.stack([.5 + (s - .5) * spread(r, root)[:, None] * .985, np.repeat(1 - (r / r[-1] * .985 + .0075)[:, None], n, 1)], -1).reshape(-1, 2)
    i, j = [q.ravel() for q in np.meshgrid(np.arange(m - 1), np.arange(n - 1), indexing="ij")]
    a = i * n + j
    F = np.stack([a, a + 1, a + n + 1, a + n], 1)
    V = P.reshape(-1, 3)
    d = np.cross(V[F[:, 2]] - V[F[:, 0]], V[F[:, 3]] - V[F[:, 1]])
    if (d * (V[F].mean(1) - np.repeat(axis, n, 0)[F].mean(1))).sum() < 0:
        F = F[:, ::-1]
    f = []
    for q in F:
        q = [int(k) for t, k in enumerate(q) if np.abs(V[k] - V[q[t - 1]]).max() > 1e-6]
        if len(q) > 2:
            f.append(q)
    a = np.interp(-95, -axis[:, 2], r)                                         # 链子从裙子上沿起，到尾叶根上
    knots = np.linspace(a, root, LINKS + 1)
    J = made(np.stack([np.interp(knots, r, axis[:, k]) for k in range(3)], -1))
    x = (np.clip(r, a, root) - a) / (root - a) * LINKS
    W = np.stack([np.clip(1 - np.abs(np.clip(x, .5, LINKS - .5) - i - .5), 0, 1) for i in range(LINKS)], -1) * ramp(r, a - 3.5, a + 1)[:, None]
    fin = ramp(np.abs(P[..., 0]), 3.0, 10.0) * ramp(r, root - 1, root + 6)[:, None]
    springs = [dict(name="tail", parent="Hips", points=(J * .01).tolist(), w={i: (W[:, i:i + 1] * (1 - fin)).ravel() for i in range(LINKS)},
                    feel=dict(kind="tail", stiff=.50, drag=.36, gravity=.14, radius=.036, limit=24))]
    e = P[-2]
    for side, tag in ((1, "l"), (-1, "r")):                                     # 两瓣尾叶各一根，挂在尾巴末节上
        p = np.stack([J[-1] + [2.8, .8, -.6], made(e[int(np.argmax(e[:, 0]))])]) * [side, 1, 1]
        springs.append(dict(name=f"tailfin_{tag}", parent=whale.BoneName(f"tail_{LINKS - 1}"), points=(p * .01).tolist(), w={0: (fin * (P[..., 0] * side > 0)).ravel()},
                            feel=dict(kind="tail", stiff=.62, drag=.40, gravity=.06, radius=.020, limit=26)))
    p = Part("battle_tail", made(V) * .01, f, "battle_deepseek_tail", uv, .0012, st.ink, bones={"Hips": np.ones(len(V))}, springs=springs, thin=np.ones(len(V)))
    p.gloss = np.full(len(V), 1.5)
    return p


# ---- 贴图 --------------------------------------------------------------------------------------------
@functools.lru_cache(None)
def sheet(name):
    """原画，底色和外圈的墨线用最近的画里颜色补上，取到边上也不会串色。"""
    a = np.asarray(Image.open(os.path.join(HERE, name + ".jpg")).convert("RGB"), np.float32) / 255
    out = (a[..., 1] > a[..., 0] + .08) & (a[..., 1] > a[..., 2] + .08)
    i = distance_transform_edt(distance_transform_edt(~out) < 7, return_distances=False, return_indices=True)
    return a[tuple(i)]


def pick(a, x, y):
    return np.stack([map_coordinates(a[..., c], [y, x], order=1, mode="nearest") for c in range(3)], -1)


def paint(st, path):
    P, r, axis, root, flat = grid()
    m, n = P.shape[:2]
    H = W = SIZE
    v = (np.arange(H) + .5) / H
    row = np.interp((v - .0075) / .985 * r[-1], r + np.arange(m) * 1e-6, np.arange(m))
    s = (((np.arange(W) + .5) / W - .5)[None] / (np.interp(row, np.arange(m), spread(r, root))[:, None] * .985) + .5).clip(0, 1)
    at = np.stack([np.broadcast_to(row[:, None], s.shape), s * (n - 1)], -1).reshape(-1, 2)
    N = grid_normals(P, True)
    if (N * (P - axis[:, None])).sum() < 0:
        N = -N
    q = RegularGridInterpolator((np.arange(m), np.arange(n)), np.concatenate([P, N, flat], -1))(at)
    p, nn, x, z = q[:, :3], unit(q[:, 3:6]), q[:, 6], q[:, 7]
    up = np.where(z > TOP - .6, 2 * (TOP - .6) - z, z)                         # 画只到裙摆，再往上把底下那段翻上去接着用
    w = lambda h: np.interp(h, STEM[::-1, 0], STEM[::-1, 3])
    x = np.where(z > TOP - .6, x / w(z) * w(up), x)
    back = pick(sheet("tail_b"), COL_B + x * .97 * CM, (TOP - up) / .05724)
    yc, half = (np.interp(z, STEM[::-1, 0], (STEM[::-1, 1] + STEM[::-1, 2]) / 2), np.interp(z, STEM[::-1, 0], (STEM[::-1, 2] - STEM[::-1, 1]) / 2))
    yc2, half2 = (np.interp(up, STEM[::-1, 0], (STEM[::-1, 1] + STEM[::-1, 2]) / 2), np.interp(up, STEM[::-1, 0], (STEM[::-1, 2] - STEM[::-1, 1]) / 2))
    side = pick(sheet("tail_l"), COL_L + (yc2 + np.clip((p[:, 1] - yc) / half, -1, 1) * half2 * .97) * CM, (TOP - up) / .05724)
    k = (ramp(np.abs(nn[:, 0]) - np.abs(nn[:, 1]), -.10, .10) * ramp(z, 30, 36))[:, None]      # 尾柄两侧用侧面图，尾叶整片用背面图
    col = back * (1 - k) + side * k
    col = (col * [1.12, 1.07, 1.09] + .008) * (1 - .25 * ramp(z, 84, 97))[:, None]
    e = (ramp(at[:, 0], m - 3.2, m - 1.5) * .55)[:, None]                        # 后缘一线透亮
    rim = np.array([int(st.rim[i:i + 2], 16) / 255 for i in (1, 3, 5)])
    col = col + (rim - col) * e
    Image.fromarray((np.clip(col, 0, 1).reshape(H, W, 3) * 255 + .5).astype(np.uint8)).save(path)
    return path


# ---- 对外 --------------------------------------------------------------------------------------------
def build(b=None, st=None):
    return [slim(tail(st or Style()), .80)]


def mats(texdir, st=None):
    st = st or Style()
    os.makedirs(texdir, exist_ok=True)
    m = Mat("#FFFFFF", st.shade, paint(st, os.path.join(texdir, "battle_deepseek_tail.png")), soft=.05)
    m.gloss = .35
    return {"battle_deepseek_tail": m}
