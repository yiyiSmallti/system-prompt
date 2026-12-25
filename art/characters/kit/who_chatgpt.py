"""ChatGPT 的脸和肤色：蓝紫虹膜、平静端正，皮肤比女主角更白、更冷一点。尖耳朵在 dragon.py。

    Look("chatgpt", w.parts, w.mats, style=who_chatgpt.FACE, ...)
    closet.outfit(hands=dict(mats=dict(tone=who_chatgpt.TONE)), dragon={}, charms_chatgpt={}, ...)
"""
import ear
import face
import hands
import head as H


class Pointed(face.Style):
    """这张脸不带人耳：尖耳朵由 dragon.py 另做，部件名相同，留着人耳就有四只。"""


def _only_round(make):
    def build(b=None, st=None, ear=None):
        return [] if isinstance(st, Pointed) else make(b, st, ear)
    return build


# face.build 一律调用 ear.build，组装器没有关掉它的入口，只能在这里认脸：别人的脸照旧
ear.build = _only_round(ear.build)

# 眼睛比母版大一圈、离得开一点，两头的眼角都抬高，下眼睑圆：平视时黑白分明，不困也不凶
EYE = H.Eye(inner=(2.10, 7.42), outer=(5.88, 7.98),
            upper=((.06, 7.92), (.17, 8.28), (.34, 8.52), (.56, 8.58), (.77, 8.49), (.91, 8.26)),
            lower=((.10, 7.10), (.30, 6.81), (.55, 6.72), (.78, 6.92), (.92, 7.40)),
            closed=((0, 7.38), (.22, 7.08), (.52, 6.95), (.80, 7.08), (1.0, 7.44)))

FACE = Pointed(
    face=H.Face(eye=EYE, mouth=H.Mouth(half=.76, z=2.86, curve=-.02), brow_z=10.6),
    iris=((.95, "#46478C"), (.45, "#565AA8"), (.08, "#7B80CB"), (-.34, "#B3AEE8"), (-.74, "#E4D8FA")),
    iris_arc="#F6F0FF", iris_rim="#45427E", pupil="#413F80",
    iris_at=(3.88, 7.90), iris_r=(1.29, 1.48),
    sclera="#F8F6FB", sclera_shade="#BDB6DA",
    # 睫毛：中段是深紫褐，眼神才压得住一头白发；两头化成浅藕紫
    lash="#46304A", lash_tip="#97688A", lash_w=(.11, .21, .29, .35, .33, .21),
    wing=(.72, .20), wing_shut=(.56, .08),
    crease=.21, crease_color="#B98C9A",
    brow=((1.72, 10.52), (2.52, 10.74), (3.60, 10.84), (4.78, 10.74), (5.90, 10.40)), brow_w=(.02, .19, .17, .11, .008), brow_color="#A597C6",
    skin="#FFF5F1", skin_shade="#EFCFD0", ink="#8C5A66", line="#A25F62", blush=.13, lip="#EBA5A2", lid=.30)

TONE = hands.Tone(skin=FACE.skin, shade=FACE.skin_shade, flush="#FFBDB4", line="#C98583", nail="#FFDAE0", rosy=.9)
HANDS = dict(mats=dict(tone=TONE))
