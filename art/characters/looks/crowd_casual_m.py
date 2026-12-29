"""路人，便服，男。"""
import cuts_boys as C
import dress


HAIR = [C.recolor("crowd_casual_m", n) for n in range(3)]
DYES = tuple((n, HAIR[i], c) for n, i, c in (
    ("深棕发藏青帽衫", 1, dict(jacket="#4A5878", trousers="#B9A88C")),
    ("红棕发橄榄帽衫", 2, dict(jacket="#77835F", trousers="#454A5C", tops="#F2F2F4")),
    ("砖红帽衫", 0, dict(jacket="#A9604E", trousers="#5F5D64")),
))


def make():
    return dress.person("crowd_casual_m", "cuts_boys hands tops jackets trousers footwear",
                        arms=20, cut=dict(tops=14), tuck=(("tops", "jacket", 1.05), ("trousers", "tops")), ride=(("jacket", "trousers", .98, .90),), dyes=DYES, tags=("crowd", "adult"))
