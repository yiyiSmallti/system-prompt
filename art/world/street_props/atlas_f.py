"""图集 F：神社长桌饭的桌子：桌布、旧木头桌面、小碎花油布、课桌涂鸦。写法同 atlas_e：reg(名字, 宽, 高, edge=棱边的颜色带) 登记一格，画法里用 Canvas。
只重画这张：PYTHONHASHSEED=0 python build.py --job atlas --ids F"""

import math
from paint import Canvas, dark, lite, mix, spline

SIZE, FILE = (1024, 1024), "street_feast.png"
CELLS = []  # (名字, 宽, 高, 画法, 附加信息)，由 atlas.py 登记


def reg(name, w, h, **meta):
    def deco(fn):
        CELLS.append((name, w, h, fn, meta))
        return fn

    return deco


def scratch(c, pts, w=1.1, a=0.85, light="#F0D3A4", deep="#6B4330"):
    """一道划痕：一条深线，下沿压一条亮边。"""
    c.line([(x, y + w * 0.9) for x, y in pts], light, w, a * 0.8)
    c.line(pts, deep, w, a)


def plank(c, x0, y0, x1, y1, base, n=1.0):
    """一块木板：宽色带 + 细木纹，都顺着 x。"""
    r = c.rng

    def fn(q):
        q.rect(x0, y0, x1, y1, base)
        w, h = x1 - x0, y1 - y0
        for i in range(int(h / 11)):
            y, k = r.uniform(y0, y1), r.uniform(3, 7)
            p = [(x0 - 6 + (w + 12) * t / 11, y + 3.2 * math.sin(t / 11 * k + i)) for t in range(12)]
            q.line(spline(p, False, 4), r.choice((lite(base, 0.13), dark(base, 0.08), dark(base, 0.05))), r.uniform(3, 9), 0.5)
        for i in range(int(h / 6.5 * n)):
            y, s, ln = r.uniform(y0, y1), r.uniform(x0 - w * 0.2, x0 + w * 0.8), r.uniform(0.25, 0.8) * w
            p = [(s + ln * t / 9, y + 2.2 * math.sin(t * 0.8 + i)) for t in range(10)]
            q.line(spline(p, False, 4), dark(base, r.uniform(0.15, 0.30)), r.uniform(0.7, 1.4), 0.75)

    c.clip(x0, y0, x1, y1, 0, fn)


def knot(c, x, y, s, base):
    for k, t in enumerate((1.0, 0.68, 0.36)):
        c.el(x, y, s * 1.9 * t, s * t, None, 0.8, ol=dark(base, 0.22 + 0.08 * k), w=1.2)
    c.el(x, y, s * 0.42, s * 0.22, dark(base, 0.42))


# ---------------------------------------------------------------- 蓝白格子桌布：四分之一张，左下角是桌布正中，右边和上边是布边
@reg("tf_cloth", 494, 206, edge="offwhite")
def _(c):
    c.rect(0, 0, 494, 206, "#FDFCF7")
    blue, P_ = "#5E98DC", 38
    for i in range(-1, 14):  # 竖条、横条各半透明，压在一起的地方自然深一档
        c.rect(i * P_ - P_ / 4, 0, i * P_ + P_ / 4, 206, blue, 0.46)
        c.rect(i * P_ + P_ / 2 - 0.9, 0, i * P_ + P_ / 2 + 0.9, 206, "#9CC0EA", 0.8)
    for j in range(-1, 7):
        c.rect(0, 206 - j * P_ - P_ / 4, 494, 206 - j * P_ + P_ / 4, blue, 0.46)
        c.rect(0, 206 - j * P_ - P_ / 2 - 0.9, 494, 206 - j * P_ - P_ / 2 + 0.9, "#9CC0EA", 0.8)
    c.rect(0, 0, 494, 7, "#FDFCF7")
    c.rect(487, 0, 494, 206, "#FDFCF7")
    c.rect(0, 7, 487, 9.4, "#3F74BE")
    c.rect(484.6, 7, 487, 206, "#3F74BE")
    for i in range(50):
        c.rect(i * 10 + 3, 3.4, i * 10 + 8, 4.8, "#8FB2DE")
    for i in range(21):
        c.rect(489.6, i * 10 + 3, 491, i * 10 + 8, "#8FB2DE")
    c.wash(0.02, 5)


# ---------------------------------------------------------------- 老木饭桌的桌面，整张
@reg("tf_home", 624, 416, edge="wood_l")
def _(c):
    base = ("#B97C50", "#C48A5C", "#AF7349", "#BF8456", "#B4784D")
    ys = (0, 88, 168, 256, 334, 416)
    for i, b in enumerate(base):
        plank(c, 0, ys[i], 624, ys[i + 1], b)
    for x, y, s, b in ((112, 42, 8, 0), (468, 126, 7, 1), (262, 296, 9, 3), (556, 372, 7, 4), (70, 214, 6, 2)):
        knot(c, x, y, s, base[b])
    for y in ys[1:-1]:  # 板缝：有的地方裂得宽
        c.wline([(0, y), (624, y)], "#5E3A2A", 1.9, 0.35)
        c.line([(0, y + 1.8), (624, y + 1.8)], "#DDAE7E", 1.1, 0.7)
    for x0, x1, y in ((0, 96, 88), (520, 624, 334), (566, 624, 168)):  # 从板头裂进来的长口子
        a, b = (x0, x1) if x0 == 0 else (x1, x0)
        c.poly([(a, y - 2.8), (b, y), (a, y + 2.8)], "#4A2D24")
    for x, y in ((62, 88), (586, 334)):  # 蝴蝶榫：把裂口拉住；放在桌旗盖不到的板缝上
        q = [(-14, -13), (14, -13), (4.5, 0), (14, 13), (-14, 13), (-4.5, 0)]
        c.poly([(x + u * 1.12, y + v * 1.13) for u, v in q], "#4A2D24")
        c.poly([(x + u, y + v) for u, v in q], "#8A5534")
        for u, v, a in ((-9, -9.5, 18), (-6, -6, 11), (-6, 6.5, 12), (-9, 10, 19)):
            c.line([(x + u, y + v), (x + u + a, y + v)], "#6E4129", 1, 0.8)
        c.line([(x - 13, y + 13.6), (x + 13, y + 13.6)], "#DDAE7E", 1.1, 0.7)
    r = c.rng
    for x, y, rx, ry in ((150, 372, 120, 26), (470, 366, 130, 30), (170, 36, 130, 24), (470, 46, 110, 26)):  # 四个座位前，胳膊蹭得发白的地方
        for q in range(6):
            c.el(x, y, rx * (1 - q * 0.13), ry * (1 - q * 0.13), "#E0B084", 0.075)
    for pts, w in (  # 几道看得清的划痕
        ([(150, 58), (206, 40), (252, 32)], 2.6),
        ([(158, 66), (200, 52)], 1.2),
        ([(402, 60), (430, 34), (446, 22)], 2.4),
        ([(420, 372), (478, 384), (548, 380)], 2.7),
        ([(96, 356), (128, 338), (170, 330)], 2.4),
        ([(108, 366), (136, 352)], 1.1),
        ([(520, 58), (560, 66)], 1.3),
    ):
        scratch(c, spline(pts, False), w)
    for i in range(16):  # 短碎的刀痕，聚在做饭的那一头
        x, y, a = r.uniform(430, 560), r.uniform(318, 402), r.uniform(-0.5, 0.5)
        ln = r.uniform(8, 22)
        scratch(c, [(x, y), (x + ln * math.cos(a), y + ln * math.sin(a))], 1.2, 0.7)
    for x, y, q in ((204, 376, 25), (330, 52, 21)):  # 杯底、碗底烫出来的白印
        c.arc(x, y, q, 20, 318, "#E6C49C", 3.0, 0.60)
        c.arc(x + 1, y, q - 5, 200, 420, "#E6C49C", 1.3, 0.45)
    for x0, y0, x1, y1 in ((0, 0, 624, 5), (0, 411, 624, 416), (0, 0, 5, 416), (619, 0, 624, 416)):  # 桌边磨得发亮
        c.rect(x0, y0, x1, y1, "#DDAE7E", 0.55)
    for x, y in ((0, 0), (624, 0), (0, 416), (624, 416)):
        for q in range(8):  # 四个角磨得最亮，往里慢慢淡
            c.el(x, y, 34 - q * 3.4, c="#E4BA8A", a=0.10)
    c.wash(0.035, 4)


# ---------------------------------------------------------------- 草编桌旗：四分之一条，左下角是正中
@reg("tf_run", 380, 106, edge="straw")
def _(c):
    c.rect(0, 0, 380, 106, "#E8CD8E")
    r = c.rng
    for j in range(18):  # 一格一格的编纹：横着的草，被经线一上一下压住
        y = 106 - j * 6
        for i in range(-1, 28):
            x = i * 14 + (7 if j % 2 else 0)
            c.rr(x + 0.7, y - 5.6, x + 13.3, y - 0.6, 2.4, r.choice(("#F1DCA6", "#EBD196", "#E4C685", "#EFD79C")))
            c.line([(x + 2.6, y - 1.5), (x + 11.4, y - 1.5)], "#C9A35F", 0.9, 0.8)
    navy, red = "#3E639E", "#D9654E"
    for y, h, col in ((20, 9, navy), (33, 3, red)):  # 顺着长边的色线
        c.rect(0, y, 380, y + h, col, 0.86)
    for x, w, col in ((340, 3, red), (347, 9, navy)):
        c.rect(x, 0, x + w, 106, col, 0.86)
    for i in range(28):
        c.line([(i * 14 + 7, 20), (i * 14 + 7, 29)], "#6E90C4", 1, 0.7)
    for j in range(9):
        c.line([(347, j * 12 + 5), (356, j * 12 + 5)], "#6E90C4", 1, 0.7)
    for i in range(6):  # 正中一溜菱形，左右、上下各补上另一半
        x = i * 60
        c.poly([(x - 24, 106), (x, 106 - 36), (x + 24, 106), (x, 142)], navy, 0.86)
        c.poly([(x - 14, 106), (x, 106 - 21), (x + 14, 106), (x, 127)], "#EFD79C")
        c.poly([(x - 6.5, 106), (x, 106 - 10), (x + 6.5, 106), (x, 116)], red, 0.95)
    c.rect(0, 0, 380, 8, "#D7B36C")
    c.rect(370, 0, 380, 106, "#D7B36C")
    for i in range(48):
        c.line([(i * 8, 0), (i * 8 + 5, 8)], "#A97F45", 1.2, 0.8)
    for j in range(14):
        c.line([(370, j * 8), (380, j * 8 + 5)], "#A97F45", 1.2, 0.8)


# ---------------------------------------------------------------- 小碎花油布：四分之一张，左下角是正中
@reg("tf_oil", 407, 407, edge="cream")
def _(c):
    c.rect(0, 0, 407, 407, "#FFF1D2")
    r = c.rng
    S = 40
    for i in range(10):  # 错开一格一朵花、一枝骨朵；花都不压四边，转着拼起来看不出接缝
        for j in range(10):
            x, y = (i + 0.5) * S + r.uniform(-4.5, 4.5), 407 - (j + 0.5) * S + r.uniform(-4.5, 4.5)
            if (i + j) % 2 == 0:
                col, core = r.choice((("#EE7F78", "#FFE08A"), ("#5F97D6", "#FFF6DC"), ("#F2A33F", "#FFF6DC"), ("#EE7F78", "#FFE08A"), ("#F3A3B4", "#FFF6DC")))
                a = r.uniform(0, 72)
                for t, s in ((a + 40, 1), (a + 205, 0.85)):  # 叶子
                    u, v = math.cos(math.radians(t)), math.sin(math.radians(t))
                    c.petal(x + 13 * s * u, y + 13 * s * v, 6.4 * s, "#7FBF7F", t + 90)
                for k in range(5):
                    t = math.radians(a + 72 * k)
                    c.el(x + 5.9 * math.cos(t), y + 5.9 * math.sin(t), 4.9, c=col)
                    c.el(x + 7.0 * math.cos(t), y + 7.0 * math.sin(t), 2.2, c=lite(col, 0.32))
                c.el(x, y, 3.3, c=core)
                c.el(x, y, 1.4, c="#D98A3C")
            else:  # 夹在中间的小花骨朵
                t0 = r.uniform(0, 360)
                for t, col in ((t0, "#F6A9A0"), (t0 + r.uniform(120, 200), "#9CC3EA")):
                    u, v = math.cos(math.radians(t)), math.sin(math.radians(t))
                    c.line(spline([(x, y), (x + 5 * u - 2 * v, y + 5 * v + 2 * u), (x + 9.5 * u, y + 9.5 * v)], False), "#8CC28A", 1.3)
                    c.el(x + 10.5 * u, y + 10.5 * v, 3.3, c=col)
                    c.el(x + 11 * u, y + 11 * v, 1.5, c=lite(col, 0.4))
    # 布边：一道珊瑚色荷叶线
    c.rect(0, 0, 407, 15, "#F08E80")
    c.rect(392, 0, 407, 407, "#F08E80")
    for i in range(28):
        c.el(i * 15 + 7.5, 15, 7.6, c="#F08E80")
        c.el(392, 407 - i * 15 - 7.5, 7.6, c="#F08E80")
        c.el(i * 15 + 7.5, 13.5, 2.5, c="#FFF1D2")
        c.el(393.5, 407 - i * 15 - 7.5, 2.5, c="#FFF1D2")
    c.rect(0, 0, 407, 3, "#FFF7E6")
    c.rect(404, 0, 407, 407, "#FFF7E6")


# ---------------------------------------------------------------- 两张旧课桌的桌面：刀刻的、圆珠笔画的、涂改液点的
def carve(c, pts, w=3.0, closed=False):
    """刀刻的线：槽里深，朝光的一边露出新木头。"""
    p = list(pts) + ([pts[0]] if closed else [])
    c.line([(x + 1.1, y + 1.5) for x, y in p], "#F8DFAE", w, 0.9)
    c.line(p, "#7A4B32", w)


def pen(c, pts, col="#3C62B4", w=2.1):
    c.line(pts, col, w, 0.92)


def whale_line(x, y, s, flip=False):
    """小鲸鱼的几条线：身子、尾巴、肚子、喷水。"""
    k = -1 if flip else 1
    P_ = lambda q: [(x + k * u * s, y + v * s) for u, v in q]
    body = spline(P_([(-0.98, 0.02), (-0.86, -0.36), (-0.46, -0.58), (0.06, -0.50), (0.46, -0.22), (0.80, -0.16)]), False)
    body += spline(P_([(0.92, -0.34), (0.86, -0.62), (1.12, -0.54), (1.22, -0.42), (1.34, -0.56), (1.58, -0.56), (1.42, -0.24), (1.16, -0.12)]), False)
    body += spline(P_([(1.02, 0.12), (0.66, 0.40), (0.08, 0.54), (-0.52, 0.48), (-0.88, 0.28)]), False)
    belly = spline(P_([(-0.92, 0.14), (-0.50, 0.20), (0.00, 0.16), (0.36, 0.36)]), False)
    jets = [spline(P_([(-0.42, -0.70), (-0.44, -0.92), (-0.64, -1.02), (-0.76, -0.88)]), False), spline(P_([(-0.36, -0.70), (-0.32, -0.94), (-0.12, -1.02), (0.00, -0.88)]), False)]
    return body, belly, jets, P_([(-0.56, -0.08)])[0]


def star5(x, y, r, rot=0):
    """一笔画的五角星。"""
    return [(x + r * math.sin(math.radians(rot + 144 * i)), y - r * math.cos(math.radians(rot + 144 * i))) for i in range(6)]


def desk(c, base, seed):
    plank(c, 0, 0, c.w, c.h, base, 0.8)
    r = c.rng
    c.wash(0.03, 4, seed)
    for i in range(22):
        x, y, a, ln = r.uniform(20, c.w - 20), r.uniform(20, c.h - 20), r.uniform(-0.9, 0.9), r.uniform(12, 44)
        scratch(c, [(x, y), (x + ln * math.cos(a), y + ln * math.sin(a))], r.uniform(0.7, 1.2), 0.45, "#F6DDAF", "#94643F")
    for i in range(9):  # 圆规扎的小眼
        c.el(r.uniform(24, c.w - 24), r.uniform(24, c.h - 24), 1.6, c="#6B4330")
    c.rr(3, 3, c.w - 3, c.h - 3, 13, None, ol=lite(base, 0.34), w=5)
    c.rr(8, 8, c.w - 8, c.h - 8, 10, None, 0.55, ol=dark(base, 0.22), w=1.4)


@reg("tf_desk_a", 362, 396, edge="straw")
def _(c):
    desk(c, "#DFAF70", 1)
    body, belly, jets, eye = whale_line(170, 232, 74)  # 刀刻的小鲸鱼
    carve(c, body, 4.0, True)
    carve(c, belly, 2.8)
    [carve(c, j, 2.8) for j in jets]
    c.el(*eye, 4.6, c="#7A4B32")
    for x, y, q in ((62, 316, 9), (92, 334, 6), (254, 316, 7)):
        c.arc(x, y, q, 0, 360, "#4E86CC", 2.0)
    carve(c, star5(292, 74, 28, 8), 3.0)
    pen(c, star5(236, 52, 13, -12), "#E0564A", 2.0)
    pen(c, star5(326, 124, 11, 20), "#E0564A", 2.0)
    for k, (x, y) in enumerate(((50, 58), (78, 58), (50, 86), (78, 86))):  # 圆珠笔画的小方格花
        pen(c, [(x - 11, y - 11), (x + 11, y - 11), (x + 11, y + 11), (x - 11, y + 11), (x - 11, y - 11)])
        if k in (0, 3):
            [pen(c, [(x - 11 + t, y + 11), (x + 11, y - 11 + t)], w=1.5) for t in (0, 7, 14)]
            [pen(c, [(x - 11, y + 11 - t), (x + 11 - t, y - 11)], w=1.5) for t in (7, 14)]
    wave = lambda y, a: spline([(26 + 24 * i, y + (5 if i % 2 else -5)) for i in range(a)], False)
    pen(c, wave(368, 12), "#4E86CC", 2.4)
    pen(c, wave(380, 9), "#4E86CC", 1.8)


@reg("tf_desk_b", 362, 396, edge="straw")
def _(c):
    desk(c, "#D6A264", 2)
    X0, Y0, G_ = 52, 214, 40  # 刀刻的井字棋，圆珠笔下的子
    for t in (1, 2):
        carve(c, [(X0 + G_ * t, Y0 - 2), (X0 + G_ * t + 2, Y0 + 3 * G_ + 3)], 3.2)
        carve(c, [(X0 - 2, Y0 + G_ * t + 1), (X0 + 3 * G_ + 2, Y0 + G_ * t - 1)], 3.2)
    for i, m in enumerate("xo.ox.oxx"):
        x, y = X0 + G_ * (i % 3 + 0.5), Y0 + G_ * (i // 3 + 0.5)
        if m == "x":
            pen(c, [(x - 11, y - 11), (x + 11, y + 10)], "#D8483F", 3.2)
            pen(c, [(x + 11, y - 11), (x - 10, y + 11)], "#D8483F", 3.2)
        elif m == "o":
            c.arc(x, y, 11.5, 20, 385, "#3C62B4", 3.2)
    pen(c, [(X0 + 6, Y0 + 4), (X0 + 3 * G_ - 2, Y0 + 3 * G_ - 6)], "#D8483F", 2.0)
    c.whale(268, 292, 33, "#FBFBF6", "#FBFBF6", eye="#8A98B8")  # 涂改液点的白鲸鱼
    c.sakura(286, 86, 30, "#F4A7BD", "#DB6E93", 14)
    c.sakura(240, 58, 13, "#F4A7BD", None, 40)
    carve(c, star5(92, 86, 34, -8), 3.4)
    c.star(150, 50, 13, "#FBFBF6", 5, 0.45)
    c.star(162, 118, 8, "#FBFBF6", 5, 0.45)
    pen(c, [(210 + (3 + 1.55 * t) * math.cos(t * 0.6), 176 + (3 + 1.55 * t) * math.sin(t * 0.6)) for t in range(0, 17)] , w=2.0)  # 上课走神转的圈
    pen(c, spline([(196, 356), (218, 346), (236, 362), (258, 348), (280, 364), (306, 350), (326, 360)], False), "#4B9A68", 2.6)
    c.blob([(318, 196), (334, 188), (344, 202), (336, 218), (320, 214)], "#3A4E86", 0.8)  # 一滴墨水
    c.el(312, 222, 3.2, c="#3A4E86", a=0.8)


# ---------------------------------------------------------------- 桌肚里的练习本
@reg("tf_note", 96, 128, edge="paper")
def _(c):
    c.rect(0, 0, 96, 128, "#8CC7E6")
    c.rect(0, 0, 13, 128, "#5B94DC")
    c.rr(22, 14, 88, 114, 6, "#F6FBFF")
    c.whale(53, 56, 19, "#4C86D8", "#DCEBFA")
    for y in (84, 94, 104):
        c.line([(32, y), (78, y)], "#B7C9DE", 1.8)
