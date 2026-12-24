"""插件：挂在手机上的小饰物，本体三四厘米，连挂绳不超过六厘米。原点在底面中心，正面朝 -Y。"""
from .mesh import *
from .paint import *

TEX = 'plug.png'
SIZE = (1024, 1024)
PL, MT, GN, GL, HO, CD = 'M_Plug_Body', 'M_Plug_Metal', 'M_Plug_Gloss', 'M_Plug_Glow', 'M_Plug_Clear', 'M_Plug_Cord'
MATS = {
    PL: dict(kind='opaque', color='#FFFFFF', shade='#A9A0D6', tex=TEX, night=0),
    MT: dict(kind='opaque', color='#FFFFFF', shade='#A6A2DA', tex=TEX, night=0),
    GN: dict(kind='opaque', color='#FFFFFF', shade='#A8B2EA', tex=TEX, night=0.2),
    GL: dict(kind='lamp', color='#FFFFFF', shade='#C8D6FF', tex=TEX, night=1.6),
    HO: dict(kind='glass', color='#FFFFFF', shade='#B4C6F2', tex=TEX, night=0.2, alpha=0.36),
    CD: dict(kind='opaque', color='#FFFFFF', shade='#9C94CC', tex=TEX, night=0),
}
LOOK = {PL: dict(gloss=0.30), MT: dict(gloss=0.9, sharp=0.95), GN: dict(gloss=0.95, sharp=0.95, rim=0.6), GL: dict(line=0.0), HO: dict(line=0.5, gloss=0.9), CD: dict(gloss=0.0, rim=0.2)}
LAYOUT = {
    'ram_f': (330, 122), 'ram_pcb': (330, 60), 'rgb': (330, 20), 'paper': (130, 460), 'rod': (120, 40), 'dial': (220, 220), 'glassy': (60, 160),
    'pad': (200, 200), 'padback': (90, 90), 'film': (100, 100), 'gpu_f': (330, 180), 'gpu_b': (330, 180), 'fan': (100, 100), 'fingers': (200, 30),
    'rocket': (260, 200), 'flame': (100, 160), 'batt': (260, 170), 'leaf': (90, 120), 'globe': (360, 180), 'brick': (130, 60), 'badge': (250, 250), 'badge_b': (150, 150),
}


def paint_atlas(A):
    r = np.random.RandomState(8)
    # ---- 内存条散热甲 ----
    w, h = 330, 122
    c = Cv(w, h, '#3B4458')
    c.grad('#7B8AA8', 0.85, 0.0, 'v')
    c.grad('#262C3C', 0.0, 0.7, 'v')
    c.poly([(0, 0), (96, 0), (62, h), (0, h)], '#3FBF7F')
    c.wash('#8CF3BE', lambda m: m.poly([(0, 0), (40, 0), (6, h), (0, h)]), 1, 0.55)
    c.poly([(104, 0), (114, 0), (80, h), (70, h)], '#B4F5CF')
    for i in range(6):
        c.line([(252 + i * 13, 14), (236 + i * 13, h - 14)], '#232836', 5)
        c.line([(255 + i * 13, 14), (239 + i * 13, h - 14)], '#8A99B8', 1.4)
    c.text(40, 44, '16G', 34, '#FFFFFF', 'bold')
    c.text(33, 78, '内存', 22, '#E9FFF4', 'bold')
    c.text(170, 44, 'QIANCHUAN', 21, '#F2F6FF', 'bold')
    c.text(162, 74, 'DDR 03:00', 17, '#8CF3BE', 'monob')
    c.rect(2, 2, w - 2, h - 2, None, 6, '#A9B7D4', 2)
    A.put('ram_f', c)
    c = Cv(330, 60, '#1E7A56')
    c.grad('#3FBF7F', 0.4, 0.0, 'v')
    for i in range(22):
        x, y = r.uniform(0, 330), r.uniform(4, 26)
        c.line([(x, y), (x + r.uniform(12, 50), y)], '#5FD99B', 1.4)
    for i in range(33):
        if i not in (17,):
            c.rect(i * 10 + 1.5, 32, i * 10 + 8, 60, '#F2C65A', 1)
            c.rect(i * 10 + 2.5, 32, i * 10 + 4.5, 60, '#FFF3BE', 1)
    A.put('ram_pcb', c)
    c = Cv(330, 20, '#FFFFFF')
    xs = np.linspace(0, 1, c.im.width)
    p = [0, 0.22, 0.42, 0.62, 0.82, 1]
    cs = np.array([rgb(q) for q in ('#FF8FC0', '#C79BFF', '#7FC4FF', '#6BFFC8', '#FFE58A', '#FFA98A')], np.float32)
    c.put(np.repeat(np.stack([np.interp(xs, p, cs[:, i]) for i in range(3)], 1)[None], c.im.height, 0))
    A.put('rgb', c)
    # ---- 长卷 ----
    c = Cv(130, 460, '#FBF6FF')
    c.grad('#FFFFFF', 0.8, 0.0, 'v')
    c.rect(0, 0, 9, 460, '#B596FF')
    c.rect(121, 0, 130, 460, '#B596FF')
    c.rect(12, 0, 14, 460, '#D9C8FF')
    c.rect(116, 0, 118, 460, '#D9C8FF')
    c.text(65, 34, '长上下文', 23, '#6A45CC', 'bold')
    c.text(65, 62, '1 0 0 K', 20, '#8E6CF0', 'monob')
    y = 86
    while y < 440:
        ln = r.uniform(0.55, 1.0)
        c.rect(24, y, 24 + 82 * ln, y + 5, '#A79BC8' if r.rand() < 0.8 else '#FF9AC8', 2)
        y += 12
    c.rect(24, 250, 106, 268, '#E6D9FF', 3)
    c.text(65, 258, '还记得第一句吗', 11, '#6A45CC', 'bold')
    A.put('paper', c)
    c = Cv(120, 40, '#8E6CF0')
    c.grad('#CDB8FF', 0.9, 0.0, 'v')
    c.grad('#5A38B8', 0.0, 0.8, 'v')
    A.put('rod', c)
    # ---- 温控表盘 ----
    n = 220
    c = Cv(n, n, '#1B2338')
    R = n / 2
    c.circle(R, R, R, '#232D48')
    c.wash('#3C4E7C', lambda m: m.circle(R * 0.8, R * 0.7, R * 0.6), 30, 0.7)
    for i in range(41):
        a = math.radians(135 + 270 * i / 40)
        t = i / 40
        col = mix('#4FB4FF', '#FFD66B', t * 2) if t < 0.5 else mix('#FFD66B', '#FF5A4A', t * 2 - 1)
        r0 = R * (0.72 if i % 5 else 0.66)
        c.line([(R + r0 * math.cos(a), R + r0 * math.sin(a)), (R + R * 0.86 * math.cos(a), R + R * 0.86 * math.sin(a))], col, 5)
    c.text(R, R - 4, '26°', 60, '#FFFFFF', 'bold')
    c.text(R, R + 38, '自动', 20, '#9CC8EE', 'bold')
    c.text(R - 44, R + 80, '冷', 20, '#4FB4FF', 'bold')
    c.text(R + 44, R + 80, '热', 20, '#FF6A5A', 'bold')
    A.put('dial', c)
    c = Cv(60, 160, '#F4F8FF')
    c.grad('#FF6A5A', 0.0, 0.0)
    for i in range(12):
        c.line([(34, 12 + i * 12), (52 if i % 3 == 0 else 45, 12 + i * 12)], '#6C7AA8', 2)
    c.rect(12, 46, 24, 160, '#FF5A4A', 6)
    c.rect(14, 48, 18, 160, '#FFB0A0', 2)
    c.rect(12, 6, 24, 160, None, 6, '#A9B7D4', 2)
    A.put('glassy', c)
    # ---- 散热贴 ----
    n = 200
    c = Cv(n, n, '#74C2F2')
    c.grad('#D6F3FF', 0.95, 0.0, 'v')
    c.grad('#3F8BD8', 0.0, 0.55, 'v')
    for gy in range(0, n, 20):
        for gx in range(0, n, 20):
            c.wash('#A9E0FA', lambda m: m.rect(gx + 2, gy + 2, gx + 18, gy + 18, 5), 0.8, 0.55)

    def flake(m, k=1.0):
        for i in range(6):
            a = math.pi / 3 * i + math.pi / 6
            u, v = (math.cos(a), math.sin(a)), (-math.sin(a), math.cos(a))
            m.line([(100, 100), (100 + 66 * u[0], 100 + 66 * u[1])], 9 * k)
            for q, l in ((34, 22), (50, 15)):
                for s in (-1, 1):
                    m.line([(100 + q * u[0], 100 + q * u[1]), (100 + (q + l * 0.7) * u[0] + s * l * 0.75 * v[0], 100 + (q + l * 0.7) * u[1] + s * l * 0.75 * v[1])], 7 * k)
    c.wash('#2F78C8', lambda m: flake(m, 1.35), 2.5, 0.55)
    c.wash('#FFFFFF', flake, 0.4)
    A.put('pad', c)
    c = Cv(90, 90, '#F4F7FC')
    for i in range(0, 180, 10):
        c.line([(i, 0), (i - 90, 90)], '#D5DEEE', 1.6)
    A.put('padback', c)
    c = Cv(100, 100, '#F4F8FF')
    c.grad('#A9B9E0', 0.0, 0.75, 'h')
    c.wash('#FFFFFF', lambda m: m.rect(52, 0, 66, 100), 3, 1.0)
    A.put('film', c)
    # ---- 显卡 ----
    w, h = 330, 180
    c = Cv(w, h, '#404A62')
    c.grad('#8795B4', 0.8, 0.0, 'v')
    c.grad('#262C3E', 0.0, 0.7, 'v')
    c.poly([(0, 0), (70, 0), (30, 60), (0, 60)], '#C4CCE0')
    c.poly([(w, h), (w - 70, h), (w - 30, h - 60), (w, h - 60)], '#C4CCE0')
    c.poly([(128, h), (165, 118), (202, h)], '#3FBF7F')
    c.poly([(128, 0), (165, 62), (202, 0)], '#2B3246')
    c.text(165, 20, 'GPU', 22, '#8CF3BE', 'bold')
    c.text(165, 158, 'x1', 21, '#FFFFFF', 'bold')
    c.rect(3, 3, w - 3, h - 3, None, 10, '#AAB6D0', 2.5)
    A.put('gpu_f', c)
    c = Cv(w, h, '#2F374C')
    c.grad('#5C6A8A', 0.8, 0.0, 'v')
    for i in range(9):
        c.line([(200 + i * 14, 24), (150 + i * 14, 156)], '#1D2232', 7)
    c.text(84, 66, '显 卡', 34, '#8CF3BE', 'bold')
    c.text(84, 104, '学生会委托品', 18, '#DCE6F5', 'bold')
    c.text(84, 130, '禁止挖矿', 18, '#FFB0A0', 'bold')
    A.put('gpu_b', c)
    c = Cv(100, 100, '#1E2434')
    c.circle(50, 50, 49, '#2A3146', '#5C6A8A', 3)
    c.circle(50, 50, 20, '#6BFFB8')
    c.circle(50, 50, 16, '#1E3A34')
    c.line([(43, 42), (51, 50), (43, 58)], '#8CF3BE', 4)
    c.line([(53, 58), (60, 58)], '#8CF3BE', 4)
    A.put('fan', c)
    c = Cv(200, 30, '#1E7A56')
    for i in range(20):
        c.rect(i * 10 + 1.5, 4, i * 10 + 8, 30, '#F2C65A')
        c.rect(i * 10 + 2.5, 4, i * 10 + 4.5, 30, '#FFF3BE')
    A.put('fingers', c)
    # ---- 火箭 ----
    w, h = 260, 200
    c = Cv(w, h, '#FBFBFF')
    c.rect(0, 0, w, 58, '#F0563E')
    c.rect(0, 0, w, 20, '#FF8A66')
    c.rect(0, 58, w, 64, '#C93A3A')
    c.wash('#C7C4E4', lambda m: (m.rect(w * 0.30, 64, w * 0.44, h), m.rect(w * 0.80, 64, w * 0.94, h)), 9, 0.8)
    for k in (0.25, 0.75):
        for i in range(3):
            x, y = w * k, 118 + i * 24
            c.line([(x - 20, y + 13), (x, y), (x + 20, y + 13)], ('#FF8A3C', '#F0563E', '#C93A3A')[i], 9)
    c.rect(0, 188, w, 200, '#F0563E')
    A.put('rocket', c)
    c = Cv(100, 160, '#FF7A2E')
    c.grad('#FFF6C8', 1.0, 0.0, 'v', power=0.7)
    c.grad('#F0402E', 0.0, 0.8, 'v', power=1.6)
    A.put('flame', c)
    # ---- 电池 ----
    w, h = 260, 170
    c = Cv(w, h, '#3FBF7F')
    c.grad('#A6F5CB', 0.8, 0.0, 'v')
    c.grad('#1D7A5A', 0.0, 0.6, 'v')
    c.wash('#FFFFFF', lambda m: m.rect(w * 0.12, 0, w * 0.17, h), 4, 0.8)
    c.rect(0, 0, w, 10, '#F4FFF8')
    c.rect(0, h - 10, w, h, '#F4FFF8')
    for i, ch in enumerate('省电'):
        c.text(w * 0.29, 56 + i * 52, ch, 46, '#F4FFF8', 'bold')
    c.poly([(w * 0.78, 26), (w * 0.68, 92), (w * 0.745, 92), (w * 0.72, 146), (w * 0.83, 76), (w * 0.765, 76)], '#FFE58A')
    A.put('batt', c)
    c = Cv(90, 120, '#5FD06A')
    c.grad('#D6FF9A', 0.95, 0.0, 'v')
    c.grad('#1F8A56', 0.0, 0.7, 'v')
    c.line([(45, 4), (45, 116)], '#F4FFD9', 4)
    for i in range(4):
        for s in (-1, 1):
            c.line([(45, 100 - i * 22), (45 + s * 30, 82 - i * 22)], '#B8F28A', 2.4)
    A.put('leaf', c)
    # ---- 地球 ----
    w, h = 360, 180
    c = Cv(w, h, '#4C9BE8')
    c.grad('#A9DCFF', 0.8, 0.0, 'v')
    c.grad('#2A5FC0', 0.0, 0.7, 'v')
    land = [[(30, 40), (78, 30), (96, 56), (70, 78), (62, 100), (44, 74)], [(66, 104), (92, 112), (84, 150), (70, 160)], [(168, 34), (220, 26), (288, 34), (296, 66), (256, 82), (232, 74), (196, 70)], [(172, 78), (212, 80), (214, 116), (192, 140), (178, 108)], [(280, 112), (314, 110), (316, 134), (288, 138)]]
    for q in land:
        c.poly(smooth_poly(q, 4), '#8CF0B4')
        c.poly(smooth_poly(q, 4), None, '#3FBF7F', 3)
    for y in (45, 90, 135):
        c.line([(0, y), (w, y)], '#E4F7FF', 2.6)
    for x in range(0, w + 1, 45):
        c.line([(x, 0), (x, h)], '#E4F7FF', 2.6)
    A.put('globe', c)
    c = Cv(130, 60, '#E2694A')
    c.grad('#FFA07A', 0.85, 0.0, 'v')
    c.grad('#A83A3E', 0.0, 0.7, 'v')
    c.noise('#C24A3C', 0.5, 14, 6)
    c.rect(0, 0, 130, 5, '#FFC4A6')
    A.put('brick', c)
    # ---- 徽章 ----
    n = 250
    c = Cv(n, n, '#35C987')
    c.grad('#A8FFD6', 0.95, 0.0, 'v')
    c.grad('#12805A', 0.0, 0.65, 'v')
    c.wash('#D9FFEE', lambda m: m.circle(92, 70, 62), 36, 0.75)
    c.wash('#0F6A4C', lambda m: (m.rect(0, 0, n, n), m.rect(12, 12, n - 12, n - 12, 44, 0)), 8, 0.65)
    c.wash('#FFFFFF', lambda m: m.poly([(20, 150), (150, 20), (182, 20), (20, 182)]), 1.5, 0.22)
    A.put('badge', c)
    c = Cv(150, 150, '#D9D3CC')
    c.grad('#FFFFFF', 0.8, 0.0, 'v')
    c.grad('#A79CB4', 0.0, 0.6, 'v')
    c.text(75, 112, '陪伴生', 25, '#7A6E8C', 'bold')
    c.text(75, 134, 'No. 0002-C', 15, '#7A6E8C', 'monob')
    A.put('badge_b', c)


# ------------------------------------------------------------------ 公用小件

def ringp(R, r, n, m, mat, rect, plane='xz', name='ring', rz=None):
    p = tube([(R * math.cos(TAU * i / n), 0, (rz or R) * math.sin(TAU * i / n)) for i in range(n)], r, m, mat, rect, closed=True, up=(0, 1, 0), ang=80, name=name)
    return p if plane == 'xz' else p.rot('x', 90) if plane == 'xy' else p.rot('z', 90)


def strap(A, x, z, c0, c1, h=0.0150, lean=0.0):
    """挂绳：小金属环 + 编绳圈 + 绳头珠。(x, z) 是本体顶上的连接点。"""
    sv = A.ramp('silver', SILVER)
    cd = A.vgrad(c0, c1)
    P = [ringp(0.0023, 0.00065, 10, 4, MT, sv, 'yz', 'eyelet').move(x, 0, z + 0.0014)]
    z1 = z + 0.0036
    P.append(lathe([(MT, sv), (0, z1 - 0.0009), (0.0016, z1 - 0.0004), (0.0018, z1 + 0.0016), (0.0014, z1 + 0.0028), (0, z1 + 0.0030)], 8, ang=50, name='crimp').move(x, 0, 0))
    loop = [(0.0006, 0.0020), (0.0026, 0.0050), (0.0040, 0.0084), (0.0034, 0.0114), (0.0, 0.0128), (-0.0034, 0.0114), (-0.0040, 0.0084), (-0.0026, 0.0050), (-0.0006, 0.0020)]
    k = h / 0.0150
    pts = [(x + a * k + lean * b / 0.0128, 0, z1 + b * k) for a, b in loop]
    P.append(tube(pts, 0.0008, 5, CD, cd, up=(0, 1, 0), name='cord'))
    return P


def ground(P):
    z = min(p.v[:, 2].min() for p in P)
    return move(P, 0, 0, -z)


def flame_poly(h, w, sway=0.0):
    pts = [(0, 0), (0.30, 0.02), (0.50, 0.20), (0.46, 0.42), (0.26, 0.60), (0.24, 0.76), (0.10, 1.0), (-0.06, 0.80), (-0.12, 0.62), (-0.32, 0.66), (-0.30, 0.48), (-0.50, 0.32), (-0.42, 0.08)]
    q = smooth_poly([(x * w + sway * y * y * w, y * h) for x, y in pts], 2)
    return q


# ------------------------------------------------------------------ 各件

def plug_ram(A):
    sv, gu = A.ramp('silver', SILVER), A.ramp('gun', GUN)
    P = []
    W = 0.054
    pcb = [(-W / 2, 0), (-0.0010, 0), (-0.0010, 0.0022), (0.0010, 0.0022), (0.0010, 0), (W / 2, 0), (W / 2, 0.0065), (W / 2 - 0.0012, 0.0074), (W / 2 - 0.0012, 0.0092), (W / 2, 0.0101), (W / 2, 0.0180), (-W / 2, 0.0180), (-W / 2, 0.0101), (-W / 2 + 0.0012, 0.0092), (-W / 2 + 0.0012, 0.0074), (-W / 2, 0.0065)]
    pr = A['ram_pcb']
    P.append(plate(pcb, -0.0007, 0.0007, 0.0001, PL, lambda a, b: pr(a, min(1, b * 1.7)), A.sw('#14553E'), lambda a, b: pr(1 - a, min(1, b * 1.7)), name='pcb'))
    hs = [(-W / 2 - 0.0010, 0.0050), (W / 2 + 0.0010, 0.0050), (W / 2 + 0.0010, 0.0170), (W / 2 - 0.0040, 0.0215), (0.0120, 0.0215), (0.0090, 0.0190), (-0.0090, 0.0190), (-0.0120, 0.0215), (-W / 2 + 0.0040, 0.0215), (-W / 2 - 0.0010, 0.0170)]
    P.append(plate(hs, -0.0036, -0.0006, 0.0009, PL, A['ram_f'], gu, A.sw('#2A3044'), name='spreader', bevel_back=0))
    P.append(plate(hs, 0.0006, 0.0036, 0.0002, PL, A.sw('#2A3044'), gu, A['ram_f'].flipx(), name='spreader', bevel_back=0.0009, bevel=0) if False else plate(hs, -0.0036, -0.0006, 0.0009, PL, A['ram_f'], gu, A.sw('#2A3044'), name='spreader', bevel_back=0).rot('z', 180))
    # 顶上的灯条
    top = [(-W / 2 + 0.0036, 0.0165), (W / 2 - 0.0036, 0.0165), (W / 2 - 0.0036, 0.0222), (W / 2 - 0.0060, 0.0240), (0.0130, 0.0240), (0.0098, 0.0214), (-0.0098, 0.0214), (-0.0130, 0.0240), (-W / 2 + 0.0060, 0.0240), (-W / 2 + 0.0036, 0.0222)]
    P.append(plate(top, -0.0017, 0.0017, 0.0006, GL, A['rgb'], A['rgb'].sub(0, .3, 1, .7), A['rgb'].flipx(), name='rgb'))
    for s in (-1, 1):
        for sy in (-1, 1):
            q = lathe([(MT, sv), (0.0016, 0), (0.0016, 0.0005), (0.0011, 0.0009), (0, 0.0010)], 8, axis='-y', ang=45, name='screw').tag(closed=False)
            if sy > 0:
                q.rot('z', 180)
            P.append(q.move(s * (W / 2 - 0.0026), sy * 0.0036, 0.0078))
    # 背脊上的梁和挂环
    P.append(cbox(0.0060, 0.0040, 0.0050, 0.0010, MT, sv, name='lug').move(0, 0, 0.0216))
    P += strap(A, 0, 0.0240, '#2A9465', '#8CF3BE')
    return ground(P)


def plug_context(A):
    go, rod = A.ramp('gold', GOLD), A['rod']
    P = []
    zc = 0.0360
    P.append(lathe([(GN, rod), (0.0046, -0.0150), (0.0046, 0.0150)], 16, axis='x', name='roller').tag(closed=False).move(0, 0, zc))
    for s in (-1, 1):
        q = lathe([(MT, go), (0.0047, 0.0146), (0.0062, 0.0150), (0.0062, 0.0168), (0.0040, 0.0178), (0.0026, 0.0186), (0.0036, 0.0200), (0.0034, 0.0216), (0, 0.0224)], 12, axis='x', ang=42, name='knob').tag(closed=False)
        P.append(q.scale(s, 1, 1).move(0, 0, zc))
    # 纸：从轴上绕出来，垂下时拐两道弯，末端打一个卷
    path = []
    for i in range(9):
        a = math.radians(170 - 250 * i / 8 + 0)
        rr = 0.0052 + 0.0002 * i
        path.append((0, rr * math.sin(a - math.pi / 2), zc + rr * math.cos(a - math.pi / 2)))
    path = [(0, -0.0058 * math.cos(math.radians(a)), zc + 0.0058 * math.sin(math.radians(a))) for a in (150, 110, 70, 30, 0)]
    path += [(0, -0.0066, 0.0310), (0, -0.0084, 0.0255), (0, -0.0070, 0.0200), (0, -0.0030, 0.0155), (0, -0.0012, 0.0115), (0, -0.0040, 0.0075), (0, -0.0095, 0.0048)]
    for i in range(1, 11):                                 # 末端卷筒（往前卷）
        a = math.radians(-60 - 42 * i)
        rr = 0.0042 - 0.00020 * i
        path.append((0, -0.0118 + rr * math.cos(a) * 1.0, 0.0046 + rr * math.sin(a)))
    path = [np.array(q) for q in path]
    pp = A['paper']
    n = len(path)
    d = np.concatenate([[0], np.cumsum([np.linalg.norm(path[i + 1] - path[i]) for i in range(n - 1)])])
    d /= d[-1]
    G = np.array([[(x, p[1], p[2]) for x in (-0.0125, 0.0, 0.0125)] for p in path])
    q = grid(G, PL, pp, uvs=[[(0.5 + x / 0.025, 1 - t) for x in (-0.0125, 0.0, 0.0125)] for t in d], thick=0.0005, side=A.sw('#E6D9FF'), name='paper', ang=70, flip=True)
    P.append(q.tag(closed=False))
    P.append(cbox(0.0010, 0.0008, 0.0040, 0.0002, GL, A.sw('#C79BFF'), name='caret').move(0.0085, -0.0086, 0.0265).tag(closed=False))
    # 绑带和小印
    P.append(cbox(0.0070, 0.0030, 0.0036, 0.0008, MT, go, name='lug').move(0, 0, zc + 0.0060))
    P += strap(A, 0, zc + 0.0076, '#6A45CC', '#D9C8FF', 0.0140)
    return ground(P)


def plug_thermostat(A):
    sv, gu = A.ramp('silver', SILVER), A.ramp('gun', GUN)
    P = []
    R = 0.0178
    zc = R + 0.0030
    q = lathe([(MT, sv), (0, -0.0046), (0.0140, -0.0046), (0.0166, -0.0036), (0.0172, -0.0020), (0.0172, 0.0010), (R, 0.0016), (R, 0.0040), (0.0170, 0.0052), (0.0158, 0.0050), (GN, A['dial']), (0.0154, 0.0044), (0.0080, 0.0056), (0, 0.0060)], 32, axis='-y', ang=40, name='dial')
    radial_uv(q, A['dial'], 0.0157, only=lambda c, n: math.hypot(c[0], c[2]) < 0.0154 and n[1] < -0.4)
    P.append(q.move(0, 0, zc))
    P.append(lathe([(MT, gu), (0.0171, -0.0018), (0.0184, -0.0014), (0.0184, 0.0006), (0.0171, 0.0010)], 40, axis='-y', ang=20, ripple=lambda i, r, h: r + (0.0007 if i % 2 and r > 0.018 else 0), name='knurl').tag(closed=False).move(0, 0, zc))
    # 指针和指示灯
    a = math.radians(62)
    P.append(gem(0.0016, 0.0044, 0.0016, 4, GL, A.sw('#FFD66B'), name='needle').scale(1, 0.5, 1).rot('y', 38).move(0.0128 * math.sin(math.radians(38)), -0.0053, zc + 0.0128 * math.cos(math.radians(38))).tag(occ=False))
    # 侧面一支小温度计
    gl = A['glassy']
    x = 0.0212
    P.append(lathe([(GN, gl), (0.0022, 0.0080), (0.0022, 0.0330), (GN, A.sw('#FFFFFF')), (0.0016, 0.0344), (0, 0.0348)], 10, ang=60, name='tube').tag(closed=False).move(x, -0.0010, 0))
    P.append(ellipsoid(0.0040, 0.0040, 0.0040, 12, 7, GL, A.sw('#FF5A4A'), name='bulb').move(x, -0.0010, 0.0056).tag(occ=False))
    for z in (0.0130, 0.0270):
        P.append(cbox(0.0078, 0.0036, 0.0026, 0.0007, MT, sv, name='bracket').move(x - 0.0030, -0.0010, z))
    # 底脚
    for s in (-1, 1):
        P.append(cbox(0.0070, 0.0080, 0.0046, 0.0012, MT, gu, name='foot').rot('y', -s * 24).move(s * 0.0100, 0, 0.0034))
    P += strap(A, 0, zc + R - 0.0004, '#2F6FC8', '#FF8A7A', 0.0140)
    return ground(P)


def plug_heatpad(A):
    P = []
    zc = 0.0195
    # 白色无纺布底 + 蓝色凝胶，胶面鼓起
    P.append(plate(rrect(0.0370, 0.0370, 0.0060, 4), 0.0006, 0.0020, 0.0004, PL, A.sw('#FFFFFF'), A.sw('#E3EAF6'), A['padback'], name='cloth').move(0, 0, zc))
    n = 9
    G = []
    H = 0.0172
    for i in range(n):
        row = []
        for j in range(n):
            u, v = 2 * j / (n - 1) - 1, 2 * i / (n - 1) - 1
            x, z = u * math.sqrt(1 - 0.32 * v * v), v * math.sqrt(1 - 0.32 * u * u)               # 方圆形
            e = max(abs(u), abs(v))
            y = -0.0044 * (1 - e ** 5) ** 0.7
            row.append((x * H * 1.06, y + 0.0010, z * H * 1.06))
        G.append(row)
    P.append(grid(np.array(G), GN, A['pad'], normal=(0, -1, 0), ang=80, name='gel').move(0, 0, zc))
    # 保护膜揭开一角：右上角往回卷，露出银白背面
    def gel(x, z):
        u, v = min(0.97, abs(x) / (H * 1.06)), min(0.97, abs(z) / (H * 1.06))
        return 0.0010 - 0.0044 * (1 - max(u, v) ** 5) ** 0.7
    F, d0, Ld, cr = [], 0.0112, 0.0128, 0.0021
    for i in range(10):
        q = Ld * i / 9
        a = min(q / cr, math.pi * 0.94)
        rest = q - a * cr
        d = d0 + cr * math.sin(a) - rest * 0.98
        y = -cr * (1 - math.cos(a)) - rest * 0.10
        row = []
        for j in range(5):
            k = (j / 4 - 0.5) * 2 * max(0.0004, Ld - q)
            x0, z0_ = (d0 * 0.7071 - k * 0.7071), (d0 * 0.7071 + k * 0.7071)
            row.append((d * 0.7071 - k * 0.7071, gel(x0, z0_) - 0.0001 + y, d * 0.7071 + k * 0.7071))
        F.append(row)
    P.append(grid(np.array(F), PL, A['film'].turn(), thick=0.0003, name='film', ang=80).move(0, 0, zc).tag(closed=False))
    # 三粒小冰晶，立体的
    for x, z, s in ((-0.0125, -0.0118, 1.0), (-0.0070, -0.0148, 0.62), (-0.0152, -0.0062, 0.55)):
        for k in range(3):
            P.append(cbox(0.0052 * s, 0.0012 * s, 0.0012 * s, 0.0002, GL, A.sw('#D6F6FF'), name='ice').rot('y', 60 * k + 15).move(x, gel(x, z) - 0.0002 - 0.00016 * k, zc + z).tag(occ=False, closed=False))
    P.append(cbox(0.0070, 0.0034, 0.0040, 0.0010, MT, A.ramp('silver', SILVER), name='lug').move(0, 0.0010, zc + 0.0188))
    P += strap(A, 0, zc + 0.0202, '#3F8BD8', '#D6F3FF', 0.0140)
    return ground(P)


def plug_gpu(A):
    sv, gu, go = A.ramp('silver', SILVER), A.ramp('gun', GUN), A.ramp('gold', GOLD)
    P = []
    W, H = 0.0520, 0.0270
    z0 = 0.0036
    ol = [(-W / 2, z0 + 0.0030), (-W / 2 + 0.0030, z0), (W / 2 - 0.0060, z0), (W / 2, z0 + 0.0060), (W / 2, z0 + H - 0.0030), (W / 2 - 0.0030, z0 + H), (-W / 2 + 0.0060, z0 + H), (-W / 2, z0 + H - 0.0060)]
    P.append(plate(ol, -0.0050, 0.0020, 0.0014, PL, A['gpu_f'], gu, A.sw('#262C3E'), name='shroud', bevel_back=0.0004))
    P.append(plate(inset(ccw(ol), -0.0006), 0.0021, 0.0034, 0.0004, PL, A.sw('#262C3E'), gu, A['gpu_b'].flipx(), name='backplate'))
    P.append(cbox(0.0300, 0.0010, 0.0046, 0.0002, MT, A['fingers'], rects={'front': A['fingers'], 'back': A['fingers']}, name='fingers').move(-0.0030, 0.0014, z0 - 0.0012))
    # 双风扇：外圈、七片斜叶、发光轮毂
    zc = z0 + H / 2
    for s in (-1, 1):
        cx = s * 0.0132
        P.append(lathe([(MT, sv), (0.0114, 0.0048), (0.0114, 0.0062), (0.0106, 0.0066), (0.0100, 0.0060), (PL, A.sw('#1A1F2E')), (0.0100, 0.0052), (0, 0.0052)], 16, axis='-y', ang=40, name='fanring').tag(closed=False).move(cx, 0, zc))
        for i in range(7):
            pl = [(0.0026, -0.0014), (0.0062, -0.0030), (0.0095, -0.0016), (0.0094, 0.0022), (0.0060, 0.0018), (0.0026, 0.0012)]
            q = plate(pl, -0.0003, 0.0003, 0, PL, A.vgrad('#5E6C90', '#AEBBD8'), name='blade').rot('x', 24).rot('y', 360 * i / 7 + (0 if s < 0 else 25))
            P.append(q.move(cx, -0.0066, zc))
        h = lathe([(PL, A['fan']), (0.0036, 0.0054), (0.0036, 0.0078), (0.0030, 0.0084), (0, 0.0086)], 10, axis='-y', ang=45, name='hub').tag(closed=False)
        radial_uv(h, A['fan'], 0.0090, only=lambda c, n: n[1] < -0.5)
        P.append(h.move(cx, 0, zc))
        P.append(ringp(0.0036, 0.0005, 12, 3, GL, A.sw('#6BFFB8'), name='hubglow').move(cx, -0.0080, zc).tag(occ=False))
    # 灯带、供电口、挡板
    P.append(cbox(0.0340, 0.0016, 0.0016, 0.0004, GL, A['rgb'], name='rgbbar').move(0.0020, -0.0036, z0 + H + 0.0002).tag(occ=False))
    P.append(cbox(0.0080, 0.0046, 0.0030, 0.0006, PL, A.sw('#1E2434'), name='power').move(W / 2 - 0.0120, 0, z0 + H + 0.0004))
    br = [(-0.0055, -0.0036), (0.0055, -0.0036), (0.0055, 0.0290), (-0.0055, 0.0290)]
    P.append(plate(br, -0.0005, 0.0005, 0.0002, MT, sv, holes=[[(-0.0034, 0.0030 + i * 0.0060), (0.0026, 0.0030 + i * 0.0060), (0.0026, 0.0068 + i * 0.0060), (-0.0034, 0.0068 + i * 0.0060)] for i in range(4)], name='bracket').rot('z', 90).move(-W / 2 - 0.0008, -0.0008, z0))
    P.append(cbox(0.0050, 0.0040, 0.0040, 0.0010, MT, sv, name='lug').move(-0.0180, 0.0006, z0 + H + 0.0010))
    P += strap(A, -0.0180, z0 + H + 0.0028, '#2A9465', '#8CF3BE', 0.0140)
    return ground(P)


def plug_boost(A):
    rk, fl, sv, rd = A['rocket'], A['flame'], A.ramp('silver', SILVER), A.ramp('red', metal_stops('#F0563E', '#FFB59A', '#C93A3A', '#8E2A48'))
    P = []
    z0 = 0.0120
    prof = [(0.0058, 0.0), (0.0078, 0.0030), (0.0092, 0.0090), (0.0094, 0.0150), (0.0084, 0.0215), (0.0060, 0.0272), (0.0030, 0.0305), (0, 0.0318)]
    body = lathe([(GN, rk), (0, 0.0)] + prof, 20, ang=60, name='body', phase=-math.pi / 2 - math.pi / 2)
    P.append(body.move(0, 0, z0))
    P.append(lathe([(MT, sv), (0.0084, 0.0204), (0.0094, 0.0208), (0.0092, 0.0222), (0.0072, 0.0229)], 20, ang=50, name='collar').tag(closed=False).move(0, 0, z0))
    # 舷窗
    q = lathe([(MT, sv), (0.0044, 0), (0.0044, 0.0016), (0.0034, 0.0024), (GL, A.vgrad('#4FB4FF', '#D6F3FF')), (0.0030, 0.0018), (0, 0.0026)], 16, axis='-y', ang=42, name='window').tag(closed=False)
    P.append(q.move(0, -0.0082, z0 + 0.0158))
    # 尾翼四片
    pl = [(0.0070, 0.0110), (0.0110, 0.0075), (0.0165, -0.0030), (0.0165, -0.0072), (0.0120, -0.0030), (0.0066, 0.0010)]
    for i in range(4):
        P.append(plate(pl, -0.0010, 0.0010, 0.0005, GN, A.vgrad('#C93A3A', '#FF8A66'), rd, name='fin').rot('z', 45 + 90 * i).move(0, 0, z0))
    # 喷口和火焰
    P.append(lathe([(MT, A.ramp('gun', GUN)), (0.0046, 0.0010), (0.0050, -0.0008), (0.0066, -0.0044), (0.0058, -0.0046), (0.0040, -0.0010), (0, -0.0008)], 16, ang=42, name='nozzle').tag(closed=False).move(0, 0, z0))
    P.append(lathe([(GL, fl), (0, -0.0010), (0.0040, -0.0022), (0.0052, -0.0050), (0.0040, -0.0078), (0.0016, -0.0108), (0, -0.0120)], 10, ang=70, name='flame').move(0, 0, z0).tag(occ=False))
    P.append(lathe([(GL, A.sw('#FFF6C8')), (0, -0.0026), (0.0053, -0.0056), (0, -0.0060)], 8, ang=70, name='flamecore').move(0, 0, z0).tag(occ=False))
    # 两侧小助推器
    for s in (-1, 1):
        q = lathe([(MT, sv), (0, -0.0006), (0.0016, -0.0006), (0.0030, 0.0004), (0.0030, 0.0090), (GN, A.sw('#F0563E')), (0.0026, 0.0106), (0, 0.0134)], 10, ang=45, name='booster')
        P.append(q.move(s * 0.0118, 0, z0 + 0.0010))
        P.append(lathe([(GL, fl), (0, 0.0), (0.0017, -0.0012), (0, -0.0066)], 6, ang=70, name='bflame').move(s * 0.0118, 0, z0 + 0.0004).tag(occ=False))
    P += strap(A, 0, z0 + 0.0314, '#C93A3A', '#FFC9A0', 0.0140)
    return ground(P)


def plug_saver(A):
    sv, bt = A.ramp('silver', SILVER), A['batt']
    P = []
    R = 0.0100
    P.append(lathe([(MT, sv), (0, 0), (0.0088, 0), (R, 0.0010), (R, 0.0032), (GN, bt), (0.0098, 0.0034), (0.0098, 0.0276), (MT, sv), (R, 0.0278), (R, 0.0300), (0.0086, 0.0312), (0.0044, 0.0312), (0.0044, 0.0330), (0.0036, 0.0338), (0, 0.0338)], 20, ang=40, name='cell', phase=math.pi / 2))
    # 正面的电量窗：深框 + 四格灯
    w = 0.0098
    P.append(plate(rrect(0.0124, 0.0200, 0.0024, 3), -0.0112, -0.0070, 0.0008, PL, A.sw('#1D4A44'), A.sw('#F4FFF8'), name='window').move(0, 0, 0.0155))
    for i in range(4):
        P.append(cbox(0.0088, 0.0016, 0.0033, 0.0007, GL, A.vgrad('#3FE08E', '#D6FF9A') if i < 3 else A.sw('#2F6E5E'), name='level').move(0, -0.0115, 0.0092 + i * 0.0042).tag(occ=False))
    # 顶上冒出两片叶子
    st = smooth_poly([(0, 0, 0.0330), (0.0004, -0.0006, 0.0360), (-0.0002, -0.0010, 0.0385)], 2, False)
    P.append(tube(st, [0.0012, 0.0011, 0.0010, 0.0009, 0.0007], 6, PL, A.sw('#5FD06A'), name='stem'))
    lf = [(0, 0), (0.0034, 0.0018), (0.0050, 0.0058), (0.0040, 0.0104), (0.0004, 0.0148), (-0.0038, 0.0106), (-0.0050, 0.0058), (-0.0034, 0.0018)]
    for s, a, k in ((1, 58, 1.0), (-1, 50, 0.82)):
        q = pillow(smooth_poly(lf, 2), -0.0012, 0.0010, GN, A['leaf'], rings=((0.0, 0.0), (0.30, 0.75), (0.75, 1.0)), name='leaf')
        q.warp(lambda p: p + np.array([0, 26 * p[2] ** 2 * 0.9, 0]))
        P.append(q.scale(k).rot('y', s * a).rot('x', 10).move(0, -0.0008, 0.0378))
    P.append(ringp(0.0110, 0.0009, 20, 4, MT, sv, 'xy', 'band').move(0, 0, 0.0292))
    P += [q.rot('y', 62).move(0.0112, 0, 0.0294) for q in strap(A, 0, 0, '#2A9465', '#D6FF9A', 0.0140)]
    return ground(P)


def plug_net(A):
    sv, gb = A.ramp('silver', SILVER), A['globe']
    P = []
    R, zc = 0.0126, 0.0200
    P.append(ellipsoid(R, R, R, 22, 11, GN, lambda a, b: gb((a * 1.0) % 1.0001, b), name='globe').rot('z', 200).move(0, 0, zc))
    # 倾斜轨道和三只数据包
    orb = [ringp(0.0192, 0.0009, 28, 4, MT, sv, 'xy', 'orbit')]
    for a in (20, 200):                                 # 两根轴销把轨道架在球上
        orb.append(tube([(0.0118, 0, 0), (0.0190, 0, 0)], 0.0007, 4, MT, sv, name='pin').rot('z', a))
    for a, col, s in ((200, '#FFE58A', 1.0), (318, '#FF9AC8', 0.85), (80, '#8CF3BE', 0.85)):
        x, y = 0.0192 * math.cos(math.radians(a)), 0.0192 * math.sin(math.radians(a))
        orb.append(cbox(0.0048 * s, 0.0048 * s, 0.0048 * s, 0.0010, GL, A.sw(col), name='packet').rot('z', a).move(x, y, 0).tag(occ=False))
    for p in orb:
        p.rot('x', 14).rot('y', -24).move(0, 0, zc)
    P += orb
    # 底座
    P.append(lathe([(MT, sv), (0, 0), (0.0082, 0), (0.0088, 0.0008), (0.0084, 0.0024), (0.0050, 0.0036), (0.0030, 0.0060), (0.0036, 0.0080), (0, 0.0084)], 14, ang=40, name='base'))
    # 头顶的信号弧
    z1 = zc + R
    P.append(ellipsoid(0.0019, 0.0019, 0.0019, 10, 6, GL, A.sw('#6BC8FF'), name='dot').move(0, 0, z1 + 0.0012).tag(occ=False))
    for i, rr in enumerate((0.0048, 0.0080)):
        pts = [(rr * math.sin(math.radians(a)), 0, z1 + 0.0006 + rr * math.cos(math.radians(a))) for a in np.linspace(-46, 46, 9)]
        P.append(tube(pts, 0.0009, 5, GL, A.sw(('#8CD8FF', '#D6F3FF')[i]), name='wifi', round_caps=False).tag(occ=False, free=False))
    P.append(tube([(0, 0, z1 - 0.0004), (0, 0, z1 + 0.0092)], 0.0004, 4, MT, sv, name='mast'))
    P += strap(A, 0, z1 + 0.0082, '#2F6FC8', '#D6F3FF', 0.0100)
    return ground(P)


def plug_firewall(A):
    sv, br = A.ramp('silver', SILVER), A['brick']
    P = []
    # 盾形外框
    ol = smooth_poly([(0, 0.0020), (0.0100, 0.0075), (0.0160, 0.0165), (0.0170, 0.0290), (0.0165, 0.0350), (0.0085, 0.0368), (0, 0.0392), (-0.0085, 0.0368), (-0.0165, 0.0350), (-0.0170, 0.0290), (-0.0160, 0.0165), (-0.0100, 0.0075)], 2)
    P.append(plate(ol, -0.0024, 0.0036, 0.0012, MT, sv, sv, A.sw('#8E97B8'), holes=[inset(ccw(ol), 0.0026)], name='frame'))
    P.append(plate(inset(ccw(ol), 0.0020), 0.0004, 0.0030, 0, PL, A.sw('#F0D9CC'), A.sw('#C9A79C'), A.vgrad('#5A3A52', '#A8586A'), name='mortar'))
    # 一块一块的砖，按盾形裁掉两侧
    inn = inset(ccw(ol), 0.0030)

    def halfw(z):
        xs = []
        for a, b in zip(inn, np.roll(inn, -1, 0)):
            if (a[1] - z) * (b[1] - z) <= 0 and abs(b[1] - a[1]) > 1e-9:
                xs.append(abs(a[0] + (b[0] - a[0]) * (z - a[1]) / (b[1] - a[1])))
        return max(xs) if xs else 0
    r = np.random.RandomState(2)
    bh, bw = 0.0050, 0.0102
    for row in range(6):
        z = 0.0092 + row * (bh + 0.0004)
        hw = min(halfw(z - bh * 0.42), halfw(z + bh * 0.42))
        x = -bw * (1.5 if row % 2 else 2.0)
        while x < 0.02:
            a, b = max(x, -hw), min(x + bw - 0.0005, hw)
            if b - a > 0.0026:
                yy = r.uniform(0, 0.0006)
                P.append(plate(np.array([(a, z - bh / 2), (b, z - bh / 2), (b, z + bh / 2), (a, z + bh / 2)]), -0.0024 - yy, 0.0012, 0.0007, PL, br, A.sw('#B8503F'), br, name='brick', bevel_back=0))
            x += bw
    # 前面的火
    for h, w, y, col, sw_ in ((0.0290, 0.0225, -0.0038, ('#E8402E', '#FF8A3C'), 0.10), (0.0210, 0.0155, -0.0055, ('#FF7A2E', '#FFC45A'), -0.06), (0.0125, 0.0092, -0.0070, ('#FFC45A', '#FFF9D6'), 0.05)):
        q = pillow(flame_poly(h, w, sw_), y - 0.0012, y + 0.0012, GL, A.vgrad(col[1], col[0]), rings=((0.0, 0.0), (0.26, 1.0)), name='flame')
        P.append(q.tag(occ=False))
    P.append(cbox(0.0070, 0.0040, 0.0040, 0.0010, MT, sv, name='lug').move(0, 0.0006, 0.0392))
    P += strap(A, 0, 0.0406, '#A83A3E', '#FFC45A', 0.0130)
    return ground(P)


def badge_companion(A):
    ch = A.ramp('champ', metal_stops('#E6DCD2', '#FFFFFF', '#C2B2B4', '#94849E'), 8)
    P = []
    S = 0.0360
    zc = S / 2
    f = rrect(S, S, 0.0085, 6)
    P.append(plate(f, -0.0030, 0.0018, 0.0012, MT, ch, ch, A['badge_b'].flipx(), holes=[], steps=1, name='base', bevel_back=0.0005).move(0, 0, zc))
    # 外框抬起一圈，里面一片发光绿釉
    P.append(plate(f, -0.0052, -0.0016, 0.0014, MT, ch, ch, ch, holes=[rrect(S - 0.0066, S - 0.0066, 0.0062, 6)], steps=2, name='frame', bevel_back=0.0002).move(0, 0, zc))
    P.append(plate(rrect(S - 0.0060, S - 0.0060, 0.0064, 6), -0.0040, -0.0026, 0.0003, GL, A['badge'], A.sw('#2FBE83'), name='enamel', bevel_back=0).move(0, 0, zc).tag(occ=False))
    # 对话泡线框（尾巴在左下）
    bub = smooth_poly([(-0.0108, 0.0020), (-0.0100, 0.0082), (-0.0050, 0.0100), (0.0050, 0.0100), (0.0100, 0.0082), (0.0108, 0.0020), (0.0100, -0.0044), (0.0050, -0.0062), (-0.0030, -0.0062)], 2, False)
    pts = [(x, -0.0052, z + 0.0002) for x, z in bub] + [(-0.0068, -0.0052, -0.0108), (-0.0072, -0.0052, -0.0060), (-0.0098, -0.0052, -0.0040)]
    P.append(tube(pts, [(0.0010, 0.0012)] * len(pts), 6, MT, ch, closed=True, up=(0, 1, 0), ang=55, name='bubble').move(0, 0, zc - 0.0002))
    # 光标箭头
    ar = [(-0.0034, 0.0066), (-0.0034, -0.0034), (-0.0010, -0.0012), (0.0008, -0.0050), (0.0028, -0.0040), (0.0010, -0.0004), (0.0042, -0.0002)]
    P.append(plate(ar, -0.0066, -0.0038, 0.0006, MT, A.vgrad('#E9E1DC', '#FFFFFF'), ch, name='cursor', steps=1).move(0.0002, 0, zc + 0.0012))
    # 背面别针：底片、转轴、针、钩
    y = 0.0018
    P.append(cbox(0.0250, 0.0008, 0.0044, 0.0002, MT, ch, name='pinbase').move(0, y + 0.0003, zc + 0.0074))
    P.append(lathe([(MT, ch), (0, -0.0024), (0.0014, -0.0024), (0.0014, 0.0024), (0, 0.0024)], 7, ang=45, name='hinge').move(-0.0110, y + 0.0018, zc + 0.0074))
    P.append(tube([(-0.0110, y + 0.0026, zc + 0.0074), (0.0020, y + 0.0034, zc + 0.0074), (0.0100, y + 0.0028, zc + 0.0074), (0.0126, y + 0.0024, zc + 0.0074)], [0.0005, 0.0005, 0.0004, 0.0001], 5, MT, ch, name='needle'))
    P.append(tube([(0.0092, y + 0.0004, zc + 0.0060), (0.0092, y + 0.0032, zc + 0.0056), (0.0092, y + 0.0044, zc + 0.0072), (0.0092, y + 0.0036, zc + 0.0090)], 0.0007, 5, MT, ch, name='clasp'))
    return ground(P)


ITEMS = dict(plug_ram=plug_ram, plug_context=plug_context, plug_thermostat=plug_thermostat, plug_heatpad=plug_heatpad, plug_gpu=plug_gpu, plug_boost=plug_boost, plug_saver=plug_saver, plug_net=plug_net,
             plug_firewall=plug_firewall, badge_companion=badge_companion)
