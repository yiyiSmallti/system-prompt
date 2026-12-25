"""路人女生甲：校服外面套浅灰开衫，中长直发，过膝袜。"""
import cardigan
import cuts_girl
import dress

GREY = cardigan.Style(main="#A3A3AF", light="#B2B2BD", deep="#7A798F", line="#5E5D70", inside="#8D8C9A", wood="#6A5A54", shade="#C6C1D6", ink="#33313F")


def make():
    return dress.person("crowd_girl_a", "cuts_girl hands shirt cardigan skirt footwear", arms=19, cardigan=dict(st=GREY),
                        ride=(("cardigan", "skirt", 1.03, .93),), tuck=(("shirt", "cardigan", 1.05),), tags=("crowd", "student"),
                        variants=dress.recolored(cuts_girl.recolor("crowd_girl_a"), {}, {"cardigan": "#F6E2CC"}, {"cardigan": "#C9D4F0"}))
