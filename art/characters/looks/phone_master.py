"""修手机的师傅：漂浅短刺头。"""
from dataclasses import replace

import dress
import faces
import tops


def make():
    return dress.person("phone_master", "cuts_man hands tops jackets trousers footwear jewels gear",
                        tops=dict(st=replace(tops.WEAR["phone_master"], tone=faces.TONES["phone_master"])), cut=dict(tops=15), stay=("arm_",), keep=dict(hand=1, arm_=1),     # 手和小臂接口那一圈不减面，不然两边对不上
                        arms=20, tuck=(("tops", "jacket", 1.05),), ride=(("jacket", "trousers", .98, .90),), tags=("staff",))
