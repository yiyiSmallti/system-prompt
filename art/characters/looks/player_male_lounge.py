"""男主角在家：深灰长袖棉 T、黑色束脚家居裤、光脚。"""
import closet
import dress
import lounge_player as LP
import stage
import who_player_male as WHO
from person import Look


def make():
    w = closet.outfit(cut_boy={}, hands=WHO.HANDS, who_player_male={}, tops=dict(st=LP.TOP["male"]), trousers=dict(st=LP.LEGS["male"]), zori=dict(st=LP.bare(WHO.FACE)))
    parts = [dress.shifted(p, dress.LOW) if p.name in ("tops", "trousers") else p for p in LP.barefoot(w.parts)]
    return Look("player_male_lounge", parts, w.mats, fingers=w.joints, sex="m", style=WHO.FACE, shape=stage.WHO["player_male"].shape, arms=17,
                tuck=(("trousers", "tops"),), ride=(("tops", "trousers", 1.0, .88),))
