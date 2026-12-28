"""DeepSeek 战斗服的布面：把分层原画（art/deepseek_battle/）里的金线花纹、围裙、星空尾巴直接取到衣服的贴图上。

vines()                     斗篷背面下摆那一路金线卷草，沿着金边拉直成一条 (高, 宽, 4)，最下一行就是金边
paste(k, S, a0, a1, b, u)   把它一正一反地接着铺到图集的格子上：金边落在 b，一个单位 u 个像素
apron(k, bib, top)          围裙那块布，照正面图摆好的位置取色，花边和底色不要
"""
import functools
import os

import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import distance_transform_edt, gaussian_filter, gaussian_filter1d, map_coordinates, median_filter

HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "art", "deepseek_battle")
CM = 16.28                               # 中段图一厘米几个像素（人物站好以后的厘米）
AXIS, CHIN, ROW = 631, 129.06, 19.95     # 正面中段图：身体中轴在第几列，下巴离地多高、在第几行
UP = 84                                  # 花纹从金边往上取多少像素


@functools.lru_cache(None)
def sheet(name):
    return np.asarray(Image.open(os.path.join(HERE, name + ".jpg")).convert("RGB"), np.float32) / 255


def pick(a, y, x):
    return np.stack([map_coordinates(a[..., c], [y, x], order=1, mode="nearest") for c in range(a.shape[-1])], -1)


@functools.lru_cache(1)
def vines():
    a = sheet("cape_b")
    gold = (a[..., 0] > a[..., 2] + .18) & (a[..., 0] > .55) & (a[..., 1] > .4)
    x = np.arange(250, 606)
    y = gaussian_filter1d(median_filter(np.array([np.flatnonzero(gold[:, i]).max() for i in x], float), 15), 6)
    P = np.stack([x, y], -1)
    s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(P, axis=0).T))])
    P = np.stack([np.interp(np.arange(0, s[-1]), s, P[:, k]) for k in (0, 1)], -1)
    d = gaussian_filter1d(np.gradient(P, axis=0), 8, axis=0)
    n = np.stack([d[:, 1], -d[:, 0]], -1) / np.linalg.norm(d, axis=1)[:, None]                 # 朝上
    h = np.arange(UP, -1, -1.0)[:, None]
    c = pick(a, P[:, 1] + n[:, 1] * h, P[:, 0] + n[:, 0] * h)
    al = np.clip((c[..., 0] - c[..., 2] - .06) / .24, 0, 1) * np.clip((h - 5) / 3, 0, 1)      # 只要金线；金边本身另有立体的一道
    return np.dstack([np.clip(c * 1.03, 0, 1), al])


def paste(k, S, a0, a1, b, u, deep="#8E5C3A"):
    """横着从 a0 铺到 a1，一段正、一段反，接头对得上；先压一层偏一点的深色，像绣出来的厚度。"""
    H, W = S.shape[:2]
    for off, dark in ((.07, True), (0, False)):
        x, y = (k.A - a0 - off) * u, H - 1 - (b - k.B + off) * u
        m = (k.A >= a0) & (k.A <= a1) & (y > 0) & (y < H - 1)
        q = x[m] % (2 * W)
        c = pick(S, y[m], np.where(q < W, q, 2 * W - 1 - q))
        rgb = np.array([int(deep[i:i + 2], 16) / 255 for i in (1, 3, 5)], np.float32) if dark else c[:, :3]
        k.col[m] += (rgb - k.col[m]) * (c[:, 3:] * (.8 if dark else 1)).astype(np.float32)


# 制作坐标的高度 -> 站好以后的高度、横着缩到几成（体型和站姿定的，量自成品）
ZM, ZP, XR = (81, 87, 93, 99, 105, 111, 112.4), (73.2, 78.8, 84.5, 90.1, 95.7, 101.2, 102.5), (.908, .91, .91, .905, .777, .683, .68)
PANEL = ((552, 462), (522, 520), (510, 600), (510, 680), (527, 735), (562, 770), (610, 786), (652, 786), (700, 770), (736, 735), (752, 680), (752, 600), (740, 520), (710, 462))


def apron(k, top):
    """k 的格子：A = x + 10，B = top - z。"""
    a = sheet("apron")
    m = Image.new("L", a.shape[1::-1])
    ImageDraw.Draw(m).polygon(PANEL, fill=255)
    i = distance_transform_edt(np.asarray(m) == 0, return_distances=False, return_indices=True)
    a = a[tuple(i)]
    x, z = k.A - 10, top - k.B
    e = np.clip((x - .5) / 3.5, 0, 1) ** 2 * (3 - 2 * np.clip((x - .5) / 3.5, 0, 1))       # 小鲸鱼往里往上挪一点，尾巴不被花边盖住
    x, z = x + 1.7 * e, z - 1.2 * e
    c = pick(a, ROW + (CHIN - np.interp(z, ZM, ZP)) * CM, AXIS + x * np.interp(z, ZM, XR) * CM)
    k.col[:] = np.clip(c * 1.01, 0, 1)
