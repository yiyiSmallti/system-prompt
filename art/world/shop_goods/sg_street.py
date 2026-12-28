"""夜市的吃食：章鱼烧、烤鸟串、苹果糖、可丽饼、鲷鱼烧、冰棍、烤红薯、豆花、糖画、关东煮。"""
from sg_cafe import *


# ---------------------------------------------------------------- 章鱼烧

@tile('tako', 128, 96)
def _(c):
    c.grad([(0, '#D98A3C'), (0.35, '#E9A64E'), (0.6, '#EDB560'), (0.85, '#DC9040'), (1, '#B9682E')])
    n = c.noise(5, 7, 1)
    c.tone(smooth(0.50, 0.56, n), '#C87434', 0.85)
    c.tone(smooth(0.60, 0.65, n), '#A9562A', 0.85)
    c.tone(smooth(0.70, 0.74, n), '#84401F', 0.8)
    n = c.noise(7, 9, 9)
    c.tone(smooth(0.62, 0.68, n), '#FFD890', 0.8)


flat('mayo', '#FFFBE6', '#FFF0C4')
flat('aonori', '#4E9E3E', '#2C6E34')


@tile('bonito', 64, 32)
def _(c):
    c.grad([(0, '#F0B9A0'), (0.5, '#E39B84'), (1, '#C97462')])
    for i in range(9):
        c.line([(i * 8, 0), (i * 8 + 5, 16), (i * 8 - 1, 32)], '#F8D6C2' if i % 2 else '#B9604F', 2.2, 0.55)


@tile('boat', 128, 64)
def _(c):
    c.grad([(0, '#F7E3BB'), (1, '#E9C893')])
    for i in range(11):
        y = 3 + i * 6
        c.line([(0, y), (40, y + 1.5), (90, y - 1), (128, y + 0.8)], '#D9AE73', 1.3, 0.55)
    c.rect(0, 0, 128, 4, '#FFF3D8')


@item('takoyaki', '章鱼烧', '小吃', yaw=-24, pitch=32)
def takoyaki():
    out = []
    # 木舟盒：两头翘起的船形
    W, L, H = 9.4, 17.6, 2.5

    def hull(k, z):
        def fn(u, v):
            a = u * 2 * math.pi - math.pi / 2
            s = (0.80 + 0.20 * v) * k
            c, q = np.cos(a), np.sin(a)
            x = np.sign(c) * np.abs(c) ** 0.55 * L / 2 * s
            y = np.sign(q) * np.abs(q) ** 0.62 * W / 2 * s
            lift = 0.55 * (np.abs(x) / (L / 2)) ** 3 * v
            return np.stack([x, y, z + (H - z) * v + lift], -1)
        return fn
    out.append(grid(28, 2, hull(1.0, 0.0), 'boat', 'Wood', 60, grp='boat'))
    out.append(grid(28, 2, hull(0.965, 0.25), 'boat', 'Wood', 60, flip=True, grp='boat'))
    n = seg(28)
    for k, z, f in ((0.80 * 1.0, 0.0, 1), (0.80 * 0.965, 0.25, 0)):
        a = np.arange(n) / n * 2 * math.pi - math.pi / 2
        lp = np.stack([np.sign(np.cos(a)) * np.abs(np.cos(a)) ** 0.55 * L / 2 * k, np.sign(np.sin(a)) * np.abs(np.sin(a)) ** 0.62 * W / 2 * k, np.full(n, z)], 1)
        out.append(fan(lp[::-1] if f else lp, 'boat', 'Wood', uvs=0.5 + lp[:, :2] / [L, W] * 0.9, grp='boat'))
    top = grid(28, 1, lambda u, v: hull(1.0, 0.0)(u, np.ones_like(v)) * (1 - v)[..., None] + hull(0.965, 0.25)(u, np.ones_like(v)) * v[..., None], 'boat', 'Wood', 60, grp='boat')
    out.append(top)
    R = 2.12
    cs = [(x, y, 0.25 + R * 0.95) for y in (1.95, -1.95) for x in (-4.35, 0, 4.35)]
    g = rng(4)
    balls, sauce = [], []
    for i, (x, y, z) in enumerate(cs):
        x, y = x + g.uniform(-0.1, 0.1), y + g.uniform(-0.08, 0.08)
        d1 = lambda d, i=i: 1 + 0.055 * noise3(d, 20 + i, 3.2)
        b = ball(R, R, R * 0.97, 11, 6, 'tako', 'Food', 180, d1, gloss=0.45, grp='tako%d' % i)
        balls.append(b.rot('z', i * 63).move(x, y, z))
        ph = g.uniform(0, 6)

        def cap(d, i=i, ph=ph):
            return 1.035 + 0.055 * noise3(d, 20 + i, 3.2)
        s = ball(R, R, R * 0.97, 16, 4, 'tako_sauce', 'Food', 180, cap, uv='top', z0=30, gloss=0.95, gp=70, lw=0.7)
        rad = np.hypot(s.v[:, 0], s.v[:, 1])
        th = np.arctan2(s.v[:, 1], s.v[:, 0])
        low = s.v[:, 2] < s.v[:, 2].min() + 0.01
        # 酱汁边缘往下淌
        drip = 0.30 * np.sin(th * 3 + ph) + 0.22 * np.sin(th * 5 + ph * 2)
        s.v[low, 2] -= (0.38 + drip[low]) * 1.0
        k = np.sqrt(np.clip(1 - ((s.v[low, 2]) / (R * 0.97)) ** 2, 0.05, 1)) * R * 1.03 / np.maximum(rad[low], 1e-6)
        s.v[low, 0] *= k
        s.v[low, 1] *= k
        sauce.append(s.rot('z', i * 63).move(x, y, z))
    out += balls + sauce

    def top_z(x, y):
        z = np.full(np.shape(x), 3.3)
        for q in balls:
            c = (q.v.min(0) + q.v.max(0)) / 2
            r2 = (R * 1.09) ** 2 - (x - c[0]) ** 2 - (y - c[1]) ** 2
            z = np.maximum(z, np.where(r2 > 0, c[2] + np.sqrt(np.maximum(r2, 0)) * 0.97, 0))
        return z
    for k, y0 in enumerate((1.95, -1.95)):
        t = np.linspace(0, 1, seg(40) + 1)
        x = -6.0 + 12.0 * t
        y = y0 + 1.25 * (2 / math.pi) * np.arcsin(np.sin(t * math.pi * 11 + k)) * 1.0
        z = top_z(x, y)
        z = np.convolve(np.pad(z, 2, mode='edge'), np.ones(5) / 5, 'valid')
        out.append(sweep(np.stack([x, y, z + 0.06], 1), 0.17, 4, 'mayo', 'Pale', 180, 'round', caps=1, gloss=0.8, lw=0.55))
    base = join([b for b in balls]).copy()
    with quality(1):
        base = join([ball(R * 1.06, R * 1.06, R * 1.05, 10, 6, 'tako', 'Food').move(*c) for c in cs])
    up = lambda p, n: n[2] > 0.45
    out.append(flecks(base, 42, 8, 'aonori', 'Leaf', 0.17, up, 1.5, 0.05, 4))
    # 木鱼花：卷边的薄片
    for i, (x, y, r, s) in enumerate(((-3.6, 1.2, 20, 1.0), (-0.4, -1.1, 110, 1.1), (3.6, 1.7, 60, 1.05), (4.6, -1.6, 150, 0.95), (-4.6, -1.6, 75, 1.0), (1.2, 2.2, -15, 0.95), (2.2, -0.2, 35, 1.1))):
        def fl(u, v, i=i):
            a = (u - 0.5) * 2.6
            return np.stack([1.15 * np.sin(a) * 0.9, (v - 0.5) * 1.0, 0.55 * (np.cos(a) - 0.4) * (1 if i % 2 else -0.8) + 0.25 * np.sin(v * 3 + i)], -1)
        f = gridsheet(4, 1, fl, 0.03, 'bonito', 'Food', 180, gloss=0.2, sss=0.9, lw=0.6)
        out.append(f.scale(s).rot('x', 20 * (-1) ** i).rot('z', r).move(x, y, float(top_z(np.array([x]), np.array([y]))[0]) + 0.35))
    # 竹签
    for x, y, a in ((4.7, -2.4, -28),):
        out.append(rod((0, 0, -1.2), (0, 0, 6.6), 0.11, 0.13, 6, 'bamboo', 'Wood', 'round').rot('y', 24).rot('z', a).move(x, y, 5.0))
    return out


# ---------------------------------------------------------------- 烤鸟串

@tile('yaki', 128, 96)
def _(c):
    c.grad([(0, '#C9642A'), (0.35, '#D97A34'), (0.7, '#B4521F'), (1, '#8A3816')])
    n = c.noise(5, 6, 2)
    c.tone(smooth(0.52, 0.58, n), '#EFA24E', 0.8)
    c.tone(smooth(0.66, 0.71, n), '#FFC777', 0.7)
    n = c.noise(4, 7, 9)
    c.tone(smooth(0.60, 0.65, n), '#6E2A12', 0.85)
    c.tone(smooth(0.70, 0.74, n), '#431A10', 0.85)


@tile('negi', 64, 48)
def _(c):
    c.grad([(0, '#FBFDEB'), (0.45, '#E4F3B8'), (1, '#8CC45E')])
    for i in range(6):
        c.line([(i * 11, 0), (i * 11 + 1, 48)], '#C3DE8E', 1.0, 0.8, False)
    for y in (12, 25, 38):
        for i in range(4):
            c.line([(i * 16 + y % 5, y), (i * 16 + 10 + y % 5, y + 1)], '#8A5228', 3.4, 0.8, taper=(0.3, 0.3))


@tile('negi_end', 32, 32)
def _(c):
    c.fill('#F4FAE0')
    for r in (13, 9, 5):
        c.ring(16, 16, r, '#A9CF7C', 1.5)


@tile('slate', 192, 96, 'pack')
def _(c):
    c.grad([(0, '#54688E'), (1, '#3B4C70')])
    n = c.noise(4, 7, 2)
    c.tone(smooth(0.55, 0.62, n), '#5F75A0', 0.7)
    c.rect(3, 3, 189, 93, None, 9, line='#8FA6D0', lw=1.8)
    for x, y in ((24, 78), (36, 84), (168, 16)):
        c.oval(x, y, 2.2, 2.2, '#B7C9EA')


@tile('shichimi', 24, 24)
def _(c):
    c.grad([(0, '#F25A2E'), (0.5, '#FFB23E'), (1, '#6CA83E')])


@item('yakitori', '烤鸟串', '小吃', yaw=-18, pitch=36, fill=0.90)
def yakitori():
    out = []
    ol = rrect(20.6, 11.0, 1.8, 3)
    out += tray(ol, 1.3, 0.5, 'slate', taper=0.95, floor=0.45, bev=0.2, intex='slate', grp='dish')
    out[-2].fx['aomin'] = 0.85
    f = 0.45
    g = rng(6)
    base = []
    for i, (y, a, dx) in enumerate(((3.0, 3, 0.4), (0.0, -2, -0.3), (-3.0, 2, 0.6))):
        ps = [rod((-9.0, 0, 1.45), (9.8, 0, 1.45), 0.13, 0.17, 5, 'bamboo', 'Wood', 'round')]
        x = -7.0
        for j in range(5):
            if j in (1, 3):
                k = lathe([(0, -1.15), (0.92, -1.10), (0.98, 0), (0.92, 1.10), (0, 1.15)], 9, 'negi', 'Leaf', 60, vs=[0, 0.02, 0.5, 0.98, 1], gloss=0.6)
                k.rot('y', 90).rot('x', g.uniform(0, 90))
                ps.append(k.move(x + 1.05, 0, 1.42))
                x += 2.05
            else:
                r = g.uniform(1.48, 1.66)
                t = g.uniform(-20, 20)
                make = lambda: nugget(r, 90 + i * 7 + j, 'yaki', 9, 6, 0.19, 0.98, 0.90, gloss=1.0, gp=26).rot('x', t).move(x + 1.35, 0, 1.52)
                ps.append(make())
                with quality(1):
                    base.append(make().rot('z', a).move(dx, y, f))
                x += 2.62
        for p in ps:
            out.append(p.rot('z', a).move(dx, y, f))
    b = join(base)
    out.append(flecks(b, 34, 4, 'sesame_w', 'Food', 0.20, lambda p, n: n[2] > 0.55, 1.8, 0.07, 4))
    out.append(flecks(b, 26, 14, 'shichimi', 'Food', 0.16, lambda p, n: n[2] > 0.55, 1.2, 0.07, 4))
    for x, y, a in ((7.6, -3.7, -22),):
        w = lathe([(0, 0), (1.55, 0.05), (1.62, 0.45), (1.55, 0.85), (0, 0.9)], 14, 'lemon', 'Food', 50, uv='top', span=360, gloss=0.6)
        out.append(w.rot('x', 62).rot('z', a).move(x, y, f + 1.45))
    for x, y, h, ph in ((-2.6, 1.2, 4.6, 0.6), (2.2, 0.6, 5.4, 2.9)):
        out.append(steam(x, y, f + 3.3, h, 0.46, 0.85, ph))
    return out


# ---------------------------------------------------------------- 苹果糖

@tile('candy', 192, 128)
def _(c):
    c.grad([(0, '#FFB05A'), (0.10, '#FF7A4A'), (0.26, '#F5343C'), (0.65, '#DD1A30'), (1, '#A80F2A')])
    n = c.noise(3, 4, 4)
    c.tone(smooth(0.55, 0.65, n), '#FF5148', 0.55)
    g = np.random.default_rng(8)
    for i in range(46):         # 从果柄窝往下拉的细竖纹
        x, y, l = g.uniform(0, 192), g.uniform(8, 60), g.uniform(16, 52)
        c.line([(x, y), (x + g.uniform(-2, 2), y + l)], ['#FF8A5E', '#C40F28', '#FF6A55'][i % 3], g.uniform(0.9, 2.0), 0.55, taper=(0.4, 0.5))
    for i in range(20):         # 糖壳里的小气泡
        x, y, r = g.uniform(4, 188), g.uniform(26, 112), g.uniform(1.0, 2.6)
        c.oval(x, y, r, r, '#FFB3A0', 0.55)
        c.oval(x - r * 0.3, y - r * 0.3, r * 0.4, r * 0.4, '#FFF1E8', 0.9)


@tile('sugar_red', 96, 96)
def _(c):
    c.grad([(0, '#FF5A55'), (0.7, '#E3202F'), (1, '#FF7A6A')], 'r')


@item('candy_apple', '苹果糖', '小吃', yaw=-14, pitch=20, collider='cylinder', fill=0.86)
def candy_apple():
    out = []
    # 倒着立：糖壳在下面摊成一圈
    pr = spline([(0, 0.30), (1.55, 0.14), (2.62, 0.86), (3.42, 2.35), (3.80, 4.05), (3.58, 5.45), (2.72, 6.42), (1.62, 6.66), (0.80, 6.20), (0.40, 5.62), (0, 5.50)], 14)
    a = lathe(pr, 24, 'candy', 'Food', 180, rmul=lambda th, z: 1 + 0.030 * np.cos(th * 5 + 0.4) * np.clip(1.15 - z / 6, 0.25, 1) ** 1.5, gloss=1.35, gp=24, sss=1.0, rim=0.9, grp='apple')
    out.append(a)
    rm = lambda th, z: 1 + 0.07 * np.sin(th * 3 + 0.7) + 0.045 * np.sin(th * 5 + 2)
    base = lathe([(0, 0), (4.05, 0), (4.30, 0.18), (4.05, 0.42), (3.0, 0.52), (2.2, 0.95), (1.6, 1.2)], 24, 'sugar_red', 'Food', 180, uv='top', box=4.6, rmul=rm, gloss=1.2, gp=50, sss=1.0, grp='pool')
    out.append(base)
    # 竹签和纸蝴蝶结
    out.append(rod((0, 0, 5.0), (0.35, 0.15, 14.2), 0.30, 0.30, 8, 'wood_l', 'Wood', 'round'))
    for p in flatbow(1.0):
        out.append(p.set(cast=0, noao=1).rot('x', -14).rot('z', 12).move(0.06, -0.50, 8.0))
    out.append(lathe([(0.36, -0.42), (0.44, -0.3), (0.44, 0.3), (0.36, 0.42)], 10, 'bow_w', 'Ware', 60).move(0.08, 0.03, 8.1))
    # 小糖渣
    g = rng(3)
    for i in range(7):
        q = g.uniform(-3.0, 0.2)
        r = g.uniform(4.9, 6.0)
        s = g.uniform(0.18, 0.34)
        out.append(rbox(s * 2, s * 1.5, s * 1.1, s * 0.3, 'sugar_red', 'Food', 1, 30, gloss=1.2, lw=0.7).rot('z', g.uniform(0, 90)).move(r * math.cos(q), r * math.sin(q), s * 0.55))
    out += dress(sparkle(-2.3, -3.4, 5.5, 1.05, -14), sparkle(3.7, -2.2, 6.6, 0.75, -14))
    return out


flat('bow_w', '#FFE28A', '#F2B63C')


@tile('bow_f', 128, 96)
def _(c):
    """正面看的纸蝴蝶结：两只环里有阴着的里子。"""
    c.grad([(0, '#FFE99A'), (0.6, '#FFD25E'), (1, '#F2AE36')])
    for q in (-1, 1):
        X = lambda x, y: (64 + q * x * 24, 40 - y * 24)
        c.blob([X(0.55, 0.05), X(1.25, 0.62), X(2.05, 0.62), X(2.15, 0.0), X(1.95, -0.42), X(1.2, -0.30)], '#D9862A')
        c.blob([X(0.70, 0.06), X(1.30, 0.50), X(1.85, 0.40), X(1.9, 0.05), X(1.3, -0.02)], '#B8661C')
        c.line([X(0.5, 0.45), X(1.3, 1.02), X(2.1, 1.0)], '#FFF8D2', 3.0, taper=(0.3, 0.4))
        c.line([X(0.35, -0.55), X(0.85, -1.5)], '#D9862A', 2.4, 0.9, taper=(0.1, 0.5))


def flatbow(s, tex='bow_f', knot='bow_w', mat='Pale'):
    """蝴蝶结，朝 -Y：两只环、两条尾、中间一个结。"""
    out = []
    lp = [(0.15, 0.20), (0.75, 0.80), (1.55, 1.22), (2.30, 1.05), (2.48, 0.25), (2.25, -0.55), (1.45, -0.58), (0.65, -0.35), (0.15, -0.20)]
    tl = [(0.10, -0.10), (0.55, -0.20), (1.05, -1.05), (1.62, -1.72), (1.02, -1.62), (0.66, -2.05), (0.32, -1.10)]
    box = (-2.667 * s, -2.333 * s, 2.667 * s, 1.667 * s)
    for q in (1, -1):
        for pts, h, y in ((tl, 0.10, 0.12), (lp, 0.34, 0.0)):
            o = catmull(np.array(pts) * [q * s, s], True, seg(1)) if pts is lp else np.array(pts) * [q * s, s]
            p = puff(o, 0.0 if pts is tl else 0.7 * s, lambda d, _p, h=h: h * s * np.clip(d / (0.5 * s), 0, 1) ** 0.5 + 0.03, lambda d, _p: 0.05 + 0 * d, tex, mat, 180, uvbox=box, gloss=0.7, grp='bw%d%d' % (q, pts is lp))
            out.append(p.rot('x', 90).move(0, y * s, 0))
    out.append(ball(0.46 * s, 0.36 * s, 0.50 * s, 9, 6, knot, mat, 180, gloss=0.9))
    return out


# ---------------------------------------------------------------- 可丽饼

@tile('crepe_t', 192, 128)
def _(c):
    c.grad([(0, '#FCE3A2'), (0.5, '#F9D585'), (1, '#EDBB62')])
    n = c.noise(5, 7, 3)
    c.tone(smooth(0.54, 0.60, n), '#E8A950', 0.8)
    c.tone(smooth(0.63, 0.68, n), '#C77D34', 0.8)
    c.tone(smooth(0.73, 0.77, n), '#A35C26', 0.7)
    n = c.noise(9, 12, 6)
    c.tone(smooth(0.68, 0.73, n), '#C98238', 0.6)


@tile('crepe_paper', 256, 160, 'pack')
def _(c):
    c.fill('#FFFFFF')
    for i in range(10):
        c.poly([(i * 25.6, 0), (i * 25.6 + 12.8, 0), (i * 25.6 + 12.8, 160), (i * 25.6, 160)], '#FFD0DF')
    c.rect(0, 0, 256, 8, '#F2799E')
    c.oval(128, 62, 37, 37, '#FFFFFF')
    c.ring(128, 62, 37, '#F2799E', 3)
    c.text(128, 53, '可丽饼', 21, '#D8567F', 'cute')
    c.text(128, 73, 'CREPE', 10.5, '#7A4A34', 'black', gap=0.8)
    c.star(128, 88, 5, 2.4, 5, '#FFC93E')


@tile('banana', 64, 64)
def _(c):
    c.fill('#F7D66A')
    c.oval(32, 32, 29, 29, '#FFF4C4')
    c.oval(32, 32, 14, 14, '#FBE59A')
    for i in range(3):
        a = math.radians(i * 120 - 90)
        for k in (5, 10):
            c.oval(32 + k * math.cos(a), 32 + k * math.sin(a), 1.7, 1.2, '#9A6B34', 1, i * 120 - 90)


@item('crepe', '可丽饼', '小吃', yaw=-12, pitch=20, fill=0.88)
def crepe():
    out = []
    # 木托：圆孔里插着纸筒
    out.append(slab(circle(3.7, 20), 1.5, 0.25, 'wood_l', 'Wood', nb=1, ang=50, sidetex='wood_l'))

    def cone(r0, r1, z0, z1):
        def fn(u, v):
            a = (u - 0.5) * 2 * math.pi - math.pi / 2
            r = r0 + (r1 - r0) * v
            return np.stack([r * np.cos(a), r * np.sin(a), np.broadcast_to(z0 + (z1 - z0) * v, a.shape)], -1)
        return fn
    n = 22
    # 上下口差五倍多，按比例分七排；只分一排的话，字会在每块梯形的对角线上断开
    k = 4.25 / 0.75
    paper = grid(n, 7, lambda u, v: cone(0.75, 4.25, 0.9, 11.3)(u, (k ** v - 1) / (k - 1)), 'crepe_paper', 'Ware', 60, gloss=0.15, grp='paper')
    paper.uv[..., 1] = (paper.v[paper.f][..., 2] - 0.9) / 10.4
    out.append(paper)
    # 饼皮：比纸高一圈，边是波浪，前低后高
    def skin(k, off):
        def fn(u, v):
            a = (u - 0.5) * 2 * math.pi - math.pi / 2
            r = (2.2 + 2.75 * v) * k + off
            z = 6.5 + 7.3 * v + 1.7 * v * np.sin(a) + 0.28 * v * np.sin(a * 5 + 0.6) + 0.18 * v * np.sin(a * 9)
            r = r + 0.22 * v ** 2 * np.sin(a * 5) + 0.35 * v ** 6
            return np.stack([r * np.cos(a), r * np.sin(a) * 0.94, z], -1)
        return fn
    out.append(grid(n, 3, skin(1.0, 0.0), 'crepe_t', 'Food', 100, gloss=0.25, grp='skin'))
    out.append(grid(n, 3, skin(0.95, -0.1), 'crepe_t', 'Food', 100, flip=True, gloss=0.2, grp='skin'))
    u = np.linspace(0, 1, seg(n) + 1)
    e0, e1 = skin(1.0, 0.0)(u, np.ones_like(u)), skin(0.95, -0.1)(u, np.ones_like(u))
    out.append(surf(np.stack([e0, e1]), np.stack([np.stack([u, np.full_like(u, 0.95)], 1)] * 2), 'crepe_t', 'Food', 30, grp='skin'))
    # 折过来压在前面的那一角
    def fold(u, v):
        a = -math.pi / 2 + (-0.95 + 1.55 * u) - 0.28 * (1 - v)
        r = 2.2 + 2.75 * v + 0.16 + 0.10 * u
        z = 6.5 + 7.3 * v + 1.7 * v * np.sin(a) + 0.35 * u + 0.18 * np.sin(u * 7)
        return np.stack([r * np.cos(a), r * np.sin(a) * 0.94, z], -1)
    out.append(gridsheet(6, 3, fold, 0.14, 'crepe_t', 'Food', 80, gloss=0.25, grp='fold'))
    # 奶油、草莓、香蕉、巧克力酱
    z = 12.4
    out.append(disc(3.45, z - 0.4, 14, 'cream', 'Pale', 1, lambda x, y: 0.9 - 0.05 * (x * x + y * y), 180).move(0, -0.3, 0))
    for i, (x, y, r, h, zz) in enumerate(((-1.7, -1.0, 2.0, 2.7, 0.0), (1.7, -1.1, 2.0, 2.6, 0.0), (0.0, 0.95, 2.35, 3.6, 0.6))):
        out.append(swirl(r, h, ridges=6, n=14, m=4, amp=0.2, grp='sw%d' % i).move(x, y, z + zz - 0.4 - 0.03 * i))
    for x, y, zz, rx, rz, s in ((-2.5, 0.9, 2.6, 26, 30, 1.0), (2.5, 0.6, 2.5, 24, -34, 1.0), (0.05, -2.5, 1.35, 30, 0, 1.0)):
        o = np.array([(0, -1.5), (0.75, -0.85), (1.16, 0.15), (1.0, 0.95), (0.45, 1.2), (0, 1.05), (-0.45, 1.2), (-1.0, 0.95), (-1.16, 0.15), (-0.75, -0.85)]) * 1.12
        b = puff(catmull(o, True, seg(1)), 0, lambda d, p: 0.05 + 0 * d, dome(1.0, 0.75), 'berry_cut', 'Food', 60, backtex='berry', extra=[(0, 0.2), (0, -0.6)], gloss=0.7)
        out.append(b.rot('x', 90 - rx).rot('z', rz).move(x, y, z + zz))
    for x, y, zz, rx, rz in ((-1.45, -2.75, 1.0, 34, -14), (1.6, -2.7, 1.05, 34, 16)):
        out.append(slab(circle(1.05, 11), 0.5, 0.08, 'banana', 'Food', ang=50, gloss=0.4).rot('x', 90 - rx).rot('z', rz).move(x, y, z + zz))
    s = np.linspace(0, 1, seg(22) + 1)
    X = -2.6 + 5.2 * s
    Y = -0.2 + 1.5 * np.sin(s * 4.2 * math.pi)
    cs = ((-1.7, -1.0, 2.0, 2.7, 0.0), (1.7, -1.1, 2.0, 2.6, 0.0), (0.0, 0.95, 2.35, 3.6, 0.6))
    Z = np.full_like(X, z + 0.6)
    for x, y, r, h, zz in cs:
        q = np.hypot(X - x, Y - y) / r
        Z = np.maximum(Z, z + zz - 0.4 + h * (1 - np.clip(q, 0, 1) ** 1.35))
    Z = np.convolve(np.pad(Z, 1, mode='edge'), np.ones(3) / 3, 'valid')
    out.append(sweep(np.stack([X, Y, Z + 0.12], 1), 0.17, 4, 'choco', 'Food', 180, 'round', caps=1, gloss=1.0, gp=50, lw=0.7))
    for x, y, rx, ry in ((1.2, 2.3, -12, 14),):
        out.append(lathe([(0, 0), (0.32, 0.05), (0.33, 7.2), (0.25, 7.5), (0, 7.6)], 7, 'pocky', 'Food', 60, vs=[0, 0.01, 0.97, 0.99, 1], gloss=0.6).rot('x', rx).rot('y', ry).move(x, y, z - 0.4))
    return out


# ---------------------------------------------------------------- 鲷鱼烧

TAI = [(-4.55, 0.15), (-4.15, 1.35), (-3.0, 2.35), (-1.3, 2.95), (0.6, 2.75), (2.2, 1.85), (3.3, 0.95), (4.1, 1.75), (5.35, 2.65), (5.55, 1.55), (5.0, 0.25), (5.6, -1.15), (5.3, -2.15), (4.0, -1.3), (3.2, -0.65),
       (2.1, -1.65), (0.5, -2.45), (-1.5, -2.60), (-3.2, -1.95), (-4.3, -1.0)]


@tile('tai', 320, 176)
def _(c):
    s = 320 / 10.6
    X = lambda p: [((a + 4.8) * s, (2.98 - b) * s) for a, b in p]
    c.grad([(0, '#F2B458'), (0.45, '#E59C40'), (1, '#C97A2C')])
    n = c.noise(4, 7, 3)
    c.tone(smooth(0.55, 0.62, n), '#D48434', 0.7)
    c.tone(smooth(0.68, 0.74, n), '#B5642A', 0.55)
    dk, lt = '#9A5220', '#FFD98C'
    # 鳞
    for j in range(6):
        for i in range(7):
            a, b = -0.85 + i * 0.66 + (j % 2) * 0.33, 1.75 - j * 0.66
            if (a - 0.4) ** 2 / 9.2 + b ** 2 / 4.6 < 1 and a > -1.35:
                q = X([(a, b)])[0]
                c.ring(q[0], q[1] - 3, 10.5, dk, 2.2, 0.85, 20, 160)
                c.ring(q[0], q[1] - 5, 10.5, lt, 1.4, 0.8, 30, 150)
    # 鳃盖、眼、嘴
    c.line(X([(-1.75, 2.25), (-1.30, 1.1), (-1.35, -0.4), (-1.95, -1.75)]), dk, 4.4)
    c.line(X([(-1.95, 2.15), (-1.52, 1.1), (-1.57, -0.4), (-2.15, -1.65)]), lt, 2.2, 0.85)
    e = X([(-2.95, 0.75)])[0]
    c.oval(e[0], e[1], 13, 13, dk)
    c.oval(e[0], e[1], 9.5, 9.5, '#FFE3A2')
    c.oval(e[0] + 0.5, e[1], 5.6, 5.6, '#5E2D14')
    c.speck(e[0] - 2, e[1] - 2.4, 2, 1)
    c.line(X([(-4.35, -0.25), (-3.75, -0.42), (-3.35, -0.25)]), dk, 4)
    # 鳍和尾的棱
    for k in range(5):
        c.line(X([(3.7 + 0.1 * k, 0.55 - k * 0.22), (5.2, 1.9 - k * 0.95)]), dk, 2.6, 0.9, False)
    c.blob(X([(-0.75, -0.55), (0.55, -0.35), (0.85, -1.15), (-0.1, -1.55)]), '#D98B36')
    c.line(X([(-0.75, -0.55), (0.55, -0.35), (0.85, -1.15), (-0.1, -1.55)]), dk, 2.6, closed=True)
    for k in range(3):
        c.line(X([(-0.5 + 0.1 * k, -0.7 - k * 0.2), (0.6, -0.5 - k * 0.3)]), dk, 1.8, 0.9, False)
    for k in range(7):
        a = -2.0 + k * 0.62
        c.line(X([(a, 2.75 - 0.10 * (k - 1.5) ** 2 * 0.5), (a + 0.18, 2.30 - 0.10 * (k - 1.5) ** 2 * 0.5)]), dk, 2.4, 0.85, False)


@tile('anko', 96, 96)
def _(c):
    c.fill('#5A2230')
    g = np.random.default_rng(4)
    for i in range(110):
        x, y, a = g.uniform(0, 96), g.uniform(0, 96), g.uniform(0, 180)
        c.oval(x, y + 1, 7, 4.8, '#3E1420', 1, a)
        c.oval(x, y, 6.2, 4.1, ['#7E3040', '#6E2838', '#8E3C4A'][int(g.integers(3))], 1, a)
        c.oval(x - 1.4, y - 1.4, 1.9, 1.0, '#C98A92', 0.8, a)


@tile('tai_sleeve', 192, 128, 'pack')
def _(c):
    c.fill('#FFF6E2')
    for i in range(7):
        for j in range(5):
            x, y = i * 30 + (j % 2) * 15, j * 28 + 6
            for r in (13, 9, 5):
                c.ring(x, y + 8, r, '#7FB2EC', 1.8, 0.9, 180, 360)
    c.rect(52, 34, 140, 94, '#E8483F', 6)
    c.text(96, 56, '鲷鱼烧', 24, '#FFF6E2', 'cute')
    c.text(96, 79, '一口红豆', 13, '#FFE39A', 'black')


@item('taiyaki', '鲷鱼烧', '小吃', yaw=0, pitch=28, tilt=[('x', 26)], fill=0.90)
def taiyaki():
    out = []
    ol = catmull(np.array(TAI), True, seg(2))
    box = (-4.8, -2.85, 5.8, 2.98)

    def fish(th=1.25):
        h = dome(1.5, th)
        def front(d, p):
            z = h(d, p)
            sc = 0.05 * np.sin(p[:, 0] * 9.4) * np.sin(p[:, 1] * 9.4) * (p[:, 0] > -1.2) * (p[:, 0] < 3) * np.clip(d, 0, 1)
            gill = 0.16 * np.exp(-((p[:, 0] + 1.45 + 0.12 * (p[:, 1]) ** 2 * 0.5) / 0.22) ** 2) * np.clip(d, 0, 1)
            tail = -0.32 * np.clip((p[:, 0] - 3.2) / 0.8, 0, 1)
            return np.maximum(z + sc + gill + tail, 0.18 * np.clip(d * 4, 0, 1)) + 0.12
        return front
    # 整只，尾巴插在纸套里
    belly = lambda d, p: 0.10 + 0.55 * np.clip(d / 1.8, 0, 1)      # 背面斜着收进去，俯看时不会从轮廓底下露一条边
    a = puff(ol, 1.0, fish(1.35), belly, 'tai', 'Food', 100, uvbox=box, gloss=0.5, gp=28, grp='f1')
    a.move(0, 0, 1.0)
    fish1 = [a]
    # 纸套：前后两片，包住尾巴
    sl = np.array([(1.35, -3.7), (7.0, -3.5), (7.0, 3.85), (1.75, 4.1)])
    for zf, tex in ((3.0, 'tai_sleeve'), (0.0, 'tai_sleeve')):
        def fn(u, v, zf=zf):
            x = (sl[0, 0] * (1 - v) + sl[3, 0] * v) * (1 - u) + (sl[1, 0] * (1 - v) + sl[2, 0] * v) * u
            y = (sl[0, 1] * (1 - v) + sl[3, 1] * v) * (1 - u) + (sl[1, 1] * (1 - v) + sl[2, 1] * v) * u
            e = np.clip(np.sin(math.pi * v), 0, 1) ** 0.42 * (1 - u * 0.52)
            z = 1.0 + ((zf - 1.0) * e + 0.05 * np.sin(u * 9 + v * 5) * e if zf > 1 else -0.85 * e)
            return np.stack([x, y, z], -1)
        s = readable(gridsheet(6, 8, fn, 0.05, tex, 'Ware', 60, gloss=0.1, grp='slv'))
        fish1.append(s)
    for p in fish1:
        out.append(p.rot('y', -2).rot('z', 11).move(-0.3, 2.5, 0))
    # 前面掰成两半的一只：露出红豆馅
    fr = fish(1.25)
    h_ol = [(-4.55, 0.15), (-4.15, 1.35), (-3.0, 2.35), (-1.3, 2.95), (-0.2, 2.88), (0.10, 1.4), (-0.25, 0.2), (0.15, -1.2), (-0.2, -2.60), (-1.5, -2.60), (-3.2, -1.95), (-4.3, -1.0)]
    hd = puff(catmull(np.array(h_ol), True, seg(2)), 1.0, lambda d, p: np.maximum(fr(d, p), 0.95 * np.clip((p[:, 0] + 0.8) / 0.5, 0, 1) + 0.12), belly, 'tai', 'Food', 70, uvbox=box, gloss=0.5, gp=28, grp='f2')
    half = [hd.move(0, 0, 0.75)]
    bean = ball(0.95, 2.05, 0.86, 9, 6, 'anko', 'Food', 180, lambda d: 1 + 0.10 * noise3(d, 5, 5), gloss=0.8, gp=30)
    half.append(bean.move(0.15, 0.05, 1.0))
    for p in half:
        out.append(p.rot('z', -14).move(-1.7, -3.0, 0))
    t_ol = [(0.45, 2.75), (2.2, 1.85), (3.3, 0.95), (4.1, 1.75), (5.35, 2.65), (5.55, 1.55), (5.0, 0.25), (5.6, -1.15), (5.3, -2.15), (4.0, -1.3), (3.2, -0.65), (2.1, -1.65), (0.35, -2.45), (0.75, -1.1), (0.30, 0.2), (0.75, 1.4)]
    tl = puff(catmull(np.array(t_ol), True, seg(1)), 1.1, fr, belly, 'tai', 'Food', 70, uvbox=box, gloss=0.5, gp=28, grp='f3')
    half2 = [tl.move(0, 0, 0.75), ball(0.70, 1.75, 0.76, 8, 5, 'anko', 'Food', 180, lambda d: 1 + 0.10 * noise3(d, 8, 5), gloss=0.8, gp=30).move(0.62, 0.05, 0.95)]
    for p in half2:
        out.append(p.rot('z', 8).move(1.7, -3.9, 0))
    return out


# ---------------------------------------------------------------- 冰棍

@tile('pop', 192, 320)
def _(c):
    c.grad([(0, '#BDF0FF'), (0.35, '#7FD6FA'), (0.75, '#4DB2F0'), (1, '#2F8FDC')])
    n = c.noise(5, 3, 2)
    c.tone(smooth(0.55, 0.62, n), '#A5E6FF', 0.6)
    # 两道压槽和鲸尾印
    for x in (52, 140):
        c.rect(x - 9, 34, x + 9, 292, '#3A9FE6', 9, 0.75)
        c.rect(x - 9, 34, x - 5, 292, '#2A84CE', 4, 0.8)
        c.rect(x + 6, 40, x + 9, 288, '#D9F8FF', 3, 0.8)
    g = np.random.default_rng(3)
    for i in range(80):
        c.oval(g.uniform(0, 192), g.uniform(0, 320), g.uniform(1.0, 2.6), g.uniform(1.0, 2.4), '#FFFFFF', 0.7)
    c.shine([(20, 40), (16, 110), (18, 190)], 9, 0.75)


@tile('pop_in', 96, 96)
def _(c):
    c.grad([(0, '#F4FDFF'), (1, '#C2EEFF')])
    d1, d2, _k = c.cells(9, 9, 3)
    c.tone(1 - smooth(0.03, 0.10, d2 - d1), '#8FD9F7', 0.8)
    c.tone(1 - smooth(0.10, 0.26, d1), '#FFFFFF', 0.9)


@tile('stick', 64, 272)
def _(c):
    c.grad([(0, '#F9E2B4'), (1, '#E9C587')])
    for x in (10, 24, 41, 54):
        c.line([(x, 0), (x + 2, 140), (x - 1, 272)], '#D3A566', 1.4, 0.6)
    c.vtext(32, 134, '再来一根', 27, '#B0532C', 'black', step=30)


@item('popsicle', '冰棍', '小吃', yaw=0, pitch=26, tilt=[('z', 16), ('x', 74)], fill=0.90)
def popsicle():
    """平放在桌上，图标里立起来看。"""
    W, H, T = 5.4, 9.6, 2.1
    out = []
    body = fillet([(-W / 2, 0), (W / 2, 0), (W / 2, H), (-W / 2, H)], [0.75, 0.75, 2.3, 2.3], 5, True)
    # 右上角咬掉一口：三个牙印
    bites = [(2.55, 9.15, 1.45), (1.05, 9.95, 1.30), (3.05, 7.45, 1.15)]
    pts = resample(np.vstack([body, body[:1]]), 72 if seg(10) > 10 else 40, True)
    res = []
    for p in pts:
        q = p.copy()
        for x, y, r in bites:
            d = q - [x, y]
            L = np.linalg.norm(d)
            if L < r:
                ang = math.atan2(d[1], d[0])
                # 推到咬痕圆弧靠里那一侧
                if ang > -0.35 or ang < -2.95:
                    ang = -0.35 if ang > -0.35 and ang < 1.6 else -2.95
                q = np.array([x + r * math.cos(ang), y + r * math.sin(ang)])
        res.append(q)
    pts = np.array(res)
    keep = [0]
    for i in range(1, len(pts)):
        if np.linalg.norm(pts[i] - pts[keep[-1]]) > 0.12:
            keep.append(i)
    pts = pts[keep]
    ice = slab(pts, T, 0.55, 'pop', 'Food', nb=2, ang=70, uvbox=(-W / 2, 0, W / 2, H), gloss=0.9, gp=40, sss=0.9, grp='ice')
    # 咬口那几面换成冰芯
    c = ice.v[ice.f].mean(1)
    near = np.zeros(len(c), bool)
    for x, y, r in bites:
        near |= (np.abs(np.hypot(c[:, 0] - x, c[:, 1] - y) - r) < 0.34)
    fn = np.cross(ice.v[ice.f[:, 1]] - ice.v[ice.f[:, 0]], ice.v[ice.f[:, 2]] - ice.v[ice.f[:, 0]])
    near &= np.abs(unit(fn)[:, 2]) < 0.93
    t = np.array(['pop'] * ice.tris, object)
    t[near] = 'pop_in'
    ice.tex = t
    q = ice.v[ice.f][near]
    ice.uv[near] = np.stack([q[..., 0] * 0.22 + 0.5, q[..., 2] / T * 0.6 + 0.2], -1)
    out.append(ice)
    st = slab(rrect(1.75, 7.6, 0.85, 4), 0.36, 0.08, 'stick', 'Wood', ang=50, uvbox=(-0.875, -3.8, 0.875, 3.8), back='stick')
    out.append(st.move(0, -1.35, T / 2 - 0.18))
    top = Part(ice.v, ice.f, ice.uv, 'pop', 'Food')
    with quality(1):
        out.append(droplets(top, 12, 5, (0.10, 0.24), lambda p, n: n[2] > 0.8 and p[1] < 6.5, tex='white'))
    return out


# ---------------------------------------------------------------- 烤红薯

@tile('yam_skin', 160, 96)
def _(c):
    c.grad([(0, '#A84A62'), (0.5, '#8E3650'), (1, '#6B2540')])
    n = c.noise(6, 4, 2)
    c.tone(smooth(0.54, 0.61, n), '#7A2C46', 0.7)
    c.tone(smooth(0.68, 0.74, n), '#4E1A2E', 0.6)
    g = np.random.default_rng(3)
    for i in range(24):
        x, y = g.uniform(0, 160), g.uniform(4, 92)
        l = g.uniform(7, 18)
        c.line([(x, y), (x + l, y + g.uniform(-2, 2))], '#5A1E36', 1.7, 0.85, taper=(0.3, 0.3))
        c.line([(x, y - 1.8), (x + l, y - 1.8)], '#C97088', 1.0, 0.6, taper=(0.3, 0.3))


@tile('yam_flesh', 128, 128)
def _(c):
    c.fill('#8E3650')
    c.oval(64, 64, 60, 60, '#E9902E')
    c.oval(64, 64, 57, 57, '#FFC04A')
    n = c.noise(4, 4, 3)
    X, Y = c.xy()
    m = np.hypot(X - 64, Y - 64) < 55
    c.tone(smooth(0.52, 0.60, n) * m, '#FFD774', 0.9)
    c.tone(smooth(0.66, 0.72, n) * m, '#FFEDA6', 0.9)
    n = c.noise(6, 6, 8)
    c.tone(smooth(0.66, 0.72, n) * m, '#F39A2E', 0.7)
    for i in range(16):
        a = i * math.pi / 8 + 0.2
        c.line([(64 + 22 * math.cos(a), 64 + 22 * math.sin(a)), (64 + 50 * math.cos(a + 0.08), 64 + 50 * math.sin(a + 0.08))], '#F7A93A', 1.5, 0.6, taper=(0.4, 0.4))


@tile('bag_yam', 208, 224, 'pack')
def _(c):
    c.grad([(0, '#E9C391'), (1, '#CF9F68')])
    n = c.noise(20, 14, 3)
    c.tone(smooth(0.56, 0.62, n), '#DDB27C', 0.6)
    for i in range(14):
        c.line([(i * 16, 0), (i * 16 + 1, 224)], '#C4935C', 0.9, 0.5, False)
    c.oval(104, 116, 72, 72, '#8E3650')
    c.oval(104, 116, 67, 67, '#FFE9B8')
    c.vtext(104, 80, '烤红薯', 36, '#8E3650', 'brush', step=37)
    c.text(104, 27, '趁热，别烫嘴', 15, '#8E3650', 'black', gap=1)
    for k in (-1, 1):
        for i in range(2):
            x = 104 + k * (46 - i * 4)
            c.line([(x, 78 + i * 38), (x + 5, 88 + i * 38), (x - 4, 98 + i * 38), (x + 1, 108 + i * 38)], '#E9902E', 3.4, taper=(0.3, 0.3))


def yam(l, r, seed, cut=None):
    """红薯：两头尖、表面坑洼。cut 给定时在那里断开，断面朝 +X。"""
    t = np.linspace(-1, 1 if cut is None else cut, seg(11) + 1)
    rr = r * np.clip(1 - np.abs(t) ** 2.6, 0.0, 1) ** 0.62 * (1 + 0.07 * np.sin(t * 5 + seed))
    x = t * l / 2
    p = np.stack([x, 0.35 * np.sin(t * 2.0 + seed), 0.20 * np.sin(t * 2.6)], 1)
    rr = np.maximum(rr, 0.12)
    b = sweep(p, np.stack([rr * 0.92, rr], 1), 13, 'yam_skin', 'Food', 180, 'round' if cut is None else None, up=(0, 0, 1), caps=1, gloss=0.4, gp=22, grp='yam%d' % seed)
    n = unit(b.v - np.c_[b.v[:, 0], np.interp(b.v[:, 0], x, p[:, 1]), np.interp(b.v[:, 0], x, p[:, 2])] + 1e-9)
    b.v = b.v + n * (0.12 * noise3(b.v * 0.6, seed, 1.7))[:, None]
    out = [b]
    if cut is not None:
        # 封住尖头，断面鼓出热腾腾的瓤
        m = seg(13)
        a = np.arange(m) / m * 2 * math.pi
        R = rr[-1]
        ol = np.stack([R * 1.004 * np.cos(a), R * 0.924 * np.sin(a)], 1)
        g = rng(seed + 9)
        ph = g.uniform(0, 6, 4)
        f = puff(ol, 0.85, lambda d, q: 0.65 * np.clip(d / (R * 0.7), 0, 1) ** 0.6 + 0.22 * np.sin(q[:, 0] * 2.6 + ph[0]) * np.sin(q[:, 1] * 2.9 + ph[1]) * np.clip(d, 0, 1), False, 'yam_flesh', 'Food', 70, gloss=0.5, gp=24, sss=1.0, grp='fl%d' % seed)
        f.rot('y', 90)
        # XY 平面转成 YZ：原 x→-z，原 y→y，朝 +X
        out.append(f.move(x[-1] - 0.02, p[-1, 1], p[-1, 2]))
        tip = fan(np.stack([np.full(m, x[0]), p[0, 1] + rr[0] * np.cos(a), p[0, 2] + rr[0] * np.sin(a)], 1)[::-1], 'yam_skin', 'Food')
        out.append(tip)
    return out


@item('sweet_potato', '烤红薯', '小吃', yaw=12, pitch=24, fill=0.88)
def sweet_potato():
    out = pouch(11.2, 10.8, 7.4, 'bag_yam', nu=11, nv=8, seed=6, crimp=0.5, foot=0.97, open_top=True, wr=0.03, mouth=0.98, gloss=0.05)
    for p in out:
        p.move(0.8, 1.2, 0)
        if p.tex == 'foil_in':
            p.set(tex='wood_l')
    # 袋里冒头的一根，掰开了口
    for p in yam(11.5, 2.45, 2, 0.36):
        out.append(p.rot('y', -76).rot('z', -64).move(-1.35, 1.05, 10.7))
    for p in yam(12.5, 2.0, 5):
        out.append(p.rot('y', -72).rot('z', 14).move(3.2, 1.6, 9.9))
    # 前面半根，断面朝外
    for p in yam(12.5, 2.65, 7, 0.10):
        out.append(p.rot('z', -112).move(-5.0, -5.2, 2.5))
    for x, y, z, h, w, ph in ((-1.6, 0.0, 14.8, 5.0, 0.55, 0.4), (0.1, 0.3, 14.4, 4.2, 0.45, 2.6), (-6.0, -7.4, 5.2, 4.2, 0.45, 4.4)):
        out.append(steam(x, y, z, h, w, 0.85, ph))
    return out


# ---------------------------------------------------------------- 豆花

@tile('bowl_cel', 528, 96)
def _(c):
    c.grad([(0, '#D9F3E6'), (0.5, '#AEE0CC'), (1, '#7FC2AC')])
    c.rect(0, 0, 528, 5, '#FFFFFF')
    for X in range(0, 529, 66):
        if X % 132 == 0:
            blossom(c, X, 20, 13, '#FFFFFF', '#F2B94C', 12, 0.95)
        else:
            c.oval(X - 9, 18, 3, 3, '#FFFFFF', 0.9)
            c.oval(X, 25, 3, 3, '#FFFFFF', 0.9)
            c.oval(X + 9, 18, 3, 3, '#FFFFFF', 0.9)


@tile('douhua', 192, 192)
def _(c):
    c.grad([(0, '#FFFFFF'), (0.7, '#FFFDF6'), (1, '#F4EBDD')], 'r')
    n = c.noise(3, 4, 3)
    c.tone(smooth(0.55, 0.62, n), '#F6EDE0', 0.8)
    for y, x0, x1 in ((58, 34, 128), (84, 52, 160), (112, 26, 120), (138, 60, 150)):
        c.line([(x0, y), ((x0 + x1) / 2, y - 9), (x1, y + 2)], '#E6D8C6', 3.2, 0.75, taper=(0.3, 0.3))
        c.line([(x0, y - 4), ((x0 + x1) / 2, y - 13), (x1, y - 2)], '#FFFFFF', 3, 0.9, taper=(0.3, 0.3))


@tile('syrup', 192, 192)
def _(c):
    c.grad([(0, '#B5601E'), (0.7, '#9A4816'), (1, '#74320F')], 'r')
    n = c.noise(3, 3, 5)
    c.tone(smooth(0.52, 0.62, n), '#C9742A', 0.75)
    c.tone(smooth(0.68, 0.75, n), '#EDA24A', 0.7)


@tile('peanut', 48, 32)
def _(c):
    c.grad([(0, '#F9D9A0'), (1, '#DBA659')])
    c.line([(0, 16), (48, 16)], '#BD8540', 1.8, 0.8, False)


flat('redbean', '#9A3040', '#5A1424')
flat('osm', '#FFD964', '#F2A52A')


@item('tofu_pudding', '红糖豆花', '小吃', yaw=-14, pitch=36, collider='cylinder', fill=0.88)
def tofu_pudding():
    out = bowl(7.6, 6.2, 26, 'bowl_cel', 'white', lip='white', foot=0.46, belly=0.72, th=0.4, m=4)
    zs = 4.9
    out.append(liquid(6.9, zs, 24, 'syrup', gloss=0.9, gp=40, aomin=0.85))
    # 一勺一勺舀进来的豆花：层层叠着的滑片
    for i, (x, y, r, z, rx, rz, h) in enumerate(((0.2, 2.4, 4.3, 0.25, -7, 10, 1.25), (-2.2, -0.2, 4.0, 0.65, 8, -30, 1.35), (1.9, -0.9, 3.8, 0.95, 9, 26, 1.35), (0.0, 0.7, 3.3, 1.75, 4, 80, 1.25))):
        ph = i * 1.3
        d = ball(r, r * 0.80, h, 16, 5, 'douhua', 'Pale', 180, lambda q, ph=ph: 1 + 0.05 * np.sin(np.arctan2(q[..., 1], q[..., 0]) * 3 + ph), uv='top', z0=-25, gloss=0.8, gp=30, sss=0.9, grp='dh%d' % i, aomin=0.72)
        out.append(d.rot('x', rx).rot('z', rz).move(x, y, zs + z - 0.35))
    pud = out[-4:]
    top = lambda x, y: float(height(pud, [(x, y)], zs)[0])
    # 淋下来的红糖浆：几道圆头的挂浆，厚度贴着豆花表面走
    t = np.linspace(0, 2 * math.pi, seg(40), endpoint=False)
    r = 2.05 + sum(l * np.exp(-(((t - q + math.pi) % (2 * math.pi) - math.pi) / w) ** 4) for q, l, w in ((-1.95, 1.35, 0.27), (-1.05, 0.75, 0.24), (-2.85, 1.0, 0.26), (-0.15, 1.2, 0.26), (0.85, 0.6, 0.3), (2.2, 0.7, 0.32)))
    ol = np.stack([-0.1 + r * np.cos(t), 0.55 + r * 0.86 * np.sin(t)], 1)
    sy = puff(ol, 0.52, lambda d, p: height(pud, p, zs) - 0.05 + 0.40 * np.sqrt(np.clip(1 - (1 - np.clip(d / 0.45, 0, 1)) ** 2, 0, 1)), False, 'syrup', 'Food', 180, gloss=1.0, gp=30, sss=1.0, aomin=0.9)
    out.append(sy)
    g = rng(5)
    # 红豆、花生、小圆子、桂花
    for i in range(10):
        a, r = i * 2.4, 0.42 * math.sqrt(i + 0.3)
        x, y = -0.5 + r * math.cos(a), 1.0 + r * 0.8 * math.sin(a)
        out.append(ball(0.52, 0.36, 0.34, 6, 4, 'redbean', 'Food', gloss=0.9, gp=50, lw=0.7).rot('z', g.uniform(0, 180)).move(x, y, top(x, y) + 0.32 + 0.12 * (i % 2)))
    for x, y, a in ((-3.6, -1.7, 20), (-2.8, -2.6, 100), (3.3, -2.5, 60), (2.4, -3.3, 150), (4.2, -1.3, 10), (-4.4, 0.2, 70)):
        out.append(ball(0.62, 0.40, 0.36, 7, 4, 'peanut', 'Food', gloss=0.5, lw=0.7).rot('z', a).move(x, y, top(x, y) + 0.26))
    for x, y in ((4.9, 1.8), (-4.6, 2.6), (0.4, -4.6), (-5.3, -1.5)):
        out.append(ball(0.72, 0.72, 0.66, 8, 5, 'white', 'Pale', gloss=0.8, gp=50).move(x, y, max(top(x, y), zs) + 0.30))
    with quality(1):
        b = join([ball(r, r * 0.8, t, 10, 4, 'white', 'Pale', z0=0).move(x, y, zs + h - 0.35) for x, y, r, h, t in ((0.2, 2.4, 4.3, 0.25, 1.25), (-2.2, -0.2, 4.0, 0.65, 1.35), (1.9, -0.9, 3.8, 0.95, 1.35), (0.0, 0.7, 3.3, 1.75, 1.25))])
    out.append(flecks(b, 40, 6, 'osm', 'Food', 0.19, lambda p, n: n[2] > 0.6, 1.3, 0.06))
    for p in spoon(13.5, 1.75, 'white', 'Ware', 1.4, 0.6, 0.34, 0.55, 6, 0.2):
        out.append(p.rot('y', -12).rot('z', 34).move(8.1, 5.5, 6.95))
    return out


# ---------------------------------------------------------------- 糖画鲸鱼

@tile('amber', 128, 64)
def _(c):
    c.grad([(0, '#FFD06A'), (0.35, '#F5A52E'), (0.7, '#DB7C18'), (1, '#B45A10')])
    c.dabs(16, '#FFEFB8', 2.0, 2, aspect=1.2, a=0.9)


@tile('amber_film', 128, 96)
def _(c):
    c.grad([(0, '#FFE09A'), (0.6, '#FBC05A'), (1, '#F09F34')])
    g = np.random.default_rng(3)
    for i in range(40):
        x, y, r = g.uniform(0, 128), g.uniform(0, 96), g.uniform(0.8, 2.4)
        c.ring(x, y, r, '#FFF3CC', 0.8, 0.9)


@item('sugar_whale', '糖画鲸鱼', '小吃', yaw=-10, pitch=14, fill=0.90)
def sugar_whale():
    out = []
    s, zc = 5.9, 12.6
    T = lambda p: np.asarray(p, float) * [s, -s] + [-0.4, zc]

    def tube(pts, r, n=None, closed=False, taper=None, y=0.0):
        q = T(pts)
        m = n or max(4, int(np.linalg.norm(np.diff(q, axis=0), axis=1).sum() / 1.15))
        q = spline(q, m, closed)
        if closed:
            q = np.vstack([q, q[:1]])
        t = np.linspace(0, 1, len(q))
        # 糖浆浇线：粗细有起伏，两头收尖
        rr = r * (1 + 0.16 * np.sin(t * 23 + len(pts)))
        if taper:
            rr = rr * np.clip(np.minimum(t / 0.10 + 0.55, (1 - t) / 0.16 + 0.35), 0, 1)
        return sweep(np.stack([q[:, 0], np.full(len(q), y), q[:, 1]], 1), np.stack([rr, rr * 0.82], 1), 5, 'amber', 'Syrup', 180, None if closed else 'round', caps=1, up=(0, 1, 0.001), gloss=1.2, gp=36, sss=1.2, rim=0.8, lw=0.75, grp='sugar')
    body = np.array(WHALE)
    out.append(tube(body, 0.36, 46, True))
    # 薄薄一层糖片
    ol = catmull(T(body), True, seg(1))
    film = puff(ol, 0, lambda d, p: 0.05 + 0 * d, lambda d, p: 0.05 + 0 * d, 'amber_film', 'Syrup', 40, alpha=0.42, lw=0.0, gloss=0.6, cast=0, noao=1)
    out.append(film.rot('x', 90))
    # 里面的花纹
    out.append(tube([(-0.93, 0.10), (-0.60, 0.17), (-0.20, 0.19), (0.24, 0.16), (0.62, 0.02)], 0.25, taper=1, y=-0.04))
    out.append(tube([(-0.74, 0.30), (-0.52, 0.34), (-0.22, 0.35)], 0.20, taper=1, y=-0.04))
    t = np.linspace(0, 1, 14)
    a = 0.4 + t * 3.6 * math.pi
    r = 0.045 + 0.165 * t
    out.append(tube(np.stack([0.16 + r * np.cos(a), -0.17 + r * np.sin(a)], 1), 0.22, 26, taper=1, y=-0.04))
    out.append(tube([(0.06, 0.18), (0.30, 0.22), (0.50, 0.42), (0.55, 0.66), (0.32, 0.60), (0.13, 0.42), (0.06, 0.18)], 0.26, 14, y=-0.14))
    out.append(tube([(0.86, 0.0), (0.98, -0.28), (1.10, -0.50)], 0.20, taper=1, y=-0.04))
    ex, ez = T([(-0.62, -0.10)])[0]
    out.append(tube_ring(0.52, 0.17, 12, 5, 'amber', 'Syrup', gloss=1.2, lw=0.7).rot('x', 90).move(ex, -0.06, ez))
    out.append(ball(0.26, 0.2, 0.26, 7, 5, 'amber', 'Syrup', gloss=1.2, lw=0.7).move(ex, -0.10, ez))
    # 喷的水花
    for q in (-1, 1):
        out.append(tube([(-0.36, -0.55), (-0.36 + 0.03 * q, -0.80), (-0.36 + 0.17 * q, -0.98), (-0.36 + 0.32 * q, -0.90), (-0.36 + 0.31 * q, -0.76)], 0.24, 9, taper=1))
    for x, z, k in ((-0.36, -1.10, 0.30), (-0.78, -0.98, 0.24), (0.06, -0.98, 0.24)):
        p = T([(x, z)])[0]
        out.append(ball(k, k * 0.7, k, 7, 5, 'amber', 'Syrup', gloss=1.2, lw=0.7).move(p[0], 0, p[1]))
    out.append(tube([(-0.36, -0.93), (-0.36, -1.08)], 0.16, 2))
    out.append(tube([(-0.62, -0.93), (-0.76, -0.98)], 0.13, 2))
    out.append(tube([(-0.10, -0.93), (0.04, -0.98)], 0.13, 2))
    # 签子插在小木墩上
    out.append(rod((-0.35, 0.10, 0.8), (-0.35, 0.10, zc - 0.30 * s), 0.26, 0.24, 7, 'bamboo', 'Wood', 'round'))
    out.append(ball(0.62, 0.40, 0.55, 9, 5, 'amber', 'Syrup', gloss=1.2, lw=0.7).move(-0.35, 0.0, zc - 0.56 * s))
    out.append(lathe([(0, 0), (2.9, 0), (3.1, 0.25), (3.0, 1.9), (2.75, 2.15), (0, 2.15)], 20, 'log_side', 'Wood', 50, vs=[0, 0, 0.05, 0.92, 1, 1]))
    out.append(disc(2.75, 2.16, 20, 'log_top', 'Wood'))
    return out


@tile('log_side', 192, 48)
def _(c):
    c.grad([(0, '#B98254'), (0.5, '#A06C44'), (1, '#80502F')])
    for i in range(22):
        c.line([(i * 9, 0), (i * 9 + 3, 24), (i * 9 - 1, 48)], '#6E4228' if i % 2 else '#D09A68', 1.8, 0.7)


@tile('log_top', 96, 96)
def _(c):
    c.fill('#F3D9AC')
    for i, r in enumerate((44, 36, 28, 20, 12, 5)):
        c.ring(48 + (i % 2), 48, r, '#D3A56C', 2.0, 0.9)
    c.ring(48, 48, 47.5, '#A06C44', 3)


# ---------------------------------------------------------------- 关东煮

@tile('oden_cup', 480, 104, 'pack')
def _(c):
    c.grad([(0, '#FFF9EE'), (1, '#F4E6CE')])
    c.rect(0, 0, 480, 8, '#D9423E')
    c.rect(0, 92, 480, 104, '#D9423E')
    for X in (0, 120, 240, 360, 480):
        if X in (0, 240, 480):
            c.rect(X - 47, 19, X + 47, 71, '#D9423E', 10)
            c.rect(X - 43, 23, X + 43, 67, None, 7, line='#FFD98C', lw=1.6)
            c.text(X, 45, '关东煮', 30, '#FFF6E2', 'brush', stroke=0.5, scol='#FFF6E2')
        else:
            c.line([(X, 14), (X, 86)], '#7A4A26', 2.6, smooth=False)
            c.poly([(X, 20), (X - 14, 42), (X + 14, 42)], '#E9B44A')
            c.oval(X, 53, 10.5, 10, '#FFFFFF')
            c.ring(X, 53, 10.5, '#E3C08A', 1.6)
            c.rect(X - 9, 66, X + 9, 80, '#8C8492', 2)


@tile('dashi', 160, 160)
def _(c):
    c.grad([(0, '#F2CE86'), (0.7, '#E6B762'), (1, '#CC9340')], 'r')
    g = np.random.default_rng(4)
    for i in range(26):
        r, a = 70 * math.sqrt(g.random()), g.uniform(0, 6.28)
        c.oval(80 + r * math.cos(a), 80 + r * math.sin(a), g.uniform(2, 6), g.uniform(2, 5), '#FFE9B4', 0.65)


@tile('daikon', 96, 96)
def _(c):
    c.fill('#F0D7A2')
    c.oval(48, 48, 44, 44, '#FBECC6')
    c.oval(48, 48, 30, 30, '#F6E0AE')
    c.oval(48, 48, 27, 27, '#FDF2D4')
    c.line([(24, 48), (72, 48)], '#D9B26C', 3, 0.8, False)
    c.line([(48, 24), (48, 72)], '#D9B26C', 3, 0.8, False)


@tile('chikuwa', 96, 64)
def _(c):
    c.grad([(0, '#FFF1D6'), (1, '#F0D2A0')])
    for x in (18, 48, 78):
        c.rect(x - 9, 0, x + 9, 64, '#C97A34', 5, 0.75)
        c.rect(x - 5, 0, x + 5, 64, '#A85A24', 4, 0.6)


@tile('konjac', 48, 48)
def _(c):
    c.grad([(0, '#BDB4BE'), (1, '#8E8596')])
    c.dabs(34, ['#6E6478', '#5A5064'], 1.7, 3, aspect=1.2)

flat('fishball', '#FFFDF2', '#F0DDB8')
flat('tofu_f', '#F5BE62', '#D08A34')
flat('egg_soy', '#E9B87A', '#C08248')


@item('oden', '关东煮', '小吃', yaw=-4, pitch=29, page='pack', collider='cylinder', fill=0.90)
def oden():
    r0, r1, H = 5.0, 6.7, 8.2
    n = 24
    out = [lathe([(0, 0.25), (r0 - 0.35, 0.25), (r0 - 0.25, 0), (r0, 0), (r1, H - 0.2), (r1 + 0.28, H), (r1 + 0.10, H + 0.26), (r1 - 0.16, H)], n, 'oden_cup', 'Ware', 50, vs=[0, 0, 0, 0.01, 0.97, 0.98, 0.99, 1], gloss=0.2, grp='cup'),
           lathe([(r1 - 0.16, H), (r1 - 0.65, H - 2.4)], n, 'white', 'Ware', 60, grp='cup')]
    zs = H - 1.9
    out.append(liquid(r1 - 0.50, zs, n, 'dashi', gloss=0.6, gp=40, aomin=0.85))
    # 萝卜、蛋
    d = slab(circle(2.25, 16), 1.7, 0.30, 'daikon', 'Food', ang=60, gloss=0.6, sss=0.9)
    out.append(d.rot('x', 26).rot('z', -14).move(-2.25, -2.25, zs - 0.5))
    out.append(ball(1.75, 1.55, 1.5, 14, 8, 'egg_soy', 'Food', gloss=0.9, gp=50).rot('y', 10).move(1.4, -3.7, zs + 0.55))
    # 三角油豆腐串、魔芋结
    tri = fillet([(-1.9, 0), (1.9, 0), (0, 3.2)], 0.45, 2, True)
    # 三串：鱼丸、竹轮、三角
    def skew(x, y, rx, rz, l=13.5, z=0.0):
        """返回把零件摆到竹签上的函数，零件沿 +Z 排。"""
        def f(p):
            return p.rot('x', rx).rot('z', rz).move(x, y, zs - 1.6 + z)
        out.append(f(rod((0, 0, 0), (0, 0, l), 0.15, 0.15, 5, 'bamboo', 'Wood', 'round')))
        return f
    f = skew(3.7, 0.4, -10, -24, 13.0)
    for i, t in enumerate(('fishball', 'fishball', 'fishball')):
        out.append(f(ball(1.42, 1.42, 1.32, 11, 6, t, 'Pale', 180, lambda d, i=i: 1 + 0.02 * noise3(d, i + 3, 4), gloss=0.7, gp=40).move(0, 0, 2.6 + i * 2.55)))
    f = skew(0.4, 2.7, -14, 4, 15.0)
    ch = lathe([(0.45, 1.7), (1.05, 1.55), (1.22, 2.2), (1.24, 6.6), (1.05, 7.3), (0.42, 7.2), (0.40, 6.7)], 13, 'chikuwa', 'Food', 60, vs=[0, 0.02, 0.1, 0.9, 0.97, 1, 1], gloss=0.6)
    out.append(f(ch))
    k = slab(tri, 1.25, 0.28, 'tofu_f', 'Food', ang=60, gloss=0.6)
    out.append(f(k.move(0, 0, -0.62).rot('x', 90).move(0, 0, 7.8)))
    f = skew(-3.6, 1.6, -10, 30, 13.0)
    kj = [rbox(2.6, 1.15, 2.4, 0.28, 'konjac', 'Food', 1, 50, gloss=0.8).move(0, 0, 3.0)]
    kj.append(rbox(2.7, 1.3, 1.5, 0.35, 'tofu_f', 'Food', 1, 50, gloss=0.6).move(0, 0, 5.4))
    kj.append(ball(1.15, 1.0, 1.15, 10, 6, 'sausage', 'Food', gloss=0.8).move(0, 0, 7.6))
    for p in kj:
        out.append(f(p))
    # 海带结
    p = spline([(-1.3, 0.3, 0.2), (-0.4, -0.35, 0.75), (0.5, 0.35, 0.5), (0.35, 0.35, 1.1), (-0.4, -0.25, 0.4), (0.3, -0.45, 0.6), (1.35, 0.25, 0.3)], 12)
    out.append(ribbon(p, 1.15, 0.16, 'wakame', 'Leaf', up=(0, 0.3, 1), ang=60, gloss=0.8).rot('z', -10).move(3.75, -2.2, zs + 0.3))
    out.append(scallions([(-0.6, -4.9, zs + 0.05), (0.2, 0.0, zs + 0.05), (-4.9, -0.8, zs + 0.05)], 7, 0.40))
    for x, y, h, w, ph in ((-1.6, -0.6, 6.2, 0.5, 0.5), (2.0, -1.4, 5.2, 0.45, 2.8)):
        out.append(steam(x, y, zs + 2.2, h, w, 0.9, ph))
    return out
