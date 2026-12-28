"""路人男生乙：校服外面燕麦色开衫，中分，背双肩包。"""
import cardigan
import cuts_boys
import dress
import shirt

OAT = cardigan.Style(main="#CDBFA8", light="#D9CCB7", deep="#B8A690", line="#9C8A78", inside="#B5A690", wood="#7A6250", shade="#CCC3D4", ink="#3E3330")


def make():
    return dress.person("crowd_boy_b", "cuts_boys hands shirt tie cardigan trousers footwear gear", arms=19, shirt=dict(st=shirt.Style(with_bow=False)), cardigan=dict(st=OAT),
                        ride=(("cardigan", "trousers", 1.03, .93),), tuck=(("shirt", "cardigan", 1.05),), tags=("crowd", "student"),
                        variants=dress.recolored(cuts_boys.recolor("crowd_boy_b"), {}, {"cardigan": "#AEB8D6", "gear": "#9FA6D8"}, {"cardigan": "#D9A893", "gear": "#C9A08C"}))
