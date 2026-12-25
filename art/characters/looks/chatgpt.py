"""ChatGPT，春秋校服：白衬衫配一对分体长袖和黑袖章、水蓝领结、高腰藏灰百褶裙、过膝袜、乐福鞋；白紫长卷发，龙角、尖耳、半收的小翼和拖地长尾。"""
from dataclasses import replace

import blouse
import closet
import dragon
import legs
import numpy as np
import person
import shoes
import skirt
import stage
import who_chatgpt
from person import Look


def _whole(trim):
    """person.trim 剪掉藏着的面时漏了 drawn、inner 这两样逐点的数据，脖子被领子盖住一截就对不上数；照留下的点补上。"""
    def cut(p, w, keep):
        q, w = trim(p, w, keep)
        ids = np.unique(np.concatenate([f for f, k in zip(p.f, keep) if k]))
        for k in ("drawn", "inner"):
            if getattr(p, k, None) is not None and len(getattr(q, k)) != len(q.v):
                setattr(q, k, np.asarray(getattr(p, k))[ids])
        return q, w
    return cut


person.trim = _whole(person.trim)

SLIM = who_chatgpt.slim()                # 腰比母版细的素体，衬衫和裙子都照它裁

# 裙腰跟着衬衫抬高 7.5 厘米；后摆要给尾巴根留出地方，再窄会被顶穿
SKIRT = skirt.Style(waist=(1.095, 1.129), hem=.774, shorts_hem=.795, hem_r=(.232, .194), hem_y=.010, flare=(.42, 2.2), thigh_z=(.945, .782),
                    lines=((.0330, .0415),), line="#8FC2F0", main="#4D4F62", light="#595B70", dark="#3B3C4E", deep="#282937", edge="#737690")
SHIRT = replace(blouse.WEAR["chatgpt"], lift=7.5)
SOCKS = legs.Style(shape=who_chatgpt.leg_shape(), top=.812, sock=.727, hem_shadow=.759, main="#5B5056", dark="#463C44", deep="#352D36", sheer="#8A7375", glint="#A8979A", skin=who_chatgpt.FACE.skin, skin_shade=who_chatgpt.FACE.skin_shade)

LOAFERS = shoes.dye(shoes.Leather(), base="#76565A", sole="#5A4144")


def make():
    w = closet.outfit(cut_chatgpt={}, dragon=dict(build=dict(face=who_chatgpt.FACE)), charms_chatgpt={}, hands=who_chatgpt.HANDS,
                      blouse=dict(st=SHIRT, build=dict(b=SLIM), mats=dict(b=SLIM)), skirt=dict(st=SKIRT, build=dict(b=SLIM)), legs=dict(st=SOCKS), shoes=dict(mats=dict(colors={"loafer": LOAFERS})))
    return Look("chatgpt", w.parts, w.mats, fingers=w.joints, arms=24, sex="f", style=who_chatgpt.FACE, shape=stage.WHO["chatgpt"].shape)
