"""路人女生乙：衬衫外面藏青针织背心，高马尾，白短袜。"""
from dataclasses import replace

import cuts_girl
import dress
import knit


def make():
    return dress.person("crowd_girl_b", "cuts_girl hands shirt knit skirt footwear", tuck=(("shirt", "knit_vest"),), tags=("crowd", "student"),
                        knit=dict(st=replace(knit.WEAR["crowd_girl_b"], main="#CDD0DC")), tint={"knit": "#4D5776"},
                        variants=dress.recolored(cuts_girl.recolor("crowd_girl_b"), {}, {"knit": "#8E4A58"}, {"knit": "#F4E6CF"}))
