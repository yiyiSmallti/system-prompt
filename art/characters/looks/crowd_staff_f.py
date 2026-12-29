"""路人店员，女。"""
from dataclasses import replace

import aprons
from cuts_woman import Style, _hue as HUE
import dress
import faces
import tops


HAIR = [replace(Style(), **HUE[k]) for k in ("chestnut", "brown", "mocha")]
DYES = tuple((n, HAIR[i], c) for n, i, c in (
    ("栗发绿衫", 0, dict(tops="#4E8C6A", aprons="#4A4640", aprons_in="#36332F")),
    ("棕发黄衫", 1, dict(tops="#E2B34C", aprons="#5A6E8C", aprons_in="#425268")),
    ("灰棕发红衫", 2, dict(tops="#B8504A", aprons="#E0D6C4", aprons_in="#A89E90")),
))


def make():
    tone = faces.TONES["crowd_staff_f"]                       # 胳膊、小腿跟脸和手一个肤色，不给就是默认的白皮肤
    return dress.person("crowd_staff_f", solid=("apron_in",), mods="cuts_woman hands tops aprons trousers footwear", prep=lambda p: aprons.fit(p, aprons.WEAR["crowd_staff_f"]),
                        tops=dict(st=replace(tops.WEAR["crowd_staff_f"], tone=tone)), dyes=DYES, tags=("crowd", "staff"))
