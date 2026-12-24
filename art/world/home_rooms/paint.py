"""画贴图的工具：画布、调色板、图集排布、无缝表面、云和树、城市远景。全部用代码画，不用外部图片。"""
import json
import math
import random
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

from geo import fbm, noise2, seed_of

BASE = Path(__file__).resolve().parent
NOTO = '/usr/share/fonts/opentype/noto/'
FONTS = {'r': (NOTO + 'NotoSansCJK-Regular.ttc', 2), 'b': (NOTO + 'NotoSansCJK-Bold.ttc', 2),
         'm': (NOTO + 'NotoSansCJK-Bold.ttc', 7), 's': (NOTO + 'NotoSerifCJK-Bold.ttc', 2),
         'k': (str(BASE / 'fonts/HomeRoomsPop.ttf'), 0), 'h': (str(BASE / 'fonts/HomeRoomsPen.ttf'), 0),
         'w': (str(BASE / 'fonts/HomeRoomsBrush.ttf'), 0)}
USED = {k: set() for k in FONTS}  # 每款字体用到的字，做子集用

# ------------------------------------------------------------ 调色板：名字 -> 颜色。每色一列渐变加一列棱边色

PAL = dict(
    white='#FAF8F4', paper='#F4EFE4', cream='#F6EBD8', ivory='#EFE3CC', sand='#DCC9A8', latte='#C9AA84', tan='#B58A62',
    wood='#A9784F', brown='#7E5640', choco='#5B3D32', bark='#6E5648', black='#2E3140', ink='#3A3F55', iron='#4B5268',
    steel='#8C97AC', silver='#C3CBD8', chrome='#DDE4EC', fog='#E6EBF1', cloud='#EEF2F6', stone='#C8C6C4', cement='#B4B6BC',
    asphalt='#8A90A0', navy='#33456F', deep='#26345A', denim='#4F6C9E', blue='#5B8FD0', sky='#9CC8EE', ice='#CFE6F7',
    teal='#3F9AA6', mint='#A9DCC8', green='#3FBF7F', sage='#8DB79A', leaf='#5FAE62', leaf2='#7FC46B', leaf3='#3F8C5A',
    moss='#557F56', lime='#B9DB72', pink='#F6C6D6', rose='#EE92AE', coral='#F08A78', red='#DB5452', wine='#A2424F',
    orange='#F3A052', amber='#F7C25B', yellow='#FBDD78', mustard='#DDAA45', purple='#8C7CC4', lilac='#CBBDEB',
    skin='#F6D3BC', terra='#C97B5A', brick='#C06A55', roofnavy='#4C5F86', roofgreen='#7C9C8E', roofgrey='#7F8AA0',
    wallcream='#FBF0DD', wallblue='#E3EBF2', wallpink='#F8E2DA', wallgreen='#DDE9DF', wallgrey='#E4E2E0',
    soil='#6B4E40', rubber='#3B3F4B', graph='#565D70', gum='#D9A27E', card='#CFA06C', card2='#DDB483', tape='#E8D3A2',
    linen='#E9E3D6', ash='#A7ADB9', dusk='#6C6F9C', cable='#F1F1EE', cabled='#3C4152', foam='#D7EEF3', glassy='#B8DCEC',
    curry='#D98F3A', rice='#FFFDF6', nori='#2F4238', egg='#FFD766', soy='#6A3A2A', straw='#E6CC93', bamboo='#C5B06B',
    sakura='#FBD9E3', sakura2='#F3B4C8', sakura3='#E393AE', trunk='#7A5C55', sun='#FFF1C4', bulb='#FFF6DC',
    seat='#5C86C2', seat2='#74A1D6', pole='#D5DCE6', poleY='#F2C14E', trimblue='#7EA7D8', panel='#F2F3F2', panel2='#E1E6EC',
    doorin='#DDE6EF', kick='#A8B2C4', duct='#D8D9DB', gasket='#4A5062', mat='#7D8CA6', mat2='#96A6BE', plum='#76557E',
    peach='#FBD3B8', butter='#FFF0C2', aqua='#7FD0D6', slate='#6A7790', shirt='#F4F7FC', tie='#8FBCE6', cardi='#5C6170',
    trouser='#39456A', whale='#4F7FC0', whale2='#E4F1FB', plush='#6FA3DC', tongue='#F2A0A8', key='#D9DEE8', brass='#D8B25C',
    zinc='#A4ACBA', shade1='#9FA6C0', floorgap='#8D6A4C', lens='#2B3042', lensring='#3FBF7F', knob='#8A93A6', oakpal='#D8B58C',
    walpal='#93694C', gapdark='#4C4A5C', hole='#363848', cushion='#F2B9CB', stripe='#E9EEF6', grass='#8CC277', road='#A9AFBC',
    walk='#D9D7D2', hedge='#5E9A63', tatami='#C9CB94', dough='#F7E1B9', pepper='#E8574B', cork='#CFA57B')
PNAMES = list(PAL)
PW, PH, PROWS = 16, 64, 2  # 每格 16×64：左半是渐变，右半是棱边色
PBAND = PH * PROWS         # 图集最下面一条


def rgba(c, a=None):
    if isinstance(c, (tuple, list)):
        c = tuple(int(round(x)) for x in c)
        return c if len(c) == 4 else c + (255 if a is None else a,)
    if c in PAL:
        c = PAL[c]
    c = c.lstrip('#')
    v = tuple(int(c[i:i + 2], 16) for i in range(0, len(c), 2))
    if len(v) == 3:
        v += (255 if a is None else a,)
    return v


def mix(a, b, t):
    a, b = rgba(a), rgba(b)
    return tuple(a[i] + (b[i] - a[i]) * t for i in range(4))


def hexs(c):
    return '#%02X%02X%02X' % tuple(int(round(x)) for x in rgba(c)[:3])


def tone(c, l=1.0, s=1.0):
    """调明暗和饱和"""
    r, g, b, a = rgba(c)
    m = (r * .3 + g * .59 + b * .11)
    return tuple(max(0, min(255, (m + (x - m) * s) * l)) for x in (r, g, b)) + (a,)


def pal_uv(name, t, edge):
    """调色板里的 UV：t 0..1 是下到上"""
    i = PNAMES.index(name)
    col, row = i % (2048 // PW), i // (2048 // PW)
    x = col * PW + (12 if edge else 4)
    y0 = 2048 - PBAND + row * PH
    y = y0 + PH - 6 - t * (PH - 12)
    return x / 2048, 1 - y / 2048


def draw_palette(im):
    a = np.array(im)
    for i, n in enumerate(PNAMES):
        col, row = i % (2048 // PW), i // (2048 // PW)
        x, y0 = col * PW, 2048 - PBAND + row * PH
        c = np.array(rgba(n)[:3], float)
        lum = c @ (.3, .59, .11)
        dark = np.clip((lum + (c - lum) * 1.10) * 0.90 + np.array([-2, -3, 3]), 0, 255)
        lite = np.clip(c * 1.035 + np.array([4, 3, 0]), 0, 255)
        k = min(1.0, max(.35, lum / 170))
        edge = np.clip(c + (255 - c) * (.10 + .20 * k) + np.array([3, 2, -1]), 0, 255)
        for y in range(PH):
            t = 1 - np.clip((y - 6) / (PH - 12), 0, 1)
            v = dark + (c - dark) * min(1, t * 2) if t < .5 else c + (lite - c) * (t * 2 - 1)
            a[y0 + y, x:x + 8, :3] = np.round(v)
            a[y0 + y, x + 8:x + 16, :3] = np.round(edge * (.94 + .06 * t))
    return Image.fromarray(a, im.mode)


# ------------------------------------------------------------ 图集排布

def pack(items, W=2048, H=2048 - PBAND, pad=6):
    """按高度排成一行行，矮的先填前面行的空位。返回 名字 -> (x, y, w, h) 像素"""
    out, rows, y = {}, [], pad
    for n, w, h in sorted(((i[0], i[1], i[2]) for i in items), key=lambda t: (-t[2], -t[1], t[0])):
        for r in rows:
            if r[1] + w + pad <= W:
                break
        else:
            r = [y, pad]
            rows.append(r)
            y += h + pad
            assert y <= H, ('图集放不下', n, y, H)
        out[n] = (r[1], r[0], w, h)
        r[1] += w + pad
    return out


def uv_of(rc, W=2048, H=2048, inset=1.0):
    x, y, w, h = rc
    return ((x + inset) / W, 1 - (y + h - inset) / H, (x + w - inset) / W, 1 - (y + inset) / H)


def bleed(im, rects, pad=3):
    """每块四周往外抹几个像素，缩小时不露缝"""
    a = np.array(im)
    H, W = a.shape[:2]
    for x, y, w, h in rects:
        for p in range(1, pad + 1):
            if x - p >= 0: a[y:y + h, x - p] = a[y:y + h, x]
            if x + w - 1 + p < W: a[y:y + h, x + w - 1 + p] = a[y:y + h, x + w - 1]
        x0, x1 = max(0, x - pad), min(W, x + w + pad)
        for p in range(1, pad + 1):
            if y - p >= 0: a[y - p, x0:x1] = a[y, x0:x1]
            if y + h - 1 + p < H: a[y + h - 1 + p, x0:x1] = a[y + h - 1, x0:x1]
    return Image.fromarray(a, im.mode)


# ------------------------------------------------------------ 画布

@lru_cache(None)
def font(name, size):
    p, i = FONTS[name]
    if not Path(p).exists():
        p, i = FONTS['b']
    return ImageFont.truetype(p, size, index=i)


class Cv:
    """画布：坐标用成品像素，内部放大 S 倍画，最后缩回去抗锯齿"""

    def __init__(s, w, h, bg='#FFFFFF', S=3):
        s.w, s.h, s.S = w, h, S
        s.im = Image.new('RGBA', (w * S, h * S), rgba(bg))
        s.d = ImageDraw.Draw(s.im)

    def _do(s, fill, fn):
        c = rgba(fill)
        if c[3] == 255:
            fn(s.d, c)
        else:
            lay = Image.new('RGBA', s.im.size, c[:3] + (0,))
            fn(ImageDraw.Draw(lay), c)
            s.im.alpha_composite(lay)
        return s

    def rect(s, x0, y0, x1, y1, fill, r=0):
        k = s.S
        b = [min(x0, x1) * k, min(y0, y1) * k, max(x0, x1) * k - 1, max(y0, y1) * k - 1]
        if b[2] < b[0] or b[3] < b[1]:
            return s
        return s._do(fill, lambda d, c: d.rounded_rectangle(b, r * k, fill=c) if r else d.rectangle(b, fill=c))

    def frame(s, x0, y0, x1, y1, col, w=1, r=0):
        k = s.S
        return s._do(col, lambda d, c: d.rounded_rectangle([x0 * k, y0 * k, x1 * k - 1, y1 * k - 1], r * k, outline=c, width=max(1, int(w * k))))

    def poly(s, pts, fill):
        k = s.S
        return s._do(fill, lambda d, c: d.polygon([(x * k, y * k) for x, y in pts], fill=c))

    def line(s, pts, fill, w=1):
        k = s.S
        p = [(x * k, y * k) for x, y in pts]

        def f(d, c):
            d.line(p, fill=c, width=max(1, int(round(w * k))), joint='curve')
            if w * k > 3:
                r = w * k / 2
                for x, y in (p[0], p[-1]):
                    d.ellipse([x - r, y - r, x + r, y + r], fill=c)
        return s._do(fill, f)

    def circ(s, x, y, r, fill, ry=None):
        k = s.S
        ry = r if ry is None else ry
        return s._do(fill, lambda d, c: d.ellipse([(x - r) * k, (y - ry) * k, (x + r) * k, (y + ry) * k], fill=c))

    def ring(s, x, y, r, col, w=1, ry=None, a0=0, a1=360):
        k = s.S
        ry = r if ry is None else ry
        return s._do(col, lambda d, c: d.arc([(x - r) * k, (y - ry) * k, (x + r) * k, (y + ry) * k], a0, a1, fill=c, width=max(1, int(w * k))))

    def pie(s, x, y, r, a0, a1, fill):
        k = s.S
        return s._do(fill, lambda d, c: d.pieslice([(x - r) * k, (y - r) * k, (x + r) * k, (y + r) * k], a0, a1, fill=c))

    def grad(s, x0, y0, x1, y1, stops, horiz=False):
        """渐变填充。stops=[(位置0..1, 颜色)...]"""
        k = s.S
        w, h = int(round((x1 - x0) * k)), int(round((y1 - y0) * k))
        t = np.linspace(0, 1, w if horiz else h)
        ps = [p for p, _ in stops]
        cs = np.array([rgba(c) for _, c in stops], float)
        a = np.stack([np.interp(t, ps, cs[:, i]) for i in range(4)], -1)
        a = np.broadcast_to(a[None, :, :] if horiz else a[:, None, :], (h, w, 4)).round().astype(np.uint8)
        s.im.alpha_composite(Image.fromarray(a, 'RGBA'), (int(x0 * k), int(y0 * k)))
        return s

    def glow(s, x, y, r, col, a=200, p=2.0):
        k = s.S
        R = int(r * k)
        g = np.hypot(*np.mgrid[-R:R + 1, -R:R + 1]) / max(R, 1)
        al = (np.clip(1 - g, 0, 1) ** p * a).astype(np.uint8)
        c = rgba(col)
        im = np.dstack([np.full_like(al, c[0]), np.full_like(al, c[1]), np.full_like(al, c[2]), al])
        lay = Image.new('RGBA', s.im.size, (0, 0, 0, 0))
        lay.paste(Image.fromarray(im, 'RGBA'), (int(x * k) - R, int(y * k) - R))
        s.im.alpha_composite(lay)
        return s

    def text(s, x, y, t, size, fill='ink', f='b', an='mm', sp=0.0, st=0, sc='#FFFFFF', vert=False, ang=0, lh=1.35):
        """写字：f 字体，an 锚点，sp 字距，st 描边，vert 竖排，ang 斜放，\\n 换行"""
        USED[f].update(t)
        k = s.S
        ft = font(f, max(4, int(round(size * k))))
        kw = dict(font=ft, stroke_width=int(st * k), stroke_fill=rgba(sc)) if st else dict(font=ft)
        if ang:
            L = int(size * k * (len(t) + 2) * 1.2)
            lay = Image.new('RGBA', (L, L), (0, 0, 0, 0))
            ImageDraw.Draw(lay).text((L / 2, L / 2), t, fill=rgba(fill), anchor='mm', align='center', **kw)
            lay = lay.rotate(ang, Image.BICUBIC)
            big = Image.new('RGBA', s.im.size, (0, 0, 0, 0))
            big.paste(lay, (int(x * k - L / 2), int(y * k - L / 2)))
            s.im.alpha_composite(big)
            return s
        rows = t.split('\n')
        for j, row in enumerate(rows):
            yy = y + (j - (len(rows) - 1) / 2 * (an[1] == 'm')) * size * lh
            if vert:
                for i, ch in enumerate(row):
                    s.d.text((x * k, (y + i * size * (1 + sp)) * k), ch, fill=rgba(fill), anchor='mm', **kw)
            elif sp:
                ws = [ft.getlength(ch) / k for ch in row]
                tot = sum(ws) + sp * size * (len(row) - 1)
                cx = x - {'l': 0, 'm': tot / 2, 'r': tot}[an[0]]
                for ch, wd in zip(row, ws):
                    s.d.text((cx * k, yy * k), ch, fill=rgba(fill), anchor='l' + an[1], **kw)
                    cx += wd + sp * size
            else:
                s.d.text((x * k, yy * k), row, fill=rgba(fill), anchor=an, **kw)
        return s

    def width(s, t, size, f='b'):
        return font(f, max(4, int(round(size * s.S)))).getlength(t) / s.S

    def paste(s, im, x, y, w=None, h=None, ang=0):
        k = s.S
        if isinstance(im, Cv):
            im = im.im
        im = im.convert('RGBA')
        if w:
            im = im.resize((int(w * k), int(h * k)), Image.LANCZOS)
        if ang:
            im = im.rotate(ang, Image.BICUBIC, expand=True)
        lay = Image.new('RGBA', s.im.size, (0, 0, 0, 0))
        lay.paste(im, (int(round(x * k)), int(round(y * k))))
        s.im.alpha_composite(lay)
        return s

    def layer(s, a):
        """叠一层 numpy RGBA（成品尺寸乘 S）"""
        s.im.alpha_composite(Image.fromarray(a.astype(np.uint8), 'RGBA'))
        return s

    def blur(s, r):
        s.im = s.im.filter(ImageFilter.GaussianBlur(r * s.S))
        s.d = ImageDraw.Draw(s.im)
        return s

    def out(s, k=1.0):
        return s.im.resize((int(round(s.w * k)), int(round(s.h * k))), Image.LANCZOS)


# ------------------------------------------------------------ 云、树：一堆小球按光照分成三档平涂

def puffs(W, H, P, tones, L=(-.45, -.72, .53), thr=(.12, .55), wrap=False, soft=.05, gy=0.0, melt=0.0):
    """P=[(x, y, 半径, 前后)...]；tones 从暗到亮三档颜色。返回 RGBA 数组"""
    z = np.full((H, W), -1e9)
    lam = np.zeros((H, W))
    ln = math.sqrt(sum(c * c for c in L))
    lx, ly, lz = (c / ln for c in L)
    for cx, cy, r, dz in P:
        for ox in ((-W, 0, W) if wrap else (0,)):
            x0, x1 = max(0, int(cx + ox - r - 1)), min(W, int(cx + ox + r + 2))
            y0, y1 = max(0, int(cy - r - 1)), min(H, int(cy + r + 2))
            if x0 >= x1 or y0 >= y1:
                continue
            yy, xx = np.mgrid[y0:y1, x0:x1]
            dx, dy = (xx - cx - ox) / r, (yy - cy) / r
            q = 1 - dx * dx - dy * dy
            ins = q > 0
            h = np.sqrt(np.maximum(q, 0))
            zz = h * r + dz
            sub = z[y0:y1, x0:x1]
            up = ins & (zz > sub)
            sub[up] = zz[up]
            l = dx * lx + dy * ly + h * lz
            lam[y0:y1, x0:x1][up] = l[up]
    m = z > -1e8
    if melt:
        from scipy.ndimage import gaussian_filter
        w = gaussian_filter(m.astype(float), melt) + 1e-6
        lam = gaussian_filter(np.where(m, lam, 0), melt) / w
    if gy:
        yy = np.mgrid[0:H, 0:W][0]
        ys = yy[m]
        if len(ys):
            lam = lam - gy * (yy - ys.min()) / max(1, ys.max() - ys.min())
    c = [np.array(rgba(t)[:3], float) for t in tones]
    a = np.clip((lam - thr[0]) / soft + .5, 0, 1)[..., None]
    b = np.clip((lam - thr[1]) / soft + .5, 0, 1)[..., None]
    col = c[0] * (1 - a) + c[1] * a
    col = col * (1 - b) + c[2] * b
    return np.dstack([col, m * 255.0])


def cloud_puffs(cx, cy, w, h, rng, n=26):
    """一朵积云：底平、中间高"""
    P = []
    for i in range(n):
        u = rng.uniform(-1, 1)
        top = (1 - abs(u) ** 1.7) * h
        t = rng.random() ** .7
        r = (0.16 + .17 * (1 - abs(u))) * h * rng.uniform(.75, 1.25) + h * .05
        P.append((cx + u * w / 2, cy - t * top * .8 - r * .25, r, rng.uniform(-r, r) * .4 - t * h * .2))
    return P


def crown(cx, cy, r, rng, n=16, sq=.8, fine=False):
    """一个树冠的小团；fine：近处的大树，用更多更小的团，边缘才蓬松"""
    P = []
    for i in range(n):
        a, d = rng.uniform(0, math.tau), math.sqrt(rng.random())
        q = r * (rng.uniform(.17, .29) if fine else rng.uniform(.28, .46))
        P.append((cx + math.cos(a) * d * r * .75, cy + math.sin(a) * d * r * .75 * sq, q, -math.sin(a) * d * r * .3 + rng.uniform(-.2, .2) * r))
    return P


SAKURA = ('#D796B4', '#F2BACD', '#FCDDE7')
GREEN = ('#4C8F63', '#75B56C', '#A6D47E')
PINE = ('#3B7560', '#579478', '#83B78B')


def over(cv, a, x, y):
    """把一块 RGBA 数组贴到画布像素 (x, y)，超出画布的部分裁掉"""
    x, y = int(x), int(y)
    H, W = a.shape[:2]
    l, t = max(0, -x), max(0, -y)
    r, b = min(W, cv.im.width - x), min(H, cv.im.height - y)
    if r > l and b > t:
        cv.im.alpha_composite(Image.fromarray(a[t:b, l:r].astype(np.uint8), 'RGBA'), (x + l, y + t))


def haze(c, t, h='#D3E6F6'):
    return mix(c, h, max(0, min(1, t)))


# ------------------------------------------------------------ 城市

WALLS = ['#FDF4E4', '#F6E7D2', '#EAF0F5', '#F9E6DE', '#E1EADF', '#F1ECE4', '#E6DFD6']
ROOFS = ['#4A5C82', '#C6745B', '#7B9C8D', '#7A879E', '#8F6C58', '#566C95', '#B25F53']


def town(cv, W, hy, F, He, rng, rows, wrap=True, x0=0, x1=None, wins=None, trees=1.0, hz=430.0, ox=0, hcol='#D3E6F6', clear=()):
    """俯视一片住宅区。hy 地平线像素，F 每弧度像素，He 眼睛离地米数，rows 从远到近的距离"""
    x1 = W if x1 is None else x1
    S = cv.S
    for ri, D in enumerate(rows):
        k = F / D
        yb = hy + He * k
        t = 1 - math.exp(-D / hz)
        if ri:                                        # 房子之间露出来的地面：院子的草色
            cv.rect(x0, hy + He * F / rows[ri - 1] - 1, x1, yb + 2, haze('#B7CBA0', t, hcol))
        x = x0 - 30 * k * rng.random()
        while x < x1:
            kind = rng.random()
            if kind < .13 and any(a < x + 20 * k and x < b for a, b in clear):
                kind = .5                             # 地标前面不盖高楼
            if kind < .13 and D > 60:
                w, h, typ = rng.uniform(14, 26), rng.uniform(10, 21), 'apt'
            elif kind < .30:
                w, h, typ = rng.uniform(5, 9), rng.uniform(5, 8), 'tree'
            else:
                w, h, typ = rng.uniform(8, 13), rng.uniform(6.2, 8.4), 'house'
            w *= k; hh = h * k
            offs = [0]
            if wrap:
                offs = [o for o in (-W, 0, W) if x + o < W and x + o + w * 1.3 > 0]
            st = rng.getstate()
            for o in offs:
                rng.setstate(st)
                if typ == 'tree':
                    if rng.random() < trees:
                        pink = rng.random() < .62
                        P = []
                        near = w * .42 > 26
                        for c in range(rng.randint(1, 3)):
                            if near:
                                tx = x + o + w * (.2 + .3 * c)
                                cv.poly([(tx - .16 * k, yb), (tx - .10 * k, yb - hh * .5), (tx + .10 * k, yb - hh * .5), (tx + .16 * k, yb)], haze('#8A6552', t, hcol))
                            P += crown(x + o + w * (.2 + .3 * c), yb - hh * (.58 if near else .5), w * .42, rng, 46 if near else 12, .8, near)
                        P = [(a * S, b * S, c * S, d * S) for a, b, c, d in P]
                        bx0, bx1 = int(max(0, min(p[0] - p[2] for p in P))), int(min(cv.im.width, max(p[0] + p[2] for p in P) + 2))
                        by0, by1 = int(max(0, min(p[1] - p[2] for p in P))), int(min(cv.im.height, max(p[1] + p[2] for p in P) + 2))
                        if bx1 > bx0 and by1 > by0:
                            a = puffs(bx1 - bx0, by1 - by0, [(p[0] - bx0, p[1] - by0, p[2], p[3]) for p in P],
                                      [haze(c, t * .9, hcol) for c in (SAKURA if pink else GREEN)], gy=.35, melt=max(0.0, w * .42 * S * .035) if near else 0.0)
                            cv.im.alpha_composite(Image.fromarray(a.astype(np.uint8), 'RGBA'), (bx0, by0))
                elif typ == 'apt':
                    _apt(cv, x + o, yb, w, hh, k, t, rng, wins if 0 <= x + o < W else None, hcol)
                else:
                    _house(cv, x + o, yb, w, hh, k, t, rng, wins if 0 <= x + o < W else None, hcol)
            x += w * rng.uniform(.86, 1.12)
        # 一层薄雾，把远近推开
        cv.rect(x0, hy - 1, x1, yb + 1, rgba(hcol, int(16 + 10 * (ri < 3))))


def _win(cv, x, y, w, h, t, wins, hcol, det):
    cv.rect(x - .12 * w, y - .10 * h, x + w * 1.12, y + h * 1.12, haze('#FFFFFF', t * .8, hcol))
    cv.rect(x, y, x + w, y + h, haze('#7FA6CC', t * .9, hcol))
    if det:
        cv.poly([(x, y), (x + w * .55, y), (x, y + h * .8)], haze('#B8D6EE', t * .9, hcol))
        cv.rect(x + w * .46, y, x + w * .54, y + h, haze('#FFFFFF', t * .8, hcol))
    if wins is not None and w > 2.0:
        wins.append((x, y, w, h))


def _house(cv, x, yb, w, h, k, t, rng, wins, hc):
    wall, roof = rng.choice(WALLS), rng.choice(ROOFS)
    H = lambda c: haze(c, t, hc)
    rh = h * rng.uniform(.26, .34)
    top = yb - h + rh
    side = w * rng.uniform(.20, .30)
    det, big = k > 9, k > 15
    fw = w - side
    dk = tone(wall, .84, 1.25)
    cv.rect(x, top, x + fw, yb, H(wall))
    cv.rect(x + fw, top, x + w, yb, H(dk))
    low = tone(wall, .93, 1.3) if rng.random() < .6 else rng.choice(['#D9B08C', '#A9BBCB', '#C9A58C', '#B9C4A8'])
    if det:                    # 一楼换一种外墙，腰线
        cv.rect(x, yb - h * .33, x + fw, yb, H(low)); cv.rect(x + fw, yb - h * .33, x + w, yb, H(tone(low, .82, 1.1)))
        cv.rect(x - .01 * w, yb - h * .35, x + w + .01 * w, yb - h * .325, H(tone(wall, 1.03)))
    if big:
        for i in range(1, 9):
            cv.rect(x, yb - h * .33 * i / 9, x + fw, yb - h * .33 * i / 9 + .05 * k, H(tone(low, .93)))
    gable = rng.random() < .45
    if not gable:              # 长边朝外的坡顶
        cv.rect(x, top, x + fw, top + rh * .24, H(tone(wall, .80, 1.3)))
        cv.poly([(x - .05 * w, top + rh * .10), (x + w * .09, top - rh), (x + w - side * .8, top - rh), (x + fw + .05 * w, top + rh * .10)], H(roof))
        cv.poly([(x + fw + .05 * w, top + rh * .10), (x + w - side * .8, top - rh), (x + w * 1.03, top + rh * .10)], H(tone(roof, .80, 1.1)))
        if det:
            for i in range(1, 6):
                yy = top - rh + rh * 1.1 * i / 6
                cv.line([(x + w * .09 - .14 * w * i / 6, yy), (x + w - side * .8 - side * .2 * i / 6 + .05 * w * i / 6, yy)], H(tone(roof, .89)), .09 * k)
        if big and rng.random() < .45:   # 太阳能板
            for i in range(3):
                q = x + fw * (.22 + .19 * i)
                cv.poly([(q, top - rh * .22), (q + fw * .045, top - rh * .80), (q + fw * .215, top - rh * .80), (q + fw * .17, top - rh * .22)], H('#3F5685')); cv.line([(q + fw * .085, top - rh * .22), (q + fw * .13, top - rh * .80)], H('#6F8AC0'), .06 * k)
        cv.line([(x + w * .09, top - rh), (x + w - side * .8, top - rh)], H(tone(roof, 1.25)), max(.4, .20 * k))
        cv.line([(x - .05 * w, top + rh * .11), (x + fw + .05 * w, top + rh * .11), (x + w * 1.03, top + rh * .11)], H(tone(roof, .70)), max(.4, .14 * k))
    else:                      # 山墙朝外
        ax = x + fw / 2
        cv.poly([(x, top), (ax, top - rh * .92), (x + fw, top)], H(wall))
        cv.poly([(x - .02 * w, top + rh * .22), (ax, top - rh * .72), (x + fw + .02 * w, top + rh * .22), (x + fw, top + rh * .40), (ax, top - rh * .50), (x, top + rh * .40)], H(tone(wall, .84, 1.3)))
        cv.poly([(ax, top - rh), (x + w - side * .1, top - rh), (x + w * 1.03, top + rh * .12), (x + fw + .04 * w, top + rh * .12)], H(roof))
        if det:
            for i in range(1, 6):
                u = i / 6
                cv.line([(ax + (fw / 2 + .04 * w) * u, top - rh + rh * 1.12 * u), (x + w - side * .1 + (.03 * w + side * .1) * u, top - rh + rh * 1.12 * u)], H(tone(roof, .89)), .09 * k)
        cv.line([(x - .04 * w, top + rh * .12), (ax, top - rh), (x + fw + .04 * w, top + rh * .12)], H(tone(roof, 1.12)), max(.5, .42 * k))
        cv.line([(x - .04 * w, top + rh * .20), (ax, top - rh * .90), (x + fw + .04 * w, top + rh * .20)], H(tone(roof, .72)), max(.4, .12 * k))
    n = 3 if w > 10.5 * k else 2
    bal = rng.randrange(n) if det and rng.random() < .6 else -1
    door = rng.randrange(n) if det else -1
    for fl in range(2):
        yy = yb - h * (.60 - .36 * fl)
        for i in range(n):
            cx = x + fw * (i + .5) / n
            if fl == 1 and i == door:
                dw = fw / n * .30
                cv.rect(cx - dw * .62, yb - h * .275, cx + dw * .62, yb, H('#FFFFFF')); cv.rect(cx - dw / 2, yb - h * .26, cx + dw / 2, yb, H(rng.choice(['#8F6C58', '#5F7FA0', '#7C9C8E'])))
                cv.rect(cx - dw * 1.2, yb - h * .315, cx + dw * 1.2, yb - h * .285, H(tone(roof, .95)))
                continue
            if rng.random() < .10:
                continue
            ww = fw / n * rng.choice([.46, .56, .62])
            hh = h * (.17 if fl == 0 else .16) * (1.25 if i == bal and fl == 0 else 1)
            _win(cv, cx - ww / 2, yy, ww, hh, t, wins, hc, det)
            if big and not (i == bal and fl == 0):
                cv.rect(cx - ww * .66, yy + hh * 1.12, cx + ww * .66, yy + hh * 1.20, H(tone(wall, .78, 1.2)))
                if rng.random() < .35:
                    cv.poly([(cx - ww * .64, yy - hh * .10), (cx + ww * .64, yy - hh * .10), (cx + ww * .74, yy + hh * .16), (cx - ww * .74, yy + hh * .16)], H(rng.choice(['#F08A78', '#9CC8EE', '#A9DCC8', '#FBDD78'])))
    if bal >= 0:
        bw = fw / n * .92
        bx = x + fw * (bal + .5) / n - bw / 2
        y0, y1 = yb - h * .465, yb - h * .355
        if big:                # 晾着的衣服
            for i in range(4):
                q = bx + bw * (.12 + .2 * i)
                cv.rect(q, y0 - h * .10, q + bw * .13, y0 + h * .01, H(rng.choice(['#FFFFFF', '#F6C6D6', '#9CC8EE', '#FBDD78', '#A9DCC8'])))
            cv.line([(bx, y0 - h * .105), (bx + bw, y0 - h * .105)], H('#8C97AC'), .06 * k)
        cv.rect(bx, y0, bx + bw, y1, H('#FBFCFD')); cv.rect(bx, y0, bx + bw, y0 + .16 * k, H('#D5DEE8'))
        m = max(4, int(bw / (.45 * k)))
        for i in range(1, m):
            cv.rect(bx + bw * i / m - .03 * k, y0 + .2 * k, bx + bw * i / m + .03 * k, y1 - .1 * k, H('#C9D3DF'))
        cv.rect(bx, y1, bx + bw, y1 + .10 * k, H(tone(wall, .72, 1.2)))
    if big:                    # 雨水管、空调外机、电表
        cv.rect(x + fw - .28 * k, top + rh * .2, x + fw - .16 * k, yb, H(tone(wall, .86)))
        q = x + fw + side * .22
        cv.rect(q, yb - 1.0 * k, q + 1.0 * k, yb - .25 * k, H('#E9EDF2')); cv.circ(q + .38 * k, yb - .62 * k, .27 * k, H('#A7B2C4'))
        _win(cv, x + fw + side * .3, yb - h * .56, side * .36, h * .12, t, None, hc, False)
    if det and rng.random() < .4:
        ax = x + w * rng.uniform(.3, .6)
        cv.line([(ax, top - rh), (ax, top - rh - 1.8 * k)], H('#7A8398'), .10 * k)
        for i in range(3):
            cv.line([(ax - .7 * k, top - rh - (1.1 + i * .3) * k), (ax + .7 * k, top - rh - (1.1 + i * .3) * k)], H('#7A8398'), .08 * k)


def _apt(cv, x, yb, w, h, k, t, rng, wins, hc):
    wall = rng.choice(WALLS)
    H = lambda c: haze(c, t, hc)
    side = w * .22
    top = yb - h
    cv.rect(x, top, x + w - side, yb, H(wall))
    cv.rect(x + w - side, top, x + w, yb, H(tone(wall, .83, 1.3)))
    cv.rect(x - .01 * w, top - .5 * k, x + w - side, top + .35 * k, H(tone(wall, 1.04)))
    cv.rect(x + w - side, top - .5 * k, x + w + .01 * w, top + .35 * k, H(tone(wall, .88, 1.2)))
    fl = max(2, int(h / (3.0 * k)))
    nb = max(2, int((w - side) / (3.4 * k)))
    acc = rng.choice(['#F6C6D6', '#9CC8EE', '#A9DCC8', '#F0C98B'])
    for f in range(fl):
        y0 = top + (f + .28) * h / fl
        fh = h / fl
        cv.rect(x + .3 * k, y0 + fh * .42, x + w - side - .3 * k, y0 + fh * .62, H(mix('#FFFFFF', acc, .28)))
        cv.rect(x + .3 * k, y0 + fh * .62, x + w - side - .3 * k, y0 + fh * .66, H(tone(wall, .80, 1.2)))
        for b in range(nb):
            bw = (w - side - .6 * k) / nb
            bx = x + .3 * k + b * bw
            _win(cv, bx + bw * .2, y0, bw * .6, fh * .40, t, wins if rng.random() < .75 else None, hc, k > 9)
        for i in range(1):
            _win(cv, x + w - side * .66, y0 + fh * .06, side * .34, fh * .30, t, wins if rng.random() < .5 else None, hc, False)
    tx = x + w * rng.uniform(.15, .45)
    cv.rect(tx, top - 2.6 * k, tx + 3.2 * k, top - .4 * k, H('#E9EDF2'))
    cv.rect(tx + 2.2 * k, top - 2.6 * k, tx + 3.2 * k, top - .4 * k, H('#BFC8D6'))
    cv.line([(tx + 6 * k, top - .4 * k), (tx + 6 * k, top - 4.2 * k)], H('#8B95A9'), max(.4, .14 * k))


def skyline(cv, W, hy, F, He, rng, D, n, hmin, hmax, t, wrap=True, x0=0, x1=None, wins=None, hc='#D3E6F6', tint=None):
    """远处的高楼：平涂剪影加一点窗格"""
    x1 = W if x1 is None else x1
    k = F / D
    for i in range(n):
        x = rng.uniform(x0, x1)
        w, h = rng.uniform(16, 42) * k, rng.uniform(hmin, hmax) * k * (1 if rng.random() < .8 else 1.35)
        c = haze(rng.choice(tint or ['#A9BBDA', '#B9C7DF', '#9FB4D6', '#C6CCE0', '#B2C6DC']), t, hc)
        yb = hy + He * k + 2
        styl = rng.random()
        g = rng.random()
        for o in ((-W, 0, W) if wrap else (0,)):
            X = x + o
            if X + w < x0 - 5 or X > x1 + 5:
                continue
            cv.rect(X, yb - h, X + w * .7, yb, c)
            cv.rect(X + w * .7, yb - h, X + w, yb, mix(c, '#7F92BE', .22))
            if styl < .3:
                cv.rect(X + w * .15, yb - h - 5 * k, X + w * .55, yb - h, c)
            elif styl < .5:
                cv.line([(X + w * .35, yb - h), (X + w * .35, yb - h - 22 * k)], c, max(.4, 1.2 * k))
            ny, nx = max(2, int(h / 3.6)), max(2, int(w * .7 / 3.2))
            for a in range(ny):
                y = yb - h + (a + .5) * h / ny
                if g < .5:
                    cv.rect(X + w * .05, y, X + w * .65, y + max(.5, h / ny * .36), mix(c, '#FFFFFF', .34))
                else:
                    for b in range(nx):
                        cv.rect(X + w * .7 * (b + .25) / nx, y, X + w * .7 * (b + .7) / nx, y + max(.5, h / ny * .45), mix(c, '#FFFFFF', .36))
                        if wins is not None and o == 0 and g > .93 and (a * 7 + b * 3 + i) % 11 == 0 and y < hy - 3:
                            wins.append((X + w * .7 * (b + .25) / nx, y, max(1.6, w * .7 * .45 / nx), max(1.6, h / ny * .45)))


def hills(cv, W, hy, amp, base, seed, col, wrap=True, x0=0, x1=None, freq=5):
    x1 = W if x1 is None else x1
    xs = np.arange(x0, x1 + 1, 2)
    y = fbm(xs / W * freq, np.zeros_like(xs) + seed * 1.7, seed, 4, px=freq if wrap else 0)
    pts = [(float(a), float(hy - base - amp * b)) for a, b in zip(xs, y)]
    cv.poly(pts + [(x1, hy + 4), (x0, hy + 4)], col)
    return pts


def sky_clouds(cv, W, H, specs, tones, wrap=True, thr=(-.10, .20), base=.34):
    """specs=[(x, 底y, 宽, 高, 种子)...]；每朵云单独画，底边化进天色里"""
    S = cv.S
    for x, y, w, h, sd in specs:
        rng = random.Random(sd)
        P = [(a * S, b * S, c * S, d * S) for a, b, c, d in cloud_puffs(x, y, w, h, rng, int(20 + w / 9))]
        x0, x1 = int(min(p[0] - p[2] for p in P)) - 2, int(max(p[0] + p[2] for p in P)) + 3
        y0, y1 = int(min(p[1] - p[2] for p in P)) - 2, int(max(p[1] + p[2] for p in P)) + 3
        a = puffs(x1 - x0, y1 - y0, [(p[0] - x0, p[1] - y0, p[2], p[3]) for p in P], tones, thr=thr, soft=.14, gy=.62, melt=h * S * .042)
        yy = (np.mgrid[0:y1 - y0, 0:x1 - x0][0] + y0) / S
        a[..., 3] *= np.clip((y + h * .10 - yy) / (h * base), 0, 1)
        im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), 'RGBA')
        for o in ((-W * S, 0, W * S) if wrap else (0,)):
            lay = Image.new('RGBA', (im.width, im.height), (0, 0, 0, 0))
            X, Y = x0 + o, y0
            cx0, cy0 = max(0, X), max(0, Y)
            cx1, cy1 = min(cv.im.width, X + im.width), min(cv.im.height, Y + im.height)
            if cx1 > cx0 and cy1 > cy0:
                cv.im.alpha_composite(im.crop((cx0 - X, cy0 - Y, cx1 - X, cy1 - Y)), (cx0, cy0))


# ------------------------------------------------------------ 无缝表面

def strokes(n, base, rng, cnt, ln, wd, amp, vert=False, curve_=0.0, S=2, two=None):
    """一层层半透明的短笔触，四边无缝"""
    im = Image.new('RGBA', (n * S, n * S), rgba(base))
    for b in range(4):
        lay = Image.new('RGBA', im.size, (0, 0, 0, 0))
        d = ImageDraw.Draw(lay)
        for i in range(cnt // 4):
            x, y = rng.uniform(0, n), rng.uniform(0, n)
            L, w = ln * rng.uniform(.5, 1.3), wd * rng.uniform(.6, 1.4)
            a = (math.pi / 2 if vert else 0) + rng.uniform(-.12, .12) + rng.uniform(-curve_, curve_)
            k = rng.uniform(-amp, amp)
            c = rgba(two[0] if k > 0 else two[1]) if two else tone(base, 1 + (k / abs(k)) * .06)
            al = int(min(255, abs(k) * 255))
            pts = [(x + math.cos(a + curve_ * t) * L * t, y + math.sin(a + curve_ * t) * L * t) for t in (-.5, -.2, .1, .5)]
            for ox in (-n, 0, n):
                for oy in (-n, 0, n):
                    if -L < x + ox < n + L and -L < y + oy < n + L:
                        d.line([((px + ox) * S, (py + oy) * S) for px, py in pts], fill=tuple(int(v) for v in c[:3]) + (al,), width=max(1, int(w * S)), joint='curve')
        im.alpha_composite(lay)
    return im.resize((n, n), Image.LANCZOS)


def tiles(n, nx, ny, colf, grout, gap, rng, bev=0.12, off=0.0, r=1.5, S=3):
    """砖：每块颜色略有不同，上边亮、下边暗"""
    cv = Cv(n, n, grout, S)
    tw, th = n / nx, n / ny
    for j in range(ny):
        sh = off * tw * (j % 2)
        for i in range(nx + (1 if sh else 0)):
            c = colf(i % nx, j, rng)
            for o in ((0,) if not sh else (-tw,)):
                x0, y0 = i * tw + sh + o + gap / 2, j * th + gap / 2
                x1, y1 = x0 + tw - gap, y0 + th - gap
                if sh and i in (0, nx):
                    c = colf(0 if i == nx else 0, j, random.Random(j * 31 + 5))
                cv.rect(x0, y0, x1, y1, c, r)
                b = max(1.0, th * bev * .5)
                cv.rect(x0 + 1, y0 + 1, x1 - 1, y0 + 1 + b, mix(c, '#FFFFFF', .35), r * .5)
                cv.rect(x0 + 1, y1 - 1 - b * .7, x1 - 1, y1 - 1, tone(c, .93, 1.1), r * .5)
    return cv.out()


def wood_strip(w, h, base, rng, seed, grain=1.0, S=2):
    """一条木纹，左右无缝：淡淡的色带加手绘似的纹线"""
    x, y = np.meshgrid(np.arange(w * S) / (w * S), np.arange(h * S) / (h * S))
    per = 3
    warp = noise2(x * per, y * 3 + 9, seed + 5, px=per)
    n = fbm(x * per, y * 13 + warp * 2.2, seed, 3, px=per)
    n2 = noise2(x * per, y * 4 + warp, seed + 9, px=per)
    c = np.array(rgba(base)[:3], float)
    a = c * (1 + ((n - .5) * .13 + (n2 - .5) * .10) * grain)[..., None]
    im = Image.fromarray(np.dstack([np.clip(a, 0, 255), np.full(x.shape, 255)]).astype(np.uint8), 'RGBA')
    lay = Image.new('RGBA', im.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    dark, lite = tone(base, .80, 1.12), tone(base, 1.09)
    for i in range(int(h / 9 * grain)):
        y0 = rng.uniform(0, h)
        amp, sd = rng.uniform(1.0, 5.0), rng.randint(0, 9999)
        xs = np.linspace(0, 1, 90)
        ys = y0 + (noise2(xs * per, np.zeros(90) + sd * .37, sd, px=per) - .5) * amp * 2.6
        col = dark if rng.random() < .68 else lite
        al = rng.randint(26, 78)
        s0, s1 = (0, 90) if rng.random() < .5 else sorted((rng.randint(0, 89), rng.randint(0, 89)))
        if s1 - s0 < 12:
            continue
        d.line([(a_ * w * S, b_ * S) for a_, b_ in zip(xs[s0:s1], ys[s0:s1])], fill=tuple(int(v) for v in col[:3]) + (al,), width=rng.choice([1, 2, 2, 3]))
    im.alpha_composite(lay)
    return im.resize((w, h), Image.LANCZOS)


def save_png(im, path, colors=0):
    """存 PNG；colors 给了就转成索引色，省体积"""
    im = im.convert('RGB') if im.mode != 'RGBA' or np.array(im)[..., 3].min() == 255 else im
    if colors and im.mode == 'RGB':
        im = im.quantize(colors, method=Image.MEDIANCUT, dither=Image.Dither.NONE)
    path.parent.mkdir(parents=True, exist_ok=True)
    im.save(path, optimize=True)
    return path.stat().st_size
