"""女主角周末：卡其工装夹克敞着，白色长 T 恤，黑色工装短裤配黑色连裤袜，脖子上挂白耳机。"""
import casual_player as CP
import closet
import gear
import stage
import who_player_female as WHO
from person import Look


def make():
    w = closet.outfit(cut_player_female={}, wear_player_female={}, who_player_female=dict(st=WHO.IRIS), hands=WHO.HANDS, tops=dict(st=CP.TEE["female"]), jackets=dict(st=CP.JACKET["female"]),
                      trousers=dict(st=CP.LEGS["female"]), footwear=CP.SHOES["female"])
    w.parts = CP.dressed([p for p in w.parts if p.name not in ("player_badge", "trousers_leg")], "female")
    gear.wear(w, CP.small("female", w.parts))
    return Look("player_female_casual", WHO.mended(w.parts), w.mats, fingers=w.joints, style=WHO.FACE, shape=stage.WHO["player_female"].shape, arms=24, solid=("jacket",),
                tuck=(("tops", "jacket", 1.05), ("trousers", "tops")), ride=(("tops", "trousers", 1.0, .88), ("jacket", "trousers", .98, .88)))
