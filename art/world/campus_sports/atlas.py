# -*- coding: utf-8 -*-
"""图集分格表：贴图（tex.py）和建模（kit.py）共用同一份，改这里两边一起变。"""

# ---------- 调色板：每色一格竖向渐变，上亮下暗，落在 prop.png 最下面两行 ----------
PALETTE = dict(
    white='#F8F5EF', offwhite='#ECE6DA', cream='#F3EADB', grey1='#D8D6DA', grey2='#B2B5C0', grey3='#7F8494', dark='#4C4F61',
    black='#2F3142', iron='#2B3346', navy='#30477A', navy2='#4A67A0', navyd='#243459', sky='#9CC8EE', sky2='#6FAFE2', blue='#3F7FC8',
    teal='#3FA7A3', term='#3FBF7F', leaf='#74B95C', leaf2='#529A52', leafd='#2F6E52', lime='#BBDD6C', yellow='#F9D350',
    orange='#F39C4B', red='#E45B50', redd='#B63E44', pink='#F6C6D6', pink2='#EF9DB9', magenta='#DA6A9C', purple='#9A80CA',
    lav='#CBB8EC', brown='#8E5E40', wood1='#CE9A66', wood2='#B27A4D', wood3='#87593C', woodd='#5E3F34', tan='#E3C293',
    skin='#F8DAC6', gold='#E4B24C', gold2='#F6D88D', silver='#CDD4E0', steel='#9BA5B7', stone='#E0D2BC', stone2='#CAB99F',
    stoned='#AC9A84', conc='#D3CFCA', rubber='#3E414D', brick='#C8745C', terra='#D27E59', soil='#8F654B', soil2='#70503F',
    sand='#EDD9AB', paper='#FCF7EA', cloth='#FDFBF7', seatb='#73B7E8', seatw='#F1F4F8', seatp='#F4B3C7', biby='#FFDB52',
    bibb='#5199E2', bibp='#F48FB1', aqua='#8FDCE8', aquad='#58B9D2', glow='#FFF1C9', peach='#F9C9A4', mint='#BFE8CF',
    ink='#3A3452', rust='#B9785C', straw='#E8C878', hairb='#4A3A44', hairn='#2F3A58', hairg='#C9A46A', berry='#E0405A',
)
PAL_W, PAL_H = 32, 48

# ---------- build.png：横向循环的饰条，2048 像素宽；h=像素高，m=实际高度（米），w=整宽对应的米数 ----------
STRIPS = [  # 名字, 像素高, 米高, 横向米数
    ('stone', 384, 1.6, 8.0), ('stone_s', 128, 0.5, 8.0), ('plaster', 256, 2.0, 16.0), ('conc', 128, 1.0, 16.0),
    ('corr', 64, 1.0, 8.0), ('tile', 128, 0.5, 8.0), ('wdeck', 192, 0.75, 8.0), ('siding', 320, 1.6, 8.0),
    ('vboard', 192, 0.9, 8.0), ('tileroof', 128, 0.5, 8.0), ('metal', 64, 1.0, 8.0), ('rope', 32, 0.12, 4.0), ('tape', 32, 0.12, 2.0),
]

# ---------- 其它图集的格子：名字 -> (宽, 高) ----------
BOARDS = ['music', 'ai', 'astro', 'garden', 'news', 'ghost', 'run', 'soccer', 'tennis', 'basket', 'swim']
BANNERS = ['music', 'ai', 'astro', 'garden', 'news', 'ghost', 'run', 'soccer']
PLAQUES = ['music', 'ai', 'astro', 'garden', 'news', 'ghost', 'craft', 'store']
PROP = {}
for n in BOARDS: PROP['bd_' + n] = (228, 396)
for n in BANNERS: PROP['bn_' + n] = (384, 120)
for n in PLAQUES: PROP['pl_' + n] = (240, 68)
PROP.update(hang_a=(560, 128), hang_b=(400, 128), hang_c=(400, 128), menu=(300, 396), gate=(112, 480), gate2=(116, 300),
            poolsign=(300, 210), crest=(256, 256), paperpile=(120, 156), screen=(150, 100), crt=(110, 90), bracket=(256, 180),
            wind=(640, 104), backboard=(272, 164), hut=(208, 68), gd1=(208, 84), gd2=(176, 84), gd3=(120, 72), gd4=(120, 72),
            arrow_w=(256, 84), arrow_e=(256, 84), locker=(128, 128), mural_run=(300, 220), mural_ball=(300, 220), mural_hoop=(300, 220),
            mural_racket=(300, 220), mural_swim=(300, 220), rule=(200, 260), photo1=(96, 72), photo2=(96, 72), pennant=(256, 96),
            changing_m=(96, 96), changing_f=(96, 96), towel1=(96, 128), towel2=(96, 128), chalkside=(320, 200), rice=(200, 120))
for n in 'abcdef': PROP['ps_' + n] = (150, 210)
for i in range(1, 13): PROP['bib%d' % i] = (92, 104)

SIGN = dict(score=(1016, 456), canteen=(560, 150), gym=(420, 120), club=(300, 110), field=(600, 130), clock=(200, 200),
            side=(256, 100), menuboard=(512, 120), wash=(220, 84), exitm=(120, 60), vendlight=(64, 64))
WINDOW = dict(gym=(320, 384), arch=(384, 384), club_a=(250, 200), club_b=(250, 200), club_c=(250, 200), club_d=(250, 200), club_e=(250, 200),
              club_f=(250, 200), frost=(160, 120), lobby=(320, 240), kitchen=(256, 128), door=(120, 240), low=(200, 80), night=(120, 120))
# cut.png：上半是横向循环的条，下半是单格
CUT_STRIPS = [('chain', 512, 0.96, 1.92), ('net', 256, 1.0, 4.0), ('hedge', 256, 1.0, 4.0)]
CUT = dict(leaf1=(250, 250), leaf2=(250, 250), ivy=(250, 250), wist=(120, 300), tomato=(170, 300), corn=(170, 330), berry=(200, 120),
           carrot=(170, 160), tulip=(170, 200), tuft=(170, 110), petals=(250, 250), petals2=(250, 250), cabbage=(200, 200), rape=(200, 220),
           hoopnet=(170, 150), fern=(200, 160))
COURT = dict(white=(32, 32), tblue=(32, 32), tgreen=(32, 32), bbase=(32, 32), bkey=(32, 32), bring=(32, 32), rubber=(32, 32), conc=(32, 32),
             band=(32, 32), navy=(32, 32), pink=(32, 32), cream=(32, 32), pooldeck=(32, 32), poolin=(32, 32), poolline=(32, 32),
             gravel=(32, 32), yellow=(32, 32), brick=(32, 32), lane=(32, 32), trackd=(32, 32), sky=(32, 32), sand=(500, 208), soil=(256, 128), dirt=(256, 256))

SIZES = dict(prop=(2048, 2048), sign=(1024, 1024), window=(1024, 1024), cut=(1024, 2048), court=(512, 1024))


def pack(cells, W, y0, y1, pad=6):
    """天际线装箱（从高到低，放在能放下的最低处），返回 名字 -> (x, y, w, h)，像素，原点左上。"""
    sky, out = [(0, y0, W)], {}                      # 每段：起点 x、当前高度、宽
    for n, (w, h) in sorted(cells.items(), key=lambda t: (-t[1][1], -t[1][0], t[0])):
        w2, h2, best = w + pad, h + pad, None
        for i in range(len(sky)):
            x, top, need = sky[i][0], 0, w2
            if x + w2 > W:
                break
            for j in range(i, len(sky)):
                top = max(top, sky[j][1])
                need -= sky[j][2]
                if need <= 0:
                    break
            if best is None or (top, x) < best[:2]:
                best = (top, x)
        top, x = best
        if top + h2 > y1 + pad:
            raise ValueError('图集放不下 %s（到 %d，上限 %d）' % (n, top + h, y1))
        out[n] = (x + pad // 2, top + pad // 2, w, h)
        new = []
        for sx, sy, sw in sky:
            l, r = max(sx, x), min(sx + sw, x + w2)
            if l >= r:
                new.append((sx, sy, sw))
                continue
            if sx < x:
                new.append((sx, sy, x - sx))
            if sx + sw > x + w2:
                new.append((x + w2, sy, sx + sw - x - w2))
        new.append((x, top + h2, w2))
        sky = []
        for t in sorted(new):
            if sky and sky[-1][1] == t[1]:
                sky[-1] = (sky[-1][0], t[1], sky[-1][2] + t[2])
            else:
                sky.append(t)
    return out


PAL_ROWS = 2
PAL_Y = 2048 - PAL_H * PAL_ROWS
RECT = {
    'prop': pack(PROP, 2048, 0, PAL_Y - 8),
    'sign': pack(SIGN, 1024, 0, 1024),
    'window': pack(WINDOW, 1024, 0, 1024),
    'cut': pack(CUT, 1024, 1024, 2048),
    'court': pack(COURT, 512, 0, 1024),
}


def uv(sheet, name, inset=1.0):
    """返回 (u0, v0, u1, v1)，v 朝上。"""
    W, H = SIZES[sheet]
    x, y, w, h = RECT[sheet][name]
    return ((x + inset) / W, 1 - (y + h - inset) / H, (x + w - inset) / W, 1 - (y + inset) / H)


PAL = {}
for i, n in enumerate(PALETTE):
    c, r = i % 64, i // 64
    y = PAL_Y + r * PAL_H
    PAL[n] = ((c * PAL_W + PAL_W / 2) / 2048, 1 - (y + PAL_H - 8) / 2048, 1 - (y + 8) / 2048)

STRIP, _y = {}, 0
for n, px, m, w in STRIPS:
    STRIP[n] = dict(y=_y, px=px, h=m, w=w, v0=1 - (_y + px - 1.5) / 2048, v1=1 - (_y + 1.5) / 2048)
    _y += px
assert _y == 2048, _y
CSTRIP, _y = {}, 0
for n, px, m, w in CUT_STRIPS:
    CSTRIP[n] = dict(y=_y, px=px, h=m, w=w, v0=1 - (_y + px - 1.0) / 2048, v1=1 - (_y + 1.0) / 2048)
    _y += px
assert _y == 1024, _y
