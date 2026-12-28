"""图集 K：「环线」末班车用的印刷面：写了又划掉的运行日志、电车窗外夜里的海。写法同 atlas_e。
只重画这张：PYTHONHASHSEED=0 python build.py --job atlas --ids K"""

import math

SIZE, FILE = (512, 512), "street_loop.png"
CELLS = []  # (名字, 宽, 高, 画法, 附加信息)，由 atlas.py 登记
INK, PEN = "#2C3350", "#26376F"


def reg(name, w, h, **meta):
    def deco(fn):
        CELLS.append((name, w, h, fn, meta))
        return fn

    return deco


def form(c, title, right):
    """站里印好的表格纸：抬头、三栏、横线。"""
    w, h = c.w, c.h
    c.grad(0, 0, w, h, "#FDF8EA", "#F3EAD2", True)
    c.wash(0.025, 4)
    for q in range(8):  # 中缝那边暗下去
        c.rect(0 if right else w - 14 + q * 1.8, 0, 14 - q * 1.8 if right else w, h, "#8C6B4C", 0.05)
    x0, x1 = (16, w - 8) if right else (8, w - 16)
    c.text((x0 + x1) / 2, 15, title, 12.5, "#3E6B5C", "black", sp=1)
    c.rect(x0, 26, x1, 28, "#5C8F7E")
    return x0, x1


@reg("lp_log_a", 176, 232, edge="paper")
def _(c):  # 左页：每一天都一样
    x0, x1 = form(c, "镜原站　运行日志", False)
    cols = (x0 + 2, x0 + 45, x0 + 98)
    for x, s in zip(cols, ("日期", "末班车", "本站异常")):
        c.text(x, 37, s, 9.5, "#5C8F7E", "bold", an="lm")
    for i in range(8):
        y = 58 + i * 22
        c.line([(x0, y + 10), (x1, y + 10)], "#A9C6BA", 1, 0.8, False)
        for x, s in zip(cols, (f"5月{23 + i}日", "23:58", "无。")):
            c.text(x, y, s, 14.5, PEN, "kai", an="lm", rot=c.rng.uniform(-1.2, 1.2))
        c.line([(x1 - 13, y), (x1 - 9, y + 5), (x1 - 2, y - 6)], "#C23A34", 1.8, 0.85)  # 指差确认完打的勾
    for x in cols[1:]:
        c.line([(x - 4, 30), (x - 4, 222)], "#A9C6BA", 1, 0.8, False)


@reg("lp_log_b", 176, 232, edge="paper")
def _(c):  # 右页：本子的最后一页
    x0, x1 = form(c, "（最后一页）", True)
    for i in range(7):
        c.line([(x0, 62 + i * 26), (x1, 62 + i * 26)], "#A9C6BA", 1, 0.8, False)
    c.text(x0 + 4, 50, "本站　异常：无。", 17.5, PEN, "kai", an="lm")
    r = c.rng
    c.blob([(20, 84), (60, 70), (118, 72), (166, 84), (168, 170), (120, 196), (54, 190), (22, 168)], "#D9CDB4", 0.55)  # 擦、划太多次，纸面起毛发灰
    c.blob([(40, 100), (90, 88), (150, 98), (152, 160), (96, 178), (38, 164)], "#C9BCA3", 0.45)
    for i, y in enumerate((84, 108, 133, 158)):  # 写了，划掉，再写
        for q in range(3):
            c.text(x0 + 5 + r.uniform(-2, 2), y + r.uniform(-2, 2), "5月31日　退休。", 17.5, PEN, "kai", an="lm", rot=r.uniform(-2, 2), a=(0.35, 0.45, 0.95)[q])
        for q in range(5 - i):
            a, b = r.uniform(-5, 5), r.uniform(-5, 5)
            c.wline([(x0 + r.uniform(0, 8), y + a), ((x0 + x1) / 2, y + (a + b) / 2 + r.uniform(-2, 2)), (x1 - r.uniform(2, 14), y + b)], PEN, r.uniform(1.6, 2.6), 1.6, 0.9)
    # 划破的两道口子：底下那张纸露出来
    for p in (((58, 96), (92, 92), (112, 97), (90, 99)), ((96, 146), (126, 143), (141, 148), (120, 150))):
        c.poly(p, "#8F816A", 0.9)
        c.line([p[0], p[1], p[2]], "#FFFDF4", 1.6, 0.95)
    c.text(x0 + 5, 186, "5月31日　退休。", 17.5, PEN, "kai", an="lm", rot=-1)
    c.wline([(x0 + 2, 187), (x0 + 58, 184), (x0 + 84, 186)], PEN, 2.2, 1.2)  # 正划到一半
    c.el(x0 + 85, 186, 2.2, c=PEN)


@reg("lp_sea", 128, 248)
def _(c):
    """窗外的夜海，地平线在正中。颜色要被游戏里的夜色（0.15, 0.20, 0.42）乘一遍，所以这里画得浅。"""
    c.grad(0, 0, 128, 70, "#4E5D86", "#8C9CBE")
    c.grad(0, 70, 128, 124, "#8C9CBE", "#FFFFFF")
    c.grad(0, 124, 128, 150, "#76849F", "#4A5673")
    c.grad(0, 150, 128, 248, "#4A5673", "#222A40")
    r = c.rng
    for i in range(6):  # 天边几道薄云
        y, x, l = r.uniform(74, 116), r.uniform(-20, 90), r.uniform(40, 90)
        c.el(x + l / 2, y, l / 2, r.uniform(1.4, 3.4), c="#5F6F98", a=0.28)
    for i in range(150):  # 水面的细纹：越近越长、越疏
        t = r.uniform(0, 1) ** 1.7
        y = 126 + 120 * t
        l = 3 + 26 * t
        x = r.uniform(-l, 128)
        c.line([(x, y), (x + l, y)], r.choice(("#B9C4D8", "#2E3850", "#93A1BC")), 0.7 + 1.1 * t, 0.15 + 0.13 * (1 - t), False)


# ---------------------------------------------------------------- 老街钟表铺门口的修表台
@reg("clk_sign", 208, 60, edge="leaf_dd")
def _(c):
    c.rect(0, 0, 208, 60, "#24543F")
    c.wash(0.03, 3)
    c.rr(5, 5, 203, 55, 6, "#24543F", 1, "#D9B25C", 1.6)
    c.text(78, 31, "滴答修表", 30, "#F6E7BE", "black", sp=3)
    c.line([(150, 14), (150, 46)], "#D9B25C", 1.2, 0.9, False)
    c.text(176, 22, "校时", 13, "#F6E7BE", "bold", sp=2)
    c.text(176, 40, "换电池", 11, "#E3CB92", "bold", sp=1)


@reg("clk_dial", 84, 84, edge="ivory")
def _(c):  # 没有指针的表盘
    c.rect(0, 0, 84, 84, "#FBF5E4")
    c.el(42, 42, 39.5, c="#FFFDF4", ol="#CDB88A", w=1.4)
    for i in range(60):
        a = math.radians(i * 6)
        r0 = 33.5 if i % 5 else 31
        c.line([(42 + r0 * math.sin(a), 42 - r0 * math.cos(a)), (42 + 36 * math.sin(a), 42 - 36 * math.cos(a))], "#4A4460", 0.8 if i % 5 else 2.0, 0.95, False)
    for i, s in enumerate(("12", "1", "2", "3", "4", "5", "6", "7", "8", "9", "10", "11")):
        a = math.radians(i * 30)
        c.text(42 + 24.5 * math.sin(a), 42 - 24.5 * math.cos(a), s, 10.5, "#3A3552", "bold")


@reg("clk_cal", 104, 128, edge="paper")
def _(c):  # 每一格两个小勾：早上一个，晚上一个
    c.rect(0, 0, 104, 128, "#FFFCF2")
    c.rect(0, 0, 104, 24, "#C8443B")
    c.text(52, 12, "四　月", 15, "#FFF6E2", "black")
    for q in range(7):
        c.text(11 + q * 13.7, 31, "日一二三四五六"[q], 8, "#C8443B" if q in (0, 6) else "#6B6480", "bold")
    r = c.rng
    for i in range(30):
        q = i + 3  # 4 月 1 日是星期三（WorldClock：4 月 8 日星期三）
        x, y = 11 + q % 7 * 13.7, 45 + q // 7 * 16.6
        c.line([(x - 6.6, y + 8.6), (x + 6.6, y + 8.6)], "#DAD2C2", 0.8, 1, False)
        c.text(x, y - 3.4, str(i + 1), 7.4, "#C8443B" if q % 7 in (0, 6) else "#4A4460", "bold")
        if i < 21:
            for dx in (-3.4, 3.2):
                e = r.uniform(-0.5, 0.5)
                c.line([(x + dx - 2.1, y + 4.4 + e), (x + dx - 0.6, y + 6.2 + e), (x + dx + 2.0, y + 2.2 + e)], "#2F4E9A", 1.2, 0.95)


# ---------------------------------------------------------------- 社区运动会的海报：日期空着的，和填上了的
def sports(c, date):
    w, h, r = c.w, c.h, c.rng
    c.grad(0, 0, w, h * 0.72, "#CBEAF6", "#FDF6D8")
    c.rect(0, h * 0.68, w, h, "#A9D680")
    c.el(w - 22, 34, 11, c="#F6A13A")
    for i in range(10):  # 蜡笔画的太阳
        a = math.radians(i * 36 + 8)
        c.wline([(w - 22 + 14 * math.cos(a), 34 + 14 * math.sin(a)), (w - 22 + 20 * math.cos(a), 34 + 20 * math.sin(a))], "#F6A13A", 1.8, 0.8, 0.9)
    c.rr(6, 6, w - 40, 46, 5, "#FFFDF4", 0.92)
    c.text((w - 34) / 2, 17, "汐见社区", 11.5, "#C8443B", "black", sp=1)
    c.text((w - 34) / 2, 34, "运动会", 18, "#C8443B", "black", sp=2)
    n = 6  # 一排歪歪扭扭的小人，手拉着手
    hand = None
    for i in range(n):
        x, y, k = 13 + i * (w - 26) / (n - 1), h * 0.62 + r.uniform(-4, 4), (1.0, 0.72, 1.08, 0.66, 0.92, 0.8)[i]
        col = ("#E0463E", "#3E74C8", "#3E9A5C", "#C0508E", "#8A5AC0", "#D9772A")[i]
        c.el(x, y - 24 * k, 6.2 * k, c="#FFE9D2", ol=col, w=1.8)
        c.el(x - 2 * k, y - 25 * k, 0.9, c="#4A3A40")
        c.el(x + 2 * k, y - 25 * k, 0.9, c="#4A3A40")
        c.arc(x, y - 23.4 * k, 2.6 * k, 20, 160, "#4A3A40", 1.0)
        c.wline([(x, y - 17 * k), (x + r.uniform(-1, 1), y)], col, 3.4 * k, 0.8)
        c.wline([(x, y), (x - 5 * k, y + 13 * k)], col, 2.6 * k, 0.8)
        c.wline([(x, y), (x + 5 * k, y + 13 * k)], col, 2.6 * k, 0.8)
        if hand:
            c.wline([hand, ((hand[0] + x) / 2, max(hand[1], y - 12 * k) + 6), (x, y - 13 * k)], "#6B5A62", 2.0, 0.8)
        hand = (x, y - 13 * k)
    c.rr(6, h - 40, w - 6, h - 6, 4, "#FFFDF4", 0.95, "#C8443B", 1.0)
    c.text(11, h - 30, "日期：", 10, "#4A4460", "bold", an="lm")
    c.text(11, h - 15, "地点：汐见小广场", 9, "#4A4460", "bold", an="lm")
    if date:
        c.text(38, h - 30, "哪天人齐，就哪天。", 9.6, "#26376F", "kai", an="lm", rot=-1.5)


@reg("lp_poster_a", 128, 180, edge="paper")
def _(c):
    sports(c, False)


@reg("lp_poster_b", 128, 180, edge="paper")
def _(c):
    sports(c, True)


@reg("lp_sweet", 44, 32, edge="paper")
def _(c):
    c.rect(0, 0, 44, 32, "#FBE3E6")
    c.text(22, 16.5, "甜", 24, "#C8506A", "kai")


@reg("lp_salty", 44, 32, edge="paper")
def _(c):
    c.rect(0, 0, 44, 32, "#DDEBF6")
    c.text(22, 16.5, "咸", 24, "#2F5E9A", "kai")
