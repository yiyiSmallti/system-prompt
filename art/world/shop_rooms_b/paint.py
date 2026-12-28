# -*- coding: utf-8 -*-
"""画贴图：手绘感画布、图集打包、平铺底纹、材质登记。全部用代码画，随机种子固定。"""
import colorsys
import contextlib
import math
import os
import random
from pathlib import Path

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

from kit import Cell, Sw, lerp

BASE = Path(__file__).resolve().parent
FONT_DIR = BASE / 'fonts'
FULL = os.environ.get('SRB_FONTS_FULL')          # 只在重做字体子集时用
MATS = {}
USED = {}                                         # 字体 → 用到的字
TEXTS = []                                        # 画过的每一句，供校对

NOTO = {'sans': ('NotoSansCJK-Regular', 2), 'sansb': ('NotoSansCJK-Bold', 2), 'sansk': ('NotoSansCJK-Black', 2),
        'serif': ('NotoSerifCJK-Regular', 2), 'serifb': ('NotoSerifCJK-Bold', 2), 'serifl': ('NotoSerifCJK-Light', 2)}


# ------------------------------------------------------------------ 颜色

def rgb(c):
    if isinstance(c, (tuple, list)):
        return tuple(int(round(v)) for v in c)
    c = c.lstrip('#')
    return tuple(int(c[i:i + 2], 16) for i in range(0, len(c), 2))


def hx(c):
    return '#%02X%02X%02X' % tuple(max(0, min(255, int(round(v)))) for v in c[:3])


def mix(a, b, t):
    a, b = rgb(a), rgb(b)
    return tuple(lerp(a[i], b[i], t) for i in range(3))


def al(c, a):
    """带透明度的颜色，a 0..1。"""
    return tuple(rgb(c)[:3]) + (int(a * 255),)


def tone(c, dl=0.0, ds=0.0, dh=0.0):
    r, g, b = (v / 255 for v in rgb(c)[:3])
    h, l, s = colorsys.rgb_to_hls(r, g, b)
    r, g, b = colorsys.hls_to_rgb((h + dh) % 1, max(0, min(1, l + dl)), max(0, min(1, s + ds)))
    return (r * 255, g * 255, b * 255)


def cool(c, k=.22):
    """往冷紫里压暗，画色块下半截和暗部。"""
    r = mix(c, '#5A4A86', k)
    return tuple(v * (1 - k * .35) for v in r)


# ------------------------------------------------------------------ 字体

_F = {}


def fontpath(key):
    p = FONT_DIR / f'{key}.ttf'
    if not p.exists():
        p = FONT_DIR / f'{key}.otf'
    if FULL:
        if key in NOTO:
            n, i = NOTO[key]
            return f'/usr/share/fonts/opentype/noto/{n}.ttc', i
        return f'{FULL}/{key}.ttf', 0
    return str(p), 0


def font(key, size):
    k = (key, size)
    if k not in _F:
        p, i = fontpath(key)
        _F[k] = ImageFont.truetype(p, size, index=i)
    return _F[k]


_CM = {}


SYMBOL = set('·•☆★→℃&%/()（）—…「」')              # 手写体里常缺的符号，缺了就用黑体补


def note(key, s):
    """登记用到的字并检查字形；返回要用黑体补的符号。"""
    if key not in _CM:
        from fontTools.ttLib import TTFont
        p, i = fontpath(key)
        _CM[key] = set(TTFont(p, fontNumber=i).getBestCmap())
    miss = {c for c in s if ord(c) not in _CM[key] and c not in ' \n'}
    bad = miss - SYMBOL
    assert not bad, (key, s, bad)
    USED.setdefault(key, set()).update(set(s) - miss)
    if miss:
        USED.setdefault('sansb', set()).update(miss)
    TEXTS.append(s)
    return miss


# ------------------------------------------------------------------ 画布

class Canvas:
    """坐标是成品像素，内部放大 ss 倍画完再缩，左上角为原点。"""

    def __init__(s, w, h, bg='#FFFFFF', ss=3, alpha=False):
        s.w, s.h, s.ss, s.alpha = w, h, ss, alpha
        s.im = Image.new('RGBA' if alpha else 'RGB', (int(w * ss), int(h * ss)), tuple(rgb(bg)) + ((0,) if alpha and len(rgb(bg)) == 3 else ()))
        s.d = ImageDraw.Draw(s.im, 'RGBA') if not alpha else ImageDraw.Draw(s.im)
        s.ox = s.oy = 0
        s.wrap = False

    def _c(s, c):
        return tuple(rgb(c)) if c is not None else None

    def _p(s, pts):
        return [((x + s.ox) * s.ss, (y + s.oy) * s.ss) for x, y in pts]

    @contextlib.contextmanager
    def shift(s, x, y):
        a = s.ox, s.oy
        s.ox += x
        s.oy += y
        yield s
        s.ox, s.oy = a

    def tiled(s, fn):
        """把 fn 在四周各画一遍，得到无缝贴图。"""
        for dx in (-s.w, 0, s.w):
            for dy in (-s.h, 0, s.h):
                with s.shift(dx, dy):
                    fn()

    def rect(s, x0, y0, x1, y1, fill=None, r=0, ol=None, lw=0):
        b = s._p([(x0, y0), (x1, y1)])
        if b[1][0] <= b[0][0] or b[1][1] <= b[0][1]:
            return
        q = [b[0][0], b[0][1], b[1][0] - 1, b[1][1] - 1]
        if r > 0:
            s.d.rounded_rectangle(q, r * s.ss, fill=s._c(fill), outline=s._c(ol), width=max(1, int(lw * s.ss)) if ol else 0)
        else:
            s.d.rectangle(q, fill=s._c(fill), outline=s._c(ol), width=max(1, int(lw * s.ss)) if ol else 0)

    def ell(s, cx, cy, rx, ry=None, fill=None, ol=None, lw=0):
        ry = rx if ry is None else ry
        b = s._p([(cx - rx, cy - ry), (cx + rx, cy + ry)])
        s.d.ellipse([b[0][0], b[0][1], b[1][0], b[1][1]], fill=s._c(fill), outline=s._c(ol), width=max(1, int(lw * s.ss)) if ol else 0)

    def line(s, pts, fill, w=1.0, close=False):
        p = s._p(pts)
        if close:
            p = p + [p[0]]
        ww = max(1, int(round(w * s.ss)))
        s.d.line(p, fill=s._c(fill), width=ww, joint='curve')
        if ww > 3 and len(rgb(fill)) == 3:
            r = ww / 2 - .5
            for q in (p if len(p) < 60 else (p[0], p[-1])):
                s.d.ellipse([q[0] - r, q[1] - r, q[0] + r, q[1] + r], fill=s._c(fill))

    def poly(s, pts, fill, ol=None, lw=0):
        s.d.polygon(s._p(pts), fill=s._c(fill))
        if ol:
            s.line(pts, ol, lw, True)

    def arc(s, cx, cy, rx, ry, a0, a1, fill, w=1, n=24):
        s.line([(cx + rx * math.cos(math.radians(lerp(a0, a1, i / n))), cy + ry * math.sin(math.radians(lerp(a0, a1, i / n)))) for i in range(n + 1)], fill, w)

    def stroke(s, pts, w0, w1, fill, mid=None):
        """两头粗细不同的笔触。"""
        n = len(pts)
        L, R = [], []
        for i, (x, y) in enumerate(pts):
            a = pts[max(0, i - 1)]
            b = pts[min(n - 1, i + 1)]
            dx, dy = b[0] - a[0], b[1] - a[1]
            l = math.hypot(dx, dy) or 1
            t = i / (n - 1)
            w = lerp(w0, w1, t) if mid is None else (lerp(w0, mid, t * 2) if t < .5 else lerp(mid, w1, t * 2 - 1))
            L.append((x - dy / l * w / 2, y + dx / l * w / 2))
            R.append((x + dy / l * w / 2, y - dx / l * w / 2))
        s.poly(L + R[::-1], fill)

    def curve(s, pts, n=10):
        out = []
        P = [pts[0]] + list(pts) + [pts[-1]]
        for i in range(1, len(P) - 2):
            for k in range(n):
                t = k / n
                a, b, c, d = P[i - 1], P[i], P[i + 1], P[i + 2]
                out.append(tuple(.5 * (2 * b[j] + (c[j] - a[j]) * t + (2 * a[j] - 5 * b[j] + 4 * c[j] - d[j]) * t * t + (3 * b[j] - a[j] - 3 * c[j] + d[j]) * t ** 3) for j in (0, 1)))
        out.append(tuple(P[-2]))
        return out

    def text(s, x, y, t, f, size, fill, anchor='mm', st=0, sf=None, sp=0, maxw=None):
        miss = note(f, t)
        fk = lambda c, z: font('sansb' if c in miss else f, max(4, int(round(z * s.ss))))
        wid = lambda z: sum(fk(c, z).getlength(c) for c in t) + sp * s.ss * (len(t) - 1) if miss or sp else fk('', z).getlength(t)
        if maxw:
            while wid(size) > maxw * s.ss and size > 4:
                size -= .5
        px, py = (x + s.ox) * s.ss, (y + s.oy) * s.ss
        kw = dict(fill=s._c(fill))
        if st:
            kw.update(stroke_width=int(round(st * s.ss)), stroke_fill=s._c(sf))
        if not sp and not miss:
            s.d.text((px, py), t, anchor=anchor, font=fk('', size), **kw)
        else:
            tot = wid(size)
            cx = px - (tot / 2 if anchor[0] == 'm' else tot if anchor[0] == 'r' else 0)
            for c in t:
                s.d.text((cx, py), c, anchor='l' + anchor[1], font=fk(c, size), **kw)
                cx += fk(c, size).getlength(c) + sp * s.ss
        return size

    def vtext(s, x, y, t, f, size, fill, gap=1.08, **kw):
        """竖排，x 是列中线，y 是第一个字的上沿。"""
        for i, c in enumerate(t):
            if c != ' ':
                s.text(x, y + size * (i * gap + .5), c, f, size, fill, 'mm', **kw)
        return y + size * gap * len(t)

    def vgrad(s, x0, y0, x1, y1, c0, c1, r=0, horiz=False):
        w, h = int((x1 - x0) * s.ss), int((y1 - y0) * s.ss)
        if w <= 0 or h <= 0:
            return
        a, b = np.array(rgb(c0)[:3], float), np.array(rgb(c1)[:3], float)
        n = w if horiz else h
        g = (a + (b - a) * np.linspace(0, 1, n)[:, None]).round().astype(np.uint8)
        arr = np.broadcast_to(g[None, :, :] if horiz else g[:, None, :], (h, w, 3))
        im = Image.fromarray(np.ascontiguousarray(arr), 'RGB')
        m = Image.new('L', (w, h), 0)
        ImageDraw.Draw(m).rounded_rectangle([0, 0, w - 1, h - 1], r * s.ss, fill=255)
        s.im.paste(im, (int((x0 + s.ox) * s.ss), int((y0 + s.oy) * s.ss)), m)

    @contextlib.contextmanager
    def soft(s, blur, a=1.0):
        """画在新图层上，模糊后叠回来。"""
        lay = Image.new('RGBA', s.im.size, (0, 0, 0, 0))
        im, d = s.im, s.d
        s.im, s.d = lay, ImageDraw.Draw(lay)
        try:
            yield s
        finally:
            s.im, s.d = im, d
        arr = np.asarray(lay, np.float32)
        pm = arr.copy()
        pm[..., :3] *= arr[..., 3:4] / 255
        ch = [Image.fromarray(pm[..., i].astype(np.uint8)).filter(ImageFilter.GaussianBlur(blur * s.ss)) for i in range(4)]
        out = np.stack([np.asarray(c, np.float32) for c in ch], -1)
        A = np.clip(out[..., 3:4] / 255, 0, 1) * a
        base = np.asarray(s.im.convert('RGB'), np.float32)
        col = np.where(out[..., 3:4] > .5, out[..., :3] / np.maximum(out[..., 3:4], .5) * 255, 0)
        res = Image.fromarray((base * (1 - A) + np.clip(col, 0, 255) * A).round().astype(np.uint8), 'RGB')
        s.im.paste(res)

    @contextlib.contextmanager
    def tilt(s, deg, cx, cy):
        """画在新图层上，绕 (cx, cy) 转一个角度再叠回来，逆时针为正。"""
        lay = Image.new('RGBA', s.im.size, (0, 0, 0, 0))
        im, d = s.im, s.d
        s.im, s.d = lay, ImageDraw.Draw(lay)
        try:
            yield s
        finally:
            s.im, s.d = im, d
        lay = lay.rotate(deg, Image.BICUBIC, center=((cx + s.ox) * s.ss, (cy + s.oy) * s.ss))
        s.im.paste(lay, (0, 0), lay)

    def paste(s, im, x, y, w=None, h=None, nearest=False):
        if w:
            im = im.resize((int(w * s.ss), int(h * s.ss)), Image.NEAREST if nearest else Image.LANCZOS)
        s.im.paste(im, (int((x + s.ox) * s.ss), int((y + s.oy) * s.ss)), im if im.mode == 'RGBA' else None)

    # ---- 常用小图形
    def star(s, cx, cy, r, fill, k=.45, n=5, a=-90):
        s.poly([(cx + (r if i % 2 == 0 else r * k) * math.cos(math.radians(a + 180 * i / n)), cy + (r if i % 2 == 0 else r * k) * math.sin(math.radians(a + 180 * i / n))) for i in range(2 * n)], fill)

    def heart(s, cx, cy, r, fill):
        pts = []
        for i in range(40):
            t = math.tau * i / 40
            pts.append((cx + r * .062 * 16 * math.sin(t) ** 3, cy - r * .062 * (13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t))))
        s.poly(pts, fill)

    def moon(s, cx, cy, r, fill, bg):
        s.ell(cx, cy, r, r, fill)
        s.ell(cx + r * .45, cy - r * .18, r * .82, r * .82, bg)

    def whale(s, cx, cy, r, body, belly, eye='#FFFFFF', spout=None):
        """小鲸鱼：圆身子、翘尾巴。"""
        o = [(-1.0, .05), (-.96, -.28), (-.7, -.52), (-.3, -.6), (.1, -.5), (.42, -.24), (.66, -.12), (.8, -.3), (.78, -.62), (.94, -.52), (1.04, -.34), (1.2, -.42), (1.32, -.62), (1.36, -.3), (1.18, -.02), (.98, .08), (.78, .3), (.42, .48), (-.1, .56), (-.6, .5), (-.9, .32)]
        s.poly(s.curve([(cx + x * r, cy + y * r) for x, y in o + o[:1]]), body)
        b = [(-.98, .1), (-.7, .2), (-.2, .24), (.3, .2), (.62, .1), (.5, .36), (.3, .46), (-.1, .55), (-.6, .49), (-.9, .31)]
        s.poly(s.curve([(cx + x * r, cy + y * r) for x, y in b + b[:1]]), belly)
        s.ell(cx - .62 * r, cy - .06 * r, .06 * r, .08 * r, eye)
        s.poly(s.curve([(cx + x * r, cy + y * r) for x, y in [(-.2, .2), (-.02, .24), (.12, .62), (-.06, .56), (-.2, .2)]]), tone(body, -.06))
        if spout:
            for k in (-1, 1):
                s.stroke(s.curve([(cx - .34 * r, cy - .66 * r), (cx - .34 * r + k * .06 * r, cy - .92 * r), (cx - .34 * r + k * .26 * r, cy - 1.02 * r), (cx - .34 * r + k * .34 * r, cy - .86 * r)]), .07 * r, .03 * r, spout, .1 * r)

    def cup(s, cx, cy, r, fill, steam=None):
        s.poly(s.curve([(cx - r * .7, cy - r * .3), (cx - r * .62, cy + r * .3), (cx - r * .3, cy + r * .62), (cx + r * .3, cy + r * .62), (cx + r * .62, cy + r * .3), (cx + r * .7, cy - r * .3)], 8), fill)
        s.arc(cx + r * .74, cy + r * .02, r * .26, r * .26, -80, 100, fill, r * .11)
        s.rect(cx - r * .85, cy + r * .7, cx + r * .85, cy + r * .8, fill, r * .05)
        if steam:
            for k in (-.3, 0, .3):
                s.stroke(s.curve([(cx + k * r, cy - r * .42), (cx + (k + .1) * r, cy - r * .62), (cx + (k - .08) * r, cy - r * .82), (cx + (k + .04) * r, cy - r * 1.02)]), r * .09, r * .02, steam)

    def leaf(s, x, y, l, w, ang, fill, vein=None):
        a = math.radians(ang)
        P = []
        for sgn in (1, -1):
            seq = [(t / 10, sgn * math.sin(math.pi * (t / 10) ** .8) * w / 2) for t in range(11)]
            P += seq if sgn > 0 else seq[::-1]
        q = [(x + u * l * math.cos(a) - v * math.sin(a), y + u * l * math.sin(a) + v * math.cos(a)) for u, v in P]
        s.poly(q, fill)
        if vein:
            s.line([(x, y), (x + l * .92 * math.cos(a), y + l * .92 * math.sin(a))], vein, max(.5, w * .05))

    def wheat(s, x, y, l, ang, fill, dark=None):
        a = math.radians(ang)
        ux, uy = math.cos(a), math.sin(a)
        s.line([(x, y), (x + ux * l, y + uy * l)], dark or fill, max(.6, l * .018))
        for i in range(6):
            t = .5 + i * .085
            for k in (-1, 1):
                s.leaf(x + ux * l * t, y + uy * l * t, l * .17, l * .075, ang + k * 28, fill)
        s.leaf(x + ux * l * .98, y + uy * l * .98, l * .18, l * .08, ang, fill)

    def mottle(s, seed, a=.05, n=30, r=(20, 80), c1='#FFFFFF', c0='#000000'):
        """大块柔和的深浅笔触，去掉死平的感觉。"""
        rg = random.Random(seed)
        with s.soft(min(s.w, s.h) * .03 + 2, 1.0):
            for _ in range(n):
                x, y, q = rg.uniform(0, s.w), rg.uniform(0, s.h), rg.uniform(*r)
                s.ell(x, y, q * rg.uniform(.8, 2.0), q * .5, al(c1 if rg.random() < .5 else c0, a * rg.uniform(.4, 1)))

    def panel(s, x0, y0, x1, y1, fill, r=0, lw=1.5, hi=.16, lo=.14):
        """带手绘高光和暗边的小面板。"""
        s.rect(x0, y0, x1, y1, tone(fill, -lo * .6), r)
        s.vgrad(x0 + lw * .6, y0, x1 - lw * .6, y1 - lw, tone(fill, hi * .45), fill, max(0, r - lw * .3))
        s.line([(x0 + r + lw, y0 + lw * .6), (x1 - r - lw, y0 + lw * .6)], al('#FFFFFF', .5), lw * .8)

    def out(s, size=None):
        return s.im.resize(size or (int(s.w), int(s.h)), Image.LANCZOS)


# ------------------------------------------------------------------ 图集

class Atlas:
    def __init__(s, tex, mat, w=2048, h=None, alpha=False, ss=3, pad=5):
        s.tex, s.mat, s.w, s.h, s.alpha, s.ss, s.pad = tex, mat, w, h or w, alpha, ss, pad
        s.cells = {}

    def cell(s, key, w, h, fn, ss=None, bg='#FFFFFF', mat=None, zoom=1.0):
        """登记一格；fn(c) 拿到画布，坐标以成品像素计。重复的 key 直接复用。"""
        if key not in s.cells:
            c = Cell(s, key, int(round(w * zoom)), int(round(h * zoom)), fn, mat)
            c.bg = bg
            c.ss = ss or s.ss
            c.logical = (int(w), int(h))
            s.cells[key] = c
        return s.cells[key]

    def sw(s, color, hi=None, lo=None, k=.13, mat=None):
        """色块。hi/lo 可以指定亮边和底部颜色，k 是上下深浅差。"""
        color = hx(rgb(color))
        key = ('sw', color, hi, lo, k)
        if key not in s.cells:
            top = tone(color, k * .28)
            bot = lo or cool(color, k * 1.15)
            edge = hi or hx(mix(tone(color, .1, .03), '#FFF6E6', .3))

            def fn(c):
                c.vgrad(0, 0, c.w * .34, c.h, top, bot)
                c.vgrad(c.w * .34, 0, c.w * .68, c.h, tone(edge, .02), mix(edge, color, .35))
                c.vgrad(c.w * .68, 0, c.w, c.h, cool(color, .3), cool(color, .42))
            c = Sw(s, key, 42, 40, fn, mat)
            c.bg, c.ss, c.logical = color, 1, (42, 40)
            s.cells[key] = c
        c = s.cells[key]
        return c.on(mat) if mat else c

    def pack(s):
        """天际线装箱，从高到矮。"""
        todo = sorted(s.cells.values(), key=lambda c: (-c.h, -c.w, str(c.key)))
        sky = [(0, 0, s.w)]
        p = s.pad
        for c in todo:
            w, h = c.w + 2 * p, c.h + 2 * p
            best = None
            for i in range(len(sky)):
                x = sky[i][0]
                if x + w > s.w:
                    continue
                y, need, j = 0, w, i
                while need > 0:
                    y = max(y, sky[j][1])
                    need -= sky[j][2]
                    j += 1
                    if need > 0 and j >= len(sky):
                        y = 1e9
                        break
                if y + h <= s.h and (best is None or (y, x) < best[:2]):
                    best = (y, x)
            if best is None:
                used = sum((q.w + 2 * p) * (q.h + 2 * p) for q in todo) / s.w / s.h
                raise RuntimeError(f'{s.tex} 装不下 {c.key} {c.w}x{c.h}，总占用 {used:.2f}')
            y, x = best
            c.rect = (x + p, y + p, c.w, c.h)
            new = []
            for (sx, sy, sw_) in sky:
                a, b = sx, sx + sw_
                if b <= x or a >= x + w:
                    new.append((sx, sy, sw_))
                else:
                    if a < x:
                        new.append((a, sy, x - a))
                    if b > x + w:
                        new.append((x + w, sy, b - x - w))
            new.append((x, y + h, w))
            new.sort()
            sky = []
            for q in new:
                if sky and sky[-1][1] == q[1] and sky[-1][0] + sky[-1][2] == q[0]:
                    sky[-1] = (sky[-1][0], q[1], sky[-1][2] + q[2])
                else:
                    sky.append(q)
        s.fill = sum((q.w + 2 * p) * (q.h + 2 * p) for q in todo) / s.w / s.h

    def resolve(s, cell, uv):
        x, y, w, h = cell.rect
        e = .6
        return [((x + min(w - e, max(e, u * w))) / s.w, 1 - (y + min(h - e, max(e, (1 - v) * h))) / s.h) for u, v in uv]

    def render(s, path, save=True):
        im = Image.new('RGBA' if s.alpha else 'RGB', (s.w, s.h), (128, 128, 128, 0) if s.alpha else (200, 196, 204))
        for c in s.cells.values():
            lw, lh = c.logical
            cv = Canvas(lw, lh, c.bg, c.ss, s.alpha)
            c.fn(cv)
            t = cv.out((c.w, c.h))
            x, y, w, h = c.rect
            p = s.pad
            a = np.pad(np.asarray(t), ((p, p), (p, p), (0, 0)), 'edge')
            im.paste(Image.fromarray(a), (x - p, y - p))
        if s.alpha:
            im = bleed(im)
        if save:
            save_png(im, path)
        return im


def bleed(im, n=24):
    """透明处的颜色往外扩，免得缩小时发黑边。"""
    a = np.asarray(im).astype(np.float32)
    rgb_, al_ = a[..., :3].copy(), a[..., 3:4]
    m = al_ > 8
    rgb_[~np.repeat(m, 3, -1)] = 0
    w = m.astype(np.float32)
    acc, ww = rgb_.copy(), w.copy()
    for _ in range(n):
        s_, t_ = acc.copy(), ww.copy()
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            s_ += np.roll(acc, (dy, dx), (0, 1))
            t_ += np.roll(ww, (dy, dx), (0, 1))
        fill = (ww[..., 0] < .5) & (t_[..., 0] > 0)
        acc[fill] = (s_ / np.maximum(t_, 1e-6))[fill]
        ww[fill] = 1
    out = np.concatenate([np.where(m, a[..., :3], acc), al_], -1)
    return Image.fromarray(out.round().astype(np.uint8), 'RGBA')


def save_png(im, path, colors=None):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    if colors:
        if im.mode == 'RGBA':
            im = im.quantize(colors, method=Image.Quantize.FASTOCTREE, dither=Image.Dither.NONE)
        else:
            im = im.quantize(colors, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
    im.save(path, optimize=True)


def shade_of(color, k=.24, v=.90):
    """背光色：往淡紫里带一点，略压暗。不灰、不黑，也不把木头染成紫的。"""
    r = mix(color, '#7466B8', k)
    return hx(tuple(q * v for q in r))


def mat(name, kind='opaque', color='#FFFFFF', shade=None, tex=None, night=0, **kw):
    """登记材质。"""
    d = {"kind": kind, "color": hx(rgb(color)), "shade": hx(rgb(shade or shade_of(color))), "tex": tex or "", "night": night}
    d.update(kw)
    if name in MATS:
        assert MATS[name] == d, (name, MATS[name], d)
    MATS[name] = d
    return name


# ------------------------------------------------------------------ 平铺底纹（中性色，由材质颜色染）

def _pil(a):
    return Image.fromarray(np.clip(a, 0, 255).round().astype(np.uint8), 'RGB')


def _down(im, n):
    return im.resize((n, n), Image.LANCZOS)


def tex_wood(n=1024, seed=3, ss=2):
    """木纹，纹理沿 U。"""
    rg = random.Random(seed)
    c = Canvas(n, n, '#F6EEE4', ss)
    for i in range(34):
        y, h, a = rg.uniform(0, n), rg.uniform(14, 70), rg.uniform(.10, .30)
        col = rg.choice(['#E4D2C0', '#FFFaf2', '#EAD8C4', '#DCC6B4'])
        ph = [rg.uniform(0, math.tau) for _ in range(3)]
        f = lambda x: y + 7 * math.sin(math.tau * x / n + ph[0]) + 3 * math.sin(math.tau * 2 * x / n + ph[1])
        top = [(x, f(x)) for x in range(0, n + 1, 32)]
        c.tiled(lambda: c.poly(top + [(x, yy + h) for x, yy in top[::-1]], al(col, a)))
    im = c.im.filter(ImageFilter.GaussianBlur(5 * ss))
    c.im.paste(im)
    # 山形纹
    for i in range(5):
        cx, cy, L = rg.uniform(0, n), rg.uniform(0, n), rg.uniform(170, 330)
        m = rg.randint(4, 6)
        for k in range(m):
            t = (k + 1) / m
            pts = []
            for j in range(41):
                a = math.tau * j / 40
                pts.append((cx + math.cos(a) * L * t * (1.35 if math.cos(a) > 0 else 1), cy + math.sin(a) * abs(math.sin(a)) ** .4 * 34 * t ** 1.2 + 3 * math.sin(a * 3 + k)))
            col = al('#B08D72', .34 - .03 * k)
            c.tiled(lambda: c.line(pts, col, rg.choice([1.2, 1.6, 2.2])))
    for i in range(130):
        y, w = rg.uniform(0, n), rg.choice([.8, 1, 1.2, 1.8, 2.6])
        A, B, p0, p1 = rg.uniform(1, 6), rg.uniform(.5, 2.5), rg.uniform(0, 7), rg.uniform(0, 7)
        x0 = rg.uniform(0, n)
        L = n if rg.random() < .35 else rg.uniform(120, 620)
        pts = [(x0 + L * t / 30, y + A * math.sin(math.tau * (x0 + L * t / 30) / n + p0) + B * math.sin(math.tau * 3 * (x0 + L * t / 30) / n + p1)) for t in range(31)]
        col = al(rg.choice(['#B9977C', '#C7A88E', '#A98468', '#FFFFFF']), rg.uniform(.18, .5))
        c.tiled(lambda: c.stroke(pts, w * .3, w * .3, col, w * 1.3))
    return c.out()


def _sample(src, u, v):
    n = src.shape[0]
    return src[(v.astype(int)) % n, (u.astype(int)) % n]


def tex_planks(wood, n=1024, rows=8, lens=(.45, .7), seed=5, gap=2.0, vary=.09, ss=2):
    """长条地板，沿 U。每块取木纹的不同位置，深浅略有不同。"""
    rg = random.Random(seed)
    src = np.asarray(wood).astype(np.float32)
    N = n * ss
    out = np.zeros((N, N, 3), np.float32)
    rh = N // rows
    yy, xx = np.mgrid[0:rh, 0:N]
    for r in range(rows):
        cuts = [rg.uniform(0, 1)]
        tot = 0
        ls = []
        while tot < 1 - lens[0] * .7:
            l = min(rg.uniform(*lens), 1 - tot)
            if 1 - tot - l < lens[0] * .7:
                l = 1 - tot
            ls.append(l)
            tot += l
        x = cuts[0]
        for l in ls:
            a, w = int(x * N), int(round(l * N))
            ox, oy = rg.randrange(n), rg.randrange(n)
            t = 1 + rg.uniform(-vary, vary)
            hue = np.array([1, 1 + rg.uniform(-.02, .015), 1 + rg.uniform(-.045, .02)])
            u = np.arange(w)
            U, V = np.meshgrid(u, np.arange(rh))
            tile = _sample(src, U / ss * 1.0 + ox, V / ss + oy) * t * hue
            e = np.minimum(np.minimum(U, w - 1 - U), np.minimum(V, rh - 1 - V)) / ss
            k = np.clip(e / gap, 0, 1)[..., None]
            tile = tile * (.62 + .38 * k)
            hi = ((V / ss > gap) & (V / ss < gap * 2.2) & (e > gap))[..., None]
            tile = np.where(hi, tile * 1.0 + 12, tile)
            ix = (a + u) % N
            out[r * rh:(r + 1) * rh, ix] = tile
            x += l
    return _down(_pil(out), n)


def tex_herring(wood, n=1024, k=5, seed=8, gap=2.0, vary=.1, ss=2):
    """人字拼。一格 2k×2k 块，铺的时候贴图坐标再转 45 度。"""
    rg = np.random.RandomState(seed)
    src = np.asarray(wood).astype(np.float32)
    N = n * ss
    c = 2 * k
    y, x = np.mgrid[0:N, 0:N].astype(np.float64)
    x, y = x / N * c, y / N * c
    i, j = np.floor(x).astype(int), np.floor(y).astype(int)
    m = (i - j) % c
    hor = m < k
    al_ = np.where(hor, (x - i) + m, (y - j) + (c - 1 - m))        # 沿长边 0..k
    ac = np.where(hor, y - j, x - i)                                # 横向 0..1
    si, sj = np.where(hor, i - m, i) % c, np.where(hor, j, j - (c - 1 - m)) % c
    idn = si * c + sj + np.where(hor, 0, c * c)
    tab = rg.rand(2 * c * c, 5)
    px = n / c
    U, V = al_ * px + tab[idn, 0] * n, ac * px + tab[idn, 1] * n
    img = _sample(src, U, V)
    t = 1 + (tab[idn, 2] - .5) * 2 * vary
    img = img * t[..., None]
    img[..., 2] *= 1 - tab[idn, 3] * .05
    e = np.minimum(np.minimum(al_, k - al_), np.minimum(ac, 1 - ac)) * px
    img *= (.58 + .42 * np.clip(e / gap, 0, 1))[..., None]
    hi = (e > gap) & (e < gap * 2) & (ac < .5)
    img[hi] += 10
    return _down(_pil(img), n)


def tex_plaster(n=512, seed=11, a=.05, ss=2):
    """刷过的墙：几乎看不出来的宽笔触。"""
    rg = random.Random(seed)
    c = Canvas(n, n, '#FBF9F6', ss)
    for i in range(150):
        x, y, L, w = rg.uniform(0, n), rg.uniform(0, n), rg.uniform(50, 150), rg.uniform(14, 40)
        an = rg.uniform(0, 3.14)
        pts = [(x + L * t / 8 * math.cos(an), y + L * t / 8 * math.sin(an) + 5 * math.sin(t)) for t in range(9)]
        col = al(rg.choice(['#FFFFFF', '#F6F2EE', '#F9F6F2']), rg.uniform(.10, .26))
        c.tiled(lambda: c.stroke(pts, w * .3, w * .2, col, w))
    im = c.im.filter(ImageFilter.GaussianBlur(5 * ss))
    c.im.paste(im)
    return c.out()


def tex_tiles(n=512, nx=6, ny=6, seed=2, grout='#CFCBD0', gap=2.2, vary=.05, off=0.0, r=3, ss=3, alt=None):
    """釉面砖：每块深浅不同，左上高光、右下暗边。alt=(列行函数) 可换色。"""
    rg = random.Random(seed)
    c = Canvas(n, n, grout, ss)
    w, h = n / nx, n / ny

    for j in range(ny):
        for i in range(nx):
            x0 = i * w + (off * w if j % 2 else 0)
            base = alt(i, j) if alt else '#FFFFFF'
            t = rg.uniform(-vary, 0)
            f = tone(base, t)
            x, y = x0 + gap / 2, j * h + gap / 2
            X, Y = x0 + w - gap / 2, (j + 1) * h - gap / 2

            def one():
                c.rect(x, y, X, Y, tone(f, -.075), r)
                c.rect(x, y, X - 1.6, Y - 1.8, f, r)
                c.line([(x + r + 1, y + 2.2), (X - r - 6, y + 2.2)], al('#FFFFFF', .75), 1.6)
                c.line([(x + 2.2, y + r + 1), (x + 2.2, y + h * .45)], al('#FFFFFF', .6), 1.4)
            for dx in (0, -n):
                with c.shift(dx, 0):
                    one()
    return c.out()


def tex_terrazzo(n=1024, seed=4, bg='#FBF4EA', chips=('#F2A493', '#E77D6C', '#D9C3A9', '#C9BFC6', '#FFFFFF', '#E8C98E', '#F7CFC3'), ss=2, cnt=520):
    rg = random.Random(seed)
    c = Canvas(n, n, bg, ss)
    done = []
    for i in range(cnt):
        r = rg.choice([5, 6, 7, 9, 12, 15, 20]) * rg.uniform(.8, 1.15)
        for _ in range(30):
            x, y = rg.uniform(0, n), rg.uniform(0, n)
            if all(min(abs(x - a), n - abs(x - a)) ** 2 + min(abs(y - b), n - abs(y - b)) ** 2 > (r + q + 4) ** 2 for a, b, q in done):
                break
        else:
            continue
        done.append((x, y, r))
        m = rg.randint(4, 6)
        a0 = rg.uniform(0, 7)
        pts = [(x + r * rg.uniform(.7, 1.1) * math.cos(a0 + math.tau * k / m), y + r * rg.uniform(.6, 1.0) * math.sin(a0 + math.tau * k / m)) for k in range(m)]
        col = rg.choice(chips)
        c.tiled(lambda: c.poly(pts, col))
    return c.out()


def tex_hex(n=512, cols=6, seed=6, grout='#E9E2D6', pal=('#FFFFFF',), pick=None, ss=3, gap=1.6):
    """六角小砖，竖向周期取 rows=cols（略压扁，肉眼看不出）。"""
    rg = random.Random(seed)
    c = Canvas(n, n, grout, ss)
    w = n / cols
    rows = 2 * round(cols * 1.1547 / 2)
    h = n / rows
    R = h / 1.5
    for j in range(rows):
        for i in range(cols):
            x, y = (i + (.5 if j % 2 else 0)) * w + w / 2, j * h + h / 2
            col = tone(pick(i, j) if pick else rg.choice(pal), rg.uniform(-.03, .02))
            pts = [(x + sx * (w / 2 - gap / 2), y + sy * (R - gap / 2)) for sx, sy in ((0, -1), (1, -.5), (1, .5), (0, 1), (-1, .5), (-1, -.5))]
            c.tiled(lambda: (c.poly(pts, col), c.line([pts[5], pts[0], pts[1]], al('#FFFFFF', .28), 1)))
    return c.out()


def tex_brick(n=1024, rows=12, cols=4, seed=9, pal=('#FFFFFF',), grout='#D8CFC8', ss=2, gap=5):
    rg = random.Random(seed)
    c = Canvas(n, n, grout, ss)
    w, h = n / cols, n / rows
    for j in range(rows):
        for i in range(cols):
            x = i * w + (w / 2 if j % 2 else 0)
            col = tone(rg.choice(pal), rg.uniform(-.07, .03))
            q = [rg.uniform(-1.5, 1.5) for _ in range(4)]

            def one():
                a, b, d, e = x + gap / 2, j * h + gap / 2, x + w - gap / 2, (j + 1) * h - gap / 2
                c.rect(a + q[0], b + q[1], d + q[2], e + q[3], tone(col, -.09), 5)
                c.rect(a + q[0], b + q[1], d + q[2] - 3, e + q[3] - 4, col, 5)
                c.line([(a + 9, b + 5 + q[1]), (d - 26, b + 5 + q[1])], al('#FFFFFF', .4), 2.4)
            for dx in (0, -n):
                with c.shift(dx, 0):
                    one()
    return c.out()


def tex_sky(w=1024, h=512, seed=21):
    """窗外：明亮的渐变，淡淡的云、远楼和樱花团。"""
    rg = random.Random(seed)
    c = Canvas(w, h, '#FFFFFF', 2)
    c.vgrad(0, 0, w, h * .72, '#8FCBF5', '#FDF3E6')
    c.vgrad(0, h * .72, w, h, '#FDF3E6', '#F3E6DA')
    with c.soft(5):
        for i in range(14):
            x, y = rg.uniform(0, w), rg.uniform(h * .08, h * .42)
            for k in range(6):
                c.ell(x + k * 20 - 50, y + rg.uniform(-6, 6), rg.uniform(18, 34), rg.uniform(8, 15), al('#FFFFFF', .85))
    with c.soft(2.4):
        x = 0
        while x < w:
            bw, bh = rg.uniform(26, 74), rg.uniform(60, 170)
            c.rect(x, h * .72 - bh, x + bw, h * .74, rg.choice(['#D3E4F3', '#DDE6F4', '#E7E2F2', '#F3E4E6', '#DCEBF0']))
            for r in range(int(bh // 18)):
                for q in range(int(bw // 14)):
                    c.rect(x + 5 + q * 14, h * .72 - bh + 8 + r * 18, x + 11 + q * 14, h * .72 - bh + 17 + r * 18, al('#FFFFFF', .7))
            x += bw + rg.uniform(-4, 10)
    with c.soft(4):
        for i in range(80):
            x, y = rg.uniform(0, w), h * .72 - rg.uniform(-6, 44)
            c.ell(x, y, rg.uniform(14, 34), rg.uniform(12, 24), rg.choice(['#F8CBD9', '#FBDCE5', '#F6BFD0', '#FDE9EE']))
        c.rect(0, h * .74, w, h * .79, '#EBD9CF')
        c.rect(0, h * .79, w, h * .86, '#DCD6DC')
    im = c.out()
    # 左右接得上
    a = np.asarray(im).astype(np.float32)
    k = 48
    t = np.linspace(0, 1, k)[None, :, None]
    a[:, :k] = a[:, :k] * t + a[:, -1:, :] * (1 - t)
    return _pil(a)


def tex_steam(n=256):
    """热气贴片：下实上虚的卷曲白气。"""
    y, x = np.mgrid[0:n, 0:n] / n
    a = np.zeros((n, n))
    for k, (cx, w, ph, s) in enumerate(((.36, .10, 0, 1), (.55, .13, 1.4, .9), (.68, .08, 2.6, .8))):
        c = cx + .08 * np.sin(y * 7 + ph) + .03 * np.sin(y * 15 + ph)
        d = np.abs(x - c) / (w * (1.15 - .35 * y))
        a = np.maximum(a, s * np.clip(1 - d, 0, 1) ** 1.2)
    a *= np.clip((1 - np.abs(y - .55) / .5), 0, 1) ** .8
    a *= np.clip(np.minimum(x, 1 - x) * 6, 0, 1)
    out = np.zeros((n, n, 4), np.uint8)
    out[..., :3] = 255
    out[..., 3] = np.clip(a * 235, 0, 255)
    return Image.fromarray(out, 'RGBA')


def tex_carpet(n=1024, seed=12):
    """电玩城地毯：深靛底上撒荧光色的圆环、折线、三角和像素星。"""
    rg = random.Random(seed)
    c = Canvas(n, n, '#231A4E', 2)
    for i in range(70):
        x, y, r = rg.uniform(0, n), rg.uniform(0, n), rg.uniform(40, 120)
        col = al(rg.choice(['#2C2160', '#1D1543', '#2A2A6A']), .55)
        c.tiled(lambda: c.ell(x, y, r, r * .7, col))
    done = []
    pal = ['#FF4FB0', '#2BD9EC', '#FFD25A', '#8F66FF', '#5AE0A0']
    for i in range(150):
        r = rg.choice([16, 22, 28, 34, 44])
        for _ in range(40):
            x, y = rg.uniform(0, n), rg.uniform(0, n)
            if all(min(abs(x - a), n - abs(x - a)) ** 2 + min(abs(y - b), n - abs(y - b)) ** 2 > (r + q + 9) ** 2 for a, b, q in done):
                break
        else:
            continue
        done.append((x, y, r))
        col, k, a = mix(rg.choice(pal), '#231A4E', .22), rg.randrange(6), rg.uniform(0, 360)
        ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
        R = lambda u, v: (x + u * ca - v * sa, y + u * sa + v * ca)

        def one():
            if k == 0:
                c.ell(x, y, r * .62, None, None, col, 5)
            elif k == 1:
                c.line([R((t / 6 - .5) * r * 1.9, (r * .34 if t % 2 else -r * .34)) for t in range(7)], col, 6)
            elif k == 2:
                q = [R(math.cos(math.tau * t / 3) * r * .72, math.sin(math.tau * t / 3) * r * .72) for t in range(3)]
                c.line(q, col, 5, True)
            elif k == 3:
                u = r * .26
                for i_, j_ in ((0, -2), (-1, -1), (0, -1), (1, -1), (-2, 0), (-1, 0), (0, 0), (1, 0), (2, 0), (-1, 1), (0, 1), (1, 1), (0, 2)):
                    c.rect(x + (i_ - .5) * u, y + (j_ - .5) * u, x + (i_ + .5) * u + .6, y + (j_ + .5) * u + .6, col)
            elif k == 4:
                c.line(c.curve([R((t / 5 - .5) * r * 2, math.sin(t * 2.4) * r * .38) for t in range(6)]), col, 7)
            else:
                for t in range(3):
                    p = R((t - 1) * r * .55, 0)
                    c.ell(p[0], p[1], r * .16, None, col)
        c.tiled(one)
    return c.out()


def tex_pixwall(n=512, k=16, seed=7):
    """像素马赛克墙：方块深浅不一，零星几块偏亮。"""
    rg = random.Random(seed)
    c = Canvas(n, n, '#FFFFFF', 2)
    u = n / k
    for j in range(k):
        for i in range(k):
            t = rg.random()
            v = 246 if t > .93 else rg.choice([196, 204, 210, 216])
            col = (v, v - 4, 250 if t > .93 else min(255, v + 12))
            c.rect(i * u, j * u, (i + 1) * u, (j + 1) * u, tuple(q * .90 for q in col))
            c.rect(i * u + 1.4, j * u + 1.4, (i + 1) * u - 1.4, (j + 1) * u - 1.4, col)
            c.rect(i * u + 1.4, j * u + 1.4, (i + 1) * u - 1.4, j * u + 3.4, tuple(min(255, q + 14) for q in col))
    return c.out()


def tex_beam(n=128, top=.30):
    """灯下的光锥：形状、两侧和下端的虚化都画在贴图里，贴片边上没有硬线。"""
    v = np.linspace(1, 0, n)[:, None]
    x = np.abs(np.linspace(-1, 1, n))[None, :]
    half = 1 + (top - 1) * v
    q = np.clip(x / half, 0, 1)
    side = 1 - q * q * (3 - 2 * q)
    a = side * v ** 1.25 * np.clip(v / .12, 0, 1)
    out = np.zeros((n, n, 4), np.uint8)
    out[..., :3] = 255
    out[..., 3] = np.clip(a * 255, 0, 255)
    return Image.fromarray(out, 'RGBA')
