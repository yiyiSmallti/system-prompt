"""江渡，轻音部贝斯：全班最高，墨绿黑长刘海快盖住眼睛，衬衫领带外面套宽大的黑帽衫，脖子上挂银灰大耳机。"""
import dress
import shirt


def make():
    return dress.person("band_bass", "cuts_boys hands shirt tie jackets trousers footwear gear", arms=24, shirt=dict(st=shirt.Style(with_bow=False, with_badge=False, cuff_end=51.0)),
                        ride=(("jacket", "trousers", .98, .90),), tuck=(("shirt", "jacket", 1.05),))
