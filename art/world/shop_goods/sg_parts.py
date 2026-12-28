"""几件商品共用的食材和零件：炸鸡块、玉子烧、西兰花、小番茄、章鱼香肠、草莓、奶油、软包装袋、杯子。"""
from sg_base import *


def noise3(d, seed, k):
    """方向上的平滑起伏（约 -0.6..0.6），给食物表面用。"""
    g = rng(seed)
    a = g.normal(size=(6, 3)) * k
    p = g.uniform(0, 6.28, 6)
    return np.sin(d @ a.T + p).mean(-1)


# ---------------------------------------------------------------- 食材贴图

@tile('fry', 128, 128)
def _(c):
    c.grad([(0, '#F2B65A'), (0.5, '#E9A246'), (1, '#CF7F30')])
    n = c.noise(4, 4, 2)
    c.tone(smooth(0.50, 0.58, n), '#D98834', 0.8)
    c.tone(smooth(0.62, 0.70, n), '#B8662A', 0.7)
    d1, d2, _ = c.cells(13, 13, 4)
    c.tone(1 - smooth(0.03, 0.14, d2 - d1), '#A85A26', 0.62)
    c.tone(1 - smooth(0.12, 0.26, d1), '#FFDC93', 0.75)
    d1, d2, _ = c.cells(26, 26, 8)
    c.tone(1 - smooth(0.10, 0.22, d1), '#FFE9B4', 0.35)


@tile('egg_roll', 96, 96)
def _(c):
    c.fill('#FFD559')
    for i in range(5):
        k = 1 - i * 0.19
        c.rect(48 - 46 * k, 48 - 46 * k, 48 + 46 * k, 48 + 46 * k, '#FFD95F' if i % 2 else '#FFE68A', 22 * k + 2, line='#E9A62E', lw=2.2)
    c.line([(48, 48), (58, 44), (62, 52), (52, 60), (40, 54)], '#E9A62E', 2.4)
    c.oval(28, 24, 9, 4, '#FFF3BE', 0.8, -30)


@tile('egg_side', 48, 64)
def _(c):
    c.grad([(0, '#FFDF6E'), (0.7, '#FFCB48'), (1, '#EFA833')])
    n = c.noise(4, 3, 3)
    c.tone(smooth(0.56, 0.64, n), '#E59B32', 0.7)
    c.tone(smooth(0.70, 0.76, n), '#C9772A', 0.6)


@tile('broc', 64, 64)
def _(c):
    c.fill('#3E9142')
    c.dabs(260, ['#57B04A', '#6CC255', '#4BA146'], 2.6, 1, aspect=1.2)
    c.dabs(110, ['#93DB68', '#7FCF5C'], 1.7, 2, aspect=1.1)
    c.dabs(60, '#2A6E38', 1.6, 3, aspect=1.2)


flat('broc_stem', '#D7EDA9', '#A2CC6E')


@tile('tomato', 64, 64)
def _(c):
    c.grad([(0, '#F8763F'), (0.18, '#F2503A'), (0.6, '#E63A34'), (1, '#BF2430')])
    c.shine([(20, 16), (15, 24), (16, 33)], 5, 0.85)
    c.speck(23, 11, 2.2)


@tile('sausage', 64, 64)
def _(c):
    c.grad([(0, '#F2836A'), (0.4, '#E65F4C'), (0.8, '#C94438'), (1, '#E89A78')])
    c.shine([(28, 8), (25, 20), (26, 30)], 3.4, 0.7, '#FFD9C4')


@tile('lettuce', 96, 64)
def _(c):
    c.grad([(0, '#A9DF62'), (0.5, '#86CB4E'), (1, '#CDEB95')])
    for i in range(9):
        x = 6 + i * 10.5
        c.line([(48 + (x - 48) * 0.3, 64), (x, 30), (x + (x - 48) * 0.18, 0)], '#E0F5B4', 1.6, 0.8, taper=(0.1, 0.8))
    n = c.noise(5, 8, 4)
    c.tone(smooth(0.55, 0.62, n), '#5FAF3F', 0.55)
    c.rect(0, 0, 96, 3, '#5CAE42')


@tile('berry', 128, 96)
def _(c):
    c.grad([(0, '#FFB59A'), (0.10, '#F75B50'), (0.4, '#EE3340'), (1, '#C81E36')])
    for r in range(7):
        for i in range(12):
            x = (i + (r % 2) * 0.5) * 128 / 12
            y = 14 + r * 12
            c.oval(x, y + 0.8, 3.0, 4.0, '#B0152C', 0.85)
            c.oval(x, y, 1.7, 2.7, '#FFE08A')
            c.oval(x - 0.4, y - 0.9, 0.7, 1.0, '#FFFFFF')
    for x in (22, 86):
        c.shine([(x, 14), (x - 5, 26), (x - 4, 40)], 4.2, 0.55)


@tile('berry_cut', 96, 96)
def _(c):
    c.blob([(48, 95), (18, 66), (6, 30), (24, 6), (48, 12), (72, 6), (90, 30), (78, 66)], '#E22A3C')
    c.put(np.where(c.arr()[..., :3].mean(-1, keepdims=True) > 0.99, hexc('#E22A3C'), c.arr()[..., :3]))
    c.blob([(48, 84), (26, 62), (16, 32), (30, 16), (48, 22), (66, 16), (80, 32), (70, 62)], '#FF7F78')
    c.blob([(48, 72), (33, 56), (26, 34), (36, 26), (48, 34), (60, 26), (70, 34), (63, 56)], '#FFC4B8')
    c.blob([(48, 62), (40, 50), (40, 38), (48, 42), (56, 38), (56, 50)], '#FFF1EA')
    for a in range(0, 360, 24):
        q = math.radians(a)
        c.line([(48 + 14 * math.cos(q), 46 + 18 * math.sin(q)), (48 + 32 * math.cos(q), 46 + 34 * math.sin(q))], '#FFE3DA', 1.1, 0.8)


@tile('cream', 64, 64)
def _(c):
    c.grad([(0, '#FFFFFF'), (0.6, '#FFFBEF'), (1, '#F8EAD6')])


@tile('nori', 96, 96)
def _(c):
    c.grad([(0, '#2C4438'), (0.5, '#20342C'), (1, '#1A2A26')])
    c.dabs(420, ['#38564A', '#426650', '#17251F', '#2F4D3E'], 3.0, 1, aspect=3.2, rot=12, a=0.8)
    c.dabs(60, '#6D9472', 1.4, 2, aspect=2.6, rot=12, a=0.7)


@tile('lemon', 64, 64)
def _(c):
    c.oval(32, 32, 32, 32, '#F6C92E')
    c.fill('#F6C92E')
    c.oval(32, 32, 28, 28, '#FFF9D6')
    for i in range(8):
        a = math.radians(i * 45 + 22)
        p = [(32 + 3 * math.cos(a), 32 + 3 * math.sin(a)), (32 + 25 * math.cos(a - 0.33), 32 + 25 * math.sin(a - 0.33)), (32 + 26 * math.cos(a), 32 + 26 * math.sin(a)),
             (32 + 25 * math.cos(a + 0.33), 32 + 25 * math.sin(a + 0.33))]
        c.poly(p, '#FFE04E')
        c.line([(32 + 9 * math.cos(a), 32 + 9 * math.sin(a)), (32 + 21 * math.cos(a), 32 + 21 * math.sin(a))], '#FFF3A6', 1.6)


@tile('umeboshi', 48, 48)
def _(c):
    c.grad([(0, '#F2606A'), (0.6, '#D93A52'), (1, '#AE2443')])
    n = c.noise(5, 3, 1)
    c.tone(smooth(0.55, 0.62, n), '#A51F40', 0.6)
    c.shine([(16, 10), (12, 18), (14, 26)], 4, 0.7)


@tile('takuan', 64, 64)
def _(c):
    c.fill('#F2B61C')
    c.oval(32, 32, 28.5, 28.5, '#FFD93F')
    c.oval(31, 31, 23, 23, '#FFE25C')
    c.oval(30, 29, 14, 14, '#FFEB82')
    c.shine([(14, 26), (20, 15), (32, 10)], 3.4, 0.8)


@tile('salmon', 64, 64)
def _(c):
    c.fill('#F58A5E')
    c.dabs(90, ['#FFA97A', '#FFC19A', '#EE7449', '#FF9A6C'], 6, 1, aspect=1.9)
    c.dabs(26, '#FFE4D0', 3, 2, aspect=3)


@tile('tako_sauce', 64, 64)
def _(c):
    c.grad([(0, '#6E2E18'), (0.5, '#5A2314'), (1, '#43180F')])
    n = c.noise(4, 4, 2)
    c.tone(smooth(0.5, 0.58, n), '#7E3A1E', 0.7)
    c.shine([(12, 20), (24, 11), (38, 12)], 4.5, 0.75, '#F0B98C')
    c.shine([(46, 16), (51, 21)], 3.2, 0.7, '#F0B98C')


flat('sesame_b', '#4A4350', '#2B2530')
flat('sesame_w', '#FFF3D2', '#EFD6A0')
flat('parsley', '#6CC04E', '#3B8F3C')


# ---------------------------------------------------------------- 食材造型

def nugget(r, seed, tex='fry', n=9, m=6, rough=0.17, sy=0.85, sz=0.78, **fx):
    f = lambda d: 1 + rough * noise3(d, seed, 2.0) + rough * 0.45 * noise3(d, seed + 50, 5.5)
    return ball(r, r * sy, r * sz, n, m, tex, 'Food', 180, f, **dict(dict(gloss=0.30, gp=30), **fx))


def tamago(w=2.2, d=2.6, h=2.9):
    """玉子烧切块，切面朝 -Y。"""
    return rbox(w, d, h, 0.62, 'egg_side', 'Food', 1, 60, faces=dict(front='egg_roll', back='egg_roll'), gloss=0.35)


def broccoli(s=1.0, seed=1):
    g = rng(seed)
    st = lathe([(0.0, 0), (0.42, 0.02), (0.40, 0.8), (0.75, 1.5)], 7, 'broc_stem', 'Leaf', 60)
    st.fx['grp'] = 'br%d' % seed
    out = []
    for i in range(7):
        a = i * 60 + g.uniform(-10, 10)
        r = 0 if i == 6 else 0.78
        z = 2.1 if i == 6 else 1.55
        b = ball(0.72, 0.72, 0.66, 6, 3, 'broc', 'Leaf', 180, lambda d, i=i: 1 + 0.16 * noise3(d, seed * 9 + i, 6.0), gloss=0.1, sss=0.2)
        out.append(b.move(r * math.cos(math.radians(a)), r * math.sin(math.radians(a)), z))
    return [p.scale(s) for p in (st, *out)]


def cherry(r=1.25, calyx=True):
    b = ball(r, r, r * 0.95, 10, 6, 'tomato', 'Food', 180, gloss=1.0, gp=70)
    out = [b.move(0, 0, r * 0.95)]
    if calyx:
        t = np.arange(10) / 10 * 2 * math.pi
        rr = np.where(np.arange(10) % 2 == 0, r * 0.62, r * 0.16)
        st = puff(np.stack([rr * np.cos(t), rr * np.sin(t)], 1), 0, lambda d, p: 0.16 - 0.30 * (np.hypot(p[:, 0], p[:, 1]) / r) ** 2, lambda d, p: 0.05 - 0.16 + 0.30 * (np.hypot(p[:, 0], p[:, 1]) / r) ** 2, 'leaf_d', 'Leaf', 60, lw=0.6)
        out.append(st.move(0, 0, r * 1.86))
        out.append(rod((0, 0, r * 1.88), (0.12, 0, r * 2.15), 0.07, 0.06, 4, 'leaf_d', 'Leaf', lw=0.6))
    return out


def octopus(h=3.2, r=0.95):
    """章鱼小香肠。"""
    def rm(th, z):
        k = np.clip(1 - z / (h * 0.42), 0, 1)
        return 1 + 0.30 * k * np.cos(th * 6)
    body = lathe([(0, 0.35), (r * 0.7, 0.18), (r * 1.55, 0.0), (r * 1.42, 0.30), (r * 0.98, h * 0.40), (r * 0.95, h * 0.76), (0, h)], 15, 'sausage', 'Food', 80, rmul=rm, gloss=0.9, gp=60)
    eyes = [ball(0.13, 0.08, 0.16, 4, 2, 'sesame_b', 'Food', lw=0).move(x, -r * 0.95, h * 0.62) for x in (-0.34, 0.34)]
    return [body] + eyes


def lettuce(w, l, seed=1, amp=0.4):
    ph = rng(seed).uniform(0, 6, 3)

    def fn(u, v):
        a = (u - 0.5) * math.pi * 1.05
        r = 0.25 + 0.75 * v
        x = w / 2 * np.sin(a) * r * 1.02
        y = l * (0.5 * (1 - np.cos(a) * r))
        z = 0.15 + amp * v ** 2 * (0.7 + np.sin(a * 5 + ph[0])) + 0.25 * v
        return np.stack([x, y, z], -1)
    return gridsheet(9, 2, fn, 0.06, 'lettuce', 'Leaf', 180, gloss=0.35)


def strawberry(h=3.2, r=1.35, calyx=True, seed=0):
    """草莓：尖朝下时 .rot('x',180)，默认尖朝上。"""
    pr = spline([(0, 0.18 * h), (r * 0.55, 0.0), (r * 0.98, 0.22 * h), (r * 0.86, 0.55 * h), (r * 0.45, 0.88 * h), (0, h)], 7)
    b = lathe(pr, 13, 'berry', 'Food', 180, vs=np.linspace(1, 0, len(pr)), gloss=0.9, gp=60)
    out = [b]
    if calyx:
        t = np.arange(12) / 12 * 2 * math.pi
        rr = np.where(np.arange(12) % 2 == 0, r * 0.95, r * 0.22)
        f = lambda d, p: 0.30 * (np.hypot(p[:, 0], p[:, 1]) / r) ** 2
        st = puff(np.stack([rr * np.cos(t), rr * np.sin(t)], 1), 0, lambda d, p: f(d, p) + 0.05, lambda d, p: -f(d, p) + 0.05, 'leaf', 'Leaf', 60, lw=0.7)
        out.append(st.rot('x', 180).move(0, 0, 0.12))
    return out


def swirl(r, h, tex='cream', ridges=7, twist=0.55, n=28, m=8, power=0.75, amp=0.16, mat='Pale', **fx):
    """裱花奶油：带棱的尖锥，越往上越拧。"""
    v = np.linspace(0, 1, seg(m) + 1)
    pr = np.stack([r * (1 - v ** 1.5) ** power * (1 + 0.10 * np.sin(v * 9)), h * v], 1)
    pr[-1, 0] = 0
    pr = np.vstack([[0, 0.02], [r * 0.86, 0], pr[:]])
    k = 2 * math.pi * twist
    return lathe(pr, n, tex, mat, 180, rmul=lambda th, z: 1 + amp * np.abs(np.cos((th + k * z / h) * ridges / 2)) - amp * 0.5, **dict(dict(gloss=0.45, gp=30, sss=0.6), **fx))


def mintleaf(s=1.0):
    out = []
    for a, k in ((20, 1.0), (160, 0.9)):
        ol = leafshape(1.9 * k, 1.15 * k, 6)
        p = puff(ol, 0, lambda d, q: 0.10 + 0.28 * np.sin(np.clip(q[:, 0] / 1.9, 0, 1) * math.pi), lambda d, q: 0.0 - 0.28 * np.sin(np.clip(q[:, 0] / 1.9, 0, 1) * math.pi), 'mint_leaf', 'Leaf', 60, extra=[(0.6 * k, 0), (1.1 * k, 0)], lw=0.7)
        out.append(p.rot('y', -18).rot('z', a).scale(s))
    return out


@tile('mint_leaf', 64, 48)
def _(c):
    c.grad([(0, '#5CC95A'), (0.5, '#86E070'), (0.52, '#4DB653'), (1, '#3E9F4B')])
    c.line([(0, 24), (64, 24)], '#D4F7B2', 1.8, smooth=False)
    for i in range(5):
        x = 8 + i * 11
        c.line([(x, 24), (x + 9, 8)], '#BDF09C', 1.1, smooth=False)
        c.line([(x, 24), (x + 9, 40)], '#9CE082', 1.1, smooth=False)


# ---------------------------------------------------------------- 软包装袋

def pouch(w, h, depth, tex, back=None, crimp=0.9, top=None, seed=1, nu=12, nv=11, mat='Ware', lean=0.0, open_top=False, foot=0.25, grp='bag', wr=0.05, mouth=0.55, **fx):
    """枕式包装袋，立着，正面朝 -Y。上下压边扁平，肚子鼓起，压边附近有褶。
    open_top：上口撕开、张着口，mouth 是口张多大；foot：底部留的厚度，立得住。"""
    ph = rng(seed).uniform(0, 6.28, 4)
    top = crimp if top is None else top

    def side(s):
        def fn(u, v):
            z = v * h
            q = 1 - np.abs(2 * u - 1) ** 3.0
            lo = smooth(0, h * 0.30, z - crimp) ** 0.75
            lo = foot + (1 - foot) * lo if foot else lo
            hi = 1.0 if open_top else smooth(0, h * 0.32, h - top - z) ** 0.75
            if open_top:
                hi = mouth + (1 - mouth) * smooth(0, h * 0.5, h - z)
            b = np.clip(q, 0, 1) ** 0.62 * lo * hi
            fold = wr * depth * (np.exp(-np.maximum(z - crimp, 0) / (h * 0.10)) + (0 if open_top else 1) * np.exp(-np.maximum(h - top - z, 0) / (h * 0.10)))
            y = depth / 2 * b + fold * np.sin(u * 34 + ph[0]) * np.clip(q, 0, 1) * (z > crimp * 0.98) * (z < h - (0 if open_top else top) + 1e-6)
            y = y + 0.035 * depth * np.sin(u * 5 + v * 7 + ph[1]) * b
            pull = 1 - 0.05 * np.clip(b, 0, 1) * (depth / w)
            x = (u - 0.5) * w * pull
            # 两侧、上下压边：正反两片缝死，不留缝
            seam = (u < 1e-9) | (u > 1 - 1e-9) | ((v > 1 - 1e-9) & (not open_top)) | ((v < 1e-9) & (not foot))
            return np.stack([x * s, -s * np.where(seam, 0, np.maximum(y, 0.02)), z], -1)
        return fn
    a = grid(nu, nv, side(1), tex, mat, 180, grp=grp, **fx)
    b = grid(nu, nv, side(-1), back or tex, mat, 180, grp=grp, **fx)
    out = [a, b]
    if open_top:
        f0, f1 = side(1), side(-1)
        n = seg(nu)
        u = np.linspace(0, 1, n + 1)
        k, deep = 0.96, []
        for f, s in ((f0, 1), (f1, -1)):
            t = f(u, np.ones_like(u))
            d = t * [k, k * 0.92, 1] - [0, 0, h * 0.34]
            d[:, 1] *= 0.9
            deep.append(d)
            out.append(surf(np.stack([d, t]), np.stack([np.stack([u, np.zeros_like(u)], 1), np.stack([u, np.ones_like(u)], 1)]), 'foil_in', mat, 180, flip=True, grp=grp))
        # 袋里看下去的底，不然能一眼看穿到外皮反面
        a, b = deep[0], deep[1][::-1]
        out.append(surf(np.stack([a, b]), np.zeros((2, len(a), 2)) + [0.5, 0.02], 'foil_in', mat, 60, grp=grp, noao=1))
    if lean:
        for p in out:
            p.rot('x', lean)
    return out


@tile('foil_in', 64, 32)
def _(c):
    c.grad([(0, '#F4F6FA'), (0.5, '#C7CEDD'), (1, '#8E97AF')])
    for i in range(7):
        c.line([(i * 10, 0), (i * 10 + 4, 32)], '#FFFFFF' if i % 2 else '#8993AC', 2, 0.6)


def cup(r, h, tex_out, tex_in='white', n=26, foot=0.52, belly=0.80, th=0.3, handle=True, hr=0.30, hw=1.0, lip=None, hz=(0.80, 0.24)):
    out = bowl(r, h, n, tex_out, tex_in, lip=lip or tex_in, foot=foot, belly=belly, th=th, foot_h=0.32)
    if handle:
        k = hw
        p = spline([(r * 0.93, 0, h * hz[0]), (r + 1.25 * k, 0, h * (hz[0] + 0.05)), (r + 1.95 * k, 0, h * 0.58), (r + 1.35 * k, 0, h * 0.30), (r * 0.80, 0, h * hz[1])], 11)
        out.append(sweep(p, np.stack([np.full(len(p), hr * 0.75), np.full(len(p), hr * 1.25)], 1), 7, tex_out + '_h', 'Ware', 180, None, up=(0, 1, 0), grp='handle'))
    return out


def liquid(r, z, n, tex, mat='Food', **fx):
    """杯碗里的液面：边缘有一圈弯月面。"""
    return lathe([(r, z + 0.10), (r * 0.965, z), (r * 0.5, z), (0, z)], n, tex, mat, 180, uv='top', box=r, **dict(dict(gloss=0.0, rim=0, lw=0.6), **fx))


def napkin(w, tex, seed=1):
    """垫在底下的方纸。"""
    ph = rng(seed).uniform(0, 6, 2)

    def fn(u, v):
        x, y = (u - 0.5) * w, (v - 0.5) * w
        return np.stack([x, y, 0.08 + 0.10 * (np.sin(x * 1.1 + ph[0]) + np.sin(y * 1.3 + ph[1])) * (np.maximum(np.abs(u - 0.5), np.abs(v - 0.5)) * 2) ** 3 + 0.05], -1)
    return gridsheet(6, 6, fn, 0.05, tex, 'Ware', 60, gloss=0, aomin=0.88)
