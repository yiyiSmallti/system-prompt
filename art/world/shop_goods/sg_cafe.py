"""甜品和饮料：草莓蛋糕、鲸鱼拉花拿铁、芭菲、珍珠奶茶。"""
from sg_meal import *


# ---------------------------------------------------------------- 蛋糕

@tile('cake_side', 288, 144)
def _(c):
    W, H = 288, 144
    c.fill('#FFFDF6')
    g = np.random.default_rng(7)
    for y0, y1 in ((78, 138), (16, 54)):
        c.rect(0, y0, W, y1, '#FFD98C')
        c.rect(0, y0, W, y0 + 5, '#E9A94E')
        c.rect(0, y1 - 4, W, y1, '#EDB45C')
        c.dabs(150, ['#F2BE68', '#FFE7B0', '#E9AE58'], 2.4, int(y0), box=(0, y0 + 6, W, y1 - 5), aspect=1.4)
        c.dabs(40, '#D99A48', 1.5, int(y0) + 1, box=(0, y0 + 6, W, y1 - 5), aspect=1.4)
    c.rect(0, 138, W, 144, '#E9A94E')
    # 夹层里的草莓片
    c.rect(0, 53, W, 79, '#FFFDF6')
    for i in range(7):
        x = 22 + i * 41 + g.uniform(-4, 4)
        c.blob([(x - 15, 66), (x - 9, 56.5), (x + 6, 56), (x + 16, 64), (x + 10, 75), (x - 8, 76)], '#E7303E')
        c.blob([(x - 10, 66), (x - 6, 60), (x + 5, 59.5), (x + 11, 65), (x + 6, 72), (x - 5, 72.5)], '#FF8A82')
        c.blob([(x - 5, 66), (x - 2, 62.5), (x + 4, 62.5), (x + 6, 66), (x + 3, 69.5), (x - 2, 69.5)], '#FFE3DA')
    for i in range(16):
        x = i * 18 + 9
        c.oval(x, 79 + (i % 3), 8, 3, '#FFFDF6')
        c.oval(x + 4, 53 - (i % 2), 8, 2.6, '#FFFDF6')
    # 顶上奶油往下挂的边
    c.rect(0, 0, W, 13, '#FFFFFF')
    for i, h in enumerate((9, 15, 7, 12, 18, 8, 13, 10, 16, 8, 12)):
        c.rect(i * 27 - 2, 8, i * 27 + 20, 13 + h * 0.55, '#FFFFFF', 7)


@tile('doily', 192, 192, 'pack')
def _(c):
    c.grad([(0, '#EAF5FF'), (0.70, '#DCEEFF'), (0.72, '#B9DCF7'), (0.79, '#EAF5FF'), (1, '#DCEEFF')], 'r')
    for i in range(20):
        a = i * math.pi / 10
        c.oval(96 + 85 * math.cos(a), 96 + 85 * math.sin(a), 5.0, 5.0, '#FFFFFF')
        c.oval(96 + 85 * math.cos(a), 96 + 85 * math.sin(a), 2.0, 2.0, '#F29DBA')
    c.ring(96, 96, 94, '#F29DBA', 2.6)


def fork(l=15.5, tex='gold', mat='Gold'):
    """叉子：平放，叉头在 -X 端。"""
    hw, t0, t1 = 0.92, -l / 2, -l / 2 + 2.6
    o = [(t1 + 1.6, -0.30), (t1 + 0.9, -hw * 0.92), (t0, -hw), (t0, -hw + 0.36), (t1, -hw + 0.42), (t1, -0.19), (t0, -0.18), (t0, 0.18), (t1, 0.19), (t1, hw - 0.42), (t0, hw - 0.36), (t0, hw), (t1 + 0.9, hw * 0.92), (t1 + 1.6, 0.30)]
    h = slab(np.array(o)[::-1], 0.14, 0.035, tex, mat, ang=40, grp='fork')
    z = lambda x: 0.30 * np.clip((t1 + 0.8 - x) / 3.0, 0, 1) ** 1.6 + 0.55 * smooth(t1, t1 + 2.6, x)
    h.bend(lambda v: np.c_[v[:, 0], v[:, 1], v[:, 2] + z(v[:, 0])])
    x = np.linspace(t1 + 1.4, l / 2, seg(7) + 1)
    s = (x - x[0]) / (x[-1] - x[0])
    w = 0.26 + 0.22 * smooth(0.3, 1, s)
    k = sweep(np.stack([x, 0 * x, z(x) + 0.07 + 0.35 * np.sin(s * 2.0) - 0.40 * s], 1), np.stack([np.full_like(w, 0.11), w], 1), 6, tex, mat, 60, 'round', up=(0, 0, 1), caps=1, grp='fork')
    return [h, k]


@item('cake_slice', '草莓蛋糕', '小吃', yaw=9, pitch=26, collider='cylinder', fill=0.88)
def cake_slice():
    out = plate(9.8, 1.7, 26, 'doily', rim=0.82, foot=0.55, th=0.35)
    z0 = 0.95
    R, H, A = 12.4, 6.9, 40
    a = np.radians(np.linspace(0, A, seg(6) + 1))
    arc = np.stack([R * np.cos(a), R * np.sin(a)], 1)
    parts = []
    k = seg(4)

    def wall(p, q, tex, u0=0, u1=1):
        s = np.linspace(0, 1, k + 1)[:, None]
        ln = np.asarray(p) + (np.asarray(q) - np.asarray(p)) * s
        P = np.stack([np.c_[ln, np.full(k + 1, z)] for z in (0, H * 0.5, H)])
        UV = np.stack([np.stack([u0 + (u1 - u0) * s[:, 0], np.full(k + 1, v)], 1) for v in (0, 0.5, 1)])
        return surf(P, UV, tex, 'Food', 30, gloss=0.1, grp='cake')
    parts.append(wall((0, 0), arc[0], 'cake_side'))
    parts.append(wall(arc[-1], (0, 0), 'cake_side', 1, 0))
    n = len(arc)
    ph = lambda z: np.c_[arc * (1 + 0.004 * np.sin(np.arange(n) * 2.1 + z))[:, None], np.full(n, z)]
    P = np.stack([ph(z) for z in (0, H * 0.5, H)])
    parts.append(surf(P, np.stack([np.stack([np.linspace(0, 1, n), np.full(n, v)], 1) for v in (1, 0.5, 0)]), 'cream', 'Pale', 30, gloss=0.3, grp='cake'))
    # 顶层奶油：有厚度，边是圆的
    ol = np.vstack([[(-0.18, -0.10)], [(R * 0.33, -0.16), (R * 0.66, -0.16)], arc * 1.012 + [0, 0], [(R * 0.66 * math.cos(a[-1]) - 0.1, R * 0.66 * math.sin(a[-1]) + 0.1), (R * 0.33 * math.cos(a[-1]) - 0.1, R * 0.33 * math.sin(a[-1]) + 0.1)]])
    parts.append(slab(ol, 0.85, 0.30, 'cream', 'Pale', nb=2, ang=50, gloss=0.2, grp='top', aomin=0.92).move(0, 0, H - 0.18))
    bt = np.vstack([[(0, 0)], arc])
    parts.append(Part(np.c_[bt, np.zeros(len(bt))], [[0, i + 1, i] for i in range(1, len(bt) - 1)], np.zeros((len(bt) - 2, 3, 2)) + 0.5, 'cream', 'Pale'))
    zt = H + 0.66
    # 沿外沿的裱花、中间一颗大草莓
    m = math.radians(A / 2)
    for i, q in enumerate((0.14, 0.5, 0.86)):
        b = math.radians(A * q)
        parts.append(swirl(1.55, 1.75, ridges=6, n=14, m=4, amp=0.20, grp='sw%d' % i).move(R * 0.865 * math.cos(b), R * 0.865 * math.sin(b), zt - 0.03 * i))
    parts.append(swirl(2.0, 1.2, ridges=8, n=16, m=3, amp=0.16, grp='sw9').move(R * 0.56 * math.cos(m), R * 0.56 * math.sin(m), zt))
    for p in strawberry(4.0, 1.75, False):
        parts.append(p.rot('x', 10).rot('y', -8).move(R * 0.56 * math.cos(m), R * 0.56 * math.sin(m), zt + 0.75))
    for p in mintleaf(1.05):
        parts.append(p.rot('z', -40).move(R * 0.44 * math.cos(m) + 0.7, R * 0.44 * math.sin(m) - 1.4, zt + 0.35))
    c0 = np.array([R * 0.56, R * 0.20])
    for p in parts:
        out.append(p.move(-c0[0] - 0.4, -c0[1] + 0.2, z0).rot('z', 6))
    for p in fork(13.5, 'gold', 'Gold'):
        out.append(p.rot('z', -9).move(3.6, -6.3, 1.05))
    s = strawberry(2.6, 1.2)
    for p in s:
        out.append(p.rot('x', -78).rot('z', 52).move(-6.3, -3.4, 2.0))
    return out


# ---------------------------------------------------------------- 拿铁

@tile('cup_sky', 256, 80)
def _(c):
    c.grad([(0, '#C9E6FC'), (0.5, '#9CC8EE'), (1, '#6FA6DE')])
    c.rect(0, 0, 256, 6, '#FFFFFF')
    c.rect(0, 9, 256, 11, '#FFFFFF', 0, 0.8)
    for i in range(9):
        x = i * 30
        c.line([(x - 15, 66), (x - 5, 60), (x + 5, 66), (x + 15, 60)], '#FFFFFF', 2.2, 0.8)
    c.text(128, 29, '浮上来喘口气', 13, '#FFFFFF', 'cute', stroke=1.6, scol='#4A82C4', sx=0.86)


flat('cup_sky_h', '#B9DCF7', '#7FB2E6')


@tile('latte_art', 320, 320)
def _(c):
    c.grad([(0, '#C98A4C'), (0.62, '#B87638'), (0.86, '#9A5B28'), (0.95, '#7C431C'), (1, '#6B3817')], 'r')
    X, Y = c.uvn()
    r = np.hypot(X - 0.5, Y - 0.5) * 2
    n = c.noise(3, 3, 4)
    c.tone(smooth(0.50, 0.62, n) * (1 - smooth(0.75, 0.9, r)), '#D79C5C', 0.7)
    W, M = '#FFF6E4', '#F2DDB8'
    # 奶泡花纹：下面几层浪
    for i, (y, w, h) in enumerate(((236, 104, 13), (256, 84, 12), (274, 60, 10))):
        c.line([(160 - w, y - 8), (160 - w * 0.5, y + h * 0.5), (160, y + h), (160 + w * 0.5, y + h * 0.5), (160 + w, y - 8)], M, 9.5, taper=(0.35, 0.35))
        c.line([(160 - w, y - 9), (160 - w * 0.5, y + h * 0.5 - 1), (160, y + h - 1), (160 + w * 0.5, y + h * 0.5 - 1), (160 + w, y - 9)], W, 6.5, taper=(0.35, 0.35))
    # 鲸
    whale2d(c, 151, 155, 93, M, None, None, fin=M)
    whale2d(c, 151, 152, 89, W, None, None, fin=W)
    B = '#9A5B28'
    s, x, y = 89, 151, 152
    for q in (0.27, 0.37):
        c.line([(x + a * s, y + b * s) for a, b in ((-0.84 + (q - 0.27), q - 0.03), (-0.42, q + 0.05), (0.08, q + 0.03), (0.44, q - 0.06))], '#C98A4C', 3.6, taper=(0.15, 0.3))
    c.line([(x + a * s, y + b * s) for a, b in ((-0.18, 0.14), (0.0, 0.18), (0.13, 0.40), (0.02, 0.55))], '#C98A4C', 3.2, taper=(0.1, 0.2))
    c.oval(x - 0.62 * s, y - 0.02 * s, 6.4, 7.6, B)
    c.oval(x - 0.64 * s, y - 0.05 * s, 2.2, 2.4, W)
    # 喷水和小爱心
    for q in (-1, 1):
        p = [(x - 0.40 * s, y - 0.66 * s), (x + (-0.40 + 0.03 * q) * s, y - 0.90 * s), (x + (-0.40 + 0.22 * q) * s, y - 1.05 * s), (x + (-0.40 + 0.36 * q) * s, y - 0.90 * s)]
        c.line(p, W, 9.5, taper=(0.15, 0.3))
    for hx, hy, k in ((206, 72, 12), (238, 92, 8)):
        c.blob([(hx, hy + k), (hx - k, hy), (hx - k * 0.7, hy - k * 0.75), (hx, hy - k * 0.25), (hx + k * 0.7, hy - k * 0.75), (hx + k, hy)], W)
    d1, d2, _k = c.cells(26, 26, 2)
    c.tone((1 - smooth(0.10, 0.20, d1)) * smooth(0.80, 0.90, r) * (1 - smooth(0.955, 0.985, r)), '#F0CE98', 0.9)


@tile('sauc_sky', 160, 160)
def _(c):
    c.grad([(0, '#B9DCF7'), (0.40, '#A9D2F4'), (0.46, '#7FB2E6'), (0.52, '#C9E6FC'), (0.88, '#B9DCF7'), (0.90, '#FFFFFF'), (0.97, '#FFFFFF'), (1, '#8FBBE8')], 'r')


@tile('cookie_w', 96, 72)
def _(c):
    c.grad([(0, '#F9D08A'), (0.6, '#EDB45E'), (1, '#CF8738')])
    c.dabs(30, ['#DE9A46', '#FFE2AA'], 2.0, 2, aspect=1.5)
    c.oval(25, 40, 4, 5, '#6B3817')
    c.line([(12, 52), (30, 58), (52, 55)], '#B9702E', 2.4)


@item('latte', '鲸鱼拿铁', '小吃', yaw=-14, pitch=41, collider='cylinder', fill=0.88)
def latte():
    out = plate(8.6, 1.7, 26, 'sauc_sky', rim=0.62, foot=0.5, th=0.32, grp='saucer')
    sauc = out[:]
    c = cup(5.5, 6.0, 'cup_sky', 'white', 26, 0.54, 0.84, 0.34, hr=0.42, hw=1.15, lip='white')
    c.append(liquid(5.02, 5.35, 26, 'latte_art', grp='coffee', aomin=0.9))
    for p in c:
        out.append(p.move(0, 0.3, 0.80))
    s = 2.0
    ol = catmull(np.array(WHALE) * [1, -1], True, seg(2)) * s
    ck = slab(ol, 0.55, 0.05, 'cookie_w', 'Food', ang=60, uvbox=(-0.98 * s, -0.5 * s, 1.3 * s, 0.74 * s), gloss=0.2)
    out.append(rest(ck.rot('z', -10).move(-3.7, -5.3, 0), sauc))
    out += lay(spoon(10.5, 1.15, 'steel', 'Metal', 1.5, 0.35, 0.17, 0.34, 5, 0.1), sauc, 38, 4.2, -4.9)
    out += [steam(-1.9, 1.8, 6.9, 4.8, 0.42, 0.7, 0.4), steam(1.5, 2.2, 6.9, 5.6, 0.48, 0.75, 3.0)]
    return out


# ---------------------------------------------------------------- 芭菲

@tile('parf', 192, 224)
def _(c):
    """杯里的层次，从上往下：奶油、草莓酱、酸奶、蓝莓果冻、麦片、奶油、草莓。"""
    W = 192
    c.fill('#FFFDF6')

    def wave(y, col, a=3.0, f=0.13, ph=0.0):
        c.poly([(-4, 230)] + [(x, y + a * math.sin(x * f + ph)) for x in range(-4, 200, 4)] + [(196, 230)], col)
    wave(28, '#FF6F86', 4, 0.13)
    wave(40, '#E93A57', 3, 0.2, 1)
    wave(58, '#FFFDF6', 3.5, 0.11, 2)
    wave(66, '#FFE4EC', 3, 0.17)
    wave(92, '#8FD0FF', 3, 0.12, 1)
    wave(100, '#5FB0F2', 3, 0.16, 2)
    g = np.random.default_rng(3)
    for i in range(16):
        x, y, s = g.uniform(0, W), g.uniform(106, 126), g.uniform(4, 7)
        c.rect(x, y, x + s, y + s, '#C9ECFF', 1, 0.75)
    wave(134, '#F2BE62', 2.5, 0.2)
    for i in range(110):
        x, y, a = g.uniform(-4, W + 4), g.uniform(138, 164), g.uniform(0, 180)
        c.oval(x, y + 1, 6.4, 3.8, '#B9732C', 1, a)
        c.oval(x, y, 5.8, 3.2, ['#FFD88A', '#F0AE4C', '#E3983A'][int(g.integers(3))], 1, a)
    wave(168, '#FFFDF6', 3, 0.14, 1)
    for i in range(7):
        x = 14 + i * 28
        c.blob([(x - 12, 182), (x - 7, 172), (x + 7, 172), (x + 12, 182), (x, 200)], '#E7303E')
        c.blob([(x - 7, 182), (x - 4, 177), (x + 4, 177), (x + 7, 182), (x, 193)], '#FF9A92')
    wave(202, '#FF9DB4', 3, 0.15)


@tile('gelato', 96, 96)
def _(c):
    c.grad([(0, '#FFE9F0'), (0.4, '#FFC4D6'), (1, '#F093B2')])
    n = c.noise(5, 6, 3)
    c.tone(smooth(0.56, 0.62, n), '#FFE3EC', 0.8)
    c.tone(smooth(0.68, 0.73, n), '#E67FA2', 0.55)
    c.dabs(12, '#D9405F', 2.6, 4, aspect=1.7)


@tile('gelato_v', 96, 96)
def _(c):
    c.grad([(0, '#FFFBE9'), (0.4, '#FFF0C6'), (1, '#EFD291')])
    n = c.noise(5, 6, 3)
    c.tone(smooth(0.56, 0.62, n), '#FFFDF2', 0.8)
    c.tone(smooth(0.68, 0.73, n), '#E3C07C', 0.5)
    c.dabs(16, '#7A5636', 0.8, 5, aspect=1.2)


@tile('pocky', 32, 128)
def _(c):
    c.grad([(0, '#7A4128'), (0.7, '#5E2D1A'), (0.72, '#F2C179'), (1, '#E3A552')])
    c.line([(9, 2), (9, 88)], '#B0745A', 3, 0.7, False)


flat('wafer', '#FFE3A8', '#E9B55E')
flat('choco', '#7A4128', '#4A2214')


def scoop(r, tex, seed):
    """冰激凌球：下沿一圈毛边。"""
    b = ball(r, r, r * 0.95, 16, 7, tex, 'Food', 180, lambda d: 1 + 0.035 * noise3(d, seed, 6), z0=-32, gloss=0.35, sss=0.6, grp='sc%d' % seed)
    sk = lathe([(r * 0.70, -r * 0.62), (r * 1.10, -r * 0.60), (r * 1.13, -r * 0.42), (r * 0.98, -r * 0.24)], 18, tex, 'Food', 180, rmul=lambda th, z: 1 + 0.045 * np.sin(th * 9 + seed) + 0.03 * np.sin(th * 5), vs=[0.1, 0.15, 0.25, 0.35], gloss=0.3, sss=0.6, grp='sc%d' % seed)
    return [b, sk]


flat('glass_b', '#D3E8FF', '#A6CBF3')


@item('parfait', '芭菲', '小吃', yaw=-8, pitch=20, collider='cylinder', fill=0.90)
def parfait():
    out = []
    n = 22
    prof = [(2.1, 3.6), (2.7, 5.0), (3.35, 8.5), (4.0, 12.6), (4.6, 14.6)]
    foot = [(0, 0), (3.6, 0), (3.7, 0.28), (3.4, 0.5), (0.95, 0.95), (0.62, 1.6), (0.62, 2.5), (1.2, 3.1), (2.1, 3.6)]
    out.append(lathe(np.vstack([foot[-1:], prof[1:]]), n, 'white', 'Glass', 60, grp='glass'))
    out.append(lathe(foot, n, 'glass_b', 'Glass', 60, grp='glass', alpha=0.6))      # 杯脚玻璃厚，看得见
    out.append(lathe([(4.6, 14.6), (4.72, 14.75), (4.55, 14.88), (4.40, 14.7)], n, 'white', 'Glass', 180, grp='glass', alpha=0.6))
    # 杯里的层次
    ip = spline([(1.75, 3.75), (2.45, 5.2), (3.12, 8.5), (3.76, 12.4), (4.10, 13.7)], 5)
    vs = 0.02 + 0.96 * arclen(ip)
    out.append(lathe(np.vstack([[(0, 3.70)], ip]), n, 'parf', 'Food', 180, vs=np.r_[0, vs], gloss=0.25, grp='fill', noao=1))
    top = 13.7
    out.append(disc(4.12, top, n, 'cream', 'Pale', 2, lambda x, y: 0.5 * (1 - (x * x + y * y) / 17.0), 180))
    # 上面的好料
    out.append(swirl(3.0, 5.6, ridges=7, twist=0.8, n=20, m=7, amp=0.20, grp='main').move(0.3, 0.9, top + 0.2))
    for p in scoop(2.05, 'gelato', 4):
        out.append(p.move(-2.0, -1.2, top + 1.85))
    for p in scoop(1.85, 'gelato_v', 7):
        out.append(p.move(1.95, -1.55, top + 1.75))
    ch = [ball(0.92, 0.92, 0.88, 10, 6, 'tomato', 'Food', gloss=1.0, gp=70)]
    st = spline([(0, 0, 0.8), (0.2, 0.1, 1.8), (0.9, 0.2, 2.7)], 5)
    ch.append(sweep(st, 0.08, 4, 'leaf_d', 'Leaf', 180, 'round', caps=1, lw=0.7))
    for p in ch:
        out.append(p.move(0.3, 0.9, top + 5.95))
    # 切开的草莓
    for x, y, z, rx, rz in ((-3.5, 0.6, 1.15, 8, 40), (3.75, 0.2, 1.05, 10, -44), (0.15, -3.25, 0.85, 4, 2)):
        o = np.array([(0, -1.5), (0.75, -0.85), (1.16, 0.15), (1.0, 0.95), (0.45, 1.2), (0, 1.05), (-0.45, 1.2), (-1.0, 0.95), (-1.16, 0.15), (-0.75, -0.85)])
        b = puff(catmull(o, True, seg(1)), 0, lambda d, p: 0.05 + 0 * d, dome(1.0, 0.75), 'berry_cut', 'Food', 60, backtex='berry', extra=[(0, 0.2), (0, -0.6)], gloss=0.7)
        out.append(b.rot('x', 90 - rx).rot('z', rz).move(x, y, top + z))
    # 巧克力棒、威化
    for x, y, rx, ry in ((2.5, 1.9, -8, 16), (3.3, 1.1, -6, 24)):
        out.append(lathe([(0, 0), (0.30, 0.05), (0.31, 8.6), (0.24, 8.9), (0, 9.0)], 7, 'pocky', 'Food', 60, vs=[0, 0.01, 0.97, 0.99, 1], gloss=0.6).rot('x', rx).rot('y', ry).move(x * 0.72, y, top - 0.8))
    w = rbox(2.5, 0.75, 6.2, 0.10, 'wafer_t', 'Food', 1, 40, gloss=0.15).rot('x', -8).rot('y', -20).rot('z', 14)
    out.append(w.move(-3.0, 1.9, top + 2.8))
    for p in mintleaf(1.15):
        out.append(p.rot('z', -30).move(-0.2, -1.9, top + 3.1))
    return out


@tile('wafer_t', 64, 128)
def _(c):
    c.fill('#F9D28A')
    for i in range(-8, 16):
        c.line([(i * 9, 0), (i * 9 + 64, 64), (i * 9 + 128, 128)], '#D59A48', 1.8, 0.9, False)
        c.line([(i * 9 + 64, 0), (i * 9, 64), (i * 9 - 64, 128)], '#D59A48', 1.8, 0.9, False)
    c.rect(0, 0, 64, 128, None, 0, line='#C98B3C', lw=3)


# ---------------------------------------------------------------- 珍珠奶茶

@tile('teabody', 256, 224)
def _(c):
    c.grad([(0, '#F9E4C6'), (0.4, '#EBC79A'), (0.75, '#D9A66C'), (1, '#B87A45')])
    # 黑糖挂壁
    g = np.random.default_rng(5)
    for i in range(13):
        x = i * 21 + g.uniform(-4, 4)
        h = g.uniform(70, 176)
        w = g.uniform(7, 13)
        p = [(x + g.uniform(-3, 3) + 9 * math.sin(k * 0.9 + i), 224 - h * k / 7) for k in range(8)]
        c.line(p, '#9A5B30', w * 1.35, 0.55, taper=(0.02, 0.9))
        c.line(p, '#7A3E1E', w * 0.75, 0.8, taper=(0.02, 0.8))
    n = c.noise(4, 6, 2)
    X, Y = c.xy()
    c.tone(smooth(168, 214, Y + 16 * n), '#6E371C', 0.85)
    c.rect(0, 0, 256, 9, '#FFF9EE')
    for i in range(12):
        c.oval(i * 23 + 6, 10, 9, 4, '#FFF9EE')


@tile('tea_label', 200, 128, 'pack')
def _(c):
    c.fill('#FFFFFF')
    c.rect(3, 3, 197, 125, None, 14, line='#F29DBA', lw=4)
    c.text(100, 34, '加载中', 38, '#D8567F', 'cute')
    c.text(100, 61, 'LOADING TEA', 13, '#7A4A34', 'black', gap=0.8)
    # 进度条：没加载完的是珍珠
    c.rect(24, 75, 176, 93, '#F9D9E3', 9)
    c.rect(27, 78, 126, 90, '#F29DBA', 6)
    c.text(100, 84.5, '67%', 10.5, '#FFFFFF', 'black')
    for i in range(3):
        c.oval(138 + i * 14, 84, 4.6, 4.6, '#54270F')
        c.oval(136.6 + i * 14, 82.4, 1.5, 1.5, '#FFFFFF')
    c.text(100, 109, '黑糖珍珠奶茶', 14, '#7A4A34', 'black')


@tile('film', 160, 160, 'pack')
def _(c):
    c.fill('#FFE3EC')
    for i in range(9):
        for j in range(9):
            tail2d(c, 12 + i * 18 + (j % 2) * 9, 10 + j * 18, 6, '#F9B9CE')
    c.ring(80, 80, 74, '#F29DBA', 6)
    c.oval(64, 108, 31, 31, '#FFFFFF')
    c.text(64, 108, '摇匀', 23, '#D8567F', 'cute')


@tile('straw', 64, 128, 'pack')
def _(c):
    c.fill('#FFFFFF')
    for i in range(-2, 8):
        c.poly([(0, i * 22), (64, i * 22 + 30), (64, i * 22 + 41), (0, i * 22 + 11)], '#F2799E')


flat('pearl', '#7A4128', '#2E130A')


@item('milk_tea', '珍珠奶茶', '小吃', yaw=-6, pitch=24, page='pack', collider='cylinder', fill=0.88)
def milk_tea():
    r0, r1, H = 3.55, 4.75, 13.6
    n = 26
    out = []
    rz = lambda z: r0 + (r1 - r0) * z / H
    out.append(lathe([(0, 0.0), (r0 - 0.1, 0.0), (r0 + 0.02, 0.25), (rz(H * 0.5), H * 0.5), (r1, H - 0.2)], n, 'white', 'Glass', 50, grp='cup'))
    out.append(lathe([(r1, H - 0.25), (r1 + 0.28, H - 0.15), (r1 + 0.28, H + 0.12), (r1 + 0.05, H + 0.22)], n, 'white', 'Ware', 60, grp='rim'))
    out.append(lathe([(r1 + 0.05, H + 0.22), (r1 * 0.55, H + 0.12), (0, H + 0.08)], n, 'film', 'Ware', 60, uv='top', gloss=0.9, grp='rim', aomin=0.9))
    # 茶
    ti = lambda z: rz(z) - 0.22
    z = np.linspace(0.30, H - 0.75, seg(3) + 1)
    out.append(lathe(np.vstack([[(0, 0.30)], np.stack([ti(z), z], 1), [(0, H - 0.72)]]), n, 'teabody', 'Food', 60, vs=np.r_[0, np.linspace(0.01, 0.99, len(z)), 1], gloss=0.2, noao=1, grp='tea'))
    # 珍珠：贴着杯壁，一半露在茶外面
    g = rng(3)
    for row, (zz, cnt) in enumerate(((0.80, 11), (1.62, 11), (2.42, 8), (3.3, 4))):
        for i in range(cnt):
            a = (i + 0.5 * (row % 2) + g.uniform(-0.12, 0.12)) / cnt * math.pi * 1.24 + math.pi * (1 - 0.12)
            r = ti(zz) - 0.20
            out.append(ball(0.50, 0.50, 0.48, 6, 4, 'pearl', 'Food', gloss=0.9, gp=50, lw=0.6, noao=1).move(r * math.cos(a), r * math.sin(a), zz + g.uniform(-0.06, 0.1)))
    # 标签：贴在杯子外面
    u = np.linspace(-1, 1, seg(9) + 1)
    w = math.radians(43)
    rows = []
    for zz in (5.1, 9.9):
        r = rz(zz) + 0.05
        a = u * w - math.pi / 2
        rows.append(np.stack([r * np.cos(a), r * np.sin(a), np.full_like(a, zz)], 1))
    UV = np.stack([np.stack([(u + 1) / 2, np.full_like(u, v)], 1) for v in (0, 1)])
    out.append(sheet(np.array(rows), UV, 0.06, 'tea_label', 'Ware', 60, gloss=0.3, noao=1))
    # 粗吸管
    s = lathe([(0.52, 0), (0.52, 9.6), (0.42, 9.6), (0.42, 8.6), (0, 8.6)], 12, 'straw', 'Ware', 40, vs=[0, 0.96, 0.97, 0.99, 1])
    out.append(s.rot('y', 13).rot('z', 12).move(1.5, 1.0, H - 2.2))
    return out
