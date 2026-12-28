"""锅碗瓢盆生活馆：橙黄和暖木，满墙的锅、摞到快倒的碗盘，中央供着两把饭勺。x -5.5..5.5，y 0..9，净高 3.5。"""
import math
import random

from kit import parts as P
from kit.paint import Cv, dk, icon, lt, mix, pack, save_png, tile_squares, tile_wood
from kit.room import TEX, Room

X0, X1, D, H = -5.5, 5.5, 9.0, 3.5
OR, YE, CR, BR, RD, TL = '#F08A2C', '#FFC545', '#FFF3DC', '#7A4424', '#D8432F', '#2F8F8C'
DC, DR = (0, 4.3), 1.02                 # 中央展台的圆心和半径

# ================================================================ 商品资料
BOXES = [
    dict(k='x_kettle', n='咕嘟水壶', en='KETTLE', sub='开了会叫你', bg='#F08A2C', ac='#FFF3DC', ic='mug', t='circle', nc='#B4541A', f='smile'),
    dict(k='x_pan', n='不粘平底锅', en='NON-STICK', sub='粘了来找我', bg='#D8432F', ac='#FFFFFF', ic='pot', t='split', f='smile'),
    dict(k='x_stew', n='慢炖锅', en='SLOW', sub='不急，慢慢来', bg='#2F8F8C', ac='#FFF3DC', ic='pot', t='circle', nc='#1D6664'),
    dict(k='x_rice', n='柴火饭煲', en='RICE!', sub='锅巴自由', bg='#FFC545', ac='#FFFFFF', fg='#7A4424', ic='bowl', t='burst', f='smile', nc='#7A4424'),
    dict(k='x_noodle', n='夜宵小奶锅', en='MIDNIGHT', sub='一个人刚刚好', bg='#3A3F6B', ac='#FFD98A', ic='noodle', t='circle', nc='#3A3F6B'),
    dict(k='x_spoon', n='家庭装筷勺', en='SPOONS', sub='十双 总会少一只', bg='#FFFFFF', ac='#F08A2C', fg='#FFFFFF', ic='spoon', t='band', f='smile'),
]
SIDE = {'x_kettle': 'orange', 'x_pan': 'redwood', 'x_stew': 'teal', 'x_rice': 'yellow', 'x_noodle': 'navy', 'x_spoon': 'offwhite'}


def _plate(v, k):
    w = v.w
    c = w / 2
    base, rim = [('#FFFFFF', '#3E6FB5'), ('#FFFFFF', '#F4A6BC'), ('#EAF4FB', '#2E62AE'), ('#FFFDF0', '#FFC545'), ('#FFFFFF', '#D8432F'), ('#FFE3B0', '#F0A24A'), ('#FBF7E8', '#3F7B4F'), ('#FFF3DC', '#F08A2C'), ('#FFFFFF', '#D8432F'), ('#2D3B6B', '#E8C98A'), ('#FFD27A', '#F08A2C'), ('#F4F8EA', '#D8432F')][k]
    v.fill(rim); v.circ(c, c, c, rim); v.circ(c, c, c * .95, base)
    if k == 0:
        for r in (.88, .70): v.circ(c, c, c * r, None, line=rim, lw=3)
        icon(v, 'fish', c, c, c * .46, rim)
    elif k == 1:
        for i in range(8): a = math.tau * i / 8; icon(v, 'sakura', c + c * .76 * math.cos(a), c + c * .76 * math.sin(a), c * .17, '#F08FAE', base)
    elif k == 2:
        for j in range(6):
            for i in range(-1, 6):
                x, y = w * (i + (j % 2) * .5) / 5 + 6, w * (j + 1) / 6
                for q, cc in ((.115, '#2E62AE'), (.085, '#EAF4FB'), (.055, '#6FA3DC'), (.026, '#EAF4FB')): v.pie(x, y, w * q, 180, 360, cc)
        v.circ(c, c, c * .985, None, line=rim, lw=7)
    elif k == 3:
        for i in range(6): a = math.tau * i / 6; icon(v, 'lemon', c + c * .70 * math.cos(a), c + c * .70 * math.sin(a), c * .20)
    elif k == 4:
        for i in range(0, 11): v.rect(w * i / 11, 0, w * (i + .5) / 11, w, '#E9796A', a=.55); v.rect(0, w * i / 11, w, w * (i + .5) / 11, '#E9796A', a=.55)
        v.circ(c, c, c * .62, '#FFFFFF'); v.circ(c, c, c * .62, None, line=rim, lw=3); v.circ(c, c, c * .97, None, line=rim, lw=6)
    elif k == 5:
        icon(v, 'cat', c, c, c * .62, '#FFFDF6', base)
    elif k == 6:
        for i in range(16):
            a = math.tau * i / 16; x, y = c + c * .76 * math.cos(a), c + c * .76 * math.sin(a); v.rell(x, y, c * .16, c * .06, math.degrees(a) + 60 + (i % 2) * 60, ('#3F7B4F', '#7DAA58')[i % 2])
        v.circ(c, c, c * .56, None, line=rim, lw=2)
    elif k == 7:
        for r, n in ((.80, 14), (.52, 9), (.24, 4)):
            for i in range(n): a = math.tau * (i + r) / n; v.circ(c + c * r * math.cos(a), c + c * r * math.sin(a), c * .075, rim)
    elif k == 8:
        v.circ(c, c, c * .86, None, line=rim, lw=4); v.text(c, c, '饭', 'kai', w * .42, rim)
    elif k == 9:
        for i in range(26): a, r = i * 2.4, .14 + .78 * ((i * 7) % 26) / 26; v.star(c + c * r * math.cos(a), c + c * r * math.sin(a), c * (.03 + .03 * (i % 3)), '#FFE7A6', 4, .35)
        v.circ(c, c, c * .95, None, line=rim, lw=5)
    elif k == 10:
        for i, r in enumerate((.84, .68, .52, .36, .20)): v.circ(c, c, c * r, ('#F6A545', '#FFD27A')[i % 2])
    else:
        icon(v, 'tomato', c, c, c * .40); v.circ(c, c, c * .74, None, line='#7DAA58', lw=4)
    v.circ(c, c, c * .66, None, line=mix(base, '#6B4A5A', .22), lw=2.2)


def _bowl(v, k):
    w, h = v.w, v.h
    b, a = [('#FFFFFF', '#3E6FB5'), ('#F6B64A', '#FFF3DC'), ('#FFFFFF', '#D8432F'), ('#2F8F8C', '#E9F4E4'), ('#FBE3EB', '#E9799B'), ('#8A4B32', '#F3D9A8'), ('#F3F7E4', '#6B9A4A'), ('#33457E', '#FFFFFF'), ('#FFFDF4', '#F08A2C'), ('#E9643F', '#FFE9C8')][k]
    v.fill(b)
    if k in (0, 2): v.rect(0, h * .06, w, h * .12, a); v.rect(0, h * .16, w, h * .18, a); [v.arc(w * (i + .5) / 8, h * .75, h * .22, 180, 360, a, 3) for i in range(8)]
    elif k in (1, 8): [v.circ(w * (i + .5) / 9, h * (.34 + .28 * (i % 2)), h * .10, a) for i in range(9)]
    elif k in (3, 9): [v.rect(w * i / 12, 0, w * (i + .45) / 12, h, a) for i in range(12)]
    elif k == 4: [icon(v, 'sakura', w * (i + .5) / 6, h * (.38 + .16 * (i % 2)), h * .20, a, b) for i in range(6)]
    elif k == 5: v.rect(0, 0, w, h * .34, a); v.line([(w * i / 40, h * (.38 + .05 * math.sin(i * 1.3))) for i in range(41)], a, 5)
    elif k == 6: [v.rell(w * (i + .5) / 10, h * .45, h * .19, h * .07, 60 if i % 2 else 120, a) for i in range(10)]
    else: [v.star(w * (i + .5) / 9, h * (.32 + .3 * (i % 2)), h * .09, a, 4, .4) for i in range(9)]


def _mug(v, k):
    w, h = v.w, v.h
    b, c, t, ic = [('#FFC545', '#7A4424', '早', None), ('#FFFFFF', '#D8432F', '饱', None), ('#2F8F8C', '#FFFFFF', None, 'cat'), ('#FBE3EB', '#C4476B', None, 'strawberry'), ('#E9643F', '#FFF3DC', '热', None), ('#EAF4FB', '#2E62AE', None, 'whale')][k]
    v.fill(b); v.rect(0, h * .90, w, h, mix(b, c, .5))
    if t: v.circ(w / 2, h * .47, h * .30, mix(b, '#FFFFFF', .7)); v.text(w / 2, h * .47, t, 'kai', h * .46, c)
    else: icon(v, ic, w / 2, h * .47, h * .32, None if ic != 'cat' else '#FFF3DC', b)


def _towel(v, k):
    w, h = v.w, v.h
    b, a = [('#FFFFFF', '#F08A2C'), ('#FFF3DC', '#2F8F8C'), ('#FFFDF0', '#FFC545'), ('#FFFFFF', '#D8432F'), ('#EAF4FB', '#3E6FB5'), ('#FFE3B0', '#C96A3A')][k]
    v.fill(b)
    if k in (0, 3): [v.rect(w * i / 7, 0, w * (i + .5) / 7, h, a, a=.5) for i in range(7)]; [v.rect(0, h * i / 11, w, h * (i + .5) / 11, a, a=.5) for i in range(11)]
    elif k == 1: [v.rect(0, h * (.62 + i * .06), w, h * (.65 + i * .06), a) for i in range(5)]
    elif k == 2: [icon(v, 'lemon', w * (.25 + .5 * (i % 2)), h * (.14 + .15 * i), w * .15) for i in range(6)]
    elif k == 4: [icon(v, 'fish', w * (.3 + .4 * (i % 2)), h * (.16 + .17 * i), w * .18, a) for i in range(5)]
    else: v.vtext(w / 2, h * .16, '好好吃饭', 'kai', w * .34, a, h * .88)


def _sack(v, k):
    w, h = v.w, v.h
    b, a, n, en, kg = [('#FFF6E2', '#D8432F', '镜原新米', 'NEW RICE', '5 kg'), ('#E3F1F8', '#2E62AE', '云海香米', 'SEA OF CLOUDS', '10 kg'), ('#F0DDB8', '#7A4424', '糙米', 'BROWN RICE', '2 kg')][k]
    v.fill(b); v.rect(0, 0, w, h * .10, a); v.rect(0, h * .92, w, h, a); v.circ(w / 2, h * .40, w * .34, a); v.circ(w / 2, h * .40, w * .31, b); icon(v, 'bowl', w / 2, h * .40, w * .22, a if k != 0 else '#F08A2C')
    v.text(w / 2, h * .70, n, 'serifb', w * .20, a, maxw=w * .9); v.text(w / 2, h * .79, en, 'black', w * .07, dk(b, .5)); v.text(w / 2, h * .86, kg, 'black', w * .11, dk(b, .55))
    for i in range(7): x = w * (.12 + .127 * i); v.rell(x, h * (.16 + .02 * (i % 2)), w * .035, w * .014, 60, mix(b, a, .4))


def _lid(v, k):
    w, h = v.w, v.h
    b, a, ic = [('#FFC545', '#FFF3DC', 'bowl'), ('#2F8F8C', '#E9F4E4', 'fish'), ('#F4A6BC', '#FFFFFF', 'sakura'), ('#FFFDF4', '#F08A2C', 'cat'), ('#D8432F', '#FFE9C8', 'tomato'), ('#3A3F6B', '#FFD98A', 'moon')][k]
    v.fill(b); v.rect(w * .05, h * .07, w * .95, h * .93, None, 10, line=a, lw=3); icon(v, ic, w * .5, h * .46, h * .28, a if ic in ('bowl', 'fish', 'moon', 'sakura') else None, b); v.text(w / 2, h * .84, ('好好吃饭', '鱼你同在', '春游', '今天也辛苦了', '番茄炒蛋', '夜班加餐')[k], 'kai', h * .13, a if k != 3 else BR)


def _cookpanel(v, k):
    w, h = v.w, v.h
    c = ('#3A3F55', '#7A2F28', '#2B4B55')[k]
    v.fill(c); v.rect(w * .22, h * .10, w * .78, h * .56, '#CFEFE0', 6); v.text(w * .5, h * .33, ('38:00', '保温 6h', '精煮')[k], 'black', h * .30, '#1F4A44'); [v.circ(w * x, h * .78, h * .10, cc) for x, cc in ((.2, '#F08A2C'), (.4, '#E8EAF2'), (.6, '#E8EAF2'), (.8, '#7FD39A'))]


def _tagstrip(v):
    w, h = v.w, v.h
    v.fill('#FFF3DC')
    r = random.Random(4)
    for i in range(8):
        x = w * i / 8 + 4; c = (OR, RD, TL, YE)[r.randrange(4)]; v.rect(x, 2, x + w / 8 - 10, h - 2, '#FFFFFF'); v.rect(x, 2, x + 8, h - 2, c); v.text(x + 13, h / 2, r.choice(('碗', '盘', '杯', '碟', '勺', '壶')), 'sans', h * .5, BR, 'lm'); v.text(x + w / 8 - 14, h / 2, r.choice(('900', '1,200', '1,800', '2,400', '600', '3,200')), 'black', h * .58, RD, 'rm')


def _brand(v):
    w, h = v.w, v.h
    v.fill('#A8642F')
    for i in range(5): v.rect(0, h * i / 5, w, h * i / 5 + 2, '#8E5226')
    v.rect(10, 10, w - 10, h - 10, None, 18, line='#FFD98A', lw=5)
    x = h * .30
    for i, ch in enumerate('锅碗瓢盆'):
        c = (OR, RD, TL, YE)[i]
        v.circ(x + h * .36, h / 2, h * .365, '#FFF6E2'); v.circ(x + h * .36, h / 2, h * .325, c); v.text(x + h * .36, h * .49, ch, 'black', h * .44, '#FFFDF4' if i != 3 else BR); x += h * .78
    v.text(x + h * .12, h * .49, '生活馆', 'serifb', h * .56, '#FFF1CF', 'lm'); x += h * .12 + v.tw('生活馆', 'serifb', h * .56) + h * .24
    v.text(x, h * .36, '好好吃饭，认真生活', 'kai', h * .19, '#FFE3A6', 'lm', maxw=w - x - h * .22); v.text(x, h * .65, 'POTS · BOWLS · LADLES', 'black', h * .12, '#FFD98A', 'lm', maxw=w - x - h * .22)


def _sec(v, t, s, c):
    w, h = v.w, v.h
    v.fill(c); v.rect(5, 5, w - 5, h - 5, None, 10, line='#FFF3DC', lw=3); v.text(h * .28, h * .5, t, 'black', h * .60, '#FFFDF4', 'lm'); x = h * .28 + v.tw(t, 'black', h * .60) + h * .20; v.text(x, h * .53, s, 'kai', h * .34, '#FFF3DC', 'lm', maxw=w - x - h * .18)


def _noren(v, i):
    w, h = v.w, v.h
    v.fill(OR); v.rect(0, 0, w, h * .10, dk(OR, .12)); v.circ(w / 2, h * .56, w * .36, '#FFF6E2'); v.text(w / 2, h * .55, '锅碗瓢盆'[i], 'serifb', w * .50, dk(OR, .28))


def _pop(v, a, b_, c):
    w, h = v.w, v.h
    v.fill('#FFF8E4'); v.rect(0, 0, w, h * .13, c); v.rect(0, h * .90, w, h, c); v.text(w / 2, h * .38, a, 'black', h * .27, c if c != YE else OR, maxw=w * .88); v.text(w / 2, h * .69, b_, 'kai', h * .17, BR, maxw=w * .88)


def _poster(v, k):
    w, h = v.w, v.h
    if k == 'water':
        v.fill('#FFF3DC'); v.text(w / 2, h * .09, '煮饭的水放多少', 'black', h * .075, BR, maxw=w * .9); v.rect(w * .16, h * .30, w * .84, h * .74, '#C9CCD8', 14); v.rect(w * .20, h * .32, w * .80, h * .71, '#BFE6F5', 10); v.poly([(w * .20, h * .56), (w * .5, h * .53), (w * .80, h * .56), (w * .80, h * .69), (w * .20, h * .69)], '#FFFDF4')
        v.rect(w * .47, h * .18, w * .55, h * .54, '#F9D2B0', 9); v.line([(w * .47, h * .42), (w * .55, h * .42)], '#D99A72', 3); v.text(w * .70, h * .40, '到这里', 'kai', h * .055, RD); v.line([(w * .56, h * .42), (w * .62, h * .41)], RD, 3); v.text(w / 2, h * .83, '手指第一节，差不多就行', 'kai', h * .055, BR, maxw=w * .9); v.text(w / 2, h * .92, '不用太精确', 'kai', h * .05, OR)
    elif k == 'eat':
        v.grad(0, 0, w, h, [(0, YE), (1, '#FFE3B0')]); icon(v, 'bowl', w / 2, h * .56, w * .33, RD); v.text(w / 2, h * .15, '好好吃饭', 'serifb', h * .13, '#A8431F', maxw=w * .9); v.text(w / 2, h * .88, '其他的，吃完再说', 'kai', h * .065, BR, maxw=w * .9)
    else:
        v.fill(TL); icon(v, 'pot', w / 2, h * .50, w * .30, YE); v.text(w / 2, h * .13, '旧锅换新', 'black', h * .12, '#FFFFFF', maxw=w * .9); v.text(w / 2, h * .80, '糊底的也收', 'kai', h * .08, '#FFE9C8'); v.text(w / 2, h * .90, '每口抵 800 token', 'sans', h * .05, '#FFFFFF')


def _sunback(v):
    w = v.w
    c = w / 2
    v.fill('#F08A2C')
    for i in range(16): a = math.tau * i / 16; v.poly([(c, c), (c + w * math.cos(a), c + w * math.sin(a)), (c + w * math.cos(a + math.tau / 32), c + w * math.sin(a + math.tau / 32))], '#FFC24F')
    v.circ(c, c, c * .985, None, line='#FFF3DC', lw=6); v.circ(c, c, c * .70, '#FFF3DC'); v.circ(c, c, c * .645, None, line='#D8432F', lw=4)
    icon(v, 'bowl', c, c * .92, c * .40, '#D8432F', '#FFF3DC'); v.text(c, c * 1.40, '好好吃饭', 'black', c * .185, '#7A4424')


def art(R):
    R.mat('paint', shade='#E5D6DE', tex='shop_pal.png'); R.mat('wood', shade='#D0B0BE', tex='homeware_wood.png', tile=(1.7, .85), edge='oakl')
    R.mat('wall', color='#FFFFFF', shade='#E6D8E2', tex='homeware_wall.png', tile=(1.8, H)); R.mat('floor', 'ground', shade='#DABFC6', tex='homeware_floor.png', tile=1.2)
    R.mat('goods', shade='#DECAD4', tex='homeware_goods.png'); R.mat('sign', 'sign', shade='#E0C8D0', tex='homeware_sign.png', night=1.); R.mat('lamp', 'lamp', shade='#FFFFFF', tex='shop_pal.png', night=1.8)
    R.mat('glass', 'glass', color='#FFF6DE', shade='#EEDDE0', alpha=.15); R.mat('sky', color='#FFFBF0', shade='#FFF8EE', tex='shop_sky.png'); R.mat('pave', 'ground', shade='#D0BFD2', tex='shop_pave.png', tile=1.2)
    g = R.atlas('goods', 2048)
    for i in range(12): g.add(f'pl{i}', 190, 190, _plate, i)
    for i in range(10): g.add(f'bw{i}', 330, 84, _bowl, i)
    for i in range(6): g.add(f'mg{i}', 210, 112, _mug, i); g.add(f'tw{i}', 130, 210, _towel, i); g.add(f'li{i}', 180, 126, _lid, i)
    for i in range(3): g.add(f'sk{i}', 250, 350, _sack, i); g.add(f'rc{i}', 160, 100, _cookpanel, i)
    for s in BOXES: g.add(s['k'], 180, 180, pack, s)
    g.add('weave', 256, 128, lambda v: (v.fill('#C98F4E'), [v.rect(x * 16 + (y % 2) * 8, y * 16 + 2, x * 16 + (y % 2) * 8 + 12, y * 16 + 14, ('#E9BE7C', '#DDAA64')[(x + y) % 2], 3) for x in range(-1, 17) for y in range(8)]))
    for i, t in enumerate(('冬天的被子', '以后会用到', '电线（别扔）', '不知道放哪', '旧信和票根', '夏天的裙子')): g.add(f'sl{i}', 170, 62, lambda v, t=t: (v.fill('#FFFDF4'), v.rect(4, 4, 166, 58, None, 4, line='#C98F4E', lw=2), v.text(85, 32, t, 'kai', 27, BR, maxw=150)))
    for k, a, b_, c in (('p_pan', '不粘锅', '粘了来找我', RD), ('p_iron', '铸铁锅', '越用越顺手', TL), ('p_bowl', '碗 900 起', '摔了不心疼', OR), ('p_box', '收纳箱', '塞得下就算整齐', TL), ('p_cook', '电饭煲', '锅巴自由，新到', RD), ('p_rice', '新米 5 kg', '6,000 token', OR), ('p_lunch', '超大饭盒', '3,500 token 装两顿', TL), ('p_knife', '刀具请叫店员', '切菜用，不外借', RD), ('p_tower', '请勿触碰', '（真的会倒）', RD), ('p_towel', '抹布界的天花板', '三条装 800', OR)):
        g.add(k, 220, 140, _pop, a, b_, c)
    for i, (n, p, s) in enumerate((('不锈钢饭勺', '25,000', '标准装备'), ('大号饭勺', '60,000', '一勺顶三勺'), ('保温饭勺', '150,000', '一直是热的'))): g.add(f'sp{i}', 230, 90, lambda v, n=n, p=p, s=s: (v.fill('#FFFDF4'), v.rect(0, 0, 8, 90, OR), v.text(20, 25, n, 'black', 28, BR, 'lm'), v.text(20, 64, s, 'kai', 21, '#A8794A', 'lm'), v.text(222, 64, p, 'black', 25, RD, 'rm')))
    g.add('relic', 620, 190, lambda v: (v.fill('#5B2F22'), v.rect(8, 8, 612, 182, None, 8, line='#FFD98A', lw=4), v.text(310, 50, '镇 店 之 宝', 'serifb', 56, '#FFD98A'), v.text(310, 106, '木的那把，店长用了三十年', 'kai', 32, '#FFF3DC'), v.text(310, 150, '钢的那把，至今没人拿得动', 'kai', 32, '#FFF3DC')))
    g.add('tags', 1000, 34, _tagstrip); g.add('mat', 420, 230, lambda v: (v.fill('#C96A2A'), v.rect(12, 12, 408, 218, None, 8, line='#FFE3B0', lw=5), v.text(210, 100, '吃了吗', 'serifb', 84, '#FFF3DC'), v.text(210, 182, '没吃就进来看看碗', 'kai', 30, '#FFE3B0')))
    for k in ('water', 'eat', 'swap'): g.add('po_' + k, 250, 350, _poster, k)
    g.add('sunback', 300, 300, _sunback); g.add('halo', 330, 330, _halo); g.add('ld_s', 160, 592, _ladle, False); g.add('ld_w', 116, 430, _ladle, True); g.add('logo', 108, 90, lambda v: (v.fill(OR), icon(v, 'bowl', 54, 46, 33, CR)))
    s = R.atlas('sign', 2048, 1024)
    s.add('brand', 1980, 220, _brand)
    for i in range(4): s.add(f'nr{i}', 200, 210, _noren, i)
    for k, t, d, c in (('s_pot', '锅', '铁的、陶的、不粘的', RD), ('s_bowl', '碗', '大碗小碗，管饱', OR), ('s_dish', '盘', '好看的盘子先吃', TL), ('s_cup', '杯', '早上的第一口', '#C98A1F'), ('s_box', '收纳', '眼不见，心不乱', TL), ('s_cash', '收银', '记得拿小票', OR)): s.add(k, 460, 116, _sec, t, d, c)
    s.add('knife', 900, 110, lambda v: (v.fill('#7A2F28'), v.rect(6, 6, 894, 104, None, 8, line='#FFD98A', lw=3), icon(v, 'knife', 70, 55, 38, '#FFE9C8'), v.text(130, 55, '刀具柜', 'serifb', 62, '#FFF3DC', 'lm'), v.text(860, 57, '请叫店员开锁', 'kai', 38, '#FFD98A', 'rm')))
    s.add('spoon', 520, 96, lambda v: (v.fill('#FFF3DC'), v.rect(4, 4, 516, 92, None, 6, line=OR, lw=4), icon(v, 'spoon', 48, 48, 32, OR), v.text(90, 48, '饭勺专柜', 'black', 50, BR, 'lm'), v.text(504, 50, '打饭也打架', 'kai', 32, RD, 'rm')))
    s.add('clock', 200, 200, lambda v: (v.fill('#FFF8E4'), [v.line([(100 + 78 * math.sin(math.tau * i / 12), 100 - 78 * math.cos(math.tau * i / 12)), (100 + 90 * math.sin(math.tau * i / 12), 100 - 90 * math.cos(math.tau * i / 12))], BR, 5) for i in range(12)], v.text(100, 62, '饭点', 'kai', 30, OR), icon(v, 'bowl', 100, 136, 24, RD)))
    s.add('exit', 300, 100, lambda v: (v.fill('#2F9A5F'), v.text(150, 40, '安全出口', 'black', 42, '#FFFFFF'), v.text(150, 78, 'EXIT', 'black', 24, '#FFFFFF')))
    s.add('pos', 220, 142, lambda v: (v.fill('#FFF8E4'), v.rect(0, 0, 220, 26, OR), v.text(8, 13, '生活馆 收银', 'sans', 14, '#FFFFFF', 'lm'), [(v.rect(8 + (i % 3) * 70, 34 + (i // 3) * 34, 70 + (i % 3) * 70, 62 + (i // 3) * 34, c, 4)) for i, c in enumerate(('#FFC545', '#F4A6BC', '#9FD3C4', '#FFD98A', '#F0A24A', '#CFE0B0'))], v.text(110, 122, '合计 6,000', 'black', 20, RD)))
    s.add('pos_c', 160, 90, lambda v: (v.fill('#4A2F28'), v.text(80, 28, '合计 6,000 token', 'sans', 15, '#FFE3B0'), v.text(80, 60, '趁热吃', 'black', 24, '#FFC545')))


def textures():
    tile_wood(TEX / 'homeware_wood.png', '#D39C5E', 1024, 512, 21, 60, .75)
    tile_squares(TEX / 'homeware_floor.png', ['#FFF0D6', '#F8D3A2'], 2, 512, '#E3B07C', 3, gloss=.10, pattern=lambda i, j: (i + j) % 2)
    w, h = 512, 1024
    v = Cv(w, h, CR)
    y = lambda z: h * (1 - z / H)
    v.grad(0, 0, w, h, [(0, '#FFF7E6'), (.6, '#FFF0D2'), (1, '#FFE6BC')])
    for j in range(9):                       # 墙纸：散开的米粒
        for i in range(6):
            x, z = w * (i + .5 * (j % 2) + .25) / 6, 1.35 + j * .25
            v.rell(x, y(z), 8, 3.3, 40 if (i + j) % 2 else 130, '#FFDFA0')
    v.rect(0, y(1.16), w, y(.98), '#FFF9EA')
    for i in range(8): v.rect(w * i / 8 + 1.5, y(1.15), w * (i + 1) / 8 - 1.5, y(.99), ('#FFC96B', '#FFF3DC', '#F6A95A', '#FFF3DC')[i % 4], 2)
    v.rect(0, y(.98), w, h, '#DDA05C')
    for i in range(10): v.rect(w * i / 10, y(.95), w * i / 10 + 2.4, h, '#B97C40'); v.rect(w * i / 10 + 2.4, y(.95), w * i / 10 + 4.6, h, '#EFBD80')
    v.rect(0, y(.985), w, y(.945), '#B97C40'); v.rect(0, y(.985), w, y(.972), '#EFBD80')
    save_png(v.done(CR).convert('RGB'), TEX / 'homeware_wall.png')


# ================================================================ 器皿
def pan(b, r, out, inn, hd='ink', deep=.045, hl=.18, rim='steel'):
    """挂在墙上的平底锅：锅柄朝上，锅里朝外（-Y）。原点在挂钩处。"""
    with b.at(0, -.012, -hl - r, rx=90):
        b.lathe([(0, 0), (r * .80, 0), (r * 1.02, deep), (r * .975, deep), (r * .79, .007), (0, .007)], None, 18 if r > .13 else 14, skins=[out, out, rim, inn, inn], hard=50)
        b.box(-.014, r * .97, deep * .55, .014, r + hl * .45, deep * .55 + .016, 'steel', skip='n'); z = deep * .55 - .004
        P.poly_y(b, r + hl * .30, hl * .70 - .012, [(-.017, z), (.017, z), (.017, z + .017), (.010, z + .024), (-.010, z + .024), (-.017, z + .017)], hd, hd, hd)


def wok(b, r, out='ink', inn='slate', hl=.16):
    with b.at(0, -.012, -hl - r, rx=90):
        b.lathe([(0, 0), (r * .35, 0), (r * .78, r * .16), (r * 1.02, r * .40), (r * .975, r * .40), (r * .74, r * .17), (0, r * .04)], None, 18, skins=[out, out, out, 'steel', inn, inn])
        b.box(-.016, r * .95, r * .30, .016, r + hl - .01, r * .30 + .022, 'oak', .006)
        b.tube([(-.04, -r * .98, r * .36), (-.036, -r * 1.14, r * .38), (.036, -r * 1.14, r * .38), (.04, -r * .98, r * .36)], .008, 'steel', 5, caps=False)


def lidd(b, r, skin='glassy', knob='ink'):
    """挂着的锅盖，朝 -Y。"""
    with b.at(0, -.012, -r - .03, rx=90):
        b.lathe([(r, 0), (r, .008), (r * .70, .030), (0, .040)], None, 18, skins=['steel', skin, skin]); b.lathe([(.012, .038), (.012, .054), (.022, .058), (.022, .070), (0, .072)], knob, 8)


def pot(b, r, h, skin, lid=None, knob='brass', ears='steel', n=14):
    """带盖双耳锅，底在原点。"""
    lid = lid or skin
    b.lathe([(r * .93, 0), (r, .018), (r, h), (r * 1.025, h + .002), (r * 1.025, h + .012), (r * .86, h + .034), (r * .45, h + .052), (0, h + .056)], None, n, skins=[skin, skin, 'steel' if lid != skin else skin, lid, lid, lid, lid], hard=48)
    b.lathe([(.012, h + .05), (.011, h + .068), (.024, h + .078), (0, h + .094)], knob, 7)
    for s in (-1, 1): b.tube([(s * r * .98, -.034, h * .78), (s * (r + .034), -.028, h * .80), (s * (r + .034), .028, h * .80), (s * r * .98, .034, h * .78)], .009, ears, 4, caps=False)


def saucepan(b, r, h, skin, hd='oak', rz=0):
    with b.at(rz=rz):
        b.lathe([(r * .95, 0), (r, .012), (r, h), (r * .95, h), (r * .93, .012), (0, .012)], None, 12, skins=[skin, skin, 'steel', 'snow', 'snow']); b.tube([(0, -r * .98, h * .82), (0, -r - .16, h * .95)], .011, hd, 6, flat=.8)


def kettle(b, skin, r=.085, hd='walnut', rz=0):
    with b.at(rz=rz):
        b.lathe([(r * .92, 0), (r * 1.04, .015), (r * 1.02, r * .7), (r * .72, r * 1.28), (r * .42, r * 1.42), (r * .16, r * 1.56), (0, r * 1.58)], skin, 10, hard=70); b.ball(0, 0, r * 1.68, r * .13, hd, 6, 4)
        b.tube([(r * .86, 0, r * .55), (r * 1.35, 0, r * .95), (r * 1.55, 0, r * 1.32)], r * .20, skin, 5, r1=r * .09, caps=False); b.tube([(-r * .62, 0, r * 1.28), (-r * .74, 0, r * 2.0), (0, 0, r * 2.42), (r * .74, 0, r * 2.0), (r * .62, 0, r * 1.28)], .009, hd, 5, caps=False)


def bowl(b, k, r=.072, h=.052, n=1, inn='white', step=.021, seg=9):
    """碗，可以摞；花纹在外壁。返回总高。"""
    for i in range(n):
        with b.at(z=i * step):
            if i == 0: b.lathe([(r * .42, 0), (r * .80, h * .44), (r, h)], f'@bw{k}', seg)
            else: b.lathe([(r * .84, h * .55), (r, h)], f'@bw{k}', seg)
            if i == n - 1: b.lathe([(r, h), (r * .94, h - .002), (r * .66, h * .36), (0, h * .20)], inn, seg)
            else: b.lathe([(r, h), (r * .83, step + h * .55 - .001)], inn, seg)          # 接到上一只碗的外壁，不留缝
    return h + (n - 1) * step


def plates(b, k, r=.115, n=5, seg=10, skin='white'):
    """一摞盘子，最上面那只露出花纹。返回总高。"""
    s = .014
    p = []
    for i in range(n): p += [(r * .62, i * s), (r, i * s + .013)]
    b.lathe(p + [(r * .985, (n - 1) * s + .0185)], None, seg, skins=[('offwhite', skin)[i % 2] for i in range(2 * n)], hard=20)
    z = (n - 1) * s
    b.face([(p[0], p[1], z + .0175) for p in b.ngon(0, 0, r * .985, seg)], f'@pl{k}', uv=[(.5 + p[0] / 2, .5 + p[1] / 2) for p in b.ngon(0, 0, 1, seg)])
    return n * s + .008


def dish_up(b, k, r=.115, lean=14):
    """立在小木架上的盘子，花纹朝 -Y。"""
    with b.at(rx=-lean):
        with b.at(0, 0, r + .010, rx=90): b.lathe([(r * .62, -.014), (r, .002)], 'white', 13); b.face([(p[0], p[1], .002) for p in b.ngon(0, 0, r, 13)], f'@pl{k}', uv=[(.5 + p[0] / 2, .5 + p[1] / 2) for p in b.ngon(0, 0, 1, 13)])
    for s in (-1, 1): P.poly_x(b, s * r * .42 - .006, .012, [(-.040, 0), (.034, 0), (.034, .010), (-.040, .032)], 'walnut', 'walnut', 'walnut')


def tray(b, k, r=.15):
    """立着的木托盘。"""
    with b.at(rx=-12), b.at(0, 0, r + .004, rx=90):
        c = ('oakl', 'walnutl', 'oak')[k % 3]
        b.lathe([(r * .94, -.022), (r, .004), (r * .95, .004), (r * .92, -.012), (0, -.012)], c, 14)
        for s in (-1, 1): b.box(-.034, s * r * .80 - .008, -.0125, .034, s * r * .80 + .008, -.0105, 'walnutd', skip='b')


def linen(b, k):
    """叠好的餐布。"""
    c = (('orange', 'butter', 'teal', 'offwhite'), ('redwood', 'offwhite', 'gold', 'mint'), ('skyl', 'offwhite', 'dustyblue', 'butter'))[k % 3]
    for i in range(3):
        with b.at(0, 0, i * .043, rz=(2, -3, 1)[i]): b.box(-.125, -.10, 0, .125, .10, .0428, c[i], .010, skip='' if i else 'b')


def mug(b, k, rz=0, seg=8):
    c = ('gold', 'white', 'teal', 'pinkl', 'redwood', 'skyl')[k]
    with b.at(rz=rz): b.lathe([(.036, 0), (.040, .088), (.036, .087), (0, .03)], None, seg, skins=[f'@mg{k}', c, c], wrap='half'); b.tube([(.038, 0, .072), (.064, 0, .068), (.066, 0, .032), (.037, 0, .022)], .006, c, 3, caps=False)


def teapot(b, skin, r=.07, rz=0):
    with b.at(rz=rz):
        b.lathe([(r * .55, 0), (r, r * .55), (r * .95, r * .95), (r * .5, r * 1.32), (0, r * 1.5)], skin, 10, hard=70); b.ball(0, 0, r * 1.6, r * .15, skin, 6, 4)
        b.tube([(r * .9, 0, r * .6), (r * 1.4, 0, r * .85), (r * 1.6, 0, r * 1.3)], r * .17, skin, 5, r1=r * .10); b.tube([(-r * .8, 0, r * 1.1), (-r * 1.45, 0, r * 1.05), (-r * 1.4, 0, r * .45), (-r * .92, 0, r * .45)], .008, skin, 4, caps=False)


def glassware(b, h=.12, r=.034):
    b.lathe([(r * .82, 0), (r, h), (r * .90, h), (0, .012)], '~glass', 8)


def holder(b, skin='teal'):
    """筷筒。"""
    b.lathe([(.040, 0), (.044, .115), (.039, .115), (0, .05)], skin, 10)
    for i, c in enumerate(('redwood', 'redwood', 'oak', 'oak', 'ink', 'ink')): a = i * .9; b.tube([(.018 * math.cos(a), .018 * math.sin(a), .02), (.030 * math.cos(a), .030 * math.sin(a), .225 - .01 * (i % 3))], .0035, c, 3)


def loft(b, secs, skin, n=12, **k):
    """沿 Z 放样：secs = [(z, 半宽, 半厚, y 偏移)]，椭圆截面。"""
    b.grid([[(w * math.cos(math.tau * j / n), y + d * math.sin(math.tau * j / n), z) for j in range(n + 1)] for z, w, d, y in secs], skin, **k)


def _pw(t):
    """饭勺在高度 t（0 柄尾，1 勺尖）处的半宽，按总长算。"""
    if t >= .80: return .132 * max(0, 1 - ((t - .80) / .20) ** 2.4) ** (1 / 2.4)
    s = min(1, max(0, (t - .46) / .34)); w = .025 + .107 * s * s * (3 - 2 * s)
    return w * (min(1, .55 + t / .05 * .45) if t < .05 else 1)


def paddle(b, L, skin, th=.012, art=None, n=8, rows=17):
    """饭勺：柄在下、勺面在上。正面（-Y）是内凹的勺面，背面鼓出去，四周留一圈真实的厚度。"""
    T = [0, .012, .05, .20, .42] + [.42 + .38 * i / 7 for i in range(1, 8)] + [.85, .90, .94, .97, .989, .998] if rows > 12 else [0, .03, .42, .54, .64, .74, .82, .90, .95, .985, .998]
    F, B = [], []
    for t in T:
        w, u = max(.0015, _pw(t)) * L, min(1, max(0, (t - .50) / .48))
        c = .040 * L * math.sin(math.pi * u) ** .9                     # 勺窝的深度
        d = th * (1.05 - .55 * min(1, max(0, (t - .45) / .2)))
        y0 = -.030 * L * max(0, (t - .55) / .45) ** 2
        X = [math.sin(math.pi / 2 * (2 * j / n - 1)) for j in range(n + 1)]
        F.append([(x * w, y0 - d + c * (1 - x * x), t * L) for x in X]); B.append([(x * w, y0 + d * .8 + c * 1.06 * (1 - x * x), t * L) for x in X])
    q = lambda i, j: (.5 + F[round(i * (len(T) - 1))][round(j * n)][0] / (.27 * L), T[round(i * (len(T) - 1))])
    b.grid(F, art or skin, uv=q if art else None); b.grid(B, skin, flip=True)
    for j, s in ((0, 1), (n, -1)):
        b.grid([[B[i][j], F[i][j]][::s] for i in range(len(T))], skin)
    b.face((B[0][0], B[0][n], F[0][n], F[0][0]), skin, t=(.3,) * 4); b.face((F[-1][0], F[-1][n], B[-1][n], B[-1][0]), skin, t=(.9,) * 4)


def _ladle(v, wood):
    """饭勺正面的画：照着轮廓画高光、边线和刻字。"""
    w, h = v.w, v.h
    X = lambda t, k: (w / 2 + k * _pw(t) * w / .27, h * (1 - t))
    band = lambda k0, k1, a, c, col, al=1.: v.poly([X(a + (c - a) * i / 40, k0) for i in range(41)] + [X(c + (a - c) * i / 40, k1) for i in range(41)], col, al)
    if wood:
        v.grad(0, 0, w, h, [(0, '#F6D9A8'), (.45, '#EBC287'), (1, '#CF9A5C')])
        for k in range(-5, 6): v.line([X(i / 40, k * .19 + .05 * math.sin(i * .5 + k)) for i in range(41)], ('#D9A868', '#E2B577')[k % 2], 1.4, .8)
        band(-1.1, -.90, .02, .995, '#FFEBC6', .75); band(.90, 1.1, .02, .995, '#C58F50', .7)
        v.circ(w / 2, h * .47, w * .072, None, line='#8A5328', lw=2.4); v.text(w / 2, h * .47, '饭', 'kai', w * .11, '#8A5328')
        v.circ(w / 2, h * .955, w * .030, '#7A4424'); return
    v.grad(0, 0, w, h, [(0, '#EDF2FA'), (.30, '#D3DCEA'), (.50, '#B9C5DA'), (.62, '#DDE5F1'), (1, '#AEBBD2')])
    c = lambda a, d, k0, k1, col, al: v.poly([X(a + (d - a) * i / 40, k0) for i in range(41)] + [X(d + (a - d) * i / 40, k0 + (k1 - k0) * math.sin(math.pi * i / 40)) for i in range(41)], col, al)
    c(.56, .985, -.90, -.18, '#A3B1CB', .85); c(.60, .97, -.90, -.48, '#8493B4', .75)                      # 勺窝左侧的暗面
    c(.58, .975, .88, .42, '#FFFFFF', .95); c(.66, .90, .30, .12, '#FFFFFF', .65)                              # 右侧的亮面和一道反光
    band(-1.2, -.90, .50, 1., '#F7FAFF', 1.); band(.90, 1.2, .50, 1., '#C3CEE0', 1.); v.line([X(.50 + .5 * i / 50, -.90) for i in range(51)], '#7C8BAC', 1.6); v.line([X(.50 + .5 * i / 50, .90) for i in range(51)], '#93A2C0', 1.2)
    band(-.62, -.34, .02, .50, '#FFFFFF', .9); band(.55, 1.2, .02, .50, '#8E9CBA', .8)
    for i, ch in enumerate('好好吃饭'): v.text(w / 2 + w * .006, h * (.600 + i * .072), ch, 'kai', w * .150, '#5E6D90')
    v.circ(w / 2, h * .95, w * .034, '#55637F', line='#F7FAFF', lw=2)


def _halo(v):
    w = v.w; c = w / 2
    for i in range(24, 0, -1): v.circ(c, c, c * 1.42 * i / 24, mix('#FFFBE6', '#FFC247', (i / 24) ** 1.3))
    for i in range(24):
        a, d = math.tau * i / 24, math.tau / 24 * (.26 if i % 2 else .15)
        v.poly([(c + c * .34 * math.cos(a), c + c * .34 * math.sin(a)), (c + 1.5 * c * math.cos(a - d), c + 1.5 * c * math.sin(a - d)), (c + 1.5 * c * math.cos(a + d), c + 1.5 * c * math.sin(a + d))], '#FFFDF0', .55)
    for r, lw in ((.93, 3), (.885, 1.4)): v.circ(c, c, c * r, None, line='#E89A2B', lw=lw)
    for i in range(12): a = math.tau * (i + .5) / 12; v.circ(c + c * .905 * math.cos(a), c + c * .905 * math.sin(a), c * .016, '#D8432F')


def utensil(b, k, L=.30):
    """挂着的厨具，原点在挂孔，往下垂。"""
    c = ('steel', 'steel', 'oak', 'steel', 'redwood')[k % 5]
    b.box(-.007, -.006, -L * .62, .007, .002, 0, c if k % 5 != 3 else 'ink', .002)
    if k % 5 == 0:                     # 汤勺
        with b.at(0, -.034, -L * .74, rx=-14): b.lathe([(0, -.030), (.030, -.018), (.042, .006), (.038, .006), (.026, -.014), (0, -.024)], c, 10)
    elif k % 5 == 1:                   # 锅铲
        b.box(-.036, -.010, -L, .036, -.004, -L * .62, c, .002); [b.box(-.022 + i * .016, -.0112, -L * .93, -.014 + i * .016, -.010, -L * .70, 'dgrey', skip='newtb') for i in range(3)]
    elif k % 5 == 2: P.poly_y(b, -.010, .008, [(p[0], -L * .82 + p[1]) for p in b.ngon(0, 0, .036, 12, ry=.055)], c, c, smooth=50)
    elif k % 5 == 3:                   # 打蛋器
        for a in (0, 60, 120):
            with b.at(0, 0, -L * .62, rz=a): b.tube([(0, 0, 0), (.030, 0, -L * .16), (.026, 0, -L * .32), (0, 0, -L * .38), (-.026, 0, -L * .32), (-.030, 0, -L * .16), (0, 0, 0)], .002, 'steel', 3, caps=False)
    else: b.box(-.024, -.010, -L, .024, -.004, -L * .66, c, .006)


def knife(b, k):
    """刀具，刀尖朝下、朝 -Y 平贴，原点在刀柄顶端。"""
    L, w, tip = [(.20, .048, .7), (.17, .046, .35), (.21, .030, .12), (.11, .024, .7), (.17, .088, .04), (.18, .040, .9), (.15, .050, .02)][k % 7]
    hc = ('walnutd', 'ink', 'redwood', 'oak', 'walnut', 'ink', 'navy')[k % 7]
    b.box(-.012, -.018, -.115, .012, 0, 0, hc, skip='n'); [b.face([(q, -.0198, -.027 - i * .032 + w_) for q, w_ in ((0, -.004), (.004, 0), (0, .004), (-.004, 0))], 'steel') for i in range(3)]
    P.poly_y(b, -.012, .004, [(-.012, -.115), (-.012, -.115 - L), (-.012 + w * tip * .25, -.115 - L * .97), (-.012 + w * .82, -.115 - L * (1 - tip * .62)), (-.012 + w, -.115 - L * .30 if tip > .3 else -.115 - L * .98), (-.012 + w, -.120), (.012, -.115)], 'steel', 'steel')
    e = .30 * w                                   # 开刃的一条亮边
    b.face([(-.012 + w - e, -.0165, -.121), (-.012 + w - e * 1.2, -.0165, -.115 - L * (.70 if tip > .3 else .97)), (-.012 + w, -.0165, -.115 - L * (.30 if tip > .3 else .97)), (-.012 + w, -.0165, -.121)][::-1 if 0 else 1], 'snow', t=(.9,) * 4)


def cooker(b, skin, k, lid='offwhite', open_=False):
    """电饭煲，面板朝 -Y。"""
    b.rbox(-.135, -.155, .010, .135, .155, .150, .075, skin, bev=0, seg=3, top=False)
    if open_:
        b.prism(b.rrect(-.122, -.140, .122, .140, .066, 3), .150, .154, 'steel', 'steel', smooth=50); b.prism(b.ngon(0, 0, .100, 16, ry=.115), .154, .156, 'dgrey', 'dgrey'); b.ball(0, 0, .148, .092, 'rice', 12, 5, sy=1.12, sz=.42, a0=0)
        with b.at(0, .150, .160, rx=-78): b.rbox(-.132, -.300, 0, .132, 0, .045, .07, lid, bev=.018, seg=3, bottom='steel')
    else:
        b.rbox(-.1370, -.1570, .1485, .1370, .1570, .212, .0770, lid, bev=.030, seg=3); b.cyl(0, .07, .212, .219, .022, 'dgrey', n=10); b.tube([(-.140, .03, .13), (-.145, .03, .238), (.145, .03, .238), (.140, .03, .13)], .010, 'lgrey', 4, caps=False)
    b.box(-.070, -.166, .030, .070, -.150, .122, 'lgrey', .006, skip='n'); b.sheet(-.064, .036, .064, .116, -.1675, f'@rc{k % 3}')


def lunch(b, k, n=1, w=.19, d=.13, h=.062):
    c = ('yellow', 'teal', 'pink', 'offwhite', 'redwood', 'navy')
    for i in range(n):
        j = (k + i) % 6
        with b.at(0, 0, i * (h + .012), rz=b.rng.uniform(-3, 3)):
            b.rbox(-w / 2, -d / 2, 0, w / 2, d / 2, h * .66, .020, c[j], bev=0, seg=1, top=False); b.rbox(-w / 2 - .004, -d / 2 - .004, h * .66, w / 2 + .004, d / 2 + .004, h, .022, c[j], bev=0, seg=1, top=f'@li{j}')
            b.box(-.018, -d / 2 - .010, h * .45, .018, -d / 2 - .002, h * .92, 'white', skip='n')


def bamboo(b, r=.13, n=2):
    """竹蒸笼。"""
    for i in range(n): b.lathe([(r, i * .062), (r, i * .062 + .054), (r * .94, i * .062 + .054), (r * .94, i * .062 + .062)], None, 12, skins=['oakl' if i % 2 else 'oak', 'oakl', 'oak']); b.lathe([(r * 1.004, i * .062 + .014), (r * 1.018, i * .062 + .020), (r * 1.004, i * .062 + .026)], 'walnutl', 12)
    b.lathe([(r, n * .062), (r * .96, n * .062 + .020), (r * .5, n * .062 + .040), (0, n * .062 + .044)], 'oakl', 12); b.tube([(-.03, 0, n * .062 + .040), (0, 0, n * .062 + .064), (.03, 0, n * .062 + .040)], .006, 'walnut', 5)


def bin_(b, w, d, h, skin, lab, lid='offwhite', clear=False):
    """收纳箱，正面朝 -Y。"""
    s = .93
    lo, hi = [(-w / 2 * s, -d / 2 * s), (w / 2 * s, -d / 2 * s), (w / 2 * s, d / 2 * s), (-w / 2 * s, d / 2 * s)], [(-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2)]
    for i in range(4): j = (i + 1) % 4; b.face(((*lo[i], 0), (*lo[j], 0), (*hi[j], h * .86), (*hi[i], h * .86)), '~glass' if clear else skin, t=(.15, .15, .85, .85))
    b.box(-w / 2 - .012, -d / 2 - .012, h * .86, w / 2 + .012, d / 2 + .012, h, lid, .010, skip='b')
    for sx in (-1, 1): b.box(sx * w * .30 - .028, -d / 2 - .020, h * .70, sx * w * .30 + .028, -d / 2 - .010, h * .96, skin if clear else lid, .004, skip='n')
    if lab is not None:
        with b.at(0, -d / 2 * .965 - .003, h * .38, rx=0): b.box(-.075, -.004, -.027, .075, .003, .027, 'paper', skip='n', south=f'@sl{lab}')


def awning(b, x0, x1, z, dep, drop, n, skins=('orange', 'offwhite'), y=0.):
    """条纹雨棚：挂在 y 处往 -Y 伸，前沿一排半圆布边。"""
    w = (x1 - x0) / n
    y1, zf = y - dep, z - drop
    for i in range(n):
        a, c, s = x0 + i * w, x0 + (i + 1) * w, skins[i % len(skins)]
        b.face(((a, y1, zf), (c, y1, zf), (c, y, z), (a, y, z)), s, t=(.55, .55, .95, .95)); b.face(((a, y, z - .012), (c, y, z - .012), (c, y1, zf - .012), (a, y1, zf - .012)), s, t=(.25,) * 4)
        q = [(a, zf), (a, zf - .07)] + [((a + c) / 2 - w / 2 * math.cos(math.pi * k / 6), zf - .07 - w * .30 * math.sin(math.pi * k / 6)) for k in range(1, 6)] + [(c, zf - .07), (c, zf)]
        gg = [.0 if p[1] > zf - .01 else .35 for p in q]
        b.face([(p[0], y1 - .002, p[1]) for p in q], s, t=[.9 if p[1] > zf - .01 else .5 for p in q], g=gg); b.face([(p[0], y1, p[1]) for p in q[::-1]], s, t=(.4,) * len(q), g=gg[::-1])
    for x in (x0, x1): b.tube([(x, y, z - .02), (x, y1, zf - .008)], .012, 'white', 5)
    b.tube([(x0, y1 + .01, zf - .010), (x1, y1 + .01, zf - .010)], .011, 'white', 5)


# ================================================================ 各区
def pot_wall(b, R, rng):
    with b.at(X0, 0, 0, rz=90):
        a, c = .95, 7.35
        with b.tag('锅具墙'):
            b.box(a + .01, -.05, .86, c - .01, 0, 2.62, 'butter', .012, skip='nbwe', k=-.97)
            for i in range(4): x = a + (c - a) * i / 3; q = min(max(x - .045, a), c - .09); b.box(q, -.10, .858, q + .09, 0, 2.70, '#wood', .012, skip='nb')
            for z in (1.66, 2.44):
                b.box(a + .06, -.075, z, c - .06, -.04, z + .05, '#wood', .008, skip='n'); b.tube([(a + .1, -.105, z + .025), (c - .1, -.105, z + .025)], .008, 'brass', 6)
            sets = [('ink', 'slate', 'ink'), ('orange', 'cream', 'walnut'), ('steel', 'steel', 'ink'), ('teal', 'cream', 'oak'), ('redwood', 'slate', 'ink'), ('copper', 'copper', 'brass'), ('yellow', 'offwhite', 'walnut')]
            for j, (z, r0) in enumerate(((2.45, .176), (1.67, .168))):
                n = 13
                for i in range(n):
                    x = a + .30 + (c - a - .60) * i / (n - 1)
                    b.tube([(x, -.105, z + .038), (x, -.125, z + .026), (x, -.120, z - .012)], .004, 'brass', 4, caps=False)
                    o, inn, hd = sets[(i * 3 + j * 2) % 7]
                    r = r0 * (1, .84, .92, .74)[(i + j) % 4]
                    with b.at(x, -.07, z, ry=rng.uniform(-2.5, 2.5)):
                        q = (i + j * 4) % 9
                        if q == 4: wok(b, r * 1.05)
                        elif q == 7: lidd(b, r * .9, ('glassy', 'orange')[j], 'ink')
                        elif q == 2: utensil(b, 0, .34)
                        else: pan(b, r, o, inn, hd, .045 + .02 * (i % 2))
                    if q == 2:
                        for u, dx in ((1, -.085), (3, .085), (2, .16)):
                            with b.at(x + dx, -.07, z): utensil(b, u, .32)
            for i, k in enumerate(('p_iron', 'p_pan')): P.frame(b, a + (c - a) * (i + 1) / 3, 2.655, .30, .19, -.105, '@' + k, 'white', .012, .008)
            # 台面和下柜
            b.box(a, -.52, 0, c, 0, .08, 'walnut', skip='nb'); b.box(a, -.54, .80, c, 0, .86, '#wood', .014, skip='n'); b.box(a + .01, -.02, .08, c - .01, 0, .80, 'gold', skip='nbwe', k=-.72)
            for i in range(7): x = min(max(a + (c - a) * i / 6 - .025, a), c - .05); b.box(x, -.54, .08, x + .05, 0, .80, '#wood', .008, skip='nbt')
            b.box(a + .05, -.52, .08, c - .05, -.02, .11, '#wood', .006, skip='nbew')
        with b.tag('台面上的锅'):
            row = [('stock', .13, .20, 'steel'), ('enam', .125, .11, 'orange'), ('sauce', .085, .09, 'offwhite'), ('enam', .14, .12, 'teal'), ('steam', .13, 0, 0), ('kettle', .09, 0, 'yellow'), ('stock', .115, .16, 'steel'), ('enam', .13, .11, 'redwood'), ('sauce', .08, .09, 'teal'), ('clay', .13, .10, 'terracotta'), ('kettle', .085, 0, 'mint'), ('enam', .12, .11, 'gold'), ('stock', .14, .22, 'steel'), ('steam', .12, 0, 0), ('enam', .13, .12, 'navy'), ('sauce', .085, .09, 'pink'), ('kettle', .09, 0, 'redwood')]
            x = a + .22
            for i, (t, r, h, s) in enumerate(row):
                if x + r > c - .1: break
                with b.at(x, -.27 + .03 * (i % 2), .86, rz=rng.uniform(-14, 14)):
                    if t == 'stock': pot(b, r, h, s, 'glassy', 'ink')
                    elif t == 'enam': pot(b, r, h, s, s, 'brass', s)
                    elif t == 'clay': pot(b, r, h, 'brick', 'choco', 'choco', 'brick')
                    elif t == 'sauce': saucepan(b, r, h, s, 'oak', rng.uniform(-30, 30))
                    elif t == 'steam': bamboo(b, r, 2 + i % 2)
                    else: kettle(b, s, r, 'walnut', rng.uniform(150, 210))
                x += r + (.17 if t != 'sauce' else .15) + (row[(i + 1) % len(row)][1])
            # 下柜：盒装和大锅
            fx = [(.185, lambda b, k=s['k']: b.box(-.09, -.09, 0, .09, .09, .18, SIDE[k], skip='nb', south='@' + k)) for s in BOXES]
            for i in range(6):
                x0, x1 = a + .06 + (c - a) * i / 6, a - .06 + (c - a) * (i + 1) / 6
                if i % 3 == 1:
                    for j, (xx, r) in enumerate(((x0 + .22, .17), (x0 + .66, .19))):
                        with b.at(xx, -.27, .11): pot(b, r, .26 + .05 * j, 'steel', 'steel', 'ink')
                elif i % 3 == 2:
                    for j, xx in enumerate((x0 + .20, x0 + .52, x0 + .82)):
                        with b.at(xx, -.27, .11): b.lathe([(.11, 0), (.145, .28 + .05 * (j % 2)), (.150, .29 + .05 * (j % 2)), (.135, .28 + .05 * (j % 2)), (.10, .03), (0, .03)], ('orange', 'teal', 'yellow')[j], 12); b.tube([(-.147, 0, .27), (-.10, -.05, .16), (.10, -.05, .16), (.147, 0, .27)], .005, 'steel', 4, caps=False)
                else:
                    P.fill(b, x0, x1, -.36, .11, fx, reps=(2, 3), rot=2, start=i); P.fill(b, x0, x1, -.36, .293, fx, reps=(2, 3), rot=3, start=i + 2)
        with b.tag('雨棚'): awning(b, a - .1, c + .1, 3.02, .62, .20, 26); b.box(a - .1, -.03, 2.98, c + .1, 0, 3.08, '#wood', .008, skip='n'); b.box(a, -.075, 2.93, c, -.02, 2.965, 'walnut', .004, skip='n'); b.box(a + .03, -.068, 2.922, c - .03, -.034, 2.930, '!warmglow', skip='t')
    R.col(X0, .92, 0, X0 + .56, 7.38, 3.1)


def _scaled(b, f, s):
    with b.at(s=s): f(b)


def crockery(b, R, rng):
    """北墙碗盘架：五格，每格换一种底色。"""
    x0, x1, n = -4.86, 1.62, 5
    zs = [.72, 1.20, 1.66, 2.10]
    with b.at(0, D, 0):
        with b.tag('碗盘架'):
            b.box(x0, -.44, 0, x1, 0, .08, 'walnut', skip='nb'); b.box(x0, -.46, .08, x1, 0, .66, '#wood', .010, skip='nbt'); b.box(x0 - .02, -.48, .66, x1 + .02, 0, .72, '#wood', .012, skip='n')
            for i in range(10): x = x0 + .02 + (x1 - x0 - .02) * i / 10; b.box(x, -.474, .11, x + .626, -.46, .63, ('orange', 'cream', 'gold', 'cream')[i % 4], .008, skip='n'); b.tube([(x + .25, -.474, .56), (x + .25, -.492, .55), (x + .38, -.492, .55), (x + .38, -.474, .56)], .006, 'brass', 5, caps=False)
            xs = [x0 + (x1 - x0) * i / n for i in range(n + 1)]
            for i in range(n): b.face(((xs[i], -.012, .72), (xs[i + 1], -.012, .72), (xs[i + 1], -.012, 2.72), (xs[i], -.012, 2.72)), ('butter', 'melon', 'mintl', 'butter', 'melon')[i], t=(.5, .5, .9, .9), k=-.97)
            for i, x in enumerate(xs): q = min(max(x - .025, x0), x1 - .05); b.box(q, -.36, .72, q + .05, 0, 2.72, '#wood', .008, skip='nbt')
            for z in zs[1:]:
                b.box(x0 + .05, -.35, z - .03, x1 - .05, -.01, z, '#wood', .006, skip='nwe')
                for i in range(n): P.price_rail(b, xs[i] + .03, xs[i + 1] - .03, -.35, z - .034, '@tags', 1.3, .030, 'cream')
            b.box(x0 - .03, -.40, 2.72, x1 + .03, 0, 2.78, '#wood', .014, skip='n')
        with b.tag('碗盘'):
            big = lambda f, s: (lambda b: _scaled(b, f, s))
            bs = [(.215, big(lambda b, k=k, q=q: bowl(b, k, .072 + .008 * (q % 2), .052, 2 + q % 2, 'white'), 1.3)) for q, k in enumerate((0, 1, 2, 3))]
            bl = [(.262, big(lambda b, k=k: bowl(b, k, .094, .066, 2, 'offwhite', .026), 1.3)) for k in (4, 5, 6, 7, 8, 9)]
            pu = [(.268, lambda b, k=k: dish_up(b, k, .132)) for k in range(12)]
            ps = [(.272, lambda b, k=k, q=q: plates(b, k, .132, 3 + q % 3)) for q, k in enumerate((3, 8, 10, 1, 6, 11))]
            mg = [(.165, big(lambda b, k=k: mug(b, k, -20), 1.3)) for k in range(6)]
            tp = [(.31, big(lambda b, s=s: teapot(b, s, .068, 180 if s == 'teal' else 0), 1.32)) for s in ('offwhite', 'teal', 'brick')]
            gl = [(.105, big(lambda b, h=h: glassware(b, h), 1.3)) for h in (.12, .15, .10)]
            hd = [(.14, big(lambda b, s=s: holder(b, s), 1.25)) for s in ('teal', 'offwhite', 'orange')]
            tr = [(.31, lambda b, k=k: tray(b, k)) for k in range(3)]
            ln = [(.27, lambda b, k=k: linen(b, k)) for k in range(3)]
            plan = [[pu[0:4], bs, bl[0:3], tr[:2] + ps[4:6]], [bl[1:5], pu[2:6], tp + hd[:1], ln[:2] + ps[3:5]], [mg, tp + mg[:2], pu[5:9], gl], [ps[2:5], gl + hd, mg[2:] + mg[:2], ln[1:] + tr[2:]], [pu[9:12] + pu[:1], bl[:3], pu[4:8], bs[:3]]]
            for i in range(n):
                for j, z in enumerate(zs): P.fill(b, xs[i] + .05, xs[i + 1] - .05, -.20, z, plan[i][j], reps=(1, 1) if plan[i][j][0][0] > .25 else (1, 2) if plan[i][j][0][0] > .15 else (3, 4), gap=.016, rot=8, start=0)
        with b.tag('碗盘架'):
            for i, k in ((0, 's_bowl'), (2, 's_dish'), (4, 's_cup')):
                x = (xs[i] + xs[i + 1]) / 2
                b.box(x - .31, -.434, 2.612, x + .31, -.398, 2.770, 'white', .006); b.sheet(x - .30, 2.6155, x + .30, 2.6155 + .60 * 116 / 460, -.4365, '@' + k)
        with b.tag('店招'):
            b.box(-2.48, -.52, 2.80, 2.48, -.42, 3.37, '#wood', .02); b.sheet(-2.455, 2.813, 2.455, 2.813 + 4.91 * 220 / 1980, -.5225, '@brand')
            for x in (-2.0, 2.0): b.box(x - .03, -.45, 3.36, x + .03, -.39, H, 'walnut', skip='tb')
    R.col(x0 - .03, D - .50, 0, x1 + .03, D, 2.8)


def knives(b, R):
    with b.at(3.72, D, 0), b.tag('刀具柜'):
        L, d = 1.42, .52
        b.box(-L, -d + .02, 0, L, 0, .08, 'walnut', skip='nb'); b.box(-L, -d, .08, L, 0, .84, '#wood', .012, skip='nb')
        for i in range(4): x = -L + .04 + i * .69; b.box(x, -d - .012, .12, x + .66, -d, .80, 'brick', .01, skip='n'); b.ball(x + (.58 if i % 2 == 0 else .08), -d - .022, .5, .014, 'brass', 8, 5)
        b.box(-L, -.03, .84, L, 0, 2.18, 'butter', skip='nb', k=-.96); b.box(-L - .02, -d - .02, 2.18, L + .02, 0, 2.52, '#wood', .015, skip='n'); b.sheet(-1.27, 2.195, 1.27, 2.195 + 2.54 * 110 / 900, -d - .0225, '@knife'); b.box(-L + .08, -d + .05, 2.16, L - .08, -d + .09, 2.18, '!warmglow', skip='t')
        for x in (-L, -.02, L - .04): b.box(x, -d, .84, x + .04, -d + .04, 2.18, '#wood', .006, skip='tb')
        b.face(((-L, -d + .02, .84), (L, -d + .02, .84), (L, -d + .02, 2.18), (-L, -d + .02, 2.18)), '~glass')
        for s in (-1, 1): b.face(((s * L, -d + .04, .84), (s * L, -.03, .84), (s * L, -.03, 2.18), (s * L, -d + .04, 2.18))[::s], '~glass')
        b.box(-.035, -d - .016, 1.36, .035, -d, 1.46, 'brass', .006)
        for z, m in ((2.02, 0), (1.56, 3)):
            for sx in (-1, 1): b.box(sx * .70 - .60, -.055, z - .10, sx * .70 + .60, -.03, z - .04, 'walnut', .006, skip='n')
            for i in range(12):
                x = -1.20 + i * .218
                if abs(x) < .06: continue
                with b.at(x, -.055, z): knife(b, i * 2 + m)
        for x, s in ((-1.05, 'oak'), (-.45, 'walnut'), (.52, 'ink')):     # 刀架
            with b.at(x, -.26, .84):
                P.poly_x(b, -.055, .11, [(-.08, 0), (.08, 0), (.08, .20), (-.02, .24), (-.08, .12)], s, s, s)
                for i in range(5):
                    with b.at(-.036 + i * .018, .02 - .0 * i, .215, rx=22): b.box(-.007, -.012, -.01, .007, .012, .10, 'ink', .003, skip='b')
        for i, (x, s) in enumerate(((.95, 'oak'), (1.10, 'walnutl'), (1.24, 'birch'))):   # 砧板
            with b.at(x, -.15 - .05 * i, .84, rx=-9): b.box(-.13, 0, 0, .13, .02, .34 - .04 * i, s, .012, skip='b'); b.box(-.03, -.0015, .28 - .04 * i, .03, 0, .30 - .04 * i, 'walnutd', skip='n')
        P.tent(b, -.215, -.42, .84, .24, .153, '@p_knife')
    R.col(2.28, D - .58, 0, 5.16, D, 2.6)


def cashier(b, R, rng):
    """东侧收银台，朝西。"""
    with b.at(3.32, 4.95, 0, rz=-90):
        L = 1.62
        with b.tag('柜台'):
            b.box(-L + .04, .05, 0, L - .04, .64, .09, 'walnut', skip='bt'); b.box(-L, .02, .09, L, .68, .93, '#wood', .012, skip='t'); b.box(-L - .05, -.05, .93, L + .05, .72, .98, '#wood', .016)
            for i in range(6): x = -L + .05 + i * .528; b.box(x, -.002, .15, x + .49, .02, .86, 'cream', .008, skip='n'); [b.box(x + .03 + q * .145, -.010, .19, x + .155 + q * .145, -.002, .82, ('orange', 'gold', 'orange')[(q + i) % 3], skip='nb') for q in range(3)]
            z = .98
            P.register(b, '@pos', '@pos_c', 'cream', 'choco', x=.35, y=.34, z=z); P.card_reader(b, -.02, .12, z, 0, 'gold')
            # 饭勺专柜：木架上三把可以买的饭勺
            with b.at(-.98, .30, z):
                b.box(-.50, -.20, 0, .50, .20, .05, 'walnut', .008); b.box(-.50, .14, .05, .50, .18, .66, '#wood', .008, skip='b'); b.box(-.44, .128, .10, .44, .14, .60, 'butter', skip='nb', k=-.98); b.box(-.52, .10, .66, .52, .20, .70, 'walnut', .008); b.box(-.46, .092, .72, .46, .11, .89, 'white', .005) ; b.sheet(-.45, .7225, .45, .7225 + .90 * 96 / 520, .0905, '@spoon')
                for i, (x, Lp, s, t) in enumerate(((-.32, .34, 'steel', .008), (0, .46, 'steel', .010), (.32, .40, 'copper', .012))):
                    b.box(x - .05, -.02, .05, x + .05, .06, .10, 'oakl', .006, skip='b')
                    with b.at(x, .03, .085, rx=-6): paddle(b, Lp, s, t * .6, '@ld_s' if s == 'steel' else None, 6, 10)
                    if i == 2: b.box(x - .030, .012, .16, x + .030, .058, .22, 'red', .006)
                    P.tent(b, x, -.12, .05, .25, .098, f'@sp{i}')
            # 招财饭团、便签、找零盘
            with b.at(1.02, .18, z): P.onigiri(b, 'rice', 'nori', .16, .15, .07); b.box(-.045, -.0365, .0, .045, -.035, .055, 'nori', skip='n'); [b.ball(s * .025, -.036, .085, .006, 'ink', 6, 4) for s in (-1, 1)]; b.ball(0, -.036, .072, .004, 'salmon', 5, 3)
            b.box(.62, .06, z, .84, .22, z + .012, 'redwood', .004); [b.cyl(.68 + i * .045, .13 + .02 * (i % 2), z + .012, z + .016, .014, ('gold', 'silver', 'copper')[i], n=8) for i in range(3)]
            with b.at(1.38, .40, z): lunch(b, 2, 4)
            P.tent(b, 1.36, .14, z, .22, .14, '@p_lunch', -6)
        with b.tag('雨棚'):
            awning(b, -L - .15, L + .15, 2.82, .85, .24, 14, ('gold', 'offwhite'), y=.78); b.box(-L - .15, .76, 2.78, L + .15, .82, 2.88, '#wood', .008)
            for x in (-L - .1, L + .1): b.box(x - .035, .74, 0, x + .035, .81, H, '#wood', .008, skip='tb')
            P.hang_sign(b, 0, .06, 2.30, 1.0, .252, '@s_cash', H=2.61, frame='white')
    R.col(3.26, 3.28, 0, 4.06, 6.62, 1.15)
    # 店员身后：礼盒和水壶
    with b.at(X1, 0, 0, rz=-90), b.tag('柜台背后'):
        a, c = -6.55, -3.35
        b.box(a, -.36, 0, c, 0, .86, '#wood', .012, skip='nb'); b.box(a - .02, -.38, .86, c + .02, 0, .90, 'walnut', .008, skip='n')
        for i in range(4): x = a + .03 + i * .79; b.box(x, -.374, .08, x + .76, -.36, .82, 'gold', .008, skip='n'); b.ball(x + .38, -.382, .72, .013, 'brass', 8, 5)
        b.box(a + .01, -.02, .90, c - .01, 0, 2.394, 'butter', skip='nbwe', k=-.96)
        for z in (1.38, 1.82, 2.26): b.box(a + .01, -.274, z - .03, c - .01, 0, z, '#wood', .008, skip='nwe')
        for x in (a, (a + c) / 2 - .02, c - .04): b.box(x, -.28, .90, x + .04, 0, 2.4, '#wood', .006, skip='nb')
        cols = [('red', 'gold'), ('teal', 'offwhite'), ('orange', 'offwhite'), ('yellowl', 'redwood'), ('navy', 'gold'), ('pink', 'white')]
        for j, z in enumerate((.90, 1.38, 1.82)):
            x = a + .14
            i = j
            while x < c - .12:
                w = (.20, .16, .24, .18)[i % 4]
                if i % 4 == 2 and j == 1 or i % 7 == 3 and j != 1:
                    with b.at(x + .09, -.16, z): kettle(b, ('redwood', 'mint', 'yellow')[j], .075, 'walnut', 160)
                    x += .27
                else:
                    s, r = cols[(i * 2 + j) % 6]; hh = (.16, .22, .13, .19)[(i + j) % 4]
                    if abs(x + w / 2 - (a + c) / 2) < w / 2 + .03: x += .08
                    with b.at(x + w / 2, -.15, z, rz=rng.uniform(-5, 5)): b.box(-w / 2, -.08, 0, w / 2, .08, hh, s, skip='b'); b.box(-.012, -.082, 0, .012, .082, hh + .002, r, skip='b'); [P.poly_y(b, -.008, .016, [(0, hh), (q * .045, hh + .035), (q * .05, hh + .005)][::q], r, r, r) for q in (-1, 1)]
                    x += w + .05
                i += 1
        P.clock(b, (a + c) / 2, 0, 2.86, .24, '@clock', 'orange')
        with b.at((a + c) / 2, -.034, 2.86): P.hand(b, .10, .014, 'walnutd'); b.box(0, -.006, -.007, .15, -.002, .007, 'walnutd', skip='n')
        for i, k in enumerate(('water', 'eat', 'swap')): P.frame(b, -7.15 - i * .60, 1.75, .48, .672, 0, '@po_' + k, 'walnutl', .025, .02)
    R.col(5.10, 3.30, 0, X1, 6.60, 2.4)
    with b.tag('柜台'):                                              # 两头的小门和隔板
        b.box(4.06, 6.50, .12, 5.10, 6.55, .92, '#wood', .01); b.box(4.04, 6.48, .92, 5.12, 6.57, .96, 'walnut', .008); b.box(4.06, 3.34, 0, 5.10, 3.40, 1.02, '#wood', .01, skip='b'); b.box(4.04, 3.32, 1.02, 5.12, 3.42, 1.06, 'walnut', .008)
    R.col(4.0, 6.46, 0, 5.2, 6.59, 1.1); R.col(4.0, 3.30, 0, 5.2, 3.44, 1.1)


def relic(b, R):
    """中央展台：木饭勺在前面的垫子上，不锈钢大饭勺立在后面，背后一圈光芒。"""
    with b.at(DC[0], DC[1], 0), b.tag('镇店之宝'):
        b.cyl(0, 0, 0, .15, DR, 'orange', '#wood', 32, bev=.015); b.lathe([(DR + .002, .04), (DR + .012, .055), (DR + .002, .07)], 'brass', 32); b.cyl(0, 0, .15, .30, .76, 'gold', '#wood', 28, bev=.015); b.lathe([(.762, .19), (.772, .205), (.762, .22)], 'brass', 28)
        # 后面的高台和大饭勺
        b.rbox(-.26, -.02, .30, .26, .36, .92, .05, '#wood', bev=.015, seg=3); b.rbox(-.30, -.06, .92, .30, .40, .97, .06, 'walnut', bev=.012, seg=3); b.rbox(-.19, .06, .97, .19, .30, 1.01, .08, 'red', bev=.012, seg=3)
        with b.at(0, .17, 1.005):
            paddle(b, 1.0, 'steel', .014, '@ld_s', 14); b.lathe([(.036, 0), (.050, .01), (.046, .05), (.034, .055)], 'brass', 16)
            for s in (-1, 1):                                          # 勺颈上的红绸：两只环、两条飘带
                W = [(s * (.010 + .094 * t), -.036 - .022 * math.sin(math.pi * t), .487 + .016 * t, .011 + .040 * math.sin(math.pi * (.10 + .66 * t))) for t in (0, .2, .4, .6, .8, 1)]
                b.grid([[(x + (s * .010 * (q == 0) if k == 5 else 0), y + .012 * abs(q), z + h * q) for k, (x, y, z, h) in list(enumerate(W))[::s]] for q in (-1, 0, 1)], 'red', double=.004)
                b.grid([[(s * (.010 + .055 * i / 5 + .012 * math.sin(i * 1.5)) + (.017 * (1 if j else -1)), -.034 - .010 * math.sin(i * 1.3 + j), .478 - .215 * i / 5 - (.016 if i == 5 and j == (s > 0) else 0)) for j in range(2)] for i in range(5, -1, -1)], 'red', double=.002)
            b.ball(0, -.046, .486, .024, 'red', 10, 6, sy=.75)
        with b.at(0, .30, 1.66):                                      # 光芒
            P.arch_ring(b, .40, .035, .03, 'brass', 36, back=True)
            for i in range(24):
                a = i * 15
                r1 = .66 if i % 2 == 0 else .56
                with b.at(ry=a): P.poly_y(b, -.014, .012, [(-.018, .455), (.018, .455), (.004, r1), (-.004, r1)], 'brass', 'gold' if i % 2 else 'brass', 'brass')
            b.face([(p[0], .004, p[1]) for p in b.ngon(0, 0, .40, 44)], '@halo', uv=[(.5 + p[0] / 2, .5 + p[1] / 2) for p in b.ngon(0, 0, 1, 44)], k=-1.); b.face([(p[0], .006, p[1]) for p in b.ngon(0, 0, .40, 24)][::-1], '@sunback', uv=[(.5 - p[0] / 2, .5 + p[1] / 2) for p in b.ngon(0, 0, 1, 24)][::-1], k=-.96)
            b.box(-.03, .008, -.72, .03, .03, -.40, 'walnut', skip='tb')
        # 前面的小台、红垫子和木饭勺
        b.rbox(-.24, -.52, .30, .24, -.16, .74, .05, 'cream', bev=.012, seg=3); b.rbox(-.27, -.55, .74, .27, -.13, .78, .06, '#wood', bev=.010, seg=3)
        with b.at(0, -.335, .78):
            G = [[(x, y, .012 + .062 * (max(0, 1 - (x / .215) ** 4) * max(0, 1 - (y / .165) ** 4)) ** .5) for x in (-.215, -.18, -.1, 0, .1, .18, .215)] for y in (-.165, -.13, -.06, 0, .06, .13, .165)]
            b.grid(G, 'red'); b.rbox(-.213, -.163, 0, .213, .163, .013, .02, 'wine', bev=0, seg=2)
            for sx in (-1, 1):
                for sy in (-1, 1): b.ball(sx * .213, sy * .163, .016, .014, 'gold', 7, 5); b.tube([(sx * .220, sy * .168, .014), (sx * .245, sy * .182, .004)], .008, 'gold', 5, r1=.012)
            with b.at(0, .07, .070, rx=-34):                          # 斜靠的小架子
                with b.at(0, 0, -.02): paddle(b, .38, 'oakl', .008, '@ld_w', 10)
            b.tube([(-.05, .115, .05), (-.05, .175, .20)], .007, 'brass', 5); b.tube([(.05, .115, .05), (.05, .175, .20)], .007, 'brass', 5); b.tube([(-.06, .172, .195), (.06, .172, .195)], .007, 'brass', 5)
        # 两碗供饭、两盏小灯笼
        for s in (-1, 1):
            b.cyl(s * .50, -.12, .30, .62, .11, 'walnut', '#wood', 16, bev=.008)
            with b.at(s * .50, -.12, .62): bowl(b, 2, .088, .062, 1, 'white', seg=13); b.ball(0, 0, .048, .078, 'rice', 12, 5, sz=.85, a0=0); b.tube([(-.02, 0, .10), (.02, -.0, .22)], .0035, 'redwood', 4); b.tube([(.01, .01, .10), (.045, .01, .22)], .0035, 'redwood', 4)
            with b.at(s * .52, .34, .30): b.tube([(0, 0, 0), (0, 0, .92)], .012, 'walnut', 6); b.tube([(0, 0, .92), (0, -.10, .96)], .010, 'walnut', 5)
            with b.at(s * .52, .24, 1.06): b.lathe([(.035, -.13), (.064, -.112), (.083, -.066), (.090, 0), (.083, .066), (.064, .112), (.035, .13)], '!warmglow', 16); [b.lathe([(q, z - .010), (q + .004, z), (q, z + .010), (0, z + .010)][:3 + (z > 0)], 'walnut', 12) for q, z in ((.036, -.13), (.036, .13))]; b.tube([(0, .10, .165), (0, 0, .165), (0, 0, .13)], .007, 'walnut', 5)
        with b.at(0, -DR + .03, .15, rx=0):                           # 说明牌
            b.box(-.05, .045, 0, .05, .085, .178, 'walnut', skip='b')
            with b.at(0, .02, .16, rx=-38): b.box(-.34, 0, 0, .34, .016, .215, 'walnutd', .005); b.sheet(-.33, .006, .33, .006 + .66 * 190 / 620, -.0015, '@relic')
        for i in range(6):                                             # 围栏
            a, a1 = math.radians(i * 60), math.radians(60 + i * 60)       # 正前方留给说明牌
            r = 1.34
            P.stanchion(b, r * math.cos(a), r * math.sin(a), .86, 'brass')
            P.rope(b, (r * math.cos(a), r * math.sin(a), .80), (r * math.cos(a1), r * math.sin(a1), .80), .16, .015, 'redwood', 8)
    R.colcyl(DC[0], DC[1], 1.42, 0, 2.3, 16)


def cookers(b, R, rng):
    """电饭煲台：中间高两边低，两面都能看。"""
    cx, cy = -2.89, 2.42
    with b.at(cx, cy, 0, rz=90), b.tag('电饭煲台'):
        P.rug(b, 0, 0, 2.4, 1.75, 'apricot', edge='orange')
        b.box(-.98, -.62, .012, .98, .62, .10, 'walnut', skip='b'); b.box(-1.0, -.64, .10, 1.0, .64, .56, 'orange', .012, skip='b'); b.box(-1.03, -.67, .56, 1.03, .67, .61, '#wood', .014); b.box(-.96, -.22, .61, .96, .22, .86, 'gold', .010, skip='b'); b.box(-.99, -.25, .86, .99, .25, .91, '#wood', .012)
        for s in (0, 180):
            with b.at(rz=s):
                for i in range(6): b.box(-.94 + i * .318, -.652, .15, -.66 + i * .318, -.64, .51, 'cream', .006, skip='n')
                for i, (sk, ld) in enumerate((('offwhite', 'offwhite'), ('redwood', 'offwhite'), ('ink', 'dgrey'), ('mint', 'offwhite'))):
                    with b.at(-.72 + i * .48, -.45, .61, rz=rng.uniform(-6, 6)): cooker(b, sk if s == 0 else ('gold', 'offwhite', 'teal', 'pink')[i], i + s // 90, ld)
        for i, (sk, op) in enumerate((('orange', 0), ('offwhite', 1), ('teal', 0))):
            with b.at(-.60 + i * .60, .0, .91, rz=-90 if i == 1 else (0, 0, 180)[i]): cooker(b, sk, i, 'offwhite', bool(op))
        P.tent(b, -.30, -.12, .91, .22, .14, '@p_cook', 0); P.tent(b, .30, .12, .91, .22, .14, '@p_cook', 180)
    R.col(cx - .70, cy - 1.06, 0, cx + .70, cy + 1.06, 1.15)
    # 吊在上面的铜锅架
    with b.at(cx, cy, 2.62), b.tag('吊锅架'):
        for y in (-.30, .30): b.tube([(y, -.95, 0), (y, .95, 0)], .014, 'brass', 6)
        for x in (-.92, 0, .92): b.tube([(-.36, x, 0), (.36, x, 0)], .012, 'brass', 6)
        for x in (-.30, .30):
            for y in (-.86, .86): b.tube([(x, y, 0), (x * .6, y, H - 2.62)], .005, 'steel', 3, caps=False)
        for i in range(8):
            s, y = (-1 if i % 2 else 1), -.80 + (i // 2) * .53
            with b.at(s * .30, y, -.02, rz=90 * s + rng.uniform(-18, 18)): b.tube([(0, 0, .034), (0, -.018, .02), (0, -.012, -.01)], .004, 'brass', 4, caps=False); pan(b, (.11, .09, .12, .10)[i % 4], ('copper', 'copper', 'ink', 'copper')[i % 4], ('copper', 'silver', 'slate', 'copper')[i % 4], 'brass', .05, .14)


def middle_table(b, R, rng):
    """布艺和饭盒桌。"""
    cx, cy = -3.05, 5.30
    with b.at(cx, cy, 0, rz=90), b.tag('饭盒桌'):
        b.box(-.78, -.50, .72, .78, .50, .77, '#wood', .014); b.box(-.70, -.42, .62, .70, .42, .72, 'orange', .008, skip='tb'); b.box(-.68, -.40, .18, .68, .40, .21, '#wood', .008)
        for x in (-.68, .68):
            for y in (-.40, .40): b.box(x - .032, y - .032, 0, x + .032, y + .032, .72, '#wood', .008, skip='tb')
        for i in range(3):
            with b.at(-.44 + i * .44, 0, .21): b.lathe([(.14, 0), (.17, .195), (.18, .20), (.16, .20), (.13, .02), (0, .02)], None, 14, skins=['@weave', 'oakl', 'oakl', 'oak', 'oakl']); [b.tube([(q * .08, -.10, .17), (q * .08, .10, .17)], .040, ('orange', 'offwhite', 'teal')[(i + q) % 3], 8) for q in (-1, 0, 1)]
        for s in (0, 180):
            with b.at(rz=s, z=.77):
                for i in range(5):
                    with b.at(-.60 + i * .30, -.36, 0, rz=rng.uniform(-7, 7)): lunch(b, (i * 2 + s // 60) % 6, (1, 3, 2, 1, 2)[i])
                for i in range(5):
                    with b.at(-.60 + i * .30, -.16, 0): mug(b, (i + s // 90) % 6, rng.uniform(-40, 20))
        P.tent(b, .0, -.05, .77, .24, .153, '@p_lunch', 0)
        with b.at(.0, .06, .77): b.cyl(0, 0, 0, .02, .10, 'walnut', n=14); b.cyl(0, 0, .02, .62, .012, 'brass', False, 8); [b.tube([(0, 0, .56 - q * .001), (.17 * math.cos(math.radians(a)), .17 * math.sin(math.radians(a)), .60)], .007, 'brass', 5) for q, a in enumerate((30, 90, 150, 210, 270, 330))]
        for q, a in enumerate((30, 90, 150, 210, 270, 330)):
            with b.at(.17 * math.cos(math.radians(a)), .06 + .17 * math.sin(math.radians(a)), 1.36, rz=a + 90): P.curtain(b, -.075, .075, -.34, 0, 0, f'@tw{q}', 2, .018, .5)
        P.tent(b, -.30, .06, .77, .20, .127, '@p_towel', 180)
    R.col(cx - .55, cy - .82, 0, cx + .55, cy + .82, 1.1)


def towers(b, R, rng):
    """快要倒的碗盘塔。"""
    cx, cy = -1.75, 6.97
    with b.at(cx, cy, 0), b.tag('碗盘塔'):
        b.cyl(0, 0, .46, .51, .56, '#wood', '#wood', 26, bev=.012, bottom=True)
        for a in (45, 135, 225, 315): b.tube([(.42 * math.cos(math.radians(a)), .42 * math.sin(math.radians(a)), 0), (.36 * math.cos(math.radians(a)), .36 * math.sin(math.radians(a)), .47)], .024, 'walnut', 7, r1=.032)
        for x, y, top, lean, ph, sd in ((-.24, .10, 1.42, .34, .3, 1), (.18, .16, 1.10, -.26, 1.2, 5), (.02, -.24, .82, .20, 2.2, 9)):
            z, i = .51, sd
            while z < top:
                t = (z - .51) / (top - .51)
                dx = lean * (t ** 1.7) + .022 * math.sin(t * 9 + ph)
                q = i % 5
                with b.at(x + dx, y + .02 * math.sin(i * 2.1), z, ry=8 * lean * t * 3, rz=i * 40):
                    if q in (0, 3): z += plates(b, (i * 5) % 12, .125 - .035 * t, 3 + i % 3, 14)
                    elif q == 4:
                        mug(b, i % 6, 0, 9); z += .089
                    else: z += bowl(b, (i * 3) % 10, .088 - .018 * t, .058, 2 + i % 3, 'white', .022, 12)
                i += 1
            t = 1.
            with b.at(x + lean * 1.02 + .022 * math.sin(9 + ph), y, z, ry=22 * lean): teapot(b, ('orange', 'teal', 'offwhite')[sd % 3], .05) if sd != 9 else bowl(b, 1, .05, .04)
        P.tent(b, .10, -.47, .51, .27, .172, '@p_tower', -6)
    R.colcyl(cx, cy, .60, 0, 1.6, 10)


def storage(b, R, rng):
    """收纳箱山和米堆。"""
    with b.tag('收纳箱'):
        with b.at(4.10, 1.62, 0, rz=-52):
            cs = ('teal', 'orange', 'yellow', 'mint', 'pink', 'skyl', 'offwhite', 'gold')
            for x, y, z, w, d, h, c, l, cl in ((-.72, .10, 0, .62, .46, .36, 0, 0, 0), (0, .10, 0, .62, .46, .36, 1, 1, 0), (.72, .10, 0, .62, .46, .36, 6, 3, 1), (-.38, .12, .36, .56, .42, .32, 2, 2, 1), (.36, .12, .36, .56, .42, .32, 3, 4, 0), (-.02, .13, .68, .50, .38, .28, 4, 5, 0), (.0, .14, .96, .34, .28, .20, 5, None, 0), (-.80, .13, .36, .22, .30, .18, 7, None, 0)):
                with b.at(x, y, z, rz=rng.uniform(-3, 3)):
                    if cl: [b.tube([(-w * .30 + q * w * .2, -d * .3, .053 + .10 * r), (-w * .30 + q * w * .2, d * .3, .053 + .10 * r)], .048, ('orange', 'teal', 'offwhite', 'pink')[(q + r) % 4], 7) for q in range(4) for r in range(2)]
                    bin_(b, w, d, h, cs[c], l, ('offwhite', 'cream')[c % 2], bool(cl))
            with b.at(0, .13, 1.16): P.tent(b, 0, 0, 0, .26, .165, '@p_box')
        for x, y, r, h, s in ((4.95, 2.72, .24, .46, 0), (2.92, .62, .22, .40, 1)):             # 编织脏衣篮
            with b.at(x, y, 0): b.lathe([(r * .84, 0), (r, h), (r * 1.03, h + .012), (r * .94, h), (r * .78, .03), (0, .03)], None, 16, skins=['@weave', 'oakl', 'oakl', 'oak', 'oakl']); b.ball(0, 0, h - .07, r * .82, ('offwhite', 'apricot')[s], 12, 5, sz=.42, a0=0); [b.tube([(q * r * .98, -.06, h * .82), (q * (r + .05), -.04, h * .95), (q * (r + .05), .04, h * .95), (q * r * .98, .06, h * .82)], .010, 'walnut', 5, caps=False) for q in (-1, 1)]
    q = [(4.10 + x * math.cos(math.radians(-52)) - y * math.sin(math.radians(-52)), 1.62 + x * math.sin(math.radians(-52)) + y * math.cos(math.radians(-52))) for x, y in ((-1.06, -.16), (1.06, -.16), (1.06, .38), (-1.06, .38))]
    R.colprism(q, 0, 1.3); R.colcyl(4.95, 2.72, .26, 0, .6, 8); R.colcyl(2.92, .62, .24, 0, .5, 8); R.colprism([(4.45, .12), (X1, .12), (X1, 2.4), (4.9, 1.9)], 0, 1.3)
    with b.tag('米堆'), b.at(1.92, 1.42, 0, rz=-24):
        for i in range(5): b.box(-.62, -.40 + i * .175, .06, .62, -.28 + i * .175, .10, 'oakl', .004)
        for x in (-.56, 0, .56): b.box(x - .04, -.40, 0, x + .04, .42, .06, 'oak', skip='b')
        for z, items in ((.103, ((-.32, .0, 0, 3), (.31, .0, 0, -4))), (.253, ((-.32, .02, 1, -4), (.33, .02, 0, 3))), (.403, ((-.06, .03, 0, 6),))):
            for x, y, k, rz in items:
                with b.at(x, y - .33, z, rz=rz):
                    P2 = [[(-.27 + .54 * j / 6, .70 * i / 6, .15 * (max(0, 1 - (2 * j / 6 - 1) ** 4) * max(0, 1 - (2 * i / 6 - 1) ** 4)) ** .45) for j in range(7)] for i in range(7)]
                    b.grid(P2, f'@sk{k}', pinch=True); b.grid([[(-.27 + .54 * j / 6, .70 * i / 6, .0) for j in (0, 3, 6)] for i in (0, 3, 6)], 'offwhite', flip=True)
        with b.at(.02, -.62, 0):                                       # 木桶装的散米
            b.lathe([(.17, 0), (.20, .34), (.185, .34), (.18, .30), (0, .30)], None, 16, skins=['oak', 'oakl', 'oak', 'rice']); [b.lathe([(.17 + .03 * z / .34 + .002, z), (.176 + .03 * z / .34, z + .014), (.172 + .03 * z / .34, z + .028)], 'brass', 16) for z in (.05, .26)]; b.ball(0, 0, .295, .15, 'rice', 12, 4, sz=.35, a0=0)
            with b.at(.05, -.02, .33, rx=0, ry=20): b.box(-.055, -.055, 0, .055, .055, .07, 'oakl', .004, skip='t'); b.box(-.045, -.045, .055, .045, .045, .06, 'rice', skip='b')
        P.tent(b, -.42, -.36, .10, .24, .153, '@p_rice', 6)
    q = [(1.92 + x * math.cos(math.radians(-24)) - y * math.sin(math.radians(-24)), 1.42 + x * math.sin(math.radians(-24)) + y * math.cos(math.radians(-24))) for x, y in ((-.64, -.44), (-.24, -.84), (.28, -.84), (.64, -.44), (.64, .44), (-.64, .44))]
    R.colprism(q, 0, .8)


def front(b, R):
    with b.tag('门脸'):
        for x0, x1 in ((-4.9, -1.55), (1.55, 4.9)):
            P.window(b, x0, x1, .62, 2.75, 3, 'oak', rows=(2.15,), d=.09, w=.06); b.box(x0 - .1, .1, .564, x1 + .1, .30, .624, '#wood', .012)
            for x in (x0 - .08, x1): b.box(x, .12, .62, x + .08, .15, 2.75, '#wood', .008, skip='s')
            b.box(x0 - .12, .12, 2.75, x1 + .12, .18, 2.87, '#wood', .012, skip='s')
            with b.at(rz=180): P.curtain(b, -x1 - .02, -x0 + .02, 2.38, 2.78, -.20, 'gold', 7, .05, .35)
        for x in (-1.09, .97): b.box(x, .12, 0, x + .12, .18, 2.45, '#wood', .012, skip='sb')
        b.box(-1.15, .12, 2.40, 1.15, .22, 2.56, '#wood', .015, skip='s')
        with b.at(0, .16, 2.80, rz=180): P.exit_sign(b, 0, 0, 0, '@exit')
        for i in range(4):                                             # 门帘：锅碗瓢盆，两面都能读
            a = -.94 + i * .47
            for s, y in ((1, .30), (-1, .302)):
                with b.at(rz=0 if s > 0 else 180):
                    xx = (a, a + .46) if s > 0 else (-a - .46, -a)
                    P3 = [[(xx[0] + .46 * j / 6, (y if s > 0 else -y) - .012 * math.sin(j / 6 * math.tau + i * s), 1.88 + .47 * k / 3) for j in range(7)] for k in range(4)]
                    b.grid(P3, f'@nr{i}', g=lambda p: .45 * max(0, (2.35 - p.z) / .47))
        b.tube([(-1.0, .303, 2.36), (1.0, .303, 2.36)], .014, 'walnut', 7); [b.box(x - .02, .22, 2.33, x + .02, .32, 2.39, 'walnut', .004) for x in (-1.0, 1.0)]
        for s, nm in ((-1, 'A_door_l'), (1, 'A_door_r')):
            with b.obj(nm, (s * .49, .0, 0)):
                x0, x1 = (-.97, .0) if s < 0 else (.0, .97)
                y = -.02 if s < 0 else .03
                f = lambda *q, **k: b.box(q[0], y - .02, q[1], q[2], y + .02, q[3], '#wood', .006, **k)
                f(x0, .02, x1, .20); f(x0, 2.18, x1, 2.32); f(x0, .20, x0 + .08, 2.18, skip='tb'); f(x1 - .08, .20, x1, 2.18, skip='tb'); f(x0 + .08, .78, x1 - .08, .86, skip='we')
                b.box(x0 + .08, y - .01, .20, x1 - .08, y + .01, .78, 'gold', skip='tbwe'); P.pane(b, x0 + .08, .86, x1 - .08, 2.18, y)
                for q in range(1, 5): xx = x0 + .08 + (x1 - x0 - .16) * q / 5; b.box(xx - .009, y - .012, .86, xx + .009, y + .012, 2.18, 'oak', skip='tb')
                for z in (1.30, 1.74): b.box(x0 + .08, y - .011, z - .009, x1 - .08, y + .011, z + .009, 'oak', skip='we')
                xh = x1 - .045 if s < 0 else x0 + .045
                for q in (-1, 1): b.box(xh - .018, y + q * .020 - .003, .98, xh + .018, y + q * .020 + .003, 1.16, 'walnutd', .002)
            R.col(x0, -.06, 0, x1, .06, 2.3, 'C_' + nm)
        P.rug(b, 0, 1.02, 1.5, .82, '@mat', edge='walnut')
        with b.at(-4.95, .55, 0):                                       # 角落：扫把、拖把、簸箕
            b.lathe([(.14, 0), (.17, .30), (.18, .31), (.155, .30), (.13, .03), (0, .03)], 'teal', 14)
            for x, y, a, h, c in ((-.05, .02, 5, 1.35, 'red'), (.05, .05, -6, 1.42, 'gold'), (.02, -.06, 2, 1.28, 'skyd')):
                with b.at(x, y, .05, ry=a): b.tube([(0, 0, 0), (0, 0, h)], .012, 'oak', 6); b.lathe([(.015, h - .02), (.03, h), (.07, h + .13), (.06, h + .16), (0, h + .15)], c, 10)
        P.plant(b, -1.30, .42, 0, .95, 'orange', .27, .16, 11); P.plant(b, 5.1, 7.55, 0, 1.35, 'cream', .32, .19, 14)
        for i, (x, k) in enumerate(((-4.3, 0), (-3.7, 6), (-2.5, 4))):                    # 窗台上的盘子
            with b.at(x, .22, .62, rz=180): dish_up(b, k, .10, 10)
    R.colcyl(-4.95, .55, .19, 0, 1.4, 8); R.colcyl(-1.30, .42, .19, 0, .9, 8); R.colcyl(5.1, 7.55, .22, 0, 1.3, 8)


def ceiling(b, R):
    with b.obj('Ceiling'), b.tag('天花板'):
        P.ceiling(b, X0, X1, D, H, 'cream', .9)
        for y in (1.5, 3.0, 4.5, 6.0, 7.5): b.box(X0, y - .09, H - .22, X1, y + .09, H, '#wood', .018, skip='twe')
        P.ac_cassette(b, 1.6, 5.25, H); P.ceil_bits(b, H, vents=(), speakers=((-3.6, .8), (3.4, 7.0)), sprinklers=((-1.8, 2.2), (2.3, 2.2), (-1.8, 5.3)), cams=((4.9, 2.2),), smoke=((2.6, 5.2),))
    with b.tag('吊灯'):
        for x, y, z in ((-1.35, 1.75, 2.62), (1.35, 2.35, 2.66), (-3.05, 5.30, 2.45), (-1.75, 7.05, 2.55), (2.35, 7.6, 2.55), (3.62, 4.25, 2.30), (3.62, 5.65, 2.30)):
            P.pendant(b, x, y, z, H if x < 3 else 2.62, .22 if x < 3 else .15, 'dome', '@weave' if x < 3 else 'orange', cord='walnutd', cap='walnut', n=10)
        P.pendant(b, DC[0], DC[1] - .1, 2.86, H, .30, 'cone', 'orange', cord='walnutd', cap='brass', n=16)
    with b.tag('拉旗'):
        sk = ('orange', 'offwhite', 'gold', 'teal', 'offwhite', 'redwood')
        P.bunting(b, (X0, 1.5, 3.22), (X1, 1.5, 3.22), 26, sk, .15, .20, 'cream'); P.bunting(b, (X0, 6.0, 3.26), (X1, 6.0, 3.26), 24, sk[::-1], .15, .16, 'cream')


def build(R):
    b = R.b
    rng = random.Random(55)
    P.shell(R, X0, X1, D, H, (1.94, 2.4), [(-4.9, -1.55, .62, 2.75), (1.55, 4.9, .62, 2.75)], '#wall', skirt='walnut', skirt_h=.10, cornice='orange', cornice_h=.10, step=.52, sky_h=5.4, sill='oak', out='cream')
    pot_wall(b, R, rng); crockery(b, R, rng); knives(b, R); cashier(b, R, rng); relic(b, R); cookers(b, R, rng); middle_table(b, R, rng); towers(b, R, rng); storage(b, R, rng); front(b, R); ceiling(b, R)


def layout(R):
    R.spawn('main', 0, 1.75, 0); R.door('exit', '站前商店街', 0, 0, 180, 1.94)
    R.mover('A_door_l', 'slide', (-1, 0, 0), .92, .7, 'near'); R.mover('A_door_r', 'slide', (1, 0, 0), .92, .7, 'near')
    S = R.spot
    S('counter', 'shop', '柜台', 2.72, 4.80, 90); S('relic', 'look', '镇店之宝', 0, 2.52, 0); S('pots', 'look', '锅具墙', -4.35, 3.9, 270); S('bowls', 'look', '碗盘架', -3.4, 7.95, 0); S('towers', 'item', '碗盘塔', -1.05, 6.25, 319)
    S('knives', 'talk', '刀具柜', 3.55, 7.85, 0); S('cookers', 'look', '电饭煲台', -1.68, 2.3, 270); S('storage', 'item', '收纳箱', 3.05, 2.72, 142); S('rice', 'item', '新米', 1.45, 2.38, 156); S('lunch', 'look', '饭盒桌', -2.1, 5.35, 270); S('poster', 'board', '煮饭的水放多少', 4.75, 7.12, 90)
    S('photo', 'photo', '饭勺合影', .0, 2.0, 0)
    T = R.stand
    T(4.55, 4.75, 270, 'stand', 'staff'); T(4.55, 5.75, 270, 'work', 'staff'); T(2.62, 5.75, 90, 'queue', 'adult'); T(-4.4, 2.4, 270, 'stand', 'adult'); T(-4.4, 5.6, 270, 'stand', 'elder'); T(-.4, 8.0, 0, 'stand', 'student'); T(-4.3, 7.85, 0, 'stand', 'adult'); T(.75, 2.45, 345, 'phone', 'student'); T(-.65, 2.5, 15, 'chat', 'student'); T(-2.0, 4.6, 260, 'stand', 'any'); T(2.7, 2.35, 130, 'stand', 'adult'); T(2.4, 7.8, 40, 'stand', 'elder')
    N = [(0, 0), (0, 1.3), (-1.6, 1.0), (-3.3, .70), (-4.28, 1.1), (-4.28, 4.02), (-4.28, 5.6), (-4.25, 7.75), (-2.9, 8.03), (-.6, 8.0), (1.6, 7.75), (3.5, 7.6), (2.35, 6.6), (2.35, 4.8), (2.3, 3.1), (1.0, 2.42), (-1.42, 2.3), (-1.9, 4.02), (-1.88, 5.25), (-1.13, 6.03), (.4, 6.4), (-1.72, 3.4)]
    E = [(0, 1, 1.9), (1, 2, 1.2), (2, 3, 1.0), (3, 4, 1.0), (4, 5, 1.1), (5, 6, 1.1), (6, 7, 1.1), (7, 8, 1.0), (8, 9, .9), (9, 10, .9), (10, 11, 1.1), (10, 12, 1.2), (12, 13, 1.4), (13, 14, 1.3), (14, 15, 1.0), (15, 1, 1.2), (15, 16, 1.0), (16, 2, 1.0), (16, 21, .9), (21, 17, .9), (17, 18, 1.0),
         (18, 19, 1.0), (19, 20, 1.1), (20, 12, 1.0), (20, 9, 1.0), (17, 5, 1.0)]
    R.walk(N, E)
    for x, y, z, r in ((-1.35, 1.75, 2.5, 4.2), (1.35, 2.35, 2.5, 4.2), (-3.05, 5.3, 2.35, 4), (-1.75, 7.05, 2.4, 3.8), (2.35, 7.6, 2.4, 4), (3.62, 4.95, 2.2, 3.6)): R.lamp(x, y, z, '#FFD493', r)
    for y in (1.9, 4.15, 6.4): R.lamp(-4.75, y, 2.75, '#FFE2AE', 2.8)
    R.lamp(DC[0], DC[1] - .3, 2.75, '#FFE2AE', 3.6); R.lamp(3.72, 8.5, 2.0, '#FFE2AE', 2.4)
    R.sound(0, 4.5, 2.2, 10)
    for n, *a in (('锅具墙', X0, .9, -3.6, 7.4), ('碗盘架', -4.9, 7.3, 1.7, D), ('镇店之宝', -1.5, 2.8, 1.5, 5.8), ('电饭煲台', -3.6, 1.3, -1.6, 3.6), ('柜台', 2.2, 3.3, 3.3, 6.6), ('刀具柜', 2.2, 7.2, 5.2, D), ('收纳与米', 1.3, .3, X1, 3.0)): R.area(n, *a)
    V = R.view
    V('进门', (.35, .55, 1.6), (-.1, 7, 1.42), 76); V('镇店之宝', (.75, 2.25, 1.6), (-.05, 4.4, 1.28), 62); V('锅具墙', (-2.0, .75, 1.6), (-5.4, 4.0, 1.55), 72); V('碗盘架', (-3.7, 5.6, 1.6), (-1.6, 9, 1.35), 72); V('柜台', (1.35, 3.0, 1.6), (4.6, 5.3, 1.3), 72)
    V('电饭煲台', (-1.35, 1.35, 1.6), (-3.2, 2.9, .85), 66); V('碗盘塔', (-.5, 5.7, 1.6), (-2.1, 7.4, 1.05), 62); V('刀具柜', (2.3, 6.9, 1.6), (4.1, 9, 1.35), 70); V('收纳与米', (1.6, 3.4, 1.6), (3.6, .6, .75), 74); V('回看门口', (-.9, 6.4, 1.6), (.5, 0, 1.45), 78); V('跟随镜头', (.2, .35, 2.4), (0, 5.5, 1.1), 70)
    V('俯视', (0, 4.0, 20), (0, 0, 0), 16.2, 'top', ('Ceiling',))


def make():
    R = Room('homeware', '锅碗瓢盆生活馆', 404)
    art(R)
    return R
