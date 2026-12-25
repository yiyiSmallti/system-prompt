"""路人男生甲：校服衬衫、领带、长裤，清爽短发。"""
import cuts_boys
import dress
import shirt


def make():
    return dress.person("crowd_boy_a", "cuts_boys hands shirt tie trousers footwear", shirt=dict(st=shirt.Style(with_bow=False, shoulder=1.2)), tags=("crowd", "student"),
                        variants=dress.recolored(cuts_boys.recolor("crowd_boy_a")))
