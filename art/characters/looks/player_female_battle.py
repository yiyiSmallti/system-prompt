"""女主角，潜空间战斗装：黑色长风衣（高立领、荧光绿滚边、墨绿里子），灰马甲、白衬衫、黑领带，百褶裙、大腿环、过膝袜、系带长靴。
觉醒以后灰眼睛变成青绿色。"""
import battle_player as BP
import closet
import face
import hair
import stage
from person import Look


# 觉醒后的眼睛：上缘墨绿，往下亮成薄荷色；发夹跟着滚边一起发亮
FACE = face.Style(iris=((.95, "#123130"), (.42, "#1C5A58"), (.05, "#2C968E"), (-.38, "#5DD2C2"), (-.80, "#AEF3E3")), iris_arc="#DFFFF5", iris_rim="#17302F", pupil="#0E2425")
HAIR = hair.Style(clip="#2FEF9A")


def make():
    w = closet.outfit(**BP.wear("f"), hair=dict(st=HAIR), ear={})
    return Look("player_female_battle", w.parts, w.mats, fingers=w.joints, style=FACE, shape=stage.WHO["player_female_battle"].shape, **BP.LOOK["f"])
