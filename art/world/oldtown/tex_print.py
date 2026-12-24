"""印刷品图集：暖帘、布、菜单、价牌、海报、面具、显卡、钟面、书脊、货架、门扇、壁画。"""
import math
import numpy as np
from art2d import *
from tex_atlas import C, ICON, board, frame, hand, i_lant, i_chip, i_ring, i_steam, i_wheel, i_mask, i_bun, i_book

MENUS = dict(
    m_ramen=('深夜拉面', [('鲸骨白汤', 32), ('酱油拉面', 28), ('加一枚蛋', 4), ('加面 一次', 5)], 'navy'), m_skewer=('炭烤串', [('羊肉串', 12), ('鸡翅', 15), ('烤韭菜', 8), ('烤馒头片', 6)], 'black'),
    m_tako=('章鱼烧', [('原味六个', 30), ('芝士', 36), ('爆辣', 34), ('多线程十二个', 56)], 'red'), m_syrup=('糖水', [('红豆沙', 18), ('绿豆汤', 15), ('芝麻糊', 20), ('桂花酒酿', 22)], 'lwood'),
    m_chick=('炸鸡', [('大鸡排', 35), ('鸡米花', 25), ('翅根两只', 28), ('薯条', 15)], 'yellow'), m_iron=('铁板面', [('招牌炒面', 28), ('加蛋', 4), ('加肠', 6), ('双份面', 36)], 'red'),
    m_tofu=('豆花', [('甜豆花', 14), ('咸豆花', 14), ('加珍珠', 4), ('加花生碎', 2)], 'mint'), m_sugar=('糖画', [('转盘一次', 10), ('蝴蝶', 12), ('鲸鱼', 18), ('大龙', 30)], 'brown'),
    m_potato=('烤红薯', [('小个', 10), ('中个', 15), ('大个', 20), ('流心的', 25)], 'cream'), m_ice=('水果冰', [('芒果冰', 26), ('草莓冰', 28), ('西瓜冰', 22), ('抹茶红豆', 26)], 'sky'),
    m_fish=('捞金鱼', [('一只纸网', 10), ('三只纸网', 25), ('捞不到也送', 0)], 'teal'), m_ring=('套圈', [('十个圈', 10), ('三十个圈', 25), ('套中就拿走', 0)], 'pink'), m_mask=('面具', [('狐狸', 45), ('猫', 40), ('鲸', 48), ('机器人', 52)], 'wood'),
    m_chip=('今日行情', [('旧显卡 论斤', 80), ('内存条 一根', 5), ('会亮的灯条', 12), ('不退不换', 0)], 'green'),
    m_oden=('关东煮', [('萝卜', 5), ('鱼丸', 6), ('魔芋结', 5), ('溏心蛋', 6)], 'navy'), m_lamp=('花灯', [('兔子灯', 38), ('荷花灯', 25), ('鲸鱼灯', 48), ('河灯', 10)], 'red'), m_wheel=('风车', [('小风车', 12), ('大风车', 20), ('泡泡水', 8)], 'mint'))


def menu(t, items, st):
    a, S = board(180, 124, st); fg, ac = S[1], S[2]; a.rect(0, 0, 180, 27, ac); a.fit(8, 3, 172, 24, t, 'brush', '#FFFBEE' if sum(rgb(ac)) < 470 else '#4A3038', .1); h = 92 / max(3, len(items))
    for i, (n, p) in enumerate(items):
        y = 30 + h * (i + .5); a.text(8, y, n, 'hei', 13.5, fg, 'lm')
        if p: a.text(172, y, f'{p} token', 'hei', 12, fg, 'rm')
        if i < len(items) - 1: a.line([(8, y + h / 2), (172, y + h / 2)], mix(S[0], fg, .25), .8)
    return a


def poster(bg, draw):
    a = Art(110, 156, bg); draw(a); a.rect(0, 0, 110, 156, None, 0, mix(bg, '#FFFFFF', .5), 2); a.grad(1.02, .95); return a


def mask(kind):
    a = Art(112, 128, '#FFFDF6'); W, R, K = '#FFFDF6', '#D8433A', '#3B3042'; eye = lambda x, y, c=K, r=6: a.circ(x, y, r, c)
    slit = lambda q, y=62, c=K: a.poly([(56 + q * 12, y + 4), (56 + q * 30, y - 9), (56 + q * 36, y - 11), (56 + q * 26, y + 4)], c)
    if kind == 'fox':
        [a.poly([(56 + q * 22, 34), (56 + q * 48, 0), (56 + q * 52, 44)], R) for q in (-1, 1)]; [slit(q) for q in (-1, 1)]; a.poly([(56, 24), (50, 40), (56, 50), (62, 40)], R); [a.line([(56 + q * 22, 86), (56 + q * 44, 80)], R, 3) for q in (-1, 1)]; [a.line([(56 + q * 22, 93), (56 + q * 42, 94)], R, 3) for q in (-1, 1)]; a.circ(56, 96, 6, K); a.arc(48, 100, 8, 0, 90, K, 2); a.arc(64, 100, 8, 90, 180, K, 2)
    elif kind == 'cat':
        a.rect(0, 0, 112, 128, '#F6D2A2'); [a.poly([(56 + q * 20, 30), (56 + q * 44, 2), (56 + q * 52, 42)], '#E9A25C') for q in (-1, 1)]; [a.line([(56 + k * 12, 4), (56 + k * 9, 30)], '#D98A46', 6) for k in (-1, 0, 1)]; [(eye(56 + q * 24, 62, '#3F8F6A', 11), eye(56 + q * 24, 62, K, 5), a.circ(56 + q * 24 - 3, 58, 2.4, W)) for q in (-1, 1)]; a.circ(56, 82, 5, '#EE86A8'); a.arc(48, 88, 8, 0, 120, K, 2.4); a.arc(64, 88, 8, 60, 180, K, 2.4); [a.line([(56 + q * 26, 84 + k * 8), (56 + q * 52, 80 + k * 10)], K, 1.6) for q in (-1, 1) for k in (0, 1)]
    elif kind == 'whale':
        a.rect(0, 0, 112, 128, '#4A66A8'); a.poly([(0, 84), (56, 74), (112, 84), (112, 128), (0, 128)], '#EAF3FA'); [a.line([(20 + k * 18, 92), (24 + k * 16, 126)], '#AFC4DC', 2.4) for k in range(5)]; [(eye(56 + q * 30, 62, W, 9), eye(56 + q * 30, 62, K, 6)) for q in (-1, 1)]; a.arc(56, 72, 26, 20, 160, K, 2.6); a.arc(47, 20, 9, 200, 360, '#CFE8F6', 4); a.arc(65, 20, 9, 180, 340, '#CFE8F6', 4)
    elif kind == 'robot':
        a.rect(0, 0, 112, 128, '#B9C6D6'); a.rect(12, 40, 100, 84, '#2E3A50', 8); [a.rect(56 + q * 26 - 9, 52, 56 + q * 26 + 9, 72, '#7CF2B0', 4) for q in (-1, 1)]; a.rect(30, 98, 82, 108, '#2E3A50', 3); [a.rect(34 + k * 9, 100, 39 + k * 9, 106, '#7CF2B0') for k in range(5)]; a.line([(56, 0), (56, 24)], '#8D93A6', 5); a.circ(56, 26, 7, '#D8433A'); [a.circ(x, y, 4, '#8D93A6') for x in (12, 100) for y in (18, 114)]
    elif kind == 'oni':
        a.rect(0, 0, 112, 128, '#D8433A'); [a.poly([(56 + q * 20, 28), (56 + q * 36, 0), (56 + q * 42, 30)], '#F8E2A8') for q in (-1, 1)]; [(eye(56 + q * 24, 62, '#FFE9A8', 12), eye(56 + q * 24, 64, K, 5), a.line([(56 + q * 8, 50), (56 + q * 42, 40)], K, 6)) for q in (-1, 1)]; a.circ(56, 80, 9, '#B8332E'); a.rect(26, 94, 86, 112, K, 7); [a.poly([(x, 94), (x + 10, 94), (x + 5, 108)], W) for x in (30, 44, 58, 72)]
    elif kind == 'panda':
        [a.circ(56 + q * 40, 18, 18, K) for q in (-1, 1)]; [(a.circ(56 + q * 24, 62, 16, K, ry=20), eye(56 + q * 22, 60, W, 6), eye(56 + q * 22, 60, K, 3)) for q in (-1, 1)]; a.circ(56, 84, 7, K, ry=5); a.arc(56, 90, 12, 20, 160, K, 2.6); [a.circ(56 + q * 38, 92, 8, '#F6C6D6') for q in (-1, 1)]
    elif kind == 'moon':
        a.rect(0, 0, 112, 128, '#F8D45E'); [a.arc(56 + q * 24, 62, 11, 180, 360, K, 4) for q in (-1, 1)]; a.arc(56, 80, 18, 20, 160, '#C9403A', 4); [a.circ(x, y, r, '#E9B93E') for x, y, r in ((20, 24, 9), (88, 30, 6), (30, 106, 7), (92, 100, 10))]; [a.circ(56 + q * 38, 86, 8, '#F2A05A') for q in (-1, 1)]
    elif kind == 'girl':
        a.rect(0, 0, 112, 128, '#FBEFE4'); a.poly([(0, 0), (112, 0), (112, 40), (84, 26), (56, 34), (28, 26), (0, 40)], K); [a.arc(56 + q * 24, 66, 11, 180, 360, K, 4) for q in (-1, 1)]; [a.circ(56 + q * 34, 86, 9, '#F4AEB8') for q in (-1, 1)]; a.poly([(48, 96), (56, 92), (64, 96), (56, 103)], '#C9403A'); a.circ(56, 48, 4, '#C9403A')
    else:
        a.rect(0, 0, 112, 128, '#8F7AC4'); a.text(56, 66, '？', 'fat', 92, '#FFE9A8')
    a.grad(1.05, .93); return a


def spines(w, h, seed, lean=False):
    a = Art(w, h, '#4E3A40'); rng = np.random.default_rng(seed); x = 1; pal = ['#B8483E', '#D9A24A', '#4E7FA8', '#5F8F6E', '#8A5F8C', '#E3D2AE', '#6E4A3E', '#33487E', '#C9785A', '#9DAE8A', '#F1E2C4', '#7A8AA0']
    while x < w - 6:
        t = rng.uniform(7, 15); H = h * rng.uniform(.72, .97); c = pal[rng.integers(len(pal))]; a.rect(x, h - H, min(w, x + t), h, c); a.rect(x, h - H, x + 1.4, h, lit(c, .3)); a.rect(x + t - 1.2, h - H, x + t, h, lit(c, -.35)); k = lit(c, .55 if sum(rgb(c)) < 460 else -.5)
        for yy in (.14, .20): a.line([(x + 1.5, h - H + H * yy), (x + t - 1.5, h - H + H * yy)], k, 1.1)
        if t > 9: a.rect(x + t * .34, h - H * .66, x + t * .66, h - H * .30, k)
        x += t + rng.choice([0, .4, 1.4])
    return a


def shelf(kind, seed):
    a = Art(280, 200, '#5A4246'); rng = np.random.default_rng(seed); rows = 4 if kind != 'drawer' else 6; H = 200 / rows
    if kind == 'drawer':
        for r in range(rows):
            for c in range(9): x, y = c * 31.1, r * H; a.rect(x + 1, y + 1, x + 30, y + H - 1, mix('#A8764E', '#8A5C40', rng.random() * .6)); a.rect(x + 7, y + 6, x + 24, y + 17, '#F2E4C3'); a.text(x + 15.5, y + 11.6, '参归芪枣苓菊桂姜草术芍连杏苏荷艾芷麦'[(r * 9 + c) % 18], 'song', 9, '#4A3230'); a.circ(x + 15.5, y + 24, 2.4, '#E6BC5C')
        return a
    for r in range(rows):
        y = (r + 1) * H; a.rect(0, y - H, 280, y, mix('#5A4246', '#6E5450', r / rows)); x = 5
        while x < 268:
            if kind == 'jar': w, h = rng.uniform(17, 26), rng.uniform(25, 37); c = ['#C9714D', '#E3C88C', '#7FA88E', '#B9525A', '#D9A24A', '#8A9AB8', '#F1E2C4', '#9A6B8C'][rng.integers(8)]; a.rect(x, y - 5 - h, x + w, y - 5, c, 4); a.rect(x + 2, y - 5 - h - 4, x + w - 2, y - 4 - h, lit(c, -.3), 1); a.rect(x + 3, y - h * .74, x + w - 3, y - h * .40, '#FBF3DE'); a.line([(x + 6, y - h * .57), (x + w - 6, y - h * .57)], '#6B4636', 1.6)
            elif kind == 'cloth': w, h = rng.uniform(26, 44), rng.uniform(9, 13); c = ['#F3B2C3', '#8FC2EA', '#F4CE72', '#A3C064', '#C64233', '#6E8CB8', '#F6EEE2', '#AE91D4'][rng.integers(8)]; n = int(rng.integers(2, 4)); [a.rect(x, y - 5 - (k + 1) * h, x + w, y - 6 - k * h, lit(['#F3B2C3', '#8FC2EA', '#F4CE72', '#A3C064', '#C64233', '#6E8CB8', '#F6EEE2'][(int(c[1:3], 16) + k * 3) % 7], -.05 * k), 3) for k in range(n)]
            elif kind == 'snack': w, h = rng.uniform(16, 26), rng.uniform(24, 36); c = ['#E4543C', '#F8D45E', '#3FBF7F', '#5189CC', '#F3B2C3', '#F19045', '#AE91D4'][rng.integers(7)]; a.poly([(x, y - 5), (x + 2, y - 5 - h), (x + w - 2, y - 5 - h), (x + w, y - 5)], c); a.circ(x + w / 2, y - 5 - h * .5, w * .28, lit(c, .6)); a.rect(x + 2, y - 5 - h, x + w - 2, y - h - 1, lit(c, -.2))
            elif kind == 'record': w, h = rng.uniform(5, 8), 38; c = ['#D8433A', '#2F4274', '#F4CE72', '#3E8F92', '#6E55A4', '#F6EEE2', '#322F42'][rng.integers(7)]; a.rect(x, y - 5 - h, x + w, y - 5, c); a.rect(x, y - 5 - h, x + 1, y - 5, lit(c, .4))
            else: w, h = rng.uniform(11, 15), rng.uniform(26, 38); c = ['#4E7F5E', '#7E4A3A', '#A8623F', '#5A7F9E', '#D9A24A', '#8C2F3C'][rng.integers(6)]; a.rect(x, y - 5 - h * .66, x + w, y - 5, c, 3); a.rect(x + w * .3, y - 5 - h, x + w * .7, y - 5 - h * .6, c); a.rect(x + 2, y - h * .46, x + w - 2, y - h * .2, '#FBF3DE')
            x += w + rng.uniform(1, 4)
        a.rect(0, y - 5, 280, y, '#8A5C40'); a.rect(0, y - 5, 280, y - 3.4, '#B07C52')
    return a


def door(kind):
    c = dict(wood='#8A5C44', green='#4F8A74', steel='#8FA2B6', red='#B8433A', glass='#7A5240', plank='#7E5C4C', paper='#6E4A40', bath='#8A6248', blue='#4E72A8')[kind]; a = Art(104, 212, c); d, l = lit(c, -.28), lit(c, .22); pane = lambda *b: (a.rect(*b, '#BFD9E6'), a.poly([(b[0], b[3]), (b[0] + (b[2] - b[0]) * .3, b[3]), (b[2], b[1]), (b[0] + (b[2] - b[0]) * .7, b[1])], '#DDEEF4'), a.rect(*b, None, 0, d, 2))
    def panel(x0, y0, x1, y1): a.rect(x0, y0, x1, y1, lit(c, -.10)); a.line([(x0, y1), (x0, y0), (x1, y0)], d, 2.4); a.line([(x0, y1), (x1, y1), (x1, y0)], l, 2.0)
    if kind in ('wood', 'blue'): panel(12, 14, 92, 92); panel(12, 104, 48, 200); panel(56, 104, 92, 200)
    elif kind == 'green': pane(14, 14, 90, 92); a.line([(52, 14), (52, 92)], d, 3); a.line([(14, 53), (90, 53)], d, 3); panel(12, 106, 92, 200)
    elif kind == 'steel': a.rect(8, 8, 96, 204, None, 0, d, 2); [a.rect(26, 150 + k * 8, 78, 154 + k * 8, d) for k in range(5)]; a.circ(52, 62, 3.4, d); a.rect(30, 26, 74, 46, '#F6F1E6'); a.text(52, 36, '304', 'hei', 14, '#4A4F66')
    elif kind == 'red': [panel(10 + k * 43, 14, 47 + k * 43, 120) for k in (0, 1)]; [panel(10 + k * 43, 130, 47 + k * 43, 202) for k in (0, 1)]; [a.circ(x, 126, 5, '#F4CE72', '#A8762E', 1.6) for x in (46, 58)]; a.line([(52, 4), (52, 212)], d, 2)
    elif kind == 'glass': pane(12, 12, 92, 138); panel(12, 150, 92, 202); a.fit(24, 50, 80, 76, '营业中', 'hei', '#C9403A')
    elif kind == 'plank': [a.rect(k * 20.8, 0, k * 20.8 + 1.8, 212, d) for k in range(6)]; [a.rect(0, y, 104, y + 12, lit(c, -.14)) for y in (30, 166)]
    elif kind == 'paper':
        a.rect(10, 10, 94, 146, '#F6ECD2'); [a.rect(x, 10, x + 3, 146, c) for x in (30, 51, 72)]; [a.rect(10, y, 94, y + 3, c) for y in (42, 76, 110)]; panel(12, 156, 92, 202)
    else:
        a.rect(12, 12, 92, 150, '#DCEAF0'); [a.circ(18 + i * 12 + (j % 2) * 6, 20 + j * 11, 4, '#EEF6F9') for i in range(6) for j in range(12)]; a.rect(12, 12, 92, 150, None, 0, d, 2); panel(12, 160, 92, 202); a.fit(34, 60, 70, 96, '汤', 'brush', '#33487E')
    a.rect(0, 0, 104, 212, None, 0, d, 2.4); a.grad(1.05, .92); return a


def gpu(k):
    bg, ac = (('#3A3F54', '#7CF2B0'), ('#D9DEE8', '#5189CC'), ('#4A3440', '#F4775F'))[k]; a = Art(260, 104, bg); n = 3 if k != 1 else 2; r = 37 if n == 3 else 42
    a.poly([(0, 0), (60, 0), (40, 104), (0, 104)], lit(bg, .10)); a.poly([(200, 0), (260, 0), (260, 104), (220, 104)], lit(bg, -.16))
    for i in range(n):
        x = 260 * (i + .5) / n + (0 if n == 3 else 0); a.circ(x, 52, r + 3, ac); a.circ(x, 52, r, lit(bg, -.35))
        for q in np.arange(9) * math.tau / 9: a.poly([(x + 9 * math.cos(q), 52 + 9 * math.sin(q)), (x + (r - 3) * math.cos(q + .18), 52 + (r - 3) * math.sin(q + .18)), (x + (r - 3) * math.cos(q + .52), 52 + (r - 3) * math.sin(q + .52))], lit(bg, .22 if k != 1 else -.18))
        a.circ(x, 52, 11, lit(bg, .12)); a.circ(x, 52, 5, ac)
    return a


def prints():
    A = Atlas('print', 2048, 3); put = A.put
    # 暖帘
    a = Art(660, 276, '#33487E'); [a.arc(33 + k * 66, 276, 30, 180, 360, '#5474B4', 3) for k in range(10)]; [a.arc(k * 66, 262, 30, 180, 360, '#43609C', 3) for k in range(11)]; whale(a, 118, 42, 330, '#FFFDF6', '#33487E'); a.vfit(546, 62, 622, 214, '深夜', 'brush', '#FFFDF6'); a.circ(502, 208, 22, '#D9493E'); a.fit(486, 192, 518, 224, '鲸', 'brush', '#FFFDF6'); a.rect(0, 0, 660, 16, '#2A3C6C'); a.grad(1.02, .95); put('noren_ramen', a)
    for id, bg, t, fg, pat in (('noren_tea', '#5E8F6E', '茶', '#FFF6E0', 0), ('noren_wine', '#B8433A', '酒', '#FFF3D6', 1), ('noren_men', '#3E5C9C', '男汤', '#FFFDF6', 2), ('noren_women', '#D05A62', '女汤', '#FFFDF6', 2), ('noren_izaka', '#6E4A3E', '小酌', '#FFE9B0', 1), ('noren_tofu', '#F6EEDC', '豆腐', '#33487E', 0), ('noren_book', '#8A7AA8', '旧书', '#FFF6E0', 1), ('noren_iron', '#E08A3A', '铁板面', '#FFFBEA', 0)):
        a = Art(240, 132, bg)
        if pat == 1: [a.rect(0, y, 240, y + 4, lit(bg, .3)) for y in (112, 120)]
        elif pat == 2: [a.arc(20 + k * 40, 132, 18, 180, 360, lit(bg, .45), 2.6) for k in range(6)]
        else: a.circ(120, 64, 54, lit(bg, .12 if t != '豆腐' else -.06))
        n = len(t); [a.fit(120 + (i - (n - 1) / 2) * 78 - 32, 26, 120 + (i - (n - 1) / 2) * 78 + 32, 104, c, 'brush', fg) for i, c in enumerate(t)]; a.rect(0, 0, 240, 9, lit(bg, -.2)); a.grad(1.02, .94); put(id, a)
    for id, c1, c2 in (('st_red', '#DB4C40', '#FFF6E8'), ('st_blue', '#5189CC', '#FFFDF6'), ('st_yel', '#F8CF55', '#FFFBEA'), ('st_green', '#54A368', '#FBF7E8'), ('st_pink', '#F09BB4', '#FFF6F2'), ('st_navy', '#3C4D88', '#E9EEF6'), ('st_org', '#F19045', '#FFF6E0')): a = Art(256, 60, c2); [a.rect(k * 32, 0, k * 32 + 16, 60, c1) for k in range(8)]; put(id, a)
    a = Art(168, 168, '#5B478E'); rng = np.random.default_rng(1); [star(a, rng.uniform(8, 160), rng.uniform(8, 160), rng.uniform(3, 9), ['#FFE9A8', '#E6B8F8', '#FFFDF6'][k % 3], 4 if k % 2 else 5, .35 if k % 2 else .45) for k in range(26)]; moon(a, 120, 42, 17, '#FFE9A8', '#5B478E'); put('cl_star', a)
    a = Art(168, 168, '#3E5C9C'); [[a.arc(14 + i * 28 + (j % 2) * 14, 14 + j * 14, r, 180, 360, '#A8C6EA', 1.8) for r in (13, 8, 4)] for i in range(-1, 7) for j in range(13)]; put('cl_wave', a)
    a = Art(168, 168, '#FFF9EE'); [a.rect(i * 28, 0, i * 28 + 14, 168, '#EFA39C') for i in range(6)]; [a.rect(0, j * 28, 168, j * 28 + 14, '#E98A84') for j in range(6)]; [a.rect(i * 28, j * 28, i * 28 + 14, j * 28 + 14, '#D9564E') for i in range(6) for j in range(6)]; put('cl_check', a)
    a = Art(168, 168, '#F8E3D2'); [([a.circ(x + 9 * math.cos(q), y + 9 * math.sin(q), 7, c) for q in np.arange(5) * math.tau / 5], a.circ(x, y, 4.4, '#F8D45E')) for x, y, c in ((30, 34, '#E86A7E'), (96, 24, '#6E8CB8'), (142, 70, '#E86A7E'), (62, 90, '#F19045'), (22, 136, '#6E8CB8'), (106, 134, '#E86A7E'))]; put('cl_flower', a)
    a = Art(168, 168, '#45A19D'); [a.circ(14 + i * 28 + (j % 2) * 14, 14 + j * 28, 6, '#FFF6E0') for i in range(-1, 7) for j in range(6)]; put('cl_dot', a)
    # 立旗
    for id, t, bg, fg in (('fl_skewer', '烤串', '#33303F', '#FFB25A'), ('fl_tako', '章鱼烧', '#E4543C', '#FFFBEA'), ('fl_ramen', '拉面', '#33487E', '#FFFDF6'), ('fl_sweet', '糖水', '#F4AEC4', '#8C3F60'), ('fl_chick', '炸鸡', '#F9D35C', '#C9372F'), ('fl_ice', '冰', '#9CD3EE', '#2F5AA0'), ('fl_oracle', '占卜', '#5B478E', '#FFE9A8'), ('fl_book', '旧书', '#7FA88E', '#FFF6E0'), ('fl_market', '夜市', '#D9493E', '#FFE9B0'), ('fl_bath', '热汤', '#5189CC', '#FFFDF6')):
        a = Art(64, 232, bg); a.rect(4, 4, 60, 228, None, 0, lit(bg, .4), 1.6); a.vfit(9, 14, 55, 218, t, 'brush', fg); put(id, a)
    for id, (t, it, st) in MENUS.items(): put(id, menu(t, it, st))
    a = Art(180, 124, '#E3C48F'); a.rect(5, 5, 175, 119, None, 5, '#C9A468', 1.4); [a.poly(q, '#F6EBC8') for q in ([(66, 0), (114, 0), (111, 11), (69, 11)],)]      # 占卜摊的手写价目：硬纸板、记号笔
    hand(a, 58, 13, 122, 38, '价目', '#C9372F', 3, gap=.35); a.line([(56, 41), (88, 39.4), (124, 41.4)], '#C9372F', 1.8); hand(a, 12, 45, 168, 77, '问姻缘，一次。', '#3B2E5E', 5); hand(a, 12, 81, 168, 113, '问作业，两次。', '#3B2E5E', 8); put('m_oracle', a)
    for n, st in ((2, 'w'), (4, 'y'), (5, 'w'), (6, 'r'), (8, 'y'), (10, 'w'), (12, 'r'), (14, 'w'), (15, 'y'), (18, 'w'), (20, 'r'), (25, 'y'), (30, 'w'), (48, 'r')):
        a = Art(58, 38, dict(w='#FFFBEE', y='#FAD562', r='#DB4C40')[st]); fg = '#FFFBEE' if st == 'r' else '#C9372F'; a.fit(4, 3, 54, 25, str(n), 'fat', fg); a.fit(8, 26, 50, 35, 'token', 'hei', fg if st == 'r' else '#4A3A48', .05); put(f'tag{n}', a)
    # 海报
    def tx(a, s, y0, y1, f='hei', c='#3B3042', g=.05, x0=8, x1=102): a.fit(x0, y0, x1, y1, s, f, c, g)
    put('po_lamp', poster('#3A3A66', lambda a: ([i_lant(a, x, y, s, '#E4543C', '#F4CE72') for x, y, s in ((8, 20, 34), (42, 8, 44), (74, 28, 28))], tx(a, '花灯夜市', 78, 112, 'brush', '#FFE9A8'), tx(a, '每晚六点亮灯', 122, 136, c='#FFF6E0'), tx(a, '下雨照开', 140, 150, c='#F4AEC4', x0=30, x1=80))))
    put('po_cat', poster('#FFF9EA', lambda a: (tx(a, '寻猫启事', 8, 32, 'song', '#C9372F'), a.rect(16, 38, 94, 104, '#F6D2A2'), a.poly(P(CAT, 26, 42, 60), '#E9925C'), tx(a, '橘色 会开门', 110, 123), tx(a, '看见请喊吃饭', 127, 139), tx(a, '酬谢小鱼干', 142, 152, c='#C9372F', x0=20, x1=90))))
    put('po_chip', poster('#26343C', lambda a: (i_chip(a, 28, 14, 54, '#7CF2B0', '#26343C'), tx(a, '旧物回收', 76, 102, 'fat', '#7CF2B0'), tx(a, '彩电 冰箱 洗衣机', 110, 121, c='#E9F6EE'), tx(a, '旧显卡另议', 128, 142, c='#F8D45E'))))
    put('po_rent', poster('#FAD562', lambda a: (tx(a, '招租', 10, 58, 'fat', '#C9372F'), tx(a, '二楼朝南 有猫', 70, 84), tx(a, '押一付一', 92, 108), tx(a, '找隔壁阿福', 120, 136, c='#33487E'))))
    put('po_story', poster('#8C3F50', lambda a: (tx(a, '评书', 8, 48, 'brush', '#FFE9B0'), tx(a, '缓存海奇谈', 56, 78, 'brush', '#FFFDF6'), a.arc(55, 104, 26, 200, 340, '#F4CE72', 14), tx(a, '每晚八点 长明茶馆', 134, 146, c='#FFF6E0'))))
    put('po_soda', poster('#8FD3EA', lambda a: (a.rect(44, 14, 66, 34, '#54A368'), a.rect(36, 32, 74, 100, '#54A368', 9), a.rect(36, 54, 74, 80, '#FFFDF6'), a.fit(38, 58, 72, 76, '镜原', 'cute', '#C9372F'), [a.circ(x, y, 4, '#FFFFFF') for x, y in ((20, 40), (88, 30), (92, 72), (22, 84), (84, 96))], tx(a, '冰镇汽水', 108, 130, 'cute', '#C9372F'), tx(a, '开瓶有声', 136, 147, c='#2F4274', x0=26, x1=84))))
    put('po_3am', poster('#2E2A4A', lambda a: (tx(a, '03:00', 14, 46, 'fat', '#7CF2B0'), tx(a, '全城网络', 58, 76, c='#FFFDF6'), tx(a, '例行维护', 80, 98, c='#FFFDF6'), tx(a, '还醒着的人', 112, 124, c='#B9A0F4'), tx(a, '请别接陌生弹窗', 130, 142, c='#B9A0F4'))))
    put('po_ai', poster('#F6C6D6', lambda a: (tx(a, '共生计划', 12, 38, 'hei', '#33487E'), tx(a, '第一期', 44, 58, c='#33487E', x0=28, x1=82), a.circ(38, 88, 18, '#FFFDF6'), a.circ(72, 88, 18, '#9CC8EE'), tx(a, '欢迎AI同学', 114, 130, c='#C9372F'), tx(a, '潜川学园', 138, 149, c='#33487E', x0=30, x1=80))))
    put('po_fix', poster('#EDE6D6', lambda a: (clockface(a, 55, 44, 30), tx(a, '修钟 修表', 84, 104, 'song', '#3F7F66'), tx(a, '修不好时间', 112, 125), tx(a, '但能修好你的表', 130, 142))))
    put('po_noodle', poster('#C9403A', lambda a: (bowl(a, 24, 16, 62, '#FFFDF6', '#F8D45E'), tx(a, '深夜拉面', 84, 110, 'brush', '#FFF6E0'), tx(a, '开到最后一个客人', 118, 130, c='#FFE9B0'), tx(a, '汤可以再加', 135, 147, c='#FFFDF6'))))
    # 路牌、春联、导览图、告示
    for i, t in enumerate(('灯芯巷', '水边路', '南门巷', '西门巷', '澡堂巷', '长屋坡', '老街主街', '半山道', '弯弯巷')): a = Art(152, 46, '#3E5C9C'); a.rect(3, 3, 149, 43, None, 4, '#FFFDF6', 2); a.fit(14, 8, 138, 38, t, 'hei', '#FFFDF6', .16); put(f'rd{i}', a)
    a = Art(152, 46, '#F8D45E'); a.poly(P(CAT, 6, 5, 36), '#4A3A48'); a.fit(46, 6, 146, 26, '猫道', 'cute', '#4A3A48', .2); a.fit(48, 28, 146, 41, '人也能走 慢点', 'hei', '#4A3A48'); put('rd_cat', a)
    a = Art(152, 46, '#7E5644'); a.fit(10, 6, 142, 26, '土地庙', 'brush', '#FFE9B0', .2); a.fit(10, 28, 142, 41, '上石阶三十二级', 'hei', '#FFF6E0'); put('rd_god', a)
    a = Art(152, 46, '#8E2F2A'); a.rect(3, 3, 149, 43, None, 0, '#E8C46A', 2); a.fit(14, 9, 138, 37, '有求必应', 'brush', '#FFE3A0', .12); put('sh_god', a)
    for i, (l, r) in enumerate((('提示写清楚', '福气自来敲'), ('夜长灯不灭', '客远面犹温'), ('春风吹旧巷', '好雨润新芽'))):
        for k, t in enumerate((l, r)): a = Art(40, 250, '#D0382F'); a.rect(2.5, 2.5, 37.5, 247.5, None, 0, '#F4CE72', 1.6); a.vfit(5, 8, 35, 242, t, 'brush', '#3A2A2E'); put(f'cp{i}{"lr"[k]}', a)
    a = Art(72, 72, '#F8E7CC'); a.poly([(36, 0), (72, 36), (36, 72), (0, 36)], '#D0382F'); a.fit(18, 18, 54, 54, '福', 'brush', '#F9DC92'); put('fu', a)
    a = Art(280, 200, '#F6EED8'); a.rect(0, 0, 280, 26, '#33487E'); a.fit(60, 4, 220, 23, '老街导览图', 'hei', '#FFFDF6', .2); a.line(smooth_open([(276, 108), (236, 110), (196, 122), (164, 112)]), '#E8A070', 11); a.line(smooth_open([(140, 92), (126, 72), (134, 48), (138, 26)]), '#E8A070', 11); a.circ(148, 104, 28, '#F2B45A'); a.line(smooth_open([(52, 34), (92, 72), (126, 118), (166, 146), (192, 196)]), '#6FB4D8', 7); a.poly([(6, 120), (100, 108), (128, 134), (134, 196), (6, 196)], '#A8C58A')
    [(a.circ(x, y, 5, '#C9372F'), a.text(x + 8, y, s, 'hei', 11, '#3B3042', 'lm')) for x, y, s in ((148, 104, '夜市广场'), (118, 84, '拉面 鲸'), (220, 142, '镜汤'), (96, 140, '土地庙'), (120, 60, '钟表'), (182, 86, '猫道'))]; [a.text(x, y, s, 'hei', 12, '#8A5A34') for x, y, s in ((258, 94, '东口'), (160, 34, '北口'))]; a.rect(0, 0, 280, 200, None, 0, '#7A5240', 3); put('map', a)
    for i, (t, l) in enumerate((('告示', ['夜市收摊后', '请把板凳放回原位']), ('小心猫', ['屋顶有猫走动', '掉瓦概不负责']), ('用水须知', ['水边洗菜可以', '洗显卡不行']))): a = Art(128, 92, '#FFFBEE'); a.rect(0, 0, 128, 24, '#C9403A' if i != 1 else '#F19045'); a.fit(20, 3, 108, 21, t, 'hei', '#FFFDF6', .2); [a.fit(8, 32 + k * 28, 120, 52 + k * 28, s, 'hei', '#3B3042') for k, s in enumerate(l)]; put(f'nt{i}', a)
    # 电子垃圾
    for k in range(3): put(f'gpu{k}', gpu(k))
    a = Art(260, 104, '#2F7D5B'); [a.rect(x, y, x + w, y + h, '#343648') for x, y, w, h in ((96, 26, 52, 52), (30, 20, 26, 18), (30, 46, 26, 18), (30, 72, 26, 18), (166, 20, 26, 18), (166, 46, 26, 18), (166, 72, 26, 18))]; [a.line([(x, 8), (x, 18)], '#EABE54', 1.6) for x in range(20, 240, 9)]; [a.circ(214 + (i % 3) * 14, 26 + (i // 3) * 18, 5, '#C6D0DA') for i in range(9)]; a.rect(60, 96, 200, 104, '#EABE54'); put('gpub', a)
    for k, c in enumerate(('#2F7D5B', '#343648', '#4A3A80')): a = Art(260, 48, c); [a.rect(12 + i * 30, 9, 34 + i * 30, 32, '#22242F' if k != 1 else '#6E7690') for i in range(8)]; [a.rect(8 + i * 8, 39, 13 + i * 8, 48, '#EABE54') for i in range(31)]; a.rect(196, 12, 250, 30, '#FFFDF6'); a.fit(198, 14, 248, 28, ('8G', '16G', '32G')[k], 'hei', '#3B3042'); put(f'ram{k}', a)
    a = Art(176, 176, '#2B6E56'); rng = np.random.default_rng(4); a.rect(60, 34, 112, 86, '#C6D0DA'); a.rect(68, 42, 104, 78, '#9CA9BA'); [a.rect(124 + k * 10, 30, 130 + k * 10, 104, ('#343648', '#5189CC')[k % 2]) for k in range(4)]; [a.rect(20, 112 + k * 18, 120, 118 + k * 18, '#343648') for k in range(3)]; [a.circ(20 + (i % 2) * 16, 26 + (i // 2) * 14, 5.4, '#7FA88E') for i in range(8)]; [a.line([(x, y), (x + 26, y), (x + 34, y + 9)], '#4FA07E', 1.4) for x, y in rng.uniform(8, 140, (22, 2))]; a.rect(136, 126, 164, 160, '#343648'); put('mobo', a)
    a = Art(150, 116, '#2B3440'); a.rect(5, 5, 145, 111, '#24343A', 9); [a.text(14, 20 + k * 17, s, 'hei', 11, '#7CF2B0', 'lm') for k, s in enumerate(('> 你好 还在吗', '> 我在', '> 就是有点旧', '> _'))]; a.poly([(110, 6), (144, 6), (144, 60)], '#3A4C54'); put('crt1', a)
    a = Art(150, 116, '#3A4660'); a.poly([(6, 110), (60, 110), (140, 6), (96, 6)], '#4E5C78'); put('crt0', a)
    a = Art(90, 190, '#C9CED8'); a.rect(8, 10, 82, 34, '#A3A9B8'); a.rect(8, 40, 82, 58, '#A3A9B8'); a.circ(45, 88, 11, '#8D93A6'); a.circ(45, 88, 7, '#DDE2EA'); [a.rect(18, 116 + k * 9, 72, 120 + k * 9, '#8D93A6') for k in range(7)]; put('tower', a)
    a = Art(190, 66, '#D8D2C4'); [a.rect(6 + i * 12.8 + (j % 2) * 3, 6 + j * 13.6, 16.4 + i * 12.8 + (j % 2) * 3, 17 + j * 13.6, '#F6F1E6', 2) for i in range(14) for j in range(4)]; a.rect(52, 46.8, 128, 58, '#F6F1E6', 2); put('kbd', a)
    for k in ('fox', 'cat', 'whale', 'robot', 'oni', 'panda', 'moon', 'girl', 'blank'): put('mk_' + k, mask(k))
    for i, (h, m, f, r, k, ro) in enumerate(((10, 9, '#FFF8E6', '#8A5A34', '#3A3040', 0), (1, 50, '#FFFDF6', '#C9403A', '#33303F', 0), (4, 22, '#E9F3F6', '#3F7F66', '#2F4274', 0), (8, 5, '#33303F', '#DDB050', '#FFE9A8', 0), (3, 0, '#F6D8DE', '#B86A80', '#5F3A50', 0))): a = Art(100, 100, r); clockface(a, 50, 50, 50, h, m, f, r, k); put(f'ck{i}', a)
    for i in range(4): put(f'sp{i}', spines(420, 58, 20 + i))
    for i, (bg, t, fg) in enumerate((('#B8483E', '海底两万行', '#FFE9B0'), ('#33487E', '夜航船', '#FFFDF6'), ('#7FA88E', '猫的礼节', '#FFFDF6'), ('#F1E2C4', '旧梦入门', '#8A3A34'), ('#8A5F8C', '沉默的函数', '#FFE9A8'), ('#D9A24A', '烧饭指南', '#4A3230'))): a = Art(62, 86, bg); a.rect(4, 4, 58, 82, None, 0, fg, 1.3); a.vfit(20, 12, 42, 74, t, 'song', fg); put(f'bk{i}', a)
    for k, s in (('jar', 1), ('cloth', 2), ('drawer', 3), ('snack', 4), ('record', 5), ('bottle', 6)): put('sh_' + k, shelf(k, s))
    # 食物
    a = Art(200, 200, '#4A4550'); rng = np.random.default_rng(9); [a.arc(rng.uniform(30, 170), rng.uniform(30, 170), rng.uniform(14, 42), rng.uniform(0, 360), rng.uniform(380, 620), ['#F2C868', '#E0A64C', '#F8DC94'][k % 3], 4.4) for k in range(120)]; [a.circ(rng.uniform(34, 166), rng.uniform(34, 166), 4, ['#92C562', '#F4775F', '#FFFBEA'][k % 3]) for k in range(40)]; [a.poly([(x, y), (x + 20, y + 5), (x + 16, y + 13), (x - 3, y + 8)], '#A9583A') for x, y in rng.uniform(40, 150, (9, 2))]; put('noodles', a)
    a = Art(64, 64, '#E8A85A'); a.circ(32, 32, 27, '#C97A3A'); [a.line(smooth_open([(8, 14 + k * 12), (22, 20 + k * 12), (40, 12 + k * 12), (56, 20 + k * 12)]), '#5A2E22' if k % 2 else '#FFF6DC', 4) for k in range(4)]; [a.circ(x, y, 2.4, '#7FB858') for x, y in rng.uniform(12, 52, (12, 2))]; put('tako', a)
    a = Art(96, 96, '#D98F3E'); [a.circ(*rng.uniform(0, 96, 2), rng.uniform(4, 11), ['#EAB05A', '#C97A30', '#F2C678'][k % 3]) for k in range(90)]; put('fry', a)
    for id, rind, mid, inn, sd in (('melon', '#54A368', '#FFF6E0', '#F4604F', '#3B3042'), ('orangeS', '#F08F32', '#FFF3D0', '#F8AE4A', None), ('kiwi', '#8A6A48', '#A9CC5E', '#92C04E', '#33303F')):
        a = Art(64, 64, rind); a.circ(32, 32, 30, mid); a.circ(32, 32, 26, inn)
        if sd: [a.circ(32 + 14 * math.cos(q), 32 + 14 * math.sin(q), 2.4, sd) for q in np.arange(9) * math.tau / 9]
        else: [a.line([(32, 32), (32 + 26 * math.cos(q), 32 + 26 * math.sin(q))], mid, 2.4) for q in np.arange(8) * math.tau / 8]
        if id == 'kiwi': a.circ(32, 32, 7, '#F6F4D0')
        put('fr_' + id, a)
    # 门扇
    for k in ('wood', 'green', 'steel', 'red', 'glass', 'plank', 'paper', 'bath', 'blue'): put('dr_' + k, door(k))
    # 杂项
    a = Art(112, 112, '#9A92A4'); a.circ(56, 56, 55, '#7E788C'); a.circ(56, 56, 49, '#A39DAE'); [a.circ(56 + r * math.cos(q), 56 + r * math.sin(q), 3.6, '#7E788C') for r, n in ((14, 6), (27, 12), (40, 18)) for q in np.arange(n) * math.tau / n]; whale(a, 34, 40, 44, '#7E788C', '#A39DAE', spout=False); put('manhole', a)
    a = Art(64, 64, '#E9EDF2'); a.circ(32, 28, 20, '#FFFDF6', '#8D93A6', 2); a.line([(32, 28), (42, 18)], '#C9403A', 2); a.rect(16, 50, 48, 60, '#33303F'); a.text(32, 55, '04729', 'hei', 9, '#FFFDF6'); put('meter', a)
    a = Art(100, 100, '#CF3F36'); a.rect(5, 5, 95, 95, None, 0, '#F4B0A0', 2); a.fit(14, 14, 86, 42, '消火栓', 'hei', '#FFFDF6'); a.circ(50, 70, 17, '#FFFDF6'); a.circ(50, 70, 11, '#CF3F36'); put('hydrant', a)
    for i, (t, bg, fg) in enumerate((('镜原汽水', '#54A368', '#FFFDF6'), ('海鲜直送', '#5189CC', '#FFFDF6'), ('小心轻放', '#D2A97A', '#C9372F'), ('老槐陈酿', '#8E3B32', '#FFE9B0'))): a = Art(110, 60, bg); a.rect(3, 3, 107, 57, None, 0, lit(bg, .4), 1.4); a.fit(10, 14, 100, 46, t, 'hei', fg, .04); put(f'lb{i}', a)
    a = Art(130, 180, '#33305A'); a.rect(5, 5, 125, 175, None, 8, '#C9A0F0', 2); a.fit(12, 14, 118, 40, '今日提示词', 'wei', '#FFE9A8'); [a.fit(16, 50 + k * 25, 114, 68 + k * 25, s, 'hei', '#FFFDF6') for k, s in enumerate(('先想清楚', '再说出口', '语气温柔', '别信标题'))]; a.fit(20, 154, 110, 168, '宜 直说 忌 省略', 'hei', '#F4AEC4'); put('prompt', a)
    for i, (n, ic, c) in enumerate((('星', 'star', '#5189CC'), ('月', 'moon', '#6E55A4'), ('鲸', 'whale', '#2F4274'), ('猫', 'cat', '#C9785A'), ('火', 'flame', '#C9403A'))): a = Art(48, 74, '#FFF6E0'); a.rect(3, 3, 45, 71, c, 3); ICON[ic](a, 10, 12, 28, '#FFE9A8', c); a.text(24, 58, n, 'wei', 15, '#FFF6E0'); put(f'cd{i}', a)
    # 壁画与卷帘画
    a = Art(520, 210, '#8FC6E4'); a.poly([(0, 150), (90, 132), (190, 152), (300, 134), (420, 156), (520, 138), (520, 210), (0, 210)], '#5E9ACB'); [a.arc(26 + k * 52, 190, 24, 180, 360, '#BFE3F4', 4) for k in range(10)]; whale(a, 120, 30, 250, '#3C4D88', '#FFFDF6', '#FFFDF6'); [star(a, x, y, 7, '#FFF6C8', 4, .3) for x, y in ((50, 40), (90, 86), (410, 40), (470, 82), (440, 116))]; a.poly(P(CAT, 420, 100, 64), '#4A3A48'); a.fit(16, 176, 150, 200, '别忘记我', 'cursive', '#FFFDF6'); put('mural', a)
    a = Art(300, 200, '#C3CCD8'); [a.rect(0, y, 300, y + 2, '#A7B2C2') for y in range(0, 200, 11)]; a.circ(86, 92, 58, '#F8D45E'); a.poly(P(CAT, 40, 40, 120), '#3B3042'); a.fit(150, 60, 290, 130, '打烊', 'cute', '#C9403A', .1); a.fit(158, 140, 284, 160, '猫还营业', 'hei', '#33487E'); put('shut0', a)
    a = Art(300, 200, '#C3CCD8'); [a.rect(0, y, 300, y + 2, '#A7B2C2') for y in range(0, 200, 11)]; rng = np.random.default_rng(6); a.line(smooth_open([(0, 170), (80, 130), (170, 90), (300, 60)]), '#7A5240', 9); [([a.circ(x + 9 * math.cos(q), y + 9 * math.sin(q), 8, ['#F6C6D6', '#F3A9C0'][k % 2]) for q in np.arange(5) * math.tau / 5], a.circ(x, y, 4, '#FFE9A8')) for k, (x, y) in enumerate([(t * 300, 172 - t * 112 + rng.uniform(-34, 34)) for t in np.linspace(.04, .96, 24)])]; put('shut1', a)
    # 刷在侧墙上的老广告：底色带砖缝的横纹，像漆在墙上
    for id, bg, fg, t, f, s, ic, ik in (('ad_wash', '#3F6FA8', '#FFFDF6', '数据清洗', 'wei', '当日可取 不丢列', 'moon', '#BFE3F4'), ('ad_fix', '#F0DDB6', '#B23A34', '修伞修表修梯度', 'wei', '老街口左转', 'star', '#E0A83E'), ('ad_soda', '#C4433C', '#FFF3D6', '镜原汽水', 'brush', '透心凉 5 token', 'whale', '#FFF3D6'), ('ad_fit', '#E8BE5C', '#4A3040', '专治过拟合', 'wei', '改衣裤 立等可取', 'cat', '#4A3040'), ('ad_ctx', '#4C8A6E', '#FFFDF0', '上下文寄存', 'wei', '再长也放得下', 'flame', '#F6B552')):
        a = Art(380, 124, bg); [a.rect(0, y, 380, y + 1, lit(bg, -.10)) for y in range(13, 124, 14)]; a.rect(7, 7, 373, 117, None, 0, mix(bg, fg, .62), 3); ICON[ic](a, 20, 30, 62, ik, bg); a.fit(92, 14, 366, 84, t, f, fg, .06); a.fit(110, 88, 350, 112, s, 'hei', mix(bg, fg, .85)); a.grad(1.0, .95); put(id, a)
    im, r = A.build(); return im, r, A.used
