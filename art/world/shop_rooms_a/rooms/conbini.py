"""缓存便利店 CACHE MART：绿白、冷白灯、整面冷柜。x -7.2..4.8，y 0..9，净高 3.3。"""
import math

from kit import parts as P
from kit.paint import dk, icon, lt, mix, pack, sky_board, tile_squares
from kit.room import TEX, Room

W0, W1, D, H = -7.2, 4.8, 9.0, 3.3
G, DG, LM = '#1FA566', '#137A4E', '#BBDD4C'

# ================================================================ 商品资料
CANS = [
    dict(k='cola', n='缓存可乐', en='CACHE COLA', sub='命中率 100%', bg='#D9343F', ac='#FFFFFF', ic='bubble', t='split', f='smile'),
    dict(k='soda', n='冰镇汽水', en='ICE SODA', sub='冰属性 初级', bg='#58B7EE', ac='#EAF8FF', ic='snow', icc='#58B7EE', t='split', f='smile'),
    dict(k='coffee3', n='深夜三点', en='3:00 A.M.', sub='罐装咖啡', bg='#2B2F5B', ac='#C98F55', ic='moon', t='circle', nc='#2B2F5B'),
    dict(k='espresso', n='浓缩咖啡', en='ESPRESSO', sub='双份 加倍清醒', bg='#3A2A2C', ac='#E2AF4F', ic='bean', t='band'),
    dict(k='energy', n='超频', en='OVERCLOCK', sub='能量饮料', bg='#26273D', ac='#7CF25A', ic='bolt', icc='#7CF25A', t='type', f='smile'),
    dict(k='peach', n='白桃气泡', en='PEACH', sub='果汁 10%', bg='#FFB9C6', ac='#FFFFFF', fg='#D94F72', ic='peach', t='circle', nc='#D94F72'),
    dict(k='lime', n='青柠苏打', en='LIME', sub='微糖', bg='#8CCB4B', ac='#FFFFFF', ic='lime', t='split', f='smile'),
    dict(k='grape', n='葡萄汽水', en='GRAPE', sub='气泡很多', bg='#8A5CC8', ac='#EADFFB', ic='grape', t='split'),
    dict(k='orange', n='橙子跳跳', en='JUMP!', sub='摇匀再开', bg='#FF9A2E', ac='#FFF2C9', ic='orange', t='burst', f='smile'),
    dict(k='oolong', n='乌龙一罐', en='OOLONG', sub='无糖', bg='#7A4A2C', ac='#EFD9AE', ic='leaf', icc='#7A9B4E', t='type', f='serifb'),
    dict(k='corn', n='玉米浓汤', en='CORN', sub='热饮 小心烫', bg='#FFCF3E', ac='#FFF6D8', fg='#8A5418', ic='corn', t='circle', nc='#8A5418'),
    dict(k='zero', n='零卡可乐', en='ZERO', sub='零糖零卡', bg='#2D2E47', ac='#D9343F', ic='bubble', t='band', f='smile'),
]
BOTTLES = [
    dict(k='b_cloud', n='云端乌龙', en='CLOUD', sub='无糖', bg='#F5ECD8', ac='#8E5A34', ic='cloud', icc='#C9B79A', t='band', liq='tea1', cap='white'),
    dict(k='b_black', n='冷启动冰红茶', en='COLD BOOT', sub='冰镇更快', bg='#FFD044', ac='#C8402F', ic='lemon', t='band', liq='tea2', cap='yellow', ns=.24),
    dict(k='b_green', n='缓存绿茶', en='GREEN', sub='清爽一整天', bg='#E9F6DC', ac='#3E9C52', ic='leaf', t='band', liq='tea3', cap='green'),
    dict(k='b_water', n='深海矿泉水', en='DEEP SEA', sub='来自很深很深的海', bg='#DFF2FC', ac='#2E6FBE', ic='whale', t='band', liq='aqua', cap='blue'),
    dict(k='b_lemon', n='TOKEN 柠檬茶', en='LEMON', sub='每瓶 100 万 token', bg='#FFF6C4', ac='#F0A51E', ic='lemon', t='band', liq='tea4', cap='yellow', ns=.22),
    dict(k='b_sakura', n='樱花苏打', en='SAKURA', sub='春季限定', bg='#FFE9F0', ac='#E9799B', ic='sakura', t='band', liq='pink', cap='pink'),
    dict(k='b_debug', n='电解质水', en='DEBUG+', sub='出汗就补一点', bg='#FFFFFF', ac='#2E8FE0', ic='bolt', icc='#2E8FE0', t='band', liq='skyl', cap='dblue'),
    dict(k='b_grape', n='葡萄果汁', en='GRAPE', sub='果汁 30%', bg='#EFE4FA', ac='#7D4DB8', ic='grape', t='band', liq='violet', cap='plum'),
    dict(k='b_tomato', n='番茄汁', en='TOMATO', sub='一瓶六个番茄', bg='#E9F4D8', ac='#D8402F', ic='tomato', t='band', liq='red', cap='leaf'),
    dict(k='b_barley', n='大麦茶', en='BARLEY', sub='零咖啡因', bg='#F6E3C1', ac='#9C6A33', ic='bean', t='band', liq='tea2', cap='white'),
]
LIQ = {'tea1': 'fry', 'tea2': 'fryd', 'tea3': 'leafl', 'tea4': 'gold'}
BAGS = [
    dict(k='bag_bit', n='比特薯片', en='BIT CHIPS', sub='原味 0 和 1', bg='#F5B921', ac='#D8323C', ic='chip', t='burst', f='smile'),
    dict(k='bag_nori', n='比特薯片', en='BIT CHIPS', sub='海苔味', bg='#3F9C57', ac='#F6E27A', ic='chip', t='burst', f='smile'),
    dict(k='bag_tom', n='比特薯片', en='BIT CHIPS', sub='番茄味', bg='#E5473F', ac='#FFE08A', ic='tomato', t='burst', f='smile'),
    dict(k='bag_hot', n='一大包辣条', en='HOT!', sub='火属性 全体', bg='#C92A2F', ac='#FFC52E', ic='chili', t='split', f='black'),
    dict(k='bag_latiao', n='辣条', en='LA TIAO', sub='小心上头', bg='#F06A2B', ac='#B3202B', ic='flame', t='circle', nc='#B3202B'),
    dict(k='bag_shrimp', n='虾条', en='SHRIMP', sub='停不下来', bg='#FFE3D2', ac='#F0703F', fg='#FFFFFF', ic='shrimp', t='band', f='smile'),
    dict(k='bag_nut', n='囤囤坚果', en='TUN TUN', sub='先囤着慢慢吃', bg='#A8713F', ac='#F6E3B8', ic='hamster', t='circle', nc='#7A4A22'),
    dict(k='bag_pop', n='爆米花', en='POP!', sub='焦糖味', bg='#FFFFFF', ac='#E5484D', ic='star', t='stripe', nc='#C4303A'),
    dict(k='bag_sea', n='海苔脆脆', en='NORI', sub='每片都有声音', bg='#1F5E48', ac='#BFE3A0', ic='fish', icc='#9ED6B0', t='split'),
    dict(k='bag_puff', n='像素泡芙', en='PIXEL', sub='8 位夹心', bg='#7FB8F0', ac='#FFFFFF', ic='cookie', t='circle', nc='#2E62AE'),
]
BOXES = [
    dict(k='box_stick', n='缓存棒', en='CACHE STICK', sub='巧克力味', bg='#7A3B28', ac='#F6D9A8', ic='choco', t='split', f='smile'),
    dict(k='box_cookie', n='断点曲奇', en='BREAKPOINT', sub='吃到一半也能续上', bg='#3E6FB5', ac='#FFFFFF', ic='cookie', t='circle', nc='#2D4F8A'),
    dict(k='box_berry', n='草莓夹心', en='BERRY', sub='双层', bg='#FF9FB6', ac='#FFFFFF', ic='strawberry', t='circle', nc='#D23C5E'),
    dict(k='box_thin', n='梯度薄脆', en='GRADIENT', sub='一片比一片薄', bg='#FFD66B', ac='#E98A2B', ic='chip', t='band'),
    dict(k='box_cat', n='猫舌饼干', en="CAT'S TONGUE", sub='不含猫', bg='#FFF0D9', ac='#E88B4A', fg='#FFFFFF', ic='cat', t='band', f='smile'),
    dict(k='box_gummy', n='随机软糖', en='SEED 42', sub='每盒口味不同', bg='#6BC7A6', ac='#FFFFFF', ic='star', t='circle', nc='#1F7A5C'),
    dict(k='box_cereal', n='早八麦片', en='MORNING', sub='泡牛奶吃', bg='#4EA0E0', ac='#FFD451', ic='bowl', t='split'),
    dict(k='box_mint', n='薄荷糖', en='MINT', sub='解除幻觉', bg='#D9F5EA', ac='#1E9C7C', fg='#FFFFFF', ic='leaf', icc='#2FB08C', t='band'),
]
CUPS = [
    dict(k='cup_soy', n='断点续面', en='RESUME', sub='酱油味', bg='#B5482C', ac='#F8E6C4', ic='noodle', icc='#7A3B28', t='band', ns=.24, lid='#C95A3A'),
    dict(k='cup_sea', n='断点续面', en='RESUME', sub='海鲜味', bg='#3C7FCB', ac='#FFFFFF', fg='#2D5AA0', ic='shrimp', t='band', ns=.24, lid='#4C90DB'),
    dict(k='cup_tom', n='断点续面', en='RESUME', sub='番茄味', bg='#E8543F', ac='#FFE59A', ic='tomato', t='band', ns=.24, lid='#F06A50'),
    dict(k='cup_curry', n='断点续面', en='RESUME', sub='咖喱味', bg='#E9A42B', ac='#7A4A1C', ic='noodle', icc='#7A4A1C', t='band', ns=.24, lid='#F2B845'),
    dict(k='cup_over', n='过拟合拉面', en='OVERFIT', sub='特辣 只适合你', bg='#2E2A3C', ac='#E5383B', ic='flame', t='band', ns=.22, lid='#45405A'),
]
DAILY = [
    dict(k='d_warm', n='暖宝宝', en='WARM', sub='解除冻结', bg='#FF9A4D', ac='#FFF1D6', ic='flame', t='circle', nc='#D8602A'),
    dict(k='d_cell', n='干电池', en='AA ×4', sub='电属性 初级', bg='#2D3B6B', ac='#FFD451', ic='battery', t='split'),
    dict(k='d_fan', n='手持小风扇', en='BREEZE', sub='风属性 初级', bg='#BFE6FA', ac='#FFFFFF', fg='#2E62AE', ic='fan', t='circle', nc='#2E62AE'),
    dict(k='d_sim', n='流量卡', en='DATA', sub='解除限流', bg='#5B8DEF', ac='#FFFFFF', ic='wifi', icc='#5B8DEF', t='circle', nc='#2E55A8'),
    dict(k='d_aid', n='急救包', en='FIRST AID', sub='解除所有异常', bg='#FFFFFF', ac='#E5484D', fg='#C4303A', ic='cross', t='plain', nc='#C4303A'),
    dict(k='d_backup', n='备份', en='BACKUP', sub='救回掉线的队友', bg='#35C08A', ac='#1B6E52', ic='heart', icc='#FFFFFF', t='plain'),
    dict(k='d_mute', n='静音模式', en='MUTE', sub='不容易被发现', bg='#6B5BA8', ac='#CFC4F2', ic='moon', t='split'),
    dict(k='d_retry', n='断线重连', en='RECONNECT', sub='回到最近的灯塔', bg='#2C6E8F', ac='#F9E08A', ic='rocket', t='split'),
    dict(k='d_tissue', n='云朵纸巾', en='SOFT', sub='三层 120 抽', bg='#DCEBFA', ac='#FFFFFF', fg='#4A78B0', ic='cloud', t='circle', nc='#4A78B0'),
    dict(k='d_note', n='便签本', en='MEMO', sub='贴满才安心', bg='#FFE27A', ac='#F39A3A', fg='#7A4A1C', ic='book', icc='#F0772F', t='plain', nc='#7A4A1C'),
]
MAGS = [
    ('m1', '周刊算力', '#2D3B6B', '#FFD451', 'bolt', '显卡又涨价了', '本期附赠：散热贴'),
    ('m2', '镜原散步', '#F9C9D8', '#D94F72', 'sakura', '樱花道赏花地图', '河堤公园野餐指南'),
    ('m3', '少年TOKEN', '#F0532F', '#FFE14A', 'rocket', '新连载 凌晨三点', '卷首彩页 32 页'),
    ('m4', '猫咪月刊', '#FFE7B0', '#C96A2E', 'cat', '店猫特辑', '谁才是真正的店长'),
    ('m5', '下饭', '#FFFDF4', '#C4303A', 'bowl', '白米饭一百种吃法', '第 1 种：直接吃'),
    ('m6', 'AI 通信', '#3FBF7F', '#0F4F36', 'wifi', '共生计划 第一期', '她们来上学了'),
    ('m7', '慢生活', '#CFE3D4', '#3F6B54', 'leaf', '断网的周末', '把手机放进抽屉'),
    ('m8', '数码情报', '#26273D', '#6FD3FF', 'lens', '镜头配件大横评', '广角 微距 长焦'),
    ('m9', '星座与概率', '#5B3F97', '#F6D9FF', 'star', '本周幸运采样', '温度建议 0.7'),
    ('m10', '深海画报', '#1F5FA8', '#CFEFFF', 'whale', '鲸鱼专号', '它们也会做梦吗'),
]


def _bento(v, k):
    w, h = v.w, v.h
    v.fill('#33354F'); v.rect(3, 3, w - 3, h - 3, '#464A6B', 9)
    rice = lambda x0, y0, x1, y1: (v.rect(x0, y0, x1, y1, '#EDE6D6', 7), v.rect(x0 + 2, y0 + 1, x1 - 2, y1 - 4, '#FFFDF6', 7), [v.ell(x0 + 8 + (i * 37) % (x1 - x0 - 14), y0 + 8 + (i * 23) % (y1 - y0 - 16), 2.4, 1.4, '#EDE8DA') for i in range(14)])
    fry = lambda x, y, r=13: (v.circ(x, y + 2, r, '#A85F24'), v.circ(x, y, r, '#DC9040'), v.circ(x - 3, y - 4, r * .55, '#F0B568'), v.circ(x + 4, y + 3, r * .2, '#BC6F2D'))
    broc = lambda x, y: ([v.circ(x + dx, y + dy, 7, c) for dx, dy, c in ((-6, 2, '#4C8C3C'), (6, 2, '#5BA04A'), (0, -5, '#74B85C'))])
    egg = lambda x, y: (v.rect(x, y, x + 34, y + 16, '#E9B23C', 4), v.rect(x, y, x + 34, y + 13, '#FFE07A', 4), [v.line([(x + 8 + i * 9, y + 2), (x + 8 + i * 9, y + 11)], '#F4C552', 1.6) for i in range(3)])
    if k == 'karaage':
        rice(8, 8, w * .5, h - 30); v.circ(w * .26, h * .42, 9, '#D9343F'); v.circ(w * .25, h * .40, 3, '#F47C7C')
        v.rect(w * .53, 8, w - 8, h - 8, '#5BA04A', 6)
        for x, y in ((.62, .24), (.78, .22), (.90, .34), (.66, .46), (.82, .50)):
            fry(w * x, h * y)
        egg(w * .56, h * .70); broc(w * .86, h * .78)
    elif k == 'salmon':
        rice(8, 8, w * .56, h - 30)
        v.poly([(w * .12, h * .30), (w * .50, h * .22), (w * .54, h * .44), (w * .16, h * .56)], '#E9785A'); v.poly([(w * .13, h * .28), (w * .50, h * .20), (w * .53, h * .39), (w * .17, h * .50)], '#FFA17E')
        for i in range(4):
            v.line([(w * (.2 + i * .08), h * (.27 - i * .015)), (w * (.23 + i * .08), h * (.47 - i * .02))], '#FFD0BC', 2)
        v.rect(w * .60, 8, w - 8, h * .48, '#FFF6E2', 6); egg(w * .64, h * .10); egg(w * .70, h * .26); v.rect(w * .60, h * .53, w - 8, h - 8, '#7A9B4E', 6)
        for i in range(5):
            v.circ(w * (.66 + (i % 3) * .12), h * (.66 + (i // 3) * .16), 8, '#8E63C9'); v.circ(w * (.65 + (i % 3) * .12), h * (.64 + (i // 3) * .16), 3, '#B99AE6')
    elif k == 'deluxe':
        v.fill('#7E2C41'); v.rect(3, 3, w - 3, h - 3, '#A23A50', 9)
        cw, ch = (w - 16) / 3, (h - 16) / 3
        for i in range(3):
            for j in range(3):
                x, y = 8 + i * cw, 8 + j * ch
                v.rect(x + 1.5, y + 1.5, x + cw - 1.5, y + ch - 1.5, ['#FFFDF6', '#5BA04A', '#FFF1D4', '#F6E3C1', '#FFFDF6', '#CFE8D2', '#FFE3D2', '#FFF1D4', '#FFFDF6'][i * 3 + j], 5)
                cx, cy = x + cw / 2, y + ch / 2
                q = i * 3 + j
                if q in (0, 8): v.circ(cx, cy, 7, '#D9343F')
                elif q == 1: fry(cx - 9, cy, 10); fry(cx + 9, cy, 10)
                elif q == 2: egg(cx - 17, cy - 8)
                elif q == 3: icon(v, 'shrimp', cx, cy, 14)
                elif q == 4: v.poly([(cx - 20, cy - 8), (cx + 18, cy - 12), (cx + 20, cy + 6), (cx - 16, cy + 11)], '#FFA17E')
                elif q == 5: broc(cx, cy)
                elif q == 6: icon(v, 'fish', cx, cy, 16)
                elif q == 7: icon(v, 'sakura', cx, cy, 14, bg=None)
    elif k == 'curry':
        rice(8, 8, w * .52, h - 30); v.ell(w * .68, h * .48, w * .27, h * .40, '#B06A22'); v.ell(w * .67, h * .46, w * .25, h * .36, '#CE8A32')
        for x, y, c in ((.60, .36, '#F0772F'), (.74, .32, '#FFE394'), (.80, .52, '#F0772F'), (.64, .60, '#A2624A'), (.74, .68, '#FFE394')):
            v.rect(w * x - 8, h * y - 7, w * x + 8, h * y + 7, c, 3)
    elif k == 'pasta':
        v.ell(w * .5, h * .47, w * .43, h * .40, '#F2C766')
        for i in range(7):
            v.arc(w * .5, h * .47, 12 + i * 8, i * 40, i * 40 + 260, '#FFE09A', 3, 8 + i * 6)
        v.ell(w * .5, h * .42, w * .22, h * .18, '#D9402F'); v.circ(w * .44, h * .38, 9, '#A2624A'); v.circ(w * .56, h * .42, 9, '#A2624A'); icon(v, 'leaf', w * .52, h * .30, 9)
    elif k == 'rice':
        v.fill('#EDE6D6'); rice(6, 6, w - 6, h - 6)
    v.rect(6, h - 27, w * .66, h - 6, '#FFFFFF', 4)
    nm = {'karaage': '炸鸡便当', 'salmon': '三文鱼便当', 'deluxe': '豪华便当', 'curry': '咖喱饭', 'pasta': '番茄意面', 'rice': '白米饭（大）'}[k]
    v.text(12, h - 16.5, nm, 'black', 15, '#C4303A' if k != 'rice' else '#137A4E', 'lm', maxw=w * .6)


def _oni(v, s):
    n, c, c2 = s
    w, h = v.w, v.h
    v.fill('#FEFCF4')
    v.poly([(0, h), (w, h), (w * .80, h * .46), (w * .20, h * .46)], '#2A3D35')
    v.poly([(w * .5, h * .04), (w * .70, h * .46), (w * .30, h * .46)], c)
    v.rect(w * .12, h * .50, w * .88, h * .80, c, 4); v.text(w / 2, h * .65, n, 'black', h * .20, '#FFFFFF', maxw=w * .68)
    v.circ(w * .5, h * .30, w * .075, c2)
    v.line([(w * .5, h * .04), (w * .5, 0)], '#D9343F', 3)


def _sand(v, s):
    n, layers, c = s
    w, h = v.w, v.h
    v.fill('#FBEFD2')
    y = 0
    v.rect(0, 0, w, h * .2, '#F0D29A'); v.rect(0, h * .03, w, h * .2, '#FFF6E0')
    y = h * .2
    for col, q in layers:
        v.rect(0, y, w, y + h * q, col)
        for i in range(9):
            v.circ(i * w / 8, y + h * q, h * .05, col)
        y += h * q
    v.rect(0, h * .84, w, h, '#FFF6E0'); v.rect(0, h * .96, w, h, '#F0D29A')
    v.rect(w * .5 - 34, h * .28, w * .5 + 34, h * .72, '#FFFFFF', 5); v.rect(w * .5 - 34, h * .28, w * .5 + 34, h * .37, c, 3); v.text(w / 2, h * .54, n, 'black', h * .22, dk(c, .3), maxw=60)


def _mag(v, s):
    k, t, bg, ac, ic, l1, l2 = s
    w, h = v.w, v.h
    light = sum(int(bg[i:i + 2], 16) for i in (1, 3, 5)) > 480
    v.grad(0, 0, w, h, [(0, lt(bg, .1)), (1, dk(bg, .14))])
    v.circ(w * .56, h * .54, w * .40, lt(bg, .35)); v.circ(w * .56, h * .54, w * .33, lt(bg, .6))
    icon(v, ic, w * .56, h * .54, w * .28, None, lt(bg, .6))
    v.rect(0, 0, w, h * .20, ac if light else bg); v.text(w / 2, h * .10, t, 'black', h * .125, '#FFFFFF' if light else ac, maxw=w * .92)
    v.rect(0, h * .80, w * .93, h * .885, ac); v.text(w * .05, h * .842, l1, 'black', h * .058, '#FFFFFF' if not light or True and sum(int(ac[i:i + 2], 16) for i in (1, 3, 5)) < 520 else '#33265C', 'lm', maxw=w * .84)
    v.text(w * .05, h * .935, l2, 'sans', h * .047, '#33265C' if light else '#FFFFFF', 'lm', maxw=w * .66)
    v.rect(w * .76, h * .90, w * .96, h * .975, '#FFFFFF')
    for i in range(8):
        v.rect(w * (.78 + i * .021), h * .908, w * (.78 + i * .021) + (1.6 if i % 3 else 2.6), h * .967, '#33265C')


def _row(v, k):
    """冷柜后排：压淡的一整排瓶罐，只当远景。"""
    w, h = v.w, v.h
    v.fill('#D6EAF6')
    n = 11
    for i in range(n):
        x = w * (i + .5) / n
        s = (BOTTLES if k == 'b' else CANS)[(i // 2 * 3) % 10]
        c = mix(s['ac'] if k == 'b' else s['bg'], '#A9C3DD', .42)
        c2 = mix(s['bg'], '#BFD5E8', .4)
        if k == 'b':
            v.rect(x - 15, h * .34, x + 15, h, c, 6); v.poly([(x - 15, h * .40), (x + 15, h * .40), (x + 7, h * .12), (x - 7, h * .12)], c); v.rect(x - 8, h * .03, x + 8, h * .14, mix(c, '#FFFFFF', .4), 2); v.rect(x - 15, h * .50, x + 15, h * .78, c2)
        else:
            v.rect(x - 16, h * .08, x + 16, h, c, 5); v.rect(x - 16, h * .32, x + 16, h * .7, c2); v.rect(x - 13, h * .03, x + 13, h * .1, '#C9D6E6', 3)


def _side(v):
    """货架端板的竖幅。"""
    w, h = v.w, v.h
    v.grad(0, 0, w, h, [(0, '#F4FBF6'), (1, '#D8F0E2')])
    v.rect(0, 0, w, 96, DG); v.rect(0, 96, w, 104, LM); icon(v, 'hamster', w / 2, 52, 36)
    v.vtext(w * .5, 128, '先囤着', 'black', 62, DG, 340); 
    v.text(w / 2, 372, '慢慢吃', 'smile', 36, G)
    for j in range(2):
        _cells(v, 24, 410 + j * 28, 20, 4, ((0, 1, 2, 3), (0, 2))[j], G)
    v.rect(0, h - 26, w, h, G); v.rect(0, h - 33, w, h - 26, LM)


def _tags(v):
    w, h = v.w, v.h
    v.fill('#FFFFFF')
    pr = ['300', '600', '800', '1,200', '500', '400', '2,500', '900', '1,000']
    for i, p in enumerate(pr):
        x = i * w / 9 + 6
        v.rect(x, 2, x + w / 9 - 12, h - 2, '#FFE14A' if i in (2, 6) else '#F4F8F6', 3, line='#C9D4DE', lw=1)
        v.text(x + (w / 9 - 12) * .62, h / 2, p, 'black', h * .62, '#D8323C' if i in (2, 6) else '#31334F')
        v.rect(x + 6, h * .28, x + 26, h * .42, '#9AA3BC'); v.rect(x + 6, h * .56, x + 20, h * .68, '#C3C9DA')


# ================================================================ 发光招牌
def _cells(v, x, y, s, n, on, c='#FFFFFF', gap=.28):
    for i in range(n):
        a = x + i * s * (1 + gap)
        if i in on:
            v.rect(a, y, a + s, y + s, c, s * .22)
        else:
            v.rect(a, y, a + s, y + s, None, s * .22, line=c, lw=max(1.5, s * .1))


def _logo(v, x, y, r):
    v.rect(x - r, y - r, x + r, y + r, DG, r * .34); v.rect(x - r * .9, y - r * .9, x + r * .9, y + r * .9, '#EAF7D0', r * .28)
    icon(v, 'hamster', x, y + r * .1, r * .78)


def _brand(v):
    w, h = v.w, v.h
    v.fill('#FFFFFF')
    v.rect(0, 0, w, h * .15, DG); v.rect(0, h * .15, w, h * .19, LM)
    v.rect(0, h * .85, w, h, G); v.rect(0, h * .81, w, h * .85, LM)
    _logo(v, h * .62, h * .5, h * .29)
    v.text(h * 1.12, h * .5, 'CACHE MART', 'black', h * .37, DG, 'lm')
    x = h * 1.12 + v.tw('CACHE MART', 'black', h * .37) + h * .16
    v.rect(x, h * .30, x + 4, h * .70, LM)
    v.text(x + h * .14, h * .5, '缓存便利店', 'black', h * .30, G, 'lm')
    for j in range(2):
        _cells(v, w - h * .72, h * (.32 + j * .21), h * .15, 3, ((0, 1, 2), (0, 2))[j], G)


def _header(v, zh, en, note, c, c2):
    w, h = v.w, v.h
    v.grad(0, 0, w, h, [(0, lt(c, .14)), (1, c)])
    v.rect(0, h * .88, w, h, c2); v.rect(0, 0, w, h * .06, lt(c, .5))
    v.text(h * .5, h * .47, zh, 'black', h * .52, '#FFFFFF', 'lm')
    x = h * .5 + v.tw(zh, 'black', h * .52) + h * .4
    v.text(x, h * .52, en, 'black', h * .30, lt(c, .55), 'lm')
    v.text(w - h * 2.9, h * .48, note, 'sans', h * .30, '#FFFFFF', 'rm')
    _cells(v, w - h * 2.5, h * .33, h * .28, 6, (0, 1, 2, 3), '#FFFFFF')


def _half(v):
    w, h = v.w, v.h
    v.fill('#FFD93B')
    for i in range(16):
        a0, a1 = math.tau * i / 16, math.tau * (i + .5) / 16
        v.poly([(w * .5, h * .46), (w * .5 + 2 * h * math.cos(a0), h * .46 + 2 * h * math.sin(a0)), (w * .5 + 2 * h * math.cos(a1), h * .46 + 2 * h * math.sin(a1))], '#FFE670')
    v.rect(0, 0, w, h * .12, '#D8323C'); v.text(w / 2, h * .06, '本周限时', 'black', h * .066, '#FFFFFF')
    v.text(w * .5, h * .24, '第二件', 'black', h * .15, '#FFFFFF', st=9, sc='#D8323C', maxw=w * .8)
    v.text(w * .5, h * .46, '半价', 'black', h * .29, '#D8323C', st=12, sc='#FFFFFF', maxw=w * .92)
    v.rect(w * .07, h * .645, w * .93, h * .745, '#FFFFFF', h * .02, line='#D8323C', lw=4); v.text(w * .5, h * .695, '（仅限缓存命中）', 'black', h * .052, '#D8323C', maxw=w * .8)
    icon(v, 'hamster', w * .24, h * .872, h * .088)
    v.text(w * .43, h * .845, '未命中请回源', 'sans', h * .036, '#7A4A1C', 'lm'); v.text(w * .43, h * .90, '按原价结算哦', 'sans', h * .036, '#7A4A1C', 'lm')


def _half_wide(v):
    w, h = v.w, v.h
    v.fill('#FFD93B')
    for i in range(20):
        a0, a1 = math.tau * i / 20, math.tau * (i + .5) / 20
        v.poly([(w * .5, h * .5), (w * .5 + 2 * w * math.cos(a0), h * .5 + 2 * w * math.sin(a0)), (w * .5 + 2 * w * math.cos(a1), h * .5 + 2 * w * math.sin(a1))], '#FFE670')
    v.rect(0, 0, w, h * .07, '#D8323C'); v.rect(0, h * .93, w, h, '#D8323C')
    icon(v, 'hamster', w * .105, h * .50, h * .33)
    v.text(w * .52, h * .37, '第二件半价', 'black', h * .42, '#D8323C', st=8, sc='#FFFFFF', maxw=w * .60)
    v.rect(w * .235, h * .66, w * .805, h * .87, '#D8323C', h * .06); v.text(w * .52, h * .765, '（仅限缓存命中）', 'black', h * .15, '#FFFFFF', maxw=w * .5)
    v.circ(w * .905, h * .5, h * .30, '#FFFFFF'); v.circ(w * .905, h * .5, h * .27, G); v.text(w * .905, h * .42, 'HIT!', 'black', h * .19, '#FFFFFF'); v.text(w * .905, h * .62, '命中有礼', 'black', h * .09, '#EAF7D0')


def _cap(v, big, small, c, tc):
    w, h = v.w, v.h
    v.fill(c); v.rect(0, h * .9, w, h, lt(c, .35))
    v.text(w / 2, h * .36, big, 'black', h * .5, tc, maxw=w * .92); v.text(w / 2, h * .75, small, 'sans', h * .19, '#FFFFFF', maxw=w * .9)


def _food_menu(v, title, items, c):
    w, h = v.w, v.h
    v.fill('#FFFDF4'); v.rect(0, 0, w, h * .2, c); v.text(w * .04, h * .1, title, 'black', h * .13, '#FFFFFF', 'lm')
    _cells(v, w - h * .72, h * .055, h * .09, 5, (0, 1, 2), '#FFFFFF')
    n = len(items)
    for i, (nm, pr, ic, icc) in enumerate(items):
        x = w * (i + .5) / n
        v.rect(w * i / n + 7, h * .26, w * (i + 1) / n - 7, h * .95, lt(c, .86), 10); v.circ(x, h * .50, h * .19, '#FFFFFF'); icon(v, ic, x, h * .50, h * .145, icc)
        v.text(x, h * .765, nm, 'black', h * .085, '#5A3322', maxw=w / n - 22); v.text(x, h * .875, pr, 'black', h * .088, '#D8323C', maxw=w / n - 22)


def _coffee(v):
    w, h = v.w, v.h
    v.fill('#4A2E26'); v.rect(0, h * .9, w, h, '#C98F55'); icon(v, 'cup', w * .11, h * .48, h * .33)
    v.text(w * .22, h * .30, 'CACHE CAFÉ', 'black', h * .22, '#FFE7B8', 'lm'); v.text(w * .22, h * .62, '现磨咖啡', 'black', h * .27, '#FFFFFF', 'lm')
    for i, (a, p) in enumerate((('美式', '800'), ('拿铁', '1,200'), ('浓缩', '2,200'))):
        v.text(w * .66, h * (.20 + i * .25), a, 'black', h * .16, '#FFFFFF', 'lm'); v.text(w * .95, h * (.20 + i * .25), p, 'black', h * .16, '#FFD98A', 'rm')


def _oden_flag(v):
    w, h = v.w, v.h
    v.fill('#C9352F'); v.rect(6, 6, w - 6, h - 6, None, 4, line='#FFE7B8', lw=3); v.vtext(w / 2, h * .06, '关东煮', 'serifb', w * .52, '#FFFFFF', h * .68); v.text(w / 2, h * .765, '任选', 'sans', w * .20, '#FFE7B8'); v.text(w / 2, h * .885, '300', 'black', w * .32, '#FFE14A')


def _cat_sign(v, zh, en, ic, c):
    w, h = v.w, v.h
    v.fill('#FFFFFF'); v.rect(0, 0, h * 1.06, h, c); icon(v, ic, h * .53, h * .5, h * .34, None, c); v.rect(h * 1.06, h * .86, w, h, LM)
    v.text(h * 1.24, h * .36, zh, 'black', h * .40, DG, 'lm', maxw=w - h * 1.4); v.text(h * 1.24, h * .69, en, 'black', h * .17, '#8C93AA', 'lm')


def _pos(v):
    w, h = v.w, v.h
    v.fill('#EAF1F6'); v.rect(0, 0, w, h * .16, DG); v.text(8, h * .08, 'CACHE MART  收银', 'sans', h * .09, '#FFFFFF', 'lm')
    for i, (a, p) in enumerate((('冰镇汽水 ×2', '600'), ('饭团 鲑鱼', '600'), ('白米饭（大）', '300'))):
        v.text(8, h * (.27 + i * .13), a, 'sans', h * .085, '#31334F', 'lm'); v.text(w * .60, h * (.27 + i * .13), p, 'sans', h * .085, '#31334F', 'rm')
    v.rect(6, h * .72, w * .61, h * .93, '#FFFFFF', 4); v.text(w * .58, h * .825, '1,500', 'black', h * .14, '#D8323C', 'rm'); v.text(12, h * .825, '合计', 'sans', h * .09, '#31334F', 'lm')
    for i in range(3):
        for j in range(4):
            v.rect(w * (.65 + i * .115), h * (.21 + j * .19), w * (.755 + i * .115), h * (.37 + j * .19), [G, '#9CC8EE', '#FFD451', '#FF9C42'][j], 3)


def _pos_c(v):
    w, h = v.w, v.h
    v.fill('#17324A'); v.text(w / 2, h * .28, '合计 1,500 token', 'sans', h * .19, '#BFECD2', maxw=w * .9); v.text(w / 2, h * .68, '缓存命中 -300', 'black', h * .21, '#FFE14A', maxw=w * .9)


def _atm(v):
    w, h = v.w, v.h
    v.fill('#2E62AE'); v.text(w / 2, h * .16, '欢迎使用', 'black', h * .15, '#FFFFFF')
    for i, t in enumerate(('取 token', '转账', '查询余额', '打印凭条')):
        v.rect(w * (.06 + (i % 2) * .47), h * (.34 + (i // 2) * .31), w * (.47 + (i % 2) * .47), h * (.59 + (i // 2) * .31), '#FFFFFF', 5); v.text(w * (.265 + (i % 2) * .47), h * (.465 + (i // 2) * .31), t, 'sans', h * .105, '#2E62AE')


def _copier(v):
    w, h = v.w, v.h
    v.fill('#DFF1FB'); v.rect(0, 0, w, h * .2, '#3E9CD6'); v.text(w / 2, h * .1, '多功能一体机', 'sans', h * .13, '#FFFFFF')
    for i, (t, c) in enumerate((('复印', '#FF9C42'), ('打印', G), ('扫描', '#9D82D6'))):
        v.rect(w * (.05 + i * .315), h * .32, w * (.33 + i * .315), h * .86, c, 6); v.text(w * (.19 + i * .315), h * .59, t, 'black', h * .17, '#FFFFFF')


def _exit(v):
    w, h = v.w, v.h
    v.fill('#12A05F'); v.text(w * .40, h * .36, '安全出口', 'black', h * .40, '#FFFFFF', 'mm', maxw=w * .62); v.text(w * .40, h * .76, 'EXIT', 'black', h * .24, '#FFFFFF')
    x, y, s = w * .84, h * .5, h * .4
    v.rect(x - s * .1, y - s, x + s * .95, y + s, '#FFFFFF'); v.circ(x + s * .10, y - s * .62, s * .17, '#12A05F')
    for a, b_ in (((.05, -.35), (.0, .15)), ((.0, .15), (.35, .45)), ((.35, .45), (.3, .85)), ((0, .15), (-.2, .5)), ((-.2, .5), (-.5, .55)), ((.05, -.3), (.42, -.1)), ((.05, -.3), (-.3, -.1))):
        v.line([(x + a[0] * s, y + a[1] * s), (x + b_[0] * s, y + b_[1] * s)], '#12A05F', s * .16)


def _clock(v):
    w = v.w
    v.fill('#FFFFFF'); c = w / 2
    v.circ(c, c, c, '#FFFFFF')
    for i in range(12):
        a = math.tau * i / 12
        v.line([(c + c * .80 * math.sin(a), c - c * .80 * math.cos(a)), (c + c * (.92 if i % 3 else .94) * math.sin(a), c - c * (.92 if i % 3 else .94) * math.cos(a))], '#31334F', 3 if i % 3 else 6)
    _logo(v, c, c * 1.36, c * .17); v.text(c, c * .60, '24h', 'black', c * .24, G)


def _poster(v, bg, title, sub, ic, foot, tc='#FFFFFF', big=.13, icc=None):
    w, h = v.w, v.h
    v.grad(0, 0, w, h, [(0, lt(bg, .2)), (1, dk(bg, .1))])
    v.circ(w * .5, h * .52, w * .40, lt(bg, .45)); v.circ(w * .5, h * .52, w * .34, lt(bg, .75)); icon(v, ic, w * .5, h * .52, w * .27, icc, lt(bg, .75))
    v.text(w / 2, h * .13, title, 'black', h * big, tc, st=4, sc=dk(bg, .55), maxw=w * .9); v.text(w / 2, h * .245, sub, 'sans', h * .052, tc if tc != '#FFFFFF' else '#FFFFFF', st=2, sc=dk(bg, .5), maxw=w * .88)
    v.rect(w * .06, h * .845, w * .94, h * .945, '#FFFFFF', 8); v.text(w / 2, h * .895, foot, 'black', h * .046, dk(bg, .45), maxw=w * .82)


def _coffee_ui(v):
    w, h = v.w, v.h
    v.fill('#2D2A38'); v.text(w / 2, h * .13, '请放好杯子', 'sans', h * .11, '#FFE7B8')
    for i, (t, c) in enumerate((('美式', '#8A5638'), ('拿铁', '#D6A46C'), ('浓缩', '#5F3929'))):
        v.circ(w * (.2 + i * .3), h * .47, h * .16, c); v.circ(w * (.2 + i * .3), h * .47, h * .10, lt(c, .35)); v.text(w * (.2 + i * .3), h * .77, t, 'sans', h * .12, '#FFFFFF')


def _mat(v):
    w, h = v.w, v.h
    v.fill('#1C6B49'); v.rect(12, 12, w - 12, h - 12, None, 16, line='#BBDD4C', lw=5); v.rect(24, 24, w - 24, h - 24, '#22794F', 12)
    icon(v, 'hamster', w * .5, h * .33, h * .2); v.text(w / 2, h * .66, '欢迎光临', 'black', h * .2, '#F2FBE4'); v.text(w / 2, h * .85, 'CACHE MART', 'black', h * .1, '#BBDD4C')


def _feet(v):
    w, h = v.w, v.h
    v.circ(w / 2, h / 2, w / 2, G); v.circ(w / 2, h / 2, w * .46, '#FFFFFF'); v.circ(w / 2, h / 2, w * .43, G)
    for s in (-1, 1):
        v.rell(w * (.5 + s * .11), h * .36, w * .07, h * .13, s * 6, '#FFFFFF'); v.ell(w * (.5 + s * .115), h * .55, w * .05, h * .05, '#FFFFFF')
    v.text(w / 2, h * .74, '请在此排队', 'black', h * .1, '#FFFFFF')


def art(R):
    R.mat('paint', shade='#D3CFEC', tex='shop_pal.png')
    R.mat('wall', color='#FDFDFE', shade='#DEDDF0', tex='conbini_wall.png', tile=(2.4, H))
    R.mat('lamp', 'lamp', shade='#FFFFFF', tex='shop_pal.png', night=1.6)
    R.mat('goods', shade='#C6BDE0', tex='conbini_goods.png', night=0)
    R.mat('sign', 'sign', shade='#DAD6F0', tex='conbini_sign.png', night=1.4)
    R.mat('floor', 'ground', shade='#C5C0E2', tex='conbini_floor.png', tile=.9)
    R.mat('pave', 'ground', shade='#C5C0E2', tex='shop_pave.png', tile=1.2)
    R.mat('ceil', color='#FFFFFF', shade='#E2E1F3', tex='conbini_ceil.png', tile=1.2)
    R.mat('glass', 'glass', color='#E8F8FE', shade='#DCEBF8', alpha=.09); R.soft['goods'] = .55
    R.mat('sky', color='#FFFFFF', shade='#F4F3FB', tex='shop_sky.png')
    g = R.atlas('goods', 2048)
    for s in CANS: g.add(s['k'], 134, 158, pack, s)
    for s in BOTTLES: g.add(s['k'], 146, 104, pack, s)
    for s in BAGS: g.add(s['k'], 182, 252, pack, s)
    for s in BOXES + DAILY: g.add(s['k'], 134, 182, pack, s)
    for s in CUPS:
        g.add(s['k'], 160, 104, pack, s)
        g.add('lid_' + s['k'], 92, 92, lambda v, c=s['lid'], n=s['sub'][:2]: (v.fill(c), v.circ(46, 46, 40, lt(c, .75)), v.text(46, 40, n, 'black', 26, dk(c, .3)), v.text(46, 64, '3 分钟', 'sans', 13, dk(c, .3))))
    for k, s in dict(on_sal=('鲑鱼', '#F0774F', '#FFA17E'), on_tuna=('金枪鱼', '#3E7FCB', '#FFE394'), on_ume=('梅子', '#C9304F', '#F2688A'), on_cod=('明太子', '#E5562F', '#FF9A7A'), on_kelp=('昆布', '#2F7A4E', '#26392F'), on_chick=('照烧鸡', '#B5782C', '#A2624A')).items():
        g.add(k, 116, 106, _oni, s)
    for k, s in dict(sa_egg=('鸡蛋沙拉', (('#FFD95A', .18), ('#FFF0B0', .28), ('#8CCB5B', .14)), '#F0A51E'), sa_ham=('火腿芝士', (('#FFB3B0', .18), ('#FFD451', .12), ('#F59B96', .16), ('#8CCB5B', .14)), '#D9534F'), sa_tuna=('金枪鱼', (('#EAD3B0', .3), ('#8CCB5B', .14), ('#FFFFFF', .14)), '#3E7FCB'), sa_berry=('草莓奶油', (('#FFFFFF', .2), ('#EF4F63', .22), ('#FFFFFF', .18)), '#E0587A')).items():
        g.add(k, 160, 82, _sand, s)
    for k in ('karaage', 'salmon', 'deluxe', 'curry', 'pasta', 'rice'):
        g.add('be_' + k, 208, 156, _bento, k)
    for k, n, bg, ic in (('de_pud', '焦糖布丁', '#F6C24A', 'egg'), ('de_yog', '草莓酸奶', '#FFD3DD', 'strawberry'), ('de_tea', '抹茶冻', '#A9CF72', 'leaf'), ('de_choc', '巧克力慕斯', '#8A5638', 'choco')):
        g.add(k, 120, 70, pack, dict(n=n, sub='每日现做', bg=bg, ac='#FFFFFF', fg='#FFFFFF', ic=ic, t='band', ns=.26))
        g.add(k + '_l', 78, 78, lambda v, c=bg, i=ic: (v.fill(lt(c, .5)), v.circ(39, 39, 34, '#FFFFFF'), icon(v, i, 39, 39, 24)))
    for m in MAGS: g.add(m[0], 150, 200, _mag, m)
    for k, n, bg, ic in (('gum1', '口香糖', '#6BC7A6', 'leaf'), ('gum2', '话梅', '#9C4F63', 'nut'), ('gum3', '润喉糖', '#5B9DE0', 'snow'), ('gum4', '巧克力', '#6B3E2B', 'choco'), ('gum5', '跳跳糖', '#F083A8', 'star'), ('gum6', '橡皮糖', '#F2A93B', 'lemon')):
        g.add(k, 88, 62, lambda v, n=n, c=bg, i=ic: (v.fill(c), v.circ(20, 31, 17, lt(c, .7)), icon(v, i, 20, 31, 12, None, lt(c, .7)), v.text(62, 26, n, 'black', 19, '#FFFFFF', maxw=44), v.rect(42, 42, 82, 52, lt(c, .5), 3)))
    for k, n, bg, ic in (('ice1', '蓝色冰棍', '#56B7EE', 'snow'), ('ice2', '草莓甜筒', '#FF9FB6', 'strawberry'), ('ice3', '巧克力脆皮', '#7A4A33', 'choco'), ('ice4', '抹茶雪糕', '#8DBB57', 'leaf'), ('ice5', '香草杯', '#FFE8A8', 'star')):
        g.add(k, 150, 74, lambda v, n=n, c=bg, i=ic: (v.fill(c), v.poly([(60, 0), (150, 0), (150, 74), (36, 74)], lt(c, .35)), icon(v, i, 30, 36, 24, None, c), v.text(98, 32, n, 'black', 23, '#FFFFFF', st=2.5, sc=dk(c, .5), maxw=88), v.text(98, 57, 'ICE', 'black', 12, dk(c, .4))))
    g.add('tags', 1030, 33, _tags); g.add('row_b', 420, 112, _row, 'b'); g.add('row_c', 420, 74, _row, 'c'); g.add('side', 150, 500, _side)
    g.add('mat', 560, 330, _mat); g.add('feet', 220, 220, _feet)
    g.add('receipt', 60, 72, lambda v: (v.fill('#FFFFFF'), v.text(30, 10, 'CACHE MART', 'black', 8, '#31334F'), [v.rect(6, 20 + i * 8, 6 + [40, 46, 34, 44, 30][i], 23 + i * 8, '#9AA3BC') for i in range(5)]))
    g.add('parcel', 120, 90, lambda v: (v.fill('#D9AE7C'), v.rect(50, 0, 70, 90, '#C6976A'), v.rect(12, 40, 60, 80, '#FFFFFF', 2), [v.rect(17, 46 + i * 7, 17 + [36, 28, 34, 22][i], 49 + i * 7, '#5F667F') for i in range(4)], v.text(92, 22, '易碎', 'black', 15, '#C4303A')))
    g.add('job', 190, 260, lambda v: (v.fill('#FFFDF4'), v.rect(0, 0, 190, 54, DG), v.text(95, 27, '诚聘夜班店员', 'black', 26, '#FFFFFF', maxw=170), v.text(95, 86, '时薪 1,600 token', 'black', 21, '#D8323C', maxw=170), icon(v, 'moon', 95, 140, 34), v.text(95, 192, '凌晨三点不许打瞌睡', 'sans', 17, '#5A4A6A', maxw=170), v.text(95, 217, '会被拉走的', 'sans', 17, '#5A4A6A'), v.rect(24, 234, 166, 236, '#C9C3D8'), v.text(95, 247, '店长 囤囤', 'kai', 15, '#5A4A6A')))
    g.add('board', 300, 200, lambda v: (v.fill('#D9AE7C'), v.rect(6, 6, 294, 194, '#E8C79B'), v.rect(16, 18, 100, 100, '#FFFFFF', 2), v.text(58, 38, '寻猫', 'black', 20, '#C4303A'), icon(v, 'cat', 58, 70, 22), v.rect(112, 14, 196, 84, '#CFE7FA', 2), v.text(154, 34, '春季大扫除', 'sans', 14, '#2E62AE'), v.text(154, 58, '本周六 9:00', 'sans', 13, '#31334F'), v.rect(206, 22, 284, 120, '#FBE3EB', 2), v.text(245, 44, '樱花祭', 'black', 20, '#D94F72'), icon(v, 'sakura', 245, 84, 22, bg='#FBE3EB'), v.rect(30, 112, 120, 180, '#FFE99B', 2), v.text(75, 134, '拼车 去海湾', 'kai', 15, '#5A4A6A'), v.text(75, 158, '还差 1 人', 'kai', 15, '#5A4A6A'), v.rect(134, 96, 196, 178, '#D9F2E2', 2), v.text(165, 118, '家教', 'black', 17, '#137A4E'), v.text(165, 146, '人类优先', 'sans', 12, '#137A4E'), [v.circ(x, y, 4, c) for x, y, c in ((58, 22, '#E54B50'), (154, 18, '#4A8FDB'), (245, 26, '#E54B50'), (75, 116, '#1FA566'), (165, 100, '#F0772F'))]))
    s = R.atlas('sign', 2048)
    s.add('brand', 1500, 232, _brand)
    s.add('h_drink', 1230, 104, _header, '饮料', 'DRINKS', '冰到刚刚好', '#2A9BD8', '#BBDD4C')
    s.add('h_fresh', 1230, 104, _header, '饭团 · 便当 · 三明治', 'FRESH', '每日现做', G, '#FFD451')
    s.add('half', 480, 660, _half); s.add('half_w', 1060, 330, _half_wide)
    s.add('menu1', 460, 282, _food_menu, '热食', (('炸鸡块', '600', 'cookie', '#DC9040'), ('可乐饼', '400', 'egg', None), ('烤肠', '500', 'flame', None)), '#EE752E')
    s.add('menu2', 460, 282, _food_menu, '包子', (('肉包', '500', 'cloud', '#FBEFD8'), ('豆沙包', '450', 'cloud', '#F3E3E6'), ('披萨包', '600', 'cloud', '#FFE3B8')), '#D2454B')
    s.add('menu3', 460, 282, lambda v: (_food_menu(v, '囤囤会员卡', (('积分双倍', '周三', 'crown', None), ('生日礼', '免费', 'heart', None), ('命中返现', '10%', 'bolt', '#FFB836')), G)))
    s.add('cap_a', 420, 110, _cap, '第二件半价', '仅限缓存命中', '#D8323C', '#FFE14A'); s.add('cap_b', 420, 110, _cap, '囤囤会员日', '每周三 积分双倍', DG, '#EAF7D0')
    s.add('coffee', 660, 190, _coffee); s.add('oden', 150, 300, _oden_flag)
    for k, a in dict(c_snack=('零食 · 饼干', 'SNACKS', 'cookie', '#FFCD97'), c_noodle=('泡面 · 速食', 'INSTANT', 'noodle', '#FFE99B'), c_daily=('日用 · 应急', 'DAILY', 'battery', '#CFE7FA'), c_mag=('杂志 · 文具', 'MAGAZINES', 'book', '#FBE3EB')).items():
        s.add(k, 420, 132, _cat_sign, *a)
    s.add('pos', 220, 142, _pos); s.add('pos_c', 160, 90, _pos_c); s.add('atm', 200, 140, _atm); s.add('copier', 180, 110, _copier)
    s.add('exit', 330, 110, _exit); s.add('clock', 170, 170, _clock); s.add('coffee_ui', 150, 110, _coffee_ui)
    s.add('p_new', 330, 470, _poster, '#E8653A', '断点续面', '吃到一半去上课，回来接着吃', 'noodle', '新上市 四种口味', big=.14, icc='#B5482C')
    s.add('p_oni', 330, 470, _poster, '#2F9E68', '饭团节', '三角的才是正统', 'onigiri', '任选三个 1,500 token', big=.15)
    s.add('p_ice', 330, 470, _poster, '#5BB8F0', '冰镇一夏', '冰镇汽水 买二送一', 'snow', '火属性同学适用', big=.13, icc='#3FA3E0')
    s.add('atm_top', 300, 70, lambda v: (v.fill('#2E62AE'), v.text(150, 35, 'ATM 星海银行', 'black', 34, '#FFFFFF')))
    s.add('icebox', 760, 150, lambda v: (v.grad(0, 0, 760, 150, [(0, '#FFC2D6'), (.55, '#BFE3FB'), (1, '#8FD0F6')], horiz=True), icon(v, 'snow', 80, 75, 50, '#FFFFFF'), v.text(330, 78, '冰淇淋', 'black', 84, '#FFFFFF', st=5, sc='#4A8FDB'), v.text(560, 80, 'ICE CREAM', 'black', 40, '#2E62AE'), icon(v, 'strawberry', 706, 78, 40)))
    s.add('emerg', 760, 120, lambda v: (v.fill('#2B2F5B'), v.rect(0, 104, 760, 120, '#FFD451'), icon(v, 'moon', 60, 52, 38), v.text(120, 52, '维护时刻 应急专区', 'black', 54, '#FFFFFF', 'lm'), v.text(740, 54, '3:00 A.M.', 'black', 34, '#FFD451', 'rm')))
    s.add('staff', 200, 80, lambda v: (v.fill('#FFFFFF'), v.text(100, 30, '员工专用', 'black', 32, DG), v.text(100, 60, 'STAFF ONLY', 'black', 18, '#8C93AA')))
    s.add('bins', 180, 70, lambda v: [v.fill('#FFFFFF')] + [(v.rect(6 + i * 58, 6, 58 + i * 58, 64, c, 6), v.text(32 + i * 58, 35, t, 'black', 20, '#FFFFFF')) for i, (t, c) in enumerate((('可燃', '#E8602C'), ('瓶罐', '#3E8FD6'), ('其它', '#6C7390')))])
    g.add('logo', 108, 90, lambda v: (v.fill('#FFFFFF'), _logo(v, 54, 45, 38)))
    s.add('clogo', 620, 150, lambda v: (v.fill('#FFFFFF'), _logo(v, 78, 75, 60), v.text(160, 56, 'CACHE MART', 'black', 62, DG, 'lm'), v.text(162, 116, '先囤着，慢慢用', 'sans', 32, G, 'lm'), _cells(v, 420, 96, 26, 5, (0, 1, 3), G)))


def wall_tex(path):
    """墙面：暖白墙板带竖向浅缝，腰线是绿白彩条。整张对应 2.4 米宽、3.3 米高。"""
    from kit.paint import Cv, save_png
    w, h = 512, 1024
    v = Cv(w, h)
    v.grad(0, 0, w, h, [(0, '#FFFFFF'), (.6, '#FBFBFD'), (1, '#F1F2F8')])
    for i in range(3):
        x = w * (i + .5) / 3
        v.rect(x - 1.2, 0, x + 1.2, h, '#DFE2EC'); v.rect(x + 1.2, 0, x + 2.6, h, '#FFFFFF')
    y = lambda z: h * (1 - z / H)
    v.rect(0, y(1.06), w, y(.94), G); v.rect(0, y(.915), w, y(.885), LM); v.rect(0, y(.88), w, y(.10), '#EAF6EF')
    for i in range(6):
        x = w * (i + .5) / 6
        v.rect(x - 1, y(.88), x + 1, y(.10), '#D3E8DB')
    save_png(v.done('#FFFFFF').convert('RGB'), path)


def textures():
    tile_squares(TEX / 'conbini_floor.png', ['#FAFBFD', '#F1F3F9', '#E9EDF5'], 2, 512, '#CBD2E0', 2.6, gloss=.30, pattern=lambda i, j: (i + j) % 2)
    wall_tex(TEX / 'conbini_wall.png')
    tile_squares(TEX / 'conbini_ceil.png', ['#FBFBFE', '#F6F6FC'], 2, 512, '#D3D6E6', 5, pattern=lambda i, j: (i + j) % 2)


# ================================================================ 模型
def goods_fns(b):
    c = {s['k']: (.072, lambda b, k=s['k'], sm=s['k'] == 'espresso': P.can(b, '@' + k, .029 if sm else .033, .096 if sm else .122, 6, arc=230)) for s in CANS}
    bo = {s['k']: (.078, lambda b, s=s: P.bottle(b, '@' + s['k'], LIQ.get(s['liq'], s['liq']), s['cap'], .034, .214, 6, arc=230)) for s in BOTTLES}
    big = {s['k']: (.118, lambda b, s=s: P.bottle(b, '@' + s['k'], LIQ.get(s['liq'], s['liq']), s['cap'], .052, .315, 7, arc=230)) for s in BOTTLES}
    bags = {s['k']: (.186, lambda b, s=s: P.bag(b, '@' + s['k'], {'bag_bit': 'yellow', 'bag_nori': 'leafd', 'bag_tom': 'red', 'bag_hot': 'dred', 'bag_latiao': 'dorange', 'bag_shrimp': 'peach', 'bag_nut': 'brown', 'bag_pop': 'white', 'bag_sea': 'forest', 'bag_puff': 'sky'}[s['k']], .178, .235, .085, 3, 3)) for s in BAGS}
    side = {'box_stick': 'choco', 'box_cookie': 'blue', 'box_berry': 'pink', 'box_thin': 'yellow', 'box_cat': 'cream', 'box_gummy': 'mint', 'box_cereal': 'skyd', 'box_mint': 'mintl', 'd_warm': 'orange', 'd_cell': 'navy', 'd_fan': 'skyl', 'd_sim': 'blue', 'd_aid': 'white', 'd_backup': 'term', 'd_mute': 'violet', 'd_retry': 'teal', 'd_tissue': 'skyl', 'd_note': 'yellow'}
    bx = {s['k']: (.128, lambda b, k=s['k']: P.boxp(b, '@' + k, side[k], .122, .2, .168)) for s in BOXES + DAILY}
    cu = {s['k']: (.104, lambda b, k=s['k']: P.cup_lid(b, '@' + k, '@lid_' + k, .037, .049, .108, 8)) for s in CUPS}
    return c, bo, big, bags, bx, cu


def fridge(b, x0, n, w, bo, big, ca):
    """整墙玻璃门冷柜，门面在 y=8.12。"""
    yf, yb, x1, zt = 8.12, 8.93, x0 + n * w, 2.08
    b.box(x0, yf + .06, 0, x1, yb, .15, 'dgrey', skip='nbt')
    for i in range(int((x1 - x0) / .12)):
        b.box(x0 + .03 + i * .12, yf + .052, .05, x0 + .11 + i * .12, yf + .06, .1, 'ink', skip='nbwe')
    b.face(((x0, yb, .15), (x1, yb, .15), (x1, yb, zt), (x0, yb, zt)), '!coolglow', t=(.2, .2, 1, 1))
    b.face(((x0, yf + .06, .15), (x1, yf + .06, .15), (x1, yb, .15), (x0, yb, .15)), 'white', t=(.8,) * 4)
    b.box(x0, yf, zt, x1, yb, 2.1, 'white', skip='ntb', bottom='white')
    b.face(((x0, yb, zt), (x1, yb, zt), (x1, yf, zt), (x0, yf, zt)), 'white', t=(1,) * 4)
    for i in range(n + 1):
        x = x0 + i * w
        b.box(x - .022, yf + .05, .15, x + .022, yb, zt, 'white', skip='ntb', k=-1.)
        b.box(x - .012, yf + .044, .2, x + .012, yf + .05, zt - .05, '!led', skip='n')
    lv = (.17, .60, .92, 1.24, 1.545, 1.76)
    kb, kc = list(bo), list(ca)
    for i in range(n):
        a, c = x0 + i * w + .03, x0 + (i + 1) * w - .03
        for j, z in enumerate(lv):
            if j:
                b.box(a - .01, yf + .13, z - .016, c + .01, yb, z, 'white', skip='nwe', k=-1.)
                P.price_rail(b, a - .01, c + .01, yf + .13, z, per=.9, h=.03)
            items = [big[k] for k in (kb[(i * 3) % len(kb):] + kb)[:3]] if j == 0 else ([bo[k] for k in (kb[(i * 2 + j * 3) % len(kb):] + kb)[:4]] if j < 4 else [ca[k] for k in (kc[(i * 3 + j * 5) % len(kc):] + kc)[:4]])
            P.fill(b, a, c, yf + .2, z, items, gap=.004, jit=.003, reps=(2, 3), rot=6)
            hh = (.33, .235, .235, .235, .15, .15)[j]
            b.sheet(a - .01, z, c + .01, z + hh, yf + .33, '@row_c' if j > 3 else '@row_b', k=-1.)
        # 门框、把手、玻璃
        x, X = x0 + i * w + .012, x0 + (i + 1) * w - .012
        f = 'dgreen'
        b.box(x, yf, .16, x + .045, yf + .035, zt, f, .006, skip='n'); b.box(X - .045, yf, .16, X, yf + .035, zt, f, .006, skip='n')
        b.box(x + .045, yf, .16, X - .045, yf + .035, .215, f, .006, skip='nwe'); b.box(x + .045, yf, zt - .05, X - .045, yf + .035, zt, f, .006, skip='nwe')
        b.face(((x + .045, yf + .018, .215), (X - .045, yf + .018, .215), (X - .045, yf + .018, zt - .05), (x + .045, yf + .018, zt - .05)), '~glass')
        for q, r in ((.16, .13), (.36, .05)):
            p = x + .05 + q * w
            b.face(((p, yf + .012, .3), (p + r, yf + .012, .3), (p + r + .3, yf + .012, 1.98), (p + .3, yf + .012, 1.98)), '~glass')
        h = X - .075 if i % 2 == 0 else x + .075
        b.tube([(h, yf, .86), (h, yf - .045, .88), (h, yf - .045, 1.34), (h, yf, 1.36)], .011, 'chrome', 6, caps=False)


def fresh(b, x0, x1, R):
    """开放式冷藏柜：便当、饭团、三明治、甜品。"""
    yf, yb = 7.95, 8.93
    prof = [(yf + .10, 0), (yf + .10, .1), (yf + .02, .16), (yf, .28), (yf, .42), (yf + .03, .5)]
    poly = [(p[0], p[1]) for p in prof] + [(yb, .5), (yb, 0)]
    P.poly_x(b, x0, x1 - x0, poly, 'white', 'white', False, bev=0, smooth=45)
    b.box(x0, yf - .008, .285, x1, yf + .004, .36, 'green', .003, skip='nwe'); b.box(x0, yf - .006, .375, x1, yf + .004, .4, 'lime', skip='nwe')
    b.box(x0, yf + .088, 0, x1, yf + .097, .09, 'dgrey', skip='nweb')
    b.face(((x0, yb, .5), (x1, yb, .5), (x1, yb, 2.1), (x0, yb, 2.1)), '!coolglow', t=(.3, .3, 1, 1))
    for x in (x0, x1):
        P.poly_x(b, x - (.03 if x == x1 else 0), .03, [(yf + .02, .5), (yb, .5), (yb, 2.12), (yf + .22, 2.12), (yf + .16, 1.5), (yf + .1, .8)], 'white', 'white', 'white', bev=0)
    b.box(x0 + .03, yf + .166, 2.06, x1 - .03, yb, 2.116, 'white', skip='nwe'); b.box(x0 + .05, yf + .2, 2.045, x1 - .05, yf + .25, 2.06, '!led', skip='t')
    sh = ((.52, yf + .05), (.86, yf + .3), (1.12, yf + .37), (1.40, yf + .43), (1.68, yf + .49))
    for i, (z, y) in enumerate(sh):
        if i:
            b.box(x0 + .03, y, z - .018, x1 - .03, yb, z, 'white', skip='nwe')
            b.box(x0 + .03, y + .012, z - .028, x1 - .03, y + .022, z - .018, '!led', skip='t')
        P.price_rail(b, x0 + .03, x1 - .03, y, z, per=1.0)
    a, c = x0 + .05, x1 - .05
    K = lambda k, tray, w=.205, d=.155, h=.046: (w + .008, lambda b: P.bento(b, '@be_' + k, tray, w, d, h))
    big = [K('karaage', 'ink'), K('salmon', 'ink'), K('curry', 'slate'), K('pasta', 'ink'), K('rice', 'white')]
    for q, y in ((0, yf + .16), (1, yf + .34)):
        with b.at(0, 0, .52 + q * .035):
            P.fill(b, a, c, y, 0, big, gap=.012, jit=.004, reps=(2, 3), rot=1.5, start=q * 2)
            if q == 0:
                P.fill(b, a, a + 1.7, y, .048, big[:2], gap=.012, reps=(2, 3), rot=2, start=0)
    P.fill(b, a, c, sh[1][1] + .1, .86, [K('deluxe', 'wine', .215, .165, .055), K('salmon', 'ink'), K('deluxe', 'wine', .215, .165, .055), K('karaage', 'ink')], gap=.014, reps=(2, 3), rot=1.5)
    on = [(.112, lambda b, k=k: P.onigiri(b, '@' + k)) for k in ('on_sal', 'on_tuna', 'on_ume', 'on_cod', 'on_kelp', 'on_chick')]
    P.fill(b, a, c, sh[2][1] + .05, 1.12, on, gap=.006, reps=(3, 5), rot=3)
    P.fill(b, a + .05, c - .05, sh[2][1] + .11, 1.12, on, gap=.006, reps=(3, 5), rot=3)
    sa = [(.16, lambda b, k=k: P.sandwich(b, '@' + k)) for k in ('sa_egg', 'sa_ham', 'sa_tuna', 'sa_berry')]
    P.fill(b, a, c, sh[3][1] + .06, 1.40, sa, gap=.008, reps=(2, 4), rot=2)
    P.fill(b, a + .04, c, sh[3][1] + .075, 1.478, sa, gap=.02, reps=(2, 4), rot=3)
    de = [(.092, lambda b, k=k: P.cup_lid(b, '@' + k, '@' + k + '_l', .034, .043, .062, 7)) for k in ('de_pud', 'de_yog', 'de_tea', 'de_choc')]
    P.fill(b, a, c, sh[4][1] + .06, 1.68, de, gap=.010, reps=(3, 5), rot=8)
    P.fill(b, a + .02, c, sh[4][1] + .15, 1.68, de, gap=.010, reps=(3, 5), rot=8)
    P.fill(b, a, c, sh[4][1] + .07, 1.742, de, gap=.018, reps=(3, 4), rot=8, start=1)


def counter(b, R, bx):
    """收银台：局部坐标里顾客在 -Y，长边沿 X；放到世界里朝西。"""
    L = 2.45
    with b.at(2.5, 4.75, 0, rz=-90), b.tag('收银台'):
        b.box(-L + .05, .07, 0, L - .05, .6, .1, 'dgrey', skip='bt')
        b.rbox(-L, 0, .1, L, .65, .9, .06, 'white', bev=0, seg=3)
        b.box(-L + .06, -.01, .60, L - .06, .002, .73, 'green', .004, skip='n'); b.box(-L + .06, -.008, .755, L - .06, .002, .785, 'lime', .003, skip='n')
        b.box(-L + .06, -.006, .1, L - .06, .002, .16, 'dgreen', .002, skip='nb')
        for x in (-1.72, -.1, 1.82):
            b.sheet(x - .36, .28, x + .36, .28 + .72 * 150 / 620, -.0025, '@clogo')
        b.rbox(-L - .05, -.05, .9, L + .05, .7, .945, .05, 'offwhite', bev=.012, seg=3)
        b.box(-L, -.052, .905, L, -.049, .918, 'green', skip='n')
        # 收银区前的小糖果架
        for x in (.95, -.85):
            for i, z in enumerate((.32, .56)):
                b.box(x - .36, -.2 + i * .05, z - .015, x + .36, 0, z, 'white', .004, skip='n'); b.box(x - .36, -.205 + i * .05, z - .018, x + .36, -.197 + i * .05, z + .020, 'green', .002)
                P.fill(b, x - .34, x + .34, -.10 + i * .02, z, [(.088, lambda b, k=k: P.boxp(b, '@' + k, 'white', .084, .1, .06 + .03 * (len(k) % 2))) for k in ('gum1', 'gum2', 'gum3', 'gum4', 'gum5', 'gum6')], reps=(1, 2), rot=1, gap=.004)
            for s in (-1, 1):
                b.box(x + s * .37 - .008, -.21, .26, x + s * .37 + .008, 0, .66, 'lgrey', .003, skip='n')
        z = .945
        # 热食柜
        with b.at(2.0, .33, z):
            b.rbox(-.34, -.24, 0, .34, .24, .06, .03, 'steel', bev=.006); b.rbox(-.34, -.24, .5, .34, .24, .58, .03, 'dorange', bev=.012, bottom='cream'); b.sheet(-.3, .515, .3, .565, -.2425, b.sub('@menu1', .02, .81, .72, .99))
            for sx in (-1, 1):
                for sy in (-1, 1):
                    b.box(sx * .325 - .01, sy * .225 - .01, .06, sx * .325 + .01, sy * .225 + .01, .5, 'chrome', skip='tb')
            P.pane(b, -.32, .06, .32, .5, -.23); b.face(((.33, -.22, .06), (.33, .22, .06), (.33, .22, .5), (.33, -.22, .5)), '~glass'); b.face(((-.33, .22, .06), (-.33, -.22, .06), (-.33, -.22, .5), (-.33, .22, .5)), '~glass')
            b.box(-.3, -.03, .485, .3, .03, .5, '!amber', skip='t'); b.box(-.32, -.2, .27, .32, .22, .285, 'steel')
            for i in range(9):
                b.ball(-.26 + (i % 5) * .125 + (i // 5) * .05, -.11 + (i // 5) * .15, .315 + (i % 2) * .008, .046, ('fry', 'fryl')[i % 2], 11, 6, sy=.85, sz=.75, k=-1.)
            for i in range(6):
                b.rbox(-.29 + i * .1, -.15, .062, -.21 + i * .1, -.02, .092, .035, ('fry', 'fryl')[i % 2], bev=.012, seg=3, k=-1.)
            for i in range(5):
                b.tube([(-.25 + i * .12, .02, .09), (-.25 + i * .12, .19, .09)], .024, ('meat', 'fryd')[i % 2], 9, k=-1.); b.tube([(-.25 + i * .12, -.04, .09), (-.25 + i * .12, .02, .09)], .005, 'birch', 4, caps=False)
        # 包子蒸箱
        with b.at(1.42, .34, z):
            b.rbox(-.2, -.18, 0, .2, .18, .07, .05, 'steel', bev=.006); b.rbox(-.2, -.18, .52, .2, .18, .6, .05, 'red', bev=.015, bottom='cream'); b.sheet(-.075, .529, .075, .591, -.1825, b.sub('@menu2', .03, .81, .3, .99))
            b.prism(b.rrect(-.185, -.165, .185, .165, .06, 3), .07, .52, '~glass', False, False)
            for k in range(3):
                zz = .085 + k * .145
                b.cyl(0, 0, zz, zz + .01, .15, 'chrome', n=12, bottom=True)
                for i in range(5):
                    a = i * 72 + k * 30
                    with b.at(.09 * math.cos(math.radians(a)), .09 * math.sin(math.radians(a)), zz + .01):
                        b.lathe([(.041, 0), (.048, .016), (.043, .034), (.028, .048), (.010, .055), (0, .051)], ('rice', 'butter', 'pinkl')[k], 12, k=-1.)
            b.box(-.02, .05, .1, .02, .09, .5, '!amber', skip='tb')
        P.register(b, x=.92, y=.36, z=z)
        P.card_reader(b, .55, .12, z)
        # 关东煮
        with b.at(.02, .33, z):
            b.rbox(-.355, -.245, 0, .355, .245, .132, .03, 'steel', bev=.0, seg=2, top=False)
            for r in ((-.36, -.25, .36, -.225), (-.36, .225, .36, .25), (-.36, -.225, -.335, .225), (.335, -.225, .36, .225)):
                b.box(*r[:2], .13, *r[2:], .16, 'chrome', .006, skip='b')
            b.face(((-.336, -.226, .118), (.336, -.226, .118), (.336, .226, .118), (-.336, .226, .118)), 'broth', t=(.9, .9, .6, .6))
            for p, q in (((-.336, -.226), (.336, -.226)), ((.336, -.226), (.336, .226)), ((.336, .226), (-.336, .226)), ((-.336, .226), (-.336, -.226))): b.face(((*q, .117), (*p, .117), (*p, .1355), (*q, .1355)), 'steel', t=(.3, .3, .6, .6))
            b.box(-.335, -.008, .06, .335, .008, .15, 'chrome', skip='bwe')
            for x in (-.112, .112):
                b.box(x - .008, -.225, .06, x + .008, .225, .147, 'chrome', skip='bns')
            for i in range(4):
                b.cyl(-.285 + (i % 2) * .1, -.165 + (i // 2) * .09, .1, .137, .043, 'radish', 'radish', 10, bev=.006)
                b.ball(.0 + (i % 2) * .09 - .045, -.16 + (i // 2) * .09, .122, .036, 'cream', 8, 4, sx=1.15)
            for i in range(4):
                b.tube([(.15, -.19 + i * .05, .128), (.31, -.19 + i * .05, .128)], .021, 'chikuwa', 7); b.box(.19, -.212 + i * .05, .146, .27, -.168 + i * .05, .15, 'fry', skip='b')
            for i in range(3):
                b.prism([(-.3 + i * .055, .04), (-.25 + i * .055, .12), (-.31 + i * .055, .12)], .1, .138 + .003 * (i % 3), 'konjac', bev=.004)
                for k in range(3):
                    b.ball(-.06 + i * .06, .06 + k * .045, .128, .022, 'tofu', 6, 3)
                b.tube([(-.06 + i * .06, .03, .128), (-.06 + i * .06, .21, .15)], .004, 'birch', 4, caps=False)
                b.rbox(.14 + i * .066, .05, .1, .195 + i * .066, .12, .14, .018, 'fryl', bev=.01, seg=2)
            b.tube([(.27, .12, .13), (.29, .2, .22), (.29, .23, .34)], .006, 'chrome', 5)
            with b.at(-.52, .1, 0):
                b.cyl(0, 0, 0, .012, .06, 'walnut', n=10); b.cyl(0, 0, .012, .5, .008, 'walnut', False, 6); b.box(-.01, -.01, .47, .13, .01, .485, 'walnut'); b.card(.0, .17, .13, .465, -.002, '@oden', back='@oden')
        P.register(b, x=-.92, y=.36, z=z)
        P.card_reader(b, -1.3, .12, z)
        # 北端：抽奖箱、绿植、传单
        with b.at(-1.72, .32, z):
            b.rbox(-.15, -.14, 0, .15, .14, .26, .02, 'red', 'dred', bev=.01); b.sheet(-.13, .03, .13, .23, -.1425, b.sub('@half_w', .80, .1, 1, .9)); b.cyl(0, 0, .26, .264, .06, 'ink', n=12)
        with b.at(-2.16, .3, z):
            b.box(-.11, -.03, 0, .11, .1, .02, 'lgrey'); [b.box(-.1 + i * .072, 0 + .012 * i, .02, -.035 + i * .072, .006 + .012 * i, .15, c, south=q) for i, (c, q) in enumerate((('white', '@job'), ('white', '@job'), ('white', '@job')))]
        # 购物袋挂架
        with b.at(.36, .5, z):
            b.box(-.14, -.05, 0, .14, .05, .015, 'steel'); [b.cyl(s * .12, 0, 0, .3, .006, 'chrome', False, 5) for s in (-1, 1)]; b.box(-.11, -.02, .02, .11, .02, .27, 'white', .01, skip='b')


def back_wall(b, R):
    """收银台背后：矮柜、微波炉、热水壶、快递架、三联灯箱和大店招。"""
    with b.at(W1, 4.75, 0, rz=-90), b.tag('背柜'):
        # 局部：x 向南，-Y 朝西（朝顾客），墙在 y=0
        b.box(-2.45, -.48, 0, 2.45, -.02, .08, 'dgrey', skip='nb'); b.box(-2.45, -.5, .08, 2.45, 0, .88, 'white', .008, skip='nb')
        b.box(-2.47, -.52, .88, 2.47, 0, .915, 'offwhite', .008, skip='n')
        for i in range(7):
            x = -2.42 + i * .694
            b.box(x, -.512, .12, x + .67, -.5, .85, 'mintl' if i % 2 else 'white', .006, skip='n'); b.box(x + .27, -.526, .77, x + .4, -.512, .785, 'steel', .003, skip='n')
        z = .915
        for x in (1.35, .72):
            with b.at(x, -.25, z):
                b.rbox(-.26, -.2, .01, .26, .2, .3, .02, 'ink', bev=.01, seg=2); b.box(-.24, -.206, .03, .1, -.198, .28, 'slate', .006, skip='n'); P.pane(b, -.21, .06, .07, .25, -.211)
                b.box(.13, -.206, .03, .24, -.199, .28, 'dgrey', .003, skip='n'); b.box(.145, -.209, .22, .225, -.206, .26, '!ledgreen', skip='n')
                for k in range(3):
                    b.box(.15, -.21, .06 + k * .045, .22, -.206, .09 + k * .045, 'lgrey', skip='n')
                b.box(.1, -.22, .06, .115, -.206, .26, 'chrome', .003, skip='n')
        with b.at(.2, -.25, z):
            b.lathe([(.085, 0), (.09, .02), (.075, .2), (.06, .23), (.02, .245), (0, .245)], 'steel', 14); b.tube([(.08, 0, .04), (.13, 0, .08), (.12, 0, .2), (.06, 0, .22)], .009, 'ink', 6, caps=False)
        for i in range(3):
            with b.at(-.12 - i * .13, -.22, z):
                P.jar(b, ('choco', 'fryd', 'walnut')[i], 'lgrey', .05, .17, 10)
        for i, (x, w, h, d) in enumerate(((-.9, .36, .24, .3), (-1.32, .42, .3, .34), (-1.3, .3, .2, .26), (-1.82, .4, .36, .34), (-2.2, .3, .22, .3))):
            zz = z + (.3 if i == 2 else 0)
            with b.at(x, -.25, zz, rz=(-3, 2, 5, -2, 4)[i]):
                b.box(-w / 2, -d / 2, 0, w / 2, d / 2, h, 'cork', .004, skip='nb', south='@parcel'); b.box(-.03, -d / 2 - .001, h - .0, .03, d / 2, h + .002, 'tan', skip='bn')
        # 上层隔板和杂物
        b.box(-2.4, -.3, 1.42, -.55, 0, 1.45, 'white', .006, skip='n')
        for x in (-2.35, -1.5, -.6):
            b.box(x - .012, -.26, 1.3, x + .012, 0, 1.42, 'lgrey', skip='nt')
        for i in range(7):
            with b.at(-2.2 + i * .235, -.15, 1.45, rz=(-4, 3, 0, 5, -2, 4, 1)[i]):
                if i % 3 == 0:
                    P.boxp(b, '@parcel', 'cork', .2, .2, .15)
                else:
                    P.boxp(b, '@' + ('d_tissue', 'd_aid', 'box_cereal', 'd_cell')[i % 4], 'white', .13, .16, .18)
        # 三联菜单灯箱
        for i, k in enumerate(('menu1', 'menu2', 'menu3')):
            x = 1.78 - i * 1.02
            b.box(x - .48, -.1, 1.5, x + .48, 0, 2.1, 'dgrey', .012, skip='n'); b.sheet(x - .455, 1.525, x + .455, 2.075, -.102, '@' + k)
        b.sheet(-2.05, 1.72, -1.75, 2.12, -.004, '@job')
        P.clock(b, -2.3, -.0, 1.98, .15, '@clock', 'dgreen')
        # 大店招（立体边框）
        b.box(-2.62, -.14, 2.3, 2.62, 0, 3.12, 'white', .02, skip='n')
        b.sheet(-2.59, 2.325, 2.59, 2.325 + 5.18 * 232 / 1500 - .01, -.1425, '@brand')
        b.box(-2.62, -.16, 2.26, 2.62, -.02, 2.3, 'lime', .006, skip='n')


def magazine_rack(b, x0, x1):
    with b.at(0, .16, 0, rz=180), b.tag('杂志架'):
        a, c = -x1, -x0
        b.box(a, -.42, 0, c, 0, .16, 'dgreen', .008, skip='nb')
        P.poly_x(b, a - .02, .025, [(-.44, 0), (0, 0), (0, 1.16), (-.12, 1.16), (-.44, .34)], 'white', 'white', 'white'); P.poly_x(b, c - .005, .025, [(-.44, 0), (0, 0), (0, 1.16), (-.12, 1.16), (-.44, .34)], 'white', 'white', 'white')
        ks = ['@' + m[0] for m in MAGS]
        for t in range(3):
            y, z = -.40 + t * .125, .2 + t * .29
            b.box(a, y - .02, z - .04, c, y + .16, z, 'lgrey', .004, skip='nwe'); b.box(a, y - .03, z - .04, c, y - .02, z + .045, 'white', .003, skip='we')
            b.face(((a, y + .10, z), (c, y + .10, z), (c, y + .16, z + .3), (a, y + .16, z + .3)), 'mintl', t=(0, 0, 1, 1))
            n = int((c - a) / .212)
            k = b.rng.randrange(10)
            for i in range(n):
                if b.rng.random() < .3: k += b.rng.randint(1, 4)
                with b.at(a + (c - a) * (i + .5) / n + b.rng.uniform(-.006, .006), y + .02, z, rz=b.rng.uniform(-2, 2), rx=-17):
                    for q in range(2 if i % 3 else 1):
                        with b.at(0, q * .012, q * .004):
                            P.magazine(b, ks[(k + i) % 10])


def mascot(b, x, y, rz):
    """店长囤囤：仓鼠立像，抱着一颗「缓存块」。"""
    with b.at(x, y, 0, rz=rz), b.tag('囤囤'):
        b.cyl(0, 0, 0, .07, .3, 'dgreen', 'green', 24, bev=.015)
        with b.at(0, 0, .07):
            fur, belly = 'fryl', 'cream'
            b.ball(0, .01, .27, .235, fur, 32, 18, sy=.86, sz=1.12, k=-1.)                       # 身体
            b.ball(0, -.075, .25, .175, belly, 28, 16, sy=.85, sz=1.12, k=-1.)
            with b.at(0, -.005, .60):
                b.ball(0, 0, 0, .245, fur, 36, 20, sy=.86, sz=.86, k=-1.)                       # 头
                for s in (-1, 1):
                    b.ball(s * .115, -.105, -.055, .115, belly, 28, 16, sy=.82, sz=.82, k=-1.)      # 囤满的腮帮
                    b.ball(s * .165, .0, .165, .07, fur, 10, 6, sy=.5); b.ball(s * .165, -.02, .165, .042, 'pink', 8, 5, sy=.5)
                    b.ball(s * .085, -.196, .035, .027, 'ink', 9, 6, sy=.5); b.ball(s * .078, -.211, .046, .008, 'snow', 6, 4)
                    b.ball(s * .172, -.176, -.040, .027, 'pink', 10, 6, sy=.5, k=-1.)
                b.ball(0, -.215, -.012, .016, 'rose', 7, 5, sx=1.3, sy=.6); b.box(-.02, -.212, -.085, .02, -.202, -.05, 'snow', .004)
                # 帽子
                b.lathe([(.205, .085), (.215, .1), (.205, .15), (.15, .235), (.06, .265), (0, .27)], 'green', 24); b.ball(0, 0, .275, .018, 'lime', 8, 5)
                with b.at(0, -.13, .105, rx=-6):
                    b.prism([(-.13, .0), (.13, .0), (.10, -.085), (.04, -.115), (-.04, -.115), (-.10, -.085)][::-1], 0, .014, 'dgreen', bev=.004, smooth=40)
                with b.at(0, -.186, .165, rx=28):
                    b.box(-.045, -.008, -.035, .045, .004, .035, 'white', .008)
            for s in (-1, 1):
                b.ball(s * .175, -.12, .33, .062, fur, 10, 6, sy=1.2); b.ball(s * .1, -.13, .035, .075, 'peach', 10, 5, sy=1.35, sz=.62)
            b.rbox(-.095, -.31, .245, .095, -.15, .415, .03, 'term', bev=.022, seg=3); b.box(-.05, -.316, .29, .05, -.309, .39, 'mintl', .01, skip='n')
            # 围裙带
            b.ball(0, .2, .2, .05, fur, 8, 5)


def coffee_corner(b):
    with b.at(W1, 1.55, 0, rz=-90), b.tag('咖啡角'):
        b.box(-.68, -.6, 0, .68, -.02, .08, 'dgrey', skip='nb'); b.box(-.7, -.62, .08, .7, 0, .86, 'walnut', .008, skip='nb'); b.box(-.72, -.64, .86, .72, 0, .9, 'offwhite', .01, skip='n')
        for i in range(3):
            b.box(-.68 + i * .455, -.632, .12, -.24 + i * .455, -.62, .83, 'walnutl', .006, skip='n'); b.box(-.5 + i * .455, -.645, .74, -.4 + i * .455, -.632, .755, 'brass', .003, skip='n')
        for x in (-.42, .08):
            with b.at(x, -.3, .9):
                b.rbox(-.2, -.2, .0, .2, .25, .05, .03, 'ink', bev=.008, seg=2); b.rbox(-.194, .006, .05, .194, .244, .62, .03, 'ink', bev=0, seg=2); b.rbox(-.2, -.2, .4, .2, .25, .64, .03, 'white', bev=.012, seg=2)
                b.sheet(-.13, .43, .13, .43 + .19, -.2025, '@coffee_ui'); b.box(-.05, -.12, .34, .05, -.02, .4, 'steel', .008, skip='t'); b.box(-.012, -.09, .31, .012, -.06, .34, 'chrome', skip='t')
                b.box(-.14, -.17, .05, .14, -.01, .06, 'steel'); b.sheet(-.17, .09, .17, .33, -.002, 'dgrey')
                with b.at(0, .05, .64):
                    b.lathe([(.12, 0), (.15, .14), (.155, .16), (0, .165)], None, 14, skins=['choco', 'ink', 'ink'])
                with b.at(0, -.09, .06):
                    b.lathe([(.032, 0), (.043, .1), (.045, .104), (.04, .104), (.036, .085), (0, .085)], None, 12, skins=['white', 'white', 'white', 'white', 'choco'])
        with b.at(.5, -.28, .9):
            for i in range(3):
                for k in range(2):
                    with b.at(-.09 + i * .1, .08 - k * .11, 0):
                        b.lathe([(.034, 0), (.045, .2 + .03 * ((i + k) % 3)), (.047, .205 + .03 * ((i + k) % 3)), (0, .205 + .03 * ((i + k) % 3))], ('white', 'green', 'choco')[i], 10)
            b.box(-.14, -.16, 0, .14, -.09, .05, 'steel', .004); [b.box(-.13 + i * .055, -.155, .05, -.09 + i * .055, -.095, .075, c) for i, c in enumerate(('red', 'white', 'apricot', 'white', 'red'))]
        b.box(-.74, -.09, 1.82, .74, 0, 2.27, 'walnutd', .015, skip='n'); b.sheet(-.72, 1.84, .72, 2.25, -.0925, '@coffee')
        for x in (-.5, 0, .5):
            with b.at(x, -.2, 2.42):
                b.tube([(0, .2, .1), (0, .05, .14), (0, 0, .08)], .008, 'ink', 5, caps=False); b.lathe([(.075, 0), (.05, .05), (.02, .08), (0, .082)], 'ink', 12); b.face([(p[0], p[1], .001) for p in b.ngon(0, 0, .0745, 12)][::-1], '!amber')


def eat_in(b):
    with b.tag('窗边吧台'):
        b.box(1.55, .14, .98, 3.95, .52, 1.02, 'oak', .012); b.box(1.6, .48, .93, 3.9, .5, .98, 'walnutl', skip='t')
        for x in (1.62, 2.75, 3.88):
            b.box(x - .025, .16, 0, x + .025, .2, .98, 'white', skip='tb'); b.box(x - .025, .2, .9, x + .025, .46, .98, 'white', skip='t')
        for x, c in ((2.0, 'green'), (2.75, 'lime'), (3.5, 'green')):
            P.stool(b, x, .85, .7, .17, c, 'chrome', n=12)
        with b.at(2.32, .33, 1.02):
            b.rbox(-.05, -.04, 0, .05, .04, .09, .015, 'ink', bev=.004, seg=2); b.box(-.035, -.02, .09, .035, .02, .13, 'white', .004)
        with b.at(3.1, .33, 1.02, rz=180):
            P.cup_lid(b, '@cup_soy', '@lid_cup_soy', .037, .049, .108, 10)
        with b.at(3.3, .3, 1.02, rz=160):
            P.onigiri(b, '@on_sal')
        for x in (1.85, 2.75, 3.65):
            b.box(x - .06, .14, 1.02, x + .06, .16, 1.09, 'white', .004); b.box(x - .035, .16, 1.035, x + .035, .163, 1.075, 'ink', skip='s')


def west_wall(b, bx):
    with b.at(W0, 0, 0, rz=90):   # 局部 x = 世界 y，-Y 朝东
        with b.tag('ATM 和一体机'):
            with b.at(1.25, -.02, 0):
                b.rbox(-.32, -.5, 0, .32, 0, 1.0, .04, 'white', bev=0, seg=3); b.rbox(-.32, -.32, 1.0, .32, 0, 1.55, .04, 'white', bev=.015, seg=3); b.box(-.33, -.505, .3, .33, -.49, .42, 'dblue', .004, skip='n')
                b.face(((-.32, -.46, 1.0), (.32, -.46, 1.0), (.32, -.3, 1.08), (-.32, -.3, 1.08)), 'lgrey', t=(.9,) * 4)
                b.box(-.222, -.331, 1.130, .222, -.318, 1.436, 'dgrey', .006, skip='n'); b.sheet(-.2, 1.14, .2, 1.42, -.3325, '@atm')
                b.box(-.22, -.345, 1.10, .22, -.32, 1.125, 'dgrey', .004); b.box(-.3, -.5, 1.0, .3, -.46, 1.03, 'grey', .006)
                for i in range(3):
                    for j in range(3):
                        b.box(-.09 + i * .06, -.44 + j * .035, 1.012 + j * .02, -.045 + i * .06, -.415 + j * .035, 1.035 + j * .02, 'mgrey', skip='b')
                b.box(-.15, -.505, .8, .15, -.5, .84, 'ink', skip='n'); b.box(-.32, -.3, 1.57, .32, -.02, 1.72, 'dblue', .015, skip='n'); b.sheet(-.29, 1.585, .29, 1.705, -.3025, '@atm_top')
                b.box(-.36, -.36, .9, -.34, -.02, 1.6, 'skyl', .005)
            with b.at(2.25, -.04, 0):
                b.rbox(-.34, -.6, .04, .34, 0, .78, .03, 'white', bev=0, seg=2); b.box(-.3, -.58, 0, .3, -.05, .04, 'dgrey', skip='bt')
                for i in range(3):
                    b.box(-.31, -.612, .1 + i * .2, .31, -.6, .28 + i * .2, 'lgrey' if i % 2 else 'white', .006, skip='n'); b.box(-.09, -.62, .24 + i * .2, .09, -.612, .26 + i * .2, 'mgrey', skip='n')
                b.rbox(-.34, -.6, .78, .34, 0, .96, .03, 'skyd', bev=.0, seg=2); b.box(-.26, -.605, .82, .26, -.3, .9, 'ink', skip='n'); b.box(-.24, -.62, .812, .24, -.35, .835, 'white')
                b.rbox(-.35, -.6, .965, .35, .0, 1.05, .03, 'white', bev=.012, seg=2); b.box(-.3, -.4, 1.05, .3, -.1, 1.09, 'lgrey', .012)
                with b.at(.0, -.64, 1.08, rx=-35):
                    b.box(-.17, -.015, -.02, .17, .015, .2, 'ink', .008); b.sheet(-.155, -.005, .155, .185, -.0175, '@copier')
                b.box(-.05, -.62, .98, .05, -.55, 1.08, 'dgrey')
        with b.tag('冰柜'), b.at(3.98, -.03, 0):
            L, d = 1.0, .78
            b.box(-L + .04, -d + .05, 0, L - .04, -.04, .08, 'dgrey', skip='bt'); b.rbox(-L, -d, .08, L, 0, .84, .06, 'white', bev=0, seg=3, top=False)
            b.sheet(-.88, .22, .88, .22 + 1.76 * 150 / 760, -d - .0025, '@icebox'); b.box(-L + .05, -d - .006, .66, L - .05, -d + .01, .7, 'skyd', .003, skip='n')
            for r in ((-L - .004, -d - .004, L + .004, -d + .07), (-L - .004, -.07, L + .004, -.003), (-L - .004, -d + .07, -L + .07, -.07), (L - .07, -d + .07, L + .004, -.07)):
                b.box(*r[:2], .82, *r[2:], .88, 'lgrey', .012, skip='b')
            i, z0 = .07, .5
            b.face(((-L + i, -d + i, z0), (L - i, -d + i, z0), (L - i, -i, z0), (-L + i, -i, z0)), 'skyl', t=(.4,) * 4)
            b.face(((L - i, -d + i, z0), (-L + i, -d + i, z0), (-L + i, -d + i, .82), (L - i, -d + i, .82)), 'white', t=(.3, .3, .9, .9)); b.face(((-L + i, -i, z0), (L - i, -i, z0), (L - i, -i, .82), (-L + i, -i, .82)), 'white', t=(.3, .3, .9, .9))
            b.face(((-L + i, -d + i, z0), (-L + i, -i, z0), (-L + i, -i, .82), (-L + i, -d + i, .82)), 'white', t=(.3, .3, .9, .9)); b.face(((L - i, -i, z0), (L - i, -d + i, z0), (L - i, -d + i, .82), (L - i, -i, .82)), 'white', t=(.3, .3, .9, .9))
            for q in range(3):
                b.box(-L + i + (q + 1) * .465 - .006, -d + i, z0, -L + i + (q + 1) * .465 + .006, -i, .72, 'white', skip='bns')
            for q in range(4):
                for k in range(8):
                    x, y = -L + i + q * .465 + .12 + (k % 2) * .22, -d + i + .09 + (k // 2) * .145
                    with b.at(x, y, z0 + .02 + .05 * ((k * 7 + q) % 3) * .6, rz=b.rng.uniform(-14, 14), rx=b.rng.uniform(-6, 10)):
                        b.box(-.095, -.048, 0, .095, .048, .035, ('sky', 'pink', 'choco', 'leafl', 'cream')[(q + k // 4) % 5], skip='b', top='@ice%d' % (1 + (q + k // 4) % 5))
            b.face(((-L + .05, -d + .05, .868), (.03, -d + .05, .868), (.03, -.05, .868), (-L + .05, -.05, .868)), '~glass'); b.face(((-.03, -d + .05, .884), (L - .05, -d + .05, .884), (L - .05, -.05, .884), (-.03, -.05, .884)), '~glass')
            b.box(-.04, -d + .05, .86, .04, -.05, .892, 'chrome', .004); b.box(-.6, -d + .035, .88, -.3, -d + .055, .9, 'chrome', .004)
            b.box(-1.0, -.06, 1.55, 1.0, .032, 2.18, 'white', .012, skip='n')
            b.sheet(-.97, 1.58, -.55, 2.15, -.0625, '@p_ice'); b.sheet(-.52, 1.58, .50, 2.15, -.0625, b.sub('@icebox', .12, 0, .86, 1)); b.sheet(.53, 1.58, .97, 2.15, -.0625, '@p_oni')
        with b.tag('应急货架'), b.at(6.42, -.02, 0):
            L = .98
            b.box(-L + .028, -.44, 0, L - .028, 0, .1, 'navy', .006, skip='nbwe'); b.box(-L + .028, -.03, .1, L - .028, 0, 2.02, 'navy', skip='nbwe')
            for s in (-1, 1):
                b.box(s * L - (.03 if s > 0 else 0), -.45, 0, s * L + (.03 if s < 0 else 0), 0, 2.02, 'navy', .008, skip='nb')
            b.box(-L, -.47, 2.02, L, 0, 2.36, 'navy', .012, skip='n'); b.sheet(-L + .03, 2.045, L - .03, 2.045 + 1.9 * 120 / 760 - .005, -.4725, '@emerg')
            b.box(-L + .06, -.44, 2.0, L - .06, -.4, 2.02, '!amber', skip='t')
            for i, z in enumerate((.14, .55, .95, 1.33, 1.68)):
                dd = .42 - .03 * i
                b.box(-L + .03, -dd, z - .02, L - .03, -.03, z, 'dblue', skip='nwe'); P.price_rail(b, -L + .03, L - .03, -dd, z, per=1.0)
                ks = [('d_tissue', 'd_note', 'd_tissue'), ('d_aid', 'd_backup', 'd_warm'), ('d_cell', 'd_fan', 'd_sim'), ('d_mute', 'd_retry', 'd_warm'), ('box_mint', 'd_backup', 'd_aid')][i]
                P.fill(b, -L + .05, L - .05, -dd + .13, z, [bx[k] for k in ks], reps=(2, 3), rot=2)
        b.box(7.42, -.55, 0, 7.98, 0, H, 'white', .02, skip='nbt'); b.box(7.42, -.556, .9, 7.98, -.55, 1.02, 'green', skip='n'); b.box(7.42, -.555, 1.04, 7.98, -.55, 1.065, 'lime', skip='n')
        b.sheet(7.5, 1.25, 7.9, 1.8, -.553, '@job')
        P.frame(b, .55, 1.5, .62, .42, -.0, '@board', 'oak', .03, .02)


def build(R):
    b = R.b
    c, bo, big, bags, bx, cu = goods_fns(b)
    P.shell(R, W0, W1, D, H, (1.9, 2.3), [(-6.95, -1.35, .42, 2.62), (1.35, 4.55, .42, 2.62)], '#wall', skirt='dgreen', skirt_h=.09, cornice='white', step=.42)
    # ---- 门脸
    with b.tag('门脸'):
        P.window(b, -6.95, -1.35, .42, 2.62, 4, 'white', sill='white'); P.window(b, 1.35, 4.55, .42, 2.62, 2, 'white', sill='white')
        for x0, x1 in ((-6.9, -1.4), (1.4, 4.5)):
            b.box(x0, .014, .92, x1, .018, 1.02, 'green'); b.box(x0, .014, 1.035, x1, .018, 1.06, 'lime')
        b.box(-1.96, .12, 2.3, 1.96, .27, 2.52, 'white', .012); b.box(-1.96, .265, 2.34, 1.96, .272, 2.4, 'green', skip='s')
        b.box(-.1, .27, 2.42, .1, .3, 2.48, 'ink', .008, skip='s')
        with b.at(0, .148, 2.72, rz=180):
            P.exit_sign(b, 0, 0, 0, '@exit')
        for s, nm in ((-1, 'A_door_l'), (1, 'A_door_r')):
            with b.obj(nm, (s * .485, .16, 0)):
                x0, x1 = (s * .97, 0) if s < 0 else (0, s * .97)
                f = lambda *a: b.box(*a, 'chrome', .005)
                f(x0, .14, .02, x1, .18, .1); f(x0, .14, 2.2, x1, .18, 2.3); f(x0, .14, .1, x0 + .05, .18, 2.2); f(x1 - .05, .14, .1, x1, .18, 2.2)
                P.pane(b, x0 + .05, .1, x1 - .05, 2.2, .16); P.glare_on(b, x0 + .06, .1, x1 - .06, 2.2, .16)
                b.box(x0 + .05, .152, .92, x1 - .05, .168, 1.02, 'green', skip='web'); b.box(x0 + .05, .152, 1.035, x1 - .05, .168, 1.06, 'lime', skip='web')
                xh = x1 - .13 if s < 0 else x0 + .13
                b.box(xh - .012, .185, .95, xh + .012, .205, 1.3, 'dgreen', .004); b.box(xh - .012, .115, .95, xh + .012, .135, 1.3, 'dgreen', .004)
            R.col(x0, .13, 0, x1, .19, 2.3, 'C_' + nm)
        b.box(-.95, .3, .001, .95, 1.42, .014, 'dgreen', .005, skip='b', top='@mat')
    # ---- 天花板
    with b.obj('Ceiling'), b.tag('天花板'):
        P.ceiling(b, W0, W1, D, H, '#ceil')
        for y in (1.75, 4.55, 6.95):
            for x in (-5.9, -4.1, -2.3, -.5, 1.3, 3.4):
                P.troffer(b, x, y, H, 1.25, .17)
        P.ac_cassette(b, -3.2, 3.15, H); P.ac_cassette(b, .4, 5.75, H)
        P.ceil_bits(b, H, vents=((-6.2, 5.6), (3.7, 2.7)), speakers=((-5.0, 5.7), (-1.4, 2.2)), sprinklers=((-4.1, 5.75), (-.5, 3.1), (2.4, 5.7), (-6.4, 3.1)), cams=((1.9, 2.9), (-6.6, 7.4)), smoke=((-1.4, 6.0), (3.9, 5.9)))
        # 冷柜上方的彩条封板
    # ---- 冷柜墙
    with b.tag('饮料冷柜'):
        fridge(b, -2.25, 5, .96, bo, big, c)
    with b.tag('便当冷柜'):
        fresh(b, W0 + .02, -2.27, R)
    with b.tag('冷柜灯箱'):
        for x0, x1, k in ((W0 + .02, -2.27, 'h_fresh'), (-2.25, 2.55, 'h_drink')):
            b.box(x0, 7.98, 2.12, x1, 8.93, 2.56, 'white', .015, skip='n'); b.sheet(x0 + .03, 2.14, x1 - .03, 2.14 + (x1 - x0 - .06) * 104 / 1230, 7.9775, '@' + k)
        b.box(W0, 8.35, 2.56, 2.55, D, H, 'white', skip='nbtw');
        for z0, z1, s in ((2.74, 2.92, 'dgreen'), (2.95, 2.99, 'lime'), (3.02, 3.1, 'green')):
            b.box(W0, 8.335, z0, 2.565, 8.35, z1, s, .004, skip='nw')
        b.box(2.55, 8.1, 0, 2.62, D, H, 'white', .01, skip='nbt')
    # ---- 员工门和小闸门
    with b.tag('员工区'):
        b.box(3.2, D - .03, 0, 4.3, D, 2.2, 'lgrey', .01, skip='nb'); b.box(3.27, D - .055, .01, 4.23, D - .03, 2.13, 'dgreen', .012, skip='n'); b.box(3.4, D - .062, 1.2, 4.1, D - .055, 1.95, 'skyl', .01, skip='n')
        b.box(3.4, D - .062, .14, 4.1, D - .055, .5, 'steel', .008, skip='n')
        with b.at(4.1, D - .06, 1.05, rx=90):
            b.cyl(0, 0, 0, .05, .03, 'chrome', n=10)
        b.sheet(3.45, 1.4, 4.05, 1.64, D - .0645, '@staff')
        b.box(2.62, 7.3, .12, 2.67, 8.0, 1.0, 'white', .012); b.box(2.612, 7.36, .72, 2.68, 7.94, .8, 'green', skip='tb'); b.box(2.6, 7.98, 0, 2.69, 8.06, 1.08, 'chrome', .01, skip='b'); b.box(2.6, 7.22, 0, 2.69, 7.3, 1.08, 'chrome', .01, skip='b')
        with b.at(2.61, 7.65, 0, rz=-90):
            b.sheet(-.2, .5, .2, .66, 0, '@staff')
        b.box(3.15, 2.2, 0, W1, 2.3, 1.22, 'white', .012, skip='eb'); b.box(3.15, 2.18, 1.22, W1, 2.32, 1.26, 'oak', .008, skip='e'); b.box(3.2, 2.192, .92, W1, 2.2, 1.0, 'green', skip='ne')
        P.plant(b, 4.45, 2.25, 1.26, .42, 'white', .13, .075, 9)
    counter(b, R, bx)
    back_wall(b, R)
    # ---- 中岛货架
    lv = (.115, .47, .80, 1.12)
    bg, bxk, cuk = list(bags), [s['k'] for s in BOXES], list(cu)
    for gy, sign_s, sign_n, south, north in ((3.3, 'c_snack', 'c_noodle', 'bags', 'cups'), (5.8, 'c_snack', 'c_daily', 'boxes', 'mix')):
        with b.at(-3.2, gy, 0), b.tag('中岛货架'):
            P.gondola(b, 3.4, lv, .44, 1.4, side='mintl')
            for sd, what in ((0, south), (180, north)):
                with b.at(rz=sd):
                    for i, z in enumerate(lv):
                        d = .44 - (0 if i == 0 else .05 + .02 * i)
                        if what == 'bags':
                            it = [bags[k] for k in (bg[i * 3:] + bg)[:5]]; y = -d + .075
                        elif what == 'cups':
                            it = [cu[k] for k in (cuk[i:] + cuk)[:4]]; y = -d + .075
                        elif what == 'boxes':
                            it = [bx[k] for k in (bxk[i * 2:] + bxk)[:5]]; y = -d + .125
                        else:
                            it = [bx[k] for k in (bxk[i + 3:] + bxk)[:2]] + [bags[k] for k in (bg[i * 2 + 4:] + bg)[:2]] + [cu[cuk[i]]]; y = -d + .11
                        P.fill(b, -1.66, 1.66, y, z, it, gap=.008, jit=.006, reps=(3, 4) if what != 'cups' else (3, 5), rot=2.5)
                        if what == 'cups':
                            P.fill(b, -1.66, 1.66, y + .11, z, it, gap=.008, jit=.006, reps=(3, 5), rot=2.5)
        # 端架，朝东对着主通道
        with b.at(-1.465, gy, 0, rz=90), b.tag('端架'):
            b.box(-.42, -.4, 0, .42, 0, .09, 'dgreen', .006, skip='nb'); b.box(-.42, -.03, .09, .42, 0, 1.5, 'white', skip='b')
            for s in (-1, 1):
                b.box(s * .43 - .012, -.38, .09, s * .43 + .012, 0, 1.5, 'white', .006, skip='b')
                with b.at(s * .4445, -.19, 0, rz=90 * s):
                    b.sheet(-.18, .24, .18, 1.44, 0, '@side')
            ks = (['cup_over', 'cup_tom'], ['bag_hot', 'bag_latiao'], ['bag_nut'], ['box_mint', 'box_gummy']) if gy < 4 else (['box_stick', 'box_cookie'], ['bag_puff', 'bag_pop'], ['box_berry', 'box_cat'], ['d_warm', 'd_cell'])
            for i, z in enumerate((.12, .46, .82, 1.16)):
                b.box(-.42, -.38 + i * .025, z - .02, .42, -.03, z, 'white', skip='nbwe'); P.price_rail(b, -.42, .42, -.38 + i * .025, z, per=.84)
                it = [(cu.get(k) or bags.get(k) or bx.get(k)) for k in ks[i]]
                P.fill(b, -.405, .405, -.38 + i * .025 + .1, z, it, reps=(2, 4), rot=3, gap=.01)
            b.box(-.44, -.36, 1.5, .44, 0, 1.76, 'red' if gy < 4 else 'green', .015)
            b.sheet(-.42, 1.52, .42, 1.74, -.3625, '@cap_a' if gy < 4 else '@cap_b')
    magazine_rack(b, -6.85, -2.75)
    west_wall(b, bx)
    coffee_corner(b)
    eat_in(b)
    mascot(b, 2.12, 2.27, -54)
    # ---- 门口杂项
    with b.tag('门口杂项'):
        b.box(-2.5, .3, 0, -1.98, .72, .12, 'steel', .01, skip='b'); P.basket(b, -2.24, .51, .12, 7, skin='green')
        with b.at(1.3, .55, 0):   # 伞架
            b.rbox(-.16, -.12, 0, .16, .12, .05, .02, 'dgrey', bev=.008, seg=2)
            for sx in (-1, 1):
                for sy in (-1, 1):
                    b.cyl(sx * .14, sy * .1, .05, .58, .008, 'chrome', False, 5)
            [b.box(*r, .56, *q, .575, 'chrome') for r, q in (((-.15, -.11), (.15, -.095)), ((-.15, .095), (.15, .11)), ((-.15, -.095), (-.135, .095)), ((.135, -.095), (.15, .095)))]
            for i, col in enumerate(('skyl', 'pink', 'white', 'mint')):
                x, y = -.09 + i * .06, (-.04, .04)[i % 2]
                with b.at(x, y, .06, rx=(-3, 4)[i % 2], ry=(3, -4, 2, -2)[i]):
                    b.lathe([(.004, 0), (.012, .05), (.03, .5), (.02, .56), (.008, .6), (.006, .74)], col, 7, hard=80); b.tube([(0, 0, .74), (0, 0, .8), (.02, 0, .83), (.045, 0, .81), (.045, 0, .78)], .009, ('dblue', 'rose', 'ink', 'dgreen')[i], 5)
        with b.at(4.47, .5, 0):   # 分类垃圾桶
            b.rbox(-.3, -.26, 0, .3, .26, .92, .04, 'white', bev=.015, seg=3)
            with b.at(rz=180):
                for i, cc in enumerate(('dorange', 'blue')):
                    b.box(-.26 + i * .27, -.268, .14, -.02 + i * .27, -.26, .86, cc, .008, skip='n'); b.box(-.22 + i * .27, -.272, .66, -.06 + i * .27, -.268, .74, 'ink', skip='n')
                [b.sheet(-.180 + i * .27, .752, -.100 + i * .27, .845, -.2735, b.sub('@bins', i / 3, 0, (i + 1) / 3, 1)) for i in range(2)]
        for y in (3.75, 5.6):
            b.face([(1.78 + .2 * math.cos(math.tau * i / 20), y + .2 * math.sin(math.tau * i / 20), .003) for i in range(20)], '@feet', uv=[(.5 + .5 * math.sin(math.tau * i / 20) * -1, .5 + .5 * math.cos(math.tau * i / 20)) for i in range(20)], n=[(0, 0, 1)] * 20)
        # 窗上海报（朝里朝外都有）
        for x, k in ((-6.35, 'p_new'), (-3.5, 'half'), (4.1, 'p_oni')):
            for rz, y in ((0, -.012), (180, .012)):
                with b.at(x, 0, 0, rz=rz):
                    b.sheet(-.33, 1.42, .33, 1.42 + (.66 * 470 / 330 if k != 'half' else .66 * 660 / 480), -.014, '@' + k)
    # ---- 吊牌
    with b.tag('吊牌'):
        P.hang_sign(b, .35, 4.35, 2.62, 1.86, .58, '@half_w', H=H, frame='red')
        P.hang_sign(b, -3.2, 3.3, 2.28, 1.0, .31, '@c_snack', '@c_noodle', H=H); P.hang_sign(b, -3.2, 5.8, 2.28, 1.0, .31, '@c_snack', '@c_daily', H=H)
        P.hang_sign(b, -4.9, 1.35, 2.3, 1.0, .31, '@c_mag', '@c_mag', H=H)


def layout(R):
    R.spawn('main', 0, 1.75, 0)
    R.door('exit', '站前商店街', 0, 0, 180, 1.9)
    R.mover('A_door_l', 'slide', (-1, 0, 0), .93, .7, 'near'); R.mover('A_door_r', 'slide', (1, 0, 0), .93, .7, 'near')
    R.spot('counter', 'shop', '收银台', 1.80, 3.75, 90); R.spot('counter_2', 'shop', '二号收银台', 1.80, 5.6, 90)
    R.spot('fridge', 'look', '饮料冷柜', .2, 7.45, 0); R.spot('fresh', 'look', '饭团和便当', -4.6, 7.3, 0)
    R.spot('oden', 'look', '关东煮', 1.80, 4.72, 90); R.spot('magazines', 'look', '杂志架', -4.6, 1.3, 180)
    R.spot('emergency', 'item', '维护时刻应急专区', -6.05, 6.42, 270); R.spot('atm', 'look', 'ATM', -6.0, 1.25, 270); R.spot('copier', 'look', '多功能一体机', -5.9, 2.3, 270)
    R.spot('icebox', 'look', '冰淇淋柜', -5.75, 4.0, 270); R.spot('coffee', 'look', '自助咖啡机', 3.62, 1.44, 90); R.spot('mascot', 'photo', '店长囤囤', 1.18, 1.66, 57)
    for i, x in enumerate((2.0, 2.75, 3.5)):
        R.spot(f'stool_{i + 1}', 'sit', '窗边高脚凳', x, .85, 180, .7)
    R.stand(3.75, 3.85, 270, 'work', 'staff'); R.stand(3.75, 5.65, 270, 'stand', 'staff')
    R.stand(1.72, 5.6, 90, 'queue', 'adult'); R.stand(.9, 5.6, 90, 'queue', 'student'); R.stand(.9, 7.35, 0, 'stand', 'student'); R.stand(-3.6, 1.35, 180, 'stand', 'any'); R.stand(-5.2, 1.4, 180, 'phone', 'student')
    R.stand(-3.3, 7.2, 0, 'stand', 'adult'); R.stand(-2.6, 4.6, 0, 'stand', 'elder'); R.stand(-5.85, 4.6, 270, 'stand', 'child'); R.stand(-3.6, 6.85, 180, 'phone', 'student'); R.stand(3.2, 1.8, 125, 'work', 'adult')
    N = [(0, 0), (0, 1.3), (.5, 3.2), (1.7, 3.75), (1.7, 5.6), (.5, 5.2), (.5, 7.1), (-3.2, 7.05), (-5.75, 7.05), (-5.75, 4.55), (-3.2, 4.55), (-.3, 4.55), (-5.65, 1.75), (-3.2, 1.75), (3.35, 1.52), (-5.75, 3.0), (1.62, 1.42)]
    R.walk(N, [(0, 1, 1.9), (1, 2, 2.4), (2, 3, 1.6), (2, 5, 2.4), (5, 4, 1.6), (5, 6, 2.4), (6, 7, 1.7), (7, 8, 1.7), (8, 9, 1.3), (9, 10, 1.5), (10, 11, 1.5), (11, 5, 2), (9, 15, 1.3), (15, 12, 1.3), (12, 13, 1.4), (13, 1, 1.4), (1, 16, 1.4), (16, 14, 1.2), (11, 2, 2)])
    for y in (1.75, 4.55, 6.95):
        for x in (-5.0, -1.4, 2.4):
            R.lamp(x, y, 3.1, '#F1F8FF', 4.6)
    R.lamp(.15, 8.0, 1.4, '#D8F2FF', 2.6); R.lamp(-4.7, 8.0, 1.5, '#DFF6EA', 2.6); R.lamp(4.0, 1.55, 2.3, '#FFC98A', 1.9)
    R.sound(-1.2, 4.5, 2.4, 9)
    for n, *a in (('饮料', -2.25, 7, 2.55, 8.1), ('饭团便当', W0, 6.9, -2.25, 8), ('零食泡面', -5, 2.4, -1, 6.7), ('杂志', -6.9, .6, -2.4, 2), ('收银台', 1, 2.4, 2.5, 7.2), ('窗边吧台', 1.4, .3, 4.1, 2.1)):
        R.area(n, *a)
    # 碰撞
    C = R.col
    C(W0, 7.95, 0, 2.62, D, 2.6); C(2.45, 2.3, 0, 3.2, 7.22, 1.3); C(4.28, 2.3, 0, W1, 7.22, 2.2); C(2.58, 7.22, 0, 2.7, 8.1, 1.3); C(3.15, 2.18, 0, W1, 2.32, 1.4)
    for gy in (3.3, 5.8):
        C(-4.92, gy - .45, 0, -1.07, gy + .45, 1.5)
    C(-6.88, .12, 0, -2.72, .62, 1.3); C(-2.72, .12, 0, -1.96, .74, 1.0)
    C(W0, .12, 0, -6.6, 2.62, 1.75); C(W0, 2.62, 0, -6.38, 5.0, 1.2); C(W0, 5.0, 0, -6.7, 7.95, 2.3)
    C(4.14, .12, 0, W1, 2.2, 1.6); C(1.5, .12, 0, 4.14, .54, 1.2)
    R.colcyl(2.12, 2.27, .3, 0, 1.2); C(1.12, .4, 0, 1.48, .7, 1.0)
    for x in (2.0, 2.75, 3.5):
        R.colcyl(x, .85, .15, 0, .7, 8)
    # 预览机位
    V = R.view
    V('进门', (.25, .55, 1.6), (-.9, 7, 1.3), 74); V('收银台', (-.35, 2.3, 1.6), (3.6, 5.1, 1.3), 70); V('冷柜墙', (.9, 4.75, 1.6), (-.35, 9, 1.25), 72); V('货架通道', (-5.9, 4.3, 1.6), (-.2, 4.95, 1.05), 72)
    V('便当冷柜', (-2.7, 6.65, 1.6), (-5.4, 8.6, 1.05), 72); V('回看门口', (.35, 6.3, 1.6), (-1.1, 0, 1.25), 76); V('咖啡角', (.55, 1.72, 1.6), (4.6, 1.1, 1.15), 72); V('跟随镜头', (.5, .75, 2.35), (-.3, 6, 1.0), 66)
    V('应急货架', (-4.3, 4.6, 1.6), (-7.2, 6.2, 1.2), 70); V('杂志架', (-2.6, 2.45, 1.6), (-5.6, .3, .9), 70)
    V('俯视', ((W0 + W1) / 2, 3.6, 20), (0, 0, 0), 16.2, 'top', ('Ceiling',))


def make():
    R = Room('conbini', '缓存便利店 CACHE MART', 101)
    art(R)
    return R
