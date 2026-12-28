"""路人小孩，男。"""
from dataclasses import replace

import dress
import faces
import tops
import trousers


def make():
    tone = faces.TONES["crowd_kid_m"]                       # 胳膊、小腿跟脸和手一个肤色，不给就是默认的白皮肤
    legs = dict(skin=tone.skin, skin_shade=tone.shade)
    return dress.person("crowd_kid_m", "cuts_man hands tops trousers footwear headwear gear",
                        line=((0, 0), (58, 58), (60, 60), (78, 81), (104, 97), (118, 116), (125, 125), (130, 130)),       # 腰线照挪，胳膊那么高的地方不动，不然和手接不上
                        tops=dict(st=replace(tops.WEAR["crowd_kid_m"], tone=tone)), trousers=dict(st=replace(trousers.WEAR["crowd_kid_m"], **legs)),
                        tags=("crowd", "child"))
