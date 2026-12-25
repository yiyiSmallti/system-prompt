"""女主角，潜空间战斗装：黑色长风衣（高立领、荧光绿滚边、墨绿里子），灰马甲、白衬衫、黑领带，百褶裙、大腿环、过膝袜、系带长靴。
头发、脸、皮肤和校服那一身是同一套：头发收进高领里；觉醒以后灰眼睛变成青绿色，发夹跟着滚边一起发亮。"""
from dataclasses import replace

import battle_player as BP
import battle_player_coat as COAT
import battle_player_inner as INNER
import closet
import cut_player_female as CUT
import stage
import who_player_female as WHO
from person import Look

HAIR = CUT.Style(clip="#2FEF9A", collar=True)
OUT = replace(COAT.FEMALE, cuff=(33.2, 41.3), vent_open=.9)                                              # 袖子到手腕，后开衩合上
COLLAR = ((0, 9.2, 137.3), (2.9, 8.3, 137.4), (4.9, 5.7, 137.5), (5.6, 3.0, 137.3), (5.9, .2, 136.6), (5.9, -2.8, 135.4), (5.5, -5.4, 133.9))      # 白领子小一号，领尖往两边撇
IN = replace(INNER.FEMALE, edge=COLLAR, vest="#3E3D43", vest_light="#58575F", vest_deep="#29282F")          # 马甲再暗一点


def make():
    kit = BP.wear("f", coat=OUT, inner=IN)
    kit["legs"] = dict(st=replace(kit["legs"]["st"], **WHO.SKIN))
    w = closet.outfit(**kit, cut_player_female=dict(st=HAIR), who_player_female=dict(st=WHO.AWAKE))
    return Look("player_female_battle", w.parts, w.mats, fingers=w.joints, style=WHO.FACE, shape=stage.WHO["player_female_battle"].shape, **BP.LOOK["f"])
