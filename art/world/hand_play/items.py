"""十八件道具：贴图和模型。

坐标照 kit：+Z 朝上，正面朝 -Y，单位米；进 Unity 是 (-x, z, -y)。原点就是手握的地方，吉他贝斯的原点是上胸骨的关节。
"""
from pathlib import Path
import paint
from paint import REG, art, grain, mix, shift
from parts import *

LIST = 'guitar_electric bass_electric drumstick mic_hand glowstick glowstick_pink basketball shuttle_racket chess_knight gamepad fishing_rod knitting megaphone camera_dslr balloon_dog phone_case_a phone_case_b phone_case_c'.split()
FLOAT, KNOT = {}, {}         # 检查时放过的件和原因：有意悬空的、有意互相穿插的

# ---------------------------------------------------------------- 图集：参照那套的区域全不要，颜色只留用到的

for n in set(REG) - {'_palette', '_glows'}:
    del REG[n]
paint.PAL.update(maple=('#F2CF98', 'W'), abyss=('#33509E', 'B'), powder=('#A9D3F5', 'B'))
paint.GLOW = dict(g_mint='#7DF5C8', g_pink='#FF9CC8', g_white='#FFFFFF')
CELLS = 'slate! rubber! cream! white! pearl! grey1 grey2 grey3 navy navy! ink ink! red! crimson sakura! pink! rose! yellow! orange! sky! powder! abyss! mint! maple chestnut forest butter rubber steel gold'.split()
paint.cells = lambda: [(n, *paint.PAL[n.rstrip('!')], .12 if n[-1] != '!' else 1., 0.) for n in CELLS]
paint.CN = 16
REG['_palette'].update(w=paint.CW * paint.CN, h=paint.CH * -(-len(CELLS) // paint.CN))
REG['_glows'].update(w=paint.CW * len(paint.GLOW))
if not Path(paint.FD).exists():          # 本机没有 Noto，目录图上的字换冬青黑体
    paint.FONT = dict.fromkeys(paint.FONT, ('/System/Library/Fonts/Hiragino Sans GB.ttc', 2)) | dict(sr=('/System/Library/Fonts/Hiragino Sans GB.ttc', 0))


def frets(name, scale, x0, w, base):
    """指板：左边是琴身那头，品丝按十二平均律排，圆点落在 3 5 7 9 12 15 17 19 21 品。"""
    @art(name, w, 40, 'paint')
    def _(c):
        grain(c, base, shift(base, dv=-.10), shift(base, dv=.08), 4, 7)
        at = lambda n: (scale * 2 ** (-n / 12) - x0) / (scale - x0) * w
        for n in range(1, 25):
            if 3 < at(n) < w - 2:
                c.line([(at(n) + 1, 0), (at(n) + 1, 40)], shift(base, dv=-.16), 1.2, cap=False).line([(at(n), 0), (at(n), 40)], '#DDE3F2', 1.8, cap=False)
        for n in (3, 5, 7, 9, 12, 15, 17, 19, 21):
            x = (at(n) + at(n - 1)) / 2
            for y in ((11, 29) if n == 12 else (20,)):
                if x > 6:
                    c.ell(x, y, 3.1, None, '#FFF7E6')


frets('fret_g', .600, .176, 420, '#7A4A34')
frets('fret_b', .700, .206, 420, '#5C3A34')


@art('maple', 256, 80, 'paint')
def _(c):
    grain(c, '#F2CF98', '#DDB273', '#FCE6BE', 3, 12)


@art('cork', 96, 48, 'paint')
def _(c):
    c.rect(0, 0, 96, 48, '#E8BE8C').noise(.04, 12, 5)
    q = np.random.default_rng(6)
    for _ in range(46):
        x, y, r = q.uniform(0, 96), q.uniform(0, 48), q.uniform(.8, 2.4)
        c.ell(x, y, r, r * .6, '#C08E5C' if q.random() < .7 else '#F6D9AE')


@art('pickup', 128, 32, 'paint')
def _(c):
    c.grad(0, 0, 128, 32, ['#FFFFFF', '#F1F0FA'])
    for i in range(6):
        c.ell(14 + i * 20, 16.8, 5.6, None, '#A8AECB').ell(14 + i * 20, 16, 4.8, None, '#E9EEFA')


@art('strap_g', 64, 128, 'paint')
def _(c):       # 吉他背带，上下能接
    c.rect(0, 0, 64, 128, '#343B68').rect(5, 0, 8, 128, '#9CCBF1').rect(56, 0, 59, 128, '#9CCBF1')
    c.poly([(32 + a, 32 - b) for a, b in star(5, 11, 5.3)], '#FFD54F').sakura(32, 96, 12, '#F9C4D5', '#F08FB4')


@art('strap_b', 64, 128, 'paint')
def _(c):       # 贝斯和相机的背带
    c.rect(0, 0, 64, 128, '#FFF3DC')
    for x, q in ((7, '#F2608E'), (14, '#5CB8F2'), (46, '#5CB8F2'), (53, '#F2608E')):
        c.rect(x, 0, x + 4, 128, q)


for n, q in dict(wrap_w='#FBFBFF', wrap_p='#F9BDD0', wrap_s='#8EC8F2').items():
    @art(n, 48, 48, 'paint')
    def _(c, q=q):       # 缠带：一圈一道斜缝，上下左右都能接
        c.rect(0, 0, 48, 48, q)
        for i in (-48, 0, 48):
            c.poly([(-2, 50 + i), (50, -2 + i), (50, 5 + i), (-2, 57 + i)], shift(q, ds=.06, dv=-.10)).line([(-2, 50 + i), (50, -2 + i)], shift(q, ds=.12, dv=-.24), 2, cap=False)


@art('grille', 64, 128, 'paint')
def _(c):       # 话筒网头，左右上下都能接
    c.rect(0, 0, 64, 128, '#7C86A8')
    for i in range(-16, 24):
        for s in (-1, 1):
            c.line([(i * 8, 0 if s > 0 else 128), (i * 8 + 128, 128 if s > 0 else 0)], '#C9D2E8' if s > 0 else '#EEF2FC', 2.6, cap=False)


@art('knurl', 64, 24, 'paint')
def _(c):       # 防滑纹，左右能接
    c.rect(0, 0, 64, 24, '#25273F')
    for x in range(0, 64, 8):
        c.rect(x, 0, x + 5, 24, '#40456A').rect(x, 0, x + 1.6, 24, '#666E96')


@art('hide', 64, 64, 'paint')
def _(c):       # 相机蒙皮，四边能接
    c.rect(0, 0, 64, 64, '#2A2C47')
    for y in range(0, 65, 8):
        for x in range(0, 65, 8):
            c.ell(x + (y // 8 % 2) * 4, y, 3.1, 2.8, '#3B3F62').ell(x + (y // 8 % 2) * 4 - .7, y - .8, 1.4, 1.1, '#525882')


@art('lens', 96, 96, 'paint')
def _(c):       # 镀膜镜片
    q = ['#181B38', '#2A2F6B', '#4B45A6', '#5E86DC', '#7FDCE6']
    for i, r in enumerate(np.linspace(68, 0, 40)):
        x = i / 39 * 3.999
        c.ell(48, 48, r, None, mix(q[int(x)], q[int(x) + 1], x % 1))
    c.glaze(lambda L: L.poly([(14, 36), (42, 8), (57, 11), (20, 49)], '#FFFFFF'), .6, 1.5)
    c.glaze(lambda L: L.ell(67, 68, 10, 6, '#FFB6E0'), .8, 1.5)


@art('dial', 64, 64, 'paint')
def _(c):       # 相机模式转盘
    c.rect(0, 0, 64, 64, '#2F3252').ell(32, 32, 9, None, '#4A5078')
    for i in range(8):
        a = i * TAU / 8
        c.ell(32 + 21 * math.sin(a), 32 - 21 * math.cos(a), 4.4 if i else 5.6, None, ('#7DDFB4', '#F4F7FF', '#9FA7C0', '#F4F7FF', '#FF9DBB', '#F4F7FF', '#9FA7C0', '#F4F7FF')[i])


for n, a, b, k in (('knit_y', '#FFD873', '#E9A545', '#FFECAE'), ('knit_w', '#FFF6E2', '#DDB98E', '#FFFFFF')):
    @art(n, 48, 48, 'paint')
    def _(c, a=a, b=b, k=k):       # 平针：两列两行 V 字，四边能接
        c.rect(0, 0, 48, 48, b)
        for x in (0, 24):
            for y in range(-24, 72, 24):
                for s in (-1, 1):
                    P = [(x + 12 + s * 1.2, y + 21), (x + 12 + s * 5.2, y + 9), (x + 12 + s * 10.4, y - 3)]
                    c.brush(P, a, 10.4, 10.4, 6, .22).brush([(p + s * -1.2, q - 1) for p, q in P], k, 3.2, 3.2, 6, .3)


@art('balloon', 48, 96, 'paint')
def _(c):       # 气球一节：u 绕一圈，中间朝着镜头；两头收口处深，左上一道高光
    c.grad(0, 0, 48, 96, [(0, '#8ABCE9'), (.10, '#9ECDF4'), (.35, '#B8DDFA'), (.62, '#ABD5F6'), (.90, '#98C9F1'), (1, '#86B9E8')])
    c.glaze(lambda L: L.rect(0, 0, 8, 96, '#6BA3DA').rect(40, 0, 48, 96, '#6BA3DA'), .30, 4)
    c.brush([(17, 25), (15.5, 34), (16.5, 44)], '#FFFFFF', 3.6, 2.6, tip=.35).ell(18.2, 51, 1.3, 2.0, '#FFFFFF')


def screen(c, a, b, bar='#FFFFFF'):
    """亮着的屏：渐变底、顶上的状态条、底下的横条。四周留一圈黑边。"""
    c.rect(0, 0, c.w, c.h, '#20233C')
    c.grad(7, 7, c.w - 7, c.h - 7, [a, b])
    c.rect(c.w / 2 - 17, 13, c.w / 2 + 17, 20, '#20233C', r=3.5).rect(14, 14, 32, 19, bar, r=2).rect(c.w - 30, 14, c.w - 14, 19, bar, r=2)
    c.rect(c.w / 2 - 22, c.h - 14, c.w / 2 + 22, c.h - 11, bar, r=1.5)
    return c


@art('scr_a', 148, 312, 'glow')
def _(c):       # 聊天
    screen(c, '#FFF4DE', '#FFE4EC', '#C9A6B4')
    c.rect(7, 26, 141, 50, '#FFFFFF').ell(24, 38, 8, None, '#FFC46B').rect(38, 34, 92, 42, '#E3C4CE', r=4)
    y = 62
    for me, w, h, n in ((0, 78, 26, 1), (1, 62, 22, 1), (0, 92, 38, 2), (1, 84, 38, 2), (0, 54, 22, 1), (1, 70, 24, 1)):
        x = 133 - w if me else 30
        c.rect(x, y, x + w, y + h, '#7FDDB0' if me else '#FFFFFF', r=9)
        if not me:
            c.ell(18, y + 9, 7, None, '#FFC46B')
        for k in range(n):
            c.rect(x + 9, y + 9 + k * 13, x + w - 9 - k * 22, y + 14 + k * 13, '#3FA878' if me else '#D8B7C4', r=2.5)
        y += h + 9
    c.rect(14, 276, 116, 292, '#FFFFFF', r=8).ell(128, 284, 8, None, '#FF9DBB')


@art('scr_b', 148, 312, 'glow')
def _(c):       # 听歌：夜海封面、进度条、三个按钮
    screen(c, '#3E56B8', '#7A5BC4', '#DCE6FF')
    c.grad(22, 40, 126, 144, ['#2A3580', '#4E7BD8', '#8FD3F4']).ell(98, 66, 12, None, '#FFF1B8')
    c.whale(74, 104, 62, '#F4F8FF', '#CFE2FF', '#2A3580', spout='#F4F8FF').rect(22, 40, 126, 144, None, '#FFFFFF', 3, r=4)
    c.rect(22, 160, 98, 169, '#FFFFFF', r=4).rect(22, 176, 72, 183, '#B9C6F6', r=3.5).ell(120, 170, 6, None, '#FF8FB8')
    c.rect(22, 202, 126, 206, '#8C9BE6', r=2).rect(22, 202, 78, 206, '#8CF7D2', r=2).ell(78, 204, 5, None, '#FFFFFF')
    c.ell(74, 242, 17, None, '#FFFFFF').poly([(68, 233), (68, 251), (84, 242)], '#5A6AD0')
    for s in (-1, 1):
        c.poly([(74 + s * 32, 235), (74 + s * 32, 249), (74 + s * 43, 242)], '#DCE6FF').rect(74 + s * 44 - 1.5, 235, 74 + s * 44 + 1.5, 249, '#DCE6FF')
    for i, h in enumerate((9, 16, 7, 20, 12, 18, 8, 14, 10)):
        c.rect(27 + i * 11, 288 - h, 32 + i * 11, 288, '#A8F5DA', r=2)


@art('scr_c', 148, 312, 'glow')
def _(c):       # 刷照片：樱花树、爱心、下面两张小图
    screen(c, '#FFF7FB', '#FFE6F0', '#D79AB4')
    c.ell(24, 38, 8, None, '#FFB3CB').rect(38, 34, 86, 41, '#E8B9CB', r=3.5)
    c.grad(7, 54, 141, 190, ['#9FD8FA', '#DDF2FF', '#FFE3EC'])
    c.poly([(7, 176), (50, 168), (100, 172), (141, 164), (141, 190), (7, 190)], '#A5DDB0').brush([(70, 180), (74, 150), (66, 128)], '#8C6257', 11, 5).brush([(73, 150), (88, 134), (98, 124)], '#8C6257', 5, 3)
    for x, y, r, q in ((52, 118, 24, '#FFB9D0'), (84, 106, 28, '#FFC9DB'), (106, 124, 20, '#FFB3CB'), (68, 96, 20, '#FFD9E6')):
        c.ell(x, y, r, r * .8, q)
    c.petals(14, '#FF9DBE', 2.4, 4, 5, (14, 70, 134, 184))
    P = [(26 + 18 * a, 206 - 18 * b) for a, b in heart(1, 20)]
    c.poly(P, '#FF5D8F').ell(50, 205, 7, None, None, '#B98AA0', 2.4).rect(68, 202, 116, 208, '#E8B9CB', r=3)
    c.grad(12, 224, 71, 290, ['#FFD9A8', '#FF9D9D']).grad(77, 224, 136, 290, ['#C5B4F5', '#8FB6F5']).ell(41, 262, 13, None, '#FFF3C9').cloud(107, 256, 13)


@art('cam_scr', 120, 84, 'glow')
def _(c):       # 相机背屏：取到的景和对焦框
    c.rect(0, 0, 120, 84, '#20233C').grad(4, 4, 116, 80, ['#6FBCF2', '#CDEBFF', '#FFE8D2'])
    c.cloud(30, 26, 9).cloud(92, 20, 7).poly([(4, 60), (34, 46), (62, 58), (88, 44), (116, 56), (116, 80), (4, 80)], '#7CCB9A').ell(74, 52, 8, None, '#FF9DBB').ell(66, 57, 6, None, '#FFC4D8').ell(82, 57, 6, None, '#FFC4D8')
    for x, y, a, b in ((52, 36, 1, 1), (96, 36, -1, 1), (52, 70, 1, -1), (96, 70, -1, -1)):
        c.line([(x, y + 7 * b), (x, y), (x + 8 * a, y)], '#FFFFFF', 2)
    c.rect(9, 9, 30, 13, '#FFFFFF', r=2).ell(109, 11, 3, None, '#FF5D6C')


@art('case_a', 148, 312)
def _(c):       # 奶油白猫耳壳：猫脸、腮红和一串小爪印
    c.grad(0, 0, 148, 312, ['#FFFAEE', '#FFF3DC', '#F8E2C4'])
    c.glaze(lambda L: L.ell(36, 196, 15, 9, '#FF9DBB').ell(112, 196, 15, 9, '#FF9DBB'), .75, 2)
    for s in (-1, 1):
        c.ell(74 + s * 27, 178, 5.5, 7.5, '#4A3D5C').ell(74 + s * 27 - 1.6, 175, 1.9, 2.3, '#FFFFFF')
        for k in (0, 1):
            c.line([(74 + s * 46, 184 + k * 9), (74 + s * 64, 181 + k * 12)], '#B08B8E', 2)
        c.curve([(74, 190), (74 + s * 5, 196), (74 + s * 11, 191)], '#4A3D5C', 2.4)
    c.blob([(69, 184), (79, 184), (74, 190)], '#F07FA0')
    for x, y, r, t in ((38, 262, 11, -18), (76, 282, 9, 8), (112, 256, 11, 20)):
        a = math.radians(t)
        for u, v, q in ((0, 3, .62), (-9, -5, .30), (-3.4, -10, .32), (3.4, -10, .32), (9, -5, .30)):
            c.ell(x + (u * math.cos(a) - v * math.sin(a)) * r / 11, y + (u * math.sin(a) + v * math.cos(a)) * r / 11, r * q, r * q * .86, '#F6B7A6')


@art('case_b', 148, 312)
def _(c):       # 深蓝壳：月亮、星座连线、底下一圈浪
    c.grad(0, 0, 148, 312, ['#2A3370', '#34408A', '#4256AE'])
    c.ell(100, 148, 27, None, '#FFE08A').ell(89, 140, 24, None, '#303B80')
    L = [(24, 122), (48, 150), (36, 186), (66, 206), (104, 196)]
    c.line(L, '#7F90D8', 1.6)
    for (x, y), r in zip(L, (5, 7, 5, 8, 6)):
        c.poly([(x + a, y - b) for a, b in star(4, r, r * .34)], '#FFF6D6')
    q = np.random.default_rng(3)
    for _ in range(26):
        c.ell(q.uniform(8, 140), q.uniform(100, 236), q.uniform(.7, 1.5), None, '#B9C6F6')
    for i, (y, k) in enumerate(((252, '#4F6CC8'), (268, '#6E92E0'), (286, '#A5CDF5'))):
        c.poly([(x, y + 6 * math.sin(x / 148 * TAU * 2 + i * 2)) for x in range(0, 149, 4)] + [(148, 312), (0, 312)], k)


@art('case_c', 148, 312)
def _(c):       # 樱花粉壳：斜着一枝樱花，散着花瓣
    c.grad(0, 0, 148, 312, ['#FFD3E0', '#FCBDD0', '#F7A6C0'])
    c.brush([(-6, 292), (40, 246), (84, 214), (150, 168)], '#A06A78', 9, 4, tip=.02).brush([(58, 233), (66, 204), (60, 184)], '#A06A78', 5, 2.4)
    for x, y, r, t in ((40, 250, 21, 10), (92, 206, 24, 40), (60, 184, 15, 0), (126, 178, 15, 20), (112, 238, 13, 55)):
        c.sakura(x, y, r, '#FFFFFF', '#F2608E', t)
    c.petals(9, '#FFEAF1', 4, 6.5, 8, (10, 104, 138, 172)).petals(5, '#FFFFFF', 4, 6, 4, (70, 256, 140, 304))


# ---------------------------------------------------------------- 零件

def knob(r, h, c, n=12):
    return lathe(fillet([(0, 0, 0, 'bot'), (r, 0, 0, 'side'), (r * .9, h, r * .25, 'top'), (0, h)], 1), n).col(M(c) if c in ('gold', 'steel') else C(c, .3, .8))


def band(r, z0, z1, t, c, n=16):
    """套在杆上的一圈，r 是杆的半径，t 是厚。"""
    p = lathe([(r - .0004, z0), (r + t * .7, z0), (r + t, z0 + t * .4), (r + t, z1 - t * .4), (r + t * .7, z1), (r - .0004, z1)], n)
    return p.col(M(c) if c in ('gold', 'steel') else C(c, .35, .85))


def tape(R, region, n=14):
    """缠带：R 是 [(半径, 高度)]，每一段都从头铺一遍贴图。"""
    p = lathe(R, n, 60)
    for i in range(len(p.F)):
        v = [b for _, b in p.UV[i]]
        p.UV[i] = [(u, float(b > min(v) + 1e-9)) for u, b in p.UV[i]]
    return p.col(X(region))


def carry(R):
    """旋转体的标签写一次，一直管到下一个标签。"""
    t, P = 'side', []
    for q in R:
        t = q[2] if len(q) > 2 else t
        P.append((*q[:2], t))
    return P


def strip(Q, N, w):
    """贴着表面走的一圈窄带，只有朝外的一面。Q 是中线，N 是每点朝外的方向。"""
    a = unit(np.cross(N, np.roll(Q, -1, 0) - np.roll(Q, 1, 0))) * w / 2
    n = len(Q)
    p = Part(np.vstack([Q - a, Q + a]), [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)])
    p.solid = False
    return p


def inside(P, Q):
    """点 Q 在不在多边形 P 里。"""
    a, b, (x, y) = P, np.roll(P, -1, 0), Q.T[..., None]
    with np.errstate(all='ignore'):
        return (((a[:, 1] > y) != (b[:, 1] > y)) & (x < a[:, 0] + (b[:, 0] - a[:, 0]) * (y - a[:, 1]) / (b[:, 1] - a[:, 1]))).sum(1) % 2 == 1


def inlay(P, f, step, c):
    """把平面图形 P 剪下来贴到曲面上：里面撒点切三角，f(x, y) 给曲面上的位置，x 朝右 y 朝上。"""
    from scipy.spatial import Delaunay
    P = np.asarray(P, float)
    a, b = P.min(0), P.max(0)
    G = np.stack(np.meshgrid(np.arange(a[0], b[0], step), np.arange(a[1], b[1], step)), -1).reshape(-1, 2) + step * .37
    G = G[inside(inset(P, step * .4), G)]
    Q = np.vstack([P, G])
    T = Delaunay(Q).simplices
    T = [t if area2(Q[t]) > 0 else t[::-1] for t in T[inside(P, Q[T].mean(1))]]
    p = Part(np.stack(f(Q[:, 0], Q[:, 1]), -1), T, ang=60)
    return p.opt(solid=False, ao=0).col(c)


def whale(s, f, body, belly):
    """贴在曲面上的小鲸：身子、白肚皮、眼睛、喷水。"""
    W = whale2d(s, 2)
    lift = lambda d: (lambda x, y: f(x, y, d))
    B = [(-.60, -.06), (-.555, -.17), (-.42, -.285), (-.2, -.322), (.02, -.29), (.17, -.225), (.0, -.20), (-.2, -.185), (-.42, -.13)]
    g = grp(inlay(W, lift(0), s * .22, body), inlay(ccw(catmull(np.array(B), 2)) * s, lift(1), s * .22, belly), inlay(circle(.036 * s, 7) + [-.40 * s, -.02 * s], lift(1), s, belly))
    for q in (-1, 1):
        a = catmull([(-.34 + q * .024, .235), (-.34 + q * .04, .35), (-.34 + q * .12, .40), (-.34 + q * .18, .34)], 2, False) * s
        g += inlay(ccw(np.vstack([a + [-.018 * s, 0], (a + [.018 * s, .012 * s])[::-1]])), lift(0), s, body)
    return g


def tilev(p, k):
    """带子正反两面的贴图沿长度每 k 段重复一次。"""
    n = sum(1 for t in p.T if t == 'front')
    for i, t in enumerate(p.T):
        if t in ('front', 'back'):
            j = round(min(b for _, b in p.UV[i]) * n) % k
            p.UV[i] = [(a, (j + (b * n - round(min(q for _, q in p.UV[i]) * n))) / k) for a, b in p.UV[i]]
    return p


def extrude_y(P, y0, y1, b):
    """正面看的轮廓 (x, z) 拉出厚度，y0 是朝前的一面。"""
    return prism(P, y1 - y0, b, 1 if b else 0).rx(90).mv(0, y1, 0)


def s_box(P, c, h, r):
    q = np.abs(P - np.asarray(c, float)) - (np.asarray(h, float) - r)
    return np.linalg.norm(np.maximum(q, 0), axis=-1) + np.minimum(q.max(-1), 0) - r


# ---------------------------------------------------------------- 吉他和贝斯：平躺着建，琴颈朝 +X，面板朝 +Z，原点在琴桥，琴背在 z=0，建完再挂到胸前

ZF = .0455           # 指板底面的高度


def neck(L, x0, wb, wn, fret, head, pegs, sb, gauge, face):
    """琴颈、指板、琴头、弦轴和弦。L 弦长；x0 指板在琴身上的起点；wb、wn 指板两头的宽；pegs 从低音弦排到高音弦，(离琴枕多远, y, 旋钮在哪边)；sb 弦在琴桥处的总宽。"""
    t = np.linspace(0, PI, 9)
    x = np.array([x0 - .03, x0 + .02, x0 + .10, L - .05, L + .004])
    g = grp(sweep(np.stack([np.cos(t) / 2, -np.sin(t) ** .75], 1), np.stack([x, 0 * x, 0 * x + ZF], 1), up=(0, 0, 1), scale=np.interp(x, [x0, L], [wb, wn]), sy=[.010, .022, .021, .0185, .015]).col(X('maple', rot=1), cap0='maple', cap1='maple'))
    g += prism([(x0, -wb / 2 - .0008), (L, -wn / 2 - .0008), (L, wn / 2 + .0008), (x0, wb / 2 + .0008)], .0055, b0=0, b1=.0012, seg=1, z=ZF - .0002).col('chestnut', top=X(fret), bev=C('chestnut', .6, .9))
    g += rbox(.0045, wn + .002, .0070, .001, .0008, 1, 1, z=ZF - .0002).mv(L + .002).col('white!')
    h = grp(prism(head, .0135, b=.002, seg=1, z=-.0135).col('maple', top=C(face), bev=C(face, .5, .8)))
    E, top = resample(head, 240, True), []
    for px, py, s in pegs:
        e = max(q * s for p, q in E if abs(p - px) < .004)       # 琴头这一处的边
        h += lathe([(.0042, -.001), (.0036, .0085), (0, .0085)], 6).mv(px, py).col(M('steel'))
        h += tube([(px, s * (e - .004), -.0075), (px, s * (e + .008), -.0075)], .0017, 4, caps=False).col(M('steel'))
        h += ell(.0062, .0088, .0036, 6, 4).mv(px, s * (e + .013), -.0075).col('pearl!')
        top.append((px, py - s * .0036, .0055))
    a, o, n = rotm('y', 9), np.array([L + .004, 0, ZF + .0008]), len(pegs)
    for k, p in enumerate(np.array(top) @ a.T + o):
        yb, yn = sb * (.5 - k / (n - 1)), (wn - .008) * (.5 - k / (n - 1))
        g += tube([(-.004, yb, ZF + .0095), (L + .002, yn, ZF + .0068), p], gauge * (1.25 - .5 * k / (n - 1)), 3).col(C('grey1', .75, 1, by='k'))
    return g + h._lin(a, o)


def button(p, d):
    """背带钮，沿 d 伸出去。"""
    b, d = lathe([(0, 0, 'bot'), (.0045, 0), (.0040, .006), (.0078, .0085), (.0078, .011), (0, .0118)], 8).col(M('gold')), unit(np.array(d, float))
    a = unit(np.cross((0, 0, 1.), d))
    return b._lin(np.stack([a, np.cross(d, a), d], 1), p)


def strap(P, m, t, b1, b2, region):
    """背带。P 是中线（胸前坐标，Unity），从前胸翻过左肩、斜过后背、绕到右胯；两头套在 b1、b2 两颗背带钮（琴身坐标里的位置、朝向）上。"""
    P = np.array(P, float) @ np.array([(-1, 0, 0), (0, 0, 1), (0, -1, 0.)])
    (p, d), (q, e) = [(m @ np.array(x) + t + (m @ unit(y)) * .0075, m @ unit(y)) for x, y in (b1, b2)]
    P = resample(catmull(np.vstack([p + unit(p - P[0]) * .011, p, P, q, q + unit(q - P[-1]) * .011]), 5, False), 39)
    s = np.linspace(0, 1, len(P))
    U = unit(P - (0, 0, -.05))
    for x, y in ((np.clip(1 - s * 11, 0, 1), d), (np.clip(1 - (1 - s) * 11, 0, 1), e)):
        U = unit(U * (1 - x[:, None]) + y * x[:, None])
    p = tilev(ribbon(P, .044, .0026, up=U, taper=np.interp(s, [0, .03, .09, .91, .97, 1], [.36, .50, 1, 1, .50, .36])), 4)
    n = len(P) - 1
    p.T = ['tab' if k != 'edge' and not 2 <= i // 4 < n - 2 else k for i, k in enumerate(p.T)]          # 每一段四个面：正、反、两条边
    return p.col(X(region), edge=C('navy!' if region == 'strap_g' else 'cream!', .4, .8), tab=C('chestnut', .4, .9)).opt(ao=0)


def worn(lift, tilt, swing, at):
    """琴身坐标 -> 胸前（Blender 坐标）：琴颈抬 lift 度，面板上仰 tilt 度，琴头往前让 swing 度，琴背上 (.07, 0) 那一点落在 at（Unity 坐标）。"""
    m = rotm('z', -swing) @ rotm('x', -tilt) @ rotm('y', -lift) @ rotm('x', 90)
    return m, np.array([-at[0], -at[2], at[1]]) - m @ (.07, 0, 0)


GTR, BASS = worn(24, 5, 2, (.120, -.180, .135)), worn(38, 5, 4, (.120, -.250, .138))


@item('guitar_electric', '电吉他', group='乐器', yaw=0, pitch=4, frac=.88)
def guitar():
    B = catmull([(-.118, 0), (-.112, -.070), (-.080, -.128), (-.020, -.155), (.045, -.143), (.095, -.110), (.145, -.106), (.195, -.120), (.232, -.112), (.242, -.086), (.222, -.062), (.200, -.046), (.192, -.030),
                 (.192, .030), (.206, .048), (.246, .062), (.282, .078), (.291, .100), (.268, .122), (.215, .130), (.150, .117), (.095, .109), (.035, .126), (-.030, .150), (-.082, .133), (-.110, .075)], 2)
    g = grp(prism(B, .040, b0=0, b1=.0065, seg=2).col('cream!'))
    G = roundpoly([(.226, -.090), (.206, -.052), (.195, -.032), (.195, .032), (.208, .051), (.243, .070), (.243, .096), (.214, .106), (.150, .092), (.095, .082), (.042, .088), (.021, .066), (.021, -.044), (.000, -.058), (-.046, -.068),
                   (-.066, -.096), (-.044, -.126), (.006, -.136), (.052, -.124), (.098, -.092), (.150, -.086), (.200, -.103)], [.010, .02, .004, .004, .02, .012, .012, .02, .05, .05, .02, .012, .008, .01, .02, .02, .025, .05, .05, .04, .05, .02], 1)
    g += prism(G, .0022, z=.0397).col('white!')
    g += prism(inset(G, .0028), .0016, b0=0, b1=.0006, seg=1, z=.0415).col('red!')
    for x, a in ((.036, -10), (.098, 0), (.160, 0)):
        g += rbox(.0165, .072, .008, .008, cs=2, bs=1, b0=0, b1=.0014).col('white!', top=X('pickup', rot=1)).rz(a).mv(x, 0, .0428)
    g += rbox(.034, .068, .0034, .003, .0008, 1, 1).mv(-.004, 0, .0397).col(M('steel'))
    for y in np.linspace(-.026, .026, 6):
        g += rbox(.017, .0078, .0105).mv(-.001, y, .0425).col(M('gold'))
    g += tube(catmull([(-.012, -.030, .043), (-.012, -.031, .056), (.004, -.046, .063), (.042, -.072, .062), (.064, -.084, .061)], 2, False), .0019, 5).col(M('steel'))
    g += capsule((.064, -.084, .061), (.078, -.092, .060), .0036, 6).col('white!')
    for x, y in ((.052, -.104), (.012, -.115), (-.030, -.104)):
        g += knob(.0095, .012, 'cream!', 9).mv(x, y, .0426)
    g += capsule((.095, -.074, .042), (.099, -.070, .055), .0022, 5).col('white!')
    head = roundpoly([(0, -.0215), (.022, -.029), (.075, -.036), (.108, -.047), (.121, -.040), (.112, 0), (.121, .040), (.108, .047), (.075, .036), (.022, .029), (0, .0215)], [0, .02, .03, .006, .006, .012, .006, .006, .03, .02, 0], 2)
    g += neck(.600, .176, .054, .042, 'fret_g', head, [(.028, .015, 1), (.053, .016, 1), (.078, .017, 1), (.078, -.017, -1), (.053, -.016, -1), (.028, -.015, -1)], .052, .00062, 'cream!')
    g += prism(star(5, .0075, .0036), .0012, z=-.0003)._lin(rotm('y', 9) @ rotm('z', -90), (.700, 0, .0305)).col(M('gold'))
    B = ((.2895, .098, .020), (1, 0, 0)), ((-.117, 0, .020), (-1, 0, 0))
    P = [(-.064, .055, .139), (-.083, .108, .117), (-.088, .156, .083), (-.085, .186, .041), (-.083, .195, -.000), (-.078, .185, -.051), (-.069, .162, -.088), (-.042, .119, -.112), (.000, .055, -.123),
         (.063, -.040, -.124), (.107, -.107, -.130), (.143, -.159, -.115), (.168, -.188, -.076), (.190, -.200, -.024), (.236, -.226, .066)]
    return (g + button(*B[0]) + button(*B[1]))._lin(*GTR) + strap(P, *GTR, *B, 'strap_g')


@item('bass_electric', '电贝斯', group='乐器', yaw=0, pitch=4, frac=.90)
def bass():
    B = catmull([(-.100, 0), (-.095, -.082), (-.062, -.142), (.002, -.168), (.066, -.152), (.112, -.120), (.160, -.114), (.215, -.132), (.262, -.130), (.280, -.104), (.262, -.072), (.234, -.052), (.222, -.032),
                 (.222, .032), (.236, .050), (.290, .066), (.342, .082), (.354, .104), (.330, .127), (.260, .138), (.180, .126), (.115, .118), (.050, .136), (-.012, .160), (-.066, .142), (-.093, .080)], 2)
    g = grp(prism(B, .040, b0=0, b1=.0065, seg=2).col(C('abyss!', .35, .95)))
    G = roundpoly([(.252, -.106), (.236, -.056), (.226, -.034), (.226, .034), (.240, .053), (.292, .071), (.292, .098), (.240, .112), (.166, .098), (.104, .090), (.092, .060), (.092, -.040), (.060, -.062), (.022, -.074), (.006, -.108),
                   (.030, -.136), (.078, -.126), (.120, -.098), (.172, -.092), (.226, -.112)], [.012, .02, .004, .004, .02, .012, .02, .03, .04, .02, .02, .02, .03, .03, .02, .02, .04, .05, .05, .02], 1)
    g += prism(G, .0030, b0=0, b1=.0008, seg=1, z=.0397).col('white!')
    for x, y in ((.128, .0165), (.150, -.0165)):
        g += rbox(.024, .034, .010, .006, cs=2, bs=1, b0=0, b1=.0014).mv(x, y, .042).col('cream!')
        for q in (-.008, .008):
            g += cyl(.0030, .0012, n=7).mv(x, y + q, .0517).col(M('steel'))
    g += rbox(.017, .076, .009, .007, cs=2, bs=1, b0=0, b1=.0014).mv(.048, 0, .0395).col('cream!')
    g += rbox(.040, .070, .0034, .003, .0008, 1, 1).mv(-.006, 0, .0397).col(M('gold'))
    for y in np.linspace(-.0285, .0285, 4):
        g += rbox(.020, .0125, .0105, .003, .001, 1, 1).mv(-.002, y, .0425).col(M('steel'))
    for x, y in ((.084, -.106), (.050, -.116), (.022, -.104)):
        g += knob(.0105, .013, 'gold', 9).mv(x, y, .0424)
    head = roundpoly([(0, -.0195), (.024, -.026), (.120, -.018), (.160, -.026), (.178, -.012), (.168, .012), (.176, .036), (.156, .046), (.120, .038), (.030, .032), (0, .0195)], [0, .02, .05, .008, .008, .012, .008, .008, .05, .02, 0], 2)
    g += neck(.700, .206, .058, .038, 'fret_b', head, [(.032, .015, 1), (.064, .009, 1), (.096, .003, 1), (.128, -.003, 1)], .057, .00115, 'abyss!')
    g += prism(whale2d(.017, 2), .0012, z=-.0003)._lin(rotm('y', 9) @ rotm('z', 20), (.847, -.002, .0241)).col('white!')
    B = ((.3530, .102, .020), (1, -.1, 0)), ((-.0995, 0, .020), (-1, 0, 0))
    P = [(-.070, .062, .147), (-.094, .131, .123), (-.100, .176, .083), (-.094, .198, .041), (-.093, .210, .000), (-.087, .211, -.057), (-.074, .185, -.100), (-.048, .140, -.124), (.002, .051, -.134),
         (.070, -.069, -.140), (.119, -.155, -.149), (.156, -.219, -.140), (.180, -.260, -.096), (.192, -.276, -.035), (.219, -.315, .055)]
    return (g + button(*B[0]) + button(*B[1]))._lin(*BASS) + strap(P, *BASS, *B, 'strap_b')


# ---------------------------------------------------------------- 棍子一类：长轴 +Z

@item('drumstick', '鼓棒', group='乐器', yaw=0, pitch=0, roll=-45, frac=.92)
def drumstick():
    g = grp(lathe(fillet([(0, -.110, 0, 'bot'), (.0072, -.110, .003, 'side'), (.0073, -.090), (.0073, .060), (.0073, .190), (.0058, .245), (.0036, .2720), (.0050, .2765), (.0057, .2812), (.0050, .2862), (.0030, .2893), (0, .290)], 2), 14, 60).col(X('maple', rot=1), bot='maple'))
    g += tape([(.0070, -.100)] + [(.0084, z) for z in np.linspace(-.098, .046, 10)] + [(.0070, .048)], 'wrap_s')
    g += band(.0073, .0478, .0530, .0014, 'yellow!', 14) + band(.0073, .0560, .0585, .0009, 'rose!', 14)
    return g


@item('mic_hand', '手持话筒', group='乐器', yaw=16, pitch=6, roll=-36, frac=.88)
def mic():
    g = grp(lathe(fillet([(0, -.085, 0, 'bot'), (.0118, -.085, .0025, 'side'), (.0128, -.066)], 2) + [(.0122, -.0655, 'cut'), (.0122, -.0640, 'side'), (.0129, -.0635, 'side'), (.0180, .072), (.0192, .086), (.0192, .104), (0, .104)], 16)
            .col(C('navy!', .2, .85), bot=C('ink', .1, .3), cut=C('ink', .05, .2), top=C('ink')))
    g += band(.0185, .0735, .0870, .0025, 'sakura!') + band(.0186, .0712, .0737, .0030, 'gold') + band(.0190, .0867, .0892, .0026, 'gold')
    g += lathe([(.0188, .0940), (.0218, .0985), (.0218, .1025), (.0196, .1070), (.0170, .1110)], 16).col(C('grey2', .35, .95))
    a = np.radians(np.linspace(-62, 90, 9))
    g += rewrap(lathe([(.0255 * math.cos(q) if i < 8 else 0, .1295 + .0255 * math.sin(q)) for i, q in enumerate(a)], 20, 80), 'side', 4).col(X('grille'))
    g += lathe([(.0250, .1258), (.0264, .1258), (.0270, .1266), (.0270, .1324), (.0264, .1332), (.0250, .1332)], 20).col(M('steel'))
    g += rbox(.0095, .005, .024, .0035, .001, 2, 1).mv(0, -.0142, .030).rx(-2, (0, -.014, .04)).col(C('grey1', .5, .9))
    g += rbox(.0062, .003, .009, .002, .0008, 2, 1).mv(0, -.0172, .042).col('sakura!')
    return g


def glow(c, glass, trim):
    """荧光棒：白手柄、发光的芯、外面一层透明管子。"""
    g = grp(lathe(fillet([(0, -.045, 0, 'bot'), (.0122, -.045, .003, 'side'), (.0136, -.022), (.0131, .030), (.0152, .0385, .001), (.0152, .0480, .0015, 'top'), (0, .0480)], 2), 16).col(C('white!', .3, .9), top='pearl!', bot='grey1'))
    for z in (-.031, -.026, -.021):
        g += band(.0130, z, z + .0022, .0010, trim)
    g += rbox(.0085, .0045, .014, .0020, .0010, 2, 1).mv(0, -.0127, .006).col(trim)
    g += band(.0150, .0405, .0445, .0008, trim)
    g += lathe([(0, .046), (.0082, .046), (.0082, .187), (.0052, .1950), (0, .1970)], 12, 70).col(C(c, .72, 1, by='v'))
    g += lathe([(.0124, .046), (.0124, .186), (.0112, .1960), (.0074, .2028), (0, .2050)], 16, 70).col(glass)
    g += tube(catmull([(0, 0, -.0435), (.006, .001, -.054), (.011, .002, -.074), (.002, .003, -.088), (-.008, .002, -.076), (-.005, 0, -.055)], 3), .0014, 5, closed=True).col(trim)
    return g


STICK = dict(group='玩的', yaw=10, pitch=4, roll=-32, frac=.90)


@item('glowstick', '荧光棒·薄荷', **STICK)
def glow_mint():
    return glow('g_mint', 'M_Qi_GlassGreen', 'mint!')


@item('glowstick_pink', '荧光棒·粉', **STICK)
def glow_pink():
    return glow('g_pink', 'M_Qi_GlassPink', 'pink!')


# ---------------------------------------------------------------- 运动

@item('basketball', '篮球', group='运动', yaw=24, pitch=20, frac=.84)
def basketball():
    r = .1225
    g = grp(ell(r, n=30, m=16).col(C('orange!', .22, .82)).opt(ao=0))
    t = np.arange(40) / 40 * TAU
    k, h = r * math.cos(rad(47)), r * math.sin(rad(47))
    for Q in (np.stack([np.cos(t) * r, np.sin(t) * r, 0 * t], 1), np.stack([0 * t, np.cos(t) * r, np.sin(t) * r], 1), *[np.stack([0 * t + s * h, s * np.cos(t) * k, np.sin(t) * k], 1) for s in (-1, 1)]):
        N = unit(Q)
        g += strip(Q + N * .0006, N, .0058).col(C('ink', .25, .6)).opt(ao=0)

    def f(x, y, up):
        a, b, R = rad(-21) + x / r, rad(27) + y / r, r + .0006 + .0004 * up
        return np.sin(a) * np.cos(b) * R, -np.cos(a) * np.cos(b) * R, np.sin(b) * R
    return g + whale(.045, f, C('navy!', .4, .8), C('white!', .6, .95))


@item('shuttle_racket', '羽毛球拍', group='运动', yaw=0, pitch=0, roll=-38, frac=.93)
def racket():
    a, b, zc = .0950, .1220, .4600       # 拍框中线的半宽、半高、中心
    t = np.arange(40) / 40 * TAU
    p = lambda q: np.sign(q) * np.abs(q) ** .93
    O = np.stack([a * p(np.cos(t)) * (1 + .035 * np.sin(t)), 0 * t, zc + b * p(np.sin(t))], 1)
    F = sweep(rrect(.0062, .0098, .0024, 1), O, True, (0, 1, 0))
    def zone(c, n, t_):
        q = math.degrees(math.atan2(c[2] - zc, abs(c[0])))
        return 'tip' if q > 52 else 'mark' if q > 45 else 'low' if q < -38 else 'mark' if q < -31 else 'mid'
    g = grp(F.retag(zone).col(C('sky!', .3, .9), tip=C('sakura!', .3, .9), low=C('navy!', .3, .9), mark=C('white!', .5, .9)))
    w = lambda x: b * math.sqrt(max(0, 1 - (x / a) ** 2)) - .0016
    for x in np.arange(-6, 7) * .0135:
        g += tube([(x, .0004, zc - w(x)), (x, .0004, zc + w(x))], .0006, 3, caps=False).col(C('white!', .8, 1, by='k'))
    for z in np.arange(-7, 8) * .0148:
        v = a * math.sqrt(max(0, 1 - (z / b) ** 2)) * (1 + .035 * z / b) - .0016
        g += tube([(-v, -.0004, zc + z), (v, -.0004, zc + z)], .0006, 3, caps=False).col(C('white!', .8, 1, by='k'))
    g += lathe([(.0036, .306), (.0062, .316), (.0062, .328), (.0050, .3400), (0, .3420)], 10, 60).col('navy!')
    g += tube([(0, 0, .096), (0, 0, .310)], .0037, 8, caps=False).col(C('white!', .4, .9)) + band(.0037, .286, .292, .0010, 'pink!', 8) + band(.0037, .278, .281, .0010, 'sky!', 8)
    g += lathe([(.0132, .084), (.0126, .092), (.0062, .108), (.0050, .114), (.0036, .114)], 8, 50, a0=22.5).col('navy!')
    g += tape([(.0128, -.080)] + [(.0142, z) for z in np.linspace(-.078, .082, 9)] + [(.0130, .0845)], 'wrap_p', 8).rz(22.5)
    g += band(.0132, .0800, .0880, .0014, 'white!', 8).rz(22.5)
    g += lathe(fillet([(0, -.0850, 0, 'bot'), (.0160, -.0850, .0025, 'side'), (.0145, -.0760, 0), (.0125, -.0745)], 1), 8, 50, a0=22.5).col('navy!', bot=C('sakura!', .5, .8))
    return g


@item('fishing_rod', '钓竿', group='运动', yaw=74, pitch=4, frac=.93, pose=(('x', 40),))
def rod():
    bend = lambda z: -.10 * np.clip((np.asarray(z, float) - .35) / 1.81, 0, 1) ** 2.3       # 竿尖叫线坠弯了一点
    P = lambda z: np.stack([0 * np.asarray(z, float), bend(z), z], -1)
    Z = np.r_[.10, np.linspace(.35, 2.16, 13)]
    g = grp(tube(P(Z), .0070, 7, scale=np.interp(Z, [.1, 2.16], [1, .26])).col(C('navy!', .35, .95)))
    for z, r in ((.46, .0125), (.80, .0100), (1.12, .0080), (1.42, .0066), (1.70, .0056), (1.94, .0050), (2.155, .0044)):
        y, q = float(bend(z)), .0070 * np.interp(z, [.1, 2.16], [1, .26])
        g += torus(r, r * .17, 10, 4).mv(0, y - q - r * .92, z).col(M('gold'))
        g += tube(P(np.array([z - .014, z + .014])), q + .0008, 6, caps=False).col('pink!')
    g += lathe(fillet([(0, -.250, 0, 'bot'), (.0138, -.250, .003, 'side'), (.0125, -.225), (.0112, -.12), (.0122, -.052), (.0110, -.0505)], 2), 12, 60).col(X('cork', rot=1), bot='navy!')
    g += lathe([(.0145, -.252), (.0145, -.238), (.0128, -.237)], 12, 40).col('navy!') + band(.0125, -.0540, -.0480, .0014, 'gold', 12)
    g += lathe([(.0105, -.050), (.0112, -.048), (.0112, .050), (.0118, .052), (.0118, .064), (.0100, .066)], 12, 40).col(C('ink!', .3, .9)) + band(.0112, .0500, .0560, .0014, 'gold', 12)
    g += lathe(fillet([(.0100, .064), (.0124, .066), (.0118, .120), (.0062, .137)], 1), 12, 60).col(X('cork', rot=1)) + band(.0070, .1330, .1390, .0010, 'pink!', 10)
    # 线轮挂在 -Y 侧，轮脚从中指和无名指之间穿出去
    g += rbox(.0075, .0030, .074, .0014, .0010, 1, 1, z=-.037).mv(0, -.0120, 0).col(M('steel'))
    g += tube(bez((0, -.012, 0), (0, -.030, .001), (0, -.044, -.004), (0, -.054, -.010), n=4), .0042, 6, ry=.0060).col('ink!')
    g += ell(.0150, .0185, .0200, 10, 7).mv(0, -.066, -.012).col(C('ink!', .3, .95))
    s = lathe(carry([(.0100, .0), (.0215, .003), (.0225, .010), (.0225, .024), (.0160, .0260), (.0160, .0270), (.0205, .0290), (.0205, .0310), (.0165, .0318, 'line'), (.0178, .0400), (.0165, .0500), (.0165, .0502, 'side'), (.0205, .0515), (.0205, .0545), (.0170, .0575), (.0060, .0585, 'cap'), (.0052, .0620), (0, .0625)]), 14, 40)
    g += s.mv(0, -.066, .002).col(M('steel'), line=C('mint!', .3, .9), cap=M('gold'))
    g += tube(catmull([(-.0225, -.066, .020), (-.0245, -.071, .036), (-.0150, -.0895, .046), (.0060, -.0935, .046), (.0215, -.0785, .036), (.0225, -.066, .020)], 3, False), .0015, 5).col(M('steel'))
    g += tube([(.010, -.066, -.012), (.0235, -.066, -.012)], .0040, 6).col(M('steel'))
    g += tube(catmull([(.0215, -.066, -.012), (.0260, -.074, -.020), (.0265, -.094, -.036)], 3, False), .0026, 5).col(M('steel'))
    g += ell(.0105, .0070, .0070, 8, 5).mv(.0355, -.0945, -.0365).col('pink!') + tube([(.0255, -.094, -.036), (.034, -.0945, -.0365)], .0017, 5).col(M('steel'))
    R = [(0, -.0865, .040)] + [(0, float(bend(z)) - .0070 * np.interp(z, [.1, 2.16], [1, .26]) - r * 1.2, z) for z, r in ((.46, .0125), (.80, .0100), (1.12, .0080), (1.42, .0066), (1.70, .0056), (1.94, .0050), (2.155, .0044))]
    g += tube(R, .0005, 3).col(C('white!', .9, 1, by='k'))
    # 垂下来的线、浮漂各单独一件：线的转轴在竿尖，浮漂的在它自己正中（游戏里线拉长缩短、浮漂留在水面上，见 FishingLine）；竿子抬 40 度时正好竖直
    d, tip = np.array([0, -math.cos(rad(40)), -math.sin(rad(40))]), np.array(R[-1])
    f = grp(tube([tip, tip + d * 1.600], .0007, 3).col(C('white!', .9, 1, by='k')))
    b = lathe(carry([(0, -.0270), (.0035, -.0262), (.0110, -.0190), (.0150, -.0090), (.0156, -.0012), (.0163, -.0010, 'ring'), (.0163, .0010, 'top'), (.0156, .0012), (.0148, .0085), (.0105, .0170), (.0040, .0222), (.0022, .0236, 'rod'), (.0019, .0440), (0, .0446)]), 12, 60)
    b.col(C('white!', .3, .95), top=C('red!', .3, .95), ring=M('gold'), rod=C('yellow!', .6, .9))
    b = grp(b.sc(1.35)._lin(rotm('x', -50), tip + d * 1.600))
    return dict(fishing_rod_mesh=(g, (0, 0, 0)), A_line=(f, tip), A_float=(b, tip + d * 1.600))


# ---------------------------------------------------------------- 玩的

@item('chess_knight', '国际象棋·黑马', group='玩的', yaw=-54, pitch=12, frac=.86)
def knight():
    def f(P):       # 单位厘米，底面在 0，脸朝 -Y
        q = P * [1.24, 1, 1]
        d = smin(s_cap(q, (0, .02, 1.5), (0, .40, 3.35), 1.04, .92), s_cap(q, (0, .40, 3.35), (0, .14, 5.15), .92, .72), .3)
        d = smin(d, s_ell(P, (0, -.52, 2.55), (.72, .72, .95)), .5)
        h = smin(s_cap(q, (0, .06, 5.44), (0, -1.10, 4.46), .68, .42), s_ell(P, (0, -1.34, 4.24), (.39, .42, .40)), .14)
        h = smin(h, s_ell(P, (0, -.06, 4.80), (.68, .56, .64)), .06)                   # 腮
        for s in (-1, 1):
            h = smin(h, s_cap(P, (s * .40, -.02, 5.62), (s * .34, -.62, 5.30), .16, .10), .08)          # 眉骨
        return smin(d, h, .08)

    def mane(P):
        d = 9.
        for y, z, k in ((-.16, 6.22, .30), (.36, 6.14, .40), (.76, 5.74, .45), (1.00, 5.16, .47), (1.16, 4.50, .48), (1.28, 3.82, .48), (1.26, 3.14, .46), (1.12, 2.52, .42)):
            d = smin(d, s_ell(P, (0, y, z), (.25, k * .84, k)), .04)
        return d
    g = grp(sdf(f, (-1.2, -2.0, 1.1), (1.2, 1.6, 6.4), .115, 1100).col(C('rubber!', .22, 1, by='n')))
    g += sdf(mane, (-.5, -.7, 1.9), (.5, 2.0, 6.8), .10, 360).col(C('slate!', .3, .9))
    for s in (-1, 1):
        g += tube([(s * .30, .16, 5.80), (s * .37, .10, 6.24), (s * .42, -.04, 6.98)], .27, 7, ry=.19, up=(0, 1, 0), scale=[1, .92, .10]).col(C('rubber!', .3, 1))
        g += ell(.08, .16, .15, 8, 5).mv(s * .50, -.36, 5.26).col(M('gold')) + ell(.05, .10, .07, 7, 4).rx(-30).mv(s * .295, -1.545, 4.40).col('ink')
        g += tube(onto(f, [(0, -1.64, 4.14), (0, -1.42, 4.06), (0, -1.16, 4.06), (0, -.92, 4.20)], (-s, 0, 0), 0, 2), .035, 4).col('ink')
    g += lathe(carry([(1.40, 0), (1.56, .06), (1.64, .16), (1.64, .52), (1.50, .66), (1.38, .70), (1.38, .80), (1.52, .92), (1.52, 1.04), (1.38, 1.18), (1.26, 1.34), (1.24, 1.62), (0, 1.75)]), 22).col(C('rubber!', .22, 1, by='n'))
    g += lathe([(0, 0, 'bot'), (1.40, 0)], 22).col('forest')
    return (g + band(1.38, .67, .83, .16, 'gold', 22) + band(1.23, 1.40, 1.62, .13, 'gold', 22)).mv(0, 0, -5.9).sc(.01)


@item('gamepad', '游戏手柄', group='玩的', yaw=20, pitch=16, frac=.84)
def gamepad():
    def f(P):       # 单位厘米，按键面朝 -Y
        Q = np.c_[np.abs(P[:, 0]), P[:, 1:]]
        d = s_box(Q, (0, .15, .75), (6.3, 1.55, 2.75), 1.45)
        d = smin(d, s_cap(Q * [1, 1.12, 1], (5.0, .45, -.1), (6.25, 1.35, -3.75), 2.05, 1.38), 1.2)
        return smax(d, -1.42 - P[:, 1], .55)
    g = grp(sdf(f, (-8.4, -2.4, -5.8), (8.4, 3.4, 4.2), .42, 1100).col(C('white!', .30, .95)).opt(ao=.25))
    up = lambda x, z, off=0.: onto(f, [(x, 0, z)], (0, 1, 0), off, far=6)[0]
    face = lambda p, x, z, off=.05: p.rx(90).at(up(x, z, -off))             # 朝上建的小件立起来贴到按键面上
    g += face(prism(roundpoly([(-2.35, -.95), (2.35, -.95), (2.95, 1.05), (-2.95, 1.05)], .5, 2), .16, b0=0, b1=.08, seg=1), 0, 1.75).col(C('pearl!', .35, .8))
    for x, z in ((-3.95, 1.45), (2.15, -.60)):
        g += face(lathe([(1.18, -.45), (1.18, .10), (1.02, .16), (.80, .06), (0, .06)], 16), x, z, .06).col(C('grey1', .3, .8))
        g += face(lathe([(.42, 0), (.42, .62, 'cap'), (.88, .72), (.92, .92), (.80, 1.02), (.55, .90, 'top'), (0, .86)], 14), x, z).col('ink!', cap=C('navy!', .3, .9), top=C('mint!', .3, .7))
    cross = [(-.34, -1.05), (.34, -1.05), (.34, -.34), (1.05, -.34), (1.05, .34), (.34, .34), (.34, 1.05), (-.34, 1.05), (-.34, .34), (-1.05, .34), (-1.05, -.34), (-.34, -.34)]
    g += face(prism(circle(1.32, 18), .50, b0=0, b1=.05, seg=1, z=-.40), -2.15, -.60).col(C('grey1', .3, .8)) + face(prism(cross, .52, b0=0, b1=.10, seg=1, z=-.10), -2.15, -.60).col(C('navy!', .3, .9))
    for dx, dz, c in ((0, .82, 'mint!'), (.82, 0, 'pink!'), (0, -.82, 'sky!'), (-.82, 0, 'yellow!')):
        g += face(lathe([(.42, 0), (.42, .26), (.34, .36, 'top'), (0, .40)], 12, 50), 3.95 + dx, 1.45 + dz).col(C(c, .35, .9))
    g += face(lathe([(.46, 0), (.46, .18), (.38, .22, 'lamp'), (0, .24)], 14, 50), 0, 2.05, -.08).col(M('steel'), lamp=C('g_mint', .8, 1, by='k'))
    for s in (-1, 1):
        g += face(rbox(.62, .26, .20, .12, .05, 2, 1), s * 1.25, 1.95, -.08).col('grey2')
    for s in (-1, 1):       # 肩键和扳机
        g += sweep(rrect(1.05, .85, .30, 2), [(s * x, y, z) for x, y, z in ((2.25, -.35, 3.42), (3.6, -.38, 3.46), (5.0, -.22, 3.20), (6.05, .10, 2.62))], up=(0, 0, 1)).col(C('sky!', .35, .95))
        g += sweep(rrect(1.15, 1.35, .40, 2), [(s * x, y, z) for x, y, z in ((2.9, 1.15, 3.05), (4.0, 1.18, 3.05), (5.2, 1.22, 2.75))], up=(0, 0, 1)).col(C('ink!', .35, .95))
    return g.sc(.01)


@item('knitting', '织到一半的围巾', group='玩的', yaw=12, pitch=8, frac=.90)
def knitting():
    g, a, r = Grp(), 24, .0028
    d = [np.array([s * math.cos(rad(a)), .10, -math.sin(rad(a))]) for s in (1, -1)]       # 从交叉点往针尾走，往身子那边收
    for k, c in enumerate(('pink!', 'mint!')):
        t, o = unit(d[k]), np.array([0, (-1, 1)[k] * r, 0])
        Q = np.array([-.050, -.044, -.030, .238])[:, None] * t + o
        g += tube(Q, r, 8, scale=[.25, .62, 1, 1]).col(X('maple', rot=1), cap0='maple', cap1='maple')
        g += ell(.0082, n=10, m=7).at(.243 * t + o).col(c)
    w, tn, b = .086, math.tan(rad(a)), .250

    def f(u, v):
        x = (u - .5) * 2 * w
        top = -np.sqrt(x * x + .010 ** 2) * tn - .0045
        z = top + (-b - top) * (1 - v)
        k = np.clip(1 - v, 0, 1)
        return x * (1 - .06 * np.sin(k * PI)), .10 * np.abs(x) * (1 - k) + .010 * np.sin(u * TAU * 1.5 + .6) * k ** .8 - .012 * k * k, z - .006 * k * np.cos(u * TAU)
    p = ftile(sheet(f, 8, 12, .0062, ang=70), 'front')
    ftile(p, 'back')
    p.T = [('w' if t != 'edge' and i // 8 in (1, 2, 4) else t) for t, i in zip(p.T, np.cumsum([t == 'front' for t in p.T]) - 1)]
    g += p.col(X('knit_y'), w=X('knit_w'), edge=C('butter', .2, .6))
    for k, s in enumerate((1, -1)):
        t = unit(d[k])
        for i in range(8):
            q = (.013 + i * .0104) * t + [0, (-1, 1)[k] * r, 0]
            g += torus(.0046, .0021, 8, 4).ry(90).rz(8 if i % 2 else -8)._lin(rotm('y', s * a), q).col(C('butter', .3, .95))
    g += tube(catmull([(.004, .006, .004), (.020, .017, -.016), (.034, .020, -.080), (.026, .020, -.160), (.036, .016, -.232), (.047, .007, -.264), (.041, -.001, -.284), (.049, -.004, -.306)], 3, False), .0022, 5).col(C('yellow!', .3, .95))      # 线从背后垂下去，只露一截线头
    return g


@item('megaphone', '扩音喇叭', group='玩的', yaw=-48, pitch=14, frac=.86)
def megaphone():
    zc = .088
    R = [(-.004, .0300), (.030, .0335), (.070, .0430), (.110, .0560), (.150, .0715), (.180, .0850)]
    out = lambda s: np.interp(s, *np.array(R).T)
    fwd = lambda p: p.rx(90).mv(0, 0, zc)                 # 沿 +Z 建的旋转体转成朝前
    g = grp(fwd(lathe(carry([(r, s) for s, r in R] + [(.0862, .1830, 'rim'), (.0915, .1880), (.0915, .1960), (.0880, .1985), (.0838, .1950), (.0820, .1850, 'in'), (.0680, .1500), (.0525, .1100), (.0395, .0700), (.0300, .0300), (0, .0280)]), 26, 50)
                .col(C('white!', .30, .95), rim=C('orange!', .35, .95), **{'in': C('pearl!', .10, .62)})))
    g += fwd(lathe(fillet([(0, .020), (.0175, .020), (.0190, .080, .004), (.0230, .092, .004), (.0230, .100, .006), (.0060, .109), (0, .110)], 2), 16, 60)).col(C('orange!', .3, .95))
    g += fwd(lathe(fillet([(0, -.082, 0, 'back'), (.0345, -.082, .005, 'side'), (.0375, -.060), (.0375, -.012, .004), (.0300, -.002)], 2), 22, 50)).col(C('orange!', .30, .95), back='ink')
    for s in (-.052, -.022):
        g += fwd(band(.0375, s, s + .005, .0012, 'white!', 22))
    g += fwd(lathe(fillet([(0, -.0990, 0, 'back'), (.0230, -.0990, .003), (.0265, -.0930, .002, 'side'), (.0200, -.0810)], 1), 18, 50)).col('navy!', back='grey3')
    h = prism(roundpoly([(-.0165, -.0205), (.0165, -.0205), (.0150, .0185), (-.0150, .0185)], .0110, 3), .106, .004, 1, z=-.056)
    g += h.warp(lambda V: V + np.c_[0 * V[:, 0], (V[:, 2] - .05) * .14, 0 * V[:, 0]]).col(C('navy!', .3, .95))
    g += rbox(.0140, .0090, .030, .0040, .002, 2, 1, z=-.004).rx(6).mv(0, -.0235, .012).col(C('orange!', .4, .95))
    for z in (-.044, -.036, -.028, -.020):
        g += rbox(.0200, .003, .0030, .0010).mv(0, .0040 + (z - .05) * .14 + .0165, z).col('ink')
    g += knob(.0085, .008, 'steel', 10).ry(90).mv(.0365, .040, zc - .004)
    g += tube(catmull([(0, .006, -.055), (.010, .010, -.066), (.012, .014, -.088), (0, .015, -.102), (-.012, .014, -.088), (-.010, .010, -.066)], 3), .0017, 5, closed=True).col('orange!')
    for s in (-1, 1):

        def f(x, y, up, s=s):
            q, t = .104 + x * s, rad(14) + y / .056
            r = out(q) + .0005 + .0004 * up
            return s * -r * np.cos(t), -q, zc + r * np.sin(t)
        g += whale(.050, f, C('navy!', .4, .8), C('sky!', .6, .95))
    return g


@item('camera_dslr', '单反相机', group='玩的', yaw=26, pitch=16, frac=.86)
def camera():
    P = [(.122, .020), (-.012, .020), (-.020, .010), (-.021, -.020), (-.012, -.0335), (.009, -.0335), (.018, -.026), (.025, -.0145), (.122, -.0145)]      # 前后只有五厘米多：人物的手小，再厚四指就绕不到前面
    O = roundpoly(P, [.008, .008, .007, .009, .009, .009, .007, .007, .010], 2)
    per = np.linalg.norm(np.roll(O, -1, 0) - O, axis=1).sum()
    b = prism(O, .060, b0=.003, b1=0, seg=1, z=-.045)
    for i, t in enumerate(b.T):           # 蒙皮按真实尺寸铺，一格 2.4 厘米
        if t == 'side':
            u = np.array([(p * per / .024, (b.V[j][2] + .045) / .024) for (p, _), j in zip(b.UV[i], b.F[i])])
            b.UV[i] = [tuple(q) for q in np.clip((u - np.floor(u.min(0) + 1e-6)) / np.maximum(1, u.max(0) - np.floor(u.min(0) + 1e-6)), 0, 1)]
    g = grp(b.col(X('hide'), bot='ink', top='ink', bev='ink!'))
    g += prism(inset(O, -.0004), .0016, z=.0145).col(M('steel'))
    g += prism(O, .0150, b0=0, b1=.0045, seg=2, z=.0158).col(C('ink!', .35, .95))
    cx, cz = .058, -.006
    g += extrude_y([(-.0270, 0), (.0270, 0), (.0215, .0170), (.0130, .0250), (-.0130, .0250), (-.0215, .0170)], -.0185, .0140, .0030).mv(cx, 0, .0290).col(C('ink!', .35, .95))
    g += rbox(.0190, .0140, .0022, .001).mv(cx, -.006, .0535).col(M('steel'))
    g += prism(star(5, .0062, .0030), .0012).rx(90).mv(cx, -.0180, .0400).col(M('gold'))
    fwd = lambda p: p.rx(90).mv(cx, -.0140, cz)
    g += fwd(lathe(carry([(.0350, 0), (.0350, .0030), (.0318, .0034, 'dark'), (.0318, .0090), (.0338, .0094), (.0338, .0100, 'grip'), (.0338, .0205, 'dark'), (.0322, .0211), (.0322, .0232, 'red'), (.0330, .0234), (.0330, .0256), (.0322, .0258, 'dark'),
                          (.0332, .0272, 'grip'), (.0332, .0345, 'dark'), (.0326, .0349), (.0342, .0380), (.0342, .0425), (.0315, .0430), (.0262, .0352, 'glass'), (.0180, .0385), (.0090, .0402), (0, .0406)]), 20, 50)
             .col(M('steel'), dark=C('ink!', .35, .95), grip=X('knurl'), red=C('red!', .4, .9), glass=X('lens')))
    k = g[-1]
    rewrap(k, 'grip', 2)
    planar(k, ['glass'], ((1, 0, 0), (0, 0, 1)))
    g += cyl(.0088, .0022, .0006, 14, 1, z=.0300).mv(-.002, -.021).col(M('steel')) + lathe(fillet([(.0056, .0315), (.0056, .0368, .0012), (0, .0372)], 1), 12).mv(-.002, -.021).col(C('red!', .5, .95))
    d = cyl(.0095, .0085, .0008, 16, 1, z=.0300).mv(.1040, .0010)
    g += rewrap(d, 'side', 2).col(X('knurl'), top=X('dial'), bev='ink!', bot='ink')
    g += rewrap(cyl(.0068, .0045, .0006, 12, 1, z=.0300).mv(.0055, .0085), 'side', 2).col(X('knurl'), top='grey2', bev='ink!', bot='ink')
    # 背面：屏、取景目镜、按钮
    g += extrude_y(rrect(.0640, .0460, .004, 2), .0195, .0225, .0010).mv(.0590, 0, -.0170).col(C('ink!', .35, .8))
    s = Part([(.0305, .0227, -.0365), (.0875, .0227, -.0365), (.0875, .0227, .0025), (.0305, .0227, .0025)], [(1, 0, 3, 2)], ['s'], [[(0, 0), (1, 0), (1, 1), (0, 1)]])
    g += s.col(X('cam_scr', mat='M_Qi_Screen')).opt(solid=False)
    g += extrude_y(roundpoly([(-.0150, 0), (.0150, 0), (.0130, .0190), (-.0130, .0190)], .004, 2), .0130, .0265, .0020).mv(cx, 0, .0300).col(C('rubber', .25, .7))
    g += extrude_y(rrect(.0190, .0100, .003, 2), .0262, .0270, 0).mv(cx, 0, .0395).col(C('sky!', .2, .7))
    ring = lambda r, x, z, c, h=.0030: lathe(fillet([(r, 0), (r, h, r * .2), (0, h)], 1), 12).rx(-90).mv(x, .0192, z).col(c)
    g += ring(.0105, .0125, -.0130, C('grey3', .3, .8)) + ring(.0045, .0125, -.0130, M('steel'), .0042) + ring(.0032, .0065, -.0320, 'grey2') + ring(.0032, .0185, -.0320, 'grey2') + ring(.0030, .0220, .0095, C('red!', .5, .9))
    g += rbox(.0020, .009, .030, .001).mv(.0135, -.0290, -.0260).col(C('red!', .4, .9))
    # 挂带：短短一圈系在左肩的环上，往前斜着垂，两只手都碰不着
    g += torus(.0048, .0010, 10, 4).ry(90).mv(.1235, -.0040, .0205).col(M('steel'))
    wide = np.array([.866, .5, 0])
    face = lambda Q: np.cross(np.gradient(Q, axis=0), wide)
    k = np.r_[0:48:6, 48:78:3, 78:121:6]          # 底下拐弯的地方密一点
    Q = resample(catmull([(.1247, -.0056, .0165), (.1269, -.0152, .0060), (.1344, -.0352, -.0180), (.1434, -.0565, -.0550), (.1455, -.0611, -.1030), (.1434, -.0574, -.1230), (.1383, -.0486, -.1315), (.1331, -.0397, -.1230), (.1310, -.0360, -.1030),
                          (.1308, -.0350, -.0620), (.1290, -.0270, -.0260), (.1249, -.0121, .0040), (.1229, -.0024, .0165)], 5, False), 121)[k]
    q = ribbon(Q, .0190, .0016, up=face(Q), taper=np.interp(k / 120, [0, .07, .2, .8, .93, 1], [.42, .5, 1, 1, .5, .42]))
    g += tilev(q, 4).col(X('strap_b'), edge=C('cream!', .4, .8))
    Q = np.array([(.1252, -.0108, .0090), (.1268, -.0158, .0030), (.1284, -.0208, -.0030)])
    g += ribbon(Q, .0125, .0090, up=face(Q)).col(C('red!', .4, .9))
    return g


@item('balloon_dog', '气球小狗', group='玩的', yaw=-56, pitch=12, frac=.86)
def balloon_dog():
    g, F = Grp(), np.array([0, -1., 0])

    def bub(P, r, up=(0, -1, 0), roll=0, n=9):
        """一节气球：沿 P 走，两头收口。up 那一侧是高光的一面。"""
        Q = resample(catmull(np.array(P, float), 6, False), n)
        k = 1 - np.abs(np.linspace(-1, 1, n)) ** 2.6
        p = sweep(circle(1, 10, a0=-90), Q, up=up, scale=np.maximum(r * np.sqrt(k), .0024), ang=80, roll=roll)
        return p.col(X('balloon', mat='M_Qi_Blue'), cap0='powder!', cap1='powder!').opt(ao=.55)
    side = (.55, 0, .85)
    g += bub([(0, -.036, 0), (0, 0, .003), (0, .036, 0)], .0190, side)
    for s in (-1, 1):
        g += bub([(s * .004, -.036, -.004), (s * .017, -.045, -.030), (s * .018, -.050, -.062)], .0145)
        g += bub([(s * .004, .037, -.004), (s * .017, .045, -.030), (s * .018, .050, -.062)], .0145)
        g += bub([(s * .004, -.062, .064), (s * .022, -.053, .086), (s * .025, -.046, .112)], .0140)
    g += bub([(0, -.037, .002), (0, -.052, .032), (0, -.063, .063)], .0165)
    g += bub([(0, -.062, .064), (0, -.090, .066), (0, -.118, .058)], .0170, (.4, 0, 1))
    g += bub([(0, .038, .002), (0, .054, .026), (0, .064, .060)], .0115)
    g += ell(.0042, .0050, .0042, 7, 5).mv(0, -.1200, .0573).col('powder!') + ell(.0050, .0050, .0075, 7, 5).mv(0, .0650, .0640).col('powder!')
    for p in ((0, -.038, 0), (0, .038, 0), (0, -.063, .064)):
        g += ell(.0068, n=8, m=5).at(p).col(C('powder!', .2, .6))
    g += bow(.034, .024, .005, .026, .009, 5).mv(0, -.0660, .0240).rx(0).col(C('pink!', .3, .9), edge='pink!')
    return g


# ---------------------------------------------------------------- 路人的手机

def phone(back, scr, c, edge, sides, extra=()):
    """屏幕朝 +Y、摄像头朝 -Y，大小、原点和朝向同 phone_player。先平放着建：背面朝上、上沿朝 +Y。"""
    W, Hh, D = .0755, .158, .0053
    g = Grp(extra)
    p = prism(rrect(W, Hh, .0115, 4), D + .0038, b0=.0008, b1=.0026, seg=2, z=-.0038).col(C(c, .35, .75), bev=C(c, .5, .8, lift=.25), top=X(back))
    g += planar(p, ['top'], ((1, 0, 0), (0, 1, 0)), rect=(-W / 2, -Hh / 2, W / 2, Hh / 2))
    g += prism(rrect(W - .0030, Hh - .0030, .0102, 4), .0022, b0=.0005, b1=0, seg=1, z=-D).col(C('ink!'), bot=X(scr, mat='M_Qi_Screen'))
    g += rbox(.0310, .0310, .0022, .0088, .0008, 3, 1).mv(-.0195, .0545, D - .0003).col(edge)
    for x, y in ((-.0268, .0618), (-.0122, .0618), (-.0268, .0472)):
        g += lathe([(.0062, 0), (.0062, .0014), (.0049, .0014, 'top'), (0, .0014)], 12).mv(x, y, D + .0018).col(M('steel'), top=X('lens'))
    g += cyl(.0026, .0008, n=8).mv(-.0122, .0472, D + .0018).col(C('cream!', .8, 1))
    for y, h in ((.030, .012), (.006, .022)):
        g += rbox(.0014, h, .0034, .0006).mv(W / 2 + .0003, y, -.0012).col(sides)
    return stand(g)


PHONE = dict(group='手机', yaw=22, pitch=8, roll=-6)


@item('phone_case_a', '猫耳手机', **PHONE)
def phone_a():
    ears = Grp()
    for s in (-1, 1):
        ears += prism(roundpoly([(-.0125, -.006), (.0125, -.006), (.0045 * s, .0165)], [0, 0, .0045], 3), .0078, .0018, 2, z=-.0035).rz(-s * 10).mv(s * .0232, .0790).col(C('cream!', .4, .85))
        for z in (.0040, -.0043):
            ears += prism(roundpoly([(-.0070, -.0005), (.0070, -.0005), (.0028 * s, .0105)], [.001, .001, .003], 2), .0008, z=z).rz(-s * 10).mv(s * .0232, .0790).col('sakura!')
    return phone('case_a', 'scr_a', 'cream!', C('white!', .5, .9), 'sakura!', ears)


@item('phone_case_b', '深蓝手机', **PHONE)
def phone_b():
    return phone('case_b', 'scr_b', 'abyss!', M('gold'), M('gold'))


@item('phone_case_c', '樱花粉手机', **PHONE)
def phone_c():
    return phone('case_c', 'scr_c', 'pink!', C('white!', .5, .9), 'white!')


# ---------------------------------------------------------------- 拿法：at、turn、grip 同 art/motions 的 Held

def H(at, turn, grip, girl, boy, note='', hand='R', other=None):
    """girl、boy 是女生男生的手指，Grip 的七个数，都是拿人物的手贴着模型算出来的；other 是另一只手，从那只手的掌心量。"""
    d = dict(hand=hand, at=list(at), turn=list(turn), grip=grip, fingers=list(girl), fingers_m=list(boy))
    return d | (dict(note=note) if note else {}) | (dict(other=H(*other, hand='L')) if other else {})


def hang(look, L, m, t, strum, *hands):
    """挂在胸前的：几个把位上琴颈的中心、弹弦的地方、琴头和面板的朝向；hands 是左手（按着第 3 品）女生男生各一份、右手女生男生各一份，写 (手腕, 手指朝, 掌心朝, 手指数)。都是胸前坐标（Unity）。"""
    u, w = lambda p: [round(float(v), 3) + 0. for v in (-p[0], p[2], -p[1])], lambda p: '(%g, %g, %g)' % tuple(p)
    F = {n: u(m @ (L * (2 ** (-n / 12) + 2 ** (-(n - 1) / 12)) / 2, 0, ZF - .006) + t) for n in (1, 3, 5, 7, 12)}
    s, (l, b, r, c) = u(m @ (strum, 0, ZF + .009) + t), [dict(zip(('wrist', 'point', 'palm', 'fingers'), map(list, q))) for q in hands]
    note = (f"{look}。从上胸骨的关节量（米，x 朝人的右手边）：左手按弦 " + '、'.join(f'{n} 品 {w(p)}' for n, p in F.items()) + f"，右手弹弦 {w(s)}；"
            f"左手按 3 品时手腕女生 {w(l['wrist'])}、男生 {w(b['wrist'])}，换把位就加上那一品减 3 品的差；右手手腕女生 {w(r['wrist'])}、男生 {w(c['wrist'])}；朝向和手指见 left、left_m、right、right_m")
    return dict(hand='chest', at=[0, 0, 0], turn=[0, 0, 0], grip='SOFT', note=note, frets=F, strum=s, neck=u(m @ (1, 0, 0)), face=u(m @ (0, 0, 1)), left=l, left_m=b, right=r, right_m=c)


GLOW = (.0006, -.0292, .0151), (1.9, 7.1, 62.5), 'HOLD', (.53, .72, .73, .73, .37, .39, 0), (.74, .77, .79, .82, .69, .39, 0)
CASE = (-.0227, .0254, .0235), (-28.3, 167.6, -55.1), 'LOOSE', (.16, .19, .19, .19, .13, .58, 0), (.18, .28, .30, .31, .23, .64, 0)
HOLD = dict(
    guitar_electric=hang('奶白琴身、红护板、六根弦，藏青背带绕过左肩斜过后背', .600, *GTR, .105, ((-.280, -.113, .112), (.07, .37, .93), (.30, .88, -.37), (.35, .37, .35, .30, .36, 1.01, .1)),
                         ((-.279, -.120, .111), (.08, .34, .94), (.28, .89, -.35), (.42, .44, .41, .37, .28, .86, .1)), ((.197, -.114, .204), (-.70, -.52, .50), (-.29, -.44, -.85), (.47, .48, .49, .49, .45, 1.03, 0)), ((.203, -.114, .203), (-.68, -.49, .54), (-.35, -.44, -.83), (.50, .51, .51, .51, .52, 1.03, 0))),
    bass_electric=hang('深蓝琴身、白护板、四根粗弦，琴颈更长，挂得低', .700, *BASS, .120, ((-.310, -.042, .167), (.20, .56, .80), (.43, .69, -.59), (.50, .50, .51, .50, .60, .97, .1)),
                       ((-.336, -.048, .155), (.19, .50, .85), (.44, .73, -.53), (.50, .51, .50, .48, .25, 1.05, .1)), ((.218, -.148, .193), (-.76, -.54, .37), (-.20, -.35, -.92), (.28, .29, .27, .27, .50, .78, 0)), ((.208, -.142, .216), (-.83, -.38, .41), (-.21, -.45, -.87), (.38, .43, .43, .44, .37, .90, 0))),
    drumstick=H((.0058, -.0319, .0093), (3, 9.9, 56.2), 'FIST', (.62, .87, .84, .85, .42, .43, 0), (.86, .87, .87, .93, .66, .44, 0), '枫木鼓棒，握处缠一截蓝胶带，上面一圈黄一圈粉；棒头在拇指那边，左手那根照镜像拿'),
    mic_hand=H((.0023, -.0283, .0161), (1.4, 8.9, 65.6), 'HOLD', (.50, .68, .70, .71, .56, .37, 0), (.68, .76, .77, .79, .49, .37, 0), '深蓝杆、银网头，颈上一圈樱花粉镶金边；网头在拇指那边，唱的时候对着嘴、离嘴三四厘米'),
    glowstick=H(*GLOW, '薄荷绿的光棒、白手柄，底下一圈挂绳；棒头在拇指那边，举过头顶挥'),
    glowstick_pink=H(*GLOW, '粉的光棒、白手柄，底下一圈挂绳；棒头在拇指那边，和薄荷绿的一手一根时左手照镜像拿'),
    basketball=H((-.0020, .0173, .1180), (-50, 90, 0), 'OPEN', (.03, .02, .01, .02, .17, .31, .5), (.08, .06, .05, .06, .23, .30, .5), '橙色篮球，印着一只深蓝小鲸；原点是球心，手指张开、掌心和指肚贴着球，两手抱球时左手照 other',
                 other=((.0020, .0173, .1180), (-50, -90, 0), 'OPEN', (.03, .02, .01, .02, .17, .31, .5), (.08, .06, .05, .06, .23, .30, .5))),
    shuttle_racket=H((.0010, -.0311, .0158), (1.4, 6.6, 53), 'HOLD', (.45, .72, .72, .74, .45, .36, 0), (.69, .78, .79, .86, .63, .36, 0), '天蓝拍框、樱花粉的头、粉手胶；拍面和手掌朝同一边，拍头在拇指那边'),
    chess_knight=H((-.0242, -.0044, .0390), (-7.4, -89.2, 136.4), 'PINCH', (.38, .40, .40, .40, .39, 1.03, 0), (.50, .55, .53, .52, .52, 1.05, 0), '七厘米的黑马，金眼睛、底座两道金边；手指斜着朝下，拇指和食指中指捏住马头两边，马脸朝拇指那边'),
    gamepad=H((-.0187, .0019, .0729), (24.8, -104.7, -7.7), 'LOOSE', (.17, .19, .28, .41, .40, .72, 0), (.34, .35, .52, .89, .49, .64, 0), '白手柄、天蓝肩键、四颗彩色按键；两手从两边托住，右拇指按在彩色按键上、左拇指在摇杆上，按键面朝着脸，左手照 other',
              other=((.0136, .0025, .0757), (26.5, 98.1, 6), 'LOOSE', (.18, .21, .29, .43, .26, .79, 0), (.34, .33, .54, .90, .46, .69, 0))),
    fishing_rod=H((.0052, -.0314, .0108), (-66.9, 143.1, -44), 'HOLD', (.75, .81, .79, .78, .55, .38, .2), (.80, .83, .83, .83, .51, .32, .2),
                  '两米四的深蓝钓竿，线轮挂在下面，线尾一个红白浮漂；像握手那样从右边握、拇指在上，轮脚从指缝往下穿，左手照 other 握后把；线和浮漂是子物体 A_line，转轴在竿尖，竿子抬 40 度时正好竖直，别的角度要转它',
                  other=((.1576, .0313, .0182), (-56.9, -142.5, 45.3), 'HOLD', (.76, .78, .76, .74, .73, .32, .1), (.81, .82, .82, .83, .80, .30, .1))),
    knitting=H((-.1258, -.0240, .0053), (-87, -64.5, 91.2), 'FIST', (1.01, 1.04, 1.04, 1.05, .68, .42, 0), (1.05, .98, .97, .99, .54, .55, 0), '织到一半的暖黄围巾挂在两根木针上；两手各攥一根针，花纹面朝外，左手照 other；两只手一起动，分开了针就飘',
               other=((.1242, -.0284, .0057), (-87.7, 62.9, -88.8), 'FIST', (1.05, 1.05, 1.05, 1.05, .73, .38, 0), (1.02, 1, .99, .97, .72, .41, 0))),
    megaphone=H((-.0130, -.0591, .0245), (-76.4, 107, -4.5), 'HOLD', (.66, .70, .70, .69, .41, .76, 0), (.74, .78, .78, .79, .49, .28, 0), '白喇叭镶橙边、深蓝枪把；握满枪把、食指搭着橙色扳机，喇叭口朝前，后盖离嘴三四厘米'),
    camera_dslr=H((-.0174, -.0063, .0402), (-39.2, 51.2, 24.2), 'LOOSE', (.26, .29, .37, .43, 0, .68, 0), (.37, .43, .50, .56, .65, .49, 0), '黑单反、大镜头、左肩挂着短短一圈条纹挂带；右手从后面握住右边的把，三指绕到前面、食指搭红快门、拇指贴着背后，左手照 other 从下面托住镜头，取景框贴着右眼',
                  other=((-.0475, .0739, .0828), (-49.1, 106.7, 71.7), 'LOOSE', (.33, .26, .22, .25, 0, 1.02, 0), (.42, .20, .22, .19, .26, .88, 0))),
    balloon_dog=H((-.0212, -.0260, .0373), (-19.5, -88.6, 75), 'HOLD', (.49, .56, .62, .67, .39, .67, 0), (.61, .66, .73, .80, .39, .72, 0), '气球扭的粉蓝小狗，脖子上系着粉蝴蝶结；手心朝下从背上轻轻握住身子，狗头朝拇指那边'),
    phone_case_a=H(*CASE, '奶油白壳带两只猫耳，背面一张猫脸，屏幕亮着聊天；四指从背后托住，屏幕朝脸，拇指搭在屏幕右边沿'),
    phone_case_b=H(*CASE, '深蓝壳，背面月亮和星座、金色镜头圈，屏幕亮着放歌；四指从背后托住，屏幕朝脸，拇指搭在屏幕右边沿'),
    phone_case_c=H(*CASE, '樱花粉壳，背面斜着一枝樱花，屏幕亮着刷照片；四指从背后托住，屏幕朝脸，拇指搭在屏幕右边沿'))
for i in LIST:
    ITEMS[i]['hold'] = HOLD[i]
