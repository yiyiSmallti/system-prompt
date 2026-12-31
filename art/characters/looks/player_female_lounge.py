"""女主角在家：深灰长袖棉 T、运动短裤、光脚。头发在左耳后面低低扎一小束。"""
from dataclasses import replace

import closet
import cut_player_female as CUT
import lounge_player as LP
import stage
import who_player_female as WHO
from person import Look


def make():
    skin = dict(skin=WHO.FACE.skin, skin_shade=WHO.FACE.skin_shade)
    w = closet.outfit(cut_player_female=dict(st=CUT.Style(tied=True)), wear_player_female={}, who_player_female=dict(st=WHO.IRIS), hands=WHO.HANDS, tops=dict(st=LP.TOP["female"]), trousers=dict(st=replace(LP.LEGS["female"], **skin)), zori=dict(st=LP.bare(WHO.FACE)))
    return Look("player_female_lounge", WHO.mended(LP.barefoot(w.parts)), w.mats, fingers=w.joints, style=WHO.FACE, shape=stage.WHO["player_female"].shape, arms=17,
                tuck=(("trousers", "tops"),), ride=(("tops", "trousers", 1.0, .84),))
