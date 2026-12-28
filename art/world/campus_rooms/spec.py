"""campus_rooms 的共用数据：房间 id、配色、材质表、图集排布。不依赖 bpy 和 PIL，几何和贴图两边都读它。"""
from pathlib import Path
import os, random

KEY = 'campus_rooms'
HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
OUT = Path(os.environ.get('CR_OUT') or REPO / 'game/Assets/SystemPrompt/Resources/World' / KEY)
TEX = OUT / 'tex'
ROOMS = ['corridor_2f', 'classroom_2c', 'council', 'library', 'infirmary']
SEED = 20260408          # 4 月 8 日，主角醒来的那个早上

# ---------------------------------------------------------------- 配色（palette.png，16×16 格，每格上亮下暗）
PAL = dict(
    white='#FBFAF7', cream='#F6EAD2', ivory='#FFF5E3', paper='#FDF9EF', beige='#E9D9BE', sand='#DCC7A3', milk='#F3EEE4', shell='#F9EFE4',
    grey1='#E8EAF0', grey2='#D0D5E0', grey3='#B1B8C9', grey4='#8D95AB', grey5='#69718A', slate='#4C5474', ink='#333955', black='#34384E',
    alum='#DDE2EB', alumd='#BCC4D3', steel='#C8CFDD', chrome='#F0F3F8', deskblue='#A3AFC4', deskgrey='#8B97B0', rubber='#3F445B', silver='#DADFEB',
    sky='#9CC8EE', sky2='#C4E0F6', blue='#5D90D8', navy='#2F406A', navy2='#40588C', denim='#6F90C6', ice='#DDECFA', deep='#2C4A8A',
    term='#3FBF7F', mint='#BCE5D6', mint2='#DDF3EA', green='#6DB487', leafg='#83C06F', leafd='#559768', board='#2E6B58', board2='#3F7F69',
    sage='#AFC8A8', olive='#92A162', sakura='#F6C6D6', sakura2='#FBE2E9', rose='#E98FAE', coral='#F08470', red='#E0525C', redd='#BC3F50',
    orange='#F2995C', claude='#C4622D', amber='#F6BA52', yellow='#FAD96C', cheese='#FFEBA8', lav='#C9BFE8', lav2='#E6E0F6', lavd='#8E7FC8',
    plum='#6B5AA0', tan='#CBA070', brown='#A8784F', brownd='#7C5443', walnut='#8B5D45', cork='#DDB483', cardboard='#DAB182', cardboardd='#C0945F',
    soil='#7D5D50', leather='#9C5E40', stone1='#EBE1CE', stone2='#D8CBB4', stoned='#BFAF98', gold='#E5BC5E', goldl='#F6DF92', bronze='#CB9060',
    curtain='#FCF0D8', curtaind='#F1DDB9', curtainl='#D8CFF1', curtainld='#BFB3E2', curtainm='#CDEEE1', curtainmd='#A9D9C8', sheet='#F8FAFD', blanket='#BFE1EE',
    blanketd='#9ACBE0', pillow='#FFFFFF', frost='#E9F3F8', mirror='#DDEFF9', screen='#2C3352', lawn='#AEDB92', lawnd='#8CC47F', hedge='#74B477',
    path='#EDE3D0', whale='#5571AE', whaled='#3D5590', whaleb='#DDE9FA', rice='#FFFFFF', chalkp='#F7B9CB', chalky='#FBE58B', chalkb='#A9D4F2', skirt='#CBB79A',
    wainw='#EFE7D8', wainl='#E3DEF2', wainm='#CFE9DE', trimw='#FFFDF6', honey='#E2AE72', honeyd='#C98F57', birch='#F0DCBB', birchd='#DCC199', teak='#B97F54',
    lampshade='#FFF3D6', tealine='#7FB7C9', bluegrey='#C3CEDF', hallline='#8FB3CF', hallbase='#D9D3C8', petal='#FBD3DF', terracotta='#D98B66', terracottad='#BE7352', potw='#F4F1EA',
    velvet='#4E6FA8', velvetd='#3B5788', carpet='#8C3F4F', carpetd='#6F2F42', carpetg='#3E6B5A', brass='#D8AE5C', brassd='#B98C41', noir='#454A63', lockg='#C9D6E2', lockgd='#A9BACB',
)
PAL_N = 16
PAL_KEYS = list(PAL)
assert len(PAL_KEYS) <= PAL_N * PAL_N


def pal_uv(name, t=.5, u=.5):
    """调色板格子里的 UV。t 0 在格子底（暗），1 在格子顶（亮）。"""
    i = PAL_KEYS.index(name)
    c, r = i % PAL_N, i // PAL_N
    m = .14
    return ((c + m + (1 - 2 * m) * u) / PAL_N, 1 - (r + 1 - m - (1 - 2 * m) * t) / PAL_N)


# ---------------------------------------------------------------- 材质
def _m(kind, color='#FFFFFF', shade='#BDB3D9', tex=None, night=0, **k):
    d = dict(kind=kind, color=color, shade=shade)
    if tex:
        d['tex'] = tex
    d['night'] = night
    d.update(k)
    return d


MATS = {
    'M_Paint': _m('opaque', tex='palette.png', shade='#E4E3F0'),
    'M_Cloth': _m('opaque', tex='palette.png', shade='#F3E8EC'),      # 窗帘、床单：透光，背光面也亮
    'M_Honey': _m('opaque', '#F3BE82', '#D9AB98', 'wood.png'),
    'M_Birch': _m('opaque', '#FFEFD6', '#E6D6DA', 'wood.png'),
    'M_Walnut': _m('opaque', '#BC8661', '#AA7C76', 'wood.png'),
    'M_Wall': _m('opaque', '#FCF3E3', '#EDE2E8', 'wall.png'),
    'M_WallLilac': _m('opaque', '#F6F3FC', '#E2DCF3', 'wall.png'),
    'M_WallMint': _m('opaque', '#F7FBF6', '#DFE7F0', 'wall.png'),
    'M_Ceil': _m('opaque', '#FDFAF5', '#EFE9F1', 'ceil.png'),
    'M_Stone': _m('opaque', '#FFFFFF', '#E1D8E6', 'stone.png'),
    'M_FloorWood': _m('ground', '#FFFFFF', '#D4BDCA', 'floor_wood.png'),
    'M_FloorHall': _m('ground', '#FBF0DC', '#D8CDDC', 'floor_tile.png'),
    'M_FloorLilac': _m('ground', '#E9E5F5', '#CAC3E6', 'floor_tile.png'),
    'M_FloorMint': _m('ground', '#E4F2EA', '#C9D3E6', 'floor_tile.png'),
    'M_FloorLib': _m('ground', '#FFFFFF', '#C8B3C8', 'floor_lib.png'),
    'M_Books': _m('opaque', tex='books.png', shade='#DDD6EB'),
    'M_Leaf': _m('cutout', tex='leaf.png', shade='#C6C9E4'),
    'M_Glass': _m('glass', '#E6F5FF', '#D3E2F8', alpha=.14),
    'M_View': _m('opaque', '#FFFFFF', '#FFFFFF', 'view.png'),
    'M_Lamp': _m('lamp', '#FFF8E8', '#FFF0DC', night=2.2),
    'M_Sign': _m('sign', tex='sign.png', shade='#E4DDF2', night=1.4),
}
for _r in ROOMS:
    MATS['M_Print_' + _r] = _m('opaque', tex=f'print_{_r}.png', shade='#DAD2E9')

# 单张的薄片：不进图集，各有一张贴图、一个 FBX，摆进房间盖在原来的印刷品前面。
# 名字 -> (宽、高（米），每米像素，画在哪间房的 prints 里，目录里的名字，四角的遮蔽：左下 右下 右上 左上)
BOARD_AO = (.84314, .85098, .88627, .89804)                             # 教室黑板烘出来的四个角（classroom_2c.fbx 的顶点色），盖上去明暗一样
SHEETS = dict(
    board_first=(3.90, 1.20, 520, 'classroom_2c', '黑板：4 月 7 日早上班会', BOARD_AO),
    board_proof=(3.90, 1.20, 520, 'classroom_2c', '黑板：4 月 7 日第二节数学', BOARD_AO),
)
for _s in SHEETS:
    MATS['M_Print_' + _s] = _m('opaque', tex=f'{_s}.png', shade='#DAD2E9')

# ---------------------------------------------------------------- 印刷品：名字 -> (宽米, 高米, 每米像素)
PRINTS = {
    'corridor_2f': dict(
        plate_2a=(.44, .20, 640), plate_2b=(.44, .20, 640), plate_2c=(.80, .26, 640), plate_council=(.70, .24, 640), plate_stair=(.50, .24, 600),
        p_symb=(.60, .84, 640), p_sakura=(.42, .594, 700), p_club=(.50, .70, 700), p_run=(.42, .594, 700), p_maint=(.42, .594, 700), p_token=(.42, .594, 700),
        n_exam=(.42, .30, 900), n_lost=(.30, .42, 900), n_menu=(.30, .42, 900), n_books=(.30, .42, 900), news=(.42, .594, 900), map=(.60, .42, 800),
        board_head=(1.3, .2, 480), hydrant=(.62, .80, 560), ext=(.20, .30, 640), water=(.30, .20, 700), clock=(.40, .40, 720), sink=(.42, .30, 700), suggest=(.24, .16, 900),
        flag0=(.18, .23, 560), flag1=(.18, .23, 560), flag2=(.18, .23, 560), flag3=(.18, .23, 560), flag4=(.18, .23, 560), flag5=(.18, .23, 560), flag6=(.18, .23, 560),
        box=(.46, .34, 640), box2=(.46, .34, 640), art0=(.42, .32, 600), art1=(.42, .32, 600), art2=(.42, .32, 600), art3=(.42, .32, 600),
        photo0=(.30, .20, 700), photo1=(.30, .20, 700), photo2=(.30, .20, 700), award0=(.30, .42, 640), award1=(.30, .42, 640),
        tag0=(.14, .055, 900), tag1=(.14, .055, 900), tag2=(.14, .055, 900), tag3=(.14, .055, 900), tag4=(.14, .055, 900), tag5=(.14, .055, 900), tag6=(.14, .055, 900), tag7=(.14, .055, 900), tag8=(.14, .055, 900), tag9=(.14, .055, 900),
        case_head=(1.2, .16, 600), welcome=(.60, .84, 640), mirror_note=(.30, .12, 800), bin0=(.26, .16, 640), bin1=(.26, .16, 640), bin2=(.26, .16, 640), keepright=(.90, .30, 420), umbrella=(.40, .12, 700), ward=(.30, .42, 700)),
    'classroom_2c': dict(
        board=(3.90, 1.20, 510), head=(1.44, .26, 520), timetable=(.84, .60, 800), duty=(.50, .70, 800), rules=(.42, .594, 800), seats=(.50, .36, 800),
        p_ask=(.42, .594, 800), p_ai=(.42, .594, 800), calendar=(.36, .48, 800), motto=(1.30, .32, 480), clock=(.40, .40, 720), charge=(.36, .24, 760),
        art0=(.32, .24, 640), art1=(.32, .24, 640), art2=(.32, .24, 640), art3=(.32, .24, 640), art4=(.32, .24, 640),
        **{f'name{i}': (.24, .08, 900) for i in range(15)}, debug=(.13, .055, 1000),
        book_claude=(.16, .22, 900), book_math=(.18, .25, 560), book_ai=(.18, .25, 560), note0=(.18, .25, 560), note1=(.18, .25, 560), test=(.21, .297, 640), form=(.21, .297, 700), sticky=(.08, .08, 800),
        plate=(.44, .20, 640), birthday=(.42, .594, 640), clean=(.30, .14, 700), fish=(.24, .12, 700), photo0=(.36, .25, 700), photo1=(.36, .25, 700), lunch=(.20, .10, 800)),
    'council': dict(
        white=(2.20, 1.12, 700), org=(.70, .50, 760), cert0=(.42, .30, 700), cert1=(.42, .30, 700), cert2=(.42, .30, 700), emblem=(.52, .52, 640), flag=(.90, .60, 460),
        president=(.34, .09, 1000), eval=(.21, .297, 1000), file=(.24, .32, 800), paper0=(.21, .297, 700), paper1=(.21, .297, 700), paper2=(.21, .297, 700), calendar=(.24, .18, 900),
        rug=(2.40, 1.80, 240), photo0=(.36, .25, 700), photo1=(.36, .25, 700), plate=(.70, .24, 640), clock=(.40, .40, 720), rulebook=(.18, .25, 640), box0=(.24, .10, 700), box1=(.24, .10, 700), box2=(.24, .10, 700),
        list=(.30, .42, 800), motto=(1.50, .36, 480), tea=(.24, .12, 700), map=(.90, .64, 520)),
    'library': dict(
        **{f'call{i}': (.46, .17, 640) for i in range(12)}, desk=(.90, .22, 620), quiet=(.42, .30, 760), hours=(.42, .594, 760), pick=(.50, .70, 720), back=(.50, .16, 720),
        **{f'drawer{i}': (.10, .045, 900) for i in range(12)}, rug=(3.20, 2.40, 200), runner=(1.60, 1.60, 220), map=(1.80, 1.10, 420), port0=(.60, .80, 420), port1=(.60, .80, 420), port2=(.90, .64, 420), port3=(.90, .64, 420),
        open0=(.42, .28, 860), open1=(.42, .28, 860), globe=(.70, .35, 620), new=(.30, .42, 760), news=(.40, .56, 640), note=(.08, .08, 900), search=(.40, .16, 700), tower=(.60, .20, 640), poster0=(.42, .594, 700), poster1=(.42, .594, 700), mum=(.16, .22, 900), stamp=(.30, .10, 760), clock=(.60, .60, 520)),
    'infirmary': dict(
        eye=(.50, .90, 700), height=(.14, 1.50, 520), wash=(.42, .594, 700), sleep=(.42, .594, 700), check=(.50, .70, 720), aid=(.42, .594, 700), sched=(.44, .32, 820), log=(.21, .297, 1000), card=(.21, .297, 700),
        dial=(.26, .26, 720), cross=(.30, .30, 560), calendar=(.30, .40, 720), body=(.50, .70, 640), quiet=(.36, .20, 700), plate=(.44, .20, 640), clock=(.40, .40, 720), ice=(.24, .12, 700), bed0=(.16, .08, 900), bed1=(.16, .08, 900),
        **{f'med{i}': (.15, .10, 900) for i in range(18)}, linen=(.24, .12, 700), rug=(1.60, 1.60, 260), art0=(.42, .32, 600), art1=(.42, .32, 600)),
}
PRINT_SIZE = {'corridor_2f': (2048, 2048), 'classroom_2c': (2048, 2048), 'council': (2048, 2048), 'library': (2048, 2048), 'infirmary': (2048, 2048)}


def pack(room):
    """MaxRects 装箱，返回 名字 -> 像素矩形 (x, y, w, h)，y 从上往下。件与件之间留 6 像素。"""
    W, H = PRINT_SIZE[room]
    pad = 6
    items = sorted(((n, round(w * d / 2) * 2, round(h * d / 2) * 2) for n, (w, h, d) in PRINTS[room].items()), key=lambda t: (-max(t[1], t[2]), -t[1] * t[2], t[0]))
    free, out = [(pad, pad, W - pad, H - pad)], {}
    for n, w, h in items:
        w2, h2 = w + pad, h + pad
        best = min(((min(fw - w2, fh - h2), max(fw - w2, fh - h2), fy, fx) for fx, fy, fw, fh in free if fw >= w2 and fh >= h2), default=None)
        assert best, (room, n, '图集放不下')
        x, y = best[3], best[2]
        out[n] = (x, y, w, h)
        cut = []
        for fx, fy, fw, fh in free:
            if x >= fx + fw or x + w2 <= fx or y >= fy + fh or y + h2 <= fy:
                cut.append((fx, fy, fw, fh))
                continue
            if x > fx:
                cut.append((fx, fy, x - fx, fh))
            if x + w2 < fx + fw:
                cut.append((x + w2, fy, fx + fw - x - w2, fh))
            if y > fy:
                cut.append((fx, fy, fw, y - fy))
            if y + h2 < fy + fh:
                cut.append((fx, y + h2, fw, fy + fh - y - h2))
        cut = sorted(set(cut))
        free = [a for a in cut if not any(b != a and b[0] <= a[0] and b[1] <= a[1] and b[0] + b[2] >= a[0] + a[2] and b[1] + b[3] >= a[1] + a[3] for b in cut)]
    return out


_rects = {}


def print_uv(room, name):
    """印刷品在图集里的 UV 矩形 (u0, v0, u1, v1) 和真实尺寸。"""
    if room not in _rects:
        _rects[room] = pack(room)
    x, y, w, h = _rects[room][name]
    W, H = PRINT_SIZE[room]
    e = .6
    return ((x + e) / W, 1 - (y + h - e) / H, (x + w - e) / W, 1 - (y + e) / H), PRINTS[room][name][:2]


# ---------------------------------------------------------------- 书脊图集（books.png 2048×2048，六行，每米 1400 像素）
BOOK_W, BOOK_H, BOOK_PPM = 2048, 2048, 1400
BOOK_ROW_H = 336
BOOK_STYLES = ['novel', 'text', 'classic', 'tech', 'thin', 'binder']
BOOK_WIDTHS = dict(novel=(36, 62), text=(52, 88), classic=(58, 96), tech=(50, 90), thin=(26, 48), binder=(86, 112))


def book_rows():
    rng = random.Random(SEED + 5)
    rows = []
    for r, st in enumerate(BOOK_STYLES):
        a, b = BOOK_WIDTHS[st]
        x, row = 0, []
        while x < BOOK_W:
            w = rng.randint(a, b)
            if BOOK_W - x - w < a:
                w = BOOK_W - x
            row.append((x, x + w))
            x += w
        rows.append(row)
    return rows


BOOKS = book_rows()


def book_uv(row, x0, x1):
    y1 = 1 - (row * 341 + 2) / BOOK_H
    y0 = 1 - (row * 341 + 2 + BOOK_ROW_H) / BOOK_H
    return x0 / BOOK_W, y0, x1 / BOOK_W, y1


PAGES_UV = (.5, 1 - 2047.0 / 2048)        # 最底下两行像素是书页色，给书顶用

# ---------------------------------------------------------------- 叶片图集（leaf.png 2048×1024，像素矩形，y 从上往下）
LEAF_W, LEAF_H = 2048, 1024
LEAF = dict(
    sakura1=(0, 0, 1024, 512), sakura2=(0, 512, 1024, 512), ivy1=(1024, 0, 192, 512), ivy2=(1216, 0, 192, 512), twig1=(1408, 0, 256, 256), twig2=(1408, 256, 256, 256), fern=(1664, 0, 384, 256),
    bush=(1024, 512, 512, 320), crown=(1536, 512, 512, 512), mum=(1664, 256, 128, 128), rose=(1792, 256, 128, 128), leaf1=(1664, 384, 192, 128), leaf2=(1856, 384, 192, 128),
    petal1=(1920, 256, 64, 64), petal2=(1984, 256, 64, 64), petal3=(1920, 320, 64, 64), petal4=(1984, 320, 64, 64), grass=(1024, 832, 256, 192), tulip=(1280, 832, 256, 192))


def leaf_uv(name):
    x, y, w, h = LEAF[name]
    e = 1
    return (x + e) / LEAF_W, 1 - (y + h - e) / LEAF_H, (x + w - e) / LEAF_W, 1 - (y + e) / LEAF_H


# ---------------------------------------------------------------- 发光件图集（sign.png 1024×512）
SIGN_W, SIGN_H = 1024, 512
SIGN = dict(exit=(0, 0, 384, 128), exit2=(0, 128, 384, 128), laptop=(384, 0, 320, 200), search=(704, 0, 320, 200), info=(384, 200, 320, 180), scale=(704, 200, 160, 80), digital=(864, 200, 160, 80),
            water=(704, 280, 160, 100), phone=(864, 280, 80, 160), greenlamp=(0, 256, 64, 64), warm=(64, 256, 64, 64), red=(128, 256, 64, 64), amber=(192, 256, 64, 64), term=(256, 256, 64, 64), blue=(320, 256, 64, 64), eval=(0, 320, 320, 192), nurse=(384, 380, 320, 132))


def sign_uv(name):
    x, y, w, h = SIGN[name]
    e = 1.5
    return (x + e) / SIGN_W, 1 - (y + h - e) / SIGN_H, (x + w - e) / SIGN_W, 1 - (y + e) / SIGN_H


# ---------------------------------------------------------------- 窗外远景（view.png 2048×1024，左右可以接上）
VIEW_DEG = 135.0                          # 一张图横着是多少度
VIEW_LOW, VIEW_MID, VIEW_TOP = -22.0, 32.0, 85.0


def view_v(e):
    """仰角（度）-> v。地平线上下 54 度占八成高度，剩下的给天空。"""
    e = max(VIEW_LOW, min(VIEW_TOP, e))
    return (e - VIEW_LOW) / (VIEW_MID - VIEW_LOW) * .8 if e <= VIEW_MID else .8 + (e - VIEW_MID) / (VIEW_TOP - VIEW_MID) * .2


if __name__ == '__main__':
    for r in ROOMS:
        p = pack(r)
        W, H = PRINT_SIZE[r]
        print(r, len(p), 'items', round(sum(w * h for _, _, w, h in p.values()) / W / H, 3), 'bottom', max(y + h for _, y, _, h in p.values()), '/', H)
    print('books', [len(b) for b in BOOKS], 'mats', len(MATS))
