# -*- coding: utf-8 -*-
"""材质表、色板和贴图图集。全部用 PIL 画，文字用 Noto Sans CJK SC。

kit.png  2048²  色块 + 车牌、招牌、广告等不透明贴花（M_kit；M_inside 用同一张，夜里微亮）
sign.png 1024²  夜里自发光的字牌（M_sign）
lamp.png 512×256 灯罩的反光碗、竖棱花纹（M_head / M_tail / M_turn / M_light / M_beacon_*）
paint.png 256×512 车漆的手绘明暗：门板上缘一条天光带，往下略沉（M_paint）
glass.png 256²  玻璃上的斜向反光（M_glass）
"""
import math
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

MATS = {
    'M_paint': dict(kind='opaque', color='#9CC8EE', shade='#7088CC', tex='paint.png', night=0),
    'M_kit': dict(kind='opaque', color='#FFFFFF', shade='#A9A8D8', tex='kit.png', night=0),
    'M_inside': dict(kind='opaque', color='#FFFFFF', shade='#C3BEDD', tex='kit.png', night=.6),
    'M_glass': dict(kind='glass', color='#BFE1F2', shade='#8FB2DC', tex='glass.png', night=0, alpha=.36),
    'M_head': dict(kind='lamp', color='#FFF9E8', shade='#DAD8EC', tex='lamp.png', night=2.6),
    'M_tail': dict(kind='lamp', color='#F2453F', shade='#B23A62', tex='lamp.png', night=1.8),
    'M_turn': dict(kind='lamp', color='#FFA63C', shade='#CC7A62', tex='lamp.png', night=.7),
    'M_light': dict(kind='lamp', color='#FFFBEF', shade='#DCDAEE', tex='lamp.png', night=1.8),
    'M_beacon_a': dict(kind='lamp', color='#FF5148', shade='#B83C66', tex='lamp.png', night=2.4),
    'M_beacon_b': dict(kind='lamp', color='#4C8DFF', shade='#3E5CC6', tex='lamp.png', night=2.4),
    'M_sign': dict(kind='sign', color='#FFFFFF', shade='#B9B6DE', tex='sign.png', night=1.6),
}

SW = dict(
    trim='#474E64', gap='#2C3047', under='#343950', black='#2B2E40', tire='#404457', tread='#373B4D',
    rim='#E6EAF3', rimd='#9AA3BB', rimk='#4B5267', steel='#EFF3F9', steel2='#BCC6D9', grey='#98A1B6', dgrey='#6A728A',
    white='#F9FAFD', cream='#FDF4E1', ivory='#F2E5CB', seat='#EADCC6', seat2='#CDBBA2', seatb='#7BA6DB', seatg='#6CBE9C',
    seatd='#7A8198', dash='#5E667D', panel='#9AA2B6', floor='#727A91', roof='#DEDEE6', wood='#E0B27E', wood2='#C08E60',
    sky='#9CC8EE', skyd='#6CA8E0', green='#3FBF7F', greend='#2F9A72', pink='#F6C6D6', pinkd='#F09DB9', red='#E6584F',
    orange='#F79C4B', yellow='#FFCD4A', navy='#3B4B80', blue='#3E77CE', teal='#58B7B4', brown='#B27E5A',
    waffle='#EBB870', waffled='#CF9450', choco='#8D5C46', mint='#AEE6CF', lemon='#FCE794', lav='#CDBEF1',
    glassf='#A9C3DA', pblue='#2F5FBE', plate='#4174D6', gold='#E9C46A', cargo='#E9ECF3', copper='#C98F6B', mirror='#C7DCEE', rubber='#3A3E50',
)

KIT = 2048
CELL = 64
FONT = {'b': '/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc', 'r': '/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'}


@lru_cache(None)
def font(size, w='b'):
    f = ImageFont.truetype(FONT[w], int(round(size)), index=2)
    assert 'SC' in f.getname()[0], f.getname()
    return f


def rgb(h):
    return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))


def mix(a, b, t):
    a, b = rgb(a), rgb(b)
    return tuple(int(round(x + (y - x) * t)) for x, y in zip(a, b))


class Pen:
    """一块贴花的画布，坐标用最终像素，内部放大 S 倍画。"""
    S = 3

    def __init__(self, w, h, bg='#FFFFFF'):
        self.w, self.h = w, h
        self.im = Image.new('RGB', (w * self.S, h * self.S), rgb(bg) if isinstance(bg, str) else bg)
        self.d = ImageDraw.Draw(self.im)

    def k(self, *v):
        return [x * self.S for x in v]

    def rect(self, x0, y0, x1, y1, c, r=0, line=None, lw=0):
        self.d.rounded_rectangle(self.k(x0, y0, x1, y1), r * self.S, None if c is None else rgb(c),
                                 None if line is None else rgb(line), int(lw * self.S))

    def ell(self, cx, cy, rx, ry=None, c='#FFFFFF', line=None, lw=0):
        ry = rx if ry is None else ry
        self.d.ellipse(self.k(cx - rx, cy - ry, cx + rx, cy + ry), None if c is None else rgb(c),
                       None if line is None else rgb(line), int(lw * self.S))

    def poly(self, pts, c):
        self.d.polygon([tuple(self.k(*p)) for p in pts], rgb(c))

    def line(self, pts, c, w):
        self.d.line([tuple(self.k(*p)) for p in pts], rgb(c), int(round(w * self.S)), joint='curve')
        r = w / 2
        for x, y in (pts[0], pts[-1]):
            self.ell(x, y, r, r, c)

    def arc(self, cx, cy, r, a0, a1, c, w):
        self.d.arc(self.k(cx - r, cy - r, cx + r, cy + r), a0, a1, rgb(c), int(w * self.S))

    def text(self, x, y, s, size, c, anchor='mm', w='b', gap=0.0, sx=1.0):
        """gap 是字距（像素），sx 横向压缩。"""
        f = font(size * self.S, w)
        if gap == 0 and sx == 1:
            self.d.text((x * self.S, y * self.S), s, rgb(c), f, anchor)
            return
        ws = [f.getlength(ch) * sx + gap * self.S for ch in s]
        tot = sum(ws) - gap * self.S
        x0 = x * self.S - {'l': 0, 'm': tot / 2, 'r': tot}[anchor[0]]
        for ch, cw in zip(s, ws):
            if sx == 1:
                self.d.text((x0, y * self.S), ch, rgb(c), f, 'l' + anchor[1])
            else:
                g = Image.new('L', (int(size * self.S * 1.6), int(size * self.S * 1.6)))
                ImageDraw.Draw(g).text((g.width * .1, g.height / 2), ch, 255, f, 'lm')
                g = g.resize((max(1, int(g.width * sx)), g.height), Image.LANCZOS)
                self.im.paste(rgb(c), (int(x0 - g.width * .1), int(y * self.S - g.height / 2)), g)
            x0 += cw

    def done(self):
        return self.im.resize((self.w, self.h), Image.LANCZOS)


def bez(p0, p1, p2, p3, n=20):
    t = np.linspace(0, 1, n)[:, None]
    p0, p1, p2, p3 = map(np.array, (p0, p1, p2, p3))
    return [tuple(q) for q in (1 - t) ** 3 * p0 + 3 * (1 - t) ** 2 * t * p1 + 3 * (1 - t) * t * t * p2 + t ** 3 * p3]


# ------------------------------------------------------------------ 图形

def emblem(p, cx, cy, r, ring='#FFFFFF', up='#FFFFFF', bg='#6CA8E0', dn='#CFE6F8'):
    """镜原市的市徽：山和它在水面的倒影。"""
    p.ell(cx, cy, r, r, ring)
    p.ell(cx, cy, r * .88, r * .88, bg)
    a = r * .62
    p.poly([(cx - a, cy - r * .05), (cx - a * .28, cy - r * .55), (cx + a * .02, cy - r * .25), (cx + a * .3, cy - r * .62),
            (cx + a, cy - r * .05)], up)
    p.poly([(cx - a, cy + r * .05), (cx - a * .28, cy + r * .5), (cx + a * .02, cy + r * .23), (cx + a * .3, cy + r * .56),
            (cx + a, cy + r * .05)], dn)


def whale(p, cx, cy, s, body='#FFFFFF', belly='#CFE6F8', eye='#2F4A86', flip=1):
    """潜川物流的小鲸鱼：圆头、翘尾、背个包裹。"""
    def m(q):
        return [(cx + flip * x * s, cy + y * s) for x, y in q]
    top = bez((-1.0, .12), (-1.0, -.62), (-.1, -.62), (.45, -.18)) + bez((.45, -.18), (.68, 0), (.82, -.1), (.86, -.42))
    fl = bez((.86, -.42), (.7, -.5), (.6, -.66), (.62, -.8)) + bez((.62, -.8), (.8, -.8), (.9, -.7), (.94, -.58)) + \
        bez((.94, -.58), (1.0, -.7), (1.12, -.78), (1.3, -.74)) + bez((1.3, -.74), (1.28, -.58), (1.16, -.46), (1.04, -.42))
    bot = bez((1.04, -.42), (1.04, .1), (.72, .52), (.05, .52)) + bez((.05, .52), (-.5, .52), (-1.0, .5), (-1.0, .12))
    p.poly(m(top + fl + bot), body)
    p.poly(m(bez((-.96, .2), (-.6, .34), (-.1, .36), (.3, .3)) + bez((.3, .3), (.1, .5), (-.1, .52), (-.2, .52)) +
             bez((-.2, .52), (-.6, .52), (-.9, .46), (-.96, .2))), belly)
    p.ell(cx - flip * .62 * s, cy - .02 * s, .06 * s, .075 * s, eye)
    p.ell(cx - flip * .64 * s, cy - .045 * s, .022 * s, .022 * s, '#FFFFFF')
    p.poly(m(bez((-.12, .22), (-.05, .4), (.1, .56), (.26, .6)) + bez((.26, .6), (.26, .42), (.16, .26), (.06, .18))), body)


def cone(p, cx, y0, s, ice=('#F7B6CB', '#FBE79A'), wafer='#EBB870', dark='#CF9450'):
    """甜筒，y0 是尖。"""
    p.poly([(cx - .42 * s, y0 - 1.1 * s), (cx + .42 * s, y0 - 1.1 * s), (cx, y0)], wafer)
    for i in range(3):
        a = .42 * (1 - i * .3)
        p.line([(cx - a * s, y0 - (1.1 - i * .33) * s), (cx + (a - .3) * s, y0 - (.68 - i * .33) * s)], dark, .03 * s)
        p.line([(cx + a * s, y0 - (1.1 - i * .33) * s), (cx - (a - .3) * s, y0 - (.68 - i * .33) * s)], dark, .03 * s)
    y = y0 - 1.12 * s
    for i, c in enumerate(ice):
        r = (.47 - .09 * i) * s
        p.ell(cx, y - r * .55, r, r * .92, c)
        for k in range(-2, 3):
            if i == 0:
                p.ell(cx + k * r * .42, y - r * .02, r * .26, r * .2, c)
        p.ell(cx - r * .4, y - r * .9, r * .16, r * .22, '#FFFFFF')
        y -= r * 1.18


def onigiri(p, cx, cy, s, face=True):
    q = bez((0, -1.0), (.5, -1.0), (1.05, .35), (.95, .62), 24) + bez((.95, .62), (.8, .95), (-.8, .95), (-.95, .62), 24) + \
        bez((-.95, .62), (-1.05, .35), (-.5, -1.0), (0, -1.0), 24)
    p.poly([(cx + x * s * 1.07, cy + y * s * 1.07) for x, y in q], '#3B4B80')
    p.poly([(cx + x * s, cy + y * s) for x, y in q], '#FFFFFF')
    p.rect(cx - .42 * s, cy + .28 * s, cx + .42 * s, cy + .86 * s, '#3B4B80', .08 * s)
    if face:
        for g in (-1, 1):
            p.ell(cx + g * .34 * s, cy - .02 * s, .07 * s, .1 * s, '#3B4B80')
            p.ell(cx + g * .52 * s, cy + .14 * s, .11 * s, .07 * s, '#F7B6CB')
        p.arc(cx, cy + .02 * s, .13 * s, 20, 160, '#3B4B80', .05 * s)


# ------------------------------------------------------------------ 贴花

def plate(txt, bg='#3F6FD2', fg='#FFFFFF', tail=None):
    """车牌：「镜」是虚构的地区简称。"""
    def f(p):
        w, h = p.w, p.h
        p.rect(0, 0, w, h, bg)
        p.rect(4, 4, w - 4, h - 4, None, 7, fg, 2.5)
        a, b = txt.split('·')
        seq = [(c, 1.18 if ord(c) > 255 else 1., fg) for c in a] + [('·', .42, fg)] + [(c, 1., fg) for c in b]
        if tail:
            seq.append((tail, 1.18, '#E04A44'))
        u = (w - 26) / sum(k for _, k, _ in seq)
        x = 13
        for ch, k, c in seq:
            if ch == '·':
                p.ell(x + u * k / 2, h / 2, 3.2, 3.2, c)
            elif ord(ch) > 255:
                p.text(x + u * k / 2, h / 2 - 1, ch, min(h * .56, u * k * .98), c)
            else:
                p.text(x + u * k / 2, h / 2 - 1, ch, min(h * .62, u * 1.52), c)
            x += u * k
    return f


def d_truck(p):
    w, h = p.w, p.h
    p.rect(0, 0, w, h, '#F6F9FD')
    p.poly([(0, h)] + bez((0, h * .74), (w * .22, h * .56), (w * .42, h * .92), (w * .66, h * .74), 40) +
           bez((w * .66, h * .74), (w * .82, h * .62), (w * .92, h * .66), (w, h * .56), 30) + [(w, h)], '#9CC8EE')
    p.poly([(0, h)] + bez((0, h * .86), (w * .25, h * .70), (w * .45, h * 1.0), (w * .7, h * .84), 40) +
           bez((w * .7, h * .84), (w * .85, h * .75), (w * .95, h * .82), (w, h * .74), 30) + [(w, h)], '#3E77CE')
    whale(p, w * .185, h * .42, h * .235, '#3E77CE', '#BFDDF5', '#FFFFFF')
    p.rect(w * .150, h * .170, w * .207, h * .270, '#EBB870', 4)
    p.line([(w * .1785, h * .170), (w * .1785, h * .270)], '#CF9450', 4)
    p.text(w * .680, h * .345, '潜川物流', h * .222, '#2F4A86', gap=h * .014)
    p.text(w * .680, h * .535, '再深的巷子，也准时送到', h * .076, '#3E77CE', gap=3)
    for i in range(3):
        p.line([(w * (.012 + .004 * i), h * (.30 + .09 * i)), (w * (.036 + .002 * i), h * (.30 + .09 * i))], '#9CC8EE', 7)


def d_truck_rear(p):
    w, h = p.w, p.h
    p.rect(0, 0, w, h, '#F6F9FD')
    p.rect(0, h * .78, w, h, '#3E77CE')
    whale(p, w * .47, h * .30, w * .24, '#3E77CE', '#BFDDF5', '#FFFFFF')
    p.text(w * .5, h * .60, '潜川物流', w * .17, '#2F4A86', gap=3)
    p.text(w * .5, h * .89, '保持车距', w * .10, '#FFFFFF', gap=6)


def d_taxi(p):
    w, h = p.w, p.h
    p.rect(0, 0, w, h, '#FFFFFF')
    n = 32
    a = w / n
    for i in range(n):
        for j in range(2):
            if (i + j) % 2 == 0 and not 10 <= i <= 21:
                p.rect(i * a, h * (.5 * j), (i + 1) * a, h * (.5 * j + .5), '#3B4B80')
    emblem(p, w * .365, h * .5, h * .40, '#3B4B80')
    p.text(w * .53, h * .48, '镜原交通', h * .56, '#3B4B80', gap=4)


def d_taxi_note(p):
    w, h = p.w, p.h
    p.rect(0, 0, w, h, '#FFFFFF', 0)
    p.rect(3, 3, w - 3, h - 3, None, 8, '#3B4B80', 3)
    p.text(w / 2, h * .30, '起步价', h * .24, '#3B4B80')
    p.text(w / 2, h * .66, '8 token', h * .27, '#E6584F')


def d_police(p):
    w, h = p.w, p.h
    p.rect(0, 0, w, h, '#2F5FBE')
    p.rect(0, h * .84, w, h, '#FFFFFF')
    p.rect(0, h * .89, w, h, '#F2C94C')
    x = w * .315
    q = bez((0, -1), (.35, -.78), (.7, -.74), (.86, -.76)) + bez((.86, -.76), (.9, .2), (.5, .8), (0, 1)) + \
        bez((0, 1), (-.5, .8), (-.9, .2), (-.86, -.76)) + bez((-.86, -.76), (-.7, -.74), (-.35, -.78), (0, -1))
    s = h * .33
    p.poly([(x + a * s, h * .43 + b * s * 1.02) for a, b in q], '#F2C94C')
    p.poly([(x + a * s * .84, h * .43 + b * s * .86) for a, b in q], '#2F5FBE')
    emblem(p, x, h * .41, s * .56, '#FFFFFF', '#FFFFFF', '#6CA8E0')
    p.text(w * .535, h * .40, '镜原交警', h * .52, '#FFFFFF', gap=6)
    p.text(w * .80, h * .43, '巡逻 07', h * .22, '#CFE0F8', gap=2)
    for i in range(5):
        x0 = w * (.02 + i * .045)
        p.poly([(x0, h * .78), (x0 + w * .02, h * .78), (x0 + w * .045, h * .06), (x0 + w * .025, h * .06)], '#5E8DE0')
    for i in range(3):
        x0 = w * (.885 + i * .038)
        p.poly([(x0, h * .78), (x0 + w * .016, h * .78), (x0 + w * .036, h * .06), (x0 + w * .02, h * .06)], '#5E8DE0')


def d_police_small(p):
    p.rect(0, 0, p.w, p.h, '#2F5FBE')
    p.text(p.w / 2, p.h * .47, '镜原交警', p.h * .62, '#FFFFFF', gap=4)


def d_menu(p):
    w, h = p.w, p.h
    p.rect(0, 0, w, h, '#C08E60')
    p.rect(8, 8, w - 8, h - 8, '#3E6B5C', 8)
    p.text(w / 2, h * .10, '今日口味', h * .095, '#FFF3D6')
    p.line([(w * .14, h * .175), (w * .86, h * .175)], '#FFF3D6', 2.5)
    for i, (n, c, v) in enumerate((('香草', '#FCF0CF', 3), ('樱花', '#F7B6CB', 4), ('海盐', '#A9D4F3', 4), ('抹茶', '#A9D69A', 4), ('巧克力', '#B98468', 4), ('双球', '#FFD66B', 6))):
        y = h * (.255 + i * .118)
        p.ell(w * .16, y, h * .034, h * .034, c)
        p.text(w * .26, y, n, h * .072, '#FFFFFF', 'lm')
        p.text(w * .90, y, str(v), h * .078, '#FFE08A', 'rm')
    p.text(w * .9, h * .945, '单位：token', h * .04, '#CFE6DC', 'rm')


def d_ice_side(p):
    w, h = p.w, p.h
    p.rect(0, 0, w, h, '#FDF4E1')
    p.rect(0, h * .86, w, h, '#F7B6CB')
    for i in range(12):
        p.ell(w * (i + .5) / 12, h * .86, w / 24, h * .07, '#F7B6CB')
    cone(p, w * .095, h * .80, h * .315, ('#F7B6CB', '#FCF0CF'))
    cone(p, w * .205, h * .80, h * .265, ('#AEE6CF', '#CDBEF1'))
    cone(p, w * .905, h * .80, h * .315, ('#A9D4F3', '#FCE794'))
    p.text(w * .550, h * .34, '冰淇淋', h * .36, '#EE7FA4', gap=h * .03)
    p.text(w * .550, h * .65, '小川雪糕车 · 现打现卖', h * .118, '#B27E5A', gap=2)


def d_ice_back(p):
    w, h = p.w, p.h
    p.rect(0, 0, w, h, '#FDF4E1')
    p.text(w / 2, h * .34, '小心小朋友', h * .34, '#E6584F', gap=2)
    p.text(w / 2, h * .74, '车停稳再过来买', h * .22, '#B27E5A')


def d_onigiri(p):
    w, h = p.w, p.h
    p.rect(0, 0, w, h, '#FFCD4A')
    p.rect(7, 7, w - 7, h - 7, None, 20, '#3B4B80', 4)
    onigiri(p, w * .5, h * .37, h * .24)
    p.text(w * .5, h * .79, '饭团快送', h * .18, '#3B4B80', gap=2)


def d_onigiri_back(p):
    w, h = p.w, p.h
    p.rect(0, 0, w, h, '#FFCD4A')
    p.rect(7, 7, w - 7, h - 7, None, 20, '#3B4B80', 4)
    onigiri(p, w * .5, h * .33, h * .20)
    p.text(w * .5, h * .67, '饭团快送', h * .17, '#3B4B80', gap=2)
    p.text(w * .5, h * .85, '热乎的，马上到', h * .085, '#3B4B80')


def d_bus_mark(p):
    w, h = p.w, p.h
    p.rect(0, 0, w, h, '#FDF4E1')
    emblem(p, h * .5, h * .5, h * .40, '#3B4B80')
    p.text(w * .60, h * .48, '镜原公交', h * .60, '#3B4B80', gap=6)


def d_bus_ad(p):
    """车身广告：学园开放日。"""
    w, h = p.w, p.h
    p.rect(0, 0, w, h, '#FCE3EB')
    rnd = np.random.RandomState(7)
    for _ in range(34):
        x, y, s, a = rnd.uniform(0, w), rnd.uniform(0, h), rnd.uniform(.05, .10) * h, rnd.uniform(0, 6.28)
        q = bez((0, -1), (.7, -.6), (.6, .6), (0, 1), 10) + bez((0, 1), (-.6, .6), (-.7, -.6), (0, -1), 10)
        p.poly([(x + (u * math.cos(a) - v * math.sin(a)) * s, y + (u * math.sin(a) + v * math.cos(a)) * s) for u, v in q], '#F6B9CD')
    p.text(w * .40, h * .36, '私立潜川学园 开放日', h * .30, '#3B4B80', gap=2)
    p.text(w * .40, h * .72, '樱花道尽头，来看看未来的教室', h * .15, '#7A6FA8')
    p.rect(w * .79, h * .24, w * .97, h * .78, '#EE7FA4', 10)
    p.text(w * .88, h * .40, '学园前', h * .17, '#FFFFFF')
    p.text(w * .88, h * .62, '下车即到', h * .13, '#FFFFFF')


def d_door(s, bg='#3FBF7F'):
    def f(p):
        p.rect(0, 0, p.w, p.h, bg)
        p.text(p.w / 2, p.h * .47, s, p.h * .62, '#FFFFFF', gap=3)
    return f


def d_note(s, bg='#FFFFFF', fg='#3B4B80', line=True, k=.5):
    def f(p):
        p.rect(0, 0, p.w, p.h, bg)
        if line:
            p.rect(3, 3, p.w - 3, p.h - 3, None, 5, fg, 2.5)
        p.text(p.w / 2, p.h * .47, s, p.h * k, fg, gap=1)
    return f


def d_pinch(p):
    w, h = p.w, p.h
    p.rect(0, 0, w, h, '#FFD84F')
    p.poly([(w * .5, h * .08), (w * .9, h * .62), (w * .1, h * .62)], '#2B2E40')
    p.poly([(w * .5, h * .17), (w * .8, h * .57), (w * .2, h * .57)], '#FFD84F')
    p.line([(w * .5, h * .30), (w * .5, h * .44)], '#2B2E40', w * .07)
    p.ell(w * .5, h * .52, w * .04, w * .04, '#2B2E40')
    p.text(w * .5, h * .80, '小心夹手', h * .19, '#2B2E40')


def d_moquette(p):
    """座椅绒布：天蓝底，樱花和小菱形。"""
    w, h = p.w, p.h
    p.rect(0, 0, w, h, '#6F9FDB')
    for i in range(4):
        for j in range(4):
            x, y = (i + .5 * (j % 2) + .25) * w / 4, (j + .5) * h / 4
            if (i + j) % 2 == 0:
                for k in range(5):
                    a = k * 1.2566 - 1.5708
                    p.ell(x + math.cos(a) * w * .034, y + math.sin(a) * w * .034, w * .026, w * .026, '#F6C6D6')
                p.ell(x, y, w * .016, w * .016, '#FFF3D6')
            else:
                p.poly([(x, y - h * .04), (x + w * .028, y), (x, y + h * .04), (x - w * .028, y)], '#A9CDF2')


def d_hang(title, sub, bg, fg, deco):
    def f(p):
        w, h = p.w, p.h
        p.rect(0, 0, w, h, bg)
        if deco == 'sakura':
            rnd = np.random.RandomState(3)
            for _ in range(14):
                x, y, s, a = rnd.uniform(0, w), rnd.uniform(0, h), rnd.uniform(.05, .11) * h, rnd.uniform(0, 6.28)
                q = bez((0, -1), (.7, -.6), (.6, .6), (0, 1), 8) + bez((0, 1), (-.6, .6), (-.7, -.6), (0, -1), 8)
                p.poly([(x + (u * math.cos(a) - v * math.sin(a)) * s, y + (u * math.sin(a) + v * math.cos(a)) * s) for u, v in q], '#F6B9CD')
        elif deco == 'whale':
            whale(p, w * .80, h * .66, h * .20, '#3E77CE', '#BFDDF5', '#FFFFFF')
        elif deco == 'cone':
            cone(p, w * .84, h * .90, h * .36, ('#F7B6CB', '#FCF0CF'))
        p.text(w * .06, h * .34, title, h * .23, fg, 'lm')
        p.text(w * .06, h * .66, sub, h * .125, fg, 'lm', w='r')
    return f


def d_linemap(p):
    w, h = p.w, p.h
    p.rect(0, 0, w, h, '#FFFFFF')
    p.rect(0, 0, w, h * .2, '#3FBF7F')
    p.text(w * .03, h * .095, '镜原线', h * .15, '#FFFFFF', 'lm')
    st = ['海湾', '镜原', '学园前', '樱花道', '河堤公园', '神社口', '北山']
    y = h * .42
    p.line([(w * .06, y), (w * .94, y)], '#9CC8EE', h * .07)
    for i, s in enumerate(st):
        x = w * (.06 + .88 * i / (len(st) - 1))
        p.ell(x, y, h * .065, h * .065, '#FFFFFF', '#3B4B80', 2.5)
        p.text(x, h * .72, s, h * .15, '#3B4B80')


def d_dials(p):
    w, h = p.w, p.h
    p.rect(0, 0, w, h, '#23283B')
    for cx, r, c in ((w * .28, h * .40, '#A9D4F3'), (w * .72, h * .40, '#A9D4F3')):
        p.ell(cx, h * .52, r, r, '#2F3650', c, 2)
        for k in range(9):
            a = math.radians(150 + k * 30)
            p.line([(cx + math.cos(a) * r * .74, h * .52 + math.sin(a) * r * .74), (cx + math.cos(a) * r * .88, h * .52 + math.sin(a) * r * .88)], '#FFFFFF', 1.6)
        a = math.radians(200 if cx < w / 2 else 175)
        p.line([(cx, h * .52), (cx + math.cos(a) * r * .7, h * .52 + math.sin(a) * r * .7)], '#FF6A5C', 2.4)
        p.ell(cx, h * .52, r * .12, r * .12, '#FFFFFF')
    p.rect(w * .455, h * .30, w * .545, h * .74, '#3FBF7F', 3)


def d_screen(p):
    w, h = p.w, p.h
    p.rect(0, 0, w, h, '#23283B')
    p.rect(5, 5, w - 5, h - 5, '#EAF3FB', 4)
    p.line([(w * .1, h * .8), (w * .35, h * .55), (w * .55, h * .62), (w * .9, h * .2)], '#6CA8E0', 6)
    p.line([(w * .2, h * .15), (w * .42, h * .85)], '#D5DEEA', 4)
    p.ell(w * .55, h * .62, 6, 6, '#E6584F')


def d_grille(p):
    """进气格栅：深底横条。"""
    w, h = p.w, p.h
    p.rect(0, 0, w, h, '#2B2E40')
    n = 5
    for i in range(n):
        y = h * (i + .5) / n
        p.rect(0, y - h * .045, w, y + h * .045, '#565E78', 3)


def d_mesh(p):
    w, h = p.w, p.h
    p.rect(0, 0, w, h, '#2B2E40')
    s = h / 6
    for j in range(8):
        for i in range(int(w / s) + 3):
            x, y = (i + .5 * (j % 2)) * s, j * s * .87
            p.poly([(x + s * .36 * math.cos(math.radians(60 * k + 30)), y + s * .36 * math.sin(math.radians(60 * k + 30))) for k in range(6)], '#1D2032')
            p.d.line([tuple(p.k(x + s * .42 * math.cos(math.radians(60 * k + 30)), y + s * .42 * math.sin(math.radians(60 * k + 30)))) for k in range(7)], rgb('#4B5267'), 4)


def d_badge(ch, bg):
    def f(p):
        w, h = p.w, p.h
        p.rect(0, 0, w, h, bg)
        p.text(w / 2, h * .47, ch, h * .7, '#FFFFFF')
    return f


def d_keys(p):
    """仪表台按钮。"""
    w, h = p.w, p.h
    p.rect(0, 0, w, h, '#5E667D')
    for i in range(5):
        p.rect(w * (.06 + .18 * i), h * .2, w * (.2 + .18 * i), h * .55, ['#BCC6D9', '#BCC6D9', '#FF8A5C', '#BCC6D9', '#7FD6A6'][i], 3)
    for i in range(3):
        p.ell(w * (.2 + .3 * i), h * .8, h * .1, h * .1, '#2B2E40', '#BCC6D9', 2)


def d_waffle(p):
    w, h = p.w, p.h
    p.rect(0, 0, w, h, '#F6CF92')
    n = 6
    for i in range(-n, n * 2):
        a = i * w / n
        p.line([(a, 0), (a + w, h)], '#DFA45F', w * .020)
        p.line([(a + w * .008, 0), (a + w + w * .008, h)], '#FCE2B4', w * .008)
        p.line([(a, h), (a + w, 0)], '#DFA45F', w * .020)


def d_awning(p):
    """雨棚条纹：粉白相间。"""
    w, h = p.w, p.h
    n = 8
    for i in range(n):
        p.rect(w * i / n, 0, w * (i + 1) / n, h, '#F590B1' if i % 2 else '#FFFFFF')


def d_floor(p):
    w, h = p.w, p.h
    p.rect(0, 0, w, h, '#A7B0C4')
    rnd = np.random.RandomState(5)
    for _ in range(120):
        x, y = rnd.uniform(0, w), rnd.uniform(0, h)
        p.ell(x, y, 1.6, 1.6, ['#BCC5D6', '#8F99B0', '#C9D8E8'][rnd.randint(3)])


# 名字 → (宽, 高, 画法)；宽高是像素
DECALS = {
    'truck': (1024, 608, d_truck),
    'truck_rear': (384, 416, d_truck_rear),
    'taxi': (1024, 72, d_taxi),
    'taxi_note': (128, 96, d_taxi_note),
    'police': (1024, 152, d_police),
    'police_small': (320, 72, d_police_small),
    'menu': (304, 416, d_menu),
    'ice_side': (640, 296, d_ice_side),
    'ice_back': (320, 128, d_ice_back),
    'onigiri': (256, 256, d_onigiri),
    'onigiri_back': (256, 256, d_onigiri_back),
    'bus_mark': (448, 88, d_bus_mark),
    'bus_ad': (896, 200, d_bus_ad),
    'door_in': (128, 48, d_door('上车')),
    'door_out': (128, 48, d_door('下车', '#F79C4B')),
    'keep_off': (320, 64, d_note('保持车距', '#FFCD4A', '#3B4B80', False, .66)),
    'pinch': (96, 112, d_pinch),
    'moquette': (256, 256, d_moquette),
    'hang_a': (288, 176, d_hang('开放日', '私立潜川学园', '#FCE3EB', '#3B4B80', 'sakura')),
    'hang_b': (288, 176, d_hang('潜川物流', '准时送到', '#EAF3FB', '#2F4A86', 'whale')),
    'hang_c': (288, 176, d_hang('河堤公园', '小川雪糕车来了', '#E8F6EE', '#2F7A5F', 'cone')),
    'linemap': (640, 128, d_linemap),
    'dials': (192, 88, d_dials),
    'screen': (112, 72, d_screen),
    'grille': (256, 96, d_grille),
    'mesh': (256, 96, d_mesh),
    'keys': (160, 56, d_keys),
    'waffle': (256, 256, d_waffle),
    'awning': (256, 32, d_awning),
    'floor': (128, 128, d_floor),
    'no_head': (224, 48, d_note('镜原 1201', '#DCE9F7', '#3B4B80', False, .66)),
    'no_car': (224, 48, d_note('镜原 1202', '#DCE9F7', '#3B4B80', False, .66)),
    'line_mark': (288, 64, d_note('镜原线', '#3FBF7F', '#FFFFFF', False, .66)),
    'p_kei': (232, 76, plate('镜A·3C07K')),
    'p_sedan': (232, 76, plate('镜A·M2048')),
    'p_taxi': (232, 76, plate('镜A·T0427')),
    'p_van': (232, 76, plate('镜B·51F26')),
    'p_truck': (232, 76, plate('镜B·H1024', '#FFCD4A', '#2B2E40')),
    'p_bus': (232, 76, plate('镜A·00731', '#FFCD4A', '#2B2E40')),
    'p_ice': (232, 76, plate('镜C·7C0NE')),
    'p_police': (232, 76, plate('镜A·0307', '#F9FAFD', '#2B2E40', '警')),
    'p_scooter': (176, 88, plate('镜A·E52', '#3FBF7F')),
    'b_kei': (64, 64, d_badge('方', '#3B4B80')),
    'b_sedan': (64, 64, d_badge('汀', '#3B4B80')),
    'b_van': (64, 64, d_badge('箱', '#58B7B4')),
    'b_scooter': (64, 64, d_badge('团', '#F79C4B')),
}


def led(s, fg='#FFB53C', bg='#23252F', k=.72, gap=8):
    def f(p):
        p.rect(0, 0, p.w, p.h, bg)
        p.text(p.w / 2, p.h * .48, s, p.h * k, fg, gap=gap)
        # 点阵的行列暗线
        a = np.asarray(p.im).copy().astype(float)
        st = max(3, int(round(p.S * p.h / 34)))
        a[::st] = a[::st] * .55 + np.array(rgb(bg)) * .45
        a[:, ::st] = a[:, ::st] * .55 + np.array(rgb(bg)) * .45
        p.im = Image.fromarray(a.astype(np.uint8))
    return f


def s_taxi(p):
    w, h = p.w, p.h
    p.rect(0, 0, w, h, '#FFF6DA')
    p.rect(0, h * .80, w, h, '#FFB53C')
    p.text(w / 2, h * .40, '镜原交通', h * .60, '#2F4A86', gap=4)


def s_ice(p):
    w, h = p.w, p.h
    p.rect(0, 0, w, h, '#FFF4DF')
    p.rect(6, 6, w - 6, h - 6, None, 18, '#F590B1', 6)
    p.text(w / 2, h * .48, '冰淇淋', h * .66, '#EE5F8E', gap=14)


SIGNS = {
    'led_bus': (1008, 128, led('镜原环线 学园前', gap=14)),
    'led_bus_side': (640, 96, led('镜原环线 学园前', gap=6)),
    'led_bus_rear': (320, 96, led('镜原环线', gap=6)),
    'led_train': (512, 96, led('普通 学园前', gap=8)),
    'led_train_side': (448, 80, led('镜原线 普通 学园前', gap=1, k=.56)),
    'led_empty': (160, 72, led('空车', '#FF6A5C', gap=8)),
    'led_police': (448, 72, led('镜原交警', '#FFFFFF', '#2B3350', gap=20)),
    'led_no': (160, 96, led('1201', '#FFFFFF', '#2B3350', gap=1, k=.60)),
    'taxi': (448, 112, s_taxi),
    'ice': (512, 144, s_ice),
}


def _shelf(items, size, y0):
    """按高度从大到小摆成一排排。"""
    out, x, y, row = {}, 0, y0, 0
    for n, (w, h, _) in sorted(items.items(), key=lambda kv: (-kv[1][1], -kv[1][0], kv[0])):
        if x + w + 8 > size:
            x, y, row = 0, y + row + 8, 0
        assert y + h <= size, ('图集放不下', n, y + h)
        out[n] = (x + 4, y + 4, w, h)
        x += w + 8
        row = max(row, h)
    return out


_COLS = KIT // CELL
_NAMES = list(SW)
_ROWS = math.ceil(len(_NAMES) / _COLS)
POS = _shelf(DECALS, KIT, _ROWS * CELL)
SPOS = _shelf(SIGNS, 1024, 0)


def swatch(name):
    i = _NAMES.index(name)
    x, y = (i % _COLS) * CELL, (i // _COLS) * CELL
    m = 12
    return (x + m) / KIT, 1 - (y + CELL - m) / KIT, (x + CELL - m) / KIT, 1 - (y + m) / KIT


def rect(name, sign=False):
    x, y, w, h = (SPOS if sign else POS)[name]
    s = 1024 if sign else KIT
    e = .75
    return (x + e) / s, 1 - (y + h - e) / s, (x + w - e) / s, 1 - (y + e) / s


def decal(name, o, ux, uy, w, h, sign=False, tile=None):
    """平面投影：以 o 为左下角、ux 朝右、uy 朝上、w×h 米的一张贴花 → uv(P, N)。"""
    u0, v0, u1, v1 = rect(name, sign)
    o, ux, uy = (np.asarray(k, float) for k in (o, ux, uy))

    def f(P, N=None):
        q = np.asarray(P, float) - o
        a, b = np.clip(q @ ux / w, 0, 1), np.clip(q @ uy / h, 0, 1)
        return np.stack([u0 + (u1 - u0) * a, v0 + (v1 - v0) * b], -1)
    return f


def fit(name, sign=False, flip=False):
    """把 slab 正面的局部 xy（以自身包围盒）铺满一张贴花。"""
    u0, v0, u1, v1 = rect(name, sign)

    def f(q):
        q = np.asarray(q, float)
        lo, hi = q.min(0), q.max(0)
        a = (q - lo) / (hi - lo)
        if flip:
            a[:, 0] = 1 - a[:, 0]
        return np.stack([u0 + (u1 - u0) * a[:, 0], v0 + (v1 - v0) * a[:, 1]], 1)
    return f


LAMP = {'bowl': (0, 0, 256, 256), 'rib': (256, 0, 256, 128), 'plain': (256, 128, 256, 128)}


def lamp_uv(cell, a, b):
    """灯罩花纹：a、b 是 0–1。"""
    x, y, w, h = LAMP[cell]
    e = 3
    a, b = np.clip(a, 0, 1), np.clip(b, 0, 1)
    return np.stack([(x + e + (w - 2 * e) * a) / 512, 1 - (y + h - e - (h - 2 * e) * b) / 256], -1)


def paint_uv(P, N, zz):
    """车漆：竖直方向按 裙边 / 肩线 / 车顶 对齐；朝上的面用右半张。"""
    z = np.interp(P[..., 2], [zz[0], zz[1], zz[2]], [.04, .60, .96])
    up = (np.abs(N[..., 2]) > .72).mean(-1, keepdims=True) > .5
    u = np.where(up, .75 + .2 * np.sin(P[..., 1] * .5), .25 + .22 * np.sin(P[..., 1] * .55 + .4))
    return np.stack([u, z], -1)


# ------------------------------------------------------------------ 出图

def _kit():
    im = Image.new('RGB', (KIT, KIT), rgb('#8A92A8'))
    for i, n in enumerate(_NAMES):
        x, y = (i % _COLS) * CELL, (i // _COLS) * CELL
        c = np.array(rgb(SW[n]), float)
        g = np.linspace(1.0, .93, CELL)[:, None]
        cool = np.linspace(0, 1, CELL)[:, None]
        a = c[None] * g + np.array([-2., -1, 5])[None] * cool
        im.paste(Image.fromarray(np.repeat(np.clip(a, 0, 255).astype(np.uint8)[:, None], CELL, 1)), (x, y))
    for n, (w, h, f) in DECALS.items():
        x, y, _, _ = POS[n]
        p = Pen(w, h)
        f(p)
        t = p.done()
        _bleed(im, t, x, y)
    return im


def _bleed(im, t, x, y, m=4):
    """贴花四周外扩几个像素，远处取低级 mip 时不串色。"""
    w, h = t.size
    big = t.resize((w + 2 * m, h + 2 * m), Image.NEAREST, box=(0, 0, w, h))
    im.paste(big, (x - m, y - m))
    im.paste(t.crop((0, 0, w, 1)).resize((w, m)), (x, y - m))
    im.paste(t.crop((0, h - 1, w, h)).resize((w, m)), (x, y + h))
    im.paste(t.crop((0, 0, 1, h)).resize((m, h)), (x - m, y))
    im.paste(t.crop((w - 1, 0, w, h)).resize((m, h)), (x + w, y))
    im.paste(t, (x, y))


def _sign():
    im = Image.new('RGB', (1024, 1024), rgb('#23252F'))
    for n, (w, h, f) in SIGNS.items():
        x, y, _, _ = SPOS[n]
        p = Pen(w, h)
        f(p)
        _bleed(im, p.done(), x, y)
    return im


def _soft(d, w):
    t = np.clip(d / w * .5 + .5, 0, 1)
    return t * t * (3 - 2 * t)


def _lamp():
    y, x = np.mgrid[0:256, 0:256] + .5
    r = np.hypot(x - 128, y - 128) / 128
    a = np.arctan2(y - 128, x - 128)
    v = np.where(r < .30, 1.0, .86 + .07 * np.sign(np.sin(a * 9)))
    v = np.where((r > .30) & (r < .36), .74, v)
    v = np.where(r > .90, .80, v)
    hl = _soft(.10 - np.abs(np.hypot(x - 128, y - 128) / 128 - .66), .03) * _soft(.55 - np.abs(a + 2.2), .08)
    v = np.maximum(v, hl)
    out = np.full((256, 512), 1.0)
    out[:, :256] = v
    y, x = np.mgrid[0:128, 0:256] + .5
    rib = .90 + .10 * np.sign(np.sin(x / 256 * math.tau * 10))
    rib = np.where((y > 20) & (y < 34), 1.0, rib)
    out[:128, 256:] = np.where((y < 6) | (y > 122), .82, rib)
    out[128:, 256:] = .96 + .04 * _soft(40 - np.abs(y - 44), 6)
    return Image.fromarray((np.clip(out, 0, 1) * 255).round().astype(np.uint8)).convert('RGB').filter(ImageFilter.GaussianBlur(.6))


def _paint():
    h, w = 512, 256
    v = 1 - (np.arange(h) + .5) / h
    v = np.repeat(v[:, None], w, 1)
    u = np.repeat((np.arange(w) + .5)[None] / w, h, 0)
    side = .945 - .05 * np.clip((.36 - v) / .32, 0, 1)
    edge = .395 + .022 * np.sin(u * math.tau * 2.0) + .012 * np.sin(u * math.tau * 5 + 1)
    side = np.where(v < .62, side + (1 - side) * _soft(v - edge, .010), .985)
    side = np.where(v > .62, .985 + .015 * np.clip((v - .62) / .3, 0, 1), side)
    top = np.full_like(v, 1.0)
    g = np.where(u < .5, side, top)
    # 暗处略偏冷，像手绘上色
    k = (1 - g)[..., None]
    rgbv = np.stack([g, g, g], -1) - k * np.array([.10, .05, -.25])
    return Image.fromarray((np.clip(rgbv, 0, 1) * 255).round().astype(np.uint8))


def _glass():
    n = 256
    y, x = np.mgrid[0:n, 0:n] + .5
    t = ((x + y * .62) / n) % 1.0
    v = np.full((n, n), .80)
    for c, w in ((.24, .085), (.385, .022), (.80, .045)):
        d = np.abs((t - c + .5) % 1 - .5)
        v = np.maximum(v, .80 + .20 * _soft(w - d, .012))
    v = v + .04 * (1 - y / n)
    return Image.fromarray((np.clip(v, 0, 1) * 255).round().astype(np.uint8)).convert('RGB')


def write(folder):
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    for n, f in (('kit.png', _kit), ('sign.png', _sign), ('lamp.png', _lamp), ('paint.png', _paint), ('glass.png', _glass)):
        f().save(folder / n, optimize=True)


if __name__ == '__main__':
    import sys
    write(sys.argv[1])
