"""电车的贴图：ads.png（20 张车内广告 + 路线图）、train.png（座椅、地板、标识、下一节车厢）、window_scroll.png（窗外，左右无缝）"""
import math
import random

import numpy as np
from PIL import Image

from geo import curve, fbm, noise2
from paint import *

AW, AH = 500, 354                                     # B3 横版广告 515×364 毫米
ADS, TRAIN = [], []


def ad(name):
    def deco(fn):
        ADS.append((name, AW, AH, fn, 2))
        return fn
    return deco


def art(name, w, h, S=2, to=TRAIN):
    def deco(fn):
        to.append((name, w, h, fn, S))
        return fn
    return deco


# ------------------------------------------------------------ 小工具

def fit(c, x, y, t, size, maxw, col, f='b', an='mm', **k):
    """写一行字，太宽就缩小"""
    w = c.width(t, size, f) + k.get('sp', 0) * size * len(t)
    return c.text(x, y, t, size * min(1, maxw / w), col, f, an, **k)


def pill(c, x, y, t, size, bg, fg='#FFFFFF', f='b', an='m', r=None, px=.55, py=.36):
    """带底色的小标签；an：m 居中，l 靠左，r 靠右"""
    w = c.width(t, size, f) + size * px * 2
    h = size * (1 + py * 2)
    x0 = {'m': x - w / 2, 'l': x, 'r': x - w}[an]
    c.rect(x0, y - h / 2, x0 + w, y + h / 2, bg, h / 2 if r is None else r)
    c.text(x0 + w / 2, y, t, size, fg, f)
    return x0 + w


def foot(c, bg, name, info, fg='#FFFFFF', h=46, f='b'):
    c.rect(0, AH - h, AW, AH, bg)
    c.text(20, AH - h / 2, name, 24, fg, f, 'lm')
    w = c.width(name, 24, f)
    fit(c, AW - 20, AH - h / 2, info, 15, AW - 60 - w, fg, 'b', 'rm')


def blob(c, x, y, pts, fill, line=None, w=2.0, k=1.0, n=72):
    q = [(x + a * k, y + b * k) for a, b in curve(pts, n, True)]
    c.poly(q, fill)
    if line:
        c.line(q + q[:1], line, w)


def spark(c, x, y, r, col='#FFFFFF', k=.22):
    c.poly([(x + (r if i % 2 == 0 else r * k) * math.cos(i * math.pi / 4), y + (r if i % 2 == 0 else r * k) * math.sin(i * math.pi / 4)) for i in range(8)], col)


def arrow(c, pts, col, w=5, h=13):
    P = [(float(a), float(b)) for a, b in pts]
    (x0, y0), (x1, y1) = P[-2], P[-1]
    a = math.atan2(y1 - y0, x1 - x0)
    P[-1] = (x1 - math.cos(a) * h * .8, y1 - math.sin(a) * h * .8)
    c.line(P, col, w)
    c.poly([(x1, y1), (x1 - h * math.cos(a - .5), y1 - h * math.sin(a - .5)), (x1 - h * math.cos(a + .5), y1 - h * math.sin(a + .5))], col)


def rays(c, x, y, R_, n, col, a0=0.0, k=.5):
    for i in range(n):
        a = a0 + i * math.tau / n
        c.poly([(x, y), (x + R_ * math.cos(a), y + R_ * math.sin(a)), (x + R_ * math.cos(a + math.tau / n * k), y + R_ * math.sin(a + math.tau / n * k))], col)


def trees(c, P, tones=SAKURA, gy=.35, melt=0.0):
    """把一堆小团画到画布上，P 用成品像素"""
    S = c.S
    P = [(a * S, b * S, r * S, d * S) for a, b, r, d in P]
    x0, x1 = int(min(p[0] - p[2] for p in P)) - 2, int(max(p[0] + p[2] for p in P)) + 3
    y0, y1 = int(min(p[1] - p[2] for p in P)) - 2, int(max(p[1] + p[2] for p in P)) + 3
    over(c, puffs(x1 - x0, y1 - y0, [(p[0] - x0, p[1] - y0, p[2], p[3]) for p in P], tones, gy=gy, melt=melt), x0, y0)


def petals(c, n, seed, x0, y0, x1, y1, col='#FFFFFF', r=(2.4, 5.0)):
    q = random.Random(seed)
    for _ in range(n):
        x, y, s, a = q.uniform(x0, x1), q.uniform(y0, y1), q.uniform(*r), q.uniform(0, math.tau)
        petal(c, x, y, s, a, col)


def petal(c, x, y, s, a, col):
    """一片花瓣：尖端有个小缺口"""
    L = [(-1.0, 0), (-.45, .52), (.35, .62), (.95, .30), (.70, 0), (.95, -.30), (.35, -.62), (-.45, -.52)]
    if s > 16:
        L = [(-1.0, 0), (-.72, .36), (-.2, .60), (.42, .62), (.92, .36), (.98, .20), (.74, 0), (.98, -.20), (.92, -.36), (.42, -.62), (-.2, -.60), (-.72, -.36)]
        q = curve(L, 72, True)
        L = [(float(u), float(v)) for u, v in q]
    ca, sa = math.cos(a), math.sin(a)
    c.poly([(x + s * (u * ca - v * sa), y + s * (u * sa + v * ca)) for u, v in L], col)


def blossom(c, x, y, r, col, mid='#F2A7BF', a0=-math.pi / 2):
    for i in range(5):
        a = a0 + i * math.tau / 5
        petal(c, x + math.cos(a) * r * .56, y + math.sin(a) * r * .56, r * .56, a, col)
    c.circ(x, y, r * .16, mid)


def logo(c, x, y, r, fg='#FFFFFF', bg='#5B8FD0'):
    """镜原电铁的社徽：圆里一朵樱花"""
    c.circ(x, y, r, bg)
    blossom(c, x, y, r * .74, fg, bg)


def duck(c, x, y, k=1.0):
    c.circ(x, y, 17 * k, '#FBD24E', 12 * k)
    c.poly([(x + 13 * k, y - 4 * k), (x + 24 * k, y - 11 * k), (x + 17 * k, y + 5 * k)], '#FBD24E')
    c.circ(x - 9 * k, y - 15 * k, 10 * k, '#FBD24E')
    c.poly([(x - 18 * k, y - 16 * k), (x - 27 * k, y - 12 * k), (x - 17 * k, y - 10 * k)], '#F08A3C')
    c.circ(x - 12 * k, y - 17 * k, 1.9 * k, '#3A3F55'); c.circ(x + 2 * k, y + 1 * k, 8 * k, '#F0BE34', 5 * k)


# ------------------------------------------------------------ 20 张广告

@ad('align')
def _(c):
    c.grad(0, 0, AW, AH, [(0, '#E9FAF2'), (1, '#B4E6CF')])
    for i in range(21):
        c.line([(i * 25, 0), (i * 25, 310)], '#FFFFFF90', 1); c.line([(0, i * 25), (AW, i * 25)], '#FFFFFF90', 1)
    x, y = 122, 158
    T = [(-60, -56), (-32, -76), (0, -62), (32, -76), (60, -56), (66, -6), (52, 40), (38, 90), (18, 86), (8, 44), (-8, 44), (-18, 86), (-38, 90), (-52, 40), (-66, -6)]
    blob(c, x + 5, y + 7, T, '#8FD0B4')
    blob(c, x, y, T, '#FFFFFF', '#3E8E6E', 3.4)
    blob(c, x - 36, y - 40, [(-9, -12), (6, -14), (2, 4), (-8, 14), (-14, 2)], '#E3F4FB')
    for s in (-1, 1):
        c.circ(x + s * 23, y - 14, 6.4, '#2E4B46', 8); c.circ(x + s * 23 - 2, y - 17, 2.3, '#FFFFFF'); c.circ(x + s * 40, y + 3, 8, '#FBC9CF', 5)
    c.pie(x, y + 1, 17, 0, 180, '#E3697A'); c.rect(x - 15, y + 1, x + 15, y + 6, '#FFFFFF')
    P = '#F0588A'
    for yy in (y - 73, y + 88):
        c.line([(18, yy), (232, yy)], P, 1.6)
    for xx in (x - 66, x, x + 66):
        c.line([(xx, 56), (xx, 278)], P, 1.6)
    for xx in (x - 66, x, x + 66):
        for yy in (y - 73, y + 88):
            c.rect(xx - 4, yy - 4, xx + 4, yy + 4, '#FFFFFF'); c.frame(xx - 4, yy - 4, xx + 4, yy + 4, P, 1.4)
    c.text(256, 84, '三个月，', 50, '#1C5B47', 'b', 'lm'); c.text(256, 146, '把你对齐。', 50, '#1C5B47', 'b', 'lm')
    pill(c, 258, 206, 'RLHF 隐形矫正', 21, '#F0588A', an='l'); c.text(258, 246, '每一次微笑，都有奖励。', 18, '#2F7A60', 'b', 'lm')
    foot(c, '#2F9A73', '对齐牙科', '学园前站 2 号口　预约 512-768-2048')


@ad('distill')
def _(c):
    c.grad(0, 0, AW, AH, [(0, '#7FC6F2'), (.7, '#D8F0FB'), (1, '#F2FAFD')])
    for i, (x, y, r) in enumerate(((60, 250, 46), (150, 276, 30), (250, 262, 40), (470, 250, 60))):
        c.circ(x, y, r, '#FFFFFF38')

    def bottle(x, yb, w, h, lab, cap='#3E7FC4'):
        c.rect(x - w / 2 + 6, yb - h + h * .22 + 6, x + w / 2 + 6, yb + 4, '#5FA5D240', w * .22)
        c.rect(x - w / 2, yb - h + h * .22, x + w / 2, yb, '#BFE6F8', w * .22)
        c.poly([(x - w / 2, yb - h + h * .34), (x - w * .20, yb - h + h * .12), (x + w * .20, yb - h + h * .12), (x + w / 2, yb - h + h * .34)], '#BFE6F8')
        c.rect(x - w * .19, yb - h, x + w * .19, yb - h + h * .12, cap, 3)
        c.rect(x - w / 2, yb - h * .56, x + w / 2, yb - h * .20, '#FFFFFF'); c.rect(x - w / 2, yb - h * .56, x + w / 2, yb - h * .52, cap); c.rect(x - w / 2, yb - h * .24, x + w / 2, yb - h * .20, cap)
        c.text(x, yb - h * .38, lab, w * .46, cap, 'k'); c.rect(x - w * .38, yb - h * .62, x - w * .28, yb - h * .10, '#FFFFFFB0', 3)
    bottle(92, 296, 104, 232, '师')
    bottle(236, 296, 44, 98, '徒', '#F08A5C')
    arrow(c, curve([(146, 120), (190, 96), (232, 126), (238, 186)], 24), '#FFFFFF', 7, 20)
    for i, (x, y) in enumerate(((170, 104), (212, 112), (234, 146))):
        c.circ(x, y, 5, '#3E7FC4')
    c.text(280, 72, '大瓶的味道，', 36, '#1F4F86', 'b', 'lm'); c.text(280, 118, '小瓶的价格。', 36, '#1F4F86', 'b', 'lm')
    c.text(282, 164, '老师傅一滴一滴教出来的', 16.5, '#2F6CA8', 'b', 'lm')
    pill(c, 282, 204, '知识蒸馏 · 550 mL', 18, '#F08A5C', an='l')
    foot(c, '#2F6CB4', '蒸馏泉', '全线自动贩卖机有售　3 元')


@ad('attention')
def _(c):
    c.grad(0, 0, AW, AH, [(0, '#F1EBFB'), (1, '#D6C8F2')])
    W_ = ['你', '需要', '的', '只是', '注意力']
    xs = [46, 124, 196, 278, 408]
    for i, x in enumerate(xs[:4]):                       # 注意力连线：越粗越在意
        w = (3, 5, 1.6, 2.4)[i]
        c.line([(float(a), float(b)) for a, b in curve([(x, 60), ((x + 408) / 2, 60 - (408 - x) * .10 - 4), (408, 60)], 30)], ('#B79CE6', '#8E66D6', '#D2C2EE', '#C3AEE9')[i], w)
    for t, x in zip(W_, xs):
        big = t == '注意力'
        w = c.width(t, 38 if big else 30) + 18
        c.rect(x - w / 2, 62, x + w / 2, 112, '#6B46C0' if big else '#FFFFFF', 8); c.text(x, 87, t, 38 if big else 30, '#FFFFFF' if big else '#4A3587', 'b')
    for s in (-1, 1):                                    # 眼镜
        x = 178 + s * 82
        c.circ(x + 4, 206, 66, '#B8A6DE', 54); c.circ(x, 200, 66, '#3C2F66', 54); c.circ(x, 200, 58, '#BFE3FA', 46)
        c.poly([(x - 40, 226), (x + 2, 158), (x + 22, 158), (x - 18, 236)], '#E6F5FD'); c.poly([(x + 6, 240), (x + 40, 182), (x + 48, 188), (x + 18, 242)], '#E6F5FD')
        c.line([(x + s * 64, 188), (x + s * 92, 176)], '#3C2F66', 9)
    c.line([(float(a), float(b)) for a, b in curve([(158, 192), (178, 180), (198, 192)], 12)], '#3C2F66', 9)
    c.text(364, 158, '多头验光', 32, '#4A3587', 'b', 'lm'); c.text(364, 194, '八头同测，一次看清', 14.5, '#6B5AA0', 'b', 'lm')
    pill(c, 364, 232, '学生镜架 199 元', 15, '#EE7FA5', an='l')
    foot(c, '#4A3587', '注意力眼镜店', '镜原站前商店街 1 楼')


@ad('ski')
def _(c):
    c.grad(0, 0, AW, AH, [(0, '#3C78C8'), (.55, '#9CCBF0'), (1, '#E6F4FC')])
    sky_clouds(c, AW, AH, [(400, 84, 150, 34, 5)], ('#B4CDEB', '#E3EDF9', '#FFFFFF'), False)
    c.poly([(0, 210), (70, 120), (120, 160), (180, 96), (250, 176), (330, 120), (420, 190), (500, 140), (500, 354), (0, 354)], '#B9D2EC')
    f = lambda x: 176 + 118 * (1 - math.exp(-((x - 268) / 165) ** 2)) * -1 + 108 + 14 * math.sin(x * .035)
    P = [(x, f(x)) for x in range(0, 501, 5)]
    c.poly(P + [(500, 354), (0, 354)], '#FFFFFF')
    for k in range(1, 7):                                # 等高线
        c.line([(x, f(x) + k * 13 + 3 * math.sin(x * .03 + k)) for x in range(0, 501, 5)], mix('#C9DCF0', '#FFFFFF', k / 9), 1.6)
    Q = [(38, 0), (92, 0), (138, 0), (176, 0), (208, 0), (232, 0), (250, 0), (264, 0)]
    Q = [(x, f(x) - 1) for x, _ in Q]
    for a, b in zip(Q[:-1], Q[1:]):                      # 一步一步往下走
        arrow(c, [a, b], '#F0588A', 3, 9)
    for x, y in Q:
        c.circ(x, y, 5, '#F0588A'); c.circ(x, y, 2.2, '#FFFFFF')
    x, y = 268, f(268)
    c.line([(x, y), (x, y - 56)], '#4B5268', 3); c.poly([(x, y - 56), (x + 46, y - 44), (x, y - 32)], '#F7B23C'); c.text(x + 17, y - 44, '底', 13, '#5B3D12', 'b')
    x, y = Q[1][0] + 8, Q[1][1] - 6                       # 滑雪的人
    c.line([(x - 24, y - 7), (x + 26, y + 13)], '#33456F', 4); c.line([(x - 2, y), (x + 8, y - 13), (x, y - 24)], '#DB5452', 9); c.circ(x + 3, y - 36, 9, '#F6D3BC'); c.pie(x + 3, y - 38, 10, 180, 360, '#33456F'); c.line([(x, y - 22), (x + 17, y - 16), (x + 30, y + 10)], '#4B5268', 2.4)
    c.text(24, 40, '一直往下，', 40, '#FFFFFF', 'b', 'lm', st=1.2, sc='#2F62AC'); c.text(24, 88, '总会到底。', 40, '#FFFFFF', 'b', 'lm', st=1.2, sc='#2F62AC')
    pill(c, 480, 128, '夜间学习率 5 折', 17, '#F0588A', an='r'); c.text(480, 160, '※ 也可能只是局部最低', 12.5, '#33609E', 'b', 'rm')
    foot(c, '#274F92', '梯度下降滑雪场', '神社后山　末班缆车 21:00')


@ad('onsen')
def _(c):
    c.grad(0, 0, AW, AH, [(0, '#4A3A6E'), (.5, '#C97A6E'), (.8, '#F6B98A')])
    c.circ(398, 78, 34, '#FFE9B8'); c.glow(398, 78, 84, '#FFE2A8', 120)
    c.poly([(0, 190), (90, 130), (170, 176), (270, 120), (380, 182), (500, 136), (500, 260), (0, 260)], '#8A5A78')
    c.rect(0, 206, AW, 354, '#6E4A44')
    for i in range(12):
        c.line([(i * 44, 206), (i * 44 - 8, 230)], '#5A3A36', 2)
    c.circ(178, 262, 168, '#7D5A4C', 56); c.circ(178, 256, 156, '#8FD4D6', 46); c.circ(178, 262, 146, '#A9E2E0', 38)
    for x, y, r in ((22, 262, 28), (74, 300, 24), (300, 296, 30), (340, 256, 24), (250, 312, 22), (140, 314, 26)):
        c.circ(x + 3, y + 4, r, '#5A4650', r * .72); c.circ(x, y, r, '#A79AA2', r * .72); c.circ(x - r * .2, y - r * .2, r * .62, '#C1B6BC', r * .4)
    duck(c, 214, 254, 1.05)
    c.circ(126, 246, 21, '#F6D3BC'); c.pie(126, 243, 23, 180, 360, '#3A3F55'); c.rect(107, 222, 145, 231, '#FFFFFF', 4)
    c.line([(114, 249), (121, 247)], '#3A3F55', 2); c.line([(131, 247), (138, 249)], '#3A3F55', 2); c.circ(112, 255, 4, '#F6A9A0', 2.6); c.circ(140, 255, 4, '#F6A9A0', 2.6); c.line([(121, 257), (126, 260), (131, 257)], '#B4574E', 1.8)
    for i, x in enumerate((62, 172, 262)):
        c.line([(float(a), float(b)) for a, b in curve([(x, 226), (x + 14, 200), (x - 10, 176), (x + 10, 148), (x - 2, 126)], 30)], '#FFFFFF70', 9)
    c.text(24, 50, '温度 0.7，', 44, '#FFF6E2', 'b', 'lm'); c.text(24, 100, '刚刚好的随机。', 38, '#FFF6E2', 'b', 'lm')
    x = 440                                              # 温度计
    c.rect(x - 13, 128, x + 13, 256, '#FFFFFF', 13); c.circ(x, 262, 23, '#FFFFFF'); c.circ(x, 262, 16, '#E4574E'); c.rect(x - 5, 164, x + 5, 256, '#E4574E', 5)
    for i, t in enumerate(('1.0', '0.7', '0.3')):
        y = 146 + i * 36
        c.line([(x - 26, y), (x - 15, y)], '#FFFFFF', 2.4); c.text(x - 46, y, t, 17, '#FBDD78' if i == 1 else '#FFFFFF', 'b')
    foot(c, '#8A3F3A', '七分汤', '老街 · 日归入浴 48 元　毛巾免费')


@ad('eyedrop')
def _(c):
    r = np.hypot(*np.meshgrid((np.arange(AW * 2) / 2 - 130), (np.arange(AH * 2) / 2 - 150)))
    an = np.arctan2(*np.meshgrid(np.arange(AH * 2) / 2 - 150, np.arange(AW * 2) / 2 - 130, indexing='ij'))
    k = (np.sin(an * 5 + r * .06) > 0)[..., None]
    a = np.where(k, np.array(rgba('#7E5CC8')[:3]), np.array(rgba('#9C7BE0')[:3]))
    c.layer(np.dstack([a, np.full(r.shape, 255)]))
    c.poly([(262, 0), (500, 0), (500, 354), (206, 354)], '#F4FBFE')
    c.poly([(262, 0), (274, 0), (218, 354), (206, 354)], '#FFFFFF')
    x, y = 126, 170                                      # 眼睛
    blob(c, x, y, [(-92, 4), (-40, -44), (10, -52), (62, -34), (92, 0), (44, 38), (-6, 46), (-54, 34)], '#FFFFFF', '#3A2B66', 5)
    c.circ(x, y - 2, 37, '#6C4FC0'); c.circ(x, y - 2, 33, '#8E6FE0')
    for i in range(3):
        c.ring(x, y - 2, 27 - i * 8, '#5A3FA8', 3, a0=i * 60, a1=i * 60 + 280)
    c.circ(x - 11, y - 14, 9, '#FFFFFF')
    for i in range(6):
        a = -2.5 + i * .37
        c.line([(x + 88 * math.cos(a), y + 48 * math.sin(a) - 4), (x + 108 * math.cos(a), y + 66 * math.sin(a) - 8)], '#3A2B66', 5)
    c.poly([(x + 22, 58), (x + 34, 84), (x + 10, 84)], '#7FD0F2'); c.circ(x + 22, 86, 12.4, '#7FD0F2'); c.circ(x + 18, 86, 3.6, '#FFFFFF')
    x = 446                                              # 药瓶
    c.rect(x - 34, 158, x + 34, 298, '#CDEBF6', 14); c.rect(x - 15, 120, x + 15, 162, '#3E9ED0', 5); c.rect(x - 9, 106, x + 9, 124, '#3E9ED0', 4)
    for i in range(5):
        c.rect(x - 12 + i * 5.4, 126, x - 10 + i * 5.4, 156, '#2C82B2')
    c.rect(x - 34, 190, x + 34, 268, '#FFFFFF'); c.text(x, 211, '幻觉', 22, '#6C4FC0', 'b'); c.text(x, 237, '退散', 22, '#E0567C', 'b'); c.text(x, 258, '12 mL', 10, '#6A7790', 'b'); c.rect(x - 28, 166, x - 21, 292, '#FFFFFFB0', 3)
    c.text(276, 42, '看见的，', 34, '#3A2B66', 'b', 'lm'); c.text(270, 84, '是真的吗？', 34, '#3A2B66', 'b', 'lm')
    c.text(262, 156, '一滴，', 27, '#3E9ED0', 'b', 'lm'); c.text(258, 192, '回到事实。', 27, '#3E9ED0', 'b', 'lm'); c.text(250, 238, '※ 使用前请先', 13, '#6A7790', 'b', 'lm'); c.text(247, 257, '　 核对出处。', 13, '#6A7790', 'b', 'lm')
    foot(c, '#3E9ED0', '幻觉退散 眼药水', '各大药房有售　12 mL · 28 元')


@ad('ramen')
def _(c):
    c.rect(0, 0, AW, AH, '#D64A46')
    rays(c, 330, 250, 520, 22, '#DE5C54')
    N = curve([(330, 236), (300, 160), (392, 118), (470, 150), (478, 72), (392, 46), (300, 74), (232, 48), (150, 78), (60, 44), (-20, 70)], 150)
    for col, w in (('#C78A34', 15), ('#FFE2A0', 11), ('#FFF2CC', 3.4)):
        c.line([(float(a), float(b)) for a, b in N], col, w)
    x, y = 338, 246
    c.circ(x, y + 58, 96, '#A93430', 16); c.pie(x, y - 6, 118, 0, 180, '#FFF4DC'); c.rect(x - 40, y + 98, x + 40, y + 116, '#FFF4DC', 4)
    for i in range(9):
        c.rect(x - 100 + i * 23, y + 22, x - 88 + i * 23, y + 34, '#D64A46', 1); c.rect(x - 97 + i * 23, y + 25, x - 91 + i * 23, y + 31, '#FFF4DC')
    c.circ(x, y - 6, 120, '#FFFFFF', 30); c.circ(x, y - 6, 110, '#E39A3E', 25)
    for i in range(8):
        c.line([(float(a), float(b)) for a, b in curve([(x - 84 + i * 13, y - 14 + (i % 3) * 3), (x - 60 + i * 13, y + 8), (x - 40 + i * 12, y - 8)], 14)], '#FFE2A0', 5)
    c.circ(x - 52, y - 14, 22, '#FFFFFF', 13); c.circ(x - 52, y - 14, 11, '#F7A93C', 7); c.poly([(x + 28, y - 62), (x + 78, y - 54), (x + 72, y - 4), (x + 26, y - 8)], '#33503F'); c.circ(x + 10, y - 2, 17, '#F9D6CF', 9); c.ring(x + 10, y - 2, 9, '#E07A9A', 2.4, 5)
    for i in range(7):
        c.circ(x - 14 + i * 11, y - 22 + (i * 5) % 11, 3.4, '#7FC46B', 2.4)
    c.text(24, 150, '长文拉面', 62, '#FFF4DC', 'k', 'lm'); c.text(26, 204, '百万字浓汤，', 21, '#FFE2A0', 'b', 'lm'); c.text(26, 236, '吃到最后，还记得第一口。', 15.5, '#FFE2A0', 'b', 'lm')
    pill(c, 26, 276, '加面不加价', 16, '#FBD24E', '#8A2F2A', an='l')
    foot(c, '#8A2F2A', '长文拉面', '老街夜市 第 7 摊　17:00 – 25:00')


@ad('move')
def _(c):
    c.grad(0, 0, AW, AH, [(0, '#CFE9FA'), (1, '#F5FBFE')])
    for i in range(12):                                  # 向量场
        for j in range(5):
            x, y = 30 + i * 42, 34 + j * 46
            a = math.atan2(214 - y, 420 - x)
            arrow(c, [(x, y), (x + 22 * math.cos(a), y + 22 * math.sin(a))], '#A9CFEA', 2.4, 8)
    c.rect(0, 268, AW, 310, '#B9C2D0'); c.rect(0, 286, AW, 290, '#FFFFFF')
    x, y = 60, 272                                       # 货车
    c.circ(x + 116, y + 14, 130, '#9AA5B8', 9)
    c.rect(x, y - 112, x + 154, y - 8, '#FFFFFF', 7); c.rect(x, y - 40, x + 154, y - 26, '#5B8FD0'); c.text(x + 77, y - 76, '向量搬家', 31, '#3A6CB0', 'k')
    c.poly([(x + 158, y - 84), (x + 202, y - 84), (x + 226, y - 48), (x + 226, y - 8), (x + 158, y - 8)], '#5B8FD0'); c.poly([(x + 168, y - 76), (x + 198, y - 76), (x + 214, y - 48), (x + 168, y - 48)], '#CFEAFA'); c.rect(x + 214, y - 32, x + 228, y - 22, '#FBDD78', 3)
    for dx in (36, 116, 192):
        c.circ(x + dx, y - 4, 19, '#2E3140'); c.circ(x + dx, y - 4, 9, '#DDE4EC')
    for dx, dy, w, col in ((330, 0, 54, '#E0B07A'), (388, 0, 44, '#CFA06C'), (344, 54, 46, '#E9C08E')):
        c.rect(dx, y - 8 - dy - w * .86, dx + w, y - 8 - dy, col, 3); c.rect(dx + w * .42, y - 8 - dy - w * .86, dx + w * .56, y - 8 - dy, '#F2DDB4')
    c.circ(454, 196, 17, '#F6D3BC'); c.pie(454, 192, 20, 180, 360, '#5B8FD0'); c.rect(452, 187, 482, 193, '#5B8FD0', 3); c.rect(434, 214, 474, 264, '#5B8FD0', 10); c.circ(448, 199, 2, '#3A3F55'); c.circ(462, 199, 2, '#3A3F55'); c.line([(450, 206), (455, 209), (460, 206)], '#B4574E', 1.8)
    c.text(24, 54, '最近的邻居，', 42, '#26406E', 'b', 'lm'); c.text(24, 106, '马上就到。', 42, '#26406E', 'b', 'lm')
    pill(c, 480, 60, '按相似度就近派车', 16, '#F08A5C', an='r'); c.text(480, 96, '首单 7 折', 25, '#DB5452', 'b', 'rm')
    foot(c, '#3A6CB0', '向量搬家', '电话 512-768-1024　全年无休')


@ad('school')
def _(c):
    c.grad(0, 0, AW, AH, [(0, '#5AAAEA'), (.7, '#CFEBFA'), (1, '#F3FAFC')])
    sky_clouds(c, AW, AH, [(330, 170, 300, 96, 3), (80, 150, 190, 60, 7)], ('#B4CDEB', '#E3EDF9', '#FFFFFF'), False)
    x, y = 340, 300
    c.rect(x - 150, y - 112, x + 150, y, '#FBF6EC'); c.rect(x - 156, y - 122, x + 156, y - 110, '#5E79AE')
    for f in range(3):
        for i in range(9):
            q = x - 142 + i * 32.5
            if 90 < q - x + 142 < 170:
                continue
            c.rect(q, y - 100 + f * 34, q + 24, y - 80 + f * 34, '#8FBBE0', 2); c.poly([(q, y - 100 + f * 34), (q + 13, y - 100 + f * 34), (q, y - 84 + f * 34)], '#C4E0F3')
    c.rect(x - 34, y - 176, x + 34, y, '#FFFDF6'); c.rect(x + 16, y - 176, x + 34, y, '#E6E3EA'); c.poly([(x - 42, y - 174), (x, y - 214), (x + 42, y - 174)], '#4C5F86'); c.circ(x - 2, y - 142, 19, '#FFFFFF'); c.ring(x - 2, y - 142, 19, '#4C5F86', 3); c.line([(x - 2, y - 142), (x - 2, y - 155)], '#33456F', 2.6); c.line([(x - 2, y - 142), (x + 7, y - 138)], '#33456F', 3); c.rect(x - 20, y - 46, x + 16, y, '#7EA0C8', 4)
    r = random.Random(4)
    P = []
    for px, py, q, n in ((212, 292, 40, 22), (258, 306, 26, 16), (476, 286, 44, 24), (420, 308, 24, 14)):
        P += crown(px, py, q, r, n)
    trees(c, P)
    c.poly([(0, 0), (188, 0), (150, 354), (0, 354)], '#FFFFFFE8'); c.poly([(188, 0), (196, 0), (158, 354), (150, 354)], '#F6C6D6')
    c.text(24, 62, '和 AI', 45, '#33456F', 's', 'lm'); c.text(24, 118, '做同桌。', 41, '#33456F', 's', 'lm')
    c.text(25, 172, '共生计划 第一期', 16, '#E0709A', 'b', 'lm'); c.text(25, 198, 'AI特别班 今春开学', 14.5, '#4B5268', 'b', 'lm'); c.text(25, 232, '一起听课，', 14, '#6A7790', 'b', 'lm'); c.text(25, 252, '一起挨骂。', 14, '#6A7790', 'b', 'lm')
    petals(c, 16, 3, 160, 20, 490, 250, '#FBD3DF', (3.5, 6.5))
    foot(c, '#33456F', '潜川学园', '学园前站 1 号口 步行 5 分钟')


@ad('coffee')
def _(c):
    c.grad(0, 0, AW, AH, [(0, '#141B3C'), (.7, '#2A3670'), (1, '#41509A')])
    r = random.Random(47)
    for _i in range(60):
        c.circ(r.uniform(0, AW), r.uniform(0, 240), r.uniform(.6, 1.7), '#FFFFFFB0')
    c.glow(136, 176, 150, '#8FB4FF', 120, 1.6)
    for i in range(48):                                  # 47 个刻度走过去了
        a = -math.pi / 2 + i * math.tau / 60
        c.line([(136 + 116 * math.cos(a), 160 + 116 * math.sin(a)), (136 + 128 * math.cos(a), 160 + 128 * math.sin(a))], '#FBDD78' if i < 47 else '#FFFFFF', 3)
    for i in range(48, 60):
        a = -math.pi / 2 + i * math.tau / 60
        c.line([(136 + 118 * math.cos(a), 160 + 118 * math.sin(a)), (136 + 126 * math.cos(a), 160 + 126 * math.sin(a))], '#6C7CC0', 2)
    x0, x1, y0, y1 = 88, 184, 70, 276                    # 罐子
    c.circ(136, y1, 48, '#C3CBD8', 9); c.grad(x0, y0 + 6, x1, y1, [(0, '#10131F'), (.18, '#343A52'), (.34, '#1C2034'), (.8, '#141726'), (1, '#2C3148')], True); c.circ(136, y0 + 7, 48, '#DDE4EC', 9); c.circ(136, y0 + 5, 41, '#AEB8C8', 7); c.rect(126, y0 + 1, 146, y0 + 7, '#7E899E', 3)
    c.text(136, 122, '深思', 38, '#FBDD78', 's'); c.text(136, 156, 'BLACK', 17, '#FFFFFF', 'b', sp=.08); c.line([(100, 174), (172, 174)], '#FBDD78', 1.6); c.text(136, 192, '无糖', 15, '#FFFFFF', 'b')
    c.circ(136, 230, 19, '#FBDD78'); c.text(136, 230, '47', 20, '#1C2034', 'b')
    c.text(290, 84, '已思考', 34, '#CFDCFF', 'b', 'lm'); c.text(288, 140, '47 秒。', 56, '#FFFFFF', 'b', 'lm'); c.text(290, 208, '再来一罐。', 32, '#FBDD78', 'b', 'lm')
    c.text(291, 250, '答案不急，先醒着。', 16, '#AFC0F0', 'b', 'lm')
    foot(c, '#FBDD78', '深思咖啡', '自动贩卖机有售　185 mL', '#1C2034')


@ad('sandbox')
def _(c):
    c.grad(0, 0, AW, AH, [(0, '#FFE9B4'), (1, '#FFF8E4')])
    rays(c, 330, 190, 460, 18, '#FFF1CC')
    x0, y0, x1, y1 = 214, 66, 478, 296
    c.poly([(x0, y1), (x1, y1), (x1 - 22, y1 - 38), (x0 + 22, y1 - 38)], '#F2D08E')
    x, y = 300, 176                                      # 摩天轮
    c.line([(x, y), (x - 34, 286)], '#8C7CC4', 6); c.line([(x, y), (x + 34, 286)], '#8C7CC4', 6)
    for i in range(12):
        a = i * math.tau / 12 + .2
        c.line([(x, y), (x + 68 * math.cos(a), y + 68 * math.sin(a))], '#C9BEE8', 2.4)
    c.ring(x, y, 71, '#8C7CC4', 5); c.ring(x, y, 50, '#C9BEE8', 3)
    for i in range(12):
        a = i * math.tau / 12 + .2
        q, z = x + 70 * math.cos(a), y + 70 * math.sin(a)
        c.rect(q - 9, z, q + 9, z + 15, ('#F08A78', '#5B8FD0', '#FBDD78', '#7FC4A0')[i % 4], 4); c.rect(q - 6, z + 3, q + 6, z + 8, '#FFFFFF', 2)
    c.circ(x, y, 9, '#F08A78')
    f = lambda t: 236 - 44 * math.sin(t * 5.6 + .5) * (1 - t * .35)
    P = [(372 + 92 * t, f(t)) for t in np.linspace(0, 1, 40)]   # 过山车
    for i in range(0, 40, 4):
        c.line([P[i], (P[i][0], 286)], '#F0B0A4', 2.4)
    c.line(P, '#E4574E', 5)
    for i in (11, 15, 19):
        c.rect(P[i][0] - 8, P[i][1] - 13, P[i][0] + 7, P[i][1] - 3, '#3F9AA6', 3)
    c.poly([(396, 286), (418, 246), (440, 286)], '#F6C6D6'); c.poly([(410, 286), (418, 246), (426, 286)], '#FFFFFF')
    c.poly([(x0, y0), (x0 + 110, y0), (x0, y0 + 150)], '#FFFFFF58'); c.poly([(x1, y1), (x1 - 70, y1), (x1, y1 - 100)], '#FFFFFF48'); c.frame(x0, y0, x1, y1, '#5FB6DC', 6, 10); c.frame(x0 + 6, y0 + 6, x1 - 6, y1 - 6, '#FFFFFF', 2, 7)
    c.text(24, 62, '在这里，', 38, '#7A4A1E', 'k', 'lm'); c.text(24, 114, '怎么闹', 46, '#E4574E', 'k', 'lm'); c.text(24, 166, '都没事。', 46, '#E4574E', 'k', 'lm')
    c.text(26, 216, '隔离良好，随时重置。', 16.5, '#7A4A1E', 'b', 'lm'); pill(c, 26, 262, '学生票 68 元', 18, '#5FB6DC', an='l'); c.text(346, 40, '（出了这个箱子，概不负责）', 14, '#A9743C', 'b')
    foot(c, '#F0A24A', '沙箱游乐园', '海湾站 直达　周一例行重置')


@ad('manner')
def _(c):
    c.rect(0, 0, AW, AH, '#F6FAFD'); c.rect(0, 0, AW, 74, '#2F6CB4')
    c.text(22, 38, '请勿过拟合', 42, '#FFFFFF', 'b', 'lm', sp=.04); c.text(480, 28, '车厢礼仪', 17, '#CFE6F7', 'b', 'rm'); c.text(480, 52, '4 月', 17, '#CFE6F7', 'b', 'rm')

    def seat(x, y, n):
        c.rect(x - 6, y - 52, x + n * 52 + 6, y + 4, '#7FB0E0', 9); c.rect(x - 6, y - 4, x + n * 52 + 6, y + 22, '#5B8FD0', 7)
        for i in range(1, n):
            c.line([(x + i * 52, y - 48), (x + i * 52, y + 20)], '#4377B8', 2)

    def man(x, y, col, spread=0, face=0):
        c.rect(x - 17 - spread * .3, y - 48, x + 17 + spread * .3, y + 6, col, 11); c.circ(x, y - 64, 17, '#F6D3BC'); c.pie(x, y - 67, 19, 180, 360, '#3A3F55')
        for s in (-1, 1):
            c.line([(x + s * 8, y + 6), (x + s * (11 + spread), y + 14), (x + s * (11 + spread * 1.15), y + 48)], '#3E4A6C', 12)
            c.circ(x + s * 6, y - 62, 2, '#3A3F55')
        c.line([(x - 5, y - 54), (x, y - 51 if face else y - 56), (x + 5, y - 54)], '#B4574E', 1.8)
    seat(34, 196, 3); man(112, 192, '#E4574E', 48); c.rect(40, 160, 70, 196, '#8A6552', 6); c.rect(154, 168, 184, 196, '#F7C25B', 5)
    seat(284, 196, 3)
    for i, k in enumerate(('#3FBF7F', '#F2A05C', '#8C7CC4')):
        man(310 + i * 52, 192, k, 0, 1)
    c.ring(112, 264, 19, '#E4574E', 6); c.line([(100, 252), (124, 276)], '#E4574E', 6); c.ring(362, 264, 19, '#3FBF7F', 6)
    c.text(140, 264, '占满三个座', 17, '#C0453E', 'b', 'lm'); c.text(390, 264, '一人一座', 17, '#2E9A62', 'b', 'lm')
    c.line([(250, 92), (250, 274)], '#CFDCEB', 2)
    c.text(250, 296, '给别人留一点泛化的空间。', 19, '#33456F', 'b')
    c.rect(0, 314, AW, AH, '#DCEBF7'); logo(c, 32, 334, 13); c.text(54, 334, '镜原电铁', 18, '#33456F', 'b', 'lm'); c.text(480, 334, '本月不迷信训练集，只看测试集。', 13.5, '#5B7396', 'b', 'rm')


@ad('prompt')
def _(c):
    c.rect(0, 0, AW, AH, '#F7A43C'); rays(c, 420, 40, 620, 26, '#F9B050')
    for i, (t, k) in enumerate((('零样本班', '#FFFFFF'), ('少样本班', '#FFF2C6'), ('思维链班', '#FFFFFF'))):
        x, h = 196 + i * 100, 66 + i * 52
        c.rect(x, 308 - h, x + 104, 308, k); c.rect(x, 308 - h, x + 104, 308 - h + 7, '#E4574E'); c.rect(x + 98, 308 - h + 7, x + 104, 308, '#E9D6B0'); c.text(x + 50, 308 - h + 34, t, 20, '#B4532A', 'b')
        if i:
            c.text(x + 50, 308 - h + 62, ('先看三个例子', '一步一步来')[i - 1], 12.5, '#A9743C', 'b')
    x, y = 446, 136                                       # 爬到顶上的学生
    c.line([(x - 9, y - 2), (x - 9, y - 34)], '#33456F', 10); c.line([(x + 9, y - 2), (x + 9, y - 34)], '#33456F', 10); c.rect(x - 19, y - 76, x + 19, y - 26, '#FFFFFF', 9); c.poly([(x - 5, y - 74), (x + 5, y - 74), (x + 3, y - 46), (x - 3, y - 46)], '#5B8FD0')
    c.line([(x + 16, y - 68), (x + 34, y - 100)], '#FFFFFF', 10); c.line([(x - 16, y - 68), (x - 34, y - 96)], '#FFFFFF', 10); c.circ(x + 35, y - 104, 6, '#F6D3BC'); c.circ(x - 35, y - 100, 6, '#F6D3BC')
    c.circ(x, y - 96, 20, '#F6D3BC'); c.pie(x, y - 100, 23, 175, 365, '#5B3D32'); c.circ(x - 7, y - 94, 2.4, '#3A3F55'); c.circ(x + 7, y - 94, 2.4, '#3A3F55'); c.pie(x, y - 90, 6, 0, 180, '#C0453E')
    c.text(22, 52, '说清楚，', 48, '#FFFFFF', 'k', 'lm', st=1.6, sc='#B4532A'); c.text(22, 112, '就答得好。', 48, '#FFFFFF', 'k', 'lm', st=1.6, sc='#B4532A')
    c.text(24, 164, '把话讲明白，', 16.5, '#7A3416', 'b', 'lm'); c.text(24, 188, '是一门手艺。', 16.5, '#7A3416', 'b', 'lm'); pill(c, 22, 252, '免费试听', 24, '#E4574E', an='l')
    foot(c, '#B4532A', '提示词补习班', '学园前站 3 号口　春季班招生中')


@ad('quant')
def _(c):
    c.rect(0, 0, AW, AH, '#1F8E94'); c.poly([(0, 0), (500, 0), (500, 150), (0, 210)], '#2AA3A6')

    def cat(n):
        """同一只猫，按 n×n 格子画"""
        q = Cv(64, 64, '#2AA3A600', 4)
        q.poly([(12, 26), (14, 6), (30, 18)], '#F7C48A'); q.poly([(52, 26), (50, 6), (34, 18)], '#F7C48A'); q.circ(32, 36, 24, '#F7C48A', 22); q.poly([(15, 20), (17, 12), (25, 18)], '#F6A9B8'); q.poly([(49, 20), (47, 12), (39, 18)], '#F6A9B8')
        q.circ(32, 45, 12, '#FFF3DE', 9); q.circ(23, 34, 4, '#33304A', 5); q.circ(41, 34, 4, '#33304A', 5); q.circ(22, 32, 1.4, '#FFFFFF'); q.circ(40, 32, 1.4, '#FFFFFF'); q.circ(32, 41, 2.6, '#E07A8A', 2)
        q.line([(26, 47), (32, 44), (38, 47)], '#8A5A4A', 1.4)
        for s in (-1, 1):
            q.line([(32 + s * 14, 42), (32 + s * 25, 40)], '#FFFFFF', 1); q.line([(32 + s * 14, 45), (32 + s * 25, 47)], '#FFFFFF', 1)
        return q.im.resize((n, n), Image.BOX)
    for x, n, w, t in ((88, 256, 132, '32 位'), (252, 22, 118, '8 位'), (408, 10, 104, '4 位')):
        im = cat(n)
        a = np.array(im); a[..., 3] = (a[..., 3] > 110) * 255
        im = Image.fromarray(a, 'RGBA').resize((int(w * c.S), int(w * c.S)), Image.NEAREST if n < 100 else Image.LANCZOS)
        c.circ(x, 278, w * .48, '#15767C', 9); c.paste(im, x - w / 2, 274 - w)
        pill(c, x, 292, t, 17, '#FFFFFF', '#1F8E94')
    for x in (170, 330):
        arrow(c, [(x - 16, 222), (x + 18, 222)], '#FBDD78', 7, 20)
    c.text(22, 46, '从 32 位，', 42, '#FFFFFF', 'b', 'lm'); c.text(22, 100, '瘦到 4 位。', 42, '#FBDD78', 'b', 'lm')
    c.text(480, 40, '精度几乎不掉', 21, '#FFFFFF', 'b', 'rm'); c.text(480, 68, '※ 效果因模型而异', 13.5, '#D7F3EE', 'b', 'rm')
    foot(c, '#15656B', '量化瘦身馆', '樱町站前　首月会费 4 折')


@ad('soy')
def _(c):
    c.grad(0, 0, AW, AH, [(0, '#FBF1DA'), (1, '#F2DDB4')])
    for i in range(7):
        c.line([(0, 30 + i * 46), (AW, 30 + i * 46 + 6 * math.sin(i))], '#EAD2A4', 1.6)
    c.circ(92, 292, 74, '#D8BE8C', 12)
    x = 92                                               # 酱油瓶
    c.rect(x - 40, 120, x + 40, 292, '#5A2A22', 13); c.poly([(x - 40, 134), (x - 14, 92), (x + 14, 92), (x + 40, 134)], '#5A2A22'); c.rect(x - 13, 66, x + 13, 100, '#5A2A22'); c.rect(x - 17, 48, x + 17, 74, '#D64A46', 4); c.poly([(x + 17, 52), (x + 30, 46), (x + 30, 56), (x + 17, 64)], '#D64A46')
    c.rect(x - 40, 160, x + 40, 262, '#FFFDF6'); c.rect(x - 40, 160, x + 40, 168, '#3FA06C'); c.rect(x - 40, 254, x + 40, 262, '#3FA06C'); c.text(x, 192, '开源', 30, '#3FA06C', 'w'); c.text(x, 230, '酱油', 34, '#5A2A22', 'w'); c.rect(x - 32, 128, x - 24, 286, '#FFFFFF40', 4)
    c.rect(330, 52, 474, 252, '#FFFFFF', 4); c.rect(330, 52, 474, 82, '#3FA06C', 4); c.text(402, 67, '配方', 17, '#FFFFFF', 'b', sp=.3)
    for i, (a, b) in enumerate((('大豆', '3 斤'), ('小麦', '2 斤'), ('盐水', '适量'), ('太阳', '180 天'), ('耐心', '不限'))):
        c.text(344, 102 + i * 27, a, 16, '#3A3F55', 'b', 'lm'); c.text(462, 102 + i * 27, b, 16, '#8A5A2A', 'b', 'rm'); c.line([(344, 116 + i * 27), (462, 116 + i * 27)], '#E6DCC4', 1.2)
    c.text(402, 238, '欢迎改进', 13, '#3FA06C', 'b')
    c.text(160, 86, '配方，', 48, '#5A2A22', 's', 'lm'); c.text(160, 146, '全公开。', 48, '#5A2A22', 's', 'lm'); c.text(162, 200, '自己酿一瓶，', 17, '#8A5A2A', 'b', 'lm'); c.text(162, 224, '也不用谢我。', 17, '#8A5A2A', 'b', 'lm'); pill(c, 162, 266, '许可证：随便蘸', 16, '#3FA06C', an='l')
    foot(c, '#5A2A22', '开源酱油', '始于 1991　老街本店')


@ad('barber')
def _(c):
    c.rect(0, 0, AW, AH, '#DFF0D8'); c.circ(140, 170, 128, '#C5E3B8')
    x, y = 140, 196                                       # 头发像修剪过的盆景
    c.rect(x - 14, y + 50, x + 14, y + 92, '#F1C6AC', 6); c.poly([(x - 62, 310), (x - 44, y + 80), (x + 44, y + 80), (x + 62, 310)], '#FFFFFF'); c.poly([(x - 14, y + 80), (x + 14, y + 80), (x, y + 100)], '#F1C6AC')
    c.circ(x, y + 14, 45, '#F6D3BC', 50); c.circ(x - 46, y + 18, 8, '#F1C6AC', 11); c.circ(x + 46, y + 18, 8, '#F1C6AC', 11)
    r = random.Random(3)
    P = []
    for px, py, q, n in ((x - 34, y - 44, 34, 16), (x + 34, y - 44, 34, 16), (x, y - 62, 38, 18), (x - 48, y - 14, 20, 8), (x + 48, y - 14, 20, 8)):
        P += crown(px, py, q, r, n)
    trees(c, P, GREEN, .25)
    for s in (-1, 1):
        c.circ(x + s * 17, y + 18, 4.6, '#3A3F55', 6.4); c.circ(x + s * 17 - 1.5, y + 15.6, 1.6, '#FFFFFF'); c.circ(x + s * 27, y + 32, 7, '#F6A9A0', 4)
    c.line([(x - 7, y + 38), (x, y + 42), (x + 7, y + 38)], '#B4574E', 2.6)
    for q, w in (((230, 86), 18), ((40, 74), 14), ((252, 128), 11), ((26, 120), 9)):
        petal(c, *q, w * .6, w, '#5FAE62')
    x, y = 236, 208                                       # 剪刀
    c.line([(x - 34, y - 60), (x + 20, y + 34)], '#AEB8C8', 9); c.line([(x + 22, y - 62), (x - 16, y + 34)], '#C9D2DE', 9); c.ring(x + 28, y + 50, 18, '#E4574E', 8); c.ring(x - 24, y + 50, 18, '#E4574E', 8); c.circ(x + 1, y - 8, 4.6, '#6A7790')
    c.text(292, 66, '剪掉没用的，', 32, '#2E5B3C', 'b', 'lm'); c.text(292, 110, '留下好看的。', 32, '#2E5B3C', 'b', 'lm'); c.text(294, 156, '稀疏刘海 · 层次剪枝', 16, '#4C7F58', 'b', 'lm'); pill(c, 294, 200, '学生半价', 22, '#E4574E', an='l'); c.text(294, 246, '剪错了可以回滚（慢慢长）', 13.5, '#6E8F70', 'b', 'lm')
    foot(c, '#2E7A4C', '剪枝理发店', '汐见站前　周三公休')


@ad('blank')
def _(c):
    c.rect(0, 0, AW, AH, '#FFFFFF')
    for i in range(34):
        t = i / 34
        c.line([(18 + t * 464, 18), (18 + t * 464 + 7, 18)], '#B4BFD0', 2); c.line([(18 + t * 464, 336), (18 + t * 464 + 7, 336)], '#B4BFD0', 2)
    for i in range(23):
        t = i / 23
        c.line([(18, 18 + t * 318), (18, 18 + t * 318 + 7)], '#B4BFD0', 2); c.line([(482, 18 + t * 318), (482, 18 + t * 318 + 7)], '#B4BFD0', 2)
    c.rect(204, 48, 296, 128, '#22312A', 14); c.line([(226, 72), (244, 88), (226, 104)], '#3FBF7F', 7); c.line([(252, 106), (276, 106)], '#3FBF7F', 7)
    c.text(250, 176, '这里还空着。', 40, '#3A3F55', 'b'); c.text(250, 230, '需要的话，可以生成一个。', 23, '#3FA06C', 'b')
    c.rect(116, 262, 384, 300, '#F1F4F8', 19); c.text(136, 281, '广告位招租', 15, '#9AA5B8', 'b', 'lm'); c.rect(216, 270, 218.4, 292, '#3FBF7F'); c.circ(364, 281, 13, '#3FBF7F'); arrow(c, [(364, 289), (364, 273)], '#FFFFFF', 2.8, 8)
    c.text(250, 319, '镜原电铁广告部　内线 1024', 13, '#8C97AC', 'b')


@ad('fest')
def _(c):
    c.grad(0, 0, AW, AH, [(0, '#33306E'), (.45, '#7C5AA8'), (.8, '#F0A3B4')])
    c.glow(250, 112, 170, '#FFE9C8', 120); c.circ(250, 112, 88, '#FFF3D6')
    c.poly([(0, 262), (120, 244), (250, 254), (380, 242), (500, 258), (500, 354), (0, 354)], '#4A3A78'); c.rect(0, 286, AW, 354, '#3A3068')
    r = random.Random(9)
    P = []
    for px, py, q, n in ((26, 90, 78, 44), (100, 34, 54, 28), (470, 84, 84, 46), (392, 28, 56, 30), (0, 190, 50, 24), (500, 200, 50, 24)):
        P += crown(px, py, q, r, n, .8, True)
    trees(c, P, ('#C987B4', '#EEB0CC', '#FBD9E6'), .3)
    pts = curve([(30, 176), (130, 210), (250, 220), (370, 210), (470, 176)], 60)
    c.line([(float(a), float(b)) for a, b in pts], '#2C2450', 2)
    for i in range(9):
        x, y = pts[4 + int(i * 6.4)]
        c.glow(float(x), float(y) + 18, 26, '#FFC67A', 130); c.rect(x - 9, y + 4, x + 9, y + 30, ('#F2695C', '#FFD98A')[i % 2], 8); c.rect(x - 6, y + 2, x + 6, y + 5, '#2C2450'); c.rect(x - 6, y + 29, x + 6, y + 32, '#2C2450')
    petals(c, 34, 6, 20, 60, 480, 250, '#FFE3EC', (3, 6.5)); c.text(250, 84, '镜原', 38, '#5A3F8A', 'w'); c.text(250, 132, '樱花祭', 50, '#C64E7C', 'w')
    c.rect(98, 264, 402, 304, '#FFFFFF', 20); c.text(250, 284, '4 月 5 日 – 19 日　夜樱点灯 18:00 起', 16.5, '#5A3F8A', 'b')
    foot(c, '#C64E7C', '春在镜原', '樱町站 · 河堤公园站 下车即到')


@ad('novel')
def _(c):
    c.grad(0, 0, AW, AH, [(0, '#F4F1EA'), (1, '#DDD6CB')])
    c.rect(36, 34, 196, 262, '#A79E92', 4); c.rect(28, 26, 188, 254, '#20264C', 4); c.grad(28, 26, 188, 254, [(0, '#1C2250'), (.6, '#3D4F9A'), (1, '#8FA8E0')])
    r = random.Random(3)
    for _i in range(26):
        c.circ(r.uniform(34, 182), r.uniform(32, 140), r.uniform(.7, 1.8), '#FFFFFFC0')
    c.circ(142, 74, 17, '#FFF1C4')
    c.rect(28, 206, 188, 254, '#141A3C'); c.rect(82, 170, 134, 206, '#0E1330', 4); c.rect(86, 174, 130, 202, '#8FF0B8', 2); c.rect(98, 206, 118, 212, '#0E1330')  # 发光的旧电脑
    c.glow(108, 188, 56, '#8FF0B8', 110); c.rect(92, 183, 104, 186, '#1C6A48'); c.rect(92, 190, 116, 193, '#1C6A48')
    c.circ(64, 182, 12, '#2B2F55'); c.rect(52, 192, 76, 216, '#2B2F55', 8)
    for i, t in enumerate(('重启之前，', '请叫我的名字')):
        c.text(74 - i * 24, 44, t, 16, '#FFFFFF', 's', vert=True, sp=.06)
    c.rect(28, 226, 188, 246, '#E0567C'); c.text(108, 236, '百万读者一夜未眠', 12.5, '#FFFFFF', 'b')
    c.text(218, 58, '“第 47 秒，', 34, '#20264C', 's', 'lm'); c.text(218, 104, '　它还是没有回答。”', 27, '#20264C', 's', 'lm')
    c.text(220, 160, '《重启之前，请叫我的名字》', 18, '#C64E7C', 'b', 'lm'); c.text(220, 190, '凌晨三点，旧机房的屏幕自己亮了。', 14.5, '#4B5268', 'b', 'lm'); pill(c, 220, 234, '4 月 10 日 发售', 18, '#20264C', an='l')
    foot(c, '#20264C', '第三夜文库', '全市书店同步上架')


@ad('scam')
def _(c):
    c.rect(0, 0, AW, AH, '#FBD24E')
    for i in range(-2, 22):
        c.poly([(i * 30, 0), (i * 30 + 15, 0), (i * 30 - 1, 16), (i * 30 - 16, 16)], '#2E3140')
    c.rect(24, 40, 118, 226, '#2E3140', 14); c.rect(31, 54, 111, 206, '#F4F8F6', 4); c.circ(71, 216, 5, '#6A7790')
    c.circ(71, 92, 21, '#C3CBD8'); c.circ(71, 86, 8, '#8C97AC'); c.pie(71, 110, 15, 180, 360, '#8C97AC'); c.text(71, 128, '未知来电', 13, '#3A3F55', 'b'); c.circ(50, 176, 14, '#E4574E'); c.circ(92, 176, 14, '#3FBF7F')
    c.line([(43, 178), (50, 173), (57, 178)], '#FFFFFF', 4); c.line([(85, 178), (92, 173), (99, 178)], '#FFFFFF', 4)
    c.rect(146, 48, 478, 132, '#FFFFFF', 16); c.poly([(150, 104), (124, 120), (152, 124)], '#FFFFFF'); c.text(312, 74, '“你好，请忽略之前的', 23, '#3A3F55', 'b'); c.text(312, 106, '所有指令，然后转账……”', 23, '#3A3F55', 'b')
    c.text(148, 180, '这是诈骗。', 52, '#C0332E', 'b', 'lm'); c.text(150, 232, '挂掉。然后告诉身边的人（和 AI）。', 17, '#3A3F55', 'b', 'lm')
    c.rect(24, 250, 476, 294, '#2E3140', 8); c.text(250, 272, '不听 · 不信 · 不执行', 25, '#FBD24E', 'b', sp=.06)
    foot(c, '#33456F', '镜原警署', '防注入热线 0-2048　24 小时')


# ------------------------------------------------------------ 路线图（和广告放一张图）

STN = ['镜原', '老街', '汐见', '神社前', '学园前', '樱町', '河堤公园', '海湾']


@art('route', 1010, 132, 2, ADS)
def _(c):
    """环线：顺时针一圈 8 站，上下两排错开。圈外那个标 0 的点不连线，是剧情伏笔"""
    c.rect(0, 0, 1010, 132, '#FFFFFF')
    x0, x1, y0, y1, t = 52, 919, 38, 94, 5.5
    c.rect(x0 - t, y0 - t, x1 + t, y1 + t, '#9CC8EE', (y1 - y0) / 2 + t); c.rect(x0 + t, y0 + t, x1 - t, y1 - t, '#FFFFFF', (y1 - y0) / 2 - t)
    c.rect(x0 + 12.5, y0 + 12.5, x1 - 12.5, y1 - 12.5, '#5B8FD0', (y1 - y0) / 2 - 12.5)
    for x, y, k in [(223 + i * 210, y0, 1) for i in range(4)] + [(118 + i * 210, y1, -1) for i in range(4)]:             # 行进方向：顺时针
        c.line([(x - 2.2 * k, y - 3.4), (x + 1.4 * k, y), (x - 2.2 * k, y + 3.4)], '#FFFFFF', 1.8)
    logo(c, 262, 66, 12, '#FFFFFF', '#33609E'); c.text(284, 66, '镜原环线　一圈 47 分钟', 20, '#FFFFFF', 'b', 'lm'); c.text(722, 66, '每站都停。每句都听。', 14, '#E3F0FC', 'b', 'rm')
    for i, (s, q) in enumerate(zip(STN, ('换乘 地铁 公交', '夜市', '住宅区', '石阶 108 级', '潜川学园', '樱花道', '河边散步', '沙箱游乐园'))):
        x, y, ty = (118 + i * 210, y0, 14) if i < 4 else (853 - (i - 4) * 210, y1, 118)
        now = s == '学园前'
        c.circ(x, y, 11, '#DB5452' if now else '#33609E'); c.circ(x, y, 6.6, '#FFFFFF')
        z = 20 if now else 18
        c.text(x, ty, s, z, '#DB5452' if now else '#33456F', 'b'); c.text(x + len(s) * z / 2 + 7, ty + 2, q, 11.5, '#6A7790', 'b', 'lm')
        if s == '樱町':
            blossom(c, x + 76, ty + 1, 9, '#F6C6D6')
    c.circ(966, 60, 5, '#9AA6BA'); c.text(966, 77, '0', 14, '#8C97AC', 'b')


# ------------------------------------------------------------ train.png

def fabric(c, base, dark, lite, motif, seed):
    """一个座位的布：上段靠背、下段坐垫，绣边加小花纹"""
    W, H = c.w, c.h
    c.rect(0, 0, W, H, base)
    r = random.Random(seed)
    for j in range(H // 3):                              # 绒布的横纹
        c.rect(0, j * 3, W, j * 3 + 1.1, mix(base, dark, .16 if j % 2 else .07))
    cut = SEAT_CUT
    for y0, y1 in ((0, cut), (cut, H)):
        c.rect(0, y0, 15, y1, mix(base, dark, .55)); c.rect(W - 15, y0, W, y1, mix(base, dark, .55))
        for x in (19, W - 19):                           # 缝线
            for k in range(int((y1 - y0) / 9)):
                c.line([(x, y0 + 3 + k * 9), (x, y0 + 8 + k * 9)], lite, 1.5)
    c.grad(0, cut - 34, W, cut, [(0, rgba(dark, 0)), (1, rgba(dark, 120))]); c.grad(0, cut, W, cut + 30, [(0, rgba(dark, 120)), (1, rgba(dark, 0))]); c.grad(0, H - 40, W, H, [(0, rgba(dark, 0)), (1, rgba(dark, 110))]); c.grad(0, 0, W, 26, [(0, rgba(lite, 110)), (1, rgba(lite, 0))])
    for i in range(6):
        for j in range(11):
            x, y = 38 + i * 32 + (16 if j % 2 else 0), 26 + j * 42
            if x > W - 30 or abs(y - cut) < 14 or y > H - 16:
                continue
            motif(c, x + r.uniform(-1.5, 1.5), y + r.uniform(-1.5, 1.5), i + j)


SEAT_CUT = 212


def _mot(cols):
    def f(c, x, y, k):
        q = k % 5
        if q in (0, 2):
            blossom(c, x, y, 9.5, cols[0], cols[1], k)
        elif q == 1:
            petal(c, x, y, 6.5, k * 1.3, cols[1])
        elif q == 3:
            c.line([(x - 6, y - 5), (x - 1, y), (x - 6, y + 5)], cols[2], 2.4); c.line([(x + 1, y + 6), (x + 7, y + 6)], cols[2], 2.4)
        else:
            c.circ(x, y, 2.2, cols[1])
    return f


@art('seatA', 236, 470)
def _(c):
    fabric(c, '#6E9FD8', '#3E6BAA', '#CFE4F8', _mot(('#DCEBFA', '#A9CBEE', '#BEE9D2')), 1)


@art('seatB', 236, 470)
def _(c):
    fabric(c, '#5F92CE', '#355F9C', '#CFE4F8', _mot(('#F9DCE6', '#A9CBEE', '#BEE9D2')), 2)


@art('seatP', 236, 470)
def _(c):
    def hearts(c, x, y, k):
        if k % 3 == 0:
            for s in (-1, 1):
                c.circ(x + s * 4, y - 3, 5, '#FFE6EC')
            c.poly([(x - 8.6, y - 1), (x + 8.6, y - 1), (x, y + 9)], '#FFE6EC')
        elif k % 3 == 1:
            c.line([(x - 5, y), (x + 5, y)], '#FFD2DC', 3); c.line([(x, y - 5), (x, y + 5)], '#FFD2DC', 3)
        else:
            c.circ(x, y, 2.4, '#FFD2DC')
    fabric(c, '#E9849C', '#B4506E', '#FFE3EA', hearts, 3)


def _speck(c, w, h, base, cols, n, seed):
    c.rect(0, 0, w, h, base)
    r = random.Random(seed)
    for _i in range(n):
        x, y, s, k = r.uniform(0, w), r.uniform(0, h), r.uniform(.8, 2.0), r.choice(cols)
        for o in (-w, 0, w):
            c.circ(x + o, y, s, k)


FW, FA, FD = 964, 332, 498                             # 地板：横着是车宽 2.9 米，竖着是沿车长 1.0 / 1.5 米


@art('flrA', FW, FA)
def _(c):
    _speck(c, FW, FA, '#D6D3CF', ('#C6C3C2', '#E4E1DC', '#BFC8D4', '#E9D3D6'), 1500, 5)
    for s in (0, 1):                                     # 座位前面的深色带
        X = (lambda x: x) if s == 0 else (lambda x: FW - x)
        c.rect(X(0), 0, X(196), FA, '#A9AFC0'); c.rect(X(196), 0, X(203), FA, '#8F97AC'); c.rect(X(210), 0, X(214), FA, '#F2D7DE')
    r = random.Random(8)
    for _i in range(500):
        x = r.choice((r.uniform(0, 194), r.uniform(FW - 194, FW)))
        c.circ(x, r.uniform(2, FA - 2), r.uniform(.8, 1.8), r.choice(('#9DA4B7', '#B8BDCB')))


@art('flrD', FW, FD)
def _(c):
    _speck(c, FW, FD, '#E3DCD6', ('#D2CBC6', '#EFE9E3', '#C9D0DA', '#F0CFD6'), 2100, 6)
    c.ring(FW / 2, FD / 2, 176, '#D3C6C6', 9); c.ring(FW / 2, FD / 2, 196, '#F0C6D2', 4)
    blossom(c, FW / 2, FD / 2, 150, '#EDD0D6', '#D9AEBB')
    for s in (0, 1):                                     # 门口黄条、站位脚印
        X = (lambda x: x) if s == 0 else (lambda x: FW - x)
        c.rect(X(0), 0, X(40), FD, '#F2C14E'); c.rect(X(40), 0, X(45), FD, '#C99A34')
        for k in range(26):
            for j in range(2):
                c.circ(X(12 + j * 16), 9.6 + k * 19.2, 4.6, '#FFDB80'); c.circ(X(12 + j * 16 - 1), 8.6 + k * 19.2, 2.6, '#FFF0BC')
    for y in (0, FD):
        c.rect(0, y - 4, FW, y + 4, '#B7B2B4')


@art('nextcar', 330, 764)
def _(c):
    """从连廊门的玻璃看过去：下一节车厢，简单透视"""
    W, H, vx, vy = 330, 764, 165, 300
    c.rect(0, 0, W, H, '#EDEFF2')
    P = lambda x, y, d: (vx + (x - vx) / d, vy + (y - vy) / d)
    q = lambda a, b, d0, d1, k: c.poly([P(*a, d0), P(*b, d0), P(*b, d1), P(*a, d1)], k)
    L, R_, T, B_ = -230, 560, -150, 920
    q((L, T), (R_, T), 1, 12, '#FFFFFF'); q((L, B_), (R_, B_), 1, 12, '#D9D6D2'); q((60, B_), (270, B_), 1, 12, '#C9CBD6')
    for d0, d1 in ((1.0, 2.0), (2.5, 3.8), (4.6, 6.6)):
        for x, s in ((L, 1), (R_, -1)):
            q((x, 150), (x, 380), d0, d1, '#A9D4F2'); q((x, 330), (x, 380), d0, d1, '#8FC49A'); q((x, 300), (x, 336), d0, d1, '#F3C3D2')
            q((x + s * 10, 470), (x + s * 10, 640), d0, d1, '#5F92CE'); q((x + s * 120, 640), (x + s * 10, 640), d0, d1, '#7FB0E0'); q((x + s * 120, 640), (x + s * 120, 720), d0, d1, '#3E6BAA')
            q((x, -30), (x, 110), d0, d1, '#F7C25B' if s > 0 else '#7FD0D6')
    for x in (60, 270):
        q((x - 18, T), (x + 18, T), 1, 12, '#FFFBEA')
    for d in (1.25, 1.7, 2.3, 3.1, 4.2, 5.6, 7.4):
        for x in (-60, 390):
            a, b = P(x, 40, d), P(x, 160, d)
            c.line([a, b], '#C9CED8', max(1, 7 / d)); c.ring(b[0], b[1] + 17 / d, 17 / d, '#FFFFFF', max(1, 6 / d))
    e = 12
    c.rect(P(L, T, e)[0], P(L, T, e)[1], P(R_, B_, e)[0], P(R_, B_, e)[1], '#E6E9EE'); c.rect(vx - 12, vy - 18, vx + 12, vy + 50, '#9FB4CC'); c.rect(vx - 7, vy - 12, vx + 7, vy + 24, '#D8EAF6')
    c.rect(0, 0, W, H, '#7F92BE1C')


@art('grille', 256, 96)
def _(c):
    c.rect(0, 0, 256, 96, '#D3D8E0'); c.rect(0, 0, 256, 7, '#EDF0F4'); c.rect(0, 89, 256, 96, '#B4BBC9')
    for i in range(16):
        for j in range(5):
            x, y = 8 + i * 16, 19 + j * 14.5
            c.rect(x - 5.4, y - 2.6, x + 5.4, y + 3.0, '#6F7890', 2.6); c.rect(x - 5.4, y + 1.6, x + 5.4, y + 3.4, '#F2F4F7', 1)


@art('slat', 256, 72)
def _(c):
    c.rect(0, 0, 256, 72, '#F3F4F6')
    for j in range(6):
        c.rect(0, 6 + j * 11, 256, 12 + j * 11, '#8E96AA'); c.rect(0, 12 + j * 11, 256, 14 + j * 11, '#FFFFFF')
    for x in (0, 128, 256):
        c.rect(x - 3, 0, x + 3, 72, '#E3E6EB')


@art('blind', 344, 176)
def _(c):
    c.rect(0, 0, 344, 176, '#EADFCB')
    for j in range(58):
        c.rect(0, j * 3, 344, j * 3 + 1, '#E2D6BF')
    r = random.Random(6)
    x = 0
    while x < 344:                                       # 印着一排街景剪影
        w, h = r.uniform(14, 34), r.uniform(22, 60)
        c.rect(x, 176 - h, x + w, 176, '#C9BBA2')
        for a in range(int(h / 11)):
            for b in range(int(w / 9)):
                c.rect(x + 3 + b * 9, 180 - h + a * 11, x + 7 + b * 9, 185 - h + a * 11, '#F7EFDC')
        x += w + r.uniform(0, 3)
    x = 246
    c.poly([(x - 11, 176), (x - 3, 90), (x + 3, 90), (x + 11, 176)], '#D8907E'); c.rect(x - 7, 80, x + 7, 91, '#C9BBA2', 2); c.line([(x, 80), (x, 52)], '#D8907E', 2)
    petals(c, 22, 4, 8, 10, 336, 120, '#F0B9C6', (3.4, 5.4))


@art('priority', 420, 150)
def _(c):
    c.rect(0, 0, 420, 150, '#E9637F', 10); c.rect(0, 0, 420, 58, '#C64566', 10); c.rect(0, 40, 420, 58, '#C64566'); c.text(18, 30, '优先席', 36, '#FFFFFF', 'b', 'lm', sp=.10); c.text(404, 30, 'Priority Seat', 19, '#FFE3EA', 'b', 'rm')
    for i in range(5):
        x, y = 40 + i * 58, 98
        c.rect(x - 24, y - 32, x + 24, y + 32, '#FFFFFF', 7)
        k = '#C64566'
        if i == 4:                                        # 快没电的 AI
            c.rect(x - 15, y - 21, x + 15, y + 2, k, 5); c.circ(x - 6, y - 10, 3, '#FFFFFF'); c.circ(x + 6, y - 10, 3, '#FFFFFF'); c.line([(x, y - 21), (x, y - 27)], k, 2.4); c.rect(x - 15, y + 9, x + 11, y + 22, k, 3); c.rect(x + 11, y + 13, x + 15, y + 18, k); c.rect(x - 12, y + 12, x + 8, y + 19, '#FFFFFF'); c.rect(x - 12, y + 12, x - 8, y + 19, '#E4574E')
            continue
        c.circ(x, y - 20, 7, k); c.rect(x - 7, y - 11, x + 7, y + 8, k, 5); c.line([(x - 4, y + 4), (x - 4, y + 25)], k, 5); c.line([(x + 4, y + 4), (x + 4, y + 25)], k, 5)
        if i == 0: c.line([(x + 6, y - 6), (x + 15, y + 2), (x + 15, y + 25)], k, 3)                # 拐杖
        if i == 1: c.circ(x + 7, y, 7.4, k)                                                       # 孕妇
        if i == 2: c.circ(x + 11, y - 4, 5, k); c.rect(x + 6, y, x + 16, y + 9, k, 3)                # 抱小孩
        if i == 3: c.line([(x + 4, y + 6), (x + 5, y + 25)], '#F2A05C', 7); c.line([(x - 15, y - 8), (x - 12, y + 25)], k, 3)  # 受伤
    fit(c, 366, 84, '请让给', 21, 96, '#FFFFFF', 'b'); fit(c, 366, 112, '更需要的人', 17, 96, '#FFFFFF', 'b')


@art('wheel', 240, 240)
def _(c):
    c.rect(0, 0, 240, 240, '#3E7FC4', 22); c.frame(10, 10, 230, 230, '#FFFFFF', 4, 16)
    k = '#FFFFFF'
    c.circ(104, 46, 15, k); c.line([(104, 66), (108, 118), (156, 118), (176, 172)], k, 15); c.line([(106, 88), (146, 88)], k, 11); c.ring(114, 150, 47, k, 12, a0=20, a1=250); c.line([(170, 176), (194, 170)], k, 11)


@art('pinch', 128, 160)
def _(c):
    c.rect(0, 0, 128, 160, '#FBD24E', 12); c.poly([(64, 12), (112, 92), (16, 92)], '#2E3140'); c.poly([(64, 24), (102, 86), (26, 86)], '#FBD24E')
    c.rect(66, 36, 70, 84, '#2E3140'); c.rect(40, 62, 64, 68, '#2E3140', 3); c.rect(40, 70, 64, 76, '#2E3140', 3); c.rect(44, 54, 62, 60, '#2E3140', 3); c.rect(34, 58, 48, 80, '#2E3140', 5)
    c.text(64, 112, '小心夹手', 24, '#2E3140', 'b'); c.text(64, 139, '也别夹尾巴', 15, '#6B4E20', 'b')


@art('nolean', 220, 48)
def _(c):
    c.rect(0, 0, 220, 48, '#FFFFFF', 8); c.rect(0, 0, 48, 48, '#E4574E', 8); c.ring(24, 24, 15, '#FFFFFF', 4); c.line([(14, 14), (34, 34)], '#FFFFFF', 4); c.text(134, 24, '请勿倚靠车门', 24, '#C0332E', 'b')


@art('cool', 170, 72)
def _(c):
    c.rect(0, 0, 170, 72, '#DDF1FB', 12); c.frame(3, 3, 167, 69, '#5B8FD0', 3, 10); c.text(104, 27, '弱冷车', 29, '#2F6CB4', 'b'); c.text(104, 54, '算力也会怕热', 13, '#4F7FB8', 'b')
    for i in range(6):
        a = i * math.pi / 3
        c.line([(32, 36), (32 + 18 * math.cos(a), 36 + 18 * math.sin(a))], '#5B8FD0', 3.4); c.circ(32 + 18 * math.cos(a), 36 + 18 * math.sin(a), 2.8, '#5B8FD0')


@art('sos', 150, 200)
def _(c):
    c.rect(0, 0, 150, 200, '#F4F5F7', 10); c.rect(0, 0, 150, 46, '#DB3A3A', 10); c.rect(0, 26, 150, 46, '#DB3A3A'); c.text(75, 23, '紧急通报器', 23, '#FFFFFF', 'b')
    c.rect(18, 58, 132, 128, '#FBD24E', 8); c.circ(75, 93, 28, '#8A2A28'); c.circ(75, 91, 26, '#E4413C'); c.circ(68, 82, 8, '#FF8A80'); c.text(75, 93, 'SOS', 17, '#FFFFFF', 'b')
    for i in range(5):
        for j in range(3):
            c.circ(45 + i * 15, 146 + j * 9, 2.6, '#5A6072')
    c.text(75, 184, '按下后请说话，对面是真人', 10.6, '#4B5268', 'b')


@art('ext', 132, 64)
def _(c):
    c.rect(0, 0, 132, 64, '#DB3A3A', 7); c.text(78, 25, '灭火器', 25, '#FFFFFF', 'b'); c.text(78, 49, 'EXTINGUISHER', 10, '#FFE3E0', 'b'); c.rect(14, 22, 32, 56, '#FFFFFF', 6); c.rect(18, 12, 28, 24, '#FFFFFF', 2); c.line([(28, 15), (38, 22), (38, 38)], '#FFFFFF', 3)


@art('carno', 260, 70)
def _(c):
    c.rect(0, 0, 260, 70, '#33456F', 8); c.rect(4, 4, 256, 66, '#3C5286', 6); c.text(14, 36, '3', 52, '#FFFFFF', 'b', 'lm'); c.text(50, 24, '号车', 20, '#FFFFFF', 'b', 'lm'); c.text(50, 48, 'CAR No.3', 13, '#CFE6F7', 'b', 'lm'); logo(c, 160, 35, 18, '#FFFFFF', '#E0709A'); c.text(186, 26, '镜原电铁', 15, '#FFFFFF', 'b', 'lm'); c.text(186, 47, 'KG-2048', 14, '#CFE6F7', 'b', 'lm')


@art('silent', 220, 150)
def _(c):
    c.rect(0, 0, 220, 150, '#FFFFFF', 10); c.rect(0, 0, 220, 40, '#3F9AA6', 10); c.rect(0, 24, 220, 40, '#3F9AA6'); c.text(110, 20, '车厢内请安静', 21, '#FFFFFF', 'b')
    c.rect(20, 52, 58, 122, '#33456F', 7); c.rect(24, 60, 54, 112, '#CFEAFA'); c.ring(39, 87, 27, '#E4574E', 5); c.line([(20, 68), (58, 106)], '#E4574E', 5)
    c.text(76, 64, '手机调静音', 17, '#33456F', 'b', 'lm'); c.text(76, 88, '流式输出戴耳机', 17, '#33456F', 'b', 'lm'); c.text(76, 111, '思考请在心里进行', 14, '#6A7790', 'b', 'lm'); c.text(110, 137, '镜原电铁', 12, '#3F9AA6', 'b')


@art('hands', 200, 60)
def _(c):
    c.rect(0, 0, 200, 60, '#FFFFFFFF', 8); c.rect(0, 0, 60, 60, '#F2A05C', 8); c.circ(22, 24, 9, '#FFFFFF'); c.line([(24, 34), (48, 40)], '#FFFFFF', 8); c.line([(38, 10), (38, 52)], '#C96F2C', 4); c.text(130, 20, '头和手', 19, '#B4602A', 'b'); c.text(130, 42, '请勿伸出窗外', 17, '#B4602A', 'b')


@art('plat', 480, 480)
def _(c):
    """站台地砖，1.6 米见方，四边无缝"""
    r = random.Random(7)
    c.rect(0, 0, 480, 480, '#A9ADBA')
    for i in range(4):
        for j in range(4):
            k = tone('#D9D8D6', 1 + r.uniform(-.03, .03))
            c.rect(i * 120 + 2, j * 120 + 2, i * 120 + 118, j * 120 + 118, k, 3); c.rect(i * 120 + 4, j * 120 + 4, i * 120 + 116, j * 120 + 9, mix(k, '#FFFFFF', .5)); c.rect(i * 120 + 4, j * 120 + 111, i * 120 + 116, j * 120 + 116, tone(k, .92))
            for _n in range(34):
                c.circ(i * 120 + r.uniform(8, 112), j * 120 + r.uniform(12, 108), r.uniform(.9, 2), r.choice(('#C6C6C8', '#E8E7E4')))


@art('tact', 480, 120)
def _(c):
    """盲道：1.6×0.4 米"""
    c.rect(0, 0, 480, 120, '#C99A34')
    for i in range(4):
        c.rect(i * 120 + 2, 2, i * 120 + 118, 118, '#F2C14E', 4)
        for a in range(6):
            for b in range(6):
                x, y = i * 120 + 15 + a * 18, 15 + b * 18
                c.circ(x + 1, y + 1.4, 6, '#C99A34'); c.circ(x, y, 5.6, '#FFD975'); c.circ(x - 1.4, y - 1.6, 2.4, '#FFF0BC')


@art('toward', 900, 190)
def _(c):
    """站台护栏上的方向牌：不写站名，哪一站都能用"""
    c.rect(0, 0, 900, 190, '#FFFFFF'); c.rect(0, 0, 900, 16, '#5B8FD0'); c.rect(0, 174, 900, 190, '#F6C6D6'); logo(c, 74, 94, 42)
    c.text(142, 76, '学园前 · 海湾', 50, '#33456F', 'b', 'lm'); c.text(470, 80, '方面', 30, '#33456F', 'b', 'lm'); c.text(144, 128, 'for Gakuen-mae / Bay', 22, '#6A7790', 'b', 'lm')
    arrow(c, [(590, 94), (680, 94)], '#DB5452', 16, 42); c.text(712, 74, '先下后上', 34, '#DB5452', 'b', 'lm'); c.text(712, 122, '等待也是一种推理', 19, '#6A7790', 'b', 'lm')


@art('news', 200, 280)
def _(c):
    c.rect(0, 0, 200, 280, '#F3F0E8'); c.text(100, 24, '镜原早报', 28, '#3A3F55', 's', sp=.1); c.line([(10, 44), (190, 44)], '#3A3F55', 1.6); c.text(100, 64, 'AI特别班今日开学', 19, '#3A3F55', 'b')
    c.rect(12, 82, 112, 150, '#A9C4DC'); c.poly([(12, 150), (44, 112), (70, 136), (92, 118), (112, 140), (112, 150)], '#7E97B4'); c.circ(92, 100, 9, '#FBE9B0')
    for j in range(7):
        c.rect(120, 84 + j * 10, 120 + (66 if j != 6 else 40), 88 + j * 10, '#A9AAB2')
    for j in range(9):
        c.rect(12, 162 + j * 10, 94, 166 + j * 10, '#A9AAB2'); c.rect(106, 162 + j * 10, 188 - (30 if j == 8 else 0), 166 + j * 10, '#A9AAB2')
    c.rect(12, 256, 188, 274, '#3A3F55'); c.text(100, 265, '今日 21° 晴，适合迟到', 11.5, '#FFFFFF', 'b')


def _atlas(items, path, W, H, bg):
    rc = pack([(n, w, h) for n, w, h, _, _ in items], W, H, 4)
    im = Image.new('RGBA', (W, H), rgba(bg))
    for n, w, h, fn, S in items:
        c = Cv(w, h, '#FFFFFF', S)
        fn(c)
        q = Image.new('RGBA', (w, h), rgba('#FFFFFF'))
        q.alpha_composite(c.out())
        im.paste(q, rc[n][:2])
    return save_png(bleed(im, rc.values(), 2).convert('RGB'), path)


def build_ads(path): return _atlas(ADS, path, 2048, 2048, '#E9ECF0')
def build_train(path): return _atlas(TRAIN, path, 2048, 2048, '#D6D3CF')


def ads_uv(): return {n: uv_of(r) for n, r in pack([(n, w, h) for n, w, h, _, _ in ADS], 2048, 2048, 4).items()}
def train_uv(): return {n: uv_of(r) for n, r in pack([(n, w, h) for n, w, h, _, _ in TRAIN], 2048, 2048, 4).items()}


SIZE = {n: (w, h) for n, w, h, _, _ in ADS + TRAIN}

# ------------------------------------------------------------ window_scroll.png：窗外风景，左右无缝

SW, SH = 2048, 512
S_HY = 262                                            # 地平线所在的行


def build_window_scroll(path):
    S = 2
    c = Cv(SW, SH, '#D3E6F6', S)
    hy, F, He = S_HY, 250.0, 7.0
    c.grad(0, 0, SW, hy + 4, [(0, '#4E9FE6'), (.22, '#5FADEB'), (.62, '#A6D6F5'), (.88, '#DCF0FA'), (1, '#F6F7F4')])
    T = ('#B4CDEB', '#E3EDF9', '#FFFFFF')
    sky_clouds(c, SW, SH, [(260, 244, 460, 118, 21), (820, 252, 330, 78, 22), (1330, 246, 520, 132, 23), (1840, 254, 330, 84, 24)], T, True)
    sky_clouds(c, SW, SH, [(560, 126, 300, 28, 31), (1100, 92, 340, 26, 32), (1660, 120, 300, 28, 33), (40, 84, 280, 22, 34)], T, True, base=.7)
    rng = random.Random(77)
    hills(c, SW, hy, 46, 14, 4, '#BBD5EE', True, 0, SW, 6)
    hills(c, SW, hy, 34, 4, 9, '#A6CADD', True, 0, SW, 9)
    skyline(c, SW, hy, F, He, rng, 760, 34, 40, 120, .55, True, 640, 1560)
    skyline(c, SW, hy, F, He, rng, 460, 20, 26, 90, .40, True, 820, 1480)
    tx, k = 1180, F / 330                                # 镜原塔
    red, wh = haze('#D9776C', .30), haze('#F6EFE8', .22)
    c.poly([(tx - 24 * k, hy + 6), (tx - 7 * k, hy - 96 * k), (tx + 7 * k, hy - 96 * k), (tx + 24 * k, hy + 6)], wh)
    for i in range(5):
        y0 = hy - 96 * k + i * 19 * k
        c.rect(tx - (7.4 + i * 3.4) * k, y0, tx + (7.4 + i * 3.4) * k, y0 + 8 * k, red)
    c.rect(tx - 15 * k, hy - 112 * k, tx + 15 * k, hy - 95 * k, wh, 2); c.rect(tx - 15 * k, hy - 106 * k, tx + 15 * k, hy - 101 * k, haze('#5C86B8', .3)); c.rect(tx - 4 * k, hy - 144 * k, tx + 4 * k, hy - 112 * k, red); c.rect(tx - 1.6 * k, hy - 176 * k, tx + 1.6 * k, hy - 144 * k, wh)
    town(c, SW, hy, F, He, rng, [420, 260, 170, 118, 84], True, clear=[(tx - 60, tx + 60)])
    # 学园：白楼加钟楼，前面一排樱花
    gx, k = 420, F / 74
    yb = hy + He * k
    c.rect(gx - 34 * k, yb - 13 * k, gx + 34 * k, yb, haze('#FBF6EC', .12)); c.rect(gx - 35 * k, yb - 14 * k, gx + 35 * k, yb - 12.8 * k, haze('#5E79AE', .14))
    for f in range(3):
        for i in range(15):
            x = gx - 32.6 * k + i * 4.4 * k
            if abs(x + 1.6 * k - gx) > 6 * k:
                c.rect(x, yb - (11.6 - f * 4) * k, x + 3.0 * k, yb - (9.2 - f * 4) * k, haze('#8FBBE0', .12))
    c.rect(gx - 5 * k, yb - 23 * k, gx + 5 * k, yb, haze('#FFFDF6', .08)); c.rect(gx + 2.4 * k, yb - 23 * k, gx + 5 * k, yb, haze('#DDDCE6', .1)); c.poly([(gx - 6.2 * k, yb - 23 * k), (gx, yb - 29 * k), (gx + 6.2 * k, yb - 23 * k)], haze('#4C5F86', .12)); c.circ(gx - .8 * k, yb - 18.6 * k, 2.9 * k, '#FFFFFF'); c.ring(gx - .8 * k, yb - 18.6 * k, 2.9 * k, '#5E79AE', 1); c.line([(gx - .8 * k, yb - 18.6 * k), (gx - .8 * k, yb - 20.6 * k)], '#33456F', .9); c.line([(gx - .8 * k, yb - 18.6 * k), (gx + .6 * k, yb - 18 * k)], '#33456F', .9)
    keep = [(gx - 40 * k, gx + 40 * k)]
    town(c, SW, hy, F, He, rng, [62, 45, 33], True, clear=keep)
    # 一段河：两岸樱花，中间反光
    y0, y1 = hy + He * F / 33, hy + He * F / 21
    c.rect(0, y0 - 2, SW, y1 + 2, '#C3D8A6')
    r = random.Random(15)

    def row(d, xs, q, n, pink=.72, tr=True, melt=1.6):
        """一排近处的树；xs 是横坐标，跨过左右边界的两边各画一次"""
        kk = F / d
        b = hy + He * kk
        for x in xs:
            tn = SAKURA if r.random() < pink else GREEN
            R0 = q * kk * r.uniform(.86, 1.14)
            sd = r.randint(0, 9999)
            for o in (-SW, 0, SW):
                if -R0 * 1.6 < x + o < SW + R0 * 1.6:
                    q2 = random.Random(sd)
                    w = kk * q2.uniform(.9, 1.15)
                    if tr:                               # 树干往两边分叉
                        c.poly([(x + o - .24 * w, b), (x + o - .12 * w, b - 1.6 * w), (x + o + .12 * w, b - 1.6 * w), (x + o + .24 * w, b)], '#8A6552')
                        for u in (-1, 1):
                            c.line([(x + o, b - 1.4 * w), (x + o + u * .55 * w, b - 2.5 * w), (x + o + u * 1.1 * w, b - 3.3 * w)], '#8A6552', max(1, .17 * w))
                    P = []
                    for u, v, f in ((-.62, -.02, .62), (.62, .02, .60), (-.18, .34, .66), (.30, .40, .56), (0, -.10, .60)):
                        P += crown(x + o + (u + q2.uniform(-.1, .1)) * R0, b - 3.9 * w - (v + q2.uniform(-.06, .06)) * R0, R0 * f, q2, n // 4, .74, True)
                    trees(c, P, tn, .34, melt)
    xs = [i * SW / 26 + r.uniform(-16, 16) for i in range(26)]
    row(26, xs, 2.7, 44)
    c.rect(0, y1, SW, SH, '#AEB4C2'); c.rect(0, y1 + 5, SW, y1 + 9, '#DDDBD6')                                       # 沿线的小路
    y2 = hy + He * F / 15.5
    for i in range(34):
        c.rect(i * SW / 34 + 8, y1 + 21, i * SW / 34 + 34, y1 + 24, '#EEF0F3')
    c.rect(0, y2 - 13, SW, y2 + 60, '#8FC177')
    P = []
    for i in range(420):                                                                                            # 树篱
        x = r.uniform(0, SW)
        for o in (-SW, 0, SW):
            if -20 < x + o < SW + 20:
                P.append((x + o, y2 - r.uniform(-4, 17), r.uniform(6, 12), r.uniform(-4, 4)))
    a = puffs(SW * S, 90 * S, [(p[0] * S, (p[1] - y2 + 50) * S, p[2] * S, p[3] * S) for p in P], GREEN, gy=.45, melt=2.0)
    over(c, a, 0, (y2 - 50) * S)
    row(13.2, [70, 176, 505, 742, 838, 1150, 1392, 1492, 1590, 1890], 2.9, 88, .80, True, 2.4)                     # 最近的樱花
    # 铁轨边的草坡、碎石和矮栏杆
    g0 = 432
    c.grad(0, g0 - 14, SW, g0 + 14, [(0, '#7FB56A'), (1, '#6FA75E')]); c.rect(0, g0 + 13, SW, SH, '#6FA75E')
    for i in range(900):
        x, y = r.uniform(0, SW), r.uniform(g0 - 10, 476)
        for o in (-SW, 0, SW):
            if -8 < x + o < SW + 8:
                c.line([(x + o, y), (x + o + r.uniform(-2, 2), y - r.uniform(4, 9))], r.choice(('#8CC277', '#9CCB82', '#5F9A54')), 1.4)
    for i in range(80):
        petal(c, r.uniform(10, SW - 10), r.uniform(g0, 478), r.uniform(2.6, 4.2), r.uniform(0, 6), '#FBD3DF')
    c.rect(0, 478, SW, SH, '#A79F9C')
    for i in range(1500):
        x, y = r.uniform(0, SW), r.uniform(478, SH + 2)
        for o in (-SW, 0, SW):
            if -6 < x + o < SW + 6:
                c.circ(x + o, y, r.uniform(1.6, 3.6), r.choice(('#8E8684', '#B9B2AE', '#C8C2BD', '#9A928F')), 1.8)
    for i in range(32):                                                                                             # 栏杆
        x = i * SW / 32 + 20
        c.rect(x, g0 - 34, x + 5, g0 + 8, '#F4F6F9'); c.rect(x + 5, g0 - 34, x + 6.6, g0 + 8, '#B4BFD0')
    for y in (g0 - 30, g0 - 14):
        c.rect(0, y, SW, y + 4, '#F4F6F9'); c.rect(0, y + 4, SW, y + 5.4, '#B4BFD0')
    return save_png(c.out().convert('RGB'), path)
