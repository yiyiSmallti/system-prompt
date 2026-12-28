"""第零基站的屋里：从铁门进去的一间小屋（回收机、旧终端、桌子、格子架），修好以后亮起来的那一层，桌上摊着的工作日志，那支拇指粗的灯芯。
原点是小屋地面的正中，和神社布局里 hut 的局部坐标一致：正面朝 -Y，铁门在 x -1.58…-0.70。墙只有朝屋里的面，从外头看不见。约定同 props_a。"""

import math

from mathutils import Vector
from kit import BEAM, C, L, P, RELAY, S, Skin, T, X as CUT, cell, circle, rrect
from props_a import PROPS, prop

SIN, COS = (lambda a: math.sin(math.radians(a))), (lambda a: math.cos(math.radians(a)))
TL = lambda n: Skin(RELAY, "tile", n, None)
X, Y, H = 1.96, 1.56, 2.30  # 屋里半宽、半深、净高
DOOR = (-1.58, -0.70, 2.02)
B = 0.24  # 角上那堆方块的边长
CX, CY, CZ = 0.66, -0.30, 1.10  # 方块占的那个角：x、z 大于它，y 小于它
MX, MW, TOP = 0.30, 1.50, 0.98  # 回收机：中心、宽、台面高
SLOT = (0.30, 1.17)  # 圆槽
TERM = (-1.15, 1.36)  # 终端屏幕中心
CLOCK = (0.30, 2.075)
PANEL = (1.42, 0.763, 1.385)  # 面板宽、高、中心高
FRONT = 1.285  # 面板所在的 y
LOG = (1.62, 0.10, 0.72)


def on_panel(px, py):
    """面板图上的像素 → 模型里的 (x, z)。"""
    return MX + (px / 640 - 0.5) * PANEL[0], PANEL[2] + (0.5 - py / 344) * PANEL[1]


def slabs(k, face, us, vs, at, skip=lambda u0, u1, v0, v1: False):
    """清水混凝土的墙：一块块模板印，缝是暗的，每块四个拉杆孔。face 是朝屋里的方向。"""
    put = {"f": lambda u, v, o: (u, at - o, v), "k": lambda u, v, o: (u, at + o, v), "l": lambda u, v, o: (at - o, u, v), "r": lambda u, v, o: (at + o, u, v), "b": lambda u, v, o: (u, v, at - o)}[face]
    for u0, u1 in zip(us, us[1:]):
        for v0, v1 in zip(vs, vs[1:]):
            if skip(u0, u1, v0, v1):
                continue
            u, v, w, h = (u0 + u1) / 2, (v0 + v1) / 2, u1 - u0, v1 - v0
            k.decal(face, *put(u, v, 0), w, h, "slate")
            k.decal(face, *put(u, v, 0.004), w - 0.008, h - 0.008, T("t_concrete"))
            if min(w, h) > 0.5 and face != "b":
                for su in (-1, 1):
                    for sv in (-1, 1):
                        k.decal(face, *put(u + su * (w / 2 - 0.13), v + sv * (h / 2 - 0.13), 0.005), 0.030, 0.030, "slate", poly=[(0.5 * COS(a), 0.5 * SIN(a)) for a in range(0, 360, 60)])


def shell(k):
    r = k.rng
    k.solid(0, 0, -0.30, 2 * X + 0.2, 2 * Y + 0.2, 0.30)
    k.solid(0, 0, H, 2 * X + 0.2, 2 * Y + 0.2, 0.10)
    k.solid(-X - 0.05, 0, 0, 0.10, 2 * Y, H)
    k.solid(X + 0.05, 0, 0, 0.10, 2 * Y, H)
    k.solid(0, Y + 0.05, 0, 2 * X, 0.10, H)
    k.solid((-X + DOOR[0]) / 2, -Y - 0.05, 0, DOOR[0] + X, 0.10, H)
    k.solid((DOOR[1] + X) / 2, -Y - 0.05, 0, X - DOOR[1], 0.10, H)
    k.solid((DOOR[0] + DOOR[1]) / 2, -Y - 0.05, DOOR[2], DOOR[1] - DOOR[0], 0.10, H - DOOR[2])
    # 地板：深色长木板，错缝
    n = 9
    for i in range(n):
        y0 = -Y + i * 2 * Y / n
        cuts = [-X, *((-0.72, 0.62) if i % 2 else (-1.25, 0.05, 1.22)), X]
        for a, b in zip(cuts, cuts[1:]):
            k.box((a + b) / 2, y0 + Y / n, -0.020, b - a - 0.004, 2 * Y / n - 0.004, 0.020 + r.uniform(-0.0015, 0), r.choice((T("t_wood_d"), T("t_wood_d"), T("t_wood"))), 0.003, "bfklr")
    k.decal("t", 0, 0, -0.012, 2 * X, 2 * Y, "bean")
    # 墙和顶
    q = [-X, -X / 2, 0, X / 2, X]
    slabs(k, "f", q, [0, 1.15, H], Y)
    slabs(k, "r", [-Y, -Y / 3, Y / 3, Y], [0, 1.15, H], -X)
    slabs(k, "l", [-Y, CY], [0, CZ], X)
    slabs(k, "l", [CY, (CY + Y) / 2, Y], [0, 1.15, H], X)
    slabs(k, "k", [-X, DOOR[0]], [0, 1.15, H], -Y)
    slabs(k, "k", [DOOR[0], DOOR[1]], [DOOR[2], H], -Y)
    slabs(k, "k", [DOOR[1], CX], [0, 1.15, H], -Y)
    slabs(k, "k", [CX, X], [0, CZ], -Y)
    slabs(k, "b", q, [-Y, -Y / 3, Y / 3, Y], H)
    k.box(0, 0.42, H - 0.14, 2 * X, 0.16, 0.14, "concrete", 0.012, "tlr")
    for s in (-1, 1):  # 墙脚的踢脚线：绿漆，下半截墙刷过
        k.box(s * (X - 0.006), 0, 0, 0.012, 2 * Y, 0.10, "green_d", 0.004, "bfk" + ("l" if s < 0 else "r"))
    k.box(0, Y - 0.006, 0, 2 * X, 0.012, 0.10, "green_d", 0.004, "bklr")
    k.box((DOOR[1] + X) / 2, -Y + 0.006, 0, X - DOOR[1], 0.012, 0.10, "green_d", 0.004, "bflr")
    # 门洞：墙厚那一圈，铁框，门槛
    x0, x1, z1 = DOOR
    for z0, zz in ((0, z1),):
        k.quad([(x0, -Y, 0), (x0, -Y - 0.15, 0), (x0, -Y - 0.15, zz), (x0, -Y, zz)], T("t_concrete"), dims=(0.15, zz))
        k.quad([(x1, -Y - 0.15, 0), (x1, -Y, 0), (x1, -Y, zz), (x1, -Y - 0.15, zz)], T("t_concrete"), dims=(0.15, zz))
    k.quad([(x0, -Y, z1), (x0, -Y - 0.15, z1), (x1, -Y - 0.15, z1), (x1, -Y, z1)], T("t_concrete"), dims=(0.15, 0.88))
    k.box((x0 + x1) / 2, -Y - 0.075, -0.012, x1 - x0, 0.17, 0.020, "steel_d", 0.004, "blr")
    for x in (x0 - 0.025, x1 + 0.025):
        k.box(x, -Y + 0.012, 0, 0.05, 0.024, z1 + 0.05, "iron", 0.005, "bf")
    k.box((x0 + x1) / 2, -Y + 0.012, z1, x1 - x0, 0.024, 0.05, "iron", 0.005, "flr")
    # 门外的藤蔓搭在门框右边：正好挡住外壳那扇关着的门留在这儿的把手
    for i in range(22):
        z = 2.00 - 1.34 * i / 21
        x = -0.765 - 0.045 * (1 + SIN(97 * i))
        w = 0.155 + 0.030 * SIN(61 * i)
        if 0.84 < z < 1.14:  # 把手就在这一段
            x, w = -0.800 - 0.030 * (i % 2), 0.215
        k.card((x, -Y - 0.070 - 0.014 * (i % 3), z), (0.22 * ((i % 3) - 1), 1, 0.12), w, w, CUT(("x_bush", "x_deep", "x_lime")[i % 3]), roll=67 * i)
    k.tube([(-0.76, -Y - 0.10, 2.02), (-0.81, -Y - 0.09, 1.55), (-0.78, -Y - 0.10, 1.10), (-0.79, -Y - 0.09, 0.62)], 0.006, "leaf_dd", 5)
    # 门扇：朝里开，靠在左边墙上；外面那一面朝着屋里，贴着门牌
    with k.at(x0 - 0.004, -Y + 0.02, 0.012, rz=106):
        k.box(0.43, 0, 0, 0.86, 0.045, 1.985, TL("mc_paint"), 0.006, "b")
        k.box(0.43, -0.024, 0.10, 0.74, 0.008, 0.68, "grey_d", 0.004, "k")
        k.decal("f", 0.43, -0.0245, 1.56, 0.42, 0.25, P("wl_door"))
        for i in range(6):
            k.box(0.43, -0.026, 0.98 + i * 0.045, 0.44, 0.010, 0.020, "slate", 0.002, "k")
        for s in (-1, 1):
            k.cyl(0.78, s * 0.045, 0.93, 0.012, 0.16, "steel", 8, 0.003)
            k.box(0.78, s * 0.030, 0.92, 0.030, 0.020, 0.18, "steel_d", 0.004)
        for z in (0.25, 1.72):
            k.cyl(0.004, -0.030, z, 0.013, 0.12, "steel_d", 8, 0.003)
    # 正化成方块的那个墙角：一格一格往屋里拱，缝里透绿光
    for face, us, vs, at in (("l", (CY - 5 * B, CY), (CZ, CZ + 5 * B), CX), ("k", (CX, CX + 5.42 * B), (CZ, CZ + 5 * B), CY), ("b", (CX, CX + 5.42 * B), (CY - 5.25 * B, CY), CZ)):
        nu, nv = 5, 5
        du, dv = (us[1] - us[0]) / nu, (vs[1] - vs[0]) / nv
        pl = {"l": lambda u, v, o: (at + 0.05 - o, u, v), "k": lambda u, v, o: (u, at - 0.05 + o, v), "b": lambda u, v, o: (u, v, at + 0.05 - o)}[face]
        k.decal(face, *pl((us[0] + us[1]) / 2, (vs[0] + vs[1]) / 2, 0), us[1] - us[0], vs[1] - vs[0], L("l_green"))
        for i in range(nu):
            for j in range(nv):
                o = r.choice((0.02, 0.05, 0.08, 0.12, 0.17))
                p = pl(us[0] + (i + 0.5) * du, vs[0] + (j + 0.5) * dv, o / 2)
                a, b = du - r.uniform(0.012, 0.030), dv - r.uniform(0.012, 0.030)
                w, d, h = {"l": (o, a, b), "k": (a, o, b), "b": (a, b, o)}[face]
                k.box(p[0], p[1], p[2] - h / 2, w, d, h, r.choice(("concrete", "stone", "grey_l", "stone_d")), 0.006, {"l": "r", "k": "f", "b": "t"}[face])
    k.solid((CX + X) / 2 - 0.05, (CY - Y) / 2, CZ - 0.12, X - CX + 0.1, CY + Y + 0.1, H - CZ + 0.12)
    for x, y, z, s in ((0.36, -0.86, 1.72, 0.10), (0.18, -1.12, 1.96, 0.065), (0.92, -0.02, 1.58, 0.085), (0.42, -0.30, 1.40, 0.05), (1.40, 0.02, 1.98, 0.07), (0.05, -0.72, 1.60, 0.04)):  # 掉在半空的几块
        with k.at(x, y, z, rx=r.uniform(-30, 30), rz=r.uniform(0, 90)):
            k.box(0, 0, -s / 2, s, s, s, r.choice(("concrete", "stone", L("l_green"))) if s < 0.06 else "concrete", 0.004)
    # 顶上的线槽、灯泡（没亮）
    k.box(-0.42, 1.30, H - 0.05, 2.9, 0.10, 0.05, "steel_d", 0.006, "t")
    k.tube([(-0.10, -0.10, H), (-0.10, -0.10, 2.02)], 0.006, "black", 6, caps=False)
    k.lathe(-0.10, -0.10, 1.965, [(0.0, 0), (0.017, 0.002), (0.019, 0.050), (0.010, 0.062)], "brass", 10, cap=(False, True))
    k.lathe(-0.10, -0.10, 2.00, [(0.030, 0), (0.115, -0.012), (0.120, -0.006), (0.040, 0.050), (0.018, 0.060)], "green_d", 16, cap=(False, False))
    k.lathe(-0.10, -0.10, 2.00, [(0.018, 0.058), (0.038, 0.048), (0.117, -0.008)], "cream", 16, cap=(False, False))
    k.ball(-0.10, -0.10, 1.930, 0.034, "offwhite", 12, 8, sz=1.15)


def clock(k, y, minute):
    """墙上的钟：三点整就停了。"""
    x, z = CLOCK
    k.lathe_y = None
    with k.at(x, y, z, rx=90):
        k.lathe(0, 0, 0, [(0.150, 0), (0.156, 0.010), (0.156, 0.028), (0.146, 0.036), (0.138, 0.030)], "wood_d", 28, cap=(True, False))
    k.decal("f", x, y - 0.024, z, 0.280, 0.280, P("ck_face"), poly=[(0.5 * COS(a), 0.5 * SIN(a)) for a in range(0, 360, 12)])
    for a, l, w, o in ((90 + minute / 2, 0.068, 0.012, 0.030), (minute * 6, 0.104, 0.008, 0.033)):
        k.quad([(x + u * COS(a) + v * SIN(a), y - o, z - u * SIN(a) + v * COS(a)) for u, v in ((-w / 2, -0.018), (w / 2, -0.018), (w / 3, l), (-w / 3, l))], "navy_d")
    k.decal("f", x, y - 0.035, z, 0.020, 0.020, "red_d", poly=[(0.5 * COS(a), 0.5 * SIN(a)) for a in range(0, 360, 45)])


def machine(k):
    """消息回收机：台面正中一个铜圈圆槽，后面立着面板，前脸有散热缝、出票口、两只抽屉。"""
    x0, x1 = MX - MW / 2, MX + MW / 2
    k.solid(MX, 1.29, 0, MW, 0.54, 1.85)
    k.box(MX, 1.30, 0, MW - 0.06, 0.46, 0.08, "iron", 0.006, "bk")
    k.box(MX, 1.29, 0.08, MW, 0.54, TOP - 0.10, TL("mc_paint"), 0.014, "bk")
    k.box(MX, 1.285, TOP - 0.02, MW + 0.03, 0.57, 0.02, "steel", 0.006, "k")
    k.box(MX, 1.42, TOP, MW, 0.28, 0.83, TL("mc_paint"), 0.016, "bk")
    k.decal("f", MX, FRONT - 0.008, PANEL[2], PANEL[0], PANEL[1], P("mc_panel"))
    # 前脸
    yf = 1.02
    for i in range(7):
        k.box(MX - 0.46, yf - 0.002, 0.56 + i * 0.042, 0.40, 0.010, 0.018, "iron", 0.002, "k")
    for i, z in enumerate((0.16, 0.36)):
        k.box(MX - 0.46, yf - 0.006, z, 0.46, 0.014, 0.17, TL("mc_paint"), 0.006, "k")
        k.box(MX - 0.46, yf - 0.018, z + 0.105, 0.16, 0.016, 0.026, "steel", 0.005, "k")
        k.decal("f", MX - 0.46, yf - 0.0135, z + 0.065, 0.10, 0.042, P("sf_tags", cell(4 + 3 * i, 4, 2)))
    k.box(MX + 0.44, yf - 0.007, 0.58, 0.30, 0.016, 0.24, "steel_d", 0.006, "k")
    k.box(MX + 0.44, yf - 0.018, 0.745, 0.130, 0.012, 0.030, "brass", 0.004, "k")
    k.box(MX + 0.44, yf - 0.0235, 0.755, 0.096, 0.003, 0.010, "void", 0, "k")
    k.box(MX + 0.44, yf - 0.045, 0.60, 0.17, 0.070, 0.008, "steel", 0.003)
    k.box(MX + 0.44, yf - 0.078, 0.60, 0.17, 0.006, 0.026, "steel", 0.002)
    for x in (x0 + 0.05, x1 - 0.05):
        for z in (0.14, 0.88):
            k.bolt("f", x, yf, z, 0.012)
    k.box(MX + 0.44, yf - 0.006, 0.16, 0.46, 0.014, 0.34, TL("mc_paint"), 0.006, "k")
    k.tube([(MX + 0.60, yf - 0.012, 0.27), (MX + 0.60, yf - 0.048, 0.28), (MX + 0.60, yf - 0.048, 0.38), (MX + 0.60, yf - 0.012, 0.39)], 0.008, "steel", 6)
    # 圆槽：铜圈磨得发亮，里头是黑的
    x, y = SLOT
    k.lathe(x, y, TOP, [(0.098, 0), (0.098, 0.006), (0.086, 0.010)], "steel_d", 24, cap=(False, False))
    k.lathe(x, y, TOP, [(0.076, 0.004), (0.074, 0.032), (0.064, 0.044), (0.034, 0.047), (0.025, 0.042)], "brass", 24, cap=(False, False))
    k.lathe(x, y, TOP, [(0.030, 0.0465), (0.026, 0.046)], "gold", 24, cap=(False, False))
    k.lathe(x, y, TOP, [(0, 0.012), (0.025, 0.012), (0.025, 0.043)][::-1], "void", 20, cap=(False, False))
    for a in (45, 135, 225, 315):
        k.ball(x + 0.088 * COS(a), y + 0.088 * SIN(a), TOP + 0.008, 0.006, "steel", 6, 4)
    k.decal("t", x + 0.225, y - 0.035, TOP + 0.0012, 0.200, 0.081, P("mc_label"), rot=-4)
    # 面板上立体的几样：表框、按键、旋钮、小灯（没亮）
    for px in (78, 192):
        u, v = on_panel(px, 142)
        with k.at(u, FRONT - 0.008, v, rx=90):
            k.lathe(0, 0, 0, [(0.1155, 0.005), (0.1005, 0.005)], "steel", 24, cap=(False, False))
    for px, c in ((262, "steel_d"), (286, "red_d")):
        u, v = on_panel(px + 30, 228)
        with k.at(u, FRONT - 0.008, v, rx=90):
            k.lathe(0, 0, 0, [(0.022, 0), (0.020, 0.020), (0.012, 0.024), (0, 0.024)], c, 14, cap=(False, False))
        k.box(u, FRONT - 0.034, v - 0.002, 0.003, 0.002, 0.018, "white", 0)
    for i in range(12):
        u, v = on_panel(54 + i * 48.4, 278)
        with k.at(u, FRONT - 0.008, v, rx=90):
            k.lathe(0, 0, 0, [(0.019, 0), (0.019, 0.004), (0.014, 0.005), (0.012, 0.012), (0, 0.017)], "slate", 10, cap=(False, False), on=[None, None, C("green_d"), C("green_d")])
    # 顶上往上走的线
    for x, c in ((MX - 0.52, "black"), (MX - 0.46, "red_d"), (MX - 0.41, "black"), (MX + 0.55, "slate")):
        k.tube([(x, 1.42, 1.80), (x, 1.42, 1.92), (x - 0.03, 1.36, 2.12), (x - 0.03, 1.31, H - 0.04)], 0.013, c, 7, caps=False)


def terminal(k):
    x, z = TERM
    k.solid(x, 1.36, 0.94, 0.62, 0.42, 0.72)
    with k.at(x, 0, 0):
        k.box(0, 1.43, z - 0.24, 0.58, 0.26, 0.48, "cream", 0.022, "k")
        k.box(0, 1.300, z - 0.225, 0.54, 0.020, 0.45, "offwhite", 0.012, "k")
        k.box(0, 1.289, z - 0.170, 0.435, 0.010, 0.330, "iron", 0.008, "k")
        with k.lit(0.92):
            k.decal("f", 0, 1.2835, z, 0.402, 0.292, S("scr_zao"), poly=rrect(1, 1, 0.07, 4))
        k.box(0.20, 1.287, z - 0.208, 0.050, 0.010, 0.016, L("l_green"), 0.002, "k")
        k.box(-0.18, 1.287, z - 0.208, 0.11, 0.008, 0.014, "slate", 0.002, "k")
        for s in (-1, 1):  # 三角架
            k.tube([(s * 0.22, 1.54, z - 0.44), (s * 0.22, 1.24, z - 0.27)], 0.010, "iron", 6)
        # 键盘板
        k.box(0, 1.30, z - 0.275, 0.60, 0.40, 0.022, "wood", 0.005)
        k.box(0, 1.19, z - 0.253, 0.44, 0.15, 0.022, "cream", 0.007, "b", tx=0, ty=0)
        for j in range(4):
            for i in range(12 - (j == 0) * 5):
                w = 0.030 if j else (0.030 if i != 3 else 0.150)
                xx = -0.187 + i * 0.034 if j else (-0.187 + i * 0.034 if i < 3 else -0.015 if i == 3 else 0.051 + (i - 3) * 0.034)
                k.box(xx, 1.140 + j * 0.034, z - 0.232, w, 0.028, 0.010, ("offwhite", "grey_l")[(i + j) % 7 == 0], 0.002, "b")


def desk(k):
    """靠右墙的木桌：保温桶、搪瓷杯、笔筒、奶奶的字条。日志是另一件，摊在桌子中间。"""
    x0, x1, y0, y1, z = 1.36, 1.94, -0.66, 0.80, LOG[2]
    k.solid((x0 + x1) / 2, (y0 + y1) / 2, 0, x1 - x0, y1 - y0, z)
    for i in range(3):
        k.box(x0 + (i + 0.5) * (x1 - x0) / 3, (y0 + y1) / 2, z - 0.030, (x1 - x0) / 3 - 0.002, y1 - y0, 0.030, r_(k, "t_wood", "t_wood_l"), 0.004)
    for x in (x0 + 0.05, x1 - 0.05):
        for y in (y0 + 0.06, y1 - 0.06):
            k.box(x, y, 0, 0.050, 0.050, z - 0.030, "wood_d", 0.005)
    k.box(x0 + 0.045, (y0 + y1) / 2, z - 0.120, 0.020, y1 - y0 - 0.12, 0.090, "wood_d", 0.004)
    k.box(x0 + 0.030, 0.42, z - 0.112, 0.016, 0.44, 0.074, T("t_wood"), 0.004)
    k.ball(x0 + 0.014, 0.42, z - 0.075, 0.012, "brass", 8, 6)
    # 保温桶
    q = (1.76, 0.60)
    k.lathe(*q, z, [(0.062, 0), (0.066, 0.008), (0.066, 0.170), (0.060, 0.182), (0.046, 0.190), (0.046, 0.196)], "red", 20, on=[None, C("red"), C("cream"), C("red_d"), C("red_d")], cap=(True, False))
    k.lathe(*q, z + 0.196, [(0.050, 0), (0.052, 0.010), (0.052, 0.050), (0.044, 0.060), (0, 0.062)], "steel", 20, cap=(True, False))
    k.tube([(q[0] + 0.066 * COS(a) * 1.0, q[1] - 0.066 * 0, z + 0.150 + 0.16 * SIN(a)) for a in range(0, 181, 20)], 0.004, "steel_d", 5)
    k.decal("l", 1.44, 0.62, z + 0.0015, 0.001, 0.001, "white")
    with k.at(1.52, 0.60, z + 0.0012, rz=-78):
        k.decal("t", 0, 0, 0, 0.115, 0.087, P("wl_note"))
    # 搪瓷杯、笔筒
    with k.at(1.80, -0.34, z):
        k.lathe(0, 0, 0, [(0.034, 0), (0.038, 0.004), (0.040, 0.076), (0.042, 0.080), (0.038, 0.080), (0.036, 0.012), (0, 0.010)], "white", 18, on=[None, C("white"), C("blue_d"), C("blue_d"), None, C("tea")], cap=(True, False))
        k.tube([(0.038, 0, 0.062), (0.062, 0, 0.060), (0.066, 0, 0.040), (0.058, 0, 0.020), (0.038, 0, 0.018)], 0.005, "white", 6)
    with k.at(1.84, -0.52, z):
        k.lathe(0, 0, 0, [(0.036, 0), (0.036, 0.095), (0.032, 0.095), (0.032, 0.010), (0, 0.010)], T("t_zinc"), 14, cap=(True, False))
        for i, c in enumerate(("yellow", "red", "blue", "green", "yellow")):
            a = 70 * i
            k.tube([(0.018 * COS(a), 0.018 * SIN(a), 0.012), (0.030 * COS(a), 0.030 * SIN(a), 0.165 + 0.008 * (i % 3))], 0.0038, c, 6)


def r_(k, *names):
    return T(k.rng.choice(names))


def window(k):
    """右墙的小窗：脏玻璃，外头钉着两块板。"""
    y0, y1, z0, z1 = 0.10, 1.22, 1.34, 1.98
    k.decal("l", X - 0.012, (y0 + y1) / 2, (z0 + z1) / 2, y1 - y0, z1 - z0, "sky")
    for z, a in ((1.50, 4), (1.80, -6)):
        with k.at(X - 0.014, (y0 + y1) / 2, z, rx=a):
            k.box(0, 0, -0.07, 0.006, y1 - y0, 0.14, "navy", 0, "r")
    for a, b, c, d in ((y0 - 0.05, y1 + 0.05, z0 - 0.05, z0), (y0 - 0.05, y1 + 0.05, z1, z1 + 0.05), (y0 - 0.05, y0, z0, z1), (y1, y1 + 0.05, z0, z1), (y0 + 0.36, y0 + 0.385, z0, z1), (y0 + 0.735, y0 + 0.76, z0, z1)):
        k.box(X - 0.022, (a + b) / 2, c, 0.036, b - a, d - c, "wood_d", 0.004, "r")
    k.box(X - 0.05, (y0 + y1) / 2, z0 - 0.07, 0.10, y1 - y0 + 0.16, 0.022, T("t_wood"), 0.004, "r")
    # 窗台上一盆早就干了的草，和一只石头小鲸
    k.lathe(X - 0.055, 0.98, z0 - 0.048, [(0.026, 0), (0.036, 0.055), (0.039, 0.055), (0.039, 0.064), (0.032, 0.064), (0.030, 0.052), (0, 0.050)], "terra", 12, cap=(True, False))
    for i in range(7):
        a = 51 * i
        k.tube([(X - 0.055, 0.98, z0), (X - 0.055 + 0.018 * COS(a), 0.98 + 0.018 * SIN(a), z0 + 0.06), (X - 0.055 + 0.040 * COS(a), 0.98 + 0.050 * SIN(a), z0 + 0.085 - 0.02 * (i % 3))], 0.0022, "straw", 4)
    with k.at(X - 0.055, 0.34, z0 - 0.048, rz=80):
        k.ball(0, 0, 0.026, 0.040, "stone", 12, 8, sz=0.66)
        k.tube([(0.034, 0, 0.026), (0.058, 0, 0.034), (0.070, 0, 0.052)], 0.010, "stone", 7)
        for s in (-1, 1):
            k.ball(0.074, s * 0.014, 0.056, 0.013, "stone", 8, 5, sz=0.4)


def shelf(k):
    """左墙的格子架：捡回来还没送出去的信和小包裹，格子下沿贴着签。"""
    r = k.rng
    x0, x1, y0, y1, z0, z1 = -X, -X + 0.235, -0.34, 1.04, 0.62, 1.92
    k.solid((x0 + x1) / 2, (y0 + y1) / 2, 0, x1 - x0, y1 - y0, z1)
    ny, nz, t = 5, 5, 0.018
    dy, dz = (y1 - y0 - t) / ny, (z1 - z0 - t) / nz
    xc, w = (x0 + x1) / 2, x1 - x0
    k.decal("r", x0 + 0.010, (y0 + y1) / 2, (z0 + z1) / 2, y1 - y0, z1 - z0, "wood_d")
    for i in range(ny + 1):
        k.box(xc, y0 + t / 2 + i * dy, z0, w, t, z1 - z0, T("t_wood"), 0.003, "l")
    for j in range(nz + 1):
        k.box(xc + 0.001, (y0 + y1) / 2, z0 + j * dz, w, y1 - y0, t, T("t_wood_l"), 0.003, "l")
    for i in range(ny):
        for j in range(nz):
            cy, cz = y0 + t + (i + 0.5) * dy - t / 2, z0 + j * dz + t
            k.decal("r", x1 + 0.0022, cy, cz - t / 2, 0.070, 0.0165 * 3.0 * 0.5, P("sf_tags", cell((i * 3 + j * 2) % 8, 4, 2)))
            kind = r.random()
            if kind < 0.66:  # 竖着靠的几封信
                for q in range(r.choice((1, 2, 2, 3, 4))):
                    a = r.uniform(-9, 9)
                    with k.at(x1 - 0.045 - q * 0.030, cy + r.uniform(-0.035, 0.035), cz, rx=a, ry=-r.uniform(5, 14)):
                        k.decal("r", 0, 0, 0.082, 0.112, 0.158, P("sf_env", cell(r.randrange(3), 3, 1)))
            elif kind < 0.84:  # 小包裹
                a, b, c = r.uniform(0.09, 0.14), r.uniform(0.10, 0.17), r.uniform(0.07, 0.13)
                k.box(xc + 0.02, cy, cz, a, b, c, r.choice((T("t_kraft"), "pink_l", "sky")), 0.004, "b")
                k.box(xc + 0.02, cy, cz, a + 0.002, 0.008, c + 0.002, "red", 0, "b")
                k.box(xc + 0.02, cy, cz, 0.008, b + 0.002, c + 0.002, "red", 0, "b")
    # 架子底下：木箱和一摞旧日志
    k.box(-X + 0.20, 0.02, 0, 0.34, 0.46, 0.30, T("t_wood_l"), 0.006, "b")
    for z in (0.05, 0.17):
        k.box(-X + 0.20 + 0.172, 0.02, z, 0.010, 0.47, 0.075, T("t_wood"), 0.003, "l")
    z = 0
    for i in range(8):
        h = r.uniform(0.022, 0.034)
        k.box(-X + 0.17 + r.uniform(-0.012, 0.012), 0.70 + r.uniform(-0.012, 0.012), z, 0.18, 0.24, h, r.choice(("navy", "red_d", "green_d", "navy", "cocoa")), 0.003, "b")
        k.box(-X + 0.17 + 0.080, 0.70, z + 0.003, 0.026, 0.232, h - 0.006, "paper", 0, "bl")
        z += h
    # 架子顶上：站员帽
    with k.at(-X + 0.13, 0.62, z1, rz=-90):
        k.lathe(0, 0, 0, [(0.098, 0), (0.100, 0.044), (0.128, 0.078), (0.118, 0.094), (0, 0.098)], "navy", 20, cap=(True, False), on=[C("navy_d"), None, None, None])
        k.lathe(0, 0, 0.012, [(0.1015, 0), (0.1015, 0.020)], "gold", 20, cap=(False, False))
        k.lathe(0, -0.020, 0.006, [(0.092, 0), (0.134, -0.012), (0.134, -0.008), (0.092, 0.006)], "black", 20, arc=(-62, 62), cap=(False, False))
        k.box(0, -0.101, 0.030, 0.034, 0.010, 0.028, "gold", 0.004)


def pinned(k):
    """墙上贴的：孙女的画贴在机器右边，日历挂在画下面，门边一排挂钩。"""
    y = Y - 0.006
    k.box(1.50, y - 0.002, 1.44, 0.30, 0.008, 0.38, "wood_d", 0.003, "k")
    k.decal("f", 1.50, y - 0.0072, 1.625, 0.272, 0.343, P("wl_cal"))
    k.decal("f", 1.49, y, 2.05, 0.315, 0.225, P("wl_draw"), rot=-3)
    for s in (-1, 1):
        k.ball(1.49 + s * 0.140, y - 0.004, 2.146 - s * 0.007, 0.008, "red" if s > 0 else "blue", 8, 5)
    # 门右边：挂钩板，毛巾、手电
    yy = -Y + 0.010
    k.box(-0.02, yy, 1.60, 0.80, 0.020, 0.09, T("t_wood"), 0.004, "f")
    for x in (-0.32, -0.12, 0.08, 0.28):
        k.tube([(x, yy + 0.008, 1.655), (x, yy + 0.050, 1.640), (x, yy + 0.062, 1.665)], 0.006, "brass", 6)
    k.grid(lambda u, v: (-0.40 + 0.19 * u + 0.006 * math.sin(v * 9), yy + 0.030 + 0.012 * math.sin(u * 9.4 + v * 2) + 0.018 * v, 1.16 + 0.48 * v), 8, 5, "sky_l", 0.004)
    with k.at(0.08, yy + 0.060, 1.655, rx=180):
        k.lathe(0, 0, 0.02, [(0.014, 0), (0.016, 0.110), (0.026, 0.135), (0.026, 0.165), (0.022, 0.166), (0, 0.160)], "red", 12, cap=(True, False), on=[None, C("black"), C("steel"), C("steel"), C("cream")])


@prop("relay_room", "第零基站的屋里", (None, None, None), "big", "boxes", far=False, keep="xyz")
def _(k):
    k.aod = 0.70
    k.ground = False
    shell(k)
    machine(k)
    clock(k, Y, 0)
    terminal(k)
    desk(k)
    window(k)
    shelf(k)
    pinned(k)
    k.lamp(TERM[0], 0.98, TERM[1] + 0.02, "#6DF2AE", 2.6)
    k.lamp(1.05, -0.05, 1.45, "#6DF2AE", 1.6)


def core(k, x, y, z, ring=True):
    """灯芯：拇指粗的玻璃管，两头黄铜帽，里头一根亮着的丝。"""
    k.lathe(x, y, z, [(0.0095, 0), (0.0125, 0.002), (0.0125, 0.013), (0.0112, 0.015)], "brass", 14, cap=(True, False))
    k.lathe(x, y, z + 0.015, [(0.0104, 0), (0.0108, 0.004), (0.0108, 0.050), (0.0104, 0.054)], S("gl_aqua"), 14, cap=(False, False))
    k.lathe(x, y, z + 0.069, [(0.0112, 0), (0.0125, 0.002), (0.0125, 0.012), (0.0085, 0.016), (0, 0.017)], "brass", 14, cap=(False, False))
    for a in (20, 200):
        k.box(x + 0.0114 * SIN(a), y - 0.0114 * COS(a), z + 0.020, 0.0030, 0.0016, 0.044, "white", 0)


@prop("core_tube", "灯芯", (None, None, 0.086), "small", "none", far=False)
def _(k):
    core(k, 0, 0, 0)
    k.lamp(0, 0, 0.045, "#6FF0E0", 1.6)


@prop("relay_on", "第零基站恢复运行", (None, None, None), "small", "none", far=False, keep="xyz")
def _(k):
    """盖在 relay_room 上面的一层：终端换了字，十二盏小灯和示波屏亮着，灯芯立在槽里，钟走了一格，灯泡亮了，出票口吐出一张票。"""
    x, z = TERM
    with k.lit(0.92):
        k.decal("f", x, 1.2800, z, 0.402, 0.292, S("scr_run"), poly=rrect(1, 1, 0.07, 4))
        u, v = on_panel(320, 143)
        k.decal("f", u, FRONT - 0.0105, v, 108 / 640 * PANEL[0], 86 / 344 * PANEL[1], S("mc_scope"))
    for i in range(12):
        u, v = on_panel(54 + i * 48.4, 278)
        with k.at(u, FRONT - 0.0125, v, rx=90):
            k.lathe(0, 0, 0, [(0.0150, 0), (0.0132, 0.009), (0, 0.0145)], L(("l_green", "l_green", "l_amber", "l_green", "l_blue", "l_green")[i % 6]), 10, cap=(False, False))
    clock(k, Y - 0.040, 1)
    x, y = SLOT
    core(k, x, y, TOP + 0.013)
    k.lathe(x, y, TOP, [(0.0345, 0.0476), (0.0262, 0.0476)], S("gl_aqua"), 24, cap=(False, False))
    k.ball(-0.10, -0.10, 1.930, 0.0355, L("l_warm"), 12, 8, sz=1.15)
    k.grid(lambda u, v: (MX + 0.44 - 0.0275 + 0.055 * u, 1.02 - 0.024 - 0.030 * math.sin(v * 1.7), 0.7595 - 0.088 * v), 1, 5, S("tk_blank"), 0.0012, dims=(0.055, 0.1))
    k.lamp(-0.10, -0.10, 1.80, "#FFD9A0", 3.8)
    k.lamp(x, y - 0.12, TOP + 0.16, "#6FF0E0", 1.8)


def book(k, left, right, n):
    """摊开的工作日志：硬壳，两边纸各鼓一点；n 是左边翻过去的厚度（0–1）。上沿朝后。"""
    w, d = 0.172, 0.228
    k.box(-w / 2 - 0.004, 0, 0, w + 0.010, d + 0.010, 0.004, "navy", 0.0015)
    k.box(w / 2 + 0.004, 0, 0, w + 0.010, d + 0.010, 0.004, "navy", 0.0015)
    for s, t, sk in ((-1, 0.004 + 0.014 * n, left), (1, 0.004 + 0.014 * (1 - n), right)):
        f = lambda u, v, s=s, t=t: (s * w * (1 - u) if s < 0 else w * u, -d / 2 + d * v, 0.004 + t * min(1, 0.25 + 2.6 * (1 - u if s < 0 else u) ** 0.7) * (1 - 0.10 * (1 - u if s < 0 else u)))
        k.grid(f, 7, 1, P(sk), 0.0006, dims=(w, d))
        k.box(s * (w / 2 + 0.002), 0, 0.004, w - 0.006, d - 0.004, t * 0.80, "paper", 0.0005, "b")


@prop("relay_log", "摊开的工作日志", (None, None, None), "small", "none", far=False)
def _(k):
    book(k, "log_a", "log_b", 0.25)


@prop("relay_log_end", "翻到最后几页的工作日志", (None, None, None), "small", "none", far=False)
def _(k):
    book(k, "log_c", "log_d", 0.62)


@prop("relay_chair", "基站里的折叠椅", (None, None, None), "small", "boxes", far=False)
def _(k):
    """会被拖来拖去、踩上去的那一把：样子和街上的折叠椅一样，碰撞分成椅面和椅背两块，人能站在椅面上。"""
    PROPS["folding_chair"].fn(k)
    k.solid(0, -0.035, 0, 0.42, 0.40, 0.464)
    k.solid(0, 0.19, 0.464, 0.42, 0.06, 0.34)
