"""女主角，夏季校服：白短袖衬衫、水蓝领结、藏青百褶裙、白中筒袜、乐福鞋；头发、脸、裙子照春秋那身。"""
from dataclasses import replace

import blouse
import closet
import legs
import stage
import who_player_female as WHO
from person import Look
from player_female import PLEATS

SHIRT = replace(blouse.WEAR["student_summer_f"], with_badge=False, bow="#AECDF6", bow_deep="#90B6F4")      # 徽章用和发夹一套的那枚
LONG = replace(PLEATS, hem=.738, shorts_hem=.762, hem_r=(.196, .163))                                       # 没有开衫的下摆盖着，裙子放长三厘米
SOCKS = legs.Style(sock=.345, band=.018, main="#F7F6FB", dark="#E2E0EE", deep="#C3C0D8", sheer="#FBEDEA", glint="#FFFFFF", hem_shadow=.718, sock_shade="#D5D3E6", sock_ink="#6E6A86", rib=.6, **WHO.SKIN)


def make():
    w = closet.outfit(cut_player_female={}, wear_player_female={}, who_player_female=dict(st=WHO.IRIS), hands=WHO.HANDS, blouse=dict(st=SHIRT), skirt=dict(st=LONG), who_claude=dict(st=SOCKS), shoes={})
    return Look("player_female_summer", WHO.mended(w.parts), w.mats, fingers=w.joints, style=WHO.FACE, shape=stage.WHO["player_female"].shape, arms=20)
