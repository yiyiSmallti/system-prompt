"""DeepSeek，潜空间战斗装：女仆式的藏青短斗篷、束腰、泡泡袖、白围裙和层叠裙，白手套、过膝白袜、扣带长靴；
不戴帽子，头箍和脑后的白蝴蝶结，颜色更亮的蓝色长卷发，鲸尾变成半透明的星空。"""
from dataclasses import replace

import battle_deepseek
import charms_deepseek
import closet
import stage
import who_deepseek
from person import Look


def make():
    charms = replace(charms_deepseek.Style(), bow="#299EFD")                          # 这一身的蝴蝶结更蓝
    w = closet.outfit(cut_deepseek_battle={}, charms_deepseek=dict(st=charms), battle_deepseek={}, battle_deepseek_tail={},
                      hands=dict(mats=dict(tone=who_deepseek.TONE)))
    # 剪掉看不见的面会误删斗篷底下露出来的薄金边，这一身的里层在部件里已经裁好了
    return Look("deepseek_battle", battle_deepseek.bare(w.parts), w.mats, fingers=w.joints, sex="f", style=who_deepseek.FACE,
                shape=stage.WHO["deepseek_battle"].shape, arms=31, cull=False)
