"""图集 H：神社长桌饭的大锅、法棍筐、关东煮、玉米、麦茶壶和拖鞋。写法同 atlas_e：reg(名字, 宽, 高, edge=棱边的颜色带) 登记一格，画法里用 Canvas。
只重画这张：PYTHONHASHSEED=0 python build.py --job atlas --ids H"""

import math
from paint import Canvas, dark, lite, mix, spline

SIZE, FILE = (1024, 1024), "street_treat.png"
CELLS = []  # (名字, 宽, 高, 画法, 附加信息)，由 atlas.py 登记


def reg(name, w, h, **meta):
    def deco(fn):
        CELLS.append((name, w, h, fn, meta))
        return fn

    return deco


def disc(c, cx, cy, r, stops, n=36):
    """径向渐变：stops = [(半径比例, 颜色)]，从外往里画。"""
    for i in range(n):
        t = 1 - i / n
        for (a, x), (b, y) in zip(stops, stops[1:]):
            if a <= t <= b:
                c.el(cx, cy, r * t, c=mix(x, y, (t - a) / (b - a)))


def scatter(c, n, gap, inside, pad=0):
    """撒点：互相离开 gap，落在 inside 里。"""
    out = []
    for _ in range(n * 60):
        x, y = c.rng.uniform(pad, c.w - pad), c.rng.uniform(pad, c.h - pad)
        if inside(x, y) and all((x - a) ** 2 + (y - b) ** 2 > gap * gap for a, b in out):
            out.append((x, y))
        if len(out) >= n:
            break
    return out


def bean(c, x, y, rx, ry, rot, col, a=1.0):
    """歪一点的椭圆。"""
    s, o = math.sin(math.radians(rot)), math.cos(math.radians(rot))
    c.poly([(x + rx * math.cos(t) * o - ry * math.sin(t) * s, y + rx * math.cos(t) * s + ry * math.sin(t) * o) for t in [math.tau * i / 20 for i in range(20)]], col, a)


def onion(c, x, y, r, rot=0):
    """一圈葱花。"""
    bean(c, x, y, r, r * 0.8, rot, "#4F9A3E")
    bean(c, x, y, r * 0.78, r * 0.6, rot, "#9ED060")
    bean(c, x, y, r * 0.42, r * 0.3, rot, "#DDB45A")


# ---------------------------------------------------------------- 一大锅热汤：汤面，沉在汤里的菜淡淡透出来
@reg("soup", 440, 440, edge="amber")
def _(c):
    c.rect(0, 0, 440, 440, "#B9692A")
    disc(c, 220, 220, 220, [(0, "#F8D07C"), (0.55, "#F0B95C"), (0.85, "#DF983E"), (1, "#BF6E2B")])
    c.wash(0.07, 7)
    ok = lambda r: lambda x, y: math.hypot(x - 220, y - 220) < r
    for i, (x, y) in enumerate(scatter(c, 46, 48, ok(186))):
        k = i % 5
        rot = c.rng.uniform(0, 180)
        if k in (0, 3):
            bean(c, x, y, 22, 20, rot, "#FBE7B4", 0.62)
            bean(c, x, y, 16, 14, rot, "#FFF2CF", 0.55)
        elif k == 1:
            bean(c, x, y, 15, 12, rot, "#EC7A2B", 0.66)
            bean(c, x, y, 9, 7, rot, "#FF9F4B", 0.6)
        elif k == 2:
            c.blob([(x + 18 * math.cos(math.radians(rot + q)), y + 18 * math.sin(math.radians(rot + q))) for q in (0, 60, 120, 180, 240, 300)], "#9C8583", 0.42)
        else:
            c.poly([(x + 21 * math.cos(math.radians(rot + q)), y + 21 * math.sin(math.radians(rot + q))) for q in (0, 90, 180, 270)], "#FFF8E6", 0.66)
    for x, y in scatter(c, 120, 13, ok(208)):  # 油花
        r = c.rng.choice((2.2, 3, 4, 5.5, 7.5))
        c.el(x, y, r, r * 0.92, "#FFE39A", 0.50)
        c.arc(x, y, r, 150, 300, "#FFF6D2", 1.1, 0.9)
    for x, y in scatter(c, 74, 20, ok(204)):
        onion(c, x, y, c.rng.uniform(4.2, 6.2), c.rng.uniform(0, 180))
    for i in range(110):  # 锅边一圈细沫
        a, r = c.rng.uniform(0, math.tau), c.rng.uniform(205, 217)
        q = c.rng.uniform(1.6, 4.4)
        c.el(220 + r * math.cos(a), 220 + r * math.sin(a), q, c="#FFEFC2", a=0.72)


# ---------------------------------------------------------------- 铝锅外壁（四分之一圈）
@reg("al_wall", 384, 176, edge="white")
def _(c):
    c.grad(0, 0, 384, 176, "#E3E8EE", "#BCC5D2")
    for x, w, a in ((40, 46, 0.35), (150, 18, 0.30), (262, 64, 0.32)):  # 宽宽的反光带，两头淡
        for q in range(8):
            c.rect(x + q * w / 26, 0, x + w - q * w / 26, 176, "#F8FBFE", a / 5)
    for y in range(4, 176, 5):  # 车出来的细纹
        c.line([(0, y), (384, y)], "#FFFFFF" if y % 2 else "#98A4B6", 0.7, 0.26, False)
    for i in range(30):  # 用出来的划痕
        x, y, l, s = c.rng.uniform(12, 360), c.rng.uniform(14, 150), c.rng.uniform(5, 26), c.rng.uniform(-0.5, 0.5)
        c.line([(x, y), (min(382, x + l), y + l * s)], c.rng.choice(("#8E9AAE", "#F9FBFD", "#8E9AAE")), 0.9, 0.55)
    for q in range(14):  # 锅底熏黄的一圈
        c.rect(0, 176 - 3 * (14 - q), 384, 176, "#94694F", 0.055)
    for x, y in scatter(c, 9, 40, lambda x, y: 128 < y < 160, 10):
        c.blob([(x - 13, y), (x - 4, y - 6), (x + 10, y - 4), (x + 14, y + 4), (x, y + 6)], "#9A7156", 0.22)
    c.line([(0, 9), (384, 9)], "#8996AA", 1.4, 0.7, False)
    c.line([(0, 11), (384, 11)], "#FFFFFF", 1.2, 0.8, False)


# ---------------------------------------------------------------- 法棍：正中一排斜刀口；上端是尖头
@reg("baguette", 144, 440, edge="straw")
def _(c):
    c.grad(0, 0, 144, 440, "#DC9A50", "#D28D45")
    for q in range(10):  # 背面和两头烤得深
        w = 46 * (1 - q / 10)
        c.rect(0, 0, w, 440, "#A9561F", 0.055)
        c.rect(144 - w, 0, 144, 440, "#A9561F", 0.055)
        c.rect(0, 0, 144, 52 * (1 - q / 10), "#A04C18", 0.07)
    c.wash(0.07, 9)
    for x, y in scatter(c, 60, 14, lambda x, y: True, 6):
        c.el(x, y, c.rng.uniform(1.5, 4.5), c.rng.uniform(2, 6), c.rng.choice(("#EBB56C", "#C67C38", "#F0C27E")), 0.40)
    for i in range(6):
        y = 48 + i * 72
        P_ = lambda pts: [(72 + a * 0.74, y - 8 + b * 1.12) for a, b in pts]
        c.blob(P_([(-36, 58), (-28, 34), (0, 8), (32, -8), (40, -2), (30, 22), (2, 48), (-28, 64)]), "#A3501B")  # 焦边
        c.blob(P_([(-31, 55), (-22, 35), (4, 13), (32, -2), (32, 8), (20, 25), (-4, 46), (-26, 59)]), "#F9DFA8")
        c.blob(P_([(-22, 48), (-12, 35), (8, 19), (26, 6), (18, 20), (-2, 38)]), "#FFF1CE")
        for a, b, l in ((-14, 43, 9), (-1, 32, 11), (12, 20, 9)):
            c.line(P_([(a, b), (a + l, b - l * 0.7)]), "#E8BC78", 1.4, 0.9)
        c.line(P_([(-34, 60), (-24, 36), (2, 10), (33, -7)]), "#7E3A14", 1.8, 0.85)
        c.line(P_([(-22, 70), (4, 55), (28, 32)]), "#F4C688", 3.2, 0.55)  # 刀口下沿鼓起来的亮边
    for x, y in scatter(c, 26, 22, lambda x, y: abs(x - 72) < 54, 8):  # 薄粉
        c.el(x, y, c.rng.uniform(3, 8), c.rng.uniform(4, 11), "#FFF3D8", 0.20)
    for q in range(20):  # 尖头烤得最焦，往下慢慢淡开；最上面和 heel 的边同色
        c.rect(0, 0, 144, 24 + 60 * (1 - q / 19) ** 1.3, HEEL, 0.13)


HEEL = "#8E4519"


@reg("heel", 72, 72, edge="straw")
def _(c):  # 法棍的尖头，从顶上看
    c.rect(0, 0, 72, 72, HEEL)
    disc(c, 36, 36, 35, [(0, "#6E3010"), (0.45, "#7E3A14"), (1, HEEL)])
    for x, y in scatter(c, 16, 10, lambda x, y: math.hypot(x - 36, y - 36) < 28):
        bean(c, x, y, c.rng.uniform(1.5, 3.4), c.rng.uniform(1.2, 2.2), c.rng.uniform(0, 180), c.rng.choice(("#A65A26", "#5E280D", "#A65A26")), 0.40)


@reg("crumb", 96, 96, edge="straw")
def _(c):
    c.rect(0, 0, 96, 96, "#B5672A")
    c.el(48, 48, 46, c="#D08A44")
    c.blob([(48 + r * math.cos(math.tau * i / 14), 48 + r * math.sin(math.tau * i / 14)) for i, r in enumerate((42, 39, 41, 38, 42, 40, 38, 41, 39, 42, 38, 40, 41, 39))], "#FBEBC6")
    c.el(46, 45, 28, 26, "#FFF6DE", 0.8)
    for x, y in scatter(c, 26, 11, lambda x, y: math.hypot(x - 48, y - 48) < 35):
        r = c.rng.uniform(1.8, 5.2)
        bean(c, x, y, r, r * 0.7, c.rng.uniform(0, 180), "#E3BD80")
        bean(c, x + 0.6, y + 0.8, r * 0.7, r * 0.45, 0, "#F0D29C")


# ---------------------------------------------------------------- 藤筐：十列八行，一上一下，和模型的起伏对着
@reg("wicker", 256, 208, edge="straw")
def _(c):
    c.rect(0, 0, 256, 208, "#80502F")
    for j in range(8):
        for i in range(-1, 11):
            x, y = i * 25.6 + 12.8, 208 - (j * 26 + 13)
            if (i + j) % 2:
                c.rr(x - 7, y - 15, x + 7, y + 15, 5, "#B17B45")
                c.rr(x - 4, y - 15, x + 1, y + 15, 2, "#C99558")
        for i in range(-1, 11):
            x, y = i * 25.6 + 12.8, 208 - (j * 26 + 13)
            if (i + j) % 2 == 0:
                t = c.rng.uniform(-0.05, 0.08)
                c.rr(x - 19, y - 10.5, x + 19, y + 10.5, 7, dark("#C08A4E", 0.15))
                for q, (o, col) in enumerate(((-6.4, "#E3B874"), (0, "#D6A661"), (6.0, "#C99450"))):  # 三股并在一起
                    c.rr(x - 18, y + o - 3.4, x + 18, y + o + 3.4, 3.2, lite(col, max(0, t)) if t > 0 else dark(col, -t))
                    c.line([(x - 12, y + o - 1.5), (x + 10, y + o - 1.5)], "#F6D9A0", 1.1, 0.75)


@reg("check", 128, 128, edge="white")
def _(c):
    c.rect(0, 0, 128, 128, "#FFFBF3")
    for i in range(0, 128, 32):
        c.rect(i, 0, i + 16, 128, "#E4584E", 0.42)
        c.rect(0, i, 128, i + 16, "#E4584E", 0.42)
    for i in range(0, 128, 4):
        c.line([(i, 0), (i, 128)], "#FFFFFF", 0.6, 0.28, False)


# ---------------------------------------------------------------- 煮透了的料
@reg("daikon", 128, 128, edge="milk")
def _(c):
    c.rect(0, 0, 128, 128, "#EFCF92")
    disc(c, 64, 64, 62, [(0, "#FFF6DC"), (0.62, "#FBE9BE"), (0.74, "#F0D49A"), (0.80, "#FAE6B6"), (1, "#F0D091")])
    for i in range(22):
        a = math.tau * i / 22 + c.rng.uniform(-0.05, 0.05)
        c.line([(64 + 13 * math.cos(a), 64 + 13 * math.sin(a)), (64 + 43 * math.cos(a), 64 + 43 * math.sin(a))], "#F2DBA2", 1.8, 0.75)
    for a in (0, 90):  # 十字刀口，汤汁渗进去
        x, y = 36 * math.cos(math.radians(a + 45)), 36 * math.sin(math.radians(a + 45))
        c.line([(64 - x, 64 - y), (64 + x, 64 + y)], "#D29A50", 4.2, 0.85)
        c.line([(64 - x, 65.5 - y), (64 + x, 65.5 + y)], "#FFF8E4", 1.4, 0.8)
    c.blob([(30, 40), (42, 26), (58, 20), (62, 25), (46, 34), (36, 46)], "#FFFFFF", 0.75)


@reg("carrot", 96, 96, edge="peach")
def _(c):
    c.rect(0, 0, 96, 96, "#EE7A28")
    disc(c, 48, 48, 48, [(0, "#FFC263"), (0.24, "#FFB04E"), (0.34, "#F58F36"), (0.42, "#FF9F45"), (1, "#EC7424")])
    for i in range(15):
        a = math.tau * i / 15
        c.line([(48 + 14 * math.cos(a), 48 + 14 * math.sin(a)), (48 + 34 * math.cos(a), 48 + 34 * math.sin(a))], "#FFBE70", 1.5, 0.55)
    for i in range(5):  # 花瓣之间的刀痕
        a = math.tau * (i + 0.5) / 5 + math.pi / 2
        c.line([(48 + 16 * math.cos(a), 48 + 16 * math.sin(a)), (48 + 40 * math.cos(a), 48 + 40 * math.sin(a))], "#D55F1C", 2.2, 0.8)
    c.blob([(24, 32), (34, 22), (44, 20), (38, 28), (28, 37)], "#FFF0D2", 0.75)


@reg("konjac", 96, 96, m=(0.13, 0.13), edge="grey_l")
def _(c):
    c.grad(0, 0, 96, 96, "#CDC1C2", "#B8AAB0")
    c.wash(0.05, 4)
    for x, y in scatter(c, 80, 7, lambda x, y: True, 2):
        r = c.rng.uniform(0.8, 1.9)
        bean(c, x, y, r * 1.3, r, c.rng.uniform(0, 180), c.rng.choice(("#6C5F70", "#7F7180", "#5C5064")), 0.9)
    for x, y in ((22, 20), (66, 58), (30, 76)):
        c.line([(x, y), (x + 13, y - 6)], "#EFE8EC", 2.4, 0.7)


@reg("tofu", 96, 96, m=(0.13, 0.13), edge="rice")
def _(c):
    c.grad(0, 0, 96, 96, "#FFFBEF", "#FAEFD6")
    for x, y in scatter(c, 34, 12, lambda x, y: True, 3):
        bean(c, x, y, c.rng.uniform(1.0, 2.6), c.rng.uniform(0.8, 1.5), c.rng.uniform(0, 180), "#EAD7B2", 0.8)


@reg("tofu_g", 96, 96, edge="milk")
def _(c):
    c.grad(0, 0, 96, 96, "#FFF6E0", "#F8E6C2")
    c.rr(8, 8, 88, 88, 14, "#EDB968", 0.55)
    for q, y in enumerate((20, 40, 60, 79)):  # 烤出来的条纹
        c.wline([(12, y + 2), (48, y), (84, y - 1)], "#C67A32", 8, 1.2, 0.80)
        c.wline([(16, y + 2), (48, y), (80, y - 1)], "#8E4A1E", 3.4, 0.9, 0.85)
    c.blob([(20, 26), (34, 28), (52, 27), (50, 32), (30, 34)], "#FFF7E2", 0.8)


@reg("chikuwa", 112, 104, edge="milk")
def _(c):
    c.rect(0, 0, 112, 104, "#FBE8C4")
    for x in range(0, 112, 14):  # 竹轮的瓦楞，沿着长向；烤色中间深两头浅
        c.rect(x + 9, 0, x + 13, 104, "#EFCB92", 0.85)
    for q in range(9):
        c.rect(0, 14 + q * 2.4, 112, 90 - q * 2.4, "#C9762C", 0.13)
    for x in range(0, 112, 14):
        c.rr(x + 1, 20, x + 7, 84, 3, "#9C501B", 0.45)
        c.rr(x + 7.5, 16, x + 9.2, 88, 1, "#FFDFA2", 0.65)
    for x, y in scatter(c, 26, 12, lambda x, y: 22 < y < 82, 5):
        bean(c, x, y, 3.4, 2.4, 0, "#7E3C13", 0.38)


@reg("egg", 104, 104, edge="milk")
def _(c):
    c.rect(0, 0, 104, 104, "#C98B4C")
    disc(c, 52, 52, 56, [(0, "#F3CB92"), (0.5, "#EBBA7C"), (1, "#CE9150")])
    c.wash(0.05, 5)
    for x, y in scatter(c, 9, 20, lambda x, y: math.hypot(x - 52, y - 52) < 42):
        bean(c, x, y, 7, 4, c.rng.uniform(0, 180), "#DDA260", 0.35)
    c.blob([(28, 46), (34, 32), (47, 25), (56, 28), (46, 35), (38, 47), (32, 54)], "#FFFAEC", 0.92)
    c.el(35, 62, 3.4, 4.2, "#FFFAEC", 0.85)
    c.arc(52, 52, 38, 20, 70, "#FFE3B4", 3, 0.6)


@reg("shirataki", 104, 104, edge="offwhite")
def _(c):
    c.rect(0, 0, 104, 104, "#E6D6BE")  # 一束半透明的细丝，顺着长向（上下）走
    for q in range(23):
        x, w = 1.5 + q * 4.6, lambda: c.rng.uniform(-2.0, 2.0)
        pts = [(x + w(), -3), (x + w(), 24), (x + w(), 52), (x + w(), 80), (x + w(), 107)]
        c.line(spline(pts, False, 6), "#C2A988", 4.4, 0.42)
        c.line(spline(pts, False, 6), ("#F8EFDF", "#F0E4CF", "#FCF6EA")[q % 3], 3.5, 0.95)
        c.line(spline([(p - 0.7, y) for p, y in pts], False, 6), "#FFFEF9", 1.0, 0.8)


# 海带结：左右是长向，中间打结
@reg("kombu", 96, 64, edge="olive")
def _(c):
    c.grad(0, 0, 96, 64, "#565C34", "#444A2C")
    c.wash(0.05, 5)
    for y in range(6, 64, 9):  # 很淡的筋
        c.wline([(0, y), (48, y + 1), (96, y)], c.rng.choice(("#666B3E", "#383E25")), 2, 0.8, 0.40)
    for q in range(5):  # 一道油亮
        c.wline([(4, 27), (30, 23), (66, 24), (92, 28)], "#B4BD84", 10 - q * 1.8, 3 - q * 0.5, 0.17)
    c.wline([(12, 24), (28, 22), (40, 23)], "#F1F3CE", 2.6, 0.7, 0.8)
    c.wline([(58, 23), (72, 23), (84, 25)], "#F1F3CE", 2.4, 0.7, 0.7)


@reg("broth", 128, 128, edge="amber")
def _(c):
    c.rect(0, 0, 128, 128, "#D39A45")
    disc(c, 64, 64, 90, [(0, "#FBDC98"), (0.6, "#F3C975"), (1, "#DDA04A")])
    for x, y in scatter(c, 34, 14, lambda x, y: True, 5):
        r = c.rng.choice((2, 3, 4.5, 6))
        c.el(x, y, r, r * 0.9, "#FFE7AC", 0.55)
        c.arc(x, y, r, 160, 290, "#FFF8DC", 1, 0.9)
    for x, y in scatter(c, 7, 30, lambda x, y: True, 8):
        onion(c, x, y, 3.6, c.rng.uniform(0, 180))


@reg("inox", 192, 96, m=(0.44, 0.22), edge="white")
def _(c):
    c.grad(0, 0, 192, 96, "#D6DDE6", "#BCC7D4")
    for x, w in ((18, 34), (92, 14), (130, 40)):
        c.poly([(x + 14, 0), (x + w + 14, 0), (x + w - 14, 96), (x - 14, 96)], "#F3F7FB", 0.45)
    for y in range(3, 96, 4):
        c.line([(0, y), (192, y)], "#FFFFFF" if y % 8 > 3 else "#9DA9BB", 0.6, 0.30, False)


# ---------------------------------------------------------------- 煮玉米：十四行籽，一粒粒鼓着、带水光
@reg("corn", 196, 236, edge="lemon")
def _(c):
    c.rect(0, 0, 196, 236, "#D98E1E")
    W, H = 14, 236 / 17
    for i in range(14):
        for j in range(-1, 18):
            x, y = i * W, j * H + (H * 0.5 if i % 2 else 0)
            t = c.rng.uniform(0, 1)
            col = mix("#FFD23C", "#FFC02A", t) if t < 0.9 else rgbmix("#FFE88A")
            c.rr(x + 0.8, y + 0.7, x + W - 0.8, y + H - 0.7, 4.6, "#F2A823")
            c.rr(x + 1.2, y + 0.7, x + W - 1.6, y + H - 2.6, 4.4, col)
            c.el(x + 5.0, y + 4.3, 2.5, 1.9, "#FFF8D4", 0.92)
    for q in range(8):
        c.rect(0, 0, 196, 30 - q * 3.6, "#FFF0A8", 0.06)


def rgbmix(c):
    return mix(c, "#FFFFFF", 0.05)


# ---------------------------------------------------------------- 盘子：青花边
@reg("plate", 240, 240, edge="white")
def _(c):
    c.rect(0, 0, 240, 240, "#F4F3F0")
    disc(c, 120, 120, 120, [(0, "#FFFEFA"), (0.7, "#FBF9F4"), (0.75, "#EFEFF1"), (0.79, "#FBFAF7"), (1, "#F2F2F3")])
    c.el(120, 120, 117, c=None, ol="#3E6DB4", w=4)
    c.el(120, 120, 88, c=None, ol="#5C88C8", w=1.8)
    for i in range(16):
        a = math.tau * i / 16
        x, y = 120 + 102 * math.cos(a), 120 + 102 * math.sin(a)
        if i % 2:
            c.sakura(x, y, 10.5, "#6E98D4", "#2F5A9E", math.degrees(a) + 90)
        else:
            for s in (-1, 1):  # 一对小叶
                b = a + s * 0.055
                bean(c, 120 + 102 * math.cos(b), 120 + 102 * math.sin(b), 7.5, 3, math.degrees(a) + 50 * s, "#4C7CC2")
            c.el(x, y, 2, c="#2F5A9E")


# ---------------------------------------------------------------- 拖鞋：鞋面（下边是鞋头）、鞋垫（上边是鞋头）、鞋底
@reg("up_bear", 176, 136, edge="pink_l")
def _(c):
    c.rect(0, 0, 176, 136, "#F9CDBE")
    c.wash(0.03, 5)
    for x, y in ((20, 22), (158, 20), (14, 72), (164, 76), (44, 116), (134, 116)):  # 小爪印
        c.el(x, y + 2, 5, 4.2, "#FFF1E6")
        [c.el(x + d, y - 4 - (2 if d == 0 else 0), 2, c="#FFF1E6") for d in (-5, 0, 5)]
    B, L_ = "#B9774A", "#F6DDB8"
    for s in (-1, 1):
        c.el(88 + s * 30, 30, 15, c=B)
        c.el(88 + s * 30, 31, 8, c="#F3AFA0")
    c.el(88, 62, 45, 38, B)
    c.el(88, 74, 21, 16, L_)
    for s in (-1, 1):
        c.el(88 + s * 21, 56, 4.6, 5.4, "#3A2A33")
        c.el(88 + s * 21 - 1.4, 54, 1.7, c="#FFFFFF")
        c.el(88 + s * 31, 71, 7, 4.6, "#F08E84", 0.75)
    c.el(88, 67, 6, 4.4, "#3A2A33")
    c.el(86.4, 65.6, 1.8, 1.1, "#FFFFFF", 0.9)
    c.arc(83, 74, 5, 10, 170, "#3A2A33", 2)
    c.arc(93, 74, 5, 10, 170, "#3A2A33", 2)
    for x in range(4, 176, 9):
        c.line([(x, 7), (x + 5, 7)], "#E58F7E", 1.8)


@reg("up_flower", 176, 136, edge="gold")
def _(c):
    c.grad(0, 0, 176, 136, "#C8404C", "#A92F42")
    for i in range(-140, 180, 13):  # 缎面的斜纹
        c.line([(i, 0), (i + 136, 136)], "#E0626A", 1.2, 0.35, False)
    st = "#F7D680"
    c.line(spline([(18, 112), (40, 92), (66, 84), (92, 62), (128, 52), (160, 28)], False), "#5DA06A", 3)
    for x, y, r in ((36, 84, -50), (58, 100, 30), (112, 44, -70), (134, 66, 20), (150, 48, 40), (78, 54, -30)):
        bean(c, x, y, 13, 6, r, "#4E9A66")
        bean(c, x, y, 9, 3, r, "#8CC987")
    for x, y, R, a, b, d in ((66, 74, 25, "#FBE3EA", "#F2A0B6", "#E06C8E"), (124, 40, 19, "#FFF3E2", "#F9CFA0", "#EFA25E"), (128, 92, 14, "#FBE3EA", "#F2A0B6", "#E06C8E"), (30, 50, 12, "#FFF3E2", "#F9CFA0", "#EFA25E")):
        for ring, col in ((1.0, d), (0.92, b), (0.62, a)):  # 绣线一圈圈往里收
            for q in range(7):
                t = math.tau * (q + (0.5 if ring < 0.7 else 0)) / 7
                c.el(x + R * ring * 0.58 * math.cos(t), y + R * ring * 0.58 * math.sin(t), R * ring * 0.42, c=col)
        for q in range(21):
            t = math.tau * q / 21
            c.line([(x + R * 0.30 * math.cos(t), y + R * 0.30 * math.sin(t)), (x + R * 0.78 * math.cos(t), y + R * 0.78 * math.sin(t))], d, 0.8, 0.5)
        c.el(x, y, R * 0.24, c=st)
        [c.el(x + R * 0.16 * math.cos(q), y + R * 0.16 * math.sin(q), R * 0.06, c="#C98A2E") for q in range(6)]
    c.rect(0, 0, 176, 9, "#E2B04A")
    for x in range(0, 176, 8):
        c.line([(x, 8), (x + 4, 1)], "#FFE9A8", 1.4, 0.9)


@reg("in_bear", 88, 220, edge="milk")
def _(c):
    c.rect(0, 0, 88, 220, "#FFF3E4")
    for j in range(11):
        for i in range(5):
            c.el(8 + i * 20 + (10 if j % 2 else 0), 10 + j * 20, 3, c="#F6C3B0", a=0.8)
    c.el(44, 184, 15, 12, "#F3B7A2")
    [c.el(44 + d, 166 - (4 if abs(d) < 8 else 0), 5, 6, "#F3B7A2") for d in (-17, -6, 6, 17)]


@reg("in_flower", 88, 220, edge="milk")
def _(c):
    c.rect(0, 0, 88, 220, "#F2E2C2")
    for y in range(-88, 220, 13):  # 纳的底子，斜格子针脚
        c.line([(0, y), (88, y + 88)], "#D9BE8E", 1.1, 0.8, False)
        c.line([(88, y), (0, y + 88)], "#D9BE8E", 1.1, 0.8, False)
    c.sakura(44, 182, 17, "#D6606A", "#F7D680", 0)


@reg("sole_blue", 104, 256, edge="phone")
def _(c):
    c.rect(0, 0, 104, 256, "#3F86D6")
    c.wash(0.03, 5)
    for y in range(6, 262, 13):  # 防滑的人字纹
        for a, col, w in ((2.4, "#2B62AC", 5), (0, "#6FAEEA", 4.4)):
            c.line([(8, y + a + 7), (30, y + a - 3), (52, y + a + 7), (74, y + a - 3), (96, y + a + 7)], col, w)
    for y0, y1 in ((112, 146),):
        c.rr(14, y0, 90, y1, 10, "#2F6DBD")
        c.rr(17, y0 + 3, 87, y1 - 3, 8, "#4C93E0")
        c.whale(50, 130, 17, "#BFE0FA", "#EAF6FF", spout=False, eye="#2B62AC")
    for x, y, r in ((30, 40, 9), (66, 214, 11), (38, 76, 6)):  # 踩脏的地方
        c.blob([(x - r, y), (x - 2, y - r * 0.7), (x + r, y - 2), (x + r * 0.4, y + r * 0.8)], "#7F7A86", 0.35)


# ---------------------------------------------------------------- 麦茶和搪瓷杯
@reg("tea", 80, 128, edge="amber")
def _(c):
    c.grad(0, 0, 80, 128, "#D67E1E", "#8C3E0C")
    for x, w, a in ((8, 12, 0.40), (26, 4, 0.30)):  # 四分之一圈重复一次
        c.rr(x, 8, x + w, 118, w / 2, "#F2AE4C", a)
    for x, y in ((50, 92), (62, 60), (44, 40), (70, 104)):
        c.el(x, y, 2.2, c="#FBD893", a=0.7)
    c.rect(0, 0, 80, 5, "#F9D48A")


@reg("tea_top", 96, 96, edge="amber")
def _(c):
    c.rect(0, 0, 96, 96, "#B9681F")
    disc(c, 48, 48, 48, [(0, "#E59A38"), (0.7, "#D27F22"), (0.9, "#B9641A"), (1, "#F0BE6C")])
    c.blob([(24, 36), (36, 24), (54, 20), (48, 28), (34, 36)], "#FBDFA4", 0.7)


@reg("mug", 256, 68, edge="blue")
def _(c):
    c.grad(0, 0, 256, 68, "#FFFEFA", "#F1EFEE")
    for i, x in enumerate((32, 96, 160, 224)):
        if i % 2 == 0:
            c.sakura(x, 35, 16, "#F2919F", "#C94E62", 12)
            for s in (-1, 1):
                bean(c, x + s * 23, 43, 9, 4, 35 * s, "#63AE74")
        else:
            c.whale(x, 38, 14, "#4C86D8", spout=True)
    c.rect(0, 60, 256, 63, "#3E6DB4")
