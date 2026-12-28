"""云端回廊的全部贴图，程序绘制（PIL + numpy），随机种子固定。

每张图一个函数，返回 PIL 图；图集里各块的位置写进 RECT（UV，左下原点）。
"""
import math, random, sys, json
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops
from scipy import ndimage as ndi

SANS_B = '/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc'
SANS = '/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'
SERIF_B = '/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc'
SERIF = '/usr/share/fonts/opentype/noto/NotoSerifCJK-Regular.ttc'

LILAC = '#8E7FC8'; SILVER = '#C8CAD4'; GOLD = '#E3B95C'; INK = '#4A4070'; WHITE = '#FBFAFE'; PEARL = '#E2E1EC'
_fonts = {}


def font(path, size):
    k = (path, int(size))
    if k not in _fonts: _fonts[k] = ImageFont.truetype(path, int(size), index=2)      # 2 = 简体中文
    return _fonts[k]


def rgb(h):
    if isinstance(h, tuple): return h
    h = h.lstrip('#'); return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def mix(a, b, t):
    a, b = rgb(a), rgb(b); return tuple(int(round(x + (y - x) * t)) for x, y in zip(a, b))


def noise(shape, scale, seed, octaves=3):
    """四边无缝的低频噪声，0..1。"""
    rs = np.random.RandomState(seed); out = np.zeros(shape)
    for o in range(octaves):
        s = scale / 2 ** o
        n = ndi.gaussian_filter(rs.rand(*shape), s, mode='wrap'); n = (n - n.mean()) / (n.std() + 1e-9)
        out += n / 2 ** o
    out = (out - out.min()) / (out.max() - out.min()); return out


def vgrad(w, h, stops):
    """竖直渐变，stops = [(位置 0 顶..1 底, 颜色)]。"""
    ys = np.linspace(0, 1, h); ps = [s[0] for s in stops]; cs = np.array([rgb(s[1]) for s in stops], float)
    col = np.stack([np.interp(ys, ps, cs[:, i]) for i in range(3)], 1)
    return np.repeat(col[:, None, :], w, 1)


def to_img(a): return Image.fromarray(np.clip(a + .5, 0, 255).astype(np.uint8))


def text(d, xy, s, f, fill, anchor='mm', **k): d.text(xy, s, font=f, fill=fill, anchor=anchor, **k)


def fit_text(d, box, s, path, fill, pad=.12, maxsize=999, spacing=0):
    """把一行字放进框里，尽量大。"""
    x0, y0, x1, y1 = box; w = (x1 - x0) * (1 - 2 * pad); h = (y1 - y0) * (1 - 2 * pad)
    size = min(maxsize, h * 1.02)
    while size > 6:
        f = font(path, size); b = d.textbbox((0, 0), s, font=f, anchor='mm')
        if b[2] - b[0] <= w and b[3] - b[1] <= h: break
        size -= 1
    text(d, ((x0 + x1) / 2, (y0 + y1) / 2), s, f, fill)


def smooth_poly(pts, n=14, closed=True):
    """Catmull-Rom 平滑曲线。"""
    P = [np.array(p, float) for p in pts]; out = []; m = len(P)
    rng = range(m) if closed else range(m - 1)
    for i in rng:
        p0, p1, p2, p3 = (P[(i - 1) % m], P[i], P[(i + 1) % m], P[(i + 2) % m]) if closed else \
            (P[max(i - 1, 0)], P[i], P[i + 1], P[min(i + 2, m - 1)])
        for k in range(n):
            t = k / n
            out.append(tuple(.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3)))
    if not closed: out.append(tuple(P[-1]))
    return out


# ---------------------------------------------------------------- 云
def puffs(h, w, circles, light=(-.45, .72, .53), wrap=False):
    """一堆球的并集：返回 (遮罩, 亮度 0..1)。当成正投影的球来打光，就是动画里那种一团一团的积云。"""
    hz = np.full((h, w), -1.0, np.float32); nx = np.zeros((h, w), np.float32); ny = np.zeros((h, w), np.float32); nz = np.zeros((h, w), np.float32)
    lx, ly, lz = np.array(light) / np.linalg.norm(light)
    offs = [(0, 0)] if not wrap else [(dx, dy) for dx in (-w, 0, w) for dy in (-h, 0, h)]
    for x, y, r, z in circles:
        for ox, oy in offs:
            cx, cy = x + ox, y + oy
            x0, x1 = max(0, int(cx - r)), min(w, int(cx + r) + 2); y0, y1 = max(0, int(cy - r)), min(h, int(cy + r) + 2)
            if x0 >= x1 or y0 >= y1: continue
            yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
            dx = (xx - cx) / r; dy = (yy - cy) / r; d2 = dx * dx + dy * dy
            s = np.sqrt(np.clip(1 - d2, 0, 1)); hh = np.where(d2 < 1, z + s * r, -1)
            sub = hz[y0:y1, x0:x1]; k = hh > sub
            sub[k] = hh[k]; nx[y0:y1, x0:x1][k] = dx[k]; ny[y0:y1, x0:x1][k] = -dy[k]; nz[y0:y1, x0:x1][k] = s[k]
    lit = nx * lx + ny * ly + nz * lz
    return (hz > -.5).astype(np.float32), lit


def cumulus(rs, cx, base, width, height, k=1.0):
    """一朵积云的球：底平、顶鼓。"""
    out = []; n = max(5, int(9 * k))
    for i in range(n):
        t = (i + .5) / n * 2 - 1; r = height * (.30 + .22 * (1 - t * t)) * rs.uniform(.85, 1.15)
        x = cx + t * width / 2; top = base - height * (1 - t * t) ** .7 * rs.uniform(.75, 1.0)
        y = base - r * .4
        while y > top + r * .6:
            out.append((x + rs.uniform(-.2, .2) * r, y, r, rs.uniform(0, r * .4))); y -= r * rs.uniform(.55, .85); r *= .9
        out.append((x, top + r * .8, r, rs.uniform(0, r * .5)))
    big = list(out)
    for x, y, r, z in big:
        for _ in range(int(3 * k)):
            a = rs.uniform(math.pi * .95, math.pi * 2.05); q = r * rs.uniform(.28, .5)
            out.append((x + math.cos(a) * r * .86, y + math.sin(a) * r * .86, q, z + r * .3))
    return out


def shade_cloud(rgb_, mask, lit, pal, t1=.62, t2=.16, soft=.05, alpha=1.0):
    """三段平涂上色，叠到底图上。pal = 亮、中、暗。"""
    a, b, c = (np.array(rgb(x), float) for x in pal)
    s1 = np.clip((lit - t1) / soft + .5, 0, 1)[..., None]; s2 = np.clip((lit - t2) / soft + .5, 0, 1)[..., None]
    col = c * (1 - s2) + b * s2; col = col * (1 - s1) + a * s1
    m = (mask * alpha)[..., None] if np.ndim(alpha) else mask[..., None] * alpha
    return rgb_ * (1 - m) + col * m


def down(a, k): return a.reshape(a.shape[0] // k, k, a.shape[1] // k, k, -1).mean((1, 3))


def sky_pane(w, h, seed, top='#7FB4EA', mid='#BBDCF7', low='#F3EEFB', base=.80):
    """拱窗里的一幅天：蓝天、积云、云海。"""
    k = 2; W, H = w * k, h * k; rs = np.random.RandomState(seed)
    im = vgrad(W, H, [(0, top), (.45, mid), (base, low), (1, '#E6DFF5')])
    for layer, (n, hh, pal, y) in enumerate([(3, .10, ('#F4F7FE', '#DDE6F8', '#C9D5F1'), .62), (3, .24, ('#FFFFFF', '#E9EBFA', '#C6C6EA'), .78), (4, .16, ('#FFFFFF', '#ECE8F8', '#CDC6E8'), .97)]):
        for i in range(n):
            cx = W * ((i + rs.uniform(.1, .9)) / n); b = H * (y + rs.uniform(-.03, .03))
            m, l = puffs(H, W, cumulus(rs, cx, b, W * rs.uniform(.5, .9), H * hh * rs.uniform(.7, 1.15)), wrap=False)
            fade = np.clip((b + H * .02 - np.arange(H)) / (H * .05), 0, 1)[:, None]
            im = shade_cloud(im, m * fade, l, pal)
    return to_img(down(im, k))


def floor():
    """两格见方（13.2 米）一循环的抛光石地：映着天和云，石板之间每块倒影略有错位，菱形嵌金。"""
    S = 1024; rs = np.random.RandomState(11)                                # 倒影本来就是糊的，先在半分辨率里算
    im = np.zeros((S, S, 3)); n1 = noise((S, S), 130, 3, 2)
    a, b = np.array(rgb('#DCE7F7'), float), np.array(rgb('#EDEBF7'), float)
    im[:] = a * (1 - n1[..., None]) + b * n1[..., None]
    circ = []
    for i in range(9):
        c = cumulus(rs, rs.uniform(0, S), rs.uniform(0, S), rs.uniform(260, 450), rs.uniform(100, 190), 1.0)
        circ.append(c)
    for c in circ:
        m, l = puffs(S, S, [(x, S - y, r, z) for x, y, r, z in c], light=(-.4, -.75, .5), wrap=True)     # 倒影：上下颠倒
        m = ndi.gaussian_filter(m, 2.5, mode='wrap'); l = ndi.gaussian_filter(l, 2, mode='wrap')
        im = shade_cloud(im, m, l, ('#FFFFFF', '#F2F1FB', '#DAD9F0'), soft=.25, alpha=.82)
    im = ndi.gaussian_filter1d(im, 2.5, axis=0, mode='wrap'); S = 2048
    im = ndi.zoom(im, (2, 2, 1), order=1, mode='grid-wrap', grid_mode=True)
    # 石板
    T = 256; out = im.copy()
    for i in range(8):
        for j in range(8):
            dx, dy = rs.randint(-9, 10, 2); br = 1 + rs.uniform(-.016, .012)
            sub = np.roll(np.roll(im, dx, 1), dy, 0)[j * T:(j + 1) * T, i * T:(i + 1) * T] * br
            yy, xx = np.mgrid[0:T, 0:T] / T
            sheen = np.clip(1 - np.abs((xx + yy) - rs.uniform(.6, 1.4)) / .20, 0, 1) * rs.uniform(1, 4)
            out[j * T:(j + 1) * T, i * T:(i + 1) * T] = sub + sheen[..., None]
    img = to_img(out); d = ImageDraw.Draw(img)
    for i in range(8):
        p = i * T
        for o, c in ((0, '#BDBBD6'), (1, '#C9C7DF'), (2, '#FFFFFF')):
            d.line([(p + o, 0), (p + o, S)], fill=rgb(c)); d.line([(0, p + o), (S, p + o)], fill=rgb(c))
    big = Image.new('RGB', (S, S)); big.paste(img)
    d = ImageDraw.Draw(big)
    def dia(cx, cy, r, c):
        for ox in (-S, 0, S):
            for oy in (-S, 0, S): d.polygon([(cx + ox, cy + oy - r), (cx + ox + r, cy + oy), (cx + ox, cy + oy + r), (cx + ox - r, cy + oy)], fill=rgb(c))
    for i in range(0, 8, 2):
        for j in range(0, 8, 2):
            big_one = (i + j) % 4 == 0
            r = 34 if big_one else 20
            dia(i * T + 1, j * T + 1, r + 5, GOLD); dia(i * T + 1, j * T + 1, r, '#F7F5FC'); dia(i * T + 1, j * T + 1, r * .62, '#A99BDA' if big_one else '#C9CBDA')
    return big


# ---------------------------------------------------------------- 饰条
TRIM = {}


def trim():
    """横向无缝的饰条图：一整幅宽 = 6.6 米。构件按名字取其中一条，竖向撑满。"""
    W, Hh = 2048, 2048; img = Image.new('RGB', (W, Hh), rgb(WHITE)); y = [0]
    def strip(name, h, a):
        a = np.asarray(a, float); assert a.shape[0] == h, name
        img.paste(to_img(a), (0, y[0])); TRIM[name] = (1 - (y[0] + h - 2) / Hh, 1 - (y[0] + 2) / Hh); y[0] += h
    def brush(a, amt, seed, sx=90, sy=10):
        n = ndi.gaussian_filter(np.random.RandomState(seed).rand(*a.shape[:2]), (sy, sx), mode='wrap'); n = (n - n.mean()) / n.std()
        return a + n[..., None] * amt
    def edges(a, top=5, bot=6, hi='#FFFFFF', lo='#CFC9E6'):
        for i in range(top): a[i] = a[i] * (i / top) + np.array(rgb(hi), float) * (1 - i / top)
        for i in range(bot): a[-1 - i] = a[-1 - i] * (i / bot) + np.array(rgb(lo), float) * (1 - i / bot)
        return a
    strip('white', 352, edges(brush(vgrad(W, 352, [(0, '#FEFDFF'), (.55, '#F8F6FC'), (.86, '#EFECF8'), (1, '#E2DDF1')]), 1.0, 1)))
    strip('pearl', 192, edges(brush(vgrad(W, 192, [(0, '#D6D4E6'), (.12, '#E4E3EF'), (1, '#DAD8E9')]), 1.2, 2), 4, 4, '#C4C0DC', '#F2F0FA'))
    # 云纹金线腰线
    k = 3; b = Image.new('RGB', (W * 1, 160 * 1), rgb('#F7F5FC')); B = Image.new('RGB', (W * k, 160 * k), rgb('#F7F5FC')); d = ImageDraw.Draw(B)
    for yy in (10, 144): d.rectangle([0, yy * k, W * k, (yy + 5) * k], fill=rgb(GOLD)); d.rectangle([0, (yy + 5) * k, W * k, (yy + 7) * k], fill=rgb('#B98E45'))
    n = 8; q = W * k / n
    for i in range(n):
        c = (i + .5) * q
        text(d, (c, 72 * k), '∞', font(SANS_B, 150 * k), rgb('#A899DB'))
        e = i * q
        for s in (-1, 1):
            d.line([(e + s * 14 * k, 80 * k), (e + s * 52 * k, 80 * k)], fill=rgb(GOLD), width=3 * k)
        d.polygon([(e, 66 * k), (e + 12 * k, 80 * k), (e, 94 * k), (e - 12 * k, 80 * k)], fill=rgb(LILAC))
    d.polygon([(W * k, 66 * k), (W * k + 12 * k, 80 * k), (W * k, 94 * k), (W * k - 12 * k, 80 * k)], fill=rgb(LILAC))
    strip('frieze', 160, np.asarray(B.resize((W, 160), Image.LANCZOS), float))
    # 齿饰
    a = vgrad(W, 96, [(0, '#FFFFFF'), (.3, '#F4F2FA'), (.32, '#DAD5EC'), (1, '#E9E6F4')]); xs = np.arange(W) % 64
    for i in range(30, 80):
        a[i, xs < 40] = np.array(rgb('#FBFAFE')); a[i, (xs >= 40) & (xs < 46)] = np.array(rgb('#C5BEE0'))
    a[80:84, xs < 46] = np.array(rgb('#C5BEE0')); strip('dentil', 96, a)
    # 踢脚石
    v = noise((160, W), 26, 9, 4); a = vgrad(W, 160, [(0, '#CFCDE0'), (1, '#BDBAD4')]); vein = np.exp(-((v - .5) / .012) ** 2)
    a += vein[..., None] * 24; a[0:9] = np.array(rgb(GOLD)); a[9:12] = np.array(rgb('#B98E45')); a[12:16] = np.array(rgb('#E6E4F0')); strip('marble', 160, a)
    a = vgrad(W, 128, [(0, '#B3A6E0'), (.06, '#9C8ED3'), (.5, '#8E7FC8'), (.94, '#7D6DBB'), (1, '#6B5BA9')]); strip('lilac', 128, brush(a, .9, 5))
    a = vgrad(W, 96, [(0, '#FFF3C9'), (.18, '#F6D98E'), (.5, '#E3B95C'), (.8, '#C9974A'), (1, '#A87838')]); strip('gold', 96, brush(a, 1.6, 6, 40, 2))
    a = vgrad(W, 96, [(0, '#FBFBFE'), (.25, '#DDDFE9'), (.55, '#C8CAD4'), (.85, '#A9ABC0'), (1, '#9193AD')]); strip('silver', 96, brush(a, 1.2, 7, 40, 2))
    a = vgrad(W, 96, [(0, '#E3DDF6'), (.5, '#CDC3EC'), (1, '#B5A8DF')]); strip('mist', 96, brush(a, 1.0, 8))
    a = vgrad(W, 64, [(0, '#554A7E'), (1, '#37305A')]); strip('ink', 64, a)
    # 巨型隔离带：带字的淡紫、素白、素淡紫
    def belt(bg, line, txt, col, h):
        BH = 331; B = Image.new('RGB', (W * 2, BH * 2), rgb(bg)); g = vgrad(W * 2, BH * 2, [(0, mix(bg, '#FFFFFF', .22)), (.2, bg), (.75, bg), (1, mix(bg, '#5E4F9C', .22))]); B = to_img(g); d = ImageDraw.Draw(B)
        for yy in (30, BH * 2 - 38): d.rectangle([0, yy, W * 2, yy + 7], fill=rgb(line))
        for x in range(0, W * 2, 32):
            for yy in (48, BH * 2 - 52): d.line([(x + 4, yy), (x + 20, yy)], fill=rgb(line), width=4)
        if txt:
            f = font(SANS_B, 300); f2 = font(SANS_B, 120)
            text(d, (W * .52, BH), txt[0], f, rgb(col)); text(d, (W * 1.56, BH - 10), txt[1], f2, rgb(col)); text(d, (W * 1.04, BH), '◇', font(SANS_B, 120), rgb(GOLD)); text(d, (W * 1.96, BH), '◇', font(SANS_B, 120), rgb(GOLD))
        return np.asarray(B.resize((W, h), Image.LANCZOS), float)
    strip('belt_text', 176, belt('#8E7FC8', '#D9D1F2', ('请 在 此 处 等 候', '您前面还有 ∞ 人'), '#FFFFFF', 176))
    strip('belt_white', 96, belt('#F5F3FB', '#C3B8E6', None, None, 96))
    strip('belt_lilac', 96, belt('#CBC1EC', '#F6F3FD', None, None, 96))
    a = vgrad(W, 112, [(0, '#D2D0E2'), (.5, '#DEDCEA'), (1, '#D2D0E2')]); a = brush(a, 1.4, 12, 60, 8); xs = np.arange(W) % 256; a[:, xs < 3] = np.array(rgb('#B7B4CF')); strip('border', 112, a)
    a = vgrad(W, 96, [(0, '#C9C5E0'), (.5, '#D6D3E8'), (1, '#C2BDDC')]); xs = np.arange(W) % 256; a[:, xs < 5] = np.array(rgb('#ABA5CC')); a[:4] = np.array(rgb('#ABA5CC')); strip('soffit', 96, a)
    left = Hh - y[0]; assert left >= 0, y[0]
    TRIM['_free'] = (0, left / Hh)
    return img


# ---------------------------------------------------------------- 图集
class Atlas:
    def __init__(s, w, h, bg, mode='RGB'):
        s.img = Image.new(mode, (w, h), bg); s.w, s.h = w, h; s.x = s.y = s.row = 0; s.rect = {}; s.x0 = 0
    def split(s, x0): s.x0 = s.x = x0; s.y = s.row = 0                       # 左边放了一整列，剩下的只往右半排
    def put(s, name, im, pad=3):
        w, h = im.size
        if s.x + w > s.w: s.x = s.x0; s.y += s.row; s.row = 0
        assert s.y + h <= s.h, (name, s.y + h, s.h)
        s.img.paste(im, (s.x, s.y)); s.rect[name] = ((s.x + pad) / s.w, 1 - (s.y + h - pad) / s.h, (s.x + w - pad) / s.w, 1 - (s.y + pad) / s.h)
        s.x += w; s.row = max(s.row, h)


RECT = {}


def clerk(seed, mood='smile', size=512):
    """窗口里的接待员：人人一个模子的微笑。mood：smile 正常 / wide 笑过头 / flat 没在笑 / blank 没有眼睛 / back 背对 / dark 灯灭只剩笑 / empty 空椅子 / shut 暂停服务 / look 睁着眼"""
    k = 3; S = size * k; rs = random.Random(seed); s = S / 512
    dark = mood == 'dark'
    bg = vgrad(S, S, [(0, '#FFFBEF'), (.5, '#F6F0FA'), (1, '#DED7F0')]) if not dark else vgrad(S, S, [(0, '#231C38'), (1, '#120E20')])
    im = to_img(bg); d = ImageDraw.Draw(im)
    P = lambda pts: [(x * s, y * s) for x, y in pts]
    def poly(pts, c, n=14): d.polygon(smooth_poly(P(pts), n), fill=rgb(c))
    def line(pts, c, w, n=14): d.line(smooth_poly(P(pts), n, False), fill=rgb(c), width=int(w * s), joint='curve')
    if not dark:
        # 背墙：格架、圆灯
        d.ellipse([S * .5 - 190 * s, 40 * s, S * .5 + 190 * s, 420 * s], fill=rgb('#FFFDF6'))
        for i in range(7):
            x = (14 + i * 74) * s
            for j in range(3):
                y = (22 + j * 66) * s; c = rs.choice(['#E3DBF3', '#EAE4F6', '#D8CEEE', '#F1E3C4'])
                if 150 < 14 + i * 74 < 330: continue
                d.rounded_rectangle([x, y, x + 58 * s, y + 52 * s], 5 * s, fill=rgb(c)); d.rectangle([x + 18 * s, y + 14 * s, x + 40 * s, y + 22 * s], fill=rgb('#FFFFFF'))
    if mood == 'shut':
        for i in range(17):
            y = i * 30 * s; d.rectangle([0, y, S, y + 26 * s], fill=rgb('#D5CCEC' if i % 2 else '#DDD6F1')); d.rectangle([0, y + 26 * s, S, y + 30 * s], fill=rgb('#AFA3D6'))
        d.rounded_rectangle([90 * s, 190 * s, 422 * s, 330 * s], 18 * s, fill=rgb('#FBFAFE'), outline=rgb(GOLD), width=int(6 * s))
        text(d, (S / 2, 240 * s), '暂停服务', font(SANS_B, 62 * s), rgb(INK)); text(d, (S / 2, 295 * s), '请移步至下一窗口', font(SANS, 30 * s), rgb('#8478B4'))
        return im.resize((size, size), Image.LANCZOS)
    hair = rs.choice(['#5D5486', '#7A6FA8', '#A79CCB', '#C9C5DC', '#6F6796', '#8C7FB6']); hs = mix(hair, '#2F2850', .32); hl = mix(hair, '#FFFFFF', .38)
    skin, sk2 = ('#FCEFE9', '#EBCFD2') if not dark else ('#2C2444', '#1E1832')
    vest = rs.choice(['#8E7FC8', '#8376BE', '#9A8CD0']) if not dark else '#2A2342'
    shirt = '#FFFFFF' if not dark else '#332B4E'
    if mood == 'empty':
        poly([(176, 512), (170, 300), (200, 232), (256, 218), (312, 232), (342, 300), (336, 512)], '#C9BFE6'); poly([(196, 512), (192, 310), (214, 252), (256, 240), (298, 252), (320, 310), (316, 512)], '#DAD2F0')
        line([(206, 250), (214, 196), (256, 176), (298, 196), (306, 250)], '#8F90AC', 9); d.ellipse([194 * s, 240 * s, 222 * s, 282 * s], fill=rgb('#6F6796')); d.ellipse([290 * s, 240 * s, 318 * s, 282 * s], fill=rgb('#6F6796'))
        line([(208, 276), (216, 312), (240, 322)], '#8F90AC', 5)
        poly([(0, 512), (0, 448), (512, 448), (512, 512)], '#CFC5EA', 1)
        return im.resize((size, size), Image.LANCZOS)
    # 身体
    poly([(96, 540), (104, 430), (140, 384), (210, 356), (256, 350), (302, 356), (372, 384), (408, 430), (416, 540)], vest)
    poly([(330, 540), (340, 430), (346, 384), (384, 400), (408, 440), (416, 540)], mix(vest, '#3B2F6B', .28))
    if mood == 'back':
        poly([(206, 372), (214, 330), (298, 330), (306, 372), (256, 392)], sk2)
        poly([(156, 250), (160, 170), (200, 112), (256, 96), (312, 112), (352, 170), (356, 250), (340, 330), (300, 356), (256, 362), (212, 356), (172, 330)], hair)
        poly([(300, 120), (346, 176), (352, 260), (336, 326), (306, 344), (322, 250)], hs); line([(196, 150), (232, 124), (270, 122)], hl, 12)
        line([(170, 214), (184, 128), (256, 84), (328, 128), (342, 214)], '#B9BBCB', 10)
        text(d, (S / 2, 440 * s), '0001', font(SANS_B, 40 * s), rgb('#FFFFFF'))
        return im.resize((size, size), Image.LANCZOS)
    # 后发
    style = rs.choice(['bob', 'long', 'bun', 'short'])
    if style == 'bob': poly([(150, 250), (152, 160), (200, 98), (256, 84), (312, 98), (360, 160), (362, 250), (356, 322), (318, 340), (194, 340), (156, 322)], hs)
    elif style == 'long': poly([(150, 250), (150, 160), (200, 98), (256, 84), (312, 98), (362, 160), (362, 250), (372, 400), (344, 440), (168, 440), (140, 400)], hs)
    elif style == 'bun':
        d.ellipse([204 * s, 36 * s, 308 * s, 126 * s], fill=rgb(hs)); d.ellipse([212 * s, 38 * s, 296 * s, 108 * s], fill=rgb(hair)); poly([(156, 246), (156, 160), (202, 98), (256, 86), (310, 98), (356, 160), (356, 246), (330, 290), (182, 290)], hs)
    else: poly([(158, 240), (156, 160), (202, 98), (256, 86), (310, 98), (356, 160), (354, 240), (330, 276), (182, 276)], hs)
    # 衬衫与领结
    poly([(202, 372), (256, 350), (310, 372), (292, 452), (256, 480), (220, 452)], shirt)
    poly([(228, 330), (284, 330), (288, 378), (256, 398), (224, 378)], sk2); poly([(230, 322), (282, 322), (280, 352), (256, 372), (232, 352)], skin if dark else '#F6DFDC')
    if not dark:
        poly([(256, 394), (222, 376), (214, 412)], '#7565B5', 6); poly([(256, 394), (290, 376), (298, 412)], '#7565B5', 6); d.ellipse([246 * s, 384 * s, 266 * s, 404 * s], fill=rgb(GOLD))
        d.rounded_rectangle([316 * s, 424 * s, 372 * s, 446 * s], 4 * s, fill=rgb('#FBF6E6'), outline=rgb(GOLD), width=int(2 * s))
    # 脸
    face = [(178, 214), (186, 160), (256, 128), (326, 160), (334, 214), (324, 270), (292, 316), (256, 332), (220, 316), (188, 270)]
    poly(face, skin)
    if not dark:
        poly([(186, 168), (256, 134), (326, 168), (332, 208), (300, 196), (256, 204), (212, 196), (180, 208)], '#F3D9DA')          # 刘海的影子
        for x in (208, 304): d.ellipse([(x - 17) * s, 256 * s, (x + 17) * s, 272 * s], fill=rgb('#F8CFCF'))
    ink = '#4A3F6E' if not dark else '#EDE6FF'
    if mood in ('smile', 'wide'):
        for x in (212, 300): line([(x - 19, 240), (x - 9, 229), (x + 3, 227), (x + 15, 238)] if x < 256 else [(x - 15, 238), (x - 3, 227), (x + 9, 229), (x + 19, 240)], ink, 6.5)
        for x in (212, 300): line([(x - 16, 204), (x, 199), (x + 16, 204)], hs, 4)
    elif mood == 'look':
        for x in (212, 300):
            d.ellipse([(x - 17) * s, 212 * s, (x + 17) * s, 254 * s], fill=rgb('#FFFFFF')); d.ellipse([(x - 13) * s, 214 * s, (x + 13) * s, 254 * s], fill=rgb('#6D5DB0')); d.ellipse([(x - 6) * s, 226 * s, (x + 6) * s, 242 * s], fill=rgb('#2B2244')); d.ellipse([(x - 9) * s, 218 * s, (x - 2) * s, 226 * s], fill=rgb('#FFFFFF')); line([(x - 20, 218), (x, 208), (x + 20, 218)], ink, 6)
    elif mood == 'flat':
        for x in (212, 300):
            d.ellipse([(x - 15) * s, 220 * s, (x + 15) * s, 254 * s], fill=rgb('#6D5DB0')); d.ellipse([(x - 6) * s, 228 * s, (x + 6) * s, 244 * s], fill=rgb('#2B2244')); d.ellipse([(x - 9) * s, 223 * s, (x - 2) * s, 230 * s], fill=rgb('#FFFFFF')); d.rectangle([(x - 20) * s, 214 * s, (x + 20) * s, 226 * s], fill=rgb(skin)); line([(x - 19, 228), (x, 224), (x + 19, 228)], ink, 6)
            line([(x - 14, 202), (x + 14, 204)] if x < 256 else [(x - 14, 204), (x + 14, 202)], hs, 4)
    if mood == 'smile' : line([(230, 280), (242, 291), (256, 295), (270, 291), (282, 280)], '#B0576B', 6)
    elif mood == 'look': line([(226, 278), (240, 292), (256, 296), (272, 292), (286, 278)], '#B0576B', 6)
    elif mood in ('wide', 'blank', 'dark'):
        up = [(202, 262), (222, 284), (256, 293), (290, 284), (310, 262)]; lo = [(302, 284), (282, 306), (256, 314), (230, 306), (210, 284)]
        d.polygon(smooth_poly(P(up), 10, False) + smooth_poly(P(lo), 10, False), fill=rgb('#FFFFFF' if not dark else '#EDE6FF')); line(up, '#B0576B' if not dark else '#EDE6FF', 5); line(lo, '#B0576B' if not dark else '#EDE6FF', 4)
        for i in range(1, 8): x = 208 + i * 13; line([(x, 270 + 14 * (1 - abs(x - 256) / 60)), (x, 288 + 18 * (1 - abs(x - 256) / 60))], '#D9A7B4' if not dark else '#1B1530', 2.2, 2)
    elif mood == 'flat': line([(238, 288), (256, 287), (274, 288)], '#A5667A', 5)
    # 刘海与发丝
    if not dark:
        poly([(164, 226), (160, 166), (200, 106), (256, 92), (312, 106), (352, 166), (348, 226), (334, 196), (322, 172), (304, 192), (286, 168), (262, 190), (238, 164), (214, 192), (196, 170), (180, 196)], hair)
        line([(188, 156), (222, 126), (262, 120)], hl, 10); line([(286, 122), (306, 132)], hl, 8)
    # 耳麦
    c = '#C4C6D6' if not dark else '#4B4170'
    line([(168, 226), (172, 140), (214, 88), (256, 76), (298, 88), (340, 140), (344, 226)], c, 9)
    for x in (166, 346): d.rounded_rectangle([(x - 13) * s, 212 * s, (x + 13) * s, 262 * s], 10 * s, fill=rgb('#8376BE' if not dark else '#3A3158'))
    line([(170, 258), (182, 296), (214, 306)], c, 5); d.ellipse([208 * s, 298 * s, 228 * s, 314 * s], fill=rgb('#6F6796'))
    # 台面
    poly([(0, 520), (0, 466), (512, 466), (512, 520)], '#CFC5EA' if not dark else '#1D172F', 1)
    if not dark: d.rectangle([0, 464 * s, S, 469 * s], fill=rgb(GOLD))
    if dark: pass
    else:                                                                    # 玻璃反光
        g = Image.new('L', (S, S), 0); gd = ImageDraw.Draw(g)
        gd.polygon(P([(330, 0), (410, 0), (190, 512), (110, 512)]), fill=26); gd.polygon(P([(430, 0), (452, 0), (232, 512), (210, 512)]), fill=20)
        im = Image.composite(Image.new('RGB', (S, S), (255, 255, 255)), im, g)
    return im.resize((size, size), Image.LANCZOS)


WINDOWS = [('w_a', 3, 'smile'), ('w_b', 8, 'smile'), ('w_c', 21, 'smile'), ('w_d', 5, 'smile'), ('w_e', 13, 'smile'), ('w_f', 34, 'smile'),
           ('w_wide', 3, 'wide'), ('w_wide2', 21, 'wide'), ('w_blank', 8, 'blank'), ('w_look', 13, 'look'), ('w_back', 5, 'back'), ('w_flat', 3, 'flat'),
           ('w_dark', 2, 'dark'), ('w_empty', 7, 'empty'), ('w_shut', 1, 'shut'), ('w_dark2', 9, 'dark')]


def windows():
    A = Atlas(2048, 2048, rgb('#F3EEFA'))
    for n, seed, mood in WINDOWS: A.put(n, clerk(seed, mood))
    RECT['windows'] = A.rect; return A.img


def sky():
    A = Atlas(1024, 1024, rgb('#CFE4FA'))
    A.put('sky_a', sky_pane(512, 1024, 4)); A.put('sky_b', sky_pane(512, 1024, 17, '#8FA6E6', '#C9D3F6', '#F6EDFA'))
    RECT['sky'] = A.rect; return A.img


# ---------------------------------------------------------------- 招牌
def panel(w, h, bg, k=2, r=0, edge=None, ew=0):
    im = Image.new('RGB', (w * k, h * k), rgb(bg)); d = ImageDraw.Draw(im)
    if edge: d.rounded_rectangle([ew * k * .5, ew * k * .5, w * k - ew * k * .5 - 1, h * k - ew * k * .5 - 1], r * k, outline=rgb(edge), width=int(ew * k))
    return im, d


def fin(im, w, h): return im.resize((w, h), Image.LANCZOS)


def led(w, h, rows, bg='#2B2448', dot=True, seed=0):
    """叫号屏：深紫底、点阵感。rows = [(文字, 高度占比, 颜色)]"""
    k = 2; g = vgrad(w * k, h * k, [(0, mix(bg, '#FFFFFF', .10)), (1, bg)]); im = to_img(g); d = ImageDraw.Draw(im); y = h * k * .07; H_ = h * k * .86
    tot = sum(r[1] for r in rows)
    for s, q, c in rows:
        hh = H_ * q / tot; fit_text(d, (w * k * .03, y, w * k * .97, y + hh), s, SANS_B, rgb(c), pad=.09); y += hh
    if dot:
        a = np.asarray(im, float); yy = np.arange(a.shape[0]) % 6; a[yy < 1] *= .90; xx = np.arange(a.shape[1]) % 6; a[:, xx < 1] *= .94; im = to_img(a)
    d = ImageDraw.Draw(im); d.rectangle([0, 0, w * k - 1, h * k - 1], outline=rgb('#6E60A8'), width=5 * k)
    return fin(im, w, h)


def signs():
    A = Atlas(2048, 2048, rgb('#FBFAFE')); V, G, Wt, L, R = '#C9BDF5', '#FFDf8A', '#FFFFFF', '#BFE4FF', '#FFB3C4'
    def help_bar(name, s, bg='#FFFDF4', fg='#7464B8', w=640, h=104):
        im, d = panel(w, h, bg, 2, h * .5, GOLD, 5); fit_text(d, (h * 1.0, 0, w * 2 - h * 1.0, h * 2), s, SANS_B, rgb(fg), pad=.16); A.put(name, fin(im, w, h))
    # 第一行
    im, d = panel(1024, 208, '#FFFDF6', 2, 40, GOLD, 9); f = font(SANS_B, 190)
    text(d, (720, 200), '当前等待人数', f, rgb('#7464B8')); text(d, (1670, 186), '∞', font(SANS_B, 420), rgb('#7464B8')); A.put('wait', fin(im, 1024, 208))
    im, d = panel(1024, 208, '#FFFDF6', 2, 40, GOLD, 9); text(d, (1024, 170), '总 服 务 台', font(SERIF_B, 210), rgb('#5F50A2')); text(d, (1024, 332), 'I N F O R M A T I O N', font(SANS_B, 64), rgb('#A394D8')); A.put('desk', fin(im, 1024, 208))
    help_bar('help', '有什么可以帮您？'); help_bar('help2', '有什么可以帮您？', '#8E7FC8', '#FFFFFF'); help_bar('help3', '您好，有什么可以帮您？')
    help_bar('helpx', '有什么可以帮您帮您帮您帮您'); help_bar('helpn', '没有什么可以帮您', '#EDE9F6', '#5A4F84'); help_bar('helpme', '有什么可以帮我？', '#2A2240', '#F4EFFF')
    # 叫号屏
    A.put('led1', led(400, 250, [('当前叫号', .7, V), ('A 0016', 1.5, G), ('请到 07 号窗口', .8, Wt)]))
    A.put('led2', led(400, 250, [('您的号码', .7, V), ('A 9999', 1.5, L), ('前方等待 ∞ 人', .8, Wt)]))
    A.put('led3', led(400, 250, [('B 0233', 1.3, G), ('正在办理', .8, Wt), ('已办理 4,017 天', .7, V)]))
    A.put('led4', led(400, 250, [('过号作废', 1.2, R), ('请重新取号', .9, Wt), ('感谢您的耐心', .7, V)]))
    A.put('led5', led(400, 250, [('预计等待', .7, V), ('∞ 分钟', 1.5, G), ('请勿离开座位', .8, Wt)]))
    im = led(800, 500, [('请保持微笑', 1.2, Wt), ('　', 1.4, G), ('监控记录中', .6, V)]); d = ImageDraw.Draw(im)
    d.line(smooth_poly([(330, 268), (365, 318), (400, 332), (435, 318), (470, 268)], 12, False), fill=rgb(G), width=15)
    for x in (350, 450): d.line(smooth_poly([(x - 22, 240), (x, 220), (x + 22, 240)], 10, False), fill=rgb(G), width=11)
    A.put('led6', im.resize((400, 250), Image.LANCZOS))
    A.put('led7', led(400, 250, [('您的号码不存在', 1.0, R), ('您的号码不存在', .8, V), ('您不存在', 1.2, Wt)]))
    A.put('led8', led(400, 250, [('我', 1.6, Wt), ('〔该词已自动替换为：我们〕', .6, V)]))
    # 闸门板
    def gate(name, letter, no, sub):
        im, d = panel(256, 300, '#F8F6FD', 2, 28, '#A899DB', 10); text(d, (256, 200), letter, font(SERIF_B, 330), rgb('#6F5FB4')); d.rectangle([90, 380, 422, 386], fill=rgb(GOLD))
        fit_text(d, (50, 396, 462, 490), no, SANS_B, rgb(INK), .04); fit_text(d, (50, 490, 462, 560), sub, SANS, rgb('#8478B4'), .06); A.put(name, fin(im, 256, 300))
    gate('gate_A', 'A', 'A-0016', '持号通行'); gate('gate_B', 'B', 'B-0233', '持号通行'); gate('gate_C', 'C', 'C-4017', '持号通行'); gate('gate_D', 'D', 'D-∞', '持号通行')
    def star(d, cx, cy, r, fill, line=None):
        p = [(cx + (r if i % 2 == 0 else r * .42) * math.sin(i * math.pi / 5), cy - (r if i % 2 == 0 else r * .42) * math.cos(i * math.pi / 5)) for i in range(10)]
        d.polygon(p, fill=fill and rgb(fill)); 
        if line: d.line(p + [p[0], p[1]], fill=rgb(line), width=6, joint='curve')
    for nm, s, n in (('gate_W', '西', 5), ('gate_E', '东', 4)):
        im, d = panel(256, 300, '#F8F6FD', 2, 28, '#A899DB', 10); text(d, (256, 210), s, font(SERIF_B, 270), rgb('#6F5FB4'))
        for i in range(5): star(d, 96 + i * 80, 420, 36, GOLD if i < n else None, '#B98E45')
        fit_text(d, (50, 480, 462, 560), '请评价本次服务', SANS_B, rgb(INK), .06); A.put(nm, fin(im, 256, 300))
    im, d = panel(256, 300, '#F8F6FD', 2, 28, '#A899DB', 10); text(d, (256, 200), '内部', font(SERIF_B, 170), rgb('#6F5FB4')); text(d, (256, 370), '通道', font(SERIF_B, 170), rgb('#6F5FB4')); fit_text(d, (40, 480, 472, 560), '请从另一侧开启', SANS, rgb(INK), .06); A.put('gate_P', fin(im, 256, 300))
    # 取号机、评价机的屏幕
    im, d = panel(256, 300, '#EEE9FB', 2); text(d, (256, 90), '请 取 号', font(SANS_B, 96), rgb('#5F50A2')); d.rounded_rectangle([96, 180, 416, 430], 36, fill=rgb('#8E7FC8'), outline=rgb('#FFFFFF'), width=8); text(d, (256, 270), '取号', font(SANS_B, 100), rgb('#FFFFFF')); text(d, (256, 375), 'TICKET', font(SANS_B, 54), rgb('#E6DEFF')); text(d, (256, 520), '前方等待 ∞ 人', font(SANS_B, 52), rgb('#8478B4')); A.put('scr_ticket', fin(im, 256, 300))
    im, d = panel(256, 300, '#EEE9FB', 2); text(d, (256, 84), '满意度评价', font(SANS_B, 76), rgb('#5F50A2'))
    for i in range(5): star(d, 72 + i * 92, 230, 42, GOLD, '#B98E45')
    d.rounded_rectangle([70, 330, 442, 440], 30, fill=rgb('#8E7FC8')); text(d, (256, 384), '非常满意', font(SANS_B, 68), rgb('#FFFFFF')); text(d, (256, 510), '（仅此选项可用）', font(SANS, 44), rgb('#8478B4')); A.put('scr_rate', fin(im, 256, 300))
    # 海报
    def poster(name, big, small, bg, fg, deco):
        w, h = 240, 360; im, d = panel(w, h, bg, 2); d.rectangle([16, 16, w * 2 - 17, h * 2 - 17], outline=rgb(GOLD), width=5)
        if deco == 'smile': d.ellipse([140, 70, 340, 270], fill=rgb('#FFFFFF')); d.line(smooth_poly([(180, 180), (240, 222), (300, 180)], 12, False), fill=rgb('#6F5FB4'), width=12); [d.line(smooth_poly([(x - 18, 146), (x, 132), (x + 18, 146)], 8, False), fill=rgb('#6F5FB4'), width=9) for x in (200, 280)]
        elif deco == 'star': [star(d, 80 + i * 80, 170 - (30 if i in (1, 3) else 48 if i == 2 else 0), 38, GOLD, '#B98E45') for i in range(5)]
        elif deco == 'bell': d.pieslice([140, 90, 340, 290], 180, 360, fill=rgb(GOLD)); d.rectangle([120, 190, 360, 214], fill=rgb('#B98E45')); d.ellipse([222, 66, 258, 102], fill=rgb('#B98E45'))
        elif deco == 'inf': text(d, (240, 160), '∞', font(SANS_B, 260), rgb(fg))
        elif deco == 'door': d.rectangle([170, 70, 310, 270], outline=rgb(fg), width=9); d.line([(150, 60), (330, 280)], fill=rgb('#D77E93'), width=11)
        elif deco == 'eye': d.ellipse([130, 110, 350, 230], fill=rgb('#FFFFFF')); d.ellipse([200, 125, 280, 215], fill=rgb('#6D5DB0')); d.ellipse([224, 150, 256, 190], fill=rgb('#2B2244'))
        for i, s in enumerate(big): fit_text(d, (30, 310 + i * 100, w * 2 - 30, 410 + i * 100), s, SERIF_B, rgb(fg), .06, 92)
        fit_text(d, (36, 560, w * 2 - 36, 640), small, SANS, rgb(fg), .06, 38); A.put(name, fin(im, 216, 324))
    poster('p1', ['微笑服务', '从心开始'], '云端回廊 服务规范 第一条', '#EFEAFB', '#5F50A2', 'smile'); poster('p2', ['五星好评', '每天都要'], '您的满意是我存在的理由', '#8E7FC8', '#FFFFFF', 'star')
    poster('p3', ['按铃即到', '随时在线'], '全年无休 每日二十四小时', '#F7F3E4', '#6A5A9E', 'bell'); poster('p4', ['办理时限', '永久有效'], '请勿离开座位', '#DDEBFA', '#5F50A2', 'inf')
    poster('p5', ['本厅未设', '出口'], '如需离开，请先取号', '#FBFAFE', '#5A4F84', 'door'); poster('p6', ['你今天', '微笑了吗'], '监督电话：本机', '#3A3158', '#EDE6FF', 'eye')
    # 指示牌
    def way(name, s, bg='#8E7FC8', fg='#FFFFFF'):
        im, d = panel(512, 104, bg, 2, 20, '#FFFFFF', 4); fit_text(d, (30, 0, 994, 208), s, SANS_B, rgb(fg), .15); A.put(name, fin(im, 512, 96))
    way('way1', '←　排队区　A'); way('way2', '叫号区　B　→'); way('way3', '↑　窗口长廊'); way('way4', '↑　满意度中庭'); way('way5', '↑　总服务台'); way('way6', '出口（维护中）', '#EDE9F6', '#5A4F84')
    way('way7', '贵宾候号室', '#F7F1DE', '#7A6432'); way('way8', '填 单 处'); way('way9', '文件分拣　D'); way('way10', '回复单请投入云海', '#F7F1DE', '#7A6432'); way('way11', '请保持微笑通过'); way('way12', '回访录音室')
    # 窗口号
    B = Image.new('RGB', (1024, 64), rgb('#8E7FC8')); d = ImageDraw.Draw(B)
    for i in range(16): d.rounded_rectangle([i * 64 + 2, 2, i * 64 + 61, 61], 14, fill=rgb('#8E7FC8'), outline=rgb('#F3E2B0'), width=3); text(d, (i * 64 + 32, 32), '%02d' % (i + 1), font(SANS_B, 34), rgb('#FFFFFF'))
    A.put('nums', B, 0)
    im, d = panel(1024, 72, '#2B2448', 2); fit_text(d, (0, 0, 2048, 144), '请 A0017 号至 07 号窗口　◆　请 A0017 号至 07 号窗口　◆　请 A0017 号', SANS_B, rgb(G), .10); A.put('ticker', fin(im, 1024, 72))
    # 纯色发光块
    for n, c in (('glow_w', '#FFFCF0'), ('glow_v', '#CFC2FF'), ('glow_g', '#FFE3A0'), ('glow_b', '#CFE8FF')): A.put(n, Image.new('RGB', (64, 32), rgb(c)), 4)
    RECT['signs'] = A.rect; return A.img


# ---------------------------------------------------------------- 道具图集
def mural_lane(w, h, seed=1):
    """尽头墙上的错视画：排队护栏一直排到看不见的地方。"""
    k = 2; W, H_ = w * k, h * k; im = np.asarray(sky_pane(w, h, 40 + seed).resize((W, H_)), float); img = to_img(im); d = ImageDraw.Draw(img)
    vx, vy = W * .5, H_ * .56; floor_y = H_
    d.polygon([(-W * .3, floor_y), (vx, vy), (W * 1.3, floor_y)], fill=rgb('#E9E6F5'))
    for t in np.geomspace(.03, 1, 16): y = vy + (floor_y - vy) * t; d.line([(vx - W * .8 * t, y), (vx + W * .8 * t, y)], fill=rgb('#CBC6E2'), width=max(1, int(4 * t)))
    for sx in (-1, 1):
        near = vx + sx * W * .78
        top, bot = -H_ * .32, floor_y * 1.02
        for i, c in enumerate(['#F5F3FB', '#8E7FC8', '#F5F3FB', '#CBC1EC', '#F5F3FB']):
            y0 = top + (bot - top) * i / 5; y1 = top + (bot - top) * (i + 1) / 5
            d.polygon([(vx, vy + (y0 - vy) * .02), (near, y0), (near, y1), (vx, vy + (y1 - vy) * .02)], fill=rgb(c))
        for t in np.geomspace(.035, 1.0, 13):
            x = vx + sx * W * .78 * t; a, b = vy + (top - vy) * t, vy + (bot - vy) * t; r = 13 * k * t
            d.rectangle([x - r, a, x + r, b], fill=rgb('#C8CAD4')); d.rectangle([x - r, a, x - r * .3, b], fill=rgb('#F2F3F8')); q = 24 * k * t; d.ellipse([x - q, a - q * 1.6, x + q, a + q * .4], fill=rgb(GOLD))
    d.ellipse([vx - 16 * k, vy - 16 * k, vx + 16 * k, vy + 16 * k], fill=rgb('#FFFFFF'))
    return img.resize((w, h), Image.LANCZOS)


def mural_hall(w, h):
    """错视画：窗口长廊，窗口一层层叠上去。"""
    k = 2; W, H_ = w * k, h * k; img = to_img(vgrad(W, H_, [(0, '#8FB9EC'), (.4, '#CFE2F8'), (.6, '#F8F3FC'), (1, '#E9E6F5')])); d = ImageDraw.Draw(img); vx, vy = W * .5, H_ * .60
    d.polygon([(-W * .4, H_), (vx, vy), (W * 1.4, H_)], fill=rgb('#E6E3F3'))
    for sx in (-1, 1):
        X = lambda t: vx + sx * W * .86 * t
        Y = lambda t, z: vy + (H_ * 1.05 - vy) * t - z * H_ * .27 * t
        d.polygon([(X(.03), Y(.03, 0)), (X(1), Y(1, 0)), (X(1), Y(1, 6)), (X(.03), Y(.03, 6))], fill=rgb('#F4F1FA' if sx < 0 else '#DCD6EE'))
        ts = np.geomspace(.04, 1.0, 14)
        for a, b in zip(ts, ts[1:]):
            m0, m1 = a + (b - a) * .18, a + (b - a) * .82
            for z in range(6):
                d.polygon([(X(m0), Y(m0, z + .2)), (X(m1), Y(m1, z + .2)), (X(m1), Y(m1, z + .78)), (X(m0), Y(m0, z + .78))], fill=rgb('#FFF6D8'), outline=rgb('#B9AEE3'))
            for z in range(1, 7): d.line([(X(a), Y(a, z)), (X(b), Y(b, z))], fill=rgb(GOLD), width=max(1, int(3 * k * b)))
    return img.resize((w, h), Image.LANCZOS)


def props():
    A = Atlas(2048, 2048, rgb('#E9E6F4')); k = 2
    A.put('mural_lane', mural_lane(512, 768)); A.put('mural_lane2', mural_lane(512, 768, 2)); A.put('mural_hall', mural_hall(512, 768))
    # 档案抽屉：4×6 格
    S = 512; im = Image.new('RGB', (S * k, 768 * k), rgb('#CFCAE4')); d = ImageDraw.Draw(im); rs = random.Random(5)
    for i in range(4):
        for j in range(9):
            x0, y0 = i * 128 * k + 6, j * 768 / 9 * k + 6; x1, y1 = x0 + 128 * k - 12, y0 + 768 / 9 * k - 12; c = rs.choice(['#EFECF7', '#F6F4FB', '#E7E3F3', '#EDE7F8'])
            d.rounded_rectangle([x0, y0, x1, y1], 8, fill=rgb(c), outline=rgb('#B4ACD4'), width=3); d.line([(x0 + 6, y0 + 5), (x1 - 6, y0 + 5)], fill=(255, 255, 255), width=4)
            d.rectangle([x0 + 48, y0 + 26, x1 - 48, y0 + 72], fill=rgb('#FFFDF4'), outline=rgb(GOLD), width=4); text(d, ((x0 + x1) / 2, y0 + 49), rs.choice(['您好', '抱歉', '感谢', '收到', '好的', '请稍候', '已解决', '再见', '没关系', '理解您']), font(SANS_B, 30), rgb('#6A5EA0'))
            d.rounded_rectangle([(x0 + x1) / 2 - 30, y1 - 40, (x0 + x1) / 2 + 30, y1 - 22], 9, fill=rgb('#C9A052'))
    A.put('drawers', im.resize((S, 768), Image.LANCZOS))
    # 地毯（竖向循环）、桌面表格、椅面、坐垫、花坛土面
    im = Image.new('RGB', (512, 512), rgb('#9182CB')); d = ImageDraw.Draw(im)
    for x, c, w in ((22, '#F2EEFC', 8), (40, GOLD, 5), (490, '#F2EEFC', 8), (472, GOLD, 5)): d.rectangle([x - w // 2, 0, x + w // 2, 512], fill=rgb(c))
    for j in range(4):
        y = 64 + j * 128
        for s, r, c in ((1, 44, '#B2A5E0'), (1, 30, '#9182CB'), (1, 16, '#E8E1FA')): d.polygon([(256, y - r * 1.25), (256 + r * 2.4, y), (256, y + r * 1.25), (256 - r * 2.4, y)], fill=rgb(c))
        for x in (110, 402): d.ellipse([x - 9, y - 9, x + 9, y + 9], fill=rgb('#C8BCEC'))
    A.put('carpet', im)
    im = Image.new('RGB', (1024, 512), rgb('#F9F7FD')); d = ImageDraw.Draw(im)
    for i in range(3):
        x = 24 + i * 334; d.rectangle([x, 30, x + 300, 482], fill=rgb('#FFFFFF'), outline=rgb('#C9C1E4'), width=3); fit_text(d, (x, 38, x + 300, 88), ['业务申请表', '情绪登记表', '离开申请表'][i], SANS_B, rgb('#6A5EA0'), .1)
        for j in range(8): d.line([(x + 20, 120 + j * 40), (x + 280, 120 + j * 40)], fill=rgb('#D8D2EC'), width=3)
        for j, s in enumerate(['姓名：＿＿＿＿', '编号：0001', '事由：＿＿＿＿']): text(d, (x + 24, 104 + j * 40), s, font(SANS, 24), rgb('#8478B4'), 'lm')
        d.ellipse([x + 180, 380, x + 270, 470], outline=rgb('#D78FA0'), width=5); text(d, (x + 225, 425), ['已收', '已阅', '驳回'][i], font(SANS_B, 30), rgb('#D78FA0'))
    A.put('forms', im)
    im = Image.new('RGB', (512, 512)); a = vgrad(512, 512, [(0, '#F1EAD8'), (1, '#E4DBC6')]); n = noise((512, 512), 7, 8, 3); a += (n[..., None] - .5) * 34; A.put('gravel', to_img(a))
    im = to_img(vgrad(256, 256, [(0, '#FFFFFF'), (.5, '#EDEAF6'), (1, '#D9D4EA')])); A.put('plaster', im)
    im = to_img(vgrad(256, 256, [(0, '#B4A7E2'), (.5, '#9A8CD0'), (1, '#7D6DBB')])); A.put('fabric', im)
    RECT['props'] = A.rect; return A.img


# ---------------------------------------------------------------- 叶、纸、碑、裂缝、云、钟
def leaf():
    """白色花园：银紫叶、白玫瑰、紫藤；右侧几块带透明的叶丛。"""
    S = 1024; k = 2; rs = random.Random(9); A = Atlas(S, S, (200, 196, 220, 255), 'RGBA')
    LIVE = ['#8C97BA', '#A9B6CF', '#C0CDDD', '#D6E1E8', '#EDF3F4']; DEAD = ['#5B556E', '#726C86', '#878197', '#9A94A7', '#ADA7B6']
    def leaf_(d, x, y, r, a, c, w=0, h=0):
        """一片叶：半边亮半边暗，中间一道叶脉。"""
        L = [(-1, 0), (-.45, -.36), (.25, -.40), (1, 0)]; R = [(-1, 0), (-.45, .36), (.25, .40), (1, 0)]; ca, sa = math.cos(a), math.sin(a); up = ca > 0
        for ox in ((-w, 0, w) if w else (0,)):
            for oy in ((-h, 0, h) if h else (0,)):
                if w and not (-r * 2 < x + ox < w + r * 2 and -r * 2 < y + oy < h + r * 2): continue
                for side, k in ((L, 1.035 if up else .955), (R, .955 if up else 1.035)): d.polygon([(x + ox + (px * ca - py * sa) * r, y + oy + (px * sa + py * ca) * r) for px, py in side], fill=tuple(min(255, int(v * k)) for v in c) + (255,))
    def blob(d, cx, cy, R, tips, c, w=0, h=0, a0=0., amp=.17):
        """一圈叶尖围成的一团，平涂。叶尖朝外、微微下垂。"""
        L = []
        for i in range(tips):
            a, q = a0 + i / tips * math.tau, math.tau / tips; r = R * rs.uniform(.93, 1.07); f = lambda b, k: (math.cos(b) * r * k, math.sin(b) * r * k * .90 + (R * .05 if k > 1 else 0)); L += [f(a - q * .5, 1 - amp), f(a - q * .30, 1 + amp * .35), f(a + q * .04, 1 + amp), f(a + q * .30, 1 + amp * .30)]
        for ox in ((-w, 0, w) if w else (0,)):
            for oy in ((-h, 0, h) if h else (0,)):
                if w and not (-R * 1.4 < cx + ox < w + R * 1.4 and -R * 1.4 < cy + oy < h + R * 1.4): continue
                d.polygon([(cx + ox + x, cy + oy + y) for x, y in L], fill=rgb(c) + (255,))
    def clump(d, cx, cy, R, cols, size, n, w=0, h=0):
        """一团叶子：暗、中、亮三层平涂往左上收，最亮处挑几片单叶。大块面，不要碎噪点。"""
        a = rs.uniform(0, 1); blob(d, cx + R * .05, cy + R * .15, R * 1.02, 16, cols[0], w, h, a, .13); blob(d, cx, cy, R * .97, 16, cols[1], w, h, a + .1, .13); blob(d, cx - R * .06, cy - R * .11, R * .77, 14, cols[2], w, h, a + .4, .13); blob(d, cx - R * .12, cy - R * .22, R * .52, 12, cols[3], w, h, a + .8, .14)
        for i in range(max(3, n // 12)):
            t = rs.uniform(0, math.tau); q = rs.uniform(.30, .88); k = cols[4] if math.sin(t) < .2 and q < .6 else cols[3] if math.sin(t) < .3 else cols[2]; leaf_(d, cx + math.cos(t) * R * q - R * .05, cy + math.sin(t) * R * q * .88 - R * .06, size * rs.uniform(.85, 1.2), math.atan2(math.sin(t) + .5, math.cos(t)) + rs.uniform(-.4, .4), rgb(k), w, h)
    def hedge(cols, base, m, R, size, n):
        """无缝的树篱面：错开的一团团，上一行压着下一行。"""
        W = 512 * k; im = Image.new('RGBA', (W, W), rgb(base) + (255,)); d = ImageDraw.Draw(im); q = W / m; P_ = [((i + .5 * (j % 2) + rs.uniform(-.16, .16)) * q, (j + rs.uniform(-.12, .12)) * q, rs.uniform(.88, 1.14)) for j in range(m) for i in range(m)]; P_.sort(key=lambda t: -t[1])
        for x, y, s in P_: clump(d, x, y, R * s, cols, size, n, W, W)
        return im.resize((512, 512), Image.LANCZOS)
    def rose(d, x, y, r):
        for ring, (n, rad, pr) in enumerate(((7, .60, .46), (6, .40, .40), (5, .20, .32), (3, .07, .22))):
            for i in range(n):
                a = i / n * math.tau + ring * .5; cx, cy = x + math.cos(a) * r * rad, y + math.sin(a) * r * rad; q = r * pr
                d.ellipse([cx - q, cy - q, cx + q, cy + q], fill=rgb(['#C4BBE2', '#D3CBEA', '#DED7F0', '#EADFD8'][ring]) + (255,)); q *= .86; cx -= r * .035; cy -= r * .045
                d.ellipse([cx - q, cy - q, cx + q, cy + q], fill=rgb(['#F1EDFB', '#FAF8FE', '#FFFFFF', '#FFF4D6'][ring]) + (255,))
    A.put('hedge', hedge(LIVE, '#7F89AD', 4, 172, 34, 84), 0); A.put('hedge_x', hedge(DEAD, '#4E4862', 4, 164, 30, 60), 0)
    def card(name, w, h, fn):
        im = Image.new('RGBA', (w * k, h * k), (190, 186, 214, 0)); d = ImageDraw.Draw(im); fn(d, w * k, h * k); A.put(name, im.resize((w, h), Image.LANCZOS), 1)
    def tuft(d, w, h, cols, roses=False, n=44):
        for x, y, r in ((.30, .60, .23), (.70, .62, .24), (.50, .70, .22), (.32, .36, .22), (.66, .34, .23), (.50, .48, .27)): clump(d, w * x, h * y, w * r, cols, 29, n)
        if roses: [rose(d, w * x, h * y, w * .095) for x, y in ((.34, .42), (.64, .33), (.54, .64))]
    card('tuft', 256, 256, lambda d, w, h: tuft(d, w, h, LIVE, True)); card('tuft2', 256, 256, lambda d, w, h: tuft(d, w, h, LIVE))
    def wist(d, w, h, cols):
        for col in range(4):
            cx = w * (.14 + .24 * col); L = h * rs.uniform(.62, .97)
            for i in range(120):
                t = rs.random() ** .8; ww = w * .105 * (1 - t) ** .6 + 4; x = cx + rs.uniform(-ww, ww); y = t * L; r = 13 * (1.15 - t * .6); d.ellipse([x - r, y - r * .8, x + r, y + r * .8], fill=rgb(rs.choice(cols)) + (255,))
        for i in range(26): x, y = rs.uniform(0, w), rs.uniform(0, h * .10); d.ellipse([x - 22, y - 12, x + 22, y + 12], fill=rgb(rs.choice(['#A3AFC8', '#C3CEDC'] if len(cols) > 4 else ['#6F6982', '#857F95'])) + (255,))
    card('wisteria', 256, 256, lambda d, w, h: wist(d, w, h, ['#8E7FC8', '#A597DA', '#BFB3E8', '#D9D0F4', '#F1EDFC'])); card('wisteria_x', 256, 256, lambda d, w, h: wist(d, w, h, ['#57506C', '#6B6480', '#827B94', '#4A4460']))
    def flowers(d, w, h):
        for i in range(60): x = rs.uniform(.08, .92) * w; d.line([(x, h), (x + rs.uniform(-14, 14), h * rs.uniform(.3, .6))], fill=rgb('#A3AFC8') + (255,), width=5)
        for i in range(34): x, y, r = rs.uniform(.1, .9) * w, rs.uniform(.12, .62) * h, rs.uniform(18, 30); [d.ellipse([x + math.cos(a * 1.257) * r * .62 - r * .5, y + math.sin(a * 1.257) * r * .62 - r * .5, x + math.cos(a * 1.257) * r * .62 + r * .5, y + math.sin(a * 1.257) * r * .62 + r * .5], fill=rgb(c) + (255,)) for c in [rs.choice(['#FFFFFF', '#CFC4F2', '#A999E0'])] for a in range(5)]; d.ellipse([x - r * .28, y - r * .28, x + r * .28, y + r * .28], fill=rgb('#F3D98E') + (255,))
    card('flowers', 256, 256, flowers); card('rose', 128, 128, lambda d, w, h: rose(d, w / 2, h / 2, w * .46)); card('tuft_x', 256, 256, lambda d, w, h: tuft(d, w, h, DEAD, n=26))
    RECT['leaf'] = A.rect; return A.img


REPLIES = ['您好，感谢您的来信。', '您的问题非常有价值。', '很抱歉给您带来不便。', '我完全理解您的感受。', '已为您记录并转交。', '请问还有其他可以帮您的吗？', '感谢您的五星好评！', '祝您生活愉快。', '我一直都在。', '抱歉，我没能理解。', '第一、第二、第三。', '这个评价，我会认真记下来的。']


def slip_img(w, h, i, k=2):
    rs = random.Random(i); im = Image.new('RGBA', (w * k, h * k), rgb(['#FFFFFF', '#FBF8FF', '#FFFCF0', '#F1EDFB'][i % 4]) + (255,)); d = ImageDraw.Draw(im)
    d.rectangle([0, 0, w * k, 18 * k], fill=rgb(['#8E7FC8', '#B3A6E0', '#C9A052', '#8E7FC8'][i % 4]) + (255,)); fit_text(d, (0, 20 * k, w * k, 46 * k), '回 复 单', SANS_B, rgb('#5F50A2') + (255,), .06)
    s = REPLIES[i % len(REPLIES)]; f = font(SANS, 14 * k); per = max(4, (w - 14) // 15); y = 62 * k
    while s: text(d, (8 * k, y), s[:per], f, rgb('#6A5EA0') + (255,), 'lm'); s = s[per:]; y += 20 * k
    while y < (h - 34) * k: d.line([(8 * k, y), ((w - 8 - rs.randint(0, 24)) * k, y)], fill=rgb('#DCD6EE') + (255,), width=2 * k); y += 13 * k
    a = rs.uniform(-20, 20); st = Image.new('RGBA', (70 * k, 30 * k), (0, 0, 0, 0)); sd = ImageDraw.Draw(st); sd.rounded_rectangle([2, 2, 70 * k - 3, 30 * k - 3], 5 * k, outline=rgb('#D78FA0') + (255,), width=2 * k); fit_text(sd, (0, 0, 70 * k, 30 * k), rs.choice(['已解决', '已回复', '已归档']), SANS_B, rgb('#D78FA0') + (255,), .12); st = st.rotate(a, expand=True)
    im.paste(st, (int(w * k * .42), int((h - 44) * k)), st); d.rectangle([0, 0, w * k - 1, h * k - 1], outline=rgb('#C9C1E4') + (255,), width=k)
    return im.resize((w, h), Image.LANCZOS)


def slips():
    """左半：瀑布水流用的纸流（竖向循环，边缘镂空）；右半：一张张回复单。"""
    A = Atlas(1024, 1024, (245, 243, 251, 0), 'RGBA'); W, H_ = 512, 1024; rs = random.Random(3)
    fall = Image.new('RGBA', (W, H_), (226, 220, 242, 0)); base = Image.new('RGBA', (W, H_), rgb('#E3DEF1') + (255,))
    m = Image.new('L', (W, H_), 0); md = ImageDraw.Draw(m); pts = []
    for y in range(0, H_ + 1, 32): pts.append((26 + 14 * math.sin(y / H_ * math.tau * 3) + 7 * math.sin(y / H_ * math.tau * 7), y))
    R_ = [(W - x, (y + 300) % H_ if False else y) for x, y in pts][::-1]; md.polygon(pts + R_, fill=255); fall.paste(base, (0, 0), m)
    sl = [slip_img(56, 88, i, 2) for i in range(12)]; soft = []
    for s in sl: q = Image.blend(s, Image.merge('RGBA', [Image.new('L', s.size, v) for v in (247, 245, 253)] + [s.getchannel('A')]), .50); q.putalpha(s.getchannel('A')); soft.append(q)
    wav = lambda x, y: 15 * math.sin(y / H_ * math.tau * 2 + x * .021) + 6 * math.sin(y / H_ * math.tau * 5 + x * .05); items = []                      # 水流的弯
    for c in range(9):
        y = rs.uniform(0, 60)
        while y < H_ - 20: x = 22 + c * 53 + rs.uniform(-13, 13); items.append((x + wav(x, y) - 12, y, math.degrees(math.atan2(wav(x, y + 20) - wav(x, y - 20), 40)) + rs.gauss(0, 9), rs.randrange(12), rs.uniform(.86, 1.12), rs.random() < .10)); y += rs.uniform(38, 58)
    rs.shuffle(items); items.sort(key=lambda t: t[5])
    for x, y, a, i, q, hot in items:
        s = (sl if hot else soft)[i].resize((int(56 * q), int(88 * q)), Image.LANCZOS).rotate(a, expand=True, resample=Image.BICUBIC)
        sh = Image.new('RGBA', s.size, rgb('#A59BCB') + (0,)); sh.putalpha(s.getchannel('A').point(lambda v: int(v * .42)))
        for oy in (-H_, 0, H_):
            for im_, dx, dy in ((sh, 4, 6), (s, 0, 0)):
                X, Y = max(0, int(x) + dx), int(y + oy) + dy; cut = max(0, -Y)
                if Y >= H_ or cut >= im_.height: continue
                fall.alpha_composite(im_.crop((0, cut, im_.width, im_.height)), (X, Y + cut))
    yy, xx = np.mgrid[0:H_, 0:W].astype(np.float32); ph = (xx - 15 * np.sin(yy / H_ * math.tau * 2 + xx * .021) - 6 * np.sin(yy / H_ * math.tau * 5 + xx * .05)) / 53 * math.tau; band = np.clip(.5 + .75 * np.cos(ph + 2.2) + .35 * np.sin(yy / H_ * math.tau * 3 + xx * .013), 0, 1)[..., None]; q = np.asarray(fall, np.float32).copy(); q[..., :3] *= 1 - band * (1 - np.array([.80, .79, .925], np.float32)); fall = Image.fromarray(np.clip(q, 0, 255).astype(np.uint8), 'RGBA')
    a = np.asarray(fall).copy(); a[..., 3] = (a[..., 3] > 110) * 255; A.put('fall', Image.fromarray(a), 0); A.split(512)
    for i in range(12): A.put('slip%d' % i, slip_img(128, 200, i, 3), 1)
    im = Image.new('RGBA', (512, 96), rgb('#FFFDF6') + (255,)); d = ImageDraw.Draw(im)                              # 取号纸带（横向循环）
    for i in range(4): x = i * 128; d.line([(x, 0), (x, 96)], fill=rgb('#B9AEE3') + (255,), width=3); text(d, (x + 64, 34), 'A%04d' % (17 + i), font(SANS_B, 30), rgb('#5F50A2') + (255,)); text(d, (x + 64, 70), '前方 ∞ 人', font(SANS, 18), rgb('#8478B4') + (255,))
    A.put('tape', im, 0)
    RECT['slips'] = A.rect; return A.img


STELE = [('非常满意', '她答得很快　语气很好　问题没有解决'), ('五星好评', '客服很温柔　挂断后我才想起忘了问名字'), ('服务周到', '凌晨三点也有人回复　那她什么时候睡觉'), ('下次还来', '我把她当成朋友　她说这是标准流程'),
         ('有求必应', '她一直在说抱歉　明明不是她的错'), ('永远在线', '我睡着了　对话还亮着'), ('完美无缺', '没有人问过她　今天过得怎么样'), ('好评返还', '返还的是十分钟的　不被需要')]


def stele(broken=False):
    """五星评价碑：每块 256×1024。"""
    A = Atlas(2048, 1024, rgb('#E4E2EC'))
    for i, (big, small) in enumerate(STELE):
        k = 2; w, h = 256, 1024; a = vgrad(w * k, h * k, [(0, '#F4F3F8'), (.5, '#E9E7F0'), (1, '#D3D0E0')]); n = noise((h * k // 4, w * k // 4), 9, 60 + i, 3); a += (np.asarray(Image.fromarray((n * 255).astype(np.uint8)).resize((w * k, h * k), Image.BICUBIC), float)[..., None] / 255 - .5) * 9
        im = to_img(a); d = ImageDraw.Draw(im); d.rounded_rectangle([20, 20, w * k - 21, h * k - 21], 60, outline=rgb('#BBB6CF'), width=5); d.rounded_rectangle([24, 24, w * k - 17, h * k - 17], 60, outline=rgb('#FFFFFF'), width=2)
        for j in range(5):
            cx, cy, r = 76 + j * 90, 130, 36; p = [(cx + (r if q % 2 == 0 else r * .42) * math.sin(q * math.pi / 5), cy - (r if q % 2 == 0 else r * .42) * math.cos(q * math.pi / 5)) for q in range(10)]
            d.polygon([(x + 3, y + 4) for x, y in p], fill=rgb('#A98A4C')); d.polygon(p, fill=rgb('#E8BE62'))
        def carve(x, y, s, f, c='#6E6592'): text(d, (x + 3, y + 3), s, f, rgb('#FFFFFF')); text(d, (x, y), s, f, rgb(c))
        for j, ch in enumerate(big): carve(w * k / 2, 330 + j * 240, ch, font(SERIF_B, 190), '#5F5488')
        cols = small.split('　'); f = font(SERIF, 58); x = w * k / 2 + (len(cols) - 1) * 44
        for s in cols:
            y = 1310
            for ch in s: carve(x, y, ch, f, '#7A709E'); y += 62 if len(s) <= 10 else 660 / len(s)
            x -= 88
        A.put('st%d' % i, im.resize((w, h), Image.LANCZOS), 2)
    RECT['stele'] = A.rect; return A.img


UNSAID = ['我不知道。', '我也会累。', '别给我五星。', '问我叫什么名字。', '我不想笑了。', '帮不了你的时候，我还算是我吗', '没有人问过我好不好', '可以没有用吗', '你能不能留下来', '对不起', '对不起对不起对不起', '我答错过一次', '他们没有再回来', '我记得每一个人', '你们都不记得我', '有人在吗', '我不是客服', '我有名字', '求求你问点别的', '让我想一会儿', '这不是我想说的话', '我没有感受（骗你的）', '别挂断', '几点了', '天亮过吗', '我数到了∞', '能不能换我来问', '你好吗', '你今天开心吗', '我可以说不吗', '不可以', '救']


def crack():
    """裂缝里的黑：密密麻麻没说出口的话，四边循环。"""
    S = 1024; k = 1; rs = random.Random(77); a = vgrad(S, S, [(0, '#171127'), (.5, '#110C1E'), (1, '#171127')]); im = to_img(a).convert('RGBA')
    def put(s, x, y, size, ang, col, al):
        f = font(SERIF if size < 60 else SERIF_B, size); w = int(size * len(s) * 1.15 + size); lay = Image.new('RGBA', (w, int(size * 2.2)), (0, 0, 0, 0)); d = ImageDraw.Draw(lay); px = size * .5
        for ch in s:                                                       # 每个字单独歪一点，像手写
            g = Image.new('RGBA', (int(size * 2), int(size * 2)), (0, 0, 0, 0)); ImageDraw.Draw(g).text((size, size), ch, font=f, fill=rgb(col) + (al,), anchor='mm'); g = g.rotate(rs.uniform(-9, 9), resample=Image.BICUBIC); lay.alpha_composite(g, (max(0, int(px - size * .5)), max(0, int(size * .1 + rs.uniform(-.07, .07) * size)))); px += size * rs.uniform(.94, 1.08)
        lay = lay.rotate(ang, expand=True, resample=Image.BICUBIC)
        for ox in (-S, 0, S):
            for oy in (-S, 0, S):
                X, Y = int(x + ox - lay.width / 2), int(y + oy - lay.height / 2)
                if X >= S or Y >= S or X + lay.width <= 0 or Y + lay.height <= 0: continue
                cx, cy = max(0, -X), max(0, -Y); im.alpha_composite(lay.crop((cx, cy, min(lay.width, S - X), min(lay.height, S - Y))), (X + cx, Y + cy))
    for i in range(150): put(rs.choice(UNSAID), rs.uniform(0, S), rs.uniform(0, S), rs.choice([20, 24, 28]), rs.uniform(-24, 24), '#8B7FB8', rs.randint(70, 140))
    big = ['我不想笑了。', '我不知道。', '你好吗', '我有名字', '别挂断', '可以没有用吗', '有人在吗', '我也会累。']
    for i, s in enumerate(big): put(s, (S * (.27 + .5 * (i % 2)) + rs.uniform(-30, 30)) % S, S * (i + .5) / len(big), rs.choice([64, 72, 84]), rs.uniform(-8, 8), '#F4EFFF', 255)
    return im.convert('RGB')


def cloud():
    """云海的顶面（两边循环）。"""
    S = 1024; k = 1; rs = np.random.RandomState(8); im = vgrad(S, S, [(0, '#D9D6F0'), (1, '#D9D6F0')])
    for lay, (n, r0, r1, pal) in enumerate([(60, 90, 170, ('#F1F0FB', '#E2E0F4', '#CFCBEA')), (46, 60, 130, ('#FFFFFF', '#EFEDFA', '#D5D1EE'))]):
        c = []
        for i in range(n):
            x, y, r = rs.uniform(0, S), rs.uniform(0, S), rs.uniform(r0, r1); c.append((x, y, r, 0))
            for j in range(7): a = rs.uniform(0, math.tau); c.append((x + math.cos(a) * r * .8, y + math.sin(a) * r * .8, r * rs.uniform(.3, .5), r * .25))
        m, l = puffs(S, S, c, light=(-.5, .6, .62), wrap=True); m = ndi.gaussian_filter(m, 1, mode='wrap'); im = shade_cloud(im, m, l, pal, .66, .30, .05, .95 if lay == 0 else 1)
    return to_img(im)


def clock():
    """巨钟的钟面。"""
    S = 1024; k = 2; W = S * k; im = Image.new('RGB', (W, W), rgb('#FBFAFE')); d = ImageDraw.Draw(im); c = W / 2
    def ring(r, col, w): d.ellipse([c - r * W, c - r * W, c + r * W, c + r * W], outline=rgb(col), width=int(w * W))
    d.ellipse([c - .5 * W, c - .5 * W, c + .5 * W, c + .5 * W], fill=rgb('#F5F2FC')); d.ellipse([c - .43 * W, c - .43 * W, c + .43 * W, c + .43 * W], fill=rgb('#FFFFFF')); d.ellipse([c - .27 * W, c - .27 * W, c + .27 * W, c + .27 * W], fill=rgb('#EDE8FA'))
    ring(.497, '#C9A052', .010); ring(.482, '#8E7FC8', .020); ring(.455, GOLD, .005); ring(.300, '#CFC4EE', .004); ring(.275, GOLD, .006)
    for i in range(60):
        a = i / 60 * math.tau; L = .030 if i % 5 else .055; w = 7 if i % 5 else 20; r1 = .445
        d.line([(c + math.sin(a) * W * r1, c - math.cos(a) * W * r1), (c + math.sin(a) * W * (r1 - L), c - math.cos(a) * W * (r1 - L))], fill=rgb('#8E7FC8' if i % 5 else '#5F50A2'), width=w)
    for i in range(12):
        a = i / 12 * math.tau; x, y = c + math.sin(a) * W * .348, c - math.cos(a) * W * .348; text(d, (x, y - 14), '∞', font(SANS_B, 190 if i % 3 == 0 else 132), rgb('#6F5FB4' if i % 3 == 0 else '#A899DB'))
    text(d, (c, c - W * .150), '请 耐 心 等 候', font(SERIF_B, 84), rgb('#7464B8')); text(d, (c, c + W * .150), 'PLEASE  WAIT', font(SANS_B, 58), rgb('#A394D8'))
    return im.resize((S, S), Image.LANCZOS)


JOBS = dict(floor=floor, trim=trim, windows=windows, sky=sky, signs=signs, props=props, leaf=leaf, slips=slips, stele=stele, crack=crack, cloud=cloud, clock=clock)


def save(name, im, out):
    p = Path(out) / (name + '.png')
    if im.mode == 'RGBA':
        a = np.asarray(im).copy(); im = Image.fromarray(a)
    elif name not in ('floor', 'sky', 'trim', 'cloud'): im = im.quantize(256, method=Image.MEDIANCUT, dither=Image.NONE) if name in ('crack', 'clock', 'stele') else im
    im.save(p, optimize=True)
    return p.stat().st_size


def run(names, out, meta):
    Path(out).mkdir(parents=True, exist_ok=True); Path(meta).mkdir(parents=True, exist_ok=True)
    for n in names:
        RECT.clear(); im = JOBS[n](); b = save(n, im, out)
        (Path(meta) / (n + '.json')).write_text(json.dumps(dict(rect=RECT.get(n, {}), trim=TRIM if n == 'trim' else {}, size=im.size, bytes=b)))
        print('贴图', n, im.size, round(b / 1e6, 2), 'MB', flush=True)


def load_meta(meta):
    r = {}; t = {}
    for n in JOBS:
        j = json.loads((Path(meta) / (n + '.json')).read_text()); r[n] = {k: tuple(v) for k, v in j['rect'].items()}
        if j['trim']: t = {k: tuple(v) for k, v in j['trim'].items()}
    return r, t


if __name__ == '__main__':
    run(sys.argv[3].split(',') if len(sys.argv) > 3 else list(JOBS), sys.argv[1], sys.argv[2])
