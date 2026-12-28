"""钟表匠：白发往后梳，寸镜推在额头，衬衫马甲。"""
import dress


def make():
    return dress.person("clocksmith", "cuts_man hands tops knit trousers footwear headwear gear",
                        tuck=(("tops", "knit_vest"), ("trousers", "knit_vest")), ride=(("knit_vest", "trousers", 1.07, 1.0),), tags=("staff",))
