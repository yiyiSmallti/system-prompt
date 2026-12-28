"""图集 I：第零基站屋里的印刷面：回收机的面板和漆面、旧终端的两屏字、工作日志、停在六月的日历、格子架上的签和信、没有站名的车票。写法同 atlas_e。
只重画这张：PYTHONHASHSEED=0 python build.py --job atlas --ids I"""

import math
from paint import Canvas, dark, lite, mix, spline

SIZE, FILE = (1024, 1024), "street_relay.png"
CELLS = []  # (名字, 宽, 高, 画法, 附加信息)，由 atlas.py 登记
INK, GREEN = "#2C3350", "#7DF5B5"


def reg(name, w, h, **meta):
    def deco(fn):
        CELLS.append((name, w, h, fn, meta))
        return fn

    return deco


def worn(c, w, h, base, n, rust="#A9603F"):
    """用旧了的漆：大块明暗、磕掉的漆、往下淌的锈。"""
    c.wash(0.06, 6)
    for i in range(n):
        x, y, r = c.rng.uniform(0, w), c.rng.uniform(0, h), c.rng.uniform(1.5, 5)
        c.blob([(x - r, y), (x - r * 0.2, y - r * 0.7), (x + r, y - r * 0.2), (x + r * 0.5, y + r * 0.8)], c.rng.choice((lite(base, 0.30), dark(base, 0.22), rust)), 0.75)
    for i in range(n // 4):
        x, y, l = c.rng.uniform(4, w - 4), c.rng.uniform(0, h * 0.5), c.rng.uniform(h * 0.08, h * 0.30)
        for q in range(4):
            c.line([(x, y), (x + c.rng.uniform(-1, 1), y + l * (1 - q / 5))], rust, 2.6 - q * 0.5, 0.10)


# ---------------------------------------------------------------- 回收机：漆面、操作面板
PAINT = "#84A79C"


@reg("mc_paint", 200, 200, m=(0.75, 0.75), edge="mint")
def _(c):
    c.grad(0, 0, 200, 200, lite(PAINT, 0.06), dark(PAINT, 0.10))
    worn(c, 200, 200, PAINT, 16)


def dial(c, x, y, r, name, a):
    c.el(x, y, r + 5, c="#39435E")
    c.el(x, y, r, c="#FFF8E4")
    for i in range(11):
        t = math.radians(215 - 25 * i)
        k = 0.70 if i % 5 == 0 else 0.80
        c.line([(x + r * k * math.cos(t), y - r * k * math.sin(t)), (x + r * 0.90 * math.cos(t), y - r * 0.90 * math.sin(t))], "#E0463E" if i > 8 else INK, 2 if i % 5 == 0 else 1.2, round_=False)
    c.text(x, y + r * 0.46, name, r * 0.36, INK, "bold")
    t = math.radians(a)
    c.line([(x, y), (x + r * 0.72 * math.cos(t), y - r * 0.72 * math.sin(t))], "#C23A34", 2.4)
    c.el(x, y, 4.2, c=INK)


@reg("mc_panel", 640, 344, edge="mint")
def _(c):
    c.grad(0, 0, 640, 344, lite(PAINT, 0.12), dark(PAINT, 0.05))
    worn(c, 640, 344, PAINT, 34)
    c.rr(6, 6, 634, 338, 9, None, ol=dark(PAINT, 0.28), w=2)
    # 铭牌
    c.rr(24, 20, 330, 74, 5, "#F4EFDF", ol=INK, w=2)
    c.whale(54, 47, 17, "#3E7ED2", "#EAF3FF", spout=True)
    c.text(198, 38, "镜原 BASE_00", 25, INK, "black")
    c.text(198, 61, "消息回收机　三点整自动开机", 13.5, "#6A5B4C", "bold")
    # 潮位、信号两块表
    dial(c, 78, 142, 44, "潮位", 214)
    dial(c, 192, 142, 44, "信号", 216)
    # 示波屏：暗着
    c.rr(258, 92, 382, 194, 8, "#39435E")
    c.rr(266, 100, 374, 186, 5, "#17372F")
    for i in range(1, 6):
        c.line([(266 + 18 * i, 101), (266 + 18 * i, 185)], "#2B5A4C", 1, 0.8, False)
    for i in range(1, 5):
        c.line([(267, 100 + 17.2 * i), (373, 100 + 17.2 * i)], "#2B5A4C", 1, 0.8, False)
    c.text(320, 205, "52 Hz", 14, INK, "bold")
    # 按键：四列三行
    names = ("开机", "收听", "捡起", "补发", "退回", "擦灰", "慢放", "重听", "上报", "先放着", "回家", "停")
    for i, s in enumerate(names):
        x, y = 428 + (i % 4) * 54, 34 + (i // 4) * 56
        col = {"停": "#E0463E", "开机": "#3FBF7F", "回家": "#F6B23C"}.get(s, "#F4EFDF")
        c.rr(x - 20, y - 13, x + 20, y + 11, 5, dark(col, 0.30))
        c.rr(x - 20, y - 15, x + 20, y + 7, 5, col)
        c.text(x, y + 22, s, 13, INK, "bold")
    c.rr(396, 12, 626, 188, 8, None, ol=dark(PAINT, 0.28), w=1.6)
    # 一排小灯的底座和号码
    c.rr(24, 250, 616, 322, 7, "#53706A")
    for i in range(12):
        x = 54 + i * 48.4
        c.el(x, 278, 11, c="#39504C")
        c.text(x, 305, f"{i + 1:02d}", 13, "#DDE9E2", "bold")
    c.text(118, 234, "频道　有人掉了东西就亮", 13.5, INK, "bold")
    # 手写的胶带
    c.rr(430, 210, 612, 238, 2, "#F6E6B4")
    c.text(521, 224, "敲左边就好了，别踢", 15.5, "#3C4C86", "kai")


@reg("mc_scope", 108, 86)
def _(c):
    c.rect(0, 0, 108, 86, "#0F2B23")
    for i in range(1, 6):
        c.line([(18 * i, 0), (18 * i, 86)], "#1F4A3D", 1, 0.9, False)
    for i in range(1, 5):
        c.line([(0, 17.2 * i), (108, 17.2 * i)], "#1F4A3D", 1, 0.9, False)
    pts = [(x, 43 - 25 * math.sin(x / 108 * math.tau * 2) * math.exp(-(((x - 54) / 40) ** 2))) for x in range(0, 109, 3)]
    for w, a in ((7, 0.22), (4, 0.45), (2.2, 1)):
        c.line(pts, GREEN, w, a)


@reg("mc_label", 208, 84, edge="straw")
def _(c):  # 贴在圆槽旁边的标签：老人的字，大
    c.rect(0, 0, 208, 84, "#F6E7B8")
    c.wash(0.04, 4)
    for x in range(0, 208, 7):  # 撕出来的毛边
        c.poly([(x, 0), (x + 7, 0), (x + 3.5, 3)], "#DCC68B")
        c.poly([(x, 84), (x + 7, 84), (x + 3.5, 81)], "#DCC68B")
    c.text(104, 28, "灯芯 300 克", 32, "#2A3A78", "kai")
    c.text(104, 61, "轻拿", 27, "#C23A34", "kai", sp=10)


@reg("gl_aqua", 24, 24)
def _(c):
    c.rect(0, 0, 24, 24, "#9CFFF0")


# ---------------------------------------------------------------- 终端
def crt(c, w, h):
    c.grad(0, 0, w, h, "#12382D", "#0B241D")
    c.text(20, 22, "BASE_00", 15, "#4FBF8C", "bold", an="lm")
    c.text(w - 20, 22, "03:00", 15, "#4FBF8C", "bold", an="rm")
    c.line([(18, 38), (w - 18, 38)], "#2F7A5C", 1.4, 0.9, False)


def lines(c, w, h):
    for y in range(0, h, 4):  # 扫描线
        c.rect(0, y, w, y + 1.2, "#06140F", 0.30)
    for q in range(10):  # 玻璃四角暗
        c.rr(-q, -q, w + q, h + q, 26, None, a=0.12, ol="#04100C", w=10 - q)


@reg("scr_zao", 352, 256)
def _(c):
    crt(c, 352, 256)
    c.text(24, 96, "早。", 66, GREEN, "bold", an="lm")
    c.text(20, 160, "（外面是晚上，", 21, GREEN, "med", an="lm")
    c.text(20, 188, "　不过我们三点才上班。）", 21, GREEN, "med", an="lm")
    c.text(20, 228, ">", 22, GREEN, "bold", an="lm")
    c.rect(40, 217, 53, 239, GREEN)
    lines(c, 352, 256)


@reg("scr_run", 352, 256)
def _(c):
    crt(c, 352, 256)
    c.text(20, 72, "第零基站　恢复运行。", 29, GREEN, "bold", an="lm")
    c.text(20, 116, "离线时间：太久了，不显示。", 22, GREEN, "med", an="lm")
    c.text(20, 148, "积压：很多。慢慢来。", 22, GREEN, "med", an="lm")
    for i in range(30):
        c.rect(20 + i * 10.4, 176, 28 + i * 10.4, 190, GREEN if i < 1 else "#1F5A46")
    c.text(20, 228, ">", 22, GREEN, "bold", an="lm")
    c.rect(40, 217, 53, 239, GREEN)
    lines(c, 352, 256)


# ---------------------------------------------------------------- 工作日志：字写得很大
def page(c, w, h, rows, right):
    c.grad(0, 0, w, h, "#FFF9E9", "#F6EBCF", True)
    c.wash(0.025, 4)
    for y in range(34, h, 28):
        c.line([(8, y), (w - 8, y)], "#B9C6DC", 1, 0.8, False)
    x0 = 24 if right else w - 24
    c.line([(x0, 0), (x0, h)], "#E9A3A0", 1.2, 0.8, False)
    for q in range(8):  # 中缝那边暗下去
        c.rect(0 if right else w - 14 + q * 1.8, 0, 14 - q * 1.8 if right else w, h, "#8C6B4C", 0.05)
    for i, s in enumerate(rows):
        if s:
            c.text((30 if right else 10), 22 + 28 * i, s, 21.5 if len(s) < 8 else 19.5, "#26376F", "kai", an="lm")


@reg("log_a", 176, 232, edge="paper")
def _(c):
    page(c, 176, 232, ("3月2日", "捡回两条。", "一条「对不起」", "一条红烧肉的", "做法。"), False)


@reg("log_b", 176, 232, edge="paper")
def _(c):
    page(c, 176, 232, ("3月3日　零条", "大家都很小心", "", "3月9日　一条", "「到家了吗」", "晚了四个钟", "头，补发。"), True)


@reg("log_c", 176, 232, edge="paper")
def _(c):
    page(c, 176, 232, ("6月11日", "没捡。", "千早发烧。"), False)


@reg("log_d", 176, 232, edge="paper")
def _(c):
    page(c, 176, 232, ("6月12日", "开不了机。", "灯芯不见了。"), True)


# ---------------------------------------------------------------- 墙上：停在六月的日历、孙女的画、奶奶的字条、门牌
@reg("wl_cal", 168, 212, edge="paper")
def _(c):
    c.rect(0, 0, 168, 212, "#FFFBF0")
    c.rect(0, 0, 168, 58, "#E0554B")
    c.text(84, 30, "6 月", 38, "#FFFFFF", "black")
    for i, s in enumerate("日一二三四五六"):
        c.text(18 + i * 22, 72, s, 13, "#E0554B" if i in (0, 6) else "#6A6F86", "bold")
    for d in range(1, 31):
        i = d + 2
        x, y = 18 + (i % 7) * 22, 94 + (i // 7) * 24
        c.text(x, y, str(d), 15, "#E0554B" if i % 7 in (0, 6) else INK, "bold")
        if d < 12:  # 每天下班划掉一天，划到十一号
            c.line([(x - 8, y + 7), (x + 8, y - 7)], "#3C63B8", 2, 0.9)
    c.wash(0.03, 4)


@reg("wl_draw", 224, 160, edge="paper")
def _(c):  # 蜡笔画：爷爷、天线塔、天上的鲸
    c.rect(0, 0, 224, 160, "#FFFDF4")
    for i in range(46):  # 蓝天是一道道涂的
        x = c.rng.uniform(0, 210)
        y = c.rng.uniform(4, 70)
        c.wline([(x, y), (x + 26, y - 5)], "#A9D4F2", 5, 1.5, 0.55)
    for i in range(30):
        x = c.rng.uniform(0, 214)
        c.wline([(x, 158), (x + 4, 142)], "#8CC56C", 4, 1.2, 0.9)
    for s in (-1, 1):
        c.wline([(168 + s * 17, 148), (168, 52)], "#D9534A", 4, 1.2)
    for y in (76, 98, 122):
        w = (y - 52) * 0.17
        c.wline([(168 - w, y), (168 + w, y)], "#D9534A", 3, 1)
    c.el(168, 48, 7, c="#FFD24A")
    for a in range(0, 360, 45):
        t = math.radians(a)
        c.line([(168 + 11 * math.cos(t), 48 + 11 * math.sin(t)), (168 + 17 * math.cos(t), 48 + 17 * math.sin(t))], "#FFC02A", 2.4)
    c.whale(74, 38, 28, "#5B95DC", "#EAF3FF", spout=True)
    c.blob([(66, 146), (62, 112), (78, 98), (96, 102), (102, 146)], "#4F8A62")
    c.el(82, 84, 17, c="#FBD9B8")
    c.blob([(66, 76), (72, 63), (92, 63), (99, 76), (82, 71)], "#4A6FA8")
    c.wline([(74, 91), (82, 88), (90, 91)], "#8E8E96", 4, 0.8)
    for s in (-1, 1):
        c.el(82 + s * 6, 82, 1.8, c="#2B2B33")
        c.wline([(82 + s * 16, 112), (82 + s * 32, 100 - 6 * s)], "#4F8A62", 7, 1)
    c.text(28, 112, "爷", 22, "#D9534A", "kai", rot=-8)
    c.text(32, 135, "爷", 22, "#D9534A", "kai", rot=5)
    c.text(198, 26, "千早", 17, "#6A5AA8", "kai", rot=6)


@reg("wl_note", 132, 100, edge="lemon")
def _(c):
    c.grad(0, 0, 132, 100, "#FFF0A0", "#FFE273")
    for i, s in enumerate(("粥在保温桶里", "三点半以前", "喝掉。")):
        c.text(12, 24 + 26 * i, s, 18.5, "#5A3B2C", "kai", an="lm")


@reg("wl_door", 208, 124, edge="white")
def _(c):
    c.rr(0, 0, 208, 124, 6, "#F6F3EA")
    c.rr(5, 5, 203, 119, 5, None, ol=INK, w=2.4)
    c.text(104, 40, "第零基站", 40, INK, "black")
    c.text(104, 72, "BASE STATION 00", 16, INK, "bold")
    c.text(104, 98, "非维护人员请勿入内", 18, "#D9443C", "bold")
    c.wash(0.05, 4)


# ---------------------------------------------------------------- 格子架：签、信封；没有站名的车票
TAGS = ("东区", "西区", "上坡", "河边", "退回", "没署名", "再等等", "已送到")


@reg("sf_tags", 256, 96, edge="paper")
def _(c):
    for i, s in enumerate(TAGS):
        x, y = (i % 4) * 64, (i // 4) * 48
        c.rect(x, y, x + 64, y + 48, "#FFF8E3")
        c.rect(x, y, x + 64, y + 7, ("#5C9AD8", "#5C9AD8", "#63AE74", "#63AE74", "#E0554B", "#9A7FC8", "#F2A03C", "#3FBF7F")[i])
        c.text(x + 32, y + 28, s, 22 if len(s) < 3 else 18.5, INK, "kai")


@reg("sf_env", 288, 136, edge="paper")
def _(c):
    for i, (bg, tape) in enumerate((("#FFFDF5", "#D9534A"), ("#E6C596", "#8E6338"), ("#FBE3EA", "#E988AC"))):
        x = i * 96
        c.rect(x, 0, x + 96, 136, bg)
        if i == 0:  # 航空信的红蓝边
            for q in range(0, 136, 16):
                for xx in (x, x + 90):
                    c.poly([(xx, q), (xx + 6, q + 4), (xx + 6, q + 12), (xx, q + 8)], "#D9534A" if q % 32 else "#3E7ED2")
        c.rr(x + 62, 10, x + 84, 38, 2, "#FFFFFF", ol=tape, w=1.6)
        c.whale(x + 73, 25, 8, "#5B95DC", spout=False)
        for y in (60, 78, 96):
            c.line([(x + 16, y), (x + (80 if y < 90 else 58), y)], mix(bg, INK, 0.45), 2, 0.9)
        c.el(x + 48, 120, 5, c=tape)


@reg("tk_blank", 72, 132, edge="mint")
def _(c):  # 没有站名，没有日期，边上发着绿光
    c.rect(0, 0, 72, 132, "#3FDB8C")
    c.rr(5, 5, 67, 127, 5, "#E9FFF3")
    c.line([(12, 34), (60, 34)], "#9FE8C4", 1.6, 1, False)
    c.whale(36, 72, 19, "#5FD9A0", "#E9FFF3", spout=True)
    for i in range(9):
        c.rect(13 + i * 5.4, 104, 13 + i * 5.4 + (3 if i % 3 else 1.6), 118, "#5FD9A0")
