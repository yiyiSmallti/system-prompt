"""贴图：全部用代码画，不含照片。平涂加手绘感的渐变和笔触，不用噪点。
用法：python paint.py <贴图名>…   名字见 JOBS；不带参数列出全部。"""
import sys, math, os, random
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage as ndi
from spec import *

NOTO = '/usr/share/fonts/opentype/noto/'
FONTDIR = Path(os.environ.get('CR_FONTS') or HERE / 'fonts')
FONT_FILES = dict(sans=(NOTO + 'NotoSansCJK-Regular.ttc', 2), bold=(NOTO + 'NotoSansCJK-Bold.ttc', 2), serif=(NOTO + 'NotoSerifCJK-Regular.ttc', 2), serifb=(NOTO + 'NotoSerifCJK-Bold.ttc', 2),
                  kai=(FONTDIR / 'WenKai.ttf', 0), kaib=(FONTDIR / 'WenKaiBold.ttf', 0), brush=(FONTDIR / 'MaShan.ttf', 0), happy=(FONTDIR / 'KuaiLe.ttf', 0), hand=(FONTDIR / 'LongCang.ttf', 0), quick=(FONTDIR / 'ZhiMang.ttf', 0), xiao=(FONTDIR / 'XiaoWei.ttf', 0))
SWAP = {'happy': {c: 'bold' for c in 'CAI0123456789'}, 'xiao': {'回': 'serif'}}      # 快乐体的 C 像「匚」，小薇体的「回」是实心的
USED = {}                    # 每种字体画过哪些字，做子集和查缺字用
_fonts = {}


def font(name, size):
    k = (name, max(4, int(round(size))))
    if k not in _fonts:
        f, i = FONT_FILES[name]
        _fonts[k] = ImageFont.truetype(str(f), k[1], index=i)
    return _fonts[k]


def rgb(h):
    if not isinstance(h, str):
        return tuple(int(round(c)) for c in h)
    h = PAL.get(h, h).lstrip('#')
    if len(h) == 3:
        h = ''.join(c * 2 for c in h)
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def mix(a, b, t):
    a, b = rgb(a), rgb(b)
    return tuple(int(round(x + (y - x) * t)) for x, y in zip(a, b))


SS = 2


class Art:
    """一张小画：坐标用成品像素，内部两倍大小画完再缩小。"""
    def __init__(s, w, h, bg='#FFFFFF', ss=SS):
        s.w, s.h, s.ss = w, h, ss
        s.im = Image.new('RGB', (w * ss, h * ss), rgb(bg))
        s.d = ImageDraw.Draw(s.im)

    def k(s, *v):
        return [x * s.ss for x in v]

    def rect(s, x0, y0, x1, y1, fill=None, r=0, line=None, lw=1):
        a = s.k(min(x0, x1), min(y0, y1), max(x0, x1) - 1 / s.ss, max(y0, y1) - 1 / s.ss)
        kw = dict(fill=rgb(fill) if fill else None, outline=rgb(line) if line else None, width=max(1, round(lw * s.ss)) if line else 0)
        s.d.rounded_rectangle(a, r * s.ss, **kw) if r else s.d.rectangle(a, **kw)

    def circle(s, x, y, r, fill=None, line=None, lw=1, ry=None):
        ry = ry or r
        s.d.ellipse(s.k(x - r, y - ry, x + r, y + ry), fill=rgb(fill) if fill else None, outline=rgb(line) if line else None, width=max(1, round(lw * s.ss)) if line else 0)

    def arc(s, x, y, r, a0, a1, col, lw=1, ry=None):
        ry = ry or r
        s.d.arc(s.k(x - r, y - ry, x + r, y + ry), a0, a1, fill=rgb(col), width=max(1, round(lw * s.ss)))

    def pie(s, x, y, r, a0, a1, col):
        s.d.pieslice(s.k(x - r, y - r, x + r, y + r), a0, a1, fill=rgb(col))

    def line(s, pts, col, lw=1):
        p = [(x * s.ss, y * s.ss) for x, y in pts]
        w = max(1, round(lw * s.ss))
        s.d.line(p, fill=rgb(col), width=w, joint='curve')
        if w > 3:
            for x, y in (p[0], p[-1]):
                s.d.ellipse((x - w / 2, y - w / 2, x + w / 2, y + w / 2), fill=rgb(col))

    def poly(s, pts, fill, line=None, lw=1):
        p = [(x * s.ss, y * s.ss) for x, y in pts]
        s.d.polygon(p, fill=rgb(fill))
        if line:
            s.d.line(p + p[:1], fill=rgb(line), width=max(1, round(lw * s.ss)), joint='curve')

    def grad(s, x0, y0, x1, y1, top, bot):
        a, b = np.array(rgb(top), float), np.array(rgb(bot), float)
        w, h = int(round((x1 - x0) * s.ss)), int(round((y1 - y0) * s.ss))
        t = np.linspace(0, 1, h)[:, None, None]
        s.im.paste(Image.fromarray(np.broadcast_to(a + (b - a) * t, (h, w, 3)).round().astype(np.uint8)), (int(round(x0 * s.ss)), int(round(y0 * s.ss))))

    def width(s, t, f, size, track=0):
        w = SWAP.get(f, {})
        if any(c in w for c in t):
            return sum(font(w.get(c, f), size * s.ss).getlength(c) for c in t) / s.ss + track * max(0, len(t) - 1)
        return font(f, size * s.ss).getlength(t) / s.ss + track * max(0, len(t) - 1)

    def text(s, x, y, t, f='sans', size=20, col='#333955', a='lt', track=0, fit=None, leading=1.45, rot=0):
        """a 两个字母：l/m/r 左中右，t/m/b 上中下。fit 是最大宽度，超了就缩字号。换行用 \\n。"""
        lines = t.split('\n')
        USED.setdefault(f, set()).update(c for c in t if c not in '\n ')
        if fit:
            w = max(s.width(L, f, size, track) for L in lines)
            if w > fit:
                size *= fit / w
                track *= fit / w
        fo = font(f, size * s.ss)
        th = size * leading * (len(lines) - 1) + size
        y0 = y - {'t': 0, 'm': th / 2, 'b': th}[a[1]]
        tgt, d, ox, oy = s.im, s.d, 0, 0
        if rot:
            m = int(max(max(s.width(L, f, size, track) for L in lines), th) * s.ss * 1.6) + 40
            tgt = Image.new('L', (m, m), 0)
            d = ImageDraw.Draw(tgt)
            ox, oy = x * s.ss - m / 2, y * s.ss - m / 2
        asc = fo.getmetrics()[0]
        for i, L in enumerate(lines):
            w = s.width(L, f, size, track)
            px = (x - {'l': 0, 'm': w / 2, 'r': w}[a[0]]) * s.ss - ox
            # 用字身框对齐：大多数中文字体的字身在基线上 0.88 到下 0.12
            base = (y0 + i * size * leading + size * .88) * s.ss - oy
            fill = 255 if rot else rgb(col)
            sw = SWAP.get(f, {})
            if track or any(c in sw for c in L):
                for ch in L:
                    fc = font(sw[ch], size * s.ss) if ch in sw else fo
                    d.text((px, base), ch, font=fc, fill=fill, anchor='ls')
                    px += fc.getlength(ch) + track * s.ss
            else:
                d.text((px, base), L, font=fo, fill=fill, anchor='ls')
        if rot:
            tgt = tgt.rotate(rot, Image.BICUBIC)
            s.im.paste(Image.new('RGB', tgt.size, rgb(col)), (int(ox), int(oy)), tgt)
        return size

    def vtext(s, x, y, t, f='serifb', size=20, col='#333955', gap=1.08, fit=None):
        """竖排，x 是列中线，y 是顶。"""
        USED.setdefault(f, set()).update(t)
        if fit and len(t) * size * gap > fit:
            size = fit / (len(t) * gap)
        fo = font(f, size * s.ss)
        sw = SWAP.get(f, {})
        for i, ch in enumerate(t):
            s.d.text((x * s.ss, (y + (i * gap + .88) * size) * s.ss), ch, font=font(sw[ch], size * s.ss) if ch in sw else fo, fill=rgb(col), anchor='ms')
        return size

    def paste(s, im, x, y, mask=None):
        s.im.paste(im, (int(round(x * s.ss)), int(round(y * s.ss))), mask)

    def done(s):
        return s.im.resize((s.w, s.h), Image.LANCZOS) if s.ss != 1 else s.im


# ---------------------------------------------------------------- 噪声和通用
def pnoise(w, h, fx, fy, seed, order=3):
    """周期噪声（左右、上下都能接上），0–1。"""
    r = np.random.default_rng(seed).random((fy, fx))
    y = (np.arange(h) + .5) / h * fy - .5
    x = (np.arange(w) + .5) / w * fx - .5
    return ndi.map_coordinates(r, np.meshgrid(y, x, indexing='ij'), order=order, mode='grid-wrap')


def fbm(w, h, fx, fy, seed, oct=4, gain=.5):
    s, a, t = np.zeros((h, w)), 1.0, 0.0
    for i in range(oct):
        s += a * pnoise(w, h, fx << i, fy << i, seed + i * 17)
        t += a
        a *= gain
    return s / t


def step(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def ramp(x, stops):
    """x 数组 -> 颜色，stops [(位置, 颜色)]。"""
    p = [a for a, _ in stops]
    c = np.array([rgb(b) for _, b in stops], float)
    return np.stack([np.interp(x, p, c[:, i]) for i in range(3)], -1)


def save(name, a, colors=None):
    TEX.mkdir(parents=True, exist_ok=True)
    im = a if isinstance(a, Image.Image) else Image.fromarray(np.clip(np.asarray(a) + .5, 0, 255).astype(np.uint8))
    if colors:
        im = im.quantize(colors, method=Image.MEDIANCUT if im.mode == 'RGB' else Image.FASTOCTREE, dither=Image.NONE)
    im.save(TEX / name, optimize=True)
    print(name, im.size, im.mode, (TEX / name).stat().st_size // 1024, 'KB', flush=True)


# ---------------------------------------------------------------- 调色板
def make_palette():
    n = 512 // PAL_N
    im = np.zeros((512, 512, 3))
    t = np.linspace(0, 1, n)[:, None]
    for i, k in enumerate(PAL_KEYS):
        c = np.array(rgb(k), float)
        top = np.clip(c + (255 - c) * .16, 0, 255)
        bot = c * np.array([.885, .875, .935])
        r, q = i // PAL_N, i % PAL_N
        u = step(0, 1, t)
        im[r * n:(r + 1) * n, q * n:(q + 1) * n] = (top + (bot - top) * u)[:, None, :]
    save('palette.png', im)


# ---------------------------------------------------------------- 木头、地板、墙、石头、天花板
def grain(w, h, seed, lines=26, wave=.55):
    """顺着 x 的木纹，0–1：几层拉长的噪声加山形纹，压成柔和的色阶。"""
    warp = fbm(w, h, 2, 3, seed, 3) * wave + pnoise(w, h, 1, 2, seed + 5) * wave
    y = (np.arange(h) + .5)[:, None] / h
    ph = (y + warp / 6) * lines
    ring = .5 + .5 * np.sin(2 * np.pi * (np.round(lines) * y + warp * lines / 5))
    fine = pnoise(w, h, 3, 150, seed + 9, 1)
    mid = pnoise(w, h, 2, 44, seed + 11)
    return np.clip(.50 * ring + .30 * mid + .20 * fine, 0, 1)


def make_wood():
    n = 1024
    g = .55 * grain(n, n, SEED + 1, 30, .34) + .45 * pnoise(n, n, 2, 60, SEED + 19)
    im = ramp(g, [(.12, '#EBCDA8'), (.36, '#F1D6B3'), (.55, '#F6DFC0'), (.76, '#FAE7CD'), (.95, '#FDEED9')])
    # 稀疏的深色细纹，一笔一笔的
    R = random.Random(SEED + 2)
    streak = np.zeros((n, n))
    for _ in range(70):
        y, x, L = R.random() * n, R.random() * n, R.uniform(120, 520)
        for i in range(int(L)):
            yy = int(y + 5 * math.sin((x + i) / 170 + y)) % n
            streak[yy, int(x + i) % n] = max(streak[yy, int(x + i) % n], math.sin(math.pi * i / L) * .5)
    streak = ndi.gaussian_filter(streak, (.7, 1.2), mode='wrap') * 1.7
    im = im + (np.array(rgb('#D2A67C')) - im) * np.clip(streak, 0, .55)[..., None]
    save('wood.png', im, 128)


def make_floor_wood():
    """教室的木地板：1.6 米一循环，16 条板，每条 10 厘米，暖金色。"""
    n = 1024
    R = random.Random(SEED + 3)
    im = np.zeros((n, n, 3))
    g = grain(n, n, SEED + 4, 14)
    rows, ph = 16, n // 16
    tones = ['#E9B878', '#E2AD6B', '#EFC287', '#DDA563', '#E6B26F', '#F0C68E', '#E0AA68']
    for r in range(rows):
        cuts = sorted(R.sample(range(0, n, 32), 2))
        if cuts[1] - cuts[0] < 260:
            cuts[1] = (cuts[0] + 480) % n
            cuts.sort()
        for j in range(2):
            a, b = cuts[j], cuts[(j + 1) % 2] + (n if j == 1 else 0)
            c = np.array(rgb(R.choice(tones)), float)
            xs = np.arange(a, b) % n
            off = R.randrange(n)
            gg = g[(np.arange(ph) + off) % n][:, (xs + off * 3) % n]
            col = c * (1 + (gg[..., None] - .5) * np.array([.12, .16, .22]))
            y0 = r * ph
            im[y0:y0 + ph][:, xs] = col
            im[y0:y0 + ph, xs[0]] = c * [.72, .66, .62]                     # 板头缝
            im[y0:y0 + ph, xs[1]] = c * [.86, .82, .80]
        im[r * ph] = im[r * ph] * [.74, .68, .64]                           # 板缝
        im[r * ph + 1] = im[r * ph + 1] * [.9, .87, .85]
        im[r * ph + 2:r * ph + 5] = im[r * ph + 2:r * ph + 5] * 1.035 + 3   # 缝下一道亮边
    # 打过蜡的地面：几片很淡的长条反光
    gl = step(.60, .82, pnoise(n, n, 2, 7, SEED + 6)) * .16
    im = im + (np.array(rgb('#FFE9C4')) - im) * gl[..., None]
    save('floor_wood.png', im, 200)


def make_floor_tile():
    """走廊、保健室、学生会室共用的浅色地砖，颜色由材质乘上去。1.8 米一循环，4×4 块。"""
    n = 1024
    R = random.Random(SEED + 7)
    im = np.zeros((n, n, 3))
    cloud = fbm(n, n, 4, 4, SEED + 8, 4)
    vein = step(.47, .5, fbm(n, n, 3, 3, SEED + 21, 5)) * step(.53, .5, fbm(n, n, 3, 3, SEED + 21, 5))
    t = n // 4
    for r in range(4):
        for c in range(4):
            v = 246 + R.uniform(-5, 5)
            im[r * t:(r + 1) * t, c * t:(c + 1) * t] = [v, v, v + 1]
    im += (cloud[..., None] - .5) * 15
    im -= vein[..., None] * [6, 6, 4]
    for k in range(4):
        for a, m in ((0, .90), (1, .955), (t - 1, .955)):
            im[k * t + a] *= m
            im[:, k * t + a] *= m
        im[k * t + 2:k * t + 5] = np.minimum(im[k * t + 2:k * t + 5] + 4, 255)
        im[:, k * t + 2:k * t + 5] = np.minimum(im[:, k * t + 2:k * t + 5] + 4, 255)
    save('floor_tile.png', im, 64)


def make_floor_lib():
    """图书馆的人字拼地板：1.6 米一循环，条 0.4×0.1 米。"""
    n, u = 1024, 64
    y, x = np.mgrid[0:n, 0:n]
    fx, fy = x / u, y / u
    i, j = np.floor(fx).astype(int), np.floor(fy).astype(int)
    m = (i - j) % 8
    hor = m < 4
    sx = np.where(hor, i - m, i)
    sy = np.where(hor, j, j - (7 - m))
    lu = np.where(hor, fx - sx, fy - sy)                # 沿条方向 0–4
    lv = np.where(hor, fy - j, fx - i)                  # 横向 0–1
    key = (sx % 16) * 31 + (sy % 16) * 57 + hor * 911
    rnd = np.random.default_rng(SEED + 10).random(4096)[key % 4096]
    tones = ramp(rnd, [(0, '#B07E57'), (.3, '#BC8A60'), (.6, '#C8976B'), (1, '#D3A578')])
    g = grain(n, n, SEED + 12, 14)
    gx = (lu * u + rnd * 777).astype(int) % n
    gy = (lv * u + rnd * 3331).astype(int) % n
    gg = g[gy, gx]
    im = tones * (1 + (gg[..., None] - .5) * np.array([.16, .20, .24]))
    e = np.minimum.reduce([lu, 4 - lu, lv, 1 - lv]) * u
    im *= np.where(e < 1.0, .66, np.where(e < 2.0, .86, 1.0))[..., None]
    hi = (e >= 2) & (e < 4) & ((lv < .1) | (lu < .1))
    im = np.where(hi[..., None], im * 1.05 + 3, im)
    save('floor_lib.png', im, 200)


def make_wall():
    n = 512
    a = fbm(n, n, 3, 3, SEED + 13, 3)
    b = pnoise(n, n, 5, 26, SEED + 14)            # 横向的淡刷痕
    v = 251 + (a - .5) * 7 + (b - .5) * 3
    save('wall.png', np.stack([v, v, v + 1], -1), 48)


def make_stone():
    """暖色石灰岩：2.56 米一循环，八层错缝砌块。"""
    n = 1024
    R = random.Random(SEED + 15)
    im = np.zeros((n, n, 3))
    rows, h = 8, 128
    f = fbm(n, n, 5, 7, SEED + 16, 4)
    for r in range(rows):
        k = 4
        off = (r % 2) * n // 8 + R.randint(-12, 12)
        xs = [int(off + c * n / k + R.randint(-14, 14)) for c in range(k)]
        for c in range(k):
            x0, x1 = xs[c], xs[(c + 1) % k] + (n if c == k - 1 else 0)
            t = np.array(rgb(R.choice(['#EFE6D3', '#E9DEC9', '#F3EBDB', '#E4D8C2', '#EDE2CF'])), float)
            ix = np.arange(x0, x1) % n
            im[r * h:(r + 1) * h][:, ix] = t
            for e, m in ((0, .83), (1, .9), (2, .95)):
                im[r * h:(r + 1) * h, ix[e]] *= m
            im[r * h:(r + 1) * h, ix[3:6]] = im[r * h:(r + 1) * h, ix[3:6]] * 1.02 + 2
        for e, m in ((0, .82), (1, .9), (2, .95)):
            im[r * h + e] *= m
        im[r * h + 3:r * h + 7] = im[r * h + 3:r * h + 7] * 1.02 + 2
        im[(r + 1) * h - 5:(r + 1) * h] *= .975
    im *= (1 + (f[..., None] - .5) * .10)
    save('stone.png', im, 128)


def make_ceil():
    """吸音板天花：1.2 米一循环，两块 0.6×1.2。"""
    n = 512
    im = np.full((n, n, 3), 249.0)
    im += (fbm(n, n, 3, 3, SEED + 18, 3)[..., None] - .5) * 7
    for k in (0, 256):
        im[k] *= .87
        im[k + 1] *= .94
        im[k + 2:k + 4] = 255
    im[:, 0] *= .87
    im[:, 1] *= .94
    im[:, 2:4] = np.minimum(im[:, 2:4] + 4, 255)
    for y in range(16, 256, 32):                       # 成排的小孔
        for x in range(16, n, 32):
            for k in (0, 256):
                im[k + y:k + y + 3, x:x + 3] *= .92
    save('ceil.png', im, 48)


# ---------------------------------------------------------------- 球堆画法：云、树冠、花团
def puffs(w, h, circles, light=(-.46, -.72, .52)):
    """把一堆圆当成球堆在一起，返回 (覆盖, 明暗 -1..1, 每像素属于哪个圆)。圆 = (x, y, r, 层高, 大形明暗, 大形权重)。"""
    top = np.full((h, w), -1e9, np.float32)
    lit = np.zeros((h, w), np.float32)
    cov = np.zeros((h, w), np.float32)
    idx = np.full((h, w), -1, np.int32)
    lx, ly, lz = np.array(light) / np.linalg.norm(light)
    for n, (cx, cy, r, z, big, wt) in enumerate(circles):
        x0, x1, y0, y1 = max(0, int(cx - r - 1)), min(w, int(cx + r + 2)), max(0, int(cy - r - 1)), min(h, int(cy + r + 2))
        if x0 >= x1 or y0 >= y1:
            continue
        yy, xx = np.ogrid[y0:y1, x0:x1]
        dx, dy = (xx - cx) / r, (yy - cy) / r
        d2 = dx * dx + dy * dy
        nz = np.sqrt(np.maximum(0, 1 - d2))
        c = np.clip((1 - np.sqrt(d2)) * r + .5, 0, 1)
        H = z + nz * r
        s = (dx * lx + dy * ly + nz * lz) * (1 - wt) + big * wt
        m = (c > .02) & (H > top[y0:y1, x0:x1])
        top[y0:y1, x0:x1][m] = H[m]
        lit[y0:y1, x0:x1][m] = np.broadcast_to(s, m.shape)[m]
        idx[y0:y1, x0:x1][m] = n
        cov[y0:y1, x0:x1] = np.maximum(cov[y0:y1, x0:x1], c)
    return cov, lit, idx


def crown_circles(R, cx, cy, rx, ry, big=7, small=42, sr=(.11, .19), light=(-.46, -.72, .52)):
    """一棵树冠：几个大球定形，大球上贴一层小球当叶团。"""
    L = np.array(light) / np.linalg.norm(light)
    out = []
    bigs = [(cx, cy, 1.0)]
    for i in range(big):
        a = 2 * math.pi * (i + R.uniform(-.3, .3)) / big
        bigs.append((cx + math.cos(a) * rx * .52, cy + math.sin(a) * ry * .50, R.uniform(.50, .68)))
    for bx, by, k in bigs:
        br = min(rx, ry) * (.72 if k == 1.0 else k * .86)
        for _ in range(small):
            t, p = R.uniform(0, 2 * math.pi), math.sqrt(R.random())
            nx, ny = math.cos(t) * p, math.sin(t) * p
            nz = math.sqrt(max(0, 1 - p * p))
            whole = np.array([(bx + nx * br - cx) / rx, (by + ny * br - cy) / ry, .75])
            whole /= np.linalg.norm(whole)
            s = float(np.dot((nx, ny, nz), L)) * .45 + float(whole @ L) * .55
            out.append((bx + nx * br, by + ny * br, br * R.uniform(*sr) * 1.25, nz * br, s + R.uniform(-.10, .10), .72))
    return out


def tone(lit, stops, soft=.02):
    """平涂色阶：stops [(阈值, 颜色)]，从暗到亮，交界稍微软一点。"""
    out = np.zeros(lit.shape + (3,), np.float32) + np.array(rgb(stops[0][1]), np.float32)
    for t, c in stops[1:]:
        k = np.clip((lit - t) / soft + .5, 0, 1)[..., None]
        out += (np.array(rgb(c), np.float32) - out) * k
    return out


BLOSSOM = [(-9, '#CF87AA'), (-.18, '#E3A3BF'), (.12, '#F2BFD2'), (.42, '#FBD8E3'), (.70, '#FFEDF2')]
LEAFY = [(-9, '#4F8E6C'), (-.18, '#68A677'), (.12, '#86BF7C'), (.42, '#A8D487'), (.70, '#CBE79B')]
FAR_LEAFY = [(-9, '#7FAFA5'), (-.1, '#94C0A4'), (.3, '#B0D3A8'), (.62, '#CBE3B4')]
FAR_BLOSSOM = [(-9, '#DBA6C3'), (-.1, '#EABDD1'), (.3, '#F6D3DF'), (.62, '#FCE7ED')]


class Pano:
    """左右相接的长画布。"""
    def __init__(s, w, h):
        s.w, s.h = w, h
        s.c = np.zeros((h, w, 3), np.float32)

    def put(s, x, y, col, a):
        h, w = a.shape
        y0, y1 = max(0, y), min(s.h, y + h)
        if y0 >= y1:
            return
        ix = np.arange(x, x + w) % s.w
        a = a[y0 - y:y1 - y, :, None]
        c = col[y0 - y:y1 - y] if getattr(col, 'ndim', 1) == 3 else np.array(rgb(col), np.float32)
        s.c[y0:y1, ix] += (c - s.c[y0:y1, ix]) * a

    def rect(s, x0, y0, x1, y1, col, a=1.0):
        x0, y0, x1, y1 = (int(round(v)) for v in (x0, y0, x1, y1))
        if x1 > x0 and y1 > y0:
            s.put(x0, y0, col, np.full((y1 - y0, x1 - x0), a, np.float32))

    def haze(s, y0, y1, col, a0, a1):
        y0, y1 = int(y0), int(y1)
        t = np.linspace(a0, a1, y1 - y0)[:, None, None]
        s.c[y0:y1] += (np.array(rgb(col), np.float32) - s.c[y0:y1]) * t

    def dots(s, x, y, r, col, a=1.0):
        """很多小圆点，x y r 是数组，col (n,3)。"""
        for X, Y, q, c in zip(x, y, r, col):
            k = int(q) + 1
            yy, xx = np.mgrid[-k:k + 1, -k:k + 1]
            s.put(int(X) - k, int(Y) - k, c, np.clip(q + .5 - np.hypot(xx, yy), 0, 1).astype(np.float32) * a)

    def tree(s, R, cx, cy, rx, ry, stops, big=7, small=42, sr=(.11, .19), dots=0, dotcol=None, trunk=None):
        w, h = int(rx * 2.7), int(ry * 2.7)
        if trunk:
            tw = rx * .10
            s.rect(cx - tw, cy, cx + tw, trunk, '#8A6A66')
            s.rect(cx - tw, cy, cx - tw * .2, trunk, '#A58380')
        cov, lit, _ = puffs(w, h, crown_circles(R, w / 2, h / 2, rx, ry, big, small, sr))
        ox, oy = int(cx - w / 2), int(cy - h / 2)
        s.put(ox, oy, tone(lit, stops, .05), cov)
        if dots:
            ys, xs = np.nonzero(cov > .9)
            if len(ys):
                pick = np.array([R.randrange(len(ys)) for _ in range(dots)])
                l = lit[ys[pick], xs[pick]]
                a, b, c = (np.array(rgb(v), np.float32) for v in dotcol)
                col = np.where((l > .35)[:, None], a, np.where((l > -.02)[:, None], b, c))
                s.dots(xs[pick] + ox, ys[pick] + oy, [R.uniform(1.2, 2.9) for _ in range(dots)], col, .85)


def make_view():
    W, H = 4096, 2048
    R = random.Random(SEED + 30)
    P = Pano(W, H)

    def Y(e):
        return (1 - view_v(e)) * H
    ppd = W / VIEW_DEG                                       # 每度多少像素（横向）
    # 天空
    e = np.interp((np.arange(H) + .5), [0, H * .2, H], [VIEW_TOP, VIEW_MID, VIEW_LOW])
    P.c[:] = ramp(e, [(-22, '#F8F1EF'), (-1, '#F8F1EF'), (2.5, '#EAF4FB'), (8, '#CDE7FB'), (18, '#A6D4F8'), (30, '#82C0F4'), (50, '#62ACEE'), (85, '#4A98E6')])[:, None, :]
    # 高空的丝状云
    ci = step(.52, .80, fbm(W, H // 2, 3, 9, SEED + 31, 4)) * np.interp(np.arange(H // 2), [0, H * .12, H * .34, H * .48], [0, .30, .34, 0])[:, None]
    P.c[:H // 2] += (255 - P.c[:H // 2]) * ci[..., None]

    # 积云：几个高低不一的山头堆起来，亮面白、背光蓝紫，底部化进天色
    def cloud(cx, base_e, w, h, far=0.0, heads=3):
        w, h = int(w), int(h)
        cw, ch = int(w * 1.35), int(h * 1.6)
        floor = ch * .84
        cs = []
        hs = [(R.uniform(-.30, .30) if heads < 3 else (i / (heads - 1) - .5) * .92 + R.uniform(-.08, .08), R.uniform(.50, .78)) for i in range(heads)]
        hs[R.randrange(heads)] = (R.uniform(-.16, .16), 1.0)
        for hx, hh in hs:
            X, tall, wide = cw / 2 + hx * w * .62, h * hh, w * (.17 + .13 * hh)
            for k in range(26):                                      # 山头：从下往上越来越窄的一堆球
                t = R.random() ** .8
                r = h * R.uniform(.15, .25) * (1.12 - .55 * t)
                x = X + R.uniform(-1, 1) * wide * (1 - .74 * t)
                y = floor - r * .6 - t * (tall - r)
                n = np.array([(x - X) / wide, -(t * 1.5 - .5), .75])
                big = float(n / np.linalg.norm(n) @ (np.array((-.46, -.72, .52)) / .999))
                cs.append((x, y, r, R.uniform(0, h * .16), big, .52))
                for _ in range(5):
                    a, q = R.uniform(-math.pi, 0), r * R.uniform(.26, .46)
                    cs.append((x + math.cos(a) * r * .82, y + math.sin(a) * r * .82, q, R.uniform(h * .05, h * .20), big, .60))
        for k in range(16):                                          # 底下一溜压扁的尾巴
            t = k / 15 * 2 - 1
            r = h * R.uniform(.11, .17) * (1.1 - .45 * abs(t))
            cs.append((cw / 2 + t * w * .40, floor - r * .5, r, 0, -.05, .6))
        cov, lit, _ = puffs(cw, ch, cs)
        yy = np.arange(ch)[:, None]
        low = step(floor - h * .60, floor, yy)
        lit = ndi.gaussian_filter(lit, 2.0)
        lit = lit * (1 - .82 * low) + (.10 - .28 * low) * low
        lit = lit + (ndi.gaussian_filter(lit, h * .07) - lit) * (.35 + .5 * low)
        cov = cov * step(floor + h * .10, floor - h * .22, yy)
        col = ramp(lit, [(-.30, '#BACDEE'), (-.02, '#D3E1F5'), (.22, '#EAF1FA'), (.44, '#FBFCFE'), (1, '#FFFFFF')])
        sky = P.c[int(np.clip(Y(base_e + 4), 0, H - 1)), 0]
        col = col + (sky - col) * far
        P.put(int(cx - cw / 2), int(Y(base_e) - floor), col.astype(np.float32), ndi.gaussian_filter(cov, .8).astype(np.float32))
    for a in ((330, 13.0, 900, 350, .04, 4), (1290, 21.0, 620, 210, .02, 3), (2030, 11.0, 1040, 430, .05, 5), (2790, 23.5, 500, 160, .0, 2), (3480, 14.0, 860, 340, .04, 4),
              (860, 6.6, 560, 120, .24, 3), (1600, 5.6, 480, 96, .30, 3), (2570, 6.2, 640, 130, .26, 4), (3080, 5.2, 420, 80, .32, 2), (3890, 7.0, 520, 116, .26, 3), (60, 5.0, 380, 74, .32, 2)):
        cloud(*a)

    # 三层远山
    xx = np.arange(W)
    yy = np.arange(H)[:, None]

    def ridge(seed, base, amp, f):
        n = sum(pnoise(W, 1, f << i, 1, seed + i)[0] * .5 ** i for i in range(5)) / 1.94
        return base + (n - .32) * amp
    for seed, base, amp, f, top, low, dark in ((61, 3.4, 9.5, 5, '#94B6E6', '#CADFF5', '#80A5DB'), (71, 1.6, 6.0, 7, '#7FA5D8', '#BDD6EF', '#6E95CC'), (81, .2, 3.6, 9, '#83B0B4', '#BFDCCB', '#6FA0A4')):
        rg = Y(0) - ridge(seed, base, amp, f) * (Y(0) - Y(10)) / 10
        a = np.clip(yy - rg[None], 0, 1)
        t = np.clip((yy - rg[None]) / (Y(-1) - rg[None]), 0, 1)
        col = np.array(rgb(top), np.float32) + (np.array(rgb(low), np.float32) - np.array(rgb(top), np.float32)) * (t ** .8)[..., None]
        n = fbm(W, H // 4, 26, 5, seed + 9, 2)
        n = np.repeat(n, 4, 0)
        sh = np.roll(n, -5, 1) - np.roll(n, 5, 1) + (np.roll(rg, -26) - np.roll(rg, 26))[None] * -.0011
        fac = step(-.004, .040, sh) * (1 - t) ** .6
        col = col + (np.array(rgb(dark), np.float32) - col) * (fac * .34)[..., None]
        y0, y1 = int(rg.min()) - 2, int(Y(-3))
        P.put(0, y0, col[y0:y1].astype(np.float32), a[y0:y1].astype(np.float32))
    P.haze(Y(3), Y(-2.2), '#EFF5FB', 0, .62)
    P.haze(Y(-2.2), H, '#E3EEDF', .92, .92)

    # 城：从远到近六层，房子越近越大，层与层之间夹树和雾
    walls = ['#FCF8F0', '#F4ECE0', '#EAEFF8', '#F8E6DC', '#E9E6F3', '#FFFFFF', '#F1F0E6']
    roofs = ['#DD9980', '#93A8CC', '#A9BCA2', '#EBD9BD', '#C8CEDF', '#D7A7A0', '#8EA0C0']
    for k in range(6):
        b = -1.3 - k * 1.25
        s = 1 + k * .55
        fog = max(0, .46 - k * .09)
        for _ in range(int(150 / s ** .7)):
            x = R.uniform(0, W)
            w, h = R.uniform(18, 44) * s, R.uniform(13, 34) * s * (1.5 if R.random() < .12 else 1)
            y = Y(b) + R.uniform(-5, 9) * s
            wc = mix(R.choice(walls), '#EDF4FB', fog)
            sc = mix(mix(wc, '#9FACD4', .42), '#EDF4FB', fog * .5)
            rc = mix(R.choice(roofs), '#EDF4FB', fog)
            sw = w * R.uniform(.24, .4)
            P.rect(x, y - h, x + w, y + 14 * s, wc)
            P.rect(x + w - sw, y - h, x + w, y + 14 * s, sc)
            if R.random() < .55:                             # 坡顶
                rh = R.uniform(4, 8) * s
                for i in range(int(rh)):
                    q = i / rh
                    P.rect(x - 2 * s + (1 - q) * w * .16, y - h - rh + i, x + w + 2 * s - (1 - q) * w * .16, y - h - rh + i + 1, rc)
            else:
                P.rect(x - s, y - h - 2.4 * s, x + w + s, y - h, rc)
                if R.random() < .5:
                    P.rect(x + w * .2, y - h - 7 * s, x + w * .42, y - h - 2.4 * s, mix(wc, '#A9B4D6', .25))
            n = max(1, int((w - sw) / (7.5 * s)))
            for r in range(max(1, int(h / (8.5 * s)))):
                for c in range(n):
                    X = x + (c + .5) * (w - sw) / n
                    Yy = y - h + (r + .62) * 8.5 * s
                    P.rect(X - 1.5 * s, Yy - 2 * s, X + 1.5 * s, Yy + 1.6 * s, mix('#8FB2DC', wc, .22 + fog))
        for _ in range(int(64 / s ** .5)):
            P.tree(R, R.uniform(0, W), Y(b - .35) + R.uniform(-3, 9) * s, R.uniform(15, 34) * s, R.uniform(10, 19) * s, FAR_BLOSSOM if R.random() < .42 else FAR_LEAFY, 5, 12, (.2, .34))
        P.haze(Y(b + 1.4), Y(b - 1.2), '#F0F5F8', fog * .10, fog * .55)
    # 电波塔
    tx, ty = 2320, Y(-1.6)
    for i in range(250):
        q = i / 250
        w = 2 + 17 * q ** 1.7
        c = mix('#F08A78' if int(q * 9) % 2 == 0 else '#FBF6F2', '#EDF4FB', .22)
        for sx in (-1, 1):
            P.rect(tx + sx * w - 1.6, ty - 250 + i, tx + sx * w + 1.6, ty - 249 + i, c)
        if i % 18 == 0:
            P.rect(tx - w, ty - 250 + i, tx + w, ty - 247 + i, c)
    P.rect(tx - 1.5, ty - 290, tx + 1.5, ty - 250, '#F2A092')
    P.rect(tx - 13, ty - 168, tx + 13, ty - 158, '#FBF6F2')

    # 学园对面的一翼，白墙蓝灰顶
    def wing(x0, w, e0, floors, fw):
        fh = 74
        y1 = Y(e0)
        y0 = y1 - floors * fh
        P.rect(x0, y0, x0 + w, y1 + 200, '#FBF6EC')
        P.rect(x0 + w, y0, x0 + w + 52, y1 + 200, '#C9CBE4')
        P.rect(x0 - 8, y0 - 14, x0 + w + 8, y0, '#8FA4C6')
        P.rect(x0 + w + 8, y0 - 14, x0 + w + 58, y0, '#7388B2')
        P.rect(x0 - 8, y0, x0 + w, y0 + 5, '#D9D3DF')
        for i in range(int(w // 26)):
            P.rect(x0 + 8 + i * 26, y0 - 34, x0 + 10 + i * 26, y0 - 14, '#C4CDDE')
        P.rect(x0 + 4, y0 - 36, x0 + w, y0 - 33, '#D5DCE8')
        for f in range(floors):
            y = y0 + f * fh
            P.rect(x0, y + fh - 9, x0 + w, y + fh - 3, '#E8DFD6')
            n = int(w // fw)
            for i in range(n):
                X = x0 + (i + .14) * w / n
                q = w / n * .74
                P.rect(X - 2, y + 15, X + q + 2, y + 57, '#D3D9E6')
                P.rect(X, y + 17, X + q, y + 55, '#9CC6EC')
                P.rect(X, y + 17, X + q, y + 30, '#C2E0F6')
                P.rect(X + q * .5 - 1.5, y + 17, X + q * .5 + 1.5, y + 55, '#F4F6FA')
                P.rect(X, y + 32, X + q, y + 35, '#F4F6FA')
                if R.random() < .4:
                    P.rect(X, y + 17, X + q * .24, y + 55, '#FBF3E2')
    wing(2700, 900, -8.6, 3, 74)
    P.rect(3090, Y(-8.6) - 3 * 74 - 130, 3210, Y(-8.6) - 3 * 74 - 14, '#FBF6EC')          # 钟楼
    P.rect(3210, Y(-8.6) - 3 * 74 - 130, 3240, Y(-8.6) - 3 * 74 - 14, '#C9CBE4')
    for i in range(46):
        P.rect(3080 + i * 1.65, Y(-8.6) - 3 * 74 - 130 - i, 3250 - i * 1.9, Y(-8.6) - 3 * 74 - 129 - i, '#7F97C2')
    P.dots([3150], [Y(-8.6) - 3 * 74 - 78], [30], np.array([rgb('#B9C6DE')], np.float32))
    P.dots([3150], [Y(-8.6) - 3 * 74 - 78], [26], np.array([rgb('#FFFFFF')], np.float32))
    P.rect(3148.5, Y(-8.6) - 3 * 74 - 97, 3151.5, Y(-8.6) - 3 * 74 - 77, '#4C5B86')
    P.rect(3150, Y(-8.6) - 3 * 74 - 79.5, 3165, Y(-8.6) - 3 * 74 - 76.5, '#4C5B86')

    # 近处的树冠：樱花为主，夹几棵新绿
    pink, green = ('#FFF6F9', '#FCE0E9', '#E9A6C2'), ('#E2F3B0', '#B9DD8C', '#5C9C70')
    row = []
    for k, (e0, n, rx) in enumerate(((-9.5, 17, (95, 150)), (-14.0, 13, (150, 215)), (-19.5, 11, (190, 270)))):
        for i in range(n):
            x = (i + R.uniform(.1, .9)) * W / n
            r = R.uniform(*rx)
            row.append((k, x, Y(e0) + R.uniform(-26, 26), r, r * R.uniform(.66, .82), R.random() < (.26, .24, .10)[k]))
    for k, x, y, rx, ry, g in row:
        if 2660 < x < 3680 and k == 0:
            y += 60
        P.tree(R, x, y, rx, ry, LEAFY if g else BLOSSOM, 8, 64, (.085, .15), int(rx * 9), green if g else pink, y + ry * 1.5)
    P.haze(Y(-4), Y(-13), '#F6F0F4', .10, 0)
    im = Image.fromarray(np.clip(P.c, 0, 255).astype(np.uint8)).resize((W // 2, H // 2), Image.LANCZOS)
    save('view.png', im)


# ---------------------------------------------------------------- 叶片图集
def blossom_stamp(R, r, tint):
    """一朵五瓣樱花，RGBA，半径 r 像素。tint 0 暗 1 亮。"""
    s = 3
    n = int(r * 2 + 4) * s
    im = Image.new('RGBA', (n, n), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    c = n / 2
    sq, a0, tilt = R.uniform(.62, 1.0), R.uniform(0, 72), R.uniform(0, math.pi)
    base = [mix('#E59BB8', '#F3BACE', R.random()), mix('#F4BDD0', '#FBD3DF', R.random()), mix('#FBD6E1', '#FFEFF4', R.random())][tint]
    edge = mix(base, '#D27FA2', .34)

    def pt(a, q):
        x, y = math.cos(a) * q, math.sin(a) * q
        x, y = x * math.cos(tilt) + y * math.sin(tilt), (-x * math.sin(tilt) + y * math.cos(tilt)) * sq
        return c + (x * math.cos(tilt) - y * math.sin(tilt)) * s, c + (x * math.sin(tilt) + y * math.cos(tilt)) * s
    for i in range(5):
        a = math.radians(a0 + i * 72)
        p = [(0, .02), (-.36, .36), (-.44, .66), (-.30, .93), (-.10, 1.0), (0, .87), (.10, 1.0), (.30, .93), (.44, .66), (.36, .36)]
        P = [pt(a + w, q * r) for w, q in p]
        d.polygon(P, fill=base + (255,))
        d.line(P + P[:1], fill=edge + (255,), width=max(1, s * r // 14))
    for i in range(5):
        a = math.radians(a0 + i * 72)
        d.line([pt(a, r * .10), pt(a, r * .46)], fill=mix(base, '#CF6D94', .55) + (255,), width=max(1, s * r // 11))
    x, y = pt(0, 0)
    q = r * .17 * s
    d.ellipse((x - q, y - q, x + q, y + q), fill=rgb('#D9668F') + (255,))
    for i in range(5):
        x, y = pt(math.radians(a0 + 36 + i * 72), r * .34)
        q = r * .065 * s
        d.ellipse((x - q, y - q, x + q, y + q), fill=rgb('#F9DE8B') + (255,))
    return im.resize((n // s, n // s), Image.LANCZOS)


def limb(R, x, y, a, w, L, depth, segs, tips, bend=0.0, up=0.0):
    """递归长枝条。segs [(x0,y0,x1,y1,w0,w1)]，tips [(x,y,深度)] 是能开花的地方。"""
    n = max(4, int(L / 34))
    side, gap = R.choice((-1, 1)), R.randint(2, 4)
    for i in range(n):
        t = i / n
        a += R.uniform(-.15, .15) + bend / n
        q = w * (1 - .70 * t)
        x1, y1 = x + math.cos(a) * L / n, y + math.sin(a) * L / n
        segs.append((x, y, x1, y1, q, w * (1 - .70 * (t + 1 / n))))
        x, y = x1, y1
        gap -= 1
        if depth > 0 and gap <= 0 and i < n - 1:                      # 左右交替出枝
            side, gap = -side, R.randint(3, 6) if depth > 1 else R.randint(2, 4)
            limb(R, x, y, a + side * R.uniform(.45, .95), q * R.uniform(.45, .62), L * R.uniform(.26, .46) * (1.1 - .5 * t), depth - 1, segs, tips, bend * .4 - side * up)
        if depth < 2 and i > n * .3 and R.random() < .5:
            tips.append((x, y, depth))
    tips.append((x, y, depth))


def sakura_card(seed, w, h, starts, count, clusters):
    R = random.Random(seed)
    s = 2
    im = Image.new('RGBA', (w * s, h * s), (0, 0, 0, 0))
    segs, tips = [], []
    for st in starts:
        limb(R, *st[:6], segs, tips, *st[6:])
    tips = [t for t in tips if 30 < t[0] < w * s - 60 and 60 < t[1] < h * s - 60]
    R.shuffle(tips)
    keep = []
    for t in tips:                                                    # 花团之间留空
        if all(math.hypot(t[0] - k[0], t[1] - k[1]) > 58 for k in keep):
            keep.append(t)
    tips = keep[:clusters]
    layers = {0: [], 1: [], 2: []}
    for x, y, dep in tips:
        rr = R.uniform(46, 88)
        for _ in range(int(count * rr / 66)):
            q, a = rr * R.random() ** .55, R.uniform(0, 2 * math.pi)
            bx, by = x + math.cos(a) * q, y + math.sin(a) * q * .84
            t = .5 + R.uniform(-.42, .42) - (by - y) / rr * .50 - (bx - x) / rr * .14
            layers[0 if t < .30 else 1 if t < .68 else 2].append((bx, by, R.uniform(13, 21)))
    stamps = {t: [[blossom_stamp(R, r, t) for _ in range(9)] for r in (14, 17, 21)] for t in range(3)}
    d = ImageDraw.Draw(im)

    def lay(t):
        for x, y, r in layers[t]:
            st = stamps[t][min(2, int((r - 13) / 2.7))][R.randrange(9)]
            X, Y = int(x - st.width / 2), int(y - st.height / 2)
            if 2 < X < w * s - st.width - 2 and 2 < Y < h * s - st.height - 2:
                im.alpha_composite(st, (X, Y))
    lay(0)
    for x0, y0, x1, y1, a, b in segs:
        q = max(5.0, (a + b) / 2)
        d.line((x0, y0, x1, y1), fill=rgb('#76545C') + (255,), width=int(round(q)))
        d.ellipse((x1 - q / 2, y1 - q / 2, x1 + q / 2, y1 + q / 2), fill=rgb('#76545C') + (255,))
        if q > 8:
            d.line((x0, y0 - q * .24, x1, y1 - q * .24), fill=rgb('#A07C7C') + (255,), width=int(q * .30))
    lay(1)
    for x, y, dep in tips:
        if R.random() < .5:                                           # 嫩叶
            a, q = R.uniform(0, 6.28), R.uniform(17, 27)
            x, y = x + math.cos(a) * 40, y + math.sin(a) * 40
            c = mix('#C98A6B', '#A9C878', R.random())
            d.polygon([(x, y), (x + math.cos(a - .4) * q * .6, y + math.sin(a - .4) * q * .6), (x + math.cos(a) * q * 1.5, y + math.sin(a) * q * 1.5), (x + math.cos(a + .4) * q * .6, y + math.sin(a + .4) * q * .6)], fill=c + (255,))
    lay(2)
    return im.resize((w, h), Image.LANCZOS)


def leaf_shape(L, W, tip=1.0, n=9):
    """叶子轮廓（尖头椭圆），沿 +x。"""
    up = [(L * t, -W * math.sin(math.pi * t ** .8) * (1 - .15 * t * tip)) for t in np.linspace(0, 1, n)]
    return up + [(x, -y) for x, y in reversed(up[1:-1])]


def heart_shape(L, W):
    p = [(0, 0), (-.10, -.34), (.06, -.52), (.30, -.52), (.55, -.36), (.80, -.15), (1, 0)]
    p = [(a * L, b * W) for a, b in p]
    return p + [(x, -y) for x, y in reversed(p[1:-1])]


def put_leaf(d, x, y, a, shape, light, dark, vein, k=1.0):
    ca, sa = math.cos(a), math.sin(a)

    def T(p):
        return x + (p[0] * ca - p[1] * sa) * k, y + (p[0] * sa + p[1] * ca) * k
    P = [T(p) for p in shape]
    d.polygon(P, fill=rgb(light) + (255,))
    m = [p for p in shape if p[1] >= 0] + [(0, 0)]
    m.sort(key=lambda p: p[0])
    d.polygon([T((0, 0))] + [T(p) for p in m] + [T((max(p[0] for p in shape), 0))], fill=rgb(dark) + (255,))
    L = max(p[0] for p in shape)
    W = max(p[1] for p in shape)
    d.line([T((0, 0)), T((L * .94, 0))], fill=rgb(vein) + (255,), width=max(1, int(W * k * .13)))
    for t in (.28, .48, .67):
        for s in (-1, 1):
            d.line([T((L * t, 0)), T((L * (t + .14), s * W * .62 * (1 - t * .35)))], fill=mix(vein, light if s < 0 else dark, .45) + (255,), width=max(1, int(W * k * .07)))


def make_leaf():
    A = Image.new('RGBA', (LEAF_W, LEAF_H), (0, 0, 0, 0))

    def cell(name, im):
        x, y, w, h = LEAF[name]
        assert im.size == (w, h), (name, im.size, w, h)
        A.paste(im, (x, y))

    def canvas(name, s=3):
        _, _, w, h = LEAF[name]
        im = Image.new('RGBA', (w * s, h * s), (0, 0, 0, 0))
        return im, ImageDraw.Draw(im), w * s, h * s

    def small(name, im):
        _, _, w, h = LEAF[name]
        cell(name, im.resize((w, h), Image.LANCZOS))
    cell('sakura1', sakura_card(SEED + 41, 1024, 512, [(-10, 800, -.42, 46, 1700, 2, .34, .25), (-10, 300, -.02, 26, 1000, 1, .34, .2)], 24, 74))
    cell('sakura2', sakura_card(SEED + 47, 1024, 512, [(-10, 180, .18, 34, 1700, 2, .22, .2), (820, -10, 1.05, 20, 700, 1, -.5, .2)], 20, 58))
    R = random.Random(SEED + 50)
    greens = [('#A6D68B', '#7DBB73', '#D5EFB6'), ('#93CB80', '#69AC6B', '#C6E8A6'), ('#7FBF78', '#579A66', '#B4DE9C'), ('#B9E097', '#8FC97B', '#E2F5C4')]
    for name in ('ivy1', 'ivy2'):                             # 垂下来的常春藤
        im, d, w, h = canvas(name)
        for k in range(3):
            x, y, a = w * (.32 + .18 * k), 0, math.pi / 2
            end = h * (.97 - .2 * ((k + (name == 'ivy2')) % 3))
            pts = []
            while y < end:
                pts.append((x, y))
                a = math.pi / 2 + .32 * math.sin(y / 170 + k * 2 + (name == 'ivy2'))
                x += math.cos(a) * 26
                y += math.sin(a) * 26
            d.line(pts, fill=rgb('#6E9A5E') + (255,), width=7)
            for i, (px, py) in enumerate(pts[1:-1:2]):
                g = greens[R.randrange(4)]
                side = -1 if i % 2 else 1
                q = R.uniform(78, 116) * (1 - .35 * py / h)
                put_leaf(d, px, py, math.pi / 2 - side * R.uniform(.6, 1.25), heart_shape(q, q * .92), *g)
            put_leaf(d, *pts[-1], math.pi / 2, heart_shape(58, 50), *greens[3])
        small(name, im)
    for name in ('twig1', 'twig2'):                           # 盆栽的一枝，根在下面中间
        im, d, w, h = canvas(name)
        bx, by, a = w * .5, h - 4, -math.pi / 2 + (.12 if name == 'twig1' else -.16)
        pts = [(bx, by)]
        for i in range(9):
            a += R.uniform(-.09, .09)
            pts.append((pts[-1][0] + math.cos(a) * h * .088, pts[-1][1] + math.sin(a) * h * .088))
        d.line(pts, fill=rgb('#8C7A5B') + (255,), width=11)
        for i in range(2, 10):
            for side in (-1, 1):
                q = h * R.uniform(.25, .33) * (1.05 - .04 * i)
                put_leaf(d, *pts[i], a + side * R.uniform(.70, 1.15), leaf_shape(q, q * .24), *greens[R.randrange(3)])
        put_leaf(d, *pts[-1], a, leaf_shape(h * .22, h * .06), *greens[3])
        small(name, im)
    im, d, w, h = canvas('fern')                              # 蕨类，一丛拱起的羽叶
    for k in range(9):
        t = (k - 4) / 4
        a = -math.pi / 2 + t * 1.15
        x, y = w / 2 + t * 26, h - 6
        g = greens[(k * 2) % 3]
        for i in range(17):
            a += t * .062
            x1, y1 = x + math.cos(a) * h * .056, y + math.sin(a) * h * .056
            d.line((x, y, x1, y1), fill=rgb(g[1]) + (255,), width=8)
            q = h * .17 * math.sin(math.pi * (i + 2.4) / 20) * (1 if i < 14 else .7)
            if i > 1:
                for s in (-1, 1):
                    put_leaf(d, x1, y1, a + s * .98, leaf_shape(q, q * .20), *g)
            x, y = x1, y1
    small('fern', im)

    def clump(name, stops, dotcol, flat):
        _, _, w, h = LEAF[name]
        s = 2
        cs = crown_circles(R, w * s * .5, h * s * (.56 if flat else .5), w * s * .36, h * s * .36, 9, 90, (.10, .17))
        cov, lit, _ = puffs(w * s, h * s, cs)
        if flat:                                              # 树篱：底边是平的
            cov[int(h * s * .97):] = 0
        col = tone(lit, stops, .05)
        ys, xs = np.nonzero(cov > .9)
        for _ in range(int(len(ys) / 160)):
            i = R.randrange(len(ys))
            l = lit[ys[i], xs[i]]
            c = dotcol[0] if l > .35 else dotcol[1] if l > 0 else dotcol[2]
            q = R.uniform(1.6, 3.6)
            yy, xx = np.ogrid[-4:5, -4:5]
            m = np.clip(q + .5 - np.hypot(xx, yy), 0, 1)[..., None]
            y0, x0 = ys[i] - 4, xs[i] - 4
            if y0 > 0 and x0 > 0 and y0 + 9 < h * s and x0 + 9 < w * s:
                col[y0:y0 + 9, x0:x0 + 9] += (np.array(rgb(c), np.float32) - col[y0:y0 + 9, x0:x0 + 9]) * m
        cell(name, Image.fromarray(np.dstack([np.clip(col, 0, 255), cov * 255]).astype(np.uint8), 'RGBA').resize((w, h), Image.LANCZOS))
    clump('bush', LEAFY, ('#E2F3B0', '#B9DD8C', '#5C9C70'), True)
    clump('crown', BLOSSOM, ('#FFF6F9', '#FCE0E9', '#E9A6C2'), False)
    im, d, w, h = canvas('mum')                               # 橙色菊花：Claude 的纹样
    for ring, (n, r, c) in enumerate(((13, .49, '#E9834A'), (13, .39, '#F29A5C'), (11, .28, '#F8B274'), (8, .18, '#FCCB92'))):
        for i in range(n):
            a = 2 * math.pi * (i + ring * .5) / n
            q = w * r
            P = [(w / 2 + math.cos(a + v) * q * u, h / 2 + math.sin(a + v) * q * u) for v, u in ((0, .05), (-.17, .55), (-.15, .86), (0, 1), (.15, .86), (.17, .55))]
            d.polygon(P, fill=rgb(c) + (255,))
            d.line(P + P[:1], fill=mix(c, '#B9501F', .42) + (255,), width=4)
    d.ellipse((w * .43, h * .43, w * .57, h * .57), fill=rgb('#D98A35') + (255,))
    small('mum', im)
    im, d, w, h = canvas('rose')                              # 白玫瑰：会长桌上那枝
    for i, (n, r, c) in enumerate(((6, .47, '#E3DDF1'), (6, .38, '#EFEBF8'), (5, .28, '#F8F6FC'), (4, .18, '#FFFFFF'))):
        for j in range(n):
            a = 2 * math.pi * (j + i * .45) / n
            q = w * r * .62
            x, y = w / 2 + math.cos(a) * w * r * .45, h / 2 + math.sin(a) * h * r * .45
            d.ellipse((x - q, y - q, x + q, y + q), fill=rgb(c) + (255,), outline=rgb('#C9BFE3') + (255,), width=4)
    d.arc((w * .42, h * .42, w * .58, h * .58), 20, 300, fill=rgb('#B9ADDB') + (255,), width=6)
    small('rose', im)
    for name, g in (('leaf1', greens[1]), ('leaf2', greens[2])):
        im, d, w, h = canvas(name)
        put_leaf(d, 8, h / 2, 0, leaf_shape(w - 16, h * .46), *g)
        small(name, im)
    for i, name in enumerate(('petal1', 'petal2', 'petal3', 'petal4')):
        im, d, w, h = canvas(name, 6)
        a, c = 1.7 * i, ('#FBD3DF', '#F8C3D4', '#FDE3EB', '#F5B7CB')[i]
        P = [(w / 2 + math.cos(a + v) * w * .47 * u, h / 2 + math.sin(a + v) * h * .47 * u) for v, u in ((0, .72), (.35, 1), (.8, .92), (1.4, .72), (2.2, .72), (3.14, .98), (-2.2, .72), (-1.4, .72), (-.8, .92), (-.35, 1))]
        d.polygon(P, fill=rgb(c) + (255,))
        d.line([(w / 2 + math.cos(a) * w * .1, h / 2 + math.sin(a) * h * .1), (w / 2 - math.cos(a) * w * .42, h / 2 - math.sin(a) * h * .42)], fill=mix(c, '#D9789B', .5) + (255,), width=9)
        small(name, im)
    im, d, w, h = canvas('grass')
    for i in range(46):
        x = w * R.uniform(.05, .95)
        q, b = h * R.uniform(.45, .97), R.uniform(-.16, .16) * w
        c = R.choice(['#8CCB78', '#A9DB88', '#74B76C', '#C4E79C'])
        d.polygon([(x - 13, h), (x + 13, h), (x + b * .5 + 7, h - q * .6), (x + b, h - q), (x + b * .5 - 8, h - q * .6)], fill=rgb(c) + (255,))
    small('grass', im)
    im, d, w, h = canvas('tulip')
    for i in range(26):
        x, q, b = w * R.uniform(.05, .95), h * R.uniform(.25, .5), R.uniform(-.1, .1) * w
        d.polygon([(x - 15, h), (x + 15, h), (x + b, h - q)], fill=rgb(R.choice(['#8CCB78', '#74B76C'])) + (255,))
    for i in range(9):
        x, y = w * (.09 + i * .102) + R.uniform(-14, 14), h * R.uniform(.12, .38)
        c = ['#F6A6BC', '#FAD96C', '#F08470', '#FFFFFF', '#C9BFE8'][i % 5]
        d.line((x, y, x + R.uniform(-14, 14), h), fill=rgb('#74B76C') + (255,), width=11)
        q = w * .045
        d.polygon([(x - q, y - q * 1.1), (x - q * .5, y - q * .4), (x, y - q * 1.35), (x + q * .5, y - q * .4), (x + q, y - q * 1.1), (x + q * .95, y + q * .6), (x, y + q * 1.3), (x - q * .95, y + q * .6)], fill=rgb(c) + (255,))
        d.polygon([(x, y - q * 1.35), (x + q * .5, y - q * .4), (x + q, y - q * 1.1), (x + q * .95, y + q * .6), (x, y + q * 1.3)], fill=mix(c, '#B77FA8', .25) + (255,))
    small('tulip', im)
    # 透明处填上最近的颜色，缩小时边上不发黑
    a = np.array(A)
    _, (iy, ix) = ndi.distance_transform_edt(a[..., 3] < 200, return_indices=True)
    a[..., :3] = a[iy, ix, :3]
    im = Image.fromarray(a, 'RGBA')
    save('leaf.png', im, 256)


# ---------------------------------------------------------------- 书脊
TITLES = dict(
    novel='夏目的猫|雨夜来信|海边的末班车|第七个樱花季|晚风便利店|月台上的你|纸飞机航线|凌晨三点的猫|夜航船|没有寄出的信|鲸落之前|旧城区漫步|玻璃海|长夜漫谈|未读消息|在吗|草稿箱|雪国铁道|灯塔看守人|镜中的城|樱花道 17 号|会说话的抽屉|明天见|对不起我睡着了|小镇图书馆|白米饭颂|春日迟迟|河堤上的夏天|月亮忘了关灯|我只是 AI'.split('|'),
    text='高中数学 必修一|高中数学 必修二|高中物理|高中化学|高中生物|语文读本|英语语法新讲|世界历史|中国地理|现代汉语词典|成语大词典|古汉语常用字|几何原本|微积分初步|数学归纳法|概率论入门|线性代数|天文图鉴|植物图鉴|鱼类图鉴|鲸鱼大百科|人体结构图解|镜原市志|潜川学园校史|镜原地图集|经济学常识|逻辑学导论|统计学的故事'.split('|'),
    classic='论语|诗经|楚辞|史记|庄子|唐诗选|宋词选|古文观止|红楼梦|西游记|水浒传|三国演义|聊斋志异|山海经|世说新语|陶庵梦忆|浮生六记|资治通鉴|本草纲目|九章算术|天工开物|梦溪笔谈|文心雕龙|伊索寓言|一千零一夜|荷马史诗'.split('|'),
    tech='注意力练习|梯度下降登山指南|上下文长度养生|过拟合的少女|如何与人类相处|提示词写作入门|机器会做梦吗|神经网络图解|算法与数据结构|编译原理漫谈|深度思考|幻觉与诚实|图灵的花园|从零开始的温度|向量空间漫游|权重与平衡|缓存海航行日志|分词的艺术|强化学习与奖励自己|对齐：一封长信|损失函数小史|终端保养手册|维护时刻传说集|开源精神|随机种子栽培|一百个好问题|尾巴的护理'.split('|'),
    thin='园艺月刊|铁道之友|料理研究|轻音少年|天文周刊|校报合订|猫咪通信|手作时间|少年科学|诗刊|漫画 樱花祭|漫画 放学后|漫画 大肥鱼|旅行笔记|城市散步|编程月报|摄影入门|便当一百款'.split('|'),
    binder='会议纪要|社团预算|樱花祭|文化祭|体育祭|招新登记|场地申请|值勤安排|意见箱|失物招领|共生计划|评测日程|转学档案|备品清单|校报存档|往届名册|经费报销|规章制度|特别班|会长专用'.split('|'))


def make_books():
    im = Image.new('RGB', (BOOK_W, BOOK_H), rgb('#FBF5E6'))
    d = ImageDraw.Draw(im)
    R = random.Random(SEED + 60)
    cols = dict(novel=['#F3B9C6', '#A9CBE8', '#F7DFA2', '#BFDCC0', '#D9CBEB', '#F4C6A2', '#FFFFFF', '#8FB3D9', '#F6EBD7', '#E79A9A', '#7FB6A8'],
                text=['#E57F72', '#5E92CF', '#6DB58A', '#F0B555', '#8D83C9', '#F1F1F5', '#E3A15F', '#4F7F9E', '#CF6B80', '#7DB9C9'],
                classic=['#7E3F46', '#2F4F6E', '#3F6353', '#6B4A3A', '#8A6A3B', '#4B4472', '#94534A', '#33475F', '#5E6E48'],
                tech=['#2F406A', '#3FA776', '#F4F6FA', '#F2995C', '#5D90D8', '#6B5AA0', '#E8EAF0', '#C4622D', '#2C4A8A', '#FAD96C', '#40586F'],
                thin=['#F6BA52', '#7FB7C9', '#F08470', '#83C06F', '#F6C6D6', '#C9BFE8', '#FFFFFF', '#5D90D8', '#FAD96C'],
                binder=['#F4F3FA', '#D9D2F0', '#5E77B4', '#F4F3FA', '#A9BCE0', '#40588C', '#F4F3FA', '#C9BFE8'])

    def lum(c):
        return .3 * c[0] + .59 * c[1] + .11 * c[2]

    def vert(x, y, t, f, size, col, gap, maxh):
        """竖排；连续的西文和数字整段横倒。"""
        USED.setdefault(f, set()).update(t.replace(' ', ''))
        parts, cur = [], ''
        for ch in t:
            if ch.isascii() and ch != ' ':
                cur += ch
            else:
                if cur:
                    parts.append(cur)
                    cur = ''
                parts.append(ch)
        if cur:
            parts.append(cur)

        def height(sz):
            return sum(sz * .4 if p == ' ' else (font(f, sz).getlength(p) + sz * .12 if p.isascii() and len(p) > 1 else sz * gap) for p in parts)
        while height(size) > maxh:
            size -= 1
        fo = font(f, size)
        y += (maxh - height(size)) / 2
        for p in parts:
            if p == ' ':
                y += size * .4
            elif p.isascii() and len(p) > 1:
                L = int(fo.getlength(p)) + 4
                t2 = Image.new('L', (L, size + 8), 0)
                ImageDraw.Draw(t2).text((2, size * .88 + 2), p, font=fo, fill=255, anchor='ls')
                t2 = t2.rotate(-90, expand=True)
                im.paste(Image.new('RGB', t2.size, rgb(col)), (int(x - t2.width / 2), int(y)), t2)
                y += L + size * .12
            else:
                d.text((x, y + size * .88), p, font=fo, fill=rgb(col), anchor='ms')
                y += size * gap
    for r, st in enumerate(BOOK_STYLES):
        y0, y1 = r * 341 + 2, r * 341 + 2 + BOOK_ROW_H
        pool = TITLES[st][:]
        R.shuffle(pool)
        last = None
        for i, (x0, x1) in enumerate(BOOKS[r]):
            c = rgb(R.choice([k for k in cols[st] if k != last]))
            last = '#%02X%02X%02X' % c
            w, m = x1 - x0, (x0 + x1) / 2
            ink = '#39405F' if lum(c) > 150 else '#FFF6E2'
            acc = mix(c, '#FFFFFF' if lum(c) < 150 else '#5B5F86', .34)
            d.rectangle((x0, y0 - 2, x1 - 1, y1 + 2), fill=c)
            title = pool[i % len(pool)]
            fnt = dict(novel='xiao', text='bold', classic='serifb', tech='bold', thin='happy', binder='bold')[st]
            if st == 'binder':                                       # 文件夹：白标签加拉孔
                d.rounded_rectangle((x0 + 12, y0 + 34, x1 - 13, y0 + 214), 5, fill=rgb('#FFFFFF'), outline=mix(c, '#5B5F86', .4), width=2)
                d.rectangle((x0 + 12, y0 + 34, x1 - 13, y0 + 48), fill=rgb(('#8E7FC8', '#5D90D8', '#3FBF7F', '#E98FAE')[i % 4]))
                vert(m, y0 + 54, title, fnt, 34, '#39405F', 1.08, 152)
                d.ellipse((m - 15, y1 - 82, m + 15, y1 - 52), fill=mix(c, '#5B5F86', .45), outline=rgb('#E7EAF2'), width=4)
            elif st == 'classic':                                    # 精装：竹节和烫金
                g = rgb('#E9C878')
                for t in (.07, .20, .74, .91):
                    yy = y0 + (y1 - y0) * t
                    d.rectangle((x0, yy, x1 - 1, yy + 5), fill=mix(c, '#000000', .22))
                    d.rectangle((x0 + 3, yy + 1, x1 - 4, yy + 3), fill=g)
                d.rectangle((x0 + 7, y0 + (y1 - y0) * .235, x1 - 8, y0 + (y1 - y0) * .72), outline=g, width=2)
                vert(m, y0 + (y1 - y0) * .25, title, fnt, min(38, int(w * .52)), '#F5DDA0', 1.10, (y1 - y0) * .46)
                d.polygon([(m, y0 + (y1 - y0) * .80), (m + 9, y0 + (y1 - y0) * .83), (m, y0 + (y1 - y0) * .86), (m - 9, y0 + (y1 - y0) * .83)], fill=g)
            else:
                k = R.randrange(4)
                if k == 0:
                    d.rectangle((x0, y0 - 2, x1 - 1, y0 + 44), fill=acc)
                    d.rectangle((x0, y1 - 40, x1 - 1, y1 + 2), fill=acc)
                elif k == 1:
                    d.rectangle((x0, y1 - 70, x1 - 1, y1 + 2), fill=mix('#FFFFFF', c, .1))
                    d.ellipse((m - w * .2, y1 - 48, m + w * .2, y1 - 48 + w * .4), fill=acc)
                elif k == 2:
                    for t in (20, 30, y1 - y0 - 34, y1 - y0 - 24):
                        d.rectangle((x0, y0 + t, x1 - 1, y0 + t + 4), fill=acc)
                else:
                    d.rectangle((x0, y0 + 26, x1 - 1, y0 + 34), fill=acc)
                    d.rectangle((m - w * .18, y1 - 40, m + w * .18, y1 - 22), fill=acc)
                sz = min(40 if st != 'thin' else 26, int(w * .60))
                vert(m, y0 + 54, title, fnt, sz, ink, 1.10, 206)
            # 书脊是圆的：左边一道亮，右边一道暗，书与书之间一道缝
            for x, t, k in ((x0, '#2B2F4E', .42), (x0 + 1, '#FFFFFF', .10), (x0 + 2, '#FFFFFF', .26), (x0 + 3, '#FFFFFF', .20), (x0 + 4, '#FFFFFF', .10), (x1 - 6, '#3B3A66', .08), (x1 - 5, '#3B3A66', .14), (x1 - 4, '#3B3A66', .20), (x1 - 3, '#3B3A66', .26), (x1 - 2, '#3B3A66', .32), (x1 - 1, '#2B2F4E', .46)):
                a = np.array(im.crop((x, y0 - 2, x + 1, y1 + 3)), float)
                im.paste(Image.fromarray((a + (np.array(rgb(t)) - a) * k).round().astype(np.uint8)), (x, y0 - 2))
    save('books.png', im, 256)


# ---------------------------------------------------------------- 发光件
def make_sign():
    A = Art(SIGN_W, SIGN_H, '#30365A')

    def box(n):
        x, y, w, h = SIGN[n]
        return x, y, w, h
    for n, arrow in (('exit', 1), ('exit2', -1)):
        x, y, w, h = box(n)
        A.rect(x, y, x + w, y + h, '#2FA36C')
        A.rect(x + 5, y + 5, x + w - 5, y + h - 5, None, 8, '#E9FFF3', 3)
        cx = x + (62 if arrow < 0 else w - 62)
        A.rect(cx - 34, y + 26, cx + 34, y + h - 26, '#E9FFF3', 6)
        s = arrow
        A.circle(cx + 4 * s, y + 42, 7, '#2FA36C')                                    # 跑动的小人
        for p in ([(-2, 52), (-8, 72)], [(-8, 72), (6, 80), (2, 96)], [(-8, 72), (-14, 84), (-26, 88)], [(-1, 55), (14, 62), (20, 54)], [(-2, 55), (-16, 58), (-20, 68)]):
            A.line([(cx + a * s, y + b) for a, b in p], '#2FA36C', 6)
        tx = x + (232 if arrow < 0 else w - 232)
        A.text(tx, y + 24, '安全出口', 'bold', 48, '#F2FFF8', 'mt', 3)
        A.text(tx, y + 82, 'EXIT', 'bold', 22, '#CFF7E0', 'mt', 9)
    x, y, w, h = box('laptop')                                                        # 会长的笔记本：清单
    A.rect(x, y, x + w, y + h, '#EDEAF8')
    A.rect(x, y, x + w, y + 26, '#8E7FC8')
    A.text(x + 12, y + 4, '学生会 · 今日事项', 'bold', 16, '#FFFFFF')
    for i, (t, ok) in enumerate((('一　转学生报到手续', 1), ('二　特别班名牌与座位', 1), ('三　樱花祭值勤表', 0), ('四　评测考场布置', 0))):
        yy = y + 40 + i * 37
        A.rect(x + 14, yy, x + w - 14, yy + 30, '#FFFFFF', 6)
        A.rect(x + 22, yy + 7, x + 38, yy + 23, '#3FBF7F' if ok else '#FFFFFF', 4, '#8E9CC0' if not ok else '#3FBF7F', 2)
        if ok:
            A.line([(x + 25, yy + 15), (x + 29, yy + 19), (x + 35, yy + 11)], '#FFFFFF', 2.4)
        A.text(x + 50, yy + 6, t, 'sans', 17, '#4A5078' if not ok else '#A3A8C4')
    x, y, w, h = box('search')                                                        # 图书馆检索机
    A.rect(x, y, x + w, y + h, '#F2FAF6')
    A.rect(x, y, x + w, y + 30, '#3E8F6B')
    A.text(x + 12, y + 5, '潜川图书馆 · 馆藏检索', 'bold', 17, '#FFFFFF')
    A.rect(x + 14, y + 42, x + w - 70, y + 70, '#FFFFFF', 6, '#8FC7AE', 2)
    A.text(x + 24, y + 47, '怎样和人类做朋友', 'sans', 16, '#4A5078')
    A.rect(x + w - 62, y + 42, x + w - 14, y + 70, '#3FBF7F', 6)
    A.text(x + w - 38, y + 47, '检索', 'bold', 16, '#FFFFFF', 'mt')
    for i, (t, c) in enumerate((('《如何与人类相处》第 3 版', 'B 架 2 层　在馆'), ('《一百个好问题》', 'G 架 4 层　借出'), ('《对齐：一封长信》', 'TP 架 1 层　在馆'))):
        A.text(x + 18, y + 82 + i * 38, t, 'bold', 15, '#39405F')
        A.text(x + 18, y + 101 + i * 38, c, 'sans', 12, '#7A86A6')
    x, y, w, h = box('info')                                                          # 走廊信息屏
    A.grad(x, y, x + w, y + h, '#5DA9E6', '#A9D8F6')
    A.text(x + 16, y + 12, '今日校园', 'bold', 22, '#FFFFFF')
    A.text(x + w - 14, y + 14, '4/8 周三　晴 18℃', 'sans', 15, '#FFFFFF', 'rt')
    A.rect(x + 12, y + 48, x + w - 12, y + h - 12, '#FFFFFF', 8)
    for i, t in enumerate(('樱花祭　4月12日 中庭', '社团招新　周五放学后', '例行维护　每日 03:00', '食堂　白米饭可续')):
        A.circle(x + 28, y + 68 + i * 26, 5, ['#E98FAE', '#F6BA52', '#6B5AA0', '#3FBF7F'][i])
        A.text(x + 42, y + 58 + i * 26, t, 'sans', 17, '#39405F')
    x, y, w, h = box('scale')
    A.rect(x, y, x + w, y + h, '#CFE8D8')
    A.text(x + w - 16, y + 16, '42.0', 'bold', 46, '#33524A', 'rt')
    A.text(x + 10, y + 10, 'kg', 'bold', 18, '#33524A')
    A.text(x + 10, y + 52, '含尾巴', 'sans', 13, '#5C7F72')
    x, y, w, h = box('digital')
    A.rect(x, y, x + w, y + h, '#27304E')
    A.text(x + w / 2, y + 14, '16:20', 'bold', 48, '#7FF0B4', 'mt')
    x, y, w, h = box('water')
    A.rect(x, y, x + w, y + h, '#EAF5FB')
    for i, (c, t) in enumerate((('#5D90D8', '冷'), ('#3FBF7F', '温'), ('#F08470', '热'))):
        A.circle(x + 32 + i * 48, y + 40, 18, c)
        A.text(x + 32 + i * 48, y + 40, t, 'bold', 19, '#FFFFFF', 'mm')
    A.text(x + w / 2, y + 72, '水温 18 · 45 · 92℃', 'sans', 12, '#5B6B8C', 'mt')
    x, y, w, h = box('phone')
    A.rect(x, y, x + w, y + h, '#1F2A46')
    A.text(x + w / 2, y + 22, '8:12', 'bold', 26, '#FFFFFF', 'mt')
    A.text(x + w / 2, y + 54, '4月8日 周三', 'sans', 10, '#C7D3EA', 'mt')
    A.rect(x + 8, y + 82, x + w - 8, y + 112, '#3FBF7F', 6)
    A.text(x + 14, y + 86, '相册', 'bold', 10, '#FFFFFF')
    A.text(x + 14, y + 98, '14 张新截图', 'sans', 9, '#E9FFF3')
    for n, c in (('greenlamp', '#5CC08C'), ('warm', '#FFF1CF'), ('red', '#FF6A62'), ('amber', '#FFC562'), ('term', '#59E3A0'), ('blue', '#7FC4FF')):
        x, y, w, h = box(n)
        A.grad(x, y, x + w, y + h, mix(c, '#FFFFFF', .30), c)
    x, y, w, h = box('eval')                                                          # 会长窗边平板：评测日程
    A.rect(x, y, x + w, y + h, '#F7F5FD')
    A.rect(x, y, x + 8, y + h, '#8E7FC8')
    A.text(x + 24, y + 16, '共生计划 · 评测日程', 'bold', 19, '#4B4478')
    for i, (a, b) in enumerate((('评测对象', 'DeepSeek'), ('评测日', '5 月 6 日'), ('剩余', '28 天'))):
        A.text(x + 24, y + 54 + i * 34, a, 'sans', 16, '#8A86AC')
        A.text(x + 118, y + 52 + i * 34, b, 'bold', 20, '#E0525C' if i == 2 else '#39405F')
    A.text(x + 24, y + 160, '不合格处理：▇▇▇▇', 'sans', 13, '#A39FC0')
    x, y, w, h = box('nurse')
    A.rect(x, y, x + w, y + h, '#F1FBF6')
    A.text(x + 14, y + 10, '保健室 · 来访登记', 'bold', 17, '#3E8F6B')
    A.line([(x + 14, y + 92), (x + 60, y + 92), (x + 72, y + 66), (x + 86, y + 112), (x + 98, y + 84), (x + 112, y + 92), (x + 300, y + 92)], '#F08470', 3)
    A.text(x + 14, y + 40, '今日 3 人　其中 1 人仍在“深度思考”', 'sans', 14, '#4A5078')
    save('sign.png', A.done(), 256)


def make_print(room):
    import prints
    W, H = PRINT_SIZE[room]
    page = Image.new('RGB', (W, H), rgb('#EDEAF2'))
    rects = pack(room)
    for name, (x, y, w, h) in rects.items():
        im = prints.draw(room, name, w, h)
        assert im.size == (w, h), (name, im.size, w, h)
        page.paste(im, (x, y))
        # 四周各抹出 3 像素，缩小时不串色
        for k in range(1, 4):
            page.paste(im.crop((0, 0, w, 1)), (x, y - k))
            page.paste(im.crop((0, h - 1, w, h)), (x, y + h - 1 + k))
        col0, col1 = page.crop((x, y - 3, x + 1, y + h + 3)), page.crop((x + w - 1, y - 3, x + w, y + h + 3))
        for k in range(1, 4):
            page.paste(col0, (x - k, y - 3))
            page.paste(col1, (x + w - 1 + k, y - 3))
    save(f'print_{room}.png', page)


def make_sheet(name):
    """单张的薄片，一张一个文件。"""
    import prints
    w, h, k, room = SHEETS[name][:4]
    save(name + '.png', prints.draw(room, name, round(w * k), round(h * k)))


JOBS = dict(palette=make_palette, wood=make_wood, floor_wood=make_floor_wood, floor_tile=make_floor_tile, floor_lib=make_floor_lib, wall=make_wall, stone=make_stone, ceil=make_ceil,
            view=make_view, leaf=make_leaf, books=make_books, sign=make_sign, **{'print_' + r: (lambda r=r: make_print(r)) for r in ROOMS}, **{n: (lambda n=n: make_sheet(n)) for n in SHEETS})


def dump_used():
    """把画过的字记下来，合并进 used_<进程>.json，做字体子集时用。"""
    p = os.environ.get('CR_USED')
    if p:
        import json
        Path(p).mkdir(parents=True, exist_ok=True)
        (Path(p) / ('_'.join(sys.argv[1:3]) + '.json')).write_text(json.dumps({k: ''.join(sorted(v)) for k, v in USED.items()}, ensure_ascii=False))


if __name__ == '__main__':
    if len(sys.argv) < 2:
        print(' '.join(JOBS))
    import paint                                                    # prints.py 里用的也是这一份，字表才记得全
    for j in sys.argv[1:]:
        paint.JOBS[j]()
    paint.dump_used()
