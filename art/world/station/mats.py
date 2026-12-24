# -*- coding: utf-8 -*-
"""材质表和贴图取样对象。"""
from kit import Rect, Tile, Trim

SH = '#BDB4DA'                                      # 白墙的背光色：偏冷偏紫
MATS = {
    'M_Paint':   dict(kind='opaque', color='#FFFFFF', shade=SH, tex='paint.png', night=0),
    'M_Wall':    dict(kind='opaque', color='#FFFFFF', shade=SH, tex='wall.png', night=0),
    'M_Print':   dict(kind='opaque', color='#FFFFFF', shade='#CCC4E0', tex='print.png', night=.25),
    'M_PrintB':  dict(kind='opaque', color='#FFFFFF', shade='#D3CCE6', tex='print2.png', night=.45),
    'M_Mirror':  dict(kind='opaque', color='#FFFFFF', shade='#DAD8F2', tex='mirror.png', night=.1),
    'M_Paving':  dict(kind='ground', color='#FFFFFF', shade='#ADA5CE', tex='paving.png', night=0),
    'M_Floor':   dict(kind='ground', color='#FFFFFF', shade='#B6ACD0', tex='floor.png', night=0),
    'M_Asphalt': dict(kind='ground', color='#FFFFFF', shade='#A9A5D2', tex='asphalt.png', night=0),
    'M_Gravel':  dict(kind='ground', color='#FFFFFF', shade='#AAA3CC', tex='gravel.png', night=0),
    'M_Lawn':    dict(kind='ground', color='#FFFFFF', shade='#93A9D2', tex='lawn.png', night=0),
    'M_Trim':    dict(kind='ground', color='#FFFFFF', shade='#ADA5CE', tex='trim.png', night=0),
    'M_Leaf':    dict(kind='cutout', color='#FFFFFF', shade='#93A6D6', tex='leaf.png', night=0),
    'M_Glass':   dict(kind='glass', color='#CBE7F7', shade='#A9BCE6', tex='glass.png', night=0, alpha=.26),
    'M_Jet':     dict(kind='glass', color='#F2FBFF', shade='#C6D6F4', tex='glass.png', night=.2, alpha=.62),
    'M_Water':   dict(kind='water', color='#FFFFFF', shade='#A8B8E6', tex='water.png', night=.1),
    'M_Window':  dict(kind='window', color='#FFFFFF', shade='#B7B8E6', tex='window.png', night=1.4),
    'M_Sign':    dict(kind='sign', color='#FFFFFF', shade='#C2BBDC', tex='sign.png', night=1.3),
    'M_Shop':    dict(kind='sign', color='#FFFFFF', shade='#C2BBDC', tex='shop.png', night=1.3),
    'M_Lamp':    dict(kind='lamp', color='#FFF6DE', shade='#EFE2D8', tex='', night=2.4),
}


class D(dict):
    def __getattr__(s, k): return s[k]


class Mats:
    def __init__(s, cells):
        def rects(key, mat, pal=False): return {n: Rect(mat, *c, palette=pal) for n, c in cells[key].items()}
        s.P = D(rects('P', 'M_Paint', True))
        s.T = D({n: Trim('M_Wall', *c) for n, c in cells['T'].items()})
        s.G = D({n: Trim('M_Trim', *c) for n, c in cells['G'].items()})
        s.W = D(rects('W', 'M_Window'))
        s.S = D(rects('S', 'M_Sign') | rects('H', 'M_Shop') | rects('R', 'M_Print') | rects('Q', 'M_PrintB'))
        s.L = D(rects('L', 'M_Leaf'))
        s.paving, s.floor, s.asphalt, s.gravel, s.lawn = Tile('M_Paving', 4.8), Tile('M_Floor', 3.6), Tile('M_Asphalt', 5.), Tile('M_Gravel', 1.9), Tile('M_Lawn', 3.6)
        s.glass, s.jet, s.water, s.lamp = Tile('M_Glass', 3.), Tile('M_Jet', 1.), Tile('M_Water', 3.4), Tile('M_Lamp', 1.)
