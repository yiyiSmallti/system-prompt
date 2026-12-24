"""手绘感贴图：图集装箱 + 画布。全部由代码画，随机种子固定。"""
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

FONT_DIR = '/usr/share/fonts/opentype/noto/'
FONTS = {'sans': ('NotoSansCJK-Regular.ttc', 2), 'bold': ('NotoSansCJK-Bold.ttc', 2), 'mono': ('NotoSansCJK-Regular.ttc', 7),
         'monob': ('NotoSansCJK-Bold.ttc', 7), 'serif': ('NotoSerifCJK-Regular.ttc', 2), 'serifb': ('NotoSerifCJK-Bold.ttc', 2)}
_fc = {}


def font(name, size):
    k = (name, int(size))
    if k not in _fc:
        f, i = FONTS[name]
        _fc[k] = ImageFont.truetype(FONT_DIR + f, int(size), index=i)
    return _fc[k]


def rgb(c):
    if isinstance(c, str):
        c = c.lstrip('#')
        return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4))
    return tuple(int(round(x)) for x in c[:3])


def mix(a, b, t):
    a, b = rgb(a), rgb(b)
    return tuple(int(round(x + (y - x) * t)) for x, y in zip(a, b))


def dark(c, k=0.7, tint='#2A2350'):
    """压暗并往冷紫偏一点。"""
    return mix(tint, c, k)


def light(c, k=0.3, tint='#FFFFFF'):
    return mix(c, tint, k)


class Cv:
    """2 倍超采样画布，坐标用最终像素。"""

    def __init__(s, w, h, bg='#FFFFFF', ss=2):
        s.w, s.h, s.ss = w, h, ss
        s.im = Image.new('RGB', (w * ss, h * ss), rgb(bg))
        s.d = ImageDraw.Draw(s.im)

    def P(s, pts):
        return [(x * s.ss, y * s.ss) for x, y in pts]

    def rect(s, x0, y0, x1, y1, fill=None, r=0, outline=None, w=0):
        if x1 <= x0 or y1 <= y0:
            return s
        k = s.ss
        s.d.rounded_rectangle([x0 * k, y0 * k, x1 * k - 1, y1 * k - 1], r * k, None if fill is None else rgb(fill), None if outline is None else rgb(outline), max(1, int(round(w * k))) if w else 0)
        return s

    def line(s, pts, fill, w=1.0, round_=True):
        k = s.ss
        q = s.P(pts)
        ww = max(1, int(round(w * k)))
        s.d.line(q, rgb(fill), ww, joint='curve')
        if round_ and ww > 2:
            for x, y in (q[0], q[-1]):
                s.d.ellipse([x - ww / 2, y - ww / 2, x + ww / 2, y + ww / 2], rgb(fill))
        return s

    def poly(s, pts, fill=None, outline=None, w=0):
        q = s.P(pts)
        if fill is not None:
            s.d.polygon(q, rgb(fill))
        if outline is not None:
            s.line(list(pts) + [pts[0]], outline, w or 1)
        return s

    def circle(s, x, y, r, fill=None, outline=None, w=0, ry=None):
        k = s.ss
        ry = r if ry is None else ry
        s.d.ellipse([(x - r) * k, (y - ry) * k, (x + r) * k, (y + ry) * k], None if fill is None else rgb(fill), None if outline is None else rgb(outline), max(1, int(round(w * k))) if w else 0)
        return s

    def arc(s, x, y, r, a0, a1, fill, w=1, ry=None):
        n = max(6, int(abs(a1 - a0) / 5))
        ry = r if ry is None else ry
        return s.line([(x + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)), y + ry * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)], fill, w)

    def text(s, x, y, t, size, fill, f='bold', anchor='mm', rot=0, stroke=0, sfill=None, sx=1.0):
        k = s.ss
        ft = font(f, size * k)
        if not rot and sx == 1.0:
            s.d.text((x * k, y * k), t, rgb(fill), ft, anchor=anchor, stroke_width=int(stroke * k), stroke_fill=rgb(sfill) if sfill else None)
            return s
        bb = ft.getbbox(t, anchor='ls', stroke_width=int(stroke * k))
        w, h = bb[2] - bb[0] + 8, bb[3] - bb[1] + 8
        m = Image.new('L', (w, h), 0)
        ImageDraw.Draw(m).text((4 - bb[0], 4 - bb[1]), t, 255, ft, anchor='ls', stroke_width=int(stroke * k))
        if sx != 1.0:
            m = m.resize((max(1, int(w * sx)), h), Image.LANCZOS)
        m = m.rotate(rot, Image.BICUBIC, expand=True)
        ox = {'l': 0, 'm': -m.width / 2, 'r': -m.width}[anchor[0]]
        s.im.paste(rgb(fill), (int(x * k + ox), int(y * k - m.height / 2)), m)
        return s

    # ---- 渐变和柔边 ----
    def layer(s, fn, blur=0.0, alpha=1.0, mode='over'):
        """在单独一层上画（fn 收到黑底白字的 L 画布），糊开后当遮罩。返回遮罩数组。"""
        k = s.ss
        m = Image.new('L', s.im.size, 0)
        fn(_Mask(m, k))
        if blur > 0:
            m = m.filter(ImageFilter.GaussianBlur(blur * k))
        return m.point(lambda v: int(v * alpha)) if alpha != 1.0 else m

    def wash(s, color, fn, blur=0.0, alpha=1.0, clip=None):
        """往画面上刷一层颜色，形状由 fn 画，边缘按 blur 糊开。只处理笔触附近那一块，省时间。"""
        k = s.ss
        m = Image.new('L', s.im.size, 0)
        fn(_Mask(m, k))
        bb = m.getbbox()
        if bb is None:
            return s
        p = int(blur * k * 3) + 2
        box = (max(0, bb[0] - p), max(0, bb[1] - p), min(m.width, bb[2] + p), min(m.height, bb[3] + p))
        m = m.crop(box)
        if blur > 0:
            m = m.filter(ImageFilter.GaussianBlur(blur * k))
        if alpha != 1.0:
            m = m.point(lambda v: int(v * alpha))
        if clip is not None:
            m = Image.fromarray((np.asarray(m, np.float32) * (np.asarray(clip.crop(box), np.float32) / 255)).astype(np.uint8))
        s.im.paste(rgb(color), box, m)
        s.d = ImageDraw.Draw(s.im)
        return s

    def grad(s, color, a0=0.0, a1=1.0, dir='v', box=None, power=1.0):
        """整块（或 box 内）按方向从 a0 到 a1 的不透明度刷一层颜色。v: 从上到下。"""
        k = s.ss
        x0, y0, x1, y1 = [int(v * k) for v in (box or (0, 0, s.w, s.h))]
        w, h = x1 - x0, y1 - y0
        if w <= 0 or h <= 0:
            return s
        t = np.linspace(0, 1, h if dir == 'v' else w) ** power
        a = (a0 + (a1 - a0) * t) * 255
        m = np.tile(a[:, None], (1, w)) if dir == 'v' else np.tile(a[None, :], (h, 1))
        s.im.paste(rgb(color), (x0, y0), Image.fromarray(np.clip(m, 0, 255).astype(np.uint8)))
        s.d = ImageDraw.Draw(s.im)
        return s

    def arr(s):
        return np.asarray(s.im, np.float32)

    def put(s, a):
        s.im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
        s.d = ImageDraw.Draw(s.im)
        return s

    def blend(s, color, mask):
        """mask: 0..1 数组（全分辨率）。"""
        a = s.arr()
        c = np.array(rgb(color), np.float32)
        return s.put(a + (c - a) * np.clip(mask, 0, 1)[..., None])

    def noise(s, color, amount=0.1, scale=24, seed=1, stretch=(1, 1)):
        """低频色块变化，像水粉没刷匀，不是噪点。"""
        h, w = s.im.size[1], s.im.size[0]
        return s.blend(color, np.clip(value_noise(w, h, scale * s.ss, seed, stretch) - 0.5, 0, 1) * 2 * amount)

    def stitches(s, pts, fill, w=1.2, dash=5, gap=3):
        """缝线：沿折线走的短划。"""
        P = np.array(pts, float)
        d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
        t = 0.0
        while t < d[-1]:
            a, b = t, min(t + dash, d[-1])
            s.line([(np.interp(a, d, P[:, 0]), np.interp(a, d, P[:, 1])), (np.interp(b, d, P[:, 0]), np.interp(b, d, P[:, 1]))], fill, w)
            t += dash + gap
        return s

    def paste(s, cv, x, y):
        im = cv if isinstance(cv, Image.Image) else cv.im
        s.im.paste(im, (int(x * s.ss), int(y * s.ss)))
        s.d = ImageDraw.Draw(s.im)
        return s

    def out(s):
        return s.im.resize((s.w, s.h), Image.LANCZOS)


class _Mask:
    def __init__(s, im, k):
        s.im, s.k = im, k
        s.d = ImageDraw.Draw(im)

    def line(s, pts, w=1.0, v=255):
        k = s.k
        q = [(x * k, y * k) for x, y in pts]
        ww = max(1, int(round(w * k)))
        s.d.line(q, v, ww, joint='curve')
        for x, y in (q[0], q[-1]):
            s.d.ellipse([x - ww / 2, y - ww / 2, x + ww / 2, y + ww / 2], v)
        return s

    def taper(s, pts, w0, w1, v=255):
        """粗细变化的笔触。"""
        P = np.array(pts, float)
        n = len(P)
        for i in range(n - 1):
            t = i / max(1, n - 2)
            w = w0 + (w1 - w0) * t
            s.line([P[i], P[i + 1]], max(0.4, w), v)
        return s

    def poly(s, pts, v=255):
        s.d.polygon([(x * s.k, y * s.k) for x, y in pts], v)
        return s

    def rect(s, x0, y0, x1, y1, r=0, v=255):
        k = s.k
        if x1 > x0 and y1 > y0:
            s.d.rounded_rectangle([x0 * k, y0 * k, x1 * k - 1, y1 * k - 1], r * k, v)
        return s

    def circle(s, x, y, r, v=255, ry=None):
        k = s.k
        ry = r if ry is None else ry
        s.d.ellipse([(x - r) * k, (y - ry) * k, (x + r) * k, (y + ry) * k], v)
        return s

    def text(s, x, y, t, size, f='bold', anchor='mm', v=255):
        s.d.text((x * s.k, y * s.k), t, v, font(f, size * s.k), anchor=anchor)
        return s


def value_noise(w, h, scale, seed, stretch=(1, 1)):
    r = np.random.RandomState(seed)
    out = np.zeros((h, w), np.float32)
    amp, tot = 1.0, 0.0
    for o in range(3):
        gw = max(2, int(w / (scale * stretch[0]) * 2 ** o) + 2)
        gh = max(2, int(h / (scale * stretch[1]) * 2 ** o) + 2)
        g = Image.fromarray((r.rand(gh, gw) * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC)
        out += np.asarray(g, np.float32) / 255 * amp
        tot += amp
        amp *= 0.5
    out /= tot
    lo, hi = np.percentile(out, 2), np.percentile(out, 98)
    return np.clip((out - lo) / max(hi - lo, 1e-6), 0, 1)


class Rect:
    """图集里的一格。(a, b) 从左下角起 0..1 → UV。inner 收一点边，防止采到格子外。"""

    def __init__(s, name, x, y, w, h, W, H, inner=1.0):
        s.name, s.x, s.y, s.w, s.h, s.W, s.H, s.inner = name, x, y, w, h, W, H, inner

    def __call__(s, a, b):
        i = s.inner
        px = s.x + i + a * (s.w - 2 * i)
        py = s.y + i + (1 - b) * (s.h - 2 * i)
        return (px / s.W, 1 - py / s.H)

    def sub(s, a0, b0, a1, b1):
        """格子里的一小块，再当成 0..1 用。"""
        def f(a, b):
            return s(a0 + (a1 - a0) * a, b0 + (b1 - b0) * b)
        return f

    def turn(s):
        """横竖对调。"""
        return lambda a, b: s(b, a)

    def flipx(s):
        return lambda a, b: s(1 - a, b)


def _pack(W, H, sizes, name):
    """MaxRects 装箱（短边最贴合），顺序固定。返回 {名: (x, y, w, h)}。"""
    free = [(0, 0, W, H)]
    out = {}
    for k, (w, h) in sorted(sizes.items(), key=lambda kv: (-max(kv[1]), -min(kv[1]), kv[0])):
        best = None
        for fx, fy, fw, fh in free:
            if w <= fw and h <= fh:
                c = (min(fw - w, fh - h), max(fw - w, fh - h), fy, fx)
                if best is None or c < best[0]:
                    best = (c, fx, fy)
        if best is None:
            raise RuntimeError(f'图集 {name} 放不下 {k} {w}x{h}')
        x, y = best[1], best[2]
        out[k] = (x, y, w, h)
        nf = []
        for fx, fy, fw, fh in free:
            if x >= fx + fw or x + w <= fx or y >= fy + fh or y + h <= fy:
                nf.append((fx, fy, fw, fh))
                continue
            if x > fx:
                nf.append((fx, fy, x - fx, fh))
            if x + w < fx + fw:
                nf.append((x + w, fy, fx + fw - x - w, fh))
            if y > fy:
                nf.append((fx, fy, fw, y - fy))
            if y + h < fy + fh:
                nf.append((fx, y + h, fw, fy + fh - y - h))
        free = [r for i, r in enumerate(nf) if not any(j != i and r[0] >= q[0] and r[1] >= q[1] and r[0] + r[2] <= q[0] + q[2] and r[1] + r[3] <= q[1] + q[3] and (r != q or j < i) for j, q in enumerate(nf))]
    return out


class Atlas:
    PAD = 4

    def __init__(s, name, W, H, layout, sw_rows=4):
        """layout: {格名: (w, h)}；另外自动留色卡区（16×16 一格）和渐变条。"""
        s.name, s.W, s.H = name, W, H
        s.im = Image.new('RGB', (W, H), (190, 184, 205))
        s.rects = {}
        s.painted = set()
        s._sw = {}
        P = s.PAD
        s.sw_y0 = H - 16 * sw_rows
        for i in range(24):                               # 放不下就整体缩一点再装，画布按原尺寸画、贴进去时缩
            s.fit = 1 - 0.02 * i
            try:
                pk = _pack(W, s.sw_y0, {k: (int(w * s.fit) + 2 * P, int(h * s.fit) + 2 * P) for k, (w, h) in layout.items()}, name)
                break
            except RuntimeError:
                if i == 23:
                    raise
        for k, (x, y, w, h) in pk.items():
            s.rects[k] = Rect(k, x + P, y + P, w - 2 * P, h - 2 * P, W, H)
        s.sw_cols = W // 16
        s.sw_rows = sw_rows
        s._cur = [0, 0]

    def __getitem__(s, k):
        return s.rects[k]

    def put(s, k, im):
        r = s.rects[k]
        if isinstance(im, Cv):
            im = im.out()
        if im.size != (r.w, r.h):
            im = im.resize((r.w, r.h), Image.LANCZOS)
        s._blit(im.convert('RGB'), r.x, r.y, r.w, r.h, s.PAD)
        s.painted.add(k)

    def _blit(s, im, x, y, w, h, P):
        a = np.asarray(im)
        a = np.pad(a, ((P, P), (P, P), (0, 0)), 'edge')
        s.im.paste(Image.fromarray(a), (x - P, y - P))

    def _cell(s, n):
        c, r = s._cur
        if c + n > s.sw_cols:
            c, r = 0, r + 1
        if r >= s.sw_rows:
            raise RuntimeError(f'图集 {s.name} 色卡用完')
        s._cur = [c + n, r]
        return c * 16, s.sw_y0 + r * 16

    def sw(s, c):
        """纯色格。"""
        c = rgb(c)
        if c not in s._sw:
            x, y = s._cell(1)
            s.im.paste(c, (x, y, x + 16, y + 16))
            s._sw[c] = Rect('sw', x + 4, y + 4, 8, 8, s.W, s.H, 0)
        return s._sw[c]

    def ramp(s, key, stops, cells=6):
        """横向渐变条：stops = [(位置 0..1, 颜色)]，绕一圈用（首尾同色）。纵向略微压暗一点点，避免死板。"""
        k = ('ramp', key)
        if k not in s._sw:
            x, y = s._cell(cells)
            w = cells * 16
            xs = np.linspace(0, 1, w)
            p = [t for t, _ in stops]
            cs = np.array([rgb(c) for _, c in stops], np.float32)
            row = np.stack([np.interp(xs, p, cs[:, i]) for i in range(3)], 1)
            a = np.repeat(row[None], 16, 0)
            s.im.paste(Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)), (x, y))
            s._sw[k] = Rect(key, x + 2, y + 5, w - 4, 6, s.W, s.H, 0)
        return s._sw[k]

    def vgrad(s, c0, c1, c2=None):
        """纵向渐变格（下 c0 → 上 c1；给 c2 就是下、中、上）。用两行高的格子横着存：a 是渐变方向。"""
        k = ('vg', rgb(c0), rgb(c1), rgb(c2) if c2 else None)
        if k not in s._sw:
            st = [(0, c0), (1, c1)] if c2 is None else [(0, c0), (0.5, c1), (1, c2)]
            r = s.ramp(('vg',) + k[1:], st, 4)
            s._sw[k] = lambda a, b, r=r: r(b, 0.5 + 0.0 * a + (a - 0.5) * 0.5)
        return s._sw[k]

    def save(s, path, fast=False):
        miss = set(s.rects) - s.painted
        if miss:
            raise RuntimeError(f'图集 {s.name} 有没画的格子：{sorted(miss)}')
        s.im.save(path, **(dict(compress_level=1) if fast else dict(optimize=True)))


# ---- 常用金属绕圈色带：亮带、暗带都是画死的，平涂着色下也像金属 ----
def metal_stops(base, hi, lo, deep, n=1):
    """一圈的明暗带。n=重复次数。"""
    one = [(0.00, base), (0.08, hi), (0.15, hi), (0.21, base), (0.34, lo), (0.43, deep), (0.50, lo), (0.56, base), (0.66, light(base, 0.35)), (0.74, base), (0.86, lo), (0.94, deep), (1.0, base)]
    if n == 1:
        return one
    out = []
    for i in range(n):
        out += [((t + i) / n, c) for t, c in (one if i == n - 1 else one[:-1])]
    return out


SILVER = metal_stops('#CDD2E2', '#FFFFFF', '#9FA6C2', '#7A7FA3')
STEEL = metal_stops('#BFCADB', '#FBFEFF', '#8E9CB8', '#66749A')
GUN = metal_stops('#667089', '#BAC6DC', '#4A5269', '#343A50')
BLACK = metal_stops('#3B4154', '#8994B0', '#2C3143', '#222636')
GOLD = metal_stops('#EBB94E', '#FFF1B0', '#C98A35', '#9C5F2B')
BRASS = metal_stops('#D9B26A', '#FFF0C4', '#AE7F45', '#7F5636')
COPPER = metal_stops('#E08F62', '#FFD9BC', '#B8623F', '#8A4433')
ROSE = metal_stops('#E9B3A6', '#FFEDE4', '#C58780', '#9A6270')
WHITE = metal_stops('#EEF0F7', '#FFFFFF', '#CDD2E4', '#B4B9D3')
CREAM = metal_stops('#EFE6D2', '#FFFCF1', '#D2C2AE', '#B5A19C')
GREEN = metal_stops('#3FBF7F', '#B4F5CF', '#2A8F63', '#1D6A54')
BLUE = metal_stops('#3F6FC4', '#A9D0FF', '#2C4A8A', '#22386F')


def shift(stops, d, n=48):
    """把一圈的明暗带转个相位（首尾仍然接得上）。"""
    p = [t for t, _ in stops]
    cs = np.array([rgb(c) for _, c in stops], float)
    return [(i / n, tuple(np.interp((i / n + d) % 1.0, p, cs[:, k]) for k in range(3))) for i in range(n + 1)]
