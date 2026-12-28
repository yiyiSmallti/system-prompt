"""图集 G：神社长桌饭的饭菜、碗、米饭和镜原币。写法同 atlas_e：reg(名字, 宽, 高, edge=棱边的颜色带) 登记一格，画法里用 Canvas。
只重画这张：PYTHONHASHSEED=0 python build.py --job atlas --ids G

食物团块（鸡蛋、炸鸡、土豆、牛肉、胡萝卜）按“从正上方摊开”的方式贴：格子中心是顶，离中心三分之一处是腰，四角朝下看不见。"""

import math
from PIL import Image
from paint import Canvas, dark, lite, mix, spline

SIZE, FILE = (1024, 1024), "street_dish.png"
CELLS = []  # (名字, 宽, 高, 画法, 附加信息)，由 atlas.py 登记


def reg(name, w, h, k=1.0, to=None, **meta):
    """图集里的名字统一加 gd_ 前缀，免得和别的图集撞名。k：按 w×h 的坐标画，存进图集时缩到 k 倍（或 to 指定的大小），好让一张图放得下、各方向像素密度差不多。"""

    def small(fn):
        def draw(c):
            q = Canvas(w, h, name=name)
            fn(q)
            c.im = q.im.resize(c.im.size, Image.LANCZOS)

        return draw

    def deco(fn):
        CELLS.append(("gd_" + name, *(to or (round(w * k), round(h * k))), fn if k == 1 and not to else small(fn), meta))
        return fn

    return deco


def pol(x, y, r, a):
    return x + r * math.cos(math.radians(a)), y + r * math.sin(math.radians(a))


def lump(c, x, y, r, col, a=1.0, n=7, j=0.22):
    """不规则的一团。"""
    o = c.rng.uniform(0, 360)
    c.blob([pol(x, y, r * c.rng.uniform(1 - j, 1 + j), o + 360 * i / n) for i in range(n)], col, a)


def dash(c, x, y, ln, a, col, w, al=1.0, bend=0.0):
    dx, dy = ln / 2 * math.cos(a), ln / 2 * math.sin(a)
    c.line(spline([(x - dx, y - dy), (x + bend * dy, y - bend * dx), (x + dx, y + dy)], False, 4) if bend else [(x - dx, y - dy), (x + dx, y + dy)], col, w, al)


# ---------------------------------------------------------------- 米饭：一粒压一粒
@reg("rice_top", 352, 352, 0.85, edge="rice")
def _(c):
    c.rect(0, 0, 352, 352, "#EAE2EC")
    r = c.rng
    cols = ("#FFFFFF", "#FFFDF4", "#FFF9EC", "#F8F2F1")
    for i in range(2300):
        x, y, a = r.uniform(-5, 357), r.uniform(-5, 357), r.uniform(0, math.pi)
        ln = r.uniform(7.0, 9.5)
        dash(c, x + 0.3, y + 1.0, ln + 0.7, a, "#D3C7DC", 6.0)
        dash(c, x, y, ln, a, r.choice(cols), 5.2)
        dash(c, x - 0.3, y - 1.0, ln * 0.5, a, "#FFFFFF", 1.4)


# ---------------------------------------------------------------- 饭桶：竖着的木片，一圈贴四遍
@reg("tub_stave", 256, 208, edge="kraft_l")
def _(c):
    r = c.rng
    x, n = 0.0, 6
    for i in range(n):
        w = 256 / n
        base = ("#E2B981", "#D9AC72", "#E8C390", "#DDB37B", "#E5BC86", "#D6A86E")[i]
        c.grad(x, 0, x + w + 1, 208, lite(base, 0.10), mix(base, "#B0704A", 0.22))
        for j in range(5):
            u = x + r.uniform(5, w - 5)
            p = [(u + 1.6 * math.sin(y / 40 + j + i), y) for y in range(-4, 214, 26)]
            c.line(spline(p, False, 4), dark(base, r.uniform(0.10, 0.24)), r.uniform(0.8, 1.8), 0.75)
        c.rect(x, 0, x + 1.9, 208, "#9A6443")
        c.rect(x + 1.9, 0, x + 4.2, 208, lite(base, 0.36))
        x += w
    c.rect(0, 0, 256, 5, "#F7DDB2")
    for i in range(7):  # 常年沾水，底下一圈颜色深
        c.rect(0, 208 - 6 * (i + 1), 256, 208, "#9A6250", 0.055)


@reg("lid_wood", 224, 224, 0.85, edge="kraft_l")
def _(c):
    r = c.rng
    for i in range(5):
        y0, y1 = i * 44.8, (i + 1) * 44.8
        base = ("#DDB37B", "#E7C08A", "#D8AB71", "#E3BA82", "#DBAF76")[i]
        c.rect(0, y0, 224, y1, base)
        for j in range(5):
            y = r.uniform(y0 + 5, y1 - 4)
            p = [(x, y + 2.0 * math.sin(x / 45 + j * 2 + i)) for x in range(-6, 232, 24)]
            c.line(spline(p, False, 4), dark(base, r.uniform(0.12, 0.26)), r.uniform(0.8, 1.9), 0.75)
        c.rect(0, y0, 224, y0 + 1.8, "#9A6443")
        c.rect(0, y0 + 1.8, 224, y0 + 3.8, lite(base, 0.36))
    c.el(156, 66, 7, 3.4, "#B47B4E", 0.8)
    c.el(156, 66, 4, 1.8, "#8F5A3C", 0.9)


# 啤酒箱的标牌：只画图，不写字
@reg("crate_mug", 192, 96, edge="yellow")
def _(c):
    c.rect(0, 0, 192, 96, "#F6B838")
    c.rr(6, 6, 186, 90, 10, None, ol="#FFFFFF", w=3)
    c.rr(80, 34, 112, 78, 4, "#FFFFFF")
    c.arc(113, 56, 11, -80, 80, "#FFFFFF", 5)
    for x, y, q in ((80, 34, 9), (91, 28, 10), (103, 29, 9), (111, 36, 7)):
        c.el(x, y, q, c="#FFFFFF")
    for x in (88, 96, 104):
        c.rr(x - 1.6, 46, x + 1.6, 70, 1.5, "#F6B838")
    for s in (-1, 1):
        for i, (a, b) in enumerate(((44, 58), (58, 40), (68, 62))):
            c.el(96 + s * a, b, 5.5 - i, c="#FFFFFF")


# ---------------------------------------------------------------- 八种饭碗，每格贴三遍；上沿是碗口
def bowl(i, base):
    def deco(fn):
        def draw(c):
            c.grad(0, 0, 160, 80, lite(base, 0.06), mix(base, "#6A5AA8", 0.10))
            fn(c)

        reg(f"bw_{i}", 160, 80, edge="white")(draw)
        return fn

    return deco


@bowl(0, "#FBFAF5")
def _(c):  # 青花波浪
    b = "#3565B8"
    c.rect(0, 5, 160, 9, b)
    c.rect(0, 12, 160, 13.8, b)
    for i in range(4):
        x = i * 40
        c.line(spline([(x - 4, 28), (x + 8, 19), (x + 20, 26), (x + 32, 33), (x + 44, 24)], False), b, 3.2)
        c.arc(x + 11, 27, 5, 10, 300, "#6E98DC", 2)
        c.line(spline([(x - 4, 44), (x + 8, 38), (x + 20, 43), (x + 32, 48), (x + 44, 41)], False), "#6E98DC", 2.2)
    c.rect(0, 62, 160, 65, b)


@bowl(1, "#D8463F")
def _(c):  # 红底白圆点
    c.rect(0, 0, 160, 4.5, "#FFF6E6")
    for j in range(4):
        for i in range(-1, 6):
            c.el(i * 32 + 16 * (j % 2) + 8, 16 + j * 17, 5.2, c="#FFF6E6")


@bowl(2, "#33508F")
def _(c):  # 青海波
    for j in range(7):
        for i in range(-1, 6):
            x, y = i * 32 + 16 * (j % 2), 18 + j * 11
            for q, col in ((16.5, "#F3F6FF"), (14, "#33508F"), (10.5, "#A9C6EE"), (8.4, "#33508F"), (4.6, "#F3F6FF")):
                c.el(x, y, q, c=col)
    c.rect(0, 0, 160, 6, "#F3F6FF")


@bowl(3, "#FFF3E2")
def _(c):  # 奶白底粉樱花
    c.rect(0, 0, 160, 5, "#E98BA6")
    for x, y, q, a in ((20, 24, 13, 0), (72, 20, 10, 30), (118, 26, 13, 12), (48, 50, 11, 50), (98, 54, 11, 20), (146, 52, 10, 70)):
        c.sakura(x, y, q, "#F5A8BE", "#D9688F", a)
    for x, y in ((46, 18), (94, 14), (145, 16), (20, 52), (74, 40), (124, 48)):
        c.petal(x, y, 5, "#F7BFCF", x * 3)


@bowl(4, "#A8D3BC")
def _(c):  # 豆青釉，刻一圈莲瓣
    c.rect(0, 0, 160, 4, "#E4F3E8")
    for i in range(-1, 9):
        x = i * 20 + 10
        c.blob([(x - 10, 84), (x - 9, 40), (x - 5, 18), (x, 11), (x + 5, 18), (x + 9, 40), (x + 10, 84)], "#7FB79B")
        c.blob([(x - 7.6, 84), (x - 6.8, 42), (x - 4, 22), (x, 15), (x + 4, 22), (x + 6.8, 42), (x + 7.6, 84)], "#BCE0CB")
        c.line([(x, 24), (x, 78)], "#8FC4A8", 1.6)


@bowl(5, "#9A6142")
def _(c):  # 粗陶，上半截淋白釉
    r = c.rng
    for i in range(70):
        c.el(r.uniform(0, 160), r.uniform(30, 80), r.uniform(0.7, 1.8), c=r.choice(("#6E4030", "#C08A5E")))
    top = [(0, 28), (14, 38), (26, 30), (42, 33), (54, 46), (66, 32), (84, 28), (98, 40), (110, 30), (128, 34), (140, 44), (150, 32), (160, 28)]
    c.poly([(0, 0), *[(x, y + 2.6) for x, y in spline(top, False)], (160, 0)], "#6E4030")
    c.poly([(0, 0), *spline(top, False), (160, 0)], "#F4EADB")
    c.rect(0, 0, 160, 4, "#C08A5E")
    c.line([(20, 12), (56, 12)], "#FFFFFF", 3)


@bowl(6, "#FFFDF6")
def _(c):  # 农家大花碗：红花绿叶
    c.rect(0, 3, 160, 7, "#3E9A6B")
    for x, y in ((28, 34), (108, 36)):
        for a in (150, 200, 330, 20):
            u, v = pol(x, y, 22, a)
            c.blob([pol(x, y, 9, a - 22), pol(u, v, 5, a - 90), pol(x, y, 32, a), pol(u, v, 5, a + 90), pol(x, y, 9, a + 22)], "#4FAE79")
        for k in range(6):
            u, v = pol(x, y, 9, 60 * k)
            c.el(u, v, 7.6, c="#E2574C")
            c.el(u, v - 1, 4.4, c="#F28B7A")
        c.el(x, y, 5, c="#FFD04A")
    for x in (68, 148):
        c.el(x, 28, 4, c="#3E7ED2")
        c.el(x - 6, 42, 3, c="#3E7ED2")
        c.el(x + 5, 46, 3, c="#F6B23C")


@bowl(7, "#F7CF5B")
def _(c):  # 小孩的碗：黄底小鲸鱼
    c.rect(0, 0, 160, 5, "#FFFDF6")
    for i in range(3):
        c.whale(24 + i * 53, 24, 12.5, "#4C86D8", "#EAF3FF", spout=False)
    for i in range(8):
        c.arc(i * 20 + 10, 64, 10, 180, 360, "#FFFDF6", 3)


@reg("bamboo", 160, 112, edge="straw")
def _(c):
    c.grad(0, 0, 160, 112, "#C9CF7E", "#A9A85C")
    r = c.rng
    for i in range(26):
        x = r.uniform(0, 160)
        c.line([(x, 0), (x + r.uniform(-2, 2), 112)], r.choice(("#DDE09A", "#9C9A50", "#B9BC6C")), r.uniform(0.8, 3), 0.55)
    for y in (22, 88):
        c.rect(0, y - 4, 160, y + 1, "#E6E7B0")
        c.rect(0, y + 1, 160, y + 3.6, "#7F7A40")
    c.rect(18, 0, 24, 112, "#EEF0C4", 0.6)


# ---------------------------------------------------------------- 盘子（俯视，圆外看不见）
def plate(c, base, rim, line):
    c.rect(0, 0, c.w, c.h, rim)
    m, R = c.w / 2, c.w / 2
    c.el(m, m, R * 0.945, c=base)
    c.el(m, m, R * 0.66, c=None, ol=line, w=2.4)
    c.el(m, m, R * 0.62, c=lite(base, 0.25))
    return m, R


@reg("pl_blue", 256, 256, 0.9, edge="white")
def _(c):
    b = "#3D6FC2"
    m, R = plate(c, "#F4F6FB", b, b)
    for i in range(18):
        a = 20 * i
        x, y = pol(m, m, R * 0.80, a)
        if i % 3 == 0:
            for k in range(5):
                u, v = pol(x, y, 6.6, 72 * k + a)
                c.el(u, v, 5.2, c=b)
            c.el(x, y, 3.4, c="#FFFFFF")
        else:
            s = 1 if i % 3 == 1 else -1
            c.line(spline([pol(m, m, R * (0.80 + 0.05 * q * s), a + d) for q, d in ((-1, -7), (1, -2), (-1, 3), (0.6, 8))], False), "#6E98DC", 2.6)


@reg("pl_brush", 256, 256, 0.9, edge="cream")
def _(c):
    m, R = plate(c, "#F8EBD3", "#B9583C", "#E0B98C")
    r = c.rng
    for i in range(24):  # 一笔一笔拉出来的边花
        a = 15 * i
        c.blob([pol(m, m, R * 0.93, a - 2.6), pol(m, m, R * 0.84, a - 2.2), pol(m, m, R * 0.72, a + 1.5), pol(m, m, R * 0.84, a + 3), pol(m, m, R * 0.93, a + 3)], "#C96A48" if i % 2 else "#4F7F8E")
    for i in range(60):
        x, y = pol(m, m, R * math.sqrt(r.random()), r.uniform(0, 360))
        c.el(x, y, r.uniform(0.6, 1.5), c="#C79A6A", a=0.7)


@reg("pl_navy", 192, 192, 0.85, edge="sky")
def _(c):
    m, R = plate(c, "#4A6CB0", "#DCE9FB", "#A9C6EE")
    for i in range(24):
        x, y = pol(m, m, R * 0.80, 15 * i)
        c.el(x, y, 4.4, c="#DCE9FB")
        c.el(x, y, 2.2, c="#4A6CB0")


FOLD = {2: (0, 0.42, 1), 3: (0, 0.30, 0.68, 1)}  # 一块蛋的折痕在哪几个位置，模型和贴图共用


# ---------------------------------------------------------------- 炒鸡蛋：上排折三道、下排折两道，折痕和模型对着；右边两格下沿煎焦
@reg("egg", 288, 288, 0.9, edge="lemon")
def _(c):
    def one(t, m, burnt):
        r = t.rng
        L = 144 * 0.93  # 一块蛋摊平占这么长
        cut = FOLD[m]
        at = lambda q: cut[min(m - 1, max(0, int(q)))] + (q - min(m - 1, max(0, int(q)))) * (cut[min(m - 1, max(0, int(q))) + 1] - cut[min(m - 1, max(0, int(q)))])
        fold = lambda q, x: 72 - L * ((at(q) - 0.5) + 0.10 * math.sin(math.radians(125 * (x - 72) / (L / 2) + 35)) * (1 - (2 * at(q) - 1) ** 2))
        line = lambda q, d=0.0, n=13: [(x, fold(q, x) + d) for x in [144 * i / (n - 1) for i in range(n)]]
        t.rect(0, 0, 144, 144, "#FFCB3C")
        for q in range(m):  # 每道褶：靠折痕深一点，鼓起来的地方嫩黄发亮
            for a, b, col in ((0.06, 0.94, "#FFD448"), (0.20, 0.84, "#FFDE62"), (0.34, 0.70, "#FFE885")):
                k = [r.uniform(-0.05, 0.05) for _ in range(26)]
                up = [(x, fold(q + b + k[i], x)) for i, (x, _) in enumerate(line(0))]
                lo = [(x, fold(q + a + k[13 + i], x)) for i, (x, _) in enumerate(line(0))]
                w = 5 + 40 * a  # 越亮的越短，两头收圆
                t.blob([p for p in lo if w < p[0] < 144 - w] + [p for p in up[::-1] if w < p[0] < 144 - w], col)
        for i in range(9):  # 半凝的软褶子
            x, y = r.uniform(18, 126), r.uniform(18, 126)
            dash(t, x, y + 1.4, r.uniform(14, 26), r.uniform(-0.5, 0.5), "#F9BE3A", r.uniform(1.6, 2.6), 0.75, 0.35)
        for i in range(4):  # 没打匀的蛋白
            x, y, a = r.uniform(24, 120), r.uniform(24, 120), r.uniform(-0.6, 0.6)
            dash(t, x, y, r.uniform(12, 20), a, "#FFF3C4", r.uniform(5, 8), 0.8, 0.3)
            dash(t, x + 5, y + 4, r.uniform(8, 12), a + 0.5, "#FFF3C4", r.uniform(4, 6), 0.8, -0.3)
        for q in range(1, m):  # 折痕
            t.line(spline(line(q, 1.6), False, 4), "#F6AE30", 6.4)
            t.line(spline(line(q, 0.6), False, 4), "#E08B22", 2.2)
        for q in range(m):  # 油亮
            for i in range(2):
                x = r.uniform(34, 62) + 44 * i
                dash(t, x, fold(q + 0.62, x), r.uniform(12, 20), -0.12, "#FFFDF0", r.uniform(3.4, 4.6), 1, 0.22)
        if burnt:  # 薄边上断断续续的一溜焦
            for i in range(15):
                x = 30 + 6 * i
                if i in (5, 6, 11):
                    continue
                y = 144 * 0.945 - 2.5 * math.sin(i * 1.3) - 6 * abs(x - 72) / 72
                lump(t, x, y - 2.6, r.uniform(5.6, 7.4), "#EFA03A", 0.85)
                lump(t, x, y + 1.6, r.uniform(4.2, 5.8), "#C9712A", 0.95)
                if i % 2:
                    lump(t, x, y + 4, r.uniform(2.4, 3.6), "#8E4720")

    for q in range(4):
        t = Canvas(144, 144, name=f"egg{q}")
        one(t, 3 - q // 2, q % 2)
        c.put(t, 144 * (q % 2), 144 * (q // 2), anchor="lt")


# ---------------------------------------------------------------- 炸鸡：外壳有疙瘩、深浅、挂着干粉
@reg("karaage", 256, 256, 0.8, edge="amber")
def _(c):
    r = c.rng
    c.rect(0, 0, 256, 256, "#C8782F")
    for i in range(46):
        lump(c, r.uniform(0, 256), r.uniform(0, 256), r.uniform(14, 30), r.choice(("#D98C3B", "#B9662A", "#E39C48", "#CC7B32")), 0.75)
    for i in range(330):  # 一个个小疙瘩：下边深、上边亮
        x, y, s = r.uniform(-4, 260), r.uniform(-4, 260), r.uniform(4, 9.5)
        col = r.choice(("#DD933F", "#EBAA52", "#D08335", "#F0B863", "#C97A30"))
        lump(c, x + 0.8, y + 2.2, s, "#9A4F20", 0.8)
        lump(c, x, y, s, col)
        lump(c, x - s * 0.18, y - s * 0.30, s * 0.52, lite(col, 0.26))
        if i % 3 == 0:
            c.el(x - s * 0.25, y - s * 0.42, s * 0.20, c="#FFE9BE")
    for i in range(40):  # 没沾匀的淀粉
        lump(c, r.uniform(0, 256), r.uniform(0, 256), r.uniform(3, 7), "#F6DBA6", 0.85)
    for i in range(34):
        lump(c, r.uniform(0, 256), r.uniform(0, 256), r.uniform(1.4, 3.0), "#7E3D19", 0.85)


@reg("oil_paper", 192, 192, 0.85, edge="paper")
def _(c):
    c.rect(0, 0, 192, 192, "#FBF5E6")
    for i in range(12):
        c.rect(i * 16, 0, i * 16 + 5, 192, "#F0B7A8", 0.55)
        c.rect(0, i * 16, 192, i * 16 + 5, "#F0B7A8", 0.55)
    r = c.rng
    for i in range(9):  # 透出来的油印
        x, y = pol(96, 96, r.uniform(20, 62), r.uniform(0, 360))
        lump(c, x, y, r.uniform(9, 20), "#E3B777", 0.42)
    for i in range(22):
        c.el(r.uniform(30, 162), r.uniform(30, 162), r.uniform(1, 2.4), c="#B0652B")


@reg("lemon", 64, 64, edge="lemon")
def _(c):
    c.rect(0, 0, 64, 64, "#FFD43A")
    c.el(32, 32, 30, c="#FFF6CF")
    for i in range(8):
        a = 45 * i + 10
        c.poly([pol(32, 32, 4, a), pol(32, 32, 25, a - 17), pol(32, 32, 27, a), pol(32, 32, 25, a + 17)], "#FFE063")
        c.line([pol(32, 32, 10, a - 4), pol(32, 32, 22, a - 6)], "#FFF6CF", 1.6)


# ---------------------------------------------------------------- 土豆炖肉
@reg("stew_out", 256, 112, edge="brick")
def _(c):
    c.grad(0, 0, 256, 112, "#A8694A", "#7A4636")
    r = c.rng
    for i in range(16):  # 手拉坯的旋纹
        y = 7 * i + r.uniform(-2, 2)
        c.line([(0, y), (90, y + r.uniform(-1, 1)), (180, y + r.uniform(-1, 1)), (256, y)], r.choice(("#8E5440", "#BD7D58")), r.uniform(1, 2.6), 0.6)
    for i in range(130):
        c.el(r.uniform(0, 256), r.uniform(0, 112), r.uniform(0.7, 2.2), c=r.choice(("#5A3028", "#D9A47A", "#6B3A2E")))
    top = [(0, 34), (20, 44), (40, 36), (62, 40), (80, 60), (96, 42), (124, 34), (146, 50), (166, 38), (190, 42), (208, 66), (226, 44), (244, 36), (256, 34)]
    c.poly([(0, 0), *[(x, y + 3) for x, y in spline(top, False)], (256, 0)], "#4A2A2C")
    c.poly([(0, 0), *spline(top, False), (256, 0)], "#4E6A72")
    c.poly([(0, 0), *[(x, y * 0.62) for x, y in spline(top, False)], (256, 0)], "#6F929A")
    for x, w in ((24, 46), (150, 60)):
        c.line([(x, 14), (x + w, 14)], "#CFE6E6", 3.4)
    c.rect(0, 0, 256, 5, "#B87A56")


@reg("broth", 208, 208, 0.9, edge="tea")
def _(c):
    c.rect(0, 0, 208, 208, "#A4541F")
    c.el(104, 104, 98, c="#B9662A")
    c.el(104, 104, 82, c="#C5762F")
    r = c.rng
    for i in range(12):
        lump(c, r.uniform(20, 188), r.uniform(20, 188), r.uniform(10, 24), r.choice(("#D08638", "#B56026")), 0.6)
    for i in range(70):  # 油花
        x, y, s = r.uniform(10, 198), r.uniform(10, 198), r.uniform(2, 6.5)
        c.el(x, y, s, c="#E9A24A")
        c.el(x, y, s * 0.68, c="#D58A38")
        c.el(x - s * 0.3, y - s * 0.4, s * 0.24, c="#FFF0C8")


@reg("potato", 128, 128, edge="straw")
def _(c):
    r = c.rng
    c.rect(0, 0, 128, 128, "#D99B42")
    lump(c, 64, 64, 54, "#EBB757", n=9, j=0.1)
    lump(c, 62, 60, 40, "#F8D27A", n=9, j=0.14)
    lump(c, 58, 54, 24, "#FFE6A2", n=8, j=0.2)
    for i in range(26):  # 炖得起沙
        x, y = pol(64, 64, r.uniform(20, 58), r.uniform(0, 360))
        lump(c, x, y, r.uniform(1.6, 4.4), r.choice(("#C98636", "#FFE9AE", "#E3A848")), 0.85)
    for i in range(4):
        x, y = pol(56, 52, r.uniform(4, 20), r.uniform(0, 360))
        dash(c, x, y, r.uniform(6, 13), -0.5, "#FFFBE8", 2.8)


@reg("beef", 128, 128, edge="terra_d")
def _(c):
    r = c.rng
    c.rect(0, 0, 128, 128, "#6E3423")
    lump(c, 64, 64, 54, "#874428", n=9, j=0.1)
    lump(c, 62, 60, 40, "#9C5432", n=9, j=0.15)
    for i in range(46):  # 肉丝，都顺一个方向
        x, y = r.uniform(4, 124), r.uniform(4, 124)
        dash(c, x, y, r.uniform(12, 34), 0.32 + r.uniform(-0.12, 0.12), r.choice(("#5A281D", "#B8703F", "#A9602F", "#4E2119")), r.uniform(1, 2.6), 0.85, 0.12)
    for x, y in ((40, 88), (92, 40)):  # 一点肥边
        dash(c, x, y, 40, 0.34, "#E3A66C", 6, 1, 0.1)
        dash(c, x, y - 1, 34, 0.34, "#F6CF9A", 2.6, 1, 0.1)
    for i in range(6):  # 酱汁的亮
        x, y = pol(56, 54, r.uniform(4, 30), r.uniform(0, 360))
        dash(c, x, y, r.uniform(6, 14), -0.4, "#FFDDB0", 2.8)


@reg("carrot", 96, 96, edge="orange")
def _(c):
    c.rect(0, 0, 96, 96, "#D9601F")
    c.el(48, 48, 42, c="#EE7A2A")
    c.el(48, 48, 27, c="#F9953C")
    c.el(48, 48, 10, c="#FFB95E")
    for i in range(18):
        a = 20 * i
        c.line([pol(48, 48, 13, a), pol(48, 48, 25, a + 3)], "#FFB255", 1.5)
    dash(c, 38, 34, 14, -0.6, "#FFE9C4", 3)


# ---------------------------------------------------------------- 拍黄瓜和毛豆
@reg("cuke_skin", 128, 64, edge="leaf_l")
def _(c):
    c.grad(0, 0, 128, 64, "#4C9E50", "#3F8E4B")
    r = c.rng
    for i in range(9):
        y = 4 + 7 * i
        c.line(spline([(-4, y), (40, y + r.uniform(-2, 2)), (90, y + r.uniform(-2, 2)), (132, y)], False), r.choice(("#6CBC58", "#37824A", "#8ED066")), r.uniform(1.4, 3.4), 0.8)
    for i in range(34):
        x, y = r.uniform(0, 128), r.uniform(0, 64)
        c.el(x, y + 1, 1.9, c="#24603A")
        c.el(x, y, 1.5, c="#B8E08A")
    for y in (17, 40):
        c.line([(14, y), (58, y - 1)], "#DDF5B8", 2.8)
        c.line([(78, y + 4), (102, y + 4)], "#DDF5B8", 2.2)


@reg("cuke_flesh", 128, 64, edge="leaf_l")
def _(c):
    c.rect(0, 0, 128, 64, "#C6E882")
    c.rect(0, 0, 128, 7, "#8FC765")
    c.rect(0, 57, 128, 64, "#8FC765")
    c.rect(0, 20, 128, 44, "#DFF3A6")
    r = c.rng
    for i in range(16):  # 籽
        x, y = 5 + 8 * i + r.uniform(-1, 1), (26, 38)[i % 2] + r.uniform(-2, 2)
        c.el(x, y, 4.2, 2.7, "#B9DC84")
        c.el(x, y, 3.2, 1.8, "#F7FBDD")
    for i in range(9):  # 拍裂的茬口、一点酱汁
        x = r.uniform(0, 128)
        c.line([(x, r.uniform(4, 14)), (x + r.uniform(-5, 5), r.uniform(16, 30))], "#A5D272", 1.6)
    for i in range(5):
        lump(c, r.uniform(8, 120), r.uniform(10, 54), r.uniform(2, 4), "#B9813A", 0.55)
    c.line([(20, 13), (52, 12)], "#FFFFFF", 2.6)


@reg("pod", 128, 48, to=(112, 68), edge="leaf_l")
def _(c):
    c.grad(0, 0, 128, 48, "#86C553", "#5FA646")
    for x in (28, 64, 100):  # 三粒豆子鼓起来的地方
        c.el(x, 14, 15, 11, "#A6DA66")
        c.el(x - 3, 11, 8, 5, "#CBEE8E")
        c.el(x - 5, 9, 3.4, 1.8, "#F6FFE0")
        c.el(x, 37, 14, 8, "#77BA4C")
    c.rect(0, 23, 128, 25.4, "#4B8E3E")
    r = c.rng
    for i in range(50):
        x, y = r.uniform(0, 128), r.uniform(0, 48)
        c.line([(x, y), (x + 1.6, y - 1.2)], r.choice(("#D7F0A4", "#4F943F")), 0.9)
    for i in range(12):  # 盐粒
        c.rect(*(lambda x, y: (x, y, x + 1.7, y + 1.7))(r.uniform(0, 126), r.uniform(0, 24)), "#FFFFFF")


# ---------------------------------------------------------------- 红绒布和镜原币
@reg("velvet", 640, 222, 0.9, edge="red")
def _(c):
    c.rect(0, 0, 640, 222, "#B4233C")
    r = c.rng
    for i in range(26):  # 绒毛倒向不同，一片深一片浅
        x, y = r.uniform(0, 640), r.uniform(0, 222)
        a = r.uniform(-0.5, 0.5)
        dash(c, x, y, r.uniform(50, 150), a, r.choice(("#C6304A", "#A21C36", "#BE2A44")), r.uniform(12, 30), 0.5, 0.15)
    for i in range(520):
        x, y = r.uniform(0, 640), r.uniform(0, 222)
        dash(c, x, y, r.uniform(2, 4), 0.9, r.choice(("#D24A60", "#98162F")), 0.9, 0.6)
    c.rect(0, 0, 640, 4, "#8E1530")
    c.rect(0, 218, 640, 222, "#8E1530")
    c.rect(0, 0, 4, 222, "#8E1530")
    c.rect(636, 0, 640, 222, "#8E1530")
    c.rr(10, 10, 630, 212, 3, None, ol="#8A5A1E", w=5.5)
    c.rr(9.4, 9.2, 630, 211.4, 3, None, ol="#F0BE4E", w=4.6)
    c.rr(10, 9.6, 629.4, 210.6, 3, None, ol="#FFE79A", w=1.4)


@reg("coin", 192, 192, 0.9, edge="white")
def _(c):
    hi, lt, md, dk = "#FFFFFF", "#F2F7FF", "#C3CFE2", "#6B7AA2"
    c.rect(0, 0, 192, 192, md)
    c.el(96, 96, 95, c="#CBD6E9")
    c.el(96, 96, 74, c="#B3C1DB")
    # 斜着扫过去的两道亮
    lay = Canvas(192, 192, name="coin_shine")
    lay.poly([(-10, 84), (84, -10), (132, -10), (-10, 132)], hi)
    lay.poly([(30, 210), (210, 30), (210, 52), (52, 210)], hi)
    c.put(lay, 96, 96, a=0.75)
    for i in range(48):  # 边上一圈小珠
        u, v = pol(96, 96, 86, 7.5 * i)
        c.el(u + 0.6, v + 1.2, 3.0, c=dk)
        c.el(u, v, 2.7, c=lt)
    c.el(96, 97.6, 74, c=None, ol=dk, w=5)
    c.el(96, 96, 74, c=None, ol="#F6FAFF", w=4)
    # 鲸鱼尾巴，从水里竖起来
    tail = [(96, 142), (88, 120), (84, 100), (76, 84), (58, 74), (40, 72), (30, 60), (50, 46), (74, 50), (90, 64), (96, 72)]
    full = tail + [(192 - x, y) for x, y in tail[::-1][1:-1]]
    c.blob([(x + 1.6, y + 3.4) for x, y in full], "#5F6E98")
    c.blob(full, "#8C9BC0")
    c.blob([(96 + (x - 96) * 0.90, 95 + (y - 96) * 0.90) for x, y in full], "#F4F8FF")
    for s in (-1, 1):
        c.line(spline([(96 + s * 8, 78), (96 + s * 26, 66), (96 + s * 46, 61)], False), "#A9B7D4", 3)
    c.line([(96, 84), (96, 122)], "#C6D1E6", 3)
    for y, w in ((140, 38), (150, 26)):
        p = [(96 + w * (i / 4 - 1), y + (4 if i % 2 else -2)) for i in range(9)]
        c.line(spline([(x, v + 2) for x, v in p], False), "#5F6E98", 4)
        c.line(spline(p, False), "#F4F8FF", 4)
