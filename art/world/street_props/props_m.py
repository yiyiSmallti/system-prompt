"""「环线」末班车用的两件：长椅上写了又划掉的运行日志、电车开到海边时窗外的一片夜海。约定同 props_a。"""

import math

from kit import C, L, OUTSIDE, P, Skin
from props_a import prop
from props_k import book


@prop("station_log", "写了又划掉的运行日志", (None, None, None), "small", "none", far=False)
def _(k):
    """翻在最后一页：左边厚，右边只剩底下的硬壳。笔搁在右页上，笔帽在旁边。"""
    book(k, "lp_log_a", "lp_log_b", 0.94)
    a, b = (0.060, -0.062), (0.128, 0.052)
    k.tube([(*a, 0.0135), (a[0] + (b[0] - a[0]) * 0.12, a[1] + (b[1] - a[1]) * 0.12, 0.0140)], 0.0011, "gold", 5)
    k.tube([(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, 0.0140) for t in (0.12, 0.22, 1.0)], 0.0044, "navy_d", 8)
    k.tube([(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, 0.0140) for t in (0.40, 0.43)], 0.0047, "gold", 8)
    k.tube([(0.205, -0.030, 0.0048), (0.222, 0.028, 0.0048)], 0.0050, "navy_d", 8)


HORIZON = 1.44  # 和车窗外那圈风景的地平线一样高


@prop("sea_night", "电车窗外的夜海", (None, None, None), "mid", "none", far=False, keep="xyz")
def _(k):
    """挡在车厢南侧的窗和那圈风景之间：原点是车厢地面的正中一侧，海在 +y 那边 2.2 米，两头弯回来贴着车身。"""
    k.lit(1)
    y0, y1, far, half, bend = -1.45, 5.0, 2.20, 10.6, 2.05
    sky = Skin(OUTSIDE, "print", "lp_sea", None)
    z = lambda v: HORIZON + (v - 0.5) * 2 * ((HORIZON - y0) if v < 0.5 else (y1 - HORIZON))

    def at(s):  # 沿着这道墙走 s 米（正中是 0）
        x = abs(s)
        if x <= half:
            q = (x, far)
        else:
            a = min((x - half) / bend, math.pi / 2)
            q = (half + bend * math.sin(a), far - bend * (1 - math.cos(a)))
        return math.copysign(q[0], s), q[1]

    whole = half + bend * math.pi / 2
    n = 6
    for i in range(n):  # 六段首尾镜像着接，看不出接缝
        a, b = -whole + 2 * whole * i / n, -whole + 2 * whole * (i + 1) / n
        flip = i % 2 == 1
        rows = (0, 0.25, 0.5, 0.75, 1)
        m = 6
        for j in range(m):
            for q in range(4):
                s0, s1 = a + (b - a) * j / m, a + (b - a) * (j + 1) / m
                V = [(*at(s0), z(rows[q])), (*at(s1), z(rows[q])), (*at(s1), z(rows[q + 1])), (*at(s0), z(rows[q + 1]))]
                u0, u1 = (1 - j / m, 1 - (j + 1) / m) if flip else (j / m, (j + 1) / m)
                k.emit(V, [((0, 1, 2, 3), sky, [(u0, rows[q]), (u1, rows[q]), (u1, rows[q + 1]), (u0, rows[q + 1])], (1, 1), False)])

    def spark(s, h, w, tall, sk):  # 贴在那面墙前一点点的一点亮
        (x0, d0), (x1, d1) = at(s - w / 2), at(s + w / 2)
        e = 0.03
        k.emit([(x0, d0 - e, h - tall / 2), (x1, d1 - e, h - tall / 2), (x1, d1 - e, h + tall / 2), (x0, d0 - e, h + tall / 2)], [((0, 1, 2, 3), L(sk), None, (1, 1), False)])

    def trail(s, w, sk):  # 灯影：一道道短横，越往下越宽越疏
        for i, (d, m, t) in enumerate(((0.046, 0.9, 0.010), (0.098, 1.3, 0.010), (0.170, 0.8, 0.011), (0.262, 1.1, 0.011))):
            spark(s + (0.006, -0.012, 0.014, -0.006, 0.018, -0.010)[i], HORIZON - d, w * m, t, sk)

    def boat(s, size, deck, mast, side):
        """夜钓、归港的船：一排舱灯，桅杆顶一点白，船舷一红一绿只看得见一边。"""
        for i in range(deck):
            spark(s + (i - (deck - 1) / 2) * 0.058 * size, HORIZON + 0.030 * size, 0.036 * size, 0.032 * size, "l_amber")
        if mast:
            spark(s + 0.040 * size, HORIZON + mast * size, 0.027 * size, 0.027 * size, "l_warm")
        if side:
            spark(s - (deck / 2 + 0.7) * 0.058 * size, HORIZON + 0.040 * size, 0.018 * size, 0.018 * size, side)
        trail(s, 0.034 * size * (1 + 0.45 * deck), "l_amber")

    for s, size, deck, mast, side in ((-7.9, 0.8, 2, 0.10, None), (-5.2, 1.2, 4, 0.14, "l_red"), (-3.3, 0.7, 1, 0, None), (-1.42, 1.4, 4, 0.15, "l_green"), (-0.30, 0.8, 1, 0.12, None), (0.62, 0.9, 2, 0, "l_red"),
                                       (1.85, 1.3, 3, 0.14, None), (3.05, 0.7, 1, 0, None), (4.60, 1.1, 4, 0.13, "l_green"), (6.70, 0.8, 1, 0.10, None), (8.6, 1.2, 3, 0.14, None)):
        boat(s, size, deck, mast, side)
    r = k.rng
    for _ in range(26):  # 几颗星
        s, h = r.uniform(-9.5, 9.5), r.uniform(1.95, 3.9)
        w = r.uniform(0.0045, 0.0085)
        spark(s, h, w, w, r.choice(("l_white", "l_white", "l_cool")))
