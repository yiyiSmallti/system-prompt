"""DeepSeek，春秋校服：鲸鱼连帽衫敞着穿，帽子戴在头上，呆毛从帽顶穿出来；里面白衬衫、亮蓝领结、高腰藏青百褶裙，短袜、乐福鞋。
蓝色渐变长卷发从帽子底下散出来，鳍耳代替人耳，后摆开衩里垂下一条鲸尾。"""
import os

import charms_deepseek
import closet
import cut_deepseek
import numpy as np
import person
import shoes
import skirt
import stage
import wear
import who_deepseek
from battle_deepseek_tool import slim
from person import Look

ART = os.path.join(closet.KIT, "art", "deepseek")
# 裙腰比母版高 6 厘米，裙摆低 2 厘米，下摆一道亮蓝线；后摆不能再往外，尾巴贴着它垂下来
UP = who_deepseek.LIFT / 100
SKIRT = skirt.Style(waist=(1.020 + UP, 1.054 + UP), hem=.748, shorts_hem=.768, thigh_z=(.920, .755), lines=((.0325, .0410),),
                    main="#3B416A", light="#474E7B", dark="#2D3157", deep="#1F2140", edge="#626AA0", line="#86CBF6", inside="#272B4B", shorts="#20233F", pull="#4C5380")



def backless(p):
    """衬衫的后背、肩头和袖筒永远盖在卫衣里，弯腰抬手时会戳出来，裁掉；领口一圈和袖口留着。"""
    c = np.array([p.v[q].mean(0) for q in p.f])
    x = np.abs(c[:, 0])
    back = (c[:, 1] > .025) & (x < .16) & (c[:, 2] > 1.05) & (c[:, 2] < 1.28)
    return person.trim(p, np.zeros((len(p.v), 1)), ~(back | (x > .19) & (x < .47) | (x > .118) & (x < .2) & (c[:, 2] > 1.17)))[0]


def make(painted=True):
    w = closet.outfit(cut_deepseek=dict(st=cut_deepseek.HOODED), charms_deepseek=dict(st=charms_deepseek.HOODED),
                      whale={}, skirt=dict(st=SKIRT), who_deepseek={}, hands=dict(mats=dict(tone=who_deepseek.TONE)),
                      shoes=dict(mats=dict(colors=dict(loafer=shoes.Leather(base="#66474A", dark="#38232A", light="#8A6869")))))
    parts = [slim(backless(p), .8) if p.name == "blouse" else slim(p, .7) if p.name == "blouse_bow" else p for p in w.parts]
    if painted:                                                                      # 连帽衫和帽子的颜色、折影是从原画上贴下来的，见 kit/wear_deepseek.py
        for k in ("hoodie", "hood"):
            w.mats["whale_" + k].image = f"{ART}/wear_{k}.png"
        for p in parts:
            if p.name in ("whale_hoodie", "whale_hood", "whale_collar"):
                wear.calm(p)
    # 不用自动剔除：它没看过抱头、举东西这些动作，会把卫衣腋下当成看不见剪出洞来
    return Look("deepseek", parts, w.mats, fingers=w.joints, sex="f", style=who_deepseek.FACE, shape=stage.WHO["deepseek"].shape, arms=25,
                ride=(("whale_hoodie", "skirt", 1.08, .94),), tuck=(("blouse", "whale_hoodie", 1.03 + UP),), cull=False)
