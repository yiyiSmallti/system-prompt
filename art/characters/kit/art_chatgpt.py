"""ChatGPT 的原画和每一片的切法。画都在 art/chatgpt/，1254 见方，纯绿底，哪张是什么看那里的 LAYERS.md。
bangs / sides            立绘头部拆出来的刘海、两边鬓发；鬓发靠脸那条边沿着画里的墨线切，墨线里面是刘海
head_l / head_r / head_b 头的侧面、背面，只取角、花、耳朵后面露出来的头发；swept_* 是补画的底层，只垫在画不到的地方（编发那一条抹掉）
long_l / long_r / long_b / long_in    从肩到裙摆的长发：两个侧面、背面、从正面看进去的里侧
low_in                   裙摆以下的发尾，只有正面一张，背面和两个侧面也用它
fore                     胸前那两绺
窗口都是从设定图上裁的，一个像素多少厘米是定的，不用再对。坐标是图片自己的像素。"""
import functools
import os

import numpy as np
from scipy.ndimage import distance_transform_edt, gaussian_filter, map_coordinates

import project as PJ
import trace as TR

HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "art", "chatgpt")
VIEW = TR.View(14.47, -9.22, -.80, -9.93, 572.09, 369.92)      # 立绘 chatgpt_neutral.png 的取景
K, AT = 1254 / 520, (290, 0)                                  # 立绘头部那块 520 见方，放大成 1254
INK, SOFT = (.42, .37, .62), (.52, .47, .72)                   # 自己剪出来的边补的墨线；脸旁边的淡一点，和画里的线一样重
LUM = np.array([.299, .587, .114], np.float32)


class Layer(PJ.Art):
    """pale：偏紫的画往白里提，1 是不动，只动亮的地方，线条留着；zs = ((高度, 分量), …)：只管一段高度，和上下那张画慢慢换过去；
    core 是背后正中 |x| < 12 那一片单用的 zs：裙摆以下的发尾那张画正中没有头发，正中那片一直用长发那张画到梢；
    inset 是外轮廓往里让多少个像素：贴头的那几张画不要带上粗轮廓线，转过去的地方才不会冒出黑斑。"""

    def __init__(self, name, view, bg, areas, pale=1.0, zs=None, core=None, inset=0, **k):
        super().__init__(f"{HERE}/{name}.jpg", view, areas=areas, **PJ.keyed(bg), **k)
        self.pale, self.zs, self.core, self.inset, self.kept = pale, zs, core, inset, {}

    @functools.cached_property
    def img(self):
        a = super().img
        if self.pale == 1:
            return a
        on = np.clip(self.fade(a), 0, 1)[..., None]
        k = self.pale + (1 - self.pale) * np.clip((.74 - gaussian_filter(a @ LUM, .6)) / .22, 0, 1)[..., None]
        return (a + (1 - (1 - a) * k - a) * on).astype(np.float32)

    @staticmethod
    def clean(a, near=None):
        """边上沾的绿底色去掉：白发紫影里绿都不会比红蓝的平均高。near 是紧挨着绿底的那一圈，那里照头发自己的颜色压：越深越偏紫。"""
        top = (a[..., 0] + a[..., 2]) / 2
        if near is not None:
            top = top - near * np.interp(a @ LUM, (.35, .6, .8, .9, .97), (.12, .13, .08, .045, .01))
        return np.stack([a[..., 0], np.minimum(a[..., 1], top), a[..., 2]], -1)

    @functools.lru_cache(None)
    def region(self, name):
        m = super().region(name)
        return distance_transform_edt(m) > self.inset if self.inset else m

    def cut(self, name, under=0, above=None, **k):
        """同一张画要剪好几次（一绺卷一次），剪过的留着。"""
        key = (name, under, *sorted(k.items())) if above is None else None
        if key is None or key not in self.kept:
            img, al, m = super().cut(name, under, above, **k)
            got = [self.clean(img, np.clip(1.6 - distance_transform_edt(al > .5) / 5, 0, 1)), al, m]
            if key is None:
                return got
            self.kept[key] = got
        return self.kept[key]

    def masks(self, names, trim):
        soft, img = super().masks(names, trim)
        return soft, self.clean(img)

    def look(self, P, N, names, trim=4):
        c, k, m = super().look(P, N, names, trim)
        w = np.interp(P[:, 2], *zip(*sorted(self.zs))) if self.zs else 1.0
        if self.core:
            t = np.clip((np.abs(P[:, 0]) - 11) / 4, 0, 1)
            w = w * t + np.interp(P[:, 2], *zip(*sorted(self.core))) * (1 - t)
        return c, k * w, m


class Cool(Layer):
    """旁边挨着皮肤的一绺：沾上的肉色按亮度换成头发自己的淡紫。只压红的话会剩一条灰绿。"""
    TONE = np.array([[.42, .39, .63], [.72, .66, .91], [.85, .81, .97], [.92, .89, .99], [.96, .95, 1.0], [1, 1, 1]])

    @staticmethod
    def clean(a, near=None):
        a = Layer.clean(a, near)
        light = Cool.TONE.mean(1)
        hair = np.stack([np.interp(a.mean(-1), light, Cool.TONE[:, c]) for c in range(3)], -1)
        return a + (hair - a) * np.clip((a[..., :1] - a[..., 2:3] + .035) / .04, 0, 1)


class Side(TR.Flat):
    """对着侧面的画，给 skin 用：各点的深浅是离正中多远，不是往前多少。"""

    def at(self, q, x):
        b = self.base(q)
        return b + self.f * (np.asarray(x, float) - b @ self.f)[:, None]


ALL = ((0, 0), (5000, 0), (5000, 5000), (0, 5000))
HALF = dict(r=((0, 0), (627, 0), (627, 5000), (0, 5000)), l=((627, 0), (5000, 0), (5000, 5000), (627, 5000)))      # r 是她右手边，在画面左边
AREAS_BANGS = {"bangs": ((567, 366), (520, 374), (482, 405), (446, 458), (414, 523), (394, 600), (385, 680), (386, 750), (396, 850), (402, 880), (560, 920), (720, 890), (842, 800), (846, 775), (842, 720), (828, 650), (797, 575), (757, 498), (707, 430), (652, 384), (606, 364))}
AREAS_SIDES = {      # 靠脸那条边沿着墨线走，外缘不要散出去的细绺，下端收成两个尖
    "side_r": ((567, 300), (567, 381), (512, 379), (491, 407), (454, 435), (437, 463), (424, 491), (412, 519), (402, 547), (393, 575), (387, 603), (383, 631), (380, 659), (379, 687), (379, 715), (382, 743), (385, 771), (389, 799), (396, 826), (406, 850),
               (445, 885), (560, 940), (700, 1000), (700, 1090), (560, 1132), (522, 1146), (512, 1180), (500, 1215), (486, 1252), (466, 1215), (450, 1180), (447, 1205), (440, 1238), (420, 1205), (396, 1165), (372, 1125),
               (345, 1080), (325, 1045), (300, 1035), (280, 1010), (262, 960), (250, 900), (248, 850), (250, 790), (256, 740), (258, 690), (262, 640), (266, 610), (200, 500), (0, 500), (0, 300)),
    "side_l": ((567, 300), (567, 381), (602, 375), (664, 403), (699, 431), (728, 459), (751, 487), (770, 515), (789, 543), (803, 571), (815, 599), (824, 627), (831, 655), (836, 680), (840, 702), (844, 735), (846, 760),
               (846, 802), (760, 850), (690, 900), (640, 1000), (640, 1110), (812, 1100), (836, 1098), (842, 1140), (850, 1185), (862, 1225), (874, 1252), (886, 1210), (892, 1175), (898, 1208), (908, 1240), (916, 1200), (920, 1160),
               (928, 1130), (948, 1092), (964, 1050), (974, 1000), (978, 950), (976, 905), (970, 860), (964, 800), (956, 745), (948, 700), (938, 662), (944, 640), (1000, 560), (1254, 400), (1254, 300)),
}
AREAS_FRONT = {      # 角和鬓发之间露出来的头顶；呆毛那一条、头顶和角的粗轮廓线不要
    "top_l": ((600, 290), (660, 288), (750, 306), (820, 341), (862, 386), (854, 412), (820, 389), (757, 347), (700, 315), (640, 299), (600, 304)),
    "top_r": ((532, 296), (504, 302), (448, 333), (400, 380), (372, 418), (378, 426), (432, 355), (470, 333), (508, 321), (532, 320)),
}
AREAS_HEAD_L = {"hair": ((770, 330), (772, 420), (765, 500), (770, 600), (772, 690), (835, 722), (835, 760), (745, 822), (692, 865), (692, 1060), (720, 1100), (730, 1135), (1254, 1135), (1254, 330))}
AREAS_HEAD_R = {"hair": ((0, 330), (490, 330), (500, 400), (505, 470), (540, 545), (600, 605), (640, 650), (560, 722), (436, 722), (436, 762), (520, 806), (568, 850), (568, 1050), (545, 1100), (520, 1135), (0, 1135))}
AREAS_HEAD_B = {"hair": ((600, 318), (520, 338), (455, 378), (400, 424), (372, 520), (370, 720), (312, 748), (312, 1050), (200, 1062), (60, 1190), (1200, 1190), (1062, 1060), (985, 900), (966, 860), (966, 760), (948, 640), (922, 560), (878, 480), (850, 424), (800, 378), (735, 338), (655, 318))}
BRAID_L, BRAID_R = ((380, 540), (480, 575), (640, 636), (760, 676), (900, 706), (915, 800), (840, 785), (700, 758), (560, 722), (440, 672), (380, 625)), ((874, 540), (774, 575), (614, 636), (494, 676), (354, 706), (339, 800), (414, 785), (554, 758), (694, 722), (814, 672), (874, 625))

# 鬓发侧着看的那一段：前沿压在鬓发外缘上，后沿是画里耳根前面那条线，下端收成尖
AREAS_LOCK_L = {"lock": ((536, 640), (545, 690), (578, 704), (588, 750), (592, 796), (593, 867), (592, 931), (587, 989), (574, 1053), (556, 1117), (538, 1153), (517, 1189), (490, 1246), (482, 1200), (470, 1180), (446, 1250), (440, 1196), (428, 1178), (410, 1240),
                         (414, 1180), (432, 1120), (456, 1056), (478, 990), (500, 920), (514, 864), (526, 800), (532, 735))}
AREAS_LOCK_R = {"lock": ((700, 560), (690, 631), (683, 703), (677, 774), (673, 846), (672, 903), (674, 960), (677, 1017), (686, 1060), (704, 1103), (726, 1153), (754, 1203), (778, 1248), (784, 1204), (796, 1182), (814, 1250), (822, 1196), (832, 1180), (848, 1240),
                         (842, 1180), (824, 1120), (800, 1056), (778, 990), (757, 920), (743, 864), (731, 800), (723, 735), (720, 660), (712, 560))}
# 胸前那两绺的侧面：mid_l 上从领子搭到肩头前面的几缕，她右边镜过去用
AREAS_HANG = {"hang": ((484, 70), (506, 98), (497, 133), (480, 164), (461, 195), (452, 212), (448, 222), (442, 246), (434, 222), (429, 205), (425, 180), (426, 150), (430, 120), (446, 90))}      # 只取到肩头上面，再往下画里压着皮肤和袖窿的线

AREAS_FORE = {n: tuple((627 + k * x, y) for x, y in ((122, 46), (111, 72), (97, 98), (63, 118), (13, 126), (13, 1254), (627, 1254), (627, 126), (149, 118), (141, 90), (131, 68))) for n, k in (("l", 1), ("r", -1))}      # 上头收成尖，藏在鬓发底下

HEAD = lambda f, r, c, kind=TR.Flat: kind(f, r, ((-20, c - 20 * 32.146), (20, c + 20 * 32.146)), ((-5, 1217.3), (20, 413.7)))
MID = lambda f, r, c, kind=TR.Flat: kind(f, r, ((-40, c - 40 * 16.532), (40, c + 40 * 16.532)), ((-60, 1093.4), (0, 101.5)))
LOW = lambda f, r, c: TR.Flat(f, r, ((-40, c - 40 * 16.532), (40, c + 40 * 16.532)), ((-120, 980.6), (-60, -11.3)))
FACE, BACK, LEFT, RIGHT = (0, 1, 0), (0, -1, 0), (1, 0, 0), (-1, 0, 0)

BANGS = Layer("bangs", VIEW, "#76BD80", AREAS_BANGS, pale=.82, k=K, at=AT)
SIDES = Layer("sides", VIEW, "#76BC7D", AREAS_SIDES, pale=.86, k=K, at=AT)
FRONT = Layer("front", VIEW, "#78BC7B", AREAS_FRONT, pale=.40, k=K, at=AT, inset=5)
UP, NECK, HEM = ((3, 1), (-1.5, 0)), ((3, 0), (-1.5, 1), (-61.5, 1), (-67, 0)), ((-61.5, 0), (-67, 1))      # 头、长发、发尾三张画各管哪一段高度
HEAD_L = Layer("head_l", HEAD(LEFT, BACK, 502.2), "#7BBF83", AREAS_HEAD_L, pale=.70, zs=UP, inset=9)
HEAD_R = Layer("head_r", HEAD(RIGHT, FACE, 754.7), "#78BF7F", AREAS_HEAD_R, pale=.70, zs=UP, inset=9)
HEAD_B = Layer("head_b", HEAD(BACK, RIGHT, 627), "#7CBE81", AREAS_HEAD_B, pale=.70, zs=UP, inset=9)
SWEPT_L = Layer("swept_l", HEAD(LEFT, BACK, 502.2), "#75BA7F", dict(hair=ALL), pale=.70, zs=UP, inset=9, patch=(BRAID_L,))
SWEPT_R = Layer("swept_r", HEAD(RIGHT, FACE, 754.7), "#76BC7D", dict(hair=ALL), pale=.70, zs=UP, inset=9, patch=(BRAID_R,))
SWEPT_B = Layer("swept_b", HEAD(BACK, RIGHT, 627), "#7BBF84", dict(hair=((0, 400), (5000, 400), (5000, 5000), (0, 5000))), pale=.70, zs=UP, inset=9)
LONG_L = Layer("long_l", MID(LEFT, BACK, 479.2), "#78BF7D", dict(hair=ALL), pale=.46, zs=NECK)
LONG_R = Layer("long_r", MID(RIGHT, FACE, 776.3), "#74BB80", dict(hair=ALL), pale=.46, zs=NECK)
LONG_B = Layer("long_b", MID(BACK, RIGHT, 627), "#7DBD81", dict(hair=ALL), pale=.74, zs=NECK, core=NECK[:2])
LONG_IN = Layer("long_in", MID(FACE, LEFT, 627), "#7ABC82", HALF, pale=.80, zs=NECK[1:])
LOCK_L = Cool("head_l", HEAD(LEFT, BACK, 502.2, Side), "#7BBF83", AREAS_LOCK_L)
LOCK_R = Cool("head_r", HEAD(RIGHT, FACE, 754.7, Side), "#78BF7F", AREAS_LOCK_R)
HANG_L, HANG_R = (Cool("mid_l", MID(f, r, 479.2, Side), "#79BD7E", AREAS_HANG, pale=.65) for f, r in ((LEFT, BACK), (RIGHT, BACK)))
FORE = Layer("fore", MID(FACE, LEFT, 627), "#77BF80", AREAS_FORE, pale=.65)
LOW_F, LOW_B, LOW_L, LOW_R = (Layer("low_in", LOW(f, r, 627), "#75BF82", HALF, pale=1.0, zs=HEM, core=c) for f, r, c in ((FACE, LEFT, None), (BACK, LEFT, ((0, 0),)), (LEFT, BACK, None), (RIGHT, FACE, None)))
AHOGE = np.array(((565, 314, 2.7), (578, 293, 6.0), (596, 263, 12.7), (609, 232, 20.7), (616, 199, 28.5), (608, 168, 30.0), (583, 146, 22.6), (549, 138, 18.8), (515, 143, 15.9), (484, 160, 12.0), (460, 186, 7.7), (448, 219, 4.2), (449, 245, 1.8)))      # 呆毛：正中的像素，那里半宽多少像素

FALL = np.array(((726, 640, 44), (726, 840, 44), (726, 1040, 44)), float)      # 后脑右边一段垂直的长发，发丝最顺：耳朵上下几股用它
FLICK = np.array(((270, 625, 3), (266, 650, 6), (258, 700, 11), (249, 735, 12), (234, 772, 12), (208, 810, 11), (187, 833, 8.5), (163, 851, 7), (139, 861, 5), (106, 856, 1)))      # 鬓发外侧往外翘的一绺，sides.jpg 的像素


def strip(name, line, w=96, h=640, inner=.94):
    """一条弯着的束沿中线拉直成长方形的图，line 每行是（中线像素 x, y, 半宽）：往上走的线第一列是画面右手那条边，往下走的是左手那条。只取半宽的 inner 以内，不带描边。"""
    import mesh
    from PIL import Image
    a = np.asarray(Image.open(f"{HERE}/{name}.jpg").convert("RGB"), np.float32) / 255
    P = mesh.catmull(np.asarray(line, float), h)
    T = np.gradient(P[:, :2], axis=0)
    N = np.stack([-T[:, 1], T[:, 0]], -1) / np.linalg.norm(T, axis=1)[:, None]
    q = P[:, None, :2] + N[:, None] * (np.linspace(inner, -inner, w)[None, :, None] * P[:, None, 2:])
    return Layer.clean(np.stack([map_coordinates(a[..., c], [q[..., 1], q[..., 0]], order=1, mode="nearest") for c in range(3)], -1))
