"""饰品店老板。"""
import dress


def make():
    return dress.person("accessory_owner", "cuts_woman hands blouse skirts footwear jewels",
                        keep={"skirts": 1}, tags=("staff",))
