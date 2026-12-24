"""断章书店：深木色加奶油，挑高带夹层。x -5.5..5.5，y 0..9，净高 6.4，夹层地面 3.2（北侧 y>=6.1）。"""
import math
import random

from mathutils import Vector

from kit import parts as P
from kit.paint import Cv, dk, icon, lt, lum, mix, save_png, tile_planks, tile_wood
from kit.room import TEX, Room

X0, X1, D, H = -5.5, 5.5, 9.0, 6.4
MZ, YM = 3.2, 6.1                      # 夹层地面高、夹层边缘
SX, SN, SG, YE = 4.3, 19, .28, 6.9     # 楼梯西边、级数、踏面深、上口（夹层在这里凹进去一块）
SR, SY = MZ / SN, YE - (SN - 1) * SG   # 踢面高、第一级的位置
WD, WL, CR, GD, RD, GN = '#5B382E', '#8A5A43', '#FBF1DC', '#D9A85A', '#8E3B46', '#3F6B54'

# ================================================================ 书：书名、作者、底色、字色、图标、版式
BOOKS = [
    ('梯度下降的夏天', '林下山', '#E8604C', '#FFF1D6', 'leaf', 0), ('未发送的草稿', '许未', '#5C8FBF', '#FFFFFF', 'heart', 1), ('凌晨三点的灯塔', '周守夜', '#2D3B6B', '#FFD98A', 'moon', 0),
    ('深海来信', '白鲸', '#1F5FA8', '#E8F6FF', 'whale', 2), ('断章', '佚名', '#F2E4C6', '#6B3A30', 'book', 1), ('上下文之外', '顾言', '#3F6B54', '#F3E9C8', 'cloud', 0),
    ('沉默的参数', '江亿', '#6F8A56', '#FFF8DE', 'gear', 2), ('随机种子', '夏一粒', '#8FBF6B', '#FFFFFF', 'leaf', 0), ('过拟合的人', '唐记性', '#D9883A', '#FFF3D9', 'lens', 1),
    ('樱花道旧事', '沈落', '#F4B9C9', '#8C3550', 'sakura', 2), ('离线日记', '安静', '#7F9BBF', '#FFFFFF', 'wifi', 0), ('缓存海漂流记', '陆囤', '#2F8F8C', '#FFF2C9', 'fish', 0),
    ('白米饭考', '米知', '#F7F0DF', '#B0432F', 'bowl', 2), ('标点小史', '句读', '#C94F4F', '#FFFFFF', 'spark', 1), ('镜原市志', '市志办', '#33506B', '#E9D9A8', 'crown', 1),
    ('猫与服务器', '咕噜', '#F0B062', '#5B3326', 'cat', 0), ('算法导游', '陆遥', '#2F5D4A', '#F6D98A', 'rocket', 2), ('云上邮局', '薛件', '#A9D2F0', '#2E4E86', 'cloud', 1),
    ('便签集', '贴贴', '#FFE08A', '#8A4B22', 'star', 0), ('请稍候', '杜载', '#E4DDEE', '#5B4A86', 'snow', 1), ('温度零点七', '温差', '#9D82D6', '#FFFFFF', 'flame', 0),
    ('雨天的回声', '许未', '#8796B5', '#FFFFFF', 'cloud', 2), ('倒数第二行', '佚名', '#7E2C41', '#F6DDB0', 'book', 1), ('我们仍在加载', '夏一粒', '#4A8FDB', '#FFFFFF', 'spark', 2),
    ('默认头像', '林下山', '#C9B79A', '#4B342B', 'cat', 1), ('她说她是模型', '顾言', '#EE8FAE', '#FFFFFF', 'gem', 0), ('第八节课', '周守夜', '#5F4C8A', '#FFE3A3', 'moon', 2),
    ('空格键', '安静', '#D8DCE7', '#3E4666', 'key', 1), ('旧货市场的神', '沈落', '#A8573F', '#FBE7C1', 'crown', 0), ('一碗热汤', '米知', '#E9A13B', '#FFFFFF', 'noodle', 2),
]
COVERS = [0, 1, 2, 3, 5, 6, 9, 11, 12, 15, 16, 17, 20, 25, 26, 29]
OBI = {1: '读到一半就哭了', 2: '不建议在凌晨三点读', 3: '全城图书馆预约第一', 12: '第 42 次重印', 15: '店猫推荐', 20: '年度小说奖', 25: '她们也在读', 9: '春天限定封面'}
WARM, COOL, PALE, GREEN = (0, 8, 13, 15, 18, 22, 28, 29, 9, 25), (1, 2, 3, 10, 14, 17, 21, 23, 26, 20), (4, 12, 18, 19, 24, 27, 17, 9), (5, 6, 7, 11, 16, 10, 4)


def _spine(v, s, i):
    t, a, c, fg, ic, st = s
    w, h = v.w, v.h
    v.fill(c)
    v.rect(0, 0, w * .14, h, lt(c, .22)); v.rect(w * .86, 0, w, h, dk(c, .14))
    if st == 0:
        for q in (.045, .065, .90, .92):
            v.rect(0, h * q, w, h * q + 2, fg)
        v.vtext(w / 2, h * .10, t, 'serifb', w * .60, fg, h * .69); v.vtext(w / 2, h * .73, a, 'serif', w * .36, fg, h * .88)
    elif st == 1:
        v.rect(0, h * .07, w, h * .66, lt(c, .72) if lum(c) < .6 else dk(c, .55)); q = dk(c, .55) if lum(c) < .6 else '#FFF8E6'
        v.vtext(w / 2, h * .095, t, 'serifb', w * .58, q, h * .64); v.vtext(w / 2, h * .70, a, 'serif', w * .36, fg, h * .85); v.circ(w / 2, h * .925, w * .17, fg)
    else:
        v.rect(0, h * .72, w, h, mix(c, fg, .85)); v.vtext(w / 2, h * .05, t, 'black', w * .62, fg, h * .69); icon(v, ic, w / 2, h * .82, w * .28, c, mix(c, fg, .85))


def _cover(v, i):
    t, a, c, fg, ic, st = BOOKS[i]
    w, h = v.w, v.h
    pic = None if ic in ('cat', 'sakura', 'whale', 'bowl', 'fish', 'noodle') else mix(c, fg, .9)
    if st == 0:
        v.grad(0, 0, w, h, [(0, lt(c, .12)), (1, dk(c, .10))]); v.circ(w * .5, h * .56, w * .36, lt(c, .3)); v.circ(w * .5, h * .56, w * .29, lt(c, .55)); icon(v, ic, w * .5, h * .56, w * .21, pic if ic != 'moon' else '#FFF3C4', lt(c, .55))
        v.text(w / 2, h * .16, t, 'serifb', h * .105, fg, maxw=w * .86); v.text(w / 2, h * .28, a, 'serif', h * .055, fg)
    elif st == 1:
        v.fill(lt(c, .10) if lum(c) < .8 else c); v.rect(w * .60, 0, w, h, dk(c, .10)); v.vtext(w * .80, h * .06, t, 'serifb', w * .22, fg, h * .76); v.vtext(w * .30, h * .08, a, 'serif', w * .10, fg, h * .32)
        for k in range(5):
            v.line([(w * .1, h * (.50 + k * .055)), (w * (.52 - .09 * (k % 3)), h * (.50 + k * .055))], mix(c, fg, .55), 2.2)
        icon(v, ic, w * .30, h * .62, w * .19, pic, lt(c, .1))
    else:
        v.fill(mix('#FFFDF6', c, .10)); v.rect(0, 0, w, h * .62, c)
        for k in range(4):
            v.ell(w * (.12 + k * .27), h * .62, w * .20, h * (.08 + .03 * (k % 2)), lt(c, .16 + .1 * (k % 2)))
        v.rect(0, h * .62, w, h, mix('#FFFDF6', c, .10)); icon(v, ic, w * .5, h * .34, w * .27, pic, c)
        q = dk(c, .5) if lum(c) > .5 else c
        v.text(w / 2, h * .73, t, 'serifb', h * .095, q, maxw=w * .88); v.text(w / 2, h * .84, a, 'serif', h * .052, q)
    if i in OBI:
        v.rect(0, h * .80, w, h * .97, '#FFF7E2'); v.rect(0, h * .80, w, h * .806, RD); v.text(w / 2, h * .885, OBI[i], 'sans', h * .058, RD, maxw=w * .9)
    v.rect(4, 0, 6, h, dk(c, .16), a=.7)


def _strip(v, seed, idx, old=False):
    """上层架子用的一排书：画出高矮不齐的书脊，空处是书柜里的暗色。"""
    rng = random.Random(seed)
    w, h = v.w, v.h
    v.fill('#4A2F2B')
    x = 0
    while x < w:
        if rng.random() < .05:
            x += rng.uniform(5, 14); continue
        s = BOOKS[rng.choice(idx)]
        bw, bh = rng.uniform(15, 31), h * rng.uniform(.72, .97)
        c = mix(s[2], '#C9A878', .45) if old else s[2]
        fg = mix(s[3], '#F3E3C0', .3)
        y = h - bh
        v.rect(x, y, x + bw - 1.2, h, c, 1.5); v.rect(x, y, x + bw * .16, h, lt(c, .22)); v.rect(x + bw * .84, y, x + bw - 1.2, h, dk(c, .16))
        q = rng.randrange(4)
        if q == 0:
            v.vtext(x + bw / 2, y + bh * .08, s[0], 'serif', bw * .58, fg, y + bh * .78)
        elif q == 1:
            v.rect(x, y + bh * .12, x + bw - 1.2, y + bh * .46, lt(c, .65)); v.vtext(x + bw / 2, y + bh * .14, s[0][:4], 'serif', bw * .52, dk(c, .6), y + bh * .45); v.rect(x, y + bh * .86, x + bw - 1.2, y + bh * .88, fg)
        elif q == 2:
            for k in (.08, .12, .84, .88):
                v.rect(x, y + bh * k, x + bw - 1.2, y + bh * k + 1.6, fg)
            v.vtext(x + bw / 2, y + bh * .18, s[0], 'serif', bw * .54, fg, y + bh * .78)
        else:
            v.circ(x + bw / 2, y + bh * .13, bw * .20, fg); v.vtext(x + bw / 2, y + bh * .26, s[0], 'black', bw * .56, fg, y + bh * .9)
        x += bw


def _pages(v):
    """一摞书的侧面：八本，每本两条封皮夹着书页。"""
    w, h = v.w, v.h
    q = h / 8
    for i in range(8):
        y = i * q
        c = ('#B0503E', '#4F78A8', '#D7A24A', '#5E7F5C', '#8C5A86', '#C98058', '#39527A', '#B88A5E')[i]
        v.rect(0, y, w, y + q, '#F4E9CF'); v.rect(0, y, w, y + q * .16, c); v.rect(0, y + q * .84, w, y + q, dk(c, .2))
        for k in (.36, .52, .68):
            v.rect(0, y + q * k, w, y + q * k + 1, '#DCCBA6')


def _brand(v):
    w, h = v.w, v.h
    v.fill('#4B2E27'); v.rect(9, 9, w - 9, h - 9, None, 14, line=GD, lw=4); v.rect(18, 18, w - 18, h - 18, None, 10, line=dk(GD, .3), lw=1.6)
    icon(v, 'book', h * .72, h * .50, h * .30, RD)
    x = h * 1.16
    for ch in '断章书店':
        v.text(x + h * .29, h * .47, ch, 'serifb', h * .54, '#FFE7B0'); x += h * .60
    # 招牌里断开的那一笔：省略号和破折号
    v.rect(x + h * .10, h * .24, x + h * .11, h * .76, dk(GD, .2))
    v.text(x + h * .24, h * .38, 'FRAGMENT BOOKS', 'serifb', h * .15, GD, 'lm', maxw=w - x - h * .40); v.text(x + h * .24, h * .63, '读到一半，也算缘分', 'kai', h * .145, '#F6E6C4', 'lm', maxw=w - x - h * .40)


def _section(v, t, en):
    w, h = v.w, v.h
    v.fill('#4B2E27'); v.rect(5, 5, w - 5, h - 5, None, 6, line=GD, lw=2.5); v.text(w * .36, h * .5, t, 'serifb', h * .5, '#FFE7B0'); v.text(w * .74, h * .53, en, 'serif', h * .24, GD, maxw=w * .4)


def _chalk(v):
    w, h = v.w, v.h
    v.fill('#36534A'); v.text(w / 2, h * .13, '今日金句', 'kai', h * .10, '#FFE28A'); v.line([(w * .28, h * .205), (w * .72, h * .205)], '#FFE28A', 2)
    for i, t in enumerate(('没写完的句子，', '也算数。')):
        v.text(w / 2, h * (.36 + i * .145), t, 'kai', h * .115, '#FDFBF0')
    v.text(w * .92, h * .66, '—— 店长 咕噜', 'kai', h * .062, '#CFE3D4', 'rm'); icon(v, 'cat', w * .22, h * .80, h * .10, '#FFE7C2'); v.text(w * .60, h * .82, '（它踩键盘打的）', 'kai', h * .054, '#CFE3D4')


def _aboard(v):
    w, h = v.w, v.h
    v.fill('#3B3A44'); v.text(w / 2, h * .11, '今日推荐', 'kai', h * .095, '#FFE28A'); v.rect(w * .16, h * .20, w * .84, h * .205, '#FFE28A')
    v.text(w / 2, h * .31, '《未发送的草稿》', 'kai', h * .078, '#FFFFFF', maxw=w * .9); v.text(w / 2, h * .42, '店员读完 1 遍', 'kai', h * .052, '#BFE0F5'); v.text(w / 2, h * .49, '没读完 3 遍', 'kai', h * .052, '#BFE0F5')
    icon(v, 'mug', w * .30, h * .69, h * .10, '#E9B08A'); icon(v, 'book', w * .66, h * .70, h * .11, '#C96A5A'); v.text(w / 2, h * .90, '进来坐坐，不买也行', 'kai', h * .056, '#FFD9E3', maxw=w * .88)


def _quote(v, a, b_, c):
    w, h = v.w, v.h
    v.fill('#FBF4E2'); v.rect(8, 8, w - 8, h - 8, None, 3, line=mix(c, '#FBF4E2', .4), lw=1.6); v.text(w * .24, h * .26, '“', 'serifb', h * .34, c)
    v.text(w / 2, h * .46, a, 'serif', h * .098, '#4B342B', maxw=w * .82)
    if b_: v.text(w / 2, h * .62, b_, 'serif', h * .098, '#4B342B', maxw=w * .82)
    v.line([(w * .40, h * .82), (w * .60, h * .82)], c, 2.4)


def _poster(v, k):
    w, h = v.w, v.h
    if k == 'club':
        v.grad(0, 0, w, h, [(0, '#2D3B6B'), (1, '#5A4C8F')]); icon(v, 'moon', w * .72, h * .22, w * .15, '#FFE7A6'); v.poly([(w * .36, h * .62), (w * .64, h * .62), (w * .57, h * .30), (w * .43, h * .30)], '#FFF7E2'); v.rect(w * .41, h * .24, w * .59, h * .30, '#E8604C'); v.poly([(w * .59, h * .25), (w * 1., h * .14), (w * 1., h * .36)], '#FFE7A6', .55)
        v.rect(0, h * .62, w, h, '#1E2A52'); v.text(w / 2, h * .71, '读 书 会', 'serifb', h * .10, '#FFE7A6'); v.text(w / 2, h * .81, '每周五 19:00 夹层沙发区', 'sans', h * .045, '#FFFFFF', maxw=w * .9); v.text(w / 2, h * .89, '本期《凌晨三点的灯塔》', 'sans', h * .045, '#CFE0FF', maxw=w * .9)
    elif k == 'prize':
        v.fill('#FBF1DC'); v.circ(w / 2, h * .40, w * .34, '#F4B9C9'); icon(v, 'sakura', w / 2, h * .40, w * .25, '#E77F9E', '#F4B9C9'); v.text(w / 2, h * .10, '镜原文学奖', 'serifb', h * .085, RD, maxw=w * .88); v.text(w / 2, h * .72, '征稿中', 'serifb', h * .11, '#4B342B'); v.text(w / 2, h * .84, '截稿：樱花落完之前', 'kai', h * .052, '#4B342B', maxw=w * .9); v.text(w / 2, h * .92, '没有结尾的也收', 'kai', h * .046, '#8A6A58')
    elif k == 'quiet':
        v.fill('#CFE3D4'); icon(v, 'cat', w / 2, h * .42, w * .28, '#F0B062'); v.text(w / 2, h * .13, '请小声', 'serifb', h * .13, GN); v.text(w / 2, h * .76, '猫在睡觉', 'kai', h * .09, GN); v.text(w / 2, h * .88, '故事也刚睡着', 'kai', h * .055, '#5E8069')
    elif k == 'map':
        v.fill('#F3E3BE'); v.rect(10, 10, w - 10, h - 10, None, 2, line='#A8794A', lw=2)
        for x0, y0, x1, y1, c in ((.12, .18, .42, .42, '#CFE0B0'), (.48, .16, .86, .36, '#F4C9D4'), (.14, .52, .40, .80, '#F3CF96'), (.50, .46, .70, .74, '#BFD9EE'), (.75, .44, .88, .82, '#9CC8EE')):
            v.rect(w * x0, h * y0, w * x1, h * y1, c, 5)
        v.line([(0, h * .44), (w, h * .42)], '#FFFDF4', 6); v.line([(w * .45, h * .1), (w * .45, h * .9)], '#FFFDF4', 6); v.text(w * .5, h * .92, '镜原市手绘地图', 'kai', h * .07, '#6B3A30'); icon(v, 'heart', w * .60, h * .58, h * .05); v.text(w * .60, h * .67, '本店', 'kai', h * .055, '#6B3A30')


def _label(v, t, s, c=RD):
    w, h = v.w, v.h
    v.fill('#FFFAEC'); v.rect(0, 0, w * .035, h, c); v.text(w * .10, h * .34, t, 'serifb', h * .36, '#4B2E27', 'lm', maxw=w * .84); v.text(w * .10, h * .74, s, 'sans', h * .24, c, 'lm', maxw=w * .84)


def _pop(v, t, s, c):
    w, h = v.w, v.h
    v.fill(c); v.rect(5, 5, w - 5, h - 5, '#FFFDF4', 8); v.text(w / 2, h * .38, t, 'black', h * .34, c, maxw=w * .82); v.text(w / 2, h * .74, s, 'kai', h * .17, '#4B342B', maxw=w * .84)


def _rug(v):
    w, h = v.w, v.h
    v.fill('#F3E3C4'); v.rect(10, 10, w - 10, h - 10, '#7E3B45'); v.rect(26, 26, w - 26, h - 26, '#F3E3C4'); v.rect(31, 31, w - 31, h - 31, '#8F4751'); v.rect(66, 66, w - 66, h - 66, '#F3E3C4'); v.rect(70, 70, w - 70, h - 70, '#6E313C')
    for i in range(15):
        x = 48 + (w - 96) * i / 14
        for y in (48, h - 48):
            v.poly([(x - 9, y), (x, y - 9), (x + 9, y), (x, y + 9)], '#F0C878' if i % 2 else '#F3E3C4')
    for i in range(1, 9):
        y = 48 + (h - 96) * i / 9
        for x in (48, w - 48):
            v.poly([(x - 9, y), (x, y - 9), (x + 9, y), (x, y + 9)], '#F0C878' if i % 2 else '#F3E3C4')
    for i in range(9):
        for j in range(5):
            v.star(110 + (w - 220) * i / 8, 104 + (h - 208) * j / 4, 8, '#95525B', 4, .3)
    v.ell(w / 2, h / 2, w * .25, h * .27, '#F3E3C4'); v.ell(w / 2, h / 2, w * .235, h * .25, '#8F4751'); icon(v, 'book', w / 2, h / 2, h * .17, '#F0C878')


def _clock(v):
    w = v.w
    c = w / 2
    v.fill('#FFF8E6'); rom = ('XII', 'III', 'VI', 'IX')
    for i in range(12):
        a = math.tau * i / 12
        if i % 3: v.line([(c + c * .74 * math.sin(a), c - c * .74 * math.cos(a)), (c + c * .88 * math.sin(a), c - c * .88 * math.cos(a))], '#5B382E', 3)
        else: v.text(c + c * .76 * math.sin(a), c - c * .76 * math.cos(a), rom[i // 3], 'serifb', c * .24, '#5B382E')
    v.text(c, c * 1.38, '断章', 'serif', c * .15, RD)


def _cash(v):
    w, h = v.w, v.h
    v.fill('#3A2A2C'); v.rect(5, 5, w - 5, h - 5, '#FFF3CF', 4); v.text(w / 2, h * .52, '1,200', 'serifb', h * .62, '#7E2C41')


def art(R):
    SH = '#C2A8C4'
    R.mat('paint', shade='#D8C6CF', tex='shop_pal.png'); R.mat('wood', shade='#C4A6BE', tex='bookshop_wood.png', tile=(1.7, .85), edge='walnutl')
    R.mat('oak', shade='#CDB2C4', tex='bookshop_oak.png', tile=(1.7, .85), edge='oakl')
    R.mat('floor', 'ground', shade='#BDA2C2', tex='bookshop_floor.png', tile=(2.6, 1.3)); R.mat('goods', shade='#D3C1D6', tex='bookshop_goods.png'); R.mat('sign', 'sign', shade='#CDB9D2', tex='bookshop_sign.png', night=.9)
    R.mat('lamp', 'lamp', shade='#FFFFFF', tex='shop_pal.png', night=1.8); R.mat('glass', 'glass', color='#FFF4DC', shade='#E8D8E4', alpha=.13); R.mat('sky', color='#FFF6EA', shade='#FFF6EA', tex='shop_sky.png', night=0)
    R.mat('pave', 'ground', shade=SH, tex='shop_pave.png', tile=1.2); R.mat('wall', color='#FFFFFF', shade='#E3D3E0', tex='bookshop_wall.png', tile=(1.6, H))
    g = R.atlas('goods', 2048)
    for i, s in enumerate(BOOKS): g.add(f's{i}', (50, 44, 56, 47)[i % 4], 250, _spine, s, i)
    for i in COVERS: g.add(f'c{i}', 150, 212, _cover, i)
    for i, (ix, old) in enumerate(((WARM, 0), (COOL, 0), (PALE, 0), (GREEN, 0), (WARM + PALE, 0), (COOL + GREEN, 0), (WARM + COOL, 1), (PALE + GREEN, 1))): g.add(f'r{i}', 620, 128, _strip, 40 + i, ix, bool(old))
    g.add('pages', 120, 192, _pages); g.add('rug', 700, 440, _rug)
    for i, (a, b_, c) in enumerate((('雨停了，', '句子还没停。', '#5C8FBF'), ('此处删去', '四百字。', RD), ('她推开门，', '然后——', GN), ('未完，', '待续。', '#D9883A'), ('你好，世界。', '', '#6C4C91'), ('那天之后，', '再没有然后。', '#2F8F8C'))):
        g.add(f'q{i}', 170, 212, _quote, a, b_, c)
    for k in ('club', 'prize', 'quiet'): g.add('po_' + k, 230, 330, _poster, k)
    g.add('po_map', 420, 270, _poster, 'map')
    for k, t, s in (('w1', '文库本', '轻，适合单手'), ('w2', '精装书', '35,000 token'), ('w3', '辞典', '90,000 token'), ('w4', '百科全书', '200,000 token · 请双手'), ('g1', '便签本', '1,200 token'), ('g2', '黄铜书签', '1,500 token'), ('g3', '皮面日程本', '4,500 token'), ('cat', '店长 咕噜', '睡觉中，请勿翻页'), ('half', '读到一半，也算缘分', '结账请按铃'), ('guest', '读者留言本', '写半句也行')):
        g.add(k, 230, 84, _label, t, s, RD if k[0] != 'g' else GN)
    for k, t, s, c in (('p_new', '新书', '刚拆的箱', '#E8604C'), ('p_rec', '店长推荐', '用爪子选的', '#3F6B54'), ('p_top', '本周最佳', '借走别忘了还', '#D9883A')): g.add(k, 190, 130, _pop, t, s, c)
    g.add('mat', 420, 230, lambda v: (v.fill('#5A4036'), v.rect(10, 10, 410, 220, None, 8, line='#D9A85A', lw=4), v.text(210, 96, '请 进', 'serifb', 78, '#FBF1DC'), v.text(210, 176, '把没读完的也带来', 'kai', 30, '#E9CF9A')))
    for i, (c, a) in enumerate((('#C94F4F', '#FFE7B0'), ('#2F5D4A', '#F0C878'), ('#2D3B6B', '#E8C98A'))):
        g.add(f'big{i}', 200, 280, lambda v, c=c, a=a, i=i: (v.grad(0, 0, 200, 280, [(0, lt(c, .1)), (1, dk(c, .15))]), v.rect(12, 12, 188, 268, None, 8, line=a, lw=4), v.rect(20, 20, 180, 260, None, 5, line=a, lw=1.6), v.text(100, 86, ('精装书', '辞典', '百科全书')[i], 'serifb', (44, 58, 38)[i], a), v.star(100, 170, 36, a, 8, .55), v.circ(100, 170, 13, c), v.text(100, 238, ('第三版', '收字八万', '全一百卷 · 第一卷')[i], 'serif', 18, a)))
    s = R.atlas('sign', 2048, 1024)
    s.add('brand', 1500, 300, _brand); s.add('used', 520, 190, lambda v: (v.fill('#F3E3BE'), v.rect(7, 7, 513, 183, None, 8, line='#6B3A30', lw=4), v.text(150, 92, '旧书', 'serifb', 104, '#6B3A30'), v.text(376, 66, '一律 500 token', 'black', 36, RD, maxw=230), v.text(376, 126, '翻到哪页算哪页', 'kai', 29, '#6B3A30')))
    for k, t, en in (('sec1', '小说', 'NOVEL'), ('sec2', '诗', 'POETRY'), ('sec3', '散文', 'ESSAY'), ('sec4', '科学', 'SCIENCE'), ('sec5', '旅行', 'TRAVEL'), ('sec6', '绘本', 'PICTURE')): s.add(k, 300, 84, _section, t, en)
    s.add('ref', 760, 96, lambda v: (v.fill('#4B2E27'), v.rect(5, 5, 755, 91, None, 6, line=GD, lw=3), v.text(210, 48, '镇店重器', 'serifb', 52, '#FFE7B0'), v.text(545, 50, '工具书：沉，但可靠', 'kai', 34, GD)))
    s.add('chalk', 400, 440, _chalk); s.add('aboard', 300, 430, _aboard); s.add('clock', 200, 200, _clock); s.add('cash', 130, 60, _cash)
    s.add('up', 300, 84, _section, '夹层', 'READING ↑'); s.add('exit', 300, 100, lambda v: (v.fill('#2F7A57'), v.text(150, 40, '安全出口', 'black', 42, '#FFFFFF'), v.text(150, 78, 'EXIT', 'black', 24, '#E3F5EA')))


def textures():
    tile_wood(TEX / 'bookshop_wood.png', '#7C4E3A', 1024, 512, 7, 64, .9); tile_wood(TEX / 'bookshop_oak.png', '#C9955F', 1024, 512, 9, 60, .7)
    tile_planks(TEX / 'bookshop_floor.png', '#B9825A', 1024, 512, 8, 11, .13, '#7A4C3A', 2)
    w, h = 256, 1024
    v = Cv(w, h, CR)
    y = lambda z: h * (1 - z / H)
    v.grad(0, 0, w, h, [(0, '#FFF9EA'), (.6, '#FCF2DD'), (1, '#F7E8CC')])
    for i in range(4):                       # 壁纸：断开的竖线，像没写完的句子
        x = w * (i + .5) / 4
        for k in range(22):
            q = 1.35 + k * .235 + (i % 2) * .11
            if q < H - .15: v.rect(x - 1.1, y(q + .13), x + 1.1, y(q), '#EBD6B4')
            if q < H - .15: v.circ(x, y(q + .185), 1.6, '#E2B9A0')
    v.rect(0, y(1.20), w, y(1.12), '#6B4334'); v.rect(0, y(1.20), w, y(1.185), '#9A6A4C'); v.rect(0, y(1.12), w, h, '#85543F')
    for i in range(2):
        x = w * i / 2
        v.rect(x + 14, y(1.04), x + w / 2 - 14, y(.20), '#6B4334', 4); v.rect(x + 18, y(1.03), x + w / 2 - 18, y(.22), '#94614A', 3); v.rect(x + 26, y(.98), x + w / 2 - 26, y(.27), '#85543F', 3)
    save_png(v.done(CR).convert('RGB'), TEX / 'bookshop_wall.png')


# ================================================================ 书的几何
POOL = {i: (f'@s{i}', None, (.040, .034, .046, .030)[i % 4], (.195, .172, .215, .188, .205)[i % 5], (.135, .11, .15, .13, .14)[i % 5]) for i in range(len(BOOKS))}
SIDE = ['red', 'skyd', 'navy', 'dblue', 'ivory', 'moss', 'olive', 'leafl', 'orange', 'pink', 'dustyblue', 'teal', 'rice', 'brick', 'navy', 'apricot', 'forest', 'sky', 'yellowl', 'lilacl', 'violet', 'dustyblue', 'wine', 'blue', 'tan', 'hotpink', 'plum', 'lgrey', 'redwood', 'gold']


def one(b, i, x, y, z, h, w=None, dep=None):
    """单独一本竖着的书。"""
    r, _, tw, _, d = POOL[i]
    b.box(x, y, z, x + (w or tw), y + (dep or d), z + h, SIDE[i], skip='nb', south=r, top='paper')


def row(b, x0, x1, y, z, hmax, pool, rng, tops=True, gapp=.16):
    """一格书：成组站着，偶尔横着摞一摞、斜靠一本或留一点空。"""
    x = x0 + rng.uniform(0, .015)
    while x1 - x > .035:
        k = rng.random()
        if k < .09 and x1 - x > .24:                                   # 横放
            w, zz = .20, z
            for _ in range(rng.randint(3, 6)):
                i = rng.choice(pool); t = POOL[i][2]
                if zz + t > z + hmax * .95: break
                u = w * rng.uniform(.88, 1.)
                b.face(((x, y + .01, zz), (x + u, y + .01, zz), (x + u, y + .01, zz + t), (x, y + .01, zz + t)), POOL[i][0], uv=((0, 1), (0, 0), (1, 0), (1, 1)))
                b.face(((x, y + .01, zz + t), (x + u, y + .01, zz + t), (x + u, y + .15, zz + t), (x, y + .15, zz + t)), SIDE[i], t=(.9,) * 4)
                b.face(((x + u, y + .01, zz), (x + u, y + .15, zz), (x + u, y + .15, zz + t), (x + u, y + .01, zz + t)), 'paper', t=(.3, .3, .8, .8)); b.face(((x, y + .15, zz), (x, y + .01, zz), (x, y + .01, zz + t), (x, y + .15, zz + t)), 'paper', t=(.3, .3, .8, .8))
                zz += t + .0005
            x += w + rng.uniform(.012, .03); continue
        if k < .09 + gapp * .4:
            x += rng.uniform(.02, .06); continue
        g, yy, ser = [], y + rng.uniform(0, .016), rng.random() < .2
        base = rng.choice(pool)
        for _ in range(rng.randint(4, 10)):
            i = base if ser else rng.choice(pool)
            w, hh = POOL[i][2] * rng.uniform(.88, 1.08), min(hmax * .95, POOL[i][3] * (1 if ser else rng.uniform(.95, 1.05)))
            if x + w > x1: break
            g.append((x, w, hh, i)); x += w
        if not g: break
        pv = 0
        for q, (a, w, hh, i) in enumerate(g):
            nx, d, c = g[q + 1][2] if q + 1 < len(g) else 0, POOL[i][4], a + w
            b.face(((a, yy, z), (c, yy, z), (c, yy, z + hh), (a, yy, z + hh)), POOL[i][0])
            if tops: b.face(((a, yy, z + hh), (c, yy, z + hh), (c, yy + d, z + hh), (a, yy + d, z + hh)), 'paper', t=(.9, .9, .5, .5))
            if pv < hh - .004: b.face(((a, yy + d, z + pv), (a, yy, z + pv), (a, yy, z + hh), (a, yy + d, z + hh)), SIDE[i], t=(.2, .2, .8, .8))
            if nx < hh - .004: b.face(((c, yy, z + nx), (c, yy + d, z + nx), (c, yy + d, z + hh), (c, yy, z + hh)), SIDE[i], t=(.2, .2, .8, .8))
            pv = hh
        if rng.random() < .3 and x1 - x > .10:                         # 斜靠
            i = rng.choice(pool); hh = min(hmax * .9, POOL[i][3])
            with b.at(x + hh * .2, yy, z, ry=-11.5):
                one(b, i, 0, 0, 0, hh * .98)
            x += hh * .2 + POOL[i][2] + .008
        else:
            x += rng.uniform(.002, .014)


def strips(b, x0, x1, y, z, h, rng, ks=(0, 1, 2, 3, 4, 5)):
    n = max(1, round((x1 - x0) / .56))
    for i in range(n):
        a, c, dy = x0 + (x1 - x0) * i / n, x0 + (x1 - x0) * (i + 1) / n, rng.uniform(0, .02)
        u = rng.uniform(0, 1 - min(.98, (c - a) / h * 128 / 620)) if (c - a) / h * 128 / 620 < 1 else 0
        b.sheet(a, z, c, z + h, y + dy, b.sub('@r%d' % rng.choice(ks), u, 0, min(1, u + (c - a) / h * 128 / 620), 1))


def standing(b, i, w=.128, h=.182, th=.022, lean=12):
    """封面朝外立着的一本，靠在小铜架上。"""
    i = i if i in COVERS else COVERS[i % len(COVERS)]
    with b.at(rx=-lean):
        b.box(-w / 2, 0, .012, w / 2, th, .012 + h, 'paper', skip='b', south=f'@c{i}', west=SIDE[i], north=SIDE[i])
        b.box(-w * .315, -.021, .006, w * .315, .0, .014, 'brass', skip='ns'); b.box(-w * .32, -.026, .004, w * .32, -.02, .026, 'brass')


def case(b, x0, x1, zs, top, d, bays, rng, pools, real, ks=(0, 1, 2, 3, 4, 5), base=.12, cap=.12, deco=None, wood='#wood', tops_to=9., back='walnut'):
    """靠墙书柜，朝 -Y，墙在 y=0。zs 每层层板高；real 是用真书的层号；deco[(列, 层)] 换成摆件。"""
    deco = deco or {}
    z0 = zs[0] - base
    b.box(x0 + .012, -d + .02, z0, x1 - .012, 0, zs[0] - .03, wood, skip='nbwe')
    b.face(((x0, -.012, z0), (x1, -.012, z0), (x1, -.012, top), (x0, -.012, top)), back, t=(.3, .3, .8, .8), k=-.70)
    xs = [x0 + (x1 - x0) * i / bays for i in range(bays + 1)]
    for i, x in enumerate(xs):
        a = min(max(x - .022, x0), x1 - .044)
        b.box(a, -d, z0, a + .044, 0, top, wood, .006, skip='nbt')
    for j, z in enumerate(zs):
        for i in range(bays):
            a, c = xs[i] + (.044 if i == 0 else .022), xs[i + 1] - (.044 if i == bays - 1 else .022)
            b.box(a, -d + .012, z - .03, c, -.01, z, wood, .005 if j in real and z < 2.4 or z > MZ and j in real else 0, skip='nwe')
            hh = (zs[j + 1] - .03 if j + 1 < len(zs) else top) - z
            fn = deco.get((i, j))
            if fn == '-':
                continue
            if fn:
                fn(b, a, c, z, -d + .04)
            elif j in real:
                row(b, a + .004, c - .004, -d + .045, z, hh, pools[(i + j // 2) % len(pools)], rng, z < tops_to)
            else:
                strips(b, a, c, -d + .06, z, min(hh - .012, .27), rng, ks)
    if cap:
        b.box(x0 - .02, -d - .03, top, x1 + .02, 0, top + cap * .45, wood, .012); b.box(x0 - .04, -d - .055, top + cap * .45, x1 + .04, 0, top + cap, wood, .014)


# 书格里的摆件
def d_faces(*ix):
    def f(b, a, c, z, y):
        for k, i in enumerate(ix):
            with b.at(a + (c - a) * (k + .5) / len(ix), y + .05, z, rz=b.rng.uniform(-3, 3)):
                standing(b, i, .14, .20)
    return f


def d_globe(b, a, c, z, y):
    x = (a + c) / 2 - .22
    with b.at(x, y + .12, z):
        b.lathe([(.055, 0), (.055, .012), (.012, .03), (.01, .06)], 'brass', 12)
        with b.at(z=.145, ry=20):
            b.ball(0, 0, 0, .078, 'skyd', 12, 8); b.torus(.092, .005, 'brass', 18, 4, 0, 360)
        for q in range(5):
            b.ball(.052 * math.cos(q * 1.9), .052 * math.sin(q * 1.9), .125 + .02 * (q % 3), .034, 'leafl', 6, 4)
    row(b, x + .16, c - .01, y, z, .26, WARM, b.rng)


def d_plant(b, a, c, z, y):
    row(b, a + .005, a + (c - a) * .55, y, z, .26, GREEN, b.rng)
    P.plant(b, a + (c - a) * .78, y + .12, z, .27, 'offwhite', .09, .055, 8, stems=False)


def d_box(b, a, c, z, y):
    w = (c - a) / 3.2
    for i in range(3):
        x = a + .015 + i * (w + .012)
        b.box(x, y, z, x + w, y + .24, z + .22, ('canvas', 'dustyblue', 'canvas')[i], .008, skip='nb', south=None); b.box(x + w * .28, y - .004, z + .11, x + w * .72, y, z + .17, 'paper', skip='n')
        with b.at(x + w / 2, y, z + .055, rx=90):
            b.torus(.014, .004, 'brass', 10, 4)


def d_cat(b, a, c, z, y):
    row(b, a + .005, a + (c - a) * .5, y, z, .26, COOL, b.rng)
    with b.at(a + (c - a) * .76, y + .1, z, rz=20):
        b.ball(0, .02, .055, .055, 'rice', 10, 7, sz=1.05); b.ball(0, -.012, .125, .042, 'rice', 10, 7)
        for s in (-1, 1):
            with b.at(s * .024, -.008, .155):
                b.cyl(0, 0, 0, .026, .014, 'rice', False, 4, r1=.001)
            b.ball(s * .014, -.050, .13, .005, 'ink', 5, 3)
        b.tube([(.045, .05, .015), (.075, .02, .012), (.07, -.03, .014)], .011, 'rice', 6)


# ================================================================ 房间各部分
def west_shelf(b, R, rng):
    zs = [.14, .52, .86, 1.20, 1.53, 1.86, 2.19, 2.52, 2.85, 3.19, 3.53, 3.87, 4.21, 4.55, 4.89, 5.23, 5.57]
    with b.at(X0, 0, 0, rz=90), b.tag('西墙大书柜'):
        dc = {(0, 3): d_faces(2, 3), (3, 4): d_faces(15, 25, 9), (1, 5): d_globe, (4, 2): d_plant, (2, 1): d_box, (2, 4): d_cat, (4, 5): d_faces(0, 11), (1, 2): d_faces(16, 5, 17)}
        case(b, .2, 6.0, zs, 5.91, .34, 5, rng, [WARM, PALE, COOL, GREEN, COOL + WARM], set(range(0, 7)), cap=.26, deco=dc)
        for i in range(5):
            x = .2 + 1.16 * (i + .5)
            b.box(x - .25, -.372, 2.655, x + .25, -.344, 2.795, 'walnutd', .006); b.sheet(x - .243, 2.662, x + .243, 2.788, -.3745, f'@sec{i + 1}')
        # 铜轨道
        b.tube([(.22, -.43, 2.94), (5.98, -.43, 2.94)], .016, 'brass', 8)
        for i in range(6):
            x = .24 + 5.72 * i / 5
            b.tube([(x, -.34, 2.90), (x, -.40, 2.90), (x, -.43, 2.93)], .009, 'brass', 5, caps=False); b.box(x - .02, -.352, 2.87, x + .02, -.34, 2.93, 'brass', .003, skip='n')
    # 滑梯：上端挂在轨道上，下端有轮子
    yy, xb, xt = 2.55, X0 + .98, X0 + .47
    with b.obj('A_ladder', (xb, yy, 0)), b.tag('滑梯'):
        for s in (-1, 1):
            y = yy + s * .21
            b.tube([(xb, y, .07), (xt, y, 3.12)], .024, 'walnutl', 8); b.tube([(xt + .02, y, 2.99), (xt - .02, y, 3.01), (xt - .055, y, 2.965), (xt - .03, y, 2.915)], .009, 'brass', 5)
            with b.at(xb, y - .015, .045, rx=-90):
                b.cyl(0, 0, 0, .03, .045, 'brass', n=12, bottom=True)
        for i in range(10):
            t = .09 + i * .092
            b.box(xb + (xt - xb) * t - .045, yy - .2, .07 + 3.05 * t - .012, xb + (xt - xb) * t + .035, yy + .2, .07 + 3.05 * t + .012, '#oak', .004)
    R.col(xt - .06, yy - .25, 0, xb + .03, yy + .25, 3.0, 'C_A_ladder')
    R.col(X0, .12, 0, X0 + .37, YM, H)


def stairs(b, R, rng):
    with b.tag('楼梯'):
        for i in range(SN - 1):
            y, z = SY + i * SG, (i + 1) * SR
            b.box(SX - .03, y - .03, z - .038, X1, y + SG, z, '#oak', .008, skip='e'); b.face(((SX, y, z - SR), (X1, y, z - SR), (X1, y, z - .038), (SX, y, z - .038)), 'cream', t=(.2, .2, .9, .9))
        b.face(((SX, YE, MZ - SR), (X1, YE, MZ - SR), (X1, YE, MZ - .035), (SX, YE, MZ - .035)), 'cream', t=(.2, .2, .9, .9)); b.box(SX, YE - .03, MZ - .038, X1, YE + .08, MZ + .003, '#oak', .008, skip='ebn')
        # 西侧：梯板下面做成一格格书架，朝西
        n0 = 4
        for i in range(SN - 1):
            y, z = SY + i * SG, (i + 1) * SR - .038
            bay = (i - n0) // 2
            lo = 0 if i < n0 else (n0 + bay * 2 + 1) * SR - .10
            b.face(((SX, y + SG, lo), (SX, y, lo), (SX, y, z), (SX, y + SG, z)), '#wood')
        with b.at(SX, 0, 0, rz=-90):
            for bay in range(7):
                y0 = SY + (n0 + bay * 2) * SG
                a, c, top = -(y0 + 2 * SG), -y0, (n0 + bay * 2 + 1) * SR - .10
                b.box(a, .30, 0, c, .31, top, 'walnut', skip='nbtwe', k=-.70); b.box(a, 0, 0, c, .3, .08, '#wood', skip='nbwe')
                for x, sk in ((a, 'w'), (c - .03, 'e')):
                    b.box(x, 0, .08, x + .03, .3, top, '#wood', .004, skip='nbt' + sk)
                b.face(((a, .3, top), (c, .3, top), (c, 0, top), (a, 0, top)), 'walnutd', t=(.3,) * 4)
                nr = max(1, int((top - .06) / .33))
                pitch = (top - .08) / nr
                for j in range(nr):
                    z = .08 + pitch * j
                    if j: b.box(a + .03, .008, z - .024, c - .03, .3, z, '#wood', .004, skip='nwe')
                    if (bay, j) in ((2, 1), (4, 2), (5, 1), (6, 3)):
                        d_faces(*((9, 12), (3, 11), (15, 0), (17, 20))[(bay + j) % 4])(b, a + .03, c - .03, z, .03)
                    else:
                        row(b, a + .034, c - .034, .045, z, pitch - .03, (PALE, WARM, GREEN, COOL)[(bay + j) % 4], rng, z < 1.7)
            b.box(-(SY + 13.1 * SG), -.048, 1.52 + .42, -(SY + 11.4 * SG), -.002, 2.075, 'walnutd', .006, skip='n'); b.sheet(-(SY + 13.08 * SG), 1.945, -(SY + 11.42 * SG), 2.07, -.0505, '@sec6')
        # 扶手、栏杆柱
        x = SX + .05
        ln = lambda y, up: (x, y, up + SR + (y - SY) / SG * SR)
        b.tube([ln(SY - .02, .88), ln(YM + .03, .88)], .032, 'walnut', 8, flat=.8)
        for i in range(SN - 1):
            for q in (.25, .75):
                y = SY + (i + q) * SG
                if y > YM - .04: continue
                b.box(x - .011, y - .011, (i + 1) * SR, x + .011, y + .011, SR + (y - SY) / SG * SR + .87, 'cream', skip='tb')
        zc = (int((YM + .05 - SY) / SG) + 1) * SR - .1          # 转角柱落在的那一级
        for x, y, z0, h in ((x + .004, SY - .03, 0, 1.18), (SX, YM + .05, zc, MZ + 1.04 - zc), (SX, YE - .01, MZ - .06, 1.10)):
            b.box(x - .05, y - .05, z0, x + .05, y + .05, z0 + h, 'walnut', .012, skip='' if z0 else 'b'); b.box(x - .06, y - .06, z0 + h, x + .06, y + .06, z0 + h + .025, 'walnutl', .006, skip='b'); b.ball(x, y, z0 + h + .075, .055, 'brass', 12, 7)
        # 夹层凹口西边：封边梁和一段平栏杆，和楼梯扶手在转角柱上接住
        b.box(SX - .08, YM + .03, MZ - .22, SX - .001, YE, MZ + .03, '#wood', .008, skip='ns'); b.box(SX - .10, YM + .06, MZ + .03, SX + .012, YE, MZ + .055, 'walnutl', .008, skip='ns')
        b.box(SX - .035, YM + .09, MZ + .95, SX + .035, YE - .05, MZ + 1.0, 'walnut', .014, skip='ns'); b.box(SX - .02, YM + .09, MZ + .12, SX + .02, YE - .05, MZ + .15, 'walnut', .005, skip='nsb')
        for i in range(6): y = YM + .165 + i * .108; b.box(SX - .011, y - .011, MZ + .15, SX + .011, y + .011, MZ + .95, 'cream', skip='tb')
        # 楼梯北端背面：护墙板、地图
        with b.at(0, YE + .002, 0, rz=180):
            b.sheet(-X1, 0, -SX, 1.12, 0, '#wood'); b.sheet(-X1, 1.12, -SX, MZ - .1, 0, 'cream'); b.box(-X1, -.03, 1.09, -SX, 0, 1.15, 'walnutl', .008, skip='n'); b.box(-X1 + .1, -.012, .2, -SX - .1, 0, .98, 'walnut', .01, skip='n')
            P.frame(b, -4.9, 2.0, .94, .62, 0, '@po_map', 'walnut', .03, .035)
        # 东墙一路往上的句子
        with b.at(X1, 0, 0, rz=-90):
            for i in range(6):
                y = SY + .55 + i * .86
                P.frame(b, -y, 1.62 + (y - SY) / SG * SR, .42, .54, 0, f'@q{i}', ('walnut', 'brass', 'walnutd')[i % 3], .025, .03)
            for y in (SY + .12, SY + 2.70, SY + 5.0):
                z = 2.02 + (y - SY) / SG * SR
                b.box(-y - .035, -.02, z - .1, -y + .035, 0, z + .1, 'brass', .006, skip='n'); b.tube([(-y, -.01, z), (-y, -.09, z - .03), (-y, -.11, z + .02)], .009, 'brass', 6, caps=False)
                with b.at(-y, -.11, z + .02):
                    b.lathe([(.03, 0), (.055, .03), (.075, .13)], 'cream', 12); b.lathe([(.075, .13), (.05, .03), (0, .025)], '!warmglow', 12)
    R.colprism([(SX, SY - SG), (X1, SY - SG), (X1, YE), (SX, YE)], 0, [0, 0, MZ, MZ])
    zr = 1.15 + (YM - SY) / SG * SR
    R.colprism([(SX, SY - .09), (SX + .1, SY - .09), (SX + .1, YM), (SX, YM)], 0, [1.15, 1.15, zr, zr]); R.col(SX - .05, YM, zr - 1.4, SX + .05, YE + .04, MZ + 1.1)


def mezzanine(b, R, rng):
    with b.tag('夹层'):
        b.plane((0, 0, MZ), (1, 0, 0), (0, 1, 0), b.steps(X0, X1, .6), b.steps(YM, D, .5), '#floor', holes=[(SX, X1, YM, YE)])
        b.plane((0, 0, MZ - .1), (1, 0, 0), (0, -1, 0), b.steps(X0, X1, .7), [-v for v in b.steps(YM, D, .6)], 'cream', holes=[(SX, X1, -YE, -YM)])
        for x in (-4.4, -3.0, -1.6, -.2, 1.2, 2.6, 4.0):
            b.box(x - .06, YM + .02, MZ - .18, x + .06, D, MZ - .1, '#wood', .008, skip='tns')
        b.box(X0, YM - .03, MZ - .2, SX, YM + .03, MZ + .03, '#wood', .012, skip='w'); b.box(X0, YM - .045, MZ + .03, SX + .02, YM + .06, MZ + .055, 'walnutl', .008, skip='w'); b.box(X0, YM - .036, MZ - .12, SX, YM - .03, MZ - .10, 'brass', skip='nwe')
        # 栏杆
        yb = YM + .05
        b.box(X0, yb - .035, MZ + .95, SX, yb + .035, MZ + 1.0, 'walnut', .014, skip='w'); b.box(X0, yb - .02, MZ + .12, SX, yb + .02, MZ + .15, 'walnut', .005, skip='w')
        n = 64
        for i in range(n):
            x = X0 + .06 + (SX - X0 - .1) * i / (n - 1)
            if any(abs(x - q) < .07 for q in (-3.55, -1.62, 2.22)): continue
            b.box(x - .011, yb - .011, MZ + .15, x + .011, yb + .011, MZ + .95, 'cream', skip='tb')
        for x in (-3.55, -1.62, 2.22):
            b.box(x - .05, yb - .05, MZ + .055, x + .05, yb + .05, MZ + 1.04, 'walnut', .012, skip='b'); b.ball(x, yb, MZ + 1.09, .05, 'brass', 10, 6)
        # 立柱
        for x in (-1.62, 2.22):
            b.box(x - .085, YM + .06, 0, x + .085, YM + .23, MZ - .1, '#wood', .015, skip='tb'); b.box(x - .11, YM + .035, 0, x + .11, YM + .255, .14, 'walnutd', .012, skip='b'); b.box(x - .115, YM + .03, MZ - .27, x + .115, YM + .26, MZ - .1, 'walnutl', .015, skip='t'); b.box(x - .1, YM + .045, 1.16, x + .1, YM + .245, 1.2, 'brass', .005)
        # 招牌
        b.box(-1.52, YM - .16, MZ + .16, 2.12, YM - .10, MZ + .16 + .756, 'walnutd', .02); b.sheet(-1.49, MZ + .185, 2.09, MZ + .185 + .706, YM - .1625, '@brand')
        for x in (-1.2, 1.8):
            b.tube([(x, YM - .13, MZ + .9), (x, YM - .13, MZ + 1.03), (x, YM + .05, MZ + 1.03)], .01, 'brass', 5, caps=False)
        for x in (-.95, .3, 1.55):   # 招牌灯
            b.tube([(x, YM - .10, MZ + .90), (x, YM - .16, MZ + 1.02), (x, YM - .40, MZ + 1.05)], .009, 'brass', 5, caps=False)
            with b.at(x, YM - .42, MZ + 1.0, rx=-30):
                b.lathe([(0, .055), (.05, .04), (.075, -.02), (.08, -.02), (.055, .055), (.015, .08), (0, .08)], None, 12, skins=['!warmglow', 'warmglow', 'brass', 'brass', 'brass', 'brass'])
    R.col(X0, YM, MZ - .2, SX, D, MZ); R.col(SX, YE, MZ - .2, X1, D, MZ); R.col(X0, YM, MZ, SX, YM + .1, MZ + 1.1)
    for x in (-1.62, 2.22):
        R.col(x - .11, YM + .03, 0, x + .11, YM + .26, MZ - .1)


def upstairs(b, R, rng):
    zs = [MZ + v for v in (.12, .50, .84, 1.18, 1.52, 1.86, 2.20, 2.52)]
    with b.tag('夹层书柜'):
        for a, c, dc in ((-5.46, -1.42, {(3, 3): d_faces(5, 7), (1, 2): d_plant, (0, 3): d_faces(1, 26), (2, 0): d_box}), (1.42, 5.46, {(0, 2): d_faces(6, 16), (2, 3): d_globe, (3, 1): d_faces(3, 29), (1, 0): d_box})):
            with b.at(0, D, 0):
                case(b, a, c, zs, MZ + 2.84, .30, 4, rng, [COOL, PALE, WARM, GREEN], {1, 2, 3, 4}, cap=.2, deco=dc, tops_to=MZ + 1.7)
                R.col(a, D - .33, MZ, c, D, H)
    with b.tag('圆窗'), b.at(0, D, MZ + 1.95):
        r = .86
        b.face([(p[0], .14, p[1]) for p in b.ngon(0, 0, r + .1, 24)], b.sub('%sky', .127, .49, .361, .96), uv=[(.5 + p[0] / 2, .5 + p[1] / 2) for p in b.ngon(0, 0, 1, 24)])
        with b.at(rx=90):
            b.lathe([(r, .0), (r, -.14)], 'cream', 28)          # 洞壁，朝里
        P.arch_ring(b, r - .02, .11, .05, 'walnut', 32); P.arch_ring(b, r - .045, .025, .035, 'brass', 32)
        for q in (-.34, .34):
            hh = math.sqrt(r * r - q * q)
            b.box(q - .016, .0, -hh, q + .016, .03, hh, 'walnut', skip='ntb'); b.box(-hh, .001, q - .016, hh, .031, q + .016, 'walnut', skip='nwe')
        # 墙面补角：方洞到圆洞
        s, n = .95, 32
        for i in range(n):
            a0, a1 = math.tau * i / n, math.tau * (i + 1) / n
            f = lambda a: (s * math.cos(a) / max(abs(math.cos(a)), abs(math.sin(a))), s * math.sin(a) / max(abs(math.cos(a)), abs(math.sin(a))))
            p0, p1 = f(a0), f(a1)
            b.face(((r * math.cos(a0), 0, r * math.sin(a0)), (r * math.cos(a1), 0, r * math.sin(a1)), (p1[0], 0, p1[1]), (p0[0], 0, p0[1]))[::-1], 'cream', t=(.8,) * 4)
        b.box(-1.0, -.12, -1.06, 1.0, 0, -1.02, '#oak', .01, skip='n')
        for x, k in ((-.62, 5), (-.5, 11), (-.38, 2)):
            with b.at(x, -.07, -1.02, rz=4): one(b, k, 0, 0, 0, .18)
        P.plant(b, .55, -.05, -1.02, .3, 'dustyblue', .1, .05, 9)
    with b.tag('夹层读书角'), b.at(0, 0, MZ):
        P.rug(b, 0, 7.45, 2.5, None, 'dustyblue', edge='cream', n=28)
        b.prism(b.ngon(0, 7.45, 1.1, 28), .012, .015, 'cream', smooth=50); b.prism(b.ngon(0, 7.45, 1.04, 28), .015, .018, 'dustyblue', smooth=50)
        P.armchair(b, -.92, 7.86, 24, 'moss', 'walnut', 'mustard'); P.armchair(b, .92, 7.86, -24, 'brick', 'walnut', 'cream')
        P.rtable(b, 0, 7.66, .27, .50, '#oak', 'brass')
        with b.at(.06, 7.64, .5):
            for i, (k, a) in enumerate(((20, 8), (12, -6))):
                with b.at(-.08, .02, i * .022, rz=a): b.box(-.066, -.095, 0, .066, .095, .022, 'paper', skip='b', top=f'@c{k}', west=SIDE[k])
            cup(b, .09, -.05, 0)
        # 落地灯
        with b.at(-1.72, 8.2, 0):
            b.lathe([(.15, 0), (.15, .02), (.03, .04), (.012, .07), (.012, 1.46)], 'brass', 14); b.lathe([(.20, 1.38), (.13, 1.66)], 'cream', 16); b.lathe([(.125, 1.655), (.20, 1.38)], '!warmglow', 16); b.lathe([(.13, 1.66), (.125, 1.655)], 'cream', 16); b.ball(0, 0, 1.47, .04, '!warmglow', 8, 5)
            for a in (0, 120, 240): b.tube([(0, 0, 1.44), (.176 * math.cos(math.radians(a)), .176 * math.sin(math.radians(a)), 1.44)], .004, 'brass', 3, caps=False)
        # 西侧书桌：留言本
        b.box(-5.36, 6.75, .70, -4.66, 8.05, .74, '#oak', .01)
        for x in (-5.3, -4.72):
            for y in (6.82, 7.98): b.tube([(x, y, 0), (x, y, .7)], .02, 'walnut', 7, r1=.028)
        b.box(-5.34, 6.8, .58, -4.7, 8.0, .7, '#wood', .006, skip='t')
        with b.at(-4.96, 7.35, .74, rz=82):
            openbook(b, .34, .24); P.tent(b, .0, .24, 0, .26, .095, '@guest', rz=0)
        with b.at(-5.12, 7.82, .74): dlamp(b, 'forest', -50)
        with b.at(-5.15, 6.95, .74): pens(b)
        P.stool(b, -4.32, 7.35, .46, .19, 'leather', 'walnut', foot=False)
        P.plant(b, 4.95, 8.35, 0, 1.25, 'cream', .34, .19, 16); P.plant(b, -2.55, 6.42, 0, .62, 'brick', .2, .12, 12, kind='sword')
        # 楼梯口旁边的小书车
        with b.at(3.35, 6.62, 0, rz=180):
            b.box(-.41, .160, .15, .41, .176, .985, '#wood', .003)
            for z in (.18, .52, .86):
                b.box(-.42, -.17, z - .02, .42, .17, z, '#oak', .005); b.box(-.42, -.18, z, .42, -.165, z + .05, '#wood', .003, skip='b')
            for s in (-1, 1):
                b.box(s * .42 - .015, -.18, .08, s * .42 + .015, .18, 1.0, '#wood', .008)
                for q in (-.12, .12):
                    with b.at(s * .42, q, .04, ry=90): b.cyl(0, 0, -.012, .012, .04, 'ink', n=10, bottom=True)
            for z, pl in ((.18, WARM), (.52, COOL), (.86, PALE)):
                with b.at(rz=0): row(b, -.39, .39, -.15, z, .3, pl, rng)
    [R.col(x - .44, 7.42, MZ, x + .44, 8.06, MZ + .43) or R.col(x - .44, 8.04, MZ, x + .44, 8.30, MZ + .95) for x in (-.92, .92)]; R.colcyl(0, 7.66, .27, MZ, MZ + .55, 8); R.colcyl(-1.72, 8.2, .16, MZ, MZ + 1.6, 6)
    R.col(-5.4, 6.72, MZ, -4.63, 8.08, MZ + .9); R.colcyl(4.95, 8.35, .2, MZ, MZ + 1.2, 8); R.col(2.9, 6.43, MZ, 3.8, 6.81, MZ + 1.0); R.colcyl(-2.55, 6.42, .14, MZ, MZ + .6, 6)


def cup(b, x, y, z, skin='white', tea='broth'):
    with b.at(x, y, z):
        b.lathe([(.055, 0), (.066, .008), (.064, .012), (.03, .008), (0, .008)], skin, 14)
        with b.at(z=.01):
            b.lathe([(.022, 0), (.036, .03), (.040, .058), (.037, .058), (.034, .045), (0, .045)], None, 14, skins=[skin] * 4 + [tea]); b.tube([(.037, 0, .045), (.058, 0, .042), (.056, 0, .02), (.034, 0, .016)], .004, skin, 5, caps=False)


def openbook(b, w=.32, h=.23, skin='paper'):
    """摊开的书。"""
    for s in (-1, 1):
        q = [(0, .010), (.12, .024), (.35, .022), (.5, .012)]
        G = [[(s * u * w, y, z) for u, z in (q if s > 0 else q[::-1])] for y in (-h / 2, h / 2)]
        b.grid(G, skin, t=lambda i, j: .9)
        a, c = (0, s * w / 2) if s > 0 else (s * w / 2, 0)
        b.box(a, -h / 2 - .004, 0, c, h / 2 + .004, .009, 'wine', skip='b')
        for k in range(5):
            x = s * w * .25
            b.box(x - w * .16 + (k % 3) * .004, h * .34 - k * h * .14, .0243, x + w * (.16 - .05 * (k % 2)), h * .34 - k * h * .14 + .003, .0246, 'grey', skip='bnsew')
    b.box(-.004, -h / 2 - .05, .0105, .004, h / 2, .0125, 'red')


def dlamp(b, shade='brass', rz=0):
    """台灯：底座、弯杆、半圆灯罩，罩子朝 -Y。"""
    with b.at(rz=rz):
        b.lathe([(.085, 0), (.085, .012), (.07, .022), (.02, .034), (.012, .05), (.012, .26)], 'brass', 16); b.ball(0, 0, .27, .018, 'brass', 8, 5)
        b.tube([(0, 0, .26), (0, .02, .34), (0, -.02, .40), (0, -.09, .405)], .009, 'brass', 7, caps=False)
        with b.at(0, -.10, .36, ry=90):       # 横着的半圆筒灯罩
            b.lathe([(.075, -.13), (.075, .13)], shade, 10, 90, 270); b.lathe([(.068, .13), (.068, -.13)], '!warmglow', 10, 90, 270)
            for z, q in ((-.13, 1), (.13, -1)):
                b.face([(p[0], p[1], z) for p in b.ngon(0, 0, .075, 10, 90, a1=270)][::-1 if q > 0 else 1], shade, t=(.6,) * 11)
        b.tube([(.05, -.10, .425), (.05, -.10, .27)], .0025, 'brass', 4, caps=False); b.ball(.05, -.10, .265, .007, 'brass', 6, 4)


def pens(b, skin='leather'):
    b.lathe([(.036, 0), (.04, .1), (.036, .1), (.033, .02), (0, .02)], skin, 12)
    for i, c in enumerate(('navy', 'mustard', 'red', 'forest')):
        a = i * 1.7
        b.tube([(.01 * math.cos(a), .01 * math.sin(a), .02), (.03 * math.cos(a), .03 * math.sin(a), .165 + .01 * (i % 3))], .0045, c, 5)


def pile(b, i, n, rz=0, w=.13, d=.186, t=.0215):
    """新书台上一摞平放的同一本书。"""
    with b.at(rz=rz):
        side = b.sub('@pages', 0, 0, 1, min(8, n) / 8)
        b.box(-w / 2, -d / 2, 0, w / 2, d / 2, n * t, 'paper', skip='b', south=side, north=side, east=side, west=side, top=f'@c{i}')


def new_table(b, R, rng):
    with b.at(-1.15, 2.95, 0), b.tag('新书台'):
        P.rug(b, 0, 0, 3.5, 2.3, '@rug')
        b.box(-1.2, -.6, .72, 1.2, .6, .77, '#oak', .015); b.box(-1.12, -.52, .60, 1.12, .52, .72, '#wood', .008, skip='tb'); b.box(-1.05, -.45, .18, 1.05, .45, .21, '#wood', .008)
        for x in (-1.06, 1.06):
            for y in (-.46, .46):
                with b.at(x, y, 0): b.lathe([(.03, 0), (.04, .03), (.028, .08), (.034, .30), (.045, .38), (.034, .46), (.045, .56), (.045, .62)], 'walnut', 10)
        for i in range(7):                          # 下层随手摞的
            with b.at(-.85 + i * .28, (-.1, .12, 0)[i % 3], .21, rz=rng.uniform(-14, 14)): pile(b, COVERS[(i * 5) % 16], 5 + i % 4, w=.17, d=.24, t=.026)
        z = .77
        for sd in (0, 180):
            with b.at(rz=sd):
                for i in range(9):
                    k = (i * 3 + (5 if sd else 0)) % 16
                    with b.at(-1.02 + i * .255, -.46, z, rz=rng.uniform(-5, 5)): pile(b, COVERS[k], (4, 7, 3, 6, 8, 5, 3, 7, 4)[i])
                    if i % 2 == 0:
                        with b.at(-.9 + i * .225, -.245, z, rz=rng.uniform(-6, 6)): pile(b, COVERS[(k + 7) % 16], (3, 5, 2, 6, 4)[i // 2])
        b.box(-.78, -.14, z, .78, .14, z + .2, '#wood', .008, skip='b')
        for sd in (0, 180):
            with b.at(rz=sd):
                for i in range(6):
                    with b.at(-.66 + i * .264, -.09, z + .2, rz=rng.uniform(-3, 3)): standing(b, COVERS[(i * 2 + (1 if sd else 0) + 3) % 16], .15, .212)
        for x, y, n_, k, a in ((-.45, -.245, 5, 'p_new', 4), (.45, -.245, 6, 'p_rec', -5), (.45, .245, 5, 'p_top', 176)): P.tent(b, x, y, z + n_ * .0215, .17, .116, '@' + k, a)
        P.plant(b, 1.0, .0, z, .34, 'cream', .11, .065, 9)
    R.col(-2.35, 2.35, 0, .05, 3.55, 1.0)
    # 飞起来的书页：从新书台一路转到天花板
    with b.tag('飞起来的书页'):
        n = 40
        for i in range(n):
            t = i / (n - 1)
            a, r = t * 2.35 * math.tau + .4, .25 + 1.35 * t ** .8
            x, y, z = -1.15 + .9 * t + r * math.cos(a), 2.95 + .35 * t + r * math.sin(a) * .8, 1.75 + 4.05 * t + rng.uniform(-.1, .1)
            with b.at(x, y, z, rz=math.degrees(a) + rng.uniform(-30, 30), rx=rng.uniform(-55, 35), ry=rng.uniform(-25, 25)):
                w, h, q = .155, .215, rng.uniform(.015, .04)
                b.grid([[(-w / 2, 0, -h / 2), (0, -q, -h / 2 + .01), (w / 2, 0, -h / 2)], [(-w / 2, 0, h / 2), (0, -q, h / 2 - .01), (w / 2, 0, h / 2)]], ('paper', 'rice', 'cream')[i % 3], double=.002, g=.55, t=lambda i, j: .8)
                e = b.T @ Vector((0, -q, h / 2 - .008))
            b.tube([tuple(e), (e.x, e.y, H)], .0018, 'tan', 3, caps=False)        # 每页一根细线，吊在天花板上


def stationery(b, R):
    x, y = 2.35, 3.35
    with b.at(x, y, 0), b.tag('文具圆桌'):
        P.rtable(b, 0, 0, .52, .74, '#oak', 'walnut', n=26)
        b.cyl(0, 0, .74, .80, .24, 'walnut', '#wood', 20, bev=.006); b.cyl(0, 0, .80, 1.12, .012, 'brass', False, 8)
        for k in range(3):                       # 旋转架上挂铜书签
            zz = .90 + k * .1
            for i in range(6):
                a = i * 60 + k * 20
                with b.at(rz=a): b.tube([(0, 0, zz), (0, -.13, zz + .01)], .003, 'brass', 4); b.box(-.012, -.129, zz - .090, .012, -.126, zz + .004, ('brass', 'copper', 'steel')[(i + k) % 3]); b.box(-.0045, -.1285, zz - .130, .0045, -.1265, zz - .090, ('wine', 'forest', 'navy')[(i + k) % 3], skip='t')
        b.ball(0, 0, 1.13, .022, 'brass', 8, 5)
        for i, c in enumerate(('leather', 'forest', 'wine', 'navy')):
            with b.at(.328 * math.cos(math.radians(-150 + i * 27)), .328 * math.sin(math.radians(-150 + i * 27)), .74, rz=-60 + i * 27):
                for k in range(3): b.box(-.055, -.08, k * .02, .055, .08, k * .02 + .018, c, .004, skip='b', west='paper', north='paper')
                b.box(.03, -.081, .0, .036, .081, .0615, 'brass', skip='b')
        for i, c in enumerate(('yellowl', 'pink', 'mint', 'skyl')):
            with b.at(.36 * math.cos(math.radians(20 + i * 24)), .36 * math.sin(math.radians(20 + i * 24)), .74, rz=i * 20):
                b.box(-.038, -.038, 0, .038, .038, .035 + .012 * (i % 3), c, .003, skip='b')
        with b.at(-.33, .12, .74): pens(b, 'forest')
        P.tent(b, -.075, -.448, .74, .15, .0544, '@g3', -8); P.tent(b, .36, -.18, .74, .16, .058, '@g2', 40); P.tent(b, .12, .42, .74, .16, .058, '@g1', 170)
    R.colcyl(x, y, .52, 0, 1.0, 10)


def counter(b, R, rng):
    cx, y0 = .3, 5.62
    with b.at(cx, y0, 0), b.tag('柜台'):
        L = 1.76
        b.box(-L + .04, .05, 0, L - .04, .58, .1, 'walnutd', skip='bt'); b.box(-L, .02, .1, L, .62, .93, '#wood', .012, skip='t')
        for i in range(5):
            x = -L + .08 + i * .684
            b.box(x, .004, .18, x + .604, .02, .82, 'walnutl', .008, skip='n'); b.box(x + .05, -.006, .23, x + .554, .004, .77, '#wood', .008, skip='n')
            with b.at(x + .302, -.008, .5): P.arch_ring(b, .085, .012, .008, 'brass', 16)
        b.box(-L - .02, .0, .86, L + .02, .64, .93, 'walnut', .01, skip='tb'); b.box(-L - .06, -.05, .93, L + .06, .68, .975, '#oak', .016); b.box(-L, -.001, .10, L, .012, .14, 'brass', .003, skip='n')
        z = .975
        # 店猫推荐、读到一半
        P.tent(b, -1.38, .10, z, .32, .117, '@half', 6)
        for i, k in enumerate((22, 14, 4, 2)):
            with b.at(-1.42, .38, z + i * .034, rz=(3, -5, 6, -2)[i]): b.box(-.12, -.085, 0, .12, .085, .033, SIDE[k], .003, skip='b', south='paper', east='paper')
        with b.at(-.93, .16, z): b.lathe([(.05, 0), (.05, .012), (.042, .016), (.04, .03), (.022, .052), (0, .055)], 'brass', 16); b.cyl(0, 0, .055, .068, .005, 'brass', n=6)
        # 便签本小架
        with b.at(-.52, .15, z):
            for i, c in enumerate(('yellowl', 'pink', 'skyl')):
                with b.at((i - 1) * .1, .0, 0, rx=-12): b.box(-.044, 0, .0, .044, .028, .1, c, .003, skip='b'); b.box(-.0455, -.0015, .078, .0455, .0295, .1015, ('orange', 'rose', 'blue')[i], skip='b')
            b.box(-.16, -.03, 0, .16, .06, .012, '#wood', .003); P.tent(b, 0, -.07, 0, .13, .048, '@g1')
        # 黄铜收银机
        with b.at(.18, .33, z):
            b.rbox(-.23, -.21, 0, .23, .21, .11, .03, 'walnut', bev=.01); b.box(-.19, -.216, .025, .19, -.205, .085, 'walnutl', .004, skip='n'); b.ball(0, -.222, .055, .012, 'brass', 8, 5)
            P.poly_x(b, -.2, .4, [(-.18, .11), (.18, .11), (.18, .36), (.06, .40), (-.03, .37), (-.10, .24), (-.18, .19)], 'brass', 'brass', 'brass', bev=.0, smooth=50)
            b.box(-.15, -.02, .37, .15, .10, .50, 'brass', .012); b.sheet(-.125, .395, .125, .48, -.0225, '@cash')
            with b.at(rz=180): b.sheet(-.125, .395, .125, .48, -.1025, '@cash')
            for r in range(3):
                for c in range(6):
                    with b.at(-.135 + c * .054, -.145 + r * .035, .205 + r * .05, rx=0):
                        b.cyl(0, 0, 0, .016, .014, ('rice', 'rice', 'red')[2 if c == 5 else 0], n=8)
            b.tube([(.2, .05, .2), (.25, .05, .2), (.27, .05, .3), (.27, .02, .36)], .008, 'brass', 6); b.ball(.27, .01, .375, .018, 'walnutd', 8, 5)
        # 店员那侧：台灯、摊开的书、茶
        with b.at(1.28, .42, z): dlamp(b, 'brass', 200)
        with b.at(.86, .42, z, rz=184): openbook(b, .30, .21)
        cup(b, 1.52, .22, z); pp = (1.0, .13)
        with b.at(*pp, z):
            for i in range(3):
                with b.at(i * .02, i * .008, i * .003, rz=-8 + i * 5): b.box(-.085, -.055, 0, .085, .055, .003, ('paperd', 'cream', 'paper')[i], skip='b')
    R.col(cx - 1.82, y0 - .05, 0, cx + 1.82, y0 + .68, 1.0)
    # 店员身后的屏风书架
    with b.at(cx, 7.42, 0), b.tag('柜台背后'):
        zs = [.12, .50, .86, 1.20, 1.54, 1.88, 2.22]
        skip = {(i, j): '-' for i in (1, 2) for j in range(2, 6)}
        case(b, -1.98, 1.98, zs, 2.56, .26, 4, rng, [WARM, COOL, PALE], {2, 3, 4}, cap=.16, deco={**skip, (0, 4): d_faces(2, 15), (3, 3): d_faces(12, 1), (3, 5): d_plant, (0, 2): d_globe})
        b.box(-.99, -.262, .86, .99, -.20, 2.2, '#wood', .01, skip='n'); P.frame(b, -.42, 1.58, .74, .82, -.262, '@chalk', 'oak', .02, .022)
        P.clock(b, .52, -.262, 1.80, .23, '@clock', 'brass')
        with b.at(.52, -.292, 1.80): P.hand(b, .10, .012, 'walnutd'); b.box(0, -.005, -.006, .15, -.001, .006, 'walnutd', skip='n')
        with b.at(.30, -.262, 1.18):                       # 信件夹和钥匙
            for i in range(3): b.box(-.12 + i * .01, -.02 - i * .014, .0, .10 + i * .01, -.008 - i * .014, .12 + .02 * i, ('paperd', 'cream', 'dustyblue')[i], skip='')
        for i in range(3):
            b.ball(.62 + i * .09, -.27, 1.34, .008, 'brass', 6, 4); b.tube([(.62 + i * .09, -.275, 1.335), (.62 + i * .09, -.275, 1.26)], .004, ('brass', 'copper', 'brass')[i], 4); b.box(.612 + i * .09, -.279, 1.25, .632 + i * .09, -.272, 1.27, 'brass')
        with b.at(0, 0, 0, rz=180): b.box(-1.98, -.0008, 0, 1.98, 0, 2.56, '#wood', skip='ntb')
    R.col(cx - 2.02, 7.13, 0, cx + 2.02, 7.44, 2.75)
    # 从柜台到屏风的小半门
    for x in (cx - 1.9,):
        with b.at(x, 6.95, 0): b.box(-.02, -.55, .15, .02, .18, .9, '#wood', .01); b.box(-.03, -.56, .9, .03, .19, .94, '#oak', .006)
    R.col(cx - 1.95, 6.34, 0, cx - 1.84, 7.14, 1.0); R.col(cx + 1.84, 6.34, 0, cx + 1.95, 7.14, 1.0)
    with b.at(cx + 1.9, 6.95, 0), b.tag('柜台'): b.box(-.02, -.55, .15, .02, .18, .9, '#wood', .01); b.box(-.03, -.56, .9, .03, .19, .94, '#oak', .006)


def crate(b, rng, pool, w=.5, d=.36, h=.26):
    for y in (-d / 2, d / 2 - .012):
        for z in (0, .095, .19): b.box(-w / 2, y, z, w / 2, y + .012, z + .075, '#oak', skip='')
    for x in (-w / 2 + .012, w / 2 - .024):
        for z in (0, .095, .19): b.box(x, -d / 2 + .012, z, x + .012, d / 2 - .012, z + .075, '#oak', skip='ns')
    b.box(-w / 2 + .012, -d / 2 + .012, .01, w / 2 - .012, d / 2 - .012, .03, 'walnutd', skip='bnsew')
    x, lean = -w / 2 + .03, rng.uniform(4, 8)           # 一箱书往同一边斜
    while x < w / 2 - .07:
        i = rng.choice(pool); t = POOL[i][2]; hh = rng.uniform(.20, .27)
        with b.at(x, rng.uniform(-.012, .012), .03, ry=lean):
            b.box(0, -.082, 0, t, .082, hh, SIDE[i], skip='b', top=POOL[i][0], south='paper')     # 书脊朝上，好翻
        x += t / math.cos(math.radians(lean)) + .004


def used_corner(b, R, rng):
    zs = [.14, .50, .84, 1.18, 1.52, 1.86, 2.20]
    old = (6, 4, 12, 24, 14, 22, 28, 16, 27, 13)
    with b.tag('旧书角'):
        with b.at(X0, 0, 0, rz=90): case(b, 6.2, 8.66, zs, 2.546, .32, 2, rng, [old, old], {1, 2, 3, 4}, ks=(6, 7), deco={(1, 3): d_faces(5, 6, 29), (0, 1): d_box})
        with b.at(0, D, 0): case(b, X0 + .34, -1.9, zs, 2.54, .30, 3, rng, [old, old], {1, 2, 3, 4}, ks=(6, 7), deco={(2, 2): d_faces(12, 25), (0, 4): d_box, (1, 0): d_box})
        with b.at(.3, D, 0): case(b, -2.16, 2.0, zs, 2.54, .30, 4, rng, [COOL, GREEN], {4}, ks=(0, 2, 4, 5))
        # 中间两层木箱
        with b.at(-3.55, 7.25, 0):
            b.box(-.62, -.42, .42, .62, .42, .45, '#wood', .008)
            for x in (-.54, .54):
                for y in (-.34, .34): b.box(x - .03, y - .03, 0, x + .03, y + .03, .42, '#wood', .006, skip='tb')
            b.box(-.54, -.34, .12, .54, .34, .14, '#wood', .005)
            for x, y, a, pl in ((-.30, -.20, 0, old), (.30, -.20, 1, WARM), (-.30, .20, 180, COOL), (.30, .20, 181, PALE)):
                with b.at(x, y, .45, rz=a): crate(b, rng, pl)
            for i in range(4):
                with b.at(-.36 + i * .25, .02 * (i % 2), .14, rz=rng.uniform(-10, 10)): b.box(-.09, -.125, 0, .09, .125, .10 + .03 * (i % 3), 'paper', south=b.sub('@pages', 0, 0, 1, .6), top=SIDE[old[i]], skip='b', east=b.sub('@pages', 0, 0, 1, .6))
        # 捆好的旧书、踏脚凳
        for x, y, a, n in ((-1.24, 7.605, 5, 7), (-.95, 7.60, -7, 4)):
            with b.at(x, y, 0, rz=a):
                pile(b, 12, min(8, n), w=.17, d=.24, t=.035); b.box(-.006, -.122, 0, .006, .122, n * .035 + .002, 'tan', skip='b'); b.box(-.087, -.006, 0, .087, .006, n * .035 + .001, 'tan', skip='b')
        with b.at(-4.91, 5.55, 0, rz=90):
            for z, d0, d1 in ((.22, -.2, .02), (.44, -.02, .2)): b.box(-.2, d0, z - .03, .2, d1, z, '#oak', .008)
            for s in (-1, 1): P.poly_x(b, s * .18 - .012, .024, [(-.2, 0), (.2, 0), (.2, .41), (-.0, .41), (-.0, .19), (-.2, .19)], '#wood', '#wood', '#wood')
        P.hang_sign(b, -3.55, 7.25, 2.18, 1.06, .387, '@used', H=MZ - .1, frame='walnutd', rope='brass')
    R.col(X0, YM, 0, X0 + .36, D, 2.7); R.col(X0, D - .34, 0, 2.36, D, 2.7); R.col(-4.2, 6.8, 0, -2.9, 7.7, .8); R.col(-1.40, 7.42, 0, -.79, 7.75, .4); R.col(X0 + .3, 5.35, 0, -4.70, 5.75, .45)


def bigbook(b, region, cov, w, h, th):
    """镇店的大部头：书脊有竹节、书口是纸。朝 -Y 立着。"""
    b.box(-w / 2, 0, 0, w / 2, .012, h, cov, .003, south=region); b.box(-w / 2, th - .012, 0, w / 2, th, h, cov, .003); b.box(-w / 2 + .012, .012, .012, w / 2 - .012, th - .012, h - .012, 'paper', skip='ns')
    with b.at(-w / 2, th / 2, 0): b.lathe([(th / 2, 0), (th / 2, h)], cov, 8, 90, 270); [b.lathe([(th / 2, h * q - .008), (th / 2 + .007, h * q - .005), (th / 2 + .007, h * q + .005), (th / 2, h * q + .008)], 'brass', 8, 90, 270) for q in (.15, .5, .85)]


def reference(b, R):
    """镇店重器：玻璃柜里四本工具书，白栀的武器。"""
    with b.at(3.9, D, 0), b.tag('镇店重器'):
        L, d = 1.42, .52
        b.box(-L, -d, 0, L, 0, .1, 'walnutd', .006, skip='nb'); b.box(-L, -d + .01, .1, L, 0, .82, '#wood', .012, skip='nbt')
        for i in range(4):
            x = -L + .05 + i * .69
            b.box(x, -d - .006, .16, x + .64, -d + .01, .76, 'walnutl', .008, skip='n'); b.ball(x + (.56 if i % 2 == 0 else .08), -d - .018, .5, .014, 'brass', 8, 5)
        b.box(-L - .02, -d - .02, .82, L + .02, 0, .86, '#oak', .01, skip='n'); b.box(-L, -.02, .86, L, 0, 2.2, 'wine', skip='nbwe', k=-.85)
        for x in (-1.12, -.55, .13, .90):       # 每本书背后一块拱形衬板
            w = {-1.12: .22, -.55: .26, .13: .30, .90: .40}[x]
            P.poly_y(b, -.034, .014, [(x - w, .90), (x + w, .90), (x + w, 1.72)] + [(x + w * math.cos(math.radians(a)), 1.72 + w * .9 * math.sin(math.radians(a))) for a in range(9, 180, 9)] + [(x - w, 1.72)], 'brass', 'cream', k=-.93)
        b.box(-L - .03, -d - .03, 2.2, L + .03, 0, 2.52, '#wood', .015, skip='n'); b.sheet(-1.19, 2.21, 1.19, 2.21 + 2.38 * 96 / 760, -d - .0325, '@ref')
        b.box(-L + .1, -d + .05, 2.18, L - .1, -d + .09, 2.2, '!warmglow', skip='t')
        for x in (-L, -L / 3, L / 3, L - .04): b.box(x, -d, .86, x + .04, -d + .04, 2.2, 'walnut', .006, skip='tb')
        for s in (-1, 1): b.face(((s * L, -d + .04, .86), (s * L, 0, .86), (s * L, 0, 2.2), (s * L, -d + .04, 2.2))[::s], '~glass')
        b.face(((-L, -d + .02, .86), (L, -d + .02, .86), (L, -d + .02, 2.2), (-L, -d + .02, 2.2)), '~glass')
        for i, (rg, cv, w, h, th) in enumerate((('@c5', 'forest', .17, .242, .035), ('@big0', 'brick', .27, .378, .07), ('@big1', 'forest', .33, .462, .13), ('@big2', 'navy', .47, .658, .17))):
            x = (-1.12, -.55, .13, .90)[i]
            hh = (.46, .36, .24, .12)[i]
            b.cyl(x, -.20, .86, .86 + hh, min(.17, w * .60), 'velvetd', 'brass', 18, bev=.01)
            with b.at(x, -.25, .86 + hh + .012, rx=-13, rz=(5, 4, 0, -5)[i]): bigbook(b, rg, cv, w, h, th)
            [b.tube([(x + q * w * .3, -.26, .86 + hh + .004), (x + q * w * .3, -.305, .86 + hh + .022)], .006, 'brass', 5) for q in (-1, 1)]
            P.tent(b, x, -.440, .86, .25, .091, f'@w{i + 1}')
    R.col(2.42, D - .58, 0, X1, D, 2.6)


def south_side(b, R, rng):
    with b.tag('门窗'):
        for x0, x1, n in ((-4.9, -1.45, 3), (1.45, 3.95, 2)):
            P.window(b, x0, x1, .55, 2.85, n, 'walnut', rows=(2.2,), d=.09, w=.06); P.window(b, x0, x1, 3.35, 5.7, n, 'walnut', rows=(4.5,), d=.09, w=.06)
            b.box(x0 - .1, .1, .494, x1 + .1, .26, .554, '#oak', .012); b.box(x0 - .06, .1, 3.304, x1 + .06, .19, 3.354, 'walnut', .01)
            for z0, z1 in ((.55, 2.85), (3.35, 5.7)):
                for x in (x0 - .08, x1): b.box(x, .12, z0, x + .08, .15, z1, 'walnut', .008, skip='s')
                b.box(x0 - .12, .12, z1, x1 + .12, .17, z1 + .1, 'walnut', .012, skip='s')
        P.window(b, -.95, .95, 3.35, 5.7, 2, 'walnut', rows=(4.5,), d=.09, w=.06); b.box(-1.01, .1, 3.304, 1.01, .19, 3.354, 'walnut', .01); b.box(-1.07, .12, 5.7, 1.07, .17, 5.8, 'walnut', .012, skip='s')
        for x in (-1.03, .95): b.box(x, .12, 3.35, x + .08, .15, 5.7, 'walnut', .008, skip='s')
        # 门套、门头亮子
        for x in (-1.07, .95): b.box(x, .12, 0, x + .12, .17, 2.42, 'walnut', .012, skip='sb')
        b.box(-1.12, .12, 2.36, 1.12, .20, 2.50, 'walnut', .015, skip='s')
        with b.at(0, .145, 2.72, rz=180): b.box(-.19, -.02, -.065, .19, .02, .065, 'cream', .008); b.sheet(-.18, -.06, .18, .06, -.0225, '@exit')
        for s, nm in ((-1, 'A_door_l'), (1, 'A_door_r')):
            with b.obj(nm, (s * .95, 0, 0)):
                a, c = (-.945, -.004) if s < 0 else (.004, .945)
                f = lambda *q, **k: b.box(*q, '#wood', .008, **k)
                f(a, -.025, .015, c, .025, .24); f(a, -.025, 2.12, c, .025, 2.28); f(a, -.025, .24, a + .13, .025, 2.12, skip='tb'); f(c - .13, -.025, .24, c, .025, 2.12, skip='tb'); f(a + .13, -.022, .92, c - .13, .022, 1.02, skip='we')
                b.box(a + .17, -.018, .28, c - .17, .018, .88, 'walnutl', .012); b.box(a + .13, -.012, .24, c - .13, .012, .92, '#wood', skip='wetb')
                P.pane(b, a + .13, 1.02, c - .13, 2.12, 0)
                for q in (.33, .67): b.box(a + .13 + (c - a - .26) * q - .012, -.014, 1.02, a + .13 + (c - a - .26) * q + .012, .014, 2.12, 'walnut', skip='tb')
                xh = c - .065 if s < 0 else a + .065
                for q in (-1, 1): b.tube([(xh, q * .025, .98), (xh, q * .07, 1.0), (xh, q * .07, 1.36), (xh, q * .025, 1.38)], .012, 'brass', 7, caps=False); b.box(xh - .03, q * .025, .92, xh + .03, q * .029, 1.44, 'brass', skip='')
            R.col(a, -.03, 0, c, .03, 2.3, 'C_' + nm)
        P.rug(b, 0, .95, 1.5, .82, '@mat', edge='walnutd')
        # 亚麻帘子
        for x0, x1, tx, z0, z1 in ((-4.95, -4.2, -4.78, .62, 2.92), (-2.1, -1.36, -1.52, .62, 2.92), (1.4, 2.0, 1.54, .62, 2.92), (3.4, 4.0, 3.86, .62, 2.92)):
            with b.at(rz=180): P.curtain(b, -x1, -x0, z0, z1, -.24, 'cream', 4, .05, .7, (-tx, 1.45, .17, 'mustard'))
        for x0, x1 in ((-5.0, -1.33), (1.35, 4.05)):
            b.tube([(x0, .265, 2.93), (x1, .265, 2.93)], .013, 'brass', 6)
            for x in (x0 + .06, (x0 + x1) / 2, x1 - .06): b.box(x - .012, .118, 2.918, x + .012, .268, 2.942, 'brass', skip='s')
    with b.tag('窗边座'):
        b.box(1.5, .16, 0, 3.9, .62, .40, '#wood', .012, skip='sb'); b.box(1.47, .16, .40, 3.93, .65, .43, '#oak', .01, skip='s')
        with b.at(rz=180):
            for i in range(3): b.box(-3.84 + i * .78, -.632, .06, -3.12 + i * .78, -.62, .36, 'walnutl', .006, skip='n'); b.tube([(-3.55 + i * .78, -.635, .23), (-3.55 + i * .78, -.655, .215), (-3.41 + i * .78, -.655, .215), (-3.41 + i * .78, -.635, .23)], .006, 'brass', 5, caps=False)
        for x0, x1 in ((1.52, 2.69), (2.71, 3.88)): b.rbox(x0, .19, .43, x1, .64, .50, .05, 'moss', bev=.022, seg=2)
        for x, c, a in ((1.75, 'mustard', 8), (3.62, 'brick', -10), (3.32, 'cream', 4)):
            with b.at(x, .30, .50, rz=180 + a, rx=-14): P.cushion(b, .38, .32, .13, c)
        with b.at(2.72, .42, .50, rz=196): openbook(b, .26, .19)
    with b.tag('店猫的角落'):
        with b.at(-3.65, .92, 0):
            b.lathe([(.30, .0), (.36, .03), (.38, .09), (.34, .155), (.27, .15), (.245, .085), (.0, .075)], None, 22, skins=['mustard'] * 5 + ['cream'], hard=70)
            for i, (x, y, r) in enumerate(((.0, -.02, .05), (-.06, .06, .022), (-.02, .085, .022), (.03, .085, .022), (.07, .05, .022))): b.cyl(x, y, .074, .079, r, 'apricot', n=10)
        with b.at(-2.95, .72, 0):
            b.lathe([(.085, 0), (.095, .02), (.08, .05), (.07, .05), (.06, .025), (0, .025)], None, 16, skins=['dustyblue'] * 4 + ['choco'])
        with b.at(-2.72, .78, 0): b.lathe([(.085, 0), (.095, .02), (.08, .05), (.07, .05), (.06, .032), (0, .032)], None, 16, skins=['dustyblue'] * 4 + ['aqua'])
        b.ball(-3.12, 1.28, .05, .05, 'brick', 12, 8)
        with b.at(-3.12, 1.28, .05, rx=35): b.torus(.05, .004, 'red', 14, 4)
        with b.at(-3.12, 1.28, .05, rx=-50, ry=30): b.torus(.05, .004, 'red', 14, 4)
        b.tube([(-3.12, 1.24, .012), (-2.98, 1.15, .006), (-2.86, 1.26, .006), (-2.7, 1.2, .006)], .004, 'brick', 4)
        with b.at(-3.65, .128, 0, rz=180): b.box(-.2, -.02, .30, .2, 0, .44, 'walnutd', .006, skip='n'); b.sheet(-.19, .307, .19, .433, -.0225, '@cat')
        # 猫爬架改的旧书塔
        with b.at(-4.72, .62, 0):
            zz = 0
            for i in range(9):
                t = (.05, .06, .045)[i % 3]
                with b.at(0, 0, zz, rz=(0, 9, -7, 4, -10, 6, -3, 11, 2)[i]): b.box(-.17, -.125, 0, .17, .125, t, SIDE[(i * 7) % 30], .004, skip='b', south='paper', east='paper')
                zz += t
            with b.at(z=zz): b.rbox(-.17, -.14, 0, .17, .14, .05, .05, 'cream', bev=.02)
    with b.tag('门口杂项'):
        with b.at(-1.95, .98, 0, rz=143):                      # 手写推荐牌
            for s in (0, 180):
                with b.at(rz=s):
                    with b.at(0, -.16, 0, rx=-11): b.box(-.29, 0, .06, .29, .022, .92, '#oak', .008, skip=''); b.sheet(-.255, .12, .255, .12 + .51 * 430 / 300, -.0025, '@aboard'); [b.box(q - .02, .002, 0, q + .02, .020, .062, '#oak', skip='t') for q in (-.26, .26)]
        with b.at(1.22, .42, 0):                              # 伞筒
            b.lathe([(.11, 0), (.13, .02), (.13, .46), (.12, .47), (.115, .05), (0, .05)], None, 16, skins=['navy', 'navy', 'brass', 'navy', 'ink'])
            for i, c in enumerate(('wine', 'mustard', 'forest')):
                with b.at(-.04 + i * .04, (.03, -.03, .02)[i], .06, ry=(-5, 3, 6)[i]): b.lathe([(.004, 0), (.028, .40), (.02, .50), (.006, .56), (.006, .66)], c, 7, hard=80); b.tube([(0, 0, .66), (0, 0, .73), (.02, 0, .765), (.045, 0, .75), (.05, 0, .72)], .010, 'walnut', 5)
        with b.at(0, .12, 0, rz=180):
            P.frame(b, 1.23, 1.75, .30, .43, 0, '@po_quiet', 'walnut', .02, .02)
    R.col(1.46, .12, 0, 3.94, .66, .5); R.colcyl(1.22, .42, .13, 0, .7, 6); R.col(-.3, -.22, 0, .3, .22, .95, rz=143, at=(-1.95, .98)); R.col(-4.92, .46, 0, -4.52, .78, .5)


def lights(b, R):
    with b.obj('Ceiling'), b.tag('天花板'):
        P.ceiling(b, X0, X1, D, H, 'cream', .9)
        for y in (1.0, 2.75, 4.5, 6.25, 8.0): b.box(X0, y - .1, H - .26, X1, y + .1, H, '#wood', .02, skip='twe')
        for x in (-3.4, 0, 3.4): b.box(x - .06, .12, H - .13, x + .06, D, H, 'walnut', .012, skip='tns')
    with b.tag('吊灯'):
        for x, y, z, r in ((-2.9, 1.55, 4.15, .20), (.95, 1.35, 4.75, .25), (1.95, 3.3, 3.75, .19), (-3.0, 4.35, 4.55, .24), (.55, 4.55, 4.2, .21), (3.0, 1.9, 5.05, .17)): P.pendant(b, x, y, z, H, r, 'globe', cap='brass', n=12)
        for x in (-.65, .3, 1.25): P.pendant(b, x, 6.28, 2.16, MZ - .1, .17, 'dome', 'brass', lamp='!warmglow', n=12)
        P.pendant(b, -4.35, 7.95, 2.2, MZ - .1, .19, 'dome', 'forest', n=11); P.pendant(b, -2.75, 7.95, 2.2, MZ - .1, .19, 'dome', 'forest', n=11); P.pendant(b, 3.9, 7.35, 2.16, MZ - .1, .21, 'dome', 'wine', n=11)
        P.pendant(b, 0, 7.2, 5.15, H, .30, 'drum', 'cream', n=16)


def build(R):
    b = R.b
    rng = random.Random(77)
    P.shell(R, X0, X1, D, H, (1.9, 2.36), [(-4.9, -1.45, .55, 2.85), (1.45, 3.95, .55, 2.85), (-4.9, -1.45, 3.35, 5.7), (1.45, 3.95, 3.35, 5.7), (-.95, .95, 3.35, 5.7)], '#wall', skirt='walnutd', skirt_h=.14, cornice='walnut', cornice_h=.12, step=.55, sky_h=11., gaps={'n': [(-.95, .95, MZ + 1.0, MZ + 2.9)]}, sill='brass', out='cream')
    west_shelf(b, R, rng); stairs(b, R, rng); mezzanine(b, R, rng); upstairs(b, R, rng)
    new_table(b, R, rng); stationery(b, R); counter(b, R, rng); used_corner(b, R, rng); reference(b, R); south_side(b, R, rng); lights(b, R)
    with b.tag('海报'), b.at(X1, 0, 0, rz=-90):
        for i, k in enumerate(('club', 'prize')): P.frame(b, -7.32 - i * .72, 1.72, .54, .76, 0, '@po_' + k, 'walnut', .025, .025)
    with b.tag('夹层指示'), b.at(SX, SY - .03, 0, rz=-90): b.box(-.23, -.03, .80, .23, .004, .93, 'walnutd', .006, skip=''); b.sheet(-.225, .805, .225, .925, -.0325, '@up')


def layout(R):
    R.spawn('main', 0, 1.75, 0)
    R.door('exit', '站前商店街', 0, 0, 180, 1.9)
    R.mover('A_door_l', 'turn', (0, 1, 0), 92, .9, 'near'); R.mover('A_door_r', 'turn', (0, 1, 0), -92, .9, 'near'); R.mover('A_ladder', 'slide', (0, 0, 1), 1.7, 1.6, 'switch')
    S = R.spot
    S('counter', 'shop', '柜台', .3, 4.98, 0); S('newbooks', 'look', '新书台', -.6, 1.95, 0); S('shelf', 'look', '顶天立地的书架', -4.55, 4.7, 270); S('ladder', 'look', '滑梯', -4.05, 2.55, 270); S('used', 'item', '旧书角', -3.55, 6.42, 0); S('reference', 'look', '镇店重器', 3.9, 7.95, 0)
    S('stationery', 'look', '文具圆桌', 1.42, 3.35, 90); S('cat', 'cat', '店长咕噜的垫子', -3.65, .92, 0); S('quotes', 'board', '今日推荐', -1.52, 1.55, 217)
    S('seat_1', 'sit', '窗边座', 2.1, .42, 0, .50); S('seat_2', 'sit', '窗边座', 3.05, .42, 0, .50); S('sofa_1', 'sit', '夹层沙发', -.92, 7.74, 156, MZ + .435); S('sofa_2', 'sit', '夹层沙发', .92, 7.74, 204, MZ + .435); S('guestbook', 'talk', '读者留言本', -4.3, 7.95, 250, MZ)
    S('window', 'photo', '圆窗', 0, 6.62, 0, MZ)
    T = R.stand
    T(.55, 6.72, 180, 'stand', 'staff'); T(-.55, 6.72, 180, 'work', 'staff'); T(3.8, 6.3, 90, 'stand', 'adult'); T(-4.6, 1.7, 270, 'stand', 'student'); T(-2.9, 3.2, 90, 'stand', 'any'); T(-.5, 4.15, 180, 'stand', 'student'); T(3.6, 4.3, 90, 'stand', 'child'); T(1.0, 4.95, 0, 'queue', 'adult')
    T(-4.55, 7.3, 90, 'stand', 'elder'); T(4.75, 7.6, 0, 'stand', 'adult'); T(-3.4, 8.2, 0, 'stand', 'student', MZ); T(2.5, 8.05, 0, 'stand', 'adult', MZ); T(-2.0, 6.75, 180, 'lean', 'student', MZ)
    N = [(0, 0), (0, 1.5), (.75, 2.5), (.75, 4.7), (-1.1, 4.75), (-3.3, 4.75), (-3.4, 2.9), (-3.1, 1.9), (3.62, 4.7), (3.62, 2.2), (3.72, 1.35), (-2.35, 5.4), (-2.32, 6.3), (-4.67, 6.31), (-4.67, 8.18), (-2.32, 8.16),
         (-1.0, 8.215), (.4, 8.1), (2.62, 7.95), (3.28, 6.9), (3.2, 5.6), (4.9, .82), (4.9, 1.52), (4.9, 6.95, MZ), (4.9, 7.6, MZ), (2.3, 7.3, MZ), (1.7, 6.8, MZ), (-1.7, 6.8, MZ), (-3.4, 7.4, MZ), (-3.4, 8.2, MZ), (4.1, 7.95, MZ), (-2.32, 7.4), (-1.35, 1.8)]
    E = [(0, 1, 1.9), (1, 2, 1.4), (2, 3, 1.4), (3, 4, 1.3), (4, 5, 1.4), (5, 6, 1.4), (6, 7, 1.4), (7, 32, 1.2), (32, 1, 1.2), (3, 8, 1.4), (8, 9, 1.3), (9, 10, 1.1), (9, 2, 1.1), (5, 11, 1.2), (11, 12, 1.2), (12, 13, .9), (13, 14, .9), (14, 15, .9), (15, 16, .9),
         (16, 17, .9), (17, 18, 1.1), (18, 19, 1.2), (19, 20, 1.2), (20, 8, 1.4), (10, 21, 1.1), (21, 22, 1.1), (22, 23, 1.0), (23, 24, 1.0), (24, 25, 1.0), (25, 26, .9), (26, 27, 1.0), (27, 28, 1.0), (28, 29, 1.0), (24, 30, .9), (12, 31, 1.1), (31, 15, 1.1)]
    R.walk(N, E)
    for x, y, z, r in ((-2.9, 1.55, 4.15, 5), (.95, 1.35, 4.75, 5), (1.95, 3.3, 3.75, 4.5), (-3.0, 4.35, 4.55, 5), (.55, 4.55, 4.2, 4.5)): R.lamp(x, y, z, '#FFD9A0', r)
    for x, y, z, r in ((.3, 6.2, 2.1, 3.2), (-3.55, 7.9, 2.1, 3.0), (3.9, 7.6, 2.0, 2.8), (0, 7.3, 5.1, 4.2), (4.9, 3.4, 3.2, 2.6)): R.lamp(x, y, z, '#FFC98A', r)
    R.sound(0, 4.5, 2.5, 10)
    for n, *a in (('西墙书架', X0, .4, -4.2, 6), ('新书台', -2.8, 1.8, .6, 4.1), ('柜台', -1.6, 4.3, 2.2, 5.6), ('旧书角', X0, 6.2, -1.9, 8.7), ('镇店重器', 2.4, 6.3, X1, 8.5), ('店猫的角落', -4.5, .3, -2.5, 1.7), ('夹层', X0, YM, X1, D)): R.area(n, *a)
    V = R.view
    V('进门', (.35, .55, 1.62), (-.2, 7, 1.95), 76); V('西墙书架', (-1.6, .95, 1.6), (-5.5, 4.4, 2.25), 74); V('柜台', (.9, 3.75, 1.6), (.1, 7, 1.75), 72); V('新书台', (.75, 1.3, 1.6), (-1.7, 3.6, .95), 68)
    V('旧书角', (-1.9, 5.3, 1.6), (-4.4, 8.6, 1.25), 74); V('镇店重器', (2.75, 6.0, 1.6), (4.2, 9, 1.25), 72); V('回看门口', (.8, 5.2, 1.6), (-.7, 0, 1.75), 78); V('夹层', (3.6, 6.85, MZ + 1.6), (-2.2, 7.9, MZ + 1.0), 74)
    V('夹层俯瞰', (-3.3, 6.7, MZ + 1.6), (1.4, .8, 1.1), 78); V('楼梯', (1.85, 1.5, 1.6), (5.1, 5.0, 2.1), 74); V('店猫的角落', (-1.75, 2.15, 1.6), (-3.9, .5, .45), 66); V('跟随镜头', (0, .4, 2.5), (-.2, 6.5, 1.7), 70)
    V('俯视', (0, 4.0, 20), (0, 0, 0), 16.5, 'top', ('Ceiling',))


def make():
    R = Room('bookshop', '断章书店', 202)
    art(R)
    return R
