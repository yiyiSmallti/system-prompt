# -*- coding: utf-8 -*-
"""手绘感贴图：全部用 PIL / numpy 画出来，随机种子固定。paint_all(目录) 写 PNG 并返回每格的 UV。"""
import math
import os
import random
from functools import lru_cache

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

SANS = '/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc'
REG = '/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'
SERIF = '/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc'
NAVY, INK, CREAM, WHITE = '#2E4372', '#26304F', '#FBF3E6', '#FFFDF8'
PINK, SKY, MINT = '#F6C6D6', '#9CC8EE', '#3FBF7F'


@lru_cache(None)
def font(size, kind='b'):
    return ImageFont.truetype({'b': SANS, 'r': REG, 's': SERIF}[kind], size, index=2)   # 2 = 简体


def rgb(c):
    if isinstance(c, str):
        c = c.lstrip('#')
        return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4))
    return tuple(int(v) for v in c[:3])


def mix(a, b, t):
    a, b = rgb(a), rgb(b)
    return tuple(int(round(a[i] + (b[i] - a[i]) * t)) for i in range(3))


def noise(n, cell, seed, h=None):
    """可平铺的平滑噪声，约 -1…1，cell 是特征尺寸（像素）。"""
    h = h or n
    g = np.random.default_rng(seed).standard_normal((h, n))
    fy, fx = np.fft.fftfreq(h)[:, None], np.fft.rfftfreq(n)[None]
    f = np.fft.irfft2(np.fft.rfft2(g) * np.exp(-((fx * cell) ** 2 + (fy * cell) ** 2) * 6), s=(h, n))
    return np.clip(f / (f.std() + 1e-9) / 2, -1, 1)


# ================================================================ 画布
class Pic:
    """按名义像素作画，内部 2 倍超采样。"""
    def __init__(s, w, h, bg=WHITE, q=2, alpha=False):
        s.w, s.h, s.q = w, h, q
        s.im = Image.new('RGBA' if alpha else 'RGB', (w * q, h * q), (0, 0, 0, 0) if alpha else rgb(bg))
        s.d = ImageDraw.Draw(s.im)

    def _b(s, *v): return [a * s.q for a in v]

    def grad(s, c0, c1, box=None, horiz=False, mid=None):
        x0, y0, x1, y1 = (int(v * s.q) for v in (box or (0, 0, s.w, s.h)))
        n = (x1 - x0) if horiz else (y1 - y0)
        t = np.linspace(0, 1, n)[:, None]
        a, b = np.array(rgb(c0), float), np.array(rgb(c1), float)
        col = a + (b - a) * t
        if mid is not None:
            m = np.array(rgb(mid), float)
            col = np.where(t < .5, a + (m - a) * t * 2, m + (b - m) * (t * 2 - 1))
        arr = np.broadcast_to(col[None] if horiz else col[:, None], (y1 - y0, x1 - x0, 3))
        s.im.paste(Image.fromarray(np.rint(arr).astype(np.uint8)), (x0, y0))

    def rect(s, x0, y0, x1, y1, c): s.d.rectangle(s._b(x0, y0, x1, y1), fill=rgb(c))

    def rr(s, x0, y0, x1, y1, r, c=None, ol=None, w=0):
        s.d.rounded_rectangle(s._b(x0, y0, x1, y1), r * s.q, fill=rgb(c) if c is not None else None, outline=rgb(ol) if ol is not None else None, width=int(w * s.q))

    def circ(s, x, y, r, c=None, ol=None, w=0):
        s.d.ellipse(s._b(x - r, y - r, x + r, y + r), fill=rgb(c) if c is not None else None, outline=rgb(ol) if ol is not None else None, width=int(w * s.q))

    def ell(s, x, y, rx, ry, c): s.d.ellipse(s._b(x - rx, y - ry, x + rx, y + ry), fill=rgb(c))

    def poly(s, p, c): s.d.polygon([(x * s.q, y * s.q) for x, y in p], fill=rgb(c))

    def line(s, p, c, w=2): s.d.line([(x * s.q, y * s.q) for x, y in p], fill=rgb(c), width=max(1, int(w * s.q)), joint='curve')

    def arc(s, x, y, r, a0, a1, c, w): s.d.arc(s._b(x - r, y - r, x + r, y + r), a0, a1, fill=rgb(c), width=int(w * s.q))

    def text(s, x, y, t, size, c=INK, kind='b', an='mm', sw=0, sc=None, sp=0, fit=None):
        """sp 是字间距；fit 给最大宽度，超了自动缩小。"""
        f = font(int(size * s.q), kind)
        if fit:
            while s.width(t, size, kind, sp) > fit and size > 6:
                size -= .5
            f = font(int(size * s.q), kind)
        if sp:
            W = s.width(t, size, kind, sp)
            x0 = x - (W / 2 if an[0] == 'm' else W if an[0] == 'r' else 0)
            for ch in t:
                s.d.text((x0 * s.q, y * s.q), ch, rgb(c), f, 'l' + an[1], stroke_width=int(sw * s.q), stroke_fill=rgb(sc) if sc else None)
                x0 += f.getlength(ch) / s.q + sp
        else:
            s.d.text((x * s.q, y * s.q), t, rgb(c), f, an, stroke_width=int(sw * s.q), stroke_fill=rgb(sc) if sc else None)

    def width(s, t, size, kind='b', sp=0):
        f = font(int(size * s.q), kind)
        return f.getlength(t) / s.q + sp * max(0, len(t) - 1)

    def vtext(s, x, y, t, size, c=INK, kind='b', gap=1.06, sw=0, sc=None):
        for ch in t:
            s.text(x, y + size / 2, ch, size, c, kind, sw=sw, sc=sc)
            y += size * gap
        return y

    def paste(s, im, x, y, w=None, h=None, mask=None):
        if w:
            im = im.resize((int(w * s.q), int(h * s.q)), Image.LANCZOS)
        s.im.paste(im.convert('RGB') if im.mode != 'RGBA' else im, (int(x * s.q), int(y * s.q)), im if im.mode == 'RGBA' else mask)

    def out(s):
        return s.im.resize((s.w, s.h), Image.LANCZOS)

    # ---- 图案
    def petal(s, x, y, r, a, c):
        p = []
        for u, v in ((0, 0), (.30, .18), (.46, .48), (.42, .80), (.16, 1.0), (0, .84), (-.16, 1.0), (-.42, .80), (-.46, .48), (-.30, .18)):
            p.append((u, v))
        ca, sa = math.cos(a), math.sin(a)
        q = smooth([(x + (u * ca - v * sa) * r, y + (u * sa + v * ca) * r) for u, v in p])
        s.poly(q, c)

    def sakura(s, x, y, r, c='#F7BDD0', c2='#FFF1F5', rot=0., core='#E77E9F'):
        for i in range(5):
            a = rot + math.tau * i / 5
            s.petal(x, y, r, a, c)
            s.petal(x, y, r * .72, a, mix(c, c2, .55))
        s.circ(x, y, r * .13, core)
        for i in range(10):
            a = rot + math.tau * i / 10
            s.circ(x + math.cos(a) * r * .3, y + math.sin(a) * r * .3, max(.5, r * .035), core)

    def cloud(s, x, y, r, c=WHITE, c2=None):
        q = ((-1.5, .15, .5), (-.8, -.2, .72), (0, -.45, .95), (.85, -.15, .75), (1.55, .2, .48))
        if c2:
            for a, b, k in q:
                s.circ(x + a * r, y + b * r + r * .12, k * r, c2)
        for a, b, k in q:
            s.circ(x + a * r, y + b * r, k * r, c)
        s.rr(x - 1.95 * r, y + .1 * r, x + 1.98 * r, y + .68 * r, r * .28, c)

    def waves(s, x0, y0, x1, y1, r, c, bg, w=1.5):
        """青海波。"""
        s.rect(x0, y0, x1, y1, bg)
        row = 0
        y = y0 + r
        while y < y1 + 2 * r:
            x = x0 - r + (r if row % 2 else 0)
            while x < x1 + 2 * r:
                for k, col in ((1, c), (.94, bg), (.66, c), (.58, bg), (.32, c), (.24, bg)):
                    s.circ(x, y, r * k, col)
                x += 2 * r
            y += r / 2
            row += 1

    def dots(s, step, r, c, box=None, stag=True):
        x0, y0, x1, y1 = box or (0, 0, s.w, s.h)
        j = 0
        y = y0 + step / 2
        while y < y1:
            x = x0 + step / 2 + (step / 2 if stag and j % 2 else 0)
            while x < x1:
                s.circ(x, y, r, c)
                x += step
            y += step * (.866 if stag else 1)
            j += 1

    def rays(s, x, y, r, n, c, a0=0.):
        for i in range(n):
            a = a0 + math.tau * i / n
            b = a + math.pi / n
            s.poly([(x, y), (x + math.cos(a) * r, y + math.sin(a) * r), (x + math.cos(b) * r, y + math.sin(b) * r)], c)


def smooth(p, n=3):
    """闭合 Catmull-Rom。"""
    out = []
    k = len(p)
    for i in range(k):
        a, b, c, d = p[i - 1], p[i], p[(i + 1) % k], p[(i + 2) % k]
        for j in range(n):
            t = j / n
            out.append(tuple(.5 * (2 * b[q] + (c[q] - a[q]) * t + (2 * a[q] - 5 * b[q] + 4 * c[q] - d[q]) * t * t + (3 * b[q] - a[q] - 3 * c[q] + d[q]) * t ** 3) for q in (0, 1)))
    return out


# ================================================================ 平铺贴图
def blocks(img, y0, H, rows, lens, tones, joint, seed, W, gap=3, off=.5, hi=.35, lo=.16, brush=.016):
    """在 img[y0:y0+H] 画错缝砖：每块随机色调、左上提亮、右下压暗、竖向淡笔触。横向可平铺。"""
    rng = random.Random(seed)
    rh = H // rows
    img[y0:y0 + H] = np.array(rgb(joint), float)
    for r in range(rows):
        L = lens[r % len(lens)]
        x = int(-L * off) if r % 2 else 0
        n = W // L
        cs = [np.array(rgb(rng.choice(tones)), float) * (1 + rng.uniform(-.018, .018)) for _ in range(n)]
        for i in range(n + 1):
            c = cs[i % n]
            a, b = x + i * L, x + (i + 1) * L
            t, u = y0 + r * rh, y0 + (r + 1) * rh
            xs = np.arange(a + gap // 2, b - (gap - gap // 2)) % W
            ys = np.arange(t + gap // 2, u - (gap - gap // 2))
            g = 1 + brush * np.linspace(1, -1, len(ys))[:, None, None]
            img[np.ix_(ys, xs)] = c * g
            e = max(1, gap // 2)
            for k in range(e + 1):
                img[ys[k], xs] = img[ys[k], xs] * (1 - hi) + 255 * hi
                img[np.ix_(ys, xs[k:k + 1])] = img[np.ix_(ys, xs[k:k + 1])] * (1 - hi) + 255 * hi
                img[ys[-1 - k], xs] *= 1 - lo
                img[np.ix_(ys, xs[-1 - k:len(xs) - k])] *= 1 - lo
    return img


def save(arr, path):
    im = arr if isinstance(arr, Image.Image) else Image.fromarray(np.clip(np.rint(arr), 0, 255).astype(np.uint8))
    im.save(path, optimize=True)


def tex_paving(out):
    n = 1024
    a = np.zeros((n, n, 3))
    blocks(a, 0, n, 8, (256, 256, 128, 256), ('#EFE7DD', '#EAE1D7', '#F2EBE3', '#E7DDD5', '#EDE2DC', '#E9E3DE'), '#CDC3BE', 11, n, 4, hi=.3, lo=.07, brush=.01)
    a *= 1 + .018 * noise(n, 220, 12)[..., None]
    save(a, out)


def tex_floor(out):
    n = 1024
    a = np.zeros((n, n, 3))
    blocks(a, 0, n, 4, (256,), ('#F4EEE7', '#F1EAE3', '#F6F1EB', '#EFE9E4'), '#D8CFCA', 21, n, 3, off=0, hi=.4, lo=.05, brush=.008)
    im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    d = ImageDraw.Draw(im)
    rng = random.Random(22)
    for _ in range(2600):                     # 水磨石碎粒，淡
        x, y, r = rng.uniform(0, n), rng.uniform(0, n), rng.uniform(1.2, 3.6)
        c = rgb(rng.choice(('#E3D5CE', '#DCDDE8', '#F0D9DE', '#D9E3EC', '#E6DCC9', '#FFFFFF')))
        p = [(x + math.cos(t + rng.uniform(-.4, .4)) * r, y + math.sin(t + rng.uniform(-.4, .4)) * r) for t in (0, 1.4, 2.7, 4.1, 5.3)]
        for ox in (0, -n, n):
            for oy in (0, -n, n):
                if -9 < x + ox < n + 9 and -9 < y + oy < n + 9:
                    d.polygon([(u + ox, v + oy) for u, v in p], fill=c)
    save(im, out)


def tex_asphalt(out):
    n = 512
    q = noise(n, 90, 31)
    a = np.array(rgb('#8D93A6'), float) * (1 + .03 * np.clip(q * 2.2, -1, 1))[..., None]
    f = noise(n, 5, 32)
    a = np.where((f > .82)[..., None], a * 1.09, a)
    a = np.where((f < -.86)[..., None], a * .93, a)
    save(a, out)


def tex_gravel(out):
    from scipy.spatial import cKDTree
    n = 512
    rng = np.random.default_rng(41)
    k = 34
    g = (np.stack(np.meshgrid(np.arange(k), np.arange(k)), -1).reshape(-1, 2) + .5 + rng.uniform(-.38, .38, (k * k, 2))) * n / k % n
    yy, xx = np.mgrid[0:n, 0:n]
    P = np.stack([xx, yy], -1).reshape(-1, 2) + .5
    d, i = cKDTree(g, boxsize=n).query(P % n, k=2)
    cols = np.array([rgb(c) for c in ('#B9B0AC', '#A79E9D', '#C6BDB6', '#9C95A0', '#B3A59D', '#CFC8C3')], float)
    base = cols[rng.integers(0, len(cols), len(g))][i[:, 0]]
    v = (P - g[i[:, 0]] + n / 2) % n - n / 2
    lit = np.clip((-v[:, 0] * .6 - v[:, 1]) / 9, -1, 1)
    c = base * (1 + .11 * np.where(lit > .25, 1, np.where(lit < -.45, -1, 0)))[:, None]
    e = d[:, 1] - d[:, 0]
    c = np.where((e < 2.2)[:, None], np.array(rgb('#7D7688'), float), c)
    save(c.reshape(n, n, 3), out)


def tex_lawn(out):
    n = 512
    a = np.array(rgb('#9ACB68'), float) * np.ones((n, n, 3))
    q = noise(n, 60, 51)
    a[q > .25] = rgb('#A8D574')
    a[q < -.35] = rgb('#8CBF62')
    im = Image.fromarray(a.astype(np.uint8))
    d = ImageDraw.Draw(im)
    rng = random.Random(52)
    for _ in range(900):
        x, y, h = rng.uniform(0, n), rng.uniform(0, n), rng.uniform(5, 12)
        c = rgb(rng.choice(('#B9E085', '#7FB55A', '#C6E893', '#88BD5E')))
        t = rng.uniform(-3, 3)
        for ox in (0, -n, n):
            for oy in (0, -n, n):
                d.polygon([(x + ox - 1.6, y + oy), (x + ox + 1.6, y + oy), (x + ox + t, y + oy - h)], fill=c)
    for _ in range(26):                       # 零星小白花
        x, y = rng.uniform(6, n - 6), rng.uniform(6, n - 6)
        for t in range(5):
            d.ellipse([x + math.cos(t * 1.257) * 2.6 - 1.7, y + math.sin(t * 1.257) * 2.6 - 1.7, x + math.cos(t * 1.257) * 2.6 + 1.7, y + math.sin(t * 1.257) * 2.6 + 1.7], fill=(255, 253, 246))
        d.ellipse([x - 1.4, y - 1.4, x + 1.4, y + 1.4], fill=rgb('#F6CF5B'))
    save(im, out)


def tex_water(out):
    from scipy.spatial import cKDTree
    n = 512
    rng = np.random.default_rng(61)
    k = 9
    g = (np.stack(np.meshgrid(np.arange(k), np.arange(k)), -1).reshape(-1, 2) + .5 + rng.uniform(-.42, .42, (k * k, 2))) * n / k % n
    yy, xx = np.mgrid[0:n, 0:n]
    wx, wy = noise(n, 70, 62) * 14, noise(n, 70, 63) * 14
    P = np.stack([(xx + wx) % n, (yy + wy) % n], -1).reshape(-1, 2)
    d, _ = cKDTree(g, boxsize=n).query(P, k=2)
    e = (d[:, 1] - d[:, 0]).reshape(n, n)
    a = np.array(rgb('#8FD2EF'), float) * np.ones((n, n, 3))
    a[noise(n, 110, 64) > .1] = rgb('#9ADAF3')
    t = np.clip((9 - e) / 5, 0, 1)[..., None]
    a = a * (1 - t * .75) + np.array(rgb('#F2FCFF'), float) * t * .75
    save(a, out)


def tex_glass(out):
    n = 256
    a = np.array(rgb('#DCEFF9'), float) * np.ones((n, n, 3))
    yy, xx = np.mgrid[0:n, 0:n]
    d = xx + yy * .55
    for c, w, t in ((95, 26, 1.), (140, 9, .8), (262, 40, .7), (318, 8, .6)):
        a = np.where((np.abs(d - c) < w)[..., None], a * (1 - t) + 255 * t, a)
    save(a, out)


def panorama(w, h, mirror=False):
    """手绘天空：mirror=True 时下半是映在不锈钢里的广场。"""
    p = Pic(w, h, q=1 if w > 1500 else 2)
    H = .56 * h if mirror else .52 * h
    p.grad('#4C96E4', '#CDEBFB', (0, 0, w, H), mid='#8CC6F4')
    rng = random.Random(71)
    n = 5 if mirror else 8
    for i in range(n * 2):                           # 低处一排小云，高处几朵大云，横向错开
        low = i % 2 == 0
        r = (rng.uniform(.026, .040) if low else rng.uniform(.050, .072)) * w * (.9 if mirror else .62)
        x, y = (i + rng.uniform(.15, .85)) / (n * 2) * w, (rng.uniform(.70, .84) if low else rng.uniform(.34, .56)) * H
        for ox in (0, -w, w):
            p.cloud(x + ox + r * 1.1, y + r * .30, r * .55, '#F6FAFF', '#D6E3F7')
            p.cloud(x + ox, y, r, '#FFFFFF', '#CFDDF5')
    if mirror:
        x = 0
        while x < w:
            q = rng.uniform(.02, .05) * w
            t = rng.uniform(.05, .17) * h
            c = mix('#A9BEE6', '#8FA6D8', rng.random())
            p.rect(x, H - t, x + q, H, c)
            for k in range(int(t / 9)):
                p.rect(x + 3, H - t + 4 + k * 9, x + q - 3, H - t + 7 + k * 9, mix(c, '#E8F2FF', .5))
            x += q + rng.uniform(0, .01) * w
        for i in range(60):
            p.circ(rng.uniform(0, w), H - rng.uniform(0, .03) * h, rng.uniform(.008, .02) * w, rng.choice(('#F6C6D6', '#F9D6E1', '#F2B4C9')))
        p.rect(0, H - 2, w, H + .035 * h, '#93A4D4')
        p.grad('#F7EDE6', '#8D9BCB', (0, H + .035 * h, w, h), mid='#D3CFE0')
        for i in range(7):
            y = H + .06 * h + (i / 7) ** 1.6 * .36 * h
            p.line([(0, y), (w, y)], '#C5BFD2', 1.2)
        p.rect(0, h * .985, w, h, '#8F9CCB')
    return p


# ================================================================ 条带
WALL = [('panel', 384, 1.5), ('stone', 256, 1.), ('bluep', 256, 1.), ('brick', 256, 1.), ('roof', 256, 1.), ('wood', 128, .5),
        ('deck', 128, .5), ('wave', 128, .5), ('metal', 128, .5), ('louver', 128, .5)]           # 256 像素/米，横向周期 8 米


def tex_wall(out):
    n = 2048
    a = np.zeros((n, n, 3))
    y = 0
    pos = {}
    for name, h, m in WALL:
        pos[name] = (y, h, m)
        y += h
    assert y == n
    y, h, _ = pos['panel']
    blocks(a, y, h, 1, (512,), ('#FBF6EE', '#F8F2EA', '#FCF8F2'), '#CFC6CC', 81, n, 5, off=0, hi=.6, lo=.05, brush=.02)
    y, h, _ = pos['stone']
    blocks(a, y, h, 2, (256,), ('#EBDDCB', '#E6D6C3', '#F0E4D4', '#E2D0BE', '#EADBD0'), '#C4B1A4', 82, n, 4, hi=.4, lo=.08, brush=.022)
    y, h, _ = pos['bluep']
    blocks(a, y, h, 4, (128,), ('#B9C9DE', '#B2C3DA', '#C2D0E3', '#ADBDD6'), '#8E9FBF', 83, n, 4, hi=.35, lo=.08, brush=.02)
    y, h, _ = pos['brick']
    blocks(a, y, h, 8, (64,), ('#E2A183', '#D99577', '#E8AE91', '#D58D72', '#E7A587'), '#F1DCCB', 84, n, 4, hi=.18, lo=.10, brush=.03)
    y, h, _ = pos['roof']
    r = np.zeros((h, n, 3))
    xx = np.arange(n) % 64
    prof = np.where(xx < 20, 1.08, np.where(xx < 44, 1., np.where(xx < 56, .86, .74)))
    rng = np.random.default_rng(85)
    for k in range(4):
        tone = np.repeat(rng.choice([.96, 1., 1.03, 1.], n // 64), 64)
        band = np.array(rgb('#CF6F58'), float) * (prof * np.roll(tone, 32 * (k % 2)))[:, None]
        for j in range(64):
            r[k * 64 + j] = band * (1.06 if j < 5 else .74 if j > 58 else 1 - .05 * j / 64)
    a[y:y + h] = r
    y, h, _ = pos['wood']
    rng2 = random.Random(86)
    for i in range(64):
        c = np.array(rgb(rng2.choice(('#D9A877', '#CF9C6B', '#E0B285', '#D4A171'))), float)
        a[y:y + h, i * 32:i * 32 + 32] = c
        a[y:y + h, i * 32:i * 32 + 4] = np.array(rgb('#8E6248'), float)
        a[y:y + h, i * 32 + 4:i * 32 + 7] = c * 1.09
        for _ in range(3):
            q = i * 32 + rng2.randint(9, 29)
            a[y:y + h, q:q + 1] = c * .92
    y, h, _ = pos['deck']
    for i in range(4):
        c = np.array(rgb(('#C99A72', '#D2A57E', '#C4936B', '#CDA079')[i]), float)
        a[y + i * 32:y + i * 32 + 32] = c
        a[y + i * 32:y + i * 32 + 3] = c * 1.12
        a[y + i * 32 + 29:y + i * 32 + 32] = np.array(rgb('#7D5744'), float)
        for q in range(0, n, 512):
            x = q + (i * 197) % 512
            a[y + i * 32:y + i * 32 + 32, x:x + 3] = np.array(rgb('#7D5744'), float)
        for _ in range(7):
            j = y + i * 32 + rng2.randint(6, 26)
            x = rng2.randint(0, n - 300)
            a[j:j + 1, x:x + rng2.randint(90, 300)] = c * .9
    y, h, _ = pos['wave']
    p = Pic(n, h)
    p.waves(0, 0, n, h, 32, '#BFD3EA', '#F3EDE6')
    a[y:y + h] = np.asarray(p.out(), float)
    y, h, _ = pos['metal']
    for i in range(16):
        c = np.array(rgb('#DDE5EE'), float)
        s = a[y + i * 8:y + i * 8 + 8]
        s[:] = c
        s[0:2] = c * 1.08
        s[6:8] = np.array(rgb('#A3B0C6'), float)
    y, h, _ = pos['louver']
    for i in range(4):
        c = np.array(rgb('#C6D0DF'), float)
        s = a[y + i * 32:y + i * 32 + 32]
        s[:18] = c
        s[:3] = c * 1.12
        s[18:] = np.array(rgb('#6E7B9B'), float)
    m = 1 + .012 * noise(n, 300, 88)[..., None]
    a *= m
    save(a, out)
    return {k: (1 - (y + h - 1.5) / n, 1 - (y + 1.5) / n, m, 8.) for k, (y, h, m) in pos.items()}


GTRIM = [('tac_bar', 128, .4), ('tac_dot', 128, .4), ('band', 192, .6), ('band2', 128, .4), ('kerb', 64, .2), ('drain', 96, .3),
         ('deck', 160, .5), ('white', 32, .1), ('yellow', 32, .1), ('pinkband', 64, .2)]        # 320 像素/米，横向周期 3.2 米


def tex_gtrim(out):
    n = 1024
    a = np.zeros((n, n, 3))
    pos, y = {}, 0
    for name, h, m in GTRIM:
        pos[name] = (y, h, m)
        y += h
    assert y == n, y
    for kind in ('tac_bar', 'tac_dot'):
        y, h, _ = pos[kind]
        p = Pic(n, h, '#F2C24B')
        for i in range(8):
            x = i * 128
            p.rr(x + 1.5, 1.5, x + 126.5, 126.5, 3, '#F6CB57', '#D9A53A', 1.6)
            if kind == 'tac_bar':
                for j in range(4):
                    v = 17 + j * 31.3
                    p.rr(x + 9, v - 6, x + 119, v + 8, 6, '#C98F33')
                    p.rr(x + 9, v - 8, x + 119, v + 5, 6, '#FFDE7C')
            else:
                for j in range(5):
                    for q in range(5):
                        u, v = x + 16 + q * 24, 16 + j * 24
                        p.circ(u + 1, v + 2.4, 8, '#C98F33')
                        p.circ(u, v, 7.6, '#FFDE7C')
        a[y:y + h] = np.asarray(p.out(), float)
    y, h, _ = pos['band']
    blocks(a, y, h, 1, (256,), ('#A9B6CE', '#A2AFC9', '#B2BED4'), '#8391B0', 91, n, 4, off=0, hi=.3, lo=.08, brush=.02)
    y, h, _ = pos['band2']
    blocks(a, y, h, 1, (128,), ('#D9C9C2', '#D3C2BC', '#DFD1CA', '#E3C9CB'), '#B7A6A4', 92, n, 4, off=0, hi=.35, lo=.07, brush=.02)
    y, h, _ = pos['kerb']
    blocks(a, y, h, 1, (256,), ('#DCDDE4', '#D6D7E0', '#E2E2E8'), '#A9ACBC', 93, n, 4, off=0, hi=.45, lo=.10, brush=.03)
    y, h, _ = pos['drain']
    a[y:y + h] = rgb('#C9CCD8')
    for i in range(32):
        a[y + 14:y + h - 14, i * 32 + 10:i * 32 + 22] = rgb('#5C6480')
        a[y + 14:y + 18, i * 32 + 10:i * 32 + 22] = rgb('#474E69')
    a[y:y + 3] = rgb('#E9EBF2'); a[y + h - 3:y + h] = rgb('#9DA2B8')
    y, h, _ = pos['deck']
    rng = random.Random(94)
    for i in range(5):
        c = np.array(rgb(('#CFA17A', '#D8AE87', '#C99A73', '#D3A780', '#CC9E77')[i]), float)
        a[y + i * 32:y + i * 32 + 32] = c
        a[y + i * 32:y + i * 32 + 3] = c * 1.1
        a[y + i * 32 + 29:y + i * 32 + 32] = rgb('#8A6250')
        x = (i * 397) % n
        a[y + i * 32:y + i * 32 + 32, x:x + 3] = rgb('#8A6250')
        for _ in range(5):
            x, j = rng.randint(0, n - 260), rng.randint(6, 26)
            a[y + i * 32 + j, x:x + rng.randint(80, 260)] = c * .91
    for k, c in (('white', '#FBFAF6'), ('yellow', '#F4C64E')):
        y, h, _ = pos[k]
        a[y:y + h] = np.array(rgb(c), float) * (1 + .02 * noise(n, 40, 95, h)[..., None])
    y, h, _ = pos['pinkband']
    blocks(a, y, h, 1, (128,), ('#F2C9D3', '#EFC1CD', '#F5D3DB'), '#D8A9B6', 96, n, 4, off=0, hi=.35, lo=.07, brush=.02)
    save(a, out)
    return {k: (1 - (y + h - 1.5) / n, 1 - (y + 1.5) / n, m, 3.2) for k, (y, h, m) in pos.items()}


# ================================================================ 调色板
PALETTE = dict(
    white='#FCFAF6', offwhite='#F4F0EA', cream='#FBF1E0', ivory='#F3E8D6', beige='#E8D8C2', sand='#DCC7AC', tan='#C9A885', lgray='#D9DCE4', gray='#B7BDCB',
    mgray='#929AAE', dgray='#6C7490', slate='#525C7C', navy='#34497A', ink='#2B3557', black='#30344C', pale='#D8E6F3', sky='#9CC8EE', blue='#5F9FDD', deep='#3F6FB5',
    teal='#5BB5B5', mint='#8ED9B5', green='#3FBF7F', leaf='#86C266', forest='#4F9A62', olive='#A6B86A', yellow='#F7D567', amber='#F4B44B', orange='#F19A4B',
    coral='#EF8674', red='#DE5B5B', brick='#C96A55', maroon='#9C4A55', pink='#F6C6D6', rose='#EE9DB6', hot='#E56B96', lilac='#CDB8E8', purple='#9B86CE',
    brown='#93664C', dbrown='#6B4A42', wood='#D3A373', lwood='#E6C296', soil='#8B6558', brass='#DDB569', gold='#EBC765', bronze='#A97C58', silver='#CBD3E0',
    steel='#E9EEF4', chrome='#F3F7FB', rail='#A7B0C2', rust='#A98372', concrete='#D8D4D3', stone='#E4DACE', plinth='#AAB4C8', glassdk='#6D8FB4', skin='#F2D3BE',
    milk='#FFF8EC', lemon='#FBE79A', aqua='#BCE6EE', peach='#F9CDB0', cobalt='#4A62B8', choco='#7A5142', tarp='#F9E4EA', night='#3C4568', panelblue='#C5D5E8', curb='#CDD0DA')
SPECIAL = ('chrome2', 'grille', 'hazard', 'keypad', 'books1', 'books2', 'stripeP', 'stripeO', 'woodgrain', 'fabric', 'wicker', 'vent')


def tex_paint(out):
    n, c = 1024, 64
    im = Image.new('RGB', (n, n), rgb('#FCFAF6'))
    cells = {}
    rng = random.Random(101)
    names = list(PALETTE) + list(SPECIAL)
    for i, name in enumerate(names):
        x, y = i % 16 * c, i // 16 * c
        if name in PALETTE:
            b = np.array(rgb(PALETTE[name]), float)
            t = np.linspace(0, 1, c)[:, None, None]
            top = b + (np.array((255, 253, 246.)) - b) * .16
            bot = b * np.array((.90, .885, .94))
            a = np.where(t < .5, top + (b - top) * t * 2, b + (bot - b) * (t * 2 - 1))
            a = np.broadcast_to(a, (c, c, 3)).copy()
            for _ in range(5):                 # 横向淡笔触
                j, h = rng.randint(4, 58), rng.randint(1, 3)
                a[j:j + h] *= 1 + rng.uniform(-.014, .014)
            cell = Image.fromarray(np.clip(np.rint(a), 0, 255).astype(np.uint8))
        else:
            p = Pic(c, c)
            if name == 'chrome2':
                p.grad('#FFFFFF', '#D5DEEA', (0, 0, c, 26)); p.grad('#7F8CAA', '#C7D2E2', (0, 26, c, 44)); p.grad('#E9EFF6', '#B4C0D4', (0, 44, c, c))
            elif name == 'grille':
                p.rect(0, 0, c, c, '#59627F')
                for k in range(8): p.rect(0, k * 8, c, k * 8 + 3.4, '#A9B3C6')
            elif name == 'vent':
                p.rect(0, 0, c, c, '#EEF1F5')
                for k in range(6): p.rr(6, 7 + k * 9, c - 6, 11 + k * 9, 2, '#8C97B0')
            elif name == 'hazard':
                p.rect(0, 0, c, c, '#F6C64B')
                for k in range(-1, 5): p.poly([(k * 21, 0), (k * 21 + 10, 0), (k * 21 - 11 + 10, c), (k * 21 - 21 + 10, c)], '#3A3E55')
            elif name == 'keypad':
                p.rect(0, 0, c, c, '#5F6985')
                for k in range(12): p.rr(9 + k % 3 * 17, 6 + k // 3 * 14, 21 + k % 3 * 17, 16 + k // 3 * 14, 2, '#F4F1EA')
            elif name in ('books1', 'books2'):
                p.rect(0, 0, c, c, '#6B4A42')
                x0 = 0
                cs = ('#EE9DB6', '#9CC8EE', '#F7D567', '#8ED9B5', '#FBF1E0', '#CDB8E8', '#F19A4B', '#5F9FDD')
                while x0 < c:
                    w = rng.choice((4, 5, 6, 7, 8))
                    h = rng.uniform(2, 14)
                    col = rng.choice(cs)
                    p.rect(x0, h, x0 + w - .7, c, col); p.rect(x0 + 1, h + 8, x0 + w - 1.7, h + 12, mix(col, WHITE, .6))
                    x0 += w
            elif name in ('stripeP', 'stripeO'):
                p.rect(0, 0, c, c, WHITE)
                for k in range(4): p.rect(k * 16, 0, k * 16 + 8, c, '#F1A9BF' if name == 'stripeP' else '#F19A4B')
            elif name == 'woodgrain':
                p.rect(0, 0, c, c, '#D8AB7D')
                for k in range(9): p.line([(0, k * 7 + 3), (20, k * 7 + 1), (44, k * 7 + 5), (64, k * 7 + 3)], '#C4935F', 1.1)
            elif name == 'fabric':
                p.rect(0, 0, c, c, '#7FA9D6')
                for k in range(8):
                    for j in range(8): p.circ(k * 8 + 4, j * 8 + 4, 1.4, '#B9D5F0')
            elif name == 'wicker':
                p.rect(0, 0, c, c, '#C49363')
                for k in range(8):
                    for j in range(8): p.rr(k * 8 + (j % 2) * 4 - 4, j * 8 + 1, k * 8 + (j % 2) * 4 + 3, j * 8 + 7, 2, '#E2B988')
            cell = p.out()
        im.paste(cell, (x, y))
        m = 3
        cells[name] = ((x + m) / n, 1 - (y + c - m) / n, (x + c - m) / n, 1 - (y + m) / n)
    save(im, out)
    return cells


# ================================================================ 图集
class Atlas:
    def __init__(s, w, h, alpha=False, bg='#F4F0EA'):
        s.w, s.h, s.items, s.alpha, s.bg = w, h, [], alpha, bg

    def add(s, name, im):
        s.items.append((name, im.out() if isinstance(im, Pic) else im))

    def pack(s, out, pad=4):
        im = Image.new('RGBA' if s.alpha else 'RGB', (s.w, s.h), (0, 0, 0, 0) if s.alpha else rgb(s.bg))
        cells, free, area = {}, [(0, 0, s.w, s.h)], 0
        for name, c in sorted(s.items, key=lambda t: (-max(t[1].size), -t[1].height * t[1].width, t[0])):
            w, h = c.width + pad * 2, c.height + pad * 2
            best = None                        # MaxRects：短边贴合最好的空位
            for f in free:
                if f[2] >= w and f[3] >= h:
                    k = (min(f[2] - w, f[3] - h), f[1], f[0])
                    if best is None or k < best[0]:
                        best = (k, f)
            if best is None:
                raise RuntimeError('图集放不下 %s（%d×%d），已用面积 %.0f%%' % (name, w, h, area / s.w / s.h * 100))
            x, y = best[1][0], best[1][1]
            area += w * h
            nf = []
            for f in free:
                if x >= f[0] + f[2] or x + w <= f[0] or y >= f[1] + f[3] or y + h <= f[1]:
                    nf.append(f)
                    continue
                if x > f[0]: nf.append((f[0], f[1], x - f[0], f[3]))
                if x + w < f[0] + f[2]: nf.append((x + w, f[1], f[0] + f[2] - x - w, f[3]))
                if y > f[1]: nf.append((f[0], f[1], f[2], y - f[1]))
                if y + h < f[1] + f[3]: nf.append((f[0], y + h, f[2], f[1] + f[3] - y - h))
            free = [f for i, f in enumerate(nf) if not any(j != i and g[0] <= f[0] and g[1] <= f[1] and g[0] + g[2] >= f[0] + f[2] and g[1] + g[3] >= f[1] + f[3]
                                                           and (g != f or j < i) for j, g in enumerate(nf))]
            if not s.alpha:                    # 边缘外扩，防 mip 串色
                im.paste(c.resize((w, h)), (x, y))
            im.paste(c, (x + pad, y + pad))
            i = .75
            cells[name] = ((x + pad + i) / s.w, 1 - (y + pad + c.height - i) / s.h, (x + pad + c.width - i) / s.w, 1 - (y + pad + i) / s.h)
        s.used = area / s.w / s.h
        save(im, out)
        return cells
