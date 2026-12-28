"""捧着一盏河灯站着、慢慢走。"""
from k import *

# 左手平托着灯底，右手在旁边拢着，替那点火挡风，肘贴着肋边，低头看着光。来了一阵风：右手挪到前头去护住，人跟着往灯上弓，屏着气；过去了，松一口气，抬眼看一下路，又低头看灯。
# 灯放在左掌心里，掌心怎么歪灯怎么歪，左手不能动作大。走起来上半身照旧。男生脚站开一些，灯端得低一点，风来的时候是侧过肩膀去挡。
def _light(b):
    s = b.stand; low = 0 if b.f else -.016
    L = Arm("root", (.108, 1.080 + low, .246), (.30, -1, -.15), (-.93, .02, .36), (-.12, .97, -.21), Grip(.09, .12, .16, .21, .15, .20, -.45))
    R = Arm("root", (.128, 1.120 + low, .236), (.45, -1, -.30), (-.20, .34, .92), (-.94, .12, -.30), Grip(.16, .20, .25, .31, .18, .40, -.45))
    a = s.but(spine=(3, 2, .6), head=(15, -3, 6), L=L, R=R)
    guard = a.but(spine=(6, -4, -1.2) if b.f else (6, -9, -1.5), head=(17, 3, -3), R=Arm("root", (.108, 1.146 + low, .330), (.70, -1, -.05), (-.72, .52, .46), (-.42, -.02, -.91), Grip(.12, .15, .19, .25, .16, .45, -.40), 3), L=L.but(shrug=3))
    ahead = a.but(spine=(1, 3, .4), head=(2, -7, 4))
    return Loop(9.0, [K(0, a), K(2.4, a.add(head=(1, 1, 0))), K(2.85, guard, "out"), K(4.3, guard.add(head=(1, 0, -1), spine=(.6, 0, 0))), K(5.0, a.add(head=(-2, 0, 1), spine=(-1, 0, 0))), K(5.9, a), K(6.5, ahead), K(7.4, ahead.add(head=(0, -3, 0))), K(8.1, a)],
                alive(.7), lag=dict(arms=0, head=-.05, spine=0))

LIGHT = Held("paper_lantern", "L", (0, .012, .010), (-21.2, 104.3, 88.8))
for _s, _w, _f in (("f", "crowd_girl_b", "gentle"), ("m", "crowd_boy_a", "gentle")):
    move("HoldLight", sex=_s, who=_w, pose="hold_light", walks=True, talk="hold_light", held=[LIGHT], face=((0, _f), (2.7, "focus"), (4.7, "relief"), (6.2, "neutral"), (7.8, _f)))(_light)
