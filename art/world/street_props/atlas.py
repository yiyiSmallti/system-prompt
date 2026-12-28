"""图集：A 颜色带、材质和不发光的印刷面；B 招牌、标签、海报；C 叶片和铁丝网（带透明）；E 剧情小道具，画在 atlas_e.py；F、G、H 神社长桌饭的桌子、饭菜、大锅这些，画在 atlas_f.py、atlas_g.py、atlas_h.py。
规则：颜色带的上端是棱边高光，下面是由亮到暗、偏冷的渐变；所有 UV 都落在自己的格子里，不平铺。"""

import math
from collections import OrderedDict, namedtuple
import numpy as np
from scipy import ndimage
from PIL import Image, ImageFilter
from paint import Canvas, SS, dark, lite, mix, rgb, spline
import atlas_e, atlas_f, atlas_g, atlas_h, atlas_i, atlas_j, atlas_k

SIZE = {"A": (2048, 2048), "B": (2048, 2048), "C": (1024, 1024), "E": atlas_e.SIZE, "F": atlas_f.SIZE, "G": atlas_g.SIZE, "H": atlas_h.SIZE, "I": atlas_i.SIZE, "J": atlas_j.SIZE, "K": atlas_k.SIZE}
FILES = {"A": "street_surface.png", "B": "street_print.png", "C": "street_leaf.png", "E": atlas_e.FILE, "F": atlas_f.FILE, "G": atlas_g.FILE, "H": atlas_h.FILE, "I": atlas_i.FILE, "J": atlas_j.FILE, "K": atlas_k.FILE}
PAD = 4
Reg = namedtuple("Reg", "name atlas w h fn meta")
REG = OrderedDict()

# ---------------------------------------------------------------- 颜色带
STRIPS = dict(
    white="#F7F4EE",
    cream="#F4E7CC",
    ivory="#EFE6D8",
    paper="#FBF7EC",
    offwhite="#E6E7EC",
    grey_l="#D2D9E3",
    grey="#AEB9C9",
    grey_d="#7F8BA3",
    steel="#C6D0DC",
    steel_d="#94A2B8",
    zinc="#B4C0CE",
    iron="#3C4663",
    black="#2A3048",
    rubber="#3A4056",
    void="#1B2036",
    slate="#566180",
    red="#E0463E",
    red_d="#B2322F",
    brick="#C4614A",
    coral="#F0806A",
    rust="#A9553F",
    orange="#F28A35",
    amber="#F6B23C",
    yellow="#FFD04A",
    gold="#DCA645",
    brass="#C8984C",
    green="#3FBF7F",
    green_d="#2B8C62",
    leaf="#79BC5C",
    leaf_l="#A5D66F",
    leaf_d="#3F8656",
    leaf_dd="#2F6A4E",
    mint="#A9E0C6",
    phone="#62ACE2",
    olive="#8C9A55",
    blue="#3E7ED2",
    blue_d="#2B58A2",
    sky="#9CC8EE",
    sky_l="#CFE5F7",
    navy="#324268",
    navy_d="#242E50",
    cyan="#59C3DB",
    teal="#3E9AA0",
    pink="#F6C6D6",
    pink_l="#FBE0E9",
    rose="#E988AC",
    magenta="#D7567F",
    lilac="#BFB2E8",
    violet="#7F6ABA",
    wood_l="#DDB07C",
    wood="#BE8556",
    wood_d="#83573D",
    cocoa="#5E3E33",
    kraft="#D4A978",
    kraft_l="#E6C596",
    kraft_d="#B4875A",
    straw="#E3C785",
    terra="#CB7650",
    terra_d="#A65B40",
    soil="#6A4B3D",
    stone="#CFCBD0",
    stone_d="#A7A5B4",
    concrete="#C3C5CC",
    skin_w="#5D92DC",
    bean="#4A3329",
    tea="#C9853B",
    matcha="#8FB45A",
    lemon="#FFE063",
    peach="#FBB9A4",
    milk="#FFF6E6",
    water="#BFE6F7",
    mirror="#CFE6F5",
    rice="#FFFDF6",
    salmon="#F79B78",
    fishblue="#6FA3C8",
    denim="#5C7FB3",
    wisteria="#A99BDC",
    # 灯
    l_warm="#FFE6AE",
    l_white="#F4F9FF",
    l_cool="#D6ECFF",
    l_green="#4FDB9A",
    l_red="#FF7466",
    l_amber="#FFB64A",
    l_blue="#8CCBFF",
    l_pink="#FFC2DA",
)


def deep(base):
    """暗部的走向：黄橙木色往橙红走，其余往紫走，都不发灰。"""
    r, g, b = rgb(base)
    return mix(base, "#C8582F" if r > 150 and r - b > 70 and g > 90 else "#6A5AA8", 0.20)


def strip_paint(name, base):
    def fn(c):
        lamp = name.startswith("l_")
        hi = lite(base, 0.30 if lamp else 0.34)
        top, bot = (lite(base, 0.16), mix(base, "#FFFFFF", -0.02) if name != "l_green" else "#3FBF7F") if lamp else (lite(base, 0.13), deep(base))
        c.grad(0, 16, c.w, c.h, top, bot)
        c.rect(0, 0, c.w, 16, hi)

    return fn


for _n, _c in STRIPS.items():
    REG["c_" + _n] = Reg("c_" + _n, "A", 16, 160, strip_paint(_n, _c), dict(color=_c))


def reg(name, atlas, w, h, **meta):
    def deco(fn):
        REG[name] = Reg(name, atlas, w, h, fn, meta)
        return fn

    return deco


# ---------------------------------------------------------------- 材质块（meta: m=(宽米,高米) 对应的真实尺寸，edge=棱边颜色带）
def wood(base, knots=2):
    def fn(c):
        w, h, r = c.w, c.h, c.rng
        c.grad(0, 0, w, h, lite(base, 0.08), mix(base, "#7A5AA0", 0.08))
        for i in range(int(h / 9)):  # 宽而淡的色带
            y = r.uniform(0, h)
            t = r.uniform(3, 9)
            col = r.choice((lite(base, 0.14), dark(base, 0.10), dark(base, 0.06)))
            p = [(x, y + 3.5 * math.sin(x / w * r.uniform(4, 9) + i)) for x in np.linspace(-4, w + 4, 14)]
            c.line(spline(p, False, 4), col, t, 0.55)
        for i in range(int(h / 6)):  # 细木纹
            y = r.uniform(0, h)
            x0 = r.uniform(-w * 0.3, w * 0.8)
            ln = r.uniform(0.3, 0.9) * w
            p = [(x, y + 2.6 * math.sin(x / w * 7 + i * 0.7)) for x in np.linspace(x0, x0 + ln, 10)]
            c.line(spline(p, False, 4), dark(base, r.uniform(0.18, 0.34)), r.uniform(0.7, 1.5), 0.8)
        for i in range(knots):
            x, y = r.uniform(0.1, 0.9) * w, r.uniform(0.2, 0.8) * h
            for k, s in enumerate((9, 6, 3)):
                c.el(x, y, s * 1.9, s, None, 0.8, ol=dark(base, 0.22 + 0.08 * k), w=1.1)
            c.el(x, y, 3.4, 1.8, dark(base, 0.42))

    return fn


reg("t_wood", "A", 512, 192, m=(1.1, 0.40), edge="wood_l")(wood("#C48A59"))
reg("t_wood_l", "A", 512, 160, m=(1.1, 0.34), edge="kraft_l")(wood("#DDB07C", 1))
reg("t_wood_d", "A", 512, 160, m=(1.1, 0.34), edge="wood")(wood("#8A5C41", 1))


@reg("t_concrete", "A", 256, 512, m=(0.9, 1.8), edge="offwhite")
def _(c):
    c.grad(0, 0, c.w, c.h, "#D3D4DB", "#B5B6C6")
    for i in range(16):
        x = c.rng.uniform(0, c.w)
        c.line(
            [(x, c.rng.uniform(-20, 200)), (x + c.rng.uniform(-3, 3), c.rng.uniform(240, 540))],
            c.rng.choice(("#DDDEE4", "#B9BACA")),
            c.rng.uniform(3, 12),
            0.35,
        )
    for i in range(60):
        c.el(c.rng.uniform(0, c.w), c.rng.uniform(0, c.h), c.rng.uniform(0.8, 2.4), c=c.rng.choice(("#A3A4B8", "#E4E4EA")), a=0.6)
    c.wash(0.03, 4)


@reg("t_stone", "A", 384, 192, m=(1.2, 0.6), edge="white")
def _(c):
    c.rect(0, 0, c.w, c.h, "#D4D0D4")
    for i in range(46):  # 花岗岩：大小两层圆润色块
        x, y, s = c.rng.uniform(0, c.w), c.rng.uniform(0, c.h), c.rng.uniform(5, 20)
        c.blob(
            [
                (x + s * math.cos(a) * c.rng.uniform(0.6, 1.2), y + 0.6 * s * math.sin(a) * c.rng.uniform(0.6, 1.2))
                for a in np.linspace(0, math.tau, 7)[:-1]
            ],
            c.rng.choice(("#DEDADD", "#C6C1CB", "#CCC8CF")),
            0.7,
        )
    for i in range(150):
        c.el(c.rng.uniform(0, c.w), c.rng.uniform(0, c.h), c.rng.uniform(0.7, 1.9), c=c.rng.choice(("#A9A3B6", "#EFECEE", "#B8A9AE")), a=0.75)
    c.wash(0.03, 5)


@reg("t_kraft", "A", 384, 224, m=(0.7, 0.41), edge="kraft_l")
def _(c):
    c.grad(0, 0, c.w, c.h, "#DDB585", "#C99C6E")
    for x in range(0, c.w, 6):
        c.line([(x, 0), (x, c.h)], "#CDA173", 1.2, 0.5)
    for i in range(9):
        y = c.rng.uniform(0, c.h)
        c.line([(c.rng.uniform(0, 100), y), (c.rng.uniform(200, 384), y + c.rng.uniform(-2, 2))], "#E9C79A", c.rng.uniform(1, 5), 0.4)
    c.wash(0.035, 5)


@reg("t_terra", "A", 160, 128, m=(0.5, 0.4), edge="salmon")
def _(c):
    c.grad(0, 0, c.w, c.h, "#D68660", "#B4664A")
    for y in (18, 44, 47, 80, 104):
        c.line([(0, y), (c.w, y)], c.rng.choice(("#E39A74", "#A95C43")), 2.4, 0.6)
    for i in range(7):
        c.el(c.rng.uniform(0, 160), c.rng.uniform(20, 110), c.rng.uniform(8, 20), c.rng.uniform(3, 7), "#E2A081", 0.35)


@reg("t_soil", "A", 128, 128, m=(0.4, 0.4), edge="soil")
def _(c):
    c.rect(0, 0, 128, 128, "#6B4B3E")
    for i in range(110):
        c.el(
            c.rng.uniform(0, 128),
            c.rng.uniform(0, 128),
            c.rng.uniform(2, 6),
            c.rng.uniform(1.5, 4.5),
            c.rng.choice(("#7D5A49", "#573A33", "#8E6A55", "#5E4038")),
        )


@reg("t_zinc", "A", 192, 192, m=(0.8, 0.8), edge="white")
def _(c):
    c.grad(0, 0, c.w, c.h, "#C9D3DF", "#A3B0C2")
    for i in range(5):
        x = c.rng.uniform(-40, 200)
        c.poly([(x, 192), (x + 70, 0), (x + 70 + c.rng.uniform(8, 26), 0), (x + c.rng.uniform(8, 26), 192)], "#DCE5EE", 0.45)


@reg("t_weave", "A", 192, 128, m=(0.36, 0.24), edge="straw")
def _(c):
    c.rect(0, 0, 192, 128, "#A9763F")
    for j in range(8):
        for i in range(-1, 9):
            x = i * 24 + (12 if j % 2 else 0)
            y = j * 16
            c.rr(x + 1, y + 1.5, x + 22, y + 14.5, 5, "#DDB46E")
            c.rr(x + 3, y + 3, x + 20, y + 7, 2, "#EFD08F")
            c.line([(x + 23.5, y), (x + 23.5, y + 16)], "#8C5D32", 1.4)


@reg("t_hazard", "A", 256, 48, m=(0.85, 0.16), edge="yellow")
def _(c):
    c.rect(0, 0, 256, 48, "#FFCE45")
    for i in range(-1, 6):
        c.poly([(i * 51.2, 48), (i * 51.2 + 25.6, 48), (i * 51.2 + 73.6, 0), (i * 51.2 + 48, 0)], "#2F3550")


@reg("t_cork", "A", 192, 192, m=(0.6, 0.6), edge="wood_l")
def _(c):
    c.rect(0, 0, 192, 192, "#D1A06C")
    for i in range(300):
        c.el(
            c.rng.uniform(0, 192),
            c.rng.uniform(0, 192),
            c.rng.uniform(1, 3.6),
            c.rng.uniform(1, 2.6),
            c.rng.choice(("#BD8A58", "#DDB27F", "#C5925E", "#E5BF8F")),
            0.8,
        )
    c.wash(0.03, 4)


def gloss(base):
    """大面积烤漆：斜向的柔和反光带。"""

    def fn(c):
        w, h = c.w, c.h
        c.grad(0, 0, w, h, lite(base, 0.10), mix(base, "#5C4C9C", 0.16))
        for x, t, a in ((0.10, 0.16, 0.30), (0.32, 0.05, 0.34), (0.74, 0.10, 0.22)):
            c.poly([(x * w, h), ((x + 0.42) * w, 0), ((x + 0.42 + t) * w, 0), ((x + t) * w, h)], lite(base, 0.34), a)
        c.im = c.im.filter(ImageFilter.GaussianBlur(1.6))

    return fn


for _n, _c in (("red", "#E0463E"), ("white", "#EEF0F3"), ("blue", "#3E7ED2"), ("green", "#4DB48A"), ("navy", "#3A4A74"), ("cream", "#F4E7CC")):
    reg("g_" + _n, "A", 160, 224, m=(0.8, 1.1), edge=_n)(gloss(_c))


@reg("t_manhole", "A", 384, 384, m=(0.64, 0.64), edge="steel_d")
def _(c):
    o = 192
    c.rect(0, 0, 384, 384, "#7B87A0")
    c.el(o, o, 190, c="#8E9AB2")
    c.el(o, o, 178, c="#5F6A85")
    c.el(o, o, 172, c="#8A96AE")
    for k in range(24):
        a = math.radians(k * 15)
        s, q = math.sin(a), math.cos(a)
        c.line([(o + 132 * s, o - 132 * q), (o + 160 * s, o - 160 * q)], "#5F6A85", 9)
        c.line([(o + 132 * s - 1.6, o - 132 * q - 1.6), (o + 160 * s - 1.6, o - 160 * q - 1.6)], "#A8B3C6", 2.4)
    c.el(o, o, 122, c="#5F6A85")
    c.el(o, o, 117, c="#8A96AE")
    c.sakura(o, o - 6, 82, "#F2BFD0", "#D98AA6")
    c.arc(o, o, 104, 200, 340, "#5F6A85", 4)
    c.text(o, o + 96, "镜原市 · 雨水", 21, "#3F4964", "black", st=2.4, sc="#AEB9CB")


# ---------------------------------------------------------------- 图集 A 里的印刷面（不发光的小件）
@reg("bx_fragile", "A", 256, 192, edge="kraft_l")
def _(c):
    REG["t_kraft"].fn(c)
    ink = "#7A4A2E"
    c.wrect(16, 16, 240, 176, ink, 3, 0.5)
    c.text(96, 58, "易碎物品", 34, ink)  # 上缘让开封箱带，下面留给面单
    c.text(96, 88, "轻拿轻放", 22, ink, "bold")
    c.text(96, 115, "镜原速运", 20, ink, "smiley")
    for x in (190, 216):  # 向上箭头
        c.poly([(x, 34), (x + 11, 52), (x + 4, 52), (x + 4, 80), (x - 4, 80), (x - 4, 52), (x - 11, 52)], ink)
    c.line([(176, 88), (230, 88)], ink, 3)
    c.poly([(186, 104), (220, 104), (214, 128), (206, 136), (206, 152), (216, 158), (190, 158), (200, 152), (200, 136), (192, 128)], ink)


@reg("bx_rice", "A", 256, 192, edge="kraft_l")
def _(c):
    REG["t_kraft"].fn(c)
    c.rect(0, 58, 256, 146, "#3E8F66")
    c.rect(0, 62, 256, 65, "#A9E0C6")
    c.rect(0, 139, 256, 142, "#A9E0C6")
    c.text(100, 92, "镜原新米", 38, "#FFFDF6", "pop")
    c.text(100, 124, "5 kg · 河堤农家", 18, "#FFFDF6", "bold")
    c.poly(spline([(188, 104), (232, 104), (226, 124), (210, 132), (194, 124)], n=5), "#E0463E")
    c.poly(spline([(190, 103), (196, 88), (210, 80), (224, 88), (230, 103)], n=6), "#FFFFFF")
    c.text(128, 30, "白 米 饭 专 用", 16, "#7A4A2E", "bold")
    c.text(128, 166, "产地直送", 18, "#7A4A2E", "bold")


@reg("bx_label", "A", 128, 88)
def _(c):
    c.rr(0, 0, 128, 88, 3, "#FFFFFF")
    c.rect(0, 0, 128, 20, "#E0463E")
    c.text(6, 10, "镜原速运", 14, "#FFFFFF", "smiley", "lm")
    c.text(122, 10, "加急", 12, "#FFFFFF", "bold", "rm")
    c.text(6, 32, "收：潜川学园 2年C班", 10.5, "#2B3150", "bold", "lm")
    c.text(6, 47, "寄：站前商店街 书店", 10, "#5A617C", "med", "lm")
    c.line([(5, 56), (123, 56)], "#C9CEDC", 1)
    c.bars(6, 60, 84, 22)
    c.qr(100, 60, 23)


def crate_side(bg, fg, name, sub, icon):
    def fn(c):
        c.grad(0, 0, c.w, c.h, lite(bg, 0.08), dark(bg, 0.10))
        c.rr(5, 5, c.w - 5, c.h - 5, 8, None, ol=dark(bg, 0.24), w=2.5)
        icon(c)
        c.text(c.w * 0.635, c.h * 0.43, name, 27, fg, "pop", st=2, sc=dark(bg, 0.4))
        c.text(c.w * 0.635, c.h * 0.75, sub, 11, fg, "black", sp=0.6)

    return fn


def _seagull(c):
    c.el(35, 48, 22, c="#FFFFFF")
    c.el(35, 48, 18.5, c="#4C9AD2")
    c.poly(spline([(21, 50), (28, 41), (35, 49), (43, 39), (51, 47), (42, 46), (36, 56), (28, 48)], n=5), "#FFFFFF")
    c.arc(35, 56, 11, 20, 160, "#CFE5F7", 2.2)


def _bubble(c):
    c.el(35, 48, 22, c="#FFFFFF")
    c.el(35, 48, 18.5, c="#F0806A")
    for x, y, r in ((29, 53, 6), (41, 47, 4.8), (33, 40, 3.4), (42, 57, 2.8)):
        c.el(x, y, r, c="#FFFFFF")
        c.el(x + 0.6, y + 0.6, r * 0.66, c="#F0806A")


reg("cr_yellow", "A", 192, 96, edge="yellow")(crate_side("#F6B838", "#FFFFFF", "镜湖啤酒", "MIRROR LAKE", _seagull))
reg("cr_red", "A", 192, 96, edge="coral")(crate_side("#D9443D", "#FFFFFF", "咕噜汽水", "GULU SODA", _bubble))


@reg("lb_beer", "A", 64, 48)
def _(c):
    c.rect(0, 0, 64, 48, "#F7EBD0")
    c.rect(0, 0, 64, 5, "#C8984C")
    c.rect(0, 43, 64, 48, "#C8984C")
    c.el(32, 24, 17, c="#4C9AD2")
    c.text(32, 24, "镜湖", 14, "#FFFFFF")


@reg("mail_front", "A", 256, 288, edge="red")
def _(c):
    """邮筒正面：和红漆同底色，凹槽、投信口由模型做。"""
    c.grad(0, 0, 256, 288, "#E65049", "#C63C3A")
    c.poly([(150, 0), (190, 0), (40, 288), (0, 288)], "#EF6E64", 0.5)
    c.poly([(204, 0), (214, 0), (64, 288), (54, 288)], "#EF6E64", 0.5)
    c.text(76, 30, "本市", 20, "#FFF4E8")
    c.text(180, 30, "外地 · 航空", 20, "#FFF4E8")
    c.rr(34, 118, 222, 214, 10, "#FFF7EC")
    c.rr(39, 123, 217, 209, 7, None, ol="#E0463E", w=2)
    c.rr(52, 142, 106, 182, 4, "#E0463E")
    c.poly([(52, 143), (106, 143), (79, 166)], "#FFF7EC")
    c.line([(52, 143), (79, 166), (106, 143)], "#E0463E", 3)
    c.text(163, 152, "邮政", 38, "#C93A36")
    c.text(163, 190, "镜原邮局", 18, "#C93A36", "bold")
    c.text(128, 264, "POST", 22, "#FFF4E8", "black", sp=8)


@reg("mail_arch", "A", 176, 60)
def _(c):
    """邮筒拱顶的徽标：整块拱形一起印。"""
    c.rect(0, 0, 176, 60, "#FFF7EC")
    p = [(88 - 82 * math.cos(math.pi * i / 24), 56 - 51 * math.sin(math.pi * i / 24)) for i in range(25)]
    c.line(p + [p[0]], "#E0463E", 2)
    c.rr(65, 16, 111, 48, 4, "#E0463E")
    c.poly([(65, 17), (111, 17), (88, 36)], "#FFF7EC")
    c.line([(65, 17), (88, 36), (111, 17)], "#E0463E", 2.6)
    for s in (-1, 1):
        for y, a, b in ((26, 30, 46), (35, 30, 60), (44, 30, 52)):
            c.line([(88 + s * a, y), (88 + s * b, y)], "#E0463E", 3)


@reg("mail_time", "A", 112, 112)
def _(c):
    c.rr(0, 0, 112, 112, 5, "#FFFDF6")
    c.rr(3, 3, 109, 27, 4, "#E0463E")
    c.text(56, 15, "开箱时间", 15, "#FFFFFF")
    for i, (a, b) in enumerate((("上午", "09:30"), ("下午", "13:00"), ("傍晚", "17:30"))):
        y = 43 + i * 20
        c.text(10, y, a, 13, "#5A617C", "bold", "lm")
        c.text(102, y, b, 16, "#2B3150", "black", "rm")
        c.line([(8, y + 10), (104, y + 10)], "#E6DCD0", 1)
    c.text(56, 102, "周日休息", 10, "#A05048", "bold")


def bin_face(bg, title, icon):
    def fn(c):
        c.grad(0, 0, c.w, c.h, lite(bg, 0.10), dark(bg, 0.10))
        c.rr(8, 8, c.w - 8, c.h - 8, 9, None, ol="#FFFFFF", w=2)
        icon(c, c.w / 2, 58)
        c.text(c.w / 2, 118, title, 21, "#FFFFFF")

    return fn


def ic_recycle(c, x, y):
    for k in range(3):
        a = math.radians(120 * k)
        s, o = math.sin(a), math.cos(a)
        P = lambda px, py: (x + px * o - py * s, y + px * s + py * o)
        c.poly([P(-15, -32), P(9, -32), P(24, -8), P(13, -2), P(3, -20), P(-9, -20)], "#FFFFFF")
        c.poly([P(30, -14), P(25, 8), P(5, 0)], "#FFFFFF")


def ic_food(c, x, y):
    c.poly(spline([(x - 6, y - 26), (x + 14, y - 30), (x + 6, y - 16)], n=6), "#FFFFFF")
    c.blob([(x, y - 14), (x + 20, y - 20), (x + 28, y), (x + 14, y + 28), (x, y + 24), (x - 14, y + 28), (x - 28, y), (x - 20, y - 20)], "#FFFFFF")
    c.el(x + 24, y + 4, 11, c=c.im.getpixel((int(20 * SS), int(60 * SS)))[:3])


def ic_other(c, x, y):
    c.rr(x - 20, y - 14, x + 20, y + 28, 5, "#FFFFFF")
    c.rr(x - 26, y - 24, x + 26, y - 17, 3, "#FFFFFF")
    c.rr(x - 9, y - 31, x + 9, y - 25, 2, "#FFFFFF")
    for k in (-10, 0, 10):
        c.line([(x + k, y - 6), (x + k, y + 20)], "#7F8BA3", 3)


def ic_toxic(c, x, y):
    c.rr(x - 13, y - 16, x + 13, y + 28, 5, "#FFFFFF")
    c.rect(x - 6, y - 24, x + 6, y - 16, "#FFFFFF")
    c.poly([(x + 3, y - 10), (x - 8, y + 9), (x - 1, y + 9), (x - 3, y + 24), (x + 8, y + 3), (x + 1, y + 3)], "#E0463E")


for _n, _bg, _t, _i in (
    ("bin_recycle", "#3E7ED2", "可回收物", ic_recycle),
    ("bin_food", "#3FA56F", "厨余垃圾", ic_food),
    ("bin_other", "#6D7892", "其他垃圾", ic_other),
    ("bin_toxic", "#E0463E", "有害垃圾", ic_toxic),
):
    reg(_n, "A", 112, 144, edge="white")(bin_face(_bg, _t, _i))


@reg("pole_no", "A", 64, 160)
def _(c):
    c.rr(0, 0, 64, 160, 4, "#F7F4EE")
    c.rect(0, 0, 64, 34, "#3E8F66")
    c.poly([(36, 4), (22, 19), (31, 19), (27, 31), (42, 14), (33, 14)], "#FFE063")
    c.vtext(20, 52, "镜原电力", 17, "#2B3150", "bold", 1.12)
    c.vtext(45, 50, "07128", 17, "#2B3150", "black", 1.12)
    c.text(32, 146, "勿爬", 15, "#E0463E")


@reg("pole_ad", "A", 96, 256)
def _(c):
    c.rr(0, 0, 96, 256, 5, "#FFE27A")
    c.rr(4, 4, 92, 252, 4, None, ol="#D7567F", w=3)
    c.vtext(66, 34, "老街钟表店", 28, "#C93A5E", "pop", 1.08)
    c.vtext(28, 34, "修表 · 换电池", 17, "#5A3B4F", "bold", 1.1)
    c.el(66, 196, 19, c="#FFFFFF", ol="#5A3B4F", w=3)
    c.line([(66, 196), (66, 184)], "#5A3B4F", 3)
    c.line([(66, 196), (75, 200)], "#5A3B4F", 3)
    c.text(48, 235, "前方 200 米 ↑", 11, "#5A3B4F", "black")


@reg("ac_badge", "A", 96, 36)
def _(c):
    c.rect(0, 0, 96, 36, "#E9EBEF")
    c.arc(15, 20, 9, 190, 350, "#3E7ED2", 3)
    c.arc(15, 27, 9, 190, 350, "#9CC8EE", 3)
    c.text(58, 18, "微凉", 24, "#3A4A74", "smiley")


@reg("ac_label", "A", 64, 80)
def _(c):
    c.rr(0, 0, 64, 80, 3, "#FFFFFF")
    c.rect(0, 0, 64, 15, "#4C9AD2")
    c.text(32, 7.5, "能效标识", 10, "#FFFFFF", "bold")
    for i, col in enumerate(("#3FA56F", "#8FC45A", "#FFD04A", "#F28A35")):
        c.rect(6, 20 + i * 11, 24 + i * 8, 28 + i * 11, col)
    c.text(32, 71, "1 级 省电", 11, "#2B3150", "black")


@reg("hyd_plate", "A", 80, 80)
def _(c):
    c.rect(0, 0, 80, 80, "#E0463E")
    c.el(40, 40, 37, c="#FFF7EC")
    c.el(40, 40, 32, c="#C93A36")
    c.text(40, 31, "119", 26, "#FFFFFF")
    c.text(40, 53, "消防栓", 15, "#FFE063", "black")


@reg("fount_label", "A", 128, 160)
def _(c):
    c.rect(0, 0, 128, 160, "#3F8FC9")
    c.rr(5, 5, 123, 155, 10, None, ol="#CFE5F7", w=3)
    c.blob([(64, 16), (84, 48), (79, 72), (64, 80), (49, 72), (44, 48)], "#FFFFFF")
    c.arc(64, 59, 13, 100, 170, "#9CC8EE", 4)
    c.text(64, 103, "直饮水", 30, "#FFFFFF")
    c.text(64, 134, "凉 · 已过滤", 16, "#E3F2FC", "bold")


@reg("rack_sign", "A", 160, 112)
def _(c):
    c.rect(0, 0, 160, 112, "#3E7ED2")
    c.rr(4, 4, 156, 108, 8, None, ol="#FFFFFF", w=3)
    for x in (52, 108):
        c.el(x, 52, 20, c=None, ol="#FFFFFF", w=4)
    c.line([(52, 52), (68, 26), (96, 26), (108, 52)], "#FFFFFF", 4)
    c.line([(68, 26), (80, 52), (52, 52)], "#FFFFFF", 4)
    c.line([(80, 52), (96, 26)], "#FFFFFF", 4)
    c.line([(62, 18), (74, 18)], "#FFFFFF", 5)
    c.line([(96, 26), (92, 15), (103, 14)], "#FFFFFF", 4)
    c.text(80, 90, "自行车停放处", 20, "#FFFFFF")


@reg("bike_plate", "A", 64, 40)
def _(c):
    c.rr(0, 0, 64, 40, 4, "#FFD04A")
    c.text(32, 11, "镜原", 11, "#2B3150", "black")
    c.text(32, 27, "2C·07", 17, "#2B3150", "black")


@reg("bench_plate", "A", 128, 32)
def _(c):
    c.rr(0, 0, 128, 32, 4, "#DDB45E")
    c.rr(2, 2, 126, 30, 3, None, ol="#9C6E33", w=1.4)
    c.text(64, 16, "送给走累了的你", 14, "#5E3E1E", "kai")


@reg("plant_tag", "A", 176, 66)
def _(c):
    c.rr(0, 0, 176, 66, 6, "#F7F4EE")
    c.rr(4, 4, 172, 62, 4, None, ol="#79BC5C", w=2)
    c.sakura(32, 34, 20, "#F48FB1", "#D7567F")
    c.text(110, 25, "请爱护花草", 21, "#2F6A4E", "black")
    c.text(110, 48, "它们也在上班", 13.5, "#5E7F6C", "bold")


@reg("umb_sign", "A", 144, 80)
def _(c):
    c.rr(0, 0, 144, 80, 6, "#FFF7E6")
    c.wrect(5, 5, 139, 75, "#4C9AD2", 2)
    c.arc(29, 40, 13, 180, 360, "#E988AC", 14)
    c.line([(29, 38), (29, 62)], "#5A617C", 3)
    c.arc(25, 62, 4, 0, 180, "#5A617C", 3)
    c.hand(94, 27, "爱心雨伞", 19, "#2B58A2")
    c.hand(94, 55, "用完请还回来", 12.5, "#5A617C", "kai")


@reg("letter_nums", "A", 192, 128)
def _(c):
    for i, n in enumerate(("101", "102", "103", "104", "201", "202", "203", "204")):
        x, y = (i % 2) * 96, (i // 2) * 32
        c.rect(x, y, x + 96, y + 32, "#F7F4EE")
        c.rr(x + 3, y + 3, x + 93, y + 29, 3, None, ol="#C7CDD9", w=1.5)
        c.text(x + 28, y + 16, n, 19, "#324268")
        c.text(x + 68, y + 16, ("林", "江", "陈·许", "周", "鱼片", "沈", "何", "空房")[i], 14, "#5A617C", "kai")


@reg("cat_sign", "A", 128, 96, edge="kraft_l")
def _(c):
    REG["t_kraft"].fn(c)
    c.cat(24, 53, 17, "#3B3F55")
    c.hand(85, 27, "猫咪食堂", 18, "#5A3B2E")
    c.hand(86, 51, "每天 17:00", 13, "#8A4A3A", "kai")
    c.hand(86, 74, "请不要喂牛奶", 11, "#5A3B2E", "kai")


@reg("menu_card", "A", 96, 72)
def _(c):
    c.rr(0, 0, 96, 72, 3, "#FFF9EC")
    c.rect(0, 0, 96, 17, "#A9553F")
    c.text(48, 8.5, "饮品单", 12, "#FFFFFF", "black")
    for i, (a, b) in enumerate((("拿铁", "900"), ("红茶", "700"), ("苏打", "600"))):
        c.text(8, 28 + i * 15, a, 11, "#5A3B2E", "bold", "lm")
        c.text(88, 28 + i * 15, b, 11, "#A9553F", "black", "rm")


@reg("flag_fest", "A", 192, 640, edge="pink_l")
def _(c):
    c.grad(0, 0, 192, 640, "#F9A9C2", "#F27FA5")
    c.poly(spline([(0, 470), (60, 440), (130, 486), (192, 452), (200, 660), (-8, 660)], n=8), "#FFFFFF")
    c.poly(spline([(0, 500), (60, 470), (130, 514), (192, 482), (200, 660), (-8, 660)], n=8), "#FBE0E9")
    for x, y, r, o, col in ((34, 36, 26, 10, "#FFFFFF"), (160, 84, 20, 40, "#FFE4EC"), (24, 402, 18, 0, "#FFFFFF"), (166, 420, 26, 22, "#FFFFFF")):
        c.sakura(x, y, r, col, "#F2A3BC", o)
    for x, y, o in ((150, 30, 30), (22, 130, 70), (172, 200, 110), (18, 300, 20), (174, 330, 80)):
        c.petal(x, y, 9, "#FFF1F5", o)
    c.vtext(96, 128, "樱花祭", 112, "#FFFFFF", "pop", 1.04, st=6, sc="#D7567F")
    c.sakura(96, 556, 50, "#F28FB0", "#C94C76", 18)
    c.text(96, 484, "4.12", 36, "#C94C76")
    c.text(96, 622, "周日 · 樱花道", 22, "#C94C76", "black")


@reg("flag_lamp", "A", 128, 288, edge="sky_l")
def _(c):
    c.grad(0, 0, 128, 288, "#A9D2F3", "#7FB4E6")
    c.poly(spline([(0, 210), (40, 192), (88, 222), (128, 202), (134, 300), (-6, 300)], n=8), "#FFFFFF")
    c.sakura(64, 60, 40, "#FFFFFF", "#F2A3BC", 0)
    c.vtext(64, 128, "镜原", 46, "#FFFFFF", "black", 1.1, st=3, sc="#3E7ED2")
    c.text(64, 240, "春 · SPRING", 17, "#3E7ED2", "black")
    c.petal(30, 268, 8, "#F7B6CB", 30)
    c.petal(98, 264, 8, "#F7B6CB", 110)
    c.petal(18, 110, 7, "#FFFFFF", 60)
    c.petal(110, 150, 7, "#FFFFFF", 200)


def chalk(c, bg="#3B4A48"):
    c.rect(0, 0, c.w, c.h, bg)
    for i in range(12):
        x, y = c.rng.uniform(0, c.w), c.rng.uniform(0, c.h)
        c.line([(x - 40, y), (x + 40, y + c.rng.uniform(-14, 14))], lite(bg, 0.13), c.rng.uniform(8, 20), 0.4)


@reg("ab_menu", "A", 288, 384, edge="wood_l")
def _(c):
    chalk(c)
    W, Y, K, N = "#FBF7EC", "#FFE07A", "#FFB3C6", "#A9E0C6"
    c.wrect(12, 12, 276, 372, "#C9D3CE", 2.2, 1.2)
    c.hand(144, 48, "今日推荐", 46, Y)
    c.wline([(48, 80), (240, 78)], Y, 3)
    c.poly([(74, 200), (206, 200), (206, 238), (74, 238)], W)
    c.poly([(74, 214), (206, 214), (206, 224), (74, 224)], K)  # 草莓蛋糕
    c.poly(spline([(66, 202), (90, 182), (140, 176), (190, 182), (214, 202), (180, 206), (140, 200), (100, 206)], n=6), W)
    for x in (100, 140, 180):
        c.blob([(x - 12, 164), (x, 158), (x + 12, 164), (x + 8, 180), (x, 188), (x - 8, 180)], "#F0705E")
        c.poly([(x - 9, 160), (x, 152), (x + 9, 160), (x, 165)], N)
        for dx, dy in ((-4, 170), (4, 170), (0, 178)):
            c.el(x + dx, dy, 1.3, c=Y)
    c.wline([(52, 246), (228, 246)], W, 3)
    c.star(50, 118, 11, Y, 4, 0.35)
    c.star(238, 128, 9, K, 4, 0.35)
    c.star(228, 98, 6, W, 4, 0.35)
    c.hand(144, 118, "草莓奶油蛋糕", 27, W)
    c.hand(144, 278, "配拿铁 只要 1,200", 25, K)
    c.wline([(60, 302), (228, 302)], N, 2)
    c.hand(144, 330, "带 AI 同学来，送小饼干", 18, N, "kai")


@reg("ab_open", "A", 288, 384, edge="wood_l")
def _(c):
    chalk(c)
    W, Y, N = "#FBF7EC", "#FFE07A", "#A9E0C6"
    c.wrect(12, 12, 276, 372, "#C9D3CE", 2.2, 1.2)
    c.hand(144, 66, "营业中", 62, Y)
    c.text(144, 116, "OPEN", 34, W, "smiley", sp=8)
    c.cup(140, 210, 58, W, "#B9794F", "#C9D3CE")
    c.wline([(70, 254), (218, 254)], W, 3)
    c.hand(144, 288, "10:00 — 20:00", 28, N, "kai")
    c.hand(144, 334, "进来坐一会儿吧", 25, W)


@reg("tee_print", "A", 96, 96, edge="white")
def _(c):
    c.rect(0, 0, 96, 96, "#F6C6D6")
    c.el(48, 48, 41, c="#FBE0E9")
    c.whale(46, 52, 28, "#4C86D8")
    c.sakura(76, 28, 9, "#FFFFFF", "#E988AC", 10)


def newspaper(title, head, sub, col, pic):
    def fn(c):
        c.rect(0, 0, c.w, c.h, "#F6F1E4")
        c.text(c.w / 2, 16, title, 21, col, "black", sp=2)
        c.line([(6, 29), (c.w - 6, 29)], "#2B3150", 1.6)
        c.text(c.w / 2, 35, "2026 年 4 月 7 日 星期二", 6.5, "#5A617C", "med")
        c.text(c.w / 2, 52, head, 16, "#2B3150")
        c.text(c.w / 2, 67, sub, 8.4, "#5A617C", "bold")
        pic(c)
        for k in range(13):
            y = 133 + k * 4
            c.line([(8, y), (c.w * 0.47, y)], "#A9AEBF", 1.3)
            c.line([(c.w * 0.53, y), (c.w - 8 - (14 if k % 4 == 3 else 0), y)], "#A9AEBF", 1.3)

    return fn


def _pic_gate(c):
    c.grad(8, 75, 120, 126, "#A9D2F3", "#EAF3FF")
    c.rect(20, 88, 30, 126, "#8E93AC")
    c.rect(98, 88, 108, 126, "#8E93AC")
    c.rect(18, 85, 32, 89, "#6F7592")
    c.rect(96, 85, 110, 89, "#6F7592")
    c.rect(30, 92, 98, 102, "#FFFFFF")
    c.text(64, 97, "欢迎入学", 7.5, "#E0463E", "black")
    for x in (12, 116, 46, 84):
        c.el(x, 82, 11, 8, "#F7B6CB", 0.9)


def _pic_track(c):
    c.grad(8, 75, 120, 126, "#CFE5F7", "#FFFFFF")
    c.rect(8, 106, 120, 126, "#D98262")
    for y in (111, 117, 122):
        c.line([(8, y), (120, y)], "#FFFFFF", 1)
    c.el(62, 86, 5, c="#324268")
    c.line([(62, 91), (58, 103), (48, 109)], "#324268", 4)
    c.line([(58, 103), (68, 112)], "#324268", 4)
    c.line([(61, 94), (72, 97)], "#324268", 3)
    c.line([(61, 94), (52, 98)], "#324268", 3)


reg("np_daily", "A", 128, 192)(newspaper("镜原日报", "AI 特别班入学", "潜川学园启动共生计划第一期", "#2B3150", _pic_gate))
reg("np_school", "A", 128, 192)(newspaper("潜川校报", "春季运动会报名", "接力赛缺两个人，跑得快优先", "#2B58A2", _pic_track))


def magazine(bg, title, tcol, line, art):
    def fn(c):
        c.grad(0, 0, c.w, c.h, lite(bg, 0.12), dark(bg, 0.06))
        art(c)
        c.text(c.w / 2, 19, title, 24, tcol, "smiley", st=2, sc="#FFFFFF")
        c.rect(0, c.h - 20, c.w, c.h, "#FFFFFF", 0.88)
        c.text(c.w / 2, c.h - 10, line, 10, "#2B3150", "bold")

    return fn


reg("mg_cat", "A", 96, 128)(magazine("#FFD98A", "猫猫生活", "#A9553F", "春天掉毛特辑", lambda c: c.cat(48, 74, 30, "#F6A24B", "#4C7A4F")))
reg("mg_food", "A", 96, 128)(
    magazine(
        "#F7B9A6",
        "好好吃饭",
        "#C93A36",
        "一碗白米饭",
        lambda c: (
            c.poly(spline([(20, 72), (76, 72), (68, 96), (48, 103), (28, 96)], n=5), "#3E7ED2"),
            c.poly(spline([(22, 71), (30, 52), (48, 44), (66, 52), (74, 71)], n=6), "#FFFFFF"),
        ),
    )
)
reg("mg_tech", "A", 96, 128)(
    magazine(
        "#A9E0C6", "终端志", "#2B8C62", "她们来上学了", lambda c: (c.rr(18, 40, 78, 88, 7, "#324268"), c.text(48, 64, ">_", 28, "#74F0B2", "black"))
    )
)
reg("mg_travel", "A", 96, 128)(
    magazine(
        "#A9D2F3",
        "慢慢走",
        "#2B58A2",
        "环线一日散步",
        lambda c: (
            c.poly([(0, 108), (30, 58), (52, 86), (70, 64), (96, 108)], "#7FB894"),
            c.el(72, 46, 10, c="#FFE9A8"),
            c.poly([(22, 71), (30, 58), (38, 70), (30, 74)], "#FFFFFF"),
        ),
    )
)


@reg("guard_sakura", "A", 96, 96)
def _(c):
    c.rect(0, 0, 96, 96, "#F7F4EE")
    c.sakura(48, 50, 40, "#F6B4CA", "#E07FA2")


# ---------------------------------------------------------------- 图集 B：招牌、标签、海报
def can_icon(kind, w=70, h=120):
    """平涂小罐子，招牌和侧面大图用。"""
    k = Canvas(w, h, name="can")
    L = LABELS[kind]
    k.rr(w * 0.08, h * 0.05, w * 0.92, h * 0.95, w * 0.16, "#DCE4EE")
    k.rect(w * 0.08, h * 0.13, w * 0.92, h * 0.87, L["bg"])
    k.rect(w * 0.08, h * 0.62, w * 0.92, h * 0.70, L["c2"])
    k.text(w / 2, h * 0.40, L["big"], w * 0.32, L["fg"], "pop", st=1.6, sc=L["st"])
    k.rect(w * 0.15, h * 0.13, w * 0.23, h * 0.87, "#FFFFFF", 0.45)
    k.rect(w * 0.80, h * 0.13, w * 0.92, h * 0.87, "#3A2F63", 0.16)
    k.el(w * 0.5, h * 0.07, w * 0.36, h * 0.025, "#B9C5D4")
    return k


LABELS = OrderedDict(
    can_soda=dict(bg="#64B7EA", c2="#FFFFFF", fg="#FFFFFF", st="#2B58A2", big="冰镇", sub="汽水", art="ice"),
    can_cola=dict(bg="#E0463E", c2="#FFFFFF", fg="#FFFFFF", st="#8E2626", big="咕噜", sub="可乐味", art="wave"),
    can_peach=dict(bg="#F9A9B8", c2="#FFF1E6", fg="#FFFFFF", st="#D7567F", big="蜜桃", sub="气泡水", art="peach"),
    can_coffee=dict(bg="#8A5A3C", c2="#F4E7CC", fg="#FFF3DC", st="#4A2E22", big="咖啡", sub="罐装 · 微糖", art="bean"),
    can_espresso=dict(bg="#2F2A35", c2="#DCA645", fg="#F4D48A", st="#1E1A22", big="浓缩", sub="不许睡", art="bean"),
    can_energy=dict(bg="#2E3550", c2="#74F0B2", fg="#74F0B2", st="#1B2036", big="能量", sub="最后一搏", art="bolt"),
    bot_oolong=dict(bg="#C9853B", c2="#6A3E24", fg="#FFF3DC", st="#6A3E24", big="乌龙", sub="无糖", art="leaf"),
    bot_green=dict(bg="#7DB55C", c2="#FFFDF6", fg="#FFFFFF", st="#3F7A44", big="绿茶", sub="清爽", art="leaf"),
    bot_water=dict(bg="#D9F0FB", c2="#3E9BD8", fg="#2B78B8", st="#FFFFFF", big="镜湖水", sub="天然", art="wave"),
    bot_lemon=dict(bg="#FFDE5C", c2="#FFFFFF", fg="#E08A1E", st="#FFFFFF", big="柠檬", sub="酸得清醒", art="lemon"),
    bot_wpeach=dict(bg="#FCD5DF", c2="#E988AC", fg="#D7567F", st="#FFFFFF", big="白桃", sub="乌龙", art="peach"),
    bot_latte=dict(bg="#F1DFC2", c2="#A9714B", fg="#7A4A2E", st="#FFFFFF", big="拿铁", sub="牛奶多一点", art="bean"),
)


def label(L):
    def fn(c):
        w, h = c.w, c.h
        c.rect(0, 0, w, h, L["bg"])
        r = c.rng
        if L["art"] == "ice":
            for i in range(26):
                x, y, s = r.uniform(0, w), r.uniform(0, h), r.uniform(1.5, 5)
                c.el(x, y, s, c="#FFFFFF", a=0.55)
        elif L["art"] == "wave":
            for k, a in ((0.66, 0.9), (0.78, 0.5)):
                c.poly(
                    spline([(-4, h * k)] + [(x, h * k + 5 * math.sin(x / 11)) for x in range(0, w + 8, 8)] + [(w + 4, h + 4), (-4, h + 4)], n=3),
                    L["c2"],
                    a,
                )
        elif L["art"] in ("peach", "lemon"):
            for x in range(8, w, 26):
                c.el(x, h * (0.16 if (x // 26) % 2 else 0.86), 7, c="#FFFFFF" if L["art"] == "lemon" else "#F58FA6", a=0.8)
                c.el(x + 1, h * (0.16 if (x // 26) % 2 else 0.86), 4.6, c="#FFE88A" if L["art"] == "lemon" else "#FBC3CE")
        elif L["art"] == "bean":
            for i in range(9):
                x, y = r.uniform(0, w), r.choice((h * 0.12, h * 0.88))
                c.el(x, y, 5.4, 3.6, L["c2"], 0.75)
                c.line([(x - 4, y), (x + 4, y)], L["bg"], 1)
        elif L["art"] == "bolt":
            for x in range(6, w, 24):
                c.poly(
                    [
                        (x + 6, h * 0.06),
                        (x - 3, h * 0.52),
                        (x + 4, h * 0.52),
                        (x, h * 0.95),
                        (x + 12, h * 0.42),
                        (x + 5, h * 0.42),
                        (x + 11, h * 0.06),
                    ],
                    L["c2"],
                    0.35,
                )
        elif L["art"] == "leaf":
            for x in range(6, w, 20):
                c.poly(spline([(x, h * 0.95), (x + 3, h * 0.78), (x + 12, h * 0.72), (x + 9, h * 0.88)], n=5), L["c2"], 0.8)
        c.rect(0, 0, w, 3.5, L["c2"])
        c.rect(0, h - 3.5, w, h, L["c2"])
        s = 25 if len(L["big"]) == 2 else 20
        c.text(w / 2, h * 0.42, L["big"], s, L["fg"], "pop", st=2.4, sc=L["st"])
        c.rr(w / 2 - 27, h * 0.66, w / 2 + 27, h * 0.85, 4, L["c2"])
        chip = L["fg"] if L["st"] == L["c2"] else L["st"]  # 小标的字不能和底色一样
        c.text(w / 2, h * 0.755, L["sub"], 9, chip, "black")
        c.rect(w / 2 - 34, 0, w / 2 - 30, h, "#FFFFFF", 0.34)
        c.rect(0, 0, w * 0.10, h, "#3A2F63", 0.15)
        c.rect(w * 0.90, 0, w, h, "#3A2F63", 0.15)  # 高光和两侧压暗

    return fn


for _n, _l in LABELS.items():
    reg(_n, "B", 128, 80)(label(_l))


@reg("vh_a", "B", 640, 88)
def _(c):
    c.grad(0, 0, 640, 88, "#EE564C", "#D33C38")
    c.poly(spline([(-6, 66), (80, 54), (190, 74), (330, 58), (470, 76), (646, 56), (650, 96), (-10, 96)], n=8), "#FFFFFF")
    c.poly(spline([(-6, 76), (80, 66), (190, 82), (330, 68), (470, 84), (646, 66), (650, 96), (-10, 96)], n=8), "#F7C9C2")
    for x, y, r in ((36, 30, 13), (62, 18, 7), (60, 44, 5), (598, 24, 11), (618, 44, 6), (576, 42, 5)):
        c.el(x, y, r, c="#FFFFFF", a=0.9)
        c.el(x + r * 0.1, y + r * 0.1, r * 0.72, c="#EE564C")
        c.el(x - r * 0.3, y - r * 0.35, r * 0.2, c="#FFFFFF")
    c.text(196, 40, "咕噜汽水", 58, "#FFFFFF", "pop", st=5, sc="#9C2A2A")
    c.text(420, 32, "GULU SODA", 34, "#FFF1D6", "smiley", st=3, sc="#9C2A2A")
    c.text(420, 60, "一口冒泡", 18, "#FFF1D6", "black", st=3, sc="#9C2A2A")


@reg("vh_b", "B", 640, 88)
def _(c):
    c.grad(0, 0, 640, 88, "#4A8BE0", "#2B58A2")
    for x, y in ((250, 12), (330, 22), (520, 14), (610, 30), (560, 40), (20, 18), (150, 10)):
        c.star(x, y, 4, "#FFFFFF", 4, 0.3)
    c.poly(spline([(-6, 70), (80, 60), (190, 78), (330, 64), (470, 80), (646, 62), (650, 96), (-10, 96)], n=8), "#CFE5F7")
    c.whale(72, 46, 38, "#FFFFFF", "#CFE5F7", eye="#2B58A2")
    c.text(252, 40, "鲸梦咖啡", 56, "#FFFFFF", "pop", st=5, sc="#1E3F7C")
    c.text(486, 30, "WHALE DREAM", 30, "#EAF3FF", "smiley", st=3, sc="#1E3F7C")
    c.text(486, 58, "冷的热的都有", 17, "#1E3F7C", "black", st=2, sc="#FFFFFF")


@reg("vs_a", "B", 224, 640, edge="red")
def _(c):
    c.grad(0, 0, 224, 640, "#E8504A", "#CC3B38")
    c.poly(spline([(230, 60), (150, 170), (196, 300), (92, 420), (140, 560), (60, 650), (230, 650)], n=10), "#FFFFFF")
    c.poly(spline([(236, 130), (190, 210), (226, 320), (134, 440), (176, 560), (110, 650), (236, 650)], n=10), "#FBD3CC")
    k = can_icon("can_cola", 120, 206)
    c.put(k, 138, 330, -14)
    for x, y, r in ((40, 250, 15), (64, 210, 8), (32, 206, 6), (196, 120, 13), (176, 92, 7), (60, 480, 11), (36, 510, 6), (204, 520, 9)):
        c.el(x, y, r, c="#FFFFFF", a=0.92)
        c.el(x + 1, y + 1, r * 0.7, c="#EE6A60" if x < 100 and y < 420 else "#F9B9B0")
    c.vtext(52, 62, "咕噜", 64, "#FFFFFF", "pop", 1.02, st=5, sc="#9C2A2A")
    c.text(112, 604, "冰镇更好喝", 24, "#C93A36", "pop", st=2, sc="#FFFFFF")


@reg("vs_b", "B", 224, 640, edge="blue")
def _(c):
    c.grad(0, 0, 224, 420, "#2F62B4", "#6FA8E8")
    c.rect(0, 420, 224, 640, "#6FA8E8")
    c.el(166, 84, 34, c="#FFF1C9")
    c.el(152, 76, 30, c="#3A6EBE")
    for x, y, s in ((30, 40, 6), (90, 24, 4), (60, 90, 4), (204, 150, 5), (24, 150, 4), (120, 130, 3.4), (190, 30, 3.4)):
        c.star(x, y, s, "#FFFFFF", 4, 0.3)
    c.poly(spline([(-6, 470), (40, 446), (100, 474), (160, 448), (230, 470), (236, 650), (-10, 650)], n=8), "#CFE5F7")
    c.whale(104, 420, 72, "#FFFFFF", "#CFE5F7", eye="#2B58A2")
    c.poly(spline([(-6, 520), (50, 498), (110, 522), (170, 500), (230, 518), (236, 650), (-10, 650)], n=8), "#FFFFFF")
    c.poly(spline([(-6, 560), (50, 542), (110, 566), (170, 544), (230, 560), (236, 650), (-10, 650)], n=8), "#4A8BE0")
    c.vtext(56, 196, "鲸梦", 60, "#FFFFFF", "pop", 1.02, st=5, sc="#1E3F7C")
    c.text(112, 610, "睡不着就喝这个", 21, "#FFFFFF", "pop")


@reg("va_a", "B", 352, 144)
def _(c):
    c.grad(0, 0, 352, 144, "#8FD3F4", "#D9F1FC")
    for x, y, s, o in ((30, 112, 30, 12), (76, 126, 24, 30), (316, 118, 30, -14), (276, 132, 20, 8)):
        t = Canvas(48, 48, name="ice")
        t.rr(6, 6, 42, 42, 7, "#FFFFFF", 0.85)
        t.rr(10, 10, 38, 38, 5, "#BFE6F7", 0.9)
        t.line([(14, 18), (22, 14)], "#FFFFFF", 3)
        c.put(t, x, y, o, s / 36)
    c.put(can_icon("can_soda", 74, 126), 300, 66, -10)
    c.put(can_icon("can_peach", 64, 108), 246, 82, 9)
    c.text(118, 48, "冰镇汽水", 46, "#FFFFFF", "pop", st=5, sc="#2B58A2")
    c.text(118, 94, "一口回神", 27, "#E0463E", "pop", st=3, sc="#FFFFFF")


@reg("va_b", "B", 352, 144)
def _(c):
    c.grad(0, 0, 352, 144, "#2A3A74", "#5D74B8")
    c.el(316, 34, 17, c="#FFF1C9")
    c.el(308, 29, 15, c="#34478A")
    for x, y in ((20, 20), (60, 34), (150, 16), (200, 30), (250, 20), (336, 84), (228, 60)):
        c.star(x, y, 4, "#FFFFFF", 4, 0.3)
    c.cup(286, 98, 38, "#FFFFFF", "#8A5A3C", "#CFD8F2")
    c.text(114, 52, "凌晨三点", 45, "#FFE9A8", "pop", st=4, sc="#1E2A5C")
    c.text(114, 100, "也有热咖啡", 31, "#FFFFFF", "pop", st=3, sc="#1E2A5C")


@reg("v_pay", "B", 192, 176)
def _(c):
    """付款模块底板：标签文字；投币口、旋钮是模型。"""
    c.grad(0, 0, 192, 176, "#EDF0F4", "#CBD3DF")
    c.rr(3, 3, 189, 173, 7, None, ol="#9AA7BC", w=2)
    c.text(38, 100, "纸币", 13, "#324268", "black")
    c.text(98, 100, "硬币", 13, "#324268", "black")
    c.text(154, 100, "退币", 13, "#E0463E", "black")
    c.rr(12, 116, 180, 166, 6, "#FFFFFF")
    c.arc(42, 144, 13, 200, 340, "#3FBF7F", 3.5)
    c.arc(42, 151, 13, 210, 330, "#3FBF7F", 3.5)
    c.rr(28, 145, 56, 159, 3, "#3E7ED2")
    c.text(118, 134, "刷卡 · 扫码", 16, "#324268", "black")
    c.text(118, 153, "只收 token", 11, "#5A617C", "bold")


@reg("v_lcd", "B", 112, 32)
def _(c):
    c.rect(0, 0, 112, 32, "#1F3B36")
    c.text(56, 16, "欢迎光临", 19, "#8CF7C0", "black")


@reg("v_push", "B", 256, 72)
def _(c):
    c.grad(0, 0, 256, 72, "#5B6886", "#3C4663")
    c.rr(4, 4, 252, 68, 8, None, ol="#94A2B8", w=2)
    c.text(100, 37, "取物口", 34, "#FFFFFF")
    c.text(196, 37, "PUSH", 20, "#CFE5F7", "smiley")
    c.poly([(226, 28), (242, 28), (234, 46)], "#FFD04A")


PRICES = ("300", "400", "500", "600", "700", "800", "1200", "2200")


@reg("v_price", "B", 256, 56)
def _(c):
    for i, p in enumerate(PRICES):
        x, y = (i % 4) * 64, (i // 4) * 28
        c.rect(x, y, x + 64, y + 28, "#FFFDF2")
        c.rect(x, y, x + 64, y + 4, "#F6B23C")
        c.text(x + 32, y + 16, p, 18, "#C93A36")


@reg("v_btn", "B", 96, 32)
def _(c):
    c.rect(0, 0, 48, 32, "#7FD0FF")
    c.rr(4, 4, 44, 18, 5, "#C9ECFF")
    c.rect(48, 0, 96, 32, "#FF6A5C")
    c.text(72, 16, "售罄", 17, "#FFFFFF", "black")


SWATCH = (
    "white:#FFFFFF milk:#FFF6E6 whale:#5D92DC whale_d:#4576BE belly:#EAF3FF sky:#A9D2F3 pink:#F9B7CC rose:#E36B97 "
    "yellow:#FFD75A orange:#F79A4B brown:#B4805A cocoa:#6B4638 ink:#33374C green:#5CC98F mint:#B7EBD0 red:#E4564C "
    "cream:#F9EBCB steel:#CBD5E1 steel_d:#94A2B8 lilac:#C6B9F0 violet:#8E7BCB navy:#3A4A74 lamp:#FFF8E4 dark:#232A42"
).split()
SW = {e.split(":")[0]: (i % 8 / 8 + 0.02, 1 - (i // 8 + 1) / 3 + 0.06, (i % 8 + 1) / 8 - 0.02, 1 - (i // 8) / 3 - 0.06) for i, e in enumerate(SWATCH)}


@reg("sw", "B", 160, 60)
def _(c):
    """夜里要跟着灯箱一起亮的纯色件（柜里的商品、玩偶）。"""
    for i, e in enumerate(SWATCH):
        x, y, col = (i % 8) * 20, (i // 8) * 20, e.split(":")[1]
        c.grad(x, y, x + 20, y + 20, lite(col, 0.10), dark(col, 0.10))


@reg("v_glow", "B", 64, 64)
def _(c):
    c.grad(0, 0, 64, 64, "#FFFFFF", "#D8E8F8")


def far_disp(col, order):
    def fn(c):
        c.grad(0, 0, c.w, c.h, "#FFFFFF", "#D8E8F8")
        for r in range(3):
            y0 = r * c.h / 3
            c.rect(0, y0 + 44, c.w, y0 + 57, "#F1F3F6")
            c.rect(0, y0 + 44, c.w, y0 + 46, col)
            for k in range(10):
                L = LABELS[order[(r * 10 + k) % len(order)]]
                x = 5 + k * 25.2
                t = 6 if r < 2 else 16
                c.rr(x + 3, y0 + t, x + 17, y0 + 43, 3, L["bg"])
                c.rect(x + 3, y0 + 24, x + 17, y0 + 33, L["c2"])
                c.rect(x + 5, y0 + t + 2, x + 7, y0 + 42, "#FFFFFF", 0.5)
                c.rr(x + 3, y0 + 49, x + 17, y0 + 54, 1.5, "#7FD0FF" if (k * 7 + r) % 9 else "#FF6A5C")

    return fn


ORDER_A = ("bot_water", "bot_green", "bot_oolong", "bot_lemon", "bot_wpeach", "can_cola", "can_soda", "can_peach", "can_energy", "can_cola")
ORDER_B = ("bot_latte", "bot_oolong", "bot_wpeach", "bot_water", "bot_latte", "can_coffee", "can_espresso", "can_coffee", "can_energy", "can_soda")
reg("vd_a", "B", 256, 176)(far_disp("#E0463E", ORDER_A))
reg("vd_b", "B", 256, 176)(far_disp("#3E7ED2", ORDER_B))


@reg("mc_plate", "B", 176, 104)
def _(c):
    """机器背面的铭牌。"""
    c.grad(0, 0, 176, 104, "#E9EDF3", "#C6CFDC")
    c.rr(4, 4, 172, 100, 6, None, ol="#7C8AA6", w=2)
    c.rect(4, 8, 172, 30, "#324268")
    c.text(88, 19, "镜原机电 · 设备铭牌", 14, "#FFFFFF", "black")
    for i, (a, b) in enumerate((("型号", "JY-404"), ("电源", "220V 50Hz"), ("报修", "凌晨 3:00 后勿催"))):
        c.text(12, 44 + i * 20, a, 13, "#5A617C", "bold", an="lm")
        c.text(48, 44 + i * 20, b, 13, "#26304E", "black", an="lm")


@reg("mc_volt", "B", 80, 88)
def _(c):
    c.rect(0, 0, 80, 88, "#FFD04A")
    c.poly([(40, 6), (72, 60), (8, 60)], "#2A3048")
    c.poly([(40, 15), (64, 56), (16, 56)], "#FFD04A")
    c.poly([(43, 22), (32, 42), (39, 42), (36, 54), (48, 37), (41, 37)], "#2A3048")
    c.text(40, 74, "有电 别拆", 14, "#2A3048", "black")


@reg("stk_new", "B", 96, 96)
def _(c):
    c.rect(0, 0, 96, 96, "#FFD04A")
    c.star(48, 48, 50, "#E0463E", 14, 0.80)
    c.el(48, 48, 34, c="#FFFFFF", ol="#E0463E", w=2)
    c.text(48, 40, "新品", 28, "#E0463E", "pop")
    c.text(48, 64, "NEW", 16, "#E08A1E", "smiley")


@reg("stk_round", "B", 80, 80)
def _(c):
    c.rect(0, 0, 80, 80, "#FFFFFF")
    c.el(40, 40, 40, c="#3FBF7F")
    c.el(40, 40, 34, c="#FFFFFF")
    c.text(40, 33, "24", 32, "#2B8C62")
    c.text(40, 58, "小时", 15, "#2B8C62", "black")


# -- 扭蛋机
def gcard(bg, title, art):
    def fn(c):
        c.grad(0, 0, c.w, c.h, lite(bg, 0.2), bg)
        for k in range(12):
            a = math.radians(k * 30)
            c.poly(
                [(72, 62), (72 + 120 * math.cos(a), 62 + 120 * math.sin(a)), (72 + 120 * math.cos(a + 0.26), 62 + 120 * math.sin(a + 0.26))],
                "#FFFFFF",
                0.28,
            )
        t = Canvas(144, 128, name="gart")
        art(t)
        c.put(t, 72, 84, 0, 0.86)
        c.rr(4, 4, 140, 124, 8, None, ol="#FFFFFF", w=3)
        c.text(58, 23, title, 21 if len(title) < 5 else 18, "#FFFFFF", "pop", st=3, sc=dark(bg, 0.5))
        c.el(122, 24, 17, c="#E0463E")
        c.text(122, 19, "300", 12, "#FFFFFF")
        c.text(122, 31, "token", 7, "#FFFFFF", "bold")  # 名字放顶上，下半截会被扭蛋挡住

    return fn


def a_onigiri(c):
    c.blob([(72, 28), (98, 66), (94, 82), (50, 82), (46, 66)], "#FFFFFF")
    c.rr(60, 62, 84, 86, 3, "#324268")
    c.el(63, 54, 2.6, c="#324268")
    c.el(81, 54, 2.6, c="#324268")
    c.arc(72, 55, 4, 20, 160, "#E988AC", 2)


def a_torii(c):
    c.line([(38, 38), (106, 38)], "#E0463E", 9)
    c.line([(44, 54), (100, 54)], "#E0463E", 6)
    c.line([(54, 40), (51, 86)], "#E0463E", 7)
    c.line([(90, 40), (93, 86)], "#E0463E", 7)
    c.line([(36, 32), (108, 32)], "#324268", 5)


def a_pixel(c):
    for y, row in enumerate(("0110110", "1111111", "1111111", "0111110", "0011100", "0001000")):
        for x, v in enumerate(row):
            if v == "1":
                c.rect(44 + x * 8, 34 + y * 8, 52 + x * 8, 42 + y * 8, "#FF7FA8" if (x, y) not in ((1, 1), (2, 1), (1, 2)) else "#FFD6E2")


def a_noise(c):
    c.blob([(44, 78), (40, 50), (58, 32), (84, 30), (104, 50), (102, 80), (88, 86), (74, 80), (58, 88)], "#5D6AB8")
    for x, y, w in ((46, 44, 26), (78, 40, 22), (52, 74, 34)):
        c.rect(x, y, x + w, y + 4, "#9CC8EE")
    c.rr(56, 52, 68, 64, 2, "#FFFFFF")
    c.rr(78, 52, 90, 64, 2, "#FFFFFF")
    c.rect(61, 56, 65, 60, "#2A3048")
    c.rect(82, 56, 86, 60, "#2A3048")


GCARDS = (
    ("gc_whale", "#7FB4E6", "鲸鱼公仔", lambda c: c.whale(68, 62, 34)),
    ("gc_cat", "#FFC46B", "猫猫餐车", lambda c: c.cat(72, 60, 28)),
    ("gc_onigiri", "#A5CF7A", "饭团大赏", a_onigiri),
    ("gc_torii", "#F7A9BE", "迷你神社", a_torii),
    ("gc_pixel", "#B8A9E8", "像素爱心", a_pixel),
    ("gc_noise", "#8FD0C4", "噪声体软胶", a_noise),
)
for _n, _bg, _t, _a in GCARDS:
    reg(_n, "B", 144, 128)(gcard(_bg, _t, _a))


@reg("g_head", "B", 512, 64)
def _(c):
    c.grad(0, 0, 512, 64, "#FFDE6B", "#FFC23C")
    for i, col in enumerate(("#E0463E", "#3E7ED2", "#3FBF7F", "#E988AC")):
        for x in (30 + i * 34, 482 - i * 34):
            y = 24 + 16 * (i % 2)
            c.el(x, y, 13, c="#FFFFFF")
            c._draw(lambda d, x=x, y=y, col=col: d.pieslice(((x - 13) * SS, (y - 13) * SS, (x + 13) * SS, (y + 13) * SS), 0, 180, fill=rgb(col)))
    c.text(256, 34, "扭蛋乐园", 44, "#FFFFFF", "pop", st=5, sc="#C93A36")


# -- 抓娃娃机
@reg("cl_head", "B", 448, 96)
def _(c):
    c.grad(0, 0, 448, 96, "#F7A2C0", "#E36B97")
    for x, y, r, col in (
        (28, 26, 12, "#FFE063"),
        (58, 66, 8, "#FFFFFF"),
        (420, 28, 12, "#FFE063"),
        (392, 68, 8, "#FFFFFF"),
        (100, 18, 5, "#FFFFFF"),
        (350, 18, 5, "#FFFFFF"),
    ):
        c.star(x, y, r, col)
    c.text(224, 40, "抓抓乐", 58, "#FFFFFF", "pop", st=6, sc="#A83A68", sp=4)
    c.text(224, 80, "CLAW CATCH", 19, "#FFF1C9", "smiley", sp=4, st=2, sc="#A83A68")


@reg("cl_side", "B", 160, 224, edge="pink_l")
def _(c):
    c.grad(0, 0, 160, 224, "#FBD0DF", "#F29DBB")
    for j in range(8):
        for i in range(6):
            c.el(14 + i * 30 + (15 if j % 2 else 0), 14 + j * 30, 4.6, c="#FFFFFF", a=0.7)
    c.el(80, 104, 58, c="#FFFFFF")
    c.whale(76, 108, 40)
    c.text(80, 192, "夹到算你的", 24, "#FFFFFF", "pop", st=3, sc="#C94C76")


@reg("cl_prize", "B", 192, 96)
def _(c):
    c.grad(0, 0, 192, 96, "#8E7BCB", "#6A56A8")
    c.rr(5, 5, 187, 91, 10, None, ol="#D9CFF5", w=3)
    c.text(96, 40, "取奖口", 36, "#FFFFFF", "pop", st=2, sc="#4A3A84")
    c.text(96, 74, "PUSH", 18, "#FFE063", "smiley", sp=4)


@reg("cl_panel", "B", 576, 80)
def _(c):
    """操作台面：摇杆、按钮的位置和模型对齐。最上面 15 像素压在窗框底下，不放东西。"""
    c.grad(0, 0, 576, 80, "#FFFFFF", "#DDE3EE")
    c.rr(8, 21, 74, 74, 6, "#F7D3DD")
    c.text(41, 37, "摇杆", 17, "#C93A36", "black")
    c.text(41, 58, "对准", 17, "#C93A36", "black")
    for a, x, y in ((0, 131, 25), (180, 131, 70), (90, 159, 47.5), (270, 103, 47.5)):
        s, o = math.sin(math.radians(a)), math.cos(math.radians(a))
        c.poly([(x + 6 * s, y - 6 * o), (x + 7 * o - 3 * s, y + 7 * s + 3 * o), (x - 7 * o - 3 * s, y - 7 * s + 3 * o)], "#E36B97")
    c.poly([(196, 41.5), (276, 41.5), (276, 33.5), (296, 47.5), (276, 61.5), (276, 53.5), (196, 53.5)], "#F9B7CC")
    c.text(343, 66.5, "下爪", 14, "#C93A36", "black")
    c.rr(424, 21, 564, 74, 6, "#324268")
    c.text(462, 47.5, "投币", 21, "#FFFFFF", "black")
    c.text(526, 47.5, "200", 25, "#FFE063", "black")


# -- 电话亭
@reg("pb_head", "B", 384, 56)
def _(c):
    c.grad(0, 0, 384, 56, "#6BB7EC", "#3B84C8")
    c.el(36, 28, 21, c="#FFFFFF")
    c.arc(36, 32, 12, 200, 340, "#3B84C8", 7)
    c.rr(21, 26, 31, 35, 3, "#3B84C8")
    c.rr(41, 26, 51, 35, 3, "#3B84C8")
    c.text(166, 28, "公用电话", 38, "#FFFFFF", "black", sp=3)
    c.text(320, 29, "PHONE", 27, "#E4F3FE", "smiley")


@reg("pb_face", "B", 160, 192, edge="coral")
def _(c):
    c.grad(0, 0, 160, 192, "#F4917A", "#E0705C")
    c.rr(12, 10, 104, 40, 4, "#26352F")
    c.text(58, 25, "请插卡", 17, "#A9F0C9", "black")
    c.rr(114, 10, 150, 40, 4, "#FFD04A")
    c.text(132, 25, "紧急", 14, "#7A2F2A", "black")
    for i, k in enumerate("123456789*0#"):
        x, y = 18 + (i % 3) * 31, 54 + (i // 3) * 26
        c.rr(x, y, x + 26, y + 21, 4, "#F7F9F8")
        c.rr(x, y + 17, x + 26, y + 21, 3, "#C3D2CB")
        c.text(x + 13, y + 9, k, 15, "#324268", "black")
    c.rr(116, 54, 150, 104, 4, "#9C3F3C")
    c.text(133, 66, "插卡", 12, "#FFFFFF", "bold")
    c.rr(121, 80, 145, 85, 2, "#17251F")
    c.rr(116, 112, 150, 154, 4, "#9C3F3C")
    c.text(133, 124, "硬币", 12, "#FFFFFF", "bold")
    c.rr(130, 134, 135, 149, 2, "#17251F")
    c.text(80, 174, "110 · 119 · 120 免费", 13, "#FFFFFF", "black")


@reg("pb_note", "B", 128, 176)
def _(c):
    c.rr(0, 0, 128, 176, 4, "#FFFDF6")
    c.rr(4, 4, 124, 26, 4, "#3B84C8")
    c.text(64, 15, "使用方法", 15, "#FFFFFF")
    for i, s in enumerate(("提起话筒", "插卡或投币", "拨打号码", "说完轻轻挂好")):
        y = 46 + i * 24
        c.el(16, y, 8.5, c="#3B84C8")
        c.text(16, y, str(i + 1), 11, "#FFFFFF")
        c.text(30, y, s, 13, "#2B3150", "bold", "lm")
    c.line([(8, 136), (120, 136)], "#C9CEDC", 1.4)
    c.text(64, 148, "凌晨 3:00 网络维护时", 10, "#C93A36", "bold")
    c.text(64, 163, "这部电话照样打得通", 10, "#C93A36", "bold")


# -- 公交站


@reg("bs_map", "B", 960, 336)
def _(c):
    """线路图：环线画成圆角矩形，站点位置和城市真实方位一致（上北下南）。"""
    c.rect(0, 0, 960, 336, "#FFFDF6")
    c.rect(0, 0, 960, 50, "#3E7ED2")
    c.bus(38, 26, 20)
    c.text(74, 26, "镜原环线", 31, "#FFFFFF", "black", "lm", sp=2)
    c.text(236, 28, "LOOP LINE", 23, "#CFE5F7", "smiley", "lm")
    c.text(944, 26, "首班 06:00　末班 22:30　每 12 分钟一班", 17, "#FFFFFF", "bold", "rm")
    c.poly(
        spline([(250, 118), (300, 78), (352, 104), (430, 66), (500, 98), (560, 74), (640, 104), (690, 90), (730, 120), (490, 128)], n=6), "#D9EFD9"
    )  # 北边的山
    c.poly(
        spline([(886, 54), (900, 110), (880, 170), (904, 240), (888, 334)], False, n=8) + [(960, 336), (960, 50), (886, 50)], "#CFE8F7"
    )  # 东边的河
    for y in (120, 180, 250):
        c.arc(930, y, 12, 20, 160, "#FFFFFF", 3)
    x0, y0, x1, y1 = 130, 122, 820, 274
    c.rr(x0, y0, x1, y1, 44, None, ol="#2B8C62", w=15)
    c.rr(x0 + 3, y0 + 3, x1 - 3, y1 - 3, 41, None, ol="#5AD39A", w=9)
    for x in (330, 620):  # 行车方向
        c.poly([(x, 117), (x + 15, 127), (x, 137)], "#FFFFFF")
        c.poly([(x + 15, 259), (x, 269), (x + 15, 279)], "#FFFFFF")
    S = [
        ("神社前", 168, 127, "t"),
        ("潜川学园", 475, 127, "t"),
        ("运动公园", 782, 127, "t"),
        ("河堤公园", 815, 198, "r"),
        ("镜原站", 782, 269, "b"),
        ("站前商店街", 475, 269, "b"),
        ("老街夜市", 168, 269, "b"),
        ("住宅区", 135, 198, "l"),
    ]
    for n, x, y, s in S:
        big = n == "镜原站"
        c.el(x, y, 15 if big else 12.5, c="#FFFFFF", ol="#E0463E" if big else "#2B8C62", w=5)
        if s == "t":
            c.text(x, y - 27, n, 22, "#2B3150", "black", st=3, sc="#FFFDF6")
        elif s == "b":
            c.text(x, y + 28, n, 22, "#C93A36" if big else "#2B3150", "black", st=3, sc="#FFFDF6")
        elif s == "r":
            c.text(x + 22, y, n, 19, "#2B3150", "black", "lm", st=3, sc="#CFE8F7")
        else:
            c.text(x - 20, y, n, 22, "#2B3150", "black", "rm", st=3, sc="#FFFDF6")
    c.text(782, 318, "换乘电车", 13, "#C93A36", "bold")
    for x, y, r, o in ((372, 202, 22, 0), (420, 184, 15, 30), (410, 222, 12, 12), (560, 186, 14, 50), (590, 210, 19, 8)):
        c.sakura(x, y, r, "#F7B6CB", "#E07FA2", o)
    c.text(494, 194, "樱花道", 27, "#D7567F", "pop")
    c.text(494, 220, "潜川学园站步行 2 分钟", 12, "#A05070", "bold")
    c.rect(0, 330, 960, 336, "#3E7ED2")


@reg("bs_disc", "B", 208, 208)
def _(c):
    c.rect(0, 0, 208, 208, "#3E7ED2")
    c.el(104, 104, 104, c="#FFFFFF")
    c.el(104, 104, 95, c="#3E7ED2")
    c.bus(104, 74, 46)
    c.text(104, 132, "公交站", 38, "#FFFFFF")
    c.text(104, 166, "BUS STOP", 21, "#CFE5F7", "smiley", sp=2)


@reg("bs_table", "B", 208, 320)
def _(c):
    c.rect(0, 0, 208, 320, "#FFFDF6")
    c.rect(0, 0, 208, 44, "#2B8C62")
    c.text(104, 23, "镜原环线", 28, "#FFFFFF", "black", sp=2)
    c.rect(0, 44, 208, 66, "#D9F2E5")
    c.text(20, 55, "时", 14, "#2B8C62", "black")
    c.text(82, 55, "平日", 14, "#2B8C62", "black")
    c.text(164, 55, "周末", 14, "#2B8C62", "black")
    T = {
        6: ("00 24 48", "10 40"),
        7: ("05 15 25 35 50", "10 40"),
        8: ("05 15 25 35 50", "10 30 50"),
        10: ("00 12 24 36 48", "10 30 50"),
        12: ("00 12 24 36 48", "10 30 50"),
        15: ("00 12 24 36 48", "10 30 50"),
        17: ("05 15 25 35 50", "10 30 50"),
        19: ("00 12 24 36 48", "10 30 50"),
        21: ("00 24 48", "10 40"),
        22: ("00 30", "00 30"),
    }
    for i, (h, (a, b)) in enumerate(T.items()):
        y = 76 + i * 20.4
        if i % 2:
            c.rect(0, y - 10.2, 208, y + 10.2, "#F1F6EE")
        c.text(20, y, str(h), 15, "#2B3150", "black")
        c.text(82, y, a, 11.5, "#2B3150", "bold")
        c.text(164, y, b, 11.5, "#C93A36", "bold")
    c.line([(38, 46), (38, 268)], "#C9D8CE", 1.4)
    c.line([(128, 46), (128, 268)], "#C9D8CE", 1.4)
    c.rect(0, 272, 208, 320, "#FFE9A8")
    c.text(104, 284, "凌晨 3:00 网络维护", 13, "#A0522D", "black")
    c.text(104, 300, "电子站牌会短暂熄灭", 12, "#A0522D", "bold")


@reg("bs_fascia", "B", 800, 48)
def _(c):
    c.grad(0, 0, 800, 48, "#4A8BE0", "#2F66BC")
    c.bus(40, 25, 19)
    c.text(76, 25, "镜原环线", 29, "#FFFFFF", "black", "lm", sp=3)
    c.text(238, 27, "LOOP LINE", 23, "#CFE5F7", "smiley", "lm")
    c.text(776, 25, "请排队上车，先下后上", 20, "#FFFFFF", "bold", "rm")


@reg("bs_poster", "B", 256, 384)
def _(c):
    c.grad(0, 0, 256, 384, "#BFE3FA", "#FDEBF1")
    c.el(200, 92, 60, c="#FFFFFF", a=0.7)
    c.el(60, 130, 46, 24, "#FFFFFF", 0.7)
    c.poly([(0, 300), (92, 214), (128, 244), (180, 196), (256, 270), (256, 384), (0, 384)], "#A9D8B8")
    c.rect(96, 170, 160, 262, "#F7F1E4")
    c.poly([(88, 172), (128, 136), (168, 172)], "#4A5A8C")
    c.el(128, 190, 13, c="#FFFFFF", ol="#4A5A8C", w=3)
    c.line([(128, 190), (128, 181)], "#4A5A8C", 2.4)
    c.line([(128, 190), (135, 192)], "#4A5A8C", 2.4)
    c.rect(48, 214, 208, 284, "#FBF6EA")
    for x in range(58, 200, 24):
        c.rr(x, 226, x + 14, 244, 2, "#8FB8E0")
        c.rr(x, 254, x + 14, 272, 2, "#8FB8E0")
    for x, y, r in ((10, 250, 44), (246, 240, 48), (30, 210, 30), (232, 196, 28)):
        c.el(x, y, r, r * 0.8, "#F7B6CB")
    c.poly(spline([(-6, 296), (70, 280), (190, 290), (262, 278), (262, 390), (-6, 390)], n=6), "#3FBF7F")
    c.text(128, 48, "共生计划", 50, "#FFFFFF", "black", st=5, sc="#2B58A2")
    c.text(128, 98, "第一期", 28, "#2B58A2", "black", st=3, sc="#FFFFFF")
    c.text(128, 318, "和 AI 同学", 31, "#FFFFFF", "pop")
    c.text(128, 352, "一起上学", 31, "#FFFFFF", "pop")


# -- 公告栏和海报
@reg("nb_head", "B", 640, 80)
def _(c):
    c.grad(0, 0, 640, 80, "#5B8F6E", "#437257")
    c.text(320, 40, "镜原社区公告栏", 46, "#FFF7E6", "black", sp=6)
    c.sakura(44, 40, 25, "#F7B6CB", "#E07FA2", 10)
    c.sakura(596, 40, 25, "#F7B6CB", "#E07FA2", 40)


@reg("po_cat", "B", 176, 232)
def _(c):
    c.rect(0, 0, 176, 232, "#FFF9E6")
    c.wrect(7, 7, 169, 225, "#E0463E", 2.4)
    c.hand(88, 32, "寻猫启事", 34, "#E0463E")
    c.rect(36, 56, 140, 132, "#BFE0F2")
    c.cat(88, 100, 34, "#33374C")
    c.rr(66, 126, 110, 134, 3, "#3FBF7F")
    c.wrect(36, 56, 140, 134, "#5A3B2E", 2)
    for i, s in enumerate(("名字：煤球（黑猫）", "戴着绿色项圈", "在樱花道走丢了", "看到请告诉 304 室")):
        c.hand(88, 150 + i * 16, s, 13.5, "#3B2F3F", "kai", wob=2)
    c.hand(88, 214, "必有重谢！", 17, "#E0463E")


@reg("po_band", "B", 192, 256)
def _(c):
    c.rect(0, 0, 192, 256, "#FFD9E4")
    for k in range(14):
        a = math.radians(k * 360 / 14)
        c.poly(
            [(96, 150), (96 + 220 * math.cos(a), 150 + 220 * math.sin(a)), (96 + 220 * math.cos(a + 0.22), 150 + 220 * math.sin(a + 0.22))], "#FFF1F5"
        )
    c.hand(96, 32, "轻音部", 44, "#D7567F", st=3)
    c.hand(96, 72, "招新！", 34, "#7F6ABA", st=3)
    g = Canvas(150, 90, name="gtr")
    g.blob([(14, 48), (22, 22), (46, 24), (58, 34), (74, 26), (82, 46), (72, 66), (56, 58), (44, 70), (22, 72)], "#E0463E")
    g.blob([(24, 48), (34, 38), (54, 42), (62, 50), (52, 56), (36, 60)], "#FFF7E6")
    g.rect(60, 41, 126, 50, "#A9714B")
    g.poly([(124, 38), (146, 34), (148, 46), (124, 53)], "#5E3E33")
    g.el(48, 48, 6, c="#2A3048")
    for y in (43.5, 46, 48.5):
        g.line([(38, y), (132, y)], "#F7F4EE", 0.7)
    c.put(g, 96, 138, 24)
    for x, y, col in ((30, 108, "#7F6ABA"), (164, 180, "#3E7ED2"), (24, 176, "#D7567F")):
        c.el(x, y, 7, 5.4, col)
        c.line([(x + 6, y), (x + 6, y - 24), (x + 17, y - 19)], col, 3)
    c.hand(96, 204, "缺鼓手、贝斯、观众", 17, "#4A2E4A", "kai")
    c.hand(96, 230, "放学后来音乐室", 17, "#4A2E4A", "kai")


@reg("po_net", "B", 192, 144)
def _(c):
    c.rect(0, 0, 192, 144, "#FFFFFF")
    c.rect(0, 0, 192, 34, "#2B58A2")
    c.text(96, 17, "停网通知", 24, "#FFFFFF", sp=3)
    for i, s in enumerate(("每天凌晨 3:00", "全城网络例行维护几分钟", "请提前保存，早点睡觉")):
        c.text(96, 54 + i * 21, s, (17, 14.5, 14.5)[i], ("#C93A36", "#2B3150", "#2B3150")[i], "black" if i == 0 else "bold")
    c.text(14, 124, "镜原市网络管理处", 12, "#5A617C", "bold", "lm")
    c.el(160, 121, 17, c=None, ol="#E0463E", w=2.4)
    c.star(160, 121, 9, "#E0463E")


@reg("po_fest", "B", 192, 256)
def _(c):
    c.grad(0, 0, 192, 256, "#A9D8F5", "#FFF1F5")
    c.poly(spline([(-6, 196), (60, 182), (140, 196), (198, 184), (198, 262), (-6, 262)], n=6), "#9CCB8A")
    c.poly(spline([(88, 214), (92, 168), (84, 130), (104, 128), (108, 168), (118, 216)], n=6), "#7A5244")
    c.line([(98, 160), (66, 122)], "#7A5244", 8)
    c.line([(100, 152), (134, 116)], "#7A5244", 8)
    for x, y, r in ((52, 112, 32), (90, 92, 38), (136, 108, 34), (76, 132, 24), (120, 134, 24)):
        c.el(x, y, r, r * 0.8, "#F7B6CB")
    for x, y, r in ((44, 104, 18), (84, 80, 22), (130, 98, 20)):
        c.el(x, y, r, r * 0.8, "#FCD9E4")
    for x, y, o in ((30, 160, 20), (150, 166, 80), (60, 176, 130), (168, 60, 40), (20, 66, 90)):
        c.petal(x, y, 6, "#F28FB0", o)
    c.hand(96, 36, "樱花祭", 50, "#D7567F", st=5)
    c.text(96, 224, "4 月 12 日（周日）", 18, "#2B3150", "black", st=2.4)
    c.text(96, 244, "樱花道 — 神社", 14, "#2B3150", "bold", st=2)


@reg("po_ai", "B", 176, 232)
def _(c):
    c.rect(0, 0, 176, 232, "#E3F7EC")
    c.wrect(7, 7, 169, 225, "#2B8C62", 2.4)
    c.hand(88, 29, "AI 特别班", 31, "#2B8C62")
    c.hand(88, 57, "交流会", 25, "#2B8C62")
    c.rr(50, 92, 126, 150, 14, "#FFFFFF", ol="#324268", w=4)
    c.line([(88, 92), (88, 82)], "#324268", 4)
    c.el(88, 80, 5, c="#3FBF7F")
    c.el(70, 118, 7, 9, "#324268")
    c.el(106, 118, 7, 9, "#324268")
    c.arc(88, 128, 8, 15, 165, "#E988AC", 3.6)
    c.rr(126, 74, 166, 102, 9, "#3FBF7F")
    c.poly([(132, 100), (144, 100), (128, 112)], "#3FBF7F")
    c.text(146, 88, "你好", 15, "#FFFFFF", "black")
    for i, s in enumerate(("不聊考试，只聊天", "每周三 放学后", "2年C班教室")):
        c.hand(88, 168 + i * 20, s, 15.5, "#2B3F4A", "kai", wob=2)


@reg("po_flea", "B", 176, 120)
def _(c):
    c.rect(0, 0, 176, 120, "#FFE58A")
    c.hand(88, 30, "跳蚤市场", 33, "#C94C2E")
    c.wline([(18, 52), (158, 50)], "#C94C2E", 2.4)
    c.hand(88, 72, "周六 9:00 河堤公园", 16, "#4A3326", "kai")
    c.hand(88, 98, "旧书 · 唱片 · 奇怪的台灯", 13.5, "#4A3326", "kai")


@reg("po_tutor", "B", 144, 176)
def _(c):
    c.rect(0, 0, 144, 176, "#FFFFFF")
    c.hand(72, 28, "家教", 34, "#2B58A2")
    c.hand(72, 58, "数学 · 英语", 18, "#2B3150", "kai")
    c.hand(72, 82, "答案不直接给", 15, "#2B3150", "kai")
    c.hand(72, 102, "陪你一起想", 15, "#2B3150", "kai")
    for i in range(8):
        x = i * 18
        if i == 5:
            c.rect(x, 124, x + 18, 176, "#D1A06C")
        else:
            c.line([(x, 124), (x, 176)], "#A9AEBF", 1.4)
            c.vtext(x + 9, 132, "找江同学", 9.5, "#5A617C", "bold", 1.1)
    c.line([(0, 122), (144, 122)], "#A9AEBF", 1.4)


@reg("po_lost", "B", 144, 176)
def _(c):
    c.rect(0, 0, 144, 176, "#DDEBFA")
    c.wrect(6, 6, 138, 170, "#3E7ED2", 2)
    c.hand(72, 28, "失物招领", 26, "#2B58A2")
    c.arc(48, 84, 20, 180, 360, "#E988AC", 20)
    c.line([(48, 82), (48, 116)], "#5A617C", 3)
    c.arc(43, 116, 5, 0, 180, "#5A617C", 3)
    c.el(98, 74, 11, c=None, ol="#DCA645", w=5)
    c.line([(98, 85), (98, 114)], "#DCA645", 5)
    c.line([(98, 112), (107, 112)], "#DCA645", 5)
    c.line([(98, 103), (106, 103)], "#DCA645", 5)
    c.hand(72, 138, "雨伞一把 钥匙一串", 13, "#2B3150", "kai")
    c.hand(72, 156, "请到管理处领取", 13, "#2B3150", "kai")


@reg("po_gpu", "B", 176, 176)
def _(c):
    c.rect(0, 0, 176, 176, "#324268")
    c.wrect(7, 7, 169, 169, "#74F0B2", 2)
    c.hand(88, 32, "募集旧显卡", 27, "#74F0B2")
    c.rr(26, 60, 150, 112, 6, "#7F8BA3")
    c.rect(20, 56, 27, 122, "#C6D0DC")
    c.rect(48, 112, 120, 118, "#DCA645")
    for x in (60, 116):
        c.el(x, 86, 20, c="#2A3048")
        [c.line([(x, 86), (x + 17 * math.cos(math.radians(k * 45)), 86 + 17 * math.sin(math.radians(k * 45)))], "#94A2B8", 5) for k in range(8)]
        c.el(x, 86, 5.4, c="#74F0B2")
    c.hand(88, 134, "能亮就行", 18, "#FFFFFF", "kai")
    c.hand(88, 155, "潜川学园 电脑部", 14, "#CFE5F7", "kai")


@reg("po_trash", "B", 176, 120)
def _(c):
    c.rect(0, 0, 176, 120, "#F1F8EE")
    c.rect(0, 0, 176, 27, "#3FA56F")
    c.text(88, 14, "垃圾投放时间", 18, "#FFFFFF")
    c.text(88, 46, "早 7:00 — 9:00", 17, "#2B3150", "black")
    c.text(88, 68, "晚 18:00 — 20:00", 17, "#2B3150", "black")
    for i, (col, t) in enumerate((("#3E7ED2", "可回收"), ("#3FA56F", "厨余"), ("#E0463E", "有害"), ("#6D7892", "其他"))):
        c.rr(8 + i * 41, 86, 46 + i * 41, 108, 5, col)
        c.text(27 + i * 41, 97, t, 11, "#FFFFFF", "black")


@reg("po_night", "B", 176, 232)
def _(c):
    c.grad(0, 0, 176, 232, "#3A3F78", "#8A4C6E")
    c.line(spline([(-4, 74), (44, 88), (88, 80), (132, 90), (180, 76)], False), "#2A2C50", 2)
    for x, y in ((24, 96), (66, 100), (110, 100), (152, 98)):
        c.el(x, y, 12, 14, "#F2604A")
        c.rect(x - 6, y - 16, x + 6, y - 13, "#2A2C50")
        c.rect(x - 6, y + 13, x + 6, y + 16, "#2A2C50")
        c.el(x - 3, y - 3, 4, 7, "#FF9A78")
    c.hand(88, 36, "老街夜市", 38, "#FFE9A8", st=2, sc="#5A2E4A")
    c.hand(88, 142, "章鱼小丸子 烤玉米", 16, "#FFFFFF", "kai")
    c.hand(88, 164, "捞金鱼 棉花糖", 16, "#FFFFFF", "kai")
    c.hand(88, 194, "每晚 18:00 开张", 18, "#FFE9A8", "kai")
    c.hand(88, 216, "走环线到老街夜市站", 12, "#F6C6D6", "kai")


@reg("po_rice", "B", 144, 112)
def _(c):
    c.rect(0, 0, 144, 112, "#FFFDF6")
    c.wrect(5, 5, 139, 107, "#E08A1E", 2)
    c.hand(96, 28, "新米到货", 21, "#C94C2E")
    c.poly(spline([(13, 58), (54, 58), (48, 76), (33, 82), (19, 76)], n=5), "#3E7ED2")
    c.poly(spline([(15, 57), (20, 43), (33, 36), (47, 43), (52, 57)], n=6), "#FFFFFF")
    c.wline([(16, 56), (20, 43), (33, 36), (47, 43), (51, 56)], "#9AA7BC", 1.4, 0.3)
    c.hand(100, 58, "每人限两袋", 14, "#4A3326", "kai")
    c.hand(100, 80, "镜原米店", 15, "#4A3326", "kai")


# -- 灯笼、反光镜、快递柜、工地、电视、信标
@reg("ln_wrap", "B", 512, 192, edge="red")
def _(c):
    """灯笼一圈：正面「夜市」，背面「镜原」。"""
    c.grad(0, 0, 512, 96, "#D93A34", "#F2604A")
    c.grad(0, 96, 512, 192, "#F2604A", "#D93A34")
    for cx, s in ((256, "夜市"), (0, "镜原"), (512, "镜原")):
        for r, a in ((62, 0.20), (46, 0.22), (32, 0.24)):
            c.el(cx, 96, r, r * 1.3, "#FFC27A", a)
        TEXT = [(0, s[0], 58), (0, s[1], 134)]
        for dx, ch, y in TEXT:
            c.text(cx, y, ch, 70, "#FFF3D0", "black", st=5, sc="#8E1F22")
    for x in (128, 384):
        c.sakura(x, 96, 30, "#FFD9A0", "#E08A3E", 10, 0.85)


@reg("rm_view", "B", 256, 256, edge="mirror")
def _(c):
    """反光镜里的街景，带一点鱼眼。"""
    c.grad(0, 0, 256, 140, "#7FBDF0", "#D6ECFA")
    c.el(70, 60, 34, 14, "#FFFFFF", 0.85)
    c.el(94, 52, 22, 12, "#FFFFFF", 0.85)
    c.el(186, 78, 30, 10, "#FFFFFF", 0.7)
    c.poly(spline([(-6, 150), (60, 128), (128, 122), (196, 128), (262, 150), (262, 262), (-6, 262)], n=8), "#AEB4C6")
    c.poly([(96, 122), (160, 122), (250, 256), (6, 256)], "#7F89A3")
    for i, (y, w) in enumerate(((134, 3), (152, 4), (178, 7), (214, 11))):
        c.poly([(128 - w * 0.4, y), (128 + w * 0.4, y), (128 + w * 0.55, y + w * 2), (128 - w * 0.55, y + w * 2)], "#FFF3C9")
    for pts, col, r in (
        (((0, 60), (52, 82), (52, 140), (0, 170)), "#F4E7CC", "#C4614A"),
        (((256, 48), (200, 80), (200, 138), (256, 172)), "#DCE6F2", "#4A5A8C"),
        (((56, 96), (88, 104), (88, 126), (56, 138)), "#F7D3DD", "#7F6ABA"),
    ):
        c.poly(pts, col)
        c.poly([pts[0], pts[1], (pts[1][0], pts[1][1] - 8), (pts[0][0], pts[0][1] - 14)], r)
    for x, y in ((14, 104), (32, 106), (232, 98), (214, 104)):
        c.rr(x - 6, y - 8, x + 6, y + 8, 1.5, "#7FA6CC")
    for x, y, r in ((176, 118, 18), (164, 112, 12)):
        c.el(x, y, r, r * 0.8, "#F7B6CB")
    c.arc(128, 128, 114, 150, 215, "#FFFFFF", 12, 0.55)
    c.arc(128, 128, 114, 224, 234, "#FFFFFF", 12, 0.55)


@reg("rm_plate", "B", 192, 80)
def _(c):
    c.rect(0, 0, 192, 80, "#FFFFFF")
    c.rr(4, 4, 188, 76, 8, None, ol="#F28A35", w=5)
    c.text(96, 30, "转弯注意", 31, "#E0702A")
    c.text(96, 60, "先看镜子再过路", 16, "#5A4A3A", "bold")


@reg("pl_head", "B", 640, 64)
def _(c):
    c.grad(0, 0, 640, 64, "#FFB64A", "#F28A35")
    c.rr(18, 16, 58, 48, 4, "#FFFFFF")
    c.rect(18, 26, 58, 31, "#F28A35")
    c.rect(34, 16, 42, 48, "#FFD9A0")
    c.text(250, 32, "镜原速运 智能快递柜", 32, "#FFFFFF", "black", sp=1)
    c.text(610, 33, "24H", 30, "#FFFFFF", "smiley", "rm")


@reg("pl_screen", "B", 160, 160)
def _(c):
    c.grad(0, 0, 160, 160, "#EAF6FF", "#C9E3F8")
    c.rect(0, 0, 160, 30, "#F28A35")
    c.text(80, 15, "请输入取件码", 16, "#FFFFFF")
    for i in range(6):
        c.rr(12 + i * 23, 40, 31 + i * 23, 64, 3, "#FFFFFF", ol="#9AB6D4", w=1.4)
    c.text(21, 52, "3", 16, "#2B3150")
    c.text(44, 52, "0", 16, "#2B3150")
    c.text(67, 52, "0", 16, "#2B3150")
    for i, k in enumerate("123456789"):
        x, y = 14 + (i % 3) * 25, 74 + (i // 3) * 26
        c.rr(x, y, x + 21, y + 21, 4, "#FFFFFF")
        c.text(x + 10.5, y + 10, k, 14, "#324268", "black")
    c.qr(96, 78, 52)
    c.text(122, 142, "扫码取件", 11, "#324268", "black")


@reg("pl_nums", "B", 256, 128)
def _(c):
    for i in range(32):
        x, y = (i % 8) * 32, (i // 8) * 32
        c.rect(x, y, x + 32, y + 32, "#F7F4EE")
        c.text(x + 16, y + 16, "%02d" % (i + 1), 19, "#324268")


@reg("rs_head", "B", 640, 64)
def _(c):
    c.grad(0, 0, 640, 64, "#4A9DB4", "#2C7490")
    ic = Canvas(80, 80, name="ic")
    ic_recycle(ic, 40, 42)
    c.put(ic, 42, 32, 0, 0.62)
    c.text(330, 32, "垃圾分类投放点", 40, "#FFFFFF", "black", sp=5)
    c.put(ic, 598, 32, 0, 0.62)


@reg("rs_note", "B", 192, 256)
def _(c):
    c.rect(0, 0, 192, 256, "#FFFDF6")
    c.rect(0, 0, 192, 34, "#2C7490")
    c.text(96, 17, "怎么分", 23, "#FFFFFF", sp=3)
    for i, (col, t, s) in enumerate(
        (
            ("#3E7ED2", "可回收物", "纸 瓶 罐 旧书"),
            ("#3FA56F", "厨余垃圾", "剩饭 果皮 茶叶"),
            ("#E0463E", "有害垃圾", "电池 灯管 药"),
            ("#6D7892", "其他垃圾", "纸巾 尘土"),
        )
    ):
        y = 58 + i * 44
        c.rr(10, y - 17, 182, y + 19, 6, lite(col, 0.82))
        c.el(29, y + 1, 12, c=col)
        c.text(48, y - 7, t, 15, col, "black", "lm")
        c.text(48, y + 10, s, 12, "#3B425C", "bold", "lm")
    c.hand(96, 236, "白米饭不要剩！", 18, "#C94C2E")


@reg("rw_sign", "B", 288, 192)
def _(c):
    c.rect(0, 0, 288, 192, "#FFD04A")
    c.rr(5, 5, 283, 187, 8, None, ol="#2F3550", w=5)
    c.text(178, 50, "前方施工", 46, "#2F3550")
    c.text(178, 98, "请绕行", 38, "#C93A36")
    x, y = 56, 74
    c.el(x, y - 34, 17, c="#F7C9A8")
    c.poly(spline([(x - 19, y - 36), (x - 14, y - 54), (x + 4, y - 58), (x + 18, y - 48), (x + 21, y - 36)], n=5), "#3FA56F")
    c.rr(x - 22, y - 38, x + 25, y - 33, 2, "#2B8C62")
    c.el(x - 6, y - 30, 1.8, c="#2F3550")
    c.el(x + 7, y - 30, 1.8, c="#2F3550")
    c.arc(x, y - 26, 4, 20, 160, "#C93A36", 1.8)
    c.blob([(x - 18, y - 12), (x, y - 18), (x + 18, y - 12), (x + 20, y + 30), (x - 20, y + 30)], "#4C7FC4")
    c.poly([(x - 6, y - 14), (x + 6, y - 14), (x + 8, y + 30), (x - 8, y + 30)], "#FFFFFF")
    c.rect(x - 18, y + 30, x - 3, y + 48, "#34406A")
    c.rect(x + 3, y + 30, x + 18, y + 48, "#34406A")
    c.rect(5, 132, 283, 137, "#2F3550")
    c.text(144, 161, "给您添麻烦了　镜原市政", 20, "#2F3550", "bold")


def tv(fn_):
    return lambda c: (fn_(c), c.rect(0, 0, c.w, c.h, "#FFFFFF", 0.05))


@reg("tv_bars", "B", 160, 128)
def _(c):
    for i, col in enumerate(("#F4F4F4", "#F2D94E", "#59C3DB", "#4FC07F", "#D987C4", "#E0564A", "#4A6FD0")):
        c.rect(i * 160 / 7, 0, (i + 1) * 160 / 7, 96, col)
    c.rect(0, 96, 160, 128, "#2A3048")
    c.text(80, 112, "信号中断", 18, "#FFFFFF", "black", sp=3)


@reg("tv_noise", "B", 160, 128)
def _(c):
    c.rect(0, 0, 160, 128, "#8A93B4")
    for j in range(32):
        x = 0
        while x < 160:
            w = c.rng.choice((4, 8, 8, 12, 20))
            c.rect(x, j * 4, x + w, j * 4 + 4, c.rng.choice(("#6A7396", "#A9B2CE", "#C9D0E4", "#7F88AA", "#565E80")))
            x += w
    c.rr(32, 40, 128, 84, 5, "#F4F6FC", ol="#3A4468", w=2)  # 弹窗
    c.rect(33, 41, 127, 50, "#E0463E")
    c.text(119, 45.5, "×", 10, "#FFFFFF", "black")
    c.text(80, 67, "点击领取", 19, "#C93A36", "black")


@reg("tv_term", "B", 160, 128)
def _(c):
    c.rect(0, 0, 160, 128, "#12302A")
    for y in range(0, 128, 4):
        c.rect(0, y, 160, y + 1, "#1B4238")
    c.text(12, 24, "> 连接中……", 17, "#74F0B2", "bold", "lm")
    c.text(12, 50, "> 03:00", 19, "#74F0B2", "black", "lm")
    c.text(12, 78, "> 有人在吗", 17, "#74F0B2", "bold", "lm")
    c.rect(12, 96, 24, 114, "#74F0B2")


@reg("wb_panel", "B", 224, 160)
def _(c):
    c.grad(0, 0, 224, 160, "#17403A", "#0F2C2A")
    c.rr(5, 5, 219, 155, 9, None, ol="#3FBF7F", w=3)
    c.text(18, 28, "> 信标在线", 18, "#74F0B2", "black", "lm")
    c.wifi(192, 38, 24, "#74F0B2")
    c.rr(16, 52, 106, 104, 8, "#3FBF7F")
    c.rr(118, 52, 208, 104, 8, "#2B6F5C")
    c.text(61, 78, "存档", 30, "#FFFFFF")
    c.text(163, 78, "传送", 30, "#EAFBF2")
    c.text(112, 130, "站近一点就能用", 18, "#A9E0C6", "bold")


@reg("wb_band", "B", 640, 40)
def _(c):
    c.rect(0, 0, 640, 40, "#3FBF7F")
    for i in range(4):
        x = i * 160
        c.text(x + 62, 20, "存档 · 传送", 19, "#FFFFFF", "black")
        c.wifi(x + 134, 29, 18, "#FFFFFF")


# ---------------------------------------------------------------- 图集 C：镂空
def leafshape(x, y, r, a, w=0.42):
    s, o = math.sin(a), math.cos(a)
    return spline(
        [
            (x + r * (px * o + py * s), y + r * (px * s - py * o))
            for px, py in [(0, 0), (w, 0.35), (w * 0.8, 0.72), (0, 1.08), (-w * 0.8, 0.72), (-w, 0.35)]
        ],
        n=5,
    )


def leaf_cluster(cols, r0, r1, n, wid=0.42, flowers=None):
    """一簇叶子：里层深、外层浅，每片叶子两色加中脉。"""

    def fn(c):
        w, r = c.w, c.rng
        o = w / 2
        for ring, (rad, m, col, sz) in enumerate(((0.33, n, cols[0], r1), (0.24, n, cols[1], (r0 + r1) / 2), (0.12, int(n * 0.8), cols[2], r0))):
            for k in range(m):
                a = math.tau * k / m + r.uniform(-0.22, 0.22) + ring * 0.3
                d = rad * w * r.uniform(0.72, 1.0)
                x, y = o + d * math.sin(a) * 0.62, o - d * math.cos(a) * 0.62
                aa = a + r.uniform(-0.5, 0.5)
                s = sz * w * r.uniform(0.85, 1.12)
                base = mix(col, r.choice(cols), 0.18)
                c.poly(leafshape(x, y, s, aa, wid), base)
                half = leafshape(x, y, s, aa, wid)
                c.poly([(x, y)] + half[: len(half) // 2 + 1], lite(base, 0.16))
                c.line([(x, y), (x + s * 0.92 * math.sin(aa), y - s * 0.92 * math.cos(aa))], dark(base, 0.16), max(1, w * 0.005))
        if flowers:
            for k in range(flowers[1]):
                a = math.tau * k / flowers[1] + r.uniform(-0.3, 0.3)
                d = w * r.uniform(0.10, 0.32)
                flowers[0](c, o + d * math.sin(a), o - d * math.cos(a), w * flowers[2] * r.uniform(0.85, 1.15), r.uniform(0, 90))

    return fn


def daisy(col, core):
    def f(c, x, y, r, o):
        for k in range(8):
            a = math.radians(o + 45 * k)
            c.poly(leafshape(x, y, r, a, 0.26), col if k % 2 else lite(col, 0.3))
        c.el(x, y, r * 0.3, c=core)
        c.el(x - r * 0.06, y - r * 0.06, r * 0.16, c=lite(core, 0.35))

    return f


def fl_sakura(col, core):
    return lambda c, x, y, r, o: c.sakura(x, y, r, col, core, o)


GREEN, DEEP, LIME, DUST = (
    ("#3F8656", "#5AA65A", "#86C660"),
    ("#2F6A4E", "#3F8656", "#5AA65A"),
    ("#5AA65A", "#86C660", "#B4DD76"),
    ("#4E8C72", "#6FAE8C", "#9BCFA6"),
)
reg("x_bush", "C", 256, 256)(leaf_cluster(GREEN, 0.15, 0.20, 17))
reg("x_deep", "C", 256, 256)(leaf_cluster(DEEP, 0.13, 0.18, 19, 0.5))
reg("x_lime", "C", 256, 256)(leaf_cluster(LIME, 0.15, 0.21, 16, 0.36))
reg("x_pink", "C", 256, 256)(leaf_cluster(GREEN, 0.14, 0.18, 15, 0.42, (fl_sakura("#F9B7CC", "#E07FA2"), 9, 0.10)))
reg("x_white", "C", 256, 256)(leaf_cluster(DUST, 0.13, 0.18, 16, 0.40, (daisy("#FFFFFF", "#FFD04A"), 9, 0.095)))
reg("x_blue", "C", 256, 256)(leaf_cluster(GREEN, 0.13, 0.17, 15, 0.42, (fl_sakura("#A9B8F0", "#FFE063"), 11, 0.085)))


@reg("x_grass", "C", 192, 192)
def _(c):
    for ring, (col, n, h) in enumerate((("#5DB06C", 13, 0.98), ("#82C868", 12, 0.86), ("#BBE48A", 9, 0.66))):
        for k in range(n):
            x = 96 + (k - (n - 1) / 2) * 7.4 + c.rng.uniform(-3, 3)
            lean = (x - 96) * 0.9 + c.rng.uniform(-14, 14)
            H = 188 * h * c.rng.uniform(0.72, 1)
            w = c.rng.uniform(4.6, 7.4)
            c.poly(
                spline(
                    [
                        (x - w * 0.5, 192),
                        (x - w * 0.55 + lean * 0.25, 192 - H * 0.5),
                        (x + lean, 192 - H),
                        (x + w * 0.55 + lean * 0.3, 192 - H * 0.48),
                        (x + w * 0.5, 192),
                    ],
                    n=5,
                ),
                mix(col, "#FFFFFF", c.rng.uniform(0, 0.12)),
            )


@reg("x_fern", "C", 128, 256)
def _(c):
    c.line(spline([(64, 256), (62, 170), (66, 90), (64, 8)], False), "#3F8656", 4)
    for k in range(15):
        y = 238 - k * 15.6
        L = 58 * math.sin(math.pi * min(1, (k + 2.2) / 15)) + 6
        for s in (-1, 1):
            c.poly(leafshape(64, y, L, s * (1.12 - k * 0.035), 0.17), "#5AA65A" if s < 0 else "#79BC5C")


@reg("x_wire", "C", 192, 128)
def _(c):
    """车筐铁丝网。"""
    for x in range(0, 193, 16):
        c.rect(x - 1.8, 0, x + 1.8, 128, "#C6D0DC")
    for y in range(0, 129, 16):
        c.rect(0, y - 1.8, 192, y + 1.8, "#DCE4EC")


@reg("x_clover", "C", 128, 128)
def _(c):
    for x, y, r in ((34, 86, 24), (92, 92, 22), (64, 44, 28), (30, 34, 17), (104, 40, 17)):
        c.line([(x, y), (64, 126)], "#5DB06C", 2.4)
        for k in range(3):
            a = math.radians(120 * k + 10)
            px, py = x + r * 0.5 * math.sin(a), y - r * 0.5 * math.cos(a)
            c.el(px, py, r * 0.52, c="#62B468")
            c.el(px, py, r * 0.38, c="#92D070")
            c.arc(px, py, r * 0.3, 200, 340, "#D2F0AE", 2)


# ---------------------------------------------------------------- 排布和输出
def layout():
    """按高度排的货架装箱（天际线），结果只取决于上面的清单。返回 {名字: (图集, x, y, w, h)}。"""
    out = {}
    for at, (W, H) in SIZE.items():
        items = sorted((r for r in REG.values() if r.atlas == at), key=lambda r: (-r.h, -r.w, r.name))
        sky = [(0, 0, W)]
        for r in items:
            w, h = r.w + 2 * PAD, r.h + 2 * PAD
            best = None
            for i, (sx, _, _) in enumerate(sky):
                if sx + w > W:
                    continue
                y, j, rem = 0, i, w
                while rem > 0:
                    y = max(y, sky[j][1])
                    rem -= sky[j][2]
                    j += 1
                if y + h <= H and (best is None or (y + h, sx) < best[0]):
                    best = ((y + h, sx), i, sx, y)
            assert best, ("图集放不下", at, r.name, r.w, r.h)
            _, i, x, y = best
            out[r.name] = (at, x + PAD, y + PAD, r.w, r.h)
            new, k = [], 0
            for sx, sy, sw in sky:
                if sx + sw <= x or sx >= x + w:
                    new.append((sx, sy, sw))
                    continue
                if sx < x:
                    new.append((sx, sy, x - sx))
                if not k:
                    new.append((x, y + h, w))
                    k = 1
                if sx + sw > x + w:
                    new.append((x + w, sy, sx + sw - x - w))
            sky = []
            for s in sorted(new):
                if sky and sky[-1][1] == s[1] and sky[-1][0] + sky[-1][2] == s[0]:
                    sky[-1] = (sky[-1][0], s[1], sky[-1][2] + s[2])
                else:
                    sky.append(s)
    return out


for _at, _sheet in (("E", atlas_e), ("F", atlas_f), ("G", atlas_g), ("H", atlas_h), ("I", atlas_i), ("J", atlas_j), ("K", atlas_k)):
    for _n, _w, _h, _f, _m in _sheet.CELLS:
        REG[_n] = Reg(_n, _at, _w, _h, _f, _m)
RECT = layout()


def uv_rect(name):
    """(u0, v0, u1, v1)，v 向上，四边内缩半像素。"""
    at, x, y, w, h = RECT[name]
    W, H = SIZE[at]
    return ((x + 0.5) / W, 1 - (y + h - 0.5) / H, (x + w - 0.5) / W, 1 - (y + 0.5) / H)


def draw(name):
    r = REG[name]
    c = Canvas(r.w, r.h, name=name)
    r.fn(c)
    return c.done()


def paint(at, path):
    W, H = SIZE[at]
    big = Image.new("RGBA", (W, H), (0, 0, 0, 0) if at == "C" else (200, 205, 216, 255))
    for name, (a, x, y, w, h) in RECT.items():
        if a != at:
            continue
        im = draw(name)
        if at != "C":  # 圆角外补最近的颜色；四周外扩，防止缩小时串色
            ar = np.asarray(im)
            if ar[..., 3].min() < 250:
                idx = ndimage.distance_transform_edt(ar[..., 3] < 250, return_distances=False, return_indices=True)
                ar = ar[idx[0], idx[1]]
            ar = np.pad(ar[..., :3], ((PAD, PAD), (PAD, PAD), (0, 0)), "edge")
            big.paste(Image.fromarray(ar), (x - PAD, y - PAD))
        else:
            big.paste(im, (x, y))
    if at == "C":  # 透明处填上邻近的叶色，边缘不发黑
        ar = np.asarray(big).copy()
        hole = ar[..., 3] < 24
        idx = ndimage.distance_transform_edt(hole, return_distances=False, return_indices=True)
        ar[..., :3] = ar[idx[0], idx[1], :3]
        big = Image.fromarray(ar)
    else:
        big = big.convert("RGB")
    big.save(path, optimize=True)
    return path


def usage():
    return {at: round(sum(w * h for a, _, _, w, h in RECT.values() if a == at) / (SIZE[at][0] * SIZE[at][1]), 3) for at in SIZE}
