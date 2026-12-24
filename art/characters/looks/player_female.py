"""女主角，春秋校服：白衬衫、水蓝领结、灰开衫、藏青百褶裙、过膝袜、乐福鞋。所有人物的画风以这一身为准。"""
import closet
from person import Look


def make():
    w = closet.outfit(hair={}, ear={}, hands={}, shirt={}, cardigan={}, skirt={}, legs={}, shoes={})
    return Look("player_female", w.parts, w.mats, fingers=w.joints, arms=19,
                ride=(("cardigan", "skirt", 1.03, .93),), tuck=(("shirt", "cardigan", 1.05),))
