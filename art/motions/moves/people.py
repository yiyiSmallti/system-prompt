"""街上、校园里的路人：八样站着的样子（循环）和四个小动作（一次性），一条街上才不会人人同一副站姿。
都立直了站，平常、动得少；各人的样子靠脚、手和头。换重心只挪一只脚，另一只钉在地上。"""
from k import *

def pose(name, sex, **k): return move(name, sex=sex, who="crowd_girl_b" if sex == "f" else "crowd_boy_a", **k)


# 两手背在身后，女生左手握着右手：歪着头站，踮起来往前晃，又坐回脚跟上翘起脚尖，晃一个半来回；左脚绕到右脚后面点着，探出身子歪头看。
@pose("HandsBack", "f", pose="hands_back", face=((0, "gentle"), (6.4, "smile"), (9.4, "gentle")))
def hands_back(b):
    L = Arm("hips", (.066, .020, -.122), (.6, .2, -1), (-.86, -.45, -.22), (-.10, .35, -.93), Grip(.60, .66, .72, .78, .30, -.2, -.8), -2)
    R = Arm("hips", (.062, .038, -.158), (.2, -.2, -1), (-.78, -.62, .12), (-.10, -.20, -.97), Grip(.16, .20, .25, .31, .32, .6, -.85), -2)
    s = b.stand.but(hips=(-.006, -.008, .002), pelvis=(2, -4, .4), spine=(-3, 8, -.4), head=(0, -9, 12), l=Leg(.042, -.026, 3, 0, -.04), r=Leg(.056, .060, 26, 0, .05), L=L, R=R)
    toes = s.but(hips=(0, .034, .028), pelvis=(1, 0, .4), spine=(-4, -2, -.3), head=(-6, -5, -3), l=s.l.but(heel=28), r=s.r.but(heel=26)); heels = s.but(hips=(0, -.003, -.034), pelvis=(7, 0, .4), spine=(6, -1, -.3), head=(3, 6, 7), l=s.l.but(heel=-18), r=s.r.but(heel=-16))
    flat = toes.but(hips=(0, -.010, -.002), pelvis=(4, 0, .4), spine=(1, -1, -.3), head=(-2, 1, 2), l=s.l, r=s.r)      # 晃过中间脚掌放平的那一下，膝盖松一点
    peek = s.but(hips=(.012, -.011, -.016), pelvis=(10, 5, -.8), spine=(22, 11, .2), head=(-3, -9, -13), l=Leg(-.040, -.105, -8, 40, .10))
    return Loop(11, [K(0, s), K(1.3, s.add(head=(1, 3, 1))), K(2.3, toes), K(2.85, flat, go=True), K(3.4, heels), K(3.95, flat.add(head=(0, 5, 0)), go=True), K(4.5, toes.add(head=(0, 12, 2))), K(5.4, s), K(6.0, step(s, peek, "l"), go=True), K(6.7, peek), K(9.0, peek.add(spine=(1, 1, 0), head=(-1, -5, -1))), K(9.6, step(peek, s, "l"), go=True), K(10.3, s)], alive(.7), lag=dict(arms=0))


# 男生右手握着左手腕背在身后，像在等人、看展：站定；右脚上半步凑近了看，头跟着字走；退回来，仰头看看天。
@pose("HandsBack", "m", pose="hands_back")
def hands_back_m(b):
    L = Arm("hips", (.010, .072, -.113), (1, -.1, -.6), (-.75, -.66, .05), (.05, .1, -1), Grip(.68, .72, .76, .80, .45, .6, -.75))
    R = Arm("hips", (.070, .060, -.077), (1, -.1, -.6), (-.96, -.27, -.08), (.03, .18, -.98), Grip(.41, .50, .58, .64, .56, .47, -.45))
    s = b.stand.but(hips=(.002, -.0055, .012), pelvis=(-3, -4, -.6), spine=(-1, 2, .4), head=(-1, 2, -3), l=Leg(.104, .050, 26, 0, .16), r=Leg(.090, -.038, 4, 0, .06), L=L, R=R)
    near = s.but(hips=(-.004, -.010, .050), pelvis=(6, 6, .8), spine=(15, 14, -.6), head=(5, 28, 6), r=Leg(.108, .118, 22, 0, .18)); sky = s.but(hips=(-.008, -.008, .006), pelvis=(-2, -5, .4), spine=(-1, -5, -.2), head=(-20, -14, -5), r=s.r.but(heel=9))
    return Loop(12, [K(0, s), K(1.8, s.add(head=(0, 4, 1))), K(2.4, step(s, near, "r"), go=True), K(3.1, near), K(4.4, near.add(head=(0, -9, -2), spine=(1, -3, 0))), K(5.8, near.add(head=(0, 0, 1))), K(6.5, step(near, s, "r"), go=True), K(7.2, s), K(8.2, sky), K(10.4, sky.add(head=(1, 9, 3)))], alive(.7), lag=dict(arms=0))


# 一手叉腰看着前面的热闹。女生左手叉腰、右脚往外站着点点头；右脚收到身后点着，右手搭到裙子前面，头歪过去又点一下。
@pose("HandHip", "f", pose="hand_hip")
def hand_hip(b):
    s = b.stand.but(hips=(-.010, -.0085, .004), pelvis=(1, 5, 1.4), spine=(-2, -3, -1.3), head=(-3, -5, 4), l=Leg(.044, -.014, 10), r=Leg(.070, .070, 16, 0, .06), L=Arm("hips", (.157, .100, -.022), (1, .05, -.55), (-.34, -.42, .84), (-.90, -.18, -.40), Grip(.30, .30, .31, .34, .20, .2, -.75), 3),
                    R=b.stand.R.but(at=(.060, -.350, .118)))
    tilt = s.but(hips=(-.004, -.0085, .000), pelvis=(2, -6, .4), spine=(1, 11, -.2), head=(0, 12, -7), r=Leg(.046, -.095, 4, 38, -.16), R=Arm("hips", (.130, .032, .150), (.7, 0, -1), (-.48, -.86, .10), (-.33, .06, -.94), Grip(.14, .18, .23, .29, .22, .5, -.8)))
    nod = lambda p, k=1: p.add(head=(8 * k, 0, 0), spine=(1, 0, 0))
    return Loop(11, [K(0, s), K(1.2, s.add(head=(-2, 0, 0))), K(1.5, nod(s)), K(1.8, s.add(head=(1, 0, 0))), K(2.1, nod(s, .7)), K(2.6, s), K(4.4, s.add(head=(0, -6, 1))), K(5.0, step(s, tilt, "r").add(r=dict(y=.015)), go=True), K(5.7, tilt), K(7.4, tilt.add(head=(-2, -3, 0))), K(7.7, nod(tilt, .5)), K(8.1, tilt), K(9.2, tilt.add(head=(0, 2, 1))), K(9.8, step(tilt, s, "r").add(r=dict(y=.015)), go=True), K(10.4, s)], alive(.7))


# 男生右手叉腰、左脚迈开：挺着胸看，「嗯」地点一下头；左脚往旁边一撇，换个角度接着看，又点两下。
@pose("HandHip", "m", pose="hand_hip")
def hand_hip_m(b):
    s = b.stand.but(hips=(.008, -.0055, .006), pelvis=(-3, -6, -1.2), spine=(0, 3, 1), head=(-2, 4, -4), r=Leg(.092, -.022, 5, 0, .06), l=Leg(.118, .070, 24, 0, .22), R=Arm("hips", (.194, .106, -.026), (1, .05, -.50), (-.51, -.46, .73), (-.81, -.04, -.58), Grip(.27, .33, .43, .44, .20, .35, -.55), 3),
                    L=b.hang.but(at=(.086, -.364, .070), fingers=(.02, -1, .12), palm=(-1, 0, -.35), grip=Grip(.19, .25, .32, .40, .25, .5, -.7)))
    turn_ = s.but(hips=(.010, -.0055, .002), pelvis=(-1, -13, -.4), spine=(4, -16, .4), head=(3, -32, 3), l=Leg(.150, .052, 38, 0, .24), L=s.L.but(at=(.056, -.366, .084), fingers=(-.06, -1, .26), palm=(-.92, 0, -.42)))
    return Loop(11, [K(0, s), K(1.6, s.add(head=(-3, 0, 0))), K(1.95, s.add(head=(8, 0, 1), spine=(2, 0, 0))), K(2.4, s), K(4.2, s.add(head=(0, 8, 1))), K(4.8, step(s, turn_, "l"), go=True), K(5.5, turn_), K(7.2, turn_.add(head=(-3, 3, 0))), K(7.5, turn_.add(head=(5, 2, 0))), K(7.85, turn_.add(head=(-1, 2, 0))), K(8.15, turn_.add(head=(4, 2, 0))), K(8.6, turn_), K(9.4, turn_.add(head=(-2, 4, 0))), K(10.0, step(turn_, s, "l"), go=True), K(10.6, s)], alive(.7))


# 右手横过来握着左胳膊肘，左手搭在裙子前面，有点拘谨：内八站着，看着旁边的地，手在袖子上搓两下；左脚跟抬起来往里一扭，手滑到上臂，抬眼往另一边望一望，又把眼睛收回来。
@pose("HoldElbow", "f", pose="hold_elbow", face=((0, "shy"), (5.2, "neutral"), (8.6, "shy")))
def hold_elbow(b):
    hold = lambda at, f, p: Arm("chest", at, (1, -1.5, .65), f, p, Grip(.30, .37, .42, .46, .22, .45, -1.0))
    s = b.stand.but(hips=(-.004, -.007, .002), pelvis=(3, 4, .8), spine=(3, 2, -.7), head=(2, 12, 6), l=Leg(.046, -.008, -3, 0, -.08), r=Leg(.050, .044, -13, 0, -.13),
                    L=Arm("chest", (.086, -.305, .172), (.75, -.3, -.6), (-.28, -.96, .06), (-.55, .10, -.83), Grip(.18, .23, .29, .36, .24, .5, -.75)), R=hold((-.135, -.169, .136), (-.89, .21, -.41), (.37, -.23, -.90)))
    away = s.but(hips=(.008, -.007, .002), pelvis=(3, -3, -.6), spine=(1, -3, .5), head=(1, -18, -4), l=Leg(.052, .030, -16, 28, -.26), R=hold((-.138, -.133, .119), (-.84, .31, -.45), (.48, .02, -.88)))
    return Loop(11, [K(0, s), K(1.8, s.add(head=(1, 3, 1))), K(4.4, s.add(head=(-1, -2, 0))), K(4.95, step(s, away, "l"), go=True), K(5.6, away), K(6.9, away.add(head=(-2, -7, 0))), K(8.4, away.add(head=(5, 4, -1))), K(9.0, step(away, s, "l").add(R=(0, -.018, .012)), go=True), K(9.7, s)], alive(.8), pulse((2.4, 2.95), .42, R=(-.001, .020, -.002)), lag=dict(arms=0))


# 两手插兜，左手插到底，右手拇指留在兜外：左脚伸出去拿脚尖往外、往里各蹭一下地，踢开一颗小石子，低头看着；收回来，抬头看天，脚跟支着地往后一仰，耸一下肩。
@pose("Pockets", "m", pose="pockets", pocket="LR")
def pockets(b):
    s = b.stand.but(hips=(.006, -.0055, .012), pelvis=(-3, -5, -1), spine=(4, 4, .8), head=(1, 6, -4), r=Leg(.092, -.022, 14, 0, .08), l=Leg(.112, .070, 24, 0, .20),
                    L=POCKET.but(at=(.102, .010, .004), elbow=(1, .1, -.55)), R=Arm("hips", (.127, .054, .008), (.45, 0, -1.5), (-.16, -1, .14), (-.97, .12, -.20), Grip(.30, .31, .32, .33, .10, .35, -1.0), 2))
    toe = s.but(hips=(.010, -.008, -.004), pelvis=(-1, -4, -1.2), spine=(7, 2, .8), head=(13, -6, -3), l=Leg(.104, .140, 8, 26, -.06)); at = lambda x, z, yaw, y=0: toe.but(l=Leg(.104 + x, .140 + z, 8 + yaw, 26, -.06, y))
    sky = s.but(hips=(-.002, -.0055, .006), pelvis=(-3, 2, .5), spine=(0, -2, -.4), head=(-19, -16, 5), l=Leg(.100, .020, 30, 0, .16)); rock_ = sky.but(hips=(-.002, -.003, -.030), pelvis=(1, 2, .5), spine=(2, -2, -.4), head=(-14, -10, 4), l=sky.l.but(heel=-17), r=s.r.but(heel=-15))
    return Loop(12, [K(0, s), K(1.4, s.add(head=(0, 5, 1))), K(1.9, step(s, toe, "l"), go=True), K(2.4, toe), K(2.68, at(.018, .010, 8, .028), go=True), K(3.02, at(.026, -.006, 18)), K(3.36, at(.010, .012, 2, .030), go=True), K(3.68, at(-.012, .002, -12)), K(3.92, at(-.008, -.014, -4, .028), go=True), K(4.12, at(-.008, -.040, 0, .032), go=True), K(4.3, at(-.010, .110, -2, .055), go=True), K(4.6, at(-.002, .010, 0, .020), go=True), K(4.85, toe), K(5.5, toe.add(head=(-10, 4, 0))),
                     K(6.05, step(toe, sky, "l").add(l=dict(y=.02)), go=True), K(6.7, sky), K(7.6, rock_), K(8.4, rock_.add(head=(0, 4, 0))), K(9.1, sky.add(head=(1, 6, -2))), K(10.0, step(sky, s, "l"), go=True), K(10.7, s)], alive(.8), pulse(7.8, .9, shrug=11), lag=dict(arms=0))


# 两手并排提着书包，挂在身前膝盖上面，右手那头高一点：乖乖站着等；左膝抬起来往前一顶，书包荡两下；挪开脚，书包甩到左边，往街那头望。
BAG, HANDLE = Held("bag_school", "R", (-.036, -.014, .0080), (1, 180, -156)), Grip(1.0, 1.05, 1.08, 1.15, .85, 1.0, .8)      # 提手宽，右手握着靠右的一截，给左手留出地方；拳头攥紧时 spread 写正的才并得拢
@pose("HugBag", "f", pose="hug_bag", talk="hug_bag", held=[BAG], face=((0, "neutral"), (3.2, "gentle"), (6.0, "neutral")))
def hug_bag(b):
    def bag(p, a=6, side=-.008, roll=5):       # 书包往前荡 a 度；side 整个挪到左边多少；roll 右手那头高几度
        c, d = math.cos(math.radians(a)), math.sin(math.radians(a)); q = mul(about(-280 * side, Y), about(roll, Z)); r = lambda *v: tuple(turn(q, V(*v)))
        return b.join(p.but(R=Arm("hips", (0.094 - side, 0.072 + .0007 * roll, 0.186), (1.1, .1, -.2), r(-.41, -.91 * c, .91 * d), r(0, -d, -c), HANDLE, 1)), BAG, elbow=(.9, -.3, -.6), on="hips", grip=HANDLE)
    s = b.stand.but(hips=(-.002, -.006, .000), pelvis=(2, 2, .4), spine=(0, 0, -.4), head=(1, -4, 5), l=Leg(.046, -.018, 11, 0, -.04), r=Leg(.046, .054, 3, 0, -.08))
    knee = s.but(hips=(.012, -.008, -.006), pelvis=(0, 5, .2), head=(5, 0, 3), l=Leg(.050, .050, -4, 38, -.16, .056)); down = knee.but(l=Leg(.050, -.010, -4, 44, -.16)); away = s.but(hips=(.004, -.007, .002), pelvis=(3, -4, -.5), spine=(1, -6, .4), head=(-3, 18, -5), l=Leg(.056, .062, 14, 0, .02))
    return Loop(12, [K(0, bag(s)), K(1.6, bag(s.add(head=(-2, 6, 1)))), K(2.9, bag(s.add(head=(3, 2, 0)))), K(3.34, bag(knee, 20)), K(3.56, bag(down.add(l=dict(y=.012)), 24)), K(3.92, bag(down, 0)), K(4.24, bag(down, 11)), K(4.7, bag(s.add(head=(0, 2, -1)), 5)), K(5.3, bag(step(s, away, "l"), 9, .030, 0), go=True), K(6.0, bag(away, 4, .062, -5)), K(6.5, bag(away.add(head=(0, 2, 0)), 7, .058, -5)), K(7.8, bag(away.add(head=(0, 6, 1)), 6, .060, -5)), K(9.3, bag(away.add(head=(1, -7, 1)), 6, .060, -5)), K(10.0, bag(step(away, s, "l"), 9, .030, 0), go=True), K(10.7, bag(s))], alive(.8), lag=dict(arms=0))


# 站着看书，左手从底下托着书脊。女生右手扣着书的下角；从右下角捏起一页，翻过去，顺着书缝压平；看着看着把书放低一点，抬头想了想。
# 男生右手摸着下巴，翻一页又摸回去；抬起头，食指在太阳穴上点两下，琢磨刚才那一句。
PAGES, UNDER, NIP = Take("book_open"), Grip(.08, .10, .14, .20, .22, .10, -.15), Grip(.46, .50, .58, .66, .35, 1.0, -.3)      # 摊开的书；托着书脊的手；捏着页角的手
@move("ReadStand", sex="fm", who=("crowd_girl_b", "crowd_boy_a"), pose="read_stand", held=[PAGES], face=((0, "focus"), (7.0, "think"), (10.4, "focus")))
def read_stand(b):
    R = lambda at, out, f, p, g: Arm("chest", at, (out, -1, -.4), f, p, g)
    corner, lift, turn_, over, flat_ = R((.180, -.211, .066), .5, (-.45, .22, .86), (-.18, .93, -.33), NIP), R((.167, -.172, .074), .6, (-.55, .35, .76), (-.45, .78, -.44), NIP), R((.133, -.052, .107), .7, (-.70, .50, .51), (-.70, -.60, -.38), NIP), R((.030, -.050, .125), .8, (-.81, .29, .51), (-.11, -.87, .48), Grip(.30, .34, .40, .46, .30, .8, -.4)), R((.084, -.100, .159), .8, (-.75, .40, .53), (.09, -.80, .60), Grip(.10, .12, .15, .20, .22, .4, -.6))
    if b.f:
        s = b.stand.but(hips=(-.004, -.006, .000), pelvis=(2, 2, .4), spine=(3, 0, -.4), head=(12, 3, 3), l=Leg(.046, -.020, 13), r=Leg(.042, .050, 1, 0, -.07), L=Arm("chest", (-.004, -.215, .185), (.6, -1, -.25), (-.22, .61, .76), (-.03, .78, -.63), UNDER), R=R((.200, -.181, .119), .7, (-.40, .16, .90), (-.70, .58, -.42), Grip(.14, .16, .17, .20, .28, .9, -.8)))
        up = s.but(hips=(.004, -.007, .000), pelvis=(2, -3, -.4), spine=(1, -5, .3), head=(-4, -18, -5), l=Leg(.050, -.085, 2, 36, -.18)).but(R=Arm("head", (.052, -.100, .116), (.55, -1, .10), (-.62, .76, -.20), (-.30, -.40, -.87), Grip(.18, .66, .76, .82, .25, .3, -.3))).add(L=(.010, -.040, -.030)); back = R((.205, -.205, .075), .5, (-.45, .22, .86), (-.40, .84, -.36), SOFT)
    else:
        chin = Arm("head", (.070, -.092, .098), (.65, -1, .10), (-.70, .60, -.10), (-.05, -.35, -.92), Grip(.40, .62, .72, .80, .10, 0))
        s = b.stand.but(hips=(.004, -.0055, .008), pelvis=(-2, -5, -.8), spine=(4, 3, .6), head=(11, 5, 4), l=Leg(.114, .064, 26, 0, .22), r=Leg(.090, -.024, 4, 0, .06), L=Arm("chest", (-.004, -.227, .172), (.6, -1, -.25), (-.22, .61, .76), (-.03, .78, -.63), UNDER), R=chin)
        up = s.but(hips=(.002, -.0032, -.026), pelvis=(-2, 4, .6), spine=(1, -4, -.4), head=(-7, -14, -3), l=Leg(.142, -.058, 34, 0, .22), R=Arm("head", (.128, -.040, .088), (.75, -1, .10), (-.42, .90, -.05), (-.70, -.32, -.64), Grip(.22, .66, .76, .82, .35, .5, -.3))).add(L=(0, -.045, -.015)); back = R((.150, -.050, .130), .7, (-.62, .66, .42), (-.30, -.45, -.84), SOFT)
    page = lambda R, turn=0: s.but(R=R).add(head=(1, turn, 0)); mid = lambda p, q: step(p, q, "l", **(dict(R=back) if b.f else {}))      # 手从书角外面绕过去，不从书里穿
    return Loop(12, [K(0, s), K(1.5, s.add(head=(1, -6, 0))), K(2.2, s.add(head=(1, 2, 0))), K(2.8, page(corner, 4)), K(2.95, page(corner.move(y=.004), 4)), K(3.22, page(lift, 3), go=True), K(3.52, page(turn_), go=True), K(3.86, page(over, -4)), K(4.3, page(flat_, -5)), K(4.75, page(back, -2), go=True), K(5.3, s), K(6.4, s.add(head=(1, -5, 0))), K(7.0, mid(s, up), go=True), K(7.7, up), K(9.6, up.add(head=(1, 8, 2))), K(10.3, mid(up, s), go=True), K(11.0, s)], alive(.6), pulse((8.4, 8.7), .16, gripR=(-.22 if b.m else 0, 0, 0, 0, 0, 0, 0)), lag=dict(arms=0))


# 端着纸杯站着，喝一口，看看街。女生两手捧着，左手托着杯底，暖着手；喝完眯眼缓一口气，挪开脚往街上看。
CUP = Take("cup_paper", at=(-.018, -.025, .035), boy=(-.018, -.018, .037))      # 杯子坐进掌心，四指才弯得过去；拇指收到 2.2 从杯子背面绕，不扎进杯子
@pose("DrinkStand", "f", pose="drink_stand", held=[CUP], face=((0, "gentle"), (2.2, "asleep"), (3.5, "relief"), (4.9, "gentle")))
def drink_stand(b):
    grip, under = Grip(.40, .46, .41, .37, 1.2, 2.2, -1.4), Grip(.10, .16, .20, .33, .24, .30, -.9)
    s = b.stand.but(hips=(-.004, -.0082, .002), pelvis=(3, 3, .8), spine=(1, -2, -.7), head=(5, -5, 5), l=Leg(.060, -.036, 22, 0, .02), r=Leg(.040, .046, -4, 0, -.10),
                    R=Arm("chest", (.081, -.114, .172), (.6, -1, -.3), (-.51, 0, .86), (-.86, 0, -.51), grip), L=Arm("chest", (.057, -.182, .172), (.6, -1, -.2), (-.91, .17, .38), (-.05, .86, -.51), under))
    sip = s.but(spine=(0, -1, -.6), head=(-4, -1, 3), R=Arm("head", (.073, -.054, .135), (.55, -1, -.05), (-.56, .46, .69), (-.83, -.31, -.46), s.R.grip), L=Arm("head", (.071, -.105, .171), (.40, -1, -.05), (-.94, .27, .20), (-.08, .39, -.92), under))
    street = s.but(hips=(.004, -.009, .010), pelvis=(3, -4, -.6), spine=(1, 6, .5), head=(-2, 20, -4), l=Leg(.056, .084, 22, 0, .06), L=b.pin(b.stand, "L").L).add(R=(0, -.045, 0)); off = Arm("chest", (.090, -.240, .182), (.6, -.9, -.5), (-.78, -.38, .50), (-.45, .30, -.84), LOOSE)      # 左手离开杯底、回到杯底都从 off 过，不然会先往上顶进杯子
    return Loop(12, [K(0, s), K(1.5, s.add(head=(-1, 3, 1))), K(2.4, sip), K(3.2, sip.add(head=(-4, 0, 0))), K(4.0, s.add(head=(-3, 0, 1))), K(4.9, s.add(head=(-1, 4, 0))), K(5.6, step(s, street, "l", L=off), go=True), K(6.4, street), K(8.0, street.add(head=(0, 6, 1))), K(9.4, street.add(head=(1, -14, 2))), K(10.1, step(street, s, "l", L=off), go=True), K(10.9, s)], alive(.8), lag=dict(arms=0))


# 男生左手插兜，右手把杯子端在身侧：仰头喝一口，咽下去，杯子垂低，左脚往后撤开，看街上的人走过去。
@pose("DrinkStand", "m", pose="drink_stand", held=[CUP], pocket="L", face=((0, "neutral"), (2.3, "asleep"), (3.4, "neutral")))
def drink_stand_m(b):
    s = b.stand.but(hips=(.004, -.0055, .008), pelvis=(-2, -5, -.8), spine=(1, 3, .8), head=(0, 6, -3), L=POCKET.but(at=(.102, .010, .004)), r=Leg(.094, -.024, 5, 0, .06), l=Leg(.116, .064, 26, 0, .24), R=Arm("chest", (.133, -.155, .189), (.70, -1, -.20), (-.64, 0, .77), (-.77, 0, -.64), Grip(.46, .51, .48, .43, 1.2, 2.2, -1.4)))
    sip = s.but(spine=(-1, 2, .7), head=(-5, -1, -2), R=Arm("head", (.079, -.054, .134), (.55, -1, -.05), (-.56, .51, .65), (-.83, -.34, -.44), s.R.grip))
    street = s.but(hips=(.002, -.0045, -.028), pelvis=(-2, 4, .8), spine=(1, -5, -.6), head=(-3, -20, 3), l=Leg(.152, -.050, 42, 0, .24), R=Arm("chest", (.158, -.250, .169), (1, -1, -.3), (-.60, 0, .80), (-.80, 0, -.60), s.R.grip))
    return Loop(12, [K(0, s), K(1.5, s.add(head=(0, 5, 0))), K(2.4, sip), K(3.1, sip.add(head=(-5, 0, 0))), K(3.9, s.add(head=(1, -3, 0))), K(5.0, s.add(head=(0, -6, 1))), K(5.7, step(s, street, "l"), go=True), K(6.4, street), K(8.8, street.add(head=(0, 26, 0), spine=(0, 4, 0))), K(9.8, street.add(head=(0, 20, -2), spine=(0, 4, 0))), K(10.4, step(street, s, "l"), go=True), K(11.1, s)], alive(.8), pulse(3.75, .3, head=(3, 0, 0)), lag=dict(arms=0))


# 两手撑开报纸看：眼睛一栏一栏地扫，猛地抖一下把纸抖平；左手一低，报纸斜着放下来，从上沿抬眼看街，眼睛跟着人走过去，又缩回来看。
NEWS = Take("newspaper_open")
@pose("NewsStand", "m", pose="read_news", held=[NEWS])
def news_stand(b):
    edge = Grip(.38, .41, .40, .37, .42, .75, -1.3)      # 四指在纸外面并着压住，拇指在里面
    def paper(p, at, f, palm, roll=-4, elbows=((.45, -1, -.35), (.80, -.8, -.30))):       # roll 报纸斜几度，正的左边低
        k = about(roll, Z); r = lambda v: tuple(turn(k, V(*v))); x, y, _ = r((.050, 0, 0))
        return b.join(p.but(R=Arm("chest", at, elbows[0], r(f), r(palm), edge)), NEWS, elbow=elbows[1], along=-.05, grip=edge).add(L=(-x, y, 0))      # 男生比底子高，报纸不跟着放大，左手顺着纸往里收才捏得着边
    p = b.stand.but(hips=(.002, -.0055, .006), pelvis=(-1, -3, -.4), spine=(4, 2, .4), head=(9, 0, -2), l=Leg(.112, .040, 24, 0, .22), r=Leg(.098, -.066, 5, 10, .08))
    read = lambda **k: paper(p.add(**k), (.331, -.095, .175), (.07, -.20, .97), (-.98, .16, .10)); snap = paper(p.but(spine=(2, 0, .2), head=(3, 2, -1)), (.338, -.095, .205), (.03, .06, 1), (-.99, .16, .03)); dip = paper(p.add(head=(1, 0, 0)), (.333, -.125, .175), (.06, -.36, .93), (-.98, .16, .14))
    q = p.but(hips=(-.004, -.0055, .026), pelvis=(-1, 3, .4), spine=(3, -4, -.4), head=(-1, -16, 4), r=Leg(.110, .112, 20, 0, .14)); peek = lambda **k: paper(q.add(**k), (.336, -.152, .150), (.06, -.42, .90), (-.98, .15, .15), 9, ((.70, -.9, -.30), (.30, -1, -.25))); mid = lambda a, c: paper(step(a, c, "r").add(r=dict(y=.015)), (.334, -.130, .162), (.06, -.33, .94), (-.98, .16, .12), 2)
    return Loop(12, [K(0, read()), K(1.4, read(head=(1, 5, 0))), K(1.8, read(head=(1, -5, 0))), K(3.0, read(head=(3, 4, 0))), K(3.4, read(head=(3, -3, 0))), K(3.65, dip), K(3.8, snap, "out"), K(3.98, dip), K(4.3, read(), "over"), K(5.6, read(head=(1, 4, 0))), K(6.2, mid(p, q), go=True), K(6.8, peek()), K(8.6, peek(head=(0, 24, -4), spine=(0, 5, 0))), K(9.6, peek(head=(1, 27, -4), spine=(0, 5, 0))), K(10.3, mid(q, p), go=True), K(11.0, read())], alive(.6), lag=dict(arms=0))


# ---- 一次性的小动作：叠在别的站姿、坐姿上放，没用到的那只手钉在胸前的坐标里
def act(name, sex, act, **k): return move(name, sex=sex, who=("crowd_girl_b", "crowd_boy_a"), act=act, **k)


# 把垂到脸边的头发别到耳后：右手贴着身前抬上来，指尖拢住鬓角，顺着往后一捋，在耳朵后面停一停，再沿着脖子滑下来。
@act("FixHair", "f", "fix_hair", face="gentle")
def fix_hair(b):
    s = b.pin(b.stand, "LR"); H = lambda at, f, p: Arm("head", at, (.6, -1, .05), f, p, Grip(.25, .29, .33, .38, .60, .2, -.8), 1)
    lift = s.but(head=(3, -3, 3), R=Arm("chest", (.205, -.035, .085), (.6, -1, 0), (-.22, .96, .15), (-.75, -.05, -.65), LOOSE))
    comb = s.but(spine=(1, -1, -1), head=(4, -5, 6), R=H((.158, -.015, .108), (-.28, .96, -.09), (-.84, -.29, -.45))); over = comb.but(head=(4, -8, 7), R=H((.164, .011, .085), (-.27, .92, -.28), (-.89, -.35, -.30))); tuck = comb.but(head=(2, -10, 8), R=H((.165, -.016, .088), (-.38, .87, -.31), (-.72, -.47, -.46)))
    down = s.but(head=(0, -6, 5), R=Arm("chest", (.200, -.060, .080), (.7, -1, 0), (-.35, .92, .12), (-.80, -.20, -.55), LOOSE))
    return Keys(K(0, s), K(.30, lift, go=True), K(.56, comb), K(.80, over, go=True), K(1.0, tuck), K(1.24, tuck.add(head=(-1, 1, 1), R=(-.002, -.008, -.004))), K(1.50, down, go=True), K(2.0, s), lag=dict(arms=0, head=.02))


# 抬左腕看表：袖口往胸前一递，低下头，手腕往里转一点把表盘对着自己，看一眼。女生歪着头对了对时间；男生先把袖子往上一抖；看清了抬起头，手放下。
@act("CheckWatch", "fm", "check_watch")
def check_watch(b):
    s = b.pin(b.stand, "LR"); g = Grip(1.02, 1.09, 1.18, 1.36, 1.35, .9, .8)      # 攥紧的拳头，拇指压在食指第二节上；小指攥深些，不从宽袖口里戳出来
    if b.f: at = s.but(spine=(3, -3, -1), head=(9, -4, -8), L=Arm("chest", (.040, -.062, .205), (1, -.95, -.10), (-.90, .38, .24), (-.05, -.74, .67), g, 2)); up = at.add(L=(0, .012, 0), head=(-4, 0, 1))
    else: at = s.but(spine=(4, -5, .8), head=(15, -9, 3), L=Arm("chest", (.065, -.082, .225), (1, -.95, -.10), (-.82, .46, .35), (-.05, -.74, .67), g, 3)); up = at.but(head=(5, -5, 1), L=at.L.but(at=(.075, -.065, .225), fingers=(-.75, .62, .20)))
    look_ = at.but(L=at.L.but(palm=(-.05, -.85, .52))).add(head=(1, 0, 0))
    way_ = lambda k: s.but(head=(5, -3, 0), L=way(s.L, at.L, k, (-.35, -.10, .93), Grip(.75, .80, .86, .94, .70, .8, 0)).but(palm=(-.70, -.65, -.25), elbow=(.30, -1, -.5))).add(L=(.085, .020, .030))
    return Keys(K(0, s), K(.24, way_(.55), go=True), K(.48, up), K(.66, at), K(.80, look_), K(1.10, look_.add(head=(1, 1, -1))), K(1.28, look_.add(head=(-7, 2, 1), L=(0, -.006, 0))), K(1.52, way_(.50), go=True), K(1.9, s), lag=dict(arms=0, head=.02))


# 手搭凉棚抬头看：右手指尖领着从身侧抬上来，食指贴着眉毛平搭成一道檐，脸往左上方仰，顺着看过去（鸟、楼顶、飞机），看清了才放下来。男生手斜一点，拇指搁在眉梢上。
@act("LookUp", "fm", "look_up", face=((0, "neutral"), (.5, "surprised"), (1.0, "neutral")))
def look_up(b):
    s = b.pin(b.stand, "LR"); eaves = lambda at, e, f, p, thumb: Arm("head", at, e, f, p, Grip(.05, .06, .09, .14, thumb, .10, -.6))
    lift = s.but(head=(-4, -5, 2), R=Arm("chest", (.170, -.060, .165), (.5, -1.4, .1), (-.35, .90, .25), (-.60, -.45, -.66), LOOSE))
    see = s.but(spine=(-2, -4, -1), head=(-13, -14, 5) if b.f else (-14, -13, 3), R=eaves((.150, .078, .118), (.2, -3, .4), (-.94, .30, .16), (-.24, -.91, .35), .10) if b.f else eaves((.158, .086, .117), (.45, -3, .3), (-.94, .32, .12), (-.22, -.86, .45), 0))
    return Keys(K(0, s), K(.26, lift, go=True), K(.54, see.add(head=(-2, -2, 0))), K(.78, see), K(1.40, see.add(head=(-2, 18, -3), spine=(0, 13, 1))), K(1.70, lift.but(head=(-2, 1, 1)), go=True), K(2.1, s), lag=dict(arms=0, head=0))


# 蹲下弄鞋子。女生侧着蹲，膝盖并着朝左前、压得比胯低，左手一路按着裙子前面，右手手指勾着鞋跟：脚跟扭两下，往上一提；男生右脚后撤跪下，两手捏着左脚的鞋带绕两下，往两边一拉紧。起身。
@act("TieShoe", "fm", "tie_shoe", upper=False)
def tie_shoe(b):
    s = b.stand; layers = []
    if b.f:
        press = lambda at, e, f, p: Arm("hips", at, e, f, p, Grip(0, 0, .02, .06, .32, .5, -.9))
        half = s.but(hips=(-.006, -.250, .055), pelvis=(12, -22, 0), spine=(26, -14, 3), head=(14, -2, 6), l=Leg(.046, -.014, 24, 20, .55), r=Leg(.056, .044, -18, 28, -.60), L=press((.075, .040, .165), (.8, .1, -.7), (-.75, -.55, .37), (.10, -.72, -.69)), R=Arm("shoulder", (.066, -.345, .128), (.75, -.2, -1), (.05, -1, .35), (-.93, 0, -.36), LOOSE))
        tie = s.but(hips=(-.022, -.580, .125), pelvis=(14, -38, 2), spine=(64, 6, 12), head=(20, 26, 8), l=Leg(.046, -.014, 42, 42, .80), r=Leg(.064, .046, -36, 42, -.90), L=press((.076, .060, .228), (.68, .10, -.72), (-.90, -.30, .33), (.24, -.95, -.22)), R=Arm("root", (.177, .284, .072), (.5, .2, -1), (-.50, -.83, -.26), (-.81, .34, .48), Grip(.40, .44, .46, .46, .31, .30, -.9)))
        near = tie.but(hips=(-.022, -.440, .115), pelvis=(14, -33, 2), spine=(44, -1, 8), head=(19, 14, 7), L=press((.076, .048, .215), (.75, .10, -.65), (-.86, -.42, .30), (.20, -.90, -.38)), R=Arm("root", (.185, .460, .170), (.8, .1, -1), (-.20, -.97, 0), (-.95, .15, .25), LOOSE))
        loop = lambda k: tie.add(r=dict(heel=-5 * k, yaw=4 * k), R=(0, -.010 * k, 0), head=(k, 0, 0)); tight = tie.add(spine=(-4, 0, 0), head=(-2, 0, 0), r=dict(heel=8), R=(-.009, .018, .013)); settle = dict(R=(0, -.003, 0))
    else:
        def foot(t, T):                             # 右脚自己走：抬起来往后一撤，前脚掌落稳了，脚跟再随着膝盖跪下去立起来；起身照原路收回
            u, v = (EASE["io"](max(0, min(1, (min(t, T - t) - a) / w))) for a, w in ((.08, .32), (.38, .28))); return dict(r=Leg(.092, -.022 - .438 * u, 12 - 6 * u, 14 * u + 58 * v, .08 + .04 * u, .06 * math.sin(math.pi * u) ** .6))
        layers = [foot]; hand = lambda at, f, p, g: Arm("root", at, (1, .1, -.5), f, p, g); half_, lace = Grip(.34, .44, .52, .60, .32, .7, -.6), Grip(.48, .62, .68, .70, .45, 1.0, -.9)
        half = s.but(hips=(.008, -.230, -.080), pelvis=(20, -5, 1), spine=(40, -6, 2), head=(26, -5, -3), L=Arm("shoulder", (.055, -.315, .150), (1, -.1, -.5), (-.20, -.95, .30), (-.80, -.1, -.5), LOOSE), R=Arm("shoulder", (.010, -.325, .160), (1, -.2, -.8), (-.05, -1, .30), (-.85, 0, -.5), LOOSE))
        tie = s.but(hips=(.010, -.607, -.215), pelvis=(30, -4, 2), spine=(74, -8, 2), head=(28, -8, -4), l=s.l.but(knee=.14), R=hand((.014, .188, .119), (-.62, -.60, .50), (-.42, -.74, -.52), lace), L=hand((.205, .191, .121), (-.52, -.70, .48), (-.62, -.62, -.48), lace))
        near = tie.but(hips=(.010, -.455, -.180), spine=(66, -8, 2), head=(32, -8, -4), R=hand((.045, .345, .175), (-.25, -.92, .30), (-.95, .20, -.22), half_), L=hand((.215, .365, .185), (-.20, -.93, .32), (-.95, .16, -.25), half_))
        loop = lambda k: tie.add(R=(-.010 * k, .021 * k, .004 * k), L=(.008 * k, -.017 * k, -.003 * k), head=(k, 0, 0)); tight = tie.add(spine=(-4, 0, 0), head=(-2, 0, 0), R=(.078, .036, -.004), L=(.066, .028, .004)); tight = tight.but(R=tight.R.but(elbow=(1, .45, -.35)), L=tight.L.but(elbow=(1, .45, -.35))); settle = dict(R=(-.004, -.003, 0), L=(-.004, -.003, 0))
    near = b.pin(near, "R" if b.f else "LR")      # 半路上手跟着身子一起下去，胳膊才不会先够直了
    return Keys(K(0, s), K(.30, half, go=True), K(.48, near, go=True), K(.68, tie), K(.84, loop(1)), K(1.0, loop(-1)), K(1.16, loop(1)), K(1.32, loop(-.5)), K(1.46, tight, "out"), K(1.68, tight.add(spine=(1, 0, 0), **settle)), K(1.88, near, go=True), K(2.08, half, go=True), K(2.5, s), layers=layers, lag=dict(arms=0, head=.02, spine=.01))
