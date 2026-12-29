"""男主角周末：卡其工装夹克敞着，白色长 T 恤，黑色长裤，白色厚底板鞋，脖子上挂白耳机。"""
import casual_player as CP
import closet
import dress
import gear
import stage
import who_player_male as WHO
from person import Look


def make():
    w = closet.outfit(cut_boy={}, hands=WHO.HANDS, who_player_male={}, tops=dict(st=CP.TEE["male"]), jackets=dict(st=CP.JACKET["male"]), trousers=dict(st=CP.LEGS["male"]), footwear=CP.SHOES["male"])
    down = lambda p: dress.shifted(p, dress.LOW)
    w.parts = [CP.rounded(down(p), p) if p.name == "jacket" else down(p) if p.name.startswith(("tops", "jacket")) else dress.straight(down(p)) if p.name == "trousers" else p for p in CP.dressed(w.parts, "male")]
    gear.wear(w, CP.small("male", w.parts))
    return Look("player_male_casual", w.parts, w.mats, fingers=w.joints, sex="m", style=WHO.FACE, shape=stage.WHO["player_male"].shape, arms=24, solid=("jacket",),
                tuck=(("tops", "jacket", 1.05), ("trousers", "tops")), ride=(("tops", "trousers", 1.0, .88), ("jacket", "trousers", .98, .88)))
