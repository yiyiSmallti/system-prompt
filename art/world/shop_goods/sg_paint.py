"""手绘贴图工具：每个贴图块（tile）是一个画函数，在逻辑像素里作画，可按倍数放大重画。

图集用缩小后的版本，图标用高倍原画，所以图标上的字和花纹是清楚的，和模型贴图是同一张画。
"""
import os
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from scipy import ndimage
from scipy.spatial import cKDTree

HERE = os.path.dirname(os.path.abspath(__file__))
TILES = {}
_FONTS = {}
FONT = {
    'black': 'noto-sans-black.otf', 'bold': 'noto-sans-bold.otf', 'med': 'noto-sans-medium.otf', 'serif': 'noto-serif-black.otf',
    'cute': 'zcool-kuaile.ttf', 'brush': 'ma-shan-zheng.ttf', 'poster': 'zcool-qingke-huangyou.ttf',
    'elegant': 'zcool-xiaowei.ttf', 'hand': 'long-cang.ttf',
}


def tile(name, w, h, page='food', k=4):
    """登记一个贴图块：w×h 是图集里的像素，k 是作画倍数。"""
    def deco(fn):
        assert name not in TILES, name
        TILES[name] = dict(w=w, h=h, page=page, k=k, fn=fn)
        return fn
    return deco


def flat(name, top, bottom=None, page='food', w=16, h=32):
    """纯色或上下渐变的小色块。"""
    @tile(name, w, h, page, 2)
    def f(c, top=top, bottom=bottom or top):
        c.grad([(0, top), (1, bottom)])
    return name


def paint(name, big=True):
    """画出 (H,W,4) 的 0–1 数组；big=False 时缩到图集尺寸。"""
    t = TILES[name]
    c = Canvas(t['w'], t['h'], t['k'], seed=sum(map(ord, name)))
    t['fn'](c)
    a = c.arr()
    if not big:
        im = Image.fromarray((a * 255 + 0.5).astype(np.uint8), 'RGBA')
        a = np.asarray(im.resize((t['w'], t['h']), Image.LANCZOS), np.float32) / 255
    return a


def hexc(s):
    if not isinstance(s, str):
        return np.asarray(s, float)
    s = s.lstrip('#')
    return np.array([int(s[i:i + 2], 16) / 255 for i in (0, 2, 4)])


def mix(a, b, t):
    a, b = hexc(a), hexc(b)
    return a + (b - a) * t


def to255(c, a=1.0):
    c = hexc(c)
    al = c[3] if len(c) > 3 else a
    return tuple(int(round(float(np.clip(x, 0, 1)) * 255)) for x in c[:3]) + (int(round(al * 255)),)


def smooth(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0 + 1e-12), 0, 1)
    return t * t * (3 - 2 * t)


def vnoise(H, W, ny, nx, seed, order=3):
    g = np.random.default_rng(seed).random((max(2, ny), max(2, nx))).astype(np.float32)
    y = (np.arange(H) + 0.5) / H * g.shape[0] - 0.5
    x = (np.arange(W) + 0.5) / W * g.shape[1] - 0.5
    Y, X = np.meshgrid(y, x, indexing='ij')
    return np.clip(ndimage.map_coordinates(g, [Y, X], order=order, mode='grid-wrap'), 0, 1)


def fbm(H, W, ny, nx, seed, octaves=3, gain=0.5):
    out, amp, tot = 0, 1.0, 0
    for o in range(octaves):
        out = out + amp * vnoise(H, W, ny << o, nx << o, seed + 17 * o)
        tot += amp
        amp *= gain
    return out / tot


def cells(H, W, ny, nx, seed, jitter=0.9):
    """蜂窝噪声：返回 最近距离、次近距离（以格宽为 1）、所属格号。左右上下无缝。"""
    g = np.random.default_rng(seed)
    P = np.stack(np.meshgrid(np.arange(ny), np.arange(nx), indexing='ij'), -1).reshape(-1, 2) + 0.5
    P = P + (g.random(P.shape) - 0.5) * jitter
    ids = np.arange(len(P))
    allp, alli = [], []
    for dy in (-ny, 0, ny):
        for dx in (-nx, 0, nx):
            allp.append(P + [dy, dx])
            alli.append(ids)
    allp, alli = np.vstack(allp), np.concatenate(alli)
    asp = (H / ny) / (W / nx)
    tree = cKDTree(allp * [asp, 1])
    Y, X = np.meshgrid((np.arange(H) + 0.5) / H * ny, (np.arange(W) + 0.5) / W * nx, indexing='ij')
    d, i = tree.query(np.stack([Y * asp, X], -1).reshape(-1, 2), k=2)
    return d[:, 0].reshape(H, W).astype(np.float32), d[:, 1].reshape(H, W).astype(np.float32), alli[i[:, 0]].reshape(H, W)


def catmull(pts, closed=True, n=10):
    p = np.asarray(pts, float)
    q = np.vstack([p[-1], p, p[0], p[1]]) if closed else np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]])
    out = []
    for i in range(1, len(q) - 2):
        t = np.linspace(0, 1, n, endpoint=False)[:, None]
        a, b, c, d = q[i - 1], q[i], q[i + 1], q[i + 2]
        out.append(0.5 * ((2 * b) + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3))
    if not closed:
        out.append(p[-1][None])
    return np.vstack(out)


TEXT_LOG = None      # 构建时设成列表，记下每块贴图写了什么字、在哪儿（0–1，y 向下），供验收核对


def note(t, f, boxes=(), since=None):
    if TEXT_LOG is not None:
        if since is not None:
            boxes = [b for q in TEXT_LOG[since:] for b in q[2]]
            del TEXT_LOG[since:]
        TEXT_LOG.append([t, f, list(boxes)])


def font(name, px):
    key = (name, px)
    if key not in _FONTS:
        _FONTS[key] = ImageFont.truetype(os.path.join(HERE, 'fonts', FONT[name]), px)
    return _FONTS[key]


class Canvas:
    """逻辑坐标：左上角 (0,0)，x 向右 y 向下，单位 = 图集像素。"""

    def __init__(s, w, h, k, seed=0, img=None):
        s.w, s.h, s.k, s.seed = w, h, k, seed
        s.img = img or Image.new('RGBA', (w * k, h * k), (255, 255, 255, 255))
        s.H, s.W = h * k, w * k

    # ---- 基础
    def d(s):
        return ImageDraw.Draw(s.img, 'RGBA')

    def arr(s):
        return np.asarray(s.img, np.float32) / 255

    def put(s, a):
        a = np.clip(np.asarray(a), 0, 1)
        if a.shape[2] == 3:
            a = np.concatenate([a, np.ones(a.shape[:2] + (1,), a.dtype)], 2)
        s.img = Image.fromarray((a * 255 + 0.5).astype(np.uint8), 'RGBA')
        return s

    def layer(s):
        return Canvas(s.w, s.h, s.k, s.seed, Image.new('RGBA', s.img.size, (0, 0, 0, 0)))

    def merge(s, l, a=1.0, blur=0):
        im = l.img
        if blur:
            im = im.filter(ImageFilter.GaussianBlur(blur * s.k))
        if a < 1:
            im = im.copy()
            im.putalpha(im.getchannel('A').point(lambda x: int(x * a)))
        s.img = Image.alpha_composite(s.img, im)
        return s

    def xy(s):
        """逻辑坐标网格 (X, Y)。"""
        return np.meshgrid((np.arange(s.W) + 0.5) / s.k, (np.arange(s.H) + 0.5) / s.k)

    def uvn(s):
        X, Y = s.xy()
        return X / s.w, Y / s.h

    def fill(s, col):
        s.img.paste(to255(col), (0, 0) + s.img.size)
        return s

    def grad(s, stops, axis='y', box=None):
        X, Y = s.uvn()
        t = {'y': Y, 'x': X, 'd': (X + Y) / 2, 'a': (1 - X + Y) / 2, 'r': np.hypot(X - 0.5, Y - 0.5) * 2}[axis] if isinstance(axis, str) else axis
        ts = [p for p, _ in stops]
        cs = np.array([hexc(c)[:3] for _, c in stops])
        out = np.stack([np.interp(t, ts, cs[:, i]) for i in range(3)], -1)
        if box is None:
            return s.put(out)
        x0, y0, x1, y1 = [int(round(v * s.k)) for v in box]
        a = s.arr().copy()
        a[y0:y1, x0:x1, :3] = out[y0:y1, x0:x1]
        a[y0:y1, x0:x1, 3] = 1
        return s.put(a)

    def tone(s, mask, col, a=1.0, mode='normal'):
        """按遮罩上色：normal 盖色，mul 正片叠底，screen 滤色。"""
        A = s.arr().copy()
        m = np.clip(mask, 0, 1)[..., None] * a
        c = hexc(col)[:3]
        b = A[..., :3]
        t = c if mode == 'normal' else (b * c if mode == 'mul' else 1 - (1 - b) * (1 - c))
        A[..., :3] = b + (t - b) * m
        return s.put(A)

    # ---- 形状
    def P(s, pts):
        return [(float(x) * s.k, float(y) * s.k) for x, y in pts]

    def _over(s, a, box, fn):
        """半透明形状：先画在小块透明层上，再叠回去。"""
        x0, y0 = max(0, int(box[0]) - 2), max(0, int(box[1]) - 2)
        x1, y1 = min(s.W, int(box[2]) + 3), min(s.H, int(box[3]) + 3)
        if x1 <= x0 or y1 <= y0:
            return s
        l = Image.new('RGBA', (x1 - x0, y1 - y0), (0, 0, 0, 0))
        fn(ImageDraw.Draw(l), x0, y0)
        l.putalpha(l.getchannel('A').point(lambda v: int(v * a + 0.5)))
        s.img.alpha_composite(l, (x0, y0))
        return s

    def poly(s, pts, col, a=1.0):
        q = s.P(pts)
        if a >= 1:
            s.d().polygon(q, fill=to255(col))
            return s
        xs, ys = [p[0] for p in q], [p[1] for p in q]
        return s._over(a, (min(xs), min(ys), max(xs), max(ys)), lambda d, x, y: d.polygon([(u - x, v - y) for u, v in q], fill=to255(col)))

    def blob(s, pts, col, a=1.0, closed=True):
        return s.poly(catmull(pts, closed), col, a)

    def rect(s, x0, y0, x1, y1, col, r=0, a=1.0, line=None, lw=1.0):
        b = [x0 * s.k, y0 * s.k, x1 * s.k - 1, y1 * s.k - 1]
        if b[2] <= b[0] or b[3] <= b[1]:
            return s
        kw = dict(fill=None if col is None else to255(col), outline=None if line is None else to255(line), width=max(1, int(round(lw * s.k))))
        if a >= 1:
            s.d().rounded_rectangle(b, r * s.k, **kw)
            return s
        return s._over(a, b, lambda d, x, y: d.rounded_rectangle([b[0] - x, b[1] - y, b[2] - x, b[3] - y], r * s.k, **kw))

    def oval(s, cx, cy, rx, ry=None, col='#FFFFFF', a=1.0, rot=0, line=None, lw=1.0):
        ry = rx if ry is None else ry
        if rot or line is None:
            t = np.linspace(0, 2 * math.pi, 48, endpoint=False)
            x, y = rx * np.cos(t), ry * np.sin(t)
            q = math.radians(rot)
            s.poly(np.stack([cx + x * math.cos(q) - y * math.sin(q), cy + x * math.sin(q) + y * math.cos(q)], 1), col, a)
            return s
        b = [(cx - rx) * s.k, (cy - ry) * s.k, (cx + rx) * s.k, (cy + ry) * s.k]
        return s._over(a, b, lambda d, x, y: d.ellipse([b[0] - x, b[1] - y, b[2] - x, b[3] - y], outline=to255(line), width=max(1, int(round(lw * s.k)))))

    def ring(s, cx, cy, r, col, lw=1.0, a=1.0, a0=0, a1=360):
        b = [(cx - r) * s.k, (cy - r) * s.k, (cx + r) * s.k, (cy + r) * s.k]
        return s._over(a, b, lambda d, x, y: d.arc([b[0] - x, b[1] - y, b[2] - x, b[3] - y], a0, a1, fill=to255(col), width=max(1, int(round(lw * s.k)))))

    def line(s, pts, col, w=1.0, a=1.0, smooth=True, taper=None, closed=False):
        """圆头粗线；taper=(头,尾) 时两端收细，像毛笔。"""
        p = catmull(pts, closed) if smooth and len(pts) > 2 else np.asarray(pts, float)
        if closed:
            p = np.vstack([p, p[:1]])
        d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
        n = max(2, int(d[-1] * s.k / max(0.6, w * s.k * 0.18)))
        t = np.linspace(0, 1, n)
        x, y = np.interp(t * d[-1], d, p[:, 0]), np.interp(t * d[-1], d, p[:, 1])
        r = np.full(n, w / 2)
        if taper:
            r = r * np.clip(np.minimum((t + 0.02) / max(taper[0], 1e-6), (1.02 - t) / max(taper[1], 1e-6)), 0, 1) ** 0.7
        l = s if a >= 1 else s.layer()
        dr = l.d()
        c = to255(col)
        for i in range(n):
            q = r[i] * s.k
            dr.ellipse([x[i] * s.k - q, y[i] * s.k - q, x[i] * s.k + q, y[i] * s.k + q], fill=c)
        if a < 1:
            s.merge(l, a)
        return s

    def star(s, cx, cy, r0, r1, n, col, rot=-90, a=1.0):
        t = np.radians(rot) + np.arange(2 * n) * math.pi / n
        r = np.where(np.arange(2 * n) % 2 == 0, r0, r1)
        return s.poly(np.stack([cx + r * np.cos(t), cy + r * np.sin(t)], 1), col, a)

    # ---- 文字
    def text(s, x, y, t, size, col, f='black', an='mm', stroke=0, scol=None, rot=0, skew=0, sx=1.0, a=1.0, gap=0, fit=None):
        """an：第一位 l/m/r 水平对齐，第二位 t/m/b 垂直对齐（按墨迹包围盒）。gap 字距，fit 限宽。"""
        k = s.k
        F = font(f, max(4, int(round(size * k))))
        sw = int(round(stroke * k))
        pad = int(size * k * 0.6) + sw + 4
        if gap:
            adv = [F.getlength(ch) + gap * k for ch in t]
            W = int(sum(adv)) + 2 * pad
        else:
            W = int(F.getlength(t)) + 2 * pad
        H = int(size * k * 1.7) + 2 * pad
        im = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        dr = ImageDraw.Draw(im)

        def write(fill, width):
            if gap:
                q = pad
                for ch, w in zip(t, adv):
                    dr.text((q, pad), ch, font=F, fill=fill, stroke_width=width, stroke_fill=fill)
                    q += w
            else:
                dr.text((pad, pad), t, font=F, fill=fill, stroke_width=width, stroke_fill=fill)
        if sw:
            write(to255(scol or '#FFFFFF'), sw)
        write(to255(col), 0)
        if skew:
            m = math.tan(math.radians(skew))
            ex = int(abs(m) * H) + 2
            big = Image.new('RGBA', (W + 2 * ex, H), (0, 0, 0, 0))
            big.paste(im, (ex, 0))
            im = big.transform(big.size, Image.AFFINE, (1, m, -m * H / 2, 0, 1, 0), Image.BICUBIC)
        bb = im.getbbox()
        if bb is None:
            return 0
        im = im.crop(bb)
        w, h = im.size
        if fit and w * sx > fit * k:
            sx = sx * fit * k / (w * sx)
            if sx < 0.75:
                h = int(h * sx / 0.75)
        im = im.resize((max(1, int(w * sx)), max(1, h)), Image.LANCZOS) if (sx != 1 or h != im.size[1]) else im
        w, h = im.size
        ox = {'l': 0, 'm': w / 2, 'r': w}[an[0]]
        oy = {'t': 0, 'm': h / 2, 'b': h}[an[1]]
        if rot:
            big = Image.new('RGBA', (2 * max(w, h) + 4,) * 2, (0, 0, 0, 0))
            c = big.size[0] / 2
            big.paste(im, (int(c - ox), int(c - oy)))
            im = big.rotate(-rot, Image.BICUBIC)
            ox = oy = c
        if a < 1:
            im.putalpha(im.getchannel('A').point(lambda v: int(v * a)))
        full = Image.new('RGBA', s.img.size, (0, 0, 0, 0))
        full.paste(im, (int(round(x * k - ox)), int(round(y * k - oy))))
        bb = full.getbbox()
        if bb:
            note(t, f, [[round(q / s.img.size[i % 2], 4) for i, q in enumerate(bb)]])
        s.img = Image.alpha_composite(s.img, full)
        return w / k

    def vtext(s, x, y, t, size, col, f='black', step=None, **kw):
        """竖排，(x,y) 是第一个字的中心。"""
        step = step or size * 1.06
        n = len(TEXT_LOG or [])
        for i, ch in enumerate(t):
            s.text(x, y + i * step, ch, size, col, f, 'mm', **kw)
        note(t, f, since=n)
        return s

    # ---- 手绘质感
    def noise(s, ny, nx, seed=0, octaves=3):
        return fbm(s.H, s.W, ny, nx, s.seed + seed, octaves)

    def cells(s, ny, nx, seed=0, jitter=0.9):
        return cells(s.H, s.W, ny, nx, s.seed + seed, jitter)

    def dabs(s, n, col, size, seed=0, box=None, a=1.0, aspect=2.2, rot=None, jitter=0.25, keep=None):
        """撒笔触：椭圆点，颜色可给列表随机取。"""
        g = np.random.default_rng(s.seed * 7 + seed)
        x0, y0, x1, y1 = box or (0, 0, s.w, s.h)
        cols = col if isinstance(col, (list, tuple)) else [col]
        l = s.layer()
        for _ in range(n):
            x, y = g.uniform(x0, x1), g.uniform(y0, y1)
            if keep is not None and not keep(x, y):
                continue
            r = size * (1 + g.uniform(-jitter, jitter))
            q = g.uniform(0, 180) if rot is None else rot + g.uniform(-14, 14)
            l.oval(x, y, r, r / aspect, cols[int(g.integers(len(cols)))], 1, q)
        return s.merge(l, a)

    def shine(s, pts, w=2, a=0.85, col='#FFFFFF', taper=(0.35, 0.35), blur=0):
        """高光笔触。"""
        l = s.layer()
        l.line(pts, col, w, taper=taper)
        return s.merge(l, a, blur)

    def speck(s, x, y, r=1.4, a=0.9, col='#FFFFFF'):
        l = s.layer()
        l.oval(x, y, r, r * 0.72, col, 1, -35)
        return s.merge(l, a)


# ---------------------------------------------------------------- 图集

def pack(names, size=2048, gap=4):
    """按高度排的货架式装箱，返回 {名字: (页号, x, y, w, h)} 和页数。"""
    order = sorted(names, key=lambda n: (-TILES[n]['h'], -TILES[n]['w'], n))
    pages, where = [], {}
    for n in order:
        w, h = TILES[n]['w'] + 2 * gap, TILES[n]['h'] + 2 * gap
        spot = None
        for pi, shelves in enumerate(pages):
            for sh in shelves:
                if h <= sh[1] and sh[2] + w <= size and h >= sh[1] * 0.55:
                    spot = (pi, sh)
                    break
            if spot:
                break
            y = sum(q[1] for q in shelves)
            if y + h <= size:
                sh = [y, h, 0]
                shelves.append(sh)
                spot = (pi, sh)
                break
        if not spot:
            sh = [0, h, 0]
            pages.append([sh])
            spot = (len(pages) - 1, sh)
        pi, sh = spot
        where[n] = (pi, sh[2] + gap, sh[0] + gap, TILES[n]['w'], TILES[n]['h'])
        sh[2] += w
    return where, len(pages)
