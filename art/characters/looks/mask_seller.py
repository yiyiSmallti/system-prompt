"""卖面具的：毛笔挽着头发，和服、围裙、木屐。"""
import dress


def make():
    return dress.person("mask_seller", solid=("apron_in",), mods="cuts_elder hands wafuku aprons zori headwear jewels",
                        arms=19, tuck=(("wafuku", "apron", None, .005, None, .048),), ride=(("wafuku", "wafuku_pants", .98, .86),), tags=("staff",))
