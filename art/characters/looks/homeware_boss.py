"""杂货铺老板娘：红棕短烫，酒红毛衣外面系围裙。"""
import dress


def make():
    return dress.person("homeware_boss", "cuts_elder hands knit aprons trousers footwear gear",
                        tuck=(("knit_top", "apron"),), keep={"trousers": 1}, tags=("staff",))
