"""手绘感平涂贴图：画布、字体、图集、调色板、图标和包装模板。全部由代码画出，不用任何外部图片。"""
import math
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

SS = 2  # 超采样倍数
_N = '/usr/share/fonts/opentype/noto/'
_T = '/usr/share/fonts/truetype/'
FONTS = {
    'sans': (_N + 'NotoSansCJK-Bold.ttc', 2), 'med': (_N + 'NotoSansCJK-Medium.ttc', 2),
    'black': (_N + 'NotoSansCJK-Black.ttc', 2), 'serif': (_N + 'NotoSerifCJK-Bold.ttc', 2),
    'serifb': (_N + 'NotoSerifCJK-Black.ttc', 2), 'kai': (_T + 'lxgw-wenkai/LXGWWenKai-Bold.ttf', 0),
    'kail': (_T + 'lxgw-wenkai/LXGWWenKai-Regular.ttf', 0), 'smile': (_T + 'smiley-sans/SmileySans-Oblique.ttf', 0),
}


@lru_cache(None)
def font(name, px):
    path, index = FONTS[name]
    return ImageFont.truetype(path, max(4, int(px)), index=index)


# ---------------------------------------------------------------- 颜色
def rgb(c):
    if isinstance(c, str):
        c = c.lstrip('#')
        return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4))
    return tuple(int(v) for v in c[:3])


def hexs(c):
    return '#%02X%02X%02X' % tuple(int(round(max(0, min(255, v)))) for v in rgb(c))


def mix(a, b, t):
    a, b = rgb(a), rgb(b)
    return hexs([a[i] + (b[i] - a[i]) * t for i in range(3)])


def dk(c, t=.25):
    """往冷紫里压暗，不往黑里压。"""
    return mix(c, '#33265C', t)


def lt(c, t=.3):
    return mix(c, '#FFFFFF', t)


def lum(c):
    r, g, b = rgb(c)
    return (.3 * r + .59 * g + .11 * b) / 255


# ---------------------------------------------------------------- 画布
class Cv:
    def __init__(self, w, h, bg=None):
        self.w, self.h = w, h
        self.im = Image.new('RGBA', (int(w * SS), int(h * SS)), (*rgb(bg), 255) if bg else (0, 0, 0, 0))
        self.d = ImageDraw.Draw(self.im)

    def _c(self, c, a=255):
        return None if c is None else (*rgb(c), a)

    def _over(self, a, draw):
        """半透明图形先画到单独一层再叠上。"""
        layer = Image.new('RGBA', self.im.size, (0, 0, 0, 0))
        draw(ImageDraw.Draw(layer))
        layer.putalpha(layer.getchannel('A').point(lambda v: int(v * a)))
        self.im.alpha_composite(layer)
        self.d = ImageDraw.Draw(self.im)

    def fill(self, c):
        self.d.rectangle([0, 0, self.im.width, self.im.height], fill=self._c(c))

    def rect(self, x0, y0, x1, y1, c, r=0, a=1., line=None, lw=0):
        box = [min(x0, x1) * SS, min(y0, y1) * SS, max(x0, x1) * SS - 1, max(y0, y1) * SS - 1]
        if box[2] <= box[0] or box[3] <= box[1]:
            return
        f = lambda d: d.rounded_rectangle(box, max(0, r * SS), fill=self._c(c), outline=self._c(line), width=int(lw * SS))
        f(self.d) if a >= 1 else self._over(a, f)

    def ell(self, cx, cy, rx, ry, c, a=1., line=None, lw=0):
        box = [(cx - rx) * SS, (cy - ry) * SS, (cx + rx) * SS, (cy + ry) * SS]
        f = lambda d: d.ellipse(box, fill=self._c(c), outline=self._c(line), width=int(lw * SS))
        f(self.d) if a >= 1 else self._over(a, f)

    def circ(self, cx, cy, r, c, a=1., line=None, lw=0):
        self.ell(cx, cy, r, r, c, a, line, lw)

    def rell(self, cx, cy, rx, ry, deg, c, a=1.):
        t = math.radians(deg)
        self.poly([(cx + rx * math.cos(k) * math.cos(t) - ry * math.sin(k) * math.sin(t),
                    cy + rx * math.cos(k) * math.sin(t) + ry * math.sin(k) * math.cos(t))
                   for k in [i * math.tau / 40 for i in range(40)]], c, a)

    def poly(self, pts, c, a=1.):
        p = [(x * SS, y * SS) for x, y in pts]
        f = lambda d: d.polygon(p, fill=self._c(c))
        f(self.d) if a >= 1 else self._over(a, f)

    def line(self, pts, c, w=2, a=1., caps=True):
        p = [(x * SS, y * SS) for x, y in pts]
        W = max(1, int(round(w * SS)))

        def f(d):
            d.line(p, fill=self._c(c), width=W, joint='curve')
            if caps and W > 2:
                for x, y in (p[0], p[-1]):
                    d.ellipse([x - W / 2, y - W / 2, x + W / 2, y + W / 2], fill=self._c(c))
        f(self.d) if a >= 1 else self._over(a, f)

    def arc(self, cx, cy, r, a0, a1, c, w=2, ry=None):
        ry = ry or r
        n = max(6, int(abs(a1 - a0) / 6))
        self.line([(cx + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)),
                    cy + ry * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)], c, w)

    def pie(self, cx, cy, r, a0, a1, c):
        self.d.pieslice([(cx - r) * SS, (cy - r) * SS, (cx + r) * SS, (cy + r) * SS], a0, a1, fill=self._c(c))

    def star(self, cx, cy, r, c, n=5, inner=.45, rot=-90, a=1.):
        self.poly([(cx + r * (1 if i % 2 == 0 else inner) * math.cos(math.radians(rot + i * 180 / n)),
                    cy + r * (1 if i % 2 == 0 else inner) * math.sin(math.radians(rot + i * 180 / n)))
                   for i in range(2 * n)], c, a)

    def grad(self, x0, y0, x1, y1, stops, horiz=False, r=0):
        """stops: [(位置, 颜色)…]，画在圆角矩形里。"""
        W, H = int(round((x1 - x0) * SS)), int(round((y1 - y0) * SS))
        if W < 1 or H < 1:
            return
        n = W if horiz else H
        t = np.linspace(0, 1, n)
        pos = [s[0] for s in stops]
        arr = np.stack([np.interp(t, pos, [rgb(s[1])[k] for s in stops]) for k in range(3)], -1)
        arr = np.tile(arr[None], (H, 1, 1)) if horiz else np.tile(arr[:, None], (1, W, 1))
        im = Image.fromarray(arr.round().astype('uint8'), 'RGB')
        mask = Image.new('L', (W, H), 0)
        ImageDraw.Draw(mask).rounded_rectangle([0, 0, W - 1, H - 1], r * SS, fill=255)
        self.im.paste(im, (int(round(x0 * SS)), int(round(y0 * SS))), mask)

    def tw(self, s, f, size):
        return font(f, size * SS).getlength(s) / SS

    def text(self, x, y, s, f='sans', size=20, c='#FFFFFF', anchor='mm', st=0, sc=None, maxw=None, a=1., rot=0):
        if maxw:
            w = self.tw(s, f, size) + 2 * st
            if w > maxw:
                size = max(5, size * maxw / w)
        fo = font(f, size * SS)
        if rot:
            box = fo.getbbox(s, stroke_width=int(st * SS))
            W, H = box[2] - box[0] + 8, box[3] - box[1] + 8
            t = Image.new('RGBA', (W, H), (0, 0, 0, 0))
            ImageDraw.Draw(t).text((4 - box[0], 4 - box[1]), s, font=fo, fill=self._c(c), stroke_width=int(st * SS), stroke_fill=self._c(sc))
            t = t.rotate(rot, expand=True, resample=Image.BICUBIC)
            self.im.alpha_composite(t, (max(0, int(x * SS - t.width / 2)), max(0, int(y * SS - t.height / 2))))
            self.d = ImageDraw.Draw(self.im)
            return size
        f2 = lambda d: d.text((x * SS, y * SS), s, font=fo, fill=self._c(c), anchor=anchor, stroke_width=int(st * SS), stroke_fill=self._c(sc))
        f2(self.d) if a >= 1 else self._over(a, f2)
        return size

    def vtext(self, x, y0, s, f='serif', size=20, c='#FFFFFF', y1=None, gap=1.08, st=0, sc=None):
        """竖排；给 y1 时自动缩到放得下。返回末尾 y。"""
        if y1 is not None and len(s) * size * gap > y1 - y0:
            size = (y1 - y0) / (len(s) * gap)
        for i, ch in enumerate(s):
            self.text(x, y0 + size * gap * (i + .5), ch, f, size, c, st=st, sc=sc)
        return y0 + size * gap * len(s)

    def put(self, o, x, y, rot=0, scale=1.):
        im = o.im
        if scale != 1:
            im = im.resize((max(1, int(im.width * scale)), max(1, int(im.height * scale))), Image.LANCZOS)
        if rot:
            im = im.rotate(rot, expand=True, resample=Image.BICUBIC)
        self.im.alpha_composite(im, (int(round(x * SS - (im.width / 2 if rot else 0))), int(round(y * SS - (im.height / 2 if rot else 0)))))
        self.d = ImageDraw.Draw(self.im)

    def done(self, bg=None):
        im = self.im
        if bg:
            b = Image.new('RGBA', im.size, (*rgb(bg), 255))
            b.alpha_composite(im)
            im = b
        return im.resize((int(self.w), int(self.h)), Image.LANCZOS)


# ---------------------------------------------------------------- 图集
class Atlas:
    """按架子式排布的图集；每块四周外扩 pad 像素，防止 mipmap 串色。"""

    def __init__(self, name, w, h=None, pad=4, bg='#FFFFFF', alpha=False):
        self.name, self.w, self.h, self.pad, self.bg, self.alpha = name, w, h or w, pad, bg, alpha
        self.items, self.rects = [], {}

    def add(self, key, w, h, fn=None, *a, **k):
        assert key not in {i[0] for i in self.items}, key
        self.items.append((key, int(w), int(h), fn, a, k))
        return key

    def pack(self, path=None):
        pad = self.pad
        order = sorted(range(len(self.items)), key=lambda i: (-self.items[i][2], -self.items[i][1], i))
        x = y = row = 0
        sheet = Image.new('RGBA', (self.w, self.h), (*rgb(self.bg), 0 if self.alpha else 255))
        used = 0
        shelves = []  # [y, 高, 已用宽]
        for i in order:
            key, w, h, fn, a, k = self.items[i]
            W, H = w + 2 * pad, h + 2 * pad
            for s in shelves:
                if H <= s[1] and s[2] + W <= self.w:
                    x, y = s[2], s[0]
                    s[2] += W
                    break
            else:
                y = shelves[-1][0] + shelves[-1][1] if shelves else 0
                if y + H > self.h:
                    raise ValueError(f'图集 {self.name} 放不下 {key}：还差 {y + H - self.h} 像素，已用 {used / self.w / self.h:.0%}')
                shelves.append([y, H, W])
                x = 0
            used += W * H
            if fn is not None:
                cv = Cv(w, h)
                fn(cv, *a, **k)
                im = cv.done(None if self.alpha else self.bg)
                # 外扩描边
                big = Image.new('RGBA', (W, H))
                big.paste(im.resize((W, H), Image.NEAREST), (0, 0))
                arr = np.array(im)
                ext = np.pad(arr, ((pad, pad), (pad, pad), (0, 0)), mode='edge')
                sheet.paste(Image.fromarray(ext), (x, y))
            self.rects[key] = (x + pad, y + pad, w, h)
        self.fill = used / self.w / self.h
        if path:
            save_png(sheet if self.alpha else sheet.convert('RGB'), path)
        return self

    def uv(self, key, inset=.6):
        x, y, w, h = self.rects[key]
        i = inset
        return ((x + i) / self.w, 1 - (y + h - i) / self.h, (x + w - i) / self.w, 1 - (y + i) / self.h)


def save_png(im, path):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    im.save(path, optimize=True)


# ---------------------------------------------------------------- 调色板：每格左边是上亮下暗的底色，右边是描亮边用的浅色
PAL = {
    'white': '#FBFAFD', 'snow': '#FFFFFF', 'offwhite': '#F4F1EC', 'cream': '#FBF1DC', 'ivory': '#F2E4C6', 'pearl': '#EAE6F4',
    'lgrey': '#D8DCE7', 'grey': '#B3B9CA', 'mgrey': '#8C93AA', 'dgrey': '#5F667F', 'slate': '#474D68', 'ink': '#31334F', 'black': '#26273D',
    'green': '#1FA566', 'dgreen': '#137A4E', 'mint': '#BFECD2', 'mintl': '#E1F6EA', 'leaf': '#62B85C', 'leafd': '#3F9450', 'leafl': '#A5D86A',
    'lime': '#BBDD4C', 'term': '#3FBF7F', 'teal': '#2F8F8C', 'forest': '#2F5D4A', 'olive': '#7C8450',
    'sky': '#9CC8EE', 'skyl': '#D3E9FA', 'skyd': '#6CABE2', 'blue': '#4A8FDB', 'dblue': '#2E62AE', 'navy': '#2D3B6B', 'cyan': '#5FD2E2', 'aqua': '#ABE8EF',
    'yellow': '#FFD451', 'yellowl': '#FFE99B', 'butter': '#FFF1C4', 'melon': '#FFE6C6', 'gold': '#F2B441', 'orange': '#FF9C42', 'dorange': '#F0772F', 'apricot': '#FFCD97', 'peach': '#FFE0C8',
    'red': '#E54B50', 'dred': '#B73341', 'wine': '#7E2C41', 'pink': '#F6C6D6', 'pinkl': '#FBE3EB', 'hotpink': '#F083A8', 'rose': '#D9627F',
    'lilac': '#CBBBEC', 'lilacl': '#E8DFF9', 'violet': '#9D82D6', 'plum': '#6C4C91', 'dplum': '#463264', 'amethyst': '#A06BE0', 'crystal': '#D9C2FF',
    'walnut': '#754B38', 'walnutd': '#52332B', 'walnutl': '#9A6A4C', 'oak': '#CC9E68', 'oakl': '#E6C492', 'birch': '#F2DDB6', 'redwood': '#95523A', 'cork': '#D9AE7C',
    'rice': '#FEFCF4', 'nori': '#2A3D35', 'egg': '#FFE394', 'yolk': '#FFB836', 'salmon': '#FFA17E', 'fry': '#DC9040', 'fryd': '#BC6F2D', 'fryl': '#F0B568',
    'broc': '#63A64C', 'meat': '#A2624A', 'radish': '#FAF1DA', 'konjac': '#9D97AE', 'chikuwa': '#EBC48F', 'choco': '#5F3929', 'broth': '#CE9242', 'tofu': '#F9EBCB',
    'glassy': '#E3F4FB', 'coolglow': '#EAF8FF', 'warmglow': '#FFE7B8', 'amber': '#FFC36E', 'lilacglow': '#F1E4FF', 'bulb': '#FFF3D2', 'led': '#F7FCFF',
    'ledgreen': '#7CF2B0', 'ledred': '#FF6F6A', 'ledblue': '#8FD3FF', 'velvet': '#6F4EA3', 'velvetl': '#A98EDB', 'velvetd': '#4B3278', 'rubber': '#4A4C5E',
    'iron': '#4A4C60', 'ironl': '#6D7088', 'brick': '#C9694F', 'clay': '#E1A37F', 'leather': '#8A5638', 'leatherd': '#63392B', 'paper': '#F7EFDD', 'paperd': '#E6D9BC',
    'jeans': '#5F79A8', 'canvas': '#EADBBE', 'mustard': '#D9A33E', 'moss': '#6F8A56', 'dustyblue': '#7F9BBF', 'brown': '#8D6147', 'tan': '#D6B48C',
}
METAL = {
    'chrome': ['#7E8BAC', '#B9C4DA', '#F9FCFF', '#D4DCEB', '#8F9CBC', '#CBD4E6', '#FFFFFF', '#E3E9F4'],
    'steel': ['#8792AE', '#A9B3C9', '#DDE4F0', '#C2CBDC', '#A0ABC4', '#C7D0E0', '#EEF2F9', '#D3DAE7'],
    'silver': ['#9C9BBE', '#C6C6DD', '#FFFFFF', '#DEDDEE', '#A9A8C9', '#D7D6EA', '#FFFFFF', '#ECEBF6'],
    'brass': ['#8A5B2C', '#C08A3C', '#FFE59A', '#E2AF4F', '#A8742F', '#DDA947', '#FFF0B8', '#EDC063'],
    'copper': ['#8C4A35', '#C4744E', '#FFC9A0', '#E1936A', '#A95C3E', '#DB8A60', '#FFD9B8', '#EBA67C'],
    'gunmetal': ['#353751', '#4D5070', '#8E94B4', '#626685', '#42455F', '#5B5F7D', '#9BA1BF', '#6D7190'],
    'rosegold': ['#A86A6E', '#D39A97', '#FFE3DB', '#EDBDB4', '#BE8280', '#E3AFA6', '#FFECE5', '#F2CABF'],
}
CELL, COLS = 64, 16
PAL_INDEX = {k: i for i, k in enumerate(list(PAL) + list(METAL))}


def draw_palette(path):
    im = Image.new('RGB', (CELL * COLS, CELL * COLS), (255, 255, 255))
    px = np.array(im)
    t = (np.arange(CELL) + .5) / CELL  # 0 在上
    for name, i in PAL_INDEX.items():
        x, y = (i % COLS) * CELL, (i // COLS) * CELL
        if name in PAL:
            c = PAL[name]
            dark = lum(c) < .3
            stops = [(0, lt(c, .10)), (.45, c), (1, dk(c, .10 if dark else .13))]
            hi = lt(c, .30 if dark else .55)
        else:
            m = METAL[name]
            stops = [(k / (len(m) - 1), v) for k, v in enumerate(reversed(m))]
            hi = lt(max(m, key=lum), .5)
        col = np.stack([np.interp(t, [s[0] for s in stops], [rgb(s[1])[k] for s in stops]) for k in range(3)], -1)
        px[y:y + CELL, x:x + 44] = col[:, None].round()
        px[y:y + CELL, x + 44:x + CELL] = rgb(hi)
    save_png(Image.fromarray(px), path)


def pal_uv(name):
    """返回 (底色 u, 暗端 v, 亮端 v, 亮边 u, 亮边 v)。"""
    i = PAL_INDEX[name]
    n = CELL * COLS
    x, y = (i % COLS) * CELL, (i // COLS) * CELL
    return ((x + 20) / n, 1 - (y + CELL - 7) / n, 1 - (y + 7) / n, (x + 54) / n, 1 - (y + CELL / 2) / n)


# ---------------------------------------------------------------- 图标（cx, cy 中心，r 半径）
def _lens(cx, cy, r, deg, fat=.5, n=14):
    """两段弧围成的叶片形。"""
    t = math.radians(deg)
    pts = []
    for s in (1, -1):
        for i in range(n + 1):
            u = -1 + 2 * i / n if s > 0 else 1 - 2 * i / n
            pts.append((u * r, s * fat * r * (1 - u * u)))
    return [(cx + x * math.cos(t) - y * math.sin(t), cy + x * math.sin(t) + y * math.cos(t)) for x, y in pts]


def icon(v, k, x, y, r, c=None, bg='#FFFFFF'):
    """k 图标名；c 主色（不给就用默认色）。"""
    L, P, C, E, A = v.line, v.poly, v.circ, v.ell, v.arc
    if k == 'leaf':
        c = c or '#4FAE5B'
        P(_lens(x, y, r, -40, .55), c); L([(x - r * .72, y + r * .62), (x + r * .6, y - r * .52)], lt(c, .45), r * .08)
        for s in (-.3, .1, .45):
            px, py = x + s * r * .8, y - s * r * .68
            L([(px, py), (px + r * .02, py - r * .3)], lt(c, .35), r * .05); L([(px, py), (px + r * .3, py + r * .03)], lt(c, .35), r * .05)
    elif k in ('citrus', 'lemon', 'orange', 'lime'):
        c = c or {'lemon': '#FFD63B', 'orange': '#FF9A2E', 'lime': '#9CCB3B', 'citrus': '#FFD63B'}[k]
        C(x, y, r, dk(c, .08)); C(x, y, r * .86, '#FFFBEA'); C(x, y, r * .78, c)
        for i in range(8):
            a = math.tau * i / 8
            L([(x, y), (x + r * .78 * math.cos(a), y + r * .78 * math.sin(a))], '#FFFBEA', r * .07, caps=False)
        C(x, y, r * .1, '#FFFBEA')
    elif k == 'peach':
        c = c or '#FF9FB2'
        E(x - r * .22, y + r * .08, r * .72, r * .82, c); E(x + r * .26, y + r * .08, r * .68, r * .8, lt(c, .22))
        P(_lens(x + r * .3, y - r * .78, r * .42, -25, .5), '#5DB35A'); A(x + r * .6, y + r * .1, r * .7, 150, 215, dk(c, .2), r * .06)
    elif k == 'grape':
        c = c or '#8E63C9'
        for i, (dx, dy) in enumerate([(-.5, -.2), (0, -.25), (.5, -.2), (-.26, .2), (.26, .2), (0, .6)]):
            C(x + dx * r, y + dy * r, r * .3, c); C(x + dx * r - r * .08, y + dy * r - r * .1, r * .09, lt(c, .6))
        P(_lens(x + r * .3, y - r * .72, r * .4, -20, .5), '#5DB35A'); L([(x, y - r * .4), (x + .02 * r, y - r * .9)], '#7A5A3C', r * .09)
    elif k == 'bean':
        c = c or '#6B3F2A'
        v.rell(x - r * .3, y - r * .1, r * .62, r * .42, -50, c); v.rell(x + r * .36, y + r * .2, r * .62, r * .42, -30, lt(c, .12))
        L([(x - r * .58, y + r * .3), (x - r * .3, y - r * .06), (x - r * .02, y - r * .5)], lt(c, .5), r * .08)
        L([(x - r * .1, y + r * .44), (x + r * .34, y + r * .24), (x + r * .8, y - r * .04)], lt(c, .55), r * .08)
    elif k == 'bolt':
        P([(x + r * .25, y - r), (x - r * .6, y + r * .15), (x - r * .05, y + r * .12), (x - r * .25, y + r), (x + r * .62, y - r * .2), (x + r * .08, y - r * .16)], c or '#FFE14A')
    elif k == 'moon':
        c = c or '#FFE38A'
        pts = [(x + r * math.cos(a), y + r * math.sin(a)) for a in np.linspace(math.radians(-60), math.radians(210), 30)][::-1]
        pts2 = [(x + r * .36 + r * .78 * math.cos(a), y - r * .3 + r * .78 * math.sin(a)) for a in np.linspace(math.radians(188), math.radians(-38), 24)[::-1]]
        P(pts[::-1] + pts2[::-1], c)
    elif k == 'whale':
        c = c or '#3F78C9'
        P([(x - r * .95, y + r * .1)] + [(x - r * .2 + r * .75 * math.cos(a), y + r * .15 - r * .62 * math.sin(a)) for a in np.linspace(math.pi, 0, 18)] + [(x + r * .5, y + r * .6), (x - r * .5, y + r * .62)], c)
        E(x - r * .2, y + r * .42, r * .62, r * .28, lt(c, .7))
        P([(x + r * .4, y + r * .3), (x + r * .72, y - r * .12), (x + r * .5, y - r * .55), (x + r * .85, y - r * .38), (x + r * 1.05, y - r * .72), (x + r * 1.04, y - r * .2), (x + r * .72, y + r * .5)], c)
        C(x - r * .58, y + r * .14, r * .07, '#22305A')
        A(x - r * .34, y - r * .66, r * .2, 180, 350, lt(c, .35), r * .08); A(x + r * .02, y - r * .66, r * .18, 190, 360, lt(c, .35), r * .08)
    elif k == 'chip':
        c = c or '#F6C246'
        for dx, dy, s, d in ((-.35, .15, .7, -20), (.35, -.05, .74, 24)):
            v.rell(x + dx * r, y + dy * r, r * s, r * s * .72, d, dk(c, .1)); v.rell(x + dx * r, y + dy * r - r * .05, r * s * .9, r * s * .6, d, c)
            for q in (-.3, .05, .35):
                C(x + dx * r + q * r * .8, y + dy * r + math.sin(q * 9) * r * .16, r * .05, dk(c, .25))
    elif k == 'shrimp':
        c = c or '#FF8E6B'
        A(x, y, r * .62, 100, 380, c, r * .46)
        for i in range(5):
            a = math.radians(130 + i * 48); L([(x + r * .42 * math.cos(a), y + r * .42 * math.sin(a)), (x + r * .84 * math.cos(a), y + r * .84 * math.sin(a))], lt(c, .5), r * .06)
        P([(x - r * .1, y + r * .55), (x - r * .7, y + r * .5), (x - r * .55, y + r * .95), (x - r * .05, y + r * .85)], dk(c, .15))
    elif k == 'chili':
        c = c or '#E5383B'
        for dx, s in ((-.28, .9), (.3, 1.)):
            q = [(x + dx * r + r * .5 * t * t * s + (w * r * .2 * (1 - t)), y - r * .6 + r * 1.5 * t * s) for t, w in [(i / 10, 1) for i in range(11)]] + [(x + dx * r + r * .5 * t * t * s - r * .2 * (1 - t), y - r * .6 + r * 1.5 * t * s) for t in [1 - i / 10 for i in range(11)]]
            P(q, c); E(x + dx * r, y - r * .62, r * .2, r * .13, '#4FA24A'); L([(x + dx * r, y - r * .66), (x + dx * r - r * .08, y - r * .95)], '#4FA24A', r * .1)
    elif k == 'tomato':
        c = c or '#E8463F'
        E(x, y + r * .08, r * .86, r * .78, c); E(x - r * .35, y - r * .14, r * .2, r * .13, lt(c, .5)); v.star(x, y - r * .55, r * .5, '#4FA24A', 5, .34, 90)
    elif k == 'corn':
        c = c or '#FFD23F'
        E(x, y, r * .46, r * .95, c)
        for i in range(-4, 5):
            L([(x - r * .42, y + i * r * .19), (x + r * .42, y + i * r * .19)], dk(c, .13), r * .04)
        L([(x, y - r * .9), (x, y + r * .9)], dk(c, .13), r * .04)
        P(_lens(x - r * .36, y + r * .42, r * .7, 62, .42), '#66B34E'); P(_lens(x + r * .36, y + r * .42, r * .7, 118, .42), '#549E44')
    elif k == 'star':
        v.star(x, y, r, c or '#FFD84A')
    elif k == 'spark':
        v.star(x, y, r, c or '#FFFFFF', 4, .28)
    elif k == 'heart':
        c = c or '#F2688A'
        P([(x + r * .058 * 16 * math.sin(t) ** 3, y - r * .058 * (13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t))) for t in np.linspace(0, math.tau, 40)], c)
    elif k == 'noodle':
        c = c or '#E2553F'
        for i in range(4):
            A(x - r * .3 + i * r * .2, y - r * .16, r * .3, 180, 360, '#FFD777', r * .1)
        P([(x - r * .92, y - r * .05), (x + r * .92, y - r * .05), (x + r * .55, y + r * .8), (x - r * .55, y + r * .8)], c)
        L([(x - r * .92, y - r * .05), (x + r * .92, y - r * .05)], lt(c, .4), r * .1); L([(x + r * .1, y - r * .1), (x + r * .72, y - r)], '#8A5A3A', r * .07); L([(x + r * .3, y - r * .1), (x + r * .92, y - r * .92)], '#8A5A3A', r * .07)
    elif k == 'cat':
        c = c or '#F6B26B'
        for s in (-1, 1):
            P([(x + s * r * .82, y - r * .1), (x + s * r * .74, y - r * .95), (x + s * r * .2, y - r * .6)], c); P([(x + s * r * .68, y - r * .34), (x + s * r * .66, y - r * .74), (x + s * r * .38, y - r * .58)], '#FFB9BF')
        E(x, y + r * .06, r * .9, r * .76, c); E(x, y + r * .36, r * .42, r * .3, lt(c, .7))
        for s in (-1, 1):
            E(x + s * r * .38, y, r * .09, r * .13, '#3A2D45'); L([(x + s * r * .5, y + r * .3), (x + s * r * .98, y + r * .22)], dk(c, .3), r * .035); L([(x + s * r * .5, y + r * .4), (x + s * r * .98, y + r * .46)], dk(c, .3), r * .035)
        E(x, y + r * .22, r * .08, r * .055, '#D8727F'); A(x - r * .1, y + r * .28, r * .1, 0, 180, '#3A2D45', r * .04); A(x + r * .1, y + r * .28, r * .1, 0, 180, '#3A2D45', r * .04)
    elif k == 'hamster':
        c = c or '#F3B66C'
        for s in (-1, 1):
            C(x + s * r * .56, y - r * .58, r * .24, dk(c, .1)); C(x + s * r * .56, y - r * .58, r * .13, '#FFC2C2')
        E(x, y, r * .86, r * .78, c); E(x - r * .5, y + r * .26, r * .44, r * .4, '#FFF6E6'); E(x + r * .5, y + r * .26, r * .44, r * .4, '#FFF6E6'); E(x, y + r * .3, r * .4, r * .4, '#FFF6E6')
        for s in (-1, 1):
            C(x + s * r * .34, y - r * .06, r * .1, '#3A2D45'); C(x + s * r * .31, y - r * .1, r * .035, '#FFFFFF'); C(x + s * r * .62, y + r * .22, r * .12, '#FFB3AE')
        E(x, y + r * .08, r * .07, r * .05, '#C96C6C'); v.rect(x - r * .09, y + r * .18, x + r * .09, y + r * .34, '#FFFFFF', r * .03)
        P([(x - r * .66, y - r * .4)] + [(x + r * .66 * math.cos(a), y - r * .4 - r * .56 * math.sin(a)) for a in np.linspace(math.pi, 0, 14)], '#1FA566')
        v.rect(x - r * .8, y - r * .48, x + r * .8, y - r * .32, '#137A4E', r * .08); v.rect(x - r * .16, y - r * .8, x + r * .16, y - r * .54, '#FFFFFF', r * .05)
    elif k == 'flame':
        c = c or '#FF7A3D'
        P([(x, y - r), (x + r * .3, y - r * .4), (x + r * .52, y - r * .5), (x + r * .66, y + r * .2), (x + r * .4, y + r * .78), (x, y + r * .95), (x - r * .4, y + r * .78), (x - r * .66, y + r * .2), (x - r * .36, y - r * .3)], c)
        P([(x, y - r * .1), (x + r * .28, y + r * .36), (x + r * .14, y + r * .74), (x - r * .14, y + r * .74), (x - r * .28, y + r * .36)], '#FFE27A')
    elif k == 'snow':
        c = c or '#8FD4F5'
        for i in range(6):
            a = math.tau * i / 6; dx, dy = math.cos(a), math.sin(a); L([(x, y), (x + dx * r, y + dy * r)], c, r * .13)
            for s in (-1, 1):
                b = a + s * .7; L([(x + dx * r * .58, y + dy * r * .58), (x + dx * r * .58 + math.cos(b) * r * .32, y + dy * r * .58 + math.sin(b) * r * .32)], c, r * .1)
    elif k == 'battery':
        c = c or '#F2A93B'
        for s, q in ((-1, c), (1, '#31334F')):
            v.rect(x + s * r * .45 - r * .34, y - r * .7, x + s * r * .45 + r * .34, y + r * .9, q, r * .1); v.rect(x + s * r * .45 - r * .15, y - r * .9, x + s * r * .45 + r * .15, y - r * .68, '#C9D1E2', r * .04)
            v.rect(x + s * r * .45 - r * .34, y + r * .2, x + s * r * .45 + r * .34, y + r * .5, '#FFFFFF')
        v.text(x - r * .45, y - r * .32, '+', 'black', r * .6, '#FFFFFF'); v.text(x + r * .45, y - r * .32, '+', 'black', r * .6, '#FFD451')
    elif k == 'fan':
        c = c or '#7CC4EE'
        L([(x, y), (x, y + r)], '#FFFFFF', r * .3); C(x, y - r * .2, r * .74, lt(c, .5)); C(x, y - r * .2, r * .64, '#FFFFFF')
        for i in range(3):
            P(_lens(x + r * .3 * math.cos(math.tau * i / 3), y - r * .2 + r * .3 * math.sin(math.tau * i / 3), r * .32, 120 * i, .6), c)
        C(x, y - r * .2, r * .14, dk(c, .2))
    elif k == 'cross':
        c = c or '#E5484D'
        v.rect(x - r * .26, y - r * .8, x + r * .26, y + r * .8, c, r * .06); v.rect(x - r * .8, y - r * .26, x + r * .8, y + r * .26, c, r * .06)
    elif k == 'wifi':
        c = c or '#4A8FDB'
        C(x, y + r * .6, r * .14, c)
        for q in (.45, .8, 1.15):
            A(x, y + r * .6, r * q, 225, 315, c, r * .16)
    elif k == 'bars':
        c = c or '#4A8FDB'
        for i in range(5):
            h = r * (.4 + .32 * i); v.rect(x - r + i * r * .42, y + r * .85 - h, x - r + i * r * .42 + r * .3, y + r * .85, c, r * .06)
    elif k == 'lens':
        c = c or '#2D3B6B'
        C(x, y, r, dk(c, .3)); C(x, y, r * .88, c); C(x, y, r * .68, '#20264A'); C(x, y, r * .52, '#3E63B8'); C(x + r * .06, y + r * .06, r * .34, '#7C5BD0'); C(x, y, r * .18, '#1A1E3C')
        E(x - r * .24, y - r * .26, r * .17, r * .12, '#E8F6FF'); C(x + r * .24, y + r * .26, r * .06, '#BFE3FF')
    elif k == 'bubble':
        c = c or '#FFFFFF'
        for dx, dy, q in ((-.4, .3, .42), (.35, .5, .3), (.15, -.2, .5), (-.45, -.55, .24), (.62, -.62, .18)):
            C(x + dx * r, y + dy * r, q * r, c, .55); C(x + dx * r - q * r * .3, y + dy * r - q * r * .35, q * r * .24, '#FFFFFF')
    elif k == 'milk':
        c = c or '#FFFFFF'
        P([(x - r * .5, y - r * .3), (x - r * .3, y - r * .9), (x + r * .3, y - r * .9), (x + r * .5, y - r * .3)], dk(c, .1)); v.rect(x - r * .5, y - r * .32, x + r * .5, y + r * .95, c); P([(x - r * .5, y + r * .2), (x + r * .5, y - r * .02), (x + r * .5, y + r * .95), (x - r * .5, y + r * .95)], '#7CC4EE')
    elif k == 'strawberry':
        c = c or '#EF4F63'
        P([(x, y + r * .95), (x - r * .62, y + r * .2), (x - r * .72, y - r * .35), (x - r * .36, y - r * .62), (x + r * .36, y - r * .62), (x + r * .72, y - r * .35), (x + r * .62, y + r * .2)], c)
        for dx, dy in ((-.36, -.2), (.02, -.28), (.38, -.18), (-.2, .14), (.2, .16), (0, .5)):
            E(x + dx * r, y + dy * r, r * .05, r * .08, '#FFE6A0')
        v.star(x, y - r * .62, r * .55, '#4FA24A', 5, .36, 90)
    elif k == 'cookie':
        c = c or '#DDA15E'
        C(x, y, r * .92, dk(c, .14)); C(x, y - r * .05, r * .86, c)
        for dx, dy in ((-.4, -.3), (.2, -.5), (.5, 0), (-.1, .05), (-.5, .3), (.15, .5)):
            C(x + dx * r, y + dy * r, r * .13, '#5F3929')
    elif k == 'choco':
        c = c or '#6B3E2B'
        v.rect(x - r * .8, y - r * .9, x + r * .8, y + r * .9, dk(c, .2), r * .06)
        for i in range(3):
            for j in range(4):
                v.rect(x - r * .74 + i * r * .5, y - r * .84 + j * r * .43, x - r * .74 + i * r * .5 + r * .46, y - r * .84 + j * r * .43 + r * .38, c, r * .04); L([(x - r * .68 + i * r * .5, y - r * .76 + j * r * .43), (x - r * .4 + i * r * .5, y - r * .76 + j * r * .43)], lt(c, .3), r * .04)
    elif k == 'nut':
        c = c or '#C98B4B'
        E(x, y + r * .22, r * .56, r * .7, c); E(x - r * .18, y + r * .05, r * .1, r * .26, lt(c, .4)); P([(x + r * .74 * math.cos(a), y - r * .2 - r * .5 * math.sin(a)) for a in np.linspace(math.pi, 0, 16)], dk(c, .35)); L([(x, y - r * .66), (x + r * .05, y - r * .95)], dk(c, .35), r * .12)
    elif k == 'fish':
        c = c or '#FF9E7A'
        P(_lens(x - r * .15, y, r * .8, 0, .62), c); P([(x + r * .5, y), (x + r, y - r * .5), (x + r * .86, y), (x + r, y + r * .5)], c); C(x - r * .6, y - r * .1, r * .07, '#33265C')
        for q in (-.2, .05, .3):
            A(x + q * r, y, r * .26, 110, 250, lt(c, .5), r * .05)
    elif k == 'cloud':
        c = c or '#FFFFFF'
        for dx, dy, q in ((-.5, .2, .4), (0, -.05, .55), (.5, .18, .42)):
            C(x + dx * r, y + dy * r, q * r, c)
        v.rect(x - r * .8, y + r * .2, x + r * .82, y + r * .6, c, r * .2)
    elif k == 'sakura':
        c = c or '#F6B3C8'
        for i in range(5):
            a = math.radians(-90 + 72 * i); px, py = x + r * .5 * math.cos(a), y + r * .5 * math.sin(a)
            v.rell(px, py, r * .5, r * .36, -90 + 72 * i, c); L([(x, y), (x + r * .42 * math.cos(a), y + r * .42 * math.sin(a))], dk(c, .18), r * .05)
            q = a; P([(x + r * 1.05 * math.cos(q), y + r * 1.05 * math.sin(q)), (x + r * .84 * math.cos(q - .13), y + r * .84 * math.sin(q - .13)), (x + r * .84 * math.cos(q + .13), y + r * .84 * math.sin(q + .13))], bg) if bg else None
        C(x, y, r * .12, '#FFE28A')
    elif k == 'crown':
        c = c or '#FFC93C'
        P([(x - r * .85, y + r * .6), (x - r * .95, y - r * .4), (x - r * .45, y + r * .05), (x, y - r * .7), (x + r * .45, y + r * .05), (x + r * .95, y - r * .4), (x + r * .85, y + r * .6)], c)
        for dx, dy in ((-.95, -.44), (0, -.76), (.95, -.44)):
            C(x + dx * r, y + dy * r, r * .12, '#FF6F6A')
    elif k == 'gear':
        c = c or '#8C93AA'
        for i in range(8):
            a = math.tau * i / 8; L([(x, y), (x + r * .92 * math.cos(a), y + r * .92 * math.sin(a))], c, r * .3, caps=False)
        C(x, y, r * .7, c); C(x, y, r * .3, bg)
    elif k == 'gem':
        c = c or '#A06BE0'
        P([(x, y - r), (x + r * .62, y - r * .3), (x, y + r), (x - r * .62, y - r * .3)], c); P([(x, y - r), (x + r * .2, y - r * .22), (x, y + r), (x - r * .2, y - r * .22)], lt(c, .5)); P([(x - r * .62, y - r * .3), (x, y - r), (x - r * .2, y - r * .22)], lt(c, .3)); P([(x + r * .2, y - r * .22), (x + r * .62, y - r * .3), (x, y + r)], dk(c, .2))
    elif k == 'bowl':
        c = c or '#E5604D'
        P([(x + r * .9 * math.cos(a), y - r * .05 + r * .8 * math.sin(a)) for a in np.linspace(0, math.pi, 20)], c); v.rect(x - r * .32, y + r * .68, x + r * .32, y + r * .86, dk(c, .15), r * .04)
        E(x, y - r * .1, r * .84, r * .36, '#FFFFFF'); E(x, y - r * .26, r * .56, r * .34, '#FFFFFF'); L([(x - r * .92, y - r * .05), (x + r * .92, y - r * .05)], lt(c, .3), r * .09)
        for dx in (-.35, 0, .35):
            L([(x + dx * r, y - r * .6), (x + dx * r + r * .08, y - r * .76), (x + dx * r - r * .02, y - r * .95)], '#D9E2F2', r * .07)
    elif k == 'pot':
        c = c or '#F0772F'
        v.rect(x - r * .74, y - r * .2, x + r * .74, y + r * .75, c, r * .16); L([(x - r, y + r * .05), (x - r * .74, y + r * .05)], dk(c, .25), r * .14); L([(x + r, y + r * .05), (x + r * .74, y + r * .05)], dk(c, .25), r * .14)
        P([(x + r * .8 * math.cos(a), y - r * .24 - r * .4 * math.sin(a)) for a in np.linspace(math.pi, 0, 16)], lt(c, .25)); C(x, y - r * .7, r * .12, dk(c, .3)); v.rect(x - r * .5, y, x - r * .36, y + r * .5, lt(c, .5), r * .06)
    elif k == 'spoon':
        c = c or '#D9A86A'
        L([(x + r * .1, y + r * .1), (x + r * .72, y + r * .85)], c, r * .24); v.rell(x - r * .28, y - r * .36, r * .64, r * .48, 50, c); v.rell(x - r * .32, y - r * .4, r * .42, r * .28, 50, lt(c, .3))
    elif k == 'knife':
        P([(x - r * .9, y - r * .3), (x + r * .3, y - r * .36), (x + r * .3, y + r * .18), (x - r * .5, y + r * .16)], '#DCE4F0'); v.rect(x + r * .3, y - r * .3, x + r * .98, y + r * .1, '#754B38', r * .08)
    elif k == 'book':
        c = c or '#8E3B46'
        P([(x, y - r * .5), (x - r * .95, y - r * .7), (x - r * .95, y + r * .5), (x, y + r * .74), (x + r * .95, y + r * .5), (x + r * .95, y - r * .7)], c); P([(x, y - r * .5), (x - r * .84, y - r * .72), (x - r * .84, y + r * .36), (x, y + r * .6)], '#FFFBEF'); P([(x, y - r * .5), (x + r * .84, y - r * .72), (x + r * .84, y + r * .36), (x, y + r * .6)], '#F1E8D2')
        for i in range(4):
            L([(x - r * .7, y - r * .46 + i * r * .2), (x - r * .14, y - r * .32 + i * r * .2)], '#C9BBA0', r * .045); L([(x + r * .14, y - r * .32 + i * r * .2), (x + r * .7, y - r * .46 + i * r * .2)], '#C9BBA0', r * .045)
    elif k == 'cup':
        c = c or '#FFFFFF'
        P([(x - r * .55, y - r * .4), (x + r * .55, y - r * .4), (x + r * .42, y + r * .85), (x - r * .42, y + r * .85)], c); v.rect(x - r * .62, y - r * .62, x + r * .62, y - r * .38, dk(c, .3), r * .08); P([(x - r * .52, y - r * .08), (x + r * .52, y - r * .08), (x + r * .46, y + r * .46), (x - r * .46, y + r * .46)], '#1FA566')
    elif k == 'onigiri':
        P([(x + r * .95 * math.cos(math.radians(a)) * (1 if 1 else 1), y + r * .12 + r * .95 * math.sin(math.radians(a))) for a in (-104, -90, -76, 16, 30, 44, 136, 150, 164)], '#FFFFFF'); v.rect(x - r * .32, y + r * .06, x + r * .32, y + r * .62, '#2A3D35')
    elif k == 'egg':
        E(x, y, r * .8, r * .72, '#FFFFFF'); C(x + r * .05, y + r * .02, r * .34, c or '#FFB836'); C(x - r * .06, y - r * .1, r * .08, '#FFFFFF')
    elif k == 'rocket':
        c = c or '#FFFFFF'
        P([(x, y - r), (x + r * .36, y - r * .3), (x + r * .32, y + r * .5), (x - r * .32, y + r * .5), (x - r * .36, y - r * .3)], c); C(x, y - r * .18, r * .17, '#4A8FDB'); P([(x - r * .34, y + r * .1), (x - r * .7, y + r * .7), (x - r * .3, y + r * .5)], '#E54B50'); P([(x + r * .34, y + r * .1), (x + r * .7, y + r * .7), (x + r * .3, y + r * .5)], '#E54B50'); P([(x - r * .2, y + r * .54), (x, y + r), (x + r * .2, y + r * .54)], '#FFB836')
    elif k == 'key':
        c = c or '#F2B441'
        C(x - r * .4, y - r * .3, r * .42, c); C(x - r * .4, y - r * .3, r * .18, bg); L([(x - r * .1, y), (x + r * .75, y + r * .75)], c, r * .2); L([(x + r * .5, y + r * .5), (x + r * .74, y + r * .28)], c, r * .16)
    elif k == 'mug':
        c = c or '#7F9BBF'
        A(x + r * .5, y + r * .1, r * .32, -90, 90, dk(c, .1), r * .14); v.rect(x - r * .7, y - r * .5, x + r * .5, y + r * .8, c, r * .14); E(x - r * .1, y - r * .5, r * .6, r * .16, '#5F3929')
    else:
        raise KeyError(k)


# ---------------------------------------------------------------- 包装模板
def pack(v, s):
    """s: n 品名, en 英文, sub 小字, bg/ac/fg 颜色, ic 图标, t 模板, f 字体"""
    w, h = v.w, v.h
    bg, ac, fg = s['bg'], s.get('ac', '#FFFFFF'), s.get('fg', '#FFFFFF')
    f, t, n = s.get('f', 'black'), s.get('t', 'burst'), s['n']
    en, sub, ic, icc = s.get('en', ''), s.get('sub', ''), s.get('ic'), s.get('icc')
    ns = h * s.get('ns', .17)
    st = max(1.2, w * .016)
    dark = dk(bg, .55) if lum(bg) > .35 else dk(bg, .4)
    v.fill(bg)
    if t == 'burst':
        cx, cy = w * .5, h * .60
        for i in range(12):
            a0, a1 = math.tau * i / 12, math.tau * (i + .5) / 12
            v.poly([(cx, cy), (cx + 2 * h * math.cos(a0), cy + 2 * h * math.sin(a0)), (cx + 2 * h * math.cos(a1), cy + 2 * h * math.sin(a1))], lt(bg, .17))
        v.circ(cx, cy, min(w, h) * .35, lt(bg, .55)); v.circ(cx, cy, min(w, h) * .31, lt(bg, .8))
        icon(v, ic, cx, cy, min(w, h) * .25, icc, lt(bg, .8))
        v.text(w / 2, h * .19, n, f, ns, fg, st=st, sc=dark, maxw=w * .92)
        v.rect(0, h * .865, w, h, ac); v.text(w / 2, h * .93, sub or en, 'sans', h * .066, dk(ac, .7) if lum(ac) > .5 else '#FFFFFF', maxw=w * .9)
    elif t == 'band':
        v.rect(0, 0, w, h * .09, ac); v.rect(0, h * .91, w, h, ac)
        v.poly([(0, h * .36), (w, h * .24), (w, h * .60), (0, h * .72)], ac)
        icon(v, ic, w * .74, h * .21 if h > w * .9 else h * .24, min(w, h) * .15, icc, bg)
        v.text(w * .5, h * .485, n, f, ns * 1.05, fg, st=st, sc=dk(ac, .5), maxw=w * .92)
        if en:
            v.text(w * .06, h * .2, en, 'black', h * .075, dk(ac, .15) if lum(bg) > .6 else lt(ac, .2), 'lm', maxw=w * .5)
        v.text(w * .5, h * .81, sub, 'sans', h * .07, dk(ac, .3) if lum(bg) > .6 else '#FFFFFF', maxw=w * .88)
    elif t == 'circle':
        v.circ(w / 2, h * .42, min(w, h) * .42, ac); v.circ(w / 2, h * .42, min(w, h) * .36, lt(ac, .5))
        icon(v, ic, w / 2, h * .40, min(w, h) * .27, icc, lt(ac, .5))
        v.rect(w * .05, h * .68, w * .95, h * .885, '#FFFFFF', h * .03); v.text(w / 2, h * .782, n, f, ns * .92, s.get('nc', dark), maxw=w * .84)
        v.text(w / 2, h * .94, sub or en, 'sans', h * .062, fg, maxw=w * .9)
    elif t == 'split':
        pts = [(0, h * .56)] + [(w * i / 20, h * (.56 + .035 * math.sin(i / 20 * math.tau * 1.5))) for i in range(21)] + [(w, h), (0, h)]
        v.poly(pts, ac); v.text(w / 2, h * .2, n, f, ns * 1.08, fg, st=st, sc=dark, maxw=w * .9)
        v.text(w / 2, h * .37, en, 'black', h * .07, lt(bg, .5) if lum(bg) < .7 else dark, maxw=w * .86)
        icon(v, ic, w * .5, h * .68, min(w, h) * .27, icc, ac); v.text(w / 2, h * .95, sub, 'sans', h * .058, dk(ac, .6) if lum(ac) > .5 else '#FFFFFF', maxw=w * .9)
    elif t == 'type':
        v.rect(w * .58, 0, w, h, ac); icon(v, ic, w * .79, h * .26, w * .17, icc, ac)
        v.vtext(w * .30, h * .06, n, f, min(w * .42, ns * 1.35), fg, h * .94, 1.06)
        v.text(w * .79, h * .55, en, 'black', h * .06, dk(ac, .6) if lum(ac) > .5 else '#FFFFFF', maxw=w * .36); v.text(w * .79, h * .86, sub, 'sans', h * .055, dk(ac, .6) if lum(ac) > .5 else '#FFFFFF', maxw=w * .36)
    elif t == 'stripe':
        for i in range(0, 9, 2):
            v.rect(w * i / 9, 0, w * (i + 1) / 9, h, ac)
        v.rect(w * .1, h * .1, w * .9, h * .9, lt(bg, .9), h * .05, line=dark, lw=st)
        icon(v, ic, w / 2, h * .34, min(w, h) * .19, icc, lt(bg, .9)); v.text(w / 2, h * .63, n, f, ns * .95, s.get('nc', dark), maxw=w * .72); v.text(w / 2, h * .79, sub or en, 'sans', h * .065, mix(dark, bg, .3), maxw=w * .7)
    elif t == 'plain':
        v.rect(0, h * .72, w, h, ac); icon(v, ic, w * .5, h * .5, min(w, h) * .2, icc, bg)
        v.text(w / 2, h * .22, n, f, ns, s.get('nc', fg), maxw=w * .88); v.text(w / 2, h * .86, sub or en, 'sans', h * .075, dk(ac, .6) if lum(ac) > .5 else '#FFFFFF', maxw=w * .88)
    if s.get('tag'):
        v.circ(w * .84, h * .8, w * .13, '#FFE14A'); v.text(w * .84, h * .8, s['tag'], 'black', w * .11, '#D8323C', maxw=w * .22)


def art(v, fn):
    """小封装：允许用 lambda 直接画。"""
    fn(v)


# ---------------------------------------------------------------- 可平铺贴图
def _wave(w, y0, amp, k1, k2, ph, n=64):
    return [(w * i / n, y0 + amp * (math.sin(math.tau * k1 * i / n + ph) + .5 * math.sin(math.tau * k2 * i / n + ph * 2.3))) for i in range(n + 1)]


def tile_wood(path, base='#D8B48A', w=1024, h=512, seed=3, strokes=70, contrast=1.):
    """只有木纹、没有板缝，U 方向顺纹；左右上下都能接。"""
    rng = np.random.RandomState(seed)
    v = Cv(w, h, base)
    for i in range(strokes):
        y0, amp, ph = rng.uniform(0, h), rng.uniform(1, 7), rng.uniform(0, 6)
        c = dk(base, .16 * contrast) if rng.rand() < .55 else lt(base, .22 * contrast)
        wd, a = rng.uniform(1.2, 5.5), rng.uniform(.25, .6)
        for o in (-h, 0, h):
            if -20 < y0 + o < h + 20:
                v.line(_wave(w, y0 + o, amp, rng.randint(1, 3) if o == 0 else 1, 3, ph), c, wd, a, caps=False)
    for _ in range(3):
        kx, ky = rng.uniform(.15, .85) * w, rng.uniform(.2, .8) * h
        for q in (26, 19, 12, 6):
            v.ell(kx, ky, q * 1.9, q * .8, None, line=dk(base, .2 * contrast), lw=1.4)
    save_png(v.done(base).convert('RGB'), path)


def tile_planks(path, base, w=1024, h=1024, rows=8, seed=5, spread=.16, gap='#000000', joint=2):
    """木地板条：每条板颜色略有不同，板缝用深色细线，接头错开。"""
    rng = np.random.RandomState(seed)
    v = Cv(w, h, base)
    rh = h / rows
    for r in range(rows):
        cuts = sorted((rng.uniform(0, 1) + i / joint) % 1 for i in range(joint))
        for i in range(joint):
            a, b = cuts[i], cuts[(i + 1) % joint]
            t = rng.uniform(-spread, spread)
            c = lt(base, t) if t > 0 else dk(base, -t)
            segs = [(a, b)] if b > a else [(a, 1), (0, b)]
            for s0, s1 in segs:
                v.rect(s0 * w, r * rh, s1 * w, (r + 1) * rh, c)
            for k in range(5):
                y = (r + rng.uniform(.12, .88)) * rh
                cc = dk(c, .10) if k % 2 else lt(c, .14)
                pts = _wave(w, y, rng.uniform(.4, 1.6), 1, 2, rng.uniform(0, 6))
                for s0, s1 in segs:
                    q = [p for p in pts if s0 * w + 6 < p[0] < s1 * w - 6]
                    if len(q) > 1:
                        v.line(q, cc, rng.uniform(1, 2.6), .6, caps=False)
            v.line([(a * w, r * rh), (a * w, (r + 1) * rh)], gap, 2, .9, caps=False)
        v.line([(0, r * rh), (w, r * rh)], gap, 2.4, .9, caps=False)
        v.line([(0, r * rh + 2.6), (w, r * rh + 2.6)], lt(base, .35), 1.4, .45, caps=False)
    v.line([(0, h), (w, h)], gap, 2.4, .9, caps=False)
    save_png(v.done(base).convert('RGB'), path)


def tile_squares(path, colors, n=2, size=512, grout='#D5D9E4', gw=2.5, gloss=0., pattern=None, seed=1, r=0):
    """方砖：pattern(i, j) 给颜色下标；gloss 画两道斜的亮带当抛光反光。"""
    rng = np.random.RandomState(seed)
    v = Cv(size, size, grout)
    s = size / n
    for i in range(n):
        for j in range(n):
            c = colors[pattern(i, j) if pattern else rng.randint(len(colors))]
            v.rect(i * s + gw / 2, j * s + gw / 2, (i + 1) * s - gw / 2, (j + 1) * s - gw / 2, c, r)
            if gloss:
                x, y = i * s + gw, j * s + gw
                q = s - 2 * gw
                v.poly([(x + q * .10, y + q), (x + q * .62, y), (x + q * .74, y), (x + q * .22, y + q)], '#FFFFFF', gloss)
                v.poly([(x + q * .30, y + q), (x + q * .82, y), (x + q * .86, y), (x + q * .34, y + q)], '#FFFFFF', gloss)
    save_png(v.done(grout).convert('RGB'), path)


def sky_board(path, top='#7FC1F0', mid='#CDE9FB', low='#FFF1E2', w=1024, h=512, blocks='#DCEBF7', trees='#CDE8CF', seed=2, pink=True):
    """窗外的明亮渐变背景板：天空、云和很淡的商店街剪影。"""
    rng = np.random.RandomState(seed)
    v = Cv(w, h)
    v.grad(0, 0, w, h, [(0, top), (.5, mid), (.78, low), (1, low)])
    for cx, cy, r in ((160, 120, 46), (240, 140, 60), (330, 128, 40), (640, 80, 38), (720, 96, 54), (800, 90, 36), (930, 170, 40)):
        icon(v, 'cloud', cx, cy, r * 1.3, '#FFFFFF')
    x = 0
    while x < w:
        bw, bh = rng.randint(60, 130), rng.randint(90, 200)
        c = mix(blocks, ['#F6D9E2', '#CFE0F6', '#FCEBD3'][rng.randint(3)], .55)
        v.rect(x, h - bh, x + bw, h, c)
        v.rect(x, h - bh, x + bw, h - bh + 8, lt(c, .5))
        for wy in range(int(h - bh + 22), h - 50, 30):
            for wx in range(int(x + 12), int(x + bw - 18), 24):
                v.rect(wx, wy, wx + 13, wy + 16, lt(c, .6), 2)
        v.rect(x + 6, h - 40, x + bw - 6, h - 28, mix(c, ['#F6A9BE', '#9CC8EE', '#FFD48A'][rng.randint(3)], .6), 3)
        x += bw + rng.randint(-6, 16)
    for _ in range(9):
        tx = rng.randint(0, w)
        q = rng.randint(24, 40)
        c = '#F9D3DF' if pink else trees
        for dx, dy, k in ((-.7, .2, .7), (.7, .25, .66), (0, -.2, 1)):
            v.circ(tx + dx * q, h - 74 + dy * q, q * k, c)
        v.rect(tx - 3, h - 60, tx + 3, h, '#CDB7B4')
    v.rect(0, h - 12, w, h, '#F3EEF0')
    save_png(v.done('#FFFFFF').convert('RGB'), path)
