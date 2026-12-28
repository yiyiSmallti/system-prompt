"""园丁：短寸、草帽；校服衬衫袖子卷高、领带松着，帆布围裙，雨靴。"""
from dataclasses import replace

import cast
import dress
import faces
import tops


def make():
    return dress.person("gardener", "cuts_boys hands tops tie aprons trousers footwear headwear",
                        tops=dict(st=replace(tops.WEAR["gardener"], tone=faces.TONES["gardener"])), shape=replace(cast.SHAPE["gardener"], hand=1.12),     # 小臂和手同一个肤色；手随胳膊大一点，接口才齐
                        solid=("headwear",), stay=("arm_",), keep=dict(hand=1, arm_=1), crop=dict(tie=124, tie_back=124), tuck=(("tops", "apron"),), tags=("staff",))
