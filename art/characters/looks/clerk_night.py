"""便利店夜班：黑高领外面套店里的夹克。"""
import dress


def make():
    return dress.person("clerk_night", "cuts_woman hands knit jackets trousers footwear",
                        cut=dict(knit_top=17), solid=("knit_top",), arms=20, tuck=(("knit_top", "jacket", 1.05),), ride=(("jacket", "trousers", .98, .90),), tags=("staff",))
