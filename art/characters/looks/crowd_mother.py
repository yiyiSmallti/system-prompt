"""路人妈妈。"""
import dress


def make():
    return dress.person("crowd_mother", "cuts_woman hands tops tailored trousers footwear gear",
                        arms=22, keep={"tailored": 1}, tuck=(("tops", "tailored"),), ride=(("tailored", "trousers", .98, .90),), tags=("crowd", "adult"))
