# -*- coding: utf-8 -*-
"""全部贴图：程序手绘，随机种子固定。python tex.py <输出目录>"""
import math, os, random, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from scipy import ndimage
import atlas as A

SANS = '/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc'
SERIF = '/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc'
INK = '#3A3452'
_fc = {}


def font(size, face=SANS):
    k = (face, int(size))
    if k not in _fc:
        _fc[k] = ImageFont.truetype(face, int(size), index=2)       # 2 = 简体
    return _fc[k]


def rgb(c, a=255):
    if isinstance(c, tuple):
        return c if len(c) == 4 else c + (a,)
    c = c.lstrip('#')
    return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4)) + (a,)


def mix(a, b, t):
    a, b = rgb(a), rgb(b)
    return tuple(int(round(x + (y - x) * t)) for x, y in zip(a, b))


def lum(c, k):
    c = rgb(c)
    return tuple(int(max(0, min(255, x * k))) for x in c[:3]) + (c[3],)


def smooth(w, h, sigma, seed):
    """四边可接的柔和噪声，0–1。"""
    n = np.random.default_rng(seed).standard_normal((h, w))
    fy, fx = np.fft.fftfreq(h)[:, None], np.fft.rfftfreq(w)[None, :]
    g = np.fft.irfft2(np.fft.rfft2(n) * np.exp(-2 * math.pi ** 2 * sigma ** 2 * (fx ** 2 + fy ** 2)), s=(h, w))
    return ndimage.uniform_filter(g, 1) / (g.std() * 4) + .5


def step(x, a, b):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def tint(im, mask, color, amt):
    """按遮罩往某个颜色靠。"""
    a = np.asarray(im.convert('RGB')).astype(np.float32)
    c = np.array(rgb(color)[:3], np.float32)
    m = np.clip(mask, 0, 1)[..., None] * amt
    return Image.fromarray(np.clip(a * (1 - m) + c * m, 0, 255).astype(np.uint8))


class Art:
    """超采样画布：坐标用成品像素。"""

    def __init__(s, w, h, bg=None, ss=3):
        s.w, s.h, s.k = w, h, ss
        s.im = Image.new('RGBA', (int(w * ss), int(h * ss)), rgb(bg) if bg else (0, 0, 0, 0))
        s.d = ImageDraw.Draw(s.im)
        s.r = random.Random(w * 7919 + h)

    def _p(s, pts):
        return [(x * s.k, y * s.k) for x, y in pts]

    def poly(s, pts, f=None, o=None, w=2):
        if f:
            s.d.polygon(s._p(pts), fill=rgb(f))
        if o:
            s.line(list(pts) + [pts[0]], o, w)

    def line(s, pts, f, w=2):
        q = s._p(pts)
        s.d.line(q, fill=rgb(f), width=max(1, int(w * s.k)), joint='curve')
        r = w * s.k / 2
        for x, y in (q[0], q[-1]):
            s.d.ellipse((x - r, y - r, x + r, y + r), fill=rgb(f))

    def ell(s, x, y, rx, ry=None, f=None, o=None, w=2):
        ry = rx if ry is None else ry
        k = s.k
        if o:
            s.d.ellipse(((x - rx - w / 2) * k, (y - ry - w / 2) * k, (x + rx + w / 2) * k, (y + ry + w / 2) * k), fill=rgb(o))
            if f:
                s.d.ellipse(((x - rx + w / 2) * k, (y - ry + w / 2) * k, (x + rx - w / 2) * k, (y + ry - w / 2) * k), fill=rgb(f))
        elif f:
            s.d.ellipse(((x - rx) * k, (y - ry) * k, (x + rx) * k, (y + ry) * k), fill=rgb(f))

    def rect(s, x0, y0, x1, y1, f=None, o=None, w=2, r=0):
        k = s.k
        s.d.rounded_rectangle((x0 * k, y0 * k, x1 * k, y1 * k), radius=r * k, fill=rgb(f) if f else None,
                              outline=rgb(o) if o else None, width=int(w * k))

    def arc(s, x, y, r, a0, a1, f, w):
        n = max(4, int(abs(a1 - a0) / 8))
        s.line([(x + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)), y + r * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)], f, w)

    def text(s, x, y, t, size, f, anchor='mm', stroke=0, sf=None, face=SANS, spacing=4, align='center'):
        fo = font(size * s.k, face)
        kw = dict(fill=rgb(f), font=fo, stroke_width=int(stroke * s.k), stroke_fill=rgb(sf) if sf else rgb(f))
        if '\n' in t:
            s.d.multiline_text((x * s.k, y * s.k), t, anchor=anchor, spacing=spacing * s.k, align=align, **kw)
        else:
            s.d.text((x * s.k, y * s.k), t, anchor=anchor, **kw)

    def hand(s, x, y, t, size, f, sf=None, stroke=0, rot=5, gap=1.0, vertical=False, face=SANS, bold=.6):
        """逐字抖动的手写大字，以 (x,y) 为中心。"""
        k = s.k
        fo = font(size * k, face)
        wd = [(fo.getlength(c) / k if c != ' ' else size * .35) * gap for c in t]
        tot = sum(wd) if not vertical else len(t) * size * 1.06 * gap
        cur = -tot / 2
        for c, w in zip(t, wd):
            adv = w if not vertical else size * 1.06 * gap
            cx, cy = (x + cur + adv / 2, y) if not vertical else (x, y + cur + adv / 2)
            cur += adv
            if c == ' ':
                continue
            n = int(size * k * 2.2)
            lay = Image.new('RGBA', (n, n), rgb(sf or f, 0))
            d = ImageDraw.Draw(lay)
            if stroke:
                d.text((n / 2, n / 2), c, font=fo, fill=rgb(sf), anchor='mm', stroke_width=int((stroke + bold) * k), stroke_fill=rgb(sf))
            d.text((n / 2, n / 2), c, font=fo, fill=rgb(f), anchor='mm', stroke_width=int(bold * k), stroke_fill=rgb(f))
            sc = s.r.uniform(.94, 1.08)
            lay = lay.rotate(s.r.uniform(-rot, rot), Image.BICUBIC).resize((int(n * sc), int(n * sc)), Image.BICUBIC)
            jx, jy = s.r.uniform(-.02, .02) * size, s.r.uniform(-.04, .04) * size
            px, py = int((cx + jx) * k - lay.width / 2), int((cy + jy) * k - lay.height / 2)
            box = (max(0, -px), max(0, -py), min(lay.width, s.im.width - px), min(lay.height, s.im.height - py))
            if box[2] > box[0] and box[3] > box[1]:
                s.im.alpha_composite(lay.crop(box), (max(0, px), max(0, py)))

    def grad(s, top, bot, box=None):
        x0, y0, x1, y1 = [int(v * s.k) for v in (box or (0, 0, s.w, s.h))]
        for y in range(y0, y1):
            s.d.line((x0, y, x1, y), fill=mix(top, bot, (y - y0) / max(1, y1 - y0)))

    def star(s, x, y, r, f, n=5, inner=.45, rot=-90):
        s.poly([(x + (r if i % 2 == 0 else r * inner) * math.cos(math.radians(rot + 180 * i / n)),
                 y + (r if i % 2 == 0 else r * inner) * math.sin(math.radians(rot + 180 * i / n))) for i in range(n * 2)], f)

    def petal(s, x, y, r, f, a=0):
        pts = []
        for i in range(17):
            t = i / 16 * 2 * math.pi
            rr = r * (1 - .28 * max(0, math.cos(t)) ** 8)
            px, py = rr * math.cos(t), rr * .62 * math.sin(t)
            pts.append((x + px * math.cos(a) - py * math.sin(a), y + px * math.sin(a) + py * math.cos(a)))
        s.poly(pts, f)

    def flower(s, x, y, r, f, c='#FBE58A', rot=0.):
        for i in range(5):
            a = rot + i * 2 * math.pi / 5
            s.petal(x + r * .55 * math.cos(a), y + r * .55 * math.sin(a), r * .52, f, a)
        s.ell(x, y, r * .16, f=c)

    def warp(s, amp=1.2, sigma=14, seed=1):
        a = np.asarray(s.im).astype(np.float32)
        h, w = a.shape[:2]
        dx = (smooth(w, h, sigma * s.k, seed) - .5) * 4 * amp * s.k
        dy = (smooth(w, h, sigma * s.k, seed + 1) - .5) * 4 * amp * s.k
        yy, xx = np.mgrid[0:h, 0:w]
        s.im = Image.fromarray(np.stack([ndimage.map_coordinates(a[..., i], [yy + dy, xx + dx], order=1, mode='nearest') for i in range(4)], -1).astype(np.uint8))
        s.d = ImageDraw.Draw(s.im)
        return s

    def done(s):
        return s.im.resize((int(s.w), int(s.h)), Image.LANCZOS)


# ===================== build.png 饰条 =====================
def wrapx(im, fn):
    """画跨左右边的东西：画三遍。"""
    for dx in (-im.width, 0, im.width):
        fn(dx)


def strip_stone(w, h):
    r = random.Random(11)
    S = 2
    im = Image.new('RGB', (w * S, h * S), rgb('#B5A48C')[:3])
    d = ImageDraw.Draw(im)
    cols = ['#E6D9C5', '#DFD1BA', '#EADFCD', '#DACBB4', '#E3D5BF', '#E8DAC9', '#DDD0BF']
    ch = h // 4
    for c in range(4):
        x, y = r.randint(0, 200), c * ch
        xs = []
        while True:
            xs.append(x)
            x += r.choice([150, 176, 204, 236, 262])
            if x > xs[0] + w - 130:
                break
        for i, x0 in enumerate(xs):
            x1 = xs[i + 1] if i + 1 < len(xs) else xs[0] + w
            col = r.choice(cols)
            strokes = [(r.uniform(.1, .7), r.uniform(.2, .8), r.uniform(.15, .3), r.uniform(-.05, .05), r.choice([.965, .975, 1.025])) for _ in range(3)]
            crack = r.random() < .16
            for dx in (-w, 0, w):
                a, b = (x0 + dx + 2) * S, (x1 + dx - 2) * S
                if b < 0 or a > w * S:
                    continue
                t, u = (y + 2) * S, (y + ch - 2) * S
                d.rounded_rectangle((a, t, b, u), 7, fill=lum(col, .9)[:3])
                d.rounded_rectangle((a, t, b - 5, u - 6), 7, fill=lum(col, 1.045)[:3])
                d.rounded_rectangle((a + 5, t + 5, b - 5, u - 6), 6, fill=rgb(col)[:3])
                for sx, sy, sl, tilt, k in strokes:
                    X, Y, L = a + (b - a) * sx, t + (u - t) * sy, (b - a) * sl
                    d.line((X, Y, X + L, Y + tilt * L), fill=lum(col, k)[:3], width=r.choice([9, 13]))
                if crack:
                    X = a + (b - a) * .62
                    d.line([(X, u - 6), (X - 6, u - 26), (X + 3, u - 44), (X - 3, u - 58)], fill=lum(col, .8)[:3], width=3)
    im = im.resize((w, h), Image.LANCZOS)
    n = smooth(w, h, 60, 12)
    return tint(tint(im, step(n, .55, .8), '#C9B8C4', .18), step(1 - n, .6, .85), '#F6E8CF', .25)


def strip_stone_s(w, h):
    a = Art(w, h, '#E4D8C4', 2)
    a.grad('#EBE0CE', '#DDCFB9')
    r = random.Random(5)
    for _ in range(70):
        x, y, l = r.uniform(0, w), r.uniform(6, h - 6), r.uniform(40, 150)
        c = lum('#E4D8C4', r.choice([.97, .98, 1.03]))
        for dx in (-w, 0, w):
            a.line([(x + dx, y), (x + dx + l, y + r.uniform(-1, 1))], c, r.uniform(2, 5))
    for i in range(5):
        x = (i + .5) * w / 5
        a.line([(x, 0), (x, h)], '#BBAA92', 2)
        a.line([(x + 2, 0), (x + 2, h)], '#F1E8D8', 1.4)
    return a.done().convert('RGB')


def strip_plaster(w, h):
    im = Image.new('RGB', (w, h), rgb('#F6F2E9')[:3])
    n = smooth(w, h, 40, 21)
    im = tint(im, step(n, .52, .75), '#EFE9E4', .55)
    im = tint(im, step(1 - n, .6, .8), '#FFFBF1', .8)
    a = np.asarray(im).astype(np.float32)
    streak = ndimage.gaussian_filter1d((smooth(w, 8, 7, 22)[0] > .72).astype(np.float32), 3)
    fall = np.clip(1 - np.arange(h) / (h * .55), 0, 1)[:, None]
    m = (streak[None, :] * fall * .28)[..., None]
    a = a * (1 - m) + np.array([222, 214, 216], np.float32) * m
    im = Image.fromarray(a.astype(np.uint8))
    d = ImageDraw.Draw(im)
    for i in range(5):
        x = int((i + .5) * w / 5)
        d.line((x, 0, x, h), fill=(214, 206, 200), width=2)
        d.line((x + 2, 0, x + 2, h), fill=(255, 253, 247), width=1)
    d.line((0, h - 2, w, h - 2), fill=(214, 206, 200), width=2)
    d.line((0, h - 4, w, h - 4), fill=(255, 253, 247), width=1)
    return im


def strip_conc(w, h):
    im = Image.new('RGB', (w, h), rgb('#D2CECB')[:3])
    n = smooth(w, h, 30, 31)
    im = tint(tint(im, step(n, .5, .8), '#C2BEC4', .55), step(1 - n, .55, .8), '#E0DCD5', .7)
    d = ImageDraw.Draw(im)
    for i in range(16):
        x = int(i * w / 16)
        d.line((x, 0, x, h), fill=(186, 181, 182), width=1)
        for y in (28, 100):
            d.ellipse((x + 60, y - 2, x + 65, y + 3), fill=(170, 166, 172))
    d.line((0, h - 1, w, h - 1), fill=(186, 181, 182), width=2)
    return im


def strip_corr(w, h):
    x = np.arange(w)
    p = (np.sin(x * 2 * math.pi / 32) * .5 + .5)
    c = np.array(rgb('#C3CEDB')[:3], float) * (1 - p[:, None]) + np.array(rgb('#F0F3F6')[:3], float) * p[:, None]
    return Image.fromarray(np.repeat(c[None], h, 0).astype(np.uint8))


def strip_tile(w, h):
    r = random.Random(8)
    a = Art(w, h, '#EEF4F4', 2)
    cols = ['#BFE4EC', '#CDEBF0', '#B2DCE8', '#D9F1F3', '#C4E6EE', '#A3D3E4']
    for y in range(4):
        for x in range(w // 32):
            c = r.choice(cols)
            if r.random() < .04:
                c = '#7DBFDB'
            a.rect(x * 32 + 1.4, y * 32 + 1.4, x * 32 + 30.6, y * 32 + 30.6, c, r=3)
            a.line([(x * 32 + 5, y * 32 + 5.5), (x * 32 + 18, y * 32 + 5.5)], lum(c, 1.09), 2.2)
    return a.done().convert('RGB')


def planks(w, h, n, cols, gap, seed, joint=(260, 520), grain=5, hi=1.07):
    r = random.Random(seed)
    a = Art(w, h, gap, 2)
    ph = h / n
    for i in range(n):
        y0, x = i * ph, r.uniform(0, 300)
        x0, segs = x, []
        while x < x0 + w - 150:
            l = min(r.uniform(*joint), x0 + w - x)
            if x0 + w - (x + l) < 150:
                l = x0 + w - x
            segs.append((x, l))
            x += l
        for sx, sl in segs:
            c = r.choice(cols)
            gs = [(r.uniform(.12, .86), r.uniform(0, .5), r.uniform(.3, .5), r.choice([.9, .93, 1.06]), r.uniform(-1.3, 1.3)) for _ in range(grain)]
            for dx in (-w, 0, w):
                X = sx + dx
                if X > w or X + sl < 0:
                    continue
                a.rect(X + .8, y0 + .6, X + sl - .8, y0 + ph - 2.4, c, r=1.5)
                a.line([(X + 2, y0 + 2), (X + sl - 2, y0 + 2)], lum(c, hi), 1.6)
                for gy, gx, gl, k, bow in gs:
                    Y = y0 + ph * gy
                    a.line([(X + sl * (gx + gl * t / 5), Y + bow * math.sin(t / 5 * math.pi)) for t in range(6)], lum(c, k), 1.1)
                for e in (6, sl - 6):
                    a.ell(X + e, y0 + ph * .5, 1.5, f=lum(c, .62))
    return a.done().convert('RGB')


def strip_vboard(w, h):
    r = random.Random(41)
    a = Art(w, h, '#A08468', 2)
    n = 54
    for i in range(n):
        c = r.choice(['#EBDDC3', '#E5D6BA', '#F0E3CC', '#E1D1B5', '#E8DABF'])
        x0, x1 = i * w / n, (i + 1) * w / n
        a.rect(x0 + 1.2, 0, x1 - 1.2, h, c)
        a.line([(x0 + 3, 0), (x0 + 3, h)], lum(c, 1.04), 1.8)
        for _ in range(2):
            x = r.uniform(x0 + 8, x1 - 6)
            y = r.uniform(0, h * .6)
            a.line([(x, y), (x + r.uniform(-1, 1), y + h * .35)], lum(c, .94), 1.1)
    return a.done().convert('RGB')


def strip_tileroof(w, h):
    r = random.Random(17)
    a = Art(w, h, '#22305A', 2)
    for row in range(3):
        y = (2 - row) * 64 - 64
        for i in range(-1, w // 64 + 1):
            c = r.choice(['#3A5488', '#355081', '#405C93', '#334C7B'])
            x = i * 64 + (32 if row % 2 else 0)
            if i == -1:
                c = '#3A5488'
            if x + 64 > w:
                c = '#3A5488'
            a.rect(x + 1.5, y - 20, x + 62.5, y + 61, c, r=12)
            a.line([(x + 9, y - 4), (x + 9, y + 46)], lum(c, 1.22), 3.2)
            a.arc(x + 32, y + 42, 17, 20, 160, lum(c, .82), 2)
    return a.done().convert('RGB')


def strip_metal(w, h):
    im = Image.new('RGB', (w, h), rgb('#37527F')[:3])
    im = tint(im, step(smooth(w, h, 40, 51), .5, .8), '#456496', .6)
    d = ImageDraw.Draw(im)
    for i in range(16):
        x = i * w // 16
        d.rectangle((x, 0, x + 2, h), fill=(33, 48, 86))
        d.rectangle((x + 3, 0, x + 5, h), fill=(98, 128, 176))
    return im


def strip_rope(w, h):
    a = Art(w, h, '#FFFFFF', 2)
    cols = ['#E5564B', '#FDFBF7', '#4F97E0', '#FDFBF7']
    for i in range(w // 32):
        a.rect(i * 32 + 1, 0, i * 32 + 31, h, cols[(i // 2) % 4], r=5)
        a.line([(i * 32 + 6, 8), (i * 32 + 26, 8)], '#FFFFFF', 3)
    return a.done().convert('RGB')


def strip_tape(w, h):
    a = Art(w, h, '#FDFBF7', 2)
    for i in range(-1, w // 64 + 1):
        a.poly([(i * 64, h), (i * 64 + 32, h), (i * 64 + 64, 0), (i * 64 + 32, 0)], '#EF8FAE')
    return a.done().convert('RGB')


def make_build():
    im = Image.new('RGB', (2048, 2048))
    f = dict(stone=strip_stone, stone_s=strip_stone_s, plaster=strip_plaster, conc=strip_conc, corr=strip_corr, tile=strip_tile,
             wdeck=lambda w, h: planks(w, h, 6, ['#DDB489', '#D6AB7E', '#E2BC93', '#CFA377', '#D9AF84'], '#7E5B45', 61),
             siding=lambda w, h: planks(w, h, 8, ['#EBC592', '#E4BB86', '#F0CE9F', '#DDB17C', '#E8C08C'], '#A0714E', 62, grain=6, hi=1.1),
             vboard=strip_vboard, tileroof=strip_tileroof, metal=strip_metal, rope=strip_rope, tape=strip_tape)
    for n, px, m, w in A.STRIPS:
        im.paste(f[n](2048, px), (0, A.STRIP[n]['y']))
    return im


# ===================== 地面 =====================
def make_grass(n=1024):
    im = Image.new('RGB', (n, n), rgb('#94C96C')[:3])
    a = smooth(n, n, 46, 71)
    b = smooth(n, n, 18, 72)
    im = tint(im, step(a, .52, .6), '#88BF63', .8)
    im = tint(im, step(1 - a, .6, .68), '#A2D478', .75)
    im = tint(im, step(b, .7, .74), '#7FB65C', .55)
    r = random.Random(73)
    S = 2
    big = im.resize((n * S, n * S), Image.BICUBIC)
    d = ImageDraw.Draw(big)
    for i in range(1500):
        x, y, c = r.uniform(0, n), r.uniform(0, n), r.choice(['#7DB45A', '#83BA5F', '#B4DD8A', '#ABD880', '#78AE58'])
        k = r.uniform(.7, 1.35)
        bl = [(r.uniform(-9, 9) * k, r.uniform(9, 19) * k) for _ in range(r.randint(2, 4))]
        for ox in (-n, 0, n):
            for oy in (-n, 0, n):
                X, Y = x + ox, y + oy
                if not (-30 < X < n + 30 and -30 < Y < n + 30):
                    continue
                for bx, by in bl:
                    d.polygon([((X - 1.7 + bx * .15) * S, Y * S), ((X + 1.7 + bx * .15) * S, Y * S), ((X + bx) * S, (Y - by) * S)], fill=rgb(c)[:3])
    return big.resize((n, n), Image.LANCZOS)


def make_pave(n=1024):
    S = 2
    r = random.Random(81)
    im = Image.new('RGB', (n * S, n * S), rgb('#A79A8E')[:3])
    d = ImageDraw.Draw(im)
    cols = ['#DBCFC1', '#E0D6C9', '#D4C7B9', '#DDCFC5', '#D3CAC3', '#E2D8CC', '#D9CDBE', '#CFC3B7']
    W, H = n / 5, n / 10
    for y in range(10):
        for x in range(5):
            c = r.choice(cols)
            if r.random() < .07:
                c = '#DDBFB6'
            st = [(r.uniform(.08, .6), r.uniform(.2, .8), r.uniform(.2, .35), r.choice([.965, .98, 1.025]), r.choice([10, 16, 22])) for _ in range(3)]
            chip = r.random() < .12
            for ox in (-n, 0):
                X = x * W + (W / 2 if y % 2 else 0) + (ox if x == 4 and y % 2 else 0)
                a, b, t, u = (X + 1.6) * S, (X + W - 1.6) * S, (y * H + 1.6) * S, (y * H + H - 1.6) * S
                d.rounded_rectangle((a, t, b, u), 8, fill=lum(c, .92)[:3])
                d.rounded_rectangle((a, t, b - 4, u - 4), 8, fill=lum(c, 1.05)[:3])
                d.rounded_rectangle((a + 4, t + 4, b - 4, u - 4), 7, fill=rgb(c)[:3])
                for sx, sy, sl, k, wd in st:
                    d.line((a + (b - a) * sx, t + (u - t) * sy, a + (b - a) * (sx + sl), t + (u - t) * sy + 5), fill=lum(c, k)[:3], width=wd)
                if chip:
                    d.polygon([(b, u), (b - 26, u), (b - 12, u - 10), (b, u - 24)], fill=rgb('#A79A8E')[:3])
    im = im.resize((n, n), Image.LANCZOS)
    q = smooth(n, n, 70, 82)
    return tint(im, step(q, .55, .85), '#C6B8C6', .22)


def make_track(n=512):
    S = 2
    im = Image.new('RGB', (n, n), rgb('#C2644C')[:3])
    q = smooth(n, n, 34, 91)
    im = tint(tint(im, step(q, .52, .72), '#B75A45', .8), step(1 - q, .6, .8), '#CC7057', .8).resize((n * S, n * S), Image.BICUBIC)
    d = ImageDraw.Draw(im)
    r = random.Random(92)
    for i in range(2600):
        x, y, s, c = r.uniform(0, n), r.uniform(0, n), r.uniform(.7, 1.7), r.choice(['#AB5341', '#B25946', '#D88469', '#D07A60', '#A44D3C'])
        for ox in (-n, 0, n):
            for oy in (-n, 0, n):
                X, Y = (x + ox) * S, (y + oy) * S
                if -8 < X < n * S + 8 and -8 < Y < n * S + 8:
                    d.ellipse((X - s * S, Y - s * S * .8, X + s * S, Y + s * S * .8), fill=rgb(c)[:3])
    return im.resize((n, n), Image.LANCZOS)


def make_water(n=512):
    r = np.random.default_rng(95)
    pts = r.uniform(0, n, (46, 2))
    yy, xx = np.mgrid[0:n, 0:n].astype(np.float32)
    wob = smooth(n, n, 26, 96)
    X, Y = xx + (wob - .5) * 60, yy + (smooth(n, n, 26, 97) - .5) * 60
    d1 = np.full((n, n), 1e9, np.float32); d2 = d1.copy()
    for px, py in pts:
        dx = np.abs(X - px) % n; dx = np.minimum(dx, n - dx)
        dy = np.abs(Y - py) % n; dy = np.minimum(dy, n - dy)
        d = np.sqrt(dx * dx + dy * dy)
        d2 = np.where(d < d1, d1, np.minimum(d2, d)); d1 = np.minimum(d1, d)
    e = d2 - d1
    im = Image.new('RGB', (n, n), rgb('#6FD3E6')[:3])
    im = tint(im, step(smooth(n, n, 50, 98), .5, .8), '#5BC3DE', .8)
    im = tint(im, 1 - step(e, 3, 13), '#A8EDF3', .75)
    return tint(im, 1 - step(e, 1, 4.5), '#F2FFFF', .9)


def make_court():
    im = Image.new('RGB', A.SIZES['court'], rgb('#C9C2BE')[:3])
    flat = dict(white='#FBF8F1', tblue='#5E9FD3', tgreen='#6DB28D', bbase='#7D8BC6', bkey='#F2A9BF', bring='#94A2D8', rubber='#5B6076', conc='#D6D2CD',
                band='#C39C8E', navy='#3B5488', pink='#F1B6C8', cream='#EFE3CE', pooldeck='#E6E9E6', poolin='#9FE0EC', poolline='#3E7FC0',
                gravel='#D8CCB8', yellow='#F4CF5B', brick='#C98672', lane='#FBF8F1', trackd='#A9533F', sky='#A9D2F0')
    for n, c in flat.items():
        x, y, w, h = A.RECT['court'][n]
        im.paste(rgb(c)[:3], (x - 2, y - 2, x + w + 2, y + h + 2))
    r = random.Random(5)
    # 沙坑：耙纹加落地的坑
    x, y, w, h = A.RECT['court']['sand']
    a = Art(w, h, '#EED9A9', 2)
    for i in range(70):                                               # 一团一团的明暗
        X, Y, s = r.uniform(0, w), r.uniform(0, h), r.uniform(10, 30); a.ell(X, Y, s * 1.5, s * .8, lum('#EED9A9', r.choice([.972, .982, 1.018, 1.03])))
    for i in range(int(w / 9)):                                       # 耙子横着拉，一把五齿，每把错开一点
        X, y0, y1 = i * 9 + r.uniform(-3, 3), r.uniform(-.1, .3) * h, r.uniform(.6, 1.1) * h; k = r.uniform(-7, 7); c = lum('#EED9A9', r.choice([.93, .945, 1.05]))
        for j in range(3): a.line([(X + j * 3 + k * math.sin(t / 8 * 3.1), y0 + (y1 - y0) * t / 8) for t in range(9)], c, .9)
    for i in range(900):
        X, Y, s = r.uniform(0, w), r.uniform(0, h), r.uniform(.5, 1.3); a.ell(X, Y, s, s, lum('#EED9A9', r.choice([.86, .9, 1.07])))
    for cx, cy, s in ((w * .34, h * .45, 26), (w * .38, h * .62, 22), (w * .62, h * .5, 20), (w * .2, h * .3, 14)):
        a.ell(cx, cy, s * 1.2, s * .8, '#F7E7C2'); a.ell(cx + 2, cy + 2, s, s * .62, '#D5BC8B'); a.ell(cx + 4, cy + 4, s * .7, s * .4, '#C9AE7E')
    im.paste(a.done().convert('RGB'), (x, y))
    x, y, w, h = A.RECT['court']['soil']
    a = Art(w, h, '#8A6149', 2)
    for i in range(420):
        X, Y, s = r.uniform(0, w), r.uniform(0, h), r.uniform(1.2, 4)
        a.ell(X, Y, s * 1.3, s, r.choice(['#7A543F', '#99705A', '#74503C', '#A27B62']))
    im.paste(a.done().convert('RGB'), (x, y))
    x, y, w, h = A.RECT['court']['dirt']
    q = smooth(w, h, 20, 77)
    t = tint(tint(Image.new('RGB', (w, h), rgb('#CDB48D')[:3]), step(q, .5, .7), '#BFA47C', .7), step(1 - q, .6, .8), '#DBC49F', .8)
    im.paste(t, (x, y))
    return im


# ===================== 图案 =====================
def ball(a, x, y, r, kind):
    if kind == 'soccer':
        a.ell(x, y, r, f='#FFFFFF', o=INK, w=r * .09)
        for i in range(6):
            t = math.radians(i * 60 + 10)
            px, py, q = (x, y, .3) if i == 5 else (x + r * .78 * math.cos(math.radians(i * 72 - 90)), y + r * .78 * math.sin(math.radians(i * 72 - 90)), .2)
            a.poly([(px + r * q * math.cos(math.radians(k * 72 - 90)), py + r * q * math.sin(math.radians(k * 72 - 90))) for k in range(5)], INK)
            if i < 5:
                a.line([(x + r * .28 * math.cos(math.radians(i * 72 - 90)), y + r * .28 * math.sin(math.radians(i * 72 - 90))), (px, py)], INK, r * .07)
    elif kind == 'basket':
        a.ell(x, y, r, f='#F08A3C', o=INK, w=r * .09)
        a.line([(x - r, y), (x + r, y)], INK, r * .07); a.line([(x, y - r), (x, y + r)], INK, r * .07)
        a.arc(x - r * 1.25, y, r * .95, -48, 48, INK, r * .07); a.arc(x + r * 1.25, y, r * .95, 132, 228, INK, r * .07)
    else:
        a.ell(x, y, r, f='#DDEB55', o=INK, w=r * .09)
        a.arc(x - r * 1.1, y, r * .8, -50, 50, '#FFFFFF', r * .12); a.arc(x + r * 1.1, y, r * .8, 130, 230, '#FFFFFF', r * .12)


def runner(a, x, y, s, c, pose=0):
    """跑步剪影，s=身高。"""
    P = {0: dict(h=(.1, -.44), n=(.07, -.33), hip=(0, 0), k1=(.22, .1), f1=(.12, .36), k2=(-.1, .24), f2=(-.38, .3), e1=(.24, -.12), w1=(.38, -.26), e2=(-.16, -.14), w2=(-.06, .04)),
         1: dict(h=(.02, -.46), n=(0, -.35), hip=(0, 0), k1=(.12, .26), f1=(.06, .5), k2=(-.14, .24), f2=(-.2, .5), e1=(.2, -.42), w1=(.26, -.64), e2=(-.2, -.2), w2=(-.3, -.02)),
         2: dict(h=(.04, -.46), n=(.02, -.35), hip=(-.04, 0), k1=(.2, .2), f1=(.3, .46), k2=(-.18, .22), f2=(-.34, .46), e1=(.22, -.3), w1=(.42, -.4), e2=(-.16, -.16), w2=(-.02, -.04))}[pose]
    q = lambda k: (x + P[k][0] * s, y + P[k][1] * s)
    w = s * .1
    for seg in (('hip', 'k2', 'f2'), ('hip', 'k1', 'f1')):
        a.line([q(k) for k in seg], c, w)
    for seg in (('n', 'e1', 'w1'), ('n', 'e2', 'w2')):
        a.line([q(k) for k in seg], c, w * .72)
    a.line([q('n'), q('hip')], c, w * 1.5)
    hx, hy = q('h')
    a.ell(hx, hy, s * .085, f=c)
    return q


def tape_corners(a, w, h, c):
    for x, y, t in ((8, 8, -35), (w - 8, 8, 35), (8, h - 8, 35), (w - 8, h - 8, -35)):
        dx, dy = math.cos(math.radians(t)), math.sin(math.radians(t))
        a.poly([(x - 20 * dx - 7 * dy * -1, y - 20 * dy - 7 * dx), (x + 20 * dx + 7 * dy, y + 20 * dy - 7 * dx),
                (x + 20 * dx - 7 * dy, y + 20 * dy + 7 * dx), (x - 20 * dx - 7 * dy, y - 20 * dy + 7 * dx)], c)


def board(kind, w, h):
    a = Art(w, h, '#FCF7EA', 3)
    r = random.Random(kind)
    W, cx = w, w / 2
    if kind == 'music':
        a.rect(0, 0, w, h, '#F7B9CC')
        for i in range(14):
            t0, t1 = math.radians(i * 360 / 14), math.radians((i + .5) * 360 / 14)
            a.poly([(cx, 235), (cx + 420 * math.cos(t0), 235 + 420 * math.sin(t0)), (cx + 420 * math.cos(t1), 235 + 420 * math.sin(t1))], '#FBD0DC')
        a.line([(150, 130), (108, 214)], INK, 19); a.line([(150, 130), (108, 214)], '#E3B57F', 11)
        a.poly([(143, 112), (166, 124), (156, 142), (136, 130)], '#D9484F', INK, 4)
        a.poly([(118, 196), (142, 214), (140, 244), (120, 262), (124, 296), (92, 318), (56, 302), (48, 268), (72, 246), (78, 218), (98, 204)], '#D9484F', INK, 5)
        a.ell(90, 262, 15, f='#FCF7EA', o=INK, w=3); a.line([(74, 284), (92, 296)], INK, 5); a.line([(148, 138), (84, 288)], '#FFFFFF', 1.6)
        for x, y in ((38, 150), (190, 214), (184, 292)):
            a.ell(x, y, 9, 7, INK); a.line([(x + 8, y), (x + 8, y - 34), (x + 24, y - 26)], INK, 4)
        a.hand(cx, 52, '轻音部', 58, '#FFFFFF', '#C93A6A', 6)
        a.hand(cx, 336, '缺一个鼓手！', 31, '#C93A6A', '#FFFFFF', 4)
        a.hand(cx, 372, '会打拍子就行 · 社团楼1F', 17, INK, rot=2)
    elif kind == 'ai':
        a.rect(0, 0, w, h, '#22304E')
        for y in range(0, h, 9):
            a.line([(0, y), (w, y)], '#263659', 2)
        a.rect(14, 14, w - 14, h - 14, None, '#3FBF7F', 3, r=10)
        a.rect(48, 128, 180, 238, '#D9F5E5', INK, 5, r=18); a.rect(60, 142, 168, 208, '#1D2A45', r=10)
        a.ell(92, 172, 9, 13, '#5FE39F'); a.ell(136, 172, 9, 13, '#5FE39F'); a.arc(114, 184, 14, 25, 155, '#5FE39F', 4)
        a.line([(114, 128), (114, 104)], '#D9F5E5', 5); a.ell(114, 98, 9, f='#F6C6D6', o=INK, w=3)
        a.rect(74, 238, 154, 262, '#B9E6CD', INK, 4, r=6); a.line([(48, 180), (22, 206), (34, 226)], '#D9F5E5', 7); a.line([(180, 180), (204, 158), (208, 134)], '#D9F5E5', 7)
        a.hand(cx, 56, '电脑部', 56, '#5FE39F', '#13203A', 5)
        a.text(28, 282, '> 招新中 _', 23, '#5FE39F', 'lm')
        a.text(28, 309, '> 不会写代码', 20, '#D9F5E5', 'lm'); a.text(28, 332, '  也可以来', 20, '#D9F5E5', 'lm')
        a.text(28, 358, '> 会重启就行', 19, '#F6C6D6', 'lm')
    elif kind == 'astro':
        a.grad('#1F2B5E', '#6A5FA8')
        for _ in range(70):
            a.ell(r.uniform(4, w - 4), r.uniform(4, h * .72), r.uniform(.6, 1.9), f='#FFF6D8')
        for x, y, s in ((36, 118, 8), (196, 96, 7), (176, 176, 5), (58, 214, 5)):
            a.star(x, y, s, '#FFE48A', 4, .3)
        a.ell(152, 146, 32, f='#F2C48E')
        for dy, c in ((-16, '#E3A673'), (-3, '#F8DDB4'), (9, '#DE9A68'), (19, '#EFC08A')):
            q = math.sqrt(max(0, 32 ** 2 - dy ** 2)) - 1
            a.line([(152 - q + 3, 146 + dy), (152 + q - 3, 146 + dy)], c, 6)
        a.ell(164, 156, 7, 4, '#C96F4E')
        a.poly([(28, 268), (118, 218), (130, 240), (40, 292)], '#F5F1E6', INK, 4); a.poly([(116, 212), (142, 200), (156, 226), (130, 242)], '#9CC8EE', INK, 4)
        a.poly([(20, 268), (32, 262), (42, 290), (32, 298)], '#F6C6D6', INK, 3)
        for x in (52, 84, 112):
            a.line([(82, 262), (x, 330)], INK, 6)
        a.hand(cx, 50, '天文部', 56, '#FFE48A', '#141C44', 5)
        a.hand(cx, 346, '今晚看得见木星', 25, '#FFFFFF', '#2A2A66', 3); a.hand(cx, 376, '带外套 · 社团楼3F', 18, '#FFE9B8', rot=2)
    elif kind == 'garden':
        a.rect(0, 0, w, h, '#DDF0BE')
        for i in range(-3, 14):
            a.poly([(i * 34, 0), (i * 34 + 15, 0), (i * 34 + 15 + 60, h), (i * 34 + 60, h)], '#D2E9AE')
        a.poly([(cx - 58, 188), (cx - 40, 160), (cx, 150), (cx + 40, 160), (cx + 58, 188), (cx + 44, 246), (cx, 292), (cx - 44, 246)], '#E5475B', INK, 5)
        for x, y in ((-32, 190), (0, 184), (32, 190), (-20, 216), (18, 216), (0, 244), (-36, 214), (36, 214), (-14, 262), (12, 262)):
            a.ell(cx + x, y, 2.6, 4.2, '#FFE9A8')
        for t in (-62, -30, 0, 30, 62):
            q = math.radians(t - 90)
            a.poly([(cx + 5, 158), (cx + 34 * math.cos(q) + 8, 158 + 34 * math.sin(q)), (cx + 48 * math.cos(q), 158 + 44 * math.sin(q)), (cx + 34 * math.cos(q) - 8, 158 + 34 * math.sin(q)), (cx - 5, 158)], '#4E9E57', INK, 3)
        a.line([(cx, 128), (cx + 6, 104)], '#4E9E57', 6)
        a.flower(36, 128, 20, '#FFFFFF'); a.flower(196, 268, 18, '#FFFFFF'); a.flower(32, 276, 14, '#F6C6D6')
        a.hand(cx, 52, '园艺部', 58, '#FFFFFF', '#3E8A4C', 6)
        a.hand(cx, 324, '草莓熟了', 38, '#D93A50', '#FFFFFF', 4); a.hand(cx, 366, '入部送一颗 · 请勿偷吃', 18, '#2F6E42', rot=2)
    elif kind == 'news':
        a.rect(0, 0, w, h, '#F3E9D2')
        a.rect(12, 86, w - 12, 90, INK); a.rect(12, 94, w - 12, 96, INK)
        for y in range(236, 316, 9):
            for x0 in (16, 84, 152):
                a.line([(x0, y), (x0 + r.uniform(44, 58), y)], '#B9AC94', 3)
        a.rect(34, 116, 194, 222, '#5E6C8E', INK, 5, r=12); a.rect(78, 102, 138, 122, '#5E6C8E', INK, 4, r=5); a.rect(150, 126, 184, 140, '#F9D350', INK, 3, r=3)
        a.ell(112, 170, 40, f='#D8DEEA', o=INK, w=5); a.ell(112, 170, 27, f='#2F3D60', o=INK, w=3); a.ell(102, 159, 8, 7, '#FFFFFF')
        a.hand(cx, 46, '新闻部', 58, '#2F3D60', '#F9D350', 5)
        a.rect(0, 306, w, 352, '#D9484F'); a.hand(cx, 329, '头条在找你', 36, '#FFFFFF', '#8E2A34', 2)
        a.hand(cx, 374, '招 记者 · 摄影 · 校对', 18, INK, rot=2)
    elif kind == 'ghost':
        a.grad('#2C2148', '#6B4A86')
        for x, y, s in ((40, 120, 30), (178, 236, 38), (24, 260, 24), (204, 132, 22)):
            for k in range(3):
                a.arc(x, y, s - k * 8, 0, 300, '#5A4278', 3)
        a.poly([(66, 262), (62, 190), (72, 150), (100, 126), (132, 126), (160, 152), (168, 194), (164, 268), (148, 252), (132, 270), (114, 252), (98, 272), (82, 250)], '#FBF8FF', INK, 5)
        a.ell(98, 178, 8, 12, INK); a.ell(134, 178, 8, 12, INK); a.ell(116, 206, 11, 14, '#E5668C', INK, 3)
        a.ell(84, 200, 9, 5, '#F6C6D6'); a.ell(149, 200, 9, 5, '#F6C6D6')
        for x in (34, 196):
            a.rect(x - 7, 282, x + 7, 318, '#FDF3DA', INK, 3); a.poly([(x, 256), (x + 8, 272), (x, 282), (x - 8, 272)], '#FFC84A', INK, 2)
        a.hand(cx, 42, '怪谈研究会', 38, '#E9D8FF', '#1A1230', 5); a.hand(cx, 92, '凌晨三点', 34, '#FFC84A', '#1A1230', 4)
        a.hand(cx, 334, '你听见了吗', 33, '#FFFFFF', '#1A1230', 3); a.hand(cx, 374, '胆小者优先 · 3F 最里面', 17, '#E9D8FF', rot=2)
    elif kind == 'run':
        a.rect(0, 0, w, h, '#A8D6F3')
        a.ell(178, 128, 34, f='#FFE48A')
        for i in range(5):
            a.poly([(-10, 300 + i * 22), (w + 10, 262 + i * 22), (w + 10, 284 + i * 22), (-10, 322 + i * 22)], '#C8654F' if i % 2 == 0 else '#BF5D48')
            a.line([(-10, 300 + i * 22), (w + 10, 262 + i * 22)], '#FFFFFF', 3)
        runner(a, 118, 212, 168, '#30477A')
        a.rect(98, 170, 138, 196, '#FFFFFF', INK, 2, r=3); a.text(118, 183, '07', 20, '#D9484F')
        a.hand(cx, 50, '田径部', 58, '#FFFFFF', '#2F6FB4', 6)
        a.hand(cx, 336, '终点不是线', 34, '#FFFFFF', '#8E3A2C', 4); a.hand(cx, 374, '放学后 操场见', 22, '#FFF3C9', '#8E3A2C', 2, rot=2)
    elif kind == 'soccer':
        a.rect(0, 0, w, h, '#7CC46E')
        for i in range(0, 8, 2):
            a.rect(0, i * 50, w, i * 50 + 50, '#8BD07B')
        a.line([(30, 262), (70, 216), (96, 236)], '#FFFFFF', 5)
        for i, (x, y) in enumerate(((26, 268), (44, 246), (60, 228))):
            a.ell(x, y, 5 + i, f='#FFFFFF')
        ball(a, 132, 186, 62, 'soccer')
        a.hand(cx, 52, '足球部', 58, '#FFFFFF', '#2F7A46', 6)
        a.hand(cx, 300, '还差两个人', 36, '#FFFFFF', '#2F7A46', 4); a.hand(cx, 340, '就能踢满全场', 28, '#FFF3A8', '#2F7A46', 3); a.hand(cx, 376, '鞋可以借', 20, INK, rot=2)
    elif kind == 'tennis':
        a.rect(0, 0, w, h, '#EAF3A6')
        a.poly([(0, 240), (w, 160), (w, h), (0, h)], '#8CC7E8'); a.line([(0, 240), (w, 160)], '#FFFFFF', 7)
        a.line([(150, 244), (186, 318)], INK, 17); a.line([(150, 244), (186, 318)], '#D9484F', 10)
        a.ell(116, 178, 52, 66, '#FFFFFF', INK, 5)
        for i in range(-4, 5):
            q = math.sqrt(max(0, 1 - (i / 4.6) ** 2))
            a.line([(116 + i * 11, 178 - 62 * q), (116 + i * 11, 178 + 62 * q)], '#B8C4D6', 1.6); a.line([(116 - 48 * q, 178 + i * 14), (116 + 48 * q, 178 + i * 14)], '#B8C4D6', 1.6)
        a.ell(116, 178, 52, 66, None, None); a.d.ellipse(((116 - 53) * 3, (178 - 67) * 3, (116 + 53) * 3, (178 + 67) * 3), outline=rgb('#D9484F'), width=24)
        ball(a, 190, 126, 22, 'tennis')
        a.hand(cx, 52, '网球部', 58, '#FFFFFF', '#3E8A4C', 6); a.hand(cx, 342, '球拍可以借', 34, '#FFFFFF', '#2F6FB4', 4); a.hand(cx, 378, '捡球的也算部员', 19, INK, rot=2)
    elif kind == 'basket':
        a.rect(0, 0, w, h, '#FFD9A6')
        a.rect(56, 108, 176, 186, '#FFFFFF', INK, 5, r=5); a.rect(92, 134, 140, 170, None, '#D9484F', 4)
        a.ell(116, 196, 34, 9, None, '#E5664A', 6)
        for i in range(7):
            a.line([(86 + i * 10, 200), (94 + i * 7.5, 244)], '#FFFFFF', 3)
        ball(a, 156, 262, 40, 'basket')
        a.hand(cx, 52, '篮球部', 58, '#FFFFFF', '#D9622E', 6); a.hand(cx, 336, '三对三 随时开打', 28, '#D9484F', '#FFFFFF', 3); a.hand(cx, 374, '输的人去买水', 21, INK, rot=2)
    else:
        a.grad('#D7F4F8', '#7FD2E6')
        for k in range(5):
            y = 210 + k * 34
            a.poly([(0, h)] + [(x, y + 9 * math.sin(x / 19 + k)) for x in range(0, w + 6, 6)] + [(w, h)], mix('#6CC7E2', '#2F86C4', k / 4))
        a.arc(114, 196, 62, 180, 360, INK, 8); a.ell(84, 168, 30, 22, '#30477A', INK, 5); a.ell(148, 168, 30, 22, '#30477A', INK, 5); a.line([(112, 166), (120, 166)], INK, 7)
        a.line([(72, 160), (84, 154)], '#FFFFFF', 5); a.line([(136, 160), (148, 154)], '#FFFFFF', 5)
        a.hand(cx, 52, '游泳部', 58, '#FFFFFF', '#2F6FB4', 6); a.hand(cx, 300, '六月开池', 40, '#FFFFFF', '#1F5C9C', 4); a.hand(cx, 350, '现在先练憋气', 28, '#FFF3C9', '#1F5C9C', 3)
    a.warp(.8, 16, len(kind) * 7)
    tape_corners(a, w, h, '#FFFFFFB0' and rgb('#FFF6D8', 210))
    return a.done()


NAMES = dict(music='轻音部', ai='电脑部', astro='天文部', garden='园艺部', news='新闻部', ghost='怪谈研究会', run='田径部', soccer='足球部', craft='手工部', store='储物间')
CLUBC = dict(music=('#F29AB6', '#FFFFFF', '#B23A66'), ai=('#22304E', '#5FE39F', '#13203A'), astro=('#3B4A8E', '#FFE48A', '#1C2550'), garden=('#8CCB7A', '#FFFFFF', '#2F7A46'),
             news=('#F9D350', '#2F3D60', '#FFF6D8'), ghost=('#5A4278', '#F3E8FF', '#2C2148'), run=('#7CBDEB', '#FFFFFF', '#2F6FB4'), soccer=('#FFFFFF', '#3E8A4C', '#CDEBC4'))


def banner(kind, w, h):
    bg, fg, sh = CLUBC[kind]
    a = Art(w, h, bg, 3)
    for i in range(-2, 14):
        a.poly([(i * 40, 0), (i * 40 + 18, 0), (i * 40 - 22, h), (i * 40 - 40, h)], lum(bg, 1.06 if sum(rgb(bg)[:3]) < 700 else .97))
    t = NAMES[kind]
    a.hand(w / 2, h * .47, t, 62 if len(t) < 4 else 50, fg, sh, 5, gap=1.12)
    a.rect(0, h - 13, w, h, sh); a.rect(0, 0, w, 7, sh)
    m, s = (34, 19) if len(t) < 5 else (22, 13)
    for x in (m, w - m):
        a.flower(x, h * .46, s, '#FFFFFF' if kind != 'soccer' else '#F6C6D6', rot=.3)
    return a.done()


def plaque(kind, w, h):
    a = Art(w, h, '#E6C79C', 3)
    a.rect(0, 0, w, h, '#E9CDA4', '#8A5E40', 5, r=4)
    for y in (18, 34, 50):
        a.line([(10, y + (y % 3)), (w * .55, y), (w - 10, y + 2)], '#DDBB8D', 2)
    t = NAMES[kind]
    a.text(w / 2, h * .47, t, 40 if len(t) < 5 else 36, INK, face=SERIF)
    for x in (11, w - 11):
        a.ell(x, h / 2, 3, f='#8A5E40')
    return a.done()


def bib(i, w, h):
    c = [('#FFDB52', '#3A3452'), ('#5199E2', '#FFFFFF'), ('#F48FB1', '#FFFFFF')][i % 3]
    a = Art(w, h, c[0], 3)
    a.rect(0, 0, w, 6, lum(c[0], .86)); a.rect(0, h - 6, w, h, lum(c[0], .86)); a.rect(0, 0, 5, h, lum(c[0], .86)); a.rect(w - 5, 0, w, h, lum(c[0], .86))
    a.text(w / 2, 24, '潜川', 15, c[1])
    a.text(w / 2, h * .62, str(i), 58, c[1], stroke=1.2)
    return a.done()


def crest(w, h):
    a = Art(w, h, None, 3)
    c = w / 2
    a.ell(c, c, c - 3, f='#30477A'); a.ell(c, c, c - 9, f='#F8F5EF'); a.ell(c, c, c - 15, f='#30477A')
    a.flower(c, c - 14, 74, '#F6C6D6', '#FBE58A', -math.pi / 2)
    for k, col in enumerate(('#9CC8EE', '#F8F5EF', '#6FAFE2')):
        pts = [(x, c + 42 + k * 20 + 9 * math.sin(x / 15 + k * 1.4)) for x in range(24, w - 22, 4)]
        a.line([p for p in pts if (p[0] - c) ** 2 + (p[1] - c) ** 2 < (c - 24) ** 2], col, 8)
    return a.done()


def menu(w, h):
    a = Art(w, h, '#2F5448', 3)
    a.rect(0, 0, w, h, '#2F5448', '#A9774E', 12, r=3)
    n = smooth(w * 3, h * 3, 60, 7)
    a.im = tint(a.im, step(n, .5, .8), '#3D6557', .8).convert('RGBA'); a.d = ImageDraw.Draw(a.im)
    a.hand(w / 2, 42, '今日菜单', 40, '#FFE9A8', rot=4)
    a.line([(34, 72), (w - 34, 70)], '#EAF2E8', 2.5)
    a.hand(w / 2, 104, '今日：', 30, '#FFFFFF', rot=3)
    a.hand(w / 2, 142, '白米饭无限续', 41, '#FFFFFF', rot=3)
    a.line([(28, 172), (w * .4, 168), (w - 28, 173)], '#F6A9C0', 4)
    # 一大碗饭
    a.ell(w / 2, 226, 60, 36, '#FFFFFF'); a.ell(w / 2 - 20, 208, 24, 16, '#FFFFFF'); a.ell(w / 2 + 22, 210, 22, 15, '#FFFFFF')
    a.poly([(w / 2 - 70, 230), (w / 2 + 70, 230), (w / 2 + 44, 272), (w / 2 - 44, 272)], '#7DB9E6'); a.rect(w / 2 - 26, 270, w / 2 + 26, 278, '#7DB9E6')
    a.line([(w / 2 - 56, 244), (w / 2 + 56, 244)], '#FFFFFF', 4)
    for x in (-30, 0, 30):
        a.line([(w / 2 + x + 5 * math.sin(t), 188 - t * 5) for t in range(6)], '#DCE9E4', 3)
    for i, (t, p) in enumerate((('咖喱饭', '480'), ('番茄鸡蛋面', '420'), ('炸猪排定食', '620'))):
        a.text(30, 302 + i * 26, t, 20, '#F3F7F0', 'lm'); a.text(w - 30, 302 + i * 26, p + ' token', 17, '#FFE9A8', 'rm')
    a.star(38, 40, 12, '#F6A9C0'); a.star(w - 38, 44, 10, '#9CC8EE')
    a.warp(.7, 12, 3)
    a.rect(0, 0, w, h, None, '#A9774E', 12, r=3); a.rect(9, 9, w - 9, h - 9, None, '#8A5E40', 2)
    return a.done()


def gate_plaque(w, h, t, small=None):
    a = Art(w, h, '#3C4763', 3)
    a.rect(0, 0, w, h, '#39476A', '#E0B860', 5, r=2); a.rect(9, 9, w - 9, h - 9, None, '#C99E48', 1.6)
    n = len(t)
    s = min(58, (h - 60) / (n * 1.12))
    for i, c in enumerate(t):
        if c != ' ':
            a.text(w / 2, h / 2 + (i - (n - 1) / 2) * s * 1.12, c, s, '#F6DFA4', face=SERIF)
    return a.done()


def mural(kind, w, h):
    bg, fg = dict(run=('#F6C6D6', '#30477A'), ball=('#9CC8EE', '#FFFFFF'), hoop=('#F9D350', '#30477A'), racket=('#A9DDB8', '#FFFFFF'), swim=('#8FDCE8', '#30477A'))[kind]
    a = Art(w, h, bg, 3)
    for i in range(-1, 6):
        a.poly([(i * 70, h), (i * 70 + 34, h), (i * 70 + 34 + 60, 0), (i * 70 + 60, 0)], mix(bg, '#FFFFFF', .22))
    if kind == 'run':
        for k, x in enumerate((70, 156, 240)):
            runner(a, x, 104, 150, mix(fg, bg, [.0, .28, .5][2 - k]))
    elif kind == 'ball':
        runner(a, 116, 104, 158, fg, 2); ball(a, 232, 158, 26, 'soccer')
    elif kind == 'hoop':
        runner(a, 104, 120, 156, fg, 1); ball(a, 150, 26, 22, 'basket'); a.rect(236, 30, 244, 110, fg); a.ell(214, 98, 24, 6, None, fg, 5)
    elif kind == 'racket':
        runner(a, 118, 122, 136, fg, 2); a.line([(173, 70), (194, 58)], fg, 7); a.ell(214, 46, 25, 19, None, fg, 6); [a.line([(214 + d, 32), (214 + d, 60)], fg, 1.4) for d in (-10, 0, 10)]; [a.line([(196, 46 + d), (232, 46 + d)], fg, 1.4) for d in (-7, 2)]; ball(a, 268, 84, 11, 'tennis')
    else:
        for k in range(3):
            y = 128 + k * 30
            a.poly([(0, h)] + [(x, y + 8 * math.sin(x / 20 + k)) for x in range(0, w + 6, 6)] + [(w, h)], mix('#6CC7E2', '#3F8FCC', k / 2))
        a.ell(170, 112, 17, f=fg); a.line([(170, 128), (96, 136)], fg, 26); a.line([(150, 122), (188, 74), (228, 96)], fg, 14)
    return a.done()


def poster(k, w, h):
    a = Art(w, h, '#FCF7EA', 3)
    if k == 'a':
        a.rect(0, 0, w, h, '#F6C6D6'); a.flower(w / 2, 104, 50, '#FFFFFF', rot=.2)
        a.hand(w / 2, 34, '社团招新', 31, '#FFFFFF', '#C9507A', 4); a.text(w / 2, 172, '4.6 → 4.24', 22, '#8E3457'); a.text(w / 2, 194, '楼前空地', 14, '#8E3457')
    elif k == 'b':
        a.rect(0, 0, w, h, '#9CC8EE'); a.poly([(0, 130), (w, 90), (w, h), (0, h)], '#C8654F'); a.line([(0, 150), (w, 110)], '#FFFFFF', 3); a.line([(0, 176), (w, 136)], '#FFFFFF', 3)
        runner(a, 74, 106, 96, '#30477A'); a.hand(w / 2, 28, '春季运动会', 26, '#FFFFFF', '#2F6FB4', 3); a.text(w / 2, 190, '5.23 六', 22, '#FFFFFF')
    elif k == 'c':
        a.rect(0, 0, w, h, '#FFF1C9'); a.ell(75, 104, 40, 22, '#FFFFFF', INK, 2); a.poly([(28, 108), (122, 108), (104, 142), (46, 142)], '#E5664A', INK, 3)
        a.hand(w / 2, 34, '新米上市', 31, '#D9484F'); a.text(w / 2, 170, '食堂', 24, INK); a.text(w / 2, 194, '一粒都不要剩', 14, INK)
    elif k == 'd':
        a.rect(0, 0, w, h, '#FFFFFF', '#6FAFE2', 6); a.hand(w / 2, 32, '失物招领', 28, '#2F6FB4')
        a.rect(49, 74, 103, 134, '#F9D350', INK, 3, r=6); a.arc(76, 74, 13, 180, 360, INK, 4)
        a.text(w / 2, 152, '一把黄色的伞', 16, INK); a.text(w / 2, 174, '两只左手手套', 16, INK); a.text(w / 2, 196, '→ 学生会室', 14, '#D9484F')
    elif k == 'e':
        a.grad('#30477A', '#8E7CC0'); a.star(40, 62, 9, '#FFE48A', 4, .3); a.star(110, 80, 7, '#FFE48A', 4, .3); t0 = -33.7; a.poly([(76 + 26 * math.cos(math.radians(q)), 100 + 26 * math.sin(math.radians(q))) for q in np.linspace(t0 + 65.8, t0 + 294.2, 40)] + [(88 + 24 * math.cos(math.radians(q)), 92 + 24 * math.sin(math.radians(q))) for q in np.linspace(t0 + 261, t0 + 99, 28)], '#FFE9B8')      # 月牙
        a.hand(w / 2, 32, '共生计划', 29, '#FFFFFF'); a.text(w / 2, 158, '欢迎 AI 同学', 19, '#FFFFFF'); a.text(w / 2, 184, '一起上体育课', 17, '#F6C6D6')
    else:
        a.rect(0, 0, w, h, '#BFE8CF'); ball(a, 76, 106, 36, 'basket'); a.hand(w / 2, 34, '3 对 3', 36, '#2F6E52', '#FFFFFF', 3); a.text(w / 2, 166, '每周五 放学后', 17, '#2F6E52'); a.text(w / 2, 190, '缺人就喊一声', 15, '#2F6E52')
    a.rect(0, 0, w, h, None, '#FFFFFF', 3)
    return a.done()


def misc(n, w, h):
    if n == 'hang_a':
        a = Art(w, h, '#30477A', 3); a.rect(0, 0, w, 9, '#F6C6D6'); a.rect(0, h - 9, w, h, '#F6C6D6')
        a.hand(w / 2, h / 2, '欢迎新生！', 78, '#FFFFFF', '#1D2C52', 3, gap=1.04); a.flower(36, h / 2, 27, '#F6C6D6'); a.flower(w - 36, h / 2, 27, '#F6C6D6', rot=.5)
    elif n == 'hang_b':
        a = Art(w, h, '#F29AB6', 3); a.hand(w / 2, 48, '轻音部 LIVE', 50, '#FFFFFF', '#B23A66', 4); a.hand(w / 2, 102, '4.24 放学后 楼前空地', 27, '#FFF3C9', rot=2)
    elif n == 'hang_c':
        a = Art(w, h, '#F9D350', 3); a.hand(w / 2, 46, '新闻部日报', 48, '#2F3D60', '#FFFFFF', 3); a.hand(w / 2, 100, '第 1024 期 今天也有头条', 26, '#B63E44', rot=2)
    elif n == 'poolsign':
        a = Art(w, h, '#FFFFFF', 3); a.rect(0, 0, w, h, '#FFFFFF', '#3F7FC8', 9, r=8); a.rect(9, 9, w - 9, 78, '#3F7FC8'); a.text(w / 2, 45, '泳池未开放', 44, '#FFFFFF')
        a.text(w / 2, 112, '六月开放前请勿翻越围栏', 21, INK); a.text(w / 2, 144, '水很满 也很凉', 21, '#3F7FC8'); a.text(w / 2, 180, '潜川学园 体育组', 17, '#7F8494')
    elif n == 'paperpile':
        a = Art(w, h, '#FBF6E6', 3); a.text(w / 2, 20, '潜川日报', 25, INK, face=SERIF); a.rect(8, 38, w - 8, 41, INK); a.rect(12, 50, 62, 96, '#9FB3CF')
        for y in range(52, 150, 8):
            a.line([(68 if y < 100 else 12, y), (w - 12, y)], '#B9AC94', 2.4)
    elif n == 'screen':
        a = Art(w, h, '#13203A', 3); a.text(10, 16, '> hello, 新同学', 14, '#5FE39F', 'lm'); a.text(10, 38, '> 报名表已打开', 14, '#5FE39F', 'lm'); a.text(10, 60, '> 姓名：_', 14, '#F6C6D6', 'lm'); a.rect(10, 76, 110, 82, '#3FBF7F')
    elif n == 'crt':
        a = Art(w, h, '#1C3B34', 3); a.ell(38, 40, 7, 10, '#8CF5BE'); a.ell(72, 40, 7, 10, '#8CF5BE'); a.arc(55, 52, 13, 20, 160, '#8CF5BE', 4)
    elif n == 'bracket':
        a = Art(w, h, '#FFFFFF', 3); a.rect(0, 0, w, h, '#FFFFFF', '#30477A', 6); a.text(w / 2, 24, '班级对抗赛', 24, '#30477A')
        for i, t in enumerate(('2年A班', '2年B班', '2年C班', '2年D班')):
            y = 60 + i * 32; a.rect(14, y - 12, 82, y + 12, '#F6C6D6' if i == 2 else '#E3EEF8', r=3); a.text(48, y, t, 15, INK)
            a.line([(82, y), (118, y)], '#D9484F' if i in (0, 2) else '#9BA5B7', 4)
        for y0 in (60, 124):
            a.line([(118, y0), (118, y0 + 32)], '#9BA5B7', 4); a.line([(118, y0 + 16), (168, y0 + 16)], '#D9484F', 4)
        a.line([(168, 76), (168, 140)], '#9BA5B7', 4); a.line([(168, 108), (196, 108)], '#D9484F', 4); a.star(218, 108, 22, '#F9D350')
    elif n == 'wind':
        a = Art(w, h, '#2F7A5E', 3); a.rect(0, 0, w, 7, '#FFFFFF'); a.rect(0, h - 7, w, h, '#FFFFFF'); a.text(w / 2, h / 2, '潜川学园 网球部', 56, '#FFFFFF'); ball(a, 56, h / 2, 27, 'tennis'); ball(a, w - 56, h / 2, 27, 'tennis')
    elif n == 'backboard':
        a = Art(w, h, '#FBFCFE', 3); a.rect(0, 0, w, h, '#FBFCFE', '#30477A', 9); a.rect(94, 62, 178, 132, None, '#E45B50', 8)
    elif n == 'hut':
        a = Art(w, h, '#30477A', 3); a.rect(4, 4, w - 4, h - 4, None, '#F8F5EF', 2.5); a.text(w / 2, h / 2, '器材小屋', 40, '#F8F5EF')
    elif n in ('gd1', 'gd2', 'gd3', 'gd4'):
        a = Art(w, h, '#D9B183', 3); a.rect(0, 0, w, h, '#E3BE92', '#8A5E40', 4, r=5)
        t = dict(gd1='园艺部菜园', gd2='请勿偷吃', gd3='番茄', gd4='草莓')[n]
        a.hand(w / 2, h / 2, t, dict(gd1=36, gd2=36, gd3=38, gd4=38)[n], '#4A2F24' if n != 'gd2' else '#C23A44', rot=3)
    elif n.startswith('arrow'):
        a = Art(w, h, '#30477A', 3); a.rect(4, 4, w - 4, h - 4, None, '#F8F5EF', 2.5, r=3); l = n.endswith('w')
        x = 34 if l else w - 34; q = -1 if l else 1
        a.poly([(x + 18 * q, h / 2), (x, h / 2 - 20), (x, h / 2 - 7), (x - 18 * q, h / 2 - 7), (x - 18 * q, h / 2 + 7), (x, h / 2 + 7), (x, h / 2 + 20)], '#F6C6D6')
        a.text(w / 2 + (24 if l else -24), h / 2, '教学区' if l else '运动场', 42, '#F8F5EF')
    elif n == 'locker':
        a = Art(w, h, '#8FB4D6', 3)
        for i in range(2):
            a.rect(i * 64 + 3, 3, i * 64 + 61, h - 3, '#A3C4E2', '#6E93B8', 3, r=2); a.ell(i * 64 + 50, 66, 3.4, f='#4C4F61')
            for y in (18, 25, 32):
                a.line([(i * 64 + 18, y), (i * 64 + 46, y)], '#6E93B8', 2.4)
    elif n.startswith('mural_'):
        return mural(n[6:], w, h)
    elif n == 'rule':
        a = Art(w, h, '#FFFFFF', 3); a.rect(0, 0, w, h, '#FFFFFF', '#3FBF7F', 6, r=4); a.rect(6, 6, w - 6, 50, '#3FBF7F'); a.text(w / 2, 28, '操场使用须知', 24, '#FFFFFF')
        for i, t in enumerate(('一、跑步靠内道', '二、器材用完归位', '三、下雨别硬撑', '四、19:00 熄灯', '五、AI 同学请充好电', '　　再来跑圈')):
            a.text(16, 78 + i * 29, t, 18, INK if i < 4 else '#2F8A5C', 'lm')
    elif n.startswith('photo'):
        a = Art(w, h, '#FFFFFF', 3); a.rect(5, 5, w - 5, h - 14, '#9CC8EE'); a.rect(5, 42, w - 5, h - 14, '#8CCB7A')
        for i in range(4):
            a.ell(20 + i * 19, 34, 6, f='#F8DAC6'); a.rect(13 + i * 19, 40, 27 + i * 19, 56, ['#30477A', '#E45B50'][n == 'photo2'])
    elif n == 'pennant':
        a = Art(w, h, '#B63E44', 3); a.rect(0, 0, w, h, '#B63E44', '#F6D88D', 6); a.text(w / 2, 36, '市民田径赛', 34, '#F6D88D', face=SERIF); a.text(w / 2, 72, '团体第三', 26, '#FFFFFF', face=SERIF)
    elif n.startswith('changing'):
        m = n.endswith('m'); a = Art(w, h, '#3F7FC8' if m else '#E0688A', 3); a.ell(w / 2, 22, 10, f='#FFFFFF')
        a.poly([(34, 36), (62, 36), (62, 66), (34, 66)] if m else [(40, 36), (56, 36), (68, 68), (28, 68)], '#FFFFFF'); a.line([(41, 64), (41, 86)], '#FFFFFF', 7); a.line([(55, 64), (55, 86)], '#FFFFFF', 7)
    elif n.startswith('towel'):
        c = '#FFFFFF' if n == 'towel1' else '#BFE3F7'; a = Art(w, h, c, 3)
        for y in (16, 26, h - 26, h - 16):
            a.rect(0, y - 3, w, y + 3, '#EF9DB9' if n == 'towel1' else '#3F7FC8')
        if n == 'towel1': a.text(w / 2, h / 2, '必胜', 34, '#E45B50')
    elif n == 'chalkside':
        a = Art(w, h, '#2F5448', 3); a.rect(0, 0, w, h, '#2F5448', '#A9774E', 9); a.hand(w / 2, 46, '本周训练', 34, '#FFE9A8')
        for i, t in enumerate(('周一 基础跑', '周三 接力交棒', '周五 自由（逃）')):
            a.hand(w / 2, 92 + i * 34, t, 24, '#F3F7F0', rot=2)
    elif n == 'rice':
        a = Art(w, h, '#F8F5EF', 3); a.rect(0, 0, w, h, '#F8F5EF', '#C94F45', 6); a.text(w / 2, 46, '镜原米', 44, '#C94F45', face=SERIF); a.text(w / 2, 90, '10 kg · 新米', 19, INK)
    else:
        raise KeyError(n)
    return a.done()


def make_prop():
    im = Image.new('RGBA', A.SIZES['prop'], rgb('#D8D2CC'))
    for n, (x, y, w, h) in A.RECT['prop'].items():
        if n.startswith('bd_'): c = board(n[3:], w, h)
        elif n.startswith('bn_'): c = banner(n[3:], w, h)
        elif n.startswith('pl_'): c = plaque(n[3:], w, h)
        elif n.startswith('ps_'): c = poster(n[3:], w, h)
        elif n.startswith('bib'): c = bib(int(n[3:]), w, h)
        elif n == 'menu': c = menu(w, h)
        elif n == 'crest': c = crest(w, h)
        elif n == 'gate': c = gate_plaque(w, h, '潜川学园 运动场')
        elif n == 'gate2': c = gate_plaque(w, h, '侧门')
        else: c = misc(n, w, h)
        if n == 'crest':
            bg = Image.new('RGBA', (w, h), rgb('#30477A')); bg.alpha_composite(c); c = bg
        # 四周多垫 2 像素同色，远处缩小时不串色
        im.paste(c.resize((w + 4, h + 4), Image.BICUBIC), (x - 2, y - 2)); im.paste(c, (x, y))
    d = ImageDraw.Draw(im)
    for i, (n, c) in enumerate(A.PALETTE.items()):
        x, y = (i % 64) * A.PAL_W, A.PAL_Y + (i // 64) * A.PAL_H
        hi, lo = mix(lum(c, 1.05), '#FFF8E8', .10), mix(lum(c, .90), '#8C7FB8', .10)
        for k in range(A.PAL_H):
            d.line((x, y + k, x + A.PAL_W - 1, y + k), fill=mix(hi, lo, max(0, min(1, (k - 8) / (A.PAL_H - 16)))))
    return im.convert('RGB')


# ===================== 夜里发光的招牌 =====================
def make_sign():
    im = Image.new('RGBA', A.SIZES['sign'], rgb('#30477A'))
    for n, (x, y, w, h) in A.RECT['sign'].items():
        if n == 'score':
            a = Art(w, h, '#1D2946', 2)
            a.rect(8, 8, w - 8, h - 8, None, '#F8F5EF', 4, r=6)
            a.text(w / 2, 48, '潜 川 学 园　运 动 场', 44, '#F6C6D6')
            a.text(w / 2, 92, '春季班级对抗赛 · 足球', 25, '#9CC8EE')
            for cx, t, s, c in ((232, '2年C班', '3', '#5FE39F'), (w - 232, '2年A班', '2', '#FFC84A')):
                a.rect(cx - 170, 122, cx + 170, 392, '#111A30', '#3B4F80', 4, r=8); a.text(cx, 160, t, 46, '#F8F5EF')
                a.text(cx, 284, s, 176, c, stroke=2)
            a.text(w / 2, 240, ':', 120, '#F8F5EF'); a.text(w / 2, 340, '下半场', 30, '#9CC8EE'); a.text(w / 2, 376, '38:15', 38, '#FF8A6E')
            for i in range(17):
                on = i < 11
                a.ell(100 + i * 51, 424, 9, f='#5FE39F' if on else '#2B3A5E')
        elif n == 'canteen':
            a = Art(w, h, '#FFF6E0', 3); a.rect(0, 0, w, h, '#FFF6E0', '#D9775E', 8, r=10); a.text(w / 2 + 34, 58, '潜川食堂', 74, '#C9503F'); a.text(w / 2 + 34, 122, 'QIANCHUAN CANTEEN', 25, '#30477A')
            a.ell(74, 66, 38, 22, '#FFFFFF', '#30477A', 4); a.poly([(26, 72), (122, 72), (104, 112), (44, 112)], '#6FAFE2', '#30477A', 4)
        elif n == 'gym':
            a = Art(w, h, '#F8F5EF', 3); a.rect(0, 0, w, h, '#30477A', '#F6C6D6', 5, r=4); a.text(w / 2, 48, '体育馆', 62, '#F8F5EF'); a.text(w / 2, 98, 'GYMNASIUM', 22, '#9CC8EE')
        elif n == 'club':
            a = Art(w, h, '#E9CDA4', 3); a.rect(0, 0, w, h, '#F1DAB6', '#7A5138', 7, r=5); a.text(w / 2, h * .47, '社团楼', 66, '#4A2F24', face=SERIF)
        elif n == 'field':
            a = Art(w, h, '#30477A', 3); a.rect(0, 0, w, h, '#30477A', '#F8F5EF', 5, r=4); a.text(w / 2, 52, '运 动 场', 66, '#F8F5EF'); a.text(w / 2, 106, 'SPORTS FIELD · 潜川学园', 22, '#F6C6D6')
        elif n == 'clock':
            a = Art(w, h, '#FFFBEF', 3); c = w / 2; a.ell(c, c, c - 1, f='#30477A'); a.ell(c, c, c - 11, f='#FFFBEF')
            for i in range(12):
                t = math.radians(i * 30); q = 9 if i % 3 == 0 else 5
                a.line([(c + (c - 18) * math.sin(t), c - (c - 18) * math.cos(t)), (c + (c - 18 - q * 2.4) * math.sin(t), c - (c - 18 - q * 2.4) * math.cos(t))], '#30477A', q)
        elif n == 'side':
            a = Art(w, h, '#30477A', 3); a.rect(3, 3, w - 3, h - 3, None, '#F8F5EF', 3, r=4); a.text(w / 2, 36, '运动场入口', 36, '#F8F5EF'); a.text(w / 2, 76, '6:00 – 19:00', 24, '#F6C6D6')
        elif n == 'menuboard':
            a = Art(w, h, '#FFF6E0', 3)
            for i, (t, c) in enumerate((('白米饭', '#E45B50'), ('咖喱饭', '#F39C4B'), ('番茄鸡蛋面', '#D9484F'), ('草莓牛奶', '#E0688A'))):
                X = i * w / 4; a.rect(X + 5, 6, X + w / 4 - 5, h - 6, '#FFFFFF', c, 4, r=6); a.ell(X + w / 8, 48, 36, 22, c); a.ell(X + w / 8, 44, 28, 15, '#FFF9EC'); a.text(X + w / 8, 94, t, 21, INK)
        elif n == 'wash':
            a = Art(w, h, '#3FA7C8', 3); a.text(w / 2, h / 2, '饮水处', 50, '#FFFFFF')
        elif n == 'exitm':
            a = Art(w, h, '#3FBF7F', 3); a.text(w / 2, h / 2, '出口', 38, '#FFFFFF')
        else:
            a = Art(w, h, '#FFF1C9', 3)
        c = a.done()
        im.paste(c.resize((w + 4, h + 4), Image.BICUBIC), (x - 2, y - 2)); im.paste(c, (x, y))
    return im.convert('RGB')


# ===================== 窗 =====================
def glare(a, w, h, k=1.):
    lay = Image.new('RGBA', a.im.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay); s = a.k
    for x0, wd, al in ((.10, .16, 66), (.32, .05, 60), (.66, .10, 40)):
        d.polygon([((x0 + .30) * w * s, 0), ((x0 + .30 + wd) * w * s, 0), ((x0 + wd) * w * s, h * s), (x0 * w * s, h * s)], fill=(255, 255, 255, int(al * k)))
    a.im.alpha_composite(lay); a.d = ImageDraw.Draw(a.im)


def make_window():
    im = Image.new('RGBA', A.SIZES['window'], rgb('#8FB2CC'))
    r = random.Random(3)
    for n, (x, y, w, h) in A.RECT['window'].items():
        a = Art(w, h, '#8FB2CC', 3)
        if n in ('gym', 'arch'):
            a.grad('#7FB2DA', '#D8EDF6')
            for i in range(5):
                yy = h * (.16 + i * .06); a.line([(0, yy + i * 6), (w, yy - 10 + i * 6)], '#8FBDDF', 4)
            for q in (.2, .5, .8):
                a.line([(w * q, 0), (w * q, h * .42)], '#86B6DB', 5)
            a.poly([(0, h), (0, h * .72)] + [(w * t / 8, h * (.70 + .045 * math.sin(t * 2.1))) for t in range(9)] + [(w, h)], '#B9DDDC')
            glare(a, w, h)
        elif n.startswith('club'):
            wall, cur = dict(club_a=('#D9C09C', '#FBF6EA'), club_b=('#A9BCD0', '#F6C6D6'), club_c=('#C9B6C6', '#F4E3B8'), club_d=('#6E6688', '#8E5A86'), club_e=('#B8CBB4', '#FFFFFF'), club_f=('#93A9C6', '#BFE0F2'))[n]
            a.grad(lum(wall, .72), lum(wall, .98))
            a.rect(0, 0, w, 12, lum(wall, .6))
            if n in ('club_a', 'club_c', 'club_e'):
                for k in range(3):
                    a.rect(w * .3, 40 + k * 44, w * .72, 44 + k * 44, lum(wall, .55)); xx = w * .31
                    while xx < w * .70:
                        bw = r.uniform(5, 11); bh = r.uniform(18, 32); a.rect(xx, 40 + k * 44 - bh, xx + bw, 40 + k * 44, r.choice(['#C9665A', '#6E93B8', '#E3C06A', '#7FA98A', '#B78FB8', '#EFE6D2'])); xx += bw + 1.4
            elif n == 'club_b':
                a.line([(150, 60), (118, 128)], '#7A5138', 9); a.ell(108, 146, 25, 21, '#C9484F'); a.ell(114, 124, 17, 15, '#C9484F'); a.ell(109, 143, 8, f='#3A3452'); a.rect(24, 118, 78, 180, '#4C4F61', r=4); a.ell(51, 150, 19, f='#7F8494')
            elif n == 'club_f':
                for k in range(3):
                    a.rect(40 + k * 62, 96, 92 + k * 62, 138, '#1D2A45', r=3); a.rect(44 + k * 62, 100, 88 + k * 62, 134, '#5FE39F' if k != 1 else '#8FD0F5'); a.rect(62 + k * 62, 138, 70 + k * 62, 150, '#3A3452')
                a.rect(20, 150, w - 20, 157, lum(wall, .5))
            else:
                a.rect(70, 44, 180, 160, '#4E4668'); a.ell(125, 96, 30, f='#E9D8FF'); a.ell(116, 92, 4, 6, '#3A3452'); a.ell(134, 92, 4, 6, '#3A3452')
            cw = w * (.17 if n not in ('club_d',) else .24)
            for sx in (0, 1):
                pts = [(0, 0), (cw, 0), (cw * .82, h * .5), (cw * .95, h), (0, h)]
                a.poly([(w - px if sx else px, py) for px, py in pts], cur)
                for t in (.3, .62):
                    a.line([(w - cw * t if sx else cw * t, 0), (w - cw * t * .86 if sx else cw * t * .86, h)], lum(cur, .88), 3)
            glare(a, w, h, .9)
        elif n == 'frost':
            a.grad('#CFE4EC', '#E8F3F5'); glare(a, w, h, .8)
        elif n in ('lobby', 'door'):
            a.grad('#6F97B8', '#C6DCE6'); a.rect(0, h * .72, w, h, '#A9B9C2'); glare(a, w, h)
            if n == 'lobby':
                a.rect(w * .1, h * .3, w * .34, h * .72, '#8FA9BE'); a.rect(w * .52, h * .38, w * .9, h * .74, '#88A2B9'); a.line([(0, h * .16), (w, h * .16)], '#FFF1C9', 6)
        elif n == 'kitchen':
            a.grad('#E9DDC4', '#F7EFDC')
            for k in range(6):
                a.line([(20 + k * 42, 12), (20 + k * 42, 34)], '#7F8494', 3); a.ell(20 + k * 42, 44, 13, 10, '#9BA5B7')
            a.rect(0, 96, w, h, '#C9D0DA'); glare(a, w, h, .7)
        elif n == 'low':
            a.grad('#5E7C98', '#88A6BE')
        else:
            a.grad('#4E6A8C', '#8FB0C8'); glare(a, w, h)
        c = a.done()
        im.paste(c.resize((w + 4, h + 4), Image.BICUBIC), (x - 2, y - 2)); im.paste(c, (x, y))
    return im.convert('RGB')


# ===================== cut.png：铁丝网、球网、叶子、花 =====================
def leaf(a, x, y, l, t, c, w=.42):
    pts = []
    for i in range(9):
        u = i / 8; pts.append((u * l, w * l * .5 * math.sin(math.pi * u ** .8)))
    pts += [(px, -py) for px, py in reversed(pts)]
    co, si = math.cos(t), math.sin(t)
    a.poly([(x + px * co - py * si, y + px * si + py * co) for px, py in pts], c)
    a.line([(x + l * .1 * co, y + l * .1 * si), (x + l * .85 * co, y + l * .85 * si)], lum(c, .88), max(.8, l * .035))


def make_cut():
    W, H = A.SIZES['cut']
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    a = Art(W, 512, None, 2)                                            # 菱形铁丝网
    for i in range(-10, 28):
        for sgn, c in ((1, '#7E9AA0'), (-1, '#A6BDC0')):
            x0 = i * 64
            a.line([(x0, 0), (x0 + 512 * sgn, 512)], c, 7.5)
    im.paste(a.done(), (0, A.CSTRIP['chain']['y']))
    a = Art(W, 256, None, 2)                                            # 球网
    for i in range(33):
        a.line([(i * 32, 0), (i * 32, 256)], '#F4F6FA', 6)
    for i in range(9):
        a.line([(0, i * 32), (W, i * 32)], '#FFFFFF', 6)
    im.paste(a.done(), (0, A.CSTRIP['net']['y']))
    a = Art(W, 256, None, 2)                                            # 树篱：上沿参差
    r = random.Random(2)
    top = lambda x: 26 + 9 * math.sin(x * 2 * math.pi / W * 7) + 6 * math.sin(x * 2 * math.pi / W * 17)
    a.poly([(0, 256)] + [(x, top(x) + 14) for x in range(0, W + 4, 4)] + [(W, 256)], '#3F7F4E')
    for lay, (cs, n, off) in enumerate(((['#4A8C53', '#458650'], 900, 10), (['#5DA35B', '#559A57', '#66AC60'], 900, 2), (['#7CC06B', '#8ACB74', '#74B765'], 420, -4))):
        for _ in range(n):
            x, l, t = r.uniform(0, W), r.uniform(15, 25), r.uniform(-math.pi, 0) if lay else r.uniform(-math.pi, math.pi)
            y = top(x) + off + 12 + (r.random() ** (1.0 if lay < 2 else 1.7)) * 232
            c = r.choice(cs)
            for dx in (-W, 0, W):
                if -40 < x + dx < W + 40:
                    leaf(a, x + dx, y, l, t, c)
    im.paste(a.done(), (0, A.CSTRIP['hedge']['y']))
    for n, (x, y, w, h) in A.RECT['cut'].items():
        a = Art(w, h, None, 3)
        r = random.Random(n)
        cx, cy = w / 2, h / 2
        if n in ('leaf1', 'leaf2'):
            cs = [['#4B8E52', '#5DA35B', '#78BC68', '#94D07C'], ['#3F7F5C', '#4F9668', '#68AF78', '#86C78C']][n == 'leaf2']
            for lay, c in enumerate(cs):
                for _ in range([120, 100, 70, 34][lay]):
                    t = r.uniform(0, 2 * math.pi); q = math.sqrt(r.random()) * (w * .40 - lay * 6)
                    leaf(a, cx + q * math.cos(t) - lay * 4, cy + q * math.sin(t) - lay * 7, r.uniform(22, 32), t + r.uniform(-.8, .8), c)
        elif n == 'ivy':
            for _ in range(5):
                x0 = r.uniform(30, w - 30); pts = [(x0 + 12 * math.sin(k * .7 + x0), k * h / 9) for k in range(10)]; a.line(pts[:r.randint(6, 10)], '#6B5038', 2.5)
            for lay, c in enumerate(('#3F7F4E', '#549A56', '#7CBC68')):
                for _ in range([110, 90, 40][lay]):
                    px = r.uniform(14, w - 14); py = (r.random() ** 1.25) * (h - 26 - 50 * abs(math.sin(px * .045))) + 10
                    leaf(a, px, py, r.uniform(16, 26), math.pi / 2 + r.uniform(-.9, .9), c, .8)
        elif n == 'wist':
            for lay, cs in enumerate((['#8E77C8', '#9C86D2'], ['#B39EE2', '#C1AEEC', '#A690DA'], ['#DCCFF8', '#EADFFC'])):
                for _ in range([130, 130, 50][lay]):
                    t = r.random(); hw = (1 - t) ** .75 * 46 + 5; px = cx + r.uniform(-hw, hw) * (1 - lay * .14); s = r.uniform(6, 10) * (1 - t * .45)
                    a.ell(px, 26 + t * (h - 44), s, s * .85, r.choice(cs))
            for k in range(7):
                leaf(a, cx + r.uniform(-20, 20), 14, r.uniform(24, 36), r.uniform(.2, math.pi - .2), r.choice(['#6CB062', '#86C573']))
        elif n in ('tomato', 'corn'):
            if n == 'tomato':
                a.line([(cx, 4), (cx, h)], '#B98A5C', 7)
                a.line([(cx + 10 * math.sin(k * .8), h - k * h / 11) for k in range(11)], '#5C9A4E', 6)
                for lay, c in enumerate(('#46874C', '#5DA35B', '#7CC06B')):
                    for _ in range([46, 40, 22][lay]):
                        py = r.uniform(18, h - 40); leaf(a, cx + r.uniform(-34, 34), py, r.uniform(26, 40), r.uniform(-.6, .6) + r.choice([0, math.pi]) + .3, c, .5)
                for px, py, c in ((58, 170, '#E5483F'), (112, 142, '#EF6A4A'), (104, 212, '#E5483F'), (66, 232, '#F39C4B'), (60, 108, '#8CC25E'), (122, 86, '#8CC25E')):
                    a.ell(px, py, 14, 13, c); a.ell(px - 4, py - 5, 4, 3, '#FFD9C4'); a.star(px, py - 11, 8, '#46874C')
            else:
                a.line([(cx, h), (cx, 40)], '#74A850', 10)
                for k in range(9):
                    sg = 1 if k % 2 else -1; y0 = h - 24 - k * 31; L = r.uniform(58, 78)
                    a.poly([(cx, y0), (cx + sg * L * .5, y0 - 46), (cx + sg * L, y0 - 20), (cx + sg * L * .5, y0 - 32), (cx, y0 + 14)], r.choice(['#5DA35B', '#74B765', '#8ACB74']))
                for k in range(7):
                    a.line([(cx, 48), (cx + (k - 3) * 9, 8 + abs(k - 3) * 5)], '#E8C878', 4)
                a.ell(cx + 18, 176, 11, 26, '#F9D350'); a.poly([(cx + 6, 204), (cx + 18, 160), (cx + 14, 206)], '#8ACB74')
        elif n == 'berry':
            for lay, c in enumerate(('#46874C', '#5DA35B', '#86C573')):
                for _ in range([34, 30, 16][lay]):
                    leaf(a, cx + r.uniform(-66, 66), h - 14 - r.uniform(0, 62), r.uniform(22, 34), r.uniform(-2.7, -.4), c, .75)
            for px, py in ((40, 92), (74, 100), (118, 96), (158, 90), (98, 78)):
                a.poly([(px - 9, py - 6), (px + 9, py - 6), (px + 6, py + 8), (px, py + 15), (px - 6, py + 8)], '#E5475B'); a.star(px, py - 7, 8, '#4E9E57')
            for px, py in ((60, 58), (136, 54)): a.flower(px, py, 12, '#FFFFFF')
        elif n in ('carrot', 'fern'):
            for k in range(15 if n == 'carrot' else 11):
                t = -math.pi / 2 + (k - (7 if n == 'carrot' else 5)) * (.13 if n == 'carrot' else .24); L = r.uniform(.72, .95) * h; c = r.choice(['#5DA35B', '#74B765', '#8ACB74', '#4B8E52'])
                a.line([(cx, h), (cx + L * math.cos(t), h + L * math.sin(t))], lum(c, .85), 3)
                for q in range(3, 11):
                    for sg in (-1, 1):
                        X, Y = cx + L * q / 11 * math.cos(t), h + L * q / 11 * math.sin(t); leaf(a, X, Y, 24 - q * 1.2, t + sg * .8, c)
        elif n == 'tulip':
            for k, (px, c) in enumerate(((34, '#F48FB1'), (70, '#F9D350'), (104, '#E45B50'), (138, '#F6C6D6'))):
                py = 40 + (k % 2) * 18; a.line([(px, h), (px, py + 20)], '#5DA35B', 5); leaf(a, px, h, 92, -math.pi / 2 - .25, '#74B765', .22); leaf(a, px, h, 80, -math.pi / 2 + .3, '#5DA35B', .22)
                a.poly([(px - 16, py), (px - 7, py + 9), (px, py - 6), (px + 7, py + 9), (px + 16, py), (px + 13, py + 27), (px, py + 36), (px - 13, py + 27)], c); a.line([(px - 6, py + 12), (px - 5, py + 26)], lum(c, 1.1), 3)
        elif n == 'tuft':
            for k in range(46):
                px = cx + r.uniform(-62, 62) * r.random() ** .4; t = r.uniform(-.35, .35) + (px - cx) / 160; L = r.uniform(45, 98); c = r.choice(['#6FAE55', '#86C263', '#9DD077', '#5F9C4C'])
                a.poly([(px - 4, h), (px + 4, h), (px + L * math.sin(t), h - L * math.cos(t))], c)
        elif n.startswith('petals'):
            for _ in range(34 if n == 'petals' else 20):
                a.petal(r.uniform(14, w - 14), r.uniform(14, h - 14), r.uniform(7, 10.5), r.choice(['#F8CFDC', '#F3B6CB', '#FBE0E8', '#F6C6D6']), r.uniform(0, 6.3))
        elif n == 'cabbage':
            for lay, c in enumerate(('#5E9E5A', '#78B568', '#97CC7E', '#B8E09A', '#D6EFB8')):
                q = 92 - lay * 18
                for k in range(8 - lay):
                    t = k * 2 * math.pi / (8 - lay) + lay * .4; a.ell(cx + q * .52 * math.cos(t), cy + q * .52 * math.sin(t), q * .46, q * .46, c, lum(c, .86), 2)
        elif n == 'rape':
            for k in range(9):
                px = 24 + k * 19; py = r.uniform(24, 70); a.line([(px, h), (px + r.uniform(-6, 6), py)], '#6CAA55', 4); leaf(a, px, h - 40, 36, -math.pi / 2 + r.choice([-.8, .8]), '#74B765')
                for _ in range(13):
                    a.ell(px + r.uniform(-14, 14), py + r.uniform(-16, 26), r.uniform(4, 6.5), f=r.choice(['#FFE04A', '#FFD02E', '#FFEE8A']))
        elif n == 'hoopnet':
            for k in range(9):
                x0 = 10 + k * (w - 20) / 8; x1 = cx + (x0 - cx) * .62
                a.line([(x0, 0), (cx + (x0 - cx) * .74 + (9 if k < 8 else 0), h * .5), (x1, h - 4)], '#FFFFFF', 6)
                a.line([(x0, 0), (cx + (x0 - cx) * .74 - (9 if k > 0 else 0), h * .5), (x1, h - 4)], '#EEF1F6', 6)
        im.paste(a.done(), (x, y))
    # 透明处填上邻近颜色，缩小后不发黑
    p = np.asarray(im).astype(np.float32)
    al = p[..., 3:] / 255
    acc, wt = p[..., :3] * al, al.copy()
    out = p[..., :3].copy()
    for sg in (2, 8, 40):
        c = np.stack([ndimage.gaussian_filter(acc[..., i], sg) for i in range(3)], -1)
        q = ndimage.gaussian_filter(wt[..., 0], sg)[..., None]
        if sg == 2:
            fill = np.where(q > .02, c / np.maximum(q, 1e-4), 0); have = q > .02
        else:
            fill = np.where(have, fill, np.where(q > .004, c / np.maximum(q, 1e-4), 0)); have = have | (q > .004)
    fill = np.where(have, fill, np.array([120, 170, 110], np.float32))
    out = out * al + fill * (1 - al)
    p[..., :3] = np.clip(out, 0, 255)
    return Image.fromarray(p.astype(np.uint8))


JOBS = dict(build=make_build, prop=make_prop, sign=make_sign, window=make_window, cut=make_cut, court=make_court, grass=make_grass, pave=make_pave, track=make_track, water=make_water)


def one(args):
    n, out = args
    im = JOBS[n]()
    if im.mode == 'RGB' and n not in ('build',):
        im = im.quantize(256, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE) if n in ('court',) else im
    im.save(os.path.join(out, n + '.png'), optimize=True)
    return n


def main(out):
    import multiprocessing as mp
    os.makedirs(out, exist_ok=True)
    with mp.get_context('spawn').Pool(min(4, os.cpu_count() or 1)) as p:
        p.map(one, [(n, out) for n in sorted(JOBS, key=lambda n: n not in ('build', 'prop', 'cut'))], chunksize=1)


if __name__ == '__main__':
    main(sys.argv[1])
