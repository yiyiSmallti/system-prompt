"""拉面师傅：寸头扎头巾，作务衣、围裙。"""
import dress


def make():
    return dress.person("ramen_uncle", "cuts_man hands wafuku aprons trousers footwear headwear gear",
                        arms=22, tuck=(("wafuku", "apron"),), ride=(("wafuku", "trousers", .98, .86),), tags=("staff",))
