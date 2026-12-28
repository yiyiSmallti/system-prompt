"""路人，便服，女。"""
import cuts_woman as C
import dress


HAIR = C.COLORS["crowd_casual_f"]
DYES = tuple((n, HAIR[i], c) for n, i, c in (
    ("黑发蓝毛衣", 0, dict(knit="#7F96B8", skirts="#D5D9E8")),
    ("亚麻发米毛衣", 1, dict(knit="#EFE5D2", skirts="#A9B79C")),
    ("灰棕发绿毛衣", 2, dict(knit="#86A08C", skirts="#E8CDB8")),
))


def make():
    return dress.person("crowd_casual_f", "cuts_woman hands knit skirts footwear",
                        dyes=DYES, tags=("crowd", "adult"))
