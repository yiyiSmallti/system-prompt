"""路人上班族，女。"""
import cuts_woman as C
import dress


HAIR = C.COLORS["crowd_office_f"]
DYES = tuple((n, HAIR[i], c) for n, i, c in (
    ("藏青西装", 0, dict(tailored="#475070", skirts="#3A3F55", tops="#E4ECF8")),
    ("栗发酒红西装", 1, dict(tailored="#8C5C64", skirts="#4A4048")),
    ("灰棕发米色西装", 2, dict(tailored="#D2C5B0", skirts="#6A5C54")),
))


def make():
    return dress.person("crowd_office_f", "cuts_woman hands tops tailored skirts footwear gear",
                        arms=19, cut=dict(tops=17), keep={"tailored": 1}, tuck=(("tops", "tailored"),), ride=(("tailored", "skirts", 1.03, .93),), dyes=DYES, tags=("crowd", "adult"))
