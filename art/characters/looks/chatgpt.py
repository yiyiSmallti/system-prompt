"""ChatGPT，春秋校服：白衬衫配一对分体长袖和黑袖章、水蓝领结、高腰藏灰百褶裙、过膝袜、乐福鞋；白紫长卷发，龙角、尖耳、半收的小翼和拖地长尾。"""
import blouse
import closet
import dragon
import legs
import skirt
import stage
import who_chatgpt
from person import Look

# 裙腰跟着衬衫抬高 7 厘米；后摆要给尾巴根留出地方，再窄会被顶穿
SKIRT = skirt.Style(waist=(1.090, 1.124), hem=.779, shorts_hem=.797, hem_r=(.212, .182), hem_y=.010, thigh_z=(.945, .786),
                    lines=((.0330, .0400),), line="#8FC2F0", main="#3E4052", light="#4A4C60", dark="#2F3042", deep="#20212E", edge="#63667E")
SOCKS = legs.Style(top=.812, sock=.727, hem_shadow=.759, main="#5A4C50", dark="#453A40", deep="#342B33", sheer="#8A7375", glint="#A8979A", skin=who_chatgpt.FACE.skin, skin_shade=who_chatgpt.FACE.skin_shade)


def make():
    w = closet.outfit(cut_chatgpt={}, dragon=dict(build=dict(face=who_chatgpt.FACE)), charms_chatgpt={}, hands=who_chatgpt.HANDS,
                      blouse=dict(st=blouse.WEAR["chatgpt"]), skirt=dict(st=SKIRT), legs=dict(st=SOCKS), shoes={})
    return Look("chatgpt", w.parts, w.mats, fingers=w.joints, arms=24, sex="f", style=who_chatgpt.FACE, shape=stage.WHO["chatgpt"].shape)
