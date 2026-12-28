"""书本文具和包用到的贴图：皮面、书页、报纸、传单、画稿。画法和登记都用 quest_items 的 paint.py，这里只换掉它的区域表。

两张图集：paint（调色板、皮、木、布）和 print1（印刷品），都是 1024。图里没有字，字的位置全是灰线和色块。
"""
import math
import numpy as np
import kit
import paint
from paint import PAL, art, mix, shift

# 只留用得到的颜色，格子改窄，一张 1024 才放得下
KEEP = '''white cream paper ivory pearl grey1 grey2 grey3 navy navy2 ink slate red crimson coral rose sakura pink blush lilac violet sky blue azure cobalt ice denim
mint green leaf forest teal yellow butter orange amber caramel brown chestnut tan sand wood steel iron darksteel gold brass copper'''.split()
MINE = dict(cover=('#5E3B2D', 'W'), saddle=('#7E4A31', 'W'), saddle2=('#5C3426', 'W'), lime=('#BFD14A', 'G'), dusk=('#7E95BC', 'B'), dusk2=('#566A95', 'B'), dusk3=('#3E4C75', 'D'), melon=('#FF7A6B', 'R'), melon2=('#E4584F', 'R'), powder=('#F4F3F8', 'N'), aqua=('#62BDBE', 'G'))
paint.PAL = {k: PAL[k] for k in KEEP} | MINE
for n in set(paint.REG) - {'_palette', 'pages'}:
    del paint.REG[n]
paint.CW, paint.CH, paint.CN = 24, 64, 40
paint.REG['_palette'].update(w=24 * 40, h=64 * 3)
paint.FAMILY = {k: (n.replace('Qi', 'Hs'), s) for k, (n, s) in paint.FAMILY.items()}

COVER, GILT, GLEAM, LINE = '#5A3829', '#D2A04E', '#F8D993', '#B4B2C6'
rng = np.random.default_rng


def words(c, x0, x1, y, n, gap, seed, col=LINE, h=3.4, para=5, ind=10):
    """当作字的灰线：断成长短不一的小节，段首空一点、段尾收短。返回下一行的 y。"""
    q = rng(seed)
    for i in range(n):
        x, end = x0 + (ind if i % para == 0 else 0), x1 if (i + 1) % para else x0 + (x1 - x0) * q.uniform(.35, .7)
        while x < end - 4:
            w = min(q.uniform(9, 30), end - x)
            c.rect(x, y, x + w, y + h, col, r=h * .45)
            x += w + 3.4
        y += gap
    return y


def fan(c, x, y, r0, r1, n, w, col, a0=0, span=360, line=None, lw=1.):
    """一圈或一扇花瓣，圆心在 (x, y)，角度逆时针、0 朝右。"""
    for i in range(n):
        t = math.radians(a0 + span * (i + .5) / n)
        u, v = np.array([math.cos(t), -math.sin(t)]), np.array([math.sin(t), math.cos(t)])
        k = r1 - r0
        P = [u * r0, u * (r0 + k * .45) + v * w * .40, u * (r0 + k * .82) + v * w * .5, u * r1, u * (r0 + k * .82) - v * w * .5, u * (r0 + k * .45) - v * w * .40]
        c.blob([(x + a, y + b) for a, b in P], col, line, lw, n=4)
    return c


def scuff(c, dark, light, n, seed):
    """皮子上的细纹。"""
    q = rng(seed)
    for _ in range(n):
        x, y, t, L_ = q.uniform(0, c.w), q.uniform(0, c.h), q.uniform(0, 3.1), q.uniform(9, 30)
        a, b = math.cos(t) * L_, math.sin(t) * L_
        P = [(x, y), (x + a * .5 + q.uniform(-4, 4), y + b * .5 + q.uniform(-4, 4)), (x + a, y + b)]
        k = dark if q.random() < .6 else light
        c.glaze(lambda L: L.curve(P, k, 1.3), .4)
    return c


def stitch(c, P, col, w=2, on=7, off=5):
    """虚线缝线，P 是折线。"""
    P = kit.resample(np.asarray(P, float), int(np.linalg.norm(np.diff(P, axis=0), axis=1).sum()) + 1)
    for i in range(0, len(P) - on, on + off):
        c.line([tuple(P[i]), tuple(P[i + on])], col, w)
    return c


# ---------------------------------------------------------------- 皮、木、布

@art('cover', 340, 460, 'paint', gloss=.3)
def _(c):       # Claude 那本书的封面，前后一样：两道金线、四角扇形菊瓣、中间一圈留给立体徽记
    W, H = c.w, c.h
    c.rect(0, 0, W, H, COVER).noise(.07, 40, 3)
    scuff(c, '#472A1F', '#7A5140', 90, 4).edge('#3F261C', 10, .5)
    c.rect(10, 10, W - 10, H - 10, None, GILT, 3.4, r=5).rect(18, 18, W - 18, H - 18, None, GLEAM, 1.5, r=3)
    for x, y, a in ((25, 25, 270), (W - 25, 25, 180), (25, H - 25, 0), (W - 25, H - 25, 90)):
        t = np.radians(np.linspace(a, a + 90, 13))
        for r, k, w in ((78, GILT, 2.2), (72, GLEAM, 1.1)):
            c.line([(x + r * math.cos(b), y - r * math.sin(b)) for b in t], k, w)
        fan(c, x, y, 34, 68, 6, 13, GILT, a, 90)
        for b in t[1::2]:
            c.ell(x + 86 * math.cos(b), y - 86 * math.sin(b), 2, None, GLEAM)
    x, y = W / 2, H / 2
    c.ell(x, y, 78, None, '#4A2D21').ell(x, y, 78, None, None, GILT, 3.2).ell(x, y, 70, None, None, GLEAM, 1.3)
    for i in range(28):
        t = i / 28 * 6.2832
        c.ell(x + 88 * math.cos(t), y + 88 * math.sin(t), 2.1, None, GLEAM if i % 7 else GILT)
    for s in (-1, 1):       # 徽记上下各一枝卷草
        fan(c, x, y + s * 98, 6, 34, 5, 11, GILT, 90 - 75 if s < 0 else 270 - 75, 150)
        for k in (-1, 1):
            c.brush([(x + k * 8, y + s * 102), (x + k * 34, y + s * 118), (x + k * 58, y + s * 106), (x + k * 50, y + s * 94)], GILT, 4, 2.4)
        c.ell(x, y + s * 98, 5, None, GLEAM)


@art('spine', 104, 460, 'paint', gloss=.3)
def _(c):       # 书脊：四道竹节之间各一朵小菊
    W, H = c.w, c.h
    c.rect(0, 0, W, H, shift(COVER, dv=-.02)).noise(.07, 30, 5)
    scuff(c, '#472A1F', '#7A5140', 26, 6)
    for v in (.155, .385, .615, .845):
        for d, k, w in ((-13, GILT, 3), (13, GILT, 3), (-19, GLEAM, 1.2), (19, GLEAM, 1.2)):
            c.rect(0, H * v + d - w / 2, W, H * v + d + w / 2, k)
    for v in (.27, .5, .73):
        fan(c, W / 2, H * v, 6, 24, 12, 9.5, GILT).ell(W / 2, H * v, 6.5, None, GLEAM)
        for s in (-1, 1):
            c.poly([(W / 2 + s * 34, H * v), (W / 2 + s * 39, H * v - 7), (W / 2 + s * 44, H * v), (W / 2 + s * 39, H * v + 7)], GILT)
    for v in (.055, .945):
        c.rect(0, H * v - 1.5, W, H * v + 1.5, GILT)


@art('hide', 240, 240, 'paint', gloss=.3)
def _(c):       # 书包的皮：边上浅一圈，里面一道缝线
    c.rect(0, 0, 240, 240, '#7E4A31').noise(.06, 44, 7)
    scuff(c, '#643723', '#9A6343', 70, 8).edge('#A56C49', 7, .75)
    stitch(c, kit.rrect(210, 210, 14, 6)[list(range(28)) + [0]] + 120, '#E9BE86', 2.4)


@art('flap', 344, 222, 'paint', gloss=.3)
def _(c):       # 书包翻盖：下面（区域的底边）两角是圆的，中间压一枚鲸尾
    W, H = c.w, c.h
    c.rect(0, 0, W, H, '#83502F').noise(.05, 50, 9)
    scuff(c, '#693B25', '#A06A47', 80, 10)
    P = kit.roundpoly([(9, -20), (9, H - 9), (W - 9, H - 9), (W - 9, -20)], [0, 42, 42, 0], 8)
    c.glaze(lambda L: L.line(P, '#B07850', 14, cap=False), .8, 4)
    Q = kit.roundpoly([(20, -20), (20, H - 20), (W - 20, H - 20), (W - 20, -20)], [0, 34, 34, 0], 8)
    stitch(c, Q, '#EFC78F', 2.6)
    x, y, r = W / 2, H * .66, 30
    T = [(0, .30), (-.07, .05), (-.16, -.12), (-.42, -.22), (-.56, -.42), (-.34, -.42), (-.12, -.34), (0, -.22), (.12, -.34), (.34, -.42), (.56, -.42), (.42, -.22), (.16, -.12), (.07, .05)]
    c.ell(x, y, r, r * .85, None, '#643722', 3).ell(x + 1, y + 1.6, r, r * .85, None, '#A8714B', 1.2)          # 贴上去会拉高一点，先画扁
    c.blob([(x + a * r * 1.15, y + 3 + b * r * .98) for a, b in T], '#643722')


@art('mix', 344, 220, 'paint', gloss=.2)
def _(c):       # 木调色板的正面：木纹上有调开的颜色
    paint.grain(c, '#E9BE86', '#CB9860', '#F6DBAE', 12, 22)
    q = rng(5)
    for x, y, a, cols in ((92, 132, -20, ('#4F8DFA', '#9CCBF1', '#DDF0FC')), (166, 108, 12, ('#74C454', '#BDE263', '#FFE99E')), (236, 84, -8, ('#FF7F70', '#FFB59C', '#FFE1D6')), (152, 172, 6, ('#9A84E0', '#CDBDF4', '#F6E4F6'))):
        u = np.array([math.cos(math.radians(a)), math.sin(math.radians(a))])
        v = np.array([-u[1], u[0]])
        for i in range(9):
            o = np.array([x, y]) + v * (i - 4) * 6.4 + u * q.uniform(-9, 9)
            L_ = q.uniform(22, 40) * (1 - abs(i - 4) * .11)
            k = cols[0] if i < 3 else cols[1] if i < 6 else cols[2]
            P = [tuple(o - u * L_), tuple(o + v * q.uniform(-3, 3)), tuple(o + u * L_)]
            c.glaze(lambda L: L.brush(P, k, 12, 9, 6), .9)


@art('boutique', 352, 288, 'paint')
def _(c):       # 纸袋正面：大色块、一道白弧和一枚金色的菱花
    W, H = c.w, c.h
    c.rect(0, 0, W, H, '#7ACBC4').noise(.02, 70, 3)
    P = [tuple(p) for p in kit.catmull([(-20, H * .72), (W * .30, H * .59), (W * .68, H * .765), (W + 20, H * .56)], 14, False)]
    c.poly(P + [(W + 20, H + 9), (-20, H + 9)], '#4FA9AE').line(P, '#F4FBF9', 9)
    x, y = W / 2, H * .355
    c.ell(x, y, 52, None, '#F7FCFA').ell(x, y, 46, None, None, '#E0AE55', 2.4)
    for i in range(8):
        t = math.radians(i * 45)
        k, r = ('#E0AE55', 38) if i % 2 == 0 else ('#F3CE86', 27)
        u, v = np.array([math.sin(t), -math.cos(t)]), np.array([math.cos(t), math.sin(t)])
        c.poly([(x + p[0], y + p[1]) for p in (u * 3, u * r * .55 + v * r * .20, u * r, u * r * .55 - v * r * .20)], k)
    c.ell(x, y, 5, None, '#F7FCFA')
    c.edge('#FFFFFF', 4, .5)


@art('crisps', 172, 220, 'paint', gloss=.5)
def _(c):       # 零食袋
    W, H = c.w, c.h
    c.rect(0, 0, W, H, '#FFB23E')
    for i in range(16):
        t = i / 16 * 6.2832
        c.poly([(W / 2, H * .56), (W / 2 + 230 * math.cos(t), H * .56 + 230 * math.sin(t)), (W / 2 + 230 * math.cos(t + .2), H * .56 + 230 * math.sin(t + .2))], '#FFC75E')
    c.rect(0, 0, W, 20, '#E4584F').rect(0, H - 20, W, H, '#E4584F')
    c.ell(W / 2, H * .30, 62, 20, '#FFF7EA').rect(W / 2 - 40, H * .30 - 6, W / 2 + 40, H * .30 + 1, '#E4584F', r=3).rect(W / 2 - 26, H * .30 + 5, W / 2 + 26, H * .30 + 9, '#F2A93C', r=2)
    for x, y, a, r in ((62, 132, -20, 33), (112, 150, 24, 35), (86, 168, 4, 30)):
        P = kit.circle(r, 20, r * .74) @ kit.rotm('z', a)[:2, :2].T
        c.poly([(x + 2 + p[0], y + 3 + p[1]) for p in P], '#D98F2E').poly([(x + p[0], y + p[1]) for p in P], '#FFE08A', '#EDB046', 2)
        for k in (-1, 0, 1):
            Q = np.array([(-r * .55, k * r * .3), (0, k * r * .3 - 4), (r * .55, k * r * .3)]) @ kit.rotm('z', a)[:2, :2].T
            c.curve([(x + p[0], y + p[1]) for p in Q], '#F0BE58', 2.2)


# ---------------------------------------------------------------- 印刷品

def _leaf(c, side):
    """书页底子：订口压暗，外侧一点暖边。side=1 是右页。"""
    c.rect(0, 0, c.w, c.h, '#FDF8EC').noise(.012, 60, 3 + side)
    g = 0 if side > 0 else c.w
    c.glaze(lambda L: L.rect(g - 16, 0, g + 16, c.h, '#A48FB4'), .55, 9)
    c.glaze(lambda L: L.rect(c.w - g - 5, 0, c.w - g + 5, c.h, '#DCC49C'), .5, 4)
    return c


@art('leaf_l', 280, 404)
def _(c):       # 左页：标题、两段、一张菊花插图
    _leaf(c, -1)
    c.rect(26, 28, 128, 37, '#8E8AA8', r=4).rect(26, 44, 82, 48, '#C9C6D8', r=2)
    c.rect(24, 86, 214, 98, '#FFE46B', r=2).rect(24, 99.5, 150, 111, '#FFE46B', r=2)
    words(c, 26, 244, 62, 9, 13, 3)
    c.rect(26, 192, 132, 298, '#F6EBD3', '#D9C7A6', 1.4, r=3)
    fan(c, 79, 245, 12, 42, 14, 13, '#F3C36B', line='#C98F3C', lw=1).ell(79, 245, 12, None, '#E9A23F', '#C98F3C', 1)
    words(c, 142, 244, 196, 8, 13, 4, para=8, ind=0)
    words(c, 26, 244, 314, 5, 13, 5)
    c.ell(28, 384, 3, None, '#C9C6D8')


@art('leaf_r', 280, 404)
def _(c):       # 右页：荧光粉一处，边上有蓝笔批注
    _leaf(c, 1)
    c.rect(34, 134, 206, 146, '#FFB9D2', r=2)
    words(c, 36, 254, 32, 12, 13, 7, para=6)
    c.rect(36, 200, 118, 207, '#8E8AA8', r=3)
    c.rect(34, 256, 160, 268, '#B6EFC8', r=2)
    words(c, 36, 254, 218, 12, 13, 8, para=6)
    c.curve([(262, 214), (268, 226), (262, 240), (268, 254), (262, 268)], '#5B8CE8', 2)
    c.curve([(176, 246), (208, 249), (240, 245)], '#5B8CE8', 1.8)
    c.ell(252, 384, 3, None, '#C9C6D8')


@art('form', 256, 362)
def _(c):       # 夹板上的表格：抬头色条、格子、勾和一张小柱图
    c.rect(0, 0, 256, 362, '#FFFFFF').rect(16, 16, 240, 44, '#3FA7B0', r=4).rect(26, 26, 116, 34, '#FFFFFF', r=4).ell(222, 30, 8, None, '#FFE08A')
    for x, w in ((16, 60), (92, 44), (152, 70)):
        c.rect(x, 54, x + w, 59, '#A9AEC6', r=2)
    xs, y0, dy = (16, 100, 146, 192, 240), 72, 19
    c.rect(16, y0, 240, y0 + dy, '#DDF1F2')
    for i in range(10):
        c.rect(16, y0 + i * dy - .7, 240, y0 + i * dy + .7, '#93A0C4')
    for x in xs:
        c.rect(x - .7, y0, x + .7, y0 + 9 * dy, '#93A0C4')
    q = rng(11)
    for i in range(1, 9):
        c.rect(22, y0 + i * dy + 7, 22 + q.uniform(36, 70), y0 + i * dy + 11.5, '#B7BACD', r=2)
        for j in range(1, 4):
            x, y = (xs[j] + xs[j + 1]) / 2, y0 + (i + .5) * dy
            r = q.random()
            if r < .5:
                c.line([(x - 6, y), (x - 1.5, y + 5), (x + 7, y - 6)], '#3FA05F', 2.6)
            elif r < .68:
                c.line([(x - 5, y - 5), (x + 5, y + 5)], '#E4585C', 2.4).line([(x + 5, y - 5), (x - 5, y + 5)], '#E4585C', 2.4)
            elif r < .9:
                c.rect(x - 13, y - 2, x + 13, y + 2, '#C6C9DA', r=2)
    for i, (h, k) in enumerate(((26, '#8FC1EE'), (40, '#4F8DFA'), (33, '#8FC1EE'), (54, '#FF9F6B'), (46, '#4F8DFA'))):
        c.rect(24 + i * 20, 334 - h, 38 + i * 20, 334, k, r=2)
    c.rect(16, 334, 130, 336, '#6E7694')
    c.rect(150, 268, 240, 336, '#FFF6DA', '#E3C987', 1.2, r=3)
    c.curve([(160, 314), (172, 286), (180, 316), (192, 290), (200, 312), (214, 300), (230, 306)], '#3A4A8C', 2.4)


def _pencil(c, P, w=1.6, a=.85, seed=1, col='#55566C'):
    """铅笔线：两遍，稍微错开。"""
    q = rng(seed)
    for k in range(2):
        d = q.normal(0, .7, (len(P), 2))
        c.glaze(lambda L: L.curve([(x + p, y + r) for (x, y), (p, r) in zip(P, d)], col, w * (1 - .3 * k)), a * (1 - .35 * k))
    return c


@art('sketch', 320, 452)
def _(c):       # 画了一半的鲸鱼和塔：鲸头、塔的左半边画实了，鲸尾只勾了线，塔的右半边和地平线还是淡淡的辅助线
    c.rect(0, 0, c.w, c.h, '#FCF9F1').noise(.012, 50, 2)
    faint = dict(col='#7F86AE', w=1.5)
    for i in range(12):          # 穿线圈的孔
        c.rect(18.5 + i * 25.15 - 4, 12, 18.5 + i * 25.15 + 4, 21, '#8C88A4', r=2)
    S, T = 146, 254          # 鲸有多大，塔在哪
    at = lambda P: [(112 + x * S, 300 - y * S) for x, y in P]
    t = np.linspace(0, 6.28, 25)
    for rx, ry in ((.70, .54), (.42, .34)):
        _pencil(c, at(np.c_[rx * np.cos(t) - .04, ry * np.sin(t) + .02]), a=.36, seed=int(rx * 99), **faint)
    for P in ([(8, 384), (150, 378), (312, 386)], [(T, 30), (T, 384)], [(T - 62, 384), (T - 13, 60)], [(T + 62, 384), (T + 13, 60)]):
        _pencil(c, P, a=.42, seed=len(P), **faint)
    # 塔
    c.glaze(lambda L: L.poly([(T, 82), (T - 12, 88), (T - 12, 108), (T - 7, 114), (T - 15, 200), (T - 34, 342), (T, 342)], '#7C7F98'), .36, 1.2)
    for i in range(29):
        y = 92 + i * 8.6
        c.glaze(lambda L: L.line([(T - 9 - max(0, y - 120) * .105, y + 9), (T, y - 2)], '#55566C', 1.1), .5)
    _pencil(c, [(T, 34), (T - 4, 80), (T - 13, 87), (T - 13, 108), (T - 7, 114), (T - 14, 196), (T - 24, 270), (T - 36, 344)], 2.3, .95, 5)
    _pencil(c, [(T, 34), (T + 4, 80), (T + 13, 87), (T + 13, 108), (T + 7, 114), (T + 12, 180)], 2, .9, 6)
    _pencil(c, [(T + 12, 180), (T + 24, 270), (T + 36, 344)], a=.45, seed=7, **faint)
    for y, r in ((87, 13), (108, 13), (152, 10), (204, 15), (258, 22), (318, 32)):
        _pencil(c, [(T - r, y), (T, y + 3), (T + r * (1 if y < 190 else .3), y)], 1.6, .85, int(y))
    # 鲸
    W = kit.whale2d(1, 6)
    c.glaze(lambda L: L.poly(at(W), '#FFFFFF'), .7)
    top = np.array([(-.60, -.10), (-.56, .08), (-.37, .21), (-.08, .18), (.14, .05), (.28, .06), (.36, .0)])
    low = np.array([(-.60, -.12), (-.40, -.09), (-.12, -.13), (.16, -.10), (.36, -.02)])
    c.glaze(lambda L: L.poly(at(np.vstack([top, low[::-1]])), '#7C86B8'), .40, 1.6)
    for x in np.arange(-.60, .30, .036):
        P = [(q, np.interp(q, k[:, 0], k[:, 1])) for q, k in ((x, low), (x + .06, top))]
        c.glaze(lambda L: L.line(at(P), '#55566C', 1.2), .5)
    k = W[:, 0].argmin()
    W = np.roll(W, -k, 0)
    if W[6, 1] < W[-6, 1]:
        W = np.r_[W[:1], W[:0:-1]]          # 从嘴尖出发，先走背
    a, b = next(i for i, q in enumerate(W) if q[0] > .24), next(i for i, q in enumerate(W[::-1]) if q[0] > .20)
    _pencil(c, at(W[a:len(W) - b + 1:3]), 2, .62, 10)
    _pencil(c, at(W[:a + 2:3]), 2.9, 1, 8)
    _pencil(c, at(np.vstack([W[:1], W[:-b - 1:-3]])), 2.9, 1, 9)
    c.ell(*at([(-.40, -.02)])[0], 4.6, 5.6, '#3A3B52').ell(*at([(-.412, .0)])[0], 1.5, None, '#FFFFFF')
    for i in range(5):
        _pencil(c, at([(-.44 + i * .05, -.16 - i * .034), (-.20 + i * .03, -.19 - i * .034), (.08 - i * .02, -.16 - i * .034)]), 1.2, .6, 20 + i)
    for s in (-1, 1):
        _pencil(c, at([(-.33, .25), (-.33 + s * .03, .40), (-.33 + s * .13, .45), (-.33 + s * .19, .35)]), 2, .85, 30 + s)
    for i, (x, y, n) in enumerate(((20, 404, 6), (52, 420, 4), (196, 408, 3))):
        _pencil(c, [(x + 32 * j, y - 7 * (j % 2)) for j in range(n)], 1.6, .65, 41 + i)


def _column(c, x0, x1, y0, y1, seed, h=2.6, gap=6.6, col='#A3A5B6'):
    words(c, x0, x1, y0, int((y1 - y0) / gap), gap, seed, col, h, 7, 6)


@art('news_out', 464, 320)
def _(c):       # 报纸外面：右半是头版（粗标题、一张彩色照片），左半是广告和小栏目
    W, H = c.w, c.h
    c.rect(0, 0, W, H, '#F1EDE4').noise(.015, 60, 3)
    m = W / 2
    c.rect(m + 14, 14, W - 14, 40, '#2F355C').rect(m + 24, 22, m + 124, 32, '#F1EDE4', r=2).ell(W - 30, 27, 7, None, '#F2A93C').rect(m + 14, 44, W - 14, 45.5, '#2F355C')
    c.rect(m + 14, 54, W - 40, 65, '#3B3F58', r=2).rect(m + 14, 70, W - 96, 80, '#3B3F58', r=2)
    c.grad(m + 14, 88, W - 76, 188, [(0, '#8FC9F2'), (.62, '#FCE3C4'), (1, '#FBD3B0')]).ell(m + 104, 150, 15, None, '#FFF6DE')
    c.skyline(170, '#6F86BE', 5, 16, 62, 9, 20, None, m + 14, W - 88).rect(m + 14, 168, W - 76, 188, '#4F7FC4')
    for i in range(6):
        c.rect(m + 22 + i * 21, 173 + i % 2 * 6, m + 36 + i * 21, 175 + i % 2 * 6, '#BFE0F6', r=1)
    c.rect(m + 14, 88, W - 76, 188, None, '#6E7694', 1)
    _column(c, W - 68, W - 14, 88, 190, 5)
    for i in range(3):
        x = m + 14 + i * 69
        _column(c, x, x + 60, 200, H - 14, 9 + i)
        if i:
            c.rect(x - 5, 200, x - 4, H - 14, '#C9C6CC')
    # 封底
    c.rect(14, 14, m - 14, 150, '#FF9A7A').ell(88, 150, 70, None, '#FFD071').rect(14, 150, m - 14, 230, '#F1EDE4').rect(14, 142, m - 14, 150, '#E4584F')
    c.ell(168, 62, 32, None, '#FFF4E2').rect(150, 58, 186, 63, '#E4584F', r=2).rect(156, 68, 180, 71, '#F2A93C', r=1.5)
    c.rect(40, 96, 100, 142, '#5CB8F2', r=6).rect(48, 104, 92, 122, '#EAF7FF', r=3).ell(70, 132, 5, None, '#FFF4E2')
    for i in range(3):
        x = 14 + i * 69
        _column(c, x, x + 60, 162, H - 14 if i != 1 else 236, 20 + i)
    c.rect(83, 246, 143, H - 14, '#DCE8F6', '#8FA6D0', 1)
    for i in range(1, 4):
        c.rect(83, 246 + i * 15, 143, 247 + i * 15, '#8FA6D0').rect(83 + i * 15, 246, 84 + i * 15, H - 14, '#8FA6D0')
    c.glaze(lambda L: L.rect(m - 3, 0, m + 3, H, '#8C82A8'), .5, 3).glaze(lambda L: L.rect(0, H / 2 - 2, W, H / 2 + 2, '#8C82A8'), .4, 2)


@art('news_in', 464, 320)
def _(c):       # 报纸里面：一栏栏的字，两张照片
    W, H = c.w, c.h
    c.rect(0, 0, W, H, '#F4F0E8').noise(.015, 60, 4)
    m = W / 2
    for x0 in (14, m + 14):
        c.rect(x0, 14, x0 + 204, 15.5, '#6E7694')
        for i in range(3):
            x = x0 + i * 69
            _column(c, x, x + 60, 52 if i < 2 else 24, H - 14, int(x))
            if i:
                c.rect(x - 5, 24, x - 4, H - 14, '#CFCBD0')
    c.rect(14, 22, 142, 32, '#3B3F58', r=2).rect(14, 37, 104, 44, '#6E7694', r=2).rect(m + 14, 22, m + 128, 32, '#3B3F58', r=2).rect(m + 14, 37, m + 142, 44, '#6E7694', r=2)
    c.rect(82, 110, 218, 200, '#F4F0E8').grad(84, 112, 216, 196, ['#CFE6F6', '#8FB4DC']).cloud(118, 140, 13).cloud(176, 128, 10).poly([(84, 196), (120, 160), (150, 184), (182, 152), (216, 186), (216, 196)], '#5C7ABF')
    c.rect(m + 12, 196, m + 146, H - 12, '#F4F0E8').rect(m + 14, 198, m + 144, H - 14, '#FFE3A0', r=3).ell(m + 58, 252, 30, None, '#74C454').ell(m + 100, 258, 22, None, '#FF7F70').rect(m + 30, 286, m + 128, 291, '#E0A93C', r=2)
    c.glaze(lambda L: L.rect(m - 5, 0, m + 5, H, '#8C82A8'), .6, 5).glaze(lambda L: L.rect(0, H / 2 - 2, W, H / 2 + 2, '#8C82A8'), .4, 2)


@art('flyer', 240, 340)
def _(c):       # 传单：圆、三角、波浪线
    W, H = c.w, c.h
    c.rect(0, 0, W, H, '#FFF8E6')
    c.poly([(0, 0), (150, 0), (0, 132)], '#FF7F70').ell(182, 86, 60, None, '#FFD04A').ell(182, 86, 34, None, '#FFF8E6').ell(182, 86, 16, None, '#3A5FC8')
    for i in range(6):
        c.poly([(0, 150 + i * 16), (92, 150 + i * 16 - 40), (92, 158 + i * 16 - 40), (0, 158 + i * 16)], '#5CB8F2')
    c.poly([(120, 176), (228, 158), (196, 258)], '#3FBF7F').poly([(134, 184), (188, 175), (172, 224)], '#A9E8C6')
    c.d.pieslice([(-60) * c.k, (H - 118) * c.k, 116 * c.k, (H + 58) * c.k], 270, 360, fill=c.col('#9A84E0'))
    for i in range(4):
        for j in range(4):
            c.ell(140 + i * 24, 282 + j * 16, 4.4, None, '#FF7F70' if (i + j) % 2 else '#3A5FC8')
    P = [(x, 246 + 8 * math.sin(x / 11)) for x in range(-4, 124, 3)]
    c.line(P, '#3A5FC8', 6)
    c.rect(20, 24, 96, 38, '#FFF8E6', r=6).rect(20, 46, 70, 55, '#FFE3A0', r=4)
    c.poly([(104, 128), (118, 104), (132, 128)], '#3A5FC8').ell(112, 158, 8, None, '#F79CBA')


@art('memo', 160, 160)
def _(c):       # 方便签：两行笔迹，末尾一颗小心
    c.grad(0, 0, 160, 160, [(0, '#FFE98C'), (.22, '#FFF3AE'), (1, '#FFEFA0')])
    c.glaze(lambda L: L.rect(0, 0, 160, 26, '#F2C94F'), .30)
    for y, x1, seed in ((76, 140, 5), (112, 100, 9)):          # 连笔的小圈一个接一个，看得出是字、读不出是什么
        x, q = 22, rng(seed)
        while x < x1 - 12:
            P = [(x, y)]
            for _ in range(q.integers(2, 5)):
                h = q.choice([10, 10, 21])
                P += [(x + 5, y - h * .55), (x + 6.5, y - h), (x + 3.5, y - h * .6), (x + 4.5, y), (x + 8, y - 1)]
                x += 7.5
            c.curve(P, '#3A4A8C', 2.8)
            x += 9
    c.poly([(120 + a, 104 - b) for a, b in kit.heart(22, 24)], '#FF7F70')
