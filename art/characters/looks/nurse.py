"""陆老师，医务室：深紫褐低马尾搭左肩，右眼下一颗痣；敞开的白大褂、浅灰高领毛衣、藏青直筒裙。"""
import dress


def make():
    return dress.person("nurse", "cuts_woman hands knit tailored skirts footwear gear",
                        arms=19, tuck=(("knit_top", "tailored"),), ride=(("tailored", "skirts", 1.03, .93),), tags=("staff",))
