"""回复类：米饭、饭团、两种便当、三种提神饮料、薄荷糖、暖宝宝、流量卡、急救包、两块备份硬盘。"""
from sg_parts import *

# 鲸鱼侧影（头朝左），x -1..1.3，y 向下；贴图、钥匙扣、糖画、拉花都用它
WHALE = [(-0.98, 0.10), (-0.96, -0.18), (-0.80, -0.42), (-0.50, -0.55), (-0.12, -0.54), (0.24, -0.38), (0.52, -0.14), (0.72, -0.10),
         (0.84, -0.28), (0.78, -0.50), (0.62, -0.68), (0.84, -0.70), (0.97, -0.56), (1.10, -0.74), (1.30, -0.72), (1.18, -0.50), (1.06, -0.26),
         (0.98, 0.02), (0.78, 0.26), (0.42, 0.43), (-0.02, 0.50), (-0.48, 0.47), (-0.82, 0.34)]
BELLY = [(-0.97, 0.12), (-0.70, 0.17), (-0.30, 0.20), (0.10, 0.20), (0.46, 0.14), (0.72, 0.10), (0.78, 0.26), (0.42, 0.43), (-0.02, 0.50),
         (-0.48, 0.47), (-0.82, 0.34)]


def whale2d(c, x, y, s, body, belly='#FFFFFF', eye='#22305C', flip=False, lines=None, fin=None, blush=None, rot=0, spout=None):
    a = math.radians(rot)

    def T(p):
        p = np.asarray(p, float) * [(-1 if flip else 1), 1]
        return np.stack([x + s * (p[:, 0] * math.cos(a) - p[:, 1] * math.sin(a)), y + s * (p[:, 0] * math.sin(a) + p[:, 1] * math.cos(a))], 1)
    c.blob(T(WHALE), body)
    if belly:
        c.blob(T(BELLY), belly)
    if lines:
        for q in (0.29, 0.37):
            c.line(T([(-0.80 + (q - 0.29), q), (-0.4, q + 0.05), (0.1, q + 0.03), (0.42, q - 0.05)]), lines, s * 0.03)
    c.blob(T([(-0.22, 0.10), (-0.02, 0.14), (0.12, 0.40), (0.02, 0.56), (-0.16, 0.36)]), fin or body)
    if eye:
        e = T([(-0.62, 0.0)])[0]
        c.oval(e[0], e[1], s * 0.072, s * 0.085, eye)
        c.oval(e[0] - s * 0.02, e[1] - s * 0.03, s * 0.026, s * 0.026, '#FFFFFF')
    if blush:
        e = T([(-0.50, 0.13)])[0]
        c.oval(e[0], e[1], s * 0.09, s * 0.055, blush, 0.8)
    if spout:
        for q in (-1, 1):
            c.line(T([(-0.42, -0.62), (-0.42 + 0.02 * q, -0.86), (-0.42 + 0.20 * q, -1.0), (-0.42 + 0.33 * q, -0.86)]), spout, s * 0.09, taper=(0.1, 0.3))


def tail2d(c, x, y, s, col, w=0.16):
    """鲸尾小标。"""
    c.blob([(x - 0.10 * s, y + 0.62 * s), (x - 0.12 * s, y + 0.1 * s), (x - 0.5 * s, y - 0.10 * s), (x - 0.92 * s, y - 0.52 * s), (x - 0.42 * s, y - 0.50 * s),
            (x, y - 0.24 * s), (x + 0.42 * s, y - 0.50 * s), (x + 0.92 * s, y - 0.52 * s), (x + 0.5 * s, y - 0.10 * s), (x + 0.12 * s, y + 0.1 * s), (x + 0.10 * s, y + 0.62 * s)], col)


def sparkle(x, y, z, s, yaw=0, tex='spark'):
    """图标里的四角闪光。"""
    t = np.arange(8) / 8 * 2 * math.pi + math.pi / 2
    r = np.where(np.arange(8) % 2 == 0, s, s * 0.22)
    p = puff(np.stack([r * np.cos(t), r * np.sin(t)], 1), 0, lambda d, q: 0.10 * s * np.exp(-np.hypot(q[:, 0], q[:, 1]) / s * 4), None, tex, 'Glow', 60, em=0.8, lw=0.0, loose=1, cast=0, noao=1)
    return p.rot('x', 65).rot('z', yaw).move(x, y, z)


flat('spark', '#FFFDF0', '#FFF3BE')


# ---------------------------------------------------------------- 白米饭

@tile('bowl_navy', 320, 96)
def _(c):
    c.grad([(0, '#6E98DC'), (0.3, '#4870BE'), (1, '#2F4E92')])
    for i in range(5):
        x = i * 80
        c.line([(x - 44, 76), (x - 26, 68), (x - 8, 76), (x + 10, 68), (x + 28, 76), (x + 44, 70)], '#9CC8EE', 2.4, 0.9)
        c.line([(x - 40, 86), (x - 20, 79), (x, 86), (x + 20, 79), (x + 40, 86)], '#7FB0E6', 2.0, 0.7)
        whale2d(c, x, 45, 19, '#FFFFFF', '#DCEBFB', '#2C4A8A', lines='#A9C8EC', spout='#DCEBFB')
    c.rect(0, 0, 320, 7, '#FFFFFF')
    c.rect(0, 9.5, 320, 11.5, '#D6E6FA')


def heaped(r, h, z, n=26, m=7, count=60, seed=11, pw=2.4, low=0.12, sy=1.0, bump=0.10):
    """冒尖的饭：小丘加一层立体米粒。"""
    with quality(1):
        base, _ = mound(r, h, z, n, m, pw=pw, sy=sy, bump=bump)
    heap, _ = mound(r, h, z, n, m, pw=pw, sy=sy, bump=bump)
    heap.fx['grp'] = 'rice'
    g = grains(base, count, seed, keep=lambda p, q: p[2] > z + h * low)
    return [heap, g]


@item('white_rice', '白米饭', '回复', yaw=0, pitch=25, collider='cylinder')
def white_rice():
    out = bowl(6.4, 6.0, 28, 'bowl_navy', 'white', lip='white')
    out += heaped(5.95, 5.6, 5.10, 24, 7, 74, 11, 2.6)
    for x, y, h, w, ph in ((-2.5, 0.6, 5.0, 0.50, 0.2), (0.3, 0.2, 6.4, 0.62, 2.2), (2.8, 0.8, 4.6, 0.46, 4.0)):
        out.append(steam(x, y, 10.4 if abs(x) < 1 else 9.4, h, w, 0.95, ph))
    return out


# ---------------------------------------------------------------- 饭团

@tile('bleaf', 128, 48)
def _(c):
    c.grad([(0, '#5FAE58'), (0.48, '#7CC668'), (0.52, '#4F9F52'), (1, '#3C8A48')])
    for y in (6, 12, 18, 30, 36, 42):
        c.line([(0, 24 + (y - 24) * 0.25), (30, y), (96, y), (128, 24 + (y - 24) * 0.25)], '#A8DE8C', 1.2, 0.65)
    c.line([(0, 24), (128, 24)], '#D2F2B0', 2.0, smooth=False)


def riceball(size, depth, seed, count, nori=True, grp='ob'):
    """三角饭团，立着，正面朝 -Y，底边贴地。"""
    R = size
    e = 0.20
    a = np.linspace(-math.pi / 2, math.pi / 2, 2 * seg(2) + 1)

    def make():
        aa = np.linspace(-math.pi / 2, math.pi / 2, 2 * seg(2) + 1)
        rr = np.vstack([[(0, -depth / 2), (0.55, -depth / 2 - 0.05)], np.stack([1 - e + e * np.cos(aa), depth / 2 * np.sin(aa)], 1), [(0.55, depth / 2 + 0.05), (0, depth / 2)]])
        t = fillet([(-R * 0.98, 0), (R * 0.98, 0), (0, R * 1.70)], [R * 0.42, R * 0.42, R * 0.46], 4, True)
        b = loaf(t, rr, 'rice', 'Pale', 180, grp=grp)
        b.uv = 0.5 + (b.uv - 0.5) * 0.78
        v = b.v
        b.v = v + unit(v - v.mean(0)) * (0.05 * np.sin(v[:, :1] * 3.1 + seed) * np.sin(v[:, 1:2] * 2.7 + seed * 2) + 0.03 * np.sin(v[:, 2:3] * 4 + v[:, :1] * 2))
        return b.rot('x', 90)
    with quality(1):
        base = make()
    out = [make()]
    zt = base.v[:, 2].max()
    out.append(grains(base, count, seed, keep=lambda p, n: not (abs(p[0]) < 2.2 and p[2] < zt * 0.60) and p[2] > 0.5))
    if nori:
        w = 3.9
        d = depth / 2 + 0.09
        top = zt * 0.545
        yz = fillet([(-d, top), (-d, -0.02), (d, -0.02), (d, top)], 0.55, 2)
        n = seg(6)
        u = np.linspace(0, 1, n + 1)
        k = resample(yz, seg(14))
        P = np.zeros((len(k), n + 1, 3))
        UV = np.zeros((len(k), n + 1, 2))
        for i, (y, z) in enumerate(k):
            P[i, :, 0] = (u - 0.5) * w
            P[i, :, 1] = y + np.sign(y) * 0.03 * np.sin(u * 9 + z * 2.2)
            P[i, :, 2] = z + (0.07 * np.sin(u * 8 + 1) if i in (0, len(k) - 1) else 0)
            UV[i, :, 0], UV[i, :, 1] = u, i / (len(k) - 1)
        s = sheet(P, UV, -0.07, 'nori', 'Food', 60, gloss=0.35, gp=24, sss=0, grp=grp + 'n')
        if volume(s) < 0:
            s.flip()
        out.append(s)
    return out


@item('onigiri', '饭团', '回复', yaw=-20, pitch=22)
def onigiri():
    out = []
    for a, x, y, s in ((8, -8.6, -1.6, 1.0), (-14, -7.6, 1.8, 0.92)):
        lf = slab(leafshape(17 * s, 5.0 * s, 10), 0.10, 0.0, 'bleaf', 'Leaf', ang=60)
        lf.bend(lambda v: v + np.stack([0 * v[:, 0], 0 * v[:, 0], 0.010 * (v[:, 0] - 8) ** 2 * (np.abs(v[:, 0] - 8) > 5)], 1))
        out.append(lf.rot('z', a).move(x, y, 0.10 if a < 0 else 0))
    front = riceball(4.3, 3.7, 3, 44, True, 'oba')
    for p in front:
        out.append(p.rot('z', -20).move(-1.7, -0.9, 0.16))
    back = riceball(4.1, 3.6, 8, 30, True, 'obb')
    for p in back:
        out.append(p.rot('z', -34).move(3.4, 3.2, 0.16))
    # 露出来的鲑鱼馅
    top = ball(1.35, 1.25, 0.75, 9, 4, 'salmon', 'Food', 180, lambda d: 1 + 0.16 * noise3(d, 4, 4), uv='top', z0=-20, gloss=0.8, gp=50)
    out.append(top.rot('z', -24).move(3.4, 3.2, max(p.v[:, 2].max() for p in back) - 0.42))
    for i, (x, y, a, t) in enumerate(((5.2, -2.2, 10, 64), (6.7, -1.9, -22, 58))):
        d = slab(circle(1.65, 16), 0.42, 0.08, 'takuan', 'Food', ang=50, gloss=0.8)
        out.append(d.rot('x', t).rot('z', a).move(x, y, 1.62 if i == 0 else 1.55))
    return out


# ---------------------------------------------------------------- 便当

@tile('tray_blk', 256, 48, 'pack')
def _(c):
    c.grad([(0, '#4A4458'), (0.25, '#332E42'), (1, '#241F32')])
    for i in range(8):
        x = 16 + i * 32
        c.line([(x - 14, 34), (x - 6, 28), (x, 34), (x + 7, 28), (x + 14, 34)], '#D9A94E', 1.4, 0.75)
    c.rect(0, 0, 256, 5, '#E9BE62')


@tile('tray_in', 64, 64, 'pack')
def _(c):
    c.fill('#38324A')
    c.tone(smooth(0.52, 0.6, c.noise(3, 3, 1)), '#463F5A', 0.8)


@tile('baran', 128, 32)
def _(c):
    c.grad([(0, '#6FD068'), (1, '#2F9A4C')])
    for i in range(16):
        c.line([(i * 8 + 4, 0), (i * 8 + 4, 32)], '#A7EC93', 1.2, 0.6)


def ricebed(outline, h, z, cx, cy, sp=1.45, seed=2, count=40, cm=15.0, keep=None):
    def make():
        ph = seed * 1.7
        return puff(outline, sp, lambda d, p: h * np.sqrt(np.clip(1 - (1 - np.clip(d / 1.3, 0, 1)) ** 2, 0, 1)) + 0.09 * np.sin(p[:, 0] * 1.9 + ph) * np.sin(p[:, 1] * 2.1 + ph) * (d > 0.4),
                    False, 'rice', 'Pale', 180, uvbox=(cx - cm / 2, cy - cm / 2, cx + cm / 2, cy + cm / 2), grp='rice')
    with quality(1):
        base = make()
    g = grains(base, count, seed, keep=keep or (lambda p, n: n[2] > 0.3))
    return [make().move(0, 0, z), g.move(0, 0, z)], base.move(0, 0, z)


def baran(x0, x1, y, z, h=2.4, teeth=9):
    n = teeth * 2
    x = np.linspace(x0, x1, n + 1)
    top = np.where(np.arange(n + 1) % 2 == 1, h, h * 0.62)
    yy = y + 0.10 * np.sin(np.arange(n + 1) * 1.4)
    P = np.stack([np.stack([x, yy, np.full(n + 1, z)], 1), np.stack([x, yy, z + top], 1)])
    u = np.linspace(0, 1, n + 1)
    UV = np.stack([np.stack([u, np.zeros(n + 1)], 1), np.stack([u, np.ones(n + 1)], 1)])
    return sheet(P, UV, 0.06, 'baran', 'Leaf', 40, gloss=0.5)


@item('bento', '便当', '回复', yaw=-18, pitch=33, page='pack', fill=0.88)
def bento():
    out = tray(rrect(23, 16.5, 2.4, 4), 3.4, 0.35, 'tray_blk', taper=0.90, floor=0.3, intex='tray_in')
    out.append(rbox(0.35, 14.6, 2.7, 0.12, 'tray_in', 'Ware', 1).move(0.9, 0, 1.6))
    out.append(rbox(9.1, 0.35, 2.5, 0.12, 'tray_in', 'Ware', 1).move(5.55, -0.9, 1.5).bend(lambda v: v + np.stack([(v[:, 0] > 5.5) * 0.32 * (v[:, 2] - 0.25), 0 * v[:, 0], 0 * v[:, 0]], 1)))
    bed, base = ricebed(rrect(11.0, 14.4, 1.9, 3, -5.0, 0), 2.2, 1.5, -5.0, 0, 1.75, 2, 36, keep=lambda p, n: n[2] > 0.35 and np.hypot(p[0] + 5, p[1]) > 1.7)
    out += bed
    ume = ball(1.45, 1.40, 1.15, 10, 5, 'umeboshi', 'Food', 180, lambda d: 1 + 0.05 * noise3(d, 2, 4), gloss=0.9, gp=60)
    out.append(ume.move(-5.0, 0, 4.2))
    out.append(flecks(base, 24, 5, 'sesame_b', 'Food', 0.19, lambda p, n: n[2] > 0.6 and 1.9 < np.hypot(p[0] + 5, p[1]) < 5.6, 1.9, 0.05))
    # 炸鸡块垫生菜
    for x, y, a in ((3.6, 4.9, -60), (8.2, 4.8, 40)):
        out.append(lettuce(5.4, 3.6, int(x), 0.5).rot('x', 24).rot('z', a).move(x, y, 1.6))
    for i, (x, y, z, r) in enumerate(((3.6, 4.2, 2.6, 2.25), (7.9, 4.6, 2.7, 2.35), (5.7, 1.6, 2.9, 2.2), (9.2, 1.3, 2.4, 1.75))):
        out.append(nugget(r, 30 + i, n=10, m=6).rot('z', i * 70).move(x, y, z))
    ln = slab(circle(1.5, 14), 0.4, 0.07, 'lemon', 'Food', ang=50, gloss=0.6)
    out.append(ln.rot('x', 58).rot('z', 30).move(9.9, 3.3, 3.6))
    # 前排：玉子烧、章鱼香肠、西兰花、番茄
    out.append(tamago(2.4, 2.6, 2.8).rot('z', -8).move(2.6, -4.9, 1.9))
    out.append(tamago(2.4, 2.6, 2.8).rot('x', -14).rot('z', -3).move(5.1, -4.7, 2.15))
    for p in octopus(3.0, 0.92):
        out.append(p.rot('x', -8).rot('z', -10).move(2.7, -2.3, 1.7))
    for p in octopus(2.9, 0.88):
        out.append(p.rot('x', -6).rot('z', 14).move(5.3, -2.2, 1.7))
    for p in broccoli(1.12, 3):
        out.append(p.rot('x', 30).rot('z', 10).move(7.7, -3.0, 1.3))
    for p in cherry(1.25):
        out.append(p.rot('x', 14).move(8.6, -5.9, 1.0))
    for p in cherry(1.05, True):
        out.append(p.rot('x', 18).rot('z', 40).move(9.55, -3.65, 1.3))
    out.append(baran(1.4, 10.4, -0.55, 1.2, 2.9))
    return out


# ---- 豪华便当

@tile('lacq_out', 256, 64, 'pack')
def _(c):
    c.grad([(0, '#3A2A38'), (0.5, '#241A28'), (1, '#1A121E')])
    g = np.random.default_rng(2)
    for i in range(8):
        x, y = 16 + i * 32 + g.uniform(-5, 5), 36 + g.uniform(-8, 10)
        blossom(c, x, y, 7.5 + g.uniform(-1.5, 2), '#F0C257', '#B9822E')
    for i in range(60):
        c.oval(g.uniform(0, 256), g.uniform(12, 64), 0.8, 0.8, '#F0C257', g.uniform(0.4, 0.9))
    c.rect(0, 0, 256, 7, '#F0C257')
    c.rect(0, 58, 256, 61, '#C98F35')


def blossom(c, x, y, r, col, core='#FFFFFF', rot=0, a=1.0):
    """樱花：五瓣带缺口。"""
    for i in range(5):
        q = math.radians(rot + i * 72 - 90)
        u, v = np.array([math.cos(q), math.sin(q)]), np.array([-math.sin(q), math.cos(q)])
        o = np.array([x, y])
        c.blob([o + u * r * 0.12, o + u * r * 0.5 + v * r * 0.40, o + u * r * 0.90 + v * r * 0.26, o + u * r * 0.80, o + u * r * 0.90 - v * r * 0.26, o + u * r * 0.5 - v * r * 0.40], col, a)
    for i in range(5):
        q = math.radians(rot + i * 72 - 90)
        c.line([(x, y), (x + r * 0.42 * math.cos(q), y + r * 0.42 * math.sin(q))], core, max(0.6, r * 0.07), a, False)
        c.oval(x + r * 0.44 * math.cos(q), y + r * 0.44 * math.sin(q), r * 0.08, r * 0.08, core, a)


@tile('lacq_in', 64, 64, 'pack')
def _(c):
    c.grad([(0, '#D8413C'), (1, '#B02A34')])


@tile('lacq_lid', 220, 220, 'pack')
def _(c):
    c.grad([(0, '#3E2C3C'), (0.5, '#271B2B'), (1, '#1C1320')], 'd')
    for r in (3, 9):
        c.rect(r, r, 220 - r, 220 - r, None, 14 - r * 0.5, line='#F0C257', lw=2.6 if r == 3 else 1.2)
    # 金色樱枝
    c.line([(214, 44), (176, 60), (132, 74), (92, 96), (44, 98)], '#C98F35', 4.4, taper=(0.02, 0.6))
    c.line([(150, 68), (128, 100), (122, 128)], '#C98F35', 2.8, taper=(0.02, 0.6))
    c.line([(92, 96), (76, 118), (72, 134)], '#C98F35', 2.4, taper=(0.02, 0.6))
    for x, y, r, q in ((176, 58, 25, 10), (132, 74, 19, 40), (92, 96, 21, 0), (48, 96, 14, 30), (124, 122, 17, 20), (200, 98, 14, 12), (164, 130, 12, 5)):
        blossom(c, x, y, r, '#F7D479', '#A86F2A', q)
    for x, y, r, q in ((158, 98, 10, 15), (74, 128, 10, 30), (30, 124, 8, 0), (196, 140, 8, 40)):
        blossom(c, x, y, r, '#F6C6D6', '#C98F35', q)
    c.rect(18, 18, 58, 58, '#C9343A', 5)
    c.rect(20.5, 20.5, 55.5, 55.5, None, 4, line='#F7D479', lw=1.2)
    c.text(38, 38, '锦', 27, '#FFE39A', 'serif')
    c.text(66, 31, '豪华便当', 23, '#F7D479', 'elegant', 'lm')
    c.text(67, 50, 'DELUXE BENTO', 8.5, '#D9A64A', 'black', 'lm', gap=0.6)


@tile('beef', 64, 96)
def _(c):
    c.grad([(0, '#6B3428'), (0.10, '#9A4A3A'), (0.24, '#E3697A'), (0.5, '#F2808A'), (0.76, '#E3697A'), (0.90, '#9A4A3A'), (1, '#5E2C22')])
    for i, y in enumerate((22, 34, 45, 57, 70)):
        c.line([(-2, y), (14, y - 4 + i % 2 * 6), (30, y + 3), (48, y - 3), (66, y + 2)], '#FFD5D2', 2.0 + (i % 2) * 0.9, 0.9)
    c.line([(20, 28), (26, 40), (22, 52)], '#FFD5D2', 1.5, 0.8)
    c.line([(44, 40), (40, 52), (46, 66)], '#FFD5D2', 1.5, 0.8)


@tile('beef_side', 48, 32)
def _(c):
    c.grad([(0, '#7A3C2C'), (1, '#4E241C')])
    for i in range(5):
        c.line([(i * 12 - 4, 32), (i * 12 + 8, 0)], '#34170F', 2.6, 0.8)
    c.shine([(8, 8), (22, 5), (38, 8)], 2.4, 0.5, '#E8A97E')


@tile('shrimp_tail', 32, 32)
def _(c):
    c.grad([(0, '#F5553F'), (0.6, '#EE7A4E'), (1, '#FFC39B')])
    c.line([(16, 0), (16, 32)], '#FFD0B0', 2, 0.7)


flat('ikura', '#FF9A4C', '#EE4A28')
flat('carrot', '#FF9E45', '#EE7A2C')


@tile('lotus', 64, 64)
def _(c):
    c.fill('#E8D3B0')
    c.oval(32, 32, 28.5, 28.5, '#FFF7E6')
    for i in range(8):
        a = math.radians(i * 45)
        c.oval(32 + 17 * math.cos(a), 32 + 17 * math.sin(a), 5.4, 4.2, '#C2A27C', 1, i * 45)
        c.oval(32 + 17.6 * math.cos(a), 32 + 17.6 * math.sin(a), 4.2, 3.1, '#8D6C54', 1, i * 45)
    c.oval(32, 32, 3.6, 3.6, '#A9886A')


@tile('carrot_f', 64, 64)
def _(c):
    c.fill('#F58A34')
    c.oval(32, 32, 24, 24, '#FFA24C')
    c.oval(32, 32, 9, 9, '#FFC77E')
    for i in range(5):
        a = math.radians(i * 72 - 90)
        c.line([(32 + 8 * math.cos(a), 32 + 8 * math.sin(a)), (32 + 26 * math.cos(a), 32 + 26 * math.sin(a))], '#FFD79B', 1.8, 0.9, False)


@tile('snowpea', 64, 24)
def _(c):
    c.grad([(0, '#8AD85C'), (1, '#4FA848')])
    for i in range(5):
        c.oval(11 + i * 10.5, 12, 4.6, 4.6, '#B4EC84', 0.8)
    c.line([(0, 2), (64, 2)], '#D9F7B4', 2.2, 0.8, False)


def tempura(l, r, seed):
    """炸虾：沿弯曲的背脊，尾巴红扇形。"""
    t = np.linspace(0, 1, seg(7) + 1)
    p = np.stack([np.zeros_like(t), 0.5 * np.sin(t * 2.6), l * t], 1)
    rr = r * (0.72 + 0.42 * np.sin(np.clip(t * 1.05, 0, 1) * math.pi) ** 0.7) * (1 - 0.25 * t)
    b = sweep(p, rr, 7, 'fry', 'Food', 180, 'round', caps=1, gloss=0.25)
    n = unit(b.v - np.stack([0 * b.v[:, 2], 0.5 * np.sin(b.v[:, 2] / l * 2.6), b.v[:, 2]], 1) + 1e-6)
    b.v = b.v + n * (0.22 * noise3(b.v * 0.9, seed, 1.6))[:, None]
    q = p[-1]
    out = [b]
    for s in (-1, 1):
        ol = np.array([(0, 0), (0.35, 0.2), (0.95, 1.5), (0.75, 2.2), (0.15, 1.6)]) * [s, 1]
        k = puff(ol, 0, lambda d, x: 0.10 + 0 * d, lambda d, x: 0.06 + 0 * d, 'shrimp_tail', 'Food', 40, gloss=0.6)
        out.append(k.rot('x', 90).move(q[0], q[1], q[2] + r * 0.45))
    return out


def flower_slab(r, t, tex, n=5, dip=0.24, mat='Food'):
    a = np.arange(seg(15)) / seg(15) * 2 * math.pi
    rr = r * (1 - dip * (0.5 - 0.5 * np.cos(a * n)) ** 1.6)
    return slab(np.stack([rr * np.cos(a + math.pi / 2), rr * np.sin(a + math.pi / 2)], 1), t, 0.08, tex, mat, ang=50, uvbox=(-r, -r, r, r), gloss=0.5)


@item('bento_deluxe', '豪华便当', '回复', yaw=-24, pitch=30, page='pack', fill=0.86)
def bento_deluxe():
    W = 22.0
    out = tray(rrect(W, W, 1.6, 3), 5.4, 0.5, 'lacq_out', taper=0.985, floor=0.8, intex='lacq_in')
    out.append(rbox(0.45, W - 1.2, 3.6, 0.1, 'lacq_in', 'Ware', 1).move(0, 0, 2.6))
    out.append(rbox(W - 1.2, 0.45, 3.6, 0.1, 'lacq_in', 'Ware', 1).move(0, 0, 2.6))
    # 盖子斜靠在盒后
    lid = slab(rrect(W + 0.6, W + 0.6, 1.8, 3), 1.2, 0.22, 'lacq_lid', 'Ware', ang=50, back='lacq_lid', uvbox=(-W / 2 - 0.3, -W / 2 - 0.3, W / 2 + 0.3, W / 2 + 0.3))
    out.append(lid.move(0, W / 2 + 0.3, 0).rot('x', 68).rot('z', -4).move(1.6, W / 2 + 1.2, 0.05))
    # 左前：鲑鱼子饭
    bed, base = ricebed(rrect(9.6, 9.6, 1.4, 3, -5.35, -5.35), 2.2, 2.4, -5.35, -5.35, 1.9, 4, 22, keep=lambda p, n: n[2] > 0.35 and np.hypot(p[0] + 5.35, p[1] + 5.35) > 3.0)
    out += bed
    sh = flower_slab(3.6, 0.10, 'bleaf', 5, 0.16, 'Leaf')
    out.append(sh.move(-5.3, -5.2, 4.72))
    g = rng(6)
    pts = [(0, 0, 0.55)] + [(1.05 * math.cos(a), 1.05 * math.sin(a), 0.35) for a in np.arange(6) * math.pi / 3] + [(2.05 * math.cos(a), 2.05 * math.sin(a), 0) for a in np.arange(9) * 2 * math.pi / 9 + 0.2]
    roe = [ball(0.62, 0.62, 0.60, 6, 3, 'ikura', 'Food', 180, gloss=1.0, gp=50, sss=1.0).move(-5.3 + x + g.uniform(-0.1, 0.1), -5.2 + y, 5.25 + z) for x, y, z in pts]
    out += roe
    # 右前：烤牛排片
    for i in range(5):
        b = rbox(5.4, 1.15, 3.5, 0.35, 'beef_side', 'Food', 1, 50, faces=dict(front='beef', back='beef'), gloss=0.55)
        out.append(b.rot('x', -38).rot('z', -10).move(4.7, -8.4 + i * 1.42, 3.4 + 0.05 * i))
    for p in broccoli(0.95, 7):
        out.append(p.rot('x', 20).move(9.0, -3.2, 2.4))
    for p in cherry(1.05):
        out.append(p.rot('x', 16).move(9.0, -8.6, 2.3))
    # 左后：天妇罗
    for i, (x, y, a, b) in enumerate(((-8.4, 2.6, 16, 18), (-5.8, 2.9, 2, 21), (-3.2, 2.5, -12, 16))):
        for p in tempura(8.2, 1.25, 40 + i):
            out.append(p.rot('x', -b - 14).rot('y', a).move(x, y, 2.0))
    out.append(lettuce(8.6, 4.6, 3, 0.5).rot('x', 34).move(-5.4, 7.4, 1.8))
    # 右后：玉子烧、藕片、花胡萝卜、荷兰豆
    out.append(tamago(2.7, 2.8, 3.2).rot('z', 6).move(2.4, 3.0, 3.3))
    out.append(tamago(2.7, 2.8, 3.2).rot('z', -5).move(5.3, 2.9, 3.3))
    for x, y, a, r in ((2.6, 6.6, 12, 2.0), (4.6, 7.6, -8, 2.0)):
        out.append(slab(circle(r, 12), 0.55, 0.08, 'lotus', 'Food', ang=50, gloss=0.5).rot('x', 58).rot('z', a).move(x, y, 3.6))
    for x, y, a, t in ((8.0, 3.4, 10, 52), (8.9, 6.4, -10, 60)):
        out.append(flower_slab(1.55, 0.55, 'carrot_f').rot('x', t).rot('z', a).move(x, y, 3.8))
    for a, x in ((70, 6.6), (52, 7.6)):
        out.append(puff(leafshape(4.6, 1.25, 7), 0, lambda d, p: 0.14 + d * 0.5, lambda d, p: 0.05 + d * 0, 'snowpea', 'Leaf', 60, extra=[(1.5, 0), (3, 0)], gloss=0.6).rot('x', 60).rot('y', -a).move(x, 5.0, 2.6))
    # 金箔
    out.append(flecks(base, 9, 12, 'gold', 'Gold', 0.28, lambda p, n: n[2] > 0.5, 1.3, 0.05))
    return out


# ---------------------------------------------------------------- 罐装咖啡

def clock(c, x, y, r, face, ring, hand, h=3, m=0):
    c.oval(x, y, r, r, ring)
    c.oval(x, y, r * 0.86, r * 0.86, face)
    for i in range(12):
        a = math.radians(i * 30)
        k = 0.68 if i % 3 else 0.60
        c.line([(x + r * k * math.sin(a), y - r * k * math.cos(a)), (x + r * 0.78 * math.sin(a), y - r * 0.78 * math.cos(a))], hand, r * (0.045 if i % 3 else 0.08), smooth=False)
    for ang, l, w in ((h * 30 + m * 0.5, 0.42, 0.11), (m * 6, 0.62, 0.08)):
        a = math.radians(ang)
        c.line([(x, y), (x + r * l * math.sin(a), y - r * l * math.cos(a))], hand, r * w, smooth=False)
    c.oval(x, y, r * 0.09, r * 0.09, hand)


def barcode(c, x0, y0, w, h, seed, col='#22305C', bg='#FFFFFF', num=None):
    g = np.random.default_rng(seed)
    c.rect(x0 - 3, y0 - 3, x0 + w + 3, y0 + h + (9 if num else 3), bg, 2)
    x = x0
    while x < x0 + w - 1:
        q = float(g.choice([0.8, 1.2, 1.9]))
        c.rect(x, y0, min(x + q, x0 + w), y0 + h, col)
        x += q + float(g.choice([0.8, 1.2]))
    if num:
        c.text(x0 + w / 2, y0 + h + 4.2, num, 6, col, 'bold')


def panel(c, cx, y, lines, w=50, bg='#FFF4D6', fg='#22305C', title=None, size=7):
    """罐身背面的配料小字。"""
    h = 9 + (11 if title else 0) + len(lines) * size * 1.45
    c.rect(cx - w / 2, y, cx + w / 2, y + h, bg, 4)
    q = y + 9
    if title:
        c.text(cx, q, title, size + 1, fg, 'black')
        q += 11
    for s in lines:
        c.text(cx, q, s, size, fg, 'bold', fit=w - 6)
        q += size * 1.45


@tile('lab_coffee', 340, 196, 'pack')
def _(c):
    c.grad([(0, '#1B2750'), (0.55, '#2D4485'), (1, '#3B5AA5')])
    g = np.random.default_rng(3)
    for i in range(90):
        x, y = g.uniform(0, 340), g.uniform(4, 120)
        c.oval(x, y, *(2 * [g.choice([0.6, 0.9, 1.4])]), '#FFF3CF', g.uniform(0.4, 0.95))
    x = np.linspace(-5, 345, 90)
    for y0, am, ph, col in ((156, 5, 0, '#FFE9C2'), (164, 5, 0.5, '#8A4B2E'), (176, 4, 1.3, '#5E3022')):
        c.poly([(-5, 200)] + [(a, y0 + am * math.sin(a / 340 * 8 * math.pi + ph)) for a in x] + [(345, 200)], col)
    X = 170
    clock(c, X, 45, 36, '#FFF4D6', '#F2B94C', '#22305C')
    c.text(X, 103, '三点', 40, '#FFF6DF', 'cute', stroke=3.4, scol='#141E42')
    c.text(X, 139, '咖啡', 40, '#FFD27A', 'cute', stroke=3.4, scol='#141E42')
    c.rect(X + 38, 84, X + 53, 132, '#E8483F', 7)
    c.vtext(X + 45.5, 96, '微糖', 12, '#FFFFFF', 'black', step=13)
    c.text(X + 45.5, 124, '+', 13, '#FFE9C2', 'black')
    c.text(X, 187, '3:00 A.M. COFFEE', 9.5, '#FFE9C2', 'black', gap=0.4)
    panel(c, 34, 62, ('水、咖啡豆', '生牛乳', '白砂糖', '净含量185ml'), title='配料表')
    barcode(c, 284, 70, 44, 40, 5, num='03000 0408')


@item('canned_coffee', '罐装咖啡', '回复', yaw=4, page='pack', collider='cylinder')
def canned_coffee():
    out = can(2.65, 10.4, 'lab_coffee')
    for i, (x, y, a) in enumerate(((3.9, -1.3, 20), (2.6, -3.1, 110), (-3.7, -1.7, 60))):
        for p in bean(0.85):
            out += dress(p.rot('y', 14).rot('z', a).move(x, y, 0.42))
    return out


@tile('bean', 48, 48)
def _(c):
    c.grad([(0, '#A5623C'), (0.5, '#7C4128'), (1, '#532818')])
    c.line([(0, 24), (14, 20), (32, 28), (48, 23)], '#33160D', 3.4)
    c.shine([(8, 9), (22, 6), (34, 9)], 3, 0.6, '#E8B58E')


def bean(s=0.8):
    b = ball(s, s * 0.66, s * 0.48, 12, 6, 'bean', 'Food', 180, uv='top', gloss=0.8)
    return [b]


# ---------------------------------------------------------------- 浓缩咖啡

@tile('cup_terra', 256, 64)
def _(c):
    c.grad([(0, '#E67A5C'), (0.5, '#CF5A44'), (1, '#A8403A')])
    c.rect(0, 0, 256, 5, '#FFE7B0')
    c.rect(0, 9, 256, 11, '#FFD78A')
    # 杯子下半截往里收，字都放在上半截
    c.text(112, 16.5, 'DOUBLE SHOT', 6.4, '#FFD78A', 'black', gap=0.5)
    c.text(112, 29.5, '浓缩', 17.5, '#FFE7B0', 'cute')


flat('cup_terra_h', '#E67A5C', '#B34A3E')


@tile('crema', 192, 192)
def _(c):
    X, Y = c.uvn()
    r = np.hypot(X - 0.5, Y - 0.5) * 2
    c.grad([(0, '#E2A255'), (0.6, '#CE8840'), (0.86, '#A9622C'), (1, '#6B3419')], 'r')
    n = c.noise(4, 4, 3, 4)
    a = np.arctan2(Y - 0.5, X - 0.5)
    s = np.sin(r * 26 + n * 9 + a * 2) * 0.5 + 0.5
    c.tone(smooth(0.60, 0.75, s) * (1 - smooth(0.80, 0.95, r)), '#B06A30', 0.75)
    c.tone(smooth(0.80, 0.90, s) * (1 - smooth(0.75, 0.92, r)), '#F0BE78', 0.8)
    d1, d2, _ = c.cells(16, 16, 2)
    c.tone((1 - smooth(0.10, 0.20, d1)) * smooth(0.55, 0.75, r) * (1 - smooth(0.93, 0.98, r)), '#F2C88A', 0.9)
    c.shine([(46, 60), (66, 42), (92, 34)], 7, 0.55, '#FFF1D0')
    c.shine([(40, 80), (42, 74)], 5, 0.5, '#FFF1D0')


@tile('sauc_terra', 128, 128)
def _(c):
    c.grad([(0, '#D9684E'), (0.42, '#D05C46'), (0.47, '#B94B3E'), (0.52, '#E27659'), (0.90, '#DB6A50'), (0.905, '#FFE0A0'), (0.955, '#FFE0A0'), (0.96, '#C2503F'), (1, '#C2503F')], 'r')


flat('brown_sugar', '#C98B52', '#9E6236')


@item('espresso', '浓缩咖啡', '回复', yaw=-22, pitch=30, collider='cylinder')
def espresso():
    out = plate(6.6, 1.5, 28, 'sauc_terra', rim=0.62, foot=0.5, th=0.3, grp='saucer')
    sauc = out[:]
    c = cup(3.5, 5.0, 'cup_terra', 'cream', 26, 0.56, 0.84, 0.30, hr=0.34, hw=0.95, lip='gold')
    c.append(liquid(3.10, 4.25, 26, 'crema', grp='coffee'))
    for p in c:
        out.append(p.move(0, 0.4, 0.75))
    out += lay(spoon(9.0, 1.05, 'gold', 'Gold', 1.5, 0.35, 0.16, 0.32, 5, 0.1), sauc, 176, 0.9, -4.55)
    for x, y, a in ((-5.0, -1.2, 20), (-4.75, 0.75, 52)):
        out.append(rest(rbox(1.35, 1.35, 1.25, 0.16, 'brown_sugar', 'Food', 1, 40, gloss=0.2).rot('z', a).move(x, y, 0), sauc))
    out += [steam(-1.0, 0.4, 5.8, 4.4, 0.34, 0.6, 0.6, 4), steam(1.0, 0.5, 5.8, 5.2, 0.40, 0.65, 3.0, 4)]
    return out


# ---------------------------------------------------------------- 能量饮料

def bolt2d(c, x, y, s, col, skew=0.0, a=1.0):
    p = np.array([(0.18, -1.0), (-0.62, 0.16), (-0.08, 0.16), (-0.24, 1.0), (0.64, -0.26), (0.08, -0.26), (0.46, -1.0)]) * s
    c.poly(p + [x, y], col, a)


@tile('lab_energy', 330, 250, 'pack')
def _(c):
    c.grad([(0, '#1B2030'), (0.5, '#262E44'), (1, '#161A28')])
    # 电路走线
    g = np.random.default_rng(9)
    for i in range(26):
        x, y = g.uniform(0, 330), g.uniform(0, 250)
        d = g.choice([-1, 1])
        L = g.uniform(14, 34)
        p = [(x, y), (x + L * d, y), (x + (L + 10) * d, y + 10), (x + (L + 10) * d, y + 10 + L * 0.7)]
        c.line(p, '#2F6E5E', 1.3, 0.9, False)
        c.oval(p[-1][0], p[-1][1], 2.2, 2.2, '#3FBF7F')
    X = 165
    c.poly([(X - 78, 250), (X - 24, 0), (X + 78, 0), (X + 24, 250)], '#3FBF7F')
    c.poly([(X - 66, 250), (X - 12, 0), (X + 66, 0), (X + 12, 250)], '#5FE39B')
    bolt2d(c, X + 3, 66, 60, '#17203A')
    bolt2d(c, X, 62, 55, '#FFE84A')
    c.poly([(X + 10, 7), (X - 16, 46), (X - 8, 46), (X + 18, 7)], '#FFFBD0', 0.9)
    c.text(X - 1, 150, '超频', 54, '#FFFFFF', 'poster', stroke=5.0, scol='#17203A', skew=10)
    c.rect(X - 54, 184, X + 48, 200, '#17203A', 3)
    c.text(X - 3, 192, 'OVERCLOCK', 13, '#5FE39B', 'black', gap=1.0)
    c.text(X - 8, 213, '能量饮料', 15, '#17203A', 'black')
    c.text(X - 13, 231, '250ml', 11, '#17203A', 'black')
    panel(c, 34, 92, ('水、白砂糖', '牛磺酸', '维生素B6', '咖啡因'), bg='#5FE39B', fg='#17203A', title='配料表')
    c.text(34, 170, '电压不稳时', 7.6, '#5FE39B', 'bold')
    c.text(34, 181, '请勿连饮三罐', 7.6, '#5FE39B', 'bold')
    barcode(c, 274, 104, 44, 44, 8, '#17203A', '#FFFFFF', '51200 0777')


@item('energy_drink', '能量饮料', '回复', yaw=4, page='pack', collider='cylinder')
def energy_drink():
    return can(2.62, 13.4, 'lab_energy', neck=0.5)


# ---------------------------------------------------------------- 薄荷糖

def mint2d(c, x, y, s, rot=0):
    for q, k in ((-34, 1.0), (34, 0.94)):
        a = math.radians(rot + q - 90)
        u, v = np.array([math.cos(a), math.sin(a)]), np.array([-math.sin(a), math.cos(a)])
        o = np.array([x, y])
        L = s * k
        c.blob([o, o + u * L * 0.35 + v * L * 0.26, o + u * L * 0.75 + v * L * 0.20, o + u * L, o + u * L * 0.75 - v * L * 0.20, o + u * L * 0.35 - v * L * 0.26], '#2FA25F' if q < 0 else '#46BE6E')
        c.line([o + u * L * 0.06, o + u * L * 0.9], '#C9F5CF', s * 0.045, 1, False)
        for t in (0.3, 0.5, 0.7):
            for w in (-1, 1):
                c.line([o + u * L * t, o + u * L * (t + 0.13) + v * w * L * 0.15], '#C9F5CF', s * 0.028, 0.9, False)


@tile('tin_lid', 210, 146, 'pack')
def _(c):
    c.grad([(0, '#D6FBEF'), (0.55, '#8CE6CC'), (1, '#4CC7A5')])
    for i in range(12):
        a = i * 30 + 8
        q0, q1 = math.radians(a), math.radians(a + 11)
        c.poly([(105, 58), (105 + 200 * math.cos(q0), 58 + 200 * math.sin(q0)), (105 + 200 * math.cos(q1), 58 + 200 * math.sin(q1))], '#FFFFFF', 0.30)
    c.oval(105, 48, 34, 31, '#FFFFFF')
    mint2d(c, 105, 70, 44)
    c.text(105, 95, '清醒薄荷糖', 32, '#FFFFFF', 'cute', stroke=4.0, scol='#14745C')
    c.text(105, 120, 'STAY SHARP', 11, '#14745C', 'black', gap=1.4)
    c.text(105, 134, '含一颗，不说胡话', 9, '#14745C', 'bold')
    c.rect(4, 4, 206, 142, None, 18, line='#14745C', lw=2.4)
    c.oval(180, 28, 17, 17, '#FFE36B')
    c.text(180, 24, '无糖', 11.5, '#14745C', 'black')
    c.text(180, 35, '50粒', 8, '#14745C', 'bold')


@tile('tin_side', 128, 24, 'pack')
def _(c):
    c.grad([(0, '#F4FFFB'), (0.3, '#9BE8D1'), (1, '#3FB595')])


@tile('mint', 48, 48)
def _(c):
    c.grad([(0, '#FFFFFF'), (0.6, '#F2FFFA'), (1, '#CFF3E6')])


@item('mints', '薄荷糖', '回复', yaw=-20, pitch=30, page='pack')
def mints():
    W, D = 9.4, 6.4
    out = tray(rrect(W, D, 1.5, 4), 1.9, 0.14, 'tin_side', 'Metal', taper=0.99, floor=0.2, intex='white', bev=0.18, riml='steel')
    lid = slab(rrect(W + 0.3, D + 0.3, 1.6, 4), 0.55, 0.14, 'tin_lid', 'Ware', ang=50, back='tin_lid', uvbox=(-W / 2 - 0.15, -D / 2 - 0.15, W / 2 + 0.15, D / 2 + 0.15))
    out.append(lid.move(0, D / 2 + 0.15, 0).rot('x', 74).move(0, D / 2 + 0.15, 1.55))
    pr = [(0, 0), (0.45, 0.02), (0.68, 0.14), (0.72, 0.26), (0.62, 0.42), (0.35, 0.52), (0, 0.55)]
    g = rng(3)
    pts = [(-3.4 + 1.36 * i + (0.68 if j % 2 else 0) - (0.3 if j % 2 else 0), -1.95 + 1.28 * j, 0.95) for j in range(4) for i in range(6 - (j % 2))]
    for i, (x, y, z) in enumerate(pts):
        q = lathe(pr, 8, 'mint', 'Pale', 180, uv='top', gloss=0.5)
        out.append(q.rot('x', g.uniform(-16, 16)).rot('y', g.uniform(-16, 16)).move(x + g.uniform(-0.08, 0.08), y, z + g.uniform(0, 0.12)))
    for x, y in ((2.6, -4.7), (4.1, -4.2)):
        out.append(lathe(pr, 8, 'mint', 'Pale', 180, uv='top', gloss=0.5).move(x, y, 0))
    for p in mintleaf(1.15):
        out.append(p.rot('z', 190).move(-2.7, -3.75, 0.30))
    return out


# ---------------------------------------------------------------- 暖宝宝

def sun2d(c, x, y, r, col, face=None):
    for i in range(12):
        a = math.radians(i * 30)
        c.line([(x + r * 1.18 * math.cos(a), y + r * 1.18 * math.sin(a)), (x + r * (1.5 if i % 2 else 1.38) * math.cos(a), y + r * (1.5 if i % 2 else 1.38) * math.sin(a))], col, r * 0.17, smooth=False)
    c.oval(x, y, r, r, col)
    if face:
        for s in (-1, 1):
            c.ring(x + s * r * 0.38, y + r * 0.02, r * 0.17, face, r * 0.09, 1, 180, 360)
            c.oval(x + s * r * 0.62, y + r * 0.26, r * 0.15, r * 0.10, '#FF8A73', 0.8)
        c.ring(x, y + r * 0.14, r * 0.22, face, r * 0.09, 1, 20, 160)


@tile('warm_pack', 210, 270, 'pack')
def _(c):
    c.grad([(0, '#FFC24A'), (0.45, '#FF8A3C'), (1, '#EF4A3E')])
    for i in range(14):
        a = i * 360 / 14
        q0, q1 = math.radians(a), math.radians(a + 12)
        c.poly([(105, 128), (105 + 300 * math.cos(q0), 128 + 300 * math.sin(q0)), (105 + 300 * math.cos(q1), 128 + 300 * math.sin(q1))], '#FFE08A', 0.35)
    c.rect(0, 0, 210, 20, '#D8362F')
    c.rect(0, 250, 210, 270, '#D8362F')
    for y in (4, 9, 14, 254, 259, 264):
        c.rect(0, y, 210, y + 1.6, '#F2705A')
    c.text(105, 40, '暖乎乎', 21, '#B3261F', 'cute')
    c.text(105, 82, '暖宝宝', 58, '#FFFFFF', 'cute', stroke=6, scol='#C62E28', fit=180)
    c.rect(20, 118, 190, 139, '#FFFFFF', 10)
    c.text(105, 128.5, '持续发热 12 小时', 15, '#D8362F', 'black')
    sun2d(c, 74, 190, 30, '#FFF1B8', '#C0452B')
    c.oval(168, 172, 23, 23, '#D8362F')
    c.text(168, 166, '53℃', 13, '#FFE36B', 'black')
    c.text(168, 180, '恒温', 10, '#FFFFFF', 'bold')
    c.text(40, 240, '贴身款', 11.5, '#FFFFFF', 'black')
    c.text(168, 240, '10片装', 11.5, '#FFFFFF', 'black')


@tile('warm_pad', 130, 96, 'pack')
def _(c):
    c.grad([(0, '#FFFFFF'), (1, '#FFF4E8')])
    c.rect(5, 5, 125, 91, None, 12, line='#FFB8A0', lw=1.6)
    for i in range(5):
        for j in range(4):
            c.oval(18 + i * 23.5 + (j % 2) * 8, 16 + j * 21, 1.0, 1.0, '#FFD3BE')
    sun2d(c, 65, 44, 17, '#FF9A56', '#8E3420')
    c.text(65, 80, '贴一片，解冻中', 9.5, '#E0523C', 'black')


@tile('warm_pad_b', 65, 48, 'pack')
def _(c):
    """背胶那面：离型纸，中间一道撕口。"""
    c.grad([(0, '#FFF9F0'), (1, '#FFE9D8')])
    for i in range(9):
        c.line([(2 + i * 7.4, 24.6 if i % 2 else 23.4), (6 + i * 7.4, 23.4 if i % 2 else 24.6)], '#E9A98C', 1.1, 1, False)


@item('hand_warmer', '暖宝宝', '回复', yaw=14, page='pack')
def hand_warmer():
    out = pouch(10.6, 13.8, 1.7, 'warm_pack', nu=10, nv=9, seed=3, crimp=1.0, foot=0.45, lean=-7)
    for p in out:
        p.move(0, 0.6, 0)
    ol = rrect(7.4, 5.4, 1.0, 3)
    pad = puff(ol, 1.7, lambda d, p: 0.10 + 0.55 * np.clip(d / 1.2, 0, 1) ** 0.6, lambda d, p: 0.08 + 0.12 * np.clip(d / 1.2, 0, 1), 'warm_pad', 'Pale', 70, backtex='warm_pad_b', gloss=0.1)
    out.append(pad.rot('x', 42).rot('z', 14).move(3.9, -1.54, 1.95))      # 上沿靠着袋子
    return out


# ---------------------------------------------------------------- 流量卡

@tile('simcard', 300, 192, 'pack')
def _(c):
    c.grad([(0, '#55C1F7'), (0.5, '#5B86F2'), (1, '#8A62E8')], 'd')
    for i, r in enumerate((190, 158, 126, 94)):
        c.oval(300, 192, r, r, '#FFFFFF', 0.10)
    c.text(18, 27, '流量卡', 34, '#FFFFFF', 'black', 'lm')
    c.text(140, 21, '镜原通信', 12, '#E6F4FF', 'black', 'lm')
    c.text(140, 35, 'UNLIMITED DATA', 8, '#CFE6FF', 'bold', 'lm')
    c.rect(18, 50, 108, 72, '#FFE36B', 11)
    c.text(63, 61, '不限量 · 不限速', 11, '#3A3C8E', 'black', fit=82)
    c.text(262, 30, '5G', 30, '#FFFFFF', 'black')
    # 信号格
    for i in range(5):
        c.rect(108 + i * 12, 160 - (i + 1) * 9, 117 + i * 12, 160, '#FFFFFF', 2.2)
    c.text(108, 175, '30天有效 · 全城畅用', 10.5, '#FFFFFF', 'black', 'lm')
    # 手机卡位的压痕
    p = fillet([(176, 78), (262, 78), (262, 142), (190, 142), (176, 128)], [6, 6, 6, 3, 3], 3, True)
    c.poly(p, '#FFFFFF', 0.35)


@tile('simcard_b', 180, 116, 'pack')
def _(c):
    c.grad([(0, '#F4F8FF'), (1, '#D9E2FB')], 'd')
    c.rect(0, 14, 180, 32, '#5B86F2')
    c.text(12, 48, '镜原通信', 13, '#3A56B8', 'black', 'lm')
    for i, t in enumerate(('1. 掰下小卡', '2. 插进卡槽', '3. 等信号满格')):
        c.text(12, 66 + i * 14, t, 9.5, '#4A5686', 'bold', 'lm')
    barcode(c, 138, 74, 56, 40, 9, '#2A3350', '#FFFFFF', '30000 0514')


@tile('sim_body', 64, 48, 'pack')
def _(c):
    c.fill('#FFFFFF')


@tile('sim_gold', 64, 56, 'pack')
def _(c):
    c.grad([(0, '#FFE9A6'), (0.5, '#F5C552'), (1, '#DD9C36')], 'd')
    for p in ([(0, 18), (20, 18)], [(0, 37), (20, 37)], [(44, 18), (64, 18)], [(44, 37), (64, 37)], [(20, 0), (20, 56)], [(44, 0), (44, 56)], [(20, 28), (44, 28)]):
        c.line(p, '#A8702A', 1.8, 1, False)
    c.rect(24, 16, 40, 40, '#F9D77A', 4, line='#A8702A', lw=1.6)


@item('sim_card', '流量卡', '回复', yaw=18, pitch=20, page='pack', fill=0.84)
def sim_card():
    W, H = 8.56, 5.5
    card = slab(rrect(W, H, 0.42, 3), 0.10, 0.02, 'simcard', 'Ware', ang=40, back='simcard_b', uvbox=(-W / 2, -H / 2, W / 2, H / 2))

    def chip(k, t=0.12, tex='white'):
        ol = fillet([(-1.25 * k, -0.95 * k), (1.25 * k, -0.95 * k), (1.25 * k, 0.95 * k), (-0.80 * k, 0.95 * k), (-1.25 * k, 0.50 * k)], [0.18 * k] * 3 + [0.08 * k] * 2, 2, True)
        a = slab(ol, t, 0.03, tex, 'Ware', ang=40, gloss=0.4)
        b = slab(rrect(1.45 * k, 1.25 * k, 0.22 * k, 2), 0.05, 0.015, 'sim_gold', 'Gold', ang=40).move(-0.05 * k, -0.05 * k, t)
        return [a, b]
    out = [card] + [p.scale(1, -1, 1).move(1.95, -0.33, 0.10) for p in chip(1.0, 0.08)]
    for p in out:
        p.rot('x', 82).move(0, 0.55, H / 2 - 0.02)
    # 前面立一张掰下来的
    for p in chip(1.32, 0.13):
        out.append(p.scale(1, -1, 1).rot('z', 90).rot('x', 72).rot('z', 16).move(-3.7, -0.30, 1.60))
    # 卡后的小支架，立得住
    out.append(rbox(3.4, 1.3, 0.35, 0.10, 'sim_body', 'Ware', 1).move(0, 0.84, 0.175))
    return out


# ---------------------------------------------------------------- 急救包

@tile('aid_front', 256, 190, 'pack')
def _(c):
    c.grad([(0, '#6EE0A6'), (0.5, '#45C587'), (1, '#2FA56F')])
    c.rect(0, 61, 256, 83, '#FFFFFF', 0, 0.30)
    c.oval(128, 72, 52, 52, '#FFFFFF')
    # 红心里一个白十字。白底红十字是受公约保护的标志，不能拿来当商品图案
    t = np.linspace(0, 2 * math.pi, 60, endpoint=False)
    c.poly(list(zip(128 + 2.42 * 16 * np.sin(t) ** 3, 71 - 2.42 * (13 * np.cos(t) - 5 * np.cos(2 * t) - 2 * np.cos(3 * t) - np.cos(4 * t)))), '#EF5A52')
    c.rect(121, 49, 135, 89, '#FFFFFF', 3)
    c.rect(108, 62, 148, 76, '#FFFFFF', 3)
    c.shine([(97, 58), (101, 47), (110, 41)], 4.0, 0.75)
    c.text(128, 145, '急救包', 28, '#FFFFFF', 'black', stroke=2.6, scol='#1F7F54')
    c.text(128, 168, 'FIRST AID', 10.5, '#E6FFF0', 'black', gap=1.6)


flat('aid_side', '#5BD497', '#2B9C68', 'pack')
flat('aid_top', '#8CEBBB', '#5BD497', 'pack')


@tile('gauze', 96, 64)
def _(c):
    c.grad([(0, '#FFFFFF'), (1, '#F1ECEB')])
    for i in range(16):
        c.line([(0, i * 4 + 2), (96, i * 4 + 2)], '#E2DADF', 0.7, 0.8, False)
    for i in range(24):
        c.line([(i * 4 + 2, 0), (i * 4 + 2, 64)], '#EAE3E6', 0.7, 0.8, False)


@tile('gauze_end', 64, 64)
def _(c):
    c.fill('#FFFDFA')
    t = np.linspace(0, 9 * 2 * math.pi, 260)
    r = 3 + t / (18 * math.pi) * 28
    c.line(np.stack([32 + r * np.cos(t), 32 + r * np.sin(t)], 1), '#CFC4CE', 1.3, smooth=False)


@tile('bandaid', 160, 56)
def _(c):
    c.grad([(0, '#FFD9AE'), (1, '#F2B884')])
    c.rect(54, 0, 106, 56, '#FBE6C6')
    for i in range(5):
        for j in range(4):
            c.oval(62 + i * 9, 13 + j * 10, 1.6, 1.6, '#DDA878')
    for x0 in (6, 114):
        for i in range(5):
            for j in range(4):
                c.oval(x0 + 4 + i * 8, 13 + j * 10, 1.1, 1.1, '#DDA06C')
    c.shine([(16, 7), (40, 6)], 3, 0.6)


@item('first_aid', '急救包', '回复', yaw=24, pitch=25, page='pack')
def first_aid():
    W, D, H = 23, 9, 16.5
    out = [rbox(W, D, H, 2.2, 'aid_side', 'Ware', 3, 60, faces=dict(front='aid_front', back='aid_front', top='aid_top'), grp='case').move(0, 0, H / 2 + 0.3)]
    # 合缝、锁扣、提手、脚垫
    out.append(loaf(rrect(W + 0.24, H + 0.24, 2.3, 4), [(1.0, -0.22), (1.0, 0.22)], 'white', 'Ware', 40, uv='cyl', gloss=0.3).rot('x', 90).move(0, 0, H / 2 + 0.3))
    for x in (-6.6, 6.6):
        out.append(rbox(2.4, 2.4, 1.0, 0.25, 'steel', 'Metal', 1).move(x, 0, H + 0.42))
    p = fillet([(-4.6, 0, H + 0.2), (-4.2, 0, H + 3.2), (4.2, 0, H + 3.2), (4.6, 0, H + 0.2)], [0, 1.3, 1.3, 0], 3)
    out.append(sweep(p, np.stack([np.full(len(p), 0.55), np.full(len(p), 0.85)], 1), 8, 'white', 'Ware', 180, 'flat', up=(0, 1, 0)))
    for x in (-8, 8):
        for y in (-2.8, 2.8):
            out.append(lathe([(0, 0), (0.9, 0), (0.8, 0.5)], 8, 'ink', 'Ware', 40).move(x, y, 0))
    # 绷带卷
    roll = lathe([(0, 0), (2.25, 0), (2.4, 0.15), (2.4, 5.0), (2.25, 5.15), (0, 5.15)], 20, 'gauze', 'Pale', 40, vs=[0.02, 0.05, 0.08, 0.92, 0.95, 0.98])
    cap = disc(2.26, 5.17, 20, 'gauze_end', 'Pale')
    tail = ribbon(spline([(-0.3, -2.40, 2.55), (-1.8, -2.55, 2.55), (-3.4, -2.2, 2.55), (-4.9, -2.7, 2.55)], 5), 4.9, 0.10, 'gauze', 'Pale', up=(0, -1, 0.001), ang=60)
    for q in (roll, cap, tail):
        out.append(q.rot('z', -8).move(-7.6, -7.4, 0))
    # 创可贴
    for a, x, y, z in ((30, 8.8, -7.6, 0.3), (-14, 8.6, -7.4, 0.55)):
        b = slab(rrect(8.2, 2.5, 1.2, 4), 0.16, 0.04, 'bandaid', 'Food', ang=50, uvbox=(-4.1, -1.25, 4.1, 1.25), gloss=0.3)
        out.append(b.rot('z', a).move(x, y, z - 0.25))
    return out


# ---------------------------------------------------------------- 备份硬盘

def buoy2d(c, x, y, r, a, b, rot=0):
    """救生圈：把掉线的队友捞回来。"""
    c.oval(x, y, r, r, a)
    for i in range(4):
        q = [math.radians(rot + i * 90 + d) for d in np.linspace(-20, 20, 8)]
        c.poly([(x + r * math.cos(t), y + r * math.sin(t)) for t in q] + [(x + r * 0.5 * math.cos(t), y + r * 0.5 * math.sin(t)) for t in q[::-1]], b)


@tile('hdd_front', 180, 260, 'pack')
def _(c):
    c.grad([(0, '#F7FBFF'), (1, '#CFE0F6')])
    c.rect(7, 7, 173, 253, None, 16, line='#9CC8EE', lw=2.4)
    c.text(90, 32, 'BACKUP', 22, '#2C4A8A', 'black', gap=1.8)
    buoy2d(c, 90, 104, 49, '#4E8FE0', '#FFFFFF', 45)
    c.oval(90, 104, 25, 25, '#F2F8FF')
    c.poly([(90, 84), (108, 104), (98, 104), (98, 122), (82, 122), (82, 104), (72, 104)], '#2C4A8A')
    c.text(90, 180, '备份', 40, '#2C4A8A', 'black')
    c.text(90, 240, '1TB', 15, '#4E8FE0', 'black')
    c.text(45, 240, '50%', 13, '#2C4A8A', 'black')
    c.text(137, 240, 'USB-C', 10, '#7FA5D6', 'black')


@tile('hdd_front_g', 180, 260, 'pack')
def _(c):
    c.grad([(0, '#FFF6D0'), (0.5, '#FFE28C'), (1, '#F6BE4E')])
    for i in range(18):
        a = i * 20
        q0, q1 = math.radians(a), math.radians(a + 9)
        c.poly([(90, 104), (90 + 260 * math.cos(q0), 104 + 260 * math.sin(q0)), (90 + 260 * math.cos(q1), 104 + 260 * math.sin(q1))], '#FFFFFF', 0.38)
    c.rect(7, 7, 173, 253, None, 16, line='#B9762A', lw=3.0)
    c.rect(13, 13, 167, 247, None, 12, line='#FFF6D0', lw=1.4)
    c.text(90, 33, 'FULL BACKUP', 17, '#7A4418', 'black', gap=0.6)
    c.star(90, 104, 61, 51, 18, '#E39A34')
    c.oval(90, 104, 50, 50, '#FFF6D0')
    buoy2d(c, 90, 104, 46, '#E8483F', '#FFFFFF', 45)
    c.oval(90, 104, 25, 25, '#FFF6D0')
    c.star(90, 105, 20, 9, 5, '#E39A34')
    c.text(90, 180, '完整备份', 34, '#6B3A14', 'black', fit=150)
    c.text(45, 240, '100%', 13, '#7A4418', 'black')
    c.text(90, 240, '∞TB', 15, '#C0452B', 'black')
    c.text(137, 240, 'USB-C', 10, '#9A6426', 'black')


flat('hdd_body', '#5C86CF', '#30508F', 'pack')
flat('hdd_dark', '#33477C', '#22305C', 'pack')
flat('led_on', '#9BFFD0', '#3FE08F', 'pack')
flat('led_off', '#8EA3C6', '#6E83AA', 'pack')
flat('led_gold', '#FFFFFF', '#FFF0A0', 'pack')
flat('cable', '#F6FAFF', '#BFCFE8', 'pack')
flat('cable_g', '#FFF3CF', '#E6C685', 'pack')


def drive(front, body, bodymat, led, lit, cable, plugmat='Metal', trim='steel', full=False):
    W, D, H = 8.6, 2.4, 12.6
    out = []
    z0 = 0.45
    out.append(rbox(W, D, H, 0.85, body, bodymat, 3, 60, grp='body').move(0, 0, H / 2 + z0))
    out.append(slab(rrect(W - 1.0, H - 1.0, 0.7, 3), 0.22, 0.08, front, 'Ware', ang=40, uvbox=(-(W - 1) / 2, -(H - 1) / 2, (W - 1) / 2, (H - 1) / 2)).rot('x', 90).move(0, -D / 2 + 0.06, H / 2 + z0))
    # 底座
    out.append(rbox(W * 0.86, D + 1.5, 0.9, 0.35, 'hdd_dark' if not full else trim, 'Ware' if not full else bodymat, 2, 60).move(0, 0, 0.45))
    # 进度灯条：几格亮着就是救回几成
    n = 10
    for i in range(n):
        x = -(W - 2.4) / 2 + (W - 2.4) * (i + 0.5) / n
        on = i < lit
        b = rbox((W - 2.4) / n * 0.72, 0.22, 0.85, 0.06, led if on else 'led_off', 'Glow' if on else 'Ware', 1, 40, em=0.9 if on else 0, lw=0.5)
        out.append(b.move(x, -D / 2 - 0.20, H * 0.205 + z0))
    # 侧面散热鳍
    for i in range(6):
        for s in (-1, 1):
            out.append(rbox(0.18, D * 0.62, 0.36, 0.08, trim, 'Metal' if not full else 'Gold', 1, 40, lw=0.5).move(s * (W / 2 + 0.02), 0, H * 0.40 + i * 0.95 + z0))
    # 数据线：从顶上出来，绕到右边落地
    out.append(rbox(1.7, 0.95, 0.9, 0.2, trim, plugmat, 1).move(1.9, 0, H + z0 + 0.35))
    p = spline([(1.9, 0, H + z0 + 0.7), (2.1, 0.1, H + z0 + 2.2), (4.3, 0.3, H + z0 + 2.9), (6.3, 0.2, H + z0 + 0.4), (6.7, -0.3, 8.0), (6.3, -1.0, 3.6), (7.0, -2.3, 0.75), (8.6, -3.2, 0.45)], 26)
    out.append(sweep(p, 0.30, 7, cable, 'Ware', 180, 'flat', lw=0.9))
    a = -31
    out.append(rbox(1.9, 1.35, 0.75, 0.18, cable, 'Ware', 1).rot('z', a).move(9.3, -3.62, 0.45))
    out.append(rbox(1.2, 1.0, 0.42, 0.06, trim, plugmat, 1).rot('z', a).move(10.6, -4.40, 0.45))
    return out


@item('backup_drive', '备份', '回复', yaw=20, pitch=22, page='pack', lamps=[dict(pos=[0, 0.03, 0.02], color='#5CFFB0', range=0.5)])
def backup_drive():
    return drive('hdd_front', 'hdd_body', 'Ware', 'led_on', 5, 'cable')


@item('backup_full', '完整备份', '回复', yaw=20, pitch=22, page='pack', lamps=[dict(pos=[0, 0.03, 0.02], color='#FFD873', range=0.7)])
def backup_full():
    out = drive('hdd_front_g', 'gold', 'Gold', 'led_gold', 10, 'cable_g', 'Gold', 'gold_d', True)
    # 顶上的小皇冠和两侧金边
    n = 5
    cr = np.array([(-1.9, 0)] + [q for i in range(n) for q in ((-1.9 + 3.8 * (i + 0.5) / n - 0.22, 1.5 + (0.45 if i == 2 else (0.2 if i in (1, 3) else 0))), (-1.9 + 3.8 * (i + 1) / n, 0.72 if i < n - 1 else 0))])
    crown = slab(cr[::-1], 0.55, 0.1, 'gold', 'Gold', ang=40)
    out.append(crown.rot('x', 90).move(-1.6, 0.28, 13.0))
    for i, (x, h) in enumerate(((-3.28, 1.55), (-2.52, 1.75), (-1.76 + 0.0, 2.0), (-1.0, 1.75), (-0.24, 1.55))):
        out.append(ball(0.26, 0.26, 0.26, 7, 4, 'led_gold', 'Gold', gloss=1).move(x - 0.06, 0, 13.0 + h + 0.15))
    for x in (-1, 1):
        out.append(rbox(0.5, 2.75, 13.1, 0.2, 'gold_d', 'Gold', 1, 60).move(x * 3.55, 0, 6.75))
    for x, y, z, s in ((-5.6, -1.4, 11.8, 1.5), (4.9, -1.6, 9.0, 0.9), (-5.2, -1.6, 4.0, 0.8)):
        out += dress(sparkle(x, y, z, s, 20))
    return out
