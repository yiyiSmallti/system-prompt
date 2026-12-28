"""便利店白班。"""
import dress


def make():
    return dress.person("clerk_day", "cuts_woman hands tops jackets trousers footwear gear",
                        cut=dict(tops=15), arms=20, tuck=(("tops", "jacket", 1.05),), ride=(("jacket", "trousers", .98, .90),), tags=("staff",))
