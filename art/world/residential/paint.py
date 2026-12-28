"""手绘感贴图：全部由脚本画，固定种子。画的同时登记每块图的 UV，返回 REG。

REG[名字] = dict(mat, kind, u0, v0, u1, v1, w, h)，w、h 是这块图代表的米数。
kind: sw 色块（面拉满，长边沿 u）｜rect 整张图对一个面｜cell 可平铺格（网格要按格切开）｜band 横向无限平铺的带
"""
import math, zlib
from multiprocessing import get_context
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from scipy.ndimage import gaussian_filter
from scipy.spatial import cKDTree

FONT = '/usr/share/fonts/opentype/noto/NotoSansCJK-%s.ttc'
SC = 2                                   # ttc 里 Noto Sans CJK SC 的序号
PX = 120                                 # 平铺格每米像素


def seed_of(*a):
    return zlib.crc32(repr(a).encode())


def hexf(s):
    return np.array([int(s[i:i + 2], 16) for i in (1, 3, 5)], np.float32) / 255


def hexi(s, a=255):
    return tuple(int(s[i:i + 2], 16) for i in (1, 3, 5)) + ((a,) if a is not None else ())


def mixhex(a, b, t):
    c = hexf(a) * (1 - t) + hexf(b) * t
    return '#%02X%02X%02X' % tuple(int(round(float(x) * 255)) for x in c)


def font(size, weight='Bold'):
    return ImageFont.truetype(FONT % weight, size, index=SC)


def post(m, levels, soft=.35):
    """把连续噪声压成几档带软边的色块，看着像笔触，不像噪点。"""
    x = (m * .5 + .5) * levels
    f = np.floor(x)
    r = np.clip((x - f - .5) / soft + .5, 0, 1)
    return ((f + r) / levels) * 2 - 1


class Cv:
    def __init__(s, w, h, col, seed=0, wrap=('wrap', 'wrap')):
        s.w, s.h, s.seed, s.k = w, h, seed, 0
        s.wrap = list(wrap)
        s.a = np.empty((h, w, 3), np.float32)
        s.a[:] = hexf(col)
        s.y, s.x = np.mgrid[0:h, 0:w].astype(np.float32)

    def rng(s):
        s.k += 1
        return np.random.default_rng(seed_of(s.seed, s.k))

    def noise(s, sig):
        g = gaussian_filter(s.rng().standard_normal((s.h, s.w)).astype(np.float32), sig, mode=s.wrap)
        return np.clip(g / (g.std() + 1e-9) / 2.1, -1, 1)

    def tone(s, m, amt):
        """m>0 往暖亮走，m<0 往冷暗走。"""
        up = np.clip(m, 0, 1)[..., None] * amt
        dn = np.clip(-m, 0, 1)[..., None] * amt
        s.a = s.a * (1 + up * np.array([1.05, 1.0, .82], np.float32)) * (1 - dn * np.array([1.1, 1.08, .72], np.float32))

    def mix(s, mask, col, alpha=1.):
        m = np.clip(mask, 0, 1)[..., None] * alpha
        s.a = s.a * (1 - m) + (hexf(col) if isinstance(col, str) else col) * m

    def patches(s, sig=(16, 34), amt=.02, levels=3):
        s.tone(post(s.noise(sig), levels), amt)

    def strokes(s, sig=(2.2, 26), amt=.014, levels=4):
        s.tone(post(s.noise(sig), levels, .5), amt)

    def overlay(s, fn, alpha=1., ss=2):
        """用 PIL 在 2 倍画布上画矢量，再缩回来叠上；fn(draw, scale)。"""
        im = Image.new('RGBA', (s.w * ss, s.h * ss), (0, 0, 0, 0))
        fn(ImageDraw.Draw(im), ss)
        im = im.resize((s.w, s.h), Image.LANCZOS)
        o = np.asarray(im, np.float32) / 255
        m = o[..., 3:] * alpha
        s.a = s.a * (1 - m) + o[..., :3] * m

    def img(s):
        return Image.fromarray((np.clip(s.a, 0, 1) * 255 + .5).astype(np.uint8), 'RGB')


def stones(c, ids, d, gx, gy, tones, joint, jw=1.6, hi=.16, lo=.14, rim=4.):
    """石块/瓷砖通用上色：每块一个色，上沿提亮、下沿压暗、缝用 joint 色。d 是到缝的像素距离。"""
    n = int(ids.max()) + 1
    r = c.rng()
    pal = np.array([hexf(t) for t in tones])
    col = pal[r.integers(0, len(pal), n)] * (1 + r.normal(0, .012, (n, 1)))
    c.a = col[ids].astype(np.float32)
    edge = np.clip((jw + rim - d) / rim, 0, 1)
    lit = np.clip(gy * .92 + gx * .38, -1, 1)
    c.tone(edge * np.clip(lit, 0, 1), hi)
    c.tone(-edge * np.clip(-lit, 0, 1), lo)
    c.mix(np.clip(jw - d + .5, 0, 1), joint)


def rect_ids(c, tw, th, shift=.5, wob=0.):
    x, y = c.x.copy(), c.y.copy()
    if wob:
        x += c.noise(9) * wob
        y += c.noise(9) * wob
    row = np.floor(y / th)
    nx = max(1, round(c.w / tw))
    xx = x / tw + (row % 2) * shift
    colm = np.floor(xx)
    fx, fy = xx - colm, y / th - row
    dx, dy = np.minimum(fx, 1 - fx) * tw, np.minimum(fy, 1 - fy) * th
    d = np.minimum(dx, dy)
    gx = np.where(dx < dy, np.where(fx < .5, 1, -1), 0)
    gy = np.where(dx < dy, 0, np.where(fy < .5, 1, -1))
    ids = (np.mod(row, max(1, round(c.h / th))) * nx + np.mod(colm, nx)).astype(int)
    return ids, d, gx.astype(np.float32), gy.astype(np.float32)


def vor_ids(c, cw, ch, jit=.38, wrapy=True):
    """各向异性泰森多边形，横向可平铺。"""
    nx, ny = max(2, round(c.w / cw)), max(1, round(c.h / ch))
    r = c.rng()
    px, py = [], []
    for j in range(ny):
        for i in range(nx):
            px.append((i + .5 + (j % 2) * .5 + r.uniform(-jit, jit)) * c.w / nx)
            py.append((j + .5 + r.uniform(-jit, jit)) * c.h / ny)
    p = np.stack([np.mod(px, c.w), np.array(py)], 1)
    n = len(p)
    asp = (c.w / nx) / (c.h / ny)
    alls, ids = [], []
    for ox in (-c.w, 0, c.w):
        for oy in ((-c.h, 0, c.h) if wrapy else (0,)):
            alls.append(p + [ox, oy])
            ids.append(np.arange(n))
    alls, ids = np.concatenate(alls), np.concatenate(ids)
    wx, wy = c.noise(7) * 1.6, c.noise(7) * 1.6
    q = np.stack([(c.x + wx).ravel() / asp, (c.y + wy).ravel()], 1)
    dist, k = cKDTree(alls / [asp, 1]).query(q, k=2)
    d = ((dist[:, 1] - dist[:, 0]) * .62).reshape(c.h, c.w).astype(np.float32)
    g = gaussian_filter(d, 1.2, mode=c.wrap)
    gy, gx = np.gradient(g)
    ln = np.hypot(gx, gy) + 1e-6
    return ids[k[:, 0]].reshape(c.h, c.w), d, (gx / ln).astype(np.float32), (gy / ln).astype(np.float32)


# ------------------------------------------------------------------ 图集打包
class Atlas:
    def __init__(s, mat, w, h, fill='#FFFFFF', alpha=False):
        s.mat, s.w, s.h, s.alpha = mat, w, h, alpha
        s.im = Image.new('RGBA' if alpha else 'RGB', (w, h), hexi(fill, 0 if alpha else None))
        s.y = 0
        s.shelves = []
        s.reg = {}
        s.wait = []

    def put(s, name, im, kind, wm, hm, pad=4, at=None, wrap=False):
        """pad 像素的边：平铺格用环绕内容填，其它用边缘像素填，防止远处 mip 串色。"""
        if at is None and not s.packing:                      # 先攒着，最后按高度排序装箱
            s.wait.append((name, im, kind, wm, hm, pad, wrap))
            s.reg[name] = dict(mat=s.mat)
            return
        w, h = im.size
        W, H = w + 2 * pad, h + 2 * pad
        if at is None:                                        # 先找已有的行塞，塞不下再开新行
            for sh in s.shelves:
                if sh[2] + W <= s.w and H <= sh[1]:
                    break
            else:
                y0 = s.shelves[-1][0] + s.shelves[-1][1] if s.shelves else 0
                sh = [y0, H, 0]
                s.shelves.append(sh)
                if y0 + H > s.h:
                    raise RuntimeError(f'{s.mat} 图集放不下 {name}（y={y0}）')
            at = (sh[2], sh[0])
            sh[2] += W
        a = np.asarray(im.convert('RGBA' if s.alpha else 'RGB'))
        a = np.pad(a, ((pad, pad), (pad, pad), (0, 0)), 'wrap' if wrap else 'edge')
        s.im.paste(Image.fromarray(a), at)
        x, y = at[0] + pad, at[1] + pad
        ins = 0 if wrap else .6
        s.reg[name] = dict(mat=s.reg.get(name, {}).get('mat', s.mat), kind=kind, u0=(x + ins) / s.w, u1=(x + w - ins) / s.w,
                           v0=1 - (y + h - ins) / s.h, v1=1 - (y + ins) / s.h, w=wm, h=hm)

    packing = False

    def pack(s):
        s.packing = True
        for n, im, kind, wm, hm, pad, wrap in sorted(s.wait, key=lambda t: (-t[1].size[1], -t[1].size[0], t[0])):
            s.put(n, im, kind, wm, hm, pad, None, wrap)
        return s

    def band(s, name, im, hm, wm, pad=8):
        """整幅宽的带：u 直接重复，v 夹在带内。"""
        h = im.size[1]
        a = np.pad(np.asarray(im.convert('RGB')), ((pad, pad), (0, 0), (0, 0)), 'edge')
        s.im.paste(Image.fromarray(a), (0, s.y))
        y = s.y + pad
        s.reg[name] = dict(mat=s.mat, kind='band', u0=0., u1=1., v0=1 - (y + h - .5) / s.h, v1=1 - (y + .5) / s.h, w=wm, h=hm)
        s.y += h + 2 * pad
        if s.y > s.h:
            raise RuntimeError(f'{s.mat} 带放不下 {name}: {s.y}')


# ------------------------------------------------------------------ 外墙
def plaster(col, seed, amt=.022):
    c = Cv(480, 480, col, seed)
    c.patches((26, 46), amt)
    c.strokes((3, 34), amt * .55)
    c.strokes((16, 2.4), amt * .4)
    return c


def siding(col, seed, lap=24, joint=True):
    c = Cv(480, 480, col, seed)
    c.patches((22, 60), .016)
    row = np.floor(c.y / lap)
    c.tone(c.rng().normal(0, 1, 40)[row.astype(int)].astype(np.float32) * .5, .02)
    f = c.y - row * lap
    c.tone(-np.select([f < 1, f < 2, f < 4], [1., .62, .25], 0), .24)
    c.tone(np.where(f > lap - 2.5, 1., 0), .055)
    if joint:
        for x in (0, 240):
            c.tone(-np.where(np.abs(np.mod(c.x - x + 240, 480) - 240) < 1.1, 1., 0), .10)
    return c


def planks(col, seed, bw=20, amt=.055):
    c = Cv(480, 480, col, seed)
    k = np.floor(c.x / bw).astype(int)
    c.tone(np.clip(c.rng().normal(0, .55, 480 // bw + 1), -1, 1)[k].astype(np.float32), amt)
    c.tone(post(c.noise((60, 1.3)), 4, .6), .035)
    c.tone(post(c.noise((90, 5)), 3), .03)
    f = c.x - k * bw
    c.tone(-np.select([f < 1, f < 2.2], [1., .55], 0), .34)
    c.tone(np.where((f > 2.2) & (f < 4), 1., 0), .06)
    r = c.rng()
    kn = [(r.uniform(0, 480), r.uniform(0, 480)) for _ in range(9)]
    c.overlay(lambda d, q: [d.ellipse([(x - 2.2) * q, (y - 4) * q, (x + 2.2) * q, (y + 4) * q], fill=(70, 45, 40, 90)) for x, y in kn])
    return c


def tilewall(tones, joint, seed, tw, th, shift=.5, jw=1.):
    c = Cv(480, 480, tones[0], seed)
    stones(c, *rect_ids(c, tw, th, shift), tones, joint, jw, .05, .05, 2.)
    c.patches((30, 50), .015)
    return c


def paint_wall():
    A = Atlas('M_wall', 2048, 2048)
    ribs = Cv(480, 480, '#4A5E85', 40)
    ribs.patches((60, 22), .03)
    f = np.mod(ribs.x, 16)
    ribs.tone(np.select([f < 2, f < 4, f > 13], [1., .4, -.9], 0), .16)
    panel = Cv(480, 480, '#F2F2F0', 41)
    panel.patches((40, 40), .016)
    fx, fy = np.mod(panel.x, 240), np.mod(panel.y, 120)
    panel.tone(-np.where((fx < 2) | (fy < 2), 1., 0), .16)
    panel.tone(np.where(((fx >= 2) & (fx < 4)) | ((fy >= 2) & (fy < 4)), 1., 0), .02)
    conc = Cv(480, 480, '#CECAC6', 42)
    conc.patches((20, 30), .03)
    conc.strokes((40, 3), .02)
    fx, fy = np.mod(conc.x, 240), np.mod(conc.y, 120)
    conc.tone(-np.where((fx < 1.5) | (fy < 1.5), 1., 0), .10)
    conc.overlay(lambda d, q: [d.ellipse([(x - 3) * q, (y - 3) * q, (x + 3) * q, (y + 3) * q], fill=(120, 114, 128, 130))
                               for x in (40, 200, 280, 440) for y in (30, 90, 150, 210, 270, 330, 390, 450)])
    ledge = Cv(480, 480, '#DDD0BC', 43)
    stones(ledge, *rect_ids(ledge, 60, 20, .37, .8), ['#E3D7C4', '#D8C9B2', '#DFCFBE', '#CFC2B0', '#E8DFD0'], '#A99C93', 1.1, .08, .10, 3.)
    cells = [
        ('cream', plaster('#F8EBCF', 1)), ('white', plaster('#F8F4EC', 2, .018)),
        ('sid_blue', siding('#CBD9E7', 3)), ('sid_yellow', siding('#F6E5B4', 4)),
        ('sid_mint', siding('#D0E8D9', 5, 20, False)), ('pink', plaster('#F3D6C9', 6)),
        ('wood_l', planks('#D0A273', 7)), ('wood_d', planks('#7C6152', 8, 24, .07)),
        ('tile_gray', tilewall(['#CFCEDA', '#C5C5D3', '#D7D5DE', '#C9CCD9'], '#EDEBEF', 9, 24, 12)),
        ('tile_brick', tilewall(['#CF8F72', '#D69C7E', '#C58468', '#D9A588'], '#EAD9CB', 10, 26.6667, 10)),
        ('metal_navy', ribs), ('panel', panel), ('conc', conc),
        ('shikkui', plaster('#F5EFE1', 14, .03)), ('blue', plaster('#C6DAEC', 15)), ('ledge', ledge)]
    for i, (n, c) in enumerate(cells):
        A.put('w_' + n, c.img(), 'cell', 4., 4., 16, (512 * (i % 4), 512 * (i // 4)), True)
    return A


# ------------------------------------------------------------------ 石墙、砌块（横向平铺 16 米）
def paint_stone():
    A = Atlas('M_stone', 2048, 1024)
    P = 128.

    def moss(c, top):
        m = np.clip((c.y - top) / (c.h - top), 0, 1)
        c.mix(np.clip(post(c.noise((9, 20)), 3) * .9 + m * 1.5 - .75, 0, 1) * m, '#A7B98D', .55)

    def streaks(c, amt=.05):
        c.tone(-np.clip(post(c.noise((70, 5)), 3) - .25, 0, 1), amt)

    c = Cv(2048, 358, '#D3CBC0', 50, ('nearest', 'wrap'))
    s = 2048 / 44
    x, y = c.x + c.noise(9) * 1.8, c.y + c.noise(9) * 1.8
    a, b = (x + y) / s, (x - y) / s
    ia, ib = np.floor(a), np.floor(b)
    fa, fb = a - ia, b - ib
    ds = np.stack([fa, 1 - fa, fb, 1 - fb]) * s / 1.414
    k = ds.argmin(0)
    gx = np.choose(k, [.7, -.7, .7, -.7]).astype(np.float32)
    gy = np.choose(k, [.7, -.7, -.7, .7]).astype(np.float32)
    ids = (np.mod(ia, 44) * 44 + np.mod(ib, 44)).astype(int)
    stones(c, ids, ds.min(0), gx, gy, ['#D9D0C3', '#CFC7BD', '#C9C8CC', '#DDD2BF', '#D2CCCB', '#C6C0B9'], '#9D948F', 1.7, .10, .13, 5.)
    streaks(c); moss(c, 230)
    A.band('s_diag', c.img(), 2.8, 16.)

    c = Cv(2048, 156, '#D6CCBE', 51, ('nearest', 'wrap'))
    ids, d, gx, gy = vor_ids(c, 52, 31, .33, False)
    stones(c, ids, d, gx, gy, ['#DCD2C3', '#D0C6B8', '#C8C6CB', '#E0D6C4', '#CBC2B8'], '#968C88', 1.8, .11, .14, 5.)
    moss(c, 70)
    A.band('s_rubble', c.img(), 1.22, 16.)

    c = Cv(2048, 150, '#D5D2CD', 52, ('nearest', 'wrap'))
    c.patches((16, 40), .028); streaks(c, .045)
    fx = np.mod(c.x, 256)
    c.tone(-np.where(fx < 2, 1., 0), .16)
    c.overlay(lambda dr, q: [dr.ellipse([(x - 3) * q, (y - 3) * q, (x + 3) * q, (y + 3) * q], fill=(125, 118, 134, 130))
                             for x in range(48, 2048, 80) for y in (38, 112)])
    A.band('s_conc', c.img(), 1.17, 16.)

    c = Cv(2048, 154, '#D9D5D0', 53, ('nearest', 'wrap'))
    ids, d, gx, gy = rect_ids(c, 51.2, 25.6, 0.)
    stones(c, ids, d, gx, gy, ['#DAD6D1', '#D4D0CC', '#DEDAD4', '#D1CFCF'], '#B4AEB0', 1.2, .05, .06, 2.5)
    streaks(c, .04)
    A.band('s_cb', c.img(), 1.2, 16.)

    c = Cv(2048, 72, '#CB8F75', 54, ('nearest', 'wrap'))
    ids, d, gx, gy = rect_ids(c, 2048 / 76, 9, .5)
    stones(c, ids, d, gx, gy, ['#D29A7E', '#C98D71', '#DCAA8E', '#BF8068', '#D6A189'], '#EBDCCD', .9, .05, .06, 2.)
    A.band('s_brick', c.img(), .5625, 16.)

    c = Cv(2048, 32, '#E4DFD6', 55, ('nearest', 'wrap'))
    c.patches((8, 30), .02)
    c.tone(-np.where(np.mod(c.x, 128) < 2, 1., 0), .17)
    A.band('s_cap', c.img(), .25, 16.)
    return A


# ------------------------------------------------------------------ 屋面（横向平铺 8 米；瓦带 3 排，每排 0.3 米）
def paint_roof():
    A = Atlas('M_roof', 1024, 1024)

    def kawara(col, seed, tw=32, power=1., mul=.05):
        c = Cv(1024, 112, col, seed, ('nearest', 'wrap'))
        rh = 112 / 3
        row = np.floor(c.y / rh).astype(int)
        fy = c.y / rh - row
        xx = c.x / tw + row * .5
        k = np.floor(xx).astype(int)
        t = xx - k
        c.tone(np.clip(c.rng().normal(0, .6, (3, 1024 // tw)), -1, 1)[np.clip(row, 0, 2), k % (1024 // tw)].astype(np.float32), mul)
        c.tone(post((np.cos((t - .24) * math.tau) * .8).astype(np.float32), 5, .6), .15 * power)
        c.tone(-np.where((t > .93) | (t < .02), 1., 0), .20 * power)
        c.tone(-np.clip((.26 - fy) / .26, 0, 1), .26)
        c.tone(np.where(fy > .91, 1., 0), .10)
        return c

    def slate(col, seed):
        c = Cv(1024, 112, col, seed, ('nearest', 'wrap'))
        ids, d, gx, gy = rect_ids(c, 64, 112 / 3, .5)
        base = c.a.copy()
        t = np.clip(c.rng().normal(0, .6, ids.max() + 1), -1, 1)[ids].astype(np.float32)
        c.a = base
        c.tone(t, .05)
        fy = np.mod(c.y, 112 / 3) / (112 / 3)
        c.tone(-np.clip((.2 - fy) / .2, 0, 1), .22)
        c.tone(-np.where((d < 1) & (gx != 0), 1., 0), .20)
        c.tone(np.where(fy > .92, 1., 0), .08)
        return c

    def seam(col, seed, step=64):
        c = Cv(1024, 112, col, seed, ('nearest', 'wrap'))
        c.patches((60, 26), .035)
        f = np.mod(c.x, step)
        c.tone(np.select([f < 2.5, f < 5, f < 9], [1., -1., -.45], 0), .17)
        return c

    A.band('r_navy', kawara('#5A6E97', 60).img(), .9, 8.)
    A.band('r_red', kawara('#C8745D', 61).img(), .9, 8.)
    A.band('r_green', kawara('#7FA08C', 62).img(), .9, 8.)
    A.band('r_slate', slate('#6C738C', 63).img(), .9, 8.)
    A.band('r_terra', kawara('#DE9268', 64, 32, 1.35, .10).img(), .9, 8.)
    A.band('r_mgreen', seam('#6E9A86', 65).img(), .9, 8.)
    A.band('r_msilver', seam('#AEBBD0', 66).img(), .9, 8.)
    f = Cv(1024, 112, '#D3D8DE', 67, ('nearest', 'wrap'))
    f.patches((22, 60), .025)
    f.tone(-np.where((np.mod(f.x, 128) < 2), 1., 0), .08)
    A.band('r_flat', f.img(), .9, 8.)
    return A


# ------------------------------------------------------------------ 地面
def dabs(c, n, cols, size, alpha, seed, ang=None, lw=None):
    """散点短笔触，环绕平铺。"""
    r = np.random.default_rng(seed)
    P = [(r.uniform(0, c.w), r.uniform(0, c.h), r.uniform(*size), (r.uniform(0, math.pi) if ang is None else ang + r.normal(0, .3)),
          hexi(cols[r.integers(len(cols))], alpha)) for _ in range(n)]

    def fn(d, q):
        for x, y, L, t, col in P:
            dx, dy = math.cos(t) * L / 2, math.sin(t) * L / 2
            for ox in (-c.w, 0, c.w):
                for oy in (-c.h, 0, c.h):
                    if -L < x + ox < c.w + L and -L < y + oy < c.h + L:
                        d.line([(x + ox - dx) * q, (y + oy - dy) * q, (x + ox + dx) * q, (y + oy + dy) * q], fill=col, width=int((lw or 2) * q))
    c.overlay(fn)


def paint_ground():
    A = Atlas('M_ground', 2048, 2048)

    def asphalt(seed, patch=False):
        c = Cv(480, 480, '#B9BAC3', seed)
        c.patches((30, 44), .030); c.patches((9, 12), .016)
        dabs(c, 240, ['#C6C6CD', '#A9ABB7', '#CBC8C8'], (3, 8), 120, seed + 1)
        if patch:
            c.overlay(lambda d, q: (d.rounded_rectangle([70 * q, 150 * q, 330 * q, 300 * q], 8 * q, fill=hexi('#A6A9B7', 190)),
                                    d.rounded_rectangle([70 * q, 150 * q, 330 * q, 300 * q], 8 * q, outline=hexi('#8D90A2', 200), width=3 * q)))
            r = np.random.default_rng(seed)
            pts = [(400, 60)]
            for _ in range(11):
                pts.append((pts[-1][0] + r.uniform(-16, 12), pts[-1][1] + r.uniform(14, 30)))
            c.overlay(lambda d, q: d.line([(x * q, y * q) for x, y in pts], fill=hexi('#8C8FA1', 190), width=2 * q, joint='curve'))
        return c

    conc = Cv(480, 480, '#DAD6CF', 72)
    conc.patches((24, 34), .026)
    conc.tone(-np.where((np.mod(conc.x, 240) < 2) | (np.mod(conc.y, 240) < 2), 1., 0), .16)
    conc.tone(np.where(((np.mod(conc.x, 240) >= 2) & (np.mod(conc.x, 240) < 4)) | ((np.mod(conc.y, 240) >= 2) & (np.mod(conc.y, 240) < 4)), 1., 0), .04)

    flag = Cv(480, 480, '#DCD1C0', 73)
    ids, d, gx, gy = vor_ids(flag, 68, 60, .34)
    stones(flag, ids, d, gx, gy, ['#E3D9C9', '#D8CCBB', '#CFCBCB', '#E7DCC6', '#D5C6B5'], '#A69B8E', 2.4, .08, .10, 5.)
    flag.mix(np.clip(2.6 - d, 0, 1) * np.clip(post(flag.noise(20), 3), 0, 1), '#A5B788', .8)

    pav = Cv(480, 480, '#E3C3AE', 74)
    ids, d, gx, gy = rect_ids(pav, 48, 24, .5)
    stones(pav, ids, d, gx, gy, ['#E8C9B3', '#DEB8A2', '#EBD3C0', '#E2BFA8', '#D9B4A2'], '#C6A797', 1.2, .05, .06, 2.5)

    grav = Cv(480, 480, '#DCD6CC', 75)
    grav.patches((26, 30), .03)
    r = np.random.default_rng(75)
    G = [(r.uniform(0, 480), r.uniform(0, 480), r.uniform(2.6, 5.2), r.uniform(.6, .9), hexi(['#EAE5DB', '#C6C0BA', '#D0CCCB', '#E3D9C8', '#BDB9BB'][r.integers(5)], 235)) for _ in range(1500)]

    def peb(d, q):
        for x, y, a, f, col in G:
            for ox in (-480, 0, 480):
                for oy in (-480, 0, 480):
                    if -9 < x + ox < 489 and -9 < y + oy < 489:
                        X, Y = x + ox, y + oy
                        d.ellipse([(X - a) * q, (Y - a * f + 1.6) * q, (X + a) * q, (Y + a * f + 1.6) * q], fill=(150, 142, 150, 120))
                        d.ellipse([(X - a) * q, (Y - a * f) * q, (X + a) * q, (Y + a * f) * q], fill=col)
    grav.overlay(peb)

    grass = Cv(480, 480, '#A3CC7F', 76)
    grass.patches((26, 32), .055); grass.patches((9, 12), .035)
    dabs(grass, 900, ['#8DBB6C', '#B8DC90', '#82B266', '#C6E39C'], (7, 14), 150, 761, -math.pi / 2, 2.2)

    soil = Cv(480, 480, '#B08E70', 77)
    soil.patches((14, 24), .06); soil.patches((5, 8), .04)
    dabs(soil, 260, ['#C5A585', '#987860', '#BC9A7C'], (4, 9), 150, 771, None, 4)

    sand = Cv(480, 480, '#EBDDB8', 78)
    sand.patches((30, 40), .028); sand.strokes((3, 24), .02)
    dabs(sand, 70, ['#F6ECCF', '#D9C99F'], (5, 12), 130, 781)

    step = Cv(480, 480, '#E0DACF', 79)
    step.patches((14, 40), .026)
    rw = np.floor(step.y / 40).astype(int)
    off = step.rng().integers(0, 160, 12)
    jx = np.mod(step.x + off[np.clip(rw, 0, 11)], 160)
    step.tone(np.clip(step.rng().normal(0, .5, (12, 3)), -1, 1)[np.clip(rw, 0, 11), (np.floor((step.x + off[np.clip(rw, 0, 11)]) / 160).astype(int)) % 3].astype(np.float32), .035)
    step.tone(-np.where(jx < 2, 1., 0), .17)

    dirt = Cv(480, 480, '#D9C6A4', 80)
    dirt.patches((20, 34), .045); dirt.patches((7, 9), .025)
    dabs(dirt, 150, ['#E7D8B9', '#C2AD8C', '#CDBB9A'], (3, 7), 170, 801, None, 4)

    deck = Cv(480, 480, '#CFA67B', 81)
    k = np.floor(deck.y / 16).astype(int)
    deck.tone(np.clip(deck.rng().normal(0, .55, 31), -1, 1)[k].astype(np.float32), .055)
    deck.tone(post(deck.noise((1.2, 60)), 4, .6), .035)
    f = deck.y - k * 16
    deck.tone(-np.select([f < 1.2, f < 2.4], [1., .5], 0), .34)

    terra = Cv(480, 480, '#D9A07F', 82)
    ids, d, gx, gy = rect_ids(terra, 40, 40, 0.)
    stones(terra, ids, d, gx, gy, ['#DDA684', '#D4977A', '#E4B394', '#D89E80'], '#EBD9C8', 1.6, .05, .06, 3.)

    strips = Cv(480, 480, '#D5D1CB', 83)                 # 0–54 L 形边沟；60–108 盖板；114–162 铁格栅；168–192 路缘；198–234 盲道
    strips.patches((10, 40), .025)
    a = strips
    a.tone(-np.where((a.y < 57) & (np.mod(a.x, 72) < 2), 1., 0), .20)
    a.tone(-np.where((a.y > 34) & (a.y < 37), 1., 0), .14)
    m = (a.y >= 60) & (a.y < 111)
    a.tone(-np.where(m & (np.mod(a.x, 60) < 2.5), 1., 0), .26)
    a.tone(-np.where(m & (np.abs(np.mod(a.x, 60) - 30) < 9) & (np.abs(a.y - 85) < 3.5), 1., 0), .42)
    m = (a.y >= 114) & (a.y < 165)
    a.a[m] = hexf('#A7AEBB')
    a.tone(-np.where(m & (np.mod(a.x, 12) < 6) & (a.y > 118) & (a.y < 161), 1., 0), .55)
    a.tone(np.where(m & (np.mod(a.x, 60) < 3), 1., 0), .12)
    m = (a.y >= 168) & (a.y < 195)
    a.a[m] *= 1.045
    a.tone(-np.where(m & (np.mod(a.x, 120) < 2), 1., 0), .2)
    m = (a.y >= 198) & (a.y < 237)
    a.a[m] = hexf('#F2D27A')
    fx, fy = np.mod(a.x, 9) - 4.5, np.mod(a.y - 198, 9) - 4.5
    a.tone(np.where(m & (np.hypot(fx, fy) < 3), 1., 0), .07)
    a.tone(-np.where(m & (np.mod(a.x, 36) < 1.6), 1., 0), .2)

    lines = Cv(480, 480, '#F6F5F1', 84)
    lines.patches((8, 10), .03)
    m = lines.y >= 240
    lines.a[m] = lines.a[m] * hexf('#FBE3A0')
    lines.strokes((3, 30), .03)

    rub = Cv(480, 480, '#9CC9C2', 85)
    rub.patches((24, 24), .03)
    ids, d, gx, gy = rect_ids(rub, 60, 60, 0.)
    rub.tone(-np.where(d < 1.2, 1., 0), .14)
    rub.tone((ids % 2).astype(np.float32) * 1. - .5, .03)

    cells = [('asphalt', asphalt(70)), ('asphalt_b', asphalt(71, True)), ('conc', conc), ('flag', flag), ('brick', pav), ('gravel', grav),
             ('grass', grass), ('soil', soil), ('sand', sand), ('step', step), ('dirt', dirt), ('deck', deck), ('terra', terra),
             ('strips', strips), ('line', lines), ('rubber', rub)]
    for i, (n, c) in enumerate(cells):
        A.put('g_' + n, c.img(), 'cell', 4., 4., 16, (512 * (i % 4), 512 * (i // 4)), True)

    def sub(name, base, y0, y1, w=4.):
        b = A.reg[base]
        hh = (b['v1'] - b['v0']) / 480
        A.reg[name] = dict(b, kind='cell', v1=b['v1'] - (y0 + .8) * hh, v0=b['v1'] - (y1 - .8) * hh, h=(y1 - y0) / PX)
    sub('g_gutter', 'g_strips', 0, 54)
    sub('g_cover', 'g_strips', 60, 111)
    sub('g_grate', 'g_strips', 114, 165)
    sub('g_curb', 'g_strips', 168, 195)
    sub('g_tactile', 'g_strips', 198, 234)
    sub('g_white', 'g_line', 6, 234)
    sub('g_yellow', 'g_line', 246, 474)
    return A


# ------------------------------------------------------------------ 色块、木纹、门、布、小件
SW = dict(white='#F6F5F1', offwhite='#EBE6DB', cream='#F5E8CB', lgray='#D2D5DB', mgray='#A3A8B4', dgray='#666C7B', black='#444858',
          alu='#C9CFD8', bronze='#75604F', sky='#8FC7EE', skyl='#BDE0F6', navy='#455B82', blue='#6596DA', teal='#66B8B4', mint='#AFE0CB',
          green='#66B583', dgreen='#4F7A66', lime='#BBD880', pink='#F7CAD9', rose='#EA95AB', red='#DD6A62', brick='#BF715B', orange='#F2AA66',
          yellow='#F7D272', lemon='#F8E9A2', purple='#AA95CF', lilac='#D2C5E9', rubber='#50546A', steel='#B3BBC7', brass='#D8B570',
          copper='#CE9069', conc='#D0CCC5', concd='#B5B0AF', soil='#9B7C62', terra='#D48B69', rope='#DBCA9F', straw='#E6D096', card='#D8B58A',
          tgreen='#3FBF7F', foil='#E9EEF3', cat='#4B4F68', dark='#5A5F78',
          rs_navy='#52658C', rs_red='#BC6A54', rs_green='#729381', rs_slate='#636A82', rs_terra='#D0845C', rs_mgreen='#648E7B', rs_msilver='#A2AFC6', rs_flat='#C6CCD4',
          # 远景简模的地面用平均色
          fg_asphalt='#B8B9C2', fg_conc='#D9D5CE', fg_flag='#D4CABA', fg_brick='#DEBDA9', fg_gravel='#D7D1C9', fg_grass='#A3CC7F', fg_soil='#AF8D70', fg_sand='#EADCB8',
          fg_step='#DFD9CF', fg_dirt='#DAC7A5', fg_deck='#C19B75', fg_terra='#DDAB8E', fg_rubber='#9AC6C0')


def swatch(col, seed, s=48):
    c = Cv(s, s, col, seed, ('nearest', 'nearest'))
    c.patches((9, 14), .02)
    c.tone(((s / 2 - c.y) / s * 2), .028)
    return c.img()


def grain(col, seed, w=240, h=36):
    c = Cv(w, h, col, seed, ('nearest', 'nearest'))
    c.tone(post(c.noise((1.3, 40)), 4, .6), .06)
    c.tone(post(c.noise((4, 60)), 3), .04)
    return c.img()


def rr(d, q, box, r, **k):
    k = {a: (max(1, int(round(b * q))) if a == 'width' else b) for a, b in k.items()}
    d.rounded_rectangle([v * q for v in box], r * q, **k)


OUT = 1.                                 # 出图倍率：门窗招牌比底图更清楚


def canvas(w, h, col, fn, seed=0, ss=3, amt=.012):
    im = Image.new('RGB', (w * ss, h * ss), hexi(col, None))
    fn(ImageDraw.Draw(im, 'RGBA'), ss)
    w, h = round(w * OUT), round(h * OUT)
    im = im.resize((w, h), Image.LANCZOS)
    if amt:
        c = Cv(w, h, '#000000', seed or seed_of(w, h, col), ('nearest', 'nearest'))
        c.a = np.asarray(im, np.float32) / 255
        c.patches((14, 20), amt)
        im = c.img()
    return im


def text(d, q, xy, s, size, fill, weight='Bold', anchor='mm', stroke=0, sfill=None, vertical=False, gap=1.08):
    f = font(int(size * q), weight)
    if vertical:
        n = len(s)
        for i, ch in enumerate(s):
            d.text((xy[0] * q, (xy[1] + (i - (n - 1) / 2) * size * gap) * q), ch, font=f, fill=fill, anchor='mm', stroke_width=int(stroke * q), stroke_fill=sfill)
    else:
        d.text((xy[0] * q, xy[1] * q), s, font=f, fill=fill, anchor=anchor, stroke_width=int(stroke * q), stroke_fill=sfill)


def door_img(style, w=122, h=272):
    base = dict(oak='#C08B60', dark='#6E5A50', navy='#4A6088', mint='#A7D6C4', white='#F1EDE4', blue='#8DB9DC', red='#B9655A', grey='#8E97A8',
                apt1='#8FB8D6', apt2='#9CC4C9', apt3='#A9B7D8')[style if style in ('oak', 'dark', 'navy', 'mint', 'white', 'blue', 'red', 'grey', 'apt1', 'apt2', 'apt3') else 'oak']
    dk, lt = mixhex(base, '#4B4468', .38), mixhex(base, '#FFFFFF', .35)

    def fn(d, q):
        W, H = w, h
        if style in ('oak', 'dark', 'red'):
            for i in range(6):
                x = 6 + i * (W - 12) / 6
                d.rectangle([x * q, 4 * q, (x + (W - 12) / 6 - 1.4) * q, (H - 4) * q], fill=hexi(mixhex(base, '#FFFFFF' if i % 2 else '#4B4468', .06)))
            rr(d, q, [W * .60, 34, W * .74, H - 60], 3, fill=hexi('#BFD9EA'), outline=hexi(dk), width=2)
            d.polygon([(W * .61 * q, 120 * q), (W * .73 * q, 60 * q), (W * .73 * q, 84 * q), (W * .61 * q, 144 * q)], fill=(255, 255, 255, 120))
        elif style in ('white', 'mint'):
            for y0, y1 in ((20, 110), (124, 170), (184, H - 22)):
                for x0, x1 in ((16, W / 2 - 6), (W / 2 + 6, W - 16)):
                    rr(d, q, [x0, y0, x1, y1], 2, fill=hexi(mixhex(base, '#4B4468', .07)), outline=hexi(dk, 150), width=1.4)
                    rr(d, q, [x0 + 5, y0 + 5, x1 - 5, y1 - 5], 2, outline=hexi(lt, 220), width=1.4)
            rr(d, q, [16, 20, W - 16, 60], 3, fill=hexi('#CBE3F2'), outline=hexi(dk, 160), width=1.6)
        elif style.startswith('apt'):
            rr(d, q, [10, 12, W - 10, H - 14], 3, outline=hexi(dk, 110), width=1.6)
            rr(d, q, [12, 14, W - 12, H - 16], 3, outline=hexi(lt, 170), width=1.4)
            d.rectangle([0, (H - 26) * q, W * q, H * q], fill=hexi('#C9CFD8'))
            rr(d, q, [W / 2 - 24, 128, W / 2 + 24, 140], 2, fill=hexi('#D9DEE6'), outline=hexi(dk), width=1.6)
            d.line([(W / 2 - 19) * q, 134 * q, (W / 2 + 19) * q, 134 * q], fill=hexi('#5E6472'), width=2 * q)
            d.ellipse([(W / 2 - 3) * q, 74 * q, (W / 2 + 3) * q, 80 * q], fill=hexi('#5E6472'))
        else:
            for i in range(5):
                y = 14 + i * (H - 28) / 5
                rr(d, q, [12, y + 3, W - 12, y + (H - 28) / 5 - 3], 2, fill=hexi(mixhex(base, '#FFFFFF', .05)), outline=hexi(dk, 120), width=1.4)
            rr(d, q, [W * .16, 40, W * .28, H - 40], 3, fill=hexi('#CFE4F2'), outline=hexi(dk), width=1.6)
        d.rectangle([0, 0, W * q, 3 * q], fill=hexi(dk, 90))
    return canvas(w, h, base, fn, seed_of(style), 3, .02)


NAMES = ['汐田', '佐久间', '白石', '早川', '月岛', '水原', '有马', '藤井', '三浦', '青木', '长谷', '远野', '樱井', '星野', '古川', '西村', '柚木', '鸟居',
         '浅野', '桐谷', '南条', '片山', '夏目', '立花', '若松', '七濑', '雨宫', '小野寺', '林', '深町', '渚', '堀江']


def paint_paint():
    global OUT
    OUT = 1.5
    A = Atlas('M_paint', 2048, 2048)
    for i, (k, v) in enumerate(SW.items()):
        A.put(k, swatch(v, 100 + i), 'sw', .6, .6, 4)
    for k, col in dict(wl='#DDB98C', wm='#BF9166', wd='#87674F', wr='#A56B50', ww='#EFE9DC').items():
        A.put(k, grain(col, seed_of(k)), 'sw', 2., .3, 4)

    for st in ('oak', 'dark', 'navy', 'mint', 'white', 'blue', 'red', 'grey', 'apt1', 'apt2', 'apt3'):
        A.put('d_' + st, door_img(st), 'rect', .95, 2.12, 4)

    def koushi(d, q):                                       # 和风格子拉门
        for i in range(12):
            d.rectangle([(6 + i * 13.4) * q, 8 * q, (11 + i * 13.4) * q, 210 * q], fill=hexi('#7A5B48'))
        for y in (8, 74, 140, 206):
            d.rectangle([4 * q, y * q, 160 * q, (y + 5) * q], fill=hexi('#6E5140'))
        d.rectangle([4 * q, 212 * q, 160 * q, 262 * q], fill=hexi('#8E6B54'))
        d.rectangle([0, 0, 164 * q, 4 * q], fill=hexi('#5E4538'))
    A.put('d_koushi', canvas(164, 266, '#E9E2CF', koushi), 'rect', 1.3, 2.1, 4)

    def shutter(col, step=9):
        c = Cv(192, 192, col, seed_of(col), ('wrap', 'wrap'))
        f = np.mod(c.y, step)
        c.tone(np.select([f < 1.5, f < 3, f > step - 2], [1., .4, -1.], 0), .13)
        c.patches((30, 30), .02)
        return c.img()
    A.put('shut_gray', shutter('#CFD4DC'), 'sw', 1.6, 1.6, 6, None, True)
    A.put('shut_beige', shutter('#E6DAC2'), 'sw', 1.6, 1.6, 6, None, True)
    A.put('louver', shutter('#EDEFF1', 7), 'sw', .8, .8, 6, None, True)
    A.put('louver_d', shutter('#7E8494', 7), 'sw', .8, .8, 6, None, True)
    A.put('louver_mint', shutter('#8CCBB6', 8), 'sw', .8, .8, 6, None, True)
    A.put('louver_sky', shutter('#8FBFE6', 8), 'sw', .8, .8, 6, None, True)

    # 布：被子、毛巾、衣服、雨篷
    def cloth(col, kind, c2, w=128, h=128, seed=1):
        def fn(d, q):
            r = np.random.default_rng(seed)
            if kind == 'stripe':
                for i in range(0, w + 16, 16):
                    d.rectangle([i * q, 0, (i + 7) * q, h * q], fill=hexi(c2))
            elif kind == 'hstripe':
                for i in range(0, h + 14, 14):
                    d.rectangle([0, i * q, w * q, (i + 6) * q], fill=hexi(c2))
            elif kind == 'dot':
                for j in range(-1, h // 20 + 2):
                    for i in range(-1, w // 20 + 2):
                        x, y = i * 20 + (j % 2) * 10, j * 20
                        d.ellipse([(x - 4) * q, (y - 4) * q, (x + 4) * q, (y + 4) * q], fill=hexi(c2))
            elif kind == 'flower':
                for j in range(5):
                    for i in range(5):
                        x, y = (i + .5 + r.uniform(-.2, .2)) * w / 5, (j + .5 + r.uniform(-.2, .2)) * h / 5
                        for k in range(5):
                            t = k * math.tau / 5 + r.uniform(0, 1)
                            X, Y = x + 5 * math.cos(t), y + 5 * math.sin(t)
                            d.ellipse([(X - 4) * q, (Y - 4) * q, (X + 4) * q, (Y + 4) * q], fill=hexi(c2))
                        d.ellipse([(x - 3) * q, (y - 3) * q, (x + 3) * q, (y + 3) * q], fill=hexi('#F8E9A2'))
            elif kind == 'check':
                for i in range(0, w + 32, 32):
                    d.rectangle([i * q, 0, (i + 16) * q, h * q], fill=hexi(c2, 110))
                for i in range(0, h + 32, 32):
                    d.rectangle([0, i * q, w * q, (i + 16) * q], fill=hexi(c2, 110))
            elif kind == 'whale':
                for j in range(3):
                    for i in range(3):
                        x, y = 24 + i * 40, 24 + j * 40
                        d.pieslice([(x - 13) * q, (y - 10) * q, (x + 11) * q, (y + 12) * q], 0, 180, fill=hexi(c2))
                        d.polygon([((x + 9) * q, y * q), ((x + 17) * q, (y - 9) * q), ((x + 15) * q, (y + 2) * q)], fill=hexi(c2))
                        d.ellipse([(x - 8) * q, (y + 2) * q, (x - 5) * q, (y + 5) * q], fill=(255, 255, 255, 255))
        return canvas(w, h, col, fn, seed, 3, .025)
    for n, a in dict(f_sky=('#EAF4FB', 'stripe', '#A9D2F0'), f_flower=('#FFF3EA', 'flower', '#F2A9BC'), f_check=('#FFF8E4', 'check', '#F2B866'),
                     f_dot=('#DDEFE4', 'dot', '#FFFFFF'), f_whale=('#E3F0FA', 'whale', '#6F9FD8'), f_white=('#FBFAF6', 'none', '#FFFFFF'),
                     f_rose=('#F7CAD9', 'dot', '#FFFFFF'), f_navy=('#5A71A0', 'hstripe', '#F4F4F0'), f_lemon=('#F9EDB4', 'hstripe', '#FFFFFF'),
                     f_awn=('#FDF6EE', 'stripe', '#F0A6B6'), f_awng=('#FBF7EC', 'stripe', '#86C6A4'), f_awnb=('#FBF9F4', 'stripe', '#8DBFE8')).items():
        A.put(n, cloth(*a, seed=seed_of(n)), 'sw', 1.1, 1.1, 5, None, True)

    # 名牌
    st = [('#5A5F70', '#F7F5EE'), ('#E9D3AC', '#4A3B35'), ('#F8F6F0', '#3E5378'), ('#CBD1DA', '#3F4354'), ('#7A5A48', '#F6EBD6')]
    for i, n in enumerate(NAMES):
        bg, fg = st[(i * 3 + i // 5) % 5]
        A.put('np_%d' % i, canvas(84, 36, bg, lambda d, q, n=n, bg=bg, fg=fg: (
            rr(d, q, [1.5, 1.5, 82.5, 34.5], 3, outline=hexi(mixhex(bg, fg, .35)), width=1.6),
            text(d, q, (42, 17), n, 24 if len(n) < 3 else 21, hexi(fg)))), 'rect', .21, .09, 3)
    for i in range(1, 6):
        for f in (1, 2, 3, 4):
            A.put('no_%d0%d' % (f, i), canvas(40, 22, '#F3F1EA', lambda d, q, f=f, i=i: text(d, q, (20, 10.5), '%d0%d' % (f, i), 15, hexi('#455B82'))), 'rect', .12, .066, 2)

    # 设备面板
    def meter(d, q):
        rr(d, q, [5, 4, 43, 60], 4, fill=hexi('#E9ECEF'), outline=hexi('#9AA2B0'), width=1.6)
        rr(d, q, [10, 9, 38, 34], 3, fill=hexi('#CFE1EE'), outline=hexi('#7F8899'), width=1.4)
        d.rectangle([13 * q, 14 * q, 35 * q, 20 * q], fill=hexi('#40465A'))
        text(d, q, (24, 17), '03157', 6.4, hexi('#F5F4F0'))
        d.line([13 * q, 27 * q, 35 * q, 27 * q], fill=hexi('#DD6A62'), width=2 * q)
        d.rectangle([14 * q, 42 * q, 34 * q, 45 * q], fill=hexi('#AEB6C2'))
    A.put('meter_e', canvas(48, 64, '#D9DDE3', meter), 'rect', .2, .27, 3)

    def gas(d, q):
        rr(d, q, [3, 10, 61, 60], 6, fill=hexi('#DDE1E6'), outline=hexi('#98A0AE'), width=2)
        rr(d, q, [14, 18, 50, 34], 2, fill=hexi('#F7F6F1'), outline=hexi('#7C8596'), width=1.4)
        text(d, q, (32, 26), '01846', 9, hexi('#3F4354'))
        d.ellipse([26 * q, 40 * q, 38 * q, 52 * q], fill=hexi('#F2AA66'))
    A.put('meter_g', canvas(64, 64, '#C9CFD8', gas), 'rect', .3, .3, 3)

    def heater(d, q):
        rr(d, q, [3, 3, 77, 125], 4, outline=hexi('#A3A8B4'), width=1.6)
        for y in range(12, 34, 5):
            d.line([14 * q, y * q, 66 * q, y * q], fill=hexi('#8E95A4'), width=2 * q)
        rr(d, q, [24, 44, 56, 58], 3, fill=hexi('#C0C6D0'))
        text(d, q, (40, 104), '热水器', 10, hexi('#8E95A4'))
    A.put('heater', canvas(80, 128, '#EDEBE6', heater), 'rect', .4, .64, 3)

    def intercom(d, q):
        d.ellipse([9 * q, 6 * q, 23 * q, 20 * q], fill=hexi('#3F4354'))
        d.ellipse([13 * q, 9 * q, 17 * q, 13 * q], fill=(255, 255, 255, 180))
        for y in (25, 28, 31):
            d.line([9 * q, y * q, 23 * q, y * q], fill=hexi('#9AA2B0'), width=int(1.4 * q))
        rr(d, q, [10, 35, 22, 43], 2, fill=hexi('#8FC7EE'))
    A.put('intercom', canvas(32, 48, '#E8EAEE', intercom), 'rect', .1, .15, 3)

    def solar(d, q):
        for i in range(4):
            for j in range(6):
                rr(d, q, [4 + i * 30.5, 4 + j * 20.3, 32 + i * 30.5, 22 + j * 20.3], 1.5, fill=hexi('#3F5C95'), outline=hexi('#7F9ACB'), width=1)
        d.polygon([(0, 90 * q), (128 * q, 10 * q), (128 * q, 40 * q), (0, 120 * q)], fill=(255, 255, 255, 34))
    A.put('solar', canvas(128, 126, '#2F4675', solar), 'rect', 1., 1.6, 3)

    def manhole(d, q):
        d.ellipse([2 * q, 2 * q, 126 * q, 126 * q], fill=hexi('#9298A8'), outline=hexi('#747A8C'), width=4 * q)
        for k in range(12):                                 # 樱花加海浪
            t = k * math.tau / 12
            d.ellipse([(64 + 48 * math.cos(t) - 6) * q, (64 + 48 * math.sin(t) - 6) * q, (64 + 48 * math.cos(t) + 6) * q, (64 + 48 * math.sin(t) + 6) * q], fill=hexi('#A9AFBC'))
        for k in range(5):
            t = k * math.tau / 5 - math.pi / 2
            X, Y = 64 + 17 * math.cos(t), 64 + 17 * math.sin(t)
            d.ellipse([(X - 11) * q, (Y - 11) * q, (X + 11) * q, (Y + 11) * q], fill=hexi('#B9BECB'), outline=hexi('#7C8294'), width=2 * q)
        d.ellipse([58 * q, 58 * q, 70 * q, 70 * q], fill=hexi('#7C8294'))
    A.put('manhole', canvas(128, 128, '#A6A9B7', manhole), 'rect', .7, .7, 3)
    A.put('valve', canvas(48, 48, '#9FB9D6', lambda d, q: (rr(d, q, [2, 2, 46, 46], 5, outline=hexi('#6D8BB0'), width=3), text(d, q, (24, 23), '水', 24, hexi('#F4F6F8')))), 'rect', .3, .3, 3)

    # 洗衣机、烘干机、洗涤剂机
    def washer(d, q, dry=False):
        rr(d, q, [2, 2, 126, 158], 5, outline=hexi('#A9B2C2'), width=2)
        d.rectangle([4 * q, 6 * q, 124 * q, 34 * q], fill=hexi('#8FC7EE' if not dry else '#F7CAD9'))
        rr(d, q, [12, 12, 52, 28], 3, fill=hexi('#3F4A66'))
        text(d, q, (32, 20), '28' if not dry else '12', 12, hexi('#9FF0C8'))
        for i in range(4):
            d.ellipse([(66 + i * 14) * q, 14 * q, (76 + i * 14) * q, 24 * q], fill=hexi(['#F6F5F1', '#F7D272', '#F6F5F1', '#EA95AB'][i]))
        d.ellipse([22 * q, 46 * q, 106 * q, 130 * q], fill=hexi('#C6CDD8'))
        rr(d, q, [16, 140, 64, 151], 3, fill=hexi('#DCE2EA'))
        text(d, q, (96, 145), '烘干' if dry else '洗涤', 11, hexi('#6596DA' if not dry else '#EA95AB'))
    A.put('washer', canvas(128, 160, '#F6F5F1', washer), 'rect', .8, 1., 3)
    A.put('dryer', canvas(128, 160, '#F9F4F1', lambda d, q: washer(d, q, True)), 'rect', .8, 1., 3)

    def drum(d, q):                                         # 滚筒里翻着的衣服
        d.ellipse([0, 0, 96 * q, 96 * q], fill=hexi('#8693AE'))
        for r in (44, 36, 28):
            for k in range(int(r * .55)):
                t = k * math.tau / int(r * .55)
                d.ellipse([(48 + r * math.cos(t) - 1.4) * q, (48 + r * math.sin(t) - 1.4) * q, (48 + r * math.cos(t) + 1.4) * q, (48 + r * math.sin(t) + 1.4) * q], fill=hexi('#5E6B88'))
        for x, y, a, b, c in ((40, 62, 26, 17, '#F6F5F1'), (60, 66, 22, 13, '#EA95AB'), (30, 52, 16, 12, '#8FC7EE'), (62, 50, 13, 10, '#F7D272'), (47, 74, 20, 9, '#AFE0CB')):
            d.ellipse([(x - a / 1.2) * q, (y - b / 1.2) * q, (x + a / 1.2) * q, (y + b / 1.2) * q], fill=hexi(c), outline=hexi(mixhex(c, '#4B4468', .25)), width=int(1.5 * q))
    A.put('drum', canvas(96, 96, '#8693AE', drum), 'rect', .56, .56, 3)

    def soap(d, q):
        rr(d, q, [2, 2, 94, 126], 4, outline=hexi('#5C93C4'), width=2)
        text(d, q, (48, 16), '洗涤剂', 15, hexi('#FFFFFF'))
        for i in range(3):
            for j in range(2):
                rr(d, q, [10 + i * 27, 30 + j * 36, 32 + i * 27, 60 + j * 36], 3, fill=hexi(['#F7CAD9', '#F8E9A2', '#AFE0CB'][(i + j) % 3]))
                text(d, q, (21 + i * 27, 45 + j * 36), ['樱', '柚', '松'][(i + j) % 3], 13, hexi('#666C7B'))
        rr(d, q, [20, 106, 76, 118], 3, fill=hexi('#3F4A66'))
    A.put('soap', canvas(96, 128, '#6FAEDD', soap), 'rect', .6, .8, 3)

    def mbox(d, q):
        rr(d, q, [1, 1, 63, 39], 3, outline=hexi('#8FA0B5'), width=1.6)
        rr(d, q, [9, 7, 55, 13], 2, fill=hexi('#5E6B82'))
        rr(d, q, [9, 18, 34, 28], 2, fill=hexi('#F7F6F1'))
        d.ellipse([48 * q, 24 * q, 54 * q, 30 * q], fill=hexi('#7C8596'))
    A.put('mbox', canvas(64, 40, '#C9D9E8', mbox), 'rect', .4, .25, 3)
    A.put('mbox_y', canvas(64, 40, '#F7DE9A', mbox), 'rect', .4, .25, 3)

    def deco(d, q):                                         # 砌块墙的花窗砖
        for k in range(3):
            d.arc([(8 + k * 12) * q, (6 + k * 7) * q, (88 - k * 12) * q, (84 - k * 7 + 20) * q], 180, 360, fill=hexi('#7F7F92'), width=5 * q)
    A.put('cb_deco', canvas(96, 48, '#DEDAD4', deco), 'rect', .39, .19, 3)

    def sudare(d, q):                                       # 竹帘
        for y in range(0, 128, 4):
            d.line([0, y * q, 96 * q, y * q], fill=hexi('#B99A66'), width=int(1.4 * q))
        for x in (14, 48, 82):
            d.line([x * q, 0, x * q, 128 * q], fill=hexi('#8F7750'), width=2 * q)
    A.put('sudare', canvas(96, 128, '#E6D3A0', sudare), 'rect', .9, 1.2, 3)

    def fan(d, q):
        d.ellipse([6 * q, 6 * q, 90 * q, 90 * q], fill=hexi('#6B7284'))
        for k in range(3):
            t = k * math.tau / 3
            d.pieslice([12 * q, 12 * q, 84 * q, 84 * q], math.degrees(t), math.degrees(t) + 62, fill=hexi('#8D95A6'))
        for r in (12, 22, 32, 41):
            d.ellipse([(48 - r) * q, (48 - r) * q, (48 + r) * q, (48 + r) * q], outline=hexi('#E9ECEF'), width=2 * q)
    A.put('vent_fan', canvas(96, 96, '#E9ECEF', fan), 'rect', .4, .4, 3)
    A.put('ball', cloth('#F6F5F1', 'stripe', '#DD6A62', 64, 32, 9), 'sw', .3, .2, 3)
    return A


# ------------------------------------------------------------------ 窗：天光从上到下，窗帘和屋里的东西画在玻璃后
def pane(kind, w, h):
    W, H = w, h
    r = np.random.default_rng(seed_of(kind, w, h))

    def fn(d, q):
        for i in range(24):                                 # 屋内底色，上亮下暗
            t = i / 23
            c = mixhex('#A9CBE6', '#6F89AE', min(1, t * 1.15))
            d.rectangle([0, H * i / 24 * q, W * q, H * (i + 1) / 24 * q + 1], fill=hexi(c))

        def curtain(x0, x1, col, a=255, n=7):
            d.rectangle([x0 * q, 0, x1 * q, H * q], fill=hexi(col, a))
            for i in range(n):
                x = x0 + (i + .5) * (x1 - x0) / n
                w2 = (x1 - x0) / n * .32
                d.polygon([((x - w2 * .5) * q, 0), ((x + w2 * .5) * q, 0), ((x + w2) * q, H * q), ((x - w2) * q, H * q)], fill=hexi(mixhex(col, '#6B6796', .22), a))
                d.line([(x + w2 * 1.35) * q, 0, (x + w2 * 1.7) * q, H * q], fill=hexi(mixhex(col, '#FFFFFF', .5), min(255, a)), width=int(1.6 * q))

        if kind == 'lace':
            curtain(0, W, '#EEF3F8', 235, max(5, W // 16))
            d.rectangle([0, 0, W * q, H * .06 * q], fill=hexi('#DCE4EE'))
        elif kind in ('green', 'rose', 'lemon', 'navy', 'orange'):
            col = dict(green='#7CCB97', rose='#F2B3C4', lemon='#F6DF9A', navy='#7F97C6', orange='#F3BE8C')[kind]
            curtain(W * .24, W * .76, '#EEF3F8', 200, 6)
            curtain(0, W * .30, col, 255, 4)
            curtain(W * .70, W, col, 255, 4)
            d.rectangle([0, 0, W * q, H * .07 * q], fill=hexi(mixhex(col, '#6B6796', .2)))
        elif kind == 'room':
            d.rectangle([W * .1 * q, H * .55 * q, W * .42 * q, H * q], fill=hexi('#5F7598'))
            for i in range(3):
                for j in range(5):
                    d.rectangle([(W * .12 + j * W * .055) * q, (H * .57 + i * H * .13) * q, (W * .16 + j * W * .055) * q, (H * .67 + i * H * .13) * q],
                                fill=hexi(['#D99A8A', '#E8CF93', '#8FB8D6', '#A9CDB4', '#D8D2E0'][int(r.integers(5))]))
            d.line([W * .66 * q, 0, W * .66 * q, H * .3 * q], fill=hexi('#4F5F80'), width=2 * q)
            d.pieslice([W * .55 * q, H * .24 * q, W * .77 * q, H * .46 * q], 180, 360, fill=hexi('#F8E3A8'))
            curtain(0, W * .13, '#F1EDE2', 255, 2)
            curtain(W * .87, W, '#F1EDE2', 255, 2)
        elif kind == 'plant':
            curtain(0, W * .2, '#F4ECD8', 255, 3)
            curtain(W * .8, W, '#F4ECD8', 255, 3)
            for x, c in ((.34, '#7FB77E'), (.52, '#8CC58A'), (.68, '#6FA972')):
                for k in range(9):
                    t = -math.pi * (k + .5) / 9
                    X, Y = W * x + 13 * math.cos(t), H * .8 + 22 * math.sin(t)
                    d.line([W * x * q, H * .84 * q, X * q, Y * q], fill=hexi(c), width=4 * q)
                d.polygon([((W * x - 9) * q, H * .84 * q), ((W * x + 9) * q, H * .84 * q), ((W * x + 7) * q, H * q), ((W * x - 7) * q, H * q)], fill=hexi('#D48B69'))
        elif kind == 'cat':
            curtain(0, W * .22, '#F2B3C4', 255, 3)
            curtain(W * .78, W, '#F2B3C4', 255, 3)
            X, Y = W * .5, H
            c = hexi('#4B4F68')
            d.ellipse([(X - 19) * q, (Y - 40) * q, (X + 19) * q, (Y + 14) * q], fill=c)
            d.ellipse([(X - 14) * q, (Y - 62) * q, (X + 14) * q, (Y - 36) * q], fill=c)
            for s in (-1, 1):
                d.polygon([((X + s * 13) * q, (Y - 54) * q), ((X + s * 11) * q, (Y - 73) * q), ((X + s * 2) * q, (Y - 60) * q)], fill=c)
                d.ellipse([(X + s * 6 - 2.5) * q, (Y - 53) * q, (X + s * 6 + 2.5) * q, (Y - 47) * q], fill=hexi('#F7D272'))
        elif kind == 'shoji':
            d.rectangle([0, 0, W * q, H * q], fill=hexi('#F6F0E0'))
            for i in range(1, 6):
                d.line([W * i / 6 * q, 0, W * i / 6 * q, H * q], fill=hexi('#A07F63'), width=int(2.4 * q))
            for i in range(1, 8):
                d.line([0, H * i / 8 * q, W * q, H * i / 8 * q], fill=hexi('#A07F63'), width=int(2.4 * q))
        elif kind == 'blind':
            d.rectangle([0, 0, W * q, H * q], fill=hexi('#DDE4EC'))
            for y in range(0, H, 9):
                d.rectangle([0, y * q, W * q, (y + 2.6) * q], fill=hexi('#A4AFC4'))
            for x in (.2, .8):
                d.line([W * x * q, 0, W * x * q, H * q], fill=hexi('#F6F5F1'), width=2 * q)
        elif kind == 'frost':
            d.rectangle([0, 0, W * q, H * q], fill=hexi('#CFE2EE'))
            for i in range(40):
                x, y, s = r.uniform(0, W), r.uniform(0, H), r.uniform(5, 14)
                d.ellipse([(x - s) * q, (y - s) * q, (x + s) * q, (y + s) * q], fill=hexi(['#DDEBF4', '#C3D8E8', '#E6F1F7'][int(r.integers(3))], 150))
        elif kind == 'shop':
            d.rectangle([0, H * .62 * q, W * q, H * q], fill=hexi('#F0D9B8'))
            for i in range(9):
                x = W * (i + .5) / 9
                c = ['#F2A9BC', '#F7D272', '#F6F5F1', '#EA95AB', '#C9B6E4'][i % 5]
                d.line([x * q, H * .5 * q, x * q, H * .78 * q], fill=hexi('#6FA972'), width=5 * q)
                d.ellipse([(x - 9) * q, (H * .40 + (i % 2) * 8) * q, (x + 9) * q, (H * .40 + 18 + (i % 2) * 8) * q], fill=hexi(c))
                rr(d, q, [x - 7, H * .70, x + 7, H * .92], 2, fill=hexi('#C9D9E8'))
        # 天光反射：两道斜光
        k = H * .42
        for x0, ww, a in ((W * .08, W * .16, 70), (W * .30, W * .06, 60)):
            d.polygon([((x0 + k) * q, 0), ((x0 + k + ww) * q, 0), ((x0 + ww) * q, H * q * .75), (x0 * q, H * q * .75)], fill=(255, 255, 255, a))
        d.rectangle([0, 0, W * q, H * .035 * q], fill=(70, 74, 120, 80))
    return canvas(W, H, '#8FB2D6', fn, seed_of(kind), 2, .012)


def paint_window():
    global OUT
    OUT = 1.5
    A = Atlas('M_window', 2048, 2048)
    for k in ('lace', 'green', 'rose', 'lemon', 'navy', 'orange', 'room', 'plant', 'shoji', 'blind'):
        A.put('pd_' + k, pane(k, 192, 240), 'rect', 1.65, 2.05, 4)
    for k in ('lace', 'green', 'rose', 'lemon', 'navy', 'orange', 'room', 'plant', 'cat', 'shoji', 'blind', 'shop'):
        A.put('pw_' + k, pane(k, 192, 136), 'rect', 1.65, 1.15, 4)
    for k in ('lace', 'frost', 'plant', 'blind', 'rose', 'room'):
        A.put('ps_' + k, pane(k, 76, 110), 'rect', .6, .9, 4)
    A.put('ps_long', pane('lace', 64, 200), 'rect', .5, 1.7, 4)
    A.put('pw_big', pane('blind', 300, 200), 'rect', 3., 2., 4)
    return A


# ------------------------------------------------------------------ 招牌和印刷品（M_sign 夜里亮，M_print 不亮，共用一张图）
def paint_sign():
    global OUT
    OUT = 1.8
    A = Atlas('M_sign', 2048, 2048)
    ink, W_ = hexi('#3F4354'), hexi('#FFFFFF')

    def put(n, w, h, col, fn, wm, on=False, amt=.006):
        A.put(n, canvas(w, h, col, fn, seed_of(n), 3, amt), 'rect', wm, wm * h / w, 3)
        if not on:
            A.reg[n]['mat'] = 'M_print'

    def flower(d, q, x, y, s, col='#F2A9BC'):
        for k in range(5):
            t = k * math.tau / 5 - math.pi / 2
            d.ellipse([(x + s * .6 * math.cos(t) - s * .5) * q, (y + s * .6 * math.sin(t) - s * .5) * q, (x + s * .6 * math.cos(t) + s * .5) * q, (y + s * .6 * math.sin(t) + s * .5) * q], fill=hexi(col))
        d.ellipse([(x - s * .25) * q, (y - s * .25) * q, (x + s * .25) * q, (y + s * .25) * q], fill=hexi('#F8E9A2'))

    def cat(d, q, x, y, s, col, face=True):
        c = hexi(col)
        d.ellipse([(x - s) * q, (y - s * .82) * q, (x + s) * q, (y + s * .86) * q], fill=c)
        for k in (-1, 1):
            d.polygon([((x + k * s * .95) * q, (y - s * .2) * q), ((x + k * s * .82) * q, (y - s * 1.3) * q), ((x + k * s * .15) * q, (y - s * .75) * q)], fill=c)
            if face:
                d.ellipse([(x + k * s * .42 - s * .13) * q, (y - s * .16) * q, (x + k * s * .42 + s * .13) * q, (y + s * .2) * q], fill=ink)
        if face:
            d.polygon([((x - s * .1) * q, (y + s * .28) * q), ((x + s * .1) * q, (y + s * .28) * q), (x * q, (y + s * .4) * q)], fill=hexi('#EA95AB'))

    def whale(d, q, x, y, s, col='#6596DA'):
        d.pieslice([(x - s) * q, (y - s * .8) * q, (x + s * .9) * q, (y + s * .8) * q], 0, 180, fill=hexi(col))
        d.polygon([((x + s * .7) * q, y * q), ((x + s * 1.35) * q, (y - s * .75) * q), ((x + s * 1.2) * q, (y + s * .15) * q)], fill=hexi(col))
        d.ellipse([(x - s * .62) * q, (y + s * .14) * q, (x - s * .42) * q, (y + s * .34) * q], fill=W_)
        for k in (-1, 1):
            d.arc([(x - s * .35 + min(0, k) * s * .35) * q, (y - s * .55) * q, (x - s * .35 + max(0, k) * s * .35) * q, (y - s * .1) * q], 180, 360, fill=hexi('#8FC7EE'), width=int(s * .1 * q) + 1)

    # 亮灯招牌
    put('sg_apt', 116, 440, '#FBF6E6', lambda d, q: (rr(d, q, [5, 5, 111, 435], 8, outline=hexi('#8FC7EE'), width=5), whale(d, q, 54, 58, 30), text(d, q, (58, 238), '汐见公寓', 66, hexi('#455B82'), vertical=True, gap=1.13),
                                                      text(d, q, (58, 410), 'SHIOMI', 17, hexi('#8FC7EE'))), .8, True)
    put('sg_laundry', 640, 116, '#8FC7EE', lambda d, q: (
        [d.ellipse([(x - s) * q, (y - s) * q, (x + s) * q, (y + s) * q], fill=(255, 255, 255, a)) for x, y, s, a in ((40, 60, 30, 90), (86, 28, 16, 110), (74, 92, 12, 120), (600, 40, 30, 90), (560, 88, 16, 110), (620, 92, 10, 130))],
        text(d, q, (322, 48), '泡泡自助洗衣', 60, W_, stroke=3, sfill=hexi('#5C93C4')), text(d, q, (322, 97), 'COIN LAUNDRY · 24 小时', 20, W_)), 5.2, True)
    put('sg_bubble', 150, 150, '#FDFCF8', lambda d, q: (d.ellipse([4 * q, 4 * q, 146 * q, 146 * q], fill=hexi('#BDE0F6'), outline=hexi('#6FAEDD'), width=6 * q),
                                                         d.arc([22 * q, 20 * q, 128 * q, 126 * q], 190, 260, fill=W_, width=9 * q), text(d, q, (75, 78), '洗', 74, hexi('#4C86C0'))), 1.3, True)
    put('sg_clinic', 420, 84, '#FBFAF6', lambda d, q: (d.rectangle([0, 74 * q, 420 * q, 84 * q], fill=hexi('#66B583')),
                                                       d.rectangle([30 * q, 16 * q, 46 * q, 62 * q], fill=hexi('#66B583')), d.rectangle([15 * q, 31 * q, 61 * q, 47 * q], fill=hexi('#66B583')),
                                                       text(d, q, (168, 39), '潮见诊所', 44, hexi('#3F6F58')), text(d, q, (335, 39), '内科 · 儿科', 23, hexi('#66B583'))), 4.2, True)
    put('sg_cross', 84, 84, '#66B583', lambda d, q: (d.rectangle([32 * q, 12 * q, 52 * q, 72 * q], fill=W_), d.rectangle([12 * q, 32 * q, 72 * q, 52 * q], fill=W_)), .7, True)
    put('sg_flower', 400, 78, '#FFF7EE', lambda d, q: (rr(d, q, [3, 3, 397, 75], 10, outline=hexi('#EA95AB'), width=3), flower(d, q, 44, 39, 22), flower(d, q, 356, 39, 22, '#F7D272'),
                                                       text(d, q, (200, 38), '转角花店', 48, hexi('#4F7A66'))), 3.4, True)
    put('sg_vend', 96, 40, '#F6F5F1', lambda d, q: text(d, q, (48, 19), '冷 · 热', 22, hexi('#DD6A62')), .7, True)
    # 不亮的牌子
    put('pr_aptstone', 240, 64, '#8A8E9E', lambda d, q: text(d, q, (120, 31), '汐见公寓', 40, hexi('#FBF6E6')), 1.2)
    put('pr_park', 250, 116, '#B98C62', lambda d, q: (rr(d, q, [5, 5, 245, 111], 8, outline=hexi('#F5E8CB'), width=3), text(d, q, (125, 40), '汐见丘儿童公园', 29, hexi('#FFF7E6')),
                                                      text(d, q, (125, 82), '球类请轻轻踢 · 傍晚五点回家', 14.5, hexi('#FFF0D2'))), 1.5)
    put('pr_view', 250, 116, '#7C6152', lambda d, q: (rr(d, q, [5, 5, 245, 111], 6, outline=hexi('#E6D096'), width=3), text(d, q, (125, 42), '汐见丘观景台', 33, hexi('#FFF7E6')),
                                                      text(d, q, (125, 84), '海拔 11 米，看得见海', 17, hexi('#F5E8CB'))), 1.5)

    def pano(d, q):
        d.rectangle([0, 0, 420 * q, 60 * q], fill=hexi('#CFE6F6'))
        d.rectangle([0, 58 * q, 420 * q, 96 * q], fill=hexi('#7FB6DC'))
        d.rectangle([0, 84 * q, 420 * q, 140 * q], fill=hexi('#E9DCC4'))
        for i in range(26):
            x = 8 + i * 16
            d.polygon([((x - 9) * q, 96 * q), ((x + 1) * q, (84 - (i * 7) % 11) * q), ((x + 11) * q, 96 * q)], fill=hexi(['#6E82AA', '#C8745D', '#7FA08C'][i % 3]))
        for i in range(8):
            d.ellipse([(14 + i * 17) * q, 74 * q, (36 + i * 17) * q, 94 * q], fill=hexi('#F6C6D6'))
        d.rectangle([250 * q, 66 * q, 320 * q, 92 * q], fill=hexi('#F6F5F1'), outline=hexi('#8D95A6'), width=2 * q)
        d.rectangle([276 * q, 52 * q, 294 * q, 70 * q], fill=hexi('#DD6A62'))
        for x, s in ((82, '樱花道'), (285, '镜原站'), (376, '海')):
            d.line([x * q, 40 * q, x * q, 58 * q], fill=ink, width=2 * q)
            text(d, q, (x, 26), s, 21, ink)
        text(d, q, (210, 118), '从这里看到的镜原市', 22, hexi('#6B5A4A'))
        rr(d, q, [2, 2, 418, 138], 5, outline=hexi('#7C6152'), width=4)
    put('pr_pano', 420, 140, '#E9DCC4', pano, 1.5)
    put('pr_obs', 250, 84, '#D8B570', lambda d, q: (rr(d, q, [4, 4, 246, 80], 4, outline=hexi('#7C6152'), width=2.5), text(d, q, (125, 31), '旧汐见气象观测所', 27, hexi('#5A4636')),
                                                    text(d, q, (125, 61), '1928 年建 · 现为民居，请从外面看', 13, hexi('#5A4636'))), 1.05)
    put('pr_trash', 150, 210, '#FBFAF4', lambda d, q: (d.rectangle([0, 0, 150 * q, 34 * q], fill=hexi('#66B583')), text(d, q, (75, 17), '垃圾投放点', 23, W_),
                                                       [(rr(d, q, [10, 44 + i * 32, 62, 70 + i * 32], 4, fill=hexi(c)), text(d, q, (36, 57 + i * 32), a, 17, W_), text(d, q, (104, 57 + i * 32), b, 17, ink))
                                                        for i, (a, b, c) in enumerate((('可燃', '周一 周四', '#EA8A72'), ('塑料', '周三', '#6596DA'), ('纸类', '周五', '#C79A62'), ('瓶罐', '周二', '#66B583')))],
                                                       text(d, q, (75, 190), '早上八点前，盖好网', 13.5, hexi('#DD6A62'))), .75)
    put('pr_catsign', 110, 110, '#F7D272', lambda d, q: (rr(d, q, [4, 4, 106, 106], 8, outline=ink, width=4), cat(d, q, 55, 46, 22, '#4B4F68', False), text(d, q, (55, 87), '有猫 慢行', 18, ink)), .55)
    put('pr_kids', 110, 110, '#F7D272', lambda d, q: (rr(d, q, [4, 4, 106, 106], 8, outline=ink, width=4),
                                                      [(d.ellipse([(x - 7) * q, 22 * q, (x + 7) * q, 36 * q], fill=ink), d.line([x * q, 36 * q, x * q, 56 * q], fill=ink, width=8 * q),
                                                        d.line([x * q, 54 * q, (x - 9) * q, 72 * q], fill=ink, width=5 * q), d.line([x * q, 54 * q, (x + 9) * q, 72 * q], fill=ink, width=5 * q)) for x in (38, 70)],
                                                      text(d, q, (55, 88), '注意儿童', 18, ink)), .55)
    put('pr_park_no', 96, 140, '#FBFAF4', lambda d, q: (d.ellipse([18 * q, 12 * q, 78 * q, 72 * q], fill=hexi('#6596DA'), outline=hexi('#DD6A62'), width=8 * q), d.line([29 * q, 23 * q, 67 * q, 61 * q], fill=hexi('#DD6A62'), width=8 * q),
                                                        text(d, q, (48, 92), '门前请勿', 18, ink), text(d, q, (48, 118), '停车', 20, hexi('#DD6A62'))), .4)
    put('pr_lot', 180, 210, '#FBFAF4', lambda d, q: (d.rectangle([0, 0, 180 * q, 74 * q], fill=hexi('#6596DA')), text(d, q, (90, 37), '月租停车场', 29, W_), text(d, q, (90, 104), '尚有空位', 32, hexi('#DD6A62')),
                                                     text(d, q, (90, 144), '每月 12,000 token', 17.5, ink), text(d, q, (90, 180), '汐见丘三号', 18, hexi('#8D95A6'))), .95)
    put('pr_hours', 150, 200, '#FBFAF6', lambda d, q: (d.rectangle([0, 0, 150 * q, 34 * q], fill=hexi('#66B583')), text(d, q, (75, 17), '门诊时间', 21, W_), text(d, q, (75, 58), '上午 9:00—12:00', 15.5, ink),
                                                       text(d, q, (75, 84), '下午 2:00—6:00', 15.5, ink), text(d, q, (75, 120), '周日休诊', 19, hexi('#DD6A62')), text(d, q, (75, 154), 'AI 同学过热', 15, hexi('#6596DA')), text(d, q, (75, 176), '也请先挂号', 15, hexi('#6596DA'))), .6)
    put('pr_price', 250, 170, '#FBFAF6', lambda d, q: (rr(d, q, [3, 3, 247, 167], 6, outline=hexi('#6FAEDD'), width=4), text(d, q, (125, 26), '自助价目', 23, hexi('#4C86C0')),
                                                       [(text(d, q, (20, 60 + i * 27), a, 17, ink, anchor='lm'), text(d, q, (230, 60 + i * 27), b, 17, hexi('#DD6A62'), anchor='rm'))
                                                        for i, (a, b) in enumerate((('标准洗 30 分', '300 token'), ('被子洗 60 分', '800 token'), ('烘干 10 分', '100 token'), ('洗涤剂 1 袋', '50 token')))]), 1.1)
    put('pr_trail', 100, 230, '#A9825D', lambda d, q: (rr(d, q, [4, 4, 96, 226], 5, outline=hexi('#F5E8CB'), width=3), text(d, q, (50, 94), '西口步道', 32, hexi('#FFF7E6'), vertical=True), text(d, q, (50, 186), '往旧水渠', 15, hexi('#F5E8CB')), text(d, q, (50, 206), '1.2 公里', 14, hexi('#F5E8CB'))), .5)
    put('pr_board', 330, 44, '#5F8F72', lambda d, q: (text(d, q, (165, 21), '汐见丘社区告示栏', 27, hexi('#FFF7E6')), [flower(d, q, x, 21, 11) for x in (24, 306)]), 2.25)
    for i, s in enumerate(('汐见丘 1-3', '汐见丘 2-7', '汐见丘 2-14', '汐见丘 3-1')):
        put('pr_addr%d' % i, 44, 170, '#4C7FB8', lambda d, q, s=s: (rr(d, q, [2, 2, 42, 168], 3, outline=W_, width=1.6), text(d, q, (22, 62), s[:3], 27, W_, vertical=True), text(d, q, (22, 134), s[4:], 16, W_)), .2)

    # 告示栏里的纸
    def paper(n, col, fn):
        put(n, 104, 140, col, fn, .3)
    paper('nt_maint', '#EAF4FB', lambda d, q: (d.rectangle([0, 0, 104 * q, 28 * q], fill=hexi('#455B82')), text(d, q, (52, 14), '网络维护', 20, W_), text(d, q, (52, 56), '3:00', 38, hexi('#455B82')), text(d, q, (52, 92), '每天凌晨', 15, ink), text(d, q, (52, 114), '全城断网几分钟', 13, ink)))
    paper('nt_cat', '#FFF6E8', lambda d, q: (text(d, q, (52, 18), '寻猫', 26, hexi('#DD6A62')), cat(d, q, 52, 62, 22, '#F2AA66'), text(d, q, (52, 102), '名字叫 Token', 14, ink), text(d, q, (52, 122), '爱在公寓楼下睡觉', 11.5, ink)))
    paper('nt_ai', '#F6FBF4', lambda d, q: (d.rectangle([0, 0, 104 * q, 34 * q], fill=hexi('#3FBF7F')), text(d, q, (52, 17), '共生计划', 21, W_), whale(d, q, 50, 66, 20), text(d, q, (52, 102), 'AI 特别班入学', 14, ink), text(d, q, (52, 122), '请多关照', 15, hexi('#3FBF7F'))))
    paper('nt_fes', '#FDE6EE', lambda d, q: ([flower(d, q, x, y, s) for x, y, s in ((18, 18, 9), (88, 30, 11), (20, 118, 10), (86, 120, 8))], text(d, q, (52, 46), '樱花祭', 28, hexi('#D9567C')), text(d, q, (52, 80), '四月十二日', 16, ink), text(d, q, (52, 104), '樱花道 十点起', 13, ink)))
    paper('nt_clean', '#EFF7E6', lambda d, q: (text(d, q, (52, 26), '社区清扫', 21, hexi('#4F7A66')), text(d, q, (52, 58), '周日上午八点', 14, ink), text(d, q, (52, 82), '公园门口集合', 14, ink), text(d, q, (52, 112), '有饭团', 20, hexi('#F2914E'))))
    paper('nt_piano', '#FFFDF6', lambda d, q: (text(d, q, (52, 24), '钢琴教室', 21, hexi('#6A5AA0')), [d.rectangle([(12 + i * 11.6) * q, 44 * q, (22 + i * 11.6) * q, 84 * q], fill=W_, outline=ink, width=q) for i in range(7)],
                                               [d.rectangle([(19 + i * 11.6) * q, 44 * q, (26 + i * 11.6) * q, 66 * q], fill=ink) for i in (0, 1, 3, 4, 5)], text(d, q, (52, 106), '坡上第三家', 14, ink), text(d, q, (52, 125), '初学也欢迎', 13, ink)))
    paper('nt_fire', '#FFF0EC', lambda d, q: (d.rectangle([0, 0, 104 * q, 32 * q], fill=hexi('#DD6A62')), text(d, q, (52, 16), '小心火烛', 21, W_), text(d, q, (52, 62), '出门前', 17, ink), text(d, q, (52, 88), '关好煤气', 20, ink), text(d, q, (52, 120), '汐见丘消防团', 12, hexi('#8D95A6'))))
    paper('nt_kid', '#F4F0FB', lambda d, q: (text(d, q, (52, 22), '读书会', 24, hexi('#6A5AA0')), d.polygon([(20 * q, 46 * q), (52 * q, 54 * q), (84 * q, 46 * q), (84 * q, 82 * q), (52 * q, 90 * q), (20 * q, 82 * q)], fill=hexi('#D2C5E9'), outline=ink), text(d, q, (52, 108), '每周六 两点', 14, ink), text(d, q, (52, 126), '图书角', 13, ink)))
    return A


# ------------------------------------------------------------------ 叶子、铁丝网、花瓣（带透明）
def paint_leaf():
    A = Atlas('M_leaf', 1024, 1024, '#7FAE6E', True)
    G = ['#86B873', '#6FA564', '#9CCB82', '#5E9459', '#B0D890']

    def leafcv(w, h, fn, base='#7BAA69', ss=3):
        im = Image.new('RGBA', (w * ss, h * ss), hexi(base, 0))
        fn(ImageDraw.Draw(im), ss)
        a = np.asarray(im.resize((w, h), Image.LANCZOS)).copy()
        m = a[..., 3] < 20                                  # 透明处填平均叶色，缩小时不出黑边
        a[m, :3] = hexi(base, None)
        return Image.fromarray(a)

    def leaf(d, q, x, y, s, t, col, w=.55):
        c, n = math.cos(t), math.sin(t)
        P = [(0, 0), (.3, w * .5), (.62, w * .46), (1, 0), (.62, -w * .46), (.3, -w * .5)]
        d.polygon([((x + (a * c - b * n) * s) * q, (y + (a * n + b * c) * s) * q) for a, b in P], fill=hexi(col))
        d.line([x * q, y * q, (x + c * s * .8) * q, (y + n * s * .8) * q], fill=hexi(mixhex(col, '#FFFFFF', .28)), width=max(1, int(s * .07 * q)))

    def heart(d, q, x, y, s, t, col):
        c, n = math.cos(t), math.sin(t)
        P = [(0, 0), (-.12, .3), (.12, .52), (.45, .42), (1, 0), (.45, -.42), (.12, -.52), (-.12, -.3)]
        d.polygon([((x + (a * c - b * n) * s) * q, (y + (a * n + b * c) * s) * q) for a, b in P], fill=hexi(col))
        d.line([x * q, y * q, (x + c * s * .75) * q, (y + n * s * .75) * q], fill=hexi(mixhex(col, '#FFFFFF', .3)), width=max(1, int(s * .08 * q)))

    def ivy(d, q, W, H, n, seed, hang=False):
        r = np.random.default_rng(seed)
        L = []
        for _ in range(n):
            if hang:
                k = r.integers(0, 7)
                ln = [.95, .6, .8, .5, .9, .7, .45][k]
                y = r.uniform(0, ln) * H
                x = (k + .5) / 7 * W + r.normal(0, 8) * (1.3 - y / H)
            else:
                x, y = r.uniform(14, W - 14), r.uniform(14, H - 14)
                if ((x - W / 2) / (W * .5)) ** 2 + ((y - H / 2) / (H * .5)) ** 2 > 1.05:
                    continue
            L.append((x, y, r.uniform(15, 25), math.pi / 2 + r.normal(0, .8), G[r.integers(5)]))
        for i, (x, y, s, t, c) in enumerate(L):
            heart(d, q, x, y, s, t, mixhex(c, '#4B5C78', .22) if i < len(L) * .4 else c)
    A.put('l_ivy', leafcv(248, 248, lambda d, q: ivy(d, q, 248, 248, 330, 1)), 'rect', 1.3, 1.3, 4)
    A.put('l_hang', leafcv(248, 248, lambda d, q: ivy(d, q, 248, 248, 260, 2, True)), 'rect', 1.3, 1.3, 4)

    def bush(d, q, W, H, n, seed, cols=G):
        r = np.random.default_rng(seed)
        d.ellipse([W * .24 * q, H * .26 * q, W * .76 * q, H * .78 * q], fill=hexi('#5F8F62'))
        for i in range(n):
            t, rad = r.uniform(0, math.tau), math.sqrt(r.uniform(0, 1))
            x, y = W / 2 + math.cos(t) * rad * W * .36, H * .52 + math.sin(t) * rad * H * .36
            a = (math.atan2(y - H * .6, x - W / 2) if rad > .45 else r.uniform(0, math.tau)) + r.normal(0, .5)
            c = cols[r.integers(len(cols))]
            leaf(d, q, x, y, r.uniform(20, 31), a, mixhex(c, '#4B5C78', .24) if i < n * .4 else c, .62)
    A.put('l_bush', leafcv(200, 200, lambda d, q: bush(d, q, 200, 200, 210, 3)), 'rect', 1., 1., 4)

    def tuft(d, q, W, H, seed, flower=None):
        r = np.random.default_rng(seed)
        for i in range(34):
            x0 = W / 2 + r.normal(0, W * .13)
            lean = (x0 - W / 2) / W * 1.8 + r.normal(0, .25)
            h = H * r.uniform(.5, .95)
            x1, y1 = x0 + lean * h * .8, H - h
            c = hexi(G[r.integers(5)])
            d.polygon([((x0 - 2.6) * q, H * q), ((x0 + 2.6) * q, H * q), ((x0 * .4 + x1 * .6 + 1.8) * q, (H - h * .6) * q), (x1 * q, y1 * q), ((x0 * .4 + x1 * .6 - 1.8) * q, (H - h * .6) * q)], fill=c)
        if flower:
            for i in range(9):
                x, y = W * r.uniform(.2, .8), H * r.uniform(.2, .55)
                d.line([x * q, y * q, (W / 2 + (x - W / 2) * .4) * q, H * q], fill=hexi('#6FA564'), width=int(2.4 * q))
                s = r.uniform(7, 10)
                for k in range(5):
                    t = k * math.tau / 5
                    d.ellipse([(x + s * .7 * math.cos(t) - s * .6) * q, (y + s * .7 * math.sin(t) - s * .6) * q, (x + s * .7 * math.cos(t) + s * .6) * q, (y + s * .7 * math.sin(t) + s * .6) * q], fill=hexi(flower))
                d.ellipse([(x - s * .35) * q, (y - s * .35) * q, (x + s * .35) * q, (y + s * .35) * q], fill=hexi('#FBE9A6'))
    A.put('l_tuft', leafcv(120, 90, lambda d, q: tuft(d, q, 120, 90, 4)), 'rect', .6, .45, 4)
    for n, c in dict(pink='#F2A0B8', yellow='#F7CF5E', white='#FBFAF4', blue='#8FB4EA', red='#E5716B', lilac='#BFA6E2').items():
        A.put('l_f' + n, leafcv(110, 100, lambda d, q, c=c, n=n: tuft(d, q, 110, 100, seed_of(n), c)), 'rect', .5, .45, 4)

    def fuji(d, q):                                         # 紫藤
        r = np.random.default_rng(5)
        for k in range(4):
            x0 = 24 + k * 26
            L = [150, 176, 128, 160][k]
            for i in range(70):
                t = r.uniform(0, 1)
                x, y = x0 + min(12, max(-12, r.normal(0, 6.5))) * (1.1 - t), 10 + t * L
                s = 5.2 * (1.15 - t * .6)
                d.ellipse([(x - s) * q, (y - s) * q, (x + s) * q, (y + s) * q], fill=hexi(['#C3AEEA', '#AE97DF', '#DCCFF5', '#9D88D2'][r.integers(4)]))
    A.put('l_fuji', leafcv(126, 200, fuji, '#B7A2E4'), 'rect', .7, 1.1, 4)

    def net(d, q, W, H, col, step, lw):
        for i in range(-H // step - 1, W // step + 2):
            d.line([i * step * q, 0, (i * step + H) * q, H * q], fill=hexi(col), width=int(lw * q))
            d.line([i * step * q, H * q, (i * step + H) * q, 0], fill=hexi(col), width=int(lw * q))
    A.put('l_mesh', leafcv(128, 128, lambda d, q: net(d, q, 128, 128, '#7FB79A', 16, 2.), '#7FB79A'), 'cell', 1., 1., 6, None, True)
    A.put('l_net', leafcv(128, 128, lambda d, q: net(d, q, 128, 128, '#5F9FCB', 8, 2.2), '#5F9FCB'), 'cell', 1., 1., 6, None, True)

    def petals(d, q):
        r = np.random.default_rng(6)
        for i in range(64):
            x, y = 100 + r.normal(0, 44), 100 + r.normal(0, 44)
            if 8 < x < 192 and 8 < y < 192:
                leaf(d, q, x, y, r.uniform(6, 9.5), r.uniform(0, math.tau), ['#F9D3DF', '#F6BFD0', '#FCE4EB'][r.integers(3)], .8)
    A.put('l_petals', leafcv(200, 200, petals, '#F8CEDB'), 'rect', 2., 2., 4)

    def chalk(d, q):                                        # 跳房子
        c = [hexi(x) for x in ('#FFFFFF', '#F9C9D8', '#BFE3F6', '#FBE9A6')]
        B = [(40, 250), (40, 200), (15, 150), (65, 150), (40, 100), (15, 50), (65, 50), (40, 2)]
        for i, (x, y) in enumerate(B):
            for k in range(2):
                o = k * 1.2
                d.rounded_rectangle([(x + o) * q, (y + o) * q, (x + 48 - o) * q, (y + 47 - o) * q], 3 * q, outline=c[i % 4], width=int(2.6 * q))
            text(d, q, (x + 24, y + 23), str(i + 1), 26, c[i % 4])
    A.put('l_chalk', leafcv(128, 302, chalk, '#F3EEF0'), 'rect', 1.1, 2.6, 4)

    def chalk2(d, q):                                       # 小朋友画的鲸鱼、猫和太阳
        w = int(3 * q)
        d.arc([10 * q, 40 * q, 110 * q, 120 * q], 0, 360, fill=hexi('#BFE3F6'), width=w)
        d.line([108 * q, 78 * q, 132 * q, 52 * q, 134 * q, 84 * q, 110 * q, 84 * q], fill=hexi('#BFE3F6'), width=w)
        d.ellipse([30 * q, 70 * q, 37 * q, 77 * q], fill=hexi('#FFFFFF'))
        d.arc([30 * q, 84 * q, 60 * q, 104 * q], 10, 160, fill=hexi('#FFFFFF'), width=w)
        d.arc([44 * q, 8 * q, 58 * q, 40 * q], 180, 360, fill=hexi('#FFFFFF'), width=w)
        d.arc([58 * q, 8 * q, 72 * q, 40 * q], 180, 360, fill=hexi('#FFFFFF'), width=w)
        d.ellipse([150 * q, 14 * q, 182 * q, 46 * q], outline=hexi('#FBE9A6'), width=w)
        for k in range(8):
            t = k * math.tau / 8
            d.line([(166 + 20 * math.cos(t)) * q, (30 + 20 * math.sin(t)) * q, (166 + 28 * math.cos(t)) * q, (30 + 28 * math.sin(t)) * q], fill=hexi('#FBE9A6'), width=w)
        d.ellipse([148 * q, 88 * q, 188 * q, 124 * q], outline=hexi('#F9C9D8'), width=w)
        d.line([150 * q, 98 * q, 150 * q, 78 * q, 162 * q, 90 * q], fill=hexi('#F9C9D8'), width=w)
        d.line([174 * q, 90 * q, 186 * q, 78 * q, 186 * q, 98 * q], fill=hexi('#F9C9D8'), width=w)
    A.put('l_chalk2', leafcv(200, 130, chalk2, '#F3EEF0'), 'rect', 2.2, 1.43, 4)

    def cross(d, q):                                        # 伸缩门
        for i in range(-2, 9):
            for s in (1, -1):
                x = i * 26
                d.line([x * q, (4 if s > 0 else 116) * q, (x + 56) * q, (116 if s > 0 else 4) * q], fill=hexi('#B4BCC8'), width=int(5 * q))
        for y in (4, 116):
            d.line([0, y * q, 208 * q, y * q], fill=hexi('#9CA5B3'), width=int(6 * q))
    A.put('l_cross', leafcv(208, 120, cross, '#B4BCC8'), 'rect', 2., 1.15, 4)

    def veg(d, q):
        r = np.random.default_rng(8)
        for i in range(26):
            t = -math.pi * r.uniform(.06, .94)
            c = ['#8CC56E', '#A8D884', '#74AF60', '#BFE59A'][r.integers(4)]
            leaf(d, q, 60, 88, r.uniform(44, 66), t, c, .66)
    A.put('l_veg', leafcv(120, 92, veg, '#93C876'), 'rect', .5, .38, 4)
    return A


JOBS = dict(wall=paint_wall, stone=paint_stone, roof=paint_roof, ground=paint_ground, paint=paint_paint, window=paint_window, sign=paint_sign, leaf=paint_leaf)
MIRROR = {}


def _run(a):
    name, out = a
    A = JOBS[name]().pack()
    im = A.im
    if not A.alpha:
        im = im.convert('RGB')
    im.save(f'{out}/{name}.png', optimize=True)
    return A.reg


def paint_all(out, only=None):
    names = [n for n in JOBS if not only or n in only]
    with get_context('spawn').Pool(4) as p:
        regs = p.map(_run, [(n, str(out)) for n in names], 1)
    reg = {}
    for r in regs:
        for k in r:
            assert k not in reg, k
        reg.update(r)
    return reg


if __name__ == '__main__':
    import sys, json, time
    t = time.time()
    r = paint_all(sys.argv[1], sys.argv[2:])
    json.dump(r, open(sys.argv[1] + '/reg.json', 'w'))
    print('PAINT', len(r), round(time.time() - t, 1), 's')
