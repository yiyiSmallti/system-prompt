"""sign.png：招牌、菜单、海报、照片，以及隔着橱窗看到的店内背景。文字一律用 Noto 简体中文字形，品牌全部虚构。"""
from paint import *


class Cv:
    """一格画布，坐标用成品像素，内部 k 倍超采样"""

    def __init__(s, name, bg='white', k=3):
        s.name, s.k = name, k
        s.w, s.h = SIGN[name][2:]
        s.im = Image.new('RGB', (s.w * k, s.h * k), pc(bg) if isinstance(bg, str) else bg)
        s.d = ImageDraw.Draw(s.im, 'RGBA')

    def rect(s, x0, y0, x1, y1, c, r=0, a=255, line=None, lw=0):
        k = s.k
        b = [x0 * k, y0 * k, x1 * k, y1 * k]
        c = None if c is None else (pc(c) if isinstance(c, str) else c)[:3] + (a,)
        ln = pc(line) + (255,) if line else None
        s.d.rounded_rectangle(b, r * k, fill=c, outline=ln, width=int(lw * k)) if r else s.d.rectangle(b, fill=c, outline=ln, width=int(lw * k))

    def dot(s, x, y, r, c, ry=None, a=255):
        k, ry = s.k, r if ry is None else ry
        s.d.ellipse([(x - r) * k, (y - ry) * k, (x + r) * k, (y + ry) * k], fill=(pc(c) if isinstance(c, str) else c)[:3] + (a,))

    def ring(s, x, y, r, c, w):
        k = s.k
        s.d.ellipse([(x - r) * k, (y - r) * k, (x + r) * k, (y + r) * k], outline=pc(c) + (255,), width=int(w * k))

    def poly(s, p, c, a=255):
        s.d.polygon([(x * s.k, y * s.k) for x, y in p], fill=(pc(c) if isinstance(c, str) else c)[:3] + (a,))

    def line(s, p, c, w, a=255):
        s.d.line([(x * s.k, y * s.k) for x, y in p], fill=(pc(c) if isinstance(c, str) else c)[:3] + (a,), width=max(1, int(w * s.k)), joint='curve')

    def arc(s, x, y, r, a0, a1, c, w):
        k = s.k
        s.d.arc([(x - r) * k, (y - r) * k, (x + r) * k, (y + r) * k], a0, a1, fill=pc(c) + (255,), width=int(w * k))

    def text(s, x, y, t, size, c, serif=False, sp=0., anchor='m', shadow=None):
        """逐字排，sp 是字距（em）；anchor: l m r"""
        f = font(size * s.k, serif)
        ws = [f.getlength(ch) for ch in t]
        tot = sum(ws) + sp * size * s.k * (len(t) - 1)
        px = x * s.k - (0 if anchor == 'l' else tot / 2 if anchor == 'm' else tot)
        for ch, w in zip(t, ws):
            if shadow:
                s.d.text((px + size * s.k * .045, y * s.k + size * s.k * .055), ch, font=f, fill=pc(shadow) + (255,), anchor='lm')
            s.d.text((px, y * s.k), ch, font=f, fill=(pc(c) if isinstance(c, str) else c) + (255,), anchor='lm')
            px += w + sp * size * s.k

    def vtext(s, x, y0, y1, t, size, c, serif=False, shadow=None):
        f = font(size * s.k, serif)
        for i, ch in enumerate(t):
            y = y0 + (y1 - y0) * (i + .5) / len(t)
            if shadow:
                s.d.text((x * s.k + size * s.k * .05, y * s.k + size * s.k * .06), ch, font=f, fill=pc(shadow) + (255,), anchor='mm')
            s.d.text((x * s.k, y * s.k), ch, font=f, fill=pc(c) + (255,), anchor='mm')

    def blossom(s, x, y, r, c='sakura', core='#D9718F', rot=0.):
        draw_blossom(s.d, x * s.k, y * s.k, r * s.k, rot + math.pi, pc(c) + (255,), core)

    def grad(s, a, b, x0=0, y0=0, x1=None, y1=None):
        x1, y1, k = s.w if x1 is None else x1, s.h if y1 is None else y1, s.k
        for y in range(int(y0 * k), int(y1 * k)):
            s.d.line([x0 * k, y, x1 * k, y], fill=mixc(a, b, (y / k - y0) / (y1 - y0)))

    def out(s):
        return np.asarray(s.im.resize((s.w, s.h), Image.LANCZOS), np.float32) / 255


def cup(c, x, y, s, body='white', drink=None, steam=False):
    c.poly([(x - s, y - s * .75), (x + s, y - s * .75), (x + s * .72, y + s * .62), (x - s * .72, y + s * .62)], body)
    c.dot(x, y + s * .55, s * .72, body, s * .22)
    c.arc(x + s * 1.08, y - s * .1, s * .46, -90, 100, body, s * .2)
    if drink:
        c.dot(x, y - s * .75, s * .98, body, s * .22)
        c.dot(x, y - s * .75, s * .80, drink, s * .15)
    if steam:
        for d in (-.4, .05, .5):
            c.line([(x + s * (d + .16 * math.sin(t * 5)), y - s * (1.15 + t * .9)) for t in np.linspace(0, 1, 9)], body, s * .11)


def wheat_ear(c, x, y, s, col, flip=1):
    for i in range(6):
        px, py = x + flip * s * (.05 * i + .012 * i * i), y - i * s * .30
        for d in (-1, 1):
            a = d * .55 + flip * .12
            q = [(px, py), (px + math.sin(a - .35) * s * .3, py - math.cos(a - .35) * s * .3), (px + math.sin(a) * s * .52, py - math.cos(a) * s * .52), (px + math.sin(a + .35) * s * .3, py - math.cos(a + .35) * s * .3)]
            c.poly(q, col)
    c.line([(x - flip * s * .1, y + s * 1.0), (x, y), (x + flip * s * .38, y - s * 1.7)], col, s * .08)


def loaf(c, x, y, w, h, col='bread', cut=True):
    c.dot(x, y - h * .55, w / 2, col, h * .55)
    c.rect(x - w / 2, y - h * .5, x + w / 2, y, col, h * .16)
    c.dot(x - w * .06, y - h * .72, w * .34, pc(col, 1.18), h * .22)
    if cut:
        for i in (-1, 0, 1):
            c.line([(x + i * w * .24 - w * .05, y - h * .86), (x + i * w * .24 + w * .05, y - h * .45)], pc(col, .74), max(1, h * .08))


def shelf(c, x0, x1, y, col='wood_d', th=5):
    c.rect(x0, y, x1, y + th, col)
    c.rect(x0, y + th, x1, y + th + 3, pc(col, .72))


def plant(c, x, y, s, pot='#E7A08B', rnd=random, cols=('#7FBF6B', '#5AA566', '#A6DA84')):
    for i in range(13):
        a = rnd.uniform(-1.3, 1.3)
        L = s * rnd.uniform(.7, 1.5)
        q = (x + math.sin(a) * L, y - s * .7 - math.cos(a) * L)
        c.line([(x, y - s * .6), q], cols[1], s * .06)
        c.dot(q[0], q[1], s * .24, rnd.choice(cols), s * .3)
    c.poly([(x - s * .5, y - s * .8), (x + s * .5, y - s * .8), (x + s * .36, y), (x - s * .36, y)], pot)


# ---------------------------------------------------------------- 店内背景（代表约 10 m × 3.1 m 的一面墙）
def bd_cafe():
    c, r = Cv('bd_cafe', '#C98F72', 2), random.Random(1)
    for y in range(0, 320, 14):                               # 暖色砖墙
        for x in range(-30 + (y // 14 % 2) * 15, 1024, 30):
            c.rect(x + 1, y + 1, x + 29, y + 13, pc(r.choice(['#D59E7F', '#CD9376', '#DCA88A']), r.uniform(.97, 1)))
    c.rect(0, 0, 1024, 26, '#5F4540')
    c.rect(0, 205, 1024, 320, 'cafe')
    for x in range(0, 1024, 46):
        c.rect(x + 5, 217, x + 41, 312, 'cafe_l', 3)
        c.rect(x + 8, 220, x + 38, 309, 'cafe', 2)
    c.rect(0, 200, 1024, 208, 'wood')
    c.rect(330, 30, 640, 142, 'walnut', 5)                    # 黑板菜单
    c.rect(338, 37, 632, 135, '#35524B', 3)
    c.text(485, 53, '三点咖啡 MENU', 18, '#FFF3D6', sp=.05)
    for i, (a, b) in enumerate((('美式', '1500'), ('拿铁', '1800'), ('手冲', '2200'), ('樱花拿铁', '2400'), ('三点特调', '3000'), ('热可可', '1600'))):
        x, y = 356 + (i % 2) * 142, 77 + (i // 2) * 22
        c.text(x, y, a, 15, '#F9E3B4' if i != 3 else '#F9C3D3', anchor='l')
        c.text(x + 122, y, b, 14, '#CFE5D8', anchor='r')
    for sx, ex in ((40, 300), (670, 985)):
        for y in (66, 114, 162):
            shelf(c, sx, ex, y, 'wood_d', 6)
            x = sx + 12
            while x < ex - 16:
                k = r.random()
                if k < .42:
                    cup(c, x + 8, y - 8, 8, r.choice(['#FFF9EE', '#F6D9C4', '#BBD9D0', '#F6C6D6']))
                    x += 27
                elif k < .72:
                    h, w = r.uniform(20, 32), r.uniform(12, 16)
                    c.rect(x, y - h, x + w, y, r.choice(['#7A4B36', '#E8D3A6', '#A8683E', '#4C8874', '#F2C98A']), 3)
                    c.rect(x + 1, y - h - 4, x + w - 1, y - h + 1, '#5F4540', 1)
                    c.rect(x + 2, y - h * .62, x + w - 2, y - h * .3, '#FFF6E2')
                    x += w + 6
                elif k < .86:
                    plant(c, x + 10, y, 14, r.choice(['#F6EFE4', '#E7A08B', '#9CC8EE']), r)
                    x += 28
                else:
                    x += 14
    c.rect(400, 190, 780, 200, 'wood_l')
    c.rect(432, 152, 520, 190, '#C9CFD8', 5)                   # 咖啡机
    c.rect(438, 146, 514, 155, '#A9B1C0', 4)
    for i in range(3):
        c.dot(450 + i * 26, 164, 4, '#5A6080')
        c.rect(446 + i * 26, 168, 454 + i * 26, 178, '#5A6080')
    c.rect(560, 164, 588, 190, '#4B4E63', 4)
    c.poly([(556, 147), (592, 147), (584, 165), (564, 165)], '#CBB49C')
    for i in range(3):
        cup(c, 620 + i * 26, 182, 8)
    for i in range(7):                                         # 吊灯
        x = 74 + i * 146
        c.line([(x, 0), (x, 34)], 'ink', 2)
        c.poly([(x - 17, 52), (x + 17, 52), (x + 8, 34), (x - 8, 34)], 'cafe_d')
        c.dot(x, 54, 9, '#FFF0C0', 6)
    return c


def bd_bakery():
    c, r = Cv('bd_bakery', '#FBEBC8', 2), random.Random(2)
    for x in range(0, 1024, 40):
        c.rect(x, 0, x + 38, 320, pc('#FBEBC8', r.uniform(.97, 1.0)))
    c.rect(0, 0, 1024, 22, 'wood')
    # 砖炉
    c.rect(392, 40, 640, 320, '#C97A5E', 6)
    for y in range(44, 320, 15):
        for x in range(394 + (y // 15 % 2) * 12, 636, 26):
            c.rect(x, y, min(638, x + 24), y + 13, pc(r.choice(['#D98A70', '#CF7B62', '#E09B80']), r.uniform(.97, 1)), 1)
    c.dot(516, 206, 84, '#8E5445', 84)
    c.rect(432, 206, 600, 250, '#8E5445')
    c.dot(516, 208, 68, '#4A2B33', 68)
    c.rect(448, 208, 584, 244, '#4A2B33')
    for dx, h, col in ((-34, 46, '#F08A3C'), (0, 66, '#F6A33F'), (32, 48, '#F08A3C'), (-14, 38, '#FFD257'), (16, 44, '#FFE28A')):
        c.poly([(516 + dx - 19, 244), (516 + dx, 244 - h), (516 + dx + 19, 244)], col)
    c.rect(420, 248, 612, 262, 'wood_d', 2)
    c.text(516, 78, '麦田', 32, '#FFF1D0', True, .2, shadow='#A9563F')
    c.rect(392, 26, 640, 44, 'wood_d', 3)
    # 面包架
    for sx, ex in ((20, 368), (664, 1004)):
        c.rect(sx - 6, 52, ex + 6, 318, '#E9C795', 4)
        for y in (106, 166, 226, 290):
            c.rect(sx, y - 46, ex, y, '#F7DFB2')
            x = sx + 6
            kind = r.randrange(4)
            while x < ex - 30:
                if kind == 0:
                    loaf(c, x + 22, y - 3, 40, 24, 'bread')
                    x += 47
                elif kind == 1:
                    c.dot(x + 14, y - 12, 14, 'bread_l', 12)
                    c.dot(x + 11, y - 16, 7, '#FBE3B4', 5)
                    for g in (-5, 2, 9):
                        c.line([(x + 14 + g, y - 22), (x + 11 + g, y - 6)], 'bread', 1.6)
                    x += 32
                elif kind == 2:
                    c.line([(x + 6, y - 2), (x + 14, y - 44)], 'bread', 10)
                    for g in range(4):
                        c.line([(x + 4 + g * 2, y - 12 - g * 8), (x + 12 + g * 2, y - 14 - g * 8)], 'bread_l', 2)
                    x += 18
                else:
                    for i, t in enumerate(np.linspace(0, math.pi, 7)):
                        c.dot(x + 18 - 14 * math.cos(t), y - 7 - 9 * math.sin(t), 7.5 - abs(i - 3) * .9, 'bread' if i % 2 else 'bread_l')
                    x += 42
            shelf(c, sx - 3, ex + 3, y, 'wood', 6)
    for i in range(5):
        x = 120 + i * 196
        c.line([(x, 0), (x, 30)], 'ink', 2)
        c.dot(x, 40, 14, '#FFE9B0', 11)
    return c


def bd_florist():
    c, r = Cv('bd_florist', '#EEF3EE', 2), random.Random(3)
    for y in range(0, 320, 20):
        for x in range(-20 + (y // 20 % 2) * 20, 1024, 40):
            c.rect(x + 1, y + 1, x + 39, y + 19, pc(r.choice(['#F6F8F4', '#EFF4F0', '#F9F3F2']), r.uniform(.985, 1)))
    c.rect(0, 0, 1024, 20, '#8FB39A')
    for y in (112, 194):
        shelf(c, 0, 1024, y, 'wood_l', 7)
        x = 10
        while x < 1010:
            k = r.random()
            if k < .5:
                plant(c, x + 18, y, r.uniform(16, 23), r.choice(['#E7A08B', '#F6EFE4', '#9CC8EE', '#F4C868', '#C9B3E6']), r)
                x += 44
            else:
                cols = r.choice([['#F7B5C8', '#FADCE5'], ['#FBD84E', '#FFF1C2'], ['#B79CEB', '#D7C6F7'], ['#FFFFFF', '#F6EFE4'], ['#F29582', '#F7B9AA']])
                c.rect(x + 8, y - 26, x + 34, y, r.choice(['#C9D3DA', '#DDE4EA', '#E9C795']), 3)
                for i in range(24):
                    a, q = r.uniform(-1, 1), r.uniform(8, 34)
                    c.dot(x + 21 + math.sin(a) * q * .8, y - 26 - math.cos(a) * q, 5.2, r.choice(cols + ['#7FBF6B']))
                x += 46
    c.rect(0, 262, 1024, 320, '#BFD8C6')
    x = 6
    while x < 1010:                                            # 地上的花桶
        cols = r.choice([['#F29BB3', '#FADCE5'], ['#FAD257', '#FFF1C2'], ['#A98FE0', '#D7C6F7'], ['#FFFFFF', '#FBEDE6'], ['#E9695F', '#F29582'], ['#9DB9F0', '#C6D8FA']])
        c.poly([(x + 3, 272), (x + 49, 272), (x + 43, 318), (x + 9, 318)], r.choice(['#C6CEDA', '#8FB39A', '#E8DCCB']))
        for i in range(46):
            a, q = r.uniform(-1.05, 1.05), r.uniform(5, 52)
            c.dot(x + 26 + math.sin(a) * q * .72, 272 - math.cos(a) * q, 6, r.choice(cols + cols + ['#6DAE72']))
        x += 57
    for i in range(6):
        x = 90 + i * 172
        c.line([(x, 0), (x, 24)], 'ink', 2)
        for j in range(34):
            a = r.uniform(-1.4, 1.4)
            q = r.uniform(6, 34)
            c.dot(x + math.sin(a) * q, 30 + abs(math.cos(a)) * q * .9, 6, r.choice(['#7FBF6B', '#A6DA84', '#5AA566', '#F7B5C8']))
    return c


def bd_station():
    c, r = Cv('bd_station', '#E3EDF6', 2), random.Random(4)
    for x in range(0, 1024, 16):
        c.line([(x, 0), (x, 320)], '#CFE0F0', 1)
    for y in range(0, 320, 16):
        c.line([(0, y), (1024, y)], '#CFE0F0', 1)
    c.rect(0, 0, 1024, 24, 'sky_d')
    pal = ['#F29582', '#F4C868', '#9CC8EE', '#5F9FD8', '#C3E8D6', '#F6C6D6', '#CBB0EA', '#FFFDF6', '#3A4C78', '#7FBF6B']
    for j, sx in enumerate((14, 266, 518, 770)):
        ex = sx + 238
        c.rect(sx - 5, 40, ex + 5, 314, '#FBF9F4', 4)
        for i, y in enumerate((94, 148, 202, 256, 308)):
            c.rect(sx, y - 46, ex, y, '#DCE8F2')
            x, kind = sx + 5, (i + j) % 5
            while x < ex - 12:
                if kind == 0:
                    w = r.uniform(5, 9)
                    c.rect(x, y - r.uniform(32, 42), x + w, y, r.choice(pal))
                    x += w + 1
                elif kind == 1:
                    q = r.choice(pal)
                    c.rect(x, y - 34, x + 26, y, q, 2)
                    c.rect(x + 5, y - 27, x + 21, y - 18, '#FFFDF6', 1)
                    x += 30
                elif kind == 2:
                    c.rect(x, y - 18, x + 20, y, r.choice(['#C6CEDA', '#F0DDB2', '#BFE3D0']), 2)
                    for g in range(6):
                        c.line([(x + 3 + g * 3, y - 18), (x + 1 + g * 3.6, y - 40)], r.choice(pal), 2.2)
                    x += 26
                elif kind == 3:
                    for g in range(3):
                        c.rect(x, y - 10 - g * 11, x + 32, y - g * 11, r.choice(pal), 1)
                    x += 37
                else:
                    c.dot(x + 11, y - 13, 11, r.choice(pal), 13)
                    c.dot(x + 8, y - 18, 4, '#FFFFFF', 4, 150)
                    x += 26
            c.rect(sx - 3, y, ex + 3, y + 5, '#B9CADB')
    c.rect(392, 2, 632, 34, '#FFFDF6', 6)
    c.text(512, 18, '开学季 · 笔记本买三送一', 17, 'navy')
    return c


def bd_photo():
    c, r = Cv('bd_photo', '#7D6A72', 2), random.Random(5)
    for x in range(0, 1024, 32):
        c.rect(x, 0, x + 30, 320, pc('#86727A', r.uniform(.95, 1)))
    c.rect(0, 0, 1024, 20, '#5F4540')
    c.rect(330, 24, 700, 320, '#A9C4DE')                       # 摄影背景布
    c.grad('#D5E5F2', '#8FAFD2', 336, 28, 694, 290)
    for i in range(70):
        x, y = r.uniform(336, 694), r.uniform(28, 200)
        c.dot(x, y, r.uniform(8, 26), '#F7D3DF', a=46)
    c.poly([(336, 290), (694, 290), (730, 320), (300, 320)], '#8FAFD2')
    c.rect(326, 20, 704, 32, 'wood_d', 4)
    c.rect(486, 214, 544, 226, 'wood_l', 3)
    c.rect(492, 226, 498, 300, 'wood_d')
    c.rect(532, 226, 538, 300, 'wood_d')
    for x, s in ((292, 1), (738, -1)):                          # 柔光箱
        c.line([(x, 320), (x, 120)], 'ink', 5)
        c.poly([(x - 34, 60), (x + 34 , 74), (x + 34, 132), (x - 34, 146)] if s > 0 else [(x - 34, 74), (x + 34, 60), (x + 34, 146), (x - 34, 132)], '#FFF6DC')
        c.line([(x - 26, 320), (x, 250), (x + 26, 320)], 'ink', 5)
    c.rect(590, 170, 640, 204, 'ink', 5)                        # 相机
    c.dot(606, 187, 12, '#5A6080')
    c.dot(606, 187, 7, '#9CC8EE')
    c.line([(596, 318), (614, 204), (636, 318)], 'ink', 5)
    for bx in (24, 784):
        for i in range(8):
            x, y = bx + (i % 4) * 56, 46 + (i // 4) * 92
            c.rect(x, y, x + 46, y + 62, r.choice(['#C9A45C', '#FBF9F4', '#4A3A3A']), 2)
            c.rect(x + 5, y + 5, x + 41, y + 57, r.choice(['#F6C6D6', '#9CC8EE', '#F0DDB2', '#BFE3D0', '#D8CBE8']))
            c.dot(x + 23, y + 28, 7, '#5F4540')
            c.dot(x + 23, y + 50, 12, r.choice(['#3A4C78', '#FBF9F4', '#C94A66']), 14)
        c.rect(bx - 4, 236, bx + 222, 320, 'wood_d', 3)
        c.rect(bx, 232, bx + 218, 240, 'wood_l', 2)
    return c


# ---------------------------------------------------------------- 招牌
def signs():
    S = SIGN_SIZE
    out = np.tile(hf('#EDE6E2'), (S, S, 1)).astype(np.float32)

    def put(c):
        x, y, w, h = SIGN[c.name]
        out[y:y + h, x:x + w] = c.out()
    for f in (bd_cafe, bd_bakery, bd_florist, bd_station, bd_photo):
        put(f())
    for n, h in (('warm', '#FFEFD6'), ('mint', '#D6F0E2'), ('sky', '#DCECFA'), ('butter', '#FFE9B4'), ('paper', '#FFFBF2'), ('oak', '#D9B083')):
        x, y, w, h_ = SIGN['in_' + n]
        out[y - 1:y + h_ + 1, x - 4:x + w + 4] = hf(h)
    x, y, q, n = INK
    for name, i in PAINT_INDEX.items():
        j, k = divmod(i, n)
        out[y + j * q:y + (j + 1) * q, x + k * q:x + (k + 1) * q] = np.clip(hf(name) * np.linspace(1.04, .90, q)[:, None, None], 0, 1)

    c = Cv('sg_cafe', 'cafe_d')
    c.rect(6, 6, 1018, 106, None, 8, line='brass', lw=2)
    c.text(410, 55, '三点咖啡', 68, '#FFF1D2', True, .20, shadow='#17352F')
    c.text(800, 56, '3AM COFFEE', 33, 'brass', True, .07)
    cup(c, 110, 64, 25, '#FFF1D2', '#A8683E', True)
    c.dot(196, 40, 13, '#FBE16A')
    c.dot(203, 35, 11.5, 'cafe_d')
    put(c)

    c = Cv('sg_bakery', '#FFF4DA')
    c.rect(5, 5, 1019, 123, None, 12, line='wheat_d', lw=3.4)
    c.text(490, 50, '麦田面包房', 68, '#8A5638', False, .13, shadow='#F3DDAE')
    c.text(490, 104, 'WHEATFIELD BAKERY', 18, 'wheat_d', False, .30)
    wheat_ear(c, 126, 78, 26, 'wheat_d')
    wheat_ear(c, 92, 84, 22, 'wheat', -1)
    wheat_ear(c, 852, 78, 26, 'wheat_d', -1)
    wheat_ear(c, 886, 84, 22, 'wheat')
    loaf(c, 958, 94, 62, 40)
    put(c)

    c = Cv('sg_florist', '#FFFBF7')
    c.rect(5, 5, 1019, 123, None, 14, line='#EBA6B8', lw=3)
    c.text(430, 60, '四月花铺', 78, '#C75A7C', True, .20, shadow='#F8DCE4')
    c.text(796, 62, 'APRIL FLOWERS', 28, '#7FA88A', True, .08)
    for x, y, r_, q in ((96, 58, 36, 'sakura'), (150, 90, 20, '#FADCE5'), (52, 98, 15, '#F3B0C3'), (948, 100, 14, '#F3B0C3'), (978, 34, 18, 'sakura')):
        c.blossom(x, y, r_, q, rot=x)
    for x, y, a in ((132, 28, .6), (68, 22, -.7), (176, 62, 1.6)):
        c.poly([(x, y), (x + 9, y - 12), (x + 24 * math.cos(a), y - 24 * abs(math.sin(a)) - 10), (x + 12, y + 2)], '#8FC48A')
    put(c)

    c = Cv('sg_station', '#FBFDFF')
    for x in range(0, 1025, 20):
        c.line([(x, 0), (x, 120)], '#BFDCF3', 1.4)
    for y in range(0, 121, 20):
        c.line([(0, y), (1024, y)], '#BFDCF3', 1.4)
    c.rect(150, 14, 706, 106, '#FBFDFF', 10)
    c.text(428, 59, '蓝格子文具', 74, 'navy', False, .14)
    c.text(846, 60, 'BLUE GRID', 34, 'sky_d', False, .05)
    c.poly([(26, 78), (98, 26), (110, 42), (38, 94)], 'wheat')
    c.poly([(98, 26), (110, 42), (128, 14)], '#F6D9C4')
    c.poly([(119, 23), (123, 29), (128, 14)], 'navy')
    c.poly([(26, 78), (38, 94), (26, 102), (15, 87)], 'coral')
    put(c)

    c = Cv('sg_photo', '#4A3B49')
    c.rect(6, 6, 890, 122, None, 8, line='brass', lw=2)
    c.text(400, 60, '晴日照相馆', 72, '#FFF1DA', True, .16, shadow='#2F2433')
    c.text(738, 62, 'SUNNY PHOTO', 25, 'brass', True, .06)
    c.dot(84, 62, 20, 'sun')
    for i in range(10):
        a = i * math.tau / 10
        c.line([(84 + 27 * math.cos(a), 62 + 27 * math.sin(a)), (84 + 37 * math.cos(a), 62 + 37 * math.sin(a))], 'sun', 4.5)
    put(c)

    # 「三点」钟形招牌
    c = Cv('cl_3am', 'cafe_d', 4)
    c.dot(128, 128, 122, 'brass')
    c.dot(128, 128, 112, 'cafe_d')
    c.dot(128, 128, 104, '#FFF6DF')
    for i in range(12):
        a = i * math.tau / 12
        r0 = 80 if i % 3 == 0 else 88
        c.line([(128 + r0 * math.sin(a), 128 - r0 * math.cos(a)), (128 + 97 * math.sin(a), 128 - 97 * math.cos(a))], 'cafe', 9 if i % 3 == 0 else 5)
    c.line([(128, 128), (128, 52)], 'cafe_d', 8)
    c.line([(128, 128), (182, 128)], 'cafe_d', 11)
    c.dot(128, 128, 11, 'brass')
    c.text(128, 176, '3AM', 34, '#B07A3C', True, .06)
    c.dot(90, 92, 15, '#F4C868')
    c.dot(97, 87, 13, '#FFF6DF')
    put(c)
    # 钟柱表盘
    c = Cv('dial', '#3F6660', 4)
    c.dot(128, 128, 124, 'brass')
    c.dot(128, 128, 114, '#2E514C')
    c.dot(128, 128, 110, '#FFF8E6')
    c.ring(128, 128, 100, '#8C8A80', 1.6)
    c.ring(128, 128, 70, '#C9BFA6', 1.4)
    for i in range(60):
        a = i * math.tau / 60
        c.line([(128 + (94 if i % 5 else 91) * math.sin(a), 128 - (94 if i % 5 else 91) * math.cos(a)), (128 + 100 * math.sin(a), 128 - 100 * math.cos(a))], 'ink', 1.6 if i % 5 else 4)
    for i, t in enumerate(['XII', 'I', 'II', 'III', 'IV', 'V', 'VI', 'VII', 'VIII', 'IX', 'X', 'XI']):
        a = i * math.tau / 12
        c.text(128 + 81 * math.sin(a), 128 - 81 * math.cos(a), t, 19, 'ink', True, -.04)
    c.blossom(128, 164, 13, 'sakura')
    c.text(128, 92, '镜原', 15, '#8A7A5C', True, .1)
    put(c)
    c = Cv('bl_bakery', '#FFF4DA')
    c.rect(8, 8, 248, 248, None, 40, line='wheat_d', lw=5)
    loaf(c, 128, 142, 168, 96)
    c.text(128, 200, '新鲜出炉', 42, '#8A5638', sp=.05)
    put(c)
    c = Cv('bl_florist', '#FFFBF7')
    c.rect(8, 8, 248, 248, None, 120, line='#EBA6B8', lw=5)
    c.blossom(128, 104, 62, 'sakura')
    c.text(128, 194, '四月花铺', 32, '#C75A7C', True, .06)
    put(c)
    c = Cv('v_photo', '#4A3B49')
    c.rect(6, 6, 122, 506, None, 8, line='brass', lw=3)
    c.dot(64, 60, 21, 'sun')
    for i in range(10):
        a = i * math.tau / 10
        c.line([(64 + 28 * math.cos(a), 60 + 28 * math.sin(a)), (64 + 38 * math.cos(a), 60 + 38 * math.sin(a))], 'sun', 5)
    c.vtext(64, 112, 492, '晴日照相馆', 66, '#FFF1DA', True, '#2F2433')
    put(c)
    c = Cv('v_station', 'sky')
    c.rect(6, 6, 122, 506, None, 12, line='white', lw=5)
    c.vtext(64, 24, 440, '蓝格子文具', 66, 'white', False, 'sky_d')
    c.poly([(30, 470), (84, 452), (90, 466), (36, 484)], 'wheat')
    c.poly([(84, 452), (90, 466), (104, 452)], '#F6D9C4')
    put(c)

    def menu(name, title, rows, bg, tc, fc='#FFF6E2', rim='wood'):
        c = Cv(name, rim)
        c.rect(8, 8, 184, 248, bg, 6)
        c.text(96, 36, title, 27, tc, sp=.05)
        c.line([(24, 58), (168, 58)], tc, 2)
        for i, (a, b) in enumerate(rows):
            y = 84 + i * (150 / max(4, len(rows)))
            if b:
                c.text(22, y, a, 20, fc, anchor='l')
                c.text(170, y, b, 18, tc, anchor='r')
            else:
                c.text(96, y, a, 20, fc)
        return c
    c = menu('mn_cafe', '今日咖啡', [('拿铁', '1800'), ('手冲', '2200'), ('樱花拿铁', '2400'), ('三点特调', '3000')], '#35524B', '#F4C868')
    cup(c, 96, 228, 11, '#FFF6E2')
    put(c)
    c = menu('mn_bakery', '今日出炉', [('可颂', '600'), ('菠萝包', '450'), ('红豆面包', '400'), ('麦田吐司', '900')], '#6A4A3E', '#FBE5AA')
    loaf(c, 96, 238, 44, 22)
    put(c)
    c = menu('mn_florist', '四月花单', [('郁金香', '300'), ('洋牡丹', '1800'), ('勿忘我', '900'), ('花束可预订', '')], '#FFFBF7', '#C75A7C', '#5A6080', '#8FB39A')
    c.blossom(40, 226, 13)
    c.blossom(152, 226, 13)
    put(c)
    c = menu('mn_photo', '拍照价目', [('证件照', '2000'), ('入学照', '4800'), ('全家福', '9800'), ('立等可取', '')], '#FFF6E2', '#8E4350', '#4A3B49', 'wood_d')
    put(c)

    c = Cv('notice', '#DDB98C')                                 # 布告栏
    r = random.Random(9)
    for i in range(300):
        c.dot(r.uniform(0, 384), r.uniform(0, 256), r.uniform(1, 2.4), '#CFA777')
    c.rect(14, 16, 150, 182, '#FFF3F6', 2)
    c.text(82, 40, '樱花季', 27, '#C75A7C', sp=.08)
    c.text(82, 68, '夜间点灯', 22, '#5A6080')
    c.blossom(48, 108, 20)
    c.blossom(112, 114, 25, '#F3B0C3')
    c.text(82, 152, '4月1日—15日', 16, '#5A6080')
    c.text(82, 170, '18:00—22:00', 14, '#767A92')
    c.rect(162, 24, 268, 164, '#FFFDF6', 2)
    c.text(215, 44, '寻猫启事', 20, '#DB5A55')
    c.dot(215, 92, 25, '#F3B36F')
    for s in (-1, 1):
        c.poly([(215 + s * 22, 82), (215 + s * 21, 56), (215 + s * 5, 70)], '#F3B36F')
        c.dot(215 + s * 9, 90, 3, 'ink', 4)
    c.text(215, 132, '橘猫 年糕', 16, '#5A6080')
    c.text(215, 150, '爱去咖啡馆后院', 11.5, '#767A92')
    c.rect(280, 16, 372, 134, '#E3F1FA', 2)
    c.text(326, 38, '花筏渠', 20, 'sky_d')
    c.text(326, 62, '清扫志愿者', 15, '#5A6080')
    c.text(326, 84, '周六 8:00', 15, '#5A6080')
    c.line([(292, 106), (310, 98), (328, 106), (346, 98), (362, 106)], 'sky_d', 3)
    c.rect(172, 178, 372, 242, '#FFF1C2', 2)
    c.text(272, 198, '共生计划 第一期', 18, '#33685A')
    c.text(272, 222, '欢迎 AI 新同学', 17, '#5A6080')
    c.rect(20, 194, 156, 240, '#EAF5EC', 2)
    c.text(88, 217, '请勿投喂鸭子', 17, '#4F9263')
    for x, y in ((82, 18), (215, 27), (326, 19), (272, 181), (88, 197)):
        c.dot(x, y, 4, 'red')
    put(c)
    c = Cv('parksign', '#4F9263')
    c.rect(8, 8, 376, 184, None, 14, line='#FFF6E2', lw=4)
    c.text(192, 78, '樱见公园', 66, '#FFFDF6', sp=.1)
    c.text(192, 134, 'SAKURAMI PARK', 27, '#DDF0C4', sp=.12)
    c.blossom(42, 42, 17)
    c.blossom(344, 40, 13)
    put(c)
    for n, t in (('pl_a', '初见桥'), ('pl_b', '听钟桥'), ('pl_c', '晚樱桥')):
        c = Cv(n, '#6E6A80')
        c.rect(3, 3, 125, 61, None, 4, line='brass', lw=2)
        c.text(64, 31, t, 33, '#FFF1D2', True, .06)
        put(c)
    c = Cv('lens', '#3C4158', 4)
    for rr, q in ((62, '#2B2E3C'), (52, '#5A6080'), (44, '#2B385C'), (34, '#3A5C98'), (22, '#5F9FD8')):
        c.dot(64, 64, rr, q)
    c.dot(48, 46, 11, '#DCEBFA')
    c.dot(80, 80, 6, '#9CC8EE')
    put(c)
    for n, t, e, q in (('st_sakura', '樱花道', 'SAKURA AVE.', '#C75A7C'), ('st_school', '潜川学园', 'QIANCHUAN ACADEMY', '#3A5C98'), ('st_canal', '花筏渠', 'PETAL CANAL', '#2F7D86')):
        c = Cv(n, q)
        c.rect(4, 4, 316, 92, None, 10, line='white', lw=3)
        c.text(146 if n == 'st_school' else 160, 38, t, 42, 'white', sp=.12 if len(t) < 4 else .04)
        c.text(146 if n == 'st_school' else 160, 74, e, 16, '#FFF6E2', sp=.08)
        if n == 'st_school':
            c.poly([(286, 22), (304, 46), (293, 46), (293, 74), (279, 74), (279, 46), (268, 46)], 'white')
        put(c)
    for n in ('books', 'goods'):
        c, x = Cv(n, '#B9CADB'), 2
        r = random.Random(17 if n == 'books' else 18)
        pal = ['#F29582', '#F4C868', '#9CC8EE', '#5F9FD8', '#C3E8D6', '#F6C6D6', '#CBB0EA', '#FFFDF6', '#3A4C78', '#7FBF6B']
        while x < 632:
            w = r.uniform(12, 24) if n == 'books' else r.uniform(34, 56)
            h, q = r.uniform(66, 90), r.choice(pal)
            c.rect(x, 96 - h, x + w, 96, q, 2)
            c.rect(x + w * .2, 96 - h * .82, x + w * .8, 96 - h * .55, pc(q, 1.3) if q != '#FFFDF6' else '#9CC8EE', 1)
            x += w + 1.5
        put(c)
    c = Cv('open', '#FFF6E2')
    c.rect(4, 4, 156, 76, None, 8, line='wood_d', lw=3)
    c.text(80, 38, '营业中', 42, '#C75A4E', sp=.06)
    put(c)
    c = Cv('number', '#3A5C98')
    c.rect(3, 3, 93, 61, None, 5, line='white', lw=2)
    c.text(48, 20, '樱花道', 17, 'white')
    c.text(48, 44, '7-12', 23, 'white')
    put(c)
    c = Cv('slogan', 'cafe')
    c.text(192, 38, '凌晨三点，也有人醒着。', 30, '#FFF1D2', True)
    c.text(192, 74, 'OPEN TILL THE LAST LIGHT', 15, 'brass', True, .1)
    put(c)
    c = Cv('cafe_win', '#FFF6E2')
    c.rect(5, 5, 507, 123, None, 10, line='#EBA6B8', lw=4)
    c.text(300, 46, '樱花季限定', 40, '#C75A7C', sp=.06)
    c.text(300, 94, '樱花拿铁 2400', 32, '#33685A')
    cup(c, 78, 76, 32, '#F6C6D6', '#FBE3E9', True)
    put(c)
    c = Cv('bakery_win', '#C96F4F')
    c.rect(5, 5, 507, 123, None, 10, line='#FFF1D2', lw=4)
    c.text(256, 46, '刚出炉！趁热吃', 42, '#FFF4DA', sp=.03)
    c.text(256, 96, '可颂 · 法棍 · 菠萝包', 30, '#FBE5AA')
    put(c)
    c = Cv('terrace', 'cafe_d')
    c.rect(6, 6, 378, 122, None, 8, line='brass', lw=2.5)
    c.text(192, 46, '花园座位', 44, '#FFF1D2', True, .14)
    c.text(192, 94, 'GARDEN SEATS', 22, 'brass', True, .16)
    put(c)
    for n, t, q in (('tag_a', '可颂 600', '#8A5638'), ('tag_b', '菠萝包 450', '#8A5638'), ('tag_c', '法棍 700', '#8A5638'), ('tag_d', '吐司 900', '#8A5638')):
        c = Cv(n, '#FFFDF6')
        c.rect(3, 3, 157, 93, None, 6, line='wheat_d', lw=3)
        c.text(80, 46, t, 27, q)
        put(c)
    c = Cv('tactile', '#8A5638')
    c.text(64, 31, '推 PUSH', 24, '#FFF4DA')
    put(c)

    # ---------------------------------------------------------- 照片 16 张
    def ph(i, f):
        c = Cv(f'ph{i}', 'white', 4)
        f(c)
        c.rect(0, 0, 127.6, 159.6, None, line=['#FBF9F4', '#C9A45C', '#5F4540', '#FBF9F4'][i % 4], lw=8)
        put(c)

    def sky(c, a='#8EC5F0', b='#E8F4FB', h=160):
        c.grad(a, b, 0, 0, 128, h)

    def tree(c, x, y, s, q=('#F6C6D6', '#FADCE5', '#EFA9C0')):
        c.line([(x, y), (x + s * .05, y - s * .7), (x - s * .3, y - s * 1.1)], 'bark', s * .13)
        r = random.Random(int(x * 7 + y))
        for i in range(26):
            a, d = r.uniform(0, 6.28), math.sqrt(r.random()) * s * .72
            c.dot(x + d * math.cos(a), y - s * 1.25 + d * .62 * math.sin(a), s * .2, q[i % 3])

    def person(c, x, y, s, hair, top, skirt='navy'):
        c.poly([(x - s * .34, y), (x + s * .34, y), (x + s * .22, y - s * .8), (x - s * .22, y - s * .8)], top)
        c.poly([(x - s * .4, y), (x + s * .4, y), (x + s * .26, y - s * .28), (x - s * .26, y - s * .28)], skirt)
        c.dot(x, y - s * 1.1, s * .33, hair)
        c.dot(x, y - s * 1.04, s * .25, 'skin')
        c.poly([(x - s * .3, y - s * 1.08), (x + s * .3, y - s * 1.08), (x + s * .2, y - s * 1.38), (x - s * .2, y - s * 1.38)], hair)

    ph(0, lambda c: (sky(c), c.rect(0, 118, 128, 160, '#A9D67E'), tree(c, 64, 122, 58)))
    ph(1, lambda c: (sky(c, '#2B4C86', '#5FA8D0'), c.dot(66, 92, 40, '#24406E', 20), c.poly([(102, 92), (122, 70), (120, 104)], '#24406E'), c.dot(40, 88, 2.4, 'white'), [c.dot(20 + i * 17, 34 + (i * 37) % 26, 1.8, '#BFE4F5') for i in range(6)]))
    ph(2, lambda c: (sky(c, '#F7A77E', '#FFE6B0'), c.dot(64, 88, 20, '#FFF3C8'), c.rect(0, 100, 128, 160, '#5F7FB0'), c.rect(50, 104, 78, 158, '#FFD79A', a=150)))
    ph(3, lambda c: (sky(c), c.rect(0, 122, 128, 160, '#E4DAD2'), c.rect(18, 66, 34, 126, '#CBA79A'), c.rect(94, 66, 110, 126, '#CBA79A'), c.rect(14, 60, 38, 68, '#EFE4DA'), c.rect(90, 60, 114, 68, '#EFE4DA'), tree(c, 20, 70, 26), tree(c, 108, 70, 26)))
    ph(4, lambda c: (sky(c, '#F9DDE6', '#FFF6F2'), person(c, 46, 146, 46, '#6F4A3A', 'white'), person(c, 84, 146, 44, '#3A4C78', '#F6C6D6', '#5A6080')))
    ph(5, lambda c: (sky(c, '#C9DDF0', '#EFF6FB'), person(c, 64, 150, 64, '#E9E4F0', 'white', '#3A5C98')))
    ph(6, lambda c: (sky(c, '#BFE0D0', '#F2F8EA'), c.dot(64, 112, 34, '#F3B36F', 38), c.dot(64, 70, 26, '#F3B36F'), [c.poly([(64 + s * 24, 62), (64 + s * 23, 34), (64 + s * 5, 48)], '#F3B36F') for s in (-1, 1)], [c.dot(64 + s * 10, 70, 3.4, 'ink', 5) for s in (-1, 1)]))
    ph(7, lambda c: (sky(c), c.rect(0, 112, 128, 160, '#8FD0DE'), c.dot(64, 124, 52, '#DAD4D0', 40), c.dot(64, 130, 38, '#8FD0DE', 32), c.rect(0, 128, 128, 160, '#8FD0DE'), tree(c, 16, 104, 30)))
    ph(8, lambda c: (sky(c, '#3A4C78', '#8E7FC0'), [c.dot((i * 53) % 128, (i * 31) % 84, 1.3, 'white') for i in range(22)], c.rect(20, 78, 60, 160, '#2B385C'), c.rect(66, 58, 104, 160, '#33426C'), [c.rect(26 + (i % 3) * 11, 86 + (i // 3) * 16, 32 + (i % 3) * 11, 94 + (i // 3) * 16, '#FFE7A6') for i in range(12)]))
    ph(9, lambda c: (sky(c, '#FFF1D2', '#FFE1C8'), person(c, 40, 148, 42, '#8E4350', '#C3E8D6'), person(c, 88, 148, 46, '#2B2E3C', '#F4C868'), person(c, 64, 154, 30, '#B07A3C', '#F29582')))
    ph(10, lambda c: (sky(c), c.poly([(0, 118), (44, 52), (84, 112), (102, 84), (128, 118)], '#8FB0D8'), c.poly([(33, 70), (44, 52), (56, 71), (45, 78)], 'white'), c.rect(0, 116, 128, 160, '#A9D67E')))
    ph(11, lambda c: (c.rect(0, 0, 128, 160, '#F7ECD9'), c.dot(64, 80, 44, '#FFFDF6'), c.ring(64, 80, 44, 'brass', 5), c.line([(64, 80), (64, 48)], 'ink', 4), c.line([(64, 80), (88, 80)], 'ink', 5)))
    ph(12, lambda c: (sky(c, '#CFE6F5', '#FFF6F2'), tree(c, 30, 160, 60), tree(c, 104, 160, 54), c.poly([(44, 160), (84, 160), (68, 92), (60, 92)], '#E9E0D8')))
    ph(13, lambda c: (sky(c, '#E1ECF8', '#FFFDF6'), person(c, 64, 150, 60, '#3A4C78', '#9CC8EE', '#3A4C78')))
    ph(14, lambda c: (sky(c, '#F6C6D6', '#FFF6F2'), [c.blossom(20 + (i * 47) % 92, 24 + (i * 29) % 116, 12 + i % 4 * 3, ['#FFFDF6', '#EF9DB4'][i % 2]) for i in range(9)]))
    ph(15, lambda c: (sky(c, '#DCEBD6', '#FFFDF6'), c.rect(26, 92, 102, 100, 'wood'), c.rect(32, 100, 38, 140, 'wood_d'), c.rect(90, 100, 96, 140, 'wood_d'), cup(c, 52, 84, 9), cup(c, 78, 84, 9, '#F6C6D6')))

    # 海报 6 张
    def po(i, bg, f):
        c = Cv(f'po{i}', bg)
        f(c)
        put(c)
    po(0, '#33685A', lambda c: (c.text(80, 42, '共生计划', 33, '#FFF1D2', sp=.03), c.text(80, 76, '第一期', 25, '#3FBF7F'), c.ring(62, 128, 25, '#FFF1D2', 4), c.ring(98, 128, 25, '#3FBF7F', 4), c.text(80, 184, '欢迎 AI 新同学', 18, '#FFF1D2'), c.text(80, 206, '潜川学园', 14, '#C3E8D6')))
    po(1, '#F9DDE6', lambda c: ([c.blossom(24 + (i * 61) % 118, 98 + (i * 37) % 84, 11 + i % 3 * 5, ['#FFFDF6', '#EF9DB4', '#F6C6D6'][i % 3]) for i in range(11)], c.text(80, 40, '樱花祭', 41, '#B9577A', True), c.text(80, 74, '4月12日 花筏渠', 17, '#6E5490'), c.text(80, 208, '灯笼 · 夜市 · 演奏', 14, '#6E5490')))
    po(2, '#2B385C', lambda c: (c.dot(80, 116, 50, '#1C2542'), c.ring(80, 116, 38, '#46568C', 1.5), c.ring(80, 116, 28, '#46568C', 1.5), c.dot(80, 116, 16, '#F29582'), c.dot(80, 116, 3.4, '#FFF1D2'), c.text(80, 36, '深海来信', 31, '#D3E8F8', True), c.text(80, 192, '新唱片 四月发行', 16, '#9CC8EE')))
    po(3, '#FFF1C2', lambda c: (c.poly([(26, 100), (78, 112), (78, 160), (26, 148)], '#FFFDF6'), c.poly([(134, 100), (82, 112), (82, 160), (134, 148)], '#F7ECD9'), [c.line([(34, 112 + i * 9), (70, 120 + i * 9)], '#B4ADB8', 2) for i in range(4)], [c.line([(126, 112 + i * 9), (90, 120 + i * 9)], '#B4ADB8', 2) for i in range(4)], c.text(80, 44, '读书会', 40, '#8A5638', True), c.text(80, 76, '每周三 放学后', 17, '#A9563F'), c.text(80, 194, '三点咖啡 二楼', 17, '#33685A')))
    po(4, '#3A4C78', lambda c: ([c.dot((i * 47) % 160, (i * 29) % 92, 1.5, '#FFF1D2') for i in range(26)], [(c.line([(30 + i * 34, 60), (30 + i * 34, 86)], '#C9BFA6', 1.5), c.dot(30 + i * 34, 102, 13, '#F7B36A', 17), c.dot(30 + i * 34, 102, 7, '#FFE9B0', 11)) for i in range(4)], c.text(80, 38, '夜樱点灯', 32, '#F9C3D3', True), c.text(80, 158, '4月1日—15日', 18, '#FFF1D2'), c.text(80, 184, '18:00—22:00', 17, '#D3E8F8')))
    po(5, '#D3E8F8', lambda c: (c.poly([(38, 150), (112, 76), (128, 92), (54, 166)], 'wheat'), c.poly([(112, 76), (128, 92), (136, 66)], '#F6D9C4'), c.poly([(38, 150), (54, 166), (30, 174)], 'coral'), c.text(80, 38, '开学季', 41, 'navy'), c.text(80, 200, '文具全场八折', 20, 'sky_d')))
    return out
