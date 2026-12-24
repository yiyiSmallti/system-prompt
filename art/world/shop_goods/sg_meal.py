"""店里的主食和面包：拉面、咖喱饭、蛋包饭、定食、蜜瓜包、可颂、咖喱面包。"""
from sg_gift import *


# ---------------------------------------------------------------- 拉面

def leiwen(c, x0, x1, y, h, col, w):
    """回纹边。"""
    n = max(1, int(round((x1 - x0) / (h * 1.35))))
    s = (x1 - x0) / n
    for i in range(n):
        x = x0 + i * s
        k = h / 10
        c.line([(x + s * 0.04, y + h), (x + s * 0.04, y), (x + s * 0.80, y), (x + s * 0.80, y + 7 * k), (x + s * 0.30, y + 7 * k), (x + s * 0.30, y + 3.4 * k), (x + s * 0.55, y + 3.4 * k)], col, w, 1, False)
        c.line([(x + s * 0.04, y + h), (x + s * 1.04, y + h)], col, w, 1, False)


@tile('bowl_ramen', 384, 112)
def _(c):
    c.grad([(0, '#F4574A'), (0.45, '#DB3C38'), (1, '#B02830')])
    c.rect(0, 0, 384, 23, '#FFF6E2')
    c.rect(0, 22, 384, 24.5, '#F0BE55')
    leiwen(c, 0, 384, 7, 10, '#DB3C38', 2.1)
    c.text(192, 38, '满血拉面', 24, '#FFF6E2', 'brush', stroke=0.6, scol='#FFF6E2', sx=0.74)
    # 血条：一格没掉
    c.rect(156, 52, 228, 64, '#7E1B26', 5)
    c.rect(158.5, 54.5, 225.5, 61.5, '#7DE07A', 3.5)
    c.rect(158.5, 54.5, 225.5, 57.3, '#C8F7A8', 2)
    for X in (0, 384):
        c.oval(X, 54, 22, 22, '#FFF6E2')
        c.oval(X, 54, 19, 19, '#DB3C38')
        tail2d(c, X, 56, 13, '#FFF6E2')


@tile('broth', 192, 192)
def _(c):
    c.grad([(0, '#FFCF74'), (0.6, '#F8B857'), (0.88, '#E89A3E'), (1, '#C8762C')], 'r')
    g = np.random.default_rng(6)
    for i in range(46):
        r, a = 82 * math.sqrt(g.random()), g.uniform(0, 6.28)
        s = g.uniform(2, 7)
        x, y = 96 + r * math.cos(a), 96 + r * math.sin(a)
        c.oval(x, y, s, s, '#FFDD8C', 0.75)
        c.ring(x, y, s, '#C9772A', 0.9, 0.8)
        c.oval(x - s * 0.3, y - s * 0.3, s * 0.3, s * 0.3, '#FFFFFF', 0.9)


@tile('noodle', 192, 192)
def _(c):
    c.fill('#E9A94C')
    for i in range(-2, 26):
        x = i * 8.0
        p = [(x + 7 * math.sin(y * 0.035 + i * 0.25) + 3 * math.sin(y * 0.09 + i), y) for y in range(-10, 206, 9)]
        c.line(p, '#D9983F', 8.4)
        c.line([(a - 0.6, b) for a, b in p], '#FFE79C', 6.4)
        c.line([(a - 1.6, b) for a, b in p], '#FFF6CC', 2.4)


flat('noodle_s', '#FFF0B0', '#FBD27A')


@tile('chashu', 128, 128)
def _(c):
    c.fill('#A4583C')
    c.blob([(64 + (58 + 2.5 * math.sin(a * 5)) * math.cos(a), 64 + (58 + 2.5 * math.cos(a * 4)) * math.sin(a)) for a in np.linspace(0, 6.28, 24, endpoint=False)], '#E8A486')
    c.blob([(64 + 52 * math.cos(a), 64 + 51 * math.sin(a)) for a in np.linspace(0, 6.28, 20, endpoint=False)], '#F6D8C4')
    t = np.linspace(0, 1, 60)
    r = 44 - 38 * t
    a = t * 4.6 * math.pi + 0.6
    c.line(np.stack([64 + r * np.cos(a), 64 + r * 0.96 * np.sin(a)], 1), '#DD8C72', 13.5, smooth=False)
    c.line(np.stack([64 + (r - 1) * np.cos(a), 64 + (r - 1) * 0.96 * np.sin(a)], 1), '#EBA58B', 7.5, smooth=False)
    c.dabs(34, ['#C97259', '#F7C9B4'], 3.0, 3, box=(24, 24, 104, 104), aspect=3, a=0.8)


@tile('egg_cut', 96, 96)
def _(c):
    c.fill('#FFFBF2')
    c.oval(48, 48, 46, 46, '#FFFFFF')
    c.oval(48, 50, 29, 28, '#F2952A')
    c.oval(48, 49, 26, 25, '#FFB53C')
    c.oval(47, 47, 19, 17, '#FFCB58')
    c.shine([(34, 42), (39, 35), (49, 32)], 5, 0.95)
    c.speck(58, 58, 2.6, 0.8)


flat('egg_white', '#FFF7E8', '#E9C9A2')


@tile('naruto', 96, 96)
def _(c):
    c.fill('#FFFFFF')
    t = np.linspace(0, 1, 70)
    r, a = 6 + 26 * t, t * 3.3 * math.pi - 0.6
    c.line(np.stack([48 + r * np.cos(a), 48 + r * np.sin(a)], 1), '#FF86A8', 8.4, smooth=False)


@tile('menma', 64, 32)
def _(c):
    c.grad([(0, '#F2CE86'), (1, '#D29A4C')])
    for i in range(6):
        c.line([(0, 3 + i * 5.4), (64, 4 + i * 5.2)], '#B97B36', 1.1, 0.7, False)


@tile('scal', 48, 48)
def _(c):
    c.fill('#8FD868')
    c.oval(24, 24, 24, 24, '#5DB94C')
    c.oval(24, 24, 18, 18, '#C9F29A')
    c.oval(24, 24, 9.5, 9.5, '#EAFBC9')


def halfegg(r=2.1, l=1.28):
    """半颗溏心蛋：切面朝上。"""
    a = ball(r * l, r, r * 0.92, 11, 3, 'egg_white', 'Pale', 180, z0=-90, z1=0, gloss=0.5)
    n = seg(11)
    t = np.arange(n) / n * 2 * math.pi - math.pi / 2
    lp = np.stack([r * l * np.cos(t), r * np.sin(t), np.zeros(n)], 1)
    b = fan(lp, 'egg_cut', 'Pale', uvs=0.5 + 0.49 * np.stack([np.cos(t), np.sin(t)], 1), gloss=0.7)
    return [a, b]


def scallions(pts, seed, r=0.42, h=0.34):
    """葱花圈。"""
    g = rng(seed)
    out = []
    for x, y, z in pts:
        k = r * g.uniform(0.75, 1.2)
        p = lathe([(k, 0), (k, h), (k * 0.50, h), (k * 0.50, h * 0.35)], 5, 'scal', 'Leaf', 40, uv='top', box=k)
        out.append(p.rot('x', g.uniform(-30, 30)).rot('y', g.uniform(-30, 30)).rot('z', g.uniform(0, 360)).move(x, y, z))
    o = join(out)
    o.fx.update(lw=0.6)
    return o


@item('ramen_bowl', '拉面', '小吃', yaw=0, pitch=31, collider='cylinder', fill=0.86)
def ramen_bowl():
    R, H = 10.2, 7.6
    out = bowl(R, H, 24, 'bowl_ramen', 'white', lip='red', foot=0.46, belly=0.68, th=0.45, m=4)
    zs = 6.1
    out.append(liquid(9.35, zs, 24, 'broth', aomin=0.8, grp='soup', gloss=0.35, gp=50))
    # 面：中间一团，几根真的面条
    base, _ = mound(6.6, 1.15, zs - 0.12, 18, 3, 'noodle', 'Food', pw=2.2, bump=0.05, seed=3, k=5, gloss=0.4, grp='nd', aomin=0.85)
    out.append(base)
    for i in range(10):
        o = -4.6 + i * 1.02
        t = np.linspace(-1, 1, seg(8) + 1)
        y = o + 0.55 * np.sin(t * 3.0 + i * 0.5) + 0.3 * np.sin(t * 7 + i)
        x = t * math.sqrt(max(6.9 ** 2 - o ** 2, 4)) * 0.98
        ca, sa = math.cos(0.5), math.sin(0.5)
        X, Y = x * ca - y * sa, x * sa + y * ca
        q = np.clip(np.hypot(X, Y) / 6.6, 0, 1.05)
        Z = zs - 0.10 + 1.15 * (1 - np.minimum(q, 1) ** 2.2) + 0.20 - 0.5 * np.clip(q - 0.93, 0, 1) * 6
        out.append(sweep(np.stack([X, Y, Z], 1), 0.33, 3, 'noodle_s', 'Food', 180, None, gloss=0.5, lw=0.6, aomin=0.85))
    # 叉烧
    for x, y, z, rx, rz in ((-4.1, -2.5, zs + 1.55, 20, 18), (-5.2, 0.9, zs + 1.75, 26, 50)):
        c = slab(circle(3.05, 14), 0.55, 0.12, 'chashu', 'Food', ang=50, gloss=0.55, gp=30)
        out.append(c.rot('x', rx).rot('z', rz).move(x, y, z - 0.3))
    # 溏心蛋
    for p in halfegg(2.15):
        out.append(p.rot('x', 16).rot('z', 12).move(2.7, -4.0, zs + 1.35))
    for p in halfegg(2.15):
        out.append(p.rot('x', 18).rot('y', 6).rot('z', -28).move(6.0, -1.9, zs + 1.30))
    # 鱼板
    a = np.arange(seg(20)) / seg(20) * 2 * math.pi
    rr = 1.75 * (1 + 0.07 * np.cos(a * 10))
    nr = slab(np.stack([rr * np.cos(a), rr * np.sin(a)], 1), 0.45, 0.08, 'naruto', 'Pale', ang=50, sidetex='white')
    out.append(nr.rot('x', 34).rot('z', 4).move(0.0, 2.3, zs + 2.0))
    # 海苔
    for x, a, h in ((3.0, -14, 6.6), (5.4, -24, 6.2)):
        f = gridsheet(2, 3, lambda u, v: np.stack([(u - 0.5) * 4.7, 0.22 * np.sin(v * 3) - 0.5 * v, v * h], -1), 0.07, 'nori', 'Food', 60, gloss=0.35, gp=24, sss=0)
        out.append(f.rot('x', -12).rot('z', a).move(x, 5.0 - (x - 3) * 0.45, zs - 0.4))
    # 笋干
    for i, (x, y, a) in enumerate(((-2.2, 4.9, 24), (-3.4, 4.5, 40), (-1.4, 5.6, 58))):
        out.append(rbox(3.7, 0.85, 0.42, 0.10, 'menma', 'Food', 1, 40, gloss=0.5).rot('y', -8).rot('z', a).move(x, y, zs + 0.75 + 0.22 * i))
    g = rng(8)
    pts = [(0.4 + g.normal() * 0.95, -0.7 + g.normal() * 0.8, 0) for _ in range(9)]
    zz = height(out, [p[:2] for p in pts], zs)          # 葱花落在面和叉烧的实际高度上，挤在一起的往上摞
    pts = [(x, y, z - 0.06 + 0.24 * sum(math.hypot(x - a, y - b) < 0.55 for a, b, _ in pts[:i])) for i, ((x, y, _), z) in enumerate(zip(pts, zz))]
    pts += [(-7.6, -3.6, zs), (4.9, -6.4, zs), (-1.2, -7.5, zs)]
    out.append(scallions(pts, 5))
    for x, y, h, w, ph in ((-3.4, 1.0, 6.4, 0.60, 0.4), (0.9, 0.5, 7.6, 0.72, 2.4), (4.4, 1.6, 5.8, 0.55, 4.2)):
        out.append(steam(x, y, zs + 3.6, h, w, 1.05, ph))
    return out


# ---------------------------------------------------------------- 咖喱饭

@tile('plate_blue', 192, 192)
def _(c):
    c.grad([(0, '#FFFFFF'), (0.70, '#FDFDFF'), (0.72, '#E9EEFA'), (0.78, '#FFFFFF'), (1, '#F6F8FF')], 'r')
    c.ring(96, 96, 88, '#5E97E6', 4.6)
    c.ring(96, 96, 80.5, '#9CC8EE', 1.8)


@tile('curry', 192, 192)
def _(c):
    c.grad([(0, '#D98A34'), (0.5, '#C67226'), (1, '#A9561C')])
    n = c.noise(4, 4, 3)
    c.tone(smooth(0.54, 0.60, n), '#DE9440', 0.75)
    c.tone(smooth(0.66, 0.71, n), '#F0B05A', 0.7)
    n = c.noise(6, 6, 8)
    c.tone(smooth(0.62, 0.68, n), '#A5521A', 0.55)
    c.dabs(40, '#8E4214', 1.5, 5, aspect=1.6)
    c.dabs(24, '#FFD48A', 1.4, 6, aspect=1.6)


@tile('potato', 64, 64)
def _(c):
    c.grad([(0, '#FFE9A2'), (0.6, '#F7CD6A'), (1, '#DFA042')])
    c.tone(smooth(0.58, 0.66, c.noise(4, 4, 2)), '#D08A38', 0.5)


@tile('carrot_c', 64, 64)
def _(c):
    c.grad([(0, '#FF9F4A'), (1, '#EC6E26')])
    c.oval(32, 32, 14, 14, '#FFBE74', 0.8)


flat('pickle', '#F0545A', '#B8283E')


def chunk(w, d, h, tex, seed, r=0.35):
    """切块蔬菜：不规则的倒角块。"""
    g = rng(seed)
    b = rbox(w, d, h, r, tex, 'Food', 1, 50, gloss=0.7, gp=30)
    k = g.uniform(-0.12, 0.12, 6)
    v = b.v / [w, d, h]
    b.v = b.v * np.stack([1 + k[0] * v[:, 2] + k[1] * v[:, 1], 1 + k[2] * v[:, 0] + k[3] * v[:, 2], 1 + k[4] * v[:, 0] + k[5] * v[:, 1]], 1)
    return b


@item('curry_rice', '咖喱饭', '小吃', yaw=-8, pitch=36, collider='cylinder', fill=0.90)
def curry_rice():
    SY = 0.86
    out = plate(12.6, 2.7, 28, 'plate_blue', rim=0.80, foot=0.52, th=0.4, sy=SY)
    dish = out[:]
    z0 = 1.35
    # 米饭在左后，咖喱从右边漫上来
    with quality(1):
        rb, _ = mound(6.3, 4.1, z0 - 0.15, 22, 6, pw=2.3, seed=9, bump=0.07, sy=0.92)
    ri, _ = mound(6.3, 4.1, z0 - 0.15, 22, 6, pw=2.3, seed=9, bump=0.07, sy=0.92, grp='rice')
    out.append(ri.move(-3.3, 1.2, 0))
    out.append(grains(rb.move(-3.3, 1.2, 0), 46, 5, keep=lambda p, n: p[0] < -2.4 and p[2] > z0 + 0.6))

    def zr(x, y):
        q = np.clip(np.hypot(x + 3.3, (y - 1.2) / 0.92) / 6.3, 0, 1)
        return z0 - 0.15 + 4.1 * (1 - q ** 2.3)
    ol = catmull([(-1.9, 4.6), (-3.1, 2.4), (-2.6, 0.6), (-3.8, -0.9), (-3.2, -2.7), (-5.6, -4.7), (-3.4, -6.6), (0.6, -7.2), (4.8, -6.2), (8.0, -3.6), (9.2, 0.2), (7.9, 4.0), (4.6, 6.4), (0.9, 6.5)], True, seg(2))

    def zc(d, p):
        b = np.maximum(zr(p[:, 0], p[:, 1]), z0 + 0.25)
        e = np.clip(d / 0.9, 0, 1)
        return b + 0.42 * np.sqrt(1 - (1 - e) ** 2) - 0.10 + 0.10 * np.sin(p[:, 0] * 1.3) * np.sin(p[:, 1] * 1.1) * e
    cu = puff(ol, 1.65, zc, False, 'curry', 'Food', 180, uvbox=(-10, -9, 10, 9), gloss=0.9, gp=26, grp='curry')
    # 边沿往下压到饭和盘子上，盖住缝
    sk = np.vstack([ol, ol[:1]])
    zb = np.maximum(zr(sk[:, 0], sk[:, 1]), z0 + 0.15) - 0.25
    ztop = zc(np.zeros(len(sk)), sk)
    o2 = sk + unit(sk - ol.mean(0)) * 0.06
    e = surf(np.stack([np.c_[o2, zb], np.c_[sk, ztop]]), np.stack([np.stack([np.linspace(0, 1, len(sk)), np.full(len(sk), v)], 1) for v in (0.1, 0.2)]), 'curry', 'Food', 180, gloss=0.5, grp='curry')
    if e.normals()[0, 0] @ np.r_[unit(e.v[e.f[0]].mean(0)[:2] - ol.mean(0)), 0] < 0:
        e.flip()
    out += [cu, e]
    base = z0 + 0.55
    for x, y, a, k, w, d, h in ((4.0, -3.2, 20, 'potato', 2.6, 2.2, 1.9), (7.3, -3.2, 65, 'potato', 2.2, 2.0, 1.7), (2.3, 3.7, -20, 'potato', 2.3, 2.2, 1.8), (1.1, -4.7, 40, 'carrot_c', 2.1, 1.8, 1.5), (5.0, 4.4, 10, 'carrot_c', 2.2, 1.7, 1.6),
                                (4.6, -5.4, -30, 'carrot_c', 1.8, 1.6, 1.4), (1.9, -0.7, 30, 'beef_side', 2.6, 2.1, 1.7), (-1.0, -5.7, -10, 'beef_side', 2.3, 1.9, 1.5)):
        zz = max(base, float(zr(np.array([x]), np.array([y]))[0]) + 0.35)
        out.append(chunk(w, d, h, k, int(x * 10) + 200).rot('x', 12).rot('z', a).move(x, y, zz + h * 0.16))
    # 福神渍、欧芹
    g = rng(4)
    for i in range(8):
        out.append(rbox(1.0, 0.6, 0.30, 0.08, 'pickle', 'Food', 1, 40, gloss=0.8, lw=0.7).rot('x', g.uniform(-25, 25)).rot('z', g.uniform(0, 180)).move(-7.9 + g.uniform(-0.9, 0.9), -3.0 + g.uniform(-0.8, 0.8), z0 + 0.45 + 0.2 * (i % 3)))
    out.append(flecks(cu, 22, 3, 'parsley', 'Leaf', 0.26, lambda p, n: n[2] > 0.7, 1.4, 0.05))
    # 勺子：舀起一口，柄搭在盘沿上
    sp = spoon(17.5, 2.0, 'steel', 'Metal', 1.4, 0.55, 0.26, 0.5, 6)
    ol = [(-5.95 + 2.0 * math.cos(a), 1.45 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, seg(12), endpoint=False)]
    sp.append(puff(np.array(ol), 0.8, lambda d, p: 0.26 + 0.42 * np.sqrt(np.clip(d / 1.2, 0, 1)), False, 'curry', 'Food', 180, uvbox=(-14, -9, 6, 10), gloss=0.9, grp='bite'))
    out += lay(sp, dish, 60, 8.3, 6.1, [cu], dip=0.45)
    for x, y, h, w, ph in ((-3.0, 1.4, 6.0, 0.60, 0.5), (0.6, 1.4, 6.8, 0.62, 2.8)):
        out.append(steam(x, y, 5.4, h, w, 1.0, ph))
    return out


# ---------------------------------------------------------------- 蛋包饭

@tile('omelette', 192, 128)
def _(c):
    c.grad([(0, '#FFE57A'), (0.45, '#FFD84E'), (0.8, '#FBC338'), (1, '#EFA82E')])
    n = c.noise(4, 5, 3)
    c.tone(smooth(0.60, 0.68, n), '#F5B336', 0.65)
    c.tone(smooth(0.72, 0.78, n), '#E2962C', 0.55)
    n = c.noise(5, 7, 9)
    c.tone(smooth(0.62, 0.70, n), '#FFF0A8', 0.7)


@tile('krice', 128, 128)
def _(c):
    c.fill('#E2682E')
    g = np.random.default_rng(3)
    for i in range(560):
        x, y, a = g.uniform(-3, 131), g.uniform(-3, 131), g.uniform(0, 180)
        c.oval(x, y + 0.8, 6.0, 3.1, '#C24E1E', 1, a)
        c.oval(x, y, 5.3, 2.5, ['#FF9A58', '#FFAA66', '#F88846'][int(g.integers(3))], 1, a)
    c.dabs(16, '#7CC858', 3.2, 4, aspect=1.1)
    c.dabs(12, '#FFD54E', 3.0, 5, aspect=1.2)


flat('ketchup', '#F0423A', '#C41F26')


@tile('flag', 96, 64, 'pack')
def _(c):
    c.grad([(0, '#5FA6F2'), (1, '#3F80DC')])
    whale2d(c, 45, 36, 27, '#FFFFFF', '#CFE3FA', '#22305C')


@tile('plate_cream', 192, 192)
def _(c):
    c.grad([(0, '#FFFDF6'), (0.72, '#FFFBF0'), (0.74, '#EFE4D2'), (0.80, '#FFFDF6'), (1, '#FFF8EA')], 'r')
    c.ring(96, 96, 89, '#F29A8A', 3.4)
    for i in range(24):
        a = i * math.pi / 12
        c.oval(96 + 82 * math.cos(a), 96 + 82 * math.sin(a), 1.9, 1.9, '#F29A8A')


@item('omurice', '蛋包饭', '小吃', yaw=-16, pitch=32, collider='cylinder', fill=0.88)
def omurice():
    SY = 0.80
    out = plate(12.4, 2.4, 24, 'plate_cream', rim=0.80, foot=0.52, th=0.4, sy=SY)
    z0 = 1.25
    # 茄汁炒饭的芯
    L, Wd, Hh = 8.6, 4.9, 4.5

    def shape(p):
        """拉成橄榄形，底压平，略弯。"""
        v = p.v
        v[:, 2] = np.where(v[:, 2] < 0, v[:, 2] * 0.42, v[:, 2])
        v[:, 1] += 0.018 * v[:, 0] ** 2
        return p
    core = ball(1, 1, 1, 14, 6, 'krice', 'Food', 180, lambda d: 1 + 0.02 * noise3(d, 5, 7), uv='front', gloss=0.4)
    core.v = core.v[:, [2, 1, 0]] * [1, -1, 1]
    core.v = core.v[:, [0, 1, 2]] * [L * 0.94, Wd * 0.93, Hh * 0.92]
    if volume(core) < 0:
        core.flip()
    core.planar('yz', (-Wd, -Hh, Wd, Hh))
    out.append(shape(core).move(0, 0.6, z0 + 1.7))
    with quality(1):
        kb = ball(1, 1, 1, 14, 8, 'krice', 'Food', 180)
        kb.v = kb.v[:, [2, 1, 0]] * [L * 0.95, -Wd * 0.95, Hh * 0.94]
        if volume(kb) < 0:
            kb.flip()
        shape(kb).move(0, 0.6, z0 + 1.7)
    gr = grains(kb, 26, 7, keep=lambda p, n: p[0] > 5.0 and p[2] > z0 + 0.5, l=0.50, w=0.24, tex='krice_g')
    gr.fx.update(ink=(0.62, 0.22, 0.12))
    gr.mat = 'Food'
    out.append(gr)
    for x, y, z, t in ((6.9, -1.5, 3.9, 'peas'), (6.6, 1.3, 5.2, 'peas'), (7.4, 0.6, 3.6, 'peas'), (6.3, -2.4, 3.0, 'corn'), (7.5, -0.6, 4.6, 'corn')):
        out.append(ball(0.44, 0.44, 0.42, 6, 3, t, 'Food', gloss=0.8, lw=0.7).move(x, y, z))
    # 蛋皮：右端敞口
    lat = np.radians(np.linspace(-90, 30, seg(7) + 1))
    pr = np.stack([np.cos(lat), np.sin(lat)], 1)
    th = 0.055
    pr = np.vstack([pr, [pr[-1] * (1 + 0.004) + [0, 0.035]], [pr[-1] * (1 - th) + [0, 0.045]], [pr[-1] * (1 - th * 1.3) + [0, -0.05]]])
    pr[0, 0] = 0
    eg = lathe(pr, 22, 'omelette', 'Food', 180, zadd=lambda t, r: 0.055 * np.sin(t * 3 + 1.0) * (r > 0.80) + 0.03 * np.sin(t * 7) * (r > 0.80), gloss=0.75, gp=26, grp='egg', sss=0.8)
    eg.v = eg.v[:, [2, 1, 0]] * [L, -Wd, Hh]
    if volume(eg) < 0:
        eg.flip()
    eg.planar('xy', (-L, -Wd, L, Wd))
    # 顺长的几道褶
    v = eg.v
    k = np.clip(v[:, 2] / Hh, 0, 1)
    v[:, 2] += 0.14 * np.sin(v[:, 1] * 2.1 + v[:, 0] * 0.35) * k
    out.append(shape(eg).move(0, 0.6, z0 + 1.7))

    def top(x, y):
        yy = y - 0.6 - 0.018 * x ** 2
        q = np.clip(1 - (x / L) ** 2 - (yy / Wd) ** 2, 0, 1)
        return z0 + 1.7 + Hh * np.sqrt(q)
    # 番茄酱爱心，尾巴拖成一条线
    t = np.linspace(0, 1, seg(22) + 1) * 2 * math.pi
    hx, hy = 16 * np.sin(t) ** 3, 13 * np.cos(t) - 5 * np.cos(2 * t) - 2 * np.cos(3 * t) - np.cos(4 * t)
    X, Y = -1.6 + hx * 0.165, 0.1 + hy * 0.150
    out.append(sweep(np.stack([X, Y, top(X, Y) + 0.10], 1), 0.33, 5, 'ketchup', 'Food', 180, 'round', caps=1, gloss=1.0, gp=50, lw=0.8))
    s = np.linspace(0, 1, seg(17) + 1)
    X, Y = 2.2 + 2.6 * s, -0.4 + 1.45 * np.sin(s * 3.2 * math.pi)
    out.append(sweep(np.stack([X, Y, top(X, Y) + 0.10], 1), 0.30, 5, 'ketchup', 'Food', 180, 'round', caps=1, gloss=1.0, gp=50, lw=0.8))
    # 小旗
    fx, fy = -5.0, 0.9
    zt = float(top(np.array([fx]), np.array([fy]))[0])
    out.append(rod((fx, fy, zt - 0.6), (fx, fy, zt + 5.8), 0.09, 0.09, 5, 'bamboo', 'Wood'))
    fl = gridsheet(5, 1, lambda u, v: np.stack([u * 3.3, 0.24 * np.sin(u * 5.2), (v - 0.5) * 2.2], -1), 0.05, 'flag', 'Ware', 60, gloss=0.1)
    out.append(fl.move(fx, fy, zt + 4.5))
    # 配菜
    for p in broccoli(1.25, 11):
        out.append(p.rot('x', 26).move(-2.6, -6.3, z0 + 0.3))
    for p in cherry(1.3):
        out.append(p.rot('x', 14).move(0.6, -6.7, z0 + 0.2))
    for p in cherry(1.15):
        out.append(p.rot('x', 10).rot('z', 40).move(3.0, -6.5, z0 + 0.2))
    out.append(lettuce(6.5, 3.4, 9, 0.6).rot('z', 176).move(-5.6, -4.4, z0 + 0.2))
    for x, y, h, w, ph in ((3.4, 1.2, 5.2, 0.55, 0.8), (6.0, 1.0, 4.6, 0.48, 3.0)):
        out.append(steam(x, y, 6.6, h, w, 0.95, ph))
    return out


flat('krice_g', '#FFB070', '#F07C3A')
flat('peas', '#A4E36C', '#5FB548')
flat('corn', '#FFE76E', '#F5B52E')


# ---------------------------------------------------------------- 定食

@tile('tray_wood', 256, 192)
def _(c):
    c.grad([(0, '#C27B4E'), (0.5, '#AE693F'), (1, '#9A5836')])
    for i in range(13):
        y = 6 + i * 15
        c.line([(0, y), (60, y + 5), (130, y - 4), (200, y + 4), (256, y)], '#8A4B2C', 1.7, 0.5)
        c.line([(0, y + 6), (80, y + 9), (170, y + 3), (256, y + 7)], '#D99A6A', 1.4, 0.45)


@tile('tray_rim', 128, 16)
def _(c):
    c.grad([(0, '#C98556'), (0.5, '#A05C38'), (1, '#7E4229')])


@tile('bowl_miso', 256, 80)
def _(c):
    c.grad([(0, '#3B2B33'), (0.6, '#2A1D25'), (1, '#1D141B')])
    c.rect(0, 0, 256, 6, '#D9423E')
    for i in range(3):
        blossom(c, 128 + (i - 1) * 28, 42 + (i % 2) * 8, 11 - (i % 2) * 2, '#F0C257', '#A86F2A', i * 20)


flat('miso_in', '#E2524A', '#B52E33')


@tile('miso', 128, 128)
def _(c):
    c.grad([(0, '#E3A960'), (0.7, '#D6954A'), (1, '#B97836')], 'r')
    n = c.noise(3, 3, 2)
    c.tone(smooth(0.52, 0.62, n), '#F0C688', 0.8)
    c.tone(smooth(0.66, 0.74, n), '#F9DDAC', 0.8)


@tile('katsu', 64, 96)
def _(c):
    # 横切面：外圈面衣、里面粉白的肉
    c.fill('#C97A2C')
    c.tone(smooth(0.5, 0.58, c.noise(9, 7, 3)), '#EDAE52', 0.9)
    c.rect(7, 8, 57, 88, '#FFF0DC', 9)
    c.rect(10, 12, 54, 84, '#FBD9C8', 8)
    c.dabs(22, ['#F3BFAE', '#FFEDE2'], 4.4, 2, box=(12, 14, 52, 82), aspect=3.2, rot=20)
    c.line([(12, 26), (28, 22), (52, 27)], '#FFF7EE', 5, 0.9)


@tile('cabbage', 128, 96)
def _(c):
    c.fill('#A9D972')
    g = np.random.default_rng(2)
    cols = ['#E9F9C0', '#D4F0A0', '#F6FFDC', '#BFE585', '#FFFFEE']
    for i in range(150):
        x, y, a = g.uniform(-8, 136), g.uniform(-8, 104), g.uniform(-60, 60)
        q = math.radians(a)
        l = g.uniform(9, 19)
        c.line([(x, y + 1.3), (x + l * math.cos(q), y + 1.3 + l * math.sin(q))], '#86BF52', 3.2, 0.8, False)
        c.line([(x, y), (x + l * math.cos(q), y + l * math.sin(q))], cols[int(g.integers(5))], 2.4, 1, False)


flat('wakame', '#4E8F5A', '#2B5F42')
flat('dish_blue', '#A9D0F2', '#6FA6E0')


@item('set_meal', '炸猪排定食', '小吃', yaw=-14, pitch=43, fill=0.92)
def set_meal():
    out = tray(rrect(34.5, 25.6, 2.2, 2), 1.9, 0.6, 'tray_rim', 'Wood', taper=0.97, floor=0.5, intex='tray_wood', bev=0.2)
    f = 0.5
    # 米饭
    b = bowl(5.7, 5.2, 16, 'bowl_navy', 'white', lip='white', m=2)
    with quality(1):
        rb, _ = mound(5.3, 3.5, 4.5, 14, 3, pw=2.4, seed=4, bump=0.09)
    rc, _ = mound(5.3, 3.5, 4.5, 14, 3, pw=2.4, seed=4, bump=0.09, grp='rice')
    b += [rc, grains(rb, 10, 3, keep=lambda p, n: p[2] > 5.2)]
    for p in b:
        out.append(p.rot('z', -4).move(-10.4, -5.2, f))
    # 味噌汤
    m = bowl(5.6, 5.0, 16, 'bowl_miso', 'miso_in', lip='miso_in', m=2)
    m.append(liquid(5.1, 4.1, 16, 'miso', grp='soup', aomin=0.85))
    for x, y, a in ((-1.5, -0.9, 10), (1.1, 0.9, -15)):
        m.append(rbox(1.45, 1.35, 1.0, 0.12, 'white', 'Pale', 1, 40).rot('z', a).rot('x', 4).move(x, y, 4.35))
    g = rng(5)
    for i in range(3):
        q = g.uniform(0, 6.28)
        r = g.uniform(1.2, 3.4)
        m.append(puff(leafshape(2.2, 1.0, 4), 0, lambda d, p: 0.12 + d * 0.3, lambda d, p: 0.05 + 0 * d, 'wakame', 'Leaf', 60, gloss=0.7).rot('z', g.uniform(0, 360)).move(r * math.cos(q), r * math.sin(q), 4.18))
    m.append(scallions([(-0.4, 1.6, 4.15), (2.8, -1.0, 4.15), (0.4, -3.4, 4.15)], 6, 0.38))
    for p in m:
        out.append(p.move(10.4, -5.0, f))
    # 主菜盘：猪排、卷心菜
    pl = plate(9.6, 2.0, 16, 'plate_blue', rim=0.78, foot=0.55, th=0.35, sy=0.80, grp='main')
    zt = 1.2
    pl.append(mound(4.4, 2.8, zt - 0.1, 12, 3, 'cabbage', 'Leaf', pw=1.9, bump=0.16, seed=6, k=9)[0].move(-3.4, 1.9, 0))
    for i in range(6):
        w = rbox(1.72, 7.4 - 0.25 * abs(i - 2.5) ** 1.5, 2.3, 0.55, 'fry', 'Food', 1, 50, faces=dict(right='katsu', left='katsu'), gloss=0.35, grp='k%d' % i)
        pl.append(w.rot('y', -20).rot('z', 4).move(-3.7 + i * 1.92, -1.5 + 0.12 * i, zt + 1.25))
    for p in cherry(1.05):
        pl.append(p.rot('x', 10).move(5.3, 3.6, zt))
    pl.append(slab(circle(1.35, 10), 0.4, 0.07, 'lemon', 'Food', ang=50).rot('x', 60).rot('z', -20).move(2.6, 4.3, zt + 1.2))
    s = np.linspace(0, 1, seg(15) + 1)
    X, Y = -4.4 + 9.6 * s, -1.7 + 1.35 * np.sin(s * 5.5 * math.pi)
    pl.append(sweep(np.stack([X, Y, zt + 2.62 + 0.12 * np.cos(s * 12 * math.pi)], 1), 0.30, 4, 'tako_sauce', 'Food', 180, 'round', caps=1, gloss=0.9, gp=50, lw=0.8))
    for p in pl:
        out.append(p.move(-5.2, 5.0, f))
    # 小碟腌萝卜
    d = plate(4.4, 1.4, 12, 'dish_blue', rim=0.72, foot=0.55, th=0.3, grp='dish')
    for i, (x, y, a) in enumerate(((-1.1, 0.5, 8), (0.2, -0.1, -6), (1.4, 0.4, 14))):
        d.append(slab(circle(1.45, 9), 0.36, 0.07, 'takuan', 'Food', ang=50, gloss=0.7).rot('x', 24 + i * 6).rot('z', a).move(x, y, 1.0 + 0.1 * i))
    for p in d:
        out.append(p.move(10.6, 6.6, f))
    # 筷子
    for p in chopsticks((0.0, -10.9, f + 0.75), 180, 21, 0.35, 1.0, 'chopwood', 'red', 0.40):
        out.append(p)
    out.append(rbox(1.2, 2.6, 0.55, 0.2, 'dish_blue', 'Ware', 1, 50).move(-8.6, -10.9, f + 0.27))
    for x, y, z, h, w, ph in ((-10.6, -5.0, 9.0, 5.4, 0.6, 0.4), (10.4, -4.8, 5.6, 6.2, 0.6, 2.6)):
        out.append(steam(x, y, z, h, w, 1.0, ph))
    return out


# ---------------------------------------------------------------- 蜜瓜包

@tile('melon', 192, 192)
def _(c):
    X, Y = c.uvn()
    x, y = (X - 0.5) * 2, (Y - 0.5) * 2
    r = np.hypot(x, y)
    c.grad([(0, '#FFE9A0'), (0.55, '#FBD477'), (0.82, '#EDB04E'), (1, '#CF8234')], 'r')
    # 斜格：越靠边越密，像贴在半球上
    k = np.arcsin(np.clip(r, 0, 0.999)) / np.maximum(r, 1e-4)
    u, v = (x * k + y * k) * 0.7071, (x * k - y * k) * 0.7071
    s = 2.55
    du = np.abs((u * s) % 1 - 0.5)
    dv = np.abs((v * s) % 1 - 0.5)
    g = np.minimum(0.5 - du, 0.5 - dv)
    c.tone(1 - smooth(0.05, 0.11, g), '#C27B30', 0.95)
    c.tone(1 - smooth(0.02, 0.05, g), '#9C5A24', 0.75)
    hi = smooth(0.06, 0.10, g) * (1 - smooth(0.13, 0.18, g)) * ((((u * s) % 1) < 0.5) | (((v * s) % 1) > 0.5))
    c.tone(hi, '#FFF6CC', 0.85)
    n = c.noise(9, 9, 2)
    c.tone(smooth(0.60, 0.66, n) * smooth(0.14, 0.2, g), '#F3BE5C', 0.55)
    gg = np.random.default_rng(4)
    for i in range(240):
        q, a = math.sqrt(gg.random()) * 92, gg.uniform(0, 6.28)
        c.oval(96 + q * math.cos(a), 96 + q * math.sin(a), 1.3, 1.1, '#FFFFFF', 0.9)


@tile('bun_side', 128, 48)
def _(c):
    c.grad([(0, '#F2B95E'), (0.4, '#F7D190'), (0.75, '#E9B160'), (1, '#B9722F')])


@tile('crumb', 128, 96)
def _(c):
    """面包芯：外皮一圈，里面软白带气孔。"""
    c.fill('#E3A24C')
    c.blob([(6, 88), (4, 52), (18, 18), (64, 4), (110, 18), (124, 52), (122, 88), (64, 94)], '#FFFBEA')
    c.dabs(54, ['#F8EBC6', '#F3E0B2'], 3.0, 3, box=(12, 16, 116, 86), aspect=1.5)
    c.dabs(40, '#FFFFFF', 2.2, 4, box=(12, 16, 116, 86), aspect=1.5)


@tile('paper_kraft', 128, 128, 'pack')
def _(c):
    c.fill('#FFF9EC')
    for i in range(9):
        for j in range(9):
            if (i + j) % 2 == 0:
                c.rect(i * 14.2, j * 14.2, i * 14.2 + 14.2, j * 14.2 + 14.2, '#F9C9D6')
    c.rect(0, 0, 128, 128, None, 0, line='#F29DBA', lw=3)


def dome_bun(r, h, tex='melon', n=26, m=8, side='bun_side', **fx):
    """圆包：上面是酥皮，靠底收进去一圈。"""
    lat = np.linspace(0, 1, seg(m) + 1)
    a = lat * math.pi / 2
    pr = np.stack([r * np.cos(a) ** 0.86, 1.15 + (h - 1.15) * np.sin(a) ** 0.92], 1)
    pr[-1, 0] = 0
    top = lathe(pr, n, tex, 'Food', 180, uv='top', box=r * 1.01, **dict(dict(gloss=0.25, gp=20, grp='bun'), **fx))
    low = lathe([(0, 0), (r * 0.80, 0), (r * 0.93, 0.35), (r * 0.99, 1.0), (r, 1.15)], n, side, 'Food', 90, vs=[0, 0, 0.3, 0.9, 1], gloss=0.2, grp=fx.get('grp', 'bun'))
    return [top, low]


@item('bread_melon', '蜜瓜包', '小吃', yaw=-14, pitch=30, collider='cylinder', fill=0.86)
def bread_melon():
    out = [napkin(15.0, 'paper_kraft', 2).rot('z', 40)]
    for p in dome_bun(5.7, 5.3, grp='b1'):
        out.append(p.rot('x', 13).rot('z', 12).move(-2.4, -1.4, 1.45))
    # 后面斜靠着一只
    for p in dome_bun(5.4, 5.0, grp='b2'):
        out.append(p.rot('x', 14).rot('y', 24).rot('z', 24).move(4.6, 3.6, 2.2))
    # 掰开的一块，露出软心
    R, h = 3.6, 3.7
    t = np.linspace(0, math.pi, seg(9) + 1)
    ol = np.stack([R * np.cos(t), h * np.sin(t) ** 0.75], 1)
    ol = np.vstack([ol, [(-R * 0.9, 0)], [(R * 0.9, 0)]])[:-1]
    b = puff(np.array(ol), 1.1, lambda d, p: 0.10 + 0.16 * np.sin(p[:, 0] * 3.1) * np.sin(p[:, 1] * 3.3) * np.clip(d, 0, 1), dome(2.0, 2.3), 'crumb', 'Food', 60, backtex='melon', gloss=0.1)
    out.append(b.rot('x', 72).rot('z', -8).move(4.2, -6.0, 0.35))
    return out


# ---------------------------------------------------------------- 可颂

@tile('croissant', 96, 64)
def _(c):
    # v 沿一节：上端是压在外面的酥边
    c.grad([(0, '#FFD98A'), (0.10, '#F7BE62'), (0.4, '#E89A3E'), (0.78, '#C96F2A'), (0.93, '#A9541F'), (1, '#8E4218')])
    for i in range(7):
        y = 6 + i * 8.6
        c.line([(-2, y + 2), (24, y - 1), (52, y + 2.5), (98, y - 0.5)], ('#FFE4A6', '#C0702A')[i % 2], 1.6, 0.58)
    n = c.noise(3, 5, 4)
    c.tone(smooth(0.60, 0.68, n), '#F9CB74', 0.6)


@item('bread_croissant', '可颂', '小吃', yaw=-10, pitch=34, fill=0.88)
def bread_croissant():
    out = [napkin(16.5, 'paper_blue', 5).rot('z', 45).scale(1.0, 0.86, 1)]

    def one(R, seg_n=7, wmax=2.9, seed=1):
        """弯月形，七节，每节一头鼓出来压住后一节。"""
        parts = []
        a0, a1 = math.radians(200), math.radians(340)
        # 从两端往中间，每节都比上一节粗；中间一节最大
        order = list(range(seg_n))
        mid = seg_n // 2
        for i in order:
            u0, u1 = i / seg_n, (i + 1) / seg_n
            s = -1 if i < mid else 1
            t = np.linspace(0, 1, seg(5) + 1)
            # 每节在朝中间的方向上伸进去一点
            lo, hi = u0 - (0.03 if s > 0 else 0.0), u1 + (0.03 if s < 0 else 0.0)
            if i == mid:
                lo, hi = u0 - 0.01, u1 + 0.01
            u = lo + (hi - lo) * t
            env = lambda q: wmax * np.clip(np.sin(math.pi * np.clip(0.055 + 0.89 * q, 0, 1)), 0.02, 1) ** 0.72
            r = env(u)
            if i == mid:
                lip = 1.05 + 0.05 * np.sin(math.pi * t)
            else:
                k = t if s < 0 else 1 - t     # k=1 是靠中间那头，被中间一节压住
                lip = 1.13 - 0.22 * k ** 1.3
                lip = lip * np.where(k < 0.02, 0.97, 1)
            r = r * lip
            a = a0 + (a1 - a0) * u
            P = np.stack([R * np.cos(a), R * np.sin(a), np.zeros_like(a)], 1)
            p = sweep(P, np.stack([r * 0.86, r], 1), 12, 'croissant', 'Food', 100, 'round' if i in (0, seg_n - 1) else 'flat', up=(0, 0, 1), caps=2, gloss=0.75, gp=26, grp='c%d_%d' % (seed, i))
            if s > 0:
                p.uv[..., 1] = 1 - p.uv[..., 1]
            nn = unit(p.v - np.stack([R * np.cos(np.arctan2(p.v[:, 1], p.v[:, 0])), R * np.sin(np.arctan2(p.v[:, 1], p.v[:, 0])), 0 * p.v[:, 0]], 1) + 1e-9)
            p.v = p.v + nn * (0.07 * np.sin(p.v[:, :1] * 3 + i) * np.sin(p.v[:, 1:2] * 2.6 + seed))
            parts.append(p)
        for p in parts:
            p.v[:, 2] = np.where(p.v[:, 2] < -1.6, -1.6 + (p.v[:, 2] + 1.6) * 0.25, p.v[:, 2])
            p.move(0, R * 0.86, 0)
        return parts
    for p in one(7.2, 7, 2.95, 1):
        out.append(p.rot('z', 6).move(-0.6, -2.4, 2.1))
    for p in one(6.6, 7, 2.7, 2):
        out.append(p.rot('x', 10).rot('z', 196).move(1.2, 4.0, 3.0))
    return out


@tile('paper_blue', 128, 128, 'pack')
def _(c):
    c.fill('#F4FAFF')
    for i in range(10):
        c.rect(i * 14, 0, i * 14 + 6, 128, '#CFE4F9')
    c.rect(0, 0, 128, 128, None, 0, line='#7FB2EC', lw=3)
    for x, y in ((25, 25), (103, 103), (25, 103), (103, 25)):
        c.oval(x, y, 15, 15, '#FFFFFF')
        tail2d(c, x, y + 1, 10, '#5E97E6')


# ---------------------------------------------------------------- 咖喱面包

@tile('panko', 256, 128)
def _(c):
    """面包糠：细碎、有高有低。"""
    c.grad([(0, '#F0B052'), (0.5, '#DE9238'), (1, '#B9672A')])
    c.tone(smooth(0.52, 0.60, c.noise(4, 7, 3)), '#C87A2E', 0.7)
    c.dabs(620, ['#A3561F', '#B4622A'], 3.1, 1, aspect=1.7, jitter=0.5, a=0.75)
    c.dabs(900, ['#FFD88A', '#F9C468', '#EFAE50'], 2.5, 2, aspect=1.6, jitter=0.5, a=0.9)
    c.dabs(240, '#FFF0BE', 1.6, 3, aspect=1.5, jitter=0.5, a=0.95)


@tile('curry_fill', 160, 112)
def _(c):
    c.fill('#C87C2E')
    c.tone(smooth(0.5, 0.58, c.noise(9, 12, 3)), '#EDAE52', 0.9)
    c.blob([(7, 58), (16, 24), (48, 8), (104, 7), (142, 22), (154, 56), (142, 90), (104, 105), (52, 105), (18, 90)], '#FFF0C8')
    c.dabs(60, ['#F0DBA6', '#FFFBE8'], 3.4, 7, box=(10, 12, 150, 100), aspect=1.6)
    c.blob([(24, 60), (30, 36), (56, 22), (100, 21), (130, 36), (138, 58), (128, 80), (98, 92), (56, 92), (32, 82)], '#8E4214')
    c.blob([(28, 59), (34, 38), (58, 26), (99, 25), (126, 38), (133, 57), (124, 76), (97, 87), (57, 87), (36, 78)], '#C26A20')
    n = c.noise(4, 5, 9)
    X, Y = c.xy()
    m = (((X - 81) / 50) ** 2 + ((Y - 57) / 29) ** 2) < 1
    c.tone(smooth(0.55, 0.62, n) * m, '#E29238', 0.85)
    for x, y, w, h, q, col in ((58, 44, 15, 12, 12, '#FFDD86'), (100, 66, 16, 12, -14, '#FFDD86'), (80, 74, 13, 10, 20, '#FF8E3C'), (106, 40, 13, 10, 8, '#FF8E3C'), (76, 50, 11, 9, 40, '#7A3C24'), (50, 68, 11, 9, -20, '#7A3C24')):
        c.oval(x, y + 1.6, w * 0.62, h * 0.62, '#8E4214', 1, q)
        c.oval(x, y, w * 0.58, h * 0.56, col, 1, q)
        c.oval(x - 2, y - 2, w * 0.22, h * 0.16, '#FFFFFF', 0.65, q)


@item('bread_curry', '咖喱面包', '小吃', yaw=-14, pitch=30, fill=0.86)
def bread_curry():
    out = [napkin(15.5, 'paper_kraft', 7).rot('z', 42).scale(1, 0.9, 1)]
    bump = lambda sd: (lambda d: 1 + 0.030 * noise3(d, sd, 9.0) + 0.018 * noise3(d, sd + 9, 18.0))
    b = ball(6.4, 4.2, 3.1, 24, 12, 'panko', 'Food', 180, bump(3), gloss=0.35, gp=24, grp='b1')
    out.append(b.rot('z', 16).move(1.8, 3.2, 3.42))
    # 掰开的半只，切口朝前
    h = ball(4.5, 6.0, 3.2, 20, 11, 'panko', 'Food', 180, bump(8), gloss=0.35, gp=24, grp='b2')
    v = h.v
    cut = -1.0
    c0 = v[:, 1] < cut
    k = np.sqrt(np.clip(1 - (v[:, 1] / 6.0) ** 2, 0.02, 1))
    k0 = math.sqrt(1 - (cut / 6.0) ** 2)
    v[c0, 0] *= (k0 / k[c0]) * np.clip(1 - (cut - v[c0, 1]) / 5.0, 0, 1)
    v[c0, 2] *= (k0 / k[c0]) * np.clip(1 - (cut - v[c0, 1]) / 5.0, 0, 1)
    v[c0, 1] = cut + 0.0
    h = Part(v, h.f, h.uv, h.tex, h.mat, 60, **h.fx)
    n = np.cross(h.v[h.f[:, 1]] - h.v[h.f[:, 0]], h.v[h.f[:, 2]] - h.v[h.f[:, 0]])
    face = unit(n)[:, 1] < -0.985
    h = Part(h.v, h.f[~face], h.uv[~face], h.tex, h.mat, 60, **h.fx)
    m = seg(22)
    a = np.arange(m) / m * 2 * math.pi
    ol = np.stack([4.5 * k0 * 1.0 * np.cos(a), 3.2 * k0 * 1.0 * np.sin(a)], 1)
    f = puff(ol, 1.05, lambda d, p: 0.25 * np.clip(d / 0.9, 0, 1) - 0.10 + 0.14 * np.sin(p[:, 0] * 2.7) * np.sin(p[:, 1] * 3.1) * np.clip(d, 0, 1), False, 'curry_fill', 'Food', 60, gloss=0.75, gp=26, grp='b2')
    f.rot('x', 90).move(0, cut, 0)
    for p in (h, f):
        out.append(p.rot('x', -20).rot('z', -12).move(-2.6, -2.2, 3.46))
    for x, y, z, s in ((-2.4, -4.6, 6.4, 0.9), (0.2, -4.0, 6.4, 1.2)):
        out.append(steam(x, y, z, 4.2 * s, 0.42, 0.7, s * 5))
    return out
