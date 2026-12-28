"""房东：黑短烫，老花镜推在头顶，罩衫、背心。"""
import dress


def make():
    return dress.person("landlord", "cuts_elder hands skirts knit trousers footwear charms_claude gear",
                        tuck=(("skirts_top", "knit_vest"), ("skirts", "knit_vest")), ride=(("knit_vest", "skirts", 1.0, .92),), keep={"skirts": 1, "trousers": 1}, tags=("staff",))
