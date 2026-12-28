"""画图集：调色板渐变格、手绘材质块、印刷品。全部用 PIL 现画，不用外部图片。

三张用途不同的页：paint（调色板和材质块）、print*（印刷品）、glow（自发光）、cut（带透明的镂空图案）。
区域用 @art 登记，装箱后把 (页, 像素矩形) 记进 atlas.json。
"""
import colorsys
import json
import math
from pathlib import Path
import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFont, ImageFilter

import kit

SS = 2
PAD = 8
FD = '/usr/share/fonts/opentype/noto/'
FONT = dict(sb=(FD + 'NotoSansCJK-Bold.ttc', 2), sr=(FD + 'NotoSansCJK-Regular.ttc', 2),
            eb=(FD + 'NotoSerifCJK-Bold.ttc', 2), er=(FD + 'NotoSerifCJK-Regular.ttc', 2),
            mb=(FD + 'NotoSansCJK-Bold.ttc', 7))
_fc = {}

NAVY, SKY, SAKURA, GREEN = '#2C3155', '#9CC8EE', '#F6C6D6', '#3FBF7F'


def font(k, size):
    size = max(int(round(size)), 4)
    if (k, size) not in _fc:
        p, i = FONT[k]
        _fc[k, size] = ImageFont.truetype(p, size, index=i)
    return _fc[k, size]


def rgb(h):
    if not isinstance(h, str):
        return tuple(h)
    h = h.lstrip('#')
    return tuple(int(h[i:i + 2], 16) for i in range(0, len(h), 2))


def hexs(c):
    return '#%02X%02X%02X' % tuple(int(round(max(0, min(255, x)))) for x in c[:3])


def mix(a, b, t):
    a, b = rgb(a), rgb(b)
    return hexs([a[i] * (1 - t) + b[i] * t for i in range(3)])


def shift(c, dh=0, ds=0, dv=0):
    r, g, b = [x / 255 for x in rgb(c)]
    h, s, v = colorsys.rgb_to_hsv(r, g, b)
    r, g, b = colorsys.hsv_to_rgb((h + dh) % 1, max(0, min(1, s + ds)), max(0, min(1, v + dv)))
    return hexs([r * 255, g * 255, b * 255])


# ---------------------------------------------------------------- 画布

class Cv:
    """区域画布，坐标是区域像素，左上角为原点。"""

    def __init__(s, w, h, bg='#FFFFFF', mode='RGB'):
        s.w, s.h, s.k = w, h, SS
        s.im = Image.new(mode, (w * SS, h * SS), rgb(bg) if mode == 'RGB' else (*rgb(bg)[:3], 0))
        s.d = ImageDraw.Draw(s.im)

    def P(s, pts):
        return [(float(x) * s.k, float(y) * s.k) for x, y in pts]

    def col(s, c, a=None):
        if c is None:
            return None
        c = rgb(c)
        if s.im.mode == 'RGBA' and len(c) == 3:
            c = (*c, 255 if a is None else a)
        return tuple(int(x) for x in c)

    def rect(s, x0, y0, x1, y1, fill=None, line=None, w=1, r=0):
        b = [x0 * s.k, y0 * s.k, x1 * s.k - 1, y1 * s.k - 1]
        kw = dict(fill=s.col(fill), outline=s.col(line), width=max(1, int(round(w * s.k))) if line else 0)
        if r:
            s.d.rounded_rectangle(b, r * s.k, **kw)
        else:
            s.d.rectangle(b, **kw)
        return s

    def ell(s, x, y, rx, ry=None, fill=None, line=None, w=1):
        ry = rx if ry is None else ry
        s.d.ellipse([(x - rx) * s.k, (y - ry) * s.k, (x + rx) * s.k, (y + ry) * s.k], fill=s.col(fill), outline=s.col(line),
                    width=max(1, int(round(w * s.k))) if line else 0)
        return s

    def poly(s, pts, fill=None, line=None, w=1):
        q = s.P(pts)
        if fill:
            s.d.polygon(q, fill=s.col(fill))
        if line:
            s.line(list(pts) + [pts[0]], line, w)
        return s

    def line(s, pts, c, w=1, cap=True):
        q = s.P(pts)
        W = max(1, int(round(w * s.k)))
        s.d.line(q, fill=s.col(c), width=W, joint='curve')
        if cap and W > 2:
            r = W / 2
            for x, y in (q[0], q[-1]):
                s.d.ellipse([x - r, y - r, x + r, y + r], fill=s.col(c))
        return s

    def curve(s, pts, c, w=1, n=8):
        return s.line([tuple(p) for p in kit.catmull(pts, n, False)], c, w)

    def brush(s, pts, c, w0, w1=None, n=8, tip=.12):
        """有粗细变化的一笔：中间粗两头尖。"""
        P = kit.catmull(pts, n, False)
        w1 = w0 if w1 is None else w1
        t = np.linspace(0, 1, len(P))
        W = (w0 + (w1 - w0) * t) * np.clip(np.minimum(t, 1 - t) / tip, .08, 1) ** .6 / 2
        T = kit.unit(np.gradient(P, axis=0))
        N = np.stack([-T[:, 1], T[:, 0]], 1)
        return s.poly(np.vstack([P + N * W[:, None], (P - N * W[:, None])[::-1]]), c)

    def blob(s, pts, fill=None, line=None, w=1, n=8):
        P = [tuple(p) for p in kit.catmull(pts, n, True)]
        return s.poly(P, fill, line, w)

    def text(s, x, y, t, size, c='#23233B', f='sb', a='mm', stroke=0, sc=None, rot=0, sp=0, sx=1):
        fo = font(f, size * s.k)
        if rot or sx != 1 or sp:
            wid = sum(fo.getlength(ch) + sp * s.k for ch in t) - sp * s.k
            pad = int(size * s.k)
            im = Image.new('RGBA', (int(wid) + pad * 2, int(size * s.k * 1.6) + pad * 2), (*rgb(c)[:3], 0))
            d = ImageDraw.Draw(im)
            cx = pad
            for ch in t:
                d.text((cx, im.height / 2), ch, font=fo, fill=(*rgb(c)[:3], 255), anchor='lm', stroke_width=int(stroke * s.k), stroke_fill=(*rgb(sc or c)[:3], 255))
                cx += fo.getlength(ch) + sp * s.k
            if sx != 1:
                im = im.resize((max(1, int(im.width * sx)), im.height), Image.LANCZOS)
            off = dict(l=im.width / 2 - pad * sx, m=0, r=-im.width / 2 + pad * sx)[a[0]]
            if rot:
                im = im.rotate(rot, Image.BICUBIC, expand=True)
                off, oy = off * math.cos(math.radians(rot)), -off * math.sin(math.radians(rot))
            else:
                oy = 0
            s.im.paste(im, (int(x * s.k + off - im.width / 2), int(y * s.k + oy - im.height / 2)), im)
            s.d = ImageDraw.Draw(s.im)
        else:
            s.d.text((x * s.k, y * s.k), t, font=fo, fill=s.col(c), anchor=a, stroke_width=int(round(stroke * s.k)), stroke_fill=s.col(sc or c))
        return s

    def vtext(s, x, y, t, size, c='#23233B', f='eb', gap=1.12):
        """竖排，(x,y) 是第一个字的中心。"""
        for i, ch in enumerate(t):
            s.text(x, y + i * size * gap, ch, size, c, f)
        return s

    def hand(s, x, y, t, size, c='#3A3A5C', seed=1, sp=.02, rot=0, f='sr', stroke=.6):
        """手写感：逐字抖动。"""
        r = np.random.default_rng(seed)
        fo = font(f, size)
        cx = x
        for ch in t:
            s.text(cx + fo.getlength(ch) / 2, y + r.uniform(-.05, .05) * size + (cx - x) * math.tan(math.radians(-rot)), ch, size * r.uniform(.93, 1.06), c, f, rot=rot + r.uniform(-5, 5), stroke=stroke)
            cx += fo.getlength(ch) + sp * size
        return s

    def grad(s, x0, y0, x1, y1, stops, horiz=False):
        """矩形渐变。stops 是颜色列表或 (位置, 颜色)。"""
        st = [(i / (len(stops) - 1), q) if isinstance(q, str) else q for i, q in enumerate(stops)]
        w, h = int((x1 - x0) * s.k), int((y1 - y0) * s.k)
        n = w if horiz else h
        t = np.linspace(0, 1, n)
        pos = [q[0] for q in st]
        C = np.array([rgb(q[1])[:3] for q in st], float)
        g = np.stack([np.interp(t, pos, C[:, i]) for i in range(3)], -1)
        A = np.broadcast_to(g[None] if horiz else g[:, None], (h, w, 3))
        s.im.paste(Image.fromarray(np.uint8(np.round(A))), (int(x0 * s.k), int(y0 * s.k)))
        s.d = ImageDraw.Draw(s.im)
        return s

    def glaze(s, fn, a=.5, blur=0, clip=None):
        """在一层上画再按透明度盖上去。clip 是裁剪多边形。"""
        L = Cv(s.w, s.h, '#000000', 'RGBA')
        fn(L)
        im = L.im
        if blur:        # 预乘再模糊，免得边缘发黑
            box = im.getbbox()
            if box is None:
                return s
            m = int(blur * s.k * 3) + 2
            box = (max(0, box[0] - m), max(0, box[1] - m), min(im.width, box[2] + m), min(im.height, box[3] + m))
            q = im.crop(box).convert('RGBa').filter(ImageFilter.GaussianBlur(blur * s.k)).convert('RGBA')
            im = Image.new('RGBA', im.size, (0, 0, 0, 0))
            im.paste(q, box[:2])
        box = im.getbbox()
        if box is None:
            return s
        im = im.crop(box)
        al = im.getchannel('A').point(lambda v: int(v * a + .5))
        if clip is not None:
            m = Image.new('L', s.im.size, 0)
            ImageDraw.Draw(m).polygon(s.P(clip), fill=255)
            al = ImageChops.multiply(al, m.crop(box))
        if s.im.mode == 'RGBA':
            im.putalpha(al)
            s.im.alpha_composite(im, box[:2])
        else:
            s.im.paste(im.convert('RGB'), box[:2], al)
        s.d = ImageDraw.Draw(s.im)
        return s

    def noise(s, amp=.03, scale=24, seed=1, sx=1, sy=1):
        """低频明暗起伏，像水彩的浓淡。"""
        W, H = s.im.size
        q = fnoise(W, H, scale * s.k, seed, sx, sy)
        A = np.asarray(s.im).astype(float)
        A[..., :3] = np.clip(A[..., :3] * (1 + amp * q[..., None]), 0, 255)
        s.im = Image.fromarray(np.uint8(np.round(A)), s.im.mode)
        s.d = ImageDraw.Draw(s.im)
        return s

    def edge(s, c, w, a=.5):
        """四周往里的柔和压边。"""
        return s.glaze(lambda L: L.rect(0, 0, L.w, L.h, line=c, w=w), a, blur=w * .5)

    def whale(s, x, y, r, body='#4C6FB8', belly='#EAF3FF', eye='#1F2748', flip=False, line=None, w=2, spout=None):
        P = kit.whale2d(1, 6, flip) * r
        P = [(x + a, y - b) for a, b in P]
        s.poly(P, body)
        k = -1 if flip else 1
        B = [(-.60, -.06), (-.56, -.19), (-.42, -.30), (-.2, -.335), (.02, -.30), (.2, -.23), (.0, -.21), (-.2, -.19), (-.42, -.13)]
        m = Image.new('L', s.im.size, 0)
        ImageDraw.Draw(m).polygon(s.P(P), fill=255)
        m2 = Image.new('L', s.im.size, 0)
        ImageDraw.Draw(m2).polygon(s.P([(x + a * k * r, y - b * r) for a, b in kit.catmull(B, 6)]), fill=255)
        mm = Image.fromarray(np.minimum(np.asarray(m), np.asarray(m2)))
        s.im.paste(Image.new(s.im.mode, s.im.size, s.col(belly)), (0, 0), mm)
        s.d = ImageDraw.Draw(s.im)
        s.ell(x - .40 * k * r, y + .02 * r, .026 * r, .034 * r, eye)
        s.blob([(x + a * k * r, y - b * r) for a, b in ((-.18, -.18), (-.08, -.17), (.02, -.30), (-.02, -.36), (-.14, -.29))], shift(body, ds=.05, dv=-.08))
        if line:
            s.poly(P, None, line, w)
        if spout:
            hx = x - .34 * k * r
            for q in (-1, 1):
                s.curve([(hx, y - .22 * r), (hx + q * .02 * r, y - .36 * r), (hx + q * .12 * r, y - .42 * r), (hx + q * .17 * r, y - .35 * r)], spout, .03 * r)
        return s

    def sakura(s, x, y, r, c=SAKURA, core='#E98FB0', rot=0, line=None):
        P = kit.sakura2d(r) @ kit.rotm('z', rot)[:2, :2].T
        s.poly([(x + a, y - b) for a, b in P], c, line, r * .06)
        s.ell(x, y, r * .15, None, core)
        for i in range(5):
            t = math.radians(90 + 72 * i + rot)
            s.line([(x + .18 * r * math.cos(t), y - .18 * r * math.sin(t)), (x + .46 * r * math.cos(t), y - .46 * r * math.sin(t))], core, r * .05)
            s.ell(x + .48 * r * math.cos(t), y - .48 * r * math.sin(t), r * .045, None, core)
        return s

    def petals(s, n, c, r0, r1, seed, box=None):
        q = np.random.default_rng(seed)
        x0, y0, x1, y1 = box or (0, 0, s.w, s.h)
        for _ in range(n):
            x, y, r, t = q.uniform(x0, x1), q.uniform(y0, y1), q.uniform(r0, r1), q.uniform(0, 360)
            P = np.array([(0, -1), (.5, -.35), (.52, .35), (.16, .95), (0, .72), (-.16, .95), (-.52, .35), (-.5, -.35)]) * r
            P = P @ kit.rotm('z', t)[:2, :2].T
            s.blob([(x + a, y + b) for a, b in P], c, n=4)
        return s

    def barcode(s, x0, y0, x1, y1, c='#23233B', seed=3):
        q = np.random.default_rng(seed)
        x = x0
        while x < x1:
            w = q.choice([1, 1, 2, 3]) * (x1 - x0) / 90
            if x + w <= x1:
                s.rect(x, y0, x + w, y1, c)
            x += w + q.choice([1, 1, 2]) * (x1 - x0) / 90
        return s

    def cloud(s, x, y, r, c='#FFFFFF'):
        for dx, dy, q in ((-1.1, .1, .5), (-.5, -.25, .75), (.2, -.35, .85), (.85, 0, .6), (1.3, .2, .38)):
            s.ell(x + dx * r, y + dy * r, q * r, q * r * .82, c)
        s.rect(x - 1.5 * r, y + .15 * r, x + 1.6 * r, y + .52 * r, c, r=.18 * r)
        return s

    def skyline(s, y, c, seed, h0, h1, w0=14, w1=34, win=None, x0=0, x1=None):
        q = np.random.default_rng(seed)
        x = x0
        while x < (x1 or s.w):
            w, h = q.uniform(w0, w1), q.uniform(h0, h1)
            s.rect(x, y - h, x + w + 1, y + 2, c)
            if q.random() < .3:
                s.rect(x + w * .3, y - h - 6, x + w * .6, y - h, c)
            if win:
                for i in np.arange(x + 4, x + w - 4, 6):
                    for j in np.arange(y - h + 6, y - 5, 8):
                        if q.random() < .45:
                            s.rect(i, j, i + 3, j + 4, win)
            x += w
        return s

    def crest(s, x, y, r, c=NAVY, bg='#FFFFFF'):
        """潜川学园校徽：圆环里一条鲸尾和三道水波。"""
        s.ell(x, y, r, None, c)
        s.ell(x, y, r * .86, None, bg)
        s.ell(x, y, r * .78, None, c)
        T = [(0, .30), (-.07, .05), (-.16, -.12), (-.42, -.22), (-.56, -.42), (-.34, -.42), (-.12, -.34), (0, -.22),
             (.12, -.34), (.34, -.42), (.56, -.42), (.42, -.22), (.16, -.12), (.07, .05)]
        s.blob([(x + a * r, y + b * r) for a, b in T], bg)
        for i, z in enumerate((.24, .40, .55)):
            hw = (.60, .52, .36)[i]
            q = np.linspace(-hw, hw, 25)
            s.line([(x + a * r, y + (z + .045 * math.sin(a * 16 + i)) * r) for a in q], bg, r * .065)
        return s

    def out(s):
        A = s.im.resize((s.w, s.h), Image.LANCZOS)
        return np.asarray(A).copy()


def fnoise(W, H, scale, seed, sx=1, sy=1):
    q = np.random.default_rng(seed)
    nx, ny = max(2, int(W / scale / sx) + 2), max(2, int(H / scale / sy) + 2)
    a = Image.fromarray(q.normal(0, 1, (ny, nx)).astype(np.float32), 'F').resize((W, H), Image.BICUBIC)
    b = Image.fromarray(q.normal(0, 1, (ny * 2, nx * 2)).astype(np.float32), 'F').resize((W, H), Image.BICUBIC)
    return np.asarray(a) * .7 + np.asarray(b) * .3


# ---------------------------------------------------------------- 调色板

# 名字: (颜色, 材质族)。族决定背光面往哪个色相偏。
PAL = dict(
    white=('#FAFAFE', 'N'), cream=('#FFF3DC', 'N'), paper=('#F8F2E7', 'N'), ivory=('#F0E2C8', 'N'), pearl=('#E4E8F6', 'N'),
    grey1=('#CDD3E3', 'N'), grey2=('#9FA7C0', 'N'), grey3=('#6E7694', 'N'), dust=('#C9C2D6', 'N'),
    navy=('#343B68', 'D'), navy2=('#46508A', 'D'), ink=('#282A45', 'D'), black=('#33344A', 'D'), rubber=('#3D4058', 'D'), plum=('#4A3D66', 'D'),
    slate=('#565E82', 'D'),
    red=('#E8484F', 'R'), crimson=('#C2304A', 'R'), vermil=('#F2603C', 'R'), coral=('#FF7F70', 'R'), brick=('#BC4F45', 'R'), rose=('#E8547C', 'R'),
    sakura=('#F9C4D5', 'P'), pink=('#F79CBA', 'P'), blush=('#FFE1EA', 'P'), lilac=('#CDBDF4', 'P'), violet=('#9A84E0', 'P'), skin=('#FFDCC8', 'P'), fish=('#F8C6AC', 'P'),
    sky=('#9CCBF1', 'B'), blue=('#4F8DFA', 'B'), azure=('#5CB8F2', 'B'), cobalt=('#3A64CC', 'B'), ice=('#D8EEFC', 'B'), denim=('#5C7ABF', 'B'),
    mint=('#AEE8CB', 'G'), green=('#3FBF7F', 'G'), leaf=('#74C454', 'G'), forest=('#2F9163', 'G'), olive=('#93AC52', 'G'), lime=('#BDE263', 'G'),
    teal=('#3FB9C2', 'G'), moss=('#86B35A', 'G'),
    yellow=('#FFD54F', 'W'), butter=('#FFE99E', 'W'), orange=('#FFA24A', 'W'), amber=('#F2A93C', 'W'), caramel=('#CF9155', 'W'),
    brown=('#93603F', 'W'), chestnut=('#70442F', 'W'), tan=('#E3C08F', 'W'), sand=('#F2DCB4', 'W'), kraft=('#DCB687', 'W'), wood=('#E8C08A', 'W'),
    cork=('#E2B27C', 'W'), crust=('#D98F45', 'W'),
    steel=('#CDD6EA', 'M'), iron=('#97A1BF', 'M'), darksteel=('#666F92', 'M'),
    gold=('#FFCE5A', 'A'), brass=('#E6B255', 'A'), oldbrass=('#C4984F', 'A'), copper=('#E8946A', 'A'),
)
GLOW = dict(g_green='#8CFFB8', g_blue='#8CD8FF', g_gold='#FFE27E', g_pink='#FFBAD4', g_warm='#FFD595', g_white='#FFFFFF', g_red='#FF7373',
            g_cyan='#86F7EA', g_deep='#3FBF7F')
FAMILY = dict(
    N=('M_Qi_Paper', '#B9B0DC'), W=('M_Qi_Warm', '#D59A9E'), R=('M_Qi_Red', '#C080AE'), P=('M_Qi_Pink', '#D2AEE0'),
    B=('M_Qi_Blue', '#A2ACE8'), G=('M_Qi_Green', '#86A6CC'), D=('M_Qi_Dark', '#9088CC'), M=('M_Qi_Steel', '#969CCC'), A=('M_Qi_Gold', '#DCB0B0'))
METAL = 'MA'


def ramp(base, fam, gloss):
    """渐变条：0 深 … 1 亮。返回 (位置, 颜色)。"""
    warm = fam in 'WRA'
    if fam in METAL:
        d, e = (-.022, .76) if fam == 'A' else (0, 1)
        return [(0, shift(base, d * 1.3, .20 * e, -.42 * e)), (.13, shift(base, d, .16 * e, -.27 * e)), (.24, shift(base, d * 1.2, .16 * e, -.33 * e)), (.31, shift(base, d * .5, .08 * e, -.12 * e)),
                (.45, base), (.60, shift(base, .006, -.05, .03)), (.72, shift(base, .010, -.30, .11)), (.84, shift(base, .010, -.16, .07)), (1, shift(base, .004, -.03, .03))]
    dh = -.028 if warm else (.022 if fam in 'PG' else .012)
    k = 1.35 if gloss else 1
    return [(0, shift(base, dh * 1.6, .13 * k, -.23 * k)), (.28, shift(base, dh * .6, .05 * k, -.075 * k)), (.55, base), (.74, shift(base, -dh * .3, -.035, .035)),
            (1, shift(base, -dh * .5, -.17 if not gloss else -.24, .12))]


REG = {}      # 名字 -> dict(w,h,fn,page,fx)


def art(name, w, h, page='print', gloss=0., metal=0.):
    def deco(fn):
        REG[name] = dict(w=w, h=h, fn=fn, page=page, fx=(gloss, metal))
        return fn
    return deco


def cells():
    """[(名字, 颜色, 族, 光泽, 金属)]，带 ! 的是亮面版本。"""
    L = []
    for n, (c, f) in PAL.items():
        L.append((n, c, f, .12, 1. if f in METAL else 0.))
        if f not in METAL:
            L.append((n + '!', c, f, 1., 0.))
    return L


CW, CH, CN = 32, 64, 32      # 调色板格子大小、每行个数


@art('_palette', CW * CN, CH * 4, 'paint')
def _(c):
    k = c.k
    A = np.zeros((c.h * k, c.w * k, 3))
    for i, (n, col, f, g, m) in enumerate(cells()):
        st = ramp(col, f, g > .5)
        t = (np.arange(CH * k) + .5) / (CH * k)
        t = np.clip((1 - t - .09) / .82, 0, 1)
        q = np.stack([np.interp(t, [a for a, _ in st], [rgb(b)[j] for _, b in st]) for j in range(3)], -1)
        x, y = i % CN * CW * k, i // CN * CH * k
        A[y:y + CH * k, x:x + CW * k] = q[:, None]
    c.im = Image.fromarray(np.uint8(np.clip(np.round(A), 0, 255)))


@art('_glows', CW * 16, CH, 'glow')
def _(c):
    k = c.k
    A = np.zeros((c.h * k, c.w * k, 3))
    for i, (n, col) in enumerate(GLOW.items()):
        t = (np.arange(CH * k) + .5) / (CH * k)
        t = np.clip((1 - t - .09) / .82, 0, 1)
        st = [(0, shift(col, .02, .22, -.10)), (.5, col), (1, mix(col, '#FFFFFF', .72))]
        A[:, i * CW * k:(i + 1) * CW * k] = np.stack([np.interp(t, [a for a, _ in st], [rgb(b)[j] for _, b in st]) for j in range(3)], -1)[:, None]
    c.im = Image.fromarray(np.uint8(np.clip(np.round(A), 0, 255)))


# ---------------------------------------------------------------- 手绘材质块

def grain(c, base, dark, light, seed, n=26):
    q = np.random.default_rng(seed)
    c.rect(0, 0, c.w, c.h, base)
    c.noise(.045, 60, seed, 4, .5)
    for i in range(n):
        y = (i + q.uniform(.2, .8)) * c.h / n
        a = q.uniform(2, 7)
        ph = q.uniform(0, 6)
        x = np.linspace(-10, c.w + 10, 14)
        P = [(xx, y + a * math.sin(xx / c.w * 5 + ph)) for xx in x]
        c.glaze(lambda L: L.line(P, dark if q.random() < .7 else light, q.uniform(.8, 2.6), cap=False), q.uniform(.25, .6))
    return c


@art('wood', 512, 256, 'paint')
def _(c):
    grain(c, '#EBC793', '#CF9E65', '#F7DDB2', 3)


@art('woodd', 512, 256, 'paint', gloss=.35)
def _(c):
    grain(c, '#8E5B3E', '#6E412D', '#A97450', 5)


@art('woodo', 256, 256, 'paint')
def _(c):       # 原木断面
    c.rect(0, 0, 256, 256, '#F0D3A4')
    for i, r in enumerate(range(118, 4, -13)):
        c.ell(128 + i, 128 - i, r, r * .97, None, '#D9AE76' if i % 2 else '#E3BE88', 3)


@art('card', 512, 512, 'paint')
def _(c):
    c.rect(0, 0, 512, 512, '#DDB88A').noise(.03, 90, 4)
    for x in range(0, 512, 16):
        c.glaze(lambda L: L.rect(x, 0, x + 5, 512, '#C99E6C'), .16)
        c.glaze(lambda L: L.rect(x + 8, 0, x + 10, 512, '#EFD2A8'), .25)
    c.edge('#B98C5C', 10, .55)


@art('cardin', 256, 256, 'paint')
def _(c):
    c.rect(0, 0, 256, 256, '#EBCDA4').noise(.03, 60, 5)
    for y in range(0, 256, 14):
        c.glaze(lambda L: L.rect(0, y, 256, y + 4, '#CFA777'), .3)
    c.edge('#B98C5C', 8, .4)


@art('flute', 256, 32, 'paint')
def _(c):       # 瓦楞纸断口
    c.rect(0, 0, 256, 32, '#C1925F')
    c.rect(0, 0, 256, 6, '#EBCDA4').rect(0, 26, 256, 32, '#EBCDA4')
    P = [(x, 16 + 9 * math.sin(x / 256 * 2 * math.pi * 16)) for x in range(0, 257, 1)]
    c.line(P, '#EBCDA4', 4)


@art('leather', 512, 512, 'paint', gloss=.3)
def _(c):
    c.rect(0, 0, 512, 512, '#9A6242').noise(.06, 50, 7)
    q = np.random.default_rng(8)
    for _ in range(90):
        x, y, t = q.uniform(0, 512), q.uniform(0, 512), q.uniform(0, 3.1)
        L_ = q.uniform(10, 34)
        P = [(x, y), (x + L_ * .5 * math.cos(t) + q.uniform(-4, 4), y + L_ * .5 * math.sin(t) + q.uniform(-4, 4)), (x + L_ * math.cos(t), y + L_ * math.sin(t))]
        c.glaze(lambda L: L.curve(P, '#7C4A33' if q.random() < .6 else '#B57C56', 1.4), .35)
    c.edge('#6E3F2C', 16, .6)


@art('pebble', 256, 256, 'paint', gloss=.2)
def _(c):       # 相机蒙皮
    c.rect(0, 0, 256, 256, '#7A4C3C')
    q = np.random.default_rng(9)
    for y in range(-4, 262, 9):
        for x in range(-4, 262, 9):
            a, b = x + (y // 9 % 2) * 4.5 + q.uniform(-1.3, 1.3), y + q.uniform(-1.3, 1.3)
            c.ell(a, b, 3.7, 3.3, '#8F5D49').ell(a - .8, b - .9, 1.8, 1.4, '#A8735B')


@art('linen', 256, 256, 'paint')
def _(c):
    c.rect(0, 0, 256, 256, '#F5EBDA')
    for i in range(0, 256, 8):
        c.glaze(lambda L: L.rect(i, 0, i + 3, 256, '#DCCBB2').rect(0, i, 256, i + 3, '#DCCBB2'), .35)
    c.noise(.02, 40, 3)


@art('rice', 256, 256, 'paint', gloss=.3)
def _(c):
    c.rect(0, 0, 256, 256, '#EDE9F2')
    q = np.random.default_rng(12)
    for _ in range(620):
        x, y, t = q.uniform(0, 256), q.uniform(0, 256), q.uniform(0, 3.14)
        u = np.array([math.cos(t), math.sin(t)])
        a, b = np.array([x, y]) - u * 4.5, np.array([x, y]) + u * 4.5
        c.line([a + 1, b + 1], '#CFC8DE', 7).line([a, b], '#FFFFFF' if q.random() < .75 else '#FBF6EE', 6.4)


@art('egg', 128, 128, 'paint')
def _(c):       # 玉子烧断面
    c.rect(0, 0, 128, 128, '#FFD75E').rect(0, 0, 128, 128, None, '#E9A83C', 7, r=18)
    P = [(64 + r * 1.0 * math.cos(t), 64 + r * .95 * math.sin(t)) for t, r in zip(np.linspace(0, 11, 70), np.linspace(4, 46, 70))]
    c.line(P, '#F2B545', 6).line([(x - 2, y - 2) for x, y in P], '#FFEFA6', 2.5)


@art('salmon', 256, 128, 'paint', gloss=.4)
def _(c):
    c.rect(0, 0, 256, 128, '#FF9A72').noise(.04, 40, 2)
    for i in range(-1, 9):
        x = i * 34
        c.curve([(x, 128), (x + 22, 80), (x + 16, 40), (x + 34, 0)], '#FFD9C2', 6)


@art('tunaf', 256, 128, 'paint', gloss=.5)
def _(c):       # 金枪鱼块的肌理
    c.grad(0, 0, 256, 128, ['#FBD3BE', '#EFB79C'])
    for i in range(9):
        x = -30 + i * 36
        c.brush([(x, -8), (x + 22, 34), (x + 24, 88), (x + 4, 136)], '#DD9A80', 5, 3, 6).brush([(x + 12, -8), (x + 33, 34), (x + 35, 88), (x + 16, 136)], '#FFE6D8', 9, 5, 6)


@art('tuna', 256, 256, 'paint', gloss=.6)
def _(c):       # 罐头里的鱼肉
    c.rect(0, 0, 256, 256, '#E8A98C')
    q = np.random.default_rng(21)
    for _ in range(46):
        a, r = q.uniform(0, 6.28), q.uniform(0, 104)
        x, y = 128 + r * math.cos(a), 128 + r * math.sin(a)
        t, L_, w = q.uniform(0, 3.14), q.uniform(16, 30), q.uniform(8, 13)
        P = [(x + L_ * math.cos(t + k) * (1 if j % 2 == 0 else .8), y + w * 1.6 * math.sin(t + k)) for j, k in enumerate(np.arange(0, 6.28, 1.05))]
        c.blob([(p + 2, r_ + 3) for p, r_ in P], '#C77E68').blob(P, q.choice(['#F7C7AC', '#F3B798', '#FAD5BE']))
        c.line([(x - 9, y - 3), (x + 9, y + 2)], '#DE9A7E', 1.8)
    c.glaze(lambda L: L.ell(96, 80, 34, 14, '#FFFFFF'), .35, 6)


@art('velvet', 256, 256, 'paint', gloss=.25)
def _(c):
    c.rect(0, 0, 256, 256, '#7A2F56')
    for i in range(-256, 513, 64):
        c.glaze(lambda L: L.line([(i, 0), (i + 256, 256)], '#4E1C40', 7).line([(i, 256), (i + 256, 0)], '#4E1C40', 7), .7, 1.5)
        c.glaze(lambda L: L.line([(i + 6, 0), (i + 262, 256)], '#B0527E', 4).line([(i + 6, 256), (i + 262, 0)], '#B0527E', 4), .55, 1.5)
    for y in range(0, 257, 32):
        for x in range((y // 32 % 2) * 32, 257, 64):
            c.ell(x, y, 6.5, None, '#4E1C40').ell(x - 1, y - 1.5, 4.4, None, '#D9A24A').ell(x - 2, y - 2.6, 1.6, None, '#FFE9A8')


@art('bubble', 256, 256, 'paint', gloss=.9)
def _(c):       # 气泡膜
    c.rect(0, 0, 256, 256, '#BFE0F4')
    for y in range(0, 270, 28):
        for x in range(0, 290, 32):
            a = x - (y // 28 % 2) * 16
            c.ell(a + 1.5, y + 2, 13.5, 12.5, '#8FBFE2').ell(a, y, 13, 12, '#D8EFFB').ell(a - 1, y - 1, 10, 9, '#EAF7FE').ell(a - 4.5, y - 5, 3.6, 2.6, '#FFFFFF')


@art('shred', 256, 256, 'paint')
def _(c):       # 填充碎纸
    c.rect(0, 0, 256, 256, '#C99A63')
    q = np.random.default_rng(31)
    for i in range(300):
        x, y, t = q.uniform(-20, 276), q.uniform(-20, 276), q.uniform(0, 6.28)
        L_ = q.uniform(26, 60)
        P = [(x, y), (x + L_ * .5 * math.cos(t) + q.uniform(-9, 9), y + L_ * .5 * math.sin(t) + q.uniform(-9, 9)), (x + L_ * math.cos(t), y + L_ * math.sin(t))]
        col = q.choice(['#F2D9AE', '#E9C791', '#FBEBCB', '#DDB27A', '#F6C6D6', '#D8ECFB'], p=[.26, .24, .2, .2, .05, .05])
        c.curve([(a + 1.5, b + 2.5) for a, b in P], '#A87A48', 6).curve(P, col, 5.4)


def _foam(c, lit):
    c.rect(0, 0, 256, 256, '#3F4880')
    for y in range(0, 256, 32):
        t = (y / 224) ** 1.7 * lit
        q = lambda a: mix(a, '#8CF4EA', t)
        for x in range(0, 256, 32):
            c.rect(x + 2, y + 2, x + 30, y + 30, q('#333A6B'), r=7).rect(x + 4, y + 3, x + 28, y + 22, q('#5964A6'), r=6).rect(x + 7, y + 6, x + 25, y + 17, q('#6F7BC2'), r=5)


@art('foam', 256, 256, 'paint')
def _(c):       # 服务器箱内衬
    _foam(c, 0)


@art('foamlit', 256, 256, 'paint')
def _(c):       # 箱壁内衬：越靠近底下的灯板越亮
    _foam(c, .62)


@art('fins', 256, 128, 'paint', metal=.6)
def _(c):
    c.rect(0, 0, 256, 128, '#4A5276')
    for x in range(0, 256, 16):
        c.rect(x, 0, x + 9, 128, '#B9C3DC').rect(x, 0, x + 3, 128, '#E9EEFA')


@art('pcb', 256, 256, 'paint', gloss=.3)
def _(c):
    c.rect(0, 0, 256, 256, '#2E8B67')
    q = np.random.default_rng(41)
    for i in range(34):
        x, y = q.integers(0, 16) * 16, q.integers(0, 16) * 16
        P = [(x, y)]
        for _ in range(3):
            d = q.choice([0, 1, 2])
            L_ = q.integers(1, 5) * 16
            x, y = x + (L_ if d != 1 else 0), y + (L_ if d != 0 else 0)
            P.append((x, y))
        c.line(P, '#4FBF92', 2.4).ell(*P[-1], 4.4, None, '#F0CF73').ell(*P[-1], 1.8, None, '#1F6B4E')
    for _ in range(9):
        x, y = q.integers(0, 14) * 16, q.integers(0, 14) * 16
        c.rect(x, y, x + 24, y + 14, '#2A2F4F', r=2).rect(x + 2, y + 2, x + 22, y + 5, '#565E82')


@art('pages', 256, 64, 'paint')
def _(c):       # 书页侧边
    c.rect(0, 0, 256, 64, '#FBF4E4')
    q = np.random.default_rng(5)
    for y in range(1, 64, 4):
        c.rect(0, y, 256, y + q.uniform(1, 1.9), q.choice(['#DCCDB6', '#E8DCC6', '#CFBDA6']))


@art('feather', 128, 256, 'paint')
def _(c):
    c.grad(0, 0, 128, 256, ['#FFFFFF', '#F6F5FC', '#DCDDF0'])
    for y in range(-60, 256, 13):
        for s in (-1, 1):
            c.glaze(lambda L: L.line([(64, y + 60), (64 + s * 64, y + 18)], '#BFC4E2', 1.7), .7)
    c.rect(59, 0, 69, 256, '#D9C9A8').rect(60, 0, 64, 256, '#FFF6DE')


def twist(c, a, b, d, n=8):
    c.rect(0, 0, c.w, c.h, a)
    w = c.w / n
    for i in range(-1, n + 1):
        x = i * w
        c.poly([(x, c.h), (x + w * .5, c.h), (x + w * 1.5, 0), (x + w, 0)], b)
        for q in (0, .5):
            c.line([(x + q * w, c.h), (x + (q + 1) * w, 0)], d, 3)


@art('rope_rw', 256, 48, 'paint')
def _(c):
    twist(c, '#F0525A', '#FFF6EC', '#B93A50')


@art('rope_red', 256, 48, 'paint')
def _(c):
    twist(c, '#E8484F', '#F4666A', '#A92E48')


@art('rope_straw', 256, 48, 'paint')
def _(c):
    twist(c, '#EBD29A', '#F8E8BE', '#B9945A')


@art('knurl', 256, 48, 'paint', gloss=.3)
def _(c):
    c.rect(0, 0, 256, 48, '#2B2D46')
    for x in range(0, 256, 8):
        c.rect(x, 0, x + 5, 48, '#474C70').rect(x, 0, x + 2, 48, '#6B7299')


@art('knurls', 256, 48, 'paint', metal=.5)
def _(c):
    c.rect(0, 0, 256, 48, '#7D87A8')
    for x in range(0, 256, 8):
        c.rect(x, 0, x + 5, 48, '#C9D3E8').rect(x, 0, x + 2, 48, '#F4F7FE')


@art('check', 512, 512, 'paint')
def _(c):       # 便当布
    c.rect(0, 0, 512, 512, '#F7FBFF')
    for i in range(0, 512, 64):
        c.glaze(lambda L: L.rect(i, 0, i + 32, 512, '#6FAEE6'), .5)
        c.glaze(lambda L: L.rect(0, i, 512, i + 32, '#6FAEE6'), .5)
    c.rect(0, 0, 512, 512, None, '#4F86CC', 12).rect(16, 16, 496, 496, None, '#FFFFFF', 4)
    for x, y, r in ((400, 112, 40), (112, 400, 40), (112, 112, 30), (400, 400, 30)):
        c.sakura(x, y, r, '#FFD3E0', rot=r)


@art('dough', 256, 256, 'paint')
def _(c):       # 酵母面糊
    c.grad(0, 0, 256, 256, ['#FFF6E2', '#F6E3BE', '#EBCF9F'])
    q = np.random.default_rng(6)
    for _ in range(90):
        x, y, r = q.uniform(0, 256), q.uniform(0, 256), q.uniform(3, 13)
        c.ell(x, y, r, r * .9, '#DDBB86').ell(x + .8, y + 1.2, r * .82, r * .72, '#FFF9EA').ell(x + r * .2, y + r * .25, r * .5, r * .4, '#F3DEB6')


@art('petal', 128, 256, 'paint')
def _(c):       # 河灯花瓣外侧：尖端粉、根部暖白
    c.grad(0, 0, 128, 256, [(0, '#F9A9C5'), (.28, '#FDC6D9'), (.62, '#FFE7ED'), (1, '#FFF6E6')])
    for i in range(-3, 4):
        P = [(64 + i * 4, 256), (64 + i * 14, 150), (64 + i * 11, 60), (64 + i * 2, 4)]
        c.glaze(lambda L: L.curve(P, '#EE86AA', 1.8), .4)


@art('petalg', 128, 256, 'glow')
def _(c):       # 里层花瓣的内侧：烛光从根部透出来
    c.grad(0, 0, 128, 256, [(0, '#FFB0CB'), (.30, '#FFCFD6'), (.66, '#FFE9C8'), (1, '#FFDD94')])
    for i in range(-3, 4):
        P = [(64 + i * 4, 256), (64 + i * 14, 150), (64 + i * 11, 60), (64 + i * 2, 4)]
        c.glaze(lambda L: L.curve(P, '#FF8FB2', 2), .45)


@art('lotus_leaf', 256, 256, 'paint')
def _(c):
    c.rect(0, 0, 256, 256, '#5DBB7A')
    for i in range(12):
        t = i / 12 * 6.2832
        c.line([(128, 128), (128 + 128 * math.cos(t), 128 + 128 * math.sin(t))], '#8ADB9C', 3)
    c.edge('#2F8F62', 16, .5)


@art('fishmesh', 256, 128, 'paint', metal=.4)
def _(c):       # 扬声器网孔
    c.rect(0, 0, 256, 128, '#C7D0E4')
    for y in range(6, 128, 12):
        for x in range(6, 262, 12):
            c.ell(x - (y // 12 % 2) * 6, y, 3.4, None, '#3E4568')


@art('film', 512, 96, 'paint', gloss=.8)
def _(c):       # 胶片条
    c.rect(0, 0, 512, 96, '#4B2F3A')
    for x in range(8, 512, 23):
        c.rect(x, 5, x + 12, 14, '#FFF4E6', r=2.5).rect(x, 82, x + 12, 91, '#FFF4E6', r=2.5)
    cols = [('#F7A072', '#F9D9A0'), ('#8FC1EE', '#F6C6D6'), ('#6FA58A', '#E9D79A'), ('#C78BD0', '#FBC9B0')]
    for i in range(4):
        x = 6 + i * 128
        a, b = cols[i]
        c.grad(x, 21, x + 116, 75, [a, b])
        c.poly([(x, 75), (x + 30, 52), (x + 56, 64), (x + 84, 44), (x + 116, 66), (x + 116, 75)], '#5B3A4A')
        c.text(x + 60, 86.5, str(21 + i), 9, '#FFB55A')


@art('disc', 512, 512, 'paint', gloss=.9)
def _(c):       # 唱片沟槽
    c.rect(0, 0, 512, 512, '#2A2A40')
    for r in range(254, 88, -5):
        c.ell(256, 256, r, None, None, '#3B3C5A' if r % 10 else '#1E1E30', 1.8)
    for r in (206, 158):
        c.ell(256, 256, r, None, None, '#16162A', 5)

    def shine(L):
        for t in (.75, .75 + math.pi):
            L.poly([(256, 256)] + [(256 + 256 * math.cos(t + d), 256 + 256 * math.sin(t + d)) for d in np.linspace(-.16, .16, 8)], '#9FA8E8')
        for t in (.42, .42 + math.pi):
            L.poly([(256, 256)] + [(256 + 256 * math.cos(t + d), 256 + 256 * math.sin(t + d)) for d in np.linspace(-.05, .05, 4)], '#F6C6D6')
    c.glaze(shine, .38, 3)


@art('gpu_top', 708, 318)
def _(c):       # 旧显卡外壳顶面：整面蒙着灰，边角更厚，手指抹过的地方露出底色
    q = np.random.default_rng(8)
    c.grad(0, 0, 708, 318, ['#8C8FAE', '#7D82A6']).noise(.05, 40, 5)

    def pile(L, k, col):
        for x, y, rx, ry in ((0, 0, 124, 84), (708, 0, 108, 74), (0, 318, 84, 56), (708, 318, 132, 88), (354, 0, 104, 46), (354, 318, 96, 44)):
            t = np.arange(0, 6.28, .36)
            r = k * (1 + .10 * np.sin(t * 3 + x) + q.uniform(-.07, .07, len(t)))
            L.blob(list(zip(x + rx * r * np.cos(t), y + ry * r * np.sin(t))), col)
        for x in (188, 521):       # 风扇口下沿积的一弯
            t = np.linspace(.25, 2.95, 26)
            w = 128 + (30 * k * np.sin(np.linspace(0, math.pi, 26)) ** .7) * (1 + q.uniform(-.16, .16, 26))
            L.poly(list(zip(x + w * np.cos(t), 159 + w * np.sin(t))) + list(zip(x + 120 * np.cos(t[::-1]), 159 + 120 * np.sin(t[::-1]))), col)
    c.glaze(lambda L: pile(L, 1.0, '#B4AFC4'), .75, 1.2).glaze(lambda L: pile(L, .62, '#CFCADA'), .85, 1.2).glaze(lambda L: pile(L, .30, '#E4E0EA'), .9, 1.2)
    for _ in range(70):       # 绒毛
        x, y = 354 + 354 * q.choice([-1, 1]) * q.uniform(.72, 1), q.uniform(6, 312)
        c.curve([(x, y), (x + q.uniform(-12, 12), y + q.uniform(-8, 8)), (x + q.uniform(-20, 20), y + q.uniform(-12, 12))], q.choice(['#EFECF4', '#9C95B4']), 1.8)
    for P in ([(14, 250), (44, 268), (86, 304)], [(6, 280), (30, 294), (58, 316)], [(322, 34), (352, 64), (392, 84)], [(646, 30), (676, 62), (690, 104)]):      # 手指抹过的印子
        c.brush(P, '#4C5794', 17, 13, 6)


@art('lens', 256, 256, 'paint', gloss=1.)
def _(c):       # 镀膜镜片
    for i, r in enumerate(np.linspace(182, 0, 60)):
        t = i / 59
        q = ['#1C1F3E', '#2B2F68', '#4A3E9A', '#7A4FC0', '#4F8DE0', '#6FD6E8']
        x = t * 5
        c.ell(128, 128, r, None, mix(q[int(min(x, 4))], q[int(min(x, 4)) + 1], x - int(min(x, 4))))
    c.glaze(lambda L: L.poly([(40, 90), (110, 24), (150, 30), (56, 128)], '#FFFFFF'), .5, 5)
    c.glaze(lambda L: L.ell(176, 180, 26, 16, '#FFB6E0'), .75, 4)
    c.glaze(lambda L: L.ell(96, 72, 14, 9, '#FFFFFF'), .95, 1.5)


@art('soil', 256, 256, 'paint')
def _(c):
    c.rect(0, 0, 256, 256, '#7C5240').noise(.08, 16, 6)


# ---------------------------------------------------------------- 学校

@art('stu_front', 768, 484, gloss=.8)
def _(c):
    W, H = c.w, c.h
    c.grad(0, 0, W, H, ['#FDFEFF', '#EAF4FD'])
    for i in range(6):
        P = [(x, 330 + i * 26 + 16 * math.sin(x / 90 + i * .7)) for x in range(0, W + 9, 12)]
        c.glaze(lambda L: L.line(P, SKY, 7, cap=False), .35)
    c.rect(0, 0, W, 112, NAVY).rect(0, 112, W, 121, SKY)
    c.crest(64, 56, 42, '#FFFFFF', NAVY)
    c.text(122, 42, '潜川学园', 42, '#FFFFFF', 'eb', 'lm', sp=6).text(124, 86, 'QIANCHUAN ACADEMY', 17, SKY, 'sb', 'lm', sp=2)
    c.text(W - 34, 56, '学生证', 44, '#FFFFFF', 'sb', 'rm', sp=5)
    c.rect(38, 152, 268, 440, '#FFFFFF', r=10).grad(46, 160, 260, 432, ['#CFE6FA', '#F6DDE8'])
    # 证件照：短发学生剪影
    c.blob([(60, 432), (74, 372), (120, 346), (186, 346), (232, 372), (246, 432)], '#FFFFFF')
    c.poly([(130, 346), (176, 346), (153, 392)], '#FFE3D2').poly([(120, 348), (153, 398), (140, 410), (104, 356)], '#F2F6FF', '#C9D6EE', 2).poly([(186, 348), (153, 398), (166, 410), (202, 356)], '#F2F6FF', '#C9D6EE', 2)
    c.poly([(141, 396), (165, 396), (160, 432), (146, 432)], SKY)
    c.rect(136, 312, 170, 356, '#FBD3C0').ell(153, 270, 52, 58, '#FFE6D8')
    c.blob([(92, 300), (88, 238), (112, 196), (156, 184), (200, 200), (218, 244), (212, 304), (200, 262), (186, 236), (160, 250), (128, 236), (110, 262)], '#46507F')
    c.ell(132, 282, 7, 10, NAVY).ell(176, 282, 7, 10, NAVY).ell(130, 279, 2.6, 3.2, '#FFFFFF').ell(174, 279, 2.6, 3.2, '#FFFFFF')
    c.curve([(146, 306), (154, 310), (162, 306)], '#D9826F', 3)
    c.ell(120, 300, 9, 5, '#FFC4C0').ell(188, 300, 9, 5, '#FFC4C0')
    c.rect(46, 160, 260, 432, None, SKY, 3)
    for i, (k, v) in enumerate((('班级', '2年C班'), ('学号', '20260408'), ('有效期', '2028.03'))):
        y = 186 + i * 62
        c.text(300, y, k, 24, '#7C88B0', 'sb', 'lm').text(398, y, v, 36, NAVY, 'sb', 'lm', sp=1)
        c.line([(300, y + 28), (560, y + 28)], '#C5D8EE', 2)
    c.barcode(300, 366, 556, 428, NAVY, 5)
    c.glaze(lambda L: L.sakura(662, 320, 96, '#F29DBB', rot=10), .8)
    c.text(662, 320, '在籍', 34, '#FFFFFF', 'sb')


@art('stu_back', 384, 242, gloss=.8)
def _(c):
    c.rect(0, 0, 384, 242, '#F4F9FE').rect(0, 26, 384, 66, '#343B68')
    c.text(192, 100, '本证限本人使用，请勿转借。', 17, '#5C679A', 'sr').text(192, 128, '拾到者请交还学生会室。', 17, '#5C679A', 'sr')
    c.crest(192, 186, 36, SKY, '#F4F9FE')


@art('lunch', 640, 300)
def _(c):
    c.rect(0, 0, 640, 300, '#FFF3C9').noise(.015, 60, 1)
    for y in range(20, 300, 26):
        c.glaze(lambda L: L.line([(0, y), (640, y - 60)], '#FFD98A', 7, cap=False), .35)
    c.rect(12, 12, 628, 288, None, '#E8484F', 5, r=10).rect(22, 22, 618, 278, None, '#E8484F', 2, r=6)
    c.rect(28, 28, 150, 272, '#E8484F', r=6).vtext(89, 88, '食券', 84, '#FFFFFF', 'eb', 1.42)
    c.text(178, 60, '潜川学园食堂', 27, '#A8383F', 'sb', 'lm', sp=3)
    c.text(176, 128, '白米饭', 76, '#33344A', 'eb', 'lm', sp=4)
    c.rect(440, 96, 560, 156, '#E8484F', r=30).text(500, 125, '大份', 38, '#FFFFFF', 'sb')
    c.text(178, 204, '300 token', 34, '#33344A', 'sb', 'lm').text(178, 246, '当日有效 · 可续半碗', 23, '#A8383F', 'sb', 'lm')
    # 一碗饭
    c.blob([(452, 206), (468, 178), (500, 166), (530, 170), (560, 182), (574, 206)], '#FFFFFF', '#33344A', 4)
    c.blob([(444, 206), (582, 206), (566, 246), (538, 262), (490, 262), (460, 246)], '#5CB8F2', '#33344A', 4)
    c.line([(456, 222), (570, 222)], '#FFFFFF', 5)


@art('armband', 1024, 240)
def _(c):
    c.rect(0, 0, 1024, 240, '#343B68').noise(.03, 60, 2)
    for y in range(0, 240, 6):
        c.glaze(lambda L: L.rect(0, y, 1024, y + 1.6, '#4A5390'), .5)
    c.rect(0, 20, 1024, 32, SKY).rect(0, 208, 1024, 220, SKY).rect(0, 40, 1024, 43, '#FFFFFF').rect(0, 197, 1024, 200, '#FFFFFF')
    c.text(512, 116, '学生会', 116, '#FFFFFF', 'eb', sp=26)
    for s in (-1, 1):
        c.crest(512 + s * 330, 120, 50, '#FFFFFF', '#343B68')


def staff(c, x0, x1, y, seed, col, gap=9, bars=4):
    q = np.random.default_rng(seed)
    for i in range(5):
        c.line([(x0, y + i * gap), (x1, y + i * gap)], '#8A8FB2', 1.5, cap=False)
    # 高音谱号
    c.curve([(x0 + 18, y + 4.9 * gap), (x0 + 12, y + 5.6 * gap), (x0 + 22, y + 5.4 * gap), (x0 + 20, y - .8 * gap), (x0 + 27, y - 1.4 * gap), (x0 + 28, y + .3 * gap),
             (x0 + 11, y + 2.4 * gap), (x0 + 14, y + 3.9 * gap), (x0 + 28, y + 3.7 * gap), (x0 + 26, y + 2.3 * gap), (x0 + 18, y + 2.7 * gap)], col, 3)
    n = bars * 4
    xs = np.linspace(x0 + 52, x1 - 14, n)
    pos = np.clip(np.round(4 + np.cumsum(q.integers(-2, 3, n)) * .8), 0, 8)
    pts = [(x, y + p * gap / 2) for x, p in zip(xs, pos)]
    for i in range(0, n, 4):
        g = pts[i:i + 4]
        up = np.mean([p[1] for p in g]) > y + 2 * gap
        s = -1 if up else 1
        ye = [g[0][1] + s * 30, g[-1][1] + s * 30]
        beam = q.random() < .75
        for j, (x, yy) in enumerate(g):
            sx = x + (5.6 if up else -5.6)
            yb = ye[0] + (ye[1] - ye[0]) * j / 3 if beam else yy + s * 30
            c.line([(sx, yy), (sx, yb)], col, 2.2, cap=False)
            c.ell(x, yy, 6.6, 5, col)
            if not beam and j % 2:
                c.curve([(sx, yb), (sx + 9, yb - s * 8), (sx + 8, yb - s * 16)], col, 2.6)
        if beam:
            a, b = g[0][0] + (5.6 if up else -5.6), g[-1][0] + (5.6 if up else -5.6)
            c.line([(a, ye[0]), (b, ye[1])], col, 5.5, cap=False)
        if i:
            xx = (pts[i - 1][0] + pts[i][0]) / 2
            c.line([(xx, y), (xx, y + 4 * gap)], '#8A8FB2', 1.8, cap=False)
    c.line([(x1, y), (x1, y + 4 * gap)], col, 3, cap=False)


@art('sheet1', 512, 724)
def _(c):
    c.rect(0, 0, 512, 724, '#FFFDF6').noise(.012, 80, 3)
    c.text(256, 62, '未发送的草稿', 44, NAVY, 'eb', sp=4)
    c.text(256, 104, '作曲　轻音部', 19, '#7C88B0', 'sb')
    c.text(46, 128, '中速　轻快地', 18, NAVY, 'sb', 'lm')
    for i in range(6):
        staff(c, 36, 476, 162 + i * 88, 50 + i, '#2C3155')
    c.ell(300, 188, 60, 34, None, '#E8547C', 4)
    c.hand(352, 236, '这里要笑！', 23, '#E8547C', 4, rot=6)
    c.sakura(450, 60, 24, '#F9C4D5', rot=12)


@art('sheet2', 512, 724)
def _(c):
    c.rect(0, 0, 512, 724, '#FFFDF6').noise(.012, 80, 4)
    for i in range(7):
        staff(c, 36, 476, 56 + i * 90, 70 + i, '#2C3155')
    c.glaze(lambda L: L.rect(150, 318, 330, 366, '#9CE8C0', r=6), .55)
    c.text(256, 696, '— 2 —', 18, '#7C88B0', 'sb')


@art('seed_front', 448, 640)
def _(c):
    c.grad(0, 0, 448, 640, ['#7CC4F2', '#CDEBFB', '#FFF3D4'])
    c.cloud(110, 210, 34, '#FFFFFF').cloud(372, 160, 26, '#FFFFFF')
    c.blob([(-20, 660), (-20, 520), (120, 486), (260, 508), (400, 480), (470, 510), (470, 660)], '#74C454')
    c.blob([(-20, 660), (-20, 566), (150, 540), (300, 562), (470, 540), (470, 660)], '#4FA84A')
    # 向日葵
    c.curve([(226, 610), (218, 540), (226, 470), (224, 400)], '#3E9448', 17)
    c.blob([(222, 540), (150, 520), (96, 476), (150, 470), (204, 498)], '#5BBB55').blob([(228, 512), (300, 498), (352, 446), (300, 444), (244, 474)], '#5BBB55')
    for k, (r, w, col) in enumerate(((132, 25, '#F5A623'), (122, 23, '#FFD23F'))):
        for i in range(16):
            t = math.radians(i * 22.5 + k * 11.25)
            u, v = np.array([math.cos(t), math.sin(t)]), np.array([-math.sin(t), math.cos(t)])
            o = np.array([224, 340])
            c.blob([o + u * 40, o + u * 80 + v * w, o + u * r, o + u * 80 - v * w], col, n=5)
    c.ell(224, 340, 60, None, '#6E4226').ell(224, 340, 50, None, '#8A5733')
    for i in range(60):
        r, t = 47 * math.sqrt(i / 60), i * 2.39996
        c.ell(224 + r * math.cos(t), 340 + r * math.sin(t), 3.3, None, '#5A331E' if i % 2 else '#B77B45')
    c.rect(0, 0, 448, 116, '#FFFFFF').rect(0, 116, 448, 124, '#FFA24A')
    c.text(224, 46, '向日葵', 60, '#E2682F', 'sb', sp=12, stroke=1).text(224, 94, 'SUNFLOWER · 春播', 20, '#4FA84A', 'sb', sp=2)
    c.rect(24, 556, 170, 612, '#FFFFFF', r=28).text(97, 583, '约 20 粒', 26, '#E2682F', 'sb')
    c.text(424, 594, '园艺部', 28, '#FFFFFF', 'sb', 'rm', sp=3)


@art('seed_back', 224, 320)
def _(c):
    c.rect(0, 0, 224, 320, '#FFF9EA').rect(0, 0, 224, 44, '#FFA24A').text(112, 22, '播种方法', 24, '#FFFFFF', 'sb')
    for i, t in enumerate(('① 四月下种', '② 覆土一厘米', '③ 每天浇水', '④ 等它抬头')):
        c.text(24, 78 + i * 40, t, 21, '#7A5236', 'sb', 'lm')
    c.barcode(30, 250, 194, 300, '#33344A', 8)


@art('can_decal', 512, 256, gloss=.7)
def _(c):       # 水壶壶身
    c.grad(0, 0, 512, 256, ['#B5DAF6', '#9CCBF1', '#7FB4E6'])
    c.rect(0, 226, 512, 256, '#F7FBFF').rect(0, 216, 512, 221, '#F7FBFF')
    for x, y, r, a in ((128, 118, 50, 0), (206, 70, 26, 20), (62, 172, 24, 40), (384, 118, 50, 10), (462, 70, 26, 20), (318, 172, 24, 40)):
        c.sakura(x, y, r, '#FFFFFF', '#F79CBA', a)


@art('plate', 320, 96, metal=.6)
def _(c):
    c.grad(0, 0, 320, 96, ['#FFF0B8', '#F6C95C', '#DFA13E']).rect(6, 6, 314, 90, None, '#A8692C', 3, r=6)
    c.text(160, 34, '优 胜', 38, '#7A4420', 'eb').text(160, 72, '镜原市社团交流赛', 19, '#7A4420', 'sb')


@art('pick', 320, 320, gloss=1.)
def _(c):       # 赛璐珞拨片
    c.grad(0, 0, 320, 320, ['#FFC1D6', '#D9B8F4', '#8CC4F6'])
    q = np.random.default_rng(17)
    for i in range(60):
        x, y = q.uniform(0, 320, 2)
        a, r = q.uniform(0, 3.14), q.uniform(18, 58)
        P = [(x + r * math.cos(a), y + r * math.sin(a)), (x + 9 * math.cos(a + 1.5), y + 9 * math.sin(a + 1.5)), (x - r * math.cos(a), y - r * math.sin(a)), (x + 9 * math.cos(a - 1.5), y + 9 * math.sin(a - 1.5))]
        c.glaze(lambda L: L.poly(P, q.choice(['#FFFFFF', '#FFE6F2', '#BFE2FF', '#F29DC4'])), .34, 1.2)
    c.whale(166, 148, 128, '#FFFFFF', '#E6F1FF', '#5A5CA8', spout='#FFFFFF')
    c.text(160, 226, '0.73', 30, '#FFFFFF', 'sb')


@art('stick_logo', 256, 64)
def _(c):
    c.rect(0, 0, 256, 64, '#EBC793').text(128, 32, 'NAMI 5A', 36, '#343B68', 'sb', sp=4)


@art('usb_label', 256, 112)
def _(c):
    c.rect(0, 0, 256, 112, '#FFFFFF').rect(0, 0, 256, 20, GREEN)
    c.hand(26, 66, '备份 0407', 40, '#343B68', 6, stroke=1)


@art('rec_face', 192, 640, gloss=.6)
def _(c):       # 录音笔正面
    c.grad(0, 0, 192, 640, ['#46508A', '#343B68'])
    for y in range(24, 92, 13):
        for x in range(30, 170, 13):
            c.ell(x, y, 4, None, '#1E2242')
    c.text(96, 470, 'NAMI', 26, '#C9D6F6', 'sb', sp=5)


@art('umb_tag', 224, 320)
def _(c):
    c.rect(0, 0, 224, 320, '#FFF6E2').rect(8, 8, 216, 312, None, '#E8484F', 4, r=8)
    c.ell(112, 34, 13, None, '#C98A4E').ell(112, 34, 8, None, '#FFFDF6')
    c.vtext(112, 88, '失物招领', 44, '#E8484F', 'sb', 1.08).text(112, 284, 'No.17', 28, '#343B68', 'sb')


# ---------------------------------------------------------------- 街上

@art('can_wrap', 1024, 208, gloss=.8)
def _(c):
    c.grad(0, 0, 1024, 208, ['#4FA3EA', '#2F7BD0'])
    c.rect(0, 0, 1024, 12, '#FFFFFF').rect(0, 196, 1024, 208, '#FFFFFF')
    for k in (0, 512):
        for i in range(3):
            P = [(k + x, 150 + i * 16 + 7 * math.sin(x / 512 * 6.2832 * 5 + i)) for x in range(0, 513, 8)]
            c.glaze(lambda L: L.line(P, '#FFFFFF', 6, cap=False), .35)
        c.ell(k + 118, 104, 78, 78, '#FFD54F')
        # 猫脸
        c.poly([(k + 64, 84), (k + 70, 34), (k + 104, 62)], '#FFFFFF').poly([(k + 172, 84), (k + 166, 34), (k + 132, 62)], '#FFFFFF')
        c.poly([(k + 73, 72), (k + 77, 48), (k + 93, 62)], '#F79CBA').poly([(k + 163, 72), (k + 159, 48), (k + 143, 62)], '#F79CBA')
        c.ell(k + 118, 106, 60, 50, '#FFFFFF')
        c.curve([(k + 82, 104), (k + 92, 95), (k + 102, 104)], '#33344A', 5).curve([(k + 134, 104), (k + 144, 95), (k + 154, 104)], '#33344A', 5)
        c.ell(k + 118, 113, 6, 4.4, '#E8547C').curve([(k + 104, 122), (k + 112, 128), (k + 118, 119), (k + 124, 128), (k + 132, 122)], '#33344A', 4)
        c.ell(k + 82, 119, 9, 5, '#FFC4D2').ell(k + 154, 119, 9, 5, '#FFC4D2')
        c.text(k + 348, 70, '喵满满', 70, '#FFFFFF', 'sb', stroke=5, sc='#1D4F96', sp=4)
        c.rect(k + 226, 116, k + 470, 156, '#E8484F', r=20).text(k + 348, 135, '金枪鱼罐头', 28, '#FFFFFF', 'sb', sp=3)
        c.text(k + 348, 178, '净含量 80 克', 19, '#FFFFFF', 'sb')


@art('phone_pad', 320, 416, gloss=.5)
def _(c):
    c.grad(0, 0, 320, 416, ['#F4F6FD', '#D7DDF0'])
    c.ell(160, 78, 62, 56, '#B9C3DE').ell(160, 78, 54, 48, '#EEF2FC').ell(160, 78, 25, 22, '#9CCBF1', '#6C7BB0', 3)
    for x, col in ((48, '#3FBF7F'), (272, '#E8484F')):
        c.rect(x - 34, 54, x + 34, 100, '#FFFFFF', '#B9C3DE', 3, r=20)
        c.brush([(x - 15, 82), (x - 10, 72), (x + 10, 72), (x + 15, 82)], col, 13, tip=.05)
    for i, t in enumerate('123456789*0#'):
        x, y = 62 + i % 3 * 98, 178 + i // 3 * 62
        c.rect(x - 42, y - 23, x + 42, y + 26, '#9AA5C6', r=12).rect(x - 42, y - 25, x + 42, y + 21, '#FFFFFF', r=12)
        c.text(x, y - 3, t, 31, '#343B68', 'sb')


@art('phone_back', 320, 416, gloss=.9)
def _(c):       # 翻盖外壳
    c.grad(0, 0, 320, 416, ['#FFC9DA', '#F79CBA', '#E77FA6'])
    c.sakura(222, 300, 58, '#FFE1EA', '#F79CBA', 12).sakura(120, 352, 30, '#FFE1EA', '#F79CBA', 30)
    c.text(160, 236, 'KOI', 32, '#FFFFFF', 'sb', sp=8)


@art('post', 512, 724)
def _(c):
    c.rect(0, 0, 512, 724, '#FFFFFF')
    c.rect(0, 0, 512, 58, '#4F8DFA').text(98, 29, '镜原论坛', 28, '#FFFFFF', 'sb', 'lm', sp=3).rect(262, 16, 410, 42, '#FFFFFF', r=13)
    c.text(30, 98, '凌晨三点，', 38, '#23233B', 'sb', 'lm').text(30, 146, '我听见了互联网的声音', 38, '#23233B', 'sb', 'lm')
    c.text(30, 188, '发帖人：匿名　　03:00　　浏览 47', 17, '#8A92B2', 'sb', 'lm').line([(28, 210), (484, 210)], '#C9D3EA', 2)
    q = np.random.default_rng(4)
    for i in range(6):
        c.rect(30, 230 + i * 22, 30 + q.uniform(330, 450), 240 + i * 22, '#BFC7DC', r=5)
    c.rect(30, 372, 230, 480, '#1E2A5A', r=6)
    c.glaze(lambda L: L.whale(130, 428, 116, '#6FB8F2', '#CDEBFB', '#FFFFFF'), .95)
    for x, y, r in ((52, 392, 2.5), (206, 398, 3), (190, 460, 2), (70, 462, 2.4)):
        c.ell(x, y, r, None, '#CDEBFB')
    for i, (n, t, col) in enumerate((('2楼', '我也听见了。', '#FFA24A'), ('3楼', '楼主还在吗？', '#3FBF7F'), ('4楼', '别关手机。', '#F79CBA'))):
        y = 520 + i * 62
        c.line([(28, y - 30), (484, y - 30)], '#DDE3F2', 2)
        c.ell(52, y, 19, None, col).ell(52, y - 5, 7, None, '#FFFFFF').blob([(38, y + 13), (52, y + 1), (66, y + 13), (52, y + 17)], '#FFFFFF')
        c.text(86, y, t, 24, '#33344A', 'sb', 'lm').text(480, y, n, 17, '#8A92B2', 'sb', 'rm')

    def stamp(L):
        L.text(368, 424, '已删除', 56, '#E8484F', 'sb', rot=14, sp=6)
    c.glaze(stamp, .85)
    P = np.array([(-104, -40), (104, -40), (104, 40), (-104, 40)]) @ kit.rotm('z', -14)[:2, :2].T + np.array([368, 424])
    c.glaze(lambda L: L.poly(P, None, '#E8484F', 6), .85)


@art('sleeve', 640, 640, gloss=.35)
def _(c):       # 唱片封套：夜海与鲸
    c.grad(0, 0, 640, 640, ['#1E2560', '#5648A8', '#F08FB6', '#FFD9A6', '#3E63B8', '#1D2A66'])
    q = np.random.default_rng(3)
    for _ in range(70):
        c.ell(q.uniform(0, 640), q.uniform(0, 230), q.uniform(.8, 2.4), None, '#FFF3E0')
    c.ell(450, 316, 96, None, '#FFF0C4')
    for y, h in ((328, 9), (350, 12), (376, 16)):
        c.rect(340, y, 560, y + h, '#F9B9B0')
    c.skyline(394, '#3A2F78', 9, 26, 92, 20, 40, '#FFD98A')
    c.grad(0, 392, 640, 640, ['#6E7BD8', '#2F3E92', '#1B2560'])
    for i in range(9):
        y = 408 + i * i * 2.9
        c.glaze(lambda L: L.rect(450 - 86 + i * 5, y, 450 + 86 - i * 5, y + 3 + i * .7, '#FFE3B8'), .65)
    c.whale(268, 226, 330, '#8FB6F6', '#F3F8FF', '#1D2456', spout='#DDEBFF')
    c.text(40, 520, '缓存之海', 74, '#FFFFFF', 'eb', 'lm', sp=8).text(44, 584, 'SEA OF CACHE', 26, '#F9C4D5', 'sb', 'lm', sp=8)
    c.rect(560, 40, 604, 170, '#FFFFFF').vtext(582, 66, '城市流行', 25, '#3A2F78', 'sb', 1.1)


@art('vlabel', 320, 320)
def _(c):
    c.rect(0, 0, 320, 320, '#F79CBA').ell(160, 160, 160, None, '#F9C4D5').ell(160, 160, 150, None, None, '#FFFFFF', 3)
    c.whale(160, 92, 104, '#FFFFFF', '#FFE1EA', '#E8547C')
    c.text(160, 206, '缓存之海', 34, '#A83260', 'eb').text(82, 160, 'A 面', 22, '#A83260', 'sb').text(240, 160, '33 转', 22, '#A83260', 'sb')
    c.text(160, 250, 'KAGAMI RECORDS', 15, '#A83260', 'sb', sp=2)
    c.ell(160, 160, 10, None, '#2A2A40')


@art('film_wrap', 640, 272, gloss=.6)
def _(c):
    c.rect(0, 0, 640, 272, '#FFD54F').rect(0, 0, 640, 40, '#33344A').rect(0, 232, 640, 272, '#33344A')
    for k in (0, 320):
        for i, col in enumerate(('#E8484F', '#FFA24A', '#3FBF7F', '#4F8DFA')):
            c.poly([(k + 214 + i * 24, 40), (k + 238 + i * 24, 40), (k + 178 + i * 24, 232), (k + 154 + i * 24, 232)], col)
        c.text(k + 84, 92, 'KAGAMI', 34, '#33344A', 'sb').text(k + 84, 124, 'COLOR', 24, '#33344A', 'sb', sp=4).text(k + 82, 184, '400', 66, '#E8484F', 'sb')
        c.text(k + 160, 20, '36 张 · 135 彩色负片', 18, '#FFFFFF', 'sb')


@art('photo1', 640, 452, gloss=.5)
def _(c):       # 天台黄昏
    c.rect(0, 0, 640, 452, '#FFFFFF')
    W = Cv(592, 356)
    W.grad(0, 0, 592, 356, ['#6E8FE0', '#B9A3EC', '#F9B6C6', '#FFE0A8'])
    W.ell(420, 214, 40, None, '#FFF6D8')
    W.cloud(120, 80, 30, '#E9DDFB').cloud(470, 60, 38, '#F7DDEE').cloud(300, 130, 20, '#FBE3EA')
    W.skyline(268, '#8C7FC4', 4, 20, 64, 16, 34, '#FFE9B8')
    W.rect(0, 266, 592, 356, '#5D6399').rect(0, 266, 592, 274, '#8E95CC')
    for x in range(6, 592, 24):
        W.line([(x, 196), (x, 270)], '#4A4F86', 3, cap=False)
    W.line([(0, 198), (592, 198)], '#4A4F86', 5).line([(0, 232), (592, 232)], '#4A4F86', 3)
    W.rect(28, 126, 150, 216, '#E4E8F6', r=8).rect(28, 126, 150, 144, '#FFFFFF', r=8).rect(40, 216, 50, 274, '#8E95CC').rect(128, 216, 138, 274, '#8E95CC')
    # 两个人的背影：长发女孩和短发少年
    W.blob([(300, 356), (300, 300), (318, 280), (356, 280), (372, 302), (374, 356)], '#FFFFFF')
    W.blob([(292, 330), (292, 230), (318, 196), (354, 196), (380, 230), (384, 336), (360, 344), (338, 350), (314, 344)], '#3D5FC0').blob([(300, 300), (304, 232), (324, 206), (330, 260), (322, 330)], '#6D92E8')
    W.blob([(306, 216), (292, 188), (322, 194)], '#5B84DC').blob([(366, 216), (380, 188), (350, 194)], '#5B84DC')
    W.blob([(410, 356), (412, 296), (434, 272), (476, 272), (496, 296), (500, 356)], '#4B4F68')
    W.blob([(424, 252), (424, 206), (448, 186), (478, 190), (494, 214), (490, 254), (470, 268), (440, 268)], '#6B4A3C').ell(456, 270, 13, 10, '#FFDCC8')
    W.petals(26, '#FFE1EA', 5, 9, 6)
    c.im.paste(W.im, (24 * SS, 24 * SS))
    c.d = ImageDraw.Draw(c.im)
    c.hand(330, 416, '4.7 天台', 30, '#5C679A', 3)


@art('photo2', 320, 226, gloss=.5)
def _(c):
    c.rect(0, 0, 320, 226, '#FFFFFF').grad(14, 14, 306, 180, ['#CDEBFB', '#FFF3D4'])
    c.rect(14, 140, 306, 180, '#C9A37A').poly([(96, 74), (104, 34), (134, 60)], '#FFA24A').poly([(204, 74), (196, 34), (166, 60)], '#FFA24A')
    c.ell(150, 100, 60, 50, '#FFA24A').ell(150, 116, 30, 24, '#FFF3DC').ell(126, 92, 7, 10, '#33344A').ell(174, 92, 7, 10, '#33344A').ell(150, 108, 6, 4, '#E8547C')
    c.blob([(84, 180), (92, 144), (150, 134), (208, 144), (216, 180)], '#FFA24A')


@art('photo3', 320, 226, gloss=.5)
def _(c):
    c.rect(0, 0, 320, 226, '#FFFFFF').grad(14, 14, 306, 180, ['#9CCBF1', '#E9F6FF'])
    c.poly([(120, 180), (200, 180), (168, 100), (152, 100)], '#E9DDE6')
    for x, y, r in ((40, 70, 46), (84, 96, 32), (280, 66, 48), (236, 96, 32), (112, 108, 18), (208, 108, 18)):
        c.ell(x, y, r, r * .86, '#F9C4D5').ell(x - r * .2, y - r * .25, r * .6, r * .45, '#FFE1EA')
    c.rect(0, 180, 320, 226, '#FFFFFF').rect(306, 0, 320, 226, '#FFFFFF').rect(0, 0, 14, 226, '#FFFFFF').rect(0, 0, 320, 14, '#FFFFFF')


@art('jar_label', 384, 288)
def _(c):
    c.rect(0, 0, 384, 288, '#FFFDF6').rect(8, 8, 376, 280, None, '#5CB8F2', 5, r=14)
    c.text(192, 58, '天然酵母', 46, '#93603F', 'sb', sp=6).line([(44, 92), (340, 92)], '#E3C08F', 3)
    c.hand(46, 134, '名字：阿泡', 36, '#343B68', 2, stroke=1).hand(46, 186, '喂养：早晚各一次', 29, '#343B68', 5)
    c.ell(316, 232, 28, 24, '#FFE99E', '#93603F', 3).ell(307, 229, 3, 4, '#33344A').ell(325, 229, 3, 4, '#33344A').curve([(311, 239), (316, 242), (321, 239)], '#33344A', 2.5)
    c.hand(46, 236, '4月8日 冒泡了', 26, '#E8547C', 7)


@art('flour', 512, 640)
def _(c):
    c.rect(0, 0, 512, 640, '#FBF4E6').noise(.02, 70, 2)
    c.rect(0, 0, 512, 34, '#4F8DFA').rect(0, 606, 512, 640, '#4F8DFA').rect(0, 40, 512, 46, '#4F8DFA').rect(0, 594, 512, 600, '#4F8DFA')
    c.ell(256, 250, 178, None, '#4F8DFA').ell(256, 250, 168, None, '#DDF0FD')
    c.cloud(256, 236, 78, '#FFFFFF')
    c.ell(226, 232, 8, 11, '#343B68').ell(288, 232, 8, 11, '#343B68').curve([(244, 252), (257, 260), (270, 252)], '#343B68', 5).ell(206, 252, 12, 7, '#FFC4D2').ell(308, 252, 12, 7, '#FFC4D2')
    for s in (-1, 1):
        c.curve([(256 + s * 30, 400), (256 + s * 110, 372), (256 + s * 164, 300)], '#D9A24A', 6)
        for i in range(7):
            t = .25 + i * .115
            x, y = 256 + s * (40 + 130 * t), 398 - 100 * t ** 1.7
            for k in (-1, 1):
                a = math.atan2(-100 * 1.7 * t ** .7, 130 * s) + k * .75
                c.blob([(x, y), (x + 13 * math.cos(a - .5), y + 13 * math.sin(a - .5)), (x + 26 * math.cos(a), y + 26 * math.sin(a)), (x + 13 * math.cos(a + .5), y + 13 * math.sin(a + .5))], '#F2B84B', n=4)
    c.text(256, 476, '云朵面粉', 82, '#2F6FD6', 'sb', stroke=1, sp=8)
    c.rect(116, 532, 396, 580, '#FFA24A', r=24).text(256, 555, '高筋 · 1 kg', 32, '#FFFFFF', 'sb', sp=2)


@art('bag_logo', 640, 480, gloss=.3)
def _(c):       # 外卖箱正面
    c.grad(0, 0, 640, 480, ['#4ACB8B', '#36B074'])
    c.rect(0, 352, 640, 366, '#FFFFFF').rect(0, 374, 640, 404, '#E9EEF6').rect(0, 412, 640, 426, '#FFFFFF')
    for x in range(0, 640, 40):
        c.poly([(x, 404), (x + 18, 404), (x + 34, 374), (x + 16, 374)], '#C5CFE2')
    c.whale(176, 186, 212, '#FFFFFF', '#CFF3E0', '#1F7A50', flip=True)
    for i, y in enumerate((118, 146, 252)):
        c.line([(16 + i * 12, y), (52 + i * 10, y)], '#FFFFFF', 8)
    c.text(470, 142, '鲸速达', 82, '#FFFFFF', 'sb', stroke=2).text(478, 222, '热乎的，马上到', 29, '#FFFFFF', 'sb', sp=1)
    c.rect(384, 254, 572, 298, '#FFD54F', r=22).text(478, 275, '30 分钟', 30, '#1F7A50', 'sb')


@art('receipt', 192, 320)
def _(c):
    c.rect(0, 0, 192, 320, '#FFFFFF').text(96, 32, '鲸速达 #0047', 21, '#33344A', 'sb').line([(16, 56), (176, 56)], '#9FA7C0', 2)
    for i, (a, b) in enumerate((('白米饭', '×3'), ('拉面', '×1'), ('麻辣烫', '×1'))):
        c.text(18, 84 + i * 34, a, 21, '#33344A', 'sb', 'lm').text(174, 84 + i * 34, b, 21, '#33344A', 'sb', 'rm')
    c.line([(16, 178), (176, 178)], '#9FA7C0', 2).text(18, 202, '少放辣', 21, '#E8484F', 'sb', 'lm').barcode(20, 236, 172, 296, '#33344A', 2)


@art('gpu_plate', 640, 288, metal=.25)
def _(c):       # 显卡背板
    c.grad(0, 0, 640, 288, ['#565E82', '#444B70'])
    c.poly([(0, 0), (180, 0), (60, 288), (0, 288)], '#6E7694').poly([(200, 0), (226, 0), (106, 288), (80, 288)], GREEN)
    c.text(430, 116, 'HX-980', 92, '#F4F7FF', 'sb', stroke=1).text(430, 192, '海芯图形 · 初代', 34, '#C9D6F6', 'sb', sp=4)
    for i in range(5):
        c.line([(560 + i * 14, 226), (544 + i * 14, 264)], '#2B3052', 7)


@art('gpu_side', 512, 96, metal=.2)
def _(c):
    c.grad(0, 0, 512, 96, ['#4A5178', '#343A5E']).rect(0, 40, 512, 56, GREEN).rect(148, 14, 364, 82, '#2B3052', r=10).text(256, 47, 'HX-980', 50, '#F4F7FF', 'sb', sp=4)


@art('fanhub', 160, 160, gloss=.5)
def _(c):
    c.rect(0, 0, 160, 160, '#343A5E').ell(80, 80, 72, None, '#DDE3F2').ell(80, 80, 64, None, '#565E82').whale(82, 82, 92, '#F4F7FF', '#C9D6F6', '#343A5E')


@art('kite', 640, 640)
def _(c):       # 风筝面，菱形铺满正方形对角
    c.rect(0, 0, 640, 640, '#FFFFFF')
    M = (320, 256)
    A, B, C_, D = (320, 0), (640, 256), (320, 640), (0, 256)
    c.poly([A, B, M], '#5CB8F2').poly([A, D, M], '#9CCBF1').poly([D, C_, M], '#F79CBA').poly([B, C_, M], '#F2608E')
    for k in (.36, .68):
        for P, q in (((A, B), '#FFFFFF'), ((A, D), '#FFFFFF'), ((D, C_), '#FFFFFF'), ((B, C_), '#FFFFFF')):
            a, b = [np.array(M) * (1 - k) + np.array(p) * k for p in P]
            c.glaze(lambda L: L.line([a, b], q, 9, cap=False), .55)
    c.ell(*M, 104, None, '#FFFFFF').ell(*M, 94, None, '#FFE99E')
    c.whale(322, 262, 150, '#4F6FC0', '#EAF3FF', '#1F2748', spout='#4F6FC0')


@art('poster', 640, 512, gloss=.4)
def _(c):       # 轻音部海报（卷起来看得到下半张）
    c.grad(0, 0, 640, 512, ['#9CCBF1', '#FFE1EA', '#F79CBA'])
    for i in range(12):
        t = i / 12 * 6.2832
        c.glaze(lambda L: L.poly([(420, 200), (420 + 700 * math.cos(t), 200 + 700 * math.sin(t)), (420 + 700 * math.cos(t + .26), 200 + 700 * math.sin(t + .26))], '#FFFFFF'), .45)
    # 吉他
    R = kit.rotm('z', 58)[:2, :2]
    G = lambda P: [tuple(R @ (np.array(p) * .92) + np.array([452, 196])) for p in P]
    c.poly(G([(-11, -210), (11, -210), (13, -30), (-13, -30)]), '#93603F').poly(G([(-18, -262), (18, -262), (14, -206), (-14, -206)]), '#70442F')
    c.blob(G([(-50, -62), (0, -46), (50, -62), (66, -20), (48, 24), (82, 74), (62, 134), (0, 146), (-62, 134), (-82, 74), (-48, 24), (-66, -20)]), '#E8484F', '#33344A', 6)
    c.blob(G([(-22, -30), (40, -36), (34, 40), (54, 92), (6, 88)]), '#FFFFFF')
    for i in (-6, -2, 2, 6):
        c.line(G([(i, -256), (i, 96)]), '#F4F7FF', 1.6)
    c.poly(G([(-24, 92), (24, 92), (24, 106), (-24, 106)]), '#CDD3E3')
    c.rect(34, 246, 206, 306, '#343B68', r=30).text(120, 275, '轻音部', 40, '#FFFFFF', 'sb', sp=2)
    c.text(320, 366, '春日演出', 116, '#FFFFFF', 'eb', stroke=11, sc='#E8547C', sp=6)
    c.rect(0, 436, 640, 512, '#343B68').text(320, 473, '4.18 放学后 · 体育馆', 43, '#FFFFFF', 'sb', sp=2)
    c.petals(18, '#FFFFFF', 7, 13, 5, (0, 0, 640, 300))


@art('letter_front', 512, 352)
def _(c):
    c.rect(0, 0, 512, 352, '#FBF3E2').noise(.015, 50, 6)
    c.rect(408, 26, 488, 122, '#FFFFFF').rect(415, 33, 481, 115, '#9CCBF1').whale(448, 76, 54, '#FFFFFF', '#E6F1FF', '#343B68')
    c.glaze(lambda L: L.ell(388, 92, 42, None, None, '#8A4B5C', 4).ell(388, 92, 32, None, None, '#8A4B5C', 2).text(388, 92, '镜原', 20, '#8A4B5C', 'sb'), .7)
    c.hand(70, 190, '给看得到这封信的你', 34, '#5A4A5E', 9).line([(66, 222), (430, 222)], '#D9C8AE', 2).line([(66, 268), (330, 268)], '#D9C8AE', 2)


@art('env_pink', 512, 352)
def _(c):
    c.grad(0, 0, 512, 352, ['#FFD6E3', '#F9BACF'])
    for y in range(14, 352, 40):
        for x in range(14, 540, 44):
            a = x - (y // 40 % 2) * 22
            P = kit.heart(11)
            c.poly([(a + p, y - q) for p, q in P], '#FFE9F0')


@art('stationery', 384, 288)
def _(c):       # 露出来的信纸
    c.rect(0, 0, 384, 288, '#FFFDFA')
    for y in range(40, 288, 34):
        c.line([(18, y), (366, y)], '#F6C6D6', 2, cap=False)
    c.hand(24, 24, '那个……其实我一直', 27, '#6E5A9A', 3).hand(24, 58, '想跟你说', 27, '#6E5A9A', 8)


@art('nb_cover', 512, 704, gloss=.3)
def _(c):       # 皮面本封面：压纹加烫金
    c.im.paste(REG_IMG('leather', 512, 704), (0, 0))
    c.d = ImageDraw.Draw(c.im)
    for d, col, w in ((26, '#6E3F2C', 7), (28, '#C08A5E', 2)):
        c.rect(d, d, 512 - d, 704 - d, None, col, w, r=22)
    for i in range(34, 680, 15):
        for x in (15, 497):
            c.line([(x, i), (x, i + 8)], '#F2D3A0', 3.2)
    for i in range(34, 490, 15):
        for y in (15, 689):
            c.line([(i, y), (i + 8, y)], '#F2D3A0', 3.2)
    x, y, r = 256, 322, 104
    for i in range(16):
        t = math.radians(i * 22.5)
        u, v = np.array([math.cos(t), math.sin(t)]), np.array([-math.sin(t), math.cos(t)])
        o = np.array([x, y])
        c.blob([o + u * 26, o + u * 66 + v * 12, o + u * r, o + u * 66 - v * 12], None, '#F0C468', 4.5, n=5)
    c.ell(x, y, 24, None, '#F0C468').ell(x, y, r + 15, None, None, '#F0C468', 4)
    for sx in (-1, 1):
        for sy in (-1, 1):
            cx, cy = 256 + sx * 196, 352 + sy * 292
            c.curve([(cx, cy - sy * 60), (cx - sx * 6, cy - sy * 20), (cx - sx * 20, cy - sy * 6), (cx - sx * 60, cy)], '#F0C468', 4).ell(cx - sx * 26, cy - sy * 26, 7, None, '#F0C468')


@art('diary_cover', 512, 704, gloss=.4)
def _(c):
    c.grad(0, 0, 512, 704, ['#D8C8FA', '#C4B0F2', '#F4C3DA'])
    q = np.random.default_rng(14)
    for _ in range(40):
        x, y, r = q.uniform(20, 492), q.uniform(20, 684), q.uniform(3, 8)
        c.poly([(x + a, y - b) for a, b in kit.star(4, r * 1.7, r * .5)], '#FFFFFF')
    c.rect(22, 22, 490, 682, None, '#FFE9A8', 5, r=20).rect(34, 34, 478, 670, None, '#FFE9A8', 2, r=14)
    c.ell(236, 262, 116, None, '#FFF6DC').ell(284, 236, 106, None, '#CDBBF5')
    for x, y, r in ((320, 200, 24), (352, 290, 15), (290, 300, 10)):
        c.poly([(x + a, y - b) for a, b in kit.star(5, r, r * .46)], '#FFF6DC')
    c.text(256, 500, 'DIARY', 76, '#FFFFFF', 'eb', sp=9).text(256, 566, '不许偷看', 34, '#FFFFFF', 'sb', sp=8)


@art('balloon', 640, 640, gloss=1.)
def _(c):
    c.rect(0, 0, 640, 640, '#F2608E').grad(0, 0, 640, 640, ['#FF9DBC', '#F56A95', '#D9487C'])
    c.whale(318, 356, 330, '#FFFFFF', '#FFE1EA', '#B52E62', spout='#FFFFFF')
    for x, y, r in ((160, 200, 16), (482, 182, 20), (504, 470, 14), (150, 500, 18)):
        c.poly([(x + a, y - b) for a, b in kit.star(5, r, r * .46)], '#FFE1EA')


@art('tool_label', 384, 176)
def _(c):
    c.rect(0, 0, 384, 176, '#FFD54F')
    for x in range(-40, 420, 44):
        c.poly([(x, 24), (x + 22, 24), (x + 40, 0), (x + 18, 0)], '#33344A').poly([(x, 176), (x + 22, 176), (x + 40, 152), (x + 18, 152)], '#33344A')
    c.text(192, 72, '维修部', 58, '#33344A', 'sb', sp=10).text(192, 122, '用完请放回原处', 26, '#33344A', 'sb')


@art('cam_plate', 384, 80, metal=.5)
def _(c):
    c.grad(0, 0, 384, 80, ['#F2F5FD', '#CDD6EA']).text(192, 39, 'KAGAMI', 50, '#33344A', 'eb', sp=10)


@art('lens_ring', 768, 56)
def _(c):
    c.rect(0, 0, 768, 56, '#33344A')
    for k in range(3):
        c.text(k * 256 + 128, 27, 'KAGAMI 50mm 1:1.8', 23, '#F4F7FF', 'sb')


@art('focus_ring', 768, 72)
def _(c):
    c.rect(0, 0, 768, 72, '#33344A')
    for i, t in enumerate(('0.5', '0.7', '1', '1.5', '2', '3', '5', '10', '∞', '0.5', '0.7', '1')):
        c.text(i * 64 + 32, 26, t, 27, '#FFD54F' if i % 2 else '#F4F7FF', 'sb')
        c.line([(i * 64 + 32, 50), (i * 64 + 32, 68)], '#F4F7FF', 3, cap=False).line([(i * 64 + 64, 58), (i * 64 + 64, 68)], '#9FA7C0', 2, cap=False)


@art('fish_tag', 160, 112, metal=.7)
def _(c):
    c.grad(0, 0, 160, 112, ['#FFF0B8', '#F6C95C', '#DFA13E']).text(84, 56, '小八', 42, '#7A4420', 'sb')


# ---------------------------------------------------------------- 神社和秘密

@art('ema', 704, 496)
def _(c):       # 绘马正面
    grain(c, '#EFCF9E', '#D6A86F', '#FBE6C2', 11, 18)
    c.glaze(lambda L: L.ell(486, 236, 150, 150, '#E8484F'), .9)
    for i in range(4):
        P = [(x, 388 + i * 24 + 9 * math.sin(x / 38 + i * 1.4)) for x in range(312 + i * 14, 705, 8)]
        c.glaze(lambda L: L.line(P, '#3A64CC', 9, cap=False), .75)
    c.whale(470, 262, 300, '#3C4F9A', '#FDF6E8', '#1F2748', spout='#FDF6E8')
    c.vtext(118, 170, '合格', 106, '#33344A', 'eb', 1.12).vtext(224, 196, '祈愿', 72, '#33344A', 'eb', 1.14)
    c.hand(58, 430, '想多久都可以', 38, '#7A3A2E', 3, stroke=1)
    c.petals(9, '#F79CBA', 9, 15, 21, (280, 30, 690, 380))


@art('omikuji', 320, 896)
def _(c):
    c.rect(0, 0, 320, 896, '#FFFBF0').noise(.012, 60, 8)
    c.rect(14, 14, 306, 882, None, '#D8404C', 6).rect(26, 26, 294, 870, None, '#D8404C', 2)
    c.rect(26, 26, 294, 104, '#D8404C').text(160, 64, '镜原神社', 42, '#FFFBF0', 'eb', sp=8)
    c.text(160, 146, '第 零 签', 36, '#33344A', 'eb').line([(50, 178), (270, 178)], '#D8404C', 2)
    c.text(160, 268, '大', 124, '#D8404C', 'eb').text(160, 404, '吉', 124, '#D8404C', 'eb')
    c.line([(50, 488), (270, 488)], '#D8404C', 2)
    for i, t in enumerate(('失物　会自己回来', '远行　凌晨三点吉', '学业　慢慢想就好', '等人　已经在路上', '愿望　说出口才算')):
        c.text(160, 530 + i * 52, t, 26, '#33344A', 'er', stroke=.4)
    c.sakura(160, 826, 32, '#F79CBA', '#D8404C')


@art('fox', 768, 912)
def _(c):       # 狐面正面投影
    c.grad(0, 0, 768, 912, ['#FFFFFF', '#FFFDFA', '#F4EEF6'])
    R_ = '#E23B47'
    G = '#F0B94A'
    m = 384
    for s in (-1, 1):
        X = lambda P: [(m + s * a, b) for a, b in P]
        # 耳里
        c.blob(X([(196, 300), (170, 190), (212, 76), (262, 20), (296, 130), (292, 226), (258, 290)]), R_)
        c.blob(X([(208, 288), (196, 196), (232, 104), (258, 66), (276, 140), (272, 222), (246, 278)]), '#F9A9B4')
        # 眼：上挑的狐眼，红眼影金边
        c.blob(X([(70, 500), (120, 442), (196, 408), (290, 372), (270, 436), (214, 486), (140, 512)]), R_)
        c.blob(X([(88, 494), (134, 452), (204, 426), (262, 398), (240, 440), (196, 474), (138, 496)]), '#2A2540')
        c.blob(X([(128, 474), (164, 446), (214, 432), (198, 460), (160, 480)]), G)
        c.brush(X([(300, 356), (316, 318), (312, 286)]), R_, 15)
        c.brush(X([(86, 408), (124, 372), (190, 350)]), R_, 24)
        # 颊纹
        c.brush(X([(318, 520), (252, 540), (196, 574)]), R_, 22)
        c.brush(X([(300, 584), (244, 592), (198, 616)]), R_, 18)
        c.brush(X([(262, 646), (222, 644), (186, 658)]), R_, 14)
        c.ell(m + s * 300, 470, 13, None, G)
    # 额纹
    c.blob([(384, 226), (412, 286), (384, 352), (356, 286)], R_).blob([(384, 256), (398, 288), (384, 322), (370, 288)], G)
    for s in (-1, 1):
        c.brush([(m + s * 34, 336), (m + s * 66, 286), (m + s * 60, 236)], R_, 17)
        c.brush([(m + s * 78, 330), (m + s * 104, 290), (m + s * 102, 252)], G, 11)
    # 鼻和嘴
    c.blob([(338, 654), (384, 636), (430, 654), (414, 694), (384, 712), (354, 694)], '#2A2540').ell(368, 662, 11, 6, '#8E86B8')
    c.line([(384, 708), (384, 748)], '#2A2540', 7).curve([(278, 736), (326, 770), (384, 748), (442, 770), (490, 736)], R_, 14)


@art('foxback', 128, 128)
def _(c):
    c.rect(0, 0, 128, 128, '#F0D9B8').noise(.05, 20, 2)


@art('noteb', 320, 320)
def _(c):       # 发光便签的背面：胶条、淡格子、背面的小字
    c.grad(0, 0, 320, 320, ['#FBC3D5', '#F7AECA'])
    for k in range(80, 320, 30):
        c.line([(0, k), (320, k)], '#F49DBD', 2, cap=False)
    c.rect(0, 0, 320, 56, '#EF8FB2')
    c.hand(34, 118, '背面也有字：', 40, '#7A3A6A', 4, stroke=1.4).hand(34, 178, '记得多喝水。', 40, '#7A3A6A', 7, stroke=1.4)
    c.sakura(252, 262, 34, '#FFE6EE').sakura(196, 284, 18, '#FFE6EE')


@art('strip', 160, 640)
def _(c):       # 风铃短册
    c.grad(0, 0, 160, 640, ['#EAF6FF', '#CFE8FB', '#F9D3E0'])
    c.rect(8, 8, 152, 632, None, '#5CB8F2', 3)
    c.vtext(80, 86, '风过时', 62, '#343B68', 'eb', 1.14).vtext(80, 330, '听见海', 62, '#343B68', 'eb', 1.14)
    c.whale(80, 574, 78, '#5C8FE0', '#FFFFFF', '#343B68')


@art('stonew', 768, 560)
def _(c):       # 小石鲸侧面投影：u=0 是头
    c.grad(0, 0, 768, 560, ['#C3CCE4', '#A6B1D2', '#8892BA']).noise(.05, 46, 13)
    q = np.random.default_rng(15)
    for _ in range(60):       # 凿痕
        x, y, L_ = q.uniform(0, 768), q.uniform(0, 560), q.uniform(12, 34)
        a = q.uniform(-.5, .5)
        c.glaze(lambda L: L.line([(x, y), (x + L_ * math.cos(a), y + L_ * math.sin(a))], q.choice(['#DDE4F5', '#7580A8']), q.uniform(2, 4)), .45, .6)
    for _ in range(150):      # 石头的麻点
        x, y, r = q.uniform(0, 768), q.uniform(0, 560), q.uniform(1.6, 4.2)
        c.glaze(lambda L: L.ell(x, y, r, r * .8, q.choice(['#6F7AA4', '#E3E9F7'])), .5)
    for P in ([(330, 210), (352, 246), (340, 284), (372, 326), (364, 372)], [(352, 246), (392, 262), (420, 300)], [(520, 330), (548, 306), (590, 318), (622, 296)]):      # 裂缝
        c.brush(P, '#616C96', 5, 2, 3)
    c.blob([(-20, 470), (40, 420), (150, 420), (300, 440), (430, 478), (520, 540), (430, 580), (-20, 580)], '#D3DAEC')
    for i in range(5):        # 喉褶
        c.brush([(28 + i * 10, 446 + i * 21), (150, 452 + i * 21), (290 - i * 6, 470 + i * 19)], '#8590B8', 6)
    c.brush([(6, 378), (70, 408), (150, 398), (214, 352)], '#5E6892', 9)
    c.curve([(168, 318), (190, 300), (214, 312)], '#4A5480', 9)     # 眯着的眼
    for x, y, r in ((360, 96, 74), (430, 78, 56), (300, 120, 44), (560, 214, 40), (610, 196, 30)):      # 背上的青苔
        c.blob([(x + r * math.cos(t) * q.uniform(.8, 1.15), y + r * .62 * math.sin(t) * q.uniform(.8, 1.15)) for t in np.arange(0, 6.28, .7)], '#86B35A')
        c.blob([(x - 4 + r * .66 * math.cos(t) * q.uniform(.8, 1.1), y - 6 + r * .36 * math.sin(t) * q.uniform(.8, 1.1)) for t in np.arange(0, 6.28, .8)], '#A9CF72')
    for x, y in ((512, 116), (250, 170), (640, 300)):
        c.sakura(x, y, 17, '#F9C4D5', rot=x)


@art('restw', 384, 288, gloss=1.)
def _(c):       # 釉面小鲸侧面投影
    c.grad(0, 0, 384, 288, ['#8FC6F6', '#5FA2EA', '#4B8AE0'])
    c.blob([(-20, 196), (60, 190), (150, 196), (230, 222), (290, 262), (300, 310), (-20, 310)], '#FFFFFF')
    for i in range(3):
        c.line([(18, 226 + i * 18), (150 - i * 14, 230 + i * 17)], '#C9DDF4', 4)
    c.ell(92, 158, 9, 12, '#2A2F5A').ell(89, 154, 3.4, 4, '#FFFFFF').ell(110, 184, 13, 7, '#FFB6C8')
    c.curve([(20, 190), (44, 200), (66, 192)], '#2A2F5A', 5)


@art('key_tag', 160, 256, gloss=.2)
def _(c):
    grain(c, '#EBC793', '#CF9E65', '#F7DDB2', 6, 12)
    c.rect(6, 6, 154, 250, None, '#93603F', 4, r=12).crest(80, 150, 52, '#93603F', '#F3D9AE')


@art('keycard', 640, 404, gloss=.9)
def _(c):
    c.grad(0, 0, 640, 404, ['#FFFFFF', '#E3ECF9'])
    c.poly([(400, 0), (640, 0), (640, 404), (260, 404)], '#343B68').poly([(372, 0), (400, 0), (260, 404), (232, 404)], GREEN)
    c.poly([(420, 0), (430, 0), (290, 404), (280, 404)], '#5C6AA8')
    c.text(36, 60, '通行证', 60, '#343B68', 'sb', 'lm', sp=4).text(38, 110, '共生计划', 28, '#3FBF7F', 'sb', 'lm', sp=4)
    c.rect(38, 160, 128, 232, '#F2C75E', r=10).rect(38, 184, 128, 190, '#B98532').rect(38, 204, 128, 210, '#B98532').rect(76, 160, 82, 232, '#B98532').rect(66, 180, 100, 214, '#F2C75E', '#B98532', 4, r=5)
    c.text(38, 288, '权限 3 级', 30, '#343B68', 'sb', 'lm').text(38, 338, 'No. 0408-0300', 23, '#7C88B0', 'mb', 'lm')
    c.whale(500, 190, 170, '#FFFFFF', '#CFE1F8', '#343B68')
    for i in range(3):
        c.ell(500, 330, 20 + i * 18, 20 + i * 18, None, '#7FE3B0', 6)
    c.rect(400, 332, 600, 404, '#343B68').ell(500, 330, 7, None, '#7FE3B0')


@art('zero_front', 896, 480)
def _(c):       # 第零号车票
    c.rect(0, 0, 896, 480, '#EAF7EE').noise(.015, 60, 5)
    for i in range(-8, 26):
        for j in range(4):
            y = 60 + j * 120
            c.glaze(lambda L: L.curve([(i * 40, y + 60), (i * 40 + 20, y - 10), (i * 40 + 40, y + 60)], '#7FD9A8', 3), .4)
    c.rect(0, 0, 896, 84, '#1F5F48').text(40, 41, '镜原市电', 42, '#D6FFE6', 'eb', 'lm', sp=6).text(856, 41, '单程', 36, '#8CFFB8', 'sb', 'rm', sp=6)
    c.text(52, 206, '镜原', 100, '#1E3B36', 'eb', 'lm').text(844, 206, '？？？', 92, '#1E3B36', 'eb', 'rm')
    c.line([(300, 210), (520, 210)], '#3FBF7F', 12, cap=False).poly([(514, 178), (570, 210), (514, 242)], '#3FBF7F')
    c.text(420, 168, '凌晨 3:00 发车', 27, '#1F7A50', 'sb')
    c.line([(40, 284), (856, 284)], '#1F5F48', 4, cap=False)
    c.rect(52, 312, 400, 440, '#1F5F48', r=12).text(226, 374, '第零号', 82, '#B8FFD6', 'eb', sp=8)
    c.text(440, 338, '限本人 · 限本次维护时刻', 31, '#1E3B36', 'sb', 'lm').text(440, 386, '下车前请勿关闭手机', 31, '#1E3B36', 'sb', 'lm').text(440, 430, '00000', 32, '#D8404C', 'mb', 'lm', sp=8)


@art('zero_back', 448, 240)
def _(c):
    c.rect(0, 0, 448, 240, '#1F5F48').whale(224, 116, 220, '#8CFFB8', '#D6FFE6', '#1F5F48')


@art('coin_f', 512, 512, metal=1.)
def _(c):       # 纪念币正面：城市与水中倒影
    c.rect(0, 0, 512, 512, '#F4B844').ell(256, 256, 250, None, '#FFD76E')
    c.ell(256, 256, 196, None, '#F0AE3E').ell(256, 256, 188, None, '#FFF0B4')
    m = Cv(512, 512, '#FFF0B4')
    m.grad(0, 60, 512, 256, ['#FFF8D8', '#FFE48A'])
    m.ell(330, 176, 42, None, '#FFFFFF')
    m.skyline(256, '#E09A34', 7, 40, 120, 26, 46, '#FFF3C0')
    tw = '#B26E1E'          # 镜原塔：四脚、塔身、两层观景台、天线
    m.poly([(218, 256), (243, 158), (269, 158), (294, 256), (277, 256), (264, 206), (248, 206), (235, 256)], tw)
    m.rect(226, 214, 286, 222, tw).poly([(246, 160), (251, 106), (261, 106), (266, 160)], tw)
    m.rect(231, 144, 281, 163, tw, r=8).rect(238, 150, 274, 156, '#FFE48A', r=3).rect(241, 103, 271, 115, tw, r=5)
    m.poly([(253, 104), (256, 62), (259, 104)], tw)
    m.grad(0, 256, 512, 460, ['#F2BD55', '#D98F30'])
    A = np.asarray(m.im)[:, :].copy()
    h = 256 * SS
    refl = A[h - 150 * SS:h][::-1]
    A[h:h + 150 * SS] = np.uint8(refl * .55 + np.array(rgb('#E8A542')) * .45)
    m.im = Image.fromarray(A)
    m.d = ImageDraw.Draw(m.im)
    m.rect(0, 252, 512, 258, '#A8641E')
    for i, y in enumerate((280, 304, 332, 364, 400)):
        m.glaze(lambda L: L.line([(256 - 150 + i * 14, y), (256 - 30, y)], '#FFF6D0', 5).line([(256 + 20, y + 8), (256 + 140 - i * 12, y + 8)], '#FFF6D0', 5), .75)
    mask = Image.new('L', m.im.size, 0)
    ImageDraw.Draw(mask).ellipse([(256 - 180) * SS, (256 - 180) * SS, (256 + 180) * SS, (256 + 180) * SS], fill=255)
    c.im.paste(m.im, (0, 0), mask)
    c.d = ImageDraw.Draw(c.im)
    c.ell(256, 256, 184, None, None, '#B8741F', 7)
    for i, ch in enumerate('镜原纪念币'):
        t = math.radians(-90 + (i - 2) * 21)
        c.text(256 + 218 * math.cos(t), 256 + 218 * math.sin(t), ch, 43, '#8A4B14', 'sb', rot=-math.degrees(t) - 90)
    for i, ch in enumerate('MMXXVI'):
        t = math.radians(90 - (i - 2.5) * 11)
        c.text(256 + 219 * math.cos(t), 256 + 219 * math.sin(t), ch, 30, '#8A4B14', 'sb', rot=90 - math.degrees(t))
    for t in (10, 170, 28, 152):
        c.sakura(256 + 218 * math.cos(math.radians(t)), 256 + 218 * math.sin(math.radians(t)), 15, '#B8741F', '#FFE48A', t)


@art('coin_b', 384, 384, metal=1.)
def _(c):
    c.rect(0, 0, 384, 384, '#F4B844').ell(192, 192, 188, None, '#FFD76E').ell(192, 192, 150, None, '#F0AE3E').ell(192, 192, 143, None, '#FFE79A')
    c.whale(192, 196, 206, '#C97F28', '#FFF3C0', '#7A4420', spout='#C97F28')
    for i in range(40):
        t = i / 40 * 6.2832
        c.ell(192 + 169 * math.cos(t), 192 + 169 * math.sin(t), 5, None, '#B8741F')


# ---------------------------------------------------------------- 宝箱

@art('ship', 512, 352)
def _(c):       # 快递面单
    c.rect(0, 0, 512, 352, '#FFFFFF').rect(4, 4, 508, 348, None, '#33344A', 4)
    c.rect(4, 4, 508, 74, GREEN).whale(60, 42, 70, '#FFFFFF', '#CFF3E0', '#1F7A50', flip=True).text(118, 40, '鲸速达', 42, '#FFFFFF', 'sb', 'lm', sp=4).text(490, 40, '次日达', 28, '#FFFFFF', 'sb', 'rm')
    c.text(22, 108, '收件人　拆开它的人', 28, '#33344A', 'sb', 'lm').text(22, 150, '地　址　镜原市 你脚下', 28, '#33344A', 'sb', 'lm').text(22, 192, '内　容　猜猜看', 28, '#33344A', 'sb', 'lm')
    c.line([(4, 220), (508, 220)], '#33344A', 3, cap=False).barcode(24, 238, 350, 320, '#33344A', 12)
    c.rect(376, 236, 488, 330, None, '#E8484F', 5, r=8).text(432, 266, '易碎', 34, '#E8484F', 'sb').text(432, 306, '轻放', 34, '#E8484F', 'sb')


@art('marks', 384, 192)
def _(c):       # 纸箱印刷标记，底色同纸板
    c.im.paste(REG_IMG('card', 384, 192, crop=True), (0, 0))
    c.d = ImageDraw.Draw(c.im)
    K = '#8A5A34'
    for k in (0, 1):
        x = 66 + k * 0
    c.rect(20, 30, 116, 162, None, K, 7, r=8)
    for x in (48, 88):
        c.line([(x, 130), (x, 74)], K, 10, cap=False).poly([(x - 18, 78), (x + 18, 78), (x, 48)], K)
    c.line([(32, 146), (104, 146)], K, 8, cap=False)
    c.rect(144, 30, 240, 162, None, K, 7, r=8)
    c.poly([(166, 48), (218, 48), (212, 90), (199, 104), (199, 136), (214, 146), (170, 146), (185, 136), (185, 104), (172, 90)], K)
    c.rect(268, 30, 364, 162, None, K, 7, r=8)
    c.brush([(286, 92), (296, 62), (316, 54), (336, 62), (346, 92)], K, 14, tip=.02).line([(316, 58), (316, 130)], K, 7).curve([(316, 130), (324, 144), (334, 132)], K, 7)
    c.poly([(286, 92), (346, 92), (330, 82), (316, 90), (302, 82)], K)


@art('tape', 512, 96, gloss=.8)
def _(c):
    c.rect(0, 0, 512, 96, '#F2D08A').glaze(lambda L: L.rect(0, 0, 512, 18, '#FFF2CC'), .8)
    for k in (0, 256):
        c.text(k + 128, 50, '鲸速达 易碎', 36, '#E8484F', 'sb', sp=2)


@art('hazard', 512, 48)
def _(c):
    c.rect(0, 0, 512, 48, '#FFD54F')
    for x in range(-64, 576, 64):
        c.poly([(x, 48), (x + 32, 48), (x + 64, 0), (x + 32, 0)], '#33344A')


@art('dial', 320, 320, metal=.5)
def _(c):       # 保险箱转盘
    c.rect(0, 0, 320, 320, '#CDD6EA').ell(160, 160, 158, None, '#F4F7FE').ell(160, 160, 150, None, '#33344A')
    for i in range(60):
        t = math.radians(i * 6)
        a = 146 if i % 5 else 146
        b = 134 if i % 5 else 122
        c.line([(160 + a * math.sin(t), 160 - a * math.cos(t)), (160 + b * math.sin(t), 160 - b * math.cos(t))], '#F4F7FE', 2.4 if i % 5 else 4.5, cap=False)
    for i in range(12):
        t = math.radians(i * 30)
        c.text(160 + 103 * math.sin(t), 160 - 103 * math.cos(t), str(i * 5), 23, '#FFD54F' if i == 0 else '#F4F7FE', 'sb')
    c.ell(160, 160, 78, None, '#565E82')


@art('safe_plate', 384, 128, metal=.4)
def _(c):
    c.grad(0, 0, 384, 128, ['#FFF0B8', '#F2C75E', '#D99C3A']).rect(6, 6, 378, 122, None, '#8A5A24', 4, r=8)
    c.text(192, 48, '镜原信用金库', 38, '#6E4420', 'eb', sp=3).text(192, 94, '请勿强行开启', 24, '#6E4420', 'sb', sp=3)


@art('srv', 768, 352, 'glow')
def _(c):       # 服务器箱正面：硬盘位和流量灯
    c.grad(0, 0, 768, 352, ['#414B8A', '#2F376C'])
    q = np.random.default_rng(12)
    for k in range(3):
        y = 16 + k * 110
        c.rect(14, y, 754, y + 100, '#20264C', r=12).rect(14, y, 754, y + 94, '#5661A6', r=12).rect(24, y + 9, 744, y + 85, '#353E76', r=8)
        for i in range(8):
            x = 33 + i * 56
            c.rect(x, y + 15, x + 49, y + 79, '#242A54', r=6).rect(x + 4, y + 18, x + 45, y + 59, '#6B77C0', r=5).rect(x + 6, y + 20, x + 43, y + 26, '#8E9ADB', r=3)
            for j in range(2):
                c.rect(x + 11, y + 34 + j * 11, x + 38, y + 39 + j * 11, '#434D8E', r=2)
            c.rect(x + 5, y + 64, x + 44, y + 73, ['#8CFFB8', '#86F7EA', '#86F7EA', '#8CFFB8', '#FFE27E'][int(q.integers(5))], r=4)
        c.rect(490, y + 15, 736, y + 79, '#1B2146', r=8)
        for i in range(15):
            n = 1 + int(5.4 * abs(math.sin(i * .52 + k * 1.25)))
            for j in range(6):
                x, w = 500 + i * 15.3, y + 66 - j * 9.4
                c.rect(x, w, x + 11.5, w + 7, ('#D9FFF6' if j == n - 1 else '#5FE9DC') if j < n else '#313A72', r=2)


@art('traylight', 384, 256, 'glow')
def _(c):       # 服务器箱底的灯板
    c.grad(0, 0, 384, 256, ['#2C9FA6', '#46C9C4', '#2C9FA6'])
    c.glaze(lambda L: L.ell(192, 128, 150, 92, '#D9FFF6'), .75, 34)
    for i in range(1, 12):
        c.glaze(lambda L: L.line([(i * 32, 0), (i * 32, 256)], '#DFFFF9', 1.6), .5)
    for i in range(1, 8):
        c.glaze(lambda L: L.line([(0, i * 32), (384, i * 32)], '#DFFFF9', 1.6), .5)
    c.whale(192, 134, 128, '#1F8C94', '#B9FFF2', '#0F4F5A')


@art('srv_top', 512, 352, metal=.15)
def _(c):
    c.grad(0, 0, 512, 352, ['#5A64A0', '#434C80'])
    c.rect(24, 24, 488, 328, None, '#2F3560', 6, r=18)
    c.text(256, 262, 'NODE 03', 50, '#C9D6F6', 'sb', sp=8)


# ---------------------------------------------------------------- 自发光

@art('scr_phone', 384, 480, 'glow')
def _(c):       # 翻盖机屏幕上的求助帖
    c.grad(0, 0, 384, 480, ['#DFF6FF', '#BFE9FF'])
    c.rect(0, 0, 384, 54, '#3FBF7F').text(18, 27, '镜原论坛', 28, '#FFFFFF', 'sb', 'lm').text(368, 27, '03:00', 26, '#FFFFFF', 'mb', 'rm')
    c.rect(16, 74, 96, 116, '#E8484F', r=8).text(56, 94, '求助', 29, '#FFFFFF', 'sb')
    c.text(110, 95, '有人在吗？', 38, '#1E2A5A', 'sb', 'lm')
    c.rect(16, 136, 368, 326, '#FFFFFF', r=12)
    c.text(34, 170, '能看到这条的话，', 32, '#33406E', 'sb', 'lm').text(34, 220, '请回复我。', 32, '#33406E', 'sb', 'lm').text(34, 270, '什么都行。', 32, '#33406E', 'sb', 'lm')
    c.text(350, 304, '楼主', 22, '#8A92B2', 'sb', 'rm')
    c.text(20, 356, '回复 0', 28, '#33406E', 'sb', 'lm')
    c.rect(16, 388, 266, 450, '#FFFFFF', '#3FBF7F', 5, r=12).rect(34, 402, 39, 436, '#1E2A5A')
    c.rect(280, 388, 368, 450, '#3FBF7F', r=12).text(324, 418, '发送', 30, '#FFFFFF', 'sb')


@art('scr_rec', 320, 160, 'glow')
def _(c):       # 录音笔液晶
    c.rect(0, 0, 320, 160, '#C9FFE0').ell(34, 34, 13, None, '#E8484F').text(58, 34, 'REC', 34, '#14473A', 'mb', 'lm').text(306, 34, '00:47', 40, '#14473A', 'mb', 'rm')
    q = np.random.default_rng(47)
    for i, x in enumerate(range(16, 308, 11)):
        h = 8 + 38 * abs(math.sin(i * .55)) * q.uniform(.45, 1)
        c.rect(x, 108 - h, x + 6, 108 + h, '#1F7A50', r=3)


@art('note', 512, 512, 'glow')
def _(c):       # 发光便签
    c.grad(0, 0, 512, 512, ['#FFF59A', '#FFE95E'])
    c.rect(0, 0, 512, 78, '#FFD84A')
    c.hand(48, 160, '今天也要', 66, '#4A3A78', 2, stroke=2.2).hand(48, 252, '好好吃饭！', 66, '#4A3A78', 5, stroke=2.2)
    c.whale(196, 392, 190, '#5B7BE0', '#FFFFFF', '#2A2F5A', spout='#5B7BE0')
    for x, d in ((366, 0), (396, -10), (426, 0)):       # 热气
        c.curve([(x, 350 + d), (x - 8, 338 + d), (x + 7, 324 + d), (x - 1, 310 + d)], '#4A3A78', 5)
    c.line([(424, 404), (494, 352)], '#4A3A78', 13).line([(424, 404), (494, 352)], '#C98A4E', 5).line([(432, 418), (502, 372)], '#4A3A78', 13).line([(432, 418), (502, 372)], '#C98A4E', 5)      # 筷子
    c.blob([(338, 424), (346, 396), (366, 376), (396, 368), (426, 376), (446, 396), (454, 424)], '#FFFFFF', '#4A3A78', 5)
    for x, y, a in ((366, 402, .5), (384, 388, -.4), (402, 398, .3), (420, 390, -.6), (432, 406, .6), (386, 410, -.2)):       # 米粒
        c.line([(x - 5 * math.cos(a), y - 5 * math.sin(a)), (x + 5 * math.cos(a), y + 5 * math.sin(a))], '#CFC8E4', 4)
    c.rect(374, 470, 418, 484, '#D9477A', '#4A3A78', 5)
    c.poly([(326, 420), (466, 420), (456, 446), (434, 466), (396, 474), (358, 466), (336, 446)], '#F2608E', '#4A3A78', 5).line([(336, 432), (456, 432)], '#FFC2D6', 6)
    c.sakura(396, 454, 13, '#FFE6EE')


@art('hud', 384, 256, 'glow')
def _(c):       # 服务器箱小屏
    c.rect(0, 0, 384, 256, '#0F3B3A')
    for i in range(0, 384, 24):
        c.line([(i, 0), (i, 256)], '#155250', 1.5, cap=False).line([(0, i), (384, i)], '#155250', 1.5, cap=False)
    c.text(24, 36, '缓存节点 03', 32, '#B8FFE0', 'sb', 'lm').ell(350, 36, 11, None, '#8CFFB8')
    q = np.random.default_rng(8)
    y = 190
    P = []
    for x in range(20, 366, 14):
        y = np.clip(y + q.uniform(-34, 30), 84, 208)
        P.append((x, y))
    c.glaze(lambda L: L.poly(P + [(P[-1][0], 226), (P[0][0], 226)], '#3FBF7F'), .45)
    c.line(P, '#8CFFB8', 6).text(24, 238, '未读内容 1', 22, '#B8FFE0', 'sb', 'lm')


@art('glyph', 512, 64, 'glow')
def _(c):       # 信标核心外圈的字符带
    c.rect(0, 0, 512, 64, '#1E5F66')
    q = np.random.default_rng(99)
    for i in range(16):
        x = 16 + i * 32
        for j in range(4):
            if q.random() < .72:
                c.rect(x - 11, 8 + j * 13, x - 11 + q.choice([8, 14, 22]), 15 + j * 13, q.choice(['#B8FFF2', '#7FF0E6', '#8CD8FF']), r=2)


@art('core', 256, 256, 'glow')
def _(c):       # 晶体内芯：中心亮
    for i, r in enumerate(np.linspace(182, 0, 50)):
        c.ell(128, 128, r, None, mix('#3FBFE0', '#FFFFFF', (i / 49) ** 1.3))


@art('keypad', 192, 256, 'glow')
def _(c):
    c.rect(0, 0, 192, 256, '#1C3F52')
    for i, t in enumerate('123456789*0#'):
        x, y = 34 + i % 3 * 62, 36 + i // 3 * 62
        c.rect(x - 25, y - 25, x + 25, y + 25, '#4FC7D9', r=8).text(x, y - 2, t, 32, '#FFFFFF', 'sb')


# ---------------------------------------------------------------- 镂空

@art('chime_paint', 768, 256, 'cut')
def _(c):       # 风铃玻璃上的金鱼、水波和小鲸
    for k in (0, 384):
        for i in range(3):
            P = [(k + x, 212 + i * 15 + 6 * math.sin(x / 384 * 6.2832 * 4 + i * 1.2)) for x in range(0, 385, 6)]
            c.line(P, ['#5CB8F2', '#8CCBF5', '#5CB8F2'][i], 6.5, cap=False)
        # 金鱼
        o = np.array([k + 120, 120])
        c.blob([o + p for p in np.array([(-66, 0), (-40, -28), (4, -32), (36, -10), (44, 2), (36, 14), (2, 30), (-42, 24)])], '#F0483E')
        c.blob([o + p for p in np.array([(34, 0), (70, -40), (112, -48), (96, -8), (118, 26), (76, 28)])], '#FF8A6A')
        c.blob([o + p for p in np.array([(-14, -28), (10, -56), (34, -44), (22, -22)])], '#FF8A6A').blob([o + p for p in np.array([(-16, 24), (-4, 48), (16, 40), (8, 24)])], '#FF8A6A')
        c.ell(*(o + (-46, -5)), 7, None, '#FFFFFF').ell(*(o + (-47, -5)), 4.2, None, '#2A2540').ell(*(o + (-20, 2)), 13, 9, '#FFD54F')
        for x, y, r in ((300, 150, 13), (330, 110, 9), (292, 88, 7), (340, 172, 6)):
            c.ell(k + x, y, r, None, None, '#5CB8F2', 4)


@art('leaf_cut', 128, 256, 'cut')
def _(c):
    c.blob([(64, 250), (22, 178), (18, 96), (64, 4), (110, 96), (106, 178)], '#4FA84A')
    c.line([(64, 246), (64, 20)], '#8AD67E', 4)


# ---------------------------------------------------------------- 装箱

_cache = {}


def REG_IMG(name, w, h, crop=False):
    """把另一个区域画出来当底图。"""
    if name not in _cache:
        r = REG[name]
        c = Cv(r['w'], r['h'])
        r['fn'](c)
        _cache[name] = c.im
    im = _cache[name]
    if crop:
        return im.crop((40, 40, 40 + w * SS, 40 + h * SS))
    return im.resize((w * SS, h * SS), Image.LANCZOS)


def pack(items, W, H):
    """MaxRects 装箱（短边贴合优先）。返回 {名字:(x,y)} 或 None。"""
    free, pos = [(0, 0, W, H)], {}
    for n, w, h in sorted(items, key=lambda q: (-max(q[1], q[2]), -q[1] * q[2], q[0])):
        w, h = w + 2 * PAD, h + 2 * PAD
        best = None
        for x, y, fw, fh in free:
            if w <= fw and h <= fh:
                k = (min(fw - w, fh - h), max(fw - w, fh - h), y, x)
                if best is None or k < best:
                    best = k
        if best is None:
            return None
        y, x = best[2], best[3]
        pos[n] = (x + PAD, y + PAD)
        nf = []
        for r in free:
            rx, ry, rw, rh = r
            if x >= rx + rw or x + w <= rx or y >= ry + rh or y + h <= ry:
                nf.append(r)
                continue
            if x > rx:
                nf.append((rx, ry, x - rx, rh))
            if x + w < rx + rw:
                nf.append((x + w, ry, rx + rw - x - w, rh))
            if y > ry:
                nf.append((rx, ry, rw, y - ry))
            if y + h < ry + rh:
                nf.append((rx, y + h, rw, ry + rh - y - h))
        free = [r for i, r in enumerate(nf) if not any(j != i and q[0] <= r[0] and q[1] <= r[1] and q[0] + q[2] >= r[0] + r[2] and q[1] + q[3] >= r[1] + r[3]
                                                      and (q != r or j < i) for j, q in enumerate(nf))]
    return pos


def fit(items, sizes):
    for W, H in sizes:
        p = pack(items, W, H)
        if p:
            return p, W, H
    return None


SIZES = [(512, 512), (1024, 512), (1024, 1024), (2048, 1024), (2048, 2048)]


def draw(n):
    r = REG[n]
    mode = 'RGBA' if r['page'] == 'cut' else 'RGB'
    c = Cv(r['w'], r['h'], mode=mode)
    r['fn'](c)
    im = c.out()
    return bleed(im) if mode == 'RGBA' else im       # 透明处填邻近颜色，避免白边


def draw_all(cache=None, jobs=4):
    """并行画全部区域。cache 给目录时，源码没变的区域直接读缓存（只在调试时用）。"""
    import hashlib
    import inspect
    import multiprocessing as mp
    base = inspect.getsource(Cv) + inspect.getsource(REG_IMG) + repr((SS, PAL, GLOW, FAMILY)) + inspect.getsource(ramp)
    done, todo, keys = {}, [], {}
    for n, r in REG.items():
        dep = ''.join(inspect.getsource(REG[k]['fn']) for k in ('card', 'leather')) if 'REG_IMG(' in inspect.getsource(r['fn']) else ''
        keys[n] = hashlib.sha1((base + dep + inspect.getsource(r['fn']) + repr((r['w'], r['h']))).encode()).hexdigest()
        f = cache and Path(cache) / (keys[n] + '.npy')
        if f and f.exists():
            done[n] = np.load(f)
        else:
            todo.append(n)
    if todo:
        todo.sort(key=lambda n: -REG[n]['w'] * REG[n]['h'])
        with mp.get_context('fork').Pool(jobs) as pool:
            for n, im in zip(todo, pool.imap(draw, todo, 1)):
                done[n] = im
                if cache:
                    Path(cache).mkdir(parents=True, exist_ok=True)
                    np.save(Path(cache) / (keys[n] + '.npy'), im)
    return done


def build(outdir, cache=None):
    """画全部区域，写 tex/*.png，返回 atlas 字典。"""
    ims = draw_all(cache)
    outdir = Path(outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    groups = {}
    for n, r in REG.items():
        groups.setdefault(r['page'], []).append((n, r['w'], r['h']))
    layout = {}
    for g in ('paint', 'glow', 'cut'):
        p, W, H = fit(groups[g], SIZES)
        layout[g] = (p, W, H)
    # 印刷品分多页：按高度依次塞满一页再开下一页
    todo = sorted(groups['print'], key=lambda q: (-q[2], -q[1], q[0]))
    k = 1
    while todo:
        page = []
        rest = []
        for it in todo:
            if pack(page + [it], 2048, 2048):
                page.append(it)
            else:
                rest.append(it)
        p, W, H = fit(page, SIZES)
        layout[f'print{k}'] = (p, W, H)
        todo, k = rest, k + 1
    atlas = dict(pages={}, regs={}, cells={}, glows={})
    fx = {}
    for g, (pos, W, H) in layout.items():
        mode = 'RGBA' if g == 'cut' else 'RGB'
        A = np.zeros((H, W, 4 if g == 'cut' else 3), np.uint8)
        if g != 'cut':
            A[:] = 200
        F = np.zeros((H // 4, W // 4, 2), np.uint8)
        for n, (x, y) in pos.items():
            r = REG[n]
            im = np.pad(ims[n], ((PAD, PAD), (PAD, PAD), (0, 0)), 'edge')
            A[y - PAD:y + r['h'] + PAD, x - PAD:x + r['w'] + PAD] = im
            F[(y - PAD) // 4:(y + r['h'] + PAD) // 4, (x - PAD) // 4:(x + r['w'] + PAD) // 4] = [int(q * 255) for q in r['fx']]
            atlas['regs'][n] = [g, x, y, r['w'], r['h']]
        if g == 'paint':
            x0, y0 = pos['_palette']
            for i, (n, col, f, gl, m) in enumerate(cells()):
                x, y = x0 + i % CN * CW, y0 + i // CN * CH
                F[y // 4:(y + CH) // 4, x // 4:(x + CW) // 4] = [int(gl * 255), int(m * 255)]
                atlas['cells'][n] = [(x + CW / 2) / W, 1 - (y + CH) / H, CH / H, f]
        if g == 'glow':
            x0, y0 = pos['_glows']
            for i, n in enumerate(GLOW):
                atlas['glows'][n] = [(x0 + i * CW + CW / 2) / W, 1 - (y0 + CH) / H, CH / H]
        Image.fromarray(A, mode).save(outdir / f'qi_{g}.png', optimize=True)
        fx[g] = F
        atlas['pages'][g] = [f'qi_{g}.png', W, H]
    return atlas, fx


def bleed(im):
    from scipy import ndimage
    a = im[..., 3] > 8
    if a.all() or not a.any():
        return im
    idx = ndimage.distance_transform_edt(~a, return_distances=False, return_indices=True)
    out = im.copy()
    out[..., :3] = im[..., :3][tuple(idx)]
    return out


GLASS = dict(M_Qi_Glass=('#EAF6FF', '#C4CCF0', .26), M_Qi_GlassGreen=('#6FF0A8', '#3FBF9A', .52), M_Qi_GlassBlue=('#7CCBFF', '#5C8CF0', .52),
             M_Qi_GlassGold=('#FFDC6A', '#F0A052', .55), M_Qi_GlassPink=('#FFB4CF', '#D88CE0', .55), M_Qi_GlassTeal=('#9CF0F0', '#6CB4E8', .34))


def materials(atlas):
    """materials.json 的内容。"""
    M = {}
    for f, (n, sh) in FAMILY.items():
        M[n] = dict(kind='opaque', color='#FFFFFF', shade=sh, tex='qi_paint.png', night=0)
    M['M_Qi_Paint'] = dict(kind='opaque', color='#FFFFFF', shade='#C2A4BE', tex='qi_paint.png', night=0)
    for g in atlas['pages']:
        if g.startswith('print'):
            M['M_Qi_P' + g[1:]] = dict(kind='opaque', color='#FFFFFF', shade='#B9ACD8', tex=f'qi_{g}.png', night=0)
    M['M_Qi_Glow'] = dict(kind='lamp', color='#FFFFFF', shade='#FFFFFF', tex='qi_glow.png', night=2.4)
    M['M_Qi_Screen'] = dict(kind='lamp', color='#FFFFFF', shade='#F4F0FF', tex='qi_glow.png', night=1.4)
    M['M_Qi_Cut'] = dict(kind='cutout', color='#FFFFFF', shade='#B9ACD8', tex='qi_cut.png', night=0)
    for n, (c, sh, a) in GLASS.items():
        M[n] = dict(kind='glass', color=c, shade=sh, night=0 if n == 'M_Qi_Glass' else .8, alpha=a)
    return M


class Atlas:
    """给 kit.assemble 用的查询接口。"""

    def __init__(s, d):
        s.d = d

    def cell(s, name, q):
        q = np.asarray(q, float)
        if name in s.d['glows']:
            u, v0, dv = s.d['glows'][name]
            mat = 'M_Qi_Glow'
        elif name.startswith('M_Qi_Glass'):
            return np.stack([np.full(len(q), .5), q], 1), name
        else:
            u, v0, dv, f = s.d['cells'][name]
            mat = FAMILY[f][0]
        return np.stack([np.full(len(q), u), v0 + dv * (.09 + .82 * q)], 1), mat

    def region(s, p, uv):
        g, x, y, w, h = s.d['regs'][p.region]
        _, W, H = s.d['pages'][g]
        uv = np.clip(uv, 0, 1)
        if p.flip:
            uv = np.stack([1 - uv[:, 0], uv[:, 1]], 1)
        for _ in range(p.rot % 4):
            uv = np.stack([uv[:, 1], 1 - uv[:, 0]], 1)
        a, b, c, d = p.box
        u = a + (c - a) * uv[:, 0]
        v = b + (d - b) * uv[:, 1]
        px = x + .75 + u * (w - 1.5)
        py = y + h - .75 - v * (h - 1.5)
        mat = 'M_Qi_Glow' if g == 'glow' else 'M_Qi_Cut' if g == 'cut' else 'M_Qi_Paint' if g == 'paint' else 'M_Qi_P' + g[1:]
        return np.stack([px / W, 1 - py / H], 1), mat


if __name__ == '__main__':
    import sys
    a, fx = build(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None)
    print(json.dumps(a['pages']))
