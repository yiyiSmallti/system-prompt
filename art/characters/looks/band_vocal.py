"""夏鸣，轻音部主唱：树莓红外翘短发别黄星星，校服外面敞着芥末黄拉链帽衫，袖子推到手肘，短白袜、红色高帮帆布鞋。"""
import blouse
import dress


def make():
    return dress.person("band_vocal", "cuts_girl hands blouse jackets skirt footwear headwear", arms=20, blouse=dict(st=blouse.WEAR["student_summer_f"]),
                        ride=(("jacket", "skirt", 1.02, .92),), tuck=(("blouse", "jacket", 1.05),), cut={"blouse": 10.5})
