"""序章「缓存海」里 DeepSeek 一个人的几段：缩成一团，躲在人身后，捂着耳朵蹲下，抬起头，站直了直视自己的影子，打完瘫在沙地上，被光托起来。
海底能呼吸，头发、衣服、尾巴由弹簧去漂，身子照陆地上的动。前七段是连帽衫，手缩在袖子里，靠袖子的形状说话；后三段是战斗服，手上没有勺子。
"""
from k import *

DS, DSB = "deepseek", "deepseek_battle"
S = LEAD["deepseek"]
TUCK = Grip(.55, .63, .70, .77, .45, .7)                  # 手蜷在袖口里
DROOP = Grip(.45, .55, .64, .72, .45, .6, -.55)             # 比 TUCK 松一点，露两三个指尖
FLAP = Grip(.26, .33, .41, .49, .3, .5, -.45)             # 软软地垂在袖口里
SHUT = Grip(.84, .88, .92, .95, .80, .9, -.5)               # 整只手攥着缩进袖子，外面只剩一截空袖口
PRESS = Grip(.08, .12, .17, .23, .2, .45, -.5)            # 按在胸前、撑在地上


def shiver(much, *bursts):
    """发抖：两个不成倍数的频率叠着，一直有一点，在 bursts（秒, 多宽, 多重）那几阵里厉害。只抖肩和头，脚和胯不动。"""
    def f(t, T):
        k = much * (.35 + sum(a * math.exp(-(min(abs(t - at), T - abs(t - at)) / w) ** 2) for at, w, a in bursts)); a, b = wave(t, T, round(T * 6.9)), wave(t, T, round(T * 8.6), .3)
        return dict(spine=(.18 * k * b, .22 * k * a, 0), head=(.30 * k * a, .28 * k * b, .55 * k * (a + .5 * b)), shrug=1.1 * k * (a + .7 * b))
    return f

def still(much=1, times=2):
    """坐着、蹲着的呼吸：胯和脚一点不动，两段互相换的时候接得上。"""
    return lambda t, T: dict(spine=(-.9 * much * wave(t, T, times), .5 * much * wave(t, T, 1, .15), 0), head=(.6 * much * wave(t, T, times, .1), 1.0 * much * wave(t, T, 1, .66), .7 * much * wave(t, T, 1, .9)), shrug=1.0 * much * wave(t, T, times))


# ---------------------------------------------------------------- 礁石后面：缩成一团
HUG = S.but(hips=(0, -.810, 0), pelvis=(-4, 0, 0), spine=(72, 0, 0), head=(17, 0, 4), l=Leg(.020, .435, -3, 0, 0, 0, (-.25, 1, .2)), r=Leg(.026, .395, -3, 0, 0, 0, (-.22, 1, .2)),
            R=Arm("root", (-.030, .345, .425), (1, -.6, -.1), (-1, -.10, -.35), (0, .1, -1), TUCK, 10), L=Arm("root", (-.030, .415, .415), (1, -.6, -.1), (-.85, -.50, -.45), (-.35, .1, -1), SHUT, 10))

# 两膝收在胸前，两只袖子叠着抱住小腿，下半张脸埋在后面。外面沙沙地走过去一个东西：眼睛先到左边，跟着它慢慢移到右边，嘴一直埋在袖子后面，过到正前面时往里一缩；走远了才喘一口气。
@move("HugKnees", pose="hug_knees", say="HugKneesTalk", seat=True, who=DS, on=("mat",), face="scared")
def hug_knees(b):
    up = dict(L=(0, .024, 0), R=(0, .020, 0)); left = HUG.but(spine=(75, -7, 0), head=(23, -23, 3)).add(**up); duck = HUG.add(spine=(4, 0, 0), head=(4, -4, 1), shrug=6); right = HUG.but(spine=(76, 3, 0), head=(25, 21, 5)).add(**up)
    return Loop(8, [K(0, HUG), K(1.0, HUG.add(head=(1, 1, 1))), K(1.35, left, "out"), K(2.2, left.add(head=(0, 3, 0))), K(3.3, duck, go=True), K(4.6, right, "io"), K(5.6, right.add(head=(-1, 3, 1))), K(6.5, HUG.add(spine=(-3, 0, 0), head=(-2, 6, 0), shrug=3)), K(7.3, HUG.add(shrug=-3))],
                still(.5), shiver(1, (1.5, .5, 1), (3.3, .7, 1.5), (5.2, .35, .8), (6.9, .4, .6)))

# 跟蹲在右前方的人小声说话：下巴从膝盖上抬起来。右边袖子松开、伸出食指往外面一指，左边袖子还压在膝盖上；两只袖子攥到一起抵着嘴；说到害怕的又往里缩。
@move("HugKneesTalk", seat=True, who=DS, on=("mat",), face="scared")
def hug_knees_talk(b):
    s = HUG.but(spine=(56, 8, 0), head=(0, 30, 7)); out = s.but(spine=(48, 14, 1), head=(-3, 40, 4), R=Arm("root", (.415, .455, .375), (-1, -.5, -.5), (.80, .36, .46), (-.3, -.9, .3), Grip(.06, .80, .86, .92, .6, .8, -.5), 6), L=HUG.L.but(at=(-.035, .370, .400), fingers=(-.90, -.05, -.10), shrug=6)); off = s.but(spine=(53, 10, 0), head=(0, 34, 6), L=HUG.L.but(at=(-.032, .390, .410), fingers=(-.90, -.20, -.20), shrug=8), R=Arm("root", (.290, .410, .440), (.5, -.8, -.5), (.40, .12, .90), (-.4, -.9, -.3), SHUT, 8)); poke = out.but(R=out.R.but(at=(.390, .430, .390), grip=SHUT))
    hush = s.but(spine=(47, 8, 0), head=(9, 26, -4), R=Arm("head", (.040, -.095, .170), (.9, -1, .1), (-.70, .70, -.20), (-.3, -.2, -1), TUCK, 10), L=Arm("head", (.020, -.050, .185), (.9, -1, .1), (-.80, .60, -.10), (-.3, -.2, -1), TUCK, 10)); apart_ = s.but(spine=(51, 8, 0), head=(4, 28, 2), R=Arm("root", (.090, .440, .470), (1, -.7, -.2), (-.65, .45, .30), (-.1, 0, -1), TUCK, 9), L=Arm("root", (.070, .500, .455), (1, -.7, -.2), (-.65, .40, .30), (-.1, 0, -1), TUCK, 9))
    low = HUG.but(spine=(68, 5, 0), head=(13, 18, 9)).add(shrug=5)
    return Loop(8, [K(0, s), K(.40, off, go=True), K(.68, poke), K(.90, out, "out"), K(1.38, out.add(head=(1, -6, 1), R=(-.008, -.012, 0))), K(1.70, off, go=True), K(2.10, s), K(2.55, s.add(head=(2, -1, 1))), K(2.90, apart_, go=True), K(3.30, hush), K(4.25, hush.add(head=(-3, 3, 1))), K(4.60, apart_, go=True), K(5.00, s), K(5.45, s.add(head=(-1, 1, -1))), K(6.15, low), K(6.95, low.add(head=(-1, 2, 1))), K(7.65, s)],
                still(.5), shiver(.7, (3.6, .5, 1), (6.4, .5, 1.3)), lag=dict(arms=.02))


# ---------------------------------------------------------------- 灯塔脚下：躲在主角左后方
# 主角站在她右前方（右 .37 米、男生 .34 米，前 .25 米），和她朝同一边。两只袖口一前一后揪住主角左边的袖子，脸从那条胳膊旁边露出来，抬着眼睛看前面。忽然往那条胳膊后面一缩，只剩一只眼睛露在外面，过一会儿才又从另一边探出来。
GRAB = S.but(hips=(-.008, -.030, .010), pelvis=(6, 6, 0), spine=(14, 8, 0), head=(6, -4, 5), l=Leg(.040, -.030, -8, 0, -.20), r=Leg(.036, .030, -6, 0, -.20),
             R=Arm("root", (.225, 1.030, .200), (.8, -1, -.5), (-.35, .15, 1), (-1, 0, -.2), TUCK, 9), L=Arm("root", (-.095, 1.115, .275), (.1, -1, 0), (-1, .22, .20), (0, -.3, -1), TUCK, 3))

@move("Clutch", pose="clutch", say="Clutch", who=DS, face="scared")
def clutch(b):
    hide = GRAB.but(hips=(.038, -.074, .004), pelvis=(9, 9, 2), spine=(24, 13, 8), head=(12, 9, 6), l=GRAB.l.but(heel=16, knee=-.30)).add(shrug=5); peek = GRAB.but(hips=(-.016, -.018, .014), pelvis=(5, 3, -1), spine=(9, 1, -2), head=(3, -13, -7), r=GRAB.r.but(heel=10))
    return Loop(8, [K(0, GRAB), K(2.7, GRAB.add(head=(1, 1, 0))), K(3.0, hide, "out"), K(4.0, hide.add(head=(1, 1, 1))), K(4.9, peek), K(6.4, peek.add(head=(0, -3, -1))), K(7.4, GRAB)], still(.5), shiver(.9, (1.2, .5, .8), (3.3, .6, 1.5), (5.6, .35, .6)), lag=dict(arms=0))


# ---------------------------------------------------------------- 影子说完那句话：捂住耳朵蹲下，再抬起头，站起来
CROUCH = S.but(hips=(.027, -.555, .112), pelvis=(20, 40, 0), r=Leg(.046, -.014, 42, 42, .70), l=Leg(.053, -.027, -42, 46, -.95))
BALL = CROUCH.but(spine=(66, 25, 0), head=(30, 9, -7), R=Arm("head", (.128, .012, .010), (.50, -1, .35), (-.20, 1, -.35), (-1, -.1, 0), FIST, 8), L=Arm("head", (.128, -.045, .062), (.80, -1, .40), (-.20, 1, -.35), (-1, -.1, 0), FIST, 8))
KNEEL = CROUCH.but(spine=(16, 22, 0), head=(-20, 30, -4), R=Arm("chest", (.095, -.085, .180), (1, -.4, -.2), (-.66, -.14, .45), (-.35, -.55, -.75), DROOP, 6), L=Arm("chest", (.090, .090, .175), (.7, -1, -.1), (-.40, .75, .45), (-.8, -.2, -.3), TUCK, 8))

# 膝盖并着蹲在脚尖上，背弓下来，两只袖子一高一低按着耳根，闭着眼，头埋下去。隔一会儿捂得更紧，整个人又往里缩一下。
@move("CoverEars", pose="cover_ears", free=True, who=DS, face="hurt")
def cover_ears(b):
    low = dict(hips=(.027, -.575, .122), R=BALL.R.but(elbow=(-.32, -1, .50)), L=BALL.L.but(elbow=(.10, -1, .45))); tight = BALL.but(spine=(72, 14, 0), head=(37, 7, -11), **low).add(shrug=-2, R=(-.012, .004, 0), L=(-.012, .006, 0)); other = BALL.but(spine=(70, 15, 2), head=(35, 12, 9), **{**low, "R": BALL.R.but(elbow=(-.20, -1, .50))}).add(shrug=-2, R=(-.012, .004, 0), L=(-.012, .004, 0))
    return Loop(8, [K(0, BALL), K(1.74, BALL.add(head=(-2, 1, 1))), K(2.02, tight, "out"), K(2.9, tight.add(head=(1, 0, -1))), K(4.2, BALL), K(5.24, BALL.add(head=(-2, 1, 1))), K(5.52, other, "out"), K(6.3, other.add(head=(1, 0, 1))), K(7.6, BALL)], still(.5), shiver(1, (2.2, .5, 1.4), (4.6, .3, .7), (5.8, .5, 1.5)), lag=dict(arms=.05))

# 两手从耳朵上松开，停在脸颊和锁骨前面，仰起脸看着右前方的主角；垂下眼睛想，左边袖口抵着下巴，想得很慢很清楚；再抬起来的时候眼睛亮了，两只袖子收到胸口。
@move("KneelUp", pose="ears_off", say="KneelUp", free=True, who=DS, face=((0, "scared"), (2.45, "think"), (5.45, "gentle"), (7.6, "neutral")))
def kneel_up(b):
    down = KNEEL.but(spine=(25, 26, 2), head=(16, 16, 7), R=KNEEL.R.but(at=(.080, -.115, .180), fingers=(-.70, -.18, .40), shrug=4), L=KNEEL.L.but(at=(.060, .118, .172), fingers=(-.55, .65, .40), shrug=10)); bright = KNEEL.but(spine=(11, 21, -1), head=(-24, 32, 3)); hold = bright.but(R=Arm("chest", (.015, -.075, .180), (.8, -1, -.1), (-.75, .45, .15), (-.2, .1, -1), TUCK, 3), L=Arm("chest", (.030, .020, .235), (.8, -1, -.1), (-.80, .45, .10), (-.1, .1, -1), TUCK, 3))
    return Loop(8, [K(0, KNEEL), K(2.2, KNEEL.add(head=(0, 1, 1))), K(3.0, down, "io5"), K(4.5, down.add(head=(1, -2, 2))), K(5.35, KNEEL.but(spine=(18, 23, 1), head=(-8, 27, 1))), K(5.8, bright, "out"), K(6.4, hold), K(7.0, hold.add(head=(1, 0, 1))), K(7.75, KNEEL.add(head=(1, 0, 0)))], still(.7), shiver(.45, (.6, .5, 1)))


# ---------------------------------------------------------------- 站直了，看着自己的影子
FACE = S.but(hips=(0, -.004, .006), pelvis=(1, 0, 0), spine=(-4, 0, 0), head=(-5, 0, 0), l=Leg(.080, .072, 6, 0, .02), r=Leg(.072, -.030, 14, 0, .04),
             R=Arm("chest", (.008, -.066, .176), (1, -1, -.2), (-.88, .28, .10), (-.1, .1, -1), FIST), L=Arm("shoulder", (.150, -.355, .075), (.5, .1, -.9), (-.10, -1, .40), (-1, 0, -.1), Grip(1, 1, 1, 1, .9, .8, -.45), 0))

# 撑着膝盖站起来：左手撑在膝头最后才离开，右手先松；弓着背起到一半晃了一下，左边袖子甩出去找平衡，脚踩住了，再从腰到胸到头一节一节直起来，停在 FaceIt 开头那副。
@move("GetUp", act="get_up", upper=False, free=True, who=DS, face=((0, "gentle"), (.35, "focus"), (1.0, "scared"), (1.5, "focus")), in_=.15, out_=.1)
def get_up(b):
    g = Grip(.28, .34, .40, .48, .3, .5, -.65); lean = lambda x, y, z, f=(-.10, -.80, .60), shrug=7: Arm("root", (x, y, z), (.8, .2, -.8), f, (-.10, -.60, -.80), g, shrug)
    dip = CROUCH.but(hips=(.027, -.565, .110), spine=(38, 24, 0), head=(16, 16, 0), R=lean(.235, .405, .295, (0, -.70, .72)), L=lean(-.030, .365, .275, (-.20, -.75, .65)))
    push = S.but(hips=(.015, -.360, .050), pelvis=(26, 20, 0), spine=(48, 12, 0), head=(24, 8, -2), r=Leg(.056, -.018, 26, 26, .30), l=Leg(.066, .015, -14, 26, -.40, .025), R=lean(.165, .495, .335, (-.05, -.88, .45)), L=lean(.000, .485, .355, (-.05, -.85, .50), 9))
    half = S.but(hips=(-.020, -.165, .000), pelvis=(26, 6, -2), spine=(44, 8, -7), head=(15, 2, 3), r=Leg(.060, -.022, 16, 10, .10), l=Leg(.080, .055, 4, 0, -.05), R=lean(.165, .775, .215, (-.25, -.85, .45), 3), L=lean(.112, .652, .280, (.0, -.93, .30), 8))
    tilt = half.but(hips=(-.040, -.120, -.006), pelvis=(18, 2, -6), spine=(28, -5, -14), head=(4, -8, -15), r=Leg(.105, -.030, 14, 14, .10, .070), l=Leg(.080, .062, 6, 0, .04), R=Arm("shoulder", (.165, -.300, .160), (.6, 0, -.8), (.30, -.80, .50), (-.8, -.5, 0), FLAP, 6), L=Arm("shoulder", (.310, -.130, .080), (.4, -.4, -.8), (.88, .15, .35), (-.1, -1, .1), FLAP, 10))
    catch = FACE.but(hips=(.006, -.075, .000), pelvis=(16, 0, 1), spine=(32, 2, 3), head=(24, 0, 4), R=Arm("shoulder", (.085, -.330, .190), (.7, 0, -.7), (-.10, -.80, .60), (-.8, -.3, -.5), TUCK, 3), L=Arm("shoulder", (.190, -.330, .090), (.6, 0, -.8), (.40, -.90, .20), (-.9, -.4, 0), TUCK, 4))
    rise = FACE.but(hips=(0, -.014, .004), pelvis=(6, 0, 0), spine=(20, 0, 0), head=(26, 0, 2), R=Arm("chest", (.050, -.165, .200), (1, -.8, -.3), (-.70, .30, .50), (-.2, -.2, -1), TUCK, 3))
    chest = FACE.but(spine=(3, 0, 0), head=(17, 0, 1))
    return Keys(K(0, KNEEL), K(.32, dip), K(.62, push, go=True), K(.94, half, go=True), K(1.22, tilt), K(1.30, tilt.add(spine=(0, 0, -1), L=(0, .008, 0))), K(1.55, catch), K(1.86, rise), K(2.12, chest), K(2.38, FACE, "over"), K(2.55, FACE), layers=(shiver(.4),), lag=dict(arms=.02))

# 这一场里第一次站直：下巴抬着，两脚踩实，一只袖子攥在胸口，另一只在身侧攥成拳，还有一点点抖。
# 「你就是我」：胸口那只手松开，按住自己；「但我还不想变成你」：重心顶上去，左手往前一挡；松了拳头低头笑一下，再抬起来。
@move("FaceIt", pose="face_it", say="FaceIt", who=DS, face=((0, "focus"), (5.75, "smile"), (7.5, "focus")))
def face_it(b):
    me = FACE.but(spine=(-1, 3, 0), head=(3, -3, 2), R=Arm("chest", (.045, -.090, .150), (1, -.9, -.3), (-.92, .30, .05), (-.05, .1, -1), PRESS, -1)); loose = FACE.but(R=Arm("chest", (.050, -.095, .200), (1, -.9, -.2), (-.75, .45, .45), (-.2, .1, -1), FLAP))
    sweep = FACE.but(hips=(0, -.012, .012), pelvis=(3, -2, 0), spine=(0, -4, 0), head=(-1, 0, 0), L=Arm("shoulder", (.225, -.270, .200), (.6, -.2, -.8), (.45, -.70, .55), (-.4, -.9, .2), TUCK, 2))
    no = FACE.but(hips=(0, -.012, .088), pelvis=(4, 4, 0), spine=(0, 17, 0), head=(-4, -11, -2), r=FACE.r.but(heel=28, knee=0), R=FACE.R.but(at=(.050, -.150, .150), fingers=(-.90, .10, .05)), L=Arm("shoulder", (.140, -.065, .370), (.6, -1, -.4), (-.05, .90, .30), (-.10, -.30, .95), Grip(.10, .13, .17, .22, .25, .3, -.55), 7))
    tip_ = FACE.but(spine=(-1, 0, 0), head=(3, -3, 9)); shy = FACE.but(spine=(5, 0, 0), head=(16, -7, 9), R=FACE.R.but(at=(.020, -.120, .195), fingers=(-.80, .45, .25), grip=TUCK, shrug=-3), L=FACE.L.but(at=(.135, -.380, .050), grip=SOFT, shrug=-3)); up = FACE.but(spine=(-4, 0, 0), head=(-7, 0, 5))
    return Loop(8, [K(0, FACE), K(.30, FACE), K(.62, loose, go=True), K(.92, me), K(1.60, me.add(head=(1, 0, 0))), K(2.05, FACE), K(2.55, FACE.add(head=(1, 0, 0))), K(2.85, sweep, go=True), K(3.20, no, "io"), K(4.20, no.add(L=(0, .006, -.006))), K(4.62, sweep, go=True), K(5.0, FACE), K(5.45, FACE), K(5.72, tip_, go=True), K(6.05, shy), K(6.45, shy.add(head=(-1, 1, 1))), K(6.95, up), K(7.7, FACE)],
                alive(.45), shiver(.4, (1.2, .5, .5), (2.4, .4, .6)), lag=dict(arms=.03))


# ---------------------------------------------------------------- 打完了，浮上去：战斗服
PROP = Arm("root", (.212, .076, -.268), (.5, .1, -1), (.78, -.34, -.52), (-.1, -1, .1), PRESS, 1)      # 战斗服的胳膊短，人往后靠、往一边歪，手才够得到地
SLUMP = S.but(hips=(0, -.805, 0), pelvis=(-41, -10, 0), spine=(-27, -4, 4), head=(9, 3, 13), l=Leg(.47, .29, -72, 140, 0, .039, (-.81, .11, .57)), r=Leg(-.34, .215, 70, 140, 0, .034, (.77, .02, .63)), R=PROP, L=PROP.but(at=(.140, .076, -.200), fingers=(.90, -.32, .15)))
ONTO_R, LAP_L = PROP.but(at=(.246, .084, -.140), fingers=(.90, -.32, -.12), shrug=1), Arm("root", (-.020, .235, .128), (1, -.2, -.5), (-.80, -.20, .50), (-.05, -1, -.05), FLAP, -3)      # 歪在右手上，左手搁在裙子上

# 瘫坐在沙地上：两腿并着往左边一摊，两手撑在身后，肩塌着。仰头长出一口气；左手没力气了，滑到腿上，人歪在右胳膊上，头慢慢耷拉下去，点了一下猛地惊醒，又塌回去。
@move("Slump", pose="slump", say="SlumpTalk", seat=True, who=DSB, on=("mat",), face=((0, "relief"), (4.9, "sleepy"), (7.15, "asleep"), (7.4, "surprised"), (7.9, "sleepy")))
def slump(b):
    back = SLUMP.but(spine=(-33, -3, -3), head=(-28, 2, -8), L=SLUMP.L.but(at=(.120, .084, -.145), fingers=(.80, -.40, .45))).add(shrugR=6, shrugL=1); sag = SLUMP.but(spine=(-16, -5, 5), head=(6, 0, 4), R=ONTO_R.but(at=(.225, .084, -.185)), L=Arm("root", (.150, .222, .045), (1, -.1, -.6), (.10, -.55, .80), (-.3, -1, -.1), FLAP, 2))
    loll = SLUMP.but(pelvis=(-30, -10, 6), spine=(0, -7, 18), head=(13, 4, 21), R=ONTO_R, L=LAP_L); wake = loll.but(spine=(-6, -5, 13), head=(-3, 12, 9)).add(shrugL=6, shrugR=2); lift = SLUMP.but(spine=(-10, -5, 5), head=(5, 3, 10), L=Arm("root", (.180, .200, .000), (1, -.1, -.6), (.60, -.55, .55), (-.3, -1, -.1), FLAP, 2))
    return Loop(10, [K(0, SLUMP), K(1.5, back), K(2.6, back.add(head=(-1, 1, 1), shrug=2)), K(3.6, SLUMP.add(head=(3, 0, 1), shrug=-3)), K(4.3, sag, go=True), K(5.0, loll.but(head=(8, 4, 14))), K(6.6, loll), K(7.3, loll.add(spine=(2, 0, 0), head=(9, 0, 2)), "in"), K(7.5, wake, "out"), K(7.85, wake.add(head=(1, 2, 0))), K(8.65, loll.but(head=(8, 4, 16))), K(9.3, lift, go=True)], still(.9, 3), lag=dict(arms=.02))

# 跟坐在右边的人说话：有气无力地抬起右手摆两下，不接受反驳；左手按在胸口，低着头小声说；拿右边袖口蹭一下眼睛。
@move("SlumpTalk", seat=True, who=DSB, on=("mat",), face=((0, "sleepy"), (2.6, "gentle"), (5.3, "sleepy"), (5.95, "asleep"), (6.75, "sleepy")))
def slump_talk(b):
    s = SLUMP.but(spine=(-25, 5, 3), head=(4, 28, 10)); limp = Grip(.30, .38, .46, .54, .3, .5, -.45)
    up = s.but(spine=(-10, 7, -7), head=(1, 32, 1), R=Arm("shoulder", (.130, .010, .200), (.6, -1, -.3), (.30, .80, .40), (-.1, -.45, .9), Grip(.22, .28, .35, .42, .2, .4, -.45), 2)); flop = up.but(head=(5, 30, 4), R=up.R.but(at=(.195, -.015, .195), fingers=(.68, .55, .42), palm=(-.2, -.45, .85))); half = up.but(head=(4, 31, 3), R=up.R.but(at=(.158, -.004, .198), fingers=(.46, .68, .41), palm=(-.15, -.45, .87)))
    lift = s.but(spine=(-11, 6, -4), R=Arm("shoulder", (.230, -.240, .040), (.7, -.3, -.9), (.55, -.60, .55), (-.4, -.9, 0), limp, 3)); vow = s.but(spine=(-8, 2, 13), head=(18, 15, 12), R=ONTO_R.but(at=(.235, .084, -.175)), L=Arm("chest", (.050, -.060, .135), (1, -1, -.3), (-.80, .52, .08), (-.05, .1, -1), Grip(.20, .26, .32, .38, .25, .5, -.6), 1))
    reach = s.but(spine=(-8, 4, 5), head=(11, 22, 9), L=Arm("shoulder", (.170, -.230, .130), (.8, -.3, -.8), (-.10, -.40, .90), (-.6, -.7, -.2), limp, 3)); rub = s.but(spine=(-6, 4, -8), head=(12, 16, -7), R=Arm("head", (.098, -.012, .140), (.6, -1, .1), (-.42, .90, .05), (-.25, 0, -1), Grip(.78, .82, .86, .90, .6, .9), 8))
    return Loop(8, [K(0, s), K(.50, lift, go=True), K(.90, up), K(1.24, flop), K(1.54, half), K(1.86, lift, go=True), K(2.14, s), K(2.50, s.add(head=(2, -3, 0))), K(2.95, reach, go=True), K(3.42, vow), K(4.12, vow.add(head=(1, 3, 1))), K(4.62, reach, go=True), K(5.08, s), K(5.22, s), K(5.54, lift, go=True), K(6.04, rub), K(6.26, rub.add(R=(-.018, -.006, 0))), K(6.48, rub.add(R=(.004, .004, 0))), K(6.72, rub.add(R=(-.016, -.005, 0))), K(7.10, lift, go=True), K(7.55, s)],
                still(.6), lag=dict(arms=.02))

# 被光柱往上托：人是直的，脚尖垂着，右手托着光，左手垂着漂。仰着脸看上面；低下来看看右边的主角，伸一下手（5.1–6.1 秒，和 sea_two.py 的 Float 伸手对得上，两段要同时开始放），收回来捂在胸口，再抬起头。
U = .375                                                  # 离地多高（1.62 米的身材），换成她是脚底三十厘米出头
@move("Float_deepseek", free=True, who=DSB, face="gentle")
def float_up(b):
    s = S.but(hips=(0, U, 0), pelvis=(-4, 0, 0), spine=(-6, 0, 0), head=(-25, 3, 6), l=Leg(.046, -.005, 2, 48, 0, U), r=Leg(.034, -.135, -4, 58, -.05, U + .065),
              R=Arm("shoulder", (.245, -.180, .080), (.1, -1, -.4), (.72, .30, .40), (-.35, .90, .3), Grip(.12, .17, .23, .30, .15, .3, -.3)), L=Arm("shoulder", (.190, -.264, .085), (.3, -.6, -.9), (.55, -.60, .40), (-.55, -.65, .2), Grip(.16, .22, .29, .37, .2, .3, -.3)))
    see_ = s.but(spine=(-2, 9, 1), head=(1, 32, 7), R=s.R.but(at=(.170, -.262, .130), elbow=(.4, -.8, -.7), fingers=(.45, -.35, .70), palm=(-.85, .15, .4), grip=Grip(.14, .19, .25, .33, .2, .3, -.4))); give = see_.but(spine=(-1, 17, 2), head=(1, 36, 5), R=Arm("shoulder", (.195, -.115, .200), (.1, -1, -.2), (.86, .08, .40), (-.10, .97, .1), Grip(.10, .16, .23, .31, .12, .25, -.3), 3)); back = see_.but(head=(4, 31, 9), R=Arm("chest", (.030, -.060, .165), (.8, -1, -.2), (-.80, .45, .20), (-.1, .1, -1), Grip(.35, .42, .49, .55, .35, .5, -.5), 3))
    drift = lambda t, T: (lambda y: dict(hips=(.004 * wave(t, T, 1, .2), y, 0), l=dict(y=y, z=.010 * wave(t, T, 1, .35)), r=dict(y=y, z=.014 * wave(t, T, 1, .55)), pelvis=(0, 0, 1.1 * wave(t, T, 1, .2)), spine=(-.8 * wave(t, T, 2), 0, .8 * wave(t, T, 1, .1)), head=(.8 * wave(t, T, 2, .2), 0, 0), R=(0, .012 * wave(t, T, 1, .85), 0), L=(0, .014 * wave(t, T, 1, .8), 0)))(.016 * wave(t, T, 1))
    return Loop(8, [K(0, s), K(2.3, s.add(head=(-1, -3, 1))), K(3.2, see_), K(4.3, see_.add(head=(1, 1, 1))), K(5.1, give), K(6.1, give.add(R=(.004, .003, 0))), K(6.75, back), K(7.2, back.add(head=(1, 0, 1))), K(7.6, s.but(head=(-14, 9, 7), R=way(back.R.but(on="shoulder", at=(.060, -.190, .220)), s.R, .45, (.35, .45, .80)).but(palm=(-.55, .60, -.45))), go=True)], drift)
