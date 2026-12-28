"""男女主角在家穿的：深灰长袖棉 T，落肩、圆领、袖口收口；女款运动短裤（白滚边），男款束脚家居裤；都光脚。

    lounge_player.TOP["female"]、LEGS["female"]      # tops、trousers 的 Style
    lounge_player.barefoot(parts)                    # zori 的光脚踩到地面上，草履去掉，小腿和脚接上

设定图里女款的短裤只到大腿根，这里做长到膝盖上面。
"""
from dataclasses import replace

import numpy as np
from scipy.interpolate import PchipInterpolator

import dress
import parts as PT
import tops
import trousers
import zori

COTTON = replace(tops.TEE, sleeve="long", end=54.0, rib=True, slack=1.30, main="#4A4954", lift=0., fold=1.1)
TOP = dict(female=replace(COTTON, hem_z=80.0, loose=.9, boxy=1.0, drop=4.0, vee=132.2, tail=1.6),
           male=replace(COTTON, hem_z=86.0, loose=.7, boxy=1.0, drop=4.0, vee=132.6, tail=.6))
LEGS = dict(female=trousers.wear("#35343C", cut="shorts", press=0, hem=.575, tilt=.004, slack=.4, cloth="knit", band="elastic", pockets="side", stitch="#E9E8EE", sock=None),
            male=trousers.wear("#35343B", cut="jogger", press=0, cuff="rib", cloth="knit", band="elastic", pockets="side", hem=.100, tilt=.004, slack=.6, loose=1.08, sock=None))
SOLE = PchipInterpolator(zori.SECTION[:, 0], zori.SECTION[:, 4])             # 穿鞋时脚底离地多高，按前后
JOIN = 15.5                                                                  # 小腿和脚在哪接，厘米


def flat(p):
    """zori 的脚是照鞋里的高度做的，前掌、脚跟垫着鞋底；光脚时把脚底压到地面，到脚踝上面不动。"""
    v = np.asarray(p.v, float) * 100
    t = np.clip((14.5 - v[:, 2]) / 9.5, 0, 1)
    v[:, 2] -= (SOLE(np.clip(v[:, 1], *zori.SECTION[[0, -1], 0])) - .1) * t * t * (3 - 2 * t)
    v /= 100
    n = np.asarray(p.normals) + PT.normals(v, p.f) - PT.normals(p.v, p.f)
    return replace(p, v=v, normals=n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9))


def barefoot(parts):
    out = [flat(p) if p.name == "zori_foot" else p for p in parts if p.name not in ("zori", "player_badge")]
    return [dress.above(p, JOIN) if p.name == "trousers_leg" else p for p in out]


def bare(face):
    return replace(zori.WEAR["miko"], tabi=None, leg=0., skin=face.skin, skin_shade=face.skin_shade)
