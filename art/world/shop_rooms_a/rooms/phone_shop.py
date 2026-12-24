"""满格通讯：天蓝加白，天花板和地面的弧线像一圈圈信号。x -5..5，y 0..8，净高 3.4。"""
import math

from kit import parts as P
from kit.paint import Cv, dk, icon, lt, lum, mix, pack, save_png, tile_squares
from kit.room import TEX, Room

X0, X1, D, H = -5.0, 5.0, 8.0, 3.4
SK, BL, DB, IK, TG = '#9CC8EE', '#4A8FDB', '#2E62AE', '#2B3154', '#3FBF7F'

# ================================================================ 商品资料
ACC = [
    dict(k='a_charge', n='闪充头', en='65W', sub='充电五分钟', bg='#FFFFFF', ac='#4A8FDB', fg='#2E62AE', ic='bolt', icc='#FFC93C', t='plain', nc='#2E62AE'),
    dict(k='a_cable', n='不打结数据线', en='CABLE', sub='真的不打结', bg='#BFE0F8', ac='#FFFFFF', ic='spark', icc='#4A8FDB', t='circle', nc='#2E62AE'),
    dict(k='a_bank', n='备用电量', en='10,000', sub='充电宝 两次满血', bg='#2E62AE', ac='#9CC8EE', ic='battery', t='split'),
    dict(k='a_film', n='不起泡贴膜', en='FILM', sub='起泡算我们输', bg='#E9F4FC', ac='#3FBF7F', fg='#2E62AE', ic='bubble', icc='#4A8FDB', t='plain', nc='#2E62AE'),
    dict(k='a_ear', n='降噪耳机', en='QUIET', sub='听不见催稿', bg='#2B3154', ac='#C9B8F0', ic='moon', t='circle', nc='#2B3154'),
    dict(k='a_card', n='存储卡', en='1TB', sub='能装下一整个夏天', bg='#FF9C42', ac='#FFF1D6', ic='star', t='split', f='smile'),
    dict(k='a_tri', n='三脚架', en='TRIPOD', sub='站得比你稳', bg='#FFFFFF', ac='#2B3154', fg='#FFFFFF', ic='lens', t='band'),
    dict(k='a_fan', n='散热背夹', en='COOL', sub='解除过热', bg='#6CB9EC', ac='#EAF8FF', ic='snow', icc='#4A8FDB', t='circle', nc='#2E62AE'),
    dict(k='a_sim', n='校园卡', en='CAMPUS', sub='信号满格', bg='#3FBF7F', ac='#FFFFFF', ic='bars', icc='#3FBF7F', t='circle', nc='#137A4E'),
    dict(k='a_lamp', n='补光灯', en='GLOW', sub='解除黑眼圈', bg='#F9C9D8', ac='#FFFFFF', ic='flame', t='circle', nc='#C4476B'),
]
LENS = [('原装镜头', 'STD', '随机附赠', '#4A8FDB', '普通攻击，谁都会用'), ('广角镜头', 'WIDE', '30,000', '#3FBF7F', '一次拍下所有敌人'), ('微距镜头', 'MACRO', '80,000', '#FF9C42', '专拍要害'), ('长焦镜头', 'TELE', '180,000', '#E54B50', '隔两条街也能对上焦'), ('夜视镜头', 'NIGHT', '350,000', '#7CF2B0', '凌晨三点 专用')]
CASES = [('#BFECD2', 'star'), ('#FFFFFF', 'stripe'), ('#FFE0C8', 'cat'), ('#FBE3EB', 'sakura'), ('#2D3B6B', 'moon'), ('#5CA5E0', 'whale'), ('#F4F1EC', 'check'), ('#FFFFFF', 'pix'), ('#4A8FDB', 'bars'), ('#F2E4C6', 'onigiri'), ('#9D82D6', 'grad'), ('#FFFFFF', 'strawberry'), ('#FFD451', 'dot'), ('#7FC1F0', 'wave'), ('#26273D', 'bolt'), ('#D3E9FA', 'cloud'),
         ('#8A5638', 'leather'), ('#FFFFFF', '请勿打扰'), ('#E8543F', 'flame'), ('#FFF3B0', 'lemon'), ('#FDFBF0', 'grid'), ('#BFE6D0', 'hamster'), ('#6C4C91', 'crown'), ('#F3EEF6', 'marble'), ('#FFFFFF', 'rain'), ('#2F8F8C', 'fish'), ('#31437F', 'rocket'), ('#E8DFF9', 'gem'), ('#FFB08A', 'noodle'), ('#CBD5E6', 'pcb'), ('#31334F', '404'), ('#CFE9B8', 'tomato')]


def _case(v, i):
    c, k = CASES[i]
    w, h = v.w, v.h
    v.fill(c)
    if k == 'stripe':
        for q in range(0, 12, 2): v.rect(0, h * q / 12, w, h * (q + 1) / 12, '#F6A9BE' if q % 4 else '#9CC8EE')
    elif k == 'check':
        for a in range(4):
            for b in range(8):
                if (a + b) % 2: v.rect(w * a / 4, h * b / 8, w * (a + 1) / 4, h * (b + 1) / 8, '#4A8FDB')
    elif k == 'pix':
        for y, r in enumerate(('.##.##.', '#######', '#######', '.#####.', '..###..', '...#...')):
            for x, ch in enumerate(r):
                if ch == '#': v.rect(w * .12 + x * w * .11, h * .42 + y * w * .11, w * .12 + (x + 1) * w * .11, h * .42 + (y + 1) * w * .11, '#F0668A')
    elif k == 'grad':
        v.grad(0, 0, w, h, [(0, '#6CB9EC'), (.5, '#B79BE6'), (1, '#F6A9BE')])
    elif k == 'dot':
        for a in range(5):
            for b in range(9): v.circ(w * (a + (b % 2) * .5) / 4.2, h * (b + .5) / 9, w * .07, '#FFFFFF')
    elif k == 'wave':
        for b in range(7):
            y = h * (.34 + b * .1); v.poly([(0, h)] + [(w * q / 16, y + h * .02 * math.sin(q * .8 + b)) for q in range(17)] + [(w, h)], mix('#D3E9FA', '#2E62AE', b / 7))
    elif k == 'leather':
        v.rect(w * .06, h * .03, w * .94, h * .97, None, 10, line='#E1C08A', lw=2); v.text(w / 2, h * .6, 'mj', 'serifb', w * .4, '#E1C08A')
    elif k == 'grid':
        for q in range(1, 8): v.line([(w * q / 8, 0), (w * q / 8, h)], '#CFE0F2', 1)
        for q in range(1, 16): v.line([(0, h * q / 16), (w, h * q / 16)], '#CFE0F2', 1)
        v.text(w / 2, h * .55, '你好', 'kai', w * .36, '#2E62AE'); v.text(w / 2, h * .70, '世界', 'kai', w * .36, '#2E62AE')
    elif k == 'marble':
        for q in range(5): v.line([(w * x / 8, h * (.1 + q * .2) + h * .05 * math.sin(x * .9 + q * 2)) for x in range(9)], '#C9B8DD', 2.2)
    elif k == 'rain':
        for q, cc in enumerate(('#F2788A', '#FFB45C', '#FFE27A', '#7FD39A', '#7FBDF2', '#B08FE0')): v.circ(w / 2, h * .86, w * (.86 - q * .12), cc)
        v.circ(w / 2, h * .86, w * .14, '#FFFFFF')
    elif k == 'pcb':
        for q in range(7): v.line([(w * (.1 + q * .13), h), (w * (.1 + q * .13), h * (.52 + .05 * (q % 3))), (w * (.24 + q * .08), h * .40)], '#6C88B8', 2); v.circ(w * (.24 + q * .08), h * .40, 3.5, '#6C88B8')
        v.rect(w * .3, h * .56, w * .7, h * .76, '#8FA5CC', 4)
    elif k == '请勿打扰': v.vtext(w * .5, h * .33, k, 'black', w * .30, '#E54B50', h * .94)
    elif k == '404': v.text(w / 2, h * .56, k, 'black', w * .42, '#7CF2B0'); v.text(w / 2, h * .70, '没找到我', 'sans', w * .17, '#FFFFFF')
    elif k == 'sakura':
        for x, y, r in ((.3, .45, .20), (.72, .60, .24), (.32, .80, .22), (.8, .88, .13), (.62, .36, .12)): icon(v, k, w * x, h * y, w * r, '#F08FAE', c)
    else:
        icon(v, k, w / 2, h * .62, w * .32, None if k not in ('bars', 'cloud', 'gem', 'star') else {'bars': '#FFFFFF', 'cloud': '#FFFFFF', 'gem': '#A06BE0', 'star': '#FFFFFF'}[k], c)
    # 摄像头开孔
    v.rect(w * .09, h * .045, w * .56, h * .27, '#3A4060', w * .1)
    for x, y in ((.23, .105), (.23, .205), (.43, .155)): v.circ(w * x, h * y, w * .085, '#1E2340'); v.circ(w * x, h * y, w * .05, '#4C6FC0'); v.circ(w * x - 2, h * y - 2, w * .018, '#E8F6FF')


def _scr(v, i):
    w, h = v.w, v.h
    if i == 0:
        v.grad(0, 0, w, h, [(0, '#5CA5E0'), (.6, '#BFE3FB'), (1, '#FFE3EC')]); v.text(w / 2, h * .22, '09:41', 'black', w * .30, '#FFFFFF'); v.text(w / 2, h * .32, '三月二十日 周五', 'sans', w * .095, '#FFFFFF'); icon(v, 'sakura', w / 2, h * .62, w * .24, '#FFFFFF', None)
    elif i == 1:
        v.fill('#EAF3FB'); v.rect(0, 0, w, h * .14, BL); v.text(w / 2, h * .08, '小灯', 'black', w * .13, '#FFFFFF')
        for k, (s, t) in enumerate(((0, '在吗'), (1, '在'), (0, '今晚一起回家？'), (1, '好'), (0, '（已读）'))):
            tw = min(w * .76, v.tw(t, 'sans', w * .095) + 12); y = h * (.20 + k * .135); v.rect(5 if not s else w - 5 - tw, y, 5 + tw if not s else w - 5, y + h * .10, '#FFFFFF' if not s else '#9BE3BC', 6); v.text((5 if not s else w - 5 - tw) + tw / 2, y + h * .05, t, 'sans', w * .095, IK)
    elif i == 2:
        v.fill('#20264A'); v.rect(4, h * .12, w - 4, h * .80, '#8CC7F0'); v.poly([(4, h * .8), (w * .4, h * .45), (w * .7, h * .66), (w - 4, h * .52), (w - 4, h * .8)], '#6FAE7C'); v.circ(w * .72, h * .28, w * .11, '#FFF3C4')
        for x0, y0, sx, sy in ((.3, .36, 1, 1), (.7, .36, -1, 1), (.3, .56, 1, -1), (.7, .56, -1, -1)): v.line([(w * x0 + sx * 12, h * y0), (w * x0, h * y0), (w * x0, h * y0 + sy * 12)], '#FFD451', 2.6)
        v.circ(w / 2, h * .90, w * .12, '#FFFFFF'); v.circ(w / 2, h * .90, w * .095, '#E54B50'); v.text(w / 2, h * .06, '广角 0.5×', 'sans', w * .11, '#FFD451')
    elif i == 3:
        v.grad(0, 0, w, h, [(0, '#6C4C91'), (1, '#2B3154')]); v.rect(w * .15, h * .14, w * .85, h * .46, '#F9C9D8', 6); icon(v, 'cloud', w / 2, h * .30, w * .22); v.text(w / 2, h * .54, '下雨那天', 'black', w * .13, '#FFFFFF'); v.text(w / 2, h * .62, '轻音部', 'sans', w * .09, '#D9C9F0'); v.rect(w * .12, h * .72, w * .88, h * .73, '#8E7FB8'); v.rect(w * .12, h * .72, w * .5, h * .73, '#FFFFFF'); v.poly([(w * .43, h * .80), (w * .60, h * .855), (w * .43, h * .91)], '#FFFFFF')
    elif i == 4:
        v.fill('#E9F2E4'); v.rect(w * .42, 0, w * .56, h, '#FFFFFF'); v.rect(0, h * .4, w, h * .48, '#FFFFFF'); v.rect(0, h * .60, w * .42, h, '#BFD9EE'); v.rect(w * .62, h * .06, w * .94, h * .34, '#F6C6D6', 4); v.rect(w * .06, h * .1, w * .34, h * .34, '#FFE3B8', 4); v.line([(w * .49, h * .95), (w * .49, h * .44), (w * .8, h * .44), (w * .8, h * .3)], BL, 4); v.circ(w * .8, h * .27, w * .07, '#E54B50'); v.rect(4, h * .80, w - 4, h * .97, '#FFFFFF', 6); v.text(w / 2, h * .885, '步行 6 分钟', 'black', w * .11, IK)
    elif i == 5:
        v.fill('#26273D'); v.text(w / 2, h * .2, '信号', 'black', w * .2, '#FFFFFF'); icon(v, 'bars', w * .52, h * .46, w * .30, '#7CF2B0'); v.text(w / 2, h * .70, '满格', 'black', w * .28, '#7CF2B0'); v.text(w / 2, h * .85, '512 Mbps', 'sans', w * .11, '#9CC8EE')
    elif i == 6:
        v.fill('#FFFFFF')
        cs = ('#F9C9D8', '#9CC8EE', '#FFE27A', '#BFECD2', '#C9B8F0', '#FFCD97', '#7FBDF2', '#F6A9BE', '#CFE0B0', '#FFD9C2', '#A9D8E8', '#E8DFF9')
        for a in range(3):
            for b in range(5): v.rect(3 + a * (w - 4) / 3, h * .12 + b * h * .172, (a + 1) * (w - 4) / 3, h * .12 + (b + 1) * h * .172 - 3, cs[(a * 5 + b * 3) % 12]); icon(v, ('cat', 'cloud', 'sakura', 'moon', 'leaf')[(a + b) % 5], 3 + (a + .5) * (w - 4) / 3, h * .20 + b * h * .172, w * .10, None, None)
        v.text(w / 2, h * .06, '相册', 'black', w * .13, IK)
    else:
        v.grad(0, 0, w, h, [(0, '#FFB5C5'), (1, '#FFE3C2')]); v.rect(w * .08, h * .30, w * .92, h * .56, '#FFFFFF', 8); v.text(w / 2, h * .37, '草稿箱', 'black', w * .12, '#C4476B'); v.text(w / 2, h * .48, '1 条未发送', 'sans', w * .11, IK); v.text(w / 2, h * .17, '21:07', 'black', w * .27, '#FFFFFF')
    v.rect(w * .34, h * .018, w * .66, h * .042, '#161A30', 5)


def _lens(v, c1, c2, c3, t):
    """镜头正面：刻字外圈、镀膜、窗户形的高光。"""
    w = v.w
    c = w / 2
    P2 = lambda r, a: (c + c * r * math.cos(math.radians(a)), c - c * r * math.sin(math.radians(a)))
    v.fill('#171B34'); v.circ(c, c, c, '#20264A'); v.circ(c, c, c * .985, None, line='#59638F', lw=c * .02)
    sp = min(230, len(t) * 11.5)
    for i, ch in enumerate(t):
        a = 90 + sp / 2 - sp * i / (len(t) - 1)
        if ch != ' ': v.text(*P2(.875, a), ch, 'black', c * .125, '#EEF3FD', rot=a - 90)
    v.circ(*P2(.875, 270), c * .032, c3)
    v.circ(c, c, c * .78, '#0D1124'); v.circ(c, c, c * .755, '#39416D'); v.circ(c, c, c * .73, '#0F142B')
    st = ((.70, mix('#0F142B', c1, .35)), (.58, c1), (.44, c2), (.33, mix(c1, '#10142C', .45)), (.22, '#10142C'), (.0, '#080B1C'))
    for i in range(36):
        r = .70 * (1 - i / 36)
        for (ra, ca), (rb, cb) in zip(st, st[1:]):
            if rb <= r <= ra: v.circ(c, c, c * r, mix(ca, cb, (ra - r) / (ra - rb))); break
    q = lambda r0, r1, a0, a1: [P2(r1, a0 + (a1 - a0) * i / 10) for i in range(11)] + [P2(r0, a1 - (a1 - a0) * i / 10) for i in range(11)]
    v.poly(q(.50, .655, -78, -14), c3, .75); v.poly(q(.30, .38, -70, -20), lt(c2, .45), .55)
    v.poly(q(.40, .635, 112, 139), '#FFFFFF', .95); v.poly(q(.40, .635, 143, 166), '#FFFFFF', .95)
    v.circ(*P2(.20, 135), c * .045, '#FFFFFF', .9); v.circ(*P2(.26, -45), c * .03, lt(c3, .6), .9)


def _scale(v, i):
    """镜筒上的刻度圈。"""
    w, h = v.w, v.h
    bg, fg, ac = (('#262B4C', '#F4F7FE', '#8CC7F0'), ('#262B4C', '#F4F7FE', '#7BE0A8'), ('#262B4C', '#F4F7FE', '#FFB765'), ('#FBFAFD', '#2B3154', '#E54B50'), ('#20263F', '#D9FFEC', '#7CF2B0'))[i]
    v.fill(bg)
    for x in range(0, w, 10): v.rect(x, h * .84, x + (2.4 if x % 40 else 3.6), h, ac if x % 40 == 0 else mix(bg, fg, .55))
    T = (('0.45', '0.6', '1', '1.5', '3', '∞'), ('0.2', '0.3', '0.5', '1', '2', '∞'), ('1:1', '1:2', '1:3', '1:5', '1:10', '∞'), ('2.5', '4', '6', '10', '30', '∞'), ('0.4', '0.7', '1', '2', '5', '∞'))[i]
    N = ('50mm', '16mm', '100mm', '400mm', '35mm')[i]
    for k in range(2):
        for q, t in enumerate(T): v.text(w * (.04 + k * .5 + q * .062), h * .42, t, 'black', h * .56, fg if q < 5 else ac)
        v.text(w * (.445 + k * .5), h * .42, N, 'black', h * .62, ac)


def _logo(v):
    w, h = v.w, v.h
    v.fill('#F4FAFF'); icon(v, 'bars', w * .52, h * .40, h * .30, BL); v.text(w / 2, h * .82, '满格', 'black', h * .24, DB)


def _label(v, i):
    n, en, p, c, d = LENS[i]
    w, h = v.w, v.h
    v.fill('#FFFFFF'); v.rect(0, 0, h * .16, h, c if i != 4 else '#2FA86E'); v.text(h * .30, h * .28, n, 'black', h * .32, IK, 'lm'); v.text(w - 8, h * .28, en, 'black', h * .20, '#9AA8C8', 'rm')
    v.text(h * .30, h * .60, d, 'sans', h * .17, '#5F6F98', 'lm', maxw=w * .8); v.text(h * .30, h * .85, p + (' token' if i else ''), 'black', h * .21, '#D8323C', 'lm')


def _peg(v):
    w, h = v.w, v.h
    v.fill('#EAF4FC')
    for x in range(8, w, 16):
        for y in range(8, h, 16): v.circ(x, y, 2.1, '#BBD5EC')


def _rules(v):
    w, h = v.w, v.h
    v.fill('#FFFDF4'); v.rect(0, 0, w, h * .24, '#F5C24E'); v.text(w * .06, h * .12, '师傅守则', 'black', h * .13, '#4A3A12', 'lm'); icon(v, 'gear', w * .90, h * .12, h * .085, '#FFFFFF')
    for i, t in enumerate(('先备份，再拆机', '螺丝按顺序放', '装完不许剩零件')):
        y = h * (.38 + i * .21); v.circ(w * .10, y, h * .065, '#3E8FD6'); v.text(w * .10, y, str(i + 1), 'black', h * .085, '#FFFFFF'); v.text(w * .19, y, t, 'kai', h * .105, IK, 'lm', maxw=w * .76)


def _plan(v, t, rows, c):
    w, h = v.w, v.h
    v.fill('#FFFFFF'); v.rect(0, 0, w, h * .24, c); v.text(w * .06, h * .12, t, 'black', h * .13, '#FFFFFF', 'lm'); icon(v, 'bars', w * .90, h * .12, h * .075, '#FFFFFF')
    for i, (a, b, p) in enumerate(rows):
        y = h * (.36 + i * .21); v.rect(w * .04, y - h * .085, w * .96, y + h * .085, lt(c, .86), 6); v.text(w * .08, y, a, 'black', h * .085, IK, 'lm', maxw=w * .34); v.text(w * .44, y, b, 'sans', h * .062, '#5F6F98', 'lm', maxw=w * .28); v.text(w * .93, y, p, 'black', h * .09, '#D8323C', 'rm', maxw=w * .22)


def _brand(v):
    w, h = v.w, v.h
    v.grad(0, 0, w, h, [(0, '#FFFFFF'), (1, '#E6F3FD')])
    x = h * .42
    for i in range(5): q = h * (.18 + .12 * i); v.rect(x + i * h * .15, h * .80 - q, x + i * h * .15 + h * .105, h * .80, mix('#8CC7F0', '#2E62AE', i / 4), h * .03)
    v.text(h * 1.42, h * .49, '满格通讯', 'black', h * .56, DB, 'lm'); x = h * 1.42 + v.tw('满格通讯', 'black', h * .56) + h * .22
    v.rect(x, h * .24, x + 4, h * .76, SK); v.text(x + h * .18, h * .38, 'FULL BARS', 'black', h * .24, BL, 'lm'); v.text(x + h * .18, h * .65, '信号满格，随时在线', 'sans', h * .155, '#5F7FB0', 'lm'); v.rect(0, h * .94, w, h, BL)


def _map(v):
    """镜原市信号地图：每个地方几格信号。"""
    w, h = v.w, v.h
    v.fill('#DFF0FC'); v.poly([(w * .74, 0), (w, 0), (w, h), (w * .66, h), (w * .71, h * .7), (w * .68, h * .4)], '#A9D6F5'); v.line([(0, h * .62), (w * .30, h * .58), (w * .52, h * .66), (w * .70, h * .60)], '#FFFFFF', 12); v.line([(w * .36, h * .22), (w * .38, h * .60), (w * .34, h)], '#FFFFFF', 12); v.line([(w * .12, h * .20), (w * .36, h * .36), (w * .60, h * .30)], '#FFFFFF', 8)
    for x, y, r, c in ((.10, .40, .055, '#BFE0B0'), (.24, .82, .07, '#BFE0B0'), (.55, .84, .06, '#F9D3DF'), (.62, .46, .05, '#BFE0B0')): v.ell(w * x, h * y, w * r, h * r * 1.5, c)
    v.rect(0, 0, w, h * .15, BL); v.text(w * .02, h * .078, '镜原市信号地图', 'black', h * .095, '#FFFFFF', 'lm'); v.text(w * .98, h * .080, '灰色的地方，我们正在路上', 'sans', h * .055, '#E6F3FD', 'rm')
    for x, y, t, n in ((.14, .33, '学园', 5), (.40, .33, '站前商店街', 5), (.60, .27, '云端塔', 5), (.13, .72, '樱花道', 4), (.45, .74, '数据中心', 4), (.60, .62, '旧街', 3), (.84, .40, '缓存海', 2), (.87, .78, '灯塔', 1)):
        tw = max(v.tw(t, 'black', h * .058), h * .20) + h * .05; v.rect(w * x - tw / 2, h * y - h * .04, w * x + tw / 2, h * y + h * .19, '#FFFFFF', 8); v.text(w * x, h * y + h * .015, t, 'black', h * .058, IK)
        for i in range(5): v.rect(w * x - h * .085 + i * h * .036, h * y + h * .165 - h * (.024 + .021 * i), w * x - h * .085 + i * h * .036 + h * .026, h * y + h * .165, TG if i < n else '#C6CEDD', 1.5)


def _slide(v, i, y0, w, h):
    T = lambda x, y, s, f, z, c, a='mm', **k: v.text(w * x, y0 + h * y, s, f, h * z, c, a, **k)
    if i == 0:
        v.grad(0, y0, w, y0 + h, [(0, '#2E74C8'), (1, '#8CC7F0')])
        for k in range(5): v.rect(w * (.62 + k * .065), y0 + h * (.80 - .13 * (k + 1)), w * (.665 + k * .065), y0 + h * .80, mix('#CFE8FB', '#FFFFFF', k / 4), 8)
        for r in (.22, .32, .42): v.arc(w * .93, y0 + h * .10, w * r * .5, 100, 200, '#BFE3FB', 5)
        T(.05, .34, '满格通讯', 'black', .23, '#FFFFFF', 'lm'); T(.052, .58, '信号满格，随时在线', 'smile', .115, '#EAF6FF', 'lm'); T(.052, .80, '断线了？我们把它接回来。', 'sans', .062, '#FFFFFF', 'lm')
    elif i == 1:
        v.grad(0, y0, w, y0 + h, [(0, '#1D2347'), (1, '#3D3F86')]); T(.05, .20, '新镜头到店', 'black', .17, '#FFFFFF', 'lm'); T(.05, .37, '换一支镜头，换一种看世界的方式', 'sans', .062, '#BFD6F5', 'lm')
        for k, (n, a, b_, c) in enumerate((('广角', '#2FA86E', '#8CE0B0', '#5FB8E0'), ('微距', '#E0822E', '#FFC98A', '#E36A9A'), ('长焦', '#C83A48', '#FF9C8A', '#7C5BD0'), ('夜视', '#1F8F5C', '#7CF2B0', '#C8FFE0'))):
            cx, cy, r = w * (.16 + k * .225), y0 + h * .66, h * .19
            v.circ(cx, cy, r, '#10142E'); v.circ(cx, cy, r * .86, '#2A3056'); v.circ(cx, cy, r * .72, a); v.circ(cx + 3, cy + 4, r * .54, b_); v.circ(cx, cy, r * .30, c); v.circ(cx, cy, r * .14, '#10142E'); v.rell(cx - r * .3, cy - r * .34, r * .24, r * .12, -42, '#FFFFFF'); v.text(cx, y0 + h * .925, n, 'black', h * .075, '#FFFFFF')
    elif i == 2:
        v.grad(0, y0, w, y0 + h, [(0, '#FFE27A'), (1, '#FFC24A')]); T(.05, .25, '以旧换新', 'black', .22, '#7A3B12', 'lm'); T(.052, .47, '旧手机最高抵 3,000 token', 'sans', .075, '#7A3B12', 'lm'); T(.052, .62, '里面的照片，先帮你备份好', 'sans', .062, '#9A5A20', 'lm')
        for k, (x, c) in enumerate(((.66, '#8C93AA'), (.86, '#4A8FDB'))): v.rect(w * x - h * .13, y0 + h * .24, w * x + h * .13, y0 + h * .80, IK, 14); v.rect(w * x - h * .115, y0 + h * .265, w * x + h * .115, y0 + h * .775, c, 8); icon(v, ('snow', 'spark')[k], w * x, y0 + h * .52, h * .07, '#FFFFFF')
        v.line([(w * .725, y0 + h * .52), (w * .785, y0 + h * .52)], '#7A3B12', 9); v.poly([(w * .785, y0 + h * .46), (w * .81, y0 + h * .52), (w * .785, y0 + h * .58)], '#7A3B12'); T(.052, .85, '活动到樱花落完为止', 'sans', .055, '#9A5A20', 'lm')
    else:
        v.grad(0, y0, w, y0 + h, [(0, '#BFECD2'), (1, '#EAFBF1')]); T(.05, .27, '贴膜不起泡', 'black', .20, '#137A4E', 'lm'); T(.052, .49, '起泡算我们输，免费重贴', 'sans', .075, '#137A4E', 'lm'); T(.052, .74, '师傅今日战绩  37 胜 0 负', 'black', .062, '#2FA86E', 'lm')
        for x, y, r in ((.70, .32, .10), (.82, .55, .16), (.92, .26, .07), (.72, .74, .08), (.93, .80, .06)): v.circ(w * x, y0 + h * y, h * r, '#FFFFFF', .7); v.circ(w * x - h * r * .3, y0 + h * (y - r * .35), h * r * .22, '#FFFFFF')


def art(R):
    R.mat('paint', shade='#CBD6F2', tex='shop_pal.png'); R.mat('wall', color='#FFFFFF', shade='#DCE4F6', tex='phone_shop_wall.png', tile=(2.0, H)); R.mat('lamp', 'lamp', shade='#FFFFFF', tex='shop_pal.png', night=1.8)
    R.mat('goods', shade='#C6CEEC', tex='phone_shop_goods.png'); R.mat('sign', 'sign', shade='#D6DEF6', tex='phone_shop_sign.png', night=1.4); R.soft['screen'] = 0; R.mat('screen', 'sign', shade='#F2F5FD', tex='phone_shop_screen.png', night=2.0)
    R.mat('floor', 'ground', shade='#BECAEA', tex='phone_shop_floor.png', tile=1.8); R.mat('pave', 'ground', shade='#BECAEA', tex='shop_pave.png', tile=1.2)
    R.mat('glass', 'glass', color='#D8F0FF', shade='#C6DDF6', alpha=.16); R.mat('sky', color='#FFFFFF', shade='#F4F6FC', tex='shop_sky.png')
    g = R.atlas('goods', 2048)
    for i in range(32): g.add(f'case{i}', 96, 192, _case, i)
    for i in range(8): g.add(f'scr{i}', 110, 226, _scr, i)
    for i, c in enumerate((('#3E63B8', '#7C8BF0', '#8FD8F5', 'MIRROR CITY 50mm 1:1.8'), ('#2FA86E', '#8CE0B0', '#6FC4F0', 'WIDE 16mm 1:2.8 ALL IN'), ('#E0822E', '#FFC98A', '#F08FB4', 'MACRO 100mm 1:2.8'), ('#C83A48', '#FF9C8A', '#A98BEE', 'TELE 400mm 1:4 SUPER FAR'), ('#1F8F5C', '#7CF2B0', '#D2FFE6', 'NIGHT 35mm 1:0.95'))): g.add(f'lens{i}', 256, 256, _lens, *c); g.add(f'lscale{i}', 640, 40, _scale, i); g.add(f'lb{i}', 280, 112, _label, i)
    for i, (t, c) in enumerate((('待修', '#4A8FDB'), ('已修好', '#2FA86E'), ('配件', '#8C93AA'), ('旧机回收', '#E0822E'), ('先别碰', '#E54B50'), ('备用电池', '#7D57C2'))): g.add(f'tl{i}', 126, 46, lambda v, t=t, c=c: (v.fill('#FFFFFF'), v.rect(0, 0, 10, 46, c), v.text(68, 24, t, 'black', 25, IK, maxw=104)))
    g.add('logo', 108, 90, _logo)
    for s in ACC: g.add(s['k'], 134, 182, pack, s)
    g.add('peg', 512, 512, _peg); g.add('rib', 128, 32, lambda v: (v.fill('#2B3154'), [v.rect(x, 0, x + 2.4, 32, '#5A6390') for x in range(0, 128, 6)]))
    g.add('esd', 420, 230, lambda v: (v.fill('#3E7FC4'), v.rect(6, 6, 414, 224, None, 10, line='#8CC7F0', lw=3), [v.line([(x, 14), (x, 216)], '#5594D4', 1) for x in range(30, 414, 24)], [v.line([(14, y), (406, y)], '#5594D4', 1) for y in range(30, 216, 24)], v.text(70, 204, '螺丝别弄丢', 'sans', 15, '#CFE8FB')))
    g.add('inside', 120, 246, lambda v: (v.fill('#23305A'), v.rect(8, 8, 112, 96, '#2F6E58', 6), v.rect(18, 20, 52, 54, '#1E2340', 3), v.rect(60, 16, 104, 44, '#C9D1E2', 3), v.rect(62, 52, 82, 84, '#D9A85A', 3), v.circ(98, 68, 9, '#4C6FC0'), [v.line([(20 + i * 9, 58), (20 + i * 9, 90)], '#8CE0B0', 1.6) for i in range(4)], v.rect(10, 104, 72, 212, '#E9EEF7', 5), v.text(41, 150, '电池', 'black', 21, '#2B3154'), v.text(41, 176, '92%', 'black', 16, '#2FA86E'), v.rect(80, 104, 110, 170, '#D9A85A', 4), v.rect(80, 178, 110, 236, '#6C7390', 4), [v.circ(x, y, 3.4, '#F2F6FC') for x, y in ((12, 12), (108, 12), (12, 238), (108, 238), (76, 100))], v.rect(12, 220, 70, 236, '#8C93AA', 3)))
    g.add('po_photo', 460, 420, lambda v: (v.grad(0, 0, 460, 420, [(0, '#8CC7F0'), (1, '#FFE3EC')]), [icon(v, 'sakura', x, y, r, '#FFFFFF', None) for x, y, r in ((60, 90, 34), (400, 70, 44), (350, 330, 30), (90, 340, 40), (230, 60, 22))], icon(v, 'cloud', 330, 180, 60), v.text(230, 220, '在线中', 'black', 80, '#FFFFFF', st=5, sc='#4A8FDB')))
    g.add('rules', 330, 230, _rules)
    g.add('po_heal', 250, 360, lambda v: (v.fill('#EAF4FC'), v.circ(125, 160, 92, SK), v.circ(125, 160, 78, '#FFFFFF'), icon(v, 'heart', 125, 158, 52, '#F2688A'), v.line([(66, 158), (100, 158), (114, 128), (132, 190), (146, 158), (186, 158)], '#FFFFFF', 6), v.text(125, 40, '摔了别哭', 'black', 44, DB), v.text(125, 282, '它也会疼，但修得好', 'sans', 22, '#4A6FA8', maxw=225), v.text(125, 326, '免费检测', 'black', 34, '#D8323C')))
    g.add('po_sig', 250, 360, lambda v: (v.grad(0, 0, 250, 360, [(0, '#2B3154'), (1, '#5A5CB0')]), icon(v, 'bars', 128, 170, 70, '#7CF2B0'), v.text(125, 48, '哪里没信号', 'black', 38, '#FFFFFF', maxw=225), v.text(125, 270, '告诉我们', 'black', 34, '#7CF2B0'), v.text(125, 320, '基站的事我们去跑', 'sans', 20, '#CFE0FF')))
    for k, t, p in (('p1', '晴空 12', '39,800'), ('p2', '晴空 12 Pro', '59,800'), ('p3', '小满 mini', '19,800'), ('p4', '自拍杆', '2,400')): g.add(k, 130, 62, lambda v, t=t, p=p: (v.fill('#FFFFFF'), v.rect(0, 0, 6, 62, BL), v.text(14, 20, t, 'black', 19, IK, 'lm'), v.text(14, 45, p, 'black', 18, '#D8323C', 'lm')))
    g.add('scan', 120, 120, lambda v: (v.fill('#FFFFFF'), [v.rect(14 + a * 10, 14 + b * 10, 23 + a * 10, 23 + b * 10, DB) for a in range(9) for b in range(9) if (a * 7 + b * 5 + a * b) % 3 == 0], [(v.rect(x, y, x + 30, y + 30, DB), v.rect(x + 5, y + 5, x + 25, y + 25, '#FFFFFF'), v.rect(x + 10, y + 10, x + 20, y + 20, DB)) for x, y in ((12, 12), (78, 12), (12, 78))]))
    g.add('mag', 150, 200, lambda v: (v.fill('#26273D'), v.circ(80, 108, 60, '#3E63B8'), icon(v, 'lens', 80, 108, 46), v.rect(0, 0, 150, 40, '#6FD3FF'), v.text(75, 20, '数码情报', 'black', 26, IK), v.text(75, 184, '镜头配件大横评', 'sans', 17, '#FFFFFF')))
    s = R.atlas('sign', 2048, 1024)
    s.add('brand', 1500, 200, _brand)
    s.add('lens', 700, 92, lambda v: (v.fill('#23305A'), icon(v, 'lens', 56, 46, 34), v.text(110, 46, '镜头展柜', 'black', 50, '#FFFFFF', 'lm'), v.text(330, 48, '换支镜头，换种打法', 'sans', 30, SK, 'lm')))
    s.add('fix', 700, 92, lambda v: (v.fill(BL), icon(v, 'gear', 54, 46, 32, '#FFFFFF', BL), v.text(106, 46, '维修台', 'black', 50, '#FFFFFF', 'lm'), v.text(290, 48, '贴膜 换屏 救数据', 'sans', 30, '#EAF6FF', 'lm')))
    s.add('case', 1040, 104, lambda v: (v.grad(0, 0, 1040, 104, [(0, '#5CA5E0'), (1, '#8CC7F0')], horiz=True), v.text(40, 52, '手机壳', 'black', 60, '#FFFFFF', 'lm'), v.text(250, 54, '换个心情，不用换手机', 'smile', 42, '#FFFFFF', 'lm'), v.text(1004, 54, '全场 900 起', 'black', 36, '#FFF3B0', 'rm')))
    s.add('map', 966, 420, _map)
    s.add('queue', 440, 250, lambda v: (v.fill('#17264A'), v.rect(0, 0, 440, 52, BL), v.text(220, 27, '当前叫号', 'black', 32, '#FFFFFF'), v.text(220, 126, 'A042', 'black', 104, '#7CF2B0'), v.text(120, 216, '等候 3 人', 'sans', 30, '#FFFFFF'), v.text(320, 216, '约 12 分钟', 'sans', 30, '#FFE27A')))
    s.add('plan1', 460, 320, _plan, '套餐', (('校园卡', '同学都在用', '900'), ('满格卡', '流量不限速', '2,900'), ('亲情卡', '常回个电话', '600')), BL); s.add('plan2', 460, 320, _plan, '维修价目', (('换屏', '30 分钟', '6,000'), ('换电池', '立等可取', '2,500'), ('救数据', '尽力而为', '面议')), '#2FA86E')
    s.add('exit', 300, 100, lambda v: (v.fill('#12A05F'), v.text(150, 40, '安全出口', 'black', 42, '#FFFFFF'), v.text(150, 78, 'EXIT', 'black', 24, '#FFFFFF')))
    s.add('pos', 220, 142, lambda v: (v.fill('#EAF3FB'), v.rect(0, 0, 220, 26, BL), v.text(8, 13, '满格通讯 收银', 'sans', 14, '#FFFFFF', 'lm'), [(v.rect(8 + (i % 3) * 70, 34 + (i // 3) * 34, 70 + (i % 3) * 70, 62 + (i // 3) * 34, c, 4)) for i, c in enumerate(('#9CC8EE', '#BFECD2', '#FFE27A', '#F9C9D8', '#C9B8F0', '#9CC8EE'))], v.text(110, 122, '合计 30,000', 'black', 20, '#D8323C')))
    s.add('pos_c', 160, 90, lambda v: (v.fill('#17324A'), v.text(80, 28, '合计 30,000 token', 'sans', 15, '#BFE3FB'), v.text(80, 60, '欢迎再来', 'black', 22, '#7CF2B0')))
    s.add('ticket', 200, 150, lambda v: (v.fill('#EAF6FF'), v.text(100, 32, '请取号', 'black', 32, DB), [(v.rect(16 + i * 88, 62, 96 + i * 88, 134, c, 8), v.text(56 + i * 88, 98, t, 'black', 26, '#FFFFFF')) for i, (t, c) in enumerate((('买', BL), ('修', '#2FA86E')))]))
    s.add('board', 320, 200, lambda v: (v.fill('#10203E'), v.rect(20, 24, 200, 176, '#1F5E4A', 5), v.rect(40, 44, 94, 96, '#0E1830', 3), v.rect(110, 40, 180, 70, '#8FA5CC', 3), v.rect(112, 84, 144, 150, '#D9A85A', 3), [v.line([(44 + i * 12, 100), (44 + i * 12, 158 - i * 6), (110, 158 - i * 6)], '#7CF2B0', 2) for i in range(5)], v.circ(168, 118, 16, None, line='#FF6F6A', lw=4), v.text(262, 48, '找到了', 'black', 26, '#FF9C8A'), v.text(262, 84, '虚焊一处', 'sans', 20, '#FFFFFF'), v.text(262, 150, '88%', 'black', 38, '#7CF2B0')))
    t = R.atlas('screen', 1024, 2048, pad=0)
    t.add('slides', 1024, 2048, lambda v: [_slide(v, i, i * 512, 1024, 512) for i in range(4)])


def textures():
    tile_squares(TEX / 'phone_shop_floor.png', ['#F7FAFE', '#EEF4FB'], 2, 512, '#CBD9EC', 2.4, gloss=.12, pattern=lambda i, j: (i + j) % 2)
    w, h = 512, 1024
    v = Cv(w, h)
    y = lambda z: h * (1 - z / H)
    v.grad(0, 0, w, h, [(0, '#FFFFFF'), (.55, '#FBFDFF'), (1, '#E3F0FB')])
    for i in range(2): x = w * (i + .5) / 2; v.rect(x - 1.4, 0, x + 1.4, h, '#D9E4F1'); v.rect(x + 1.4, 0, x + 3, h, '#FFFFFF')
    v.rect(0, y(.56), w, y(.52), BL); v.rect(0, y(.50), w, y(.485), '#9CC8EE')
    for i in range(16):                 # 腰线下面一排信号格
        x = w * i / 16 + 6
        q = .06 + .075 * (i % 5) if i < 15 else .06
        v.rect(x, y(.12 + q), x + w / 16 - 12, y(.12), mix('#CBE3F7', '#8CC0EC', (i % 5) / 4), 3)
    save_png(v.done('#FFFFFF').convert('RGB'), TEX / 'phone_shop_wall.png')


# ================================================================ 小件
def phone(b, scr, body='ink', w=.094, h=.194, t=.011, back=False):
    """一台手机，屏幕朝 -Y，底边在原点。"""
    P.poly_y(b, 0, t, b.rrect(-w / 2, 0, w / 2, h, .014, 2), body, body, body if back else None, smooth=60)
    b.sheet(-w / 2 + .005, .006, w / 2 - .005, h - .006, -.0012, f'@scr{scr}')
    if back:
        with b.at(0, t, 0, rz=180):
            P.poly_y(b, -.008, .008, b.rrect(-w / 2 + .008, h - .06, .004, h - .01, .010, 2), 'dgrey', 'ink')
            for q in (.022, .044): P.disc(b, -w / 2 + .022, h - q - .002, .009, -.0092, '@lens0', 8)


def on_stand(b, scr, body='ink', tag=None, tilt=26):
    """展示桌上的手机：斜支架、防盗线、价签。"""
    with b.at(0, 0, 0):
        b.rbox(-.045, -.03, 0, .045, .07, .012, .012, 'white', bev=.003, seg=2)
        P.poly_x(b, -.02, .04, [(-.015, .012), (.05, .012), (.05, .03), (.028, .10), (.012, .10), (-.012, .04)], 'lgrey', 'white', 'white')
        with b.at(0, -.022, .030, rx=-tilt): phone(b, scr, body, back=True)
        if tag: P.tent(b, .105, -.02, 0, .085, .0405, '@' + tag, 0, 30)


THEME = ('skyd', 'green', 'orange', 'red', 'ledgreen')
# 每支镜头的外形：(半径, 高, 这一段的皮肤)；S = 刻度圈
BARREL = (
    ((.0, .0), (.036, .0, 'steel'), (.036, .004, 'steel'), (.046, .006, 'gunmetal'), (.0482, .009, 'gunmetal'), (.0482, .017, 'gunmetal'), (.0498, .018, 'ink'), (.0498, .030, '@rib'), (.0482, .031, 'ink'), (.0482, .034, 'gunmetal'), (.0535, .036, 'ink'), (.0535, .057, '@rib'), (.052, .058, 'ink'), (.052, .071, 'S'),
     (.0535, .072, 'skyd'), (.0535, .0755, 'skyd'), (.0515, .0765, 'gunmetal'), (.0515, .087, 'gunmetal'), (.0500, .0885, 'gunmetal'), (.0462, .0885, 'ink'), (.0430, .078, 'ink')),
    ((.0, .0), (.040, .0, 'steel'), (.040, .004, 'steel'), (.050, .007, 'gunmetal'), (.0525, .010, 'gunmetal'), (.0525, .020, 'gunmetal'), (.0545, .021, 'ink'), (.0545, .036, '@rib'), (.0525, .037, 'ink'), (.0525, .050, 'S'), (.0565, .052, 'green'), (.0565, .057, 'green'), (.0545, .058, 'gunmetal'), (.083, .086, 'gunmetal'), (.088, .092, 'gunmetal'), (.0885, .100, 'gunmetal'), (.0800, .100, 'ink'), (.0785, .094, 'ink')),
    ((.0, .0), (.036, .0, 'steel'), (.036, .004, 'steel'), (.046, .007, 'gunmetal'), (.050, .011, 'gunmetal'), (.050, .021, 'gunmetal'), (.052, .022, 'ink'), (.052, .058, '@rib'), (.050, .059, 'ink'), (.050, .072, 'S'), (.052, .073, 'orange'), (.052, .078, 'orange'), (.050, .079, 'gunmetal'), (.044, .090, 'gunmetal'), (.0365, .118, 'gunmetal'), (.0365, .146, 'ink'),
     (.058, .148, 'white'), (.0635, .152, 'white'), (.0635, .163, 'white'), (.0605, .167, 'white'), (.0580, .167, 'white'), (.0380, .167, '!led'), (.0345, .167, 'white'), (.0315, .160, 'ink')),
    ((.0, .0), (.042, .0, 'steel'), (.042, .005, 'steel'), (.052, .008, 'gunmetal'), (.055, .011, 'ink'), (.055, .024, '@rib'), (.054, .025, 'ink'), (.054, .050, 'snow'), (.058, .053, 'snow'), (.058, .060, 'snow'), (.0655, .062, 'pearl'), (.0655, .092, 'pearl'), (.0605, .094, 'pearl'), (.0605, .099, 'snow'), (.0605, .114, 'S'), (.0625, .1155, 'ink'), (.0625, .158, '@rib'), (.0605, .1595, 'ink'), (.0605, .164, 'snow'),
     (.0625, .165, 'red'), (.0625, .173, 'red'), (.0605, .174, 'snow'), (.0735, .204, 'snow'), (.0745, .210, 'snow'), (.0745, .226, 'snow'), (.077, .228, 'ink'), (.077, .290, 'gunmetal'), (.0785, .291, 'red'), (.0785, .2955, 'red'), (.077, .297, 'ink'), (.077, .304, 'gunmetal'), (.0745, .305, 'ink'), (.0710, .280, 'ink')),
    ((.0, .0), (.044, .0, 'steel'), (.044, .005, 'steel'), (.058, .009, 'gunmetal'), (.064, .014, 'gunmetal'), (.064, .034, 'gunmetal'), (.069, .036, 'slate'), (.069, .042, '!ledgreen'), (.066, .044, 'slate'), (.066, .048, 'gunmetal'), (.068, .049, 'ink'), (.068, .080, '@rib'), (.066, .081, 'ink'), (.066, .096, 'S'), (.069, .098, 'slate'), (.069, .104, '!ledgreen'), (.066, .106, 'slate'), (.072, .122, 'gunmetal'), (.076, .128, 'gunmetal'), (.076, .156, 'gunmetal'), (.078, .157, 'ink'), (.078, .167, 'gunmetal'), (.0755, .1685, 'ink'), (.0695, .1685, 'ink'), (.0670, .156, 'ink')),
)
DOME = (.012, .030, .008, .013, .017)


def lens(b, k, n=32):
    """五种镜头，镜头朝 -Y、轴线在 z=0，卡口端在原点。"""
    S = BARREL[k]
    with b.at(rx=90):
        b.lathe([s[:2] for s in S], None, n, skins=[None if s[2] == 'S' else s[2] for s in S[1:]], hard=30)
        for p, s in zip(S, S[1:]):                              # 刻度圈：字头朝卡口，站在镜头前面看是正的
            if s[2] == 'S': b.lathe([p[:2], s[:2]], b.sub(f'@lscale{k}', 1, 1, 0, 0), n, wrap='full')
        r, z = S[-1][:2]; h = DOME[k]
        b.lathe([(r, z), (r * .86, z + h * .30), (r * .60, z + h * .68), (r * .30, z + h * .92), (0, z + h)], f'@lens{k}', n, wrap='top', hard=80, k=-1.)
        with b.at(rz=128): b.ball(S[3][0] - .003, 0, S[3][1] + .002, .0035, 'red', 6, 4)      # 卡口对位红点
        if k == 1:                                              # 花瓣遮光罩：上下长、左右短
            q = lambda j: -math.cos(2 * math.tau * j / n)
            zt = [.116 + .015 * math.copysign(abs(q(j)) ** .55, q(j)) for j in range(n + 1)]
            ring = lambda r_, zz: [(r_ * math.cos(math.tau * j / n), r_ * math.sin(math.tau * j / n), zz if not callable(zz) else zz(j)) for j in range(n + 1)]
            for A, B in ((ring(.0905, .086), ring(.0985, lambda j: zt[j])), (ring(.0985, lambda j: zt[j]), ring(.0952, lambda j: zt[j])), (ring(.0952, lambda j: zt[j]), ring(.0885, .097))): b.grid([A, B], 'ink', wrap=True)
            b.lathe([(.0885, .086), (.0905, .086)][::-1], 'ink', n)
        elif k == 3:                                            # 脚架环
            b.box(-.017, -.098, .064, .017, -.060, .090, 'pearl', .004); b.box(-.025, -.108, .036, .025, -.097, .150, 'lgrey', .003)
            with b.at(.060, .024, .077, ry=90): b.cyl(0, 0, 0, .020, .011, 'gunmetal', n=12, bev=.002)
        elif k == 4:                                            # 散热鳍片
            for q in range(12):
                with b.at(rz=q * 30 + 15): b.box(.060, -.0022, .013, .0745, .0022, .033, 'slate', skip='w')


def headset(b, col):
    """头戴耳机挂在支架上。"""
    b.cyl(0, 0, 0, .012, .058, 'lgrey', n=16, bev=.003); b.cyl(0, 0, .012, .186, .008, 'chrome', False, 8)
    with b.at(0, 0, .10, rx=90): b.torus(.085, .009, col, 18, 6, 0, 180); b.torus(.076, .006, 'ink', 12, 5, 35, 145)
    for s in (-1, 1):
        with b.at(s * .082, 0, .095, ry=s * 90): b.lathe([(.0, -.024), (.034, -.024), (.041, -.014), (.042, .006), (.038, .014), (.026, .018), (.024, .016), (0, .016)], None, 16, skins=['ink', 'ink', 'ink', col, col, 'lgrey', 'chrome'], hard=50)


def speaker(b, col):
    """胶囊小音箱：网布正面、一大一小两个喇叭。"""
    b.rbox(-.062, -.045, .006, .062, .045, .175, .040, col, bev=.012, seg=4); b.rbox(-.052, -.036, 0, .052, .036, .007, .03, 'ink', bev=0, seg=3)
    for z, r in ((.066, .036), (.130, .020)):
        with b.at(0, -.0455, z, rx=90): b.lathe([(r + .005, 0), (r + .004, .003), (r, .002), (r * .55, -.002), (r * .40, .004), (0, .007)], None, 18, skins=['chrome', 'chrome', 'ink', 'lgrey', 'lgrey'], hard=30)
    b.box(-.010, -.0475, .156, .010, -.045, .160, '!ledgreen', skip='n')


def watch(b, col):
    """手表套在 C 形托上，表盘朝外上方。"""
    b.rbox(-.045, -.040, 0, .045, .040, .012, .014, 'white', bev=.003, seg=3)
    with b.at(0, .004, .066, rx=-22):
        b.grid([[(-.017 * (1 - .22 * abs(math.sin(a))), -.040 * math.cos(a) * .80, .050 * math.sin(a)), (.017 * (1 - .22 * abs(math.sin(a))), -.040 * math.cos(a) * .80, .050 * math.sin(a))] for a in [math.radians(-168 + 336 * i / 18) for i in range(19)]], col, double=.004, k=-.95)
        P.poly_y(b, -.044, .012, b.rrect(-.021, -.025, .021, .025, .008, 3), 'chrome', 'black', 'chrome', smooth=60); b.sheet(-.018, -.022, .018, .022, -.0452, b.sub('@scr5', .06, .10, .94, .60)); b.box(.021, -.040, .002, .025, -.034, .012, 'chrome', skip='w')
    b.box(-.012, -.006, .010, .012, .012, .030, 'lgrey', skip='b')


def buddy(b):
    """店里的小吉祥物「格格」：五根信号格，最高那根长着眼睛。"""
    for i, c in enumerate(('skyl', 'sky', 'skyd', 'blue', 'dblue')):
        h = .07 + .045 * i
        b.rbox(-.17 + i * .07, -.03, 0, -.112 + i * .07, .03, h, .018, c, bev=.012, seg=2)
    for x in (.126, .150): b.ball(x, -.031, .205, .0065, 'snow', 6, 4, sy=.5); b.ball(x, -.034, .205, .0035, 'ink', 5, 3, sy=.5)
    b.tube([(.13, -.031, .186), (.138, -.032, .181), (.146, -.031, .186)], .0018, 'snow', 4)


# ================================================================ 各区
def lens_case(b, R):
    """主角的武器柜：一座独立玻璃展柜，五支镜头各有底座和灯。"""
    with b.at(0, 3.45, 0), b.tag('镜头展柜'):
        L, W = 1.06, .44
        b.rbox(-L + .08, -W + .08, 0, L - .08, W - .08, .08, .28, 'dblue', bev=0, seg=4, top=False); b.rbox(-L + .05, -W + .05, .075, L - .05, W - .05, .10, .31, '!coolglow', bev=0, seg=4, top=False)
        b.rbox(-L, -W, .10, L, W, .84, .36, 'white', bev=0, seg=5); b.prism(b.rrect(-L - .012, -W - .012, L + .012, W + .012, .37, 5), .74, .80, 'skyd', 'skyd', 'skyd', smooth=50); b.rbox(-L - .03, -W - .03, .84, L + .03, W + .03, .885, .39, 'white', bev=.012, seg=5)
        for s in (0, 180):
            with b.at(rz=s): b.box(-.62, -W - .018, .42, .62, -W + .01, .60, 'navy', .008, skip='n'); b.sheet(-.606, .43, .606, .43 + 1.212 * 92 / 700, -W - .0205, '@lens')
        q = b.rrect(-L + .05, -W + .05, L - .05, W - .05, .31, 5)
        b.prism(b.rrect(-L + .062, -W + .062, L - .062, W - .062, .30, 5), .885, .895, 'navy', 'navy', smooth=50); b.prism(q, .886, 1.52, '~glass', False, False, smooth=50)
        o, q, g = (b.rrect(-L + e, -W + e, L - e, W - e, .355 - e, 5) for e in (.035, .050, .049)); P.rim(b, o, q, 1.52, 1.545, 'chrome'); b.face([(*p, 1.536) for p in g], '~glass', t=(1,) * len(g))     # 顶框一圈，玻璃嵌在里面
        for i, (x, y, h, k, yaw) in enumerate(((-.78, .02, .10, 0, 16), (-.42, -.06, .16, 1, 8), (-.02, .03, .10, 3, -10), (.40, -.06, .18, 2, -8), (.78, .02, .13, 4, -16))):
            r = (.12, .135, .15, .12, .135)[i]
            with b.at(x, y, .895):                             # 展台：白底座、主题色光环、深色绒面
                m = 40
                b.lathe([(r + .012, .0), (r + .012, .010), (r - .002, .0145)], 'white', m); b.lathe([(r, .014), (r, .024)], '!' + THEME[k], m)
                b.lathe([(r + .004, .024), (r + .004, h - .010), (r - .004, h), (r * .90, h)], None, m, skins=['skyl' if k != 3 else 'dblue', 'white', 'white']); b.lathe([(r * .90, h), (r * .84, h - .0015)], '!led', m); P.disc_up(b, 0, 0, h - .0015, r * .84, 'navy' if k == 3 else 'skyl', m)
                if h > .12:                                     # 展台正面的信号格
                    for q in range(5): b.box(-.034 + q * .016, -r - .0055, .040, -.022 + q * .016, -r + .004, .046 + .007 * q, THEME[k] if q <= k else 'white', skip='n')
            lift = {0: .062, 1: .108, 2: .066, 3: .112, 4: .088}[k]
            with b.at(x, y + {0: .03, 1: .05, 2: .07, 3: .14, 4: .07}[k], .895 + h + lift, rz=yaw, rx=-7): lens(b, k)
            if k != 3: P.poly_x(b, x - .014, .028, [(y - .030, .8935 + h), (y + .055, .8935 + h), (y + .045, .895 + h + lift * .42), (y + .012, .895 + h + lift * .30), (y - .020, .895 + h + lift * .38)], 'glassy', 'glassy', 'glassy')
            with b.at(x, -W + .115, .896, rz=yaw * .4, rx=-38): b.box(-.10, 0, 0, .10, .004, .08, 'white', skip='b', south=f'@lb{k}')
        # 两圈光环
        for r, z in ((.86, 3.02), (.56, 3.17)):
            with b.at(0, 0, z, s=(1.25, 1, 1)): b.lathe([(r + .035, 0), (r + .035, .05), (r - .035, .05), (r - .035, 0)], 'white', 30, closed=False); b.lathe([(r - .035, 0), (r + .035, 0)], '!led', 30)
            for a in (30, 150, 270): b.tube([(1.25 * r * math.cos(math.radians(a)), r * math.sin(math.radians(a)), z + .05), (1.25 * r * math.cos(math.radians(a)), r * math.sin(math.radians(a)), H)], .003, 'steel', 3, caps=False)
    R.colprism(b.rrect(-1.1, 2.98, 1.1, 3.92, .38, 2), 0, 1.6)


def table(b, R, cx, cy, L, W, rz, seed):
    """胶囊形展示桌，长边沿局部 X，四周摆手机，中间一条配件岛。"""
    with b.at(cx, cy, 0, rz=rz), b.tag('手机展示桌'):
        b.rbox(-L + .3, -W + .2, 0, L - .3, W - .2, .80, W - .22, 'skyl', bev=0, seg=5, top=False); b.rbox(-L + .27, -W + .17, 0, L - .27, W - .17, .07, W - .2, 'skyd', bev=.01, seg=5)
        b.rbox(-L + .05, -W + .05, .80, L - .05, W - .05, .835, W - .06, '!coolglow', bev=0, seg=6, top=False, bottom='white'); b.rbox(-L, -W, .835, L, W, .895, W - .01, 'white', bev=.016, seg=6)
        z = .895
        b.rbox(-L + .38, -.14, z, L - .38, .14, z + .07, .13, 'skyl', 'white', bev=.01, seg=4)
        n = 5
        for sd in (0, 180):
            with b.at(rz=sd):
                for i in range(n):
                    with b.at(-L + .42 + (2 * L - .84) * i / (n - 1), -W + .15, z, rz=0): on_stand(b, (i * 3 + seed + sd // 60) % 8, ('ink', 'white', 'skyd', 'pink', 'violet')[(i + seed) % 5], ('p1', 'p2', 'p3', 'p1', 'p2')[i])
        with b.at(0, 0, z + .07):
            for i, x in enumerate((-.62, -.31, .0, .33, .62)):
                with b.at(x * (L - .54) / .62, 0, 0):
                    if i == 0:                                    # 耳机盒
                        b.rbox(-.045, -.035, 0, .045, .035, .045, .03, 'white', bev=.012, seg=3); [b.ball(s * .02, -.0, .062, .014, 'white', 8, 5) for s in (-1, 1)]; b.rbox(-.045, .028, .03, .045, .045, .10, .008, 'white', bev=.004, seg=2)
                    elif i == 1:                                  # 小三脚架夹手机
                        for a in (90, 210, 330): b.tube([(0, 0, .13), (.075 * math.cos(math.radians(a)), .075 * math.sin(math.radians(a)), .004)], .007, 'ink', 6)
                        b.ball(0, 0, .14, .014, 'red', 8, 5); b.box(-.06, -.01, .15, .06, .012, .165, 'ink', .003)
                        with b.at(0, -.004, .165, ry=0): P.poly_y(b, 0, .011, b.rrect(-.097, 0, .097, .094, .014, 2), 'ink', 'ink', 'ink', smooth=60); b.sheet(-.09, .005, .09, .089, -.0012, b.sub('@scr2', 0, .3, 1, .75))
                    elif i == 2:                                  # 展示架上的大手机
                        b.cyl(0, 0, 0, .02, .09, 'chrome', n=18, bev=.004)
                        with b.at(0, -.0, .02, rz=0): phone(b, 0, 'skyd', .135, .28, .016, True)
                    elif i == 3:                                  # 稳定器
                        b.cyl(0, 0, 0, .13, .02, 'white', n=10); b.tube([(0, 0, .13), (.0, .0, .17), (.055, .0, .20), (.055, 0, .245), (.0, 0, .255)], .009, 'lgrey', 6); b.box(-.05, -.012, .245, .05, -.002, .262, 'ink', .003)
                        with b.at(0, -.014, .20): P.poly_y(b, 0, .010, b.rrect(-.085, 0, .085, .082, .012, 2), 'white', 'white', 'white', smooth=60); b.sheet(-.078, .005, .078, .077, -.0012, b.sub('@scr4', 0, .3, 1, .75))
                    else:                                         # 无线充电
                        b.cyl(0, 0, 0, .012, .055, 'white', 'skyl', 18, bev=.003); b.cyl(0, 0, .0122, .014, .03, '!coolglow', n=14)
                        with b.at(0, -.03, .014): P.tent(b, .0, -.05, -.014, .085, .0405, '@p4', 0)
        c, s = abs(math.cos(math.radians(rz))), abs(math.sin(math.radians(rz)))
    hx, hy = L * c + W * s, L * s + W * c
    R.colprism(b.rrect(cx - hx, cy - hy, cx + hx, cy + hy, .4, 2), 0, 1.1)


def case_wall(b, R):
    with b.at(X0, 0, 0, rz=90):
        with b.tag('手机壳墙'):
            a, c = 1.95, 5.35
            b.box(a, -.06, .82, c, 0, 2.52, 'white', .012, skip='n')
            for i in range(4):
                x0, x1 = a + .03 + (c - a - .06) * i / 4, a + .03 + (c - a - .06) * (i + 1) / 4
                b.sheet(x0, .85, x1, 1.67, -.0625, '@peg', k=-.97); b.sheet(x0, 1.67, x1, 2.49, -.0625, '@peg', k=-.97)
            nc, k = 20, 0
            for r in range(6):
                for i in range(nc):
                    x, z = a + .12 + (c - a - .24) * i / (nc - 1), .90 + r * .268
                    if (r, i) in ((1, 7), (2, 15), (4, 3), (3, 11), (0, 18)): b.tube([(x, -.062, z + .19), (x, -.13, z + .195)], .0035, 'chrome', 4); continue
                    k = (i * 7 + r * 11 + (i * r) % 5) % 32
                    with b.at(x + b.rng.uniform(-.005, .005), -.086, z, ry=b.rng.uniform(-2.5, 2.5)):
                        b.box(-.047, -.006, 0, .047, .006, .188, 'white', skip='n', south=f'@case{k}'); b.box(-.018, -.002, .186, .018, .002, .212, 'glassy', skip='b')
                    b.box(x - .003, -.13, z + .199, x + .003, -.062, z + .205, 'chrome', skip='n')
            b.box(a - .02, -.16, 2.56, c + .02, 0, 2.94, 'white', .02, skip='n'); b.sheet(a + .02, 2.582, c - .02, 2.582 + 3.36 * 104 / 1040, -.1625, '@case'); b.box(a + .05, -.14, 2.545, c - .05, -.1, 2.56, '!led', skip='t')
            # 下面一排抽屉柜，台面摆配件盒
            b.box(a, -.36, 0, c, 0, .078, 'dblue', skip='nb'); b.box(a, -.38, .076, c, 0, .58, 'white', .01, skip='n'); b.box(a - .01, -.40, .58, c + .01, 0, .61, 'skyl', .008, skip='n')
            for i in range(6):
                x = a + .02 + i * .562
                b.box(x, -.392, .11, x + .54, -.38, .55, ('white', 'skyl')[i % 2], .006, skip='n'); b.box(x + .2, -.402, .47, x + .34, -.392, .485, 'chrome', .003, skip='n')
            side = {'a_charge': 'white', 'a_cable': 'skyl', 'a_bank': 'dblue', 'a_film': 'skyl', 'a_ear': 'navy', 'a_card': 'orange', 'a_tri': 'white', 'a_fan': 'sky', 'a_sim': 'term', 'a_lamp': 'pink'}
            bx = [(.094, lambda b, k=s['k']: P.boxp(b, '@' + k, side[k], .09, .06, .122)) for s in ACC]
            P.fill(b, a + .04, c - .04, -.30, .61, bx, reps=(2, 4), gap=.006, rot=3); P.fill(b, a + .04, c - .04, -.20, .61, bx, reps=(3, 5), gap=.006, rot=2, start=4)
        with b.tag('耳机架'):
            a, c = 5.45, 7.5
            b.box(a, -.36, 0, c, 0, .9, 'white', .01, skip='nb'); b.box(a - .01, -.38, .9, c + .01, 0, .93, 'skyl', .008, skip='n')
            for z in (1.35, 1.78, 2.2): b.box(a, -.28, z - .025, c, 0, z, 'white', .006, skip='n'); b.box(a + .03, -.27, z - .034, c - .03, -.255, z - .025, '!led', skip='t')
            cols = ('white', 'skyd', 'pink', 'ink', 'violet', 'term', 'yellow')
            for j, z in enumerate((.93, 1.35, 1.78)):
                for i, t in enumerate(('hbhshbh', 'wbshwbs', 'hshbbhs')[j]):
                    x, col = a + .165 + i * .286, cols[(i * 3 + j * 2) % 7]
                    if t == 'h': b_ = headset
                    elif t == 's': b_ = speaker
                    elif t == 'w': b_ = watch
                    else:
                        P.fill(b, x - .125, x + .125, -.15, z, bx[(i + j * 3) % 8:] + bx[:(i + j * 3) % 8], reps=(1, 2), gap=.008, rot=4, start=0); continue
                    with b.at(x, -.15, z, rz=b.rng.uniform(-7, 7)): b_(b, col)
    R.col(X0, 1.9, 0, X0 + .42, 7.55, 3.0)


def counter(b, R):
    with b.at(-.35, 5.55, 0), b.tag('柜台'):
        L = 2.05
        b.box(-L + .05, .06, 0, L - .05, .58, .09, 'dblue', skip='bt'); b.rbox(-L, .0, .09, L, .62, .93, .08, 'white', bev=0, seg=3)
        n = 21                                       # 台面前一排越来越高的信号格
        for i in range(n):
            x = -L + .12 + (2 * L - .24) * (i + .5) / n
            q = .10 + .125 * (i % 7)
            b.box(x - .062, -.022, .09, x + .062, .004, .09 + q, ('skyl', 'sky', 'sky', 'skyd', 'skyd', 'blue', 'dblue')[i % 7], .008, skip='nb')
        b.box(-L + .02, -.012, .885, L - .02, .01, .91, '!coolglow', skip='n')
        b.rbox(-L - .04, -.05, .93, L + .04, .68, .98, .10, 'white', bev=.014, seg=4)
        z = .98
        # 台面左侧的矮玻璃柜：滤镜、转接环、小镜头
        with b.at(-1.12, .28, z):
            b.box(-.68, -.22, 0, .68, .22, .03, 'white', .006); b.box(-.65, -.19, .03, .65, .19, .034, 'navy', skip='b')
            P.pane(b, -.66, .034, .66, .20, -.205, th=.003)
            for s in (-1, 1): b.face(((s * .665, s * -.2, .034), (s * .665, s * .2, .034), (s * .665, s * .2, .20), (s * .665, s * -.2, .20)), '~glass')
            b.face(((-.67, -.21, .203), (.67, -.21, .203), (.67, .21, .203), (-.67, .21, .203)), '~glass'); b.box(-.68, .2, .03, .68, .22, .205, 'chrome', .003)
            for x in (-.665, .655): b.box(x, -.215, .03, x + .01, -.205, .2, 'chrome')
            for i in range(7):
                x = -.55 + i * .183
                if i % 2 == 0:
                    with b.at(x, -.02, .034): b.lathe([(.05, 0), (.05, .012), (.042, .012), (.042, 0)], ('red', 'brass', 'green', 'violet')[i // 2], 16); b.face([(p[0], p[1], .006) for p in b.ngon(0, 0, .042, 16)], f'@lens{(1, 0, 2, 4)[i // 2]}', uv=[(.5 + p[0] / 2, .5 + p[1] / 2) for p in b.ngon(0, 0, 1, 16)])
                else:
                    with b.at(x, .06, .078, rx=-25): lens(b, (0, 0, 2)[i // 2], 16)
                    P.poly_x(b, x - .022, .044, [(-.030, .034), (.028, .034), (-.030, .061)], 'white', 'white', 'white')
        P.register(b, '@pos', '@pos_c', x=.95, y=.34, z=z); P.card_reader(b, .52, .12, z)
        with b.at(.18, .2, z, rz=-6): buddy(b)
        with b.at(1.62, .14, z): b.box(-.07, -.03, 0, .07, .04, .012, 'white', .003); b.box(-.06, -.004, .012, .06, .004, .135, 'white', skip='b', south='@scan')
        with b.at(1.66, .44, z): b.cyl(0, 0, 0, .012, .07, 'white', n=14); [b.box(-.05, -.035 + i * .02, .012, .05, -.03 + i * .02, .09, c) for i, c in enumerate(('skyl', 'term', 'yellow', 'pink'))]
    R.col(-2.45, 5.5, 0, 1.75, 6.24, 1.15)
    with b.at(-.35, 5.85, 0), b.tag('店招'):
        b.rbox(-2.35, -.42, 2.60, 2.35, .42, 3.06, .20, 'white', bev=.0, seg=4, bottom='white'); b.box(-2.2, -.436, 2.64, 2.2, -.41, 3.03, 'white', .01, skip='n'); b.box(-2.2, .41, 2.64, 2.2, .436, 3.03, 'white', .01, skip='s')
        for rz in (0, 180):                                       # 正反两面一样，店员那边也看得到店名
            with b.at(rz=rz):
                b.sheet(-1.42, 2.645, 1.42, 2.645 + 2.84 * 200 / 1500, -.4385, '@brand')
                for s in (-1, 1):
                    for i in range(5): b.box(s * 1.56 + s * i * .125 - .04, -.446, 2.68, s * 1.56 + s * i * .125 + .04, -.436, 2.72 + .06 * (4 - i), ('dblue', 'blue', 'skyd', 'sky', 'skyl')[i], .004, skip='n')
        for i in range(6): b.face([(p[0], p[1], 2.597) for p in b.ngon(-1.9 + i * .76, -.05, .075, 14)][::-1], '!bulb')
        for x in (-2.0, 2.0): b.cyl(x, 0, 3.06, H, .012, 'chrome', False, 6)


def back_wall(b, R):
    with b.at(0, D, 0), b.tag('大屏和背柜'):
        x0, x1 = -2.35, 1.65
        b.box(x0 - .06, -.10, .98, x1 + .06, 0, 3.02, 'navy', .02, skip='n'); b.sheet(x0, 1.0, x1, 3.0, -.1025, b.sub('@slides', 0, .75, 1, 1), rb=.5)
        b.box(-3.05, -.42, 0, 1.95, 0, .09, 'dblue', skip='nb'); b.box(-3.05, -.44, .09, 1.95, 0, .86, 'white', .01, skip='n'); b.box(-3.07, -.46, .86, 1.97, 0, .9, 'skyl', .01, skip='n')
        for i in range(7): x = -3.03 + i * .712; b.box(x, -.452, .12, x + .69, -.44, .83, ('white', 'skyl', 'white')[i % 3], .006, skip='n'); b.box(x + .28, -.464, .75, x + .41, -.452, .765, 'chrome', .003, skip='n')
        # 柜面：出货的手机盒、打印机、绿植
        for i, (x, n) in enumerate(((-2.7, 4), (-2.42, 3), (-1.2, 5), (1.3, 3))):
            for j in range(n):
                with b.at(x, -.22, .9 + j * .052, rz=(-3, 2, 4, -2, 1)[(i + j) % 5]): b.box(-.11, -.07, 0, .11, .07, .05, 'white', .004, skip='b', top='skyl'); b.box(-.04, -.0715, .014, .04, -.07, .036, ('blue', 'term', 'ink')[(i + j) % 3], skip='n')
        with b.at(-.3, -.23, .9): b.rbox(-.2, -.17, 0, .2, .17, .17, .03, 'lgrey', bev=.012, seg=2); b.box(-.15, -.18, .05, .15, -.165, .075, 'ink', skip='n'); b.box(-.13, -.26, .045, .13, -.17, .052, 'paper')
        P.plant(b, .62, -.22, .9, .34, 'white', .11, .065, 9)
        b.box(-3.42, -.07, 1.55, -2.52, 0, 2.18, 'white', .012, skip='n'); b.sheet(-3.40, 1.565, -2.54, 1.565 + .86 * 320 / 460, -.0725, '@plan1')
        P.frame(b, -3.72, 1.86, .42, .60, 0, '@po_sig', 'white', .025, .015); P.frame(b, -4.3, 1.86, .42, .60, 0, '@po_heal', 'white', .025, .015)
        # 员工门
        b.box(2.22, -.03, 0, 3.22, 0, 2.2, 'lgrey', .01, skip='nb'); b.box(2.28, -.055, .01, 3.16, -.03, 2.14, 'sky', .012, skip='n'); b.box(2.46, -.062, 1.25, 2.98, -.055, 1.95, 'skyl', .01, skip='n'); b.box(2.40, -.062, .14, 3.04, -.055, .5, 'steel', .008, skip='n')
        b.tube([(2.40, -.055, 1.0), (2.40, -.10, 1.0), (2.50, -.10, 1.0)], .012, 'chrome', 6)
    R.col(-3.1, D - .48, 0, 2.0, D, 3.1)


def repair(b, R):
    """维修台：顾客在西边，师傅在东边；背后一墙工具和零件抽屉。"""
    with b.at(2.75, 5.45, 0, rz=-90), b.tag('维修台'):
        L = 1.35
        b.box(-L + .04, .05, 0, L - .04, .64, .09, 'dblue', skip='bt'); b.rbox(-L, 0, .09, L, .68, .92, .06, 'white', bev=0, seg=3); b.box(-L + .06, -.014, .58, L - .06, .004, .85, 'white', .006, skip='n'); b.sheet(-.98, .59, .98, .59 + 1.96 * 92 / 700 - .005, -.0165, '@fix')
        for i in range(9): b.box(-L + .12 + i * .29, -.012, .16, -L + .32 + i * .29, .004, .50, ('skyl', 'sky')[i % 2], .006, skip='n')
        b.rbox(-L - .03, -.04, .92, L + .03, .72, .965, .07, 'birch', 'birch', bev=.012, seg=3)
        z = .965
        b.box(-L + .1, -.02, z, L - .1, .0, z + .02, 'chrome', .003); b.box(-L + .1, -.013, z + .02, L - .1, -.007, z + .24, '~glass', skip='b')
        b.box(-.70, .08, z, .22, .64, z + .006, 'blue', skip='b', top='@esd')
        # 拆开的手机：机身、屏幕、螺丝、撬棒
        with b.at(-.32, .30, z + .006, rz=8):
            b.box(-.052, -.105, 0, .052, .105, .010, 'ink', .003, skip='b', top='@inside')
        with b.at(-.18, .31, z + .006, rz=-5): b.box(-.05, -.102, 0, .05, .102, .005, 'ink', skip='b', top='slate'); b.box(-.044, -.09, .005, .044, .09, .0062, 'navy', skip='b')
        with b.at(-.045, .24, z + .006, rz=14): b.box(-.026, -.05, 0, .026, .05, .006, 'white', .002, skip='b'); b.box(-.02, .03, .005, .02, .046, .0085, 'ink', skip='b')
        with b.at(.10, .34, z + .006, rz=-20): b.box(-.05, -.102, 0, .05, .102, .010, 'pink', .003, skip='b', top='@scr7')
        for i in range(7): b.cyl(-.50 + (i % 3) * .022, .20 + (i // 3) * .022, z + .006, z + .012, .006, 'steel', n=6)
        for i, c in enumerate(('red', 'yellow', 'term')): b.tube([(-.62 + i * .03, .42, z + .015), (-.60 + i * .03, .53, z + .015)], .009, c, 6); b.tube([(-.62 + i * .03, .42, z + .015), (-.628 + i * .03, .36, z + .014)], .0035, 'steel', 4)
        with b.at(.335, .17, z, rz=-6):                            # 万用表
            b.rbox(-.044, -.080, 0, .044, .080, .030, .012, 'yellow', bev=.006, seg=2); b.box(-.034, .024, .030, .034, .068, .0315, 'ink', skip='b', top='!ledgreen'); b.cyl(0, -.018, .030, .036, .021, 'ink', n=14, bev=.002); b.box(-.002, -.018, .036, .002, .001, .0375, 'snow', skip='b')
            for s, c in ((-1, 'red'), (1, 'ink')): b.cyl(s * .024, -.062, .030, .036, .006, c, n=8); b.tube([(s * .024, -.062, .036), (s * .030, -.10, .030), (s * .055 - .03, -.125, .006), (s * .08 - .08, -.115, .006)], .003, c, 4)
        with b.at(-.46, .52, z + .006): b.lathe([(.040, 0), (.046, .010), (.043, .010), (.038, .003), (0, .003)], 'steel', 18); [b.cyl(.020 * math.cos(q * 1.26 + .3), .020 * math.sin(q * 1.26 + .3), .003, .010, .0045, ('gold', 'silver')[q % 2], n=6) for q in range(5)]
        with b.at(-.115, .52, z + .006, rz=-28): b.tube([(-.004, -.060, .004), (-.006, .0, .010), (0, .062, .006), (.006, .0, .010), (.004, -.060, .004)], .0028, 'chrome', 5)
        with b.at(.075, .56, z + .006): b.lathe([(.030, 0), (.026, .008), (.010, .014), (.010, .026)], 'red', 16, k=-1.); b.ball(0, 0, .030, .012, 'ink', 8, 5)
        with b.at(-.615, .20, z + .006, rz=12): b.box(-.018, -.014, 0, .018, .014, .007, 'gunmetal', .002, skip='b'); b.cyl(-.006, 0, .007, .012, .009, 'ink', n=12); P.disc_up(b, -.006, 0, .0125, .0065, '@lens0', 12); b.box(.018, -.005, 0, .052, .005, .0015, 'orange', skip='bw')
        # 体视显微镜
        with b.at(.58, .40, z):
            b.rbox(-.13, -.17, 0, .13, .15, .022, .03, 'white', bev=.006, seg=2); b.cyl(0, .10, .022, .40, .015, 'chrome', n=10); b.box(-.035, .02, .24, .035, .13, .31, 'ink', .008)
            b.cyl(0, -.03, .20, .34, .055, 'white', n=16, bev=.012); b.cyl(0, -.03, .155, .20, .034, 'ink', n=14, bottom=True)
            with b.at(0, -.03, .15): b.lathe([(.034, 0), (.050, 0), (.050, .016), (.034, .016)], None, 16, skins=['!led', 'white', 'white'])
            for s in (-1, 1): b.tube([(s * .028, -.01, .335), (s * .034, .045, .40)], .017, 'white', 9); b.tube([(s * .034, .045, .40), (s * .036, .062, .42)], .020, 'ink', 9)
            for s in (-1, 1): b.tube([(s * .035, .075, .275), (s * .062, .075, .275)], .018, 'ink', 9)
            with b.at(0, -.03, .022, rz=20): b.box(-.045, -.03, 0, .045, .03, .008, 'forest', skip='b'); b.box(-.02, -.015, .008, .01, .012, .012, 'ink', skip='b')
        # 放大镜台灯
        with b.at(-.92, .52, z):
            b.cyl(0, 0, 0, .03, .07, 'white', n=14, bev=.006); b.tube([(0, 0, .03), (-.03, .02, .26), (.10, -.06, .46), (.22, -.16, .40)], .009, 'lgrey', 6)
            with b.at(.27, -.20, .375, rx=0, ry=0): b.lathe([(.072, .0), (.072, .03), (.095, .03), (.095, 0)][::-1], 'white', 18); b.lathe([(.072, .0), (.095, .0)], '!led', 18); b.face([(p[0], p[1], .02) for p in b.ngon(0, 0, .072, 18)], '~glass')
        with b.at(1.02, .36, z):                                   # 焊台
            b.rbox(-.09, -.08, 0, .09, .10, .12, .02, 'dblue', bev=.008, seg=2); b.box(-.06, -.085, .06, .02, -.079, .10, '!ledgreen', skip='n'); b.ball(.052, -.082, .078, .014, 'white', 8, 4)
            with b.at(.17, .02, 0): b.cyl(0, 0, 0, .02, .045, 'steel', n=12); b.lathe([(.022, .02), (.03, .10), (.026, .10), (.020, .03), (0, .03)], 'chrome', 10); b.tube([(0, 0, .03), (.02, -.03, .20)], .008, 'orange', 6)
        with b.at(-1.18, .22, z): b.box(-.09, -.12, 0, .09, .12, .02, 'white', .004); [b.box(-.08 + (i % 2) * .085, -.11 + (i // 2) * .075, .02, -.005 + (i % 2) * .085, -.045 + (i // 2) * .075, .024, ('skyl', 'mint', 'yellowl', 'pink', 'lilacl', 'lgrey')[i], skip='b') for i in range(6)]
    R.col(2.70, 4.07, 0, 3.47, 6.83, 1.25)
    # 师傅的凳子和一墙工具
    P.stool(b, 4.15, 5.3, .60, .18, 'blue', 'chrome', n=12)
    R.colcyl(4.15, 5.3, .17, 0, .62, 8)
    with b.at(X1, 0, 0, rz=-90), b.tag('工具墙'):
        a, c = -7.3, -4.3
        b.box(a, -.34, 0, c, 0, .82, 'white', .01, skip='nb'); b.box(a - .01, -.36, .82, c + .01, 0, .86, 'birch', .01, skip='n')
        for i in range(12):
            for j in range(3): x, z = a + .03 + i * .246, .08 + j * .245; b.box(x, -.352, z, x + .23, -.34, z + .225, ('skyl', 'white', 'sky', 'white', 'mintl')[(i * 2 + j) % 5], .004, skip='n'); b.box(x + .085, -.362, z + .15, x + .145, -.352, z + .165, 'chrome', skip='n')
        b.box(a + 1.0, -.03, 1.2, c - .02, 0, 2.45, 'white', .01, skip='n'); [b.sheet(a + 1.02 + (i % 3) * 1.96 / 3, (1.22, 1.825)[i // 3], a + 1.02 + (i % 3 + 1) * 1.96 / 3, (1.825, 2.43)[i // 3], -.0315, b.sub('@peg', 0, 0, .7824, .7246), k=-.98) for i in range(6)]
        for i in range(9):                                        # 螺丝刀，长短交替
            with b.at(a + 1.16 + i * .118, -.055, 2.10, s=(1.35, 1.2, 1.35)): b.cyl(0, 0, 0, .10, .013, ('red', 'orange', 'yellow', 'term', 'skyd', 'blue', 'violet', 'pink', 'ink')[i], n=8, bev=.004); b.cyl(0, 0, -.09 - .05 * (i % 2), 0, .004, 'steel', False, 5); b.cyl(0, 0, .04, .052, .0145, 'white', False, 8)
        b.box(a + 1.09, -.075, 2.075, a + 2.18, -.03, 2.095, 'steel', .003, skip='n')
        for i, c2 in enumerate(('red', 'blue', 'orange', 'term')):        # 钳子
            with b.at(a + 2.34 + i * .165, -.05, 2.14, s=1.32):
                for s in (-1, 1): b.tube([(s * .012, s * .003, .03), (s * .034, 0, -.03), (s * .030, 0, -.13)], .010, c2, 6); b.tube([(-s * .004, s * .003, .03), (s * .010, s * .002, .09)], .009, 'steel', 5)
        for i in range(6):                                        # 撬棒、镊子
            x = a + 1.13 + i * .115; b.box(x, -.05, 1.52, x + .026, -.035, 1.84, 'steel', .003); b.box(x - .005, -.054, 1.516, x + .031, -.031, 1.62, ('ink', 'blue', 'red')[i % 3], .003)
        for i, L in enumerate((.30, .26, .22, .19, .16)):         # 扳手，从大到小
            x = a + 1.90 + i * .082; w = L * .075
            P.poly_y(b, -.045, .012, [(x - w * .5, 1.85 - L), (x + w * .5, 1.85 - L), (x + w * .5, 1.85 - w * 1.6), (x + w * 1.1, 1.85 - w), (x + w * 1.1, 1.85), (x + w * .45, 1.85), (x + w * .45, 1.85 - w * .8), (x - w * .45, 1.85 - w * .8), (x - w * .45, 1.85), (x - w * 1.1, 1.85), (x - w * 1.1, 1.85 - w), (x - w * .5, 1.85 - w * 1.6)], 'steel', 'chrome', 'steel')
        for i in range(4):                                        # 卷线、胶带
            with b.at(a + 2.36 + (i % 2) * .30, -.032, 1.79 - (i // 2) * .20, rx=90): b.lathe([(.088, 0), (.088, .05), (.040, .05), (.040, 0)], ('yellow', 'skyd', 'white', 'term')[i], 16); b.box(-.006, -.006, 0, .006, .006, .07, 'steel', skip='b')
        b.box(a + 1.06, -.055, 1.27, c - .08, -.03, 1.30, 'steel', .004, skip='n')
        for i in range(8):                                        # 一排小料盒，斜口朝外，装着螺丝和小件
            x, w, cc = a + 1.08 + i * .228, .206, ('sky', 'yellow', 'white', 'mintl', 'skyd', 'pinkl', 'white', 'sky')[i]
            P.poly_x(b, x, w, [(-.16, 1.25), (-.035, 1.25), (-.035, 1.42), (-.075, 1.42), (-.16, 1.325)], cc, cc, cc)
            b.sheet(x + .02, 1.262, x + w - .02, 1.306, -.1615, 'white'); b.box(x + .05, -.1635, 1.277, x + .05 + .03 * (1 + i % 3), -.1618, 1.291, ('blue', 'red', 'term')[i % 3], skip='n')
            for q in range(4):
                with b.at(x + .035 + q * .044, -.098, 1.396, rz=q * 40 + i * 25, rx=20): b.cyl(0, 0, -.012, .012, .012, ('gold', 'silver', 'copper', 'gunmetal')[(q + i) % 4], n=6)
        with b.at(a + .5, -.18, .86): b.rbox(-.12, -.08, 0, .12, .08, .015, .02, 'ink', bev=.004, seg=2); b.box(-.02, -.02, .015, .02, .01, .14, 'ink'); b.box(-.31, -.03, .12, .31, .0, .52, 'ink', .01); b.sheet(-.295, .135, .295, .505, -.0325, '@board')
        for i in range(6):                                        # 贴了标签的收纳盒，盖子颜色不一样
            x, h_, cc = a + 1.13 + i * .305, .105 + .035 * (i % 2), ('skyl', 'mintl', 'white', 'peach', 'pinkl', 'lilacl')[i]
            b.box(x, -.28, .86, x + .25, -.08, .86 + h_, cc, .008, skip='nbt'); b.box(x - .006, -.287, .86 + h_ - .006, x + .256, -.078, .86 + h_ + .016, ('skyd', 'term', 'lgrey', 'orange', 'red', 'violet')[i], .005, skip='n'); b.sheet(x + .062, .876, x + .188, .876 + .046, -.2815, f'@tl{i}')
    R.col(4.6, 4.26, 0, X1, 7.35, 2.6)
    # 隔断：半高书架加玻璃，挂维修价目
    with b.at(4.25, 4.12, 0), b.tag('隔断'):
        b.box(-.80, -.12, 0, .75, .12, .06, 'dblue', skip='b'); b.box(-.80, -.13, .06, .75, .13, 1.02, 'white', .012, skip='b'); b.box(-.82, -.15, 1.02, .75, .15, 1.06, 'birch', .01)
        for i in range(3): b.box(-.76 + i * .505, -.142, .12, -.28 + i * .505, -.13, .96, ('skyl', 'white', 'skyl')[i], .006, skip='n')
        b.box(-.78, -.012, 1.06, .75, .012, 2.35, '~glass', skip='bt'); b.box(-.82, -.025, 1.06, -.78, .025, 2.4, 'white', .006, skip='b'); b.box(-.782, -.023, 2.352, .75, .023, 2.398, 'white', .006, skip='we')
        b.box(-.42, -.035, 1.50, .44, -.013, 2.10, 'white', .006); b.sheet(-.41, 1.507, .43, 1.507 + .84 * 320 / 460, -.0375, '@plan2')
        with b.at(.01, 0, 0, rz=180): b.box(-.43, -.035, 1.50, .43, -.013, 2.10, 'white', .006); b.sheet(-.42, 1.507, .42, 1.507 + .84 * 320 / 460, -.0375, '@rules')
        P.plant(b, -.60, 0, 1.06, .34, 'skyl', .10, .06, 9)
    R.col(3.43, 3.97, 0, X1, 4.27, 2.45)
    # 柜台和维修台之间的小闸门
    with b.tag('柜台'):
        b.box(1.78, 6.10, .12, 2.70, 6.15, .92, 'white', .01); b.box(1.80, 6.09, .70, 2.68, 6.16, .76, 'skyd', skip='b'); b.box(1.72, 6.07, 0, 1.79, 6.18, 1.0, 'chrome', .01, skip='b')
        with b.at(2.24, 6.085, 0): P.disc(b, 0, .45, .10, 0, 'skyd', 18); b.box(-.055, -.004, .435, .055, 0, .465, 'white', skip='n')
        b.box(-3.18, 5.80, .12, -2.44, 5.85, .92, 'white', .01); b.box(-3.16, 5.79, .70, -2.46, 5.86, .76, 'skyd', skip='b'); b.box(-3.25, 5.77, 0, -3.18, 5.88, 1.0, 'chrome', .01, skip='b')
        b.box(-4.6, 5.80, 0, -3.25, 5.86, 1.0, 'white', .012, skip='b'); b.box(-4.6, 5.79, 1.0, -3.24, 5.87, 1.03, 'birch', .006)
    R.col(1.70, 6.05, 0, 2.75, 6.20, 1.1); R.col(-4.62, 5.75, 0, -2.40, 5.90, 1.1)


def waiting(b, R):
    with b.tag('等候区'):
        cx, cy, A = 2.72, 2.12, (-56, 56)
        with b.at(cx, cy, 0):
            P.rug(b, 0, 0, 2.44, None, 'skyl', edge='white', n=36); b.prism(b.ngon(0, 0, 1.06, 36), .012, .015, 'white', smooth=50); b.prism(b.ngon(0, 0, 1.0, 36), .015, .018, 'sky', smooth=50)
            P.arc_solid(b, [(1.99, .06), (1.99, .30), (1.31, .30), (1.31, .06)], 'dblue', 16, *A)
            for i in range(4):                                   # 四块坐垫、四块靠背，留细缝
                a0 = A[0] + .6 + i * 28; a1 = a0 + 26.8
                P.arc_solid(b, [(1.80, .30), (1.80, .43), (1.72, .452), (1.38, .455), (1.315, .443), (1.282, .41), (1.274, .36), (1.285, .30)], ('sky', 'skyl', 'sky', 'skyl')[i], 7, a0, a1, hard=62)
                P.arc_solid(b, [(2.02, .30), (2.055, .76), (2.045, .825), (2.005, .868), (1.95, .876), (1.90, .85), (1.868, .79), (1.80, .47), (1.80, .30)], ('skyd', 'sky', 'skyd', 'sky')[i], 7, a0, a1, hard=62)
                if i: b.lathe([(1.995, .30), (2.030, .76), (2.005, .83), (1.95, .85), (1.90, .80), (1.828, .47), (1.828, .30)], 'dblue', 1, a0 - 1.5, a0 + .3)          # 靠背之间的缝里有底板，不透后面的墙
            for a0 in (-59.6, 56.1): P.arc_solid(b, [(2.075, .0), (2.085, .56), (2.06, .625), (2.0, .655), (1.40, .655), (1.29, .635), (1.245, .58), (1.235, .50), (1.235, .0)], 'white', 2, a0, a0 + 3.5, hard=62)
            P.rtable(b, 0, 0, .30, .40, 'white', 'white', n=24)
            for i, (x, y, a) in enumerate(((-.10, .06, 14), (-.08, .08, 32))):
                with b.at(x, y, .40 + i * .008, rz=a): b.box(-.085, -.113, 0, .085, .113, .007, 'paper', skip='b', top='@mag')
            with b.at(.13, -.11, .40): P.can(b, 'skyd', .033, .11, 10)
            with b.at(.17, .10, .40): b.cyl(0, 0, 0, .045, .035, 'white', 'leafd', 12); b.ball(0, 0, .055, .034, 'leaf', 8, 5)
        for a, c in ((-28, 'yellow'), (43, 'pink')):
            with b.at(cx + 1.70 * math.cos(math.radians(a)), cy + 1.70 * math.sin(math.radians(a)), .455, rz=a - 90, rx=-16): P.cushion(b, .36, .30, .12, c)
        with b.at(X1, 0, 0, rz=-90):                               # 墙上的信号地图
            b.box(-3.42, -.05, 1.26, -1.02, 0, 2.36, 'white', .014, skip='n'); b.box(-3.39, -.056, 1.29, -1.05, -.05, 2.33, '!coolglow', skip='n'); b.sheet(-3.37, 1.31, -1.07, 2.31, -.0575, '@map')
        # 饮水机
        with b.at(2.56, .34, 0, rz=180):
            b.rbox(-.17, -.17, 0, .17, .17, 1.0, .03, 'white', bev=.012, seg=2); b.box(-.12, -.18, .62, .12, -.165, .90, 'skyl', .006, skip='n'); [b.box(s * .05 - .014, -.205, .78, s * .05 + .014, -.178, .82, c) for s, c in ((-1, 'red'), (1, 'blue'))]; b.box(-.11, -.20, .60, .11, -.16, .62, 'steel', .003)
            with b.at(0, 0, 1.0): b.lathe([(.05, 0), (.06, .03), (.115, .062), (.132, .085), (.135, .14), (.135, .29), (.125, .325), (.095, .352), (0, .36)], '~glass', 20, hard=80); b.lathe([(.046, .002), (.055, .034), (.108, .066), (.124, .088), (.127, .14), (.127, .235), (0, .235)], None, 24, skins=['cyan', 'aqua', 'aqua', 'aqua', 'aqua', 'mintl'], hard=60, k=-1.)
        P.plant(b, 4.55, 3.62, 0, 1.45, 'white', .36, .19, 18); P.plant(b, 4.55, .60, 0, 1.15, 'skyd', .34, .18, 16)
        # 取号机
        with b.at(1.78, .72, 0, rz=196):
            b.lathe([(.17, 0), (.17, .02), (.06, .04)], 'chrome', 16); b.rbox(-.06, -.05, .03, .06, .05, .98, .03, 'white', bev=0, seg=3)
            with b.at(0, -.02, 1.02, rx=-32): b.box(-.16, -.03, -.06, .16, .04, .22, 'white', .015); b.sheet(-.14, -.03, .14, .18, -.0325, '@ticket')
            b.box(-.05, -.085, .86, .05, -.045, .90, 'ink', .004); b.box(-.035, -.12, .866, .035, -.08, .869, 'paper')
        P.hang_sign(b, 2.62, 3.72, 2.52, .82, .466, '@queue', H=H, frame='navy')
    # 沙发碰撞：分段，座面和靠背分开；靠背一直垫到墙，后面钻不进去
    arc = lambda r0, r1, a0, a1: [(cx + r * math.cos(a), cy + r * math.sin(a)) for r, a in ((r0, a0), (r1, a0), (r1, a1), (r0, a1))]
    for i in range(5):
        a0, a1 = math.radians(A[0] + i * 22.4), math.radians(A[0] + (i + 1) * 22.4)
        R.colprism(arc(1.29, 1.85, a0, a1), 0, .45); R.colprism(arc(1.83, 2.62, a0, a1), 0, 1.0)
    for a0 in (-59.6, 56.1): R.colprism(arc(1.235, 2.085, math.radians(a0), math.radians(a0 + 3.5)), 0, .66)
    R.colcyl(cx, cy, .31, 0, .55, 10); R.col(2.36, .12, 0, 2.76, .58, 1.4); R.col(4.2, .12, 0, X1, .9, 1.3); R.col(4.2, 3.4, 0, X1, 3.98, 1.5); R.colcyl(1.78, .72, .17, 0, 1.2, 8)


def standee(b, R):
    """巨型手机相框，拍照用，朝东。"""
    with b.at(-4.12, 1.12, 0, rz=70), b.tag('拍照相框'):
        o, q = b.rrect(-.62, .10, .62, 2.36, .14, 4), b.rrect(-.54, .20, .54, 2.28, .09, 4)
        n = len(o)
        for s, y in ((1, -.03), (-1, .03)):
            for i in range(n):
                j = (i + 1) % n
                f = ((o[i][0], y, o[i][1]), (o[j][0], y, o[j][1]), (q[j][0], y, q[j][1]), (q[i][0], y, q[i][1]))
                b.face(f if s > 0 else f[::-1], 'ink', t=(.6,) * 4)
        for i in range(n):
            j = (i + 1) % n
            b.face(((o[i][0], .03, o[i][1]), (o[j][0], .03, o[j][1]), (o[j][0], -.03, o[j][1]), (o[i][0], -.03, o[i][1])), 'skyd', t=(.5,) * 4); b.face(((q[i][0], .03, q[i][1]), (q[j][0], .03, q[j][1]), (q[j][0], -.03, q[j][1]), (q[i][0], -.03, q[i][1]))[::-1], 'skyd', t=(.5,) * 4)
        b.box(-.70, -.24, 0, .70, .24, .12, 'skyd', .02, skip='b'); b.box(-.12, -.034, 2.235, .12, -.03, 2.265, 'black', skip='n')
        b.box(-.537, -.028, .15, .537, -.012, .62, 'white', .004, skip='bwe'); b.box(-.5385, -.024, 2.075, .5385, -.012, 2.30, 'navy', .003, skip='twe'); b.box(-.50, -.0265, 2.115, -.22, -.024, 2.165, 'term', .001, skip='n'); b.box(-.40, -.034, .33, .40, -.028, .50, 'skyd', .006, skip='n')
        for i in range(5): b.box(.24 + i * .045, -.034, 2.10, .272 + i * .045, -.02, 2.12 + .022 * i, 'term')
        P.disc(b, 0, .415, .055, -.0365, 'snow', 16); P.disc(b, 0, .415, .042, -.0385, 'red', 16)
        for x, z, r_, c in ((.565, 1.02, .052, 'hotpink'), (.59, .90, .034, 'pink'), (-.575, 1.62, .044, 'yellow')): b.ball(x, -.032, z, r_, c, 10, 6, sy=.4)
    with b.at(X0, 0, 0, rz=90), b.tag('拍照相框'): P.frame(b, 1.12, 1.62, 1.40, 1.28, 0, '@po_photo', 'white', .03, .03)
    R.col(-.70, -.24, 0, .70, .24, 2.4, rz=70, at=(-4.12, 1.12)); R.col(X0, .12, 0, -4.35, 1.95, 1.2)


def build(R):
    b = R.b
    P.shell(R, X0, X1, D, H, (2.1, 2.4), [(-4.75, -1.4, .10, 2.8), (1.4, 4.75, .10, 2.8)], '#wall', skirt='blue', skirt_h=.08, cornice='white', step=.42, sky_h=5.6, sill='chrome')
    with b.tag('门脸'):
        for x0, x1 in ((-4.75, -1.4), (1.4, 4.75)):
            P.window(b, x0, x1, .10, 2.8, 2, 'white', w=.06)
            for i in range(14):                                   # 玻璃腰部的信号格贴纸
                x = x0 + .14 + (x1 - x0 - .28) * i / 14; b.box(x, .008, 1.0, x + .11, .011, 1.02 + .022 * (i % 7), 'snow')
        b.box(-2.15, .12, 2.4, 2.15, .26, 2.62, 'white', .014); b.box(-2.15, .255, 2.44, 2.15, .262, 2.50, 'blue', skip='s')
        with b.at(0, .16, 2.92, rz=180): P.exit_sign(b, 0, 0, 0, '@exit')
        for s, nm in ((-1, 'A_door_l'), (1, 'A_door_r')):
            with b.obj(nm, (s * .53, .16, 0)):
                x0, x1 = (-1.07, 0) if s < 0 else (0, 1.07)
                f = lambda *a: b.box(*a, 'chrome', .005)
                f(x0, .14, .02, x1, .18, .10); f(x0, .14, 2.30, x1, .18, 2.40); f(x0, .14, .10, x0 + .045, .18, 2.30); f(x1 - .045, .14, .10, x1, .18, 2.30)
                P.pane(b, x0 + .045, .10, x1 - .045, 2.30, .16); P.glare_on(b, x0 + .06, .1, x1 - .06, 2.3, .16)
                for i in range(5): a = (x0 + .52 if s < 0 else x0 + .28) + i * .055; b.box(a, .151, 1.32, a + .04, .169, 1.37 + .04 * i, ('skyl', 'sky', 'skyd', 'blue', 'dblue')[i], skip='')
                xh = x1 - .12 if s < 0 else x0 + .12
                for y in (.125, .195): b.box(xh - .014, y - .01, .85, xh + .014, y + .01, 1.45, 'skyd', .005)
            R.col(x0, .13, 0, x1, .19, 2.4, 'C_' + nm)
        P.rug(b, 0, .92, 1.9, 1.0, 'blue', edge='dblue'); [b.box(-.32 + i * .14, .70, .012, -.22 + i * .14, .78 + .09 * i, .014, 'skyl', skip='b') for i in range(5)]
    with b.obj('Ceiling'), b.tag('天花板'):
        P.ceiling(b, X0, X1, D, H, 'white', .8)
        with b.at(-.35, 5.85, H):                                  # 从柜台往外一圈圈的灯带
            for i, r in enumerate((1.35, 2.35, 3.35, 4.35)):
                a = (205, 335) if i < 2 else ((208, 332) if i == 2 else (222, 312))
                P.arc_solid(b, [(r + .085, -.045), (r + .085, 0), (r - .085, 0), (r - .085, -.045)], 'white', 16 + 4 * i, *a, skins=['skyl', None, 'skyl', None]); b.lathe([(r - .085, -.045), (r + .085, -.045)], '!led', 16 + 4 * i, *a)
        for x, y in ((3.9, 5.9), (3.9, 6.9), (-3.9, 6.9)): P.troffer(b, x, y, H, 1.2, .2)
        P.ac_cassette(b, 3.55, 3.1, H); P.ceil_bits(b, H, vents=((-4.1, .9),), speakers=((-3.4, 6.2), (3.7, .8)), sprinklers=((-2.2, 1.5), (2.2, 1.4), (1.8, 7.0)), cams=((-4.6, 7.6), (1.9, .5)), smoke=((-1.0, 7.0), (2.0, 4.6)))
    with b.tag('射灯'):
        P.track_spots(b, -1.3, 1.3, 0, H, 4, 28, 90, 'white', cx=-4.05, cy=3.6)
    with b.tag('地面弧线'):
        for i, r in enumerate((1.05, 1.85, 2.65, 3.45)):
            n = 16 + 3 * i
            with b.at(0, 5.5, 0):
                for j in range(n):
                    a0, a1 = math.radians(212 + 116 * j / n), math.radians(212 + 116 * (j + 1) / n)
                    b.face([(q * math.cos(a), q * math.sin(a), .004) for q, a in ((r + .06, a0), (r + .06, a1), (r - .06, a1), (r - .06, a0))], ('skyd', 'sky', 'sky', 'skyl')[i], t=(.7,) * 4)
    lens_case(b, R); table(b, R, -2.75, 3.50, 1.0, .50, 90, 1); case_wall(b, R); counter(b, R); back_wall(b, R); repair(b, R); waiting(b, R); standee(b, R)


def layout(R):
    R.spawn('main', 0, 1.5, 0); R.door('exit', '站前商店街', 0, 0, 180, 2.1)
    R.mover('A_door_l', 'slide', (-1, 0, 0), 1.02, .7, 'near'); R.mover('A_door_r', 'slide', (1, 0, 0), 1.02, .7, 'near')
    S = R.spot
    S('counter', 'shop', '柜台', .3, 4.92, 0); S('lenses', 'look', '镜头展柜', 0, 2.42, 0); S('repair', 'talk', '维修台', 2.15, 5.3, 90); S('cases', 'look', '手机壳墙', -4.05, 3.6, 270); S('phones', 'phone', '新款手机', -1.72, 3.55, 270); S('screen', 'look', '轮播大屏', -.9, 4.6, 0)
    S('photo', 'photo', '巨型手机相框', -3.05, 1.5, 250); S('ticket', 'item', '取号机', 1.55, 1.35, 164); S('queue', 'board', '叫号屏', 2.35, 3.15, 0)
    for i, a in enumerate((-42, -14, 14, 42)): S(f'sofa_{i + 1}', 'sit', '等候沙发', 2.72 + 1.52 * math.cos(math.radians(a)), 2.12 + 1.52 * math.sin(math.radians(a)), (270 - a) % 360, .45)
    T = R.stand
    T(.45, 6.62, 180, 'stand', 'staff'); T(-1.2, 6.62, 180, 'work', 'staff'); T(3.85, 5.62, 270, 'work', 'staff'); T(-.5, 4.95, 0, 'queue', 'adult'); T(2.1, 5.8, 90, 'chat', 'elder'); T(-1.7, 2.9, 270, 'phone', 'student'); T(-1.7, 4.3, 270, 'stand', 'student'); T(-4.1, 4.5, 270, 'stand', 'student'); T(-4.1, 2.75, 270, 'stand', 'child'); T(.55, 2.4, 0, 'stand', 'student'); T(-.7, 4.4, 180, 'stand', 'adult'); T(1.0, 1.5, 100, 'phone', 'any')
    N = [(0, 0), (0, 1.35), (-1.67, 2.2), (-1.67, 4.6), (0, 4.75), (2.0, 4.72), (1.75, 2.9), (1.55, 1.55), (-3.85, 4.9), (-3.93, 3.5), (-3.55, 2.3), (-2.7, 1.72), (2.25, 3.4), (2.23, 5.5), (-2.85, 5.0), (-2.1, 4.95)]
    R.walk(N, [(0, 1, 2.0), (1, 2, 1.2), (2, 3, 1.1), (3, 4, 1.2), (4, 5, 1.4), (5, 6, 1.3), (6, 7, 1.2), (7, 1, 1.2), (3, 15, 1.0), (15, 14, 1.0), (14, 8, 1.0), (8, 9, 1.0), (9, 10, 1.0), (10, 11, 1.0), (11, 1, 1.1), (2, 11, 1.0), (6, 12, 1.0), (5, 13, .9), (1, 6, 1.0)])
    for x, y in ((-3.4, 1.6), (0, 1.6), (3.3, 1.8), (-3.4, 4.2), (0, 3.6), (0, 6.2), (3.9, 5.7), (-3.4, 6.6)): R.lamp(x, y, 3.1, '#E9F5FF', 4.4)
    R.lamp(-.35, 7.2, 2.0, '#BFE0FF', 3.4); R.lamp(0, 3.45, 1.5, '#DDF1FF', 2.0)
    R.sound(0, 4, 2.2, 9)
    for n, *a in (('镜头展柜', -1.3, 2.1, 1.3, 4.3), ('手机展示桌', -3.5, 1.9, -1.2, 5.1), ('手机壳墙', X0, 1.9, -3.6, 5.4), ('柜台', -2.5, 4.3, 1.7, 5.5), ('维修台', 1.6, 4.1, 2.8, 6.8), ('等候区', 1.8, .4, X1, 3.9)): R.area(n, *a)
    V = R.view
    V('进门', (.3, .5, 1.6), (-.25, 7, 1.45), 76); V('镜头展柜', (-.55, 1.9, 1.6), (.1, 3.6, 1.06), 62); V('柜台大屏', (1.3, 4.05, 1.6), (-.62, 7.4, 1.62), 76); V('维修台', (1.1, 4.2, 1.6), (4.0, 5.9, 1.15), 70); V('手机壳墙', (-1.35, 1.75, 1.6), (-5, 3.95, 1.45), 72)
    V('展示桌', (-1.45, 1.85, 1.6), (-3.1, 3.9, .9), 66); V('等候区', (1.4, 3.2, 1.6), (4.35, 1.6, .8), 74); V('回看门口', (.5, 5.0, 1.6), (-.4, 0, 1.35), 78); V('工具墙', (2.35, 6.35, 1.6), (5.0, 5.0, 1.35), 74); V('跟随镜头', (.2, .3, 2.35), (0, 5.5, 1.1), 70)
    V('俯视', (0, 3.5, 20), (0, 0, 0), 14.6, 'top', ('Ceiling',))


def make():
    R = Room('phone_shop', '满格通讯', 303)
    art(R)
    return R
