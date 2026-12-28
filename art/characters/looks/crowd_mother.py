"""路人妈妈。"""
import cuts_woman as C
import dress


HAIR = C.COLORS["crowd_mother"]
DYES = tuple((n, HAIR[i], c) for n, i, c in (
    ("黑发雾蓝风衣", 0, dict(tailored="#7C8EA8")),
    ("栗发砖色风衣", 1, dict(tailored="#A8705E", trousers="#4C4A54")),
    ("亚麻发灰绿风衣", 2, dict(tailored="#8C9A84", trousers="#D0C6B4")),
))


def make():
    return dress.person("crowd_mother", "cuts_woman hands tops tailored trousers footwear gear",
                        arms=22, keep={"tailored": 1}, tuck=(("tops", "tailored"),), ride=(("tailored", "trousers", .98, .90),), dyes=DYES, tags=("crowd", "adult"))
