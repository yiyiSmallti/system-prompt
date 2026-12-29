"""Claude，夏季校服：白短袖衬衫外面套一件薄的米白罗纹背心，水蓝领结，藏灰百褶裙，白中筒袜，乐福鞋；头发、发饰、眼镜照春秋那身。"""
from dataclasses import replace

import blouse
import charms_claude
import closet
import knit
import splat
import stage
import weave
import who_claude
import claude as SPRING
from person import Look

SHIRT = replace(blouse.WEAR["student_summer_f"], with_pocket=False, with_badge=False, shoulder=.6, bow="#95C0F5", bow_deep="#85B1EA", bow_shade="#B4C0DC", bow_ink="#2F4684", bow_size=.83, bow_z=132.2, vee=133.2)
VEST = replace(knit.WEAR["claude"], stitch="rib", back="rib", cables=(), shoulder=SHIRT.shoulder, main="#F6E9D6")
SOCKS = replace(SPRING.SOCKS, sock=.40, main="#F8F5F6", deep="#C9C0CC", dark="#E6DFE6", sheer="#FBEDE6", glint="#FFFFFF", veil=None, sock_shade="#D9D2DC", sock_ink="#7A6C76")
CLOTH = {"blouse": weave.Cloth("plain", .8e-3, .045), "skirt": SPRING.CLOTH["skirt"], "blouse_bow": SPRING.CLOTH["bow"],
         ("charms_claude", "claude_ribbon"): SPRING.CLOTH[("charms_claude", "claude_ribbon")]}


def make():
    w = closet.outfit(cut_claude={}, charms_claude=dict(st=charms_claude.WEAR["claude"]), hands=who_claude.HANDS,
                      blouse=dict(st=SHIRT), knit=dict(st=VEST), skirt=dict(st=SPRING.SKIRT), who_claude=dict(st=SOCKS), shoes=SPRING.SHOES)
    weave.dress(w, CLOTH)
    return Look("claude_summer", w.parts, w.mats, fingers=w.joints, sex="f", style=who_claude.FACE, shape=stage.WHO["claude"].shape,
                arms=21, tuck=(("blouse", "knit_vest", None, .008, .001),), solid=("blouse",), strands={"claude_hair": splat.Style()})
