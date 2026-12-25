"""男主角的脸、手、脖子。和女主角是同一个人的另一个性别：肤色、发色、灰眼睛一样，五官换成男生的比例。

    Look("player_male", w.parts, w.mats, style=who_player_male.FACE, ...)
    closet.outfit(hands=HANDS, hair=dict(st=cut_boy.STYLE), ...)

布线、表情沿用 head.py、face.py 的，只动参数。耳朵的位置和鼻子的高度在公共模块里是定死的，
所以“脸长一点”是把眼睛、眉毛、嘴往上挪，下巴这一段就长了。脖子由 shape.py 加粗，这里不再放大。
"""
import face
import hands
import head as H


def _rings():
    """下颌线那几圈：两腮宽一点，到下巴走直线收成 V 字，到颧骨以上回到原样（头发按上面几圈找头皮，不能动）。"""
    r = H.RINGS.copy()
    for i, (dw, n) in {2: (.10, 1.0), 3: (.24, .97), 4: (.26, .97), 5: (.22, .98), 6: (.15, .99), 7: (.08, 1.0), 8: (.04, 1.0)}.items():
        r[i, 3] += dw
        r[i, 7] *= n
    return r


EYE = H.Eye(inner=(1.94, 7.92), outer=(5.62, 8.26),
            upper=((.06, 8.24), (.17, 8.46), (.34, 8.58), (.56, 8.62), (.77, 8.58), (.91, 8.46)),
            lower=((.10, 7.64), (.30, 7.40), (.55, 7.32), (.78, 7.46), (.92, 7.82)),
            closed=((0, 7.90), (.22, 7.66), (.52, 7.55), (.80, 7.66), (1.0, 7.92)))

FACE = face.Style(
    face=H.Face(rings=_rings(), eye=EYE, mouth=H.Mouth(half=.92, z=3.20, curve=-.09), nose=1.0, cheek=.35),
    iris=((.95, "#1C1B22"), (.45, "#2B2932"), (.08, "#4C4953"), (-.38, "#85818C"), (-.80, "#C0BCC6")), iris_arc="#E2DFE8", pupil="#17161E",
    iris_at=(3.68, 8.16), iris_r=(1.12, 1.22),
    lash_w=(.08, .15, .23, .28, .27, .20), wing=(.50, .02), wing_shut=(.42, .00),
    spikes=((.76, 1.00, (.36, .05), (.28, .03)), (1.00, 1.35, (.06, -.16), (.05, -.22))),
    lower=.040, crease=.19,
    brow=((1.46, 9.98), (2.40, 10.22), (3.50, 10.38), (4.70, 10.40), (5.92, 10.22)), brow_w=(.06, .31, .29, .19, .01),
    blush=.06, lid=.24)

TONE = hands.Tone(skin=FACE.skin, shade=FACE.skin_shade, rosy=.85)
HAND = hands.Hand(thick=1.05, wide=1.04, nail=.85)              # 整只手的大小由 shape.py 放大，这里只加一点指节和掌宽
NECK = hands.Neck(relief=1.25)
HANDS = dict(build=dict(hand=HAND, neck=NECK), mats=dict(tone=TONE), joints=dict(hand=HAND))
