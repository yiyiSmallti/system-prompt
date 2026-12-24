"""全部贴图都在这里用 PIL 画出来，没有外部图片。
python tex.py <图集名> <贴图目录> <坐标表目录>  画一张 png，并写出每块区域的 UV。build.py 会并行调它。"""
import sys, json, math
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from pal import P, NAMES

NOTO = '/usr/share/fonts/opentype/noto/NotoSans%s-%s.ttc'
def _sc(path, fam):
    for i in range(12):
        try: f = ImageFont.truetype(path, 20, index=i)
        except OSError: break
        if f.getname()[0] == fam: return i
    raise SystemExit(f'缺字体 {fam}：apt-get install -y fonts-noto-cjk fonts-lxgw-wenkai fonts-smiley-sans')
FONTS = {}
def _reg():
    b, r = '/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc', '/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'
    s = '/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc'
    FONTS.update(b=(b, _sc(b, 'Noto Sans CJK SC')), r=(r, _sc(r, 'Noto Sans CJK SC')), s=(s, _sc(s, 'Noto Serif CJK SC')),
                 m=(b, _sc(b, 'Noto Sans Mono CJK SC')), h=('/usr/share/fonts/truetype/lxgw-wenkai/LXGWWenKai-Bold.ttf', 0),
                 k=('/usr/share/fonts/truetype/lxgw-wenkai/LXGWWenKai-Regular.ttf', 0), y=('/usr/share/fonts/truetype/smiley-sans/SmileySans-Oblique.ttf', 0))
_reg()
_fc, _gl = {}, {}
def font(f, size):
    k = (f, int(round(size)))
    if k not in _fc: _fc[k] = ImageFont.truetype(FONTS[f][0], max(4, k[1]), index=FONTS[f][1])
    return _fc[k]
def glyph_ok(f, ch):
    """字体里没有这个字就报错，不让豆腐块混进贴图。"""
    k = (f, ch)
    if k not in _gl:
        ft = font(f, 40); a = ft.getmask(ch); b = ft.getmask('\U0010fffd')
        _gl[k] = ch.isspace() or not (a.size == b.size and bytes(a) == bytes(b))
    assert _gl[k], f'字体 {f} 缺字 {ch!r}'

def rgb(c):
    if isinstance(c, tuple): return c
    c = P.get(c, c).lstrip('#'); return tuple(int(c[i:i+2], 16) for i in (0, 2, 4))
def mix(a, b, t):
    a, b = rgb(a), rgb(b); return tuple(int(round(x + (y - x) * t)) for x, y in zip(a, b))
def dk(c, t=.12): return mix(c, '#4A3F78', t)
def lt(c, t=.3): return mix(c, '#FFFFFF', t)

class C:
    """画布：按最终像素写坐标，内部放大 k 倍画，最后缩小抗锯齿。"""
    def __init__(s, w, h, bg='paper', k=3, mode='RGB'):
        s.w, s.h, s.k = w, h, k
        s.im = Image.new(mode, (w * k, h * k), rgb(bg) if mode == 'RGB' else (0, 0, 0, 0)); s.d = ImageDraw.Draw(s.im)
    def _p(s, pts): return [(x * s.k, y * s.k) for x, y in pts]
    def rect(s, x0, y0, x1, y1, fill=None, r=0, ol=None, lw=1):
        if x1 < x0 or y1 < y0: return
        b = [x0 * s.k, y0 * s.k, x1 * s.k - 1, y1 * s.k - 1]; f = rgb(fill) if fill is not None else None; o = rgb(ol) if ol is not None else None
        w = max(1, int(round(lw * s.k)))
        if r: s.d.rounded_rectangle(b, min(r * s.k, (b[2]-b[0])/2, (b[3]-b[1])/2), f, o, w if ol is not None else 0)
        else: s.d.rectangle(b, f, o, w if ol is not None else 0)
    def grad(s, x0, y0, x1, y1, c0, c1, horiz=False):
        a, b = np.array(rgb(c0), float), np.array(rgb(c1), float); X0, Y0, X1, Y1 = [int(round(v * s.k)) for v in (x0, y0, x1, y1)]
        n = max(1, (X1 - X0) if horiz else (Y1 - Y0)); t = np.linspace(0, 1, n)[:, None]; row = np.round(a + (b - a) * t).astype(np.uint8)
        arr = np.broadcast_to(row[None, :, :] if horiz else row[:, None, :], (Y1 - Y0, X1 - X0, 3)); s.im.paste(Image.fromarray(np.ascontiguousarray(arr)), (X0, Y0))
    def line(s, pts, fill, w=1): 
        W = max(1, int(round(w * s.k))); q = s._p(pts); s.d.line(q, rgb(fill), W, joint='curve')
        if W > 3:
            for x, y in (q[0], q[-1]): s.d.ellipse([x - W/2, y - W/2, x + W/2, y + W/2], rgb(fill))
    def poly(s, pts, fill): s.d.polygon(s._p(pts), rgb(fill))
    def ell(s, cx, cy, rx, ry=None, fill=None, ol=None, lw=1):
        ry = rx if ry is None else ry
        s.d.ellipse([(cx - rx) * s.k, (cy - ry) * s.k, (cx + rx) * s.k, (cy + ry) * s.k], rgb(fill) if fill is not None else None, rgb(ol) if ol is not None else None, max(1, int(round(lw * s.k))) if ol is not None else 0)
    def arc(s, cx, cy, rx, ry, a0, a1, fill, w=1): s.d.arc([(cx - rx) * s.k, (cy - ry) * s.k, (cx + rx) * s.k, (cy + ry) * s.k], a0, a1, rgb(fill), max(1, int(round(w * s.k))))
    def pie(s, cx, cy, rx, ry, a0, a1, fill): s.d.pieslice([(cx - rx) * s.k, (cy - ry) * s.k, (cx + rx) * s.k, (cy + ry) * s.k], a0, a1, rgb(fill))
    def tw(s, t, size, f='b', sp=0):
        ft = font(f, size * s.k); return ft.getlength(t) / s.k + sp * max(0, len(t) - 1)
    def text(s, x, y, t, size, fill='ink', f='b', an='mm', sp=0, maxw=None, stroke=0, sfill='white', rot=0):
        for ch in t: glyph_ok(f, ch)
        if maxw:
            while s.tw(t, size, f, sp) > maxw and size > 4: size *= .97
        ft = font(f, size * s.k); X, Y = x * s.k, y * s.k; kw = dict(fill=rgb(fill), font=ft)
        if stroke: kw.update(stroke_width=int(round(stroke * s.k)), stroke_fill=rgb(sfill))
        if rot:
            L = int(ft.getlength(t)) + 20; H = int(size * s.k * 1.6); m = Image.new('L', (L, H), 0); ImageDraw.Draw(m).text((L/2, H/2), t, 255, ft, 'mm')
            m = m.rotate(rot, Image.BICUBIC, True); s.im.paste(rgb(fill) if s.im.mode == 'RGB' else rgb(fill) + (255,), (int(X - m.width/2), int(Y - m.height/2)), m); return
        if sp:
            w = s.tw(t, size, f, sp) * s.k; cx = X - (w / 2 if an[0] == 'm' else w if an[0] == 'r' else 0)
            for ch in t: s.d.text((cx, Y), ch, anchor='l' + an[1], **kw); cx += ft.getlength(ch) + sp * s.k
        else: s.d.text((X, Y), t, anchor=an, **kw)
    def paste(s, o, x, y, rot=0):
        im = o.im if o.k == s.k else o.im.resize((o.w * s.k, o.h * s.k), Image.LANCZOS)
        if rot: im = im.convert('RGBA').rotate(rot, Image.BICUBIC, True)
        s.im.paste(im, (int(x * s.k), int(y * s.k)), im if im.mode == 'RGBA' else None)
    def out(s): return s.im.resize((s.w, s.h), Image.LANCZOS)

ITEMS = {}
def it(sheet, name, w, h, k=3, bg='paper', mode='RGB'):
    def deco(fn): ITEMS.setdefault(sheet, []).append((name, w, h, k, bg, mode, fn)); return fn
    return deco

# ---------- 小图案 ----------
def blossom(c, x, y, r, col='sakura', core='rose', rot=0):
    for i in range(5):
        a = rot + i * math.tau / 5 - math.pi / 2; px, py = math.cos(a), math.sin(a); q = []
        for t in range(13):
            u = t / 12 * 2 - 1; wd = .42 * math.sqrt(max(0, 1 - u * u)); d = .55 + .47 * (1 - u * u) ** .5 * 0 + (.5 * (1 - abs(u) ** 2.2)) - (.12 if abs(u) < .12 else 0)
            q.append((x + r * (px * d - py * u * .42), y + r * (py * d + px * u * .42)))
        c.poly([(x, y)] + q, col)
    c.ell(x, y, r * .16, fill=core)
def whale(c, x, y, s, col='white', eye='sea', belly=None):
    pts = []
    for i in range(41):
        a = math.pi * i / 40; pts.append((x - s * math.cos(a) * 1.0, y - s * .62 * math.sin(a) ** .8))
    for i in range(41):
        a = math.pi * i / 40; pts.append((x + s * math.cos(a), y + s * .34 * math.sin(a)))
    c.poly(pts, col)
    c.poly([(x + s * .8, y - s * .12), (x + s * 1.32, y - s * .5), (x + s * 1.28, y - s * .85), (x + s * 1.52, y - s * .66), (x + s * 1.86, y - s * .82), (x + s * 1.7, y - s * .42), (x + s * 1.36, y - s * .1), (x + s * .9, y + s * .2)], col)
    if belly:
        for j in range(4): c.arc(x - s * .25, y + s * (.02 + j * .07), s * .62, s * .16, 20, 160, belly, s * .025)
    c.ell(x - s * .56, y - s * .1, s * .06, fill=eye)
    c.arc(x - s * .66, y + s * .02, s * .16, s * .1, 20, 120, eye, s * .035)
def waves(c, x0, x1, y, amp, lam, col, w=2, ph=0):
    c.line([(x0 + i * (x1 - x0) / 120, y + amp * math.sin(ph + i * (x1 - x0) / 120 / lam * math.tau)) for i in range(121)], col, w)
def steam(c, x, y, s, col='white', w=1.5):
    for j in (-1, 0, 1): c.line([(x + j * s * .3 + s * .08 * math.sin(i / 14 * math.tau + j), y - i / 14 * s * (.8 + .2 * (j == 0))) for i in range(15)], col, w)
def bowl(c, x, y, s, body='white', rim='sky', fill='rice', kind='rice'):
    if kind == 'rice':
        c.pie(x, y, s * .86, s * .74, 180, 360, fill)
        for dx, dy in ((-.3, -.3), (.1, -.5), (.4, -.25), (-.05, -.2), (-.5, -.12), (.25, -.42)): c.line([(x + dx * s, y + dy * s), (x + (dx + .09) * s, y + (dy - .04) * s)], dk(fill, .14), s * .035)
    else:
        c.ell(x, y, s * .9, s * .22, fill=fill)
        if kind == 'noodle':
            for j in range(4): c.line([(x - s * .62 + i * s * .062, y - s * .02 + j * s * .04 + s * .035 * math.sin(i * 1.1 + j)) for i in range(18)], 'lemon', s * .035)
            c.ell(x + s * .36, y - s * .04, s * .2, s * .09, fill='white'); c.ell(x + s * .36, y - s * .05, s * .1, s * .05, fill='egg'); c.ell(x - s * .35, y - s * .02, s * .16, s * .06, fill='veg')
        if kind == 'soup':
            for dx in (-.4, 0, .35): c.ell(x + dx * s, y - s * .02, s * .13, s * .05, fill='veg' if dx else 'egg')
        if kind == 'fish':
            for dx in (-.4, -.05, .3): c.ell(x + dx * s, y - s * .03, s * .18, s * .06, fill='fish'); c.ell(x + dx * s + s * .1, y - s * .05, s * .05, s * .03, fill='veg')
    c.pie(x, y - s * .02, s, s * .84, 0, 180, body); c.rect(x - s * .38, y + s * .74, x + s * .38, y + s * .92, body); c.arc(x, y + s * .05, s * .98, s * .6, 25, 155, rim, s * .07)
def plate(c, x, y, s, kind):
    c.ell(x, y + s * .1, s * 1.1, s * .5, fill='silver'); c.ell(x, y + s * .04, s * 1.1, s * .5, fill='white'); c.ell(x, y + s * .02, s * .86, s * .36, fill='fog')
    r = np.random.default_rng(len(kind) * 7 + ord(kind[0]))
    def blobs(cols, n, a, b):
        for i in range(n):
            t, q = r.uniform(0, math.tau), r.uniform(0, .75) ** .5; c.ell(x + math.cos(t) * q * s * .7, y - s * .06 + math.sin(t) * q * s * .22 - s * .08, s * r.uniform(a, b), s * r.uniform(a, b) * .7, fill=cols[i % len(cols)])
    if kind == 'egg': blobs(['egg', 'tomato', 'yellow'], 18, .12, .2)
    if kind == 'pork': blobs(['soy', 'bean', '#A65A35'], 12, .14, .2); blobs(['leafl'], 5, .04, .06)
    if kind == 'tofu': blobs(['tofu', 'milk'], 12, .12, .16); blobs(['chili'], 9, .05, .09); blobs(['veg'], 5, .03, .05)
    if kind == 'veg': blobs(['veg', 'leafl', 'cabbage'], 18, .12, .2)
    if kind == 'curry':
        c.pie(x - s * .2, y, s * .55, s * .5, 180, 360, 'rice'); c.ell(x + s * .3, y - s * .02, s * .52, s * .26, fill='curry')
        for dx, dy, q in ((.15, -.05, 'orange'), (.45, 0, 'custard'), (.3, .1, 'orange'), (.55, -.1, 'soy')): c.ell(x + dx * s, y + dy * s, s * .08, s * .06, fill=q)
    if kind == 'cutlet':
        plate_c = c; plate_c.pie(x - s * .25, y, s * .5, s * .46, 180, 360, 'rice'); c.ell(x + s * .32, y + s * .06, s * .5, s * .22, fill='curry')
        for i in range(5): c.rect(x - s * .1 + i * s * .15, y - s * .24, x + s * .03 + i * s * .15, y + s * .05, 'honey', r=s * .04); c.rect(x - s * .1 + i * s * .15, y - s * .24, x - s * .07 + i * s * .15, y + s * .05, 'soy')
def pudding(c, x, y, s):
    c.ell(x, y + s * .42, s * .9, s * .2, fill='white'); c.poly([(x - s * .62, y + s * .4), (x + s * .62, y + s * .4), (x + s * .42, y - s * .35), (x - s * .42, y - s * .35)], 'custard'); c.ell(x, y + s * .4, s * .62, s * .14, fill='custard')
    c.poly([(x - s * .46, y - s * .18), (x + s * .46, y - s * .18), (x + s * .42, y - s * .36), (x - s * .42, y - s * .36)], 'caramel'); c.ell(x, y - s * .36, s * .42, s * .1, fill='caramel'); c.ell(x, y - s * .5, s * .1, fill='red')
def grain_kid(c, x, y, s, col='rice', mood=0):
    c.ell(x, y, s * .62, s * .9, fill=dk(col, .12)); c.ell(x - s * .03, y - s * .03, s * .58, s * .86, fill=col); c.poly([(x + s * .1, y - s * .86), (x + s * .36, y - s * 1.05), (x + s * .3, y - s * .7)], 'leafl')
    for dx in (-.2, .2): c.ell(x + dx * s, y - s * .08, s * .06, s * .09, fill='ink'); c.ell(x + dx * 1.7 * s, y + s * .1, s * .09, s * .05, fill='sakura')
    c.arc(x, y + s * .04, s * .13, s * .12, 15, 165, 'ink', s * .045)
def note(c, x, y, s, col='ink', two=False):
    c.ell(x, y, s * .2, s * .15, fill=col); c.line([(x + s * .17, y), (x + s * .17, y - s * .75)], col, s * .06)
    if two: c.ell(x + s * .55, y - s * .05, s * .2, s * .15, fill=col); c.line([(x + s * .72, y - s * .05), (x + s * .72, y - s * .8)], col, s * .06); c.line([(x + s * .17, y - s * .73), (x + s * .72, y - s * .79)], col, s * .13)
    else: c.line([(x + s * .17, y - s * .74), (x + s * .36, y - s * .5), (x + s * .32, y - s * .32)], col, s * .07)
def tape(c, x, y, w=22, h=8, col='lemon', rot=0):
    a = math.radians(rot); ca, sa = math.cos(a), math.sin(a); c.poly([(x + u * ca - v * sa, y + u * sa + v * ca) for u, v in ((-w/2, -h/2), (w/2, -h/2), (w/2, h/2), (-w/2, h/2))], col)
def crest(c, x, y, r, bg='navy', fg='white'):
    c.ell(x, y, r, fill=bg); c.ell(x, y, r * .93, ol=fg, lw=r * .035); c.ell(x, y, r * .84, ol='gold', lw=r * .02)
    blossom(c, x, y - r * .22, r * .46, 'sakura', 'gold')
    for j, w in enumerate((.62, .52, .36)): waves(c, x - r * w, x + r * w, y + r * (.3 + j * .15), r * .045, r * .3, fg if j != 1 else 'sky', r * .05, j)
def corner_pins(c, col='red'):
    for x in (9, c.w - 9): c.ell(x, 9, 4, fill=dk(col, .3)); c.ell(x - .6, 8.2, 3.6, fill=col)

# ---------- 色卡 ----------
def sheet_paint():
    W = 1024; im = np.full((W, W, 3), 214, np.uint8); reg = {}
    yy = (np.arange(128) + .5) / 128
    for i, n in enumerate(NAMES):
        x, y = (i % 16) * 64, (i // 16) * 128; base = np.array(rgb(n), float); L = base @ [.3, .59, .11] / 255
        top = np.array(mix(n, '#FFFFFF', .07 + .05 * (1 - L)), float); bot = np.array(mix(mix(n, '#6A58A0', .11), '#000000', .05), float)
        t = yy[:, None]; s = np.clip(t / .55, 0, 1); s = s * s * (3 - 2 * s); g = np.where(t < .55, top + (base - top) * s, base + (bot - base) * (np.clip(t - .55, 0, 1) / .45) ** 1.3)
        hl = np.array(mix(n, '#FFFFFF', .30 + .36 * L), float); h = hl + (np.array(mix(n, '#FFFFFF', .1 + .2 * L), float) - hl) * t
        im[y:y+128, x:x+44] = np.round(g)[:, None]; im[y:y+128, x+44:x+64] = np.round(h)[:, None]
        reg[n] = [x, y, 64, 128]
    img = Image.fromarray(im)
    def bands(stops, w, name, x, y=896):
        a = np.zeros((128, w, 3)); ys = np.linspace(0, 1, 128)
        for ch in range(3): a[:, :, ch] = np.interp(ys, [q[0] for q in stops], [rgb(q[1])[ch] for q in stops])[:, None]
        img.paste(Image.fromarray(np.round(a).astype(np.uint8)), (x, y)); reg[name] = [x, y, w, 128]
    # 上下是高光带的金属、漆面：圆管和旋转体按法线取色，看起来像有反射
    bands([(0, '#FFFFFF'), (.22, '#EAF2F9'), (.40, '#BCCCDD'), (.47, '#7E8EA8'), (.55, '#96A5BB'), (.72, '#C6D2DF'), (.9, '#A9B7C9'), (1, '#8493AB')], 64, 'chrome', 0)
    bands([(0, '#FFF7DA'), (.25, '#F6DB94'), (.45, '#C98F3E'), (.55, '#B97C35'), (.78, '#E8BE6A'), (1, '#A9702F')], 64, 'brass', 64)
    bands([(0, '#8C97B4'), (.12, '#5A6580'), (.3, '#343C54'), (.5, '#222839'), (.8, '#2C3348'), (1, '#1C2133')], 64, 'gloss', 128)
    bands([(0, '#FFD5C9'), (.14, '#F0705F'), (.4, '#CC3A35'), (.7, '#A8283A'), (1, '#7E1D33')], 64, 'glossred', 192)
    bands([(0, '#E3F4FF'), (.14, '#8CC6F2'), (.4, '#4F97DA'), (.7, '#3873BB'), (1, '#2E5796')], 64, 'glossblue', 256)
    bands([(0, '#FFFFFF'), (.2, '#FFFDF4'), (.6, '#F3EAD6'), (1, '#D9CBB8')], 64, 'glosswhite', 320)
    bands([(0, '#FFF0F5'), (.2, '#FBD3E0'), (.6, '#F2A9C2'), (1, '#CF7FA6')], 64, 'glosspink', 384)
    c = C(128, 128, '#DDF0FA', 4)
    for x, w in ((14, 16), (40, 6), (78, 24), (110, 5)): c.poly([(x, 128), (x + w, 128), (x + w + 46, 0), (x + 46, 0)], '#FFFFFF')
    img.paste(c.out(), (448, 896)); reg['pane'] = [448, 896, 128, 128]
    a = np.zeros((128, 128, 3)); Y, X = np.mgrid[0:128, 0:128]; d = np.hypot((X - 64) / 64, (Y - 64) / 64); st = [(0, '#FFD37A'), (.35, '#F2A544'), (.62, '#C4642C'), (.85, '#5E2B22'), (1.3, '#2E1A1C')]
    for ch in range(3): a[..., ch] = np.interp(d, [q[0] for q in st], [rgb(q[1])[ch] for q in st])
    img.paste(Image.fromarray(np.round(a).astype(np.uint8)), (576, 896)); reg['burst'] = [576, 896, 128, 128]
    # 镜子：上亮下深的浅蓝，斜着几道反光
    c = C(128, 128, 'white', 3); c.grad(0, 0, 128, 128, '#D9EDF8', '#8DB8D6')
    for x, w, q in ((-8, 24, '#EFF8FD'), (26, 8, '#EFF8FD'), (78, 16, '#BBD9EA')): c.poly([(x, 128), (x + w, 128), (x + w + 56, 0), (x + 56, 0)], q)
    img.paste(c.out(), (704, 896)); reg['mirror'] = [704, 896, 128, 128]
    return img, reg

# ---------- 木板 ----------
def planks(W, H, row, cols, seam, seed, lens=(300, 620), k=2, grain=7, knots=.12, worn=0, nails=False):
    r = np.random.default_rng(seed); im = Image.new('RGB', (W * k, H * k), rgb(seam)); n = int(round(H / row))
    for j in range(n):
        y0 = j * row; x = float(r.uniform(0, lens[0])); x_end = x + W; first = x
        while x < x_end - 1:
            L = float(r.uniform(*lens)); 
            if x_end - (x + L) < lens[0] * .6: L = x_end - x
            base = rgb(cols[int(r.integers(len(cols)))]); base = mix(base, '#FFFFFF' if r.random() < .5 else '#7A4A3A', float(r.uniform(0, .05)))
            w, h = int(L * k), int(round((y0 + row) * k)) - int(round(y0 * k)); t = Image.new('RGB', (max(2, w), h), base); d = ImageDraw.Draw(t)
            for _ in range(grain):
                yy = r.uniform(.08, .92) * h; a = r.uniform(.01, .06) * h; ph = r.uniform(0, 6); f = r.uniform(.6, 2.2); x0 = r.uniform(-.2, .6) * w; x1 = x0 + r.uniform(.3, .9) * w; q = np.linspace(x0, x1, 24)
                d.line([(float(u), float(yy + a * math.sin(ph + f * i / 24 * 6.28))) for i, u in enumerate(q)], mix(base, '#6B3F35' if r.random() < .75 else '#FFFFFF', float(r.uniform(.05, .12))), max(1, int(k * r.uniform(.5, 1.6))))
            if r.random() < knots:
                kx, ky = r.uniform(.2, .8) * w, r.uniform(.35, .65) * h
                for q, a in ((h * .34, .08), (h * .22, .14), (h * .1, .3)): d.ellipse([kx - q * 2, ky - q, kx + q * 2, ky + q], mix(base, '#6B3F35', a))
            for _ in range(worn):
                if r.random() < .4: sx, sy = r.uniform(0, w), r.uniform(0, h); d.line([(sx, sy), (sx + r.uniform(20, 90), sy + r.uniform(-6, 6))], mix(base, '#FFFFFF', .2), k)
            s = max(1, int(round(k * .8))); d.rectangle([0, 0, w, s - 1], mix(base, '#FFFFFF', .28)); d.rectangle([0, h - s, w, h], rgb(seam)); d.rectangle([w - s, 0, w, h], rgb(seam)); d.rectangle([0, 0, s - 1, h], mix(base, '#FFFFFF', .18))
            if nails:
                for nx in (7 * k, w - 8 * k):
                    for ny in (.28, .72): d.ellipse([nx - k, ny * h - k, nx + k, ny * h + k], mix(base, '#4A2F2A', .55))
            for off in (0, -W):
                px = int((x + off) * k)
                if px < W * k and px + w > 0: im.paste(t, (px, int(round(y0 * k))))
            x += L
    return im.resize((W, H), Image.LANCZOS)

def sheet_trim():
    W = H = 2048; img = Image.new('RGB', (W, H), rgb('cream')); reg = {}; y = 8
    def put(name, im):
        nonlocal y
        h = im.height; a = np.array(im); a = np.concatenate([np.repeat(a[:1], 8, 0), a, np.repeat(a[-1:], 8, 0)]); img.paste(Image.fromarray(a), (0, y - 8)); reg[name] = [0, y, W, h]; y += h + 16
    put('oak', planks(W, 256, 64, ['#EBCB9A', '#E6C08C', '#F0D3A6', '#E2BA86'], '#B98B5C', 11, (420, 900)))
    put('honey', planks(W, 256, 64, ['#D9A268', '#CF955B', '#E0AD74', '#C88C54'], '#94633C', 12, (420, 900)))
    put('walnut', planks(W, 192, 64, ['#8F5F45', '#84563E', '#9A694D', '#7B4F3A'], '#573627', 13, (420, 900)))
    put('whitew', planks(W, 128, 64, ['#F7F2E8', '#F2ECDF', '#FBF7EF'], '#CFC3B2', 14, (700, 1200), grain=3, knots=0))
    def vboards(h, bw, cols, seam, seed):
        r = np.random.default_rng(seed); im = Image.new('RGB', (W * 2, h * 2)); d = ImageDraw.Draw(im); n = W // bw
        for i in range(n):
            b = rgb(cols[int(r.integers(len(cols)))]); x = i * bw * 2; d.rectangle([x, 0, x + bw * 2, h * 2], b)
            for _ in range(5):
                gx = x + r.uniform(.12, .9) * bw * 2; y0 = r.uniform(-.2, .6) * h * 2; d.line([(gx + math.sin(q * .9 + i) * 1.6, y0 + q * h * .16) for q in range(9)], mix(b, '#6B3F35', float(r.uniform(.04, .1))), 2)
            d.rectangle([x, 0, x + 2, h * 2], mix(b, '#FFFFFF', .32)); d.rectangle([x + bw * 2 - 4, 0, x + bw * 2, h * 2], rgb(seam))
        return im.resize((W, h), Image.LANCZOS)
    put('wains', vboards(288, 32, ['#E3BD8B', '#DDB480', '#E9C798', '#D9AE78'], '#AF8054', 15))
    put('slats', vboards(128, 32, ['#C98F5C', '#C08552', '#D39B68'], '#6E4430', 16))
    c = C(W, 192, '#C9D6DF', 1); r = np.random.default_rng(17)
    for j in range(6):
        for i in range(W // 32):
            b = mix('#F6FAFC', '#CFE3F0', float(r.choice([0, 0, .15, .3, .75], p=[.35, .25, .2, .12, .08]))); c.rect(i * 32 + 1, j * 32 + 1, i * 32 + 31, j * 32 + 31, b, r=2); c.rect(i * 32 + 3, j * 32 + 3, i * 32 + 29, j * 32 + 6, lt(b, .8))
    put('tile', c.im)
    c = C(W, 192, '#E9D9BC', 1)
    for j in range(12):
        for i in range(W // 16): c.ell(i * 16 + 8, j * 16 + 8, 3.2, fill='#B79A74'); c.ell(i * 16 + 8, j * 16 + 8.8, 2.4, fill='#8E7458')
    put('perf', c.im)
    a = np.zeros((96, W, 3)); ys = np.linspace(0, 1, 96)
    for ch in range(3): a[:, :, ch] = np.interp(ys, [0, .12, .5, .52, .85, 1], [rgb(q)[ch] for q in ('#F4F8FB', '#DDE6EE', '#CBD6E1', '#BDCAD8', '#CFDAE4', '#AFBDCD')])[:, None]
    xs = np.arange(W); a *= (1 + .018 * np.sin(xs * math.tau / 256) + .012 * np.sin(xs * math.tau * 3 / 512))[None, :, None]; put('steel', Image.fromarray(np.clip(np.round(a), 0, 255).astype(np.uint8)))
    pat = np.interp(np.arange(32), [0, 5, 7, 15, 17, 31], [.80, .84, 1, 1, .9, .80]); a = np.array(rgb('#E8EDF2'), float)[None, None] * np.tile(pat, W // 32)[None, :, None]; put('corr', Image.fromarray(np.broadcast_to(np.round(a), (96, W, 3)).astype(np.uint8).copy()))
    c = C(W, 32, 'yellow', 2)
    for i in range(-1, W // 32 + 1): c.poly([(i * 32, 32), (i * 32 + 16, 32), (i * 32 + 32, 0), (i * 32 + 16, 0)], 'ink')
    put('hazard', c.out()); assert y <= H + 8, y
    return img, reg

def floor_tile():
    c = C(1024, 1024, '#D8CBB6', 2); r = np.random.default_rng(21)
    for j in range(8):
        for i in range(8):
            b = mix('#F6EFE2' if (i + j) % 2 else '#ECE2D0', '#FFFFFF' if r.random() < .5 else '#C9B6A8', float(r.uniform(0, .10))); x, y = i * 128, j * 128
            c.rect(x + 1.5, y + 1.5, x + 126.5, y + 126.5, b, r=3); c.line([(x + 4, y + 3.5), (x + 124, y + 3.5)], lt(b, .7), 1.5); c.line([(x + 3.5, y + 4), (x + 3.5, y + 124)], lt(b, .5), 1.2)
            for _ in range(int(r.integers(2, 5))):  # 水磨石小石子，稀疏一点
                a = float(r.uniform(0, 6.28)); px, py, s = x + r.uniform(14, 114), y + r.uniform(14, 114), r.uniform(1.6, 3.4); c.poly([(px + s * math.cos(a + q) * w, py + s * math.sin(a + q)) for q, w in ((0, 1.3), (1.4, .8), (3, 1.1), (4.6, .9))], mix(b, ['#9CC8EE', '#D8A08A', '#B8A99A', '#8FB79F'][int(r.integers(4))], .45))
    return c.out()
def floor_ai():
    c = C(1024, 1024, '#8FA3BE', 2); r = np.random.default_rng(22)
    for j in range(8):
        for i in range(8):
            b = mix('#C6D3E3' if (i + j) % 2 else '#B9C8DC', '#FFFFFF' if r.random() < .5 else '#7E93B4', float(r.uniform(0, .09))); x, y = i * 128, j * 128
            c.rect(x + 1.2, y + 1.2, x + 126.8, y + 126.8, b, r=1.5)
            for q in range(6): (c.line([(x + 6, y + 12 + q * 20), (x + 122, y + 12 + q * 20)], mix(b, '#FFFFFF', .16), 1.6) if (i + j) % 2 else c.line([(x + 12 + q * 20, y + 6), (x + 12 + q * 20, y + 122)], mix(b, '#FFFFFF', .16), 1.6))
            c.line([(x + 2, y + 2.4), (x + 126, y + 2.4)], lt(b, .45), 1.2)
    return c.out()

# ---------- 窗外 ----------
def sheet_back():
    W, H = 2048, 1024; k = 1; r = np.random.default_rng(31); st = [(0, '#7DBDF0'), (.3, '#A9D7F7'), (.55, '#D8EFFB'), (.7, '#FDF6EA'), (1, '#FFF3E2')]
    a = np.zeros((H, W, 3)); ys = np.linspace(0, 1, H)
    for ch in range(3): a[..., ch] = np.interp(ys, [s[0] for s in st], [rgb(s[1])[ch] for s in st])[:, None]
    im = Image.fromarray(np.round(a).astype(np.uint8)).resize((W * 2, H * 2)); d = ImageDraw.Draw(im)
    def E(x, y, rx, ry, col):
        for o in (0, -W, W): d.ellipse([(x + o - rx) * 2, (y - ry) * 2, (x + o + rx) * 2, (y + ry) * 2], rgb(col))
    def cloud(x, y, s):
        q = [(r.uniform(-1.5, 1.5), r.uniform(-.35, .1), r.uniform(.35, .62)) for _ in range(11)] + [(-.6, -.3, .62), (.2, -.55, .75), (.9, -.25, .55)]
        for dx, dy, z in q: E(x + dx * s, y + dy * s + s * .13, z * s, z * s * .72, '#D9E9F7')
        for dx, dy, z in q: E(x + dx * s, y + dy * s, z * s, z * s * .70, '#FFFFFF')
    for x, y, s in ((210, 300, 78), (640, 190, 58), (1010, 360, 92), (1500, 240, 84), (1840, 400, 60), (420, 460, 44), (1290, 470, 40)): cloud(x, y, s)
    def ridge(y, amp, col, seed, n=5):
        q = np.random.default_rng(seed); ph = q.uniform(0, 6.28, n); xs = np.arange(0, W + 1, 8); yy = y + sum(amp / (i + 1) * np.sin(xs / W * math.tau * (i + 1) + ph[i]) for i in range(n)); d.polygon([(0, H * 2)] + [(float(x) * 2, float(v) * 2) for x, v in zip(xs, yy)] + [(W * 2, H * 2)], rgb(col))
    ridge(612, 30, '#CFE5F0', 1); ridge(650, 22, '#B9DAD8', 2)
    x = 0
    while x < W:  # 远处的楼，只留剪影和一排淡窗
        w, h = float(r.uniform(38, 110)), float(r.uniform(40, 130)); col = ['#E9EDF5', '#DDE6F2', '#F3EDE8', '#E6E4F1'][int(r.integers(4))]
        if r.random() < .72:
            d.rectangle([x * 2, (735 - h) * 2, (x + w) * 2, 780 * 2], rgb(col)); d.rectangle([x * 2, (735 - h) * 2, (x + w * .3) * 2, 780 * 2], mix(col, '#A9B9DC', .22))
            for yy in range(int(735 - h + 10), 735, 14): d.rectangle([(x + w * .36) * 2, yy * 2, (x + w * .92) * 2, (yy + 5) * 2], mix(col, '#8FB6DE', .5))
        x += w * r.uniform(1., 1.5)
    ridge(735, 10, '#A8D3A2', 3)
    def tree(x, y, s, lit, sh, hi):
        d.rectangle([(x - s * .06) * 2, y * 2, (x + s * .06) * 2, (y + s * 1.2) * 2], rgb('#8C6A64')); q = [(r.uniform(-.8, .8), r.uniform(-.7, .35), r.uniform(.32, .5)) for _ in range(20)]
        for dx, dy, z in q: E(x + dx * s, y + dy * s * .8 + s * .16, z * s, z * s * .85, sh)
        for dx, dy, z in q: E(x + dx * s - s * .05, y + dy * s * .8, z * s * .94, z * s * .78, lit)
        for dx, dy, z in q[:9]: E(x + dx * s - s * .12, y + dy * s * .8 - s * .14, z * s * .45, z * s * .32, hi)
    for i in range(15): tree(i * 140 + float(r.uniform(-30, 30)), 745 + float(r.uniform(-14, 10)), float(r.uniform(52, 74)), '#9FD08A', '#7FB98C', '#C3E5A2')
    ridge(815, 6, '#BFE0A0', 4)
    for i in range(9): tree(i * 228 + 60 + float(r.uniform(-34, 34)), 790 + float(r.uniform(-16, 12)), float(r.uniform(92, 122)), '#FBD3E0', '#E9AECB', '#FFEDF3')
    ridge(905, 5, '#CDE8AE', 5); ridge(955, 4, '#DCEFC4', 6)
    for _ in range(240): px, py = float(r.uniform(0, W)), float(r.uniform(880, 1016)); E(px, py, 3.2, 1.6, '#FBD3E0' if r.random() < .75 else '#FFFFFF')
    return im.resize((W, H), Image.LANCZOS), {'all': [0, 0, W, H], 'sky': [0, 30, W, 500]}

# ---------- 镂空 ----------
@it('cut', 'net', 256, 256, 3, mode='RGBA')
def _(c):
    for i in range(-8, 17): c.line([(i * 32, 0), (i * 32 + 256, 256)], '#F4F2EC', 5); c.line([(i * 32, 256), (i * 32 + 256, 0)], '#E4E2E6', 5)
@it('cut', 'wire', 256, 256, 3, mode='RGBA')
def _(c):
    for i in range(9): c.line([(i * 32, 0), (i * 32, 256)], '#C3CEDB', 6); c.line([(0, i * 32), (256, i * 32)], '#E8EEF4', 6)
@it('cut', 'hoop', 256, 160, 3, mode='RGBA')
def _(c):
    for i in range(-6, 14):
        c.line([(i * 25.6, 0), (i * 25.6 + 128, 160)], '#FFFFFF', 5); c.line([(i * 25.6 + 128, 0), (i * 25.6, 160)], '#E3E6F0', 5)
    c.rect(0, 0, 256, 7, '#FFFFFF')
@it('cut', 'mask', 256, 96, 4, mode='RGBA')
def _(c):
    c.rect(0, 0, 256, 96, '#39435B')
    for j in range(6):
        for i in range(16): x, y = 8 + i * 16, 8 + j * 16; c.d.ellipse([(x - 4.4) * 4, (y - 4.4) * 4, (x + 4.4) * 4, (y + 4.4) * 4], (0, 0, 0, 0))
@it('cut', 'mons', 192, 192, 3, mode='RGBA')
def _(c):
    q = []
    for i in range(61):
        a = -math.pi * .5 + (i / 60 * 2 - 1) * math.pi * .93; u = abs(i / 60 * 2 - 1); rr = 88 * (1 - .28 * u ** 3) * (1 - .30 * (max(0, math.sin(u * 19)) ** 6) * (u > .18)); q.append((96 + rr * math.cos(a) * .95, 104 + rr * math.sin(a)))
    c.poly(q + [(96, 150)], 'leafd'); c.poly([(96 + (x - 96) * .93 - 2, 104 + (y - 104) * .93 - 1) for x, y in q] + [(96, 146)], 'leaf')
    c.line([(96, 188), (96, 26)], 'leafl', 4)
    for s in (-1, 1):
        for j in range(4): c.line([(96, 140 - j * 26), (96 + s * (60 - j * 5), 116 - j * 30)], 'leafl', 2.4)
@it('cut', 'fern', 96, 256, 3, mode='RGBA')
def _(c):
    c.line([(48, 254), (48, 10)], 'leafd', 4)
    for j in range(17):
        y = 238 - j * 14; L = 44 * math.sin((j + 3) / 20 * math.pi) + 4
        for s in (-1, 1): c.poly([(48, y), (48 + s * L * .5, y - 13), (48 + s * L, y - 12), (48 + s * L * .55, y - 3)], 'leaf' if s < 0 else 'leafd')
@it('cut', 'sprig', 192, 192, 3, mode='RGBA')
def _(c):
    c.line([(20, 180), (80, 120), (120, 70), (170, 30)], 'umber', 6); c.line([(80, 120), (60, 70)], 'umber', 4); c.line([(120, 70), (160, 90)], 'umber', 4)
    for x, y, s, q in ((60, 62, 24, .2), (92, 104, 22, .9), (126, 62, 26, .4), (164, 92, 22, 1.2), (168, 32, 20, .1), (44, 146, 18, .7), (104, 30, 18, 1.1), (146, 130, 15, .3)): blossom(c, x, y, s, 'sakura' if s > 20 else 'blush', 'rose', q)
def bloom(name, cols, n, heart, L=(46, 35, 23), W=.62):
    """一朵花：外圈到里圈几层花瓣，每瓣描一道深边。"""
    @it('cut', name, 96, 96, 3, mode='RGBA')
    def _(c):
        for k, (l, col) in enumerate(zip(L, cols)):
            for i in range(n):
                a = (i + k * .5) * math.tau / n; u, v = (math.cos(a), math.sin(a)), (-math.sin(a), math.cos(a))
                for q, cc in ((1., dk(col, .16)), (.9, col)): c.poly([(48 + (u[0] * x + v[0] * y) * l * q, 48 + (u[1] * x + v[1] * y) * l * q) for x, y in ((.1, 0), (.42, W * .42), (.78, W * .5), (.97, W * .24), (1, 0), (.97, -W * .24), (.78, -W * .5), (.42, -W * .42))], cc)
        c.ell(48, 48, 9, fill=heart); c.ell(48, 48, 4.5, fill=dk(heart, .14))
bloom('bloom1', ('pink', 'sakura', 'blush'), 7, 'gold'); bloom('bloom2', ('white', 'milk'), 11, 'yellow', (46, 32), .44); bloom('bloom3', ('coral', 'orange', 'amber'), 8, 'claude')
@it('cut', 'ivy', 128, 128, 3, mode='RGBA')
def _(c):
    q = [(64, 122), (40, 104), (12, 100), (24, 74), (14, 44), (42, 46), (64, 8), (86, 46), (114, 44), (104, 74), (116, 100), (88, 104)]; c.poly(q, 'leafd'); c.poly([(64 + (x - 64) * .86, 66 + (y - 66) * .86) for x, y in q], 'leaf')
    for x, y in ((28, 94), (28, 52), (64, 24), (100, 52), (100, 94)): c.line([(64, 104), (x, y)], 'leafl', 3)

def pack(items, W, H, mode='RGB'):
    """按高度排货架；每块四周复制 4 像素边，缩小贴图时不串色。"""
    pad = 4; ims = []
    for name, w, h, k, bg, md, fn in items:
        c = C(w, h, bg, k, md); fn(c); ims.append((name, c.out()))
    ims.sort(key=lambda t: (-t[1].height, -t[1].width, t[0])); sheet = Image.new(mode, (W, H), rgb('fog') if mode == 'RGB' else (0, 0, 0, 0)); reg = {}; G = 4; sky = np.zeros(W // G, int)
    for name, im in ims:  # 天际线排布：每次放到最低的位置
        w, h = im.width + 2 * pad, im.height + 2 * pad; n = math.ceil(w / G); top = np.max(np.lib.stride_tricks.sliding_window_view(sky, n), 1); i = int(np.argmin(top)); y = int(top[i]); assert y + h <= H, (name, '图集放不下', y + h, H)
        a = np.array(im); a = np.pad(a, ((pad, pad), (pad, pad), (0, 0)), 'edge'); sheet.paste(Image.fromarray(a), (i * G, y)); reg[name] = [i * G + pad, y + pad, im.width, im.height]; sky[i:i + n] = y + h
    ytop = int(sky.max())
    print('  图集', W, H, '用到高度', ytop, '块数', len(ims)); return sheet, reg

def solidify(im):
    """透明处填上邻近颜色，避免镂空边缘发黑。"""
    a = np.array(im).astype(np.uint8); al = a[..., 3] > 127; out = a.copy(); cur = al.copy()
    for _ in range(12):
        for ax, sh in ((0, 1), (0, -1), (1, 1), (1, -1)):
            m = np.roll(cur, sh, ax) & ~cur; out[m, :3] = np.roll(out, sh, ax)[m, :3]; cur |= m
    out[~cur, :3] = rgb('leafl'); return Image.fromarray(out)

def main(name, out, uvdir):
    import tex_prints  # noqa: F401  把四间房的印刷品登记进 ITEMS
    ITEMS.update({k: v for k, v in tex_prints.ITEMS.items() if k != 'cut'}); out = Path(out); fn = None
    if name == 'paint': im, reg = sheet_paint()
    elif name == 'trim': im, reg = sheet_trim()
    elif name == 'back': im, reg = sheet_back(); 
    elif name == 'cut': im, reg = pack(ITEMS['cut'], 1024, 512, 'RGBA'); im = solidify(im)
    elif name == 'floor_tile': im, reg = floor_tile(), {}
    elif name == 'floor_oak': im, reg = planks(1024, 1024, 32, ['#E9C48F', '#E3BA83', '#EECD9C', '#DFB37A'], '#B7874F', 23, (260, 560)), {}
    elif name == 'floor_gym': im, reg = planks(1024, 1024, 16, ['#EDBE7E', '#E8B673', '#F1C78B', '#E4AE69'], '#C98F52', 24, (240, 560), grain=3, knots=.02), {}
    elif name == 'floor_music': im, reg = planks(1024, 1024, 1024 / 28, ['#C08656', '#B57B4C', '#CA9262', '#AA7146'], '#6B4230', 25, (320, 700), grain=9, knots=.2, worn=3, nails=True), {}
    elif name == 'floor_ai': im, reg = floor_ai(), {}
    elif name == 'signs': im, reg = pack(ITEMS['signs'], 2048, 1024)
    else: im, reg = pack(ITEMS[name], 2048, 1024)
    out.mkdir(parents=True, exist_ok=True); im.save(out / f'{name}.png', optimize=True); W, H = im.size
    uv = {k: [(x + .75) / W, 1 - (y + h - .75) / H, (x + w - .75) / W, 1 - (y + .75) / H] for k, (x, y, w, h) in reg.items()}
    uvdir = Path(uvdir); uvdir.mkdir(parents=True, exist_ok=True); (uvdir / f'{name}.json').write_text(json.dumps(uv, sort_keys=True))

SHEETS = ['paint', 'trim', 'back', 'cut', 'floor_tile', 'floor_oak', 'floor_gym', 'floor_music', 'floor_ai', 'signs', 'prt_canteen', 'prt_gym', 'prt_music', 'prt_ai']
if __name__ == '__main__': main(*sys.argv[1:4])
