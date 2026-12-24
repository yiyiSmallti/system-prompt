"""手绘感贴图：numpy + Pillow 画色块和笔触，种子固定，不用照片。
layout() 只算图集分区（建模要用），paint(out) 才真正画图。"""
import math
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
import kit

FONT = '/usr/share/fonts/opentype/noto/Noto%sCJK-%s.ttc'
_f = {}


def font(size, face='Serif', w='Bold'):
    k = (face, w, int(size))
    if k not in _f:
        _f[k] = ImageFont.truetype(FONT % (face, w), int(size), index=2)      # 2 = 简体
    return _f[k]


def rgb(h):
    return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))


def arr(h):
    return np.array(rgb(h), float)


# ---------- 噪声与平铺画布 ----------
def noise(w, h, fx, fy, seed):
    """可平铺的平滑噪声，按分位数拉成 0–1 均匀分布，方便按覆盖率取色块。"""
    g = np.random.default_rng(seed).random((fy, fx))
    x, y = np.arange(w) * fx / w, np.arange(h) * fy / h
    i, j = x.astype(int), y.astype(int)
    u, v = kit.smooth(x - i), kit.smooth(y - j)
    i1, j1 = (i + 1) % fx, (j + 1) % fy
    a = g[np.ix_(j, i)] * (1 - u) + g[np.ix_(j, i1)] * u
    b = g[np.ix_(j1, i)] * (1 - u) + g[np.ix_(j1, i1)] * u
    return a * (1 - v)[:, None] + b * v[:, None]


def fbm(w, h, fx, fy, seed, octv=3, uniform=True):
    n = sum(noise(w, h, fx * 2 ** k, fy * 2 ** k, seed * 31 + k) * .55 ** k for k in range(octv))
    if uniform:
        s = np.sort(n[::4, ::4].ravel())
        n = np.searchsorted(s, n.ravel()).reshape(n.shape) / len(s)
    return n


def cov(n, c, soft=.03):
    """覆盖率约 c 的色块遮罩，边缘带一点柔。"""
    return np.clip((n - (1 - c)) / soft + .5, 0, 1)


def mix(im, col, m):
    c = arr(col) if isinstance(col, str) else np.asarray(col, float)
    return im * (1 - m[..., None]) + c * m[..., None]


def flat(w, h, col):
    return np.ones((h, w, 3)) * arr(col)


class Tile:
    """超采样的平铺画布：越界的笔触在对边补画。"""

    def __init__(self, a, ss=2, wrapy=True):
        self.h, self.w = a.shape[:2]
        self.ss, self.wy = ss, wrapy
        self.im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).resize((self.w * ss, self.h * ss), Image.BICUBIC)
        self.d = ImageDraw.Draw(self.im)

    def poly(self, p, c):
        p = np.asarray(p, float)
        lo, hi = p.min(0), p.max(0)
        for dx in (0, self.w if lo[0] < 0 else (-self.w if hi[0] > self.w else 0)):
            for dy in (0, (self.h if lo[1] < 0 else (-self.h if hi[1] > self.h else 0)) if self.wy else 0):
                self.d.polygon([((x + dx) * self.ss, (y + dy) * self.ss) for x, y in p], fill=c)
                if dy == 0 and dx == 0 and lo[0] >= 0 and hi[0] <= self.w and lo[1] >= 0 and hi[1] <= self.h:
                    return

    def out(self):
        return np.asarray(self.im.resize((self.w, self.h), Image.LANCZOS), float)


def leafpts(x, y, L, W, a, n=7, bend=0.):
    """尖叶轮廓。"""
    t = np.linspace(0, 1, n)
    w = W * np.sin(np.pi * t ** .8) ** .9
    c = bend * np.sin(np.pi * t) * L
    up, dn = np.stack([t * L, c + w], 1), np.stack([t * L, c - w], 1)[::-1]
    p = np.concatenate([up, dn[1:-1]])
    ca, sa = math.cos(a), math.sin(a)
    return p @ np.array([[ca, sa], [-sa, ca]]) + (x, y)


def dither_shade(c, k):
    return tuple(int(max(0, min(255, v * k))) for v in rgb(c))


# ---------- 平铺底料 ----------
def t_moss(W=1024):
    n1, n2, n3 = fbm(W, W, 3, 3, 1), fbm(W, W, 8, 8, 2), fbm(W, W, 18, 18, 3)
    a = flat(W, W, '#8CB862')
    a = mix(a, '#9AC46C', cov(n1, .46, .05))
    a = mix(a, '#79A658', cov(n2, .27, .04))
    a = mix(a, '#6C9A55', cov(n2, .10, .03))
    a = mix(a, '#AED07A', cov(n3, .12, .03) * cov(n1, .62, .1))
    T, r = Tile(a), np.random.default_rng(11)
    for i in range(1900):                       # 三片一簇的短草
        x, y, A = *(r.random(2) * W), r.random() * 6.28
        lum = a[int(y) % W, int(x) % W].mean()
        c = ['#B9DA86', '#A3CB70', '#C6E394'][i % 3] if (i % 5 < 3) else ['#6B9A55', '#5F8F52'][i % 2]
        if lum > 178 and i % 5 < 3:
            c = '#C9E598'
        for k in (-.5, 0, .5):
            L = r.uniform(9, 19) * (1 - abs(k) * .4)
            T.poly(leafpts(x, y, L, r.uniform(1.1, 1.9), A + k, 5, k * .2), rgb(c))
    for i in range(46):                         # 小白花、落瓣、几片枯叶
        x, y = r.random(2) * W
        if i % 3 == 0:
            for k in range(5):
                T.poly(leafpts(x, y, 5, 2.1, k * 1.257 + i, 6), rgb('#FFF8EC'))
            T.poly([(x - 1.6, y - 1.6), (x + 1.6, y - 1.6), (x + 1.6, y + 1.6), (x - 1.6, y + 1.6)], rgb('#F2C94E'))
        elif i % 3 == 1:
            T.poly(leafpts(x, y, 9, 3.1, r.random() * 6.3, 7), rgb('#F6C6D6'))
        else:
            T.poly(leafpts(x, y, 15, 4, r.random() * 6.3, 7), rgb('#C79A5B'))
    return T.out()


def t_dirt(W=1024):
    n1, n2, n3 = fbm(W, W, 3, 3, 5), fbm(W, W, 9, 9, 6), fbm(W, W, 26, 26, 7, 2)
    a = flat(W, W, '#C9AE8A')
    a = mix(a, '#D3BB98', cov(n1, .45, .05))
    a = mix(a, '#B89B79', cov(n2, .26, .04))
    a = mix(a, '#A98D70', cov(n2, .08, .03))
    a = mix(a, '#DDC8A8', cov(n3, .10, .03))
    T, r = Tile(a), np.random.default_rng(12)
    for i in range(240):                        # 小石子：暗底 + 亮面
        x, y, s = *(r.random(2) * W), r.uniform(3, 9)
        q = np.array([(math.cos(t) * s * r.uniform(.8, 1.15), math.sin(t) * s * .75 * r.uniform(.8, 1.1)) for t in np.linspace(0, 5.6, 7)])
        T.poly(q + (x + 1.5, y + 2), rgb('#967D68'))
        T.poly(q + (x, y), rgb(['#DAD2C4', '#CFC5B6', '#C2B7AB'][i % 3]))
    for i in range(420):                        # 落叶
        x, y, A, L = *(r.random(2) * W), r.random() * 6.28, r.uniform(13, 25)
        c = ['#A9763F', '#C08A46', '#D2A152', '#8E9A4E', '#B5683F', '#9DB05C'][int(r.integers(6))]
        T.poly(leafpts(x + 1.6, y + 2.4, L, L * .22, A, 8, .1), dither_shade('#9A7F67', .92))
        T.poly(leafpts(x, y, L, L * .22, A, 8, .1), rgb(c))
        ca, sa = math.cos(A), math.sin(A)
        T.poly([(x, y), (x + ca * L * .8 - sa * .7, y + sa * L * .8 + ca * .7), (x + ca * L * .8 + sa * .7, y + sa * L * .8 - ca * .7)], dither_shade(c, 1.16))
    for i in range(60):
        x, y = r.random(2) * W
        T.poly(leafpts(x, y, 9, 3, r.random() * 6.3, 7), rgb('#F6C6D6'))
    return T.out()


def _cells(W, n, seed, jit=.8):
    """平铺的泰森格：每像素最近两粒的序号与距离。"""
    from scipy.spatial import cKDTree
    r = np.random.default_rng(seed)
    g = np.stack(np.meshgrid(np.arange(n), np.arange(n)), -1).reshape(-1, 2) + .5
    p = (g + (r.random(g.shape) - .5) * jit) * W / n
    q = np.concatenate([p + (i * W, j * W) for i in (-1, 0, 1) for j in (-1, 0, 1)])
    y, x = np.mgrid[0:W, 0:W]
    d, i = cKDTree(q).query(np.stack([x, y], -1).reshape(-1, 2).astype(np.float32), k=2, workers=4)
    return q, i[:, 0].reshape(W, W), i[:, 0].reshape(W, W) % len(p), d[:, 0].reshape(W, W), d[:, 1].reshape(W, W), len(p)


def t_gravel(W=1024):
    q, i, c, d1, d2, m = _cells(W, 50, 21)
    r = np.random.default_rng(22)
    pal = np.array([arr(h) for h in ('#E4DFD5', '#DAD4CA', '#EEEAE2', '#CFC9C2', '#D6D0CC', '#C5C0BE')])
    col = pal[r.choice(6, m, p=[.28, .26, .18, .14, .09, .05])]
    a = col[c]
    y, x = np.mgrid[0:W, 0:W]
    lx, ly = (x - q[i, 0]), (y - q[i, 1])
    e = (d2 - d1)
    a = a * (1 + np.clip((-lx - ly) / 16, -1, 1) * .055)[..., None]     # 左上亮、右下暗
    a = mix(a, '#A9A2A6', 1 - np.clip((e - 1.6) / 1.4, 0, 1))
    n = fbm(W, W, 3, 3, 23)
    a = a * (1 - .045 * cov(n, .4, .12))[..., None]
    return a


def t_stone(W=1024):
    n1, n2, n3 = fbm(W, W, 3, 3, 31), fbm(W, W, 8, 7, 32), fbm(W, W, 30, 26, 33, 2)
    a = flat(W, W, '#D3CFC7')
    a = mix(a, '#DAD6CE', cov(n1, .45, .14))
    a = mix(a, '#CCC8C1', cov(n2, .24, .12))
    a = mix(a, '#C6C2BC', cov(n2, .06, .08))
    a = mix(a, '#DFDBD3', cov(n3, .08, .05))
    n4 = fbm(W, W, 13, 13, 34)
    a = mix(a, '#C6CCB6', cov(n4, .035, .03) * .5)                     # 地衣，小而淡
    T, r = Tile(a), np.random.default_rng(35)
    for i in range(240):                        # 凿痕：短而斜的亮/暗笔触
        x, y, L = *(r.random(2) * W), r.uniform(14, 46)
        T.poly(leafpts(x, y, L, r.uniform(1., 2.4), -.7 + r.normal() * .35, 6), rgb(['#E1DDD6', '#C1BDB8', '#C9C5BF'][i % 3]))
    for i in range(4):                          # 细裂纹
        x, y, A = *(r.random(2) * W), r.random() * 6.28
        for k in range(9):
            L = r.uniform(12, 30)
            T.poly([(x, y), (x + math.cos(A) * L, y + math.sin(A) * L), (x + math.cos(A) * L + 1.3, y + math.sin(A) * L + 1.3), (x + 1.5, y + .8)], rgb('#ADA9A9'))
            x, y, A = x + math.cos(A) * L, y + math.sin(A) * L, A + r.normal() * .55
    return T.out()


def t_rock(W=1024):
    """山岩：横向错开的大块面，上沿亮、下沿暗，断续的裂缝，石顶一点青苔。"""
    from scipy.spatial import cKDTree
    nx, ny, k = 5, 11, 2.3                                   # 块宽约 .9 米、高约 .4 米
    r = np.random.default_rng(61)
    g = np.stack(np.meshgrid(np.arange(nx), np.arange(ny)), -1).astype(float)
    g[1::2, :, 0] += .5
    c = (g.reshape(-1, 2) + .5 + (r.random((nx * ny, 2)) - .5) * (.75, .55)) * (W / nx, W * k / ny)
    q = np.concatenate([c + (i * W, j * W * k) for i in (-1, 0, 1) for j in (-1, 0, 1)])
    y, x = np.mgrid[0:W, 0:W].astype(float)
    x2 = x + (noise(W, W, 5, 7, 62) - .5) * 96 + (noise(W, W, 14, 17, 67) - .5) * 26
    y2 = (y + (noise(W, W, 4, 6, 63) - .5) * 46 + (noise(W, W, 13, 16, 68) - .5) * 15) * k
    d, i = cKDTree(q).query(np.stack([x2, y2], -1).reshape(-1, 2), k=2, workers=4)
    i0, d1, d2 = i[:, 0].reshape(W, W), d[:, 0].reshape(W, W), d[:, 1].reshape(W, W)
    pal = np.array([arr(h) for h in ('#CBC3B9', '#C2BAB2', '#D5CEC3', '#B8B0AC', '#CEC4B6', '#BDB7B4')])
    a = pal[r.choice(6, nx * ny, p=[.26, .2, .18, .12, .14, .10])][i0 % (nx * ny)]
    ly = (y2 - q[i0, 1]) / (W * k / ny)
    lx = (x2 - q[i0, 0]) / (W / nx)
    f = fbm(W, W, 6, 9, 64)
    a = mix(a, '#E3DDD2', np.clip((-ly - .20 + (f - .5) * .24) / .05, 0, 1) * .8)            # 上沿受光
    a = mix(a, '#A8A0A3', np.clip((ly + .25 * lx - .30 + (f - .5) * .26) / .05, 0, 1) * .62)  # 下沿转暗
    e = d2 - d1
    n = fbm(W, W, 5, 5, 65)
    a = mix(a, '#9A929B', np.clip((8 - e) / 5, 0, 1) * cov(n, .30, .16))
    s = fbm(W, W, 3, 22, 69, 2)                                # 长长的层理
    a = mix(a, '#ABA3A5', cov(s, .10, .03) * .55)
    a = mix(a, '#DDD6CB', cov(1 - s, .08, .03) * .5)
    a = mix(a, '#A9BC86', np.clip((-ly - .30 + (f - .5) * .3) / .05, 0, 1) * cov(fbm(W, W, 4, 5, 66), .24, .05) * .85)
    T = Tile(a)
    for _ in range(9):                                        # 斜裂纹
        x0, y0, A = *(r.random(2) * W), r.choice([1.1, 1.9]) + r.normal() * .25
        for s in range(7):
            L, w = r.uniform(16, 38), 2.6 * (1 - s / 8)
            x1, y1 = x0 + math.cos(A) * L, y0 + math.sin(A) * L
            T.poly([(x0, y0), (x1, y1), (x1 + w, y1), (x0 + w * 1.2, y0)], rgb('#948C95'))
            x0, y0, A = x1, y1, A + r.normal() * .5
    return T.out()


def t_roof(W=1024):
    """铜皮瓦：一格 0.3 米一层，横向错缝。图上方 = 坡上方。"""
    rows, cols = 8, 4
    r = np.random.default_rng(41)
    a = flat(W, W, '#83BFAB')
    rh, cw = W // rows, W // cols
    pal = ['#83BFAB', '#8CC8B3', '#79B5A2', '#90CBB8', '#7FBBAA']
    for i in range(rows):
        for j in range(cols):
            x = (j * cw + (i % 2) * cw // 2) % W
            c = arr(pal[int(r.integers(5))])
            xs = (np.arange(cw) + x) % W
            a[i * rh:(i + 1) * rh, xs] = c
    n = fbm(W, W, 26, 5, 42)
    a = mix(a, '#9AD3BF', cov(n, .16, .05) * .7)
    a = mix(a, '#6EA998', cov(1 - n, .13, .05) * .6)
    y = np.arange(W) % rh
    a = mix(a, '#5E9A8B', np.repeat((np.clip(1 - y / 13, 0, 1) ** .8 * .85)[:, None], W, 1))          # 上一层压下来的影
    a = mix(a, '#B9E6D5', np.repeat(np.clip((y - (rh - 7)) / 2, 0, 1)[:, None], W, 1))              # 下沿亮边
    for i in range(rows):
        for j in range(cols):
            x = (j * cw + (i % 2) * cw // 2) % W
            a[i * rh + 5:(i + 1) * rh - 5, [x, (x + 1) % W]] = arr('#669F90')
            a[i * rh + 5:(i + 1) * rh - 7, [(x + 2) % W]] = arr('#A5DAC7')
    return a


def t_water(W=512):
    n1, n2 = fbm(W, W, 3, 3, 51), fbm(W, W, 5, 6, 52)
    a = flat(W, W, '#6FBFD0')
    a = mix(a, '#83CDDA', cov(n1, .45, .08))
    a = mix(a, '#5CAFC6', cov(n2, .22, .06))
    q, i, c, d1, d2, m = _cells(W, 6, 53, .9)
    e = d2 - d1
    a = mix(a, '#B9ECEF', np.clip((3.4 - e) / 1.6, 0, 1) * cov(n1, .5, .2) * .85)
    T, r = Tile(a), np.random.default_rng(54)
    for i in range(26):
        x, y = r.random(2) * W
        T.poly(leafpts(x, y, r.uniform(16, 42), r.uniform(1.2, 2.4), r.normal() * .15, 7), rgb('#E9FBFA'))
    return T.out()


# ---------- trim 条带 ----------
TRIMS = [('red', 160), ('wood', 224), ('plank', 256), ('dark', 160), ('pale', 128), ('white', 160), ('conc', 256), ('rope', 96),
         ('bark', 256), ('iron', 40), ('gold', 40), ('cloth', 40), ('bamboo', 64), ('navy', 96), ('verd', 40), ('rust', 32)]


def grain(w, h, seed, base, lo, hi, line, k=1.):
    a = flat(w, h, base)
    n1, n2 = fbm(w, h, 5, max(2, h // 40), seed), fbm(w, h, 9, max(3, h // 14), seed + 1)
    a = mix(a, hi, cov(n1, .38, .06) * .8 * k)
    a = mix(a, lo, cov(n2, .22, .05) * .75 * k)
    wob = noise(w, h, 7, 2, seed + 2) * 26 + noise(w, h, 3, 1, seed + 3) * 18
    y = np.arange(h)[:, None] + wob
    f = (y / 11.) % 1
    a = mix(a, line, np.clip((.13 - f) / .05, 0, 1) * cov(fbm(w, h, 12, 5, seed + 4), .55, .1) * .75 * k)
    return a


def strip(name, h, W=2048):
    if name == 'red':
        a = grain(W, h, 60, '#DD4F36', '#CB4230', '#E8644A', '#C23C2C', .8)
    elif name == 'wood':
        a = grain(W, h, 64, '#B98B60', '#A67850', '#C99D70', '#8F6545')
    elif name == 'dark':
        a = grain(W, h, 68, '#7A5644', '#6A4839', '#896350', '#57392F')
    elif name == 'pale':
        a = grain(W, h, 72, '#E3C79C', '#D5B588', '#EDD6B0', '#C6A274')
    elif name == 'plank':
        a = np.zeros((h, W, 3))
        for i in range(4):
            c = ['#B98B60', '#B08259', '#C0946A', '#B3865E'][i]
            s = grain(W, h // 4, 76 + i * 7, c, '#A2764F', '#CBA075', '#8F6545')
            s[:3] = arr('#D3AB80')
            s[-4:] = arr('#75503A')
            a[i * h // 4:(i + 1) * h // 4] = s
    elif name == 'white':
        a = flat(W, h, '#F7F1E6')
        a = mix(a, '#FCF8F0', cov(fbm(W, h, 6, 2, 110), .4, .08))
        a = mix(a, '#EDE5D8', cov(fbm(W, h, 9, 2, 111), .18, .06))
    elif name == 'conc':
        a = flat(W, h, '#C9C9C2')
        a = mix(a, '#D3D3CC', cov(fbm(W, h, 6, 3, 112), .4, .07))
        a = mix(a, '#C0C1BB', cov(fbm(W, h, 10, 3, 113), .20, .06))
        a = mix(a, '#B6BDA8', cov(fbm(W, h, 12, 3, 114), .05, .04))
        for x in range(0, W, 512):
            a[:, x:x + 3] = arr('#A3A3A0')
    elif name == 'rope':
        y, x = np.mgrid[0:h, 0:W]
        f = (x / 64 + y / h * .9) % 1
        a = flat(W, h, '#DCC07C')
        a = mix(a, '#EBD59B', np.clip((.45 - np.abs(f - .42)) / .12, 0, 1))
        a = mix(a, '#B8965A', np.clip((.13 - np.minimum(f, 1 - f)) / .05, 0, 1))
        a = mix(a, '#C9AB69', np.clip(((x / 9. + y / h * 6) % 1 - .78) / .1, 0, 1) * .6)
    elif name == 'bark':
        a = flat(W, h, '#9A7B62')
        n = fbm(W, h, 10, 9, 120)
        a = mix(a, '#AE8F73', cov(n, .42, .05))
        a = mix(a, '#7F6250', cov(1 - n, .22, .04))
        n2 = fbm(W, h, 14, 16, 121, 2)
        a = mix(a, '#66493F', cov(n2, .10, .03))
        a = mix(a, '#8FA765', cov(fbm(W, h, 7, 4, 122), .10, .04) * .85)
    elif name == 'iron':
        a = grain(W, h, 130, '#4A4B5C', '#414253', '#575869', '#3A3B4A', .5)
    elif name == 'gold':
        a = grain(W, h, 133, '#E9BE55', '#D9A941', '#F6D77F', '#C8963A', .6)
    elif name == 'cloth':
        a = grain(W, h, 136, '#CF3E46', '#BE343E', '#DD545A', '#B02E39', .5)
    elif name == 'bamboo':
        a = grain(W, h, 139, '#A3BE63', '#8FAB53', '#BBD27E', '#86A04D', .7)
        for x in range(100, W, 205):
            a[:, x:x + 5] = arr('#6E8743')
            a[:, x + 5:x + 9] = arr('#E3EDBE')
    elif name == 'navy':
        a = flat(W, h, '#5D6E93')
        a = mix(a, '#6B7DA3', cov(fbm(W, h, 12, 2, 142), .4, .08))
        a = mix(a, '#50608466'[:7], cov(fbm(W, h, 16, 3, 143), .2, .05))
        for x in range(0, W, 128):
            a[:, x:x + 7] = arr('#45537A')
            a[:, x + 7:x + 11] = arr('#8393B7')
    elif name == 'verd':
        a = grain(W, h, 146, '#83BFAB', '#76B09D', '#97CFBC', '#6AA391', .5)
    else:
        a = grain(W, h, 149, '#C9735A', '#B4604B', '#D98B70', '#9C5140', .8)
        n = fbm(W, h, 16, 1, 150)
        a = mix(a, '#E9DFD6', cov(n, .4, .03))
    return a


def t_trim():
    H = sum(h for _, h in TRIMS)
    assert H == 2048, H
    return np.concatenate([strip(n, h) for n, h in TRIMS])


# ---------- 图集画布 ----------
class Pic:
    """2 倍超采样的小画布，坐标用成品像素。"""

    def __init__(s, w, h, bg='#FFFFFF', k=2, mode='RGB'):
        s.w, s.h, s.k = w, h, k
        s.im = Image.new(mode, (round(w * k), round(h * k)), rgb(bg) if mode == 'RGB' else (0, 0, 0, 0))
        s.d = ImageDraw.Draw(s.im)

    def P(s, p):
        return [(x * s.k, y * s.k) for x, y in p]

    def c(s, c):
        return rgb(c) if isinstance(c, str) else c

    def rect(s, x0, y0, x1, y1, c, r=0, o=None, w=2):
        s.d.rounded_rectangle([x0 * s.k, y0 * s.k, x1 * s.k - 1, y1 * s.k - 1], r * s.k, fill=None if c is None else s.c(c), outline=s.c(o) if o else None, width=int(w * s.k) if o else 1)

    def poly(s, p, c):
        s.d.polygon(s.P(p), fill=s.c(c))

    def line(s, p, c, w=1.5):
        s.d.line(s.P(p), fill=s.c(c), width=max(1, round(w * s.k)), joint='curve')

    def ell(s, x, y, rx, ry, c, o=None, w=2):
        s.d.ellipse([(x - rx) * s.k, (y - ry) * s.k, (x + rx) * s.k, (y + ry) * s.k], fill=s.c(c) if c else None, outline=s.c(o) if o else None, width=int(w * s.k) if o else 1)

    def text(s, x, y, t, size, c='#3A2C28', face='Serif', w='Bold', a='mm', sp=0):
        f = font(size * s.k, face, w)
        if sp:
            W = sum(f.getlength(ch) + sp * s.k for ch in t) - sp * s.k
            x0 = x * s.k - (W / 2 if a[0] == 'm' else 0)
            for ch in t:
                s.d.text((x0, y * s.k), ch, s.c(c), f, anchor='l' + a[1])
                x0 += f.getlength(ch) + sp * s.k
        else:
            s.d.text((x * s.k, y * s.k), t, s.c(c), f, anchor=a)

    def vtext(s, x, y0, y1, t, size, c='#3A2C28', face='Serif', w='Bold'):
        """竖排，在 y0–y1 之间均匀铺开。"""
        f = font(size * s.k, face, w)
        n = len(t)
        for i, ch in enumerate(t):
            y = (y0 + (y1 - y0) * (i + .5) / n) * s.k
            if ch in '（）()—…·':
                g = Image.new('L', (round(size * 1.4 * s.k),) * 2)
                ImageDraw.Draw(g).text((g.width / 2, g.height / 2), ch, 255, f, anchor='mm')
                g = g.rotate(-90)
                s.im.paste(Image.new('RGB', g.size, s.c(c)), (round(x * s.k - g.width / 2), round(y - g.height / 2)), g)
            else:
                s.d.text((x * s.k, y), ch, s.c(c), f, anchor='mm')

    def hand(s, x, y, t, size, c='#3B3034', seed=0, face='Sans', w='Regular', wrap=None, lh=1.28):
        """手写感：每个字略微歪、略微高低。返回末行 y。"""
        r = np.random.default_rng(seed)
        lines = t.split('\n')
        for ln in lines:
            cx = x
            for ch in ln:
                sz = size * r.uniform(.93, 1.07)
                f = font(sz * s.k, face, w)
                adv = f.getlength(ch) / s.k
                g = Image.new('L', (round(sz * 1.8 * s.k),) * 2)
                ImageDraw.Draw(g).text((g.width / 2, g.height / 2), ch, 255, f, anchor='mm')
                g = g.rotate(r.normal() * 4.5, Image.BICUBIC)
                s.im.paste(Image.new('RGB', g.size, s.c(c)), (round((cx + adv / 2) * s.k - g.width / 2), round((y + r.normal() * size * .035) * s.k - g.height / 2)), g)
                cx += adv
            y += size * lh
        return y

    def wood(s, base='#D9B98C', lo='#CBA877', hi='#E6CBA2', line='#B8925F', seed=1, box=None):
        x0, y0, x1, y1 = box or (0, 0, s.w, s.h)
        W, H = round((x1 - x0) * s.k), round((y1 - y0) * s.k)
        a = grain(W, H, seed, base, lo, hi, line, .8)
        s.im.paste(Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)), (round(x0 * s.k), round(y0 * s.k)))

    def rough(s, amp=1.2, f=26, seed=3):
        """轻微错动边缘，像刻字和毛笔。"""
        a = np.asarray(s.im)
        H, W = a.shape[:2]
        n = max(3, W // f), max(3, H // f)
        dx = (noise(W, H, *n, seed) - .5) * 2 * amp * s.k
        dy = (noise(W, H, *n, seed + 1) - .5) * 2 * amp * s.k
        y, x = np.mgrid[0:H, 0:W]
        s.im = Image.fromarray(a[np.clip(y + dy, 0, H - 1).astype(int), np.clip(x + dx, 0, W - 1).astype(int)])
        s.d = ImageDraw.Draw(s.im)

    def overlay(s, fn):
        a = np.asarray(s.im, float)
        s.im = Image.fromarray(np.clip(fn(a), 0, 255).astype(np.uint8))
        s.d = ImageDraw.Draw(s.im)


WHALE = np.array([(-1.0, .06), (-.99, -.16), (-.86, -.36), (-.55, -.47), (-.15, -.44), (.25, -.29), (.58, -.2), (.72, -.24), (.80, -.42), (.92, -.6), (1.02, -.62), (.99, -.42),
                  (.92, -.26), (1.06, -.2), (1.2, -.05), (1.18, .05), (1.0, .02), (.82, -.05), (.62, -.02), (.32, .13), (-.05, .3), (-.45, .37), (-.78, .3), (-.95, .18)])
FLUKE_H = np.array([(.09, 1.0), (.10, .62), (.16, .34), (.34, .12), (.66, -.08), (.96, -.36), (1.0, -.52), (.72, -.46), (.42, -.34), (.18, -.2), (.0, -.02)])


def whale(d, cx, cy, s, body='#33508F', belly='#F3F1EA', line='#24386B', flip=False, spout=True, eye=True):
    q = kit.catmull(WHALE, 5, True)
    f = -1 if flip else 1
    d.poly([(cx + f * x * s, cy + y * s) for x, y in q], body)
    b = kit.catmull(np.array([(-.99, .05), (-.7, .1), (-.3, .13), (.1, .1), (.32, .13), (-.05, .3), (-.45, .37), (-.78, .3), (-.95, .18)]), 5, True)
    d.poly([(cx + f * x * s, cy + y * s) for x, y in b], belly)
    for k in range(3):
        y = .17 + k * .055
        d.line([(cx + f * x * s, cy + (y + .02 * math.sin(x * 4)) * s) for x in np.linspace(-.86 + k * .06, -.08 - k * .12, 9)], line, max(.6, s * .012))
    fin = kit.catmull(np.array([(-.42, .1), (-.2, .16), (-.12, .42), (-.2, .6), (-.36, .42)]), 5, True)
    d.poly([(cx + f * x * s, cy + y * s) for x, y in fin], line)
    if eye:
        d.ell(cx - f * .72 * s, cy + .0 * s, s * .035, s * .042, '#1B2546')
    if spout:
        for a in (-.5, 0, .5):
            d.line([(cx + f * (-.62 + a * .34 * t ** 1.4) * s, cy + (-.5 - .36 * t + (.14 * t * t if a else 0)) * s) for t in np.linspace(0, 1, 7)], '#7CC7E8', s * .04)


def fluke(d, cx, cy, s, c):
    h = kit.catmull(FLUKE_H, 5)
    p = np.concatenate([h, (h * (-1, 1))[::-1]])
    d.poly([(cx + x * s, cy + y * s) for x, y in p], c)


def waves(d, y, c, a=5, L=34, w=2, x0=0, x1=None):
    x1 = x1 or d.w
    d.line([(x, y + a * math.sin(x / L * 6.283)) for x in np.arange(x0, x1 + 1, 2)], c, w)


ITEMS = []


def item(name, w, h):
    def deco(fn):
        ITEMS.append((name, w, h, fn))
        return fn
    return deco


INK = '#33292B'
KOI = [('#FBF6EE', ['#E8562F']), ('#FBF3E6', ['#E8562F', '#33303C']), ('#F2A93B', ['#F7C76B'])]
DONORS = ['站前商店街振兴会', '潜川学园二年C班', '匿名用户', '深夜加班互助会', '老街夜市摊主一同', '食堂打饭阿姨', '电脑部全体部员', '某不愿透露姓名的猫', '拉面店 加面不加价', '海湾气象观测站', '轻音部 跑调组', '镜原钓友会']
EMA = [('希望后排那位同学\n五月六日一切顺利', '窗边左侧', 'heart'),
       ('想吃一辈子白米饭。\n完毕。', '不接受反驳', 'whale'),
       ('愿全校作业按时交，\n也愿自己早点睡', '会长', 'moon'),
       ('凌晨三点的那个声音，\n请再唱一次给我听', '醒着的人', 'wave'),
       ('保佑代码一次编译通过\n（改了一行，请再保佑一次）', '电脑部', 'code'),
       ('愿奶奶的腰快点好', '小满 七岁', 'flower'),
       ('愿世界和平，\n以及我家 Wi-Fi 满格', '三丁目', 'wifi'),
       ('希望猫承认\n我是它的主人', '无名铲屎官', 'cat'),
       ('数学 60 分就好，\n59.5 也请四舍五入', '二年A班', 'star'),
       ('想和隔壁班的他说话。\n草稿已经写了三百字', '……', 'heart'),
       ('求求了，\n让我抽到限定款', '第 89 抽', 'star'),
       ('祝大家都做个好梦，\n包括 AI', '夜班护士', 'moon'),
       ('愿爸的鱼竿别再断了\n（这是第七根）', '钓友会之子', 'fish'),
       ('请让我瘦五公斤，\n鲸鱼烧不算', '茶屋常客', 'whale'),
       ('希望下次更新\n别把我的草稿弄丢', '在写了在写了', 'code'),
       ('已实现，特来还愿：\n她叫了我的名字', '去年的我', 'flower')]


def ema_pic(i):
    def fn(d):
        t, who, icon = EMA[i]
        d.wood(['#E8CFA2', '#E3C796', '#EDD6AE', '#DFC293'][i % 4], '#D7B883', '#F3E2C0', '#C9A56E', 200 + i)
        cx, W, H = d.w / 2, d.w, d.h
        d.line([(3, H * .3), (cx, 4), (W - 3, H * .3), (W - 3, H - 3), (3, H - 3), (3, H * .3)], '#B98D58', 3)
        x, y = W - 34, H - 30
        if icon == 'whale':
            whale(d, x - 8, y - 6, 24)
        elif icon == 'heart':
            q = [(x + 13 * math.sin(a) ** 3, y - 8 - (10 * math.cos(a) - 4 * math.cos(2 * a) - 1.6 * math.cos(3 * a))) for a in np.linspace(0, 6.28, 28)]
            d.poly(q, '#E77A93')
        elif icon == 'moon':
            d.ell(x, y - 6, 13, 13, '#F0BE4C')
            d.ell(x + 6, y - 10, 11, 11, '#E8CFA2')
        elif icon == 'star':
            d.poly([(x + (14 if k % 2 == 0 else 6) * math.sin(k * .628), y - 6 - (14 if k % 2 == 0 else 6) * math.cos(k * .628)) for k in range(10)], '#F0B53C')
        elif icon == 'wave':
            for k in range(3):
                waves(d, y - 14 + k * 8, '#3C7FB8', 3, 18, 2.2, x - 24, x + 18)
        elif icon == 'code':
            d.text(x - 6, y - 6, '>_', 22, '#2F9A68', 'Sans')
        elif icon == 'flower':
            for k in range(5):
                d.ell(x + 8 * math.sin(k * 1.257), y - 6 - 8 * math.cos(k * 1.257), 5.5, 5.5, '#EFA3BC')
            d.ell(x, y - 6, 4, 4, '#F2C94E')
        elif icon == 'wifi':
            for k in (6, 12, 18):
                d.d.arc([(x - k) * d.k, (y - k) * d.k, (x + k) * d.k, (y + k) * d.k], 220, 320, fill=rgb('#3C7FB8'), width=int(3 * d.k))
            d.ell(x, y - 1, 2.6, 2.6, '#3C7FB8')
        elif icon == 'cat':
            d.ell(x, y - 6, 13, 11, '#4A4450')
            d.poly([(x - 12, y - 10), (x - 10, y - 24), (x - 2, y - 15)], '#4A4450')
            d.poly([(x + 12, y - 10), (x + 10, y - 24), (x + 2, y - 15)], '#4A4450')
            d.ell(x - 5, y - 7, 2, 2.6, '#F2D45C')
            d.ell(x + 5, y - 7, 2, 2.6, '#F2D45C')
        elif icon == 'fish':
            d.poly(leafpts(x - 18, y - 5, 28, 8, 0, 9), '#5E94C4')
            d.poly([(x + 8, y - 5), (x + 19, y - 13), (x + 19, y + 3)], '#5E94C4')
        ls = t.split('\n')
        size = min(21, (W - 26) / max(sum(1 if ord(c) > 255 else .56 for c in l) for l in ls))
        yy = H * .42 if len(ls) > 1 else H * .5
        e = d.hand(13, yy, t, size, ['#33292B', '#2E3E66', '#4A2F33'][i % 3], i + 5, 'Sans', 'Bold' if i % 2 else 'Regular')
        d.text(14, H - 22, '—— ' + who, 13, '#6B4A3A', 'Sans', 'Regular', 'lm')
        d.ell(cx, 17, 4, 4, '#7A5644')
    return fn


for _i in range(16):
    ITEMS.append(('ema%d' % _i, 216, 160, ema_pic(_i)))


@item('gaku', 160, 304)
def _(d):
    d.rect(0, 0, 160, 304, '#24386B')
    d.vtext(80, 26, 280, '镜原神社', 62, '#F4D37C')
    d.rough(.8)
    d.rect(0, 0, 160, 304, None, 0, '#C9973E', 8)
    d.rect(7, 7, 153, 297, None, 0, '#F0CB6C', 7)
    d.rect(18, 18, 142, 286, None, 0, '#4A63A3', 1.5)


@item('gakuh', 352, 136)
def _(d):
    d.rect(0, 0, 352, 136, '#1F5A56')
    d.text(176, 66, '听 潮', 82, '#F6DC8E')
    d.rough(.8)
    d.rect(0, 0, 352, 136, None, 0, '#8C3027', 8)
    d.rect(7, 7, 345, 129, None, 0, '#E9BE55', 6)
    d.rect(17, 17, 335, 119, None, 0, '#3C837C', 1.5)


@item('pname', 112, 560)
def _(d):
    a = t_stone(1024)[:1120, :224]
    d.im.paste(Image.fromarray(np.clip(np.concatenate([a, a])[:1120], 0, 255).astype(np.uint8)), (0, 0))
    d.vtext(57, 22, 540, '镜原神社', 92, '#F3F0EA')
    d.vtext(55, 20, 538, '镜原神社', 92, '#5B5560')
    d.rough(.9)


def shime(t):
    def fn(d):
        a = t_stone(1024)[:960, 300:484]
        d.im.paste(Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)), (0, 0))
        d.vtext(47, 16, 468, t, 68, '#F3F0EA')
        d.vtext(46, 14, 466, t, 68, '#5B5560')
        d.rough(.8)
    return fn


ITEMS.append(('shimeL', 92, 480, shime('静听潮音')))
ITEMS.append(('shimeR', 92, 480, shime('深念不息')))


def donor(i):
    def fn(d):
        d.im.paste(Image.fromarray(np.clip(np.rot90(grain(900, 84, 60 + i, '#DD4F36', '#CB4230', '#E8644A', '#C23C2C', .6)), 0, 255).astype(np.uint8)), (0, 0))
        t = DONORS[i]
        d.vtext(21, 8, 84, '奉纳', 33, '#2C2226')
        n = len(t.replace(' ', ''))
        d.vtext(21, 104, 104 + min(312, n * 34), t.replace(' ', ''), min(30, 312 / n * .92), '#2C2226')
        d.rough(.6, 20, i)
    return fn


for _i in range(12):
    ITEMS.append(('donor%d' % _i, 42, 432, donor(_i)))


@item('map', 448, 336)
def _(d):
    """境内图：平台、山路、池塘直接取自 ground.py，和实地对得上。"""
    import ground as G
    d.wood('#D2AE7E', '#C29C6B', '#E0C195', '#A87F52', 301)
    d.rect(9, 9, 439, 327, '#F8F1DF', 5)
    X0, Y0, S = 16, 16, 304 / 146
    P = lambda p: [(X0 + (x + 73) * S, Y0 + (73 - y) * S) for x, y in np.clip(np.asarray(p, float), -73, 73)]
    n = 152
    a = np.linspace(-72.9, 72.9, n)
    gx, gy = np.meshgrid(a, a[::-1])
    H = G.height(gx, gy, False)
    lv = np.clip((H / 4).astype(int), 0, 5)
    pal = np.array([rgb(c) for c in ('#DDEBC4', '#CFE3B2', '#C0DAA1', '#B1D092', '#A2C685', '#94BB7A')], np.uint8)
    im = Image.fromarray(pal[lv]).resize((304 * d.k, 304 * d.k), Image.BICUBIC)
    d.im.paste(im, (X0 * d.k, Y0 * d.k))
    pt = P([(a[k], 0) for k in range(n)])
    r = np.random.default_rng(6)                                   # 竹林、樱、松的小树点
    for x, y in r.uniform(-70, 70, (420, 2)):
        q = np.array([[x, y]])
        if any(G.dist_poly(pl, q)[0] < 3 or G.inside(pl, q)[0] for _, pl, _ in G.FEAT) or G.inside(G.POND, q)[0]:
            continue
        (cx, cy), = P([(x, y)])
        bam = np.hypot(x + 36, y + 14) < 24
        c = '#6FAF5C' if bam else '#F3B9CC' if y < -56 or r.random() < .1 else '#7FB070'
        d.ell(cx, cy, 3.6, 3.6, c)
        d.ell(cx - .8, cy - .9, 1.7, 1.7, tuple(min(255, v + 26) for v in rgb(c)))
    for k, p in G.PATH.items():
        d.line(P(p.c), '#B79F78', 8 if p.half > 2.6 else 5.4)
    for k, p in G.PATH.items():
        d.line(P(p.c), '#F4E6C6', 6 if p.half > 2.6 else 3.6)
    for k in ('sando', 'A', 'B', 'C', 'L', 'J', 'P', 'E'):
        q = P(G.PLAT[k][0])
        d.poly(q, '#F7EBD0')
        d.line(q + q[:1], '#B79F78', 1.2)
    d.poly(P(G.POND), '#86CBE2')
    d.poly(P(G.ISLE), '#A9CE8C')
    d.line(P([(49.6, 15.2), (52.5, 8.6)]), '#D9472F', 3.4)
    for u in np.linspace(.6, G.PATH['F2'].L - .6, 7):              # 鸟居隧道：逐座画
        a0, b0 = P([G.PATH['F2'].at(u, 2.4), G.PATH['F2'].at(u, -2.4)])
        d.line([a0, b0], '#D9472F', 2.2)
    def roof(x, y, w, h, c, hi):
        (cx, cy), = P([(x, y)])
        w, h = w * S / 2, h * S / 2
        d.rect(cx - w, cy - h, cx + w, cy + h, c, 1)
        d.line([(cx - w * .8, cy), (cx + w * .8, cy)] if w > h else [(cx, cy - h * .8), (cx, cy + h * .8)], hi, 1.6)
    roof(0, 18, 12.6, 10, '#5FA490', '#B9E6D5')
    roof(0, 30, 7, 7, '#5FA490', '#B9E6D5')
    roof(18.8, 15.2, 5, 9, '#5FA490', '#B9E6D5')
    roof(15.6, -42.4, 5, 8, '#4F6596', '#A9BCE6')
    roof(-8.2, -36.5, 3.6, 3.2, '#5FA490', '#B9E6D5')
    (cx, cy), = P([(-14.5, 10.5)])
    d.ell(cx, cy, 11, 11, '#4F9052')
    d.ell(cx - 2, cy - 2.5, 7, 7, '#79B060')
    (cx, cy), = P([(0, -69.3)])
    d.line([(cx - 11, cy - 5), (cx + 11, cy - 5)], '#8C8790', 3)
    d.line([(cx - 7, cy - 5), (cx - 7, cy + 5)], '#8C8790', 2.4)
    d.line([(cx + 7, cy - 5), (cx + 7, cy + 5)], '#8C8790', 2.4)
    x0, y0, x1, y1 = X0 + 128, Y0 + 14, X0 + 188, Y0 + 32           # 后山：被涂掉了
    d.rect(x0 - 6, y0 - 6, x1 + 6, y1 + 12, '#94BB7A', 6)
    d.text((x0 + x1) / 2, (y0 + y1) / 2 + 2, '（此处无图）', 10.5, '#5E7F52', 'Sans', 'Regular')
    N = [('拜殿 · 本殿', 0, 24.5), ('御神木', -14.5, 10.5), ('社务所 授与所', 18.8, 15.2), ('绘马架 神签', 13, -.6), ('瞭望台', -56, 8), ('竹林小径', -37, -16), ('千本鸟居', 4, -23.8),
         ('手水舍', -8.2, -36.5), ('鲸见茶屋', 15.6, -42.4), ('鲸池', 47, 2)]
    d.text(379, 32, '镜原神社', 24, '#6B2F28')
    d.text(379, 56, '境 内 图', 17, '#6B2F28')
    d.line([(330, 70), (430, 70)], '#C9A777', 1.4)
    for i, (t, x, y) in enumerate(N):
        (cx, cy), = P([(x, y)])
        yy = 87 + i * 19.6
        for px, py in ((cx, cy), (337, yy)):
            d.ell(px, py, 7.4, 7.4, '#24386B', '#FFFFFF', 1)
            d.text(px, py - .4, str(i + 1), 10.5 if i < 9 else 9.5, '#FFFFFF', 'Sans')
        d.text(350, yy, t, 13, '#3A2C28', 'Sans', 'Bold', 'lm')
    d.poly([(352, 284), (344, 304), (352, 299), (360, 304)], '#6B2F28')
    d.text(352, 313, '北', 11, '#6B2F28', 'Sans')
    d.text(372, 298, '你在这里', 12.5, '#D9472F', 'Sans', 'Bold', 'lm')
    d.ell(430, 298, 3.6, 3.6, '#D9472F')
    (cx, cy), = P([(-5, -66)])
    d.ell(cx, cy, 4, 4, '#D9472F', '#FFFFFF', 1)


@item('temizu', 384, 200)
def _(d):
    d.wood('#D9B98C', '#CBA877', '#E6CBA2', '#B8925F', 302)
    d.text(192, 26, '净 手 步 骤', 24, '#3A2C28')
    for i, (a, b) in enumerate((('壹', '右手持勺\n洗左手'), ('贰', '换左手\n洗右手'), ('叁', '左手接水\n漱口'), ('肆', '立起木勺\n冲洗勺柄'))):
        x = 14 + i * 91
        d.rect(x, 48, x + 84, 188, '#F7EEDB', 5)
        d.ell(x + 42, 72, 16, 16, '#3C7FB8')
        d.text(x + 42, 71, a, 19, '#FFFFFF')
        for k, l in enumerate(b.split('\n')):
            d.text(x + 42, 106 + k * 22, l, 16, '#3A2C28', 'Sans')
        waves(d, 160, '#7CC7E8', 3, 21, 2.4, x + 10, x + 74)
        waves(d, 170, '#A9DCEF', 3, 21, 2.4, x + 10, x + 74)


@item('treeb', 240, 168)
def _(d):
    d.wood(seed=303)
    d.text(120, 32, '御神木', 32)
    d.text(120, 66, '楠 · 树龄约八百年', 17, '#3A2C28', 'Sans')
    d.line([(24, 84), (216, 84)], '#8F6545', 1.5)
    d.text(120, 104, '请先把手机静音，', 16, '#4A3A36', 'Sans', 'Regular')
    d.text(120, 126, '再慢慢和它说话。', 16, '#4A3A36', 'Sans', 'Regular')
    d.text(120, 150, '它回得很慢，但每句都记得', 13, '#7A5644', 'Sans', 'Regular')


@item('legend', 400, 288)
def _(d):
    a = t_stone(1024)[200:776, 100:900]
    d.im.paste(Image.fromarray(np.clip(a * .97, 0, 255).astype(np.uint8)), (0, 0))
    c = '#554F5C'
    d.text(200, 32, '镜原鲸神 由来', 27, c)
    d.line([(40, 54), (360, 54)], c, 1.6)
    for i, l in enumerate(('很久以前，一头鲸在海湾里唱了一整夜。', '第二天清早，失踪的渔船全都回来了。', '人们在山上为它立了神社，', '把它的歌声刻进石头，一刻就是三百年。', '后来海变安静了。有人说它走了，', '也有人说它还在很深很深的地方唱着，', '只是换了一个，我们听不见的频率。')):
        d.text(38, 80 + i * 27, l, 17, c, 'Serif', 'Bold', 'lm')
    d.text(362, 270, '五十二', 13, c, 'Serif', 'Bold', 'rm')


@item('pano', 816, 160)
def _(d):
    d.rect(0, 0, 816, 160, '#F3EADB')
    d.rect(5, 5, 811, 155, '#BFE0F4', 3)
    d.poly([(6, 92)] + [(x, 78 - 12 * math.sin(x / 47) - 6 * math.sin(x / 19)) for x in range(6, 300, 8)] + [(300, 92)], '#A8C9B4')
    d.rect(420, 74, 811, 92, '#7CBBD9')
    for k in range(6):
        waves(d, 78 + k * 2.4, '#CDEBF5', .8, 40, 1, 430 + k * 21, 500 + k * 40)
    d.poly([(6, 154), (6, 100)] + [(x, 98 + 3 * math.sin(x / 60)) for x in range(6, 812, 20)] + [(811, 154)], '#CFE2B4')
    r = np.random.default_rng(9)
    for i in range(96):
        x, w, h = 10 + i * 8.3, r.uniform(7, 14), r.uniform(8, 26)
        d.rect(x, 104 - h + r.uniform(0, 14), min(810, x + w), 118, ['#FBF6EC', '#E7DCCB', '#D6DEE8', '#F2D9C9'][i % 4])
    d.rect(96, 66, 126, 112, '#EDE5D6')
    d.poly([(92, 68), (111, 48), (130, 68)], '#4F6596')
    d.line([(520, 122), (811, 112)], '#8D93A6', 3)
    d.poly([(330 + 9 * i + 5 * math.sin(i), 116 - 7 * math.sin(i * 1.3)) for i in range(14)] + [(452, 126), (330, 126)], '#F6C6D6')
    for x, t in ((111, '潜川学园'), (232, '河堤公园'), (390, '樱花道'), (520, '站前商店街'), (640, '镜原站'), (752, '老街夜市')):
        d.line([(x, 118), (x, 134)], '#6B4A3A', 1.4)
        d.text(x, 143, t, 15, '#4A3A36', 'Sans')
    d.text(604, 62, '海 湾', 17, '#2F6E94')
    d.text(30, 24, '镜原市全景', 21, '#33508F', 'Serif', 'Bold', 'lm')
    d.text(786, 24, '晴天能看见鲸（大概）', 13, '#4A6D8C', 'Sans', 'Regular', 'rm')


@item('menu', 240, 304)
def _(d):
    d.wood('#7A5644', '#6A4839', '#896350', '#57392F', 304)
    d.text(120, 30, '今日茶单', 27, '#F6E3B8')
    for i, (a, b) in enumerate((('抹茶', '380'), ('鲸鱼烧（豆沙）', '220'), ('三色团子', '180'), ('海盐冰淇淋', '300'), ('樱饼', '200'), ('白米饭（大）', '100'))):
        y = 66 + i * 32
        d.text(18, y, a, 19, '#FFF6E2', 'Sans', 'Bold', 'lm')
        d.text(222, y, b, 19, '#F2C94E', 'Sans', 'Bold', 'rm')
        d.line([(18, y + 15), (222, y + 15)], '#96705A', 1)
    d.text(120, 272, '单位 token · 可续杯', 14, '#E6CBA2', 'Sans', 'Regular')
    whale(d, 206, 28, 17, '#8FB6DE', spout=False)


def noren(i):
    def fn(d):
        a = flat(320, 416, '#2F4A86')
        a = mix(a, '#38559A', cov(fbm(320, 416, 3, 4, 310 + i), .4, .08))
        d.im = Image.fromarray(a.astype(np.uint8)).resize((d.w * d.k, d.h * d.k))
        d.d = ImageDraw.Draw(d.im)
        if i == 0:
            d.text(80, 110, '茶', 96, '#FBF6EC')
        elif i == 1:
            fluke(d, 80, 92, 46, '#FBF6EC')
        else:
            d.text(80, 82, '鲸', 60, '#FBF6EC')
            d.text(80, 146, '见', 60, '#FBF6EC')
        for k in range(2):
            waves(d, 184 + k * 9, '#7CA6DC', 3, 40, 2.4)
    return fn


for _i in range(3):
    ITEMS.append(('noren%d' % _i, 160, 208, noren(_i)))


@item('stea', 448, 112)
def _(d):
    d.wood('#8A6048', '#7A5340', '#9A7056', '#664434', 305)
    d.rect(6, 6, 442, 106, None, 3, '#E9BE55', 3)
    whale(d, 62, 62, 38, '#8FB6DE', spout=True)
    d.text(262, 54, '鲸见茶屋', 62, '#FBEBC4', sp=8)


@item('soffice', 104, 304)
def _(d):
    d.wood('#E3C796', '#D7B883', '#F3E2C0', '#C9A56E', 306)
    d.vtext(52, 16, 288, '社务所', 72, INK)
    d.rough(.8)


@item('sjuyo', 288, 88)
def _(d):
    d.wood('#E3C796', '#D7B883', '#F3E2C0', '#C9A56E', 307)
    d.text(144, 42, '授与所', 58, INK, sp=14)
    d.rough(.8)


@item('charms', 448, 224)
def _(d):
    d.rect(0, 0, 448, 224, '#F7EFE0')
    cs = ['#E4574A', '#3F6FB5', '#F0B53C', '#3FA57A', '#C76FA6', '#5B4FA0', '#F28C5A', '#58B0C9']
    ns = ['平安', '学业', '防断网', '早睡', '良缘', '不掉线', '止头秃', '晴天']
    for j in range(2):
        d.rect(0, 100 + j * 112, 448, 112 + j * 112, '#C9A074')
        d.rect(0, 100 + j * 112, 448, 102 + j * 112, '#E8CFA2')
        for i in range(8):
            x, y, c = 10 + i * 55, 14 + j * 112, cs[(i + j * 3) % 8]
            d.line([(x + 21, y), (x + 13, y - 9), (x + 29, y - 9), (x + 21, y)], '#FBF6EC', 3)
            d.poly([(x + 6, y + 8), (x + 12, y), (x + 30, y), (x + 36, y + 8), (x + 38, y + 74), (x + 4, y + 74)], c)
            d.rect(x + 11, y + 16, x + 31, y + 68, '#FFF8E8', 2)
            t = ns[(i + j * 3) % 8]
            d.vtext(x + 21, y + 17, y + 67, t, 15 if len(t) > 2 else 18, '#4A2F33', 'Sans')
            d.line([(x + 8, y + 9), (x + 34, y + 9)], '#F6DC8E', 2)


@item('drawers', 384, 272)
def _(d):
    d.wood('#B98B60', '#A67850', '#C99D70', '#8F6545', 308)
    n = '一二三四五六七八九十'
    k = 0
    for j in range(4):
        for i in range(6):
            x, y = 8 + i * 62, 8 + j * 65
            d.rect(x, y, x + 57, y + 60, '#8F6545', 3)
            d.rect(x + 2, y + 2, x + 55, y + 56, ['#CFA57A', '#C99D70', '#D6AF85'][(i + j) % 3], 3)
            k += 1
            t = (n[k - 1] if k <= 10 else ('十' + n[k - 11] if k < 20 else '廿' + (n[k - 21] if k > 20 else '')))
            d.rect(x + 14, y + 8, x + 43, y + 30, '#FBF4E2', 2)
            d.text(x + 28.5, y + 18.5, t, 15, '#3A2C28')
            d.ell(x + 28.5, y + 43, 5, 5, '#E9BE55')


@item('somikuji', 208, 240)
def _(d):
    d.rect(0, 0, 208, 240, '#C8382E')
    d.rect(7, 7, 201, 233, '#FBF4E2', 4)
    d.text(104, 48, '神 签', 48, '#C8382E')
    d.text(104, 88, '一次 100 token', 18, INK, 'Sans')
    d.line([(26, 106), (182, 106)], '#E0B9A0', 2)
    for i, t in enumerate(('先摇签筒，再念愿望', '按签号开抽屉取签', '抽到凶，请重启后再试', '抽到 404，算大吉')):
        d.text(104, 126 + i * 24, t, 15.5, '#4A3A36', 'Sans', 'Regular')


for _i, _t in enumerate('壹贰叁'):
    def _fn(d, t=_t, i=_i):
        d.wood(seed=320 + i)
        d.text(52, 34, '摊位', 26, '#3A2C28')
        d.text(52, 88, t, 58, '#C8382E')
    ITEMS.append(('stall%d' % (_i + 1), 104, 132, _fn))


def nobori(c, t, sub):
    def fn(d):
        d.rect(0, 0, 120, 448, c)
        d.rect(0, 0, 120, 16, '#FBF6EC')
        fluke(d, 60, 52, 24, '#FBF6EC')
        d.vtext(60, 88, 352, t, 58, '#FFFFFF')
        d.vtext(60, 360, 440, sub, 17, '#FFF1D0', 'Sans')
    return fn


ITEMS.append(('nobori0', 120, 448, nobori('#D9472F', '奉纳鲸神', '镜原神社')))
ITEMS.append(('nobori1', 120, 448, nobori('#33508F', '春日大祭', '四月八日')))


@item('maku', 448, 112)
def _(d):
    a = flat(448, 112, '#F8F3EA')
    d.im = Image.fromarray(a.astype(np.uint8)).resize((d.w * d.k, d.h * d.k))
    d.d = ImageDraw.Draw(d.im)
    for i in range(5):
        x = i * 112
        if i:
            d.rect(x - 5, 0, x + 5, 112, '#5B4FA0')
    for i in range(4):
        d.ell(56 + i * 112, 54, 33, 33, '#5B4FA0')
        fluke(d, 56 + i * 112, 48, 25, '#F8F3EA')
        waves(d, 72, '#F8F3EA', 2, 15, 2, 56 + i * 112 - 22, 56 + i * 112 + 22)
    d.rect(0, 100, 448, 112, '#5B4FA0')


@item('crest', 168, 168)
def _(d):
    d.rect(0, 0, 168, 168, '#C9973E')
    d.ell(84, 84, 82, 82, '#F0CB6C')
    d.ell(84, 84, 70, 70, '#24386B')
    fluke(d, 84, 70, 52, '#F4D37C')
    waves(d, 118, '#F4D37C', 4, 34, 4, 34, 134)


@item('door', 224, 432)
def _(d):
    a = flat(448, 864, '#8FA79B')
    a = mix(a, '#9BB2A6', cov(fbm(448, 864, 3, 5, 330), .4, .06))
    a = mix(a, '#7E978C', cov(fbm(448, 864, 5, 9, 331), .2, .05))
    n = fbm(448, 864, 9, 14, 332)
    y = np.linspace(0, 1, 864)[:, None]
    a = mix(a, '#B0725A', cov(n * .6 + y * .4, .12, .03))
    d.im = Image.fromarray(a.astype(np.uint8))
    d.d = ImageDraw.Draw(d.im)
    d.rect(10, 10, 214, 422, None, 3, '#6E877C', 3)
    d.rect(26, 230, 198, 400, None, 3, '#6E877C', 3)
    for i in range(6):
        d.rect(44, 250 + i * 14, 180, 256 + i * 14, '#647D72', 2)
    d.rect(26, 60, 198, 176, '#F2EEE2', 3, '#3A3B4A', 3)
    d.text(112, 100, '第零基站', 42, '#2E2F3C', 'Sans')
    d.text(112, 134, 'BASE STATION 00', 15, '#2E2F3C', 'Sans')
    d.text(112, 156, '非维护人员请勿入内', 14, '#B5483A', 'Sans')
    d.rect(150, 184, 198, 222, '#F0C440', 2)
    d.poly([(174, 189), (155, 218), (193, 218)], '#2E2F3C')
    d.poly([(174, 195), (161, 215), (187, 215)], '#F0C440')
    d.text(174, 208, '!', 15, '#2E2F3C', 'Sans')
    d.rough(.5)


@item('warn', 208, 152)
def _(d):
    d.rect(0, 0, 208, 152, '#F0C440')
    for i in range(-2, 16):
        d.poly([(i * 26, 0), (i * 26 + 13, 0), (i * 26 + 1, 16), (i * 26 - 12, 16)], '#2E2F3C')
        d.poly([(i * 26, 136), (i * 26 + 13, 136), (i * 26 + 1, 152), (i * 26 - 12, 152)], '#2E2F3C')
    d.text(104, 44, '高频注意', 32, '#2E2F3C', 'Sans')
    d.text(104, 80, '52 Hz', 30, '#B5483A', 'Sans')
    d.text(104, 112, '例行维护 每日 03:00', 17, '#2E2F3C', 'Sans')


@item('mural', 448, 224)
def _(d):
    base = strip('conc', 256)[:224, 100:548]
    d.im = Image.fromarray(np.clip(base, 0, 255).astype(np.uint8)).resize((d.w * d.k, d.h * d.k))
    d.d = ImageDraw.Draw(d.im)
    whale(d, 214, 118, 170, '#7F9CC4', '#DCE2E2', '#66809F', spout=False)
    for k in range(4):
        d.line([(300 + 20 * k + 6 * math.sin(t), 30 + t * 9) for t in np.linspace(0, 5, 12)], '#9DB8CF', 2.4)
    r = np.random.default_rng(3)
    m = cov(fbm(d.w * d.k, d.h * d.k, 9, 5, 340), .24, .02)
    b2 = np.asarray(Image.fromarray(np.clip(base, 0, 255).astype(np.uint8)).resize((d.w * d.k, d.h * d.k)), float)
    d.overlay(lambda a: a * (1 - m[..., None]) + b2 * m[..., None])          # 掉漆
    d.text(400, 200, '听得见吗', 20, '#C0564A', 'Sans')


@item('rnote', 152, 200)
def _(d):
    d.rect(0, 0, 152, 200, '#F8F4E8')
    d.rect(0, 0, 152, 6, '#E4DCC8')
    d.hand(12, 32, '此处信号异常。\n如果你听见歌声，\n不用害怕。\n说明它也\n听见了你。', 17, '#33425F', 4)
    d.text(140, 180, '守山人 留', 13, '#8A6B5A', 'Sans', 'Regular', 'rm')


@item('reader', 88, 124)
def _(d):
    d.rect(0, 0, 88, 124, '#3A3C50')
    d.rect(4, 4, 84, 120, '#4B5068', 6, '#2C2D3E', 2)
    d.rect(14, 12, 74, 19, '#6DF2AE', 3)                                     # 状态灯
    d.rect(12, 27, 76, 82, '#2B3044', 4)
    d.rect(19, 45, 47, 65, '#E9E6DA', 3)                                     # 卡片和感应波纹
    d.rect(19, 50, 47, 54, '#7F9CC4')
    d.rect(23, 58, 34, 61, '#B9BECF')
    for r in (9, 16, 23):
        d.line([(46 + r * math.cos(t), 55 + r * math.sin(t)) for t in np.linspace(-.85, .85, 9)], '#6DF2AE', 2.6)
    d.text(44, 94, '请刷卡', 17, '#F2EEE2', 'Sans')
    d.text(44, 110, 'BASE STATION 00', 7, '#A9B4C4', 'Sans')


@item('noentry', 240, 168)
def _(d):
    d.wood('#A8886A', '#98785C', '#B8987A', '#7F624A', 341)
    d.rect(12, 12, 228, 156, '#F4EDDC', 4, '#B5483A', 4)
    d.text(120, 54, '前方无信号区', 29, '#B5483A', 'Sans')
    d.text(120, 92, '请勿深入', 25, INK, 'Sans')
    d.text(120, 130, '入夜后尤其 —— 社务所', 15, '#6B4A3A', 'Sans', 'Regular')


@item('eastg', 256, 112)
def _(d):
    d.wood('#8A6048', '#7A5340', '#9A7056', '#664434', 342)
    d.text(128, 38, '东参道', 38, '#FBEBC4', sp=8)
    d.text(128, 82, '往 潜川学园 · 鲸池', 20, '#F6E3B8', 'Sans')


@item('names', 640, 160)
def _(d):
    a = t_stone(1024)[:320, :]
    a = np.concatenate([a, a[:, :256]], 1)
    d.im.paste(Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)), (0, 0))
    ns = ['山田酒铺', '林小满', '陈记面馆', '佐藤一家', '白石书店', '港口渔会', '周末', '无名氏', '电玩之星', '阿澄', '杂货铺猫', '三丁目', '李船长', '听海的人', '便利店夜班', '鱼片']
    for i, t in enumerate(ns):
        d.vtext(20.5 + i * 40, 12, 148, t, 26 if len(t) < 5 else 22, '#F4F1EB')
        d.vtext(19.5 + i * 40, 11, 147, t, 26 if len(t) < 5 else 22, '#6A6470')


@item('houken', 48, 144)
def _(d):
    a = t_stone(1024)[:288, 40:136]
    d.im.paste(Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)), (0, 0))
    d.vtext(24, 8, 136, '奉献', 38, '#6A6470')
    d.rough(.6)


for _i in range(3):
    def _fn(d, i=_i):
        base, sp = KOI[i]
        d.rect(0, 0, 128, 64, base)
        r = np.random.default_rng(350 + i)
        for k in range(7 if i < 2 else 12):
            x, y = 8 + k * (112 / (7 if i < 2 else 12)), r.uniform(10, 54)
            q = kit.catmull([(x + r.uniform(7, 15) * math.cos(a), y + r.uniform(8, 17) * math.sin(a)) for a in np.linspace(0, 5.4, 7)], 4, True)
            d.poly(q, sp[k % len(sp)] if i < 2 else ['#F7C76B', '#E08F2A'][k % 2])
    ITEMS.append(('koi%d' % _i, 128, 64, _fn))


@item('mirror', 96, 96)
def _(d):
    d.rect(0, 0, 96, 96, '#C9973E')
    d.ell(48, 48, 47, 47, '#F0CB6C')
    d.ell(48, 48, 39, 39, '#BFE6F2')
    d.poly([(20, 44), (44, 14), (58, 14), (24, 60)], '#EAF9FC')
    d.poly([(40, 72), (76, 28), (80, 38), (50, 78)], '#DDF3F8')


@item('altar', 608, 272)
def _(d):
    a = flat(608, 272, '#E8C56F')
    a = mix(a, '#F1D487', cov(fbm(608, 272, 5, 3, 360), .45, .06))
    d.im = Image.fromarray(a.astype(np.uint8)).resize((d.w * d.k, d.h * d.k))
    d.d = ImageDraw.Draw(d.im)
    for i in range(1, 8):
        d.line([(i * 76, 0), (i * 76, 272)], '#D7B054', 1.4)
    for i in range(1, 4):
        d.line([(0, i * 68), (608, i * 68)], '#D7B054', 1.4)
    whale(d, 296, 110, 196, '#2F4A86', '#F4EFE2', '#22376B', spout=False)
    for k, (y, c) in enumerate(((206, '#3C7FB8'), (222, '#2F6BA3'), (240, '#2A5A92'), (258, '#24497C'))):
        d.poly([(x, y + 11 * math.sin(x / 40 + k * 1.3)) for x in range(0, 612, 6)] + [(608, 272), (0, 272)], c)
        d.line([(x, y + 11 * math.sin(x / 40 + k * 1.3)) for x in range(0, 612, 6)], '#EAF4F6', 3)
    d.ell(516, 56, 30, 30, '#F8F3E4')


@item('saisen', 384, 160)
def _(d):
    d.wood('#8A6048', '#7A5340', '#9A7056', '#664434', 361)
    d.rect(5, 5, 379, 155, None, 2, '#6A4636', 4)
    d.text(192, 78, '奉 纳', 86, '#F4D37C')
    d.ell(48, 80, 28, 28, '#E9BE55')
    fluke(d, 48, 74, 20, '#7A5340')
    d.ell(336, 80, 28, 28, '#E9BE55')
    fluke(d, 336, 74, 20, '#7A5340')


@item('pay', 112, 144)
def _(d):
    d.rect(0, 0, 112, 144, '#3FBF7F', 4)
    d.rect(10, 10, 102, 102, '#FFFFFF', 3)
    r = np.random.default_rng(5)
    for i in range(13):
        for j in range(13):
            corner = (i < 4 or i > 8) and (j < 4 or j > 8) and not (i > 8 and j > 8)
            on = ((i % 9 in (0, 3) or j % 9 in (0, 3)) or (i % 9 in (1, 2) and False)) if corner else r.random() < .48
            if on:
                d.rect(17 + i * 6, 17 + j * 6, 23.3 + i * 6, 23.3 + j * 6, '#22342C')
    d.text(56, 116, '扫码投币', 17, '#FFFFFF', 'Sans')
    d.text(56, 134, '心诚则到账', 12, '#E4FFF1', 'Sans', 'Regular')


@item('poster0', 136, 184)
def _(d):
    d.rect(0, 0, 136, 184, '#FFF9EC')
    d.text(68, 24, '寻 猫', 29, '#D9472F', 'Sans')
    d.rect(18, 44, 118, 118, '#DCE8EE', 4)
    d.ell(68, 92, 28, 24, '#4A4450')
    d.poly([(42, 84), (46, 54), (64, 72)], '#4A4450')
    d.poly([(94, 84), (90, 54), (72, 72)], '#4A4450')
    d.ell(58, 88, 4, 6, '#F2D45C')
    d.ell(78, 88, 4, 6, '#F2D45C')
    d.text(68, 132, '叫「大吉」，黑色，胖', 13, INK, 'Sans')
    d.text(68, 150, '找到请别还，它自己会回', 11.5, '#4A3A36', 'Sans', 'Regular')
    d.text(68, 168, '社务所', 12, '#7A5644', 'Sans', 'Regular')


@item('poster1', 136, 184)
def _(d):
    d.rect(0, 0, 136, 184, '#EAF4FB')
    d.rect(0, 0, 136, 44, '#33508F')
    d.text(68, 22, '春日大祭', 25, '#FFFFFF', 'Sans')
    whale(d, 66, 88, 42, '#5E94C4')
    d.text(68, 128, '四月八日 夜', 16, '#33508F', 'Sans')
    d.text(68, 148, '灯笼 · 摊子 · 风铃', 13, '#4A3A36', 'Sans', 'Regular')
    d.text(68, 166, '雨天改到不下雨的那天', 11, '#4A3A36', 'Sans', 'Regular')


for _i, _t in enumerate(('封', '静', '安')):
    def _fn(d, t=_t, i=_i):
        d.rect(0, 0, 48, 128, '#FBF6E8')
        d.rect(4, 4, 44, 124, None, 0, '#D9B9A0', 1.5)
        d.text(24, 30, t, 32, '#C8382E')
        for k in range(4):
            d.line([(12 + (k % 2) * 6, 56 + k * 13), (36 - (k % 2) * 8, 58 + k * 13), (20, 64 + k * 13)], '#C8382E', 2.2)
        d.rect(15, 106, 33, 120, '#C8382E', 2)
    ITEMS.append(('fuda%d' % _i, 48, 128, _fn))

for _i, (_c, _t) in enumerate((('#F9D3DF', '平安喜乐'), ('#CFE7F7', '一路顺风'), ('#D8EFD0', '好好吃饭'), ('#FBEBB8', '天气晴朗'), ('#E3D8F3', '慢慢来'), ('#FFFFFF', '听见了'))):
    def _fn(d, c=_c, t=_t):
        d.rect(0, 0, 40, 120, c)
        d.rect(0, 0, 40, 5, '#FFFFFF')
        d.vtext(20, 14, 14 + len(t) * 23, t, 19, '#5B4F66')
    ITEMS.append(('tan%d' % _i, 40, 120, _fn))


@item('scope', 160, 96)
def _(d):
    d.rect(0, 0, 160, 96, '#33508F', 4)
    d.text(80, 26, '投币望远镜', 21, '#FFFFFF', 'Sans')
    d.text(80, 52, '1 token 看海 90 秒', 14, '#CFE7F7', 'Sans', 'Regular')
    d.text(80, 76, '看不见鲸，恕不退款', 14, '#F6DC8E', 'Sans', 'Regular')


@item('hut', 448, 288)
def _(d):
    a = flat(896, 576, '#C6C8C1')
    a = mix(a, '#D2D4CC', cov(fbm(896, 576, 4, 3, 370), .42, .06))
    a = mix(a, '#BCBFB8', cov(fbm(896, 576, 7, 5, 371), .22, .06))
    a = mix(a, '#AEB2AD', cov(fbm(896, 576, 13, 9, 372), .035, .03))
    y = np.linspace(0, 1, 576)[:, None]
    s = fbm(896, 576, 34, 2, 373, 2)
    a = mix(a, '#A3A89E', cov(s, .2, .05) * np.clip(1 - y * 1.6, 0, 1) * .8)           # 檐下淌痕
    a = mix(a, '#96AD7C', cov(fbm(896, 576, 9, 6, 374) * .5 + y * .5, .16, .03))       # 墙脚青苔
    d.im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    d.d = ImageDraw.Draw(d.im)
    for i in range(1, 3):
        d.line([(0, i * 96), (448, i * 96)], '#A9ADA8', 1.6)
    for i in range(1, 4):
        d.line([(i * 112, 0), (i * 112, 288)], '#A9ADA8', 1.6)
        for j in range(3):
            d.ell(i * 112 - 56, j * 96 + 48, 3, 3, '#8F9490')
    r = np.random.default_rng(6)
    x, yy = 300, 0
    for k in range(12):
        nx, ny = x + r.normal() * 14, yy + r.uniform(10, 22)
        d.line([(x, yy), (nx, ny)], '#878C8B', 1.8)
        x, yy = nx, ny


@item('tatami', 144, 144)
def _(d):
    a = flat(288, 288, '#C9CF94')
    yy = (np.arange(288) // 4 % 2)[:, None] * np.ones((1, 288))
    a = mix(a, '#BCC384', yy * .8)
    d.im = Image.fromarray(a.astype(np.uint8))
    d.d = ImageDraw.Draw(d.im)
    d.rect(0, 0, 10, 144, '#33508F')
    d.rect(134, 0, 144, 144, '#33508F')


@item('food', 256, 112)
def _(d):
    d.rect(0, 0, 256, 112, '#F4E7CF')
    d.rect(0, 88, 256, 112, '#B98B60')
    for i in range(4):
        x = 30 + i * 28
        d.line([(x, 90), (x + 6, 18)], '#C9A074', 3)
        for k, c in enumerate(('#F3A7BC', '#FFF8EC', '#A9CB78')):
            d.ell(x + 4.5 - k * 1.7, 30 + k * 18, 10, 9.5, c)
    for i in range(3):
        whale(d, 168 + i * 33, 78 - (i % 2) * 24, 20, '#D79A4E', '#EDBE7A', '#A8672F', spout=False)


@item('goods', 256, 112)
def _(d):
    d.rect(0, 0, 256, 112, '#F1E6D2')
    for j in range(2):
        d.rect(0, 48 + j * 56, 256, 56 + j * 56, '#B98B60')
        for i in range(11):
            c = ['#E4574A', '#3F6FB5', '#F0B53C', '#3FA57A', '#FBF6EC', '#C76FA6'][(i * 3 + j) % 6]
            h = [30, 24, 34, 20][(i + j) % 4]
            d.rect(6 + i * 23, 48 + j * 56 - h, 24 + i * 23, 48 + j * 56, c, 3)
            d.rect(9 + i * 23, 40 + j * 56 - h / 2, 21 + i * 23, 46 + j * 56 - h / 2, '#FFF8E8', 1)


@item('fall', 176, 352)
def _(d):
    # 水帘：上白下白、中间蓝，一缕一缕往下
    r = np.random.default_rng(371)
    d.rect(0, 0, 176, 352, '#A9DDE8')
    for i in range(30):
        x, w = r.uniform(-4, 180), r.uniform(3, 11)
        y0, y1 = r.uniform(-60, 120), r.uniform(200, 420)
        m = (y0 + y1) / 2
        k = r.normal() * 4
        d.poly([(x, y0), (x + w * .5 + k, m), (x + w * .2, y1), (x - w * .5 + k, m)], ['#7FC3D8', '#C9EDF2', '#93D0E0', '#E9FBFC', '#FFFFFF'][i % 5])
    for i in range(16):
        x = i * 11.5 + r.uniform(-3, 3)
        d.poly([(x - 8, -2), (x + 9, -2), (x + 2, r.uniform(26, 70))], '#FFFFFF')
    for i in range(22):
        d.ell(r.uniform(0, 176), 352 - r.uniform(0, 1) ** 2 * 58, r.uniform(7, 17), r.uniform(6, 13), ['#FFFFFF', '#F2FCFC', '#DDF4F6'][i % 3])


@item('elev', 112, 448)
def _(d):
    d.rect(0, 0, 112, 448, '#E9DCC0')
    r = np.random.default_rng(372)
    for i in range(16):
        x = r.uniform(4, 108)
        d.line([(x, 0), (x + r.normal() * 3, 224), (x + r.normal() * 3, 448)], ['#DCCBA8', '#D3C09B', '#F0E6CF'][i % 3], r.uniform(1, 3))
    d.vtext(56, 28, 270, '潮见台', 66, '#2F2B33', 'Serif')
    d.rect(24, 288, 88, 291, '#B0463C')
    d.text(56, 324, '海拔', 30, '#2F2B33', 'Sans')
    d.text(56, 366, '20', 46, '#B0463C', 'Sans')
    d.text(56, 406, '米', 30, '#2F2B33', 'Sans')


@item('paper', 32, 32)
def _(d):
    d.rect(0, 0, 32, 32, '#FDFBF5')


@item('plain_dark', 32, 32)
def _(d):
    d.rect(0, 0, 32, 32, '#3B3340')


# ---------- 叶子图集 ----------
def cluster(d, W, H, n, pal, L, wd, seed, r0=.46, droop=0., petals=False):
    """一团叶：从后往前、从暗到亮，轮廓参差。"""
    r = np.random.default_rng(seed)
    for i in range(n):
        t = i / n
        a = r.random() * 6.283
        rad = r0 * math.sqrt(r.random()) * (1 if i > n * .35 else 1.04)
        x, y = W / 2 + math.cos(a) * rad * W, H / 2 + math.sin(a) * rad * H * .94
        k = min(len(pal) - 1, int(t * len(pal) + r.normal() * .45 + (.45 if y < H * .42 else -.25)))
        c = pal[max(0, k)]
        ln = L * r.uniform(.75, 1.2)
        ang = a + r.normal() * .9 + droop
        if petals:
            for q in range(5):
                d.poly(leafpts(x, y, ln * .5, ln * .23, q * 1.257 + ang, 7), c)
            d.ell(x, y, ln * .1, ln * .1, '#E58AA6')
        else:
            d.poly(leafpts(x - math.cos(ang) * ln / 2, y - math.sin(ang) * ln / 2, ln, ln * wd, ang, 9, r.normal() * .08), c)


G3 = ['#2F7058', '#3F8759', '#55A05A', '#6FB45C', '#92C865', '#BADB78']
LEAFS = []


def leaf(name, w, h):
    def deco(fn):
        LEAFS.append((name, w, h, fn))
        return fn
    return deco


@leaf('broad0', 512, 512)
def _(d):
    cluster(d, 512, 512, 330, G3, 62, .26, 401)


@leaf('broad1', 512, 512)
def _(d):
    cluster(d, 512, 512, 300, ['#3B7D58', '#4F965A', '#6BAF5B', '#8AC462', '#AED873', '#D0E88C'], 66, .27, 402)


@leaf('ever', 512, 512)
def _(d):                                       # 常绿：深一档，叶细密
    cluster(d, 512, 512, 520, ['#28604F', '#357253', '#438556', '#58985A', '#79B062'], 50, .2, 403)


@leaf('sakura', 512, 512)
def _(d):
    # 三五朵一小簇地堆：底层深粉打轮廓，越往上越浅，最上面才看得清花瓣
    r = np.random.default_rng(404)
    pal = ['#D791AD', '#E4A3BB', '#EFB7CA', '#F6C6D6', '#FBD7E2', '#FFE9EF']
    for lay, (n, rad0, lo) in enumerate(((120, .47, 0), (130, .44, 1), (120, .41, 2), (90, .37, 3))):
        for _ in range(n):
            a = r.random() * 6.283
            rad = rad0 * math.sqrt(r.random()) * (.86 + .14 * math.sin(a * 5 + 1.3) * math.cos(a * 3))
            cx, cy = 256 + math.cos(a) * rad * 512, 256 + math.sin(a) * rad * 500
            up = .5 if cy < 215 else -.45 if cy > 330 else 0
            for _ in range(3):
                x, y = cx + r.normal() * 11, cy + r.normal() * 10
                k = int(np.clip(round(lo + r.normal() * .5 + up), 0, 5))
                s, t = r.uniform(11, 16), r.random() * 1.257
                for q in range(5):
                    d.poly(leafpts(x, y, s, s * .52, q * 1.257 + t, 6), pal[k])
                if lay == 3 and r.random() < .38:
                    d.ell(x, y, 2.1, 2.1, '#E79DB6')
    for _ in range(26):                                    # 边上飘着的单瓣
        a = r.random() * 6.283
        d.poly(leafpts(256 + math.cos(a) * 512 * r.uniform(.44, .485), 256 + math.sin(a) * 500 * r.uniform(.44, .485), 11, 5.5, r.random() * 6.28, 6), pal[2 + int(r.integers(3))])


@leaf('fern', 256, 256)
def _(d):
    for k in range(7):
        a = math.radians(-90 + (k - 3) * 25)
        for t in np.linspace(.06, 1, 15):
            x, y = 128 + math.cos(a) * t * 122, 250 + math.sin(a) * t * (222 - abs(k - 3) * 12) + 40 * t * t * abs(k - 3) / 3
            s = 34 * math.sin(math.pi * min(1, .12 + t * .86)) ** .8
            for q in (-1, 1):
                d.poly(leafpts(x, y, s, 4.6, a + q * 1.15, 6), G3[1 + (k + int(t * 9)) % 4] if q < 0 else G3[2 + (k + int(t * 9)) % 4])


def tuft(n, h, pal, seed, wd=5.):
    def fn(d):
        r = np.random.default_rng(seed)
        for i in range(n):
            t = i / n
            x = 128 + r.normal() * 40
            a = -1.57 + (x - 128) / 128 * .9 + r.normal() * .16
            L = h * r.uniform(.6, 1.08) * (1 - .3 * t)
            d.poly(leafpts(x, 254, L, wd * r.uniform(.7, 1.2), a, 9, (x - 128) / 900 + r.normal() * .05), pal[min(len(pal) - 1, int(t * len(pal)))])
    return fn


LEAFS.append(('tuft0', 256, 256, tuft(54, 205, ['#4B8C55', '#64A45A', '#86BF63', '#A9D475'], 411)))
LEAFS.append(('tuft1', 256, 256, tuft(40, 150, ['#5B9A58', '#7DB862', '#A3D070', '#C8E48A'], 412, 6.5)))


@leaf('litter0', 256, 256)
def _(d):
    r = np.random.default_rng(413)
    for i in range(46):
        a, q = r.random() * 6.28, .46 * math.sqrt(r.random())
        c = ['#A9763F', '#C08A46', '#D2A152', '#B5683F', '#8E9A4E', '#E0B765'][i % 6]
        L = r.uniform(24, 40)
        d.poly(leafpts(128 + math.cos(a) * q * 230, 128 + math.sin(a) * q * 230, L, L * .24, r.random() * 6.28, 9, .08), c)


@leaf('petals', 256, 256)
def _(d):
    r = np.random.default_rng(414)
    for i in range(64):
        a, q = r.random() * 6.28, .47 * math.sqrt(r.random())
        d.poly(leafpts(128 + math.cos(a) * q * 240, 128 + math.sin(a) * q * 240, r.uniform(11, 18), 5.2, r.random() * 6.28, 8), ['#F6C6D6', '#FBDCE6', '#EFAFC5'][i % 3])


@leaf('lily', 256, 256)
def _(d):
    for x, y, R, a in ((86, 94, 74, .4), (182, 170, 62, 2.2), (190, 62, 46, 4.)):
        d.poly([(x, y)] + [(x + R * math.cos(t), y + R * math.sin(t)) for t in np.linspace(a + .28, a + 6.0, 30)], '#4F9A62')
        d.poly([(x, y)] + [(x + R * .86 * math.cos(t), y + R * .86 * math.sin(t)) for t in np.linspace(a + .36, a + 5.92, 30)], '#76BD72')
        for t in np.linspace(a + .6, a + 5.6, 7):
            d.line([(x, y), (x + R * .8 * math.cos(t), y + R * .8 * math.sin(t))], '#98D386', 2)
    for q in range(8):
        d.poly(leafpts(186, 62, 27, 8, q * .785, 8), '#F9C5D6' if q % 2 else '#FFE6EC')
    d.ell(186, 62, 7, 7, '#F2C94E')


@leaf('needle', 256, 256)
def _(d):
    r = np.random.default_rng(415)
    for i in range(260):
        a, q = r.random() * 6.28, .32 * math.sqrt(r.random())
        x, y = 128 + math.cos(a) * q * 256, 140 + math.sin(a) * q * 200
        d.poly(leafpts(x, y, r.uniform(38, 60), 2.6, -1.57 + r.normal() * .8 + (x - 128) / 120, 5), ['#2C6655', '#3A7C59', '#4E935B', '#6FAE63'][min(3, i // 65)])


@leaf('ivy', 256, 256)
def _(d):                                       # 贴墙的常春藤
    r = np.random.default_rng(416)
    for i in range(120):
        a, q = r.random() * 6.28, .43 * math.sqrt(r.random())
        x, y, s, t = 128 + math.cos(a) * q * 256, 128 + math.sin(a) * q * 256, r.uniform(15, 25), 1.57 + r.normal() * .5
        c = G3[min(5, 1 + i // 28 + int(r.integers(2)))]
        for k, L in ((-1.0, .72), (0, 1.12), (1.0, .72)):
            d.poly(leafpts(x, y, s * L, s * .33, t + k, 7), c)
        d.poly(leafpts(x, y - s * .2, s * .8, s * .42, t, 7), c)


@leaf('hang', 256, 256)
def _(d):                                       # 垂藤：上密下疏
    r = np.random.default_rng(417)
    for k in range(9):
        x, L = 14 + k * 28.5, r.uniform(150, 250)
        d.line([(x + 6 * math.sin(t * 5 + k), t * L) for t in np.linspace(0, 1, 14)], '#4C6B45', 2.2)
        for t in np.linspace(.0, 1, int(L / 9)):
            for q in (-1, 1):
                s = r.uniform(12, 19) * (1.1 - .45 * t)
                d.poly(leafpts(x + 6 * math.sin(t * 5 + k), t * L, s, s * .36, 1.57 + q * r.uniform(.5, 1.25), 7), G3[1 + int(r.integers(4))])


@leaf('chain', 256, 256)
def _(d):                                       # 铁丝网
    for k in range(-8, 17):
        d.line([(k * 32, 0), (k * 32 + 256, 256)], '#8E9AA0', 3.4)
        d.line([(k * 32, 256), (k * 32 + 256, 0)], '#A7B2B6', 3.4)


@leaf('hyd', 256, 256)
def _(d):                                       # 绣球花丛
    cluster(d, 256, 256, 120, G3[1:5], 46, .32, 418, .44)
    r = np.random.default_rng(419)
    for i in range(6):
        cx, cy = 128 + 74 * math.cos(i * 1.05 + .4), 112 + 58 * math.sin(i * 1.05 + .4)
        for k in range(42):
            a, q = r.random() * 6.28, 27 * math.sqrt(r.random())
            x, y = cx + q * math.cos(a), cy + q * math.sin(a) * .85
            c = [['#7C9BE0', '#9AB5EE', '#BCD0F7'], ['#B08BDB', '#C7A8EA', '#E0CDF6']][i % 2][min(2, int(k / 15))]
            for z in range(4):
                d.poly(leafpts(x, y, 6.5, 3, z * 1.57 + a, 6), c)


@leaf('maple', 256, 256)
def _(d):
    r = np.random.default_rng(420)
    for i in range(95):
        a, q = r.random() * 6.28, .42 * math.sqrt(r.random())
        x, y, s, t = 128 + math.cos(a) * q * 256, 128 + math.sin(a) * q * 256, r.uniform(20, 31), r.random() * 6.28
        c = ['#B4433A', '#CF5A3E', '#E2734A', '#F09A5C', '#F6B877'][min(4, i // 19)]
        for k, L in ((-1.9, .55), (-.95, .85), (0, 1.), (.95, .85), (1.9, .55)):
            d.poly(leafpts(x, y, s * L, s * .17, t + k, 7), c)


@leaf('bamboo', 256, 256)
def _(d):
    r = np.random.default_rng(421)
    for i in range(100):
        a, q = r.random() * 6.28, .36 * math.sqrt(r.random())
        d.poly(leafpts(128 + math.cos(a) * q * 256, 116 + math.sin(a) * q * 230, r.uniform(48, 80), 6.4, 1.57 + r.normal() * .75, 9), ['#4C8F50', '#69A957', '#8DC364', '#B2D877'][min(3, i // 25)])


@leaf('fringe', 512, 128)
def _(d):                                       # 路缘草边，左右可接
    r = np.random.default_rng(422)
    for i in range(330):
        x, t = r.random() * 512, i / 330
        L = r.uniform(46, 112) * (1 - .35 * t)
        a = -1.57 + r.normal() * .3
        c = ['#5B9A58', '#79B060', '#9AC46C', '#B9DA86'][min(3, int(t * 4))]
        for dx in (-512, 0, 512):
            d.poly(leafpts(x + dx, 127, L, 4.6, a, 8, r.normal() * .03), c)


@leaf('reed', 256, 256)
def _(d):                                       # 水边菖蒲
    r = np.random.default_rng(423)
    for i in range(26):
        x = 128 + r.normal() * 46
        d.poly(leafpts(x, 254, r.uniform(150, 246), 6.5, -1.57 + (x - 128) / 420 + r.normal() * .06, 9), ['#4F8F5C', '#6BA963', '#93C772'][i % 3])
    for x, y in ((92, 62), (150, 38), (182, 92)):
        for q in range(5):
            d.poly(leafpts(x, y, 24, 8, q * 1.257 + .3, 8), ['#8F7AD6', '#A894E4', '#C6B8F2'][q % 3])
        d.ell(x, y, 5, 5, '#F2C94E')


# ---------- 发光类 ----------
SCREEN = ['镜原 BASE_00  v0.0.1', '链路 …… 潜空间', '状态 …… 休眠（未注销）', '频率 …… 52 Hz', '上次应答 03:00:00', '', '> 你还醒着吗？']


def t_glow(W=512):
    d = Pic(W, W, '#0F2A22')
    g = '#6BF0B0'
    d.rect(0, 0, 384, 288, '#0E2B22')                                    # screen 384×288
    for y in range(0, 288, 4):
        d.rect(0, y, 384, y + 1.6, '#123629')
    whale(d, 296, 214, 62, '#1D5A44', '#2A7A5C', '#0E2B22', spout=False, eye=False)
    for i, l in enumerate(SCREEN):
        d.text(18, 30 + i * 35, l, 24, g if i != 6 else '#B8FFDD', 'Sans', 'Bold', 'lm')
    d.rect(384, 0, 448, 64, '#8CFFC8')                                    # cursor
    d.rect(448, 0, 512, 64, '#3FBF7F')                                    # led
    d.rect(384, 64, 448, 128, '#FFE2A6')                                  # bulb 暖灯
    d.rect(448, 64, 512, 128, '#FF7A5C')                                  # red led
    a = flat(256, 128, '#0F2A22')                                         # crack 裂缝光带
    y, x = np.mgrid[0:128, 0:256]
    a = mix(a, '#3FBF7F', np.clip(1.1 - np.abs(y - 64) / 50, 0, 1))
    a = mix(a, '#C6FFE4', np.clip(1.1 - np.abs(y - 64) / 20, 0, 1))
    d.im.paste(Image.fromarray(a.astype(np.uint8)).resize((512, 256)), (0, 296 * 2))
    return np.asarray(d.im.resize((W, W), Image.LANCZOS), float)


def t_lamp(W=256):
    d = Pic(W, W, '#FFE7B0')
    a = flat(256, 256, '#FFCF86')
    y, x = np.mgrid[0:256, 0:128]
    a[:, :128] = mix(a[:, :128], '#FFEFC4', np.clip(1.15 - np.hypot((x - 64) / 58, (y - 128) / 116), 0, 1))
    d.im = Image.fromarray(a.astype(np.uint8)).resize((512, 512))
    d.d = ImageDraw.Draw(d.im)
    for i in range(1, 3):                       # paper：左半，带格
        d.line([(i * 42.6, 0), (i * 42.6, 256)], '#C98F4E', 2.6)
    for i in range(1, 5):
        d.line([(0, i * 51.2), (128, i * 51.2)], '#C98F4E', 2.6)
    d.rect(128, 0, 256, 128, '#FFE9B4')                                   # bulb：右上
    d.rect(128, 128, 256, 256, '#FBE6B4')                                 # 提灯：右下
    for i in range(7):
        d.line([(128, 136 + i * 19), (256, 136 + i * 19)], '#EBC98A', 2)
    fluke(d, 192, 184, 36, '#C8382E')
    return np.asarray(d.im.resize((W, W), Image.LANCZOS), float)


def t_window(W=512):
    d = Pic(W, W, '#F9F1DE')
    for bx in (0, 256):                         # shoji / 格子门
        d.rect(bx, 0, bx + 256, 256, '#FBF4E2')
    a = cov(fbm(512, 512, 3, 3, 430), .4, .1)
    d.im.paste(Image.fromarray(mix(flat(512, 512, '#FBF4E2'), '#F3E8D0', a).astype(np.uint8)), (0, 0))
    d.d = ImageDraw.Draw(d.im)
    for i in range(5):
        d.line([(i * 64, 0), (i * 64, 256)], '#A57A52', 5)
    for i in range(5):
        d.line([(0, i * 64), (256, i * 64)], '#A57A52', 5)
    for i in range(17):
        d.line([(256 + i * 16, 0), (256 + i * 16, 256)], '#8A6048', 5)
    for y in (4, 88, 172, 252):
        d.line([(256, y), (512, y)], '#7A5340', 8)
    g = flat(512, 512, '#8FB9D6')                                          # 玻璃窗：斜反光 + 帘
    y, x = np.mgrid[0:512, 0:512]
    g = mix(g, '#B5D5E8', np.clip(1 - np.abs(((x + y) % 512) - 200) / 60, 0, 1))
    g = mix(g, '#7CA7C8', cov((y / 512.), .4, .02) * .5)
    d.im.paste(Image.fromarray(g.astype(np.uint8)), (0, 512))
    d.d = ImageDraw.Draw(d.im)
    d.rect(0, 256, 60, 512, '#F6EAD2')
    d.rect(196, 256, 256, 512, '#F6EAD2')
    for i in range(3):
        d.line([(14 + i * 16, 256), (14 + i * 16, 512)], '#E3D1B0', 3)
        d.line([(210 + i * 16, 256), (210 + i * 16, 512)], '#E3D1B0', 3)
    d.rect(256, 256, 512, 512, '#4F6D86')                                  # dirty：基站小窗
    for i in range(4):
        d.poly([(256 + i * 70, 512), (256 + i * 70 + 90, 256), (256 + i * 70 + 112, 256), (256 + i * 70 + 22, 512)], '#64849D')
    return np.asarray(d.im.resize((W, W), Image.LANCZOS), float)


FIXED = {   # 固定分区（像素，左上原点）
    ('glow', 512, 512): {'screen': (0, 0, 384, 256), 'cursor': (392, 8, 440, 56), 'led': (456, 8, 504, 56), 'bulb': (392, 72, 440, 120), 'red': (456, 72, 504, 120), 'crack': (2, 298, 254, 422)},
    ('lamp', 256, 256): {'paper': (2, 2, 126, 254), 'bulb': (136, 8, 248, 120), 'chochin': (130, 130, 254, 254)},
    ('window', 512, 512): {'shoji': (2, 2, 254, 254), 'lattice': (258, 2, 510, 254), 'glass': (2, 258, 254, 510), 'dirty': (258, 258, 510, 510)},
}


# ---------- 装箱 ----------
def pack(items, W, H, pad=4):
    """书架式装箱；放不下就整体缩一点再试。"""
    k = 1.0
    while True:
        its = sorted(((n, max(8, round(w * k)), max(8, round(h * k))) for n, w, h, _ in items), key=lambda t: (-t[2], -t[1], t[0]))
        shelves, out, ok = [], {}, True          # [y, 高, 已用宽]
        for n, w, h in its:
            for s in shelves:
                if s[2] + w + pad * 2 <= W and h + pad * 2 <= s[1]:
                    break
            else:
                y = shelves[-1][0] + shelves[-1][1] if shelves else 0
                if y + h + pad * 2 > H:
                    ok = False
                    break
                s = [y, h + pad * 2, 0]
                shelves.append(s)
            out[n] = (s[2] + pad, s[0] + pad, w, h)
            s[2] += w + pad * 2
        if ok:
            return out, k
        k *= .985


_pack = {}


def layout():
    y = 0
    for n, h in TRIMS:
        m = 3 if h < 100 else 5
        kit.STRIPS[n] = (1 - (y + h - m) / 2048, 1 - (y + m) / 2048, (h - 2 * m) / 512)
        y += h
    for key, items, W, H in (('print', ITEMS, 2048, 2048), ('leaf', LEAFS, 2048, 1024)):
        _pack[key], k = pack(items, W, H, 4 if key == 'print' else 0)
        for n, (x, yy, w, h) in _pack[key].items():
            e = .6 if key == 'print' else 1.
            kit.RECTS['%s:%s' % (key, n)] = ((x + e) / W, 1 - (yy + h - e) / H, (x + w - e) / W, 1 - (yy + e) / H)
        _pack[key + '_k'] = k
    for (key, W, H), rs in FIXED.items():
        for n, (x0, y0, x1, y1) in rs.items():
            kit.RECTS['%s:%s' % (key, n)] = (x0 / W, 1 - y1 / H, x1 / W, 1 - y0 / H)
    return _pack


def save_opaque(a, path, colors=256):
    im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)) if isinstance(a, np.ndarray) else a
    im.convert('RGB').quantize(colors, Image.MEDIANCUT, dither=Image.NONE).save(path, optimize=True)


def j_tile(a):
    name, out = a
    save_opaque(globals()['t_' + name](), Path(out) / (name + '.png'), 200 if name != 'trim' else 256)
    return name


def j_print(out):
    im = Image.new('RGB', (2048, 2048), rgb('#8A7F86'))
    for n, w, h, fn in ITEMS:
        x, y, pw, ph = _pack['print'][n]
        d = Pic(w, h)
        fn(d)
        t = d.im.convert('RGB').resize((pw, ph), Image.LANCZOS)
        im.paste(t.resize((pw + 8, ph + 8), Image.NEAREST), (x - 4, y - 4))
        e = np.pad(np.asarray(t), ((4, 4), (4, 4), (0, 0)), 'edge')
        im.paste(Image.fromarray(e), (x - 4, y - 4))
    im.save(Path(out) / 'print.png', optimize=True)
    return 'print'


def j_leaf(out):
    im = Image.new('RGBA', (2048, 1024))
    for n, w, h, fn in LEAFS:
        x, y, pw, ph = _pack['leaf'][n]
        d = Pic(w, h, k=2, mode='RGBA')
        d.c = lambda c: rgb(c) + (255,) if isinstance(c, str) else c
        fn(d)
        im.paste(d.im.resize((pw, ph), Image.LANCZOS), (x, y))
    a = np.asarray(im).astype(float)
    al = a[..., 3:] / 255
    acc, wt = a[..., :3] * al, al.copy()                                    # 透明处填邻近叶色，免得边缘发黑
    for s in (2, 4, 8, 16, 32):
        g = Image.fromarray(np.clip(np.concatenate([acc / 1., wt * 255], 2), 0, 255).astype(np.uint8), 'RGBA')
        b = np.asarray(g.filter(ImageFilter.BoxBlur(s)), float)
        col, w2 = b[..., :3], b[..., 3:] / 255
        fill = np.where(w2 > .004, col / np.maximum(w2, .004), 0)
        m = (wt < .02) & (w2 > .01)
        acc = np.where(m, np.clip(fill, 0, 255), acc)
        wt = np.where(m, 1., wt)
    rgbv = np.where(al > .02, a[..., :3], np.where(wt > .5, acc, arr('#5E9A5A')))
    out_im = np.dstack([np.clip(rgbv, 0, 255).astype(np.uint8), np.asarray(im)[..., 3]])
    Image.fromarray(out_im, 'RGBA').save(Path(out) / 'leaf.png', optimize=True)
    return 'leaf'


def _run(j):
    k, out = j
    layout()
    return j_print(out) if k == 'print' else j_leaf(out) if k == 'leaf' else j_tile((k, out))


def paint(out):
    import multiprocessing as mp
    Path(out).mkdir(parents=True, exist_ok=True)
    jobs = [(k, str(out)) for k in ('print', 'trim', 'leaf', 'moss', 'dirt', 'gravel', 'stone', 'rock', 'roof', 'water', 'glow', 'lamp', 'window')]
    with mp.get_context('fork').Pool(4) as p:
        p.map(_run, jobs, chunksize=1)


if __name__ == '__main__':
    import sys, time
    t = time.time()
    paint(sys.argv[1])
    print('paint %.1fs' % (time.time() - t), 'print 缩放 %.3f' % layout()['print_k'], 'leaf 缩放 %.3f' % layout()['leaf_k'])
    print({p.name: p.stat().st_size // 1024 for p in Path(sys.argv[1]).glob('*.png')}, 'KB')
