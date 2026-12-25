"""DeepSeek 战斗服的分层原画：每张从哪边看、一厘米几个像素、哪一块是头发。底色照 kit/art/deepseek_battle/LAYERS.md。

bangs / sides              立绘上拆下来的刘海、垂到胸前的两绺卷发
head_l / head_r / head_b   侧面、背面的头部：发箍前面的鬓发、发箍后面的头发、半扎在脑后的那一层
swept_l / swept_r / swept_b   同一个方向、没有头饰的底发：鳍耳、蝴蝶结、飘带挡住的地方用它补
long_l / long_r / long_b / long_in   肩膀以下的大卷，侧面、背面、从正面看进去的里侧
坐标是图片自己的像素；头坐标 (x, d, z) 厘米，和 hair.py 一致。"""
import os

import numpy as np
from scipy.ndimage import binary_dilation, gaussian_filter, gaussian_filter1d, maximum_filter1d, minimum_filter1d

import project as PJ
import trace as TR
from hair import smooth

HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "art", "deepseek_battle")
VIEW = TR.View(15.15, -14.31, 3.61, -11.88, 508.22, 382.4)      # 立绘 deepseek_battle.png 的取景
K, AT = 1.9, (175, 0)                    # 立绘那块 660 见方，放大成 1254
HEAD, MID = 31.03, 16.93                 # 头部图、中段图一厘米几个像素
ALL = ((0, 0), (5000, 0), (5000, 5000), (0, 5000))
flip = lambda q: tuple((1254 - x, y) for x, y in q)      # 左右两张侧面图正好是镜像


def blue(bg):
    """头饰、脸、衣服和头发画在一起的图：离开底色、又偏蓝的才是头发；白荷叶边、皮肤、金边都不要。"""
    k = PJ.keyed(bg)
    return dict(hair=lambda a: k["hair"](a) & (a[..., 2] > a[..., 0] + .10))


def vivid(bg):
    """背面中段图里头发搭在藏青斗篷上：只要亮蓝的，外圈的墨线再补回来。"""
    k = PJ.keyed(bg)
    return dict(hair=lambda a: binary_dilation(gaussian_filter(a[..., 2] - a[..., 0], .8) > .27, iterations=3) & k["hair"](a))


def art(name, view, bg, areas=None, rest=(), key=PJ.keyed, **kw):
    return PJ.Art(os.path.join(HERE, name + ".jpg"), view, areas=areas or dict(hair=ALL), rest=rest, **key(bg), **kw)


def flat(f, r, c, s, y0):
    """正对着看的图：身体中轴在第 c 列，下巴尖在第 y0 行，一厘米 s 个像素。"""
    return TR.Flat(f, r, ((-20, c - 20 * s), (20, c + 20 * s)), ((24, y0 - 24 * s), (0, y0), (-60, y0 + 60 * s)))


L, R, B, F = ((1, 0, 0), (0, -1, 0)), ((-1, 0, 0), (0, 1, 0)), ((0, -1, 0), (-1, 0, 0)), ((0, 1, 0), (1, 0, 0))
# 侧面图：发箍前面垂下来的鬓发；发箍后面的头发，鳍耳和飘带挖掉
TEMPLE = ((365, 270), (440, 278), (478, 300), (510, 350), (536, 410), (551, 470), (558, 520), (555, 545), (555, 640), (576, 690), (570, 738), (540, 778), (500, 800), (470, 818), (430, 842), (380, 850), (60, 870), (60, 420), (200, 330))
SIDEBURN = ((300, 330), (700, 330), (700, 800), (300, 800))      # 鬓角底下垫的底发：原图里那块是画出来的眼睛和发箍，模型的眼睛更靠前，空着会露一块皮肤
EYE = ((285, 550), (352, 556), (402, 606), (462, 690), (430, 745), (280, 752), (262, 690))
BEHIND = ((640, 240), (780, 240), (1000, 420), (1254, 1000), (1254, 1254), (1040, 1254), (940, 1124), (850, 1050), (762, 1008), (716, 1000), (716, 900), (690, 780), (668, 640), (722, 600), (724, 536), (706, 520), (714, 450), (700, 380), (680, 320), (650, 285))
FIN = ((600, 588), (720, 582), (806, 628), (886, 690), (966, 752), (905, 784), (800, 806), (700, 780), (640, 700))
TAILS = ((582, 600), (660, 600), (726, 905), (640, 975), (552, 890))
UP = ((606, 283), (530, 290), (470, 310), (408, 350), (364, 408), (338, 470), (328, 540), (326, 640), (326, 800), (322, 960), (345, 1010), (360, 1254), (852, 1254), (866, 1010), (888, 960), (886, 800), (886, 640), (884, 540), (874, 470), (848, 408), (804, 350), (742, 310), (682, 290))
BOW = ((548, 518), (662, 518), (714, 536), (770, 612), (742, 694), (708, 694), (772, 1000), (650, 1090), (558, 1090), (450, 1003), (512, 694), (478, 694), (443, 612), (498, 536))
DROP = ((586, 690), (588, 800), (592, 880), (583, 940), (572, 1000), (572, 1040), (535, 1046), (520, 1062), (506, 1062), (500, 1085), (480, 1100), (478, 1130), (484, 1180), (498, 1254), (446, 1254), (436, 1200), (428, 1160), (436, 1110), (420, 1070), (430, 1010), (452, 950), (470, 880), (474, 820), (500, 800), (540, 778), (570, 738))
CURL_R = ((322, 800), (332, 832), (345, 846), (400, 840), (428, 838), (470, 870), (520, 880), (600, 930), (600, 1210), (370, 1210), (370, 1050), (430, 1000), (340, 940), (322, 860))
CURL_L = ((740, 830), (772, 784), (800, 768), (822, 754), (836, 700), (845, 640), (905, 640), (960, 1000), (960, 1210), (780, 1210), (735, 1000))
TIER = ((400, 0), (425, 60), (392, 120), (366, 200), (354, 260), (344, 330), (350, 410), (400, 452), (480, 472), (617, 474), (754, 472), (834, 452), (884, 410), (890, 330), (880, 260), (868, 200), (842, 120), (809, 60), (834, 0))

BANGS = art("bangs", VIEW, "#6FBE7B", k=K, at=AT)
SIDES = art("sides", VIEW, "#72BF7D", dict(lock=ALL, side_r=CURL_R, side_l=CURL_L), k=K, at=AT)
HEAD_L = art("head_l", flat(*L, 504.2, HEAD, 966.6), "#75BF80", dict(behind=BEHIND, temple=TEMPLE, drop=DROP, eye=EYE, fin=FIN, tails=TAILS), ("eye", "fin", "tails"), key=blue)
HEAD_R = art("head_r", flat(*R, 749.8, HEAD, 966.6), "#76BE80", dict(behind=flip(BEHIND), temple=flip(TEMPLE), drop=flip(DROP), eye=flip(EYE), fin=flip(FIN), tails=flip(TAILS)), ("eye", "fin", "tails"), key=blue)
HEAD_B = art("head_b", flat(*B, 606, HEAD, 966.6), "#78BE82", dict(up=UP, bow=BOW), ("bow",), key=blue)
SWEPT_L, SWEPT_R, SWEPT_B = art("swept_l", flat(*L, 504.2, HEAD, 966.6), "#71C285", dict(hair=ALL, burn=SIDEBURN)), art("swept_r", flat(*R, 749.8, HEAD, 966.6), "#70C286", dict(hair=ALL, burn=flip(SIDEBURN))), art("swept_b", flat(*B, 606, HEAD, 966.6), "#76BF81")
LONG_L, LONG_R = art("long_l", flat(*L, 485.9, MID, 19.95), "#72C17F"), art("long_r", flat(*R, 768.1, MID, 19.95), "#70C081")
MID_B = art("mid_b", flat(*B, 617, MID, 19.95), "#77BE82", dict(tier=TIER), key=vivid)
LONG_B, LONG_IN = art("long_b", flat(*B, 607, MID, 19.95), "#75C182"), art("long_in", flat(*F, 631, MID, 19.95), "#78BF83", dict(in_r=((0, 0), (631, 0), (631, 1254), (0, 1254)), in_l=((631, 0), (1254, 0), (1254, 1254), (631, 1254))))

SHEETS = (BANGS, SIDES, HEAD_L, HEAD_R, HEAD_B, SWEPT_L, SWEPT_R, SWEPT_B, LONG_L, LONG_R, LONG_B, LONG_IN, MID_B)


class Stack:
    """同一个方向的几张画叠成一张，给 project.blend 用：后写的压着先写的，被挖掉的地方露出底下那张；每张只管一段高度。"""

    def __init__(self, *layers):
        self.layers, self.view = layers, layers[0][0].view

    def look(self, P, N, names, trim=4):
        C, M = 0, np.zeros(len(P))
        for a, n, share, tint in self.layers:
            c, k, m = a.look(P, N, n, trim)
            m = (m * share(P[:, 2]))[:, None]
            C, M = C * (1 - m) + np.clip(c * (tint(P[:, 2:]) if callable(tint) else tint), 0, 1) * m, M + (1 - M) * m[:, 0]
        return C / np.maximum(M, 1e-3)[:, None], k, M


high = lambda z: smooth((z + 5.5) / 3)      # 肩膀以上用头部图，以下用中段图，在下巴底下交接
low = lambda z: 1 - high(z)
ONE1 = lambda z: np.ones_like(z)
ONE, SIDE, REAR = np.ones(3), np.array([1.14, 1.10, .94]), np.array([1.04, 1.01, .97])      # 重画的底发比原图亮蓝一点，调回来
lift = lambda z: 1 + np.array([.30, .14, 0]) * smooth((z + 16) / 11)                      # 背后那张的上头比头部图深，越往上越往头部图靠
LEFT = Stack((SWEPT_L, ["hair", "burn"], high, SIDE), (HEAD_L, ["behind"], high, ONE), (LONG_L, ["hair"], low, ONE))
RIGHT = Stack((SWEPT_R, ["hair", "burn"], high, SIDE), (HEAD_R, ["behind"], high, ONE), (LONG_R, ["hair"], low, ONE))
BACK = Stack((SWEPT_B, ["hair"], high, REAR), (HEAD_B, ["up"], high, ONE), (LONG_B, ["hair"], low, lift))
TEMPLE_L, TEMPLE_R = Stack((SWEPT_L, ["burn"], ONE1, SIDE), (HEAD_L, ["temple"], ONE1, ONE)), Stack((SWEPT_R, ["burn"], ONE1, SIDE), (HEAD_R, ["temple"], ONE1, ONE))
# 半扎的那一层：侧面到下巴为止，背面照中段图剪成一层搭在斗篷上的卷
TIER_L, TIER_R = Stack((SWEPT_L, ["hair", "burn"], high, SIDE), (HEAD_L, ["behind"], high, ONE)), Stack((SWEPT_R, ["hair", "burn"], high, SIDE), (HEAD_R, ["behind"], high, ONE))
TIER_B = Stack((SWEPT_B, ["hair"], high, REAR), (HEAD_B, ["up"], high, ONE), (MID_B, ["tier"], low, ONE))


class Mask:
    """立绘的刘海：只在画里头发的外轮廓以内说了算，轮廓外面让给侧面图。"""

    def __init__(self, art, name):
        m = art.region(name)
        y = np.flatnonzero(m.any(1))
        lo, hi = m[y].argmax(1), m.shape[1] - 1 - m[y][:, ::-1].argmax(1)
        self.art, self.name, self.view, self.y = art, name, art.view, y
        self.lo, self.hi = gaussian_filter1d(minimum_filter1d(lo.astype(float), 15), 8), gaussian_filter1d(maximum_filter1d(hi.astype(float), 15), 8)

    def look(self, P, N, names, trim=4):
        q, a = self.art.px(P), self.art
        lo, hi = np.interp(q[:, 1], self.y, self.lo), np.interp(q[:, 1], self.y, self.hi)
        free = smooth((720 - q[:, 1]) / 90)                                      # 鬓角以上：轮廓外面接着涂边上的发色，一直到发箍；鬓角以下照画剪
        w = free + (1 - free) * np.clip((np.minimum(q[:, 0] - lo, hi - q[:, 0]) + 2) / 6, 1e-5, 1)
        q[:, 0] += (np.clip(q[:, 0], lo + 16, hi - 16) - q[:, 0]) * free
        soft, img = a.masks((self.name,), trim)
        on = (q > 1).all(1) & (q[:, 0] < a.img.shape[1] - 2) & (q[:, 1] < a.img.shape[0] - 2)
        return a.take(q, img), PJ.facing(N, self.view.f) * w, a.take(q, soft)[:, 0] * on


FRINGE = Mask(BANGS, "hair")
