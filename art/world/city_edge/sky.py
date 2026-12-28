"""预览用的天空：春天晴天的渐变 + 手绘感积云，等距柱状投影，不随模型交付。"""
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

EL0, EL1 = -8.0, 90.0


def _hex(h):
    return np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)], float) / 255


def paint_sky(W=4096, H=1115, seed=4):
    el = np.linspace(EL1, EL0, H)
    st = [(-8, '#CFE4F8'), (0, '#D3E8FB'), (4, '#BFDDFB'), (11, '#9ACBFA'), (24, '#6FB5F8'), (45, '#4B9DF4'), (90, '#3A8CEE')]
    x = [a for a, _ in st]
    c = np.stack([np.interp(el, x, [_hex(q)[k] for _, q in st]) for k in range(3)], 1)
    img = np.repeat(c[:, None], W, 1)
    r = np.random.default_rng(seed)
    px, py = W / 360, H / (EL1 - EL0)

    def group(az, base, w, h, tint=1.0, n=26):
        """一朵云：几层圆团，每层有亮面和偏紫蓝的背光面，云底压平。"""
        x0, x1 = int((az - w * .8) * px), int((az + w * .8) * px)
        yb = int((EL1 - base) * py)
        S = 2
        ww, hh = (x1 - x0) * S, int(h * 1.7 * py) * S
        for layer in range(3):
            M = Image.new('L', (ww, hh), 0)
            Lm = Image.new('L', (ww, hh), 0)
            d, e = ImageDraw.Draw(M), ImageDraw.Draw(Lm)
            f = (1.0, .82, .60)[layer]
            for i in range(n):
                t = r.uniform(-1, 1)
                env = (1 - abs(t) ** 1.7) * (.72 + .28 * math.sin(t * 5 + az + layer))
                rr = (.12 + .26 * env * r.uniform(.6, 1.1)) * h * py * S * f
                cx = ww / 2 + t * w * .5 * px * S * (1 - .10 * layer)
                cy = hh - rr * .55 - r.random() ** 1.3 * env * h * py * S * f * .95
                d.ellipse((cx - rr, cy - rr, cx + rr, cy + rr), fill=255)
                q = rr * .90
                ox, oy = -rr * .16, -rr * .20
                e.ellipse((cx + ox - q, cy + oy - q, cx + ox + q, cy + oy + q), fill=255)
            m = np.asarray(M.filter(ImageFilter.GaussianBlur(1.6 * S)).resize((ww // S, hh // S)), float) / 255
            l_ = np.asarray(Lm.filter(ImageFilter.GaussianBlur(3.2 * S)).resize((ww // S, hh // S)), float) / 255
            hgt = np.linspace(1, 0, hh // S)[:, None]
            fade = np.clip(hgt / .16, 0, 1) ** .8           # 云底淡出
            sh = _hex('#BFD3F3') * (1 - .25 * layer * .5) + _hex('#DCE6F8') * (.25 * layer * .5)
            col = sh + (_hex('#FFFFFF') - sh) * (l_ * np.clip(.35 + hgt * 1.5, 0, 1))[..., None]
            a = (m * fade * tint)[..., None]
            y0 = yb - hh // S
            xs = np.arange(x0, x0 + ww // S) % W
            ys = slice(max(0, y0), yb)
            k = max(0, -y0)
            img[ys, xs[:, None].T[0]] = img[ys][:, xs] * (1 - a[k:]) + col[k:] * a[k:]
    for az, b, w, h, t in ((168, 6.0, 34, 13, 1), (205, 5.0, 24, 8, .95), (232, 9, 30, 11, .95), (268, 6, 34, 12, 1), (300, 11, 22, 7, .9), (325, 7.5, 34, 11, .95), (12, 14, 26, 8, .9), (48, 12, 34, 11, .95), (84, 7.5, 30, 11, 1), (118, 9, 30, 12, 1), (142, 17, 16, 5, .85), (190, 24, 26, 7, .8), (95, 27, 24, 6, .75), (285, 28, 28, 7, .75), (20, 32, 20, 5, .7)):
        group(az, b, w, h, t)
    for _ in range(26):                                      # 贴着地平线的小云条
        group(r.uniform(0, 360), r.uniform(1.5, 5.0), r.uniform(7, 18), r.uniform(1.0, 2.4), .7, 12)
    return np.clip(img, 0, 1)


def sample(img, d):
    """d: (...,3) 方向，场景坐标（X 东 Y 北 Z 上）。"""
    H, W = img.shape[:2]
    az = np.degrees(np.arctan2(d[..., 0], d[..., 1])) % 360
    el = np.degrees(np.arcsin(np.clip(d[..., 2] / np.linalg.norm(d, axis=-1), -1, 1)))
    x = (az / 360 * W).astype(int) % W
    y = np.clip((EL1 - el) / (EL1 - EL0) * H, 0, H - 1).astype(int)
    return img[y, x]
