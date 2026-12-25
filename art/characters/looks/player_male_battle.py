"""男主角，潜空间战斗装：黑色长风衣（高立领、荧光绿滚边、墨绿里子），灰马甲、白衬衫、黑领带，束脚长裤配腿包，系带短靴。
头发和脸同校服那一身，觉醒以后灰眼睛变成青绿色。"""
from dataclasses import replace

import numpy as np

import battle_player as BP
import closet
import stage
import wear_player_male as WEAR
import who_player_male as WHO
from person import Look

# 觉醒后的眼睛：上缘墨绿，往下亮成薄荷色，战斗装设定图上取的
AWAKE = WHO.Eyes(tones=((-1, "#74CFC4"), (-.86, "#C6FAF0"), (-.70, "#BDF6EC"), (-.55, "#8AE6DA"), (-.40, "#5ACBBF"), (-.25, "#3AA69E"), (-.08, "#2A7C78"), (.10, "#1F5D5B"), (.30, "#1B4C4C"),
                        (.52, "#183E40"), (.76, "#142F31"), (1, "#101D20")), rim="#12262A", low="#2C6E68", pupil="#0B1A1C", halo="#5FA9B0", side="#1C5557", gleam="#D8FFF7")
FACE = replace(WHO.FACE, iris_arc="#E2FFF6", iris_rim="#17302F", pupil="#0F2526")


def tuck(p):
    """衬衫领口后面那截脖子往里收八毫米：原来只隔三毫米，一走一跑就从领口里戳出一道锯齿。"""
    v = np.array(p.v, float)
    v[:, 1] += .008 * WEAR.ramp(v[:, 2], 1.368, 1.354) * WEAR.ramp(v[:, 1], .035, .005)
    return replace(p, v=v)


def make():
    w = closet.outfit(**{**BP.wear("m"), "hands": WHO.HANDS}, cut_boy={}, who_player_male=dict(mats=dict(st=AWAKE)))
    parts = [tuck(p) if p.name == "neck" else p for p in WEAR.neck(w.parts)]
    return Look("player_male_battle", parts, w.mats, fingers=w.joints, style=FACE, shape=stage.WHO["player_male_battle"].shape, **BP.LOOK["m"])
