"""ChatGPT，周末便服：白色无袖连衣裙到膝盖，淡紫长开衫穿在肩上，腰上银链流苏，白色绑带低跟鞋；角、尖耳、小翼、长尾照旧。"""
import casual_chatgpt as CC
import chatgpt                                                                # noqa: F401  脸的描边加粗、剪藏面的补丁写在校服那身里
import stage
import who_chatgpt
from person import Look


def make():
    w = CC.dressed()
    pins = tuple((s["parent"], s["points"][0]) for p in w.parts if p.name == "casual_tassel" for s in p.springs)      # 开衫的四个角跟流苏挂在同一根骨头上
    return Look("chatgpt_casual", w.parts, w.mats, fingers=w.joints, arms=24, sex="f", style=who_chatgpt.FACE, shape=stage.WHO["chatgpt"].shape,
                ride=(("cardigan", "skirts", .96, .80, True, pins),), tuck=(("blouse", "cardigan", 1.10),),
                solid=("dragon_tail", "dragon_spikes"))                   # 尾巴上半截站着时藏在裙子里，坐下、跑起来要露出来
