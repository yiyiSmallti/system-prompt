"""戴帽子的小孩。"""
import dress


def make():
    return dress.person("cap_kid", "cuts_man hands tops trousers footwear headwear gear",
                        keep={"trousers": 1, "leg": 1}, tags=("child",))
