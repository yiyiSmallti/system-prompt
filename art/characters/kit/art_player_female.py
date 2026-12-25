"""女主角头发的原画：四张头（head_*）、刘海、鬓发、发梢，各自的取景，和每一层头发在画里占的地方。

头发在画里分里外两层：外面一层从发旋罩下来，收成几个大尖；底下一层更碎，梢子往外翘。这里照墨线把两层分开，
cut_player_female.py 再各自铺成弯片。发梢和开衫颜色一样，衣服上的那一截只能圈出来。坐标都是图片自己的像素（1254 见方）。
"""
import copy
import functools
import os

import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import binary_closing, binary_dilation, binary_erosion, binary_opening, distance_transform_edt, gaussian_filter, label

import project as PJ
import trace as TR
from hair import smooth, unit

HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "art/player_female/")
SCALE = 32.31                                       # 一厘米几个像素
CHIN_ROW = 965.6                                    # 下巴尖在哪一行（按眼睛和鼻子对的，侧面那张下半张脸画长了一点）
GREY = np.array([.995, 1.03, .995], np.float32)      # 剪下来的几张都比设定图偏紫，拉回中性的黑
SHEEN = .13                                         # 头发亮部压暗几成：贴到弯面上以后亮块比画里显眼
LEAN = 2.2                                          # 正面、背面那两张头是歪的，往她右手边倒这么多度


class Sheet(TR.View):
    """正对着的一张画。f 朝镜头，r 是画面往右，(cx, cy) 是下巴尖那一点（r 方向上为 0、z = 0）落在哪个像素，lean 是画里的头往画面左边歪几度。"""

    def __init__(self, f, r, cx, cy=CHIN_ROW, lean=0.0, s=SCALE):
        self.f, self.r, self.c, self.s = unit(np.array(f, float)), unit(np.array(r, float)), np.array([cx, cy], float), s
        a = np.radians(lean)
        self.m = np.array([[np.cos(a), -np.sin(a)], [np.sin(a), np.cos(a)]])       # (画面右, 上) 里的头 -> 画

    def px(self, p):
        p = np.asarray(p, float)
        return self.c + np.stack([p @ self.r, p[..., 2]], -1) @ self.m.T * self.s * [1, -1]

    def base(self, q):
        h = ((np.atleast_2d(np.asarray(q, float)) - self.c) / self.s * [1, -1]) @ self.m
        return h[:, :1] * self.r + h[:, 1:] * np.array([0, 0, 1.0])

    def at(self, q, a):
        """这些像素、往镜头那边 a 厘米处的点（a 沿 f 量，不管正面侧面背面）。"""
        return self.base(q) + self.f * np.broadcast_to(np.asarray(a, float), (len(np.atleast_2d(q)),))[:, None]


class Side(Sheet):
    """侧面的画。太阳穴上那一绺在这个角度往里收，从正面看却一直盖到眼角：下半截横着撑开，前沿直着下来（只管贴在哪里，画不动）。"""
    EDGE = np.array([(500, 346), (552, 351), (590, 363), (627, 381), (656, 398), (674, 414), (690, 440)], float)      # 画里它的前沿：(行, 列)，照左边那张
    KEEP, TO = 2.4, 5.8                                                             # 从哪里开始撑（发夹那一绺不动）、撑到多深

    def base(self, q):
        P = super().base(q)
        z, d = P[:, 2], P[:, 1]
        e = (LEFT_AXIS - np.interp((CHIN_ROW - z * SCALE), *self.EDGE.T)) / SCALE
        k = 1 + np.clip((self.TO - self.KEEP) / np.maximum(e - self.KEEP, .5) - 1, 0, 1.3) * smooth((14.5 - z) / 2)
        P[:, 1] = np.where(d > self.KEEP, self.KEEP + (d - self.KEEP) * k, d)
        return P


class Short(Sheet):
    """正面那张最外面的两绺：一直垂到脸颊，可是侧面看眼睛是露着的。下半截竖着收短，梢子停在眼睛上沿。"""
    TOP, K = 14.6, .54

    def base(self, q):
        P = super().base(q)
        P[:, 2] = np.where(P[:, 2] < self.TOP, self.TOP - (self.TOP - P[:, 2]) * self.K, P[:, 2])
        return P


LEFT_AXIS = 249 + 8.9 * SCALE
FRONT = Sheet((0, 1, 0), (1, 0, 0), 627, lean=LEAN)
BACK = Sheet((0, -1, 0), (-1, 0, 0), 627, lean=-LEAN)
LEFT = Side((1, 0, 0), (0, -1, 0), LEFT_AXIS)
RIGHT = Side((-1, 0, 0), (0, 1, 0), 1247 - LEFT_AXIS)


def dark(a, rim=1.0):
    """每个像素有几成是头发：黑发，加上梢子边上那道紫色的轮廓光（rim）。底色、脸、白领子是 0。"""
    r, g, b = (gaussian_filter(a[..., i], .7) for i in range(3))
    lum = r * .299 + g * .587 + b * .114
    warm = np.maximum(smooth((r - b - .04) / .06) * smooth((lum - .44) / .12), smooth((r - b - .065) / .035))      # 皮肤、耳朵；脸边上的梢子也偏棕，但是深
    return np.clip(np.maximum((.72 - lum) / .20, np.minimum((b - r - .055) / .05, (.93 - lum) / .05) * rim), 0, 1) * (1 - warm)


class Layers(PJ.Art):
    """一张画拆成几层：areas 照样圈多边形，后写的压着先写的，两层之间的界线再挪到近旁的墨线上。rest 里的不要。
    名字里带 + 的并到 + 前面那一层去。plain 圈出白领子：那里带紫色的是领子的影子，不是头发的轮廓光。glow 是轮廓光压暗几成，tint 是整张的颜色乘多少（几张画的黑不一样，都调到同一种紫灰的黑），hem 是每一层边上多宽压成暗的，wisps 行以上的细飘丝不要。"""

    def __init__(self, path, view, areas, rest=(), glow=.8, slack=9, plain=None, tint=(1, 1, 1), hem=15, wisps=0, **k):
        super().__init__(HERE + path, view, areas=areas, rest=rest, hair=lambda a: dark(a) > .5, fade=dark, **k)
        self.glow, self.slack, self.plain, self.tint, self.hem, self.wisps = glow, slack, plain, np.array(tint, np.float32) * GREY, hem, wisps

    @functools.cached_property
    def img(self):
        """梢子上的紫色轮廓光压暗一点：转到别的角度它就不在边上了。"""
        a = np.asarray(Image.open(self.path).convert("RGB"), np.float32) / 255
        lum = a @ PJ.LUM
        k = smooth((a[..., 2] - a[..., 0] - .06) / .08) * smooth((lum - .42) / .12) * self.glow
        a = a * (1 - k * (1 - .27 / np.maximum(lum, .1)))[..., None]
        a = a * (1 - (1 - self.tint * (1 - SHEEN * smooth((lum - .25) / .12))[..., None]) * dark(a)[..., None])
        if self.plain:                                                              # 领子整个刷成底色，梢子边上才抠得干净
            m = self._fill(self.plain)
            hair = binary_opening(dark(a, 0) > .6, iterations=3)                    # 领子的墨线细，梢子粗
            m &= ~binary_dilation(hair, iterations=2) | (dark(a, 0) < .3) & ~binary_dilation(hair, iterations=1)
            a[m] = np.median(a[:6].reshape(-1, 3), 0)
        if self.patch:
            for q, lean in self.patch:
                a = self._comb(a, q, lean) if np.isscalar(lean) else self._clone(a, q, lean)
        return a

    def _clone(self, a, q, by):
        """框里那块东西贴着轮廓边，上下接不过来：从旁边 by 个像素的地方照搬一块头发。"""
        w = gaussian_filter(binary_dilation(self._fill(q), iterations=5).astype(np.float32), 2)[..., None]
        return a + (np.roll(a, (-by[1], -by[0]), (0, 1)) - a) * w

    def _comb(self, a, q, lean):
        """框里那块东西抹掉：顺着发丝（往下 1 往右 lean）从上沿、下沿两头接过来。"""
        x, y = np.array(q, int).T
        y0, y1, x0, x1 = y.min(), y.max(), x.min(), x.max()
        Y, X = np.mgrid[y0:y1, x0:x1]
        pick = lambda row, Y0: a[np.clip(row, 0, 1253), np.clip((X + lean * (Y0 - Y)).round().astype(int), 0, 1253)]
        t = smooth((Y - y0) / (y1 - y0))[..., None]
        rows = [pick(y0 - 2 - (Y - y0) % 9, y0) * (1 - t) + pick(y1 + 2 + (y1 - Y) % 9, y1) * t]
        out, m = a.copy(), self._fill(q)[y0:y1, x0:x1]
        out[y0:y1, x0:x1][m] = rows[0][m]
        return out

    def cut(self, name, under=0, above=None, **k):
        """压在别的层底下的那一截：从墨线里面 8 个像素的地方翻过去，再抹匀，不把边上的墨线也带进去。"""
        C, al, M = PJ.Art.cut(self, name, under, above, **k) if above is None or not under else self._slide(name, under, above, **k)
        if self.hem:                                                                # 每一层的边都收成暗的：画里那是两绺头发之间的缝，不是亮边
            y, x = np.flatnonzero(M.any(1)), np.flatnonzero(M.any(0))
            q = slice(max(y[0] - 20, 0), y[-1] + 21), slice(max(x[0] - 20, 0), x[-1] + 21)
            e = distance_transform_edt(M[q])                                        # 遮罩外面是 0：连同滤进来的那几个像素一起
            C[q] *= (1 - smooth((self.hem - e) / (self.hem * .6)) * (1 - np.minimum(1, .20 / np.maximum(C[q] @ PJ.LUM, .05))))[..., None]
        return C, al, M

    def _slide(self, name, under, above, **k):
        strip = binary_dilation(above, iterations=8) & self.region(name)
        one = copy.copy(self)
        one.__dict__["labels"] = np.where(strip, -1, self.labels)
        C, al, M = PJ.Art.cut(one, name, under + 8, above | strip, **k)
        hid = (above | strip) & M
        w = gaussian_filter(hid.astype(np.float32), 3) * hid
        soft = np.stack([gaussian_filter(C[..., i] * M, 5) for i in range(3)], -1) / np.maximum(gaussian_filter(M.astype(np.float32), 5), .05)[..., None]
        return C + (soft - C) * np.clip(w * 1.3, 0, 1)[..., None], al, M

    def _fill(self, q):
        im = Image.new("L", (1254, 1254), 0)
        ImageDraw.Draw(im).polygon([tuple(p) for p in q], fill=255)
        return np.asarray(im) > 0

    @functools.cached_property
    def labels(self):
        from skimage.segmentation import watershed
        raw = np.asarray(Image.open(self.path).convert("RGB"), np.float32) / 255
        for q, by in self.patch:
            raw = raw if np.isscalar(by) else self._clone(raw, q, by)
        self.names = names = list(self.areas)
        im = Image.new("I", raw.shape[1::-1], 0)
        for i, n in enumerate(names):
            ImageDraw.Draw(im).polygon([tuple(p) for p in PJ.rounded(self.areas[n], r=5)], fill=i + 1)
        lab = np.asarray(im).astype(np.int32)
        mark = np.zeros_like(lab)
        for i in range(1, len(names) + 1):
            m = lab == i
            thin = m & ~binary_dilation(binary_opening(m, iterations=self.slack), iterations=2)      # 尖梢比让出来的还窄，照圈的算
            mark[binary_erosion(m, iterations=self.slack) | thin] = i
        cut = watershed(PJ.ridge(raw), mark, mask=lab > 0)
        near = distance_transform_edt(binary_erosion(cut > 0, iterations=1)) > 0                     # 层与层的交界磨顺，不留锯齿
        w = np.array([gaussian_filter((cut == i).astype(np.float32), 3.5) if i else np.zeros(cut.shape, np.float32) for i in range(len(names) + 1)])
        cut = np.where(near & (w.max(0) > .3), w.argmax(0), cut)
        cut[~(dark(self.img) > .5)] = 0
        for i in range(1, len(names) + 1):                                             # 细得只剩几个像素的碎丝不要，粗的地方接出去的尖留着
            y, x = np.flatnonzero((cut == i).any(1)), np.flatnonzero((cut == i).any(0))
            if len(y):
                q = cut[max(y[0] - 4, 0):y[-1] + 5, max(x[0] - 4, 0):x[-1] + 5]
                m = q == i
                keep = binary_dilation(binary_opening(m, iterations=3), mask=m, iterations=45)
                top = self.wisps - max(y[0] - 4, 0)
                if top > 0:
                    keep[:top] &= binary_dilation(binary_opening(m, iterations=9), mask=m, iterations=6)[:top]
                n, _ = label(keep)
                keep &= np.bincount(n.ravel())[n] > 700
                q[m & ~keep] = 0
        to = np.array([0] + [names.index(n.split("+")[0]) + 1 if n.split("+")[0] not in self.rest else 0 for n in names])
        return to[cut] - 1


def flip(q):
    """左侧那张上圈的，搬到右侧那张上：两张画左右对称着画。"""
    return [(1247 - x, y) for x, y in q]


# ---- 侧面 ---------------------------------------------------------------------------------------------
LOW = [(690, 600), (930, 600), (944, 860), (1020, 960), (1240, 1000), (1240, 1180), (700, 1180), (700, 1000), (690, 900)]
COLLAR = [(440, 1254), (440, 1080), (520, 1036), (600, 986), (700, 960), (770, 960), (840, 990), (850, 1060), (880, 1254)]
# 外面一层：从鬓角那一绺的前沿起，罩过耳朵上面，到脑后那道长墨线为止；耳朵后面一大绺垂到胸前，中间一个往前勾的尖
SIDE_UP = [(376, 272), (374, 310), (362, 372), (352, 440), (346, 500), (351, 552), (363, 590), (394, 608), (426, 634), (450, 668), (463, 700), (460, 716), (440, 762), (412, 830), (420, 836), (452, 812), (446, 872), (462, 880), (500, 838), (540, 776), (572, 700), (578, 648),
           (604, 640), (632, 668), (640, 720), (628, 770), (606, 800), (602, 870), (604, 900), (590, 945), (560, 990), (532, 1010), (548, 1016), (590, 990), (612, 965), (600, 1020), (570, 1070), (500, 1104), (512, 1114), (560, 1110),
           (612, 1068), (650, 1000), (676, 948), (700, 880), (710, 800), (712, 740), (722, 800), (740, 850), (722, 893), (738, 912), (790, 902), (838, 862), (866, 800), (882, 716), (872, 640), (846, 560), (800, 455), (716, 338), (631, 258), (560, 240), (440, 246)]
SIDE_BACK = [(956, 470), (972, 500), (992, 580), (1012, 628), (1060, 664), (1135, 684), (1245, 700), (1245, 1000), (1100, 1004), (1020, 968), (969, 922), (942, 862), (932, 780), (922, 690), (924, 600), (938, 540)]      # 脑后往后翘的三个大尖
SIDE_REAR = [(631, 262), (716, 345), (803, 458), (877, 593), (915, 690), (924, 600), (948, 520), (925, 440), (862, 348), (796, 294), (700, 256)]      # 只给头顶那张借颜色
CARDIGAN = [(585, 1185), (610, 1158), (640, 1128), (700, 1084), (760, 1060), (828, 1040), (848, 1056), (872, 1130), (886, 1185)]
# 压在开衫上的几个尖，圈回来
SIDE_TIPS = [[(800, 1010), (850, 1010), (872, 1076), (900, 1112), (936, 1128), (930, 1140), (890, 1132), (850, 1096), (818, 1046)]]
EAR_L = [(566, 660), (590, 646), (612, 646), (640, 690), (640, 745), (606, 806), (566, 822)]
FACE_L = [(225, 520), (346, 500), (351, 552), (363, 590), (394, 608), (426, 634), (450, 668), (463, 700), (460, 716), (440, 762), (412, 830), (420, 838), (452, 812), (446, 872), (462, 882), (502, 838), (540, 776), (566, 720), (566, 822), (600, 812), (604, 900), (588, 946), (556, 990), (530, 1012), (505, 1160), (100, 1180), (100, 520)]
MID_L = [(100, 185), (362, 200), (376, 272), (374, 310), (362, 372), (352, 440), (346, 500), (346, 700), (100, 700)]      # 侧面看见的刘海：另有正面那张画，这里不要

BROW_L = [(376, 611), (472, 611), (472, 634), (376, 634)], .42
LASH_L = [(436, 676), (484, 676), (484, 699), (436, 699)], .1
CLIP_L = [(456, 508), (542, 508), (542, 588), (456, 588)], .14


def side(path, view, m):
    f = (lambda q: q) if m > 0 else flip
    areas = dict(low=f(LOW), up=f(SIDE_UP), rear=f(SIDE_REAR), back=f(SIDE_BACK), cloth=f(CARDIGAN), **{f"low+{i}": f(q) for i, q in enumerate(SIDE_TIPS)}, fringe=f(MID_L), face=f(FACE_L), ear=f(EAR_L))
    return Layers(path, view, areas, rest=("cloth", "fringe", "face", "ear"), plain=f(COLLAR), tint=(1.06, 1.08, .97) if m > 0 else (.92, .96, .90), patch=[(f(q), k * m) for q, k in ([BROW_L, LASH_L, CLIP_L] if m > 0 else [BROW_L, LASH_L])])      # 画在头发上面的眉毛抹掉；左边那张上的发夹也抹掉，另外做


HEAD_L, HEAD_R = side("head_l.jpg", LEFT, 1), side("head_r.jpg", RIGHT, -1)

# ---- 背面 ---------------------------------------------------------------------------------------------
_b = lambda q: [(140 + x / 1.6, 640 + y / 1.6) for x, y in q]                      # 在放大 1.6 倍的那张上描的
BACK_UP = _b([(60, 330), (170, 352), (165, 370), (130, 440), (80, 490), (-12, 514), (-12, 524), (70, 520), (130, 480), (188, 418), (228, 366), (262, 300), (280, 210), (294, 110), (306, 0), (325, -70),
              (372, 0), (372, 100), (386, 212), (428, 292), (500, 364), (545, 398), (618, 430), (632, 400), (605, 444), (572, 466), (655, 450), (705, 418), (765, 350), (800, 388), (850, 434), (955, 484), (905, 436), (870, 386),
              (830, 332), (850, 250), (890, 180), (925, 95), (965, 0), (1000, -60), (1046, 40), (1058, 150), (1056, 270), (1000, 345), (950, 390), (890, 444), (965, 404), (1050, 345), (1110, 300), (1172, 222), (1206, 120), (1212, 250),
              (1204, 410), (1250, 280), (1280, 160), (1284, 220), (1312, 352), (1370, 444), (1450, 516), (1560, 556), (1580, 500), (1700, 300), (1700, -726), (-60, -726), (-60, 330)])
CLIP_B = [(276, 514), (362, 512), (366, 594), (276, 598)]
AHOGE_B = [(590, 185), (668, 185), (668, 262), (650, 276), (632, 262)]
CLOTH_B = [(60, 1195), (140, 1166), (287, 1120), (371, 1088), (395, 1063), (409, 1048), (452, 1044), (700, 1042), (802, 1051), (852, 1069), (909, 1097), (965, 1120), (1015, 1138), (1130, 1177), (1200, 1200), (1200, 1254), (60, 1254)]
# 压在开衫上的尖
BACK_TIPS = [_b(q) for q in ([(396, 620), (408, 690), (385, 730), (340, 766), (288, 790), (345, 794), (398, 789), (432, 770), (472, 725), (497, 660), (502, 620)], [(577, 620), (570, 700), (546, 765), (490, 834), (520, 824), (580, 787), (632, 730), (670, 650), (674, 620)],
                             [(703, 620), (700, 700), (670, 780), (606, 868), (642, 860), (702, 818), (750, 760), (775, 702), (775, 620)], [(773, 620), (773, 702), (799, 770), (858, 837), (928, 866), (897, 840), (870, 770), (860, 700), (859, 620)],
                             [(846, 610), (895, 690), (940, 754), (1000, 832), (1030, 856), (1017, 812), (1042, 820), (1068, 836), (1032, 785), (1002, 715), (975, 610)], [(1070, 610), (1075, 700), (1100, 747), (1140, 782), (1192, 804), (1177, 780), (1152, 740), (1142, 690), (1148, 610)])]
# 头顶两边的轮廓归头顶那张弯片画，这一片到这条线为止：(高度, 离正中多远)
SKY = ((14.0, 11.2), (15, 10.45), (16, 9.8), (17, 9.15), (18, 8.45), (19, 7.55), (20, 6.55), (21, 5.3), (22, 3.85), (22.8, 2.4), (23.2, .6))
SKY_B = {f"sky+{i}": [tuple(BACK.px(np.array([s * x, 0, z]))) for z, x in SKY] + [tuple(BACK.px(np.array([s * x, 0, z]))) for z, x in ((25, .6), (25, 15), (14.0, 15))] for i, s in enumerate((-1, 1))}
# 两边离开大片一厘米、和它平行着往下绕的细丝：正后面看是飘丝，从正面看就成了悬空的钩子
LOOSE_B = [[(150, 440), (308, 465), (300, 481), (293, 505), (288, 540), (283, 575), (276, 612), (269, 650), (262, 690), (256, 730), (252, 800), (246, 850), (236, 885), (150, 900)],
           [(994, 505), (1180, 505), (1180, 665), (1040, 668), (1028, 640), (1017, 600), (1009, 570), (1002, 545), (998, 525)], [(1024, 730), (1180, 736), (1180, 900), (1024, 900), (1020, 800)]]
SKY_B |= {f"sky+{i + 2}": q for i, q in enumerate(LOOSE_B)}
HEAD_B = Layers("head_b.jpg", BACK, dict(low=[(60, 560), (1200, 560), (1200, 1200), (60, 1200)], up=BACK_UP, cloth=CLOTH_B, **{f"low+{i}": q for i, q in enumerate(BACK_TIPS)}, ahoge=AHOGE_B, sky=[(60, 0), (1200, 0), (1200, 216), (60, 216)], **SKY_B), rest=("cloth", "ahoge", "sky"), wisps=430,
                plain=[(380, 960), (870, 960), (870, 1080), (380, 1080)], patch=[(CLIP_B, (88, 0))], tint=(1.01, 1.0, 1.0))

# ---- 正面 ---------------------------------------------------------------------------------------------
# 正面只要中间几绺；最外面那两绺在太阳穴上拐过去了，用侧面那张画
BANGS = Layers("bangs.jpg", FRONT, dict(side=[(200, 200), (1000, 200), (1000, 900), (200, 900)],
                                        bangs=[(600, 283), (560, 298), (520, 322), (480, 356), (450, 410), (425, 490), (412, 590), (414, 650), (420, 700), (445, 748), (520, 752), (560, 800), (700, 800), (740, 765), (795, 765),
                                        (812, 700), (810, 610), (800, 510), (765, 420), (700, 355), (660, 315), (625, 292)]), rest=("side",), hem=0, tint=(.96, .94, .94))
TEMPLE = Layers("bangs.jpg", Short((0, 1, 0), (1, 0, 0), 627, lean=LEAN), dict(
    side=[(200, 200), (1000, 200), (1000, 900), (200, 900)],
    r=[(560, 285), (500, 300), (430, 340), (370, 410), (335, 500), (308, 600), (300, 740), (350, 850), (424, 850), (440, 806), (444, 748), (420, 700), (414, 650), (412, 590), (425, 490), (450, 410), (480, 356), (520, 322), (560, 298)],
    l=[(625, 290), (700, 295), (770, 330), (830, 400), (868, 490), (896, 600), (900, 740), (870, 856), (800, 850), (780, 820), (786, 768), (812, 700), (810, 610), (800, 510), (765, 420), (700, 355), (660, 315)]), rest=("side",), slack=2, hem=0, tint=(.96, .94, .94))
SIDES = Layers("sides.jpg", FRONT, dict(l=[(640, 620), (1254, 620), (1254, 1254), (640, 1254)], r=[(0, 620), (640, 620), (640, 1254), (0, 1254)]), slack=2, hem=9, tint=(.84, .84, .79))      # 耳朵后面垂到胸前的那两绺，上半截在别的头发底下
HEAD_F = Layers("head_f.jpg", FRONT, dict(top=[(250, 520), (250, 215), (590, 215), (600, 290), (612, 290), (622, 215), (960, 215), (960, 520)]), slack=2)      # 只借头顶
SWEPT = [Layers(f"swept_{k}.jpg", v, dict(hair=[(0, 190), (1254, 190), (1254, 1130), (0, 1130)]), slack=2, patch=[([(0, 950), (1254, 950), (1254, 1134), (0, 1134)], (0, -190))]) for k, v in (("l", LEFT), ("r", RIGHT), ("b", BACK))]      # 贴着头皮的底层
