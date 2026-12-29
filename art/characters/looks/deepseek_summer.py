"""DeepSeek，夏季校服：白短袖衬衫、亮蓝领结、高腰藏青百褶裙、白短袜、乐福鞋；鲸鱼外套脱下来系在腰上，袖子在身前打结，帽子和鲸鳍垂在身后。
头发全散下来，鳍耳露在外面。"""
from dataclasses import replace

import blouse
import casual_deepseek as CD
import charms_deepseek
import closet
import shoes
import stage
import tied_deepseek
import whale
import who_deepseek
from battle_deepseek_tool import slim
from deepseek import SKIRT
from person import Look

SHIRT = replace(who_deepseek.SHIRT, sleeve="short", puff=blouse.SHORT, under=.35, shoulder=.7, ease=.8, pouch=.7)
SOCKS = replace(who_deepseek.SOCKS, sock=.235, band=.018, main="#F7F7FD", dark="#E2E2F0", deep="#C2C3DC", sheer="#FBEEEC", glint="#FFFFFF", sock_shade="#D3D4EA", sock_ink="#666A8C")

# 春秋那身的体型是给大外套配的，肩和胸都宽；脱了外套照夏季三视图收窄
THIN = replace(stage.WHO["deepseek"].shape, shoulder=.80, chest=(.80, .90), waist=(.80, .88), hips=(.92, .95), limb=(.80, .95), arm=.92, high=.6)


def make():
    w = closet.outfit(charms_deepseek=dict(st=charms_deepseek.Style()), casual_deepseek=dict(st=CD.Style("hair_down")), whale=dict(st=whale.Style(wear=("tail",))),
                      skirt=dict(st=SKIRT), who_deepseek=dict(st=(SHIRT, SOCKS)), tied_deepseek=dict(st=tied_deepseek.Style(SKIRT)), hands=dict(mats=dict(tone=who_deepseek.TONE)),
                      shoes=dict(mats=dict(colors=dict(loafer=shoes.Leather(base="#66474A", dark="#38232A", light="#8A6869")))))
    w.parts = [slim(p, .7) if p.name == "blouse_bow" else p for p in w.parts]
    return Look("deepseek_summer", w.parts, w.mats, fingers=w.joints, sex="f", style=who_deepseek.FACE, shape=THIN, arms=25,
                ride=(("tied_coat", "skirt", 1.30, 1.28),), solid=("tied_coat",), cull=False)
