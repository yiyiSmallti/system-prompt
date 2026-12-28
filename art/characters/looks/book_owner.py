"""旧书店老板：长发随便一束，墨绿背心。"""
import dress


def make():
    return dress.person("book_owner", "cuts_man hands tops knit trousers footwear gear",
                        tuck=(("tops", "knit_vest"),), ride=(("knit_vest", "trousers", 1.07, 1.0),), tags=("staff",))
