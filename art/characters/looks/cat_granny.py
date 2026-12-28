"""喂猫的奶奶：灰白小髻，披肩。"""
import dress


def make():
    return dress.person("cat_granny", "cuts_elder hands tops capes skirts footwear gear",
                        tuck=(("tops_over", "shawl"), ("skirts", "tops_over")), tags=("elder",))
