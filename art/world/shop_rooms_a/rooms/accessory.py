"""星屑饰品：淡紫加银，深紫的星座天花板，柜台正中一条紫水晶银链。x -4.5..4.5，y 0..7，净高 3.3。"""
import math
import random

from kit import parts as P
from kit.paint import Cv, dk, icon, lt, mix, save_png
from kit.room import TEX, Room

X0, X1, D, H = -4.5, 4.5, 7.0, 3.3
LI, AM, PL, SV, IK = '#C9B8F0', '#A06BE0', '#4B3A78', '#D8DCE8', '#3E3566'
CC, RO, RI = (0, 7.55), 2.75, 2.10       # 弧形柜台的圆心、外径、内径
TB = (0, 2.95)                           # 中央展台
STAR = ('白羊', '金牛', '双子', '巨蟹', '狮子', '处女', '天秤', '天蝎', '射手', '摩羯', '水瓶', '双鱼', '碎星', '月光', '雨滴', '晨雾')


def _brand(v):
    w, h = v.w, v.h
    v.grad(0, 0, w, h, [(0, '#5A4690'), (1, '#3A2D66')]); v.rect(10, 10, w - 10, h - 10, None, 24, line='#D8CDF2', lw=4); v.rect(20, 20, w - 20, h - 20, None, 18, line='#8C78BE', lw=1.6)
    r = random.Random(3)
    for _ in range(60): x, y = r.uniform(30, w - 30), r.uniform(26, h - 26); v.star(x, y, r.uniform(2, 6), '#A996DC', 4, .3)
    icon(v, 'moon', h * .62, h * .50, h * .27, '#F4ECFF'); v.star(h * .80, h * .34, h * .09, '#FFE9B8', 5, .46)
    x = h * 1.12
    for ch in '星屑饰品': v.text(x + h * .28, h * .48, ch, 'serifb', h * .54, '#FFFFFF'); x += h * .64
    v.text(x + h * .16, h * .37, 'STARDUST', 'serifb', h * .20, '#E3D8FA', 'lm', maxw=w - x - h * .4); v.text(x + h * .16, h * .64, '把一点点光带回家', 'kai', h * .16, '#C9B8F0', 'lm', maxw=w - x - h * .4)


def _velvet(v):
    """项链墙的丝绒衬板：上深下浅，几颗星和一段星座连线。"""
    w, h = v.w, v.h; r = random.Random(12)
    v.grad(0, 0, w, h, [(0, '#4A3580'), (.55, '#7253AE'), (1, '#9B80D2')])
    for i in range(9): v.poly([(w * (i / 9 + .02), 0), (w * (i / 9 + .06), 0), (w * (i / 9 + .05), h), (w * (i / 9 + .03), h)], '#FFFFFF', .035)
    q = [(.16, .13), (.31, .075), (.47, .12), (.60, .055), (.80, .10), (.86, .17)]
    v.line([(x * w, y * h) for x, y in q], '#C7B4F0', 1.4, .7)
    for i, (x, y) in enumerate(q): v.star(x * w, y * h, (8, 6, 10, 6, 9, 5)[i], '#FFF4D6', 4, .28)
    for _ in range(46): v.star(r.uniform(6, w - 6), r.uniform(6, h - 6), r.uniform(1.6, 4.6), '#EADFFF', 4, .3, a=r.uniform(.35, .85))


def _label(v, a, b_, p, c=AM):
    w, h = v.w, v.h
    v.fill('#FFFFFF'); v.rect(3, 3, w - 3, h - 3, None, 6, line='#CFC2E8', lw=2); v.star(h * .28, h * .30, h * .13, c, 4, .32); v.text(h * .50, h * .30, a, 'serifb', h * .30, IK, 'lm', maxw=w - h * .62); v.text(h * .16, h * .72, b_, 'kai', h * .22, '#7A6BA8', 'lm', maxw=w * .50); v.text(w - h * .14, h * .72, p, 'black', h * .24, c, 'rm', maxw=w * .33)


def _cards(v, k):
    """耳环卡：一张小纸卡挂一对耳环。"""
    w, h = v.w, v.h
    bg = ('#F4EEFC', '#FFFFFF', '#E8DFF9', '#FBEAF1')[k % 4]
    v.fill(bg); v.rect(3, 3, w - 3, h - 3, None, 6, line='#CFC2E8', lw=1.6); v.circ(w / 2, h * .10, w * .06, '#8C78BE'); v.text(w / 2, h * .90, '星屑饰品', 'serif', h * .09, '#8C78BE')
    c = ('#A06BE0', '#E9799B', '#6CA8E8', '#F0B94A', '#7CC8B0', '#8C94B8')[k % 6]
    for x in (.30, .70):
        X = w * x
        v.line([(X, h * .24), (X, h * .40)], '#A7AEC4', 2.4); v.circ(X, h * .23, 4, '#C4CADB')
        q = k % 7
        if q == 0: v.star(X, h * .54, w * .15, c)
        elif q == 1: icon(v, 'moon', X, h * .54, w * .15, c, bg)
        elif q == 2: v.poly([(X, h * .40), (X + w * .10, h * .56), (X, h * .72), (X - w * .10, h * .56)], c); v.poly([(X, h * .40), (X, h * .72), (X - w * .10, h * .56)], lt(c, .45))
        elif q == 3: v.circ(X, h * .50, w * .11, '#FFFFFF'); v.circ(X, h * .50, w * .11, None, line='#C9C2DA', lw=2); v.circ(X - 4, h * .47, w * .03, '#FFFFFF')
        elif q == 4: icon(v, 'heart', X, h * .54, w * .14, c)
        elif q == 5: icon(v, 'sakura', X, h * .54, w * .15, '#F4A6BC', bg)
        else: v.circ(X, h * .54, w * .13, None, line=c, lw=4); v.star(X, h * .54, w * .06, c, 4, .35)


def _mirror(v):
    w, h = v.w, v.h
    v.grad(0, 0, w, h, [(0, '#F6F2FF'), (.55, '#DCD3F4'), (1, '#C3B6E4')])
    v.rect(w * .54, h * .20, w * .86, h * .74, '#FBF9FF', 40); v.rect(w * .69, h * .20, w * .705, h * .74, '#D9CFF0'); v.rect(w * .54, h * .46, w * .86, h * .468, '#D9CFF0'); v.poly([(0, h), (0, h * .82), (w, h * .76), (w, h)], '#B5A6DA')
    for x, q in ((.10, .12), (.27, .04)): v.poly([(w * x, 0), (w * (x + q), 0), (w * (x + q - .36), h), (w * (x - .36), h)], '#FFFFFF', .5)
    v.star(w * .24, h * .22, w * .05, '#FFFFFF', 4, .25)


def _rug(v):
    w = v.w
    c = w / 2
    v.fill('#6B5599'); v.circ(c, c, c, '#6B5599'); v.circ(c, c, c * .955, '#EDE6FA'); v.circ(c, c, c * .93, '#7C66AE'); v.circ(c, c, c * .60, '#EDE6FA'); v.circ(c, c, c * .585, '#6B5599')
    for i in range(24):
        a = math.tau * i / 24; r = .765; v.star(c + c * r * math.cos(a), c + c * r * math.sin(a), c * (.075 if i % 2 else .045), '#D9CCF4' if i % 2 else '#B9A6E2', 5 if i % 2 else 4, .45, math.degrees(a) + 90)
    for i in range(48): a = math.tau * (i + .5) / 48; v.circ(c + c * .875 * math.cos(a), c + c * .875 * math.sin(a), c * .011, '#D9CCF4'); v.circ(c + c * .655 * math.cos(a), c + c * .655 * math.sin(a), c * .009, '#D9CCF4')
    v.star(c, c, c * .54, '#C9B8F0', 8, .42); v.star(c, c, c * .50, '#8A74BE', 8, .40)


def _poster(v, k):
    w, h = v.w, v.h
    if k == 'light':
        v.grad(0, 0, w, h, [(0, '#3A2D66'), (1, '#8C78C8')])
        r = random.Random(8)
        for _ in range(46): v.star(r.uniform(0, w), r.uniform(0, h * .7), r.uniform(2, 7), '#FFFFFF' if r.random() < .5 else '#D9CCF4', 4, .28)
        v.poly([(w * .18, h * .98), (w * .30, h * .70), (w * .70, h * .70), (w * .82, h * .98)], '#F6D3C2'); v.ell(w / 2, h * .70, w * .20, h * .055, '#F6D3C2'); v.star(w / 2, h * .52, w * .20, '#FFE9B8', 5, .48); v.star(w / 2, h * .52, w * .13, '#FFFFFF', 5, .48); v.text(w / 2, h * .14, '把一点点光', 'kai', h * .085, '#FFFFFF'); v.text(w / 2, h * .25, '带回家', 'kai', h * .085, '#FFFFFF')
    else:
        v.fill('#F7F2FE'); v.rect(10, 10, w - 10, h - 10, None, 12, line='#C9B8F0', lw=3); v.text(w / 2, h * .13, '今日幸运石', 'serifb', h * .085, PL, maxw=w * .86)
        v.poly([(w * .5, h * .26), (w * .74, h * .40), (w * .5, h * .72), (w * .26, h * .40)], '#A06BE0'); v.poly([(w * .5, h * .26), (w * .5, h * .72), (w * .26, h * .40)], '#C9A6F4'); v.poly([(w * .5, h * .26), (w * .60, h * .40), (w * .40, h * .40)], '#EADCFB'); v.text(w / 2, h * .82, '紫水晶', 'serifb', h * .085, AM); v.text(w / 2, h * .92, '适合想说又没说出口的人', 'kai', h * .047, '#7A6BA8', maxw=w * .88)


def _plugbg(v):
    """插件柜背板：六边形电路星图。"""
    w, h = v.w, v.h
    v.grad(0, 0, w, h, [(0, '#5B4799'), (1, '#8C76C8')])
    r = random.Random(4)
    s = 34
    for j in range(-1, int(h / (s * 1.5)) + 2):
        for i in range(-1, int(w / (s * 1.732)) + 2):
            x, y = (i + .5 * (j % 2)) * s * 1.732, j * s * 1.5
            q = [(x + s * .94 * math.cos(math.radians(60 * k + 30)), y + s * .94 * math.sin(math.radians(60 * k + 30))) for k in range(6)]
            v.line(q + q[:1], '#A493DC', 1.6)
            if r.random() < .22: v.poly(q, '#A999E0', .35)
            if r.random() < .30: v.star(x, y, 7, '#FFFFFF', 4, .28)


def art(R):
    R.mat('paint', shade='#CFC4EC', tex='shop_pal.png'); R.mat('wall', color='#FFFFFF', shade='#DDD3F2', tex='accessory_wall.png', tile=(1.5, H)); R.mat('floor', 'ground', shade='#CBBDE6', tex='accessory_floor.png', tile=1.5)
    R.mat('ceil', 'sign', color='#FFFFFF', shade='#E4DAF6', tex='accessory_ceil.png', night=1.2, tile=(9.0, 7.0)); R.soft['ceil'] = .15
    R.mat('goods', shade='#CEC2EA', tex='accessory_goods.png'); R.mat('sign', 'sign', shade='#DCD2F2', tex='accessory_sign.png', night=1.2); R.mat('lamp', 'lamp', shade='#FFFFFF', tex='shop_pal.png', night=2.0)
    R.mat('glass', 'glass', color='#EFE6FF', shade='#DCD0F4', alpha=.17); R.mat('sky', color='#FFFFFF', shade='#F6F2FD', tex='shop_sky.png'); R.mat('pave', 'ground', shade='#C8BEE4', tex='shop_pave.png', tile=1.2)
    g = R.atlas('goods', 2048, 1024)
    for i in range(14): g.add(f'ec{i}', 110, 152, _cards, i)
    g.add('mirror', 230, 300, _mirror); g.add('rug', 524, 524, _rug); g.add('po_light', 230, 328, _poster, 'light'); g.add('po_stone', 230, 328, _poster, 'stone')
    for i, t in enumerate(STAR): g.add(f'dl{i}', 62, 27, lambda v, t=t: (v.fill('#FFFFFF'), v.rect(1.5, 1.5, 60.5, 25.5, None, 3, line='#B9A6E2', lw=1.4), v.text(31, 13.5, t, 'serifb', 16, IK)))
    for k, a, b_, p, c in (('l_chain', '银链', '入门款，很轻', '试戴免费', '#7C86A8'), ('l_amy', '紫水晶链', '心跳快时会发光', '40,000', AM), ('l_tas', '流苏银链', '走路有星星的声音', '120,000', '#C4568C'), ('l_star', '一小块流星', '非卖品', '看看就好', PL), ('l_ring', '星轨戒指', '尺码可调', '3,600', AM), ('l_brace', '月相手链', '每天换一颗', '5,200', AM), ('l_clip', '星星发夹', '夹住刘海和灵感', '1,800', '#C4568C'), ('l_box', '首饰盒', '附小镜子', '4,800', '#7C86A8')):
        g.add(k, 200, 82, _label, a, b_, p, c)
    for i, (a, b_, p, c) in enumerate((('内存条', '记性变好一点', '50,000', '#3E8FD8'), ('长上下文插件', '前面说的都记得', '60,000', '#7D57C2'), ('温控插件', '想稳就稳，想野就野', '80,000', '#E0702E'), ('散热贴', '冷静一下', '40,000', '#2FA89C'))): g.add(f'pg{i}', 200, 82, _label, a, b_, p, c)
    g.add('mat', 330, 180, lambda v: (v.fill('#7C66AE'), v.rect(9, 9, 321, 171, None, 10, line='#EDE6FA', lw=3), v.text(165, 80, '欢迎光临', 'serifb', 54, '#FFFFFF'), v.text(165, 138, '小心，地上有星星', 'kai', 25, '#D9CCF4')))
    g.add('velp', 340, 524, _velvet); g.add('logo', 108, 90, lambda v: (v.fill('#3A2D66'), icon(v, 'moon', 46, 47, 27, '#F4ECFF'), v.star(74, 30, 13, '#FFE9B8', 4, .3)))
    g.add('plugbg', 400, 358, _plugbg); g.add('chip', 150, 60, lambda v: (v.fill('#2B2550'), [v.rect(8 + i * 24, 12, 26 + i * 24, 40, '#4A4180', 2) for i in range(6)], [v.rect(6 + i * 9, 50, 12 + i * 9, 60, '#E2C27A') for i in range(16)], v.line([(8, 6), (142, 6)], '#7CD8FF', 2)))
    s = R.atlas('sign', 2048, 512)
    s.add('brand', 1420, 250, _brand)
    s.add('plug', 760, 100, lambda v: (v.grad(0, 0, 760, 100, [(0, '#3A2D66'), (1, '#5A4690')], horiz=True), icon(v, 'gem', 56, 50, 32, '#B9E4FF'), v.text(108, 50, '插件专柜', 'serifb', 56, '#FFFFFF', 'lm'), v.text(736, 52, '戴上就变强，摘下还是你', 'kai', 30, '#D9CCF4', 'rm')))
    s.add('stars', 760, 100, lambda v: (v.fill('#F4EEFC'), v.rect(5, 5, 755, 95, None, 12, line='#B9A6E2', lw=3), v.star(52, 50, 28, AM, 5, .46), v.text(98, 50, '星星抽屉', 'serifb', 54, PL, 'lm'), v.text(736, 52, '九十六格，拉开看看', 'kai', 32, '#7A6BA8', 'rm')))
    s.add('neck', 760, 100, lambda v: (v.fill('#F4EEFC'), v.rect(5, 5, 755, 95, None, 12, line='#B9A6E2', lw=3), icon(v, 'moon', 52, 50, 28, AM, '#F4EEFC'), v.text(98, 50, '项链', 'serifb', 54, PL, 'lm'), v.text(736, 52, '挑一条，挂住今天的月亮', 'kai', 32, '#7A6BA8', 'rm')))
    s.add('exit', 240, 80, lambda v: (v.fill('#6FA08E'), v.text(120, 32, '安全出口', 'black', 34, '#FFFFFF'), v.text(120, 62, 'EXIT', 'black', 19, '#FFFFFF')))
    s.add('pos', 176, 114, lambda v: (v.fill('#F4EEFC'), v.rect(0, 0, 176, 22, '#7C66AE'), v.text(7, 11, '星屑饰品 收银', 'sans', 12, '#FFFFFF', 'lm'), [v.rect(6 + (i % 3) * 56, 28 + (i // 3) * 27, 56 + (i % 3) * 56, 50 + (i // 3) * 27, c, 4) for i, c in enumerate(('#C9B8F0', '#F9C9D8', '#BFD9F6', '#E8DFF9', '#D8DCE8', '#C9B8F0'))], v.text(88, 98, '合计 40,000', 'black', 16, AM)))
    s.add('pos_c', 130, 73, lambda v: (v.fill('#3A2D66'), v.text(65, 23, '合计 40,000 token', 'sans', 12, '#D9CCF4'), v.text(65, 50, '很适合你', 'black', 19, '#FFFFFF')))


def textures():
    w = 512
    v = Cv(w, w, '#F7F3FC')                 # 地面：菱形大理石，交点嵌小银星
    v.poly([(w / 2, 0), (w, w / 2), (w / 2, w), (0, w / 2)], '#EDE5F9')
    for a, b_ in (((w / 2, 0), (w, w / 2)), ((w, w / 2), (w / 2, w)), ((w / 2, w), (0, w / 2)), ((0, w / 2), (w / 2, 0))): v.line([a, b_], '#D3C6EA', 3); v.line([(a[0], a[1] + 3), (b_[0], b_[1] + 3)], '#FFFFFF', 2)
    for x, y in ((w / 2, 0), (w / 2, w), (0, w / 2), (w, w / 2)): v.star(x, y, 30, '#B7A6DC', 4, .30); v.star(x, y, 15, '#F4EEFC', 4, .30)
    for x, y in ((0, 0), (w, 0), (0, w), (w, w), (w / 2, w / 2)): v.star(x, y, 13, '#DCCFF0', 4, .3)
    save_png(v.done('#F7F3FC').convert('RGB'), TEX / 'accessory_floor.png')
    w, h = 512, 1024
    v = Cv(w, h, '#EFE8FA')
    y = lambda z: h * (1 - z / H)
    v.grad(0, 0, w, h, [(0, '#D9CCF4'), (.35, '#EBE2FA'), (1, '#F6F1FD')])
    r = random.Random(12)
    for i in range(4):                      # 墙纸：往上越来越密的星屑
        for j in range(12):
            z = 1.05 + j * .19; x = w * (i + .5 * (j % 2) + .25) / 4; q = 3.2 + 6.5 * (j / 12)
            if z < 3.1: v.star(x, y(z), q, '#CDBDEB' if (i + j) % 3 else '#FFFFFF', 4, .28)
    v.rect(0, y(.92), w, h, '#FBF9FF'); v.rect(0, y(.96), w, y(.90), '#FFFFFF'); v.rect(0, y(.905), w, y(.895), '#C6BCE0'); v.rect(0, y(.965), w, y(.957), '#C6BCE0')
    for i in range(2): x = w * i / 2; v.rect(x + 22, y(.80), x + w / 2 - 22, y(.20), None, 12, line='#CBC0E4', lw=5); v.rect(x + 34, y(.76), x + w / 2 - 34, y(.24), None, 8, line='#E6DDF6', lw=2.4)
    save_png(v.done('#EFE8FA').convert('RGB'), TEX / 'accessory_wall.png')
    w = 1024                                 # 天花板：星座图，一张铺满整间
    v = Cv(w, w, '#4A3A7C')
    v.grad(0, 0, w, w, [(0, '#54438C'), (.5, '#46387A'), (1, '#5A4892')])
    for x, y0, a, b_, c in ((.30, .34, .34, .20, '#5D4C98'), (.72, .62, .30, .24, '#64529F'), (.62, .20, .22, .12, '#5F4E9B'), (.18, .78, .22, .16, '#5F4E9B')): v.ell(w * x, w * y0, w * a, w * b_, c)
    r = random.Random(21)
    for _ in range(420): q = r.random() ** 3; v.circ(r.uniform(0, w), r.uniform(0, w), .8 + 2.0 * q, mix('#8E7CC4', '#FFFFFF', q))
    for _ in range(60): v.star(r.uniform(0, w), r.uniform(0, w), r.uniform(4, 9), '#E9DEFF', 4, .22)
    C = [[(.10, .16), (.17, .11), (.25, .15), (.31, .10), (.33, .20), (.26, .24), (.25, .15)], [(.58, .10), (.66, .13), (.73, .09), (.81, .13), (.86, .21), (.80, .26), (.73, .22), (.66, .13)], [(.12, .46), (.18, .40), (.26, .43), (.30, .51), (.23, .56), (.18, .52), (.12, .46)], [(.72, .44), (.79, .39), (.88, .42), (.91, .50), (.84, .55), (.79, .39)], [(.10, .80), (.18, .75), (.27, .78), (.33, .86), (.24, .91), (.27, .78)], [(.62, .78), (.70, .73), (.77, .79), (.86, .76), (.92, .84), (.83, .90), (.77, .79)], [(.44, .72), (.50, .66), (.56, .72), (.50, .80), (.44, .72)], [(.42, .24), (.48, .30), (.55, .27), (.52, .36), (.48, .30)]]
    for q in C:
        v.line([(w * a, w * b_) for a, b_ in q], '#B9A6E2', 2.2)
        for i, (a, b_) in enumerate(q): v.circ(w * a, w * b_, 7, '#6E5CAA'); v.star(w * a, w * b_, 13 if i % 3 == 0 else 9, '#FFF3D0' if i % 3 == 0 else '#FFFFFF', 4, .30)
    v.circ(w * .5, w * .47, 70, None, line='#A996DC', lw=2); v.circ(w * .5, w * .47, 96, None, line='#8E7CC4', lw=1.6)
    save_png(v.done('#4A3A7C').convert('RGB'), TEX / 'accessory_ceil.png')


# ================================================================ 首饰
def gem(b, r, skin, up=.45, dn=1.25, n=6, sy=1.):
    """切面宝石，尖朝下，腰线在原点。"""
    b.grid([[(q * math.cos(math.tau * j / n), q * math.sin(math.tau * j / n) * sy, z) for j in range(n + 1)] for q, z in ((.0005, -r * dn), (r, 0), (r * .62, r * up))], skin, smooth=False, t=lambda i, j: .25 + .6 * i); b.face([(r * .62 * math.cos(math.tau * j / n), r * .62 * math.sin(math.tau * j / n) * sy, r * up) for j in range(n)], skin, t=(1.,) * n)


def crystal(b, r, h, skin, n=6):
    b.grid([[(q * math.cos(math.tau * j / n), q * math.sin(math.tau * j / n), z) for j in range(n + 1)] for q, z in ((r * .86, 0), (r, h * .62), (.0005, h))], skin, smooth=False, t=lambda i, j: .15 + .8 * i)


def spark(b, r, skin, a=.20, sz=1.25):
    """六个尖的立体星：哪个方向看都是星。"""
    ax = ((r, 0, 0), (-r, 0, 0), (0, r, 0), (0, -r, 0), (0, 0, r * sz), (0, 0, -r * sz))
    q = r * a
    for i, s in enumerate(ax):
        k = i // 2
        sg = 1 if s[k] > 0 else -1
        c = []
        for u, w in ((1, 1), (-1, 1), (-1, -1), (1, -1)):
            p = [0, 0, 0]; p[k] = q * sg; p[(k + 1) % 3] = q * u; p[(k + 2) % 3] = q * w; c.append(tuple(p))
        for j in range(4): f = (s, c[j], c[(j + 1) % 4]); b.face(f if sg > 0 else f[::-1], skin, t=(1., .35, .35))


def moon(b, r, d, skin, side=None, n=12):
    """弯月，朝 -Y。"""
    A = [(r * math.cos(math.radians(60 + 240 * k / n)), r * math.sin(math.radians(60 + 240 * k / n))) for k in range(n + 1)]
    B = []
    for k in range(n + 1):
        w = .42 * math.sin(math.pi * k / n) ** .8
        B.append((A[k][0] * (1 - w), A[k][1] * (1 - w * .92)))
    for k in range(n):
        f = (A[k], A[k + 1], B[k + 1], B[k])
        b.face([(p[0], -d / 2, p[1]) for p in f], skin, t=(.8, .8, .5, .5)); b.face([(p[0], d / 2, p[1]) for p in f[::-1]], skin, t=(.5,) * 4)
        b.face([(A[k][0], -d / 2, A[k][1]), (A[k][0], d / 2, A[k][1]), (A[k + 1][0], d / 2, A[k + 1][1]), (A[k + 1][0], -d / 2, A[k + 1][1])], side or skin, t=(.95,) * 4); b.face([(B[k + 1][0], -d / 2, B[k + 1][1]), (B[k + 1][0], d / 2, B[k + 1][1]), (B[k][0], d / 2, B[k][1]), (B[k][0], -d / 2, B[k][1])], side or skin, t=(.3,) * 4)


def charm(b, k, r=.014):
    """链坠，挂点在原点，往下垂。"""
    c = ('amethyst', 'crystal', 'silver', 'rosegold', 'skyl', 'pink', 'gold')[k % 7]
    q = k % 6
    if q == 0: _g(b, 0, 0, -r * 1.1, r, c)
    elif q == 1:
        with b.at(0, 0, -r * 1.3): b.star(r * 1.35, r * .7, c, back=False)
    elif q == 2:
        with b.at(0, 0, -r * 1.4): moon(b, r * 1.4, r * .5, c, n=6)
    elif q == 3: b.ball(0, 0, -r, r, 'snow', 7, 5)
    elif q == 4:
        with b.at(0, 0, -r * 1.5): spark(b, r * 1.4, c)
    else:
        for i in (-1, 0, 1): _g(b, i * r * 1.5, 0, -r * (1.2 if i else 2.0), r * .8, c)


def _g(b, x, y, z, r, c):
    with b.at(x, y, z): gem(b, r, c)


def strand(b, w, drop, k, skin='silver', beads=0, n=12):
    """挂在钩上的一条项链，平贴在 y=0 前面，原点是挂点。"""
    pt = lambda a: (w / 2 * math.sin(a) * (1 - .15 * math.cos(a)), 0, -drop * (1 - math.cos(a)) / 2)
    b.tube([pt(math.tau * i / n) for i in range(n)], .0026, skin, 3, closed=True)
    if beads:
        for i in range(beads): a = math.pi + (i - (beads - 1) / 2) * .34; p = pt(a); b.ball(p[0], p[1] - .002, p[2], .0085 if i % 2 else .0065, ('amethyst', 'snow', 'crystal', 'rosegold')[(i + k) % 4], 5, 3)
    with b.at(0, -.003, -drop - .002): charm(b, k)


BUST = ((.050, .046, .022), (.058, .061, .034), (.105, .077, .050), (.150, .096, .059), (.180, .109, .054), (.198, .106, .046), (.214, .086, .040), (.230, .058, .036), (.250, .041, .034), (.272, .036, .033), (.296, .035, .032), (.303, .029, .027))
BZ = [.050, .053, .058, .070, .088, .106, .124, .142, .158, .172, .184, .194, .203, .212, .221, .231, .242, .256, .275, .294, .300, .303]
BUSTS = P.smooth_rows(BUST, BZ)


def _girth(z):
    for (z0, a0, b0), (z1, a1, b1) in zip(BUSTS, BUSTS[1:]):
        if z <= z1: t = max(0, (z - z0) / (z1 - z0)); return a0 + (a1 - a0) * t, b0 + (b1 - b0) * t
    return BUSTS[-1][1:]


def drape(low=.152, high=.252, off=.0035, p=1.5):
    """项链在颈模表面上的走线：a=0 在后颈，pi 在胸前最低处。"""
    def f(a, out=0.):
        t = ((1 - math.cos(a)) / 2) ** p
        z = high + (low - high) * t
        w, d = _girth(z)
        return (w + off + out) * math.sin(a), (d + off + out) * math.cos(a), z
    return f


def bust(b, h=.30, skin='velvetl', k=0, chain='silver', hero=False, n=12):
    """丝绒颈模，朝 -Y，戴一条项链。"""
    with b.at(s=h / .30):
        b.lathe([(.052, 0), (.052, .008), (.044, .014), (.013, .024), (.012, .055)] if hero else [(.052, 0), (.052, .010), (.013, .022), (.012, .055)], 'silver', 28 if hero else 10)
        b.grid([[(w * math.cos(math.tau * j / n), d * math.sin(math.tau * j / n), z) for j in range(n + 1)] for z, w, d in (BUSTS if hero else P.smooth_rows(BUST, (.050, .058, .100, .145, .178, .198, .214, .232, .256, .303)))], skin, wrap=True); b.face([(.028 * math.cos(math.tau * j / n), .026 * math.sin(math.tau * j / n), .303) for j in range(n)], skin, t=(.9,) * n)
        f = drape(.146 if hero else (.158, .150, .164)[k % 3])
        m = 40 if hero else 12
        b.tube([f(math.tau * i / m) for i in range(m)], .0028 if hero else .0024, chain, 4 if hero else 3, closed=True)
        p = f(math.pi)
        if hero:                           # 紫水晶银链：主石、两侧小石、三缕流苏
            with b.at(p[0], p[1] - .008, p[2] - .026):
                gem(b, .021, 'amethyst', .55, 1.30, 8, .62)
                with b.at(0, .001, -.003, rx=90): b.torus(.0275, .0028, 'silver', 28, 5)
            for q in (-1, 1):
                for j, a in enumerate((.42, .78, 1.12)):
                    e = f(math.pi + q * a, .003)
                    with b.at(e[0], e[1], e[2] - .006): gem(b, (.0115, .0095, .0075)[j], ('crystal', 'amethyst', 'crystal')[j], .5, 1.25, 6, .75)
            for q in (-1, 0, 1): b.tube([(q * .009, p[1] - .010, p[2] - .054), (q * .012, p[1] - .010, p[2] - .078 - .012 * (q == 0))], .0014, 'silver', 3); _g(b, q * .012, p[1] - .010, p[2] - .084 - .012 * (q == 0), .0048, 'crystal')
        else:
            for q in (-1, 1): e = f(math.pi + q * .55, .002); b.ball(e[0], e[1], e[2], .0062, ('snow', 'amethyst', 'crystal')[k % 3], 5, 3)
            with b.at(p[0], p[1] - .002, p[2]): charm(b, k, .013)


def ring_cone(b, h=.10, skin='velvetl', c='amethyst'):
    b.lathe([(.028, 0), (.026, .008), (.006, h)], skin, 8)
    with b.at(z=h * .45): b.torus(.0175, .0030, 'silver', 9, 3); _g(b, 0, -.0205, 0, .0068, c)


def tbar(b, w=.20, h=.13, skin='velvetl', k=0):
    """手链架。"""
    b.lathe([(.045, 0), (.045, .008), (.010, .014), (.010, h - .02)], 'silver', 8)
    with b.at(0, 0, h, ry=90): b.lathe([(.0, -w / 2), (.024, -w / 2 + .006), (.024, w / 2 - .006), (0, w / 2)], skin, 9)
    for i in range(4):
        with b.at(-w * .34 + i * w * .226, 0, h - .008, ry=90): b.torus(.031, .0032 + .0012 * (i % 2), ('silver', 'rosegold', 'silver', 'gold')[(i + k) % 4], 11, 3)
        if i % 2 == 0: _g(b, -w * .34 + i * w * .226, -.020, h - .036, .0075, ('amethyst', 'crystal', 'pink')[(i + k) % 3])


def jbox(b, c='lilac', k=0, w=.10):
    """打开的首饰盒。"""
    b.rbox(-w / 2, -w * .4, 0, w / 2, w * .4, .034, .010, c, bev=0, seg=2, top='velvetd')
    with b.at(0, w * .4, .034, rx=-68): b.rbox(-w / 2, -w * .8, 0, w / 2, 0, .020, .010, c, bev=0, seg=2, bottom='snow')
    if k % 2: b.tube([(-.012, 0, .034), (-.010, 0, .052), (0, 0, .058), (.010, 0, .052), (.012, 0, .034)], .0022, 'silver', 4); _g(b, 0, 0, .064, .008, ('amethyst', 'skyl', 'pink')[k % 3])
    else: [_g(b, s * .018, 0, .044, .007, ('crystal', 'pink', 'gold')[k % 3]) for s in (-1, 1)]


def dome(b, r, h, base='silver', n=16):
    b.lathe([(r * 1.12, 0), (r * 1.12, .016), (r * 1.02, .024), (0, .024)], base, n); b.lathe([(r, .024), (r, h * .62), (r * .86, h * .84), (r * .5, h * .97), (0, h)], '~glass', n); b.ball(0, 0, h + .010, .012, base, 7, 5)


def bottle_star(b, k, r=.045, h=.13):
    """星屑瓶：玻璃罐里装着彩色小星星。"""
    c = ('crystal', 'pink', 'yellowl', 'skyl', 'amethyst', 'mintl')[k % 6]
    b.lathe([(r * .92, .004), (r * .92, h * .73), (0, h * .78)], c, 9)
    for q in range(2):
        with b.at(r * .42 * (1 - 2 * q), -r * .3 * q, h * .785 + .004 * q, rz=40 * q - 20, ry=25 * q): b.star(r * .34, r * .2, ('snow', c)[q])
    b.lathe([(r, 0), (r, h * .86)], '~glass', 9); b.lathe([(0, h * .86), (r * 1.05, h * .86), (r * 1.05, h * 1.0), (r * .96, h * 1.04), (0, h * 1.04)], 'cork', 9)


def spark_at(b, x, y, z, r, c):
    with b.at(x, y, z): spark(b, r, c)


# ================================================================ 建筑细节
def arch_pts(x0, x1, zs, z1, n=16):
    xm, w = (x0 + x1) / 2, (x1 - x0) / 2
    return [(xm - w * math.cos(math.pi * i / n), zs + (z1 - zs) * math.sin(math.pi * i / n)) for i in range(n + 1)]


def spandrel(b, x0, x1, zs, z1, y0, y1, skin='#wall', back='offwhite', ztop=None):
    """矩形洞口上方补成拱形：y1 面朝室内。"""
    q = arch_pts(x0, x1, zs, z1)
    zt = ztop or z1
    for a, c in zip(q, q[1:]):
        f = [(a[0], y1, a[1]), (a[0], y1, zt), (c[0], y1, zt), (c[0], y1, c[1])]
        b.face(f, skin, t=(.8,) * 4); b.face([(p[0], y0, p[2]) for p in f[::-1]], back, t=(.8,) * 4); b.face([(a[0], y0, a[1]), (a[0], y1, a[1]), (c[0], y1, c[1]), (c[0], y0, c[1])], 'snow', t=(.6,) * 4)


def molding(b, q, w, y0, y1, skin, bead=None):
    """沿 (x, z) 折线走一圈线脚，室内一侧朝 +Y，往外宽 w。"""
    n = len(q)
    N = []
    for i in range(n):
        a, c = q[max(0, i - 1)], q[min(n - 1, i + 1)]
        d = math.hypot(c[0] - a[0], c[1] - a[1]) or 1
        N.append((-(c[1] - a[1]) / d, (c[0] - a[0]) / d))
    o = [(p[0] + m[0] * w, p[1] + m[1] * w) for p, m in zip(q, N)]
    for i in range(n - 1):
        a, c, e, f = q[i], q[i + 1], o[i + 1], o[i]
        b.face(((a[0], y1, a[1]), (f[0], y1, f[1]), (e[0], y1, e[1]), (c[0], y1, c[1])), skin, t=(.7, .95, .95, .7)); b.face(((f[0], y1, f[1]), (f[0], y0, f[1]), (e[0], y0, e[1]), (e[0], y1, e[1])), skin, t=(.9,) * 4); b.face(((a[0], y0, a[1]), (a[0], y1, a[1]), (c[0], y1, c[1]), (c[0], y0, c[1])), skin, t=(.4,) * 4)
    if bead: b.tube([(p[0] + m[0] * w * .5, y1 + .004, p[1] + m[1] * w * .5) for p, m in zip(q, N)], .010, bead, 5, caps=False)


def front(b, R):
    with b.tag('门脸'):
        for x0, x1 in ((-3.95, -1.5), (1.5, 3.95)):
            P.window(b, x0, x1, .46, 2.80, 2, 'white', rows=(1.95,), d=.08, w=.05); spandrel(b, x0, x1, 2.05, 2.785, -.12, .12, ztop=2.80)
            molding(b, [(x0, .46)] + arch_pts(x0, x1, 2.05, 2.785) + [(x1, .46)], .09, .12, .155, 'white', 'silver'); b.box(x0 - .12, .12, .40, x1 + .12, .30, .46, 'white', .012, skip='s')
            for i in range(7):                                        # 窗里垂下来的星星串
                x = x0 + .22 + (x1 - x0 - .44) * i / 6; zt = 2.05 + .735 * math.sqrt(max(0, 1 - ((x - (x0 + x1) / 2) / ((x1 - x0) / 2)) ** 2)) - .02
                L = (.95, .55, 1.15, .70, 1.05, .50, .85)[i]
                b.tube([(x, .055, zt), (x, .055, zt - L)], .0022, 'silver', 3, caps=False)
                for j in range(3):
                    with b.at(x, .055, zt - L * (.40 + .30 * j), rz=i * 30 + j * 25): spark(b, (.050, .034, .042)[(i + j) % 3], ('snow', 'silver', 'crystal', 'yellowl')[(i * 2 + j) % 4])
            with b.at(rz=180):                                        # 薄纱
                for a, c, tx in ((-x1 - .22, -x1 + .52, -x1 - .02), (-x0 - .52, -x0 + .22, -x0 + .02)): P.curtain(b, a, c, .14, 2.92, -.235, 'lilacl', 4, .05, .8, (tx, 1.25, .16, 'silver'))
            b.tube([(x0 - .28, .262, 2.95), (x1 + .28, .262, 2.95)], .013, 'silver', 6); [spark_at(b, x, .262, 2.95, .05, 'silver') for x in (x0 - .31, x1 + .31)]
        # 门：双开玻璃门加扇形亮子
        spandrel(b, -.9, .9, 2.24, 2.84, -.12, .12, ztop=2.85); molding(b, [(-.9, 0)] + arch_pts(-.9, .9, 2.24, 2.84) + [(.9, 0)], .11, .12, .165, 'white', 'silver'); b.box(-.9, -.05, 2.20, .9, .05, 2.26, 'white', .008, skip='we')
        q = arch_pts(-.88, .88, 2.26, 2.82, 12)
        for a, c in zip(q, q[1:]): b.face(((0, -.003, 2.26), (c[0], -.003, c[1]), (a[0], -.003, a[1])), '~glass'); b.face(((0, .003, 2.26), (a[0], .003, a[1]), (c[0], .003, c[1])), '~glass')
        for i in (3, 6, 9): b.tube([(0, 0, 2.27), (q[i][0], 0, q[i][1])], .011, 'silver', 5, caps=False)
        with b.at(0, .02, 2.27): spark(b, .07, 'silver')
        with b.at(1.22, .121, 2.42, rz=180): b.box(-.15, -.022, -.05, .15, 0, .05, 'white', .006, skip='n'); b.sheet(-.14, -.0465, .14, .0465, -.0235, '@exit')
        for s, nm in ((-1, 'A_door_l'), (1, 'A_door_r')):
            with b.obj(nm, (s * .89, 0, 0)):
                a, c = (-.885, -.004) if s < 0 else (.004, .885)
                f = lambda *q, **k: b.box(*q, 'white', .007, **k)
                f(a, -.022, .015, c, .022, .30); f(a, -.022, 2.10, c, .022, 2.19); f(a, -.022, .30, a + .075, .022, 2.10, skip='tb'); f(c - .075, -.022, .30, c, .022, 2.10, skip='tb')
                b.box(a + .10, -.028, .07, c - .10, .028, .24, 'lilacl', .008); P.pane(b, a + .075, .30, c - .075, 2.10, 0); b.box(a + .075, -.010, 1.66, c - .075, .010, 1.68, 'silver', skip='we')
                xh = c - .16 if s < 0 else a + .16
                for y in (-1, 1):                                     # 星星把手
                    b.tube([(xh, y * .045, .82), (xh, y * .045, 1.42)], .011, 'silver', 6)
                    for z in (.86, 1.38): b.tube([(xh, 0, z), (xh, y * .045, z)], .007, 'silver', 5, caps=False)
                    with b.at(xh, y * .060, 1.12, rz=0 if y < 0 else 180): b.star(.085, .045, 'silver')
                for x, z, r in ((.30, 1.86, .05), (.52, 1.92, .034), (.62, 1.80, .024)): X = a + .10 + x if s < 0 else c - .10 - x; [b.face([(p[0], y * .0045, p[1]) for p in star2(X, z, r)][::-y], 'snow', t=(.9,) * 10, convex=False) for y in (-1, 1)]
            R.col(a, -.03, 0, c, .03, 2.2, 'C_' + nm)
        P.rug(b, 0, .72, 1.05, .57, '@mat', edge='lilac')


def star2(x, z, r, n=5, inner=.46):
    return [(x + r * (1 if i % 2 == 0 else inner) * math.sin(math.pi * i / n), z + r * (1 if i % 2 == 0 else inner) * math.cos(math.pi * i / n)) for i in range(2 * n)][::-1]


# ================================================================ 各区
def center_table(b, R, rng):
    x, y = TB
    with b.at(x, y, 0), b.tag('中央展台'):
        n = 40
        b.prism(b.ngon(0, 0, 1.72, n), .001, .012, 'lilac', False, smooth=50); b.face([(p[0], p[1], .012) for p in b.ngon(0, 0, 1.72, n)], '@rug', uv=[(.5 + p[0] / 2, .5 + p[1] / 2) for p in b.ngon(0, 0, 1, n)])
        m = 64                                                        # 垂到地面的丝绒桌布
        G = [[((r + a * math.sin(j * math.tau / 4)) * math.cos(math.tau * j / m), (r + a * math.sin(j * math.tau / 4)) * math.sin(math.tau * j / m), z) for j in range(m + 1)] for r, a, z in ((.86, .045, .016), (.80, .032, .36), (.755, .010, .70), (.745, 0, .74))]
        b.grid(G, 'velvetl', g=lambda p: .25 * max(0, .7 - p.z)); b.lathe([(.7495, .7385), (.735, .755), (0, .755)], 'velvetl', 32); b.lathe([(.742, .699), (.768, .710), (.742, .721)], 'silver', 32)
        for r0, r1, z0, z1, sk in ((.50, .49, .755, .90, 'velvet'), (.25, .24, .90, 1.07, 'velvetl')): b.lathe([(r0, z0), (r1, z1 - .012), (r1 - .012, z1), (0, z1)], sk, 28); b.lathe([(r0 + .002, z0 + .010), (r0 + .010, z0 + .016), (r0 + .002, z0 + .022)], 'silver', 28)
        with b.at(z=1.07): dome(b, .15, .40); [_c3(b, q, .024) for q in range(5)]
        with b.at(z=1.07 + .245): spark(b, .085, '!warmglow', .24)
        b.tube([(0, 0, 1.10), (0, 0, 1.21)], .003, 'silver', 4)
        for i in range(8):                                            # 第二层：手链架和戒指锥交替
            a = i * 45 + 10
            with b.at(.375 * math.cos(math.radians(a)), .375 * math.sin(math.radians(a)), .90, rz=a + 90):
                if i % 2 == 0: tbar(b, .17, .11, 'snow', i)
                else: [ring_at(b, dx, 0, h, c) for dx, h, c in ((-.045, .075, 'amethyst'), (.0, .11, 'crystal'), (.045, .085, 'pink'))]
        for i in range(12):                                           # 第一层
            a = i * 30 - 90
            with b.at(.625 * math.cos(math.radians(a)), .625 * math.sin(math.radians(a)), .755, rz=a + 90):
                q = i % 4
                if q == 0: bust(b, .22, ('snow', 'velvetd', 'snow')[i // 4], i // 4 + 2)
                elif q == 1: P.tent(b, 0, -.03, 0, .15, .0615, '@' + ('l_ring', 'l_brace', 'l_clip')[i // 4], 0)
                elif q == 2: jbox(b, ('lilac', 'pinkl', 'skyl')[i // 4], i // 2)
                else:
                    b.box(-.075, -.04, 0, .075, .05, .012, 'snow', .003, skip='b')
                    for j in range(2):
                        with b.at(-.036 + j * .072, .02, .012, rx=-18): b.box(-.030, 0, 0, .030, .003, .083, 'snow', skip='b', south=f'@ec{(i + j * 5) % 14}')
        P.tent(b, 0, -.188, 1.07, .14, .0574, '@l_star', 0)
    R.colcyl(x, y, .86, 0, 1.5, 14)


def _c3(b, i, r):
    a = i * 72
    with b.at(.075 * math.cos(math.radians(a)), .075 * math.sin(math.radians(a)), .024, rx=16 * math.sin(math.radians(a)) * -1, ry=16 * math.cos(math.radians(a))): crystal(b, r * (.8 + .15 * (i % 3)), .07 + .03 * (i % 3), ('crystal', 'amethyst', 'lilacl')[i % 3])


def ring_at(b, x, y, h, c):
    with b.at(x, y, 0): ring_cone(b, h, 'velvetl', c)


def counter(b, R):
    cx, cy = CC
    A0, A1 = 228, 312
    at = lambda a, r: (cx + r * math.cos(math.radians(a)), cy + r * math.sin(math.radians(a)))
    with b.at(cx, cy, 0), b.tag('柜台'):
        n = 22
        P.arc_solid(b, [(RO - .06, 0), (RO - .06, .09), (RI + .05, .09), (RI + .05, 0)], 'violet', n, A0 + .4, A1 - .4)
        P.arc_solid(b, [(RO, .09), (RO, .60), (RO + .015, .615), (RO + .015, .64), (RI, .64), (RI, .09)], 'white', n, A0, A1)
        for z in (.13, .60): b.lathe([(RO + .002, z - .008), (RO + .010, z), (RO + .002, z + .008)], 'silver', n, A0, A1)
        for i in range(9):                                            # 柜身：竖格和星星
            a = A0 + 4.6 + i * 9.35
            with b.at(rz=a + 90): 
                b.box(-.18, -RO - .010, .19, .18, -RO + .02, .54, ('lilacl', 'snow')[i % 2], .008, skip='n')
                with b.at(0, -RO - .012, .365): b.star(.075 if i % 2 == 0 else .05, .026, 'silver', back=False)
        # 玻璃陈列层
        P.arc_solid(b, [(RI + .34, .64), (RI + .34, .97), (RI, .97), (RI, .64)], 'white', n, A0, A1)
        b.lathe([(RO - .01, .645), (RI + .34, .645)], 'velvet', n, A0, A1); b.lathe([(RO, .64), (RO, .985)], '~glass', n, A0, A1); b.lathe([(RO, .985), (RI + .36, .985)], '~glass', n, A0, A1)
        P.arc_solid(b, [(RI + .40, .97), (RI + .40, 1.005), (RI - .04, 1.005), (RI - .04, .97)], 'white', n, A0 - .6, A1 + .6); P.arc_solid(b, [(RO + .012, .972), (RO + .012, .998), (RO - .014, .998), (RO - .014, .972)], 'silver', n, A0 - .3, A1 + .3); b.lathe([(RI + .335, .955), (RI + .345, .945)][::-1], '!lilacglow', n, A0, A1)
        for a in (A0 + .3, A1 - .3):                                  # 两端：白色侧板
            with b.at(rz=a + 90): b.box(-.014, -RO - .004, .64, .014, -RI - .34, .972, 'white', .004, skip='b')
        for i in range(17):                                           # 柜里：戒指、手链、耳环、首饰盒
            a = A0 + 4 + i * 4.75
            with b.at(rz=a + 90):
                with b.at(0, -RO + .15, .646):
                    q = i % 4
                    if q == 0: ring_at(b, -.03, 0, .075, 'amethyst'); ring_at(b, .03, .02, .095, 'pink')
                    elif q == 1: jbox(b, ('snow', 'lilac', 'pinkl', 'skyl')[i // 4 % 4], i // 2, .11)
                    elif q == 2: tbar(b, .15, .085, 'snow', i)
                    else:
                        with b.at(0, .02, 0, rx=-24): b.box(-.055, 0, 0, .055, .008, .15, 'snow', .003, skip='b'); [b.box(-.050 + j * .053, -.003, .018, -.003 + j * .053, 0, .083, 'snow', skip='bn', south=f'@ec{(i + j * 3) % 14}') for j in range(2)]
    # 台面：紫水晶银链
    zt = 1.005
    with b.at(0, cy - RI - .19, zt), b.tag('紫水晶银链'):
        b.lathe([(.17, 0), (.17, .030), (.155, .040), (.155, .062), (.145, .070), (0, .070)], None, 36, skins=['silver', 'silver', 'velvetd', 'silver', 'velvetd'])
        with b.at(0, -.01, .070): bust(b, .40, 'velvetd', hero=True, n=32)
        with b.at(0, .115, .285): P.arch_ring(b, .225, .014, .016, 'silver', 48); P.arch_ring(b, .211, .008, .010, '!lilacglow', 48); [(_star_on(b, .24, a)) for a in range(0, 360, 45)]
        b.tube([(0, .108, .0), (0, .108, .075)], .009, 'silver', 6)
        for i, (x, y, r, h, rx, ry) in enumerate(((-.125, .02, .020, .085, 6, -14), (-.150, -.02, .014, .055, -8, -20), (.125, .03, .022, .095, 8, 14), (.152, -.015, .013, .050, -8, 22), (-.10, .055, .013, .065, 14, -4), (.10, .06, .012, .055, 16, 6))):
            with b.at(x, y, .066, rx=rx, ry=ry): crystal(b, r, h, ('crystal', 'amethyst', 'lilacl')[i % 3])
        P.tent(b, .0, -.215, 0, .23, .0943, '@l_amy', 0)
    with b.tag('台面'):
        px, py = at(249, RI + .20)
        with b.at(px, py, zt, rz=-21): bust(b, .32, 'velvetd', 2); P.tent(b, .14, -.05, 0, .17, .0697, '@l_chain', 4)
        px, py = at(236, RI + .19)
        with b.at(px, py, zt, rz=-34): bust(b, .36, 'velvetl', 1); [b.tube([(q * .011, -.074, .172 + .004 * q * q), (q * .013, -.080, .105 + .006 * q * q)], .0015, 'silver', 3) for q in range(-3, 4)]; P.tent(b, -.15, -.05, 0, .17, .0697, '@l_tas', -6)
        px, py = at(297, RI + .20)
        with b.at(px, py, zt, rz=27, s=.92): P.register(b, '@pos', '@pos_c', 'snow', 'violet')
        px, py = at(284, RI + .22); P.card_reader(b, px, py, zt, 14, 'lilac')
        px, py = at(308, RI + .19); roses(b, px, py, zt, 5, .20)
    # 台后：两侧矮柜围起来
    for s in (-1, 1):
        with b.tag('矮柜'):
            x0, x1 = sorted((s * 2.02, s * 2.50))
            b.box(x0, 5.62, 0, x1, D, .08, 'violet', skip='b'); b.box(x0, 5.60, .08, x1, D, .93, 'white', .012, skip='bn'); b.box(x0 - .03, 5.57, .93, x1 + .03, D, .97, 'snow', .012, skip='n'); xs = x0 - .001 if s < 0 else x1 + .001
            for i in range(3): y = 5.66 + i * .44; b.box(xs - .010, y, .14, xs + .010, y + .40, .87, 'lilacl', .006); b.ball(xs + s * .020, y + .2, .5, .016, 'silver', 7, 5)
            b.box(x0 + .04, 5.588, .14, x1 - .04, 5.602, .87, 'lilacl', .005, skip='n')
            with b.at((x0 + x1) / 2, 5.585, .5): b.star(.09, .03, 'silver', back=False)
            roses(b, (x0 + x1) / 2, 5.92, .97, 8, .32, big=True)
            for i in range(3): bottle_at(b, (x0 + x1) / 2 + (-.10, .08, -.04)[i], 6.28 + .18 * i, .97, i + (3 if s > 0 else 0), (.13, .17, .11)[i])
        R.col(x0, 5.56, 0, x1, D, 1.05)
    for i in range(6):
        a0, a1 = math.radians(A0 - .6 + 14.2 * i), math.radians(A0 - .6 + 14.2 * (i + 1))
        R.colprism([(cx + r * math.cos(a), cy + r * math.sin(a)) for r, a in ((RI - .06, a0), (RO + .03, a0), (RO + .03, a1), (RI - .06, a1))], 0, 1.15)


def bottle_at(b, x, y, z, k, h):
    with b.at(x, y, z): bottle_star(b, k, .055, h)


def _star_on(b, r, a):
    with b.at(r * math.cos(math.radians(a)), -.022, r * math.sin(math.radians(a))): b.star(.024, .014, 'silver', back=False)


def roses(b, x, y, z, n, h, big=False):
    """一瓶白玫瑰。"""
    k = 1.35 if big else 1.
    with b.at(x, y, z):
        b.lathe([(.035 * k, 0), (.052 * k, .04 * k), (.046 * k, .10 * k), (.030 * k, .13 * k), (.038 * k, .15 * k), (.032 * k, .15 * k), (0, .11 * k)], 'silver', 14)
        for i in range(n):
            a = i * 137.5; r = (.030 + .055 * (i / n) ** .5) * k; zz = h * (1.0 - .28 * i / n) + .04
            p = (r * math.cos(math.radians(a)), r * math.sin(math.radians(a)))
            b.tube([(p[0] * .25, p[1] * .25, .12 * k), (p[0], p[1], zz)], .004, 'leafd', 3, caps=False)
            with b.at(p[0], p[1], zz, rz=a, ry=22): P.rose(b, 0, 0, 0, .040 * k, ('snow', 'snow', 'lilacl')[i % 3], ('pinkl', 'lilacl', 'snow')[i % 3])
            if i % 2 == 0:
                with b.at(p[0] * .6, p[1] * .6, zz * .72, rz=a - 90, rx=10): P.leaf(b, .10 * k, .045 * k, .5, 'leaf')


def back_wall(b, R):
    """台后的月亮壁龛和店招。"""
    with b.at(0, D, 0), b.tag('壁龛'):
        q = arch_pts(-1.18, 1.18, 1.55, 2.22, 20)
        b.face([(-1.18, -.012, .97)] + [(1.18, -.012, .97)] + [(p[0], -.012, p[1]) for p in q[::-1]], 'violet', t=(.2, .2) + tuple((p[1] - .9) / 1.4 for p in q[::-1]), k=-.90)
        with b.at(rz=180): molding(b, [(-1.18, .97)] + q + [(1.18, .97)], .13, 0, .10, 'white', 'silver')
        b.box(-1.95, -.46, 0, 1.95, 0, .08, 'violet', skip='nb'); b.box(-1.95, -.48, .08, 1.95, 0, .93, 'white', .012, skip='n'); b.box(-1.98, -.50, .93, 1.98, 0, .97, 'snow', .010, skip='n')
        for i in range(6): x = -1.93 + i * .645; b.box(x, -.492, .13, x + .62, -.48, .88, ('lilacl', 'white')[i % 2], .007, skip='n'); b.ball(x + (.56 if i % 2 == 0 else .06), -.502, .52, .014, 'silver', 7, 5)
        for z, w in ((1.30, 1.06), (1.60, .98)): b.box(-w, -.24, z, -.36, -.012, z + .022, '~glass', skip='n'); b.box(.36, -.24, z, w, -.012, z + .022, '~glass', skip='n'); [b.box(x - .012, -.24, z - .010, x + .012, -.012, z - .001, 'silver', skip='n') for x in (-w + .05, -.42, .42, w - .05)]
        with b.at(0, -.10, 1.62): moon(b, .30, .07, '!warmglow', 'silver', 24)                       # 月亮灯
        with b.at(.10, -.12, 1.62): b.star(.085, .05, '!bulb', back=True)
        b.tube([(.10, -.12, 1.70), (.10, -.10, 1.90)], .003, 'silver', 3, caps=False); b.tube([(0, -.10, 1.90), (0, -.07, 2.24)], .004, 'silver', 4, caps=False)      # 月亮挂在拱顶，星星挂在月亮上
        for x, z, r in ((-.16, 2.06, .040), (.30, 1.98, .030), (.24, 1.24, .028), (-.36, 1.98, .022), (.12, 1.16, .020)):
            with b.at(x, -.05, z): spark(b, r, '!bulb')
        for sd in (-1, 1):
            for j, z in enumerate((.97, 1.322, 1.622)):
                for i in range(3):
                    x = sd * (.50 + i * .20)
                    if abs(x) > (1.06, 1.0, .92)[j] - .04: continue
                    with b.at(x, -.13, z, rz=-6 * sd):
                        q2 = (i + j * 2 + (sd > 0)) % 4
                        if q2 == 0: b.box(-.065, -.05, 0, .065, .05, .07, ('lilac', 'snow', 'pinkl')[j], .004, skip='b'); b.box(-.010, -.052, 0, .010, .052, .072, 'silver', skip='b'); [P.poly_y(b, -.006, .012, [(0, .07), (g * .035, .10), (g * .04, .074)][::g], 'silver', 'silver', 'silver') for g in (-1, 1)]
                        elif q2 == 1: jbox(b, ('skyl', 'lilac', 'snow')[j], i + j)
                        elif q2 == 2: bottle_star(b, i + j + (3 if sd > 0 else 0), .045, .15)
                        else: bust(b, .22, 'velvetl', i + j)
        # 店招
        b.box(-1.36, -.12, 2.44, 1.36, 0, 2.95, 'plum', .02, skip='n'); b.sheet(-1.34, 2.459, 1.34, 2.459 + 2.68 * 250 / 1420, -.1225, '@brand')
        for s in (-1, 1):
            with b.at(s * 1.52, -.08, 2.70): spark(b, .11, '!warmglow')
            with b.at(s * 1.72, -.06, 2.56): spark(b, .06, '!bulb')
            P.curtain(b, min(s * 1.42, s * 2.02), max(s * 1.42, s * 2.02), .99, 3.12, -.05, 'violet', 4, .07, .35); 
    R.col(-2.0, D - .52, 0, 2.0, D, 2.4)
    phases(b, -3.32, False); phases(b, 3.32, True)


def phases(b, xc, wane):
    """月相挂饰：一条垂下的银链挂五个月亮。"""
    with b.at(xc, D, 0), b.tag('月相'):
        zc = lambda t: 2.42 - .20 * (1 - t * t)
        P5 = [(-1 + q * .5) for q in range(5)]
        b.tube([(t * .88, -.020, zc(t) + .16) for t in [-1.12 + 2.24 * i / 12 for i in range(13)]], .0035, 'silver', 4)
        for s in (-1, 1): spark_at(b, s * .985, -.030, zc(1.12) + .16, .035, 'silver')
        for i, t in enumerate(P5):
            r = (.085, .100, .125, .100, .085)[i]
            z = zc(t) - .06
            b.tube([(t * .88, -.020, zc(t) + .16), (t * .88, -.020, z + r * .9)], .0025, 'silver', 3, caps=False); b.ball(t * .88, -.022, zc(t) + .16, .011, 'crystal', 5, 3)
            with b.at(t * .88, -.030, z, ry=180 if (i > 2) != wane else 0):
                if i in (0, 4): moon(b, r, .024, 'silver', n=12)
                elif i in (1, 3): P.poly_y(b, -.012, .024, [(r * math.cos(math.radians(a)), r * math.sin(math.radians(a))) for a in range(90, 271, 15)], 'silver', 'silver', 'silver', smooth=40)
                else: P.poly_y(b, -.014, .028, b.ngon(0, 0, r, 20), 'silver', '!warmglow', 'silver', smooth=40); [b.face([(x + q[0], -.0168, z_ + q[1]) for q in b.ngon(0, 0, rr, 8)], '!bulb') for x, z_, rr in ((-.04, .03, .026), (.045, -.01, .018), (-.01, -.055, .020))]


def neck_wall(b, R, rng):
    with b.at(X0, 0, 0, rz=90), b.tag('项链墙'):
        a, c = 1.95, 5.20
        b.box(a, -.42, 0, c, 0, .08, 'violet', skip='nb'); b.box(a, -.44, .08, c, 0, .80, 'white', .012, skip='n'); b.box(a - .03, -.46, .80, c + .03, 0, .84, 'snow', .010, skip='n')
        for i in range(6): x = a + .02 + i * .5375; b.box(x, -.452, .12, x + .515, -.44, .76, ('lilacl', 'white', 'snow')[i % 3], .007, skip='n'); b.ball(x + .257, -.462, .66, .013, 'silver', 7, 5)
        k = 0
        for m in range(3):
            x0 = a + .06 + m * 1.075; x1 = x0 + .98
            q = arch_pts(x0, x1, 1.95, 2.35, 14)
            b.face([(x0, -.02, .84), (x1, -.02, .84)] + [(p[0], -.02, p[1]) for p in q[::-1]], '@velp', uv=[((x - x0) / (x1 - x0), (z - .84) / 1.51) for x, z in [(x0, .84), (x1, .84)] + q[::-1]], k=-.94)
            with b.at(rz=180): molding(b, [(-x1, .84)] + arch_pts(-x1, -x0, 1.95, 2.35, 14) + [(-x0, .84)], .045, 0, .06, 'white')
            for r, z in enumerate((2.02, 1.52)):
                n = 6
                b.tube([(x0 + .07, -.085, z), (x1 - .07, -.085, z)], .007, 'silver', 6)
                for sx in (x0 + .09, x1 - .09): b.tube([(sx, -.085, z), (sx, -.02, z)], .006, 'silver', 4, caps=False)
                for i in range(n):
                    x = x0 + .13 + (x1 - x0 - .26) * i / (n - 1)
                    with b.at(x, -.094, z, rz=rng.uniform(-6, 6)): strand(b, .082 + .014 * (i % 2), (.30, .25, .34, .28)[(i + r) % 4], k, ('silver', 'silver', 'rosegold', 'silver', 'gold')[(k + m) % 5], 5 if (i + r) % 3 == 0 else 0)
                    k += 1
        for i in range(6):                                            # 台面上的颈模
            x = a + .30 + i * .53
            with b.at(x, -.25, .84, rz=rng.uniform(-12, 12)): bust(b, (.30, .25, .33)[i % 3], ('snow', 'velvetd', 'lilac', 'snow')[i % 4], i, ('silver', 'gold', 'silver', 'rosegold')[i % 4])
        P.tent(b, a + .47, -.36, .84, .19, .078, '@l_chain'); P.tent(b, a + 1.86, -.36, .84, .19, .078, '@l_amy'); P.tent(b, c - .47, -.36, .84, .19, .078, '@l_tas')
        b.box(a + .62, -.05, 2.52, c - .62, 0, 2.80, 'white', .012, skip='n'); b.sheet(a + .64, 2.527, c - .64, 2.527 + (c - a - 1.28) * 100 / 760, -.0525, '@neck')
        with b.at(a + .30, -.003, 2.66): b.star(.12, .05, 'silver', back=False)
        with b.at(c - .30, -.019, 2.66): moon(b, .13, .04, 'silver')
    R.col(X0, 1.92, 0, X0 + .48, 5.23, 2.4)


def drawers(b, R, rng):
    """九十六格小抽屉。"""
    with b.at(X1, 0, 0, rz=-90), b.tag('抽屉墙'):
        a, c = -5.05, -1.85
        nx, nz = 12, 8
        w, h, z0 = (c - a - .10) / nx, .178, .42
        b.box(a, -.36, 0, c, 0, .08, 'violet', skip='nb'); b.box(a, -.38, .08, c, 0, z0 - .02, 'white', .012, skip='nt'); b.box(a - .02, -.40, z0 - .04, c + .02, 0, z0 - .01, 'silver', .006, skip='n'); b.box(a + .006, -.36, z0 - .01, c - .006, 0, z0 + nz * h + .03, 'violet', skip='nbwe'); b.box(a - .03, -.41, z0 + nz * h + .03, c + .03, 0, z0 + nz * h + .07, 'snow', .010, skip='n')
        for x in (a, c - .05): b.box(x, -.385, z0 - .01, x + .05, 0, z0 + nz * h + .03, 'white', .006, skip='ntb')
        for i in range(4): x = a + .03 + i * .79; b.box(x, -.394, .12, x + .765, -.38, .35, 'lilacl', .007, skip='n'); b.ball(x + .38, -.404, .235, .014, 'silver', 7, 5)
        op = {(2, 5): .16, (3, 5): .09, (7, 3): .18, (9, 6): .12, (5, 2): .14}
        for i in range(nx):
            for j in range(nz):
                x, z = a + .05 + i * w, z0 + j * h
                o = op.get((i, j), 0)
                t = (math.sin(i * .62 + j * .55) + 1) / 2
                sk = ('snow', 'lilacl', 'crystal', 'lilac')[min(3, int(t * 4))]
                y = -.378 - o
                b.box(x + .006, y, z + .006, x + w - .006, y + .016, z + h - .006, sk, .005, skip='n' if not o else '')
                b.sheet(x + w / 2 - .040, z + .092, x + w / 2 + .040, z + .127, y - .0015, f'@dl{(i * 5 + j * 3) % 16}')
                with b.at(x + w / 2, y, z + .050): b.star(.0125, .030, 'silver', 1., 3, back=False)
                if o:                                                 # 拉开的抽屉：里面是一格格珠子
                    b.box(x + .012, y + .016, z + .010, x + .020, -.36, z + h - .05, 'snow', skip='b'); b.box(x + w - .020, y + .016, z + .010, x + w - .012, -.36, z + h - .05, 'snow', skip='b'); b.box(x + .020, y + .016, z + .008, x + w - .020, -.36, z + .016, 'snow', skip='ns')
                    for q in range(int(o / .034)):
                        for r in range(5): b.ball(x + .045 + r * (w - .09) / 4, y + .036 + q * .034, z + .030, .017, ('amethyst', 'pink', 'crystal', 'yellowl', 'skyl')[(q * 2 + r) % 5], 4, 2)
        zt = z0 + nz * h + .07
        for i in range(9):                                            # 上面一排星屑瓶
            with b.at(a + .28 + i * .33, -.20 + .03 * (i % 2), zt): bottle_star(b, i, .062, (.17, .22, .15)[i % 3])
        b.box(a + .50, -.05, 2.38, c - .50, 0, 2.70, 'white', .012, skip='n'); b.sheet(a + .52, 2.397, c - .52, 2.397 + (c - a - 1.04) * 100 / 760, -.0525, '@stars')
        P.frame(b, a - .55, 1.62, .50, .72, 0, '@po_light', 'silver', .03, .02)
        P.frame(b, a - 1.25, 1.62, .50, .72, 0, '@po_stone', 'silver', .03, .02)
    R.col(X1 - .42, 1.82, 0, X1, 5.08, 2.1)


def plugins(b, R):
    """插件专柜：四个发光小台，给对手和队友加被动。"""
    with b.at(X1, .98, 0, rz=-90), b.tag('插件专柜'):
        L, d = .66, .52
        b.box(-L + .03, -d + .03, 0, L - .03, 0, .08, 'plum', skip='nb'); b.box(-L, -d, .08, L, 0, .80, 'plum', .014, skip='n'); b.box(-L - .02, -d - .02, .80, L + .02, 0, .84, 'silver', .008, skip='n'); b.box(-L + .08, -d - .010, .16, L - .08, -d, .72, 'violet', .008, skip='n')
        with b.at(0, -d - .012, .44): b.star(.13, .04, '!lilacglow', back=False)
        b.box(-L, -.03, .84, L, 0, 2.02, 'violet', skip='nb', k=-.90, south='@plugbg'); b.box(-L - .02, -d + .10, 2.02, L + .02, 0, 2.26, 'plum', .012, skip='n'); b.sheet(-L + .01, 2.055, L - .01, 2.055 + (2 * L - .02) * 100 / 760, -d + .0975, '@plug'); b.box(-L + .05, -.40, 2.005, L - .05, -.36, 2.02, '!lilacglow', skip='t')
        for x in (-L, L - .025): b.box(x, -d + .01, .84, x + .025, -d + .035, 2.02, 'silver', .004, skip='tb')
        b.face(((-L, -d + .02, .84), (L, -d + .02, .84), (L, -d + .02, 2.02), (-L, -d + .02, 2.02)), '~glass')
        for s in (-1, 1): b.face(((s * L, -d + .035, .84), (s * L, -.03, .84), (s * L, -.03, 2.02), (s * L, -d + .035, 2.02))[::s], '~glass')
        b.box(-L + .03, -.44, 1.42, L - .03, -.03, 1.44, '~glass', skip='n'); [b.box(x, -.44, 1.411, x + .02, -.03, 1.419, 'silver', skip='n') for x in (-L + .05, L - .07)]
        for i in range(4):
            x, z = (-.32, .32)[i % 2], (1.441, .84)[i // 2]
            with b.at(x, -.22, z):
                b.cyl(0, 0, 0, .05, .115, 'snow', 'snow', 18, bev=.006, bottom=i < 2); b.cyl(0, 0, .0505, .054, .092, '!lilacglow', n=18)
                P.tent(b, 0, -.165, 0, .24, .0984, f'@pg{i}', under=i < 2)
                with b.at(0, 0, .055, rz=-12, s=1.45):
                    if i == 0:                                        # 内存条
                        with b.at(z=-.021, rx=-10): b.box(-.13, -.006, .02, .13, .006, .125, 'navy', .002, south='@chip', north='@chip'); b.box(-.132, -.009, .100, .132, .009, .128, 'silver', .003)
                    elif i == 1:                                      # 长上下文：展开的卷轴
                        for s in (-1, 1): b.cyl(s * .10, 0, .005, .165, .020, 'crystal', 'silver', 12); b.cyl(s * .10, 0, .165, .180, .010, 'silver', n=8)
                        G = [[(-.10 + .2 * j / 8, -.012 * math.sin(math.pi * j / 8) - .006, .018 + .135 * k) for j in range(9)] for k in range(2)]; b.grid(G, 'paper', double=.002); [b.box(-.07, -.021, .04 + q * .022, .07 - .03 * (q % 2), -.0195, .046 + q * .022, 'violet', skip='nbtwe') for q in range(5)]
                    elif i == 2:                                      # 温控：旋钮
                        with b.at(0, 0, .085, rx=90): b.lathe([(.082, -.02), (.082, .010), (.070, .022), (.050, .022), (.046, .036), (0, .036)], None, 24, skins=['silver', 'silver', 'snow', 'orange', 'orange'])
                        for q in range(9):
                            a = math.radians(210 - q * 30)
                            with b.at(.060 * math.cos(a), -.0235, .085 + .060 * math.sin(a), ry=90 - math.degrees(a)): b.box(-.003, 0, -.008, .003, .002, .008, ('blue', 'skyd', 'aqua', 'mint', 'yellow', 'gold', 'orange', 'red', 'red')[q], skip='n')
                        b.box(-.004, -.0375, .088, .004, -.036, .125, 'snow', skip='n')
                    else:                                             # 散热贴
                        for q in range(3):
                            with b.at(-.03 + q * .03, .02 - q * .02, .01, rx=-14, rz=-8 + q * 8): P.poly_y(b, 0, .006, b.rrect(-.055, 0, .055, .13, .018, 3), 'aqua', ('skyl', 'aqua', 'mintl')[q], 'skyl', smooth=60); b.box(-.03, -.002, .058, .03, .001, .070, 'snow', skip='n'); b.box(-.006, -.0036, .034, .006, .001, .094, 'snow', skip='n')
    R.col(X1 - .56, .30, 0, X1, 1.66, 2.3)


def vanity(b, R):
    """试戴镜台：椭圆镜，顶上一弯月亮，一圈小灯。"""
    with b.at(X0, 1.0, 0, rz=90), b.tag('试戴镜台'):
        b.rbox(-.62, -.46, .70, .62, 0, .745, .07, 'white', bev=.010, seg=3); b.box(-.56, -.42, .56, .56, -.02, .70, 'white', .008, skip='t')
        for i in range(2): b.box(-.54 + i * .55, -.432, .585, -.01 + i * .55, -.42, .68, 'lilacl', .005, skip='n'); b.ball(-.275 + i * .55, -.442, .632, .013, 'silver', 7, 5)
        for x in (-.52, .52):
            for y in (-.38, -.06):
                with b.at(x, y, 0): b.lathe([(.016, 0), (.012, .10), (.022, .34), (.030, .56)], 'white', 8)
        with b.at(0, -.075, 1.30):
            e = [(.36 * math.cos(math.tau * i / 28), .50 * math.sin(math.tau * i / 28)) for i in range(28)]
            b.face([(p[0], -.004, p[1]) for p in e], '@mirror', uv=[(.5 + p[0] / .72, .5 + p[1] / 1.0) for p in e], k=-1.)
            for r0, r1, y0, y1, sk in ((1.0, 1.13, -.004, -.03, 'silver'),):
                for i in range(28):
                    p, q = e[i], e[(i + 1) % 28]
                    f = lambda p, k, y: (p[0] * k, y, p[1] * k)
                    b.face((f(p, 1, -.004), f(q, 1, -.004), f(q, 1.05, -.030), f(p, 1.05, -.030))[::-1], 'silver', t=(.3, .3, .9, .9)); b.face((f(p, 1.05, -.030), f(q, 1.05, -.030), f(q, 1.14, -.012), f(p, 1.14, -.012))[::-1], 'white', t=(.9, .9, .6, .6)); b.face((f(p, 1.14, -.012), f(q, 1.14, -.012), f(q, 1.14, .02), f(p, 1.14, .02))[::-1], 'white', t=(.5,) * 4)
            b.face([(p[0] * 1.14, .02, p[1] * 1.14) for p in e][::-1], 'lilac', t=(.4,) * 28)
            for i in range(12): a = math.tau * (i + .5) / 12; b.ball(.36 * 1.095 * math.cos(a), -.030, .50 * 1.095 * math.sin(a), .017, '!bulb', 7, 5)
            with b.at(0, -.012, .665): moon(b, .10, .03, 'silver')
            with b.at(.03, -.018, .665): b.star(.040, .024, 'silver', back=False)
            for x in (-.30, .30): b.tube([(x, .0, -.555), (x * .9, .0, -.40)], .012, 'silver', 6)
        # 桌面小物
        b.cyl(-.40, -.22, .745, .757, .10, 'silver', 'velvetl', 16)
        for i in range(3): ring_at2(b, -.44 + i * .04, -.22 + .02 * (i % 2), .757, ('amethyst', 'crystal', 'pink')[i])
        for x, c, h in ((.34, 'crystal', .10), (.43, 'pinkl', .075), (.50, 'skyl', .12)):
            with b.at(x, -.22, .745): b.rbox(-.028, -.018, 0, .028, .018, h * .66, .008, c, bev=.004, seg=2); b.cyl(0, 0, h * .66, h * .8, .009, 'silver', n=8); b.ball(0, 0, h * .88, .016, 'silver', 8, 5)
        with b.at(.12, -.24, .745, rz=14):                             # 手模，指头上套着戒指
            b.lathe([(.032, 0), (.032, .010), (.015, .022), (.014, .06), (.022, .085), (.022, .11)], 'snow', 9)
            for i, (x, l) in enumerate(((-.017, .050), (-.006, .066), (.006, .062), (.017, .048))): b.tube([(x, 0, .10), (x * 1.5, -.004, .11 + l)], .0062, 'snow', 5); 
            b.tube([(.018, 0, .082), (.040, -.006, .118)], .0062, 'snow', 5); _g(b, -.0085, -.008, .150, .0055, 'amethyst')
        roses(b, -.10, -.14, .745, 3, .17)
    P.stool(b, -3.42, 1.0, .47, .20, 'velvetl', 'silver', foot=False, n=16)
    R.col(X0, .36, 0, X0 + .50, 1.64, 1.9); R.colcyl(-3.42, 1.0, .19, 0, .47, 8)


def ring_at2(b, x, y, z, c):
    with b.at(x, y, z): ring_cone(b, .055, 'snow', c)


def side_tables(b, R, rng):
    # 右侧小圆桌：发夹、发饰
    x, y = 2.45, 3.35
    with b.at(x, y, 0), b.tag('发饰桌'):
        P.rtable(b, 0, 0, .44, .78, 'white', 'silver', n=26); b.lathe([(.436, .745), (.452, .757), (.436, .769)], 'silver', 26)
        b.cyl(0, 0, .78, .80, .15, 'velvetl', n=20, bev=.004); b.cyl(0, 0, .80, 1.22, .010, 'silver', False, 7)
        for j, (z, r) in enumerate(((.98, .15), (1.16, .10))):
            with b.at(z=z): b.torus(r, .005, 'silver', 20, 4)
            for q in (0, 120, 240): b.tube([(0, 0, z), (r * math.cos(math.radians(q + j * 60)), r * math.sin(math.radians(q + j * 60)), z)], .004, 'silver', 4, caps=False)
            for i in range((9, 6)[j]):
                a = 360 * i / (9, 6)[j]
                with b.at(r * math.cos(math.radians(a)), r * math.sin(math.radians(a)), z - .008, rz=a + 90): b.tube([(0, 0, .008), (0, -.004, -.030)], .0016, 'silver', 3, caps=False); _cl(b, i + j)
        with b.at(z=1.25): spark(b, .055, 'silver')
        for i in range(8):
            a = i * 45 + 20
            with b.at(.33 * math.cos(math.radians(a)), .33 * math.sin(math.radians(a)), .78, rz=a + 90):
                if i % 2: 
                    b.box(-.06, -.045, 0, .06, .045, .010, ('snow', 'lilacl')[i // 2 % 2], .003, skip='b')
                    with b.at(0, -.0, .018, rx=-72): _cl(b, i, .030, False)
                else: P.tent(b, 0, 0, 0, .14, .0574, '@' + ('l_clip', 'l_box', 'l_clip', 'l_ring')[i // 2], 0)
    R.colcyl(x, y, .46, 0, 1.3, 10)
    # 会慢慢转的耳环架
    x, y = -2.35, 4.35
    with b.at(x, y, 0), b.tag('耳环转架'):
        b.lathe([(.23, 0), (.23, .02), (.06, .05), (.022, .08), (.022, .62)], 'silver', 18)
    with b.obj('A_spinner', (x, y, 0)), b.at(x, y, 0), b.tag('耳环转架'):
        b.cyl(0, 0, .62, .65, .20, 'silver', n=18, bev=.006, bottom=True); b.cyl(0, 0, 1.52, 1.545, .19, 'silver', n=18, bev=.005, bottom=True); b.cyl(0, 0, .65, 1.52, .012, 'silver', False, 6)
        for f in range(4):
            with b.at(rz=f * 90):
                b.box(-.125, -.140, .67, .125, -.128, 1.50, 'lilacl', .004)
                for r in range(5):
                    for i in range(2): X, Z = -.108 + i * .116, .695 + r * .160; b.box(X, -.1455, Z, X + .100, -.1420, Z + .138, 'snow', skip='n', south=f'@ec{(f * 5 + r * 2 + i) % 14}')
        with b.at(z=1.66): spark(b, .10, '!warmglow')
        b.cyl(0, 0, 1.545, 1.57, .006, 'silver', False, 5)
    R.colcyl(x, y, .24, 0, 1.6, 8)
    # 东北角：高脚玻璃罩和长凳；西北角：衣帽镜旁的软凳
    with b.tag('角落'):
        for x, y, h, k in ((3.95, 6.45, .92, 0), (3.30, 6.55, .70, 1)):
            with b.at(x, y, 0):
                b.lathe([(.18, 0), (.18, .03), (.13, .06), (.11, h - .08), (.17, h - .03), (.17, h), (0, h)], 'white', 18, hard=60); b.lathe([(.172, h - .03), (.180, h - .018), (.172, h - .006)], 'silver', 18)
                with b.at(z=h): dome(b, .13, .36)
                with b.at(z=h + .024): (bust(b, .27, 'velvetd', 3) if k == 0 else [_c3(b, q, .030) for q in range(5)])
            R.colcyl(x, y, .19, 0, 1.4, 8)
        with b.at(-3.55, 6.42, 0):
            b.rbox(-.62, -.24, .14, .62, .24, .40, .20, 'violet', bev=0, seg=4, top=False, bottom='violet'); b.rbox(-.65, -.27, .38, .65, .27, .47, .24, 'velvetl', bev=.03, seg=4)
            for s in (-1, 1):
                for q in (-1, 1): b.tube([(s * .50, q * .14, 0), (s * .47, q * .12, .15)], .014, 'silver', 6)
            for i in range(9): b.ball(-.52 + i * .13, -.243, .385, .009, 'silver', 6, 4)
            with b.at(-.40, .06, .47, rz=8, rx=-14): P.cushion(b, .34, .30, .12, 'lilacl')
        R.col(-4.20, 6.15, 0, -2.90, 6.69, .47)
        with b.at(X0, 0, 0, rz=90):
            for i, (x, z, r) in enumerate(((5.75, 1.75, .13), (6.05, 2.10, .085), (5.98, 1.45, .06), (6.35, 1.78, .10), (6.62, 2.15, .06), (6.60, 1.50, .045))):
                with b.at(x, -.03, z, ry=i * 17): b.star(r, .05, ('silver', 'lilac', 'crystal')[i % 3], back=False)


def _cl(b, k, r=.026, hang=True):
    """发夹：星星、月亮、蝴蝶结。"""
    c = ('pink', 'lilac', 'yellowl', 'skyl', 'snow', 'amethyst')[k % 6]
    with b.at(0, -.006, -.055 if hang else 0):
        if k % 3 == 0: b.star(r, r * .5, c, back=False)
        elif k % 3 == 1: moon(b, r, r * .4, c)
        else: [P.poly_y(b, -.006, .012, [(0, 0), (s * r * 1.2, r * .7), (s * r * 1.2, -r * .7)][::-s], c, c, c) for s in (-1, 1)]; b.ball(0, -.004, 0, r * .28, c, 6, 4)


def ceiling(b, R):
    with b.obj('Ceiling'), b.tag('天花板'):
        b.plane((0, 0, H), (1, 0, 0), (0, -1, 0), b.steps(X0, X1, 1.1), [-v for v in b.steps(.12, D, 1.1)], '#ceil')
        for x0, y0, x1, y1 in ((X0, .12, X1, .30), (X0, D - .18, X1, D), (X0, .30, X0 + .18, D - .18), (X1 - .18, .30, X1, D - .18)): b.box(x0, y0, H - .09, x1, y1, H - .002, 'white', .010, skip='t')
        for x0, y0, x1, y1 in ((X0 + .18, .30, X1 - .18, .325), (X0 + .18, D - .205, X1 - .18, D - .18)): b.box(x0, y0, H - .05, x1, y1, H - .03, '!lilacglow')
        for x, y in ((-3.3, 1.2), (3.3, 1.2), (-3.3, 3.6), (3.3, 3.6), (-3.2, 5.8), (3.2, 5.8)):
            with b.at(x, y, H - .002, rx=180): b.lathe([(.085, 0), (.080, .014), (.060, .014)], 'silver', 14); b.face([(p[0], p[1], .0138) for p in b.ngon(0, 0, .060, 14)], '!bulb')
    with b.tag('星星吊灯'):
        r = random.Random(5)
        S = [(0, 0, 2.52, .20)] + [((.30 + .36 * (i % 3)) * math.cos(i * 2.4), (.30 + .36 * (i % 3)) * math.sin(i * 2.4), 2.34 + .085 * ((i * 5) % 8), (.115, .075, .095, .06)[i % 4]) for i in range(15)]
        for i, (x, y, z, q) in enumerate(S):
            with b.at(TB[0] + x, TB[1] + y, z, rz=i * 33): spark(b, q, ('!warmglow', '!bulb', 'silver', '!warmglow', 'crystal')[i % 5] if i else '!warmglow', .20)
            b.tube([(TB[0] + x, TB[1] + y, z + q * 1.22), (TB[0] + x, TB[1] + y, H)], .0022, 'silver', 3, caps=False)
        with b.at(*TB, H - .03): b.cyl(0, 0, 0, .028, .42, 'silver', n=24, bottom=True)
        for i, (x, z) in enumerate(((-1.30, 2.24), (-.52, 2.12), (.52, 2.12), (1.30, 2.24))):                # 柜台上方一排小星灯
            y = CC[1] - math.sqrt((RI + .3) ** 2 - x * x)
            with b.at(x, y, z, rz=20 * i): spark(b, .085, '!warmglow')
            b.tube([(x, y, z + .10), (x, y, H)], .0025, 'silver', 3, caps=False)


def build(R):
    b = R.b
    rng = random.Random(31)
    P.shell(R, X0, X1, D, H, (1.8, 2.85), [(-3.95, -1.5, .46, 2.80), (1.5, 3.95, .46, 2.80)], '#wall', skirt='white', skirt_h=.12, cornice=None, step=.42, sky_h=5.2, sill='white', out='offwhite')
    front(b, R); center_table(b, R, rng); counter(b, R); back_wall(b, R); neck_wall(b, R, rng); drawers(b, R, rng); plugins(b, R); vanity(b, R); side_tables(b, R, rng); ceiling(b, R)


def layout(R):
    R.spawn('main', 0, 1.35, 0); R.door('exit', '站前商店街', 0, 0, 180, 1.8)
    R.mover('A_door_l', 'turn', (0, 1, 0), 92, .9, 'near'); R.mover('A_door_r', 'turn', (0, 1, 0), -92, .9, 'near'); R.mover('A_spinner', 'turn', (0, 1, 0), 360, 14, 'loop')
    S = R.spot
    S('counter', 'shop', '柜台', .75, 4.32, 0); S('amethyst', 'look', '紫水晶银链', -.15, 4.36, 0); S('necklace', 'look', '项链墙', -3.45, 3.3, 270); S('drawers', 'item', '星星抽屉', 3.55, 4.15, 90); S('table', 'look', '丝绒展台', .0, 1.72, 0)
    S('mirror', 'sit', '试戴镜台', -3.42, 1.0, 270, .47); S('plugins', 'look', '插件专柜', 3.45, .98, 90); S('earrings', 'look', '耳环转架', -1.80, 4.10, 296); S('clips', 'look', '发饰桌', 1.68, 3.38, 90); S('bench', 'sit', '软凳', -3.55, 6.36, 180, .47); S('photo', 'photo', '星星吊灯下', -1.45, 2.2, 63)
    T = R.stand
    T(.75, 5.95, 180, 'stand', 'staff'); T(-.70, 5.95, 180, 'work', 'staff'); T(-.75, 4.32, 0, 'queue', 'adult'); T(-3.4, 2.5, 270, 'stand', 'student'); T(-3.4, 4.6, 270, 'stand', 'student'); T(3.5, 2.6, 90, 'stand', 'child'); T(1.2, 1.55, 320, 'chat', 'student'); T(.45, 1.45, 350, 'chat', 'student'); T(3.35, 1.75, 125, 'phone', 'any'); T(3.35, 5.75, 0, 'stand', 'adult')
    N = [(0, 0), (0, 1.35), (-1.55, 1.75), (-2.65, 1.75), (-3.0, 3.1), (-3.1, 5.0), (-2.95, 5.65), (-1.45, 3.2), (-1.35, 4.15), (0, 4.3), (1.35, 4.2), (2.6, 4.6), (3.25, 5.55), (3.4, 4.2), (3.4, 2.6), (2.75, 1.7), (1.45, 1.8), (1.45, 2.9)]
    R.walk(N, [(0, 1, 1.8), (1, 2, 1.2), (2, 3, 1.0), (3, 4, 1.0), (4, 5, .9), (5, 6, .9), (2, 7, 1.0), (7, 8, .9), (8, 9, 1.0), (9, 10, 1.0), (10, 11, .9), (11, 12, .9), (11, 13, .9), (13, 14, 1.0), (14, 15, 1.0), (15, 16, 1.1), (16, 1, 1.2), (16, 17, .8), (17, 10, .8), (4, 7, .9)])
    R.lamp(TB[0], TB[1], 2.45, '#FFEFD6', 4.2); R.lamp(0, 5.0, 2.4, '#F3E6FF', 3.6)
    for x, y in ((-3.3, 1.2), (3.3, 1.2), (-3.3, 3.6), (3.3, 3.6), (-3.2, 5.8), (3.2, 5.8)): R.lamp(x, y, 3.0, '#E9DCFF', 3.4)
    R.lamp(0, 6.7, 1.7, '#FFE9C8', 2.2); R.lamp(4.2, .98, 1.8, '#D9C8FF', 1.8)
    R.sound(0, 3.5, 2.2, 8)
    for n, *a in (('丝绒展台', -1.7, 1.3, 1.7, 4.2), ('项链墙', X0, 1.9, -2.7, 5.2), ('星星抽屉', 2.9, 1.8, X1, 5.1), ('柜台', -2.0, 3.9, 2.0, 5.5), ('试戴镜台', X0, .3, -2.8, 1.7), ('插件专柜', 2.9, .3, X1, 1.7)): R.area(n, *a)
    V = R.view
    V('进门', (.25, .5, 1.6), (-.05, 6, 1.42), 76); V('柜台', (.65, 3.95, 1.6), (-.15, 6.4, 1.42), 70); V('紫水晶银链', (.28, 4.35, 1.55), (-.02, 5.3, 1.24), 42); V('项链墙', (-1.75, 1.75, 1.6), (-4.5, 4.0, 1.42), 72); V('抽屉墙', (1.75, 5.0, 1.6), (4.5, 3.0, 1.25), 72)
    V('丝绒展台', (-1.0, 1.35, 1.6), (.15, 3.2, 1.05), 62); V('试戴镜台', (-2.25, 2.35, 1.6), (-4.3, .75, 1.15), 64); V('插件专柜', (2.5, 1.35, 1.6), (4.5, .9, 1.35), 60); V('回看门口', (-.35, 5.0, 1.6), (.3, 0, 1.55), 80); V('抬头', (-1.7, .9, 1.6), (.6, 3.9, 2.75), 78); V('跟随镜头', (.1, .3, 2.3), (0, 5.2, 1.15), 70)
    V('俯视', (0, 3.1, 20), (0, 0, 0), 13.4, 'top', ('Ceiling',))


def make():
    R = Room('accessory', '星屑饰品', 505)
    art(R)
    return R
