"""柏老师，图书馆：浅栗色长发盖住左耳；立领白衬衫、燕麦色细针织开衫，深咖灯芯绒裤，挂工作牌。"""
from dataclasses import replace

import cardigan
import dress


def make():
    return dress.person("librarian", "cuts_boys hands tops cardigan trousers footwear gear",
                        cardigan=dict(st=replace(cardigan.Style(), main="#CEBAAC", light="#DCCBBE", deep="#9F8778", line="#806A5E", inside="#B9A496", ink="#5A4A3C")), arms=23, cut=dict(tops=(15, 47)), tuck=(("tops", "cardigan", 1.05),), ride=(("cardigan", "trousers", 1.0, .92),), tags=("staff",))
