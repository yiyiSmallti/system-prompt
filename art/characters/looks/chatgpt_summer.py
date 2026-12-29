"""ChatGPT，夏季校服：白短袖衬衫，左袖照戴黑袖章，水蓝领结，高腰藏灰百褶裙，白过膝袜，乐福鞋；角、小翼、长尾照旧。"""
from dataclasses import replace

import blouse
import closet
import stage
import who_chatgpt
from chatgpt import LOAFERS, SHIRT, SKIRT, SLIM, SOCKS                        # 脸的描边、剪藏面的补丁也写在那边
from person import Look

SHORT = replace(SHIRT, sleeve="short", puff=blouse.SHORT, under=.35, shoulder=.8, armband_at=(17.6, 25.0))
WHITE = replace(SOCKS, main="#F8F6FD", dark="#E4E0F2", deep="#C6C0DE", sheer="#FBEFF0", glint="#FFFFFF", sock_shade="#D6D0EA", sock_ink="#6C648A")


def make():
    w = closet.outfit(cut_chatgpt={}, dragon=dict(build=dict(face=who_chatgpt.FACE)), charms_chatgpt={}, hands=who_chatgpt.HANDS,
                      blouse=dict(st=SHORT, build=dict(b=SLIM), mats=dict(b=SLIM)), skirt=dict(st=SKIRT, build=dict(b=SLIM)), legs=dict(st=WHITE), shoes=dict(mats=dict(colors={"loafer": LOAFERS})))
    return Look("chatgpt_summer", w.parts, w.mats, fingers=w.joints, arms=24, sex="f", style=who_chatgpt.FACE, shape=stage.WHO["chatgpt"].shape)
