"""女主角，春秋校服：白衬衫、水蓝领结、灰开衫、藏青百褶裙、过膝袜、乐福鞋。所有人物的画风以这一身为准。"""
import cardigan
import closet
import legs
import shirt
import skirt
import stage
import who_player_female as WHO
from person import Look

SOCKS = legs.Style(**WHO.SKIN)
SHIRT = shirt.Style(with_badge=False, cuff_end=50.0, bow="#AECDF6", bow_deep="#90B6F4")      # 徽章换成和发夹一套的那枚，在 wear_player_female
PLEATS = skirt.Style(main="#3B3D50", light="#464859", dark="#2C2E3F", deep="#1D1E2C", edge="#5D6079")      # 设定图的藏青偏灰一点
# 开衫，照设定图里手臂那几圈的宽窄量的：从落肩一路宽到罗纹上面，布往手心那侧坠、到罗纹才收进去；罗纹四厘米半，盖住半个手背，也往手心那侧垂
KNIT = cardigan.Style(
    main="#525159", over=7.2, cuff=4.5, near=-2.2, fade=(7, 10, 8, 11, 3.5, 5), tilt=.8, slide=2.0, heap=1.25, tone=1.5, melt=.6, knit=1.6, puff=.5, pocket=(1.5, 1.4, 12.4, 14.6, 2.4), wrist=(3.0, 5.7, 4.3, 4.3),
    sleeve=((4, 7.4, 5.4, 6.4, 6.4), (10, 6.8, 5.3, 6.2, 6.2), (14, 6.35, 5.1, 6.1, 6.1), (18, 5.95, 5.0, 6.2, 6.2), (22, 5.6, 5.1, 6.4, 6.3), (26, 5.35, 5.5, 6.7, 6.6), (30, 5.3, 6.3, 6.8, 6.8), (33, 5.2, 7.2, 6.7, 6.8), (35.5, 4.7, 7.5, 6.3, 6.4)),
    back=((73, .7), (84, .7), (88, .6), (92, .9), (96, 1.9), (100, 2.6), (104, 2.6), (108, 2.4), (112, 2.2), (116, 1.9), (120, 1.1), (124, 1.0), (127.5, .3), (131, 0)),
    pile=((-180, 34.3, 36.3, 37.2, .45, .05, .25), (-150, 33.1, 35.3, 36.3, .45, .35, .35), (-125, 31.4, 33.6, 35.2, .35, 1.0, .65), (-98, 30.7, 32.2, 33.5, .28, .65, .60), (-74, 30.5, 31.3, 32.1, .15, .15, .45), (-50, 30.6, 32.5, 34.0, .30, .85, .50),
          (-24, 30.6, 33.2, 34.8, .35, 1.2, .40), (2, 30.6, 33.4, 34.9, .35, 1.35, .36), (28, 30.6, 33.1, 34.7, .35, 1.2, .40), (54, 30.7, 32.3, 33.6, .28, .80, .50), (76, 30.5, 31.2, 31.9, .15, .15, .45), (100, 30.7, 32.3, 33.4, .30, .70, .65),
          (124, 31.3, 33.6, 35.2, .35, 1.1, .70), (150, 33.0, 35.4, 36.3, .45, .40, .35), (180, 34.3, 36.3, 37.2, .45, .05, .25)))


def make():
    w = closet.outfit(cut_player_female={}, wear_player_female={}, who_player_female=dict(st=WHO.IRIS), hands=WHO.HANDS, shirt=dict(st=SHIRT), cardigan=dict(st=KNIT), skirt=dict(st=PLEATS), legs=dict(st=SOCKS), shoes={})
    return Look("player_female", WHO.mended(w.parts), w.mats, fingers=w.joints, style=WHO.FACE, shape=stage.WHO["player_female"].shape, arms=19,
                ride=(("cardigan", "skirt", 1.03, .93),), tuck=(("shirt", "cardigan", 1.05),))
