"""贴图：全部由 numpy / PIL 现画，随机种子固定。画法统一：大色块 + 软边色斑 + 细的亮边暗边，不用照片，也不撒噪点。
坐标约定：图片上方 = V 大。地面贴图的上方朝北。"""
import math, os, random
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from scipy import ndimage, spatial
from scipy.special import erf
from atlas import *

FONT_DIR = Path('/usr/share/fonts/opentype/noto')
SANS, SERIF = str(FONT_DIR / 'NotoSansCJK-Bold.ttc'), str(FONT_DIR / 'NotoSerifCJK-Bold.ttc')
SC = 2                      # ttc 里简体中文字形的序号


def font(size, serif=False):
    return ImageFont.truetype(SERIF if serif else SANS, int(size), index=SC)


def hx(h):
    h = h.lstrip('#')
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def hf(h):
    return np.array(hx(PALETTE.get(h, h)), np.float32) / 255


def pc(name, k=1.0):
    """色板颜色，k<1 变暗 k>1 变亮，返回 PIL 用的 tuple"""
    c = np.array(hx(PALETTE.get(name, name)), float)
    c = c * k if k <= 1 else 255 - (255 - c) * (2 - k)
    return tuple(int(round(min(255, max(0, v)))) for v in c)


def mixc(a, b, t):
    a, b = np.array(hx(PALETTE.get(a, a)), float), np.array(hx(PALETTE.get(b, b)), float)
    return tuple(int(round(v)) for v in a + (b - a) * t)


# ------------------------------------------------------------------ 噪声（四方连续）
def noise(h, w, sig, seed):
    """高斯噪声映到 0..1，sig 是像素；可给 (sy, sx)"""
    sy, sx = (sig, sig) if np.isscalar(sig) else sig
    ky, kx = max(1, int(sy / 3)), max(1, int(sx / 3))
    hh, ww = max(4, h // ky), max(4, w // kx)
    r = np.random.default_rng(seed).standard_normal((hh, ww)).astype(np.float32)
    r = ndimage.gaussian_filter(r, (sy * hh / h, sx * ww / w), mode='wrap')
    r = (r - r.mean()) / (r.std() + 1e-9)
    if (hh, ww) != (h, w):
        yy = (np.arange(h) + .5) * hh / h - .5
        xx = (np.arange(w) + .5) * ww / w - .5
        r = ndimage.map_coordinates(r, np.meshgrid(yy, xx, indexing='ij'), order=1, mode='grid-wrap')
    return (0.5 + 0.5 * erf(r / 1.25)).astype(np.float32)


def blotch(h, w, sig, seed, n=4, soft=.22):
    """软边色斑：像笔刷一块块叠出来的明暗，返回 -1..1"""
    s = noise(h, w, sig, seed) * n
    f = s - np.floor(s)
    t = np.clip((f - .5 + soft) / (2 * soft), 0, 1)
    return ((np.floor(s) + t * t * (3 - 2 * t)) / n * 2 - 1).astype(np.float32)


def ss(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def ihash(*a):
    h = np.zeros(np.broadcast(*a).shape if len(a) > 1 else a[0].shape, np.int64)
    for i, v in enumerate(a):
        h = (h ^ (np.asarray(v).astype(np.int64) * [73856093, 19349663, 83492791, 2971215073, 1500450271][i])) & 0x7fffffff
        h = (h * 1103515245 + 12345) & 0x7fffffff
    return (h >> 7) % 4093


def stones(lab, d, cols, seed, ppm, gap=.012, gapcol='#A79CA8', edge=.02, relief=.07, vary=.05, brush=.03):
    """一片石头：lab 每块石头的编号，d 到石缝的距离（米）。返回 rgb。"""
    h, w = lab.shape
    rng = np.random.default_rng(seed)
    pal = np.stack([hf(c) for c in cols])
    table = pal[rng.integers(0, len(pal), 4093)] * (1 + rng.normal(0, vary, (4093, 1))).astype(np.float32)
    table = table + rng.normal(0, vary * .25, (4093, 3)).astype(np.float32)
    c = table[lab % 4093]
    c = c * (1 + brush * blotch(h, w, .05 * ppm, seed + 1)[..., None] + brush * .8 * blotch(h, w, .22 * ppm, seed + 2)[..., None])
    gy, gx = np.gradient(d)
    ln = np.sqrt(gx * gx + gy * gy) + 1e-6
    lit = (gx * .55 + gy * .83) / ln                # 左上来光：边朝左上的变亮
    t = np.clip(1 - (d - gap / 2) / edge, 0, 1)
    c = c * (1 + relief * (lit * t))[..., None]
    a = ss(gap / 2 - .6 / ppm, gap / 2 + .9 / ppm, d)[..., None]
    return hf(gapcol) * (1 - a) + c * a


class Grid:
    """矩形砌块的编号图和到缝距离图，单位米，y 向上"""

    def __init__(s, h, w, ppm):
        s.h, s.w, s.ppm = h, w, ppm
        s.lab = np.zeros((h, w), np.int64)
        s.d = np.zeros((h, w), np.float32)
        s.n = 1

    def rect(s, x0, x1, y0, y1):
        p = s.ppm
        c0, c1 = max(0, int(math.floor(x0 * p))), min(s.w, int(math.ceil(x1 * p)))
        r0, r1 = max(0, int(math.floor(s.h - y1 * p))), min(s.h, int(math.ceil(s.h - y0 * p)))
        if c1 <= c0 or r1 <= r0:
            return
        X = (np.arange(c0, c1) + .5) / p
        Y = (s.h - np.arange(r0, r1) - .5) / p
        d = np.minimum(np.minimum(X - x0, x1 - X)[None, :], np.minimum(Y - y0, y1 - Y)[:, None])
        m = d > 0
        s.d[r0:r1, c0:c1][m] = d[m]
        s.lab[r0:r1, c0:c1][m] = s.n
        s.n += 1

    def bond(s, x0, x1, y0, y1, bw, bh, rng=None, jitter=0., off=.5):
        """横砖顺砌：每行高 bh，砖长 bw"""
        rows = max(1, round((y1 - y0) / bh))
        for r in range(rows):
            a, b = y0 + (y1 - y0) * r / rows, y0 + (y1 - y0) * (r + 1) / rows
            x = x0 - (bw * off if r % 2 else 0)
            if rng is not None:
                x = x0 - rng.uniform(.1, .9) * bw
            while x < x1 - 1e-6:
                ww = bw * (1 + (rng.uniform(-jitter, jitter) if rng is not None else 0))
                e = x + ww
                if x1 - e < bw * .3:
                    e = x1
                s.rect(max(x, x0), min(e, x1), a, b)
                x = e


# ------------------------------------------------------------------ 花瓣
PETAL = [(0, -1), (.26, -.72), (.5, -.2), (.6, .25), (.5, .68), (.29, .98), (.11, .9), (0, .68), (-.11, .9), (-.29, .98), (-.5, .68), (-.6, .25), (-.5, -.2), (-.26, -.72)]
PINKS = ['#FCE4EB', '#FAD6E1', '#F7C8D7', '#F3B8CB', '#FDEEF2', '#EFA9C0']


def draw_petal(dr, x, y, r, rot, col, squash=1.0, k=1):
    c, s = math.cos(rot), math.sin(rot)
    f = lambda px, py: (x + (px * squash * c - py * s) * r, y + (px * squash * s + py * c) * r)
    dr.polygon([f(*p) for p in PETAL], fill=col)
    if r * k > 5:
        base = tuple(int(v * .93) for v in col[:3]) + tuple(col[3:])
        dr.polygon([f(0, -.95), f(.17, -.45), f(0, .1), f(-.17, -.45)], fill=base)


def draw_blossom(dr, x, y, r, rot, col, core='#D9718F'):
    for i in range(5):
        a = rot + i * math.tau / 5
        draw_petal(dr, x - math.sin(a) * r * .56, y + math.cos(a) * r * .56, r * .56, a, col, 1.12)
    q = r * .16
    dr.ellipse([x - q, y - q, x + q, y + q], fill=hx(core) + ((255,) if len(col) == 4 else ()))


def petal_sprites(size_px, seed):
    """小花瓣的 RGBA 小图：几种朝向、压扁程度和颜色"""
    rnd, out = random.Random(seed), []
    k = 8
    for i in range(160):
        r = size_px * rnd.uniform(.8, 1.2)
        n = int(r * 2 + 4)
        im = Image.new('RGBA', (n * k, n * k), (0, 0, 0, 0))
        dr = ImageDraw.Draw(im)
        col = hx(rnd.choice(PINKS)) + (255,)
        if i % 13 == 0:
            draw_blossom(dr, n * k / 2, n * k / 2, r * 1.0 * k, rnd.uniform(0, 6.28), col)
        else:
            draw_petal(dr, n * k / 2, n * k / 2, r * k, rnd.uniform(0, 6.28), col, rnd.uniform(.6, 1.05))
        a = np.asarray(im.resize((n, n), Image.BOX), np.float32) / 255
        al = a[..., 3:]
        rgbv = np.where(al > 0, a[..., :3] / np.maximum(al, 1e-3), 0)
        out.append(np.concatenate([np.clip(rgbv, 0, 1), al], -1))
    return out


def stamp(img, pts, sprites, rng, shadow=.10, wrapx=False):
    """把花瓣小图按点盖到不透明底图上，纵向循环"""
    h, w = img.shape[:2]
    for (x, y), k in zip(pts, rng.integers(0, len(sprites), len(pts))):
        s = sprites[k]
        n = s.shape[0]
        x0, y0 = int(x - n / 2), int(y - n / 2)
        cols = np.arange(x0, x0 + n)
        if wrapx:
            cols %= w
        elif x0 < 0 or x0 + n > w:
            continue
        rows = np.arange(y0, y0 + n) % h
        a = s[..., 3:]
        if shadow:
            r2 = (rows + 1) % h
            ix = np.ix_(r2, cols)
            img[ix] *= 1 - a * shadow
        ix = np.ix_(rows, cols)
        img[ix] = img[ix] * (1 - a) + s[..., :3] * a


# ------------------------------------------------------------------ 大道
def fan(X, Y, r, t, seg, period):
    """鱼鳞纹小方石：编号和到缝距离"""
    lab = np.zeros(X.shape, np.int64)
    d = np.zeros(X.shape, np.float32)
    done = np.zeros(X.shape, bool)
    hr = r / 2
    j0 = np.floor((Y - r) / hr).astype(int)
    for k in range(0, 5):
        j = j0 + k
        cy = j * hr
        off = np.where(j % 2 == 0, 0., r)
        i = np.round((X - off) / (2 * r))
        cx = i * 2 * r + off
        dx, dy = X - cx, Y - cy
        q = np.hypot(dx, dy)
        m = (q < r) & ~done
        ring = np.floor((r - q) / t)
        rr = r - (ring + .5) * t
        n = np.maximum(1, np.round(math.tau * np.maximum(rr, .01) / seg))
        th = (np.arctan2(dy, dx) / math.tau + .5) * n + ring * .5
        sg = np.floor(th)
        dd = np.minimum(np.minimum((r - q) - ring * t, (ring + 1) * t - (r - q)), np.minimum(th - sg, 1 - (th - sg)) * math.tau * rr / n)
        jm = np.mod(j, int(round(period / hr)))
        lab[m] = ihash(jm + 7, i + 9, ring + 3, sg)[m]
        d[m] = np.maximum(dd, 0)[m]
        done |= m
    return lab, d


def medallion(n, ppm):
    """每 9 米一朵的樱花拼花圆盘，返回 rgb、alpha"""
    k = 3
    im = Image.new('RGBA', (n * k, n * k), (0, 0, 0, 0))
    dr = ImageDraw.Draw(im)
    c = n * k / 2
    M = ppm * k
    rnd = random.Random(5)
    circ = lambda r, col: dr.ellipse([c - r * M, c - r * M, c + r * M, c + r * M], fill=col)
    circ(1.62, hx('#9C90A6') + (255,))
    for ring, (r0, r1, cnt, cols) in enumerate([(1.40, 1.605, 34, ['#C9A6AE', '#BE98A4', '#D2B2B6']), (1.17, 1.385, 26, ['#EFE4DA', '#E7DAD2', '#F4EBE1'])]):
        for i in range(cnt):
            a0, a1 = (i + .035) / cnt * math.tau, (i + .965) / cnt * math.tau
            pts = [(c + r1 * M * math.cos(a), c + r1 * M * math.sin(a)) for a in np.linspace(a0, a1, 5)]
            pts += [(c + r0 * M * math.cos(a), c + r0 * M * math.sin(a)) for a in np.linspace(a1, a0, 5)]
            dr.polygon(pts, fill=pc(rnd.choice(cols), rnd.uniform(.97, 1.03)) + (255,))
    circ(1.155, hx('#A08FA3') + (255,))
    for i in range(20):                                     # 花瓣之间的底石
        a0, a1 = (i + .03) / 20 * math.tau, (i + .97) / 20 * math.tau
        pts = [(c, c)] + [(c + 1.135 * M * math.cos(a), c + 1.135 * M * math.sin(a)) for a in np.linspace(a0, a1, 6)]
        dr.polygon(pts, fill=pc(rnd.choice(['#E6D9D6', '#DDD0D2', '#EADFD8']), rnd.uniform(.97, 1.02)) + (255,))
    for i in range(5):
        rot = i * math.tau / 5 + math.pi                    # 第一瓣指北
        for r, col in ((.545, '#A9808F'), (.515, ['#F0C3CD', '#F3CDD5', '#EDBDC9', '#F2C9D2', '#F0C5CF'][i])):
            draw_petal(dr, c - math.sin(rot) * .57 * M, c + math.cos(rot) * .57 * M, r * M, rot, hx(col) + (255,), 1.02)
        for s in (-1, 1):                                    # 花瓣由两三块石头拼成
            x1, y1 = c - math.sin(rot) * .12 * M, c + math.cos(rot) * .12 * M
            e = rot + s * .27
            dr.line([x1, y1, c - math.sin(e) * .92 * M, c + math.cos(e) * .92 * M], fill=hx('#D3A2B0') + (255,), width=int(.011 * M))
    for i in range(10):
        a = i * math.tau / 10 + .31
        dr.line([c, c, c + .3 * M * math.cos(a), c + .3 * M * math.sin(a)], fill=hx('#D2849C') + (255,), width=int(.014 * M))
        q = .026 * M
        dr.ellipse([c + .3 * M * math.cos(a) - q, c + .3 * M * math.sin(a) - q, c + .3 * M * math.cos(a) + q, c + .3 * M * math.sin(a) + q], fill=hx('#E8C27A') + (255,))
    circ(.12, hx('#CF7E98') + (255,))
    a = np.asarray(im.resize((n, n), Image.LANCZOS), np.float32) / 255
    return a[..., :3], a[..., 3:]


def avenue():
    S, ppm = AVENUE_SIZE, AVENUE_SIZE / AVENUE_M
    rng = np.random.default_rng(101)
    X, Y = np.meshgrid((np.arange(S) + .5) / ppm, (S - np.arange(S) - .5) / ppm)
    A = np.abs(X - 4.5)
    g = Grid(S, S, ppm)
    rows, prev = 16, []
    for r in range(rows):                                   # 中间一带大石板：每行宽窄不一，错缝
        y0, y1 = 9 * r / rows, 9 * (r + 1) / rows
        for _ in range(60):
            cuts, x = [], 2.3
            while x < 6.7 - 1.35:
                x += rng.uniform(.68, 1.2)
                cuts.append(x)
            if 6.7 - cuts[-1] < .5:
                cuts.pop()
            if all(abs(a - b) > .16 for a in cuts for b in prev):
                break
        prev = cuts
        e = [2.3] + cuts + [6.7]
        for a, b in zip(e[:-1], e[1:]):
            g.rect(a, b, y0, y1)
    c_mid = stones(g.lab, g.d, ['#EBE3DB', '#E4DAD2', '#F1EAE2', '#E9DEDA', '#DDD6DC', '#EFE5DA', '#EAD5D2'], 11, ppm, .014, '#B3A6AE', .022, .06, .022, .022)
    b = Grid(S, S, ppm)
    for i in range(18):
        for x0 in (2.08, 6.7):
            b.rect(x0, x0 + .22, i * .5, i * .5 + .5)
    for i in range(9):
        for x0 in (0., 8.67):
            b.rect(x0, x0 + .33, i * 1. + .5, i * 1. + 1.5)
            if i == 8:
                b.rect(x0, x0 + .33, -.5, .5)
    c_bor = stones(b.lab, b.d, ['#D3ABB2', '#CBA0AA', '#DAB5B9'], 13, ppm, .012, '#94849A', .02, .07, .03, .025)
    c_curb = stones(b.lab, b.d, ['#BDB6C6', '#B4ADC0', '#C6BFCB'], 14, ppm, .014, '#8B829A', .03, .09, .02, .03)
    flab, fd = fan(X, Y, .5625, .1125, .118, 9.)
    c_fan = stones(flab, fd, ['#D9CFCD', '#D0C5C8', '#E2D8D2', '#CBC2CB', '#DECDCB'], 15, ppm, .014, '#A297A6', .016, .07, .04, .02)
    img = np.where((A < 2.2)[..., None], c_mid, 0)
    img = np.where(((A >= 2.2) & (A < 2.42))[..., None], c_bor, img)
    img = np.where(((A >= 2.42) & (A < 4.07))[..., None], c_fan, img)
    slot = (np.mod(Y, .06) < .036)[..., None]
    img = np.where(((A >= 4.07) & (A < 4.17))[..., None], np.where(slot, hf('#5E5670'), hf('#A39AAC')), img)
    img = np.where((A >= 4.17)[..., None], c_curb, img)
    n = int(3.3 * ppm) // 2 * 2
    mc, ma = medallion(n, ppm)
    o = (S - n) // 2
    mc = mc * (1 + .035 * blotch(n, n, 11, 77)[..., None])
    img[o:o + n, o:o + n] = img[o:o + n, o:o + n] * (1 - ma) + mc * ma
    img = img * (1 + .022 * blotch(S, S, 260, 31)[..., None])
    # 花瓣：树荫下密，路中间稀
    pts = []
    dens = noise(S, S, 95, 33)
    for x0, x1, per in ((0, .55, 330), (.55, 1.3, 215), (1.3, 2.3, 95), (2.3, 3.3, 30), (3.3, 5.7, 11)):
        for a, e in ((x0, x1), (9 - x1, 9 - x0)) if x0 < 3.3 else ((x0, x1),):
            m = int((e - a) * 9 * per * 1.9)
            x, y = rng.uniform(a, e, m) * ppm, rng.uniform(0, S, m)
            keep = rng.random(m) < dens[np.clip(y.astype(int), 0, S - 1), np.clip(x.astype(int), 0, S - 1)] ** 1.6 * 1.25
            pts += list(zip(x[keep], y[keep]))
    order = rng.permutation(len(pts))
    stamp(img, [pts[i] for i in order], petal_sprites(3.9, 3), rng)
    return img


# ------------------------------------------------------------------ 其它地面
def voronoi(h, w, ppm, cell, seed, relax=2):
    H, W = h / ppm, w / ppm
    rng = np.random.default_rng(seed)
    n = int(H * W / cell ** 2)
    P = np.stack([rng.uniform(0, W, n), rng.uniform(0, H, n)], 1)
    q = max(1, int(cell * ppm / 14))
    gx, gy = np.meshgrid((np.arange(0, w, q) + .5) / ppm, (np.arange(0, h, q) + .5) / ppm)
    G = np.stack([gx.ravel(), gy.ravel()], 1)

    def tree(P):
        R = np.concatenate([P, P + [0, H], P - [0, H]])
        return spatial.cKDTree(R), np.tile(np.arange(len(P)), 3)
    for _ in range(relax):
        t, idx = tree(P)
        o = idx[t.query(G)[1]]
        cnt = np.maximum(np.bincount(o, minlength=n), 1)
        old = P.copy()
        dy = G[:, 1] - P[o][:, 1]
        dy = (dy + H / 2) % H - H / 2
        P = np.stack([np.bincount(o, G[:, 0], n) / cnt, (P[:, 1] + np.bincount(o, dy, n) / cnt) % H], 1)
        P[cnt == 1] = old[cnt == 1]
    t, idx = tree(P)
    X, Y = np.meshgrid((np.arange(w) + .5) / ppm, (h - np.arange(h) - .5) / ppm)
    dist, ii = t.query(np.stack([X.ravel(), Y.ravel()], 1), k=2, workers=-1)
    a, b = t.data[ii[:, 0]], t.data[ii[:, 1]]
    d = (dist[:, 1] ** 2 - dist[:, 0] ** 2) / (2 * np.linalg.norm(a - b, axis=1) + 1e-6)
    return idx[ii[:, 0]].reshape(h, w) + 1, d.reshape(h, w).astype(np.float32)


def herring(X, Y, W):
    i, j = np.floor(X / W).astype(np.int64), np.floor(Y / W).astype(np.int64)
    k = np.mod(i - j, 4)
    hor = k < 2
    x0 = np.where(hor, i - k, i)
    y0 = np.where(hor, j, np.where(k == 3, j, j - 1))
    u, v = X / W - x0, Y / W - y0
    L = np.where(hor, 2., 1.)
    Hh = np.where(hor, 1., 2.)
    d = np.minimum(np.minimum(u, L - u), np.minimum(v, Hh - v)) * W
    P = int(round(PAVE_LEN / W))
    return ihash(np.mod(x0, 512), np.mod(y0, P)), d.astype(np.float32)


def pave():
    S, ppm = PAVE_SIZE, PAVE_SIZE / PAVE_LEN
    out = np.zeros((S, S, 3), np.float32)
    rng = np.random.default_rng(202)
    spr = petal_sprites(2.6, 9)

    def col(name):
        x, px, wm = PAVE_COLS[name]
        return x, px, wm

    def xy(px):
        return np.meshgrid((np.arange(px) + .5) / ppm, (S - np.arange(S) - .5) / ppm)

    def petals(img, f):
        """f(x 米) → 每平方米片数"""
        h, w = img.shape[:2]
        m = int(w / ppm * PAVE_LEN * 60)
        x, y = rng.uniform(3, w - 3, m), rng.uniform(0, h, m)
        dn = noise(h, w, 50, int(w))
        keep = rng.random(m) < np.array([f(a / ppm) for a in x]) / 60 * (.2 + 1.6 * dn[y.astype(int), x.astype(int)])
        stamp(img, list(zip(x[keep], y[keep])), spr, rng)

    # 店前步道 4 m：s=0 靠花坛，s=4 靠门面；盲道在 1.2–1.5
    x0, px, wm = col('side')
    g = Grid(S, px, ppm)
    g.bond(.2, 1.2, 0, PAVE_LEN, .4, .2)
    g.bond(1.5, px / ppm - .2, 0, PAVE_LEN, .4, .2)
    a = stones(g.lab, g.d, ['#F0E0CE', '#EAD6C4', '#F4E7D7', '#E6D0C2', '#EFDCD0'], 21, ppm, .012, '#C4AFA8', .016, .05, .028, .02)
    g2 = Grid(S, px, ppm)
    g2.bond(0, .2, 0, PAVE_LEN, .2, .6, off=0)
    g2.bond(px / ppm - .2, px / ppm, 0, PAVE_LEN, .2, .6, off=0)
    b = stones(g2.lab, g2.d, ['#C2BBC8', '#B9B2C2'], 22, ppm, .014, '#948AA0', .02, .07)
    g3 = Grid(S, px, ppm)
    g3.bond(1.2, 1.5, 0, PAVE_LEN, .3, .3, off=0)
    c = stones(g3.lab, g3.d, ['#F3D27C', '#F0CB70', '#F6DA8C'], 23, ppm, .014, '#C9A764', .02, .05)
    X, Y = xy(px)
    bar = np.abs(np.mod((X - 1.2) / .3 * 4, 1) - .5) < .24
    inn = (np.mod(Y, .3) > .035) & (np.mod(Y, .3) < .265)
    c = np.where((bar & inn)[..., None], c * 1.07 + .02, c * .965)
    img = np.where((g.lab > 0)[..., None], a, np.where((g2.lab > 0)[..., None], b, c))
    img *= 1 + .025 * blotch(S, px, (170, 90), 24)[..., None]
    petals(img, lambda s: 95 * math.exp(-s / .9) + 9)
    out[:, x0:x0 + px] = img

    # 横街半幅 3.5 m：s=0 路边，s=3.5 路中
    x0, px, wm = col('street')
    X, Y = xy(px)
    hl, hd = herring(X - .52, Y, .15)
    a = stones(hl, hd, ['#E9CFC1', '#E3C6B8', '#EED8CA', '#DFC0B6', '#E8CEC6'], 31, ppm, .010, '#BC9F9C', .014, .05, .022, .018)
    g = Grid(S, px, ppm)
    g.bond(0, .36, 0, PAVE_LEN, .36, .8, off=0)
    g.bond(3.2, 3.5 + .02, 0, PAVE_LEN, .32, .6, off=0)
    b = stones(g.lab, g.d, ['#CFC7CC', '#C6BEC8', '#D8D0D2'], 32, ppm, .014, '#988EA2', .022, .07)
    g2 = Grid(S, px, ppm)
    g2.bond(.36, .52, 0, PAVE_LEN, .16, .3, off=0)
    c = stones(g2.lab, g2.d, ['#A98A92', '#A2828C'], 33, ppm, .012, '#7F6A7C', .016, .06)
    img = np.where((g.lab > 0)[..., None], b, np.where((g2.lab > 0)[..., None], c, a))
    img *= 1 + .028 * blotch(S, px, (190, 100), 34)[..., None]
    petals(img, lambda s: 26 * math.exp(-s / .5) + 6)
    out[:, x0:x0 + px] = img

    # 公园路半幅 1.5 m：砖边 + 浅米色压实路面
    x0, px, wm = col('park')
    X, Y = xy(px)
    img = np.tile(hf('#F1E2CB'), (S, px, 1)) * (1 + .03 * blotch(S, px, (60, 40), 41)[..., None] + .02 * blotch(S, px, 14, 42)[..., None])
    peb = Image.new('RGB', (px * 3, S * 3))
    pd = ImageDraw.Draw(peb)
    ma = Image.new('L', peb.size)
    md = ImageDraw.Draw(ma)
    for _ in range(420):
        x, y, r = rng.uniform(26, px) * 3, rng.uniform(4, S - 4) * 3, rng.uniform(1.6, 3.4) * 3
        q = pc(['#D8C3B0', '#CDBBB6', '#FBF1E0', '#E2CDB6'][rng.integers(4)])
        pd.ellipse([x - r, y - r * .8, x + r, y + r * .8], fill=q)
        md.ellipse([x - r, y - r * .8, x + r, y + r * .8], fill=255)
    al = np.asarray(ma.resize((px, S), Image.BOX), np.float32)[..., None] / 255
    img = img * (1 - al) + np.asarray(peb.resize((px, S), Image.BOX), np.float32) / 255
    g = Grid(S, px, ppm)
    g.bond(0, .14, 0, PAVE_LEN, .14, .24, off=0)
    b = stones(g.lab, g.d, ['#D59A88', '#CC8E7E', '#DCA694'], 43, ppm, .012, '#A67C78', .016, .07)
    img = np.where((g.lab > 0)[..., None], b, img)
    petals(img, lambda s: 7)
    out[:, x0:x0 + px] = img

    # 小巷半幅 1.5 m：两侧卵石边、中间混凝土板
    x0, px, wm = col('lane')
    g = Grid(S, px, ppm)
    for i in range(12):
        g.rect(.26, 1.6, i * 1.2, i * 1.2 + 1.2)
    a = stones(g.lab, g.d, ['#DDD8DE', '#D6D0D9', '#E4DFE2'], 51, ppm, .022, '#A8B08F', .03, .05, .02, .028)
    vl, vd = voronoi(S, px, ppm, .12, 52)
    b = stones(vl, vd, ['#C9C2C6', '#BDB6BF', '#D5CDCC', '#C4B9BC'], 53, ppm, .02, '#93A07E', .02, .09, .03, .02)
    img = np.where((g.lab > 0)[..., None], a, b)
    petals(img, lambda s: 9 * math.exp(-s / .5) + 2)
    out[:, x0:x0 + px] = img

    # 渠东步道 3 m：不规则石板
    x0, px, wm = col('bank')
    p2 = px / wm
    vl, vd = voronoi(S, px, ppm, .47, 61, 3)
    img = stones(vl, vd, ['#E9E0D8', '#E0D6D2', '#F0E8DE', '#DAD2D8', '#EADAD4'], 62, ppm, .035, '#B9BFA0', .03, .06, .025, .026)
    img *= 1 + .025 * blotch(S, px, 120, 63)[..., None]
    petals(img, lambda s: 46)
    out[:, x0:x0 + px] = img

    # 花土、沙
    x0, px, wm = col('soil')
    img = np.tile(hf('#8A6858'), (S, px, 1)) * (1 + .10 * blotch(S, px, 7, 71)[..., None] + .08 * blotch(S, px, 22, 72)[..., None])
    petals(img, lambda s: 14)
    out[:, x0:x0 + px] = img
    x0, px, wm = col('sand')
    X, Y = xy(px)
    img = np.tile(hf('#F3E1B8'), (S, px, 1)) * (1 + .035 * blotch(S, px, (9, 34), 81)[..., None] + .02 * blotch(S, px, 30, 82)[..., None])
    out[:, x0:x0 + px] = img
    return out


def grass():
    S = GRASS_SIZE
    ppm = S / GRASS_M
    rng = np.random.default_rng(301)
    t = blotch(S, S, 90, 1, 3, .5)[..., None]
    u = blotch(S, S, 30, 2, 4, .5)[..., None]
    img = hf('#B2D590') * (1 + .026 * t + .020 * u)
    img = img + np.array([.022, .008, -.016], np.float32) * blotch(S, S, 160, 3, 3, .5)[..., None]
    k = 3
    big = Image.new('RGBA', (S * k, S * k), (0, 0, 0, 0))
    dr = ImageDraw.Draw(big)
    dn = noise(S, S, 40, 5)
    for i in range(5200):                                    # 一撮撮草叶，成组才有笔触感
        x, y = rng.uniform(0, S, 2)
        if rng.random() > dn[int(y), int(x)] * 1.15:
            continue
        lite = rng.random() < .55
        col = pc('#C9E6A6' if lite else '#93C377') + (int(rng.uniform(110, 200)),)
        for b in range(int(rng.integers(3, 6))):
            a = rng.uniform(-.55, .55)
            L = rng.uniform(5, 10)
            bx = x + rng.uniform(-3, 3)
            for ox in ((-S, 0, S) if (x < 14 or x > S - 14) else (0,)):
                for oy in ((-S, 0, S) if (y < 14 or y > S - 14) else (0,)):
                    p = [(bx - .8 + ox, y + oy), (bx + .8 + ox, y + oy), (bx + math.sin(a) * L + ox, y - math.cos(a) * L + oy)]
                    dr.polygon([(q[0] * k, q[1] * k) for q in p], fill=col)
    a = np.asarray(big.resize((S, S), Image.BOX), np.float32) / 255
    # BOX 缩小后的颜色已按 alpha 加权平均，直接混合
    rgbv = np.where(a[..., 3:] > 0, a[..., :3], 0)
    img = img * (1 - a[..., 3:]) + rgbv * a[..., 3:]
    stamp(img, rng.uniform(0, S, (520, 2)), petal_sprites(2.3, 12), rng, .08, True)
    return img


# ------------------------------------------------------------------ 墙、瓦
def plaster(h, w, c, seed, wash=.035):
    y = np.linspace(1, 0, h)[:, None, None]                  # 1 在上
    img = np.tile(hf(c), (h, w, 1))
    img = img * (1 + wash * blotch(h, w, (14, 60), seed)[..., None] + wash * .7 * blotch(h, w, (30, 22), seed + 1)[..., None])
    warm = np.array([.985, .955, .955], np.float32)
    img = img * (1 - (1 - warm) * ss(.24, 0, y))             # 墙脚稍沉
    img = img * (1 - np.array([.05, .06, .02], np.float32) * ss(.9, 1., y))
    return img


def wall():
    W = WALL_SIZE
    out = np.zeros((W, W, 3), np.float32)
    rng = np.random.default_rng(401)

    def put(name, img):
        y, px, hm, wm = WALL_ROWS[name]
        out[y:y + px] = img

    for i, (n, c) in enumerate([('cream', '#F8EEDC'), ('whitep', '#F8F5F1'), ('bluep', '#DFE8F2'), ('pinkp', '#F8E0DA'), ('yellowp', '#FBEBC4')]):
        put(n, plaster(WALL_ROWS[n][1], W, c, 500 + i * 7))
    # 横向雨淋板
    y, px, hm, wm = WALL_ROWS['siding']
    ppm = px / hm
    img = plaster(px, W, '#EAF0F4', 560, .025)
    v = np.mod((px - np.arange(px) - .5) / ppm, .2) / .2
    img = img * (1 - .16 * ss(.12, 0., v) + .02 * ss(.75, 1., v))[:, None, None]
    put('siding', img)
    # 砖
    y, px, hm, wm = WALL_ROWS['brick']
    g = Grid(px, W, px / hm)
    g.bond(0, W / (px / hm), 0, hm, W / (px / hm) / 64, hm / 12)
    put('brick', stones(g.lab, g.d, ['#D98A70', '#CF7B62', '#E09B80', '#C66F5A', '#D8866F'], 571, px / hm, .016, '#E6CDBE', .018, .05, .03, .02))
    # 水渠石墙：底部 0.62 m 以下带青苔，水线在 0.45 m
    y, px, hm, wm = WALL_ROWS['canal']
    ppm = px / hm
    g = Grid(px, W, ppm)
    e = [0, .30, .62, .92, 1.24, 1.48, hm]
    Wm = W / ppm
    for a, b in zip(e[:-1], e[1:]):
        n = int(round(Wm / rng.uniform(.62, .8)))
        cuts = np.cumsum(rng.uniform(.7, 1.3, n))
        cuts = np.concatenate([[0], cuts / cuts[-1] * Wm])
        for p, q in zip(cuts[:-1], cuts[1:]):
            g.rect(p, q, a, b)
    img = stones(g.lab, g.d, ['#D9D0CA', '#CEC5C4', '#E2DAD2', '#C6BEC4', '#D6C9C2'], 581, ppm, .022, '#998F9A', .035, .10, .03, .035)
    t = ((px - np.arange(px) - .5) / ppm)[:, None]
    wob = (noise(px, W, (30, 22), 583) - .5) * .22
    mossy = ss(.98, .5, t + wob)[..., None] * .62
    img = img * (1 - mossy) + img * np.array([.72, .92, .70], np.float32) * mossy * 1.02
    img = img * (1 - .30 * ss(.60, .50, t + wob * .2)[..., None])
    put('canal', img)
    # 墙基、压顶
    for n, cols, seed, ln in (('plinth', ['#C9C1C8', '#C0B8C2', '#D2CAcc'.upper(), '#BDB4C0'], 591, .7), ('trim', ['#EBE4DD', '#E4DCD7', '#F1EBE4', '#DFD8DA'], 595, 1.0)):
        y, px, hm, wm = WALL_ROWS[n]
        ppm = px / hm
        g = Grid(px, W, ppm)
        Wm = W / ppm
        k = int(round(Wm / ln))
        if n == 'plinth':
            for r in range(2):
                for i in range(k):
                    g.rect(i * Wm / k - (Wm / k / 2 if r else 0), (i + 1) * Wm / k - (Wm / k / 2 if r else 0), r * hm / 2, (r + 1) * hm / 2)
                if r:
                    g.rect(Wm - Wm / k / 2, Wm + .5, r * hm / 2, (r + 1) * hm / 2)
        else:
            for i in range(k):
                g.rect(i * Wm / k, (i + 1) * Wm / k, -.2, hm + .2)
        put(n, stones(g.lab, g.d, cols, seed, ppm, .014, '#9A90A2', .025, .07, .018, .028))
    # 木镶板（竖板，咖啡馆深绿在颜色里乘不出来，所以直接画绿）
    y, px, hm, wm = WALL_ROWS['panel']
    ppm = px / hm
    X = (np.arange(W) + .5) / ppm
    u = np.mod(X, .1176) / .1176
    img = np.tile(hf('cafe'), (px, W, 1)) * (1 + .05 * blotch(px, W, (26, 3), 601)[..., None])
    img *= (1 - .26 * ss(.10, 0, u) + .10 * ss(.10, .2, u) * ss(.42, .2, u))[None, :, None]
    put('panel', img)
    # 木地板、木条
    for n, seed, cols, rows in (('deck', 611, ['#DDB98F', '#D3AC82', '#E5C49C', '#CDA27B'], 7), ('plank', 621, ['#B98864', '#AE7D5C', '#C2926D'], 4)):
        y, px, hm, wm = WALL_ROWS[n]
        ppm = px / hm
        g = Grid(px, W, ppm)
        Wm = W / ppm
        for r in range(rows):
            k = 7
            o = rng.uniform(0, Wm / k)
            for i in range(-1, k + 1):
                g.rect(o + i * Wm / k, o + (i + 1) * Wm / k, r * hm / rows, (r + 1) * hm / rows)
        img = stones(g.lab, g.d, cols, seed, ppm, .012, '#80594A', .012, .06, .03, .0)
        img *= 1 + .05 * blotch(px, W, (1.6, 40), seed + 3)[..., None]
        put(n, img)
    # 小方瓷砖
    y, px, hm, wm = WALL_ROWS['tile']
    ppm = px / hm
    g = Grid(px, W, ppm)
    k = int(round(W / ppm / .16))
    for r in range(10):
        for i in range(k):
            g.rect(i * W / ppm / k, (i + 1) * W / ppm / k, r * hm / 10, (r + 1) * hm / 10)
    put('tile', stones(g.lab, g.d, ['#F3E9DA', '#EFE3D3', '#F8F0E3', '#E9DED4', '#EFE6DF'], 631, ppm, .014, '#CFC2BD', .016, .06, .016, .01))
    return out


def roof():
    S = ROOF_SIZE
    out = np.zeros((S, S, 3), np.float32)
    ppx, ch, tw = S / 8., 64, 32
    fams = {'navy': (['#4A5E8C', '#435582', '#536897', '#3F507B'], 'flat'), 'red': (['#C97365', '#BE675A', '#D38274', '#B45D52'], 'barrel'),
            'green': (['#8FA89C', '#869F95', '#9BB3A6', '#7E988F'], 'round'), 'teal': (['#4E6472', '#475B69', '#58707E', '#41535F'], 'round')}
    for f, (name, (cols, shape)) in enumerate(fams.items()):
        y0 = ROOF_ROW[name][0]
        rng = np.random.default_rng(700 + f)
        pal = np.stack([hf(c) for c in cols])
        for r in range(ROOF_ROWS):
            off = 0 if (r % 2 == 0 or shape == 'barrel') else tw // 2
            img = np.zeros((ch, S, 3), np.float32)
            v = (np.arange(ch) + .5) / ch                    # 0 在上沿（被压住），1 在下沿
            for i in range(S // tw):
                c = pal[rng.integers(4)] * (1 + rng.normal(0, .025))
                u = (np.arange(tw) + .5) / tw * 2 - 1
                k = np.ones((ch, tw), np.float32)
                k *= (1 - .20 * ss(.22, 0., v))[:, None]      # 上一层瓦压下的影
                k *= (1 + .10 * ss(.80, .97, v))[:, None]     # 下沿亮边
                if shape == 'flat':
                    k *= 1 - .22 * ss(.90, 1., np.abs(u))[None, :]
                elif shape == 'barrel':
                    k *= (1 + .10 * np.cos((u + .25) * 2.6) - .20 * ss(.72, 1., np.abs(u)))[None, :]
                else:
                    k *= 1 - .20 * ss(.90, 1., np.abs(u))[None, :]
                    edge = 1 - .30 * np.abs(u) ** 2.6         # 圆瓦口
                    low = v[:, None] > edge[None, :]
                    k = np.where(low, .74, k)
                    near = (v[:, None] <= edge[None, :]) & (v[:, None] > edge[None, :] - .08)
                    k = np.where(near, k * 1.07, k)
                cc = (np.arange(tw) + i * tw + off) % S
                img[:, cc] = c * k[..., None]
            out[y0 + r * ch:y0 + (r + 1) * ch] = img
        out[y0:y0 + 256] *= 1 + .03 * blotch(256, S, 40, 710 + f)[..., None]
    return out


def paintpng():
    S = PAINT_N * PAINT_CELL
    out = np.ones((S, S, 3), np.float32)
    for n, i in PAINT_INDEX.items():
        r, c = divmod(i, PAINT_N)
        base = hf(n)
        t = np.linspace(1, 0, PAINT_CELL)[:, None]           # 1 在上
        lo = base * np.array([.86, .84, .93], np.float32)     # 往下偏冷偏紫
        hi = np.clip(base * 1.03 + .012, 0, 1)
        col = np.where(t > .5, base + (hi - base) * ((t - .5) * 2), lo + (base - lo) * np.sqrt(np.clip(t * 2, 0, 1)))
        out[r * PAINT_CELL:(r + 1) * PAINT_CELL, c * PAINT_CELL:(c + 1) * PAINT_CELL] = col[:, None]
    return out


# ------------------------------------------------------------------ 窗
def windows():
    S, c, k = WINDOW_SIZE, 256, 2
    big = Image.new('RGB', (S * k, S * k))
    dr = ImageDraw.Draw(big, 'RGBA')
    rnd = random.Random(808)
    for i in range(16):
        x0, y0 = (i % 4) * c * k, (i // 4) * c * k
        n = c * k
        top, bot = ('#BFDDF2', '#6F92C0') if i % 3 else ('#CFE4F2', '#7D9BC6')
        for y in range(n):
            dr.line([x0, y0 + y, x0 + n, y0 + y], fill=mixc(top, bot, (y / n) ** .8))
        cur = [('#FFF7EA', '#E9DAD6'), ('#F9DDE3', '#E3B9C8'), ('#E1ECF8', '#BFD0E8'), ('#FBEFC9', '#E6CFA2'), ('#DDEFE2', '#B5D3C2')][i % 5]
        kind = i % 8

        def drape(a, b, y1=1.0, folds=5):
            for f in range(folds):
                p, q = a + (b - a) * f / folds, a + (b - a) * (f + 1) / folds
                m = p + (q - p) * .55
                dr.polygon([(x0 + p * n, y0), (x0 + m * n, y0), (x0 + m * n, y0 + y1 * n), (x0 + p * n, y0 + (y1 + .012) * n)], fill=hx(cur[0]) + (244,))
                dr.polygon([(x0 + m * n, y0), (x0 + q * n, y0), (x0 + q * n, y0 + (y1 - .01) * n), (x0 + m * n, y0 + y1 * n)], fill=hx(cur[1]) + (240,))
        if kind in (0, 4):                                   # 两边拉开的窗帘
            drape(0, .26)
            drape(.74, 1)
        elif kind == 1:                                      # 半掩
            drape(0, .5, folds=8)
        elif kind == 2:                                      # 卷帘
            dr.rectangle([x0, y0, x0 + n, y0 + n * .42], fill=hx(cur[0]) + (245,))
            for f in range(6):
                dr.line([x0, y0 + n * .07 * f, x0 + n, y0 + n * .07 * f], fill=hx(cur[1]) + (255,), width=3)
            dr.rectangle([x0, y0 + n * .40, x0 + n, y0 + n * .42], fill=hx(cur[1]) + (255,))
        elif kind == 3:                                      # 半截帘
            for f in range(9):
                p = f / 9
                dr.rectangle([x0 + p * n, y0 + n * .55, x0 + (p + .06) * n, y0 + n], fill=hx(cur[0]) + (245,))
                dr.rectangle([x0 + (p + .06) * n, y0 + n * .55, x0 + (p + .111) * n, y0 + n], fill=hx(cur[1]) + (245,))
        elif kind == 5:                                      # 书架和台灯
            dr.rectangle([x0 + n * .55, y0 + n * .2, x0 + n, y0 + n], fill=pc('#7C6C8E') + (210,))
            for s in range(3):
                bx = x0 + n * .58
                while bx < x0 + n * .97:
                    bw = rnd.uniform(.02, .045) * n
                    hh = rnd.uniform(.13, .19) * n
                    by = y0 + n * (.44 + s * .25)
                    dr.rectangle([bx, by - hh, bx + bw, by], fill=pc(rnd.choice(['#E3A1A9', '#EFD9A0', '#A9C7E4', '#BBD9C2', '#F3EAE0', '#C6A7D8'])) + (235,))
                    bx += bw + 2
            drape(0, .2, folds=4)
        elif kind == 6:                                      # 窗台一排绿植
            drape(0, .15, folds=3)
            drape(.85, 1, folds=3)
            for p in range(4):
                px, py = x0 + n * (.24 + p * .17), y0 + n * .97
                dr.rectangle([px - .05 * n, py - .11 * n, px + .05 * n, py], fill=pc(['#E7A08B', '#F6EFE4', '#9CC8EE', '#F4C868'][p]) + (255,))
                for l in range(9):
                    a = rnd.uniform(-1.3, 1.3)
                    L = rnd.uniform(.09, .18) * n
                    qx, qy = px + math.sin(a) * L, py - .11 * n - math.cos(a) * L
                    dr.ellipse([qx - .03 * n, qy - .035 * n, qx + .03 * n, qy + .035 * n], fill=pc(rnd.choice(['#8CC47B', '#6DAE72', '#A9D988'])) + (255,))
        else:                                                # 一只猫蹲在窗台
            drape(.7, 1, folds=5)
            cx, cy = x0 + n * .36, y0 + n
            f = pc('#F3B36F') + (255,)
            dr.ellipse([cx - .13 * n, cy - .3 * n, cx + .13 * n, cy + .1 * n], fill=f)
            dr.ellipse([cx - .095 * n, cy - .44 * n, cx + .095 * n, cy - .26 * n], fill=f)
            for s in (-1, 1):
                dr.polygon([(cx + s * .09 * n, cy - .36 * n), (cx + s * .085 * n, cy - .5 * n), (cx + s * .015 * n, cy - .42 * n)], fill=f)
                dr.ellipse([cx + s * .045 * n - 5, cy - .365 * n - 7, cx + s * .045 * n + 5, cy - .365 * n + 7], fill=pc('ink') + (255,))
        for a, wd in ((.12, .10), (.27, .035), (.62, .06)):  # 玻璃反光
            dr.polygon([(x0 + a * n, y0 + n * .62), (x0 + (a + wd) * n, y0 + n * .62), (x0 + (a + wd + .3) * n, y0), (x0 + (a + .3) * n, y0)], fill=(255, 255, 255, 46))
    return np.asarray(big.resize((S, S), Image.LANCZOS), np.float32) / 255


def lamps():
    S, k = LAMP_SIZE, 3
    big = Image.new('RGB', (S * k, S * k), pc('#FFE9BC'))
    dr = ImageDraw.Draw(big, 'RGBA')

    def lantern(name, lo, mid, rib, mark):
        x, y, w, h = [v * k for v in LAMP[name]]
        for i in range(h):
            t = abs(i / h - .45) / .55
            dr.line([x, y + i, x + w, y + i], fill=mixc(mid, lo, min(1, t) ** 1.7))
        for i in range(9):
            yy = y + h * (i + .5) / 9
            dr.line([x, yy, x + w, yy], fill=pc(rib) + (150,), width=3 * k // 2)
        for j in range(2):
            cx, cy = x + w * (.25 + .5 * j), y + h * .5
            draw_blossom(dr, cx, cy, h * .22, .0, pc(mark) + (255,), '#FFF0D0')
    lantern('paper', '#F8C98A', '#FFF6DA', '#D9A25E', '#E88BA2')
    lantern('pinkl', '#F1A3B5', '#FFE6E6', '#D0788F', '#FFFFFF')
    for name, a, b in (('bulb', '#FFFBEA', '#FFDF9A'), ('cool', '#FFFFFF', '#CFE4FF'), ('shade', '#FFF3D0', '#F6C77E'), ('glass', '#FFF9E3', '#FFE3A6')):
        x, y, w, h = [v * k for v in LAMP[name]]
        for i in range(h):
            dr.line([x, y + i, x + w, y + i], fill=mixc(a, b, i / h))
    return np.asarray(big.resize((S, S), Image.LANCZOS), np.float32) / 255


def water():
    S = WATER_SIZE
    img = np.tile(np.ones(3, np.float32), (S, S, 1))
    a = noise(S, S, 34, 901)
    b = noise(S, S, 15, 902)
    line = ss(.05, .0, np.abs(a - .5)) * .9 + ss(.04, .0, np.abs(b - .52)) * .35
    img *= (.90 + .05 * blotch(S, S, 60, 903, 3, .3))[..., None]
    img = img + line[..., None] * np.array([.12, .12, .10], np.float32)
    return np.clip(img, 0, 1)


def thrifty(a, name):
    """落盘前把颜色并到少数几档，肉眼看不出，PNG 能小三成。路面花纹密，档位粗一点"""
    k = dict(avenue=4, pave=4, grass=4, wall=3, roof=3, leaf=3).get(name, 2)
    b = a.copy()
    c = np.clip((a[..., :3].astype(np.int32) + k // 2) // k * k, 0, 255).astype(np.uint8)
    b[..., :3] = c
    if a.shape[2] == 4:
        b[a[..., 3] == 0] = 0 if name != 'leaf' else b[a[..., 3] == 0]
    return b
