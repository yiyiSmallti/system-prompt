"""手绘的眉眼：睫毛、闭眼的睫毛、下睫毛、眉毛是照原画画好的大图（sheets/eyes，灰度加透明），按角色的色阶上色，
沿眼睑摊平成条贴到脸上；虹膜整张用。睫毛尖、笔触都在画里，网格只是顺着眼睑弯的几排格子，眨眼、表情照样是形态键。

face.Style(paint=eyes.Paint(...)) 就换成手绘的；不写 paint 还是原来用网格捏的那套。
"""
import functools
import os
from dataclasses import dataclass

import numpy as np
from PIL import Image
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import distance_transform_edt, gaussian_filter, map_coordinates

import head as H

SHEETS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "sheets/eyes")


@dataclass(frozen=True)
class Paint:
    """画法。色阶都是从深到浅；厚度是画里原来厚度的几倍，长度单位厘米。"""
    lash: tuple = ((0, "#BF6B52"), (.10, "#7A3A28"), (.26, "#54291C"), (.55, "#47251A"), (.80, "#1B0D0A"), (.92, "#3A1A11"), (1, "#8A3E28"))      # 睫毛从内眼角到尾尖的颜色
    glint: str = "#9C6A52"                         # 睫毛上那几笔反光
    lash_grow: float = 1.75                        # 上睫毛那条带子有多厚
    spike: float = .62                             # 带子上面那几根尖有多长
    tail: tuple = (-.34, -.18)                     # 内眼角那头伸出去多远
    shut_grow: float = 1.75
    brow: tuple = ("#8F3F22", "#B85A34", "#CF7448", "#E79A6C")
    brow_grow: float = 1.50
    lower: tuple = ("#A8574A", "#C06E5C", "#D08674", "#E2A694")
    lower_grow: float = 1.10
    lower_at: tuple = (.24, .16)                   # 下睫毛从眼睑的哪里开始，过了外眼角再伸多远
    lip: tuple = ("#8C3C33", "#D88676")            # 唇线：嘴角、中间
    warm: float = .42                              # 眉头底下那抹淡红多重；大人不要
    iris: str = "iris_amber"
    tones: tuple = ((-1, "#F0A878"), (-.74, "#FBCB98"), (-.50, "#F5AA6C"), (-.30, "#E8894C"), (-.12, "#C06D45"), (.02, "#8E5B52"), (.16, "#755A63"), (.46, "#665364"), (1, "#4A3442"))      # 虹膜从下到上的颜色
    hole: tuple = (.165, .31, .02)                 # 瞳孔：半宽、半高、比虹膜中心高多少（虹膜半径是 1）
    iris_rim: str = "#3E2630"
    pupil: str = "#28100E"


# 每件画的控制点（像素）：x、贴着眼睑的那条边、带子多厚。side 是从那条边往上长还是往下长
PIECES = {
    "lash": (1, ((4, 532, 4), (75, 496, 58), (150, 451, 74), (225, 415, 86), (300, 386, 97), (450, 343, 116), (600, 313, 127), (750, 295, 137), (900, 286, 145), (1050, 285, 149), (1200, 293, 154),
                 (1350, 310, 154), (1500, 339, 164), (1650, 376, 157), (1725, 395, 158), (1800, 409, 172), (1875, 412, 128), (1950, 399, 112), (2025, 350, 76), (2096, 262, 24))),
    "shut": (-1, ((5, 50, 3), (60, 68, 29), (120, 85, 41), (180, 98, 50), (240, 109, 56), (300, 117, 60), (360, 124, 62), (480, 131, 64), (600, 131, 68), (720, 124, 72), (840, 110, 78), (900, 100, 77),
                  (960, 88, 76), (1020, 74, 73), (1080, 60, 66), (1140, 44, 42), (1200, 20, 14), (1222, 6, 4))),
    "brow": (1, ((4, 100, 6), (75, 94, 42), (150, 83, 55), (225, 77, 59), (300, 70, 58), (450, 62, 55), (600, 59, 52), (750, 60, 47), (900, 63, 40), (1050, 71, 33), (1200, 84, 22), (1350, 110, 9), (1418, 131, 3))),
    "lower": (-1, ((5, 62, 3), (55, 84, 4), (110, 98, 6), (220, 116, 8), (330, 125, 11), (440, 129, 12), (550, 126, 13), (660, 115, 14), (715, 105, 14), (770, 93, 14), (825, 75, 20), (880, 54, 20), (935, 27, 11), (974, 5, 4))),
}
# 图集 1024x1024 里每件占哪几行，和这几行是离眼睑多高（厘米）
ROWS = {"lash": ((0, 288), (-.08, 1.16)), "shut": ((292, 512), (-.06, .98)), "brow": ((516, 676), (-.06, .54)), "lower": ((680, 880), (-.05, .55)), "lip": ((884, 916), (0, 1)), "glow": ((920, 1016), (0, 1)), "line": ((884, 916), (0, 1))}
SIZE = 1024


def rgb(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], float) / 255


@functools.lru_cache(None)
def _piece(name):
    a = np.asarray(Image.open(f"{SHEETS}/{name}.png").convert("LA"), np.float32) / 255
    return a[..., 0], a[..., 1]


def _strip(name, ramp, width, grow, spike=1.0, glint=None, n=SIZE):
    """把一件画摊平：横着从头到尾，竖着是离眼睑多高。width 是它在脸上多宽（厘米）。返回 (h, n, 4)。"""
    (r0, r1), (lo, hi) = ROWS[name]
    side, q = PIECES[name]
    q = np.array(q, float)
    k = width / (q[-1, 0] - q[0, 0])                                              # 一个像素多少厘米
    u = (np.arange(n * 2) + .5) / (n * 2)
    px = q[0, 0] + (q[-1, 0] - q[0, 0]) * u
    base, band = PchipInterpolator(q[:, 0], q[:, 1])(px), PchipInterpolator(q[:, 0], q[:, 2])(px)
    fat = 1 + (grow - 1) * H._step(.0, .14, u) * H._step(1.0, .84, u)                # 两头的尖不加厚
    h = (hi - (np.arange((r1 - r0) * 2) + .5) / ((r1 - r0) * 2) * (hi - lo))[:, None]
    up = np.where(h <= band * fat * k, h / (k * fat), band + (h - band * fat * k) / (k * spike))
    y = base - side * up
    g, al = _piece(name)
    pick = lambda a, m: map_coordinates(a, [y, np.broadcast_to(px, y.shape)], order=1, mode="constant", cval=0) if m else map_coordinates(a, [y, np.broadcast_to(px, y.shape)], order=1, mode="nearest")
    g, al = pick(g, 0), pick(al, 1)
    if glint:                                                                       # 沿长度变色：画里的深浅只管压暗、提亮
        c = np.stack([np.interp(u, [q for q, _ in ramp], v) for v in np.array([rgb(x) for _, x in ramp]).T], -1)[None]
        c = c * (.60 + .40 * np.clip(g / .16, 0, 1))[..., None]
        c = c + (rgb(glint) - c) * (.85 * H._step(.18, .62, g))[..., None]
    else:
        t = np.linspace(0, 1, len(ramp))
        c = np.stack([np.interp(g, t, v) for v in np.array([rgb(x) for x in ramp]).T], -1)
    out = np.concatenate([c, al[..., None]], -1)
    i = distance_transform_edt(al < .5, return_distances=False, return_indices=True)
    out[..., :3] = out[..., :3][tuple(i)]
    return out.reshape(r1 - r0, 2, n, 2, 4).mean((1, 3))


def spans(st):
    """每条在脸上从哪儿到哪儿 (x0, x1)。"""
    e, p = st.face.eye, st.paint
    x, _, _, _ = H.lid_curves(e, 60)
    b = np.array(st.brow)
    return {"lash": (e.inner[0] + p.tail[0], e.outer[0] + st.wing[0]), "shut": (e.inner[0] - .16, e.outer[0] + st.wing_shut[0]),
            "lower": (x[0] + (x[-1] - x[0]) * p.lower_at[0], e.outer[0] + p.lower_at[1]), "brow": (b[0, 0], b[-1, 0])}


def atlas(st, path):
    """一张图装下睫毛、闭眼睫毛、眉毛、下睫毛、唇线和鼻尖唇下的小高光。"""
    p, w = st.paint, {k: b - a for k, (a, b) in spans(st).items()}
    A = np.zeros((SIZE, SIZE, 4))
    for k, ramp, grow, spike, glint in (("lash", p.lash, p.lash_grow, p.spike, p.glint), ("shut", p.lash, p.shut_grow, 1.0, p.glint), ("brow", p.brow, p.brow_grow, 1.0, None), ("lower", p.lower, p.lower_grow, 1.3, None)):
        (r0, r1), _ = ROWS[k]
        A[r0:r1] = _strip(k, ramp, w[k], grow, spike, glint)
    u = (np.arange(SIZE) + .5) / SIZE
    (r0, r1), _ = ROWS["lip"]                                                      # 左半格唇线，右半格双眼皮线
    m = H._step(.10, .62, u * 2)[:, None]
    A[r0:r1, :SIZE // 2, :3] = (rgb(p.lip[0]) * (1 - m) + rgb(p.lip[1]) * m)[None, :SIZE // 2]
    A[r0:r1, :SIZE // 2, 3] = 1
    c = u * 2 - 1
    A[r0:r1, SIZE // 2:, :3] = rgb(st.crease_color)
    A[r0:r1, SIZE // 2:, 3] = (.95 * H._step(.0, .20, c) * H._step(1.0, .72, c))[None, SIZE // 2:]
    (r0, r1), _ = ROWS["glow"]
    y, x = np.mgrid[0:r1 - r0, 0:r1 - r0]
    d = np.hypot((x + .5) / (r1 - r0) * 2 - 1, (y + .5) / (r1 - r0) * 2 - 1)
    A[r0:r1, :r1 - r0] = np.dstack([np.ones((*d.shape, 3)), .92 * H._step(.92, .45, d)])
    Image.fromarray((np.clip(A, 0, 1) * 255 + .5).astype("uint8"), "RGBA").save(path)
    return path


def uv(name, u, h):
    (r0, r1), (lo, hi) = ROWS[name]
    v = 1 - (r0 + (hi - np.asarray(h)) / (hi - lo) * (r1 - r0)) / SIZE
    return np.stack(np.broadcast_arrays(np.clip(u, .5 / SIZE, 1 - .5 / SIZE), v), -1)


def iris(st, path, n=1024):
    """虹膜：画好的整张只取笔触的深浅，颜色按 tones 从下到上铺；边上收一圈深边，越往下越淡。"""
    p = st.paint
    c = np.asarray(Image.open(f"{SHEETS}/{p.iris}.png").convert("RGB").resize((n, n), Image.LANCZOS), float) / 255
    y, x = np.mgrid[0:n, 0:n]
    x, y = (x + .5) / n * 2 - 1, 1 - (y + .5) / n * 2
    r = np.hypot(x, y)
    lay = lambda c, k, a: c + (rgb(k) - c) * np.clip(a, 0, 1)[..., None]
    g = c.mean(-1)
    hole = H._step(.24, .13, g) * H._step(.60, .50, np.hypot(x / .55, y - .02))
    on = (r < .97) * (1 - hole)
    soft = gaussian_filter(g * on, n * .055) / np.maximum(gaussian_filter(on.astype(float), n * .055), 1e-3)
    k = np.clip(1 + (g / np.maximum(soft, 1e-3) - 1) * .9, .72, 1.30)
    t = y + .10 * x * x - .05 * x                                                  # 烟紫压下来的边是一条弧
    c = np.stack([PchipInterpolator([q for q, _ in p.tones], v)(np.clip(t, -1, 1)) for v in np.array([rgb(q) for _, q in p.tones]).T], -1)
    c = np.clip(c * k[..., None], 0, 1)
    c = lay(c, "#FFF3DE", .75 * np.exp(-((x + .02) / .26) ** 2 - ((y + .70) / .15) ** 2))      # 底下一团亮
    w, h, up = p.hole
    c = lay(c, "#6E3420", H._step(1.55, .95, np.hypot(x / w, (y - up) / h)) * .75)               # 瞳孔边上晕开一圈
    c = lay(c, p.pupil, H._step(1.12, .86, np.hypot(x / w, (y - up) / h)))
    c = lay(c, "#C9774A", H._step(.88, .97, r) * .80 * H._step(.05, -.40, y))
    c = lay(c, p.iris_rim, H._step(.88, .97, r) * .92 * H._step(-.60, .05, y))
    c = lay(c, p.iris_rim, .26 * H._step(.66, .94, r) * H._step(-.3, .3, y))
    Image.fromarray((np.clip(np.dstack([c, H._step(1.0, .985, r)]), 0, 1) * 255 + .5).astype("uint8"), "RGBA").save(path)
    return path


def shine(path, n=256):
    """高光：原画里只有瞳孔上头一小点。"""
    y, x = np.mgrid[0:n, 0:n]
    x, y = (x + .5) / n * 2 - 1, 1 - (y + .5) / n * 2
    a = H._step(1.12, .88, np.hypot((x - .02) / .080, (y - .30) / .125))
    Image.fromarray((np.dstack([np.ones((n, n, 3)), a]) * 255 + .5).astype("uint8"), "RGBA").save(path)
    return path


# ---- 贴到脸上 ------------------------------------------------------------------------------------------
def _grid(put, x, z, name, h, lift, squash=1.0, side=1):
    """顺着 (x, z) 这条线铺格子：h 是几排的高度，lift(排, 列) 是离脸多远。返回 (点, 面, uv)。"""
    n = len(x)
    u = (x - x[0]) / (x[-1] - x[0])
    P = np.concatenate([put(np.stack([x, z + side * a * squash], -1), lift(i, u)) for i, a in enumerate(h)])
    F = [[i * n + j, i * n + j + 1, (i + 1) * n + j + 1, (i + 1) * n + j] for i in range(len(h) - 1) for j in range(n - 1)]
    if side < 0:
        F = [f[::-1] for f in F]
    return P, F, np.concatenate([uv(name, u, a) for a in h])


def _line(st, e):
    """上睫毛的下沿：内眼角外面一点起，沿着上眼睑，过了外眼角挑出去。x -> z。"""
    x, up, _, t = H.lid_curves(e, 40)
    k = (t > .05) & (t < .985)
    a, b = np.array([e.inner[0] + st.paint.tail[0], e.inner[1] + st.paint.tail[1]]), np.array(e.outer) + st.wing
    w = b - e.outer
    X = np.concatenate([[a[0], (a[0] + x[0]) / 2 + .02], x[k], [e.outer[0], e.outer[0] + w[0] * .30, e.outer[0] + w[0] * .56, b[0]]])
    z1 = float(np.interp(e.outer[0], x, up))
    Z = np.concatenate([[a[1], a[1] + (up[k][0] - a[1]) * .52], up[k], [z1 + .03, z1 + w[1] * .02, z1 + w[1] * .22, b[1]]])
    return PchipInterpolator(X, Z), a[0], b[0]


def _put(S, f, skin_at):
    """脸面上的点；外眼角以外顺着眼角那一点的斜度走，不跟着太阳穴拐弯。"""
    e = f.eye
    xo = e.outer[0]
    s = skin_at(S, f, [xo - .05, xo + .05], [e.outer[1]] * 2)
    slope = (s[1, 1] - s[0, 1]) / (s[1, 0] - s[0, 0])

    def put(q, lift):
        p = skin_at(S, f, np.clip(np.minimum(q[:, 0], xo), .2, None), q[:, 1], lift)
        ex = np.maximum(q[:, 0] - xo, 0)
        p[:, 0] += ex
        p[:, 1] += slope * ex
        return p
    return put


def upper(S, f, st, skin_at):
    """睁着眼的睫毛。快闭上时收成一条线，让位给 shut。"""
    e, c = f.eye, f.eye.close
    line, a, b = _line(st, e)
    x = np.unique(np.concatenate([np.linspace(a, b, 30), [e.outer[0]]]))
    out = PchipInterpolator([0, .12, .3, .6, .82, 1], [.03, .08, .16, .19, .12, .03])
    h = (-.08, .10, .34, .62, .88, 1.16)
    fall = (1.0, .92, .55, .20, .10, .08)
    lift = lambda i, u: .02 + out(u) * fall[i]
    return _grid(_put(S, f, skin_at), x, line(x), "lash", h, lift, 1 - H._step(.50, .97, c))


def shut(S, f, st, skin_at):
    """闭上眼的睫毛：搭在下眼睑上，尖朝下。睁着眼时收成一条线藏在睫毛后面。"""
    e, c = f.eye, f.eye.close
    x0, x1 = spans(st)["shut"]
    x = np.linspace(x0, x1, 26)
    lx, up, _, _ = H.lid_curves(e, 40)
    X = np.concatenate([[x0], lx[2:-1], [e.outer[0] + .02, x1]])
    Z = np.concatenate([[up[0] + .10], up[2:-1], [up[-1] + .05, up[-1] + st.wing_shut[1]]])
    k = H._step(.50, 1.0, c)
    z = PchipInterpolator(X, Z)(x) + .22 * k
    h = (-.06, .12, .34, .62, .98)
    return _grid(_put(S, f, skin_at), x, z, "shut", h, lambda i, u: .03 + (.05 + .09 * np.sin(np.pi * u)) * (.55, .9, 1.0, .8, .6)[i] * k, k, -1)


def lower(S, f, st, skin_at):
    e, c = f.eye, f.eye.close
    x0, x1 = spans(st)["lower"]
    x = np.linspace(x0, x1, 18)
    lx, _, lo, _ = H.lid_curves(e, 40)
    X = np.append(lx, x1)
    Z = np.append(lo, lo[-1] + .16)
    z = PchipInterpolator(X, Z)(x) + .035 - .12 * c
    return _grid(_put(S, f, skin_at), x, z, "lower", (-.05, .08, .28, .55), lambda i, u: np.full(len(u), (.02, .045, .05, .04)[i]), 1.0, -1)


def lift(move, k):
    """表情让眉毛每一处抬多少，k 从眉头 0 到眉尾 1。move 是 (内端 dz, 外端 dz, 内端 dx, 中段 dz, 只有眉头那一小截翘多少)，后两个可以不写。"""
    a = np.append(np.asarray(move, float), np.zeros(5 - len(move)))
    return a[0] * (1 - k) ** 1.2 + a[1] * k + a[3] * 4 * k * (1 - k) + a[4] * (1 - k) ** 5


def brow(S, f, st, skin_at, move):
    """眉毛。move 见 lift。"""
    b = np.array(st.brow, float)
    x = np.linspace(b[0, 0], b[-1, 0], 24)
    u = (x - x[0]) / (x[-1] - x[0])
    z = PchipInterpolator(b[:, 0], b[:, 1])(x) + lift(move, u)
    return _grid(lambda q, l: skin_at(S, f, q[:, 0] + move[2] * (1 - u), q[:, 1], l), x, z, "brow", (-.06, .12, .32, .54), lambda i, u: np.full(len(u), .05))
