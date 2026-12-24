# -*- coding: utf-8 -*-
"""图集内容：招牌、线路图、导览图、海报、橱窗背景、窗、花叶。品牌全部虚构。"""
import math
import random

import numpy as np
from PIL import Image, ImageDraw

from tex import (CREAM, INK, MINT, NAVY, PINK, SKY, WHITE, Atlas, Pic, font, mix, panorama, rgb, smooth)

LINE = '#4F9BDD'       # 环线色
STATIONS = [('镜原', 'Kagamihara'), ('商店街口', 'Shotengai'), ('老街', 'Old Town'), ('青叶台', 'Aobadai'), ('神社前', 'Shrine'), ('潜川学园', 'Senkawa Acad.'),
            ('运动公园', 'Sports Park'), ('河堤公园', 'Riverside'), ('缓存桥', 'Cache Bridge'), ('港湾', 'Harbor'), ('灯塔岬', 'Lighthouse'), ('数据湾', 'Data Bay')]


# ---------------------------------------------------------------- 小图标
def ring_logo(p, x, y, r, c=WHITE, c2=SKY):
    """镜原的标记：上细下粗的圆环，套半片花瓣。"""
    p.circ(x, y, r, c)
    p.circ(x, y - r * .10, r * .70, c2)
    p.petal(x, y + r * .42, r * .95, math.pi, PINK)


def train_icon(p, x, y, s, c, bg):
    p.rr(x - .42 * s, y - .5 * s, x + .42 * s, y + .36 * s, .14 * s, c)
    p.rr(x - .30 * s, y - .34 * s, x + .30 * s, y - .02 * s, .06 * s, bg)
    p.circ(x - .22 * s, y + .17 * s, .07 * s, bg); p.circ(x + .22 * s, y + .17 * s, .07 * s, bg)
    p.poly([(x - .3 * s, y + .36 * s), (x - .16 * s, y + .36 * s), (x - .34 * s, y + .56 * s), (x - .5 * s, y + .56 * s)], c)
    p.poly([(x + .3 * s, y + .36 * s), (x + .16 * s, y + .36 * s), (x + .34 * s, y + .56 * s), (x + .5 * s, y + .56 * s)], c)


def bus_icon(p, x, y, s, c, bg):
    p.rr(x - .42 * s, y - .45 * s, x + .42 * s, y + .36 * s, .1 * s, c)
    p.rr(x - .34 * s, y - .30 * s, x + .34 * s, y + .04 * s, .04 * s, bg)
    p.circ(x - .25 * s, y + .2 * s, .06 * s, bg); p.circ(x + .25 * s, y + .2 * s, .06 * s, bg)
    p.rr(x - .34 * s, y + .3 * s, x - .16 * s, y + .52 * s, .04 * s, c); p.rr(x + .16 * s, y + .3 * s, x + .34 * s, y + .52 * s, .04 * s, c)


def taxi_icon(p, x, y, s, c, bg):
    p.rr(x - .5 * s, y - .06 * s, x + .5 * s, y + .28 * s, .09 * s, c)
    p.poly([(x - .34 * s, y - .04 * s), (x - .2 * s, y - .32 * s), (x + .2 * s, y - .32 * s), (x + .34 * s, y - .04 * s)], c)
    p.poly([(x - .22 * s, y - .05 * s), (x - .13 * s, y - .24 * s), (x + .13 * s, y - .24 * s), (x + .22 * s, y - .05 * s)], bg)
    p.rr(x - .12 * s, y - .44 * s, x + .12 * s, y - .33 * s, .03 * s, c)
    p.circ(x - .28 * s, y + .28 * s, .11 * s, c); p.circ(x + .28 * s, y + .28 * s, .11 * s, c)
    p.circ(x - .28 * s, y + .28 * s, .05 * s, bg); p.circ(x + .28 * s, y + .28 * s, .05 * s, bg)


def arrow(p, x, y, s, a, c):
    q = [(0, -.5), (.42, -.06), (.16, -.06), (.16, .5), (-.16, .5), (-.16, -.06), (-.42, -.06)]
    ca, sa = math.cos(a), math.sin(a)
    p.poly([(x + (u * ca - v * sa) * s, y + (u * sa + v * ca) * s) for u, v in q], c)


def egg(p, x, y, r, face=True):
    q = [(x + math.cos(t * math.tau / 14) * r * (1 + .10 * math.sin(t * 2.4 + .6)), y + math.sin(t * math.tau / 14) * r * .9 * (1 + .09 * math.cos(t * 1.7))) for t in range(14)]
    p.poly(smooth([(a, b + r * .06) for a, b in q], 6), '#E7CDB6')
    p.poly(smooth(q, 6), '#FFFDF6')
    p.circ(x + r * .02, y - r * .02, r * .50, '#F09A2E')
    p.circ(x + r * .02, y - r * .05, r * .47, '#FBC440')
    p.ell(x - r * .16, y - r * .26, r * .12, r * .08, '#FFF0B8')
    if face:
        p.circ(x - r * .16, y - r * .02, r * .045, '#6B4A42'); p.circ(x + r * .20, y - r * .02, r * .045, '#6B4A42')
        p.arc(x + r * .02, y + r * .04, r * .15, 20, 160, '#6B4A42', r * .045)
        p.circ(x - r * .28, y + r * .09, r * .055, '#F28F6A'); p.circ(x + r * .32, y + r * .09, r * .055, '#F28F6A')


def wheel(p, x, y, r, c, cs, n=10, base=True):
    if base:
        p.line([(x, y), (x - r * .55, y + r * 1.28)], c, r * .07); p.line([(x, y), (x + r * .55, y + r * 1.28)], c, r * .07)
    p.circ(x, y, r, None, c, r * .05); p.circ(x, y, r * .8, None, c, r * .028)
    for i in range(n):
        a = math.tau * i / n
        p.line([(x, y), (x + math.cos(a) * r, y + math.sin(a) * r)], c, r * .024)
    for i in range(n):
        a = math.tau * i / n
        u, v = x + math.cos(a) * r, y + math.sin(a) * r
        p.circ(u, v + r * .09, r * .135, cs[i % len(cs)]); p.rr(u - r * .1, v + r * .02, u + r * .1, v + r * .11, r * .02, WHITE)
    p.circ(x, y, r * .1, c)


def dress(p, x, y, h, c, c2):
    q = [(-.10, 0), (-.05, .05), (.05, .05), (.10, 0), (.13, .16), (.10, .30), (.30, .96), (.10, 1.0), (-.10, 1.0), (-.30, .96), (-.10, .30), (-.13, .16)]
    p.poly([(x + u * h, y + v * h) for u, v in q], c)
    p.rect(x - .105 * h, y + .28 * h, x + .105 * h, y + .325 * h, c2)
    for u in (-.14, 0, .14):
        p.line([(x + u * h * .5, y + .36 * h), (x + u * h * 1.2, y + .96 * h)], mix(c, c2, .35), h * .012)


def shopping_bag(p, x, y, s, c, c2, t='潜'):
    p.arc(x, y - .5 * s, .2 * s, 180, 360, c2, .035 * s)
    p.poly([(x - .4 * s, y - .5 * s), (x + .4 * s, y - .5 * s), (x + .46 * s, y + .5 * s), (x - .46 * s, y + .5 * s)], c)
    p.poly([(x + .22 * s, y - .5 * s), (x + .4 * s, y - .5 * s), (x + .46 * s, y + .5 * s), (x + .28 * s, y + .5 * s)], mix(c, INK, .10))
    p.text(x - .06 * s, y + .03 * s, t, .36 * s, c2, 's')


def bottle(p, x, y, h, c, label, t):
    w = h * .30
    p.rr(x - w * .22, y, x + w * .22, y + h * .2, w * .08, mix(c, WHITE, .35))
    p.rr(x - w * .27, y - h * .03, x + w * .27, y + h * .035, w * .06, '#EF8674')
    p.poly(smooth([(x - w * .22, y + h * .15), (x + w * .22, y + h * .15), (x + w * .5, y + h * .34), (x + w * .5, y + h * .94), (x + w * .4, y + h), (x - w * .4, y + h), (x - w * .5, y + h * .94), (x - w * .5, y + h * .34)], 4), c)
    p.rr(x - w * .36, y + h * .30, x - w * .24, y + h * .9, w * .05, mix(c, WHITE, .6))
    p.rr(x - w * .5, y + h * .44, x + w * .5, y + h * .78, w * .05, label)
    p.text(x, y + h * .61, t, w * .30, INK, fit=w * .86)


def bear(p, x, y, r, c, c2):
    for q in (-1, 1):
        p.circ(x + q * r * .68, y - r * .74, r * .34, c); p.circ(x + q * r * .68, y - r * .74, r * .18, c2)
    p.ell(x, y + r * 1.5, r * .86, r * .95, c); p.ell(x, y + r * 1.62, r * .5, r * .6, c2)
    p.circ(x, y, r, c); p.ell(x, y + r * .32, r * .42, r * .33, c2)
    p.circ(x - r * .36, y - r * .08, r * .09, INK); p.circ(x + r * .36, y - r * .08, r * .09, INK); p.ell(x, y + r * .18, r * .13, r * .09, INK)
    p.arc(x, y + r * .30, r * .14, 10, 170, INK, r * .05)


def torii(p, x, y, s, c='#DE5B5B'):
    p.rect(x - .32 * s, y - .3 * s, x - .22 * s, y + .5 * s, c); p.rect(x + .22 * s, y - .3 * s, x + .32 * s, y + .5 * s, c)
    p.rr(x - .55 * s, y - .5 * s, x + .55 * s, y - .34 * s, .04 * s, mix(c, INK, .3)); p.rect(x - .5 * s, y - .38 * s, x + .5 * s, y - .28 * s, c)
    p.rect(x - .42 * s, y - .1 * s, x + .42 * s, y - .01 * s, c)


def building(p, x, y, w, h, c, r=NAVY, nx=3, ny=3, wc='#BFE0F5'):
    p.rect(x - w / 2, y - h, x + w / 2, y, c); p.rect(x - w / 2 - 2, y - h - 4, x + w / 2 + 2, y - h + 2, r)
    for i in range(nx):
        for j in range(ny):
            u, v = x - w / 2 + (i + .5) * w / nx, y - h + (j + .6) * h / (ny + .3)
            p.rect(u - w / nx * .28, v - h / ny * .24, u + w / nx * .28, v + h / ny * .24, wc)


def tree(p, x, y, r, c, c2='#8E6A52'):
    p.rect(x - r * .12, y, x + r * .12, y + r * 1.1, c2)
    for a, b, k in ((-.5, .05, .62), (.5, .05, .62), (0, -.42, .78)):
        p.circ(x + a * r, y + b * r, k * r, c)
    p.circ(x - .2 * r, y - .6 * r, .34 * r, mix(c, WHITE, .4))


def led(w, h, rows, bg='#171C2E', q=4):
    """点阵屏：rows = [(文字, 字号格数, 中心y格, 颜色, x格, 锚点)]。"""
    gw, gh = w // q, h // q
    acc = np.zeros((h, w, 3)) + np.array(rgb(bg), float)
    yy, xx = np.mgrid[0:h, 0:w]
    dot = np.hypot(xx % q - (q - 1) / 2, yy % q - (q - 1) / 2) < q * .44
    acc[dot] = np.array(rgb('#242B42'), float)
    for t, size, cy, col, cx, an in rows:
        im = Image.new('L', (gw, gh), 0)
        ImageDraw.Draw(im).text((cx, cy), t, 255, font(size), an)
        m = np.repeat(np.repeat(np.asarray(im) > 118, q, 0), q, 1)
        acc[m & dot] = np.array(rgb(col), float)
        acc[m & ~dot] = np.array(rgb(col), float) * .45
    return Image.fromarray(acc.astype(np.uint8))


# ---------------------------------------------------------------- 招牌
def clock():
    p = Pic(512, 512, '#FFFDF6')
    p.circ(256, 256, 256, '#F4EFE6'); p.circ(256, 256, 238, '#FFFEFA')
    p.circ(256, 256, 238, None, '#C9D6EA', 3); p.circ(256, 256, 150, None, '#E4E9F3', 2)
    for i in range(60):
        a = math.tau * i / 60
        r0, w = (196, 11) if i % 5 == 0 else (220, 3.4)
        p.line([(256 + math.sin(a) * r0, 256 - math.cos(a) * r0), (256 + math.sin(a) * 230, 256 - math.cos(a) * 230)], NAVY if i % 5 == 0 else '#8FA3C6', w)
    for i, t in ((3, '3'), (6, '6'), (9, '9')):
        a = math.tau * i / 12
        p.text(256 + math.sin(a) * 160, 256 - math.cos(a) * 160, t, 62, NAVY)
    p.text(256, 100, '12', 62, NAVY)
    p.sakura(256, 334 - 172 + 14, 22)
    p.text(256, 332, 'KAGAMIHARA', 20, '#7F93B8', sp=3)
    return p


def routemap():
    W, H = 1536, 320
    p = Pic(W, H, '#FDFBF6')
    p.rect(0, 0, 300, H, NAVY); p.rect(300, 0, 308, H, PINK)
    ring_logo(p, 60, 70, 34)
    p.text(108, 58, '镜原环线', 42, WHITE, an='lm'); p.text(109, 94, '线路图', 24, '#C9DCF2', an='lm')
    p.text(28, 146, 'KAGAMIHARA', 27, WHITE, an='lm', sp=1); p.text(28, 177, 'LOOP LINE', 27, WHITE, an='lm', sp=1)
    p.rr(28, 208, 272, 290, 10, '#24365F')
    p.text(42, 230, '内环　逆时针　1 号线', 17, '#CFE3F7', an='lm'); p.text(42, 266, '外环　顺时针　2 号线', 17, '#F9D3DF', an='lm')
    x0, x1, y0, y1, r = 380, 1150, 106, 216, 55
    q = [(x0 + r, y1), (x1 - r, y1)] + [(x1 - r + math.sin(t * math.pi / 12) * r, (y0 + y1) / 2 + math.cos(t * math.pi / 12) * r) for t in range(13)] + [(x1 - r, y0), (x0 + r, y0)] + \
        [(x0 + r - math.sin(t * math.pi / 12) * r, (y0 + y1) / 2 - math.cos(t * math.pi / 12) * r) for t in range(13)]
    p.line(q + [q[0], q[1]], '#CFE3F5', 26); p.line(q + [q[0], q[1]], LINE, 15)
    p.text(765, 150, '镜原环线', 25, LINE, sp=6); p.text(765, 178, '绕行一周约 34 分钟', 17, '#6C7FA6')
    n = 6
    for i, (a, b) in enumerate(STATIONS):
        bot = i < n
        k = (n - 1 - i) if bot else i - n
        x = x0 + r + 8 + (x1 - x0 - 2 * r - 16) * k / (n - 1)
        y = y1 if bot else y0
        me = i == 0
        if me:
            p.circ(x, y, 23, '#E56B96'); p.circ(x, y, 15, WHITE); p.circ(x, y, 8, '#E56B96')
        else:
            p.circ(x, y, 13, NAVY); p.circ(x, y, 9, WHITE)
        d = 1 if bot else -1
        p.text(x, y + d * (40 if me else 34), a, 29 if me else 23, '#D6477B' if me else INK)
        p.text(x, y + d * (66 if me else 57), b, 14, '#7F8DAE')
    p.rr(1196, 24, 1512, 296, 12, '#EAF3FB')
    p.rr(1196, 24, 1512, 70, 12, LINE); p.text(1354, 47, '车票价格（token）', 24, WHITE)
    for i, (a, b) in enumerate((('1–3 站', '180'), ('4–6 站', '240'), ('7 站以上', '300'), ('环线一日券', '600'))):
        y = 100 + i * 50
        if i % 2 == 0:
            p.rect(1206, y - 24, 1502, y + 24, '#FFFFFF')
        p.text(1220, y, a, 24, INK, an='lm'); p.text(1490, y, b, 28, '#D6477B', an='rm')
    return p


def station_board():
    p = Pic(1024, 384, WHITE)
    p.rect(0, 262, 1024, 330, LINE)
    p.poly([(28, 296), (58, 270), (58, 322)], WHITE); p.poly([(996, 296), (966, 270), (966, 322)], WHITE)
    p.rr(478, 262, 546, 330, 4, PINK)
    p.rr(56, 52, 178, 174, 18, WHITE, LINE, 9); p.text(117, 88, 'KL', 38, INK); p.text(117, 138, '01', 48, INK)
    p.text(512, 112, '镜 原', 124, INK); p.text(512, 212, 'Kagamihara', 38, '#5A6B92')
    p.text(76, 296, '数据湾', 38, WHITE, an='lm'); p.text(948, 296, '商店街口', 38, WHITE, an='rm')
    p.text(56, 356, 'Data Bay', 26, '#5A6B92', an='lm'); p.text(968, 356, 'Shotengai', 26, '#5A6B92', an='rm')
    p.sakura(884, 112, 44); p.sakura(954, 168, 25, rot=.4)
    return p


def way(t, en, icon=None, c=NAVY, w=416, h=88, ar=None, fg=WHITE, tag=None):
    p = Pic(w, h, c)
    p.rect(0, h - 6, w, h, tag or SKY)
    x = 18
    if ar is not None:
        arrow(p, x + 22, h / 2 - 3, 44, ar, tag or '#F7D567'); x += 58
    if icon:
        p.rr(x, 14, x + 56, 70, 10, WHITE); icon(p, x + 28, 41, 42, c, WHITE); x += 70
    p.text(x, 33, t, 34, fg, an='lm', fit=w - x - 12); p.text(x + 1, 65, en, 17, mix(fg, c, .25), 'b', an='lm', fit=w - x - 12)
    return p


def wc_icon(p, x, y, s, c, bg):
    for q, col, sk in ((-.24, '#5F9FDD', 0), (.24, '#EE9DB6', 1)):
        p.circ(x + q * s, y - .34 * s, .13 * s, col)
        if sk:
            p.poly([(x + q * s, y - .2 * s), (x + (q + .2) * s, y + .24 * s), (x + (q - .2) * s, y + .24 * s)], col)
        else:
            p.rr(x + (q - .14) * s, y - .2 * s, x + (q + .14) * s, y + .2 * s, .05 * s, col)
        p.rect(x + (q - .08) * s, y + .15 * s, x + (q + .08) * s, y + .48 * s, col)


def kiosk():
    p = Pic(1024, 120, '#FFFDF8')
    p.rect(0, 0, 1024, 16, MINT); p.rect(0, 104, 1024, 120, '#F6B7C9')
    ring_logo(p, 62, 60, 34, MINT, WHITE)
    p.text(116, 60, '小镜便利', 66, '#2C7E57', an='lm', sp=6); p.text(470, 62, 'MIRROR MART', 44, MINT, an='lm', sp=3)
    p.rr(866, 32, 1000, 88, 28, '#EF8674'); p.text(933, 59, '营业中', 32, WHITE)
    return p


def screen():
    p = Pic(768, 432)
    p.grad('#63B4F0', '#DDF4FF', (0, 0, 768, 250)); p.grad('#4FB6DD', '#2A86C6', (0, 250, 768, 432))
    p.cloud(130, 96, 40, WHITE, '#D3E6F8'); p.cloud(640, 66, 28, WHITE, '#D3E6F8')
    for i in range(16):
        p.line([(20 + i * 49, 268 + (i * 37) % 130), (62 + i * 49, 268 + (i * 37) % 130)], '#BFE9F7', 3)
    p.rays(548, 236, 230, 14, '#E9F8FF')
    p.circ(548, 236, 150, '#FFFFFF'); p.circ(548, 236, 138, '#FBE79A')
    for a, d, r in ((.3, 160, 15), (1.2, 176, 9), (2.5, 168, 18), (3.6, 172, 11), (4.6, 160, 14), (5.5, 174, 10)):
        p.circ(548 + math.cos(a) * d, 236 + math.sin(a) * d, r, '#FFFFFF'); p.circ(548 + math.cos(a) * d - r * .2, 236 + math.sin(a) * d - r * .2, r * .6, '#BFE9F7')
    bottle(p, 548, 62, 330, '#7FD0EC', WHITE, '海盐汽水')
    p.text(40, 150, '海盐汽水', 84, WHITE, an='lm', sw=5, sc='#2A6FB0'); p.text(44, 222, 'UMI SODA', 44, WHITE, an='lm', sw=4, sc='#2A6FB0', sp=3)
    p.rr(40, 268, 350, 326, 29, '#EF8674'); p.text(195, 296, '今天也要冒个泡！', 32, WHITE, fit=290)
    p.text(42, 388, '各便利店冷柜有售', 24, WHITE, an='lm')
    return p


def egg_sign():
    p = Pic(1024, 232, '#EF8E3C')
    p.rect(0, 0, 1024, 18, '#FBE7C6'); p.rect(0, 214, 1024, 232, '#C9603F')
    p.dots(46, 5, '#F39C4E', (0, 18, 1024, 214))
    egg(p, 136, 116, 88)
    p.text(250, 92, '太阳蛋', 104, '#FFF8E6', an='lm', sw=5, sc='#B84F34', sp=6)
    p.text(612, 80, '家庭餐厅', 62, '#FFF8E6', an='lm', sw=4, sc='#B84F34', sp=4)
    p.text(614, 150, 'SUNNY EGG DINER', 38, '#FBE79A', an='lm', sw=3, sc='#B84F34', fit=380)
    p.text(254, 176, '早上好，全天供应早餐', 30, '#FFF3DC', an='lm')
    return p


def egg_round():
    p = Pic(384, 384, '#EF8E3C')
    p.circ(192, 192, 186, '#FFF3DC'); p.circ(192, 192, 170, '#F39C4E')
    p.rays(192, 192, 168, 12, '#F6AC63'); egg(p, 192, 186, 122)
    return p


def egg_pole():
    p = Pic(256, 400, '#FFF6E4')
    p.rect(0, 0, 256, 250, '#EF8E3C'); p.rays(128, 118, 210, 14, '#F39C4E'); p.rect(0, 250, 256, 400, '#FFF6E4'); egg(p, 128, 110, 92)
    p.text(128, 222, '太阳蛋', 50, '#FFF8E6', sw=3, sc='#B84F34')
    p.text(128, 284, '家庭餐厅', 44, '#B84F34'); p.rr(24, 318, 232, 382, 14, '#C9603F'); p.text(128, 349, '7:00–24:00', 32, WHITE)
    return p


def shop(w, h, bg, fg, t, en, deco=None, stripe=None, kind='b', size=.5, sub=.22):
    p = Pic(w, h, bg)
    if stripe:
        p.rect(0, 0, w, h * .07, stripe); p.rect(0, h * .93, w, h, stripe)
    x = h * .22
    if deco:
        deco(p, x + h * .32, h * .5, h * .62); x += h * .86
    p.text(x, h * .40, t, h * size, fg, kind, an='lm', sp=h * .03, fit=w - x - h * .2)
    p.text(x + 2, h * .77, en, h * sub, mix(fg, bg, .2), an='lm', sp=h * .015, fit=w - x - h * .2)
    return p


def watch(p, x, y, s):
    p.rr(x - .22 * s, y - .5 * s, x + .22 * s, y + .5 * s, .08 * s, '#2C7E57'); p.rr(x - .34 * s, y - .32 * s, x + .34 * s, y + .32 * s, .12 * s, WHITE)
    p.rr(x - .26 * s, y - .24 * s, x + .26 * s, y + .24 * s, .07 * s, '#24493B')
    p.line([(x - .2 * s, y), (x - .08 * s, y), (x, y - .15 * s), (x + .07 * s, y + .13 * s), (x + .12 * s, y), (x + .2 * s, y)], '#8CF0BC', .05 * s)


def cup(p, x, y, s):
    p.cloud(x - .02 * s, y - .26 * s, .17 * s, '#FFF8EC')
    p.arc(x + .26 * s, y + .14 * s, .15 * s, -90, 90, '#FFF8EC', .06 * s); p.poly([(x - .34 * s, y - .02 * s), (x + .28 * s, y - .02 * s), (x + .18 * s, y + .4 * s), (x - .24 * s, y + .4 * s)], '#FFF8EC')
    p.rr(x - .4 * s, y + .4 * s, x + .34 * s, y + .47 * s, .03 * s, '#FFF8EC')


def bread(p, x, y, s):
    p.ell(x, y + .02 * s, .46 * s, .32 * s, '#B9733F'); p.ell(x, y - .03 * s, .45 * s, .29 * s, '#E3A560')
    for q in (-.22, 0, .22):
        p.line([(x + (q - .07) * s, y + .1 * s), (x + (q + .07) * s, y - .18 * s)], '#F6D7A4', .06 * s)


def info_i(p, x, y, s):
    p.circ(x, y, .46 * s, WHITE); p.circ(x, y - .22 * s, .08 * s, LINE); p.rr(x - .07 * s, y - .08 * s, x + .07 * s, y + .3 * s, .02 * s, LINE)


def senkawa(p, x, y, r, c, bg):
    """潜川百货的标记：圆里三道水。"""
    p.circ(x, y, r, c)
    for i in range(3):
        v = y + (i - 1) * r * .46
        p.line([(x - r * .62 + t * r * 1.24 / 16, v + math.sin(t / 16 * math.tau) * r * .13) for t in range(17)], bg, r * .16)


def blade():
    p = Pic(176, 1024, '#2E4372')
    p.rect(0, 0, 8, 1024, '#EBC765'); p.rect(168, 0, 176, 1024, '#EBC765')
    senkawa(p, 88, 104, 58, '#FFF8EC', '#2E4372')
    p.vtext(88, 200, '潜川百货', 128, '#FFF8EC', 's', 1.13)
    for i, t in enumerate(('食品 B1', '服饰 2–4F', '屋顶乐园')):
        p.rr(18, 808 + i * 66, 158, 862 + i * 66, 10, ('#F6B7C9', '#9CC8EE', '#F7D567')[i]); p.text(88, 834 + i * 66, t, 26, INK, fit=130)
    return p


def store_name():
    p = Pic(640, 112, '#FFF9EF')
    senkawa(p, 62, 56, 36, '#C2506F', '#FFF9EF'); p.text(116, 48, '潜川百货', 60, '#2E4372', 's', an='lm', sp=8); p.text(402, 52, 'SENKAWA', 40, '#C2506F', 's', an='lm', sp=2)
    p.text(118, 94, 'DEPARTMENT STORE · 10:00–20:00', 17, '#7F8DAE', an='lm', sp=1)
    return p


def bay(n):
    p = Pic(128, 128, '#2F7D5B')
    p.circ(64, 64, 54, WHITE); p.text(64, 62, str(n), 84, '#2F7D5B')
    return p


def busboard():
    p = Pic(512, 360, WHITE)
    p.rect(0, 0, 512, 66, '#2F7D5B'); bus_icon(p, 40, 32, 46, WHITE, '#2F7D5B'); p.text(76, 32, '市内巴士 时刻表', 34, WHITE, an='lm')
    for i, (a, b, c) in enumerate((('1', '樱花道 · 潜川学园', '#E56B96'), ('2', '河堤公园 · 运动区', '#4F9BDD'), ('3', '老街夜市 · 神社前', '#F19A4B'))):
        y = 92 + i * 62
        p.rr(16, y, 60, y + 48, 8, c); p.text(38, y + 23, a, 34, WHITE); p.text(74, y + 24, b, 28, INK, an='lm')
        p.text(496, y + 24, ('6 分', '12 分', '9 分')[i], 26, '#2F7D5B', an='rm'); p.line([(16, y + 55), (496, y + 55)], '#D9DCE4', 1.5)
    p.rr(16, 288, 496, 346, 8, '#FFF3D2'); p.text(256, 317, '凌晨 3:00–3:05 维护时刻，全线停运', 24, '#A55A20', fit=460)
    return p


def machine():
    p = Pic(256, 352, '#E4EAF3')
    p.rr(10, 10, 246, 190, 10, '#2B3557'); p.rr(18, 18, 238, 182, 6, '#E9F5FE')
    p.rect(18, 18, 238, 50, LINE); p.text(128, 34, '请选择目的地', 22, WHITE)
    for i in range(6):
        x, y = 28 + i % 3 * 70, 60 + i // 3 * 50
        p.rr(x, y, x + 62, y + 42, 6, ('#F6C6D6', '#CFE6F8', '#FBE79A')[i % 3]); p.text(x + 31, y + 20, ('180', '240', '300', '一日', '充值', '补票')[i], 20, INK)
    p.rr(28, 160, 228, 178, 5, '#3FBF7F'); p.text(128, 169, '刷终端付款', 14, WHITE)
    p.rr(18, 204, 116, 252, 6, '#C9D3E2'); p.rr(30, 222, 104, 230, 3, '#30344C'); p.text(67, 243, '车票出口', 12, INK)
    p.rr(140, 204, 238, 290, 10, '#3F6FB5'); p.arc(189, 252, 26, 200, 340, WHITE, 4); p.arc(189, 252, 16, 200, 340, WHITE, 4); p.circ(189, 252, 5, WHITE); p.text(189, 278, '终端', 14, WHITE)
    p.rr(18, 262, 116, 336, 6, '#AEB9CC'); p.rr(28, 290, 106, 326, 6, '#59627F'); p.text(67, 276, '找零口', 13, INK)
    p.rr(140, 302, 238, 336, 6, '#F7F4EE'); p.text(189, 319, '请呼叫站务员', 13, '#A55A20')
    return p


def fridge():
    p = Pic(512, 384, '#EAF6FF')
    rng = random.Random(7)
    cs = ('#7FD0EC', '#F6B7C9', '#F7D567', '#8ED9B5', '#EF8674', '#CDB8E8', '#FBF1E0', '#A97C58', '#5F9FDD')
    for r in range(4):
        y = r * 96
        p.rect(0, y + 84, 512, y + 96, '#A7B4CB'); p.rect(0, y + 84, 512, y + 88, '#D9E3F0')
        x = 6
        while x < 500:
            c = rng.choice(cs)
            for _ in range(rng.randint(2, 3)):
                if x > 486: break
                if r < 2:
                    p.rr(x + 6, y + 14, x + 16, y + 28, 2, mix(c, INK, .25)); p.rr(x, y + 24, x + 22, y + 84, 5, c)
                else:
                    p.rr(x, y + 36, x + 22, y + 84, 4, c); p.rect(x + 1, y + 36, x + 21, y + 40, '#E9EEF4')
                p.rect(x, y + 48, x + 22, y + 66, mix(c, WHITE, .72)); p.circ(x + 11, y + 57, 5, mix(c, INK, .18))
                x += 25
            x += 3
        for i in range(8):
            p.rr(10 + i * 64, y + 86, 44 + i * 64, y + 95, 2, '#FFFDF8'); p.text(27 + i * 64, y + 90.5, rng.choice(('120', '150', '180', '800')), 8, '#D6477B')
    return p


def glow(c):
    return Pic(32, 32, c)


def lightbox(kind):
    p = Pic(256, 360, WHITE)
    if kind == 'milk':
        p.grad('#FBDCE6', '#FFF6F0'); p.dots(44, 7, '#FFFFFF'); p.sakura(54, 60, 40); p.sakura(214, 116, 28, rot=.5)
        p.rr(76, 118, 180, 300, 10, WHITE); p.poly([(76, 128), (128, 84), (180, 128)], '#F6B7C9'); p.rect(76, 124, 180, 140, '#F6B7C9'); p.sakura(128, 206, 34); p.text(128, 268, '樱花牛乳', 24, '#C2506F')
        p.text(128, 334, '春天限定的一口', 26, '#C2506F')
    elif kind == 'roof':
        p.grad('#8CC6F4', '#E9F7FF'); p.cloud(60, 60, 20, WHITE, '#D3E6F8'); wheel(p, 128, 168, 88, '#EE9DB6', ('#F7D567', '#EE9DB6', '#8ED9B5', '#9CC8EE'))
        p.rect(0, 278, 256, 360, '#C2506F'); p.text(128, 306, '屋顶乐园 开放中', 27, WHITE, fit=236); p.text(128, 338, '潜川百货 屋顶', 18, '#FBE79A')
    elif kind == 'manner':
        p.rect(0, 0, 256, 360, '#FFF6D8'); p.rect(0, 0, 256, 70, '#F4B44B'); p.text(128, 36, '站内请慢行', 34, INK)
        bear(p, 128, 156, 46, '#D3A373', '#FBF1E0'); p.rr(24, 286, 232, 342, 10, WHITE, '#F4B44B', 3); p.text(128, 304, '列车还会再来，', 20, INK); p.text(128, 326, '你只有一个。', 20, INK)
    elif kind == 'maint':
        p.grad('#22305C', '#4B6CB0'); rng = random.Random(3)
        for _ in range(40): p.circ(rng.uniform(0, 256), rng.uniform(0, 200), rng.uniform(.6, 1.8), '#DCE8FF')
        p.circ(180, 78, 34, '#FBE79A'); p.circ(166, 70, 32, '#2C3E70')
        p.text(128, 146, '3:00', 74, '#8CF0BC'); p.text(128, 202, '维护时刻', 42, WHITE, sp=3)
        p.text(128, 244, '3:00–3:05 全线停运', 22, '#CFE3F7'); p.rr(24, 276, 232, 340, 10, '#8CF0BC'); p.text(128, 296, '夜深了，', 20, '#22305C'); p.text(128, 320, '请放下手机早点睡', 20, '#22305C')
    return p


GLOWS = (('g_white', '#FFFDF4'), ('g_warm', '#FFE9BC'), ('g_pink', '#F9B9CB'), ('g_sky', '#A9D6F7'), ('g_mint', '#7BE3B0'), ('g_gold', '#F7D27A'), ('g_red', '#F27C6E'), ('g_navy', '#2E4372'), ('g_orange', '#F5A34E'))


def signs(out):
    """车站用的招牌。"""
    a = Atlas(2048, 2048, bg='#2E4372')
    a.add('clock', clock()); a.add('routemap', routemap()); a.add('board', station_board())
    a.add('depart', led(1024, 256, [('发车时刻', 13, 8, '#FFFFFF', 4, 'lm'), ('方向', 11, 8, '#9CC8EE', 82, 'lm'), ('种别', 11, 8, '#9CC8EE', 178, 'lm'), ('站台', 11, 8, '#9CC8EE', 222, 'lm'),
        ('10:24', 15, 25, '#8CF0BC', 4, 'lm'), ('内环 河堤公园', 13, 25, '#FFC45A', 82, 'lm'), ('各停', 13, 25, '#FFC45A', 178, 'lm'), ('1', 15, 25, '#FFFFFF', 230, 'lm'),
        ('10:27', 15, 41, '#8CF0BC', 4, 'lm'), ('外环 潜川学园', 13, 41, '#FFC45A', 82, 'lm'), ('各停', 13, 41, '#FFC45A', 178, 'lm'), ('2', 15, 41, '#FFFFFF', 230, 'lm'),
        ('维护时刻 3:00–3:05 全线停运', 12, 56, '#FF8E7A', 128, 'mm')]))
    a.add('led_maint', led(1024, 128, [('维护时刻 3:00–3:05 全线停运', 18, 15, '#FFC45A', 128, 'mm')]))
    a.add('led_next', led(1024, 128, [('10:24', 18, 15, '#8CF0BC', 5, 'lm'), ('内环 河堤公园 方面', 16, 15, '#FFC45A', 66, 'lm'), ('各停', 16, 15, '#FFFFFF', 212, 'lm')]))
    a.add('w_gate', way('检票口', 'Ticket Gates', train_icon)); a.add('w_ticket', way('售票处', 'Tickets')); a.add('w_exit', way('出口 站前广场', 'Exit · Station Plaza', ar=math.pi, c='#D79A1E', tag='#FFF3D2'))
    a.add('w_wc', way('洗手间', 'Restrooms', wc_icon)); a.add('w_inner', way('1 号线 内环', 'Inner Loop · Riverside', train_icon, tag=LINE)); a.add('w_outer', way('2 号线 外环', 'Outer Loop · Academy', train_icon, tag='#EE9DB6'))
    a.add('w_office', way('综合窗口', 'Station Office')); a.add('w_bus', way('公交站台', 'Bus Stops', bus_icon, c='#2F7D5B', tag='#8ED9B5')); a.add('w_taxi', way('出租车候车处', 'Taxi Stand', taxi_icon, c='#D79A1E', tag='#FFF3D2'))
    a.add('w_wait', way('候车室', 'Waiting Room')); a.add('w_north', way('镜原站 北口', 'Kagamihara Sta. North Gate', train_icon, w=640))
    a.add('w_lift', way('无障碍电梯', 'Elevator')); a.add('w_lost', way('失物招领', 'Lost & Found')); a.add('w_locker', way('寄存柜', 'Coin Lockers'))
    a.add('kiosk', kiosk()); a.add('busboard', busboard()); a.add('machine', machine()); a.add('fridge', fridge())
    a.add('bakery', shop(768, 112, '#FFF3DC', '#93562F', '车票面包房', 'TICKET BAKERY · 每日现烤', bread, '#E3A560'))
    a.add('info', shop(768, 112, LINE, WHITE, '镜原观光咨询处', 'TOURIST INFORMATION', info_i, '#2E6FB0'))
    for i in (1, 2, 3):
        a.add('bay%d' % i, bay(i))
    q = Pic(256, 256, '#F4B44B'); q.rr(10, 10, 246, 246, 26, '#FFF6E0'); taxi_icon(q, 128, 104, 150, '#C67A16', '#FFF6E0'); q.text(128, 204, '出租车', 52, '#8A5210'); a.add('taxi', q)
    q = Pic(128, 192, '#2B3557'); q.circ(64, 60, 40, '#3FBF7F'); arrow(q, 64, 60, 50, 0, WHITE); q.rr(14, 118, 114, 178, 10, '#4F9BDD'); q.arc(64, 160, 26, 210, 330, WHITE, 5); q.arc(64, 160, 14, 210, 330, WHITE, 5); a.add('reader', q)
    for k in ('milk', 'roof', 'manner', 'maint'):
        a.add('lb_' + k, lightbox(k))
    for n, c in GLOWS:
        a.add(n, glow(c))
    c = a.pack(out)
    print('  sign 图集占用 %.0f%%' % (a.used * 100))
    return c


def shops(out):
    """百货、办公楼、餐厅用的招牌。"""
    a = Atlas(2048, 1024, bg='#2E4372')
    a.add('screen', screen()); a.add('egg_sign', egg_sign()); a.add('egg_round', egg_round()); a.add('egg_pole', egg_pole())
    a.add('care', shop(960, 128, '#F2FBF6', '#2C7E57', '终端服务中心', 'TERMINAL CARE CENTER · 保养 · 充值 · 维修', watch, MINT))
    a.add('coffee', shop(640, 128, '#6B4A42', '#FFF8EC', '豆与云', 'BEAN & CLOUD COFFEE', cup, None, 's'))
    a.add('tower', shop(768, 96, '#F7F8FB', NAVY, '镜原站前大厦', 'KAGAMIHARA EKIMAE BUILDING', lambda p, x, y, s: ring_logo(p, x, y, s * .5, NAVY, WHITE), None, 'b', .46, .2))
    for i, (t, e, c) in enumerate((('青空会计事务所', 'AOZORA ACCOUNTING', '#5F9FDD'), ('云朵设计', 'KUMO DESIGN', '#EE9DB6'), ('晨星补习班', 'MORNING STAR', '#F4B44B'), ('回声录音棚', 'ECHO STUDIO', '#9B86CE'))):
        a.add('of%d' % i, shop(384, 80, WHITE, INK, t, e, None, c, 'b', .42, .2))
    a.add('blade', blade().out().resize((174, 1012), Image.LANCZOS)); a.add('store', store_name())
    q = Pic(128, 128, LINE); q.rr(6, 6, 122, 122, 16, WHITE); q.rr(12, 12, 116, 116, 12, LINE); q.text(64, 61, 'P', 92, WHITE); a.add('park', q)
    q = Pic(256, 96, '#EF8674'); q.text(128, 34, '营业中', 42, WHITE); q.text(128, 74, 'OPEN', 24, '#FFF3DC', sp=4); a.add('open', q)
    for n, c in GLOWS:
        a.add(n.replace('g_', 'G_'), glow(c))
    c = a.pack(out)
    print('  shop 图集占用 %.0f%%' % (a.used * 100))
    return c


# ---------------------------------------------------------------- 印刷品
def petals(p, n, seed, r=(8, 18), cs=('#F7BDD0', '#FFFFFF', '#F9D3DF')):
    rng = random.Random(seed)
    for _ in range(n):
        p.petal(rng.uniform(0, p.w), rng.uniform(0, p.h), rng.uniform(*r), rng.uniform(0, math.tau), rng.choice(cs))


def branch(p, x, y, L, a, seed, r=20):
    rng = random.Random(seed)
    pts = [(x, y)]
    for i in range(7):
        a += rng.uniform(-.22, .22)
        pts.append((pts[-1][0] + math.cos(a) * L / 7, pts[-1][1] + math.sin(a) * L / 7))
    for i in range(7):
        p.line(pts[i:i + 2], '#8B5E50', 9 - i)
    for i, (u, v) in enumerate(pts[1:]):
        for _ in range(4):
            p.sakura(u + rng.uniform(-1.5, 1.5) * r, v + rng.uniform(-1.3, 1.3) * r, r * rng.uniform(.7, 1.1), rot=rng.uniform(0, 1.2))


def banner(k):
    p = Pic(256, 1024)
    if k == 1:
        p.grad('#F9CBDA', '#FFF4F4'); p.circ(128, 560, 190, '#FFFFFF'); p.circ(128, 560, 176, '#FBDDE6')
        petals(p, 26, 5); branch(p, -10, 330, 300, .1, 6, 24); branch(p, 270, 800, 290, math.pi + .15, 9, 24)
        p.vtext(128, 40, '春之祭典', 78, '#C2506F', 's', 1.04); dress(p, 88, 430, 250, '#EE9DB6', '#FFF1F5'); dress(p, 176, 470, 230, '#8CC6F4', '#FFFFFF')
        p.rect(0, 880, 256, 1024, '#C2506F'); p.text(128, 922, '4.1 – 4.30', 46, WHITE); p.text(128, 976, '全馆满 3,000 减 300', 22, '#FFF1F5', fit=236)
    elif k == 2:
        p.grad('#5F9FDD', '#CDE8FA'); p.cloud(70, 330, 40, WHITE, '#B9D5F0'); p.cloud(200, 480, 34, WHITE, '#B9D5F0')
        p.vtext(78, 44, '开学季', 92, WHITE, 'b', 1.05, 5, '#34497A'); p.vtext(196, 110, '新生活应援', 44, '#FFF3D2', 'b', 1.1, 3, '#34497A')
        p.rr(48, 560, 208, 760, 44, '#34497A'); p.rr(62, 640, 194, 746, 18, '#4A62B8'); p.arc(128, 560, 34, 180, 360, '#34497A', 12); p.rr(112, 632, 144, 660, 4, '#EBC765'); p.sakura(128, 604, 20)
        p.rr(24, 770, 128, 862, 6, '#F6B7C9'); p.rr(132, 786, 236, 862, 6, '#F7D567'); p.rect(34, 780, 40, 862, WHITE); p.rect(142, 796, 148, 862, WHITE)
        p.rect(0, 880, 256, 1024, '#34497A'); p.text(128, 922, '文具 · 校服', 40, WHITE); p.text(128, 976, '3F 学生专区', 28, '#F7D567')
    elif k == 3:
        p.rect(0, 0, 256, 1024, '#2E4372'); p.waves(0, 640, 256, 1024, 32, '#5F7FBE', '#2E4372'); p.circ(128, 410, 104, '#EBC765'); p.circ(128, 410, 92, '#2E4372'); p.text(128, 398, '60', 104, '#EBC765', 's'); p.text(128, 462, '周年', 32, '#FFF8EC', 's')
        p.vtext(128, 34, '感谢祭', 84, '#FFF8EC', 's', 1.06); senkawa(p, 128, 596, 46, '#FFF8EC', '#2E4372')
        p.rect(0, 860, 256, 1024, '#EBC765'); p.text(128, 906, '潜川百货', 46, '#2E4372', 's'); p.text(128, 962, 'SINCE 1966', 28, '#2E4372', 's', sp=2)
    else:
        p.grad('#FBE79A', '#FFF8E6'); p.rays(128, 520, 620, 18, '#FDEFB8'); wheel(p, 128, 520, 104, '#E56B96', ('#9CC8EE', '#EF8674', '#8ED9B5', '#CDB8E8'))
        p.vtext(128, 40, '屋顶乐园', 78, '#D6477B', 'b', 1.04, 5, WHITE); p.cloud(50, 720, 24, WHITE); p.cloud(212, 760, 20, WHITE)
        p.rect(0, 830, 256, 1024, '#D6477B'); p.text(128, 884, '摩天轮', 52, WHITE); p.text(128, 940, '每日 11:00 起', 28, '#FFF1F5'); p.text(128, 986, '学生证半价', 28, '#FBE79A')
    return p


def citymap():
    W, H = 1024, 704
    p = Pic(W, H, '#F9F3E7')
    p.rect(0, 0, W, 74, NAVY); ring_logo(p, 42, 37, 25); p.text(82, 36, '镜原市 城市导览图', 40, WHITE, an='lm', sp=2); p.text(1004, 38, 'KAGAMIHARA CITY GUIDE', 21, '#CFE3F7', an='rm')
    X0, Y0, S, G = 56, 128, 156, 18
    def cell(i, j): return X0 + i * (S + G), Y0 + j * (S + G)
    p.poly(smooth([(0, 74), (640, 74), (640, 108), (520, 126), (390, 112), (250, 130), (110, 112), (0, 134)], 5), '#A9CF8E')
    for i in range(9): p.poly([(20 + i * 70, 118), (62 + i * 70, 78), (104 + i * 70, 118)], ('#8CBF7E', '#9CCB8A')[i % 2])
    p.poly([(604, 74), (690, 74), (704, 300), (690, 520), (706, 704), (612, 704), (600, 460), (610, 260)], '#8CCDEB')
    for i in range(9): p.line([(626 + (i % 3) * 18, 150 + i * 48), (652 + (i % 3) * 18, 150 + i * 48)], '#DDF3FC', 3)
    p.poly([(0, 672), (706, 672), (706, 704), (0, 704)], '#8CCDEB')
    p.rect(X0 - 14, Y0 - 12, X0 + 3 * S + 2 * G + 12, Y0 + 3 * S + 2 * G + 8, '#D5D9E4')
    for k in (1, 2):
        x = X0 + k * (S + G) - G / 2
        p.line([(x, Y0 + (S if k == 1 else S)), (x, Y0 + 3 * S + 2 * G)], WHITE, 2)
        y = Y0 + k * (S + G) - G / 2
        p.line([(X0 - 10, y), (X0 + 3 * S + 2 * G + 8, y)], WHITE, 2)
    cs = (('#CFE3B4', '#F9E3C9', '#CFE3B4'), ('#F3E4D2', '#FBDDE6', '#C6E2A8'), ('#F9D9C0', '#FBE7C6', '#DCEBF8'))
    nm = (('神社后山', '教学区', '运动区'), ('住宅区', '樱花道', '河堤公园'), ('老街夜市', '站前商店街', '镜原站'))
    for j in range(3):
        for i in range(3):
            x, y = cell(i, j)
            p.rr(x, y, x + S, y + S, 12, cs[j][i])
            c = x + S / 2
            if (i, j) == (0, 0): torii(p, c, y + 66, 62); tree(p, x + 28, y + 60, 18, '#6FAF6B'); tree(p, x + 128, y + 66, 16, '#7DBB74')
            if (i, j) == (1, 0): building(p, c, y + 100, 108, 58, WHITE, '#34497A', 6, 3); p.rect(c - 12, y + 24, c + 12, y + 44, WHITE); p.poly([(c - 16, y + 26), (c, y + 10), (c + 16, y + 26)], '#34497A')
            if (i, j) == (2, 0): p.rr(x + 22, y + 28, x + 134, y + 98, 35, '#E29A7C'); p.rr(x + 38, y + 42, x + 118, y + 84, 21, '#9CCB6B')
            if (i, j) == (0, 1):
                for q, col in ((-42, '#CF6F58'), (0, '#5F7FBE'), (42, '#6FAF8B')): p.rect(c + q - 16, y + 66, c + q + 16, y + 98, WHITE); p.poly([(c + q - 21, y + 67), (c + q, y + 44), (c + q + 21, y + 67)], col)
            if (i, j) == (1, 1):
                p.rect(c - 9, y + 12, c + 9, y + 104, '#F3EDE6')
                for q in range(4): tree(p, c - 34, y + 30 + q * 21, 13, '#F4AFC5'); tree(p, c + 34, y + 30 + q * 21, 13, '#F4AFC5')
            if (i, j) == (2, 1): tree(p, x + 40, y + 48, 20, '#7DBB74'); tree(p, x + 74, y + 62, 17, '#F4AFC5'); p.line([(x + 16, y + 100), (x + 90, y + 88), (x + 148, y + 60)], '#F3EDE6', 8); p.ell(x + 116, y + 34, 22, 13, '#8CCDEB')
            if (i, j) == (0, 2):
                p.line([(x + 14, y + 40), (c, y + 54), (x + 142, y + 40)], '#93664C', 2.5)
                for q in range(5): p.ell(x + 24 + q * 27, y + 56 + (4 if q % 2 else 0) + (5 if q == 2 else 0), 9, 12, '#DE5B5B')
                p.rect(x + 28, y + 80, x + 128, y + 102, '#C99A72'); p.poly([(x + 18, y + 82), (x + 30, y + 70), (x + 126, y + 70), (x + 138, y + 82)], '#6B4A42')
            if (i, j) == (1, 2):
                for q, col in ((-46, '#EE9DB6'), (0, '#7FC6A4'), (46, '#F4B44B')):
                    p.rect(c + q - 19, y + 44, c + q + 19, y + 100, WHITE)
                    for t in range(4): p.rect(c + q - 21 + t * 10.5, y + 52, c + q - 21 + t * 10.5 + 5.3, y + 66, col)
                    p.rect(c + q - 11, y + 74, c + q + 11, y + 92, '#BFE0F5')
            if (i, j) == (2, 2):
                p.rr(x + 16, y + 62, x + 140, y + 100, 5, '#EAF3FB'); p.poly(smooth([(c - 30, y + 64), (c - 22, y + 36), (c, y + 24), (c + 22, y + 36), (c + 30, y + 64)], 4), WHITE); p.circ(c, y + 50, 14, NAVY); p.circ(c, y + 50, 11, WHITE); p.line([(c, y + 50), (c, y + 42)], NAVY, 2); p.line([(c, y + 50), (c + 6, y + 50)], NAVY, 2)
                p.circ(x + 34, y + 30, 11, '#AEBBD6'); p.circ(x + 34, y + 29, 7, cs[j][i])
            p.text(c, y + 130, nm[j][i], 27, INK)
    y = Y0 + 3 * S + 2 * G + 18
    p.line([(X0 - 16, y), (690, y)], '#5A6482', 7); p.line([(X0 - 16, y), (690, y)], WHITE, 3)
    x, y = cell(2, 2)
    p.poly([(x + 138, y + 58), (x + 124, y + 32), (x + 152, y + 32)], '#E5484D'); p.circ(x + 138, y + 24, 18, '#E5484D'); p.circ(x + 138, y + 24, 7, WHITE)
    p.rr(x + 163, y + 5, x + 263, y + 43, 8, '#E5484D'); p.text(x + 213, y + 23, '您在此处', 23, WHITE)
    p.text(656, 420, '镜', 24, WHITE, 's'); p.text(658, 448, '川', 24, WHITE, 's'); p.text(300, 688, '镜原湾', 20, WHITE, 's', sp=8)
    p.rr(728, 92, 1004, 684, 14, WHITE)
    p.text(866, 118, '推荐去处', 28, INK)
    for i, (a, b, c) in enumerate((('镜原之镜', '站前广场 · 步行 1 分钟', '#AEBBD6'), ('潜川百货 屋顶乐园', '站前广场 · 步行 2 分钟', '#E56B96'), ('樱花道', '向北 5 分钟', '#F4AFC5'), ('镜川亲水台阶', '河堤公园 · 7 分钟', '#5F9FDD'), ('老街夜市', '17:00 起点灯', '#DE5B5B'), ('后山神社', '看日出的好地方', '#4F9A62'), ('潜川学园', '参观请先到保安室登记', '#34497A'))):
        y = 152 + i * 61
        p.circ(754, y + 20, 14, c); p.text(754, y + 19, str(i + 1), 18, WHITE); p.text(780, y + 10, a, 22, INK, an='lm', fit=214); p.text(780, y + 36, b, 16, '#7F8DAE', an='lm', fit=214)
        p.line([(746, y + 54), (988, y + 54)], '#E8E3DA', 1.4)
    p.rr(744, 588, 988, 670, 10, '#E9F5EE'); p.text(866, 611, '凌晨 3:00–3:05 维护时刻', 19, '#2C7E57', fit=230); p.text(866, 645, '导航与叫车服务会短暂离线', 16, '#2C7E57', fit=230)
    arrow(p, 40, 650, 40, 0, NAVY); p.text(40, 616, '北', 22, NAVY)
    return p


def poster(k):
    p = Pic(256, 360, WHITE)
    if k == 'coexist':
        p.grad('#DDF3E8', '#FFFFFF'); p.rect(0, 0, 256, 74, '#2C7E57'); p.text(128, 28, '共生计划 第一期', 29, WHITE, fit=236); p.text(128, 58, 'COEXISTENCE PROGRAM', 14, '#BFEBD4', sp=1)
        p.circ(98, 176, 62, '#F6C6D6'); p.circ(158, 176, 62, '#9CC8EE'); q = Pic(256, 360); p.ell(128, 176, 30, 52, '#CDB8E8'); p.text(82, 176, '人', 44, WHITE); p.text(174, 176, 'AI', 40, WHITE)
        p.text(128, 268, 'AI 同学，今天也一起上课', 20, INK, fit=236); p.text(128, 298, '潜川学园 开放日 4 月 12 日', 17, '#5A6B92', fit=236); p.rr(48, 320, 208, 348, 14, MINT); p.text(128, 333, '欢迎参观', 18, WHITE)
    elif k == 'sakura':
        p.grad('#A9D6F7', '#FDEFF3'); p.poly([(100, 360), (156, 360), (134, 190), (122, 190)], '#F3EDE6')
        for i in range(6): tree(p, 62 - i * 4 + i * i, 310 - i * 24, 46 - i * 6, '#F4AFC5'); tree(p, 194 + i * 4 - i * i, 310 - i * 24, 46 - i * 6, '#F7BDD0')
        petals(p, 18, 8, (5, 10)); p.text(128, 44, '樱花道', 64, '#C2506F', 's', sw=4, sc=WHITE); p.text(128, 94, '镜原 春日散步', 24, INK, sw=2, sc=WHITE)
    elif k == 'firework':
        p.grad('#1F2B55', '#46589E')
        for x, y, r, c in ((82, 110, 62, '#F6B7C9'), (186, 150, 48, '#FBE79A'), (120, 214, 36, '#8CF0BC')):
            for i in range(18):
                a = math.tau * i / 18; p.line([(x + math.cos(a) * r * .3, y + math.sin(a) * r * .3), (x + math.cos(a) * r, y + math.sin(a) * r)], c, 3); p.circ(x + math.cos(a) * r, y + math.sin(a) * r, 3.4, WHITE)
        p.rect(0, 268, 256, 360, '#18224A'); p.text(128, 294, '镜川花火大会', 32, WHITE, 's', fit=236); p.text(128, 334, '8 月 8 日 19:30', 24, '#FBE79A')
    elif k == 'soda':
        p.grad('#7FD0EC', '#E9F8FF'); p.rays(128, 200, 260, 16, '#A5DEF2'); bottle(p, 128, 92, 236, '#5BBDE0', WHITE, '海盐汽水'); p.text(128, 44, '咕嘟！', 58, WHITE, sw=4, sc='#2A6FB0')
    elif k == 'read':
        p.rect(0, 0, 256, 360, '#F6EBD8'); p.rect(0, 0, 256, 96, '#C77B4B'); p.text(128, 36, '纸质书的味道', 32, '#FFF8EC', 's', fit=236); p.text(128, 72, '旧书市集', 22, '#FBE7C6', 's')
        for i, c in enumerate(('#5F9FDD', '#EE9DB6', '#F7D567', '#8ED9B5', '#C77B4B')): p.rr(58 + i * 4, 292 - i * 32, 206 - i * 6, 320 - i * 32, 4, c); p.rect(70 + i * 4, 300 - i * 32, 76 + i * 4, 312 - i * 32, WHITE)
        p.text(128, 342, '4 月 23 日 商店街', 19, '#7A5142')
    elif k == 'lost':
        p.rect(0, 0, 256, 360, '#EAF3FB'); p.rect(0, 0, 256, 66, LINE); p.text(128, 33, '寻找主人', 38, WHITE)
        p.rr(70, 96, 186, 226, 10, WHITE, '#B7BDCB', 3); p.poly([(128, 118), (96, 170), (160, 170)], '#EE9DB6'); p.line([(128, 118), (128, 206)], '#93664C', 5); p.arc(120, 206, 8, 0, 180, '#93664C', 5)
        p.text(128, 254, '粉色雨伞，在长椅上等你', 19, INK, fit=236); p.text(128, 288, '失物招领处', 24, '#2E6FB0'); p.text(128, 320, '请到综合窗口', 18, '#5A6B92')
    return p


def backdrop(k):
    p = Pic(512, 320)
    if k == 'spring':
        p.grad('#BFE3F8', '#FDEFF3'); p.cloud(360, 80, 30, WHITE); branch(p, -10, 60, 330, .25, 12, 26); branch(p, 520, 30, 260, 2.8, 13, 24); petals(p, 16, 14, (7, 13)); p.text(256, 262, 'SPRING', 78, WHITE, 's', sp=10)
    elif k == 'bags':
        p.rect(0, 0, 512, 320, '#F3E4D2'); p.dots(64, 14, '#FBF1E0'); p.circ(256, 160, 118, '#EE9DB6'); p.circ(256, 160, 106, '#FBE1E8'); p.text(256, 158, '新作', 78, '#C2506F', 's')
    elif k == 'school':
        p.rect(0, 0, 512, 320, '#3F6B5C'); p.rect(0, 0, 512, 12, '#C99A72'); p.rect(0, 308, 512, 320, '#C99A72')
        p.text(256, 112, '新学期', 86, '#F4F0EA', 'b', sp=10); p.line([(120, 172), (392, 172)], '#F6C6D6', 4); p.text(256, 222, '你好，新同学！', 40, '#FBE79A'); p.sakura(70, 80, 30); p.sakura(444, 238, 34, rot=.4)
    elif k == 'gift':
        for i in range(8): p.rect(i * 64, 0, i * 64 + 32, 320, '#F9D9E3'); p.rect(i * 64 + 32, 0, i * 64 + 64, 320, '#FFF4F6')
        p.circ(256, 156, 108, WHITE); p.text(256, 136, '甜点', 70, '#C2506F', 's'); p.text(256, 204, 'SWEETS B1', 28, '#C2506F', sp=2)
    elif k == 'toy':
        p.grad('#8CC6F4', '#D9F0FC'); p.cloud(100, 90, 34, WHITE, '#C6E0F5'); p.cloud(400, 60, 28, WHITE, '#C6E0F5'); wheel(p, 256, 150, 92, '#FFFFFF', ('#F7D567', '#EE9DB6', '#8ED9B5')); p.poly([(0, 320), (0, 262), (130, 236), (280, 268), (430, 234), (512, 258), (512, 320)], '#9CCB6B')
    elif k == 'trip':
        p.grad('#7FC4F2', '#FFF0DA', (0, 0, 512, 210)); p.grad('#58B7DB', '#9FE0EC', (0, 196, 512, 320)); p.circ(388, 92, 44, '#FFF3C4'); p.poly([(0, 210), (92, 150), (150, 196), (190, 178), (240, 210)], '#8FA6D8'); p.rect(300, 120, 316, 198, WHITE); p.rect(300, 140, 316, 156, '#EF8674'); p.poly([(296, 120), (320, 120), (308, 104)], '#EF8674')
        p.text(170, 80, '去看海', 66, WHITE, 's', sw=4, sc='#3F6FB5')
    elif k == 'hall':
        p.grad('#FFF1D8', '#F6E0C4'); p.rect(0, 250, 512, 320, '#EAD3B8')
        for i in range(5): p.rr(18 + i * 100, 60, 90 + i * 100, 246, 6, '#FFF9EE'); p.rect(26 + i * 100, 78, 82 + i * 100, 84, '#DDB569'); [p.rr(30 + i * 100 + j * 18, 100 + q * 48, 42 + i * 100 + j * 18, 134 + q * 48, 2, ('#EE9DB6', '#9CC8EE', '#F7D567', '#8ED9B5', '#CDB8E8')[(i + j + q) % 5]) for j in range(3) for q in range(3)]
        for i in range(6): p.circ(46 + i * 84, 30, 13, '#FFFDF2')
        p.rect(0, 246, 512, 254, '#DDB569')
    return p


def goods(k):
    rng = random.Random({'snack': 1, 'food': 2, 'mag': 3}[k])
    cs = ('#EF8674', '#F7D567', '#8ED9B5', '#9CC8EE', '#EE9DB6', '#CDB8E8', '#F4B44B', '#5BB5B5', '#FBF1E0', '#C96A55')
    p = Pic(512, 256 if k != 'mag' else 160, '#F7F2EA')
    if k == 'mag':
        for r in range(2):
            for i in range(10):
                x, y, c = 4 + i * 51, 6 + r * 78, rng.choice(cs)
                p.rect(x, y, x + 47, y + 66, c); p.rect(x + 3, y + 4, x + 44, y + 16, mix(c, WHITE, .75)); p.text(x + 23, y + 10, rng.choice(('春日', '料理', '旅行', '星座', '摄影', '电车', '编程', '猫')), 10, INK)
                p.circ(x + 24, y + 42, 14, mix(c, WHITE, .45)); p.circ(x + 24, y + 38, 7, mix(c, INK, .25)); p.rect(x + 3, y + 58, x + 30, y + 61, WHITE)
            p.rect(0, 72 + r * 78, 512, 82 + r * 78, '#B98A63'); p.rect(0, 72 + r * 78, 512, 75 + r * 78, '#E0B285')
        return p
    H = 256
    n = 4 if k == 'snack' else 3
    for r in range(n):
        y0, h = r * H / n, H / n
        p.rect(0, y0, 512, y0 + h, '#EFE6DA'); x = 4
        while x < 500:
            c = rng.choice(cs); w = rng.choice((24, 28, 34)) if k == 'snack' else rng.choice((38, 46))
            for _ in range(rng.randint(2, 4) if k == 'snack' else 2):
                if x + w > 510: break
                t = y0 + h - 10
                if k == 'snack':
                    g = h * rng.uniform(.62, .7)
                    p.rr(x, t - g, x + w - 2, t, 3, c); p.rect(x, t - g, x + w - 2, t - g + 3, mix(c, INK, .15)); p.ell(x + w / 2 - 1, t - g * .42, w * .34, g * .22, mix(c, WHITE, .7)); p.rect(x + 4, t - g + 8, x + w - 6, t - g + 13, WHITE)
                elif r == 0:
                    p.poly([(x, t), (x + w - 3, t), (x + w / 2, t - 40)], '#FFFDF8'); p.rect(x + w / 2 - 8, t - 16, x + w / 2 + 6, t, '#34463F'); p.circ(x + w / 2, t - 24, 4, c)
                elif r == 1:
                    p.rr(x, t - 26, x + w - 3, t, 5, '#30344C'); p.rr(x + 3, t - 23, x + w * .55, t - 3, 3, '#FFFDF8'); p.rr(x + w * .58, t - 23, x + w - 6, t - 13, 3, c); p.rr(x + w * .58, t - 11, x + w - 6, t - 3, 3, '#86C266'); p.circ(x + w * .28, t - 13, 3, '#DE5B5B')
                else:
                    p.rr(x, t - 30, x + w - 3, t, 13, '#E3A560'); p.rr(x + 4, t - 28, x + w - 8, t - 18, 8, '#F3CB92'); p.rect(x + w * .3, t - 12, x + w * .65, t - 3, mix(c, WHITE, .5))
                x += w
            x += 4
        p.rect(0, y0 + h - 10, 512, y0 + h, '#D3A373'); p.rect(0, y0 + h - 10, 512, y0 + h - 7, '#F0CFA5')
        for i in range(9): p.rr(8 + i * 57, y0 + h - 9, 40 + i * 57, y0 + h - 1, 1, WHITE); p.text(24 + i * 57, y0 + h - 5, rng.choice(('300', '500', '600', '800', '1,200')), 7.5, '#D6477B')
    return p


def flag(k):
    p = Pic(128, 352, ('#F6C6D6', '#5F9FDD', '#3FBF7F')[k])
    p.rect(0, 0, 128, 10, WHITE)
    if k == 0:
        petals(p, 9, 21, (9, 15), ('#FFFFFF', '#F9D9E3')); p.vtext(64, 30, '镜原之春', 58, '#B53F66', 's', 1.08, 3, WHITE); p.sakura(64, 310, 26, '#FFFFFF')
    elif k == 1:
        p.vtext(64, 28, '欢迎来到镜原', 40, WHITE, 'b', 1.1); ring_logo(p, 64, 316, 24)
    else:
        p.vtext(64, 28, '春日市集', 56, WHITE, 'b', 1.08); p.rr(10, 290, 118, 334, 8, WHITE); p.text(64, 311, '每周六', 26, '#2C7E57')
    return p


def billboard(k):
    p = Pic(640, 256)
    if k == 0:
        p.grad('#8CC6F4', '#EAF7FF'); p.poly([(0, 256), (0, 190), (200, 150), (420, 196), (640, 160), (640, 256)], '#9CCB6B')
        for i in range(8): tree(p, 380 + i * 34, 176 + (i % 3) * 14, 30, ('#F4AFC5', '#F7BDD0')[i % 2])
        p.text(28, 74, '下一站，春天。', 62, WHITE, an='lm', sw=4, sc='#3F6FB5'); p.text(32, 136, '镜原环线 一日券 600 token', 27, INK, an='lm'); train_icon(p, 588, 62, 62, '#4F9BDD', WHITE)
    elif k == 1:
        p.rect(0, 0, 640, 256, '#F2FBF6'); p.rect(0, 0, 18, 256, MINT); watch(p, 110, 128, 150)
        p.text(210, 82, '你的 AI 同学也需要保养', 38, '#2C7E57', an='lm', fit=410); p.text(212, 140, '终端服务中心 · 站前大厦 1F', 26, INK, an='lm', fit=400); p.rr(210, 176, 420, 224, 24, MINT); p.text(315, 199, '免费检测', 28, WHITE)
    elif k == 2:
        p.rect(0, 0, 640, 256, '#EF8E3C'); p.rays(120, 128, 400, 20, '#F39C4E'); egg(p, 122, 128, 100); p.text(260, 88, '早上好！', 74, '#FFF8E6', an='lm', sw=5, sc='#B84F34'); p.text(262, 168, '太阳蛋早餐 480 起', 38, '#FFF8E6', an='lm', fit=360); p.text(262, 216, '站前广场西侧', 24, '#FFE9C9', an='lm')
    return p


def prints(out):
    a = Atlas(2048, 2048)
    a.add('map', citymap())
    for k in ('coexist', 'sakura', 'firework', 'soda', 'read', 'lost'): a.add('po_' + k, poster(k))
    for k in ('snack', 'food', 'mag'): a.add('gd_' + k, goods(k))
    for k in range(3): a.add('flag%d' % k, flag(k)); a.add('bb%d' % k, billboard(k))
    q = Pic(384, 224, '#7F8DAE'); q.grad('#8E9ABB', '#6C7897'); q.rr(10, 10, 374, 214, 8, None, '#C9D2E6', 3)
    q.text(192, 56, '镜原之镜', 50, WHITE, 's', sp=8); q.text(192, 98, 'THE MIRROR OF KAGAMIHARA', 17, '#E4EAF6', sp=1)
    q.text(192, 142, '站在环的正前方，天空、城市和你', 20, WHITE, fit=350); q.text(192, 170, '会同时出现在里面。', 20, WHITE); q.text(192, 199, '不锈钢 · 高 6 米', 14, '#D5DDEE'); a.add('plaque', q)
    q = Pic(256, 192, '#FFF8EC'); q.rect(0, 0, 256, 40, '#6B4A42'); q.text(128, 20, '今日推荐', 24, '#FFF8EC')
    for i, (t, v) in enumerate((('手冲咖啡', '420'), ('云朵拿铁', '480'), ('蜂蜜吐司', '520'), ('布丁', '300'))): q.text(20, 62 + i * 34, t, 21, INK, an='lm'); q.text(236, 62 + i * 34, v, 21, '#C2506F', an='rm')
    a.add('menu', q)
    q = Pic(256, 192, '#FFF6E4'); q.rect(0, 0, 256, 40, '#EF8E3C'); q.text(128, 20, '本日套餐', 24, WHITE); egg(q, 62, 112, 46)
    for i, (t, v) in enumerate((('太阳蛋早餐', '480'), ('汉堡肉', '880'), ('草莓芭菲', '620'))): q.text(118, 66 + i * 38, t, 18, INK, an='lm', fit=88); q.text(246, 66 + i * 38, v, 17, '#C9603F', an='rm')
    a.add('menu_egg', q)
    q = Pic(256, 256, WHITE); q.rect(0, 0, 256, 44, LINE); q.text(128, 22, '发车时刻表', 25, WHITE)
    for i in range(9):
        y = 58 + i * 21
        if i % 2 == 0: q.rect(6, y - 10, 250, y + 10, '#EEF4FA')
        q.text(24, y, str(6 + i * 2), 15, '#D6477B')
        for j in range(8): q.text(58 + j * 25, y, '%02d' % ((j * 7 + i * 3) % 60), 13, INK, 'r')
    a.add('timetable', q)
    c = a.pack(out)
    print('  print 图集占用 %.0f%%' % (a.used * 100))
    return c


def prints2(out):
    """百货的垂幅和橱窗背景。"""
    a = Atlas(2048, 2048)
    for i in (1, 2, 3, 4): a.add('ban%d' % i, banner(i))
    for k in ('spring', 'bags', 'school', 'gift', 'toy', 'trip', 'hall'): a.add('bd_' + k, backdrop(k))
    q = Pic(512, 80, NAVY); q.rect(0, 4, 512, 6, '#9CC8EE'); q.rect(0, 74, 512, 76, '#9CC8EE'); q.text(256, 31, '镜原站', 40, WHITE, sp=10); q.text(256, 62, 'KAGAMIHARA', 17, WHITE, sp=5)
    ring_logo(q, 64, 40, 24, WHITE, NAVY); ring_logo(q, 448, 40, 24, WHITE, NAVY); a.add('far_name', q)          # 远景简模用的平面站名牌
    c = a.pack(out)
    print('  print2 图集占用 %.0f%%' % (a.used * 100))
    return c


# ---------------------------------------------------------------- 窗
def pane(k):
    n = 256
    p = Pic(n, n)
    warm = k.startswith('s') or k.startswith('r')
    p.grad('#FFE9C4' if warm else '#6F9CCB', '#E9C9A2' if warm else '#A9D0EC')
    rng = random.Random(sum(map(ord, k)))
    if k in ('o1', 'o2', 'o5'):               # 办公室：顶灯、屏幕、人影
        p.grad('#5E8DC0', '#9CC4E4')
        for i in range(3): p.poly([(20 + i * 84, 20), (84 + i * 84, 20), (74 + i * 84, 32), (30 + i * 84, 32)], '#E9F5FF')
        for i in range(3):
            x = 16 + i * 84 + rng.uniform(-6, 6)
            p.rr(x, 168, x + 46, 200, 3, '#3F5F93'); p.rr(x + 3, 171, x + 43, 196, 2, '#A9D6F0'); p.rect(x + 18, 200, x + 28, 214, '#3F5F93')
        p.rect(0, 212, n, n, '#4F74A8'); p.rect(0, 212, n, 217, '#86AFD6')
        if k == 'o2': p.ell(200, 132, 17, 20, '#3F5F93'); p.rr(174, 154, 228, 214, 16, '#3F5F93')
        if k == 'o5':
            for i in range(7): p.rect(0, i * 17, n, i * 17 + 11, '#E3EDF7')
    elif k in ('o3', 'o4'):                   # 百叶 / 窗帘
        if k == 'o3':
            for i in range(15): p.rect(0, i * 17, n, i * 17 + 12, '#DDE9F5'); p.rect(0, i * 17 + 10, n, i * 17 + 12, '#B5C8E0')
        else:
            for x0, x1 in ((0, 74), (182, n)):
                for i in range(int((x1 - x0) / 15) + 1): p.rect(x0 + i * 15, 0, min(x1, x0 + i * 15 + 15), n, ('#F4F1EA', '#DAD9E2')[i % 2])
            p.rect(74, 0, 182, n, '#7FAAD6')
    elif k == 'o6':                           # 绿植
        p.grad('#6A99CA', '#B3D6EE')
        for x in (52, 128, 206):
            p.rr(x - 20, 202, x + 20, 240, 4, '#F4F0EA')
            for i in range(9): a = -math.pi / 2 + (i - 4) * .33; p.ell(x + math.cos(a) * 30, 190 + math.sin(a) * 42, 13, 16, ('#5FA36A', '#7DBB74')[i % 2])
    elif k in ('n1', 'n2'):                   # 只有天光
        p.grad('#5C93CF', '#BFE2F7'); p.cloud(100 if k == 'n1' else 170, 150, 40, '#E8F5FD'); p.cloud(210 if k == 'n1' else 50, 212, 30, '#DDEFFA')
    elif k in ('s1', 's2', 's3'):             # 百货：柜台、模特、货架
        p.grad('#FFF1D6', '#F1D3B0'); p.rect(0, 0, n, 26, '#FFFBEF')
        for i in range(5): p.circ(26 + i * 51, 40, 10, '#FFFFFF')
        if k == 's1':
            for x, c in ((58, '#EE9DB6'), (128, '#8CC6F4'), (198, '#F7D567')): dress(p, x, 92, 150, c, WHITE); p.circ(x, 78, 11, '#F2D3BE')
        elif k == 's2':
            for r in range(3):
                p.rect(16, 116 + r * 46, 240, 122 + r * 46, '#C99A72')
                for i in range(8): p.rr(22 + i * 27, 88 + r * 46, 42 + i * 27, 116 + r * 46, 3, rng.choice(('#EE9DB6', '#9CC8EE', '#8ED9B5', '#F7D567', '#CDB8E8')))
        else:
            p.rr(30, 150, 226, 250, 6, '#FFF9EE'); p.rect(30, 172, 226, 176, '#DDB569'); p.ell(90, 112, 18, 22, '#A97C58'); p.rr(62, 134, 118, 170, 12, '#34497A')
            for i in range(6): p.rr(140 + i * 14, 132, 150 + i * 14, 150, 2, rng.choice(('#EE9DB6', '#9CC8EE', '#F7D567')))
    elif k in ('r1', 'r2'):                   # 餐厅
        p.grad('#FFE3B4', '#E8B98C'); p.rect(0, 0, n, 18, '#A8603F')
        for x in (64, 192): p.line([(x, 18), (x, 58)], '#6B4A42', 3); p.poly([(x - 26, 84), (x + 26, 84), (x + 10, 56), (x - 10, 56)], '#EF8E3C'); p.ell(x, 85, 22, 7, '#FFFBE0')
        p.rr(10, 150, 112, 256, 10, '#C9603F'); p.rr(144, 150, 246, 256, 10, '#C9603F'); p.rect(96, 190, 160, 198, '#FBE7C6')
        if k == 'r2': p.ell(180, 128, 16, 19, '#6B4A42'); p.rr(156, 146, 206, 200, 14, '#F4F0EA')
    elif k in ('h1', 'h2'):                   # 二楼休息室
        p.grad('#8FB7DC', '#DCEEF9'); p.rect(0, 0, n, 22, '#F4F0EA')
        for x in (60, 190): p.circ(x, 60, 20, '#FFF7DC'); p.line([(x, 22), (x, 42)], '#8A97B4', 2)
        p.rr(24, 176, 112, 232, 12, '#EE9DB6' if k == 'h1' else '#7FC6A4'); p.rr(144, 176, 232, 232, 12, '#5F9FDD' if k == 'h1' else '#F4B44B')
    # 玻璃高光：左上亮、斜光带
    im = p.out()
    a = np.asarray(im, float)
    yy, xx = np.mgrid[0:n, 0:n]
    d = xx * .8 + yy
    s = rng.uniform(60, 200)
    for c, w, t in ((s, 24, .34), (s + 46, 8, .30), (s + 190, 30, .22)):
        q = (np.abs(d - c) < w)[..., None]
        a = np.where(q, a * (1 - t) + 255 * t, a)
    a = a * (1 - .10 * (yy / n)[..., None]) + 0
    a[:6] = a[:6] * .72; a[:, :4] = a[:, :4] * .8          # 窗框落在玻璃上的暗边
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


PANES = ('o1', 'o2', 'o3', 'o4', 'o5', 'o6', 'n1', 'n2', 's1', 's2', 's3', 'r1', 'r2', 'h1', 'h2')


def windows(out):
    a = Atlas(1024, 1024, bg='#7FA9CF')
    for k in PANES: a.add(k, pane(k).resize((244, 244), Image.LANCZOS))
    return a.pack(out)


# ---------------------------------------------------------------- 花叶（带透明）
def leaf(p, x, y, L, w, a, c, c2=None):
    ca, sa = math.cos(a), math.sin(a)
    q = [(0, 0), (.30 * L, w * .5), (.62 * L, w * .42), (L, 0), (.62 * L, -w * .42), (.30 * L, -w * .5)]
    p.poly(smooth([(x + u * ca - v * sa, y + u * sa + v * ca) for u, v in q], 3), c)
    if c2: p.line([(x + .1 * L * ca, y + .1 * L * sa), (x + .86 * L * ca, y + .86 * L * sa)], c2, max(1, w * .09))


def leaves(out):
    a = Atlas(1024, 1024, True)
    G = ('#6DB05F', '#7FC06B', '#5D9F58', '#94CE77')
    def flower(name, c, c2, seed, core):
        rng = random.Random(seed); p = Pic(248, 248, alpha=True)
        for i in range(34):
            x = rng.uniform(18, 230); leaf(p, x, 250, rng.uniform(70, 150), rng.uniform(16, 26), -math.pi / 2 + rng.uniform(-.55, .55) + (124 - x) * .001, rng.choice(G), '#A9DA8B')
        for i in range(15):
            x, y, r = rng.uniform(26, 222), rng.uniform(26, 150), rng.uniform(18, 25)
            p.sakura(x, y, r, mix(c, INK, .06) if i < 5 else c, c2, rng.uniform(0, 1.2), core)
        a.add(name, p)
    flower('f_pink', '#EE86A8', '#FFD9E4', 1, '#F7D567'); flower('f_white', '#F1ECF4', '#FFFFFF', 2, '#F4B44B'); flower('f_blue', '#6E9CE0', '#CFE0FA', 3, '#FBE79A'); flower('f_yellow', '#F6BE42', '#FFE9A0', 4, '#C9803A')
    for name, c, c2, seed in (('t_red', '#E8606A', '#F7A0A0', 5), ('t_pink', '#F09ABB', '#FBD3E0', 6)):       # 郁金香
        rng = random.Random(seed); p = Pic(248, 248, alpha=True)
        for i in range(20): leaf(p, rng.uniform(14, 234), 250, rng.uniform(90, 165), rng.uniform(15, 22), -math.pi / 2 + rng.uniform(-.28, .28), rng.choice(G), '#A9DA8B')
        for i in range(9):
            x, y = 24 + i * 25 + rng.uniform(-6, 6), rng.uniform(36, 104)
            p.line([(x, y + 20), (x + rng.uniform(-6, 6), 250)], '#6DB05F', 5)
            p.poly(smooth([(x - 17, y - 14), (x - 9, y - 4), (x, y - 22), (x + 9, y - 4), (x + 17, y - 14), (x + 18, y + 14), (x + 8, y + 29), (x - 8, y + 29), (x - 18, y + 14)], 3), c); p.poly(smooth([(x - 9, y + 2), (x, y - 20), (x + 9, y + 2), (x + 7, y + 24), (x - 7, y + 24)], 3), c2)
        a.add(name, p)
    for name, cs, seed in (('bush', ('#5D9F58', '#6DB05F', '#7FC06B', '#94CE77'), 7), ('bush2', ('#4F9168', '#5FA878', '#74BC8A', '#93D0A2'), 8)):
        rng = random.Random(seed); p = Pic(248, 248, alpha=True)
        for k in range(4):
            for i in range(60):
                t = rng.uniform(0, math.tau); r = rng.uniform(.1, 1) ** .6 * (104 - k * 14)
                leaf(p, 124 + math.cos(t) * r - 8, 128 + math.sin(t) * r * 1.02 - k * 6, rng.uniform(24, 34), rng.uniform(13, 18), rng.uniform(0, math.tau), cs[k])
        a.add(name, p)
    rng = random.Random(9); p = Pic(248, 504, alpha=True)                                                   # 垂藤
    for i in range(13):
        x, L = 12 + i * 18.5, rng.uniform(230, 480)
        p.line([(x, 0), (x + 4, L)], '#5D9F58', 3)
        for j in range(int(L / 15)):
            y = j * 15 + rng.uniform(-3, 3); leaf(p, x + 2, y, rng.uniform(17, 25), rng.uniform(12, 16), math.pi / 2 + rng.choice((-1, 1)) * rng.uniform(.5, 1.1), rng.choice(G))
    a.add('ivy', p)
    rng = random.Random(10); p = Pic(248, 120, alpha=True)
    for i in range(70): leaf(p, rng.uniform(6, 242), 122, rng.uniform(46, 112), rng.uniform(6, 10), -math.pi / 2 + rng.uniform(-.42, .42), rng.choice(G + ('#B9E085',)))
    a.add('grass', p)
    rng = random.Random(11); p = Pic(248, 248, alpha=True)                                                  # 阔叶盆栽
    for i in range(16):
        t = -math.pi / 2 + (i - 7.5) * .19; L = rng.uniform(120, 205); leaf(p, 124, 246, L, 46, t, (G[2], G[0], G[1])[i % 3], '#A9DA8B')
    a.add('fern', p)
    rng = random.Random(12); p = Pic(248, 248, '#5D9F58', alpha=False)                                       # 绿篱面，不透明，可重复
    for i in range(420):
        x, y, L, t, c = rng.uniform(0, 248), rng.uniform(0, 248), rng.uniform(18, 26), rng.uniform(0, math.tau), rng.choice(('#548F52', '#6DB05F', '#7FC06B', '#94CE77', '#64A85B'))
        for ox in (0, 248, -248):
            for oy in (0, 248, -248):
                if -30 < x + ox < 278 and -30 < y + oy < 278: leaf(p, x + ox, y + oy, L, 13, t, c)
    a.add('hedge', p.out().convert('RGBA'))
    c = a.pack(out)
    # 透明处填邻近绿色，避免边缘发黑
    im = np.asarray(Image.open(out)).copy()
    m = im[..., 3] == 0
    im[m, :3] = rgb('#7FC06B')
    im[..., 3] = np.where(im[..., 3] > 110, 255, 0)
    Image.fromarray(im).save(out, optimize=True)
    print('  leaf 图集占用 %.0f%%' % (a.used * 100))
    return c


def paint_all(d):
    """画出全部贴图，返回各图集的 UV 表。"""
    import os
    import tex as t
    import concurrent.futures as cf
    os.makedirs(d, exist_ok=True)
    j = lambda n: os.path.join(d, n)
    jobs = dict(P=(t.tex_paint, j('paint.png')), T=(t.tex_wall, j('wall.png')), G=(t.tex_gtrim, j('trim.png')), W=(windows, j('window.png')), S=(signs, j('sign.png')), H=(shops, j('shop.png')),
                R=(prints, j('print.png')), Q=(prints2, j('print2.png')), L=(leaves, j('leaf.png')), a=(t.tex_paving, j('paving.png')), b=(t.tex_floor, j('floor.png')), c=(t.tex_asphalt, j('asphalt.png')),
                d=(t.tex_gravel, j('gravel.png')), e=(t.tex_lawn, j('lawn.png')), f=(t.tex_water, j('water.png')), g=(t.tex_glass, j('glass.png')), h=(mirror, j('mirror.png')))
    with cf.ProcessPoolExecutor(4) as ex:
        fs = {k: ex.submit(f, p) for k, (f, p) in jobs.items()}
        return {k: v.result() for k, v in fs.items() if k.isupper()}


def mirror(out):
    panorama(1024, 512, True).out().save(out, optimize=True)


if __name__ == '__main__':
    import json
    import sys
    import time
    t0 = time.time()
    r = paint_all(sys.argv[1])
    json.dump(r, open(sys.argv[2], 'w'))
    print('贴图 %.1f 秒' % (time.time() - t0))
