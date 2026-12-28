"""路人店员，女。"""
from dataclasses import replace

import aprons
import dress
import faces
import tops


def make():
    tone = faces.TONES["crowd_staff_f"]                       # 胳膊、小腿跟脸和手一个肤色，不给就是默认的白皮肤
    return dress.person("crowd_staff_f", "cuts_woman hands tops aprons trousers footwear", prep=lambda p: aprons.fit(p, aprons.WEAR["crowd_staff_f"]),
                        tops=dict(st=replace(tops.WEAR["crowd_staff_f"], tone=tone)), tags=("crowd", "staff"))
