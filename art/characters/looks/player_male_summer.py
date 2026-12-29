"""男主角，夏季校服：白短袖衬衫、水蓝领带、藏青西裤配深棕皮带、乐福鞋；别的照春秋那身。"""
from dataclasses import replace

import blouse
import closet
import stage
import tie
import trousers
import wear_player_male as WEAR
import who_player_male as WHO
from person import Look
from player_male import BROWN


SAME = {"blouse": "shirt", "blouse_collar": "collar", "blouse_badge": "badge", "shoe_loafer": "shoe_loafer", "trousers_sock": "trousers_sock"}


def fitted(p):
    """下摆接进皮带、领尖往中间收、徽章缩小、脚尖外撇，和春秋那身同一套改法（wear_player_male），只是部件名不一样。"""
    return replace(WEAR.one(replace(p, name=SAME[p.name])), name=p.name) if p.name in SAME else p


def make():
    w = closet.outfit(cut_boy={}, hands=WHO.HANDS, who_player_male={}, blouse=dict(st=blouse.WEAR["student_summer_m"]),
                      tie=dict(st=tie.WEAR["player_male"]), trousers=dict(st=trousers.WEAR["player_male"]), shoes=dict(mats=dict(colors=dict(loafer=BROWN))))
    return Look("player_male_summer", [fitted(p) for p in w.parts], w.mats, fingers=w.joints, sex="m", style=WHO.FACE, shape=stage.WHO["player_male"].shape, arms=20)
