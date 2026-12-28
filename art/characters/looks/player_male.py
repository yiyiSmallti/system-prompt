"""男主角，春秋校服：白衬衫、水蓝领带、深灰长开衫、藏青西裤配深棕皮带、乐福鞋。蓬松的黑短发，头顶一根呆毛。"""
import closet
import cut_boy
import shirt
import stage
import tie
import trousers
import who_player_male as WHO
from person import Look


def make():
    w = closet.outfit(hair=dict(st=cut_boy.STYLE), ear={}, hands=WHO.HANDS, shirt=dict(st=shirt.Style(with_bow=False)),
                      tie=dict(st=tie.WEAR["player_male"]), cardigan={}, trousers=dict(st=trousers.WEAR["player_male"]), shoes={})
    return Look("player_male", w.parts, w.mats, fingers=w.joints, sex="m", style=WHO.FACE, shape=stage.WHO["player_male"].shape,
                arms=19, ride=(("cardigan", "trousers", 1.03, .93),), tuck=(("shirt", "cardigan", 1.05),))
