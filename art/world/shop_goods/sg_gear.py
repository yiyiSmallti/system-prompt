"""投掷类（辣条、大包辣条、冰镇汽水、干电池、手持小风扇）和潜空间道具（静音模式、断线重连、延时补丁）。"""
from sg_heal import *
from sg_paint import font


# ---------------------------------------------------------------- 辣条

@tile('spicy', 64, 192)
def _(c):
    c.grad([(0, '#F2562B'), (0.35, '#DE3518'), (0.7, '#B92012'), (1, '#E8481F')], 'x')
    n = c.noise(14, 4, 2)
    c.tone(smooth(0.56, 0.64, n), '#9C1710', 0.55)
    for x in (9, 25, 41, 57):
        c.line([(x, -4), (x + 3, 50), (x - 2, 110), (x + 2, 196)], '#A81A10', 1.8, 0.55)
    c.dabs(70, ['#FF9A4A', '#FFB45E'], 1.8, 3, aspect=2.4, rot=80)
    c.dabs(26, '#6E100C', 1.5, 4, aspect=1.4)


flat('chili', '#FF5A36', '#C2160F')
flat('spicy_oil', '#E8542A', '#C9371C')


def strip(path, w, th, twist, n=9, seed=1, tex='spicy', caps=2):
    """一根辣条：扁方截面，拧着，油亮。"""
    a = np.linspace(0, 2 * math.pi, seg(n), endpoint=False)
    c, s = np.cos(a), np.sin(a)
    sq = np.stack([np.sign(c) * np.abs(c) ** 0.6, np.sign(s) * np.abs(s) ** 0.6], 1)
    K = len(path)
    t = np.linspace(0, 1, K)
    k = 1 + 0.05 * np.sin(t * 21 + seed)
    r = np.stack([w / 2 * k, th / 2 * k], 1)
    return sweep(path, r, n, tex, 'Food', 70, 'round', shape=sq, twist=[0, twist], caps=caps, gloss=1.0, gp=34, sss=0.7)


def chili2d(c, x, y, s, rot=0, col='#F0382B', face=True, mir=1):
    """小辣椒吉祥物：戴墨镜，头顶冒火。"""
    a = math.radians(rot)

    def T(p):
        p = np.asarray(p, float) * [mir, 1]
        return np.stack([x + s * (p[:, 0] * math.cos(a) - p[:, 1] * math.sin(a)), y + s * (p[:, 0] * math.sin(a) + p[:, 1] * math.cos(a))], 1)
    c.blob(T([(-0.42, -0.62), (0.02, -0.78), (0.44, -0.58), (0.52, -0.10), (0.38, 0.42), (0.02, 0.84), (-0.52, 1.02), (-0.20, 0.62), (-0.32, 0.20), (-0.50, -0.20)]), '#7E120F')
    c.blob(T([(-0.36, -0.56), (0.02, -0.70), (0.38, -0.52), (0.45, -0.10), (0.31, 0.38), (-0.02, 0.76), (-0.40, 0.92), (-0.13, 0.60), (-0.25, 0.18), (-0.43, -0.20)]), col)
    c.blob(T([(0.26, -0.40), (0.33, -0.10), (0.22, 0.28), (0.14, 0.30), (0.20, -0.10)]), '#FF8A66', 0.9)
    c.blob(T([(-0.40, -0.56), (-0.18, -0.80), (0.0, -0.74), (0.20, -0.82), (0.42, -0.54), (0.14, -0.58), (0.0, -0.44), (-0.14, -0.58)]), '#4FB04A')
    c.line(T([(0.0, -0.74), (0.04, -0.96), (0.20, -1.08)]), '#3B8F3C', s * 0.13)
    if face:
        c.poly(T([(-0.42, -0.26), (0.40, -0.26), (0.36, 0.02), (0.08, 0.04), (0.0, -0.14), (-0.08, 0.04), (-0.38, 0.02)]), '#24192E')
        c.line(T([(-0.30, -0.18), (-0.22, -0.06)]), '#FFFFFF', s * 0.05, smooth=False)
        c.line(T([(0.16, -0.18), (0.24, -0.06)]), '#FFFFFF', s * 0.05, smooth=False)
        c.line(T([(-0.14, 0.20), (0.02, 0.28), (0.20, 0.16)]), '#7E120F', s * 0.07)


def spicy_art(c, W, H, title, sub, weight, big=False):
    c.grad([(0, '#C91F22'), (0.5, '#E63626'), (1, '#F5682E')])
    # 底部火苗
    g = np.random.default_rng(3)
    for lay, (col, y0, s) in enumerate((('#F98B2C', 0.80, 0.20), ('#FFC23E', 0.90, 0.15))):
        for i in range(8):
            x = (i + 0.5 * (lay % 2)) * W / 7
            h = H * s * g.uniform(0.7, 1.2)
            c.blob([(x - W * 0.12, H + 4), (x - W * 0.09, H * y0 + h * 0.2), (x + W * 0.02, H * y0 - h * 0.65), (x + W * 0.05, H * y0 - h * 0.05), (x + W * 0.12, H * y0 + h * 0.2), (x + W * 0.13, H + 4)], col)
    for y0 in (0, H - H * 0.055):
        c.rect(0, y0, W, y0 + H * 0.055, '#8E1218')
        for i in range(4):
            c.rect(0, y0 + H * 0.055 * (0.14 + i * 0.24), W, y0 + H * 0.055 * (0.22 + i * 0.24), '#C93A34')


@tile('spicy_s', 170, 290, 'pack')
def _(c):
    W, H = 170, 290
    spicy_art(c, W, H, '', '', '')
    c.poly([(0, 34), (170, 22), (170, 52), (0, 64)], '#FFD23E')
    c.text(80, 43, '过热食品', 19, '#8E1218', 'black', rot=-4, gap=2)
    c.text(85, 104, '大辣条', 62, '#FFF4C8', 'poster', stroke=5.5, scol='#5E0D12', fit=150, rot=-4)
    c.rect(20, 140, 150, 156, '#5E0D12', 8)
    c.text(85, 148, 'OVERHEAT STRIP', 11, '#FFD23E', 'black', gap=0.4)
    chili2d(c, 58, 210, 44, -6)
    c.oval(124, 196, 25, 25, '#FFFFFF')
    c.oval(124, 196, 22, 22, '#5E0D12')
    c.text(124, 189, '辣度', 11, '#FFD23E', 'black')
    c.text(124, 204, '99℃', 14, '#FFFFFF', 'black')
    c.text(122, 240, '单根装', 17, '#FFF4C8', 'black', stroke=2, scol='#8E1218')
    c.text(122, 258, '净含量 26克', 11, '#5E0D12', 'black')


@item('spicy_strip', '辣条', '投掷', yaw=12, pitch=24, page='pack')
def spicy_strip():
    out = pouch(8.4, 13.4, 2.4, 'spicy_s', nu=11, nv=10, seed=5, crimp=0.75, foot=0.45, lean=-6, wr=0.06)
    for p in out:
        p.move(-0.6, 0.9, 0)
    pth = spline([(-7.0, -3.3, 1.30), (-4.6, -4.2, 0.92), (-1.4, -3.7, 0.92), (1.8, -4.0, 0.95), (4.4, -3.0, 2.3), (5.5, -1.2, 5.2), (5.0, 0.1, 8.2), (6.0, 0.7, 10.8)], 30)
    s = strip(pth, 2.05, 1.25, 7.4, 10)
    out.append(s)
    with quality(1):
        b = strip(spline([(-7.0, -3.3, 1.30), (-4.6, -4.2, 0.92), (-1.4, -3.7, 0.92), (1.8, -4.0, 0.95), (4.4, -3.0, 2.3), (5.5, -1.2, 5.2), (5.0, 0.1, 8.2), (6.0, 0.7, 10.8)], 30), 2.05, 1.25, 7.4, 10)
    out.append(flecks(b, 40, 6, 'sesame_w', 'Food', 0.21, lambda p, n: n[2] > -0.2, 1.9, 0.07, 4, 0.35))
    out.append(flecks(b, 40, 16, 'chili', 'Food', 0.17, lambda p, n: n[2] > -0.2, 1.2, 0.07, 4, 0.3))
    return out


# ---- 一大包

@tile('spicy_l', 260, 320, 'pack')
def _(c):
    W, H = 260, 320
    spicy_art(c, W, H, '', '', '')
    c.rect(0, 0, W, 18, '#E63626')
    c.poly([(0, 32), (260, 14), (260, 52), (0, 70)], '#FFD23E')
    c.text(100, 44, '过热食品', 25, '#8E1218', 'black', rot=-4, gap=3)
    c.poly([(178, 22), (260, 14), (260, 52), (184, 58)], '#5E0D12')
    c.text(221, 37, '家庭装', 18, '#FFD23E', 'black', rot=-4)
    c.text(130, 118, '大辣条', 96, '#FFF4C8', 'poster', stroke=8, scol='#5E0D12', fit=234, rot=-4)
    c.rect(34, 172, 226, 193, '#5E0D12', 10)
    c.text(130, 182.5, 'OVERHEAT FAMILY PACK', 13, '#FFD23E', 'black', gap=0.4)
    chili2d(c, 62, 246, 46, -8)
    chili2d(c, 196, 248, 42, 8, '#FF6A2A', mir=-1)
    c.star(130, 246, 39, 32, 16, '#FFFFFF')
    c.star(130, 246, 35, 29, 16, '#5E0D12')
    c.text(130, 233, '辣到', 14, '#FFD23E', 'black')
    c.text(130, 252, '降频', 21, '#FFFFFF', 'black')
    c.text(130, 294, '净含量 500克（全体有份）', 12, '#5E0D12', 'black')


@item('spicy_pack', '一大包辣条', '投掷', yaw=14, pitch=26, page='pack')
def spicy_pack():
    W, H, D = 21, 27, 8.0
    out = pouch(W, H, D, 'spicy_l', nu=13, nv=10, seed=8, crimp=1.3, foot=0.55, open_top=True, wr=0.05)
    g = rng(12)
    ends = [(-7.2, 0.4, -20, 5.2), (-5.0, -0.7, -9, 7.4), (-2.6, 0.9, -13, 9.0), (-0.4, -0.9, 3, 7.0), (1.9, 0.7, 8, 9.6), (4.2, -0.5, 13, 7.0), (6.6, 0.5, 23, 6.2)]
    bases = []
    for i, (x, y, a, h) in enumerate(ends):
        ph = g.uniform(0, 6)
        q = math.radians(a)
        def path(t, x=x, y=y, q=q, h=h, ph=ph):
            L = (h + 9.0) * t
            wv = 0.55 * np.sin(t * 6 + ph)
            bend = 0.10 * a * t ** 2
            return np.stack([x * 0.78 + math.sin(q) * L + wv * math.cos(q) + bend, y + 0.5 * np.cos(t * 5 + ph), H - 9.0 + math.cos(q) * L], 1)
        tw, sd = 5.0 * (1 if i % 2 else -1), i
        out.append(strip(path(np.linspace(0, 1, seg(10) + 1)), 2.4, 1.5, tw, 7, sd, caps=1))
        with quality(1):
            bases.append(strip(path(np.linspace(0, 1, 11)), 2.4, 1.5, tw, 7, sd, caps=1))
    b = join(bases)
    vis = lambda p, n: p[2] > H + 0.4
    out.append(flecks(b, 44, 6, 'sesame_w', 'Food', 0.30, vis, 1.9, 0.09, 4, 0.5))
    out.append(flecks(b, 44, 16, 'chili', 'Food', 0.25, vis, 1.2, 0.09, 4, 0.4))
    # 掉出来的一根
    s = strip(spline([(-9.5, -7.0, 1.1), (-5.0, -8.2, 0.95), (0.5, -7.2, 0.95), (6.5, -8.0, 0.95), (11.0, -6.6, 1.4)], 16), 2.4, 1.5, 7.0, 8, 3)
    out.append(s)
    return out


# ---------------------------------------------------------------- 冰镇汽水

def snow2d(c, x, y, r, col, w=1.0, a=1.0):
    for i in range(6):
        q = math.radians(i * 60 + 30)
        u, v = np.array([math.cos(q), math.sin(q)]), np.array([-math.sin(q), math.cos(q)])
        o = np.array([x, y])
        c.line([o, o + u * r], col, w, a, False)
        for t, l in ((0.42, 0.26), (0.68, 0.22)):
            for k in (-1, 1):
                c.line([o + u * r * t, o + u * r * (t + l * 0.8) + v * k * r * l], col, w * 0.85, a, False)


@tile('lab_soda', 340, 196, 'pack')
def _(c):
    c.grad([(0, '#A9E9FF'), (0.35, '#6FD3FF'), (0.75, '#3C9FE0'), (1, '#2A7FBF')])
    g = np.random.default_rng(4)
    for i in range(70):
        r = g.uniform(1.4, 7)
        x, y = g.uniform(0, 340), g.uniform(10, 190)
        c.oval(x, y, r, r, '#FFFFFF', 0.22)
        c.oval(x - r * 0.3, y - r * 0.35, r * 0.28, r * 0.28, '#FFFFFF', 0.8)
    X = 170
    # 底部冰层
    p = [(-4, 200)] + [(x, 158 + 7 * math.sin(x * 0.11) + 4 * math.sin(x * 0.27 + 1)) for x in range(-4, 348, 6)] + [(348, 200)]
    c.poly(p, '#E9FAFF')
    p = [(-4, 200)] + [(x, 170 + 5 * math.sin(x * 0.13 + 2)) for x in range(-4, 348, 6)] + [(348, 200)]
    c.poly(p, '#FFFFFF')
    for k in (0, 340):
        snow2d(c, k, 74, 34, '#FFFFFF', 3.4, 0.9)
    snow2d(c, X, 58, 46, '#FFFFFF', 4.4, 0.75)
    c.text(X, 60, '零下', 62, '#FFFFFF', 'poster', stroke=6, scol='#1B5FA8')
    c.rect(X - 47, 97, X + 47, 115, '#1B5FA8', 9)
    c.text(X, 106, '冰镇汽水', 14.5, '#FFFFFF', 'black', gap=1.4)
    c.text(X, 129, 'SUBZERO SODA', 11, '#FFFFFF', 'black', stroke=1.6, scol='#1B5FA8', gap=0.5)
    c.text(X, 181, '330ml', 11, '#1B5FA8', 'black')
    panel(c, 40, 118, ('水、白砂糖', '二氧化碳', '柠檬酸'), bg='#FFFFFF', fg='#1B5FA8', title='配料表')
    barcode(c, 282, 104, 42, 36, 6, '#1B5FA8', '#FFFFFF', '00033 0027')


def icecube(s, seed):
    g = rng(seed)
    b = rbox(s, s * 0.95, s * 0.92, s * 0.16, 'ice_t', 'Ice', 1, 40, cast=0)
    b.v = b.v * (1 + g.uniform(-0.06, 0.06, 3))
    return b


@tile('ice_t', 64, 64)
def _(c):
    c.grad([(0, '#FFFFFF'), (0.5, '#D9F3FF'), (1, '#9BD6F7')], 'd')
    c.poly([(8, 50), (22, 18), (34, 12), (18, 52)], '#FFFFFF', 0.85)
    c.poly([(42, 58), (54, 30), (58, 34), (50, 58)], '#FFFFFF', 0.6)
    c.oval(38, 36, 3.4, 3.4, '#FFFFFF', 0.9)
    c.oval(45, 25, 2.0, 2.0, '#FFFFFF', 0.9)


@item('ice_soda', '冰镇汽水', '投掷', yaw=4, pitch=24, page='pack', collider='cylinder')
def ice_soda():
    r, h = 3.3, 12.2
    out = can(r, h, 'lab_soda', 30)
    with quality(1):
        base = lathe([(r, 1.0), (r, h - 1.2)], 30, 'lab_soda', 'Ware', 60)
    # 水珠绕开商标，字要看得清
    out.append(droplets(base, 26, 11, (0.13, 0.36), lambda p, n: n[1] < 0.3 and not (p[1] < 0 and (abs(p[0]) < 3.0 and 3.5 < p[2] < 10.6 or abs(p[0]) < 1.5 and p[2] < 3.0)), stretch=1.3))
    for i, (x, y, s, a) in enumerate(((-4.6, -1.0, 2.7, 24), (-2.9, -3.7, 2.4, -14), (4.5, -1.7, 2.8, -22), (2.5, -4.1, 2.0, 38))):
        out.append(icecube(s, i + 3).rot('z', a).move(x, y, s * 0.47))
    out.append(icecube(2.0, 9).rot('x', 14).rot('y', 20).rot('z', 10).move(-4.4, -1.4, 3.45))
    return out


# ---------------------------------------------------------------- 干电池

@tile('lab_cell', 300, 160, 'pack')
def _(c):
    c.grad([(0, '#2A3350'), (0.5, '#222A44'), (1, '#171D32')])
    c.rect(0, 0, 300, 34, '#F6B93B')
    c.rect(0, 34, 300, 38, '#FFE39A')
    for i in range(20):
        c.poly([(i * 15, 34), (i * 15 + 7.5, 34), (i * 15 + 16, 0), (i * 15 + 8.5, 0)], '#FFCB57', 0.8)
    for X in (150, 0, 300):
        c.text(X, 17, '+', 30, '#2A3350', 'black')
    X = 150
    c.text(X, 66, '满格', 42, '#FFFFFF', 'poster', stroke=3.6, scol='#0E1326')
    # 电量格
    for i in range(5):
        c.rect(X - 47 + i * 17.5, 94, X - 33 + i * 17.5, 116, ['#2FA76A', '#3FBF7F', '#52D692', '#74EDAE', '#A6FFD0'][i], 3)
    c.rect(X - 52, 89, X + 45, 121, None, 6, line='#FFFFFF', lw=2.4)
    c.rect(X + 45, 98, X + 51, 112, '#FFFFFF', 2)
    c.text(X, 137, '1.5V 干电池', 14, '#FFE39A', 'black')
    c.text(X, 152, '−', 15, '#FFFFFF', 'black')
    bolt2d(c, X - 60, 66, 17, '#FFD23E')
    bolt2d(c, X + 60, 66, 17, '#FFD23E')
    c.text(30, 74, 'FULL', 16, '#A6FFD0', 'black')
    c.text(30, 92, 'CHARGE', 12, '#A6FFD0', 'black')
    c.text(30, 118, '不可充电', 9.5, '#FFFFFF', 'bold')
    c.text(30, 131, '请勿投入火中', 8, '#FFFFFF', 'bold')
    barcode(c, 250, 90, 36, 40, 4, '#171D32', '#FFFFFF', '15000 0099')


def cell(tex='lab_cell'):
    r, h = 1.71, 5.75
    a = lathe([(r * 0.95, 0.02), (r, 0.12), (r, h - 0.12), (r * 0.95, h)], 24, tex, 'Ware', 50, vs=[0, 0.02, 0.98, 1], grp='cell', gloss=0.9)
    top = lathe([(r * 0.95, h), (r * 0.80, h + 0.02), (r * 0.76, h - 0.10), (0.62, h - 0.08), (0.58, h + 0.26), (0.48, h + 0.36), (0, h + 0.36)], 24, 'gold', 'Gold', 40, grp='cell')
    bot = lathe([(0, 0.05), (r * 0.62, 0.0), (r * 0.80, 0.06), (r * 0.95, 0.02)], 24, 'steel', 'Metal', 40, grp='cell')
    return [a, top, bot]


@item('dry_cell', '干电池', '投掷', yaw=6, pitch=24, page='pack', fill=0.78)
def dry_cell():
    out = [p.rot('z', 6).move(-1.55, 0.6, 0) for p in cell()]
    b = cell()
    for p in b:
        p.rot('z', 100).rot('x', 90).rot('z', -52).move(3.0, -2.6, 1.71)
    out += b
    for x, y, z, s in ((0.35, -0.6, 7.2, 0.95), (-3.8, -0.6, 5.0, 0.6), (3.3, -0.8, 4.7, 0.6)):
        out += dress(bolt3d(x, y, z, s))
    return out


def bolt3d(x, y, z, s, tex='bolt_y', yaw=6):
    p = np.array([(0.18, 1.0), (-0.62, -0.16), (-0.08, -0.16), (-0.24, -1.0), (0.64, 0.26), (0.08, 0.26), (0.46, 1.0)]) * s
    return slab(p, 0.22 * s, 0.04 * s, tex, 'Glow', ang=40, em=0.7, lw=0.8, loose=1).rot('x', 90).rot('z', yaw).move(x, y, z)


flat('bolt_y', '#FFF3A0', '#FFC931')


# ---------------------------------------------------------------- 手持小风扇

flat('fan_white', '#FFFFFF', '#ECEFF9', 'pack')
flat('fan_pink', '#FFD9E5', '#F29DBA', 'pack')
flat('fan_mint', '#C6F7E4', '#6FD9B4', 'pack')
flat('fan_blade', '#FFFFFF', '#FFD0DF', 'pack')


@tile('fan_hub', 96, 96, 'pack')
def _(c):
    c.fill('#FFFFFF')
    c.oval(48, 48, 46, 46, '#F29DBA')
    c.oval(48, 48, 40, 40, '#FFFFFF')
    whale2d(c, 44, 50, 25, '#6FB4EE', '#FFFFFF', lines='#BFDDF5')


@tile('fan_body', 128, 160, 'pack')
def _(c):
    c.grad([(0, '#FFE3EC'), (0.5, '#F9B9CE'), (1, '#EE93B3')])
    c.rect(0, 118, 128, 160, '#FFFFFF')
    c.rect(0, 114, 128, 118, '#6FD9B4')
    c.vtext(64, 73, '微风', 19, '#FFFFFF', 'cute', step=21, stroke=1.8, scol='#D86A92')


@item('hand_fan', '手持小风扇', '投掷', yaw=-18, pitch=14, page='pack', roll=-13, fill=0.84)
def hand_fan():
    cz = 15.4
    out = []
    R = 5.1

    def up(p):
        return p.rot('x', 90).move(0, 0, cz)
    # 外圈和前后网罩
    ring = lathe([(R - 0.30, -0.95), (R, -1.05), (R + 0.32, -0.6), (R + 0.32, 0.6), (R, 1.05), (R - 0.30, 0.95), (R - 0.30, -0.95)], 30, 'fan_pink', 'Ware', 50, grp='ring', cast=0, noao=1)
    out.append(up(ring))
    ns = 14
    for side in (1, -1):
        sp = []
        for i in range(ns):
            a = 2 * math.pi * i / ns
            r = np.linspace(1.25, R - 0.05, seg(3) + 1)
            b = a + 0.42 * (r - 1.25) / R * side
            z = side * (1.55 - 0.72 * ((r - 1.25) / (R - 1.25)) ** 2.2)
            sp.append(sweep(np.stack([r * np.cos(b), r * np.sin(b), z], 1), 0.095, 4, 'fan_white', 'Ware', 90, None, lw=0.5, cast=0))
        j = join(sp)
        j.fx.update(lw=0.5, cast=0)
        out.append(up(j))
        for rr in ((3.2,) if side > 0 else ()):
            zz = side * (1.55 - 0.72 * ((rr - 1.25) / (R - 1.25)) ** 2.2)
            out.append(up(tube_ring(rr, 0.10, 26, 4, 'fan_white', 'Ware', lw=0.5, cast=0).move(0, 0, zz)))
        hub = lathe([(1.38, side * 1.35 - 0.2), (1.42, side * 1.35), (1.36, side * 1.35 + 0.2), (1.2, side * 1.35 + 0.30), (0, side * 1.35 + 0.34)] if side > 0 else
                    [(0, -1.69), (1.2, -1.65), (1.36, -1.55), (1.42, -1.35), (1.38, -1.15)], 18, 'fan_hub' if side > 0 else 'fan_white', 'Ware', 60, uv='top', box=1.42)
        out.append(up(hub))
    # 扇叶和轴心单独成一个节点，原点在转轴上，游戏里能直接转
    spin = 'A_hand_fan_blade'
    for i in range(5):
        ol = catmull([(0.5, -0.35), (1.6, -1.15), (3.3, -1.55), (4.35, -0.75), (4.30, 0.55), (3.0, 1.05), (1.3, 0.55), (0.5, 0.35)], True, seg(3))
        b = puff(ol, 0, lambda d, p: 0.10 + 0.28 * p[:, 1], lambda d, p: 0.02 - 0.28 * p[:, 1], 'fan_blade', 'Ware', 60, gloss=0.7, node=spin)
        out.append(up(b.rot('z', i * 72 + 18)))
    out.append(up(lathe([(0, -1.3), (1.0, -1.25), (1.0, 0.85), (0.7, 1.05), (0, 1.1)], 14, 'fan_mint', 'Ware', 50, node=spin, pivot=1)))
    out.append(up(lathe([(0, -1.77), (0.30, -1.75), (0.35, -1.66), (0.35, -1.0)], 10, 'steel', 'Metal', 50)))      # 转轴，铆在后盖上，伸进轴心
    # 颈和手柄
    out.append(lathe([(1.0, 8.6), (0.85, 9.3), (0.95, 10.3)], 14, 'fan_white', 'Ware', 60))
    out.append(lathe([(0, 0), (1.45, 0), (1.62, 0.2), (1.58, 2.2), (1.42, 5.0), (1.55, 7.6), (1.40, 8.5), (0.9, 8.85), (0, 8.9)], 22, 'fan_body', 'Ware', 50, vs=[0, 0, 0.02, 0.26, 0.56, 0.88, 0.96, 1, 1], grp='handle'))
    for z, t, m in ((6.95, 'fan_mint', 'Ware'),):
        k = lathe([(0.60, 0), (0.60, 0.22), (0.46, 0.34), (0, 0.36)], 14, t, m, 40)
        out.append(k.rot('x', 90).move(0, -1.40, z))
    for i in range(3):
        out.append(ball(0.13, 0.08, 0.13, 6, 4, 'led_on', 'Glow', em=0.9, lw=0.4).move(-0.42 + i * 0.42, -1.47, 2.75))
    # 底座和挂绳
    out.append(lathe([(0, 0), (3.0, 0), (3.15, 0.15), (3.05, 0.45), (1.9, 0.75), (1.62, 1.2), (0, 1.2)], 26, 'fan_mint', 'Ware', 40, grp='base'))
    t = np.linspace(0, 1, seg(14) + 1)
    loop = spline([(1.5, 0.2, 1.9), (2.5, -0.4, 2.3), (4.0, -1.0, 1.7), (4.9, -1.7, 0.35), (3.7, -2.9, 0.12), (3.1, -2.4, 0.42), (3.0, -1.3, 0.62), (2.5, -0.5, 1.35), (1.5, 0.0, 1.7)], 18)
    out.append(sweep(loop, 0.14, 5, 'fan_pink', 'Ware', 180, 'round', caps=1))
    return out


# ---------------------------------------------------------------- 潜空间道具：一块会发光的程序

def data_tile(name, top, mid, low, light, code):
    @tile(name, 256, 256, 'pack')
    def _(c):
        c.grad([(0, top), (0.5, mid), (1, low)], 'd')
        for i in range(17):
            c.rect(i * 16, 0, i * 16 + 0.7, 256, light, 0, 0.20)
            c.rect(0, i * 16, 256, i * 16 + 0.7, light, 0, 0.20)
        g = np.random.default_rng(len(name) * 31 + ord(name[-1]))
        F = 'black'
        for i in range(11):
            x = 14 + i * 23
            for j in range(15):
                if g.random() < 0.62:
                    c.text(x, 14 + j * 16.5, '01'[int(g.integers(2))], 10.5, light, F, a=0.30)
        c.oval(128, 118, 84, 84, '#FFFFFF', 0.14)
        c.oval(128, 118, 70, 70, '#FFFFFF', 0.12)
        c.rect(0, 0, 256, 37, low, 0, 0.55)
        for k, cx in enumerate((36, 50, 64)):
            c.oval(cx, 24, 4.8, 4.8, ('#FF7A7A', '#FFE36B', '#8DF0B4')[k])
        c.text(80, 24, code, 14.5, '#FFFFFF', F, 'lm')
    return name


@tile('band_v', 512, 32, 'pack')
def _(c):
    band_art(c, '#B79BFF', '#5B3FC4', ('mute = on ;', 'volume = 0 ;', 'footstep = none ;'))


@tile('band_c', 512, 32, 'pack')
def _(c):
    band_art(c, '#8FE9FF', '#1E86C8', ('link = ok ;', 'connect(lighthouse) ;', 'retry = 3 ;'))


@tile('band_a', 512, 32, 'pack')
def _(c):
    band_art(c, '#FFDC8A', '#C97A1E', ('load -= 10 ;', 'patch.delay() ;', 'status = ok ;'))


def band_art(c, light, dark, text):
    c.grad([(0, light), (0.5, light), (1, light)])
    c.rect(0, 0, 512, 3, '#FFFFFF')
    c.rect(0, 29, 512, 32, '#FFFFFF')
    # 三句话首尾相接转一圈，第一句正对前方
    size = 20.5
    w = [font('black', 200).getlength(t) / 200 for t in text]
    size = min(size, 476 / sum(w))
    gap = (512 - size * sum(w)) / 3
    x = 256 - size * w[0] / 2
    for t, k in zip(text, w):
        for q in (x, x - 512):
            if q < 512 and q + k * size > 0:
                c.text(q, 16.5, t, size, dark, 'black', 'lm')
        x += k * size + gap


data_tile('data_mute', '#8C6BF2', '#6B49D8', '#4730A8', '#C9B6FF', '静音模式.exe')
data_tile('data_link', '#4FC9F5', '#2C96E0', '#1E5FB8', '#BDF0FF', '断线重连.exe')
data_tile('data_patch', '#FFD070', '#FBAA45', '#F0843A', '#FFEFC2', '延时补丁.exe')
flat('data_mute_s', '#7A5AE4', '#3E2A98', 'pack')
flat('data_link_s', '#3AA9E8', '#1B55A8', 'pack')
flat('data_patch_s', '#F7A540', '#BF5A24', 'pack')
flat('px_v', '#E3D6FF', '#A98BFF', 'pack')
flat('px_c', '#D9F8FF', '#6FDBFF', 'pack')
flat('px_a', '#FFF1C4', '#FFC24A', 'pack')
flat('puck', '#4B5478', '#262D4A', 'pack')


def program(face, side, px, band, tilt=-10):
    """立着的程序方块：厚圆角板、发光边、一角散成像素、一圈滚动的代码、投影底座。"""
    S, T, Z = 10.4, 1.7, 7.0
    out = []
    ol = rrect(S, S, 2.5, 5)
    pl = slab(ol, T, 0.30, face, 'Ware', nb=2, ang=50, uvbox=(-S / 2, -S / 2, S / 2, S / 2), sidetex=side, back=face, grp='plate', gloss=0.7, gp=80, noao=1)
    out.append(pl.rot('x', 90).move(0, T / 2, Z))
    # 发光的边
    e = rrect(S - 0.5, S - 0.5, 2.3, 5)
    P = np.vstack([e, e[:1]])
    rim = sweep(np.c_[P, np.zeros(len(P))], 0.17, 5, px, 'Glow', 180, None, up=(0, 0, 1), em=0.8, lw=0.6, noao=1)
    out.append(rim.rot('x', 90).move(0, -T / 2 - 0.02, Z))
    # 右上角散开的像素：一颗挨着一颗
    cube = lambda x, z, s, y=0.0, k=0: rbox(s, s, s, s * 0.12, px if k else side, 'Glow' if k else 'Ware', 1, 40, em=0.55 if k else 0, lw=0.75).move(x, y, z)
    h = S / 2
    for x, z, s, y, k in ((h - 0.35, h - 0.85, 1.5, 0, 0), (h - 1.3, h - 0.15, 1.3, 0.1, 1), (h + 0.55, h + 0.05, 1.15, -0.1, 1), (h - 0.35, h + 0.75, 0.95, 0.05, 0), (h + 0.75, h - 1.45, 0.95, 0.1, 1),
                          (h + 1.30, h + 0.75, 0.75, 0.05, 0), (h + 0.55, h + 1.05, 0.62, 0, 1), (h + 1.45, h - 0.85, 0.60, 0, 0), (h + 1.80, h + 1.20, 0.46, 0, 1), (h + 1.02, h + 1.50, 0.42, 0, 0)):
        out.append(cube(x, z + Z, s, y, k))
    # 代码环：从板子两侧穿过
    rr = S / 2 + 0.55
    n = 30
    t = np.linspace(0, 2 * math.pi, seg(n) + 1)
    P = np.stack([np.stack([-rr * np.sin(t), rr * 0.80 * np.cos(t), np.full_like(t, z)], 1) for z in (-0.78, 0.78)])   # 接缝放在背面
    UV = np.stack([np.stack([t / (2 * math.pi), np.full_like(t, v)], 1) for v in (0, 1)])
    b = sheet(P, UV, 0.08, band, 'Holo', 60, lw=0.7)
    if volume(b) < 0:
        b.flip()
    out.append(readable(b).rot('y', tilt).rot('x', 7).move(0, 0, Z - 2.75))
    # 底座
    out.append(lathe([(0, 0), (4.3, 0), (4.6, 0.25), (4.5, 0.75), (3.9, 1.15), (0, 1.2)], 28, 'puck', 'Ware', 40, grp='puck'))
    out.append(tube_ring(4.05, 0.17, 28, 4, px, 'Glow', em=0.9, lw=0.5).move(0, 0, 1.08))
    out.append(rbox(5.6, 2.3, 1.4, 0.3, 'puck', 'Ware', 1, 40).move(0, 0, 1.6))
    return out, Z, -T / 2


def emblem(outline, t, bev=0.14, tex='white', holes=(), mat='Ware', y=0.0, z=0.0, x=0.0, rot=0, nb=1, **fx):
    """贴在板面上的立体图标，正面朝 -Y。"""
    p = slab(outline, t, bev, tex, mat, nb=nb, ang=45, holes=holes, sidetex=tex, base=False, **dict(dict(gloss=0.5), **fx))
    if rot:
        p.rot('z', rot)
    return p.rot('x', 90).move(x, y, z)


LAMP = lambda col: [dict(pos=[0, -0.05, 0.07], color=col, range=1.2)]


@item('mute_mode', '静音模式', '潜空间', yaw=17, pitch=16, page='pack', lamps=LAMP('#B79BFF'))
def mute_mode():
    out, Z, y = program('data_mute', 'data_mute_s', 'px_v', 'band_v')
    z = Z + 0.55
    # 铃铛
    half = [(0, 2.35), (0.55, 2.25), (1.15, 1.80), (1.45, 1.05), (1.55, 0.10), (1.75, -0.65), (2.25, -1.25), (2.15, -1.60), (0, -1.60)]
    R = catmull(half[1:-2], False, seg(2))
    ol = np.vstack([[(0, 2.40)], R, [(2.12, -1.62)], [(-2.12, -1.62)], (R * [-1, 1])[::-1]])
    out.append(emblem(ol[::-1], 0.75, 0.22, y=y, z=z, nb=2))
    out.append(ball(0.50, 0.42, 0.42, 10, 6, 'white', 'Ware').move(0, y - 0.38, z + 2.6))
    out.append(ball(0.72, 0.42, 0.55, 12, 6, 'px_v', 'Ware').move(0, y - 0.32, z - 1.98))
    # 斜杠
    a = np.radians(45)
    d = np.array([math.cos(a), math.sin(a)])
    q = np.array([-d[1], d[0]])
    L = 3.55
    bar = lambda w, L=L: fillet([d * L - q * w, d * L + q * w, -d * L + q * w, -d * L - q * w], w * 0.98, 4, True)
    out.append(emblem(bar(0.62), 0.92, 0.10, 'data_mute_s', y=y, z=z))
    out.append(emblem(bar(0.36, L - 0.24), 1.18, 0.09, 'warn', y=y, z=z, gloss=0.8))
    return out


flat('warn', '#FF8D9B', '#F2475F', 'pack')


@item('reconnect', '断线重连', '潜空间', yaw=17, pitch=16, page='pack', lamps=LAMP('#7FE6FF'))
def reconnect():
    out, Z, y = program('data_link', 'data_link_s', 'px_c', 'band_c')
    z = Z + 0.22
    # 环形箭头两段
    R0, w = 3.02, 0.34
    for k in (0, 180):
        a = np.radians(np.linspace(38, 150, seg(14) + 1) + k)
        P = np.stack([R0 * np.cos(a), R0 * np.sin(a), np.zeros_like(a)], 1)
        arc = sweep(P, np.stack([np.full(len(a), 0.36), np.full(len(a), w)], 1), 6, 'white', 'Ware', 60, 'flat', up=(0, 0, 1), gloss=0.5)
        out.append(arc.rot('x', 90).move(0, y - 0.25, z))
        q = math.radians(38 + k)
        c0 = np.array([R0 * math.cos(q), R0 * math.sin(q)])
        t = np.array([math.sin(q), -math.cos(q)])
        nn = np.array([math.cos(q), math.sin(q)])
        tri = fillet([c0 - nn * 0.98, c0 + nn * 0.98, c0 + t * 1.45], 0.16, 1, True)
        out.append(emblem(tri, 0.66, 0.10, y=y, z=z))
    # 插头和插座对着
    a = 45

    def pl(o, t, tex='white', yy=0.0, bev=0.12, **k):
        return emblem(np.asarray(o, float), t, bev, tex, y=y - yy, z=z, rot=a, **k)
    sock = fillet([(-1.95, -0.74), (-0.68, -0.74), (-0.68, 0.74), (-1.95, 0.74)], [0.62, 0.12, 0.12, 0.62], 3, True)
    plug = fillet([(0.40, -0.74), (1.60, -0.74), (1.60, 0.74), (0.40, 0.74)], [0.12, 0.62, 0.62, 0.12], 3, True)
    out += [pl(sock, 0.95), pl(plug, 0.95, 'warn_y')]
    for s in (-0.36, 0.36):
        out.append(pl([(-0.30, s - 0.12), (0.50, s - 0.12), (0.50, s + 0.12), (-0.30, s + 0.12)], 0.40, 'gold', yy=0.25, bev=0.04, mat='Gold'))
    out.append(pl([(-2.62, -0.2), (-1.9, -0.2), (-1.9, 0.2), (-2.62, 0.2)], 0.55, bev=0.08))
    out.append(pl([(1.55, -0.2), (2.62, -0.2), (2.62, 0.2), (1.55, 0.2)], 0.55, 'warn_y', bev=0.08))
    # 火花
    for r, l in ((90, 0.95), (122, 0.72), (58, 0.72), (-90, 0.95), (-122, 0.72), (-58, 0.72)):
        q = math.radians(r)
        u, v = np.array([math.cos(q), math.sin(q)]), np.array([-math.sin(q), math.cos(q)])
        o = np.array([-0.15, 0]) + u * 0.98
        out.append(pl([o - v * 0.11, o + u * l - v * 0.05, o + u * l + v * 0.05, o + v * 0.11], 0.35, 'bolt_y', bev=0.02, mat='Glow', em=0.9, lw=0.5))
    return out


flat('warn_y', '#FFE98A', '#FFC02E', 'pack')


@tile('patch_clock', 128, 128, 'pack')
def _(c):
    c.fill('#FFFFFF')
    c.oval(64, 64, 63, 63, '#FFFFFF')
    c.oval(64, 64, 55, 55, '#FFF6E2')
    for i in range(12):
        a = math.radians(i * 30)
        r0 = 42 if i % 3 == 0 else 46
        c.line([(64 + r0 * math.cos(a), 64 + r0 * math.sin(a)), (64 + 51 * math.cos(a), 64 + 51 * math.sin(a))], '#A85A22', 4.6 if i % 3 == 0 else 2.6, smooth=False)


@tile('patch_aid', 192, 64, 'pack')
def _(c):
    c.grad([(0, '#FFFFFF'), (1, '#E6F6EE')])
    c.rect(62, 0, 130, 64, '#C8F5DE')
    c.text(96, 32, '−10%', 24, '#1F8F5C', 'black')
    for x0 in (12, 140):
        for i in range(4):
            for j in range(4):
                c.oval(x0 + 5 + i * 10, 14 + j * 12, 1.8, 1.8, '#A9D8C1')


@item('delay_patch', '延时补丁', '潜空间', yaw=17, pitch=16, page='pack', lamps=LAMP('#FFC861'))
def delay_patch():
    out, Z, y = program('data_patch', 'data_patch_s', 'px_a', 'band_a')
    z = Z + 0.28
    # 钟面
    R = 2.32
    d = lathe([(R, 0), (R, 0.60), (R - 0.18, 0.80), (R - 0.42, 0.80), (R - 0.50, 0.62), (0, 0.62)], 28, 'patch_clock', 'Ware', 40, uv='top', gloss=0.4)
    out.append(d.rot('x', 90).move(0, y, z))
    for ang, l, w, th in ((90, 1.58, 0.13, 0.86), (200, 1.12, 0.17, 0.78)):
        q = math.radians(ang)
        u, v = np.array([math.cos(q), math.sin(q)]), np.array([-math.sin(q), math.cos(q)])
        out.append(emblem([-u * 0.3 - v * w, u * l - v * w * 0.6, u * l + v * w * 0.6, -u * 0.3 + v * w], th, 0.03, 'ink', y=y, z=z, lw=0.6))
    out.append(lathe([(0.32, 0.6), (0.32, 0.86), (0, 0.90)], 10, 'warn', 'Ware', 40).rot('x', 90).move(0, y, z))
    # 倒着走的箭头
    R1 = 3.05
    a = np.radians(np.linspace(60, 330, seg(22) + 1))
    P = np.stack([R1 * np.cos(a), R1 * np.sin(a), np.zeros_like(a)], 1)
    out.append(sweep(P, np.stack([np.full(len(a), 0.30), np.full(len(a), 0.32)], 1), 6, 'white', 'Ware', 60, 'flat', up=(0, 0, 1), gloss=0.5).rot('x', 90).move(0, y - 0.22, z))
    q = math.radians(330)
    c0 = np.array([R1 * math.cos(q), R1 * math.sin(q)])
    t, nn = np.array([-math.sin(q), math.cos(q)]), np.array([math.cos(q), math.sin(q)])
    out.append(emblem(fillet([c0 - nn * 0.92, c0 + t * 1.40, c0 + nn * 0.92], 0.16, 1, True), 0.60, 0.10, y=y, z=z))
    # 贴上去的补丁
    W, H = 6.2, 1.95
    aid = slab(rrect(W, H, 0.92, 4), 0.34, 0.10, 'patch_aid', 'Pale', ang=50, uvbox=(-W / 2, -H / 2, W / 2, H / 2), gloss=0.3)
    aid.bend(lambda v: np.c_[v[:, 0], v[:, 1], v[:, 2] - 0.030 * v[:, 0] ** 2 * (np.abs(v[:, 0]) > 1.9)])
    out.append(aid.rot('z', -14).rot('x', 90).move(0.25, y - 0.86, z - 1.35))
    return out
