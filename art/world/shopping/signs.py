"""商店街的所有招牌、灯箱、布帘、立牌、海报、涂鸦。每一块一个函数，字体、版式、边框各不相同。
@sign(图集, 名字, 宽, 高) 里的图集：sign / sign2 = 夜里发光的灯箱和大屏文字；paint = 不发光的木牌、布和纸。"""
import math
from draw import C, mix, spline

ALL = {}  # 名字: (图集, 宽, 高, 底色, 函数)
SMALL = dict(gate_back=.8, guide_map=.875, menu_tako=.84, menu_chick=.84, arcade_portal=.86, px_cn=.84,  # 看得远或字大的，存小一号
             **dict.fromkeys(('gate_main', 'px_main', 'conbini_main', 'home_main', 'ktv_main', 'phone_main', 'gyu_main', 'drug_main', 'book_main', 'cram_main', 'bout_main'), .92),
             **dict.fromkeys(('bb_soda', 'bb_sea', 'bb_school', 'bb_beauty'), .86),
             **dict.fromkeys(('v_wash', 'v_udon', 'v_chick', 'v_music', 'v_manga', 'v_record', 'v_board', 'v_study', 'v_izakaya', 'v_dental', 'v_yoga', 'v_opt', 'v_barber'), .84))
TEXTS = {}  # 名字: 牌子上写的字，写进 README 方便核对


def sign(atlas, key, w, h, bg='#FFFFFF', text=''):
    def deco(fn):
        assert key not in ALL, key
        ALL[key] = (atlas, w, h, bg, fn)
        TEXTS[key] = text
        return fn
    return deco


# ———————————————————————————— 小图标 ————————————————————————————
def petal5(c, x, y, r, col, core='#F2A9BE', rot=-90, a=1.):
    """樱花：五瓣，每瓣尖上有缺口。"""
    for i in range(5):
        t = math.radians(rot + 72 * i)
        pts = [(0, 0), (.42, -.40), (.86, -.30), (1.0, -.12), (.90, 0), (1.0, .12), (.86, .30), (.42, .40)]
        c.poly([(x + r * (px * math.cos(t) - py * math.sin(t)), y + r * (px * math.sin(t) + py * math.cos(t))) for px, py in pts], col, a, smooth=True)
    c.ell(x, y, r * .17, core, a=a)
    for i in range(5):
        t = math.radians(rot + 36 + 72 * i)
        c.ell(x + r * .32 * math.cos(t), y + r * .32 * math.sin(t), r * .05, core, a=a)


def stack(c, x, y, s, col, hi):
    """缓存便利店的标志：三层圆盘加一张笑脸。"""
    for i in range(3):
        yy = y + s * (.58 - .56 * i)
        c.ell(x, yy + s * .2, s, col, ry=s * .30)
        c.rect(x - s, yy - s * .14, x + s, yy + s * .2, col)
        c.ell(x, yy - s * .14, s, hi, ry=s * .30)
        c.ell(x, yy - s * .14, s * .82, mix(hi, col, .25), ry=s * .22)
    c.ell(x - s * .34, y + s * .10, s * .09, '#FFFFFF')
    c.ell(x + s * .34, y + s * .10, s * .09, '#FFFFFF')
    c.arc(x, y + s * .10, s * .26, 20, 160, '#FFFFFF', s * .09)


def book(c, x, y, s, page, edge, torn=True):
    c.poly([(x - s, y - s * .55), (x - s * .1, y - s * .38), (x, y - s * .3), (x, y + s * .62), (x - s, y + s * .42)], edge)
    c.poly([(x + s, y - s * .55), (x + s * .1, y - s * .38), (x, y - s * .3), (x, y + s * .62), (x + s, y + s * .42)], edge)
    c.poly([(x - s * .92, y - s * .45), (x - s * .06, y - s * .24), (x - s * .06, y + s * .5), (x - s * .92, y + s * .3)], page)
    right = [(x + s * .06, y - s * .24), (x + s * .92, y - s * .45), (x + s * .92, y + s * .3), (x + s * .06, y + s * .5)]
    if torn:
        right = right[:1] + [(x + s * .5, y - s * .35), (x + s * .56, y - s * .12), (x + s * .7, y - s * .16), (x + s * .74, y + s * .04), (x + s * .92, y + s * .02)] + right[2:]
    c.poly(right, page)
    for i in range(3):
        c.line([(x - s * .78, y - s * (.2 - .2 * i)), (x - s * .2, y - s * (.07 - .2 * i))], edge, s * .06)
    c.line([(x + s * .2, y + s * .2), (x + s * .62, y + s * .1)], edge, s * .06)


def bars(c, x, y, s, cols, n=5):
    for i in range(n):
        h = s * (.35 + .33 * i)
        x0 = x + i * s * .42
        c.rect(x0, y - h, x0 + s * .3, y, cols[i % len(cols)], r=s * .07)


def pan(c, x, y, s, col, hi):
    c.line([(x + s * .6, y - s * .6), (x + s * 1.75, y - s * 1.35)], col, s * .28)
    c.ell(x, y, s, col)
    c.ell(x, y, s * .78, hi)
    c.arc(x, y, s * .55, 190, 260, '#FFFFFF', s * .1, a=.8)


def pot(c, x, y, s, col, hi):
    c.rect(x - s * 1.25, y - s * .25, x + s * 1.25, y, col, r=s * .1)
    c.rect(x - s, y - s * .4, x + s, y + s * .75, col, r=s * .28)
    c.rect(x - s * 1.08, y - s * .56, x + s * 1.08, y - s * .36, hi, r=s * .09)
    c.ell(x, y - s * .7, s * .16, hi)
    c.rect(x - s * .8, y - s * .2, x - s * .62, y + s * .5, '#FFFFFF', r=s * .08, a=.55)


def ladle(c, x, y, s, col):
    c.line([(x, y + s * .3), (x + s * .1, y - s * 1.2)], col, s * .16)
    c.ell(x - s * .12, y + s * .55, s * .42, col, ry=s * .34)


def moon(c, x, y, s, col, bg):
    c.ell(x, y, s, col)
    c.ell(x + s * .42, y - s * .22, s * .82, bg)


def hanger(c, x, y, s, col, w=3):
    c.arc(x, y - s * .55, s * .2, 180, 420, col, w)
    c.line([(x, y - s * .32), (x, y - s * .2)], col, w)
    c.line([(x, y - s * .2), (x - s, y + s * .35), (x + s, y + s * .35), (x, y - s * .2)], col, w)


INVADER = ['00100000100', '00010001000', '00111111100', '01101110110', '11111111111', '10111111101', '10100000101', '00011011000']
HEART = ['0110110', '1111111', '1111111', '0111110', '0011100', '0001000']
GHOST = ['00111100', '01111110', '11011011', '11011011', '11111111', '11111111', '11111111', '10100101']


def bitmap(c, rows, x, y, cell, col, gap=.1):
    for j, row in enumerate(rows):
        for i, b in enumerate(row):
            if b == '1':
                c.rect(x + (i + gap / 2) * cell, y + (j + gap / 2) * cell, x + (i + 1 - gap / 2) * cell, y + (j + 1 - gap / 2) * cell, col)


def glasses(c, x, y, s, col, lens='#EAFBFF', w=None):
    w = w or s * .16
    for d in (-1, 1):
        c.ell(x + d * s * .62, y, s * .5, lens)
        c.ell(x + d * s * .62, y, s * .5, col, w=w)
        c.arc(x + d * s * .62, y, s * .3, 200, 250, '#FFFFFF', w * .7)
    c.arc(x, y - s * .02, s * .16, 200, 340, col, w)


def whale(c, x, y, s, col, belly='#EAF6FF', flip=1, spout=None):
    """胖乎乎的鲸，头朝 flip 方向。"""
    def p(pts):
        return [(x + flip * s * a, y + s * b) for a, b in pts]
    c.poly(p([(1.0, .02), (.92, -.34), (.5, -.56), (-.05, -.5), (-.5, -.2), (-.86, -.12), (-1.1, -.42), (-1.38, -.62), (-1.24, -.24), (-1.3, .12), (-1.02, .06), (-.6, .3), (0, .48), (.6, .44)]), col, smooth=True)
    c.poly(p([(1.0, .06), (.7, .16), (.2, .2), (-.36, .24), (-.1, .42), (.3, .47), (.7, .4), (.95, .2)]), belly, smooth=True)
    for i in range(3):
        c.line(p([(.75 - .3 * i, .2 + .02 * i), (.7 - .3 * i, .4)]), mix(belly, col, .35), s * .035)
    c.poly(p([(.1, .18), (-.12, .62), (.2, .56), (.36, .2)]), mix(col, '#1C2C60', .25), smooth=True)
    c.ell(x + flip * s * .68, y - s * .04, s * .065, '#18233F')
    c.ell(x + flip * s * .70, y - s * .065, s * .022, '#FFFFFF')
    c.ell(x + flip * s * .54, y + s * .1, s * .08, '#F7A8B8', ry=s * .05, a=.8)
    if spout:
        for d in (-1, 1):
            c.line([(x + flip * s * .42, y - s * .6), (x + flip * s * .42 + d * s * .1, y - s * .92), (x + flip * s * .42 + d * s * .34, y - s * .86)], spout, s * .09, smooth=True)


def bowl(c, x, y, s, col, food, steam=None):
    c.ell(x, y - s * .08, s, mix(col, '#FFFFFF', .5), ry=s * .28)
    c.ell(x, y - s * .14, s * .86, food, ry=s * .3)
    for i in range(6):
        t = i * 1.05
        c.ell(x + s * .5 * math.cos(t), y - s * .2 + s * .1 * math.sin(t), s * .2, mix(food, '#5A2A1A', .18 + .08 * (i % 3)), ry=s * .1)
    c.poly([(x - s, y - s * .06), (x + s, y - s * .06), (x + s * .84, y + s * .42), (x + s * .4, y + s * .72), (x - s * .4, y + s * .72), (x - s * .84, y + s * .42)], col)
    c.rect(x - s * .4, y + s * .68, x + s * .4, y + s * .84, mix(col, '#000000', .2), r=s * .05)
    c.rect(x - s * .92, y + s * .1, x + s * .92, y + s * .18, '#FFFFFF', a=.8)
    if steam:
        for i in (-1, 0, 1):
            c.line([(x + i * s * .4, y - s * .5), (x + i * s * .4 + s * .1, y - s * .7), (x + i * s * .4 - s * .08, y - s * .92), (x + i * s * .4 + s * .06, y - s * 1.1)], steam, s * .1, smooth=True)


def cup(c, x, y, s, body, tea, lid='#FFFFFF', straw='#F28CB0'):
    c.line([(x + s * .1, y - s * .5), (x + s * .34, y - s * 1.35)], straw, s * .16)
    c.poly([(x - s * .6, y - s * .6), (x + s * .6, y - s * .6), (x + s * .44, y + s), (x - s * .44, y + s)], body)
    c.poly([(x - s * .54, y - s * .2), (x + s * .54, y - s * .2), (x + s * .43, y + s * .92), (x - s * .43, y + s * .92)], tea)
    for i in range(7):
        c.ell(x - s * .3 + (i % 4) * s * .2, y + s * (.78 - .19 * (i // 4)), s * .09, '#4A2B22')
    c.rect(x - s * .7, y - s * .74, x + s * .7, y - s * .52, lid, r=s * .1)
    c.rect(x - s * .4, y - s * .1, x - s * .26, y + s * .5, '#FFFFFF', r=s * .07, a=.6)


def soda(c, x, y, s, col):
    """冰饮纸杯：盖、吸管、冰块。"""
    c.line([(x + s * .1, y - s * .8), (x + s * .42, y - s * 1.5)], '#FFFFFF', s * .2).line([(x + s * .1, y - s * .8), (x + s * .42, y - s * 1.5)], '#E2322F', s * .1)
    c.poly([(x - s * .68, y - s * .72), (x + s * .68, y - s * .72), (x + s * .5, y + s * .95), (x - s * .5, y + s * .95)], col)
    for u, v in ((-.3, -.42), (.12, -.5), (.34, -.2)):
        c.rect(x + s * (u - .13), y + s * (v - .13), x + s * (u + .13), y + s * (v + .13), '#FFFFFF', r=s * .05, a=.55)
    c.rect(x - s * .6, y + s * .1, x + s * .6, y + s * .5, '#E2322F').rect(x - s * .8, y - s * .92, x + s * .8, y - s * .7, '#FFFFFF', r=s * .08)


def scissors(c, x, y, s, col, w=4):
    c.ell(x - s * .5, y + s * .55, s * .26, col, w=w)
    c.ell(x + s * .5, y + s * .55, s * .26, col, w=w)
    c.poly([(x - s * .38, y + s * .32), (x + s * .42, y - s), (x + s * .5, y - s * .72), (x - s * .2, y + s * .42)], col)
    c.poly([(x + s * .38, y + s * .32), (x - s * .42, y - s), (x - s * .5, y - s * .72), (x + s * .2, y + s * .42)], col)


def vinyl(c, x, y, r, label, body='#1D1B24'):
    c.ell(x, y, r, body)
    for f in (.88, .76, .64, .52):
        c.ell(x, y, r * f, mix(body, '#FFFFFF', .22), w=max(.6, r * .018))
    c.arc(x, y, r * .7, 205, 245, '#FFFFFF', r * .26, a=.28)
    c.arc(x, y, r * .7, 25, 65, '#FFFFFF', r * .26, a=.2)
    c.ell(x, y, r * .36, label)
    c.ell(x, y, r * .05, '#FFFFFF')


def tooth(c, x, y, s, col, line):
    c.poly([(x - s * .7, y - s * .5), (x - s * .3, y - s * .8), (x, y - s * .66), (x + s * .3, y - s * .8), (x + s * .7, y - s * .5), (x + s * .62, y + s * .1), (x + s * .42, y + s * .85), (x + s * .2, y + s * .7), (x, y + s * .25), (x - s * .2, y + s * .7), (x - s * .42, y + s * .85), (x - s * .62, y + s * .1)], line, smooth=True)
    c.poly([(x - s * .6, y - s * .45), (x - s * .28, y - s * .68), (x, y - s * .55), (x + s * .28, y - s * .68), (x + s * .6, y - s * .45), (x + s * .52, y + s * .1), (x + s * .36, y + s * .7), (x + s * .22, y + s * .55), (x, y + s * .12), (x - s * .22, y + s * .55), (x - s * .36, y + s * .7), (x - s * .52, y + s * .1)], col, smooth=True)


def drumstick(c, x, y, s, meat, bone='#FFF7E6'):
    c.line([(x + s * .3, y + s * .3), (x + s * .85, y + s * .85)], bone, s * .24)
    c.ell(x + s * .82, y + s * .98, s * .17, bone)
    c.ell(x + s * .98, y + s * .82, s * .17, bone)
    c.poly([(x + s * .5, y + s * .5), (x - s * .3, y + s * .6), (x - s * .85, y + s * .05), (x - s * .7, y - s * .65), (x, y - s * .8), (x + s * .58, y - s * .3)], meat, smooth=True)
    c.arc(x - s * .15, y - s * .1, s * .5, 190, 250, '#FFFFFF', s * .1, a=.6)
    for px, py in ((-.2, .2), (.1, -.3), (-.45, -.1), (.2, .15)):
        c.ell(x + s * px, y + s * py, s * .07, mix(meat, '#7A3A12', .5))


def octopus(c, x, y, s, col):
    for i in range(5):
        c.line([(x + s * (-.6 + .3 * i), y + s * .3), (x + s * (-.8 + .4 * i), y + s * .75), (x + s * (-.95 + .47 * i), y + s * .62)], col, s * .22, smooth=True)
    c.ell(x, y - s * .15, s * .75, col, ry=s * .68)
    c.rect(x - s * .8, y - s * .52, x + s * .8, y - s * .34, '#FFFFFF')
    c.ell(x, y - s * .43, s * .1, '#E33B3B')
    for d in (-1, 1):
        c.ell(x + d * s * .28, y - s * .08, s * .1, '#3A1D1D')
        c.ell(x + d * s * .46, y + s * .1, s * .09, '#FFB9B0')
    c.ell(x, y + s * .12, s * .13, '#FFE0D0')
    c.ell(x, y + s * .12, s * .06, '#3A1D1D')


def guitar(c, x, y, s, body, neck):
    c.line([(x + s * .2, y - s * .2), (x + s * 1.1, y - s * 1.0)], neck, s * .16)
    c.poly([(x + s * 1.0, y - s * 1.08), (x + s * 1.3, y - s * 1.26), (x + s * 1.34, y - s * 1.0), (x + s * 1.14, y - s * .86)], neck)
    c.ell(x - s * .34, y + s * .34, s * .52, body)
    c.ell(x + s * .12, y - s * .06, s * .36, body)
    c.ell(x - s * .06, y + s * .1, s * .15, '#3A241C')
    c.line([(x - s * .5, y + s * .5), (x + s * 1.1, y - s * 1.0)], '#FFF3D8', s * .035)


def plane(c, x, y, s, col, col2):
    c.poly([(x - s, y + s * .1), (x + s, y - s * .75), (x + s * .35, y + s * .8), (x - s * .05, y + s * .3)], col)
    c.poly([(x - s * .05, y + s * .3), (x + s, y - s * .75), (x - s * .2, y + s * .16)], col2)
    c.poly([(x - s * .05, y + s * .3), (x - s * .02, y + s * .82), (x + s * .16, y + s * .5)], col2)


def paw(c, x, y, s, col):
    c.poly([(x, y - s * .1), (x + s * .5, y + s * .35), (x + s * .35, y + s * .75), (x, y + s * .62), (x - s * .35, y + s * .75), (x - s * .5, y + s * .35)], col, smooth=True)
    for dx, dy in ((-.68, -.05), (-.27, -.5), (.27, -.5), (.68, -.05)):
        c.ell(x + s * dx, y + s * dy, s * .2, col, ry=s * .27)


def bolt(c, x, y, s, col):
    c.poly([(x + s * .25, y - s), (x - s * .6, y + s * .15), (x - s * .05, y + s * .15), (x - s * .25, y + s), (x + s * .6, y - s * .2), (x + s * .05, y - s * .2)], col)


def camera(c, x, y, s, col, lens='#9CD8F5'):
    c.rect(x - s * .35, y - s * .8, x + s * .35, y - s * .4, col, r=s * .1)
    c.rect(x - s, y - s * .58, x + s, y + s * .68, col, r=s * .18)
    c.ell(x, y + s * .06, s * .5, '#FFFFFF')
    c.ell(x, y + s * .06, s * .4, '#2B3046')
    c.ell(x, y + s * .06, s * .27, lens)
    c.ell(x - s * .1, y - s * .06, s * .08, '#FFFFFF')
    c.ell(x + s * .72, y - s * .34, s * .1, '#FFE06B')


def clock(c, x, y, r, rim, face='#FFFDF3', hand='#33343F'):
    c.ell(x, y, r, rim)
    c.ell(x, y, r * .84, face)
    for i in range(12):
        t = math.radians(30 * i)
        c.line([(x + r * .7 * math.cos(t), y + r * .7 * math.sin(t)), (x + r * .78 * math.cos(t), y + r * .78 * math.sin(t))], hand, r * (.09 if i % 3 == 0 else .05))
    c.line([(x, y), (x - r * .34, y - r * .34)], hand, r * .1)
    c.line([(x, y), (x + r * .1, y - r * .62)], hand, r * .07)
    c.ell(x, y, r * .08, '#E2524A')


def mic(c, x, y, s, head, body):
    c.line([(x + s * .1, y + s * .1), (x + s * .85, y + s * .95)], body, s * .34)
    c.ell(x - s * .2, y - s * .25, s * .55, head)
    for i in range(-2, 3):
        c.line([(x - s * .2 + i * s * .2 - s * .1, y - s * .25 - s * .3), (x - s * .2 + i * s * .2 + s * .1, y - s * .25 + s * .3)], mix(head, '#000000', .25), s * .04)
    c.line([(x - s * .02, y + s * .3), (x + s * .36, y - s * .02)], '#FFFFFF', s * .12)


def crepe(c, x, y, s):
    c.poly([(x - s * .62, y - s * .3), (x + s * .62, y - s * .3), (x + s * .08, y + s), (x - s * .08, y + s)], '#F6D68F')
    c.poly([(x - s * .62, y - s * .3), (x, y - s * .1), (x + s * .08, y + s), (x - s * .08, y + s)], '#EFC26E')
    for dx, dy, r, col in ((-.36, -.42, .3, '#FFFFFF'), (.02, -.56, .34, '#FFFFFF'), (.38, -.42, .3, '#FFF3F5'), (-.2, -.62, .16, '#E8425A'), (.28, -.66, .17, '#E8425A')):
        c.ell(x + s * dx, y + s * dy, s * r, col)
    c.line([(x + s * .44, y - s * .5), (x + s * .62, y - s * 1.05)], '#8A5534', s * .13)


def anchor(c, x, y, s, col, w=None):
    w = w or s * .16
    c.ell(x, y - s * .72, s * .2, col, w=w)
    c.line([(x, y - s * .52), (x, y + s * .8)], col, w)
    c.line([(x - s * .38, y - s * .26), (x + s * .38, y - s * .26)], col, w)
    c.arc(x, y + s * .1, s * .7, 15, 165, col, w)


def fish(c, x, y, s, col, flip=1):
    c.poly([(x + flip * s, y), (x + flip * s * .35, y - s * .46), (x - flip * s * .45, y - s * .3), (x - flip * s * .7, y), (x - flip * s * .45, y + s * .3), (x + flip * s * .35, y + s * .46)], col, smooth=True)
    c.poly([(x - flip * s * .55, y), (x - flip * s * 1.1, y - s * .45), (x - flip * s * .95, y), (x - flip * s * 1.1, y + s * .45)], col)
    c.ell(x + flip * s * .6, y - s * .1, s * .09, '#FFFFFF')
    c.arc(x + flip * s * .25, y, s * .3, 120 if flip > 0 else -60, 240 if flip > 0 else 60, '#FFFFFF', s * .06, a=.7)


def cat(c, x, y, s, col, eye='#F2C94C', inner='#F6A9B8'):
    """坐着的猫，(x,y) 在头中心。"""
    c.line([(x + s * .8, y + s * 2.1), (x + s * 1.5, y + s * 1.7), (x + s * 1.35, y + s * 1.0)], col, s * .3, smooth=True)
    c.poly([(x - s * .75, y + s * 2.3), (x - s * .8, y + s * 1.3), (x - s * .4, y + s * .5), (x + s * .4, y + s * .5), (x + s * .85, y + s * 1.3), (x + s * .8, y + s * 2.3)], col, smooth=True)
    for d in (-1, 1):
        c.poly([(x + d * s * .82, y - s * 1.12), (x + d * s * .9, y - s * .1), (x + d * s * .12, y - s * .62)], col)
        c.poly([(x + d * s * .72, y - s * .86), (x + d * s * .76, y - s * .34), (x + d * s * .34, y - s * .58)], inner)
    c.ell(x, y, s * .95, col, ry=s * .78)
    for d in (-1, 1):
        c.ell(x + d * s * .4, y - s * .02, s * .17, eye, ry=s * .21)
        c.ell(x + d * s * .4, y - s * .02, s * .07, '#20202A', ry=s * .18)
        for k in (-1, 1):
            c.line([(x + d * s * .5, y + s * .28), (x + d * s * 1.15, y + s * (.26 + .12 * k))], '#FFFFFF', s * .035, a=.8)
    c.poly([(x - s * .09, y + s * .18), (x + s * .09, y + s * .18), (x, y + s * .28)], inner)
    c.arc(x - s * .12, y + s * .28, s * .12, 0, 150, '#FFFFFF', s * .045, a=.85)
    c.arc(x + s * .12, y + s * .28, s * .12, 30, 180, '#FFFFFF', s * .045, a=.85)


def cloud(c, x, y, s, col, a=1.):
    for dx, dy, r in ((-.75, .12, .36), (-.32, -.12, .5), (.25, -.2, .46), (.7, .1, .38), (0, .16, .42)):
        c.ell(x + s * dx, y + s * dy, s * r, col, a=a)
    c.rect(x - s * .8, y + s * .1, x + s * .78, y + s * .48, col, r=s * .18, a=a)
    return c


def gloss(c, a=.16):
    c.grad(0, 0, c.w, c.h * .5, '#FFFFFF', '#FFFFFF', a=a * .55)
    c.rect(0, 0, c.w, c.h * .06, '#FFFFFF', a=a)


# ———————————————————————————— 七家能进的店 ————————————————————————————
def _conbini_bg(c):
    c.rect(0, 0, c.w, c.h, '#FFFFFF')
    c.rect(0, 0, c.w, 12, '#1E9E62')
    c.rect(0, 16, c.w, 21, '#9FE0BF')
    c.rect(0, c.h - 44, c.w, c.h - 40, '#9FE0BF')
    c.rect(0, c.h - 36, c.w, c.h, '#1E9E62')


@sign('sign', 'conbini_main', 1000, 176, text='缓存便利店 CACHE MART 24H')
def _(c):
    _conbini_bg(c)
    stack(c, 92, 80, 44, '#1E9E62', '#57CB93')
    c.text('缓存便利店', 168, 80, 88, 'hei', '#127A49', 'lm', sp=6)
    c.text('CACHE MART', 648, 84, 46, 'righteous', '#1E9E62', 'lm', sp=1, fit=250)
    c.rect(918, 52, 984, 112, '#127A49', r=14)
    c.text('24H', 951, 82, 30, 'fredoka', '#FFFFFF')


@sign('sign', 'conbini_band', 64, 176)
def _(c):
    _conbini_bg(c)


@sign('sign', 'conbini_pole', 176, 448, text='缓存便利店 24H')
def _(c):
    c.rect(0, 0, 176, 112, '#1E9E62')
    c.rect(0, 116, 176, 122, '#9FE0BF')
    stack(c, 88, 58, 36, '#FFFFFF', '#CFF3E0')
    c.arc(88, 62, 10, 20, 160, '#1E9E62', 4)
    c.ell(76, 62, 4, '#1E9E62').ell(100, 62, 4, '#1E9E62')
    c.text('缓存便利店', 88, 254, 54, 'hei', '#127A49', vert=True, sp=-3, fit=244)
    c.rect(0, 384, 176, 448, '#1E9E62')
    c.text('24H', 88, 416, 44, 'fredoka', '#FFFFFF')


@sign('sign', 'book_main', 896, 152, '#4A3027', text='断章书店 旧书·新书·没写完的书')
def _(c):
    for i in range(5):
        c.rect(0, i * 31, 896, i * 31 + 29, mix('#4A3027', '#6A4636', .15 + .2 * ((i * 7) % 3) / 2))
        c.line([(30 + 90 * i, i * 31 + 12), (420 + 60 * i, i * 31 + 16)], '#3A251E', 2, a=.5)
    c.ring(9, 9, 887, 143, '#D9B77C', 3, r=6)
    c.ring(16, 16, 880, 136, '#D9B77C', 1.2, r=3, a=.7)
    book(c, 92, 74, 46, '#FBF0D6', '#B98A52')
    c.text('断章书店', 380, 74, 96, 'song', '#FBE9C4', sp=18, sh=(3, 4), shc='#2A1912')
    c.line([(622, 40), (622, 112)], '#D9B77C', 2)
    c.text('旧书 · 新书', 744, 58, 32, 'kai', '#F3DDB2', sp=2)
    c.text('没写完的书……', 744, 98, 28, 'kai', '#D9B77C')


@sign('sign', 'phone_main', 896, 152, text='满格通讯 FULL BARS MOBILE')
def _(c):
    c.grad(0, 0, 896, 152, '#FFFFFF', '#CFE8FC')
    c.poly([(0, 152), (0, 122), (220, 132), (520, 116), (896, 128), (896, 152)], '#5BB4F0')
    bars(c, 44, 112, 58, ['#A9DBFB', '#7CC6F7', '#4FB0F2', '#2B97E6', '#1476CC'])
    c.text('满格通讯', 368, 68, 92, 'dyh', '#1268B8', sp=6)
    c.text('FULL BARS', 712, 52, 42, 'righteous', '#2B97E6', sp=3)
    c.text('MOBILE', 712, 92, 32, 'righteous', '#7CB8E4', sp=10)


@sign('sign', 'home_main', 1000, 168, '#F58A1F', text='锅碗瓢盆生活馆 KITCHEN & HOME')
def _(c):
    c.grad(0, 0, 1000, 168, '#FF9E2C', '#F27C16')
    c.poly([(0, 168), (0, 138), (120, 128), (260, 140), (420, 126), (600, 140), (780, 126), (1000, 138), (1000, 168)], '#FFD34E')
    pan(c, 78, 90, 34, '#7A3E16', '#A85A24')
    c.text('锅碗瓢盆', 366, 76, 104, 'kuaile', '#FFFFFF', sp=2, ow=7, oc='#8A4312')
    c.text('生活馆', 698, 78, 92, 'kuaile', '#FFF0B8', ow=7, oc='#8A4312')
    pot(c, 906, 82, 36, '#E2524A', '#FFE9C9')
    c.text('KITCHEN & HOME', 500, 150, 20, 'fredoka', '#8A4312', sp=8)


@sign('sign', 'acc_main', 736, 144, '#CDBCEB', text='星屑饰品 STARDUST')
def _(c):
    c.grad(0, 0, 736, 144, '#D9CBF2', '#BBA6E2')
    c.ring(7, 7, 729, 137, '#F2F4FA', 4, r=20)
    c.ring(14, 14, 722, 130, '#8F86B8', 1.4, r=15, a=.6)
    moon(c, 84, 72, 34, '#F7F8FD', mix('#D9CBF2', '#BBA6E2', .45))
    for x, y, r in ((108, 56, 13), (128, 92, 8), (56, 108, 6), (640, 40, 10), (690, 72, 18), (652, 104, 8), (600, 28, 5)):
        c.star(x, y, r, '#FFFFFF')
    c.text('星屑饰品', 366, 62, 78, 'xiaowei', '#FFFFFF', sp=14, sh=(0, 3), shc='#7C68B0', ow=1.6, oc='#8E7CC3')
    c.text('S T A R D U S T', 366, 114, 21, 'songm', '#6B589F', sp=3)


@sign('sign', 'bout_main', 832, 128, '#FBF3E6', text='换季 WARDROBE')
def _(c):
    c.grad(0, 0, 832, 128, '#FFFBF2', '#F6E9D6')
    c.rect(0, 0, 832, 9, '#EE7F6E')
    c.rect(0, 119, 832, 128, '#EE7F6E')
    c.text('换季', 170, 62, 84, 'song', '#E86A58', sp=10)
    c.line([(292, 34), (292, 94)], '#E9B7A6', 2)
    c.text('WARDROBE', 518, 64, 60, 'songm', '#5A3A36', sp=9, fit=404)
    hanger(c, 780, 68, 30, '#E86A58', 4)


def _pixel_bg(c, step=14):
    c.grad(0, 0, c.w, c.h, '#1B1440', '#0F0D2B')
    for i in range(0, c.w, step):
        c.line([(i, 0), (i, c.h)], '#3A2C7A', .7, a=.55)
    for j in range(0, c.h, step):
        c.line([(0, j), (c.w, j)], '#3A2C7A', .7, a=.55)


@sign('sign', 'px_main', 1024, 236, '#15102F', text='PIXEL LAND')
def _(c):
    _pixel_bg(c)
    c.ring(8, 8, 1016, 228, '#FF3FA4', 5, r=10, blur=5, a=.9)
    c.ring(8, 8, 1016, 228, '#FF8CCB', 4, r=10)
    c.ring(18, 18, 1006, 218, '#1FD8E8', 3, r=6)
    c.text('PIXEL', 292, 122, 92, 'press', '#FF4FAE', sh=(6, 6), shc='#5A1C7A', glow='#FF3FA4', blur=8, fit=430)
    c.text('LAND', 772, 122, 92, 'press', '#3DE6F2', sh=(6, 6), shc='#154A86', glow='#1FD8E8', blur=8, fit=350)
    bitmap(c, INVADER, 519, 94, 6, '#FFE45C')


@sign('sign', 'px_cn', 640, 184, '#15102F', text='像素乐园')
def _(c):
    _pixel_bg(c, 8)
    c.pixels('像素', 34, 26, 8, '#FF5DB4', c2='#FF9BD2')
    c.pixels('乐园', 330, 26, 8, '#35DDEB', c2='#A6F6FB')
    c.rect(20, 164, 620, 170, '#FF3FA4')
    c.rect(20, 173, 620, 177, '#1FD8E8')


@sign('sign', 'px_v', 184, 640, '#15102F', text='像素乐园 GAME')
def _(c):
    _pixel_bg(c, 8)
    c.ring(6, 6, 178, 634, '#1FD8E8', 4, r=8)
    bitmap(c, INVADER, 48, 26, 8, '#FFE45C')
    c.pixels('像素乐园', 34, 100, 7.25, '#FF5DB4', c2='#35DDEB', vert=True)
    c.text('GAME', 92, 596, 24, 'press', '#FFE45C')


# ———————————————————————————— 主街和广场的其它灯箱 ————————————————————————————
@sign('sign', 'drug_main', 896, 152, text='镜原药妆 KAGAMI DRUG')
def _(c):
    c.rect(0, 0, 896, 152, '#FFFFFF')
    for i in range(12):
        t0, t1 = math.radians(-96 + 16 * i), math.radians(-88 + 16 * i)
        c.poly([(150, 76), (150 + 900 * math.cos(t0), 76 + 900 * math.sin(t0)), (150 + 900 * math.cos(t1), 76 + 900 * math.sin(t1))], '#FFE3EE')
    c.rect(0, 0, 212, 152, '#F0578E')
    c.rect(84, 34, 128, 118, '#FFFFFF', r=6)
    c.rect(64, 54, 148, 98, '#FFFFFF', r=6)
    c.text('药', 106, 76, 40, 'hei', '#F0578E')
    c.text('镜原药妆', 468, 72, 98, 'hei', '#E8407C', sp=4, ow=5, oc='#FFFFFF')
    c.rect(702, 28, 874, 80, '#19B5B0', r=12)
    c.text('KAGAMI', 788, 54, 32, 'fredoka', '#FFFFFF', sp=2)
    c.text('美妆 · 日用', 788, 108, 30, 'heib', '#19B5B0')
    c.rect(212, 136, 896, 152, '#19B5B0')


@sign('sign', 'opt_main', 736, 144, '#DDF6EE', text='看得清眼镜 免费验光')
def _(c):
    c.grad(0, 0, 736, 144, '#EDFBF7', '#C6EEDF')
    glasses(c, 100, 70, 62, '#24375F')
    for d in (-1, 1):
        c.ell(100 + d * 38, 72, 8, '#24375F')
    c.text('看得清', 316, 70, 90, 'hei', '#24375F', sp=2)
    c.text('眼镜', 548, 70, 90, 'hei', '#2FA98C', sp=2)
    for i, (t, s) in enumerate((('E', 40), ('F P', 26), ('T O Z', 17), ('免费验光', 14))):
        c.text(t, 686, (30, 66, 94, 118)[i], s, 'heib', '#24375F')


@sign('sign', 'sushi_main', 736, 152, '#FBF1DC', text='鲸寿司 当日现捏')
def _(c):
    c.grad(0, 0, 736, 152, '#FFF8E8', '#F4E3C2')
    c.rect(0, 0, 736, 8, '#7A4B2E')
    c.rect(0, 144, 736, 152, '#7A4B2E')
    whale(c, 122, 84, 62, '#2F5F9E', spout='#7FB5E0')
    c.text('鲸寿司', 418, 76, 124, 'mashan', '#1E1A1E', sp=10)
    c.rect(646, 36, 700, 116, '#D8392F', r=6)
    c.text('旬味', 673, 76, 30, 'kai', '#FFF6E8', vert=True, sp=2)


@sign('sign', 'gyu_main', 896, 152, '#9E2F1C', text='牛气牛肉饭 24小时')
def _(c):
    c.grad(0, 0, 896, 152, '#B53A22', '#8E2716')
    c.rect(0, 128, 896, 152, '#FFC53A')
    c.rect(0, 120, 896, 124, '#FFE7A6')
    bowl(c, 104, 74, 54, '#FFF4DC', '#C87A42', '#FFE7A6')
    c.text('牛气', 294, 62, 96, 'huangyou', '#FFC53A', sp=2)
    c.text('牛肉饭', 536, 64, 100, 'hei', '#FFFFFF', sp=0, sh=(3, 4), shc='#5E1408')
    c.ell(800, 62, 50, '#FFC53A')
    c.text('24', 800, 50, 46, 'fredoka', '#8E2716')
    c.text('小时', 800, 82, 24, 'heib', '#8E2716')


@sign('sign', 'tea_main', 768, 152, '#FBD9E6', text='云朵奶茶 CLOUD TEA')
def _(c):
    c.grad(0, 0, 768, 152, '#BFE3FA', '#FBD3E3')
    for x, y, s in ((40, 130, 60), (190, 146, 70), (360, 140, 80), (540, 146, 70), (720, 128, 66)):
        cloud(c, x, y, s, '#FFFFFF', .85)
    cup(c, 92, 80, 40, '#FFFFFF', '#E3B98F')
    c.text('云朵奶茶', 386, 66, 98, 'kuaile', '#FFFFFF', sp=4, ow=7, oc='#4F9BD9')
    c.text('Cloud Tea', 666, 72, 38, 'pacifico', '#E8648F', ow=3, oc='#FFFFFF')


@sign('sign', 'barber_main', 672, 136, '#FBF4E4', text='剪影理发店 BARBER')
def _(c):
    c.rect(0, 0, 672, 136, '#FBF4E4')
    for x0 in (0, 604):
        c.rect(x0, 0, x0 + 68, 136, '#FFFFFF')
        c.stripes(x0, 0, x0 + 68, 136, '#D8433D', 64, 18, 60)
        c.stripes(x0 + 32, 0, x0 + 68, 136, '#2F5FA8', 64, 18, 60)
        c.stripes(x0, 0, x0 + 32, 136, '#2F5FA8', 64, 18, 60)
    c.ring(78, 8, 594, 128, '#2E5A4E', 3, r=4)
    c.text('剪影理发店', 366, 58, 74, 'song', '#2E3A48', sp=4, fit=400)
    scissors(c, 122, 66, 32, '#D8433D')
    c.text('BARBER SHOP', 366, 108, 20, 'songm', '#2E5A4E', sp=9)


@sign('sign', 'record_main', 736, 144, '#1B1820', text='慢转唱片行 SLOW SPIN RECORDS')
def _(c):
    c.rect(0, 0, 736, 144, '#1D1A22')
    for i, col in enumerate(('#E9583E', '#F39A3C', '#F6CF5B')):
        c.line([(0, 118 + i * 9), (200, 118 + i * 9), (290, 14 + i * 9), (736, 14 + i * 9)], col, 8)
    vinyl(c, 96, 60, 50, '#E9583E', '#0E0D12')
    c.text('慢转唱片行', 486, 78, 72, 'huangyou', '#FBEBCB', sp=10, fit=420)
    c.text('SLOW SPIN RECORDS', 486, 130, 16, 'righteous', '#F39A3C', sp=6)


@sign('sign', 'cram_main', 832, 144, '#2350A8', text='满分补习班 小学·初中·高中')
def _(c):
    c.grad(0, 0, 832, 144, '#2C62C4', '#1C4494')
    c.ell(88, 70, 54, '#FFFFFF')
    c.text('100', 88, 62, 52, 'longcang', '#E2322F')
    c.line([(46, 92), (130, 86)], '#E2322F', 5)
    c.line([(52, 104), (126, 98)], '#E2322F', 4)
    c.text('满分补习班', 410, 66, 98, 'hei', '#FFE14D', sp=2, fit=470, sh=(3, 4), shc='#10285C')
    c.rect(668, 26, 812, 72, '#FFE14D', r=8)
    c.text('冲刺班', 740, 49, 36, 'heib', '#1C4494')
    c.text('小学 初中 高中', 740, 98, 21, 'heib', '#FFFFFF')
    c.rect(0, 132, 832, 144, '#FFE14D')


@sign('sign', 'manga_main', 736, 144, text='翻页漫画咖啡 2F')
def _(c):
    c.rect(0, 0, 736, 144, '#FFFFFF')
    for i in range(46):
        t = i / 46 * math.tau
        c.poly([(300 + 210 * math.cos(t), 72 + 60 * math.sin(t)), (300 + 700 * math.cos(t - .025), 72 + 700 * math.sin(t - .025)), (300 + 700 * math.cos(t + .025), 72 + 700 * math.sin(t + .025))], '#2A2A33', .8)
    c.poly([(300 + (268 if i % 2 else 232) * math.cos(i / 24 * math.tau), 72 + (68 if i % 2 else 54) * math.sin(i / 24 * math.tau)) for i in range(24)], '#2A2A33')
    c.poly([(300 + (260 if i % 2 else 226) * math.cos(i / 24 * math.tau), 72 + (62 if i % 2 else 49) * math.sin(i / 24 * math.tau)) for i in range(24)], '#FFF35E')
    c.text('翻页漫画咖啡', 300, 72, 72, 'dyh', '#2A2A33', sp=0, fit=386)
    c.rect(598, 26, 716, 118, '#E8352E', r=10)
    c.text('2F', 638, 74, 50, 'bungee', '#FFFFFF', fit=62)
    c.poly([(683, 96), (683, 68), (672, 68), (691, 44), (710, 68), (699, 68), (699, 96)], '#FFFFFF')


@sign('sign', 'ktv_main', 896, 160, '#4A1E8A', text='麦霸 KARAOKE 欢唱')
def _(c):
    c.grad(0, 0, 896, 160, '#7A2BC4', '#C72C8E', horizontal=True)
    for x, y, r in ((40, 30, 8), (250, 132, 7), (430, 22, 9), (640, 140, 7), (860, 26, 10), (560, 24, 5)):
        c.star(x, y, r, '#FFE45C', a=.95)
    mic(c, 90, 72, 50, '#FFE9A8', '#2B1650')
    c.text('麦霸', 262, 80, 126, 'huangyou', '#FFE45C', sp=4, ow=6, oc='#3A0F6A')
    c.text('KARAOKE', 612, 62, 66, 'bungee', '#FFFFFF', sp=2, glow='#FF6BD0', blur=7, fit=430)
    c.text('白天场 半价欢唱', 612, 122, 32, 'heib', '#FFD8F2', sp=4)


@sign('sign', 'crepe_main', 608, 128, '#FFD5E2', text='可丽饼 Crepe')
def _(c):
    c.rect(0, 0, 608, 128, '#FFF1F5')
    c.stripes(0, 0, 608, 128, '#FFCFDE', 38, 19)
    c.rect(104, 16, 588, 112, '#FFFFFF', r=46)
    crepe(c, 62, 66, 48)
    c.text('可丽饼', 248, 62, 72, 'kuaile', '#E2557F')
    c.text('Crepe', 462, 62, 58, 'pacifico', '#8A4A33')


@sign('sign', 'tako_main', 672, 136, '#D8322B', text='丸子君章鱼烧')
def _(c):
    c.rect(0, 0, 672, 136, '#E03A30')
    c.poly([(0, 0), (190, 0), (130, 136), (0, 136)], '#FFD23F')
    octopus(c, 78, 70, 54, '#E4532F')
    c.text('丸子君', 286, 64, 70, 'kuaile', '#FFE9A8', ow=4, oc='#7C140F')
    c.text('章鱼烧', 522, 66, 88, 'mashan', '#FFFFFF', sh=(3, 3), shc='#7C140F')
    c.rect(150, 118, 672, 124, '#FFD23F')


@sign('sign', 'chicken_main', 672, 136, '#FFCB2E', text='咔嚓炸鸡')
def _(c):
    c.rect(0, 0, 672, 136, '#FFCB2E')
    c.poly([(110 + (130 if i % 2 else 92) * math.cos(i / 20 * math.tau), 68 + (84 if i % 2 else 58) * math.sin(i / 20 * math.tau)) for i in range(20)], '#E8412A')
    drumstick(c, 104, 60, 44, '#D98032')
    c.text('咔嚓', 330, 66, 98, 'kuaile', '#E8412A', ow=6, oc='#FFFFFF')
    c.text('炸鸡', 548, 66, 98, 'hei', '#5A2412', sp=0)
    c.rect(0, 124, 672, 136, '#E8412A')


@sign('sign', 'photo_main', 608, 120, '#30343F', text='定格照相馆 证件照·全家福')
def _(c):
    c.rect(0, 0, 608, 120, '#343947')
    for i in range(16):
        c.rect(8 + i * 38, 5, 30 + i * 38, 15, '#FFF6E2', r=2)
        c.rect(8 + i * 38, 105, 30 + i * 38, 115, '#FFF6E2', r=2)
    camera(c, 74, 60, 38, '#E9574B')
    c.text('定格照相馆', 340, 49, 58, 'heib', '#FFF6E2', sp=8, fit=400)
    c.text('证件照 · 全家福 · 毕业照', 340, 90, 17, 'heib', '#F6C35C', sp=3)


@sign('sign', 'sea_main', 704, 136, '#FFFFFF', text='海风食堂 今日渔获')
def _(c):
    c.rect(0, 0, 704, 136, '#FFFFFF')
    for i in range(7):
        c.rect(0, i * 20, 704, i * 20 + 9, '#DCEBF6')
    c.rect(150, 14, 690, 122, '#23467C', r=12)
    c.ring(158, 22, 682, 114, '#FFFFFF', 2, r=8)
    anchor(c, 76, 66, 50, '#23467C')
    c.text('海风食堂', 368, 68, 78, 'longcang', '#FFFFFF', sp=12, fit=340)
    fish(c, 612, 56, 38, '#F6A55C')
    c.text('今日渔获', 612, 98, 18, 'heib', '#FFFFFF')


@sign('sign', 'flower_lit', 560, 120, '#F3FAF0', text='花时 FLOWERS')
def _(c):
    c.grad(0, 0, 560, 120, '#FBFFF8', '#DDF0D6')
    for x, y, r, col in ((44, 40, 26, '#F6A7C1'), (90, 84, 20, '#FFD66B'), (40, 92, 15, '#B9A3E3'), (520, 82, 26, '#F6A7C1'), (474, 38, 17, '#FFFFFF'), (524, 30, 13, '#FFD66B')):
        petal5(c, x, y, r, col, '#F0A93C')
    for x in (70, 496):
        c.poly([(x, 60), (x + 26, 50), (x + 14, 74)], '#79B56A', smooth=True)
    c.text('花时', 212, 58, 78, 'xiaowei', '#3F7A4E', sp=6)
    c.text('FLOWERS', 378, 62, 30, 'lobster', '#E2718F', sp=3)


# ———————————————————————————— 横街和外圈的灯箱 ————————————————————————————
@sign('sign2', 'dental_main', 576, 120, text='白牙齿科 3F')
def _(c):
    c.grad(0, 0, 576, 120, '#FFFFFF', '#DDF0FB')
    tooth(c, 66, 60, 44, '#FFFFFF', '#4FA7DB')
    c.text('白牙齿科', 296, 54, 74, 'heib', '#2A7FB8', sp=4)
    c.rect(476, 26, 556, 92, '#4FA7DB', r=10)
    c.text('3F', 516, 59, 42, 'fredoka', '#FFFFFF')
    c.rect(0, 108, 576, 120, '#4FA7DB')


@sign('sign2', 'fruit_main', 672, 128, '#7CC24A', text='甜度满分鲜果铺')
def _(c):
    c.rect(0, 0, 672, 128, '#6FBB45')
    c.stripes(0, 0, 672, 22, '#FFFFFF', 42, 21)
    for x, y, r, col in ((52, 74, 32, '#F2503F'), (104, 82, 26, '#FFA62B'), (618, 80, 30, '#FFD23F'), (572, 88, 22, '#9B5BC4')):
        c.ell(x, y, r, col)
        c.arc(x, y, r * .66, 195, 250, '#FFFFFF', r * .16, a=.7)
        c.line([(x, y - r), (x + r * .18, y - r * 1.35)], '#5C3B22', 4)
    c.text('甜度满分', 250, 76, 58, 'kuaile', '#FFF7C4', ow=4, oc='#2F6B22', fit=222)
    c.text('鲜果铺', 452, 76, 54, 'hei', '#FFFFFF', ow=3, oc='#2F6B22')


@sign('paint', 'music_main', 672, 128, '#173B36', text='弦外之音乐器行')
def _(c):
    c.rect(0, 0, 672, 128, '#1B443D')
    for i in range(6):
        c.line([(0, 34 + i * 12), (672, 34 + i * 12)], '#E3B552', 1.2, a=.5)
    guitar(c, 80, 74, 44, '#E08A3C', '#6B3A22')
    c.text('弦外之音', 336, 62, 78, 'zhimang', '#FBE7B6', sp=8)
    c.rect(520, 30, 650, 98, '#E3B552', r=6)
    c.text('乐器行', 585, 64, 38, 'song', '#1B443D')


@sign('sign2', 'travel_main', 672, 128, '#8FD0F5', text='出发旅行社 说走就走')
def _(c):
    c.grad(0, 0, 672, 128, '#58B4EE', '#C6E9FB')
    cloud(c, 610, 100, 70, '#FFFFFF', .9)
    cloud(c, 170, 116, 60, '#FFFFFF', .8)
    for i in range(12):
        c.line([(20 + i * 12, 104 - i * 3 - i * i * .14), (26 + i * 12, 102 - i * 3 - i * i * .14)], '#FFFFFF', 3)
    plane(c, 188, 44, 34, '#FFFFFF', '#FFC94A')
    c.text('出发旅行社', 412, 58, 74, 'dyh', '#FFFFFF', ow=5, oc='#1E6FB4', fit=350)
    c.text('说走就走', 610, 100, 22, 'heib', '#1E6FB4')


@sign('paint', 'pet_main', 640, 128, '#FFF0D9', text='毛球宠物')
def _(c):
    c.rect(0, 0, 640, 128, '#FFF0D9')
    for i, (x, y) in enumerate(((30, 28), (606, 30), (560, 104), (150, 108), (446, 22))):
        paw(c, x, y, 14, '#F0C79A')
    cat(c, 84, 62, 36, '#F0A24F', '#5BBF7A')
    c.rect(0, 116, 640, 128, '#F0A24F')
    c.text('毛球宠物', 352, 60, 84, 'kuaile', '#8A5530', sp=6)


@sign('sign2', 'elec_main', 704, 128, '#1E4FA8', text='嗡嗡电器 样样通电')
def _(c):
    c.rect(0, 0, 704, 128, '#1E54B4')
    c.poly([(0, 128), (0, 70), (704, 104), (704, 128)], '#E8352E')
    c.ell(74, 62, 48, '#FFE14D')
    bolt(c, 74, 62, 38, '#E8352E')
    c.text('嗡嗡电器', 320, 56, 88, 'hei', '#FFFFFF', skew=.14, sh=(4, 4), shc='#0E2A66')
    c.rect(556, 18, 690, 66, '#FFE14D', r=8)
    c.text('样样通电', 623, 42, 29, 'heib', '#1E54B4')


@sign('paint', 'toy_main', 608, 128, '#FFF6E0', text='发条玩具')
def _(c):
    c.rect(0, 0, 608, 128, '#8ED6C6')
    c.rect(8, 8, 600, 120, '#FFF6E0', r=24)
    c.ell(72, 64, 24, '#F2B632', w=10).ell(118, 64, 24, '#F2B632', w=10)
    c.rect(92, 58, 98, 112, '#D79A1C')
    for i, (ch, col, dy) in enumerate(zip('发条玩具', ('#E8513E', '#F2A52B', '#3FAE7A', '#3D7DD0'), (-4, 5, -5, 4))):
        c.rect(166 + i * 104, 20 + dy, 256 + i * 104, 110 + dy, col, r=14)
        c.text(ch, 211 + i * 104, 65 + dy, 66, 'kuaile', '#FFFFFF')


@sign('sign2', 'curry_main', 608, 128, '#7A3D16', text='三日咖喱')
def _(c):
    c.rect(0, 0, 608, 128, '#F3B02E')
    c.poly([(0, 128), (0, 44), (60, 62), (120, 38), (200, 64), (290, 40), (380, 66), (470, 42), (608, 60), (608, 128)], '#8A4516', smooth=False)
    c.ell(72, 72, 50, '#FFFFFF', ry=34).ell(60, 68, 28, '#FFF7DF', ry=20).ell(90, 74, 26, '#C46A1C', ry=20)
    c.text('三日咖喱', 336, 66, 94, 'mashan', '#FFF3C9', sp=10, sh=(3, 4), shc='#3E1B06')
    c.text('熬足三天', 560, 28, 20, 'kai', '#7A3D16')


@sign('paint', 'shoe_main', 608, 120, '#FFFFFF', text='跑起来鞋店')
def _(c):
    c.rect(0, 0, 608, 120, '#FFFFFF')
    for i in range(5):
        c.poly([(0, 18 + i * 20), (150 - i * 16, 18 + i * 20), (142 - i * 16, 28 + i * 20), (0, 28 + i * 20)], ('#E8352E', '#F2813A', '#F6B73C', '#3FAE7A', '#3D7DD0')[i])
    c.poly([(96, 84), (100, 46), (124, 40), (150, 58), (196, 66), (206, 84), (204, 94), (96, 94)], '#E8352E', smooth=True)
    c.rect(92, 90, 210, 100, '#2A2D3A', r=5)
    for i in range(3):
        c.line([(130 + i * 13, 56 + i * 3), (138 + i * 13, 64 + i * 2)], '#FFFFFF', 4)
    c.text('跑起来', 338, 58, 82, 'dyh', '#2A2D3A')
    c.text('鞋店', 510, 60, 66, 'hei', '#E8352E', skew=.16)


@sign('sign2', 'laundry_main', 608, 120, '#BFEAF5', text='泡泡洗衣 自助24小时')
def _(c):
    c.grad(0, 0, 608, 120, '#7FD3EC', '#D9F6FB')
    for x, y, r in ((40, 88, 26), (86, 46, 34), (134, 94, 18), (560, 40, 30), (520, 92, 20), (586, 96, 14), (160, 30, 11)):
        c.ell(x, y, r, '#FFFFFF', a=.55).ell(x, y, r, '#FFFFFF', w=2.5)
        c.arc(x, y, r * .66, 200, 250, '#FFFFFF', r * .16)
    c.text('泡泡洗衣', 330, 50, 72, 'kuaile', '#1D7FA6', ow=4, oc='#FFFFFF')
    c.text('自助 · 24小时', 330, 98, 22, 'heib', '#1D7FA6', sp=4)


@sign('sign2', 'hotel_main', 672, 128, '#1D2B52', text='站前旅馆 KAGAMI INN')
def _(c):
    c.grad(0, 0, 672, 128, '#24356A', '#17224A')
    c.ring(8, 8, 664, 120, '#E3B552', 2.5, r=2)
    moon(c, 72, 60, 32, '#F4D67E', '#202F5E')
    for x, y, r in ((104, 38, 8), (120, 80, 6), (610, 34, 7), (632, 88, 9)):
        c.star(x, y, r, '#F4D67E')
    c.text('站前旅馆', 340, 54, 72, 'song', '#FBE7B6', sp=16)
    c.text('KAGAMI INN', 340, 102, 20, 'songm', '#E3B552', sp=10)


@sign('sign2', 'bank_main', 672, 120, '#0F6B52', text='镜原信用社 ATM')
def _(c):
    c.rect(0, 0, 672, 120, '#12755A')
    c.rect(0, 100, 672, 120, '#E9F5EE')
    c.ell(66, 52, 36, '#FFFFFF').ell(66, 52, 28, '#12755A').rect(54, 40, 78, 64, '#FFFFFF')
    c.text('镜原信用社', 324, 52, 66, 'heib', '#FFFFFF', sp=6, fit=400)
    c.rect(546, 18, 654, 82, '#FFC83D', r=8)
    c.text('ATM', 600, 50, 44, 'fredoka', '#12755A')


@sign('sign2', 'udon_main', 608, 120, '#23386B', text='弹弹乌冬')
def _(c):
    c.rect(0, 0, 608, 120, '#26407A')
    for j in range(3):
        for i in range(21):
            c.arc(i * 30 + (j % 2) * 15, 126 - j * 9, 15, 180, 360, '#6E8CC8', 2)
    bowl(c, 78, 64, 42, '#E9584A', '#FFF3D6', '#FFFFFF')
    c.text('弹弹', 250, 54, 82, 'kuaile', '#FFFFFF')
    c.text('乌冬', 450, 54, 88, 'mashan', '#FFE7A6', sp=4)


@sign('sign2', 'arcade_portal', 832, 136, '#F6C6D6', text='站前拱廊 STATION ARCADE')
def _(c):
    c.grad(0, 0, 832, 136, '#FBDCE6', '#F2A9C0')
    c.ring(8, 8, 824, 128, '#FFFFFF', 4, r=30)
    for x, y, r in ((74, 68, 34), (758, 68, 34), (124, 36, 14), (704, 104, 13), (128, 102, 10), (700, 34, 11)):
        petal5(c, x, y, r, '#FFFFFF', '#F28CAE', rot=-90 + x % 40)
    c.text('站前拱廊', 416, 56, 80, 'hei', '#FFFFFF', sp=16, ow=6, oc='#D85B86')
    c.text('STATION ARCADE', 416, 110, 20, 'righteous', '#B8416C', sp=10)


@sign('sign2', 'east_gate', 576, 120, '#2C62C4', text='站前口 往镜原站')
def _(c):
    c.rect(0, 0, 576, 120, '#2C6CC8')
    c.rect(0, 0, 576, 10, '#FFFFFF').rect(0, 110, 576, 120, '#FFFFFF')
    c.rect(22, 26, 96, 94, '#FFFFFF', r=12)
    c.rect(34, 36, 84, 78, '#2C6CC8', r=8).rect(40, 42, 78, 58, '#FFFFFF', r=3).ell(45, 70, 4, '#FFFFFF').ell(73, 70, 4, '#FFFFFF')
    c.line([(42, 82), (34, 92)], '#2C6CC8', 4).line([(76, 82), (84, 92)], '#2C6CC8', 4)
    c.text('站前口', 246, 60, 74, 'hei', '#FFFFFF', sp=6)
    c.text('往镜原站', 446, 44, 30, 'heib', '#FFE14D')
    c.poly([(394, 84), (470, 84), (470, 72), (500, 90), (470, 108), (470, 96), (394, 96)], '#FFE14D')


@sign('sign2', 'west_gate', 576, 120, '#A8452F', text='老街口 往夜市')
def _(c):
    c.rect(0, 0, 576, 120, '#B24A33')
    c.rect(0, 0, 576, 10, '#F6D79A').rect(0, 110, 576, 120, '#F6D79A')
    c.ell(62, 62, 34, '#E8352E', ry=30).rect(46, 26, 78, 34, '#3A2018', r=2).rect(46, 90, 78, 98, '#3A2018', r=2)
    c.text('夜', 62, 62, 30, 'kai', '#FFE9B0')
    c.text('老街口', 256, 60, 84, 'mashan', '#FFF1CE', sp=8)
    c.text('往夜市', 462, 44, 32, 'kai', '#F6D79A')
    c.poly([(512, 84), (436, 84), (436, 72), (406, 90), (436, 108), (436, 96), (512, 96)], '#F6D79A')


@sign('sign2', 'south_gate', 640, 128, '#5BB9E6', text='海风口 看海往前走')
def _(c):
    c.grad(0, 0, 640, 128, '#8FD4F3', '#3F9FD6')
    for j, col in enumerate(('#BFE9FA', '#FFFFFF')):
        c.poly([(0, 128)] + [(x, 98 + j * 14 + 7 * math.sin(x / 26 + j * 1.7)) for x in range(0, 641, 8)] + [(640, 128)], col)
    for x, y in ((66, 40), (116, 26), (566, 34)):
        c.arc(x - 12, y, 12, 200, 340, '#FFFFFF', 4).arc(x + 12, y, 12, 200, 340, '#FFFFFF', 4)
    c.text('海风口', 292, 54, 90, 'zhimang', '#FFFFFF', sp=12, sh=(2, 3), shc='#1F6EA4')
    c.text('看海往前走', 520, 72, 24, 'kai', '#FFFFFF', sp=2)


@sign('sign2', 'gacha_main', 640, 128, '#FF7FB0', text='扭蛋机角 GACHA')
def _(c):
    c.grad(0, 0, 640, 128, '#FF8FBC', '#FF5F9E')
    for x, y, r, a, b in ((56, 64, 38, '#FFE14D', '#FFFFFF'), (588, 40, 26, '#3DD6E4', '#FFFFFF'), (560, 96, 20, '#9BE36A', '#FFFFFF')):
        c.ell(x, y, r, a)
        c.poly([(x + r * math.cos(math.radians(t)), y + r * math.sin(math.radians(t))) for t in range(0, 181, 10)], b)
        c.rect(x - r, y - r * .08, x + r, y + r * .08, mix(a, '#7A2A50', .35))
        c.arc(x, y, r * .68, 200, 250, '#FFFFFF', r * .16, a=.9)
    c.text('扭蛋机角', 280, 56, 80, 'kuaile', '#FFFFFF', ow=5, oc='#B02A66', sp=2)
    c.text('GACHA GACHA', 280, 108, 20, 'bungee', '#FFF3A8', sp=5)
    c.text('转一次', 500, 64, 30, 'kuaile', '#FFF3A8', rot=8)


@sign('sign2', 'stage_main', 576, 104, '#20284F', text='广场舞台 PLAZA LIVE')
def _(c):
    c.grad(0, 0, 576, 104, '#33407E', '#1C2450')
    for x, col in ((40, '#FF6BA8'), (536, '#4FD8F0')):
        c.poly([(x, 8), (x - 34, 104), (x + 34, 104)], col, a=.55)
        c.ell(x, 10, 8, '#FFFFFF')
    c.text('广场舞台', 224, 50, 62, 'dyh', '#FFFFFF', sp=4, glow='#7FA8FF', blur=5)
    c.text('PLAZA LIVE', 432, 52, 32, 'righteous', '#FFE14D', sp=1, fit=170)


@sign('sign2', 'menu_tea', 480, 152, '#FFFFFF', text='珍珠奶茶 12 草莓云朵 16 抹茶拿铁 15 茉莉青茶 9')
def _(c):
    c.rect(0, 0, 480, 152, '#FFF6FA')
    c.rect(0, 0, 480, 26, '#4F9BD9')
    c.text('今日菜单 MENU', 240, 13, 18, 'heib', '#FFFFFF', sp=4)
    for i, (n, p, col) in enumerate((('珍珠奶茶', '12', '#D9A878'), ('草莓云朵', '16', '#F48FB1'), ('抹茶拿铁', '15', '#9CC36A'), ('茉莉青茶', '9', '#F0D67A'))):
        x = 60 + i * 120
        cup(c, x, 70, 26, '#FFFFFF', col, '#4F9BD9')
        c.text(n, x, 112, 20, 'heib', '#4A3A44')
        c.text(p + ' 元', x, 136, 18, 'heib', '#E8648F')


@sign('sign2', 'menu_gyu', 480, 152, '#FFF3DC', text='大碗牛肉饭 18 温泉蛋 3 套餐 25')
def _(c):
    c.rect(0, 0, 480, 152, '#FFF3DC')
    c.rect(0, 0, 480, 22, '#9E2F1C')
    for i, (n, p, col, food) in enumerate((('大碗牛肉饭', '18', '#9E2F1C', '#B0683A'), ('温泉蛋饭', '21', '#2F5F9E', '#F6C34A'), ('咖喱双拼', '25', '#2E5A4E', '#C9822B'))):
        x = 80 + i * 160
        bowl(c, x, 66, 44, col, food)
        c.text(n, x, 116, 23, 'heib', '#5E1408')
        c.text(p + ' 元', x, 138, 18, 'heib', '#D8433D')
    c.text('先点单 后就座', 240, 11, 15, 'heib', '#FFE7A6', sp=4)


@sign('sign', 'gate_main', 1440, 248, '#F3F7FF', text='镜原站前商店街')
def _(c):
    c.grad(0, 0, 1440, 248, '#F9B9CF', '#E9789F')
    for i, (x, y, r) in enumerate(((60, 60, 46), (1384, 188, 50), (150, 206, 26), (1300, 44, 28), (1210, 220, 18), (236, 32, 18), (1396, 60, 20), (36, 190, 20))):
        petal5(c, x, y, r, '#FFE6EE', '#F6A3BE', rot=-90 + 17 * i, a=.9)
    c.ring(10, 10, 1430, 238, '#FFFFFF', 6, r=26)
    c.text('镜原站前商店街', 720, 122, 178, 'hei', '#FFFFFF', sp=12, fit=1240, ow=10, oc='#C2466F', sh=(0, 8), shc='#A2345A')


@sign('sign2', 'gate_back', 1024, 176, '#5BB4F0', text='欢迎再来 一路顺风')
def _(c):
    c.grad(0, 0, 1024, 176, '#9AD4F7', '#4FA3E0')
    c.ring(8, 8, 1016, 168, '#FFFFFF', 5, r=20)
    for i, (x, y, r) in enumerate(((60, 60, 34), (966, 116, 36), (124, 132, 18), (900, 40, 20))):
        petal5(c, x, y, r, '#FFFFFF', '#F6A3BE', rot=-90 + 23 * i)
    c.text('欢迎再来', 400, 88, 116, 'hei', '#FFFFFF', sp=8, ow=7, oc='#2A74B4')
    c.text('一路顺风', 794, 92, 46, 'kai', '#FFFFFF', sp=2, ow=3, oc='#2A74B4')


@sign('sign2', 'gate_left', 136, 480, '#FFFFFF', text='春风有信')
def _(c):
    c.grad(0, 0, 136, 480, '#FFF7FA', '#FFE3EC')
    c.ring(6, 6, 130, 474, '#E9789F', 4, r=14)
    petal5(c, 68, 48, 24, '#F6A7C1', '#E2557F')
    c.text('春风有信', 68, 262, 92, 'mashan', '#C2466F', vert=True, sp=4, fit=372)


@sign('sign2', 'gate_right', 136, 480, '#FFFFFF', text='人间有光')
def _(c):
    c.grad(0, 0, 136, 480, '#F6FBFF', '#DDF0FC')
    c.ring(6, 6, 130, 474, '#4FA3E0', 4, r=14)
    c.ell(68, 48, 15, '#FFC94A')
    for i in range(8):
        t = i / 8 * math.tau
        c.line([(68 + 21 * math.cos(t), 48 + 21 * math.sin(t)), (68 + 28 * math.cos(t), 48 + 28 * math.sin(t))], '#FFC94A', 4)
    c.text('人间有光', 68, 262, 92, 'mashan', '#2A74B4', vert=True, sp=4, fit=372)


# ———————————————————————————— 竖招 ————————————————————————————
def _v(key, w=152, h=496, bg='#FFFFFF', text=''):
    return sign('sign2', key, w, h, bg, text)


@_v('v_ktv', text='卡拉OK 麦霸 3F-6F')
def _(c):
    c.grad(0, 0, 152, 496, '#8A2BD0', '#E0348E')
    c.ring(6, 6, 146, 490, '#FFE45C', 4, r=16)
    mic(c, 70, 58, 32, '#FFE9A8', '#2B1650')
    for i, ch in enumerate('卡拉'):
        c.text(ch, 76, 150 + i * 88, 84, 'huangyou', '#FFFFFF', ow=4, oc='#4A0F7A')
    c.text('OK', 76, 336, 74, 'bungee', '#FFE45C', ow=4, oc='#4A0F7A')
    c.rect(18, 392, 134, 476, '#FFE45C', r=12)
    c.text('麦霸', 76, 420, 40, 'huangyou', '#7A1FB0')
    c.text('3F–6F', 76, 458, 26, 'fredoka', '#7A1FB0')


@_v('v_manga', text='漫画咖啡 24H')
def _(c):
    c.rect(0, 0, 152, 496, '#FFF35E')
    for j in range(16):
        for i in range(6):
            c.ell(12 + i * 26 + (j % 2) * 13, 400 + j * 7, 1 + j * .28, '#F2A52B')
    c.rect(12, 12, 140, 330, '#2A2A33', r=8)
    c.text('漫画', 76, 98, 82, 'dyh', '#FFF35E', vert=True, sp=-2)
    c.text('咖啡', 76, 250, 74, 'dyh', '#FFFFFF', vert=True, sp=-2)
    c.text('24H', 76, 372, 52, 'bungee', '#2A2A33', fit=124)
    c.ell(76, 440, 36, '#E8352E')
    c.text('2F', 76, 440, 40, 'bungee', '#FFFFFF')


@_v('v_cram', text='补习班 招生中')
def _(c):
    c.rect(0, 0, 152, 496, '#FFFFFF')
    c.rect(0, 0, 152, 382, '#1F4DA6')
    c.text('补习班', 76, 190, 112, 'hei', '#FFE14D', vert=True, sp=2, fit=350)
    c.text('招生中', 76, 414, 40, 'heib', '#E2322F')
    c.rect(20, 446, 132, 482, '#E2322F', r=8)
    c.text('免费试听', 76, 464, 24, 'heib', '#FFFFFF')


@_v('v_opt', text='眼镜 配镜30分钟')
def _(c):
    c.grad(0, 0, 152, 496, '#F2FFFB', '#BDEBDD')
    c.ring(6, 6, 146, 490, '#24375F', 5, r=70)
    glasses(c, 76, 92, 42, '#24375F')
    c.text('眼镜', 76, 254, 108, 'heib', '#24375F', vert=True, sp=4)
    c.text('30分钟', 76, 396, 28, 'heib', '#2FA98C')
    c.text('取镜', 76, 430, 28, 'heib', '#2FA98C')


@_v('v_drug', text='药妆 免税')
def _(c):
    c.rect(0, 0, 152, 496, '#19B5B0')
    c.rect(10, 10, 142, 486, '#FFFFFF', r=10)
    c.rect(56, 26, 96, 126, '#F0578E', r=5).rect(26, 56, 126, 96, '#F0578E', r=5)
    c.text('药妆', 76, 256, 112, 'hei', '#F0578E', vert=True, sp=4)
    c.rect(22, 392, 130, 470, '#FFE14D', r=10)
    c.text('天天', 76, 414, 30, 'heib', '#C2245E')
    c.text('特价', 76, 448, 32, 'hei', '#C2245E')


@_v('v_gyu', text='牛肉饭 24小时')
def _(c):
    c.grad(0, 0, 152, 496, '#FFCB45', '#FFAE1F')
    c.rect(12, 12, 140, 372, '#9E2F1C', r=10)
    c.text('牛肉饭', 76, 192, 108, 'hei', '#FFFFFF', vert=True, sp=0, fit=340)
    bowl(c, 76, 416, 42, '#FFFFFF', '#B0683A')
    c.text('24小时', 76, 476, 26, 'heib', '#7E1F0E')


@_v('v_barber', text='理发')
def _(c):
    c.rect(0, 0, 152, 496, '#2E5A4E')
    c.ring(8, 8, 144, 488, '#F4E3B8', 3, r=4)
    scissors(c, 76, 82, 42, '#F4E3B8', 5)
    c.text('理发', 76, 244, 104, 'song', '#F4E3B8', vert=True, sp=12)
    c.line([(36, 372), (116, 372)], '#F4E3B8', 3)
    c.text('剪·洗·烫', 76, 402, 24, 'kai', '#F4E3B8')
    c.text('2F', 76, 446, 36, 'songm', '#F4E3B8')


@_v('v_dental', text='齿科 3F')
def _(c):
    c.grad(0, 0, 152, 496, '#FFFFFF', '#CFEAF9')
    tooth(c, 76, 86, 54, '#FFFFFF', '#4FA7DB')
    c.text('齿科', 76, 266, 104, 'heim', '#2A7FB8', vert=True, sp=10)
    c.rect(24, 398, 128, 470, '#4FA7DB', r=36)
    c.text('3F', 76, 434, 46, 'fredoka', '#FFFFFF')


@_v('v_hotel', text='旅馆 INN')
def _(c):
    c.grad(0, 0, 152, 496, '#26386E', '#141E44')
    moon(c, 70, 76, 38, '#F4D67E', '#223264')
    c.star(112, 54, 12, '#F4D67E')
    c.text('旅馆', 76, 254, 112, 'song', '#FBE7B6', vert=True, sp=8)
    c.text('INN', 76, 420, 48, 'songm', '#E3B552', sp=4)
    c.line([(24, 380), (128, 380)], '#E3B552', 2).line([(24, 462), (128, 462)], '#E3B552', 2)


@_v('v_board', text='桌游 六面')
def _(c):
    c.rect(0, 0, 152, 496, '#F26B4E')
    c.poly([(76, 24), (128, 50), (76, 76), (24, 50)], '#FFFFFF')
    c.poly([(24, 54), (74, 80), (74, 140), (24, 114)], '#FFE3D8')
    c.poly([(128, 54), (78, 80), (78, 140), (128, 114)], '#FFD0BF')
    c.ell(76, 50, 9, '#E8352E', ry=5)
    for x, y in ((38, 80), (50, 100), (62, 120)):
        c.ell(x, y, 5, '#2A2D3A')
    for x, y in ((92, 96), (116, 84), (92, 122), (116, 110)):
        c.ell(x, y, 5, '#2A2D3A')
    c.text('桌游', 76, 264, 106, 'kuaile', '#FFFFFF', vert=True, sp=4)
    c.text('六面', 76, 408, 40, 'kuaile', '#FFE9A8')
    c.text('BOARD GAME', 76, 456, 17, 'fredoka', '#FFFFFF')


@_v('v_yoga', text='瑜伽')
def _(c):
    c.grad(0, 0, 152, 496, '#F7EDFB', '#D7C4EE')
    for i in range(5):
        t = math.radians(-160 + 35 * i)
        c.poly([(76, 128), (76 + 60 * math.cos(t - .22), 128 + 60 * math.sin(t - .22)), (76 + 92 * math.cos(t), 128 + 92 * math.sin(t)), (76 + 60 * math.cos(t + .22), 128 + 60 * math.sin(t + .22))], mix('#B08BDC', '#F6A7C1', i / 4), .9)
    c.text('瑜伽', 76, 266, 98, 'xiaowei', '#6A4C9C', vert=True, sp=14)
    c.text('YOGA', 76, 412, 34, 'songm', '#8E6CC4', sp=4)
    c.text('4F', 76, 456, 28, 'songm', '#8E6CC4')


@_v('v_study', text='自习室 安静')
def _(c):
    c.rect(0, 0, 152, 496, '#F4F1E6')
    c.rect(0, 0, 152, 20, '#3D7DD0').rect(0, 476, 152, 496, '#3D7DD0')
    c.poly([(52, 44), (100, 44), (118, 96), (34, 96)], '#F2B632')
    c.rect(70, 96, 82, 122, '#2A2D3A')
    c.rect(48, 120, 104, 130, '#2A2D3A', r=4)
    c.text('自习室', 76, 262, 92, 'heim', '#2A3C5E', vert=True, sp=-4, fit=250)
    c.text('嘘——', 76, 424, 38, 'kai', '#3D7DD0')


@_v('v_izakaya', text='居酒屋 灯未熄')
def _(c):
    c.rect(0, 0, 152, 496, '#C73A2C')
    c.rect(0, 0, 152, 34, '#2A1A16').rect(0, 462, 152, 496, '#2A1A16')
    for y in range(50, 460, 26):
        c.line([(0, y), (152, y)], '#A82C20', 3, a=.7)
    c.text('居酒屋', 76, 226, 118, 'mashan', '#FFF1CE', vert=True, sp=0, fit=350)
    c.text('灯未熄', 76, 436, 34, 'kai', '#FFE09A')


@_v('v_gym', text='举铁健身 5F')
def _(c):
    c.rect(0, 0, 152, 496, '#23262F')
    c.poly([(0, 0), (152, 0), (152, 90), (0, 150)], '#C8F03C')
    c.rect(26, 54, 126, 66, '#23262F').rect(34, 36, 48, 84, '#23262F', r=4).rect(104, 36, 118, 84, '#23262F', r=4).rect(20, 44, 30, 76, '#23262F', r=3).rect(122, 44, 132, 76, '#23262F', r=3)
    c.text('举铁', 76, 244, 104, 'dyh', '#C8F03C', vert=True, sp=-2)
    c.text('健身', 76, 380, 48, 'dyh', '#FFFFFF')
    c.text('5F', 76, 446, 48, 'bungee', '#C8F03C')


@_v('v_record', text='唱片')
def _(c):
    c.rect(0, 0, 152, 496, '#1D1A22')
    for i, col in enumerate(('#E9583E', '#F39A3C', '#F6CF5B')):
        c.rect(0, 150 + i * 13, 152, 160 + i * 13, col)
    vinyl(c, 76, 76, 60, '#F39A3C', '#0B0A0E')
    c.text('唱片', 76, 314, 110, 'huangyou', '#FBEBCB', vert=True, sp=4)
    c.text('买·卖', 76, 460, 32, 'huangyou', '#F39A3C')


# ———————————————————————————— 小灯箱 ————————————————————————————
@sign('sign2', 'b_24', 120, 120, '#E8352E', text='24')
def _(c):
    c.ell(60, 60, 54, '#FFE14D')
    c.text('24', 60, 52, 58, 'fredoka', '#E8352E')
    c.text('小时', 60, 92, 24, 'heib', '#E8352E')


@sign('sign2', 'b_cross', 120, 120, '#FFFFFF')
def _(c):
    c.rect(42, 10, 78, 110, '#19B57A', r=5).rect(10, 42, 110, 78, '#19B57A', r=5)
    c.rect(50, 18, 70, 102, '#7CE6B8', r=4).rect(18, 50, 102, 70, '#7CE6B8', r=4)


@sign('sign2', 'b_star', 120, 120, '#CDBCEB')
def _(c):
    c.rect(0, 0, 120, 120, '#E4D9F7')
    c.star(60, 64, 48, '#FFFFFF', 5, .5)
    c.star(60, 64, 40, '#B7A0E0', 5, .5)
    c.star(60, 64, 22, '#FFFFFF', 5, .5)


@sign('sign2', 'b_book', 120, 120, '#FBF0D6', text='书')
def _(c):
    c.ell(60, 60, 56, '#4A3027').ell(60, 60, 50, '#FBF0D6')
    c.text('书', 60, 60, 76, 'song', '#4A3027')


@sign('sign2', 'b_wifi', 120, 120, '#3FBF7F')
def _(c):
    c.rect(0, 0, 120, 120, '#3FBF7F')
    for i, r in enumerate((16, 32, 48)):
        c.arc(60, 88, r, 225, 315, '#FFFFFF', 10)
    c.ell(60, 90, 9, '#FFFFFF')


@sign('sign2', 'b_open', 160, 80, '#1F2A44', text='营业中')
def _(c):
    c.rect(0, 0, 160, 80, '#1F2A44')
    c.ring(6, 6, 154, 74, '#FF7FB0', 3, r=12)
    c.text('营业中', 80, 40, 40, 'heib', '#9FF2D0', glow='#3FBF7F', blur=4)


@sign('sign2', 'b_crepe', 120, 120, '#FFF1F5')
def _(c):
    c.ell(60, 60, 57, '#FF9DBB').ell(60, 60, 51, '#FFF7F9')
    crepe(c, 58, 64, 40)


@sign('sign2', 'b_tea', 120, 120, '#BFE3FA')
def _(c):
    c.ell(60, 60, 57, '#FFFFFF').ell(60, 60, 51, '#BFE3FA')
    cup(c, 58, 66, 34, '#FFFFFF', '#E3B98F')


@sign('sign2', 'b_flower', 120, 120, '#FFFFFF')
def _(c):
    c.ell(60, 60, 57, '#6DAE6A').ell(60, 60, 51, '#FFFFFF')
    petal5(c, 60, 60, 42, '#F6A7C1', '#F0A93C')


@sign('sign2', 'b_sushi', 120, 120, '#FFFFFF')
def _(c):
    c.ell(60, 60, 57, '#2F5F9E').ell(60, 60, 51, '#FFF8E8')
    whale(c, 64, 64, 32, '#2F5F9E', spout='#7FB5E0')


@sign('sign2', 'b_pan', 120, 120, '#FFD34E')
def _(c):
    c.ell(60, 60, 57, '#F58A1F').ell(60, 60, 51, '#FFE9A8')
    pan(c, 50, 70, 27, '#7A3E16', '#A85A24')


@sign('sign2', 'b_disc', 120, 120, '#1D1A22')
def _(c):
    c.ell(60, 60, 57, '#F6CF5B')
    vinyl(c, 60, 60, 50, '#E9583E')


@sign('sign2', 'b_waga', 120, 120, '#FFFFFF', text='樱')
def _(c):
    c.ell(60, 60, 57, '#E9789F').ell(60, 60, 51, '#FFF1F5')
    c.text('樱', 60, 60, 74, 'mashan', '#C2466F')


# ———————————————————————————— 屋顶广告 ————————————————————————————
@sign('sign2', 'bb_soda', 480, 240, '#3DBDE8', text='气泡星球 汽水')
def _(c):
    c.grad(0, 0, 480, 240, '#26A9E0', '#8FE3F2')
    for i, (x, y, r) in enumerate(((30, 200, 18), (70, 60, 10), (210, 210, 14), (440, 40, 16), (452, 190, 26), (400, 100, 8), (180, 40, 8), (250, 26, 12))):
        c.ell(x, y, r, '#FFFFFF', a=.5).ell(x, y, r, '#FFFFFF', w=2)
    c.rect(66, 66, 126, 222, '#FFFFFF', r=12)
    c.rect(66, 96, 126, 196, '#F25C8A').rect(80, 48, 112, 70, '#D5DAE4', r=4)
    c.star(96, 146, 24, '#FFE45C', 5, .5)
    c.text('气泡星球', 300, 100, 72, 'kuaile', '#FFFFFF', ow=5, oc='#1370A8', fit=280)
    c.text('喝一口 就升空', 300, 172, 34, 'kuaile', '#FFF7A8', ow=3, oc='#1370A8')


@sign('sign2', 'bb_sea', 480, 240, '#7CCBF0', text='去看海 坐两站')
def _(c):
    c.grad(0, 0, 480, 120, '#8ED4F6', '#E9F8FE')
    c.grad(0, 118, 480, 240, '#3BA5DC', '#1F78B8')
    c.ell(384, 70, 34, '#FFF3B8')
    cloud(c, 90, 58, 54, '#FFFFFF').rect(0, 114, 480, 119, '#FFFFFF', a=.8)
    whale(c, 350, 164, 66, '#2B5E9E', flip=-1, spout='#FFFFFF')
    for y, a in ((140, .5), (206, .6), (224, .5)):
        c.poly([(x, y + 4 * math.sin(x / 17)) for x in range(0, 481, 6)] + [(x, y + 5 + 4 * math.sin(x / 17)) for x in range(480, -1, -6)], '#FFFFFF', a)
    c.text('去看海', 148, 158, 84, 'zhimang', '#FFFFFF', sp=2, sh=(2, 3), shc='#154F86')
    c.text('镜原站出发 坐两站', 150, 216, 24, 'heib', '#FFFFFF')


@sign('sign2', 'bb_school', 480, 240, '#FFFFFF', text='共生计划 第一期')
def _(c):
    c.rect(0, 0, 480, 240, '#F7FAFF')
    for i in range(0, 481, 24):
        c.line([(i, 0), (i, 240)], '#DCE8F6', 1)
    for j in range(0, 241, 24):
        c.line([(0, j), (480, j)], '#DCE8F6', 1)
    c.rect(0, 0, 480, 44, '#3FBF7F')
    c.text('潜川学园 × 镜原市', 240, 22, 26, 'heib', '#FFFFFF', sp=3)
    c.text('共生计划', 240, 108, 88, 'hei', '#24375F', sp=6)
    c.text('第一期 · 新同学已入学', 262, 176, 30, 'heib', '#3FBF7F')
    petal5(c, 56, 200, 26, '#F6A7C1', '#E2557F')
    petal5(c, 452, 66, 16, '#F6A7C1', '#E2557F')
    c.rect(300, 206, 452, 230, '#24375F', r=12)
    c.text('详情问市役所', 376, 218, 16, 'heib', '#FFFFFF')


@sign('sign2', 'bb_beauty', 480, 240, '#FFD5DF', text='眨眼睫毛膏')
def _(c):
    c.grad(0, 0, 480, 240, '#FFE8EE', '#FF9FBC')
    c.ell(120, 126, 92, '#FFFFFF', ry=62)
    c.ell(120, 126, 50, '#5AA7E0').ell(120, 126, 28, '#1F2A44').ell(136, 108, 14, '#FFFFFF')
    c.arc(120, 150, 112, 215, 325, '#3A2230', 12)
    for i in range(7):
        t = math.radians(218 + 17 * i)
        c.line([(120 + 112 * math.cos(t), 150 + 112 * math.sin(t)), (120 + 142 * math.cos(t - .06 + .02 * i), 150 + 142 * math.sin(t - .06 + .02 * i))], '#3A2230', 7)
    c.text('眨眼', 350, 92, 100, 'xiaowei', '#FFFFFF', ow=4, oc='#D8406E')
    c.text('睫毛膏', 350, 172, 50, 'xiaowei', '#B02A5A', sp=6)
    c.star(440, 40, 16, '#FFFFFF').star(262, 210, 11, '#FFFFFF')


# ———————————————————————————— 不发光：木牌 ————————————————————————————
def _wood(c, base='#A9744A', dark='#8A5A38'):
    c.rect(0, 0, c.w, c.h, base)
    n = 4
    for i in range(n):
        y = c.h * i / n
        c.rect(0, y, c.w, y + c.h / n - 2, mix(base, '#FFFFFF', .05 * ((i * 5) % 3)))
        c.line([(0, y), (c.w, y)], dark, 2)
        c.line([(c.w * .1 * (i + 1), y + 10), (c.w * (.45 + .1 * i), y + 13)], dark, 1.4, a=.45)
        c.line([(c.w * (.5 + .06 * i), y + 17), (c.w * (.9 - .04 * i), y + 15)], dark, 1.2, a=.4)


@sign('paint', 'w_waga', 608, 116, '#EAC9A4', text='樱饼屋 和菓子')
def _(c):
    _wood(c, '#EBCBA6', '#C79A6E')
    c.text('樱饼屋', 300, 56, 92, 'mashan', '#B23A62', sp=16)
    for x, r in ((60, 32), (540, 32)):
        petal5(c, x, 58, r, '#F6A7C1', '#E2557F')
    c.text('点心', 470, 60, 26, 'kai', '#7A4B2E', vert=True)


@sign('paint', 'w_station', 608, 116, '#FFD85C', text='一支笔文具店')
def _(c):
    c.rect(0, 0, 608, 116, '#8CC9BE')
    c.rect(0, 20, 470, 96, '#FFCF45')
    c.rect(0, 20, 470, 42, '#FFDF7E').rect(0, 76, 470, 96, '#EDB52C')
    c.poly([(470, 20), (570, 58), (470, 96)], '#F6DDB4')
    c.poly([(538, 46), (570, 58), (538, 70)], '#3A3A44')
    c.rect(0, 20, 34, 96, '#F28CA8').rect(34, 20, 48, 96, '#D5DAE4')
    c.text('一支笔文具店', 260, 59, 58, 'heib', '#5A3A14', fit=390)


@sign('paint', 'w_clock', 608, 116, '#2D4A3E', text='准点钟表店')
def _(c):
    c.rect(0, 0, 608, 116, '#2D4A3E')
    c.ring(7, 7, 601, 109, '#D9B45C', 3, r=2)
    clock(c, 66, 58, 42, '#D9B45C')
    c.text('准点钟表店', 340, 58, 70, 'song', '#F0D68E', sp=8, fit=430)


@sign('paint', 'w_fabric', 608, 116, '#F7EFE2', text='针脚布料店')
def _(c):
    c.rect(0, 0, 608, 116, '#E9D9C0')
    c.stripes(0, 0, 608, 116, '#DFCBAC', 8, 2)
    c.rect(14, 12, 594, 104, '#FBF6EC', r=6)
    for i in range(29):
        c.line([(26 + i * 20, 20), (36 + i * 20, 20)], '#C4553F', 2.5).line([(26 + i * 20, 96), (36 + i * 20, 96)], '#C4553F', 2.5)
    for x, col in ((66, '#5E95D6'), (546, '#E7879E')):
        c.ell(x, 58, 26, col).ell(x, 58, 19, mix(col, '#FFFFFF', .3))
        for dx, dy in ((-6, -6), (6, -6), (-6, 6), (6, 6)):
            c.ell(x + dx, 58 + dy, 3, '#4A3A34')
    c.text('针脚布料店', 306, 58, 62, 'kai', '#4A3A34', sp=6, fit=400)


@sign('paint', 'w_tea', 608, 116, '#6B4B34', text='一叶茶铺')
def _(c):
    _wood(c, '#6E4D36', '#523624')
    c.poly([(70, 96), (40, 62), (54, 26), (92, 18), (104, 54)], '#8FBF6A', smooth=True)
    c.line([(68, 100), (88, 34)], '#4F7F3A', 3)
    c.text('一叶茶铺', 330, 58, 86, 'zhimang', '#F3E6C8', sp=22)


# ———————————————————————————— 不发光：布帘、吊旗、道旗 ————————————————————————————
@sign('paint', 'n_sushi', 384, 112, '#26407A', text='鲸寿司')
def _(c):
    c.grad(0, 0, 384, 112, '#2C4A8C', '#213867')
    for i, ch in enumerate('鲸寿司'):
        c.ell(64 + i * 128, 58, 42, '#F7F1E0')
        c.text(ch, 64 + i * 128, 58, 60, 'mashan', '#26407A')


@sign('paint', 'n_gyu', 320, 104, '#B53A22', text='牛 饭')
def _(c):
    c.grad(0, 0, 320, 104, '#C2452B', '#9E2F1C')
    c.text('牛', 80, 54, 78, 'mashan', '#FFF1D0')
    c.text('饭', 240, 54, 78, 'mashan', '#FFF1D0')
    c.line([(0, 98), (320, 98)], '#FFC53A', 4)


@sign('paint', 'n_waga', 320, 104, '#F6B7CB', text='樱 饼')
def _(c):
    c.grad(0, 0, 320, 104, '#F9C6D6', '#EE98B4')
    petal5(c, 80, 54, 40, '#FFFFFF', '#E2557F')
    c.text('樱', 80, 54, 40, 'mashan', '#C2466F')
    petal5(c, 240, 54, 40, '#FFFFFF', '#E2557F')
    c.text('饼', 240, 54, 40, 'mashan', '#C2466F')


@sign('paint', 'n_udon', 320, 104, '#EDE4D0', text='乌冬')
def _(c):
    c.rect(0, 0, 320, 104, '#F1E9D8')
    c.text('乌', 80, 50, 76, 'mashan', '#26407A').text('冬', 240, 50, 76, 'mashan', '#26407A')
    c.rect(0, 92, 320, 104, '#26407A')


@sign('paint', 'n_izakaya', 384, 104, '#3A2A2A', text='居酒屋')
def _(c):
    c.rect(0, 0, 384, 104, '#4A2F3A')
    for i, ch in enumerate('居酒屋'):
        c.text(ch, 64 + i * 128, 52, 72, 'mashan', '#F6D79A')
    c.rect(0, 0, 384, 6, '#2A1A20')


def _banner(key, text, bg):
    return sign('paint', key, 136, 232, bg, text)


@_banner('ban_sakura', '樱花祭 4.5–4.12', '#F6B7CB')
def _(c):
    c.grad(0, 0, 136, 232, '#F9C3D4', '#EE8FB0')
    for i, (x, y, r) in enumerate(((26, 28, 20), (112, 60, 16), (18, 150, 13), (118, 176, 20), (68, 14, 9))):
        petal5(c, x, y, r, '#FFFFFF', '#E2557F', rot=30 * i, a=.95)
    c.text('樱花祭', 68, 112, 56, 'mashan', '#FFFFFF', vert=True, sp=2, ow=3, oc='#C2466F', fit=164)
    c.text('4.5–4.12', 68, 214, 20, 'fredoka', '#FFFFFF')


@_banner('ban_street', '站前商店街', '#6DB8EC')
def _(c):
    c.grad(0, 0, 136, 232, '#8CCBF3', '#4FA3E0')
    c.poly([(0, 232), (0, 196), (34, 184), (68, 196), (102, 184), (136, 196), (136, 232)], '#FFFFFF', .9)
    c.text('站前', 46, 62, 44, 'hei', '#FFFFFF', vert=True)
    c.text('商店街', 92, 96, 48, 'hei', '#FFFFFF', vert=True, sp=-2)
    c.text('镜原', 68, 214, 24, 'heib', '#2A74B4', sp=4)


@_banner('ban_spring', '春', '#FFF4DE')
def _(c):
    c.rect(0, 0, 136, 232, '#FFF6E4')
    c.ell(68, 92, 54, '#E8513E')
    c.text('春', 68, 92, 84, 'mashan', '#FFF6E4')
    c.text('逛街要慢', 68, 174, 26, 'kai', '#8A4A33')
    c.rect(0, 208, 136, 232, '#3FBF7F')


@_banner('ban_wel', '欢迎光临', '#3FBF7F')
def _(c):
    c.grad(0, 0, 136, 232, '#6FD6A2', '#33A76D')
    c.text('欢迎', 68, 62, 52, 'kuaile', '#FFFFFF')
    c.text('光临', 68, 116, 52, 'kuaile', '#FFF3A8')
    whale(c, 70, 176, 34, '#FFFFFF', '#D5F5E5')


def _nobori(key, text, bg):
    return sign('paint', key, 88, 288, bg, text)


@_nobori('fl_onigiri', '新品饭团', '#1E9E62')
def _(c):
    c.grad(0, 0, 88, 288, '#2FB676', '#17834F')
    c.poly([(44, 14), (74, 62), (14, 62)], '#FFFFFF', smooth=True)
    c.rect(32, 44, 56, 66, '#26302C')
    c.text('新品', 44, 104, 34, 'heib', '#FFF3A8', vert=True)
    c.text('饭团', 44, 206, 62, 'hei', '#FFFFFF', vert=True, sp=4)


@_nobori('fl_sale', '春季特惠', '#F25C54')
def _(c):
    c.rect(0, 0, 88, 288, '#F25C54')
    c.rect(0, 0, 88, 14, '#FFE14D').rect(0, 274, 88, 288, '#FFE14D')
    c.text('春季特惠', 44, 144, 66, 'hei', '#FFFFFF', vert=True, fit=238)


@_nobori('fl_flower', '今日花束', '#F6A7C1')
def _(c):
    c.grad(0, 0, 88, 288, '#FBD0DD', '#F29DB9')
    petal5(c, 44, 40, 26, '#FFFFFF', '#E2557F')
    c.text('今日花束', 44, 172, 54, 'xiaowei', '#8A2F54', vert=True, sp=2, fit=206)


@_nobori('fl_phone', '满格套餐', '#4FB0F2')
def _(c):
    c.grad(0, 0, 88, 288, '#6FC4F7', '#2B8FDC')
    bars(c, 16, 52, 28, ['#FFFFFF'])
    c.text('满格套餐', 44, 170, 58, 'dyh', '#FFFFFF', vert=True, fit=212)


@_nobori('fl_tako', '章鱼烧', '#E03A30')
def _(c):
    c.rect(0, 0, 88, 288, '#E03A30')
    octopus(c, 44, 42, 30, '#FFB65C')
    c.text('章鱼烧', 44, 182, 66, 'mashan', '#FFFFFF', vert=True, sp=2, fit=200)


# ———————————————————————————— 不发光：立牌、菜单 ————————————————————————————
def _aboard(key, text, bg='#33413B'):
    return sign('paint', key, 144, 216, bg, text)


def _chalk(c, frame='#B07A4A', board='#34443D'):
    c.rect(0, 0, c.w, c.h, frame)
    c.rect(9, 9, c.w - 9, c.h - 9, board)
    c.line([(20, 170), (90, 24)], '#FFFFFF', 22, a=.05).line([(70, 190), (126, 70)], '#FFFFFF', 14, a=.05)


@_aboard('ab_lunch', '今日套餐 牛肉饭+味噌汤 22元')
def _(c):
    _chalk(c)
    c.text('今日套餐', 72, 32, 27, 'longcang', '#FFE9A8')
    bowl(c, 72, 88, 32, '#F2F0E6', '#C98A5A', '#F2F0E6')
    c.text('牛肉饭＋汤', 72, 142, 20, 'longcang', '#FFFFFF')
    c.text('22元', 72, 178, 36, 'longcang', '#FF9DB0')


@_aboard('ab_book', '今日断在第几章？')
def _(c):
    _chalk(c, '#5A3D31', '#FBF0D6')
    c.text('今天断在', 72, 36, 24, 'kai', '#5A3D31')
    c.text('第几章？', 72, 66, 26, 'kai', '#B2483A')
    book(c, 72, 118, 34, '#FFFFFF', '#8A5A38')
    c.text('旧书三本十元', 72, 178, 18, 'kai', '#5A3D31')


@_aboard('ab_cut', '剪发价目')
def _(c):
    _chalk(c, '#2E5A4E', '#FBF6E6')
    c.text('价目', 72, 34, 32, 'song', '#2E5A4E')
    for i, (n, p) in enumerate((('剪发', '35'), ('洗剪吹', '48'), ('烫发', '180'), ('修面', '20'))):
        c.text(n, 20, 74 + i * 32, 17, 'heib', '#3A3A44', 'lm').text(p + '元', 124, 74 + i * 32, 17, 'heib', '#D8433D', 'rm')
        c.line([(24, 88 + i * 32), (120, 88 + i * 32)], '#D9D2BC', 1)


@_aboard('ab_tea', '第二杯半价')
def _(c):
    _chalk(c, '#F28CB0', '#FFFFFF')
    c.text('第二杯', 72, 38, 34, 'kuaile', '#4F9BD9')
    c.text('半价', 72, 78, 44, 'kuaile', '#E8648F')
    cup(c, 52, 148, 26, '#EAF6FF', '#E3B98F')
    cup(c, 94, 148, 26, '#EAF6FF', '#F48FB1', '#4F9BD9')


@_aboard('ab_manga', '漫画随便看')
def _(c):
    _chalk(c, '#2A2A33', '#FFF35E')
    c.text('漫画', 72, 40, 46, 'dyh', '#2A2A33')
    c.text('随便看', 72, 86, 36, 'dyh', '#E8352E')
    c.text('饮料畅饮', 72, 124, 22, 'heib', '#2A2A33')
    c.text('1小时 15元', 72, 154, 20, 'heib', '#2A2A33')
    c.poly([(48, 194), (72, 172), (96, 194), (82, 194), (82, 204), (62, 204), (62, 194)], '#E8352E')


@_aboard('ab_ktv', '白天场半价')
def _(c):
    _chalk(c, '#FFE45C', '#4A1E8A')
    mic(c, 66, 52, 30, '#FFE9A8', '#C72C8E')
    c.text('白天场', 72, 112, 32, 'heib', '#FFFFFF')
    c.text('半价', 72, 160, 46, 'hei', '#FFE45C')


@_aboard('ab_sale', '全场特价')
def _(c):
    _chalk(c, '#FFFFFF', '#F58A1F')
    c.text('锅', 48, 60, 56, 'kuaile', '#FFFFFF', rot=8).text('盖', 98, 66, 48, 'kuaile', '#FFE9A8', rot=-8)
    c.text('免费配', 72, 118, 32, 'kuaile', '#FFFFFF')
    pot(c, 72, 164, 26, '#E2524A', '#FFE9C9')


@_aboard('ab_px', '今日限定机台')
def _(c):
    _chalk(c, '#FF3FA4', '#15102F')
    bitmap(c, GHOST, 48, 28, 6, '#35DDEB')
    c.text('抓到算你的', 72, 110, 23, 'heib', '#FFE45C', fit=118)
    c.text('抓不到', 72, 146, 24, 'heib', '#FFFFFF')
    c.text('再来一次', 72, 178, 24, 'heib', '#FF8CCB')


# ———————————————————————————— 不发光：海报 ————————————————————————————
def _poster(key, text, bg='#FFFFFF'):
    return sign('paint', key, 136, 192, bg, text)


@_poster('p_cat', '寻猫启事')
def _(c):
    c.rect(0, 0, 136, 192, '#FFFDF4')
    c.text('寻猫', 68, 26, 34, 'hei', '#E2322F')
    c.rect(24, 48, 112, 126, '#CFE3F2')
    cat(c, 66, 82, 20, '#4A4A58', '#F2C94C')
    c.text('黑猫 · 叫豆包', 68, 140, 15, 'heib', '#33343F')
    c.text('常在后巷出没', 68, 160, 15, 'heib', '#33343F')
    for i in range(6):
        c.line([(i * 23 + 11, 172), (i * 23 + 11, 192)], '#C9C6BC', 1)


@_poster('p_live', '今夜开唱')
def _(c):
    c.grad(0, 0, 136, 192, '#2B2168', '#E0488E')
    c.ell(68, 118, 44, '#FFE45C')
    c.poly([(48, 176), (52, 110), (60, 92), (76, 92), (84, 110), (88, 176)], '#1B1440')
    c.ell(68, 80, 13, '#1B1440').line([(84, 112), (98, 92)], '#1B1440', 6)
    c.text('今夜开唱', 68, 28, 29, 'hei', '#FFFFFF')
    c.text('广场舞台 19:00', 68, 184, 13, 'heib', '#FFFFFF')


@_poster('p_plan', '共生计划志愿者招募')
def _(c):
    c.rect(0, 0, 136, 192, '#EAF8F0')
    c.rect(0, 0, 136, 40, '#3FBF7F')
    c.text('共生计划', 68, 20, 25, 'heib', '#FFFFFF')
    c.ell(48, 88, 24, '#F6C6D6').ell(88, 88, 24, '#9CC8EE').ell(68, 116, 24, '#BFE5D3')
    c.text('志愿者招募', 68, 156, 20, 'heib', '#24375F')
    c.text('潜川学园学生会', 68, 176, 12, 'heib', '#3FBF7F')


@_poster('p_fes', '春日祭')
def _(c):
    c.grad(0, 0, 136, 192, '#BFE3FA', '#FBD3E3')
    for i, (x, y, r) in enumerate(((24, 30, 18), (112, 48, 22), (20, 150, 22), (110, 160, 16))):
        petal5(c, x, y, r, '#FFFFFF', '#E2557F', rot=40 * i)
    c.text('春日祭', 68, 96, 50, 'mashan', '#C2466F', vert=True)
    c.text('4.12 夜', 68, 180, 16, 'heib', '#24375F')


@_poster('p_job', '招聘 会笑就行')
def _(c):
    c.rect(0, 0, 136, 192, '#FFE14D')
    c.text('招聘', 68, 40, 50, 'hei', '#E2322F')
    c.rect(12, 74, 124, 148, '#FFFFFF', r=6)
    c.text('会笑就行', 68, 94, 22, 'heib', '#33343F')
    c.text('AI 也欢迎', 68, 126, 20, 'heib', '#33343F')
    c.text('进店问店长', 68, 170, 17, 'heib', '#33343F')


@_poster('p_noise', '小心噪声')
def _(c):
    c.rect(0, 0, 136, 192, '#F2A52B')
    c.poly([(68, 22), (124, 112), (12, 112)], '#2A2D3A')
    c.poly([(68, 36), (112, 105), (24, 105)], '#FFD84A')
    c.text('!', 68, 78, 50, 'hei', '#2A2D3A')
    c.text('夜间有异响', 68, 136, 20, 'heib', '#2A2D3A')
    c.text('请绕行后巷', 68, 164, 20, 'heib', '#2A2D3A')


@_poster('p_moon', '月亮快闪')
def _(c):
    c.grad(0, 0, 136, 192, '#141A3C', '#4A4A9A')
    c.ell(68, 84, 42, '#F9E7A8').ell(56, 72, 8, '#EFD587').ell(84, 96, 11, '#EFD587')
    c.text('月亮快闪店', 68, 150, 22, 'xiaowei', '#FFFFFF')
    c.text('只开到日出', 68, 174, 14, 'heib', '#C9CCF0')
    for x, y in ((18, 24), (114, 30), (110, 136), (20, 130)):
        c.star(x, y, 6, '#FFFFFF')


@_poster('p_movie', '缓存海 上映中')
def _(c):
    c.grad(0, 0, 136, 192, '#0E2A52', '#1F7FA8')
    whale(c, 70, 92, 48, '#7FC4EA', '#DFF4FF')
    for y in (128, 140):
        c.poly([(x, y + 3 * math.sin(x / 9)) for x in range(0, 137, 4)] + [(136, 192), (0, 192)], '#0B2144', .6)
    c.text('深渊之鲸', 68, 30, 28, 'song', '#FFFFFF')
    c.text('全国上映中', 68, 172, 16, 'heib', '#FFE14D')


# ———————————————————————————— 涂鸦和墙画 ————————————————————————————
@sign('paint', 'graf_shutter', 448, 304, '#C5CEDA', text='别回头 前面有光')
def _(c):
    for j in range(0, 304, 19):
        c.rect(0, j, 448, j + 13, '#CBD4DF').rect(0, j + 13, 448, j + 17, '#A9B4C4').rect(0, j + 17, 448, j + 19, '#E3E9F0')
    c.poly([(30, 210), (60, 90), (150, 60), (240, 96), (330, 50), (420, 100), (414, 214), (300, 250), (160, 236)], '#5AC8E8', .92, smooth=True)
    c.poly([(48, 202), (74, 104), (152, 78), (240, 114), (328, 70), (402, 112), (396, 202), (298, 232), (162, 220)], '#FF6FAE', .92, smooth=True)
    c.text('前面有光', 224, 152, 86, 'kuaile', '#FFFFFF', ow=8, oc='#2A2D5A', rot=5, sh=(5, 6), shc='#2A2D5A')
    c.star(388, 62, 26, '#FFE45C', 5, .5).star(52, 244, 18, '#FFE45C', 5, .5)
    for x, y, h in ((110, 226, 40), (190, 230, 26), (300, 232, 46), (350, 220, 22)):
        c.line([(x, y), (x, y + h)], '#FF6FAE', 6)


@sign('paint', 'mural', 640, 400, '#8FCBEA', text='捷径在心里 (后巷尽头的墙画)')
def _(c):
    c.grad(0, 0, 640, 400, '#5E7FD0', '#F6B0C6')
    c.ell(470, 150, 92, '#FFF0B8').ell(470, 150, 78, '#FFF8DC')
    for x, y, s in ((90, 90, 56), (300, 60, 44), (590, 250, 60)):
        cloud(c, x, y, s, '#FFFFFF', .85)
    c.poly([(0, 400), (0, 300), (70, 300), (70, 262), (130, 262), (130, 310), (210, 310), (210, 240), (270, 240), (270, 320), (400, 320), (400, 280), (470, 280), (470, 330), (560, 330), (560, 296), (640, 296), (640, 400)], '#3A4A86')
    for i in range(18):
        x, y = 12 + (i * 73) % 620, 336 + (i * 29) % 50
        c.rect(x, y, x + 12, y + 14, '#FFE08A')
    cat(c, 238, 168, 62, '#2A2D42', '#F9D65C')
    c.arc(238, 140, 62, 195, 345, '#FF6FAE', 12)
    for d in (-1, 1):
        c.rect(238 + d * 62 - 13, 132, 238 + d * 62 + 13, 184, '#FF6FAE', r=9)
    c.text('捷径', 494, 128, 58, 'longcang', '#3A4A86')
    c.text('在心里', 494, 184, 48, 'longcang', '#3A4A86')
    for i, (x, y) in enumerate(((60, 210), (360, 130), (400, 240), (150, 60), (560, 60))):
        petal5(c, x, y, 13, '#FFFFFF', '#E2557F', rot=31 * i)


@sign('paint', 'graf_tag', 304, 176, '#E6D9C4', text='CACHE ME')
def _(c):
    c.rect(0, 0, 304, 176, '#D9CDB8')
    for j in range(4):
        c.line([(0, j * 44), (304, j * 44)], '#C7B99F', 2)
        for i in range(5):
            c.line([(i * 76 + (j % 2) * 38, j * 44), (i * 76 + (j % 2) * 38, j * 44 + 44)], '#C7B99F', 2)
    c.text('CACHE', 146, 66, 64, 'bungee', '#3FBF7F', ow=6, oc='#24375F', rot=6, sh=(5, 5), shc='#24375F')
    c.text('ME', 214, 132, 60, 'bungee', '#FFD34E', ow=6, oc='#24375F', rot=6, sh=(5, 5), shc='#24375F')
    paw(c, 62, 128, 28, '#F28CB0')


# ———————————————————————————— 横街的竖招、窗口菜单、导览图 ————————————————————————————
@_v('v_wash', text='自助洗衣 24H')
def _(c):
    c.grad(0, 0, 152, 496, '#8FD3F4', '#2F7FCB')
    for x, y, r in ((30, 52, 22), (112, 34, 15), (126, 92, 24), (22, 128, 11), (130, 330, 13), (22, 350, 17), (120, 376, 9)):
        c.ell(x, y, r, '#FFFFFF', a=.38).ell(x - r * .32, y - r * .36, r * .22, '#FFFFFF')
    c.text('洗衣', 76, 226, 112, 'huangyou', '#FFFFFF', vert=True, ow=5, oc='#1F5FA8')
    c.rect(16, 396, 136, 480, '#FFFFFF', r=16).text('自助', 76, 418, 32, 'heib', '#2C6FC4').text('24H', 76, 455, 38, 'bungee', '#2C6FC4')


@_v('v_udon', text='乌冬 手打')
def _(c):
    c.rect(0, 0, 152, 496, '#1F3A6E').ring(8, 8, 144, 488, '#F4E3C1', 3, r=4)
    bowl(c, 76, 76, 46, '#B5332E', '#FBF3E0')
    for i in range(4):
        c.line([(46 + i * 18, 60), (52 + i * 16, 44), (44 + i * 20, 30)], '#FFFFFF', 4, smooth=True, a=.85)
    c.text('乌冬', 76, 256, 118, 'song', '#FFFFFF', vert=True)
    c.ell(76, 424, 40, '#D8433D').text('手打', 76, 424, 32, 'kai', '#FFFFFF')


@_v('v_chick', text='炸鸡 现炸')
def _(c):
    c.rect(0, 0, 152, 496, '#FFD34E')
    c.stripes(0, 396, 152, 496, '#F7A440', 26, slant=40)
    drumstick(c, 78, 74, 52, '#D97A2B')
    c.text('炸鸡', 76, 252, 116, 'huangyou', '#E2322F', vert=True, ow=6, oc='#FFFFFF')
    c.rect(14, 410, 138, 474, '#E2322F', r=12).text('现炸', 76, 442, 46, 'heib', '#FFFFFF')


@_v('v_music', text='乐器 修琴')
def _(c):
    c.rect(0, 0, 152, 496, '#1F4A3E').ring(7, 7, 145, 489, '#E3B552', 4, r=10)
    guitar(c, 68, 94, 50, '#E08A3C', '#8A4A2A')
    c.text('乐器', 76, 272, 104, 'song', '#F6DC9A', vert=True)
    c.rect(20, 412, 132, 468, '#E3B552', r=8).text('修琴', 76, 440, 38, 'kai', '#1F4A3E')


@sign('sign2', 'menu_tako', 152, 300, '#FFF3DC', text='丸子君菜单 原味12 明太子15 葱花14')
def _(c):
    c.rect(0, 0, 152, 44, '#D8332B').text('丸子君', 76, 22, 30, 'huangyou', '#FFFFFF')
    for i, (n, p, col) in enumerate((('原味', '12', '#8A4A24'), ('明太子', '15', '#E8837A'), ('葱花', '14', '#6FAE4E'))):
        y = 78 + i * 82
        c.poly([(14, y + 4), (138, y + 4), (126, y + 16), (26, y + 16)], '#D9B27A')
        for j in range(4):
            c.ell(34 + j * 28, y - 4, 13, '#C9822B').ell(34 + j * 28, y - 9, 10, col, ry=6).ell(30 + j * 28, y - 11, 2.4, '#FFFFFF')
        c.text(n, 50, y + 34, 24, 'heib', '#4A2A1A', fit=76).text(p + '元', 118, y + 34, 22, 'heib', '#D8332B')


@sign('sign2', 'menu_chick', 152, 300, '#FFFDF3', text='咔嚓菜单 大鸡腿12 蜂蜜芥末18 香辣鸡块18 冰可乐5')
def _(c):
    c.rect(0, 0, 152, 44, '#F7A91F').text('咔嚓菜单', 76, 22, 27, 'huangyou', '#FFFFFF', ow=2, oc='#B5551A')
    for i, (n, p, col) in enumerate((('大鸡腿', '12', '#D97A2B'), ('蜂蜜芥末', '18', '#E9B23A'), ('香辣鸡块', '18', '#C9431F'), ('冰可乐', '5', '#6B3A2A'))):
        y = 74 + i * 61
        if i == 3:
            soda(c, 32, y, 20, col)
        elif i == 0:
            drumstick(c, 32, y, 20, col)
        else:
            for u, v in ((-9, 5), (8, 6), (0, -6)):
                c.ell(32 + u, y + v, 11, col, ry=9).ell(29 + u, y + v - 3, 3, '#FFFFFF', a=.6)
        c.text(n, 100, y - 9, 20, 'heib', '#4A2A1A', fit=88).text(p + ' 元', 100, y + 14, 20, 'heib', '#E2322F')
        c.line([(10, y + 30), (142, y + 30)], '#EBD9B8', 2)


@sign('sign', 'guide_map', 512, 340, '#FBF6EA', text='镜原站前商店街 导览图（各家店名、四个口子、你在这里）')
def _(c):
    c.rect(0, 0, 512, 38, '#E2608C').text('镜原站前商店街 导览图', 256, 19, 25, 'heib', '#FFFFFF')
    X, Y = (lambda x: 256 + x * 3.36), (lambda y: 190 - y * 1.92)
    c.rect(X(-73), Y(73), X(73), Y(-73), '#EFE6D2')
    for a in ((4.9, 43.5, 29, 46.5), (26, 4.3, 29, 46.5), (-36, -45, -4.9, -42), (-36, -45, -33, -4.3)):
        c.rect(X(a[0]), Y(a[3]), X(a[2]), Y(a[1]), '#FFF7D6')
    c.rect(X(-4.9), Y(73), X(4.9), Y(-73), '#FFE3B0').rect(X(-73), Y(4.3), X(73), Y(-4.3), '#FFE3B0')
    c.ell(X(0), Y(0), 47, '#F9BFD2', ry=27).ell(X(0), Y(0), 13, '#FFFFFF', ry=8)
    petal5(c, X(0), Y(0), 9, '#F07FA6', '#FFFFFF')
    pale, W, E = ('#DCE8EF', '#F1DDC6', '#E3E0F0', '#DDEBD8'), (-25, -4.9), (4.9, 25)
    main = [(W, 65, 71.9, '樱饼屋', 0), (W, 55, 65, '花时花店', 0), (W, 45, 55, '慢转唱片', 0), (W, 35, 45, '星屑饰品', '#A98BD8'), (W, 25, 35, '断章书店', '#8A5A3A'), ((-25, -11), 6, 25, '镜原药妆', 0),
            (E, 65, 71.9, '牛气牛肉饭', 0), (E, 55, 65, '可丽饼', 0), (E, 46.5, 55, '看得清眼镜', 0), (E, 35, 43.5, '鲸寿司', 0), (E, 25, 35, '锅碗瓢盆', '#F0921F'), ((11, 25.4), 6, 25, '像素乐园', '#E0348E'),
            ((-25, -11), -25, -6, '换季', '#EE7F6E'), (W, -34, -25, '剪影理发', 0), (W, -42, -34, '发条玩具', 0), (W, -54, -45, '三日咖喱', 0), (W, -63, -54, '跑起来鞋店', 0), (W, -71.9, -63, '定格照相', 0),
            ((11, 25), -25, -6, '缓存', '#1E9E62'), (E, -35, -25, '满格通讯', '#3F9BE8'), (E, -43, -35, '云朵奶茶', 0), (E, -53, -43, '麦霸', 0), (E, -62, -53, '一支笔文具', 0), (E, -71.9, -62, '海风食堂', 0)]
    side = [((29, 38), 1, '章鱼烧'), ((38, 48), 1, '旅行社'), ((48, 58), 1, '电器'), ((58, 71.9), 1, '旅馆'), ((25, 34), -1, '鲜果'), ((34, 44), -1, '炸鸡'), ((44, 54), -1, '乐器'), ((54, 71.9), -1, '信用社'),
            ((-34, -25), 1, '茶铺'), ((-44, -34), 1, '洗衣'), ((-54, -44), 1, '宠物'), ((-62, -54), 1, '乌冬'), ((-71.9, -62), 1, '钟表'), ((-33, -25), -1, '布料'), ((-45, -36), -1, '居酒屋'), ((-55, -45), -1, '瑜伽'), ((-63, -55), -1, '桌游')]
    for i, ((x0, x1), y0, y1, name, col) in enumerate(main):
        c.rect(X(x0) + 1, Y(y1) + 1, X(x1) - 1, Y(y0) - 1, col or pale[i % 4], r=2)
        c.text(name, X((x0 + x1) / 2), Y((y0 + y1) / 2), 12.5, 'heib', '#FFFFFF' if col else '#4A4258', fit=X(x1) - X(x0) - 5)
    for i, ((x0, x1), s, name) in enumerate(side):
        y0, y1 = (4.3, 17) if s > 0 else (-17, -4.3)
        c.rect(X(x0) + 1, Y(y1) + 1, X(x1) - 1, Y(y0) - 1, pale[(i + 1) % 4], r=2).text(name, X((x0 + x1) / 2), Y((y0 + y1) / 2), 12, 'heib', '#4A4258', fit=X(x1) - X(x0) - 3)
    for t, x, y in (('站前口', 63, 0), ('老街口', -63, 0), ('海风口', 0, -66)):
        c.text(t, X(x), Y(y), 11, 'heib', '#C4553F', fit=31)
    c.rect(X(0) - 15, Y(60), X(0) + 15, Y(42), '#E2322F', r=4).poly([(X(0) - 6, Y(60) + 1), (X(0) + 6, Y(60) + 1), (X(0), Y(67))], '#E2322F').text('你在', X(0), Y(55.4), 12, 'heib', '#FFFFFF').text('这里', X(0), Y(47.2), 12, 'heib', '#FFFFFF')
    c.text('彩色的店可以进去逛', X(49), Y(-60), 13, 'heib', '#8A5A6A').text('猫喜欢走后巷', X(-49), Y(-60), 13, 'heib', '#8A5A6A')
    cat(c, X(-49), Y(-34), 12, '#4A4258')
    c.text('镜原站在北边', X(49), Y(62), 13, 'heib', '#8A5A6A')
    c.poly([(X(-49) - 8, Y(58)), (X(-49), Y(70)), (X(-49) + 8, Y(58))], '#8A5A6A').text('北', X(-49), Y(51), 14, 'heib', '#8A5A6A')


def paint_all(only=None):
    out = {}
    for key, (atlas, w, h, bg, fn) in ALL.items():
        if only and key not in only:
            continue
        c = C(w, h, bg, ss=3)
        fn(c)
        out[key] = (atlas, c.done(SMALL.get(key, 1.)))
    return out
