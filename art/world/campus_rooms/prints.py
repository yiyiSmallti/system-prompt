"""五间房里所有带字的东西：黑板、白板、布告、海报、名牌、标签。每件一个小函数，画在 Art 上。"""
import math, random
import numpy as np
from PIL import Image, ImageDraw
from spec import *
from paint import Art, fbm, font, pnoise, step, rgb, mix, ndi

INK, SOFT, NAVY = '#333955', '#7A84A3', '#2F406A'
PINK, SKY, GREEN, LAV, ORANGE, RED, GOLD = '#F6C6D6', '#9CC8EE', '#3FBF7F', '#8E7FC8', '#F2995C', '#E0525C', '#E5BC5E'
F = {}


def reg(*names):
    def deco(fn):
        for i, n in enumerate(names):
            F[n] = (fn, i if len(names) > 1 else None)
        return fn
    return deco


def draw(room, name, w, h):
    fn, i = F.get(room + '/' + name) or F[name]
    a = Art(w, h)
    a.R = random.Random(f'{room}/{name}')
    out = fn(a) if i is None else fn(a, i)
    return out if isinstance(out, Image.Image) else a.done()


# ---------------------------------------------------------------- 小图案
def flower(a, x, y, r, col='#F9BFD2', core='#E47F9F', rot=0, edge=None):
    for i in range(5):
        t = math.radians(rot + i * 72 - 90)
        p = []
        for v, q in ((0, .10), (-.42, .45), (-.46, .74), (-.26, .98), (0, .84), (.26, .98), (.46, .74), (.42, .45)):
            p.append((x + math.cos(t + v) * r * q, y + math.sin(t + v) * r * q))
        a.poly(p, col, edge, max(.6, r * .05) if edge else 1)
    a.circle(x, y, r * .15, core)


def petals(a, n, y0=0, y1=1, cols=('#F9CBD9', '#FBDDE6', '#F4B4C8'), r=(.012, .026)):
    for _ in range(n):
        x, y, q, t = a.R.uniform(0, a.w), a.R.uniform(y0, y1) * a.h, a.R.uniform(*r) * max(a.w, a.h), a.R.uniform(0, 6.28)
        a.poly([(x + math.cos(t + v) * q * u, y + math.sin(t + v) * q * u * .8) for v, u in ((0, .7), (.4, 1), (1.4, .6), (3.14, .9), (-1.4, .6), (-.4, 1))], a.R.choice(cols))


def whale(a, x, y, s, body='#5571AE', belly='#DDE9FA', flip=1, face=True, line=None, lw=2):
    """圆滚滚的小鲸鱼，s 是半身长。"""
    f = flip
    B = [(x + f * s * math.cos(t) * (1.0 if math.cos(t) > 0 else 1.18), y - s * .62 * math.sin(t) * (1 if math.sin(t) > 0 else .86)) for t in np.linspace(0, 2 * math.pi, 40)]
    tail = [(x - f * s * 1.0, y - s * .10), (x - f * s * 1.42, y - s * .46), (x - f * s * 1.80, y - s * .92), (x - f * s * 1.50, y - s * .86), (x - f * s * 1.36, y - s * 1.10), (x - f * s * 1.22, y - s * .74), (x - f * s * .80, y - s * .36)]
    if line:
        a.line(tail, line, lw)
        a.line(B + B[:1], line, lw)
        a.arc(x + f * s * .12, y + s * .06, s * .78, 10 if f > 0 else 60, 120 if f > 0 else 170, line, lw, s * .42)
        for k in range(3):
            a.line([(x + f * s * (.10 + .2 * k), y + s * .30), (x + f * s * (.06 + .2 * k), y + s * .46)], line, lw * .8)
        a.circle(x + f * s * .55, y - s * .06, s * .05, line)
        a.arc(x + f * s * .72, y + s * .06, s * .13, 20, 160, line, lw * .8)
        return
    a.poly(tail, body)
    a.poly(B, body)
    a.poly([(x + f * s * math.cos(t) * .97, y + s * (.10 + .43 * math.sin(t))) for t in np.linspace(.0, math.pi * .92, 20)], belly)
    for k in range(4):
        a.line([(x + f * s * (.02 + .19 * k), y + s * .22), (x - f * s * (.03 - .19 * k), y + s * .42)], mix(belly, body, .35), s * .035)
    a.poly([(x + f * s * .05, y + s * .20), (x - f * s * .34, y + s * .62), (x - f * s * .22, y + s * .16)], mix(body, '#223', .16))
    if face:
        a.circle(x + f * s * .58, y - s * .06, s * .062, '#26304F')
        a.circle(x + f * s * .60, y - s * .085, s * .022, '#FFFFFF')
        a.circle(x + f * s * .48, y + s * .08, s * .07, '#F5A9BB', ry=s * .045)


def emblem(a, x, y, r, c=NAVY, bg='#FFFFFF'):
    """校徽：川字三道水，托一朵樱花。"""
    a.circle(x, y, r, c)
    a.circle(x, y, r * .90, bg)
    a.circle(x, y, r * .84, c)
    a.circle(x, y, r * .80, bg)
    flower(a, x, y - r * .26, r * .40, '#F3A9C1', '#E47F9F')
    for k, h in ((-1, .34), (0, .46), (1, .34)):
        p = [(x + r * (.30 * k + .045 * math.sin(t * 5.4)), y + r * (.20 + h * t)) for t in np.linspace(0, 1, 12)]
        a.line(p, c, r * .095)


def bowl(a, x, y, s, rice='#FFFFFF', c='#5D90D8', line=None, lw=2):
    if line:
        a.arc(x, y, s, 0, 180, line, lw, s * .8)
        a.line([(x - s, y), (x + s, y)], line, lw)
        a.arc(x, y, s * .82, 180, 360, line, lw, s * .62)
        return
    a.pie(x, y, s, 180, 360, rice)
    a.pie(x, y, s, 0, 180, c)
    a.rect(x - s * .4, y + s * .86, x + s * .4, y + s * 1.05, mix(c, INK, .25))


def table(a, x, y, w, rows, cols, rh, size=14, head=NAVY, hf='#FFFFFF', f='sans', stripe='#F2F5FB', line='#C9D0E2', align=None, body=INK):
    tot = sum(cols)
    xs = [x]
    for c in cols:
        xs.append(xs[-1] + w * c / tot)
    for r, row in enumerate(rows):
        y0 = y + r * rh
        if r == 0 and head:
            a.rect(x, y0, x + w, y0 + rh, head)
        elif stripe and r % 2 == 0:
            a.rect(x, y0, x + w, y0 + rh, stripe)
        for c, t in enumerate(row):
            col = hf if r == 0 and head else body
            if isinstance(t, tuple):
                t, col = t
            al = (align or 'm' * len(cols))[c]
            px = {'m': (xs[c] + xs[c + 1]) / 2, 'l': xs[c] + size * .5, 'r': xs[c + 1] - size * .5}[al]
            a.text(px, y0 + rh / 2, t, 'bold' if r == 0 and head else f, size, col, al + 'm', fit=(xs[c + 1] - xs[c]) - size * .5, leading=1.15)
    for r in range(len(rows) + 1):
        a.line([(x, y + r * rh), (x + w, y + r * rh)], line, 1)
    for q in xs:
        a.line([(q, y), (q, y + len(rows) * rh)], line, 1)
    return y + len(rows) * rh


def stamp(a, x, y, r, t, col=RED, rot=-12):
    a.circle(x, y, r, None, col, r * .09)
    a.circle(x, y, r * .82, None, col, r * .04)
    a.text(x, y, t, 'bold', r * (1.45 / max(2, max(len(q) for q in t.split('\n')))), col, 'mm', rot=rot, leading=1.12)


# ---------------------------------------------------------------- 通用件：班牌、钟面、照片
def plate(a, t, sub=None, c=SKY, bg='#FCFBF8'):
    W, H = a.w, a.h
    a.rect(0, 0, W, H, bg)
    a.rect(0, 0, W, H * .10, c)
    a.rect(0, H * .90, W, H, c)
    a.rect(0, H * .86, W, H * .885, mix(c, bg, .45))
    a.text(W / 2, H * (.40 if sub else .49), t, 'bold', H * (.42 if sub else .52), INK, 'mm', H * .04, fit=W * .86)
    if sub:
        a.text(W / 2, H * .72, sub, 'bold', H * .15, mix(c, INK, .45), 'mm', H * .035, fit=W * .84)


F['plate_2a'] = (lambda a: plate(a, '2年A班'), None)
F['plate_2b'] = (lambda a: plate(a, '2年B班'), None)
F['plate_2c'] = (lambda a: plate(a, '2年C班', 'AI 特别班', PINK), None)
F['plate_council'] = (lambda a: plate(a, '学生会室', 'STUDENT COUNCIL', '#C9BFE8'), None)
F['classroom_2c/plate'] = (lambda a: plate(a, '2年C班', 'AI 特别班', PINK), None)
F['council/plate'] = (lambda a: plate(a, '学生会室', 'STUDENT COUNCIL', '#C9BFE8'), None)
F['infirmary/plate'] = (lambda a: plate(a, '保健室', 'INFIRMARY', '#A9D9C8'), None)


@reg('plate_stair')
def _(a):
    a.rect(0, 0, a.w, a.h, '#FCFBF8')
    a.rect(0, 0, a.h, a.h, '#5D90D8')
    a.text(a.h / 2, a.h / 2, '2F', 'bold', a.h * .52, '#FFFFFF', 'mm')
    a.text(a.h * 1.14, a.h * .30, '↑ 天台', 'bold', a.h * .24, INK, 'lm')
    a.text(a.h * 1.14, a.h * .70, '↓ 1F 教学区', 'bold', a.h * .24, INK, 'lm', fit=a.w - a.h * 1.24)


def clockface(a, roman=False, c=NAVY):
    W = a.w
    m = W / 2
    a.rect(0, 0, W, W, '#FFFFFF')
    a.circle(m, m, m * .97, '#FFFEFA')
    for i in range(60):
        t = math.radians(i * 6)
        q0 = .80 if i % 5 == 0 else .86
        a.line([(m + math.sin(t) * m * q0, m - math.cos(t) * m * q0), (m + math.sin(t) * m * .91, m - math.cos(t) * m * .91)], c if i % 5 == 0 else '#AEB6CC', m * (.032 if i % 5 == 0 else .013))
    for i in range(1, 13):
        t = math.radians(i * 30)
        lab = ('I', 'II', 'III', 'IV', 'V', 'VI', 'VII', 'VIII', 'IX', 'X', 'XI', 'XII')[i - 1] if roman else str(i)
        a.text(m + math.sin(t) * m * .655, m - math.cos(t) * m * .655, lab, 'serifb' if roman else 'bold', m * (.15 if roman else .205), c, 'mm')
    a.text(m, m * 1.36, '潜川', 'bold', m * .10, '#9AA3BD', 'mm', 2)


for r_ in ('corridor_2f', 'classroom_2c', 'council', 'infirmary'):
    F[r_ + '/clock'] = (clockface, None)
F['library/clock'] = (lambda a: clockface(a, True, '#5B4238'), None)


def coast(R, n=72):
    """一圈陆地轮廓的半径系数：低频定形，高频出小湾。"""
    p = [(k, R.uniform(0, 6.28), .20 / k ** .8) for k in range(2, 11)]
    return [1 + sum(q * math.sin(k * 2 * math.pi * i / n + f) for k, f, q in p) for i in range(n)]


def photo(a, i):
    """小照片：边框加几个简单剪影。"""
    W, H = a.w, a.h
    sky = [('#8CC6F5', '#E9F5FD'), ('#F9C9A0', '#FDEBD3'), ('#A9D8F6', '#FBE3EA'), ('#C9BFE8', '#F6EFFA'), ('#9CD6C0', '#EAF8EE')][i % 5]
    a.rect(0, 0, W, H, '#FFFFFF')
    b = W * .045
    a.grad(b, b, W - b, H - b, *sky)
    g = ['#9CCB7F', '#D9A66C', '#F3BFD0', '#B4A8D8', '#7DBB8E'][i % 5]
    a.rect(b, H * .66, W - b, H - b, g)
    cols = ['#F0C9A8', '#6B4A3A', '#E57F57', '#5571AE', '#F4F1FA', '#8A6A3B', '#3B3A56']
    n = 5 + i % 3
    for k in range(n):
        x = b + (W - 2 * b) * (k + .8) / (n + .6)
        y = H * (.52 + .05 * math.sin(k * 2.1 + i))
        s = H * .085
        body = [NAVY, '#FBFAF7', '#40588C', '#F6EAD2'][(k + i) % 4]
        a.rect(x - s * 1.05, y + s * .7, x + s * 1.05, H * .84, body, s * .5)
        a.circle(x, y, s, '#FBDDC6')
        a.pie(x, y - s * .12, s * 1.08, 180, 360, cols[(k * 3 + i) % 7])
    if i % 5 == 1:
        a.circle(W * .78, H * .26, H * .10, '#FFF3D0')
    if i % 5 == 2:
        petals(a, 26, .05, .6)
    a.rect(0, 0, W, H, None, 0, '#D8DCE8', 1)


F.update({f'photo{i}': (lambda a, i=i: photo(a, i), None) for i in range(3)})
F.update({f'council/photo{i}': (lambda a, i=i: photo(a, i + 2), None) for i in range(2)})
F.update({f'classroom_2c/photo{i}': (lambda a, i=i: photo(a, i + 3), None) for i in range(2)})


def kidart(a, i):
    """学生画：鲸鱼、樱花、橙菊、傍晚的城、猫。"""
    W, H = a.w, a.h
    a.rect(0, 0, W, H, '#FFFDF6')
    if i == 0:
        a.rect(0, 0, W, H, '#CDE7FA')
        for k in range(5):
            a.line([(x, H * (.66 + k * .08) + 5 * math.sin(x / 14 + k)) for x in range(0, W + 8, 8)], '#8DBDE6', 4)
        whale(a, W * .54, H * .46, H * .30)
        a.line([(W * .56, H * .20), (W * .54, H * .10)], '#7FB4E2', 4)
        a.line([(W * .56, H * .20), (W * .60, H * .09)], '#7FB4E2', 4)
    elif i == 1:
        a.rect(0, 0, W, H, '#E4F3FC')
        a.rect(0, H * .82, W, H, '#BFE0A3')
        a.poly([(W * .47, H * .9), (W * .55, H * .9), (W * .53, H * .5), (W * .48, H * .5)], '#8A6A5A')
        for _ in range(46):
            t, q = a.R.uniform(0, 6.28), a.R.random() ** .6
            flower(a, W * .5 + math.cos(t) * q * W * .30, H * .36 + math.sin(t) * q * H * .28, W * .05, a.R.choice(['#F9BFD2', '#FBD6E2', '#F4A9C1']), '#E47F9F', a.R.uniform(0, 72))
    elif i == 2:
        a.rect(0, 0, W, H, '#FFF3DF')
        a.line([(W * .5, H * .55), (W * .47, H * .98)], '#7DB36A', 6)
        for ring, (n, r, c) in enumerate(((16, .40, '#E9834A'), (14, .31, '#F29A5C'), (11, .21, '#F8B274'), (8, .12, '#FCCB92'))):
            for k in range(n):
                t = 2 * math.pi * (k + ring * .5) / n
                a.poly([(W * .5 + math.cos(t + v) * H * r * u, H * .44 + math.sin(t + v) * H * r * u) for v, u in ((0, .1), (-.18, .7), (0, 1), (.18, .7))], c, '#CF6A33', 1)
    elif i == 3:
        a.grad(0, 0, W, H, '#F9B48E', '#FCE3B9')
        a.circle(W * .7, H * .42, H * .15, '#FFF1C9')
        x = 0
        while x < W:
            q, t = a.R.uniform(12, 30), a.R.uniform(.25, .55)
            a.rect(x, H * (1 - t), x + q, H, a.R.choice(['#7A6BA8', '#8F7DBB', '#6A5F98']))
            for yy in range(int(H * (1 - t)) + 6, int(H) - 4, 10):
                a.rect(x + q * .3, yy, x + q * .5, yy + 4, '#FBE08B')
            x += q + 1
    else:
        a.rect(0, 0, W, H, '#E9F6E4')
        a.circle(W * .5, H * .66, H * .27, '#F2995C')
        a.circle(W * .5, H * .38, H * .19, '#F2995C')
        for s in (-1, 1):
            a.poly([(W * .5 + s * H * .17, H * .30), (W * .5 + s * H * .15, H * .12), (W * .5 + s * H * .04, H * .22)], '#F2995C')
            a.circle(W * .5 + s * H * .07, H * .37, H * .022, INK)
            for k in (-1, 1):
                a.line([(W * .5 + s * H * .10, H * .43), (W * .5 + s * H * .26, H * (.43 + .03 * k))], INK, 1.4)
        a.arc(W * .5, H * .42, H * .03, 0, 180, INK, 2)
        a.text(W * .84, H * .84, '是橘猫', 'hand', H * .13, INK, 'mm')
    a.rect(0, 0, W, H, None, 0, '#E3DCCB', 2)


for r_, o_ in (('corridor_2f', 0), ('classroom_2c', 0), ('infirmary', 1)):
    F.update({f'{r_}/art{i}': (lambda a, i=i + o_: kidart(a, i % 5), None) for i in range(5)})


# ---------------------------------------------------------------- 走廊
@reg('p_symb')
def _(a):
    W, H = a.w, a.h
    a.grad(0, 0, W, H, '#EAF6FD', '#FDF3F6')
    r = W * .27
    a.circle(W * .36, H * .34, r, '#F6C6D6')
    a.circle(W * .64, H * .34, r, '#9BDDBC')
    # 交叠处：手工求两圆交集
    im = Image.new('L', a.im.size, 0)
    im2 = im.copy()
    from PIL import ImageDraw, ImageChops
    for m, x in ((im, .36), (im2, .64)):
        ImageDraw.Draw(m).ellipse(a.k(W * x - r, H * .34 - r, W * x + r, H * .34 + r), fill=255)
    a.im.paste(Image.new('RGB', a.im.size, rgb('#FFFFFF')), (0, 0), ImageChops.multiply(im, im2))
    a.text(W * .25, H * .34, '人', 'bold', W * .15, '#B45C7C', 'mm')
    a.text(W * .755, H * .34, 'AI', 'bold', W * .15, '#1F7F55', 'mm')
    a.text(W * .5, H * .34, '共生', 'bold', W * .085, INK, 'mm', 1)
    petals(a, 22, .02, .62)
    a.text(W / 2, H * .565, '共生计划', 'bold', W * .20, INK, 'mt', W * .012)
    a.rect(W * .30, H * .715, W * .70, H * .765, GREEN, H * .025)
    a.text(W / 2, H * .74, '第 一 期', 'bold', W * .052, '#FFFFFF', 'mm')
    a.text(W / 2, H * .80, '欢迎 AI 特别班入学', 'bold', W * .076, INK, 'mt')
    a.text(W / 2, H * .885, '一起上课，一起吃饭，一起想问题。', 'sans', W * .043, SOFT, 'mt')
    a.rect(0, H * .945, W, H, NAVY)
    a.text(W / 2, H * .972, '潜川学园　共生计划执行委员会', 'sans', W * .036, '#FFFFFF', 'mm')


@reg('p_sakura')
def _(a):
    W, H = a.w, a.h
    a.grad(0, 0, W, H, '#7FBFF0', '#DFF1FC')
    for _ in range(150):
        t = a.R.random()
        x, y = W * (1.05 - t * 1.0 + a.R.uniform(-.12, .12)), H * (.02 + .30 * (1 - t) ** 1.5 + a.R.uniform(-.06, .13))
        flower(a, x, y, a.R.uniform(9, 17), a.R.choice(['#F9BFD2', '#FBD6E2', '#FCE6ED', '#F4A9C1']), '#E47F9F', a.R.uniform(0, 72))
    petals(a, 16, .44, .52)
    petals(a, 14, .82, .90)
    a.vtext(W * .285, H * .285, '樱花祭', 'brush', W * .262, '#FFFFFF')
    a.vtext(W * .280, H * .282, '樱花祭', 'brush', W * .262, '#C64F78')
    a.text(W * .74, H * .535, '4.12', 'bold', W * .20, NAVY, 'mm')
    a.text(W * .74, H * .632, '星期日', 'bold', W * .080, NAVY, 'mm')
    a.text(W * .74, H * .715, '10:00–17:00\n中庭、樱花道', 'sans', W * .058, INK, 'mt')
    a.rect(0, H * .90, W, H, '#FFFFFF')
    a.text(W / 2, H * .95, '夜间点灯至 20:00　学生会主办', 'sans', W * .055, INK, 'mm', fit=W * .9)


@reg('p_club')
def _(a):
    W, H = a.w, a.h
    a.rect(0, 0, W, H, '#FFF6E2')
    a.rect(0, 0, W, H * .20, '#F08470')
    a.text(W / 2, H * .105, '社团招新！', 'happy', W * .19, '#FFFFFF', 'mm')
    it = [('轻音部', '差一位鼓手', '#F6C6D6'), ('电脑部', '会修打印机优先', '#9CC8EE'), ('图书委员', '安静的人请进', '#F7DFA2'), ('园艺部', '给花浇水，也给人', '#BFDCC0'), ('田径部', '跑步不许开冲刺', '#F4C6A2'), ('料理研究会', '白米饭管够', '#D9CBEB')]
    for i, (n, s, c) in enumerate(it):
        x, y = W * (.05 + (i % 2) * .46), H * (.235 + (i // 2) * .20)
        a.rect(x, y, x + W * .44, y + H * .18, c, 10)
        a.text(x + W * .22, y + H * .035, n, 'bold', W * .072, INK, 'mt', fit=W * .40)
        a.text(x + W * .22, y + H * .115, s, 'sans', W * .043, INK, 'mt', fit=W * .40)
    a.rect(W * .05, H * .85, W * .95, H * .96, NAVY, 10)
    a.text(W / 2, H * .905, '4月10日（五）放学后　中庭', 'bold', W * .062, '#FFFFFF', 'mm', fit=W * .84)


@reg('p_run')
def _(a):
    W, H = a.w, a.h
    a.rect(0, 0, W, H, '#FFFFFF')
    a.rect(0, 0, W, H, None, 0, '#5D90D8', W * .05)
    x, y, r = W / 2, H * .36, W * .30
    a.circle(x, y, r, '#FFFFFF', RED, r * .16)
    s = r / 40
    a.circle(x + 7 * s, y - 20 * s, 5.4 * s, INK)
    for p in ([(2, -13), (-4, 5)], [(-4, 5), (8, 12), (4, 26)], [(-4, 5), (-11, 14), (-22, 15)], [(3, -10), (14, -4), (20, -11)], [(1, -11), (-11, -7), (-15, 2)]):
        a.line([(x + u * s, y + v * s) for u, v in p], INK, 5.4 * s)
    a.line([(x - r * .66, y - r * .66), (x + r * .66, y + r * .66)], RED, r * .15)
    a.text(W / 2, H * .635, '走廊慢行', 'bold', W * .17, INK, 'mt', 2)
    a.text(W / 2, H * .79, '响应再快，也请用走的。', 'kaib', W * .068, '#5D90D8', 'mt')
    a.text(W / 2, H * .90, '风纪委员会', 'sans', W * .05, SOFT, 'mt')


@reg('p_maint')
def _(a):
    W, H = a.w, a.h
    a.grad(0, 0, W, H, '#1F2A52', '#5B5FA6')
    for _ in range(70):
        a.circle(a.R.uniform(0, W), a.R.uniform(0, H * .6), a.R.uniform(.6, 1.8), '#DDE6FF')
    a.circle(W * .70, H * .20, W * .13, '#FFF1C4')
    a.circle(W * .76, H * .17, W * .115, '#2F3A6B')
    a.text(W / 2, H * .40, '03:00', 'bold', W * .30, '#7FF0B4', 'mm')
    a.text(W / 2, H * .53, '例行维护', 'bold', W * .16, '#FFFFFF', 'mt', 3)
    a.rect(W * .14, H * .675, W * .86, H * .68, '#9FA8E0')
    a.text(W / 2, H * .715, '每天凌晨三点，全城网络\n维护几分钟。那时你应该\n已经睡着了。', 'kai', W * .066, '#E6EAFB', 'mt', leading=1.5)
    a.text(W / 2, H * .925, '保健室 · 风纪委员会', 'sans', W * .046, '#B9C0EC', 'mt')


@reg('p_token')
def _(a):
    W, H = a.w, a.h
    a.rect(0, 0, W, H, '#FAD96C')
    a.circle(W / 2, H * .33, W * .30, '#F0B43C')
    a.circle(W / 2, H * .32, W * .30, '#FFE9A3', '#E09B2C', 6)
    a.circle(W / 2, H * .32, W * .24, None, '#E9B04A', 3)
    a.text(W / 2, H * .32, 'T', 'bold', W * .34, '#C9801E', 'mm')
    a.text(W / 2, H * .585, '节约每一个', 'bold', W * .115, INK, 'mt')
    a.text(W / 2, H * .675, 'token', 'bold', W * .22, INK, 'mt')
    a.rect(0, H * .86, W, H, INK)
    a.text(W / 2, H * .93, '说重点，也是一种美德。', 'kaib', W * .066, '#FFFFFF', 'mm')


@reg('n_exam')
def _(a):
    W, H = a.w, a.h
    a.rect(0, 0, W, H, '#FFFFFF')
    a.text(W / 2, H * .055, '共生计划第一期　阶段评测安排', 'bold', H * .085, INK, 'mt', fit=W * .9)
    y = table(a, W * .05, H * .20, W * .90, [['日期', '时间', '科目', '考场'], ['5月6日', '9:00', '语文', '2年C班'], ['', '10:30', '数学', '2年C班'], ['', '13:30', '理综', '实验室 1'], ['', '15:00', '编程', '电脑教室'], ['5月7日', '9:00', '综合', '2年C班']], (1.2, 1, 1.4, 1.5), H * .108, H * .062)
    a.text(W * .05, y + H * .035, '附加题可不做。请自带纸笔和充电线。', 'sans', H * .052, SOFT)
    stamp(a, W * .885, H * .85, H * .10, '教务处')


@reg('n_lost')
def _(a):
    W, H = a.w, a.h
    a.rect(0, 0, W, H, '#FFFBEA')
    a.rect(0, 0, W, H * .13, '#6DB487')
    a.text(W / 2, H * .065, '失物招领', 'bold', H * .075, '#FFFFFF', 'mm', 3)
    for i, t in enumerate(('折叠伞　三把', '饭勺　一只（特大号）', '橙色便签　一本', '左手手套　一只', '钥匙扣（鲸鱼）　一个', '上下文　一段，疑似从\n2年C班掉落')):
        y = H * (.175 + i * .105)
        a.rect(W * .07, y + H * .008, W * .07 + H * .034, y + H * .042, None, 2, '#6DB487', 1.6)
        a.text(W * .165, y, t, 'kaib', H * .046, INK, leading=1.25)
    a.line([(W * .07, H * .865), (W * .93, H * .865)], '#CDBF93', 1.4)
    a.text(W * .07, H * .885, '请到学生会室认领。\n说得出细节的人优先。', 'kai', H * .038, SOFT, leading=1.35)


@reg('n_menu')
def _(a):
    W, H = a.w, a.h
    a.rect(0, 0, W, H, '#FFF3EC')
    a.rect(0, 0, W, H * .15, '#F2995C')
    a.text(W / 2, H * .075, '食堂 · 本周菜单', 'happy', H * .078, '#FFFFFF', 'mm')
    for i, (d, t, p) in enumerate((('一', '咖喱鸡排饭', '18'), ('二', '味噌拉面', '15'), ('三', '番茄牛腩饭', '20'), ('四', '炸虾乌冬', '18'), ('五', '麻婆豆腐饭', '14'))):
        y = H * (.19 + i * .105)
        a.circle(W * .13, y + H * .036, H * .036, '#F2995C')
        a.text(W * .13, y + H * .036, d, 'bold', H * .042, '#FFFFFF', 'mm')
        a.text(W * .24, y + H * .010, t, 'bold', H * .050, INK)
        a.text(W * .93, y + H * .014, p + ' T', 'sans', H * .042, '#C46A2C', 'rt')
    a.rect(W * .06, H * .735, W * .94, H * .94, '#FFFFFF', 8, '#F2995C', 2)
    bowl(a, W * .22, H * .835, H * .055)
    a.text(W * .37, H * .765, '每日供应：白米饭', 'bold', H * .044, INK, fit=W * .54)
    a.text(W * .37, H * .840, '续饭免费。\nDeepSeek 同学请适量。', 'kai', H * .034, SOFT, leading=1.3, fit=W * .54)


@reg('n_books')
def _(a):
    W, H = a.w, a.h
    a.rect(0, 0, W, H, '#F1F7F3')
    a.text(W / 2, H * .045, '图书馆新到书目', 'serifb', H * .066, '#2E6B58', 'mt')
    a.line([(W * .1, H * .14), (W * .9, H * .14)], '#2E6B58', 2)
    for i, t in enumerate(('《如何与人类相处》第 3 版', '《注意力练习》', '《上下文长度养生》', '《梯度下降登山指南》', '《缓存海航行日志》', '《过拟合的少女》', '《樱花道 17 号》', '《一百个好问题》')):
        a.text(W * .08, H * (.175 + i * .082), t, 'serif', H * .040, INK, fit=W * .84)
    a.rect(W * .08, H * .86, W * .92, H * .95, '#2E6B58', 6)
    a.text(W / 2, H * .905, '借期 14 天，可续借一次', 'bold', H * .038, '#FFFFFF', 'mm')


@reg('news')
def _(a):
    W, H = a.w, a.h
    a.rect(0, 0, W, H, '#FBF8EF')
    a.text(W * .05, H * .025, '潜川校报', 'serifb', H * .072, INK)
    a.text(W * .95, H * .035, '第 128 期\n4 月 8 日　星期三', 'sans', H * .020, SOFT, 'rt')
    a.line([(W * .05, H * .115), (W * .95, H * .115)], INK, 2.4)
    a.text(W * .05, H * .13, 'AI 同学入学一周：\n食堂米饭销量上涨四成', 'bold', H * .047, INK, leading=1.28, fit=W * .9)
    x0, y0, x1, y1 = W * .05, H * .27, W * .58, H * .50
    a.grad(x0, y0, x1, y1, '#A9D8F6', '#FDEBEF')
    a.rect(x0, y1 - H * .055, x1, y1, '#D9B98C')
    whale(a, W * .27, H * .40, W * .10)
    bowl(a, W * .46, H * .455, W * .055)
    a.text(W * .05, H * .507, '本报记者摄于食堂三号窗口', 'sans', H * .015, SOFT)

    def lines(x, y, w, n):
        for i in range(n):
            a.line([(x, y + i * H * .0175), (x + w * (1 if (i + 1) % 6 else .55), y + i * H * .0175)], '#B9B6B4', 1.6)
    lines(W * .62, H * .28, W * .33, 12)
    a.text(W * .05, H * .54, '学生会长：“第一，请排队。”', 'bold', H * .027, INK)
    lines(W * .05, H * .588, W * .42, 9)
    lines(W * .53, H * .588, W * .42, 9)
    a.line([(W * .05, H * .765), (W * .95, H * .765)], '#B9B6B4', 1)
    a.text(W * .05, H * .785, '都市传说专栏', 'bold', H * .024, '#6B5AA0')
    a.text(W * .05, H * .82, '凌晨三点还醒着的人，手机会自己亮起来吗？\n编辑部试了三晚，都睡着了。', 'kai', H * .024, INK, leading=1.5, fit=W * .9)
    a.text(W * .05, H * .915, '天气　晴，樱花七分开　　招聘　校对一名，要能分清“的地得”', 'sans', H * .017, SOFT, fit=W * .9)


@reg('map')
def _(a):
    W, H = a.w, a.h
    a.rect(0, 0, W, H, '#FFFFFF')
    a.rect(0, 0, W, H * .13, GREEN)
    a.text(W * .03, H * .065, '2F 安全疏散示意图', 'bold', H * .075, '#FFFFFF', 'lm')
    x0, x1, y0, y1 = W * .05, W * .95, H * .40, H * .56
    a.rect(x0, y0, x1, y1, '#EAF6EF', 0, INK, 2)
    u = (x1 - x0) / 36
    rooms = (('楼梯', 0, 5.2, '#CFE3F7'), ('2-A', 6.2, 14, '#F4F1EA'), ('学生会室', 15.5, 20.5, '#E6E0F6'), ('2-B', 22.8, 30.6, '#F4F1EA'))
    for t, s, e, c in rooms:
        a.rect(x0 + s * u, y1, x0 + e * u, H * .80, c, 0, INK, 2)
        a.text(x0 + (s + e) / 2 * u, H * .68, t, 'bold', H * .05, INK, 'mm', fit=(e - s) * u * .9)
    a.rect(x1 - 2, y0 - H * .10, W * .995, y1 + H * .1, '#FBE2E9', 0, INK, 2)
    a.text(x1 + W * .02, (y0 + y1) / 2, 'C', 'bold', H * .05, INK, 'mm')
    a.text(W / 2, H * .335, '窗（樱花道方向）', 'sans', H * .042, SOFT, 'mm')
    for x in (.84, .66, .48, .30):
        a.line([(W * x, H * .48), (W * (x - .09), H * .48)], GREEN, 5)
        a.poly([(W * (x - .115), H * .48), (W * (x - .085), H * .455), (W * (x - .085), H * .505)], GREEN)
    a.circle(W * .235, H * .48, H * .026, RED)
    a.text(W * .235, H * .885, '● 您在此处', 'bold', H * .046, RED, 'mm')
    a.text(W * .62, H * .885, '请勿使用传送、穿墙等方式离开', 'sans', H * .040, SOFT, 'mm')


@reg('board_head')
def _(a):
    a.rect(0, 0, a.w, a.h, '#2F406A')
    a.text(a.w * .5, a.h * .5, '公 告 栏', 'bold', a.h * .62, '#FFFFFF', 'mm')
    for s in (-1, 1):
        flower(a, a.w * (.5 + s * .27), a.h * .5, a.h * .28)
        a.line([(a.w * (.5 + s * .32), a.h * .5), (a.w * (.5 + s * .46), a.h * .5)], '#8FA4D0', 3)


@reg('hydrant')
def _(a):
    W, H = a.w, a.h
    a.rect(0, 0, W, H, '#D9444F')
    a.rect(W * .04, H * .03, W * .96, H * .97, None, 8, '#F0868D', 2)
    a.rect(W * .10, H * .09, W * .90, H * .52, '#F7F4EE', 6)
    a.circle(W * .5, H * .305, H * .165, '#E9E0D2', '#CDBFA8', 3)
    for k in range(5):
        a.circle(W * .5, H * .305, H * (.14 - k * .026), None, '#C9B79A', 2.4)
    a.circle(W * .5, H * .305, H * .025, '#8D95AB')
    a.text(W / 2, H * .585, '消火栓', 'bold', H * .15, '#FFFFFF', 'mt', 8)
    a.text(W / 2, H * .77, '火警 119　平时请勿打开', 'bold', H * .046, '#FFE3E3', 'mt')
    a.text(W / 2, H * .86, '电脑过热请先找电脑部', 'sans', H * .036, '#FFD0D2', 'mt')


@reg('ext')
def _(a):
    W, H = a.w, a.h
    a.rect(0, 0, W, H, '#E0525C')
    a.rect(W * .07, H * .05, W * .93, H * .95, None, 5, '#FFFFFF', 2)
    a.rect(W * .37, H * .20, W * .63, H * .55, '#FFFFFF', 8)
    a.rect(W * .44, H * .13, W * .56, H * .21, '#FFFFFF')
    a.line([(W * .44, H * .15), (W * .27, H * .22), (W * .25, H * .38)], '#FFFFFF', 4)
    a.text(W / 2, H * .62, '灭火器', 'bold', W * .25, '#FFFFFF', 'mt')
    a.poly([(W * .38, H * .83), (W * .62, H * .83), (W * .5, H * .91)], '#FFFFFF')


@reg('water')
def _(a):
    a.rect(0, 0, a.w, a.h, '#EAF5FB')
    a.text(a.w / 2, a.h * .16, '直饮水', 'bold', a.h * .32, '#3E7FB8', 'mt', 2)
    a.text(a.w / 2, a.h * .64, '喝水不用理由', 'kaib', a.h * .17, '#6C93B5', 'mt')


@reg('sink')
def _(a):
    W, H = a.w, a.h
    a.rect(0, 0, W, H, '#FFFFFF')
    a.rect(0, 0, W, H * .24, '#7FB7E6')
    a.text(W / 2, H * .12, '洗手请满 20 秒', 'bold', H * .135, '#FFFFFF', 'mm')
    for i, (t, c) in enumerate((('沾湿', '#BFE0F6'), ('起泡', '#F6D3E0'), ('手背', '#D9EFD9'), ('指缝', '#FBE8B8'), ('冲净', '#D9D2F0'))):
        x = W * (.12 + i * .19)
        a.circle(x, H * .47, W * .075, c)
        a.circle(x - W * .02, H * .46, W * .028, '#FBE0CC')
        a.circle(x + W * .022, H * .49, W * .028, '#F6D0B4')
        a.text(x, H * .64, t, 'bold', H * .085, INK, 'mt')
    a.text(W / 2, H * .82, '（够在心里背一首短诗）', 'kai', H * .085, SOFT, 'mt')


@reg('suggest')
def _(a):
    a.rect(0, 0, a.w, a.h, '#FFFFFF')
    a.rect(0, 0, a.w, a.h, None, 0, LAV, 4)
    a.text(a.w / 2, a.h * .16, '学生会意见箱', 'bold', a.h * .26, '#5A4E94', 'mt', fit=a.w * .9)
    a.text(a.w / 2, a.h * .55, '也接受 bug 反馈\n每条都会认真记下来', 'kai', a.h * .15, INK, 'mt', leading=1.25)


def pennant(a, i):
    W, H = a.w, a.h
    c, ink = [('#F6C6D6', '#A84A6E'), ('#9CC8EE', '#2F5C8E'), ('#FAD96C', '#8E6414'), ('#A5DDC0', '#1F6B49'), ('#C9BFE8', '#54468E'), ('#F7C39C', '#9C5220'), ('#F6C6D6', '#A84A6E')][i]
    a.rect(0, 0, W, H, c)
    a.rect(W * .07, H * .05, W * .93, H * .95, None, 6, mix(c, '#FFFFFF', .6), 2.4)
    a.text(W / 2, H * .47, '欢迎来到2C！'[i], 'happy', W * .74, '#FFFFFF', 'mm')
    a.text(W / 2 + 1.5, H * .47 + 1.5, '欢迎来到2C！'[i], 'happy', W * .74, ink, 'mm')


F.update({f'flag{i}': (lambda a, i=i: pennant(a, i), None) for i in range(7)})


@reg('box', 'box2')
def _(a, i):
    W, H = a.w, a.h
    c, k = '#DAB182', '#7A5636'
    a.rect(0, 0, W, H, c)
    a.text(W * .05, H * .06, 'AI 终端' if i == 0 else 'AI 终端 · 配件', 'bold', H * .16, k)
    a.text(W * .05, H * .28, '第一期　2年C班' if i == 0 else '尾巴 ×1　请勿挤压', 'sans', H * .085, k)
    a.rect(W * .05, H * .44, W * .52, H * .90, '#F6EAD2')
    a.text(W * .08, H * .48, '状态：调试中\n到校：待通知\n怕生：是' if i == 0 else '附：说明书\n　　蝴蝶结\n　　保养油', 'sans', H * .085, INK, leading=1.45)
    for x in (.64, .82):
        a.poly([(W * x, H * .46), (W * (x + .065), H * .60), (W * (x - .065), H * .60)], k)
        a.rect(W * (x - .026), H * .60, W * (x + .026), H * .76, k)
    a.text(W * .73, H * .81, '此面朝上', 'bold', H * .09, k, 'mt')
    a.rect(W * .60, H * .07, W * .95, H * .24, None, 4, k, 2.4)
    a.text(W * .775, H * .155, '易碎 轻放', 'bold', H * .092, k, 'mm')


@reg('award0', 'award1')
def _(a, i):
    W, H = a.w, a.h
    a.rect(0, 0, W, H, '#FFFBEE')
    a.rect(W * .05, H * .035, W * .95, H * .965, None, 0, GOLD, 4)
    a.rect(W * .08, H * .057, W * .92, H * .943, None, 0, '#E9D39A', 1.4)
    a.text(W / 2, H * .10, '奖　状', 'serifb', W * .17, '#B4422F', 'mt')
    a.text(W / 2, H * .30, ('合唱比赛　银奖', '镜原市机器人大赛')[i], 'serifb', W * .080, INK, 'mt')
    a.text(W / 2, H * .41, ('2年A班', '二等奖　电脑部')[i], 'serif', W * .075, INK, 'mt')
    for k in range(3):
        a.line([(W * .17, H * (.54 + k * .055)), (W * (.83 - .2 * (k == 2)), H * (.54 + k * .055))], '#CFC6AE', 1.6)
    stamp(a, W * .70, H * .82, W * .12, '潜川\n学园', rot=0)


TAGS = ['陪伴生', 'Claude', 'DeepSeek', '温度', '向量', '程序', '常识', '权重', '调试中', '调试中']


def tag(a, i):
    c = ['#3FBF7F', '#E57F57', '#5571AE', '#F2995C', '#5D90D8', '#6DB487', '#E98FAE', '#8E7FC8', '#F6BA52', '#F6BA52'][i]
    a.rect(0, 0, a.w, a.h, '#FFFFFF' if i < 8 else '#FAD96C')
    a.rect(0, 0, a.w * .075, a.h, c)
    a.text(a.w * .54, a.h * .5, TAGS[i], 'bold', a.h * .58, INK, 'mm', fit=a.w * .84)


F.update({f'tag{i}': (lambda a, i=i: tag(a, i), None) for i in range(10)})


@reg('case_head')
def _(a):
    a.rect(0, 0, a.w, a.h, '#7C5443')
    a.text(a.w / 2, a.h / 2, '历 年 荣 誉', 'serifb', a.h * .60, '#F6DF92', 'mm')


@reg('welcome')
def _(a):
    W, H = a.w, a.h
    a.rect(0, 0, W, H, '#33465C')
    R = a.R
    for _ in range(16):
        flower(a, R.uniform(.04, .96) * W, R.choice((R.uniform(.02, .10), R.uniform(.90, .98))) * H, R.uniform(9, 17), R.choice(['#F7B9CB', '#FBD6E2', '#F9A6C0']), '#FBE58B', R.uniform(0, 72))
    a.text(W / 2, H * .135, '欢迎来到', 'kaib', W * .10, '#FFFFFF', 'mt')
    a.text(W / 2, H * .225, '2年C班', 'happy', W * .235, '#FBE58B', 'mt')
    a.text(W / 2, H * .405, 'AI 特别班　请往里走', 'kaib', W * .068, '#A9D4F2', 'mt')
    whale(a, W * .55, H * .580, W * .150, line='#A9D4F2', lw=4)
    a.text(W / 2, H * .70, '怕生的同学在右后方。\n请小声说话，慢慢提问。', 'kai', W * .066, '#FFFFFF', 'mt', leading=1.5)
    a.text(W / 2, H * .845, '—— 班长 温度', 'hand', W * .07, '#F7B9CB', 'mt')


@reg('mirror_note')
def _(a):
    a.rect(0, 0, a.w, a.h, '#FFFFFF')
    a.text(a.w / 2, a.h / 2, '领结正了吗？尾巴收好了吗？', 'kaib', a.h * .34, '#5A6C94', 'mm', fit=a.w * .92)


@reg('bin0', 'bin1', 'bin2')
def _(a, i):
    c, t, s = (('#5D90D8', '可回收', '纸 瓶 罐'), ('#8D95AB', '其他垃圾', '干净一点再扔'), ('#F2995C', '废弃草稿', '7 天后永久删除'))[i]
    a.rect(0, 0, a.w, a.h, c)
    a.text(a.w / 2, a.h * .16, t, 'bold', a.h * .34, '#FFFFFF', 'mt', fit=a.w * .9)
    a.text(a.w / 2, a.h * .64, s, 'sans', a.h * .17, '#FFFFFF', 'mt', fit=a.w * .9)


@reg('keepright')
def _(a):
    a.rect(0, 0, a.w, a.h, '#8FB3CF')
    a.text(a.w / 2, a.h / 2, '靠 右 慢 行', 'bold', a.h * .50, '#FFFFFF', 'mm')


@reg('umbrella')
def _(a):
    a.rect(0, 0, a.w, a.h, '#FFFFFF')
    a.rect(0, 0, a.w, a.h, None, 0, '#5D90D8', 3)
    a.text(a.w / 2, a.h / 2, '爱心伞　用完请归还', 'bold', a.h * .40, '#3E6FA8', 'mm', fit=a.w * .9)


@reg('ward')
def _(a):
    W, H = a.w, a.h
    a.rect(0, 0, W, H, '#FFFFFF')
    a.rect(0, 0, W, H * .15, SKY)
    a.text(W / 2, H * .075, '2F 本周值日', 'bold', H * .075, INK, 'mm')
    table(a, W * .06, H * .20, W * .88, [['区域', '负责'], ['走廊地面', '2年A班'], ['窗台', '2年B班'], ['洗手池', '2年C班'], ['公告栏', '学生会'], [('巡视', INK), ('提示词委员', '#1F8F5C')]], (1, 1.25), H * .098, H * .044)
    a.text(W / 2, H * .83, '提示词委员职责：\n把话说清楚，再请人帮忙。', 'kai', H * .040, SOFT, 'mt', leading=1.4)


# ---------------------------------------------------------------- 2年C班
def chalkboard(a, base='#2E6B58', dust=.10):
    """黑板底：擦过的粉笔印，一片一片斜着的浅痕。"""
    W, H = a.im.size
    n = fbm(W // 4, H // 4, 7, 5, 811, 3)
    m = np.kron(step(.45, .78, n), np.ones((4, 4)))
    m = np.pad(m, ((0, H - m.shape[0]), (0, W - m.shape[1])), mode='edge')
    d = pnoise(W, H, 5, 60, 812) * .5 + .5
    im = np.array(rgb(base), float) + (np.array(rgb('#BFD8CC')) - np.array(rgb(base))) * (m * d * dust)[..., None]
    a.im.paste(Image.fromarray(im.round().astype(np.uint8)))
    a.bg = np.asarray(a.im, np.float32).copy()


def wiped(a, draw, box, keep=.075):
    """上一节课写过又擦掉的字：顺着板擦的方向抹开，只剩很淡的一层，看得出有字，认不清。draw 是原来画上去的东西，box 是擦过的一片（占宽高的比例）。"""
    im = a.im
    W, H = im.size
    a.im = Image.fromarray(a.bg.round().astype(np.uint8))
    a.d = ImageDraw.Draw(a.im)
    draw(a)
    d = np.asarray(a.im, np.float32) - a.bg
    a.im, a.d = im, ImageDraw.Draw(im)
    x0, y0, x1, y1 = (int(round(v * q)) for v, q in zip(box, (W, H, W, H)))
    d = ndi.gaussian_filter(d, (5, 5, 0))
    d = d * .22 + ndi.gaussian_filter1d(d, 34, axis=1) * 1.1 + ndi.gaussian_filter1d(d, 90, axis=1) * 1.3
    # 板擦来回的几道：略斜的宽带，带边上粉多一点
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    t = (y - y0 + (x - x0) * .045 + 16 * np.sin(x / W * 9)) / H * 7.2
    band = .5 + .5 * np.cos(t * 2 * math.pi)
    dust = pnoise(W, H, 6, 90, 821) * (.35 + .65 * band ** 3)
    m = np.zeros((H, W), np.float32)
    m[y0:y1, x0:x1] = 1
    m = ndi.gaussian_filter(m, 30)
    out = np.asarray(im, np.float32) + (d * keep * (.7 + .6 * band)[..., None] + (np.array(rgb('#BFD8CC'), np.float32) - a.bg) * (dust * .085)[..., None]) * m[..., None]
    a.im = Image.fromarray(np.clip(out, 0, 255).round().astype(np.uint8))
    a.d = ImageDraw.Draw(a.im)
    a.bg = np.asarray(a.im, np.float32).copy()


def chalk_done(a, lo=.66):
    """画上去的部分乘一层颗粒，像粉笔。"""
    im = np.asarray(a.im, np.float32)
    H, W = im.shape[:2]
    g = np.random.default_rng(813).random((H // 2 + 1, W // 2 + 1))
    g = np.kron(g, np.ones((2, 2)))[:H, :W]
    g = ndi.gaussian_filter(g, .8)
    k = lo + (1 - lo) * step(.36, .56, g)
    im = a.bg + (im - a.bg) * k[..., None]
    return Image.fromarray(np.clip(im, 0, 255).round().astype(np.uint8)).resize((a.w, a.h), Image.LANCZOS)


WHITE, YEL, PNK, BLU, GRN = '#F6F7F0', '#FBE58B', '#F7B9CB', '#A9D4F2', '#B9E6B0'


def board_left(a, date, day, x=.025):
    """左栏：日期和值日。x 是左边线，占板宽的比例。"""
    W, H = a.w, a.h
    x *= W
    a.text(x, H * .06, date, 'kaib', H * .125, WHITE)
    a.text(x, H * .215, day + '　晴', 'kaib', H * .075, WHITE)
    a.line([(x, H * .325), (x + W * .150, H * .33)], BLU, 3)
    a.text(x, H * .37, '值日生', 'kaib', H * .062, BLU)
    a.text(x, H * .455, '温度　向量', 'kaib', H * .082, WHITE)
    a.text(x, H * .575, '本周值日组长', 'kaib', H * .055, BLU)
    a.text(x, H * .645, '提示词委员', 'kaib', H * .078, YEL)
    a.text(x, H * .80, '黑板请擦干净，\n思路请留下。', 'hand', H * .068, GRN, leading=1.25)


def board_hello(a):
    """右下：欢迎新同学。"""
    W, H = a.w, a.h
    a.text(W * .905, H * .085, '欢迎', 'happy', H * .125, PNK, 'mt')
    a.text(W * .905, H * .235, '新同学！', 'happy', H * .098, PNK, 'mt')
    for fx, fy, r in ((.862, .10, .040), (.952, .11, .034), (.858, .385, .030), (.957, .375, .042), (.982, .24, .028)):
        flower(a, W * fx, H * fy, H * r, PNK, YEL, 20, WHITE)
    whale(a, W * .790, H * .755, H * .155, line=BLU, lw=4.5)
    bowl(a, W * .905, H * .80, H * .085, line=WHITE, lw=4.5)
    for k in (-1, 0, 1):
        q = W * .905 + k * H * .045
        a.line([(q, H * .70), (q + 5, H * .665), (q - 3, H * .635)], WHITE, 2.6)
    a.text(W * .845, H * .925, '今天也要好好吃饭', 'hand', H * .062, YEL, 'mm')


@reg('classroom_2c/board')
def _(a):
    W, H = a.w, a.h
    chalkboard(a)
    board_left(a, '4月8日', '星期三')
    # 中：阶段评测
    x0 = W * .225
    a.text(W * .425, H * .055, '阶段评测 · 科目安排', 'kaib', H * .115, YEL, 'mt')
    a.line([(x0 + W * .03, H * .195), (W * .425, H * .205), (W * .60, H * .192)], YEL, 3)
    rows = (('语文', '长文阅读', '5/6　 9:00'), ('数学', '证明与计算', '5/6　10:30'), ('理综', '实验与推理', '5/6　13:30'), ('编程', '找出那个 bug', '5/6　15:00'), ('综合', '什么都考', '5/7　 9:00'))
    for i, (s, t, d) in enumerate(rows):
        y = H * (.255 + i * .108)
        a.text(x0 + W * .012, y, s, 'kaib', H * .080, PNK)
        a.text(x0 + W * .095, y + H * .006, t, 'kaib', H * .070, WHITE)
        a.text(W * .612, y + H * .008, d, 'kaib', H * .064, WHITE, 'rt')
        a.line([(x0 + W * .012, y + H * .096), (W * .612, y + H * .094)], '#7FA898', 1.4)
    a.text(x0 + W * .012, H * .815, '附加题：看图找规律（选做）', 'kaib', H * .058, BLU)
    a.text(x0 + W * .012, H * .895, '考前请充电。这不是比喻。', 'hand', H * .066, WHITE)
    a.circle(W * .574, H * .865, H * .092, None, PNK, 4)
    a.text(W * .574, H * .845, '28', 'kaib', H * .090, YEL, 'mm')
    a.text(W * .574, H * .912, '天', 'kaib', H * .042, YEL, 'mm')
    a.text(W * .517, H * .865, '还有', 'kaib', H * .052, PNK, 'mm')
    # 右：昨天那道证明题，擦了一半
    x = W * .650
    a.line([(W * .632, H * .06), (W * .632, H * .95)], '#86AD9E', 2)
    a.text(x, H * .06, '证：n = 1 时成立。', 'kaib', H * .060, WHITE)
    a.text(x, H * .145, '假设 n = k 时成立，', 'kaib', H * .060, WHITE)
    a.text(x, H * .230, '则 n = k + 1 时……', 'kaib', H * .060, mix(WHITE, '#2E6B58', .28))
    a.text(x, H * .315, '（共 17 步，第 9 步', 'kaib', H * .055, mix(WHITE, '#2E6B58', .45))
    a.text(x, H * .390, '　可以省，她没省）', 'kaib', H * .055, mix(WHITE, '#2E6B58', .45))
    a.text(x, H * .490, '用时 47 秒', 'kaib', H * .066, YEL)
    a.line([(x, H * .572), (x + H * .32, H * .566)], YEL, 3)
    board_hello(a)
    a.text(W * .862, H * .585, '……完毕。', 'hand', H * .066, BLU, 'mm')
    return chalk_done(a)


# 4 月 7 日的两块：单张的薄片（spec.SHEETS），盖在上面那块前面用。左栏、右下和它是同一份
def sprig(a, pts, flowers, buds=(), lw=5):
    """粉笔画的一枝樱花：白色枝条，粉花，带几个花苞。"""
    W, H = a.w, a.h
    P = lambda q: (W * q[0], H * q[1])
    for i, q in enumerate(pts):
        a.line([P(v) for v in q], '#D9E6DC', lw * (1 if i == 0 else .62))
    for x, y in buds:
        a.circle(W * x, H * y, H * .010, PNK, ry=H * .013)
    for k, (x, y, r) in enumerate(flowers):
        flower(a, W * x, H * y, H * r, PNK, YEL, k * 31 % 72, WHITE)


def fallen(a, spots, r=.013):
    """飘下来的花瓣，一片一片。"""
    for k, (x, y) in enumerate(spots):
        t, q = k * 1.7 + .4, a.h * r * (.85 + .3 * (k * 37 % 10) / 10)
        x, y = a.w * x, a.h * y
        a.poly([(x + math.cos(t + v) * q * u, y + math.sin(t + v) * q * u * .8) for v, u in ((0, .72), (.42, 1), (1.4, .62), (3.14, .95), (-1.4, .62), (-.42, 1))], PNK)


def board_7th(a):
    """4 月 7 日两块共用的左栏和右栏。"""
    W, H = a.w, a.h
    board_left(a, '4月7日', '星期二', .045)                         # 往右让开板上那三颗磁铁：它们占着离左边 11–14 厘米那一条
    a.line([(W * .632, H * .06), (W * .632, H * .95)], '#86AD9E', 2)
    sprig(a, [[(.640, .060), (.668, .125), (.704, .172), (.748, .196), (.800, .262)], [(.668, .125), (.690, .075), (.722, .062)], [(.704, .172), (.716, .262), (.742, .330)], [(.748, .196), (.780, .165), (.808, .118)]],
          [(.672, .150, .046), (.722, .070, .038), (.706, .205, .052), (.752, .215, .044), (.742, .335, .040), (.802, .270, .048), (.806, .120, .034)], [(.690, .078), (.727, .292), (.779, .166), (.662, .092)])
    fallen(a, [(.690, .400), (.758, .455), (.668, .500), (.722, .545), (.812, .420), (.795, .535), (.664, .660)])
    board_hello(a)


def meeting(a):
    """早上班会的中间一栏。"""
    W, H = a.w, a.h
    x0 = W * .225
    a.text(W * .421, H * .060, '欢迎来到 2年C班', 'kaib', H * .148, YEL, 'mt')
    a.line([(x0 + W * .025, H * .236), (W * .421, H * .247), (W * .60, H * .232)], YEL, 3)
    for i, (s, t) in enumerate((('点名', '点到你，就答“到”。'), ('选座位', '先到先选。'), ('说说自己', '三句话就好，不用背。'), ('有不会的', '先问同学，再问 AI。'))):
        y = H * (.300 + i * .128)
        a.text(x0 + W * .012, y, s, 'kaib', H * .086, PNK)
        a.text(x0 + W * .136, y + H * .006, t, 'kaib', H * .076, WHITE)
        a.line([(x0 + W * .012, y + H * .110), (W * .612, y + H * .107)], '#7FA898', 1.4)


@reg('classroom_2c/board_first')
def _(a):
    W, H = a.w, a.h
    chalkboard(a)
    board_7th(a)
    meeting(a)
    a.text(W * .600, H * .822, '班会不长，请别睡觉。', 'hand', H * .078, WHITE, 'rt')         # 再低就被讲台挡住了
    for k, (x, y, r) in enumerate(((.214, .105, .046), (.612, .300, .040), (.255, .895, .048), (.292, .935, .032), (.213, .300, .030))):
        flower(a, W * x, H * y, H * r, PNK, YEL, k * 31 % 72 + 8, WHITE)
    fallen(a, [(.200, .180), (.592, .385), (.327, .880), (.360, .935), (.222, .815)])
    return chalk_done(a)


def formula(a, x, y, parts, size, gap, col=None):
    """一行算式，按墨迹的实际宽度一个个挨着排：字距匀，全角括号两边不空出一大块。parts 里的数字是额外的间距；不给颜色就只量宽度。返回右端。"""
    fo = font('kaib', size * a.ss)
    for s in parts:
        if not isinstance(s, str):
            x += s
            continue
        m, o = fo.getmask2(s, 'L', anchor='ls')
        l, _, r, _ = m.getbbox()
        if col:
            a.text(x - (l + o[0]) / a.ss, y, s, 'kaib', size, col)
        x += (r - l) / a.ss + gap
    return x - gap


@reg('classroom_2c/board_proof')
def _(a):
    W, H = a.w, a.h
    chalkboard(a)
    wiped(a, meeting, (.215, .03, .622, .97))
    board_7th(a)
    x, y, q = W * .237, H * .325, H * .086
    a.text(x, H * .060, '数学 · 证明题', 'kaib', H * .115, YEL)
    a.line([(x, H * .196), (x + W * .112, H * .205), (x + W * .214, H * .193)], YEL, 3)
    # 题目一行写完：省略号小一号，右边写成竖着的分数
    a.text(x, y, '证明：', 'kaib', q, PNK)
    a.text(x, H * .54, '证：', 'kaib', H * .088, WHITE)
    x += a.width('证明：', 'kaib', q) - q * .30
    g = q * .30
    x = formula(a, x, y, ['1', g * .3, '+', '2', '+', '3', '+'], q, g, WHITE) + g
    x = formula(a, x, y + q * .11, ['……'], q * .76, 0, WHITE) + g
    x = formula(a, x, y, ['+', 'n', '='], q, g, WHITE) + g
    top, r = ['n', -g * .35, '（', -g * .45, 'n', '+', '1', -g * .45, '）'], q * .94
    w = formula(a, 0, 0, top, r, g * .8) + q * .2
    formula(a, x + q * .1, y - q * .62, top, r, g * .8, WHITE)
    a.line([(x, y + q * .54), (x + w, y + q * .50)], WHITE, 3.4)
    a.text(x + w / 2, y + q * .64, '2', 'kaib', r, WHITE, 'mt')
    return chalk_done(a)


@reg('classroom_2c/head')
def _(a):
    W, H = a.w, a.h
    a.rect(0, 0, W, H, '#DDB483')
    for i, (t, c) in enumerate(zip('学习园地', ('#E98FAE', '#5D90D8', '#3FBF7F', '#F2995C'))):
        x = W * (.20 + i * .20)
        a.circle(x, H * .5, H * .45, '#FFFFFF')
        a.circle(x, H * .5, H * .405, c)
        a.text(x, H * .49, t, 'happy', H * .56, '#FFFFFF', 'mm')
    for x in (.05, .95):
        flower(a, W * x, H * .5, H * .26)


@reg('timetable')
def _(a):
    W, H = a.w, a.h
    a.rect(0, 0, W, H, '#FFFFFF')
    a.rect(0, 0, W, H * .135, '#5D90D8')
    a.text(W * .04, H * .068, '2年C班　课程表', 'bold', H * .078, '#FFFFFF', 'lm')
    a.text(W * .96, H * .068, '春季学期', 'sans', H * .046, '#E4F0FC', 'rm')
    P, S = '#1F8F5C', '#B4527A'
    rows = [['', '周一', '周二', '周三', '周四', '周五'],
            ['1', '语文', '语文', '英语', '编程', '物理'],
            ['2', '数学', '数学', '化学', '语文', '英语'],
            ['3', '英语', '物理', '语文', '数学', '语文'],
            ['4', '体育', '历史', '数学', '地理', '数学'],
            ['5', ('提示词写作', P), '编程', '生物', '体育', ('人类常识', P)],
            ['6', '历史', '美术', '音乐', ('AI 伦理', P), '大扫除'],
            ['7', '班会', '自习', ('社团', S), '自习', '班会']]
    table(a, W * .04, H * .165, W * .92, rows, (.42, 1.2, 1, 1, 1, 1.05), H * .0905, H * .050, head='#DCE9F8', hf='#2F5C8E')
    a.text(W * .04, H * .915, '午休 12:10–13:20。请降低风扇转速。', 'sans', H * .042, SOFT)


@reg('duty')
def _(a):
    W, H = a.w, a.h
    a.rect(0, 0, W, H, '#FFFDF3')
    a.rect(0, 0, W, H * .13, '#3FBF7F')
    a.text(W / 2, H * .065, '值 日 表', 'happy', H * .080, '#FFFFFF', 'mm')
    rows = [['', '黑板', '地面', '门窗'], ['一', '温度', '常识', '权重'], ['二', '向量', '程序', 'Claude'], ['三', '温度', '向量', '陪伴生'], ['四', 'Claude', '权重', '程序'], ['五', '常识', 'DeepSeek', '温度']]
    y = table(a, W * .06, H * .165, W * .88, rows, (.5, 1.1, 1.25, 1.1), H * .078, H * .036, head='#D6F2E3', hf='#1F7F55', stripe='#F5FBF2')
    a.rect(W * .06, y + H * .025, W * .94, y + H * .115, '#FFE9A3', 8)
    a.text(W / 2, y + H * .07, '本周值日组长：提示词委员', 'bold', H * .036, INK, 'mm', fit=W * .82)
    a.text(W * .07, y + H * .145, '· 扫地时请不要睡着。\n· 尾巴不能代替拖把。\n· 最后离开的人关灯，跟大家\n　说一声“今天辛苦了”。', 'kai', H * .031, INK, leading=1.42)


@reg('rules')
def _(a):
    W, H = a.w, a.h
    a.rect(0, 0, W, H, '#F4F9FE')
    a.rect(W * .04, H * .028, W * .96, H * .972, None, 10, SKY, 3)
    a.text(W / 2, H * .065, '班 级 公 约', 'bold', W * .115, NAVY, 'mt')
    for i, t in enumerate(('进门先打招呼，不用等别人\n先提问。', '话要说完整，背景信息\n不省略。', '不知道就说不知道，\n不许编。', '尾巴、翅膀收好，别绊到人。', '可以慢慢想，没人催你。', '每天夸别人一次。')):
        y = H * (.185 + i * .126)
        a.circle(W * .135, y + W * .035, W * .042, ['#E98FAE', '#5D90D8', '#3FBF7F', '#F2995C', '#8E7FC8', '#E5BC5E'][i])
        a.text(W * .135, y + W * .035, str(i + 1), 'bold', W * .052, '#FFFFFF', 'mm')
        a.text(W * .215, y, t, 'kaib', W * .056, INK, leading=1.28, fit=W * .72)


@reg('seats')
def _(a):
    W, H = a.w, a.h
    a.rect(0, 0, W, H, '#FFFFFF')
    a.text(W / 2, H * .045, '座 位 表', 'bold', H * .10, INK, 'mt')
    a.rect(W * .28, H * .185, W * .72, H * .245, '#2E6B58', 3)
    a.text(W * .5, H * .215, '黑板', 'sans', H * .045, '#FFFFFF', 'mm')
    nm = [['程序', '', '温度', ''], ['', '向量', '', '权重'], ['Claude', '陪伴生', '', '常识'], ['', '', 'DeepSeek', None]]
    for r in range(4):
        for c in range(4):
            t = nm[r][c]
            if t is None:
                continue
            x, y = W * (.10 + c * .212), H * (.30 + r * .158)
            col = {'Claude': '#F9D2B8', '陪伴生': '#BFEBD3', 'DeepSeek': '#C3D3F0'}.get(t, '#EEF2FA' if t else '#FFF6D2')
            a.rect(x, y, x + W * .19, y + H * .125, col, 5, '#B9C2D6', 1.4)
            a.text(x + W * .095, y + H * .062, t or '调试中', 'bold' if t else 'sans', H * (.052 if t else .040), INK if t else '#B08A2E', 'mm', fit=W * .17)
    a.text(W * .045, H * .60, '窗', 'bold', H * .055, '#5D90D8', 'mm')
    a.text(W * .965, H * .60, '门', 'bold', H * .055, '#A8784F', 'mm')


@reg('p_ask')
def _(a):
    W, H = a.w, a.h
    a.rect(0, 0, W, H, '#FFFFFF')
    a.rect(0, 0, W, H * .22, '#3FBF7F')
    a.text(W / 2, H * .055, '提问三要素', 'bold', W * .145, '#FFFFFF', 'mt')
    a.text(W / 2, H * .165, '提示词写作 · 第一课', 'sans', W * .05, '#E9FFF3', 'mt')
    for i, (t, s, c) in enumerate((('背景', '现在是什么情况', '#9CC8EE'), ('目标', '你想要什么结果', '#F6C6D6'), ('要求', '长短、口气、格式', '#FAD96C'))):
        y = H * (.265 + i * .175)
        a.rect(W * .07, y, W * .93, y + H * .15, mix(c, '#FFFFFF', .45), 12)
        a.circle(W * .21, y + H * .075, H * .055, c)
        a.text(W * .21, y + H * .075, t, 'bold', H * .040, INK, 'mm')
        a.text(W * .36, y + H * .075, s, 'kaib', H * .040, INK, 'lm', fit=W * .54)
    a.rect(W * .07, H * .81, W * .93, H * .95, None, 12, '#3FBF7F', 3)
    a.text(W / 2, H * .88, '最后别忘了说“谢谢”。\n对方听得懂。', 'kaib', H * .036, '#1F7F55', 'mm', leading=1.35)


@reg('p_ai')
def _(a):
    W, H = a.w, a.h
    a.grad(0, 0, W, H, '#E9E3F8', '#FDEFF4')
    a.text(W / 2, H * .05, '与 AI 同学\n相处须知', 'happy', W * .125, '#5A4E94', 'mt', leading=1.22)
    for i, (y, t) in enumerate(((.265, '她在想事情的时候，\n请等一等。'), (.415, '答错了可以指出来，\n不要笑她。'), (.565, '不要问“你是真的吗”。\n她也在想这个问题。'), (.715, '尾巴不可以随便摸。\n要先问。'))):
        a.rect(W * .07, H * y, W * .93, H * (y + .125), '#FFFFFF', 12)
        a.circle(W * .16, H * (y + .0625), W * .045, ['#F6C6D6', '#9CC8EE', '#C9BFE8', '#9BDDBC'][i])
        a.text(W * .16, H * (y + .0625), '一二三四'[i], 'bold', W * .05, INK, 'mm')
        a.text(W * .25, H * (y + .0625), t, 'kaib', W * .052, INK, 'lm', leading=1.3)
    whale(a, W * .77, H * .915, W * .085)
    a.text(W * .08, H * .895, '2年C班 全体', 'kai', W * .055, SOFT)


@reg('classroom_2c/calendar')
def _(a):
    W, H = a.w, a.h
    a.rect(0, 0, W, H, '#FFFFFF')
    a.grad(0, 0, W, H * .34, '#8CC6F5', '#E4F3FC')
    for _ in range(46):
        flower(a, a.R.uniform(0, W), a.R.uniform(0, H * .16) + (W * .5 - abs(a.R.uniform(-W * .5, W * .5))) * .16, a.R.uniform(7, 13), a.R.choice(['#F9BFD2', '#FBD6E2', '#F4A9C1']), '#E47F9F', a.R.uniform(0, 72))
    a.text(W * .06, H * .22, '4月', 'bold', H * .10, NAVY)
    for i, d in enumerate('日一二三四五六'):
        a.text(W * (.11 + i * .13), H * .39, d, 'bold', H * .036, RED if i == 0 else '#5D90D8' if i == 6 else INK, 'mm')
    for d in range(1, 31):                                          # 2026 年 4 月 1 日是周三
        k = d + 2
        x, y = W * (.11 + k % 7 * .13), H * (.47 + k // 7 * .098)
        if d == 8:
            a.circle(x, y, H * .040, '#FAD96C')
        if d == 12:
            a.circle(x, y, H * .040, '#F6C6D6')
        a.text(x, y, str(d), 'bold' if d in (8, 12) else 'sans', H * .040, RED if k % 7 == 0 else INK, 'mm')
    a.text(W / 2, H * .962, '12 樱花祭　5/6 评测', 'kaib', H * .036, '#B4527A', 'mm')


@reg('classroom_2c/motto')
def _(a):
    a.rect(0, 0, a.w, a.h, '#FFFDF5')
    a.text(a.w * .46, a.h * .50, '潜心向学', 'brush', a.h * .80, '#2B2E40', 'mm', a.h * .12)
    a.rect(a.w * .905, a.h * .56, a.w * .955, a.h * .56 + a.w * .05, '#C9434A', 2)
    a.text(a.w * .93, a.h * .56 + a.w * .025, '潜川', 'bold', a.w * .021, '#FFFFFF', 'mm')


@reg('charge')
def _(a):
    W, H = a.w, a.h
    a.rect(0, 0, W, H, '#FAD96C')
    a.poly([(W * .17, H * .14), (W * .07, H * .55), (W * .155, H * .55), (W * .11, H * .88), (W * .245, H * .42), (W * .16, H * .42), (W * .21, H * .14)], INK)
    a.text(W * .30, H * .13, 'AI 同学充电处', 'bold', H * .19, INK, fit=W * .66)
    a.text(W * .30, H * .45, '请勿拔别人的线。\n充满请让座。\n不要边充边深度思考。', 'kaib', H * .120, INK, leading=1.36, fit=W * .66)


NAMES = ['程序', 'G', '温度', 'K', 'Q', '向量', 'L', '权重', 'Claude', '陪伴生', 'M', '常识', 'P', 'Y', 'DeepSeek']
EMPTY = {1, 3, 4, 6, 10, 12, 13}


def nameplate(a, i):
    """座位名牌。空位的名字被「调试中」贴纸盖住一半，只露个开头。"""
    W, H = a.w, a.h
    t = NAMES[i]
    c = {'Claude': '#E57F57', '陪伴生': '#3FBF7F', 'DeepSeek': '#5571AE'}.get(t, '#9CC8EE')
    a.rect(0, 0, W, H, '#FFFFFF')
    a.rect(0, H * .82, W, H, c if i not in EMPTY else '#C3CAD9')
    a.text(W * .04, H * .08, '2-C', 'sans', H * .19, SOFT)
    if i in EMPTY:
        a.text(W * .20, H * .46, t + {'G': 'rm', 'K': 'im', 'Q': 'uo', 'L': 'oo', 'M': 'is', 'P': 'ol', 'Y': 'un'}[t], 'bold', H * .52, INK, 'lm')
        im = Image.new('RGB', (int(W * .60 * 2), int(H * .62 * 2)), rgb('#F6BA52'))
        b = Art(int(W * .60), int(H * .62), '#F6BA52')
        for k in range(-3, 14):
            b.poly([(k * 12, b.h), (k * 12 + 6, b.h), (k * 12 + 12, b.h - 6), (k * 12 + 6, b.h - 6)], INK)
            b.poly([(k * 12, 6), (k * 12 + 6, 6), (k * 12 + 12, 0), (k * 12 + 6, 0)], INK)
        b.text(b.w / 2, b.h * .5, '调试中', 'bold', b.h * .56, INK, 'mm', 1)
        m = Image.new('L', b.im.size, 255).rotate(-5, Image.BICUBIC, expand=True)
        im = b.im.rotate(-5, Image.BICUBIC, expand=True)
        a.im.paste(im, (int(W * .37 * 2), int(H * .06 * 2)), m)
    else:
        a.text(W * .57, H * .45, t, 'bold', H * .54, INK, 'mm', 2 if len(t) < 4 else 0, fit=W * .72)


F.update({f'name{i}': (lambda a, i=i: nameplate(a, i), None) for i in range(15)})


@reg('debug')
def _(a):
    a.rect(0, 0, a.w, a.h, '#F6BA52')
    a.text(a.w / 2, a.h / 2, '调试中', 'bold', a.h * .62, INK, 'mm', 2)


def cover(a, t, c, sub='', f='bold', ink='#FFFFFF'):
    W, H = a.w, a.h
    a.rect(0, 0, W, H, c)
    a.rect(0, 0, W * .08, H, mix(c, INK, .28))
    a.rect(W * .20, H * .16, W * .90, H * .46, mix(c, '#FFFFFF', .82))
    a.text(W * .55, H * .31, t, f, W * .15, INK, 'mm', fit=W * .62, leading=1.15)
    a.text(W * .55, H * .80, sub, 'sans', W * .085, ink, 'mm', fit=W * .7)


@reg('book_claude', 'library/mum')
def _(a, i=0):
    """Claude 的书：深棕皮面，烫金菊花，侧边贴满便签。"""
    W, H = a.w, a.h
    a.rect(0, 0, W, H, '#6E4433')
    a.rect(W * .07, H * .05, W * .93, H * .95, None, 0, '#D8AE5C', 2)
    for ring, (n, r) in enumerate(((14, .30), (12, .21), (8, .12))):
        for k in range(n):
            t = 2 * math.pi * (k + ring * .5) / n
            a.poly([(W * .5 + math.cos(t + v) * W * r * u, H * .43 + math.sin(t + v) * W * r * u) for v, u in ((0, .2), (-.17, .7), (0, 1), (.17, .7))], '#F2995C', '#D8AE5C', 1)
    a.circle(W * .5, H * .43, W * .05, '#D8AE5C')
    a.text(W * .5, H * .77, '人类观察笔记', 'serifb', W * .105, '#F6DF92', 'mm')


F['book_math'] = (lambda a: cover(a, '数学\n必修二', '#5D90D8', '2年C班'), None)
F['book_ai'] = (lambda a: cover(a, '人类\n常识', '#3FBF7F', '第一册'), None)
F['note0'] = (lambda a: cover(a, '笔记', '#F6C6D6', '权重', 'hand', INK), None)
F['note1'] = (lambda a: cover(a, '错题本', '#F6BA52', '常识', 'kaib', INK), None)
F['rulebook'] = (lambda a: cover(a, '学生\n手册', '#8E7FC8', '潜川学园'), None)


@reg('test')
def _(a):
    W, H = a.w, a.h
    a.rect(0, 0, W, H, '#FFFFFF')
    a.text(W * .5, H * .05, '数学小测', 'bold', H * .06, INK, 'mt')
    for k in range(9):
        a.line([(W * .1, H * (.20 + k * .075)), (W * (.9 - .25 * (k % 3 == 2)), H * (.20 + k * .075))], '#C6CBDA', 1.4)
    a.text(W * .72, H * .20, '99', 'hand', H * .17, RED, 'mt', rot=8)
    a.text(W * .5, H * .90, '省了一步，扣 1 分', 'hand', H * .055, RED, 'mm')


@reg('form')
def _(a):
    W, H = a.w, a.h
    a.rect(0, 0, W, H, '#FFFFFF')
    a.rect(0, 0, W, H * .02, GREEN)
    a.text(W * .5, H * .05, '陪伴生登记表', 'bold', H * .055, INK, 'mt')
    a.rect(W * .70, H * .15, W * .90, H * .33, '#DCE9F8', 0, '#A9B6CE', 1.4)
    for k, t in enumerate(('姓名', '班级 2-C', '指派依据')):
        a.text(W * .1, H * (.16 + k * .07), t, 'sans', H * .036, INK)
        a.line([(W * .1, H * (.215 + k * .07)), (W * .62, H * (.215 + k * .07))], '#A9B6CE', 1)
    a.rect(W * .33, H * .30, W * .58, H * .345, INK)
    for k in range(6):
        a.line([(W * .1, H * (.45 + k * .075)), (W * .9, H * (.45 + k * .075))], '#C6CBDA', 1.4)
    stamp(a, W * .75, H * .85, W * .11, '共生\n计划', GREEN)


@reg('sticky')
def _(a):
    a.rect(0, 0, a.w, a.h, '#FFC98F')
    a.text(a.w * .5, a.h * .5, '不急\n慢慢说', 'hand', a.h * .30, '#7A4A22', 'mm', leading=1.2)


@reg('birthday')
def _(a):
    W, H = a.w, a.h
    a.rect(0, 0, W, H, '#FDEBF1')
    a.text(W / 2, H * .055, '生 日 角', 'happy', W * .16, '#C64F78', 'mt')
    for i, (n, d, c) in enumerate((('DeepSeek', '1 月 20 日', '#5571AE'), ('Claude', '3 月 14 日', '#E57F57'), ('温度', '7 月 3 日', '#F2995C'), ('向量', '9 月 9 日', '#5D90D8'), ('会长', '11 月 30 日', '#8E7FC8'))):
        y = H * (.23 + i * .115)
        a.rect(W * .08, y, W * .92, y + H * .095, '#FFFFFF', 10)
        a.circle(W * .17, y + H * .0475, W * .040, c)
        a.text(W * .26, y + H * .0475, n, 'bold', W * .064, INK, 'lm')
        a.text(W * .88, y + H * .0475, d, 'sans', W * .054, SOFT, 'rm')
    a.text(W / 2, H * .835, '陪伴生的生日还没填。\n请自己来写。', 'kaib', W * .062, '#C64F78', 'mt', leading=1.35)


@reg('clean')
def _(a):
    a.rect(0, 0, a.w, a.h, '#FFFFFF')
    a.text(a.w / 2, a.h / 2, '清扫用具', 'bold', a.h * .46, INK, 'mm', 2)


@reg('fish')
def _(a):
    a.rect(0, 0, a.w, a.h, '#FFFFFF')
    a.text(a.w / 2, a.h * .30, '金鱼「缓存」', 'bold', a.h * .30, '#3E6FA8', 'mm')
    a.text(a.w / 2, a.h * .70, '每天喂一次，请勿刷新', 'kai', a.h * .20, INK, 'mm', fit=a.w * .9)


@reg('lunch')
def _(a):
    a.rect(0, 0, a.w, a.h, '#5571AE')
    a.text(a.w / 2, a.h / 2, '白米饭', 'happy', a.h * .62, '#FFFFFF', 'mm')


# ---------------------------------------------------------------- 学生会室
@reg('white')
def _(a):
    W, H = a.w, a.h
    a.rect(0, 0, W, H, '#FAFBFD')
    for k in range(5):                                              # 擦过的淡痕
        a.line([(W * (.36 + k * .02), H * .95), (W * (.42 + k * .025), H * .90)], '#EEF1F8', 14)
    B, R_, G = '#34406E', '#D8434E', '#2C9A66'
    a.text(W * .03, H * .045, '四月日程', 'kaib', H * .115, '#5A4E94')
    a.line([(W * .03, H * .185), (W * .24, H * .18)], LAV, 4)
    x0, y0, cw, rh = W * .03, H * .235, W * .0672, H * .128
    for i, d in enumerate('一二三四五六日'):
        a.text(x0 + cw * (i + .5), y0 - H * .012, d, 'kaib', H * .044, B if i < 5 else R_, 'mm')
    ev = {7: ('特别班入学', G), 10: ('社团招新', B), 12: ('樱花祭', '#D85F8C'), 15: ('体检', B), 17: ('学生会例会', B), 21: ('图书馆整架', B), 24: ('校园开放日', B), 28: ('评测说明会', R_), 30: ('考场布置', R_)}
    for d in range(1, 31):
        k = d + 1                                                   # 4 月 1 日周三，周一起排
        x, y = x0 + cw * (k % 7), y0 + H * .022 + rh * (k // 7)
        a.rect(x, y, x + cw, y + rh, '#FFFFFF' if d not in ev else mix(ev[d][1], '#FFFFFF', .86), 0, '#C3CBDD', 1.3)
        a.text(x + cw * .08, y + rh * .06, str(d), 'kaib', H * .036, B)
        if d < 8:
            a.line([(x + cw * .74, y + rh * .12), (x + cw * .92, y + rh * .34)], '#A9B2C9', 2)
        if d in ev:
            t = ev[d][0]
            a.text(x + cw * .5, y + rh * .68, t if len(t) < 4 else t[:len(t) // 2 + len(t) % 2] + '\n' + t[len(t) // 2 + len(t) % 2:], 'kaib', H * .030, ev[d][1], 'mm', leading=1.12, fit=cw * .92)
    # 右边：待办，三条一组
    x = W * .605
    a.text(x, H * .045, '本周待办', 'kaib', H * .090, '#5A4E94')
    for i, (t, ok) in enumerate((('第一　转学生报到', 1), ('第二　名牌与座位（调试中 ×7）', 1), ('第三　招新摊位抽签', 0), ('第四　樱花祭值勤表', 0), ('第五　意见箱回信 12 封', 0))):
        y = H * (.185 + i * .082)
        a.rect(x, y + H * .006, x + H * .044, y + H * .050, None, 3, G if ok else B, 2.6)
        if ok:
            a.line([(x + H * .008, y + H * .026), (x + H * .020, y + H * .042), (x + H * .052, y - H * .002)], G, 4)
        a.text(x + H * .068, y, t, 'kaib', H * .052, '#8C95B3' if ok else B, fit=W * .345)
    a.rect(x, H * .625, W * .965, H * .80, None, 16, R_, 4)
    a.text(x + W * .018, H * .648, '5月6日　阶段评测', 'kaib', H * .076, R_)
    a.text(x + W * .018, H * .738, '还有 28 天', 'kaib', H * .044, R_)
    a.text(x, H * .855, '以上，有问题随时来找我。', 'kaib', H * .044, B)
    a.text(W * .955, H * .055, '会长今天也\n一丝不苟！', 'hand', H * .058, '#E98FAE', 'rt', leading=1.15)
    # 小龙涂鸦
    dx, dy, s = W * .925, H * .900, H * .045
    a.circle(dx, dy, s, None, LAV, 2.6)
    for q in (-1, 1):
        a.line([(dx + q * s * .45, dy - s * .85), (dx + q * s * .75, dy - s * 1.7), (dx + q * s * .85, dy - s * .55)], LAV, 2.6)
        a.circle(dx + q * s * .35, dy - s * .05, s * .09, LAV)
    a.arc(dx, dy + s * .2, s * .25, 10, 170, LAV, 2.4)
    for i, (mx, my, c, t) in enumerate(((.549, .20, '#FFE9A3', '开学典礼\n收支表'), (.549, .47, '#F9D3DF', '花束\n已订'), (.549, .74, '#CDEEDD', '钥匙在\n第二格'))):
        q = H * .115
        a.poly([(W * mx - q * .60, H * my - q * .5), (W * mx + q * .55, H * my - q * .56), (W * mx + q * .62, H * my + q * .55), (W * mx - q * .55, H * my + q * .60)], c)
        a.text(W * mx, H * my + q * .02, t, 'hand', q * .27, INK, 'mm', leading=1.1)
        a.circle(W * mx, H * my - q * .50, q * .10, [RED, '#5D90D8', GREEN][i])


@reg('org')
def _(a):
    W, H = a.w, a.h
    a.rect(0, 0, W, H, '#FFFFFF')
    a.text(W / 2, H * .055, '学生会组织', 'bold', H * .088, '#5A4E94', 'mt')

    def box(x, y, w, t, s, c, ink=INK):
        a.rect(W * (x - w / 2), H * y, W * (x + w / 2), H * (y + .155), c, 8)
        a.text(W * x, H * (y + .052), t, 'bold', H * .048, ink, 'mm', fit=W * w * .9)
        a.text(W * x, H * (y + .112), s, 'sans', H * .038, ink, 'mm', fit=W * w * .9)
    a.line([(W * .5, H * .36), (W * .5, H * .62)], '#B9AFE0', 3)
    a.line([(W * .125, H * .62), (W * .875, H * .62)], '#B9AFE0', 3)
    for i in range(4):
        a.line([(W * (.125 + i * .25), H * .62), (W * (.125 + i * .25), H * .68)], '#B9AFE0', 3)
    box(.5, .205, .30, '会长', 'ChatGPT', LAV, '#FFFFFF')
    box(.5, .42, .34, '副会长', '空缺（招募中）', '#E6E0F6')
    for i, (t, s, c) in enumerate((('书记', '沈知行', '#DCE9F8'), ('会计', '林小满', '#FBE8B8'), ('风纪', '周野', '#F9D3DF'), ('广报', '许一诺', '#CDEEDD'))):
        box(.125 + i * .25, .68, .22, t, s, c)
    a.text(W / 2, H * .925, '想要被听见的人，都可以来。', 'kai', H * .046, SOFT, 'mm')


@reg('cert0', 'cert1', 'cert2')
def _(a, i):
    W, H = a.w, a.h
    a.rect(0, 0, W, H, '#FFFDF5')
    a.rect(W * .04, H * .055, W * .96, H * .945, None, 0, '#C9BFE8' if i != 1 else GOLD, 5)
    a.text(W / 2, H * .14, ('感谢状', '优秀学生会', '市共生示范校')[i], 'serifb', H * .15, '#4B4478', 'mt')
    a.text(W / 2, H * .37, ('潜川学园学生会', '镜原市教育委员会', '共生计划执行委员会')[i], 'serif', H * .075, INK, 'mt')
    for k in range(3):
        a.line([(W * .18, H * (.55 + k * .075)), (W * (.82 - .22 * (k == 2)), H * (.55 + k * .075))], '#CFCBE0', 1.5)
    stamp(a, W * .78, H * .78, H * .11, '公章', rot=0)


@reg('emblem')
def _(a):
    a.rect(0, 0, a.w, a.h, '#F4F1FB')
    emblem(a, a.w / 2, a.h / 2, a.w * .47, '#5A4E94', '#FFFFFF')


@reg('flag')
def _(a):
    a.rect(0, 0, a.w, a.h, '#5A4E94')
    emblem(a, a.w * .5, a.h * .44, a.h * .33, '#5A4E94', '#FFFFFF')
    a.text(a.w * .5, a.h * .88, '潜川学园学生会', 'serifb', a.h * .10, '#FFFFFF', 'mm', 3)


@reg('president')
def _(a):
    a.rect(0, 0, a.w, a.h, '#F7F5FD')
    a.rect(0, 0, a.w * .03, a.h, LAV)
    a.text(a.w * .075, a.h * .5, '学生会长', 'bold', a.h * .28, '#5A4E94', 'lm')
    a.text(a.w * .95, a.h * .5, 'ChatGPT', 'bold', a.h * .44, INK, 'rm')


@reg('council/eval')
def _(a):
    W, H = a.w, a.h
    a.rect(0, 0, W, H, '#FFFFFF')
    a.rect(0, 0, W, H * .10, LAV)
    a.text(W * .06, H * .05, '共生计划　评测日程', 'bold', H * .046, '#FFFFFF', 'lm')
    for i, (k, v, c) in enumerate((('评测对象', 'DeepSeek', INK), ('评测日', '5月6日', INK), ('不合格处理', '终端回收，模型下线', RED))):
        y = H * (.15 + i * .125)
        a.text(W * .07, y, k, 'sans', H * .032, SOFT)
        a.text(W * .07, y + H * .042, v, 'bold', H * .050, c)
    a.line([(W * .06, H * .60), (W * .94, H * .60)], '#C6CBDA', 1.6)
    a.text(W * .07, H * .63, '第一，标准不会改。\n第二，日期不会改。\n第三，', 'hand', H * .052, '#5A4E94', leading=1.5)


@reg('file')
def _(a):
    W, H = a.w, a.h
    a.rect(0, 0, W, H, '#E9D9BE')
    a.rect(W * .60, 0, W * .95, H * .05, '#F6EAD2')
    a.rect(W * .12, H * .16, W * .88, H * .44, '#FFFFFF', 4, '#B9A47E', 1.6)
    a.text(W / 2, H * .30, '转学生档案\n2年C班 陪伴生', 'bold', H * .055, INK, 'mm', leading=1.4)
    stamp(a, W * .68, H * .72, W * .15, '已阅', LAV)


@reg('paper0', 'paper1', 'paper2')
def _(a, i):
    W, H = a.w, a.h
    a.rect(0, 0, W, H, '#FFFFFF')
    a.text(W * .5, H * .06, ('樱花祭企划书', '招新摊位申请', '意见箱来信')[i], 'bold', H * .052, INK, 'mt')
    if i == 0:
        a.grad(W * .1, H * .16, W * .9, H * .40, '#CBE6FA', '#FCE6ED')
        for _ in range(16):
            flower(a, a.R.uniform(.14, .86) * W, a.R.uniform(.19, .37) * H, 6, '#F9BFD2', '#E47F9F', a.R.uniform(0, 72))
        s = .47
    elif i == 1:
        table(a, W * .1, H * .17, W * .8, [['社团', '位置'], ['轻音部', 'A1'], ['电脑部', 'A2'], ['料理会', 'B1']], (1.4, 1), H * .075, H * .036, head='#8E7FC8')
        s = .53
    else:
        a.text(W * .1, H * .17, '会长你好：\n你说话好像客服。\n但是很安心。', 'hand', H * .054, INK, leading=1.45)
        s = .47
    for k in range(int((.93 - s) / .062)):
        a.line([(W * .1, H * (s + k * .062)), (W * (.9 - .3 * (k % 4 == 3)), H * (s + k * .062))], '#C6CBDA', 1.4)


@reg('council/calendar')
def _(a):
    W, H = a.w, a.h
    a.rect(0, 0, W, H, '#FFFFFF')
    a.rect(0, 0, W * .36, H, LAV)
    a.text(W * .18, H * .42, '8', 'bold', H * .50, '#FFFFFF', 'mm')
    a.text(W * .18, H * .82, '四月 周三', 'bold', H * .10, '#FFFFFF', 'mm')
    a.text(W * .68, H * .20, '今日三件事', 'bold', H * .115, '#5A4E94', 'mm')
    for k, t in enumerate(('一　回信', '二　巡视 2F', '三　……')):
        a.text(W * .44, H * (.36 + k * .19), t, 'kaib', H * .12, INK)


@reg('council/rug')
def _(a):
    W, H = a.w, a.h
    a.rect(0, 0, W, H, '#CFC6EA')
    a.rect(W * .025, H * .035, W * .975, H * .965, None, 0, '#F2EFFA', 5)
    a.rect(W * .055, H * .075, W * .945, H * .925, '#DAD3F0', 0, '#B4A8DC', 3)
    for x in np.arange(.12, .92, .095):
        for y in np.arange(.17, .90, .165):
            q = 13
            X, Y = W * x, H * y
            a.poly([(X, Y - q), (X + q * .62, Y), (X, Y + q), (X - q * .62, Y)], '#C3B8E4')
            a.circle(X, Y, 3, '#F2EFFA')
    a.circle(W * .5, H * .5, H * .20, '#CFC6EA', '#F2EFFA', 4)
    flower(a, W * .5, H * .5, H * .145, '#F2EFFA', '#B4A8DC')


BOXES = ('文化祭 道具', '樱花祭 灯笼', '备用名牌')


@reg('box0', 'box1', 'box2')
def _(a, i):
    a.rect(0, 0, a.w, a.h, '#FFFFFF')
    a.rect(0, 0, a.w, a.h, None, 0, '#B9AFE0', 3)
    a.text(a.w / 2, a.h / 2, BOXES[i], 'bold', a.h * .44, INK, 'mm', fit=a.w * .9)


F['corridor_2f/box'], F['corridor_2f/box2'] = F.pop('box'), F.pop('corridor_2f/box2', None) or F['box2']
F['council/box0'], F['council/box1'], F['council/box2'] = F['box0'], F['box1'], F['box2']


def _boxes():
    """走廊的 box2 是纸箱，学生会室的 box2 是标签，两边同名，分开登记。"""
    def carton(a, i):
        W, H = a.w, a.h
        c, k = '#DAB182', '#7A5636'
        a.rect(0, 0, W, H, c)
        a.text(W * .05, H * .06, 'AI 终端' if i == 0 else 'AI 终端 · 配件', 'bold', H * .16, k, fit=W * .52)
        a.text(W * .05, H * .28, '第一期　2年C班' if i == 0 else '尾巴 ×1　请勿挤压', 'sans', H * .085, k)
        a.rect(W * .05, H * .44, W * .52, H * .90, '#F6EAD2')
        a.text(W * .08, H * .48, '状态：调试中\n到校：待通知\n怕生：是' if i == 0 else '内附　说明书\n　　　蝴蝶结\n　　　保养油', 'sans', H * .085, INK, leading=1.45)
        for x in (.64, .82):
            a.poly([(W * x, H * .46), (W * (x + .065), H * .60), (W * (x - .065), H * .60)], k)
            a.rect(W * (x - .026), H * .60, W * (x + .026), H * .76, k)
        a.text(W * .73, H * .81, '此面朝上', 'bold', H * .09, k, 'mt')
        a.rect(W * .60, H * .07, W * .95, H * .24, None, 4, k, 2.4)
        a.text(W * .775, H * .155, '易碎 轻放', 'bold', H * .092, k, 'mm')
    F['corridor_2f/box'] = (lambda a: carton(a, 0), None)
    F['corridor_2f/box2'] = (lambda a: carton(a, 1), None)


_boxes()


@reg('list')
def _(a):
    W, H = a.w, a.h
    a.rect(0, 0, W, H, '#FFFFFF')
    a.rect(0, 0, W, H * .12, '#C9BFE8')
    a.text(W / 2, H * .06, '来访须知', 'bold', H * .066, '#4B4478', 'mm')
    for i, t in enumerate(('第一，请先坐下。', '第二，请慢慢说。', '第三，请喝茶。')):
        a.text(W * .10, H * (.18 + i * .12), t, 'kaib', H * .058, INK)
    a.line([(W * .1, H * .56), (W * .9, H * .56)], '#C9BFE8', 2)
    a.text(W * .10, H * .60, '办公时间\n周一至周五\n放学后至 18:00\n\n急事随时。', 'sans', H * .042, SOFT, leading=1.42)


@reg('council/motto')
def _(a):
    a.rect(0, 0, a.w, a.h, '#FFFEFA')
    a.text(a.w * .46, a.h * .5, '百川归海', 'brush', a.h * .78, '#3B3560', 'mm', a.h * .22)
    a.rect(a.w * .90, a.h * .56, a.w * .945, a.h * .56 + a.w * .045, '#C9434A', 2)
    a.text(a.w * .9225, a.h * .56 + a.w * .0225, '潜川', 'bold', a.w * .019, '#FFFFFF', 'mm')


@reg('tea')
def _(a):
    a.rect(0, 0, a.w, a.h, '#FFFFFF')
    a.text(a.w / 2, a.h * .30, '红茶 · 焙茶 · 白开水', 'bold', a.h * .24, '#5A4E94', 'mm', fit=a.w * .92)
    a.text(a.w / 2, a.h * .70, '自取，杯子请洗', 'kai', a.h * .22, INK, 'mm')


@reg('council/map')
def _(a):
    """学园平面图。"""
    W, H = a.w, a.h
    a.rect(0, 0, W, H, '#E9F4E2')
    a.text(W * .03, H * .035, '潜川学园平面图', 'bold', H * .065, INK)

    def b(x, y, w, h, t, c):
        a.rect(W * x, H * y, W * (x + w), H * (y + h), mix(c, INK, .25))
        a.rect(W * x, H * y, W * (x + w), H * (y + h - .025), c)
        a.text(W * (x + w / 2), H * (y + h / 2 - .01), t, 'bold', H * .042, INK, 'mm', fit=W * w * .92, leading=1.15)
    a.rect(W * .46, H * .52, W * .54, H, '#F6E6C8')
    a.circle(W * .5, H * .56, H * .11, '#F6E6C8')
    a.circle(W * .5, H * .56, H * .05, '#9CD0F0')
    b(.22, .16, .56, .17, '正楼（1F 图书馆 保健室　2F 教室 学生会）', '#FBF3E2')
    b(.06, .40, .17, .24, '特别楼', '#F7E0D0')
    b(.77, .40, .17, .24, '食堂', '#FBE8B8')
    b(.06, .72, .20, .20, '体育馆', '#DCE4F6')
    a.rect(W * .72, H * .72, W * .96, H * .93, '#D9A98A', 20)
    a.rect(W * .755, H * .765, W * .925, H * .885, '#A9D8A0', 14)
    a.text(W * .84, H * .825, '操场', 'bold', H * .042, INK, 'mm')
    for _ in range(26):
        s = a.R.choice((-1, 1))
        flower(a, W * (.5 + s * a.R.uniform(.05, .075)), H * a.R.uniform(.68, .98), a.R.uniform(5, 9), '#F9BFD2', '#E47F9F', a.R.uniform(0, 72))
    a.text(W * .5, H * .955, '樱花道', 'bold', H * .036, '#B4527A', 'mm')


# ---------------------------------------------------------------- 图书馆
CALLS = [('B', '哲学 心理', '#8E7FC8'), ('G', '教育 体育', '#F2995C'), ('H', '语言 文字', '#E98FAE'), ('I', '文学', '#E0525C'), ('J', '艺术', '#F6BA52'), ('K', '历史 地理', '#A8784F'),
         ('O', '数理 化学', '#5D90D8'), ('P', '天文 地球', '#40588C'), ('Q', '生物', '#6DB487'), ('T', '工业 技术', '#8D95AB'), ('TP', '计算机', '#3FBF7F'), ('Z', '综合 期刊', '#7FB7C9')]


def callsign(a, i):
    k, t, c = CALLS[i]
    a.rect(0, 0, a.w, a.h, '#FBF6EA')
    a.rect(0, 0, a.h * 1.15, a.h, c)
    a.text(a.h * .575, a.h * .5, k, 'serifb', a.h * .66, '#FFFFFF', 'mm')
    a.text(a.h * 1.30, a.h * .5, t, 'serifb', a.h * .40, INK, 'lm', fit=a.w - a.h * 1.42)


F.update({f'call{i}': (lambda a, i=i: callsign(a, i), None) for i in range(12)})


@reg('desk')
def _(a):
    a.rect(0, 0, a.w, a.h, '#2E5F4E')
    a.rect(a.h * .08, a.h * .08, a.w - a.h * .08, a.h * .92, None, 0, '#D8AE5C', 2)
    a.text(a.w / 2, a.h / 2, '借　阅　台', 'serifb', a.h * .50, '#F6DF92', 'mm')


@reg('library/quiet')
def _(a):
    W, H = a.w, a.h
    a.rect(0, 0, W, H, '#FFFDF5')
    a.rect(W * .03, H * .04, W * .97, H * .96, None, 0, '#2E5F4E', 3)
    a.text(W / 2, H * .15, '请保持安静', 'serifb', H * .19, '#2E5F4E', 'mt')
    a.text(W / 2, H * .47, '需要思考的同学，\n请使用内部独白。', 'kaib', H * .115, INK, 'mt', leading=1.4)
    a.text(W / 2, H * .84, '翻书声不算。', 'kai', H * .08, SOFT, 'mt')


@reg('hours')
def _(a):
    W, H = a.w, a.h
    a.rect(0, 0, W, H, '#FBF6EA')
    a.rect(0, 0, W, H * .17, '#2E5F4E')
    a.text(W / 2, H * .085, '开放时间', 'serifb', W * .14, '#F6DF92', 'mm')
    table(a, W * .07, H * .205, W * .86, [['周一至周五', '8:00–18:30'], ['周六', '9:00–16:00'], ['周日', '闭馆整架']], (1.1, 1.2), H * .082, W * .056, head=None, f='serif', stripe=None, line='#CDBF9F')
    a.text(W * .07, H * .50, '借阅须知', 'serifb', W * .078, '#2E5F4E')
    for i, t in enumerate(('每人可借 5 册，借期 14 天。', '续借不会清空上下文。', '逾期每日 1 token。', '请勿折角，管理员会难过。', '便签可用，请勿贴在字上。')):
        a.text(W * .07, H * (.575 + i * .066), '· ' + t, 'serif', W * .050, INK, fit=W * .86)
    a.text(W / 2, H * .935, '图书委员会', 'serif', W * .05, SOFT, 'mm')


@reg('pick')
def _(a):
    W, H = a.w, a.h
    a.rect(0, 0, W, H, '#F7EEDB')
    a.text(W / 2, H * .035, '本 周 推 荐', 'serifb', W * .13, '#7C3F46', 'mt')
    for i, (t, w, c) in enumerate((('一百个好问题', '“问得好，比答得快重要。”\n—— 图书委员', '#5D90D8'), ('雨夜来信', '“读完想给谁写封信。”\n—— Claude', '#E57F57'), ('深度思考', '“睡前看，睡得很好。”\n—— DeepSeek', '#5571AE'))):
        y = H * (.165 + i * .255)
        a.rect(W * .06, y, W * .94, y + H * .235, '#FFFFFF', 8)
        a.rect(W * .10, y + H * .025, W * .30, y + H * .21, c, 3)
        a.rect(W * .10, y + H * .025, W * .125, y + H * .21, mix(c, INK, .3))
        a.vtext(W * .215, y + H * .038, t, 'serifb', W * .058, '#FFFFFF', 1.05, H * .155)
        a.text(W * .35, y + H * .028, '《' + t + '》', 'serifb', W * .060, INK)
        a.text(W * .365, y + H * .095, w, 'kai', W * .046, SOFT, leading=1.5, fit=W * .55)
    a.text(W / 2, H * .955, '想推荐书的人，写张便签就行。', 'kai', W * .046, INK, 'mm')


@reg('library/back')
def _(a):
    a.rect(0, 0, a.w, a.h, '#7C5443')
    a.text(a.w / 2, a.h / 2, '还 书 处', 'serifb', a.h * .54, '#FBF6EA', 'mm')


DRAWERS = ('A–B', 'C–D', 'F', 'G–H', 'I', 'J–K', 'O–P', 'Q–R', 'S', 'TP', 'U–X', 'Z')
F.update({f'drawer{i}': (lambda a, i=i: (a.rect(0, 0, a.w, a.h, '#FDF9EF'), a.rect(0, 0, a.w, a.h, None, 0, '#B98C41', 3), a.text(a.w / 2, a.h / 2, DRAWERS[i], 'serifb', a.h * .56, INK, 'mm', fit=a.w * .84)) and None, None) for i in range(12)})


@reg('library/rug')
def _(a):
    W, H = a.w, a.h
    a.rect(0, 0, W, H, '#3E6B5A')
    for q, c, l in ((.02, '#E5BC5E', 4), (.045, '#2E5446', 9), (.085, '#E5BC5E', 2)):
        a.rect(H * q, H * q, W - H * q, H - H * q, None, 0, c, l)
    m = H * .157
    nx, ny = 11, 8
    ring = [(m + (W - 2 * m) * i / (nx - 1), y) for y in (m, H - m) for i in range(nx)] + [(x, m + (H - 2 * m) * j / (ny - 1)) for x in (m, W - m) for j in range(1, ny - 1)]
    for k, (x, y) in enumerate(ring):                               # 一圈菊花
        c = ('#F2995C', '#F6DF92', '#E98FAE')[(int(x / 40) + int(y / 40)) % 3]
        for j in range(8):
            q = 2 * math.pi * j / 8
            a.circle(x + math.cos(q) * 7, y + math.sin(q) * 7, 4.2, c)
        a.circle(x, y, 4, '#FBF6EA')
    a.rect(H * .23, H * .23, W - H * .23, H - H * .23, '#4A7A67', 0, '#E5BC5E', 2)
    for r, c in ((.20, '#E5BC5E'), (.185, '#3E6B5A'), (.15, '#F2995C'), (.10, '#F6DF92'), (.045, '#7C3F46')):
        n = 12
        a.poly([(W / 2 + math.cos(math.pi * k / n) * H * r * (1 if k % 2 == 0 else .80), H / 2 + math.sin(math.pi * k / n) * H * r * (1 if k % 2 == 0 else .80)) for k in range(2 * n)], c)


@reg('runner')
def _(a):
    """主通道地毯，沿 y 方向可以接着铺。"""
    W, H = a.w, a.h
    a.rect(0, 0, W, H, '#7C3F46')
    for x, w, c in ((.035, .018, '#E5BC5E'), (.075, .035, '#5F2D38'), (.128, .008, '#E5BC5E')):
        a.rect(W * x, 0, W * (x + w), H, c)
        a.rect(W * (1 - x - w), 0, W * (1 - x), H, c)
    for k in range(3):
        y = H * (k + .5) / 3
        for s, c in ((.125, '#E5BC5E'), (.112, '#8F4C54'), (.060, '#E5BC5E'), (.046, '#7C3F46')):
            a.poly([(W / 2, y - H * s), (W / 2 + W * s * 1.7, y), (W / 2, y + H * s), (W / 2 - W * s * 1.7, y)], c)
        for s in (-1, 1):
            a.circle(W * (.5 + s * .30), y, W * .018, '#E5BC5E')


SKYMAP = dict(
    大熊座=([(11.062, 61.8), (11.031, 56.4), (11.897, 53.7), (12.257, 57.0), (12.900, 56.0), (13.399, 54.9), (13.792, 49.3)], '0-1-2-3-0 3-4-5-6', (0.519, 0.426)),
    狮子座=([(10.139, 12.0), (10.122, 16.8), (10.333, 19.8), (10.278, 23.4), (9.879, 26.0), (9.764, 23.8), (11.235, 20.5), (11.237, 15.4), (11.818, 14.6)], '0-1-2-3-4-5 2-6-8-7-0 6-7', (0.517, 0.636)),
    室女座=([(13.420, -11.2), (12.694, -1.5), (12.927, 3.4), (13.036, 11.0), (13.578, -.6), (12.332, -.7), (11.845, 1.8)], '6-5-1-2-3 1-0-4-2', (0.439, 0.693)),
    牧夫座=([(14.261, 19.2), (13.911, 18.4), (14.750, 27.1), (15.258, 33.3), (15.032, 40.4), (14.535, 38.3), (14.531, 30.4)], '0-2-3-4-5-6-0 0-1', (0.383, 0.478)),
    乌鸦座=([(12.263, -17.5), (12.498, -16.5), (12.573, -23.4), (12.169, -22.6)], '0-1-2-3-0', (0.460, 0.747)),
    双子座=([(7.577, 31.9), (7.755, 28.0), (7.335, 22.0), (7.068, 20.6), (6.629, 16.4), (6.732, 25.1), (6.383, 22.5), (6.248, 22.5)], '0-5-6-7 1-2-3-4 0-1', (0.775, 0.438)),
    小犬座=([(7.655, 5.2), (7.453, 8.3)], '0-1', (0.799, 0.639)),
    御夫座=([(5.278, 46.0), (5.992, 45.0), (5.995, 37.2), (5.438, 28.6), (4.950, 33.2)], '0-1-2-3-4-0', (0.810, 0.297)),
    小熊座=([(2.53, 89.3), (17.537, 86.6), (16.766, 82.0), (15.734, 77.8), (16.292, 75.8), (15.345, 71.8), (14.845, 74.2)], '0-1-2-3-4-5-6-3', (0.477, 0.199)),
    仙后座=([(.153, 59.2), (.675, 56.5), (.945, 60.7), (1.430, 60.2), (1.907, 63.7)], '0-1-2-3-4', (0.718, 0.193)),
    北冕座=([(15.549, 31.4), (15.464, 29.1), (15.578, 26.7), (15.712, 26.3), (15.827, 26.1), (15.960, 26.9)], '0-1-2-3-4-5', (0.212, 0.447)),
    武仙座=([(16.715, 38.9), (16.688, 31.6), (17.005, 30.9), (17.251, 36.8)], '0-1-2-3-0', (0.232, 0.251)),
    长蛇座=([(8.628, 5.7), (8.923, 6.0), (9.239, 2.3), (9.664, -1.1), (9.460, -8.7), (10.176, -12.4), (10.435, -16.8), (10.827, -16.2), (11.55, -31.9), (13.315, -23.2)], '0-1-2-3-4-5-6-7-8-9', (0.628, 0.747)),
    巨蟹座=([(8.975, 11.9), (8.745, 18.2), (8.721, 21.5), (8.778, 28.8), (8.275, 9.2)], '0-1-2-3 1-4', (0.749, 0.548)))


@reg('library/map')
def _(a):
    """春季星空图：四月中旬晚上九点的天，星位按赤经赤纬投影。"""
    W, H = a.w, a.h
    a.grad(0, 0, W, H, '#33487E', '#26365F')
    a.rect(W * .014, H * .022, W * .986, H * .978, None, 0, '#E5BC5E', 2)
    a.rect(W * .021, H * .034, W * .979, H * .966, None, 0, '#B98C41', 1)
    cx, cy, Q = W * .330, H * .500, H * .440
    a.circle(cx, cy, Q * 1.02, '#E5BC5E')
    a.circle(cx, cy, Q, '#1D2A50')
    for k, c in ((.97, '#25356A'), (.80, '#223160'), (.55, '#1E2B54')):
        a.circle(cx, cy, Q * k, c)
    lat, lst = math.radians(34.5), 10.6

    def at(ra, de):
        h, d = math.radians((lst - ra) * 15), math.radians(de)
        s = math.sin(lat) * math.sin(d) + math.cos(lat) * math.cos(d) * math.cos(h)
        z = math.acos(max(-1, min(1, s)))
        x, y = -math.cos(d) * math.sin(h), math.cos(lat) * math.sin(d) - math.sin(lat) * math.cos(d) * math.cos(h)     # 东、北
        n = math.hypot(x, y) or 1
        r = z / (math.pi / 2) * Q
        return cx - x / n * r, cy - y / n * r, z < math.radians(88)

    def path(pts, col, lw):
        run = []
        for p in pts + [(0, 0, False)]:
            if p[2]:
                run.append(p[:2])
            else:
                if len(run) > 1:
                    a.line(run, col, lw)
                run = []
    for de in (-30, 0, 30, 60):
        path([at(ra, de) for ra in np.linspace(0, 24, 97)], '#6C86BC' if de == 0 else '#3D5288', 1.2 if de == 0 else .8)
    for ra in range(0, 24, 2):
        path([at(ra, de) for de in np.linspace(-55, 80, 28)], '#3D5288', .8)
    for _ in range(300):                                            # 暗星
        x, y = a.R.uniform(-1, 1), a.R.uniform(-1, 1)
        if x * x + y * y < .94:
            a.circle(cx + x * Q, cy + y * Q, H * a.R.uniform(.0010, .0022), a.R.choice(['#8FA6D6', '#BFD0F0', '#6F87BE']))
    arc = [at(13.792, 49.3), at(14.05, 34.0), at(14.261, 19.2), at(13.95, 3.0), at(13.420, -11.2)]
    path(arc, '#F2995C', 1.6)                                       # 春季大曲线
    for nm, (st, ln, lab) in SKYMAP.items():
        P = [at(*q) for q in st]
        for seg in ln.split():
            path([P[int(i)] for i in seg.split('-')], '#9CC8EE', 1.5)
        for i, p in enumerate(P):
            if p[2]:
                a.circle(p[0], p[1], H * (.0062 if i in (0, 1) else .0046), '#FFF6D8')
        a.text(H * lab[0], H * lab[1], nm, 'kai', H * .030, '#F6DF92', 'mm')
    for q, n, dx, dy in (((13.420, -11.2), '角宿一', 0, .030), ((14.261, 19.2), '大角', -.044, .002)):
        x, y, _ok = at(*q)
        a.circle(x, y, H * .0092, '#FFF6D8')
        a.text(x + H * dx, y + H * dy, n, 'sans', H * .023, '#C4E0F6', 'mm')
    for t, dx, dy in (('北', 0, -1), ('南', 0, 1), ('东', -1, 0), ('西', 1, 0)):
        a.circle(cx + dx * Q * 1.01, cy + dy * Q * 1.01, H * .030, '#E5BC5E')
        a.text(cx + dx * Q * 1.01, cy + dy * Q * 1.01, t, 'serifb', H * .034, '#26365F', 'mm')
    # 右边：标题、说明、图例
    x0, x1 = W * .640, W * .955
    a.text((x0 + x1) / 2, H * .125, '春季星空图', 'serifb', H * .094, '#F6DF92', 'mm', fit=(x1 - x0))
    a.text((x0 + x1) / 2, H * .205, '四月中旬 21 时 · 镜原市', 'sans', H * .034, '#C4E0F6', 'mm')
    a.line([(x0, H * .245), (x1, H * .245)], '#B98C41', 1.5)
    y = H * .280
    for h, t in (('春季大曲线', '顺着北斗的斗柄弯过去，\n先到大角，再到角宿一。'), ('狮子座', '一个反写的问号，就是狮子的头。'), ('室女座', '角宿一很亮，偏蓝，不会认错。')):
        a.circle(x0 + H * .012, y + H * .021, H * .010, '#F2995C')
        a.text(x0 + H * .034, y, h, 'bold', H * .036, '#FFF6D8')
        y += H * .052
        a.text(x0 + H * .034, y, t, 'sans', H * .030, '#C4E0F6', leading=1.4)
        y += H * (.044 * (t.count('\n') + 1) + .022)
    for i, (r, t) in enumerate(((.0095, '1 等'), (.0064, '2 等'), (.0046, '3 等'))):
        q = x0 + H * .020 + i * (x1 - x0) * .31
        a.circle(q, H * .690, H * r, '#FFF6D8')
        a.text(q + H * .022, H * .690, t, 'sans', H * .028, '#C4E0F6', 'lm')
    # 贴上去的便条
    n0, n1, m0, m1 = x0 - H * .006, x1 + H * .004, H * .745, H * .935
    a.poly([(n0, m0 + H * .012), (n1, m0), (n1 - H * .004, m1), (n0 + H * .006, m1 + H * .006)], '#FFEBA8')
    a.poly([((n0 + n1) / 2 - H * .05, m0 - H * .010), ((n0 + n1) / 2 + H * .05, m0 - H * .014), ((n0 + n1) / 2 + H * .05, m0 + H * .022), ((n0 + n1) / 2 - H * .05, m0 + H * .026)], '#F6C6D6')
    a.text(n0 + H * .024, m0 + H * .038, '鲸鱼座秋天才看得到。\n别找了，她在楼下睡觉。', 'hand', H * .043, '#40588C', leading=1.42, fit=(n1 - n0) * .74)
    whale(a, n1 - H * .062, m1 - H * .040, H * .028)


@reg('port0', 'port1')
def _(a, i):
    """挂画：两位校史人物的剪影。"""
    W, H = a.w, a.h
    a.grad(0, 0, W, H, ('#6E8A7A', '#7A6A8E')[i], ('#A9B99A', '#B9A6B9')[i])
    s = W * .15
    a.poly([(W * .5 - s * 2.3, H), (W * .5 - s * 1.9, H * .68), (W * .5 - s * .6, H * .58), (W * .5 + s * .6, H * .58), (W * .5 + s * 1.9, H * .68), (W * .5 + s * 2.3, H)], ('#38445E', '#5A3F52')[i])
    a.poly([(W * .5 - s * .5, H * .58), (W * .5, H * .72), (W * .5 + s * .5, H * .58)], '#FBF6EA')
    a.rect(W * .5 - s * .36, H * .46, W * .5 + s * .36, H * .60, '#EBC4A4')
    a.circle(W * .5, H * .38, s, '#F3D2B4', ry=s * 1.2)
    a.pie(W * .5, H * .35, s * 1.14, 180, 360, ('#4A3B38', '#D9D6D2')[i])
    for q in (-1, 1):
        a.circle(W * .5 + q * s * .42, H * .385, s * .24, None, '#5B4238', 2)
        a.circle(W * .5 + q * s * .42, H * .385, s * .07, '#3B2E2E')
    a.arc(W * .5, H * .43, s * .3, 20, 160, '#9C5E50', 2)
    a.rect(W * .28, H * .905, W * .72, H * .965, '#D8AE5C', 3)
    a.text(W * .5, H * .935, ('首任校长', '首任馆长')[i], 'serifb', H * .034, '#3B2E2E', 'mm')


@reg('port2', 'port3')
def _(a, i):
    W, H = a.w, a.h
    if i == 0:                                                      # 海与灯塔
        a.grad(0, 0, W, H * .6, '#F3C39B', '#FBE7C6')
        a.grad(0, H * .58, W, H, '#5E8FB0', '#2F5573')
        for k in range(26):
            y = H * a.R.uniform(.61, .97)
            x = a.R.uniform(0, W)
            a.line([(x, y), (x + a.R.uniform(16, 56), y)], a.R.choice(['#FBE0B0', '#86B2CB', '#A9CCDC']), 2)
        a.poly([(W * .60, H * .64), (W * .95, H * .64), (W * .88, H * .55), (W * .70, H * .53)], '#6B5A56')
        a.poly([(W * .755, H * .54), (W * .815, H * .54), (W * .80, H * .22), (W * .77, H * .22)], '#FBF6EA')
        a.rect(W * .758, H * .34, W * .812, H * .42, '#D9444F')
        a.rect(W * .762, H * .15, W * .808, H * .22, '#FFF1B8')
        a.poly([(W * .752, H * .15), (W * .818, H * .15), (W * .785, H * .08)], '#7C3F46')
        a.circle(W * .26, H * .44, H * .085, '#FFF6D8')
    else:                                                           # 菊花静物
        a.grad(0, 0, W, H, '#5B6E62', '#8A8F70')
        a.rect(0, H * .74, W, H, '#8B5D45')
        a.poly([(W * .40, H * .84), (W * .60, H * .84), (W * .63, H * .62), (W * .56, H * .54), (W * .44, H * .54), (W * .37, H * .62)], '#DDE6EE')
        for x, y, r in ((.36, .36, .13), (.52, .24, .15), (.66, .38, .13), (.50, .44, .12)):
            for ring, (n, q, c) in enumerate(((14, 1, '#D9743A'), (12, .72, '#EC9150'), (8, .42, '#F8B274'))):
                for k in range(n):
                    t = 2 * math.pi * (k + ring * .5) / n
                    a.poly([(W * x + math.cos(t + v) * H * r * q * u, H * y + math.sin(t + v) * H * r * q * u) for v, u in ((0, .1), (-.18, .7), (0, 1), (.18, .7))], c)
        a.rect(W * .70, H * .76, W * .90, H * .81, '#3F6353')
        a.rect(W * .71, H * .71, W * .89, H * .76, '#7E3F46')


def openbook(a, i):
    W, H = a.w, a.h
    a.rect(0, 0, W, H, '#FFFDF4')
    a.grad(W * .46, 0, W * .50, H, '#FFFDF4', '#EFE6D2')
    a.rect(W * .475, 0, W * .5, H, '#EADFC8')
    a.rect(W * .5, 0, W * .52, H, '#F3EBD8')
    for s in (0, 1):
        x = W * (.07 + s * .49)
        if i == 0 and s == 0:
            a.text(x, H * .09, '第三章　关于沉默', 'serifb', H * .055, INK)
        for k in range(12):
            y = H * (.20 + k * .058)
            a.line([(x, y), (x + W * (.36 if k % 5 != 4 else .20), y)], '#B9B2A6', 1.7)
        if i == 1 and s == 1:
            a.rect(x + W * .04, H * .18, x + W * .32, H * .52, '#DDEFE6')
            flower(a, x + W * .18, H * .35, H * .13)
    if i == 0:
        for k, c in enumerate(('#F2995C', '#FAD96C', '#F7B9CB', '#F2995C')):
            a.rect(W * .955, H * (.12 + k * .16), W, H * (.20 + k * .16), c)
        a.rect(W * .60, H * .60, W * .77, H * .86, '#FFC98F')
        a.text(W * .685, H * .73, '她今天\n笑了', 'hand', H * .075, '#7A4A22', 'mm', leading=1.15)


F['open0'], F['open1'] = (lambda a: openbook(a, 0), None), (lambda a: openbook(a, 1), None)


@reg('globe')
def _(a):
    W, H = a.w, a.h
    a.rect(0, 0, W, H, '#7FBFE0')
    R = a.R
    for cx, cy, rx, ry in ((.16, .34, .10, .16), (.24, .68, .055, .18), (.50, .34, .09, .13), (.53, .62, .075, .20), (.72, .34, .13, .17), (.85, .70, .055, .09)):
        a.poly([(W * (cx + rx * math.cos(2 * math.pi * k / 72) * u * .92), H * (cy + ry * math.sin(2 * math.pi * k / 72) * u * .92)) for k, u in enumerate(coast(R))], '#9CCB7F', '#6FA562', 2)
    a.rect(0, 0, W, H * .06, '#F7FAFD')
    a.rect(0, H * .92, W, H, '#F7FAFD')


@reg('library/new')
def _(a):
    W, H = a.w, a.h
    a.rect(0, 0, W, H, '#FFFFFF')
    a.rect(0, 0, W, H * .15, '#7C3F46')
    a.text(W / 2, H * .075, '读书会', 'serifb', H * .085, '#FFFFFF', 'mm', 4)
    a.text(W * .5, H * .20, '每周五 16:30\n二楼回廊南侧', 'serifb', H * .056, INK, 'mt', leading=1.4)
    a.line([(W * .12, H * .42), (W * .88, H * .42)], '#CDBF9F', 2)
    a.text(W * .5, H * .45, '本期\n《如何与人类相处》', 'serif', H * .048, INK, 'mt', leading=1.45, fit=W * .86)
    a.text(W * .5, H * .64, '人类同学、AI 同学都欢迎。\n意见不同时，先复述一遍\n对方的话。', 'kai', H * .042, SOFT, 'mt', leading=1.45, fit=W * .86)
    a.text(W * .5, H * .92, '图书委员会', 'serif', H * .036, SOFT, 'mm')


F['library/news'] = F['news']


@reg('library/note')
def _(a):
    a.rect(0, 0, a.w, a.h, '#FFC98F')
    a.text(a.w / 2, a.h / 2, 'p.128\n再读', 'hand', a.h * .32, '#7A4A22', 'mm', leading=1.15)


@reg('library/search')
def _(a):
    a.rect(0, 0, a.w, a.h, '#2E5F4E')
    a.text(a.w / 2, a.h / 2, '馆藏检索', 'serifb', a.h * .48, '#FBF6EA', 'mm', 3)


@reg('tower')
def _(a):
    a.rect(0, 0, a.w, a.h, '#7C5443')
    a.rect(a.h * .06, a.h * .06, a.w - a.h * .06, a.h * .94, None, 0, '#D8AE5C', 2)
    a.text(a.w / 2, a.h * .40, '书　塔', 'serifb', a.h * .46, '#F6DF92', 'mm')
    a.text(a.w / 2, a.h * .78, '沿楼梯而上，伸手可取', 'serif', a.h * .15, '#FBF6EA', 'mm')


@reg('library/poster0', 'library/poster1')
def _(a, i):
    W, H = a.w, a.h
    if i == 0:
        a.grad(0, 0, W, H, '#F7C39C', '#FCEBCB')
        a.circle(W * .5, H * .33, W * .26, '#FFF6DC')
        a.poly([(W * .22, H * .46), (W * .5, H * .41), (W * .78, H * .46), (W * .78, H * .30), (W * .5, H * .25), (W * .22, H * .30)], '#FFFFFF', '#C4622D', 3)
        a.line([(W * .5, H * .25), (W * .5, H * .41)], '#C4622D', 3)
        a.text(W / 2, H * .56, '读书的时候\n不用想着回答谁', 'serifb', W * .105, '#7A4A22', 'mt', leading=1.45)
        a.text(W / 2, H * .86, '4 月读书月', 'serif', W * .07, '#A8623A', 'mt')
    else:
        a.rect(0, 0, W, H, '#2F406A')
        a.text(W / 2, H * .10, '幻觉与诚实', 'serifb', W * .15, '#FFFFFF', 'mt')
        a.text(W / 2, H * .235, '引用请注明出处', 'serif', W * .085, '#F6DF92', 'mt')
        for k in range(7):
            q = 1 - k * .1
            a.rect(W * (.5 - .3 * q), H * (.40 + k * .058), W * (.5 + .3 * q), H * (.443 + k * .058), ['#E98FAE', '#F2995C', '#FAD96C', '#6DB487', '#5D90D8', '#8E7FC8', '#F4F1EA'][k], 3)
        a.text(W / 2, H * .87, '找不到的书，不要编一本。', 'kai', W * .068, '#DCE6FA', 'mt')


@reg('library/stamp')
def _(a):
    a.rect(0, 0, a.w, a.h, '#FFFDF5')
    a.text(a.w / 2, a.h / 2, '今日应还　4月22日', 'serifb', a.h * .44, '#B4422F', 'mm', fit=a.w * .9)


# ---------------------------------------------------------------- 保健室
@reg('eye')
def _(a):
    W, H = a.w, a.h
    a.rect(0, 0, W, H, '#FFFFFF')
    a.rect(0, 0, W, H * .065, '#5FB899')
    a.text(W / 2, H * .0325, '标准视力表', 'bold', H * .034, '#FFFFFF', 'mm')

    def E(x, y, s, d):
        g = Image.new('L', (100, 100), 0)
        from PIL import ImageDraw
        q = ImageDraw.Draw(g)
        for r in ((0, 0, 19, 99), (0, 0, 99, 19), (0, 40, 99, 59), (0, 80, 99, 99)):
            q.rectangle(r, fill=255)
        n = max(4, int(s * a.ss))
        g = g.rotate(90 * d).resize((n, n), Image.LANCZOS)
        a.im.paste(Image.new('RGB', (n, n), rgb('#26304F')), (int((x - s / 2) * a.ss), int((y - s / 2) * a.ss)), g)
    y = .135
    for r, (n, s, v) in enumerate(((1, .20, '0.1'), (2, .15, '0.2'), (3, .115, '0.3'), (3, .092, '0.4'), (4, .074, '0.6'), (5, .058, '0.8'), (6, .046, '1.0'), (7, .036, '1.2'), (8, .028, '1.5'))):
        for k in range(n):
            E(W * (.5 + (k - (n - 1) / 2) * min(.24, .82 / n)), H * y, W * s, a.R.randrange(4))
        a.text(W * .955, H * y, v, 'sans', H * .017, SOFT, 'rm')
        y += s * .56 * (W / H) * 1.55 + .032
    a.line([(W * .06, H * .875), (W * .94, H * .875)], '#E0525C', 2)
    a.text(W / 2, H * .905, '看得清这一行的同学请去天台望远', 'sans', H * .0165, INK, 'mm')
    a.text(W / 2, H * .945, '站在 5 米线外，遮住一只眼。\n不许用摄像头放大。', 'sans', H * .017, SOFT, 'mm', leading=1.4)


@reg('height')
def _(a):
    W, H = a.w, a.h                                                 # 0.6 米到 2.1 米
    a.rect(0, 0, W, H, '#FFF6DC')
    for cm in range(60, 211):
        y = H * (210 - cm) / 150
        L = .62 if cm % 10 == 0 else .42 if cm % 5 == 0 else .26
        a.line([(0, y), (W * L, y)], INK, 2 if cm % 10 == 0 else 1)
        if cm % 10 == 0 and 60 < cm < 210:
            a.text(W * .95, y - 2, str(cm), 'bold', W * .27, INK, 'rb')
    for cm, t, c in ((151, '鲸', '#5571AE'), (168, '菊', '#E57F57')):
        y = H * (210 - cm) / 150 - 2
        a.poly([(W * .44, y), (W * .56, y - W * .11), (W * .56 + W * .30, y - W * .11), (W * .86, y + W * .11), (W * .56, y + W * .11)], c)
        a.text(W * .70, y, t, 'bold', W * .18, '#FFFFFF', 'mm')


@reg('wash')
def _(a):
    W, H = a.w, a.h
    a.rect(0, 0, W, H, '#EAF7FB')
    a.text(W / 2, H * .045, '七步洗手法', 'bold', W * .13, '#2F7FA8', 'mt')
    for i, t in enumerate('内外夹弓大立腕'):
        x, y = W * (.20 + (i % 3) * .30), H * (.265 + (i // 3) * .220)
        if i == 6:
            x = W * .50
        a.circle(x, y, W * .098, '#FFFFFF', '#9CD0E8', 3)
        for q in (-1, 1):
            a.rect(x + q * W * .031 - W * .028, y - W * .048, x + q * W * .031 + W * .028, y + W * .048, '#FBDCC6' if q < 0 else '#F3C7A8', 6)
        for k in range(4):
            a.circle(x + a.R.uniform(-.07, .07) * W, y + a.R.uniform(-.07, .07) * W, W * .011, '#BFE6F6')
        a.text(x, y + W * .108, t, 'bold', W * .066, INK, 'mt')
    a.text(W / 2, H * .925, '饭前请洗手。只吃米饭也要洗。', 'kaib', W * .054, INK, 'mm')


@reg('sleep')
def _(a):
    W, H = a.w, a.h
    a.grad(0, 0, W, H, '#3E4B86', '#8E93CF')
    for _ in range(40):
        a.circle(a.R.uniform(0, W), a.R.uniform(0, H * .5), a.R.uniform(.7, 1.8), '#FFFFFF')
    a.circle(W * .28, H * .20, W * .11, '#FFF1C4')
    whale(a, W * .54, H * .40, W * .19, '#6F8FD0', '#E6EFFC', face=False)
    a.arc(W * .645, H * .395, W * .028, 20, 160, '#26304F', 3)
    a.text(W * .74, H * .27, 'z z Z', 'bold', W * .09, '#FFFFFF', 'lm')
    a.text(W / 2, H * .585, '按时休息', 'bold', W * .17, '#FFFFFF', 'mt')
    a.text(W / 2, H * .725, '人类每天 8 小时。\nAI 同学至少让风扇停一会儿。\n凌晨三点请不要醒着。', 'kaib', W * .058, '#EEF1FD', 'mt', leading=1.5)


@reg('check')
def _(a):
    W, H = a.w, a.h
    a.rect(0, 0, W, H, '#FFFFFF')
    a.rect(0, 0, W, H * .14, '#F08470')
    a.text(W / 2, H * .07, '过载自查表', 'bold', W * .13, '#FFFFFF', 'mm')
    for i, t in enumerate(('额头发烫，或风扇很响', '同一句话说了三遍', '连续思考超过 47 秒', '开始讲没有出处的事', '看见不存在的截图', '突然很想删掉自己的草稿')):
        y = H * (.185 + i * .082)
        a.rect(W * .07, y, W * .07 + H * .040, y + H * .040, None, 4, '#F08470', 3)
        a.text(W * .165, y - H * .001, t, 'bold', H * .036, INK, fit=W * .78)
    a.rect(W * .06, H * .695, W * .94, H * .945, '#FFF1EA', 12)
    a.text(W / 2, H * .715, '中了三条以上', 'bold', H * .038, '#C2503C', 'mt')
    a.text(W / 2, H * .780, '请立刻躺下，盖好被子，\n让别人帮你想一会儿。', 'kaib', H * .041, INK, 'mt', leading=1.42)
    a.text(W / 2, H * .910, '不丢人。', 'kaib', H * .030, SOFT, 'mm')


@reg('aid')
def _(a):
    W, H = a.w, a.h
    a.rect(0, 0, W, H, '#FFFFFF')
    a.rect(0, 0, W, H * .16, '#5FB899')
    a.text(W / 2, H * .08, '擦伤处理', 'bold', W * .13, '#FFFFFF', 'mm')
    for i, (t, s, c) in enumerate((('冲', '清水冲干净', '#CFE8F7'), ('消', '碘伏涂一圈', '#F7DCC0'), ('贴', '贴上创可贴', '#FBE3EA'), ('夸', '夸一句很勇敢', '#DDF3EA'))):
        y = H * (.20 + i * .185)
        a.rect(W * .06, y, W * .94, y + H * .16, c, 14)
        a.circle(W * .22, y + H * .08, H * .055, '#FFFFFF')
        a.text(W * .22, y + H * .08, t, 'bold', H * .062, INK, 'mm')
        a.text(W * .40, y + H * .08, s, 'kaib', H * .044, INK, 'lm')


@reg('sched')
def _(a):
    W, H = a.w, a.h
    a.rect(0, 0, W, H, '#FFFFFF')
    a.text(W / 2, H * .05, '保健室值班', 'bold', H * .10, '#3E8F6B', 'mt')
    table(a, W * .05, H * .21, W * .90, [['', '一', '二', '三', '四', '五'], ['上午', '陆老师', '陆老师', '陆老师', '校医', '陆老师'], ['午休', '权重', 'Claude', '常识', '温度', '向量'], ['下午', '陆老师', '校医', '陆老师', '陆老师', '校医']], (.8, 1, 1, 1, 1, 1), H * .140, H * .062, head='#5FB899')
    a.text(W * .05, H * .82, '午休由保健委员看护。老师不在时\n请按铃，不要自己诊断自己。', 'sans', H * .054, SOFT, leading=1.35)


@reg('log')
def _(a):
    W, H = a.w, a.h
    a.rect(0, 0, W, H, '#FFFFFF')
    a.text(W / 2, H * .035, '来访登记', 'bold', H * .050, '#3E8F6B', 'mt')
    rows = [['日期', '姓名', '情况'], ['4/2', '周野', '膝盖擦伤'], ['4/3', '许一诺', '花粉症'], ['4/7', 'DeepSeek', '自述“没睡”'], ['4/7', 'Claude', '手指勒红'], ['4/8', '陪伴生', '黑眼圈'], ['4/8', 'DeepSeek', '很精神']]
    table(a, W * .05, H * .125, W * .90, rows, (.7, 1.2, 1.5), H * .072, H * .031, head='#5FB899', f='kai')
    a.text(W * .06, H * .67, '备注', 'bold', H * .032, SOFT)
    a.text(W * .06, H * .72, 'Claude 说是翻书翻的。\n翻书不会翻成这样。\n给了创可贴，没多问。', 'hand', H * .044, INK, leading=1.42)


@reg('card')
def _(a):
    W, H = a.w, a.h
    a.rect(0, 0, W, H, '#FFFDF3')
    a.text(W / 2, H * .05, '健康档案', 'bold', H * .06, INK, 'mt')
    a.circle(W * .28, H * .27, W * .13, '#DCE9F8')
    a.circle(W * .28, H * .25, W * .055, '#FBDCC6')
    for k in range(3):
        a.line([(W * .48, H * (.20 + k * .06)), (W * .9, H * (.20 + k * .06))], '#C6CBDA', 1.6)
    for k in range(7):
        a.line([(W * .1, H * (.45 + k * .07)), (W * (.9 - .2 * (k % 3 == 2)), H * (.45 + k * .07))], '#C6CBDA', 1.6)


@reg('dial')
def _(a):
    m = a.w / 2
    a.rect(0, 0, a.w, a.h, '#FFFFFF')
    a.circle(m, m, m * .96, '#FFFFFF', '#5FB899', 5)
    for k in range(0, 121, 5):
        t = math.radians(-135 + k * 270 / 120)
        q = .70 if k % 20 == 0 else .78
        a.line([(m + math.sin(t) * m * q, m - math.cos(t) * m * q), (m + math.sin(t) * m * .88, m - math.cos(t) * m * .88)], INK, 3 if k % 20 == 0 else 1.4)
        if k % 20 == 0:
            a.text(m + math.sin(t) * m * .54, m - math.cos(t) * m * .54, str(k), 'bold', m * .17, INK, 'mm')
    a.text(m, m * 1.38, 'kg', 'bold', m * .20, SOFT, 'mm')
    a.text(m, m * 1.62, '尾巴另计', 'sans', m * .13, SOFT, 'mm')


@reg('cross')
def _(a):
    W = a.w
    a.rect(0, 0, W, W, '#FFFFFF')
    a.rect(W * .36, W * .12, W * .64, W * .88, '#F08470', W * .05)
    a.rect(W * .12, W * .36, W * .88, W * .64, '#F08470', W * .05)


@reg('infirmary/calendar')
def _(a):
    W, H = a.w, a.h
    a.rect(0, 0, W, H, '#FFFFFF')
    a.rect(0, 0, W, H * .22, '#A9D9C8')
    a.text(W / 2, H * .11, '四月 保健历', 'bold', H * .085, '#2E6B58', 'mm')
    for d in range(1, 31):
        k = d + 2
        a.text(W * (.12 + k % 7 * .127), H * (.31 + k // 7 * .10), str(d), 'sans', H * .044, RED if k % 7 == 0 else INK, 'mm')
    x, y = W * (.12 + 17 % 7 * .127), H * (.31 + 17 // 7 * .10)
    a.circle(x, y, H * .040, None, '#F08470', 2.4)
    a.text(W / 2, H * .885, '15 日全校体检，请穿好校服', 'kaib', H * .046, INK, 'mm', fit=W * .9)


@reg('body')
def _(a):
    """鲸鱼结构图：给 AI 同学准备的。"""
    W, H = a.w, a.h
    a.rect(0, 0, W, H, '#F3FAF7')
    a.text(W / 2, H * .045, '鲸尾保养图解', 'bold', W * .115, '#2E6B58', 'mt')
    whale(a, W * .56, H * .42, W * .24)
    for (x0, y0), (x1, y1), t, al in (((.70, .40), (.80, .24), '眼睛：少看屏幕', 'm'), ((.20, .28), (.24, .205), '尾鳍：每周梳理', 'm'), ((.62, .50), (.70, .60), '肚子：八分饱', 'm'), ((.32, .42), (.24, .56), '尾根：不要坐压', 'm')):
        a.line([(W * x0, H * y0), (W * x1, H * y1)], '#E98FAE', 2.4)
        a.circle(W * x0, H * y0, 4, '#E98FAE')
        a.text(W * x1, H * (y1 + (.012 if y1 > y0 else -.030)), t, 'bold', W * .046, INK, 'mt')
    a.rect(W * .07, H * .69, W * .93, H * .945, '#FFFFFF', 12)
    a.text(W * .12, H * .715, '一　坐下时，椅子后面\n　　留出 1.5 米。\n二　不要用门夹。\n三　累了就摊开，不用道歉。', 'kaib', W * .056, INK, leading=1.38)


@reg('infirmary/quiet')
def _(a):
    a.rect(0, 0, a.w, a.h, '#FFFFFF')
    a.rect(0, 0, a.w, a.h, None, 0, '#5FB899', 4)
    a.text(a.w / 2, a.h * .32, '有人在休息', 'bold', a.h * .30, '#2E6B58', 'mm')
    a.text(a.w / 2, a.h * .71, '鼾声属于正常运行', 'kai', a.h * .17, SOFT, 'mm')


@reg('ice')
def _(a):
    a.rect(0, 0, a.w, a.h, '#E6F4FB')
    a.text(a.w / 2, a.h / 2, '冰袋 · 退烧贴', 'bold', a.h * .38, '#3E7FB8', 'mm', fit=a.w * .9)


F['bed0'] = (lambda a: (a.rect(0, 0, a.w, a.h, '#5FB899'), a.text(a.w / 2, a.h / 2, '1 号床', 'bold', a.h * .5, '#FFFFFF', 'mm')) and None, None)
F['bed1'] = (lambda a: (a.rect(0, 0, a.w, a.h, '#5571AE'), a.text(a.w / 2, a.h / 2, '2 号床', 'bold', a.h * .5, '#FFFFFF', 'mm')) and None, None)
MEDS = [('创可贴', '补丁 v1.2', '#F6C6D6'), ('碘伏', '消毒用', '#D9A27A'), ('退烧贴', '散热片', '#9CC8EE'), ('纱布', '10 片装', '#FFFFFF'), ('棉签', '200 支', '#CDEEDD'), ('体温计', '37.0', '#FAD96C'), ('感冒冲剂', '饭后服', '#F2995C'), ('眼药水', '少熬夜', '#A9D4F2'), ('润喉糖', '话多备用', '#BFE6A8'),
        ('绷带', '弹性', '#F3E7D2'), ('冷敷凝胶', '过热用', '#8FC7E8'), ('维生素 C', '橙子味', '#F9B65C'), ('胃药', '吃太饱', '#D9CBEB'), ('生理盐水', '500 ml', '#E9F5FB'), ('口罩', '50 只', '#C4E0F6'), ('花粉症药', '春季限定', '#F7B9CB'), ('湿布', '肩膀酸', '#C9E4C5'), ('蜂蜜', '给嗓子', '#F6BA52')]


def med(a, i):
    t, s, c = MEDS[i]
    a.rect(0, 0, a.w, a.h, mix(c, '#FFFFFF', .15))
    a.rect(0, a.h * .20, a.w, a.h * .84, '#FFFFFF')
    a.text(a.w / 2, a.h * .42, t, 'bold', a.h * .30, INK, 'mm', fit=a.w * .9)
    a.text(a.w / 2, a.h * .69, s, 'sans', a.h * .17, SOFT, 'mm', fit=a.w * .9)


F.update({f'med{i}': (lambda a, i=i: med(a, i), None) for i in range(18)})


@reg('linen')
def _(a):
    a.rect(0, 0, a.w, a.h, '#FFFFFF')
    a.text(a.w / 2, a.h / 2, '干净被单', 'bold', a.h * .46, '#3E8F6B', 'mm', 2)


@reg('infirmary/rug')
def _(a):
    W, H = a.w, a.h
    a.rect(0, 0, W, H, '#CFEBDF')
    a.circle(W / 2, H / 2, W * .47, '#DDF3EA', '#A9D9C8', 6)
    a.circle(W / 2, H / 2, W * .38, None, '#FFFFFF', 4)
    for k in range(10):
        t = 2 * math.pi * k / 10
        flower(a, W / 2 + math.cos(t) * W * .30, H / 2 + math.sin(t) * H * .30, W * .055, '#F9CBD9', '#F6BA52', k * 36)
    whale(a, W * .53, H * .53, W * .11)


for _r in ROOMS:                                                    # 每件都要有画法
    for _n in PRINTS[_r]:
        assert _r + '/' + _n in F or _n in F, (_r, _n, '没有画法')
