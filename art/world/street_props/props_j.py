"""学生会室夜里亮着的窗，和旁边楼梯间的窗：贴在主楼拱窗的玻璃前面，石头窗棂挡在它外头。约定同 props_a。
人影是照会长的模型取的轮廓（council_shade.json：侧面写字、伸出手往外看、只剩桌椅），没有重画。"""

import json
from pathlib import Path

from mathutils import Vector
from kit import C, L, skin
from props_a import prop

SHADE = "iron"  # 人影
CUT = json.loads((Path(__file__).parent / "council_shade.json").read_text())
HALF = 0.93  # 窗洞半宽


def rect(k, x0, z0, x1, z1, sk, y=-0.004):
    k.emit([Vector((x, y, z)) for x, z in ((x0, z0), (x1, z0), (x1, z1), (x0, z1))], [([0, 1, 2, 3], skin(sk), None, (1, 1), False)])


def trim(poly, axis, edge, more):
    """多边形切掉一边：留下 axis 坐标大于（more）或小于 edge 的部分。"""
    out = []
    keep = lambda p: (p[axis] >= edge) == more or p[axis] == edge
    for a, b in zip(poly, poly[1:] + poly[:1]):
        if keep(a):
            out.append(a)
        if keep(a) != keep(b):
            t = (edge - a[axis]) / (b[axis] - a[axis])
            out.append(tuple(p + (q - p) * t for p, q in zip(a, b)))
    return out


def shade(k, name, x, sill, base, big=1.15):
    """把 name 那张人影贴上窗：离地 sill 米以下看不见，那条线落在窗上 base 米高；big 是影子放大几倍。"""
    d = CUT[name]
    for t in d["t"]:
        p = [((d["v"][i][0]) * big + x, (d["v"][i][1] - sill) * big + base) for i in t]
        for axis, edge, more in ((1, base, True), (0, -HALF, True), (0, HALF, False)):
            p = trim(p, axis, edge, more) if p else p
        if len(p) < 3:
            continue
        area = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(p, p[1:] + p[:1]))
        if abs(area) < 1e-6:
            continue
        p = p if area > 0 else p[::-1]
        k.emit([Vector((u, -0.004, v)) for u, v in p], [(list(range(len(p))), skin(SHADE), None, (1, 1), False)])


def room(k):
    """亮着的窗：暖黄的一整片，右半边透出书架，左上角吊着灯。"""
    rect(k, -HALF, 0, HALF, 2.40, L("l_warm"), 0)
    r = k.rng
    for z in (0.34, 0.74, 1.14):
        rect(k, 0.14, z, 0.90, z + 0.018, L("l_amber"), -0.002)
        x = 0.17
        while x < 0.84:
            w = r.uniform(0.022, 0.048)
            if r.random() < 0.82:
                rect(k, x, z + 0.018, x + w, z + r.uniform(0.19, 0.29), L("l_amber"), -0.002)
            x += w + 0.006
    rect(k, 0.14, 0, 0.156, 1.46, L("l_amber"), -0.002)
    rect(k, 0.884, 0, 0.90, 1.46, L("l_amber"), -0.002)
    rect(k, -0.726, 1.72, -0.714, 2.40, L("l_amber"), -0.002)
    k.emit([Vector((x, -0.002, z)) for x, z in ((-0.85, 1.60), (-0.59, 1.60), (-0.67, 1.72), (-0.77, 1.72))], [([0, 1, 2, 3], skin(L("l_amber")), None, (1, 1), False)])


def desk(k):
    """窗台后面那张桌子的边，桌上一摞文件，摞得很齐。"""
    rect(k, -HALF, 0, 0.02, 0.20, SHADE)
    rect(k, 0.07, 0, 0.128, 0.20, SHADE)
    rect(k, -0.90, 0.24, -0.76, 0.46, SHADE)


@prop("window_council_work", "学生会室的窗：会长低头写着", (None, None, 2.4), "small", "none", far=False)
def _(k):
    """她坐在窗前低着头写字，一动不动。"""
    room(k)
    desk(k)
    shade(k, "work", -0.16, 0.695, 0.20)


@prop("window_council_look", "学生会室的窗：会长往下看", (None, None, 2.4), "small", "none", far=False)
def _(k):
    """她站到窗前，伸出一只手，往外看。"""
    room(k)
    shade(k, "look", -0.45, 0.63, 0.0)


@prop("window_council_empty", "学生会室的窗：没有人", (None, None, 2.4), "small", "none", far=False)
def _(k):
    """灯还亮着，椅子空了，桌上那摞文件还在。"""
    room(k)
    desk(k)
    shade(k, "empty", -0.16, 0.695, 0.20)


def stairs(k, way):
    """楼梯间：一整片亮，窗后一段楼梯斜着下去，带扶手。way 是往哪边下，1 是画面右边。"""
    rect(k, -HALF, 0, HALF, 2.40, L("l_warm"), 0)
    rect(k, -HALF, 1.92, HALF, 1.94, L("l_amber"), -0.002)
    n, run, rise = 7, 2 * HALF / 7, 0.165
    for i in range(n):
        x = way * (-HALF + run * i)
        x0, x1 = sorted((x, x + way * run))
        z = 1.28 - rise * i
        rect(k, x0, z - 0.21, x1, z, SHADE)
        mid = (x0 + x1) / 2
        rect(k, mid - 0.011, z, mid + 0.011, z + 0.74 - rise * 0.5, SHADE, -0.005)
    slope = -way * rise / run
    top = lambda x: 1.28 + 0.74 + slope * x - rise * 3.5
    k.emit([Vector((x, -0.006, top(x) + d)) for x, d in ((-HALF, -0.025), (HALF, -0.025), (HALF, 0.025), (-HALF, 0.025))], [([0, 1, 2, 3], skin(SHADE), None, (1, 1), False)])


@prop("window_stairs_up", "楼梯间的窗：二楼", (None, None, 2.4), "small", "none", far=False)
def _(k):
    """二楼的灯亮了，楼梯往右下去。"""
    stairs(k, 1)


@prop("window_stairs_down", "楼梯间的窗：一楼", (None, None, 2.4), "small", "none", far=False)
def _(k):
    """一楼的灯也亮了，楼梯折回来往左下去。"""
    stairs(k, -1)
