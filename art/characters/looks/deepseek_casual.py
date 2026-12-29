"""DeepSeek，周末便服：藏青超大连帽衫当裙子穿，胸前一整片鲸鱼肚皮，斜挎小鲸鱼包；里面一条到膝盖上面的深色短裤，白过膝袜，厚底高帮鞋。
头发半扎，脑后一只白色长丝带蝴蝶结；帽子放在背后，鲸尾从后腰的口子里出来。"""
import casual_deepseek as CD
import charms_deepseek
import closet
import gear
import slim
import stage
import trousers
import who_deepseek
from person import Look


def make():
    slim.LOOSE.add("casual_coat")                                      # 超大码，本来就要这么宽
    w = closet.outfit(charms_deepseek=dict(st=charms_deepseek.Style()), trousers=dict(st=trousers.wear("#2B2F50", **CD.SHORTS)), hands=dict(mats=dict(tone=who_deepseek.TONE)))
    w.parts = [p for p in w.parts if p.name not in ("trousers_leg", "trousers_sock")]            # 腿和袜子跟鞋一起出
    for k in ("coat", "tail", "shoes", "hair", "bow"):
        q = closet.outfit(casual_deepseek=dict(st=CD.Style(k)))
        w.parts += q.parts
        w.mats.update(q.mats)
    gear.wear(w, CD.BAG, texdir=f"{closet._folder('casual_deepseek', {})}_bag")
    # 不用自动剔除：和校服一样，它会把连帽衫腋下当成看不见剪出洞来
    return Look("deepseek_casual", w.parts, w.mats, fingers=w.joints, sex="f", style=who_deepseek.FACE, shape=stage.WHO["deepseek"].shape, arms=27, cull=False)
