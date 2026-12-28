"""配角和路人的身材。部件一律在母版身上做，用这里的体型在本人身上试穿，组装时也用它：

    stage.show(parts, mats, "/tmp/a.jpg", shape=cast.SHAPE["guard"], who="player_male", ref=False)
    person.Look(..., shape=cast.SHAPE["guard"], sex=cast.sex("guard"))
"""
import os
from dataclasses import replace

from shape import SHAPES

SHEETS = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../../assets/characters/cast"))      # <id>.jpg：正、左、背

_MEN = """teacher_homeroom librarian guard band_bass band_guitar club_ai_head gardener book_owner phone_master boutique_staff
record_owner photographer ramen_uncle clocksmith scrap_seller courier river_grandpa station_staff cap_kid
crowd_boy_a crowd_boy_b crowd_office_m crowd_casual_m crowd_grandpa crowd_kid_m crowd_staff_m""".split()


def sex(who):
    return "m" if who in _MEN else "f"


def _of(base, who, height, **k):
    return replace(SHAPES[base], name=who, height=height, **k)


_THIN = dict(shoulder=1.16, chest=(1.08, 1.03), waist=(1.10, 1.08), limb=(1.12, 1.04), neck=(1.18, 1.0))
_ROUND = dict(head=1.02, shoulder=1.06, chest=(1.13, 1.17), waist=(1.34, 1.40), hips=(1.17, 1.18), limb=(1.18, 1.13), neck=(1.12, .93))

SHAPE = {s.name: s for s in (
    _of("man", "teacher_homeroom", 1.78, **_THIN),
    _of("woman", "canteen_aunt", 1.58, **_ROUND),
    _of("boy_t", "librarian", 1.81, shoulder=1.15, chest=(1.05, 1.0), waist=(1.06, 1.04), limb=(1.07, 1.0)),
    _of("woman", "nurse", 1.65),
    _of("man_big", "guard", 1.72, head=1.08, shoulder=1.24, chest=(1.34, 1.32), waist=(1.58, 1.56), hips=(1.28, 1.28), limb=(1.42, 1.32)),
    _of("girl", "band_vocal", 1.60),
    _of("boy_t", "band_bass", 1.86),
    _of("boy", "band_guitar", 1.70),
    _of("boy", "club_ai_head", 1.74, shoulder=1.11, chest=(1.04, .99), waist=(1.04, 1.02), limb=(1.07, 1.0)),
    _of("girl_s", "occult_head", 1.57),
    _of("girl_s", "astro", 1.50, head=1.07),
    _of("girl", "reporter", 1.63, limb=(1.02, 1.02)),
    _of("boy_t", "gardener", 1.83, shoulder=1.24, chest=(1.16, 1.09), waist=(1.12, 1.10), limb=(1.24, 1.12), neck=(1.26, 1.0)),
    _of("woman", "clerk_day", 1.58),
    _of("woman", "clerk_night", 1.64, chest=(1.0, 1.0), waist=(1.02, 1.02), limb=(1.0, .99)),
    _of("man", "book_owner", 1.78, **_THIN),
    _of("man", "phone_master", 1.70),
    _of("woman", "homeware_boss", 1.60, **{**_ROUND, "waist": (1.24, 1.28), "hips": (1.13, 1.13), "limb": (1.13, 1.09)}),
    _of("woman", "accessory_owner", 1.67, legs=1.01, limb=(1.0, 1.0)),
    _of("boy", "boutique_staff", 1.72, waist=(1.05, 1.03)),
    _of("girl_s", "arcade_staff", 1.56),
    _of("man", "record_owner", 1.73),
    _of("woman", "cafe_owner", 1.64),
    _of("woman", "baker", 1.62, chest=(1.04, 1.04), waist=(1.09, 1.09)),
    _of("man", "photographer", 1.76),
    _of("man_big", "ramen_uncle", 1.74, shoulder=1.32, chest=(1.40, 1.32), waist=(1.58, 1.52), hips=(1.26, 1.24), limb=(1.52, 1.32)),
    _of("grandpa", "clocksmith", 1.71, chest=(1.06, 1.04), waist=(1.08, 1.08), limb=(1.04, .96)),
    _of("boy", "scrap_seller", 1.75, limb=(1.14, 1.06), neck=(1.20, 1.0)),
    _of("woman", "mask_seller", 1.66),
    _of("child", "lost_child", 1.19, head=1.04),
    _of("boy", "courier", 1.77, limb=(1.14, 1.09), neck=(1.20, 1.0)),
    _of("grandpa", "river_grandpa", 1.65, shoulder=1.14, limb=(1.12, 1.0)),
    _of("granny", "cat_granny", 1.50, head=1.12, chest=(1.10, 1.18), waist=(1.34, 1.44), hips=(1.14, 1.20), limb=(1.10, 1.02), neck=(1.10, .88)),
    _of("woman", "miko", 1.60, chest=(1.0, 1.0), waist=(1.02, 1.02), limb=(1.0, 1.0)),
    _of("woman", "fortune", 1.70, legs=1.01),
    _of("man", "station_staff", 1.72, waist=(1.16, 1.14), limb=(1.16, 1.06)),
    _of("woman", "landlord", 1.55, **{**_ROUND, "chest": (1.05, 1.07), "waist": (1.14, 1.18), "hips": (1.08, 1.09), "limb": (1.10, 1.06), "neck": (1.04, .96)}),        # 图里只是微胖
    _of("kid", "cap_kid", 1.35, head=1.03),
    _of("girl", "crowd_girl_a", 1.60),
    _of("girl_t", "crowd_girl_b", 1.66),
    _of("girl_s", "crowd_girl_c", 1.55),
    _of("boy", "crowd_boy_a", 1.73),
    _of("boy", "crowd_boy_b", 1.70),
    _of("woman", "crowd_office_f", 1.64),
    _of("man", "crowd_office_m", 1.75),
    _of("woman", "crowd_casual_f", 1.61),
    _of("man", "crowd_casual_m", 1.76, **_THIN),
    _of("woman", "crowd_mother", 1.63),
    _of("granny", "crowd_granny", 1.50, head=1.06),
    _of("grandpa", "crowd_grandpa", 1.62),
    _of("child", "crowd_kid_f", 1.22, head=1.04),
    _of("kid", "crowd_kid_m", 1.27, head=1.03),
    _of("woman", "crowd_staff_f", 1.60),
    _of("man", "crowd_staff_m", 1.73),
)}
