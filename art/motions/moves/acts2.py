"""大家共用的一次性动作，下半场：捡、摸、吃、推、想、欢呼、鼓掌。女生男生各一份，摆法不一样，hit 的时刻两份对齐。
五位主角也放它们，能只动右手的就只动右手。东西离脚底中点多远写在每段开头，程序按它对位。"""
from k import *


def act(name, act, **k): return move(name, sex="fm", who=("crowd_girl_b", "crowd_boy_a"), act=act, **k)

NIP = Grip(.44, .50, .58, .66, .35, 1.0, -.3)         # 拇指食指尖碰上，后三指收着，捏着小东西
REACH = Grip(.18, .24, .32, .42, .16, .75, -.2)       # 伸出去够，还没合上
DRAPE = Grip(.14, .19, .25, .31, .20, .45, -.5)       # 搭在腿上
PALM = Grip(.05, .06, .09, .13, .12, .30, -.35)      # 手掌贴平
STIFF = Grip(0, .01, .03, .06, .11, .25, -.35)       # 鼓掌：指头绷直，再弯一点指尖就穿过另一只手
SPREAD = Grip(.04, .06, .10, .16, .05, 0, .45)


def pinch(b, on, x, y, z, elbow, fingers, palm, shrug=0):
    """右手捏着，捏的那一点放到 x y z。"""
    c = V(.086, -.070, .027) if b.f else V(.096, -.077, .030); v = turn(mul(look(V(*fingers), V(*palm)), inv(look(X, -Y))), c)
    return Arm(on, (x - v[0], y - v[1], z - v[2]), elbow, fingers, palm, NIP, shrug)

def crouch(s):
    """女生侧着蹲：膝盖并着朝左前，压得比胯低（高过胯，游戏里裙子前片会从腿缝里掉下去），右膝差一点点地，坐在脚跟上；左手一直按着裙子前面。返回半路的和蹲稳的两副。"""
    way = s.but(hips=(-.006, -.250, .045), pelvis=(12, -22, 0), spine=(22, -16, 3), head=(16, -6, 6), l=Leg(.046, -.014, 24, 20, .45), r=Leg(.052, .004, -20, 30, -.60, .03), L=Arm("hips", (.085, .055, .205), (1, -.1, -.6), (-.50, -.80, .45), (-.05, .15, -1), DRAPE))
    return way, s.but(hips=(-.027, -.555, .112), pelvis=(8, -40, 0), l=Leg(.046, -.014, 42, 42, .70), r=Leg(.053, -.027, -42, 46, -.95), L=Arm("hips", (.075, .055, .148), (1, -.1, -.5), (-.82, -.03, .57), (.13, -.98, .14), DRAPE))


# 捡地上的：以捏的那一点为准，女生在偏右 .105、身前 .34、离地 .05，男生在正中、身前 .31、离地 .055。女生侧着蹲，身子往右一歪够到，捡起来蹲着就看；男生迈出左脚蹲下，左小臂搁在膝上，右手从两腿中间下去，站直了举到脸边看。
@act("PickLow", "picklow pick harvest dig", upper=False, hit=[.80])
def pick_low(b):
    s = b.stand; turn_ = lambda p: p.but(R=p.R.but(at=(p.R.at[0], p.R.at[1] + .010, p.R.at[2]), fingers=tuple(f + d for f, d in zip(p.R.fingers, (.10, .14, .04))), palm=tuple(f + d for f, d in zip(p.R.palm, (-.14, -.06, .10))))).add(head=(1, 1, 3 if b.f else -3), spine=(1, 0, 0))      # 手腕一转，凑近看
    if b.f:
        way, sit = crouch(s); way = way.but(R=Arm("shoulder", (.066, -.345, .128), (.75, -.2, -1), (.05, -1, .35), (-.93, 0, -.36), REACH))
        got = sit.but(hips=(-.005, -.608, .120), pelvis=(24, -38, 10), spine=(60, -26, 46), head=(18, 6, 10), L=sit.L.but(at=(.067, .134, .167), fingers=(-.71, .14, .69), palm=(.21, -.89, .40)), R=pinch(b, "root", .105, .050, .340, (1, .1, -.6), (-.30, -1, .12), (-.95, 0, -.45), -8))
        lift = sit.but(hips=(-.024, -.580, .108), pelvis=(12, -40, 4), spine=(24, -34, 18), head=(18, -4, 8), L=sit.L.but(at=(.082, .067, .168), fingers=(-.81, .16, .56), palm=(.08, -.93, .37)), R=Arm("root", (.120, .370, .370), (.5, -1, -.4), (-.35, .10, .93), (-.75, .10, -.60), NIP))
        look_ = sit.but(spine=(9, -30, 3), head=(10, -20, 9), R=Arm("chest", (.100, -.065, .260), (.8, -1, -.1), (-.78, .24, .57), (-.40, .51, -.76), NIP))
        rise = way.but(hips=(-.008, -.200, .030), spine=(14, -14, 1), head=(8, -10, 5), R=Arm("chest", (.110, -.190, .215), (.6, -1, -.4), (-.35, .30, .9), (-.9, .1, -.3), NIP))
        return Keys(K(0, s), K(.34, way, go=True), K(.68, got.but(R=Arm("shoulder", (.060, -.340, -.016), (.54, .12, -.84), (-.21, -.95, .23), (-.98, .20, -.04), REACH, -8))), K(.80, got), K(1.04, lift, go=True), K(1.36, look_), K(1.80, turn_(look_)),
                    K(2.12, rise, go=True), K(2.6, s), lag=dict(arms=0, grips=0, head=0, spine=.02))
    way = s.but(hips=(.006, -.190, .020), pelvis=(20, -2, 1), spine=(36, -5, 6), head=(23, -3, 3), l=Leg(.110, .140, 17, 6, .20, .065), r=Leg(.092, -.022, 16, 20, .30), L=Arm("shoulder", (.065, -.335, .110), (1, -.1, -.4), (-.35, -.80, .55), (-.20, -.6, -.75), LOOSE), R=Arm("shoulder", (.008, -.365, .140), (1, -.2, -.9), (0, -1, .35), (-.85, 0, -.53), REACH))
    got = s.but(hips=(.014, -.556, -.012), pelvis=(32, 7, 4), spine=(76, -15, 28), head=(25, 0, 8), l=Leg(.112, .235, 16, 0, .22), r=Leg(.092, -.022, 28, 52, .95), L=Arm("root", (.080, .565, .420), (1, -.30, -.20), (-.72, -.47, .50), (-.10, -1, -.1), DRAPE), R=pinch(b, "root", 0, .055, .305, (1, .1, -.6), (-.12, -1, .10), (-.95, 0, -.45), -8))
    pull = got.but(hips=(.013, -.478, -.014), pelvis=(30, 6, 3), spine=(58, -11, 16), head=(27, -7, 5), R=Arm("shoulder", (-.050, -.300, .165), (.9, -.2, -.8), (-.12, -.45, .9), (-.85, 0, -.5), NIP))      # 手先弯起来，人再起身，不然胳膊会被拽直
    see = s.but(hips=(.010, -.030, .045), spine=(4, -4, 0), head=(4, 25, -7), l=Leg(.110, .150, 22, 0, .34), r=Leg(.092, -.022, 12, 8, .10), R=Arm("chest", (.225, .055, .200), (.7, -1, -.2), (-.42, .86, .30), (-.88, .18, -.45), NIP, 2))
    rise = way.but(spine=(26, -2, 2), head=(15, 0, -2), l=Leg(.100, .140, 10, 8, 0, .06), r=Leg(.092, -.022, 10, 26, .05), L=way.L.but(at=(.045, -.330, .150), elbow=(.5, -.3, -1)), R=Arm("chest", (.110, -.170, .250), (.5, -1, -.4), (-.40, .40, .85), (-.8, .15, -.5), NIP))
    back = s.but(spine=(4, -1, .4), head=(4, 5, -3), l=Leg(.106, .080, 20, 18, .24, .05), R=Arm("chest", (.185, -.190, .190), (.5, -1, -.6), (-.40, .15, .90), (-.90, -.10, -.40), LOOSE))
    return Keys(K(0, s), K(.34, way, go=True), K(.68, got.but(R=Arm("shoulder", (-.086, -.355, .079), (.66, -.30, -.69), (-.09, -.99, .13), (-.98, .06, -.19), REACH, -8))), K(.80, got), K(.95, pull, go=True), K(1.20, rise, go=True), K(1.50, see), K(1.92, turn_(see)), K(2.20, back, go=True), K(2.5, s), layers=[pulse((.50, 1.0), .36, L=(0, .045, .01))], lag=dict(arms=0, grips=0, head=0, spine=.02))


# 蹲下摸小动物：它脸朝人，头顶在身前 .45、高 .33，背从 .60 往外顺，高 .22（游戏里的猫站在身前 .62）。手先伸到鼻子前面让它闻一下，再从头往背上顺，歪着头看它：女生一下长、一下短、最后一下慢慢顺到底；男生中间那下先在头顶揉两揉。
@act("Pet", "petting stroke", upper=False, face="gentle", hit=[1.40, 2.02, 2.60])
def pet(b):
    s = b.stand; soft = Grip(.18, .24, .30, .38, .22, .55, -.45); curl = Grip(.36, .44, .52, .58, .30, .50, -.4)
    on_ = lambda x, y, z, f, p: Arm("root", (x, y, z), (1, -.2, -.5), f, p, soft); top = on_(.030, .388, .400, (-.05, -.28, 1), (-.10, -1, -.25)); neck = on_(.036, .360, .452, (-.07, -.40, .93), (-.09, -.93, -.38)); low = on_(.040, .330, .505, (-.08, -.50, .86), (-.08, -.86, -.50))
    nose = Arm("root", (.055, .300, .250), (1, -.2, -.5), (-.15, -.40, 1), (-.10, -1, -.40), curl); to = Arm("shoulder", (.020, -.268, .212), (.5, -.2, -1), (.04, -.6, 1), (-.60, -.85, -.35), soft)
    if b.f:
        way, sit = crouch(s); way = way.but(R=to); sit = sit.but(hips=(-.027, -.575, .112), spine=(24, -32, 18), head=(18, -16, 11), R=Arm("shoulder", (.002, -.350, -.014), (.58, -.2, -.95), (.40, -.45, .93), (-.32, -1, -.33), curl))
        head = sit.but(spine=(28, -34, 20), head=(17, -6, -5), R=top); back = head.but(spine=(38, -32, 26), head=(17, -4, -8), R=low)
        off = back.but(hips=(-.026, -.545, .108), spine=(28, -34, 20), head=(17, -10, 0), R=Arm("shoulder", (.078, -.318, .088), (.55, -.2, -.97), (.48, -.35, .88), (-.25, -1, -.19), soft))
    else:
        way = s.but(hips=(.006, -.260, .000), pelvis=(16, -4, 1), spine=(30, -8, 6), head=(17, -5, -3), l=Leg(.112, .110, 18, 6, .20, .045), r=Leg(.092, -.022, 14, 22, .16), L=Arm("shoulder", (.050, -.330, .140), (1, -.1, -.4), (-.35, -.80, .55), (-.20, -.6, -.75), LOOSE), R=to)
        sit = s.but(hips=(.012, -.560, .000), pelvis=(12, -6, 2), spine=(32, -18, 12), head=(15, -10, -7), l=Leg(.115, .165, 18, 0, .30), r=Leg(.092, -.022, 24, 48, .62), L=Arm("root", (.090, .517, .345), (1, -.35, -.3), (-.75, -.45, .50), (-.10, -1, -.1), DRAPE), R=Arm("shoulder", (-.052, -.370, .102), (.8, -.2, -.78), (.17, -.45, 1), (-.23, -1, -.40), curl))
        head = sit.but(hips=(.012, -.565, .012), spine=(36, -30, 20), head=(17, -10, -10), R=top); back = head.but(spine=(44, -34, 24), head=(18, -8, -11), R=low)
        off = back.but(hips=(.012, -.540, .010), spine=(32, -28, 17), head=(16, -8, -9), R=Arm("shoulder", (.058, -.315, .178), (.52, -.2, -1), (.51, -.35, .87), (-.26, -1, -.18), soft))
    mid = head.but(spine=tuple((x + y) / 2 for x, y in zip(head.spine, back.spine))); half = mid.but(R=neck); over = mid.but(R=on_(.045, .410, .430, (-.05, -.25, 1), (-.10, -1, -.22))); rub = lambda d: head.add(R=(.015 * d, 0, 0), head=(0, 0, 1.5 * d))
    two = [K(1.90, head), K(2.16, half), K(2.30, over, go=True)] if b.f else [K(1.86, rub(1)), K(1.96, rub(-1)), K(2.06, rub(1)), K(2.24, half), K(2.35, over, go=True)]
    return Keys(K(0, s), K(.34, way, go=True), K(.68, sit), K(.98, sit.but(R=nose).add(head=(1, 0, 2))), K(1.22, head), K(1.58, back), K(1.74, over, go=True), *two, K(2.46, head), K(2.86, back.add(head=(0, 0, -3))), K(3.02, back.add(head=(-1, 0, -4), R=(0, -.001, .006))), K(3.18, off, go=True), K(3.42, way.but(head=(10, -8, 5 if b.f else -4)), go=True), K(3.76, s),
                layers=[pulse((.50, 3.24), .32, L=(0, .062, .01))], lag=dict(arms=0, head=.04, spine=.02))


# 吃喝：右手从下面捏着送到嘴边咬一口，拿到腮帮子旁边（停在胸前会像在理领带）嚼两下，笑着点点头。女生左手低一截，在底下接着渣；男生只用右手。
@act("Consume", "consume eat drink", hit=[.50], face=((0, "neutral"), (1.6, "grin")))
def consume(b):
    s = b.stand; f = b.f; to = lambda y, z: Arm("head", (.042, y, z), (.70, -1, -.15), (-.55, .80, -.15), (-.15, .05, -.98), NIP, 2)
    if f: up = s.but(spine=(3, -2, -1), head=(-1, -3, 4), R=to(-.070, .198), L=Arm("chest", (.050, -.085, .215), (.8, -1.2, -1.1), (-1, .10, .60), (.05, .66, -.75), DRAPE, 1))
    else: up = s.but(spine=(5, 3, .6), head=(1, -2, -5), R=to(-.078, .202))
    bite = up.add(spine=(1, 0, 0), head=(4, 0, 1), R=(-.006, .004, -.012))
    if f: chew = s.but(spine=(2, -1, -1), head=(1, -4, 5), R=Arm("chest", (.140, .040, .222), (.65, -1, -.3), (-.50, .82, .28), (-.72, .22, -.63), NIP, 1), L=Arm("chest", (.060, -.125, .200), (.6, -1.2, -1.1), (-1, .10, .60), (.05, .66, -.75), DRAPE, 1))
    else: chew = s.but(spine=(4, 2, .6), head=(-3, -4, -5), R=Arm("chest", (.200, .055, .205), (.7, -1, -.3), (-.50, .82, .28), (-.72, .22, -.63), NIP, 1))
    way = s.but(head=(3, 0, 2 if f else -2), R=Arm("chest", (.160, -.180, .210), (.7, -1, -.4), (-.25, .35, 1), (-.9, 0, -.3), NIP), L=Arm("chest", (.130, -.210, .190), (.7, -1, -.6), (-.70, .10, .8), (-.4, .8, -.4), DRAPE) if f else s.L)
    munch = lambda d: chew.add(head=(4, 0, 6 * d), spine=(1, 0, 0), R=(0, -.015, 0))
    return Keys(K(0, s), K(.24, way, go=True), K(.50, up), K(.62, bite), K(.90, chew), K(1.08, munch(-1)), K(1.26, chew), K(1.44, munch(1)), K(1.62, chew.add(head=(-5, 0, 0))), K(1.84, chew.add(head=(9, 1, 2), spine=(2, 0, 0))), K(2.06, chew.add(head=(0, 0, 1))), K(2.32, way.but(head=(1, 0, 1)), go=True), K(2.7, s), lag=dict(arms=.01, grips=0, head=.02))


# 使劲推：箱子的面在身前 .45，手一高一低贴在 1.0 高上下。先后伸手贴上去，右脚后撤蹬住，沉一下蓄力，后腿蹬直、整个人斜着压上去推出去 .30，绷住抖两下，一只手先松开，直起来松口气。女生右手高，男生左手高。
@act("Shove", "push shove", upper=False, face="focus", hit=[.72])   # 手吃上劲、箱子开始走的时刻
def shove(b):
    s = b.stand
    on_ = lambda x, y, z, k: Arm("root", (x, y, z), (.50, -1, -k), (-.12, 1, k), (0, -k, 1), PALM)         # k：手掌往后仰多少，指尖先碰到，掌根再压实
    if b.f: r = lambda z, h, y=0: Leg(.054, z, 6, h, -.06, y); far, xl, yl, xr, yr = -.405, .145, .970, .120, 1.030; hy, d, dy, dz = -.065, 1, -.055, .160; tilt = 8, 10, 10        # 胯只斜一点，斜多了从背后看裙子后摆会翘起来
    else: r = lambda z, h, y=0: Leg(.092, z, 14, h, .08, y); far, xl, yl, xr, yr = -.460, .170, 1.010, .155, .922; hy, d, dy, dz = -.085, -1, -.052, .150; tilt = 14, 20, 32
    hands = lambda z, y=0, k=.30: dict(L=on_(xl, yl + y, z, k), R=on_(xr, yr + y, z + .004, k))
    set_ = s.but(hips=(0, hy - .030, .030), pelvis=(tilt[0], 4 * d, 0), spine=(27, 5 * d, -d), head=(5, -4 * d, 3 * d), r=r(far, 20), **hands(.370, 0, .62))
    load = set_.but(hips=(0, hy - .065, .010), pelvis=(tilt[1], 3 * d, 0), spine=(37, 7 * d, -2 * d), head=(14, -6 * d, 5 * d), r=r(far, 36), **hands(.392))
    push = s.but(hips=(0, hy + dy, dz), pelvis=(tilt[2], -4 * d, 0), spine=(52, -9, 3) if b.f else (43, 12, -3), head=(12, -5, -5) if b.f else (9, 8, 5), r=r(far, 54), **hands(.692, .010, .46))
    side = lambda a, c: dict(R=a, L=c) if b.f else dict(L=a, R=c)
    way = s.but(hips=(0, -.030, .020), spine=(8, 2 * d, 0), head=(6, 0, d), r=r(far * .48, 14, .068), **side(Arm("chest", (.110, -.070, .290), (.5, -1, -.4), (-.10, .72, .70), (0, -.70, .72), PALM), Arm("chest", (.140, -.300, .150), (.5, -1, -.8), (-.10, .35, 1), (-.2, -.95, .3), LOOSE)))
    ease_ = s.but(hips=(0, -.045, .060), pelvis=(8, 0, 0), spine=(12, 0, 0), head=(4, 0, d), r=r(-.180, 26, .072), **side(Arm("chest", (.150, -.310, .110), (.5, -.7, -1), (-.10, -.35, 1), (-.7, -.7, .1), LOOSE), Arm("chest", (.130, -.150, .270), (.5, -1, -.5), (-.05, .45, .9), (-.2, -.9, .4), LOOSE)))
    off = s.but(hips=(0, -.092, .148), pelvis=(9, -2 * d, 0), spine=(42, -4 * d, d), head=(9, -2 * d, -2 * d), r=r(-.360, 46, .034), **side(Arm("chest", (.150, -.230, .180), (.5, -.8, -1), (-.10, .10, 1), (-.6, -.8, .2), LOOSE), on_(xl if b.f else xr, (yl if b.f else yr) - .005, .622, .9)))
    return Keys(K(0, s), K(.24, way, go=True), K(.48, set_), K(.72, load), K(.98, push, "out"), K(1.25, push.add(hips=(0, -.006, .006), head=(2, 0, 0))), K(1.54, off, go=True), K(1.78, ease_, go=True), K(2.3, s), layers=[shake(.80, 1.23, hz=8, spine=(.5, 0, 0), shrug=1)], lag=dict(arms=0, head=.02, spine=0))


# 想事情：右手拇指抵着下巴、食指贴着脸，女生往左上、男生往右上看，食指点两下；想到了，食指往脸旁一竖，笑着点头。左手一直不动，书还抱着，手还插在兜里。
@act("Think", "think wonder", face=((0, "think"), (1.80, "smile")))
def think(b):
    s = b.stand; chin = Arm("head", (.066, -.082, .108), (.65, -1, .10), (-.80, .52, -.10), (-.05, -.35, -.92), Grip(.18, .62, .72, .80, .10, 0, -.3))
    one = Arm("head", (.120, -.125, .120), (.75, -1, -.10), (-.25, .96, .05), (-.70, -.05, -.70), Grip(.05, .66, .76, .84, .45, .6, -.3))
    p = s.but(spine=(-1, 2, -1.4) if b.f else (2, 6, .6), head=(-11, -17, 7) if b.f else (-10, 10, -6), R=chin); aha = p.but(spine=(-1, 0, -1.4) if b.f else (1, 3, .6), head=(-10, 2, -3) if b.f else (-6, 2, 3), R=one)
    way = s.but(head=(2, -4, 3) if b.f else (2, 3, -2), R=Arm("chest", (.150, -.130, .220), (.8, -1, -.2), (-.45, .85, .30), (-.6, 0, -.8), SOFT)); d = -1 if b.f else 1
    return Keys(K(0, s), K(.28, way, go=True), K(.56, p), K(1.15, p.add(head=(-2, 2 * d, -d))), K(1.60, p.add(head=(1, -3 * d, 2 * d))), K(1.86, aha, "out"), K(2.08, aha.but(head=(6, 2 if b.f else 1, 1))), K(2.36, aha.but(head=(0, 0, 2 * -d))), K(2.62, way.but(R=way.R.but(grip=LOOSE)), go=True), K(3.0, s),
                layers=[pulse((.98, 1.22), .16, gripR=(-.22, 0, 0, 0, 0, 0, 0))], lag=dict(head=.02, arms=.02))


# 欢呼：蹲一下攒劲，弹起来踮着脚，身子弯成弓。女生右手张开举过头、左手攥拳在脸旁，膝盖并着、右脚往后一勾；男生右拳冲天，左拳收在肋边，提起左膝，往侧面弯（上身往后仰过 4 度，领带就陷进衬衫）。再颠一下才放下来。
@act("Cheer", "cheer hooray win", upper=False, face="excited")
def cheer(b):
    s = b.stand
    if b.f:
        dip = s.but(hips=(-.006, -.090, -.040), pelvis=(12, 4, 0), spine=(18, -3, 0), head=(2, -4, 6), l=Leg(.046, -.014, 6, 0, -.10), r=Leg(.046, .044, 5, 6, -.14), R=Arm("chest", (.125, .010, .165), (.6, -1, -.4), (-.25, .97, .10), (-.8, -.1, -.55), FIST, 6), L=Arm("chest", (.105, -.120, .175), (.6, -1, -.6), (-.45, .70, .50), (-.75, -.1, -.65), FIST, 6))
        up = s.but(hips=(-.026, .050, .050), pelvis=(-10, 3, -3), spine=(-18, -2, -11), head=(-8, -6, 6), l=Leg(.046, -.014, 6, 44, -.17), r=Leg(.085, -.170, 2, 88, -.34, .220), R=Arm("chest", (.265, .375, .050), (1, -.3, .1), (.35, 1, .06), (-.10, -.05, 1), SPREAD, 4), L=Arm("chest", (.225, .105, .140), (.8, -1, -.1), (-.10, 1, .08), (-.45, 0, .90), FIST, 4))
        way = up.but(hips=(-.014, 0, .010), spine=(-4, -2, -4), head=(-2, -4, 5), l=Leg(.046, -.014, 6, 18, -.12), r=Leg(.056, -.040, 4, 34, -.24, .060), R=Arm("chest", (.215, .130, .195), (1, -.8, 0), (.02, 1, .15), (-.75, 0, .55), SOFT, 4), L=Arm("chest", (.165, -.045, .175), (.75, -1, -.3), (-.25, .95, .15), (-.95, -.05, .15), FIST, 5))
    else:
        dip = s.but(hips=(.004, -.105, -.045), pelvis=(12, -2, 0), spine=(24, 15, 4), head=(5, -1, -2), l=Leg(.104, .046, 18, 0, .24), r=Leg(.092, -.022, 12, 8, .18), R=Arm("chest", (.160, -.270, .040), (.5, -.3, -1), (-.10, -.05, 1), (-.95, .1, -.2), FIST, 2), L=Arm("chest", (.130, -.075, .185), (.7, -1, -.45), (-.32, .90, .28), (-.82, -.1, -.48), FIST, 4))
        up = s.but(hips=(.050, .043, .034), pelvis=(-1, -10, -8), spine=(-4, -12, -20), head=(-13, 1, 1), l=Leg(.205, .095, 38, 42, .85, .265), r=Leg(.075, -.010, 10, 44, .06), R=Arm("chest", (.245, .428, .055), (1, -.2, .4), (.18, 1, .06), (-.85, 0, .50), FIST, 6), L=Arm("chest", (.170, -.205, .060), (.6, -.2, -1), (-.20, .45, 1), (-.95, .2, -.2), FIST, 4))
        way = up.but(hips=(.012, .000, .012), pelvis=(-2, -8, -2), spine=(-2, -4, -3), head=(-4, 2, -1), l=Leg(.108, .100, 16, 22, .26, .070), r=Leg(.084, -.016, 11, 20, .07), R=Arm("chest", (.180, .110, .230), (1, -.7, .1), (0, 1, .1), (-.9, 0, -.2), FIST, 5))
    bob = up.but(hips=(up.hips[0], .010 if b.f else -.010, .025), spine=(up.spine[0] + 7, up.spine[1], up.spine[2] + 2), head=(up.head[0] + 5, up.head[1], up.head[2] - 2), l=up.l.but(heel=20) if b.f else Leg(.108, .120, 16, 16, .24, .010), r=up.r.but(heel=74, y=.170) if b.f else up.r.but(heel=28), R=up.R.move(y=-.070, z=.030), L=up.L.move(y=-.030))
    near = up.add(hips=(0, -.010, -.006), spine=(3, 0, 1), R=(0, -.045, .025))
    return Keys(K(0, s), K(.25, dip), K(.48, way, go=True), K(.62, near, go=True), K(.74, up), K(.88, bob), K(1.06, up.add(head=(-2, 0, 2))), K(1.38, up.add(spine=(2, 0, 1), head=(1, 0, 1), R=(0, -.010, 0))), K(1.64, way.but(R=way.R.move(y=-.06)), go=True), K(2.1, s), lag=dict(arms=.02, grips=.04, head=.03))


# 鼓掌：左掌斜着摊在胸前，右掌落上去，两只手交叉着、指头错开，抬着脸看人，拍一下点一下头。女生举得高、拍得碎；男生低一点、慢一点、幅度大，身子跟着往前送。第一下在 .40 秒，往后女生每 .27、男生每 .30 秒一下（都落在整帧上），最后一下张得大，拍住停一停。
@act("Clap", "clap", face="grin")
def clap(b):
    s = b.stand
    if b.f: hit = s.but(spine=(2, -3, -1), head=(-1, -6, 8), L=Arm("chest", (.046, -.010, .206), (.45, -1, -.5), (-.45, .25, .85), (-.62, .62, -.45), STIFF, 2), R=Arm("chest", (.041, -.033, .215), (.45, -1, -.4), (-.34, .75, .57), (-.62, -.62, .45), STIFF, 2)); gap, wide, R, L = 8 / 30, (1, .8, .95, .75, 1.3), (.075, .045, -.010), (.030, -.022, 0)
    else: hit = s.but(spine=(4, 3, .6), head=(-3, -2, -4), L=Arm("chest", (.046, -.080, .225), (.45, -1, -.5), (-.45, .30, .85), (-.62, .62, -.45), STIFF, 1), R=Arm("chest", (.041, -.103, .234), (.45, -1, -.4), (-.34, .75, .57), (-.62, -.62, .45), STIFF, 1)); gap, wide, R, L = 9 / 30, (1, .85, .95, 1.25), (.120, .060, -.010), (.045, -.030, 0)
    on, off = lambda i: hit.add(spine=(2, 0, 0), head=(2, 0, 3 * (-1) ** (i + 1)), shrug=3), lambda k: hit.add(head=(-2, 0, 0), R=tuple(v * k for v in R), L=tuple(v * k for v in L))
    keys, t = [K(0, s), K(.27, off(1))], .40
    for i, k in enumerate(wide): keys += [K(t, on(i), "in"), K(t + gap / 2, off(k), "out")]; t += gap + (2 / 30 if k > 1 else 0)
    last = on(len(wide)); return Keys(*keys, K(t, last, "lin"), K(t + .17, last.add(head=(-1, 0, 0), L=(0, -.006, 0), R=(0, -.006, 0))), K(t + .62, s), lag=dict(arms=0, grips=.02, head=.03))
