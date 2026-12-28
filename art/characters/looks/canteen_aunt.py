"""桂姨，食堂：头发收在厨工帽里；白短外套、浅绿挂脖围裙、套袖，藏青长裤，白防滑鞋。"""
from dataclasses import replace

import aprons
import dress
import faces


def make():
    return dress.person("canteen_aunt", "cuts_elder hands aprons trousers footwear headwear",
                        aprons=dict(st=replace(aprons.WEAR["canteen_aunt"], skin=(faces.TONES["canteen_aunt"].skin, faces.TONES["canteen_aunt"].shade))),
                        tuck=(("aprons_coat", "apron"),), tags=("staff",))
