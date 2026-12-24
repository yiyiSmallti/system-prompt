"""四间房的印刷品、屏幕和灯箱：海报、菜单、白板、曲谱、标签。文字都在这里，改字只改这个文件。"""
import math
import numpy as np
from tex import it, C, ITEMS, P, rgb, mix, dk, lt, blossom, whale, waves, steam, bowl, plate, pudding, grain_kid, note, tape, crest, corner_pins  # noqa: F401

R = np.random.default_rng
# ====================================================== 灯箱和屏幕
def menu(c, num, title, col, dishes, foot=''):
    c.grad(0, 0, 560, 150, '#FFFDF3', '#FFEFC9'); c.rect(0, 0, 126, 150, col); c.rect(0, 0, 126, 150, None, ol=lt(col, .4), lw=4)
    c.ell(63, 34, 20, fill='white'); c.text(63, 34, str(num), 28, col, 'b'); c.text(63, 88, title, 40 if len(title) < 3 else 30, 'white', 'b', maxw=108); c.text(63, 128, foot or '窗口', 14, lt(col, .75), 'b', maxw=112)
    w = 434 / len(dishes)
    for i, (fn, name, price) in enumerate(dishes):
        x = 126 + w * (i + .5); fn(x, 52); c.text(x, 106, name, 19, 'ink', 'b', maxw=w - 8); c.text(x, 131, f'{price} token', 14, 'claude', 'b')
        if i: c.line([(126 + w * i, 22), (126 + w * i, 128)], '#EBD6A6', 1.5)
@it('signs', 'menu1', 560, 150)
def _(c): menu(c, 1, '米饭', 'sea', [(lambda x, y: (steam(c, x, y - 26, 16, '#B9CBE4', 2), bowl(c, x, y, 30, 'white', 'sky')), '白米饭', 300), (lambda x, y: bowl(c, x, y, 30, 'ivory', 'claude', 'tan'), '杂粮饭', 350), (lambda x, y: (bowl(c, x, y, 34, 'azure', 'white')), '大碗（再加一勺）', 300)], '每人每天 3 份')
@it('signs', 'menu2', 560, 150)
def _(c): menu(c, 2, '家常菜', 'tomato', [(lambda x, y: plate(c, x, y, 38, 'egg'), '番茄炒蛋', 800), (lambda x, y: plate(c, x, y, 38, 'pork'), '红烧肉', 1200), (lambda x, y: plate(c, x, y, 38, 'tofu'), '麻婆豆腐', 900), (lambda x, y: plate(c, x, y, 38, 'veg'), '炒青菜', 500)])
@it('signs', 'menu3', 560, 150)
def _(c): menu(c, 3, '面和粥', 'honey', [(lambda x, y: bowl(c, x, y, 32, 'red', 'white', 'broth', 'noodle'), '牛肉面', 1500), (lambda x, y: bowl(c, x, y, 32, 'white', 'green', 'lemon', 'noodle'), '葱油拌面', 900), (lambda x, y: bowl(c, x, y, 32, 'ice', 'azure', 'rice', 'fish'), '鱼片粥', 1000)])
@it('signs', 'menu4', 560, 150)
def _(c): menu(c, 4, '咖喱', 'amber', [(lambda x, y: plate(c, x, y, 42, 'curry'), '咖喱饭', 1300), (lambda x, y: plate(c, x, y, 42, 'cutlet'), '猪排咖喱', 1600)])
@it('signs', 'menu5', 560, 150)
def _(c): menu(c, 5, '汤和甜品', 'leafd', [(lambda x, y: bowl(c, x, y, 30, 'white', 'leaf', '#F3E7B8', 'soup'), '紫菜蛋汤', 200), (lambda x, y: bowl(c, x, y, 30, 'mint', 'leafd', '#8FAF62', 'soup'), '绿豆汤', 300), (lambda x, y: pudding(c, x, y, 34), '焦糖布丁', 400)])
@it('signs', 'kiosk', 520, 110)
def _(c):
    c.grad(0, 0, 520, 110, '#FFF6D8', '#FFE3A0'); c.rect(0, 0, 520, 110, None, ol='red', lw=7); c.text(260, 52, '小卖部', 62, 'red', 'y', sp=14, stroke=3, sfill='white'); c.text(260, 92, '课间十分钟也来得及', 12, 'umber', 'b', sp=3)
    for x, k in ((62, 0), (458, 1)): c.ell(x, 52, 30, fill='sky' if k else 'sakura'); (blossom(c, x, 52, 24, 'blush', 'rose') if not k else (c.rect(x - 9, 32, x + 9, 74, 'white', r=4), c.rect(x - 9, 46, x + 9, 62, 'azure'), c.rect(x - 5, 26, x + 5, 34, 'white')))
@it('signs', 'tdisp', 150, 100)
def _(c): c.grad(0, 0, 150, 100, '#24406E', '#16284A'); c.text(75, 22, '请选择餐品', 17, 'white', 'b'); c.text(75, 54, '余额 1,280', 20, 'ledg', 'b'); c.text(75, 82, '今天也要好好吃饭', 11, 'sky', 'b')
@it('signs', 'tv', 320, 180)
def _(c):
    c.grad(0, 0, 320, 180, '#6DB6EF', '#D5EFFB'); c.ell(70, 74, 30, fill='yellow')
    for i in range(10): a = i * math.tau / 10; c.line([(70 + 38 * math.cos(a), 74 + 38 * math.sin(a)), (70 + 48 * math.cos(a), 74 + 48 * math.sin(a))], 'yellow', 4)
    c.text(200, 44, '镜原市 晴', 30, 'white', 'b'); c.text(200, 88, '19°C', 44, 'white', 'b'); c.text(200, 122, '樱花满开 · 微风', 16, 'navy', 'b'); c.rect(0, 146, 320, 180, 'navy'); c.text(160, 163, '每天凌晨 3:00 全城网络例行维护', 16, 'white', 'b')
@it('signs', 'cold', 220, 46)
def _(c): c.grad(0, 0, 220, 46, '#5CB4F2', '#2F7FCB'); c.text(110, 23, '冰镇汽水', 26, 'white', 'y', sp=6)
@it('signs', 'score', 520, 250)
def _(c):
    c.rect(0, 0, 520, 250, '#1B2438'); c.rect(8, 8, 512, 242, None, r=10, ol='#3C4A6C', lw=3); c.text(120, 40, '主队', 30, 'white', 'b'); c.text(400, 40, '客队', 30, 'white', 'b')
    seg = {'0': 'abcdef', '1': 'bc', '2': 'abged', '3': 'abgcd', '4': 'fgbc', '5': 'afgcd', '6': 'afgedc', '7': 'abc', '8': 'abcdefg', '9': 'abfgcd'}
    def dig(x, y, w, h, ch, col, t):
        L = dict(a=((0, 0), (1, 0)), b=((1, 0), (1, .5)), c=((1, .5), (1, 1)), d=((0, 1), (1, 1)), e=((0, .5), (0, 1)), f=((0, 0), (0, .5)), g=((0, .5), (1, .5)))
        for s, (p, q) in L.items(): c.line([(x + p[0] * w, y + p[1] * h), (x + q[0] * w, y + q[1] * h)], col if s in seg[ch] else '#26304A', t)
    for x, s in ((66, '28'), (346, '27')):
        for i, ch in enumerate(s): dig(x + i * 62, 76, 40, 92, ch, 'ledr', 11)
    for y in (104, 142): c.ell(260, y, 7, fill='leda')
    for i, ch in enumerate('0000'): dig(196 + i * 32 + (10 if i > 1 else 0), 192, 18, 34, ch, 'ledg', 5)
    for y in (202, 216): c.ell(260, y, 2.6, fill='ledg')
    c.text(120, 210, '第 4 节', 22, 'leda', 'b'); c.text(400, 210, '犯规 2', 22, 'leda', 'b')
@it('signs', 'exit', 176, 60)
def _(c):
    c.rect(0, 0, 176, 60, '#1FA463'); c.rect(3, 3, 173, 57, None, ol='white', lw=2); c.text(112, 30, '安全出口', 24, 'white', 'b'); c.rect(16, 12, 36, 50, 'white'); c.ell(30, 18, 4.4, fill='#1FA463')
    for q in ([(29, 23), (25, 34), (30, 40), (27, 48)], [(25, 34), (20, 38), (16, 38)], [(28, 25), (35, 29)], [(28, 25), (21, 28), (19, 32)]): c.line(q, '#1FA463', 3.2)
@it('signs', 'neon', 280, 130)
def _(c):
    c.rect(0, 0, 280, 130, '#2B2140'); 
    for w, col in ((15, '#5A2C5E'), (9, '#C94F92'), (4, '#FFE3F1')):
        c.line([(34, 34), (74, 34), (52, 60), (72, 72), (72, 90), (56, 100), (32, 94)], col, w); c.line([(102, 100), (126, 32), (150, 100)], col, w); c.line([(111, 78), (141, 78)], col, w); c.line([(176, 100), (176, 32), (208, 74), (240, 32), (240, 100)], col, w)
@it('signs', 'onair', 180, 60)
def _(c): c.grad(0, 0, 180, 60, '#F4705E', '#D8433A'); c.rect(4, 4, 176, 56, None, ol='white', lw=2, r=6); c.text(90, 30, '练习中', 30, 'white', 'b', sp=6)
def win(c, title, bg, bar='#2E3A57'): c.rect(0, 0, 320, 220, bg); c.rect(0, 0, 320, 22, bar); [c.ell(14 + i * 16, 11, 5, fill=q) for i, q in enumerate(('ledr', 'leda', 'ledg'))]; c.text(170, 11, title, 12, 'white', 'b')
@it('signs', 'scr1', 320, 220)
def _(c):
    win(c, 'train.py — 小潜 v0.3', '#121B2C'); L = [('$ python train.py', 'white'), ('epoch 44   loss 2.3026', 'ledg'), ('epoch 45   loss 2.3026', 'ledg'), ('epoch 46   loss 2.3027', 'leda'), ('epoch 47   loss 2.3026', 'ledg'), ('# 还是没降', 'ledb'), ('epoch 48   ▌', 'ledg')]
    for i, (t, col) in enumerate(L): c.text(14, 44 + i * 26, t, 18, col, 'm', 'lm')
@it('signs', 'scr2', 320, 220)
def _(c):
    win(c, 'loss 曲线', '#F6FAFF', '#4C78B8')
    for i in range(5): c.line([(40, 50 + i * 34), (304, 50 + i * 34)], '#D6E2F0', 1.5)
    c.line([(40, 40), (40, 192), (306, 192)], 'navy', 2.5); r = R(3); c.line([(40 + i * 6.6, 78 + r.uniform(-4, 4)) for i in range(40)], 'red', 4); c.line([(40 + i * 6.6, 60 + 122 * (1 - math.exp(-i / 9))) for i in range(40)], 'sky', 3); c.text(232, 100, '实际', 17, 'red', 'b'); c.text(232, 164, '计划', 17, 'azure', 'b')
@it('signs', 'scr3', 320, 220)
def _(c):
    win(c, 'model.py', '#1D2740'); c.rect(0, 22, 40, 220, '#182037'); r = R(5); cols = ['#7FC8FF', '#FFB7D0', '#A8E6A1', '#FFD98A', '#C9C3FF']
    for i in range(13):
        x = 50 + int(r.choice([0, 16, 32, 48])); c.text(20, 36 + i * 14, str(i + 1), 10, '#60709A', 'm')
        for _ in range(int(r.integers(1, 5))): w = float(r.uniform(14, 62)); c.rect(x, 32 + i * 14, min(x + w, 310), 40 + i * 14, cols[int(r.integers(5))], r=3); x += w + 7
@it('signs', 'scr4', 320, 220)
def _(c):
    win(c, '和小潜聊天', '#EAF3FB', '#3FA877'); 
    for y, me, t in ((36, 1, '你好，小潜'), (76, 0, '好好好好好好好好'), (116, 1, '你会做什么？'), (156, 0, '什么什么什么什么')):
        w = c.tw(t, 17, 'b') + 24; x = 306 - w if me else 14; c.rect(x, y, x + w, y + 30, 'mint' if me else 'white', r=9); c.text(x + w / 2, y + 15, t, 17, 'ink', 'b')
@it('signs', 'scr5', 320, 220)
def _(c):
    c.grad(0, 0, 320, 220, '#7EC3F3', '#E2F4FC'); c.ell(250, 210, 130, 46, fill='#8CCB82'); c.ell(70, 226, 150, 50, fill='#A9DB95')
    for x, y, s in ((90, 60, 20), (220, 84, 15)): [c.ell(x + q * s, y - abs(1 - abs(q)) * s * .5, s * .9, s * .6, fill='white') for q in (-1, 0, 1)]
    for i, col in enumerate(('yellow', 'coral', 'white', 'lav')): c.rect(14, 16 + i * 40, 40, 40 + i * 40, col, r=5)
    c.rect(0, 200, 320, 220, 'navy'); c.rect(6, 203, 54, 217, 'green', r=4); c.text(290, 210, '16:47', 12, 'white', 'b')
@it('signs', 'scr6', 320, 220)
def _(c):
    c.rect(0, 0, 320, 220, '#17233F'); r = R(9)
    for _ in range(50): c.rect(*(lambda x, y: (x, y, x + 3, y + 3))(int(r.uniform(0, 316)), int(r.uniform(0, 170))), '#8FA8D8')
    for i, row in enumerate(('0011100', '0111110', '1101011', '1111111', '0100010', '1000001')):
        for j, b in enumerate(row):
            if b == '1':
                for ox in (40, 134, 228): c.rect(ox + j * 8, 40 + i * 8, ox + j * 8 + 8, 48 + i * 8, 'ledg')
    c.rect(140, 176, 180, 186, 'sky'); c.rect(155, 166, 165, 176, 'sky'); c.rect(158, 110, 162, 130, 'leda'); c.text(160, 206, '最高分 047000', 15, 'white', 'm')
@it('signs', 'scr7', 320, 220)
def _(c): c.rect(0, 0, 320, 220, '#2C6FC4'); c.text(40, 60, ':(', 60, 'white', 'b', 'lm'); c.text(24, 122, '这台电脑累了，想睡一会儿。', 19, 'white', 'b', 'lm'); c.text(24, 156, '不是你的错。', 19, 'white', 'b', 'lm'); c.text(24, 192, '已完成 47%', 15, 'ice', 'b', 'lm')
@it('signs', 'scope', 256, 64)
def _(c):
    c.rect(0, 0, 256, 64, '#123A36')
    for w, col in ((7, '#1F7A5E'), (3, '#9CFFC9')): waves(c, 0, 256, 32, 20, 64, col, w)
@it('signs', 'led', 256, 96)
def _(c):
    c.rect(0, 0, 256, 96, '#1A2134'); r = R(12)
    for j in range(6):
        for i in range(16):
            if r.random() < .56: c.rect(i * 16 + 1, j * 16 + 1, i * 16 + 15, j * 16 + 15, ['ledg', 'ledg', 'ledb', 'leda', 'ledr'][int(r.choice(5, p=[.4, .2, .22, .12, .06]))])
@it('signs', 'train', 270, 84)
def _(c): c.rect(0, 0, 270, 84, '#14261F'); c.rect(5, 5, 265, 79, None, ol='green', lw=3, r=8); c.text(135, 32, '训练中', 32, 'ledg', 'b', sp=8); c.text(135, 63, 'DO NOT UNPLUG', 14, 'ledg', 'm')
@it('signs', 'tuner', 110, 60)
def _(c): c.rect(0, 0, 110, 60, '#15302C'); c.arc(55, 56, 42, 42, 200, 340, 'ledg', 2.5); c.line([(55, 54), (52, 16)], 'leda', 3); c.text(55, 44, 'A', 18, 'ledg', 'b')

# ====================================================== 通用
def clock(c):
    c.ell(80, 80, 79, fill='navy'); c.ell(80, 80, 70, fill='white')
    for i in range(60): a = i * math.tau / 60; q = 60 if i % 5 else 55; c.line([(80 + 65 * math.sin(a), 80 - 65 * math.cos(a)), (80 + q * math.sin(a), 80 - q * math.cos(a))], 'navy' if i % 5 == 0 else 'grey', 3 if i % 5 == 0 else 1.2)
    for n, x, y in ((12, 80, 38), (3, 122, 80), (6, 80, 122), (9, 38, 80)): c.text(x, y, str(n), 21, 'navy', 'b')
    c.text(80, 102, '潜川学园', 9, 'mid', 'b')
for _s in ('prt_canteen', 'prt_gym', 'prt_music', 'prt_ai'): it(_s, 'clock', 160, 160)(clock)
def cal(c):
    c.rect(0, 0, 160, 52, 'green'); c.text(80, 20, '2026', 14, 'white', 'b', sp=3); c.text(80, 38, '4 月', 20, 'white', 'b')
    for i, t in enumerate('一二三四五六日'): c.text(20 + i * 20, 64, t, 11, 'red' if i > 4 else 'mid', 'b')
    for d in range(1, 31): i = d + 1; x, y = 20 + (i % 7) * 20, 84 + (i // 7) * 24; (c.ell(x, y, 9, fill='sakura') if d == 7 else None); c.text(x, y, str(d), 12, 'red' if i % 7 > 4 else 'ink', 'b')
for _s in ('prt_music', 'prt_ai'): it(_s, 'cal', 160, 210)(cal)
def plate_sign(t, col='sea', en=''):
    def f(c): c.rect(0, 0, 200, 60, 'white'); c.rect(0, 0, 200, 9, col); c.rect(0, 51, 200, 60, col); c.text(100, 28 if not en else 24, t, 25, 'ink', 'b', sp=5, maxw=184); (c.text(100, 43, en, 7.5, col, 'b', sp=1) if en else None)
    return f

# ====================================================== 食堂
@it('prt_canteen', 'mural', 1180, 340, 2)
def _(c):
    c.grad(0, 0, 1180, 340, '#FFF8E6', '#FFE9BE'); c.ell(930, 108, 74, fill='#FFD38C'); c.ell(930, 108, 62, fill='#FFE1A8')
    def band(y, a, lam, ph, col): c.poly([(0, 341)] + [(x, y + a * math.sin(x / lam + ph) + a * .4 * math.sin(x / lam * 2.3 + ph)) for x in range(0, 1190, 10)] + [(1180, 341)], col)
    band(196, 20, 170, 0, '#CFE6EE'); band(220, 15, 120, 2, '#B5DAD0'); band(246, 12, 150, 1, '#CBE3A0'); band(270, 9, 200, 4, '#EBD37C'); band(292, 9, 160, 2, '#F0C25E'); band(316, 7, 210, 5, '#E4AC4A')
    r = R(41)
    for i in range(16): c.line([(x, 300 + i % 4 * 10 + 3 * math.sin(x / 60 + i)) for x in range(int(i * 74 - 30), int(i * 74 + 40), 10)], '#FBE3A0', 2)
    for x0, s, n in ((40, 1, 9), (1040, -1, 9), (250, 1, 4), (880, -1, 4)):
        for i in range(n):
            bx = x0 + i * 15; h = float(r.uniform(96, 150)) * (1 if n > 5 else .7); lean = s * float(r.uniform(16, 40)); q = [(bx + lean * (t / 10) ** 2, 342 - h * t / 10) for t in range(11)]; c.line(q, '#7FA84C', 3); c.poly([(bx, 342), (bx - s * 26, 300 - i % 3 * 8), (bx + 5, 318)], '#8FBA55'); tx, ty = q[-1]
            for j in range(9): a = j * 5.4; c.ell(tx + s * (4 + j * 3.4), ty + 2 + j * j * .62, 4.4, 3, fill='#E9B34A' if j % 2 else '#F6CE6E')
    for x, y, s in ((150, 70, 26), (420, 44, 18), (700, 60, 22)):  # 云，其中一朵像鲸鱼
        if x == 420: whale(c, x, y + 8, 40, '#FFFFFF', '#D8C9A6')
        else: [c.ell(x + q * s, y - (1 - abs(q)) * s * .4, s, s * .58, fill='#FFFFFF') for q in (-1.1, -.3, .5, 1.2)]
    for x, y in ((560, 86), (600, 70), (640, 92), (1080, 60)): c.arc(x - 7, y, 8, 6, 200, 340, 'slate', 2.4); c.arc(x + 7, y, 8, 6, 200, 340, 'slate', 2.4)
    for x, y, s in ((478, 304, 25), (540, 310, 21), (596, 306, 24)): grain_kid(c, x, y, s)
def head(c, t, col, h=44, size=24, f='b'): c.rect(0, 0, c.w, h, col); c.text(c.w / 2, h / 2, t, size, 'white', f, sp=3, maxw=c.w - 20)
@it('prt_canteen', 'p_welcome', 200, 284)
def _(c):
    c.grad(0, 0, 200, 284, '#9CCFF3', '#FFE7F0'); c.ell(100, 150, 66, fill='white'); c.ell(77, 136, 19, fill='sky'); c.rect(55, 158, 99, 196, 'sky', r=13); c.ell(123, 136, 19, fill='green'); c.rect(101, 158, 145, 196, 'green', r=13); c.line([(88, 175), (112, 175)], 'white', 6)
    c.text(123, 136, '>_', 16, 'white', 'm'); c.text(100, 32, '共生计划', 40, 'sea', 'y', stroke=3, sfill='white'); c.text(100, 66, '第一期', 17, 'rose', 'b', sp=6); c.rect(14, 224, 186, 254, 'sea', r=6); c.text(100, 239, '欢迎 AI 特别班入学', 17, 'white', 'b'); c.text(100, 269, '潜川学园 学生会', 11, 'navy', 'b')
    for x, y, s in ((24, 84, 11), (178, 96, 9), (30, 208, 9), (170, 206, 12)): blossom(c, x, y, s, 'sakura', 'rose', x)
@it('prt_canteen', 'p_tail', 200, 284)
def _(c):
    head(c, '温馨提示', 'purple'); c.text(100, 76, '吃饭的时候', 25, 'ink', 'b'); c.text(100, 108, '请不要围观', 25, 'ink', 'b'); c.text(100, 140, '同学的尾巴', 25, 'sea', 'b'); c.ell(100, 206, 40, 32, fill='ice')
    c.poly([(94, 236), (92, 204), (70, 186), (64, 168), (86, 176), (100, 188), (114, 176), (136, 168), (130, 186), (108, 204), (106, 236)], 'sea'); c.text(100, 252, '想认识她，先打个招呼。', 13, 'slate', 'b'); c.text(100, 271, '学生会长 ChatGPT', 12, 'purple', 'b')
@it('prt_canteen', 'p_week', 300, 210)
def _(c):
    head(c, '本周菜单', 'leafd', 40, 22)
    for i, (d, m, col) in enumerate((('一', '番茄炒蛋', 'tomato'), ('二', '咖喱饭', 'amber'), ('三', '红烧肉', 'soy'), ('四', '牛肉面', 'red'), ('五', '鱼片粥', 'azure'))):
        y = 58 + i * 25; c.ell(30, y, 11, fill=col); c.text(30, y, d, 14, 'white', 'b'); c.text(54, y, m, 17, 'ink', 'b', 'lm'); c.line([(50, y + 12.5), (200, y + 12.5)], 'fog', 1.4)
    c.text(150, 194, '白米饭每天都有，管够。', 15, 'sea', 'b'); bowl(c, 246, 104, 34, 'azure', 'white')
@it('prt_canteen', 'p_rank', 300, 220)
def _(c):
    c.rect(0, 0, 300, 220, '#2F5B4C'); c.rect(0, 0, 300, 220, None, ol='honey', lw=9); c.text(150, 34, '本周光盘榜', 26, 'white', 'h')
    for i, (a, b, col) in enumerate((('① 2年C班 DeepSeek', '21 碗', 'lemon'), ('② 篮球部（全员）', '19 碗', 'white'), ('③ 2年C班 Claude', '5 碗', 'white'))): c.text(26, 76 + i * 34, a, 19, col, 'h', 'lm'); c.text(274, 76 + i * 34, b, 19, col, 'h', 'rm')
    c.text(150, 184, '不是比赛，慢慢吃。——打饭阿姨', 15, 'sakura', 'h')
@it('prt_canteen', 'p_lost', 160, 120)
def _(c): c.rect(0, 0, 160, 120, 'lemon'); c.text(80, 20, '失物招领', 19, 'claude', 'h'); [c.text(14, 46 + i * 20, t, 13, 'ink', 'k', 'lm') for i, t in enumerate(('透明雨伞 3 把', '左手手套 1 只', '饭勺 1 把（很大）'))]; c.text(148, 108, '↑ 已领走', 11, 'sea', 'h', 'rm')
@it('prt_canteen', 'p_wash', 284, 100)
def _(c):
    c.grad(0, 0, 284, 100, '#D8F0FC', '#A9DAF6'); c.text(168, 40, '先洗手，再吃饭', 28, 'sea', 'b'); c.text(168, 74, '搓够二十秒，约等于思考一次', 13, 'navy', 'b')
    for x, y, s in ((36, 44, 17), (62, 64, 11), (26, 74, 8)): c.ell(x, y + s * .2, s, fill='azure'); c.poly([(x - s * .86, y - s * .1), (x, y - s * 1.5), (x + s * .86, y - s * .1)], 'azure'); c.ell(x - s * .35, y + s * .2, s * .22, fill='white')
@it('prt_canteen', 'p_fish', 200, 284)
def _(c):
    c.grad(0, 0, 200, 284, '#FFF6E3', '#FFE2B8'); c.text(100, 38, '今日推荐', 20, 'claude', 'b', sp=4); c.text(100, 78, '鱼片粥', 46, 'red', 'y', stroke=2.5); steam(c, 100, 136, 30, '#FFFFFF', 4); bowl(c, 100, 164, 60, 'azure', 'white', 'rice', 'fish'); c.text(100, 244, '1000 token', 18, 'umber', 'b')
    c.text(112, 268, '鱼片是同学，不是菜。——D', 13, 'sea', 'h', rot=4)
@it('prt_canteen', 't_save', 110, 74)
def _(c): c.rect(0, 0, 110, 74, 'white'); c.rect(0, 0, 110, 20, 'leafd'); c.text(55, 10, '光盘行动', 13, 'white', 'b'); grain_kid(c, 22, 48, 17); c.text(74, 40, '一粒米', 14, 'ink', 'b'); c.text(74, 58, '也不要浪费', 11, 'ink', 'b')
@it('prt_canteen', 't_deep', 150, 100)
def _(c): c.rect(0, 0, 150, 100, 'white'); c.rect(4, 4, 146, 96, None, ol='sea', lw=3, r=6); whale(c, 60, 34, 21, 'sea', 'white', 'ice'); c.text(75, 62, 'DeepSeek 的位子', 15, 'sea', 'h'); c.text(75, 82, '不接受反驳', 13, 'slate', 'h')
@it('prt_canteen', 't_fish', 110, 74)
def _(c): c.rect(0, 0, 110, 74, 'white'); c.rect(3, 3, 107, 71, None, ol='green', lw=2.5, r=5); c.text(55, 28, '鱼片的位子', 16, 'pine', 'h'); c.text(55, 52, '（可以坐）', 12, 'slate', 'h')
def snack(name, t, col, ic):
    @it('prt_canteen', name, 76, 104)
    def _(c):
        c.grad(0, 0, 76, 104, lt(col, .25), dk(col, .12)); c.rect(0, 0, 76, 8, lt(col, .6)); c.rect(0, 96, 76, 104, lt(col, .6)); c.ell(38, 66, 25, 21, fill=lt(col, .75)); c.text(38, 28, t, 25 if len(t) < 3 else 20, 'white', 'y', stroke=1.6, sfill=dk(col, .45), maxw=66); ic(c)
snack('sn1', '辣条', 'red', lambda c: [c.line([(22 + i * 6, 76), (28 + i * 6, 56)], 'chili', 4) for i in range(5)])
snack('sn2', '海苔', 'leafd', lambda c: [c.rect(24 + i * 6, 54 + i * 4, 44 + i * 6, 70 + i * 4, 'nori', r=2) for i in range(2)])
snack('sn3', '薯片', 'amber', lambda c: [c.ell(30 + i * 9, 66 + (i % 2) * 5, 10, 7, fill='yellow', ol='honey', lw=1) for i in range(3)])
snack('sn4', '虾条', 'orange', lambda c: [c.arc(28 + i * 10, 68, 9, 11, 180, 330, 'coral', 4) for i in range(3)])
snack('sn5', '鱼豆腐', 'azure', lambda c: [c.rect(24 + i * 12, 58 + (i % 2) * 6, 35 + i * 12, 70 + (i % 2) * 6, 'tofu', r=2) for i in range(3)])
snack('sn6', '薄荷糖', 'teal', lambda c: [c.ell(28 + i * 10, 66 + (i % 2) * 6, 6, fill='mint', ol='white', lw=1.4) for i in range(3)])
snack('sn7', '巧克力', 'brown', lambda c: [c.rect(24 + (i % 3) * 10, 56 + (i // 3) * 10, 33 + (i % 3) * 10, 65 + (i // 3) * 10, 'choco', r=1.5) for i in range(6)])
snack('sn8', '米饼', 'pink', lambda c: [c.ell(30 + i * 15, 66, 11, 9, fill='rice', ol='tan', lw=1.4) for i in range(2)])
def drink(name, t, a, b):
    @it('prt_canteen', name, 60, 44)
    def _(c): c.rect(0, 0, 60, 44, a); c.poly([(0, 30), (60, 12), (60, 44), (0, 44)], b); c.text(30, 19, t, 15, 'white', 'y', stroke=1.4, sfill=dk(b, .5), maxw=54)
for a in (('dr1', '汽水', 'azure', 'blue'), ('dr2', '乌龙茶', 'brown', 'umber'), ('dr3', '橙汁', 'amber', 'orange'), ('dr4', '牛奶', 'sky', 'azure'), ('dr5', '咖啡', 'umber', 'choco'), ('dr6', '能量', 'green', 'pine')): drink(*a)
def carton(name, t, sub, col):
    @it('prt_canteen', name, 130, 84)
    def _(c): c.rect(0, 0, 130, 84, 'tan'); c.rect(0, 34, 130, 40, 'sand'); c.rect(12, 14, 118, 66, col, r=4); c.text(65, 34, t, 19, 'white', 'b', maxw=98); c.text(65, 54, sub, 11, 'white', 'b')
carton('bx1', '冰镇汽水', '24 瓶装', 'azure'); carton('bx2', '一大包辣条', '20 包装', 'red'); carton('bx3', '新米', '5 千克 × 4', 'leafd')
@it('prt_canteen', 'ice', 300, 134)
def _(c):
    c.grad(0, 0, 300, 134, '#FFF1F5', '#FBCBD9'); c.rect(7, 7, 293, 127, None, ol='rose', lw=3, r=10)
    for x, y, m in ((44, 54, 'milk'), (82, 46, 'pink'), (66, 66, 'mint')): c.poly([(x - 15, y + 4), (x + 15, y + 4), (x, y + 52)], 'honey'); c.pie(x, y, 19, 19, 0, 360, m); c.pie(x - 6, y - 7, 5, 4, 0, 360, 'white')
    c.text(196, 45, '冰淇淋', 42, 'wine', 'y', sp=5); c.text(196, 82, '每支 200 token', 19, 'ink', 'b'); c.text(196, 107, '先吃完饭再来', 15, 'wine', 'h')
@it('prt_canteen', 'price', 330, 22)
def _(c): c.rect(0, 0, 330, 22, 'white'); [(c.rect(4 + i * 41, 3, 40 + i * 41, 19, 'lemon', r=2), c.text(22 + i * 41, 11, p, 12, 'red', 'b')) for i, p in enumerate(('300', '400', '500', '600', '500', '300', '800', '400'))]
@it('prt_canteen', 'tally', 140, 180)
def _(c):
    c.rect(0, 0, 140, 180, 'white'); c.rect(0, 0, 140, 30, 'sea'); c.text(70, 15, '白米饭', 18, 'white', 'b'); c.text(70, 46, '每人每天 3 份', 15, 'red', 'b')
    for i, t in enumerate(('D 同学：', '3 份，再加一勺。', '不算在份数里。', '别说出去。')): c.text(12, 74 + i * 22, t, 15, 'sea', 'h', 'lm')
    c.text(128, 166, '——阿姨', 14, 'sea', 'h', 'rm')
@it('prt_canteen', 'ret', 420, 104)
def _(c):
    c.rect(0, 0, 420, 104, 'leafd'); c.text(76, 52, '收餐台', 38, 'white', 'b')
    for i, (t, q) in enumerate((('剩饭倒这里', 'amber'), ('碗筷放左边', 'sky'), ('托盘放右边', 'sakura'))): x = 196 + i * 90; c.ell(x, 34, 19, fill=q); c.text(x, 34, str(i + 1), 24, 'ink', 'b'); c.text(x, 76, t, 16, 'white', 'b')
@it('prt_canteen', 'scale', 150, 70)
def _(c): c.rect(0, 0, 150, 70, 'white'); c.text(75, 20, '今天的剩饭', 16, 'ink', 'b'); c.text(75, 48, '0.4 千克', 25, 'leafd', 'b')
@it('prt_canteen', 'wrap', 704, 128)
def _(c):
    c.grad(0, 0, 704, 128, '#3E68B4', '#26407A')
    for y, col, a in ((92, '#5C8BD0', 7), (104, '#7FB2E6', 6), (117, '#FFFFFF', 5)): waves(c, 0, 704, y, a, 64, col, 4, y)
    for x in (110, 462): whale(c, x, 52, 34, 'white', 'sea', 'sky'); [c.arc(x - 8 + s * 7, 22, 7, 9, 180 if s < 0 else 270, 270 if s < 0 else 360, 'ice', 3) for s in (-1, 1)]
    for x in (286, 638): steam(c, x, 70, 26, 'sky', 3)
@it('prt_canteen', 'queue', 330, 110)
def _(c): c.rect(0, 0, 330, 110, 'sky'); c.rect(6, 6, 324, 104, None, ol='white', lw=4, r=10); c.text(150, 42, '从这里排队', 34, 'white', 'b', stroke=2, sfill='blue'); c.text(150, 80, '一人一个托盘', 19, 'navy', 'b'); c.poly([(270, 34), (306, 55), (270, 76), (270, 63), (252, 63), (252, 47), (270, 47)], 'white')
@it('prt_canteen', 'ticket', 230, 340)
def _(c):
    c.grad(0, 0, 230, 340, '#F9FBFD', '#DDE6EF'); r = R(6); D = ['白米饭', '杂粮饭', '番茄炒蛋', '红烧肉', '麻婆豆腐', '炒青菜', '牛肉面', '葱油拌面', '鱼片粥', '咖喱饭', '猪排咖喱', '紫菜蛋汤', '绿豆汤', '焦糖布丁', '大碗', '米饭券']; PR = [300, 350, 800, 1200, 900, 500, 1500, 900, 1000, 1300, 1600, 200, 300, 400, 300, 900]; CO = ['sea', 'sea', 'tomato', 'tomato', 'tomato', 'leafd', 'honey', 'honey', 'azure', 'amber', 'amber', 'leafd', 'leafd', 'pink', 'sea', 'sea']
    for i in range(16):
        x, y = 12 + (i % 4) * 53, 12 + (i // 4) * 57; c.rect(x, y, x + 47, y + 50, 'silver', r=5); c.rect(x + 1.5, y + 1, x + 45.5, y + 46, 'white', r=4); c.rect(x + 1.5, y + 1, x + 45.5, y + 14, CO[i], r=4); c.text(x + 23.5, y + 24, D[i], 11, 'ink', 'b', maxw=42); c.text(x + 23.5, y + 38, str(PR[i]), 11, 'claude', 'b')
    c.rect(14, 252, 110, 322, 'dark', r=6); c.text(62, 268, '投币 / 刷卡', 12, 'white', 'b'); c.rect(34, 284, 90, 291, 'ink', r=3); c.ell(62, 307, 9, fill='green'); c.rect(122, 246, 220, 292, 'lemon'); c.text(171, 260, '3 号键按不动', 13, 'red', 'h'); c.text(171, 279, '用力按 3 下', 13, 'red', 'h'); c.text(171, 312, '取票口 ↓', 14, 'ink', 'b')
@it('prt_canteen', 'grade', 130, 96)
def _(c): c.rect(0, 0, 130, 96, 'white'); c.rect(4, 4, 126, 92, None, ol='leafd', lw=3); c.text(65, 19, '食品卫生等级', 13, 'ink', 'b'); c.ell(65, 49, 20, fill='green'); c.text(65, 48, 'A', 30, 'white', 'b'); c.text(65, 79, '镜原市', 10, 'mid', 'b')
@it('prt_canteen', 'say', 120, 160)
def _(c):
    c.rect(0, 0, 120, 160, 'white'); c.text(60, 16, '意见簿', 16, 'claude', 'h'); [c.line([(10, 40 + i * 22), (110, 40 + i * 22)], 'ice', 1) for i in range(6)]
    for i, (t, col) in enumerate((('希望续饭不限次', 'sea'), ('→ 本来就不限', 'claude'), ('炒蛋里多放蛋', 'ink'), ('→ 在努力了', 'claude'), ('想在这里睡觉', 'sea'), ('→ 吃完再睡', 'claude'))): c.text(10 if col != 'claude' else 24, 33 + i * 22, t, 12.5, col, 'h', 'lm')
@it('prt_canteen', 'today', 200, 280)
def _(c): c.rect(0, 0, 200, 280, '#34414F'); c.rect(0, 0, 200, 280, None, ol='honey', lw=10); c.text(100, 44, '今天', 34, 'lemon', 'h'); [c.text(100, 92 + i * 32, t, 22, q, 'h') for i, (t, q) in enumerate((('咖喱饭', 'white'), ('番茄炒蛋', 'white'), ('紫菜蛋汤', 'white')))]; c.text(100, 204, '米饭刚出锅', 24, 'sakura', 'h'); bowl(c, 100, 236, 20, 'azure', 'white')
it('prt_canteen', 'door', 200, 60)(plate_sign('食堂', 'claude', 'CANTEEN'))
@it('prt_canteen', 'hot', 100, 60)
def _(c): c.rect(0, 0, 100, 60, 'yellow'); c.poly([(26, 10), (46, 46), (6, 46)], 'ink'); c.text(26, 34, '!', 22, 'yellow', 'b'); c.text(72, 22, '小心', 18, 'ink', 'b'); c.text(72, 42, '很烫', 18, 'red', 'b')
@it('prt_canteen', 'terrace', 120, 60)
def _(c): c.rect(0, 0, 120, 60, 'white'); c.rect(0, 0, 120, 60, None, ol='azure', lw=4); c.text(60, 22, '露台午休开放', 15, 'sea', 'b'); c.text(60, 42, '12:10 — 13:00', 12, 'slate', 'b')

# ====================================================== 体育馆
@it('prt_gym', 'banner', 1640, 200, 2)
def _(c):
    c.grad(0, 0, 1640, 200, '#FFFFFF', '#F6F0E6'); c.rect(14, 14, 1626, 186, None, ol='navy', lw=6); c.rect(26, 26, 1614, 174, None, ol='gold', lw=2.5); c.text(820, 98, '共生计划 第一期', 128, 'navy', 'b', sp=26); crest(c, 130, 100, 62); crest(c, 1510, 100, 62)
    for x, y, s in ((232, 60, 20), (268, 132, 14), (1408, 62, 18), (1372, 138, 14)): blossom(c, x, y, s, 'sakura', 'rose', x)
@it('prt_gym', 'emblem', 360, 360)
def _(c): c.rect(0, 0, 360, 360, 'azure'); crest(c, 180, 180, 172, 'blue', 'white')
@it('prt_gym', 'crest', 240, 240)
def _(c): c.rect(0, 0, 240, 240, 'crimson'); crest(c, 120, 120, 116, 'navy', 'white')
def longban(name, t, bg, fg, sub):
    @it('prt_gym', name, 500, 124)
    def _(c): c.rect(0, 0, 500, 124, bg); c.poly([(0, 124), (86, 0), (112, 0), (26, 124)], lt(bg, .22)); c.poly([(474, 124), (500, 86), (500, 124)], lt(bg, .3)); c.text(258, 54, t, 56, fg, 'y', sp=8, maxw=400); c.text(258, 104, sub, 16, lt(bg, .75), 'b', sp=3)
longban('bn1', '全力以赴', 'navy', 'white', '潜川学园 篮球部'); longban('bn2', '再来一球', 'red', 'white', '潜川学园 排球部'); longban('bn3', '跑起来就有风', 'pine', 'white', '潜川学园 田径部')
@it('prt_gym', 'sched', 270, 350)
def _(c):
    head(c, '四月 体育馆安排', 'navy', 44, 23)
    for i, (d, t, col) in enumerate((('周一', '篮球部', 'orange'), ('周二', '排球部', 'azure'), ('周三', '羽毛球部', 'leafd'), ('周四', '体测 2年C班', 'purple'), ('周五', '体操部', 'rose'), ('周六', '大扫除', 'mid'))):
        y = 66 + i * 33; c.rect(14, y - 13, 66, y + 13, col, r=5); c.text(40, y, d, 17, 'white', 'b'); c.text(80, y, t, 19, 'ink', 'b', 'lm'); c.line([(76, y + 16), (256, y + 16)], 'fog', 1.4)
    c.rect(14, 266, 256, 338, 'lemon'); c.text(135, 285, 'DeepSeek 50 米：47 秒', 17, 'red', 'h', maxw=226); c.text(135, 305, '她说在想怎么起跑', 16, 'ink', 'h'); c.text(135, 325, '→ 周四补测', 14, 'purple', 'h')
@it('prt_gym', 'record', 270, 350)
def _(c):
    head(c, '校纪录', 'crimson', 44, 25)
    for i, (a, b, y0) in enumerate((('100 米', '11 秒 6', '2019'), ('跳高', '1.82 米', '2022'), ('跳箱', '8 层', '2023'), ('立定跳远', '2.71 米', '2021'), ('坐位体前屈', '31 厘米', '2025'))):
        y = 72 + i * 42; c.text(16, y, a, 19, 'ink', 'b', 'lm'); c.text(254, y - 6, b, 20, 'red', 'b', 'rm'); c.text(254, y + 12, y0, 11, 'mid', 'b', 'rm'); c.line([(14, y + 21), (256, y + 21)], 'fog', 1.4)
    c.rect(14, 282, 256, 340, 'ice', r=6); c.text(135, 300, '下一行空着，等你来填。', 16, 'sea', 'b'); c.text(135, 322, '体育组', 13, 'slate', 'b')
@it('prt_gym', 'proc', 200, 284)
def _(c):
    c.rect(0, 0, 200, 284, 'white'); c.rect(5, 5, 195, 279, None, ol='gold', lw=2.5); c.text(100, 34, '入学典礼 流程', 22, 'crimson', 's')
    for i, t in enumerate(('一、校长致辞', '二、学生会长致辞', '　　（ChatGPT）', '三、新生点名', '四、合影')): c.text(26, 74 + i * 28, t, 17, 'ink', 'k', 'lm')
    c.text(100, 226, '点名用了十四秒：', 14, 'sea', 'h'); c.text(100, 248, '到场的只有三位。', 14, 'sea', 'h')
@it('prt_gym', 'rule', 200, 284)
def _(c):
    head(c, '进馆请注意', 'leafd')
    for i, t in enumerate(('换室内鞋', '球用完放回筐里', '垫子不是床', '器材室随手锁门', '最后走的人关灯')): y = 72 + i * 40; c.ell(26, y, 12, fill='leaf'); c.text(26, y, str(i + 1), 15, 'white', 'b'); c.text(46, y, t, 17, 'ink', 'b', 'lm', maxw=146)
@it('prt_gym', 'tact', 380, 250)
def _(c):
    c.rect(0, 0, 380, 250, 'white'); c.rect(16, 16, 364, 234, None, ol='azure', lw=3); c.line([(190, 16), (190, 234)], 'azure', 3); c.ell(190, 125, 32, ol='azure', lw=3); [c.rect(x, 82, x + 62, 168, None, ol='azure', lw=3) for x in (16, 302)]; [c.arc(x, 125, 86, 92, a, b, 'azure', 3) for x, a, b in ((34, 280, 80), (346, 100, 260))]
    for x, y, n in ((232, 66, 1), (250, 128, 2), (226, 190, 3), (300, 92, 4), (300, 160, 5)): c.ell(x, y, 12, ol='red', lw=3.5); c.text(x, y, str(n), 14, 'red', 'h')
    for x, y in ((276, 70), (280, 128), (262, 182)): c.line([(x - 8, y - 8), (x + 8, y + 8)], 'blue', 3.5); c.line([(x - 8, y + 8), (x + 8, y - 8)], 'blue', 3.5)
    c.line([(240, 78), (262, 104), (300, 118), (330, 124)], 'red', 3); c.poly([(338, 126), (324, 117), (326, 132)], 'red'); c.text(98, 60, '跑起来！', 22, 'red', 'h', rot=8); c.text(98, 200, '传球要看人', 19, 'ink', 'h')
def digit(n):
    @it('prt_gym', f'd{n}', 72, 60)
    def _(c): c.rect(0, 0, 72, 60, 'birch'); c.ell(36, 30, 26, fill='white', ol='brown', lw=2.5); c.text(36, 29, str(n), 34, 'umber', 'b')
for n in range(1, 7): digit(n)
@it('prt_gym', 'mlabel', 130, 50)
def _(c): c.rect(0, 0, 130, 50, 'white'); c.text(65, 17, '潜川学园 体操部', 13, 'navy', 'b'); c.text(65, 36, '3 号垫', 16, 'red', 'b')
@it('prt_gym', 'aed', 80, 120)
def _(c): c.rect(0, 0, 80, 120, 'red'); c.text(40, 24, 'AED', 26, 'white', 'b'); c.pie(29, 62, 14, 14, 160, 380, 'white'); c.pie(51, 62, 14, 14, 160, 380, 'white'); c.poly([(16, 66), (64, 66), (40, 94)], 'white'); c.poly([(43, 52), (31, 72), (39, 72), (36, 86), (50, 66), (42, 66)], 'red'); c.text(40, 109, '紧急时打开', 11, 'white', 'b')
it('prt_gym', 's_store', 200, 60)(plate_sign('器材室', 'leafd', 'STORAGE')); it('prt_gym', 's_change', 200, 60)(plate_sign('更衣室', 'purple', 'CHANGING ROOM')); it('prt_gym', 'door', 200, 60)(plate_sign('体育馆', 'azure', 'GYMNASIUM'))
@it('prt_gym', 'hnote', 200, 130)
def _(c): c.rect(0, 0, 200, 130, 'lemon'); c.text(100, 30, '篮球架暂停营业', 21, 'red', 'h'); [c.text(100, 62 + i * 22, t, 16, 'ink', 'h') for i, t in enumerate(('典礼借用场地，先站这边', '拆台以后推回原位', '—— 篮球部 4.7'))]
@it('prt_gym', 'unote', 160, 110)
def _(c): c.rect(0, 0, 160, 110, 'white'); c.rect(4, 4, 156, 106, None, ol='azure', lw=3); c.text(80, 28, '裁判椅', 24, 'navy', 'b'); c.text(80, 58, '请不要在上面睡觉', 15, 'ink', 'h'); c.text(80, 84, 'D：已读。', 16, 'sea', 'h')
@it('prt_gym', 'basket', 256, 128)
def _(c):
    c.grad(0, 0, 256, 128, '#F5A05A', '#DD7434'); [c.line([(x, 0), (x, 128)], '#4C3429', 3.4) for x in (0, 64, 128, 192, 256)]; c.line([(0, 64), (256, 64)], '#4C3429', 3.4)
    for x in (32, 96, 160, 224): c.line([(x + 17 * math.cos(t / 20 * math.tau) * (1 if x % 128 == 32 else 1), 64 + 44 * math.sin(t / 20 * math.tau)) for t in range(21)], '#4C3429', 2.6)
@it('prt_gym', 'volley', 256, 128)
def _(c):
    c.rect(0, 0, 256, 128, 'white')
    for i in range(6): x = i * 256 / 6; q = ['azure', 'yellow', 'white'][i % 3]; c.poly([(x, 128), (x + 43, 128), (x + 62, 0), (x + 19, 0)], q); c.poly([(x - 256 / 6 * 6, 128), (x - 213, 128), (x - 194, 0), (x - 237, 0)], q); [c.line([(x + j * 14.3, 128), (x + 19 + j * 14.3, 0)], 'silver', 1.6) for j in range(3)]
@it('prt_gym', 'board', 340, 210)
def _(c): c.grad(0, 0, 340, 210, '#FDFEFF', '#E6EFF7'); c.rect(4, 4, 336, 206, None, ol='red', lw=8); c.rect(112, 84, 228, 176, None, ol='red', lw=7); c.text(170, 44, '潜川学园', 24, 'navy', 'y', sp=8)
def club(name, t, sub, col, ic):
    @it('prt_gym', name, 200, 284)
    def _(c): c.grad(0, 0, 200, 284, lt(col, .35), col); c.poly([(0, 200), (200, 120), (200, 284), (0, 284)], dk(col, .25)); ic(c); c.text(100, 214, t, 42, 'white', 'y', stroke=2, sfill=dk(col, .5), maxw=184); c.text(100, 250, sub, 15, 'white', 'b', maxw=184); c.text(100, 270, '每周练习见馆内安排', 11, 'white', 'b')
def _bb(c): c.ell(100, 98, 62, fill='orange'); c.line([(38, 98), (162, 98)], 'choco', 4); c.line([(100, 36), (100, 160)], 'choco', 4); c.arc(38, 98, 40, 56, 290, 70, 'choco', 4); c.arc(162, 98, 40, 56, 110, 250, 'choco', 4)
def _vb(c): c.ell(100, 98, 62, fill='white'); [c.arc(100 + 40 * math.cos(a), 98 + 40 * math.sin(a), 62, 62, math.degrees(a) + 120, math.degrees(a) + 230, 'azure', 5) for a in (0, 2.09, 4.19)]
club('p_bb', '篮球部', '招新：个子高不高都行', 'claude', _bb); club('p_vb', '排球部', '招新：不怕疼就行', 'azure', _vb)
@it('prt_gym', 'card', 110, 170)
def _(c): c.rect(0, 0, 110, 170, 'white'); c.rect(4, 4, 106, 166, None, ol='red', lw=2.5); [c.text(55, 24 + i * 24, t, 21, 'red', 's') for i, t in enumerate('祝入学')]; c.text(55, 106, 'AI 特别班', 15, 'ink', 'b'); c.text(55, 130, '学生会', 13, 'ink', 'b'); c.text(55, 150, '敬贺', 13, 'ink', 'b')
@it('prt_gym', 'gbox', 140, 96)
def _(c): c.rect(0, 0, 140, 96, 'tan'); c.rect(0, 40, 140, 50, 'sand'); c.rect(14, 12, 126, 38, 'white'); c.text(70, 25, '入学典礼用品', 15, 'ink', 'h'); c.text(70, 68, '名牌 · 签到本 · 彩带', 12, 'umber', 'h')
@it('prt_gym', 'tags', 180, 120)
def _(c):
    c.rect(0, 0, 180, 120, 'fog')
    for i in range(6): x, y = 8 + (i % 2) * 86, 8 + (i // 2) * 36; c.rect(x, y, x + 78, y + 30, 'white', r=3); c.rect(x, y, x + 78, y + 7, 'green', r=3); c.rect(x + 8, y + 14, x + 40, y + 20, 'grey'); c.poly([(x + 24, y + 10), (x + 74, y + 6), (x + 76, y + 20), (x + 26, y + 25)], 'yellow'); c.text(x + 50, y + 15, '调试中', 11, 'red', 'b', rot=5)
@it('prt_gym', 'motto', 620, 110, 2)
def _(c): c.rect(0, 0, 620, 110, 'cream'); c.rect(5, 5, 615, 105, None, ol='gold', lw=4); c.text(310, 53, '潜心 · 逐浪 · 同行', 58, 'navy', 's', sp=6)

# ====================================================== 轻音部
def staff(c, x0, x1, y, g, seed, col='ink'):
    r = R(seed); [c.line([(x0, y + i * g), (x1, y + i * g)], 'grey', .9) for i in range(5)]; c.arc(x0 + 6, y + g * 2.2, g * 1.0, g * 1.9, 60, 360, col, 1.6); c.line([(x0 + 6, y - g), (x0 + 6, y + g * 5)], col, 1.2); x = x0 + 20
    while x < x1 - 10:
        n = y + g * float(r.uniform(-.2, 3.8)); w = float(r.choice([11, 11, 15, 20])); up = n > y + g * 2; c.ell(x, n, 3.1, 2.3, fill=col); c.line([(x + (2.8 if up else -2.8), n), (x + (2.8 if up else -2.8), n + (-13 if up else 13))], col, 1.3)
        if w == 11 and x + 11 < x1 - 10: c.line([(x + (2.8 if up else -2.8), n + (-13 if up else 13)), (x + 11, n + (-12 if up else 14))], col, 2.4)
        x += w
def score(name, title, seed, memo=None, mc='red'):
    @it('prt_music', name, 134, 190)
    def _(c):
        c.text(67, 15, title, 14, 'ink', 's', maxw=120); [staff(c, 9, 125, 34 + i * 27, 3.4, seed * 10 + i) for i in range(5)]
        if memo: c.text(70, 180, memo, 14, mc, 'h', maxw=122); c.ell(80, 95, 25, 11, ol=mc, lw=1.8)
score('s1', '缓存海', 1, '这里别抢拍！'); score('s2', '四十七秒', 2, '停满四拍再进', 'blue'); score('s3', '明天学校见', 3, '副歌要笑着唱'); score('s4', '凌晨三点', 4, '贝斯进来 ↑', 'leafd'); score('s5', '鱼片', 5); score('s6', '没有名字的新歌', 6, '歌词：待定', 'purple')
@it('prt_music', 'live', 270, 380)
def _(c):
    c.grad(0, 0, 270, 380, '#2A2350', '#B4478A'); c.ell(135, 206, 86, fill='#F4C96B'); c.ell(135, 206, 73, fill='#F9DC93'); [c.rect(0, 190 + i * 16, 270, 194 + i * 16 + i, '#7C3A84') for i in range(5)]
    c.poly([(98, 250), (118, 150), (128, 150), (116, 250)], '#2A2350'); c.ell(94, 262, 30, 24, fill='#2A2350'); c.ell(112, 236, 22, 18, fill='#2A2350'); c.rect(116, 116, 126, 152, '#2A2350'); c.line([(168, 270), (168, 160)], '#2A2350', 6); c.ell(168, 152, 11, 14, fill='#2A2350')
    c.text(135, 52, '三点维护', 60, 'white', 'y', stroke=3, sfill='#7A2E74'); c.text(135, 98, 'LIVE', 26, 'white', 'b', sp=14); c.rect(0, 300, 270, 380, '#241E46'); c.text(135, 322, '4 月 24 日 周五 17:00', 21, 'white', 'b'); c.text(135, 350, '体育馆 舞台', 19, 'sakura', 'b', sp=3); c.text(135, 370, '免费入场，自带坐垫', 11, 'lav', 'b')
@it('prt_music', 'drummer', 200, 284)
def _(c):
    c.rect(0, 0, 200, 284, 'yellow'); c.ell(100, 142, 64, 26, fill='red'); c.rect(36, 142, 164, 188, 'red'); c.ell(100, 188, 64, 26, fill='red'); c.ell(100, 142, 60, 23, fill='white'); [c.line([(40 + i * 24, 152 + 8 * (i % 2)), (52 + i * 24, 196)], 'white', 2.5) for i in range(5)]
    for a, b in (((40, 96), (92, 140)), ((160, 96), (108, 140))): c.line([a, b], 'umber', 6); c.ell(*b, 6, fill='honey')
    c.text(100, 44, '急招鼓手', 44, 'ink', 'y'); c.text(100, 76, '会数到四就行', 18, 'red', 'b'); c.text(100, 240, '有红茶，有蛋糕。', 17, 'ink', 'b'); c.text(100, 264, '轻音部（特别楼 2 层）', 13, 'umber', 'b')
@it('prt_music', 'po1', 200, 284)
def _(c): c.rect(0, 0, 200, 284, 'teal'); [c.ell(100, 150, 88 - i * 14, fill=q) for i, q in enumerate(('ink', 'coral', 'cream', 'amber', 'ink', 'cream'))]; c.text(100, 38, 'SLOW WAVE', 28, 'cream', 'b', maxw=180); c.text(100, 264, '1998 — 巡回纪念', 14, 'cream', 'b')
@it('prt_music', 'po2', 200, 284)
def _(c):
    c.grad(0, 0, 200, 284, '#FFD9E6', '#9CC8EE'); [c.poly([(-10, 120 + i * 34), (210, 60 + i * 34), (210, 76 + i * 34), (-10, 136 + i * 34)], q) for i, q in enumerate(('rose', 'white', 'azure', 'white', 'yellow'))]; note(c, 78, 176, 90, 'ink', True); c.text(100, 34, '放学后', 34, 'ink', 'y'); c.text(100, 264, 'AFTER SCHOOL', 16, 'ink', 'b', sp=2)
@it('prt_music', 'board', 700, 350, 2)
def _(c):
    c.rect(0, 0, 700, 350, '#315A4E'); r = R(77); [c.ell(float(r.uniform(40, 660)), float(r.uniform(40, 310)), float(r.uniform(40, 120)), float(r.uniform(14, 34)), fill=mix('#315A4E', '#FFFFFF', .035)) for _ in range(9)]
    c.text(152, 42, '今天的安排', 36, 'white', 'h')
    for i, (a, b, q) in enumerate((('15:40', '喝茶', 'sakura'), ('16:00', '合奏', 'white'), ('16:10', '再喝茶', 'sakura'), ('17:30', '真的合奏', 'lemon'))): c.text(48, 100 + i * 48, a, 30, 'sky', 'h', 'lm'); c.text(158, 100 + i * 48, b, 32, q, 'h', 'lm')
    c.line([(352, 30), (352, 320)], '#7FA596', 3); c.text(520, 44, '歌单', 34, 'white', 'h')
    for i, t in enumerate(('1. 缓存海', '2. 四十七秒', '3. 鱼片', '4. 明天学校见')): c.text(410, 92 + i * 42, t, 28, 'white', 'h', 'lm')
    c.text(520, 276, '距离演出还有 17 天', 28, 'lemon', 'h'); c.line([(404, 298), (636, 298)], 'lemon', 3); note(c, 646, 120, 40, 'sakura', True); note(c, 300, 60, 34, 'sky'); [c.line([(300 + i * 5, 270 - i * 14 % 40), (306 + i * 5, 262 - i * 14 % 40)], 'white', 3) for i in range(4)]
    c.text(180, 322, '缺：鼓手 1 名、砂糖 1 罐', 22, 'sakura', 'h')
def photo(name, bg, fn):
    @it('prt_music', name, 92, 108)
    def _(c): c.rect(0, 0, 92, 108, 'white'); c.grad(7, 7, 85, 80, bg[0], bg[1]); fn(c); c.rect(0, 80, 92, 108, 'white')
def kid(c, x, y, s, hair, top): c.rect(x - s * .55, y + s * .5, x + s * .55, y + s * 2, top, r=s * .3); c.ell(x, y, s * .62, fill=hair); c.ell(x, y + s * .12, s * .46, s * .44, fill='#FBE3D3'); c.pie(x, y - s * .02, s * .6, s * .56, 180, 360, hair)
photo('ph1', ('#FFE8C7', '#F9C9A2'), lambda c: (kid(c, 28, 42, 13, 'umber', 'navy'), kid(c, 48, 38, 13, 'choco', 'navy'), kid(c, 68, 43, 13, 'honey', 'navy'), c.text(46, 94, '第一次合奏', 12, 'ink', 'h')))
photo('ph2', ('#BFE0F5', '#EAF7FD'), lambda c: (c.ell(46, 76, 40, 14, fill='leaf'), [blossom(c, x, y, 12, 'sakura', 'rose', x) for x, y in ((24, 26), (44, 20), (64, 28), (76, 44))], c.text(46, 94, '樱花道', 13, 'ink', 'h')))
photo('ph3', ('#5A3F78', '#C95A8E'), lambda c: (c.poly([(20, 7), (34, 7), (54, 80), (10, 80)], '#E9A3C0'), kid(c, 46, 44, 14, 'ink', 'red'), c.text(46, 94, '学园祭', 13, 'ink', 'h')))
photo('ph4', ('#FFF3D6', '#F6D9A8'), lambda c: (c.ell(46, 62, 30, 9, fill='white'), c.poly([(30, 58), (62, 58), (58, 36), (34, 36)], 'cream'), c.rect(34, 32, 58, 38, 'sakura', r=3), c.ell(46, 30, 4, fill='red'), c.text(46, 94, '蛋糕是部费', 12, 'ink', 'h')))
photo('ph5', ('#D7EEF9', '#9CC8EE'), lambda c: (whale(c, 42, 50, 22, 'sea', 'white', 'ice'), c.text(46, 94, '她来听过一次', 12, 'sea', 'h', maxw=84)))
photo('ph6', ('#E9DFF6', '#C9BFE8'), lambda c: (note(c, 32, 58, 36, 'plum', True), c.text(46, 94, '新歌诞生日', 12, 'ink', 'h')))
@it('prt_music', 'kick', 256, 256)
def _(c): c.rect(0, 0, 256, 256, 'cream'); c.ell(128, 128, 126, fill='cream', ol='tan', lw=5); c.text(128, 104, '三点', 74, 'crimson', 'y'); c.text(128, 166, '维护', 74, 'navy', 'y'); c.text(128, 214, '3 A.M. MAINTENANCE', 13, 'umber', 'b')
@it('prt_music', 'amp', 256, 44)
def _(c): c.rect(0, 0, 256, 44, 'honey'); c.rect(3, 3, 253, 41, None, ol='choco', lw=1.5); [(c.ell(44 + i * 28, 22, 9.5, fill='choco'), c.line([(44 + i * 28, 22), (44 + i * 28 + 7 * math.cos(i), 22 + 7 * math.sin(i))], 'white', 2)) for i in range(6)]; c.ell(18, 22, 6, fill='ink', ol='silver', lw=2); c.rect(214, 12, 226, 32, 'red', r=2); c.ell(240, 22, 5, fill='ledr')
@it('prt_music', 'grille', 128, 128)
def _(c): c.rect(0, 0, 128, 128, '#7A5B45'); [c.line([(i * 8, 0), (i * 8, 128)], '#8D6C52', 2.4) for i in range(17)]; [c.line([(0, i * 8), (128, i * 8)], '#69492F', 2) for i in range(17)]
@it('prt_music', 'keys', 720, 72)
def _(c):
    n = 36; w = 720 / n
    for i in range(n): c.rect(i * w + .8, 0, (i + 1) * w - .8, 71, 'white', r=2); c.rect(i * w + .8, 60, (i + 1) * w - .8, 71, 'fog', r=2)
    for i in range(n - 1):
        if i % 7 not in (2, 6): c.rect((i + 1) * w - 6, 0, (i + 1) * w + 6, 44, 'black', r=1.5); c.rect((i + 1) * w - 4, 0, (i + 1) * w + 4, 38, 'coal', r=1.5)
@it('prt_music', 'kpanel', 720, 52)
def _(c): c.rect(0, 0, 720, 52, 'dark'); c.rect(300, 8, 420, 44, 'ink', r=3); c.text(360, 26, 'GRAND PIANO 1', 14, 'ledb', 'm'); [c.rect(24 + i * 26, 12, 44 + i * 26, 24, q, r=2) for i, q in enumerate(('grey', 'grey', 'red', 'grey', 'grey', 'amber', 'grey', 'grey'))]; [c.rect(24 + i * 26, 30, 44 + i * 26, 42, 'mid', r=2) for i in range(8)]; [c.ell(456 + i * 34, 26, 11, fill='ink', ol='mid', lw=2) for i in range(7)]
@it('prt_music', 'rug1', 512, 352)
def _(c):
    c.rect(0, 0, 512, 352, 'crimson'); c.rect(12, 12, 500, 340, 'cream'); c.rect(20, 20, 492, 332, 'navy'); c.rect(48, 48, 464, 304, 'crimson'); [c.poly([(34 + i * 37, 24), (46 + i * 37, 34), (34 + i * 37, 44), (22 + i * 37, 34)], 'amber') for i in range(13)]; [c.poly([(34 + i * 37, 308), (46 + i * 37, 318), (34 + i * 37, 328), (22 + i * 37, 318)], 'amber') for i in range(13)]
    for i in range(7): [c.poly([(x, 62 + i * 38), (x + 10, 74 + i * 38), (x, 86 + i * 38), (x - 10, 74 + i * 38)], 'amber') for x in (34, 478)]
    for s, q in ((1, 'cream'), (.9, 'wine'), (.72, 'amber'), (.62, 'navy'), (.38, 'cream'), (.28, 'crimson')): c.poly([(256 - 150 * s, 176), (256, 176 - 108 * s), (256 + 150 * s, 176), (256, 176 + 108 * s)], q)
    for x in (92, 420): [blossom(c, x, y, 20, 'peach', 'amber', y) for y in (88, 176, 264)]
    for x in (150, 362): [blossom(c, x, y, 15, 'sakura', 'amber', y) for y in (76, 276)]
@it('prt_music', 'rug2', 320, 320)
def _(c): c.rect(0, 0, 320, 320, 'cream'); [c.ell(160, 160, 160 - i * 20, fill=q) for i, q in enumerate(('green', 'cream', 'mint', 'cream', 'leaf', 'cream', 'mint'))]
for _n, _a, _b, _t in (('rec1', 'coral', 'navy', '夏天'), ('rec2', 'sky', 'white', 'BLUE'), ('rec3', 'plum', 'yellow', '夜行'), ('rec4', 'mint', 'rose', '第九')):
    @it('prt_music', _n, 100, 100)
    def _(c, a=_a, b=_b, t=_t, n=_n): c.rect(0, 0, 100, 100, a); (c.ell(50, 58, 28, fill=b) if n in ('rec1', 'rec4') else [c.line([(10 + i * 14, 90), (30 + i * 14, 40)], b, 5) for i in range(5)]); c.text(50, 22, t, 24, 'white', 'y', stroke=1.4, sfill=dk(a, .4))
for _n, _q, _t in (('tin1', 'red', '红茶'), ('tin2', 'sea', '伯爵茶'), ('tin3', 'leafd', '茉莉花茶')):
    @it('prt_music', _n, 100, 76)
    def _(c, q=_q, t=_t): c.rect(0, 0, 100, 76, q); c.rect(8, 14, 92, 62, 'cream', r=8); c.text(50, 37, t, 21, q, 's', maxw=78); [c.ell(14 + i * 12, 8, 2.4, fill='gold') for i in range(7)]; [c.ell(14 + i * 12, 69, 2.4, fill='gold') for i in range(7)]
@it('prt_music', 'cookie', 128, 128)
def _(c): c.rect(0, 0, 128, 128, 'navy'); c.ell(64, 64, 56, ol='gold', lw=2.5); c.text(64, 47, '黄油曲奇', 23, 'cream', 's'); c.rect(22, 68, 106, 94, 'lemon'); c.text(64, 81, '里面是部费', 15, 'red', 'h')
@it('prt_music', 'setl', 120, 164)
def _(c): c.text(60, 20, '4.24 歌单', 18, 'ink', 'h'); [c.text(14, 50 + i * 26, t, 17, 'ink', 'h', 'lm', maxw=98) for i, t in enumerate(('缓存海', '四十七秒', '鱼片', '明天学校见'))]; c.text(60, 150, '安可？想多了', 13, 'red', 'h')
@it('prt_music', 'case', 340, 140)
def _(c):
    c.rect(0, 0, 340, 140, 'ink')
    for x, y, t, q, r in ((52, 36, '三点', 'red', -8), (140, 42, 'LOUD', 'orange', 6), (256, 38, '小心轻放', 'azure', 4), (300, 100, '茶', 'leafd', -6)): w = c.tw(t, 22, 'b') + 20; c.rect(x - w / 2, y - 18, x + w / 2, y + 18, q, r=8); c.rect(x - w / 2, y - 18, x + w / 2, y + 18, None, r=8, ol='white', lw=2); c.text(x, y, t, 22, 'white', 'b')
    blossom(c, 214, 100, 21, 'sakura', 'rose'); whale(c, 84, 104, 23, 'sky', 'ink')
@it('prt_music', 'vinyl', 128, 128)
def _(c): c.rect(0, 0, 128, 128, 'black'); [c.ell(64, 64, 62 - i * 6, ol='coal', lw=1.6) for i in range(6)]; c.pie(64, 64, 60, 60, 210, 236, '#4A5270'); c.pie(64, 64, 60, 60, 30, 56, '#4A5270'); c.ell(64, 64, 24, fill='coral'); c.text(64, 54, '夏天', 11, 'white', 'b'); c.ell(64, 64, 3, fill='white')
@it('prt_music', 'spines', 400, 96)
def _(c):
    r = R(8); x = 0
    while x < 398: w = float(r.uniform(8, 20)); q = ['navy', 'red', 'cream', 'leafd', 'amber', 'plum', 'sky', 'coral', 'white'][int(r.integers(9))]; c.rect(x, 0, min(x + w, 400), 96, q); c.rect(x, 0, x + 1, 96, dk(q, .4)); c.rect(x + 2, 14, min(x + w - 1.4, 400), 20, lt(q, .5)); c.rect(x + 2, 76, min(x + w - 1.4, 400), 80, lt(q, .5)); x += w
it('prt_music', 'door', 200, 60)(plate_sign('轻音部', 'rose', 'LIGHT MUSIC CLUB'))
@it('prt_music', 'tea', 200, 130)
def _(c): c.rect(0, 0, 200, 130, 'blush'); c.text(100, 24, '茶具柜使用规定', 18, 'crimson', 'h'); [c.text(14, 54 + i * 22, t, 14, 'ink', 'h', 'lm') for i, t in enumerate(('用完自己洗', '蓝杯子是老师的', '点心不许藏在军鼓里'))]
@it('prt_music', 'gold', 150, 110)
def _(c): c.rect(0, 0, 150, 110, 'paper'); c.rect(5, 5, 145, 105, None, ol='gold', lw=3); c.text(75, 32, '奖状', 26, 'red', 's', sp=8); c.text(75, 62, '学园祭 最安静演出奖', 13, 'ink', 'b'); c.text(75, 82, '（音箱没插电）', 12, 'mid', 'h')

# ====================================================== 电脑部
@it('prt_ai', 'wb', 1120, 520, 2)
def _(c):
    c.grad(0, 0, 1120, 520, '#FFFFFF', '#F1F6FA'); c.text(300, 58, '今天的 loss 又没降', 58, 'red', 'h'); c.line([(40, 98), (560, 92)], 'red', 5); c.text(484, 128, '第 47 次', 26, 'red', 'h', rot=5)
    c.line([(80, 160), (80, 440), (560, 440)], 'ink', 5); c.poly([(80, 148), (71, 168), (89, 168)], 'ink'); c.poly([(572, 440), (552, 431), (552, 449)], 'ink'); c.text(50, 158, 'loss', 22, 'ink', 'h'); c.text(560, 466, '天数', 22, 'ink', 'h'); r = R(4)
    c.line([(84 + i * 9.4, 196 + float(r.uniform(-5, 5))) for i in range(48)], 'red', 6); c.line([(84 + i * 9.4, 178 + 230 * (1 - math.exp(-i / 11))) for i in range(48)], 'sky', 5); c.text(430, 226, '现实', 27, 'red', 'h'); c.text(268, 344, '理想', 27, 'azure', 'h'); c.text(226, 480, '2.3026 ≈ ln 10 ≈ 完全在猜', 24, 'slate', 'h')
    c.text(712, 56, '可能的原因', 36, 'blue', 'h')
    for i, (t, x) in enumerate((('学习率太大', 1), ('学习率太小', 1), ('数据没洗', 1), ('显卡老了', 0), ('它在思考？', 0))): y = 106 + i * 42; c.rect(604, y - 13, 630, y + 13, None, ol='ink', lw=3); (c.line([(608, y - 2), (616, y + 8), (634, y - 16)], 'green', 5) if x else None); c.text(646, y, t, 28, 'ink', 'h', 'lm')
    lay = [(620, (356, 398, 440)), (700, (336, 378, 420, 462)), (780, (336, 378, 420, 462)), (860, (378, 420))]
    for (x0, a), (x1, b) in zip(lay, lay[1:]): [c.line([(x0, p), (x1, q)], 'silver', 2) for p in a for q in b]
    for (x, a), q in zip(lay, ('sky', 'purple', 'purple', 'green')): [c.ell(x, y, 13, fill=q, ol='ink', lw=2.5) for y in a]
    c.text(740, 498, '小潜 v0.3（三万个参数，很努力）', 22, 'purple', 'h'); whale(c, 966, 432, 54, 'sea', 'white', 'ice'); c.text(1000, 356, '小潜加油', 26, 'sea', 'h', rot=6); c.rect(934, 40, 1090, 122, None, ol='red', lw=5, r=10); c.text(1012, 66, '别擦！！', 30, 'red', 'h'); c.text(1012, 100, '3/12 起', 20, 'red', 'h')
    c.text(1000, 178, '值日：谁最后走', 23, 'ink', 'h'); c.text(1000, 214, '泡面：剩 11 盒', 23, 'claude', 'h'); c.text(1000, 250, '电费：不敢看', 23, 'ink', 'h')
for i, (t, q) in enumerate((('重启过了', 'lemon'), ('再重启', 'sakura'), ('还是 2.3026', 'lemon'), ('谁动了 seed', 'mint'), ('先吃饭', 'peach'), ('备份！！', 'sakura'), ('水冷漏了', 'ice'), ('不是漏 是汗', 'ice'), ('明天一定降', 'mint'), ('借显卡→会长', 'lav'), ('会长说会记下来', 'lav'), ('晚安小潜', 'lemon'))):
    @it('prt_ai', f'n{i + 1}', 84, 84)
    def _(c, t=t, q=q, i=i):
        c.grad(0, 0, 84, 84, lt(q, .35), q); n = 4 if len(t) > 6 else 3; L = [t[j:j + n] for j in range(0, len(t), n)] if len(t) > 5 and ' ' not in t else t.split(' ') if ' ' in t else [t]
        for j, s in enumerate(L): c.text(42, 44 + (j - (len(L) - 1) / 2) * 22, s, 20 if len(s) < 5 else 16, 'ink' if i % 3 else 'red', 'h', maxw=76)
@it('prt_ai', 'rule', 200, 284)
def _(c):
    head(c, '电脑部 守则', 'slate')
    for i, t in enumerate(('不许拔电源', '不许问能不能修打印机', '泡面汤离键盘一米远', '跑通了再说跑通了', 'loss 没降不许回家')): y = 72 + i * 38; c.ell(24, y, 11, fill='green'); c.text(24, y, str(i + 1), 14, 'white', 'b'); c.text(42, y, t, 15.5, 'ink', 'b', 'lm', maxw=152)
    c.line([(40, 226), (182, 222)], 'red', 3); c.text(112, 254, '改：九点前必须回家', 15, 'red', 'h')
@it('prt_ai', 'join', 200, 284)
def _(c):
    c.rect(0, 0, 200, 284, '#12302A'); [c.line([(0, i * 14), (200, i * 14)], '#173B33', 1) for i in range(21)]; c.text(18, 40, '> 招新', 38, 'ledg', 'b', 'lm'); c.rect(148, 24, 166, 56, 'ledg'); [c.text(18, 98 + i * 30, t, 18, 'white', 'b', 'lm') for i, t in enumerate(('不需要天赋。', '会重启就行。', '会等就更好了。'))]
    c.rect(18, 198, 182, 232, 'green', r=6); c.text(100, 215, '电脑部', 22, '#12302A', 'b', sp=6); c.text(100, 258, '特别楼 2 层 · 有泡面', 13, 'mint', 'b')
@it('prt_ai', 'memo', 200, 270)
def _(c):
    c.rect(0, 0, 200, 270, 'white'); c.rect(0, 0, 200, 8, 'purple'); c.text(100, 32, '社团经费申请单', 20, 'ink', 's'); [c.text(16, 66 + i * 26, t, 14.5, 'ink', 'k', 'lm') for i, t in enumerate(('社团：电脑部', '用途：显卡 × 1', '理由：小潜想变聪明'))]; c.line([(14, 142), (186, 142)], 'silver', 1.5)
    c.text(16, 160, '学生会意见：', 14, 'purple', 'b', 'lm'); [c.text(16, 184 + i * 21, t, 14.5, 'purple', 'k', 'lm') for i, t in enumerate(('这个申请，', '我会认真记下来的。'))]; c.text(184, 236, 'ChatGPT', 16, 'purple', 'h', 'rm'); c.ell(48, 238, 22, ol='red', lw=2.5); c.text(48, 238, '已阅', 16, 'red', 's', rot=12)
@it('prt_ai', 'arch', 300, 210)
def _(c):
    c.rect(0, 0, 300, 210, 'ice'); c.text(150, 22, '机柜接线图（以后再理）', 17, 'sea', 'b'); r = R(15)
    for x, y, t, q in ((30, 50, '小潜 1 号', 'green'), (190, 50, '小潜 2 号', 'green'), (110, 104, '交换机', 'amber'), (30, 158, '路由器', 'azure'), (190, 158, '老电脑', 'tan')): c.rect(x, y, x + 84, y + 30, q, r=5); c.text(x + 42, y + 15, t, 14, 'ink', 'b')
    for _ in range(9): a, b = (float(r.uniform(40, 260)), float(r.choice([82, 156]))), (float(r.uniform(120, 190)), float(r.choice([102, 136]))); m = (float(r.uniform(20, 280)), float(r.uniform(80, 160))); c.line([((1 - t) ** 2 * a[0] + 2 * t * (1 - t) * m[0] + t * t * b[0], (1 - t) ** 2 * a[1] + 2 * t * (1 - t) * m[1] + t * t * b[1]) for t in np.linspace(0, 1, 14)], ['red', 'blue', 'green', 'orange'][int(r.integers(4))], 2.4)
def noodle(name, t, sub, col):
    @it('prt_ai', name, 210, 136)
    def _(c): c.rect(0, 0, 210, 136, 'tan'); c.rect(0, 60, 210, 70, 'sand'); c.rect(14, 16, 196, 120, col, r=8); c.ell(160, 72, 30, fill='white'); [c.line([(138 + i * 3, 66 + j * 7 + 2.4 * math.sin(i * .9)) for i in range(15)], 'amber', 3) for j in range(3)]; c.text(74, 48, t, 26, 'white', 'y', maxw=112); c.text(74, 78, sub, 14, 'white', 'b'); c.text(74, 102, '24 桶', 15, 'lemon', 'b')
noodle('nb1', '夜航牌泡面', '海鲜味', 'azure'); noodle('nb2', '夜航牌泡面', '香辣牛肉味', 'red'); noodle('nb3', '夜航牌泡面', '番茄味', 'orange')
def cup(name, col, t):
    @it('prt_ai', name, 200, 70)
    def _(c): c.rect(0, 0, 200, 70, col); c.rect(0, 0, 200, 9, 'white'); c.rect(0, 58, 200, 70, dk(col, .2)); [(c.text(50 + i * 100, 34, t, 25, 'white', 'y', stroke=1.6, sfill=dk(col, .4))) for i in range(2)]
cup('cup1', 'azure', '海鲜'); cup('cup2', 'red', '香辣'); cup('cup3', 'orange', '番茄')
@it('prt_ai', 'kb', 300, 104)
def _(c):
    c.rect(0, 0, 300, 104, 'oldpcd'); r = R(2)
    for j in range(5):
        x = 6.0; k = 0
        while x < 290: w = 17 if not (j == 4 and k == 3) else 94; w = min(w, 294 - x); q = 'oldpc' if not (j == 0 or x > 236 or k == 0) else 'sand'; c.rect(x, 7 + j * 18.6, x + w - 2.4, 7 + j * 18.6 + 15, dk(q, .22), r=2.4); c.rect(x + 1, 7 + j * 18.6, x + w - 3.4, 7 + j * 18.6 + 12.4, 'white' if q == 'oldpc' else 'oldpc', r=2); x += w; k += 1
@it('prt_ai', 'kb2', 300, 104)
def _(c):
    c.rect(0, 0, 300, 104, 'ink')
    for j in range(5):
        x = 6.0; k = 0
        while x < 290: w = 17 if not (j == 4 and k == 3) else 94; w = min(w, 294 - x); q = ['coal', 'slate'][(j == 0) * 1]; q = 'green' if (j, k) in ((0, 0), (2, 12)) else q; c.rect(x, 7 + j * 18.6, x + w - 2.4, 7 + j * 18.6 + 14, q, r=2.4); c.rect(x + 3, 9 + j * 18.6, x + w - 6, 10.4 + j * 18.6, lt(q, .25)); x += w; k += 1
@it('prt_ai', 'pc1', 110, 220)
def _(c): c.rect(0, 0, 110, 220, 'oldpc'); [(c.rect(12, 12 + i * 30, 98, 36 + i * 30, 'oldpcd', r=2), c.rect(14, 13 + i * 30, 96, 34 + i * 30, 'oldpc', r=2)) for i in range(2)]; c.rect(24, 25, 86, 28, 'umber'); c.rect(28, 54, 82, 58, 'umber'); c.ell(90, 26, 2.4, fill='ledg'); c.ell(55, 104, 14, fill='oldpcd'); c.ell(55, 103, 11, fill='white'); c.ell(84, 104, 3.4, fill='ledg'); c.ell(84, 116, 3.4, fill='leda'); [c.rect(16, 140 + i * 11, 94, 145 + i * 11, 'oldpcd', r=2) for i in range(6)]; c.text(55, 208, '486', 11, 'umber', 'b')
@it('prt_ai', 'pc2', 110, 220)
def _(c): c.grad(0, 0, 110, 220, '#4A5674', '#2B3348'); c.rect(12, 12, 98, 30, 'ink', r=3); c.rect(12, 36, 98, 54, 'ink', r=3); c.ell(55, 86, 15, fill='ink', ol='ledb', lw=3); c.line([(55, 78), (55, 88)], 'ledb', 3); [[c.ell(20 + i * 14, 124 + j * 14, 4, fill='ink') for i in range(6)] for j in range(5)]; c.rect(30, 198, 80, 210, 'green', r=3); c.text(55, 204, '自组', 9, 'white', 'b')
def srv(name, seed, lab):
    @it('prt_ai', name, 360, 54)
    def _(c):
        r = R(seed); c.grad(0, 0, 360, 54, '#5A6784', '#3B465E'); c.rect(3, 3, 357, 51, None, ol='mid', lw=1.4); [c.ell(x, y, 2.6, fill='silver') for x in (10, 350) for y in (12, 42)]
        if seed % 2: [(c.rect(24 + i * 52, 9, 70 + i * 52, 45, 'ink', r=3), c.rect(28 + i * 52, 13, 66 + i * 52, 25, 'slate', r=2), c.ell(62 + i * 52, 36, 2.6, fill=['ledg', 'leda'][int(r.random() < .3)])) for i in range(4)]
        else: [c.rect(24 + (i % 12) * 17, 11 + (i // 12) * 18, 37 + (i % 12) * 17, 24 + (i // 12) * 18, 'ink', r=2) for i in range(24)]; [c.ell(30 + i * 17, 8, 1.6, fill='ledg') for i in range(12) if r.random() < .7]
        c.rect(248, 15, 336, 39, 'white', r=3); c.text(292, 27, lab, 14, 'ink', 'h', maxw=82)
srv('srv1', 1, '小潜 1 号'); srv('srv2', 2, '交换机'); srv('srv3', 3, '小潜 2 号'); srv('srv4', 4, '捡来的')
@it('prt_ai', 'spines', 520, 100)
def _(c):
    r = R(18); x = 0; T = ['线性代数', '从入门到重启', '深度思考', '炼丹手册', '显卡维修', '概率论', '别怕指针', '语言模型', '汇编', '操作系统', '梯度去哪了', '网络原理', '编译器', '睡眠的科学', '数据结构', '电路']; i = 0
    while x < 518:
        w = float(r.uniform(20, 36)); q = ['navy', 'red', 'cream', 'leafd', 'amber', 'plum', 'azure', 'coral', 'white', 'teal'][int(r.integers(10))]; c.rect(x, 0, min(x + w, 520), 100, q); c.rect(x, 0, x + 1.4, 100, dk(q, .4)); fg = 'ink' if q in ('cream', 'white', 'amber') else 'white'; t = T[i % len(T)]; s = min(13, 80 / len(t))
        if x + w < 520: [c.text(x + w / 2, 50 + (j - (len(t) - 1) / 2) * s * 1.15, ch, s, fg, 'b') for j, ch in enumerate(t)]
        x += w; i += 1
@it('prt_ai', 'tag1', 200, 80)
def _(c): c.rect(0, 0, 200, 80, 'white'); c.rect(4, 4, 196, 76, None, ol='red', lw=4); c.text(100, 28, '别拔！', 32, 'red', 'h'); c.text(100, 59, '它在训练', 21, 'ink', 'h')
@it('prt_ai', 'days', 240, 140)
def _(c): c.rect(0, 0, 240, 140, 'leafd'); c.rect(6, 6, 234, 134, None, ol='white', lw=3, r=6); c.text(120, 28, '连续训练无事故', 22, 'white', 'b'); c.rect(48, 48, 116, 104, 'white', r=5); c.text(82, 75, '47', 44, 'ink', 'b'); c.text(156, 76, '天', 34, 'white', 'b'); c.text(120, 120, '（昨天停电不算）', 16, 'lemon', 'h')
@it('prt_ai', 'scopep', 240, 160)
def _(c): c.rect(0, 0, 240, 160, 'oldpc'); c.rect(146, 0, 240, 160, 'sand'); [(c.ell(170 + (i % 3) * 24, 26 + (i // 3) * 30, 9, fill='slate'), c.line([(170 + (i % 3) * 24, 26 + (i // 3) * 30), (170 + (i % 3) * 24 + 6 * math.cos(i * 1.7), 26 + (i // 3) * 30 + 6 * math.sin(i * 1.7))], 'white', 2)) for i in range(9)]; [c.ell(170 + i * 24, 134, 8, fill='steel', ol='mid', lw=2.4) for i in range(3)]; c.text(72, 150, '示波器 · 1987', 12, 'umber', 'b')
@it('prt_ai', 'meter', 76, 124)
def _(c): c.rect(0, 0, 76, 124, 'amber'); c.rect(6, 6, 70, 118, 'ink', r=6); c.rect(12, 12, 64, 40, 'mint', r=2); c.text(38, 26, '5.02', 20, 'ink', 'm'); c.ell(38, 70, 20, fill='slate'); c.line([(38, 70), (50, 56)], 'white', 4); [c.ell(20 + i * 18, 106, 5, fill=q) for i, q in enumerate(('red', 'amber', 'grey'))]
@it('prt_ai', 'pcb', 160, 110)
def _(c):
    c.rect(0, 0, 160, 110, 'pine'); r = R(23)
    for i in range(12): y = 8 + i * 8.4; x = float(r.uniform(4, 60)); c.line([(x, y), (x + 30, y), (x + 40, y + 9), (float(r.uniform(100, 156)), y + 9)], 'leafd', 2)
    for x, y, w, h in ((52, 34, 40, 40), (12, 14, 26, 14), (110, 18, 34, 18), (108, 70, 40, 16), (14, 78, 30, 14)): c.rect(x, y, x + w, y + h, 'ink', r=2); c.rect(x + 3, y + 3, x + w - 3, y + 5, 'mid')
    [c.rect(6 + i * 9, 103, 12 + i * 9, 110, 'gold') for i in range(17)]; [c.ell(float(r.uniform(8, 150)), float(r.uniform(8, 96)), 2.6, fill='gold') for _ in range(14)]
@it('prt_ai', 'gpu', 260, 100)
def _(c):
    c.grad(0, 0, 260, 100, '#4A5674', '#2B3348'); c.poly([(0, 0), (60, 0), (20, 100), (0, 100)], 'green')
    for x in (92, 186): c.ell(x, 50, 40, fill='ink'); [c.poly([(x, 50), (x + 38 * math.cos(a), 50 + 38 * math.sin(a)), (x + 38 * math.cos(a + .42), 50 + 38 * math.sin(a + .42))], 'slate') for a in [i * math.tau / 9 for i in range(9)]]; c.ell(x, 50, 13, fill='coal', ol='mid', lw=2)
    c.rect(116, 78, 252, 98, 'white', r=3); c.text(184, 88, '祖传显卡 勿碰', 15, 'red', 'h')
@it('prt_ai', 'pizza', 150, 150)
def _(c): c.rect(0, 0, 150, 150, 'tan'); c.ell(75, 75, 56, fill='red'); c.ell(75, 75, 48, fill='white'); c.poly([(75, 108), (48, 52), (102, 52)], 'yellow'); [c.ell(x, y, 6, fill='red') for x, y in ((66, 62), (84, 66), (75, 84))]; c.text(75, 141, '趁热', 12, 'umber', 'b')
@it('prt_ai', 'fan', 150, 56)
def _(c): c.rect(0, 0, 150, 56, 'lemon'); c.text(75, 28, '散热全靠它', 24, 'red', 'h')
def cover(name, t, q, sub):
    @it('prt_ai', name, 110, 150)
    def _(c): c.rect(0, 0, 110, 150, q); c.rect(0, 0, 9, 150, dk(q, .3)); c.rect(18, 20, 102, 62, 'white', r=3); c.text(60, 41, t, 19, 'ink', 'b', maxw=78); c.ell(60, 102, 24, fill=lt(q, .5)); c.text(60, 102, sub, 20, dk(q, .4), 'b')
cover('cv1', '炼丹手册', 'crimson', '丹'); cover('cv2', '别怕指针', 'azure', '→'); cover('cv3', '重启的艺术', 'leafd', '再')
it('prt_ai', 'door', 200, 60)(plate_sign('电脑部', 'green', 'COMPUTER CLUB'))
@it('prt_ai', 'poster_sea', 300, 210)
def _(c):
    c.grad(0, 0, 300, 210, '#1A2C5B', '#2C6FA8'); c.ell(150, 120, 90, 46, fill='#2F5FA6'); whale(c, 136, 112, 62, 'ice', 'navy', 'azure'); r = R(33); [c.rect(x, y, x + 6, y + 6, q) for x, y, q in [(float(r.uniform(6, 290)), float(r.uniform(6, 200)), ['ledb', 'ledg', 'white'][int(r.integers(3))]) for _ in range(34)]]; c.text(150, 30, '凌晨三点，网络在做梦', 19, 'white', 'b')
@it('prt_ai', 'log', 150, 120)
def _(c):
    c.rect(0, 0, 150, 120, 'white')
    for i in range(3): c.rect(12, i * 40, 138, i * 40 + 20, '#DDF1E2')
    for i in range(6): c.text(75, i * 20 + 10.5, f'step {46800 + i * 100}  loss 2.3026', 10.5, 'slate', 'h', maxw=120); c.d.ellipse([c.k * 3.2, c.k * (i * 20 + 7.2), c.k * 8.8, c.k * (i * 20 + 12.8)], fill='#C9CEDC'); c.d.ellipse([c.k * 141.2, c.k * (i * 20 + 7.2), c.k * 146.8, c.k * (i * 20 + 12.8)], fill='#C9CEDC')
@it('prt_ai', 'tank', 170, 56)
def _(c): c.rect(0, 0, 170, 56, 'ice', 6); c.rect(3, 3, 167, 53, None, 5, 'azure', 2); c.text(85, 19, '水冷系统 v0.1', 18, 'navy', 'b'); c.text(85, 40, '里面有鱼，别加冰', 13, 'sea', 'h')
@it('prt_ai', 'todo', 150, 200)
def _(c):
    c.rect(0, 0, 150, 200, 'white'); c.rect(0, 0, 150, 26, 'amber'); c.text(75, 13, '借用登记', 16, 'white', 'b')
    for i, (t, q) in enumerate((('示波器 → 轻音部', 'ink'), ('说要看贝斯的波形', 'slate'), ('（已还，沾了奶油）', 'red'), ('投影仪 → 学生会', 'ink'), ('显卡 → 不外借', 'red'))): c.text(12, 48 + i * 30, t, 13.5, q, 'h', 'lm', maxw=130)
