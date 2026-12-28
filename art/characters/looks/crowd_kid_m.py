"""路人小孩，男。"""
from dataclasses import replace

import cuts_man as C
import dress
import faces
import tops
import trousers


HAIR = C.COLORS["crowd_kid_m"]
DYES = tuple((n, HAIR[i], c) for n, i, c in (
    ("棕发蓝T恤", 1, dict(tops="#5E8CC4", trousers="#B49C78")),
    ("绿T恤", 2, dict(tops="#6FA87C", trousers="#5A5A62", gear="#5C4638")),
    ("红T恤", 0, dict(tops="#CC5E54", trousers="#4A4E5C", gear="#4C6E58")),
))


def make():
    tone = faces.TONES["crowd_kid_m"]                       # 胳膊、小腿跟脸和手一个肤色，不给就是默认的白皮肤
    legs = dict(skin=tone.skin, skin_shade=tone.shade)
    return dress.person("crowd_kid_m", "cuts_man hands tops trousers footwear headwear gear",
                        line=((0, 0), (58, 58), (60, 60), (78, 81), (104, 97), (118, 116), (125, 125), (130, 130)),       # 腰线照挪，胳膊那么高的地方不动，不然和手接不上
                        tops=dict(st=replace(tops.WEAR["crowd_kid_m"], tone=tone)), trousers=dict(st=replace(trousers.WEAR["crowd_kid_m"], **legs)),
                        dyes=DYES, tags=("crowd", "child"))
