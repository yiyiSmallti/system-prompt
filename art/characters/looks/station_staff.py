"""站务员：红帽圈的大檐帽，双排扣制服，红领带。"""
import dress


def make():
    return dress.person("station_staff", "cuts_man hands tops tailored tie trousers footwear headwear gear",
                        drop=("tie_loop",), cut=dict(tops=17), crop=dict(tie=121, tie_back=121), arms=19, keep={"tailored": 1, "trousers": 1}, tuck=(("tops", "tailored"),), ride=(("tailored", "trousers", .98, .90),), tags=("staff",))
