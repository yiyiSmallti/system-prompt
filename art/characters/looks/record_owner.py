"""唱片店老板：长发往后梳，黑高领、灯芯绒西装。"""
import dress


def make():
    # line 把膝盖以下钉住：LOW 外面的一段会跟着弯，脚会从鞋底下掉出来；裤子不减面，减了裤脚的贴图会花
    return dress.person("record_owner", "cuts_man hands knit tailored trousers footwear charms_claude",
                        arms=19, keep={"trousers": 1}, tuck=(("knit_top", "tailored"),), ride=(("tailored", "trousers", .98, .90),), tags=("staff",))
