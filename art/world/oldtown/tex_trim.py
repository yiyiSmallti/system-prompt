"""条带贴图：墙、木、瓦、地面，以及色板、灯、水、玻璃。横向都能无缝平铺。"""
import math
import numpy as np
from PIL import Image
from art2d import Art, noise, voronoi, smoothstep, rgb, mix, lit

PALETTE = dict(
    white='#F8F3E8', offwhite='#EDE3D0', cream='#F1E2C4', grey1='#CDD0D8', grey2='#A3A9B8', grey3='#747C90', dark='#4A4F66', black='#302F42', steel='#C6D0DA', steel2='#9CA9BA',
    iron='#616679', rust='#AE6A48', brass='#DDB050', copper='#D08250', gold='#F0C45C', red='#DB4C40', red2='#B83B34', crimson='#9E3240', lacquer='#C64233', pink='#F3B2C3', sakura='#F6C6D6',
    coral='#F0836C', orange='#F19045', amber='#F6B552', yellow='#F8D45E', lemon='#FAE892', green='#54A368', leaf='#74B862', moss='#84A062', olive='#929A54', mint='#AEDFC5', term='#3FBF7F',
    teal='#45A19D', dkgreen='#3B6855', sky='#9CC8EE', blue='#5189CC', navy='#304478', indigo='#3C4D88', ice='#D3E9F5', purple='#8062AC', violet='#AE91D4', plum='#5F457C',
    wood='#B07C52', wood2='#92623F', wood3='#734E38', dkwood='#563D38', tan='#D8AF7C', straw='#E3C88C', paper='#F2E4C3', card='#D2A97A', terra='#CD7753', clay='#BA7050',
    noodle='#F2D384', egg='#FCECB8', yolk='#F7AE42', meat='#AB6040', meat2='#CC8152', char='#604036', chicken='#DE9646', shrimp='#F4A07A', potato='#93526A', potatoin='#F4B854', tofu='#FCF7E8',
    syrup='#C06A34', nori='#374E44', scallion='#92C562', sauce='#613428', broth='#DC9246', broth2='#96442A', matcha='#A3C064', berry='#C84364', melon='#F4775F', mango='#FBC04A',
    pcb='#35845F', pcb2='#296A50', chip='#343648', pin='#EABE54', fan='#40465A', stone1='#D3CCC2', stone2='#BAB4B0', stone3='#9B969C', stone4='#7F7B88', soil='#A1836A', glassy='#C4E6F0',
    whale='#5F7FB8', hide='#E9A25C', plastic='#5AA0D8', tarp='#4E86C0', mosq='#8FA3B4', skin='#F6D2B4', hair='#4A3A48', tile1='#BFD9E2', bone='#F4EAD6', wine='#7E3348', jade='#7FC0A2',
    lav='#C9B8E6', peach='#F8C9A6', denim='#6E8CB8', mustard='#D9A93E', olive2='#6F7A4A', sand='#E4D2AC', night='#3A3A5C', ash='#8B8794', smoke='#DAD8E2', lid='#D9E2EA')
PNAMES = list(PALETTE)
LAMPS = dict(warm='#FFE2A6', bulb='#FFF2CE', orange='#FFB662', red='#FF7354', pink='#FFA6CE', purple='#C09AFF', cyan='#8AE9FF', blue='#7DB2FF', green='#7CF2B0', white='#F6FAFF', ember='#FF8038', yellow='#FFDC66',
             lred='#F4573E', lcream='#FFEFC9', lorange='#FFA048', magenta='#FF7AC0')
LNAMES = list(LAMPS)


def to_im(a): return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), 'RGB')


def tint(base, k):
    """k 为明度系数场；变暗时偏紫，变亮时偏暖。"""
    b = np.array(rgb(base), float)[None, None]; k = k[..., None]; d = np.clip(1 - k, 0, 1); u = np.clip(k - 1, 0, 1)
    return b * k + d * np.array([10, -4, 26.]) + u * np.array([20, 14, -6.])


# ---------------------------------------------------------------- 墙
def plaster(w, h, base, seed, patches=1, wash='#A9B59A'):
    y = 1 - np.arange(h)[:, None] / (h - 1); rng = np.random.default_rng(seed)
    n = noise(h, w, 9, 90, seed) * .6 + noise(h, w, 3, 30, seed + 1) * .5
    k = 1 + .022 * np.round(np.clip(n * 1.8, -1, 1) * 2) / 2
    k = k * (1 - .13 * np.exp(-y / .05)) * (1 - .05 * np.exp(-(1 - y) / .05)); k = np.broadcast_to(k, (h, w)).copy()
    a = tint(base, k); m = (np.exp(-y / .07) * .34 * (1 + .6 * noise(h, w, 4, 40, seed + 2)))[..., None]; a = a * (1 - m) + np.array(rgb(wash), float) * m
    art = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), 'RGB').convert('RGBA'); c = Art(w, h); c.im = art.resize((w * 2, h * 2), Image.BICUBIC)
    from PIL import ImageDraw
    c.d = ImageDraw.Draw(c.im)
    for i in range(patches):                               # 掉皮露砖
        x = rng.uniform(80, w - 160); yy = h * rng.uniform(.66, .86); W = rng.uniform(50, 84); H = rng.uniform(9, 15); t = np.linspace(0, 2 * np.pi, 15)[:-1]; r = rng.uniform(.72, 1.1, 14)
        pts = [(x + W / 2 * math.cos(q) * s, yy + H * math.sin(q) * s) for q, s in zip(t, r)]
        c.poly([(p[0], p[1] + 1.6) for p in pts], lit(base, .5)); c.poly(pts, '#B98B78')
        for r_ in range(-3, 4):
            Y = yy + r_ * 5.4
            for q in range(-4, 5):
                X = x + q * 17 + (r_ % 2) * 8
                if ((X - x) / (W / 2 * .78)) ** 2 + ((Y - yy) / (H * .72)) ** 2 < 1: c.rect(X - 7.6, Y - 2, X + 7.6, Y + 2, mix('#C77B62', '#D9977E', rng.random()))
    for i in range(4):                                     # 裂纹
        x, yy = rng.uniform(40, w - 80), h * rng.uniform(.1, .5); p = [(x, yy)]
        for _ in range(5): x += rng.uniform(-10, 16); yy += rng.uniform(2, 7); p.append((x, yy))
        c.line(p, lit(base, -.24), .8)
    return np.asarray(c.out().convert('RGB')).astype(float)


def bricks(w, h, rows, bw, base, alt, mortar, seed):
    rh = h / rows; y, x = np.mgrid[0:h, 0:w].astype(float); r = np.floor(y / rh).astype(int); fy = y / rh - r; xs = x + (r % 2) * bw / 2; c = np.floor(xs / bw).astype(int) % (w // bw); fx = xs / bw - np.floor(xs / bw)
    t = np.random.default_rng(seed).random((rows, w // bw)); v = t[r, c]; B = np.array(rgb(base), float); A = np.array(rgb(alt), float); a = B + (A - B) * (np.round(v * 4) / 4)[..., None]
    a *= (1 + .05 * noise(h, w, 2, 9, seed))[..., None]; top = fy < 2.2 / rh; bot = fy > 1 - 3.0 / rh; a = np.where((top & ~bot)[..., None], a * 1.09 + 6, a)
    m = (fy > 1 - 1.7 / rh) | (fx > 1 - 1.8 / bw); sh = (fy > 1 - 3.1 / rh) & ~m; a = np.where(sh[..., None], a * .88, a); return np.where(m[..., None], np.array(rgb(mortar), float), a)


def stones(w, h, cell, base, seed, joint=4.0, aniso=1.25, dark='#6C6478', moss=0.):
    ny = max(2, int(round(h / cell))); nx = int(round(w / (cell * aniso))); rng = np.random.default_rng(seed); p = []
    for j in range(ny):
        for i in range(nx): p.append(((i + .5 * (j % 2) + rng.uniform(-.28, .28) + .25) * w / nx % w, (j + .5 + rng.uniform(-.2, .2)) * h / ny))
    idx, d, off = voronoi(h, w, p, metric=(1 / aniso, 1.)); t = rng.random(len(p)); tone = t[idx]; pal = [mix(base, '#8D86A0', .22), base, mix(base, '#FFF6E2', .25), mix(base, '#B79F86', .30), mix(base, '#9FB0A4', .25)]
    a = np.array([rgb(c) for c in pal], float)[(tone * 4.999).astype(int)]; g = off[..., 1] / (h / ny); a = a * (1.06 - .22 * np.clip(g + .3, -.4, .9))[..., None]
    a *= (1 + .035 * noise(h, w, 3, 6, seed + 5))[..., None]; e = smoothstep(joint * .55, joint * 1.05, d); hi = (d < joint * 2.1) & (off[..., 1] < 0); a = np.where(hi[..., None], a * 1.05 + 7, a)
    if moss: m = (np.clip(noise(h, w, 10, 22, seed + 8) - .1, 0, 1) * moss * (d < joint * 3.2))[..., None]; a = a * (1 - m) + np.array([128, 158, 98.]) * m
    return a * e[..., None] + np.array(rgb(dark), float) * (1 - e[..., None])


def wall_sheet():
    W = 2048; L = [('cream', 3., 200), ('white', 3., 200), ('blue', 3., 200), ('peach', 3., 200), ('sage', 3., 200), ('brick', 1.5, 192), ('gbrick', 1.5, 192), ('rubble', 2.5, 320), ('ashlar', 1., 128), ('tile', 1., 112), ('concrete', 1., 104)]
    col = dict(cream='#F4E6CA', white='#F7F4EE', blue='#CBD8E6', peach='#F2D3BE', sage='#D3DFC8'); out = []
    for i, (n, hm, h) in enumerate(L):
        if n in col: a = plaster(W, h, col[n], 11 + i * 7, wash='#A8B4A0' if n != 'peach' else '#BE9E98')
        elif n == 'brick': a = bricks(W, h, 16, 32, '#C4705A', '#DB9678', '#E6CDB8', 31)
        elif n == 'gbrick': a = bricks(W, h, 16, 32, '#8F98AC', '#B3BAC8', '#D3D4DA', 37)
        elif n == 'rubble': a = stones(W, h, 50, '#C6BBAE', 41, 3.2, 1.4, '#8A8092', .85)
        elif n == 'ashlar':
            a = bricks(W, h, 3, 128, '#CDC4B8', '#DED6CA', '#8E8496', 43)
        elif n == 'tile':
            y, x = np.mgrid[0:h, 0:W]; s = 16; t = np.random.default_rng(5).random((h // s, W // s)); v = t[y // s, x // s]; a = np.where((v > .86)[..., None], np.array(rgb('#8FBFD0'), float), np.where((v > .4)[..., None], np.array(rgb('#DCECEF'), float), np.array(rgb('#EAF4F4'), float)))
            m = (y % s > s - 2) | (x % s > s - 2); a = np.where((y % s < 3)[..., None], a * 1.03 + 4, a); a = np.where(m[..., None], np.array(rgb('#B9CBD4'), float), a)
        else:
            y, x = np.mgrid[0:h, 0:W]; a = tint('#C9C8CE', 1 + .03 * noise(h, W, 4, 60, 61) + .015 * noise(h, W, 2, 8, 62)); a[h // 2 - 1:h // 2 + 1] *= .88; a[:, ::256] *= .88; a[:, 1::256] *= .9; a[:4] = a[:4] * 1.05 + 5
        out.append((n, hm, h, a))
    return stack(out, W, 16.)


def stack(out, W, ulen):
    H = sum(o[2] for o in out); P = 1
    while P < H: P *= 2
    im = np.zeros((P, W, 3)); y = 0; r = {}; ins = 2.5
    for n, hm, h, a in out: im[y:y + h] = a; r[n] = (1 - (y + h - ins) / P, 1 - (y + ins) / P, hm, ulen); y += h
    if y < P: im[y:] = im[y - 1]
    return to_im(im), r


# ---------------------------------------------------------------- 木与金属板
def grain(h, w, base, seed, amp=.06, sx=70, sy=1.6):
    n = noise(h, w, sy, sx, seed); m = noise(h, w, sy * 3, sx * 2, seed + 1); return tint(base, 1 + amp * np.clip(n * 2.2, -1, 1) + amp * .8 * m)


def siding(w, h, n, base, seed):
    a = np.zeros((h, w, 3)); b = h // n; rng = np.random.default_rng(seed)
    for i in range(n):
        y0 = i * b; s = grain(b, w, mix(base, lit(base, .3 if rng.random() > .5 else -.12), rng.uniform(0, .6)), seed + i * 3); yy = np.arange(b)[:, None, None] / b; s = s * (.86 + .2 * smoothstep(0, .3, yy)); s[-4:-1] = s[-4:-1] * 1.08 + 8; s[-1:] *= .55; s[:3] *= .78
        x = int(rng.uniform(0, w / 2))
        while x < w: s[:, x:x + 2] *= .62; s[:, x + 2:x + 4] = s[:, x + 2:x + 4] * 1.06 + 5; x += int(rng.uniform(500, 900))
        a[y0:y0 + b] = s
    return a


def vplanks(w, h, bw, base, seed, gap=3):
    a = np.zeros((h, w, 3)); rng = np.random.default_rng(seed); n = noise(w, h, 1.6, 60, seed).T; n2 = noise(w, h, 5, 80, seed + 3).T
    for i in range(w // bw):
        c = mix(base, lit(base, .4) if rng.random() > .5 else lit(base, -.25), rng.uniform(0, .7)); a[:, i * bw:(i + 1) * bw] = tint(c, 1 + .07 * np.clip(n[:, i * bw:(i + 1) * bw] * 2.2, -1, 1) + .05 * n2[:, i * bw:(i + 1) * bw]); a[:, i * bw:i * bw + gap] *= .50; a[:, i * bw + gap:i * bw + gap + 3] = a[:, i * bw + gap:i * bw + gap + 3] * 1.06 + 8
    y = np.arange(h)[:, None, None] / h; return a * (1 - .14 * smoothstep(.86, 1, y)) * (1 - .10 * (1 - smoothstep(0, .06, y)))


def beam(w, h, base, seed):
    a = grain(h, w, base, seed, .055); y = np.arange(h)[:, None, None] / h; a = a * (1.03 - .10 * y); a[:4] = a[:4] * 1.08 + 10; a[-3:] *= .82; rng = np.random.default_rng(seed)
    for _ in range(5):
        x, yy = rng.integers(40, w - 40), rng.integers(h // 4, 3 * h // 4); Y, X = np.mgrid[0:h, 0:w]; e = ((X - x) / 11.) ** 2 + ((Y - yy) / 5.) ** 2; a[e < 1] *= .80
    return a


def wood_sheet():
    W = 2048; out = [('dark', 1., 256, siding(W, 256, 4, '#7E5A48', 1)), ('warm', 1., 256, siding(W, 256, 4, '#C08E60', 9)), ('plank', 2., 320, vplanks(W, 320, 64, '#A98D78', 17))]
    for i, (n, c) in enumerate(dict(beam_d='#6A4A40', beam_w='#A87650', beam_l='#D8B384', beam_r='#C4473A', beam_g='#5E927C', beam_n='#4B6090').items()): out.append((n, .3, 64, beam(W, 64, c, 50 + i)))
    a = np.zeros((160, W, 3)); g = siding(W, 160, 4, '#CFA474', 71); out.append(('crate', .6, 160, g))
    h = 128; a = np.zeros((h, W, 3)); rng = np.random.default_rng(3); x = np.arange(W); u = (x % 32) / 32.; sh = .72 + .42 * np.sin(np.clip(u, 0, 1) * np.pi) ** .7; b = np.array(rgb('#C9BE78'), float)
    for i in range(W // 32):
        c = np.array(mix('#CFC07A', '#A9B06C', rng.random()), float); a[:, i * 32:(i + 1) * 32] = c * sh[i * 32:(i + 1) * 32][None, :, None]
        for k in range(3): yy = int((k + rng.random()) * h / 3); a[max(0, yy - 1):yy + 2, i * 32:(i + 1) * 32] *= .72; a[yy + 2:yy + 4, i * 32:(i + 1) * 32] *= 1.08
    out.append(('bamboo', 1.2, h, a))
    h = 160; a = vplanks(W, h, 32, '#C49A70', 81, 2) * .92; x = np.arange(W) % 128; r = (x < 26); a[:, r] = grain(h, W, '#9A6E4C', 83)[:, r] * 1.0; a[:, x < 3] *= 1.18; a[:, (x >= 26) & (x < 34)] *= .74; out.append(('soffit', .9, h, a))
    h = 160; y = np.arange(h); p = (y % 10) / 10.; a = np.broadcast_to((np.array(rgb('#C3CCD8'), float)[None, None] * (.84 + .24 * np.sin(p * np.pi))[:, None, None]), (h, W, 3)).copy(); a *= (1 + .02 * noise(h, W, 6, 120, 91))[..., None]; a[p > .86] *= .82; out.append(('shutter', 1.2, h, a))
    for i, (n, c, hh) in enumerate([('tin_b', '#93A9C0', 75), ('tin_r', '#C2795F', 75), ('tin_g', '#86AC96', 74)]):
        x = np.arange(W); s = .86 + .20 * np.sin(x / 16. * 2 * np.pi); a = np.array(rgb(c), float)[None, None] * s[None, :, None] * np.ones((hh, 1, 1)); a *= (1 + .035 * noise(hh, W, 8, 50, 95 + i))[..., None]; y = np.arange(hh)[:, None, None] / hh; a = a * (1.04 - .10 * y); a[-3:] = a[-3:] * .7
        m = (np.clip(noise(hh, W, 10, 30, 99 + i) - .25, 0, 1) * .8)[..., None]; a = a * (1 - m) + np.array(rgb('#B9805E'), float) * m; out.append((n, 1.5, hh, a))
    return stack(out, W, 8.)


# ---------------------------------------------------------------- 瓦（U 从屋脊朝下）
def roof_sheet():
    W = 1024; cols = dict(grey='#7C869A', navy='#4C608C', brick='#C06E54', green='#7C9886'); out = []; p = 128; x = np.arange(W); u = (x % p) / p
    for i, (n, c) in enumerate(cols.items()):
        rng = np.random.default_rng(i); t = rng.uniform(-.06, .06, W // p)[x // p]
        h = 96; v = (np.arange(h) + .5) / h; bow = .10 * (1 - (2 * v - 1) ** 2); uu = (u[None] - bow[:, None]) % 1.; k = .66 + .40 * smoothstep(0, .34, uu) - .03 * smoothstep(.55, .9, uu); k = np.where(uu > .94, 1.16, k) * (.86 + .17 * np.sin(v * np.pi)[:, None]) * (1 + t[None]); out.append((n + '_pan', .3, h, tint(c, k)))
        h = 64; v = (np.arange(h) + .5) / h; k = (.80 + .30 * np.sin(v * np.pi)[:, None]) * np.where(u[None] > .95, .70, np.where(u[None] < .07, 1.12, 1.)) * (1 + t[None] * .6); out.append((n + '_rib', .2, h, tint(c, k)))
        h = 96; v = np.arange(h) / h; k = np.ones((h, W)); q = (v * 4) % 1; k *= (.80 + .28 * smoothstep(0, .35, q))[:, None]; k[(q > .9)] *= .72; s = ((x + (np.floor(v * 4)[:, None] % 2) * 64) % 128) < 3; k = np.where(s, k * .74, k); out.append((n + '_ridge', .35, h, tint(c, k)))
    for i, (n, c) in enumerate(cols.items()):
        rng = np.random.default_rng(20 + i); h = 192; per = h / 2; v = ((np.arange(h) + .5) / per) % 1.; tt = rng.uniform(-.05, .05, (2, W // p)); row = (np.arange(h) // per).astype(int); jt = tt[row][:, x // p]
        pan = v < .56; vp = np.clip(v / .56, 0, 1); vr = np.clip((v - .56) / .44, 0, 1); bow = .10 * (1 - (2 * vp - 1) ** 2); uu = (u[None] - bow[:, None]) % 1.
        kp = (.62 + .36 * smoothstep(0, .34, uu)); kp = np.where(uu > .94, 1.12, kp) * (.70 + .30 * np.sin(vp * np.pi) ** .6)[:, None]
        kr = (.74 + .44 * np.sin(vr * np.pi) ** .8)[:, None] * np.where(u[None] > .95, .74, np.where(u[None] < .07, 1.10, 1.)); k = np.where(pan[:, None], kp, kr) * (1 + jt)
        k = np.where((np.abs(v - .56) < .020)[:, None] | (v < .018)[:, None] | (v > .982)[:, None], .50, k); out.append((n + '_sheet', .68, h, tint(c, k)))
    return stack(out, W, 2.4)


# ---------------------------------------------------------------- 地面
def ground_sheet():
    W = 2048; PPM = W / 12.; out = []
    # 主街：v 从中线 (下) 到路边 (上)，先按中线在上画再翻转
    h = 478; a = np.zeros((h, W, 3)); rng = np.random.default_rng(4); y, x = np.mgrid[0:h, 0:W].astype(float); ym = y / PPM; cw = 102.4; ci = np.floor(x / cw).astype(int); fx = x / cw - ci
    rowb = [0, .62, 1.30, 1.92]; base = np.array(rgb('#DCCFBE'), float); alt = np.array(rgb('#C9BDB6'), float); wm = np.array(rgb('#E9DCC6'), float); t = rng.random((20, 4))
    for r in range(3):
        of = lambda k: 0 if k in (0, 3) else (ci % 2) * .16 * (1 if k == 1 else -1); lo = rowb[r] + of(r); hi = rowb[r + 1] + of(r + 1); m = (ym >= lo) & (ym < hi); v = t[ci % 20, r]; c = np.where((v < .33)[..., None], alt, np.where((v < .75)[..., None], base, wm)); fy = (ym - lo) * PPM; by = (hi - ym) * PPM; ex = np.minimum(fx, 1 - fx) * cw
        e = np.minimum(np.minimum(fy if r else np.full_like(fy, 99), by), ex); c = c * (1 + .03 * noise(h, W, 3, 14, 7 + r))[..., None]; c = np.where(((e < 6) & (fx < .5))[..., None], c * 1.04 + 4, c); c = np.where((e < 2.2)[..., None], np.array(rgb('#8E8094'), float), c); a[m] = c[m]
    m = (ym >= 1.92) & (ym < 2.16); gx = x % 204.8; c = np.full((h, W, 3), rgb('#A79DA4'), float); c = np.where((gx < 3)[..., None], np.array(rgb('#77708A'), float), c); sl = (gx > 40) & (gx < 165) & ((gx % 12) < 6) & (ym > 1.97) & (ym < 2.11); c = np.where(sl[..., None], np.array(rgb('#5A546C'), float), c); c = np.where((np.abs(ym - 1.93) < .012)[..., None], np.array(rgb('#77708A'), float), c); a[m] = c[m]
    cob = stones(W, h, 26, '#C6B9B0', 21, 2.4, 1.15, '#857A90'); m = ym >= 2.16; a[m] = cob[m]; m = np.abs(ym - 2.165) < .014; a[m] = rgb('#77708A'); out.append(('street', 2.8, h, a[::-1]))
    h = 460; a = stones(W, h, 92, '#CFC4B8', 25, 4.4, 1.3, '#877C90', .5); y = np.arange(h)[:, None, None] / h; ed = np.exp(-np.minimum(y, 1 - y) / .05); a = a * (1 - .12 * ed) + np.array([-6, 4, -8.]) * ed; out.append(('alley', 2.7, h, a))
    # 广场环带：扇形铺，两圈小块夹一圈长条
    h = 410; a = np.zeros((h, W, 3)); y, x = np.mgrid[0:h, 0:W].astype(float); cols = [rgb('#E3D3BC'), rgb('#D8C4B4'), rgb('#EADDC8'), rgb('#CDBEB6')]; rows = [0, 34, 100, 166, 232, 298, 364, 410]; wid = [64, 51.2, 51.2, 51.2, 51.2, 51.2, 64]; rng = np.random.default_rng(8)
    for r in range(7):
        m = (y >= rows[r]) & (y < rows[r + 1]); cwid = wid[r]; X = x + (r % 2) * cwid / 2; c = np.floor(X / cwid).astype(int) % int(W / cwid); f = (X / cwid) % 1; tt = rng.random(64); v = np.array(cols, float)[(tt[c] * 3.99).astype(int)] if r not in (0, 6) else np.broadcast_to(np.array(rgb('#B9A8A4'), float), (h, W, 3)) * (1 + .05 * (tt[c] - .5))[..., None]
        fy = y - rows[r]; by = rows[r + 1] - y; ex = np.minimum(f, 1 - f) * cwid; e = np.minimum(np.minimum(fy, by), ex); v = v * (1 + .03 * noise(h, W, 3, 9, 60 + r))[..., None]; v = np.where(((e < 5) & (fy < 6))[..., None], v * 1.04 + 5, v); v = np.where((e < 1.9)[..., None], np.array(rgb('#94869A'), float), v); a[m] = v[m]
    out.append(('plaza', 2.4, h, a))
    h = 342; y, x = np.mgrid[0:h, 0:W].astype(float); rh = 114.; r = np.floor(y / rh).astype(int); bw = 170.667; X = x + (r % 3) * bw * .37; c = np.floor(X / bw).astype(int) % 12; f = (X / bw) % 1; fy = y / rh - r; tt = np.random.default_rng(12).random((4, 12))[r, c]; a = np.array([rgb('#CEC6BC'), rgb('#DAD0C2'), rgb('#C2BBB8'), rgb('#D3CCC6')], float)[(tt * 3.99).astype(int)]
    a = a * (1 + .035 * noise(h, W, 4, 12, 14))[..., None]; e = np.minimum(np.minimum(fy, 1 - fy) * rh, np.minimum(f, 1 - f) * bw); a = np.where(((e < 5.5) & (fy < .5))[..., None], a * 1.04 + 5, a); a = np.where((e < 2.1)[..., None], np.array(rgb('#87808F'), float), a); mm = (np.clip(noise(h, W, 9, 20, 15) - .3, 0, 1) * (e < 8))[..., None]; a = a * (1 - mm) + np.array([134, 160, 104.]) * mm; out.append(('slab', 2., h, a))
    h = 200; n = noise(h, W, 8, 24, 31, True); a = tint('#C6B292', 1 + .05 * np.round(np.clip(n * 2, -1, 1) * 2) / 2); idx, d, off = voronoi(h, W, np.random.default_rng(6).uniform([0, 0], [W, h], (260, 2))); r = np.linalg.norm(off, axis=2); m = r < 3.4; a = np.where(m[..., None], np.array(rgb('#DDCBB2'), float), a); a = np.where(((r >= 3.4) & (r < 4.6) & (off[..., 1] > 0))[..., None], a * .82, a)
    n2 = noise(h, W, 7, 16, 33, True); g = np.clip(n2 + .42, 0, 1) * 2.6; g = np.clip(np.round(g * 3) / 3, 0, 1)[..., None]; gc = np.where((noise(h, W, 3, 9, 35, True) > .15)[..., None], np.array(rgb('#9CC177'), float), np.array(rgb('#8AB36D'), float)); a = a * (1 - g) + gc * g; out.append(('soil', 1.2, h, a))
    h = 100; a = bricks(W, h, 1, 204, '#D2C9BD', '#E0D8CB', '#8E8496', 77); a[:7] = a[:7] * 1.06 + 8; out.append(('step', .6, h, a))
    return stack(out, W, 12.)


# ---------------------------------------------------------------- 色板、灯、水、玻璃
def paint_sheet():
    n = 16; s = 32; a = np.zeros((512, 512, 3)); assert len(PNAMES) <= 256
    for i in range(256):
        c = PALETTE[PNAMES[i]] if i < len(PNAMES) else '#C8C0C8'; k = np.linspace(1.045, .93, s)[:, None]; a[i // n * s:(i // n + 1) * s, i % n * s:(i % n + 1) * s] = tint(c, np.broadcast_to(k, (s, s)))
    return to_im(a)


def lamp_sheet(texts):
    """上排 16 色块，下面是灯笼纸面（绕一圈）。"""
    im = Art(1024, 1024, '#FFE2A6'); r = {}
    for i, n in enumerate(LNAMES): im.rect(i * 64, 0, i * 64 + 64, 64, LAMPS[n]); r[n] = ((i + .2) / 16, 1 - 50 / 1024, (i + .8) / 16, 1 - 14 / 1024)
    y = 72
    for id, (body, fg, txts, f) in texts.items():
        w, h = 504, 128; k = len(r) - 16; X, Y = 4 + (k % 2) * 512, y + (k // 2) * 136; c = Art(w, h, body)
        for q in range(11): yy = 6 + q * (h - 12) / 10; c.line([(0, yy), (w, yy)], lit(body, -.16), 1.3); c.line([(0, yy + 2), (w, yy + 2)], lit(body, .25), 1.)
        for q, t in enumerate(txts * (4 // len(txts))):
            cx = (q + .5) * w / 4
            if len(t) == 1: c.fit(cx - 44, 18, cx + 44, h - 18, t, f, fg)
            else: c.vfit(cx - 26, 10, cx + 26, h - 10, t, f, fg)
        c.grad(.90, 1.0, (0, h * .4)); c.grad(1.0, .84, (h * .6, h)); im.paste(c, X, Y); r[id] = ((X + 1) / 1024, 1 - (Y + h - 2) / 1024, (X + w - 1) / 1024, 1 - (Y + 2) / 1024)
    return im.out().convert('RGB'), r


def water_sheet():
    s = 512; p = np.random.default_rng(2).uniform(0, s, (46, 2)); q = np.concatenate([p, p + [0, s], p - [0, s]]); idx, d, off = voronoi(s, s, q, metric=(.55, 1.)); n = noise(s, s, 18, 40, 4, True); a = tint('#7FBFD8', 1 + .08 * np.round(np.clip(n * 1.6, -1, 1) * 2) / 2)
    w = 2.4 + 2.2 * noise(s, s, 20, 30, 5, True); m = smoothstep(w, w * .3, d) * smoothstep(-.05, .45, noise(s, s, 34, 60, 9, True)); a = a * (1 - .5 * m[..., None]) + np.array(rgb('#DDF6FA'), float) * .5 * m[..., None]; return to_im(a)


def glass_sheet():
    a = Art(256, 256, '#D4ECF4')
    for x, w in ((30, 26), (70, 10), (150, 40), (206, 8)): a.poly([(x, 256), (x + w, 256), (x + w + 90, 0), (x + 90, 0)], '#F4FCFF'); a.poly([(x - 256, 256), (x + w - 256, 256), (x + w - 166, 0), (x - 166, 0)], '#F4FCFF')
    a.grad(1.0, .92); return a.out().convert('RGB')
