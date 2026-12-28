"""路人上班族，男。"""
import cuts_boys as C
import dress


HAIR = [C.recolor("crowd_office_m", n) for n in range(3)]
DYES = tuple((n, HAIR[i], c) for n, i, c in (
    ("棕发灰西装", 1, dict(tailored="#757A88", trousers="#757A88", tie="#3F5B8C")),
    ("灰发棕西装", 2, dict(tailored="#6A5A4E", trousers="#6A5A4E", tie="#8A7A3E")),
    ("黑西装", 0, dict(tailored="#34343C", trousers="#34343C", tie="#5C6A78", tops="#DDE6F6")),
))


def make():
    return dress.person("crowd_office_m", "cuts_boys hands tops tailored tie trousers footwear",
                        drop=("tie_loop",), cut=dict(tops=17), crop=dict(tie=109, tie_back=109), arms=19, keep={"tailored": 1}, tuck=(("tops", "tailored"),), ride=(("tailored", "trousers", .98, .90),), dyes=DYES, tags=("crowd", "adult"))
