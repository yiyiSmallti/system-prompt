"""手绘感贴图：全部用 PIL 画，固定随机种子。

asphalt.png  沥青，平铺 6.4 米
pave.png     人行道花砖，横向平铺 8 米，每条带对应一种花色（进深 1.42 米）和一条小方石带
trim.png     横向平铺 10 米的边条：路缘石、平石、盲道、标线白、标线黄、彩色铺装、坡道石板……
detail.png   地面上的单件：井盖、篦子、树池盖板、路口拼花、各种盖板
props.png    街道设施的色块、条纹、面板、箱体彩绘、告示、道旗
sign.png     夜里自发光的牌面：路名牌、指路牌、交通标志、导览图
signal.png   信号灯灯面
cut.png      镂空：铁丝网、花瓣、草
"""
import json
import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from scipy.ndimage import map_coordinates, distance_transform_edt

SS = 2
FONT_DIR = '/usr/share/fonts/opentype/noto/'
_fonts = {}


def font(size, kind='b'):
    key = (int(size), kind)
    if key not in _fonts:
        f = {'b': 'NotoSansCJK-Bold.ttc', 'r': 'NotoSansCJK-Regular.ttc', 's': 'NotoSerifCJK-Bold.ttc'}[kind]
        _fonts[key] = ImageFont.truetype(FONT_DIR + f, int(size), index=2)
    return _fonts[key]


def rgb(h):
    if isinstance(h, str):
        h = h.lstrip('#')
        return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))
    return tuple(int(round(x)) for x in h[:3])


def mix(a, b, t):
    a, b = rgb(a), rgb(b)
    return tuple(int(round(a[i] + (b[i] - a[i]) * t)) for i in range(3))


def mul(c, k):
    c = rgb(c)
    return tuple(int(min(255, max(0, round(x * k)))) for x in c)


def pnoise(h, w, gy, gx, rng):
    """四方连续的平滑噪声，0–1。"""
    g = rng.random((gy, gx))
    Y, X = np.meshgrid(np.linspace(0, gy, h, endpoint=False), np.linspace(0, gx, w, endpoint=False), indexing='ij')
    return map_coordinates(g, [Y, X], order=3, mode='grid-wrap')


PAL = dict(
    navy='#4C5A7C', navy_d='#363F5E', slate='#6E7996', gray_l='#D9DDE6', gray_m='#AFB6C4', gray_d='#7A8296', black='#2D3145',
    white='#F8F6F1', cream='#F2E8DA', red='#E4584E', red_d='#B8404A', orange='#F28C3E', yellow='#F7C649', yellow_d='#DDA136',
    pink='#F6C6D6', pink_d='#E68FAE', sky='#9CC8EE', blue='#3F7ACB', blue_d='#2D5799', green='#3FBF7F', green_d='#2B8F66', sage='#93B8A6',
    wood='#CDA074', wood_d='#A0744F', concrete='#CFCDCD', concrete_d='#A9A7B2', rubber='#3D4053', metal='#BAC5D3', metal_l='#DFE6EE',
    brass='#DDBB66', soil='#94735F', gravel='#C0B9B4', glass='#7FA7CC', terra='#DB8767', warm='#FFF0CC', sand='#E6CFA3', wire='#4A5068')


# ================================================================ 图集
class Atlas:
    def __init__(self, name, w, h, bg=(200, 200, 205), alpha=False, pad=6):
        self.name, self.w, self.h, self.pad = name, w, h, pad
        self.items, self.bands, self.rects = [], [], {}
        self.alpha, self.bg = alpha, bg

    def add(self, name, w, h, fn):
        """fn(draw, img, W, H) 在放大 SS 倍的画布上画。"""
        img = Image.new('RGBA' if self.alpha else 'RGB', (w * SS, h * SS), self.bg + ((0,) if self.alpha else ()))
        d = ImageDraw.Draw(img)
        r = fn(d, img, w * SS, h * SS)
        img = r if isinstance(r, Image.Image) else img
        self.items.append((name, img.resize((w, h), Image.LANCZOS)))

    def add_img(self, name, img):
        self.items.append((name, img))

    def band(self, name, img):
        """横向铺满整张图的条带，可沿 U 平铺。"""
        assert img.width == self.w, (name, img.width)
        self.bands.append((name, img))

    def pack(self):
        out = Image.new('RGBA' if self.alpha else 'RGB', (self.w, self.h), self.bg + ((0,) if self.alpha else ()))
        pad = self.pad
        y = 0
        for name, im in self.bands:
            a = np.array(im)
            a = np.concatenate([np.repeat(a[:1], pad // 2, 0), a, np.repeat(a[-1:], pad // 2, 0)])
            out.paste(Image.fromarray(a), (0, y))
            self.rects[name] = (0.0, 1 - (y + pad // 2 + im.height) / self.h, 1.0, 1 - (y + pad // 2) / self.h)
            y += im.height + pad
            assert y <= self.h, f'{self.name} 条带装不下：{name} 到 {y}/{self.h}'
        shelves = []
        for name, im in sorted(self.items, key=lambda t: (-t[1].height, -t[1].width, t[0])):
            w, h = im.width + 2 * pad, im.height + 2 * pad
            for s in shelves:
                if s[1] >= h and s[2] + w <= self.w:
                    break
            else:
                s = [y, h, 0]
                y += h
                assert y <= self.h, f'{self.name} 装不下：{name} 到 {y}/{self.h}'
                shelves.append(s)
            a = np.array(im)
            if self.alpha:
                a = bleed(a)
            a = np.pad(a, ((pad, pad), (pad, pad), (0, 0)), mode='edge')
            if self.alpha:
                a[:pad, :, 3] = a[-pad:, :, 3] = 0
                a[:, :pad, 3] = a[:, -pad:, 3] = 0
            out.paste(Image.fromarray(a), (s[2], s[0]))
            x0, y0 = s[2] + pad, s[0] + pad
            self.rects[name] = (x0 / self.w, 1 - (y0 + im.height) / self.h, (x0 + im.width) / self.w, 1 - y0 / self.h)
            s[2] += w
        self.used = y / self.h
        return out


def bleed(a):
    """透明处填上最近的颜色，缩小时不出黑边。"""
    m = a[:, :, 3] > 8
    if m.all() or not m.any():
        return a
    _, (iy, ix) = distance_transform_edt(~m, return_indices=True)
    b = a.copy()
    b[:, :, :3] = a[iy, ix, :3]
    return b


# ================================================================ 画笔
def text(d, xy, s, size, fill, kind='b', anchor='mm', stroke=0, sfill=None, sp=0):
    f = font(size, kind)
    if not sp:
        d.text(xy, s, font=f, fill=fill, anchor=anchor, stroke_width=stroke, stroke_fill=sfill)
        return
    ws = [d.textlength(c, font=f) for c in s]
    tot = sum(ws) + sp * (len(s) - 1)
    x = xy[0] - (tot / 2 if anchor[0] == 'm' else 0)
    for c, w in zip(s, ws):
        d.text((x, xy[1]), c, font=f, fill=fill, anchor='l' + anchor[1], stroke_width=stroke, stroke_fill=sfill)
        x += w + sp


def vtext(d, x, y0, s, size, fill, gap=1.08, kind='b', stroke=0, sfill=None):
    for i, c in enumerate(s):
        d.text((x, y0 + size * gap * (i + 0.5)), c, font=font(size, kind), fill=fill, anchor='mm', stroke_width=stroke, stroke_fill=sfill)


def rr(d, box, r, fill=None, outline=None, width=1):
    d.rounded_rectangle(box, r, fill=fill, outline=outline, width=width)


def limb(d, pts, w, c):
    d.line([tuple(p) for p in pts], fill=c, width=int(w), joint='curve')
    for x, y in (pts[0], pts[-1]):
        d.ellipse([x - w / 2, y - w / 2, x + w / 2, y + w / 2], fill=c)


def person(d, cx, cy, s, c, pose='walk', flip=1):
    """象形小人，s 是全身高，(cx,cy) 是身体中心。"""
    f = flip
    P = lambda x, y: (cx + f * x * s, cy + y * s)
    r = 0.095 * s
    hx, hy = P(0.03 if pose == 'walk' else 0.0, -0.40)
    d.ellipse([hx - r, hy - r, hx + r, hy + r], fill=c)
    if pose == 'walk':
        limb(d, [P(0.0, -0.22), P(-0.02, 0.04)], 0.16 * s, c)
        limb(d, [P(-0.01, 0.05), P(0.12, 0.23), P(0.20, 0.45)], 0.095 * s, c)
        limb(d, [P(-0.03, 0.05), P(-0.09, 0.25), P(-0.24, 0.43)], 0.095 * s, c)
        limb(d, [P(0.03, -0.24), P(0.17, -0.09), P(0.27, -0.03)], 0.07 * s, c)
        limb(d, [P(-0.03, -0.24), P(-0.17, -0.12), P(-0.21, 0.04)], 0.07 * s, c)
    elif pose == 'stand':
        limb(d, [P(0, -0.21), P(0, 0.05)], 0.20 * s, c)
        limb(d, [P(-0.055, 0.05), P(-0.06, 0.45)], 0.095 * s, c)
        limb(d, [P(0.055, 0.05), P(0.06, 0.45)], 0.095 * s, c)
        limb(d, [P(-0.12, -0.24), P(-0.17, 0.05)], 0.065 * s, c)
        limb(d, [P(0.12, -0.24), P(0.17, 0.05)], 0.065 * s, c)
    elif pose == 'dig':
        limb(d, [P(-0.02, -0.22), P(-0.13, 0.05)], 0.17 * s, c)
        limb(d, [P(-0.13, 0.05), P(0.02, 0.22), P(-0.02, 0.45)], 0.095 * s, c)
        limb(d, [P(-0.14, 0.05), P(-0.20, 0.25), P(-0.30, 0.44)], 0.095 * s, c)
        limb(d, [P(0.02, -0.20), P(0.12, 0.0), P(0.23, 0.05)], 0.07 * s, c)
        limb(d, [P(0.02, -0.10), P(0.38, 0.32)], 0.045 * s, c)
        d.polygon([P(0.34, 0.45), P(0.62, 0.45), P(0.50, 0.26)], fill=c)


def arrow(d, pts, w, c, head=2.6):
    """粗箭头，最后一段的末端带三角头。"""
    pts = [np.array(p, float) for p in pts]
    a, b = pts[-2], pts[-1]
    t = (b - a) / np.linalg.norm(b - a)
    n = np.array([-t[1], t[0]])
    e = b - t * w * head * 0.8
    d.line([tuple(p) for p in pts[:-1]] + [tuple(e + t * 2)], fill=c, width=int(w), joint='curve')
    d.polygon([tuple(b), tuple(e + n * w * head / 2), tuple(e - n * w * head / 2)], fill=c)


def blossom(d, cx, cy, r, fill, core=None, rot=-90, line=None, lw=1, tip=None):
    from kit import PETAL
    for k in range(5):
        a = math.radians(72 * k + rot)
        c, s = math.cos(a - math.pi / 2), math.sin(a - math.pi / 2)
        pts = [(cx + r * (x * c - y * s), cy + r * (x * s + y * c)) for x, y in smooth(PETAL)]
        d.polygon(pts, fill=fill, outline=line, width=lw)
        if tip:
            pts = [(cx + r * (x * c * .5 - (y * .55) * s), cy + r * (x * s * .5 + (y * .55) * c)) for x, y in smooth(PETAL)]
            d.polygon(pts, fill=tip)
    if core:
        q = r * 0.13
        d.ellipse([cx - q, cy - q, cx + q, cy + q], fill=core)
        for k in range(5):
            a = math.radians(72 * k + rot + 36)
            x, y = cx + r * .27 * math.cos(a), cy + r * .27 * math.sin(a)
            q2 = r * 0.05
            d.ellipse([x - q2, y - q2, x + q2, y + q2], fill=core)


def smooth(P, n=5):
    out = []
    m = len(P)
    for i in range(m):
        p0, p1, p2, p3 = (np.array(P[(i + k - 1) % m], float) for k in range(4))
        for j in range(n):
            t = j / n
            out.append(tuple(0.5 * (2 * p1 + (p2 - p0) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (3 * p1 - p0 - 3 * p2 + p3) * t ** 3)))
    return out


def shade_v(img, top=1.0, bot=1.0, rng=None, amt=0.0, gy=4, gx=4):
    """竖向明暗过渡加一点水彩晕染。"""
    a = np.asarray(img).astype(np.float32)
    h, w = a.shape[:2]
    k = np.linspace(top, bot, h)[:, None, None]
    if rng is not None and amt:
        k = k * (1 + (pnoise(h, w, gy, gx, rng)[:, :, None] - 0.5) * 2 * amt)
    a[:, :, :3] = np.clip(a[:, :, :3] * k, 0, 255)
    return Image.fromarray(a.astype(np.uint8), img.mode)


# ================================================================ 沥青
def tex_asphalt():
    n = 1024
    rng = np.random.default_rng(11)
    a = 0.55 * pnoise(n, n, 4, 4, rng) + 0.30 * pnoise(n, n, 11, 11, rng) + 0.15 * pnoise(n, n, 38, 38, rng) - 0.5
    b = 1 / (1 + np.exp(-(pnoise(n, n, 5, 5, rng) - .54) * 26))          # 边缘清楚一点的淡色块，像水彩叠出来的
    c = 1 / (1 + np.exp(-(pnoise(n, n, 7, 7, rng) - .60) * 30))
    base = np.array([242, 243, 248], float)[None, None] + a[:, :, None] * np.array([30, 28, 24], float) - b[:, :, None] * np.array([11, 10, 7], float) - c[:, :, None] * np.array([9, 9, 5], float)
    im = Image.fromarray(np.clip(base, 0, 255).astype(np.uint8)).resize((n * SS, n * SS), Image.BICUBIC)
    ov = Image.new('RGBA', im.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    W = n * SS
    for i in range(5200):
        x, y = rng.random(2) * W
        r = rng.uniform(1.6, 4.6)
        q = rng.uniform(0.6, 1.0)
        dark = rng.random() < 0.55
        c = (150, 152, 176, int(rng.uniform(40, 100))) if dark else (255, 255, 255, int(rng.uniform(70, 150)))
        for ox in (0, -W) if x + r > W else (0,):
            for oy in (0, -W) if y + r > W else (0,):
                d.ellipse([x + ox - r, y + oy - r * q, x + ox + r, y + oy + r * q], fill=c)
    # 几笔淡淡的干刷，让大面不死板
    for i in range(130):
        x, y = rng.random(2) * W
        ln, w = rng.uniform(80, 340), rng.uniform(7, 24)
        an = rng.uniform(-0.25, 0.25) + (math.pi / 2 if rng.random() < .5 else 0)
        c = (255, 255, 255, 30) if rng.random() < .5 else (140, 142, 170, 24)
        for ox in (-W, 0, W):
            for oy in (-W, 0, W):
                p0 = (x + ox, y + oy)
                p1 = (p0[0] + ln * math.cos(an), p0[1] + ln * math.sin(an))
                if max(p0[0], p1[0]) < -40 or min(p0[0], p1[0]) > W + 40 or max(p0[1], p1[1]) < -40 or min(p0[1], p1[1]) > W + 40:
                    continue
                d.line([p0, p1], fill=c, width=int(w))
    im = Image.alpha_composite(im.convert('RGBA'), ov.filter(ImageFilter.GaussianBlur(0.7))).convert('RGB')
    return im.resize((n, n), Image.LANCZOS)


# ================================================================ 人行道花砖
PAVE_W, PAVE_H = 2048, 2048
PAVE_PERIOD = 8.0


def tile(d, x0, y0, x1, y1, c, rng, gap=1.6, r=3.0, hi=0.10, lo=0.10, W=PAVE_W, jit=0.035):
    """一块砖：色差、左上亮边、右下暗边；跨右边界的画两次。坐标按 1 倍图。"""
    c = mul(c, 1 + rng.uniform(-jit, jit))
    for ox in ((0, -W) if x1 > W else (0,)):
        b = [(x0 + gap / 2 + ox) * SS, (y0 + gap / 2) * SS, (x1 - gap / 2 + ox) * SS, (y1 - gap / 2) * SS]
        if b[2] - b[0] < 2 or b[3] - b[1] < 2:
            continue
        rr(d, b, r * SS * 0.6, fill=mul(c, 1 - lo))
        rr(d, [b[0], b[1], b[2] - 1.6 * SS, b[3] - 1.6 * SS], r * SS * 0.6, fill=mix(c, '#FFFFFF', hi * 3.2))
        rr(d, [b[0] + 1.5 * SS, b[1] + 1.5 * SS, b[2] - 1.6 * SS, b[3] - 1.6 * SS], r * SS * 0.5, fill=c)
        if rng.random() < 0.10 and (x1 - x0) > 14:
            t = rng.uniform(.2, .6)
            xx = b[0] + (b[2] - b[0]) * t
            d.line([(xx, b[1] + 4 * SS), (xx + (b[3] - b[1]) * .35, b[3] - 5 * SS)], fill=mix(c, '#FFFFFF', .28), width=2 * SS)


def pave_band(h, joint, body, border, rng, bw=22, fillet=None):
    im = Image.new('RGB', (PAVE_W * SS, h * SS), rgb(joint))
    d = ImageDraw.Draw(im)
    body(d, bw, h - bw, rng)
    for y0 in (0, h - bw):
        x = 0
        while x < PAVE_W - 1:
            L = 64
            tile(d, x, y0, x + L, y0 + bw, border, rng, r=2, jit=0.05)
            x += L
    if fillet:
        for y in (bw, h - bw):
            d.rectangle([0, (y - 2.5) * SS, PAVE_W * SS, (y + 2.5) * SS], fill=rgb(fillet))
    im = im.resize((PAVE_W, h), Image.LANCZOS)
    a = np.asarray(im).astype(np.float32)
    k = 1 + (pnoise(h, PAVE_W, 3, 12, rng) - .5)[:, :, None] * np.array([.07, .06, .05])
    return Image.fromarray(np.clip(a * k, 0, 255).astype(np.uint8))


def tex_pave():
    at = Atlas('pave', PAVE_W, PAVE_H, pad=8)
    H = 364

    def school(d, y0, y1, rng):
        for j, y in enumerate(np.arange(y0, y1 - 1, 40)):
            for i in range(PAVE_W // 32):
                c = '#F8EDE1' if (i + j) % 2 else '#F3E0D6'
                tile(d, i * 32, y, i * 32 + 32, min(y + 40, y1), c, rng, r=2)
        for k in range(4):
            cx, cy = 256 + 512 * k, H / 2
            for rad, c in ((158, '#C9899A'), (150, '#F2B3C6'), (128, '#C9899A'), (124, '#FFF9F2')):
                d.ellipse([(cx - rad) * SS, (cy - rad) * SS, (cx + rad) * SS, (cy + rad) * SS], fill=rgb(c))
            for t in range(40):
                a = math.radians(9 * t)
                d.line([((cx + 129 * math.cos(a)) * SS, (cy + 129 * math.sin(a)) * SS), ((cx + 150 * math.cos(a)) * SS, (cy + 150 * math.sin(a)) * SS)], fill=rgb('#D997AA'), width=2 * SS)
            blossom(d, cx * SS, cy * SS, 114 * SS, rgb('#F3A9C1'), rgb('#D9708F'), line=rgb('#FFF9F2'), lw=3 * SS, tip=rgb('#F9CFDB'))
            cx = 512 * k
            for ox in ((0, PAVE_W) if k == 0 else (0,)):
                for rad, c in ((66, '#8FB8D9'), (58, '#FFF9F2'), (44, '#A9D3EE'), (22, '#FFF9F2')):
                    d.polygon([((cx + ox - rad) * SS, cy * SS), ((cx + ox) * SS, (cy - rad) * SS), ((cx + ox + rad) * SS, cy * SS), ((cx + ox) * SS, (cy + rad) * SS)], fill=rgb(c))
    at.band('school', pave_band(H, '#D5BFB6', school, '#C98A98', np.random.default_rng(21), fillet='#FFF9F2'))

    def herring(d, y0, y1, rng):
        a = 32
        cols = ['#F2E4D3', '#EFD9C6', '#EFCFC4', '#E5D8CE', '#F7ECDD']
        pr = [.36, .24, .15, .13, .12]
        for cy in range(-1, 12):
            for cx in range(-2, PAVE_W // a):
                k = (cx - cy) % 4
                X, Y = cx * a, y0 + cy * a
                c = cols[rng.choice(5, p=pr)]
                if k == 0 and X >= 0:
                    y_0, y_1 = max(Y, y0), min(Y + a, y1)
                    if y_1 - y_0 > 3:
                        tile(d, X, y_0, X + 2 * a, y_1, c, rng, r=3)
                elif k == 3 and X >= 0:
                    y_0, y_1 = max(Y, y0), min(Y + 2 * a, y1)
                    if y_1 - y_0 > 3:
                        tile(d, X, y_0, X + a, y_1, c, rng, r=3)
    at.band('herring', pave_band(H, '#C9B6AC', herring, '#B7A3A6', np.random.default_rng(22), fillet='#EFE4DA'))

    def mirror(d, y0, y1, rng):
        n, m = 24, 4
        w, h = PAVE_W / n, (y1 - y0) / m
        for j in range(m):
            for i in range(n):
                c = ['#E3E8EF', '#D5DCE7', '#EEF0F3'][(i + 2 * j) % 3]
                tile(d, i * w, y0 + j * h, (i + 1) * w, y0 + (j + 1) * h, c, rng, r=3)
        cy = (y0 + y1) / 2
        for k in range(4):
            cx = 256 + 512 * k
            R = (y1 - y0) / 2 - 6
            P = lambda x, y: ((cx + x) * SS, (cy + y) * SS)
            d.polygon([P(-R * .72, 0), P(0, -R), P(R * .72, 0), P(0, R)], fill=rgb('#FAFBFC'))
            r2 = R - 13
            d.polygon([P(-r2 * .72, -3), P(0, -r2), P(r2 * .72, -3)], fill=rgb('#8DBBE2'))
            d.polygon([P(-r2 * .72, 3), P(0, r2), P(r2 * .72, 3)], fill=rgb('#BFD9EE'))
            r3 = r2 * .52
            d.polygon([P(-r3 * .72, -3), P(0, -r3), P(r3 * .72, -3)], fill=rgb('#F5F9FC'))
            d.polygon([P(-r3 * .72, 3), P(0, r3), P(r3 * .72, 3)], fill=rgb('#7FA9D2'))
    at.band('mirror', pave_band(H, '#B4BDCB', mirror, '#8E9AB2', np.random.default_rng(23), fillet='#F3F6F9'))

    def wave(d, y0, y1, rng):
        cols = ['#BAC5D3', '#AAB7C8', '#C9D1DB', '#9FADC1', '#DCE0E4']
        pr = [.34, .27, .20, .13, .06]
        h = 20
        for j in range(int(math.ceil((y1 - y0) / h))):
            off = (j % 2) * 32
            for i in range(PAVE_W // 64):
                tile(d, i * 64 + off, y0 + j * h, i * 64 + 64 + off, min(y0 + j * h + h, y1), cols[rng.choice(5, p=pr)], rng, r=2)
        # 青海波段落
        for k in range(2):
            x0, x1 = 640 + 1024 * k, 896 + 1024 * k
            R = 48
            lay = Image.new('RGB', ((x1 - x0) * SS, int(y1 - y0) * SS), rgb('#EAF0F4'))
            q = ImageDraw.Draw(lay)
            for j in range(-1, 16):
                for i in range(-1, 5):
                    cx, cy = (i * 2 + (j % 2)) * R, j * R * .5 + R * .5
                    for rad, c in ((R, '#F4F7F9'), (R * .84, '#7FA6C9'), (R * .62, '#F4F7F9'), (R * .46, '#9CC4E4'), (R * .24, '#F4F7F9')):
                        q.ellipse([(cx - rad) * SS, (cy - rad) * SS, (cx + rad) * SS, (cy + rad) * SS], fill=rgb(c))
            d._image.paste(lay, (x0 * SS, int(y0) * SS))
            for x in (x0, x1):
                d.rectangle([(x - 6) * SS, y0 * SS, (x + 6) * SS, y1 * SS], fill=rgb('#8291AB'))
    at.band('wave', pave_band(H, '#8F9DB2', wave, '#7C8AA5', np.random.default_rng(24), fillet='#DCE3EA'))

    def river(d, y0, y1, rng):
        cols = ['#EEE3D0', '#E6D8C2', '#F4ECDD', '#DDD3C6']
        pr = [.4, .27, .2, .13]
        h = (y1 - y0) / 8
        for j in range(8):
            off = [0, 64, 24, 96][j % 4]
            for i in range(PAVE_W // 128):
                tile(d, i * 128 + off, y0 + j * h, i * 128 + 128 + off, y0 + j * h + h, cols[rng.choice(4, p=pr)], rng, r=3)
        cy = (y0 + y1) / 2
        yy = lambda x, a, p: cy + a * math.sin(2 * math.pi * x / 1024 + p)
        for lo, hi, c in ((-42, 42, '#FBFAF4'), (-34, 34, '#8FBFE3')):
            up = [(x * SS, (yy(x, 62, 0) + lo) * SS) for x in range(0, PAVE_W + 9, 8)]
            dn = [(x * SS, (yy(x, 62, 0) + hi) * SS) for x in range(PAVE_W + 8, -1, -8)]
            d.polygon(up + dn, fill=rgb(c))
        for i in range(PAVE_W // 16):
            for t in range(4):
                x = i * 16
                y = yy(x + 8, 62, 0) - 34 + t * 17
                c = ['#8FBFE3', '#A9D2EE', '#7AAFDA', '#C6E3F5', '#EAF6FB'][rng.choice(5, p=[.34, .28, .18, .13, .07])]
                rr(d, [(x + 1) * SS, (y + 1) * SS, (x + 15) * SS, (y + 16) * SS], 3 * SS, fill=rgb(c))
    at.band('river', pave_band(H, '#C5B8A6', river, '#A79C98', np.random.default_rng(25), fillet='#F6F0E4'))

    # 树池一侧的小方石：1.0 米进深
    rng = np.random.default_rng(26)
    h = 180
    im = Image.new('RGB', (PAVE_W * SS, h * SS), rgb('#A49DA6'))
    d = ImageDraw.Draw(im)
    cols = ['#CFC8C6', '#C3BDBF', '#DAD3CE', '#B7B1B8', '#D3C4BF']
    for j in range(8):
        x = 0.0
        ws = rng.uniform(22, 30, 80)
        ws = ws[:78] * PAVE_W / ws[:78].sum()
        off = rng.uniform(0, 24)
        for w_ in ws:
            tile(d, x + off, j * h / 8, x + off + w_, (j + 1) * h / 8, cols[rng.choice(5, p=[.32, .26, .2, .12, .1])], rng, gap=2.4, r=5, jit=.045)
            x += w_
    at.band('setts', im.resize((PAVE_W, h), Image.LANCZOS))
    out = at.pack()
    return out, at.rects


# ================================================================ 边条
TRIM_W, TRIM_H = 2048, 1024
TRIM_PERIOD = 10.0


def tex_trim():
    at = Atlas('trim', TRIM_W, TRIM_H, pad=8)
    W = TRIM_W

    def canvas(h, c):
        im = Image.new('RGB', (W * SS, h * SS), rgb(c))
        return im, ImageDraw.Draw(im)

    def fin(name, im, h, rng, amt=.05, gx=16, gy=2):
        a = np.asarray(im.resize((W, h), Image.LANCZOS)).astype(np.float32)
        a *= 1 + (pnoise(h, W, gy, gx, rng) - .5)[:, :, None] * 2 * amt
        at.band(name, Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)))

    def flecks(d, h, rng, n, c, amax=70):
        ov = Image.new('RGBA', (W * SS, h * SS), (0, 0, 0, 0))
        q = ImageDraw.Draw(ov)
        for _ in range(n):
            x, y, r = rng.random() * W * SS, rng.random() * h * SS, rng.uniform(1.0, 2.8)
            q.ellipse([x - r, y - r, x + r, y + r], fill=rgb(c) + (int(rng.uniform(25, amax)),))
        d._image.paste(Image.alpha_composite(d._image.convert('RGBA'), ov).convert('RGB'))

    # 路缘石：每块 1 米，上半是立面，下半是顶面
    rng = np.random.default_rng(31)
    h = 72
    im, d = canvas(h, '#A6A1A8')
    for i in range(10):
        x0, x1 = i * 204.8, (i + 1) * 204.8
        c = mul(['#E9E4DF', '#DFDAD7', '#EFEAE4', '#E3DCD8', '#D8D4D4'][rng.integers(5)], 1)
        rr(d, [(x0 + 1.6) * SS, -9, (x1 - 1.6) * SS, (h + 6) * SS], 5, fill=c)
        d.rectangle([(x0 + 1.6) * SS, 26 * SS, (x1 - 1.6) * SS, 34 * SS], fill=mix(c, '#FFFFFF', .55))
        d.line([((x1 - 3) * SS, 0), ((x1 - 3) * SS, h * SS)], fill=mul(c, .9), width=2 * SS)
    flecks(d, h, rng, 1500, '#8E8AA0')
    fin('curb', im, h, rng, .03)

    # 平石
    rng = np.random.default_rng(32)
    h = 60
    im, d = canvas(h, '#8C8DA0')
    for i in range(20):
        c = mul('#BFC1CC', 1 + rng.uniform(-.05, .05))
        d.rectangle([(i * 102.4 + 1.3) * SS, 1 * SS, ((i + 1) * 102.4 - 1.3) * SS, (h - 1) * SS], fill=c)
        d.line([((i * 102.4 + 2.5) * SS, 2.5 * SS), (((i + 1) * 102.4 - 2.5) * SS, 2.5 * SS)], fill=mix(c, '#FFFFFF', .35), width=2 * SS)
    flecks(d, h, rng, 700, '#7F8096', 60)
    fin('gutter', im, h, rng, .04)

    # 盲道
    Y, YH, YL = '#F5CD5B', '#FFE595', '#D9A53C'
    for name, seed in (('tact_line', 33), ('tact_dot', 34)):
        rng = np.random.default_rng(seed)
        h = 80
        im, d = canvas(h, '#C9A24A')
        for i in range(25):
            x0 = i * 81.92
            c = mul(Y, 1 + rng.uniform(-.035, .035))
            rr(d, [(x0 + 1) * SS, 1 * SS, (x0 + 80.9) * SS, (h - 1) * SS], 3 * SS, fill=c)
            if name == 'tact_line':
                for j in range(4):
                    y = 12 + j * 18.7
                    b = [(x0 + 7) * SS, (y - 4.6) * SS, (x0 + 75) * SS, (y + 4.6) * SS]
                    rr(d, [b[0], b[1] + 2 * SS, b[2], b[3] + 3 * SS], 5 * SS, fill=rgb(YL))
                    rr(d, b, 5 * SS, fill=mix(c, YH, .55))
                    rr(d, [b[0] + 3 * SS, b[1] + 1.5 * SS, b[2] - 5 * SS, b[1] + 4 * SS], 2 * SS, fill=rgb(YH))
            else:
                for j in range(5):
                    for k in range(5):
                        x, y, r = x0 + 9.4 + k * 15.8, 8.6 + j * 15.7, 4.7
                        d.ellipse([(x - r) * SS, (y - r + 2.2) * SS, (x + r) * SS, (y + r + 2.4) * SS], fill=rgb(YL))
                        d.ellipse([(x - r) * SS, (y - r) * SS, (x + r) * SS, (y + r) * SS], fill=mix(c, YH, .55))
                        d.ellipse([(x - r * .6) * SS, (y - r * .7) * SS, (x + r * .25) * SS, (y + r * .05) * SS], fill=rgb(YH))
        fin(name, im, h, rng, .03)

    # 标线白、黄：长向刷痕，很少几处露底
    for name, c, seed, h, chip in (('white', '#F6F4EF', 35, 120, '#D3D3DC'), ('yellow', '#F6C84E', 36, 56, '#D9A94A')):
        rng = np.random.default_rng(seed)
        im, d = canvas(h, c)
        for _ in range(150):
            x, y = rng.random() * W * SS, rng.random() * h * SS
            ln = rng.uniform(120, 700)
            cc = mix(c, chip, rng.uniform(.12, .4)) if rng.random() < .6 else mix(c, '#FFFFFF', .6)
            for ox in (0, -W * SS):
                d.line([(x + ox, y), (x + ox + ln, y + rng.uniform(-2, 2))], fill=cc, width=int(rng.uniform(2, 7)))
        fin(name, im, h, rng, .02)

    # 校门前彩色铺装：樱花粉底，细骨料和刷痕
    rng = np.random.default_rng(37)
    h = 140
    im, d = canvas(h, '#EFA3B4')
    for _ in range(260):
        x, y = rng.random() * W * SS, rng.random() * h * SS
        ln = rng.uniform(100, 500)
        cc = mix('#EFA3B4', '#F9C9D3' if rng.random() < .55 else '#DD8AA0', rng.uniform(.15, .45))
        for ox in (0, -W * SS):
            d.line([(x + ox, y), (x + ox + ln, y)], fill=cc, width=int(rng.uniform(4, 16)))
    flecks(d, h, rng, 2600, '#FFE3E8', 120)
    flecks(d, h, rng, 1500, '#C46F88', 80)
    fin('pink', im, h, rng, .03)

    # 坡道石板：防滑细槽
    rng = np.random.default_rng(38)
    h = 100
    im, d = canvas(h, '#A9A4AD')
    n = 32
    for i in range(n):
        x0, x1 = i * W / n, (i + 1) * W / n
        c = mul(['#DCD6D2', '#D2CDCB', '#E4DED8', '#CBC6C9'][rng.integers(4)], 1)
        rr(d, [(x0 + 1.2) * SS, 1.2 * SS, (x1 - 1.2) * SS, (h - 1.2) * SS], 3 * SS, fill=c)
        for j in range(1, 6):
            y = j * h / 6
            d.line([((x0 + 6) * SS, y * SS), ((x1 - 6) * SS, y * SS)], fill=mul(c, .86), width=3 * SS)
            d.line([((x0 + 6) * SS, (y + 2) * SS), ((x1 - 6) * SS, (y + 2) * SS)], fill=mix(c, '#FFFFFF', .5), width=int(1.5 * SS))
    fin('ramp', im, h, rng, .03)

    # 平铺花岗岩石板（盲道不连续处的收边）
    rng = np.random.default_rng(39)
    h = 80
    im, d = canvas(h, '#A29DA8')
    for i in range(20):
        c = mul(['#DED9D6', '#D3CFD0', '#E8E2DC', '#CFCACC'][rng.integers(4)], 1)
        rr(d, [(i * 102.4 + 1) * SS, 1 * SS, ((i + 1) * 102.4 - 1) * SS, (h - 1) * SS], 2 * SS, fill=c)
        d.line([((i * 102.4 + 3) * SS, 3 * SS), (((i + 1) * 102.4 - 4) * SS, 3 * SS)], fill=mix(c, '#FFFFFF', .5), width=2 * SS)
    flecks(d, h, rng, 1400, '#8E8AA0', 60)
    fin('slab', im, h, rng, .03)

    # 桥面伸缩缝钢板
    rng = np.random.default_rng(40)
    h = 48
    im, d = canvas(h, '#8F98AC')
    for i in range(80):
        x0 = i * W / 80
        d.polygon([(x0 * SS, 8 * SS), ((x0 + 12.8) * SS, (h - 8) * SS), ((x0 + 25.6) * SS, 8 * SS)], fill=rgb('#4E566F'))
        d.ellipse([(x0 + 10.5) * SS, 2 * SS, (x0 + 15) * SS, 6 * SS], fill=rgb('#6C7690'))
    fin('joint', im, h, rng, .03)

    # 施工路面的土与碎石
    rng = np.random.default_rng(41)
    h = 100
    im, d = canvas(h, '#C2A78F')
    for _ in range(900):
        x, y, r = rng.random() * W * SS, rng.random() * h * SS, rng.uniform(4, 15)
        c = mix('#C2A78F', ['#DCC8B2', '#A98B78', '#CFC3BC'][rng.integers(3)], rng.uniform(.3, .85))
        for ox in (0, -W * SS):
            d.ellipse([x + ox - r, y - r * .7, x + ox + r, y + r * .7], fill=c)
    fin('dirt', im, h, rng, .05)
    out = at.pack()
    return out, at.rects


# ================================================================ 地面单件
def tex_detail():
    at = Atlas('detail', 2048, 2048, bg=(150, 155, 172), pad=6)
    iron, iron_l, iron_d = '#8089A0', '#A5AEC2', '#565F7A'

    def disc(d, W, r, c):
        d.ellipse([W / 2 - r, W / 2 - r, W / 2 + r, W / 2 + r], fill=rgb(c))

    def ring_base(d, W, body=iron):
        R = W / 2
        disc(d, W, R, '#B9BBC6')
        disc(d, W, R * .97, '#9A9EAE')
        disc(d, W, R * .87, iron_d)
        disc(d, W, R * .845, iron_l)
        disc(d, W, R * .82, body)

    def ring_text(img, W, s, r, size, c, a0=90, span=70):
        for i, ch in enumerate(s[::-1] if a0 > 0 else s):
            a = math.radians(a0 + span * (i - (len(s) - 1) / 2) / max(1, len(s) - 1)) if len(s) > 1 else math.radians(a0)
            g = Image.new('RGBA', (int(size * 1.6),) * 2, (0, 0, 0, 0))
            ImageDraw.Draw(g).text((size * .8, size * .8), ch, font=font(size), fill=rgb(c), anchor='mm')
            g = g.rotate(-math.degrees(a) - 90 if a0 < 0 else -math.degrees(a) + 90, resample=Image.BICUBIC)
            x, y = W / 2 + r * math.cos(a), W / 2 + r * math.sin(a)
            img.paste(g, (int(x - g.width / 2), int(y - g.height / 2)), g)

    def mh_sakura(d, img, W, H):
        ring_base(d, W, '#7FB4DD')
        c = W / 2
        for k, (yy, col) in enumerate(((.10, '#A7D3EF'), (.20, '#8CC0E6'), (.30, '#B9DDF3'))):
            pts = [(c + (t / 40 - .5) * W * .80, c + yy * W + math.sin(t / 40 * 2 * math.pi * 2.2 + k) * W * .016) for t in range(41)]
            pts = [p for p in pts if math.hypot(p[0] - c, p[1] - c) < W * .405]
            d.line(pts, fill=rgb(col), width=int(W * .022), joint='curve')
        for x, y, r, rot in ((-.10, -.13, .185, -80), (.17, -.02, .125, -50), (-.21, .13, .10, -110), (.09, .20, .085, -90), (.16, -.24, .075, -70)):
            blossom(d, c + x * W, c + y * W, r * W, rgb('#FBE1E9'), rgb('#E07C9B'), rot=rot, line=rgb('#D98AA3'), lw=2 * SS, tip=rgb('#F7BACB'))
        d.ellipse([c - W * .41, c - W * .41, c + W * .41, c + W * .41], outline=rgb(iron_d), width=int(W * .012))
        ring_text(img, W, '镜原市', W * .345, W * .068, '#F7F9FB', a0=90, span=44)
    at.add('mh_sakura', 360, 360, mh_sakura)

    def mh_geo(word, style):
        def fn(d, img, W, H):
            ring_base(d, W)
            c = W / 2
            if style == 'grid':
                for i in range(-6, 7):
                    for j in range(-6, 7):
                        x, y = c + i * W * .062, c + j * W * .062
                        if math.hypot(x - c, y - c) < W * .355 and max(abs(i), abs(j)) > 1.9:
                            q = W * .021
                            rr(d, [x - q, y - q * .1 + q * .35, x + q, y + q + q * .35], 3, fill=rgb(iron_d))
                            rr(d, [x - q, y - q, x + q, y + q * .8], 4, fill=rgb(iron_l))
            elif style == 'fan':
                for r in np.arange(.36, .13, -.075):
                    n = int(r * 66)
                    for k in range(n):
                        a = 2 * math.pi * k / n
                        x, y, q = c + r * W * math.cos(a), c + r * W * math.sin(a), W * .024
                        d.ellipse([x - q, y - q + 3, x + q, y + q + 4], fill=rgb(iron_d))
                        d.ellipse([x - q, y - q, x + q, y + q], fill=rgb(iron_l))
            else:
                for k in range(12):
                    a = 2 * math.pi * k / 12
                    for r0, r1, w in ((.15, .375, .02),):
                        d.line([(c + r0 * W * math.cos(a), c + r0 * W * math.sin(a) + 3), (c + r1 * W * math.cos(a), c + r1 * W * math.sin(a) + 3)], fill=rgb(iron_d), width=int(w * W))
                        d.line([(c + r0 * W * math.cos(a), c + r0 * W * math.sin(a)), (c + r1 * W * math.cos(a), c + r1 * W * math.sin(a))], fill=rgb(iron_l), width=int(w * W))
                for r in (.22, .30):
                    d.ellipse([c - r * W, c - r * W, c + r * W, c + r * W], outline=rgb(iron_l), width=int(.012 * W))
            d.ellipse([c - W * .115, c - W * .115, c + W * .115, c + W * .115], fill=rgb(iron_l))
            d.ellipse([c - W * .10, c - W * .10, c + W * .10, c + W * .10], fill=rgb('#68718C'))
            text(d, (c, c - W * .003), word, W * .125, rgb('#E9EDF4'))
        return fn
    at.add('mh_rain', 300, 300, mh_geo('雨', 'fan'))
    at.add('mh_sewage', 300, 300, mh_geo('污', 'grid'))
    at.add('mh_power', 300, 300, mh_geo('电', 'spoke'))

    def cover(word, sub, body, line):
        def fn(d, img, W, H):
            d.rectangle([0, 0, W, H], fill=rgb('#8E93A6'))
            rr(d, [W * .025, H * .025, W * .975, H * .975], 8, fill=rgb(body))
            rr(d, [W * .06, H * .06, W * .94, H * .94], 8, outline=rgb(line), width=int(W * .012))
            n = 8
            for i in range(n):
                for j in range(n):
                    if 2 <= j <= 5 and 1 <= i <= 6:
                        continue
                    x, y, q = W * (.12 + .76 * i / (n - 1)), H * (.12 + .76 * j / (n - 1)), W * .02
                    d.ellipse([x - q, y - q + 2, x + q, y + q + 3], fill=mul(body, .8))
                    d.ellipse([x - q, y - q, x + q, y + q], fill=mix(body, '#FFFFFF', .4))
            text(d, (W / 2, H * .46), word, W * .20, rgb('#F3F5F8'), sp=W * .02)
            text(d, (W / 2, H * .62), sub, W * .062, rgb('#E3E7EF'))
            for x in (.10, .90):
                rr(d, [W * x - W * .018, H * .46, W * x + W * .018, H * .54], 3, fill=rgb(iron_d))
        return fn
    at.add('cv_tel', 240, 240, cover('通信', 'KYOGEN TEL', '#8A93AA', '#C3CAD8'))
    at.add('cv_elec', 240, 240, cover('电力', '高压危险', '#9299AC', '#CCD2DE'))
    at.add('cv_water', 180, 180, cover('给水', 'WATER', '#7F9FC4', '#CFE0F0'))
    at.add('cv_fire', 180, 180, cover('消防', '消防专用', '#CE6A63', '#F3C9BF'))

    def drain(d, img, W, H):
        d.rectangle([0, 0, W, H], fill=rgb('#A9AEBE'))
        rr(d, [W * .02, H * .035, W * .98, H * .965], 6, fill=rgb('#737C95'))
        rr(d, [W * .045, H * .075, W * .955, H * .925], 4, fill=rgb('#3A4059'))
        n = 15
        for i in range(n + 1):
            x = W * (.045 + .91 * i / n)
            d.rectangle([x - W * .013, H * .075, x + W * .013, H * .925], fill=rgb('#8B94AB'))
            d.rectangle([x - W * .013, H * .075, x - W * .006, H * .925], fill=rgb('#AEB6C8'))
        for y in (.36, .64):
            d.rectangle([W * .045, H * y - H * .035, W * .955, H * y + H * .035], fill=rgb('#8B94AB'))
            d.rectangle([W * .045, H * y - H * .035, W * .955, H * y - H * .012], fill=rgb('#AEB6C8'))
    at.add('drain', 340, 200, drain)

    def treegrate(kind):
        def fn(d, img, W, H):
            c = W / 2
            d.rectangle([0, 0, W, H], fill=rgb('#6B7490' if kind == 'iron' else '#C3A98F'))
            if kind == 'iron':
                R = W * .72
                for k in range(56):
                    a = 2 * math.pi * k / 56
                    d.line([(c + W * .20 * math.cos(a), c + W * .20 * math.sin(a)), (c + R * math.cos(a), c + R * math.sin(a))], fill=rgb('#363D57'), width=int(W * .016))
                for r in (.23, .345, .46, .575):
                    d.ellipse([c - r * W, c - r * W, c + r * W, c + r * W], outline=rgb('#8E97AF'), width=int(W * .022))
                d.ellipse([c - W * .20, c - W * .20, c + W * .20, c + W * .20], fill=rgb('#8E97AF'))
                d.rectangle([c - W * .008, 0, c + W * .008, H], fill=rgb('#454D69'))
                rr(d, [W * .0, 0, W, H], 2, outline=rgb('#8E97AF'), width=int(W * .035))
            else:
                rng = np.random.default_rng(51)
                for _ in range(520):
                    x, y, r = rng.random() * W, rng.random() * H, rng.uniform(5, 15)
                    cc = ['#D8C2A8', '#AD9079', '#E7D7C2', '#C9B7AA', '#B7A79F'][rng.integers(5)]
                    d.ellipse([x - r, y - r * .75 + 2, x + r, y + r * .75 + 3], fill=mul(cc, .82))
                    d.ellipse([x - r, y - r * .75, x + r, y + r * .75], fill=rgb(cc))
            d.ellipse([c - W * .175, c - W * .175, c + W * .175, c + W * .175], fill=rgb('#7A5F54'))
            d.ellipse([c - W * .15, c - W * .15, c + W * .15, c + W * .15], fill=rgb('#6A5049'))
        return fn
    at.add('tg_iron', 380, 380, treegrate('iron'))
    at.add('tg_stone', 380, 380, treegrate('stone'))

    # 路口拼花：以街区转角为圆心的四分之一圆，左下角是圆心
    def corner(cols, motif):
        def fn(d, img, W, H):
            rng = np.random.default_rng(52)
            d.rectangle([0, 0, W, H], fill=rgb('#B2A9B0'))
            C = (0, H)
            rings = [(1.0, .84, cols[0], 14), (.84, .62, cols[1], 10), (.62, .54, cols[2], 12), (.54, .0, cols[3], 5)]
            for r1, r0, c, n in rings:
                for k in range(n):
                    a0, a1 = -90 + 90 * k / n, -90 + 90 * (k + 1) / n
                    cc = mul(c, 1 + rng.uniform(-.035, .035))
                    pts = [(C[0] + W * r1 * math.cos(math.radians(a)), C[1] + W * r1 * math.sin(math.radians(a))) for a in np.linspace(a0, a1, 6)]
                    pts += [(C[0] + W * r0 * math.cos(math.radians(a)), C[1] + W * r0 * math.sin(math.radians(a))) for a in np.linspace(a1, a0, 6)]
                    d.polygon(pts, fill=cc, outline=mul(c, .82), width=3)
            if motif == 'sakura':
                for k in range(3):
                    a = math.radians(-90 + 90 * (k + .5) / 3)
                    blossom(d, C[0] + W * .73 * math.cos(a), C[1] + W * .73 * math.sin(a), W * .088, rgb('#FFF4F3'), rgb('#E07C9B'), rot=math.degrees(a), tip=rgb('#F6B7CA'))
            else:
                for k in range(5):
                    a = math.radians(-90 + 90 * (k + .5) / 5)
                    x, y, q = C[0] + W * .73 * math.cos(a), C[1] + W * .73 * math.sin(a), W * .07
                    d.polygon([(x + q * math.cos(a + t), y + q * math.sin(a + t)) for t in (0, math.pi / 2, math.pi, -math.pi / 2)], fill=rgb('#F5F8FB'))
                    q *= .55
                    d.polygon([(x + q * math.cos(a + t), y + q * math.sin(a + t)) for t in (0, math.pi / 2, math.pi, -math.pi / 2)], fill=rgb('#7DB2DD'))
        return fn
    at.add('cn_sakura', 420, 420, corner(('#EFE3DA', '#EBBECB', '#FBF3EA', '#EADBD3'), 'sakura'))
    at.add('cn_mirror', 420, 420, corner(('#DEE3EB', '#A9C9E5', '#F3F6F9', '#D3DAE6'), 'mirror'))

    def rubber(d, img, W, H):
        d.rectangle([0, 0, W, H], fill=rgb('#6E748A'))
        for i in range(4):
            y0 = H * i / 4
            rr(d, [W * .01, y0 + H * .012, W * .99, y0 + H * .238], 8, fill=rgb('#7F869C'))
            for j in range(12):
                x = W * (.045 + .91 * j / 11)
                for t in (.075, .165):
                    d.ellipse([x - 8, y0 + H * t - 5, x + 8, y0 + H * t + 6], fill=rgb('#969DB1'))
    at.add('rubber', 256, 256, rubber)

    def planks(d, img, W, H):
        rng = np.random.default_rng(53)
        d.rectangle([0, 0, W, H], fill=rgb('#8D6A4E'))
        for i in range(6):
            c = mul(['#D0A67C', '#C3976C', '#DAB48C'][rng.integers(3)], 1)
            y0 = H * i / 6
            rr(d, [1, y0 + 2, W - 1, y0 + H / 6 - 2], 5, fill=c)
            for _ in range(5):
                y = y0 + rng.uniform(.15, .85) * H / 6
                x = rng.uniform(0, .6) * W
                d.line([(x, y), (x + rng.uniform(.2, .4) * W, y + rng.uniform(-3, 3))], fill=mul(c, .87), width=3)
            for x in (.04, .96):
                d.ellipse([W * x - 5, y0 + H / 12 - 5, W * x + 5, y0 + H / 12 + 5], fill=rgb('#8B7466'))
    at.add('planks', 256, 256, planks)

    def paver_stack(d, img, W, H):
        rng = np.random.default_rng(54)
        d.rectangle([0, 0, W, H], fill=rgb('#A48F88'))
        for j in range(6):
            for i in range(-1, 5):
                x0 = W * (i + (j % 2) * .5) / 4
                c = ['#EFD9C6', '#E9C9BE', '#F2E4D3'][rng.integers(3)]
                rr(d, [x0 + 3, H * j / 6 + 3, x0 + W / 4 - 3, H * (j + 1) / 6 - 3], 6, fill=mul(c, 1 + rng.uniform(-.04, .04)))
    at.add('paver_stack', 256, 192, paver_stack)
    out = at.pack()
    return out, at.rects


# ================================================================ 设施色块和面板
def tex_props():
    at = Atlas('props', 2048, 2048, bg=(190, 194, 204), pad=6)
    rng = np.random.default_rng(61)
    W = 2048

    def stripes(name, h, a, b, period, slant):
        im = Image.new('RGB', (W * SS, h * SS), rgb(a))
        d = ImageDraw.Draw(im)
        n = W // period
        for i in range(-3, n + 3):
            x = i * period
            s = slant * h
            d.polygon([(x * SS, h * SS), ((x + period / 2) * SS, h * SS), ((x + period / 2 + s) * SS, 0), ((x + s) * SS, 0)], fill=rgb(b))
        a_ = np.asarray(im.resize((W, h), Image.LANCZOS)).astype(np.float32)
        a_ *= np.linspace(1.04, .92, h)[:, None, None]
        at.band(name, Image.fromarray(np.clip(a_, 0, 255).astype(np.uint8)))
    stripes('st_yb', 60, '#F7C649', '#383C50', 128, 1.0)
    stripes('st_rw', 48, '#F8F6F1', '#E4584E', 256, 0.0)
    stripes('st_rwd', 60, '#F8F6F1', '#E4584E', 128, 1.0)

    for name, c in PAL.items():
        def fn(d, img, w, h, c=c):
            d.rectangle([0, 0, w, h], fill=rgb(c))
            return shade_v(img, 1.05, .90, rng, .025, 3, 3)
        at.add(name, 60, 60, fn)

    def louver(d, img, w, h):
        d.rectangle([0, 0, w, h], fill=rgb('#A8B0BF'))
        n = 9
        for i in range(n):
            y = h * (i + .1) / n
            rr(d, [w * .06, y, w * .94, y + h / n * .82], 4, fill=rgb('#5C657F'))
            rr(d, [w * .06, y, w * .94, y + h / n * .45], 4, fill=rgb('#D3D9E3'))
    at.add('louver', 128, 128, louver)

    def cab_door(d, img, w, h):
        d.rectangle([0, 0, w, h], fill=rgb('#D5DAE3'))
        rr(d, [w * .05, h * .04, w * .95, h * .96], 8, outline=rgb('#8F98AC'), width=5)
        for i in range(5):
            y = h * (.10 + .035 * i)
            rr(d, [w * .28, y, w * .72, y + h * .018], 3, fill=rgb('#7A849C'))
        rr(d, [w * .22, h * .34, w * .78, h * .49], 8, fill=rgb('#3F7ACB'))
        text(d, (w / 2, h * .415), '交通信号', w * .125, rgb('#FFFFFF'))
        text(d, (w / 2, h * .56), '控制箱 请勿靠近', w * .068, rgb('#5C657F'))
        rr(d, [w * .80, h * .60, w * .88, h * .74], 5, fill=rgb('#59627B'))
        for i in range(4):
            y = h * (.82 + .03 * i)
            rr(d, [w * .28, y, w * .72, y + h * .016], 3, fill=rgb('#7A849C'))
        return shade_v(img, 1.03, .93, rng, .02)
    at.add('cab_door', 180, 360, cab_door)

    def tel_door(d, img, w, h):
        d.rectangle([0, 0, w, h], fill=rgb('#A9C3B6'))
        rr(d, [w * .05, h * .04, w * .95, h * .96], 8, outline=rgb('#6F9484'), width=5)
        text(d, (w / 2, h * .30), '通信', w * .20, rgb('#F7FBF8'))
        text(d, (w / 2, h * .43), '光缆交接箱', w * .09, rgb('#EFF7F2'))
        rr(d, [w * .74, h * .52, w * .86, h * .66], 5, fill=rgb('#5C7D70'))
        for i in range(5):
            y = h * (.76 + .03 * i)
            rr(d, [w * .22, y, w * .78, y + h * .016], 3, fill=rgb('#6F9484'))
        return shade_v(img, 1.03, .92, rng, .02)
    at.add('tel_door', 180, 300, tel_door)

    # 变电箱彩绘
    def frame_art(d, w, h, y=.50):
        d.line([(w / 2, 0), (w / 2, h)], fill=(70, 78, 104), width=5)
        for x in (.47, .53):
            rr(d, [w * x - 8, h * y, w * x + 8, h * (y + .10)], 5, fill=rgb('#E9EDF3'), outline=rgb('#59627B'), width=3)

    def tri_warn(d, x, y, s):
        d.polygon([(x, y - s), (x + s * .95, y + s * .7), (x - s * .95, y + s * .7)], fill=rgb('#F7C649'), outline=rgb('#383C50'), width=5)
        d.polygon([(x + s * .10, y - s * .55), (x - s * .28, y + s * .16), (x, y + s * .12), (x - s * .12, y + s * .55), (x + s * .30, y - s * .10), (x + s * .02, y - s * .06)], fill=rgb('#383C50'))

    def art_whale(d, img, w, h):
        g = np.linspace(0, 1, h)[:, None, None]
        a = np.array(rgb('#BFE3F5'))[None, None] * (1 - g) + np.array(rgb('#4C86C6'))[None, None] * g
        img.paste(Image.fromarray(np.repeat(a, w, 1).astype(np.uint8)))
        for k, (y, c) in enumerate(((.66, '#5E9BD6'), (.76, '#4B84C4'), (.87, '#3B6CAE'))):
            pts = [(w * t / 60, h * (y + .025 * math.sin(t / 60 * 2 * math.pi * 3 + k * 1.7))) for t in range(61)]
            d.polygon(pts + [(w, h), (0, h)], fill=rgb(c))
        cx, cy = w * .43, h * .52
        body = [(-.30, .02), (-.26, -.12), (-.10, -.20), (.08, -.19), (.22, -.10), (.30, .0), (.40, -.02), (.50, -.16), (.47, .0), (.52, .14), (.38, .08), (.26, .13), (.05, .21), (-.14, .20), (-.27, .13)]
        d.polygon([(cx + x * w * .72, cy + y * h * 1.05) for x, y in smooth(body)], fill=rgb('#3C5F9E'))
        belly = [(-.29, .06), (-.15, .08), (.05, .08), (.22, .08), (.05, .20), (-.14, .19), (-.26, .13)]
        d.polygon([(cx + x * w * .72, cy + y * h * 1.05) for x, y in smooth(belly)], fill=rgb('#E9F4FA'))
        for t in (-.18, -.11, -.04, .03):
            d.line([(cx + t * w * .72, cy + .10 * h), (cx + (t - .01) * w * .72, cy + .185 * h)], fill=rgb('#B7D3E8'), width=5)
        d.ellipse([cx - .185 * w - 9, cy - .02 * h - 9, cx - .185 * w + 9, cy - .02 * h + 9], fill=rgb('#1F2F55'))
        d.ellipse([cx - .185 * w - 5, cy - .02 * h - 7, cx - .185 * w + 1, cy - .02 * h - 1], fill=rgb('#FFFFFF'))
        d.arc([cx - .25 * w, cy - .02 * h, cx - .13 * w, cy + .07 * h], 20, 110, fill=rgb('#1F2F55'), width=5)
        d.ellipse([cx - .165 * w, cy + .035 * h, cx - .125 * w, cy + .065 * h], fill=rgb('#E58FAE'))
        for x, y, r in ((.10, .20, .035), (.16, .11, .022), (.21, .22, .015), (.86, .30, .03), (.91, .19, .018), (.80, .16, .012)):
            d.ellipse([w * (x - r), h * y - w * r, w * (x + r), h * y + w * r], outline=rgb('#FFFFFF'), width=5)
        text(d, (w * .73, h * .20), '深呼吸', w * .075, rgb('#FFFFFF'), stroke=3, sfill=rgb('#3C5F9E'))
        text(d, (w * .75, h * .33), '慢慢走', w * .055, rgb('#FFFFFF'), stroke=3, sfill=rgb('#3C5F9E'))
        tri_warn(d, w * .925, h * .845, w * .042)
        frame_art(d, w, h)
    at.add('art_whale', 560, 400, art_whale)

    def art_train(d, img, w, h):
        g = np.linspace(0, 1, h)[:, None, None]
        a = np.array(rgb('#FBE3E6'))[None, None] * (1 - g) + np.array(rgb('#F6B9CB'))[None, None] * g
        img.paste(Image.fromarray(np.repeat(a, w, 1).astype(np.uint8)))
        d.ellipse([w * .62, h * .10, w * .84, h * .10 + w * .22], fill=rgb('#FFF6E6'))
        hills = [(0, .62), (.12, .50), (.25, .56), (.42, .44), (.60, .56), (.78, .47), (1, .58), (1, 1), (0, 1)]
        d.polygon([(x * w, y * h) for x, y in hills], fill=rgb('#C6DDC8'))
        d.rectangle([0, h * .76, w, h], fill=rgb('#93B8A6'))
        d.rectangle([0, h * .745, w, h * .765], fill=rgb('#6E7996'))
        for i in range(15):
            d.rectangle([w * i / 15, h * .765, w * i / 15 + w * .025, h * .79], fill=rgb('#A0744F'))
        rr(d, [w * .06, h * .43, w * .80, h * .74], 26, fill=rgb('#F8F6F1'))
        d.rectangle([w * .06, h * .635, w * .80, h * .69], fill=rgb('#3FBF7F'))
        d.polygon([(w * .80 - 26, h * .43), (w * .855, h * .62), (w * .855, h * .74), (w * .78, h * .74)], fill=rgb('#F8F6F1'))
        d.polygon([(w * .79, h * .46), (w * .838, h * .60), (w * .79, h * .60)], fill=rgb('#4C5A7C'))
        for i in range(7):
            x = w * (.095 + .094 * i)
            rr(d, [x, h * .475, x + w * .07, h * .60], 7, fill=rgb('#7FB4DD'))
            d.polygon([(x + w * .015, h * .60), (x + w * .035, h * .475), (x + w * .05, h * .475), (x + w * .03, h * .60)], fill=rgb('#B9DDF3'))
        for x in (.15, .27, .55, .67):
            d.ellipse([w * x - 17, h * .725, w * x + 17, h * .725 + 34], fill=rgb('#4C5A7C'))
        r2 = np.random.default_rng(62)
        for _ in range(26):
            x, y, r = r2.random() * w, r2.random() * h * .95, r2.uniform(8, 18)
            a_ = r2.uniform(0, math.pi)
            pts = [(x + r * (px * math.cos(a_) - (py - .5) * math.sin(a_)), y + r * (px * math.sin(a_) + (py - .5) * math.cos(a_))) for px, py in ((0, 0), (.35, .4), (.25, .9), (0, .75), (-.25, .9), (-.35, .4))]
            d.polygon(pts, fill=rgb('#FFFFFF' if r2.random() < .5 else '#E68FAE'))
        text(d, (w * .27, h * .14), '下一站 樱花道', w * .062, rgb('#B8506F'))
        text(d, (w * .27, h * .27), 'NEXT  SAKURAMICHI', w * .034, rgb('#C76A86'))
        tri_warn(d, w * .925, h * .86, w * .042)
        frame_art(d, w, h)
    at.add('art_train', 560, 400, art_train)

    def art_term(d, img, w, h):
        d.rectangle([0, 0, w, h], fill=rgb('#CDEBDC'))
        for i in range(12):
            for j in range(9):
                d.ellipse([w * i / 12 + 20, h * j / 9 + 18, w * i / 12 + 30, h * j / 9 + 28], fill=rgb('#A9DBC2'))
        rr(d, [w * .09, h * .30, w * .91, h * .90], 22, fill=rgb('#2B3350'))
        rr(d, [w * .09, h * .30, w * .91, h * .405], 22, fill=rgb('#55618A'))
        d.rectangle([w * .09, h * .37, w * .91, h * .405], fill=rgb('#55618A'))
        for i, c in enumerate(('#E4584E', '#F7C649', '#3FBF7F')):
            d.ellipse([w * (.125 + .034 * i) - 9, h * .352 - 9, w * (.125 + .034 * i) + 9, h * .352 + 9], fill=rgb(c))
        for i, s in enumerate(('> 今天也要好好吃饭', '> 过马路请看灯', '> 明天见 _')):
            text(d, (w * .13, h * (.50 + .135 * i)), s, w * .054, rgb('#5FE3A1'), anchor='lm')
        # 趴在窗口上的猫
        cx, cy = w * .72, h * .30
        cat = '#4C5A7C'
        d.ellipse([cx - w * .115, cy - h * .13, cx + w * .10, cy + h * .06], fill=rgb(cat))
        d.rectangle([cx - w * .12, cy, cx + w * .11, cy + h * .07], fill=rgb('#55618A'))
        hx, hy = cx - w * .105, cy - h * .10
        d.ellipse([hx - w * .058, hy - h * .068, hx + w * .058, hy + h * .075], fill=rgb(cat))
        for s in (-1, 1):
            d.polygon([(hx + s * w * .052, hy - h * .02), (hx + s * w * .045, hy - h * .125), (hx + s * w * .008, hy - h * .06)], fill=rgb(cat))
            d.arc([hx + s * w * .026 - 11, hy - 8, hx + s * w * .026 + 11, hy + 12], 0, 180, fill=rgb('#F8F6F1'), width=5)
        d.ellipse([hx - 5, hy + 12, hx + 5, hy + 20], fill=rgb('#F6C6D6'))
        limb(d, [(cx + w * .08, cy - h * .01), (cx + w * .125, cy + h * .06), (cx + w * .115, cy + h * .15), (cx + w * .14, cy + h * .19)], w * .024, rgb(cat))
        text(d, (w * .27, h * .16), 'HELLO  镜原', w * .058, rgb('#2B8F66'))
        tri_warn(d, w * .94, h * .925, w * .036)
        frame_art(d, w, h, .10)
    at.add('art_term', 560, 400, art_term)

    def btn(d, img, w, h):
        d.rectangle([0, 0, w, h], fill=rgb('#F7C649'))
        rr(d, [w * .07, h * .05, w * .93, h * .95], 10, outline=rgb('#C98F2E'), width=4)
        text(d, (w / 2, h * .16), '过街请按', w * .185, rgb('#383C50'))
        person(d, w * .5, h * .40, h * .30, rgb('#383C50'))
        d.ellipse([w * .24, h * .60, w * .76, h * .60 + w * .52], fill=rgb('#F8F6F1'), outline=rgb('#383C50'), width=4)
        d.ellipse([w * .33, h * .60 + w * .09, w * .67, h * .60 + w * .43], fill=rgb('#E4584E'))
    at.add('btn', 100, 160, btn)

    # 施工告示、检修公告
    def notice(title, lines, head, foot):
        def fn(d, img, w, h):
            d.rectangle([0, 0, w, h], fill=rgb('#FBFAF6'))
            d.rectangle([0, 0, w, h * .18], fill=rgb(head))
            text(d, (w / 2, h * .09), title, w * .13, rgb('#FFFFFF'), sp=w * .02)
            for i, (a, b) in enumerate(lines):
                y = h * (.265 + .092 * i)
                text(d, (w * .07, y), a, w * .062, rgb('#7A8296'), anchor='lm')
                text(d, (w * .34, y), b, w * .062, rgb('#2D3145'), anchor='lm')
                d.line([(w * .07, y + h * .046), (w * .93, y + h * .046)], fill=rgb('#DDE1E9'), width=2)
            text(d, (w / 2, h * .93), foot, w * .058, rgb(head))
        return fn
    at.add('nt_west', 300, 400, notice('施工公告', [('工程', '学园路西延工程'), ('内容', '路基与路面摊铺'), ('工期', '4 月 1 日起 60 天'), ('时间', '08:00 – 18:00'), ('绕行', '请由旧港路通行'), ('单位', '镜原市政工程处'), ('电话', '内线 0427')], '#F28C3E', '不便之处 敬请谅解'))
    at.add('nt_pipe', 300, 400, notice('施工公告', [('工程', '镜面路雨水管更新'), ('内容', '开挖埋管、恢复路面'), ('工期', '4 月 6 日起 45 天'), ('时间', '09:00 – 17:30'), ('绕行', '请由旧港路通行'), ('单位', '镜原市政工程处'), ('电话', '内线 0427')], '#3F7ACB', '夜间不施工 请安心休息'))
    at.add('nt_bridge', 300, 400, notice('检修公告', [('桥名', '潜川两桥'), ('内容', '更换伸缩缝、补涂装'), ('工期', '4 月 3 日起 30 天'), ('车辆', '暂停通行'), ('行人', '暂停通行'), ('单位', '镜原桥梁养护所'), ('电话', '内线 0815')], '#2B8F66', '桥还在 路也还在 请等一等'))

    # 围挡板面
    def hoard(a, b, base, deco):
        def fn(d, img, w, h):
            d.rectangle([0, 0, w, h], fill=rgb(base))
            if deco == 'sakura':
                d.rectangle([0, h * .80, w, h], fill=rgb('#3FBF7F'))
                for x, y, r in ((.08, .22, .10), (.16, .60, .06), (.92, .20, .09), (.85, .62, .06)):
                    blossom(d, w * x, h * y, w * r, rgb('#F6C6D6'), rgb('#E07C9B'), rot=-90 + 40 * x, tip=rgb('#FBE1E9'))
            else:
                d.rectangle([0, h * .80, w, h], fill=rgb('#F28C3E'))
                pts = [(w * t / 40, h * (.62 - .16 * math.sin(t / 40 * math.pi) - .03 * math.sin(t))) for t in range(41)]
                d.polygon(pts + [(w, h * .80), (0, h * .80)], fill=rgb('#CFE4F3'))
            text(d, (w / 2, h * .33), a, h * (.20 if len(a) > 8 else .23), rgb('#3C4766'), sp=h * .02)
            text(d, (w / 2, h * .60), b, h * .105, rgb('#6E7996'))
            text(d, (w / 2, h * .90), '镜原市政  KYOGEN PUBLIC WORKS', h * .085, rgb('#FFFFFF'))
        return fn
    at.add('hd_a', 512, 256, hoard('把路铺到更远处', '学园路西延工程', '#F8F6F1', 'sakura'))
    at.add('hd_b', 512, 256, hoard('下雨也不怕积水', '镜面路雨水管更新', '#F8F6F1', 'hill'))
    at.add('hd_c', 512, 256, hoard('施工重地 闲人止步', '前方不通 请原路返回', '#F7E7C9', 'hill'))

    # 道旗
    def banner(top, bot, l1, l2, dark, motif):
        def fn(d, img, w, h):
            g = np.linspace(0, 1, h)[:, None, None]
            a = np.array(rgb(top))[None, None] * (1 - g) + np.array(rgb(bot))[None, None] * g
            img.paste(Image.fromarray(np.repeat(a, w, 1).astype(np.uint8)))
            if motif == 'sakura':
                blossom(d, w * .5, h * .17, w * .36, rgb('#FFFFFF'), rgb('#E07C9B'), tip=rgb('#FAD3DE'))
                blossom(d, w * .85, h * .90, w * .22, rgb('#FFFFFF'), rgb('#E07C9B'), rot=-60, tip=rgb('#FAD3DE'))
            elif motif == 'term':
                rr(d, [w * .14, h * .07, w * .86, h * .25], 14, fill=rgb('#2B3350'))
                text(d, (w * .5, h * .16), '> _', w * .34, rgb('#5FE3A1'))
            else:
                R = w * .33
                d.ellipse([w * .5 - R, h * .17 - R, w * .5 + R, h * .17 + R], fill=rgb('#FFFFFF'))
                rr(d, [w * .30, h * .125, w * .70, h * .205], 10, fill=rgb('#3FBF7F'))
                for i in range(3):
                    rr(d, [w * (.335 + .118 * i), h * .138, w * (.43 + .118 * i), h * .168], 3, fill=rgb('#EAF6FB'))
                for x in (.38, .62):
                    d.ellipse([w * x - 8, h * .198, w * x + 8, h * .198 + 16], fill=rgb('#4C5A7C'))
            n = len(l1)
            vtext(d, w * .5, h * .29, l1, min(w * .36, h * .56 / n / 1.08), rgb(dark))
            text(d, (w * .5, h * .925), l2, w * .125, rgb(dark))
        return fn
    at.add('bn_plan', 168, 460, banner('#FFFFFF', '#BFE8D3', '共生计划', '第一期', '#2B6F55', 'term'))
    at.add('bn_sakura', 168, 460, banner('#FDEEF2', '#F3A9C1', '樱花季', '4.1–4.15', '#A84463', 'sakura'))
    at.add('bn_shop', 168, 460, banner('#EAF5FC', '#9CC8EE', '春日市集', '站前商店街', '#2D5799', 'train'))

    # 桥名牌、道口名牌
    def plaque(s, sub):
        def fn(d, img, w, h):
            d.rectangle([0, 0, w, h], fill=rgb('#4C5A7C'))
            rr(d, [w * .07, h * .02, w * .93, h * .98], 8, outline=rgb('#DDBB66'), width=5)
            vtext(d, w * .5, h * .065, s, w * .54, rgb('#F6E3B0'), gap=1.14, kind='s')
            text(d, (w * .5, h * .915), sub, w * .13, rgb('#DDBB66'))
        return fn
    at.add('plq_n', 130, 400, plaque('潜川大桥', 'QIANCHUAN'))
    at.add('plq_s', 130, 400, plaque('镜面大桥', 'JINGMIAN'))

    def hut_wall(d, img, w, h):
        d.rectangle([0, 0, w, h], fill=rgb('#F6EFE3'))
        n = 11
        for i in range(n):
            y = h * i / n
            d.rectangle([0, y, w, y + 4], fill=rgb('#D9CDC2'))
            d.rectangle([0, y + 4, w, y + 8], fill=rgb('#FFFBF4'))
        return shade_v(img, 1.0, .95, rng, .015)
    at.add('hut_wall', 200, 200, hut_wall)

    def louver_hut(d, img, w, h):
        g = np.linspace(0, 1, h)[:, None, None]
        a = np.array(rgb('#8FB9DC'))[None, None] * (1 - g) + np.array(rgb('#DCEEF8'))[None, None] * g
        img.paste(Image.fromarray(np.repeat(a, w, 1).astype(np.uint8)))
        d.polygon([(w * .10, h), (w * .42, 0), (w * .62, 0), (w * .30, h)], fill=rgb('#C9E3F4'))
        d.rectangle([0, h * .72, w, h], fill=rgb('#B98E66'))
        rr(d, [w * .56, h * .42, w * .84, h * .74], 6, fill=rgb('#4C5A7C'))
        rr(d, [w * .16, h * .56, w * .30, h * .74], 4, fill=rgb('#E4584E'))
    at.add('window', 160, 130, louver_hut)

    def grill(d, img, w, h):
        d.rectangle([0, 0, w, h], fill=rgb('#4E566F'))
        for i in range(8):
            rr(d, [w * .08, h * (i + .2) / 8, w * .92, h * (i + .72) / 8], 5, fill=rgb('#7A8296'))
    at.add('grill', 96, 96, grill)

    def brand(s, c, bg):
        def fn(d, img, w, h):
            d.rectangle([0, 0, w, h], fill=rgb(bg))
            text(d, (w / 2, h * .47), s, h * (.52 if len(s) > 6 else .72), rgb(c))
            return shade_v(img, 1.05, .92)
        return fn
    at.add('br_dig', 256, 64, brand('镜原重工 JY-35', '#383C50', '#F7C649'))
    at.add('br_roll', 256, 64, brand('镜原重工 R-08', '#F8F6F1', '#3FA57A'))
    at.add('hut_name', 300, 72, brand('道口值班室', '#FFFFFF', '#3F7ACB'))

    def barrier_txt(d, img, w, h):
        d.rectangle([0, 0, w, h], fill=rgb('#F8F6F1'))
        text(d, (w / 2, h / 2), '镜原市政', h * .62, rgb('#E4584E'), sp=h * .1)
    at.add('wb_txt', 200, 64, barrier_txt)

    def cone_seg(d, img, w, h):
        rng2 = np.random.default_rng(63)
        d.rectangle([0, 0, w, h], fill=rgb('#CBB79E'))
        for _ in range(420):
            x, y, r = rng2.random() * w, rng2.random() * h, rng2.uniform(4, 13)
            c = ['#DCCBB3', '#B7A08A', '#E9DCC8', '#C4B4A8', '#A99A93'][rng2.integers(5)]
            d.ellipse([x - r, y - r * .7 + 2, x + r, y + r * .7 + 3], fill=mul(c, .84))
            d.ellipse([x - r, y - r * .7, x + r, y + r * .7], fill=rgb(c))
    at.add('pile', 200, 200, cone_seg)
    out = at.pack()
    return out, at.rects


# ================================================================ 牌面
def tex_sign():
    at = Atlas('sign', 2048, 2048, bg=(120, 128, 150), pad=5)
    BLUE, GREEN, WHITE = '#2F6CC4', '#2B9468', '#FDFDFB'

    def road_name(s, py, bg, no):
        def fn(d, img, w, h):
            d.rectangle([0, 0, w, h], fill=rgb(bg))
            rr(d, [7, 7, w - 7, h - 7], 16, outline=rgb(WHITE), width=5)
            blossom(d, h * .44, h * .46, h * .27, rgb('#F9CEDB'), rgb('#E07C9B'), tip=rgb('#FFFFFF'))
            text(d, (w * .56, h * .37), s, h * .50, rgb(WHITE), sp=h * .10)
            text(d, (w * .47, h * .77), py, h * .185, rgb(WHITE))
            text(d, (w * .90, h * .77), no, h * .16, rgb('#DDE9FA'))
        return fn
    at.add('rn_jm', 440, 136, road_name('镜面路', 'JINGMIAN RD', BLUE, '1–96'))
    at.add('rn_xy', 440, 136, road_name('学园路', 'XUEYUAN RD', BLUE, '1–88'))
    at.add('rn_jg', 440, 136, road_name('旧港路', 'JIUGANG RD', GREEN, '1–64'))
    at.add('rn_qc', 440, 136, road_name('潜川路', 'QIANCHUAN RD', GREEN, '1–70'))

    # 指路牌
    def board(title, up=None, left=None, right=None, kind='T'):
        def fn(d, img, w, h):
            d.rectangle([0, 0, w, h], fill=rgb(BLUE))
            rr(d, [9, 9, w - 9, h - 9], 26, outline=rgb(WHITE), width=7)
            cx, by, ty = w * .5, h * .93, h * .43
            lw = h * .075
            if up:
                arrow(d, [(cx, by), (cx, h * .27)], lw, rgb(WHITE))
            else:
                d.line([(cx, by), (cx, ty - lw / 2 + 1)], fill=rgb(WHITE), width=int(lw))
            if left:
                arrow(d, [(cx, ty), (w * .335, ty)], lw, rgb(WHITE))
            if right:
                arrow(d, [(cx, ty), (w * .665, ty)], lw, rgb(WHITE))

            def lab(x, y, t, a='mm'):
                lines = t.split('|')
                sz = h * .118
                for i, s in enumerate(lines):
                    text(d, (x, y + i * sz * 1.12), s, sz, rgb(WHITE), anchor=a)
            if up:
                lab(cx, h * .155, up)
            if left:
                lab(w * .178, ty - h * (.06 if '|' in left else 0), left)
            if right:
                lab(w * .822, ty - h * (.06 if '|' in right else 0), right)
            bw = d.textlength(title, font=font(h * .10)) + h * .10
            rr(d, [cx - bw / 2, h * .66, cx + bw / 2, h * .815], 8, fill=rgb(WHITE))
            text(d, (cx, h * .735), title, h * .10, rgb(BLUE))
        return fn
    S = (520, 286)
    at.add('db_jg_n', *S, board('旧港路', left='神社后山', right='潜川学园'))
    at.add('db_qc_n', *S, board('潜川路', left='潜川学园', right='运动区'))
    at.add('db_xy_e', *S, board('学园路', up='潜川学园', right='旧港路|老街夜市'))
    at.add('db_xy_w', *S, board('学园路', up='潜川学园', left='潜川路|镜原站'))
    at.add('db_jm_e', *S, board('镜面路', up='站前商店街', left='神社后山', right='铁路道口'))
    at.add('db_jm_w', *S, board('镜面路', up='站前商店街', right='河堤公园', left='铁路道口'))
    at.add('db_jm_m', *S, board('镜面路', up='镜原站', left='河堤公园', right='铁路道口'))

    # 交通标志：方形画布，几何负责外形
    N = 180

    def sq_cross(d, img, w, h):
        d.rectangle([0, 0, w, h], fill=rgb(BLUE))
        rr(d, [w * .035, h * .035, w * .965, h * .965], 20, outline=rgb(WHITE), width=8)
        d.polygon([(w * .5, h * .10), (w * .92, h * .86), (w * .08, h * .86)], fill=rgb(WHITE))
        person(d, w * .50, h * .56, h * .43, rgb('#2D3145'))
        for i in range(5):
            x = w * (.235 + .118 * i)
            d.polygon([(x, h * .84), (x + w * .055, h * .84), (x + w * .045 + w * .02, h * .775), (x + w * .02, h * .775)], fill=rgb('#2D3145'))
    at.add('ts_cross', N, N, sq_cross)

    def tri_base(d, w, h, fill='#F9CB45'):
        d.rectangle([0, 0, w, h], fill=rgb('#2D3145'))
        d.polygon([(w * .5, h * .10), (w * .915, h * .905), (w * .085, h * .905)], fill=rgb(fill))

    def tri_child(d, img, w, h):
        tri_base(d, w, h)
        person(d, w * .60, h * .66, h * .40, rgb('#2D3145'))
        person(d, w * .385, h * .70, h * .32, rgb('#2D3145'))
    at.add('ts_child', N, N, tri_child)

    def tri_work(d, img, w, h):
        tri_base(d, w, h)
        person(d, w * .46, h * .66, h * .44, rgb('#2D3145'), 'dig')
    at.add('ts_work', N, N, tri_work)

    def tri_slow(d, img, w, h):
        tri_base(d, w, h)
        text(d, (w * .5, h * .645), '慢', h * .42, rgb('#2D3145'))
    at.add('ts_slow', N, N, tri_slow)

    def tri_rail(d, img, w, h):
        tri_base(d, w, h)
        k = rgb('#2D3145')
        rr(d, [w * .34, h * .46, w * .66, h * .76], 16, fill=k)
        rr(d, [w * .385, h * .505, w * .485, h * .60], 5, fill=rgb('#F9CB45'))
        rr(d, [w * .515, h * .505, w * .615, h * .60], 5, fill=rgb('#F9CB45'))
        for x in (.40, .60):
            d.ellipse([w * x - 9, h * .67 - 9, w * x + 9, h * .67 + 9], fill=rgb('#F9CB45'))
        d.line([(w * .39, h * .77), (w * .31, h * .87)], fill=k, width=9)
        d.line([(w * .61, h * .77), (w * .69, h * .87)], fill=k, width=9)
        d.line([(w * .355, h * .82), (w * .645, h * .82)], fill=k, width=7)
    at.add('ts_rail', N, N, tri_rail)

    def circ(d, w, h, ring, fill):
        d.rectangle([0, 0, w, h], fill=rgb(ring))
        d.ellipse([w * .02, h * .02, w * .98, h * .98], fill=rgb(ring))
        d.ellipse([w * .12, h * .12, w * .88, h * .88], fill=rgb(fill))

    def c30(d, img, w, h):
        circ(d, w, h, '#DC4646', WHITE)
        text(d, (w * .5, h * .49), '30', h * .47, rgb('#2D3145'))
    at.add('ts_30', N, N, c30)

    def c10t(d, img, w, h):
        circ(d, w, h, '#DC4646', WHITE)
        text(d, (w * .5, h * .49), '10t', h * .36, rgb('#2D3145'))
    at.add('ts_10t', N, N, c10t)

    def c_closed(d, img, w, h):
        circ(d, w, h, '#DC4646', WHITE)
    at.add('ts_closed', 120, 120, c_closed)

    def c_noentry(d, img, w, h):
        d.rectangle([0, 0, w, h], fill=rgb('#DC4646'))
        d.ellipse([w * .02, h * .02, w * .98, h * .98], outline=rgb(WHITE), width=7)
        rr(d, [w * .19, h * .41, w * .81, h * .59], 8, fill=rgb(WHITE))
    at.add('ts_noentry', N, N, c_noentry)

    def c_nopark(d, img, w, h):
        circ(d, w, h, '#DC4646', '#2F6CC4')
        d.line([(w * .22, h * .22), (w * .78, h * .78)], fill=rgb('#DC4646'), width=int(w * .095))
    at.add('ts_nopark', N, N, c_nopark)

    def c_uturn(d, img, w, h):
        d.rectangle([0, 0, w, h], fill=rgb(BLUE))
        d.ellipse([w * .02, h * .02, w * .98, h * .98], outline=rgb(WHITE), width=7)
        lw = int(w * .105)
        d.line([(w * .65, h * .78), (w * .65, h * .42)], fill=rgb(WHITE), width=lw)
        d.arc([w * .345, h * .235, w * .70, h * .59], 180, 360, fill=rgb(WHITE), width=lw)
        d.line([(w * .395, h * .40), (w * .395, h * .56)], fill=rgb(WHITE), width=lw)
        d.polygon([(w * .245, h * .545), (w * .545, h * .545), (w * .395, h * .76)], fill=rgb(WHITE))
    at.add('ts_uturn', N, N, c_uturn)

    def oct_stop(d, img, w, h):
        d.rectangle([0, 0, w, h], fill=rgb('#DC4646'))
        pts = [(w * (.5 + .47 * math.cos(math.radians(22.5 + 45 * i)) / math.cos(math.radians(22.5))), h * (.5 + .47 * math.sin(math.radians(22.5 + 45 * i)) / math.cos(math.radians(22.5)))) for i in range(8)]
        d.polygon(pts, outline=rgb(WHITE), width=8)
        text(d, (w * .5, h * .485), '停', h * .56, rgb(WHITE))
    at.add('ts_stop', N, N, oct_stop)

    def sq_school(d, img, w, h):
        d.rectangle([0, 0, w, h], fill=rgb('#D7F05A'))
        rr(d, [w * .04, h * .03, w * .96, h * .97], 16, outline=rgb('#2D3145'), width=6)
        person(d, w * .60, h * .33, h * .44, rgb('#2D3145'))
        person(d, w * .34, h * .37, h * .35, rgb('#2D3145'))
        text(d, (w * .5, h * .70), '学校区域', w * .20, rgb('#2D3145'))
        text(d, (w * .5, h * .86), '7:00–18:00', w * .115, rgb('#2D3145'))
    at.add('ts_school', 180, 210, sq_school)

    # 校门前立牌
    def totem(d, img, w, h):
        g = np.linspace(0, 1, h)[:, None, None]
        a = np.array(rgb('#FFF5F1'))[None, None] * (1 - g) + np.array(rgb('#F6C6D6'))[None, None] * g
        img.paste(Image.fromarray(np.repeat(a, w, 1).astype(np.uint8)))
        blossom(d, w * .5, h * .105, w * .36, rgb('#F3A9C1'), rgb('#D9708F'), tip=rgb('#FBDCE5'))
        vtext(d, w * .5, h * .20, '学校前慢行', h * .092, rgb('#8E3D58'), gap=1.12)
        d.ellipse([w * .17, h * .735, w * .83, h * .735 + w * .66], fill=rgb('#DC4646'))
        d.ellipse([w * .26, h * .735 + w * .09, w * .74, h * .735 + w * .57], fill=rgb(WHITE))
        text(d, (w * .5, h * .735 + w * .32), '30', w * .30, rgb('#2D3145'))
        text(d, (w * .5, h * .955), 'SCHOOL', w * .165, rgb('#8E3D58'))
    at.add('totem', 170, 620, totem)

    # 封路大牌
    def big(l1, l2, bg, fg, arrow_dir, icon):
        def fn(d, img, w, h):
            d.rectangle([0, 0, w, h], fill=rgb(bg))
            rr(d, [9, 9, w - 9, h - 9], 20, outline=rgb(fg), width=8)
            if icon == 'work':
                x0, x1 = w * .035, w * .285
                d.polygon([((x0 + x1) / 2, h * .13), (x1, h * .80), (x0, h * .80)], fill=rgb('#2D3145'))
                d.polygon([((x0 + x1) / 2, h * .215), (x1 - 24, h * .755), (x0 + 24, h * .755)], fill=rgb('#F9CB45'))
                person(d, (x0 + x1) / 2 - 8, h * .575, h * .33, rgb('#2D3145'), 'dig')
            else:
                r = h * .30
                c = (w * .16, h * .48)
                d.ellipse([c[0] - r, c[1] - r, c[0] + r, c[1] + r], fill=rgb('#DC4646'), outline=rgb(WHITE), width=6)
                rr(d, [c[0] - r * .66, c[1] - r * .2, c[0] + r * .66, c[1] + r * .2], 6, fill=rgb(WHITE))
            text(d, (w * .635, h * .31), l1, h * (.215 if len(l1) > 5 else .27), rgb(fg), sp=h * .02)
            text(d, (w * .635, h * .68), l2, h * .165, rgb(fg))
            if arrow_dir:
                y = h * .68
                arrow(d, [(w * .865, y), (w * (.865 + .085 * arrow_dir), y)], h * .06, rgb(fg))
        return fn
    at.add('bd_work', 560, 260, big('前方道路施工', '车辆请掉头绕行', '#F9CB45', '#2D3145', 0, 'work'))
    at.add('bd_pipe', 560, 260, big('前方管道施工', '车辆请掉头绕行', '#F9CB45', '#2D3145', 0, 'work'))
    at.add('bd_bridge', 560, 260, big('桥面检修', '暂停通行  请掉头', '#2B9468', '#FFFFFF', 0, 'stop'))

    # 道口
    def cross_arm(d, img, w, h):
        d.rectangle([0, 0, w, h], fill=rgb('#F9CB45'))
        text(d, (w * .5, h * .47), '铁路道口', h * .70, rgb('#2D3145'), sp=h * .55)
        for x0, x1 in ((0, .09), (.91, 1)):
            d.rectangle([w * x0, 0, w * x1, h], fill=rgb('#2D3145'))
    at.add('rx_arm', 420, 72, cross_arm)

    def rx_watch(d, img, w, h):
        d.rectangle([0, 0, w, h], fill=rgb(WHITE))
        rr(d, [6, 6, w - 6, h - 6], 12, outline=rgb('#DC4646'), width=7)
        vtext(d, w * .5, h * .045, '小心火车', w * .62, rgb('#DC4646'), gap=1.12)
    at.add('rx_watch', 104, 320, rx_watch)

    def rx_3(d, img, w, h):
        d.rectangle([0, 0, w, h], fill=rgb('#F9CB45'))
        rr(d, [6, 6, w - 6, h - 6], 12, outline=rgb('#2D3145'), width=6)
        for i, s in enumerate(('一停', '二看', '三通过')):
            text(d, (w * .5, h * (.20 + .30 * i)), s, h * .235, rgb('#2D3145'))
    at.add('rx_3', 260, 220, rx_3)

    def rx_led(d, img, w, h):
        d.rectangle([0, 0, w, h], fill=rgb('#2D3145'))
        for sx, x in ((-1, .22), (1, .78)):
            for i in range(5):
                for j in range(5):
                    if abs(j - 2) <= i:
                        px, py = w * x + sx * (2 - i) * h * .13, h * .5 + (j - 2) * h * .15
                        d.ellipse([px - h * .055, py - h * .055, px + h * .055, py + h * .055], fill=rgb('#FF7A68'))
        text(d, (w * .5, h * .5), '列车', h * .42, rgb('#FFB4A6'))
    at.add('rx_led', 260, 100, rx_led)

    def rx_name(s):
        def fn(d, img, w, h):
            d.rectangle([0, 0, w, h], fill=rgb(WHITE))
            rr(d, [5, 5, w - 5, h - 5], 10, outline=rgb('#2D3145'), width=5)
            text(d, (w * .5, h * .47), s, h * .58, rgb('#2D3145'), sp=h * .08)
        return fn
    at.add('rx_jg', 340, 84, rx_name('旧港路道口'))
    at.add('rx_qc', 340, 84, rx_name('潜川路道口'))

    # 导览图
    def city_map(d, img, w, h):
        d.rectangle([0, 0, w, h], fill=rgb('#FBF7EE'))
        d.rectangle([0, 0, w, h * .125], fill=rgb('#3C4766'))
        text(d, (w * .045, h * .062), '镜原市导览图', h * .068, rgb('#FFFFFF'), anchor='lm')
        text(d, (w * .955, h * .065), 'KYOGEN CITY GUIDE', h * .030, rgb('#C9D3EA'), anchor='rm')
        x0, y0, sz = w * .055, h * .165, h * .715
        names = [('神社后山', '#BFD8B4'), ('潜川学园', '#F9D9DF'), ('运动区', '#D5E6C3'), ('住宅区', '#F3E1C7'), ('樱花道', '#F6C6D6'), ('河堤公园', '#C5E3C4'), ('老街夜市', '#F2CDB0'), ('站前商店街', '#F8E3A8'), ('镜原站', '#C9DCF1')]
        d.rectangle([x0 + sz, y0, x0 + sz + w * .115, y0 + sz], fill=rgb('#9CC8EE'))
        vtext(d, x0 + sz + w * .058, y0 + sz * .36, '潜川', h * .055, rgb('#FFFFFF'))
        rail = y0 + sz + h * .022
        g, q = sz * .045, (sz - 2 * sz * .045) / 3
        for i, (s, c) in enumerate(names):
            cx, cy = x0 + (i % 3) * (q + g), y0 + (i // 3) * (q + g)
            rr(d, [cx, cy, cx + q, cy + q], 14, fill=rgb(c))
            text(d, (cx + q / 2, cy + q / 2), s, h * (.046 if len(s) < 5 else .040), rgb('#3C4766'))
        for i, s in enumerate(('学园路', '镜面路')):
            y = y0 + (i + 1) * q + (i + .5) * g
            text(d, (x0 + q * .5, y), s, h * .028, rgb('#6B7389'))
            d.rectangle([x0 + sz, y - 8, x0 + sz + w * .115, y + 8], fill=rgb('#FBF7EE'))        # 过河的桥
            for e in (-8, 8):
                d.line([(x0 + sz, y + e), (x0 + sz + w * .115, y + e)], fill=rgb('#4C5A7C'), width=3)
        for i, s in enumerate(('旧港路', '潜川路')):
            vtext(d, x0 + (i + 1) * q + (i + .5) * g, y0 + sz * .455, s, h * .025, rgb('#6B7389'))
        d.line([(x0 - 14, rail), (x0 + sz + w * .115, rail)], fill=rgb('#4C5A7C'), width=9)
        for i in range(34):
            d.line([(x0 + i * (sz + w * .115) / 34, rail - 11), (x0 + i * (sz + w * .115) / 34, rail + 11)], fill=rgb('#4C5A7C'), width=4)
        lx = x0 + sz + w * .15
        for i, (c, s) in enumerate((('#3FBF7F', '信标'), ('#2F6CC4', '公交站'), ('#DC4646', '道口'), ('#F28C3E', '施工中'), ('#E68FAE', '赏樱'))):
            y = h * (.22 + .085 * i)
            d.ellipse([lx, y - 13, lx + 26, y + 13], fill=rgb(c))
            text(d, (lx + 38, y), s, h * .032, rgb('#3C4766'), anchor='lm')

        def dot(px, pz, c):
            X = x0 + (px + 233) / 466 * sz
            Y_ = y0 + (233 - pz) / 466 * sz
            d.ellipse([X - 11, Y_ - 11, X + 11, Y_ + 11], fill=rgb(c), outline=rgb('#FFFFFF'), width=4)
        for px, pz, c in ((-31, 80, '#2F6CC4'), (31, 80, '#2F6CC4'), (31, -80, '#2F6CC4'), (-31, -80, '#2F6CC4'), (-80, -226, '#DC4646'), (80, -226, '#DC4646'), (-226, 80, '#F28C3E'), (-226, -80, '#F28C3E'), (226, 80, '#F28C3E'), (226, -80, '#F28C3E'), (0, 58, '#E68FAE'), (-80, 82, '#3FBF7F')):
            dot(px, pz, c)
        d.polygon([(w * .90, h * .72), (w * .925, h * .80), (w * .90, h * .78), (w * .875, h * .80)], fill=rgb('#DC4646'))
        text(d, (w * .90, h * .835), '北', h * .036, rgb('#3C4766'))
    at.add('map', 680, 500, city_map)

    def bus_flag(d, img, w, h):
        d.rectangle([0, 0, w, h], fill=rgb(BLUE))
        rr(d, [5, 5, w - 5, h - 5], 10, outline=rgb(WHITE), width=5)
        rr(d, [w * .24, h * .20, w * .76, h * .72], 14, fill=rgb(WHITE))
        rr(d, [w * .30, h * .28, w * .70, h * .47], 6, fill=rgb(BLUE))
        for x in (.34, .66):
            d.ellipse([w * x - 9, h * .60 - 9, w * x + 9, h * .60 + 9], fill=rgb(BLUE))
        for x in (.32, .60):
            rr(d, [w * x, h * .70, w * x + w * .08, h * .79], 4, fill=rgb(WHITE))
    at.add('ts_bus', 140, 140, bus_flag)
    out = at.pack()
    return out, at.rects


def tex_signal():
    at = Atlas('signal', 512, 256, bg=(40, 42, 58), pad=6)

    def lens(d, img, w, h):
        c = w / 2
        d.rectangle([0, 0, w, h], fill=(46, 46, 60))
        for i in range(16):
            r = c * (1 - i / 16)
            v = int(150 + 105 * (i / 15) ** .6)
            d.ellipse([c - r, c - r, c + r, c + r], fill=(v, v, v))
        for i in range(-8, 9):
            for j in range(-8, 9):
                x, y = c + (i + (j % 2) * .5) * w * .064, c + j * w * .056
                if math.hypot(x - c, y - c) < c * .9:
                    d.ellipse([x - 4, y - 4, x + 4, y + 4], fill=(255, 255, 255))
        d.ellipse([w * .24, h * .16, w * .46, h * .30], fill=(255, 255, 255))
    at.add('lens', 176, 176, lens)

    def man(pose):
        def fn(d, img, w, h):
            d.rectangle([0, 0, w, h], fill=(44, 46, 62))
            person(d, w * .5, h * .5, h * .82, (255, 255, 255), pose)
        return fn
    at.add('man_stand', 140, 176, man('stand'))
    at.add('man_walk', 140, 176, man('walk'))
    out = at.pack()
    return out, at.rects


def tex_cut():
    at = Atlas('cut', 1024, 1024, bg=(255, 255, 255), alpha=True, pad=4)

    def mesh(d, img, w, h):
        img.paste((0x8E, 0x97, 0xAD, 0), [0, 0, w, h])
        n = 8
        for i in range(-n, n + 1):
            d.line([(w * i / n, 0), (w * (i + n) / n, h)], fill=rgb('#A9B2C6') + (255,), width=int(w * .017))
            d.line([(w * i / n, h), (w * (i + n) / n, 0)], fill=rgb('#8E97AD') + (255,), width=int(w * .017))
    at.add('mesh', 320, 320, mesh)

    def petals(n, spread, seed, cols):
        def fn(d, img, w, h):
            img.paste(rgb(cols[0]) + (0,), [0, 0, w, h])
            r2 = np.random.default_rng(seed)
            for _ in range(n):
                a, q = r2.uniform(0, 2 * math.pi), min(1, abs(r2.normal(0, spread)))
                x, y = w * (.5 + .46 * q * math.cos(a)), h * (.5 + .46 * q * math.sin(a))
                s, t = r2.uniform(w * .020, w * .034), r2.uniform(0, math.pi * 2)
                pts = [(x + s * (px * 1.5 * math.cos(t) - (py - .5) * 1.7 * math.sin(t)), y + s * (px * 1.5 * math.sin(t) + (py - .5) * 1.7 * math.cos(t))) for px, py in ((0, 0), (.33, .35), (.30, .85), (0, .72), (-.30, .85), (-.33, .35))]
                d.polygon(pts, fill=rgb(cols[r2.integers(len(cols))]) + (255,))
        return fn
    pk = ['#F6C6D6', '#F9D7E1', '#EFA9BF', '#FDE9EF']
    at.add('petal_a', 300, 300, petals(70, .55, 71, pk))
    at.add('petal_b', 300, 300, petals(34, .65, 72, pk))
    at.add('petal_c', 380, 150, petals(80, .60, 73, pk))
    gk = ['#A9C76E', '#8FB55E', '#C3D98A', '#7FA653']
    at.add('leaf_a', 240, 240, petals(16, .65, 74, gk))

    def tuft(seed, flower):
        def fn(d, img, w, h):
            img.paste(rgb('#7FB36B') + (0,), [0, 0, w, h])
            r2 = np.random.default_rng(seed)
            for i in range(20):
                x = w * r2.uniform(.22, .78)
                tip = (x + w * r2.uniform(-.26, .26), h * r2.uniform(.02, .45))
                b = w * r2.uniform(.018, .034)
                c = ['#7FB36B', '#9CCB7E', '#6A9F63', '#B4D991'][r2.integers(4)]
                mid = ((x + tip[0]) / 2 + w * r2.uniform(-.03, .03), (h + tip[1]) / 2)
                d.polygon([(x - b, h), (mid[0] - b * .8, mid[1]), tip, (mid[0] + b * .8, mid[1]), (x + b, h)], fill=rgb(c) + (255,))
            if flower:
                for _ in range(5):
                    x, y, r = w * r2.uniform(.2, .8), h * r2.uniform(.08, .45), w * .042
                    for k in range(5):
                        a = 2 * math.pi * k / 5
                        d.ellipse([x + r * math.cos(a) - r * .8, y + r * math.sin(a) - r * .8, x + r * math.cos(a) + r * .8, y + r * math.sin(a) + r * .8], fill=rgb(flower) + (255,))
                    d.ellipse([x - r * .6, y - r * .6, x + r * .6, y + r * .6], fill=rgb('#F7C649') + (255,))
        return fn
    at.add('tuft_a', 200, 160, tuft(75, None))
    at.add('tuft_b', 200, 160, tuft(76, '#FFFFFF'))
    at.add('tuft_c', 200, 160, tuft(77, '#F3A9C1'))
    out = at.pack()
    return out, at.rects


# ================================================================ 汇总
def build(tex_dir):
    tex_dir = Path(tex_dir)
    tex_dir.mkdir(parents=True, exist_ok=True)
    rects = {}
    tex_asphalt().save(tex_dir / 'asphalt.png', optimize=True)
    for name, fn in (('pave', tex_pave), ('trim', tex_trim), ('detail', tex_detail), ('props', tex_props), ('sign', tex_sign), ('signal', tex_signal), ('cut', tex_cut)):
        im, r = fn()
        im.save(tex_dir / f'{name}.png', optimize=True)
        rects[name] = r
    return rects


if __name__ == '__main__':
    import sys
    out = Path(sys.argv[1])
    r = build(out)
    (out / 'rects.json').write_text(json.dumps(r))
    for f in sorted(out.glob('*.png')):
        print(f.name, Image.open(f).size, f.stat().st_size // 1024, 'KB')
