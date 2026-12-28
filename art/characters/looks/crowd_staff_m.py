"""路人店员，男。"""
from dataclasses import replace

import aprons
import dress
import faces
import tops


def make():
    tone = faces.TONES["crowd_staff_m"]                       # 胳膊、小腿跟脸和手一个肤色，不给就是默认的白皮肤
    return dress.person("crowd_staff_m", "cuts_boys hands tops aprons trousers footwear", prep=lambda p: aprons.fit(p, aprons.WEAR["crowd_staff_m"]),
                        line=((0, 0), (58, 58), (60, 60), (78, 81), (104, 97), (118, 116), (125, 125), (130, 130)),       # 腰线照挪，胳膊那么高的地方不动，不然和手接不上
                        tops=dict(st=replace(tops.WEAR["crowd_staff_m"], tone=tone)), tuck=(("tops", "apron"),), tags=("crowd", "staff"))
