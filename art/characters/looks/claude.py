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
import splat
import stage
import wear
import weave
import who_claude
import yarn
from person import Look

ART = os.path.join(closet.KIT, "art", "claude")
# 袖口收在手腕上面，手链才露得出来
SHIRT = replace(knit.SHIRT["claude"], ease=.85, shoulder=.4, cuff_end=52.0, cuff=(3.15, .10), vee=133.2, leaf=.78, stand=.5, bow_size=.83, bow_z=132.2, bow_up=5, bow_tail=1.1, white_shade="#E6DDDF",
                sleeve_ease=((12, .64), (15, .75), (20, 1.05), (26, 1.2), (29, 1.5), (31.5, 1.9), (34, 1.6), (38, 2.0), (41, 2.5), (43.5, 2.9), (45, 2.6), (46, 1.6), (47.5, .6), (52, .3)), bow="#95C0F5", bow_deep="#85B1EA", bow_shade="#B4C0DC", bow_ink="#2F4684")
VEST = replace(knit.WEAR["claude"], shoulder=SHIRT.shoulder)                          # 肩头垫多高要和衬衫一样，不然袖窿在肩上翘一圈
SKIRT = skirt.Style(hem=.740, hem_r=(.2215, .169), flare=(.2, 2.4), bell=(.015, .0115), shorts_hem=.765, pleats=18, lines=((.0363, .0403), (.0421, .0459)), line="#A6D2F8", between="#3A5078", cast=(.03, .055),
                    main="#403F4E", light="#4B4A5B", dark="#302F3D", deep="#21202C", edge="#686779", inside="#292833", shorts="#22212C")
SOCKS = legs.Style(top=.785, sock=.432, band=.023, main="#363035", deep="#211C22", sheer="#F6A084", sock_shade="#D9D2DC",
                   veil=((14, .040), (18, .036), (22, .049), (26, .077), (30, .088), (34, .127), (37, .165), (39.5, .175), (44, .175)),
                   skin=who_claude.FACE.skin, skin_shade="#F8DBD0", cast="#EEBDB5", rose=(.30, .85, 4.2), crease=.12, pinch=.35,
                   hem_shadow=.714, hem_k=((-.1, 0), (.4, .42), (1.8, .62), (2.9, 1)))
LOAFER = shoes.Cut(shape=shoes.penny_shape(), strap_half=4.9, strap_y=(-8.5, -6.0), strap_sweep=(1.4, 2.0), heel=(.1, .8, .35), sewn=False,
                   shine=((-.1, 2.4, 1.0, .1), (-8.6, 1.6, .8, .9), (8.4, 1.6, .8, .9)))
SHOES = dict(build=dict(cut=LOAFER),
             mats=dict(colors=dict(loafer=shoes.Leather(base="#5E3A33", dark="#311A19", light="#8C5C50", gleam="#C9A59B", core="#F6EAE4", sole="#5A3731", tread="#38221F", sink=.20)), cuts=dict(loafer=LOAFER)))

# 背心的织法：绞花的位置、宽窄照设定图，颜色从画里取
KNIT = yarn.Knit(paint=f"{ART}/wear_vest.png", tones=("#FFF9F0", "#F8E3D8"), bright=1.03, cables=(
    yarn.Cable(0, .029, .0195), yarn.Cable(.058, .026, .0185), yarn.Cable(-.058, .026, .0185, start=.009),
    yarn.Cable(0, .029, .0195, back=True), yarn.Cable(.075, .026, .0185, back=True), yarn.Cable(-.075, .026, .0185, start=.009, back=True)))

# 平整的料子：衬衫平纹，裙子斜纹，领结、丝带缎纹，袜子是透肉的细针织
CLOTH = {
    "shirt": weave.Cloth("plain", .8e-3, .045), "skirt": weave.Cloth("twill", .9e-3, .11, soft=.05),
    "bow": weave.Cloth("satin", .6e-3, .05, sheen=("#FFFFFF", .16, 10)),
    ("charms_claude", "claude_ribbon"): weave.Cloth("satin", .5e-3, .05, sheen=("#FFFFFF", .20, 10), mat="claude_ribbon"),
    "leg_sock": weave.Cloth("jersey", .9e-3, .04, sheen=("#FF9978", .068, 48), along="x", sheer=SOCKS.sheer, soft=.45)}


def make(painted=True):
    w = closet.outfit(cut_claude={}, charms_claude=dict(st=charms_claude.WEAR["claude"]), hands=who_claude.HANDS,
                      shirt=dict(st=SHIRT), knit=dict(st=VEST), skirt=dict(st=SKIRT), who_claude=dict(st=SOCKS), shoes=SHOES)
    if painted:                                                                      # 背心和袖子的花纹是从原画上贴下来的，见 kit/wear.py
        for k in ("vest", "shirt", "bow"):
            w.mats[dict(vest="knit").get(k, k)].image = f"{ART}/wear_{k}.png"
        for p in w.parts:
            if p.name in ("knit_vest", "shirt"):
                wear.calm(p)
            if p.name == "knit_vest":                                                # 毛线自己有毛边，墨线只当边上的影子
                p.ink, p.ink_color = .0007, "#A98472"
    weave.dress(w, CLOTH)
    return Look("claude", w.parts, w.mats, fingers=w.joints, sex="f", style=who_claude.FACE, shape=stage.WHO["claude"].shape,
                arms=20, ride=(("knit_vest", "shirt", 1.25, 1.30, False),), tuck=(("shirt", "knit_vest", None, .008, .001),), strands={"claude_hair": splat.Style(), "knit_vest": KNIT})
