"""Claude，春秋校服：米白麻花针织背心套在宽袖白衬衫外面，水蓝领结，藏灰百褶裙，黑色及膝袜，乐福鞋。
橙红长卷发垂到膝上，左耳上方麻花辫起头处别橙色雏菊和三色丝带；圆框眼镜，流苏耳环，左腕一串珠子。"""
import os
from dataclasses import replace

import charms_claude
import closet
import knit
import legs
import shoes
import skirt
import stage
import wear
import who_claude
from person import Look

ART = os.path.join(closet.KIT, "art", "claude")
# 袖口收在手腕上面，手链才露得出来
SHIRT = replace(knit.SHIRT["claude"], ease=.85, shoulder=.4, cuff_end=52.0, cuff=(3.15, .10), vee=133.2, leaf=.78, stand=.5, bow_size=.83, bow_z=132.2, bow_up=5, bow_tail=1.1, white_shade="#E0D4E0",
                sleeve_ease=((12, .64), (15, .75), (20, 1.05), (26, 1.2), (29, 1.5), (31.5, 1.9), (34, 1.6), (38, 2.0), (41, 2.5), (43.5, 2.9), (45, 2.6), (46, 1.6), (47.5, .6), (52, .3)), bow="#95C0F5", bow_deep="#85B1EA", bow_shade="#B4C0DC", bow_ink="#2F4684")
SKIRT = skirt.Style(hem=.740, hem_r=(.2215, .169), flare=(.2, 2.4), top=(.015, .0115), shorts_hem=.765, pleats=18, lines=((.0363, .0403), (.0421, .0459)), line="#A6D2F8", between="#3A5078", cast=(.03, .055),
                    main="#403F4E", light="#4B4A5B", dark="#302F3D", deep="#21202C", edge="#686779", inside="#292833", shorts="#22212C")
SOCKS = legs.Style(top=.785, sock=.432, main="#463C3F", dark="#352C32", deep="#241D21", sheer="#80594F", glint="#857070", warm=(.44, 22, 43), rib=.35,
                   skin=who_claude.FACE.skin, skin_shade="#F8DBD0", cast="#EEBDB5", rose=(.30, .85, 4.2), crease=.12, pinch=.35,
                   hem_shadow=.714, hem_k=((-.1, 0), (.4, .42), (1.8, .62), (2.9, 1)))
SHOES = dict(build=dict(cut=shoes.Cut(shape=shoes.round_shape())),
             mats=dict(colors=dict(loafer=shoes.Leather(base="#5B3831", dark="#311C1B", light="#86574A", sole="#54342E", tread="#38221F")), cuts=dict(loafer=shoes.Cut(shape=shoes.round_shape()))))


def make(painted=True):
    w = closet.outfit(cut_claude={}, charms_claude=dict(st=charms_claude.WEAR["claude"]), hands=who_claude.HANDS,
                      shirt=dict(st=SHIRT), knit=dict(st=knit.WEAR["claude"]), skirt=dict(st=SKIRT), who_claude=dict(st=SOCKS), shoes=SHOES)
    if painted:                                                                      # 背心和袖子的花纹是从原画上贴下来的，见 kit/wear.py
        for k in ("vest", "shirt", "bow"):
            w.mats[dict(vest="knit").get(k, k)].image = f"{ART}/wear_{k}.png"
        for p in w.parts:
            if p.name in ("knit_vest", "shirt"):
                wear.calm(p)
    return Look("claude", w.parts, w.mats, fingers=w.joints, sex="f", style=who_claude.FACE, shape=stage.WHO["claude"].shape,
                arms=20, tuck=(("shirt", "knit_vest"),))
