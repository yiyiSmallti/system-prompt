"""河边的爷爷：白短发，草帽，甚平，裤腿卷着。"""
import dress


def make():
    return dress.person("river_grandpa", "cuts_man hands wafuku trousers zori headwear",
                        arms=22, tuck=(("wafuku_vest", "wafuku", 1.02), ("wafuku_vest", "trousers")), drop=("trousers_leg",), ride=(("wafuku", "trousers", 1.02, .91),), tags=("elder",))
