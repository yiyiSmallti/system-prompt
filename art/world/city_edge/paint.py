"""city_edge 的全部贴图，用 PIL/numpy 按手绘的笔触画出来，种子固定。"""
import math
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from scipy import ndimage as ndi
import lib as L
from lib import hexrgb, haze, PAL, PAL_COLS, PAL_ROWS, HAZE_F, HAZE

FONT = None


def font(size, bold=True, serif=False):
    names = (('NotoSerifCJK-Bold.ttc', 'NotoSerifCJK-Black.ttc') if serif else
             ('NotoSansCJK-Bold.ttc', 'NotoSansCJK-Black.ttc') if bold else ('NotoSansCJK-Regular.ttc',))
    roots = ('/usr/share/fonts/opentype/noto', '/usr/share/fonts/noto-cjk', '/Library/Fonts', '/usr/local/share/fonts')
    for n in names:
        for r in roots:
            p = Path(r) / n
            if p.exists():
                return ImageFont.truetype(str(p), int(size), index=2)      # 2 = SC
    for p in ('/System/Library/Fonts/PingFang.ttc', '/System/Library/Fonts/Hiragino Sans GB.ttc'):
        if Path(p).exists():
            return ImageFont.truetype(p, int(size))
    raise SystemExit('缺少中文字体：apt-get install fonts-noto-cjk')


def c8(c, a=255):
    c = hexrgb(c) if isinstance(c, str) else np.asarray(c, float)
    return tuple(int(round(max(0, min(1, x)) * 255)) for x in c[:3]) + (int(a),)


def mix(a, b, t):
    a = hexrgb(a) if isinstance(a, str) else np.asarray(a, float)
    b = hexrgb(b) if isinstance(b, str) else np.asarray(b, float)
    return a * (1 - t) + b * t


class Cv:
    """2 倍超采样画布；mask=True 时同时记录透明度。坐标用成品像素。"""

    def __init__(s, w, h, bg='#FFFFFF', ss=2, mask=False, wrap=True):
        s.w, s.h, s.ss, s.wrap = w, h, ss, wrap
        s.im = Image.new('RGB', (w * ss, h * ss), c8(bg)[:3])
        s.d = ImageDraw.Draw(s.im, 'RGBA')
        s.m = Image.new('L', (w * ss, h * ss), 0) if mask else None
        s.md = ImageDraw.Draw(s.m) if mask else None

    def _p(s, pts, c, a, cut):
        q = [(x * s.ss, y * s.ss) for x, y in pts]
        s.d.polygon(q, fill=c8(c, a))
        if s.md is not None:
            s.md.polygon(q, fill=0 if cut else 255)

    def poly(s, pts, c, a=255, cut=False):
        pts = [(float(x), float(y)) for x, y in pts]
        s._p(pts, c, a, cut)
        if s.wrap:
            xs = [p[0] for p in pts]
            if min(xs) < 0:
                s._p([(x + s.w, y) for x, y in pts], c, a, cut)
            if max(xs) > s.w:
                s._p([(x - s.w, y) for x, y in pts], c, a, cut)

    def ell(s, x, y, rx, ry, c, a=255, rot=0.0, n=12):
        t = np.linspace(0, 2 * math.pi, n, endpoint=False)
        px, py = rx * np.cos(t), ry * np.sin(t)
        cs, sn = math.cos(rot), math.sin(rot)
        s.poly(np.stack([x + px * cs - py * sn, y + px * sn + py * cs], 1), c, a)

    def rect(s, x0, y0, x1, y1, c, a=255):
        s.poly(((x0, y0), (x1, y0), (x1, y1), (x0, y1)), c, a)

    def rrect(s, x0, y0, x1, y1, r, c, a=255):
        k = s.ss
        s.d.rounded_rectangle((x0 * k, y0 * k, x1 * k - 1, y1 * k - 1), r * k, fill=c8(c, a))
        if s.md is not None:
            s.md.rounded_rectangle((x0 * k, y0 * k, x1 * k - 1, y1 * k - 1), r * k, fill=255)

    def line(s, x0, y0, x1, y1, w, c, a=255):
        dx, dy = x1 - x0, y1 - y0
        n = math.hypot(dx, dy) or 1
        nx, ny = -dy / n * w / 2, dx / n * w / 2
        s.poly(((x0 + nx, y0 + ny), (x1 + nx, y1 + ny), (x1 - nx, y1 - ny), (x0 - nx, y0 - ny)), c, a)

    def grad(s, x0, y0, x1, y1, stops):
        """竖直渐变填充：stops=[(t,色)...]，t 从上到下。"""
        k = s.ss
        x0, y0, x1, y1 = (int(round(v * k)) for v in (x0, y0, x1, y1))
        t = np.linspace(0, 1, y1 - y0)
        cs = np.array([hexrgb(c) if isinstance(c, str) else c for _, c in stops])
        ts = [q for q, _ in stops]
        a = np.stack([np.interp(t, ts, cs[:, i]) for i in range(3)], 1)
        a = np.broadcast_to((a * 255).round().astype(np.uint8)[:, None], (y1 - y0, x1 - x0, 3))
        s.im.paste(Image.fromarray(np.ascontiguousarray(a)), (x0, y0))
        s.d = ImageDraw.Draw(s.im, 'RGBA')
        if s.md is not None:
            s.md.rectangle((x0, y0, x1 - 1, y1 - 1), fill=255)

    def text(s, x, y, t, size, c, bold=True, serif=False, anchor='mm', stroke=0, sc=None, a=255):
        f = font(size * s.ss, bold, serif)
        s.d.text((x * s.ss, y * s.ss), t, font=f, fill=c8(c, a), anchor=anchor, stroke_width=int(stroke * s.ss),
                 stroke_fill=c8(sc) if sc is not None else None)
        if s.md is not None:
            s.md.text((x * s.ss, y * s.ss), t, font=f, fill=255, anchor=anchor, stroke_width=int(stroke * s.ss))

    def vtext(s, x, y, t, size, c, gap=1.08, **k):
        for i, ch in enumerate(t):
            s.text(x, y + i * size * gap, ch, size, c, **k)

    def fbm(s, amp, scale, seed, band=None):
        """低频明暗起伏（水彩感），只改亮度。"""
        n = L.Noise(seed)
        W, H = s.im.size
        q = 8
        nx = max(1, round(s.w / scale))
        x = np.linspace(0, nx, W // q, endpoint=False)
        y = np.linspace(0, s.h / scale, H // q)
        X, Y = np.meshgrid(x, y)
        t = X / nx
        v = n.fbm(X, Y, 3) * (1 - t) + n.fbm(X - nx, Y, 3) * t        # 左右无缝
        v = np.asarray(Image.fromarray(v.astype(np.float32)).resize((W, H), Image.BICUBIC))
        a = np.asarray(s.im).astype(np.float32)
        a = np.clip(a * (1 + amp * v[..., None]), 0, 255)
        s.im = Image.fromarray(a.astype(np.uint8))
        s.d = ImageDraw.Draw(s.im, 'RGBA')

    def done(s):
        im = s.im.resize((s.w, s.h), Image.LANCZOS)
        if s.m is None:
            return im
        a = np.asarray(s.m.resize((s.w, s.h), Image.BOX)).astype(np.float32) / 255
        rgb = np.asarray(s.im).astype(np.float32)
        ma = (np.asarray(s.m) > 127).astype(np.float32)
        k = s.ss
        r = (rgb * ma[..., None]).reshape(s.h, k, s.w, k, 3).sum((1, 3))
        w = ma.reshape(s.h, k, s.w, k).sum((1, 3))
        col = r / np.maximum(w, 1e-6)[..., None]
        have = w > 0                                        # 透明处用最近的有色像素填满，避免描边
        ix = ndi.distance_transform_edt(~have, return_distances=False, return_indices=True)
        col = col[ix[0], ix[1]]
        out = np.concatenate([col, a[..., None] * 255], -1)
        return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), 'RGBA')


# ================================================================ 版面（像素，原点左上），kit 按它取 UV
SIZE = dict(palette=(512, 1024), strips=(1024, 2048), strips_far=(512, 1024), ground=(2048, 2048), track=(1024, 1024),
            windows=(2048, 1024), windows_far=(1024, 512), detail=(1024, 1024), skyline=(2048, 1024), crown=(2048, 2048),
            leaf=(2048, 1024), signs=(2048, 1024), sea=(2048, 1024), river=(1024, 512), mount=(2048, 1024), paddy=(1024, 512))

STRIPS = {}
_y = 0
for _n, _h in (('roof_navy', 128), ('roof_red', 128), ('roof_green', 128), ('roof_slate', 128), ('roof_brown', 128),
               ('lap_cream', 128), ('lap_blue', 128), ('tile_brick', 128), ('lap_wood', 128), ('cb', 128), ('masonry', 256),
               ('hedge', 128), ('panel', 128), ('corr', 128), ('boards', 128)):
    STRIPS[_n] = (_y, _h)
    _y += _h
assert _y == 2048
GROUND = {}
_y = 0
for _n, _h in (('road', 512), ('walk', 192), ('prom', 256), ('revet', 320), ('grass', 256), ('lattice', 192), ('seawall', 128), ('beach', 192)):
    GROUND[_n] = (_y, _h)
    _y += _h
assert _y == 2048
CROWN = {n: (i * 256, 256) for i, n in enumerate(('sakura', 'sakura_d', 'green', 'green_d', 'pine', 'sakura_m', 'green_m', 'pine_m'))}
MOUNT = {}
_y = 0
for _n, _h in (('floor', 128), ('mid', 320), ('midb', 192), ('far1', 128), ('far2', 128), ('far3', 128)):
    MOUNT[_n] = (_y, _h)
    _y += _h
assert _y == 1024
LEAF_SPR = {}        # 名字 -> (x,y,w,h)
for i in range(4):
    LEAF_SPR['sakura%d' % i] = (i * 256, 0, 256, 256)
    LEAF_SPR['green%d' % i] = (1024 + i * 256, 0, 256, 256)
for i in range(2):
    LEAF_SPR['cedar%d' % i] = (i * 192, 256, 192, 256)
    LEAF_SPR['pinet%d' % i] = (384 + i * 256, 256, 256, 256)
    LEAF_SPR['sakuraf%d' % i] = (896 + i * 256, 256, 256, 256)     # 远处用（带一点天蓝）
    LEAF_SPR['greenf%d' % i] = (1408 + i * 256, 256, 256, 256)
LEAF_SPR['bamboo'] = (1920, 256, 128, 256)
LEAF_STRIP = {'rape': (512, 128), 'tuft': (640, 72), 'bars': (712, 32), 'mesh': (744, 64), 'line': (808, 108), 'lineb': (916, 108)}


def rect_uv(tex, x, y, w, h, inset=1.0):
    W, H = SIZE[tex]
    return ((x + inset) / W, 1 - (y + h - inset) / H, (x + w - inset) / W, 1 - (y + inset) / H)


def strip_uv(tex, y, h, inset=1.0):
    H = SIZE[tex][1]
    return (0.0, 1 - (y + h - inset) / H, 1.0, 1 - (y + inset) / H)


# ================================================================ 各张贴图
def tex_palette():
    W, H = SIZE['palette']
    a = np.zeros((H, W, 3))
    cw, ch = W // PAL_COLS, H // PAL_ROWS
    g = np.linspace(1.035, .955, ch)[:, None, None]
    tint = np.linspace(0, 1, ch)[:, None, None] * np.array((-.004, -.008, .012))
    for i, (n, c) in enumerate(PAL.items()):
        for h in range(8):
            hh = min(h, 5)
            v = haze(c, hh)
            x, y = ((i // PAL_ROWS) * 8 + h) * cw, (i % PAL_ROWS) * ch
            a[y:y + ch, x:x + cw] = np.clip(v * (1 + (g - 1) * (1 - HAZE_F[hh])) + tint, 0, 1)
    return Image.fromarray((a * 255).round().astype(np.uint8))


def _roof(cv, y, h, col, r, rows=12, tile=32, flat=False):
    base = hexrgb(col)
    rh = h / rows
    n = cv.w // tile
    cv.rect(0, y, cv.w, y + h, base)
    for k in range(rows):
        yy = y + k * rh
        off = (k % 2) * tile / 2 if flat else 0
        for i in range(n):
            x = i * tile + off
            t = 1 + (r.random() - .5) * .10
            c = np.clip(base * t + (r.random(3) - .5) * .015, 0, 1)
            if flat:
                cv.rect(x, yy, x + tile, yy + rh, c)
                cv.line(x, yy, x, yy + rh, 1.0, base * .82, 170)
            else:                                          # 圆瓦：左亮右暗
                cv.rect(x, yy, x + tile, yy + rh, c)
                cv.rect(x + tile * .08, yy, x + tile * .34, yy + rh, mix(c, '#FFFFFF', .16), 200)
                cv.rect(x + tile * .72, yy, x + tile, yy + rh, c * .84, 210)
        cv.rect(0, yy + rh * .80, cv.w, yy + rh, base * .74, 200)
        cv.rect(0, yy, cv.w, yy + rh * .16, mix(base, '#FFFFFF', .22), 150)
    cv.rect(0, y, cv.w, y + h * .05, mix(base, '#FFFFFF', .30), 160)


def tex_strips():
    r = np.random.default_rng(11)
    W, H = SIZE['strips']
    cv = Cv(W, H)
    P = PAL
    for n, c in (('roof_navy', '#4A628B'), ('roof_red', '#CC6E57'), ('roof_green', '#86A591'), ('roof_brown', '#9C7461')):
        _roof(cv, *STRIPS[n], c, r)
    _roof(cv, *STRIPS['roof_slate'], '#7B879A', r, rows=10, tile=64, flat=True)
    # 横向挂板
    for n, c in (('lap_cream', '#FBF0DC'), ('lap_blue', '#CFDDEA'), ('lap_wood', '#B98A63')):
        y, h = STRIPS[n]
        cv.grad(0, y, W, y + h, [(0, mix(c, '#FFFFFF', .10)), (1, mix(c, '#BFAECB', .10))])
        rows = 11
        for k in range(rows):
            yy = y + (k + 1) * h / rows
            cv.rect(0, yy - 2.0, W, yy - .4, mix(c, '#8E7FA6', .32), 170)
            cv.rect(0, yy - .4, W, yy + .9, mix(c, '#FFFFFF', .55), 150)
            if n == 'lap_wood':
                for _ in range(26):
                    x = r.random() * W
                    cv.rect(x, yy - h / rows + 2, x + r.uniform(14, 90), yy - h / rows + 2 + r.uniform(1, 2.4), mix(c, '#7A5236', r.uniform(.2, .5)), 90)
        for i in range(4):
            x = (i + .5) * W / 4
            cv.line(x, y, x, y + h, 1.4, mix(c, '#8E7FA6', .30), 150)
    y, h = STRIPS['tile_brick']
    cv.rect(0, y, W, y + h, '#C98C78')
    for k in range(16):
        for i in range(32):
            x = i * 32 + (k % 2) * 16
            c = mix('#CF8672', '#E2A88F', r.random() * .75)
            cv.rect(x + .8, y + k * 8 + .8, x + 31.2, y + k * 8 + 7.2, c)
    # 砌块围墙（约 1.6 米高）
    y, h = STRIPS['cb']
    cv.rect(0, y, W, y + h, '#B7B3B9')
    for k in range(8):
        for i in range(20):
            x = i * 51.2 + (k % 2) * 25.6
            c = mix('#D8D4D2', '#CAC7CB', r.random())
            cv.rect(x + 1, y + k * 16 + 1, x + 50.2, y + k * 16 + 15.2, c)
            cv.rect(x + 1, y + k * 16 + 1, x + 50.2, y + k * 16 + 2.6, '#ECE9E5', 200)
    cv.rect(0, y, W, y + 7, '#EFECE7')
    cv.rect(0, y + 7, W, y + 9, '#A9A5B0', 200)
    for _ in range(26):
        x = r.random() * W
        cv.rect(x, y + 9, x + r.uniform(2, 6), y + 9 + r.uniform(8, 40), '#A8A4B2', 45)
    # 乱石挡墙（约 3 米高，256 像素）
    y, h = STRIPS['masonry']
    cv.rect(0, y, W, y + h, '#8B8791')
    rows = 7
    for k in range(rows):
        hh = h / rows
        x = r.uniform(-20, 0)
        x0 = x
        while x < x0 + W - 8:
            w = min(r.uniform(34, 74), x0 + W - x)
            if x0 + W - (x + w) < 26:
                w = x0 + W - x
            yy = y + k * hh
            c = mix(mix('#B9B2AD', '#CFC8C0', r.random()), '#A7B0A4', r.random() * .35)
            j = lambda s=3.4: r.uniform(-s, s)
            q = [(x + 3 + j(), yy + 4 + j()), (x + w * .5, yy + 1.5 + j(1.5)), (x + w - 3 + j(), yy + 4 + j()), (x + w - 1.5, yy + hh * .5 + j()),
                 (x + w - 4 + j(), yy + hh - 3 + j(2)), (x + w * .5 + j(), yy + hh - 1.2), (x + 4 + j(), yy + hh - 3 + j(2)), (x + 1.5, yy + hh * .5 + j())]
            cv.poly(q, c)
            m = np.mean(q, 0)
            cv.poly([m + (np.array(p) - m) * .78 + (-1.5, -2.6) for p in q], mix(c, '#FFFFFF', .22), 190)
            if r.random() < .3:
                cv.ell(x + w * r.random(), yy + hh * .9, r.uniform(5, 14), r.uniform(2, 5), '#8FAE6E', 200)
            x += w
    for _ in range(40):                                    # 墙头垂下的草
        x = r.random() * W
        for _ in range(5):
            cv.line(x + r.uniform(-9, 9), y, x + r.uniform(-14, 14), y + r.uniform(8, 34), r.uniform(1.5, 3), mix('#7FB062', '#A9CF7A', r.random()), 230)
    # 绿篱
    y, h = STRIPS['hedge']
    cv.grad(0, y, W, y + h, [(0, '#7DB267'), (1, '#4E8558')])
    for k in range(2600):
        t = r.random() ** .8
        cv.ell(r.random() * W, y + 4 + t * (h - 8), r.uniform(3, 6), r.uniform(2, 4), mix(mix('#A8D279', '#CDE58E', r.random()), '#4F8A5B', min(1, t * 1.25)), 235, r.random() * 3, 7)
    # 混凝土板
    y, h = STRIPS['panel']
    cv.grad(0, y, W, y + h, [(0, '#E6E3E0'), (1, '#CFCDD2')])
    for i in range(8):
        x = i * 128
        cv.line(x, y, x, y + h, 1.8, '#A8A6B0', 200)
        for k in range(2):
            cv.ell(x + 32 + k * 64, y + 32, 2.2, 2.2, '#A6A4AE')
            cv.ell(x + 32 + k * 64, y + 96, 2.2, 2.2, '#A6A4AE')
    cv.rect(0, y + 62, W, y + 63.6, '#AFADB7', 200)
    for _ in range(30):
        x = r.random() * W
        cv.rect(x, y, x + r.uniform(2, 9), y + r.uniform(14, 70), '#A9A8B8', 38)
    # 波纹板
    y, h = STRIPS['corr']
    cv.rect(0, y, W, y + h, '#8FB4D6')
    for i in range(64):
        x = i * 16
        cv.rect(x, y, x + 5, y + h, '#A9C8E2')
        cv.rect(x + 11, y, x + 16, y + h, '#7599C0')
    cv.rect(0, y, W, y + 5, '#C9DCEC')
    cv.rect(0, y + h - 9, W, y + h, '#6C8DB4', 150)
    # 木板围栏
    y, h = STRIPS['boards']
    cv.rect(0, y, W, y + h, '#6F5140')
    for i in range(64):
        c = mix('#B58560', '#CBA07A', r.random())
        x = i * 16
        cv.rect(x + .8, y + r.uniform(0, 3), x + 15.2, y + h, c)
        cv.rect(x + 1, y, x + 3.4, y + h, mix(c, '#FFFFFF', .25), 170)
        for _ in range(3):
            q = y + r.random() * h
            cv.rect(x + 4 + r.random() * 6, q, x + 5.4 + r.random() * 6, q + r.uniform(14, 40), mix(c, '#7A5236', .4), 120)
    im = cv.done()
    far = np.asarray(im.resize(SIZE['strips_far'], Image.LANCZOS)).astype(float) / 255
    far = haze(far, 2)
    return im, Image.fromarray((np.clip(far, 0, 1) * 255).round().astype(np.uint8))


def tex_ground():
    r = np.random.default_rng(12)
    W, H = SIZE['ground']
    cv = Cv(W, H, ss=1)
    n = L.Noise(3)

    def dabs(y, h, cols, k, rx, ry, a=60):
        for _ in range(k):
            cv.ell(r.random() * W, y + r.random() * h, r.uniform(*rx), r.uniform(*ry), cols[r.integers(len(cols))], a, r.uniform(-.15, .15), 9)
    # 双车道 8 米
    y, h = GROUND['road']
    cv.rect(0, y, W, y + h, '#8D919F')
    dabs(y, h, ('#959AA8', '#868A99', '#9AA0AE'), 420, (30, 130), (5, 18), 70)
    for yy in (y + h * .29, y + h * .71):                   # 车辙
        cv.rect(0, yy - 26, W, yy + 26, '#848896', 80)
    for yy in (y + 18, y + h - 18):
        cv.rect(0, yy - 5, W, yy + 5, '#F4F4F0')
    for i in range(2):
        cv.rect(i * 1024 + 256, y + h / 2 - 5, i * 1024 + 768, y + h / 2 + 5, '#F4F4F0')
    for _ in range(9):
        x, yy = r.random() * W, y + r.uniform(40, h - 40)
        for k in range(6):
            nx, ny = x + r.uniform(12, 34), yy + r.uniform(-9, 9)
            cv.line(x, yy, nx, ny, 1.6, '#757988', 150)
            x, yy = nx, ny
    cv.ell(620, y + 170, 38, 38, '#7E8290', n=28)
    cv.ell(620, y + 170, 32, 32, '#9BA0AC', n=28)
    for k in range(-3, 4):
        cv.rect(592, y + 168 + k * 8, 648, y + 171 + k * 8, '#7E8290')
    # 人行道 3 米（带盲道）
    y, h = GROUND['walk']
    cv.rect(0, y, W, y + h, '#C9C4C2')
    for k in range(6):
        for i in range(32):
            x = i * 64 + (k % 2) * 32
            cv.rect(x + 1.2, y + k * 32 + 1.2, x + 62.8, y + k * 32 + 30.8, mix('#E7E1DB', '#DAD6D6', r.random()))
    cv.rect(0, y + 80, W, y + 112, '#E9BE52')
    for i in range(64):
        cv.rect(i * 32 + 1, y + 81, i * 32 + 31, y + 111, '#F5CF68')
        for k in range(3):
            cv.rect(i * 32 + 4, y + 86 + k * 8, i * 32 + 28, y + 89 + k * 8, '#E2B247')
    # 滨水步道 4 米
    y, h = GROUND['prom']
    cv.rect(0, y, W, y + h, '#C6C2C6')
    for k in range(4):
        for i in range(32):
            c = mix('#F1E6D4', '#E6DDD6', r.random()) if (i + k) % 4 else mix('#C4D5E6', '#CFDDE9', r.random())
            cv.rect(i * 64 + 1.2, y + k * 64 + 1.2, i * 64 + 62.8, y + k * 64 + 62.8, c)
            cv.rect(i * 64 + 1.2, y + k * 64 + 1.2, i * 64 + 62.8, y + k * 64 + 4, '#FFFFFF', 90)
    # 护岸斜坡（联锁块，缝里长草，下沿被水打湿）
    y, h = GROUND['revet']
    cv.rect(0, y, W, y + h, '#8FA98A')
    rows = 8
    for k in range(rows):
        hh = h / rows
        for i in range(32):
            x = i * 64 + (k % 2) * 32
            t = k / (rows - 1)
            c = mix(mix('#DEDAD5', '#CFCBCB', r.random()), '#8C9CB4', max(0, t - .72) * 2.6)
            if t < .8 and r.random() < .16:
                c = mix(c, '#A9C68A', .6)
            cv.poly(((x + 5, y + k * hh + 2.5), (x + 59, y + k * hh + 2.5), (x + 62, y + k * hh + 7), (x + 62, y + (k + 1) * hh - 6), (x + 58, y + (k + 1) * hh - 2), (x + 6, y + (k + 1) * hh - 2), (x + 2, y + (k + 1) * hh - 6), (x + 2, y + k * hh + 7)), c)
            cv.rect(x + 5, y + k * hh + 3, x + 58, y + k * hh + 6, '#FFFFFF', 95)
    for _ in range(420):
        x, yy = r.random() * W, y + r.random() * h * .74
        cv.ell(x, yy, r.uniform(4, 12), r.uniform(3, 6), mix('#8DBB6B', '#B2D581', r.random()), 215, 0, 7)
    # 草坡 4 米
    y, h = GROUND['grass']
    cv.grad(0, y, W, y + h, [(0, '#B4D984'), (.55, '#9BC974'), (1, '#7FB26C')])
    dabs(y, h, ('#C4E394', '#A8D27C', '#8CC06C'), 700, (18, 60), (5, 14), 110)
    for _ in range(5200):
        x, yy = r.random() * W, y + 8 + r.random() * (h - 8)
        cv.line(x, yy, x + r.uniform(-4, 4), yy - r.uniform(6, 13), 2, mix('#7DB463', '#CBE695', r.random()), 200)
    for _ in range(260):
        x, yy = r.random() * W, y + r.random() * h
        c = ('#FFFFFF', '#F9D552', '#F6C6D6')[r.integers(3)]
        for _ in range(3):
            cv.ell(x + r.uniform(-7, 7), yy + r.uniform(-4, 4), 2.4, 2.2, c)
    # 格构护坡
    y, h = GROUND['lattice']
    cv.rect(0, y, W, y + h, '#93C172')
    for _ in range(2200):
        x, yy = r.random() * W, y + r.random() * h
        cv.line(x, yy, x + r.uniform(-4, 4), yy - r.uniform(5, 11), 2, mix('#76AC60', '#BFDF8B', r.random()), 210)
    for i in range(16):
        x = i * 128
        for a, b in (((x, y + h), (x + 128, y)), ((x, y), (x + 128, y + h))):
            cv.line(*a, *b, 17, '#C5C1C1')
            cv.line(a[0], a[1] - 3, b[0], b[1] - 3, 8, '#E6E2DD')
    cv.rect(0, y, W, y + 15, '#E4E0DB')
    cv.rect(0, y + 13, W, y + 17, '#AFABB5')
    cv.rect(0, y + h - 12, W, y + h, '#C9C5C5')
    # 海堤混凝土
    y, h = GROUND['seawall']
    cv.grad(0, y, W, y + h, [(0, '#ECE9E4'), (.6, '#D6D4D3'), (1, '#AFB6C4')])
    for i in range(8):
        cv.line(i * 256, y, i * 256, y + h, 3, '#A9A8B2')
    cv.rect(0, y + 44, W, y + 46.5, '#B9B7BE')
    for _ in range(50):
        x = r.random() * W
        cv.rect(x, y, x + r.uniform(3, 14), y + r.uniform(20, 90), '#A3A5B6', 40)
    # 沙滩（上沿干沙，下沿湿沙和浪花）
    y, h = GROUND['beach']
    cv.grad(0, y, W, y + h, [(0, '#F4E6C6'), (.55, '#EBD7AF'), (.72, '#CFBD9E'), (.84, '#A9C6D6'), (1, '#7FB4DD')])
    dabs(y, h * .6, ('#FAF0D6', '#E3CD9F'), 220, (30, 110), (3, 7), 100)
    x = np.arange(0, W + 16, 16)
    for k, (yy, a, w) in enumerate(((h * .74, 255, 9), (h * .82, 220, 5), (h * .90, 160, 4))):
        f = lambda q: y + yy + 6 * np.sin(q * 2 * math.pi / W * 3 + k) + 4 * np.sin(q * 2 * math.pi / W * 11 + k * 2)
        for p, q in zip(x[:-1], x[1:]):
            cv.line(p, f(p), q, f(q), w, '#FBFEFF', a)
    cv.fbm(.035, 260, 5)
    return cv.done()


def tex_track():
    """双线道床：U 7.2 米一循环（12 根枕木），V 从北路肩到南路肩 7.4 米。"""
    r = np.random.default_rng(13)
    W, H = SIZE['track']
    cv = Cv(W, H, '#A79C96', ss=2)
    m = H / 7.4
    stones = ('#B9AFA9', '#A3978F', '#C9C1BB', '#94898A', '#AE9F97', '#D6CFC8', '#8D8590')
    for _ in range(15000):
        x, y = r.random() * W, r.random() * H
        s = r.uniform(3.0, 6.4)
        c = stones[r.integers(len(stones))]
        a = r.random() * 6.28
        k = r.integers(4, 7)
        t = a + np.sort(r.random(k)) * 6.28
        cv.poly(np.stack([x + s * np.cos(t), y + s * .8 * np.sin(t)], 1), c)
        cv.ell(x - s * .15, y - s * .25, s * .42, s * .26, mix(c, '#FFFFFF', .35), 190, a, 6)
    for tc in (1.6, 5.6):
        for i in range(12):
            x = (i + .5) * W / 12
            y0, y1 = (tc - 1.05) * m, (tc + 1.05) * m
            cv.rect(x - 17, y0 - 2, x + 19, y1 + 4, '#7C7280', 210)
            cv.rect(x - 16, y0, x + 16, y1, '#CFC9C4')
            cv.rect(x - 16, y0, x - 11, y1, '#E6E1DB')
            cv.rect(x + 11, y0, x + 16, y1, '#B0A9AC')
            for q in (tc - .5335, tc + .5335):
                cv.rect(x - 9, q * m - 17, x + 9, q * m + 17, '#8C6F62')
                cv.ell(x, q * m - 13, 4, 4, '#5F5057')
                cv.ell(x, q * m + 13, 4, 4, '#5F5057')
        for q in (tc - .5335, tc + .5335):
            cv.rect(0, q * m - 11, W, q * m + 11, '#7E6A66', 170)
    # 两线之间的电缆槽
    y = 3.6 * m
    cv.rect(0, y - 24, W, y + 24, '#B9B4B5')
    cv.rect(0, y - 24, W, y - 19, '#E3DFDB')
    for i in range(12):
        cv.rect(i * W / 12, y - 24, i * W / 12 + 2.4, y + 24, '#8F8A93')
    for _ in range(120):                                    # 路肩杂草
        x, yy = r.random() * W, (r.random() * .3 if r.random() < .6 else 7.1 + r.random() * .3) * m
        for _ in range(4):
            cv.line(x + r.uniform(-6, 6), yy, x + r.uniform(-14, 14), yy - r.uniform(8, 20), 2.4, mix('#86B568', '#B7D986', r.random()))
    return cv.done()


def _window(cv, x, y, w, h, r, kind, hz=0.0, frame=None):
    """一扇窗：窗框、玻璃渐变、窗帘、反光。"""
    H = lambda c: haze(c, hz)
    fr = frame if frame is not None else ('#F6F4F0', '#5C5F6E', '#8D6E5C', '#C9CED6')[r.integers(4)]
    cv.rect(x, y, x + w, y + h, H(fr))
    b = max(3, w * .045)
    gx0, gy0, gx1, gy1 = x + b, y + b, x + w - b, y + h - b
    top, bot = [('#D8EEFB', '#7FB4E0'), ('#C3E1F6', '#6A9FD2'), ('#E6F4FA', '#93BFE2')][r.integers(3)]
    cv.grad(gx0, gy0, gx1, gy1, [(0, H(top)), (1, H(bot))])
    cur = [None, '#FFF7E6', '#F9DCE4', '#E4ECD8', '#F3E3C6', '#DCE6F5'][r.integers(6)]
    n = 2 if kind != 'one' else 1
    if cur is not None:
        k = r.uniform(.16, .34)
        for sx in ((gx0, gx0 + (gx1 - gx0) * k), (gx1 - (gx1 - gx0) * k, gx1)):
            cv.rect(sx[0], gy0, sx[1], gy1, H(cur))
            for q in np.arange(sx[0] + 3, sx[1] - 1, 6):
                cv.rect(q, gy0, q + 1.8, gy1, H(mix(cur, '#A79ABF', .32)), 200)
    elif r.random() < .5:                                   # 百叶
        dep = r.uniform(.25, .8)
        for q in np.arange(gy0, gy0 + (gy1 - gy0) * dep, 5):
            cv.rect(gx0, q, gx1, q + 3, H('#F2F1EC'), 235)
    a = gx0 + (gx1 - gx0) * r.uniform(.1, .5)               # 斜向反光
    hh = gy1 - gy0
    cv.poly(((a, gy1), (a + hh * .22, gy1), (a + hh * .22 + hh * .5, gy0), (a + hh * .5, gy0)), H('#FFFFFF'), 85) if a + hh * .72 < gx1 else None
    for i in range(1, n):
        q = gx0 + (gx1 - gx0) * i / n
        cv.rect(q - b * .55, gy0, q + b * .55, gy1, H(fr))
    cv.rect(gx0, gy0, gx1, gy0 + 2.4, H('#5F7FAE'), 120)
    cv.rect(x, y + h - 2, x + w, y + h, H(mix(fr, '#7A7394', .4)))


WIN = dict(sq=[(i * 128, 0, 128, 128) for i in range(12)], tall=[(i * 128, 128, 128, 160) for i in range(8)],
           small=[(1024 + i * 64, 128, 64, 96) for i in range(8)], shop=[(i * 256, 288, 256, 160) for i in range(6)],
           apt=[(i * 128, 448, 128, 128) for i in range(16)], off=[(i * 128, 576, 128, 128) for i in range(16)],
           band=[(i * 256, 704, 256, 96) for i in range(8)], stair=[(i * 64, 800, 64, 128) for i in range(8)],
           cab=[(512 + i * 128, 800, 128, 96) for i in range(4)])


def tex_windows():
    r = np.random.default_rng(14)
    W, H = SIZE['windows']
    cv = Cv(W, H, '#8FB6DC', wrap=False)
    for x, y, w, h in WIN['sq']:
        _window(cv, x + 2, y + 2, w - 4, h - 4, r, 'two')
    for x, y, w, h in WIN['tall']:
        _window(cv, x + 2, y + 2, w - 4, h - 4, r, 'two')
    for x, y, w, h in WIN['small']:
        cv.rect(x + 2, y + 2, x + w - 2, y + h - 2, '#EEF0F2')
        cv.grad(x + 7, y + 7, x + w - 7, y + h - 7, [(0, '#D9ECF6'), (1, '#A8C9E4')])
        for q in range(4):
            cv.rect(x + 7, y + 18 + q * 18, x + w - 7, y + 20 + q * 18, '#EEF6FA')
    for i, (x, y, w, h) in enumerate(WIN['shop']):          # 店面玻璃
        c = ('#5C5F6E', '#8D6E5C', '#F4F4F2', '#4E7A6A', '#5C5F6E', '#B0564A')[i]
        cv.rect(x + 2, y + 2, x + w - 2, y + h - 2, c)
        cv.grad(x + 8, y + 8, x + w - 8, y + h - 14, [(0, '#FFEFC9'), (.6, '#F6DDB0'), (1, '#CFAF8E')])
        for k in range(3):
            yy = y + 40 + k * 32
            cv.rect(x + 12, yy, x + w - 12, yy + 3, '#A47C5E')
            q = x + 14
            while q < x + w - 26:
                ww = r.uniform(8, 20)
                cv.rect(q, yy - r.uniform(12, 24), q + ww, yy, ('#E8867A', '#7DB8E0', '#F2C95F', '#8CC79A', '#F6C6D6', '#FFFFFF')[r.integers(6)])
                q += ww + r.uniform(2, 7)
        cv.poly(((x + 40, y + h - 14), (x + 74, y + h - 14), (x + 150, y + 8), (x + 116, y + 8)), '#FFFFFF', 70)
        for q in (1 / 3, 2 / 3):
            cv.rect(x + w * q - 3, y + 6, x + w * q + 3, y + h - 6, c)
    for i, (x, y, w, h) in enumerate(WIN['apt']):           # 公寓一开间一层：落地窗 + 阳台栏板的影子
        wall = ('#F6EDDF', '#E9EDF2', '#F3E2D2', '#E4E9E6')[i % 4]
        cv.grad(x, y, x + w, y + h, [(0, mix(wall, '#9A8FB4', .42)), (.2, mix(wall, '#9A8FB4', .20)), (1, wall)])
        _window(cv, x + 12, y + 26, 66, 78, r, 'two', frame='#F2F2F0')
        _window(cv, x + 88, y + 34, 28, 44, r, 'one', frame='#F2F2F0')
        if i % 3 == 0:
            for k in range(3):
                cv.rect(x + 18 + k * 18, y + 60, x + 32 + k * 18, y + 92, ('#FFFFFF', '#F6C6D6', '#A9CDEB')[k])
            cv.rect(x + 12, y + 57, x + 78, y + 60, '#B8BECB')
        cv.rect(x + 90, y + 86, x + 114, y + 104, '#EFEFEF')
        cv.ell(x + 102, y + 95, 6.5, 6.5, '#C3C7D0')
    for i, (x, y, w, h) in enumerate(WIN['off']):           # 办公楼一跨一层
        wall = ('#DDE4EC', '#EDE6DC', '#C9D5E3', '#E8D9CF')[i % 4]
        cv.rect(x, y, x + w, y + h, wall)
        cv.grad(x + 6, y + 30, x + w - 6, y + 108, [(0, '#CFE8F9'), (.5, '#8FC0E8'), (1, '#6FA3D6')])
        if i % 2:
            cv.poly(((x + 20, y + 108), (x + 52, y + 108), (x + 100, y + 30), (x + 68, y + 30)), '#FFFFFF', 70)
        for q in (.35, .67):
            cv.rect(x + w * q - 2.4, y + 30, x + w * q + 2.4, y + 108, mix(wall, '#6E7892', .5))
        if i % 5 == 1:
            for q in range(5):
                cv.rect(x + 8, y + 33 + q * 6, x + w * .34, y + 36 + q * 6, '#F4F2EC', 220)
        cv.rect(x, y + 108, x + w, y + 113, mix(wall, '#FFFFFF', .6))
        cv.rect(x, y + 113, x + w, y + 116, mix(wall, '#7E7898', .4))
    for i, (x, y, w, h) in enumerate(WIN['band']):          # 带窗
        wall = ('#EFEAE2', '#D8E1EA', '#F2DDD3', '#E3E6E0')[i % 4]
        cv.rect(x, y, x + w, y + h, wall)
        cv.grad(x, y + 24, x + w, y + 72, [(0, '#CBE6F8'), (1, '#74A8DA')])
        for q in range(8):
            cv.rect(x + q * 32 - 1.5, y + 24, x + q * 32 + 1.5, y + 72, '#F3F5F7')
        if i % 2 == 0:
            cv.poly(((x + 60, y + 72), (x + 96, y + 72), (x + 130, y + 24), (x + 94, y + 24)), '#FFFFFF', 80)
        cv.rect(x, y + 72, x + w, y + 76, mix(wall, '#7E7898', .35))
        cv.rect(x, y + 20, x + w, y + 24, mix(wall, '#7E7898', .45))
    for x, y, w, h in WIN['stair']:                         # 楼梯间竖窗
        cv.rect(x, y, x + w, y + h, '#E9E6E2')
        cv.grad(x + 16, y + 6, x + w - 16, y + h - 6, [(0, '#CFE8F8'), (1, '#83B3DE')])
        for q in range(1, 4):
            cv.rect(x + 16, y + 6 + q * (h - 12) / 4 - 1.5, x + w - 16, y + 6 + q * (h - 12) / 4 + 1.5, '#F5F5F3')
    for i, (x, y, w, h) in enumerate(WIN['cab']):           # 缆车、摩天轮吊舱、船舱窗
        cv.rect(x, y, x + w, y + h, ('#F6F7F8', '#F6C6D6', '#F6F7F8', '#EFEDE8')[i])
        cv.grad(x + 8, y + 12, x + w - 8, y + 62, [(0, '#CDE9FA'), (1, '#6FA8DC')])
        cv.poly(((x + 24, y + 62), (x + 44, y + 62), (x + 76, y + 12), (x + 56, y + 12)), '#FFFFFF', 90)
        cv.rect(x + w / 2 - 2.5, y + 12, x + w / 2 + 2.5, y + 62, '#F6F7F8')
    im = cv.done()
    far = np.asarray(im.resize(SIZE['windows_far'], Image.LANCZOS)).astype(float) / 255
    return im, Image.fromarray((np.clip(haze(far, 2), 0, 1) * 255).round().astype(np.uint8))


DET = dict(door=[(i * 64, 0, 64, 128) for i in range(6)], shutter=[(384 + i * 160, 0, 160, 128) for i in range(3)],
           solar=(864, 0, 160, 128), ac=(0, 128, 96, 64), meter=(96, 128, 48, 64), vend=[(144 + i * 64, 128, 64, 112) for i in range(2)],
           cabinet=(272, 128, 96, 112), vent=(368, 128, 64, 64), board=(432, 128, 160, 112), panel=(592, 128, 128, 128),
           cont=[(720 + (i % 2) * 152, 128 + (i // 2) * 64, 152, 64) for i in range(6)],
           laundry=(0, 256, 256, 96), poster=[(256 + i * 72, 256, 72, 96) for i in range(4)], hull=(544, 320, 480, 64),
           flowers=(0, 352, 512, 64), wheel=(960, 0, 64, 64), tank=(0, 416, 256, 128), stack=(256, 416, 128, 256), logo=(384, 416, 256, 128),
           planks=(640, 416, 384, 64), facet=(640, 480, 384, 64), roofpipe=(384, 544, 256, 128), awn=[(640 + i * 128, 544, 128, 64) for i in range(3)],
           greenroof=(0, 544, 256, 128), grille=(640, 608, 128, 64), portal=(768, 608, 256, 256), bark=(0, 672, 256, 256))


def tex_detail():
    r = np.random.default_rng(15)
    W, H = SIZE['detail']
    cv = Cv(W, H, '#D8D6D6', wrap=False)
    for i, (x, y, w, h) in enumerate(DET['door']):
        c = ('#8A6248', '#5E6A86', '#A9553F', '#6F8B74', '#C79F70', '#4F5566')[i]
        cv.rect(x, y, x + w, y + h, '#EDEAE4')
        cv.rect(x + 5, y + 6, x + w - 5, y + h, c)
        cv.rect(x + 5, y + 6, x + 9, y + h, mix(c, '#FFFFFF', .3))
        if i % 2 == 0:
            cv.grad(x + 24, y + 18, x + 40, y + 96, [(0, '#D8EEF8'), (1, '#9CC4E2')])
        else:
            for k in range(3):
                cv.rect(x + 14, y + 18 + k * 34, x + w - 14, y + 44 + k * 34, mix(c, '#000000', .14))
                cv.rect(x + 14, y + 18 + k * 34, x + w - 14, y + 20 + k * 34, mix(c, '#000000', .35))
        cv.rrect(x + w - 16, y + 60, x + w - 11, y + 82, 2, '#F2E3B8')
    for i, (x, y, w, h) in enumerate(DET['shutter']):
        c = ('#C9CFD8', '#E8DCC8', '#9FB7CC')[i]
        cv.rect(x, y, x + w, y + h, c)
        for k in range(16):
            cv.rect(x, y + k * 8 + 6, x + w, y + k * 8 + 8, mix(c, '#6F6A8C', .38))
            cv.rect(x, y + k * 8, x + w, y + k * 8 + 1.6, mix(c, '#FFFFFF', .5))
        cv.rect(x + w / 2 - 14, y + h - 16, x + w / 2 + 14, y + h - 11, '#7D8294')
    x, y, w, h = DET['solar']
    cv.rect(x, y, x + w, y + h, '#DDE4EC')
    for a in range(4):
        for b in range(3):
            cv.grad(x + 3 + a * 40, y + 3 + b * 42, x + 38 + a * 40, y + 41 + b * 42, [(0, '#4C74AE'), (1, '#33548C')])
            for k in (1, 2, 3):
                cv.rect(x + 3 + a * 40, y + 3 + b * 42 + k * 9.5, x + 38 + a * 40, y + 4 + b * 42 + k * 9.5, '#7FA1CF')
            cv.rect(x + 20 + a * 40, y + 3 + b * 42, x + 21 + a * 40, y + 41 + b * 42, '#7FA1CF')
    x, y, w, h = DET['ac']
    cv.rect(x, y, x + w, y + h, '#F1F1EE')
    cv.ell(x + 36, y + 32, 25, 25, '#B6BBC6', n=26)
    cv.ell(x + 36, y + 32, 22, 22, '#6E7687', n=26)
    for k in range(6):
        a = k * math.pi / 3
        cv.line(x + 36, y + 32, x + 36 + 21 * math.cos(a), y + 32 + 21 * math.sin(a), 5, '#9AA2B1')
    for k in range(-4, 5):
        cv.rect(x + 14, y + 31 + k * 5, x + 58, y + 32 + k * 5, '#D9DCE1')
    cv.rect(x + 70, y + 8, x + 90, y + 56, '#DFE0DF')
    x, y, w, h = DET['meter']
    cv.rect(x, y, x + w, y + h, '#E3E2DE')
    cv.rrect(x + 6, y + 6, x + 42, y + 46, 5, '#9FA8B6')
    cv.rrect(x + 11, y + 11, x + 37, y + 30, 3, '#E9F3F8')
    cv.rect(x + 14, y + 18, x + 34, y + 23, '#4A5264')
    for i, (x, y, w, h) in enumerate(DET['vend']):
        c = ('#E85C50', '#4F94D6')[i]
        cv.rect(x, y, x + w, y + h, c)
        cv.rect(x + 5, y + 8, x + w - 5, y + 66, '#F7FBFD')
        for a in range(3):
            for b in range(5):
                cv.rect(x + 8 + b * 10, y + 12 + a * 18, x + 15 + b * 10, y + 25 + a * 18, ('#F5B84B', '#79B8E6', '#8DCB9A', '#E98A8A', '#C7A6DC')[(a * 2 + b) % 5])
        cv.rect(x + 8, y + 86, x + w - 8, y + 102, '#3F4657')
    x, y, w, h = DET['cabinet']
    cv.rect(x, y, x + w, y + h, '#CBD2D6')
    for k in range(2):
        cv.rect(x + 3 + k * 46, y + 4, x + 47 + k * 46, y + h - 4, '#DEE4E6')
        for q in range(4):
            cv.rect(x + 10 + k * 46, y + 12 + q * 5, x + 40 + k * 46, y + 14 + q * 5, '#9CA6B0')
    cv.rect(x + 43, y + 50, x + 46, y + 66, '#6D7687')
    cv.poly(((x + 70, y + 62), (x + 80, y + 82), (x + 60, y + 82)), '#F6C945')
    x, y, w, h = DET['vent']
    cv.rect(x, y, x + w, y + h, '#DADFE4')
    for k in range(6):
        cv.rect(x + 6, y + 8 + k * 9, x + w - 6, y + 13 + k * 9, '#8F99A8')
    x, y, w, h = DET['board']                               # 告示板
    cv.rect(x, y, x + w, y + h, '#7B5C49')
    cv.rect(x + 7, y + 7, x + w - 7, y + h - 7, '#E9DFC8')
    for k, (a, b, ww, hh, c) in enumerate(((14, 14, 40, 52, '#FFFFFF'), (60, 12, 44, 34, '#F6C6D6'), (110, 16, 38, 50, '#CFE4F5'), (60, 52, 44, 46, '#FFFFFF'), (16, 72, 36, 26, '#F9E3A2'), (110, 72, 36, 26, '#D5EBD8'))):
        cv.rect(x + a, y + b, x + a + ww, y + b + hh, c)
        for q in range(3):
            cv.rect(x + a + 5, y + b + 9 + q * 8, x + a + ww - 6, y + b + 11 + q * 8, '#8791A6')
    x, y, w, h = DET['panel']                               # 道口铺面板
    cv.rect(x, y, x + w, y + h, '#6E7180')
    for k in range(4):
        cv.rect(x + k * 32 + 1.5, y, x + k * 32 + 30.5, y + h, '#818494')
        for q in range(8):
            cv.rect(x + k * 32 + 6, y + q * 16 + 5, x + k * 32 + 26, y + q * 16 + 8, '#6B6E7D')
    cols = ('#DE7A55', '#5B9BD3', '#EAC85A', '#7DBE92', '#D9606F', '#ECEAE6')
    for i, (x, y, w, h) in enumerate(DET['cont']):
        c = haze(cols[i], .45)
        cv.rect(x, y, x + w, y + h, c)
        for k in range(19):
            cv.rect(x + k * 8, y + 5, x + k * 8 + 3, y + h - 5, mix(c, '#4F6FA8', .22))
        cv.rect(x, y, x + w, y + 4, mix(c, '#FFFFFF', .4))
        cv.rect(x, y + h - 4, x + w, y + h, mix(c, '#4F6FA8', .4))
        cv.rect(x, y, x + 3, y + h, mix(c, '#4F6FA8', .4))
        cv.rect(x + w - 3, y, x + w, y + h, mix(c, '#4F6FA8', .4))
        if i % 2 == 0:
            cv.text(x + w / 2, y + h / 2, ('镜海', '', 'MIRROR', '', '潜川', '')[i], 26, mix(c, '#FFFFFF', .85))
    x, y, w, h = DET['laundry']
    cv.rect(x, y, x + w, y + h, '#FFFFFF')
    for k, c in enumerate(('#FFFFFF', '#F6C6D6', '#A9CDEB', '#FFFFFF', '#F8E2A6', '#BFE0C8', '#FFFFFF', '#E9A7A0')):
        cv.rect(x + k * 32, y, x + k * 32 + 32, y + h, c)
        cv.rect(x + k * 32 + 22, y, x + k * 32 + 27, y + h, mix(c, '#8F87B0', .22))
        if k % 3 == 1:
            for q in range(4):
                cv.rect(x + k * 32, y + 14 + q * 20, x + k * 32 + 32, y + 19 + q * 20, '#FFFFFF')
    for i, (x, y, w, h) in enumerate(DET['poster']):
        c = ('#F6C6D6', '#9CC8EE', '#F9DE8E', '#BFE3CC')[i]
        cv.rect(x, y, x + w, y + h, '#FFFFFF')
        cv.rect(x + 4, y + 4, x + w - 4, y + h - 4, c)
        cv.ell(x + w / 2, y + 40, 20, 20, '#FFFFFF', 200, n=20)
        cv.text(x + w / 2, y + 40, ('花', '海', '市', '汤')[i], 24, mix(c, '#3A4568', .7))
        cv.rect(x + 12, y + 70, x + w - 12, y + 75, '#FFFFFF')
        cv.rect(x + 12, y + 80, x + w - 24, y + 84, '#FFFFFF')
    x, y, w, h = DET['hull']                                # 船身：上白下红（远处的船，带天蓝）
    cv.rect(x, y, x + w, y + h, haze('#3E5687', .40))
    cv.rect(x, y, x + w, y + 7, haze('#F2F4F6', .30))
    cv.rect(x, y + 44, x + w, y + h, haze('#C9524A', .40))
    cv.rect(x, y + 41, x + w, y + 44, haze('#F2F4F6', .30))
    for k in range(24):
        cv.rect(x + 10 + k * 20, y + 12, x + 12 + k * 20, y + 40, haze('#33497A', .40))
    x, y, w, h = DET['flowers']
    cv.grad(x, y, x + w, y + h, [(0, '#A9D27F'), (1, '#6FA562')])
    for _ in range(900):
        c = ('#F8D24E', '#FFFFFF', '#F19DB8', '#B7E08C', '#8CC06C', '#8CC06C')[r.integers(6)]
        cv.ell(x + 4 + r.random() * (w - 8), y + 4 + r.random() * (h - 8), r.uniform(2, 4.5), r.uniform(2, 4), c)
    x, y, w, h = DET['wheel']
    cv.rect(x, y, x + w, y + h, '#4A4E5B')
    cv.ell(x + 32, y + 32, 30, 30, '#4A4E5B', n=26)
    cv.ell(x + 32, y + 32, 19, 19, '#D5DAE1', n=22)
    for k in range(5):
        a = k * 2 * math.pi / 5
        cv.ell(x + 32 + 11 * math.cos(a), y + 32 + 11 * math.sin(a), 4, 4, '#7D8494')
    x, y, w, h = DET['tank']                                # 高架水塔
    cv.rect(x, y, x + w, y + h, '#F2F6F9')
    cv.rect(x, y + 84, x + w, y + 104, '#7FB6E6')
    cv.rect(x, y + 108, x + w, y + 113, '#7FB6E6')
    cv.text(x + 64, y + 44, '镜原水务', 30, '#3F7CBE')
    cv.text(x + 192, y + 44, '镜原水务', 30, '#3F7CBE')
    x, y, w, h = DET['stack']                               # 红白烟囱
    for k in range(8):
        cv.rect(x, y + k * 32, x + w, y + k * 32 + 32, haze('#E4584E', .24) if k % 2 == 0 else haze('#FAF8F4', .18))
    x, y, w, h = DET['logo']                                # 澡堂烟囱上的「汤」
    cv.rect(x, y, x + w, y + h, '#F3EEE6')
    for q in range(2):
        cv.ell(x + 64 + q * 128, y + 64, 50, 50, '#E4584E', n=30)
        cv.text(x + 64 + q * 128, y + 62, '汤', 66, '#FFFFFF')
    x, y, w, h = DET['planks']
    for k in range(4):
        c = mix('#C39A76', '#D8B48F', r.random())
        cv.rect(x, y + k * 16, x + w, y + k * 16 + 14.6, c)
        cv.rect(x, y + k * 16 + 14.6, x + w, y + k * 16 + 16, '#7A5B49')
        cv.rect(x, y + k * 16, x + w, y + k * 16 + 2, mix(c, '#FFFFFF', .35))
    x, y, w, h = DET['facet']                               # 黄黑警戒条
    cv.rect(x, y, x + w, y + h, '#F9CB3E')
    for k in range(-1, 7):
        cv.poly(((x + k * 64 + 32, y), (x + k * 64 + 64, y), (x + k * 64 + 32, y + h), (x + k * 64, y + h)), '#3B3E4A') if 0 <= k < 6 else None
    x, y, w, h = DET['roofpipe']                            # 楼顶防水层
    cv.rect(x, y, x + w, y + h, '#C5CDD3')
    for k in range(1, 4):
        cv.rect(x + k * 64 - 1, y, x + k * 64 + 1, y + h, '#A3ADBA')
    for k in range(1, 2):
        cv.rect(x, y + k * 64 - 1, x + w, y + k * 64 + 1, '#A3ADBA')
    for i, (x, y, w, h) in enumerate(DET['awn']):
        c = ('#E86F63', '#5F9ED8', '#6FBF95')[i]
        for k in range(8):
            cv.rect(x + k * 16, y, x + k * 16 + 16, y + h, c if k % 2 else '#FFFBF4')
        cv.rect(x, y + h - 8, x + w, y + h, mix(c, '#5A4C80', .3), 90)
    x, y, w, h = DET['greenroof']
    cv.rect(x, y, x + w, y + h, '#A7CE86')
    for _ in range(240):
        cv.ell(x + 6 + r.random() * (w - 12), y + 5 + r.random() * (h - 10), r.uniform(4, 11), r.uniform(3, 7), mix('#8CBC70', '#C3E09A', r.random()), 200)
    x, y, w, h = DET['grille']
    cv.rect(x, y, x + w, y + h, '#5B6375')
    for k in range(16):
        cv.rect(x + k * 8, y, x + k * 8 + 4, y + h, '#7E889B')
    x, y, w, h = DET['portal']                              # 隧道里的暗处渐变（冷紫，不纯黑）
    cv.grad(x, y, x + w, y + h, [(0, '#5F6B8C'), (.5, '#4A5474'), (1, '#6D7793')])
    x, y, w, h = DET['bark']
    cv.grad(x, y, x + w, y + h, [(0, '#8D6F61'), (1, '#715A54')])
    for _ in range(160):
        a, b = x + 4 + r.random() * (w - 8), y + r.random() * (h - 44)
        cv.rect(a, b, a + r.uniform(2, 5), b + r.uniform(14, 44), mix('#5E4A48', '#A88877', r.random()), 150)
    for _ in range(50):
        a, b = x + 4 + r.random() * (w - 30), y + 4 + r.random() * (h - 10)
        cv.rect(a, b, a + r.uniform(8, 24), b + 2, '#B79A88', 170)
    return cv.done()


# ---------------------------------------------------------------- 树
SAK = ('#D88CB2', '#EDA9C4', '#F7C5D6', '#FCDDE7', '#FFF2F6')
SAKD = ('#C978A6', '#E093B7', '#EFAFC9', '#F8CBDB', '#FDE4EC')
GRN = ('#4C8C5C', '#69A861', '#8CC468', '#B1D974', '#D8EE97')
GRD = ('#3F7A5A', '#558F5C', '#73AB62', '#96C46F', '#BBDB86')
PIN = ('#3D6F5E', '#4F8464', '#67996B', '#86B07A', '#A9C78D')


def _foliage_strip(cv, y, h, pal, r, hz=0.0, dens=1.0, size=1.0, petal=False):
    W = cv.w
    pal = [haze(c, hz) for c in pal]
    cv.grad(0, y, W, y + h, [(0, pal[2]), (.55, pal[1]), (1, mix(pal[0], '#6F62A0' if petal else '#3E6B80', .18))])
    m = 3
    for lv, k, (t0, t1), s in ((0, 260, (.45, 1), 1.5), (1, 420, (.2, 1), 1.35), (2, 620, (.0, .85), 1.15), (3, 640, (.0, .62), .95), (4, 420, (.0, .38), .72)):
        for _ in range(int(k * dens)):
            t = r.uniform(t0, t1)
            x = r.random() * W
            yy = y + m + t * (h - 2 * m)
            q = s * size * r.uniform(3.4, 6.4)
            a = r.random() * 3.14
            for _ in range(3):
                X, Y = x + r.normal(0, q * .9), min(max(yy + r.normal(0, q * .6), y + m + q * .4), y + h - m - q * .4)
                cv.ell(X, Y, q * (.55 if petal else .75), q * (.5 if petal else .42), mix(pal[lv], pal[min(4, lv + 1)], r.random() * .5), 235, a + r.normal(0, .5), 7)


def tex_crown():
    r = np.random.default_rng(16)
    W, H = SIZE['crown']
    cv = Cv(W, H)
    for n, p, hz, sz, pt in (('sakura', SAK, 0, 1, True), ('sakura_d', SAKD, 0, 1, True), ('green', GRN, 0, 1, False), ('green_d', GRD, 0, 1, False),
                             ('pine', PIN, 0, .8, False), ('sakura_m', SAK, .20, 1.35, True), ('green_m', GRD, .20, 1.35, False), ('pine_m', PIN, .22, 1.2, False)):
        _foliage_strip(cv, *CROWN[n], p, r, hz, 4.0 if sz <= 1 else 2.4, sz, pt)          # 近处的树每米要有 50 像素以上，花瓣才不成块
    return cv.done()


def _cluster(cv, x, y, w, h, pal, r, petal, hz=0.0, ragged=1.0, dens=1.0):
    """一团花或叶：几个圆叠成云状轮廓，外缘是散开的小瓣。"""
    pal = [haze(c, hz) for c in pal]
    cx, cy = x + w / 2, y + h * .53
    puffs = [(cx + w * .24 * math.cos(a) * r.uniform(.6, 1.05), cy + h * .20 * math.sin(a) * r.uniform(.6, 1.1), w * r.uniform(.15, .21)) for a in np.linspace(0, 6.28, 8)[:-1] + r.random()]
    puffs.append((cx, cy, w * .22))
    puffs.sort(key=lambda q: q[1])
    s = w / 256
    for px, py, pr in puffs:                                # 先铺暗底
        for _ in range(int(70 * dens)):
            a, q = r.random() * 6.28, math.sqrt(r.random())
            cv.ell(px + math.cos(a) * q * pr, py + math.sin(a) * q * pr, r.uniform(6, 11) * s, r.uniform(5, 8) * s, mix(pal[0], pal[1], r.random()), 255, r.random() * 3, 7)
    for px, py, pr in puffs:
        for _ in range(int(150 * dens)):
            a, q = r.random() * 6.28, r.random() ** .55 * (1.0 + .22 * ragged * r.random())
            X, Y = px + math.cos(a) * q * pr, py + math.sin(a) * q * pr
            if not (x + 7 * s < X < x + w - 7 * s and y + 7 * s < Y < y + h - 7 * s):
                continue
            t = np.clip(.5 - (Y - py) / pr * .42 - (X - px) / pr * .16 + r.normal(0, .16), 0, 1)   # 左上受光
            lv = t * 3.6
            c = mix(pal[int(lv)], pal[min(4, int(lv) + 1)], lv - int(lv))
            if petal:
                e = r.uniform(3.4, 5.2) * s
                b = r.random() * 6.28
                for k in range(3):
                    cv.ell(X + math.cos(b + k * 2.1) * e * .7, Y + math.sin(b + k * 2.1) * e * .7, e * .72, e * .6, c, 255, b + k * 2.1, 7)
            else:
                cv.ell(X, Y, r.uniform(6, 10) * s, r.uniform(2.6, 4.4) * s, c, 255, r.random() * 3.14, 8)


def tex_leaf():
    r = np.random.default_rng(17)
    W, H = SIZE['leaf']
    cv = Cv(W, H, '#8CC468', mask=True, wrap=False)
    for i in range(4):
        _cluster(cv, *LEAF_SPR['sakura%d' % i], SAK if i < 3 else SAKD, r, True)
        _cluster(cv, *LEAF_SPR['green%d' % i], GRN if i < 2 else GRD, r, False)
    for i in range(2):
        _cluster(cv, *LEAF_SPR['sakuraf%d' % i], SAK, r, True, .16, .8)
        _cluster(cv, *LEAF_SPR['greenf%d' % i], GRD, r, False, .16, .8)
        x, y, w, h = LEAF_SPR['pinet%d' % i]                # 松枝：横向的一层层针叶
        for k in range(4):
            yy = y + h * (.24 + k * .17)
            ww = w * (.24 + .06 * k) * r.uniform(.85, 1.1)
            for _ in range(260):
                X = x + w / 2 + r.normal(0, ww * .55)
                Y = yy + abs(r.normal(0, 10)) - 7
                if x + 14 < X < x + w - 14 and y + 14 < Y < y + h - 12:
                    a = r.uniform(-2.7, -.45)
                    q = r.uniform(9, 16)
                    c = mix(PIN[r.integers(1, 4)], PIN[4], r.random() * (.7 if Y < yy else .1))
                    cv.line(X, Y, X + math.cos(a) * q, Y + math.sin(a) * q * .7, 2.8, c)
    for i in range(2):                                      # 杉树整株
        x, y, w, h = LEAF_SPR['cedar%d' % i]
        cx = x + w / 2
        for k in range(26):
            t = k / 25
            yy = y + 10 + t * (h - 26)
            ww = (6 + t ** .85 * (w * .43 - 6)) * r.uniform(.86, 1.08)
            for _ in range(int(14 + 34 * t)):
                X = cx + r.uniform(-1, 1) * ww
                Y = yy + abs(X - cx) / max(ww, 1) * 9 + r.uniform(-4, 6)
                lt = .55 - (X - cx) / max(ww, 1) * .35 + r.normal(0, .16)
                c = mix(PIN[1], PIN[4], np.clip(lt, 0, 1)) if r.random() < .75 else hexrgb(PIN[0])
                if x + 5 < X < x + w - 5 and y + 4 < Y < y + h - 6:
                    cv.ell(X, Y, r.uniform(5, 9), r.uniform(2.6, 4.4), haze(c, .05), 255, (X - cx) / max(ww, 1) * .7, 7)
        cv.rect(cx - 4, y + h - 18, cx + 4, y + h, '#6F574E')
    x, y, w, h = LEAF_SPR['bamboo']
    for k in range(5):
        X = x + 16 + k * 24 + r.uniform(-4, 4)
        cv.line(X, y + h, X + r.uniform(-8, 8), y + 16, 4, mix('#8DB25B', '#B7D47A', r.random()))
    for _ in range(420):
        X, Y = x + 12 + r.random() * (w - 24), y + 10 + r.random() ** 1.3 * (h * .74)
        a = r.uniform(.3, 2.8)
        cv.ell(X, Y, r.uniform(8, 13), r.uniform(1.8, 2.8), mix('#7CA653', '#D3E88F', r.random()), 255, a, 8)
    # 以下是横向循环的带子
    cv.wrap = True
    y, h = LEAF_STRIP['rape']                               # 菜の花 → 油菜花
    for _ in range(520):
        X = r.random() * W
        top = y + r.uniform(16, 52)
        lean = r.uniform(-9, 9)
        cv.line(X, y + h, X + lean, top, r.uniform(2.6, 3.8), mix('#6FA854', '#9CCB6B', r.random()))
        for _ in range(3):
            q = r.uniform(.25, .85)
            cv.ell(X + lean * q + r.uniform(-9, 9), y + h - (y + h - top) * q, r.uniform(7, 12), r.uniform(2.6, 4), mix('#6FA854', '#B0D97C', r.random()), 255, r.uniform(-.8, .8), 8)
        for _ in range(9):
            cv.ell(X + lean + r.normal(0, 7), top + r.uniform(-9, 12), r.uniform(3, 5), r.uniform(2.6, 4.2), mix('#F2BE2E', '#FFE978', r.random()), 255, r.random(), 7)
    y, h = LEAF_STRIP['tuft']
    for _ in range(2300):
        X = r.random() * W
        q = r.uniform(18, 62)
        cv.poly(((X - 2.6, y + h), (X + 2.6, y + h), (X + r.uniform(-14, 14), y + h - q)), mix('#6EA75A', '#C6E48F', r.random()))
    cv.rect(0, y + h - 7, W, y + h, '#78AE5F')
    y, h = LEAF_STRIP['bars']                               # 栏杆竖杆：2048 像素 = 16 米
    for i in range(128):
        cv.rect(i * 16 + 6, y, i * 16 + 10.4, y + h, '#F2F5F8')
    y, h = LEAF_STRIP['mesh']                               # 菱形铁丝网
    q = 32
    for i in range(W // q):
        for k in range(-1, 4):
            cv.line(i * q, y + k * q, i * q + q, y + (k + 1) * q, 3.4, '#6FBF9A') if y <= y + k * q and y + (k + 1) * q <= y + h + 16 else None
            cv.line(i * q + q, y + k * q, i * q, y + (k + 1) * q, 3.4, '#6FBF9A') if y <= y + k * q and y + (k + 1) * q <= y + h + 16 else None
    cv.md.rectangle((0, LEAF_STRIP['line'][0] * 2 - 8, W * 2, 2 * H), fill=0)
    for nm, hz in (('line', .22), ('lineb', .42)):          # 远处山脊上的树梢（带天蓝），两档远近
        _treeline(cv, *LEAF_STRIP[nm], [haze(c, hz) for c in GRD], [haze(c, hz) for c in SAK], r)
    return cv.done()


def _treeline(cv, y, h, P_, S_, r):
    W = cv.w
    cv.md.rectangle((0, y * 2, W * 2, (y + h) * 2), fill=0)
    for row in range(3):                                    # 三层圆冠，前排压后排
        X = 0
        while X < W:
            w = r.uniform(34, 72) * (1 - .10 * row)
            t = (.86, .60, .34)[row] * r.uniform(.66, 1.06)
            p = S_ if r.random() < .10 else P_
            top = y + h - h * t
            cv.ell(X, top + w * .40, w * .50, w * .40, p[0], 255, 0, 16)
            for _ in range(60):
                a, q = r.random() * 6.28, math.sqrt(r.random())
                px, py = X + math.cos(a) * q * w * .5, top + w * .40 + math.sin(a) * q * w * .40
                lt = np.clip(.84 - (py - top) / (w * .95), 0, 1) * 3.2
                cv.ell(px, max(py, y + 5), r.uniform(4, 8), r.uniform(3, 5.5), mix(p[int(lt)], p[int(lt) + 1], lt - int(lt)), 255, r.random() * 3, 7)
            X += w * .56
        cv.rect(0, y + h - (40, 30, 16)[row], W, y + h, mix(P_[0], P_[1], .35 * row))


# ---------------------------------------------------------------- 天际线：16 种立面，每种铺满整栋楼高
def tex_skyline():
    r = np.random.default_rng(18)
    W, H = SIZE['skyline']
    cv = Cv(W, H, '#8FB6DC', wrap=False)
    for i in range(16):
        x, y, w, h = (i % 8) * 256, (i // 8) * 512, 256, 512
        style = i % 8
        top, mid, bot = [('#CFE6FB', '#8DBBEA', '#6F9FDB'), ('#C3DDF7', '#7FAFE4', '#6A98D6'), ('#D9ECFB', '#A3C9EF', '#83AEE2'),
                         ('#BFD9F5', '#86B2E6', '#7AA6DE')][(i * 5 + i // 8) % 4]
        cv.grad(x, y, x + w, y + h, [(0, top), (.38, mid), (1, bot)])
        n = L.Noise(100 + i)                                # 玻璃里映着的云
        for _ in range(16):
            cx, cy = x + r.random() * w, y + r.uniform(.03, .6) * h
            for _ in range(6):
                X, Y = cx + r.normal(0, 26), cy + r.normal(0, 7)
                q = r.uniform(14, 40)
                X = min(max(X, x + q), x + w - q)
                cv.ell(X, min(max(Y, y + 8), y + h - 8), q, q * .28, '#EAF5FE', 80, 0, 14)
        fl = (40, 32, 36, 44, 30, 40, 34, 26)[style]
        line, dark = haze('#FFFFFF', .30), haze('#4E7FC4', .25)
        for k in range(fl + 1):
            yy = y + k * h / fl
            if style in (0, 3, 5):                          # 横向楼层线
                cv.rect(x, yy - 1.6, x + w, yy + 1.2, line, 165)
                cv.rect(x, yy + 1.2, x + w, yy + 3.4, dark, 120)
            elif style in (2, 6):                           # 石材横带 + 窗洞
                cv.rect(x, yy - h / fl * .24, x + w, yy + h / fl * .24, haze('#FBF3E6' if i < 8 else '#E9EEF5', .34))
                cv.rect(x, yy + h / fl * .24, x + w, yy + h / fl * .32, dark, 120)
            else:
                cv.rect(x, yy - .8, x + w, yy + .8, line, 150)
        nm = (16, 24, 12, 8, 20, 32, 14, 18)[style]
        for k in range(nm + 1):
            xx = x + k * w / nm
            if style in (1, 4, 7):                          # 竖向翼片
                q = 3.2 if style != 4 else 5.4
                cv.rect(max(x, xx - q / 2), y, min(x + w, xx + q / 2), y + h, line, 175)
                cv.rect(min(x + w - 1, xx + q / 2), y, min(x + w, xx + q / 2 + 2.4), y + h, dark, 110)
            elif style in (2, 6):
                cv.rect(max(x, xx - 4.4), y, min(x + w, xx + 4.4), y + h, haze('#FBF3E6' if i < 8 else '#E9EEF5', .34))
            else:
                cv.rect(max(x, xx - .9), y, min(x + w, xx + .9), y + h, line, 130)
        for _ in range(70):                                 # 个别窗格更亮或更暗
            a, b = r.integers(nm), r.integers(fl)
            cv.rect(x + a * w / nm + 2, y + b * h / fl + 4, x + (a + 1) * w / nm - 2, y + (b + 1) * h / fl - 2, '#EAF6FF' if r.random() < .6 else dark, 95)
        if style in (0, 4, 5):                              # 设备层
            for q in (.30, .66):
                yy = y + h * q
                cv.rect(x, yy, x + w, yy + h / fl, dark, 170)
                for k in range(32):
                    cv.rect(x + k * 8, yy, x + k * 8 + 3, yy + h / fl, line, 120)
        cv.rect(x, y, x + w, y + 6, line)
    return cv.done()


SIGN = {}
_sign_defs = []


def _sg(name, x, y, w, h):
    SIGN[name] = (x, y, w, h)


for _n, *_r in (('bridge_n', 0, 0, 256, 96), ('bridge_s', 256, 0, 256, 96), ('xing', 512, 0, 256, 128), ('xing2', 768, 0, 256, 128), ('stop', 1024, 0, 128, 128),
                ('train', 1152, 0, 128, 128), ('sos', 1280, 0, 128, 128), ('cable', 1408, 0, 384, 96), ('okumiya', 1792, 0, 256, 96),
                ('closed', 0, 128, 384, 96), ('detour', 384, 128, 256, 96), ('harbor', 640, 128, 384, 96), ('coast', 1024, 128, 384, 128), ('tunnel', 1408, 128, 384, 96),
                ('kiosk', 1792, 128, 256, 96), ('shop0', 0, 256, 256, 80), ('shop1', 256, 256, 256, 80), ('shop2', 512, 256, 256, 80), ('shop3', 768, 256, 256, 80),
                ('shop4', 1024, 256, 256, 80), ('shop5', 1280, 256, 256, 80), ('shop6', 1536, 256, 256, 80), ('shop7', 1792, 256, 256, 80),
                ('v0', 0, 352, 80, 320), ('v1', 80, 352, 80, 320), ('v2', 160, 352, 80, 320), ('v3', 240, 352, 80, 320), ('v4', 320, 352, 80, 320), ('v5', 400, 352, 80, 320),
                ('bill0', 512, 352, 384, 192), ('bill1', 896, 352, 384, 192), ('bill2', 1280, 352, 384, 192), ('bill3', 1664, 352, 384, 192),
                ('arrow_l', 512, 560, 128, 64), ('arrow_r', 640, 560, 128, 64), ('ropeb', 768, 560, 256, 64), ('mast', 1024, 560, 256, 96), ('limit', 1280, 560, 96, 96), ('noentry', 1376, 560, 96, 96),
                ('curve', 1472, 560, 96, 96), ('plate_n', 1568, 560, 192, 96), ('plate_s', 1760, 560, 192, 96),
                ('dir_e', 0, 688, 448, 176), ('dir_w', 448, 688, 448, 176), ('ferry', 896, 688, 384, 96), ('hall', 1280, 688, 384, 96), ('bus', 1664, 688, 128, 160),
                ('mark_stop', 0, 880, 256, 128), ('torii', 256, 880, 96, 128), ('info', 352, 880, 224, 144), ('crane', 576, 880, 384, 96), ('sky0', 960, 800, 288, 112), ('sky1', 1248, 800, 288, 112), ('sky2', 960, 912, 288, 112), ('sky3', 1248, 912, 288, 112)):
    _sg(_n, *_r)


def tex_signs():
    r = np.random.default_rng(19)
    W, H = SIZE['signs']
    cv = Cv(W, H, '#E8E6E2', wrap=False)

    def plate(n, bg, t, size, c, edge=None, sub=None, sc=None, serif=False):
        x, y, w, h = SIGN[n]
        cv.rect(x, y, x + w, y + h, bg if edge is None else edge)
        if edge is not None:
            cv.rect(x + 5, y + 5, x + w - 5, y + h - 5, bg)
        cv.text(x + w / 2, y + h / 2 - (h * .14 if sub else 0), t, size, c, serif=serif)
        if sub:
            cv.text(x + w / 2, y + h * .78, sub, size * .36, sc or c, bold=False)
        return x, y, w, h
    plate('bridge_n', '#6B5A50', '镜见桥', 62, '#F6E2B4', '#D9B978', serif=True)
    plate('bridge_s', '#6B5A50', '潜川桥', 62, '#F6E2B4', '#D9B978', serif=True)
    plate('plate_n', '#FFFFFF', '镜见桥', 44, '#2F4C7E', '#4384CF')
    plate('plate_s', '#FFFFFF', '潜川桥', 44, '#2F4C7E', '#4384CF')
    x, y, w, h = SIGN['xing']
    cv.rect(x, y, x + w, y + h, '#FFFFFF')
    cv.rect(x, y, x + w, y + 14, '#E4584E')
    cv.text(x + w / 2, y + 48, '小心火车', 46, '#D8443B')
    cv.text(x + w / 2, y + 96, '一停 二看 三通过', 25, '#33405F')
    x, y, w, h = SIGN['xing2']
    cv.rect(x, y, x + w, y + h, '#F9CB3E')
    cv.rect(x + 6, y + 6, x + w - 6, y + h - 6, '#3B3E4A')
    cv.rect(x + 10, y + 10, x + w - 10, y + h - 10, '#F9CB3E')
    cv.text(x + w / 2, y + 44, '道口', 52, '#33363F')
    cv.text(x + w / 2, y + 95, '栏杆放下 禁止穿行', 22, '#33363F')
    x, y, w, h = SIGN['stop']
    cv.rect(x, y, x + w, y + h, '#FFFFFF')
    t = np.radians(np.arange(8) * 45 + 22.5)
    cv.poly(np.stack([x + 64 + 62 * np.cos(t), y + 64 + 62 * np.sin(t)], 1), '#FFFFFF')
    cv.poly(np.stack([x + 64 + 57 * np.cos(t), y + 64 + 57 * np.sin(t)], 1), '#DB3F38')
    cv.text(x + 64, y + 62, '停', 66, '#FFFFFF')
    x, y, w, h = SIGN['train']
    cv.rect(x, y, x + w, y + h, '#F9CB3E')
    cv.poly(((x + 64, y + 4), (x + 124, y + 120), (x + 4, y + 120)), '#33363F')
    cv.poly(((x + 64, y + 18), (x + 113, y + 113), (x + 15, y + 113)), '#F9CB3E')
    cv.rrect(x + 44, y + 58, x + 84, y + 94, 7, '#33363F')
    cv.rect(x + 50, y + 64, x + 78, y + 77, '#F9CB3E')
    cv.ell(x + 53, y + 86, 3.4, 3.4, '#F9CB3E')
    cv.ell(x + 75, y + 86, 3.4, 3.4, '#F9CB3E')
    cv.line(x + 40, y + 106, x + 50, y + 94, 4, '#33363F')
    cv.line(x + 88, y + 106, x + 78, y + 94, 4, '#33363F')
    x, y, w, h = SIGN['sos']
    cv.rect(x, y, x + w, y + h, '#E4584E')
    cv.text(x + 64, y + 34, '紧急', 38, '#FFFFFF')
    cv.text(x + 64, y + 74, '按钮', 38, '#FFFFFF')
    cv.rect(x + 14, y + 100, x + 114, y + 116, '#FFFFFF')
    cv.text(x + 64, y + 107, '发现险情请按下', 13, '#D8443B')
    plate('cable', '#3F7F6E', '镜原山缆车', 54, '#FFFFFF', '#F3E6C8', 'KAGAMIYAMA ROPEWAY')
    plate('okumiya', '#7A5440', '奥宫参道', 52, '#FBF2DE', '#5D4336', serif=True)
    x, y, w, h = SIGN['closed']
    cv.rect(x, y, x + w, y + h, '#FFFFFF')
    for k in range(12):
        cv.poly(((x + k * 32 + 16, y), (x + k * 32 + 32, y), (x + k * 32 + 16, y + 16), (x + k * 32, y + 16)), '#F08B3C')
        cv.poly(((x + k * 32 + 16, y + h - 16), (x + k * 32 + 32, y + h - 16), (x + k * 32 + 16, y + h), (x + k * 32, y + h)), '#F08B3C')
    cv.text(x + w / 2, y + h / 2 - 1, '前方施工 禁止通行', 38, '#33405F')
    plate('detour', '#F9CB3E', '请绕行', 56, '#33363F', '#33363F')
    plate('harbor', '#F4F7FA', '镜原渔港', 60, '#2F5F9E', '#2F5F9E')
    x, y, w, h = SIGN['coast']
    cv.rrect(x, y, x + w, y + h, 10, '#FFFFFF')
    cv.rrect(x + 5, y + 5, x + w - 5, y + h - 5, 8, '#3568B0')
    cv.text(x + w / 2, y + 36, '滨海路', 46, '#FFFFFF')
    cv.text(x + 96, y + 92, '← 新城', 32, '#FFFFFF')       # 牌子朝北，看牌的人左手是东
    cv.text(x + w - 104, y + 92, '渔港 →', 32, '#FFFFFF')
    plate('tunnel', '#6C6A72', '镜 见 隧 道', 52, '#F3EDE0', '#A9A5A8', serif=True)
    plate('kiosk', '#FFF6E6', '海风小铺', 50, '#E07858', '#F0A06A')
    for i, (t, bg, c) in enumerate((('镜屋澡堂', '#3F6FA8', '#FFFFFF'), ('春日面馆', '#D9564A', '#FFF4DC'), ('云端咖啡', '#7A5945', '#FBEBD0'), ('小满花店', '#F6C6D6', '#A3476B'),
                                    ('北辰药房', '#3FA277', '#FFFFFF'), ('西岸书屋', '#4A5F86', '#F8EFD8'), ('河畔洋食', '#F2B24D', '#5B3A28'), ('海豚洗衣', '#8CC6EC', '#22497E'))):
        plate('shop%d' % i, bg, t, 50, c, mix(bg, '#FFFFFF', .45))
    for i, (t, bg, c) in enumerate((('鲜鱼料理', '#2F5F9E', '#FFFFFF'), ('温泉', '#D9564A', '#FFFFFF'), ('公寓招租', '#F4F2EC', '#3F6FA8'), ('镜原酒店', '#5A4A78', '#FBE9B8'), ('停车场', '#3568B0', '#FFFFFF'), ('补习学堂', '#F2B24D', '#4A3426'))):
        x, y, w, h = SIGN['v%d' % i]
        cv.rect(x, y, x + w, y + h, mix(bg, '#FFFFFF', .4))
        cv.rect(x + 5, y + 5, x + w - 5, y + h - 5, bg)
        if t == '停车场':
            cv.text(x + 40, y + 52, 'P', 66, '#FFFFFF')
            cv.vtext(x + 40, y + 140, t, 54, c)
        else:
            q = min(62, 270 / len(t))
            cv.vtext(x + 40, y + h / 2 - (len(t) - 1) * q * .56 - 2, t, q, c, gap=1.12)
    b = [SIGN['bill%d' % i] for i in range(4)]
    x, y, w, h = b[0]                                       # 樱花祭
    cv.grad(x, y, x + w, y + h, [(0, '#FBDCE7'), (1, '#F3A9C4')])
    for _ in range(46):
        q, a = r.uniform(4, 10), r.random() * 6
        X, Y = x + 12 + r.random() * (w - 24), y + 12 + r.random() * (h - 24)
        for k in range(5):
            cv.ell(X + math.cos(a + k * 1.257) * q * .7, Y + math.sin(a + k * 1.257) * q * .7, q * .62, q * .42, '#FFF5F8', 235, a + k * 1.257, 8)
    cv.text(x + w / 2, y + 78, '潜川樱花祭', 62, '#FFFFFF', stroke=4, sc='#D7608F')
    cv.text(x + w / 2, y + 144, '4月5日 — 4月19日  河堤公园', 23, '#A33E6C')
    x, y, w, h = b[1]                                       # 终端广告
    cv.grad(x, y, x + w, y + h, [(0, '#25344F'), (1, '#1B4B57')])
    cv.text(x + 30, y + 58, '> 你好，镜原', 48, '#5CE39B', anchor='lm')
    cv.rect(x + 326, y + 34, x + 348, y + 82, '#5CE39B')
    cv.text(x + 30, y + 128, 'MIRROR TELECOM  镜原通信', 24, '#CFF5E1', anchor='lm')
    x, y, w, h = b[2]                                       # 汽水
    cv.grad(x, y, x + w, y + h, [(0, '#BDE6FA'), (1, '#4FA4E0')])
    for _ in range(40):
        cv.ell(x + 12 + r.random() * (w - 24), y + 10 + r.random() * (h - 20), *(2 * [r.uniform(3, 9)]), '#FFFFFF', 120)
    cv.text(x + w / 2, y + 80, '晴空汽水', 72, '#FFFFFF', stroke=4, sc='#2C74B8')
    cv.text(x + w / 2, y + 150, '一口就是海边', 28, '#FFFFFF')
    x, y, w, h = b[3]                                       # 房产
    cv.grad(x, y, x + w, y + h, [(0, '#FFF6E4'), (1, '#F8D9B0')])
    for k in range(7):
        hh = (52, 90, 70, 118, 84, 60, 96)[k]
        cv.rect(x + 24 + k * 50, y + h - hh * .7, x + 62 + k * 50, y + h, mix('#F0A878', '#FFFFFF', .1 * k), 120)
    cv.text(x + w / 2, y + 74, '新城·海景公寓', 50, '#B4573A')
    cv.text(x + w / 2, y + 130, '春季开放参观', 30, '#8A5A44')
    for n, d in (('arrow_l', -1), ('arrow_r', 1)):          # 列车方向指示
        x, y, w, h = SIGN[n]
        cv.rect(x, y, x + w, y + h, '#3B3E4A')
        cx, cy = x + 64, y + 32
        cv.poly(((cx + d * 44, cy), (cx + d * 14, cy - 23), (cx + d * 14, cy - 9), (cx - d * 44, cy - 9), (cx - d * 44, cy + 9), (cx + d * 14, cy + 9), (cx + d * 14, cy + 23)), '#FF6A5C')
    plate('ropeb', '#3F7F6E', '展望台 →', 42, '#FFFFFF')
    plate('mast', '#F4F7FA', '镜原山电视塔', 36, '#D8443B', '#D8443B')
    for n, t in (('limit', '40'),):
        x, y, w, h = SIGN[n]
        cv.rect(x, y, x + w, y + h, '#FFFFFF')
        cv.ell(x + 48, y + 48, 46, 46, '#DB3F38', n=34)
        cv.ell(x + 48, y + 48, 36, 36, '#FFFFFF', n=34)
        cv.text(x + 48, y + 46, t, 44, '#2B2F3D')
    x, y, w, h = SIGN['noentry']
    cv.rect(x, y, x + w, y + h, '#FFFFFF')
    cv.ell(x + 48, y + 48, 46, 46, '#DB3F38', n=34)
    cv.rect(x + 16, y + 39, x + 80, y + 57, '#FFFFFF')
    x, y, w, h = SIGN['curve']
    cv.rect(x, y, x + w, y + h, '#3F6FB4')
    cv.poly(((x + 26, y + 16), (x + 46, y + 16), (x + 74, y + 48), (x + 46, y + 80), (x + 26, y + 80), (x + 54, y + 48)), '#FFFFFF')
    for n, a, b2, c2 in (('dir_e', '新城区', '镜见隧道', '国道 16'), ('dir_w', '西山梯田', '镜原渔港', '县道 7')):
        x, y, w, h = SIGN[n]
        cv.rrect(x, y, x + w, y + h, 14, '#FFFFFF')
        cv.rrect(x + 6, y + 6, x + w - 6, y + h - 6, 11, '#2F7D5C')
        cv.text(x + 52, y + 56, '↑', 64, '#FFFFFF')
        cv.text(x + 100, y + 56, a, 50, '#FFFFFF', anchor='lm')
        cv.text(x + 52, y + 124, '→' if n == 'dir_e' else '←', 58, '#FFFFFF')
        cv.text(x + 100, y + 124, b2, 46, '#FFFFFF', anchor='lm')
        cv.rrect(x + w - 134, y + 22, x + w - 20, y + 60, 7, '#3568B0')
        cv.text(x + w - 77, y + 40, c2, 24, '#FFFFFF')
    plate('ferry', haze('#2F5F9E', .35), '镜海渡轮', 58, '#FFFFFF')
    plate('hall', haze('#3E6FB5', .40), '镜原国际会议中心', 40, '#FFFFFF')
    x, y, w, h = SIGN['bus']
    cv.rect(x, y, x + w, y + h, '#FFFFFF')
    cv.ell(x + 64, y + 46, 40, 40, '#3568B0', n=30)
    cv.text(x + 64, y + 44, '车', 48, '#FFFFFF')
    cv.text(x + 64, y + 106, '海堤', 32, '#33405F')
    cv.rect(x + 14, y + 130, x + 114, y + 134, '#9CA6B8')
    cv.rect(x + 14, y + 142, x + 114, y + 146, '#9CA6B8')
    x, y, w, h = SIGN['mark_stop']                          # 路面字：停
    cv.rect(x, y, x + w, y + h, '#8D919F')
    cv.text(x + w / 2, y + h / 2, '停', 108, '#F4F4F0')
    x, y, w, h = SIGN['torii']
    cv.rect(x, y, x + w, y + h, '#33363F')
    cv.vtext(x + 48, y + 34, '奥宫', 46, '#F3D48A', serif=True)
    x, y, w, h = SIGN['info']                               # 观景说明牌
    cv.rect(x, y, x + w, y + h, '#F6EFE0')
    cv.rect(x + 6, y + 6, x + w - 6, y + 34, '#3F7F6E')
    cv.text(x + w / 2, y + 19, '镜原湾眺望图', 20, '#FFFFFF')
    cv.rect(x + 12, y + 42, x + w - 12, y + 96, '#BFE0F4')
    cv.rect(x + 12, y + 76, x + w - 12, y + 96, '#5FA6DC')
    for k, (a, hh) in enumerate(((26, 14), (40, 22), (52, 30), (66, 18), (150, 9), (178, 11))):
        cv.rect(x + a, y + 76 - hh, x + a + 9, y + 76, '#8FB2DA')
    for q in range(4):
        cv.rect(x + 14, y + 104 + q * 9, x + w - 20 - q * 22, y + 108 + q * 9, '#8A8FA2')
    plate('crane', haze('#D9564A', .42), '镜原港', 62, '#FFFFFF')
    for i, (t, bg, c) in enumerate((('镜原通信', '#3FBF7F', '#FFFFFF'), ('潜川重工', '#3E6FB5', '#FFFFFF'), ('海湾银行', '#D9564A', '#FFFFFF'), ('云图科技', '#F4F7FA', '#3E6FB5'))):
        plate('sky%d' % i, haze(bg, .34), t, 54, c)
    return cv.done()


def tex_sea():
    """海面：U 沿方位循环，V 从近（下）到海平线（上）；越远越淡，横向短笔触越来越细密。"""
    r = np.random.default_rng(20)
    W, H = SIZE['sea']
    cv = Cv(W, H, ss=1)
    st = [(0, '#A9CFF3'), (.05, '#93C3F0'), (.16, '#6FAFEA'), (.34, '#4F9BE2'), (.58, '#3C8BD9'), (.82, '#3785D2'), (1, '#4C97CF')]
    cv.grad(0, 0, W, H, st)
    ts = np.array([a for a, _ in st])
    cs = np.array([hexrgb(c) for _, c in st])

    def base(t):
        return np.array([np.interp(t, ts, cs[:, i]) for i in range(3)])
    for _ in range(5200):
        t = r.random() ** 1.0
        y = 2 + t * (H - 4)
        w = (8 + 120 * t ** 1.3) * r.uniform(.4, 1.3)
        h = (.8 + 5.2 * t ** 1.4) * r.uniform(.6, 1.2)
        k = r.random()
        c = mix(base(t), '#FFFFFF', .30) if k < .42 else mix(base(t), '#1F63B4', .26) if k < .86 else mix(base(t), '#5FD0D8', .28)
        cv.ell(r.random() * W, y, w, h, c, int(60 + 90 * r.random()), 0, 14)
    for _ in range(1500):                                   # 碎光
        t = r.random() ** 1.6 * .8
        y = 6 + t * (H - 12)
        w = (3 + 30 * t) * r.uniform(.5, 1.3)
        cv.ell(r.random() * W, y, w, max(.8, 2.6 * t + .8), '#F4FBFF', int(120 + 110 * r.random()), 0, 10)
    return cv.done()


def tex_river():
    """潜川河：V 从西岸（下）到东岸（上）；上沿映着樱花带和护岸。"""
    r = np.random.default_rng(21)
    W, H = SIZE['river']
    cv = Cv(W, H)
    cv.grad(0, 0, W, H, [(0, '#7C93A8'), (.03, '#8FA0B0'), (.07, '#C9A9C6'), (.14, '#C7B4D8'), (.22, '#93BBE4'), (.42, '#7DB6E8'), (.75, '#5FA2DB'), (1, '#4C8DC4')])
    for _ in range(260):                                    # 樱花倒影：竖向短抹
        x, y = r.random() * W, r.uniform(.03, .18) * H
        cv.ell(x, y, r.uniform(8, 26), r.uniform(10, 26), mix('#F3BBD0', '#E4A3C4', r.random()), 80)
    for _ in range(2100):
        t = r.random()
        y = t * H
        k = r.random()
        c = '#FFFFFF' if k < .5 else '#3F7FC4' if k < .85 else '#7FD3DA'
        cv.ell(r.random() * W, y, r.uniform(8, 46), r.uniform(.9, 2.6), c, int(r.uniform(50, 130)), 0, 12)
    for _ in range(170):
        cv.ell(r.random() * W, r.uniform(.2, .95) * H, r.uniform(5, 18), r.uniform(1.2, 2.4), '#FFFFFF', 230, 0, 10)
    for _ in range(120):                                    # 漂着的花瓣
        cv.ell(r.random() * W, r.uniform(.03, .4) * H, 2.4, 1.6, '#FFE3EC', 255, 0, 7)
    return cv.done()


def tex_mount():
    r = np.random.default_rng(22)
    W, H = SIZE['mount']
    cv = Cv(W, H, ss=1)

    def forest(y, h, hz, pal, sak, size, k):
        p = [haze(c, hz) for c in pal]
        s = [haze(c, hz) for c in SAK]
        cv.grad(0, y, W, y + h, [(0, p[2]), (.6, p[1]), (1, mix(p[1], HAZE, .45))])
        n, n2 = L.Noise(31 + y), L.Noise(77 + y)
        pts = [(r.random() * W, r.random()) for _ in range(k)]
        pts.sort(key=lambda q: q[1])
        per = lambda f, x, t, a, b: (1 - x / W) * float(f(x / W * a, t * b)) + x / W * float(f(x / W * a - a, t * b))
        for x, t in pts:
            yy = y + 6 + t * (h - 12)
            q = size * r.uniform(.7, 1.25)
            v = per(n, x, t, 16, 3.0) + .35 * per(n2, x, t, 44, 8)
            u = s if r.random() < min(.72, max(0, v - sak) * 2.2) else p     # 樱花一棵一棵地散在林子里，成簇但不成块
            gu = max(0, per(n2, x, t, 26, 1.1)) * .55                        # 顺坡往下的沟，暗一点
            f = max(0, (t - .55) / .45) * .45                # 山脚起雾
            c = lambda i, a: mix(mix(mix(u[i], u[min(4, i + 1)], a), p[0], gu if i else gu * .5), HAZE, f)
            cv.ell(x, yy + q * .25, q, q * .82, c(0, .3), 215, 0, 12)
            cv.ell(x, yy, q * .92, q * .72, c(1, .4 + .5 * r.random()), 255, 0, 12)
            cv.ell(x - q * .22, yy - q * .22, q * .58, q * .40, c(2, .3 + .6 * r.random()), 235, 0, 10)
            cv.ell(x - q * .32, yy - q * .34, q * .26, q * .17, c(3, .5), 210, 0, 8)
    y, h = MOUNT['floor']
    cv.grad(0, y, W, y + h, [(0, '#6FA362'), (1, '#4E8060')])
    for _ in range(3000):
        cv.ell(r.random() * W, y + 5 + r.random() * (h - 10), r.uniform(4, 13), r.uniform(3, 7), mix('#4A7E5A', '#93C372', r.random()), 200, 0, 8)
    forest(*MOUNT['mid'], .22, GRD, .26, 11, 9000)
    forest(*MOUNT['midb'], .42, GRD, .40, 8, 8000)
    for n, a, b, c in (('far1', '#7FAAE0', '#8DB6E6', '#B4D3F3'), ('far2', '#95BCEA', '#A3C6EE', '#C0DBF6'), ('far3', '#AACBF0', '#B4D2F3', '#C9E1F8')):
        y, h = MOUNT[n]
        cv.grad(0, y, W, y + h, [(0, a), (.45, b), (1, c)])
        for _ in range(150):                                # 山褶：斜着的淡笔触
            x, t = r.random() * W, r.uniform(.05, .7)
            q = r.uniform(40, 130)
            cv.line(x, y + 4 + t * (h - 8), x + q * r.choice((-1, 1)), min(y + h - 4, y + 4 + t * (h - 8) + q * r.uniform(.2, .5)), r.uniform(3, 9), mix(a, '#FFFFFF' if r.random() < .5 else '#5F8FD0', .13), 40)
    return cv.done()


def tex_paddy():
    """梯田一条 1024×128 = 64 米，共四条：蓄水、插秧、油菜花、旱地菜畦（已带第 2 档天蓝）。"""
    r = np.random.default_rng(23)
    W, H = SIZE['paddy']
    cv = Cv(W, H)
    HH = lambda c: haze(c, .14)
    for k in range(4):
        y, h = k * 128, 128
        base = ('#9CCBEF', '#A8D0E8', '#F2CF4C', '#B9A07E')[k]
        cv.grad(0, y, W, y + h, [(0, HH(mix(base, '#FFFFFF', .28))), (1, HH(base))])
        if k < 2:
            for _ in range(60):                             # 倒映的云
                x, yy = r.random() * W, y + r.uniform(12, h - 26)
                for _ in range(4):
                    cv.ell(x + r.normal(0, 24), min(max(yy + r.normal(0, 5), y + 8), y + h - 14), r.uniform(12, 34), r.uniform(3, 7), HH('#FFFFFF'), 130, 0, 12)
        if k == 1:
            for i in range(14):
                for x in range(0, W, 9):
                    cv.line(x + r.uniform(-1, 1), y + 14 + i * 8, x + r.uniform(-2, 2), y + 8 + i * 8, 2.6, HH(mix('#6FB35C', '#A5D873', r.random())))
        if k == 2:
            for _ in range(2600):
                cv.ell(r.random() * W, y + 5 + r.random() * (h - 14), r.uniform(3, 6), r.uniform(2, 3.4), HH(mix('#F6C733', '#FFF08A', r.random()) if r.random() < .8 else '#8FC065'), 255, 0, 7)
        if k == 3:
            for i in range(9):
                yy = y + 12 + i * 12
                cv.rect(0, yy, W, yy + 4, HH('#8F7758'), 160)
                for x in range(0, W, 12):
                    cv.ell(x + r.uniform(-2, 2), yy - 2, 5, 3.4, HH(mix('#7DBB62', '#B9DF82', r.random())), 255, 0, 8)
        for x in np.cumsum(r.uniform(130, 210, 9)):         # 田埂
            if x < W - 60:
                cv.poly(((x - 5, y), (x + 5, y), (x + 11, y + h), (x - 3, y + h)), HH('#8EBB6C'))
                cv.poly(((x - 5, y), (x, y), (x + 3, y + h), (x - 3, y + h)), HH('#B8DB8A'))
        cv.rect(0, y + h - 9, W, y + h, HH('#8EBB6C'))
        cv.rect(0, y + h - 9, W, y + h - 5, HH('#BBDD8C'))
        cv.rect(0, y, W, y + 4, HH('#7FAE66'))
    return cv.done()


def quant(im, n=256):
    """压成 8 位调色板图，体积降到三分之一，肉眼看不出。"""
    return im.quantize(n, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE) if im.mode == 'RGB' else im


JOBS = dict(palette=tex_palette, strips=tex_strips, ground=tex_ground, track=tex_track, windows=tex_windows, detail=tex_detail, crown=tex_crown,
            leaf=tex_leaf, skyline=tex_skyline, signs=tex_signs, sea=tex_sea, river=tex_river, mount=tex_mount, paddy=tex_paddy)
FLAT = {'strips', 'strips_far', 'ground', 'track', 'windows', 'windows_far', 'detail', 'crown', 'signs', 'paddy', 'mount', 'skyline'}


def _job(a):
    name, out = a
    r = JOBS[name]()
    ims = {name: r} if not isinstance(r, tuple) else {name: r[0], name + '_far': r[1]}
    for n, im in ims.items():
        assert im.size == SIZE[n], (n, im.size)
        (quant(im) if n in FLAT else im).save(Path(out) / (n + '.png'), optimize=True)
    return name


def build(out, only=None):
    """四个进程并行，每张图用自己的种子，结果与顺序无关。"""
    from multiprocessing import get_context
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    order = ['leaf', 'ground', 'strips', 'track', 'mount', 'crown', 'windows', 'sea', 'skyline', 'signs', 'detail', 'paddy', 'river', 'palette']
    jobs = [(n, str(out)) for n in order if not only or n in only]
    with get_context('spawn').Pool(4) as p:
        for n in p.imap_unordered(_job, jobs):
            pass


if __name__ == '__main__':
    import sys
    build(sys.argv[1], sys.argv[2:] or None)
