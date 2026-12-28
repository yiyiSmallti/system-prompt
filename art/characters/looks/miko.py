"""巫女。"""
import dress


def make():
    return dress.person("miko", "cuts_woman hands wafuku zori",
                        arms=19, keep={"zori": 1}, tuck=(("wafuku", "wafuku_hakama", 1.06),), tags=("staff",))
