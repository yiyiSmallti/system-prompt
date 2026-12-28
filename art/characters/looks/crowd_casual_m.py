"""路人，便服，男。"""
import dress


def make():
    return dress.person("crowd_casual_m", "cuts_boys hands tops jackets trousers footwear",
                        arms=20, cut=dict(tops=14), tuck=(("tops", "jacket"),), ride=(("jacket", "trousers", .98, .90),), tags=("crowd", "adult"))
