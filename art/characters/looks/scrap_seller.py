"""收废品的青年。"""
import dress


def make():
    return dress.person("scrap_seller", "cuts_man hands tops jackets trousers footwear headwear gear",
                        arms=20, tuck=(("tops", "jacket", 1.05),), ride=(("jacket", "trousers", .98, .90),), tags=("staff",))
