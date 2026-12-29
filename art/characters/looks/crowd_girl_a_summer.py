"""路人女生甲，夏季校服：开衫脱了，短袖衬衫。"""
from dataclasses import replace

import blouse
import cuts_girl
import dress


def make():
    return replace(dress.person("crowd_girl_a", "cuts_girl hands blouse skirt footwear", blouse=dict(st=blouse.WEAR["crowd_girl_c"]),
                                variants=dress.recolored(cuts_girl.recolor("crowd_girl_a"))), name="crowd_girl_a_summer")
