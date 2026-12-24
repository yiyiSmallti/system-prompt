"""主角家的贴图：home.png（小物件图集）、surf.png（墙面、瓷砖、布料）、wood.png、floor.png、city.png（窗外）、screen.png（屏幕）"""
import math
import random

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from geo import fbm, noise2, seed_of
from paint import *

HOME = []


def art(name, w, h, S=3):
    def deco(fn):
        HOME.append((name, w, h, fn, S))
        return fn
    return deco


# ------------------------------------------------------------ 海报

def _city_sil(c, y, rng, col, wincol, hmin, hmax, x0=0, x1=None, lit=.3, step=(10, 26)):
    x1 = c.w if x1 is None else x1
    x = x0 - 4
    while x < x1:
        w, h = rng.uniform(*step), rng.uniform(hmin, hmax)
        c.rect(x, y - h, x + w, c.h, col)
        if rng.random() < .3:
            c.rect(x + w * .3, y - h - 5, x + w * .5, y - h, col)
        for a in range(int(h / 6)):
            for b in range(int(w / 5)):
                if rng.random() < lit:
                    c.rect(x + 2 + b * 5, y - h + 3 + a * 6, x + 4.4 + b * 5, y - h + 6 + a * 6, wincol)
        x += w * rng.uniform(.8, 1.15)


@art('poster_sunset', 330, 480)
def _(c):
    c.grad(0, 0, 330, 480, [(0, '#2D2C66'), (.25, '#5B4396'), (.46, '#B4599A'), (.62, '#F0866F'), (.72, '#FFC683'), (1, '#FFD9A0')])
    c.glow(206, 338, 120, '#FFE9B0', 210, 1.6)
    t = ('#4B3676', '#8A4C8E', '#F2A08C')
    sky_clouds(c, 330, 480, [(60, 90, 260, 46, 3), (280, 150, 240, 40, 8), (90, 214, 250, 34, 5), (270, 262, 200, 26, 12), (120, 300, 230, 18, 9)], t, False, thr=(.0, .62), base=.5)
    c.circ(206, 338, 15, '#FFF6D6')
    r = random.Random(4)
    _city_sil(c, 402, r, '#8A4F86', '#FFD79A', 14, 52, lit=.10)
    _city_sil(c, 432, r, '#54376F', '#FFD07E', 20, 66, lit=.22)
    _city_sil(c, 470, r, '#2C2450', '#FFC25E', 18, 58, lit=.26, step=(16, 38))
    c.text(318, 452, '镜原写真展', 15, '#FFFFFF', 'b', 'rm', .08)
    c.text(318, 467, 'DUSK / 2026', 8, '#FFE2C0', 'b', 'rm', .12)


@art('poster_tree', 200, 300)
def _(c):
    c.grad(0, 0, 200, 300, [(0, '#24508C'), (.5, '#4C8CC4'), (.8, '#A9D8E6'), (1, '#D8F0E8')])
    for i in range(40):
        r = random.Random(i)
        c.circ(r.uniform(0, 200), r.uniform(0, 160), r.uniform(.5, 1.2), '#FFFFFFB0')
    c.poly([(0, 262), (60, 250), (130, 256), (200, 244), (200, 300), (0, 300)], '#2F6A72')
    c.poly([(92, 262), (98, 190), (104, 190), (114, 262)], '#2A3A5C')
    for a, b in ((60, 170), (140, 160), (100, 120)):
        c.line([(100, 210), (a, b)], '#2A3A5C', 4)
    rng = random.Random(2)
    P = crown(100, 124, 86, rng, 44, .95)
    S = c.S
    c.layer(puffs(200 * S, 300 * S, [(a * S, b * S, q * S * .8, d * S) for a, b, q, d in P], ('#1F4A74', '#2F7C94', '#7CC9BE'), gy=.3))
    for i in range(26):
        c.circ(rng.uniform(20, 180), rng.uniform(150, 285), rng.uniform(1, 2.2), '#FFF3B0')
    c.text(100, 288, '一棵树的四季 · 夏', 9, '#F4FBF4', 's')


@art('poster_tower', 330, 440)
def _(c):
    c.grad(0, 0, 330, 440, [(0, '#1E3A6E'), (.35, '#3E6CA8'), (.6, '#E79A7E'), (.74, '#FFD08C'), (1, '#FFE4B4')])
    sky_clouds(c, 330, 440, [(80, 120, 260, 44, 21), (270, 190, 240, 36, 22), (110, 250, 240, 22, 23)], ('#3C4F8C', '#B06C8E', '#FFC39C'), False, thr=(.0, .6), base=.5)
    r = random.Random(9)
    _city_sil(c, 360, r, '#8D6A8E', '#FFE2A8', 16, 54, lit=.12)
    x = 206
    c.poly([(x - 30, 440), (x - 9, 250), (x + 9, 250), (x + 30, 440)], '#33345F')
    for i in range(7):
        y = 262 + i * 25
        w = 9 + (y - 250) * .11
        c.line([(x - w, y), (x + w + 2, y + 22)], '#6A5F8C', 1.6)
        c.line([(x + w, y), (x - w - 2, y + 22)], '#6A5F8C', 1.6)
    c.rect(x - 19, 236, x + 19, 252, '#33345F', 3)
    for i in range(6):
        c.rect(x - 16 + i * 5.6, 241, x - 12.6 + i * 5.6, 247, '#FFD98A')
    c.rect(x - 6, 170, x + 6, 238, '#33345F')
    c.rect(x - 11, 160, x + 11, 172, '#33345F', 2)
    c.rect(x - 2, 92, x + 2, 162, '#33345F')
    c.circ(x, 92, 3.5, '#FF7B6B')
    c.glow(x, 92, 22, '#FF8A7A', 150)
    _city_sil(c, 402, r, '#4A4273', '#FFD07E', 14, 50, lit=.24)
    _city_sil(c, 436, r, '#28264E', '#FFC25E', 14, 44, lit=.25, step=(16, 36))
    c.text(22, 34, '镜原塔', 30, '#FFFFFF', 's', 'lm', .1)
    c.text(24, 58, '点灯三十年纪念', 11, '#E6F0FF', 'b', 'lm', .15)


# ------------------------------------------------------------ 拍立得照片

def _pola(c, fn, cap=''):
    c.rect(0, 0, 100, 116, '#FFFEFA')
    t = Cv(88, 88, '#BFE0F6', c.S)
    fn(t)
    c.paste(t.im, 6, 6)
    if cap:
        c.text(50, 105, cap, 11.5, '#4A4F66', 'h')


def _ph(name, cap):
    def deco(fn):
        HOME.append((name, 100, 116, lambda c: _pola(c, fn, cap), 3))
        return fn
    return deco


def _pf(t, P, tones, gy=.2):
    S = t.S
    t.layer(puffs(t.w * S, t.h * S, [(a * S, b * S, q * S, d * S) for a, b, q, d in P], tones, gy=gy))


@_ph('ph1', '樱花道')
def _(t):
    t.grad(0, 0, 88, 88, [(0, '#8CC8F0'), (.6, '#E6F4FB')])
    t.poly([(36, 50), (52, 50), (80, 88), (8, 88)], '#D8CFC8')
    r = random.Random(1)
    for x, y, q in ((8, 34, 26), (80, 34, 26), (24, 44, 13), (64, 44, 13)):
        t.rect(x - 1.6, y, x + 1.6, y + q * 1.6, '#7A5C55')
        _pf(t, crown(x, y, q, r, 14), SAKURA)
    for i in range(24):
        t.circ(r.uniform(6, 82), r.uniform(56, 86), 1, '#F7C6D6')


@_ph('ph2', '海')
def _(t):
    t.grad(0, 0, 88, 46, [(0, '#7DB9EA'), (1, '#E9F5FB')])
    t.grad(0, 46, 88, 88, [(0, '#5FA6D8'), (1, '#2F6FB0')])
    sky_clouds(t, 88, 88, [(26, 40, 46, 16, 3), (74, 36, 40, 12, 4)], ('#A9C4E4', '#E2EDF8', '#FFFFFF'), False)
    t.poly([(44, 66), (40, 54), (30, 48), (42, 49), (46, 53), (50, 48), (62, 46), (53, 54), (50, 66)], '#33507E')
    for i in range(9):
        t.line([(6 + i * 9, 58 + (i * 7) % 26), (14 + i * 9, 58 + (i * 7) % 26)], '#BFE0F4', 1)


@_ph('ph3', '门口的猫')
def _(t):
    t.rect(0, 0, 88, 88, '#CFE3D0')
    t.rect(0, 58, 88, 88, '#C9BFB4')
    t.rect(0, 0, 30, 58, '#F0E2CC')
    t.circ(50, 64, 19, '#F0A552', 15)
    t.circ(50, 42, 13, '#F5B063')
    t.poly([(38, 36), (40, 24), (48, 31)], '#F0A552'); t.poly([(62, 36), (60, 24), (52, 31)], '#F0A552')
    for x in (45, 55):
        t.circ(x, 42, 2.2, '#39405A')
    t.poly([(48.5, 46), (51.5, 46), (50, 48)], '#D86A6A')
    for i in range(3):
        t.line([(44 + i * 6, 31), (45 + i * 5, 35)], '#D98533', 1.6)
    t.line([(66, 70), (76, 66), (76, 54)], '#F0A552', 5)


@_ph('ph4', '第一天')
def _(t):
    t.grad(0, 0, 88, 88, [(0, '#9AD0F2'), (1, '#F2F8FB')])
    t.rect(22, 30, 66, 62, '#F6F0E4'); t.rect(38, 16, 50, 32, '#F6F0E4'); t.circ(44, 24, 4, '#FFFFFF'); t.ring(44, 24, 4, '#6F7C98', 1)
    for i in range(5):
        for j in range(2):
            t.rect(25 + i * 8, 36 + j * 11, 30 + i * 8, 43 + j * 11, '#87AECF')
    for x in (12, 68):
        t.rect(x, 44, x + 9, 84, '#C98C70')
    r = random.Random(4)
    _pf(t, crown(6, 34, 18, r, 12) + crown(84, 32, 18, r, 12), SAKURA)
    t.rect(0, 80, 88, 88, '#CFC8C2')
    t.rect(18, 50, 70, 58, '#FFFFFF'); t.text(44, 54, '欢迎入学', 6.5, '#DB5452', 'b')


@_ph('ph5', '天台')
def _(t):
    t.grad(0, 0, 88, 88, [(0, '#6FB4EA'), (.7, '#DDF0FA')])
    sky_clouds(t, 88, 88, [(60, 50, 60, 26, 8)], ('#AFC8E8', '#E4EEF9', '#FFFFFF'), False)
    t.rect(0, 70, 88, 88, '#C9CDD6')
    t.rect(14, 30, 42, 58, '#E9EDF2', 3); t.rect(34, 30, 42, 58, '#C3CBD8', 3)
    for x in (16, 28, 40):
        t.line([(x, 58), (x, 72)], '#8C97AC', 2)
    for i in range(12):
        t.line([(i * 8, 62), (i * 8, 80)], '#9FB0C4', .8)
    t.line([(0, 62), (88, 62)], '#9FB0C4', 1.4)


@_ph('ph6', '她的午饭')
def _(t):
    t.rect(0, 0, 88, 88, '#E9D3B4')
    for i in range(6):
        t.line([(0, 12 + i * 15), (88, 10 + i * 15)], '#D9BC96', 1)
    t.circ(44, 50, 33, '#3F4F78', 27); t.circ(44, 47, 29, '#FFFFFF', 22)
    r = random.Random(6)
    _pf(t, [(44 + r.uniform(-22, 22), 42 + r.uniform(-13, 11), r.uniform(6, 10), 0) for _ in range(34)], ('#D9DCE8', '#F6F5F2', '#FFFFFF'))
    t.circ(44, 34, 4, '#D9534F')
    t.line([(66, 84), (84, 40)], '#A9744A', 2.4); t.line([(72, 86), (88, 46)], '#A9744A', 2.4)


@_ph('ph7', '')
def _(t):
    t.grad(0, 0, 88, 88, [(0, '#1D2550'), (1, '#3C3F7C')])
    r = random.Random(7)
    for i in range(24):
        t.circ(r.uniform(0, 88), r.uniform(20, 88), r.uniform(2, 8), rgba(r.choice(['#FFC46B', '#FF8A8A', '#7FD0F0', '#FFE9B0', '#8AE0B0']), 120))
    t.poly([(40, 88), (42, 40), (46, 40), (48, 88)], '#141A3A')
    t.circ(44, 38, 6, '#FFF0C0'); t.glow(44, 38, 24, '#FFE0A0', 170)


@_ph('ph8', '16:42 的车')
def _(t):
    t.grad(0, 0, 88, 88, [(0, '#8FCDF2'), (.55, '#F2F6F6'), (.56, '#A8C98A'), (1, '#86B06C')])
    t.poly([(0, 74), (88, 60), (88, 66), (0, 84)], '#B9A99A')
    t.poly([(0, 34), (70, 42), (70, 64), (0, 72)], '#F4F6F8'); t.poly([(70, 42), (80, 46), (80, 62), (70, 64)], '#D5DEE8')
    t.poly([(0, 58), (70, 56), (70, 60), (0, 64)], '#7EA7D8')
    for i in range(5):
        t.poly([(4 + i * 13, 42 + i * 1.1), (13 + i * 13, 43 + i * 1.1), (13 + i * 13, 53 + i * .2), (4 + i * 13, 54 + i * .2)], '#5C7FA8')


@_ph('ph9', '河堤')
def _(t):
    t.grad(0, 0, 88, 88, [(0, '#7C6BB4'), (.35, '#F09A86'), (.55, '#FFD79A'), (.56, '#F0A878'), (1, '#6F5E9C')])
    t.circ(60, 46, 7, '#FFF4D0'); t.glow(60, 46, 26, '#FFE6A8', 170)
    for i in range(8):
        t.line([(60 - i * 2.4, 54 + i * 4), (60 + i * 2.4, 54 + i * 4)], '#FFE9BE', 1.2)
    t.poly([(0, 88), (0, 62), (30, 72), (46, 88)], '#3F3A66')
    t.rect(12, 46, 15, 68, '#2E2B52'); t.circ(13.5, 43, 3.6, '#2E2B52')


@_ph('ph10', '')
def _(t):
    t.grad(0, 0, 88, 88, [(0, '#4E9BE0'), (1, '#BFE3F8')])
    sky_clouds(t, 88, 88, [(30, 84, 80, 40, 14), (84, 78, 50, 30, 15)], ('#A6C3E8', '#E0ECF9', '#FFFFFF'), False)
    t.line([(8, 40), (70, 12)], '#FFFFFFC8', 2.4); t.poly([(70, 12), (77, 8), (74, 14)], '#FFFFFF')


@_ph('ph11', '下雨了')
def _(t):
    t.grad(0, 0, 88, 88, [(0, '#8E9DB8'), (1, '#B9C5D4')])
    r = random.Random(3)
    for i in range(50):
        x, y = r.uniform(0, 88), r.uniform(0, 88)
        t.line([(x, y), (x - 2, y + 8)], '#DCE6F0A0', .8)
    t.pie(44, 46, 26, 180, 360, '#F2C14E'); t.pie(44, 46, 26, 225, 270, '#FFD978'); t.pie(44, 46, 26, 300, 330, '#DDAA45')
    t.line([(44, 46), (44, 72)], '#5A4A44', 1.8)
    t.rect(0, 76, 88, 88, '#7E8CA6')


@_ph('ph12', '自拍失败')
def _(t):
    t.rect(0, 0, 88, 88, '#F1DDC8')
    t.circ(50, 60, 40, '#F6D3BC'); t.circ(44, 34, 34, '#2B2D38', 26)
    for i in range(6):
        t.line([(20 + i * 10, 40), (24 + i * 9, 56)], '#2B2D38', 5)
    t.circ(66, 62, 4, '#4A4D57'); t.rect(0, 0, 88, 88, '#FFFFFF30')


# ------------------------------------------------------------ 书

BOOKS = [('数学 必修二', '#4F78B8', '#FFFFFF'), ('物理 必修一', '#3F9AA6', '#FFFFFF'), ('语文 下册', '#C9574E', '#FFF2D8'),
         ('英语 高二', '#F2B950', '#3A3F55'), ('化学 必修一', '#6FA85E', '#FFFFFF'), ('世界史', '#8D6B57', '#FCE9C8'),
         ('地理图册', '#5BA6B8', '#FFFFFF'), ('信息技术', '#4B5268', '#8FF0B8'), ('深海来信', '#2F4F86', '#D8ECFF'),
         ('三点零分', '#2E3140', '#F6C6D6'), ('鱼片与鲸', '#9CC8EE', '#26345A'), ('群青色的网', '#3A58A8', '#FFFFFF'),
         ('夏日缓存', '#F7E3A8', '#C9674E'), ('丢包少年 1', '#F08A78', '#FFFFFF'), ('丢包少年 2', '#5B8FD0', '#FFFFFF'),
         ('丢包少年 3', '#6FBF8C', '#FFFFFF'), ('丢包少年 4', '#F3A052', '#FFFFFF'), ('丢包少年 5', '#8C7CC4', '#FFFFFF'),
         ('丢包少年 6', '#EE92AE', '#FFFFFF'), ('樱花道漫步', '#F6C6D6', '#8A3F58'), ('镜原地图集', '#E9E3D6', '#4B5268'),
         ('取景框', '#F4EFE4', '#2E3140'), ('摄影入门', '#3B3F4B', '#F7C25B'), ('光圈与快门', '#DB5452', '#FFFFFF'),
         ('长曝光', '#26345A', '#9CC8EE'), ('胶片笔记', '#CFA06C', '#4A332A'), ('猫的构图', '#F7C25B', '#5B3D32'),
         ('星空拍摄指南', '#3C3F7C', '#FFE9B0'), ('从零写代码', '#2F4238', '#7DF0A8'), ('提示词的礼貌', '#A9DCC8', '#2F4238'),
         ('机器会做梦吗', '#6C6F9C', '#FFFFFF'), ('白米饭一百种', '#FFFDF6', '#C9574E'), ('晚安程序', '#33456F', '#CFE6F7'),
         ('云的图鉴', '#CFE6F7', '#33456F'), ('天台日记', '#8DB79A', '#FFFFFF'), ('城市散步', '#DDAA45', '#FFFFFF'),
         ('转学生手册', '#FFFFFF', '#3FA06C'), ('速写本', '#5B3D32', '#F0DEC0'), ('相册 2024', '#B4B6BC', '#2E3140'), ('相册 2025', '#C97B5A', '#FFFFFF')]


def _spine(i):
    t, bg, fg = BOOKS[i]

    def fn(c):
        w, h = c.w, c.h
        c.rect(0, 0, w, h, bg)
        c.grad(0, 0, w, h, [(0, rgba('#FFFFFF', 0)), (.12, rgba('#FFFFFF', 46)), (.5, rgba('#FFFFFF', 0)), (.86, rgba('#1E2246', 0)), (1, rgba('#1E2246', 52))], True)
        k = i % 5
        if k == 0:
            c.rect(0, 12, w, 17, fg); c.rect(0, h - 26, w, h - 22, fg)
        elif k == 1:
            c.rect(0, 0, w, 24, tone(bg, .82)); c.circ(w / 2, 12, w * .22, fg)
        elif k == 2:
            c.rect(0, h - 40, w, h, tone(bg, 1.14)); c.rect(0, h - 41, w, h - 39.5, fg)
        elif k == 3:
            c.rect(w * .12, 8, w * .88, h - 34, tone(bg, 1.08), 2)
        else:
            c.rect(0, 20, w, 22, fg); c.rect(0, 25, w, 26, fg)
        n = len(t.replace(' ', ''))
        sz = min(w * .66, (h - 74) / (n * 1.06))
        s = t.replace(' ', '')
        for j, ch in enumerate(s):
            c.text(w / 2, 36 + sz * .5 + j * sz * 1.06, ch, sz, fg, 'b')
        c.rect(w * .3, h - 16, w * .7, h - 11, fg, 1)
    return fn


for _i in range(len(BOOKS)):
    HOME.append(('book%d' % _i, 22 + (_i * 7) % 15 + (8 if _i > 36 else 0), 190, _spine(_i), 3))


@art('cover_math', 118, 160)
def _(c):
    c.rect(0, 0, 118, 160, '#4F78B8')
    for i in range(12):
        c.line([(i * 10, 0), (i * 10, 160)], '#6A90CA', .6)
    for i in range(16):
        c.line([(0, i * 10), (118, i * 10)], '#6A90CA', .6)
    c.line([(x, 118 - 40 * math.sin(x / 18)) for x in range(0, 119, 2)], '#F7C25B', 2.4)
    c.line([(x, 118 - 30 * math.cos(x / 14)) for x in range(0, 119, 2)], '#F6C6D6', 2)
    c.rect(0, 20, 118, 62, '#FFFFFF'); c.text(59, 34, '数学', 21, '#33456F', 'b', sp=.3); c.text(59, 52, '必修 第二册', 9.5, '#4F78B8', 'b')


@art('cover_code', 118, 160)
def _(c):
    c.rect(0, 0, 118, 160, '#24332C')
    for i, s in enumerate(['def hello():', '    print("你好")', '', 'while 醒着:', '    写一行()', '    改三行()']):
        c.text(10, 74 + i * 13, s, 8.6, '#6FE0A0' if i % 2 else '#A8F0C6', 'm', 'lm')
    c.text(59, 26, '从零写代码', 17.5, '#FFFFFF', 'b'); c.rect(14, 42, 104, 44, '#3FBF7F'); c.text(59, 54, '写到第三天，它活了', 8.4, '#CDEBDA', 'b')


@art('cover_photo', 128, 168)
def _(c):
    c.grad(0, 0, 128, 168, [(0, '#F7C9A8'), (.6, '#F29A8E'), (1, '#5C5A9C')])
    c.poly([(0, 168), (0, 120), (40, 100), (78, 126), (128, 104), (128, 168)], '#3C3F7C')
    c.circ(88, 78, 15, '#FFF3D0')
    c.text(64, 24, '镜头月刊', 24, '#FFFFFF', 'b', sp=.04); c.text(64, 44, '4 月号  特集：夜里三点拍什么', 7.6, '#FFFFFF', 'b')
    c.text(8, 150, '¥680 token', 7, '#FFFFFF', 'b', 'lm'); c.rect(92, 142, 122, 160, '#FFFFFF')
    for i in range(13):
        c.rect(94 + i * 2.1, 144, 94.9 + i * 2.1 + (i % 3) * .4, 158, '#2E3140')


@art('cover_manga', 92, 130)
def _(c):
    c.rect(0, 0, 92, 130, '#F08A78')
    for i in range(18):
        a = i * math.tau / 18
        c.poly([(46, 74), (46 + 120 * math.cos(a), 74 + 120 * math.sin(a)), (46 + 120 * math.cos(a + .17), 74 + 120 * math.sin(a + .17))], '#F6A08E')
    c.circ(46, 78, 24, '#F6D3BC'); c.pie(46, 70, 27, 180, 360, '#33456F')
    for i in range(5):
        c.poly([(22 + i * 10, 68), (32 + i * 10, 68), (26 + i * 10, 82)], '#33456F')
    c.circ(37, 84, 3, '#2E3140'); c.circ(55, 84, 3, '#2E3140'); c.line([(41, 93), (51, 93)], '#B4574E', 1.6)
    c.rect(20, 104, 72, 130, '#5B8FD0', 5)
    c.text(46, 18, '丢包少年', 18.5, '#FFFFFF', 'k', st=1.6, sc='#33456F'); c.text(78, 40, '7', 20, '#FBDD78', 'k', st=1.4, sc='#33456F')


# ------------------------------------------------------------ 纸、便条

def _paper(c, col='#FFFDF6'):
    c.rect(0, 0, c.w, c.h, col)


@art('calendar', 170, 226)
def _(c):
    _paper(c)
    c.grad(0, 0, 170, 82, [(0, '#8CC8F0'), (1, '#E8F4FA')])
    r = random.Random(11)
    S = c.S
    P = crown(18, 26, 44, r, 26) + crown(158, 20, 38, r, 22)
    a = puffs(170 * S, 82 * S, [(p * S, q * S, w * S * .8, d * S) for p, q, w, d in P], SAKURA)
    c.im.alpha_composite(Image.fromarray(a.astype(np.uint8), 'RGBA'), (0, 0))
    for i in range(20):
        c.circ(r.uniform(30, 150), r.uniform(20, 78), 1.2, '#FBD9E3')
    c.rect(0, 0, 170, 9, '#5B8FD0')
    for i in range(12):
        c.circ(11 + i * 13.5, 4.5, 1.8, '#FFFFFF')
    c.text(16, 98, '4', 26, '#E07A9A', 'b', 'lm'); c.text(36, 101, '月 / 2026', 10, '#4B5268', 'b', 'lm')
    for i, d in enumerate('一二三四五六日'):
        c.text(16 + i * 23, 122, d, 9, '#DB5452' if i == 6 else '#5B8FD0' if i == 5 else '#6A7790', 'b')
    for d in range(1, 31):
        k = d + 1  # 2026-04-01 是周三
        x, y = 16 + (k % 7) * 23, 140 + (k // 7) * 18
        if d == 7:
            c.ring(x, y, 9, '#DB5452', 1.6)
        if d == 8:
            c.circ(x, y, 8.6, '#CBBDEB')
        c.text(x, y, str(d), 9.5, '#DB5452' if k % 7 == 6 else '#5B8FD0' if k % 7 == 5 else '#3A3F55', 'b')
    c.text(150, 100, '转学第一天', 9, '#DB5452', 'h', 'rm', ang=0)


@art('timetable', 200, 148)
def _(c):
    _paper(c)
    c.rect(0, 0, 200, 22, '#3FBF7F'); c.text(100, 11, '2年C班  课程表', 12, '#FFFFFF', 'b', sp=.06)
    sub = ['数学 英语 语文 编程 物理', '语文 数学 化学 英语 数学', '英语 物理 数学 语文 历史', '编程 语文 英语 数学 体育', '体育 化学 历史 物理 音乐', '班会 音乐 地理 综合 综合']
    col = dict(数学='#CFE0F6', 英语='#FCE7B4', 语文='#F9D6CF', 编程='#CDEFDC', 物理='#CDEBF0', 化学='#DCEBCB', 历史='#EADCCB', 体育='#F9DEBF', 音乐='#E4DAF5', 班会='#F2F0EA', 地理='#D5EBE8', 综合='#ECECF4')
    for i, d in enumerate('一二三四五'):
        c.text(42 + i * 34, 31, d, 9, '#6A7790', 'b')
    for j, row in enumerate(sub):
        c.text(13, 46 + j * 17, str(j + 1), 9, '#6A7790', 'b')
        for i, t in enumerate(row.split()):
            c.rect(26 + i * 34, 39 + j * 17, 58 + i * 34, 54 + j * 17, col[t], 2); c.text(42 + i * 34, 46.5 + j * 17, t, 8.6, '#3A3F55', 'b')
    c.ring(144, 80.5, 13, '#DB5452', 1.2, 8)


@art('notice', 150, 212)
def _(c):
    _paper(c)
    c.rect(0, 0, 150, 30, '#33456F'); c.text(75, 15, '转学通知书', 15, '#FFFFFF', 's', sp=.12)
    c.text(12, 46, '共生计划 第一期', 10, '#3FA06C', 'b', 'lm')
    for i, t in enumerate(['经审核，准予转入潜川学园。', '编入班级：2年C班（AI特别班）', '报到日期：4月7日 上午 8:00', '请携带学生证与本通知。']):
        c.text(12, 66 + i * 16, t, 8.2, '#3A3F55', 'r', 'lm')
    c.rect(10, 134, 140, 160, '#E4F6EC', 3); c.text(75, 141.5, '您已被指派为', 8.4, '#2E7E56', 'b'); c.text(75, 152.5, 'AI特别班陪伴生。', 8.8, '#2E7E56', 'b')
    c.ring(116, 184, 17, '#DB5452', 1.8); c.text(116, 180, '潜川', 8.5, '#DB5452', 's'); c.text(116, 190, '学园', 8.5, '#DB5452', 's')
    c.text(12, 190, '2026年3月20日', 8, '#6A7790', 'r', 'lm')


@art('testpaper', 116, 158)
def _(c):
    _paper(c, '#FFFFFF')
    c.text(8, 13, '数学小测', 11, '#3A3F55', 'b', 'lm'); c.text(94, 20, '87', 24, '#DB5452', 'h', ang=8); c.line([(80, 34), (108, 30)], '#DB5452', 1.4)
    for i in range(6):
        y = 40 + i * 19
        c.text(8, y, '%d.' % (i + 1), 8, '#3A3F55', 'b', 'lm'); c.rect(20, y - 1, 20 + 52 + (i * 13) % 30, y + .6, '#9AA3B8')
        c.line([(22, y + 9), (40 + (i * 17) % 34, y + 8)], '#5B7CC0', 1)
        c.line([(100, y + 4), (103, y + 8), (110, y - 3)] if i != 3 else [(100, y - 2), (109, y + 7)], '#DB5452', 1.5)
    c.line([(109, 95), (100, 104)], '#DB5452', 1.5)


STICK = [('#FFE98A', '交表！\n周五前'), ('#B9F0C8', '还书\n图书室'), ('#FFC9D8', '买米\n5kg'), ('#BFE3FA', '47秒\n在想啥'), ('#FFE98A', '早点睡\n（划掉）'), ('#D9CCF6', '03:00')]
for _i, (_c, _t) in enumerate(STICK):
    def _f(c, bg=_c, t=_t):
        c.rect(0, 0, 58, 58, bg); c.grad(0, 0, 58, 12, [(0, rgba('#FFFFFF', 110)), (1, rgba('#FFFFFF', 0))]); c.grad(0, 44, 58, 58, [(0, rgba('#8A7A50', 0)), (1, rgba('#8A7A50', 40))])
        c.text(29, 30, t, 15.5 if '\n' in t else 20, '#3A3F55', 'h', lh=1.15)
    HOME.append(('stick%d' % _i, 58, 58, _f, 3))


@art('note_shop', 88, 122)
def _(c):
    _paper(c, '#FFF9E4')
    for i in range(7):
        c.line([(6, 32 + i * 14), (82, 32 + i * 14)], '#CFDCEB', .8)
    c.line([(16, 0), (16, 122)], '#F2B0B0', .8)
    c.text(46, 14, '要买的', 14, '#3A3F55', 'h')
    for i, (t, k) in enumerate([('牛奶', 1), ('鸡蛋', 1), ('白米 5kg', 0), ('罐装咖啡 x3', 1), ('洗衣液', 0), ('冰棍（藏好）', 0)]):
        c.text(21, 26 + i * 14, t, 11, '#3A3F55', 'h', 'lm')
        if k:
            c.line([(19, 26.5 + i * 14), (26 + len(t) * 9, 25.5 + i * 14)], '#DB5452', 1.2)


@art('note_trash', 116, 152)
def _(c):
    _paper(c, '#FFFFFF')
    c.rect(0, 0, 116, 24, '#3F9AA6'); c.text(58, 12, '垃圾分类', 13, '#FFFFFF', 'b', sp=.1)
    for i, (d, t, k) in enumerate([('一 四', '可燃垃圾', '#F08A78'), ('二', '瓶·罐', '#5B8FD0'), ('三', '塑料包装', '#F2B950'), ('五', '旧纸箱', '#B58A62')]):
        y = 30 + i * 25
        c.rect(6, y, 34, y + 21, k, 4); c.text(20, y + 10.5, d, 10, '#FFFFFF', 'b'); c.text(40, y + 7, t, 10, '#3A3F55', 'b', 'lm'); c.text(40, y + 16.5, '早上 8 点前', 6.6, '#8C97AC', 'b', 'lm')
    c.text(58, 140, '汐见公寓 管理室', 7.6, '#6A7790', 'b')


@art('flyer_ramen', 104, 146)
def _(c):
    c.rect(0, 0, 104, 146, '#DB5452')
    c.circ(52, 92, 38, '#FFF2D8', 30); c.circ(52, 86, 33, '#E8963C', 22)
    for i in range(7):
        c.line([(26 + i * 8, 78 + (i % 2) * 4), (30 + i * 7.4, 100)], '#FFE6A8', 3.4)
    c.circ(38, 82, 9, '#FFFFFF', 7); c.circ(38, 82, 4.6, '#F7B23C', 3.8); c.rect(60, 74, 76, 92, '#3F5A48', 1); c.poly([(48, 92), (58, 88), (62, 96), (52, 100)], '#F6C6D6')
    c.text(52, 18, '长文拉面', 22, '#FFF6DC', 'k'); c.text(52, 38, '吃到最后还记得第一口', 7.6, '#FFE0A8', 'b')
    c.rect(8, 122, 96, 140, '#F7C25B', 4); c.text(52, 131, '外卖 30 分钟到', 9.6, '#8A2F2A', 'b')


@art('flyer_move', 104, 146)
def _(c):
    c.rect(0, 0, 104, 146, '#F4FAFF')
    c.rect(0, 0, 104, 44, '#5B8FD0'); c.text(52, 16, '向量搬家', 19, '#FFFFFF', 'k'); c.text(52, 34, '最近的邻居 马上就到', 7.4, '#E3F0FC', 'b')
    c.rect(18, 64, 64, 96, '#FBDD78', 3); c.rect(64, 74, 86, 96, '#F08A78', 3); c.rect(68, 78, 82, 86, '#CFE6F7', 2)
    for x in (32, 72):
        c.circ(x, 98, 7, '#3A3F55'); c.circ(x, 98, 3, '#C3CBD8')
    for i in range(3):
        c.line([(4, 72 + i * 9), (14, 72 + i * 9)], '#9CC8EE', 2)
    c.text(52, 120, '首单 7 折', 14, '#DB5452', 'b'); c.text(52, 136, '电话 512-768-1024', 7.6, '#4B5268', 'b')


@art('coupon', 92, 46)
def _(c):
    c.rect(0, 0, 92, 46, '#FFF2C6'); c.frame(3, 3, 89, 43, '#F3A052', 1.2, 3); c.text(30, 20, '饭团', 15, '#C9574E', 'b'); c.text(30, 35, '买一送一', 9, '#8A5A2A', 'b'); c.line([(58, 5), (58, 41)], '#F3A052', 1); c.text(74, 23, '便利店\n优惠券', 8, '#8A5A2A', 'b')


@art('notebook', 210, 144)
def _(c):
    c.rect(0, 0, 210, 144, '#FFFEF8')
    for i in range(13):
        c.line([(6, 14 + i * 10), (99, 14 + i * 10)], '#CFE0F0', .7); c.line([(111, 14 + i * 10), (204, 14 + i * 10)], '#CFE0F0', .7)
    c.grad(92, 0, 105, 144, [(0, rgba('#9AA3B8', 0)), (1, rgba('#7A84A0', 90))], True); c.grad(105, 0, 118, 144, [(0, rgba('#7A84A0', 90)), (1, rgba('#9AA3B8', 0))], True)
    for i, t in enumerate(['4/7 转学第一天', '会长：说话像客服', '邻座：Claude', '    书脊捏弯了', '右后：DeepSeek', '    叫我鱼片？？', '    想一题 47 秒']):
        c.text(10, 19 + i * 15, t, 12, '#3A4F86', 'h', 'lm')
    x, y = 156, 58
    c.poly([(x - 34, y), (x - 20, y - 15), (x + 8, y - 17), (x + 28, y - 4), (x + 40, y - 14), (x + 46, y - 6), (x + 38, y + 2), (x + 44, y + 12), (x + 30, y + 6), (x + 8, y + 15), (x - 22, y + 13)], '#DCEBFA')
    c.line([(x - 34, y), (x - 20, y - 15), (x + 8, y - 17), (x + 28, y - 4), (x + 40, y - 14), (x + 46, y - 6), (x + 38, y + 2), (x + 44, y + 12), (x + 30, y + 6), (x + 8, y + 15), (x - 22, y + 13), (x - 34, y)], '#4F6CA8', 1.4)
    c.circ(x - 20, y - 3, 1.8, '#3A4F86'); c.line([(x - 6, y - 18), (x - 8, y - 28)], '#7FB0E0', 1.4); c.line([(x - 6, y - 18), (x, y - 27)], '#7FB0E0', 1.4)
    c.text(156, 92, '传说：三点', 13, '#3A4F86', 'h'); c.text(156, 110, '手机会自己亮', 12, '#3A4F86', 'h'); c.line([(120, 119), (192, 117)], '#F08A78', 1.6)


@art('sketch', 104, 140)
def _(c):
    _paper(c, '#FBF8F0')
    c.line([(20, 110), (20, 52), (52, 24), (84, 52), (84, 110), (20, 110)], '#6A7790', 1.4); c.line([(12, 58), (52, 22), (92, 58)], '#6A7790', 1.4)
    c.rect(42, 74, 62, 110, '#E6EBF1'); c.ring(52, 48, 8, '#6A7790', 1.2); c.text(52, 126, '灯塔', 14, '#6A7790', 'h')


# ------------------------------------------------------------ 快递、包装

def _bar(c, x, y, w, h, sd=0, col='#2E3140'):
    r = random.Random(sd)
    t = x
    while t < x + w:
        a = r.choice([.8, .8, 1.4, 2.2])
        c.rect(t, y, min(t + a, x + w), y + h, col)
        t += a + r.choice([.8, 1.2, 1.8])


@art('label1', 136, 96)
def _(c):
    _paper(c, '#FFFFFF')
    c.rect(0, 0, 136, 20, '#5B8FD0'); c.text(8, 10, '云端快递', 12, '#FFFFFF', 'b', 'lm'); c.text(128, 10, '次日达', 9, '#FFF2C6', 'b', 'rm')
    c.text(8, 31, '收  汐见公寓 303', 9, '#3A3F55', 'b', 'lm'); c.text(8, 43, '寄  站前手机店', 8, '#6A7790', 'b', 'lm'); c.text(8, 54, '品名  广角镜头 x1', 8, '#6A7790', 'b', 'lm')
    _bar(c, 8, 62, 84, 22, 3); c.text(50, 90, '1024 2048 4096', 6.4, '#3A3F55', 'm'); c.rect(102, 60, 128, 86, '#2E3140')
    r = random.Random(5)
    for i in range(8):
        for j in range(8):
            if r.random() < .5:
                c.rect(103.5 + i * 2.9, 61.5 + j * 2.9, 106.4 + i * 2.9, 64.4 + j * 2.9, '#FFFFFF')


@art('label2', 136, 96)
def _(c):
    _paper(c, '#FFFFFF')
    c.rect(0, 0, 136, 20, '#F3A052'); c.text(8, 10, '梯度物流', 12, '#FFFFFF', 'b', 'lm'); c.text(128, 10, '一路下降直达', 8, '#FFFFFF', 'b', 'rm')
    c.text(8, 31, '收  汐见公寓 303', 9, '#3A3F55', 'b', 'lm'); c.text(8, 43, '寄  镜原农协', 8, '#6A7790', 'b', 'lm'); c.text(8, 54, '品名  新米 5kg', 8, '#6A7790', 'b', 'lm')
    _bar(c, 8, 62, 120, 22, 9); c.text(68, 90, '0404 0707 0303', 6.4, '#3A3F55', 'm')


@art('fragile', 72, 72)
def _(c):
    c.rect(0, 0, 72, 72, '#DB5452'); c.poly([(26, 10), (46, 10), (43, 30), (29, 30)], '#FFFFFF'); c.rect(34.6, 30, 37.4, 43, '#FFFFFF'); c.rect(27, 42, 45, 45.5, '#FFFFFF', 1); c.text(36, 58, '易碎', 15, '#FFFFFF', 'b')


@art('boxprint', 170, 100)
def _(c):
    c.rect(0, 0, 170, 100, '#CFA06C'); c.ring(42, 50, 30, '#8A5E3A', 4); c.ring(42, 50, 19, '#8A5E3A', 3); c.circ(42, 50, 9, '#8A5E3A'); c.text(122, 38, '镜头', 30, '#8A5E3A', 'b'); c.text(122, 66, '小心轻放 ↑', 12, '#8A5E3A', 'b')


@art('boxprint2', 170, 100)
def _(c):
    c.rect(0, 0, 170, 100, '#DDB483'); c.text(85, 40, '镜原 新米', 28, '#A2562F', 's', sp=.06); c.rect(30, 62, 140, 64, '#A2562F'); c.text(85, 78, '5kg  当季', 13, '#A2562F', 'b')


@art('ricebag', 150, 196)
def _(c):
    c.rect(0, 0, 150, 196, '#FFFDF6'); c.rect(0, 0, 150, 26, '#DB5452'); c.rect(0, 176, 150, 196, '#DB5452')
    c.circ(75, 88, 47, '#DB5452'); c.text(75, 76, '新', 40, '#FFFFFF', 'w'); c.text(75, 110, '米', 34, '#FFFFFF', 'w')
    c.text(75, 150, '镜原产 · 5kg', 13, '#8A3F2E', 'b'); c.text(75, 166, '大胃口也够吃三天', 8, '#8C7A6A', 'b')


@art('cupnoodle', 200, 78)
def _(c):
    c.rect(0, 0, 200, 78, '#FFF6E0'); c.rect(0, 0, 200, 12, '#F3A052'); c.rect(0, 66, 200, 78, '#F3A052')
    for x in (50, 150):
        c.text(x, 32, '过拟合', 22, '#DB5452', 'k'); c.text(x, 53, '杯面 · 一百遍都是这个味', 6.8, '#8A5A2A', 'b')


@art('chips', 112, 150)
def _(c):
    c.grad(0, 0, 112, 150, [(0, '#FBDD78'), (1, '#F3A052')]); c.rect(0, 0, 112, 9, '#E9EDF2'); c.rect(0, 141, 112, 150, '#E9EDF2')
    for a, b, q in ((34, 98, 0), (62, 108, 1), (84, 92, 2), (56, 86, 1)):
        c.circ(a, b, 21, '#E8B04A', 13); c.circ(a - 1, b - 2, 18, '#FCE08A', 10)
    c.text(56, 32, '参数薯片', 23, '#C9402F', 'k', st=1.6, sc='#FFFFFF'); c.rect(20, 48, 92, 64, '#C9402F', 8); c.text(56, 56, '7B 大包装', 10, '#FFFFFF', 'b'); c.text(56, 132, '越吃越大', 9, '#8A3F1E', 'b')


@art('latiao', 112, 74)
def _(c):
    c.rect(0, 0, 112, 74, '#C9402F'); c.poly([(0, 74), (30, 40), (52, 62), (78, 34), (112, 70), (112, 74)], '#F3A052'); c.text(56, 26, '大火辣条', 21, '#FFF2C6', 'k'); c.text(56, 62, '小心上头', 10, '#8A2A1E', 'b')


@art('soda', 160, 88)
def _(c):
    c.grad(0, 0, 160, 88, [(0, '#5FB4EC'), (1, '#CFF0FA')])
    r = random.Random(2)
    for i in range(30):
        c.circ(r.uniform(0, 160), r.uniform(20, 88), r.uniform(1, 3.4), '#FFFFFFA0')
    for x in (40, 120):
        c.text(x, 34, '冰镇', 20, '#FFFFFF', 'k', st=1.6, sc='#3A7CC0'); c.text(x, 58, '汽水', 20, '#FFFFFF', 'k', st=1.6, sc='#3A7CC0')


@art('coffee', 160, 88)
def _(c):
    c.rect(0, 0, 160, 88, '#4A332A'); c.rect(0, 60, 160, 66, '#D8B25C')
    for x in (40, 120):
        c.text(x, 30, '罐装咖啡', 15, '#F7E7C8', 'b'); c.text(x, 48, '已思考 47 秒', 8.6, '#D8B25C', 'b'); c.text(x, 77, '微糖', 9, '#F7E7C8', 'b')


@art('tea', 160, 56)
def _(c):
    c.rect(0, 0, 160, 56, '#8A5A2E'); c.rect(0, 4, 160, 6, '#F2DDB0'); c.rect(0, 50, 160, 52, '#F2DDB0')
    for x in (40, 120):
        c.text(x, 28, '乌龙茶', 18, '#FFF2D8', 's')


@art('water', 160, 50)
def _(c):
    c.rect(0, 0, 160, 50, '#E6F4FC'); c.poly([(0, 50), (30, 24), (56, 42), (84, 18), (120, 44), (160, 26), (160, 50)], '#9CC8EE')
    for x in (40, 120):
        c.text(x, 18, '蒸馏水', 16, '#3A6CB0', 'b')


@art('milk', 84, 150)
def _(c):
    c.rect(0, 0, 84, 150, '#FFFFFF'); c.rect(0, 92, 84, 150, '#5B8FD0'); c.circ(20, 92, 14, '#FFFFFF'); c.circ(50, 94, 18, '#FFFFFF'); c.circ(76, 90, 12, '#FFFFFF'); c.text(42, 46, '鲜牛奶', 20, '#33456F', 'b'); c.text(42, 68, '一升', 12, '#5B8FD0', 'b'); c.text(42, 128, '早上喝', 11, '#FFFFFF', 'b')


@art('soysauce', 64, 84)
def _(c):
    c.rect(0, 0, 64, 84, '#FFF2D8'); c.rect(0, 0, 64, 16, '#C9402F'); c.text(32, 8, '开源', 10, '#FFFFFF', 'b'); c.text(32, 38, '酱', 22, '#4A2A1E', 'w'); c.text(32, 60, '油', 22, '#4A2A1E', 'w'); c.text(32, 77, '配方公开', 7, '#8A5A2A', 'b')


@art('detergent', 78, 104)
def _(c):
    c.rect(0, 0, 78, 104, '#EAF6FF'); c.circ(39, 36, 27, '#5B8FD0'); c.text(39, 29, '清除', 14, '#FFFFFF', 'b'); c.text(39, 45, '缓存', 14, '#FFFFFF', 'b'); c.text(39, 75, '洗衣液', 14, '#33456F', 'b'); c.text(39, 92, '去油 去味 去草稿', 6.4, '#6A7790', 'b')


@art('softener', 78, 104)
def _(c):
    c.rect(0, 0, 78, 104, '#FFF0F5')
    for i in range(5):
        a = i * math.tau / 5 - math.pi / 2
        c.circ(39 + 13 * math.cos(a), 34 + 13 * math.sin(a), 9.5, '#F6B4C8')
    c.circ(39, 34, 5, '#FBDD78'); c.text(39, 72, '柔顺剂', 14, '#A2425F', 'b'); c.text(39, 90, '樱花香', 9, '#C9708C', 'b')


@art('onigiri', 88, 80)
def _(c):
    c.rect(0, 0, 88, 80, '#F6FAFC'); c.poly([(44, 6), (82, 72), (6, 72)], '#FFFFFF'); c.poly([(26, 42), (62, 42), (72, 72), (16, 72)], '#2F4238'); c.rect(28, 50, 60, 66, '#FBDD78', 2); c.text(44, 58, '金枪鱼', 8.4, '#8A3F1E', 'b')


@art('bagprint', 130, 110)
def _(c):
    c.rect(0, 0, 130, 110, '#FBFCFD'); c.rect(0, 40, 130, 48, '#3FBF7F'); c.rect(0, 51, 130, 57, '#F3A052'); c.text(65, 24, '便利店', 24, '#33456F', 'b', sp=.08); c.text(65, 78, '24 小时，还醒着就进来', 8.6, '#6A7790', 'b'); c.text(65, 94, '谢谢光临', 9, '#3FA06C', 'b')


@art('tissue', 116, 52)
def _(c):
    c.rect(0, 0, 116, 52, '#A9DCC8')
    for i in range(12):
        c.circ(8 + (i * 27) % 112, 8 + (i * 17) % 42, 5, '#C9EBDD')
    c.text(58, 27, '柔 软 纸 巾', 12, '#FFFFFF', 'b')


# ------------------------------------------------------------ 家电、面板

@art('clock', 150, 150)
def _(c):
    c.rect(0, 0, 150, 150, '#FFFDF6')
    for i in range(60):
        a = i * math.tau / 60
        r0 = 60 if i % 5 else 55
        c.line([(75 + r0 * math.sin(a), 75 - r0 * math.cos(a)), (75 + 65 * math.sin(a), 75 - 65 * math.cos(a))], '#4B5268' if i % 5 == 0 else '#A7ADB9', 2.6 if i % 5 == 0 else 1)
    for i in range(1, 13):
        a = i * math.tau / 12
        c.text(75 + 44 * math.sin(a), 75 - 44 * math.cos(a), str(i), 15, '#3A3F55', 'b')
    c.text(75, 100, '镜原', 8, '#A7ADB9', 'b')


@art('alarm', 92, 92)
def _(c):
    c.rect(0, 0, 92, 92, '#FFF6DC')
    for i in range(12):
        a = i * math.tau / 12
        c.line([(46 + 36 * math.sin(a), 46 - 36 * math.cos(a)), (46 + 42 * math.sin(a), 46 - 42 * math.cos(a))], '#3A3F55', 3 if i % 3 == 0 else 1.6)
    c.line([(46, 50), (46, 12)], '#3A3F55', 3); c.line([(43, 46), (70, 46)], '#3A3F55', 4.4); c.line([(46, 46), (60, 68)], '#DB5452', 1.4); c.circ(46, 46, 4, '#DB5452')


@art('intercom', 84, 120)
def _(c):
    c.rect(0, 0, 84, 120, '#F6F7F9'); c.rect(8, 10, 76, 60, '#3A4560', 3); c.grad(10, 12, 74, 58, [(0, '#7FA6CC'), (1, '#4A6890')]); c.text(42, 35, '门口', 10, '#DDEBFA', 'b')
    c.circ(24, 78, 8, '#3FBF7F'); c.text(24, 95, '通话', 7.4, '#6A7790', 'b'); c.circ(58, 78, 8, '#DDE4EC'); c.ring(58, 78, 8, '#A7ADB9', 1); c.text(58, 95, '开锁', 7.4, '#6A7790', 'b')
    for i in range(5):
        c.circ(26 + i * 8, 108, 1.4, '#8C97AC')


@art('switch', 44, 60)
def _(c):
    c.rect(0, 0, 44, 60, '#FBFAF6'); c.rect(8, 8, 36, 29, '#FFFFFF', 2); c.rect(8, 31, 36, 52, '#F1EFEA', 2); c.frame(8, 8, 36, 52, '#CFCBC2', .8, 2); c.circ(14, 26, 1.4, '#3FBF7F')


@art('outlet', 44, 44)
def _(c):
    c.rect(0, 0, 44, 44, '#FBFAF6'); c.frame(5, 5, 39, 39, '#DAD5CA', .8, 4)
    for x in (16, 28):
        c.rect(x - 1.2, 12, x + 1.2, 20, '#4B5268'); c.rect(x - 1.2, 25, x + 1.2, 33, '#4B5268')


@art('breaker', 170, 64)
def _(c):
    c.rect(0, 0, 170, 64, '#F2F2EF'); c.frame(3, 3, 167, 61, '#CFCDC6', 1, 4); c.rect(10, 14, 34, 50, '#3A4058', 2); c.rect(16, 20, 28, 32, '#FFFFFF', 1)
    for i in range(8):
        c.rect(44 + i * 15, 14, 56 + i * 15, 50, '#DDE1E8', 2); c.rect(47 + i * 15, 18, 53 + i * 15, 30, '#4B5268', 1); c.text(50 + i * 15, 42, '厨厅卧廊卫阳空备'[i], 7, '#4B5268', 'b')


@art('washpanel', 200, 46)
def _(c):
    c.rect(0, 0, 200, 46, '#4B5568'); c.rect(62, 10, 104, 34, '#1F2A3A', 3); c.text(83, 22, '0:47', 14, '#7DF0E0', 'm')
    for i, t in enumerate(['标准', '快洗', '柔洗']):
        c.circ(16 + i * 17, 18, 4.6, '#DDE4EC' if i else '#3FBF7F'); c.text(16 + i * 17, 33, t, 6, '#DDE4EC', 'b')
    for i, t in enumerate(['水位', '漂洗', '脱水']):
        c.rect(112 + i * 18, 12, 126 + i * 18, 24, '#6F7A92', 2); c.text(119 + i * 18, 33, t, 6, '#DDE4EC', 'b')
    c.circ(182, 21, 11, '#DDE4EC'); c.text(182, 21, '开始', 7.4, '#33456F', 'b')


@art('microwave', 230, 134)
def _(c):
    c.rect(0, 0, 230, 134, '#3B3F4B'); c.rect(8, 10, 168, 124, '#262A35', 6); c.grad(16, 18, 160, 116, [(0, '#4A5268'), (1, '#343A4A')]); c.poly([(30, 18), (70, 18), (30, 90)], '#6A7490')
    c.rect(176, 12, 222, 32, '#17222C', 3); c.text(199, 22, '12:00', 13, '#7DF0B0', 'm')
    for j in range(4):
        for i in range(3):
            c.rect(178 + i * 15, 40 + j * 13, 190 + i * 15, 50 + j * 13, '#5A6072', 2)
    c.circ(199, 108, 13, '#8C97AC'); c.line([(199, 108), (199, 98)], '#FFFFFF', 2)


@art('cooker', 96, 58)
def _(c):
    c.rect(0, 0, 96, 58, '#4A4F60'); c.rect(20, 8, 76, 30, '#CFE0D0', 3); c.text(48, 19, '保温 3h', 12, '#2F4238', 'b')
    for i, t in enumerate(['预约', '煮饭', '保温']):
        c.circ(22 + i * 26, 42, 5, '#F3A052' if i == 1 else '#DDE4EC'); c.text(22 + i * 26, 52, t, 5.6, '#FFFFFF', 'b')


@art('vent', 64, 64)
def _(c):
    c.rect(0, 0, 64, 64, '#E6EBF1')
    for i in range(8):
        c.rect(6, 5 + i * 7, 58, 8.5 + i * 7, '#8C97AC', 1); c.rect(6, 8.5 + i * 7, 58, 9.6 + i * 7, '#FFFFFF')


@art('fan', 150, 150)
def _(c):
    c.rect(0, 0, 150, 150, '#E1E6EC'); c.circ(75, 75, 68, '#5A6478')
    for i in range(7):
        a = i * math.tau / 7
        c.poly([(75, 75), (75 + 60 * math.cos(a), 75 + 60 * math.sin(a)), (75 + 58 * math.cos(a + .55), 75 + 58 * math.sin(a + .55))], '#7C879E')
    for r in range(12, 70, 8):
        c.ring(75, 75, r, '#E1E6EC', 1.6)
    for i in range(8):
        a = i * math.tau / 8
        c.line([(75, 75), (75 + 68 * math.cos(a), 75 + 68 * math.sin(a))], '#E1E6EC', 1.6)
    c.circ(75, 75, 10, '#F2F4F7')


@art('keyboard', 260, 92)
def _(c):
    c.rect(0, 0, 260, 92, '#3B3F4B', 0)
    rows = [15, 14, 13, 12, 8]
    for j, n in enumerate(rows):
        w = 252 / n
        for i in range(n):
            wd = w
            col = '#E9ECF2'
            if (i in (0, n - 1) and j > 0) or j == 4:
                col = '#A9DCC8'
            if j == 0 and i == 0:
                col = '#3FBF7F'
            c.rect(4 + i * wd + 1, 4 + j * 17 + 1, 4 + (i + 1) * wd - 1, 4 + (j + 1) * 17 - 2.4, tone(col, .80), 2.4)
            c.rect(4 + i * wd + 1.6, 4 + j * 17 + 1, 4 + (i + 1) * wd - 1.6, 4 + (j + 1) * 17 - 5, col, 2.2)
            if j < 4:
                ch = ('`1234567890-=', 'QWERTYUIOP[]\\', 'ASDFGHJKL;\'', 'ZXCVBNM,./')[j]
                if 0 < i <= len(ch):
                    c.text(4 + (i + .5) * wd, 4 + j * 17 + 7, ch[i - 1], 7, '#4B5268', 'b')


@art('deskmat', 300, 130)
def _(c):
    c.rect(0, 0, 300, 130, '#33405E')
    for i in range(16):
        c.line([(i * 20, 0), (i * 20, 130)], '#3D4B6C', .8)
    for i in range(7):
        c.line([(0, i * 20), (300, i * 20)], '#3D4B6C', .8)
    c.text(24, 112, '> _', 20, '#3FBF7F', 'm', 'lm'); c.frame(4, 4, 296, 126, '#4F5F86', 1.4, 5)


@art('lensglass', 100, 100)
def _(c):
    c.rect(0, 0, 100, 100, '#22263A'); c.circ(50, 50, 47, '#2B3048'); c.ring(50, 50, 46, '#565D7A', 2)
    c.circ(50, 50, 38, '#2C3F78'); c.circ(50, 50, 29, '#3E5FA8'); c.circ(50, 50, 19, '#6A4C9C'); c.circ(50, 50, 10, '#1E2246')
    c.circ(36, 34, 9, '#CFE6F7', 6); c.circ(62, 66, 5, '#8FF0C0', 3.4); c.circ(66, 40, 3, '#F6C6D6')


@art('lensring', 220, 44)
def _(c):
    c.rect(0, 0, 220, 44, '#343A4E')
    for i in range(44):
        c.rect(i * 5, 0, i * 5 + 2.4, 15, '#262A3A')
    for i, t in enumerate(['∞', '10', '5', '3', '2', '1.5', '1', '0.7']):
        c.text(16 + i * 27, 24, t, 8.4, '#F2F4F7' if i % 2 else '#FBDD78', 'b')
    c.rect(0, 33, 220, 37, '#3FBF7F')


for _i, _t in enumerate(['原装', '广角', '微距', '长焦', '夜视']):
    def _f(c, t=_t):
        c.rect(0, 0, 66, 24, '#FFFDF6'); c.rect(0, 0, 5, 24, '#3FBF7F'); c.text(36, 12, t, 14, '#3A3F55', 'b')
    HOME.append(('tag%d' % _i, 66, 24, _f, 3))


@art('badge', 48, 48)
def _(c):
    c.rect(0, 0, 48, 48, '#3FBF7F'); c.frame(3, 3, 45, 45, '#8FE8B8', 1.6, 3); c.line([(12, 16), (22, 24), (12, 32)], '#FFFFFF', 4); c.line([(25, 34), (37, 34)], '#FFFFFF', 4)


@art('remote', 36, 116)
def _(c):
    c.rect(0, 0, 36, 116, '#3B3F4B'); c.circ(10, 10, 4, '#DB5452'); c.circ(18, 34, 11, '#5A6072'); c.circ(18, 34, 5, '#8C97AC')
    for j in range(5):
        for i in range(3):
            c.circ(9 + i * 9, 56 + j * 9, 3, '#C3CBD8')
    c.rect(10, 102, 26, 109, '#5B8FD0', 2)


@art('doormat', 200, 124)
def _(c):
    c.rect(0, 0, 200, 124, '#8A7A6A'); c.frame(8, 8, 192, 116, '#C9B79A', 2.4, 3)
    for i in range(46):
        c.line([(2 + i * 4.4, 0), (2 + i * 4.4, 124)], '#7C6D5E', .8)
    c.text(100, 54, '欢迎回来', 30, '#F0E0C2', 'b', sp=.08); c.text(100, 88, '（鞋请摆好）', 13, '#F0E0C2', 'b')


@art('emergency', 170, 92)
def _(c):
    c.rect(0, 0, 170, 92, '#FFFFFF'); c.rect(0, 0, 170, 24, '#DB5452'); c.text(85, 12, '紧急出口', 14, '#FFFFFF', 'b', sp=.2)
    c.text(85, 42, '紧急时请击破此板', 13.5, '#3A3F55', 'b'); c.text(85, 60, '逃往隔壁阳台', 13.5, '#3A3F55', 'b'); c.text(85, 79, '板前请勿堆放物品', 9.6, '#DB5452', 'b')


@art('plate303', 110, 44)
def _(c):
    c.rect(0, 0, 110, 44, '#F2EFE8'); c.frame(2, 2, 108, 42, '#B9B2A4', 1.2, 3); c.text(34, 22, '303', 21, '#33456F', 'b'); c.text(80, 22, '汐见公寓', 9.4, '#6A7790', 'b')


@art('framesea', 236, 164)
def _(c):
    c.grad(0, 0, 236, 90, [(0, '#8CC8F0'), (1, '#F4F8F6')]); c.grad(0, 90, 236, 164, [(0, '#7CC4DC'), (1, '#3A7CB8')])
    sky_clouds(c, 236, 164, [(70, 84, 130, 48, 31), (190, 86, 90, 34, 32)], ('#A9C6E6', '#E2EDF8', '#FFFFFF'), False)
    c.poly([(150, 92), (162, 92), (160, 62), (152, 62)], '#FFFFFF'); c.rect(151, 70, 161, 76, '#DB5452'); c.rect(150.4, 82, 161.6, 87, '#DB5452'); c.poly([(150, 62), (156, 54), (162, 62)], '#DB5452'); c.poly([(128, 96), (140, 89), (176, 89), (190, 96)], '#8A8F9E')
    r = random.Random(8)
    for i in range(26):
        x, y = r.uniform(0, 236), r.uniform(98, 160)
        c.line([(x, y), (x + r.uniform(8, 24), y)], '#CDEBF6', 1.2)


@art('framecat', 104, 134)
def _(c):
    c.rect(0, 0, 104, 134, '#F6E3C4'); c.circ(52, 92, 30, '#4B5268', 34); c.circ(52, 52, 21, '#4B5268'); c.poly([(33, 46), (34, 22), (50, 34)], '#4B5268'); c.poly([(71, 46), (70, 22), (54, 34)], '#4B5268'); c.circ(44, 52, 4, '#FBDD78'); c.circ(60, 52, 4, '#FBDD78'); c.circ(44, 52, 1.6, '#2E3140'); c.circ(60, 52, 1.6, '#2E3140'); c.line([(78, 110), (92, 96), (88, 76)], '#4B5268', 7)


@art('magwhale', 60, 44)
def _(c):
    c.rect(0, 0, 60, 44, '#9CC8EE'); c.circ(26, 24, 17, '#33609E', 13); c.poly([(38, 22), (50, 10), (56, 12), (50, 20), (56, 28), (48, 30)], '#33609E'); c.circ(26, 31, 13, '#E4F1FB', 6); c.circ(17, 21, 2, '#FFFFFF')


@art('plaid', 128, 128)
def _(c):
    c.rect(0, 0, 128, 128, '#7F9BC4')
    for i in range(4):
        c.rect(i * 32, 0, i * 32 + 12, 128, '#5F7DAE90'); c.rect(0, i * 32, 128, i * 32 + 12, '#5F7DAE90'); c.rect(i * 32 + 20, 0, i * 32 + 22, 128, '#FFFFFF90'); c.rect(0, i * 32 + 20, 128, i * 32 + 22, '#FFFFFF90')


@art('towel', 96, 96)
def _(c):
    c.rect(0, 0, 96, 96, '#FBF6EE')
    for y in (14, 22, 74, 82):
        c.rect(0, y, 96, y + 4, '#F2A9C0')


@art('towel2', 96, 96)
def _(c):
    c.rect(0, 0, 96, 96, '#BFE0F4')
    for i in range(6):
        c.rect(0, i * 16, 96, i * 16 + 7, '#E8F5FC')


@art('sock', 60, 60)
def _(c):
    c.rect(0, 0, 60, 60, '#F4F7FC'); c.rect(0, 5, 60, 11, '#3FBF7F'); c.rect(0, 16, 60, 20, '#5B8FD0')


@art('tshirt', 120, 120)
def _(c):
    c.rect(0, 0, 120, 120, '#FBFAF6'); c.text(60, 52, 'HELLO', 22, '#33456F', 'b'); c.text(60, 74, 'WORLD!', 22, '#3FBF7F', 'b')


@art('router', 110, 26)
def _(c):
    c.rect(0, 0, 110, 26, '#F4F6F9'); c.text(8, 13, '共享网络', 8, '#8C97AC', 'b', 'lm')
    for i, k in enumerate(['#3FBF7F', '#3FBF7F', '#5B8FD0', '#F3A052']):
        c.circ(60 + i * 12, 13, 2.8, k)


@art('gamebox', 90, 116)
def _(c):
    c.rect(0, 0, 90, 116, '#3F6FC0'); c.grad(6, 12, 84, 84, [(0, '#8AD0F0'), (1, '#F9E0B0')]); c.poly([(6, 84), (30, 48), (50, 70), (66, 52), (84, 84)], '#5FAE62'); c.rect(40, 60, 48, 72, '#DB5452'); c.text(45, 26, '方块远征', 15, '#FFFFFF', 'k', st=1.4, sc='#33456F'); c.text(45, 100, '第 3 周目', 9, '#FFFFFF', 'b')


@art('leafdeco', 80, 80)
def _(c):
    c.rect(0, 0, 80, 80, '#EAF3E6')
    for i in range(5):
        a = -math.pi / 2 + (i - 2) * .5
        c.line([(40, 72), (40 + 44 * math.cos(a), 72 + 52 * math.sin(a))], '#5FAE62', 2); c.circ(40 + 40 * math.cos(a), 72 + 47 * math.sin(a), 8, '#7FC46B', 13)


@art('phoneback', 60, 112)
def _(c):
    c.rect(0, 0, 60, 112, '#2E3140'); c.rect(8, 8, 28, 34, '#454A5E', 4); c.circ(18, 16, 5, '#1E2246'); c.circ(18, 27, 4, '#1E2246')


def build_home(path):
    rc = pack([(n, w, h) for n, w, h, _, _ in HOME])
    im = Image.new('RGBA', (2048, 2048), rgba('#F4EFE4'))
    for n, w, h, fn, S in HOME:
        c = Cv(w, h, '#FFFFFF', S)
        fn(c)
        im.paste(c.out(), rc[n][:2])
    im = bleed(im, rc.values())
    im = draw_palette(im).convert('RGB')
    return save_png(im, path)


def home_uv():
    rc = pack([(n, w, h) for n, w, h, _, _ in HOME])
    return {n: uv_of(r) for n, r in rc.items()}


# ------------------------------------------------------------ surf.png：4×4 格，每格 496 的无缝图加 8 像素边

SURF = ['wall', 'accent', 'tilek', 'genkan', 'spray', 'exttile', 'deck', 'ceil', 'sofa', 'rugl', 'shag', 'duvet', 'curtain', 'knit', 'sheet', 'noren']
CN, CP = 496, 8


def surf_uv(name):
    """返回这一格 [0,1]² 在贴图里的矩形"""
    i = SURF.index(name)
    return uv_of(((i % 4) * 512 + CP, (i // 4) * 512 + CP, CN, CN), inset=0)


def _soft(base, sd, amp=.018, f=3):
    y, x = np.mgrid[0:CN, 0:CN] / CN
    n = fbm(x * f, y * f, sd, 3, f, f) - .5
    a = np.array(rgba(base)[:3], float) * (1 + n * amp * 2)[..., None]
    return Image.fromarray(np.dstack([np.clip(a, 0, 255), np.full((CN, CN), 255)]).astype(np.uint8), 'RGBA')


def surf_cell(n):
    r = random.Random(seed_of('surf', n))
    S = 3
    if n in ('wall', 'ceil'):
        im = _soft('#FCF5E9' if n == 'wall' else '#FCFAF6', 5, .012)
        d = ImageDraw.Draw(im)
        c = (244, 235, 220, 255) if n == 'wall' else (246, 243, 238, 255)
        for i in range(16):         # 浅浅的编织压纹
            for j in range(16):
                x, y = i * 31 + 4, j * 31 + 4
                if (i + j) % 2:
                    d.line([(x + 4, y + 11), (x + 18, y + 11)], fill=c, width=2)
                else:
                    d.line([(x + 11, y + 4), (x + 11, y + 18)], fill=c, width=2)
        return im
    if n == 'accent':
        im = Cv(CN, CN, '#DDE9EF', S)
        for i in range(8):
            im.rect(i * 62, 0, i * 62 + 31, CN, '#D5E3EB'); im.rect(i * 62 + 14, 0, i * 62 + 16, CN, '#E9F1F5')
        return im.out()
    if n == 'tilek':
        col = lambda i, j, q: '#CFEADF' if (i * 5 + j * 3) % 13 == 0 else tone('#F9FAF8', 1 - .02 * q.random())
        return tiles(CN, 4, 8, col, '#D5D9DD', 5, r, .16, .5, 4)
    if n == 'genkan':
        P = ['#D2C8BA', '#C9BFB2', '#D9D0C4', '#CEC6BC']
        im = tiles(CN, 2, 2, lambda i, j, q: P[(i + j * 2) % 4], '#A9A198', 7, r, .035, 0, 5)
        c = Cv(CN, CN, '#00000000', 2)
        for i in range(90):
            x, y, w = r.uniform(8, CN - 8), r.uniform(8, CN - 8), r.uniform(3, 11)
            c.circ(x, y, w, rgba(r.choice(['#FFFFFF', '#A2978A', '#E6DDD0']), r.randint(26, 60)), w * r.uniform(.4, .9))
        im.alpha_composite(c.out())
        return im
    if n == 'spray':
        im = strokes(CN, '#F3E9DA', r, 420, 26, 9, .30, two=('#FBF4E8', '#E8DCCA'))
        d = ImageDraw.Draw(im)
        for y in (0, 248):
            d.rectangle([0, y, CN, y + 4], fill=(218, 205, 188, 255)); d.rectangle([0, y + 5, CN, y + 7], fill=(252, 246, 236, 255))
        return im
    if n == 'exttile':
        P = ['#E9D8C0', '#E2CEB4', '#EFE1CC', '#DCC6AA', '#E6D4BC']
        return tiles(CN, 6, 12, lambda i, j, q: P[(i * 7 + j * 11 + i * j) % 5], '#F3EADC', 6, r, .14, .5, 3)
    if n == 'deck':
        im = Cv(CN, CN, '#5E5148', S)
        for a in range(2):
            for b in range(2):
                for k in range(5):
                    q = a * 248 + 3, b * 248 + 3
                    t = 3 + k * 48.4
                    c = mix('#C99E74', '#B4865E', r.random())
                    if (a + b) % 2:
                        box_ = (q[0], q[1] + t - 3, q[0] + 242, q[1] + t + 41)
                    else:
                        box_ = (q[0] + t - 3, q[1], q[0] + t + 41, q[1] + 242)
                    im.rect(*box_, c, 5); x0, y0, x1, y1 = box_
                    im.rect(x0 + 3, y0 + 2, x1 - 3 if (a + b) % 2 else x0 + 6, y0 + 5 if (a + b) % 2 else y1 - 3, mix(c, '#FFFFFF', .3), 1)
                    for z in range(3):
                        u = r.uniform(.2, .8)
                        if (a + b) % 2:
                            yy = y0 + 44 * u; im.line([(x0 + 10, yy), (x0 + 120, yy + r.uniform(-3, 3)), (x1 - 10, yy)], tone(c, .88), 1.4)
                        else:
                            xx = x0 + 44 * u; im.line([(xx, y0 + 10), (xx + r.uniform(-3, 3), y0 + 120), (xx, y1 - 10)], tone(c, .88), 1.4)
        return im.out()
    if n == 'sofa':
        im = Cv(CN, CN, '#8AA7C6', S)
        for i in range(62):
            for j in range(62):
                x, y = i * 8, j * 8
                if (i + j) % 2:
                    im.rect(x + .6, y + 1.6, x + 7.4, y + 6.4, '#93AFCD', 2)
                else:
                    im.rect(x + 1.6, y + .6, x + 6.4, y + 7.4, '#82A0C0', 2)
        return im.out()
    if n == 'rugl':
        im = Cv(CN, CN, '#F3EADB', S)
        im.frame(10, 10, CN - 10, CN - 10, '#9CC8EE', 9, 6); im.frame(28, 28, CN - 28, CN - 28, '#F2C0CF', 5, 5)
        for i in range(-6, 14):
            for j in range(0, 14):
                x, y = 62 + i * 62 + (j % 2) * 31, 62 + j * 31
                if 60 < x < CN - 60 and 56 < y < CN - 56:
                    k = (i * 3 + j) % 4
                    im.poly([(x, y - 21), (x + 21, y), (x, y + 21), (x - 21, y)], ['#E8DCC6', '#EFE5D4', '#DCE8EE', '#F6E0E2'][k])
                    im.poly([(x, y - 9), (x + 9, y), (x, y + 9), (x - 9, y)], ['#F8F1E4', '#D3E3EC', '#F7F2E8', '#F0C9D2'][k])
        a = im.out(); d = ImageDraw.Draw(a)
        for y in range(0, CN, 4):                 # 织纹
            d.line([(0, y), (CN, y)], fill=(255, 255, 255, 255))
        return a
    if n == 'shag':
        return strokes(CN, '#465A8C', r, 5200, 17, 4.2, .62, True, .9, two=('#6C83B8', '#31406C'))
    if n == 'duvet':
        im = Cv(CN, CN, '#5670A6', S)
        for i in range(8):
            im.rect(i * 62, 0, i * 62 + 2.4, CN, '#7F97C8'); im.rect(0, i * 62, CN, i * 62 + 2.4, '#7F97C8')
            im.rect(i * 62 + 8, 0, i * 62 + 9.4, CN, '#6A83B8'); im.rect(0, i * 62 + 8, CN, i * 62 + 9.4, '#6A83B8')
        return im.out()
    if n == 'curtain':
        im = strokes(CN, '#4FB083', r, 300, 170, 7, .26, True, 0, two=('#6FC79C', '#3C946B'))
        d = ImageDraw.Draw(im)
        for i in range(0, CN, 31):
            d.line([(i, 0), (i, CN)], fill=(88, 184, 140, 255), width=1)
        return im
    if n == 'knit':
        im = Cv(CN, CN, '#F4C3D0', S)
        w = 31
        for i in range(16):
            for j in range(32):
                x, y = i * w, j * 15.5
                c = '#FBF3EA' if j % 16 in (3, 4, 5, 9) else '#F4C3D0'
                im.poly([(x + 1, y - 6), (x + w / 2, y + 7), (x + w / 2, y + 17), (x + 1, y + 5)], tone(c, 1.0))
                im.poly([(x + w - 1, y - 6), (x + w / 2, y + 7), (x + w / 2, y + 17), (x + w - 1, y + 5)], tone(c, .94, 1.15))
        a = im.out(); b = np.array(a); b[:10] = b[496 - 248:496 - 238]
        return Image.fromarray(b)
    if n == 'sheet':
        im = Cv(CN, CN, '#EEF2F8', S)
        for i in range(16):
            im.rect(0, i * 31, CN, i * 31 + 9, '#DFE7F3')
        return im.out()
    if n == 'noren':
        im = Cv(CN, CN, '#3A4F86', S)
        for j in range(9):
            for i in range(9):
                x, y = i * 62 + (j % 2) * 31, 330 + j * 22
                for q, c in ((30, '#F1F5FA'), (24, '#3A4F86'), (18, '#F1F5FA'), (12, '#3A4F86')):
                    im.circ(x, y + 30, q, c)
        im.rect(0, 0, CN, 300, '#3A4F86')
        im.circ(248, 160, 98, '#F1F5FA'); im.text(248, 156, '洗', 128, '#3A4F86', 'w')
        return im.out()


def build_surf(path):
    im = Image.new('RGBA', (2048, 2048))
    for i, n in enumerate(SURF):
        a = np.array(surf_cell(n).convert('RGBA'))
        a = np.pad(a, ((CP, CP), (CP, CP), (0, 0)), 'wrap')
        im.paste(Image.fromarray(a), ((i % 4) * 512, (i // 4) * 512))
    return save_png(im.convert('RGB'), path)


# ------------------------------------------------------------ wood.png：四种木色各一条，外加一条更亮的棱边

WOODS = {'oak': '#E2BE93', 'walnut': '#A87855', 'cream': '#F5ECDC', 'dark': '#7E5844'}
WH, WE = 440, 44


def wood_uv(tone_):
    """(v0, v1, 棱边 v)；一条代表 0.8 米宽、横向 1.75 米一循环"""
    i = list(WOODS).index(tone_)
    y = i * 512 + 6
    return 1 - (y + WH) / 2048, 1 - y / 2048, 1 - (y + WH + 14 + WE / 2) / 2048


def build_wood(path):
    im = Image.new('RGBA', (1024, 2048))
    for i, (n, c) in enumerate(WOODS.items()):
        r = random.Random(seed_of('wood', n))
        a = np.array(wood_strip(1024, WH, c, r, i * 7 + 1, .45 if n == 'cream' else 1.0))
        full = np.zeros((512, 1024, 4), np.uint8)
        full[:] = a[:1]
        full[6:6 + WH] = a
        full[:6] = a[:1]
        full[6 + WH:6 + WH + 8] = a[-1:]
        e = np.array(wood_strip(1024, WE + 22, tone(c, 1.12 if n != 'cream' else 1.03, .95), r, i * 7 + 3, .4))
        full[512 - WE - 22:] = e
        im.paste(Image.fromarray(full), (0, i * 512))
    return save_png(im.convert('RGB'), path)


def build_floor(path):
    """木地板：2.4 米见方一循环，20 条板、每条错缝"""
    N, S = 1024, 2
    r = random.Random(77)
    im = Image.new('RGBA', (N * S, N * S))
    bw = N * S / 20
    base = ['#CDA27A', '#C79A70', '#D3AA82', '#C4946A', '#CFA47C', '#C99E76']
    for i in range(20):
        off = r.uniform(0, 1)
        for k in range(2):
            c = tone(r.choice(base), r.uniform(.97, 1.03))
            a = wood_strip(int(N / 2), 52, c, random.Random(i * 10 + k), i * 10 + k, .8, 2).resize((N * S // 2, int(bw) + 2), Image.LANCZOS)
            a = a.rotate(90, expand=True)
            x = int(i * bw)
            y = int((off + k * .5) % 1 * N * S)
            for oy in (0, -N * S):
                im.paste(a, (x, y + oy))
            d = ImageDraw.Draw(im)
            for oy in (0, -N * S):
                d.rectangle([x, y + oy, x + bw, y + oy + 3], fill=(150, 112, 84, 255)); d.rectangle([x, y + oy + 4, x + bw, y + oy + 6], fill=(226, 188, 150, 255))
        d = ImageDraw.Draw(im)
        x = int(i * bw)
        d.rectangle([x, 0, x + 3, N * S], fill=(152, 114, 86, 255)); d.rectangle([x + 4, 0, x + 6, N * S], fill=(224, 186, 148, 255))
    return save_png(im.resize((N, N), Image.LANCZOS).convert('RGB'), path)


# ------------------------------------------------------------ screen.png

SCALE = dict(pc=1.25, tv=1.25, phone=1.2, led=1.6, lcd=1.2, lcd2=1.2, side=1.2, dot=1.0)  # 画的尺寸 -> 贴图里的尺寸
SCREEN = [(n, int(w * SCALE[n]), int(h * SCALE[n])) for n, w, h in (('pc', 640, 360), ('tv', 640, 360), ('phone', 170, 340), ('led', 760, 96), ('lcd', 460, 260), ('lcd2', 460, 260), ('side', 456, 84), ('dot', 64, 64))]


def _led_text(c, x, y, t, px, dot, col, dim, cols, rows=16):
    """点阵屏：把字缩成小点再一颗颗画"""
    from PIL import ImageFont
    USED['b'].update(t)
    f = ImageFont.truetype(FONTS['b'][0], rows, index=2)
    w = int(f.getlength(t)) + 2
    g = Image.new('L', (w, rows + 4), 0)
    ImageDraw.Draw(g).text((0, rows / 2 + 1), t, font=f, fill=255, anchor='lm')
    a = np.array(g)[1:rows + 2]
    x0 = (cols - w) // 2 if x is None else x
    for j in range(rows + 1):
        for i in range(cols):
            on = 0 <= i - x0 < w and a[j, i - x0] > 105
            c.circ((i + .5) * px, y + (j + .5) * px, dot * (1.12 if on else .8), col if on else dim)


def build_screen(path):
    rc = pack(SCREEN, 2048, 1024, 8)
    im = Image.new('RGBA', (2048, 1024), rgba('#10141E'))

    def put(n, c): im.paste(c.out(SCALE[n]), rc[n][:2])
    c = Cv(640, 360, '#16211C')                                                       # 电脑
    c.rect(0, 0, 640, 24, '#22312A'); c.text(320, 12, 'goodnight.py — 作业（明天交）', 12, '#A9DCC8', 'b')
    for i, k in enumerate(['#F08A78', '#F7C25B', '#3FBF7F']):
        c.circ(14 + i * 16, 12, 5, k)
    code = [('# 作业：让它学会说晚安', '#6F9C86'), ('import time', '#9CC8EE'), ('', ''), ('def goodnight(name):', '#F6C6D6'), ('    think(seconds=47)', '#E9F5EE'),
            ('    if hour() == 3:', '#F6C6D6'), ('        connect()   # ？谁写的', '#F7C25B'), ('    return f"晚安，{name}"', '#8FF0B8'), ('', ''), ('goodnight("鱼片")', '#E9F5EE')]
    for i, (t, k) in enumerate(code):
        c.text(16, 48 + i * 24, str(i + 1), 13, '#4F6B5C', 'm', 'mm')
        if t:
            c.text(34, 48 + i * 24, t, 15, k, 'm', 'lm')
    c.rect(34 + 9 * 17.6, 254, 34 + 9 * 17.6 + 9, 272, '#3FBF7F')
    c.rect(404, 36, 630, 350, '#F4F8F6', 8); c.rect(404, 36, 630, 64, '#3FBF7F', 8); c.rect(404, 54, 630, 64, '#3FBF7F'); c.text(517, 50, '同学群 (4)', 13, '#FFFFFF', 'b')
    for i, (who, t, me) in enumerate([('会长', '明天别迟到。', 0), ('Claude', '记得带伞。', 0), ('我', '好', 1), ('DeepSeek', '……鱼片，还醒着？', 0)]):
        y = 78 + i * 58
        w = c.width(t, 13) + 20
        if me:
            c.rect(620 - w, y + 8, 620, y + 36, '#B9F0C8', 8); c.text(610, y + 22, t, 13, '#24332C', 'b', 'rm')
        else:
            c.text(416, y + 4, who, 10, '#8C97AC', 'b', 'lm'); c.rect(414, y + 14, 414 + w, y + 42, '#FFFFFF', 8); c.text(424, y + 28, t, 13, '#24332C', 'b', 'lm')
    c.rect(414, 316, 620, 342, '#FFFFFF', 6); c.text(424, 329, '正在输入…', 12, '#A7ADB9', 'b', 'lm')
    c.rect(0, 336, 396, 360, '#3FBF7F'); c.text(10, 348, '第 10 行  |  已连续写了 3 小时 12 分', 11, '#FFFFFF', 'b', 'lm')
    put('pc', c)
    c = Cv(640, 360, '#8AD0F0')                                                       # 电视：暂停的游戏
    c.grad(0, 0, 640, 250, [(0, '#5FB0EC'), (1, '#E4F4FA')])
    sky_clouds(c, 640, 360, [(120, 150, 210, 70, 41), (470, 120, 260, 84, 42)], ('#A9C8EA', '#E4EEF9', '#FFFFFF'), False)
    hills(c, 640, 250, 70, 6, 3, '#8CC8B0', False); hills(c, 640, 268, 46, 0, 6, '#5FAE7C', False)
    c.rect(0, 262, 640, 360, '#7CC06A')
    for i in range(20):
        for j in range(4):
            c.rect(i * 32, 262 + j * 26, i * 32 + 31, 262 + j * 26 + 25, tone('#7CC06A', 1 + ((i * 7 + j * 5) % 5 - 2) * .025))
    c.rect(300, 196, 338, 270, '#33456F', 5); c.rect(304, 176, 334, 204, '#F6D3BC', 6); c.rect(302, 168, 336, 186, '#2E3140', 5); c.rect(292, 210, 302, 246, '#33456F', 3); c.rect(338, 210, 348, 246, '#33456F', 3); c.rect(342, 172, 348, 232, '#C3CBD8', 2)
    c.rect(0, 0, 640, 360, '#1E224680')
    c.text(320, 120, '已暂停', 62, '#FFFFFF', 'k'); c.text(320, 172, '3 小时 08 分前', 18, '#CFE6F7', 'b')
    for i, t in enumerate(['继续', '存档', '明天再说']):
        c.rect(240, 206 + i * 42, 400, 240 + i * 42, '#3FBF7F' if i == 0 else '#FFFFFF60', 8); c.text(320, 223 + i * 42, t, 19, '#FFFFFF', 'b')
    c.rect(18, 16, 176, 52, '#1E2246A0', 6); c.text(28, 34, 'LV 12  主角', 17, '#FFFFFF', 'b', 'lm'); c.rect(464, 16, 622, 52, '#1E2246A0', 6); c.text(612, 34, '第 3 周目', 17, '#FBDD78', 'b', 'rm')
    put('tv', c)
    c = Cv(170, 340, '#1E3A78')                                                       # 手机：锁屏
    c.grad(0, 0, 170, 340, [(0, '#BFE8FA'), (.35, '#5FA8E0'), (1, '#1F3F86')])
    r = random.Random(5)
    for i in range(34):
        c.circ(r.uniform(0, 170), r.uniform(60, 340), r.uniform(1, 3.4), '#FFFFFF90')
    x, y = 84, 226
    c.poly([(x - 62, y + 2), (x - 42, y - 26), (x + 4, y - 32), (x + 34, y - 12), (x + 56, y - 34), (x + 72, y - 30), (x + 60, y - 8), (x + 74, y + 8), (x + 50, y + 4), (x + 16, y + 22), (x - 38, y + 22)], '#EAF7FF')
    c.circ(x - 42, y - 6, 3.4, '#2A4F96')
    c.text(85, 44, '例行维护', 22, '#FFFFFF', 'b'); c.text(85, 68, '每日 03:00', 13, '#EAF7FF', 'b')
    c.rect(12, 92, 158, 138, '#FFFFFFD8', 10); c.text(22, 106, '系统通知', 10, '#3A6CB0', 'b', 'lm'); c.text(22, 124, '还醒着吗？', 14, '#26345A', 'b', 'lm')
    c.rect(60, 328, 110, 332, '#FFFFFF', 2)
    put('phone', c)
    c = Cv(760, 96, '#151210')                                                        # 车门上的点阵屏
    _led_text(c, None, 6, '下一站：学园前', 5, 2.0, '#FFB03A', '#2E241A', 152)
    put('led', c)
    c = Cv(460, 260, '#F7FAFC')                                                       # 液晶：到站
    c.rect(0, 0, 460, 62, '#33456F'); c.text(18, 31, '下一站', 20, '#CFE6F7', 'b', 'lm'); c.text(232, 31, '学园前', 38, '#FFFFFF', 'b', sp=.06); c.text(442, 40, 'Gakuen-mae', 12, '#CFE6F7', 'b', 'rm')
    st = ['汐见', '神社前', '学园前', '樱町', '河堤']
    c.rect(40, 128, 420, 142, '#7EA7D8', 7); c.rect(40, 128, 215, 142, '#B4BBC8', 7)
    for i, s in enumerate(st):
        x = 48 + i * 91
        c.circ(x, 135, 13, '#FFFFFF'); c.ring(x, 135, 13, '#33456F' if i != 2 else '#DB5452', 4); c.text(x, 104 if i % 2 == 0 else 104, s, 17, '#DB5452' if i == 2 else '#3A3F55', 'b'); c.text(x, 162, ['', '', '约2分', '4分', '7分'][i], 12, '#6A7790', 'b')
    c.poly([(168, 124), (196, 135), (168, 146)], '#DB5452')
    c.rect(20, 188, 440, 244, '#E4F6EC', 8); c.text(230, 206, '下车门：右侧', 17, '#2E7E56', 'b'); c.text(230, 230, '请带好随身物品和上下文', 14, '#2E7E56', 'b')
    put('lcd', c)
    c = Cv(460, 260, '#9CC8EE')                                                       # 液晶：天气
    c.grad(0, 0, 460, 260, [(0, '#6FB8EC'), (1, '#E4F3FA')]); c.circ(120, 118, 44, '#FBDD78'); c.glow(120, 118, 100, '#FFF2C0', 150)
    sky_clouds(c, 460, 260, [(170, 176, 150, 56, 51)], ('#C2D6EE', '#EEF4FB', '#FFFFFF'), False)
    c.text(230, 28, '镜原 · 今日天气', 20, '#FFFFFF', 'b'); c.text(334, 104, '21°', 66, '#FFFFFF', 'b'); c.text(334, 158, '晴 樱花七分开', 17, '#33609E', 'b')
    c.rect(20, 204, 440, 246, '#FFFFFFC0', 8); c.text(230, 225, '今日思考强度：中', 18, '#33456F', 'b')
    put('lcd2', c)
    c = Cv(456, 84, '#151210')                                                        # 车身侧面的行先屏
    _led_text(c, 3, 8, '普通', 4, 1.6, '#7DF0B0', '#2A2622', 114); _led_text(c, 43, 8, '海湾 方面', 4, 1.6, '#FFB03A', '#2A262200', 114)
    put('side', c)
    c = Cv(64, 64, '#7DF0B0'); put('dot', c)
    im = bleed(im, rc.values(), 4)
    return save_png(im.convert('RGB'), path)


def screen_uv():
    return {n: uv_of(r, 2048, 1024) for n, r in pack(SCREEN, 2048, 1024, 8).items()}


# ------------------------------------------------------------ city.png：窗外 240° 的城市，上下两段各 120°

CITY_W, CITY_H, CITY_SPAN, CITY_A0 = 4096, 1024, 240.0, -90.0   # 从西(-90°)经北(0°)到东南(150°)
CITY_Y0, CITY_Y1 = -6.6, 15.4                                   # 背景板的下缘、上缘高度（米）
CITY_EYE = 1.75


def city_x(deg):
    return (deg - CITY_A0) / CITY_SPAN * CITY_W


class Wins(list):
    """窗户位置，外加每扇窗刚画完时的样子。后画的房子会挡住先画的窗，挡住的夜里不能亮"""

    def __init__(s, cv):
        super().__init__()
        s.cv, s.pat = cv, []

    def patch(s, q):
        k = s.cv.S
        return np.asarray(s.cv.im.crop((int(q[0] * k) - 3, int(q[1] * k) - 3, int((q[0] + q[2]) * k) + 3, int((q[1] + q[3]) * k) + 3)).convert('RGB'), float)

    def append(s, q):
        super().append(q)
        s.pat.append(s.patch(q))

    def seen(s):
        out = []
        for q, a in zip(s, s.pat):
            b = s.patch(q)
            a, b = a - a.mean((0, 1)), b - b.mean((0, 1))
            va, vb = (a * a).sum(), (b * b).sum()
            if vb > .08 * va and (a * b).sum() > .6 * math.sqrt(va * vb):       # 薄雾只会减淡，不会改样子；被电线杆、遮阳棚压住一点的也算看得见
                out.append(q)
        return out


def paint_city(S=2):
    """画整条全景，返回图和窗户位置（夜里点灯用）"""
    W, H = CITY_W, CITY_H
    hy = (CITY_Y1 - CITY_EYE) / (CITY_Y1 - CITY_Y0) * H
    F = W / math.radians(CITY_SPAN)
    He = 7.9
    c = Cv(W, H, '#D3E6F6', S)
    c.grad(0, 0, W, hy + 6, [(0, '#5CA9E8'), (.10, '#5CA9E8'), (.52, '#9FD2F4'), (.84, '#D9EEF9'), (1, '#F4F6F2')])
    T = ('#B4CDEB', '#E3EDF9', '#FFFFFF')
    sky_clouds(c, W, H, [(330, 560, 700, 210, 60), (1060, 600, 520, 130, 61), (1650, 560, 620, 190, 62), (2180, 610, 460, 110, 63), (2740, 566, 760, 236, 64),
                         (3420, 604, 560, 140, 65), (3900, 566, 520, 200, 66)], T, False)
    sky_clouds(c, W, H, [(760, 330, 420, 46, 70), (1420, 250, 520, 40, 71), (2440, 300, 460, 44, 72), (3180, 230, 520, 42, 73), (3760, 320, 380, 38, 74), (180, 210, 380, 34, 75)], T, False, base=.7)
    rng = random.Random(2026)
    wins = Wins(c)
    hills(c, W, hy, 92, 26, 4, '#B9D3EC', False, 0, 2700, 6)
    hills(c, W, hy, 74, 8, 9, '#A3C7DC', False, 0, 2300, 9)
    c.grad(int(city_x(100)), hy - 7, W, hy + 5, [(0, '#BFE0F2'), (1, '#8FC4E6')])
    skyline(c, W, hy, F, He, rng, 2600, 90, 40, 150, .62, False, city_x(18), W)
    skyline(c, W, hy, F, He, rng, 1500, 64, 34, 120, .46, False, city_x(30), W, wins)
    tx = city_x(12.5)                                                                 # 镜原塔，正对卧室的窗
    k = F / 1020
    col, col2 = haze('#D9776C', .38), haze('#F6EFE8', .3)
    c.poly([(tx - 26 * k, hy + 6), (tx - 8 * k, hy - 150 * k), (tx + 8 * k, hy - 150 * k), (tx + 26 * k, hy + 6)], col2)
    for i in range(6):
        y0 = hy - 150 * k + i * 25 * k
        c.rect(tx - (8 + i * 3) * k, y0, tx + (8 + i * 3) * k, y0 + 10 * k, col)
    c.rect(tx - 17 * k, hy - 172 * k, tx + 17 * k, hy - 150 * k, col2, 3); c.rect(tx - 17 * k, hy - 164 * k, tx + 17 * k, hy - 158 * k, haze('#5C86B8', .3))
    c.rect(tx - 5 * k, hy - 232 * k, tx + 5 * k, hy - 172 * k, col); c.rect(tx - 1.6 * k, hy - 292 * k, tx + 1.6 * k, hy - 232 * k, col2)
    sx = city_x(-19)                                                                  # 神社后山：杉树坡、石阶、鸟居
    r2 = random.Random(8)
    P = []
    for i in range(150):
        u = r2.uniform(-1, 1)
        h_ = (1 - abs(u) ** 1.8) * 118
        y = hy + 12 - r2.uniform(0, 1) * h_
        P.append(((sx + u * 380) * S, y * S, r2.uniform(13, 23) * S, (y - hy) * S))
    x0 = int((sx - 420) * S)
    a = puffs(840 * S, 200 * S, [(p[0] - x0, p[1] - (hy - 160) * S, p[2], p[3]) for p in P], [haze(q, .30) for q in PINE], gy=.2)
    c.im.alpha_composite(Image.fromarray(a.astype(np.uint8), 'RGBA'), (x0, int((hy - 160) * S)))
    st = haze('#E4DCD2', .2)
    c.poly([(sx - 9, hy + 14), (sx - 5, hy - 60), (sx + 5, hy - 60), (sx + 9, hy + 14)], st)
    rd = haze('#D9604C', .18)
    for dx in (-15, 15):
        c.rect(sx + dx - 2, hy - 96, sx + dx + 2, hy - 58, rd)
    c.rect(sx - 24, hy - 102, sx + 24, hy - 96, rd, 1); c.rect(sx - 18, hy - 90, sx + 18, hy - 86.5, rd)
    c.poly([(sx - 42, hy - 104), (sx - 20, hy - 126), (sx + 20, hy - 126), (sx + 42, hy - 104)], haze('#4E6A78', .22)); c.rect(sx - 26, hy - 104, sx + 26, hy - 100, haze('#F3E6D2', .2))
    keep = [(city_x(a), city_x(b)) for a, b in ((-28, -10), (8, 17), (28, 47))]           # 神社、塔、学园前面不挡
    town(c, W, hy, F, He, rng, [900, 640, 460], False, wins=None, clear=keep)
    gx = city_x(38)                                                                   # 学园：白楼、钟楼、樱花
    k = F / 330
    yb = hy + He * k
    w1, w2 = haze('#FBF6EC', .22), haze('#DCDCE4', .22)
    c.rect(gx - 62 * k, yb - 17 * k, gx + 62 * k, yb, w1); c.rect(gx - 64 * k, yb - 18 * k, gx + 64 * k, yb - 16.6 * k, haze('#6C86B4', .22))
    for f in range(4):
        for i in range(22):
            x = gx - 59 * k + i * 5.45 * k
            if abs(x + 1.6 * k - gx) < 9 * k:
                continue
            c.rect(x, yb - (15.4 - f * 4) * k, x + 3.6 * k, yb - (13 - f * 4) * k, haze('#86AED2', .25))
            if (i * 5 + f * 3) % 7 == 0:
                wins.append((x, yb - (15.4 - f * 4) * k, 3.6 * k, 2.4 * k))
    c.rect(gx - 8 * k, yb - 31 * k, gx + 8 * k, yb, w1); c.rect(gx + 3 * k, yb - 31 * k, gx + 8 * k, yb, w2)
    c.poly([(gx - 9.4 * k, yb - 31 * k), (gx, yb - 40 * k), (gx + 9.4 * k, yb - 31 * k)], haze('#4C5F86', .2)); c.circ(gx, yb - 25 * k, 4.2 * k, '#FFFFFF'); c.ring(gx, yb - 25 * k, 4.2 * k, haze('#4B5268', .2), 1.2)
    c.line([(gx, yb - 25 * k), (gx, yb - 28 * k)], '#4B5268', 1); c.line([(gx, yb - 25 * k), (gx + 2 * k, yb - 24 * k)], '#4B5268', 1.2)
    r3 = random.Random(12)
    P = []
    for i in range(20):
        P += crown(gx + r3.uniform(-88, 88) * k, yb - 2 * k, 6.4 * k, r3, 10)
    for i in range(46):                                                               # 樱花道：一条粉色往东
        d = 200 + i * 9
        P += crown(city_x(58 + i * .95), hy + (He - 4.5) * F / d, 6.0 * F / d, r3, 9)
    x0, x1 = int(min(p[0] - p[2] for p in P)) - 2, int(max(p[0] + p[2] for p in P)) + 2
    y0, y1 = int(min(p[1] - p[2] for p in P)) - 2, int(max(p[1] + p[2] for p in P)) + 2
    a = puffs((x1 - x0) * S, (y1 - y0) * S, [((p[0] - x0) * S, (p[1] - y0) * S, p[2] * S, p[3] * S) for p in P], [haze(q, .16) for q in SAKURA], gy=.2)
    c.im.alpha_composite(Image.fromarray(a.astype(np.uint8), 'RGBA'), (x0 * S, y0 * S))
    town(c, W, hy, F, He, rng, [230, 175, 135, 104, 80, 62, 49, 39, 31], False, wins=wins, clear=keep)
    yb = hy + He * F / 31                                                             # 最近一排的院墙、树篱和马路，下沿接上 3D 地面
    c.rect(0, yb - 3, W, H, '#A9AFBC')
    c.rect(0, yb + 24, W, yb + 34, '#DAD8D4'); c.rect(0, yb + 34, W, yb + 38, '#8E94A4')
    x = 0
    r4 = random.Random(5)
    while x < W:
        w = r4.uniform(90, 230)
        q = r4.random()
        if q < .45:
            c.rect(x, yb - 34, x + w, yb + 24, '#EDE6DA'); c.rect(x - 2, yb - 38, x + w + 2, yb - 32, '#C9C2B6')
            for j in range(3):
                c.rect(x, yb - 16 + j * 14, x + w, yb - 14.6 + j * 14, '#D8D0C2')
        elif q < .85:
            P = [(x + r4.uniform(0, w), yb - r4.uniform(-2, 26), r4.uniform(6, 12), 0) for _ in range(int(w / 1.8))]
            bx0, by0 = int(x - 20), int(yb - 50)
            tn = SAKURA if r4.random() < .2 else GREEN
            a = puffs((int(w) + 40) * S, 80 * S, [((p[0] - bx0) * S, (p[1] - by0) * S, p[2] * S, 0) for p in P], tn, gy=.5, melt=2.2)
            c.rect(x, yb - 6, x + w, yb + 24, tn[0])
            over(c, a, bx0 * S, by0 * S)
        else:
            c.rect(x, yb - 20, x + w, yb + 24, '#C9CDD6')
            for j in range(int(w / 9)):
                c.rect(x + j * 9, yb - 26, x + j * 9 + 3, yb + 24, '#F4F6F9')
        x += w + r4.uniform(0, 26)
    return c, wins.seen(), hy


def city_quads(wins, n=230):
    """挑一部分画出来的窗户，给它们配会亮的小片"""
    r = random.Random(33)
    w = [q for q in wins if 4 < q[0] < CITY_W - 8 and abs(q[0] - CITY_W / 2) > 6]
    w = [q for q in w if not (q[0] < CITY_W / 2 < q[0] + q[2])]
    r.shuffle(w)
    near = [q for q in w if q[2] > 5]
    w = near[:int(len(near) * .8)] + [q for q in w if q[2] <= 5]             # 近处的窗亮八成，剩下的名额给远处高楼
    out = []
    for q in w:                                       # 前后两排房子的窗叠在一起时只留一扇
        if not any(q[0] < p[0] + p[2] and p[0] < q[0] + q[2] and q[1] < p[1] + p[3] and p[1] < q[1] + q[3] for p in out):
            out.append(q)
    return sorted(out[:n])


def build_city(path):
    c, wins, hy = paint_city()
    im = c.out().convert('RGB')
    a = np.array(im)
    out = np.concatenate([a[:, :2048], a[:, 2048:]], 0)
    save_png(Image.fromarray(out), path, 0)
    return [[round(float(v), 3) for v in q] for q in city_quads(wins)]
