"""布：衬衫、裙子、丝带、袜子这些平整的料子。纱比屏幕上一个像素还细，用不着一根一根长高斯（毛线在 yarn.py，头发在 splat.py），
铺一张按实际尺寸织出来的织纹，再加一道顺着纱、跟着镜头走的反光。

    weave.dress(w, {"skirt": weave.Cloth("twill", .7e-3, .10), …})     w 是 closet.outfit 的结果，键是材质名
    tile(kind) -> 贴图                                                  64×64 根纱的一块，四边接得上，平均是中灰

每个部件多一套坐标 Part.cloth：把布摊平以后每个顶点在哪里（横、竖，单位米），所以裁片再怎么弯、贴图再怎么拉，纱都一样粗。
"""
import os
from dataclasses import dataclass, replace

import numpy as np

import closet
import yarn

THREADS, PX = 64, 16                          # 一块几根纱、一根纱几个像素


@dataclass(frozen=True)
class Cloth:
    kind: str = "plain"                       # plain 平纹 / oxford 牛津纺 / twill 斜纹 / satin 缎纹 / jersey 细针织
    pitch: float = .6e-3                      # 一根纱多宽（米）
    grain: float = .05                        # 织纹的深浅：最亮、最暗的地方差布色几成
    sheen: tuple = None                       # 顺着纱的反光：(颜色, 多强, 多窄)
    along: str = "y"                          # 发亮的纱朝哪边：x 横、y 竖
    sheer: str = None                         # 薄料子底下透出来的颜色，透几成写在贴图的 alpha 里
    soft: float = None                        # 明暗交界的宽度，不给就不改
    mat: str = None                           # 换成单独一种材质，免得同一张贴图上的珠子、流苏也变成布


def _over(kind, i, j):
    """第 i 根纬纱和第 j 根经纱交叉的地方，经纱在上面吗。"""
    if kind == "plain":
        return (i + j) % 2 == 0
    if kind == "oxford":
        return (i + j // 2) % 2 == 0
    if kind == "twill":
        return (j - i) % 4 < 2
    if kind == "satin":
        return (3 * j - i) % 8 != 0
    raise KeyError(kind)


def _wobble(n, rng, k):
    """绕一圈接得上的随机起伏，n 个数，标准差 1。"""
    f = np.fft.rfft(rng.normal(size=n))
    f[0], f[k:] = 0, 0
    w = np.fft.irfft(f, n)
    return w / w.std()


def _relief(h, dark):
    """高度 -> 深浅：斜上方来的光，加上凹处的暗。"""
    from scipy.ndimage import gaussian_filter
    dx, dy = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) / 2, (np.roll(h, -1, 0) - np.roll(h, 1, 0)) / 2
    n = np.stack([-dx, -dy, np.full_like(h, .5)], -1)
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    lit = n @ (np.array([.30, -.52, .80]) / np.linalg.norm([.30, -.52, .80]))
    pit = h - gaussian_filter(h, PX * .55, mode="wrap")
    return lit + dark * pit


def _woven(kind, rng):
    n, s = THREADS, THREADS * PX
    y, x = np.mgrid[0:s, 0:s] / PX
    up = np.array([[_over(kind, i, j) for j in range(n)] for i in range(n)], float) * 2 - 1
    # 每根纱自己有点弯、有点粗细
    bend = np.stack([_wobble(s, rng, 24) for _ in range(n)]), np.stack([_wobble(s, rng, 24) for _ in range(n)])
    J, I = np.floor(x).astype(int), np.floor(y).astype(int)
    P, Q = np.mgrid[0:s, 0:s]
    a, b = x - J - .5 + .035 * bend[0][J, P], y - I - .5 + .035 * bend[1][I, Q]
    ease = lambda t: (1 - np.cos(np.pi * t)) / 2

    def along(t, get):
        k = np.floor(t - .5).astype(int)
        f = ease(np.clip((t - .5 - k - .15) / .70, 0, 1))
        return get(k % n) * (1 - f) + get((k + 1) % n) * f
    warp, weft = along(y, lambda k: up[k, J]), along(x, lambda k: -up[I, k])
    r = .5 * (1 + .06 * bend[1][J, P]), .5 * (1 + .06 * bend[0][I, Q])
    H = [np.sqrt(np.clip(1 - (t / q) ** 2, 0, 1)) * .62 + z * .30 for t, q, z in ((a, r[0], warp), (b, r[1], weft))]
    lone = rng.normal(size=(2, n)) * .10 + (.34 if kind == "twill" else 0) * np.array([[1], [-1]])       # 斜纹的经纱亮、纬纱暗，远看才是一道道斜的
    h = np.maximum(*H)
    top = H[0] > H[1]
    return _relief(h * PX * .5, .16) + np.where(top, lone[0][J], lone[1][I])


def _knit(rng):
    """袜子的细针织：一列列 V 字。"""
    n, s = THREADS, THREADS * PX
    y, x = np.mgrid[0:s, 0:s] / PX
    J, side = np.floor(x).astype(int), 0
    a = x - J - .5
    t = y - np.abs(a) * 1.1                                                          # 两股往中间斜下去
    k = np.floor(t)
    h = np.sqrt(np.clip(1 - ((np.abs(a) - .25) / .27) ** 2, 0, 1)) * (.55 + .45 * np.sqrt(np.clip(1 - ((t - k - .5) / .52) ** 2, 0, 1)))
    row = rng.normal(size=n) * .08
    return _relief(h * PX * .4, .14) + row[k.astype(int) % n]


def tile(kind):
    from PIL import Image
    path = f"{closet.CACHE}/weave_{kind}.png"
    if not os.path.exists(path):
        rng = np.random.default_rng(3)
        g = _knit(rng) if kind == "jersey" else _woven(kind, rng)
        g = (g - g.mean()) / np.abs(np.percentile(g - g.mean(), (2, 98))).max()
        g = np.clip(g, -1, 1)
        g -= g.mean()
        os.makedirs(closet.CACHE, exist_ok=True)
        Image.fromarray(np.clip(g * 127 + 128, 0, 255).astype("uint8"), "L").save(path)
    return path


def chart(p):
    """部件每个顶点在摊平的布上的位置 (横, 竖)，米。竖是贴图里往下的方向；一片一片各摊各的，纱的位置互相错开。"""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    v, T = np.asarray(p.v, float), np.array([[q[0], q[i], q[i + 1]] for q in p.f for i in range(1, len(q) - 1)])
    P, U = v[T], np.asarray(p.uv, float)[T]
    a, b, s, t = P[:, 1] - P[:, 0], P[:, 2] - P[:, 0], U[:, 1] - U[:, 0], U[:, 2] - U[:, 0]
    det = s[:, 0] * t[:, 1] - s[:, 1] * t[:, 0]
    down = -(b * s[:, :1] - a * t[:, :1]) * np.sign(det)[:, None]                    # 贴图里 v 减小的方向
    size = np.linalg.norm(down, axis=1, keepdims=True)
    down = np.where(size > 1e-12, down / np.maximum(size, 1e-12), [0, 0, -1.0])
    n, lab = connected_components(coo_matrix((np.ones(len(T) * 3), (T.ravel(), np.roll(T, 1, 1).ravel())), (len(v),) * 2), directed=False)
    C = yarn.flatten(v, T, down)
    for i in range(n):
        on = lab == i
        C[on] += np.array([.0137, .0291]) * i - C[on].min(0)
    return C


def dress(w, cloths):
    """给一身衣服的材质配料子。cloths：{材质名: Cloth}，或 {(材质名, 部件名开头, …): Cloth} 只换这几件。"""
    for key, c in cloths.items():
        name, only = (key[0], key[1:]) if isinstance(key, tuple) else (key, ("",))
        m = replace(w.mats[name], weave=c.kind, pitch=c.pitch, grain=c.grain, sheen=c.sheen, along=c.along, sheer=c.sheer)
        if c.soft is not None:
            m.soft = c.soft
        w.mats[c.mat or name] = m
        for p in w.parts:
            if p.mat == name and p.name.startswith(only):
                p.cloth, p.mat = chart(p), c.mat or name
    return w
