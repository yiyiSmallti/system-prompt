"""路人男生甲，夏季校服：短袖衬衫、领带、长裤。"""
from dataclasses import replace

import blouse
import cuts_boys
import dress


def make():
    return replace(dress.person("crowd_boy_a", "cuts_boys hands blouse tie trousers footwear", blouse=dict(st=replace(blouse.WEAR["student_summer_m"], fine=False)), stay=("blouse_skin",),
                                variants=dress.recolored(cuts_boys.recolor("crowd_boy_a"))), name="crowd_boy_a_summer")
