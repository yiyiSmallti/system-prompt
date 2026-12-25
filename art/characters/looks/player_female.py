"""女主角，春秋校服：白衬衫、水蓝领结、灰开衫、藏青百褶裙、过膝袜、乐福鞋。所有人物的画风以这一身为准。"""
import closet
import legs
import stage
import who_player_female as WHO
from person import Look

SOCKS = legs.Style(**WHO.SKIN)


def make():
    w = closet.outfit(hair={}, who_player_female=dict(st=WHO.IRIS), hands=WHO.HANDS, shirt={}, cardigan={}, skirt={}, legs=dict(st=SOCKS), shoes={})
    return Look("player_female", w.parts, w.mats, fingers=w.joints, style=WHO.FACE, shape=stage.WHO["player_female"].shape, arms=19,
                ride=(("cardigan", "skirt", 1.03, .93),), tuck=(("shirt", "cardigan", 1.05),))
