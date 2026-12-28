"""除招牌以外的贴图，以及把所有贴图拼成图集、登记 UV。
墙面和地面是横向循环的条带（宽 8 米、每米 256 像素），其余是图集。全部手绘平涂，不用照片和噪点。"""
import io, json, math
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np
from PIL import Image
import signs as S
from draw import C, Atlas, mix, rgb, spline

PPM = 256  # 条带贴图每米像素
SIZE = 2048

PALETTE = dict(
    white='#FBFAF6', ivory='#F6EDDC', cream='#F4E4C8', sand='#E3CDA8', peach='#F6D2BC', coral='#EE7F6E', sakura='#F6C6D6', rose='#E68AA6',
    lavender='#CDBCEB', violet='#8E74C8', silver='#DCE1EC', sky='#9CC8EE', blue='#4F8FD6', navy='#2A3A66', teal='#2FA09B', mint='#BDE5D3',
    green='#1E9E62', leaf='#6FB25F', deepgreen='#2E5A4E', olive='#93A05C', yellow='#FFD34E', orange='#F58A1F', brick='#C0614A', red='#E2473F',
    brown='#8A5A3A', wood='#B98352', darkwood='#5A3D31', charcoal='#3C4152', black='#23252F', gray1='#E6E9EE', gray2='#BCC4D0', gray3='#8791A3',
    gold='#E2B455', brass='#C99A44', iron='#5C6577', steel='#A9B5C6', concrete='#C8C8CF', roofgreen='#8FA99C', roofgray='#AEB6C2', roofblue='#7D92B4', roofred='#CC8E7A',
    terracotta='#CC7A5C', soil='#7A5A48', turf='#8DBE6C', magenta='#E6328F', cyan='#27C4D6', night='#1B1838', skin='#F1CDB4', plum='#5B3A66')
PLASTER = dict(cream='#F8EBD2', white='#FAF7F0', ivory='#F3E9D9', bluegray='#D3DEEA', sky='#BEDCF1', mint='#CFE9DD', pink='#F8D9DF', lavender='#DCD0F1',
               yellow='#FBE3A4', peach='#F8D8C2', sand='#E6D6BB', gray='#D9DCE3', slate='#8C9AB3', navy='#33406B', brick='#CF8468', plum='#5A4080', green='#A9C9B0', black='#2C2A3C')
LAMP = dict(warm='#FFDFA0', white='#FFF7E8', cool='#DFF2FF', magenta='#FF4FB4', cyan='#3FE9F6', pink='#FF9CC6', green='#72F0AE', yellow='#FFE45C',
            orange='#FFA552', red='#FF5F55', blue='#6AA6FF', violet='#B98BFF', sakura='#FFC9DC', amber='#FFC46B', lime='#C8F03C', ice='#B6F1FF')


def rng(seed):
    return np.random.default_rng(seed)


# ———————————————————————————— 墙面条带 ————————————————————————————
def _courses(c, bw, bh, tints, joint, r, gap=2, shift=.5, hi=.16, lo=.10):
    """砖或面砖：横向接得上，竖向也接得上。"""
    c.rect(0, 0, c.w, c.h, joint)
    for j in range(round(c.h / bh)):
        off = (j % 2) * shift * bw
        for i in range(-1, round(c.w / bw) + 1):
            col = tints[r.integers(len(tints))] if 0 <= i < round(c.w / bw) - (1 if off else 0) else tints[0]
            x, y = i * bw + off, j * bh
            c.rect(x + gap / 2, y + gap / 2, x + bw - gap / 2, y + bh - gap / 2, col)
            c.rect(x + gap / 2, y + gap / 2, x + bw - gap / 2, y + gap / 2 + bh * .12, mix(col, '#FFFFFF', hi))
            c.rect(x + gap / 2, y + bh - gap / 2 - bh * .10, x + bw - gap / 2, y + bh - gap / 2, mix(col, '#6A4F78', lo))
    return c


def _planks(c, tints, dark, r, w0=30, w1=54):
    x = 0
    while x < c.w:
        w = min(int(r.integers(w0, w1)), c.w - x)
        if c.w - x - w < w0:
            w = c.w - x
        col = tints[r.integers(len(tints))]
        c.rect(x, 0, x + w, c.h, col)
        c.rect(x, 0, x + 2, c.h, mix(col, '#FFFFFF', .22))
        c.rect(x + w - 2.5, 0, x + w, c.h, dark)
        for _ in range(3):
            gx, gy, gl = x + r.uniform(6, w - 6), r.uniform(0, c.h * .6), r.uniform(30, 90)
            c.line([(gx, gy), (gx + r.uniform(-1.5, 1.5), gy + gl)], mix(col, dark, .45), 1.2, a=.6)
        x += w
    return c


def _ribs(c, light, mid, dark, step=16):
    c.rect(0, 0, c.w, c.h, mid)
    for x in range(0, c.w, step):
        c.rect(x, 0, x + step * .4, c.h, light)
        c.rect(x + step * .75, 0, x + step, c.h, dark)
    return c


def wall_strips():
    out = {}
    c = lambda h, s: (C(SIZE, h, ss=2), rng(s))
    k, r = c(192, 11); out['brick'] = (_courses(k, 64, 24, ['#CB7A60', '#C5705A', '#D1856A', '#C06850', '#CE7F62'], '#EBD3C2', r), True)
    k, r = c(192, 12); out['brickdark'] = (_courses(k, 64, 24, ['#7C5550', '#744D4A', '#85605A', '#6C4644', '#80594F'], '#A88C84', r, hi=.12), True)
    k, r = c(192, 13); out['tile'] = (_courses(k, 64, 32, ['#F4F1EA', '#F8F5EF', '#EFEBE2', '#F6F2EA'], '#D8D3CE', r), True)
    k, r = c(192, 14); out['tilesand'] = (_courses(k, 64, 32, ['#E6CFAC', '#EBD7B8', '#E0C69F', '#E9D2B0'], '#C9B08C', r), True)
    k, r = c(192, 15); out['tileblue'] = (_courses(k, 64, 32, ['#A9C3DA', '#B4CCE0', '#9DBAD3', '#AEC7DD'], '#D9E5EF', r), True)
    k, r = c(192, 16); out['tileteal'] = (_courses(k, 32, 32, ['#4FA296', '#5AAC9F', '#46968B', '#63B3A6', '#4FA296'], '#D6E8E0', r, shift=0, hi=.3), True)
    k, r = c(176, 17); out['wooddark'] = (_planks(k, ['#5C4034', '#654739', '#543A2F', '#604337'], '#3A2721', r), False)
    k, r = c(176, 18); out['woodlight'] = (_planks(k, ['#D0A06C', '#C99763', '#D6A976', '#CC9C68'], '#96683F', r), False)
    k, r = c(96, 19); out['ribgray'] = (_ribs(k, '#E1E7EE', '#CBD4DF', '#A9B5C6'), False)
    k, r = c(96, 20); out['ribbeige'] = (_ribs(k, '#F2E8D6', '#E3D5BC', '#C7B597'), False)
    k, r = c(160, 21)
    _courses(k, 128, 80, ['#C6C3CB', '#CECBD2', '#BDBAC4', '#C9C6CE'], '#A29EAC', r, gap=3)
    for _ in range(150):
        k.ell(r.uniform(4, SIZE - 4), r.uniform(4, 156), r.uniform(1, 2.2), mix('#C6C3CB', '#8D88A0', .4), a=.5)
    out['stone'] = (k, True)
    k, r = c(96, 22)
    for j in range(4):
        y = j * 24
        k.rect(0, y, SIZE, y + 24, '#C6D0DC').rect(0, y, SIZE, y + 5, '#E4EAF1').rect(0, y + 18, SIZE, y + 24, '#A3AFC2')
    out['shutter'] = (k, True)
    return out


# ———————————————————————————— 地面条带 ————————————————————————————
def ground_strips():
    out = {}
    # 主街中线：樱花圆章和菱形边
    k, r = C(SIZE, 384, '#F1E6DA', ss=2), rng(31)
    for i in range(16):
        for j in range(3):
            k.rect(i * 128 + 1.5, j * 128 + 1.5, i * 128 + 126.5, j * 128 + 126.5, ('#F3E9DE', '#EFE2D4', '#F5EDE4')[r.integers(3)])
    for j in (0, 1):
        y = 16 if j == 0 else 368
        k.rect(0, y - 16, SIZE, y + 16, '#D79AA6')
        for i in range(64):
            k.poly([(i * 32 + 16, y - 11), (i * 32 + 28, y), (i * 32 + 16, y + 11), (i * 32 + 4, y)], '#F6DDE0')
    for i in range(4):
        x = 256 + i * 512
        k.ell(x, 192, 146, '#8C97AE').ell(x, 192, 138, '#FBF2EA').ell(x, 192, 122, '#EDBBC5')
        S.petal5(k, x, 192, 104, '#FBEDEF', '#D77F93')
        for dx in (-256,):
            k.poly([(x + dx, 132), (x + dx + 62, 192), (x + dx, 252), (x + dx - 62, 192)], '#8C97AE')
            k.poly([(x + dx, 146), (x + dx + 48, 192), (x + dx, 238), (x + dx - 48, 192)], '#F6DDE0')
            if x + dx == 0:
                k.poly([(SIZE, 132), (SIZE + 62, 192), (SIZE, 252), (SIZE - 62, 192)], '#8C97AE')
                k.poly([(SIZE, 146), (SIZE + 48, 192), (SIZE, 238), (SIZE - 48, 192)], '#F6DDE0')
    out['center'] = (k, False)
    k, r = C(SIZE, 256, ss=2), rng(32)
    out['field'] = (_courses(k, 128, 64, ['#EADBCB', '#E5D3C2', '#EEE1D3', '#E9D6C8', '#E8CFC4'], '#CFBDB0', r, gap=2.4, hi=.10, lo=.06), True)
    k, r = C(SIZE, 48, ss=2), rng(33)
    out['border'] = (_courses(k, 128, 48, ['#8F9AB1', '#97A1B7', '#8792AA'], '#6F7A93', r, gap=2.4, shift=0), False)
    k = C(SIZE, 96, '#D9A93A', ss=2)
    for i in range(21):
        x = i * SIZE / 21
        k.rect(x + 1.5, 2, x + SIZE / 21 - 1.5, 94, '#F2C84B')
        for b in range(4):
            k.rect(x + 8, 11 + b * 21, x + SIZE / 21 - 8, 22 + b * 21, '#FBE08A', r=5)
            k.rect(x + 8, 20 + b * 21, x + SIZE / 21 - 8, 23 + b * 21, '#CF9E30', r=1)
    out['tactile'] = (k, False)
    k = C(SIZE, 80, '#B7BBC6', ss=2)
    k.rect(0, 14, SIZE, 66, '#7E889C').rect(0, 14, SIZE, 18, '#5D667B')
    for i in range(128):
        k.rect(i * 16 + 4, 20, i * 16 + 11, 62, '#3F475C', r=2.5)
    for i in range(16):
        k.rect(i * 128, 0, i * 128 + 2, 80, '#9298A8')
    out['drain'] = (k, False)
    k, r = C(SIZE, 208, ss=2), rng(34)
    out['apron'] = (_courses(k, 128, 104, ['#DEDCE0', '#E4E2E5', '#D8D6DC', '#E1DFE3'], '#BDBBC6', r, gap=2.6, hi=.18, lo=.06), False)
    k, r = C(SIZE, 256, ss=2), rng(35)
    out['fieldb'] = (_courses(k, 128, 64, ['#C9D0DB', '#D1D7E0', '#C1C9D5', '#CDD4DE', '#DDD9D4'], '#A8B1C0', r, gap=2.4, hi=.12, lo=.06), True)
    k, r = C(SIZE, 320, '#BFBDC6', ss=2), rng(36)
    for i in range(8):
        k.rect(i * 256 + 2, 2, i * 256 + 254, 318, ('#C3C1CA', '#BBB9C3', '#C8C6CE')[i % 3])
        k.rect(i * 256 + 2, 2, i * 256 + 254, 7, '#D6D4DB')
    for x, y, w, h in ((330, 70, 150, 90), (1180, 160, 190, 80), (1720, 40, 120, 110)):
        k.rect(x, y, x + w, y + h, '#AEACB8', r=10).ring(x, y, x + w, y + h, '#9F9DAC', 2, r=10)
    for i in range(26):
        x = r.uniform(0, SIZE)
        k.ell(x, 316, r.uniform(14, 40), '#9DB58A', ry=r.uniform(5, 13), a=.75)
    out['alley'] = (k, False)
    k, r = C(SIZE, 256, ss=2), rng(37)
    _courses(k, 128, 128, ['#F0CFD3', '#F6E4DC', '#EFC6CC', '#F7E9E1'], '#CFA9AE', r, gap=2.6, hi=.14, lo=.05)
    out['ring'] = (k, True)
    return out


def stack_strips(strips, size=SIZE):
    """条带从上往下排，上下各留 4 像素；竖向能循环的用循环补边。"""
    sheet, table, y = np.zeros((size, SIZE, 3), np.uint8), {}, 0
    for key, (cv, periodic) in strips.items():
        im = np.asarray(cv.done())
        h = im.shape[0]
        block = np.pad(im, ((4, 4), (0, 0), (0, 0)), 'wrap' if periodic else 'edge')
        assert y + h + 8 <= size, f'条带超高 {key} {y + h + 8}'
        sheet[y:y + h + 8] = block
        table[key] = dict(v=[1 - (y + 4 + h - .5) / size, 1 - (y + 4 + .5) / size], h=h / PPM, periodic=periodic)
        y += h + 8
    sheet[y:] = sheet[y - 1]
    return Image.fromarray(sheet), table


# ———————————————————————————— 细节件 ————————————————————————————
def swatch(col, w=40, h=40):
    c = C(w, h, col, ss=1)
    c.grad(0, 0, w, h, mix(col, '#FFFFFF', .14), mix(col, '#7A66A0', .12))
    c.rect(0, 0, w, 2, mix(col, '#FFFFFF', .34))
    return c.done()


def plaster(col, seed):
    c = C(112, 208, col, ss=1)
    c.grad(0, 0, 112, 208, mix(col, '#FFFFFF', .10), mix(col, '#8A78B0', .10))
    return c.wash(rng(seed), .022, 5).done()


def details():
    out = {}

    def new(key, w, h, bg='#FFFFFF', ss=3):
        c = C(w, h, bg, ss)
        out[key] = c
        return c
    c = new('ac_front', 200, 144, '#EEF1F5')
    c.rect(0, 0, 200, 8, '#FFFFFF').rect(0, 134, 200, 144, '#C2CAD6')
    c.rect(8, 14, 136, 132, '#DDE3EA', r=8).ell(72, 73, 54, '#5F6B80').ell(72, 73, 49, '#434D62')
    for i in range(7):
        t = i / 7 * math.tau
        c.poly([(72, 73), (72 + 46 * math.cos(t), 73 + 46 * math.sin(t)), (72 + 46 * math.cos(t + .55), 73 + 46 * math.sin(t + .55))], '#8894A8')
    c.ell(72, 73, 13, '#C2CAD6')
    for rr in (22, 34, 46):
        c.ell(72, 73, rr, '#DDE3EA', w=2)
    for i in range(7):
        c.rect(146, 20 + i * 14, 192, 27 + i * 14, '#B9C2CF', r=2)
    c.rect(150, 118, 188, 128, '#9CC8EE', r=2)
    c = new('ac_side', 64, 144, '#E4E8EE')
    c.rect(0, 0, 64, 8, '#FFFFFF')
    for i in range(12):
        c.rect(8, 18 + i * 9, 56, 22 + i * 9, '#B4BDCB')
    c = new('meter', 76, 104, '#C9D0DA')
    c.rect(4, 4, 72, 100, '#E9EDF2', r=10).ell(38, 40, 27, '#8E99AC').ell(38, 40, 23, '#F7FBFF').rect(24, 32, 52, 42, '#2A2D3A').rect(20, 74, 56, 88, '#B9C2CF', r=3)
    c.text('0426', 38, 37, 9, 'heib', '#FFFFFF')
    c = new('elecbox', 104, 136, '#C3CBD6')
    c.rect(4, 4, 100, 132, '#D9DFE7', r=5).rect(50, 8, 53, 128, '#A9B3C2').rect(58, 56, 66, 78, '#5C6577', r=3)
    c.poly([(26, 28), (42, 56), (10, 56)], '#FFD34E').text('!', 26, 47, 17, 'hei', '#2A2D3A')
    c = new('louver', 128, 96, '#8E99AC')
    c.rect(4, 4, 124, 92, '#6B768B')
    for i in range(8):
        c.rect(4, 7 + i * 11, 124, 14 + i * 11, '#B9C3D1')
    c = new('grate', 96, 96, '#5C6577')
    for i in range(6):
        for j in range(6):
            c.rect(5 + i * 15, 5 + j * 15, 15 + i * 15, 15 + j * 15, '#2E3547', r=2)
    for key, a, b in (('door_steel', '#8FA3BC', '#7489A6'), ('door_green', '#6E9C88', '#56826F'), ('door_red', '#C47A66', '#A85F4E')):
        c = new(key, 144, 320, a)
        c.rect(0, 0, 144, 8, mix(a, '#FFFFFF', .4)).ring(12, 14, 132, 306, b, 3, r=3)
        c.rect(42, 48, 102, 118, '#DDEAF3', r=4).poly([(48, 112), (72, 54), (86, 54), (62, 112)], '#FFFFFF')
        c.rect(12, 280, 132, 306, mix(b, '#C9D0DA', .5)).ell(118, 172, 7, '#E3E8EE').rect(100, 169, 120, 175, '#E3E8EE', r=3)
        if key == 'door_steel':
            c.text('员工专用', 72, 142, 19, 'heib', '#FFFFFF')
        elif key == 'door_red':
            c.text('闲人免进', 72, 142, 19, 'heib', '#FFF1CE')
        else:
            c.text('垃圾请分类', 72, 142, 17, 'heib', '#FFFFFF')
    c = new('door_wood', 144, 320, '#5C4034')
    c.rect(0, 0, 144, 6, '#8A6A58')
    c.rect(18, 22, 126, 196, '#3A2721', r=3).rect(24, 28, 120, 190, '#F6E3B6', r=2)
    c.rect(70, 28, 74, 190, '#5C4034').rect(24, 106, 120, 110, '#5C4034')
    c.poly([(30, 100), (52, 32), (64, 32), (42, 100)], '#FFFFFF', .6)
    c.ring(20, 216, 124, 300, '#3A2721', 3, r=3).ring(26, 222, 118, 294, '#7A5A48', 2, r=2)
    c = new('crate', 104, 64, '#F2B632')
    c.rect(0, 0, 104, 7, '#FFD67A').rect(0, 57, 104, 64, '#C98C1C')
    for i in range(4):
        c.rect(7 + i * 24, 14, 25 + i * 24, 26, '#B87C14', r=3).rect(7 + i * 24, 44, 25 + i * 24, 53, '#B87C14', r=3)
    c.text('麦香', 52, 35, 16, 'heib', '#8A2A1A')
    c = new('crate_red', 104, 64, '#D8483E')
    c.rect(0, 0, 104, 7, '#F08478').rect(0, 57, 104, 64, '#A5332B')
    for i in range(4):
        c.rect(7 + i * 24, 14, 25 + i * 24, 26, '#96291F', r=3).rect(7 + i * 24, 44, 25 + i * 24, 53, '#96291F', r=3)
    c.text('汽水', 52, 35, 16, 'heib', '#FFFFFF')
    c = new('carton', 88, 72, '#D9B07C')
    c.rect(0, 0, 88, 5, '#EBCB9F').rect(36, 0, 52, 72, '#EAD9B8').rect(10, 44, 30, 60, '#B98A56', a=.7)
    c.text('轻放', 68, 54, 13, 'heib', '#8A5A38')
    c = new('tankpanel', 104, 104, '#E2E8EE')
    c.rect(0, 0, 104, 3, '#FFFFFF').rect(0, 100, 104, 104, '#B4BECB').rect(0, 0, 3, 104, '#C8D0DB').rect(101, 0, 104, 104, '#B4BECB')
    c.poly([(16, 12), (52, 48), (88, 12), (92, 16), (56, 52), (92, 88), (88, 92), (52, 56), (16, 92), (12, 88), (48, 52), (12, 16)], '#CDD6E0')
    c = new('rooftile', 160, 112, '#47577C')
    for j in range(4):
        for i in range(-1, 9):
            x, y = i * 20 + (j % 2) * 10, j * 28
            c.rect(x + 1, y, x + 19, y + 27, '#51638C', r=2).ell(x + 10, y + 21, 9, '#5F739F', ry=7).rect(x + 1, y, x + 19, y + 4, '#3A486A')
    c = new('solar', 136, 88, '#2B4C86')
    for i in range(6):
        for j in range(4):
            c.rect(3 + i * 22, 3 + j * 21, 23 + i * 22, 22 + j * 21, '#355CA0').line([(5 + i * 22, 20 + j * 21), (18 + i * 22, 5 + j * 21)], '#5A86C8', 2, a=.7)
    c = new('deck', 160, 96, '#C99763')
    for i in range(6):
        c.rect(0, i * 16, 160, i * 16 + 14.5, ('#CE9E6B', '#C48F5B', '#D3A776')[i % 3]).rect(0, i * 16, 160, i * 16 + 2, '#E4C096').rect(0, i * 16 + 14.5, 160, i * 16 + 16, '#8A5F3A')
    c = new('checker', 96, 96, '#2A2350')
    for i in range(4):
        for j in range(4):
            if (i + j) % 2:
                c.rect(i * 24, j * 24, i * 24 + 24, j * 24 + 24, '#E6328F' if (i * 3 + j) % 4 else '#27C4D6')
    c = new('floortile', 96, 96, '#F2F1EC')
    for i in range(3):
        for j in range(3):
            c.rect(i * 32 + 1, j * 32 + 1, i * 32 + 31, j * 32 + 31, '#FAF8F2' if (i + j) % 2 else '#EAE7E0')
    c = new('floorwood', 128, 96, '#B98352')
    for i in range(6):
        c.rect(0, i * 16, 128, i * 16 + 15, ('#BE8958', '#B27C4B', '#C49262')[i % 3])
    c = new('mat_cache', 136, 68, '#1E9E62')
    c.ring(5, 5, 131, 63, '#9FE0BF', 3, r=4).text('欢迎光临', 68, 34, 25, 'heib', '#FFFFFF')
    c = new('mat_brown', 136, 68, '#8A5A3A')
    c.ring(5, 5, 131, 63, '#D9B77C', 3, r=4).text('WELCOME', 68, 34, 21, 'songm', '#F4E3C1')
    c = new('manhole', 128, 128, '#7F889B')
    c.ell(64, 64, 64, '#6B748A').ell(64, 64, 57, '#8E97AA')
    for i in range(24):
        t = i / 24 * math.tau
        c.rect(64 + 49 * math.cos(t) - 3, 64 + 49 * math.sin(t) - 3, 64 + 49 * math.cos(t) + 3, 64 + 49 * math.sin(t) + 3, '#6B748A')
    c.ell(64, 64, 41, '#6B748A').ell(64, 64, 38, '#9BA4B6')
    S.petal5(c, 64, 64, 31, '#6B748A', '#9BA4B6')
    c = new('stagetop', 192, 96, '#4A3A6A')
    for i in range(6):
        c.rect(0, i * 16, 192, i * 16 + 15, ('#54437A', '#4B3B6E', '#5C4A84')[i % 3])
    c.ring(5, 5, 187, 91, '#FFE14D', 3, r=2)
    # 露天书箱、唱片箱里的一排东西（不发光）
    r = rng(51)
    c = new('spines', 256, 56, '#3A2A24')
    x = 1
    while x < 254:
        w, h = int(r.integers(7, 15)), r.uniform(40, 54)
        col = ('#C4553F', '#3D6EA8', '#E3B552', '#4F8A6A', '#F1E3C8', '#8E74C8', '#E68AA6', '#2A3A66', '#D98A4A')[r.integers(9)]
        c.rect(x, 56 - h, min(x + w - 1, 255), 56, col).rect(x + 2, 62 - h, min(x + w - 3, 254), 65 - h, mix(col, '#FFFFFF', .6))
        x += w
    c = new('sleeves', 256, 56, '#2A2230')
    x = 1
    while x < 254:
        w, h = int(r.integers(5, 9)), r.uniform(44, 54)
        c.rect(x, 56 - h, min(x + w - .6, 255), 56, ('#E9583E', '#F39A3C', '#F6CF5B', '#F4F0E8', '#3FA39A', '#4F6DB8', '#E68AA6', '#1D1A22')[r.integers(8)])
        x += w
    c = new('pricetags', 256, 24, '#FFFFFF')
    for i in range(8):
        c.rect(i * 32 + 2, 2, i * 32 + 30, 22, ('#FFE14D', '#FFFFFF', '#FFD0DC')[i % 3], r=2).text(str((9, 15, 28, 6, 39, 12, 19, 8)[i]), i * 32 + 16, 12, 14, 'fredoka', '#D8352E')
    c = new('keypad', 48, 64, '#4A5264')
    c.rect(6, 6, 42, 20, '#9FF2D0', r=2)
    for i in range(3):
        for j in range(3):
            c.rect(8 + i * 12, 26 + j * 12, 16 + i * 12, 34 + j * 12, '#DDE3EA', r=2)
    c = new('corkboard', 192, 128, '#C99763')
    c.ring(0, 0, 192, 128, '#8A5A3A', 7)
    for x, y, w, h, col in ((16, 16, 44, 56, '#FFFFFF'), (68, 14, 50, 38, '#FFE9A8'), (126, 18, 48, 62, '#DDF0FC'), (70, 60, 46, 54, '#FBD3E3'), (18, 80, 42, 32, '#DDF6EE'), (128, 88, 44, 28, '#FFFFFF')):
        c.rect(x, y, x + w, y + h, col)
        for j in range(int(h // 9) - 1):
            c.rect(x + 5, y + 9 + j * 9, x + w - 5 - (j * 7) % 13, y + 12 + j * 9, '#8791A3', a=.7)
        c.ell(x + w / 2, y + 3, 3, '#E2473F')
    return {k: v.done() for k, v in out.items()}


# ———————————————————————————— 窗 ————————————————————————————
def _pane(c, r, top='#7FAFD6', bottom='#CFE7F4'):
    c.grad(0, 0, c.w, c.h, top, bottom)


def _curtain(c, x0, x1, col, y1=None):
    y1 = y1 or c.h
    n = max(3, round((x1 - x0) / 9))
    for i in range(n):
        a, b = x0 + (x1 - x0) * i / n, x0 + (x1 - x0) * (i + 1) / n
        c.rect(a, 0, b, y1, mix(col, '#FFFFFF', .22) if i % 2 == 0 else mix(col, '#9A86B8', .16))


def _shine(c, a=.34):
    w, h = c.w, c.h
    c.poly([(w * .10, h), (w * .42, 0), (w * .54, 0), (w * .22, h)], '#FFFFFF', a)
    c.poly([(w * .27, h), (w * .59, 0), (w * .63, 0), (w * .31, h)], '#FFFFFF', a * .8)


def _mullion(c, col, dark, cross=False):
    w, h = c.w, c.h
    c.rect(w / 2 - 6, 0, w / 2 + 6, h, col).rect(w / 2 + 3, 0, w / 2 + 6, h, dark)
    if cross:
        c.rect(0, h * .30, w, h * .30 + 8, col).rect(0, h * .30 + 5, w, h * .30 + 8, dark)


def windows():
    out = {}
    white, whited = '#FBFAF6', '#C6CBDA'
    dark, darkd = '#4A4456', '#2F2B3D'
    brown, brownd = '#6A4A3A', '#452E25'

    def new(key, fn, w=240, h=196, bar=(white, whited), shine=.34, cross=False):
        c = C(w, h, ss=2)
        _pane(c, None)
        fn(c)
        _shine(c, shine)
        if bar:
            _mullion(c, *bar, cross=cross)
        out[key] = c.done()
    curt = lambda col, w=.24: (lambda c: (_curtain(c, 0, c.w * w, col), _curtain(c, c.w * (1 - w), c.w, col)))
    new('cream', lambda c: (c.grad(0, 0, c.w, c.h, '#8DB7D8', '#F3E7CC'), curt('#F6E3BE')(c)))
    new('pink', lambda c: (c.grad(0, 0, c.w, c.h, '#93B9DB', '#F6DDE0'), curt('#F3B9C8')(c)))
    new('sheer', lambda c: (_curtain(c, 0, c.w, '#F4EEE2'), c.grad(0, 0, c.w, c.h, '#A9C9E4', '#F8EFD8', a=.45)))
    new('mint', lambda c: (curt('#A9D9C6', .3)(c), c.ell(c.w * .5, 26, 17, '#FFF3CE'), c.rect(c.w * .5 - 1, 0, c.w * .5 + 1, 12, '#6B748A')), bar=(dark, darkd))

    def blinds(c):
        c.rect(0, 0, c.w, c.h, '#7E97B5')
        for i in range(17):
            c.rect(0, i * 12, c.w, i * 12 + 8.5, '#EFEDE6').rect(0, i * 12 + 6.5, c.w, i * 12 + 8.5, '#C9CEDC')
    new('blinds', blinds, bar=(dark, darkd))

    def plants(c):
        c.grad(0, 0, c.w, c.h, '#8DB7D8', '#E2F0EA')
        for x, s, col in ((28, 1.0, '#5FA05A'), (66, .8, '#7DBB6A'), (170, 1.1, '#4F8F52'), (206, .75, '#8CC47A')):
            for i in range(7):
                t = math.radians(-160 + i * 23)
                c.line([(x, 168), (x + 30 * s * math.cos(t), 160 + 44 * s * math.sin(t))], col, 7)
            c.poly([(x - 14 * s, 168), (x + 14 * s, 168), (x + 10 * s, 196), (x - 10 * s, 196)], '#D98A5E')
    new('plants', plants)

    def kitty(c):
        c.grad(0, 0, c.w, c.h, '#93B9DB', '#F8E8C6')
        curt('#C9BCE6', .18)(c)
        S.cat(c, 166, 126, 20, '#3C4152')
    new('kitty', kitty)

    def office(c):
        c.grad(0, 0, c.w, c.h, '#86AFD2', '#DCE9F0')
        c.rect(16, 14, 96, 22, '#FFF6D8').rect(136, 14, 216, 22, '#FFF6D8')
        c.rect(0, 146, c.w, 196, '#8FA3BC').rect(30, 108, 70, 146, '#4A5470', r=3).rect(34, 112, 66, 138, '#BFE3FA').rect(150, 100, 196, 146, '#4A5470', r=3).rect(154, 104, 192, 138, '#BFE3FA')
    new('office', office, bar=(dark, darkd))

    def booksh(c):
        c.rect(0, 0, c.w, c.h, '#F3DFB4')
        r = rng(61)
        for j in range(3):
            y = 24 + j * 60
            c.rect(0, y + 40, c.w, y + 46, '#8A5A3A')
            x = 4
            while x < c.w - 8:
                w, h = int(r.integers(6, 13)), r.uniform(24, 38)
                c.rect(x, y + 40 - h, x + w - 1, y + 40, ('#C4553F', '#3D6EA8', '#E3B552', '#4F8A6A', '#F7F0E0', '#8E74C8', '#E68AA6')[r.integers(7)])
                x += w
    new('books', booksh, bar=(brown, brownd), shine=.26)

    def ktv(c):
        c.grad(0, 0, c.w, c.h, '#5A2A8A', '#D0409A')
        for x, y, rr, col in ((40, 50, 20, '#FFE45C'), (120, 90, 26, '#5FE3F0'), (196, 46, 18, '#FF9CC6'), (76, 140, 24, '#B98BFF'), (180, 146, 26, '#FFE45C')):
            c.ell(x, y, rr, col, a=.55, blur=3)
        c.ell(116, 60, 16, '#1B1440').poly([(92, 196), (98, 92), (134, 92), (140, 196)], '#1B1440').line([(130, 104), (150, 66)], '#1B1440', 10)
    new('ktv', ktv, bar=(dark, darkd), shine=.2)
    for key, ch, col in (('cram1', '数学', '#2350A8'), ('cram2', '英语', '#E2322F'), ('cram3', '物理', '#1E8A6A')):
        def cram(c, ch=ch, col=col):
            c.grad(0, 0, c.w, c.h, '#D6E8F6', '#FBF7E4')
            for i in range(2):
                c.rect(12 + i * 114, 34, 106 + i * 114, 150, '#FFFFFF', r=6).text(ch[i], 59 + i * 114, 92, 84, 'hei', col)
        new(key, cram, shine=.18)

    def tall1(c):
        c.grad(0, 0, c.w, c.h, '#8DB7D8', '#F6E9C8')
        _curtain(c, 0, c.w * .3, '#F2DDB2')
        _curtain(c, c.w * .7, c.w, '#F2DDB2')
    new('tall_cream', tall1, 96, 236, bar=(white, whited), cross=True)
    new('tall_wood', lambda c: (c.grad(0, 0, c.w, c.h, '#8DB0C8', '#F8E3AE'), c.ell(48, 40, 14, '#FFF0C0'), c.rect(8, 170, 88, 236, '#C9925A', a=.6)), 96, 236, bar=(brown, brownd), cross=True)
    new('tall_blue', lambda c: (c.grad(0, 0, c.w, c.h, '#6FA2CE', '#D5EAF5'), _curtain(c, 0, c.w * .34, '#B8CDE8')), 96, 236, bar=(dark, darkd), cross=True)

    def grand(c):
        c.grad(0, 0, c.w, c.h, '#8DB7D8', '#FBEFD6')
        _curtain(c, 0, 40, '#F0A08E')
        _curtain(c, 184, 224, '#F0A08E')
        c.ell(112, 34, 20, '#FFF3CE')
        for x, col in ((80, '#F28C7A'), (144, '#FFFFFF')):
            c.ell(x, 96, 11, '#EED9C6').poly([(x - 14, 112), (x + 14, 112), (x + 9, 146), (x + 28, 212), (x - 28, 212), (x - 9, 146)], col)
    new('grand', grand, 224, 240, bar=None, shine=.24)

    def cafe(c):
        c.grad(0, 0, c.w, c.h, '#A98C78', '#F8DFAE')
        for x in (46, 112, 178):
            c.line([(x, 0), (x, 34)], '#4A3A34', 2).poly([(x - 18, 52), (x - 9, 34), (x + 9, 34), (x + 18, 52)], '#4F8A6A').ell(x, 54, 9, '#FFF6D0')
        c.rect(0, 178, c.w, 184, '#8A5A3A')
        for x in (40, 130, 210):
            c.ell(x, 140, 15, '#5A4456').rect(x - 18, 154, x + 18, 180, '#5A4456', r=8)
    new('cafe', cafe, 224, 240, bar=None, shine=.2)
    return out


# ———————————————————————————— 橱窗背景 ————————————————————————————
BRIGHT = ['#F25C54', '#F7A440', '#FFD34E', '#5CC28A', '#4FA3E0', '#8E74C8', '#F28CB0', '#FFFFFF', '#2FA09B', '#E8E0D0']


def _row(c, kind, x0, x1, base, h, r, cols=BRIGHT, gap=3):
    """在搁板上排一行商品，base 是搁板上沿，h 是能用的高度。"""
    x = x0
    while x < x1 - 4:
        col = cols[r.integers(len(cols))]
        hi = mix(col, '#FFFFFF', .45)
        if kind == 'book':
            w, t = r.uniform(5, 10), h * r.uniform(.66, .96)
            c.rect(x, base - t, x + w - .7, base, col).rect(x + 1.2, base - t * .8, x + w - 2, base - t * .7, hi)
            x += w + (r.uniform(4, 14) if r.random() < .06 else 0)
        elif kind == 'bottle':
            w, t = h * .26, h * r.uniform(.72, .92)
            c.rect(x, base - t * .74, x + w, base, col, r=2).rect(x + w * .3, base - t, x + w * .7, base - t * .7, hi).rect(x, base - t * .46, x + w, base - t * .2, '#FFFFFF')
            x += w + gap
        elif kind == 'box':
            w, t = h * r.uniform(.34, .62), h * r.uniform(.5, .88)
            c.rect(x, base - t, x + w, base, col).rect(x, base - t, x + w, base - t + 2.5, hi).rect(x + w * .18, base - t * .62, x + w * .82, base - t * .3, hi)
            x += w + gap
        elif kind == 'bag':
            w, t = h * .56, h * .86
            c.poly([(x + 2, base), (x, base - t * .5), (x + 2, base - t), (x + w - 2, base - t), (x + w, base - t * .5), (x + w - 2, base)], col).ell(x + w / 2, base - t * .5, w * .28, '#FFFFFF')
            c.rect(x + 1, base - t, x + w - 1, base - t + 3, hi)
            x += w + gap
        elif kind == 'cup':
            w, t = h * .5, h * .56
            c.poly([(x, base - t), (x + w, base - t), (x + w * .84, base), (x + w * .16, base)], col).arc(x + w, base - t * .55, t * .24, -90, 90, col, 3).rect(x, base - t, x + w, base - t + 2.5, hi)
            x += w + gap + 6
        elif kind == 'bowl':
            w, t = h * .9, h * .42
            c.poly([(x, base - t), (x + w, base - t), (x + w * .76, base - 3), (x + w * .24, base - 3)], col).rect(x + w * .32, base - 4, x + w * .68, base, mix(col, '#000000', .2)).rect(x, base - t, x + w, base - t + 3, hi)
            x += w + gap + 3
        elif kind == 'pot':
            w, t = h * .95, h * .56
            c.rect(x - 4, base - t * .82, x + w + 4, base - t * .66, mix(col, '#000000', .18), r=2).rect(x, base - t, x + w, base, col, r=4).rect(x - 1, base - t - 4, x + w + 1, base - t + 1, hi, r=2).ell(x + w / 2, base - t - 7, 3.4, mix(col, '#000000', .3))
            c.rect(x + 4, base - t * .8, x + 8, base - 5, '#FFFFFF', a=.55)
            x += w + gap + 9
        elif kind == 'plush':
            s = h * .32
            for d in (-1, 1):
                c.ell(x + s + d * s * .62, base - s * 2.35, s * .34, col)
            c.ell(x + s, base - s * .7, s * .86, col, ry=s * .74).ell(x + s, base - s * 1.75, s * .84, col, ry=s * .74).ell(x + s, base - s * 1.55, s * .34, hi)
            for d in (-1, 1):
                c.ell(x + s + d * s * .32, base - s * 1.86, s * .1, '#2A2D3A')
            x += s * 2 + gap
        elif kind == 'shoe':
            w, t = h * 1.0, h * .5
            c.poly([(x, base - 4), (x + w * .06, base - t), (x + w * .34, base - t), (x + w * .6, base - t * .55), (x + w, base - t * .36), (x + w, base - 4)], col).rect(x, base - 5, x + w, base, '#FFFFFF', r=2)
            x += w + gap + 4
        elif kind == 'disc':
            w = h * .92
            c.rect(x, base - w, x + w, base, col)
            t = r.integers(4)
            if t == 0:
                c.ell(x + w / 2, base - w / 2, w * .32, hi)
            elif t == 1:
                c.poly([(x, base), (x + w, base - w), (x + w, base)], hi)
            elif t == 2:
                c.rect(x + w * .2, base - w * .8, x + w * .8, base - w * .4, hi).rect(x + w * .2, base - w * .3, x + w * .8, base - w * .22, '#FFFFFF')
            else:
                S.petal5(c, x + w / 2, base - w / 2, w * .36, hi, col)
            x += w + gap + 1
        elif kind == 'glasses':
            S.glasses(c, x + h * .55, base - h * .38, h * .42, col, '#EAF7FF', h * .09)
            x += h * 1.16 + gap
        elif kind == 'cloth':
            w = h * .9
            n = int(r.integers(3, 5))
            for i in range(n):
                k = cols[r.integers(len(cols))]
                c.rect(x, base - (i + 1) * h * .19, x + w, base - i * h * .19 - 1, k, r=3)
            x += w + gap + 4
        elif kind == 'plant':
            s = h * .34
            for i in range(6):
                t = math.radians(-165 + i * 30)
                c.line([(x + s, base - s * .8), (x + s + s * math.cos(t), base - s * .8 + s * 1.5 * math.sin(t))], ('#5FA05A', '#7DBB6A', '#4F8F52')[i % 3], 4)
            c.poly([(x + s * .5, base - s * .8), (x + s * 1.5, base - s * .8), (x + s * 1.32, base), (x + s * .68, base)], '#D98A5E')
            x += s * 2 + gap
        elif kind == 'phone':
            w, t = h * .44, h * .86
            c.rect(x, base - t, x + w, base, '#2A2D3A', r=4).grad(x + 2, base - t + 3, x + w - 2, base - 3, col, hi, r=2)
            x += w + gap + 10
        elif kind == 'jar':
            w, t = h * .42, h * .74
            c.rect(x, base - t, x + w, base, mix(col, '#FFFFFF', .3), r=4).rect(x + 1, base - t - 5, x + w - 1, base - t + 3, '#B98352', r=2).rect(x + w * .16, base - t * .6, x + w * .84, base - t * .26, '#FFFFFF')
            x += w + gap + 2


def _shelves(c, x0, y0, x1, y1, kinds, r, back, board, cols=BRIGHT, side=None, tags=False, gap=3):
    c.rect(x0, y0, x1, y1, back)
    n = len(kinds)
    step = (y1 - y0) / n
    for i, kind in enumerate(kinds):
        base = y0 + (i + 1) * step - 7
        c.rect(x0, y0 + i * step, x1, y0 + i * step + step * .22, mix(back, '#4A3A6A', .20))
        _row(c, kind, x0 + 6, x1 - 4, base, step - 14, r, cols, gap)
        c.rect(x0, base, x1, base + 7, board).rect(x0, base, x1, base + 1.8, mix(board, '#FFFFFF', .4))
        if tags:
            for t in range(int((x1 - x0) / 26)):
                c.rect(x0 + 6 + t * 26, base + 1.5, x0 + 20 + t * 26, base + 7, ('#FFE14D', '#FFFFFF')[t % 2])
    if side:
        c.rect(x0, y0, x0 + 5, y1, side).rect(x1 - 5, y0, x1, y1, side)


def _light(c, y=0, col='#FFF8E2'):
    c.grad(0, y, c.w, y + c.h * .42, col, col, a=.0)
    c.rect(0, y, c.w, y + 8, col)
    c.poly([(0, y + 8), (c.w, y + 8), (c.w, y + 30), (0, y + 30)], col, .28)


def _floor(c, col, h=26):
    c.grad(0, c.h - h, c.w, c.h, mix(col, '#5A4A80', .16), col)


def show():
    out = {}

    def new(key, w=480, h=256, bg='#FFF6E6'):
        c = C(w, h, bg, ss=2)
        out[key] = c
        return c, rng(sum(map(ord, key)))
    # —— 七家店 640×336 ——
    c, r = new('conbini', 640, 336, '#F2FAF5')
    c.rect(0, 0, 640, 52, '#1E9E62')
    for x, t in ((110, '饭团 便当'), (330, '零食 泡面'), (545, '冰饮')):
        c.text(t, x, 27, 27, 'heib', '#FFFFFF')
    _shelves(c, 0, 56, 214, 310, ['box', 'bag', 'box'], r, '#FFFFFF', '#C9D5DE', tags=True)
    _shelves(c, 222, 56, 440, 310, ['bag', 'cup', 'bag', 'box'], r, '#FFFFFF', '#C9D5DE', tags=True)
    for i in range(3):
        x = 448 + i * 64
        c.rect(x, 56, x + 62, 312, '#7F93AC').grad(x + 4, 60, x + 58, 306, '#EAF9FF', '#BFE6F8')
        for j in range(5):
            _row(c, 'bottle', x + 7, x + 56, 104 + j * 50, 40, r)
            c.rect(x + 4, 104 + j * 50, x + 58, 107 + j * 50, '#FFFFFF')
        c.rect(x + 52, 160, x + 56, 210, '#FFFFFF', r=2).poly([(x + 8, 300), (x + 30, 66), (x + 40, 66), (x + 18, 300)], '#FFFFFF', .3)
    _floor(c, '#E4EDE8')
    c, r = new('books', 640, 336, '#5C4034')
    warm = ['#C4553F', '#3D6EA8', '#E3B552', '#4F8A6A', '#F1E3C8', '#8E74C8', '#D98A4A', '#2A3A66', '#E9D5B0', '#A8483A']
    for i, (x0, x1) in enumerate(((0, 208), (216, 424), (432, 640))):
        _shelves(c, x0, 44, x1, 326, ['book'] * 5, r, '#7A5644', '#A87B52', warm, '#4A3027')
        c.rect(x0 + 50, 8, x1 - 50, 36, '#F4E3C1', r=4).text(('文学', '漫画', '旧书')[i], (x0 + x1) / 2, 22, 22, 'song', '#4A3027')
    c.line([(470, 330), (500, 50)], '#D9B77C', 6).line([(520, 330), (546, 50)], '#D9B77C', 6)
    for i in range(7):
        c.line([(474 + i * 4, 300 - i * 38), (523 + i * 4, 300 - i * 38)], '#D9B77C', 5)
    c.ell(320, -10, 190, '#FFE7A6', ry=120, a=.22, blur=16)
    c, r = new('phone', 640, 336, '#F4FAFF')
    c.grad(0, 0, 640, 336, '#FFFFFF', '#D6ECFC')
    c.rect(0, 0, 200, 336, '#4FB0F2')
    S.bars(c, 40, 190, 72, ['#FFFFFF'])
    c.text('满格', 100, 246, 62, 'dyh', '#FFFFFF').text('通话不掉线', 100, 296, 22, 'heib', '#DDF0FF')
    for j in range(2):
        c.rect(222, 146 + j * 118, 618, 154 + j * 118, '#FFFFFF').rect(222, 154 + j * 118, 618, 160 + j * 118, '#7CC6F7')
        _row(c, 'phone', 236, 610, 146 + j * 118, 104, r, ['#5CC28A', '#F28CB0', '#8E74C8', '#FFB74E', '#4FA3E0', '#F25C54'])
    c.rect(222, 20, 618, 30, '#FFFFFF')
    _floor(c, '#E4F1FA')
    c, r = new('home', 640, 336, '#FFD977')
    for i in range(32):
        for j in range(8):
            c.ell(10 + i * 20, 12 + j * 16, 1.8, '#E3A93A')
    for x, s, k in ((54, 26, 0), (150, 32, 0), (252, 24, 0), (338, 30, 0)):
        S.pan(c, x, 80, s, ('#3C4152', '#E2473F', '#2FA09B', '#8A5A3A')[(x // 40) % 4], ('#5C6577', '#F28C7A', '#7FD0C8', '#B98352')[(x // 40) % 4])
    for x in (420, 456, 492, 528, 566, 604):
        S.ladle(c, x, 78, 30, ('#C9D0DA', '#B98352', '#E2473F')[(x // 30) % 3])
    _shelves(c, 0, 138, 640, 316, ['pot', 'bowl'], r, '#FFE9B0', '#F58A1F', ['#E2473F', '#2FA09B', '#FFFFFF', '#4F8FD6', '#F58A1F', '#F28CB0', '#5CC28A'], gap=5)
    _floor(c, '#F6C96A', 20)
    c, r = new('acc', 640, 336, '#E4D9F7')
    c.grad(0, 0, 640, 336, '#EFE7FB', '#CDBCEB')
    for i in range(4):
        x = 84 + i * 158
        c.ell(x, 118, 58, '#FFFFFF').rect(x - 58, 118, x + 58, 262, '#FFFFFF').ell(x, 120, 51, '#B7A0E0').rect(x - 51, 120, x + 51, 256, '#B7A0E0')
        c.poly([(x - 26, 246), (x - 14, 176), (x, 158), (x + 14, 176), (x + 26, 246)], '#FBF6FF').ell(x, 154, 13, '#FBF6FF')
        c.arc(x, 176, 25, 20, 160, '#E9D28A', 3)
        c.star(x, 204, 11, ('#FFE45C', '#7FD8F0', '#FF9CC6', '#FFFFFF')[i], 5, .5)
    for i in range(18):
        x, y = r.uniform(10, 630), r.uniform(8, 92)
        c.line([(x, 0), (x, y)], '#FFFFFF', 1, a=.8).star(x, y, r.uniform(5, 11), '#FFFFFF', 5, .5)
    c.rect(0, 262, 640, 272, '#FFFFFF').rect(0, 272, 640, 336, '#BCA8E2')
    _row(c, 'box', 14, 630, 262, 24, r, ['#FFFFFF', '#F6C6D6', '#D6ECFC', '#FFE9A8'], 16)
    c, r = new('bout', 640, 336, '#FBF1E2')
    c.grad(0, 0, 640, 336, '#FFFAF0', '#F3E1CC')
    c.line([(24, 74), (400, 74)], '#C99A44', 6).line([(30, 74), (30, 330)], '#C99A44', 5).line([(394, 74), (394, 330)], '#C99A44', 5)
    for i in range(11):
        x = 56 + i * 31
        col = ('#EE7F6E', '#F9E3C6', '#9CC8EE', '#F6C6D6', '#FFFFFF', '#BDE5D3', '#E9B45A')[i % 7]
        long = 150 + (i * 37) % 60
        S.hanger(c, x, 92, 14, '#8A5A3A', 2.4)
        c.poly([(x - 10, 98), (x + 10, 98), (x + 13, 140), (x + 21, 98 + long), (x - 21, 98 + long), (x - 13, 140)], col)
        c.poly([(x + 2, 98), (x + 10, 98), (x + 13, 140), (x + 21, 98 + long), (x + 8, 98 + long)], mix(col, '#8A6AA0', .16))
        for d in (-6, 6):
            c.line([(x + d, 146), (x + d * 1.6, 94 + long)], mix(col, '#8A6AA0', .22), 1.6)
    _shelves(c, 424, 60, 630, 318, ['cloth', 'cloth', 'shoe'], r, '#FFFFFF', '#EE7F6E', ['#EE7F6E', '#F9D9B8', '#9CC8EE', '#F6C6D6', '#E9E2D6', '#BDE5D3'])
    c.rect(0, 0, 640, 30, '#EE7F6E')
    for i in range(32):
        c.ell(i * 20 + 10, 30, 10, '#EE7F6E')
    _floor(c, '#E9D2B6', 18)
    c, r = new('arcade', 640, 336, '#1B1440')
    c.grad(0, 0, 640, 336, '#241A58', '#120E2E')
    for i, col in enumerate(('#FF4FAE', '#35DDEB', '#FFE45C')):
        c.line([(0, 26 + i * 12), (640, 26 + i * 12)], col, 7, a=.35, blur=3).line([(0, 26 + i * 12), (640, 26 + i * 12)], col, 3)
    for i in range(6):
        x = 14 + i * 106
        a, b = (('#E6328F', '#FF8CCB'), ('#27A8C8', '#8CF0FA'), ('#7A4FE0', '#C0A6FF'))[i % 3]
        if i % 3 == 1:  # 抓娃娃机
            c.rect(x, 78, x + 88, 316, a, r=6).grad(x + 7, 104, x + 81, 226, '#FDF3FF', '#BFE9FA').rect(x, 78, x + 88, 98, b, r=5)
            _row(c, 'plush', x + 10, x + 76, 226, 60, r, gap=0)
            _row(c, 'plush', x + 18, x + 66, 196, 54, r, gap=0)
            c.line([(x + 44, 104), (x + 44, 130)], '#5C6577', 3).line([(x + 34, 146), (x + 44, 130), (x + 54, 146)], '#5C6577', 3)
            c.rect(x + 10, 240, x + 78, 254, '#FFE45C', r=3).rect(x + 24, 268, x + 64, 304, '#120E2E', r=3)
        else:
            c.poly([(x + 6, 78), (x + 82, 78), (x + 88, 128), (x + 80, 220), (x + 90, 240), (x + 90, 316), (x, 316), (x, 240), (x + 8, 220), (x, 128)], a)
            c.rect(x + 8, 82, x + 80, 106, b, r=3).rect(x + 12, 122, x + 76, 194, '#0B0922', r=4)
            S.bitmap(c, (S.INVADER, S.GHOST, S.HEART)[i % 3 if i % 2 else (i + 2) % 3], x + 22, 136, 4.2, ('#72F0AE', '#FFE45C', '#FF8CCB')[i % 3])
            c.poly([(x + 4, 226), (x + 84, 226), (x + 90, 244), (x, 244)], '#2A2350').ell(x + 24, 232, 5, '#FFE45C').ell(x + 52, 235, 4, '#FF5F55').ell(x + 66, 235, 4, '#35DDEB')
            c.rect(x + 28, 262, x + 62, 306, '#120E2E', r=3)
    c.rect(0, 316, 640, 336, '#3A2C7A')
    for i in range(20):
        c.rect(i * 32, 316, i * 32 + 16, 326, '#E6328F').rect(i * 32 + 16, 326, i * 32 + 32, 336, '#27C4D6')
    # —— 其它门面 480×256 ——
    c, r = new('drug', bg='#FFFFFF')
    _shelves(c, 0, 34, 480, 240, ['bottle', 'box', 'bottle', 'box'], r, '#FFF3F7', '#F28CB0', ['#F0578E', '#19B5B0', '#FFFFFF', '#FFD0DC', '#9CDCE8', '#FFE14D', '#C9A6E8'], tags=True, gap=2)
    c.rect(0, 0, 480, 34, '#19B5B0')
    for i, t in enumerate(('洗面', '彩妆', '防晒', '感冒药')):
        c.text(t, 62 + i * 118, 17, 21, 'heib', '#FFFFFF')
    _floor(c, '#EDEFF4', 16)
    c, r = new('opt', bg='#F2FFFB')
    _shelves(c, 0, 20, 350, 236, ['glasses'] * 4, r, '#E4F7F0', '#FFFFFF', ['#24375F', '#2FA98C', '#E2473F', '#8A5A3A', '#8E74C8', '#F58A1F'], gap=8)
    c.rect(364, 26, 466, 196, '#FFFFFF', r=6)
    for t, y, s in (('E', 60, 52), ('F P', 104, 32), ('T O Z', 136, 22), ('L P E D', 162, 14), ('P E C F D', 180, 9)):
        c.text(t, 415, y, s, 'heib', '#24375F')
    _floor(c, '#D6EFE6', 18)
    c, r = new('sushi', bg='#E9C48E')
    c.rect(0, 0, 480, 256, '#D9AE78')
    for i in range(24):
        c.rect(i * 20, 0, i * 20 + 18, 256, ('#DDB47F', '#D3A66F')[i % 2])
    for i, t in enumerate(('金枪鱼', '三文鱼', '玉子烧', '甜虾', '海胆', '鳗鱼', '北极贝', '味噌汤')):
        c.rect(20 + i * 56, 16, 52 + i * 56, 116, '#F6E3B8').text(t, 36 + i * 56, 66, 25, 'kai', '#4A3027', vert=True, fit=88)
    c.rect(0, 168, 480, 256, '#8A5A3A').rect(0, 160, 480, 174, '#B98352').rect(20, 128, 460, 160, '#DDF3FA', a=.9)
    for i in range(11):
        x = 40 + i * 38
        c.rect(x, 146, x + 26, 157, '#FFFFFF', r=4).rect(x - 2, 139, x + 28, 149, ('#F28C5A', '#E2473F', '#FFD34E', '#F6B7C0')[i % 4], r=4)
    c, r = new('gyu', bg='#FFE9C4')
    c.rect(0, 0, 480, 70, '#9E2F1C')
    for i in range(5):
        c.rect(12 + i * 94, 8, 96 + i * 94, 62, '#FFF3DC', r=3)
        S.bowl(c, 42 + i * 94, 36, 20, ('#9E2F1C', '#2F5F9E', '#2E5A4E')[i % 3], ('#B0683A', '#F6C34A', '#C9822B')[i % 3])
        c.text(str(18 + i * 3), 78 + i * 94, 36, 22, 'fredoka', '#D8433D')
    c.rect(0, 74, 480, 158, '#F3D7A4').rect(0, 156, 480, 172, '#B98352').rect(0, 172, 480, 240, '#9E2F1C')
    for i in range(3):
        c.rect(60 + i * 150, 92, 140 + i * 150, 154, '#C9D0DA', r=4).rect(66 + i * 150, 98, 134 + i * 150, 120, '#8791A3')
        c.line([(100 + i * 150, 90), (106 + i * 150, 78), (98 + i * 150, 72)], '#FFFFFF', 5, smooth=True, a=.8)
    for i in range(7):
        c.rect(24 + i * 66, 186, 66 + i * 66, 196, '#3C4152', r=4).rect(42 + i * 66, 196, 48 + i * 66, 246, '#8791A3')
    _floor(c, '#D9B78A', 12)
    c, r = new('tea', bg='#E4F3FD')
    c.grad(0, 0, 480, 256, '#D6EDFC', '#FBE3EC')
    _shelves(c, 0, 24, 200, 176, ['jar', 'jar'], r, '#FFFFFF', '#F28CB0', ['#D9A878', '#9CC36A', '#F0D67A', '#8A5A3A', '#F48FB1'])
    for i in range(3):
        S.cloud(c, 260 + i * 84, 40, 30, '#FFFFFF').line([(260 + i * 84, 0), (260 + i * 84, 24)], '#8791A3', 2)
    c.rect(222, 84, 470, 168, '#4F9BD9', r=6)
    for i in range(4):
        S.cup(c, 254 + i * 60, 126, 22, '#FFFFFF', ('#D9A878', '#F48FB1', '#9CC36A', '#F0D67A')[i])
    c.rect(0, 176, 480, 190, '#FFFFFF').rect(0, 190, 480, 256, '#9CD0F2')
    for x in (60, 130):
        c.rect(x, 140, x + 44, 176, '#C9D0DA', r=4).rect(x + 8, 146, x + 36, 158, '#5C6577')
    c, r = new('flower', bg='#E8F3DF')
    c.grad(0, 0, 480, 256, '#F6FBEE', '#CFE3C0')
    for j in range(3):
        base = 88 + j * 76
        c.rect(0, base, 480, base + 8, '#B98352')
        for i in range(9):
            x = 28 + i * 54 + (j % 2) * 12
            col = ('#F28CB0', '#FFD34E', '#FFFFFF', '#F25C54', '#B9A3E3', '#F7A440')[(i * 5 + j * 2) % 6]
            for k in range(6):
                t = math.radians(-150 + k * 24)
                c.line([(x, base - 22), (x + 20 * math.cos(t), base - 22 + 24 * math.sin(t))], '#5FA05A', 3)
            for k in range(7):
                t = math.radians(-170 + k * 27)
                c.ell(x + 20 * math.cos(t), base - 30 + 22 * math.sin(t), 7.5, col).ell(x + 20 * math.cos(t), base - 30 + 22 * math.sin(t), 2.4, '#F0A93C')
            c.poly([(x - 14, base - 24), (x + 14, base - 24), (x + 10, base), (x - 10, base)], ('#C9D0DA', '#E9D5B0', '#9CC8EE')[i % 3])
    c, r = new('barber', bg='#DDEFE8')
    c.rect(0, 150, 480, 256, '#F7F1E0')
    for i in range(24):
        c.rect(i * 20 + 1, 151, i * 20 + 19, 169, '#4FA296').rect(i * 20 + 1, 171, i * 20 + 19, 189, '#5AAC9F')
    for i in range(3):
        x = 84 + i * 156
        c.rect(x - 56, 20, x + 56, 130, '#8A5A3A', r=8).grad(x - 49, 27, x + 49, 123, '#E9F7FC', '#B9DCEC', r=5).poly([(x - 30, 120), (x + 4, 30), (x + 18, 30), (x - 16, 120)], '#FFFFFF', .7)
        for k in range(5):
            c.ell(x - 44 + k * 22, 13, 6, '#FFF0B8')
        c.rect(x - 26, 150, x + 26, 204, '#D8433D', r=10).rect(x - 32, 198, x + 32, 214, '#B5332E', r=6).rect(x - 5, 214, x + 5, 244, '#A9B5C6').ell(x, 246, 24, '#8791A3', ry=5)
    c.rect(0, 134, 480, 142, '#B98352')
    _row(c, 'bottle', 10, 470, 134, 22, r, gap=22)
    c, r = new('record', bg='#3A2A3A')
    for j in range(3):
        _row(c, 'disc', 10, 474, 78 + j * 72, 66, r, ['#E9583E', '#F39A3C', '#F6CF5B', '#F4F0E8', '#3FA39A', '#4F6DB8', '#E68AA6'], 8)
        c.rect(0, 78 + j * 72, 480, 83 + j * 72, '#B98352')
    _floor(c, '#5A3D31', 24)
    c, r = new('toy', bg='#DFF3EE')
    _shelves(c, 0, 14, 480, 240, ['plush', 'box', 'plush'], r, '#FFF6E0', '#5CC28A', gap=7)
    _floor(c, '#F6D9A0', 16)
    c, r = new('cafe', bg='#E9C99A')
    c.grad(0, 0, 480, 256, '#F3DBAF', '#D9A870')
    for i in range(5):
        x = 48 + i * 96
        c.line([(x, 0), (x, 30)], '#4A3A34', 2).poly([(x - 24, 56), (x - 10, 30), (x + 10, 30), (x + 24, 56)], '#C4553F').ell(x, 58, 11, '#FFF6D0').ell(x, 60, 40, '#FFF1BE', a=.35, blur=6)
    _shelves(c, 20, 84, 460, 156, ['jar'], r, '#F7E6C6', '#8A5A3A', gap=10)
    for i in range(4):
        x = 66 + i * 116
        c.rect(x - 38, 196, x + 38, 204, '#8A5A3A', r=3).rect(x - 3, 204, x + 3, 248, '#5A3D31').ell(x - 12, 192, 7, '#FFFFFF', ry=5).ell(x + 14, 190, 7, '#E2473F', ry=7)
    _floor(c, '#B98352', 12)
    c, r = new('shoe', bg='#F4F6FA')
    _shelves(c, 0, 16, 480, 240, ['shoe'] * 4, r, '#FFFFFF', '#B9C3D1', ['#E8352E', '#F6B73C', '#3FAE7A', '#3D7DD0', '#2A2D3A', '#F28CB0'], gap=6)
    _floor(c, '#D5DAE4', 16)
    c, r = new('music', bg='#2E5A4E')
    c.grad(0, 0, 480, 256, '#3F7264', '#254A40')
    for i in range(6):
        x = 44 + i * 80
        col = ('#E08A3C', '#C4553F', '#F1D9A8', '#3D6EA8', '#8A3A3A', '#E3B552')[i]
        c.line([(x, 30), (x, 120)], '#6B3A22', 8).rect(x - 8, 14, x + 8, 34, '#6B3A22', r=3).ell(x, 128, 21, col).ell(x, 164, 29, col).ell(x, 142, 9, '#3A241C').line([(x, 30), (x, 176)], '#FFF3D8', 1.4)
    c.rect(0, 214, 480, 222, '#B98352')
    _floor(c, '#6A4A38', 30)
    c, r = new('elec', bg='#E4ECF8')
    for i in range(4):
        for j in range(2):
            x, y = 14 + i * 116, 18 + j * 92
            col = ('#5FD0E8', '#FF9CC6', '#FFD34E', '#8CDDA8')[(i + j * 2) % 4]
            c.rect(x, y, x + 106, y + 74, '#2A2D3A', r=5).grad(x + 5, y + 5, x + 101, y + 66, col, mix(col, '#FFFFFF', .6), r=3)
            c.poly([(x + 42, y + 20), (x + 72, y + 36), (x + 42, y + 52)], '#FFFFFF', .9)
    c.rect(0, 204, 480, 212, '#FFFFFF')
    _row(c, 'box', 10, 470, 244, 28, r, gap=8)
    # —— 钟表、旅行、水果、照相、宠物 ——
    c, r = new('clock', bg='#8A5B3C')
    c.grad(0, 0, 480, 256, '#A87450', '#7A4C32')
    for i in range(13):
        c.rect(i * 40, 0, i * 40 + 2, 196, '#6B412A', a=.55)

    def dial(x, y, q, rim, face='#FFFBEF', hh=305, mm=60):
        c.ell(x, y, q + 4, rim).ell(x, y, q, face)
        for j in range(12):
            a = math.radians(j * 30)
            c.line([(x + q * .78 * math.cos(a), y + q * .78 * math.sin(a)), (x + q * .92 * math.cos(a), y + q * .92 * math.sin(a))], '#4A3A34', 2 if j % 3 == 0 else 1.1)
        for a, l, w in ((hh, .5, 3.2), (mm, .76, 2.2)):
            a = math.radians(a - 90)
            c.line([(x, y), (x + q * l * math.cos(a), y + q * l * math.sin(a))], '#2A2D3A', w)
        c.ell(x, y, 2.6, rim)
    for x in (34, 446):                                   # 落地钟
        c.rect(x - 24, 30, x + 24, 214, '#5A3323', r=4).poly([(x - 28, 32), (x, 10), (x + 28, 32)], '#5A3323').rect(x - 15, 92, x + 15, 200, '#2E1D18', r=3)
        dial(x, 60, 18, '#E3B552', hh=305, mm=60)
        c.line([(x, 94), (x + 5, 168)], '#E3B552', 2).ell(x + 5, 172, 9, '#F1CF6E')
    for i, (x, y, q, rim) in enumerate(((104, 48, 28, '#E9583E'), (176, 58, 34, '#F1E3C8'), (254, 44, 25, '#3FA39A'), (318, 60, 32, '#2A3A66'), (388, 46, 26, '#E3B552'), (112, 128, 24, '#4F8A6A'), (240, 124, 30, '#C4553F'), (384, 126, 27, '#8E74C8'))):
        dial(x, y, q, rim, hh=305 + i * 47, mm=60 + i * 70)
    c.poly([(150, 112), (178, 90), (206, 112)], '#4F6A3A').rect(156, 110, 200, 156, '#B9764A', r=2)   # 布谷鸟钟
    dial(178, 132, 15, '#FFF3D8', hh=280, mm=200)
    c.line([(168, 156), (168, 182)], '#E3B552', 1.6).line([(188, 156), (188, 174)], '#E3B552', 1.6).ell(168, 185, 4, '#4F6A3A', ry=7).ell(188, 177, 4, '#4F6A3A', ry=7)
    c.rect(286, 104, 344, 152, '#F6CF5B', r=8)
    dial(315, 128, 19, '#FFFFFF', hh=300, mm=130)
    c.rect(62, 196, 418, 204, '#E3C08A').rect(62, 204, 418, 208, '#6B412A')
    for i in range(8):                                    # 闹钟
        x, col = 86 + i * 44, ('#E2473F', '#8CCBF3', '#FFD84E', '#5CC28A', '#F6A7C1', '#FFFFFF', '#F7A440', '#9A80D4')[i]
        for s in (-1, 1):
            c.ell(x + s * 8, 166, 5, '#E3E8F2').line([(x + s * 7, 190), (x + s * 11, 196)], col, 3)
        dial(x, 180, 11, col, hh=300 + i * 40, mm=60)
    _floor(c, '#5A3D31', 26)
    c, r = new('travel', bg='#E6F5FD')
    c.grad(0, 0, 480, 256, '#F3FBFF', '#CFEAF8').rect(0, 0, 480, 34, '#2C6FC4').text('说走就走　春日特价', 240, 18, 22, 'heib', '#FFFFFF')
    for i, (name, a, b) in enumerate((('雪山', '#6FB4EA', '#EAF6FF'), ('海岛', '#4FC3E0', '#FFF0C0'), ('温泉', '#F6A78C', '#FFE3C8'), ('古镇', '#8E74C8', '#FFC7A0'), ('极光', '#1F2A66', '#3FA39A'))):
        x = 14 + i * 92
        c.rect(x - 3, 43, x + 85, 157, '#FFFFFF', r=3).grad(x, 46, x + 82, 154, a, b)
        if i == 0:
            c.poly([(x, 154), (x, 128), (x + 30, 78), (x + 48, 106), (x + 60, 92), (x + 82, 130), (x + 82, 154)], '#5E7FB8').poly([(x + 30, 78), (x + 20, 96), (x + 28, 92), (x + 34, 98), (x + 41, 95)], '#FFFFFF').poly([(x + 60, 92), (x + 54, 100), (x + 60, 99), (x + 67, 103)], '#FFFFFF')
        elif i == 1:
            c.ell(x + 60, 72, 11, '#FFFFFF').rect(x, 122, x + 82, 154, '#2FA9C8').ell(x + 34, 140, 32, '#FFE2A0', ry=12).line([(x + 34, 136), (x + 42, 90)], '#8A5A3A', 4)
            for q in (-160, -110, -60, -10, 30):
                c.line([(x + 42, 90), (x + 42 + 24 * math.cos(math.radians(q)), 90 + 20 * math.sin(math.radians(q)) + 6)], '#3F9A5C', 6)
        elif i == 2:
            c.ell(x + 41, 134, 32, '#8FD3E0', ry=12).ell(x + 41, 134, 32, '#8A6A5A', ry=12, w=5)
            for q in (-14, 0, 14):
                c.line([(x + 41 + q, 116), (x + 36 + q, 102), (x + 46 + q, 88), (x + 41 + q, 74)], '#FFFFFF', 4, smooth=True)
        elif i == 3:
            for q, h in ((6, 104), (32, 92), (56, 110)):
                c.rect(x + q, h + 12, x + q + 22, 154, '#FFF1DC').poly([(x + q - 5, h + 14), (x + q + 11, h), (x + q + 27, h + 14)], '#46407A').rect(x + q + 7, h + 24, x + q + 15, h + 34, '#FFB74E')
        else:
            for q in range(3):
                c.line([(x + 4, 86 + q * 12), (x + 26, 66 + q * 13), (x + 52, 92 + q * 9), (x + 80, 62 + q * 12)], ('#7CF2C4', '#8CDDF0', '#C7A6F2')[q], 7, a=.75, smooth=True)
            c.poly([(x, 154), (x, 138), (x + 24, 128), (x + 50, 140), (x + 82, 126), (x + 82, 154)], '#10183F')
        c.rect(x + 18, 140, x + 64, 158, '#E2473F', r=3).text(name, x + 41, 149, 15, 'heib', '#FFFFFF')
    c.rect(0, 170, 480, 176, '#FFFFFF')
    for i in range(22):                                   # 宣传册
        x = 6 + i * 21.6
        col = BRIGHT[(i * 3) % 7]
        c.rect(x, 182, x + 18, 214, col, r=1.5).rect(x + 3, 186, x + 15, 191, '#FFFFFF').rect(x + 3, 198, x + 15, 209, mix(col, '#FFFFFF', .55))
    c.rect(0, 212, 480, 220, '#FFFFFF')
    _floor(c, '#B9D9EC', 26)
    c, r = new('fruit', bg='#FBE7B4')
    c.grad(0, 0, 480, 256, '#FFF3CE', '#F3D58E')
    c.rect(150, 8, 330, 52, '#2F4A3E', r=4).text('今天的草莓 甜度 13', 240, 30, 18, 'heib', '#FFFFFF')
    for x in (30, 78, 126, 354, 402, 450):                # 挂着的香蕉
        c.line([(x, 0), (x, 16)], '#8A6A4A', 2)
        for q in (-13, -4, 5, 14):
            c.line([(x, 14), (x + q, 28), (x + q * 1.1, 46)], '#F7C933', 7, smooth=True)
        c.ell(x, 14, 5, '#8A6A3A')
    for j, y in enumerate((104, 162, 220)):
        for i in range(6):
            x0, x1 = 6 + i * 79, 80 + i * 79
            kind = (i * 2 + j * 3) % 7
            col, dark, n = (('#E2473F', '#B9302C', 7), ('#F7A02E', '#D9811C', 7), ('#FFD84E', '#E3B52E', 7), ('#8CC46C', '#5E9A48', 4), ('#7A4FA8', '#5B3585', 9), ('#F6A7A0', '#E08078', 6), ('#C5D94E', '#9BB52E', 7))[kind]
            q = (x1 - x0 - 6) / n / 2
            for row in (0, 1):
                for m_ in range(n - row):
                    x = x0 + 3 + q * (1 + row) + m_ * 2 * q
                    c.ell(x, y - 10 - row * q * 1.4, q * 1.02, dark).ell(x - q * .1, y - 10.6 - row * q * 1.4, q * .9, col).ell(x - q * .35, y - 11 - row * q * 1.4 - q * .3, q * .24, '#FFFFFF', a=.75)
            c.rect(x0, y - 12, x1, y + 8, '#C08A52', r=2).rect(x0, y - 4, x1, y - 2, '#94632F', a=.6).rect(x0 + 24, y - 9, x0 + 50, y + 5, '#FFFFFF', r=2).rect(x0 + 28, y - 4, x0 + 46, y - 1, '#E2473F')
        c.rect(0, y + 8, 480, y + 14, '#8A5A3A')
    _floor(c, '#D9B36A', 18)
    c, r = new('photo', 408, 213, '#F6EBDD')
    c.grad(0, 0, 408, 213, '#FBF3E8', '#EAD8C4')

    def bust(x, y, q, skin, hair, top, long=False):
        if long:
            c.rect(x - q * .62, y - q * .3, x + q * .62, y + q * .75, hair, r=q * .3)
        c.poly([(x - q, y + q * 1.35), (x - q * .66, y + q * .62), (x + q * .66, y + q * .62), (x + q, y + q * 1.35)], top).rect(x - q * .16, y + q * .3, x + q * .16, y + q * .72, skin).ell(x, y, q * .52, skin).poly([(x - q * .56, y), (x - q * .5, y - q * .5), (x, y - q * .68), (x + q * .5, y - q * .5), (x + q * .56, y), (x + q * .3, y - q * .22), (x - q * .2, y - q * .26)], hair)
        c.ell(x - q * .2, y + q * .06, q * .055, '#3A2A2A').ell(x + q * .2, y + q * .06, q * .055, '#3A2A2A').arc(x, y + q * .14, q * .13, 20, 160, '#C4553F', 1.4)
    for i, (x, y, w, h, fr, bg) in enumerate(((10, 14, 66, 82, '#C99763', '#BFE3F6'), (86, 10, 86, 66, '#E3B552', '#FBD9E2'), (182, 16, 58, 76, '#FFFFFF', '#D5EBD2'), (18, 106, 58, 70, '#5A3D31', '#FFE7B8'), (86, 86, 86, 90, '#C99763', '#D9D2F0'), (182, 102, 58, 74, '#E3B552', '#CFEDEA'))):
        c.rect(x - 1, y + 2, x + w + 3, y + h + 5, '#CDB9A2', a=.6).rect(x, y, x + w, y + h, fr, r=2).rect(x + 5, y + 5, x + w - 5, y + h - 5, bg)
        if i == 1:                                        # 全家福
            for q, (u, s, ha, tp) in enumerate(((22, 15, '#3A2A2A', '#3D6EA8'), (64, 15, '#6B3A22', '#E68AA6'), (43, 11, '#3A2A2A', '#F7A440'))):
                bust(x + u, y + 26 + (10 if q == 2 else 0), s, '#F6DCC8', ha, tp, q == 1)
        elif i == 4:                                      # 猫
            u, v = x + 43, y + 50
            c.ell(u, v + 26, 24, '#E08A3C', ry=20).ell(u, v, 19, '#F7A440').poly([(u - 18, v - 8), (u - 15, v - 27), (u - 3, v - 16)], '#F7A440').poly([(u + 18, v - 8), (u + 15, v - 27), (u + 3, v - 16)], '#F7A440').ell(u - 7, v - 1, 2.6, '#2A2D3A').ell(u + 7, v - 1, 2.6, '#2A2D3A').ell(u, v + 5, 2, '#E2557F')
        else:
            bust(x + w / 2, y + h * .46, w * .28, ('#F6DCC8', '#F1CDB2', '#F6DCC8', '#EBC3A2', '', '#F6DCC8')[i], ('#4A3A44', '', '#E3B552', '#2A2D3A', '', '#8A4A3A')[i], ('#FFFFFF', '', '#5CC28A', '#E2473F', '', '#2C6FC4')[i], i in (0, 5))
    c.rect(258, 14, 400, 22, '#8A6A5A', r=3).grad(266, 22, 392, 186, '#8CCBF3', '#EAF6FF')              # 布景、柔光伞、相机
    for x, y, s in ((300, 60, 30), (356, 92, 24)):
        S.cloud(c, x, y, s, '#FFFFFF', .95)
    c.line([(278, 190), (290, 84)], '#4A4A5A', 3).poly([(258, 98), (284, 50), (322, 78)], '#4A4A5A').poly([(263, 95), (285, 56), (316, 78)], '#FFE9A8')
    c.line([(368, 128), (352, 192)], '#4A4A5A', 3).line([(368, 128), (386, 192)], '#4A4A5A', 3).line([(368, 128), (368, 192)], '#4A4A5A', 3).rect(348, 104, 390, 130, '#2A2D3A', r=4).ell(362, 117, 9, '#5E7FB8').ell(362, 117, 5, '#BFE3F6').rect(376, 98, 386, 105, '#2A2D3A')
    c.rect(0, 188, 408, 213, '#B98352').rect(0, 188, 408, 191, '#94632F')
    c, r = new('pet', 408, 213, '#FFF1D8')
    c.grad(0, 0, 408, 213, '#FFF7E6', '#FFE4BC')

    def paw(x, y, q, col):
        c.ell(x, y, q, col, ry=q * .8)
        for u, v in ((-1.05, -.75), (-.38, -1.3), (.38, -1.3), (1.05, -.75)):
            c.ell(x + u * q, y + v * q, q * .36, col)
    for i in range(9):
        paw(24 + i * 46, 14 + (i % 2) * 12, 4.5, '#F9CF9A')
    for j, y in enumerate((74, 124, 174)):                # 粮袋、罐头、玩具球
        c.rect(0, y, 232, y + 5, '#C99763')
        for i in range(7 if j != 1 else 11):
            if j == 1:
                x = 6 + i * 20.6
                c.rect(x, y - 15, x + 17, y, BRIGHT[(i * 2) % 7], r=2).rect(x, y - 10, x + 17, y - 5, '#FFFFFF').rect(x, y - 16, x + 17, y - 14, '#C9D5DE')
            else:
                x, col = 5 + i * 32.5, BRIGHT[(i * 3 + j) % 7]
                c.rect(x, y - 36, x + 28, y, col, r=3).rect(x + 2, y - 37, x + 26, y - 32, mix(col, '#000000', .18), r=1).ell(x + 14, y - 16, 9.5, '#FFFFFF')
                paw(x + 14, y - 14, 3.6, col)
    c.rect(250, 118, 398, 186, '#7FB8D8', r=3).grad(254, 122, 394, 180, '#BFEAF8', '#6FC4E4').rect(254, 174, 394, 182, '#F1D9A8')
    for x, y, q, col in ((280, 144, 9, '#F7A02E'), (318, 156, 8, '#E2473F'), (352, 140, 10, '#FFD84E'), (374, 160, 7, '#FFFFFF')):
        c.ell(x, y, q, col, ry=q * .62).poly([(x + q * .8, y), (x + q * 1.6, y - q * .6), (x + q * 1.6, y + q * .6)], col).ell(x - q * .5, y - 1, 1.3, '#2A2D3A')
    for x in (264, 302, 384):
        c.line([(x, 176), (x - 4, 162), (x + 4, 150), (x, 138)], '#3F9A5C', 3.4, smooth=True)
    c.rect(262, 104, 390, 110, '#E3B98A', r=3).rect(322, 40, 332, 106, '#D9A870').rect(296, 58, 352, 64, '#E3B98A', r=3).rect(306, 30, 352, 36, '#E3B98A', r=3)
    for x, y, q, col in ((328, 18, 10, '#4A3A44'), (306, 48, 9, '#F7A440'), (372, 92, 10, '#FFFFFF')):
        c.ell(x, y + q * 1.1, q * 1.15, col, ry=q * .8).ell(x, y, q * .85, col).poly([(x - q * .8, y - q * .3), (x - q * .7, y - q * 1.25), (x - q * .1, y - q * .7)], col).poly([(x + q * .8, y - q * .3), (x + q * .7, y - q * 1.25), (x + q * .1, y - q * .7)], col)
        e = '#FFD84E' if col == '#4A3A44' else '#2A2D3A'
        c.ell(x - q * .33, y, 1.4, e).ell(x + q * .33, y, 1.4, e)
    c.rect(0, 190, 408, 213, '#D9A870').rect(0, 190, 408, 193, '#B98352')
    # —— 发光商品用的小块 ——
    for name, col in dict(gwhite='#FFFDF6', gcream='#FFF1D0', gcoral='#F28C7A', gred='#E2473F', gorange='#F7A440', gyellow='#FFD84E', ggreen='#5CC28A', gteal='#2FA9A3', gsky='#8CCBF3', gblue='#4F8FD6',
                          gviolet='#9A80D4', gpink='#F6A7C1', gblack='#33364A', gwood='#C99763', gsilver='#E3E8F2', ggold='#EBC05C', gskin='#F6DCC8', gmint='#C4EBDA', gdark='#5A3D31', gceil='#FFF3D2', gpanel='#EFEFF3',
                          gmag='#FF4FAE', gcyan='#35DDEB', gnight='#241A58').items():
        out[name] = swatch(col)
    r = rng(71)
    for i in range(6):
        c = C(52, 70, ('#C4553F', '#3D6EA8', '#F1E3C8', '#4F8A6A', '#E3B552', '#8E74C8')[i], ss=3)
        c.rect(5, 5, 47, 65, mix(('#C4553F', '#3D6EA8', '#F1E3C8', '#4F8A6A', '#E3B552', '#8E74C8')[i], '#FFFFFF', .2), r=2)
        c.rect(10, 12, 42, 20, '#FFFFFF').rect(14, 24, 38, 27, '#FFFFFF', a=.7)
        if i % 3 == 0:
            c.ell(26, 46, 12, '#FFE9A8')
        elif i % 3 == 1:
            S.whale(c, 26, 48, 13, '#FFFFFF', '#DDEBF6')
        else:
            S.petal5(c, 26, 46, 13, '#F6A7C1', '#E2557F')
        out[f'cover{i}'] = c.done()
    for i, (a, b) in enumerate((('#6FC4F7', '#F6C6D6'), ('#8E74C8', '#FFB74E'), ('#3FBF7F', '#E9F8D0'), ('#F25C54', '#FFD34E'))):
        c = C(60, 116, '#2A2D3A', ss=3)
        c.grad(3, 5, 57, 111, a, b, r=6).text('12:30', 30, 28, 14, 'fredoka', '#FFFFFF')
        for k in range(8):
            c.rect(8 + (k % 4) * 12, 74 + (k // 4) * 14, 17 + (k % 4) * 12, 83 + (k // 4) * 14, BRIGHT[(k + i) % 7], r=2.5)
        out[f'screen{i}'] = c.done()
    for i in range(5):
        c = C(76, 76, ('#E9583E', '#F6CF5B', '#3FA39A', '#4F6DB8', '#E68AA6')[i], ss=3)
        if i == 0:
            c.ell(38, 38, 24, '#FFE9C0').ell(38, 38, 14, '#E9583E')
        elif i == 1:
            for k in range(5):
                c.rect(0, 12 + k * 13, 76, 18 + k * 13, '#E9583E')
        elif i == 2:
            S.whale(c, 38, 42, 24, '#FFFFFF', '#CDEBE6')
        elif i == 3:
            c.ell(54, 24, 12, '#FFF0B8').poly([(0, 76), (24, 40), (44, 60), (60, 46), (76, 62), (76, 76)], '#22305E')
        else:
            S.petal5(c, 38, 38, 26, '#FFFFFF', '#E2557F')
        out[f'lp{i}'] = c.done()
    c = C(256, 72, '#FFFFFF', ss=3)
    for i in range(6):
        x = i * 256 / 6
        c.rect(x + 1, 0, x + 41, 72, BRIGHT[(i * 3) % 7]).rect(x + 5, 5, x + 37, 16, '#FFFFFF').ell(x + 21, 36, 9, '#F6DCC8').poly([(x + 8, 72), (x + 14, 48), (x + 28, 48), (x + 34, 72)], BRIGHT[(i * 3 + 2) % 7]).arc(x + 21, 34, 10, 180, 360, '#4A3A44', 4)
    out['mags'] = c.done()
    # —— 咖喱、海鲜、乌冬、炸鸡、布料、文具 408×218，排进招牌图集的空处 ——
    c, r = new('curry', 408, 218, '#F4C67C')
    c.grad(0, 0, 408, 218, '#F9D593', '#E2A052')
    c.rect(10, 8, 138, 96, '#8A5A3A', r=4).rect(15, 13, 133, 91, '#2F4A3E').text('今日咖喱', 74, 27, 20, 'kuaile', '#FFE14D')
    for i, (n, p) in enumerate((('牛筋', '28'), ('猪排', '26'), ('蔬菜', '22'))):
        c.text(n, 48, 47 + i * 16, 14, 'heib', '#FFFFFF').text(p, 104, 47 + i * 16, 15, 'fredoka', '#FFB98A')
    for x in (206, 326):                                  # 墙上的大盘咖喱
        c.ell(x, 52, 50, '#B5332E', ry=45).ell(x, 52, 46, '#FFFFFF', ry=41).ell(x, 52, 38, '#F1E6D6', ry=33)
        c.ell(x + 11, 58, 25, '#B9622A', ry=22).ell(x - 14, 48, 22, '#FFFFFF', ry=24).ell(x - 18, 40, 5, '#F4ECDD')
        for u, v, col in ((6, 50, '#F08A2E'), (24, 56, '#8A4A24'), (14, 68, '#F08A2E'), (28, 68, '#E3B552'), (2, 64, '#8A4A24')):
            c.rect(x + u - 4, v - 3.4, x + u + 4, v + 3.4, col, r=2)
        c.ell(x - 14, 30, 3, '#5CA05A').ell(x - 7, 31, 3, '#5CA05A')
    _row(c, 'jar', 8, 402, 130, 32, r, ['#D9822B', '#C4412F', '#E3B552', '#8A5A3A', '#7DA04E'], 6)
    c.rect(0, 130, 408, 136, '#7A4A30')
    for x, col in ((58, '#C4412F'), (204, '#3C5A86'), (350, '#E08A2E')):
        S.pot(c, x, 152, 17, col, mix(col, '#FFFFFF', .4))
    c.rect(0, 166, 408, 174, '#C99763').rect(0, 174, 408, 206, '#7A4A30')
    for i in range(7):
        c.rect(18 + i * 58, 184, 48 + i * 58, 191, '#D9822B', r=3).rect(30 + i * 58, 191, 36 + i * 58, 210, '#4A2E22')
    _floor(c, '#B98352', 12)
    c, r = new('sea', 408, 218, '#F2F8FC')
    c.grad(0, 0, 408, 218, '#FBFDFF', '#D6E9F5')
    for i in range(17):
        c.rect(i * 24, 20, i * 24 + 1.6, 160, '#BFD9EA')
    c.rect(0, 0, 408, 23, '#2F6FC4').text('今日渔获　现捞现做', 204, 12, 16, 'heib', '#FFFFFF')
    for x in (62, 204, 346):                              # 舷窗
        c.ell(x, 76, 41, '#B8893A').ell(x, 76, 38, '#E3B552').ell(x, 76, 31, '#9AD4F5')
        S.cloud(c, x + 6, 62, 10, '#FFFFFF')
        c.poly([(x - 30.4, 82), (x + 30.4, 82), (x + 25, 95), (x + 14, 104), (x, 107), (x - 14, 104), (x - 25, 95)], '#2F86C8').line([(x - 22, 90), (x - 8, 87), (x + 6, 91), (x + 22, 88)], '#CFEFFF', 2.4, smooth=True)
        for q in range(8):
            c.ell(x + 34.6 * math.cos(q * math.pi / 4), 76 + 34.6 * math.sin(q * math.pi / 4), 2, '#8A6426')
    S.fish(c, 133, 62, 19, '#F2806A')
    S.fish(c, 275, 62, 19, '#F2B23C', -1)
    S.anchor(c, 133, 100, 13, '#2F6FC4')
    S.anchor(c, 275, 100, 13, '#2F6FC4')
    c.rect(0, 138, 408, 144, '#2F6FC4')
    for i in range(12):
        c.ell(20 + i * 33.4, 128, 10.5, '#FFFFFF').ell(20 + i * 33.4, 128, 10.5, '#7FB4E0', w=1.6).ell(20 + i * 33.4, 128, 5, '#CFE6F6')
    for i in range(3):                                    # 蓝格子桌布
        x = 70 + i * 134
        for q in range(10):
            c.rect(x - 50 + q * 10, 170, x - 40 + q * 10, 178, ('#4F8FD6', '#FFFFFF')[q % 2]).rect(x - 50 + q * 10, 178, x - 40 + q * 10, 186, ('#FFFFFF', '#4F8FD6')[q % 2])
        c.rect(x - 4, 186, x + 4, 210, '#8A6A4A').rect(x - 24, 152, x - 16, 170, '#5CC28A', r=2).ell(x + 14, 168, 13, '#FFFFFF', ry=4).ell(x + 14, 164, 7, '#F2806A', ry=4)
    _floor(c, '#C9A877', 12)
    c, r = new('udon', 408, 218, '#EBD3A6')
    for i in range(20):
        c.rect(i * 21, 0, i * 21 + 19.4, 150, ('#F0DBB4', '#E6CB9A')[i % 2])
    c.rect(0, 0, 408, 19, '#24406F')
    for i in range(21):
        c.ell(i * 20 + 4, 19, 10, '#24406F').arc(i * 20 + 4, 17, 6, 0, 180, '#FFFFFF', 1.8)
    for i, t in enumerate(('清汤', '月见', '咖喱', '牛肉', '天妇罗', '温泉蛋')):
        c.rect(12 + i * 33, 28, 38 + i * 33, 95, '#FFF8E8').text(t, 25 + i * 33, 61.5, 20, 'kai', '#3A2A22', vert=True, fit=60)
    for x, col, egg in ((262, '#24406F', 1), (354, '#B5332E', 0)):
        c.ell(x, 74, 43, '#FFF8E8')
        S.bowl(c, x, 78, 36, col, '#FBF3E0')
        for q in range(4):
            c.line([(x - 24 + q * 13, 62), (x - 18 + q * 12, 68), (x - 22 + q * 14, 73)], '#E9D9B4', 3.4, smooth=True)
        c.ell(x + 8, 62, 7, '#F6B73C' if egg else '#E8837A', ry=5)
    c.rect(0, 134, 408, 143, '#C99763').rect(0, 143, 408, 206, '#8A5A3A')
    for x in (64, 170):                                   # 煮面的深锅和竹笊篱
        c.rect(x - 34, 116, x + 34, 134, '#9AA6B8', r=3).rect(x - 38, 112, x + 38, 118, '#C9D3E0', r=2)
        for q in (-18, 0, 18):
            c.line([(x + q, 112), (x + q + 5, 101)], '#8A6A3A', 3.4)
    for i in range(7):
        c.rect(16 + i * 58, 168, 50 + i * 58, 176, '#2A3A5E', r=3).rect(30 + i * 58, 176, 36 + i * 58, 210, '#5A3A28')
    _floor(c, '#C99E68', 12)
    c, r = new('chicken', 408, 218, '#FFD65A')
    c.grad(0, 0, 408, 218, '#FFE07A', '#F9B73C')
    c.rect(0, 0, 408, 28, '#D8332B').text('现炸现卖　咔嚓咔嚓', 204, 14, 19, 'kuaile', '#FFFFFF')
    for i in range(3):
        x = 52 + i * 84
        c.ell(x, 72, 37, '#D8332B').ell(x, 72, 33, '#F6BE4C')
        S.drumstick(c, x, 72, 25, ('#D97A2B', '#C4481F', '#DFA23A')[i])
    c.rect(272, 38, 398, 108, '#FFFDF3', r=5)
    for i, (n, p) in enumerate((('原味', '15'), ('蜂蜜芥末', '18'), ('香辣', '18'))):
        c.text(n, 314, 53 + i * 20, 16, 'heib', '#4A2A1A', fit=66).text(p, 376, 53 + i * 20, 17, 'fredoka', '#D8332B')
    c.rect(12, 118, 304, 174, '#8C2A22', r=4).grad(17, 124, 299, 172, '#FFF6CF', '#FFC262')
    for i in range(6):
        c.rect(30 + i * 46, 118, 52 + i * 46, 126, '#FFE9A0', r=2)
    for j in (1, 0):
        for i in range(14):
            x, y = 34 + i * 18.6 + j * 9, 163 - j * 13
            c.ell(x, y, 10, ('#C9752B', '#B9601F')[(i + j) % 2], ry=8).ell(x - 1, y - 1.5, 7.6, ('#E5983F', '#D9822B')[(i + j) % 2], ry=5.6).ell(x - 3, y - 4, 2, '#FFE3A8')
    for x, col in ((332, '#6B3A2A'), (374, '#F6C34A')):
        S.soda(c, x, 150, 20, col)
    c.rect(0, 174, 408, 182, '#FFFFFF').rect(0, 182, 408, 218, '#D8332B')
    for i in range(14):
        c.rect(i * 30, 182, i * 30 + 15, 218, '#C22A24')
    c, r = new('fabric', 408, 218, '#FDEEF1')
    cols = ['#EE7F6E', '#F6C34A', '#7FC8B0', '#8CB8EC', '#C3A3E3', '#F6A7C1', '#F1E3C8', '#5F86C4', '#E9A15A']
    for j, base in enumerate((50, 98, 146)):              # 一卷卷立着看的布
        for i in range(12):
            x, col = 20 + i * 33.4, cols[(i * 4 + j * 5) % 9]
            c.ell(x, base - 16, 15.4, mix(col, '#5A3A6A', .22)).ell(x, base - 16, 14, col).ell(x, base - 16, 10, mix(col, '#FFFFFF', .4)).ell(x, base - 16, 6.6, col).ell(x, base - 16, 3.2, '#FFF6E4')
        c.rect(0, base, 408, base + 6, '#C99763')
    for x, kind in ((104, 0), (204, 1), (304, 2)):        # 挂出来的花布
        a, b = ('#F6A7C1', '#FFFFFF') if kind == 0 else (('#8CB8EC', '#FFFFFF') if kind == 1 else ('#F6D56B', '#E9835A'))
        c.rect(x - 31, 4, x + 31, 116, mix(a, '#5A3A6A', .25)).rect(x - 29, 4, x + 29, 114, a)
        if kind == 0:
            for q in range(4):
                c.rect(x - 24 + q * 15, 4, x - 18 + q * 15, 114, b)
        elif kind == 1:
            for u in range(4):
                for v in range(7):
                    c.ell(x - 21 + u * 14 + (v % 2) * 7 - 3, 14 + v * 15, 4, b)
        else:
            for u in range(3):
                for v in range(5):
                    S.petal5(c, x - 19 + u * 19, 18 + v * 22, 7, b, '#FFF6D0')
        c.rect(x - 34, 0, x + 34, 6, '#8A5A3A', r=2)
    c.rect(0, 172, 408, 180, '#B98352').rect(0, 180, 408, 206, '#E9B8A4')
    for x in (70, 330):                                   # 缝纫机
        c.rect(x - 34, 164, x + 34, 172, '#2A3A5E', r=2).rect(x + 14, 138, x + 28, 166, '#2A3A5E', r=3).rect(x - 30, 134, x + 28, 146, '#2A3A5E', r=4).rect(x - 28, 146, x - 18, 158, '#C9D3E0').ell(x + 33, 142, 7, '#E3B552')
    for i in range(9):
        x, col = 130 + i * 18, cols[(i * 2) % 9]
        c.rect(x, 156, x + 12, 170, col).rect(x - 1.5, 153, x + 13.5, 157, '#F1D9A8').rect(x - 1.5, 169, x + 13.5, 172, '#F1D9A8')
    _floor(c, '#D9A98A', 12)
    c, r = new('stat', 408, 218, '#FFF4D2')
    c.rect(0, 0, 408, 22, '#24375F').text('开学季　第二件半价', 204, 11, 16, 'heib', '#FFE14D')
    for i in range(27):                                   # 一排大铅笔
        x, col = 6 + i * 14.8, BRIGHT[(i * 3) % len(BRIGHT)]
        c.poly([(x, 40), (x + 5, 27), (x + 10, 40)], '#F3DCAF').poly([(x + 3.4, 31.2), (x + 5, 27), (x + 6.6, 31.2)], '#2A2D3A').rect(x, 40, x + 10, 74, col).rect(x + 3.2, 40, x + 6.4, 74, mix(col, '#FFFFFF', .35)).rect(x, 68, x + 10, 72, '#C9D3E0')
    c.rect(0, 74, 408, 81, '#C99763')
    for i in range(13):                                   # 本子
        x, col = 8 + i * 19, BRIGHT[(i * 3 + 1) % 7]
        c.rect(x, 90, x + 16, 126, col, r=1.5).rect(x + 3, 96, x + 13, 105, '#FFFFFF').rect(x, 90, x + 2.6, 126, mix(col, '#2A2D3A', .35))
    c.ell(284, 106, 15, '#6FB9E8').poly([(275, 98), (284, 95), (288, 104), (281, 110), (274, 107)], '#7DBB6A').poly([(287, 108), (294, 106), (292, 116), (286, 116)], '#7DBB6A').arc(284, 106, 18.5, -60, 120, '#E3B552', 2.6).rect(276, 122, 292, 126, '#8A5A3A')
    for x, col in ((328, '#E2473F'), (374, '#3D7DD0')):   # 书包
        c.arc(x, 92, 7, 180, 360, mix(col, '#2A2D3A', .4), 3).rect(x - 17, 92, x + 17, 126, col, r=7).rect(x - 12, 107, x + 12, 123, mix(col, '#FFFFFF', .3), r=3).rect(x - 3, 104, x + 3, 111, '#FFD34E')
    c.rect(0, 126, 408, 133, '#C99763')
    _row(c, 'box', 6, 404, 178, 42, r, gap=5)
    c.rect(0, 178, 408, 185, '#C99763').rect(0, 185, 408, 206, '#F3D58E')
    for i in range(15):
        c.ell(14 + i * 27, 194, 7, BRIGHT[i % len(BRIGHT)]).ell(14 + i * 27, 194, 3, '#F3D58E')
    _floor(c, '#D9B36A', 12)
    return {k: (v.done(.88 if k in SPILL else 1.) if isinstance(v, C) else v) for k, v in out.items()}


# ———————————————————————————— 镂空：叶子、花、晾衣、铁丝网 ————————————————————————————
def _leafcloud(c, x, y, rx, ry, r, tones, n, size, shape='leaf'):
    for tone, col in enumerate(tones):
        for _ in range(n):
            t, q = r.uniform(0, math.tau), math.sqrt(r.uniform(0, 1))
            px, py = x + rx * q * math.cos(t), y + ry * q * math.sin(t) - tone * ry * .10
            a, s = r.uniform(0, math.tau), size * r.uniform(.75, 1.2)
            if shape == 'leaf':
                c.poly([(px + s * math.cos(a), py + s * math.sin(a)), (px + s * .42 * math.cos(a + 1.5), py + s * .42 * math.sin(a + 1.5)), (px - s * .8 * math.cos(a), py - s * .8 * math.sin(a)), (px + s * .42 * math.cos(a - 1.5), py + s * .42 * math.sin(a - 1.5))], col)
            else:
                c.ell(px, py, s * .6, col)


def leaves():
    out = {}

    def new(key, w, h, base='#6FA85C'):
        c = C(w, h, base, ss=2, cut=True)
        out[key] = c
        return c, rng(sum(map(ord, key)) * 7)
    greens = ['#4E8A50', '#6BA85A', '#8CC46C']
    c, r = new('ivy1', 240, 376)
    for i in range(9):
        x = 18 + i * 25
        y1 = r.uniform(190, 368)
        c.line([(x, 0), (x + r.uniform(-10, 10), y1 * .5), (x + r.uniform(-14, 14), y1)], '#5F7F48', 3, smooth=True)
        _leafcloud(c, x, y1 * .48, 17, y1 * .48, r, greens, int(y1 / 9), 12)
    c, r = new('ivy2', 240, 240)
    for i in range(9):
        x = 18 + i * 25
        y0 = r.uniform(20, 130)
        _leafcloud(c, x, (240 + y0) / 2, 18, (240 - y0) / 2, r, ['#5B9358', '#78B262', '#9CCF78'], int((240 - y0) / 8), 12)
    c, r = new('bush', 240, 168)
    _leafcloud(c, 120, 100, 104, 58, r, greens, 95, 14)
    c.rect(24, 118, 216, 168, '#4E8A50', r=20)
    _leafcloud(c, 120, 132, 98, 30, r, greens[:2], 55, 13)
    for key, cols in (('fl_pink', ['#F28CB0', '#F9C0D2', '#FFFFFF']), ('fl_yellow', ['#F7B733', '#FFD84E', '#FFF0A0']), ('fl_white', ['#E4E9F2', '#FFFFFF', '#FFF6D0']), ('fl_violet', ['#8E74C8', '#B9A3E3', '#DCCFF6']), ('fl_red', ['#D83F3F', '#F2665C', '#F9A08C'])):
        c, r = new(key, 136, 136)
        for i in range(12):
            t = math.radians(-165 + i * 14)
            c.line([(68, 134), (68 + 44 * math.cos(t), 92 + 34 * math.sin(t))], '#5B9358', 4)
        _leafcloud(c, 68, 104, 40, 24, r, ['#4E8A50', '#6BA85A'], 14, 13)
        for i in range(15):
            t, q = r.uniform(0, math.tau), math.sqrt(r.uniform(.05, 1))
            S.petal5(c, 68 + 50 * q * math.cos(t), 52 + 38 * q * math.sin(t), r.uniform(11, 16), cols[i % 3], '#E9A23A', rot=r.uniform(0, 72))
    c, r = new('hang', 136, 240)
    c.line([(68, 0), (40, 52)], '#8A6A4A', 2.4).line([(68, 0), (96, 52)], '#8A6A4A', 2.4)
    c.poly([(34, 50), (102, 50), (92, 92), (44, 92)], '#D98A5E')
    for i in range(8):
        x = 30 + i * 11
        y1 = 110 + r.uniform(20, 124)
        c.line([(x + (x - 68) * -.2, 60), (x + (x - 68) * .3, 84), (x + (x - 68) * .45, y1)], '#6BA85A', 3, smooth=True)
        _leafcloud(c, x + (x - 68) * .38, (70 + y1) / 2, 8, (y1 - 60) / 2, r, greens, int((y1 - 60) / 8), 9)
    _leafcloud(c, 68, 48, 38, 17, r, greens, 20, 12)
    c, r = new('grass', 136, 84)
    for i in range(34):
        x, h = 8 + i * 3.6, r.uniform(34, 78)
        c.poly([(x - 3.2, 84), (x + r.uniform(-14, 14), 84 - h), (x + 3.2, 84)], greens[i % 3])
    c, r = new('mesh', 240, 240, '#A9B5C6')
    for i in range(-10, 21):
        c.line([(i * 24, 0), (i * 24 + 240, 240)], '#A9B5C6', 3.4, cap=False).line([(i * 24 + 240, 0), (i * 24, 240)], '#A9B5C6', 3.4, cap=False)
    c, r = new('petals', 376, 376, '#F6C6D6')
    for i in range(120):
        t, q = r.uniform(0, math.tau), math.sqrt(r.uniform(0, 1))
        x, y, a, s = 188 + 178 * q * math.cos(t), 188 + 178 * q * math.sin(t), r.uniform(0, math.tau), r.uniform(5, 8.5)
        c.poly([(x + s * (px * math.cos(a) - py * math.sin(a)), y + s * (px * math.sin(a) + py * math.cos(a))) for px, py in ((-1, 0), (-.3, -.62), (.7, -.5), (1, -.12), (.8, 0), (1, .12), (.7, .5), (-.3, .62))], ('#F9CFDC', '#F6BACB', '#FFE3EB')[i % 3])
    # 晾着的衣服
    c, r = new('tee', 128, 128, '#9CC8EE')
    c.poly([(34, 8), (52, 14), (76, 14), (94, 8), (124, 34), (106, 54), (96, 46), (96, 124), (32, 124), (32, 46), (22, 54), (4, 34)], '#9CC8EE').ell(64, 72, 18, '#FFFFFF').rect(32, 116, 96, 124, '#7FB0DC')
    c, r = new('towel', 96, 136, '#F6C6D6')
    c.rect(4, 4, 92, 132, '#F9D3DF').rect(4, 100, 92, 108, '#E68AA6').rect(4, 114, 92, 122, '#E68AA6').rect(4, 4, 92, 12, '#FFE9F0')
    c, r = new('shirt', 128, 136, '#FFFFFF')
    c.poly([(36, 8), (54, 14), (74, 14), (92, 8), (122, 46), (108, 60), (96, 48), (98, 132), (30, 132), (32, 48), (20, 60), (6, 46)], '#FFFFFF').line([(64, 16), (64, 130)], '#C9CEDC', 2).rect(74, 48, 90, 66, '#E3E7F0')
    c, r = new('pants', 104, 144, '#5E7FB8')
    c.poly([(16, 6), (88, 6), (98, 140), (62, 140), (52, 48), (42, 140), (6, 140)], '#5E7FB8').rect(16, 6, 88, 18, '#46659C').line([(52, 20), (52, 48)], '#46659C', 2)
    c, r = new('sheet', 160, 128, '#FFFFFF')
    c.rect(4, 4, 156, 124, '#FFFDF4')
    for i in range(6):
        c.rect(4 + i * 26, 4, 16 + i * 26, 124, '#FFE9B0')
    return {k: v.done() for k, v in out.items()}


# ———————————————————————————— 大屏、玻璃、拱廊顶板 ————————————————————————————
def screen():
    c = C(1024, 512, ss=2)
    c.grad(0, 0, 1024, 512, '#5FB6F0', '#FBD3E3')
    c.ell(300, 230, 178, '#FFFFFF', a=.35).ell(300, 230, 142, '#FFF4C8', a=.85)
    for x, y, s in ((90, 120, 90), (520, 70, 70), (900, 150, 96), (700, 330, 80)):
        S.cloud(c, x, y, s, '#FFFFFF', .8)
    c.poly([(0, 512), (0, 400), (60, 400), (60, 352), (120, 352), (120, 410), (180, 410), (180, 330), (236, 330), (236, 400), (330, 400), (330, 366), (396, 366), (396, 418), (470, 418), (470, 380), (560, 380), (560, 430), (640, 430), (640, 372), (700, 372), (700, 420), (800, 420), (800, 350), (860, 350), (860, 410), (940, 410), (940, 376), (1024, 376), (1024, 512)], '#7FA6DC')
    for i in range(46):
        x, y = 8 + (i * 137) % 1010, 424 + (i * 53) % 30
        c.rect(x, y, x + 9, y + 11, '#FFF3B8')
    S.whale(c, 318, 238, 172, '#2F5FB0', '#EAF6FF', spout='#FFFFFF')
    c.ell(318, 60, 74, '#FFE45C', ry=17, w=7)
    r = rng(91)
    for i in range(34):
        S.petal5(c, r.uniform(0, 1024), r.uniform(0, 420), r.uniform(8, 19), ('#FFFFFF', '#FFD9E5')[i % 2], '#E2557F', rot=r.uniform(0, 72), a=.95)
    c.text('镜原', 600, 118, 92, 'hei', '#FFFFFF', sp=6, ow=8, oc='#C2466F')
    c.text('春日祭', 786, 226, 156, 'mashan', '#FFFFFF', sp=4, ow=10, oc='#C2466F', fit=430)
    c.text('4.5 — 4.12', 812, 330, 50, 'fredoka', '#2A4A8C', ow=5, oc='#FFFFFF')
    c.text('站前商店街 × 樱花道', 800, 384, 32, 'heib', '#2A4A8C', ow=4, oc='#FFFFFF')
    c.rect(0, 456, 1024, 512, '#1F2A55')
    c.rect(0, 452, 1024, 457, '#FF7FB0')
    c.rect(18, 466, 116, 502, '#E2473F', r=6).text('快讯', 67, 484, 26, 'heib', '#FFFFFF')
    c.text('缓存便利店新品饭团第二件半价　◆　今晚七点 广场舞台开唱　◆　末班车 23:58', 132, 484, 25, 'heib', '#FFFFFF', 'lm', fit=870)
    return c.done()


def glass():
    c = C(256, 256, '#DDF1FB', ss=2)
    for x, w in ((20, 34), (66, 10), (150, 46), (208, 8)):
        for o in (-256, 0, 256):
            c.poly([(x + o, 256), (x + o + 150, 0), (x + o + 150 + w, 0), (x + o + w, 256)], '#FFFFFF')
    return c.done()


def roof():
    c = C(256, 256, '#D9EEF8', ss=2)
    c.grad(0, 0, 256, 256, '#EDF8FD', '#CDE7F5')
    c.poly([(20, 256), (120, 0), (176, 0), (76, 256)], '#FFFFFF', .7)
    c.ring(0, 0, 256, 256, '#8FA9C2', 7).rect(125, 0, 131, 256, '#A9C0D4')
    return c.done()


# ———————————————————————————— 汇总 ————————————————————————————
_JOBS = dict(details=details, windows=windows, show=show, leaves=leaves, screen=screen, glass=glass, roof=roof,
             wall=lambda: stack_strips(wall_strips()), ground=lambda: stack_strips(ground_strips()))


def _run(job):
    import draw
    kind, arg = job
    out = S.paint_all(arg) if kind == 'signs' else _JOBS[kind]()
    return kind, out, sorted(draw.MISSING)


def save_png(image, path, colours=256):
    """平涂图用 256 色调色板存，体积小三分之二；带透明的先把颜色和透明度一起量化。"""
    if colours:
        method = Image.Quantize.FASTOCTREE if image.mode == 'RGBA' else Image.Quantize.MEDIANCUT
        image = image.quantize(colours, method=method, dither=Image.Dither.NONE)
    image.save(path, optimize=True)
    return Path(path).stat().st_size


SPILL = dict(curry='sign', sea='sign', fabric='sign2', udon='sign2', chicken='sign2', stat='sign')      # show.png 放满了，这几张借招牌图集的空处


def build(folder, workers=4):
    """画完全部贴图写进 folder，返回 UV 登记表。"""
    keys = list(S.ALL)
    jobs = [('signs', keys[i::4]) for i in range(4)] + [(k, None) for k in ('show', 'wall', 'ground', 'windows', 'leaves', 'details', 'screen', 'glass', 'roof')]
    painted, done = {}, {}
    with ProcessPoolExecutor(workers) as pool:
        for kind, out, missing in pool.map(_run, jobs):
            if missing:
                print('  花体字库缺字，已用黑体补：', missing)
            if kind == 'signs':
                painted.update(out)
            else:
                done[kind] = out
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    reg, sheets = {}, {}
    paint = Atlas(SIZE)
    for k, v in PALETTE.items():
        paint.add('c:' + k, swatch(v))
    for i, (k, v) in enumerate(PLASTER.items()):
        paint.add('pl:' + k, plaster(v, 100 + i))
    for k, v in done['details'].items():
        paint.add('d:' + k, v)
    sign, sign2 = Atlas(SIZE), Atlas(SIZE)
    for k in keys:
        atlas, im = painted[k]
        dict(sign=sign, sign2=sign2, paint=paint)[atlas].add('s:' + k, im)
    window, shown = Atlas(1024), Atlas(SIZE)
    for k, v in done['windows'].items():
        window.add('w:' + k, v)
    for k, v in done['show'].items():                       # 招牌图集夜里更亮，排进去的橱窗先压暗一档
        if k in SPILL:
            dict(sign=sign, sign2=sign2)[SPILL[k]].add('sh:' + k, v.point(lambda p: int(p * .84)))
        else:
            shown.add('sh:' + k, v)
    leaf = Atlas(1024, mode='RGBA')
    for k, v in done['leaves'].items():
        leaf.add('lf:' + k, v)
    for name, atlas, mat in (('paint', paint, 'M_Paint'), ('sign', sign, 'M_Sign'), ('sign2', sign2, 'M_Sign2'), ('window', window, 'M_Window'), ('show', shown, 'M_Show'), ('leaf', leaf, 'M_Leaf')):
        image, rects, used = atlas.pack()
        sheets[name] = image
        for k, rect in rects.items():
            reg[k] = dict(mat=mat, rect=rect)
        print(f'  {name}.png 用了 {used:.0%}')
    for name, prefix, mat in (('wall', 'st:', 'M_Wall'), ('ground', 'g:', 'M_Ground')):
        image, table = done[name]
        sheets[name] = image
        for k, t in table.items():
            reg[prefix + k] = dict(mat=mat, **t)
    lamp = np.zeros((64, 64, 3), np.uint8)
    for i, (k, v) in enumerate(LAMP.items()):
        x, y = i % 4 * 16, i // 4 * 16
        lamp[y:y + 16, x:x + 16] = rgb(v)
        reg['l:' + k] = dict(mat='M_Lamp', rect=((x + 5) / 64, 1 - (y + 11) / 64, (x + 11) / 64, 1 - (y + 5) / 64))
    sheets['lamp'] = Image.fromarray(lamp)
    sheets['screen'], sheets['glass'], sheets['roof'] = done['screen'], done['glass'], done['roof']
    reg['screen'] = dict(mat='M_Screen', rect=(0, 0, 1, 1))
    sizes = {name: save_png(im, folder / f'{name}.png', None) for name, im in sheets.items()}
    print('  贴图合计 %.2f MB：' % (sum(sizes.values()) / 1e6), {k: round(v / 1e6, 2) for k, v in sizes.items()})
    return reg


if __name__ == '__main__':
    import sys
    reg = build(sys.argv[1])
    Path(sys.argv[2]).write_text(json.dumps(reg))
