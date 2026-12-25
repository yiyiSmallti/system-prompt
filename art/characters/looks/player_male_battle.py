"""男主角，潜空间战斗装：黑色长风衣（高立领、荧光绿滚边、墨绿里子），灰马甲、白衬衫、黑领带，束脚长裤配腿包，系带短靴。
觉醒以后灰眼睛变成青绿色。"""
from dataclasses import replace

import battle_player as BP
import closet
import cut_boy
import stage
import who_player_male as WHO
from person import Look


# 觉醒后的眼睛：上缘墨绿，往下亮成薄荷色
FACE = replace(WHO.FACE, iris=((.95, "#14302F"), (.45, "#1F5F5C"), (.08, "#2F9C93"), (-.38, "#62D6C6"), (-.80, "#B4F5E6")), iris_arc="#E2FFF6", iris_rim="#17302F",
               pupil="#0F2526")


def make():
    w = closet.outfit(**{**BP.wear("m"), "hands": WHO.HANDS}, hair=dict(st=cut_boy.STYLE), ear={})
    return Look("player_male_battle", w.parts, w.mats, fingers=w.joints, style=FACE, shape=stage.WHO["player_male_battle"].shape, **BP.LOOK["m"])
