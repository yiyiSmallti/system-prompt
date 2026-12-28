"""路人上班族，男。"""
import dress


def make():
    return dress.person("crowd_office_m", "cuts_boys hands tops tailored tie trousers footwear",
                        drop=("tie_loop",), cut=dict(tops=17), crop=dict(tie=109, tie_back=109), arms=19, keep={"tailored": 1}, tuck=(("tops", "tailored"),), ride=(("tailored", "trousers", .98, .90),), tags=("crowd", "adult"))
