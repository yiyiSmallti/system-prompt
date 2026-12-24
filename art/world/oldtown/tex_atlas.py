"""图集：招牌 sign、印刷品与布料 print、窗 window、镂空 leaf、灯笼纸面。"""
import math
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi
from art2d import *

C = dict(cream='#FFF6E0', navy='#2F4274', red='#C9403A', gold='#F4CE72', ink='#3B3042', wood='#7A5240', dwood='#523A38', lwood='#DDB886', green='#3F8266', teal='#3E8F92', sky='#8FC2EA', pink='#F4AEC4', sakura='#F6C6D6',
         yellow='#F9D35C', orange='#F08F42', purple='#6E55A4', white='#FFFDF6', term='#3FBF7F', brown='#6B4636', grey='#8D93A6', black='#322F42')


# ---------------------------------------------------------------- 招牌
def board(w, h, style):
    """返回画布与 (前景, 点缀)。"""
    S = dict(wood=('#7E5644', '#F6DDA0', '#4E3634'), lwood=('#E0BD8C', '#4A3230', '#9A6B48'), black=('#35324A', '#F4CE72', '#C9A050'), red=('#CC463C', '#FFF3D6', '#8E2C30'), white=('#FFFBF0', '#3B3550', '#C9403A'), navy=('#33487E', '#FFF6E0', '#8FC2EA'),
             green=('#3F7F66', '#FFF3D0', '#F4CE72'), yellow=('#FAD562', '#5A3A34', '#D8523C'), cream=('#FBEBCB', '#8A3A34', '#C9403A'), pink=('#F8CBD6', '#8C3F60', '#D9638A'), sky=('#BFE0F4', '#2F4A80', '#FFFFFF'), purple=('#5B478E', '#FFE9A8', '#F4AEC4'),
             teal=('#3C8488', '#FFF6E0', '#F8D45E'), orange=('#F2994C', '#FFFBEA', '#B8483A'), brown=('#6E4A3E', '#FBE3B4', '#D8925A'), mint=('#CDEBDA', '#2F6A56', '#3FBF7F'))[style]
    a = Art(w, h, S[0]); rng = np.random.default_rng(w * 7 + h)
    if style in ('wood', 'lwood', 'brown'):
        for _ in range(int(h / 5)): y = rng.uniform(0, h); x = rng.uniform(-w * .2, w * .8); a.line([(x, y), (x + rng.uniform(.3, .8) * w, y + rng.uniform(-1.5, 1.5))], lit(S[0], rng.choice([-.13, .10])), rng.uniform(.6, 1.4))
    return a, S


def frame(a, w, h, c, inset=3., lw=2., r=0): a.rect(inset, inset, w - inset, h - inset, None, r, c, lw)


ICON = dict(whale=lambda a, x, y, s, c, b: whale(a, x, y + s * .16, s, c, b), bowl=lambda a, x, y, s, c, b: bowl(a, x, y + s * .04, s, c, '#E0584A'), octo=lambda a, x, y, s, c, b: octopus(a, x, y, s, c, b), clock=lambda a, x, y, s, c, b: clockface(a, x + s / 2, y + s / 2, s * .48),
            star=lambda a, x, y, s, c, b: star(a, x + s / 2, y + s / 2, s * .48, c), moon=lambda a, x, y, s, c, b: moon(a, x + s / 2, y + s / 2, s * .42, c, b), flame=lambda a, x, y, s, c, b: (a.poly(P(FLAME, x, y, s), c), a.poly(P(FLAME, x + s * .27, y + s * .44, s * .48), lit(c, .55))),
            fish=lambda a, x, y, s, c, b: (a.poly(P(FISH, x, y, s), c), a.circ(x + s * .18, y + s * .44, s * .04, b)), cat=lambda a, x, y, s, c, b: a.poly(P(CAT, x, y, s), c), drop=lambda a, x, y, s, c, b: a.poly(P(DROP, x, y, s), c))


def i_book(a, x, y, s, c, b): a.poly([(x + s * .5, y + s * .28), (x + s * .06, y + s * .18), (x + s * .06, y + s * .76), (x + s * .5, y + s * .86), (x + s * .94, y + s * .76), (x + s * .94, y + s * .18)], c); a.line([(x + s * .5, y + s * .28), (x + s * .5, y + s * .86)], b, s * .035); [a.line([(x + s * (.5 + q * .10), y + s * (.40 + k * .13)), (x + s * (.5 + q * .34), y + s * (.34 + k * .13))], b, s * .03) for q in (-1, 1) for k in range(3)]
def i_cup(a, x, y, s, c, b): a.rect(x + s * .14, y + s * .40, x + s * .70, y + s * .84, c, s * .12); a.arc(x + s * .72, y + s * .58, s * .15, 270, 90, c, s * .07); a.rect(x + s * .06, y + s * .86, x + s * .80, y + s * .93, c, s * .03); [a.line(smooth_open([(x + s * k, y + s * .34), (x + s * (k + .05), y + s * .22), (x + s * k, y + s * .10)]), c, s * .045) for k in (.3, .5)]
def i_note(a, x, y, s, c, b): a.line([(x + s * .34, y + s * .78), (x + s * .34, y + s * .18), (x + s * .80, y + s * .10), (x + s * .80, y + s * .68)], c, s * .08); a.circ(x + s * .24, y + s * .78, s * .14, c, ry=s * .11); a.circ(x + s * .70, y + s * .68, s * .14, c, ry=s * .11)
def i_scis(a, x, y, s, c, b): a.line([(x + s * .24, y + s * .10), (x + s * .66, y + s * .74)], c, s * .08); a.line([(x + s * .76, y + s * .10), (x + s * .34, y + s * .74)], c, s * .08); a.circ(x + s * .28, y + s * .82, s * .13, None, c, s * .07); a.circ(x + s * .72, y + s * .82, s * .13, None, c, s * .07)
def i_umb(a, x, y, s, c, b): a.d.pieslice([(x + s * .04) * SS, (y + s * .12) * SS, (x + s * .96) * SS, (y + s * 1.04) * SS], 180, 360, fill=rgb(c)); a.line([(x + s * .5, y + s * .5), (x + s * .5, y + s * .88)], c, s * .06); a.arc(x + s * .42, y + s * .86, s * .08, 0, 180, c, s * .06)
def i_cam(a, x, y, s, c, b): a.rect(x + s * .06, y + s * .28, x + s * .94, y + s * .84, c, s * .08); a.rect(x + s * .34, y + s * .16, x + s * .66, y + s * .3, c); a.circ(x + s * .5, y + s * .56, s * .20, b); a.circ(x + s * .5, y + s * .56, s * .12, c)
def i_leaf(a, x, y, s, c, b): a.poly(P(smooth([(.08, .92), (.12, .46), (.46, .12), (.94, .06), (.88, .54), (.54, .88)]), x, y, s), c); a.line([(x + s * .06, y + s * .96), (x + s * .74, y + s * .26)], b, s * .05)
def i_gear(a, x, y, s, c, b): star(a, x + s / 2, y + s / 2, s * .5, c, 9, .78); a.circ(x + s / 2, y + s / 2, s * .17, b)
def i_bun(a, x, y, s, c, b): a.poly(P(smooth([(.06, .72), (.12, .42), (.36, .20), (.5, .12), (.64, .20), (.88, .42), (.94, .72), (.80, .86), (.20, .86)]), x, y, s), c); [a.line([(x + s * .5, y + s * .16), (x + s * (.5 + k * .24), y + s * .50)], b, s * .035) for k in (-1, -.3, .4, 1)]
def i_ice(a, x, y, s, c, b): a.circ(x + s * .5, y + s * .34, s * .28, c); a.circ(x + s * .32, y + s * .44, s * .18, c); a.circ(x + s * .68, y + s * .44, s * .18, c); a.poly([(x + s * .18, y + s * .56), (x + s * .82, y + s * .56), (x + s * .62, y + s * .94), (x + s * .38, y + s * .94)], b)
def i_steam(a, x, y, s, c, b): a.arc(x + s * .5, y + s * .66, s * .38, 0, 360, c, s * .08, ry=s * .22); [a.line(smooth_open([(x + s * k, y + s * .70), (x + s * (k + .07), y + s * .50), (x + s * (k - .05), y + s * .28), (x + s * (k + .03), y + s * .08)]), c, s * .09) for k in (.28, .5, .72)]
def i_wheel(a, x, y, s, c, b): [a.poly([(x + s * .5, y + s * .5), (x + s * (.5 + .46 * math.cos(t)), y + s * (.5 + .46 * math.sin(t))), (x + s * (.5 + .34 * math.cos(t + .7)), y + s * (.5 + .34 * math.sin(t + .7)))], c if k % 2 else lit(c, -.2)) for k, t in enumerate(np.arange(6) * math.tau / 6)]; a.circ(x + s * .5, y + s * .5, s * .07, b)
def i_drum(a, x, y, s, c, b): a.line([(x + s * .12, y + s * .92), (x + s * .5, y + s * .5)], '#FFF6E0', s * .09); a.circ(x + s * .60, y + s * .40, s * .31, c); a.circ(x + s * .50, y + s * .54, s * .22, c); a.circ(x + s * .10, y + s * .90, s * .08, '#FFF6E0'); a.circ(x + s * .17, y + s * .97, s * .07, '#FFF6E0')
def i_skew(a, x, y, s, c, b): a.line([(x + s * .06, y + s * .94), (x + s * .94, y + s * .06)], '#E8C07A', s * .05); [a.circ(x + s * (.30 + k * .20), y + s * (.70 - k * .20), s * .125, col) for k, col in enumerate((c, lit(c, .35), c))]
def i_mask(a, x, y, s, c, b): a.poly(P(smooth([(.10, .06), (.32, .24), (.68, .24), (.90, .06), (.92, .50), (.70, .82), (.5, .96), (.30, .82), (.08, .50)]), x, y, s), c); [a.line([(x + s * (.5 + q * .10), y + s * .52), (x + s * (.5 + q * .30), y + s * .42)], b, s * .06) for q in (-1, 1)]; a.circ(x + s * .5, y + s * .78, s * .05, b)
def i_chip(a, x, y, s, c, b): [a.rect(x + s * (.18 + .16 * k), y + s * .04, x + s * (.24 + .16 * k), y + s * .96, c) for k in range(5)]; a.rect(x + s * .08, y + s * .16, x + s * .92, y + s * .84, c, s * .05); a.rect(x + s * .26, y + s * .32, x + s * .74, y + s * .68, b)
def hand(a, x0, y0, x1, y1, s, c, seed=1, f='cursive', gap=0.):
    """手写的一行：每个字的大小、高低、歪斜都差一点。"""
    USED[f] |= set(s); r = np.random.default_rng(seed); n = len(s); size = y1 - y0
    for _ in range(12):
        F = font(f, size * SS); ws = [F.getlength(ch) / SS for ch in s]; tot = sum(ws) + gap * size * (n - 1); q = min((x1 - x0) / tot, (y1 - y0) / (size * .94), 1.6)
        if .985 < q < 1.03: break
        size *= q
    x = (x0 + x1) / 2 - tot / 2
    for ch, w in zip(s, ws):
        m = Image.new('L', (int(size * SS * 2),) * 2, 0); ImageDraw.Draw(m).text((m.width / 2, m.height / 2), ch, font=font(f, size * SS * r.uniform(.95, 1.07)), fill=255, anchor='mm'); m = m.rotate(r.uniform(-4.5, 4.5), Image.BICUBIC)
        M = Image.new('L', a.im.size, 0); M.paste(m, (int((x + w / 2) * SS - m.width / 2), int(((y0 + y1) / 2 + r.uniform(-.035, .035) * size) * SS - m.height / 2))); a.im.paste(Image.new('RGBA', a.im.size, (*rgb(c)[:3], 255)), (0, 0), M); x += w + gap * size
    a.d = ImageDraw.Draw(a.im)


def i_ball(a, x, y, s, c, b): a.circ(x + s * .5, y + s * .42, s * .37, c); a.circ(x + s * .38, y + s * .30, s * .10, '#FFFFFF'); a.poly([(x + s * .22, y + s * .78), (x + s * .78, y + s * .78), (x + s * .90, y + s * .96), (x + s * .10, y + s * .96)], b); star(a, x + s * .60, y + s * .52, s * .12, '#FFE9A8', 4, .3)
def i_ring(a, x, y, s, c, b): [a.circ(x + s * u, y + s * v, s * .26, None, k, s * .09) for u, v, k in ((.32, .36, c), (.68, .36, b), (.5, .66, '#F8D45E'))]
def i_potato(a, x, y, s, c, b): a.poly(P(smooth([(.04, .52), (.20, .24), (.52, .16), (.84, .26), (.98, .50), (.80, .74), (.46, .82), (.16, .74)]), x, y, s), c); a.poly(P(smooth([(.40, .24), (.60, .22), (.66, .50), (.52, .74), (.38, .66)]), x, y, s), '#F6B957')
def i_lant(a, x, y, s, c, b): a.circ(x + s * .5, y + s * .48, s * .36, c, ry=s * .32); a.rect(x + s * .34, y + s * .10, x + s * .66, y + s * .18, b); a.rect(x + s * .34, y + s * .78, x + s * .66, y + s * .86, b); [a.line([(x + s * (.5 + k * .17), y + s * .20), (x + s * (.5 + k * .26), y + s * .48), (x + s * (.5 + k * .17), y + s * .76)], lit(c, .3), s * .03) for k in (-1, 0, 1)]; a.line([(x + s * .5, y + s * .86), (x + s * .5, y + s)], b, s * .05)
ICON.update(book=i_book, cup=i_cup, note=i_note, scis=i_scis, umb=i_umb, cam=i_cam, leaf=i_leaf, gear=i_gear, bun=i_bun, ice=i_ice, steam=i_steam, wheel=i_wheel, drum=i_drum, skew=i_skew, mask=i_mask, chip=i_chip, ball=i_ball, ring=i_ring, potato=i_potato, lant=i_lant)


def sign_h(w, h, text, style, f='brush', icon=None, sub=None, ic=None, two=False):
    a, S = board(w, h, style); fg, ac = S[1], S[2]; m = h * .10
    if style in ('white', 'cream', 'yellow', 'mint', 'pink', 'sky'):
        a.rect(0, 0, w, h * .07, ac); a.rect(0, h * .93, w, h, ac)
        if two: a.rect(0, h * .80, w, h * .93, lit(ac, .35))
    else: frame(a, w, h, ac, h * .055, max(1.4, h * .030)); [a.circ(x, y, h * .035, lit(ac, .35)) for x in (h * .15, w - h * .15) for y in (h * .15, h * .85)]
    x0, x1 = m * 1.6, w - m * 1.6
    if icon: s = h * .70; ICON[icon](a, x0 + h * .04, h * .15, s, ic or ac, S[0]); x0 += s + h * .12
    if sub:
        if style in ('white', 'cream', 'yellow', 'mint', 'pink', 'sky') or w / h < 4.6: a.fit(x0, h * .15, x1, h * .68, text, f, fg, .06); a.fit(x0 + h * .1, h * .715, x1 - h * .1, h * .875, sub, 'hei', ac if style not in ('white',) else ac, .10)
        else:
            sw = min(w * .30, h * .19 * len(sub) * 1.0 + h * .1); a.fit(x0, h * .15, x1 - sw - h * .12, h * .85, text, f, fg, .06); n = (len(sub) + 1) // 2; a.fit(x1 - sw, h * .24, x1, h * .48, sub[:n], 'hei', ac); a.fit(x1 - sw, h * .53, x1, h * .77, sub[n:], 'hei', ac)
    else: a.fit(x0, h * .14, x1, h * .86, text, f, fg, .10, shadow=(h * .02, h * .03, lit(S[0], -.3)))
    a.grad(1.03, .97); return a


def sign_v(w, h, text, style, f='brush', icon=None, ic=None, round_=False):
    a, S = board(w, h, style); fg, ac = S[1], S[2]
    if style in ('white', 'cream', 'yellow', 'mint', 'pink', 'sky'): a.rect(0, 0, w, w * .10, ac); a.rect(0, h - w * .10, w, h, ac)
    else: frame(a, w, h, ac, w * .055, max(1.4, w * .035))
    y0 = w * .16
    if icon: ICON[icon](a, w * .18, y0, w * .64, ic or ac, S[0]); y0 += w * .74
    a.vfit(w * .12, y0, w * .88, h - w * .16, text, f, fg); a.grad(1.02, .97); return a


def signs():
    A = Atlas('sign', 2048); D = 150
    def H(id, w, h, *k, d=D, **q): A.put(id, sign_h(int(w * d), int(h * d), *k, **q))
    def V(id, w, h, *k, d=D, **q): A.put(id, sign_v(int(w * d), int(h * d), *k, **q))
    # 主角店
    a, S = board(760, 132, 'navy'); [a.line([(0, 118 + k * 5), (760, 118 + k * 5)], '#5E7DB8', 1.4) for k in range(3)]
    for k in range(12): a.arc(32 + k * 64, 126, 26, 180, 360, '#5E7DB8', 2.2)
    whale(a, 34, 22, 128, '#FFFDF6', '#33487E'); a.fit(190, 16, 560, 112, '深夜拉面', 'brush', '#FFF6E0', .05); a.circ(652, 64, 50, '#D9493E'); a.fit(618, 28, 686, 100, '鲸', 'brush', '#FFFDF6'); A.put('ramen_h', a)
    a = Art(110, 330, '#FFFBF0'); a.rect(0, 0, 110, 14, '#33487E'); a.rect(0, 316, 110, 330, '#33487E'); whale(a, 14, 24, 84, '#33487E', '#FFFBF0'); a.vfit(18, 88, 92, 306, '拉面', 'brush', '#CC3F36'); A.put('ramen_v', a)
    a = Art(600, 330, '#4F6EB2'); a.grad(.58, 1.04); a.poly([(0, 236), (60, 214), (120, 236), (150, 224), (214, 200), (280, 226), (330, 212), (400, 236), (470, 206), (548, 232), (600, 216), (600, 330), (0, 330)], '#27305F')      # 东口的手绘墙
    a.circ(506, 84, 44, '#FFE9A8'); a.circ(506, 84, 56, None, '#FFE9A8', 2)
    for q in range(3): [a.arc(4 + 44 * k + 22 * (q % 2), 276 + 22 * q, 24, 180, 360, ['#8FBDEA', '#77A5DA', '#5F8DC6'][q], 3.4) for k in range(15)]
    whale(a, 322, 104, 226, '#FFFDF6', '#2B3468'); a.fit(30, 62, 318, 166, '老街夜市', 'brush', '#FFF3D6', .06); a.fit(36, 180, 300, 208, '天黑亮灯，往里走一百步', 'hei', '#FFD98A'); a.poly([(466, 276), (524, 276), (524, 258), (572, 288), (524, 318), (524, 300), (466, 300)], '#F28C5E', '#FFF3D6', 2.5)
    for k in range(9): x = 36 + 66 * k; a.line([(x, 0), (x, 12)], '#F4CE72', 2); a.circ(x, 27, 13, '#E4543C', ry=14); a.rect(x - 6, 11, x + 6, 15, '#F4CE72'); a.rect(x - 6, 39, x + 6, 43, '#F4CE72')
    a.rect(4, 4, 596, 326, None, 8, '#FFF3D6', 4); A.put('mural', a)
    H('clock_h', 3.4, .62, '滴答钟表修理', 'green', 'song', 'clock'); V('clock_v', .56, 1.9, '修表', 'cream', 'song', 'clock')
    H('book_h', 3.0, .56, '旧书摊 缓存', 'wood', 'brush', 'book'); H('bath_h', 3.6, .86, '镜汤', 'wood', 'brush', 'steam', ic='#FFF3D6'); V('bath_v', .72, 2.5, '镜汤', 'sky', 'brush', 'steam', ic='#D9493E')
    # 沿街铺面
    for id, w, t, st, f, ic, sub in [('grocer', 3.2, '阿福杂货', 'red', 'fat', 'fish', None), ('tea', 3.0, '长明茶馆', 'wood', 'brush', 'cup', None), ('wine', 3.0, '老槐酒铺', 'black', 'brush', 'drop', None), ('tailor', 2.9, '素手裁缝', 'pink', 'wei', 'scis', '量体裁衣 改裤脚'),
                                     ('barber', 2.8, '云剪理发', 'white', 'cute', 'scis', '剪发十八 学生十五'), ('tofu', 2.7, '三更豆腐', 'sky', 'brush', 'drop', None), ('coffee', 3.0, '半日闲咖啡', 'brown', 'wei', 'cup', None), ('drug', 2.9, '春和药铺', 'black', 'song', 'leaf', None),
                                     ('rice', 2.7, '小满米铺', 'lwood', 'brush', 'leaf', None), ('photo', 3.3, '镜原照相馆', 'cream', 'song', 'cam', '证件照 全家福'), ('record', 2.9, '拾音唱片', 'purple', 'fat', 'note', None), ('inn', 2.8, '同福旅社', 'navy', 'song', 'moon', None),
                                     ('hard', 3.0, '老周五金', 'yellow', 'fat', 'gear', '配钥匙 换灯泡'), ('umb', 2.8, '雨前伞铺', 'teal', 'brush', 'umb', None), ('cake', 2.8, '桃酥点心', 'pink', 'cute', 'bun', '现烤 趁热'), ('video', 3.0, '夜航录像厅', 'purple', 'fat', 'star', None),
                                     ('chess', 2.7, '楚河棋社', 'lwood', 'song', 'ring', None), ('flower', 2.7, '花间一束', 'mint', 'wei', 'leaf', '鲜花 绿植'), ('bun', 2.8, '早安包子', 'white', 'cute', 'bun', '五点开笼'), ('izaka', 3.1, '提灯小酒馆', 'red', 'brush', 'lant', None),
                                     ('bing', 2.8, '三分糖冰室', 'sky', 'cute', 'ice', None), ('shoe', 2.7, '修鞋配钥匙', 'orange', 'hei', 'gear', None), ('laun', 2.8, '泡泡洗衣', 'sky', 'cute', 'ring', '干洗 水洗'), ('lant', 3.0, '千盏灯笼铺', 'red', 'brush', 'lant', None),
                                     ('net', 3.0, '在线网吧', 'navy', 'fat', 'chip', '二十四小时'), ('cat', 3.0, '猫主任小卖部', 'yellow', 'cute', 'cat', '赊账找猫')]:
        H(id + '_h', w, .56, t, st, f, ic, sub, d=136)
    for id, t, st, f, ic in [('bike', '春风修车', 'orange', 'fat', 'gear'), ('pen', '橡皮文具', 'mint', 'cute', 'star'), ('glas', '看清眼镜', 'navy', 'song', 'ring'), ('soy', '早起豆浆', 'cream', 'brush', 'bowl'), ('ball', '阿茂鱼丸', 'sky', 'brush', 'fish'), ('pet', '小橘宠物', 'orange', 'cute', 'cat'),
                             ('rod', '蓝鲸渔具', 'navy', 'brush', 'fish'), ('copy', '拐角打印', 'white', 'fat', 'chip'), ('tv', '半价家电', 'red', 'fat', 'star'), ('milk', '圆圆奶茶', 'pink', 'cute', 'cup'), ('phon', '听筒手机', 'teal', 'fat', 'chip'), ('toy', '铁皮玩具', 'yellow', 'cute', 'star'),
                             ('fram', '方寸画框', 'lwood', 'wei', 'cam'), ('kite', '高飞风筝', 'mint', 'wei', 'star'), ('long', '长寿面馆', 'black', 'brush', 'bowl'), ('malt', '麦芽面包', 'brown', 'cute', 'bun'), ('seed', '种子与土', 'green', 'wei', 'leaf'), ('key', '夜里开锁', 'black', 'fat', 'gear')]:
        H(id + '_h', 2.7, .54, t, st, f, ic, None, d=134)
    for id, t, st, f, ic in [('tea', '茶', 'green', 'brush', None), ('wine', '酒', 'red', 'brush', None), ('drug', '药', 'white', 'song', None), ('inn', '旅社', 'navy', 'song', 'moon'), ('barber', '理发', 'white', 'cute', 'scis'), ('cake', '点心', 'pink', 'cute', 'bun'), ('photo', '照相', 'cream', 'song', 'cam'),
                             ('record', '唱片', 'purple', 'fat', 'note'), ('net', '网吧', 'navy', 'fat', 'chip'), ('ice', '冰', 'sky', 'cute', 'ice'), ('umb', '伞', 'teal', 'brush', 'umb'), ('hard', '五金', 'yellow', 'fat', 'gear'), ('rice', '米', 'lwood', 'brush', None), ('izaka', '小酒馆', 'red', 'brush', 'lant'),
                             ('noodle', '麻辣烫', 'orange', 'brush', 'flame'), ('flower', '花', 'mint', 'wei', 'leaf'), ('video', '录像', 'purple', 'fat', 'star'), ('bun', '包子', 'white', 'cute', 'bun')]:
        n = len(t) + (1 if ic else .4); V(id + '_v', .5, .16 + .48 * n, t, st, f, ic, d=130)
    # 牌楼
    a, S = board(800, 150, 'black'); frame(a, 800, 150, '#F4CE72', 6, 3); frame(a, 800, 150, '#C9403A', 13, 2); a.fit(60, 24, 740, 126, '镜原老街', 'brush', '#F9DC92', .30); A.put('gate_e', a)
    a = Art(860, 160, '#D9493E'); [a.rect(x, 0, x + 20, 160, '#CC3F36') for x in range(0, 860, 40)]; a.rect(0, 0, 860, 10, '#F8D45E'); a.rect(0, 150, 860, 160, '#F8D45E'); moon(a, 78, 80, 48, '#FFE9A8', '#D9493E'); star(a, 108, 56, 13, '#FFE9A8'); a.fit(150, 20, 640, 112, '老街夜市', 'fat', '#FFFBEA', .12, shadow=(3, 4, '#8E2C30')); a.fit(160, 116, 630, 140, 'NIGHT MARKET', 'fat', '#FFE9A8', .30); bowl(a, 680, 24, 112, '#FFFBEA', '#F8D45E'); A.put('gate_n', a)
    # 摊位（每家都不同的版式）
    d = 170
    H('s_skewer', 2.5, .50, '火候炭烤串', 'black', 'brush', 'flame', d=d, ic='#FF8A3E')
    a = Art(440, 104, '#E4543C'); [a.circ(x, 104, 13, '#FFF6E0') for x in range(0, 441, 26)]; octopus(a, 14, 4, 86, '#FFF6E0', '#E4543C'); a.fit(116, 12, 426, 84, '八爪章鱼烧', 'cute', '#FFFBEA', .04, shadow=(2, 3, '#9E2F2E')); A.put('s_tako', a)
    H('s_syrup', 2.2, .46, '三分糖水铺', 'lwood', 'brush', 'bowl', d=d, ic='#FFFDF6')
    a = Art(420, 110, '#FAD562'); [a.poly([(x, 0), (x + 18, 0), (x - 14, 110), (x - 32, 110)], '#F6C64A') for x in range(0, 470, 36)]; a.rect(0, 0, 420, 7, '#D8433A'); a.rect(0, 103, 420, 110, '#D8433A'); i_drum(a, 10, 14, 82, '#D98A3C', '#FFF'); a.fit(100, 14, 412, 96, '咔嚓炸鸡', 'fat', '#C9372F', .06, stroke=2.2, sfill='#FFFBEA'); A.put('s_chick', a)
    a = Art(440, 92, '#C9403A'); a.rect(5, 5, 435, 87, '#FFF6E0', 8); [a.arc(24 + k * 14, 88 - (k % 2) * 7, 15, 180, 360, '#F2C45A', 3) for k in range(30)]; a.fit(22, 8, 418, 74, '滋啦铁板面', 'fat', '#B83B34', .08); A.put('s_iron', a)
    a = Art(330, 100, '#FCF7E8'); a.rect(3, 3, 327, 97, None, 12, '#7FAE92', 3); a.circ(48, 50, 34, '#D8EBDC'); a.circ(48, 54, 24, '#FFFFFF', ry=17); a.circ(56, 48, 6, '#C06A34'); a.fit(92, 14, 318, 66, '阿婆豆花', 'brush', '#3F7F66', .08); a.fit(110, 71, 300, 88, '甜咸不吵架', 'hei', '#C9403A', .2); A.put('s_tofu', a)
    a = Art(300, 100, '#6E3A2C'); frame(a, 300, 100, '#F2B45A', 5, 2.4, 6); a.fit(18, 12, 282, 88, '一笔糖画', 'cursive', '#FFD078', .04); A.put('s_sugar', a)
    a = Art(300, 100, '#8C5168'); a.rect(4, 4, 296, 96, None, 10, '#F6B957', 3); i_potato(a, 10, 14, 74, '#B8708A', '#fff'); a.fit(92, 14, 288, 86, '炉边红薯', 'cute', '#FFE2A6', .04); A.put('s_potato', a)
    a = Art(420, 104, '#BFE6F6'); a.poly([(0, 104), (0, 70), (40, 40), (70, 62), (110, 26), (150, 64), (190, 44), (240, 78), (420, 86), (420, 104)], '#FFFFFF'); i_ice(a, 12, 8, 84, '#FFFFFF', '#F4775F'); a.fit(108, 12, 410, 74, '雪山水果冰', 'cute', '#2F6AA8', .04, stroke=2, sfill='#FFFFFF'); [a.circ(120 + k * 34, 92, 6, c) for k, c in enumerate(['#F4775F', '#FBC04A', '#92C562', '#C84364', '#F4775F', '#FBC04A', '#92C562', '#C84364'])]; A.put('s_ice', a)
    a = Art(400, 100, '#3F8FC0'); [a.arc(20 + k * 40, 100, 24, 180, 360, '#8FD0EA', 3) for k in range(10)]; a.poly(P(FISH, 14, 20, 78, 56, True), '#F4703C'); a.circ(78, 45, 4, '#3A2030'); a.poly(P(FISH, 322, 30, 64, 46), '#FFFDF6'); a.circ(334, 51, 3.4, '#3A2030'); a.fit(100, 12, 318, 84, '捞金鱼', 'cute', '#FFFDF6', .10, shadow=(2, 3, '#2A5C90')); A.put('s_fish', a)
    a = Art(400, 96, '#F8CBD6'); [a.rect(x, 0, x + 20, 96, '#FBE1E6') for x in range(0, 400, 40)]; i_ring(a, 10, 8, 80, '#D9493E', '#5189CC'); a.fit(98, 10, 390, 64, '百发一中套圈', 'cute', '#A63C5C', .02); a.fit(130, 70, 360, 86, '套中就拿走', 'hei', '#5A3F70', .24); A.put('s_ring', a)
    a = Art(380, 96, '#3A3460'); i_mask(a, 10, 9, 78, '#FFFDF6', '#D9493E'); a.fit(98, 12, 368, 84, '千面面具', 'wei', '#FFE9A8', .10); frame(a, 380, 96, '#D9493E', 4, 2.4); A.put('s_mask', a)
    a = Art(440, 100, '#1E2B33'); [a.line([(0, y), (440, y)], '#243640', 1) for y in range(0, 100, 5)]; a.rect(4, 4, 436, 96, None, 4, '#3FBF7F', 2); a.text(16, 24, '> 收购 出售 续命', 'hei', 15, '#3FBF7F', 'lm'); a.fit(16, 38, 330, 90, '二手算力', 'fat', '#7CF2B0', .10); i_chip(a, 346, 14, 74, '#3FBF7F', '#1E2B33'); A.put('s_chip', a)
    # 占卜摊：摊主自己写的布招牌（深底浅字，夜里自发光才看得清），和一部旧手机的正面（黑边、听筒、圆键、亮屏）
    a = Art(420, 112, '#40327A'); a.rect(0, 0, 420, 5, '#56459A'); a.rect(0, 107, 420, 112, '#56459A'); a.line([(9, 11), (120, 8.6), (260, 10.4), (411, 8.8), (409.6, 58), (411, 102), (270, 103.6), (130, 101.8), (9.4, 103.4), (10.6, 56), (9, 11)], '#A98BE6', 2.2)
    hand(a, 48, 12, 372, 72, '提示词占卜', '#FFF3D0', 4, gap=.05); a.line([(66, 75.4), (170, 73.4), (268, 75.6), (356, 73.6)], '#F2A65A', 2.6); hand(a, 88, 77, 332, 103, '问得好，答得准', '#FFD27A', 9, gap=.06); [star(a, x, y, r, c, 4, .3) for x, y, r, c in ((30, 34, 13, '#F2A65A'), (392, 40, 15, '#C9A0F0'), (374, 86, 8, '#F2A65A'), (46, 84, 8, '#C9A0F0'))]; A.put('s_oracle', a)
    a = Art(72, 144, '#26242E'); a.rect(29, 6, 43, 8.6, '#4B4957', 1); a.rect(5, 14, 67, 124, '#3E86CC'); a.rect(5, 14, 67, 27, '#234E8C'); a.text(9, 20.6, '提示词', 'hei', 8.4, '#FFFFFF', 'lm'); a.rect(56, 18, 63, 23, None, 0, '#FFFFFF', .8); a.rect(57, 19.2, 58.6, 21.8, '#FFD27A'); a.rect(9, 35, 60, 80, '#F4FBF7', 6); a.poly([(9, 70), (9, 86), (20, 78)], '#F4FBF7'); a.text(34.5, 48, '想问', 'hei', 18, '#17142E'); a.text(37, 68, '什么？', 'hei', 15, '#17142E')
    a.rect(9, 104, 63, 119, '#D6EAFB', 5); a.rect(14, 107.5, 16.6, 115.5, '#17142E'); a.circ(36, 134, 6.4, '#4B4957'); a.circ(36, 134, 4.6, '#26242E'); [a.line(q, '#CFE6FA', .9) for q in ([(67, 84), (56, 90), (59, 97), (48, 101)], [(56, 90), (47, 88)])]; A.put('ph_ask', a)
    H('s_oden', 2.1, .46, '咕嘟关东煮', 'navy', 'brush', 'bowl', d=d, ic='#FFFDF6'); 
    a = Art(330, 92, '#CDEBDA'); i_wheel(a, 8, 8, 76, '#F4775F', '#fff'); a.fit(94, 12, 320, 80, '呼呼风车', 'cute', '#2F6A56', .06); a.rect(0, 0, 330, 5, '#3FBF7F'); a.rect(0, 87, 330, 92, '#3FBF7F'); A.put('s_wheel', a)
    H('s_lamp', 2.2, .48, '千盏花灯', 'red', 'brush', 'lant', d=d, ic='#FFD078'); a = Art(230, 74, '#B8363A'); a.fit(10, 8, 220, 66, '冰糖葫芦', 'brush', '#FFF3D6', .06); frame(a, 230, 74, '#F4CE72', 3, 2); A.put('s_haw', a)
    # 小灯箱
    for id, t, st, f in [('open', '营业中', 'white', 'hei'), ('h24', '24小时', 'mint', 'hei'), ('rent', '空房', 'yellow', 'hei'), ('smoke', '香烟', 'red', 'hei'), ('cold', '冰饮', 'sky', 'cute'), ('repair', '修手机', 'orange', 'hei')]: H('m_' + id, .9, .34, t, st, f, d=130)
    # 烟囱大字、澡堂蒸汽圆牌
    a = Art(170, 400, '#F6EEE2'); a.vfit(20, 16, 150, 384, '镜汤', 'brush', '#2F4274'); A.put('chimney', a)
    a = Art(150, 150, '#FFFBF0'); a.circ(75, 75, 74, '#D9493E'); a.circ(75, 75, 64, '#FFFBF0'); i_steam(a, 28, 22, 94, '#D9493E', '#fff'); A.put('bath_o', a)
    a = Art(150, 150, '#FFFBF0'); clockface(a, 75, 75, 73, 10, 9, '#FFFBF0', '#3F7F66', hands=False); A.put('clockface', a)
    # 荧光招牌色块（霓虹箭头等）
    a = Art(220, 90, '#2E2A4A'); a.line([(14, 62), (150, 62), (150, 78), (206, 45), (150, 12), (150, 28), (14, 28), (14, 62)], '#FF9CC8', 5); a.fit(24, 32, 140, 58, '往夜市', 'cute', '#FFE9A8', .1); A.put('arrow', a)
    return A


LANTERNS = dict(ln_market=('#E2493C', '#FFE9B0', ['夜市'], 'brush'), ln_fu=('#D8402F', '#FFD978', ['福'], 'brush'), ln_plain=('#E9523E', '#FFD978', ['吉', '祥'], 'brush'), ln_ramen=('#D93F34', '#FFF6E0', ['拉面'], 'brush'), ln_wine=('#F8EED6', '#B83430', ['酒'], 'brush'), ln_bath=('#F8EED6', '#2F4274', ['汤'], 'brush'),
                ln_white=('#FBF0D8', '#3B3042', ['灯', '火'], 'brush'), ln_navy=('#4A66A8', '#FFF6E0', ['鲸'], 'brush'), ln_pink=('#F6B4C8', '#8C3F60', ['花'], 'brush'), ln_god=('#D8402F', '#FFE9B0', ['土', '地'], 'brush'), ln_yel=('#F9CF66', '#B8483A', ['串'], 'brush'), ln_green=('#9CD8B0', '#2F6A56', ['冰'], 'cute'))


# ---------------------------------------------------------------- 窗（白天看是玻璃反光，夜里乘暖光也好看）
def windows():
    A = Atlas('window', 1024, 0); s = 256
    def base(top='#B9D6E8', bot='#8FB0CC'):
        a = Art(s, s, top); [a.rect(0, y, s, y + 4, mix(top, bot, y / s)) for y in range(0, s, 4)]; return a
    def shine(a, c='#E6F4FA'): a.poly([(20, 256), (70, 256), (190, 0), (140, 0)], mix(c, '#A8CAE0', .35)); a.poly([(86, 256), (100, 256), (220, 0), (206, 0)], mix(c, '#A8CAE0', .35))
    def curt(a, c, l=70, r=70):
        for x0, x1, g in ((0, l, 1), (s - r, s, -1)):
            a.rect(x0, 0, x1, s, c); n = 5
            for k in range(n): x = x0 + (x1 - x0) * k / n; a.poly([(x, 0), (x + (x1 - x0) / n * .4, 0), (x + (x1 - x0) / n * .3, s), (x, s)], lit(c, -.14))
        a.rect(0, 0, s, 16, lit(c, .2))
    L = []
    a = base(); shine(a); curt(a, '#F4E3C4'); L.append(a)
    a = base('#D9E6EE', '#BFD2E0'); [(a.rect(0, y, s, y + 9, '#F2ECDD'), a.rect(0, y + 9, s, y + 11, '#A9B4C4')) for y in range(0, s, 14)]; a.line([(200, 0), (200, 170)], '#8D93A6', 2); L.append(a)
    a = Art(s, s, '#F8F0DA'); [a.rect(x - 2, 0, x + 3, s, '#8A6248') for x in (0, 64, 128, 192, 254)]; [a.rect(0, y - 2, s, y + 3, '#8A6248') for y in (0, 52, 104, 156, 208, 254)]; L.append(a)
    a = base(); curt(a, '#F4B8C6', 84, 60); [a.circ(x, 214 - k * 10, 17, c) for k, (x, c) in enumerate(((120, '#5E9A62'), (138, '#74B862'), (108, '#74B862')))]; a.rect(98, 218, 146, 256, '#C9714D'); L.append(a)
    a = base('#6C82A0', '#8FA0B8'); a.line([(128, 0), (128, 70)], '#4A4F66', 2); a.poly([(100, 96), (156, 96), (140, 66), (116, 66)], '#F4CE72'); a.rect(20, 170, 236, 177, '#7A5240'); [a.rect(28 + k * 26, 170 - h_, 46 + k * 26, 170, c) for k, (h_, c) in enumerate(((44, '#C9714D'), (30, '#E3C88C'), (52, '#6E8CB8'), (36, '#C9403A'), (46, '#84A062'), (28, '#F4CE72'), (40, '#9C7AB8'), (34, '#E9A25C')))]; L.append(a)
    a = base(); shine(a); a.rect(0, 150, s, s, '#F6F2EA'); [a.circ(x, 150, 10, '#F6F2EA') for x in range(8, s, 20)]; [a.circ(x, y, 3.4, '#C7D3DE') for x in range(12, s, 24) for y in range(172, s, 22)]; L.append(a)
    a = base(); curt(a, '#F3D9A8', 60, 40); a.poly(P(CAT, 96, 108, 140), '#4A3A48'); a.circ(150, 146, 4, '#FFE27A'); a.circ(166, 146, 4, '#FFE27A'); L.append(a)
    a = base(); shine(a); curt(a, '#9CC4A4', 96, 88); L.append(a)
    a = base('#7E8FA8', '#8FA0B8'); rng = np.random.default_rng(3)
    for r in range(4):
        x = 8; y = 62 * r + 54
        while x < 240: w = rng.integers(9, 20); h = rng.integers(34, 48); a.rect(x, y - h, x + w, y, ['#C9714D', '#E3C88C', '#6E8CB8', '#C9403A', '#84A062', '#F4E3C4', '#8A6BA8'][rng.integers(7)]); x += w + 1
        a.rect(0, y, s, y + 7, '#7A5240')
    L.append(a)
    a = base(); shine(a); a.line([(0, 30), (s, 30)], '#7A5240', 5); [(a.poly([(x, 36), (x + 44, 36), (x + 54, 60), (x + 44, 66), (x + 44, 150), (x, 150), (x, 66), (x - 10, 60)], c)) for x, c in ((24, '#F6F2EA'), (102, '#F4B8C6'), (180, '#6E8CB8'))]; L.append(a)
    a = base('#DDEAF0', '#C6DAE6'); [a.circ(x + (y // 16 % 2) * 8, y, 6, '#EEF6F9') for x in range(4, s + 8, 16) for y in range(4, s, 16)]; L.append(a)
    a = base('#F3E2BC', '#EBD2A4'); a.poly(smooth([(96, 256), (100, 190), (122, 164), (118, 130), (138, 106), (160, 126), (158, 162), (184, 190), (190, 256)]).tolist(), '#8E7486'); curt(a, '#E8C68A', 40, 40); L.append(a)
    a = Art(s, s, '#F8F0DA'); [a.line([(x, s), (x + 26, 0)], '#B9C49A', 6) for x in (30, 90, 170)]; [a.poly([(x, y), (x + 46, y - 16), (x + 18, y + 6)], '#C6CFA6') for x, y in ((44, 70), (104, 120), (120, 40), (180, 90), (60, 160), (186, 170))]; [a.rect(x - 2, 0, x + 3, s, '#8A6248') for x in (0, 85, 170, 254)]; a.rect(0, 168, s, 176, '#8A6248'); L.append(a)
    a = base('#9FB6CC', '#8AA2BC'); curt(a, '#7C90C0', 100, 100); a.rect(100, 90, 156, 130, '#CDEBFF'); L.append(a)
    a = base(); shine(a); a.rect(0, 188, s, 194, '#7A5240'); [(a.rect(x, 160, x + 34, 188, c), a.circ(x + 17, 150, 18, g)) for x, c, g in ((22, '#C9714D', '#74B862'), (92, '#F6F2EA', '#5E9A62'), (164, '#8FC2EA', '#F4AEC4'))]; L.append(a)
    a = base(); shine(a); L.append(a)
    for i, a in enumerate(L): A.put(f'w{i:02d}', a)
    return A


# ---------------------------------------------------------------- 镂空（叶、花、网、糖画）
def dilate(im):
    a = np.asarray(im).copy(); al = a[..., 3]; idx = ndi.distance_transform_edt(al < 128, return_distances=False, return_indices=True); a[..., :3] = a[..., :3][idx[0], idx[1]]; a[..., 3] = np.where(al >= 128, 255, 0); return Image.fromarray(a, 'RGBA')


def leafs():
    A = Atlas('leaf', 1024, 2); rng = np.random.default_rng(12); G = ['#3F7F58', '#569A5E', '#74B862', '#9CCF6E']
    def lf(a, x, y, l, w, t, c): u = np.array([math.cos(t), math.sin(t)]); n = np.array([-u[1], u[0]]); p = np.array([x, y]); a.poly([tuple(p + u * l * s + n * w * k) for s, k in ((0, 0), (.3, .5), (.6, .42), (1, 0), (.6, -.42), (.3, -.5))], c)
    def clump(w, h, n, l, wd, pal, cy=.55, ry=.42, rx=.44):
        a = Art(w, h)
        for lay in range(len(pal)):
            for _ in range(n): t = rng.uniform(0, math.tau); r = math.sqrt(rng.random()) * (1 - lay * .13); x = w * (.5 + rx * r * math.cos(t)); y = h * (cy + ry * r * math.sin(t) - lay * .035); lf(a, x, y, l * rng.uniform(.7, 1.15), wd * rng.uniform(.8, 1.1), t + rng.uniform(-.9, .9) if r > .4 else rng.uniform(0, math.tau), pal[lay])
        return a
    A.put('bush', clump(256, 256, 95, 42, 24, G)); A.put('bush2', clump(256, 192, 80, 34, 26, ['#4C7F4E', '#6FA35A', '#A3C064', '#C9DA7A'])); A.put('azalea', clump(256, 192, 60, 32, 20, G[:3])); a = A.items['azalea']; b = Art(256, 192); b.im = a.resize((512, 384), Image.LANCZOS); b.d = ImageDraw.Draw(b.im)
    for _ in range(34): x, y = rng.uniform(34, 222), rng.uniform(30, 150); [b.circ(x + 6 * math.cos(q), y + 6 * math.sin(q), 5, ['#F3A9C0', '#F6C6D6', '#EE86A8'][int(rng.integers(3))]) for q in np.arange(5) * math.tau / 5]; b.circ(x, y, 3, '#FFE9A8')
    A.items['azalea'] = b.out()
    a = Art(128, 512)                                      # 爬山虎
    for lay in range(3):
        for _ in range(70): y = rng.random() ** .8 * 500; w = 58 * (1 - y / 560) + 6; x = 64 + rng.uniform(-w, w); s = rng.uniform(13, 22); c = G[lay + (rng.random() > .7 if lay < 3 else 0)]; a.poly([(x, y), (x + s * .7, y + s * .2), (x + s * .5, y + s * .8), (x, y + s * 1.25), (x - s * .5, y + s * .8), (x - s * .7, y + s * .2)], c)
    A.put('ivy', a); a = Art(128, 128); rp = np.random.default_rng(77)      # 落花
    for k in range(46):
        d = 58 * math.sqrt(rp.random()); t = rp.uniform(0, math.tau); x, y = 64 + d * math.cos(t), 64 + d * math.sin(t); l, w, t = rp.uniform(6.5, 10), rp.uniform(4, 6), rp.uniform(0, math.tau); u, n = np.array([math.cos(t), math.sin(t)]), np.array([-math.sin(t), math.cos(t)]); p = np.array([x, y])
        a.poly([tuple(p + u * l * s + n * w * q) for s, q in ((-.5, 0), (-.1, .5), (.35, .42), (.5, .12), (.40, 0), (.5, -.12), (.35, -.42), (-.1, -.5))], ['#F7BFD3', '#F3A6C2', '#FCDCE7', '#F9CBDB'][k % 4])
    A.put('petals', a)
    a = Art(256, 128)
    for lay in range(3):
        for _ in range(36): x = rng.uniform(14, 242); l = rng.uniform(56, 118) * (1 - abs(x - 128) / 330); d = rng.uniform(-26, 26); a.poly([(x - 5, 128), (x + 5, 128), (x + d * .6 + 2, 128 - l * .6), (x + d, 128 - l)], G[lay + 1])
    A.put('grass', a)
    a = Art(128, 384)                                      # 垂柳
    for k in range(9):
        x = 14 + k * 12.5; L = rng.uniform(260, 380); q = rng.uniform(-10, 10); a.line([(x, 0), (x + q, L * .5), (x + q * .6, L)], '#7E9A5A', 1.8)
        for y in np.arange(12, L, 9): lf(a, x + q * min(1, y / L * 2), y, 24, 7, math.pi / 2 + (.5 if int(y / 9) % 2 else -.5), G[1 + int(rng.integers(3))])
    A.put('willow', a)
    a = Art(128, 128); [a.line([(x - 128, 128), (x, 0)], '#9CA9BA', 2.4) for x in range(0, 257, 16)]; [a.line([(x - 128, 0), (x, 128)], '#8592A4', 2.4) for x in range(0, 257, 16)]; A.put('mesh', a)
    a = Art(256, 128); a.rect(0, 0, 256, 7, '#5C6072'); a.rect(0, 118, 256, 126, '#5C6072'); [a.rect(x, 0, x + 6, 128, '#5C6072') for x in range(2, 256, 32)]; [a.arc(x + 21, 40, 11, 0, 360, '#6F7688', 4) for x in range(0, 256, 32)]; [a.arc(x + 21, 84, 11, 0, 360, '#6F7688', 4) for x in range(0, 256, 32)]; A.put('iron', a)
    def sugar(shape, w=144, h=144):
        """糖画：糖浆拉出来的线，外圈深、中间亮，几笔就收。"""
        a = Art(w, h); U = lambda pts: [(8 + x * (w - 16), 6 + y * (h - 34)) for x, y in pts]; cs = []; op = lambda pts, n=8: smooth(pts, n)[: -n]      # op：开口曲线
        cur = lambda *q, n=9: cs.append(U(open_curve(q, n))); loop = lambda *q: cs.append(U(list(smooth(q)) + [smooth(q)[0]])); curl = lambda x, y, r, a0, t=1.4, s=1: cs.append(U([(x + r * (1 - k / 22) * math.cos(a0 + s * k * t * math.tau / 20), y + r * (1 - k / 22) * math.sin(a0 + s * k * t * math.tau / 20)) for k in range(19)]))
        if shape == 'whale':
            loop(*[(x * .96 + .02, y * .8 + .20) for x, y in WHALE[::10]]); cur((.05, .64), (.22, .74), (.42, .72), (.62, .60)); cur((.12, .74), (.28, .82), (.46, .78)); curl(.20, .50, .045, 0, 1.); curl(.27, .16, .10, 1.2, 1.2, -1); curl(.41, .16, .10, 1.9, 1.2); cur((.34, .36), (.34, .26), (.34, .18)); cur((.44, .70), (.40, .86), (.52, .92), (.56, .70)); curl(.55, .50, .08, 3.)
        elif shape == 'fish':
            loop(*[(x, y) for x, y in FISH[::10]]); curl(.17, .46, .05, 0, 1.); cur((.28, .27), (.33, .5), (.28, .73)); [cur((x, .5 - d), (x + .06, .5 - d / 2), (x, .5)) or cur((x, .5), (x + .06, .5 + d / 2), (x, .5 + d)) for x, d in ((.38, .24), (.48, .21), (.58, .14))]; cur((.36, .20), (.46, .02), (.58, .10), (.56, .28)); cur((.40, .80), (.46, .94), (.54, .86), (.52, .74)); cur((.78, .48), (.86, .40), (.93, .28)); cur((.78, .52), (.86, .60), (.93, .72))
        elif shape == 'rabbit':
            loop((.32, .96), (.20, .80), (.26, .62), (.36, .52), (.26, .40), (.28, .02), (.40, .06), (.46, .32), (.56, .32), (.64, .06), (.76, .04), (.74, .40), (.64, .52), (.76, .64), (.80, .82), (.68, .96)); cur((.33, .12), (.35, .22), (.39, .34)); cur((.70, .12), (.67, .22), (.62, .34)); curl(.42, .43, .03, 0, 1.); curl(.59, .43, .03, 0, 1.); cur((.46, .50), (.50, .53), (.55, .50)); curl(.50, .76, .13, 1.); curl(.84, .86, .06, 3.)
        elif shape == 'butterfly':
            for s in (-1, 1): m = lambda *q: [(.5 + s * (x - .5), y) for x, y in q]; loop(*m((.53, .46), (.62, .12), (.86, .02), (.97, .20), (.86, .44), (.66, .50))); loop(*m((.54, .54), (.72, .56), (.86, .74), (.74, .94), (.60, .80))); curl(.5 + s * .27, .26, .10, 0 if s > 0 else math.pi, 1.3, s); curl(.5 + s * .20, .72, .07, 0 if s > 0 else math.pi, 1.2, s); cur(*m((.51, .36), (.54, .16), (.62, .02)))
            loop((.5, .34), (.545, .46), (.53, .70), (.5, .88), (.47, .70), (.455, .46))
        else:                                               # 龙：长身子盘两道弯
            c = np.array(open_curve(((.20, .34), (.30, .52), (.44, .60), (.56, .46), (.54, .24), (.66, .12), (.80, .22), (.80, .46), (.70, .68), (.80, .86), (.95, .80)), 9)); t = np.gradient(c, axis=0); t /= np.linalg.norm(t, axis=1)[:, None]; nn = np.stack([-t[:, 1], t[:, 0]], 1); ww = np.interp(np.linspace(0, 1, len(c)), [0, .12, .6, 1], [.055, .062, .050, .006])[:, None]; cs += [U(c + nn * ww), U(c - nn * ww)]
            for k in range(5, len(c) - 12, 5): p0, p1 = c[k] + nn[k] * ww[k], c[k] - nn[k] * ww[k]; cs.append(U([p0, c[k] + t[k] * .040, p1])); q = c[k] - nn[k] * ww[k]; cs.append(U([q, q - nn[k] * .045 - t[k] * .02, q - t[k] * .035]))
            cur((.20, .36), (.10, .40), (.02, .34), (.03, .26), (.10, .24)); cur((.03, .30), (.11, .31), (.17, .28)); cur((.10, .24), (.14, .16), (.24, .16), (.28, .26), (.24, .36)); curl(.16, .24, .022, 0, 1.); cur((.20, .16), (.22, .06), (.32, .02)); cur((.24, .17), (.30, .11), (.38, .10)); cur((.03, .26), (.0, .14), (.08, .06)); cur((.10, .40), (.08, .50), (.14, .56)); curl(.33, .30, .05, 2.6, 1.1)
            for x, y, d in ((.36, .60, 1), (.62, .20, -1), (.72, .66, -1)): cur((x, y), (x + .03 * d, y + .10), (x - .03 * d, y + .16)); [cs.append(U([(x - .03 * d, y + .16), (x - .03 * d + e, y + .22)])) for e in (-.04, 0, .04)]
        lw = 6. if shape != 'dragon' else 5.
        [a.line(q, '#C97A1E', lw) for q in cs]; [a.circ(*q[k], lw / 2, '#C97A1E') for q in cs for k in (0, -1)]; [a.line(q, '#F2A93A', lw * .62) for q in cs]; [a.line([(x - .8, y - 1.) for x, y in q], '#FFDC84', lw * .22) for q in cs]
        if shape != 'dragon': a.rect(w / 2 - 4, h - 34, w / 2 + 4, h, '#E8D0A0')
        return a
    def open_curve(q, n=9):
        p = np.asarray(q, float); p = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]]); out = []
        for i in range(1, len(p) - 2):
            A_, b, c, d = p[i - 1:i + 3]
            for t in np.arange(n) / n: out.append(.5 * (2 * b + (c - A_) * t + (2 * A_ - 5 * b + 4 * c - d) * t * t + (3 * b - A_ - 3 * c + d) * t ** 3))
        return out + [p[-2]]
    for n in ('whale', 'fish', 'rabbit', 'butterfly'): A.put('sg_' + n, sugar(n))
    A.put('sg_dragon', sugar('dragon', 256, 192))
    for n, c, e in (('gold1', '#F4703C', '#FFD0A0'), ('gold2', '#FFFDF6', '#F4703C'), ('gold3', '#4A3A50', '#8A6BA8')): a = Art(96, 64); a.poly(P(FISH, 4, 6, 88, 52), c); a.poly([(38, 20), (58, 22), (52, 6)], e); a.circ(18, 30, 3.4, '#3A2030'); a.line([(30, 24), (32, 36)], e, 2); A.put(n, a)
    a = Art(128, 128); [a.poly([(64, 64), (64 + 60 * math.cos(t), 64 + 60 * math.sin(t)), (64 + 44 * math.cos(t + .66), 64 + 44 * math.sin(t + .66)), (64 + 18 * math.cos(t + .66), 64 + 18 * math.sin(t + .66))], c) for t, c in zip(np.arange(6) * math.tau / 6, ['#F4775F', '#F8D45E', '#54A368', '#5189CC', '#AE91D4', '#F3B2C3'])]; a.circ(64, 64, 9, '#FFFDF6'); A.put('pinwheel', a)
    a = Art(256, 128); [a.circ(x, y, r, c, ry=r * .42) for x, y, r, c in ((62, 70, 52, '#569A5E'), (170, 56, 44, '#74B862'), (206, 96, 34, '#569A5E'), (120, 104, 26, '#74B862'))]; [a.line([(x, y), (x + 34, y + 5)], '#9CCF6E', 2) for x, y in ((62, 70), (170, 56), (62, 70))]; A.put('lotus', a)
    a = Art(192, 128); [a.line([(x, 128), (x + d, 128 - l)], '#569A5E', 3) for x, d, l in ((40, -8, 90), (80, 4, 108), (120, 10, 84), (156, 6, 100))]
    for x, y, c in ((32, 36, '#F4775F'), (84, 20, '#F8D45E'), (130, 42, '#FFFDF6'), (162, 28, '#AE91D4')): [a.circ(x + 11 * math.cos(q), y + 11 * math.sin(q), 9, c) for q in np.arange(6) * math.tau / 6]; a.circ(x, y, 7, '#F6B552')
    [lf(a, x, 110, 34, 12, t, '#74B862') for x, t in ((44, -.6), (84, -2.4), (120, -.7), (150, -2.3), (60, -2.6))]; A.put('flowers', a)
    im, r = A.build(); return dilate(im), r, A.used
