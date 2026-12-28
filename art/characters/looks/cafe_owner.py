"""咖啡店老板。"""
import dress


def make():
    return dress.person("cafe_owner", "cuts_woman hands tops aprons trousers footwear headwear",
                        keep={"trousers": 1}, tags=("staff",))
