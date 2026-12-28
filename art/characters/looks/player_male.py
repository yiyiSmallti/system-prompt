"""男主角，春秋校服：白衬衫、水蓝领带、深灰长开衫、藏青西裤配深棕皮带、乐福鞋。蓬松的黑短发，头顶一根呆毛。"""
import closet
import shirt
import shoes
import stage
import tie
import trousers
import wear_player_male as WEAR
import who_player_male as WHO
from person import Look

BROWN = shoes.dye(shoes.Leather(), base="#564139")                  # 比默认的酒棕深一点，设定图上取的


def make():
    w = closet.outfit(cut_boy={}, hands=WHO.HANDS, who_player_male={}, shirt=dict(st=shirt.Style(with_bow=False, stand=1.0)),
                      tie=dict(st=tie.WEAR["player_male"]), cardigan={}, trousers=dict(st=trousers.WEAR["player_male"]), shoes=dict(mats=dict(colors=dict(loafer=BROWN))))
    return Look("player_male", WEAR.fit(w.parts), w.mats, fingers=w.joints, sex="m", style=WHO.FACE, shape=stage.WHO["player_male"].shape,
                arms=19, ride=(("cardigan", "trousers", 1.03, .93),), tuck=(("shirt", "cardigan", 1.05),))
