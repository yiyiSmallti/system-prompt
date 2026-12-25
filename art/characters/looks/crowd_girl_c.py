"""路人女生丙：短袖夏装，双低辫，藏青及膝袜。"""
import cuts_girl
import dress


def make():
    return dress.person("crowd_girl_c", "cuts_girl hands blouse skirt footwear", tags=("crowd", "student"), variants=dress.recolored(cuts_girl.recolor("crowd_girl_c")))
