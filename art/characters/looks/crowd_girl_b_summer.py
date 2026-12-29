"""路人女生乙，夏季校服：短袖衬衫外面还是那件针织背心，高马尾，白短袜。"""
from dataclasses import replace

import blouse
import cuts_girl
import dress
import knit


def make():
    vest = replace(knit.WEAR["crowd_girl_b"], main="#CDD0DC", shoulder=.6)
    return replace(dress.person("crowd_girl_b", "cuts_girl hands blouse knit skirt footwear", tuck=(("blouse", "knit_vest"),), keep={"blouse": .8},
                                blouse=dict(st=replace(blouse.WEAR["crowd_girl_c"], with_pocket=False, with_badge=False, shoulder=.6, bow_size=.74)),
                                knit=dict(st=vest), tint={"knit": "#4D5776"},
                                variants=dress.recolored(cuts_girl.recolor("crowd_girl_b"), {}, {"knit": "#8E4A58"}, {"knit": "#F4E6CF"})), name="crowd_girl_b_summer")
