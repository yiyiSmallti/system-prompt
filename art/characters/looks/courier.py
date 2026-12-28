"""快递员：头盔，夹克。"""
import dress


def make():
    return dress.person("courier", "cuts_man hands jackets trousers footwear headwear gear",
                        arms=20, ride=(("jacket", "trousers", .98, .90),), tags=("staff",))
