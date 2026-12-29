"""路人男生乙，夏季校服：开衫脱了，短袖衬衫、领带，还背着那只双肩包。"""
from dataclasses import replace

import blouse
import cuts_boys
import dress


def make():
    return replace(dress.person("crowd_boy_b", "cuts_boys hands blouse tie trousers footwear gear", blouse=dict(st=replace(blouse.WEAR["student_summer_m"], fine=False)), stay=("blouse_skin",),
                                variants=dress.recolored(cuts_boys.recolor("crowd_boy_b"), {}, {"gear": "#9FA6D8"}, {"gear": "#C9A08C"})), name="crowd_boy_b_summer")
