# -*- coding: utf-8 -*-
"""像素画：机台屏幕、LED 牌、像素壁画。全部低分辨率逐格画，再用最近邻放大。"""
import math
import random

from PIL import Image, ImageDraw

from paint import font, mix, note, rgb, tone

MG, CY, YL, VI, GR, OR = '#FF3EA5', '#23E0F0', '#FFD54A', '#8C5BFF', '#53E08C', '#FF8A3C'
DK, DK2, DK3, WH = '#140E2C', '#2A1E52', '#43328A', '#F6F3FF'


class Px:
    def __init__(s, w, h, bg=DK):
        s.w, s.h = w, h
        s.im = Image.new('RGB', (w, h), rgb(bg))
        s.d = ImageDraw.Draw(s.im)
        s.d.fontmode = '1'

    def r(s, x, y, w, h, c):
        if w > 0 and h > 0:
            s.d.rectangle([x, y, x + w - 1, y + h - 1], fill=rgb(c))

    def dot(s, x, y, c):
        if 0 <= x < s.w and 0 <= y < s.h:
            s.im.putpixel((int(x), int(y)), tuple(rgb(c)))

    def ln(s, x0, y0, x1, y1, c, w=1):
        s.d.line([x0, y0, x1, y1], fill=rgb(c), width=w)

    def el(s, cx, cy, rx, ry, c):
        s.d.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], fill=rgb(c))

    def ring(s, cx, cy, r, c, w=1):
        s.d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=rgb(c), width=w)

    def pg(s, pts, c):
        s.d.polygon(pts, fill=rgb(c))

    def bands(s, y0, y1, cols):
        n = len(cols)
        for i, c in enumerate(cols):
            a, b = y0 + (y1 - y0) * i // n, y0 + (y1 - y0) * (i + 1) // n
            s.r(0, a, s.w, b - a, c)

    def sp(s, x, y, rows, pal, flip=False, k=1):
        for j, row in enumerate(rows):
            for i, ch in enumerate(row[::-1] if flip else row):
                if ch != '.' and ch != ' ':
                    s.r(x + i * k, y + j * k, k, k, pal[ch])

    def t(s, x, y, txt, c, size=12, a='lt', sh=None):
        note('pixel', txt)
        f = font('pixel', size)
        if sh:
            s.d.text((x + 1, y + 1), txt, fill=rgb(sh), font=f, anchor=a)
        s.d.text((x, y), txt, fill=rgb(c), font=f, anchor=a)


WHALE = ['......bb........', '.....b..b.......', '......b.........', '...aaaaaa....a.a', '..aaaaaaaaa..aaa', '.aaaaaaaaaaa..a.', '.ae.aaaaaaaaaaa.', '.aaaaaaaaaaaaa..', '..wwwwwwwaaaa...', '...wwwwwwwa.....']
HEART = ['.aa.aa.', 'abaaaaa', 'aaaaaaa', '.aaaaa.', '..aaa..', '...a...']
STAR = ['...a...', '..aba..', 'aabbbaa', '.abbba.', '.aabaa.', 'aa...aa']
GLITCH = ['..a....a..', '...aaaa...', '.aawaawaa.', 'aaawaawaaa', 'a.aaaaaa.a', 'a.a.bb.a.a', '...a..a...', '..aa..aa..']
GLITCH2 = ['a..aaaa..a', 'aaawaawaaa', '.aawaawaa.', '..aaaaaa..', '.ab.aa.ba.', 'a..b..b..a', '..a....a..']
SHIP = ['.....a.....', '....aba....', '....aba....', '...abbba...', '.c.abbba.c.', '.caabbbaac.', 'aaaabbbaaaa', 'aa.dabad.aa', 'a...e.e...a']
BOX = ['aaaaaaa', 'aabbbaa', 'aaabaaa', 'cccbccc', 'aaabaaa', 'aaabaaa']
PALM = ['..aa...aa..', '.aaaa.aaaa.', 'aa..aaa..aa', 'a.aaabaaa.a', '.aa..b..aa.', '.a...b...a.', '.....b.....', '....b......', '....b......', '....b......', '...bb......', '...bb......']


def whale(p, x, y, k=1, body='#4F8FE8', flip=False):
    p.sp(x, y, WHALE, {'a': body, 'b': '#BDEBFF', 'w': '#E8F6FF', 'e': '#1B1436'}, flip, k)


def skyline(p, y, seed, cols, h=(8, 26), w=(6, 14), win=YL):
    rg = random.Random(seed)
    x = -2
    while x < p.w:
        a, b = rg.randint(*w), rg.randint(*h)
        c = rg.choice(cols)
        p.r(x, y - b, a, b, c)
        if rg.random() < .4:
            p.r(x + a // 2, y - b - 4, 1, 4, c)
        for j in range(2, b - 2, 3):
            for i in range(1, a - 2, 3):
                if rg.random() < .45:
                    p.r(x + i, y - b + j, 1, 1, win if rg.random() < .75 else CY)
        x += a + (1 if rg.random() < .3 else 0)


def sun(p, x, y, r, c0='#FFE07A', c1='#FF5A9A', bg='#C7418F'):
    for j in range(-r, r + 1):
        w = int(math.sqrt(max(0, r * r - j * j)))
        t = (j + r) / (2 * r)
        p.r(x - w, y + j, 2 * w, 1, mix(c0, c1, t))
    for i in range(5):
        p.r(x - r, y + 1 + i * (r // 5), 2 * r + 1, 1 + i // 2, bg)


def bot(p, x, y, c1, c2, flip=False, pose=0):
    """格斗机器人，脚底中心在 (x,y)，朝右。"""
    s = -1 if flip else 1

    def R(a, b, w, h, c):
        p.r(x + a if s > 0 else x - a - w, y - b, w, h, c)
    d = tone(c1, -.14)
    R(-9, 12, 6, 12, d)
    R(-11, 2, 9, 2, '#1B1436')
    R(2, 12, 6, 8, c1)
    R(5, 7, 6, 7, c1)
    R(4, 2, 10, 2, '#1B1436')
    R(-8, 27, 15, 16, c1)
    R(-8, 27, 15, 3, tone(c1, .10))
    R(-5, 23, 8, 6, c2)
    R(-3, 21, 4, 2, WH)
    R(-8, 13, 15, 2, '#1B1436')
    R(-6, 40, 12, 11, c1)
    R(-6, 40, 12, 2, tone(c1, .12))
    R(-1, 36, 8, 4, '#1B1436')
    R(1, 35, 2, 2, c2)
    R(5, 35, 2, 2, c2)
    R(-2, 44, 2, 4, c2)
    if pose == 0:
        R(6, 25, 10, 5, d)
        R(15, 27, 7, 8, c2)
        R(-14, 24, 7, 5, d)
        R(-16, 28, 6, 7, c2)
    else:
        R(6, 26, 7, 5, d)
        R(10, 32, 6, 8, c2)
        R(-13, 22, 6, 9, d)
        R(-14, 15, 6, 6, c2)


def fight(two=False):
    p = Px(120, 90, '#2A1458')
    p.bands(0, 58, ['#22104E', '#3A1768', '#5E1F80', '#8E2C8C', '#C7418F', '#F0668E', '#FF9A84'])
    sun(p, 60, 46, 17, bg='#F0668E')
    skyline(p, 60, 5, ['#2A1A5C', '#352070', '#231450'], (10, 34), (8, 15))
    p.r(0, 60, 120, 30, '#1D1244')
    for i in range(-9, 10):
        p.ln(60 + i * 7, 60, 60 + i * 22, 90, '#A03CC8')
    for y in (60, 63, 67, 73, 81):
        p.r(0, y, 120, 1, '#D04CD8')
    bot(p, 34, 84, '#3C8CF0', '#FFE07A')
    bot(p, 88, 84, '#F0508C', '#7CF0F0', True, 1)
    for i in range(7):
        p.el(60 + i * 2, 60, 6 - i // 2, 5 - i // 2, ('#23E0F0', '#8CF4FF', '#FFFFFF')[min(2, i // 2)])
    for i in range(5):
        p.r(48 - i * 4, 58 + (i * 5) % 6, 3, 1, '#8CF4FF')
    for x, w, c, f in ((4, 42, '#FFD54A', .9), (74, 42, '#FFD54A', .55)):
        p.r(x - 1, 5, w + 2, 7, WH)
        p.r(x, 6, w, 5, '#5A1A3C')
        k = int(w * f)
        p.r(x + (w - k if x < 60 else 0), 6, k, 5, c)
        p.r(x + (w - k if x < 60 else 0), 6, k, 2, '#FFF0A8')
    p.r(50, 3, 20, 14, DK)
    p.t(60, 11, '47', YL, a='mm')
    p.t(4, 14, '阿核', WH, sh=DK)
    p.t(117, 14, '小显', WH, a='rt', sh=DK)
    p.t(60, 27, '连击 x12', MG, a='mm', sh=WH)
    return p.im


def race(k=0):
    p = Px(128, 76, '#2A1458')
    H = 38
    p.bands(0, H, ['#3B2A8C', '#6A3AA0', '#B04CA6', '#F0709A', '#FFA078', '#FFD08A'])
    sun(p, 88 if k else 42, 28, 11, bg='#FFA078')
    p.r(0, H - 5, 128, 6, '#3E9CD8')
    for i in range(16):
        p.r((i * 37) % 128, H - 4 + i % 4, 5, 1, '#BDEBFF')
    p.pg([(0, H), (128, H), (128, 76), (0, 76)], '#E8C078')
    for y in range(H, 76):
        t = (y - H) / (76 - H)
        cx = 64 + (1 - t) ** 2 * (14 if k else -14)
        w = 5 + t * 72
        st = int(12 / (t + .12)) % 2
        p.r(int(cx - w - 2 - t * 5), y, int(2 * w + 4 + t * 10), 1, WH if st else '#F0508C')
        p.r(int(cx - w), y, int(2 * w), 1, '#4A4468' if st else '#433D60')
        if st:
            p.r(int(cx - .6 - t * 1.6), y, int(1 + t * 4), 1, WH)
    for x, y, q in ((6, 22, 2), (104, 20, 2), (30, 30, 1), (92, 31, 1)):
        p.sp(x, y, PALM, {'a': '#2F9A74', 'b': '#8A5A3A'}, False, q)
    cx, cy = (58, 56) if k else (66, 56)
    c = '#23B8E8' if k else '#F0384C'
    p.r(cx - 13, cy + 4, 27, 9, c)
    p.r(cx - 9, cy - 1, 19, 6, tone(c, -.08))
    p.r(cx - 7, cy, 15, 4, '#1B1436')
    p.r(cx - 13, cy + 5, 27, 2, tone(c, .12))
    p.r(cx - 12, cy + 7, 6, 3, '#FFE07A')
    p.r(cx + 7, cy + 7, 6, 3, '#FFE07A')
    p.r(cx - 3, cy + 8, 7, 3, WH)
    p.r(cx - 12, cy + 13, 6, 3, '#17122C')
    p.r(cx + 7, cy + 13, 6, 3, '#17122C')
    p.t(3, 2, '第2名' if not k else '第1名', YL, sh=DK)
    p.t(125, 2, '1:28', WH, a='rt', sh=DK)
    p.r(97, 60, 29, 14, DK)
    p.t(124, 67, '188', CY, a='rm')
    return p.im


def ring():
    p = Px(112, 112, '#1A0E3C')
    m = 56
    for i, c in enumerate(('#241452', '#2E1968', '#24124C')):
        p.el(m, m, 52 - i * 13, 52 - i * 13, c)
    p.ring(m, m, 46, '#23E0F0', 2)
    p.ring(m, m, 30, '#8C5BFF', 1)
    for i in range(8):
        a = math.tau * (i + .5) / 8
        p.ln(m + math.cos(a) * 14, m + math.sin(a) * 14, m + math.cos(a) * 46, m + math.sin(a) * 46, '#5A3AA8')
        p.el(int(m + math.cos(a) * 46), int(m + math.sin(a) * 46), 3, 3, WH)
    for i, (q, r, c) in enumerate(((0, 38, MG), (2, 27, YL), (3, 40, MG), (5, 33, CY), (6, 22, MG))):
        a = math.tau * (q + .5) / 8
        x, y = int(m + math.cos(a) * r), int(m + math.sin(a) * r)
        p.el(x, y, 6, 6, c)
        p.el(x, y, 3, 3, WH)
    p.sp(m - 10, m - 26, STAR, {'a': YL, 'b': '#FFF6C8'}, k=3)
    p.t(m, m + 1, 'COMBO', CY, a='mm', sh=DK)
    p.t(m, m + 15, '128', YL, 24, 'mm', sh=MG)
    p.t(m, m + 32, '完美!', MG, a='mm', sh=WH)
    return p.im


def shooter():
    p = Px(84, 108, '#0C0A26')
    rg = random.Random(3)
    for i in range(70):
        p.dot(rg.randrange(84), rg.randrange(108), rg.choice(['#5A5AA8', WH, '#8CF4FF', '#7A3AA8']))
    p.el(70, 30, 13, 13, '#5A3AA8')
    p.el(67, 27, 9, 9, '#7E5AD0')
    p.r(54, 30, 32, 2, '#F0A0E0')
    for i, (x, y) in enumerate(((8, 24), (24, 32), (40, 22), (12, 46), (52, 48))):
        p.sp(x, y, GLITCH if i % 2 == 0 else GLITCH2, {'a': (MG, '#B45CFF')[i % 2], 'b': YL, 'w': WH})
    for x, y in ((30, 56), (62, 66), (10, 70)):
        p.sp(x, y, BOX, {'a': '#D8A060', 'b': WH, 'c': '#B47C40'})
    for x, y in ((41, 76), (41, 64), (36, 82), (47, 82)):
        p.r(x, y, 2, 6, CY)
    p.sp(31, 88, SHIP, {'a': '#C8D4F4', 'b': '#3C8CF0', 'c': MG, 'd': OR, 'e': YL}, k=2)
    p.t(3, 2, '件数 27', YL)
    p.t(81, 2, 'x3', MG, a='rt')
    return p.im


ARROW = ['...a...', '..aaa..', '.aaaaa.', 'aaaaaaa', '..aaa..', '..aaa..', '..aaa..']


def _arrow(p, x, y, d, c, k=1):
    A = [list(r) for r in ARROW]
    for _ in range(d):
        A = [list(r) for r in zip(*A[::-1])]
    p.sp(x, y, [''.join(r) for r in A], {'a': c}, k=k)


def dance():
    p = Px(120, 72, '#1C0F40')
    for i in range(12):
        a = i * 30 + 8
        p.pg([(80, 40), (80 + 90 * math.cos(math.radians(a)), 40 + 90 * math.sin(math.radians(a))), (80 + 90 * math.cos(math.radians(a + 13)), 40 + 90 * math.sin(math.radians(a + 13)))], '#3A1A74' if i % 2 else '#4C1F7E')
    p.r(5, 0, 46, 72, '#120A2C')
    for i in range(5):
        p.r(5 + i * 11, 0, 1, 72, '#3A2C72')
    D = (3, 2, 0, 1)
    for i in range(4):
        _arrow(p, 7 + i * 11, 5, D[i], '#7A6AB8')
    rg = random.Random(5)
    for j in range(5):
        i = rg.randrange(4)
        _arrow(p, 7 + i * 11, 16 + j * 11, D[i], (MG, CY, YL, GR)[i])
    # 跳舞的人影
    x, y = 84, 66
    c = '#FFE07A'
    p.r(x - 3, y - 48, 9, 9, c)
    p.r(x - 5, y - 38, 12, 17, MG)
    p.r(x + 6, y - 46, 3, 10, c)
    p.r(x + 8, y - 54, 3, 9, c)
    p.r(x - 13, y - 36, 9, 3, c)
    p.r(x - 15, y - 34, 3, 7, c)
    p.r(x - 7, y - 21, 6, 12, CY)
    p.r(x - 11, y - 11, 5, 11, CY)
    p.r(x + 2, y - 21, 6, 20, CY)
    p.r(x - 14, y - 1, 8, 3, WH)
    p.r(x + 2, y - 1, 9, 3, WH)
    p.t(116, 4, '太棒了', YL, a='rt', sh=MG)
    p.t(116, 56, 'x64', CY, a='rt', sh=DK)
    return p.im


def drum():
    p = Px(120, 68, '#7A1A34')
    for i in range(9):
        p.pg([(60, 80), (60 + 120 * math.cos(math.radians(180 + i * 20)), 80 + 120 * math.sin(math.radians(180 + i * 20))), (60 + 120 * math.cos(math.radians(190 + i * 20)), 80 + 120 * math.sin(math.radians(190 + i * 20)))], '#A32A3C')
    p.r(0, 26, 120, 20, '#2A1220')
    p.r(0, 26, 120, 1, YL)
    p.r(0, 45, 120, 1, YL)
    p.ring(22, 36, 8, WH, 1)
    for x, c, r in ((40, '#F0384C', 7), (57, '#F0384C', 7), (72, '#3CA0F0', 7), (92, '#F0384C', 9), (112, '#3CA0F0', 7)):
        p.el(x, 36, r, r, WH)
        p.el(x, 36, r - 1, r - 1, c)
        p.r(x - 3, 34, 2, 2, DK)
        p.r(x + 2, 34, 2, 2, DK)
        p.r(x - 1, 38, 3, 1, DK)
    p.t(4, 5, '咚锵！', YL, 12, sh='#5A1020')
    p.t(116, 5, '连打 88', WH, a='rt', sh='#5A1020')
    lion(p, 48, 47, 2)
    p.t(4, 53, '得分', WH)
    p.t(116, 53, '96540', YL, a='rt')
    return p.im


LION = ['..aa....aa..', '.abaaaaaaba.', 'aaaacaacaaaa', '.awkaaaakwa.', '.awwaaaawwa.', '..aaarraaa..', '.ayyyyyyyya.', '.arrrrrrrra.', '..yayyayay..']


def lion(p, x, y, k=1):
    p.sp(x, y, LION, {'a': '#F0384C', 'b': '#FFB0A0', 'c': YL, 'w': WH, 'k': DK, 'r': '#8A1428', 'y': '#FFE07A'}, k=k)


def whack():
    p = Px(96, 40, '#1B3A5C')
    for i in range(12):
        for j in range(5):
            if (i + j) % 2:
                p.r(i * 8, j * 8, 8, 8, '#1F4468')
    p.sp(6, 12, GLITCH, {'a': MG, 'b': YL, 'w': WH}, k=2)
    p.t(36, 5, '敲敲乱码', YL, sh=DK)
    p.t(36, 22, '得分', WH)
    p.t(90, 22, '0730', CY, a='rt')
    return p.im


def photo():
    p = Px(96, 72, '#FFC8DE')
    for i in range(12):
        for j in range(9):
            if (i + j) % 2:
                p.r(i * 8, j * 8, 8, 8, '#FFD9E8')
    for x, h, s in ((30, '#4F8FE8', '#FFE3CC'), (62, '#F0A040', '#FFDCC0')):
        p.r(x - 11, 22, 24, 24, h)
        p.r(x - 8, 28, 18, 16, s)
        p.r(x - 8, 26, 18, 5, h)
        p.r(x - 5, 34, 3, 4, DK)
        p.r(x + 4, 34, 3, 4, DK)
        p.r(x - 7, 39, 3, 2, '#FF9CB0')
        p.r(x + 6, 39, 3, 2, '#FF9CB0')
        p.r(x - 1, 41, 4, 1, '#C0404C')
        p.r(x - 10, 46, 22, 14, WH if x < 40 else '#8CD8B8')
    p.sp(43, 8, HEART, {'a': MG, 'b': WH}, k=2)
    p.sp(4, 6, STAR, {'a': YL, 'b': WH})
    p.sp(84, 14, STAR, {'a': CY, 'b': WH})
    p.r(0, 58, 96, 14, MG)
    p.t(48, 65, '笑一个', WH, a='mm')
    return p.im


def led(txt, w, h, c=OR, sub=None, c2=CY, bg='#1A0E1E'):
    """点阵牌。"""
    p = Px(w, h, bg)
    if sub:
        p.t(w // 2, h // 2 - 7, sub, c2, a='mm')
        p.t(w // 2, h // 2 + 6, txt, c, a='mm')
    else:
        p.t(w // 2, h // 2, txt, c, a='mm')
    return p.im


def hoops(k):
    p = Px(80, 40, '#1A0E1E')
    p.r(1, 1, 78, 38, '#241428')
    p.t(20, 9, '得分', WH, a='mm')
    p.t(60, 9, '时间', WH, a='mm')
    p.t(20, 26, ('42', '17')[k], OR, 24, 'mm')
    p.t(60, 26, ('35', '08')[k], GR, 24, 'mm')
    return p.im


def mural(k=0):
    """墙上的像素壁画：云海、鲸群、霓虹天际线。"""
    p = Px(320, 56, '#1E1450')
    p.bands(0, 56, ['#1B1246', '#231658', '#331C70', '#4C2488', '#722E98', '#A63C9C'])
    rg = random.Random(20 + k)
    for i in range(90):
        p.dot(rg.randrange(320), rg.randrange(34), rg.choice([WH, '#8CF4FF', '#B79CFF']))
    if k == 0:
        p.el(262, 16, 10, 10, '#FFE9A8')
        p.el(266, 13, 8, 8, '#231658')
    else:
        sun(p, 70, 36, 16, bg='#722E98')
    skyline(p, 50, 30 + k, ['#2A1A64', '#33207A', '#22154E', '#3C2788'], (8, 26), (8, 18))
    skyline(p, 56, 40 + k, ['#17103A', '#1D1346'], (5, 14), (9, 20), MG)
    for i in range(9):
        x, y = rg.randrange(0, 300), rg.randrange(24, 42)
        for q in range(4):
            p.r(x + q * 5, y - (q % 2) * 2, 9, 3, '#F2A8DC' if q % 2 else '#D88ACC')
    if k == 0:
        whale(p, 34, 8, 2)
        whale(p, 120, 16, 1, '#8C7CF0')
        whale(p, 176, 6, 2, '#23B8E8', True)
    else:
        for x, y, kk in ((150, 8, 2), (196, 22, 1), (236, 10, 2)):
            p.sp(x, y, GLITCH if kk == 2 else GLITCH2, {'a': MG if kk == 2 else VI, 'b': YL, 'w': WH}, k=kk)
        p.sp(120, 26, SHIP, {'a': '#C8D4F4', 'b': '#3C8CF0', 'c': MG, 'd': OR, 'e': YL}, k=2)
        for i in range(5):
            p.sp(276 + (i % 3) * 13, 6 + (i // 3) * 12, HEART, {'a': MG if i < 3 else '#5A3AA8', 'b': WH})
    return p.im


def equalizer():
    """墙上的大均衡器：一格一格的灯条，左右各有一只跟着跳的小乱码。"""
    p = Px(150, 60, '#120A2E')
    for x in range(0, 150, 6):
        p.r(x, 0, 1, 60, '#1C1244')
    hs = [3, 5, 8, 6, 9, 11, 8, 10, 7, 9, 11, 9, 6, 8, 10, 7, 5, 6, 4, 3]
    for i, h in enumerate(hs):
        x = 16 + i * 6
        for j in range(12):
            y = 52 - j * 4
            on = j < h
            c = (CY, '#38C8F4', '#6A9CFF', VI, '#B44CF0', MG, OR, YL)[min(7, j * 8 // 12)]
            p.r(x, y, 5, 3, c if on else '#241858')
        p.r(x, 52 - (h + (i % 3 == 0)) * 4 + 2, 5, 1, WH)
    p.sp(3, 40, GLITCH, {'a': '#7A5CFF', 'w': WH, 'b': MG})
    p.sp(137, 42, GLITCH2, {'a': '#FF5AB4', 'w': WH, 'b': CY})
    p.r(0, 57, 150, 1, MG)
    p.r(0, 59, 150, 1, CY)
    p.t(75, 2, 'BPM 128', YL, 12, 'mt', '#5A1C50')
    return p.im
