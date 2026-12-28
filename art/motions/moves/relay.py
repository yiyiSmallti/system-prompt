"""第零基站门口：扶着扫帚站着；把灯芯捧在手心里。"""
from k import *
from .work import BROOM, BROOM_L, _grab

# 扫帚立在身前，帚头着地，杆子靠进右肩窝。女生两手一上一下抱着杆子，下巴快碰到杆头；站一会儿抬头看看门，手指在杆子上挪一挪，又低下头去。男生右手扶着杆子，左手搭在右手上，重心歪在一条腿上。
@move("HoldBroom", sex="fm", pose="hold_broom", who=("crowd_girl_a", "crowd_boy_a"), held=[BROOM], talk="hold_broom", face=((0, "neutral"), (3.4, "gentle"), (6.6, "neutral")))
def hold_broom(b):
    f, G = b.f, b.grip("broom_bamboo"); tall = 1.012 if f else .985
    up = (.12, .99, -.10) if f else (.05, 1, -.03)
    def on(q, x, z, along=.155, up=up):
        """右手握的那一处在 x、z，左手沿着杆子往上 along 米。"""
        u = unit(V(*up)); p = V(x, tall * u[1], z)
        return q.but(R=_grab(b, BROOM, p, up, (-.96, .05, -.28), (.55, -1, -.25), G), L=_grab(b, BROOM_L, p + u * along, up, (.74, -.05, -.67), (.45, -1, -.15), G))
    s = b.stand.but(hips=(.006, -.004, .004), pelvis=(1, -2, -.6), spine=(2, -3, .6), head=(6, 5, 4)) if f else b.stand.but(hips=(-.010, -.005, .004), pelvis=(0, 3, .8), spine=(1, 4, -.8), head=(3, -6, -3))
    a = on(s, .070, .212) if f else on(s, .110, .225, .13)
    look = a.but(head=(-3, -14, -3) if f else (-4, 14, 3)); down = a.but(head=(13, 4, 6) if f else (9, -4, -4), spine=(4, -3, .6) if f else (3, 4, -.8))
    grip = on(s.but(head=(9, 5, 5)), .070, .212, .185) if f else a.add(head=(1, 2, 0))
    return Loop(9.6, [K(0, a), K(2.2, a.add(head=(1, -1, 1))), K(3.1, look), K(4.6, look.add(head=(1, -3, -1))), K(5.4, a), K(6.0, grip), K(6.9, down), K(8.2, down.add(head=(1, 1, 0)))],
                alive(.7), lag=dict(arms=0, grips=0, head=-.05))

# 手心里捧着一截会发光的玻璃管。左手托着，右手兜在底下，低头看着它；它忽然震两下，手跟着一缩，拢紧，抬眼看对面的人，又低下头去。
CORE = Held("core_tube", "L", (0, -.043, .0145), (0, 0, 0))
@move("HoldCore", pose="hold_core", who="crowd_girl_a", held=[CORE], talk="hold_core", face=((0, "down"), (3.05, "surprised"), (3.9, "concerned"), (6.6, "down")))
def hold_core(b):
    L = Arm("root", (.070, 1.078, .262), (.35, -1, -.20), (-.96, .02, .27), (-.10, .97, -.20), Grip(.24, .28, .33, .38, .30, .20, -.45))
    R = Arm("root", (.086, 1.046, .262), (.40, -1, -.25), (-.95, .06, .30), (-.10, .97, -.20), Grip(.30, .34, .38, .42, .28, .20, -.45))
    s = b.stand.but(hips=(0, -.004, .002), pelvis=(1, 0, 0), spine=(4, 0, 0), head=(19, -2, 3), L=L, R=R)
    tight = s.but(spine=(2, 0, 0), head=(13, -2, 1)).add(L=(0, .016, -.022), R=(0, .016, -.022))
    face = s.but(spine=(2, 0, 0), head=(-1, 3, 2)); shake = lambda k: tight.add(L=(.004 * k, .003, 0), R=(-.004 * k, .003, 0))
    return Loop(9.0, [K(0, s), K(2.0, s.add(head=(1, 1, 1))), K(3.0, s), K(3.10, shake(1), "out"), K(3.18, shake(-1)), K(3.26, shake(1)), K(3.36, tight), K(3.70, shake(1)), K(3.78, shake(-1)), K(3.88, tight), K(5.0, face), K(6.3, face.add(head=(1, -2, 0))), K(7.4, s)],
                alive(.6), lag=dict(arms=0, head=-.05, spine=0))

# 站在电车门边，右手整只贴在车窗玻璃上，往外看着夜里的海。玻璃在脚前头 0.38 米（1.62 米的人）。远处有灯慢慢挪过去，眼睛跟着走，手指在玻璃上按一按，又松开。
@move("HandGlass", sex="fm", pose="hand_glass", who=("crowd_girl_a", "crowd_boy_a"), talk="hand_glass", face=((0, "gentle"), (4.2, "think"), (7.4, "gentle")))
def hand_glass(b):
    f = b.f; flat_ = lambda k: Grip(.03 + k, .03 + k, .05 + k, .08 + k, .10, .15, .55)
    R = Arm("root", (.170, 1.300, .357) if f else (.185, 1.292, .357), (.45, -1, -.10) if f else (.60, -1, -.10), (.10, .99, .02), (.02, -.02, 1), flat_(0), 1)
    s = (b.stand.but(hips=(-.006, -.008, .006), pelvis=(1, 2, .8), spine=(3, -3, -.8), head=(-7, 4, 4), R=R) if f else
         b.stand.but(hips=(.010, -.004, .008), pelvis=(1, 1, -.8), spine=(2, -3, .8), head=(-8, 5, -3), R=R))
    near = s.add(hips=(0, 0, .008), spine=(1, 0, 0), head=(1, -10, 1)); press = near.but(R=R.but(grip=flat_(.05))).add(head=(1, -3, 0))
    return Loop(10.0, [K(0, s), K(2.2, s.add(head=(-1, -3, .5))), K(4.4, near), K(5.6, near.add(head=(0, -3, 0))), K(6.2, press), K(6.9, near.add(head=(1, -2, 0))), K(8.4, s.add(head=(1, 2, -1)))],
                alive(.6), lag=dict(arms=0, grips=0, head=-.05))
