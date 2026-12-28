"""路人上班族，女。"""
import dress


def make():
    return dress.person("crowd_office_f", "cuts_woman hands tops tailored skirts footwear gear",
                        arms=19, cut=dict(tops=17), keep={"tailored": 1}, tuck=(("tops", "tailored"),), ride=(("tailored", "skirts", 1.03, .93),), tags=("crowd", "adult"))
