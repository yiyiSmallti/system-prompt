"""路人小孩，女。"""
import cuts_elder as C
import dress


HAIR = C.COLORS["crowd_kid_f"]
DYES = tuple((n, HAIR[i], c) for n, i, c in (
    ("黑发粉裙", 1, dict(skirts="#DB9AA6", gear="#8A5A42")),
    ("浅棕发绿裙", 2, dict(skirts="#8CB08E", gear="#C98AA4")),
    ("藏青裙", 0, dict(skirts="#4C5478", gear="#5B78B0")),
))


def make():
    return dress.person("crowd_kid_f", "cuts_elder hands skirts footwear headwear gear",
                        dyes=DYES, tags=("crowd", "child"))
