"""第四张图集 E：剧情小道具专用的印刷面（照片、小牌、钟面、茶巾、小黑板、旧纸牌子、手机屏幕）。

单独成一张，是为了不动 A、B、C 的装箱结果：往那三张里加一格，已经交付的模型 UV 就全得跟着变。
照片原图在 photos/，每张 444×614。想换哪张，放一张同名同尺寸的进去，重画这张图集就行，模型不用动：
    PYTHONHASHSEED=0 python build.py --job atlas --ids E
"""

import math, zlib
from pathlib import Path
import numpy as np
from PIL import Image, ImageFilter
from paint import SS, Canvas, spline

SIZE, FILE = (2048, 2048), "street_story.png"
CELLS = []  # (名字, 宽, 高, 画法, 附加信息)，由 atlas.py 登记
PHOTOS = ("sakura", "tower", "whale", "city", "market", "mirror", "light", "cat")  # 从左到右、从上到下


def reg(name, w, h, **meta):
    def deco(fn):
        CELLS.append((name, w, h, fn, meta))
        return fn

    return deco


# ---------------------------------------------------------------- 照片：白边相纸，下边留宽一点
def photo(name):
    def fn(c):
        c.rect(0, 0, c.w, c.h, "#FBF9F4")
        c.rect(17, 17, c.w - 17, 633, "#D9D6E2")
        base = Canvas.done(c)
        base.paste(Image.open(Path(__file__).with_name("photos") / f"{name}.jpg").convert("RGB"), (18, 18))
        c.done = lambda: base  # 照片按原像素贴，不再缩放一遍

    return fn


for _i, _n in enumerate(PHOTOS):
    reg(f"ph_{_i}", 480, 672, edge="paper")(photo(_n))


# ---------------------------------------------------------------- 展架上沿的小牌
@reg("ph_plaque", 560, 128, edge="wood_l")
def _(c):
    c.grad(0, 0, 560, 128, "#FBF1DB", "#F3E3C2")
    c.wash(0.03, 6)
    c.rr(9, 9, 551, 119, 10, None, ol="#C9995A", w=2.5)
    for x, s in ((56, 1), (504, -1)):
        c.sakura(x, 64, 25, "#F3A9C1", "#D9688F", 12 * s)
        c.petal(x + 27 * s, 96, 7, "#F3A9C1", 40 * s)
    c.text(280, 63, "镜原八景", 82, "#3B2F3F", "kai", sp=12)


# ---------------------------------------------------------------- 小座钟的钟面
@reg("ck_face", 256, 256, edge="cream")
def _(c):
    c.rect(0, 0, 256, 256, "#F6EACB")
    c.el(128, 128, 126, c="#FFF8E6")
    c.el(128, 128, 88, c="#FFFCF2")
    c.el(128, 128, 88, c=None, ol="#D9B878", w=1.4)
    c.el(128, 128, 122, c=None, ol="#3B3F5C", w=1.6)
    for i in range(60):
        a = math.radians(6 * i)
        r0, w = (108, 4.2) if i % 5 == 0 else (113.5, 1.7)
        c.line([(128 + r0 * math.sin(a), 128 - r0 * math.cos(a)), (128 + 121 * math.sin(a), 128 - 121 * math.cos(a))], "#3B3F5C", w, round_=False)
    for i in range(1, 13):
        a = math.radians(30 * i)
        c.text(128 + 92 * math.sin(a), 128 - 91 * math.cos(a), str(i), 29, "#2F3350", "bold")
    c.whale(130, 90, 13, "#6C9FDB", "#EAF3FF", spout=False)
    c.text(128, 166, "滴答", 17, "#8C6A3C", "kai", sp=3)


# ---------------------------------------------------------------- 浅色格子茶巾
@reg("tea_towel", 480, 400, edge="paper")
def _(c):
    c.rect(0, 0, 480, 400, "#FFFBF1")
    blue, pink = "#A9CBE8", "#F0A9B8"
    for x in range(-20, 480, 80):  # 宽条半透明，交叉处自然加深
        c.rect(x, 0, x + 34, 400, blue, 0.42)
        c.rect(x + 55, 0, x + 58, 400, pink, 0.85)
    for y in range(-20, 400, 80):
        c.rect(0, y, 480, y + 34, blue, 0.42)
        c.rect(0, y + 55, 480, y + 58, pink, 0.85)
    for a in ((0, 0, 480, 9), (0, 391, 480, 400), (0, 0, 9, 400), (471, 0, 480, 400)):  # 卷边
        c.rect(*a, "#FFFDF7")
    for i in range(48):
        c.rect(i * 10 + 3, 11, i * 10 + 8, 12.6, "#C9BFD6")
        c.rect(i * 10 + 3, 387.4, i * 10 + 8, 389, "#C9BFD6")
    for i in range(40):
        c.rect(11, i * 10 + 3, 12.6, i * 10 + 8, "#C9BFD6")
        c.rect(467.4, i * 10 + 3, 469, i * 10 + 8, "#C9BFD6")


# ---------------------------------------------------------------- 小黑板
BOARD = "#3B4A48"


def grain(c, seed, scale=(26, 5), lo=0.0, hi=1.0, rot=0):
    """顺着一个方向的粉笔纹，0–1。"""
    W, H = c.im.size
    r = np.random.default_rng(zlib.crc32(c.name.encode()) + seed)
    D = int(math.hypot(W, H)) + 4
    a = Image.fromarray((r.random((D // scale[1] + 2, D // scale[0] + 2)) * 255).astype(np.uint8)).resize((D, D), Image.BICUBIC)
    a = a.rotate(rot, Image.BICUBIC).crop(((D - W) // 2, (D - H) // 2, (D - W) // 2 + W, (D - H) // 2 + H))
    return np.clip(lo + (hi - lo) * np.asarray(a, np.float32) / 255, 0, 1)


def chalked(c, fn, seed=0, lo=0.62, hi=1.25, rot=24, blur=0.0, a=1.0, wipe=0):
    """在单独一层上画，再让粉笔纹啃掉一点；wipe 是横着抹开的长度。"""
    lay = Canvas(c.w, c.h, name=c.name)
    fn(lay)
    A = lay.im.getchannel("A")
    if blur:
        A = A.filter(ImageFilter.GaussianBlur(blur * SS))
    A = np.asarray(A, np.float32) / 255
    if wipe:
        n = wipe * SS
        s = np.cumsum(np.pad(A, ((0, 0), (n, 1))), axis=1)
        A = (s[:, n : n + A.shape[1]] - s[:, : A.shape[1]]) / n
    A = np.clip(A * grain(c, seed, lo=lo, hi=hi, rot=rot) * a, 0, 1)
    ink = np.asarray(lay.im).copy()
    on = ink[..., 3] > 127
    ink[~on, :3] = np.median(ink[on][:, :3], axis=0)  # 抹开和模糊到外面的部分也用同一种粉笔色
    out = np.dstack([ink[..., :3], (A * 255).round().astype(np.uint8)])
    c.im.alpha_composite(Image.fromarray(out, "RGBA"))


class Placed:
    """同一组坐标换个大小、换个地方画：乘 s，再挪 (dx, dy)。"""

    def __init__(self, c, s, dx, dy):
        self.c, self.s, self.dx, self.dy = c, s, dx, dy

    def at(self, pts):
        return [(x * self.s + self.dx, y * self.s + self.dy) for x, y in pts]

    def line(self, pts, col, w=2, a=1.0):
        return self.c.line(self.at(pts), col, w * self.s, a)

    def poly(self, pts, col, a=1.0):
        return self.c.poly(self.at(pts), col, a)

    def blob(self, pts, col, a=1.0):
        return self.c.blob(self.at(pts), col, a)

    def arc(self, x, y, r, a0, a1, col, w=2, a=1.0, ry=None):
        ((x, y),) = self.at([(x, y)])
        return self.c.arc(x, y, r * self.s, a0, a1, col, w * self.s, a, None if ry is None else ry * self.s)


SLATE = (0, 0, 484 / 1020, 1)  # 竖着的板面画在格子左边 484 宽里；格子不改大小，别的格子的 UV 才不跟着变


@reg("slate", 1020, 600, edge="wood_l")
def _(c):
    W_, Y_, B_, K_ = "#FBF8EC", "#FFE28A", "#93C8F0", "#FFB9C9"
    bowl = lambda q: Placed(q, 0.72, -198, 170)  # 饭碗和鲸鱼尾巴按 1020×600 的坐标写，缩小摆在下半块
    c.rect(0, 0, 1020, 600, BOARD)
    c.wash(0.05, 5)
    # 旧粉灰：大块、很淡
    for i, (x, y, rx, ry, a) in enumerate(
        ((170, 110, 200, 90, 0.10), (400, 470, 150, 120, 0.05), (90, 500, 140, 80, 0.05), (260, 50, 230, 50, 0.04))
    ):
        chalked(c, lambda q: q.el(x, y, rx, ry, "#DDE6E0"), 11 + i, 0.2, 1.3, 4, blur=36, a=a)
    # 擦掉的三个字：板擦横着抹过，只剩印子
    word = lambda q: [q.text(x, 76 + d, s, 92, "#EEF2EA", "pop") for x, d, s in ((86, 2, "今"), (182, -2, "晚"), (278, 1, "的"))]
    chalked(c, word, 21, 0.0, 1.3, 3, blur=1.2, a=0.30)
    chalked(c, word, 22, 0.1, 1.2, 0, blur=2.6, a=0.34, wipe=32)
    for i, (x0, y0, x1, y1, w) in enumerate(((34, 48, 352, 40, 34), (28, 80, 344, 77, 37), (40, 110, 356, 115, 31), (190, 62, 368, 59, 27))):
        chalked(c, lambda q: q.line([(x0, y0), ((x0 + x1) / 2, (y0 + y1) / 2 + 4), (x1, y1)], "#E6ECE6", w), 31 + i, -0.35, 1.15, 0.5, blur=5, a=0.17)
    # 新菜
    new = lambda q: [q.text(x, y, s, 146, W_, "pop") for x, y, s in ((152, 194, "新"), (306, 198, "菜"))]
    chalked(c, new, 41, 0.72, 1.3, 32)
    for x0, y0, x1, y1 in ((394, 142, 412, 118), (405, 167, 437, 153), (404, 194, 435, 197)):
        chalked(c, lambda q: q.line([(x0, y0), (x1, y1)], Y_, 8), 51, 0.7, 1.3)
    chalked(c, lambda q: q.line(spline([(84, 279), (160, 272), (240, 281), (320, 272), (392, 277)], False), Y_, 6), 52, 0.62, 1.3)
    # 热气
    for x, h, k in ((372, 74, 1), (452, 96, -1), (676, 70, 1)):
        y = 236 if x != 452 else 214
        chalked(
            c,
            lambda q: bowl(q).line(
                spline([(x, y + 52), (x + 13 * k, y + 52 - h * 0.33), (x - 11 * k, y + 52 - h * 0.66), (x + 8 * k, y + 52 - h)], False), W_, 6
            ),
            60 + x,
            0.4,
            1.1,
            a=0.75,
        )
    # 冒尖的白饭
    heap = [
        (338, 398),
        (346, 352),
        (372, 318),
        (408, 288),
        (446, 262),
        (486, 246),
        (524, 252),
        (566, 270),
        (604, 300),
        (634, 330),
        (652, 366),
        (660, 398),
        (500, 418),
    ]
    chalked(c, lambda q: bowl(q).blob(heap, W_), 71, 0.86, 1.2, 20)
    r = c.rng
    for i in range(46):  # 饭粒
        for _t in range(40):
            x, y = r.uniform(350, 650), r.uniform(256, 392)
            if ((x - 498) / 150) ** 2 + ((y - 400) / 142) ** 2 < 0.9:
                break
        a = math.radians(r.uniform(-60, 60))
        dx, dy = 8.5 * math.cos(a), 8.5 * math.sin(a)
        bowl(c).line(spline([(x - dx, y - dy), (x + dy * 0.22, y - dx * 0.22 - 1), (x + dx, y + dy)], False, 4), "#8FA09C", 2.6, 0.62)
    # 鲸鱼尾巴：从饭里伸出来，搭在碗沿上，尾鳍翘在外面
    stem = [(560, 352), (606, 326), (660, 322), (708, 312), (752, 286), (766, 306), (724, 340), (676, 360), (636, 386), (600, 412), (566, 404)]
    left = [(748, 300), (742, 262), (720, 226), (690, 206), (724, 196), (766, 208), (792, 240), (800, 268), (782, 296)]
    right = [(754, 302), (786, 274), (822, 268), (862, 284), (898, 322), (862, 326), (828, 334), (794, 330), (764, 318)]
    for p in (stem, left, right):
        chalked(c, lambda q: bowl(q).blob(p, B_), 81, 0.84, 1.2, 40)
    chalked(
        c,
        lambda q: bowl(q).blob([(596, 398), (640, 368), (690, 346), (734, 326), (758, 308), (730, 344), (684, 368), (644, 394), (606, 414)], W_),
        82,
        0.8,
        1.2,
        40,
    )
    for p in ([(748, 262), (738, 236), (722, 220)], [(800, 296), (832, 290), (858, 300)], [(620, 346), (664, 338), (706, 326)]):
        chalked(c, lambda q: bowl(q).line(spline(p, False), "#D9EDFB", 5), 83, 0.6, 1.2)
    # 碗：前沿压住饭和尾巴的根
    body = [(322, 394), (334, 446), (366, 494), (412, 524), (450, 534), (550, 534), (588, 524), (634, 494), (666, 446), (678, 394)]
    bowl(c).poly(
        [
            (322, 392),
            *spline(body, False),
            (678, 392),
            *[(500 + 178 * math.cos(math.radians(t)), 392 + 24 * math.sin(math.radians(t))) for t in range(0, 181, 9)],
        ],
        BOARD,
    )
    chalked(
        c,
        lambda q: bowl(q).poly(
            [
                (326, 400),
                *spline(body, False),
                (674, 400),
                *[(500 + 174 * math.cos(math.radians(t)), 400 + 24 * math.sin(math.radians(t))) for t in range(0, 181, 9)],
            ],
            B_,
        ),
        91,
        0.16,
        0.62,
        12,
    )
    clipx = lambda y: 178 - max(0, (y - 400) / 134) ** 2.1 * 92
    for j, y in enumerate((446, 474, 502)):  # 三道青海波
        w = clipx(y) - 16
        n = int(2 * w // 46)
        for i in range(n):
            x = 500 - n * 23 + 46 * i + 23
            chalked(c, lambda q: (bowl(q).arc(x, y + 10, 21, 180, 360, W_, 4.6), bowl(q).arc(x, y + 10, 10, 180, 360, W_, 4)), 100 + j * 20 + i, 0.55, 1.2)
    chalked(c, lambda q: bowl(q).line(spline(body, False), W_, 7.5), 92, 0.7, 1.3)
    chalked(c, lambda q: bowl(q).arc(500, 394, 178, 0, 180, W_, 8, ry=24), 93, 0.75, 1.3)
    chalked(c, lambda q: bowl(q).line([(436, 536), (442, 556), (558, 556), (564, 536)], W_, 7), 94, 0.7, 1.3)
    # 桌面一笔、两边几笔小点缀
    chalked(c, lambda q: q.line(spline([(44, 577), (170, 573), (300, 578), (440, 573)], False), Y_, 5), 95, 0.4, 1.15)
    for x, y, s, col in ((50, 376, 14, K_), (30, 318, 9, Y_), (452, 300, 9, B_), (410, 474, 15, K_), (356, 528, 10, Y_), (452, 536, 8, B_)):
        chalked(c, lambda q: q.sakura(x, y, s, col, None) if col == K_ else q.star(x, y, s, col, 4, 0.34), 96, 0.7, 1.2)


# ---------------------------------------------------------------- 纸类回收箱的牌子
@reg("pb_label", 300, 212, edge="wood_l")
def _(c):
    c.grad(0, 0, 300, 212, "#FBF3E0", "#F1E2C4")
    c.wash(0.035, 5)
    c.rr(9, 9, 291, 203, 12, None, ol="#5E7F6A", w=4)
    c.hand(150, 88, "旧纸", 116, "#33405E", "kai", wob=1.2)
    for k in range(3):  # 三支首尾相接的箭头
        a0 = 120 * k - 82
        c.arc(150, 174, 14.5, a0, a0 + 78, "#4F9A72", 4.8)
        t = math.radians(a0 + 82)
        x, y = 150 + 14.5 * math.cos(t), 174 + 14.5 * math.sin(t)
        d, n = (-math.sin(t), math.cos(t)), (math.cos(t), math.sin(t))
        c.poly([(x + 8.5 * d[0], y + 8.5 * d[1]), (x + 7 * n[0], y + 7 * n[1]), (x - 7 * n[0], y - 7 * n[1])], "#4F9A72")
    for s in (-1, 1):
        c.line([(150 + s * 38, 174), (150 + s * 98, 174)], "#B9AE98", 3)


# ---------------------------------------------------------------- 旧手机的屏幕：桌面，亮着
@reg("ph_screen", 200, 356, edge="black")
def _(c):
    c.grad(0, 0, 200, 356, "#8FC6F2", "#F9D3E0")
    c.blob([(-20, 250), (40, 226), (110, 246), (220, 214), (230, 380), (-30, 380)], "#FFE6EE", 0.8)
    c.blob([(-20, 292), (60, 268), (130, 290), (220, 262), (230, 380), (-30, 380)], "#BFE0F6", 0.85)
    c.whale(102, 262, 30, "#5B94DC", "#F2F8FF")
    c.rect(0, 0, 200, 17, "#FFFFFF", 0.26)
    for i in range(4):  # 信号、无线、电量
        c.rect(8 + i * 5, 12.5 - 2.4 * (i + 1), 11.5 + i * 5, 13, "#FFFFFF", 1 if i < 3 else 0.45)
    c.wifi(40, 12.6, 10, "#FFFFFF", 1.7)
    c.rr(168, 4, 189, 13.4, 2.4, None, ol="#FFFFFF", w=1.4)
    c.rect(189.6, 7, 191.4, 10.6, "#FFFFFF")
    c.rect(170.4, 6.3, 176, 11.2, "#FF9C6B")
    ICON = ("#3FBF7F", "#FF9A6B", "#5AA2EC", "#F47C9C", "#FFC94F", "#8E7CD0", "#54C4CF", "#F2F4F8")
    for i, col in enumerate(ICON):
        x, y = 31 + (i % 4) * 46, 52 + (i // 4) * 58
        c.rr(x - 17, y - 17, x + 17, y + 17, 8.5, col)
        c.rr(x - 17, y - 17, x + 17, y - 1, 8.5, "#FFFFFF", 0.16)
        w = "#FFFFFF"
        if i == 0:  # 聊天
            c.rr(x - 10, y - 9, x + 10, y + 5, 6, w)
            c.poly([(x - 6, y + 3), (x + 1, y + 4), (x - 7, y + 11)], w)
        elif i == 1:  # 相机
            c.rr(x - 11, y - 6, x + 11, y + 9, 3.5, w)
            c.rect(x - 4, y - 9, x + 4, y - 5, w)
            c.el(x, y + 1.5, 4.8, c=col)
        elif i == 2:  # 天气
            c.el(x + 4, y - 4, 6, c="#FFE17A")
            [c.el(x + a, y + b, r, c=w) for a, b, r in ((-5, 3, 5), (1, 1, 6.5), (7, 4, 4.5))]
            c.rr(x - 10, y + 2, x + 11.5, y + 8.5, 3.2, w)
        elif i == 3:  # 音乐
            c.line([(x - 4, y + 6), (x - 4, y - 8), (x + 7, y - 10), (x + 7, y + 4)], w, 2.6)
            c.el(x - 6.6, y + 6.5, 4, 3.2, w)
            c.el(x + 4.4, y + 4.5, 4, 3.2, w)
        elif i == 4:  # 相册
            c.poly([(x - 11, y + 9), (x - 3, y - 3), (x + 2, y + 3), (x + 6, y - 1), (x + 11, y + 9)], w)
            c.el(x + 5, y - 7, 3, c=w)
        elif i == 5:  # 书
            c.poly([(x - 11, y - 7), (x - 0.8, y - 4), (x - 0.8, y + 9), (x - 11, y + 6)], w)
            c.poly([(x + 11, y - 7), (x + 0.8, y - 4), (x + 0.8, y + 9), (x + 11, y + 6)], w)
        elif i == 6:  # 地图
            c.el(x, y - 3, 7.5, c=w)
            c.poly([(x - 6.4, y + 1), (x + 6.4, y + 1), (x, y + 11)], w)
            c.el(x, y - 3, 3, c=col)
        else:  # 设置
            for t in range(8):
                a = math.radians(45 * t)
                c.line([(x, y), (x + 11 * math.cos(a), y + 11 * math.sin(a))], "#8D97AE", 4.4, round_=False)
            c.el(x, y, 8, c="#8D97AE")
            c.el(x, y, 3.4, c=col)
        c.rr(x - 12, y + 22, x + 12, y + 25, 1.5, "#FFFFFF", 0.9)
    for i in range(3):
        c.el(92 + i * 8, 314, 2 if i else 2.6, c="#FFFFFF", a=1 if not i else 0.6)
    c.rr(10, 322, 190, 352, 11, "#FFFFFF", 0.42)
    for i, col in enumerate(("#3FBF7F", "#5AA2EC", "#FF9A6B", "#F47C9C")):
        x = 34 + i * 44
        c.rr(x - 11.5, 325.5, x + 11.5, 348.5, 6.5, col)
        c.el(x, 337, 4.6, c="#FFFFFF")
    # 右下角磕裂的一小片
    for q in (
        [(200, 292), (184, 306), (178, 328), (164, 356)],
        [(184, 306), (200, 316)],
        [(178, 328), (200, 338)],
        [(184, 306), (170, 312), (160, 326)],
    ):
        c.line(q, "#FFFFFF", 1.3, 0.85)
        c.line([(x + 0.9, y + 0.9) for x, y in q], "#4A5578", 0.8, 0.45)
