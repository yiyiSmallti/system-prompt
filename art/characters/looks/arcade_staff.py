"""游戏厅店员：薄荷绿一边长一边短，反戴棒球帽。"""
import dress
import footwear


def make():
    return dress.person("arcade_staff", "cuts_elder hands tops jackets trousers footwear headwear gear",
                        footwear=footwear.wear("arcade_staff"), drop=("trousers_leg",), keep={"trousers": 1}, arms=20, tuck=(("tops", "jacket", 1.05),), ride=(("jacket", "trousers", .98, .90),), tags=("staff",))
