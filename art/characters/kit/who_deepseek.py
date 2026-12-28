"""DeepSeek 的脸和肤色：又圆又大的亮蓝眼睛，脸比母版短一点圆一点，眉毛平平地挑着，看着有点呆。还有校服里高腰的白衬衫和到膝盖下面的短袜。

    stage.show(..., who="deepseek", style=who_deepseek.FACE)      person.Look(..., style=who_deepseek.FACE)
    closet.outfit(hands=dict(mats=dict(tone=who_deepseek.TONE)), who_deepseek={})      # 后一个出衬衫、腿和袜子，代替 shirt、legs
"""
from dataclasses import replace

import numpy as np

import blouse
import face as FC
import hands as HD
import head as H
import legs
import shirt


def _rings():
    """脸颊往外鼓一点，下颌不削尖；下巴尖收短靠 Face.chin。r>=5 的圈号头发要用，只改粗细不挪位置。"""
    t = H.RINGS.copy()
    r = np.arange(len(t)) - 3
    low = np.clip((8 - r) / 5, 0, 1) * (r >= -1)
    t[:, 3] *= 1 + .035 * low                                      # 宽
    t[:, 7] += .16 * low                                           # 正面更方圆，下颌不削尖
    return t


FACE = FC.Style(
    face=H.Face(
        rings=_rings(),
        eye=H.Eye(inner=(1.90, 7.24), outer=(5.78, 7.60),
                  upper=((.06, 7.86), (.17, 8.36), (.34, 8.70), (.56, 8.78), (.77, 8.60), (.91, 8.16)),
                  lower=((.10, 6.84), (.30, 6.54), (.55, 6.46), (.78, 6.62), (.92, 7.02)),
                  closed=((0, 7.16), (.22, 6.86), (.52, 6.72), (.80, 6.84), (1, 7.16))),
        mouth=H.Mouth(half=.60, z=3.02, curve=-.03),
        nose=.86, cheek=1.35, chin=.35),
    iris=((.95, "#1B2C66"), (.45, "#2A57B4"), (.05, "#3A83E2"), (-.38, "#6DB9F6"), (-.80, "#B4E4FF")),
    iris_arc="#E2F6FF", iris_rim="#1D2A62", pupil="#13204F", iris_at=(3.74, 7.66), iris_r=(1.42, 1.60),
    sclera="#F7F8FD", sclera_shade="#AEB6DA",
    lash="#1C1E3C", lash_tip="#5C3B56", lash_w=(.10, .18, .26, .31, .28, .17), wing=(.56, .10), wing_shut=(.50, .04),
    lower=.044, crease=.20, crease_color="#B98A92",
    brow=((1.66, 10.92), (2.50, 11.14), (3.52, 11.20), (4.62, 11.02), (5.60, 10.62)), brow_w=(.02, .15, .15, .10, .008), brow_color="#3A4488",
    skin="#FEF0E9", skin_shade="#EFC9C6", ink="#8A5D66", line="#95525A", blush=.34, lip="#EE9F9C", lid=.30)

TONE = HD.Tone(skin=FACE.skin, shade=FACE.skin_shade)


LIFT = 6.0                            # 裙腰比母版高几厘米，衬衫的腰线和 looks 里的裙子都按它抬
SHIRT = blouse.Style(lift=LIFT, with_pocket=False, with_badge=False, bow="#7DB1F6", bow_deep="#5C8FE6", bow_shade="#9FB0EC", bow_ink="#2C4488")
SOCKS = legs.Style(top=.800, sock=.427, band=.017, hem_shadow=.728, skin=FACE.skin, skin_shade=FACE.skin_shade,
                   main="#55474F", dark="#40343F", deep="#30273A", sheer="#7A625F", glint="#8E7674")
FOLDS = tuple(replace(f, pts=tuple((x, float(blouse.raised(z, LIFT))) for x, z in f.pts)) if f.at in "fb" else f for f in shirt.FOLDS)


def _rows(st):
    """legs.py 的皮肤只为过膝袜分段，膝盖那里是一整截直筒；膝盖露出来就要照袜子的圈高补上，弯腿才圆。"""
    s = st.sock
    return [st.top, .776, .757, .741, .728] + [z for z in legs.ROWS if s + .03 < z < .72] + [s + .0215, s + .0145, s + .0085, s + .0035, s - .0035]


def _adapt():
    """这两样在公共模块里是写死的：露膝盖的皮肤分段；衬衫折痕的高度不跟腰线走，原样画会落到布外面。"""
    legs.skin_rows, shirt.FOLDS = _rows, FOLDS


def build(b=None):
    _adapt()
    return blouse.build(b, SHIRT) + legs.build(b, SOCKS)


def mats(texdir):
    _adapt()
    return {**blouse.mats(texdir, SHIRT), **legs.mats(texdir, SOCKS)}
