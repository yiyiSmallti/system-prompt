"""闲下来的时候：猫、电车、草地、自拍、零食、望远镜。身边的东西离脚底中点多远，每段开头写着，游戏里按它对位。"""
from k import *

GIRL, BOY = "crowd_girl_b", "crowd_boy_a"
PASS = Arm("chest", (.150, -.190, .210), (.8, -1, -.3), (-.60, .10, .75), (-.55, -.65, -.40), SOFT, 3)      # 手抬起来、放下去半路上的样子
KNEE = Arm("hips", (.082, .086, .164), (.45, -.5, -1), (-.75, -.20, .62), (.05, -1, -.28), Grip(.10, .14, .19, .25, .20, .35, -.45))      # 蹲着时搭在膝上的左手
CHEEK = Arm("head", (.062, -.085, .060), (.5, -1, .3), (-.10, 1, -.05), (-1, .15, -.10), Grip(.10, .14, .20, .28, .30, .3, -.3), 4)      # 托着腮


# 逗猫：并着膝盖蹲下，羽毛垂在猫头顶，这边点一下、那边点一下；忍不住伸手想摸摸它，又往回缩；猫扑上来，竿子往上一提，自己先乐了。猫在身前 .60，头高 .30。
WAND = Held("cat_teaser", "R", (-.1163, .1205, .031), (-80, 90, -90))
@move("TeaseCat", pose="tease_cat", free=True, who=GIRL, held=[WAND], face=((0, "happy"), (3.2, "gentle"), (6.0, "excited"), (8.1, "happy")), in_=.4, out_=.4)
def tease_cat(b):
    g = Grip(.80, .84, .84, .84, .62, .9, -.3); wand = lambda at, f, p, elbow=(.35, -.5, -1), shrug=0: Arm("root", at, elbow, f, p, g, shrug)
    low = b.stand.but(hips=(-.027, -.555, -.028), pelvis=(12, -32, 0), spine=(30, -6, 1), head=(14, 4, 5), l=Leg(.050, -.140, 32, 42, .50), r=Leg(.050, -.185, -32, 46, -.70), L=KNEE, R=wand((.205, .485, .300), (-.53, -.53, .66), (-.78, 0, -.63), (.8, -.45, -.8)))
    right = low.but(spine=(30, 0, 2), head=(14, 14, -3), R=wand((.235, .495, .285), (-.20, -.55, .81), (-.97, 0, -.24), (.8, -.45, -.8)))
    rest = low.but(hips=(-.027, -.555, -.010), pelvis=(16, -30, 0), spine=(42, 8, -5), head=(15, 0, -9), L=Arm("root", (.050, .400, .385), (1, -.3, -.4), (-.05, -.35, .94), (0, -.94, -.35), Grip(.20, .26, .34, .43, .22, .35, -.45)), R=wand((.235, .560, .220), (-.44, -.50, .75), (-.86, 0, -.51), (.8, -.45, -.8))); sway = rest.but(head=(15, -4, -6), L=rest.L.but(at=(.066, .432, .350), grip=Grip(.36, .42, .50, .58, .34, .5, -.45)), R=wand((.205, .565, .230), (-.60, -.48, .64), (-.73, 0, -.68), (.8, -.45, -.8)))
    up = low.but(hips=(-.025, -.545, -.040), pelvis=(4, -30, 0), spine=(1, -3, -2), head=(6, 10, -8), L=Arm("chest", (.080, -.100, .150), (.7, -1, -.2), (-.60, .75, .12), (-.35, -.02, -.95), Grip(.30, .36, .43, .50, .34, .6, -.5), 6), R=wand((.200, .755, .250), (-.42, -.10, .90), (-.91, 0, -.42), (.45, -1, -.35), 4))
    over = up.but(head=(7, 5, -5), R=wand((.190, .728, .265), (-.52, -.14, .84), (-.85, 0, -.53), (.45, -1, -.35), 4)); snatch = up.but(hips=(-.026, -.551, -.024), pelvis=(10, -30, 0), spine=(21, 2, -4), head=(11, 4, -9), L=Arm("chest", (.105, -.165, .235), (.8, -.8, -.2), (-.35, .30, .90), (-.45, -.60, -.65), SOFT, 4), R=wand((.215, .655, .260), (-.44, -.32, .84), (-.89, 0, -.46), (.6, -.8, -.6), 2)); hop = lambda p, q: p.but(spine=q.spine, head=q.head, R=wand((.222, .562, .305), (-.38, -.42, .82), (-.91, 0, -.42), (.8, -.45, -.8)))
    lift = low.but(hips=rest.hips, pelvis=(14, -31, 0), spine=(35, 2, -2), head=(13, 4, -2), L=Arm("root", (.125, .465, .265), (1, -.3, -.5), (-.30, -.15, .95), (-.10, -.95, -.25), SOFT), R=low.R.move(y=.035, z=-.03)); drop = low.but(spine=(12, -6, 1), head=(5, 4, -1), L=Arm("chest", (.135, -.260, .215), (.8, -1, -.2), (-.60, -.05, .80), (-.40, -.85, -.10), SOFT, 2), R=wand((.215, .600, .290), (-.45, -.36, .82), (-.88, 0, -.48), (.8, -.45, -.8)))
    twitch = lambda t, T: dict(R=(0, .011 * math.sin(t * 10 * math.pi) * sum(max(0, min(1, (t - a) / .15, (z - t) / .15)) for a, z in ((1.05, 1.75), (2.35, 2.95), (7.0, 7.9))), 0))
    return Loop(10, [K(0, low), K(.35, low.add(head=(1, 0, 1))), K(.62, hop(low, right), "io", True), K(.86, right), K(1.7, right.add(head=(1, 1, -1))), K(1.95, hop(right, low), "io", True), K(2.18, low), K(2.95, low.add(head=(1, -1, 1))), K(3.25, lift, "io", True), K(3.7, rest),
                     K(4.5, sway), K(5.2, rest), K(5.8, sway), K(6.06, snatch, "io", True), K(6.32, up), K(6.8, over), K(7.9, up.add(head=(-1, 1, -1))), K(8.4, drop, "io", True), K(8.9, low)], alive(.5), twitch, lag=dict(arms=.02))

# 喂猫：端着开好的罐头，蹲下去搁在地上往前一推，手收回来托着腮，歪头等它过来，再起身。松手时罐头在身前 .51、偏右 .07。
CAN = Held("fish_can", "R", (-.0047, .0673, .0651), (35.1, 139.4, -134.1), when=(.12, 1.18))
@move("FeedCat", act="feed_cat", upper=False, who=GIRL, held=[CAN], hit=(1.18,), face=((0, "gentle"), (1.7, "happy")))
def feed_cat(b):
    s = b.stand; g = Grip(.10, .14, .50, .66, .75, .6); aim = dict(fingers=(-.45, -.57, .69), palm=(-.80, -.20, -.60), grip=g)
    sit = s.but(hips=(-.027, -.555, .112), pelvis=(8, -36, 0), l=Leg(.048, -.006, 38, 42, .60), r=Leg(.052, -.034, -38, 46, -.82), L=KNEE)
    carry = s.but(spine=(2, 0, 0), head=(9, 6, 4), R=Arm("chest", (.196, -.235, .215), (.6, -.6, -1), (-.32, -.57, .76), (-.89, -.20, -.45), g))
    way = s.but(hips=(-.006, -.250, .045), pelvis=(12, -20, 0), spine=(24, -14, 3), head=(16, -4, 6), l=Leg(.046, -.014, 22, 20, .40), r=Leg(.052, .004, -20, 30, -.55, .03), L=Arm("hips", (.085, .055, .205), (1, -.1, -.6), (-.50, -.80, .45), (-.05, .15, -1), KNEE.grip), R=Arm("shoulder", (.136, -.232, .165), (.6, -.2, -1), **aim))
    put = sit.but(hips=(-.008, -.632, .130), pelvis=(28, -34, 10), spine=(67, -34, 39), head=(14, -2, 12), L=KNEE.but(at=(.082, .160, .154), fingers=(-.75, -.07, .64)), R=Arm("root", (.178, .091, .401), (1, .1, -.8), shrug=-10, **aim)); near = put.but(hips=(-.008, -.520, .108), pelvis=(23, -31, 7), spine=(54, -29, 28), head=(15, -3, 10), R=Arm("shoulder", (.100, -.310, .030), (.5, .1, -1), (0, -.57, .82), (-.98, -.16, -.11), g, -5)); push = put.add(hips=(.004, 0, .010), spine=(4, -2, 0), head=(-2, 0, 0), R=(0, 0, .055))
    free = push.but(spine=(46, -28, 22), head=(16, -2, 10), R=Arm("root", (.190, .150, .400), (1, .1, -.6), (-.10, -.62, .78), (-.85, -.45, -.28), SOFT)); back = sit.but(pelvis=(20, -36, 3), spine=(50, -19, 13), head=(12, -5, 11), R=Arm("head", (.150, -.200, .150), (.7, -1, -.1), (-.30, .90, .30), (-.90, -.10, -.40), SOFT, 3), L=KNEE.but(at=(.082, .130, .160), fingers=(-.75, -.08, .64)))
    wait = sit.but(pelvis=(18, -36, 0), spine=(48, -12, 6), head=(8, -8, 10), R=CHEEK.but(at=(.076, -.085, .058), elbow=(.20, -1, .10), fingers=(-.16, 1, -.02)), L=Arm("chest", (-.026, -.104, .210), (1, -.8, .2), (-1, .03, -.14), (.14, .46, -.88), Grip(.22, .27, .33, .40, .2, .4, -.45)))
    rise = way.but(spine=(18, -10, 1), head=(10, -2, 4), R=Arm("shoulder", (.080, -.330, .100), (.4, 0, -1), (-.10, -1, .12), (-.95, .05, -.30), LOOSE))
    return Keys(K(0, s), K(.26, carry), K(.55, way, "io", True), K(.73, near, "io", True), K(.90, put), K(1.18, push), K(1.38, free, "io", True), K(1.65, back, "io", True), K(1.94, wait), K(2.66, wait.add(spine=(1, 0, 0), head=(-1, 1, 2))), K(3.06, rise, "io", True), K(3.46, s), lag=dict(arms=0, head=.03, spine=.02))

# 拉吊环：右手挂着不动，人随车慢慢晃，过道岔晃一大下，挪一脚站稳。吊环在右边 .19、高 1.70、身前 .13。
RIDE = dict(pose="strap", in_=.4, out_=.4); HOOK = Grip(.92, .94, .96, .98, .80, .8, -.35)
train = lambda t, T: dict(hips=(.020 * wave(t, T, 3), .0015 * wave(t, T, 6, .25), .006 * wave(t, T, 4, .2)), pelvis=(0, 0, -2.2 * wave(t, T, 3)), spine=(.8 * wave(t, T, 4, .1), 0, 1.6 * wave(t, T, 3, -.06)), head=(.6 * wave(t, T, 6), 0, -1.2 * wave(t, T, 3, -.12)))

# 女生空着的手背在腰后看窗外，掩着嘴打个哈欠，抱着自己、头靠在胳膊上睡过去。
@move("Strap", who=GIRL, **RIDE, face=((0, "distant"), (4.2, "sleepy"), (4.55, "asleep"), (5.8, "sleepy"), (6.6, "asleep"), (9.25, "surprised"), (10, "distant")))
def strap(b):
    R = Arm("root", (.207, 1.638, .089), (1, -.1, .5), (-.10, 1, .10), (-.30, -.05, 1), HOOK); side = Arm("hips", (.205, .130, .110), (.8, -.5, -.6), (-.20, -.60, .75), (-.85, -.30, -.30), SOFT, 2); hip = side.but(at=(.238, .080, -.068), fingers=(-.40, -.90, .10), palm=(-.80, .35, -.45))      # 从腰后绕过胯到身前
    far = b.stand.but(hips=(-.004, -.0075, .002), pelvis=(2, 2, 1), spine=(-2, -3, -1), head=(-3, -16, 5), R=R, L=Arm("hips", (.066, .104, -.127), (.7, -.2, -1), (-1, -.14, .02), (0, .1, -1), LOOSE), l=Leg(.050, .030, 12, 0, .02), r=Leg(.050, -.045, 6, 22, -.12))
    yawn = far.but(hips=(0, -.005, .002), pelvis=(2, 0, 0), spine=(-3, -4, -1), head=(-5, -6, -5), L=Arm("head", (.056, -.024, .126), (.6, -1.3, .1), (-.93, .36, -.06), (-.10, .05, -1), Grip(.16, .20, .26, .34, .30, .7, -.50), 3), l=Leg(.046, -.020, 10), r=Leg(.046, .040, 4, 6, -.12))
    doze = yawn.but(hips=(-.014, -.013, .004), pelvis=(2, 4, 0), spine=(3, 4, 2), head=(9, 6, 14), R=R.but(elbow=(.8, -.1, .8)), L=Arm("hips", (-.012, .198, .146), (1, -.45, -.25), (-.96, .06, -.27), (-.28, 0, -.96), Grip(.24, .28, .34, .40, .3, .5, -.50), 2))
    jolt = step(doze, far, "r", hips=(-.030, -.030, .012), pelvis=(4, 2, 4), spine=(4, 3, -4), head=(4, 0, -3), L=Arm("hips", (.110, .190, .210), (1, -.4, -.4), (-.80, -.10, .60), (-.50, -.20, -.85), SOFT, 4))
    return Loop(13, [K(0, far), K(3.3, far.add(head=(1, -4, 1))), K(3.52, step(far, yawn, "r", .3, L=hip), "io", True), K(3.72, step(far, yawn, "r", .6, r=yawn.r, L=side), "io", True), K(4.0, step(far, yawn, "l", .8, r=yawn.r, L=PASS.move(y=.06)), "io", True), K(4.35, yawn), K(4.9, yawn.add(spine=(-4, 0, 0), head=(-6, 0, -1))), K(5.7, yawn.add(head=(3, 1, 1))), K(6.2, doze.but(head=(4, 2, 5), L=PASS.move(y=-.03)), "io", True), K(6.9, doze.add(head=(-3, 0, -4))),
                     K(9.0, doze.add(spine=(1, 0, 0), head=(3, 0, 1))), K(9.26, jolt), K(9.56, step(doze, far, "l", .8, r=far.r, hips=(.014, -.012, 0), spine=(-1, -2, 2), head=(2, -8, 0), L=side), "io", True), K(9.82, far.but(hips=(.004, -.012, 0), head=(0, -12, 2), L=hip), "io", True), K(10.2, far)], train, alive(.4), lag=dict(arms=0))

# 男生一手插兜看窗外，头一点一点耷下去，睡着了；一晃惊醒，抬头去找线路图。
@move("Strap", sex="m", who=BOY, **RIDE, pocket="L", face=((0, "distant"), (4.2, "sleepy"), (6.6, "asleep"), (9.25, "surprised"), (10, "neutral"), (12.2, "distant")))
def strap_m(b):
    far = b.stand.but(hips=(.008, -.0075, .004), spine=(3, -5, 1), head=(0, -20, 3), R=Arm("root", (.208, 1.639, .088), (1, -.2, .7), (-.05, 1, .15), (-.45, -.1, 1), HOOK), L=POCKET, l=Leg(.106, .050, 20, 0, .18), r=Leg(.096, -.030, 14, 0, .06))
    nod = far.but(hips=(-.008, -.0075, .010), pelvis=(-3, 4, 1), spine=(9, 9, 3), head=(14, 10, 10)); board = far.but(hips=(.004, -.0065, -.004), pelvis=(-3, -8, -1), spine=(0, 9, 0), head=(-17, 20, -5), r=Leg(.108, -.080, 24, 12, .14))
    jolt = step(nod, board, "r", hips=(-.026, -.034, .020), pelvis=(2, 0, 4), spine=(6, 4, -3), head=(6, 4, -4))
    return Loop(13, [K(0, far), K(3.6, far.add(head=(1, -4, 1))), K(4.7, far.but(spine=(6, 2, 2), head=(8, -4, 6))), K(5.2, far.but(spine=(5, 0, 1), head=(3, -6, 3))), K(6.7, nod), K(9.0, nod.add(spine=(1, 0, 0), head=(3, 0, 1))), K(9.26, jolt), K(9.65, board.but(head=(0, 0, 0))), K(10.3, board), K(11.9, board.add(head=(0, -8, 1))), K(12.45, step(board, far, "r", .6), "io", True)], train, alive(.4), lag=dict(arms=0))


LAWN = dict(pose="sit_ground", seat=True, on=("mat",), in_=.4, out_=.4); PLANT = Grip(.06, .07, .10, .15, .05, 0, .3)      # 撑在地上的手

# 坐在草地上，女生：两腿并着往左边一收，右手撑在身侧，左手压着裙子；风吹过来，掖一下头发；换右手压着裙子，左手够过去把鞋上的草叶摘掉。
@move("SitGround", who=GIRL, **LAWN, face=((0, "gentle"), (4.3, "happy"), (7.0, "smile"), (10.5, "gentle")))
def sit_ground(b):
    s = b.stand.but(hips=(.02, -.805, 0), pelvis=(-5, 20, 6), spine=(-2, 6, 12), head=(1, -8, -5), l=Leg(.349, .090, -72, 140, 0, .039, (-.81, .11, .57)), r=Leg(-.193, 0, 70, 140, 0, .034, (.77, .02, .63)),
                    R=Arm("root", (.246, .054, -.062), (.1, .2, -1), (.80, -0.16, .30), (0, -1, 0), PLANT), L=Arm("root", (-.010, .228, .165), (1, -.2, -.5), (-.90, -.12, .36), (-.05, -1, -.05), Grip(.06, .08, .11, .15, .15, .3, -.45)))
    hair = s.but(spine=(-3, 4, 13), head=(-4, -22, 5), L=Arm("head", (.114, -.054, .102), (.6, -1, -.15), (-.17, .87, -.47), (-.96, -.05, .20), Grip(.12, .18, .36, .50, .30, .6, -.35), -8))
    leaf = s.but(pelvis=(4, 8, -1), spine=(31, -25, -8), head=(36, -55, -5), R=Arm("root", (.070, .217, .190), (1, -.1, -.5), (-.80, -.06, .60), (-.05, -1, -.08), Grip(.06, .09, .13, .18, .15, .3, -.45)), L=Arm("root", (.332, .180, .226), (1, -.2, -.4), (.18, -.62, .02), (-.55, -.45, -.70), Grip(.42, .40, .66, .80, .36, .9, -.45)))
    up = PASS.but(at=(.150, -.170, .200), fingers=(-.45, .60, .65)); over = Arm("root", (.205, .290, .290), (.5, -1, -.4), (-.05, -.40, .90), (-.35, -.85, -.35), SOFT); off = Arm("root", (.225, .250, .070), (.45, -.3, -1), (-.10, -.55, .85), (-.35, -.90, -.30), SOFT)      # 两手一先一后，别一起撑开
    return Loop(12, [K(0, s), K(3.2, s.add(spine=(1, 1, 0), head=(1, 4, -1))), K(3.7, s.but(head=(-2, -12, 0), L=up), "io", True), K(4.22, hair.add(L=(-.006, .016, .018), head=(0, 1, -1))), K(4.75, hair), K(6.4, hair.add(L=(.002, -.006, 0), head=(-1, -3, 1))), K(6.72, leaf.but(pelvis=s.pelvis, spine=(0, -2, 9), head=(5, -26, 4), L=up.move(x=.02, y=.02, z=-.02), R=s.R.move(y=.03, z=.03)), "io", True), K(7.1, leaf.but(spine=(15, -12, -3), head=(18, -38, 1), L=over, R=off), "io", True), K(7.7, leaf), K(8.2, leaf), K(8.45, leaf.add(L=(.006, .024, .032), head=(-2, 1, 0))), K(8.85, leaf), K(9.6, leaf.add(spine=(2, 0, 0), head=(1, 1, 1))),
                     K(10.05, leaf.but(spine=(16, -12, -3), head=(17, -36, -1), L=over.but(at=(.150, .285, .265), fingers=(-.35, -.35, .85)), R=leaf.R.move(y=.02)), "io", True), K(10.5, s.but(spine=(3, 3, 5), head=(5, -14, -3), L=s.L.move(x=.012, y=.028), R=off), "io", True), K(11.0, s)], alive(.7), lag=dict(arms=.02))

# 男生：左腿盘着，右腿曲着，胳膊搭在膝盖上，左手撑在身后；两手往后一撑，仰头看一会儿天，再抱着胳膊趴到膝盖上发呆。
@move("SitGround", sex="m", who=BOY, **LAWN, face=((0, "distant"), (4.1, "gentle"), (8.0, "neutral"), (11, "distant")))
def sit_ground_m(b):
    s = b.stand.but(hips=(0, -.805, 0), pelvis=(-19, 6, -3), spine=(-4, 0, -9), head=(1, -10, 4), l=Leg(-.112, .222, -70, 0, 0, 0, (.98, .08, .20)), r=Leg(.133, .394, 12, 0, 0, 0, (.15, .97, -.18)),
                    R=Arm("root", (.128, .454, .235), (1, -.1, -.5), (-.30, -.65, .65), (-.10, -.80, -.55), Grip(.24, .30, .36, .43, .25, .4, -.45)), L=Arm("root", (.240, .055, -.175), (.1, .2, -1), (.94, -.18, -.20), (0, -1, 0), PLANT))
    sky = s.but(pelvis=(-31, 2, -1), spine=(-15, -2, 0), head=(-24, 10, 6), R=Arm("root", (.210, .055, -.240), (.1, .2, -1), (.72, -.18, -.60), (0, -1, 0), PLANT), L=Arm("root", (.225, .055, -.235), (.1, .2, -1), (.94, -.18, -.20), (0, -1, 0), PLANT))
    fold = s.but(pelvis=(-6, 8, 2), spine=(42, 10, 11), head=(8, -10, 21), R=Arm("root", (.076, .478, .164), (1, -.15, .2), (-.93, -.30, .20), (-.32, -.93, -.15), Grip(.22, .27, .33, .40, .3, .5, -.45), 9), L=Arm("root", (-.185, .418, .236), (.6, -1, .1), (-.95, .20, -.20), (-.10, .20, -1), Grip(.30, .35, .40, .46, .3, .5, -.4), 6))
    lift = s.but(pelvis=(-15, 4, -2), spine=(-3, 0, -5), head=(-4, 0, 5), R=s.R.move(y=.018), L=Arm("root", (.300, .236, -.070), (1, 0, -.8), (.55, -.70, .30), (-.55, -.75, -.35), SOFT)); off = lift.but(pelvis=(-20, 4, -1), spine=(-6, 0, -3), head=(-8, 2, 5), R=Arm("root", (.262, .445, .005), (.9, -.7, -.8), (-.25, -.10, .95), (-.55, -.80, -.20), SOFT, 4))
    swing = s.but(pelvis=(-10, 6, 0), spine=(16, 5, 4), head=(3, -4, 10), R=Arm("root", (.125, .570, .170), (1, -.3, -.2), (-.75, .05, .65), (-.20, -.95, .10), SOFT, 5), L=Arm("root", (.140, .350, .245), (1, -.7, -.4), (-.35, .10, .93), (-.60, -.60, -.50), SOFT)); back = swing.but(R=s.R.move(y=.025))      # 手先离地，从膝盖上头过去
    return Loop(12, [K(0, s), K(3.4, s.add(head=(1, -4, 0))), K(3.85, off.but(L=s.L.move(y=.02)), "io", True), K(4.5, sky), K(6.5, sky.add(spine=(-1, 0, 0), head=(-1, 6, -1))), K(6.95, off, "io", True), K(7.4, swing, "io", True), K(8.15, fold), K(10.4, fold.add(spine=(2, 0, 0), head=(2, 2, 1))), K(10.95, back, "io", True), K(11.4, lift, "io", True), K(11.85, s)], alive(.7), lag=dict(arms=.02))


# 躺在草地上看云：看到一半的书反扣在腿上，一只手枕在脑后，一只手搭在肚子上，脚踝叠着。
CLOUDS = dict(pose="lie_grass", talk="lie_grass", lie=True, on=("mat",), held=[Held("book_open", "hips", (0, -.262, .120), (-172, 0, -5), boy=(0, -.200, .150))], in_=.5, out_=.5); G, U = -.125, .10; UNDER = Grip(.10, .14, .20, .26, .2, .3)      # G 是背离地多高，U 是人往头那边挪多少
breath = lambda t, T: dict(spine=(-1.3 * wave(t, T, 3), 0, 0), head=(.7 * wave(t, T, 3, -.1), 0, 0), shrug=1.0 * wave(t, T, 3))
toe = lambda p, yaw: p.but(r=p.r.but(yaw=p.r.yaw + yaw))
lying = lambda b, **k: b.stand.but(hips=(0, U, 0), pelvis=(-3, 0, 0), whole=(-90, 0, 0), at=(0, -G - .905, U), **k)

# 女生并着腿，书盖住裙边；伸手去够一朵云，五指一收捏住了，收回来脸朝着太阳眯一会儿，脚尖晃两下。
@move("LieGrass", who=GIRL, **CLOUDS, face=((0, "gentle"), (4.4, "smile"), (6.0, "happy"), (8.1, "relief"), (11, "gentle")))
def lie_grass(b):
    s = lying(b, spine=(3, 0, 0), head=(18, 8, 4), l=Leg(.022, G + .008, 6, 36, -.14, U - .038), r=Leg(-.036, G + .096, 6, 32, -.18, U - .024), R=Arm("root", (.058, 1.586, -.052), (1, -.10, -.30), (-.86, .42, -.10), (-.05, .05, 1), UNDER, -5), L=Arm("chest", (.030, -.250, .150), (1, -.35, -.80), (-1, -.20, .02), (.02, 0, -1), Grip(.08, .11, .15, .20, .15, .3, -.45)))
    cloud = s.but(spine=(2, -4, -3), head=(8, -6, -3), L=Arm("chest", (.090, .130, .345), (1, -.8, .1), (.02, .35, 1), (-.80, .55, -.20), Grip(.10, .16, .24, .32, .12, .2, .1), 14)); pick = cloud.but(L=cloud.L.but(at=(.085, .125, .335), grip=Grip(.40, .48, .56, .64, .45, .8, -.3)))
    sun = s.but(spine=(3, -2, 1), head=(12, -17, -5), L=s.L.but(at=(.060, -.232, .150), fingers=(-1, -.18, 0))); way = s.but(head=(10, 0, 0), L=Arm("chest", (.130, -.090, .290), (1, -.7, -.1), (-.45, .15, .90), (-.70, .15, -.60), SOFT, 5))
    return Loop(12, [K(0, s), K(3.2, s.add(head=(0, -4, -2))), K(3.9, way, "io", True), K(4.7, cloud), K(5.7, cloud.add(L=(.012, .010, .006))), K(6.1, pick), K(6.9, pick.add(head=(0, 1, 0))), K(7.6, way.but(head=(11, -10, -3)), "io", True), K(8.4, sun), K(9.2, sun), K(9.5, toe(sun, 13)), K(9.8, toe(sun, -2)), K(10.1, toe(sun, 11)), K(10.5, sun)], breath, lag=dict(arms=0))

# 男生抬手挡着太阳，挡着挡着手落回肚子上，睡着了，脚尖还晃两下。
@move("LieGrass", sex="m", who=BOY, **CLOUDS, face=((0, "gentle"), (4.0, "neutral"), (7.4, "asleep"), (11.5, "gentle")))
def lie_grass_m(b):
    s = lying(b, spine=(2, 0, 0), head=(16, 8, 3), l=Leg(.050, G + .006, 14, 32, .14, U - .030), r=Leg(-.020, G + .098, 10, 26, .12, U - .012), R=Arm("root", (.108, 1.580, -.043), (1, -.05, -.30), (-.86, .42, -.10), (-.05, .05, 1), UNDER, -5), L=Arm("chest", (.030, -.235, .138), (1, -.35, -.80), (-1, -.20, -.10), (-.08, 0, -1), Grip(.08, .11, .15, .20, .15, .3, -.45)))
    shade = s.but(head=(13, -3, 1), L=Arm("head", (.085, .070, .150), (1, -.7, .35), (-.95, .28, .02), (.02, .10, -1), Grip(.10, .13, .18, .24, .18, .3, -.45), 6)); doze = s.but(spine=(2, -3, 1), head=(12, -20, -5), L=s.L.but(at=(.070, -.218, .150), fingers=(-1, -.10, -.02), palm=(-.02, -.26, -1)))
    way = lambda p: p.but(L=Arm("chest", (.170, -.060, .250), (1, -.6, .1), (-.85, .40, .30), (-.25, .10, -1), SOFT, 5))
    return Loop(12, [K(0, s), K(3.0, s.add(head=(0, -5, -1))), K(3.6, way(s), "io", True), K(4.3, shade), K(6.4, shade.add(head=(0, -4, -1))), K(7.1, way(doze), "io", True), K(7.9, doze), K(8.9, doze), K(9.2, toe(doze, 14)), K(9.5, toe(doze, -2)), K(9.8, toe(doze, 12)), K(10.2, doze), K(11.0, doze.add(head=(0, -1, -1)))], breath, lag=dict(arms=0))


# 自拍：手机从身前举到斜上方，左右找一下角度；下巴一收、头一歪，左手比耶，「咔」；拿到眼前一看，捂着嘴笑。
@move("Selfie", act="selfie", who=GIRL, held=[CELL], hit=(1.42,), face=((0, "smile"), (.85, "grin"), (2.46, "laugh"), (3.05, "smile")))
def selfie(b):
    s = b.pin(b.stand); cam = Arm("root", (.230, 1.485, .286), (.7, -1, 0), (-.12, .90, .42), (-.74, -.22, -.62), PHONE)
    way = s.but(spine=(1, 0, 0), head=(3, 5, 1), R=Arm("root", (.225, 1.230, .270), (.8, -1, -.4), (-.25, .75, .60), (-.75, .15, -.60), PHONE)); find = s.but(spine=(-1, 6, 0), head=(-6, 29, 2), R=cam.move(x=.012, y=-.028))
    yeah = s.but(spine=(-1, 6, -1), head=(-4, 30, -9), R=cam, L=Arm("head", (.168, -.092, .080), (.45, -1, -.25), (-.10, 1, .15), (-.45, .08, 1), VEE, 8)); lift = find.but(spine=(0, 6, 0), head=(-5, 29, -4), R=cam.move(x=-.004, y=-.008), L=Arm("chest", (.170, -.160, .180), (.8, -1, -.3), (-.25, .85, .50), (-.75, -.20, .30), Grip(.10, .12, .70, .80, .60, .8, .3), 3))
    look = s.but(spine=(4, 4, 1), head=(16, 17, 3), R=Arm("chest", (.125, -.050, .280), (.65, -1, -.25), (-.28, .76, .58), (-.55, .16, -.82), PHONE, 3), L=Arm("head", (.068, -.026, .126), (.45, -1.4, .3), (-.93, .36, -.06), (-.10, .05, -1), Grip(.16, .20, .26, .34, .30, .7, -.50), 5))
    down = look.but(spine=(1, 1, 0), head=(6, 5, 1), R=look.R.but(at=(.165, -.215, .210), fingers=(-.30, .20, .95), palm=(-.80, .30, -.40)), L=PASS.move(x=.02, y=-.11, z=-.06)); near = yeah.but(spine=(1, 4, 0), head=(6, 8, 0), R=Arm("root", (.260, 1.400, .280), (.7, -1, -.1), (-.22, .85, .48), (-.85, .05, -.40), PHONE), L=Arm("head", (.140, -.110, .150), (.7, -1, -.1), (-.45, .85, .20), (-.40, .10, -.60), SOFT, 7))
    return Keys(K(0, s), K(.24, way, "io", True), K(.50, find), K(.80, lift, "io", True), K(1.08, yeah), K(1.72, yeah.add(head=(0, 0, -1))), K(2.04, near, "io", True), K(2.34, look), K(2.82, look.add(spine=(1, 0, 0), head=(2, 0, 2))), K(3.08, down, "io", True), K(3.4, s), layers=[pulse(1.42, .14, gripR=(0, 0, 0, 0, .35, .3, 0)), pulse((2.48, 2.68), .16, shrug=4, head=(2, 0, 0))], lag=dict(arms=.02))

# 边走边吃三色团子：右手举着签子、左手托着右肘；低头咬住一颗往旁边一拽，手心在下面接着；腮帮子鼓着，捂着脸慢慢嚼，看路边。
STICK = Take("dango_stick")
@move("EatSnack", pose="eat_snack", walks=True, who=GIRL, held=[STICK], face=((0, "happy"), (1.7, "excited"), (2.6, "relief"), (6.3, "happy")), in_=.35, out_=.35)
def eat_snack(b):
    g = b.grip("dango_stick"); s = b.stand.but(spine=(-1, -3, 0), head=(-1, 4, -4), R=Arm("chest", (.215, -.010, .222), (.60, -1, -.30), (-.60, .72, .34), (-.74, -.36, -.57), g, 2), L=Arm("root", (-.108, 1.095, .122), (1, -.9, .1), (-1, .12, -.10), (-.05, 1, -.40), Grip(.22, .27, .33, .40, .2, .4, -.45), 1))
    bite = s.but(spine=(5, 2, 1), head=(6, 8, 6), R=Arm("head", (.120, -.074, .123), (.6, -1, -.2), (-.07, .95, .31), (-.60, -.29, .75), g, 4), L=Arm("chest", (.080, -.064, .195), (.6, -1, -.1), (-.90, .14, .40), (.08, .74, -.67), Grip(.26, .30, .35, .40, .30, .5, -.5), 2))
    chew = s.but(hips=(.006, -.0085, .008), pelvis=(3, -2, -.6), spine=(-2, -5, -1), head=(-3, -4, -8), l=Leg(.046, .034, 8, 3, -.08), r=Leg(.046, -.012, 9), L=CHEEK.but(at=(.066, -.078, .096), elbow=(.5, -1, .4), fingers=(-.02, .93, -.37), palm=(-.88, -.10, -.46), grip=Grip(.12, .15, .18, .22, .30, .3, -.45), shrug=3), R=Arm("chest", (.236, -.030, .195), (.7, -1, -.2), (-.40, .82, .30), (-.80, -.24, -.42), g, 2))
    pull = bite.but(spine=(2, 0, 0), head=(2, 10, 3), R=Arm("chest", (.250, .040, .230), (.6, -1, -.2), (-.35, .90, .28), (-.75, -.35, .30), g, 3)); chews = [2.95, 3.27, 3.59, 4.1, 4.42, 4.74, 5.3]
    return Loop(9.6, [K(0, s), K(1.0, s.add(head=(2, 1, -1))), K(1.62, bite), K(1.95, bite.add(spine=(1, 0, 0), head=(2, 0, 0))), K(2.16, pull), K(2.42, step(pull, chew, "r", .35, r=pull.r.but(z=.014, y=.022, heel=8), L=PASS.move(y=.05)), "io", True), K(2.72, step(pull, chew, "l", .8, r=chew.r, R=chew.R, L=CHEEK.move(x=.05, y=-.05, z=.04)), "io", True), K(3.0, chew), K(4.6, chew.add(head=(1, -6, 2))), K(5.9, chew.add(head=(0, 5, 0))), K(6.12, chew.but(head=(-2, 0, -6), L=CHEEK.move(x=.055, y=-.06, z=.075)), "io", True),
                       K(6.4, step(chew, s, "l", .4, l=chew.l.but(z=.010, y=.022, heel=6), L=PASS.move(y=-.02)), "io", True), K(6.7, step(chew, s, "r", .8, l=s.l, R=s.R, L=PASS.move(x=-.05, y=-.03, z=.035)), "io", True), K(7.1, s), K(8.4, s.add(head=(-1, -9, 2)))], alive(.6), pulse(chews, .2, head=(1.6, 0, 0)), lag=dict(arms=0, head=0, spine=0))

# 看望远镜：低头凑到目镜上，右手一点一点拧调焦钮，左手拢着衣襟；看清了，右手还搭在钮上，直起身来左手往天上一指，再凑回去。
# 目镜口在身前 .24、高 1.37，调焦钮在身前 .42、高 1.34：一米五的沈望舒站在镜座后 .955 米，正好对上那架真的（目镜离地 1.24 米）。
@move("Telescope", pose="telescope", who=GIRL, face=((0, "relief"), (5.3, "excited"), (9.0, "relief")), in_=.45, out_=.45)
def telescope(b):
    s = b.stand.but(hips=(-.030, -.022, -.036), pelvis=(8, 4, 0), spine=(22, 3, -1), head=(38, 2, 4), l=Leg(.056, .070, 10, 0, .02), r=Leg(.036, -.050, 14, 18, -.10), R=Arm("root", (.140, 1.300, .345), (.9, -1, -.3), (-.48, .36, .80), (-.80, -.10, -.45), Grip(.44, .52, .60, .68, .44, .9, -.35)), L=Arm("chest", (.084, -.114, .172), (.8, -1, -.2), (-.64, .75, .06), (-.38, -.20, -.90), Grip(.48, .54, .62, .70, .45, .8, -.35), 2))
    sky = s.but(hips=(-.030, -.007, -.040), pelvis=(2, 2, 0), spine=(-2, -2, 0), head=(-16, -14, -5), l=Leg(.060, .020, 10, 0, .02), r=Leg(.036, -.050, 14, 10, -.06), R=Arm("root", (.150, 1.345, .300), (.8, -1, -.3), (-.55, -.02, .83), (-.45, -.88, -.10), Grip(.26, .32, .40, .48, .36, .7, -.35)), L=Arm("root", (.392, 1.580, -.020), (1, -.7, -.4), (.06, .92, .38), (-.62, -.26, .74), Grip(.02, .62, .72, .78, .50, .8, 0), 6))
    rise = step(s, sky, "l", .55, R=s.R.but(at=(.145, 1.322, .322), fingers=(-.52, .16, .84), palm=(-.65, -.50, -.28)), L=Arm("chest", (.205, -.050, .215), (.9, -1, -.2), (-.12, .86, .50), (-.95, -.05, -.15), Grip(.25, .52, .60, .66, .45, .8, -.3), 4)); sink = step(sky, s, "l", .5, R=rise.R, L=rise.L.move(x=-.015, y=-.02))
    twist = lambda t, T: (lambda k: dict(gripR=(.12 * k, .09 * k, .05 * k, 0, .10 * k, 0, 0), R=(0, .005 * k, 0)))(sum(math.sin((t - a) / .9 * 2 * math.pi) * max(0, min(1, (t - a) / .2, (a + 1.8 - t) / .2)) for a in (.5, 3.0)))
    return Loop(11, [K(0, s), K(2.6, s.add(head=(.5, 0, .5))), K(4.7, s.add(hips=(0, -.003, .003))), K(5.4, rise, "io", True), K(6.0, sky), K(8.3, sky.add(head=(-2, 5, 2))), K(8.9, sink, "io", True), K(9.8, s)], alive(.3), twist, lag=dict(arms=0))

# 抹汗，只用右手：手背从左眉慢慢抹到右边，仰起头长出一口气，把手上的汗一甩，放下来。
@move("WipeSweat", act="wipe_sweat", who=GIRL, face=((0, "dizzy"), (.40, "asleep"), (1.0, "relief"), (1.86, "smile")))
def wipe_sweat(b):
    s = b.pin(b.stand); back = Arm("head", (.045, .122, .122), (1, -.55, .10), (-.95, .22, .04), (.05, .30, 1), Grip(.12, .17, .24, .32, .25, .5, -.45), 10)
    way = s.but(spine=(2, -1, 0), head=(5, -1, 2), R=PASS.but(at=(.165, -.060, .240), fingers=(-.70, .55, .45), palm=(-.35, -.10, .30))); left = s.but(spine=(4, -3, 0), head=(6, -4, 4), R=back)
    right = left.but(spine=(4, 0, 0), head=(5, 3, 1), R=back.but(at=(.108, .112, .110), fingers=(-.94, .30, .10), palm=(.15, .30, 1))); phew = s.but(spine=(-6, 2, 1), head=(-14, 3, 7), R=Arm("head", (.110, .104, .108), (1, -.35, .15), (-.91, .40, .09), (.12, -.15, 1), Grip(.20, .26, .34, .42, .25, .5, -.45), 8))
    away = s.but(spine=(-2, 2, 0), head=(-6, 4, 4), R=Arm("chest", (.225, -.030, .225), (.9, -1, -.2), (-.15, .75, .60), (-.70, -.20, .65), SOFT, 4)); flick = s.but(spine=(2, 2, 0), head=(0, 4, 2), R=Arm("chest", (.300, -.235, .160), (.9, -.7, -.5), (.62, -.70, .34), (-.55, -.50, -.65), Grip(.05, .08, .12, .18, .1, .1, .1), 2))
    return Keys(K(0, s), K(.24, way, "io", True), K(.48, left), K(.92, right), K(1.16, phew), K(1.62, phew.but(spine=(-4, 2, 1), head=(-12, 3, 8), R=phew.R.but(at=(.130, .066, .104), fingers=(-.66, .74, .10), palm=(.10, -.05, 1), shrug=5))), K(1.86, away, "io", True), K(2.06, flick, "io", True), K(2.45, s), layers=[pulse(1.24, .3, shrugR=4, shrugL=1)], lag=dict(arms=0, head=0, spine=0, grips=.04))
