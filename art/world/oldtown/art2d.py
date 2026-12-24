"""二维画图工具：超采样画布、中文排版、小图标、可平铺噪声。"""
import json, math, os
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from scipy import ndimage as ndi

BASE = Path(__file__).resolve().parent
SS = 2                                                     # 超采样倍数
_SRC = Path('/opt/bpyenv/fonts_src')
FONTS = {
    'brush': ('ma-shan-zheng', 0), 'cursive': ('zhi-mang-xing', 0), 'wei': ('zcool-xiaowei', 0), 'cute': ('zcool-kuaile', 0), 'fat': ('zcool-qingke-huangyou', 0),
    'song': ('/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc', 2), 'hei': ('/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc', 2),
}
USED = {k: set() for k in FONTS}
_cache = {}


def source(name):
    """完整字体的位置和序号。"""
    p, i = FONTS[name]; return (p if p.startswith('/') else str(_SRC / p / 'package/files' / f'{p}-chinese-simplified-400-normal.woff2')), i


def font(name, size):
    size = max(4, int(round(size))); k = (name, size)
    if k not in _cache:
        sub = BASE / 'fonts' / f'{name}.ttf'
        if sub.exists() and not os.environ.get('OLDTOWN_FULL_FONTS'): _cache[k] = ImageFont.truetype(str(sub), size)
        else: p, i = source(name); _cache[k] = ImageFont.truetype(p, size, index=i)
    return _cache[k]


def rgb(c):
    if isinstance(c, str):
        c = c.lstrip('#'); c = ''.join(q * 2 for q in c) if len(c) == 3 else c; return tuple(int(c[i:i + 2], 16) for i in range(0, len(c), 2))
    return tuple(int(v) for v in c)


def mix(a, b, t):
    a, b = rgb(a), rgb(b); return tuple(int(round(x + (y - x) * t)) for x, y in zip(a[:3], b[:3]))


def lit(c, k):
    """k>0 提亮，k<0 压暗（偏冷紫）。"""
    return mix(c, '#FFFDF4', k) if k > 0 else mix(c, '#3A2E50', -k)


class Art:
    """以最终像素为单位的画布，内部按 SS 倍绘制。"""
    def __init__(self, w, h, bg=None):
        self.w, self.h = w, h
        self.im = Image.new('RGBA', (w * SS, h * SS), rgb(bg) + ((255,) if len(rgb(bg)) == 3 else ()) if bg else (0, 0, 0, 0)); self.d = ImageDraw.Draw(self.im)

    def _s(self, p): return [tuple(v * SS for v in q) for q in p]
    def rect(self, x0, y0, x1, y1, fill=None, r=0, line=None, lw=1):
        if x1 <= x0 or y1 <= y0: return
        b = [x0 * SS, y0 * SS, x1 * SS - 1, y1 * SS - 1]
        a = dict(fill=rgb(fill) if fill else None, outline=rgb(line) if line else None, width=max(1, int(lw * SS)))
        self.d.rounded_rectangle(b, r * SS, **a) if r else self.d.rectangle(b, **a)
    def poly(self, p, fill, line=None, lw=1):
        self.d.polygon(self._s(p), fill=rgb(fill))
        if line: self.d.line(self._s(list(p) + [p[0]]), fill=rgb(line), width=max(1, int(lw * SS)), joint='curve')
    def line(self, p, fill, lw=1): self.d.line(self._s(p), fill=rgb(fill), width=max(1, int(round(lw * SS))), joint='curve')
    def circ(self, x, y, r, fill=None, line=None, lw=1, ry=None):
        ry = r if ry is None else ry
        self.d.ellipse([(x - r) * SS, (y - ry) * SS, (x + r) * SS, (y + ry) * SS], fill=rgb(fill) if fill else None, outline=rgb(line) if line else None, width=max(1, int(lw * SS)))
    def arc(self, x, y, r, a0, a1, fill, lw=1, ry=None):
        ry = r if ry is None else ry
        self.d.arc([(x - r) * SS, (y - ry) * SS, (x + r) * SS, (y + ry) * SS], a0, a1, fill=rgb(fill), width=max(1, int(lw * SS)))
    def text(self, x, y, s, f, size, fill, anchor='mm', stroke=0, sfill=None, shadow=None):
        USED[f] |= set(s); F = font(f, size * SS)
        if shadow: self.d.text(((x + shadow[0]) * SS, (y + shadow[1]) * SS), s, font=F, fill=rgb(shadow[2]), anchor=anchor)
        self.d.text((x * SS, y * SS), s, font=F, fill=rgb(fill), anchor=anchor, stroke_width=int(stroke * SS), stroke_fill=rgb(sfill) if sfill else None)
    def fit(self, x0, y0, x1, y1, s, f, fill, gap=0., **k):
        """在框里排一行，尽量大；gap 为字距（占字高比例）。"""
        USED[f] |= set(s); W, H = x1 - x0, y1 - y0; n = len(s); size = H
        for _ in range(12):
            F = font(f, size * SS); ws = [F.getlength(c) / SS for c in s]; tot = sum(ws) + gap * size * (n - 1); bb = F.getbbox(s, anchor='ls'); hh = (bb[3] - bb[1]) / SS
            q = min(W / tot, H / hh, 1.6)
            if .985 < q < 1.03: break
            size *= q
        F = font(f, size * SS); bb = F.getbbox(s, anchor='ls'); cy = (y0 + y1) / 2 - (bb[1] + bb[3]) / 2 / SS; ws = [F.getlength(c) / SS for c in s]; tot = sum(ws) + gap * size * (n - 1); x = (x0 + x1) / 2 - tot / 2
        for c, w in zip(s, ws): self.text(x, cy, c, f, size, fill, 'ls', **k); x += w + gap * size
        return size
    def vfit(self, x0, y0, x1, y1, s, f, fill, **k):
        """竖排：每字一格。"""
        n = len(s); H = (y1 - y0) / n; size = min(H * .96, (x1 - x0))
        for i, c in enumerate(s):
            F = font(f, size * SS); bb = F.getbbox(c, anchor='ls'); cx = (x0 + x1) / 2 - (bb[0] + bb[2]) / 2 / SS; cy = y0 + H * (i + .5) - (bb[1] + bb[3]) / 2 / SS
            self.text(cx, cy, c, f, size, fill, 'ls', **k)
    def grad(self, top, bot, box=None, alpha=1.):
        """在已有像素上叠纵向渐变（乘法）。"""
        a = np.asarray(self.im).astype(np.float32); y0, y1 = (0, self.im.height) if box is None else (int(box[0] * SS), int(box[1] * SS))
        k = np.linspace(top, bot, y1 - y0)[:, None, None]; a[y0:y1, :, :3] *= k; self.im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), 'RGBA'); self.d = ImageDraw.Draw(self.im)
    def paste(self, o, x, y):
        self.im.alpha_composite(o.im if isinstance(o, Art) else o, (int(x * SS), int(y * SS))); self.d = ImageDraw.Draw(self.im)
    def out(self): return self.im.resize((self.w, self.h), Image.LANCZOS)


# ---------------------------------------------------------------- 曲线与图标（单位框 0..1，y 向下）
def smooth(pts, n=10):
    p = np.asarray(pts, float); k = len(p); out = []
    for i in range(k):
        a, b, c, d = p[i - 1], p[i], p[(i + 1) % k], p[(i + 2) % k]
        for t in np.arange(n) / n: out.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return np.array(out)


WHALE = smooth([(.02, .52), (.06, .36), (.17, .24), (.33, .19), (.50, .24), (.64, .37), (.76, .44), (.83, .38), (.82, .24), (.76, .12), (.80, .08), (.89, .15), (.925, .24), (.95, .14), (.99, .05), (1.0, .11),
                (.985, .27), (.93, .40), (.90, .52), (.80, .64), (.64, .76), (.45, .86), (.26, .86), (.11, .76), (.04, .64)])
FISH = smooth([(.02, .5), (.16, .28), (.40, .20), (.62, .36), (.74, .44), (.98, .18), (.90, .5), (.98, .82), (.74, .56), (.62, .64), (.40, .80), (.16, .72)])
CAT = smooth([(.30, .98), (.22, .80), (.24, .62), (.30, .48), (.24, .34), (.24, .18), (.27, .04), (.36, .13), (.48, .13), (.57, .04), (.60, .18), (.60, .34), (.55, .46), (.66, .58), (.74, .76), (.74, .92), (.90, .88), (.94, .72), (.99, .74), (.97, .93), (.84, .99)], 8)
DROP = smooth([(.5, .02), (.62, .22), (.78, .46), (.80, .70), (.66, .92), (.5, .97), (.34, .92), (.20, .70), (.22, .46), (.38, .22)])
FLAME = smooth([(.50, .02), (.58, .20), (.76, .38), (.84, .62), (.74, .88), (.52, .98), (.28, .90), (.16, .66), (.24, .44), (.34, .56), (.38, .30)])


def P(shape, x, y, w, h=None, flip=False):
    h = w if h is None else h; s = np.array(shape, float)
    if flip: s[:, 0] = 1 - s[:, 0]
    return [(x + a * w, y + b * h) for a, b in s]


def whale(a, x, y, w, c='#FFFFFF', eye='#22335C', belly=None, flip=False, spout=True):
    h = w * .62; f = (lambda u: x + (1 - u) * w) if flip else (lambda u: x + u * w); g = lambda v: y + v * h
    a.poly(P(WHALE, x, y, w, h, flip), c)
    b = belly or mix(c, eye, .30)
    for k in range(4):
        o = k * .052; a.line([(f(.075 + o * .7), g(.63 + o * .62)), (f(.20 + o), g(.735 + o * .55)), (f(.38 + o * .8), g(.745 + o * .5)), (f(.52 + o * .5), g(.70 + o * .55))], b, max(.7, w * .009))
    a.circ(f(.155), g(.50), w * .017, eye); a.poly([(f(.36), g(.66)), (f(.50), g(.63)), (f(.47), g(.86)), (f(.40), g(.99)), (f(.37), g(.88))], mix(c, eye, .16))
    a.arc(f(.115), g(.555), w * .035, 20 if not flip else 60, 120 if not flip else 160, eye, max(.7, w * .008))
    if spout:
        for s in (-1, 1): a.arc(f(.25) + s * w * .045, g(.10), w * .045, 180 if s > 0 else 270, 270 if s > 0 else 360, c, max(.8, w * .016), ry=w * .06)


def bowl(a, x, y, w, c='#FFFFFF', c2='#D8513C', steam=True):
    a.poly([(x, y + w * .42), (x + w, y + w * .42), (x + w * .80, y + w * .84), (x + w * .20, y + w * .84)], c); a.rect(x + w * .32, y + w * .84, x + w * .68, y + w * .91, c)
    a.rect(x, y + w * .40, x + w, y + w * .47, c2); a.line([(x + w * .55, y + w * .38), (x + w * .98, y + w * .10)], c2, w * .035); a.line([(x + w * .66, y + w * .38), (x + w * 1.04, y + w * .18)], c2, w * .035)
    if steam:
        for i in range(3):
            X = x + w * (.16 + i * .16); a.line(smooth_open([(X, y + w * .33), (X + w * .05, y + w * .24), (X - w * .03, y + w * .14), (X + w * .03, y + w * .04)]), c, w * .035)


def smooth_open(p, n=8):
    p = np.asarray(p, float); q = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]]); o = []
    for i in range(1, len(q) - 2):
        a, b, c, d = q[i - 1:i + 3]
        for t in np.arange(n) / n: o.append(tuple(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3)))
    return o + [tuple(p[-1])]


def star(a, x, y, r, c, n=5, k=.42, rot=-90):
    a.poly([(x + (r if i % 2 == 0 else r * k) * math.cos(math.radians(rot + i * 180 / n)), y + (r if i % 2 == 0 else r * k) * math.sin(math.radians(rot + i * 180 / n))) for i in range(2 * n)], c)


def moon(a, x, y, r, c, bg): a.circ(x, y, r, c); a.circ(x + r * .42, y - r * .16, r * .84, bg)


def octopus(a, x, y, w, c='#E4543C', e='#3A2030'):
    a.circ(x + w * .5, y + w * .36, w * .33, c)
    for i in range(6):
        X = x + w * (.14 + i * .144); s = -1 if i < 3 else 1; a.line(smooth_open([(x + w * (.32 + i * .072), y + w * .58), (X, y + w * .74), (X + s * w * .06, y + w * .90), (X + s * w * .13, y + w * .84)]), c, w * .11)
    a.circ(x + w * .38, y + w * .36, w * .045, e); a.circ(x + w * .62, y + w * .36, w * .045, e); a.circ(x + w * .5, y + w * .48, w * .07, mix(c, e, .35)); a.circ(x + w * .28, y + w * .45, w * .05, lit(c, .35)); a.circ(x + w * .72, y + w * .45, w * .05, lit(c, .35))


def clockface(a, x, y, r, h=10, m=9, face='#FFF8E6', rim='#8A5A34', ink='#3A3040', hands=True, roman=False):
    a.circ(x, y, r, rim); a.circ(x, y, r * .87, face)
    for i in range(12):
        t = math.radians(i * 30 - 90); k = .66 if i % 3 == 0 else .72; a.line([(x + r * k * math.cos(t), y + r * k * math.sin(t)), (x + r * .79 * math.cos(t), y + r * .79 * math.sin(t))], ink, r * (.075 if i % 3 == 0 else .04))
    if hands:
        for t, l, w in ((h * 30 + m / 2, .42, .085), (m * 6, .64, .055)):
            t = math.radians(t - 90); a.line([(x - r * .1 * math.cos(t), y - r * .1 * math.sin(t)), (x + r * l * math.cos(t), y + r * l * math.sin(t))], ink, r * w)
    a.circ(x, y, r * .07, ink)


# ---------------------------------------------------------------- 可平铺噪声
def noise(h, w, sy, sx, seed, wrapy=False):
    """高斯平滑噪声，归一到约 ±1，横向无缝。"""
    n = np.random.default_rng(seed).standard_normal((h, w)); n = ndi.gaussian_filter1d(n, sx, axis=1, mode='wrap'); n = ndi.gaussian_filter1d(n, sy, axis=0, mode='wrap' if wrapy else 'reflect'); return n / (np.abs(n).max() + 1e-9)


def voronoi(h, w, pts, seed=0, metric=(1., 1.)):
    """横向无缝的泰森多边形，返回 (编号, 到边界的近似距离, 到种子的偏移)。"""
    from scipy.spatial import cKDTree
    p = np.asarray(pts, float); n = len(p); q = np.concatenate([p, p + [w, 0], p - [w, 0]]) * metric; t = cKDTree(q)
    y, x = np.mgrid[0:h, 0:w]; g = np.stack([x.ravel() * metric[0], y.ravel() * metric[1]], 1); d, i = t.query(g, k=2)
    a, b = q[i[:, 0]], q[i[:, 1]]; e = np.linalg.norm(b - a, axis=1); m = (a + b) / 2; dist = np.abs(((g - m) * (b - a)).sum(1)) / (e + 1e-9)
    off = (g - a); return (i[:, 0] % n).reshape(h, w), dist.reshape(h, w), off.reshape(h, w, 2)


def smoothstep(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)


class Atlas:
    """按行装箱的图集。put 先登记，build 后得到每块的 UV。"""
    def __init__(self, name, size, pad=4): self.name, self.S, self.pad, self.items = name, size, pad, {}
    def put(self, id, art):
        assert id not in self.items, id
        self.items[id] = art.out() if isinstance(art, Art) else art
    def build(self):
        H = self.S if isinstance(self.S, tuple) else (self.S, self.S); W, Hh = H; im = Image.new('RGBA', (W, Hh), (0, 0, 0, 0)); x = y = row = 0; r = {}; p = self.pad
        for id, a in sorted(self.items.items(), key=lambda k: (-k[1].height, -k[1].width, k[0])):
            w, h = a.size
            if x + w + 2 * p > W: x = 0; y += row; row = 0
            if y + h + 2 * p > Hh: raise RuntimeError(f'{self.name} 图集装不下：{id}，已用 {y}/{Hh}')
            b = np.asarray(a); e = np.pad(b, ((p, p), (p, p), (0, 0)), mode='edge'); im.paste(Image.fromarray(e, 'RGBA'), (x, y))
            r[id] = ((x + p + .5) / W, 1 - (y + p + h - .5) / Hh, (x + p + w - .5) / W, 1 - (y + p + .5) / Hh); x += w + 2 * p; row = max(row, h + 2 * p)
        self.used = (y + row) / Hh; return im, r
