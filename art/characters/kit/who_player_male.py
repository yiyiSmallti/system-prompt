"""男主角的脸、手、脖子。和女主角是同一个人的另一个性别：肤色、发色一样，五官换成男生的比例。

    Look("player_male", w.parts, w.mats, style=who_player_male.FACE, ...)
    closet.outfit(hands=HANDS, who_player_male={}, ...)      # 后一项是照立绘画的虹膜和高光，盖过 eyes.py 的；换眼睛颜色给 dict(mats=dict(st=Eyes(tones=…)))

眼睑、睫毛、眉、嘴的位置都是把立绘那张脸按反推的朝向摊平以后量的，两只眼取平均：又窄又平，眼皮压到虹膜中间，
睫毛是一条横着的粗黑线，眼尾平平地拖出去；虹膜上半烟紫、下半浅金；眉毛细、低，隔着刘海透出来；嘴一条平线。
布线、表情沿用 head.py、face.py 的，只动参数。脖子由 shape.py 加粗，这里不再放大。
"""
from dataclasses import dataclass

import numpy as np

import eyes as EY
import face
import hands
import head as H


def _rings():
    """下颌线那几圈：两腮到下巴走直线收成 V 字，到颧骨以上回到原样（头发按上面几圈找头皮，不能动）。"""
    r = H.RINGS.copy()
    for i, (dw, n) in {2: (-.06, 1.0), 3: (-.06, .97), 4: (.02, .96), 5: (.10, .97), 6: (.11, .99), 7: (.07, 1.0), 8: (.03, 1.0)}.items():
        r[i, 3] += dw
        r[i, 7] *= n
    return r


EYE = H.Eye(inner=(1.84, 8.00), outer=(5.62, 8.22),
            upper=((.043, 8.18), (.176, 8.44), (.31, 8.60), (.44, 8.67), (.60, 8.67), (.81, 8.57), (.92, 8.42)),
            lower=((.056, 7.84), (.23, 7.63), (.47, 7.51), (.71, 7.53), (.88, 7.74), (.96, 7.98)),
            closed=((0, 7.93), (.22, 7.72), (.52, 7.62), (.80, 7.72), (1, 7.95)))

FACE = face.Style(
    face=H.Face(rings=_rings(), eye=EYE, mouth=H.Mouth(half=.94, z=3.20, curve=-.10), nose=1.0, cheek=.35),
    paint=EY.Paint(lash=((0, "#8A4A42"), (.08, "#4A2627"), (.18, "#1C1116"), (.60, "#120C11"), (.74, "#1A0F13"), (.86, "#301B1C"), (.94, "#4A2B2A"), (1, "#6E4742")),
                   glint="#5A505C", lash_grow=1.40, spike=.30, tail=(-.14, -.08), shut_grow=1.30,
                   brow=("#1D171D", "#2B232B", "#40353F", "#675761"), brow_grow=1.30,
                   lower=("#7A3834", "#95504A", "#B06E66", "#CF9C92"), lower_grow=1.50, lower_at=(.30, .12), lip=("#561A1D", "#7C3837")),
    iris_at=(3.68, 8.37), iris_r=(1.14, .96), sclera="#FBF6F6", sclera_shade="#BCADC6",
    wing=(.74, .06), wing_shut=(.70, .06), spikes=(), crease=.36, crease_color="#8E4C46",
    brow=((1.62, 10.22), (2.30, 10.38), (3.10, 10.46), (4.00, 10.44), (4.95, 10.28), (6.10, 9.98)), brow_w=(.06, .31, .29, .19, .01), brow_color="#2B232B",
    skin="#FDEDE4", skin_shade="#ECC0B9", ink="#6A3230", line="#7A302E", blush=.17, blush_at=(3.95, 6.55, 1.55, .80), lid=.26, lip="#E3A59C", edge=.42,
    ear=dict(at=(6.92, -2.6, 7.60), wide=1.12, flare=39, size=1.02))

# 下巴的影子：正中在下巴底下一厘米，往他右手边斜下去（量自设定图正面）
TONE = hands.Tone(skin=FACE.skin, shade=FACE.skin_shade, rosy=.85, cast=1.0, edge=(5.7, .46, .50, .5), cords=.05)
HAND = hands.Hand(thick=1.05, wide=1.04, nail=.85)              # 整只手的大小由 shape.py 放大，这里只加一点指节和掌宽
NECK = hands.Neck(relief=1.25, drawn=True)
HANDS = dict(build=dict(hand=HAND, neck=NECK), mats=dict(tone=TONE), joints=dict(hand=HAND))


# ---- 虹膜 ---------------------------------------------------------------------------------------------
@dataclass(frozen=True)
class Eyes:
    """虹膜照立绘画：tones 从下（-1）到上（1）的颜色，都是立绘上取的平均；halo、gleam 是两侧的冷色反光。"""
    tones: tuple = ((-1, "#CDA091"), (-.86, "#EFD2BE"), (-.70, "#F3D6BF"), (-.55, "#DDB5A2"), (-.40, "#B58D86"), (-.25, "#7F636E"), (-.08, "#554152"), (.10, "#42374F"), (.28, "#3D334B"), (.45, "#30273A"), (1, "#1E1724"))
    rim: str = "#1F1827"
    low: str = "#7C5452"                           # 下缘那段边
    pupil: str = "#150F19"
    halo: str = "#5D6096"
    side: str = "#36305A"                          # 虹膜两侧压下去的深色
    gleam: str = "#C8BBDC"
    hole: tuple = (.17, .43, .00)                    # 瞳孔半宽、半高、比虹膜中心高多少：竖的，下半截露在两点高光中间


def _iris(path, st, n=1024):
    y, x = np.mgrid[0:n, 0:n]
    x, y = (x + .5) / n * 2 - 1, 1 - (y + .5) / n * 2
    r, a = np.hypot(x, y), np.arctan2(y, x)
    s = H._step
    lay = lambda c, k, w: c + (EY.rgb(k) - c) * np.clip(w, 0, 1)[..., None]
    rng = np.random.default_rng(3)
    w = sum(np.sin(a * k + rng.uniform(0, 6.3)) * q for k, q in ((23, .5), (41, .4), (67, .35), (97, .25)))      # 顺着半径的细丝
    t = y + .22 * x * x + .045 * w * s(.95, .45, r)
    c = np.stack([np.interp(t, [q for q, _ in st.tones], v) for v in np.array([EY.rgb(q) for _, q in st.tones]).T], -1)
    c = np.clip(c * (1 + .055 * w * s(.15, .5, r) * s(.0, -.35, y))[..., None], 0, 1)
    c = lay(c, st.halo, .55 * np.exp(-((x - .60) / .20) ** 2 - ((y - .34) / .30) ** 2))
    side = s(.30, .84, np.abs(x - .02)) * s(-.86, -.30, y)                          # 两侧和上缘深，亮的只剩瞳孔底下那一团
    c = lay(c, st.side, .62 * side)
    c = lay(c, st.gleam, .60 * s(1.15, .75, np.hypot((x + .52 + .5 * (y + .30)) / .10, (y + .30) / .26)))
    hw, hh, up = st.hole
    q = np.hypot(x / hw, (y - up) / hh)
    c = lay(c, st.tones[-3][1], .70 * s(1.75, 1.0, q))
    c = lay(c, st.pupil, s(1.14, .84, q))
    c = lay(c, st.low, .75 * s(.86, .97, r) * s(-.10, -.55, y))
    c = lay(c, st.rim, .96 * s(.84, .94, r) * s(-.62, -.10, y))
    c = lay(c, st.rim, .40 * s(.55, .92, r) * s(-.1, .4, y))
    EY.Image.fromarray((np.clip(np.dstack([c, s(1.0, .985, r)]), 0, 1) * 255 + .5).astype("uint8"), "RGBA").save(path)
    return path


def _shine(path, n=512):
    """高光两点：瞳孔上头一点大的，瞳孔右下一点小的。"""
    y, x = np.mgrid[0:n, 0:n]
    x, y = (x + .5) / n * 2 - 1, 1 - (y + .5) / n * 2
    dot = lambda cx, cy, rx, ry: H._step(1.10, .90, np.hypot((x - cx) / rx, (y - cy) / ry))
    a = np.maximum(dot(.0, .27, .105, .135), .95 * dot(.07, -.29, .070, .070))
    EY.Image.fromarray((np.dstack([np.ones((n, n, 3)), a]) * 255 + .5).astype("uint8"), "RGBA").save(path)
    return path


def _skin(path):
    """脸皮照公共的画，只把耳窝调淡：耳窝背光，暗面再一乘就成了一块橙色，画里只比脸深一点。深色的线留着。"""
    import ear
    k = face._layout(H.Surface(FACE.face.rings))[-1]
    a = np.asarray(EY.Image.open(face.paint_skin(FACE, path)).convert("RGB"), np.float32) / 255
    h, w = a.shape[:2]
    q = ear._place(k, False)(np.array(ear.BOX[:2]), np.array(ear.BOX[2:]))
    (x0, x1), (y0, y1) = sorted(int(v) for v in q[:, 0] * w), sorted(int(v) for v in (1 - q[:, 1]) * h)
    ys, xs = slice(max(y0, 0), min(y1, h)), slice(max(x0, 0), min(x1, w))
    deep = (1 - a[ys, xs]).max(-1, keepdims=True)
    a = a.copy()
    a[ys, xs] = 1 - (1 - a[ys, xs]) * (.60 + .40 * H._step(.42, .60, deep))
    return face._save(a, path)


def build():
    return []


def mats(texdir, st=None):
    import parts as PT
    return {"face_skin": PT.Mat(FACE.skin, FACE.skin_shade, _skin(texdir + "/face_skin.png"), kind="skin", edge=FACE.edge),
            "face_iris": PT.Mat("#FFFFFF", kind="flat", image=_iris(texdir + "/iris.png", st or Eyes()), alpha=True),
            "face_shine": PT.Mat("#FFFFFF", kind="flat", image=_shine(texdir + "/shine.png"), alpha=True)}
