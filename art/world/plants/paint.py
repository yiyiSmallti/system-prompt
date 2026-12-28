"""手绘感贴图：两张 2048 花叶图集和一张树皮条带图。

全部用 numpy 解析式一瓣一叶画出来（3 倍超采样再缩小），不用照片、不用噪点，随机种子固定。
单独运行：python paint.py <输出目录>。格子之间互不依赖，按格子开多进程。
"""
import os
for _k in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS'):
    os.environ.setdefault(_k, '1')
import sys, zlib
import numpy as np
from pathlib import Path
from PIL import Image, ImageDraw
from scipy import ndimage as ndi

SS = 3
ATLAS = 2048
TAU = 2 * np.pi

# 名字: (图集, x, y, 宽, 高)，像素，y 从上往下
CELLS = {
    # ---- 图集 a：花 ----
    'sk_f1': ('a', 0, 0, 256, 256), 'sk_f2': ('a', 256, 0, 256, 256), 'sk_f3': ('a', 0, 256, 256, 256), 'mp_f': ('a', 256, 256, 256, 256),
    'sk_a1': ('a', 512, 0, 256, 256), 'sk_a2': ('a', 768, 0, 256, 256), 'sk_a3': ('a', 512, 256, 256, 256), 'sk_a4': ('a', 768, 256, 256, 256),
    'sk_a5': ('a', 1024, 0, 256, 256), 'sk_a6': ('a', 1280, 0, 256, 256), 'sk_b1': ('a', 1024, 256, 256, 256), 'sk_b2': ('a', 1280, 256, 256, 256),
    'sk_b3': ('a', 0, 512, 256, 256), 'sk_b4': ('a', 256, 512, 256, 256), 'sk_c1': ('a', 0, 768, 256, 256), 'sk_c2': ('a', 256, 768, 256, 256),
    'sk_c3': ('a', 1536, 512, 256, 256), 'sk_c4': ('a', 1792, 512, 256, 256),
    'sk_s1': ('a', 1024, 512, 256, 512), 'sk_s2': ('a', 1280, 512, 256, 512),
    'ga_f1': ('a', 1536, 0, 256, 256), 'ga_f2': ('a', 1792, 0, 256, 256), 'gb_f1': ('a', 1536, 256, 256, 256), 'gb_f2': ('a', 1792, 256, 256, 256),
    'gk_f': ('a', 512, 512, 256, 256), 'pn_f': ('a', 512, 768, 256, 256), 'wl_f': ('a', 768, 512, 256, 512), 'bm_f': ('a', 1216, 1708, 192, 256),
    'az_1': ('a', 1536, 768, 256, 256), 'az_2': ('a', 1792, 768, 256, 256),
    'mp_1': ('a', 0, 1024, 512, 512), 'mp_2': ('a', 512, 1024, 512, 512),
    'ws_1': ('a', 1024, 1024, 256, 512), 'ws_2': ('a', 1280, 1024, 256, 512),
    'ws_l': ('a', 1536, 1024, 512, 256), 'tl_1': ('a', 1536, 1280, 256, 256),
    'gr_1': ('a', 1792, 1280, 256, 256),
    'fb_1': ('a', 0, 1536, 512, 512),
    'tu_1': ('a', 512, 1536, 192, 256), 'tu_2': ('a', 704, 1536, 192, 256), 'tu_3': ('a', 896, 1536, 192, 256),
    'lo_1': ('a', 512, 1792, 192, 256), 'lo_2': ('a', 704, 1792, 192, 256), 'lo_c': ('a', 896, 1792, 192, 192),
    'da_1': ('a', 1088, 1536, 160, 160), 'nm_1': ('a', 1248, 1536, 160, 160), 'bl_a': ('a', 1408, 1536, 64, 512),
    'fr_a': ('a', 1088, 1708, 128, 256),
    'fb_2': ('a', 1536, 1536, 512, 512),
    # ---- 图集 b：叶 ----
    'ga_1': ('b', 0, 0, 512, 512), 'ga_2': ('b', 512, 0, 512, 512), 'ga_d': ('b', 1024, 0, 512, 512),
    'gb_1': ('b', 1536, 0, 512, 512), 'gb_2': ('b', 0, 512, 512, 512),
    'gk_1': ('b', 512, 512, 512, 512), 'gk_2': ('b', 1024, 512, 512, 512), 'pn_1': ('b', 1536, 512, 512, 512),
    'pn_2': ('b', 0, 1024, 512, 512), 'bm_1': ('b', 512, 1024, 512, 512), 'bu_1': ('b', 1024, 1024, 512, 512),
    'wl_1': ('b', 1536, 1024, 128, 1024), 'wl_2': ('b', 1664, 1024, 128, 1024),
    'wl_3': ('b', 1792, 1024, 128, 1024), 'wl_4': ('b', 1920, 1024, 128, 1024),
    'iv_1': ('b', 0, 1536, 512, 512), 'lp_1': ('b', 512, 1536, 512, 512),
    'ol_1': ('b', 1024, 1536, 256, 256), 'mo_1': ('b', 1280, 1536, 256, 256),
    'gs_1': ('b', 1024, 1792, 64, 256), 'gs_2': ('b', 1088, 1792, 64, 256), 'iv_2': ('b', 1152, 1792, 256, 256),
    'iv_s': ('b', 1408, 1792, 128, 256),
}

# 树皮条带：(y, 高)，U 沿枝、V 绕一圈，两个方向都无缝；上下各留 8 像素护边
BARK_W, BARK_H, BARK_PAD = 2048, 2048, 12
BARK = {'sakura': (0, 512), 'brown': (512, 512), 'pine': (1024, 512), 'bamboo': (1536, 256), 'misc': (1792, 256)}
MISC = ['terracotta', 'white', 'blue', 'soil', 'wood', 'rope', 'green', 'grey']   # misc 条带里每块 256 像素


# ------------------------------------------------------------------ 基础
def hexc(s):
    return np.array([int(s[i:i + 2], 16) for i in (1, 3, 5)], np.float32) / 255


def lerp(a, b, t):
    return a + (b - a) * t


def sstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def ramp(stops, t):
    """stops: 颜色列表，t∈[0,1] 均匀插值。"""
    t = float(np.clip(t, 0, 1)) * (len(stops) - 1)
    i = min(int(t), len(stops) - 2)
    return lerp(stops[i], stops[i + 1], t - i)


def seed_of(name):
    return zlib.crc32(name.encode())


class Canvas:
    """预乘 alpha 的画布，坐标一律用成品像素，内部乘 SS。"""

    def __init__(s, w, h):
        s.w, s.h = w * SS, h * SS
        s.rgb = np.zeros((s.h, s.w, 3), np.float32)
        s.a = np.zeros((s.h, s.w), np.float32)

    def _win(s, shape, x, y):
        h, w = shape[:2]
        x0, y0 = int(round(x * SS)) - w // 2, int(round(y * SS)) - h // 2
        cx0, cy0, cx1, cy1 = max(0, x0), max(0, y0), min(s.w, x0 + w), min(s.h, y0 + h)
        if cx0 >= cx1 or cy0 >= cy1:
            return None
        return slice(cy0, cy1), slice(cx0, cx1), slice(cy0 - y0, cy1 - y0), slice(cx0 - x0, cx1 - x0)

    def over(s, rgb, a, x, y):
        w = s._win(a.shape, x, y)
        if w is None:
            return
        A = a[w[2], w[3]]
        s.rgb[w[0], w[1]] = rgb[w[2], w[3]] * A[..., None] + s.rgb[w[0], w[1]] * (1 - A[..., None])
        s.a[w[0], w[1]] = A + s.a[w[0], w[1]] * (1 - A)

    def shade(s, m, x, y, tint):
        """把已经画上的颜色按遮罩乘暗（画在下层上的投影）。"""
        w = s._win(m.shape, x, y)
        if w is None:
            return
        s.rgb[w[0], w[1]] *= 1 - m[w[2], w[3]][..., None] * (1 - tint)

    def blob_shadow(s, x, y, r, tint, k, soft=.45):
        m = int(r * SS * (1 + soft)) + 2
        yy, xx = np.mgrid[-m:m + 1, -m:m + 1].astype(np.float32)
        d = np.sqrt(xx * xx + yy * yy) / (r * SS)
        s.shade((1 - sstep(1 - soft, 1 + soft * .6, d)) * k, x, y, tint)

    def stroke(s, pts, w0, w1, col, hi=None):
        """粗细渐变的线（细枝、花梗、茎），pts 为成品像素。hi 给出迎光一侧的亮色。"""
        pts = np.asarray(pts, float) * SS
        n = len(pts)
        ws = np.linspace(w0, w1, n) * SS / 2
        lo = np.floor(pts.min(0) - ws.max() - 3).astype(int)
        hi_ = np.ceil(pts.max(0) + ws.max() + 3).astype(int)
        size = hi_ - lo
        if size.min() <= 0:
            return
        for k, (c, off, sc) in enumerate([(col, 0, 1.), (hi, -.28, .42)] if hi is not None else [(col, 0, 1.)]):
            im = Image.new('L', (int(size[0]), int(size[1])), 0)
            dr = ImageDraw.Draw(im)
            for i in range(n):
                x, y = pts[i] - lo
                r = ws[i] * sc
                x += off * ws[i]; y += off * ws[i]
                dr.ellipse((x - r, y - r, x + r, y + r), fill=255)
                if i:
                    x2, y2 = pts[i - 1] - lo
                    r2 = ws[i - 1] * sc
                    x2 += off * ws[i - 1]; y2 += off * ws[i - 1]
                    d = np.array([x - x2, y - y2]); L = np.hypot(*d)
                    if L > 1e-3:
                        nx, ny = -d[1] / L, d[0] / L
                        dr.polygon([(x2 + nx * r2, y2 + ny * r2), (x + nx * r, y + ny * r),
                                    (x - nx * r, y - ny * r), (x2 - nx * r2, y2 - ny * r2)], fill=255)
            a = np.asarray(im, np.float32) / 255
            rgb = np.broadcast_to(c, a.shape + (3,))
            s.over(rgb, a, (lo[0] + size[0] // 2) / SS, (lo[1] + size[1] // 2) / SS)

    def done(s):
        h, w = s.h // SS, s.w // SS
        a = s.a.reshape(h, SS, w, SS).mean((1, 3))
        c = s.rgb.reshape(h, SS, w, SS, 3).mean((1, 3))
        return np.dstack([c / np.maximum(a, 1e-4)[..., None], a])


def curve(p0, p1, bend, n=10):
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
    t = np.linspace(0, 1, n)[:, None]
    d = p1 - p0
    return p0 + d * t + np.array([-d[1], d[0]]) * (bend * 4 * t * (1 - t))


# ------------------------------------------------------------------ 花瓣和叶片
def plane_grid(R, tilt, az, cup, grow=1.2):
    """倾斜的花：屏幕像素反解回花盘平面坐标。花盘呈碗状，倾斜后近侧花瓣短、远侧长。"""
    m = int(R * grow) + 3
    yy, xx = np.mgrid[-m:m + 1, -m:m + 1].astype(np.float32)
    ca, sa = np.cos(az), np.sin(az)
    u, q = xx * ca + yy * sa, -xx * sa + yy * ca
    ct, st = np.cos(tilt), np.sin(tilt)
    p = u / ct
    if st > .02:
        k = min(cup, .42 / max(np.tan(tilt), .3))
        for _ in range(7):
            p = .5 * p + .5 * (u - k * (p * p + q * q) / R * st) / ct
    return p, q, u, q, ct


def flower(rng, R, tilt, az, pal, npet=5, W=.66, notch=.13, cup=.32, star=.15, stamens=11, lw=1.5, pw=.62, pe=3.4,
           roll=None, veins=.0):
    """一朵正开的花。pal: tip/base/line/star/dot 五色。返回 rgb、alpha。"""
    R = R * SS
    p, q, _, _, ct = plane_grid(R, tilt, az, cup)
    rgb = np.zeros(p.shape + (3,), np.float32)
    a = np.zeros(p.shape, np.float32)
    roll = rng.uniform(0, TAU) if roll is None else roll
    sh_tint = pal.get('sh', np.array([.93, .70, .80], np.float32))
    for k in np.roll(np.arange(npet), rng.integers(npet)):
        ph = roll + TAU * k / npet + rng.normal(0, .05)
        L = R * (1 + rng.uniform(-.07, .03))
        x = (p * np.cos(ph) + q * np.sin(ph)) / L
        y = (-p * np.sin(ph) + q * np.cos(ph)) / L
        xc = np.clip(x, 1e-3, 1)
        w = W * xc ** pw * np.sqrt(np.clip(1 - xc ** pe, 0, 1))
        d = w - np.abs(y)
        if notch:
            d = np.minimum(d, 1 - notch * np.clip(1 - np.abs(y) / .13, 0, 1) - x)
        d = np.where(x <= 0, -1., d) * L * (.55 + .45 * ct)
        al = np.clip(d / 1.3 + .5, 0, 1)
        sh = np.clip(d / (3.4 * SS) + 1, 0, 1) * .42 * a
        rgb *= 1 - sh[..., None] * (1 - sh_tint)
        t = sstep(.04, .66, x)[..., None]
        c = pal['base'] + (pal['tip'] - pal['base']) * t
        # 花瓣一半亮一半略深，像折面
        c = c + (pal['base'] - c) * (sstep(-.03, .03, y) * .26 * sstep(.1, .5, x))[..., None]
        if veins:
            for j in (-1, 0, 1):
                v = np.exp(-((y - j * .17 * np.sin(np.clip(x, 0, 1) * 2.6)) / .018) ** 2) * sstep(.1, .3, x) * (1 - sstep(.7, .92, x))
                c = c + (pal['line'] - c) * (v * veins)[..., None]
        e = (1 - np.clip(d / (lw * SS), 0, 1)) * .62
        c = c + (pal['line'] - c) * e[..., None]
        rgb = c * al[..., None] + rgb * (1 - al[..., None])
        a = al + a * (1 - al)
    r = np.sqrt(p * p + q * q) / R
    if star:
        th = np.arctan2(q, p) - roll
        s_ = np.clip((star * (1 + .5 * np.cos(npet * (th + np.pi / npet))) - r) * R / 1.3 + .5, 0, 1)
        rgb = rgb + (pal['star'] - rgb) * s_[..., None]
    if stamens:
        m = p.shape[0] // 2
        k = int(R * .56)
        sl = slice(m - k, m + k + 1)
        ps, qs = p[sl, sl], q[sl, sl]
        sub, off = rgb[sl, sl], rng.uniform(0, TAU)
        for j in range(stamens):
            ang = off + TAU * j / stamens + rng.normal(0, .12)
            rl = rng.uniform(.27, .43) * R
            ex, ey = np.cos(ang), np.sin(ang)
            along = np.clip(ps * ex + qs * ey, 0, rl)
            dl = np.hypot(ps - along * ex, qs - along * ey)
            sub += (pal['star'] - sub) * (np.clip(.45 * SS - dl + .5, 0, 1) * .5)[..., None]
            dd = np.hypot(ps - rl * ex, qs - rl * ey)
            sub += (pal['dot'] - sub) * np.clip(.045 * R + .25 * SS - dd + .5, 0, 1)[..., None]
        rgb[sl, sl] = sub
    return rgb, a


def leaf(rng, L, W, ang, pal, a_=.6, b_=.8, bend=0., lw=1.3, rib=.022, veins=.35, serr=0., fold=.55):
    """一片叶：根在 (0,0) 朝 ang 伸出。返回 rgb、alpha 和补丁中心相对叶根的偏移（成品像素）。
    pal: lit/dark/line/rib，两半明暗不同，中脉亮。"""
    Ls = L * SS
    m = int(Ls * .5 + W * Ls * .8 + abs(bend) * Ls * .6) + 4
    yy, xx = np.mgrid[-m:m + 1, -m:m + 1].astype(np.float32)
    ca, sa = np.cos(ang), np.sin(ang)
    x = (xx * ca + yy * sa) / Ls + .5
    y = (-xx * sa + yy * ca) / Ls - bend * (x * x - x * .25)
    xc = np.clip(x, 1e-4, 1)
    nrm = 1 / ((a_ / (a_ + b_)) ** a_ * (b_ / (a_ + b_)) ** b_)
    w = W * nrm * xc ** a_ * np.clip(1 - xc, 0, 1) ** b_
    if serr:
        w = w * (1 + serr * (np.abs((xc * 9) % 1 - .5) * 2 - .5))
    d = np.where((x <= 0) | (x >= 1), -1., w - np.abs(y)) * Ls
    al = np.clip(d / 1.3 + .5, 0, 1)
    up = 1. if rng.random() < .5 else -1.
    c = pal['lit'] + (pal['dark'] - pal['lit']) * (sstep(-.012, .012, y * up) * fold)[..., None]
    c = c + (pal['dark'] - c) * (.35 * (1 - sstep(0, .45, x)))[..., None]
    if veins:
        v = np.abs(((x - np.abs(y) * 1.1) * 6.5) % 1 - .5)
        v = np.clip(1 - v / .11, 0, 1) * sstep(.12, .2, x) * (1 - sstep(.78, .9, x))
        c = c + (pal['rib'] - c) * (v * veins * .5)[..., None]
    if rib:
        c = c + (pal['rib'] - c) * (np.clip((rib * (1.1 - x) - np.abs(y)) * Ls + .5, 0, 1) * .8)[..., None]
    e = (1 - np.clip(d / (lw * SS), 0, 1)) * .6
    c = c + (pal['line'] - c) * e[..., None]
    return c, al, (np.cos(ang) * L * .5, np.sin(ang) * L * .5)


def put_leaf(cv, x, y, out):
    c, a, o = out
    cv.over(c, a, x + o[0], y + o[1])


def darts(rng, n, W, H, rmin, rmax, k=.8, margin=10, extra=0., ex=.5, ey=.5, shape=1., tries=9000):
    """格子里撒团块：互不挤太近，整体成一个圆润的团。"""
    out = []
    for _ in range(tries):
        if len(out) >= n:
            break
        r = rng.uniform(rmin, rmax)
        th, rr = rng.uniform(0, TAU), np.sqrt(rng.random())
        x = W * .5 + rr * np.cos(th) * W * ex * shape
        y = H * .5 + rr * np.sin(th) * H * ey * shape
        if x - r - extra < margin or y - r - extra < margin or x + r + extra > W - margin or y + r + extra > H - margin:
            continue
        # 压掉四角，外形是团不是方
        if ((x - W / 2) / (W / 2 - margin - r * .55)) ** 2 + ((y - H / 2) / (H / 2 - margin - r * .55)) ** 2 > 1:
            continue
        if any(np.hypot(x - a, y - b) < k * (r + c) for a, b, c in out):
            continue
        out.append((x, y, r))
    return out


def scatter(rng, n, W, H, r, margin=9, holes=(), lobes=5, bay=.14, cand=36, first=True):
    """均匀撒点（最佳候选法），轮廓有几处内凹，避开 holes=(x,y,半径)。"""
    ph = rng.uniform(0, TAU)
    rx, ry = W / 2 - margin - r, H / 2 - margin - r
    def ok(q):
        dx, dy = (q[0] - W / 2) / rx, (q[1] - H / 2) / ry
        lim = 1 - bay * (.5 + .5 * np.cos(lobes * np.arctan2(dy, dx) + ph))
        return dx * dx + dy * dy <= lim * lim and all(np.hypot(q[0] - a, q[1] - b) > c for a, b, c in holes)
    out = []
    while len(out) < n:
        best, bd = None, -1
        got = 0
        for _ in range(cand * 8):
            q = (W / 2 + rng.uniform(-rx, rx), H / 2 + rng.uniform(-ry, ry))
            if not ok(q):
                continue
            got += 1
            d = min((np.hypot(q[0] - a, q[1] - b) for a, b in out), default=1.) if out or not first else -np.hypot(q[0] - W / 2, q[1] - H / 2) + 1e4
            if d > bd:
                best, bd = q, d
            if got >= cand:
                break
        out.append(best)
    return out


def mst(pts, root):
    """最小生成树：细枝把团块串起来。"""
    n = len(pts)
    inn, out, e = [root], [i for i in range(n) if i != root], []
    while out:
        i, j = min(((i, j) for i in inn for j in out), key=lambda t: np.hypot(pts[t[0]][0] - pts[t[1]][0], pts[t[0]][1] - pts[t[1]][1]))
        e.append((i, j)); inn.append(j); out.remove(j)
    return e


# ------------------------------------------------------------------ 樱花
SK_TIP = [hexc('#FFF9FA'), hexc('#FEE9EF'), hexc('#FACDDB'), hexc('#F3ABC4')]
SK_BASE = [hexc('#FDE4EB'), hexc('#F9CBD9'), hexc('#F2A9C1'), hexc('#E586A8')]
SK_LINE = [hexc('#F8CEDA'), hexc('#F3B5C8'), hexc('#E892AF'), hexc('#D47398')]
SK_STAR = [hexc('#EE9BB2'), hexc('#E98CA6'), hexc('#DB6F90'), hexc('#C4587D')]
SK_DOT = [hexc('#FFF0C4'), hexc('#FFE9BC'), hexc('#FBD9B4'), hexc('#F0BFA6')]
TWIG, TWIG_HI = hexc('#5D424B'), hexc('#8A6A70')


def sk_pal(t):
    return dict(tip=ramp(SK_TIP, t), base=ramp(SK_BASE, t), line=ramp(SK_LINE, t), star=ramp(SK_STAR, t), dot=ramp(SK_DOT, t))


def pompom(cv, rng, x, y, R, fR, tone, pal=sk_pal, draw=None, top=.32, rim=.28, tint=np.array([.93, .68, .80], np.float32), lump=.20, fill=True, dens=.80):
    """一团花：花朵铺在压扁歪斜的半球面上，边上的侧过去、正中的朝人；上浅下深，下层压影子。"""
    cv.blob_shadow(x + 2, y + R * .16, R * 1.06, tint, .50)
    ex, rot = 1 + rng.uniform(-lump, lump), rng.uniform(0, np.pi)
    cr, sr = np.cos(rot), np.sin(rot)
    n = int(round(3.5 * (R / fR) ** 2 * dens))
    off = rng.uniform(0, TAU)
    pts = []
    if fill:      # 团心垫一层深色花，缝里露的是深粉不是天
        for k in range(max(3, n // 4)):
            th = off + k * 2.39996
            f = .62 * np.sqrt((k + .3) / max(3, n // 4))
            pts.append((f * np.cos(th), f * np.sin(th), .80, .42, -1.))
    for i in range(n):
        z = 1 - (i + .5) / n * 1.02
        th = off + i * 2.39996 + rng.normal(0, .20)
        s_ = np.sqrt(max(0, 1 - z * z)) * rng.uniform(1 - lump * .7, 1 + lump * .55)
        pts.append((s_ * np.cos(th), s_ * np.sin(th), min(1., max(0., z + rng.normal(0, .06))), 0., max(0., z + rng.normal(0, .10))))
    pts.sort(key=lambda p: p[4])
    for dx, dy, dz, extra, _ in pts:
        u, v = (dx * cr + dy * sr) * ex, (-dx * sr + dy * cr) / ex
        dx, dy = u * cr - v * sr, u * sr + v * cr
        t = tone + extra + rim * (1 - dz) ** 1.3 + top * dy + rng.normal(0, .05)
        r = fR * rng.uniform(.86, 1.10)
        px, py = x + dx * (R - fR * .40), y + dy * (R - fR * .40)
        tilt = min(np.arccos(np.clip(dz, 0, 1)) * .80 + abs(rng.normal(0, .08)), 1.02)
        az = np.arctan2(dy, dx) + rng.normal(0, .25)
        rgb, a = flower(rng, r, tilt, az, pal(t)) if draw is None else draw(rng, r, tilt, az, t)
        cv.shade(ndi.gaussian_filter(a, 1.5 * SS) * .42, px + .8, py + r * .16, tint)
        cv.over(rgb, a, px, py)


def bud(cv, rng, x, y, r, ang, t):
    """花苞：带萼的小水滴。"""
    c1, c2 = ramp(SK_BASE, t), ramp(SK_STAR, t)
    pal = dict(lit=ramp(SK_TIP, min(1, t + .35)), dark=c1, line=ramp(SK_LINE, t), rib=c1)
    put_leaf(cv, x, y, leaf(rng, r * 2.5, .36, ang, pal, a_=.55, b_=.55, rib=0, veins=0))
    pal = dict(lit=c2, dark=c2 * .85, line=c2 * .8, rib=c2)
    put_leaf(cv, x - np.cos(ang) * r * .25, y - np.sin(ang) * r * .25, leaf(rng, r * 1.15, .38, ang, pal, a_=.5, b_=.6, rib=0, veins=0))


def shrink(cells, kw, kh):
    """把近景格缩小成远景的零件，预乘 alpha 再缩，边上不带脏色。"""
    out = []
    for a in cells:
        w, h = int(a.shape[1] * kw * SS) | 1, int(a.shape[0] * kh * SS) | 1
        a = np.dstack([a[..., :3] * a[..., 3:], a[..., 3]])
        a = np.dstack([np.asarray(Image.fromarray(a[..., i], 'F').resize((w, h), Image.LANCZOS)) for i in range(4)]).clip(0, 1)
        out.append((a[..., :3] / np.maximum(a[..., 3:], 1e-3), a[..., 3]))
    return out


def cell_far_willow(rng, W, H, cells, n=15):
    """远景柳帘：一片两米宽，十几根柳条错落着叠，上沿下摆都不齐。"""
    src = shrink(cells[0] + cells[1], .36, H / cells[0][0].shape[0])
    cv = Canvas(W, H)
    X = 24 + (W - 48) * (np.arange(n) + .5) / n + rng.normal(0, 5, n)
    for j in rng.permutation(n):
        rgb, a = src[rng.integers(len(src))]
        z = rng.random()
        e = abs(2 * X[j] / W - 1)                   # 上沿拱起来，像从弯枝上披下来的
        top, bot = (.02 + .15 * e * e + rng.uniform(0, .05)) * H, rng.uniform(.02, .40) * H * (.6 + .4 * e)
        a = a.copy(); k = int((bot + top) * SS)
        a[:k] = 0                                  # 上移之后顶上多出来的一截剪掉
        cv.shade(ndi.gaussian_filter(a, 1.5 * SS) * .30, X[j] + 2, H / 2 - bot + 2, np.array([.62, .76, .80], np.float32))
        cv.over(rgb * lerp(np.array([.80, .88, .90], np.float32), 1, np.float32(.35 + .65 * z)), a, X[j], H / 2 - bot)
    return cv.done()


def cell_far_bamboo(rng, W, H, cells):
    """远景竹叶：七八丛缩小的叶簇像瓦片一样从下往上叠，根在顶边中点。"""
    (rgb, a), = shrink(cells[0], .205, .205)
    cv = Canvas(W, H)
    h = cells[0][0].shape[0] * .205
    for x, y in ((.36, .74), (.66, .78), (.26, .50), (.76, .52), (.50, .56), (.36, .28), (.66, .30), (.50, .10)):
        c, b = (rgb[:, ::-1], a[:, ::-1]) if rng.random() < .5 else (rgb, a)
        X, Y = W * x + rng.normal(0, 4), h / 2 + 4 + (H - h - 10) * y / .78
        cv.shade(ndi.gaussian_filter(b, 1.5 * SS) * .55, X, Y + 5, np.array([.50, .70, .74], np.float32))
        cv.over(np.minimum(c * np.linspace(1.16, .84, len(c), dtype=np.float32)[:, None, None] * np.float32(1.02 - .10 * y), 1), b, X, Y)      # 每丛上亮下暗，远看才分得出一层层
    return cv.done()


def cell_far(rng, W, H, cells, n=36, k=.25, low=(1., .975, .985), sh=(.93, .77, .87), hi=(1., 1.02, 1.01)):
    """远景用的大花团：把近景的小花簇缩小了拼成一团，花的大小和近景对得上；上面亮、底下深，簇和簇之间压一点影。"""
    src = [shrink(q, k, k) for q in cells]
    cv = Canvas(W, H)
    low, sh, hi = (np.array(v, np.float32) for v in (low, sh, hi))
    P = scatter(rng, n, W, H, cells[0][0].shape[1] * k * .40, margin=6, lobes=5, bay=.15, cand=18)
    z = np.array([-.9 * (y / H - .5) + rng.normal(0, .22) for _, y in P])
    for j in np.argsort(z):
        x, y = P[j]
        q = src[0 if z[j] > -.02 else 1]
        rgb, a = q[rng.integers(len(q))]
        if rng.random() < .5:
            rgb, a = rgb[:, ::-1], a[:, ::-1]
        cv.shade(ndi.gaussian_filter(a, 1.2 * SS) * .34, x, y + 2.6, sh)
        cv.over(np.minimum(rgb * lerp(low, hi, np.float32(np.clip(.5 + 1.3 * z[j], 0, 1))), 1), a, x, y)
    return cv.done()


def cell_spray(rng, W, H, tone, i=0, fR=20.5):
    """小花簇（半米一张）：四五团花错落拼成歪斜的一簇，外形有凸有凹；细枝从缝里穿出来，边上散着单朵和花苞。"""
    cv = Canvas(W, H)
    n = 4 + i % 2
    lob = 3 + i % 2
    st = rng.bit_generator.state
    P = scatter(rng, n, W, H, .185 * W, lobes=lob, bay=.30)
    R = [rng.uniform(.150, .205) * W for _ in P]
    rng2 = np.random.default_rng(); rng2.bit_generator.state = st      # 后排用同一条轮廓
    for x, y in scatter(rng2, 17, W, H, fR * 1.05, lobes=lob, bay=.30, cand=14):
        rgb, a = flower(rng, fR * rng.uniform(.84, .98), rng.uniform(.1, .8), rng.uniform(0, TAU), sk_pal(tone + .40 + .22 * (y / H - .5) + rng.normal(0, .06)))
        cv.shade(ndi.gaussian_filter(a, 1.3 * SS) * .28, x, y + 2.4, np.array([.90, .66, .79], np.float32))
        cv.over(rgb, a, x, y)
    root = int(np.argmax([y for _, y in P]))
    for a, b in mst(P, root):
        cv.stroke(curve(P[a], P[b], rng.uniform(-.2, .2)), 5.2, 3.6, TWIG, TWIG_HI)
    if i % 3 == 0:       # 只有三分之一露出一截枝，多了远看像撒了一把小棍
        x, y = P[root]
        cv.stroke(curve((x + rng.uniform(-14, 14), H - 7), (x, y), rng.uniform(-.15, .15)), 6., 5.2, TWIG, TWIG_HI)
    for _ in range(9):
        j = rng.integers(n); x, y = P[j]
        out = np.arctan2(y - H / 2, x - W / 2) + rng.normal(0, .8)
        l = R[j] + rng.uniform(.0, .75) * fR
        ex, ey = x + np.cos(out) * l, y + np.sin(out) * l
        if min(ex, ey, W - ex, H - ey) < fR * .8 + 7:
            continue
        cv.stroke(curve((x, y), (ex, ey), rng.uniform(-.2, .2), 6), 2.6, 1.9, hexc('#B4677C'))
        if rng.random() < .35:
            bud(cv, rng, ex, ey, fR * .36, out, tone + .35)
        else:
            rgb, a = flower(rng, fR * rng.uniform(.80, .95), rng.uniform(.3, .9), out, sk_pal(tone + rng.uniform(.06, .30)))
            cv.over(rgb, a, ex, ey)
    z = np.array([-.8 * (y / H - .5) + rng.normal(0, .2) for _, y in P])
    dep = (z - z.min()) / (np.ptp(z) + 1e-6)
    for j in np.argsort(z):
        x, y = P[j]; r = R[j]
        pompom(cv, rng, float(np.clip(x, r + 7, W - r - 7)), float(np.clip(y, r + 7, H - r - 7)), r, fR * (.95 + .10 * dep[j]), tone + .20 * (1 - dep[j]) + .26 * (y / H - .5), lump=.26)
    return cv.done()


def cell_sprig(rng, W, H, tone, fR=26):
    """枝梢：根在底边中点，梢在顶。花成簇贴着枝长，越往梢越小，梢头是花苞。"""
    cv = Canvas(W, H)
    ys = np.linspace(H - 5, H * .085, 26)
    sway = rng.uniform(.08, .12) * W * np.sin(np.linspace(0, TAU * .62, 26) + rng.uniform(0, 1)) * np.linspace(0, 1, 26)
    axis = np.c_[W * .5 + sway, ys]
    side = []
    for i, f in enumerate(np.linspace(.10, .90, 12)):
        p = axis[int(f * 25)]
        sd = 1 if i % 2 else -1
        r = lerp(.20, .115, f) * W * rng.uniform(.88, 1.10)
        off = sd * rng.uniform(.10, .235) * W * (1 - f * .5)
        side.append((p, (float(np.clip(p[0] + off, r + 9, W - r - 9)), max(p[1] - rng.uniform(0, 26), r + 12)), r, f))
    for x, y in [(q[0] + rng.normal(0, 9), q[1] + rng.normal(0, 9)) for _, q, _, _ in side for _ in range(3)]:
        rgb, a = flower(rng, fR * .9, rng.uniform(.2, .9), rng.uniform(0, TAU), sk_pal(tone + .46 + rng.normal(0, .06)))
        cv.over(rgb, a, float(np.clip(x, fR + 8, W - fR - 8)), max(y, fR + 8))
    cv.stroke(axis, 7.5, 2.8, TWIG, TWIG_HI)
    for p, q, r, f in side:
        cv.stroke(curve(p, q, rng.uniform(-.2, .2), 6), 3.8, 2.6, TWIG, TWIG_HI)
    for p, q, r, f in side[2:]:
        for _ in range(2):
            out = -np.pi / 2 + rng.choice([-1, 1]) * rng.uniform(.4, 1.5)
            e = (q[0] + np.cos(out) * r * 1.42, q[1] + np.sin(out) * r * 1.42)
            if 15 < e[0] < W - 15 and 15 < e[1]:
                cv.stroke(curve(q, e, .1, 5), 2.6, 1.9, hexc('#B4677C'))
                if rng.random() < .55:
                    bud(cv, rng, *e, fR * .34, out, tone + .4)
                elif fR + 9 < e[0] < W - fR - 9 and e[1] > fR + 9:
                    rgb, a = flower(rng, fR * .8, .7, out, sk_pal(tone + .25))
                    cv.over(rgb, a, *e)
    for i in rng.permutation(len(side)):
        p, q, r, f = side[i]
        pompom(cv, rng, *q, r, fR * lerp(1.04, .86, f), tone + .16 * rng.random() + .12 * f, lump=.28)
    return cv.done()


# ------------------------------------------------------------------ 叶簇
def pal_leaf(stops, t, rib=None):
    """stops 由浅到深。"""
    lit = ramp(stops, t)
    dk = ramp(stops, min(1, t + .22))
    return dict(lit=lit, dark=dk, line=ramp(stops, min(1, t + .45)) * .93, rib=rib if rib is not None else lerp(lit, np.ones(3, np.float32), .32))


def rosette(cv, rng, x, y, L, n, stops, tone, tilt, az, W=.27, inner=True, shadow=.45, tint=np.array([.55, .72, .66], np.float32), draw=None, **kw):
    """一簇叶：叶子从一点散开，整簇朝 az 倾斜 tilt。"""
    cv.blob_shadow(x, y + L * .13, L * .86, tint, shadow, .6)
    off = rng.uniform(0, TAU)
    rings = [(n, 1., 0.)] + ([(max(3, n - 3), .66, -.16)] if inner else [])
    for cnt, sc, dt in rings:
        order = rng.permutation(cnt)
        for k in order:
            ph = off + TAU * k / cnt + rng.normal(0, .13) + sc
            vx, vy = np.cos(ph) * np.cos(tilt), np.sin(ph)
            ca, sa = np.cos(az), np.sin(az)
            sx, sy = vx * ca - vy * sa, vx * sa + vy * ca
            f = np.hypot(sx, sy)
            t = tone + dt + rng.normal(0, .07) + .13 * sy / max(f, .1)
            l = L * sc * f * rng.uniform(.86, 1.08)
            if l < L * .24:
                continue
            a = np.arctan2(sy, sx)
            pal = pal_leaf(stops, t)
            if draw is None:
                o = leaf(rng, l, min(W / f ** .8, .42), a, pal, bend=rng.uniform(-.16, .16), **kw)
            else:
                o = draw(rng, l, a, pal, t)
            m = ndi.gaussian_filter(o[1], 1.2 * SS)
            cv.shade(m * .3, x + o[2][0], y + o[2][1] + 2.4, tint)
            put_leaf(cv, x, y, o)


def cell_leaves(rng, W, H, stops, tone, n, L, per=(6, 8), leafW=.27, twig=hexc('#7A5A45'), top=.26, draw=None, under=1.4, bay=.15, holes=1, tint=np.array([.55, .72, .66], np.float32), **kw):
    """阔叶簇：后排深色单叶垫底，细枝，前排一簇簇散开的叶，边上再伸出几片单叶。"""
    cv = Canvas(W, H)
    hol = []
    for _ in range(holes):
        th, d = rng.uniform(0, TAU), rng.uniform(.18, .28) * W
        hol.append((W / 2 + d * np.cos(th), H / 2 + d * np.sin(th), L * rng.uniform(.62, .80)))
    P = scatter(rng, n, W, H, L * .84, holes=hol, lobes=int(rng.integers(4, 7)), bay=bay)
    for x, y in scatter(rng, int(n * under), W, H, L * .62, holes=[(a, b, c * .9) for a, b, c in hol], bay=bay, cand=14):
        for j in range(2):
            a = np.arctan2(y - H / 2, x - W / 2) + rng.normal(0, 1.1)
            o = leaf(rng, L * rng.uniform(.72, .95), leafW, a, pal_leaf(stops, tone + .50 + rng.normal(0, .07)), bend=rng.uniform(-.15, .15), **kw)
            put_leaf(cv, x - np.cos(a) * L * .4, y - np.sin(a) * L * .4, o)
    root = int(np.argmax([y for _, y in P]))
    for i, j in mst(P, root):
        cv.stroke(curve(P[i], P[j], rng.uniform(-.12, .12)), 5.4, 3.2, twig, lerp(twig, np.ones(3, np.float32), .25))
    z = np.array([1.1 - np.hypot(x - W / 2, y - H / 2) / (W / 2) - .55 * (y / H - .5) + rng.normal(0, .22) for x, y in P])
    dep = (z - z.min()) / (np.ptp(z) + 1e-6)
    for i in np.argsort(z):
        x, y = P[i]
        out = np.arctan2(y - H / 2, x - W / 2) + rng.normal(0, .5)
        rosette(cv, rng, x, y, L * rng.uniform(.88, 1.06), int(rng.integers(per[0], per[1] + 1)), stops, tone + .36 * (1 - dep[i]) + top * (y / H - .5),
                float(np.clip(.45 + .5 * np.hypot(x - W / 2, y - H / 2) / (W / 2) + rng.normal(0, .15), .15, 1.1)), out, W=leafW, draw=draw, tint=tint, **kw)
    return cv.done()


def cell_single_leaves(rng, W, H, stops, tone, n, L, draw, twig, down=1., layers=3, bay=.13, holes=1, tint=np.array([.55, .72, .66], np.float32)):
    """掌状叶（枫、常春藤）：一片片错落，叶尖多朝外朝下，后深前浅，每片都看得出形状。"""
    cv = Canvas(W, H)
    hol = [(W / 2 + rng.uniform(-.2, .2) * W, H / 2 + rng.uniform(-.2, .2) * H, L * .52) for _ in range(holes)]
    N = scatter(rng, 9, W, H, L * .9, bay=bay)
    root = int(np.argmin([y for _, y in N]))
    for lay in range(layers):
        k = lay / (layers - 1)
        if lay == 1:
            for i, j in mst(N, root):
                cv.stroke(curve(N[i], N[j], rng.uniform(-.14, .14)), 5.2, 3., twig, lerp(twig, np.ones(3, np.float32), .25))
        pts = scatter(rng, int(n * (1.15, 1., .62)[lay]), W, H, L * .50, holes=hol, bay=bay, cand=16)
        for i in rng.permutation(len(pts)):
            x, y = pts[i]
            o = np.array([(x - W / 2) / W * 1.6, (y - H / 2) / H * 1.2 + .55 * down])
            a = np.arctan2(o[1], o[0]) + rng.normal(0, .42)
            t = tone + (.52, .24, .0)[lay] + .24 * (y / H - .5) + rng.normal(0, .06)
            l = L * rng.uniform(.82, 1.08)
            out = draw(rng, l, a, pal_leaf(stops, t), t)
            cv.shade(ndi.gaussian_filter(out[1], 1.5 * SS) * .40, x + 1, y + 4, tint)
            cv.over(out[0], out[1], x, y)
    return cv.done()


GA = [hexc(c) for c in ('#D2EC8E', '#A6D968', '#74BD57', '#4C9C52', '#357F50')]
GB = [hexc(c) for c in ('#BFE79A', '#8CCF78', '#5DB06A', '#3C8E62', '#2B7059')]
GK = [hexc(c) for c in ('#F6F08C', '#E2E267', '#C0D055', '#93B64D', '#6C964C')]
MP = [hexc(c) for c in ('#FFB07A', '#F77F58', '#E4533F', '#C23A41', '#96304A')]
PN = [hexc(c) for c in ('#A8D27C', '#74B66C', '#479265', '#2F725E', '#235750')]
BM = [hexc(c) for c in ('#DDEE94', '#B2DA70', '#83BF5C', '#5A9C54', '#437F50')]
WL = [hexc(c) for c in ('#E0F09A', '#BFDF74', '#95C75E', '#6CA955', '#4C8A50')]
BU = [hexc(c) for c in ('#BCE486', '#86CB68', '#58AD5B', '#3C8C56', '#2B6E50')]
IV = [hexc(c) for c in ('#C4E288', '#8DC569', '#58A45C', '#3A8456', '#2A684E')]
OL = [hexc(c) for c in ('#D7E6B4', '#A9C792', '#7DA77C', '#587F68', '#43665A')]


def draw_ginkgo(rng, l, a, pal, t):
    """扇叶：叶柄加开衩的扇面，放射细脉。"""
    Ls = l * SS
    m = int(Ls * .62) + 4
    yy, xx = np.mgrid[-m:m + 1, -m:m + 1].astype(np.float32)
    ca, sa = np.cos(a), np.sin(a)
    x, y = (xx * ca + yy * sa) / Ls + .5, (-xx * sa + yy * ca) / Ls
    fx = x - .30
    r, th = np.hypot(fx, y), np.arctan2(y, fx)
    half = 1.02
    rim = .70 * (1 + .035 * np.sin(th * 13 + rng.uniform(0, 6))) * (1 - .10 * (th / half) ** 2)
    cleft = .26 * np.clip(1 - np.abs(th) / .10, 0, 1)
    d = np.minimum(rim - cleft - r, (half - np.abs(th)) * np.maximum(r, .02) * .95) * Ls
    stem = np.where((x > 0) & (x < .36), (.017 - np.abs(y)) * Ls, -9.)
    al = np.clip(d / 1.3 + .5, 0, 1)
    c = pal['lit'] + (pal['dark'] - pal['lit']) * (.75 * (1 - sstep(.1, .55, r)))[..., None]
    v = np.clip(1 - np.abs((th * 7.5) % 1 - .5) / .13, 0, 1) * sstep(.12, .3, r)
    c = c + (pal['dark'] - c) * (v * .33)[..., None]
    c = c + (pal['dark'] - c) * (sstep(-.01, .01, th * rng.choice([-1, 1])) * .22)[..., None]
    e = (1 - np.clip(d / (1.3 * SS), 0, 1)) * .55
    c = c + (pal['line'] - c) * e[..., None]
    sa_ = np.clip(stem + .5, 0, 1)
    c = c * al[..., None] + pal['line'] * (1 - al[..., None])
    return c, np.maximum(al, sa_), (np.cos(a) * l * .5, np.sin(a) * l * .5)


def draw_maple(rng, l, a, pal, t):
    """枫叶：七裂掌状，裂片有锯齿。"""
    Ls = l * SS
    m = int(Ls * .72) + 4
    yy, xx = np.mgrid[-m:m + 1, -m:m + 1].astype(np.float32)
    ca, sa = np.cos(a), np.sin(a)
    x, y = (xx * ca + yy * sa) / Ls + .18, (-xx * sa + yy * ca) / Ls
    best = np.full(x.shape, -9., np.float32)
    c = np.broadcast_to(pal['lit'], x.shape + (3,)).copy()
    for ang, ln in ((0, .68), (.62, .62), (-.62, .62), (1.22, .50), (-1.22, .50), (1.95, .30), (-1.95, .30)):
        u, v = x * np.cos(ang) + y * np.sin(ang), -x * np.sin(ang) + y * np.cos(ang)
        s_ = np.clip(u / ln, 1e-4, 1)
        w = .165 * ln / .62 * 2.05 * s_ ** .52 * (1 - s_) ** .78 * (1 + .20 * (np.abs((s_ * 6) % 1 - .5) * 2 - .5))
        d = np.where((u <= 0) | (u >= ln), -1., w - np.abs(v))
        best = np.maximum(best, d)
        c = np.where(((d > 0) & (v > 0))[..., None], pal['lit'] + (pal['dark'] - pal['lit']) * .55, c)
        rib = np.clip((.010 - np.abs(v)) * Ls + .5, 0, 1) * (u > 0) * (u < ln * .88)
        c = c + (pal['rib'] - c) * (rib * .7)[..., None]
    d = best * Ls
    stem = np.where((x < .03) & (x > -.17), (.014 - np.abs(y)) * Ls, -9.)
    al = np.clip(d / 1.3 + .5, 0, 1)
    e = (1 - np.clip(d / (1.2 * SS), 0, 1)) * .5
    c = c + (pal['line'] - c) * e[..., None]
    c = c * al[..., None] + pal['line'] * (1 - al[..., None])
    return c, np.maximum(al, np.clip(stem + .5, 0, 1)), (np.cos(a) * l * .32, np.sin(a) * l * .32)


def draw_ivy(rng, l, a, pal, t):
    """常春藤：五裂掌叶，裂片宽、尖端利落，浅色叶脉。"""
    Ls = l * SS
    m = int(Ls * .62) + 4
    yy, xx = np.mgrid[-m:m + 1, -m:m + 1].astype(np.float32)
    ca, sa = np.cos(a), np.sin(a)
    x, y = (xx * ca + yy * sa) / Ls + .20, (-xx * sa + yy * ca) / Ls
    best = np.full(x.shape, -9., np.float32)
    lob = ((0, .72, .235), (.88, .50, .19), (-.88, .50, .19), (1.95, .33, .165), (-1.95, .33, .165))
    for ang, ln, wd in lob:
        u, v = x * np.cos(ang) + y * np.sin(ang), -x * np.sin(ang) + y * np.cos(ang)
        s_ = np.clip(u / ln, 1e-4, 1)
        best = np.maximum(best, np.where((u <= 0) | (u >= ln), -1., wd * 2.02 * s_ ** .46 * (1 - s_) ** .62 - np.abs(v)))
    d = best * Ls
    al = np.clip(d / 1.3 + .5, 0, 1)
    c = pal['lit'] + (pal['dark'] - pal['lit']) * (sstep(-.01, .01, y * rng.choice([-1, 1])) * .6)[..., None]
    for ang, ln, wd in lob:
        u, v = x * np.cos(ang) + y * np.sin(ang), -x * np.sin(ang) + y * np.cos(ang)
        rib = np.clip((.016 * (1.1 - u / ln) - np.abs(v)) * Ls + .5, 0, 1) * (u > 0) * (u < ln * .86)
        c = c + (hexc('#E4F0C0') - c) * (rib * .75)[..., None]
    c = c + (pal['line'] - c) * ((1 - np.clip(d / (1.4 * SS), 0, 1)) * .6)[..., None]
    return c, al, (0., 0.)


def cell_ivy_shoot(rng, W, H, n=11):
    """藤梢：一根细藤，叶子左右错开，越往上越小。"""
    cv = Canvas(W, H)
    ax = np.asarray(curve((W * .47, H - 2), (W * .55, H * .10), .07, 40))
    cv.stroke(ax, 4.6, 1.8, hexc('#7B6A4E'), hexc('#A89672'))
    for i in range(n):
        f = .03 + .95 * i / (n - 1)
        p, s = ax[int(f * 39)], (-1 if i % 2 else 1)
        l = lerp(50, 19, f ** .85) * rng.uniform(.95, 1.05)
        a = -np.pi / 2 + (s * lerp(1.22, .55, f) if i < n - 1 else .05) + rng.normal(0, .08)
        q = p + np.array([np.cos(a), np.sin(a)]) * l * .20
        cv.stroke(np.array([p, (p + q) / 2, q]), 2.4, 1.6, hexc('#8E9A58'))
        t = .02 + .26 * (1 - f) + rng.normal(0, .04)
        put_leaf(cv, *q, draw_ivy(rng, l, a, pal_leaf(IV, t), t))
    return cv.done()


def cell_pine(rng, W, H, tone, n=17):
    """松针：一束束朝外朝上的针，前亮后暗，针尖出头。"""
    cv = Canvas(W, H)
    P = scatter(rng, n, W, H, .150 * W, bay=.12, lobes=6)
    root = int(np.argmax([y for _, y in P]))
    for i, j in mst(P, root):
        cv.stroke(curve(P[i], P[j], rng.uniform(-.1, .1)), 9, 6, hexc('#7E5546'), hexc('#A87A62'))
    order = sorted(range(len(P)), key=lambda i: P[i][1] * -.6 - np.hypot(P[i][0] - W / 2, P[i][1] - H / 2) + rng.normal(0, 34))
    for rank, i in enumerate(order):
        x, y = P[i]
        r = rng.uniform(.165, .20) * W
        dep = rank / max(1, len(P) - 1)
        cv.blob_shadow(x, y + r * .10, r * .74, np.array([.50, .70, .70], np.float32), .55, .6)
        base = tone + .30 * (1 - dep) + .26 * (y / H - .5)
        ax = np.arctan2((y - H / 2) * .8 - .30 * H, x - W / 2) + rng.normal(0, .25)
        for cnt, sc, dt, wd, half in ((34, 1., .30, 7., 2.5), (30, .95, .10, 6.4, 2.1), (22, .80, -.12, 5.6, 1.7), (12, .58, -.30, 4.8, 1.3)):
            for k in rng.permutation(cnt):
                f = (k + .5) / cnt * 2 - 1
                a = ax + f * half + rng.normal(0, .05)
                l = r * sc * (1 - .26 * abs(f) ** 2) * rng.uniform(.88, 1.05)
                l = min(l, max(12., min((W - 7 - x) / max(np.cos(a), 1e-3) if np.cos(a) > 0 else (x - 7) / max(-np.cos(a), 1e-3),
                                        (H - 7 - y) / max(np.sin(a), 1e-3) if np.sin(a) > 0 else (y - 7) / max(-np.sin(a), 1e-3))))
                c = ramp(PN, base + dt + .14 * np.sin(a) + rng.normal(0, .05))
                bow = .06 * f
                cv.stroke([(x, y), (x + np.cos(a + bow) * l * .5, y + np.sin(a + bow) * l * .5), (x + np.cos(a) * l, y + np.sin(a) * l)], wd, .8, c)
        if rng.random() < .35:        # 春天的松芽
            tip = (x + np.cos(ax) * r * .34, y + np.sin(ax) * r * .34)
            cv.stroke([(x, y), tip], 8, 4.5, hexc('#C9A26C'), hexc('#EBD3A0'))
    return cv.done()


def cell_bamboo(rng, W, H, tone, n=15):
    """竹叶：细枝上三五片一组往下垂。根在顶边中点。"""
    cv = Canvas(W, H)
    top = (W * .5, 8)
    ends = [(W * f + rng.normal(0, 10), H * g) for f, g in ((.16, .50), (.34, .66), (.52, .70), (.70, .64), (.86, .46))]
    nodes = []
    for e in ends:
        c = curve(top, e, rng.uniform(-.10, .10), 14)
        cv.stroke(c, 4.6, 2.2, hexc('#8DB05A'), hexc('#C3D88A'))
        for f in (.42, .62, .82, 1.):
            nodes.append(c[int(f * 13)])
    order = rng.permutation(len(nodes))
    for rank, i in enumerate(order):
        x, y = nodes[i]
        dep = rank / len(nodes)
        k = int(rng.integers(3, 6))
        for j in rng.permutation(k):
            a = np.pi / 2 + (j - (k - 1) / 2) * rng.uniform(.34, .48) + rng.normal(0, .08) + (x / W - .5) * -.7
            l = rng.uniform(.20, .275) * W
            l = min(l, (H - 9 - y) / max(np.sin(a), .25), (W - 9 - x) / max(np.cos(a), 1e-3) if np.cos(a) > 0 else (x - 9) / max(-np.cos(a), 1e-3))
            if l < 40:
                continue
            t = tone + .5 * (1 - dep) + rng.normal(0, .07)
            o = leaf(rng, l, .066 * (.24 * W / l) ** .5, a, pal_leaf(BM, t), a_=.42, b_=.95, bend=rng.uniform(-.12, .12), veins=0, rib=.010, lw=1.2)
            cv.shade(ndi.gaussian_filter(o[1], 1.3 * SS) * .35, x + o[2][0], y + o[2][1] + 3, np.array([.55, .74, .62], np.float32))
            put_leaf(cv, x, y, o)
    return cv.done()


def cell_willow(rng, W, H, tone):
    """柳条：一根垂下的枝，窄叶左右交错往下披，梢头变小。根在顶。"""
    cv = Canvas(W, H)
    n = 60
    t = np.linspace(0, 1, n)
    axis = np.c_[W * .5 + 7 * np.sin(t * TAU * 1.1 + rng.uniform(0, 6)) * (t ** .5), 2 + t * (H - 60)]
    cv.stroke(axis, 5.0, 1.8, hexc('#A6A05A'), hexc('#D6D28C'))
    cnt = 54
    items = []
    for i in range(cnt):
        f = (i + .5) / cnt
        p = axis[int(f * (n - 1))]
        side = 1 if i % 2 else -1
        l = lerp(74, 40, f ** 1.6) * rng.uniform(.88, 1.1)
        a = np.pi / 2 - side * rng.uniform(.36, .74) * lerp(1, .7, f)
        items.append((p, a, l, f))
    for rank, i in enumerate(rng.permutation(cnt)):
        p, a, l, f = items[i]
        l = min(l, (W / 2 - 7) / max(abs(np.cos(a)), .2), (H - 6 - p[1]) / np.sin(a))
        tt = tone + .52 * (1 - rank / cnt) - .16 * f + rng.normal(0, .06)
        o = leaf(rng, l, .098, a, pal_leaf(WL, tt), a_=.5, b_=.85, bend=(1 if np.cos(a) > 0 else -1) * rng.uniform(.05, .2), veins=0, rib=.014, lw=1.1)
        cv.shade(ndi.gaussian_filter(o[1], 1.1 * SS) * .3, p[0] + o[2][0], p[1] + o[2][1] + 2, np.array([.6, .76, .62], np.float32))
        put_leaf(cv, *p, o)
    return cv.done()


# ------------------------------------------------------------------ 紫藤、花卉、荷
WS_T = [hexc(c) for c in ('#F4EAFB', '#DCC6F3', '#BE9DE6', '#9C78D2', '#7D5CBB')]
WS_B = [hexc(c) for c in ('#D9BEF0', '#B793E2', '#9670CF', '#7853B6', '#61429C')]


def floret(rng, r, tilt, az, t):
    """紫藤小花：一片圆旗瓣加深色龙骨瓣，旗瓣根部有淡黄斑。"""
    R = r * SS
    m = int(R * 1.15) + 2
    yy, xx = np.mgrid[-m:m + 1, -m:m + 1].astype(np.float32)
    a = rng.normal(0, .35)
    x, y = (xx * np.cos(a) - yy * np.sin(a)) / R, (xx * np.sin(a) + yy * np.cos(a)) / R
    tip, base = ramp(WS_T, t), ramp(WS_B, t)
    line = ramp(WS_B, min(1, t + .3))
    y1 = y + .22
    th = np.arctan2(x, -y1)
    d1 = (.70 * (1 - .13 * np.exp(-(th / .22) ** 2)) - np.hypot(x * .86, y1 * 1.05)) * R
    al1 = np.clip(d1 / 1.2 + .5, 0, 1)
    c = lerp(base, tip, sstep(.30, -.62, y)[..., None])
    spot = np.clip(1 - np.hypot(x / .22, (y + .05) / .26), 0, 1)
    c = c + (hexc('#FFF2B8') - c) * (np.clip(spot * 2, 0, 1) * .85 * (1 - t * .8))[..., None]
    c = c + (line - c) * ((1 - np.clip(d1 / (1.3 * SS), 0, 1)) * .6)[..., None]
    y2 = y - .36
    d2 = (.40 - np.hypot(x * 1.18, y2 * .92)) * R
    al2 = np.clip(d2 / 1.2 + .5, 0, 1)
    c2 = lerp(base * .97, ramp(WS_B, min(1, t + .35)), sstep(-.02, .02, x)[..., None])
    c2 = c2 + (line * .92 - c2) * ((1 - np.clip(d2 / (1.2 * SS), 0, 1)) * .6)[..., None]
    rgb = c * al1[..., None] * (1 - al2[..., None]) + c2 * al2[..., None]
    al = al2 + al1 * (1 - al2)
    return rgb / np.maximum(al, 1e-4)[..., None], al


def cell_wisteria(rng, W, H):
    """一穗紫藤：上开下苞，上浅下深，整体倒锥。根在顶。"""
    cv = Canvas(W, H)
    n = 40
    t = np.linspace(0, 1, n)
    axis = np.c_[W * .5 + 5 * np.sin(t * 5 + rng.uniform(0, 6)) * t, 3 + t * (H - 22)]
    cv.stroke(axis, 5, 2, hexc('#8DA05C'), hexc('#C7D491'))
    items = []
    cnt = 172
    for i in range(cnt):
        f = ((i + .5) / cnt) ** .86
        hw = (.43 * sstep(-.10, .12, f) * (1 - f) ** .62 + .02) * W
        th = i * 2.39996
        z, sx = np.cos(th), np.sin(th)
        r = lerp(23, 7.5, f ** 1.15) * rng.uniform(.92, 1.08)
        hw = min(hw, W / 2 - r - 8)
        items.append((z + rng.normal(0, .12), axis[int(f * (n - 1))][0] + sx * hw, 20 + f * (H - 46) + rng.normal(0, 3), r, f))
    for z, x, y, r, f in sorted(items):
        tone = .06 + .62 * f + .26 * (1 - z) * .5 + rng.normal(0, .04)
        rgb, a = floret(rng, r, 0, 0, tone)
        cv.shade(ndi.gaussian_filter(a, 1.3 * SS) * .38, x, y + r * .18, np.array([.70, .60, .86], np.float32))
        cv.over(rgb, a, x, y)
    return cv.done()


def cell_wisteria_leaf(rng, W, H):
    """羽状复叶两三枝，根在左侧中点，向右垂。"""
    cv = Canvas(W, H)
    st = [hexc(c) for c in ('#D3EB92', '#A4D46C', '#74B65B', '#4F9652', '#387A4E')]
    for j, (ex, ey) in enumerate(((.80, .16), (.93, .52), (.76, .86))):
        ax = curve((8, H * .5), (W * ex, H * ey), (-.10, .04, .12)[j], 24)
        cv.stroke(ax, 4.5, 2, hexc('#8FA456'), hexc('#C9D88D'))
        for k, f in enumerate(np.linspace(.28, .96, 7)):
            p = ax[int(f * 23)]
            d = ax[min(23, int(f * 23) + 1)] - ax[max(0, int(f * 23) - 1)]
            b = np.arctan2(d[1], d[0])
            for s in (-1, 1):
                l = lerp(80, 56, f) * rng.uniform(.9, 1.08)
                o = leaf(rng, l, .185, b + s * rng.uniform(.62, .9), pal_leaf(st, .16 + .14 * j + rng.normal(0, .08)), a_=.55, b_=.75, bend=s * .14)
                cv.shade(ndi.gaussian_filter(o[1], 1.2 * SS) * .3, p[0] + o[2][0], p[1] + o[2][1] + 2, np.array([.6, .76, .62], np.float32))
                put_leaf(cv, *p, o)
        put_leaf(cv, *ax[-1], leaf(rng, min(72, W - 10 - ax[-1][0]), .20, b, pal_leaf(st, .15), a_=.55, b_=.75))
    return cv.done()


def pal5(tip, base, line, star, dot='#FFF0B0', sh=None):
    d = dict(tip=hexc(tip), base=hexc(base), line=hexc(line), star=hexc(star), dot=hexc(dot))
    if sh:
        d['sh'] = hexc(sh)
    return d


def azalea(rng, r, tilt, az, t):
    s = [('#FF9CC2', '#F0649C', '#D64A86'), ('#F77FB0', '#E2508C', '#BE3C78')][int(t > .35)]
    return flower(rng, r, tilt, az, pal5(s[0], s[1], s[2], '#C23A74', '#FFD9E6'), W=.62, notch=.05, cup=.42, star=.12, stamens=6)


def geranium(rng, r, tilt, az, t):
    s = [('#FF8E78', '#F0604F', '#C94043'), ('#F2705F', '#D9483F', '#AC353D')][int(t > .35)]
    return flower(rng, r, tilt, az, pal5(s[0], s[1], s[2], '#FFE7B8', '#FFF3CF', '#D9A0A8'), W=.66, notch=0, cup=.25, star=.13, stamens=0)


def nemophila(rng, r, tilt, az, t):
    return flower(rng, r, tilt, az, pal5('#7FBDF4', '#F6FBFF', '#4C8FD8', '#FFFFFF', '#3E4F86', '#A8C8EE'), W=.70, notch=.03, cup=.22, star=.10, stamens=5)


def daisy(rng, r, tilt, az, t):
    rgb, a = flower(rng, r, tilt, az, pal5('#FFFFFF', '#EEF2FA', '#C9D3E6', '#FFD45E', '#F6B63C', '#C3CCE4'), npet=13, W=.20, notch=0, cup=.12, star=0, stamens=0, lw=1.)
    p, q, _, _, _ = plane_grid(r * SS, tilt, az, .12)
    rr = np.hypot(p, q) / (r * SS)
    m = np.clip((.27 - rr) * r * SS + .5, 0, 1)
    c = lerp(hexc('#FFD85F'), hexc('#F2A93A'), sstep(-.1, .25, q / (r * SS))[..., None])
    return rgb + (c - rgb) * m[..., None], np.maximum(a, m)


def cell_flowerball(rng, W, H, fn, fR, leaves=None):
    cv = Canvas(W, H)
    if leaves:
        for k in range(9):
            a = TAU * k / 9 + rng.normal(0, .1)
            put_leaf(cv, W / 2 + np.cos(a) * W * .16, H / 2 + np.sin(a) * W * .16, leaf(rng, W * .30, .26, a, pal_leaf(leaves, rng.uniform(.25, .6))))
    pompom(cv, rng, W / 2, H / 2, W * (.40 if not leaves else .33), fR, .05, draw=fn)
    return cv.done()


def cell_single(rng, W, H, fn):
    cv = Canvas(W, H)
    rgb, a = fn(rng, W * .46, .12, 1., 0.)
    cv.over(rgb, a, W / 2, H / 2)
    return cv.done()


def cell_carpet(rng, W, H, fns, sizes, n, stops):
    """花毯俯视：底下一层小叶，上面疏密有致的花。"""
    cv = Canvas(W, H)
    for x, y, r in darts(rng, 34, W, H, 34, 44, .52, margin=6):
        rosette(cv, rng, x, y, r * 1.0, 6, stops, .52 + rng.normal(0, .1), rng.uniform(.1, .5), rng.uniform(0, TAU), W=.19, inner=False)
    for x, y, r in sorted(darts(rng, n, W, H, sizes[0], sizes[1], .86, margin=8), key=lambda p: p[1]):
        k = int(rng.random() < .30) if len(fns) > 1 else 0
        rgb, a = fns[k](rng, r * (1.0 if k == 0 else .86), rng.uniform(.1, .6), np.pi / 2 + rng.normal(0, 1.), rng.random() * .5)
        cv.shade(ndi.gaussian_filter(a, 2 * SS) * .55, x + 1, y + r * .28, np.array([.42, .62, .60], np.float32))
        cv.over(rgb, a, x, y)
    return cv.done()


def cell_tulip(rng, W, H, cols):
    """郁金香侧面：杯形，三个瓣尖分开。根在底。"""
    cv = Canvas(W, H)
    lit, mid, dark = (hexc(c) for c in cols)
    def pet(x, a, l, w, c0, c1, bend=0., fold=.5):
        pal = dict(lit=c0, dark=c1, line=dark * .88, rib=lerp(c0, np.ones(3, np.float32), .35))
        put_leaf(cv, W / 2 + x, H - 10, leaf(rng, l, w, a, pal, a_=.50, b_=.62, bend=bend, veins=0, rib=.010, lw=2.2, fold=fold))
    h = H - 22
    up = -np.pi / 2
    pet(0, up - .10, h * .93, .30, mid, dark); pet(0, up + .12, h * .90, .30, mid, dark)
    pet(-10, up - .20, h * .99, .30, lerp(lit, mid, .55), dark, -.10, .35); pet(10, up + .20, h * .97, .30, lerp(lit, mid, .55), dark, .10, .35)
    pet(0, up, h * .86, .36, lit, mid, 0, .45)
    return cv.done()


def cell_tulip_leaves(rng, W, H):
    """郁金香的叶丛：七片宽叶从根部散开，后排深、前排浅。根在底边中点。"""
    cv = Canvas(W, H)
    st = [hexc(c) for c in ('#A9DC93', '#74BE7C', '#4A9A6C', '#2F7760')]
    for k, (a, l, t) in enumerate(((-62, .60, .62), (58, .58, .60), (-34, .80, .48), (36, .76, .44), (-12, .93, .26), (17, .84, .20), (-46, .50, .10), (47, .46, .08))):
        a, L = np.radians(a - 90 + rng.normal(0, 3)), l * (H - 12)
        sd = np.sign(np.cos(a)) or 1
        put_leaf(cv, W / 2 + np.cos(a) * 14, H - 3, leaf(rng, L, .118, a, pal_leaf(st, t), a_=.50, b_=.62, bend=sd * .20, veins=0, rib=.012, fold=.7))
    return cv.done()


def cell_blade(rng, W, H, stops):
    """叶刃渐变条：根深梢浅，中间一道折痕。整格不透明，形状由网格决定。"""
    y = np.linspace(1, 0, H, dtype=np.float32)[:, None]
    x = np.abs(np.linspace(-1, 1, W, dtype=np.float32))[None, :]
    t = np.clip(1.0 - y * 1.02, 0, 1)
    out = np.zeros((H, W, 4), np.float32)
    sgn = np.linspace(-1, 1, W)[None, :] > 0
    tt = np.clip(t + sgn * .10 - (x < .10) * .08, 0, 1) * (len(stops) - 1)
    i = np.minimum(tt.astype(int), len(stops) - 2)
    S = np.array(stops)
    out[..., :3] = S[i] + (S[i + 1] - S[i]) * (tt - i)[..., None]
    out[..., 3] = 1
    return np.clip(out, 0, 1)


def cell_lotus_petal(rng, W, H, deep):
    cv = Canvas(W, H)
    pal = dict(lit=hexc('#FFE3EC' if not deep else '#FBC3D5'), dark=hexc('#F9BFD2' if not deep else '#F093B2'), line=hexc('#E77FA3'), rib=hexc('#FFF6F9'))
    L = H - 16
    c, a, o = leaf(rng, L, .32, -np.pi / 2, pal, a_=.55, b_=.50, veins=0, rib=0, lw=2.2, fold=.35)
    m = c.shape[0] // 2
    yy, xx = np.mgrid[-m:m + 1, -m:m + 1].astype(np.float32)
    f = .5 - yy / (L * SS)
    c = c + (hexc('#EE7FA6') - c) * (sstep(.62, 1.0, f) * .75)[..., None]
    c = c + (hexc('#FFF3D8') - c) * ((1 - sstep(.0, .22, f)) * .7)[..., None]
    v = np.clip(1 - np.abs((xx / (.045 * L * SS) / (.35 + np.sin(np.clip(f, 0, 1) * np.pi) * .9)) % 1 - .5) / .12, 0, 1)
    c = c + (hexc('#EFA0BC') - c) * (v * .28 * sstep(.1, .4, f))[..., None]
    cv.over(c, a, W / 2, H - 8 - L / 2)
    return cv.done()


def cell_lotus_core(rng, W, H):
    cv = Canvas(W, H)
    m = int(W * SS * .5) - 6
    yy, xx = np.mgrid[-m:m + 1, -m:m + 1].astype(np.float32)
    r, th = np.hypot(xx, yy) / m, np.arctan2(yy, xx)
    a = np.clip((.98 * (1 - .07 * np.abs(np.sin(th * 21))) - r) * m + .5, 0, 1)
    c = lerp(hexc('#FFE08A'), hexc('#F2B248'), (np.sin(th * 42) > 0)[..., None] * .6)
    in_ = np.clip((.60 - r) * m + .5, 0, 1)
    c = c + (hexc('#CFE07A') - c) * in_[..., None]
    c = c + (hexc('#8DAF52') - c) * (np.clip(1 - np.abs(r - .60) / .05, 0, 1) * .8)[..., None]
    for k in range(11):
        q = (0, 0) if k == 0 else ((.22 if k < 5 else .43) * np.cos(k * 1.571 + .3 if k < 5 else (k - 5) * TAU / 6), (.22 if k < 5 else .43) * np.sin(k * 1.571 + .3 if k < 5 else (k - 5) * TAU / 6))
        d = np.hypot(xx / m - q[0], yy / m - q[1])
        c = c + (hexc('#7E9E45') - c) * np.clip((.075 - d) * m + .5, 0, 1)[..., None]
        c = c + (hexc('#F4EFA8') - c) * np.clip((.048 - d) * m + .5, 0, 1)[..., None]
    cv.over(c, a, W / 2, H / 2)
    return cv.done()


def cell_lotus_pad(rng, W, H):
    """荷叶俯视：放射叶脉、波浪边、中心浅。"""
    cv = Canvas(W, H)
    m = int(W * SS * .5) - 8
    yy, xx = np.mgrid[-m:m + 1, -m:m + 1].astype(np.float32)
    r, th = np.hypot(xx, yy) / m, np.arctan2(yy, xx)
    rim = .965 + .020 * np.sin(th * 9 + 1) + .012 * np.sin(th * 17)
    a = np.clip((rim - r) * m + .5, 0, 1)
    n = 18
    seg = (th / TAU * n + .06 * np.sin(r * 7)) % 1
    st = [hexc(c) for c in ('#CBE693', '#9BD07A', '#69B26E', '#45926A')]
    side = (seg > .5).astype(np.float32)
    t = .30 + .26 * side + .16 * sstep(.35, 1, r) - .22 * (1 - sstep(.0, .34, r))
    tt = np.clip(t, 0, 1) * 3
    i = np.minimum(tt.astype(int), 2)
    S = np.array(st)
    c = S[i] + (S[i + 1] - S[i]) * (tt - i)[..., None]
    dv = np.minimum(seg, 1 - seg) * TAU / n * r
    c = c + (hexc('#E3F2B8') - c) * (np.clip((.0125 * (1.25 - r) - dv) * m + .5, 0, 1) * .9)[..., None]
    fk = np.abs(np.abs(seg - .5) * 2 - (1 - sstep(.55, 1.0, r) * .55)) * TAU / n * r * .5
    c = c + (hexc('#D4EBA4') - c) * (np.clip((.006 - fk) * m + .5, 0, 1) * .7 * (r > .56))[..., None]
    c = c + (hexc('#F0F6CC') - c) * np.clip((.055 - r) * m + .5, 0, 1)[..., None]
    c = c + (hexc('#2F7A5E') - c) * ((1 - np.clip((rim - r) * m / (3 * SS), 0, 1)) * .65)[..., None]
    c = c + (hexc('#DDF0AC') - c) * (np.clip(1 - np.abs(rim - .035 - r) / .012, 0, 1) * .5)[..., None]
    cv.over(c, a, W / 2, H / 2)
    return cv.done()


def cell_monstera(rng, W, H):
    """龟背竹单叶：心形带裂口。根在底边中点。"""
    cv = Canvas(W, H)
    mx, my = W * SS // 2, H * SS // 2
    yy, xx = np.mgrid[-my:my, -mx:mx].astype(np.float32)
    L = (H - 14) * SS
    x, y = (my - 7 * SS - yy) / L, xx / L
    half = .47 * np.clip(np.sin(np.clip(x, 0, 1) ** .74 * np.pi), 0, 1) ** .72 * (1.08 - .30 * x)
    s = np.abs(y)
    k = (x - s * .55) * 6.2
    cut = (np.abs(k % 1 - .5) < .12) & (s > .17) & (x > .14) & (x < .93)
    d = (half - s) * L
    a = np.where(cut, 0, np.clip(d / 1.3 + .5, 0, 1))
    st = [hexc(c) for c in ('#A9DA79', '#6DBA67', '#3F955C', '#2C7454')]
    t = np.where(y > 0, .28, .50)
    c = np.array(st)[1] * (1 - t[..., None]) + np.array(st)[2] * t[..., None]
    c = c + (hexc('#CDEB9B') - c) * (np.clip((.014 * (1.1 - x) - s) * L + .5, 0, 1) * .9)[..., None]
    v = np.clip((.004 - np.abs((k + .5) % 1 - .5) / 6.2 * .85) * L + .5, 0, 1)
    c = c + (hexc('#BFE392') - c) * (v * .55)[..., None]
    c = c + (hexc('#235F4C') - c) * ((1 - np.clip(d / (2 * SS), 0, 1)) * .5)[..., None]
    cv.over(c, a.astype(np.float32), W / 2, H / 2)
    return cv.done()


def cell_fern(rng, W, H, n=15, stops=None, L=.42, wd=.15, droop=.55):
    """羽叶（盆栽、散尾葵）：根在底，两侧小叶。"""
    cv = Canvas(W, H)
    stops = stops or GB
    ax = curve((W / 2, H - 4), (W / 2 + rng.normal(0, 4), H * .10), .03, 30)
    cv.stroke(ax, 4.5, 1.8, hexc('#8FA85A'), hexc('#CADB92'))
    for i in range(n):
        f = .10 + .88 * i / (n - 1)
        p = ax[int(f * 29)]
        for s in (-1, 1):
            l = W * L * np.sin(np.clip(f * .80 + .20, 0, 1) * np.pi) ** .55 * rng.uniform(.93, 1.05) + 8
            ang = -np.pi / 2 + s * lerp(1.15, .45, f) * (1 + droop * .2)
            l = min(l, (W / 2 - 6) / max(abs(np.cos(ang)), .3), (p[1] - 5) / max(-np.sin(ang), .15))
            put_leaf(cv, *p, leaf(rng, l, wd, ang, pal_leaf(stops, .22 + .30 * (1 - f) + rng.normal(0, .06)), a_=.5, b_=.8, bend=s * .16, veins=0))
    return cv.done()


def cell_olive(rng, W, H):
    return cell_leaves(rng, W, H, OL, .06, 15, 52, per=(5, 7), leafW=.15, veins=0, rib=.02, a_=.5, b_=.7, twig=hexc('#8B7B68'), holes=0, under=1.6)


# ------------------------------------------------------------------ 图集
# 远景格由哪些近景格拼成：等近景格画完再画
# 远景格的零件：(上半团用的近景格, 下半团用的近景格)。上浅下深，一张片子自己就有一团的体积
FAR = {'sk_f1': (('sk_a2', 'sk_a3', 'sk_a5', 'sk_a6'), ('sk_a2', 'sk_b1', 'sk_b2', 'sk_b3')), 'sk_f2': (('sk_a2', 'sk_a5', 'sk_b1', 'sk_b2'), ('sk_b1', 'sk_b3', 'sk_c1', 'sk_c2')),
       'sk_f3': (('sk_b1', 'sk_b2', 'sk_b3', 'sk_b4'), ('sk_c1', 'sk_c2', 'sk_c3', 'sk_c4')), 'mp_f': (('mp_1',), ('mp_1', 'mp_2')),
       'ga_f1': (('ga_1',), ('ga_1', 'ga_2')), 'ga_f2': (('ga_1', 'ga_2'), ('ga_2', 'ga_d')), 'gb_f1': (('gb_1',), ('gb_1', 'gb_2')), 'gb_f2': (('gb_1', 'gb_2'), ('gb_2',)),
       'gk_f': (('gk_1',), ('gk_1', 'gk_2')), 'pn_f': (('pn_1',), ('pn_1', 'pn_2')), 'wl_f': (('wl_1', 'wl_2'), ('wl_3', 'wl_4')), 'bm_f': (('bm_1',), ())}


def paint_cell(job):
    name, src = job
    _, _, _, W, H = CELLS[name]
    rng = np.random.default_rng(seed_of(name))
    f = {
        **{n: (lambda: cell_far(rng, W, H, src)) for n in ('sk_f1', 'sk_f2', 'sk_f3')}, 'mp_f': lambda: cell_far(rng, W, H, src, 30, .165, (1., .97, .98), (.90, .74, .80)),
        **{n: (lambda: cell_far(rng, W, H, src, 34, .15, (.94, .97, .98), (.70, .84, .86))) for n in ('ga_f1', 'ga_f2')},
        **{n: (lambda: cell_far(rng, W, H, src, 34, .15, (.85, .92, .93), (.68, .82, .85))) for n in ('gb_f1', 'gb_f2')},
        'gk_f': lambda: cell_far(rng, W, H, src, 32, .168, (.97, .97, .92), (.82, .82, .70)), 'pn_f': lambda: cell_far(rng, W, H, src, 40, .135, (.90, .95, .96), (.72, .84, .85), (1.22, 1.14, 1.04)),
        'wl_f': lambda: cell_far_willow(rng, W, H, src), 'bm_f': lambda: cell_far_bamboo(rng, W, H, src),
        **{f'sk_{g}{i}': (lambda t=t, i=i: cell_spray(rng, W, H, t + .02 * (i % 3), i)) for g, k, t in (('a', 6, -.02), ('b', 4, .22), ('c', 4, .50)) for i in range(1, k + 1)},
        'sk_s1': lambda: cell_sprig(rng, W, H, .04), 'sk_s2': lambda: cell_sprig(rng, W, H, .16),
        'az_1': lambda: cell_flowerball(rng, W, H, azalea, 31, BU), 'az_2': lambda: cell_flowerball(rng, W, H, azalea, 27, BU),
        'mp_1': lambda: cell_single_leaves(rng, W, H, MP, .04, 27, 104, draw_maple, hexc('#7A4A48'), tint=np.array([.74, .48, .58], np.float32)),
        'mp_2': lambda: cell_single_leaves(rng, W, H, MP, .28, 29, 100, draw_maple, hexc('#7A4A48'), tint=np.array([.74, .48, .58], np.float32)),
        'ws_1': lambda: cell_wisteria(rng, W, H), 'ws_2': lambda: cell_wisteria(rng, W, H),
        'ws_l': lambda: cell_wisteria_leaf(rng, W, H), 'tl_1': lambda: cell_tulip_leaves(rng, W, H),
        'gr_1': lambda: cell_flowerball(rng, W, H, geranium, 23, BU),
        'fb_1': lambda: cell_carpet(rng, W, H, [nemophila, daisy], (30, 40), 46, BU),
        'fb_2': lambda: cell_carpet(rng, W, H, [daisy, nemophila], (28, 38), 40, BU),
        'tu_1': lambda: cell_tulip(rng, W, H, ('#FF9DB6', '#F26A90', '#CF4674')),
        'tu_2': lambda: cell_tulip(rng, W, H, ('#FFE07A', '#FBBF48', '#E0903A')),
        'tu_3': lambda: cell_tulip(rng, W, H, ('#FFF8F2', '#F6DDE4', '#D9AEC4')),
        'lo_1': lambda: cell_lotus_petal(rng, W, H, False), 'lo_2': lambda: cell_lotus_petal(rng, W, H, True),
        'lo_c': lambda: cell_lotus_core(rng, W, H),
        'da_1': lambda: cell_single(rng, W, H, daisy), 'nm_1': lambda: cell_single(rng, W, H, nemophila),
        'bl_a': lambda: cell_blade(rng, W, H, BU),
        'ga_1': lambda: cell_leaves(rng, W, H, GA, .02, 25, 66), 'ga_2': lambda: cell_leaves(rng, W, H, GA, .10, 24, 69),
        'ga_d': lambda: cell_leaves(rng, W, H, GA, .44, 29, 66, bay=.08),
        'gb_1': lambda: cell_leaves(rng, W, H, GB, .02, 29, 62, leafW=.215, a_=.55, b_=.95, serr=.16),
        'gb_2': lambda: cell_leaves(rng, W, H, GB, .18, 29, 63, leafW=.215, a_=.55, b_=.95, serr=.16),
        'gk_1': lambda: cell_leaves(rng, W, H, GK, .03, 24, 74, per=(4, 6), draw=draw_ginkgo, under=0., holes=1),
        'gk_2': lambda: cell_leaves(rng, W, H, GK, .22, 26, 74, per=(4, 6), draw=draw_ginkgo, under=0., holes=1),
        'pn_1': lambda: cell_pine(rng, W, H, .12), 'pn_2': lambda: cell_pine(rng, W, H, .28, 18),
        'bm_1': lambda: cell_bamboo(rng, W, H, .06),
        'bu_1': lambda: cell_leaves(rng, W, H, BU, .06, 52, 45, per=(5, 7), leafW=.29, bay=.08, under=1.2),
        'wl_1': lambda: cell_willow(rng, W, H, .05), 'wl_2': lambda: cell_willow(rng, W, H, .14),
        'wl_3': lambda: cell_willow(rng, W, H, .22), 'wl_4': lambda: cell_willow(rng, W, H, .10),
        'iv_1': lambda: cell_single_leaves(rng, W, H, IV, .06, 25, 96, draw_ivy, hexc('#7B6A4E'), down=1.2),
        'lp_1': lambda: cell_lotus_pad(rng, W, H), 'ol_1': lambda: cell_olive(rng, W, H), 'mo_1': lambda: cell_monstera(rng, W, H),
        'gs_1': lambda: cell_blade(rng, W, H, [hexc(c) for c in ('#DDF08E', '#A9DB6C', '#74BE5C', '#4C9A52')]),
        'gs_2': lambda: cell_blade(rng, W, H, [hexc(c) for c in ('#C3E88A', '#8BCB68', '#5DAA5A', '#3F8A52')]),
        'iv_2': lambda: cell_single_leaves(rng, W, H, IV, .34, 13, 76, draw_ivy, hexc('#7B6A4E'), down=1.2),
        'fr_a': lambda: cell_fern(rng, W, H), 'iv_s': lambda: cell_ivy_shoot(rng, W, H),
    }[name]()
    return name, f


def bleed(cell):
    """透明处填色：贴边 6 像素用最近的实色，再远用整格平均色；mip 缩小后不发黑。"""
    a = cell[..., 3]
    solid = a > .35
    if solid.all():
        return cell
    d, (iy, ix) = ndi.distance_transform_edt(~solid, return_indices=True)
    near = cell[iy, ix, :3]
    avg = cell[solid][:, :3].mean(0)
    k = np.clip((d - 5) / 3, 0, 1)[..., None]
    out = cell.copy()
    fill = near + (avg - near) * k
    out[..., :3] = np.where(solid[..., None], cell[..., :3], fill)
    return out


def atlases(outdir, procs=4, only=None):
    import multiprocessing as mp
    # 调试时设 PLANTS_CELL_CACHE 目录，只重画 only 里的格子，其余读缓存；正式构建不设，全部重画
    cache = os.environ.get('PLANTS_CELL_CACHE')
    done = {}
    if cache:
        Path(cache).mkdir(parents=True, exist_ok=True)
        if only is not None:
            done = {n: np.load(Path(cache) / f'{n}.npy') for n in CELLS if n not in only and (Path(cache) / f'{n}.npy').exists()}
    names = [n for n in CELLS if n not in done]
    names.sort(key=lambda n: -CELLS[n][3] * CELLS[n][4])
    with mp.get_context('spawn').Pool(min(procs, max(1, len(names)))) as pool:
        for far in (False, True):
            for n, c in pool.imap_unordered(paint_cell, [(n, [[done[q] for q in g] for g in FAR.get(n, ())]) for n in names if (n in FAR) == far]):
                done[n] = c.astype(np.float32)
                if cache:
                    np.save(Path(cache) / f'{n}.npy', done[n])
    stats = {}
    for key in 'ab':
        im = np.zeros((ATLAS, ATLAS, 4), np.float32)
        im[..., :3] = hexc('#F3C6D6') if key == 'a' else hexc('#7DB864')
        for n, (at, x, y, w, h) in CELLS.items():
            if at != key or n not in done:
                continue
            c = bleed(done[n])
            im[y:y + h, x:x + w] = c
            s = c[..., 3] > .5
            stats[n] = dict(cover=round(float(s.mean()), 3), mean='#%02X%02X%02X' % tuple(int(v * 255 + .5) for v in c[s][:, :3].mean(0)))
        Image.fromarray((np.clip(im, 0, 1) * 255 + .5).astype(np.uint8), 'RGBA').save(Path(outdir) / f'plants_{key}.png', optimize=True)
    return stats


# ------------------------------------------------------------------ 树皮
def fnoise(shape, sx, sy, rng):
    """周期高斯噪声：两个方向都无缝。"""
    F = np.fft.rfft2(rng.standard_normal(shape))
    ky, kx = np.fft.fftfreq(shape[0])[:, None], np.fft.rfftfreq(shape[1])[None, :]
    out = np.fft.irfft2(F * np.exp(-2 * np.pi ** 2 * ((sx * kx) ** 2 + (sy * ky) ** 2)), shape)
    return ((out - out.mean()) / out.std()).astype(np.float32)


def edge(f, t, w):
    return np.clip((f - t) / w + .5, 0, 1)[..., None]


def bark_strip(kind, H):
    """返回 H×BARK_W×3，U 横向沿枝、V 纵向绕圈。大色块用阈值切出来，边缘干净。"""
    k = 2
    rng = np.random.default_rng(seed_of('bark_' + kind))
    h, w = H, BARK_W
    if kind == 'sakura':
        c = np.broadcast_to(hexc('#A27B7C'), (h, w, 3)).copy()
        f = fnoise((h, w), 70 * k, 13 * k, rng)
        c = lerp(c, hexc('#856569'), edge(-f, .35, .05)); c = lerp(c, hexc('#6E525C'), edge(-f, 1.15, .05))
        c = lerp(c, hexc('#BE9890'), edge(f, .62, .05)); c = lerp(c, hexc('#DAB7AB'), edge(f, 1.45, .05))
        g = fnoise((h, w), 34 * k, 5 * k, rng)
        c = lerp(c, hexc('#614853'), edge(.055 - np.abs(g), 0, .03) * edge(f, -.4, .8))
        # 皮孔：绕着树干的短横纹
        im, hi = Image.new('L', (w, h), 0), Image.new('L', (w, h), 0)
        d1, d2 = ImageDraw.Draw(im), ImageDraw.Draw(hi)
        for _ in range(120):
            x, y, l, t = rng.integers(w), rng.integers(h), rng.uniform(10, 34) * k, rng.uniform(1.6, 3.2) * k
            for oy in (-h, 0, h):
                for ox in (-w, 0, w):
                    d1.ellipse((x + ox - t, y + oy - l / 2, x + ox + t, y + oy + l / 2), fill=255)
                    d2.ellipse((x + ox - t * 1.9, y + oy - l * .46, x + ox - t * .2, y + oy + l * .46), fill=255)
        c = lerp(c, hexc('#694E58'), (np.asarray(im, np.float32) / 255)[..., None] * .85)
        c = lerp(c, hexc('#E8C9BF'), (np.asarray(hi, np.float32) / 255)[..., None] * .75)
    elif kind == 'brown':
        c = np.broadcast_to(hexc('#A37C5C'), (h, w, 3)).copy()
        f = fnoise((h, w), 90 * k, 9 * k, rng)
        c = lerp(c, hexc('#8A6550'), edge(-f, .25, .05)); c = lerp(c, hexc('#725048'), edge(-f, 1.1, .05))
        c = lerp(c, hexc('#BC9670'), edge(f, .7, .05)); c = lerp(c, hexc('#D0AE86'), edge(f, 1.5, .05))
        g = fnoise((h, w), 60 * k, 6 * k, rng)
        c = lerp(c, hexc('#5E4040'), edge(.075 - np.abs(g), 0, .035))
        c = lerp(c, hexc('#D9BA93'), edge(.05 - np.abs(np.roll(g, 3 * k, 0)), 0, .03) * edge(f, 0, .5) * .7)
    elif kind == 'pine':
        c = np.zeros((h, w, 3), np.float32)
        n = 120
        px, py = rng.uniform(0, w, n), rng.uniform(0, h, n)
        warp = fnoise((h, w), 16 * k, 10 * k, rng) * 5 * k
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        d1, d2, idx = np.full((h, w), 1e9, np.float32), np.full((h, w), 1e9, np.float32), np.zeros((h, w), int)
        for i in range(n):
            dx = np.abs(xx + warp - px[i]); dx = np.minimum(dx, w - dx) * .46
            dy = np.abs(yy + warp * .5 - py[i]); dy = np.minimum(dy, h - dy)
            d = np.hypot(dx, dy)
            m = d < d1
            d2 = np.where(m, d1, np.minimum(d2, d)); idx = np.where(m, i, idx); d1 = np.where(m, d, d1)
        tones = np.array([hexc(s) for s in ('#B87A58', '#A86A50', '#C78C66', '#97604E', '#B4745A')])
        c = tones[rng.integers(0, 5, n)][idx]
        gap = d2 - d1
        c = lerp(c, hexc('#DBA981'), edge(-np.abs(gap - 11 * k), -2.4 * k, 1.2 * k) * (yy < py[idx])[..., None] * .65)
        c = lerp(c, hexc('#5E3D40'), edge(5.2 * k - gap, 0, 1.6 * k))
        f = fnoise((h, w), 26 * k, 7 * k, rng)
        c = lerp(c, c * .86, edge(-f, .7, .06))
    elif kind == 'bamboo':
        u = (np.arange(w) / w * 4) % 1
        f = fnoise((h, w), 120 * k, 5 * k, rng)
        t = np.clip(.55 + .30 * (u[None, :] - .5) + 0 * f, 0, 1)[..., None]
        c = lerp(hexc('#A9CF76'), hexc('#7FB45F'), t)
        c = lerp(c, hexc('#C3DE8C'), edge(f, 1.0, .06) * .8); c = lerp(c, hexc('#6BA156'), edge(-f, 1.0, .06) * .8)
        nd = np.minimum(u, 1 - u)[None, :] * w / 4
        nd = np.broadcast_to(nd, (h, w))
        c = lerp(c, hexc('#E6EFC4'), edge(9 * k - nd, 0, 1.5 * k) * .9)
        c = lerp(c, hexc('#5C8A4C'), edge(2.6 * k - nd, 0, 1.2 * k))
    else:
        c = np.zeros((h, w, 3), np.float32)
        cw = w // 8
        yy, xx = np.mgrid[0:h, 0:cw].astype(np.float32)
        v = yy / h
        def put(i, a): c[:, i * cw:(i + 1) * cw] = a
        f = fnoise((h, cw), 20 * k, 6 * k, rng)
        base = lerp(hexc('#E39A72'), hexc('#CF7E5C'), edge(f, .4, .06))
        base = lerp(base, hexc('#F3B791'), edge(.10 - np.abs(v - .16), 0, .01) * .7); put(0, base)
        base = lerp(hexc('#FBF7EF'), hexc('#ECE4DA'), edge(f, .8, .06))
        base = lerp(base, hexc('#8FB9DE'), edge(.045 - np.abs(v - .20), 0, .01)); put(1, base)
        base = lerp(hexc('#A9C9E2'), hexc('#8FB4D4'), edge(f, .3, .06)); put(2, lerp(base, hexc('#D6E8F4'), edge(.035 - np.abs(v - .2), 0, .01)))
        base = np.broadcast_to(hexc('#7A5A4B'), (h, cw, 3)).copy()
        g = fnoise((h, cw), 3.2 * k, 3.2 * k, rng)
        base = lerp(base, hexc('#5F443E'), edge(-g, .5, .15)); put(3, lerp(base, hexc('#9A7762'), edge(g, 1.2, .15)))
        g = fnoise((h, cw), 40 * k, 3.4 * k, rng)
        base = lerp(hexc('#D6AE7E'), hexc('#C0935F'), edge(g, .3, .08)); put(4, lerp(base, hexc('#A67B50'), edge(.06 - np.abs(g), 0, .05) * .7))
        s = np.sin((xx + yy * 1.2) / (5.2 * k)); put(5, lerp(hexc('#EBD9B0'), hexc('#C9AE7E'), edge(s, .1, .3)))
        put(6, lerp(hexc('#9CC46A'), hexc('#7FAE5A'), edge(g, 0, .1)))
        put(7, lerp(hexc('#C9CCD6'), hexc('#B3B8C6'), edge(f, .2, .06)))
    return ndi.gaussian_filter(c, (.6, .6, 0), mode='wrap')


def bark(outdir):
    im = np.zeros((BARK_H, BARK_W, 3), np.float32)
    for kind, (y, h) in BARK.items():
        p = BARK_PAD
        s = bark_strip(kind, h - 2 * p)
        im[y:y + h] = np.concatenate([s[-p:], s, s[:p]]) if kind != 'misc' else np.concatenate([s[:1].repeat(p, 0), s, s[-1:].repeat(p, 0)])
    Image.fromarray((np.clip(im, 0, 1) * 255 + .5).astype(np.uint8), 'RGB').save(Path(outdir) / 'plants_bark.png', optimize=True)


if __name__ == '__main__':
    import json, time
    t0 = time.time()
    out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
    only = sys.argv[2].split(',') if len(sys.argv) > 2 else None
    st = atlases(out, only=only)
    bark(out)
    (out / 'cells.json').write_text(json.dumps(st, indent=1))
    print('paint', round(time.time() - t0, 1), 's')
