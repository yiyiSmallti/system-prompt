"""女主角头发的原画：四张头（head_*）、刘海、鬓发、发梢，各自的取景，和每一层头发在画里占的地方。

头发在画里分里外两层：外面一层从发旋罩下来，收成几个大尖；底下一层更碎，梢子往外翘。这里照墨线把两层分开，
cut_player_female.py 再各自铺成弯片。发梢和开衫颜色一样，衣服上的那一截只能圈出来。坐标都是图片自己的像素（1254 见方）。
"""
import copy
import functools
import os

import numpy as np
from PIL import Image, ImageDraw
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import binary_closing, binary_dilation, binary_erosion, binary_opening, distance_transform_edt, gaussian_filter, label

import project as PJ
import trace as TR
from hair import smooth, unit

HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "art/player_female/")
SCALE = 32.31                                       # 一厘米几个像素
CHIN_ROW = 965.6                                    # 下巴尖在哪一行（按眼睛和鼻子对的，侧面那张下半张脸画长了一点）
TONE = np.array([[31, 26, 39], [59, 52, 68], [68, 61, 77], [79, 71, 89], [109, 99, 132]], np.float32) / 255      # 头发从暗到亮（第 5、25、50、75、95 百分位），照立绘量的：暗部蓝黑，亮部蓝紫
PORTRAIT = TR.View(15.19, -13.01, 4.24, -16.42, 539.85, 334.1)      # 立绘的取景，portraits.py 里 player_female 那一行的 view
LEAN = 2.2                                          # 背面那张头是歪的，往她右手边倒这么多度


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


LEFT_AXIS = 249 + 8.9 * SCALE
BACK = Sheet((0, -1, 0), (-1, 0, 0), 627, lean=-LEAN)
LEFT = Sheet((1, 0, 0), (0, -1, 0), LEFT_AXIS)
RIGHT = Sheet((-1, 0, 0), (0, 1, 0), 1247 - LEFT_AXIS)


def dark(a, rim=1.0):
    """每个像素有几成是头发：黑发，加上梢子边上那道紫色的轮廓光（rim）。底色、脸、白领子是 0。"""
    r, g, b = (gaussian_filter(a[..., i], .7) for i in range(3))
    lum = r * .299 + g * .587 + b * .114
    warm = np.maximum(smooth((r - b - .04) / .06) * smooth((lum - .44) / .12), smooth((r - b - .065) / .035))      # 皮肤、耳朵；脸边上的梢子也偏棕，但是深
    return np.clip(np.maximum((.72 - lum) / .20, np.minimum((b - r - .055) / .05, (.93 - lum) / .05) * rim), 0, 1) * (1 - warm)


class Layers(PJ.Art):
    """一张画拆成几层：areas 照样圈多边形，后写的压着先写的，两层之间的界线再挪到近旁的墨线上。rest 里的不要。
    名字里带 + 的并到 + 前面那一层去。plain 圈出白领子：那里带紫色的是领子的影子，不是头发的轮廓光。glow 是轮廓光压暗几成，rim=0 是这张没有轮廓光（发梢之间露出来的淡底色别当成头发），hem 是每一层边上多宽压成暗的，wisps 行以上的细飘丝不要。"""

    def __init__(self, path, view, areas, rest=(), glow=.8, rim=1.0, slack=9, plain=None, hem=15, wisps=0, **k):
        super().__init__(HERE + path, view, areas=areas, rest=rest, hair=lambda a: dark(a, rim) > .5, fade=lambda a: dark(a, rim), **k)
        self.glow, self.slack, self.plain, self.hem, self.wisps = glow, slack, plain, hem, wisps

    @functools.cached_property
    def img(self):
        """梢子上的紫色轮廓光压暗一点：转到别的角度它就不在边上了。"""
        a = np.asarray(Image.open(self.path).convert("RGB"), np.float32) / 255
        lum = a @ PJ.LUM
        k = smooth((a[..., 2] - a[..., 0] - .06) / .08) * smooth((lum - .42) / .12) * self.glow
        a = a * (1 - k * (1 - .27 / np.maximum(lum, .1)))[..., None]
        a = self._tone(a)
        if self.plain:                                                              # 领子整个刷成底色，梢子边上才抠得干净
            m = self._fill(self.plain)
            hair = binary_opening(dark(a, 0) > .6, iterations=3)                    # 领子的墨线细，梢子粗
            m &= ~binary_dilation(hair, iterations=2) | (dark(a, 0) < .3) & ~binary_dilation(hair, iterations=1)
            a[m] = np.median(a[:6].reshape(-1, 3), 0)
        if self.patch:
            for q, lean in self.patch:
                a = self._comb(a, q, lean) if np.isscalar(lean) else self._clone(a, q, lean)
        return a

    @staticmethod
    def _tone(a):
        """几张画的黑深浅、冷暖都不一样：按明暗的百分位一档一档换成立绘的颜色，发丝和亮块原样留着。"""
        hair, lum = dark(a), a @ PJ.LUM
        p = a[binary_erosion(hair > .95, iterations=4)]
        o = p[np.argsort(p @ PJ.LUM)]
        own = np.array([np.median(o[int(max(q - .025, 0) * len(o)):int(min(q + .025, 1) * len(o))], 0) for q in (.05, .25, .50, .75, .95)])
        x = own @ PJ.LUM
        x, y = np.concatenate([[0], x, [1]]), np.concatenate([[[0, 0, 0]], TONE, [TONE[-1] + (1 - x[-1])]])
        was, new = (np.stack([np.interp(lum, x, q[:, i]) for i in range(3)], -1) for q in (np.concatenate([[[0, 0, 0]], own, [[1, 1, 1]]]), y))
        return a + (np.clip(new + (a - was) * .5, 0, 1) - a) * hair[..., None]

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
        y, x = np.flatnonzero(al.max(1) > .02), np.flatnonzero(al.max(0) > .02)
        q = slice(max(y[0] - 20, 0), y[-1] + 21), slice(max(x[0] - 20, 0), x[-1] + 21)
        i = distance_transform_edt(distance_transform_edt(al[q] > .5) < 3, return_distances=False, return_indices=True)      # 最外面三个像素减掉底色以后黑一颗白一颗，换成里面的颜色
        C[q] = C[q][tuple(i)]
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
        cut[~self.hair(self.img)] = 0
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
COLLAR = [(440, 1254), (440, 1080), (520, 1036), (600, 986), (700, 960), (770, 960), (840, 990), (850, 1060), (880, 1254)]
# 外面一层：从鬓角那一绺的前沿起，罩过耳朵上面，到脑后那道长墨线为止，前面的下沿沿着盖过耳朵的那一绺（cut 里的 DROPS）走，藏在它底下。耳朵前后垂下来的不在这里，另外一绺一绺地做
SIDE_UP = [(376, 272), (374, 310), (384, 372), (408, 440), (440, 486), (472, 526), (514, 565), (552, 600), (584, 632), (604, 648), (632, 668), (668, 704), (712, 740), (722, 800), (740, 850), (722, 893), (738, 912), (790, 902), (838, 862), (866, 800), (882, 716), (872, 640), (846, 560), (800, 455), (716, 338), (631, 258), (560, 240), (440, 246)]
SIDE_BACK = [(956, 470), (972, 500), (992, 580), (1012, 628), (1060, 664), (1135, 684), (1245, 700), (1245, 1000), (1100, 1004), (1020, 968), (969, 922), (942, 862), (932, 780), (922, 690), (924, 600), (938, 540)]      # 脑后往后翘的三个大尖
SIDE_REAR = [(631, 262), (716, 345), (803, 458), (877, 593), (915, 690), (924, 600), (948, 520), (925, 440), (862, 348), (796, 294), (700, 256)]      # 只给头顶那张借颜色
CARDIGAN = [(585, 1185), (610, 1158), (640, 1128), (700, 1084), (760, 1060), (828, 1040), (848, 1056), (872, 1130), (886, 1185)]
EAR_L = [(566, 660), (590, 646), (612, 646), (640, 690), (640, 745), (606, 806), (566, 822)]
FACE_L = [(225, 520), (346, 500), (351, 552), (363, 590), (394, 608), (426, 634), (450, 668), (463, 700), (460, 716), (440, 762), (412, 830), (420, 838), (452, 812), (446, 872), (462, 882), (502, 838), (540, 776), (566, 720), (566, 822), (600, 812), (604, 900), (588, 946), (556, 990), (530, 1012), (505, 1160), (100, 1180), (100, 520)]
MID_L = [(100, 185), (362, 200), (376, 272), (374, 310), (362, 372), (352, 440), (346, 500), (346, 700), (100, 700)]      # 侧面看见的刘海：另有正面那张画，这里不要

BROW_L = [(376, 611), (472, 611), (472, 634), (376, 634)], .42
LASH_L = [(436, 676), (484, 676), (484, 699), (436, 699)], .1
CLIP_L = [(450, 500), (546, 500), (546, 596), (450, 596)], (96, 14)


def side(path, view, m):
    f = (lambda q: q) if m > 0 else flip
    areas = dict(up=f(SIDE_UP), rear=f(SIDE_REAR), back=f(SIDE_BACK), cloth=f(CARDIGAN), fringe=f(MID_L), face=f(FACE_L), ear=f(EAR_L))
    return Layers(path, view, areas, rest=("cloth", "fringe", "face", "ear"), plain=f(COLLAR), patch=[(f(q), k * m) for q, k in (BROW_L, LASH_L)] + ([CLIP_L] if m > 0 else []))      # 画在头发上面的眉毛抹掉；左边那张上的发夹也抹掉，另外做


HEAD_L, HEAD_R = side("head_l.jpg", LEFT, 1), side("head_r.jpg", RIGHT, -1)

# ---- 背面 ---------------------------------------------------------------------------------------------
_b = lambda q: [(140 + x / 1.6, 640 + y / 1.6) for x, y in q]                      # 在放大 1.6 倍的那张上描的
BACK_UP = _b([(60, 330), (170, 352), (165, 370), (130, 440), (80, 490), (-12, 514), (-12, 524), (70, 520), (130, 480), (188, 418), (228, 366), (262, 300), (300, 240), (334, 176), (346, 160), (366, 196), (394, 250), (428, 300),
              (500, 364), (545, 398), (618, 430), (632, 400), (605, 444), (572, 466), (655, 450), (705, 418), (765, 350), (800, 388), (850, 434), (955, 484), (905, 436), (870, 386),
              (830, 332), (862, 268), (920, 196), (962, 150), (984, 190), (1014, 250), (1036, 300), (1000, 345), (950, 390), (890, 444), (965, 404), (1050, 345), (1110, 300), (1172, 222), (1206, 120), (1212, 250),
              (1204, 410), (1250, 280), (1280, 160), (1284, 220), (1312, 352), (1370, 444), (1450, 516), (1560, 556), (1580, 500), (1700, 300), (1700, -726), (-60, -726), (-60, 330)])
CLIP_B = [(276, 514), (362, 512), (366, 594), (276, 598)]
AHOGE_B = [(590, 185), (668, 185), (668, 262), (650, 276), (632, 262)]
CLOTH_B = [(60, 1195), (140, 1166), (287, 1120), (371, 1088), (395, 1063), (409, 1048), (452, 1044), (700, 1042), (802, 1051), (852, 1069), (909, 1097), (965, 1120), (1015, 1138), (1130, 1177), (1200, 1200), (1200, 1254), (60, 1254)]
# 两边的轮廓归壳画，这一片到这条线为止，画里翘出去的尖不要（另外做）：(高度, 离正中多远)
SKY = ((-8, 6.4), (-4, 7.0), (-2, 7.6), (0, 8.4), (2, 9.4), (4, 10.4), (6, 11.0), (8, 11.15), (10, 11.15), (12, 11.1), (14, 10.8), (15, 10.45), (16, 10.0), (17, 9.45), (18, 8.8), (19, 8.05), (20, 7.15), (21, 5.95), (22, 4.55), (22.8, 2.9), (23.2, 1.5))
SKY_B = {f"sky+{i}": [tuple(BACK.px(np.array([s * x, 0, z]))) for z, x in SKY] + [tuple(BACK.px(np.array([s * x, 0, z]))) for z, x in ((25, 1.5), (25, 19), (-8, 19))] for i, s in enumerate((-1, 1))}
# 两边离开大片一厘米、和它平行着往下绕的细丝：正后面看是飘丝，从正面看就成了悬空的钩子
LOOSE_B = [[(150, 440), (308, 465), (300, 481), (293, 505), (288, 540), (283, 575), (276, 612), (269, 650), (262, 690), (256, 730), (252, 800), (246, 850), (236, 885), (150, 900)],
           [(994, 505), (1180, 505), (1180, 665), (1040, 668), (1028, 640), (1017, 600), (1009, 570), (1002, 545), (998, 525)], [(1024, 730), (1180, 736), (1180, 900), (1024, 900), (1020, 800)]]
SKY_B |= {f"sky+{i + 2}": q for i, q in enumerate(LOOSE_B)}
HEAD_B = Layers("head_b.jpg", BACK, dict(low=[(60, 560), (1200, 560), (1200, 1200), (60, 1200)], up=BACK_UP, cloth=CLOTH_B, ahoge=AHOGE_B, sky=[(60, 0), (1200, 0), (1200, 216), (60, 216)], **SKY_B), rest=("low", "cloth", "ahoge", "sky"), hem=8, wisps=430,
                plain=[(380, 960), (870, 960), (870, 1080), (380, 1080)], patch=[(CLIP_B, (88, 0))])

# ---- 正面 ---------------------------------------------------------------------------------------------
# 刘海直接用立绘那一层，每一绺单独圈；坐标是在放大 1.8 倍的那张上描的。z = 19.6 往上归头顶那张
_p = lambda q: [(80 + x / 1.8, 150 + y / 1.8) for x, y in q]
SEAM = [(700, 262), (760, 290), (795, 325), (830, 375), (870, 440), (905, 510), (935, 575)]                                      # 中间那绺和右边第一绺的界线
DEEP = [(670, 215), (720, 165), (800, 145), (880, 165), (960, 215), (1040, 285), (1110, 365), (1170, 450), (1220, 540), (1262, 640), (1292, 730), (1308, 800), (1313, 860)]      # 右边两绺之间最深的那道线
LEFT_OF = [(640, 280), (600, 330), (575, 400), (563, 470), (560, 540), (568, 600), (578, 680)]                                   # 中间那绺和左边那绺的界线
LOCKS = Layers("bangs_p.jpg", PORTRAIT, dict(
    l3=_p([(620, 225), (540, 235), (490, 290), (450, 380), (420, 460), (403, 560), (398, 650), (403, 740), (420, 840), (445, 930), (480, 1030), (520, 1110), (580, 1190), (640, 1240), (720, 1290), (720, 1345), (640, 1390), (530, 1422), (360, 1345), (240, 1100), (205, 900), (225, 700), (300, 430), (440, 160)]),
    l2=_p(LEFT_OF[::-1] + [(620, 240), (540, 240), (500, 330), (460, 400), (430, 470), (408, 560), (403, 650), (407, 740), (424, 840), (448, 930), (484, 1030), (524, 1110), (584, 1190), (640, 1238), (682, 1245), (676, 1226), (620, 1196), (590, 1160), (590, 1120), (668, 1142), (650, 1100), (610, 1040), (590, 930), (580, 830)]),
    r1=_p(SEAM + [(945, 630), (1000, 720), (1080, 815), (1160, 885), (1275, 900), (1313, 870)] + DEEP[::-1]),
    r2=_p(DEEP + [(1306, 900), (1296, 950), (1215, 1040), (1180, 1135), (1225, 1210), (1300, 1215), (1330, 1180), (1305, 1350), (1335, 1362), (1400, 1260), (1436, 1130), (1449, 1000), (1449, 900), (1445, 800), (1430, 690), (1420, 600), (1370, 480), (1310, 375), (1240, 270), (1150, 180), (1040, 95), (930, 55), (800, 30), (700, 60), (645, 130), (650, 215)]),
    c=_p(LEFT_OF + [(592, 760), (622, 860), (662, 940), (720, 1030), (785, 1110), (805, 1140), (900, 1130), (1075, 1030), (1075, 1005), (1000, 1000), (1025, 900), (1065, 885), (1045, 872), (1020, 850), (1005, 780), (985, 690), (962, 635)] + SEAM[::-1]),
    top=_p([(100, 480), (393, 460), (435, 400), (498, 372), (597, 334), (709, 297), (833, 260), (970, 224), (1084, 197), (1219, 170), (1401, 144), (1530, 120), (1530, 0), (100, 0)])),
    k=2.3222, at=(250, 0), glow=0, rim=0, hem=3)
SWEPT = [Layers(f"swept_{k}.jpg", v, dict(hair=[(0, 190), (1254, 190), (1254, 1130), (0, 1130)]), slack=2, patch=[([(0, 950), (1254, 950), (1254, 1134), (0, 1134)], (0, -190))]) for k, v in (("l", LEFT), ("r", RIGHT), ("b", BACK))]      # 贴着头皮的底层

# ---- 一绺一绺的 ---------------------------------------------------------------------------------------
# 立绘里几绺的中线和半宽（同一张放大 1.8 倍的图）：盖在右边脸颊上的四绺
STRANDS = dict(
    cheek_a=([(424, 540), (428, 760), (452, 930), (502, 1080), (578, 1200), (697, 1287)], (30, 38, 38, 33, 21, 2)),
    cheek_b=([(374, 600), (386, 850), (420, 1010), (482, 1150), (572, 1270), (707, 1337)], (30, 37, 38, 34, 22, 2)),
    cheek_c=([(338, 660), (358, 950), (398, 1110), (460, 1250), (536, 1340), (622, 1380)], (28, 35, 35, 31, 19, 2)),
    cheek_d=([(298, 720), (318, 1000), (353, 1160), (406, 1300), (462, 1374), (527, 1410)], (28, 32, 31, 26, 16, 2)))


def path(name, n=60):
    """这一绺在立绘里的中线（像素）和半宽（厘米）。"""
    q, w = STRANDS[name]
    q = np.array(_p(q), float)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]) / np.linalg.norm(np.diff(q, axis=0), axis=1).sum()
    t = np.linspace(0, 1, n)
    return PchipInterpolator(s, q)(t), PchipInterpolator(s, np.array(w) / 1.8)(t) / LOCKS.k / PORTRAIT.s


def strip(name, h=420, w=72):
    """这一绺顺着中线拉直了的画：横着从左边到右边，竖着从根到梢。两边补一道暗边；落在头两侧和后面，受光比脸颊上少，提亮一成多。"""
    C, half = path(name, h)
    N = unit(gaussian_filter(np.gradient(C, axis=0), (6, 0))) @ [[0, -1], [1, 0]]
    x = np.linspace(-1, 1, w)
    q = C[:, None] + N[:, None] * (x[None] * .9 * np.maximum(half, .10)[:, None] * LOCKS.k * PORTRAIT.s)[..., None]
    img = LOCKS.take(q.reshape(-1, 2), LOCKS.masks(("l3", "l2", "r1", "r2", "c", "top"), 1)[1]).reshape(h, w, 3)      # 几个梢子之间的底色已经用旁边的头发补上
    grey = img @ PJ.LUM
    return np.concatenate([np.clip(grey[..., None] + (img - grey[..., None]) * .9, 0, 1) * 1.14 * (1 - .6 * smooth((np.abs(x) - .78) / .2))[None, :, None], np.ones((h, w, 1))], -1).astype(np.float32)
