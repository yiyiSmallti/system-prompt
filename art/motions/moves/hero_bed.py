"""主角（陪伴生，男女各一份）等结果和躺在床上的几段。两个人睡相不一样：女生两条腿叠着收到靠墙那边，裙子顺着压住；男生仰着，一条腿曲起来。
房间里床的右边是墙，镜头都在左手边：脸让给左边，枕在头下的是右手，左手放低；女生的腿不朝左边收，从床尾那头会看进裙子里。
真床上的被子是硬的，褶子高十来厘米：手、肘、膝盖都照真床的高低放。坐起来时左手撑在朝外 .3、朝头 1.2（"root"）那儿，床上的玩偶得让开这一块，也别挡在 home_side 和脸中间。"""
import math
from k import *


def hero(name, **k):
    """男女各登记一份，预览各用各的人。"""
    def deco(fn):
        move(name, sex="f", who="player_female", **k)(fn)
        return move(name, sex="m", who="player_male", **k)(fn)
    return deco


EASY = Grip(.16, .20, .24, .28, .22, .50, -.55)            # 松着的手，手指并着，不像耙子

class Restless(Pose):
    """叠加层里多认两样：heel 右脚跟再抬几度，sway 右膝往外偏多少。"""
    def add(self, heel=0, sway=0, **k):
        q = super().add(**k); a = q.r.aim; q.r = q.r.but(heel=q.r.heel + heel, aim=a and (a[0] + sway, *a[1:])); return q

def rolls(starts, side="R", gap=.075, much=.30):
    """手指从小指到食指一根一根敲下去，starts 是每一轮从哪一秒开始。"""
    def f(t, T): return {"grip" + side: (*(-much * sum(math.sin(math.pi * u) for r in starts if 0 < (u := (t - r - gap * (3 - i)) / .16) < 1) for i in range(4)), 0, 0, 0)}
    return f


# ---------------------------------------------------------------- 坐着
# 等结果：左手撑着脸往旁边看，右手指头一轮一轮敲桌子；低头瞄一眼桌面，脚跟跟着抖；再往另一边望一下。
# 女生巴掌托着下巴，望过去时手跟着头一起转；男生拳头顶着腮，望过去时胳膊抱回桌上，指头接着敲。
@hero("SitFidget", pose="sit_fidget", seat=True, desk=True, on=("chair", "desk"), face="concerned")
def fidget(b):
    p = Restless(**vars(b.table)).but(hips=(0, -.377, -.020), pelvis=(12, 0, 0), R=Arm("root", (.060, .776, .315) if b.f else (.080, .770, .315), (1, -.45, -.45), (-.30, 0, 1), (.06, -1, .03), Grip(.24, .32, .41, .50, .36, .5, -.35)))
    if b.f:
        p = p.but(spine=(35.5, 6, 4), head=(-7, 14, -11), l=Leg(.095, .315, 7, 0, -.16), r=Leg(-.030, .175, 3, 26, -.08),
                  L=Arm("head", (.062, -.086, .078), (.6, -1, .15), (.22, 1, -.16), (-1, .16, -.10), Grip(.30, .38, .46, .54, .30, .30, -.35), 2))
        down = p.but(spine=(32, 8, 4), head=(7, 10, -13))
        up = p.but(spine=(34, -2, 6), head=(-7, -34, -8), L=Arm("head", (.034, -.100, .086), (.4, -1, .25), (.02, 1, -.02), (-1, .10, -.15), Grip(.46, .54, .60, .66, .2, .3, -.35), 2))
        away, back, taps = [K(5.2, up, "out")], [], (.25, .65, 1.05, 1.45, 3.1, 3.42, 3.74, 4.06, 7.2)
    else:
        p = p.but(spine=(38, 5, 0), head=(-9, 8, -14), l=Leg(.135, .345, 14, 0, .22), r=Leg(.105, .140, 8, 24, .20),
                  L=Arm("head", (.070, -.064, .077), (.85, -1, .10), (.12, 1, -.10), (-1, .15, .10), Grip(.72, .78, .84, .90, .45, .5, -.35), 2))
        down = p.but(spine=(37, 2, 0), head=(2, -10, -10))
        up = p.but(pelvis=(8, 0, 0), spine=(28, -4, -2), head=(-5, -25, 6), L=Arm("root", (-.030, .775, .235), (1, -.5, -.1), (-1, .05, .10), (-.05, -1, -.05), Grip(.24, .28, .33, .38, .2, .4, -.45)))
        drop = p.but(spine=(33, 0, 0), head=(-1, -10, -5), L=Arm("root", (.085, .865, .305), (1, -.6, -.2), (-.55, .80, .20), (-.60, -.50, -.55), Grip(.52, .58, .64, .70, .35, .45, -.35)))      # 拳头先离开腮帮子，头再转
        away, back, taps = [K(4.88, drop, go=True), K(5.32, up)], [K(6.70, drop.but(head=(-6, -4, -9)), go=True)], (.3, .62, .94, 3.1, 3.42, 3.74, 5.5, 5.82, 6.14, 7.3)
    jiggle = lambda t, T: dict(heel=5 * math.sin(t * 4.5 * 2 * math.pi) * max(0, min(1, (t - 2.4) / .3, (5.0 - t) / .3)))
    return Loop(8, [K(0, p), K(1.9, p.add(head=(1, 3, 0))), K(2.6, down), K(4.6, down.add(head=(1, -2, -1))), *away, K(6.3, up.add(head=(1, 4, 1))), *back, K(7.1, p)], alive(.6), rolls(taps), jiggle)


# ---------------------------------------------------------------- 躺着。整个人先当站着摆，再绕胯放平：身前是朝上，头顶朝 -z，床面在身后 .125
BED, UPPER = -.125, .10                                    # 整个人往头那边抬 .10 再摆回来，脚不会被当成踩在地上
FLOOR = (0, -BED - .905, UPPER)
PILLOW = Arm("root", (.185, 1.600, -.085), (1, -.50, -.28), (-.62, .78, .05), (0, -.05, 1), Grip(.48, .56, .64, .70, .3, .3, -.5))                    # 侧躺时垫在脸底下的胳膊
HUG = Arm("root", (-.205, 1.372, .006), (.4, -1, .9), (-.40, .88, -.21), (.10, -.12, -1), Grip(.42, .50, .56, .62, .35, .5, -.5), 6)                   # 缩到下巴跟前、揪着那只袖子的手
def _lie(b):
    """平躺：右手枕在头底下，胳膊肘压着床；左手搁在胯边，跟着胯走，上身怎么转它都不动。"""
    k = dict(whole=(-90, 0, 0), at=FLOOR, R=Arm("root", (.040, 1.574, -.024) if b.f else (.108, 1.580, -.043), (1, -.50, -.45), (-.86, .42, -.10), (-.05, .05, 1), Grip(.10, .14, .20, .26, .2, .3, -.5), -14))
    if b.f: return Restless(hips=(-.016, UPPER, .010), pelvis=(-4, 25, -13), spine=(5, 2, -2), head=(16, -20, 4), l=Leg(-.105, -.089, -85, 57, 0, .199, (-1, .20, .08)), r=Leg(.039, -.165, 90, 71, 0, .189, (1, .10, 0)),
                            L=Arm("hips", (.200, .138, .006), (.60, .35, -1.0), (-.12, -1, -.02), (-.87, 0, -.49), Grip(.12, .17, .23, .30, .2, .35, -.5)), **k)
    return Restless(hips=(-.015, UPPER, 0), pelvis=(-3, 4, -3), spine=(6, -4, 6), head=(16, -17, 3), l=Leg(.170, -.119, 34, 32, 0, .068, (.30, 0, 1)), r=Leg(.095, -.200, 5, 88, 0, .360, (.14, 0, 1)),
                    L=Arm("hips", (.200, .110, .020), (.80, -.05, -.10), (-.10, -1, -.03), (-.85, 0, -.53), Grip(.14, .20, .26, .32, .2, .35, -.5)), **k)

def _sat(p, y, r):
    """坐起来以后的朝向（俯，转，歪；-90 是躺平），换成躺着这套坐标里的数。"""
    f, u, x = (turn(about(90, X), turn(angles((p, y, r)), v)) for v in (Z, Y, X))
    return tuple(math.degrees(v) for v in (math.asin(-f[1]), math.atan2(f[0], f[2]), -math.atan2(x[1], u[1])))

# 睡不着，盯着天花板：一只手枕在头底下，另一只手的指头闲着敲；头滚到床边那侧看看几点了，滚回来，叹口气。
@hero("LieIdle", pose="lie", lie=True, on=("bed",), face=((0, "distant"), (7.6, "sigh"), (9.3, "distant")))
def lie(b):
    p = _lie(b)
    if b.f: aside, fill = p.but(spine=(5, -7, 0), head=(17, -47, -2)), p.but(spine=(1, 3, -2), head=(11, -9, 5))
    else: aside, fill = p.but(spine=(6, -11, 4), head=(17, -44, 0), R=p.R.move(x=-.030, y=.020)), p.but(spine=(2, -2, 5), head=(11, -9, 3))
    breath = lambda t, T: dict(spine=(-1.2 * wave(t, T, 3), 0, 0), head=(.6 * wave(t, T, 3, -.1), .8 * wave(t, T, 1, .3), 0), shrug=1.1 * wave(t, T, 3), sway=0 if b.f else .09 * wave(t, T, 2, .1), L=(0, 0, .003 * wave(t, T, 3, -.03)))
    return Loop(11, [K(0, p), K(2.8, p.add(head=(-1, 2, 1))), K(3.7, aside, "io5"), K(5.9, aside.add(head=(0, -2, -1))), K(7.0, fill), K(7.5, fill.add(spine=(-1, 0, 0))), K(8.5, p.add(spine=(2, 0, 0), head=(2, 0, 0)), "out"), K(9.9, p)], breath, rolls((.5, 1.0, 1.5, 9.9), "L", .09, .20))

# 躺着刷手机：一只手举着，拇指往上划，看到一条停下来，凑近一点。女生另一只手摊在枕头边；男生另一只手搭在肚子上，翘着腿，脚一晃一晃。手机的拿法和 PhoneIdle 一样。
@hero("LiePhone", pose="lie_phone", lie=True, on=("bed",), held=[Held("phone_player", "R", (-.0387, .0241, .0262), (-27.5, 154.9, -43.9))], face=((0, "neutral"), (3.2, "focus"), (6.0, "neutral")))
def lie_phone(b):
    p = _lie(b); far = Arm("chest", (.050, -.095, .235) if b.f else (.070, -.090, .240), (1, -.75, -.35), (-.615, .219, .757), (-.596, .500, -.629), Grip(.19, .25, .295, .335, .30, .75))
    close = far.but(elbow=(1, -.65, -.40), fingers=(-.68, .30, .67), palm=(-.42, .60, -.69))        # 凑近时手跟着小臂转，手腕别折，不然手背从袖口里戳出来
    if b.f:
        s = p.but(pelvis=(-4, 23, -13), spine=(6, -5, -1), head=(23, -13, 6), l=Leg(-.074, -.090, -88, 64, 0, .268, (-1, .20, .04)), r=Leg(.016, -.165, 90, 79, 0, .257, (1, .10, 0)),
                  R=far, L=Arm("root", (.290, 1.560, -.080), (1, -.45, -.35), (-.12, 1, .02), (-.15, -.02, 1), Grip(.12, .17, .23, .30, .2, .3, -.4)))
        near = s.but(hips=(-.014, UPPER, .012), pelvis=(-3, 25, -13), spine=(13, -6, -2), head=(29, -19, 9), R=close.move(x=-.008, y=.022, z=-.040), l=Leg(-.029, -.090, -88, 71, 0, .313, (-1, .20, .04)), r=Leg(-.031, -.165, 90, 86, 0, .308, (1, .10, 0)))
        low = s.but(head=(22, -14, 4), R=far.move(y=-.018, z=-.012)); rub = s.but(head=(23, -12, 5), l=s.l.but(heel=46, y=.262))
    else:
        s = p.but(hips=(0, UPPER, 0), pelvis=(-4, -4, 0), spine=(3, 0, -3), head=(14, 2, 4), l=Leg(.095, -.200, 4, 88, 0, .330, (.10, 0, 1)), r=Leg(-.121, .248, -7, 33, 0, .261, (-.30, .15, 1)),
                  R=far, L=Arm("chest", (.035, -.200, .158), (1, -.45, -.45), (-1, -.10, -.02), (-.08, 0, -1), Grip(.14, .20, .27, .34, .2, .4, -.5)))
        near = s.but(head=(16, 3, 8), R=close.move(x=-.010, y=.020, z=-.044)); low = s.but(head=(13, 0, 3), R=far.move(y=-.020, z=-.012)); rub = s
    swipe = pulse((.7, 1.35, 2.0, 5.9, 6.6), .34, gripR=(0, 0, 0, 0, .22, 0, 0))
    breath = lambda t, T: dict(spine=(-1.1 * wave(t, T, 2), 0, 0), shrug=wave(t, T, 2), heel=0 if b.f else 7 * wave(t, T, 7) * (.6 + .4 * wave(t, T, 1)))
    return Loop(8, [K(0, s), K(1.4, rub), K(2.6, s.add(head=(.5, 0, -1))), K(3.3, near, "io5"), K(5.2, near.add(head=(-1, -1, -1))), K(6.1, low), K(7.3, s)], swipe, breath)

# 翻来覆去：往墙那边缩一下，不行，又翻过来朝外侧躺，一条胳膊垫在脸底下，另一只手缩到下巴跟前，男生两条腿也蜷起来，眼睛闭紧了躺一会儿；没用，睁开眼翻回去，手背往额头上一搭，叹气。
@hero("LieToss", act="toss", lie=True, upper=False, on=("bed",), face=((0, "sleepy"), (.35, "hurt"), (1.75, "angry"), (2.45, "sigh"), (3.05, "distant")))
def toss(b):
    p = _lie(b); out = Arm("root", (.360, 1.470, -.060), (.6, -.6, -.5), (.10, 1, .05), (0, 0, 1), EASY); over = Arm("root", (.020, 1.360, .370) if b.f else (-.050, 1.380, .440), (1, -.5, .3), (-.40, .50, .80), (-.70, -.20, -.60), EASY)
    tuck = Arm("chest", (-.050, -.170, .175), (1, -.6, -.1), (-1, .10, -.10), (-.15, -.10, -1), Grip(.30, .36, .42, .48, .3, .5, -.4), 5)
    lift = dict(L=Arm("chest", (.130, -.060, .300), (1, -1, -.2), (-.30, .90, .30), (-.90, -.30, .05), EASY, 4), R=Arm("chest", (.230, .110, .120), (1, -.4, -.3), (-.55, .60, .60), (-.60, -.30, .60), EASY))
    limp = dict(R=Arm("head", (.112, .128, .120) if b.f else (.118, .118, .112), (1, -.20, -.90), (-1, .16, .04), (.05, .22, 1), Grip(.18, .26, .34, .42, .25, .3, -.45)), L=Arm("root", (.345, 1.485, -.078) if b.f else (.375, 1.500, -.078), (.8, -.6, -.3), (.12, 1, .08), (-.05, -.10, 1), Grip(.14, .19, .25, .32, .2, .3, -.4)))
    if b.f:
        coil = p.but(hips=(-.020, UPPER, .018), pelvis=(-3, 56, -14), spine=(14, 48, -8), head=(26, 40, 4), L=tuck,
                     l=Leg(-.120, -.090, -86, 62, 0, .270, (-1, .20, .04)), r=Leg(.050, -.165, 90, 76, 0, .260, (1, .10, 0)))
        swing = coil.but(pelvis=(-3, 14, -8), spine=(9, 6, -2), head=(19, -14, 2), l=Leg(-.060, -.120, -30, 50, 0, .070, (-.4, .1, 1)), r=Leg(.010, -.130, 30, 55, 0, .070, (.4, .1, 1)), **lift)
        roll = p.but(hips=(.004, UPPER, .034), pelvis=(1, -28, 0), spine=(9, -30, 2), head=(16, -50, 0), L=out, R=over, l=Leg(.020, -.140, 30, 55, 0, .080, (.40, .10, 1)), r=Leg(-.030, -.120, -40, 55, 0, .080, (-.45, .10, 1)))
        ball = p.but(hips=(.016, UPPER, .006), pelvis=(12, -34, 0), spine=(13, -58, 1), head=(23, -72, -10), L=PILLOW, R=HUG, l=Leg(-.255, -.168, 90, 74, 0, .110, (1, .22, .10)), r=Leg(.210, -.093, -90, 66, 0, .201, (-1, .08, .15)))
        snug = ball.but(spine=(18, -62, -2), head=(27, -75, -12), l=ball.l.but(heel=76, y=.140), r=ball.r.but(heel=68, y=.231))
        back = roll.but(pelvis=(0, -8, -4), spine=(4, -16, 3), l=Leg(-.005, -.120, -10, 50, 0, .065, (.05, .15, 1)), r=Leg(-.030, -.120, 10, 50, 0, .065, (.05, .15, 1)))
        flop = p.but(pelvis=(-5, 21, -12), spine=(1, 0, -4), head=(12, -20, -4), l=Leg(-.112, -.089, -80, 48, 0, .110, (-1, .20, .12)), r=Leg(.045, -.160, 85, 60, 0, .100, (1, .10, .05)), **limp)
        into = K(.34, coil), K(.54, coil.add(head=(1, 2, 0), spine=(1, 0, 0))), K(.76, swing, go=True), K(1.00, roll, go=True), K(1.30, ball)
    else:
        coil = p.but(pelvis=(-2, 9, -2), spine=(9, 9, 3), head=(21, 8, 3), L=tuck)
        swing = p.but(hips=(0, UPPER, .016), pelvis=(0, -12, 0), spine=(9, -8, 2), head=(19, -22, 1), **lift)
        roll = p.but(hips=(.012, UPPER, .034), pelvis=(2, -44, 3), spine=(10, -26, 1), head=(18, -52, 0), L=out.move(x=.030), R=over, l=Leg(.144, -.160, 59, 54, 0, .156, (.70, .10, .60)), r=Leg(-.028, .069, -34, 42, 0, .290, (-.50, .20, 1)))
        ball = p.but(hips=(.020, UPPER, .030), pelvis=(4, -78, 6), spine=(14, -72, -3), head=(20, -76, -7), L=PILLOW, R=HUG, l=Leg(.134, -.135, 90, 63, 0, .347, (1, .20, .10)), r=Leg(-.109, -.075, -90, 56, 0, .226, (-1, .35, .16)))
        snug = ball.but(spine=(17, -73, -6), head=(24, -78, -9), l=ball.l.but(x=.149, y=.387), r=ball.r.but(x=-.124, z=-.071, y=.271))
        back = roll.but(spine=(4, -20, 3)); flop = p.but(pelvis=(-5, 5, -3), spine=(1, -3, 5), head=(14, -24, -4), **limp)
        into = K(.36, coil), K(.62, swing, go=True), K(.86, roll, go=True), K(1.18, ball)
    snug = snug.but(R=HUG.but(shrug=9)); back = back.but(head=(12, -34, -4), R=over.move(x=.090, y=-.060, z=-.060))
    home = p.but(head=(14, -20, 0), R=limp["R"].move(x=.075, y=-.010, z=-.075), L=Arm("root", (.225 if b.f else .260, 1.185, .125), (-.1, -.85, -.5), (-.35, .45, .80), (-.35, -.80, .30), Grip(.24, .32, .40, .48, .3, .4, -.4)))
    return Keys(K(0, p), *into, K(1.58, snug), K(1.94, snug.add(head=(-4, 3, 2), spine=(-3, 1, 0))), K(2.26, back, go=True), K(2.58, flop), K(2.92, flop.add(spine=(-2, 0, 0), head=(-1, -3, -1))), K(3.16, home, go=True), K(3.4, p), lag=dict(spine=.04, head=.02, arms=.05))

def _awake(b, rise=0):
    """惊醒以后坐着停住的那副：左手撑在身后的被子上，右手女生揪着领结、男生按着膝盖。LieSitUp 停在这儿，BedUp 从这儿接着喘；rise 上身往上拔几度。"""
    p = _lie(b); flat = Grip(.05, .08, .13, .20, .1, .1, -.15)
    if b.f: return p.but(hips=(0, UPPER, -.030), pelvis=_sat(-24, 25, -3), spine=_sat(-20 + rise, -16, -11), head=_sat(2, -38, 3), L=Arm("root", (.300, 1.220, BED + .131), (.2, 1, -.2), (.76, -.64, -.14), (-.11, .09, -.99), flat, 13),
                         R=Arm("chest", (.020, -.050, .158), (1, -1, -.1), (-.80, .55, .02), (-.20, 0, -1), Grip(.44, .52, .60, .64, .35, .5, -.65), 6))
    return p.but(hips=(0, UPPER, -.030), pelvis=_sat(-15, 2, 1), spine=_sat(5 - rise, -18, -2), head=_sat(-6, -44, 1), l=p.l.but(y=.095), r=p.r.but(y=.340), L=Arm("root", (.270, 1.180, BED + .146), (.2, 1, -.2), (.71, -.60, -.38), (-.29, .24, -.93), flat, 12),
                 R=Arm("root", (.114, .848, .292), (1, 0, -.5), (-.08, -.96, -.10), (0, -.10, -1), Grip(.30, .34, .37, .36, .3, .3, -.15), 18))

def gasp(b):
    """惊醒以后的喘：八秒九口，两头急、中间匀下来，上身往上拔，肩膀跟着耸。两段都从 0 秒数，前一段淡出去的时候正好喘在同一口上。"""
    swell = [v - w for v, w in zip(_awake(b, 2.2).spine, _awake(b).spine)]
    def f(t, T):
        u = math.pi * t / 4; k = math.sin(9 * u + 3.46 * math.sin(u)) * (.64 + .36 * math.cos(u)) * (1 if T == 8 else max(0, min(1, (t - .82) / .1)))
        return dict(spine=[k * v for v in swell], shrug=5.5 * k, R=(0, .006 * k * b.f, .004 * k))
    return f

# 猛地坐起来：后脑勺往枕头里一压，头和肩先弹起来，坐过了头，往后一倒让左手撑住；停在那儿喘，耸着肩。右手从脑后顺着脖子滑下来，女生一把揪住领结，男生伸出去按住膝盖。
@hero("LieSitUp", act="sit_up", lie=True, upper=False, on=("bed",), face=((0, "asleep"), (.14, "surprised")), in_=.12)
def sit_up(b):
    p, rest = _lie(b), _awake(b); f = b.f; w = 0 if f else .050; l, r, prop, hold = rest.l, rest.r, rest.L, rest.R
    sat = lambda low, high, top: dict(pelvis=_sat(*low), spine=_sat(*high), head=_sat(*top)); kick = lambda a, c: dict(l=l.but(z=l.z + a), r=r.but(z=r.z + (c if f else .35 * c)))
    if f: slide = (Arm("root", (.130, 1.515, -.012), (1, -.25, -.4), (-.58, .78, .15), (-.70, -.30, .50), EASY),                       # 右手一路：脑后、脖子边、胸前、领口、揪住
                   Arm("chest", (.165, .070, .070), (1, -.4, -.3), (-.42, .80, .05), (-.82, -.45, -.20), EASY, 3),
                   Arm("chest", (.150, -.040, .120), (1, -.6, -.1), (-.60, .75, .10), (-.70, -.30, -.55), EASY, 4),
                   Arm("chest", (.090, -.060, .190), (1, -.9, -.1), (-.70, .65, .10), (-.45, -.15, -.85), EASY, 5), hold)
    else: slide = (Arm("root", (.200, 1.510, -.010), (1, -.25, -.4), (-.58, .78, .15), (-.70, -.30, .50), EASY),                       # 脑后、脖子边、胸前、膝盖上方、按住
                   Arm("chest", (.200, .066, .072), (1, -.4, -.3), (-.42, .80, .15), (-.82, -.45, -.20), EASY, 3),
                   Arm("chest", (.120, -.125, .170), (1, -.6, -.2), (-.55, .20, .80), (-.55, -.75, -.20), EASY, 4), hold.move(z=.024), hold)
    dig = p.but(spine=(-1, *p.spine[1:]), head=(6, -10, 0), L=Arm("root", (.240 + w, 1.105, .110), (.8, .2, -.7), (-.15, -1, -.20), (-.20, .15, -1), EASY, 3), R=slide[0])
    jerk = p.but(hips=(.008, UPPER, .014), **sat((-83, 24 * f, 2), (-74, -6, 0), (-50, -12, 2)), L=prop.but(at=(.245 + w, 1.170, -.020), elbow=(.6, .7, -.4), fingers=(.30, -.92, -.20), shrug=5), R=slide[1], **kick(.015, .030))
    fling = p.but(hips=(.010, UPPER, .008), **sat((-66, 24 * f, 2), (-46, -8, 0), (-20, -14, 2)), L=prop.but(at=(.260 + w, 1.215, -.010), fingers=(.50, -.82, -.26), shrug=6), R=slide[2], **kick(.030, .050))
    over = p.but(hips=(0, UPPER, -.028), **sat((-16, 24 * f, 0), (-4, -14 if f else -18, -4), (12, -26, 0)), L=prop.move(x=.008, y=-.020, z=.015).but(elbow=(.4, 1, -.2)), R=slide[3], **kick(.012, .020))
    up = rest.but(spine=_sat(-22, -14, -12) if f else _sat(3, -16, -3), head=_sat(4, -34, 5) if f else _sat(-5, -40, 2))
    return Keys(K(0, p), K(.14, dig), K(.27, jerk, go=True), K(.40, fling, go=True), K(.60, over), K(.82, up), K(1.6, rest), layers=(gasp(b),), lag=dict(spine=0, head=0, arms=.02))

# 坐起来以后：喘得肩膀一耸一耸，慢慢喘匀了，头低下去盯住脚边亮起来的手机，凑近一点看清楚；冷不丁往后一缩，又喘起来。
@hero("BedUp", pose="bed_up", lie=True, on=("bed",), face=((0, "surprised"), (2.7, "scared"), (6.3, "surprised")))
def bed_up(b):
    p, sit = _awake(b), lambda spine, head: _awake(b).but(spine=_sat(*spine), head=_sat(*head))
    look, near, shy = (sit((-14, -20, -9), (13, -40, 1)), sit((-11, -21, -8), (15, -41, -1)), sit((-23, -15, -12), (3, -35, 4))) if b.f else (sit((10, -24, -3), (9, -44, 1)), sit((13, -25, -3), (11, -45, -1)), sit((2, -17, -3), (-4, -41, 2)))
    return Loop(8, [K(0, p), K(2.0, p), K(3.0, look, "io5"), K(5.7, near), K(6.4, shy, "out"), K(7.4, p)], gasp(b))
