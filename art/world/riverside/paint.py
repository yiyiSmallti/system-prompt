"""手绘感贴图：全部用 PIL / numpy 画出来，种子固定。

- palette.png  色板：每个颜色两格，一格上浅下深的渐变，一格浅色棱边
- stone / wood  条带贴图：U 方向循环，V 方向按条带取
- grass / pave / brick / bike / sand / water  两个方向都循环
- sign.png  招牌图集（M_rv_sign 夜里亮，M_rv_print 不亮，共用一张）
- leaf.png  镂空植物图集
"""
import math
import numpy as np
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from scipy import ndimage

PI, TAU = math.pi, math.tau
FONTS = '/usr/share/fonts/opentype/noto/NotoSansCJK-%s.ttc'

PALETTE = dict(
    white='#FBF8F2', cream='#F5EAD7', warm='#E8D9C1', lgray='#DDDCE2', mgray='#B3B6C4', dgray='#747A92', char='#4B5068', navy='#3A4E7C',
    blue='#4C88CA', sky='#9CC8EE', pale='#D3E7F6', teal='#5DB3B4', mint='#AFE0C8', green='#3FBF7F', leafg='#86C25F', dkgreen='#558F5C',
    pink='#F6C6D6', rose='#EF9FB8', coral='#F0937C', red='#E2635F', brick='#CB7862', orange='#F6A85E', yellow='#F9D568', lemon='#FCEDAA',
    brown='#A2734F', dbrown='#74513F', tan='#D7AC80', soil='#94705A', sand='#EDDDB6', brass='#DDB05A', dbrass='#AF8240', rope='#E6D7B4',
    lotus1='#7CC08C', lotus2='#62AC82', lpink='#F9BCD0', lwhite='#FFF3F4', lilac='#C2A8EA', violet='#9680D4', steel='#93A5C6', rubber='#50526A',
    ink='#383B52', dark='#4A4662', aqua='#BFE6EF', foam='#ECF7FA', moss='#9DB86A', bark='#8A6A5A', stone='#D8D4CE', slate='#8E93A8',
    lwarm='#FFE9B4', lcold='#C4E9FF', lamber='#FFBE63', skin='#F6D9C4')
_names = list(PALETTE)

# 条带：(v0, v1, 高度米, U 一圈多少米, 是否拉满)
_px = lambda a, b, n: (1 - (b - 1.5) / n, 1 - (a + 1.5) / n)
STRIP = dict(
    stone=dict(ashlar=(*_px(0, 1024, 2048), 4., 8., False), revet=(*_px(1024, 1536, 2048), 2., 8., False), slab=(*_px(1536, 1728, 2048), .75, 8., False),
               riser=(*_px(1728, 1792, 2048), .25, 8., True), cope=(*_px(1792, 1920, 2048), .5, 8., True), plain=(*_px(1920, 2016, 2048), .375, 8., False), edge=(*_px(2016, 2048, 2048), .125, 8., True)),
    wood={k: (*_px(i * 128, i * 128 + 128, 1024), .25, 4., True) for i, k in enumerate(['honey1', 'honey2', 'honey3', 'deck1', 'deck2', 'dark1', 'white1'])})
STRIP['wood']['end'] = (*_px(896, 976, 1024), .15, 4., True)
STRIP['wood']['edge'] = (*_px(976, 1024, 1024), .1, 4., True)
_wood = dict(honey=3, deck=2, dark=1, white=1)
TILE = dict(grass=4., pave=4., brick=1.6, bike=4., sand=2., water=6.)

# 材质：类 → (材质名, kind, 贴图, color, shade, night, alpha)
MATS = dict(
    grass=('M_rv_grass', 'ground', 'grass.png', '#FFFFFF', '#93B4D2', 0, None),
    pave=('M_rv_pave', 'ground', 'pave.png', '#FFFFFF', '#B2A8CE', 0, None),
    brick=('M_rv_brick', 'ground', 'brick.png', '#FFFFFF', '#AEA0C8', 0, None),
    bike=('M_rv_bike', 'ground', 'bike.png', '#FFFFFF', '#A998C4', 0, None),
    sand=('M_rv_sand', 'ground', 'sand.png', '#FFFFFF', '#B0A6CC', 0, None),
    play=('M_rv_play', 'ground', 'palette.png', '#FFFFFF', '#ADA6D0', 0, None),
    stone=('M_rv_stone', 'opaque', 'stone.png', '#FFFFFF', '#B9B4DD', 0, None),
    wood=('M_rv_wood', 'opaque', 'wood.png', '#FFFFFF', '#A693BE', 0, None),
    paint=('M_rv_paint', 'opaque', 'palette.png', '#FFFFFF', '#C1BCE3', 0, None),
    print=('M_rv_print', 'opaque', 'sign.png', '#FFFFFF', '#B0A8D0', 0, None),
    sign=('M_rv_sign', 'sign', 'sign.png', '#FFFFFF', '#B8B0D4', 1.1, None),
    leaf=('M_rv_leaf', 'cutout', 'leaf.png', '#FFFFFF', '#94AED0', 0, None),
    glass=('M_rv_glass', 'glass', None, '#BFE3F2', '#93AEDC', .2, .32),
    window=('M_rv_window', 'window', 'window.png', '#FFFFFF', '#A8B4DC', 1.6, None),
    lamp=('M_rv_lamp', 'lamp', 'palette.png', '#FFFFFF', '#E6DCEC', 2.6, None),
    water=('M_rv_water', 'water', 'water.png', '#FFFFFF', '#93A9DC', 0, None),
    far=('M_rv_far', 'ground', 'far.png', '#FFFFFF', '#A2B2D4', 0, None))        # 只有远景简模用，far.py 从近景抄下来的底色图

KIND = {v[0]: v[1] for v in MATS.values()}


def mat_name(m):
    return MATS[m.split('.')[0]][0]


def swatch(key, hi=False):
    k = _names.index(key) * 2 + int(hi); c, r = k % 16, k // 16
    return (c + .5) / 16, 1 - (r + 1) / 8 + .012, 1 - r / 8 - .012


def wood_variant(key, rng):
    return key + str(int(rng.integers(0, _wood[key])) + 1) if key in _wood else key


# ---------------------------------------------------------------- 图集排布（宽、高，像素）
SIGN = dict(brass=(960, 450), mural=(832, 624), mosaic=(512, 512), parkname=(896, 196), map=(840, 560), maint=(544, 372), menu=(320, 465), logo=(480, 160), cup=(224, 224),
            wc=(352, 112), men=(112, 144), women=(112, 144), access=(112, 144), playrule=(224, 288), theatre=(224, 304), danger=(224, 224), ring=(224, 80),
            dir_light=(288, 60), dir_pond=(288, 60), dir_stage=(288, 60), dir_pier=(288, 60), dir_wc=(288, 60), dir_play=(288, 60), dir_bridge=(288, 60), bike=(112, 224), slow=(112, 192), km=(88, 176),
            boat1=(224, 56), boat2=(224, 56), sunset=(256, 176), drink=(176, 60), plate=(160, 48), scope=(128, 60), ging1=(128, 128), ging2=(128, 128), hop=(144, 432), light=(320, 80),
            cat=(176, 224), fish=(96, 96), banner=(560, 77), wtile=(128, 128), packet=(112, 112), pier=(320, 88), bridge=(320, 88), fit=(224, 288), stamp=(128, 128))
LEAF = dict(wist1=(160, 576), wist2=(160, 576), wistleaf=(512, 384), vine=(256, 576), tuft1=(384, 224), tuft2=(384, 224), tall=(256, 448), reed1=(256, 832), reed2=(256, 832), cattail=(192, 704),
            rape1=(320, 416), rape2=(320, 416), daisy=(320, 208), bloom=(320, 208), lotus=(352, 352), leaves=(384, 384), petals=(512, 512), clover=(256, 176))


def _pack(order, items, W, H, pad):
    sky = [(0, 0, W)]; out = {}
    for k in order:
        w, h = items[k][0] + pad, items[k][1] + pad; best = None
        for i, (x, y, _) in enumerate(sky):
            if x + w > W: continue
            top, j = y, i
            while j < len(sky) and sky[j][0] < x + w: top = max(top, sky[j][1]); j += 1
            if top + h <= H and (best is None or (top, x) < best): best = (top, x)
        if not best: return None
        y, x = best; out[k] = (x + pad // 2, y + pad // 2, w - pad, h - pad); new = []
        for a, t, L in sky:
            if a + L <= x or a >= x + w: new.append((a, t, L)); continue
            if a < x: new.append((a, t, x - a))
            if a + L > x + w: new.append((x + w, t, a + L - x - w))
        sky = sorted(new + [(x, y + h, w)])
    return out


def pack(items, W=2048, H=2048, pad=8):
    """天际线排布，换几种次序直到放得下。"""
    for f in (lambda w, h: -h * 3 - w, lambda w, h: -w * h, lambda w, h: -max(w, h), lambda w, h: -w * 3 - h, lambda w, h: -(w + h)):
        r = _pack(sorted(items, key=lambda k: (f(*items[k]), k)), items, W, H, pad)
        if r: return r
    raise ValueError('图集放不下')


RECT = dict(sign=pack(SIGN), leaf=pack(LEAF))


def atlas(mat, uv):
    c, k = mat.split('.')
    if c in ('print', 'sign', 'leaf'):
        x, y, w, h = RECT['leaf' if c == 'leaf' else 'sign'][k]; e = .75
        X = lambda t: (x + e + (w - 2 * e) * t) / 2048; Y = lambda t: 1 - (y + e + (h - 2 * e) * (1 - t)) / 2048
        return X(uv[0]), Y(uv[1]), X(uv[2]), Y(uv[3])
    if c == 'window': return uv
    raise KeyError(mat)


# ---------------------------------------------------------------- 画图小工具
def rgb(h):
    if not isinstance(h, str): return tuple(h)
    h = h.lstrip('#'); return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def mix(a, b, t):
    a, b = rgb(a), rgb(b); return tuple(int(round(a[i] + (b[i] - a[i]) * t)) for i in range(3))


def noise(n, f, rng, oct=1):
    out, amp, tot = 0, 1., 0.
    for _ in range(oct):
        g = rng.random((f, f)); out = out + amp * ndimage.zoom(g, n / f, order=3, mode='grid-wrap', grid_mode=True); tot += amp; amp *= .5; f *= 2
    return out / tot


_f = {}


def font(size, bold=True):
    k = (int(size), bold)
    if k not in _f: _f[k] = ImageFont.truetype(FONTS % ('Bold' if bold else 'Regular'), int(size), index=2)
    return _f[k]


class Cv:
    """2 倍超采样画布，坐标按最终像素写。"""
    K = 2

    def __init__(s, w, h, bg=None):
        s.w, s.h = w, h; s.im = Image.new('RGBA', (w * s.K, h * s.K), (0, 0, 0, 0) if bg is None else rgb(bg) + (255,)); s.d = ImageDraw.Draw(s.im)

    def q(s, p): return [tuple(v * s.K for v in a) for a in p]
    def c(s, col, a=255): return None if col is None else (rgb(col) + (a,))
    def rect(s, x, y, w, h, col, r=0, line=None, lw=0):
        s.d.rounded_rectangle([x * s.K, y * s.K, (x + w) * s.K - 1, (y + h) * s.K - 1], r * s.K, s.c(col), s.c(line), int(lw * s.K)); return s
    def poly(s, p, col): s.d.polygon(s.q(p), s.c(col)); return s
    def line(s, p, col, w): s.d.line(s.q(p), s.c(col), max(1, int(round(w * s.K))), 'curve'); return s
    def ell(s, x, y, rx, ry, col, line=None, lw=0): s.d.ellipse([(x - rx) * s.K, (y - ry) * s.K, (x + rx) * s.K, (y + ry) * s.K], s.c(col), s.c(line), int(lw * s.K)); return s
    def arc(s, x, y, r, a0, a1, col, w): s.d.arc([(x - r) * s.K, (y - r) * s.K, (x + r) * s.K, (y + r) * s.K], a0, a1, s.c(col), int(w * s.K)); return s

    def text(s, x, y, t, size, col, anchor='mm', bold=True, track=0):
        f = font(size * s.K, bold)
        if track:
            W = sum(f.getlength(ch) for ch in t) + track * s.K * (len(t) - 1); X = x * s.K - (W / 2 if anchor[0] == 'm' else 0)
            for ch in t: s.d.text((X, y * s.K), ch, s.c(col), f, 'l' + anchor[1]); X += f.getlength(ch) + track * s.K
        else: s.d.text((x * s.K, y * s.K), t, s.c(col), f, anchor)
        return s

    def width(s, t, size, bold=True): return font(size * s.K, bold).getlength(t) / s.K
    def out(s): return s.im.resize((s.w, s.h), Image.LANCZOS)


def whale(c, x, y, k, body='#4C78B4', belly='#EAF2F8', flip=1, eye='#2B3350'):
    """小鲸鱼，宽约 2k。"""
    P = lambda a: [(x + flip * u * k, y + v * k) for u, v in a]
    t = np.linspace(0, 1, 26); top = [(-1 + 1.55 * a, -.46 * math.sin(PI * min(a * 1.05, 1)) ** .75) for a in t]
    low = [(-1 + 1.55 * a, .40 * math.sin(PI * a) ** .7) for a in t[::-1]]
    c.poly(P(top + low), body)
    c.poly(P([(.42, -.12), (.72, -.22), (.86, -.62), (1.06, -.60), (1.0, -.34), (1.22, -.12), (1.16, .04), (.92, .02), (.70, .12), (.44, .16)]), body)
    c.poly(P([(-.985, .06)] + [(-.95 + 1.02 * a, .10 + .27 * math.sin(PI * a) ** .8) for a in t] + [(.05, .12), (-.4, .10)]), belly)
    for i in range(4): c.line(P([(-.72 + .13 * i, .20 + .02 * i), (-.40 + .13 * i, .30 - .01 * i)]), mix(belly, body, .35), k * .018)
    c.poly(P([(-.30, .16), (-.02, .18), (-.06, .52), (-.24, .58)]), mix(body, '#20304F', .22))
    c.ell(x + flip * -.62 * k, y - .02 * k, k * .05, k * .06, eye); c.ell(x + flip * -.635 * k, y - .04 * k, k * .018, k * .02, '#FFFFFF')
    c.arc(x + flip * -.80 * k, y + .02 * k, k * .13, 20 if flip > 0 else 70, 110 if flip > 0 else 160, mix(body, '#20304F', .4), k * .02)


def packet(c, x, y, k, col='#F6C6D6'):
    """迷路的数据包：长着小脚的盒子。"""
    c.line([(x - .22 * k, y + .3 * k), (x - .26 * k, y + .52 * k)], '#5A4A5E', k * .06); c.line([(x + .22 * k, y + .3 * k), (x + .26 * k, y + .52 * k)], '#5A4A5E', k * .06)
    c.rect(x - .45 * k, y - .38 * k, .9 * k, .72 * k, col, k * .10, '#5A4A5E', k * .05)
    c.line([(x - .43 * k, y - .30 * k), (x, y + .02 * k), (x + .43 * k, y - .30 * k)], '#5A4A5E', k * .045)
    c.ell(x - .15 * k, y + .12 * k, k * .045, k * .06, '#5A4A5E'); c.ell(x + .15 * k, y + .12 * k, k * .045, k * .06, '#5A4A5E')


# ---------------------------------------------------------------- 循环贴图
def t_palette():
    n = 1024; im = np.zeros((n, n, 3))
    for i, k in enumerate(_names):
        base = np.array(rgb(PALETTE[k]), float); cool = np.array([.90, .885, .945]) if k not in ('lwarm', 'lcold', 'lamber') else np.ones(3)
        for hi in (0, 1):
            j = i * 2 + hi; x, y = (j % 16) * 64, (j // 16) * 128; t = np.linspace(0, 1, 128)[:, None]
            col = base * (1 - t) * 1.0 + base * cool * t if not hi else np.broadcast_to(base + (255 - base) * .45, (128, 3))
            im[y:y + 128, x:x + 64] = col[:, None]
    return Image.fromarray(np.clip(im, 0, 255).astype('uint8'))


def blades(n, rng, cnt, L, W, spread=.5):
    """成簇的草叶蒙版（可循环）。"""
    K = 2; m = Image.new('L', (n * K, n * K), 0); d = ImageDraw.Draw(m)
    for _ in range(cnt):
        x, y = rng.random(2) * n; k = rng.uniform(.7, 1.3)
        for _ in range(int(rng.integers(2, 5))):
            a = -PI / 2 + rng.normal(0, spread); l = rng.uniform(*L) * k; w = rng.uniform(*W) * k; b = rng.normal(0, .35)
            ox = x + rng.normal(0, 3.5)
            q = [(ox - w / 2, y), (ox + w / 2, y), (ox + l * .55 * math.cos(a) + w * .3, y + l * .55 * math.sin(a)), (ox + l * math.cos(a + b), y + l * math.sin(a + b)), (ox + l * .55 * math.cos(a) - w * .3, y + l * .55 * math.sin(a))]
            for dx in (-n, 0, n):
                for dy in (-n, 0, n):
                    if -40 < x + dx < n + 40 and -40 < y + dy < n + 40: d.polygon([((u + dx) * K, (v + dy) * K) for u, v in q], 255)
    return np.asarray(m.resize((n, n), Image.LANCZOS), float)[..., None] / 255


def t_grass():
    n = 1024; r = np.random.default_rng(11)
    a, b, c = (np.array(rgb(h), float) for h in ('#A6D274', '#95C669', '#B7DE86'))
    p = noise(n, 5, r, 3); st = lambda v, e, w: np.clip((v - e) / w + .5, 0, 1)[..., None]
    im = a + (b - a) * st(p, .40, -.05) * .9; im = im + (c - im) * st(p, .62, .05) * .8
    im = im + (np.array(rgb('#86BA5E')) - im) * blades(n, r, 1500, (13, 24), (3, 4.6)) * .50
    im = im + (np.array(rgb('#C6E896')) - im) * blades(n, r, 1050, (11, 21), (2.6, 4)) * .60
    im = im + (np.array(rgb('#DDF3B4')) - im) * blades(n, r, 200, (9, 16), (2.2, 3.4)) * .55
    return Image.fromarray(np.clip(im, 0, 255).astype('uint8'))


def slab(d, x, y, w, h, col, K, r=5, hi=.38, lo=.12, e=3):
    """一块石板：圆角、左上亮边、右下暗边。"""
    q = [v * K for v in (x, y, x + w, y + h)]
    d.rounded_rectangle(q, r * K, mix(col, '#7A7090', lo + .06))
    d.rounded_rectangle([q[0], q[1], q[2] - e * K, q[3] - e * K], r * K, mix(col, '#FFFFFF', hi))
    d.rounded_rectangle([q[0] + e * K, q[1] + e * K, q[2] - e * K, q[3] - e * K], max(r - e, 1) * K, tuple(col))


def soften(im, rng, amt=.03, f=6):
    a = np.asarray(im, float); n = a.shape[0]; m = a.shape[1]
    q = noise(max(n, m), f, rng, 3)[:n, :m]; a = a * (1 + (np.clip((q - .5) * 6, -1, 1) * amt)[..., None])
    return Image.fromarray(np.clip(a, 0, 255).astype('uint8'))


def t_pave():
    n = 1024; K = 2; r = np.random.default_rng(12); im = Image.new('RGB', (n * K, n * K), rgb('#CDBCA6')); d = ImageDraw.Draw(im)
    tone = ['#F0E6D4', '#EDE1CD', '#F3EADB', '#E9DDCB', '#EFE4D6']; odd = ['#F2DCD5', '#DFE4E6', '#EBD9BE']
    for j in range(8):
        for i in range(-1, 5):
            c = rgb(odd[int(r.integers(3))] if r.random() < .11 else tone[int(r.integers(5))])
            if i == -1: first = c; continue
            c = first if (i == 4 and j % 2) else c
            x = i * 256 - (128 if j % 2 else 0)
            slab(d, x + 2, j * 128 + 2, 252, 124, c, K, 6, .42, .10, 3)
            if j % 2 and i == 0: c0 = c
        if j % 2:
            slab(d, 4 * 256 - 128 + 2, j * 128 + 2, 252, 124, c0, K, 6, .42, .10, 3)
    for _ in range(46):     # 几道浅浅的手绘纹
        x, y = r.random(2) * n; l = r.uniform(14, 46); a = r.normal(0, .35)
        d.line([(x * K, y * K), ((x + l) * K, (y + l * a) * K)], mix('#E9DDCB', '#B7A48E', .30), 3)
    return soften(im.resize((n, n), Image.LANCZOS), r, .018)


def t_brick():
    n = 1024; u = 64; K = 2; r = np.random.default_rng(13); im = Image.new('RGB', (n * K, n * K), rgb('#C6A596')); d = ImageDraw.Draw(im)
    tone = ['#EBD0C2', '#E6C6B8', '#F0DACC', '#E8CAC6', '#DEBFB2', '#EDD3BE']; col = {}
    for i in range(-1, 17):
        for j in range(-1, 17):
            k = (i - j) % 4
            if k not in (0, 3): continue
            c = col.setdefault((i % 16, j % 16), rgb(tone[int(r.integers(6))]))
            w, h = (2, 1) if k == 0 else (1, 2)
            slab(d, i * u + 2, n - (j + h) * u + 2, w * u - 4, h * u - 4, c, K, 6, .34, .10, 3)
    return soften(im.resize((n, n), Image.LANCZOS), r, .02)


def t_bike():
    n = 512; r = np.random.default_rng(14); a = np.array(rgb('#E5A48E'), float); p = noise(n, 5, r, 3)
    im = a * (1 + (np.clip((p - .5) * 5, -1, 1) * .022)[..., None])
    m = Image.new('L', (n * 2, n * 2), 128); d = ImageDraw.Draw(m)
    for _ in range(1500):
        x, y = r.random(2) * n * 2; q = r.uniform(1.2, 2.6); d.ellipse([x - q, y - q, x + q, y + q], int(r.choice([92, 168, 188])))
    k = (np.asarray(m.resize((n, n), Image.LANCZOS), float)[..., None] - 128) / 128
    return Image.fromarray(np.clip(im * (1 + k * .16), 0, 255).astype('uint8'))


def t_sand():
    n = 512; K = 2; r = np.random.default_rng(15); a, b = np.array(rgb('#EDDFBC'), float), np.array(rgb('#E3D2A8'), float)
    p = noise(n * K, 6, r, 3); im = a + (b - a) * np.clip((p - .5) * 5 + .5, 0, 1)[..., None]
    im = Image.fromarray(im.astype('uint8')); d = ImageDraw.Draw(im)
    for _ in range(420):
        x, y = r.random(2) * n * K; q = r.uniform(3, 8); e = r.uniform(.6, .95); c = rgb(r.choice(['#D5C39A', '#F7EED4', '#C9BBA6', '#DCCDB4', '#CFC2C0']))
        for dx in (-n * K, 0, n * K):
            for dy in (-n * K, 0, n * K):
                d.ellipse([x + dx - q, y + dy - q * e, x + dx + q, y + dy + q * e], mix(c, '#8C7A70', .28)); d.ellipse([x + dx - q, y + dy - q * e - 1.6, x + dx + q - 1, y + dy + q * e - 2.4], c)
    return im.resize((n, n), Image.LANCZOS)


def t_water():
    n = 512; r = np.random.default_rng(16); a, b, c = (np.array(rgb(h), float) for h in ('#86CBD8', '#74BED0', '#BFE8EC'))
    p = noise(n, 4, r, 2); q = noise(n, 9, r, 2)
    im = a + (b - a) * np.clip((p - .5) * 7 + .5, 0, 1)[..., None]
    ring = np.exp(-((q - .5) / .012) ** 2) * np.clip((noise(n, 5, r, 1) - .45) * 6, 0, 1)
    im = im + (c - im) * (ring * .85)[..., None]
    return Image.fromarray(np.clip(im, 0, 255).astype('uint8'))


def t_window():
    n = 256; t = np.linspace(0, 1, n)[:, None, None]; im = np.array(rgb('#DDF0FA')) * (1 - t) + np.array(rgb('#A5CBE8')) * t; im = np.broadcast_to(im, (n, n, 3)).copy()
    X, Y = np.meshgrid(np.arange(n), np.arange(n)); s = X + Y * .8
    for a, w, k in ((120, 34, .55), (176, 12, .55), (330, 22, .35)): im = im + (255 - im) * (np.clip((w - np.abs(s - a)) / 2, 0, 1) * k)[..., None]
    return Image.fromarray(im.astype('uint8'))


def t_stone():
    n = 2048; K = 2; r = np.random.default_rng(17); im = Image.new('RGB', (n * K, n * K), rgb('#AFA7A8')); d = ImageDraw.Draw(im)
    tone = ['#DDD8D0', '#D5D0CB', '#E2DBCD', '#CFCDD2', '#DAD3CB', '#D8D6D8']
    # 方石墙 4 米高
    H = [.44, .36, .40, .34, .46, .38, .42, .36, .44, .40]; y = 0
    for h in H:
        hp = h * 256; x = float(r.uniform(0, 120)); x0 = x; row = []
        while x < x0 + n - 1:
            w = float(r.uniform(.52, 1.1) * 256)
            if x0 + n - (x + w) < 120: w = x0 + n - x
            row.append((x, w)); x += w
        for x, w in row:
            c = rgb(tone[int(r.integers(6))]); crk = r.random() < .3; cx, cy, cl = r.uniform(.2, .6), r.uniform(.3, .7), r.uniform(18, 46)
            for dx in (0, -n):
                slab(d, x + dx + 2.5, y + 2.5, w - 5, hp - 5, c, K, 9, .32, .16, 4)
                if crk:
                    X, Y = x + dx + w * cx, y + hp * cy; d.line([(X * K, Y * K), ((X + cl * .5) * K, (Y + 5) * K), ((X + cl) * K, (Y + 1) * K)], mix(c, '#8E849A', .42), 4)
                    d.line([((X + 8) * K, (Y + 13) * K), ((X + cl * .6) * K, (Y + 15) * K)], mix(c, '#8E849A', .28), 3)
        y += hp
    # 斜纹护岸 2 米高（谷积石），下半截发青
    g = Image.new('RGB', (n * K, 512 * K), rgb('#A39FA8')); e = ImageDraw.Draw(g); s = 64
    for i in range(-1, 34):
        for j in range(-1, 10):
            cx, cy = i * s, j * s
            if (i + j) % 2: continue
            c = mix(tone[int(np.random.default_rng((i % 32) * 97 + j).integers(6))], '#9FB58F', max(0, (cy - 250) / 512) * .5); q = s - 4
            f = lambda q, o=0: [((cx + o) * K, (cy - q + o) * K), ((cx + q + o) * K, (cy + o) * K), ((cx + o) * K, (cy + q + o) * K), ((cx - q + o) * K, (cy + o) * K)]
            e.polygon(f(q), mix(c, '#7A7090', .20)); e.polygon(f(q - 4, -2), mix(c, '#FFFFFF', .30)); e.polygon(f(q - 8, 0), c)
    im.paste(g, (0, 1024 * K))
    def band(y, h, base, joint, seg, lo):
        d.rectangle([0, y * K, n * K, (y + h) * K], rgb(joint))
        for i in range(int(n / seg)):
            c = mix(base, tone[int(r.integers(6))], .35); slab(d, i * seg + 1.5, y, seg - 3, h, c, K, 5, .40, lo, 3)
    band(1536, 192, '#E3DDD3', '#B9B0AC', 256, .10); band(1728, 64, '#D3CDC8', '#ACA4A8', 256, .22); band(1792, 128, '#E8E3DA', '#BBB2AE', 256, .12); band(1920, 96, '#DAD6D1', '#DAD6D1', 2048, .0)
    d.rectangle([0, 2016 * K, n * K, n * K], rgb('#F1EDE6'))
    return soften(im.resize((n, n), Image.LANCZOS), r, .022, 9)


def t_wood():
    n = 1024; K = 2; r = np.random.default_rng(18); im = Image.new('RGB', (n * K, n * K)); d = ImageDraw.Draw(im)
    base = ['#D6A273', '#CD9768', '#DDAE80', '#C2A080', '#B89474', '#8A6350', '#EFE7DA']; x = np.linspace(0, TAU, 129)
    for i, c in enumerate(base):
        y0 = i * 128; d.rectangle([0, y0 * K, n * K, (y0 + 128) * K], rgb(c)); dk = '#6B4632' if i != 6 else '#B5A48E'
        wob = lambda a: sum(a / k * math.sin(1) * np.sin(k * x + r.uniform(0, TAU)) for k in (1, 2, 3))
        for _ in range(3):
            y = r.uniform(18, 104); L = y0 + y + wob(5); w = r.uniform(7, 16)
            d.line([(a / TAU * n * K, b * K) for a, b in zip(x, L)], mix(c, '#FFFFFF' if r.random() < .5 else dk, .10), int(w * K))
        for _ in range(9):
            y = r.uniform(10, 118); L = y0 + y + wob(r.uniform(2, 6)); a0 = int(r.integers(0, 80)); a1 = a0 + int(r.integers(25, 49))
            d.line([(a / TAU * n * K, b * K) for a, b in zip(x[a0:a1], L[a0:a1])], mix(c, dk, r.uniform(.22, .42)), int(r.uniform(1.4, 2.8) * K))
        for _ in range(int(r.integers(1, 3))):
            X, Y = r.uniform(60, n - 60), y0 + r.uniform(40, 90); q = r.uniform(6, 11)
            for k, t in ((1.7, .16), (1.15, .30), (.6, .55)): d.ellipse([(X - q * 1.6 * k) * K, (Y - q * k) * K, (X + q * 1.6 * k) * K, (Y + q * k) * K], mix(c, dk, t))
        d.rectangle([0, y0 * K, n * K, (y0 + 6) * K], mix(c, '#FFFFFF', .38)); d.rectangle([0, (y0 + 121) * K, n * K, (y0 + 128) * K], mix(c, dk, .42))
    d.rectangle([0, 896 * K, n * K, 976 * K], rgb('#E0B98C'))
    for k in range(20):
        X = (k + .5) * n / 20
        for q in (30, 21, 12, 5): d.ellipse([(X - q) * K, (936 - q * 1.15) * K, (X + q) * K, (936 + q * 1.15) * K], None, mix('#E0B98C', '#8E6446', .5), 4)
    d.rectangle([0, 976 * K, n * K, n * K], rgb('#EBCDA4'))
    return im.resize((n, n), Image.LANCZOS)


# ---------------------------------------------------------------- 招牌
def arrow_text(t, col='#5A4030', bg='#EBCDA4'):
    c = Cv(288, 60, bg); c.rect(0, 0, 288, 4, mix(bg, '#FFFFFF', .5)); c.rect(0, 55, 288, 5, mix(bg, '#8E6446', .4)); c.text(144, 30, t, 34, col, track=6); return c


def signs(planimg=None):
    S = {}
    c = Cv(1024, 480, '#D8AA52')
    for i in range(480): c.d.line([(0, i * 2), (2048, i * 2)], mix('#EBC879', '#C08C38', i / 480) + (255,), 2)
    c.rect(22, 22, 980, 436, None, 22, '#7E5820', 6); c.rect(34, 34, 956, 412, None, 16, '#F4DA96', 3)
    for x in (52, 972):
        for y in (52, 428): c.ell(x, y, 13, 13, '#A5782E', '#6E4C1A', 2); c.line([(x - 8, y - 5), (x + 8, y + 5)], '#6E4C1A', 3)
    c.text(514, 199, '迷路的包，请往这里走', 84, '#F9E4AE'); c.text(511, 196, '迷路的包，请往这里走', 84, '#523512')
    c.line([(150, 290), (440, 290)], '#7E5820', 3); c.line([(584, 290), (874, 290)], '#7E5820', 3); packet(c, 512, 284, 52, '#EBC879')
    c.text(512, 348, 'LOST PACKETS, THIS WAY', 34, '#6A4718', track=4); c.text(512, 402, '潜川灯塔  立', 32, '#6A4718', track=5); c.text(512, 100, '〔 潜 川 灯 塔 〕', 38, '#6A4718')
    S['brass'] = c
    # 陶板壁画：鲸、灯塔和漂着的数据包
    c = Cv(1024, 768, '#BFE0F2'); r = np.random.default_rng(31)
    for i in range(384): c.d.line([(0, i * 2), (2048, i * 2)], mix('#FBE3D2', '#BFE0F2', min(1, i / 300)) + (255,), 2)
    c.ell(108, 236, 84, 84, '#FFF3DC'); c.ell(108, 236, 64, 64, '#FAD0A8')
    for X, Y, k in ((470, 110, 1.), (640, 170, .7), (90, 60, .8)):
        for dx, q in ((-52, 26), (0, 40), (54, 28)): c.ell(X + dx * k, Y, q * 1.5 * k, q * .7 * k, '#FFFFFF')
    c.poly([(850, 170), (1024, 60), (1024, 250)], '#FFF6D8'); c.poly([(850, 170), (560, 120), (560, 230)], '#FFF6D8')
    c.poly([(806, 520), (894, 520), (876, 210), (824, 210)], '#FBF8F2')
    for k in range(4): c.poly([(806 + 5 * k, 520 - 78 * k), (894 - 5 * k, 520 - 78 * k), (892 - 5 * k, 494 - 78 * k), (808 + 5 * k, 494 - 78 * k)], '#7FB2E2')
    c.rect(812, 198, 76, 14, '#4C78B4', 4); c.rect(828, 152, 44, 48, '#FFF0B8'); c.poly([(816, 154), (884, 154), (850, 112)], '#3F6CAE')
    whale(c, 430, 400, 300)
    c.line([(255, 262), (240, 200), (200, 176)], '#FFFFFF', 10); c.line([(255, 262), (262, 196), (304, 168)], '#FFFFFF', 10)
    for k, (y, col) in enumerate(((520, '#6FA9DA'), (575, '#5590CB'), (635, '#4478B6'), (700, '#38639E'))):
        P = [(0, 768)] + [(x, y + 15 * math.sin(x / 1024 * TAU * (4 + k) + k * 1.3)) for x in range(0, 1033, 8)] + [(1032, 768)]; c.poly(P, col); c.line(P[1:-1], mix(col, '#FFFFFF', .5), 5)
        for q in range(9):
            X = q * 122 + k * 47 % 122; Y = y + 40
            for a in (26, 17, 8): c.arc(X, Y, a, 180, 360, mix(col, '#FFFFFF', .35), 3)
    for X, Y, k, q in ((118, 505, 64, '#F6C6D6'), (700, 330, 50, '#FCEDAA'), (640, 560, 56, '#AFE0C8')): packet(c, X, Y, k, q)
    im = np.asarray(c.out().convert('RGB'), float)
    for i in range(16):
        for j in range(12): im[j * 64:j * 64 + 64, i * 64:i * 64 + 64] *= r.uniform(.965, 1.02)
    im = Image.fromarray(np.clip(im, 0, 255).astype('uint8')).convert('RGBA'); d = ImageDraw.Draw(im)
    for i in range(0, 1025, 64): d.line([(i, 0), (i, 768)], (232, 236, 240, 255), 2)
    for j in range(0, 769, 64): d.line([(0, j), (1024, j)], (232, 236, 240, 255), 2)
    S['mural'] = im
    # 广场中心的石拼图案
    c = Cv(640, 640, '#EFE4D6'); c.ell(320, 320, 318, 318, '#E7D3C2'); c.ell(320, 320, 296, 296, '#F3EADB'); c.ell(320, 320, 270, 270, '#C9DCEA')
    for k in range(32):
        a = k / 32 * TAU; q = 292 if k % 2 else 286; c.line([(320 + 274 * math.cos(a), 320 + 274 * math.sin(a)), (320 + q * math.cos(a), 320 + q * math.sin(a))], '#B9A492', 3)
    for k in range(8):
        a = k / 8 * TAU; L = 262 if k % 2 == 0 else 190; w = .20 if k % 2 == 0 else .16
        for sg, col in ((1, '#F6EFE2'), (-1, '#A8C4DA')): c.poly([(320, 320), (320 + L * math.cos(a), 320 + L * math.sin(a)), (320 + 92 * math.cos(a + sg * w * 2.4), 320 + 92 * math.sin(a + sg * w * 2.4))], col)
    c.ell(320, 320, 118, 118, '#F3EADB', '#B9A492', 4); whale(c, 326, 330, 88, '#7FA3C6', '#F6F1E8')
    S['mosaic'] = c
    c = Cv(1024, 224, '#3F5F96'); c.rect(12, 12, 1000, 200, None, 12, '#9CC8EE', 4)
    c.text(512, 92, '潜川河堤公园', 104, '#FFFFFF', track=20); c.text(512, 178, 'QIANCHUAN RIVERSIDE PARK', 32, '#CFE4F5', track=7); S['parkname'] = c
    # 导览图：直接用场地数据画
    c = Cv(960, 640, '#FBF6EA'); c.rect(0, 0, 960, 70, '#3F5F96'); c.text(26, 36, '潜川河堤公园  导览图', 38, '#FFFFFF', 'lm'); c.text(934, 38, 'PARK MAP', 26, '#CFE4F5', 'rm')
    if planimg is not None: c.im.paste(planimg.resize((560 * 2, 520 * 2), Image.LANCZOS), (20 * 2, 92 * 2))
    c.rect(18, 90, 564, 524, None, 6, '#8E7A66', 4)
    pts = [('1', '荷花池 · 木栈桥', '#5DB3B4', (.225, .28)), ('2', '紫藤长廊', '#9680D4', (.165, .43)), ('3', '儿童游乐场', '#EF9FB8', (.215, .675)), ('4', '露天小剧场', '#F6A85E', (.525, .735)), ('5', '潜川灯塔', '#4C88CA', (.622, .495)),
           ('6', '临河石阶', '#8E93A8', (.800, .50)), ('7', '小码头', '#3FBF7F', (.925, .325)), ('8', '芦苇滩', '#B59A4A', (.925, .735)), ('9', '人行桥（维护中）', '#E2635F', (.80, .225))]
    for i, (k, t, col, (u, v)) in enumerate(pts):
        X, Y = 20 + 560 * u, 92 + 520 * v; c.ell(X, Y, 16, 16, col, '#FFFFFF', 3); c.text(X, Y - 1, k, 21, '#FFFFFF')
        y = 122 + i * 47; c.ell(618, y, 17, 17, col); c.text(618, y - 1, k, 22, '#FFFFFF'); c.text(646, y, t, 25, '#4A4662', 'lm')
    c.text(606, 566, '★ 你在这里：西门', 24, '#E2635F', 'lm'); c.text(606, 600, '堤顶看夕阳，记得往西看', 20, '#7A7090', 'lm', False); c.poly([(28, 340), (52, 352), (28, 364)], '#E2635F'); S['map'] = c
    # 维护中
    c = Cv(608, 416, '#FFFFFF')
    for y in (0, 376):
        c.rect(0, y, 608, 40, '#F9D568')
        for k in range(-1, 14): c.poly([(k * 48, y + 40), (k * 48 + 24, y + 40), (k * 48 + 54, y), (k * 48 + 30, y)], '#383B52')
    c.rect(0, 40, 608, 3, '#383B52'); c.rect(0, 373, 608, 3, '#383B52')
    c.text(392, 118, '维护中', 104, '#E2635F', track=6); c.text(392, 196, '潜川人行桥 暂停通行', 32, '#383B52'); c.line([(212, 228), (572, 228)], '#B3B6C4', 3)
    c.text(392, 262, '预计恢复时间：加载中……', 28, '#383B52'); c.text(392, 304, 'UNDER MAINTENANCE', 24, '#747A92', track=2); c.text(392, 342, '请从南、北两端道路绕行', 22, '#747A92', bold=False)
    c.poly([(58, 350), (72, 236), (134, 236), (148, 350)], '#4C88CA'); c.rect(56, 250, 94, 14, '#F9D568'); c.ell(108, 196, 44, 40, '#FBF0E4', '#383B52', 4)   # 鞠躬的小机器人
    c.rect(74, 190, 66, 26, '#383B52', 12); c.arc(94, 206, 9, 200, 340, '#8FE3FF', 4); c.arc(122, 206, 9, 200, 340, '#8FE3FF', 4); c.poly([(58, 176), (156, 176), (146, 146), (72, 146)], '#F9D568'); c.rect(50, 172, 114, 11, '#F6A85E', 5)
    c.rect(38, 262, 24, 74, '#FBF0E4', 10, '#383B52', 3); c.rect(146, 262, 24, 74, '#FBF0E4', 10, '#383B52', 3); S['maint'] = c
    c = Cv(352, 512, '#3A4660'); c.rect(0, 0, 352, 512, None, 0, '#D7AC80', 12); c.text(176, 58, '今日菜单', 46, '#FFF6DF'); c.line([(40, 94), (312, 94)], '#9CC8EE', 3)
    for i, (a, b) in enumerate((('美式', '12'), ('拿铁', '16'), ('樱花拿铁', '18'), ('冷萃', '18'), ('热可可', '14'), ('饭团', '8'))):
        y = 134 + i * 48; c.text(40, y, a, 30, '#FFFFFF' if i != 2 else '#F6C6D6', 'lm'); c.text(314, y, b, 32, '#F9D568', 'rm')
    c.line([(40, 412), (312, 412)], '#9CC8EE', 3); c.text(176, 438, '单位：token', 20, '#CFE4F5', bold=False); c.text(176, 474, '热的，刚刚命中。', 27, '#AFE0C8'); S['menu'] = c
    def cup(c, x, y, k, col='#FFFFFF'):
        c.rect(x - .42 * k, y - .22 * k, .84 * k, .62 * k, col, .16 * k); c.arc(x + .46 * k, y + .06 * k, .22 * k, 270, 90, col, .09 * k); c.rect(x - .56 * k, y + .46 * k, 1.12 * k, .09 * k, col, .04 * k)
        for dx in (-.2, 0, .2): c.line([(x + dx * k, y - .32 * k), (x + (dx + .06) * k, y - .44 * k), (x + (dx - .02) * k, y - .56 * k), (x + (dx + .05) * k, y - .68 * k)], col, .06 * k)
    c = Cv(576, 192, '#FBF8F2'); c.rect(8, 8, 560, 176, None, 20, '#EF9FB8', 6); c.ell(98, 96, 66, 66, '#EF9FB8'); cup(c, 94, 106, 66); c.text(366, 78, '缓存咖啡', 82, '#4B5068', track=4); c.text(366, 148, 'CACHE COFFEE', 32, '#E07E9C', track=5); S['logo'] = c
    c = Cv(224, 224, '#EF9FB8'); c.ell(112, 112, 111, 111, '#FBF8F2'); c.ell(112, 112, 98, 98, '#EF9FB8'); cup(c, 104, 122, 108); S['cup'] = c
    c = Cv(352, 112, '#4C88CA'); c.text(176, 46, '公共洗手间', 50, '#FFFFFF', track=4); c.text(176, 90, 'TOILET', 24, '#D3E7F6', track=8); S['wc'] = c
    def person(c, x, y, k, col, dress):
        c.ell(x, y - .74 * k, .17 * k, .17 * k, col)
        if dress: c.poly([(x - .10 * k, y - .52 * k), (x + .10 * k, y - .52 * k), (x + .36 * k, y + .22 * k), (x - .36 * k, y + .22 * k)], col); c.rect(x - .16 * k, y + .18 * k, .12 * k, .5 * k, col); c.rect(x + .04 * k, y + .18 * k, .12 * k, .5 * k, col)
        else: c.rect(x - .24 * k, y - .52 * k, .48 * k, .62 * k, col, .08 * k); c.rect(x - .18 * k, y, .16 * k, .68 * k, col); c.rect(x + .02 * k, y, .16 * k, .68 * k, col)
        for q in (-1, 1): c.line([(x + q * (.12 if dress else .24) * k, y - .46 * k), (x + q * .40 * k, y - .02 * k)], col, .10 * k)
    c = Cv(112, 144, '#4C88CA'); person(c, 56, 78, 78, '#FFFFFF', False); S['men'] = c
    c = Cv(112, 144, '#EF9FB8'); person(c, 56, 78, 78, '#FFFFFF', True); S['women'] = c
    c = Cv(112, 144, '#3FBF7F'); c.ell(52, 32, 11, 11, '#FFFFFF'); c.line([(52, 46), (54, 80), (78, 80), (88, 108)], '#FFFFFF', 11); c.line([(54, 60), (76, 60)], '#FFFFFF', 8); c.arc(54, 92, 27, 60, 250, '#FFFFFF', 8); S['access'] = c
    c = Cv(224, 288, '#FBF8F2'); c.rect(0, 0, 224, 62, '#EF9FB8'); c.text(112, 32, '儿童游乐场', 34, '#FFFFFF')
    for i, t in enumerate(('3 到 12 岁适用', '请大人陪着玩', '滑梯一次滑一个人', '雨天路滑先别爬', '日落后请回家')): c.ell(24, 88 + i * 32, 6, 6, '#9CC8EE'); c.text(38, 87 + i * 32, t, 20, '#4B5068', 'lm')
    whale(c, 106, 262, 21); S['playrule'] = c
    c = Cv(224, 304, '#3A4E7C'); c.ell(112, 152, 58, 58, '#F6A85E'); c.poly([(0, 150), (224, 150), (224, 304), (0, 304)], '#2F4068'); c.rect(40, 146, 144, 6, '#FCEDAA'); c.text(112, 30, '露天小剧场', 32, '#FFFFFF'); c.text(112, 66, '本 周 演 出', 18, '#FCEDAA'); c.rect(20, 84, 184, 2, '#5E76AE')
    for i, (a, b) in enumerate((('轻音部', '周五 17:30'), ('朗读会', '周六 16:00'), ('夕阳电影', '周日 18:30'))): c.text(18, 182 + i * 36, a, 22, '#FFFFFF', 'lm'); c.text(208, 182 + i * 36, b, 18, '#9CC8EE', 'rm')
    c.text(112, 288, '免费入座，带上外套', 15, '#D3E7F6', bold=False); S['theatre'] = c
    c = Cv(224, 224, '#F9D568'); c.rect(8, 8, 208, 208, None, 10, '#383B52', 6); c.poly([(112, 24), (184, 134), (40, 134)], '#383B52'); c.poly([(112, 42), (168, 126), (56, 126)], '#F9D568'); c.rect(107, 66, 10, 34, '#383B52', 4); c.ell(112, 112, 6, 6, '#383B52'); c.text(112, 160, '水深危险', 38, '#383B52'); c.text(112, 196, '请勿游泳', 24, '#E2635F'); S['danger'] = c
    c = Cv(224, 80, '#FFFFFF'); c.rect(0, 0, 224, 80, None, 0, '#E2635F', 6); c.text(112, 32, '救生圈', 34, '#E2635F', track=4); c.text(112, 62, '紧急时使用', 16, '#4B5068', bold=False); S['ring'] = c
    for k, t in (('light', '灯塔'), ('pond', '荷花池'), ('stage', '小剧场'), ('pier', '小码头'), ('wc', '洗手间'), ('play', '游乐场'), ('bridge', '人行桥')): S['dir_' + k] = arrow_text(t)
    b = '#E5A48E'; c = Cv(112, 224, b)
    for x in (30, 82): c.ell(x, 134, 21, 21, None, '#FFFFFF', 6)
    c.line([(30, 134), (46, 96), (74, 96), (56, 134), (30, 134)], '#FFFFFF', 6); c.line([(56, 134), (46, 96), (42, 84)], '#FFFFFF', 6); c.line([(82, 134), (72, 84), (86, 80)], '#FFFFFF', 6); c.line([(34, 83), (52, 83)], '#FFFFFF', 7); S['bike'] = c
    c = Cv(112, 192, b); c.text(56, 56, '慢', 76, '#FFFFFF'); c.text(56, 138, '行', 76, '#FFFFFF'); S['slow'] = c
    c = Cv(88, 176, '#FBF8F2'); c.rect(0, 0, 88, 44, '#4C88CA'); c.text(44, 22, '潜川', 26, '#FFFFFF'); c.text(44, 88, '3.2', 40, '#3A4E7C'); c.text(44, 130, 'km', 24, '#747A92'); S['km'] = c
    c = Cv(224, 56, '#FBF8F2'); c.text(118, 28, '小鲸号', 38, '#4C88CA', track=6); S['boat1'] = c
    c = Cv(224, 56, '#4C88CA'); c.text(118, 28, '饭团号', 38, '#FFFFFF', track=6); S['boat2'] = c
    c = Cv(256, 176, '#3A4E7C'); c.rect(8, 8, 240, 160, None, 8, '#9CC8EE', 3); c.text(128, 38, '今日日落', 26, '#FCEDAA'); c.text(128, 84, '18:21', 54, '#FFFFFF'); c.text(128, 130, '东南风 3 级', 22, '#AFE0C8'); c.text(128, 154, '适合散步', 16, '#D3E7F6', bold=False); S['sunset'] = c
    c = Cv(176, 60, '#4C88CA'); c.text(88, 24, '直饮水', 28, '#FFFFFF', track=3); c.text(88, 48, 'DRINKING WATER', 13, '#D3E7F6'); S['drink'] = c
    c = Cv(160, 48, '#FBF8F2'); c.rect(0, 0, 160, 48, None, 6, '#3FBF7F', 4); c.text(80, 23, '镜原 C·0408', 24, '#2F8F63'); S['plate'] = c
    c = Cv(128, 60, '#FBF8F2'); c.text(64, 20, '观景望远镜', 20, '#3A4E7C'); c.text(64, 44, '1 token / 3 分钟', 14, '#747A92', bold=False); S['scope'] = c
    for k, a in (('ging1', '#EF9FB8'), ('ging2', '#7FB2E2')):
        c = Cv(128, 128, '#FFFFFF')
        for i in range(4):
            for j in range(8):
                if j % 2 == 0: c.rect(i * 32, j * 16, 16, 16, a)
                else: c.rect(i * 32, j * 16, 16, 16, mix(a, '#FFFFFF', .5))
                if j % 2 == 0: c.rect(i * 32 + 16, j * 16, 16, 16, mix(a, '#FFFFFF', .5))
        S[k] = c
    c = Cv(176, 528, PALETTE['mint'])
    for i, (x, y) in enumerate(((58, 466), (58, 404), (28, 342), (88, 342), (58, 280), (28, 218), (88, 218), (58, 156))): c.rect(x, y, 60, 60, '#FBF8F2' if i % 2 else '#FCEDAA', 6, '#FFFFFF', 4); c.text(x + 30, y + 29, str(i + 1), 38, '#4C88CA' if i % 2 else '#F0937C')
    c.ell(88, 92, 56, 56, '#F6C6D6', '#FFFFFF', 5); c.text(88, 90, '到家', 34, '#E2635F'); S['hop'] = c
    c = Cv(320, 80, '#3F6CAE'); c.rect(4, 4, 312, 72, None, 8, '#DDB05A', 4); c.text(160, 38, '潜川灯塔', 46, '#FFFFFF', track=8); S['light'] = c
    c = Cv(176, 224, '#FFFDF6'); c.text(88, 28, '寻猫启事', 32, '#E2635F'); c.ell(88, 108, 40, 36, '#F6A85E'); c.poly([(52, 92), (58, 56), (82, 76)], '#F6A85E'); c.poly([(124, 92), (118, 56), (94, 76)], '#F6A85E'); c.ell(74, 104, 5, 7, '#383B52'); c.ell(102, 104, 5, 7, '#383B52'); c.poly([(84, 116), (92, 116), (88, 121)], '#E2635F')
    c.text(88, 164, '橘色 · 叫「饼干」', 18, '#4B5068'); c.text(88, 188, '常在小码头晒太阳', 17, '#4B5068', bold=False); c.text(88, 210, '（其实没丢，只是很忙）', 13, '#747A92', bold=False); S['cat'] = c
    c = Cv(96, 96, '#4C88CA'); c.ell(48, 48, 46, 46, '#FFFFFF'); c.ell(48, 48, 40, 40, '#4C88CA'); c.poly([(20, 48), (36, 34), (58, 38), (74, 32), (70, 48), (74, 64), (58, 58), (36, 62)], '#FFFFFF'); c.ell(34, 45, 3, 3, '#4C88CA'); S['fish'] = c
    c = Cv(640, 88, '#F6C6D6')
    for k in range(33): c.poly([(k * 20, 0), (k * 20 + 20, 0), (k * 20 + 10, 12)], '#FFFFFF')
    c.text(320, 50, '放学后，来听一首再回家', 44, '#4B5068', track=2); S['banner'] = c
    c = Cv(128, 128, '#9FB6CE')
    for i in range(8):
        for j in range(8): v = np.random.default_rng(i * 9 + j).uniform(-.10, .16); q = mix('#C9DBEA', '#FFFFFF' if v > 0 else '#7F9FC0', abs(v) * 2.4); c.rect(i * 16 + .8, j * 16 + .8, 14.4, 14.4, q, 2)
    S['wtile'] = c
    c = Cv(112, 112, '#FBF8F2'); packet(c, 56, 52, 78); S['packet'] = c
    c = Cv(320, 88, '#FBF8F2'); c.rect(5, 5, 310, 78, None, 8, '#4C88CA', 4); c.text(160, 36, '小码头', 42, '#3A4E7C', track=10); c.text(160, 70, 'PIER · 租船暂停', 17, '#747A92'); S['pier'] = c
    c = Cv(320, 88, '#5E6C90'); c.rect(5, 5, 310, 78, None, 6, '#DDB05A', 3); c.text(160, 42, '潜川人行桥', 44, '#FCEDAA', track=4); S['bridge'] = c
    c = Cv(224, 288, '#FBF8F2'); c.rect(0, 0, 224, 58, '#4C88CA'); c.text(112, 30, '健身步骤', 34, '#FFFFFF')
    for i, t in enumerate(('先热身五分钟', '每样做两组', '量力而行', '做完喝点水', '明天还来')): c.text(24, 88 + i * 38, str(i + 1), 26, '#F0937C', 'lm'); c.text(52, 88 + i * 38, t, 22, '#4B5068', 'lm')
    S['fit'] = c
    c = Cv(128, 128, '#F5EAD7'); c.ell(64, 64, 58, 58, None, '#E2635F', 5); c.text(64, 44, '潜川', 30, '#E2635F'); c.text(64, 82, '纪念章', 24, '#E2635F'); S['stamp'] = c
    sheet = Image.new('RGBA', (2048, 2048), rgb('#CFCAD6') + (255,))
    assert set(S) == set(SIGN), set(S) ^ set(SIGN)
    for k, v in S.items():
        im = v if isinstance(v, Image.Image) else v.out(); x, y, w, h = RECT['sign'][k]; assert abs(im.size[0] / im.size[1] - w / h) < .01, (k, im.size)
        im = im.resize((w, h), Image.LANCZOS) if im.size != (w, h) else im
        for g in (4, 3, 2, 1): sheet.paste(im.resize((w + 2 * g, h + 2 * g)), (x - g, y - g))
        sheet.paste(im, (x, y))
    return sheet.convert('RGB')


# ---------------------------------------------------------------- 植物
def lean(c, x, a, l, bend=0., m=.07):
    """叶尖会伸出格子的，把倾角和弯度一起收小，让叶尖落在边内（每片落点不同，不排成一列）。"""
    k = (x * .37 + l * .113) % 1 * .16 + m; lo, hi = c.w * k, c.w * (1 - k); t = x + l * math.sin(a + bend); q = min(max(t, lo), hi)
    if q == t: return a, bend
    n = math.asin(max(-1., min(1., (q - x) / l))); return (a / (a + bend) * n, bend / (a + bend) * n) if abs(a + bend) > 1e-3 else (n, 0.)


def blade(c, x, y, a, l, w, col, bend=.25, hi=None):
    """一片草叶：根 (x,y)，角度 a（向上为 0），长 l。"""
    a, bend = lean(c, x, a, l, bend)
    P, L, R = [], [], []
    for t in np.linspace(0, 1, 9):
        q = a + bend * t * t * 2; X = x + l * t * math.sin(a + bend * t); Y = y - l * t * math.cos(a + bend * t); e = w * (1 - t ** 1.7) * (.55 + .9 * min(t * 3, 1) * .5)
        L.append((X - e * math.cos(q), Y - e * math.sin(q))); R.append((X + e * math.cos(q), Y + e * math.sin(q))); P.append((X, Y))
    c.poly(L + R[::-1], col)
    if hi: c.line(P[1:7], hi, max(1, w * .28))
    return P[-1]


class Plant(Cv):
    """画草木的画布：伸到格子边上的笔画往里收，不会被切成一条直边。tb=True 时上下也收。"""
    def __init__(s, w, h, tb=False): super().__init__(w, h); s.tb = tb

    @staticmethod
    def fold(v, n, m=.72, e=.965):
        u = v / n * 2 - 1; a = abs(u); return v if a <= m else n / 2 * (1 + math.copysign(m + (e - m) * math.tanh((a - m) / (e - m)), u))

    def at(s, x, y): return s.fold(x, s.w), s.fold(y, s.h) if s.tb else y
    def q(s, p): return super().q([s.at(*a) for a in p])
    def ell(s, x, y, rx, ry, col, line=None, lw=0): return super().ell(*s.at(x, y), rx, ry, col, line, lw)


def plume(c, x, y, a, sd, L, r, cols):
    """芦苇穗：一条往一边垂的主轴，细枝顺着主轴往前长；背光一侧深，迎光一侧浅。"""
    s = np.linspace(0, 1, 30); X = x + L * (math.sin(a) * s + sd * .36 * s ** 2.2); Y = y - L * (math.cos(a) * s - .30 * s ** 2.6); T = np.arctan2(np.gradient(X), -np.gradient(Y)); U = r.uniform
    c.line(list(zip(X, Y)), cols[0], 3)
    for n, wide, tone in ((44, 1., 0), (46, .78, 1), (26, .46, 2)):
        for j in range(n):
            t = (j + U(0, 1)) / n * .95; i = int(t * 29); sg = (sd if j % 2 else -sd) if tone < 2 else -sd
            leafshape(c, X[i], Y[i], T[i] + sg * wide * (.66 - .36 * t) * U(.5, 1.05), L * (.32 - .17 * t) * U(.75, 1.1) * min(1, .55 + t * 4), L * .021, mix(cols[tone], cols[0], .55 if sg == sd and tone else 0))


def leafshape(c, x, y, a, l, w, col, vein=None):
    d = (math.sin(a), -math.cos(a)); n = (-d[1], d[0]); t = np.linspace(0, 1, 10); e = np.sin(t ** .8 * PI) * w
    c.poly([(x + d[0] * l * u + n[0] * q, y + d[1] * l * u + n[1] * q) for u, q in zip(t, e)] + [(x + d[0] * l * u - n[0] * q, y + d[1] * l * u - n[1] * q) for u, q in zip(t[::-1], e[::-1])], col)
    if vein: c.line([(x + d[0] * l * .08, y + d[1] * l * .08), (x + d[0] * l * .86, y + d[1] * l * .86)], vein, max(1, w * .16))


def leaves():
    S = {}; r = np.random.default_rng(41); U = r.uniform; pick = lambda *a: a[int(r.integers(len(a)))]; near = lambda x, w: x + w * (U(-1, 1) + U(-1, 1)) / 2          # 中间密两边稀，不会撒到格子外
    for k, cols in (('wist1', ('#8E74CE', '#A78BE0', '#BFA6EE', '#D9C8F8', '#EFE6FF')), ('wist2', ('#C78FC6', '#DDA6D8', '#EBBFE4', '#F6D9F0', '#FFF0FB'))):
        c = Cv(160, 576); c.line([(80, 0), (80, 520)], '#8FB56A', 3)
        for i in range(330):
            t = (i / 330) ** .86; y = 14 + t * 545; w = 62 * (1 - t) ** .72 * (.55 + .45 * min(1, t * 7)) + 4; x = 80 + U(-1, 1) * w; q = (11.5 - 6.5 * t) * U(.8, 1.15); d = abs(x - 80) / (w + 1)
            col = cols[min(4, int(d * 1.6 + U(0, 1.9) + t * .8))]; a = U(-.6, .6); c.ell(x, y, q, q * .82, col); c.ell(x - q * .25, y - q * .3, q * .5, q * .38, mix(col, '#FFFFFF', .42))
            if U() < .25: c.ell(x + q * .3, y + q * .25, q * .3, q * .26, mix(col, '#5B3F9E', .35))
        S[k] = c
    c = Plant(512, 384, True)
    for i in range(24):
        x, y = U(60, 450), U(60, 330); a = U(-PI, PI); L = U(80, 130); g = pick('#6FAE5A', '#86C25F', '#9BD070', '#5E9E58')
        for j in range(6):
            t = j / 5; X, Y = x + math.sin(a) * L * t, y - math.cos(a) * L * t
            for sg in (-1, 1): leafshape(c, X, Y, a + sg * (1.15 - .35 * t), 34 - 8 * t, 8.5, g, mix(g, '#FFFFFF', .28))
        leafshape(c, x + math.sin(a) * L, y - math.cos(a) * L, a, 34, 9, g, mix(g, '#FFFFFF', .28))
    S['wistleaf'] = c
    c = Plant(256, 576)
    for i in range(5):
        x = 40 + i * 44; L = U(380, 560); P = [(x + 16 * math.sin(t * 6 + i), t * L) for t in np.linspace(0, 1, 30)]; c.line(P, '#6E9A56', 3)
        for j, (X, Y) in enumerate(P[1:]):
            for _ in range(2): g = pick('#5E9E58', '#74B35C', '#8CC66A', '#4F8E55'); leafshape(c, X, Y, PI + U(-1.3, 1.3), U(24, 40), U(9, 14), g, mix(g, '#FFFFFF', .3))
    S['vine'] = c
    for k, cols in (('tuft1', ('#86BA5E', '#95C669', '#A6D274', '#C0E48E')), ('tuft2', ('#7FB35C', '#95C669', '#B3DB80', '#CDEB9C'))):
        c = Plant(384, 224)
        for i in range(64): x = near(192, 158); g = cols[min(3, i // 16)]; blade(c, x, 224, (x - 192) / 330 + r.normal(0, .16), U(90, 200) * (1 - abs(x - 192) / 330), U(4.5, 7.5), g, U(-.35, .35), mix(g, '#FFFFFF', .22) if i > 40 else None)
        S[k] = c
    c = Plant(256, 448)
    for i in range(40): g = ('#6FA552', '#86BA5E', '#A0CC70', '#C2E28E')[min(3, i // 10)]; x = near(128, 78); blade(c, x, 448, (x - 128) / 260 + r.normal(0, .13), U(220, 425), U(4, 7), g, U(-.4, .4), mix(g, '#FFFFFF', .25) if i > 24 else None)
    S['tall'] = c
    for k, n in (('reed1', 6), ('reed2', 5)):
        c = Plant(256, 832)
        for i in range(24): g = ('#7E9F58', '#94B264', '#B3C878', '#CBD98E')[min(3, i // 6)]; x = near(128, 76); blade(c, x, 832, (x - 128) / 420 + r.normal(0, .10), U(300, 600), U(5, 8.5), g, U(-.5, .5), mix(g, '#FFFFFF', .22))
        for i in range(n):
            f = (i + U(.3, .7)) / n; sd = 1 if k == 'reed1' else -1; X = 128 + sd * (118 * f - 86); x = 128 + (X - 128) * .62 - sd * 12; L = 545 + 125 * ((i * .618 + .3) % 1); a = math.asin((X - x) / L); X, Y = x + L * math.sin(a), 832 - L * math.cos(a); c.line([(x, 832), (X, Y)], '#B9A866', 4)
            for t in (.34, .50, .66): b = pick(-1, 1); g = pick('#94B264', '#B3C878', '#A5BD6B'); blade(c, x + L * t * math.sin(a), 832 - L * t * math.cos(a), a + b * U(.35, .6), U(95, 150), U(4, 6), g, b * U(.3, .6), mix(g, '#FFFFFF', .22))
            plume(c, X, Y, a, sd, U(138, 168), r, (('#B27A40', '#E4AE6C', '#F9D08C'), ('#BC874B', '#ECBB7B', '#FCDA9F'))[i % 2])
        S[k] = c
    c = Plant(192, 704)
    for i in range(18): g = ('#5F9A58', '#78B060', '#97C872')[min(2, i // 6)]; x = near(96, 52); blade(c, x, 704, (x - 96) / 320 + r.normal(0, .07), U(360, 640), U(5, 8), g, U(-.22, .22), mix(g, '#FFFFFF', .22))
    for x, a, L in ((80, -.05, 560), (112, .06, 500), (98, .01, 610)): X, Y = x + L * math.sin(a), 704 - L * math.cos(a); c.line([(x, 704), (X, Y - 34)], '#86A55C', 5); c.rect(X - 9, Y, 18, 78, '#9A6A48', 9); c.rect(X - 6, Y + 5, 5, 62, '#BD8C62', 3)
    S['cattail'] = c
    for k in ('rape1', 'rape2'):
        c = Plant(320, 416)
        for i in range(30): g = pick('#6FA552', '#86BA5E', '#7DB46A'); x = near(160, 112); leafshape(c, x, U(330, 416), U(-1.1, 1.1), U(50, 90), U(9, 15), g, mix(g, '#FFFFFF', .25))
        for i in range(17):
            x = near(160, 118); L = U(210, 370); a = lean(c, x, (x - 160) / 420 + r.normal(0, .07), L, 0., .12)[0]; X, Y = x + L * math.sin(a), 416 - L * math.cos(a); c.line([(x, 416), (X, Y)], '#8DBB62', 4)
            for j in range(4): t = U(.35, .75); leafshape(c, x + L * t * math.sin(a), 416 - L * t * math.cos(a), a + pick(-1, 1) * U(.6, 1.1), U(22, 40), U(5, 8), '#86BA5E')
            for j in range(26): u, v = r.normal(0, 13), r.normal(0, 15); q = U(4.5, 7.5); col = pick('#F9D94E', '#FBE373', '#F4C93C', '#FDEE9C'); c.ell(X + u, max(Y + v + 6, 8), q, q * .85, col)
        S[k] = c
    for k, cols in (('daisy', ('#FFFFFF', '#FBEFF4', '#FFFFFF')), ('bloom', ('#F6A8C0', '#F9D568', '#FFFFFF', '#C2A8EA', '#F0937C'))):
        c = Plant(320, 208)
        for i in range(46): g = pick('#7FB35C', '#95C669', '#A6D274'); x = near(160, 138); blade(c, x, 208, r.normal(0, .35), U(50, 125), U(4, 6.5), g, U(-.4, .4))
        for i in range(17):
            x, y, q = near(160, 126), U(24, 130), U(10, 15); c.line([(x + U(-8, 8), 208), (x, y)], '#86BA5E', 3); col = pick(*cols)
            for j in range(7): a = j / 7 * TAU + i; c.ell(x + math.cos(a) * q * .72, y + math.sin(a) * q * .56, q * .46, q * .38, mix(col, '#B9A0D0', .12 if j > 3 else 0))
            c.ell(x, y, q * .36, q * .30, '#F6B73C')
        S[k] = c
    c = Cv(352, 352); q = [(176 + 170 * (1 + .03 * math.sin(a * 9)) * math.cos(a), 176 + 170 * (1 + .03 * math.cos(a * 7)) * math.sin(a)) for a in np.linspace(.12, TAU - .12, 60)] + [(196, 176)]
    c.poly(q, '#6CB586'); c.poly([(176 + (x - 176) * .93, 176 + (y - 176) * .93) for x, y in q], '#7CC291'); c.ell(176, 176, 62, 62, '#8ECD9C')
    for i in range(15): a = .28 + i * (TAU - .56) / 14; c.line([(176 + 16 * math.cos(a), 176 + 16 * math.sin(a)), (176 + 150 * math.cos(a), 176 + 150 * math.sin(a))], '#A9DDB2', 4)
    c.ell(176, 176, 13, 13, '#C4EBC6'); S['lotus'] = c
    c = Cv(384, 384)
    for i in range(230): g = ('#5E9E58', '#74B35C', '#8CC66A', '#A9D982')[min(3, i // 58)]; a, q = U(0, TAU), U(0, 1) ** .6 * 150; leafshape(c, 192 + q * math.cos(a), 192 + q * math.sin(a), U(-PI, PI), U(26, 42), U(9, 14), g, mix(g, '#FFFFFF', .3))
    S['leaves'] = c
    c = Plant(512, 512, True)      # 落花：中间密，边上散
    for i in range(250): a, q = U(0, TAU), U(0, 1) ** .68 * 238; g = pick('#F7BACD', '#FAD3DF', '#F09DB9', '#FFE3EB', '#F4AEC5'); leafshape(c, 256 + q * math.cos(a), 256 + q * math.sin(a), U(-PI, PI), U(14, 22), U(6, 9.5), g)
    S['petals'] = c
    c = Plant(256, 176)
    for i in range(44):
        x = near(128, 104); y = U(60, 160); g = pick('#7FB86A', '#95CB76', '#6CA85E'); c.line([(x, 176), (x, y)], '#86BA5E', 3)
        for j in range(3): a = j / 3 * TAU + U(0, 1); c.ell(min(max(x + 9 * math.cos(a), 12), 244), y + 7 * math.sin(a), 9.5, 7.5, g)
    S['clover'] = c
    sheet = Image.new('RGBA', (2048, 2048), (0, 0, 0, 0)); assert set(S) == set(LEAF), set(S) ^ set(LEAF)
    for k, v in S.items(): sheet.paste(v.out(), RECT['leaf'][k][:2])
    a = np.asarray(sheet).copy(); far = a[..., 3] < 90          # 透明处填最近的叶色，免得边缘发黑
    i = ndimage.distance_transform_edt(far, return_distances=False, return_indices=True); a[..., :3] = a[i[0], i[1], :3]
    a[..., :3] = a[..., :3] & 0xFC; a[..., 3] = np.where(a[..., 3] < 24, 0, np.where(a[..., 3] > 232, 255, a[..., 3] & 0xF0))
    return Image.fromarray(a)


def make(out, planimg=None, only=None):
    """画全部贴图，返回 {文件: (边长, 字节)}。颜色少的存成 256 色。"""
    out = Path(out); out.mkdir(parents=True, exist_ok=True); rep = {}
    jobs = dict(palette=t_palette, grass=t_grass, pave=t_pave, brick=t_brick, bike=t_bike, sand=t_sand, water=t_water, window=t_window, stone=t_stone, wood=t_wood, sign=lambda: signs(planimg), leaf=leaves)
    for k, f in jobs.items():
        if only and k not in only: continue
        im = f(); p = out / f'{k}.png'
        if k not in ('leaf', 'palette', 'sign'): im = im.quantize(256, Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
        if k == 'sign': im = Image.fromarray(np.asarray(im) & 0xFC)
        im.save(p, optimize=True); rep[p.name] = (im.size, p.stat().st_size)
    return rep


if __name__ == '__main__':
    import sys, time
    t = time.time(); print(make(sys.argv[1], None, sys.argv[2:] or None), round(time.time() - t, 1))
