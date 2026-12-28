"""路人奶奶。"""
from dataclasses import replace

import cardigan
import dress


def make():
    return dress.person("crowd_granny", "cuts_elder hands tops cardigan trousers footwear",
                        cardigan=dict(st=replace(cardigan.Style(), main="#A98BA0", light="#BC9FB2", deep="#7E6278", line="#664E62", inside="#94788C", ink="#4C3A4A")), arms=19, cut=dict(tops=17), keep={"trousers": 1}, tuck=(("tops", "cardigan", 1.05),), ride=(("cardigan", "trousers", 1.0, .92),), tags=("crowd", "elder"))
