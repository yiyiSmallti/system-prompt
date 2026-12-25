"""女主角，春秋校服：白衬衫、水蓝领结、灰开衫、藏青百褶裙、过膝袜、乐福鞋。所有人物的画风以这一身为准。"""
import cardigan
import closet
import legs
import shirt
import stage
import who_player_female as WHO
from person import Look

SOCKS = legs.Style(**WHO.SKIN)
SHIRT = shirt.Style(with_badge=False, bow="#AECDF6", bow_deep="#90B6F4")      # 徽章换成和发夹一套的那枚，在 wear_player_female

# 开衫：从落肩一路宽到罗纹上面（布往手心那边坠），两道横褶压在罗纹上，罗纹只有四厘米半、垂得比手臂直
KNIT = cardigan.Style(cuff=4.5, tilt=.9, slide=1.9, heap=1.25, tone=1.5, puff=.5, pocket=(1.5, 1.4, 12.4, 14.6, 2.4), wrist=(3.3, 5.0, 4.6, 4.6),
                      sleeve=((4, 7.4, 5.4, 6.4, 6.4), (10, 6.8, 5.3, 6.2, 6.2), (14, 6.35, 5.1, 6.1, 6.1), (18, 6.0, 4.9, 6.2, 6.2), (22, 5.7, 5.2, 6.5, 6.4),
                              (26, 5.45, 5.8, 6.9, 6.8), (30, 5.35, 6.4, 7.2, 7.1), (33, 5.3, 6.7, 7.2, 7.2), (35.5, 4.8, 6.6, 6.8, 6.8)), main="#525159")


def make():
    w = closet.outfit(cut_player_female={}, wear_player_female={}, who_player_female=dict(st=WHO.IRIS), hands=WHO.HANDS, shirt=dict(st=SHIRT), cardigan=dict(st=KNIT), skirt={}, legs=dict(st=SOCKS), shoes={})
    return Look("player_female", w.parts, w.mats, fingers=w.joints, style=WHO.FACE, shape=stage.WHO["player_female"].shape, arms=19,
                ride=(("cardigan", "skirt", 1.03, .93),), tuck=(("shirt", "cardigan", 1.05),))
