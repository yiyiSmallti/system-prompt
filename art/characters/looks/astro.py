"""沈望舒，天文部：薰衣草灰蓬松短发，后脑勺睡翘一撮，别小月亮；过大的藏青开衫盖住手指，肩上披星座毯子，白及膝袜。"""
import cardigan
import dress

NAVY = cardigan.Style(main="#3F4570", light="#4B5280", deep="#2A2D50", line="#1F2140", inside="#363B62", wood="#5A4A48", shade="#C6C0D8", ink="#1B1C36", over=10.5)


def make():
    return dress.person("astro", "cuts_girl hands shirt cardigan skirt footwear capes headwear", arms=19, cardigan=dict(st=NAVY),
                        ride=(("cardigan", "skirt", 1.03, .93),), tuck=(("shirt", "cardigan", 1.05),), line=((66, 62), (104, 100), (124, 124), (130, 130)))
