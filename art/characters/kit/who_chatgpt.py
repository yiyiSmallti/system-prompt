"""ChatGPT 的脸和肤色：蓝紫虹膜、平静端正，皮肤比女主角更白、更冷一点。尖耳朵在 dragon.py。

    Look("chatgpt", w.parts, w.mats, style=who_chatgpt.FACE, ...)
    closet.outfit(hands=dict(mats=dict(tone=who_chatgpt.TONE)), dragon={}, charms_chatgpt={}, ...)
"""
import numpy as np

import body as B
import ear
import eyes as EY
import face
import hands
import head as H
import legs


class Pointed(face.Style):
    """这张脸不带人耳：尖耳朵由 dragon.py 另做，部件名相同，留着人耳就有四只。"""


def _only_round(make):
    def build(b=None, st=None, ear=None):
        return [] if isinstance(st, Pointed) else make(b, st, ear)
    return build


# face.build 一律调用 ear.build，组装器没有关掉它的入口，只能在这里认脸：别人的脸照旧
ear.build = _only_round(ear.build)

# 眼睑、虹膜、嘴照立绘 chatgpt_neutral 上量的点摊平到脸上，两只眼取平均：上眼睑一道弯弯的拱，外眼角略高；虹膜正圆，上沿压在睫毛底下，下沿贴着下眼睑
EYE = H.Eye(inner=(2.13, 7.62), outer=(6.02, 7.90),
            upper=((.05, 8.02), (.11, 8.24), (.19, 8.42), (.30, 8.57), (.42, 8.65), (.55, 8.66), (.70, 8.57), (.84, 8.38), (.94, 8.15)),
            lower=((.06, 7.28), (.16, 7.07), (.30, 6.94), (.47, 6.85), (.63, 6.83), (.76, 6.95), (.87, 7.19), (.95, 7.52)),
            closed=((0, 7.52), (.22, 7.24), (.52, 7.10), (.80, 7.24), (1.0, 7.62)))
PAINT = EY.Paint(
    lash=((0, "#C98474"), (.09, "#96534A"), (.24, "#4E2C36"), (.50, "#38202E"), (.78, "#2C1826"), (.92, "#4E2A32"), (1, "#8E4C46")), glint="#8A748E", lash_grow=1.62, spike=.50,
    brow=("#8C7FB6", "#A398C8", "#B5ABD6", "#CFC7E8"), lower=("#B9766E", "#CB8C82", "#DBA498", "#ECC2B6"), lip=("#9A4A46", "#E29A92"),
    tones=((-1, "#FBF6FE"), (-.74, "#EEE5FD"), (-.50, "#D6C9F8"), (-.28, "#B7A7EB"), (-.08, "#8F7ED3"), (.10, "#6B59B4"), (.40, "#6553AF"), (1, "#54489E")),
    hole=(.15, .27, .02), iris_rim="#3A2E72", pupil="#56408A")



def _rings():
    """下颌比母版宽一点点，照立绘的脸边。"""
    R = H.RINGS.copy()
    R[:, 3] *= np.interp(R[:, 0], (0, .4, 1.5, 3.5, 6), (1, 1.03, 1.035, 1.025, 1))
    return R


FACE = Pointed(
    face=H.Face(rings=_rings(), eye=EYE, mouth=H.Mouth(half=1.15, z=2.86, curve=.23), brow_z=11.3), paint=PAINT,
    iris_at=(3.95, 7.82), iris_r=(1.19, 1.22), sclera="#FCFAFC", sclera_shade="#CDC3DC",
    lash_w=(.22, .38, .46, .48, .50, .54), wing=(.60, .30), wing_shut=(.56, .28), spikes=(),
    crease=.22, crease_color="#D9998E",
    brow=((1.70, 11.34), (2.50, 11.48), (3.45, 11.52), (4.50, 11.38), (5.50, 11.13), (6.55, 10.78)), brow_w=(.02, .19, .17, .11, .008), brow_color="#A597C6",
    skin="#FFF5F1", skin_shade="#F4CDCA", ink="#7A3B3C", line="#A8544E", blush=.24, blush_at=(4.3, 6.0, 1.6, .95), hatch=.12, lip="#EBA5A2", lid=.30, edge=.42,
    # 平时嘴角就带一点笑，笑起来要比平时再宽、再弯一截
    expr={"Smile": ({}, dict(curve=.40, half=1.34), (.06, .02, 0)), "BlinkSmile": (dict(close=1.0, smile=1.0), {}, (.10, .06, 0))})

# 脖子上只有下巴投下来的一块斜影，朝她左手边那一角是亮的（量自立绘）
TONE = hands.Tone(skin=FACE.skin, shade=FACE.skin_shade, flush="#FFBDB4", line="#C98583", nail="#FFDAE0", rosy=.9, cast=1.0, edge=(4.85, .34, .63, .6), cords=0)
HANDS = dict(build=dict(neck=hands.Neck(drawn=True)), mats=dict(tone=TONE))


def slim():
    """衬衫和裙子照着裁的素体：腰头那一截收细，胸口和胯照母版。体型表（stage.CHATGPT）再整个收一遍，但腰头跟骨盆走，单靠它收不动。"""
    b = B.Body()
    z = b.torso[:, 0]
    b.torso[:, 1] *= np.interp(z, (92, 97, 102, 106, 110, 115, 120, 124), (1, .93, .84, .80, .76, .82, .93, 1))
    b.torso[:, 2:4] *= np.interp(z, (92, 97, 102, 106, 110, 115, 120, 124), (1, .96, .90, .88, .86, .90, .97, 1))[:, None]
    b.__post_init__()
    return b


def leg_shape():
    """腿的曲面在 legs.SHAPE 上再改多少（照设定图正面、侧面的内外两条边量的）：膝盖往里并，大腿根和小腿肚横着宽一点，侧面从膝盖往下更薄、更靠后。"""
    S = legs.SHAPE.copy()
    z = S[:, 0]
    S[:, 1] += np.interp(z, (16, 33, 45, 51, 57, 63, 69, 76, 84), (0, 0, -.22, -.65, -1.15, -.9, -.6, -.3, 0))
    S[:, 2] += np.interp(z, (13, 16, 21, 33, 45, 51, 57, 63, 69), (0, .3, .5, .75, 1.0, 1.15, .7, .3, 0))
    S[:, 3] += np.interp(z, (16, 21, 27, 33, 39, 45, 51, 57, 63, 69, 76, 84), (-.1, -.1, -.08, .1, .28, .36, .02, .26, .42, .6, .4, 0))
    S[:, 4] += np.interp(z, (13, 16, 21, 27, 33, 39, 45, 51, 57, 63, 69), (0, -.22, -.35, -.4, -.3, -.2, .15, -.15, 0, -.2, 0))
    return S
