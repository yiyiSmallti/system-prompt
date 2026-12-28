"""路人奶奶。"""
from dataclasses import replace

import cardigan
import cuts_elder as C
import dress


HAIR = C.COLORS["crowd_granny"]
DYES = tuple((n, HAIR[i], c) for n, i, c in (
    ("银发青开衫", 1, dict(cardigan="#7C9C98")),
    ("黑发杏色开衫", 2, dict(cardigan="#D0A878", trousers="#5E5850")),
    ("灰蓝开衫", 0, dict(cardigan="#7F8CB0", tops="#F3E6DA")),
))


def make():
    return dress.person("crowd_granny", "cuts_elder hands tops cardigan trousers footwear",
                        cardigan=dict(st=replace(cardigan.Style(), main="#A98BA0", light="#BC9FB2", deep="#7E6278", line="#664E62", inside="#94788C", ink="#4C3A4A")), arms=19, cut=dict(tops=17), keep={"trousers": 1}, tuck=(("tops", "cardigan", 1.05),), ride=(("cardigan", "trousers", 1.0, .92),), dyes=DYES, tags=("crowd", "elder"))
