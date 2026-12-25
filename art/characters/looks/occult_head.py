"""殷半夏：短袖校服外面披到手肘的黑斗篷，黑连裤袜，黑直长发别一张黄符。"""
import blouse
import dress


def make():
    return dress.person("occult_head", "cuts_girl hands blouse capes skirt footwear headwear", blouse=dict(st=blouse.WEAR["student_summer_f"]), tuck=(("blouse", "cape", 1.05),), thin={"blouse": .8})
