"""路人爷爷。"""
import dress


def make():
    return dress.person("crowd_grandpa", "cuts_man hands tops jackets trousers footwear headwear",
                        arms=20, cut=dict(tops=12.5), tuck=(("tops", "jacket", 1.05),), ride=(("jacket", "trousers", .98, .90),), tags=("crowd", "elder"))
