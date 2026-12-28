"""路人爷爷。"""
import cuts_man as C
import dress


HAIR = C.COLORS["crowd_grandpa"]
DYES = tuple((n, HAIR[i], c) for n, i, c in (
    ("白发灰绿夹克", 1, dict(jacket="#7F8C76", headwear="#5C6656")),
    ("深灰发藏青夹克", 2, dict(jacket="#56627E", trousers="#77736A", headwear="#4A4A56")),
    ("棕夹克", 0, dict(jacket="#9A7458", headwear="#8C8478")),
))


def make():
    return dress.person("crowd_grandpa", "cuts_man hands tops jackets trousers footwear headwear",
                        arms=20, cut=dict(tops=12.5), tuck=(("tops", "jacket", 1.05),), ride=(("jacket", "trousers", .98, .90),), dyes=DYES, tags=("crowd", "elder"))
