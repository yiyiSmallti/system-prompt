"""男学生和年轻男性的发型。

    closet.outfit(cuts_boys=dict(st=cuts_boys.WEAR["band_bass"]), ...)
    WEAR = {人物 id: Style}；COLORS = {路人 id: 几种发色}，第一种就是 WEAR 里那身

前半是五个学生和班主任：band_bass band_guitar club_ai_head crowd_boy_a crowd_boy_b teacher_homeroom。手绘发片，剪发台、贴图、装配都在 cuts_girl.py，这里只有各人怎么剪；部件 hair、hair_ahoge，材质键 hair_drawn。
后半是另外六个人：gardener librarian boutique_staff crowd_office_m crowd_casual_m crowd_staff_m。还是老的实心发束（发束怎么长、怎么画沿用 hair.py），原样没动，轮到他们再换；
部件 hair_cap、hair、hair_ahoge、hair_wisp，材质键 hair。
"""
import functools
import math
import os
from dataclasses import dataclass, field, replace
from types import SimpleNamespace

import numpy as np

import cuts_girl as G
import hair
import head as H
import mesh
from cuts_girl import hooks, shag, skirting, spikes
from hair import Lock, smooth, unit
from parts import Mat

CHIN = hair.CHIN
# 蓬松短发的外壳，每行是 高度、前深、半宽、后深、最宽处的深度；太阳穴上面最宽，往下贴着后颈收
FULL = np.array([
    [-6.0, 4.6, 4.6, -6.9, -2.4], [-4.0, 4.8, 4.7, -7.0, -2.4], [-2.0, 5.2, 4.8, -7.1, -2.4], [0.0, 5.8, 5.1, -7.4, -2.4], [2.0, 6.6, 5.8, -7.9, -2.3],
    [4.0, 7.5, 6.9, -8.8, -2.1], [6.0, 8.5, 8.2, -9.9, -1.9], [8.0, 9.4, 9.2, -10.9, -1.7], [10.0, 10.0, 9.85, -11.6, -1.5], [12.0, 10.3, 10.15, -12.0, -1.3],
    [14.0, 10.35, 10.1, -12.0, -1.1], [16.0, 10.0, 9.7, -11.6, -.9], [17.8, 9.3, 9.0, -10.9, -.7], [19.4, 8.25, 8.0, -9.8, -.4], [20.7, 7.0, 6.75, -8.4, 0.0],
    [21.7, 5.7, 5.35, -6.7, .4], [22.4, 4.4, 3.9, -4.6, .8], [22.85, 3.2, 2.4, -2.2, 1.2], [23.1, 2.3, 1.1, .1, 1.45], [23.18, 1.6, 0.0, 1.6, 1.6]])
EARS = ((0, 15.8), (30, 15.4), (48, 13.8), (62, 11.2), (74, 9.8), (90, 10.0), (102, 8.0), (118, 4.4), (145, 3.2), (180, 3.0))      # 短发露耳朵：底帽下沿绕着耳朵走


# ---- 手绘发片的六个人 -----------------------------------------------------------------------------------
def neat(c):
    """路人甲：清爽短发，刘海在眉毛上面，耳朵露出来，后颈收得干净。"""
    c.base(low=12)
    for p, a, b, z in (("tuft9", 108, 152, 1.0), ("tuft6", 144, 184, .2), ("tuft9", 176, 216, .2), ("tuft6", 208, 252, 1.0)):
        c.fall(p, a, b, z, top=9.5, lift=-.3, flip=(2.5, 12), name="nape", rows=9, near=.25)
    for p, a, b, z in (("crown7", 58, 104, (9.4, 8.6)), ("crown5", 98, 144, (7.4, 5.8)), ("crown6", 138, 184, 5.0), ("crown7", 178, 222, 5.0), ("crown5", 216, 262, (5.8, 7.4)), ("crown6", 256, 302, (8.6, 9.4))):
        c.fall(p, a, b, z, lift=.05, flip=(3.0, 24), ring=16.8, rows=15, wide=8, cup=.09)
    c.bangs((("bang9", (-7.4, -3.0), (-8.2, -4.4), (9.8, 10.4)), ("bang3", (2.2, 7.4), (3.6, 8.2), (10.4, 9.6)), ("bang1", (-4.2, 1.2), (-4.8, .8), (9.8, 10.0), .1), ("fringe3", (-.2, 3.8), (.4, 5.0), (10.2, 9.8), .2)), top=18.4, rows=13)
    for s, p in ((1, "tuft7"), (-1, "tuft7")):
        c.temple(s, p, 6.2, (7.4, 7.1, 7.0, 7.1), (8.6, 8.4, 8.0, 7.6), (3.2, 1.2), 12.0, -.1, rows=7, cols=3)


GREY = ("#4A4547", "#6E696C", "#8B868A", "#9D999D", "#B2AFB2", "#C6C4C6", "#E2E1E2")      # 鬓角的灰丝


def parted(c):
    """秦老师：侧分，大半往右边梳过去，梢落在镜框上沿；左边一小半往后别，露出额头；两鬓各一片灰。"""
    c.base(low=12, front=18.6)
    for p, a, b, z in (("tuft9", 108, 152, 1.0), ("tuft6", 144, 184, .2), ("tuft9", 176, 216, .2), ("tuft6", 208, 252, 1.0)):
        c.fall(p, a, b, z, top=9.5, lift=-.3, flip=(2.5, 12), name="nape", rows=9, near=.25)
    for s in (1, -1):                                                                    # 鬓角往耳朵后面梳过去的灰
        for i, (p, a, b, z, l) in enumerate((("crown6", 132, 76, 8.0, .15), ("bob5", 126, 88, 8.6, .4))):
            u, v = sorted((180 - s * a, 180 - s * b))
            c.fall(p, u, v, z, top=15.0, lift=l, flip=(2.0, 14), lean=s * 8, name="grey", rows=9, key=f"grey{i + 1}", ramp=GREY)
    for p, a, b, z in (("crown7", 58, 104, (12.8, 10.6)), ("crown5", 98, 144, (7.4, 5.8)), ("crown6", 138, 184, 5.0), ("crown7", 178, 222, 5.0), ("crown5", 216, 262, (5.8, 7.4)), ("crown6", 256, 302, (10.6, 12.8))):
        c.fall(p, a, b, z, lift=.3, flip=(3.4, 34), ring=16.8, rows=15, wide=8, cup=.09)
    for s in (1, -1):
        c.temple(s, "tuft7", 7.4, (7.4, 7.1, 7.0, 7.1), (8.8, 8.7, 8.3, 7.8), (3.2, 1.2), 13.4, .1, rows=7, cols=3, key="grey", ramp=GREY)
    c.over("bang6", ((1.0, 20.0), (1.4, 18.0), (3.4, 15.4), (7.0, 9.8)), ((5.6, 19.2), (7.8, 16.2), (9.2, 13.2), (9.7, 9.0)), lift=.45, ring=16.8, rows=14)
    c.over("bang2", ((-6.4, 19.0), (-8.6, 15.4), (-9.4, 12.0), (-8.8, 8.2)), ((-1.4, 20.2), (-2.6, 17.4), (-4.8, 14.0), (-6.8, 9.8)), lift=.2, ring=16.8, rows=15)
    c.over("bang9", ((-3.6, 20.0), (-5.8, 17.0), (-7.4, 13.6), (-7.8, 9.0)), ((1.6, 20.2), (.8, 17.8), (-1.4, 14.6), (-4.2, 10.0)), lift=.4, ring=16.8, rows=15)
    c.over("bang1", ((-1.2, 20.2), (-1.8, 17.8), (-3.4, 14.8), (-5.0, 10.8)), ((2.4, 20.2), (2.7, 18.2), (1.9, 15.6), (-1.4, 11.4)), lift=.75, ring=16.8, rows=14)
    shag(c, (("tuft2", 52, 32, 11.0, None, .15, 3.0, 40), ("tuft3", 308, 32, 11.0, None, .15, 3.0, 40), ("tuft3", 112, 30, 7.6, 17.0, .7, 4.0, 66), ("tuft2", 248, 30, 7.6, 17.0, .7, 4.0, 66), ("fringe3", 160, 30, 11.0, 18.0, .7, 4.0, 50), ("tuft5", 205, 30, 10.4, 18.0, .7, 4.0, 50)), ring=16.8, rows=13)
    spikes(c, ((84, 12.4, 11.0, 2.2, 8), (276, 12.4, 11.0, 2.2, -8)), 1.8)


def curtain(c):
    """路人乙：中分，两边垂到眼角外面，盖住半只耳朵，后颈收住。"""
    c.base(front=16.4)
    for p, a, b, z in (("bob2", 106, 150, -.4), ("bob5", 142, 184, -1.2), ("bob2", 176, 218, -1.2), ("bob5", 210, 254, -.4)):
        c.fall(p, a, b, z, top=9.0, lift=-.3, flip=(3.0, 14), name="nape", rows=10, near=.25)
    for p, a, b, z in (("crown6", 60, 106, 6.4), ("crown5", 100, 146, 4.4), ("crown6", 138, 184, 3.4), ("crown5", 178, 222, 3.4), ("crown6", 214, 260, 4.4), ("crown5", 254, 300, 6.4)):
        c.fall(p, a, b, z, lift=.05, flip=(3.5, 20), ring=16.8, rows=16, wide=8, cup=.09)
    c.over("bang9", ((-3.0, 19.8), (-4.2, 16.4), (-5.4, 12.6), (-6.4, 7.0)), ((.0, 19.8), (.0, 16.8), (-1.6, 13.6), (-3.8, 9.8)), lift=.1, ring=16.8, rows=12, cols=3)
    c.over("bang6", ((.0, 19.8), (.0, 16.8), (1.4, 13.6), (3.4, 9.6)), ((2.6, 19.8), (3.8, 16.4), (5.0, 12.6), (6.2, 6.8)), lift=.1, ring=16.8, rows=12, cols=3)
    c.over("bang2", ((-6.4, 19.0), (-8.6, 15.0), (-9.4, 11.0), (-8.4, 5.2)), ((-.5, 20.4), (-1.0, 17.0), (-3.0, 13.4), (-6.2, 8.8)), lift=.3, ring=16.8, rows=15)
    c.over("bang3", ((-.7, 20.4), (.2, 17.0), (2.2, 13.4), (5.6, 8.8)), ((6.0, 19.0), (8.4, 15.0), (9.4, 11.0), (8.4, 5.2)), lift=.3, ring=16.8, rows=15)
    for s, p in ((1, "tuft7"), (-1, "tuft7")):
        c.temple(s, p, 5.4, (7.6, 7.2, 7.0, 7.1), (9.0, 8.8, 8.4, 7.8), (3.6, 1.2), 12.0, -.1, rows=7, cols=3)


def heavy(c):
    """江渡：长刘海快盖住眼睛，碎发一层层支着盖住半只耳朵，后颈贴着脖子一排尖。"""
    c.base()
    for p, a, b, z in (("tuft9", 100, 152, -1.6), ("bob5", 140, 220, -3.6), ("tuft9", 208, 260, -1.6)):
        c.fall(p, a, b, z, top=8.5, lift=-.25, flip=(3.5, 30), name="nape", rows=11, cols=5 if b - a < 60 else 8, near=.3)
    for p, a, b, z, d in (("crown7", 58, 104, 6.0, 84), ("crown6", 98, 146, 3.8, 66), ("crown5", 138, 186, 2.8, 40), ("crown6", 178, 224, 3.2, 40), ("crown7", 214, 262, 4.0, 66), ("crown5", 254, 302, 6.0, 84)):
        c.fall(p, a, b, z, lift=.1, flip=(4.5, d, .9), ring=16.8, rows=17, wide=14, cup=.10)
    shag(c, (("tuft8", 72, 28, 10.4, None, .5, 4.5, 92), ("tuft3", 102, 32, 8.2, None, .45, 4.5, 80), ("tuft6", 150, 38, 6.4, None, .45, 4.5, 56), ("tuft6", 206, 38, 6.8, None, .5, 4.5, 54), ("tuft2", 256, 32, 7.8, None, .45, 4.5, 80), ("tuft4", 288, 28, 10.0, None, .5, 4.5, 92)), ring=16.8, rows=15)
    spikes(c, ((72, 9.4, 7.8, 3.0, 8), (88, 5.8, 4.2, 2.8, 8), (116, 2.6, .6, 2.4, 8), (290, 9.8, 8.2, 3.0, -8), (272, 6.0, 4.4, 2.8, -8), (244, 2.4, .4, 2.4, -8), (156, 7.2, 5.2, 2.2, 6), (190, 4.8, 2.6, 2.4, -6), (170, 11.4, 9.6, 1.8, 6)), 2.0)
    c.bangs((("bang2", (-8.0, -3.2), (-8.8, -4.0), (7.2, 7.2)), ("bang3", (2.4, 8.0), (3.4, 8.8), (7.2, 7.2)), ("bang1", (-4.8, .8), (-4.9, .9), (5.4, 5.6), .1), ("bang5", (-.8, 4.0), (-.6, 4.6), (5.4, 5.2), .2)), rows=15)
    c.temple(1, "tuft1", 3.2, (6.0, 6.7, 6.8, 7.0), (9.6, 9.6, 9.0, 8.2), ((8.4, 6.9, 5.8, 5.8), 1.0)), c.temple(-1, "tuft6", 3.2, (6.0, 6.7, 6.8, 7.0), (9.6, 9.6, 9.0, 8.2), ((8.4, 6.9, 5.8, 5.8), 1.0))
    c.loop(((-.2, .4, 23.0), (-.2, .6, 25.0), (.8, 1.6, 26.8), (3.0, 3.0, 27.2), (5.0, 4.2, 25.8)), .7)
    skirting(c, (90, 145, 215, 270), 6, -2, 2, 6.0)


def bowed(c, p, q, lift, bow):
    """外壳上从 p 到 q 的一条线，中间往旁边弓出去 bow 厘米。"""
    P = c.arc(p, q, lift)
    side = np.cross(c.sh.sd(P)[1], np.gradient(P, axis=0))
    return P + side / np.maximum(np.linalg.norm(side, axis=1, keepdims=True), 1e-6) * (bow * np.sin(np.linspace(0, math.pi, len(P))))[:, None]


def half_up(c):
    """罗叙：蓬松带弯的中长发，两边一层层支着，头顶往后全拢到后脑勺一个小揪上；耳边、脖子边都有碎的。"""
    c.base()
    for p, a, b, z in (("tuft9", 100, 152, -2.2), ("bob5", 140, 220, -4.2), ("tuft9", 208, 260, -2.0)):
        c.fall(p, a, b, z, top=8.5, lift=-.2, flip=(4.0, 40, 1.0), name="nape", rows=12, cols=5 if b - a < 60 else 8, near=.3)
    T = c.sh.back(0, 10.6)
    Q = [c.sh.at(138, 4.4), c.sh.at(122, 12.0), c.sh.top(6.4, -2.4), c.sh.top(0, 1.4), c.sh.top(-6.4, -2.4), c.sh.at(238, 12.0), c.sh.at(222, 4.4)]
    for i, (a, b) in enumerate(zip(Q, Q[1:])):
        m = c.rein(f"crown{i % 4 + 1}", T, b, a, lift=.12 + .16 * (i % 2), rows=12, cols=6, over=.7, hug=0, cup=.16, root=.34)
        m["xv"] = np.stack([.5 + (m["xv"][:, 0] - .5) * .5, m["xv"][:, 1]], -1)            # 只取画中间一半宽：发丝全收到一点上，照原样贴会密得像唱片
    for p, a, b, z, d in (("crown7", 58, 104, 4.6, 100), ("crown6", 92, 134, 3.0, 84), ("crown6", 226, 268, 3.2, 84), ("crown5", 256, 302, 4.8, 100)):
        c.fall(p, a, b, z, lift=.3, flip=(5.0, d, .8), ring=16.8, rows=18, wide=14, cup=.12)
    for i, (q, bow, w) in enumerate(((c.sh.at(126, 8.6), -1.3, 3.2), (c.sh.at(234, 8.6), 1.3, 3.2), (c.sh.at(122, 13.0), -1.6, 3.4), (c.sh.at(238, 13.0), 1.6, 3.4), (c.sh.top(6.2, -2.8), -1.5, 3.6), (c.sh.top(-6.2, -2.8), 1.5, 3.6),
                                     (c.sh.top(2.6, -1.0), -.9, 3.6), (c.sh.top(-2.4, -1.0), .9, 3.6))):      # 弯着拢进小揪的大绺，压在贴头皮那层上面
        c.lock(("sleek1", "sleek4")[i % 2], bowed(c, q, T, .30 + .10 * (i % 3), bow), w, "wrap", rows=12, cols=4, cup=.24, near=.2)
    for i, (p, a, z, r, w) in enumerate((("tuft2", 140, -.8, 2.4, 3.6), ("tuft3", 220, -1.0, 2.4, 3.6), ("tuft6", 157, -2.6, 1.8, 3.8), ("tuft1", 203, -2.4, 1.8, 3.8), ("tuft8", 180, -3.4, 1.2, 4.0))):      # 小揪底下垂着的一层，梢往外翘
        P = bowed(c, T + [0, 0, -1.0], c.sh.at(a, 2.4), .35 + .12 * (i % 2), 0)
        c.lock(p, np.concatenate([P[::4], [c.sh.at(a, z + 1.6, .5), c.sh.at(a + (a - 180) * .06, z, r)]]), w, "hang", rows=14, cols=4, cup=.20, near=.3)
    c.bun(T + [0, -1.7, .2], 2.8, "perm4")
    c.loop([T + [.3, -1.8, 2.0], T + [.5, -2.6, 3.9], T + [-.5, -2.9, 4.3], T + [-.9, -2.5, 3.0]], .9, rows=8)      # 揪上翘着的一小圈、底下漏出来的两小绺
    for s in (1, -1):
        c.loop([T + [s * .6, -2.6, -1.8], T + [s * 1.1, -3.2, -3.4], T + [s * 1.9, -3.0, -5.2]], 1.1, rows=6)
    shag(c, (("tuft2", 54, 30, 9.0, None, .3, 3.0, 40), ("tuft3", 306, 30, 9.0, None, .3, 3.0, 40)), ring=16.8, rows=15)          # 额角，刘海和鬓发之间不露皮肤
    shag(c, (("tuft8", 70, 28, 9.4, None, .5, 5.0, 100), ("tuft3", 100, 30, 7.0, None, .55, 5.0, 86), ("tuft2", 262, 30, 6.6, None, .55, 5.0, 86), ("tuft4", 292, 28, 9.0, None, .5, 5.0, 100)), ring=16.8, rows=16)
    spikes(c, ((66, 15.4, 14.0, 2.4, 10), (76, 10.4, 8.6, 3.0, 10), (90, 6.4, 5.0, 3.2, 12), (106, 2.8, 1.0, 3.0, 10), (122, .4, -1.6, 2.4, 8), (238, .2, -1.8, 2.4, -8), (256, 2.4, .8, 3.0, -10), (272, 6.8, 5.6, 3.2, -12), (284, 10.8, 9.2, 3.0, -10), (296, 15.0, 13.4, 2.4, -10)), 1.8)
    c.bangs((("bang9", (-8.0, -3.2), (-9.0, -5.0), (8.2, 8.2)), ("bang3", (2.4, 8.0), (4.4, 9.0), (8.2, 7.8)), ("bang2", (-5.4, -.4), (-6.2, -1.0), (6.6, 7.4), .15), ("bang1", (-2.4, 1.6), (-2.2, 1.0), (6.8, 7.2), .45), ("bang6", (.6, 5.4), (1.4, 6.8), (7.6, 6.4), .3)), rows=15, lift=.5, cup=.14)
    c.temple(1, "fringe7", 1.8, (6.8, 6.7, 6.7, 7.4), (9.4, 9.4, 9.2, 9.2), (5.8, 1.0)), c.temple(-1, "bang7", 1.8, (6.8, 6.7, 6.7, 7.4), (9.4, 9.4, 9.2, 9.2), (5.8, 1.0))
    c.loop(((-.2, .6, 23.2), (-.4, 1.2, 25.2), (.8, 2.6, 27.0), (3.0, 4.4, 27.0), (4.6, 5.6, 25.4)), .75)
    c.loop(((2.6, -.6, 22.6), (4.6, -.8, 24.2), (6.8, -.6, 23.6)), .8, rows=8)
    skirting(c, (90, 145, 215, 270), 6, -2.5, 2, 6.0)


def tangle(c):
    """程一行：一头乱卷，像机箱后面那捆线。大弯的发片错开压三层，外面一圈带钩的小卷，后颈一排短尖。"""
    c.base(low=11.0)
    for p, a, b, z in (("tuft9", 100, 152, -1.4), ("bob5", 140, 220, -2.8), ("tuft9", 208, 260, -1.2)):
        c.fall(p, a, b, z, top=8.0, lift=-.2, flip=(3.0, 36, 1.0), name="nape", rows=10, cols=5 if b - a < 60 else 8, near=.3)
    for a, z, d in ((80, 4.6, 90), (130, 2.8, 70), (181, 1.9, 44), (232, 2.8, 70), (277, 4.8, 90)):
        c.fall("perm6", a - 29, a + 29, z, top=16.0, lift=.05, flip=(4.0, d, .9), rows=14, cols=4, cup=.14)
    for a, z, d in ((57, 10.0, 96), (99, 8.6, 88), (142, 7.4, 66), (182, 8.4, 54), (222, 7.2, 66), (263, 8.8, 88), (304, 10.2, 96)):
        c.fall("perm6", a - 25, a + 25, z, lift=.45, flip=(4.5, d, .9), rows=16, cols=4, cup=.16)
    for i, (p, a, z) in enumerate((("fringe3", 54, 12.8), ("tuft5", 98, 14.0), ("fringe2", 138, 13.4), ("tuft4", 178, 14.2), ("fringe3", 218, 13.2), ("tuft5", 258, 14.0), ("fringe2", 306, 12.8))):      # 从发旋出来的一层，梢往旁边歪
        c.fall(p, a - 22, a + 22, z, lift=.9, flip=(4.4, 96, .9), lean=14 * (-1) ** i, rows=13, cols=4, cup=.22, name="curl")
    hooks(c, ((60, 17.8, 2.6, 1, 8), (74, 13.4, 3.0, -1, 8), (82, 9.6, 3.0, 1, 8), (94, 5.6, 2.8, -1, 8), (112, 15.8, 2.4, 1, 6), (120, 3.0, 2.4, 1, 6), (142, 11.4, 2.6, -1, 6), (176, 16.6, 2.2, 1, 6), (170, 7.4, 2.6, 1, 6), (196, 3.2, 2.2, -1, -6),
              (218, 12.2, 2.6, 1, -6), (240, 3.4, 2.4, 1, -6), (250, 16.0, 2.4, 1, -6), (266, 5.8, 2.8, -1, -8), (278, 10.0, 3.0, 1, -8), (288, 13.8, 3.0, -1, -8), (300, 18.0, 2.6, 1, -8)))
    shag(c, (("tuft2", 54, 30, 9.6, None, .2, 3.0, 40), ("tuft3", 306, 30, 9.6, None, .2, 3.0, 40)), ring=16.8, rows=15)          # 额角，刘海和卷发之间不露皮肤
    c.bangs((("fringe3", (-8.2, -3.4), (-9.0, -4.6), (6.4, 7.2)), ("fringe4", (3.0, 8.2), (4.4, 9.0), (6.8, 5.6)), ("bang5", (-5.4, -.6), (-6.0, -.4), (8.6, 8.2), .25), ("fringe7", (-2.2, 2.0), (-2.4, 1.6), (6.8, 7.2), .7), ("tuft5", (.6, 5.2), (.6, 5.6), (8.4, 8.2), .5), ("bang6", (-4.8, -1.4), (-5.0, -1.6), (8.4, 8.8), .9), ("bang5", (2.6, 6.0), (3.0, 6.8), (8.6, 8.2), .85)), rows=15, cup=.18, lift=.45)
    c.temple(1, "fringe7", 2.6, (6.0, 6.7, 6.8, 7.2), (9.2, 9.4, 9.2, 9.0), ((8.4, 6.9, 5.9, 5.9), 1.4)), c.temple(-1, "bang7", 2.6, (6.0, 6.7, 6.8, 7.2), (9.2, 9.4, 9.2, 9.0), ((8.4, 6.9, 5.9, 5.9), 1.4))
    c.loop(((-.2, .8, 23.0), (-1.6, 1.8, 25.0), (-1.0, 3.6, 27.4), (1.6, 5.0, 28.0), (3.4, 5.4, 26.2), (2.6, 5.2, 24.6)), .85)
    for q in (((-3.4, 1.0, 22.2), (-5.6, 1.8, 24.0), (-7.8, 2.2, 23.2)), ((3.6, -1.6, 22.2), (5.8, -2.6, 23.8), (8.0, -3.0, 22.8)), ((1.0, -5.4, 21.8), (1.4, -8.4, 23.4), (1.0, -10.8, 22.4))):
        c.loop(q, .9, rows=8)
    skirting(c, (90, 145, 215, 270), 6, -2, 2, 6.0)


_ROUND = tuple(map(tuple, FULL.tolist()))
DRAWN = {
    "band_bass": G.Style(heavy, ("#101514", "#1B2120", "#252B2A", "#2E3534", "#373E3C", "#444C49", "#57625E"), volume=1.0, shell=_ROUND, shade="#CBCBDC"),
    "band_guitar": G.Style(half_up, ("#2C1D1B", "#4A3533", "#594340", "#69504D", "#7A6059", "#8A6C62", "#9F8073"), volume=1.05, shell=_ROUND, shade="#CFC4DC"),
    "club_ai_head": G.Style(tangle, ("#1A201E", "#272D2B", "#343A38", "#474E4B", "#575F5B", "#656E6A", "#77817C"), volume=1.05, shell=_ROUND, shade="#CBCBDC"),
    "crowd_boy_a": G.Style(neat, G.NEUTRAL, G.BLACK, volume=.95, shell=_ROUND, hairline=EARS),
    "crowd_boy_b": G.Style(curtain, G.NEUTRAL, G.BROWN, volume=1.0, shell=_ROUND),
    "teacher_homeroom": G.Style(parted, ("#1E1716", "#352B28", "#443936", "#51453F", "#5F524B", "#71635A", "#8F8076"), volume=1.02, shell=_ROUND, hairline=((0, 18.2), (30, 17.0), *EARS[2:]), shade="#CFC6DA"),
}


# ---- 老的实心发束：另外六个人 ----------------------------------------------------------------------------
# 剪法全在 Cut 的参数里。Style 比 hair.Style 多三样：cut 是一个 Cut，grey 是鬓角那几束的颜色，fade 是推短的部分的颜色。
# Cut.front 选前面怎么梳：bangs 放下来（落点写在 Cut.bangs）、curtain 中分、sweep 偏分盖住一边脸、side 露额头的侧分、up 往上抓、buzz 寸头；后脑、两鬓、发尾、外翘、卷度共用一套写法，靠数字拉开差别。
# 头皮在同样高度的前深、半宽、后深（量自 hair.Skull）；外壳 = 头皮 + (FULL - 头皮) × 厚薄
BONE = np.array([[6, 7.4, 6.4, -7.6], [8, 7.6, 6.75, -9.36], [10, 7.93, 7.12, -9.97], [12, 8.13, 7.38, -9.96], [14, 7.86, 7.38, -9.45], [16, 6.97, 6.95, -8.2], [18, 5.36, 5.9, -6.37], [19.2, 4.0, 4.7, -5.2],
                 [20, 2.99, 3.77, -4.22], [20.35, 1.75, 0, 1.0]])
X = lambda *p: np.array(p, float)
ONE = ((1, 1, 1),)


def curl(pts, length, angle, out, power=1.25, n=6):
    """在控制点后面接一段卷起来的发尾，转过 angle 度。和 hair.curl 一样，只是能打成钩（180 度以上）。"""
    c = mesh.catmull(np.array(pts, float), 40)
    t, o = unit(c[-1] - c[-3]), unit(np.array(out, float))
    o = unit(o - t * (o @ t))
    q, res, N = c[-1].copy(), [], 60
    for i in range(1, N + 1):
        a = math.radians(angle) * ((i - .5) / N) ** power
        q = q + (t * math.cos(a) + o * math.sin(a)) * length / N
        if i % (N // n) == 0:
            res.append(q.copy())
    return list(pts) + res


def way(az, up=0.0):
    return (math.sin(math.radians(az)), math.cos(math.radians(az)), up)


def two(k, tips):
    """左右对称的束，右边把发尖次序和侧甩反过来。"""
    t = [tuple(q) + (0,) * (5 - len(q)) for q in tips]
    return t if k > 0 else [(q[0], q[1], q[2], -q[3], q[4]) for q in t[::-1]]


@dataclass
class Strand(Lock):
    on: object = None                    # 不贴头发外壳、贴在别的面上（发揪）
    tone: str = ""                       # "grey" 用 Style.grey 画，"low" 用 Style.fade 画


class Ball(hair.Field):
    """发揪那一团：发束绕着球走。"""

    def __init__(self, c, r):
        self.c, self.r = np.array(c, float), r

    def sd(self, q):
        v = np.asarray(q, float) - self.c
        l = np.linalg.norm(v, axis=-1)
        return l - self.r, v / np.maximum(l, 1e-6)[..., None]


@dataclass(frozen=True)
class Cut:
    front: str = "bangs"
    part: float = 0.0                    # 分缝在发际线上的位置（厘米，正是人物左侧）
    body: tuple = (1, 1, 1, 1)           # 两侧、前、后、头顶有多厚，1 是男主角那种蓬松
    bangs: tuple = ()                    # 每束：(根的方位, 半路方位, 尖的方位, 尖的高度, 宽, 离壳, 发尖式样 l r 3 1)
    under: tuple = ()                    # 刘海底下垫的：(方位, 尖的高度, 宽)
    temple: tuple = (6.3, 6.3)           # 右、左鬓角落到多高，None 是不留
    ear: tuple = (9.6, 9.6)              # 右、左耳朵上面那束停在多高；耳朵上沿在 8.9，低于 6 就盖住了
    crown: tuple = (9.2, .15, 58, 7.2, 5.5)      # 外层：停在多高、离壳、外翘角度、发尾长、每束宽
    crown_from: float = 92               # 外层从哪个方位开始，前面留给分缝的束
    mid: tuple = (6.0, 58, 6.0)          # 下层：停在多高、外翘角度、发尾长
    nape: tuple = (3.4, 42, 3.8)         # 后颈：同上
    over: tuple = (12, 1.0, 88)          # 搭在最外面往外翘的短束：几束、多大、角度
    wave: tuple = (0, 5)                 # 波浪：左右摆多少、一个波多长
    rings: int = 0                       # 头顶一圈圈的卷
    bun: bool = False
    ahoge: tuple = (0, 0)                # 大小两根呆毛的大小，0 不要
    wisps: int = 2
    seed: int = 1

    def __call__(self, sh):
        return Hairdo(self, sh).run()

    def table(self):
        t = FULL.copy()
        s, f, b, top = self.body
        z = t[:, 0]
        zs = np.where(z > 16, 16 + (z - 16) * 4.35 / 7.18, z)                      # 头皮上对应的高度
        bone = np.stack([np.interp(zs, BONE[:, 0], BONE[:, k]) for k in (1, 2, 3)], -1)
        k = smooth((z - 1) / 8)[:, None] * (np.array([f, s, b]) - 1)
        t[:, 1:4] += (t[:, 1:4] - bone) * k
        t[:, 0] = np.where(z > 16, zs + (z - zs) * top, z)
        t[-1, 1], t[-1, 2], t[-1, 3] = 1.6, 0, 1.6
        return t


class Hairdo:
    def __init__(self, c, sh):
        self.c, self.sh, self.out, self.g = c, sh, [], np.random.default_rng(c.seed)
        self.zt, self.m = float(sh._q[-1, 0]), 11 if c.front != "bangs" else 5 if c.rings else 9      # 头顶高度；外层每束分几段
        self.hump = .10 if c.front == "bangs" else -.06                               # 发旋那一圈先拱起来；有分缝的压平，不然头顶冒个尖
        self.F, self.K, self.S, self.A, self.T = sh.front, sh.back, sh.side, sh.at, sh.top

    def R(self, az, off=-.65):
        return self.sh.root(az, .22, off)

    def L(self, name, path, width, tips=ONE, wave=1.0, **k):
        a, lam = self.c.wave
        if a and wave and k.get("up") is None:
            path = self.sway(path, a * wave, lam)
        self.out.append(Strand(name, path, width, tips, **k))

    def sway(self, path, a, lam):
        C = mesh.catmull(np.array(path, float), 80)
        s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))])
        B = np.cross(unit(np.gradient(C, axis=0)), self.sh.sd(C)[1])
        u, p = s / s[-1], self.g.uniform(0, 2 * math.pi)
        C = C + B * (a * np.sin(2 * math.pi * s / lam + p) * smooth((s - 2) / 5) * (1 - .4 * u))[:, None]
        n = max(int(s[-1] / lam * 5), 8)
        return list(C[np.linspace(0, 79, n).round().astype(int)])

    def fall(self, a0, a1, z1, off=(.1, .2), root=-.65):
        """从发旋放射、贴着外壳落到 z1：方位由 a0 偏到 a1，离壳远近由 off[0] 到 off[1]。"""
        top = self.zt - .43
        z = [q for q in self.zt - np.array([.43, 1.7, 3.8, 6.4, 9.2, 12.0, 14.6, 16.8]) if q > z1 + 1.2] + [z1]
        t = [(top - q) / max(top - z1, 1e-6) for q in z]
        return [self.R(a0, root)] + [self.A(a0 + (a1 - a0) * u ** 1.4, q, off[0] + (off[1] - off[0]) * u + (self.hump if i == 0 else 0)) for i, (q, u) in enumerate(zip(z, t))]

    def jit(self, a):
        return float(self.g.uniform(-a, a))

    # ---- 前面 ----
    TIPS = {"l": ((1.2, .70, .89, -.55, .1), (1.9, 1, 1)), "r": ((1.9, 1, 1), (1.2, .72, .90, .55, .1)), "3": ((1.0, .66, .84, -.55, .1), (1.7, 1, 1), (1.1, .77, .93, .45, .1)), "1": ONE}

    def bangs(self):
        c, A = self.c, self.A
        for i, (a0, am, a1, z1, w, off, tp) in enumerate(c.bangs):
            z = [self.zt - .6, 20.4 - (23.18 - self.zt) * .7, 17.6, 14.8, 12.2]
            z = [q for q in z if q > z1 + 1.6] + [z1]
            u = [(z[0] - q) / (z[0] - z1) for q in z]
            pts = [self.R(a0)] + [A(np.interp(t, [0, .55, 1], [a0, am, a1]), q, off - (.25 if j == 0 else 0) - 1.15 * smooth((t - .55) / .45)) for j, (q, t) in enumerate(zip(z, u))]
            self.L("bang_%d" % i, pts, w, self.TIPS[tp], wave=.55, layer="bang", fan=11, prof=(1, 1, 1.03, .97, .74), tail=1.25, rows=(9, 6), cols=3 if w > 3 else 2)
        for i, (a, z1, w) in enumerate(c.under):                                      # 垫在底下的一层，大束之间不漏额头
            pts = [A(a, 17.6, -1.5), A(a, 15.2, -1.15), A(a * 1.02, 12.8, -1.15), A(a * 1.02, z1 + 1.4, -1.5), A(a, z1, -1.95)]
            self.L("bang_u%d" % i, pts, w, self.TIPS["lr"[i % 2]] if w > 2 else ONE, wave=.4, layer="bang", fan=0, thick=.15 if w > 1 else .08, ridge=.30, prof=(.8, 1, .95), taper=.42, tail=1.2, rows=(4, 6), cols=2)

    def curtain(self):
        """中分：分缝两边的束从根上拱起来再往两边落，发尾扫到颧骨。"""
        F, S, T, p = self.F, self.S, self.T, self.c.part
        lo = self.c.bangs[0] if self.c.bangs else 6.6                                 # 发尾高度
        for k, n in ((-1, "r"), (1, "l")):
            q = lambda x: p * .6 + k * x
            g = dict(layer="bang", fan=5, tail=1.25, rows=(12, 7))
            self.L("bang_in_" + n, [F(p + k * .15, 16.1, -1.0), F(q(.6), 18.0, .25), F(q(2.1), 19.0, .75), F(q(4.1), 18.0, .75), F(k * 5.7, 15.6, .45), X(k * 6.9, 7.9, 12.6), X(k * 7.1, 7.1, 12.6 + (lo - 12.6) * .42),
                                    X(k * 6.6, 6.7, 12.6 + (lo - 12.6) * .76), X(k * 5.7, 6.7, lo)], 4.2, two(k, ((1.5, 1, 1), (1.1, .70, .88, .5, .15))), prof=(1, 1.1, 1.05, 1, .85), **g)
            self.L("bang_mid_" + n, [T(p + k * .1, 6.6, -1.0), T(q(.7), 6.3, .35), T(q(2.2), 6.0, .75), F(q(4.6), 19.2, .75), F(k * 6.9, 16.2, .55), S(5.0, 13.2, .25, k), X(k * 8.35, 5.2, 13.2 + (lo - 13.5) * .38), X(k * 8.0, 4.9, 13.2 + (lo - 13.5) * .72),
                                     X(k * 7.2, 5.0, lo - .3)], 5.4, two(k, ((1.0, .60, .78, -.4, .1), (1.7, 1, 1), (1.0, .70, .88, .4, .1))), prof=(1, 1.05, 1, .95, .8), **{**g, "layer": "side"})
            self.L("bang_out_" + n, [T(p * .9 + k * .1, 4.6, -1.0), T(q(.8), 4.4, .3), T(q(2.7), 3.8, .6), S(3.6, 19.0, .5, k), S(2.7, 16.2, .45, k), S(1.7, 13.2, .3, k), S(.4, 10.8, .1, k), S(-1.4, 8.8, 0, k),
                                     S(-3.2, 7.4, .25, k)], 5.0, two(k, ((1.0, .64, .82, -.6, .2), (1.8, 1, 1))), prof=(1, 1.05, 1, .95, .8), **{**g, "layer": "top"})
            self.L("part_" + n, curl([T(p * .8 + k * .1, 3.0, -1.0), T(q(.9), 2.7, .3), T(q(2.8), 1.6, .5), S(.6, 19.0, .45, k), S(-.4, 16.2, .4, k), S(-1.8, 13.4, .3, k)], 6.6, 52, (k, -.5, 0)), 4.8,
                   two(k, ((1.0, .62, .82, -.6, .2), (1.8, 1, 1))), prof=(1, 1.05, 1, .9), **{**g, "layer": "top"})
            for j, (x0, x1, z1, w) in enumerate(((2.6, 6.2, lo + 2.2, .5), (1.2, 4.6, lo + 3.8, .35))):      # 额头边上的细丝
                self.L("bang_s%d%s" % (j, n), [F(p + k * .4, 17.6, -.5), F(q(x0), 18.6 - j * .4, .5), F(k * (x1 - .3), 15.4 - j, .2), F(k * x1, 12.4, -.5), F(k * (x1 - .5), z1, -1.3)], w, layer="bang", fan=0, thick=.08, ridge=.34,
                       prof=(.5, 1, 1), taper=.4, tail=1.05, rows=(5, 6), cols=2)

    def sweep(self):
        """偏分：一边从分缝扫过额头盖住眼角，一边别到耳后。part 的正负决定往哪边扫。"""
        F, S, T, p = self.F, self.S, self.T, self.c.part
        k, lo = (-1 if p > 0 else 1), (self.c.bangs[0] if self.c.bangs else 4.6)
        q = lambda x: p + k * x
        g = dict(layer="bang", fan=5, tail=1.25, rows=(13, 7))
        self.L("bang_a", [F(q(-.1), 16.3, -1.0), F(q(.5), 18.4, .3), F(q(2.2), 18.5, .8), F(q(3.9), 16.2, .75), F(q(5.0), 13.4, .5), F(q(5.5), 10.8, .0), F(q(5.3), max(8.1, lo + .4), -.7)], 4.6,
               two(k, ((1.7, 1, 1), (1.1, .80, .94, .4, .1))), prof=(1, 1.1, 1.05, 1, .9), **g)
        self.L("bang_b", [T(q(-.1), 7.0, -1.0), T(q(.7), 6.8, .3), T(q(2.6), 6.6, .8), F(q(5.0), 18.0, .9), F(q(6.9), 15.0, .7), F(q(8.2), 12.2, .3), X(k * 6.8, 7.5, 12.2 + (lo - 11.4) * .38), X(k * 6.9, 6.8, 12.2 + (lo - 11.4) * .72), X(k * 6.5, 6.4, lo + .8)], 6.0,
               two(k, ((1.0, .72, .86, -.35, .1), (1.7, 1, 1), (1.1, .80, .92, .3, .1))), prof=(1, 1.1, 1.05, 1, .82), **g)
        self.L("bang_c", [T(q(-.1), 5.4, -1.0), T(q(.9), 5.2, .3), T(q(3.2), 5.0, .7), F(q(6.6), 18.6, .8), S(6.6, 15.6, .55, k), S(5.2, 12.6, .3, k), X(k * 8.5, 5.0, 12.6 + (lo - 12.6) * .36), X(k * 8.2, 4.5, 12.6 + (lo - 12.6) * .70), X(k * 7.4, 4.4, lo)], 6.4,
               two(k, ((1.0, .70, .84, -.35, .1), (1.7, 1, 1), (1.1, .78, .92, .3, .1))), prof=(1, 1.05, 1, .97, .8), **{**g, "layer": "side"})
        self.L("part_a", [T(q(-.1), 3.8, -1.0), T(q(1.0), 3.6, .3), T(q(3.6), 3.0, .65), S(3.2, 19.2, .55, k), S(2.4, 16.2, .5, k), S(1.6, 13.2, .4, k), S(.7, 10.6, .3, k), S(-.2, max(7.8, lo + .6), .1, k)] + ([S(-.8, 5.4, -.3, k)] if lo < 6 else []), 6.2,
               two(k, ((1.0, .62, .82, -.6, .2), (1.8, 1, 1))), prof=(1, 1.05, 1, .95, .8), **{**g, "layer": "top"})
        self.L("part_b", curl([T(p * .8, 2.4, -1.0), T(q(1.2), 2.2, .3), T(q(3.8), 1.0, .5), S(.4, 19.0, .45, k), S(-.6, 16.2, .4, k), S(-1.8, 13.2, .3, k)], 6.8, 50, (k, -.5, 0)), 5.0,
               two(k, ((1.0, .62, .82, -.6, .2), (1.8, 1, 1))), prof=(1, 1.05, 1, .9), **{**g, "layer": "top"})
        # 另一边：从分缝翻过去，绕到耳朵后面
        m, r = -k, lambda x: p - k * x
        self.L("tuck_a", [F(r(-.05), 16.4, -1.0), F(r(.5), 18.2, .3), F(r(1.9), 18.3, .7), F(m * 6.2, 16.6, .5), S(5.0, 14.2, .15, m), S(2.6, 12.2, -.2, m), S(0.0, 10.6, -.4, m), S(-2.4, 9.2, -.3, m), S(-4.2, 7.6, .1, m)], 3.8,
               two(m, ((1.0, .70, .88, -.6, .2), (1.8, 1, 1))), prof=(1, 1.1, 1, .92, .8), **{**g, "layer": "top"})
        self.L("tuck_b", [T(r(-.05), 6.2, -1.0), T(r(.6), 6.0, .3), T(r(2.4), 5.4, .65), S(5.6, 18.4, .5, m), S(4.0, 16.0, .4, m), S(1.8, 13.8, .25, m), S(-.6, 12.0, .15, m), S(-3.0, 10.4, .2, m)], 4.6,
               two(m, ((1.0, .66, .84, -.6, .2), (1.8, 1, 1))), prof=(1, 1.1, 1, .92, .8), **{**g, "layer": "top"})
        self.L("tuck_c", curl([T(r(-.05), 4.4, -1.0), T(r(.8), 4.0, .3), T(r(2.7), 2.8, .55), S(1.4, 18.8, .5, m), S(-.2, 16.0, .45, m), S(-2.0, 13.4, .4, m)], 6.2, 48, (m, -.6, 0)), 5.0,
               two(m, ((1.0, .62, .82, -.6, .2), (1.8, 1, 1))), prof=(1, 1.05, 1, .9), **{**g, "layer": "top"})
        self.fill(m)
        for j, (x, z1, w) in enumerate(((2.6, 9.4, .5), (6.4, 6.8, .5))):
            self.L("bang_s%d" % j, [F(q(.3), 17.2, -.5), F(q(x * .6), 17.6, .9), F(q(x), 14.4, .9), F(q(x + .8), 11.8, .2), F(q(x + .5), z1, -.9)], w, layer="bang", fan=0, thick=.08, ridge=.34, prof=(.5, 1, 1), taper=.4, tail=1.05, rows=(5, 6), cols=2)

    def side(self):
        """露额头的侧分：头发从分缝翻过去，前面垂一束搭在眉梢，两边贴着头往后梳。"""
        F, S, T, A, p, grey = self.F, self.S, self.T, self.A, self.c.part, self.c.bangs and self.c.bangs[0]
        k = -1 if p > 0 else 1
        q, r, m = (lambda x: p + k * x), (lambda x: p - k * x), -k
        g = dict(layer="bang", fan=5, tail=1.25, rows=(12, 7), prof=(1, 1.1, 1.05, 1, .84))
        self.L("bang_a", [F(q(-.1), 16.4, -1.0), F(q(.4), 18.4, .5), F(q(2.2), 19.3, 1.2), F(q(4.4), 18.2, 1.3), F(q(6.3), 15.6, 1.0)] + ([F(q(7.6), 12.8, .3), F(q(7.9), 10.0, -.6)] if grey else [S(5.4, 13.4, .5, k), S(3.4, 11.8, .1, k)]), 4.6 if grey else 5.8,
               two(k, ((1.8, 1, 1), (1.1, .70, .90, .6, .1))), **g)
        self.L("bang_b", [T(q(-.1), 7.0, -1.0), T(q(.6), 6.9, .5), T(q(2.8), 7.1, 1.2), F(q(5.6), 19.0, 1.2), F(q(7.8), 16.4, .9), S(6.0, 13.6, .4, k), S(4.2, 11.6, .1, k)], 5.6,
               two(k, ((1.0, .66, .84, -.6, .2), (1.7, 1, 1), (1.0, .72, .90, .5, .1))), **g)
        g["layer"] = "top"
        self.L("part_a", [T(q(-.1), 5.4, -1.0), T(q(.8), 5.4, .5), T(q(3.4), 5.4, 1.0), S(6.0, 19.0, .9, k), S(4.6, 16.4, .6, k), S(2.6, 13.8, .3, k), S(.2, 11.8, .1, k), S(-2.0, 10.4, .2, k)], 5.0,
               two(k, ((1.0, .66, .84, -.6, .2), (1.8, 1, 1))), **g)
        self.L("part_b", [T(q(-.1), 3.8, -1.0), T(q(.9), 3.7, .4), T(q(3.8), 3.2, .8), S(3.0, 19.0, .7, k), S(1.4, 16.2, .5, k), S(-.8, 13.4, .3, k), S(-3.0, 11.2, .2, k), S(-4.6, 9.6, .3, k)], 5.2,
               two(k, ((1.0, .64, .82, -.6, .2), (1.8, 1, 1))), **g)
        self.L("part_c", [T(p * .8, 2.4, -1.0), T(q(1.2), 2.0, .35), T(q(4.0), .8, .6), S(.2, 18.8, .5, k), S(-1.8, 15.8, .4, k), S(-4.0, 12.8, .3, k), S(-6.0, 10.0, .25, k), S(-7.0, 8.0, .3, k)], 5.2,
               two(k, ((1.0, .62, .82, -.6, .2), (1.8, 1, 1))), **g)
        self.L("tuck_a", [F(r(-.05), 16.5, -1.0), F(r(.6), 18.2, .4), F(r(2.0), 18.2, .8), S(6.0, 16.6, .6, m), S(4.4, 14.6, .3, m), S(1.8, 12.9, .1, m), S(-1.0, 11.6, .1, m), S(-3.6, 10.2, .2, m)], 3.8,
               two(m, ((1.0, .66, .86, -.6, .2), (1.8, 1, 1))), **g)
        self.L("tuck_b", [T(r(-.05), 6.0, -1.0), T(r(.7), 5.8, .4), T(r(2.2), 5.0, .7), S(3.8, 18.8, .6, m), S(1.8, 16.4, .5, m), S(-.6, 14.2, .4, m), S(-3.2, 12.2, .3, m), S(-5.4, 10.4, .3, m)], 4.6,
               two(m, ((1.0, .64, .84, -.6, .2), (1.8, 1, 1))), **g)
        self.L("tuck_c", [T(r(-.05), 4.2, -1.0), T(r(.9), 3.6, .35), T(r(2.4), 2.2, .55), S(-.4, 18.8, .5, m), S(-2.4, 16.0, .4, m), S(-4.6, 13.0, .3, m), S(-6.4, 10.2, .3, m), S(-7.2, 8.4, .3, m)], 5.0,
               two(m, ((1.0, .62, .82, -.6, .2), (1.8, 1, 1))), **g)
        self.fill(m)
        for s, n in ((-1, "r"), (1, "l")):                                             # 太阳穴往耳朵后面梳的两束，班主任的灰就在这里
            t = "grey" if grey else ""
            self.L("wing_" + n, [S(4.6, 13.6, -1.9, s), S(3.8, 13.1, -.6, s), S(2.4, 12.3, .05, s), S(.6, 11.2, .15, s), S(-1.8, 10.2, .25, s), S(-4.0, 9.2, .4, s)], 3.6,
                   two(s, ((1.1, .52, .78, -.5, .15), (1.6, 1, 1), (1.0, .60, .86, .4, .15))), layer="mid", fan=0, prof=(.55, 1.05, 1), tail=1.2, thick=.25, rows=(6, 7), tone=t)
            self.L("burn_" + n, [S(3.6, 13.6, -1.1, s), X(s * 7.85, 2.6, 11.8), X(s * 7.5, 2.0, 10.2), X(s * 7.15, 1.6, 8.6), X(s * 6.85, 1.5, 7.2)], 2.6,
                   two(s, ((1.0, .55, .82, -.2, 0), (1.3, 1, 1))), layer="mid", fan=0, thick=.12, ridge=.2, prof=(1, 1, .9), tail=1.3, rows=(4, 6), cols=2, hug=(.1, .5), tone=t)

    def up(self):
        """往上抓：前额的发根立起来往后倒，发尖参差朝上。"""
        F, T, p = self.F, self.T, self.c.part
        g = dict(layer="bang", fan=0, prof=(.8, 1.05, 1.08, 1), tail=1.25, thick=.4)
        for i, (x, z, d, w, h, sw) in enumerate(((-6.7, 13.7, 2.4, 4.4, .5, -1.0), (-4.5, 15.2, 3.4, 5.0, 1.0, .2), (-1.7, 16.0, 3.8, 5.2, 1.5, 1.4), (1.5, 16.1, 3.6, 5.2, 1.7, 2.2), (4.4, 15.2, 2.8, 5.0, 1.2, 2.4), (6.7, 13.7, 2.2, 4.2, .5, 1.6))):      # 根扎在头皮里，立起来再整片往左后倒
            self.L("bang_%d" % i, curl([F(x, z, -2.4), F(x + sw * .1, z + 1.3, -1.3), F(x + sw * .35, z + 2.9, h * .2), F(x + sw * .8, z + 4.3, h * .75), T(x * .95 + sw * 1.3, d, h)], 4.4, 22, (sw * .5, -.3, 1)), w,
                   two(1 if sw > 0 else -1, ((1.1, .58, .82, -.7, .35), (1.7, 1, 1), (1.0, .68, .88, .6, .2))), rows=(8, 6), **g)
        for i, (x, d, w, h) in enumerate(((-5.2, 2.4, 4.2, .3), (-2.2, 3.4, 4.6, .8), (1.4, 3.4, 4.6, .9), (4.8, 2.2, 4.2, .4))):                         # 第二排压在前一排的根后面
            self.L("top_%d" % i, curl([T(x * .9, d + 1.6, -1.2), T(x * .95 + .3, d + .2, .0), T(x + .7, d - 2.0, h * .7), T(x * 1.02 + 1.0, d - 4.0, h)], 3.6, 34, (.4 + .2 * np.sign(x), -.2, 1)), w,
                   two(1 if i % 2 else -1, ((1.0, .56, .82, -.6, .3), (1.6, 1, 1))), rows=(6, 6), **{**g, "layer": "top"})
        for k, n in ((-1, "r"), (1, "l")):
            self.L("wing_" + n, [self.S(6.0, 15.2, -.9, k), self.S(5.0, 14.6, -.2, k), self.S(3.0, 13.4, .05, k), self.S(.8, 12.2, .1, k), self.S(-1.6, 11.0, .1, k), self.S(-3.6, 9.8, .3, k)], 3.8,
                   two(k, ((1.1, .52, .78, -.5, .15), (1.6, 1, 1), (1.0, .60, .86, .4, .15))), layer="mid", fan=0, prof=(1, 1.1, 1), tail=1.2, thick=.3, rows=(6, 7))

    def buzz(self):
        """寸头：发旋往外一圈圈短簇，瓦片一样叠着；下半截是推短的底帽。"""
        g, A = self.g, self.A
        zz = np.linspace(self.zt - .02, 4, 400)

        def path(az, s, off):
            i = np.searchsorted(cum[az], s)
            return self.A(az, zz[min(i, 399)], off)
        azs = np.arange(-180, 181, 3)
        cum = {}
        for a in azs:
            q = np.array([A(a, z) for z in zz[::4]])
            cum[int(a)] = np.interp(np.arange(400), np.arange(0, 400, 4), np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]))
        snap = lambda a: int(round(((a + 180) % 360 - 180) / 3) * 3)
        low = lambda a: np.interp(abs(a), [0, 35, 60, 80, 110, 180], [15.0, 14.8, 13.2, 11.2, 10.2, 9.2])
        n = 0
        for r, s0 in enumerate((.35, 2.0, 4.0, 6.1, 8.2, 10.3, 12.4, 14.4)):
            rad = max(np.hypot(*path(90, s0 + 1, 0)[:2] - [0, 1.2]), .9) if s0 < 9 else 9.0
            m = max(int(2 * math.pi * rad / 3.1), 5)
            for j in range(m):
                a = -180 + 360 * (j + .5 * (r % 2)) / m + g.uniform(-.2, .2) * 360 / m
                L = 5.0 * g.uniform(.85, 1.15)
                z0 = zz[np.searchsorted(cum[snap(a)], s0 + L * .45)]
                if z0 < low(a):
                    continue
                t = g.uniform(-1, 1) * 1.4 * 57 / max(rad, 3)
                hi = 1.5 if s0 < 6 else .8 if s0 < 9 else .1
                front = abs(a) < 45 and z0 < 17
                pts = [path(snap(a), s0, -.75), path(snap(a + t * .2), s0 + L * .3, .0), path(snap(a + t * .6), s0 + L * .66, .05 + hi * .3), path(snap(a + t), s0 + L, .1 if front else hi)]
                w = 4.3 * g.uniform(.85, 1.2)
                tp = ((1.0, .46, .84, -.2, .08), (1.4, 1, 1), (.9, .56, .9, .2, .05)) if n % 2 else ((1.4, 1, 1), (1.0, .52, .88, .2, .08))
                self.L("tuft_%d" % n, pts, w, tp, layer="tuft", fan=0, prof=(.8, 1.1, 1), tail=1.15, thick=.22, ridge=.16, rows=(2, 3), cols=2)
                n += 1
        for i, a in enumerate((108, -108, 128, -128, 149, -149, 171, -171)):            # 后颈推短的一片：盖住后脑勺和脖子之间的坎，下沿剪齐
            s, e = 1 if a > 0 else -1, 5.0 if abs(a) < 115 else 3.2 if abs(a) < 135 else 2.6
            self.L("low_%d" % i, [A(a, 13.0, -1.1), A(a, 11.0, -.5), A(a, 8.4, -.3), A(a + s, 5.8 + (e - 3) * .8, -.55), A(a + s, e, -1.25)], 5.6, ((1, .80, .97, -.1, 0), (1.2, 1, 1), (1, .82, .98, .1, 0)), layer="nape", fan=0, thick=.12, ridge=.05,
                   prof=(1, 1, 1), tail=2.2, rows=(5, 3), cols=2, tone="low")

    def fill(self, m):
        """分缝偏到一边，窄的那边和后脑外层之间会张开一道口子，从后上方看得穿，补一束。"""
        S, T, p = self.S, self.T, self.c.part
        x = lambda q: p * .6 + m * q
        self.L("part_fill", [T(x(-.5), 2.3, -.9), T(x(.5), 1.9, -.05), T(x(1.9), .5, .22), S(-2.0, 19.2, .24, m), S(-3.4, 16.4, .22, m), S(-5.0, 13.4, .18, m), S(-6.6, 10.6, .15, m)], 6.0,
               two(m, ((1.0, .66, .84, -.5, .2), (1.8, 1, 1))), layer="top", fan=4, tail=1.25, rows=(9, 5), prof=(1, 1.05, 1, 1, .84))

    # ---- 两侧、后脑、后颈 ----
    def temples(self):
        A, S, c = self.A, self.S, self.c
        for i, (k, n) in enumerate(((-1, "r"), (1, "l"))):
            zt, ze = c.temple[i], c.ear[i]
            if zt is not None:
                u = lambda t: 13.0 + (zt - 13.0) * t
                self.L("temple_" + n, [self.R(k * 58), A(k * 56, self.zt - .65, .1), A(k * 58, 20.4, .15), S(3.3, 18.0, .1, k), S(3.2, 15.6, 0, k), S(3.1, u(0), -.35, k), X(k * 8.6, 3.0, u(.3)), X(k * 8.0, 2.9, u(.55)),
                                       X(k * 7.5, 2.9, u(.78)), X(k * 7.0, 3.0, zt)], 5.8, two(k, ((1.0, .74, .88, -.35, .15), (1.5, 1, 1), (1.1, .70, .84, .35, .15))), prof=(1, 1, 1, .98, .92), tail=1.3, layer="side",
                       rows=(8, 6), hug=(.45, .90), wave=.6)
            if ze is None:
                continue
            if ze > 6:                                                                # 压在耳朵上面往后扫
                self.L("ear_" + n, curl([self.R(k * 72), A(k * 72, self.zt - .8, .2), A(k * 73, 20.2, .35), S(1.2, 17.6, .4, k), S(.3, 14.8, .4, k), S(-1.0, 12.4, .35, k), S(-2.3, ze + 1.0, .3, k)], 5.0, 56, (k * .9, -.8, .25)), 4.8,
                       two(k, ((1.0, .56, .74, -.8, .1), (1.9, 1, 1), (1.1, .68, .86, .5, .1))), prof=(1, 1, 1, .92, .78), tail=1.2, layer="top", rows=(8, 6))
            else:                                                                     # 盖住耳朵垂下来
                self.L("ear_" + n, [A(k * 60, 18.0, -1.0), A(k * 61, 16.0, -.5), S(2.9, 13.6, -.1, k), S(2.6, 11.0, .0, k), S(2.1, 8.4, .0, k), S(1.4, 6.0, .05, k), S(.5, ze, .25, k)], 7.0,
                       two(k, ((1.0, .62, .80, -.4, .1), (1.8, 1, 1), (1.1, .70, .88, .5, .1))), prof=(1, 1, 1, .92, .8), tail=1.2, layer="mid", fan=0, rows=(8, 8))
            self.L("behind_" + n, curl([S(-2.4, 13.0, -1.8, k), S(-3.0, 11.0, -1.4, k), S(-3.6, 9.0, -1.1, k), S(-4.1, 6.8, -.8, k)], 4.2 * min(c.nape[2] / 3.8, 1.3), c.nape[1], (k * .9, .2, 0)), 3.4,
                   two(k, ((1.2, 1, 1), (1.0, .62, .84, -.5, .2))), prof=(1, 1, .95, .82), taper=.44, tail=1.15, layer="mid", fan=0, rows=(5, 7), cols=2)

    def back(self):
        c, g, A = self.c, self.g, self.A
        z1, lift, ang, l, w = c.crown
        if not c.bun:
            for i, (az, dz) in enumerate(((92, 1.6), (-93, 2.4), (114, .2), (-116, 1.4), (136, 4.0), (-138, -.6), (159, -.8), (-160, 3.4), (180, .6))):
                if abs(az) < c.crown_from:
                    continue
                s, up = 1 if az > 0 else -1, .50 if dz > 3 else .30 if i % 4 in (1, 2) else 0
                e, inn = z1 + dz + self.jit(.3), s * (13 * (1 - abs(abs(az) - 120) / 50) if abs(az) < 150 else 2) if az != 180 else 4         # 先往外鼓，再往后颈中间收
                pts = self.fall(az, az, e, (.05 + up, lift + up))
                m = len(pts) - 1
                pts = [pts[0]] + [self.A(az + inn * (2.2 * (j / m) ** 2.2 - .5 * math.sin(math.pi * j / m)), pts[j][2], (.05 + up) * (1 - j / m) + (lift + up) * j / m + (self.hump if j == 1 else 0)) for j in range(1, m + 1)]
                self.L("crown_%d" % i, curl(pts, l * (1 + self.jit(.1)), ang * (1 if abs(az) < 120 else .6) + self.jit(5), way(az + (s * 6 if abs(az) < 120 else 0), .1)), w * (1 + self.jit(.05)),
                       two(s if i % 3 else -s, ((1.1, .76, .90, -.45, .28), (2.1, 1, 1)) if i % 2 else ((1.0, .72, .86, -.45, .25), (2.0, 1, 1), (.9, .80, .93, .4, .2))), tail=1.25, rows=(self.m, 6 if self.m > 5 else 3), prof=(1, 1, 1.02, .98, .84))
        n, size, bend = c.over
        spots = [(84, 92, 15.2, 92, .15, 2.9), (-86, -92, 15.4, -92, .1, 3.0), (128, 134, 14.8, 146, .1, 3.2), (-126, -134, 15.0, -152, .1, 3.2), (168, 176, 14.6, 178, .05, 3.0), (-104, -110, 12.4, -108, .1, 2.6),
                 (104, 112, 12.2, 108, .1, 2.7), (-168, -162, 13.4, -172, .05, 2.8), (80, 84, 19.4, 88, .35, 1.9), (-78, -80, 19.8, -84, .35, 2.0), (150, 152, 19.4, 160, .3, 2.0), (-146, -152, 19.0, -166, .3, 2.0),
                 (62, 66, 17.0, 70, .2, 2.2), (-60, -66, 16.6, -70, .2, 2.2), (112, 118, 17.6, 124, .2, 2.4), (-116, -120, 17.2, -128, .2, 2.4), (178, 172, 18.0, 172, .2, 2.4), (140, 146, 11.6, 150, .1, 2.6), (-142, -148, 11.2, -154, .1, 2.6)]
        spots = [q for q in spots if abs(q[0]) < 120]                                   # 正后方的翘起来像贴了片叶子，只留剪影上的
        for i, (a0, a1, z, to, up, wd) in enumerate(spots[:n]):
            pts = self.fall(a0, a1, max(z, z1 + 2.2), (.3, .6), root=-.9)
            self.L("over_%d" % i, curl(pts, (5.4 if wd > 2.2 else 4.4) * size, bend + self.jit(8), way(to, up)), wd * (1.6 if wd > 2.5 else 1.4) * size ** .5, ONE if wd < 2.5 else two(1 if a0 > 0 else -1, ((1.0, .62, .80, -.6, .2), (1.9, 1, 1), (.8, .7, .88, .5, .2))[:2 + i % 2]),
                   wave=0, taper=.42, tail=1.15, thick=.5, prof=(1, 1, .95), rows=(6, 6), cols=2)
        # 下层：外层底下露出来的一圈
        z, bd, ln = c.mid
        for i, az in enumerate((106, -107, 130, -132, 156, -154, 180)):
            s = 1 if az > 0 else -1
            lv, inn, e = (-.45 if i % 4 in (0, 3) else -.80), s * (9 if abs(az) < 150 else 3), z + (1.4 if abs(az) < 110 else 0) + self.jit(.7)
            pts = [A(az - inn * .4, max(e + 9.4, 15), -2.2), A(az - inn * .4, e + 6.6, -1.7), A(az, e + 3.8, lv - .7), A(az + inn * .5, e + 1.5, lv - .3), A(az + inn, e, lv)]
            self.L("mid_%d" % i, curl(pts, ln, bd + self.jit(6), way(az + (10 * s if i % 3 else -8 * s))), 6.0, two(s if i % 3 else -s, ((1.0, .66, .84, -.5, .25), (1.7, 1, 1), (.9, .74, .90, .5, .25))[:2 + i % 2]),
                   prof=(1, 1, 1, .88), taper=.44, tail=1.2, layer="mid", fan=0, rows=(4, 5) if c.rings else (6, 6), cols=2)
        z, bd, ln = c.nape
        for i, az in enumerate((126, -125, 146, -147, 166, -165)):
            s, e, lv = (1 if az > 0 else -1), z + (.8 if abs(az) < 130 else 0) + self.jit(.9), -.3 if i % 2 else -.6
            pts = [A(az, 10.5, -2.3), A(az, 8.0, -1.9), A(az, 5.8, lv - .7), A(az + s * 3, e, lv)]
            self.L("nape_%d" % i, curl(pts, ln, bd + self.jit(4), way(az + 12 * s * (abs(az) < 150))), 5.0, two(s if i % 2 else -s, ((1.1, .62, .84, -.4, .2), (1.6, 1, 1), (.9, .70, .90, .4, .2))[:3 - i % 2]), prof=(1, 1, 1, .9), taper=.40, tail=1.2, layer="nape",
                   fan=0, rows=(4, 6), cols=2)

    def gather(self):
        """上半截头发往后拢成一个小揪：一束束从发旋、两鬓收到后脑勺一点，揪子是绕着球走的几束，再翘出几撮。"""
        A, K, S = self.A, self.K, self.S
        z0 = 13.4
        end = K(0, z0, .35)
        for i, (a0, pts, w) in enumerate([
                (180, [A(180, 22.4, .3), A(180, 20.4, .5), A(180, 17.4, .5)], 6.4),
                (156, [A(152, 22.4, .1), A(150, 20.2, .2), A(156, 17.0, .2)], 6.0), (-156, [A(-152, 22.4, .1), A(-150, 20.2, .15), A(-156, 17.0, .15)], 6.0),
                (124, [A(120, 22.4, .1), A(118, 20.0, .1), A(128, 16.8, .1)], 6.2), (-124, [A(-120, 22.4, .1), A(-118, 20.0, .1), A(-128, 16.8, .1)], 6.2),
                (90, [A(86, 22.3, .1), S(.4, 19.2, .1, 1), S(-2.4, 16.2, .1, 1), S(-6.6, 14.4, .1, 1)], 6.0), (-90, [A(-86, 22.3, .1), S(.4, 19.2, .1, -1), S(-2.4, 16.2, .1, -1), S(-6.6, 14.4, .1, -1)], 6.0)]):
            s = 0 if abs(a0) == 180 else 1 if a0 > 0 else -1
            self.L("gather_%d" % i, [self.R(a0)] + pts + [K(s * 2.6, z0 + (2.4 if abs(a0) > 140 else 1.2) - (.0 if s else -.4), .15), K(s * .8, z0 + .3, .5), end + X(s * .2, -.6, 0)], w, ONE, prof=(1, 1.05, 1.05, .8), taper=.80, tail=2.2, rows=(10, 3), thick=.8)
        for k, n in ((-1, "r"), (1, "l")):                                             # 耳朵上面、耳后往揪子收的两层
            for m, (d0, zs, zm, zb, w) in enumerate(((3.0, 14.4, 12.6, 12.9, 4.4), (-.2, 12.4, 10.9, 12.3, 4.2), (-3.6, 9.6, 9.2, 11.7, 3.8))):      # 一条比一条低，下沿兜成弧
                self.L("pull_%d%s" % (m, n), [S(d0, zs, -1.2, k), S(d0 - 2.0, zs - .7, -.1, k), S(d0 - 4.6 if m < 2 else -7.0, zm + .2, .35 + .15 * m, k), K(k * (6.4 - .7 * m), zm, .40 + .17 * m), K(k * (3.4 - .3 * m), (zm + zb) / 2, .50 + .17 * m), K(k * 1.2, zb, .70 + .1 * m),
                                              end + X(k * .2, -.3, -.2 - .3 * m)], w, ONE, prof=(.9, 1.1, 1, .7), fan=0, taper=.76, tail=2.0, thick=.4, rows=(8, 3), cols=2, layer="mid")
            for m, (a0, z1, a1, l) in enumerate(((104, 7.6, 100, 4.8), (126, 6.0, 122, 4.8), (148, 4.8, 142, 4.6), (168, 5.8, 172, 4.6))):      # 揪子底下散着的一层，盖住收口的下沿
                a0, a1 = a0 * k, a1 * k
                self.L("drop_%d%s" % (m, n), curl([A(a0 + k * 6, 13.6 - .5 * (m == 0), -2.0), A(a0 + k * 4, 12.0, -1.3), A(a0, 10.0, -.45 + .15 * (m % 2)), A(a1, z1 + 1.4, .05), A(a1, z1, .3)], l, 62, way(a1 - k * 6, .1)), 4.8,
                       two(k if m % 2 else -k, ((1.0, .60, .82, -.6, .25), (1.8, 1, 1))), fan=0, prof=(.8, 1.05, 1, .9), taper=.44, tail=1.2, rows=(6, 6), cols=2, layer="mid")
        c = end + X(0, -2.3, .1)
        b = Ball(c, 2.45)
        for i, (tilt, turn, w, a0) in enumerate(((10, 300, 3.6, 0), (75, 290, 3.2, 40), (-45, 280, 3.0, 160), (110, 270, 2.6, 200))):
            e1 = X(math.cos(math.radians(tilt)), 0, math.sin(math.radians(tilt)))
            e2 = unit(X(-e1[2] * .5, -.75, e1[0] * .5))
            n = unit(np.cross(e1, e2))
            e2 = np.cross(n, e1)
            t = np.radians(a0 + np.linspace(0, turn, 9))
            r = 2.45 + .13 * i
            self.L("bun_%d" % i, [c + (e1 * math.cos(q) + e2 * math.sin(q)) * r * h for q, h in zip(t, (.86, .97, 1, 1, 1, 1, 1, .95, .80))], w, ONE, on=b, wave=0, layer="bun", fan=0, prof=(.8, 1.1, 1.1, .9), taper=.72, tail=1.8, thick=.28, ridge=.12, rows=(9, 5), cols=3)
        for i, (o, d, l, a, w) in enumerate(((X(.4, -1.0, 2.0), X(.3, -.2, 1), 6.4, 170, 1.0), (X(-1.3, -.8, 1.6), X(-.8, -.3, .8), 4.6, 130, .8), (X(.6, -1.1, -1.9), X(.2, -.3, -1), 5.4, 120, 1.1), (X(-1.0, -.6, -1.9), X(-.5, .1, -1), 4.6, 90, .9))):
            p, d = c + o, unit(d)
            self.L("stray_%d" % i, curl([p - d * 1.2, p - d * .4, p], l, a, (d[0], 1.0, .2) if i < 2 else (d[0], -1.0, .1)), w, ONE, up=(1, .2, 0), wave=0, layer="top", fan=0, prof=(.6, 1, .9), taper=.35, tail=1.1, thick=.12, ridge=.4, rows=(4, 8), cols=2)

    def ringlets(self):
        """乱卷：底下是顺的一层，上面压着扭来扭去的粗束，尾巴都打成钩；头顶再趴几个大圈，朝上翘几个小钩。"""
        A, T, g = self.A, self.T, self.g
        g0 = dict(wave=0, layer="top", tail=1.3, cols=2)
        for i, (a0, a1, z1, w, amp, lam, side) in enumerate((                         # 根的方位, 尖的方位, 停在多高, 宽, 摆幅, 波长, 往哪边打钩
                (8, 17, 14.6, 2.7, .7, 9, -1), (-14, -24, 13.4, 2.9, .8, 10, 1), (40, 54, 11.6, 3.0, .8, 10, 1), (-44, -58, 12.6, 3.0, .9, 9, -1),
                (66, 80, 13.6, 3.4, 1.0, 11, 1), (-70, -84, 11.0, 3.4, 1.1, 10, -1), (94, 102, 9.4, 3.6, 1.1, 10, 1), (-98, -106, 13.8, 3.6, 1.0, 11, -1), (116, 124, 14.4, 3.5, 1.2, 11, -1), (-122, -128, 9.2, 3.6, 1.2, 10, 1),
                (140, 146, 9.0, 3.7, 1.3, 11, 1), (-146, -150, 13.6, 3.5, 1.2, 10, -1), (164, 166, 13.0, 3.6, 1.3, 12, -1), (-170, -166, 8.4, 3.8, 1.4, 11, 1))):
            pts = self.fall(a0, a1, z1, (.45 + .25 * (i % 2), .95), root=-1.2)
            C = mesh.catmull(np.array(pts), 24)
            l = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))])
            B = np.cross(unit(np.gradient(C, axis=0)), self.sh.sd(C)[1])
            C = (C + B * (amp * np.sin(l / lam * 2 * math.pi + g.uniform(0, 6.28)) * smooth((l - 1.5) / 5))[:, None])[::2]
            self.L("curl_%d" % i, curl(C, 8.4 * (w / 3.4) ** .5, 235 + self.jit(30), way(a1 + side * 50, .8 if z1 > 10.5 else .3), power=1.1, n=9), w, two(side, ((1.0, .66, .86, -.7, .35), (1.9, 1, 1))) if i % 2 else ONE,
                   fan=9, prof=(1, 1, .95), taper=.50, thick=.45, ridge=.28, rows=(9, 9), **{**g0, "tail": 1.5})
        for i, (az, z, rr, w, d) in enumerate(((78, 17.6, 2.7, 2.3, 1), (-86, 17.2, 2.9, 2.4, -1), (172, 17.4, 2.8, 2.4, 1), (126, 13.4, 2.3, 2.0, -1), (-140, 14.0, 2.4, 2.1, 1))[:self.c.rings]):
            c = A(az, z)
            nn = self.sh.sd(c)[1]
            e1 = unit(np.cross([0, 0, 1.0], nn))
            e2 = np.cross(nn, e1)
            t = np.linspace(0, 1, 15)
            a = math.radians(80 + self.jit(30)) + d * np.radians(t * 330)
            q = c + (e1 * np.cos(a)[:, None] + e2 * np.sin(a)[:, None] * 1.15) * (rr * (1.12 - .42 * t))[:, None]
            f, m = self.sh.sd(q)
            q = q - m * (f - np.interp(t, [0, .2, .6, 1], [-1.0, .75, 1.25, 1.5]))[:, None]
            self.L("ring_%d" % i, list(q), w, ONE, fan=0, prof=(.6, 1.1, 1), taper=.40, thick=.42, ridge=.26, rows=(11, 9), shine=(.36, .9), **g0)
        for i, (az, z, w, l, bend, side, up) in enumerate(((44, 21.2, 3.2, 6.4, 200, 1, .9), (-66, 20.2, 3.4, 8.6, 235, -1, .1), (-24, 21.8, 2.8, 5.4, 190, 1, .7), (104, 19.8, 3.4, 8.0, 215, -1, .0), (-124, 21.0, 3.4, 7.0, 210, 1, .8), (166, 20.6, 3.2, 7.6, 225, 1, .2))):      # 头顶朝上翘的，根贴着头皮走一段再卷起来
            self.L("perk_%d" % i, curl([self.R(az, -.9), A(az - 8 * side, (self.zt + z) / 2 + .3, .45), A(az - 3 * side, z, .8), A(az, z - .9, 1.0)], l, bend, way(az + 40 * side, up), power=1.05, n=9), w * .92, ONE, fan=5, prof=(1, 1.05, .95), taper=.36, thick=.3, ridge=.18,
                   rows=(4, 12), **{**g0, "tail": 1.2})

    def loose(self):
        """呆毛和飞丝。"""
        for q, s in zip(hair.ahoge(self.sh), self.c.ahoge):
            if s:
                o = q.path[1]
                p = [o + (np.array(a) - o) * s for a in q.path]
                self.out.append(Strand(q.name, p, q.width * s * .85, fan=0, prof=q.prof, taper=q.taper, thick=q.thick, ridge=q.ridge, rows=(7, 12), cols=2, layer="ahoge", up=q.up, shine=q.shine))
        S = self.S
        for i, pts in enumerate(([S(1.6, 20.4, -.2), S(.9, 18.4, 1.1), S(.4, 15.2, 1.6), S(.4, 12.4, 1.6), S(1.0, 10.2, .9)], [S(1.6, 20.0, -.2, -1), S(.9, 18.0, 1.1, -1), S(.5, 15.0, 1.5, -1), S(.7, 12.6, 1.3, -1), S(1.3, 11.0, .6, -1)],
                                 [S(-2.4, 14.6, -.2), S(-2.8, 12.6, 1.0), S(-3.1, 9.8, 1.7), S(-3.6, 7.4, 1.2)], [S(-2.6, 13.8, -.2, -1), S(-3.0, 11.8, 1.0, -1), S(-3.4, 9.2, 1.7, -1), S(-4.0, 6.8, 1.1, -1)])[:self.c.wisps]):
            self.L("wisp_%d" % i, pts, .24, wave=0, taper=.45, fan=0, prof=(.4, 1, 1), thick=.03, ridge=.5, rows=(6, 7), cols=2, layer="wisp")

    def run(self):
        c = self.c
        getattr(self, c.front)()
        if c.front == "buzz":
            return self.out
        self.temples()
        self.back()
        if c.bun:
            self.gather()
        if c.rings:
            self.ringlets()
        self.loose()
        return self.out


# ---- 颜色 ---------------------------------------------------------------------------------------------
def _hex(c):
    return "#" + "".join("%02X" % int(round(255 * v)) for v in np.clip(c, 0, 1))


def dye(mid, gloss=.36, warm="#F2C9B8"):
    """从大面的颜色推出一整套：根部往冷紫里压，发梢、天使环往亮里提。浅发的环要收着，不然发白。"""
    m = hair.rgb(mid)
    lum = float(m @ [.3, .59, .11])
    cool = np.array([.97, .93, 1.05])
    g = gloss * (1 - .35 * lum)
    return dict(dark=_hex(m * (.60 + .16 * lum) * cool), mid=_hex(m), tip=_hex(m + (1 - m) * (.17 - .05 * lum)), gloss=_hex(m + (np.array([1, .985, 1.0]) - m) * g), line=_hex(m * (.44 + .14 * lum) * cool),
                warm=_hex(m + (hair.rgb(warm) - m) * .42), shade=_hex(np.array([.82, .79, .86]) + np.array([.05, .07, .04]) * (1 - lum)), ink=_hex(m * .30 * cool))


@dataclass(frozen=True)
class Style(hair.Style):
    cut: object = field(default_factory=Cut)
    has_clip: bool = False
    has_ahoge: bool = False              # 呆毛写在 Cut.ahoge 里
    chains: int = 2                      # 后面几条飘动链，两鬓、呆毛另算；0 是整头都不飘
    size: int = 1024
    ring: tuple = (16.6, 2.3)
    hairline: tuple = ((0, 16.6), (30, 16.2), (48, 15.4), (60, 13.6), (68, 11.0), (76, 9.0), (84, 8.4), (91, 9.4), (99, 9.2), (108, 6.8), (126, 4.4), (145, 3.4), (180, 3.0))
    grey: str = ""                       # 鬓角的颜色
    fade: str = ""                       # 推短部分的颜色，给了就画出短发茬


PARTED = ((0, 17.5), (14, 17.3), (30, 16.3), (48, 15.2), (60, 13.4), (68, 11.0), (76, 9.0), (84, 8.4), (91, 9.4), (99, 9.2), (108, 6.8), (126, 4.4), (145, 3.4), (180, 3.0))      # 有分缝的，额头正中露得高一点


def look(mid, cut, **k):
    """大面的颜色 + 剪法 -> Style。"""
    if cut.front in ("curtain", "sweep", "side"):
        k.setdefault("hairline", PARTED)
    g = k.pop("gloss_at", .36)
    return Style(cut=cut, **{**dye(mid, g), **k})


# ---- 组装 ---------------------------------------------------------------------------------------------
@functools.lru_cache(4)
def compose(st):
    """同 hair.compose：全部发束和它们在图集里的位置。多出来的是外壳厚薄、发揪、底帽的短发茬。"""
    sh, sk = hair.Shell(st.cut.table()), hair.Skull()
    ms = []
    for L in st.cut(sh):
        m = hair.solid(L.on or sh, L, sk)
        if L.up is None and L.on is None:
            near = np.where(m["back"] > 0, *((.38, .5) if L.layer == "bang" else (.22, .34)))
            if not L.fan:
                near = near - .75 * (1 - smooth(m["u"] / .16))
            for _ in range(3):
                d, n = sk.sd(m["v"])
                m["v"] = m["v"] + n * np.clip(near - d, 0, None)[:, None]
        ms.append(m)
    cap = hair.scalp(sh, sk, st.hairline)
    q, v = cap["uv"][:, 1], cap["v"]
    v += sh.sd(v)[1] * ((.1 if st.fade else .62) * (1 - smooth(q / .30)))[:, None]                         # 发旋底下再垫高一点，平视时束根之间不透光
    top = np.nonzero(q < 1e-6)[0][:-1]
    o, a = v[top] - v[top].mean(0), np.radians(np.linspace(-180, 180, len(top)))
    if np.linalg.norm(o, axis=1).min() < .4:                                          # 外壳薄的时候最里面这一圈会缩成一个点
        v[top] = v[top].mean(0) + .5 * np.stack([np.sin(a), np.cos(a), a * 0], -1)
    if st.fade:                                                                       # 推短的地方也有一层厚度，到发际线收平
        q = cap["uv"][:, 1]
        cap["v"] = cap["v"] + sk.sd(cap["v"])[1] * (.34 * smooth((q - .55) / .2) * (1 - smooth((q - .90) / .085)))[:, None]
        cap["lock"].width, cap["frame"] = 34, SimpleNamespace(s=[17.0])                # 露在外面，图集里多给一点地方
    ms.append(cap)
    hair.pack(ms, st.size)
    hair.occlude(ms)
    cap["frame"] = None
    return sh, sk, ms


def build(b=None, st=None):
    st = st or WEAR["crowd_boy_a"]
    if isinstance(st, G.Style):
        return G.build(b, st)
    sh, _, ms = compose(st)
    ch, out = (hair.chains(ms, st.chains) if st.chains else {}), []
    for name, layers, ink, color in (("hair_cap", ("scalp",), st.ink_w * bool(st.fade), st.ink), ("hair", ("bang", "side", "top", "mid", "nape", "bun", "tuft"), st.ink_w, st.ink), ("hair_ahoge", ("ahoge",), st.ink_w, st.ink),
                                     ("hair_wisp", ("wisp",), st.ink_w * .35, st.dark)):
        ids = [i for i, m in enumerate(ms) if m["lock"].layer in layers]
        if not ids:
            continue
        g = [ms[i] for i in ids]
        v, f = mesh.join([(m["v"], m["f"]) for m in g])
        nm = np.concatenate([hair.shading(getattr(m["lock"], "on", None) or sh, m, .94 if m["lock"].name[:4] in ("tuft", "pull", "gath") or getattr(m["lock"], "tone", "") == "low" else .56) for m in g])
        out.append(hair.Strands(name, H.world(v, CHIN), f, "hair", np.concatenate([m["tex"] for m in g]), ink, color, bones={"Head": np.ones(len(v))}, springs=hair.springs(ch, ids, ms), normals=nm,
                                thin=np.concatenate([m["thin"] for m in g])))
    return out


def paint_stubble(st, m, w, h):
    """推短的发茬：底色往下渐深，上面一层顺着往下的短线。"""
    g = np.random.default_rng(7)
    W, HH = w * 2, h * 2
    c = hair.rgb(st.fade)
    y = np.linspace(0, 1, HH, dtype=np.float32)[:, None]
    col = np.tile(c, (HH, W, 1)) * (1.06 - .16 * smooth((y - .55) / .4))[..., None]
    for n, cm, k, tint in ((900, .16, .42, c * .72), (700, .12, .30, c + (1 - c) * .22)):
        a = hair.strokes(g, W, HH, 60.0, n, cm, (.05, .11), (.30, 1.0))
        col += (np.clip(tint, 0, 1) - col) * (a * k)[..., None]
    col = np.clip(col, 0, 1)
    return (col[::2, ::2] + col[1::2, ::2] + col[::2, 1::2] + col[1::2, 1::2]) / 4


def paint(st, path):
    from PIL import Image
    _, _, ms = compose(st)
    img = np.tile(hair.rgb(st.dark), (st.size, st.size, 1))
    fade = replace(st, **{**dye(st.fade), "tip": st.fade}) if st.fade else st
    other = {"low": fade, "grey": replace(st, **dye(st.grey, .30)) if st.grey else st}
    if st.fade:                                                                       # 寸头的簇又短又密，描深了就成鱼鳞
        m = hair.rgb(st.mid)
        st = replace(st, dark=_hex(m * .93), line=_hex(m * .82), tip=_hex(m * 1.05), gloss=_hex(m * 1.14))
    for i, m in enumerate(ms):
        x, y, w, h = m["rect"]
        L = m["lock"]
        if L.name[:7] == "bang_in":                                                    # 分缝拱起来的地方太窄，天使环落在上面像根白线
            m = {**m, "lock": replace(L, name="over_in")}
        if L.layer == "scalp":                                                        # 俯视时发旋和分缝里会露出底帽，太黑就像个洞
            other["cap"], L.tone = replace(st, dark=_hex(hair.rgb(st.dark) * .55 + hair.rgb(st.mid) * .75)), "cap"
        a = paint_stubble(st, m, w, h) if L.layer == "scalp" and st.fade else hair.paint_lock(other.get(getattr(L, "tone", ""), st), m, w, h, 40 + i) * (1 + .11 * (math.sin(i * 2.4) * .5) * (L.layer != "scalp" and L.name[:4] != "over"))      # 相邻的束深浅错开，短发才分得出层
        img[y - 5:y + h + 5, x - 5:x + w + 5] = np.pad(a, ((5, 5), (5, 5), (0, 0)), mode="edge")
    Image.fromarray((np.clip(img, 0, 1) * 255 + .5).astype("uint8"), "RGB").save(path)
    return path


def mats(texdir, st=None):
    st = st or WEAR["crowd_boy_a"]
    if isinstance(st, G.Style):
        return G.mats(texdir, st)
    os.makedirs(texdir, exist_ok=True)
    return {"hair": Mat("#FFFFFF", st.shade, paint(st, texdir + "/hair.png"), kind="hair", edge=.44)}


# ---- 谁剪什么 -----------------------------------------------------------------------------------------
COLORS = {                                                                            # 路人各三种，第一种是默认；前两个人的是 (名字, 发色)
    "crowd_boy_a": (("黑", G.BLACK), ("茶棕", G.BROWN), ("栗", G.CHESTNUT)),
    "crowd_boy_b": (("茶棕", G.BROWN), ("黑", G.BLACK), ("亚麻", G.LINEN)),
    "crowd_office_m": ("#3A3433", "#5A443A", "#6C6A6E"),
    "crowd_casual_m": ("#94704E", "#4C3E3A", "#6A4038"),
    "crowd_staff_m": ("#5E4A42", "#3C3431", "#8E7862"),
}

WEAR = {
    **DRAWN,
    "gardener": look("#8F7560", Cut("buzz", body=(.36, .36, .40, .42), seed=2), chains=0, fade="#705A4A", ink="#4E3C32", ink_w=.0006,
                     hairline=((0, 15.6), (30, 15.2), (46, 14.4), (58, 12.6), (68, 10.8), (76, 8.6), (84, 7.8), (90, 9.2), (99, 9.3), (106, 7.6), (118, 6.0), (145, 5.6), (180, 5.4))),
    "librarian": look("#8C6A5A", Cut("sweep", part=-2.6, bangs=(3.6,), body=(1.04, 1.0, 1.0, 1.0), temple=(None, None), ear=(None, 3.2), crown=(8.0, .15, 40, 5.4, 6.6), crown_from=100, mid=(4.4, 40, 4.4), nape=(1.4, 34, 3.2), over=(6, .9, 80),
                                     ahoge=(.0, .9), seed=4)),
    "boutique_staff": look("#CBB8A6", Cut("curtain", bangs=(6.4,), body=(.95, 1.0, .95, .95), temple=(None, None), ear=(None, None), crown=(8.6, .1, 42, 5.0, 6.4), crown_from=110, mid=(5.0, 38, 4.0), nape=(2.2, 32, 2.8), over=(8, .85, 82), seed=7)),
    "crowd_office_m": look(COLORS["crowd_office_m"][0], Cut("side", part=-2.8, bangs=(), body=(.66, .92, .8, 1.02), temple=(None, None), ear=(None, None), crown=(9.4, .05, 14, 3.8, 6.2), crown_from=95, mid=(6.6, 12, 3.2), nape=(4.0, 10, 2.0), over=(0, 1, 0),
                                                            wisps=0, seed=11), chains=0),
    "crowd_casual_m": look(COLORS["crowd_casual_m"][0], Cut("up", body=(.62, .7, .85, .95), temple=(None, None), ear=(10.4, 10.4), crown=(10.2, .2, 58, 4.8, 5.6), mid=(6.8, 38, 3.8), nape=(3.8, 26, 2.4), over=(7, .8, 86), wisps=0, seed=12), chains=0),
    "crowd_staff_m": look(COLORS["crowd_staff_m"][0], Cut("sweep", part=2.4, bangs=(8.6,), body=(.82, .9, .88, .92), temple=(None, None), ear=(None, None), crown=(9.4, .1, 32, 4.6, 6.0), crown_from=100, mid=(6.2, 26, 3.8), nape=(3.4, 20, 2.4), over=(4, .8, 70),
                                                          wisps=0, seed=13), chains=0),
}


def recolor(who, n=0):
    """路人换发色。手绘发片的给全部几种 {名字: (base, shade)}，写进 variants；老发束的给第 n 种发色的 Style。"""
    st = WEAR[who]
    if isinstance(st, G.Style):
        return {k: (c, G._by(c, st.shade)) for k, c in COLORS[who]}
    return replace(st, **dye(COLORS[who][n]))
