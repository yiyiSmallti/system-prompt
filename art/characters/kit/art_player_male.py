"""男主角的头发用到的画：立绘拆出来的刘海，设定图四个方向放大重画的头。cut_boy 把它们贴到壳上。

头的坐标是厘米 (x 人物左侧, d 脸前, z 从下巴尖往上)。四张头像同一个比例：一厘米 34.96 个像素，下巴在第 997 行，
正面背面的中线在第 627 列，侧面 d = 0 在第 487 列（脸朝左）、第 767 列（脸朝右）。
"""
import os

import numpy as np
from scipy.ndimage import binary_erosion, gaussian_filter

import portraits as PO
import project as PJ
import trace as TR

HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "art/player_male/")
K = 34.96
VIEW = TR.View(*PO.ART["player_male"].view)
INK = (.055, .047, .075)


class Side(TR.Flat):
    """正侧、正背的画。at 的深度沿着镜头方向量（侧面就是离身体正中多远），这样侧面那几绺也能用 Art.skin 铺。"""

    def at(self, q, h):
        return self.base(q) + self.f * np.asarray(h, float)[:, None]


def _flat(f, r, mid):
    return Side(f, r, ((-10, mid - 10 * K), (10, mid + 10 * K)), ((0, 997), (25, 997 - 25 * K)))


L, R, B, F = _flat((1, 0, 0), (0, -1, 0), 487), _flat((-1, 0, 0), (0, 1, 0), 767), _flat((0, -1, 0), (-1, 0, 0), 627), _flat((0, 1, 0), (1, 0, 0), 627)


def dark(a):
    """白底重画里哪些是头发：深、不发红。脸和耳朵的线是棕红的，衬衫很亮。边上掺了白底的两圈像素不要。"""
    return binary_erosion((a[..., :3] @ np.array([.30, .59, .11], np.float32) < .66) & (a[..., 0] - a[..., 2] < .045), iterations=2)


def _head(name, view, low, face=()):
    areas = {"hair": [(0, 0), (1253, 0), (1253, low), (0, low)]}
    if face:
        areas["face"] = list(face)
    return PJ.Art(HERE + name + ".jpg", view, areas=areas, hair=dark, rest=("face",))


# face 圈的是从刘海缝里露出来的眉眼，颜色也深，不能当成头发
HEAD_L = _head("head_l", L, 962, [(246, 632), (268, 614), (300, 603), (357, 597), (371, 617), (399, 652), (408, 702), (376, 742), (295, 744), (257, 721)])
HEAD_R = _head("head_r", R, 962, [(1008, 632), (986, 614), (954, 603), (878, 595), (866, 617), (858, 652), (853, 702), (878, 742), (966, 744), (1002, 721)])
HEAD_B = _head("head_b", B, 976)
SWEPT_L = _head("swept_l", L, 930, [(150, 540), (400, 540), (400, 760), (150, 760)])
SWEPT_R = _head("swept_r", R, 930, [(1104, 540), (854, 540), (854, 760), (1104, 760)])
SWEPT_B = _head("swept_b", B, 960)


def bangs(line):
    """刘海那张分两截：line（头坐标里的一串点，从画面左下角绕过头顶到右下角）围住的是垂在额前的刘海，外面的贴在壳上。"""
    a = [tuple(p) for p in (VIEW.px(line) - [282, 0]) * 2.7261]
    art = PJ.Art(HERE + "bangs.jpg", VIEW, k=2.7261, at=(282, 0), areas={"top": [(0, 0), (1253, 0), (1253, 1253), (0, 1253)], "bangs": a}, **PJ.keyed("#E5EBF8"))
    from PIL import Image
    own, whole = art.img, np.asarray(Image.open(HERE + "front.jpg").convert("RGB"), np.float32) / 255
    on = (art.fade(own) > .95) & (whole @ np.array([.30, .59, .11], np.float32) < .55)
    mean = lambda q: gaussian_filter(q * on[..., None], (16, 16, 0))
    tone = np.clip(mean(whole) / np.maximum(mean(own), 1e-4), .85, 1.5)                 # 拆出来的刘海发尖偏蓝、偏暗，大面上的颜色照没拆的那张找回来
    seen = np.clip(gaussian_filter(on.astype(np.float32), 16) / .05, 0, 1)[..., None]
    art.__dict__["img"] = np.where(art.fade(own)[..., None] > .5, np.clip(own * (1 + (tone - 1) * seen), 0, 1), own).astype(np.float32)
    return art
