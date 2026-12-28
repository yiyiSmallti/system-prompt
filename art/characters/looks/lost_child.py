"""走丢的孩子：两个丸子头，背带裙，兔子面具。"""
import dress


def make():
    return dress.person("lost_child", "cuts_elder hands tops skirts footwear headwear gear",
                        arms=24, tuck=(("tops", "skirts_top"),), tags=("child",))
