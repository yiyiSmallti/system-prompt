"""主角（陪伴生，男女各一份）：普通高中生，随意、不端着，熬夜，手机不离手，反应真实，心里总在吐槽。
举着手机的站姿在 k/leads.py；home(b) 是手机收起来以后的。一次性动作从 home 起、回到 home；除了吓退那段，左手都一动不动。"""
import math
from k import *


def hero(name, **k):
    """男女各登记一份，预览各用各的人。"""
    def deco(fn):
        move(name, sex="f", who="player_female", **k)(fn)
        return move(name, sex="m", who="player_male", **k)(fn)
    return deco


# 女生的手：右手勾着开衫的前襟，拇指食指在外面，后三根绕到里面；左手缩在袖子里垂着，只露一点指尖
HEM = Arm("hips", (.212, .110, .108), (.45, .05, -1), (-.40, -1, .32), (-.68, .15, -.75), Grip(.46, .60, .70, .78, .28, .42))
SLEEVE = Arm("hips", (.205, -.012, -.005), (.35, -.10, -.93), (-.01, -.99, .15), (-.99, .10, .08), SOFT, -3)
# 男生的手：左手插兜（LEAD 里的）；右手松松地垂在开衫外面，站久了搭到开衫的袋口上
DROP = Arm("shoulder", (.106, -.360, .058), (.35, 0, -1), (.07, -1, .24), (-1, 0, -.42), Grip(.16, .24, .33, .42, .28, .5))
HOOK = Arm("hips", (.225, .128, .044), (.55, .1, -1), (-.10, -1, .26), (-.80, .15, -.60), Grip(.30, .36, .43, .50, .25, .35))

def lead(b): return LEAD["hero"].but(hips=(-.026, -.016, .014), pelvis=(4, 9, 6), spine=(0, -7, -5), L=SLEEVE, r=Leg(.044, .083, -8, 18, -.30)) if b.f else LEAD["heroM"].but(hips=(.026, -.011, .013), pelvis=(0, -7, -5), spine=(6, 4, 2.2), L=LEAD["heroM"].L.move(x=.004, z=-.018), l=Leg(.126, .054, 26, 0, .26), r=Leg(.074, -.010, 7, 0, .01))
def home(b): return lead(b).but(head=(2, -8, 5), R=HEM) if b.f else lead(b).but(head=(-3, 1, -3), R=DROP)
def swap(b, s):
    """重心换到另一条腿上：女生踩实右脚、左脚跟提起来，男生右脚往前迈半步。"""
    if b.f: return s.but(hips=(.020, -.012, .030), pelvis=(4, 4, -4), spine=(s.spine[0] + 1, 0, 4.6), L=SLEEVE.move(y=.022), l=s.l.but(heel=22, knee=-.03), r=Leg(.044, .083, 2, 0, .02))
    return s.but(hips=(-.026, -.008, .024), pelvis=(-2, -5, 4), spine=(s.spine[0], 4, -2.2), L=s.L.move(x=-.004, y=.004, z=-.012), r=Leg(.118, .134, 20, 0, .24))
def halfway(b, p, q, R):
    """正在换：身子在两副中间，男生要挪的那只脚离地。"""
    mid = lambda n: tuple((x + y) / 2 for x, y in zip(getattr(p, n), getattr(q, n)))
    return p.but(hips=mid("hips"), pelvis=mid("pelvis"), spine=mid("spine"), head=mid("head"), R=R, L=SLEEVE.move(y=.011) if b.f else p.L.move(-.002, .002, -.006), l=p.l.but(heel=12) if b.f else p.l, r=Leg(.044, .083, -3, 9, -.14) if b.f else Leg(.102, .056, 14, 14, .14, .036))


# ---------------------------------------------------------------- 站着
# 停下来等人：歇在左腿上发呆；换到另一条腿，往旁边瞄一眼，再换回去。
@hero("Stand_hero")
def stand(b):
    s = home(b)
    if b.f: o = swap(b, s.but(head=(1, -8, -2), R=HEM.but(at=(.218, .062, .108), elbow=(.35, .1, -1), grip=Grip(.38, .52, .62, .72, .20, .35)))); aside = o.but(spine=(0, -6, 4.6), head=(0, -34, 4)); fiddle = s.but(R=HEM.but(at=(.212, .106, .112), grip=Grip(.54, .60, .70, .78, .36, .46)), head=(5, -3, 5)); hand = HEM.move(x=.008, y=-.022)
    else: o = swap(b, s.but(head=(-3, 4, 3), R=HOOK)); aside = o.but(spine=(6, 9, -1.6), head=(-5, 30, 4)); fiddle = s.add(head=(2, -4, -1)); hand = HOOK.move(x=.03, y=-.03)
    half = halfway(b, s, o, hand)
    return Loop(12, [K(0, s), K(2.3, fiddle), K(3.7, s.add(head=(0, 2, 0))), K(4.3, half, go=True), K(4.9, o), K(5.7, aside, "out"), K(7.5, aside.add(head=(2, 3, -1))), K(8.5, o.add(head=(2, 2, 0))), K(9.3, half, go=True), K(10.0, s.add(head=(-2, 1, -1)))], alive(.8))

# 刷手机：拇指划两下，换条腿，凑近了看；抬眼看看前面（LEAD 那副），接着看。
# 手机斜搁在手里：四指从背后绕过去搭住远的那条边，拇指悬在屏幕上。CELL 是顺着手指竖放的，手指一弯就从屏幕里穿出来，所以这里另写一个。
HELD = Held("phone_player", "R", (-.0387, .0241, .0262), (-27.5, 154.9, -43.9))
@hero("PhoneIdle", pose="phone_idle check_phone", held=[HELD], in_=.4, out_=.4)
def phone(b):
    hand = lambda at, fingers, palm: Arm("chest", at, (.55, -1, -.35), fingers, palm, Grip(.19, .25, .295, .335, .30, .75))
    if b.f: up, at, close = hand((.228, -.050, .130), (-.30, .74, .60), (-.87, .05, -.49)), hand((.135, -.070, .240), (-.45, .38, .80), (-.67, .45, -.59)), hand((.165, -.025, .200), (-.42, .55, .72), (-.74, .30, -.60))
    else: up, at, close = hand((.150, -.080, .175), (-.30, .74, .60), (-.87, .05, -.49)), hand((.127, -.055, .240), (-.41, .42, .81), (-.71, .40, -.57)), hand((.160, -.010, .205), (-.40, .55, .73), (-.75, .30, -.59))
    ahead = lead(b).add(head=(-4, 0, 0)).but(R=up); read = ahead.but(spine=(3, -5, -5), head=(14, 9, 5), R=at) if b.f else ahead.but(spine=(8, 4, .6), head=(13, 10, 5), R=at)
    o = swap(b, read.but(head=(12, 9, 2) if b.f else (11, 10, 6))); near = o.but(spine=(9 if b.f else 14, *o.spine[1:]), head=(14, 15, 7) if b.f else (12, 15, 7), R=close)
    return Loop(10, [K(0, read), K(2.0, read.add(head=(1, 2, 0))), K(2.5, halfway(b, read, o, at), go=True), K(3.0, o), K(3.6, near), K(4.4, near.add(head=(1, -2, 1))), K(4.8, halfway(b, ahead, o, close.move(.03, -.02, -.03)), go=True), K(5.3, ahead), K(6.8, ahead.add(head=(-1, -4, -1))), K(7.5, read), K(8.8, read.add(head=(1, -1, 1)))],
                alive(.7), pulse((.50, 1.36), .26, gripR=(0, 0, 0, 0, .22, 0, 0)), pulse((.72, 1.58), .30, gripR=(0, 0, 0, 0, -.30, .03, 0), R=(0, .003, .002), head=(.8, 0, 0)))


# ---------------------------------------------------------------- 说话
# 想到什么说什么：竖根手指说一条，摆摆手「不是不是」，最后单手一摊「谁知道呢」。左手不动；开口的三个时刻（0、2.7、6.4 秒）右手都收着。
@hero("Talk_hero")
def talk(b):
    s = home(b); w = 0 if b.f else .020
    one = Arm("chest", (.185 + w, -.050, .185), (.5, -1, -.3), (-.10, 1, .12), (-.55, .10, .80), Grip(0, .80, .88, .92, .62, .85))
    if b.f: no = Arm("chest", (.185, .004, .168), (.5, -1, -.1), (-.20, .84, .50), (-.36, -.45, .82), Grip(.06, .08, .11, .15, .24, .45, .1)); on = no.but(at=(.235, .000, .145), elbow=(.25, -1, -.1), fingers=(.18, .86, .46), palm=(-.05, -.46, .88))
    else: no = Arm("chest", (.185, -.035, .200), (.85, -1, -.2), (-.30, .84, .42), (-.15, -.42, .89), Grip(.06, .08, .11, .15, .26, .5, .1)); on = no.but(at=(.245, -.035, .190), elbow=(.6, -1, -.2), fingers=(.22, .86, .42), palm=(-.08, -.42, .90))
    so = Arm("chest", (.300 + w * .6, -.085, .120), (.35, -1, -.25), (.80, .42, .42), (-.30, .80, .52), Grip(.04, .10, .18, .28, .10, 0, .5), 10)
    low = s.but(R=Arm("chest", (.205 + w, -.285, .165), (.6, -.6, -.9), (-.10, -.25, 1), (-.95, .15, -.15), Grip(.26, .34, .42, .50, .28, .4)))
    if b.f: A, N, S = s.but(spine=(6, -1, -5), head=(1, -8, 8), R=one), s.but(spine=(-5, -13, -5), head=(-1, -8, -2), R=no), s.but(spine=(0, -3, -6), head=(0, 4, 11), R=so)
    else: A, N, S = s.but(spine=(12, 9, 1), head=(-3, 0, 6), R=one), s.but(spine=(0, -4, 0), head=(-4, -3, -6), R=no), s.but(spine=(4, 7, 1.5), head=(-4, 8, 9), R=so)
    S = S.but(L=s.L.but(shrug=s.L.shrug + 9)); A, N = A.add(hips=(0, 0, .010)), N.add(hips=(0, 0, -.012))
    wag = [K(3.52 + .18 * i, N.add(head=(0, -3 + 6 * (i % 2), 0)).but(R=on if i % 2 else no), go=True) for i in range(6)]
    return Loop(10, [K(0, s), K(.32, low, go=True), K(.70, A), K(1.5, A.add(head=(3, -2, -2), R=(0, -.012, .008))), K(2.3, s), K(2.75, s.add(head=(1, -3, 0))),
                     K(3.14, low, go=True), *wag, K(4.75, N.add(head=(1, 3, 2))), K(5.6, s), K(6.45, s.add(head=(2, 1, -1))), K(6.85, low, go=True), K(7.28, S), K(8.4, S.add(head=(2, -3, -2), shrug=-4)), K(9.3, s)], alive(.8))


# ---------------------------------------------------------------- 一次性的
# 挠头：手贴着肩膀绕到耳朵后面，挠几下，尴尬地笑着别过脸，再从身侧甩下来。女生挠后脑勺，男生挠后颈。
@hero("ScratchHead", act="scratch", face="grin")
def scratch(b):
    s = home(b); x, y = (0, 0) if b.f else (.015, -.015)
    beside = Arm("chest", (.292 + x, -.055 + y, .050), (.45, -1, -.15), (-.06, 1, .16), (-.90, .05, .40), LOOSE, 2); off = beside.but(at=(.335 + x, -.070 + y, .070), fingers=(.22, .95, .18)); down = Arm("chest", (.335 + x, -.285 + y, .060), (.5, -.3, -1), (.35, -.80, .48), (-.93, -.30, .05), LOOSE)
    if b.f: on = s.but(spine=(-1, -6, -5), head=(4, -9, -3), R=Arm("head", (.205, .010, -.060), (1, -.9, -.1), (-.72, .52, -.45), (-.55, .05, .83), Grip(.26, .30, .36, .42, .25, .3), 3))
    else: on = s.but(spine=(4, 2, -1), head=(0, 1, -6), R=Arm("head", (.160, -.040, -.075), (1, -.9, 0), (-.78, .62, -.05), (-.30, -.05, .95), Grip(.24, .28, .34, .40, .25, .3), 3))
    shy = on.add(spine=(2, -2, 0), head=(4, -9, -3))
    def rub(t, T):
        k = math.sin((t - .70) / .21 * 2 * math.pi) * max(0, min(1, (t - .70) / .12, (1.65 - t) / .15)); return dict(R=(.009 * k, .015 * k, 0), gripR=(.16 * k, .16 * k, .14 * k, .12 * k, 0, 0, 0))
    return Keys(K(0, s), K(.34, s.add(head=(4, 3, -2), spine=(1, 0, 0)).but(R=beside), go=True), K(.72, on), K(1.25, shy), K(1.72, shy.add(head=(-1, 2, 0))), K(2.00, shy.but(R=off), go=True), K(2.24, s.add(head=(2, -2, 0)).but(R=down), go=True), K(2.65, s), layers=(rub,))

# 四处张望：眼睛和头先走，胸跟着转过去；左边扫一眼，右边探着身子多看一会儿，再抬头找一下。
@hero("LookAround", act="look_around")
def look_around(b):
    s = home(b); fore = tuple(p + q for p, q in zip(s.hips, (.020, -.010, .030)))
    if b.f:
        left = s.but(spine=(0, -24, -4.6), head=(-3, -38, 5), L=SLEEVE.move(-.005, 0, -.026).but(elbow=(.12, -.08, -1)), R=HEM.move(-.010, 0, .010).but(elbow=(.54, .12, -.83)))
        right = s.but(spine=(1, 17, -5), head=(-3, 28, -4), L=SLEEVE.move(-.005, .003, .035).but(elbow=(.64, -.11, -.76)), R=HEM.move(.006, 0, -.016).but(elbow=(0, .07, -1)))
        lean = right.but(hips=fore, spine=(13, 19, 6), head=(-5, 26, -10), L=SLEEVE.move(.004, .014, .034).but(elbow=(.66, .08, -.74)), R=HEM.move(.002, -.012, -.020).but(elbow=(0, .21, -.98))); up = s.but(spine=(-9, -5, -5), head=(-21, 2, 6))
    else:
        left = s.but(spine=(4, -14, .6), head=(-8, -38, 5), L=s.L.but(elbow=(.55, .09, -.83))); right = s.but(spine=(6, 24, 1), head=(-8, 28, -4), L=s.L.but(elbow=(.89, .11, -.43)))
        lean = right.but(hips=fore, spine=(14, 25, 7), head=(-10, 26, -7), L=s.L.move(0, .004, -.010).but(elbow=(.88, .24, -.40))); up = s.but(spine=(-2, 3, .6), head=(-22, 6, -5))
    return Keys(K(0, s), K(.15, s.add(head=(4, 5, 0))), K(.58, left, "out"), K(1.05, left.add(head=(2, 6, 0), spine=(.5, 1, 0))), K(1.5, right, "out"), K(2.1, lean), K(2.6, up, "out"), K(2.85, up.add(head=(1, -3, 0))), K(3.4, s), lag=dict(spine=.09, head=0, arms=.12))

# 吓得往后退半步：一缩，右脚往后跳开，愣一下，拍拍胸口松口气，再走回来。
# 女生整个人往后仰，右手揪住领口，左手甩出去找平衡；男生右手挡在前面，左手从兜里甩出来，胯往后坐、上身只仰一点（仰深了领带会陷进衬衫）。
@hero("StartleBack", act="startle_back", upper=False, face="scared", in_=.08)
def startle(b):
    s = home(b); w = 0 if b.f else .020
    fling = Arm("chest", (.330 + w, -.240 - w, -.020), (.3, -.5, -1), (.85, -.35, .35), (-.25, -.75, -.55), Grip(.04, .09, .15, .22, .10, .05, .35), 8)
    pat = Arm("chest", (.050, -.105, .165) if b.f else (.050, -.110, .170), (.8, -1, .1), (-.92, .35, .10), (-.05, .1, -1), Grip(.14, .18, .24, .32, .20, .2, .15), 3 if b.f else 5)
    if b.f:
        R = Arm("chest", (.060, -.070, .165), (.8, -1, .1), (-.80, .58, .08), (-.10, .1, -1), Grip(.38, .46, .54, .62, .35, .5), 8)
        land = s.but(hips=(.000, -.085, -.200), pelvis=(6, 14, 0), spine=(-22, 16, 3), head=(-9, -4, -8), L=fling, R=R, l=s.l.but(heel=-18, knee=-.05), r=Leg(.074, -.320, 24, 10, .06))
    else:
        R = Arm("chest", (.100, -.120, .275), (.9, -1, .1), (-.42, .82, .38), (-.12, -.40, .91), Grip(.06, .11, .17, .25, .26, .5, .20), 8)
        land = s.but(hips=(.004, -.105, -.220), pelvis=(6, 8, 0), spine=(-6, 12, 2), head=(-13, -4, 9), L=fling, R=R, l=s.l.but(heel=-18), r=Leg(.114, -.350, 30, 12, .10))
    duck = s.but(hips=(s.hips[0] * .5, -.050, .0), pelvis=(8, 6, 0), spine=(10, 0, 0), head=(-4 if b.f else -8, -2, 0), R=Arm("chest", (.235, -.230, .160), (.7, -.3, -1), (0, .05, 1), (-.75, -.65, 0), OPEN, 12), r=s.r.but(heel=24, y=.012))
    hop = land.but(hips=(land.hips[0], -.034, -.13), spine=(-10 if b.f else -4, 10, 1), head=(-6, -4, -3), l=s.l, r=land.r.but(z=-.23, y=.055, heel=14))
    hold = land.but(hips=(land.hips[0], -.048 if b.f else -.054, -.158 if b.f else -.176), spine=(-15 if b.f else -3, land.spine[1], 2), head=(-6, -3, -6 if b.f else 7), l=s.l.but(heel=-6))
    calm = land.but(hips=(land.hips[0], -.034, -.130), pelvis=(4, 8, 0), spine=(3, 6, 0), head=(3 if b.f else 0, -4, 4), l=s.l, L=s.L if b.f else s.L.move(x=.008, y=.006, z=-.016), R=pat)
    step = s.but(hips=(-.010, -.014, -.04), spine=(3, 2, -2), head=(4 if b.f else 0, -2, 2), r=s.r.but(z=s.r.z - .10, y=.055, heel=16), R=s.R.move(x=.02, y=.03, z=.03))
    return Keys(K(0, s), K(.13, duck), K(.31, hop, go=True), K(.50, land), K(.70, hold), K(1.05, hold.add(head=(1, -2, 0), shrug=-2)), K(1.42, calm), K(1.76, step, go=True), K(2.2, s), lag=dict(spine=.0, head=.03, arms=.02, grips=.03), layers=(shake(.54, 1.08, 8, spine=(.4, 0, .3), R=(.002, .003, 0)),))

# 「我？」：往后一愣，食指点着自己的脸，点两下，歪过头等人确认，手一放。
@hero("PointSelf", act="me", face="surprised")
def me(b):
    s = home(b); at = Arm("head", (.148, -.085, .158) if b.f else (.126, -.067, .141), (.6, -1.2, 0), (-.80, .58, -.14), (-.22, -.25, -1), Grip(.05, .86, .92, .95, .62, .8))
    pass_ = Arm("chest", (.232, -.165, .175), (.6, -1, -.2), (-.12, .90, .40), (-.90, .05, -.10), Grip(.22, .46, .54, .62, .35, .4), 4)
    if b.f: back = s.but(spine=(-5, -8, -5), head=(-6, -8, 1), R=pass_); on = s.but(spine=(-5, -6, -5), head=(-1, -4, 6), R=at); ask = on.but(spine=(9, -5, -5), head=(-5, -1, 12))
    else: back = s.but(spine=(-1, 4, .6), head=(-9, 0, -2), R=pass_); on = s.but(spine=(-1, 4, 1), head=(-6, 2, 5), R=at); ask = on.but(spine=(12, 4, 1), head=(-9, 3, 11))
    return Keys(K(0, s), K(.24, back, go=True), K(.54, on), K(1.12, ask), K(1.50, ask.add(head=(1, 0, -1))), K(1.76, s.add(spine=(2, 0, 0), head=(-2, 2, 2)).but(R=pass_.move(.040, -.085, -.010).but(fingers=(.10, .30, .95), grip=LOOSE)), go=True), K(2.1, s), layers=(pulse((.74, .98), .13, R=(-.016, .010, -.004), head=(1.5, 0, 0)),))

# 扶额，没救了：先仰头翻个白眼，手指搭上额头，头沉进手里，慢慢摇两下，手从脸上抹下来。
@hero("Facepalm", act="facepalm", face=((0, "distant"), (.48, "sigh"), (2.10, "distant")))
def facepalm(b):
    s = home(b); air = Arm("chest", (.215, -.090, .230), (.8, -1, -.3), (-.20, .85, .45), (-.55, -.10, -.80), Grip(.12, .18, .25, .33, .18, .3))
    if b.f: at = Arm("head", (.124, .010, .140), (.3, -1, .25), (-.72, .68, -.06), (-.30, -.22, -1), Grip(.14, .18, .24, .32, .20, .3, .15)); look = s.but(spine=(-4, -6, -5), head=(-9, -6, 1), R=air); hit = s.but(spine=(4, -5, -5), head=(8, -4, 9), R=at)
    else: at = Arm("head", (.112, .025, .140), (.6, -1, .1), (-.70, .70, -.08), (-.25, -.20, -1), Grip(.22, .30, .38, .46, .22, .3, .1)); look = s.but(spine=(1, 4, .6), head=(-9, 3, -4), R=air); hit = s.but(spine=(9, 4, 1), head=(11, 3, 8), R=at)
    sink = hit.add(spine=(8, 0, 0), head=(9, 1, 3), shrugR=-5); wipe = s.add(spine=(5, 0, 0), head=(8, 3, 2)).but(R=Arm("head", (.075, -.075, .150), (.7, -1, .1), (-.74, .66, .10), (-.28, -.15, -.95), Grip(.26, .34, .42, .50, .28, .4)))
    sway = lambda t, T: dict(head=(0, 5 * math.sin((t - 1.05) / .85 * 2 * math.pi) * max(0, min(1, (t - 1.05) / .12, (1.92 - t) / .12)), 0))
    return Keys(K(0, s), K(.30, look, go=True), K(.62, hit), K(1.10, sink), K(1.95, sink.add(head=(1, 0, 0))), K(2.28, wipe, go=True), K(2.75, s), layers=(sway,), lag=dict(arms=.0, head=.02))
