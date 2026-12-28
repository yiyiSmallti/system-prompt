"""大人和老人说话：各从自己那副站姿（moves/gait.py）起，手势小、停得住。每段是三句话，开口的三个时刻（全长的 0、.27、.64）两只手都收着，一句一个手势，不重样。"""
from k import *
from .gait import _office, _staff, _formal, _gentle, _big, _elder, _shift, WHO, EASY, LIGHT, FLATLY

GIVE = Grip(.07, .11, .16, .22, .24, .30, -.65)       # 摊开的手，指头并着
FLUSH = Grip(.10, .13, .17, .22, .22, .48, -.70)      # 平贴在胸口上
PASS = Grip(.24, .30, .37, .45, .30, .45, -.5)        # 路上松着的手
BLADE = Grip(.03, .04, .06, .09, .20, .55, -1.0)      # 绷直的手掌，四指并紧
ONE = Grip(.05, 1.22, 1.24, 1.26, 1.25, .9, .65)      # 竖着的食指，另外三根攥紧，拇指压在上面
SEAM = Arm("shoulder", (.080, -.396, .030), (.3, 0, -1), (-.05, -1, .12), (-1, 0, -.30), LIGHT)      # 垂在裤缝上
RAISE = Arm("chest", (.120, -.170, .200), (.6, -1, -.45), (-.42, -.05, .90), (-.90, .12, -.35), PASS)      # 手从肚子前面抬起来的半路，肘先走，手拖在后面


def _round(s, t, back=False, gap=.15):
    """右手从背后绕出来的两格：先离开后腰，再从胯外面过来。back 是照原路收回去。"""
    away, side = Arm("hips", (.150, .050, -.150), (.8, 0, -1), (-.55, -.80, -.25), (-.45, .10, -.90), PASS, 1), Arm("hips", (.215, .060, .000), (.6, 0, -1), (-.06, -1, .12), (-1, 0, 0), PASS, 1)
    return [K(t + i * gap, s.but(R=a), go=True) for i, a in enumerate((side, away) if back else (away, side))]


# ---------------------------------------------------------------- 上班的
# 女的包一直提着：左手摊开一点讲事情，点个头；把包带到身前，左手搭上那只手腕，欠一欠身；再按一下胸口，说「我这边」。左脚跟着收半步，又迈回去。
@move("Talk_office", held=(Take("briefcase"),), who=WHO[0])
def office_talk(b):
    s = _office(b)
    one = _shift(s.but(head=(1, 5, 3), spine=(1, 0, .2), L=Arm("chest", (.300, -.160, .110), (0, -1, -.6), (.86, .32, .40), (-.24, .90, .36), GIVE)), 1, .6)
    bag = s.but(hips=(.002, -.007, .004), pelvis=(3, -2, 0), spine=(1, 0, 0), head=(2, -3, 3), l=Leg(.040, -.004, 6, 0, -.04), L=Arm("hips", (.012, .114, .209), (1, -.1, -.6), (-1, -.55, .05), (-.10, -.30, -1), Grip(.24, .28, .32, .36, .4, .4, -.9)), R=Arm("hips", (.040, .052, .175), (.6, 0, -1), (-.06, -1, .16), (-.10, .12, -1), LIGHT))
    swing = dict(L=Arm("chest", (.030, -.170, .215), (1, -.8, -.4), (-.85, -.20, .45), (-.30, -.30, -.90), PASS), R=Arm("hips", (.180, .055, .150), (.6, 0, -.9), (0, -1, .10), (-.78, .05, -.62), LIGHT, -3))
    me = _shift(s.but(head=(3, -3, -4), spine=(1, 1, .4), L=Arm("chest", (.040, -.078, .140), (.9, -1, -.15), (-.86, .50, .02), (-.05, -.08, -1), FLUSH)), -1, .5)
    return Loop(9, [K(0, s), K(.28, s.but(L=RAISE, head=(0, 4, 0)), go=True), K(.76, one), K(1.04, one.add(head=(3, 0, .4), spine=(.6, 0, 0), L=(.004, -.014, .010)), "out"), K(1.36, one), K(1.74, one.add(head=(-.5, -4, -1.5))), K(2.06, s.but(L=RAISE, head=(1, 0, -1)), go=True), K(2.43, s),
                    K(2.62, s), K(2.98, step(s, bag, "l", **swing), go=True), K(3.42, bag), K(3.80, bag.add(head=(7, 0, 0), spine=(9, 0, 0), pelvis=(5, 0, 0), hips=(0, 0, -.014))), K(4.14, bag.but(head=(0, 4, -3))), K(4.74, bag.but(head=(1, 3, -3))), K(5.08, step(bag, s, "l", **swing), go=True), K(5.52, s),
                    K(5.92, s), K(6.20, s.but(L=RAISE, head=(2, 0, -3)), go=True), K(6.62, me), K(6.90, me.add(head=(4, 0, -.4), spine=(.8, 0, 0)), "out"), K(7.24, me), K(7.74, me.add(head=(-1, 2, 1))), K(8.06, s.but(L=RAISE, head=(1, 1, -2)), go=True), K(8.46, s)], alive(.5, 3))


# 男的包也一直提着：左手本来按着领带下摆，摊开一下又放回去；说到为难处扯两下领带结，吸一口气，肩膀跟着落下来；最后左手竖起手掌，低一低头，小声赔个不是。
@move("Talk_office", sex="m", held=(Take("briefcase"),), who=WHO[1], face=((0, "neutral"), (3.1, "concerned"), (4.5, "sigh"), (5.6, "neutral"), (6.7, "concerned"), (8.4, "neutral")))
def office_talk_m(b):
    s = _office(b)
    one = _shift(s.but(head=(1, 4, 3), spine=(1, 0, .2), L=Arm("chest", (.318, -.172, .110), (0, -1, -.6), (.86, .30, .41), (-.24, .88, .40), Grip(.10, .12, .15, .19, .20, .30, -.8))), 1, .6)
    tie = _shift(s.but(head=(-2, 4, 4), spine=(1, 2, .3), r=Leg(.088, .058, 22, 0, .10), L=Arm("chest", (.075, -.040, .128), (.7, -1, .1), (-.92, .38, -.05), (-.10, -.25, -1), Grip(.52, .66, .78, .86, .42, .85, -.4), 2)), -1, .7)
    tug = tie.add(L=(-.004, -.022, .006), head=(-2, 2, 1)); down = tie.but(hips=(tie.hips[0], -.010, -.004), spine=(11, 1, .4), head=(12, 2, 4)).add(L=(.005, -.035, .012), shrug=-12)
    to = Arm("chest", (.105, -.180, .190), (.8, -1, -.2), (-.80, .30, .50), (-.35, -.30, -.90), PASS)
    sorry = _shift(s.but(head=(3, -1, 3), spine=(3, 0, .2), L=Arm("chest", (.040, -.120, .215), (.15, -1, -.1), (-.10, .99, .08), (-1, -.10, -.10), BLADE)), -1, .5); lift = RAISE.but(at=(.130, -.180, .215), fingers=(-.60, .25, .76), palm=(-.80, -.25, -.50))
    return Loop(9.6, [K(0, s), K(.28, s.but(L=RAISE, head=(0, 3, 1)), go=True), K(.76, one), K(1.04, one.add(head=(3, 0, .4), spine=(.6, 0, 0), L=(.004, -.014, .010)), "out"), K(1.36, one), K(1.80, one.add(head=(-.5, -4, -2))), K(2.14, s.but(L=RAISE, head=(1, -1, 1)), go=True), K(2.52, s),
                      K(2.66, s), K(2.98, step(s, tie, "r", L=to), go=True), K(3.32, tie), K(3.50, tug, "out"), K(3.68, tie), K(3.88, tug, "out"), K(4.12, tie.add(spine=(-1.5, 0, 0), head=(-2, 0, 0), shrug=9)), K(4.66, down), K(5.20, down.add(head=(1, 0, 0), spine=(.6, 0, 0))), K(5.56, step(down, s, "r", L=to), go=True), K(5.98, s),
                      K(6.20, s), K(6.48, s.but(L=lift, head=(1, 0, 0)), go=True), K(6.88, sorry), K(7.14, sorry.add(head=(9, 0, 0), spine=(6, 0, 0), L=(0, .006, .004)), "out"), K(7.50, sorry), K(7.80, sorry.add(head=(3, 0, 0), spine=(2, 0, 0))), K(8.20, sorry.add(head=(-1, 2, -1))), K(8.52, s.but(L=lift, head=(1, 1, 1)), go=True), K(8.92, s)], alive(.5, 3.2))


# ---------------------------------------------------------------- 店员
# 女的两手叠在肚子前面：先看过去，右手往架子那边一引，再转回来看客人；叠好手微微欠身，抬起头来再点一下头；左手托平，右手食指在手心里点两下算给人听。
# 男的换左手，低低往远处一引，迈出半步、转过半个身子；欠身，起来时右手垂到裤缝，左手留在肚子前；右手往胸口一按，「交给我」。
@move("Talk_staff", sex="fm", who=WHO, face="smile")
def staff_talk(b):
    s = _staff(b); k, foot = (1, "r") if b.f else (-1, "l")
    if b.f: show = _shift(s.but(head=(0, 17, 4), spine=(5, 11, .4), r=Leg(.056, .020, 24), R=Arm("chest", (.295, -.072, .125), (.3, -1, -.55), (.92, .19, .33), (-.08, .72, .68), GIVE)), 1, .5)
    else: show = _shift(s.but(head=(0, -19, -4), spine=(0, -15, -.4), l=Leg(.098, .090, 26), L=Arm("chest", (.370, -.150, .150), (.3, -1, -.5), (.90, -.10, .42), (.05, .80, .60), GIVE)), -1, .7)
    n = "R" if b.f else "L"; lift = {n: RAISE.but(at=(.155, -.170, .210), fingers=(-.30, -.10, .95), palm=(-.85, .30, -.42))}; here = show.but(head=(1, -1 * k, -3 * k), spine=(show.spine[0], show.spine[1] * .7, 0)).add(**{n: (.012, .006, .004)})
    bow = s.but(pelvis=(12, -2 * k, 0), hips=(s.hips[0], -.012, -.042), spine=(20, 2 * k, 0), head=(14, 0, 2 * k)).add(L=(0, 0 if b.f else .004, 0 if b.f else .049), R=(0, 0 if b.f else .004, 0 if b.f else .049)); up = s.but(head=(-2, -5, 9), L=Arm("hips", (.085, .122, .146), (.6, -.6, -.9), (-1, -.32, .05), (-.10, .10, -1), FLATLY, 0), R=Arm("hips", (.042, .150, .190), (.8, -.5, -.6), (-1, -.52, .10), (-.08, .05, -1), FLATLY, 2)) if b.f else s.but(head=(-3, 2, 4), R=SEAM).add(L=(0, .002, .020))
    if b.f:
        last = s.but(head=(6, -4, -3), spine=(5, 0, .4), L=Arm("chest", (.100, -.200, .195), (.4, -1, -.6), (-.88, .05, .47), (0, .97, -.24), Grip(.06, .08, .11, .15, .12, .2, -.55)), R=Arm("chest", (.122, -.121, .180), (.6, -1, -.5), (-.78, -.38, .48), (-.26, -.46, -.85), Grip(.05, 1.10, 1.15, 1.18, .95, .9, -.3)))
        hit = last.add(R=(.002, -.016, .002), head=(2, 0, 0)); last = last.add(R=(-.002, .012, 0)); to = dict(L=RAISE.but(at=(.110, -.200, .195), fingers=(-.85, 0, .50), palm=(-.30, .40, -.85)), R=RAISE.but(at=(.165, -.130, .235), fingers=(-.70, .05, .70), palm=(-.45, -.55, -.70)))
    else:
        last = _shift(s.but(head=(3, 2, 4), spine=(1, -4, .2), R=Arm("chest", (.076, -.076, .138), (.8, -1, -.1), (-.84, .54, .02), (-.05, -.12, -1), Grip(.10, .13, .17, .22, .22, .48, -.95), 1)), 1, .6).add(L=(0, .002, .020)); hit = last.add(head=(4, 0, 0), spine=(1, 0, 0), R=(0, -.003, 0)); to = dict(R=RAISE.but(fingers=(-.80, .20, .55), palm=(-.35, -.20, -.90)))
    return Loop(9.4, [K(0, s), K(.30, step(s, show, foot, .5, head=(0, 12 * k, 2 * k), **lift), go=True), K(.80, show), K(1.06, show.add(**{n: (-.006, -.008, 0)}), "out"), K(1.46, here), K(1.84, here.add(head=(2, 0, 0))), K(2.14, step(here, s, foot, .5, **lift), go=True), K(2.52, s),
                      K(2.68, s), K(3.26, bow), K(3.74, bow.add(head=(1, 0, 0), spine=(1, 0, 0))), K(4.36, up), K(4.76, up.add(head=(7, k, k), spine=(2, 0, 0)), "out"), K(5.12, up), K(5.70, s),
                      K(6.12, s), K(6.42, s.but(head=(2, -1, -1), **to), go=True), K(6.84, last), K(7.00, hit, "out"), K(7.18, last), K(7.36, hit, "out"), K(7.56, last), K(7.96, last.add(head=(-5, 5, 5))), K(8.32, s.but(head=(-1, 1, 1), **to), go=True), K(8.76, s)], alive(.5, 3.1))


# ---------------------------------------------------------------- 当班的
# 女的站得端正：左手托着右肘，右手食指和拇指捏着，说一条点一下；两只胳膊轻轻抱回去，右手再往旁边一翻，「比如说」；手叠回裙子前面，右手按着不动，左手低低地一让。
@move("Talk_formal", who=WHO[0])
def formal_talk(b):
    s = _formal(b); cup = Arm("chest", (-.040, -.212, .118), (1, -.9, -.2), (-1, .06, -.12), (0, 1, -.35), Grip(.14, .18, .22, .27, .3, .3, -1.0))
    pinch = _shift(s.but(head=(1, -3, 3), spine=(0, -1, .2), L=cup, R=Arm("chest", (.160, -.032, .176), (.25, -1, -.40), (-.16, .93, .32), (-.85, -.08, .50), Grip(.46, .24, .16, .10, .37, 1.0, -.20), 1)), 1, .5); tick = pinch.add(R=(-.004, -.018, .014), head=(2.6, 0, 0), spine=(.6, 0, 0))
    fold = s.but(head=(1, 4, -3), spine=(0, 2, .2), L=cup, R=Arm("chest", (-.002, -.176, .184), (1, -.8, -.2), (-1, -.08, -.10), (-.05, -.55, -.8), FLATLY))
    turn_ = _shift(s.but(head=(0, 7, -3), spine=(0, 2, .2), l=Leg(.050, .036, 14), L=cup, R=Arm("chest", (.215, -.055, .165), (.2, -1, -.4), (.62, .66, .42), (-.35, .30, .89), GIVE, 1)), 1, .5)
    wide = dict(L=Arm("chest", (.030, -.250, .180), (1, -.8, -.4), (-.95, 0, .30), (-.10, .60, -.80), PASS), R=RAISE.but(at=(.150, -.150, .220), fingers=(-.55, .30, .78), palm=(-.80, -.10, -.50))); near = RAISE.but(at=(.110, -.120, .220), fingers=(-.60, .40, .70), palm=(-.70, -.20, -.60))
    please = _shift(s.but(head=(3, -8, 2), spine=(-1, -4, -.2), L=Arm("chest", (.305, -.188, .112), (.05, -1, -.6), (.92, -.10, .38), (.08, .82, .56), GIVE), R=Arm("hips", (.062, .086, .124), (.7, -.2, -.9), (-1, -.22, .03), (-.05, -.18, -1), FLATLY)), -1, .5)
    return Loop(9.6, [K(0, s), K(.32, s.but(head=(1, -2, 2), **wide), go=True), K(.80, pinch), K(1.00, tick, "out"), K(1.20, pinch), K(1.40, tick, "out"), K(1.62, pinch), K(1.92, pinch.add(head=(-1, 3, -2))), K(2.22, fold.but(R=near), go=True), K(2.56, fold),
                      K(2.76, fold), K(3.04, step(fold, turn_, "l", .5, R=near), go=True), K(3.44, turn_), K(3.70, turn_.add(head=(3, 0, 0), R=(.006, -.010, .004)), "out"), K(4.02, turn_), K(4.44, turn_.add(head=(1, -8, 4))), K(4.76, step(turn_, fold, "l", .5, R=near), go=True), K(5.14, fold.but(head=(2, -2, 2))), K(5.50, s.but(head=(1, 0, 1), **wide), go=True), K(5.92, s),
                      K(6.20, s), K(6.50, s.but(L=RAISE, head=(2, -5, 1)), go=True), K(6.94, please), K(7.22, please.add(head=(4, 3, 0), spine=(2, 0, 0)), "out"), K(7.60, please.add(head=(0, 6, 0))), K(8.04, please.add(head=(-1, 7, 0))), K(8.36, s.but(L=RAISE, head=(1, -1, 1)), go=True), K(8.80, s)], alive(.4, 3.2))


# 男的一只手背在身后：右手绕出来，手掌竖着切两下，点一点头，垂回裤缝；手心朝外平平往旁边一指，看过去再看回来，背回身后；最后竖起食指叮嘱一句。
@move("Talk_formal", sex="m", who=WHO[1])
def formal_talk_m(b):
    s = _formal(b); arm = lambda *a: Arm("chest", *a)
    seam = s.but(R=SEAM); front = RAISE.but(at=(.215, -.200, .170), fingers=(0, -.10, 1), palm=(-1, 0, -.15))
    chop = _shift(s.but(head=(2, 2, 3), spine=(2, 2, .2), R=arm((.130, -.182, .208), (.5, -1, -.5), (-.75, .20, .62), (-.65, 0, -.76), BLADE)), 1, .5); high = chop.but(head=(-1, 2, 3), spine=(1, 2, .2), R=arm((.170, -.065, .210), (.5, -1, -.5), (-.42, .62, .66), (-.86, 0, -.51), BLADE))
    there = _shift(s.but(head=(0, 15, 3), spine=(1, 8, .2), r=Leg(.170, .034, 26, 0, .14), R=arm((.330, -.060, .130), (.3, -1, -.5), (.95, .06, .30), (-.28, .10, .95), BLADE)), 1, .6)
    mind = _shift(s.but(head=(1, -4, -3), spine=(1, -2, -.2), R=arm((.235, -.040, .180), (.35, -1, -.4), (-.06, 1, .10), (-.60, -.08, .80), ONE, 1)), -1, .5)
    return Loop(9.6, [K(0, s), *_round(s, .20), K(.54, s.but(R=front, head=(0, 1, 2)), go=True), K(.86, high), K(1.10, chop), K(1.38, high), K(1.62, chop.add(head=(3, 0, 0))), K(1.94, chop), K(2.18, s.but(R=front), go=True), K(2.54, seam),
                      K(2.72, seam), K(3.02, step(seam, there, "r", .5, R=front, head=(0, 10, 1)), go=True), K(3.48, there), K(3.86, there.but(head=(1, -1, -2)).add(R=(.010, .004, .004))), K(4.42, there.but(head=(3, -1, -2))), K(4.74, step(there, s, "r", .5, R=front), go=True), *_round(s, 5.02, True, .20), K(5.62, s),
                      K(6.16, s), *_round(s, 6.34), K(6.69, s.but(R=front, head=(1, -2, -1)), go=True), K(7.02, mind), K(7.22, mind.add(R=(0, -.016, .012), head=(3, 0, 0)), "out"), K(7.46, mind), K(7.96, mind.add(head=(1, 4, 3))), K(8.28, s.but(R=front), go=True), *_round(s, 8.54, True, .20), K(9.12, s)], alive(.4, 3.2))


# ---------------------------------------------------------------- 温柔的
# 歪着头听人说完，左手贴一下胸口；手腕先走，左手掌心朝上慢慢往前递，右手在底下托着袖口；两手收回来轻轻扣上，抬到胸前，换到另一边歪头，点一点。
@move("Talk_gentle", who=WHO[0], face="gentle")
def gentle_talk(b):
    s = _gentle(b)
    heart = _shift(s.but(head=(3, -2, -6), spine=(1, 4, .6), L=Arm("chest", (.040, -.085, .144), (.8, -1, -.15), (-.92, .60, .02), (-.05, -.10, -1), FLUSH, 1)), -1, .5)
    give = _shift(s.but(head=(2, 2, 4), spine=(2, 2, -.2), l=Leg(.044, .060, 10, 0, -.08), L=Arm("chest", (.225, -.115, .185), (.15, -1, -.6), (.66, .50, .56), (-.36, .74, .56), Grip(.10, .13, .17, .22, .22, .28, -.8), 1), R=Arm("chest", (-.058, -.200, .180), (1, -.7, -.4), (-1, .08, .02), (-.05, .95, -.30), Grip(.14, .18, .22, .27, .3, .3, -1.0))), 1, .6)
    GL, GR = Grip(.70, .74, .78, .82, .45, .55, -.5), Grip(.36, .40, .44, .48, .30, .30, -.6)
    clasp = give.but(head=(2, 0, 5), spine=(1, 5, -.3), L=Arm("chest", (.110, -.228, .122), (.55, -1, -.60), (-.86, .02, .50), (-.30, .20, -.93), GL), R=Arm("chest", (.030, -.200, .172), (1, -.35, -.50), (-1, -.30, .02), (-.05, -.15, -1), GR))
    glad = _shift(clasp.but(head=(2, -1, -6), spine=(-1, -5, .6), L=Arm("chest", (.092, -.112, .146), (.35, -1, -.55), (-.74, .46, .48), (-.36, .14, -.92), GL), R=Arm("chest", (.040, -.092, .188), (.45, -1, -.55), (-.88, .42, .10), (-.05, -.08, -1), GR)), -1, .6).add(shrug=2)
    lead = RAISE.but(at=(.130, -.130, .195), fingers=(-.50, -.35, .80), palm=(-.60, -.10, -.80)); under = Arm("hips", (.075, .120, .200), (.9, -.3, -.8), (-.80, -.35, .40), (-.30, .40, -.85), PASS)
    near = dict(L=Arm("chest", (.165, -.185, .150), (.5, -1, -.5), (-.66, .05, .75), (-.55, .45, -.70), Grip(.45, .50, .55, .60, .40, .50, -.6)), R=Arm("chest", (.030, -.195, .238), (1, -.6, -.4), (-.95, -.05, .22), (-.15, .25, -.95), PASS))
    low = dict(L=Arm("chest", (.120, -.250, .190), (.6, -1, -.45), (-.60, -.40, .70), (-.70, .60, -.30), PASS), R=RAISE.but(at=(.110, -.290, .190), fingers=(-.30, -.80, .50), palm=(-.70, 0, -.70)))
    return Loop(10.6, [K(0, s), K(.42, s.but(L=lead, head=(3, -4, -7)), go=True), K(.98, heart), K(1.40, heart.add(head=(4, 0, 0), spine=(1, 0, 0))), K(1.90, heart.add(head=(0, 1, 1))), K(2.34, s.but(L=lead), go=True), K(2.80, s),
                       K(2.96, s), K(3.40, step(s, give, "l", .5, L=lead, R=under, head=(2, -2, -2)), go=True), K(4.04, give), K(4.50, give.add(L=(.008, .004, .008), R=(-.008, .004, .008), head=(2, 0, 0))), K(4.95, give), K(5.40, clasp.but(**near), go=True), K(5.95, clasp),
                       K(6.90, clasp), K(7.60, glad), K(7.95, glad.add(head=(3, 0, 0), spine=(1, 0, 0))), K(8.35, glad), K(8.85, clasp.but(head=(2, -1, -2))), K(9.35, step(clasp, s, "l", .5, **low), go=True), K(9.95, s)], alive(.6, 3.5))


# ---------------------------------------------------------------- 大块头
# 左手一直叉着腰：右手大大方方往外一摊；仰起脸笑，拍两下自己的肚子；大拇指往身后戳两下，跟着扭头看一眼，再看回来。
@move("Talk_big", sex="m", who=WHO[1], face=((0, "grin"), (3.1, "laugh"), (5.0, "smile"), (6.8, "grin"), (8.5, "smile")))
def big_talk(b):
    s = _big(b); arm = lambda *a: Arm("chest", *a); by = lambda at, f, p=(-.95, 0, -.15), g=PASS: RAISE.but(at=at, fingers=f, palm=p, grip=g)
    wide = _shift(s.but(head=(-2, 6, 4), spine=(1, 5, .2), r=Leg(.166, .030, 28, 0, .26), R=arm((.355, -.058, .130), (.35, -1, -.45), (.84, .42, .34), (-.30, .74, .60), Grip(.04, .08, .12, .18, .02, .10, -.10), 2)), -1, .6)
    belly = _shift(s.but(head=(-7, -2, -4), spine=(2, -3, -.4), R=Arm("hips", (.055, .168, .139), (1, -.3, -.5), (-1, -.12, .08), (-.09, .04, -1), Grip(.10, .13, .17, .22, .22, .48, -1.0))), 1, .6); off = belly.but(R=belly.R.but(at=(.125, .205, .225), fingers=(-.86, .20, .46), palm=(-.35, -.10, -.93))).add(head=(2, 0, 0))
    back = _shift(s.but(head=(0, 15, 5), spine=(1, 8, .4), R=arm((.262, -.010, .160), (.6, -1, .4), (.23, .90, .36), (-.62, .42, -.66), Grip(1.10, 1.13, 1.16, 1.20, -.25, -.6, 1.4), 3)), -1, .6); jab = back.but(R=back.R.but(fingers=(.36, .92, .14), palm=(-.72, .36, -.60))).add(R=(.020, .018, -.034), head=(-1, 6, 1), spine=(0, 2, 0))
    return Loop(9.4, [K(0, s), K(.28, s.but(R=by((.110, -.170, .215), (-.70, -.10, .70), (-.50, .10, -.85)), head=(1, -3, 1), spine=(1, -4, 0)), go=True), K(.52, step(s, wide, "r", .6, R=by((.225, -.120, .200), (.05, .25, .97), (-.80, .50, .10))), go=True), K(.82, wide), K(1.04, wide.add(R=(-.006, -.012, .004), head=(2, 0, 0)), "out"), K(1.42, wide), K(1.76, wide.add(head=(2, -5, -2), R=(0, -.006, 0))), K(2.10, step(wide, s, "r", .5, R=by((.250, -.230, .150), (.20, -.60, .76), (-.80, .10, .10))), go=True), K(2.50, s),
                      K(2.70, s), K(2.98, s.but(R=by((.170, -.150, .230), (-.50, 0, .87)), head=(-2, 0, -1)), go=True), K(3.26, off), K(3.42, belly, "out"), K(3.64, off), K(3.80, belly, "out"), K(4.24, belly.add(head=(-1, 1, 1))), K(4.76, belly.but(head=(-1, 2, -2))), K(5.10, s.but(R=by((.190, -.260, .190), (-.30, -.60, .74), (-.90, 0, -.35))), go=True), K(5.54, s),
                      K(6.12, s), K(6.42, s.but(R=by((.190, -.150, .200), (-.10, .40, .90), g=LIGHT), head=(0, 6, 2)), go=True), K(6.84, back), K(7.04, jab, "out"), K(7.24, back), K(7.42, jab, "out"), K(7.80, back.but(head=(2, 0, -2))), K(8.16, back.but(head=(1, -1, -3))), K(8.48, s.but(R=by((.230, -.220, .150), (0, -.40, .90), g=LIGHT)), go=True), K(8.90, s)], alive(.9, 3.2), pulse((3.50, 3.78, 4.06, 4.34), .20, shrug=4, spine=(-2, 0, 0), head=(-1.5, 0, 0)))


# ---------------------------------------------------------------- 老人
# 奶奶左手扶着大腿：右手食指一下一下轻轻点着说；说完左脚挪半步，两只手收到身前，拍两下自己左手背；再把手一摆，「哪儿的话」。
@move("Talk_elder", who=WHO[0], face=((0, "gentle"), (7.0, "smile"), (9.2, "gentle")))
def elder_talk(b):
    s = _elder(b); arm = lambda *a: Arm("chest", *a); front = RAISE.but(at=(.190, -.150, .180), fingers=(-.20, .35, .90), palm=(-.90, -.05, -.20))
    up = _shift(s.but(head=(0, -3, -4), spine=(24, -4, -.2), R=arm((.145, -.030, .180), (.4, -1, -.40), (-.12, .98, -.12), (-.55, .02, .83), ONE, 4)), -1, .5); dn = up.but(head=(4, -3, -4), R=up.R.but(at=(.140, -.075, .205), fingers=(-.02, .92, .40), palm=(-.52, -.32, .78)))
    own = _shift(s.but(head=(6, -8, 5), spine=(26, 5, .2), l=Leg(.066, .080, 18, 0, .09), L=Arm("hips", (.060, .145, .160), (.5, -.8, -1), (-1, -.12, .06), (-.05, -.10, -1), Grip(.48, .52, .56, .60, .45, .55, -.7), 3), R=Arm("hips", (.078, .170, .202), (.8, -.4, -.8), (-1, -.26, 0), (-.02, -.20, -1), Grip(.20, .24, .28, .32, .25, .35, -.8), 4)), 1, .5); pat = own.add(R=(.012, .036, .018), head=(-1, 0, 0))
    no = _shift(s.but(head=(-1, 6, 5), spine=(23, 2, -.2), R=arm((.215, -.030, .165), (.4, -1, -.40), (.02, 1, .06), (-.20, 0, .98), Grip(.06, .09, .13, .18, .22, .3, -.45), 4)), -1, .5); flick = no.but(head=(2, 4, 4), R=no.R.but(at=(.235, -.042, .170), fingers=(.62, .78, .10), palm=(-.15, -.02, .98)))
    slide = Arm("hips", (.095, .072, .195), (.8, -.4, -.8), (-.75, -.60, .40), (-.20, -.35, -1), EASY, 6); over = step(s, own, "l", L=own.L, R=Arm("hips", (.116, .220, .240), (.7, -.5, -.8), (-.80, -.20, .56), (-.30, -.55, -.75), PASS, 5))
    return Loop(10.4, [K(0, s), *_round(s, .22, gap=.24), K(.72, s.but(R=front, head=(0, 0, 0)), go=True), K(1.06, up), K(1.28, dn), K(1.50, up), K(1.74, dn.add(R=(0, .004, -.004))), K(1.98, s.but(R=front, head=(2, 1, -1)), go=True), *_round(s, 2.22, True, .24), K(2.80, s),
                       K(2.94, s), *_round(s.but(L=slide), 3.12, gap=.27), K(3.76, over, go=True), K(4.16, own), K(4.38, pat), K(4.56, own, "out"), K(4.80, pat), K(4.98, own, "out"), K(5.36, own.add(head=(-3, 3, -2))), *_round(step(own, s, "l", L=slide), 5.74, True, .30), K(6.46, s),
                       K(6.72, s), *_round(s, 6.92, gap=.24), K(7.42, s.but(R=front, head=(1, 3, 1)), go=True), K(7.74, no), K(8.00, flick), K(8.26, no), K(8.52, flick), K(8.80, no.but(head=(1, 2, 1))), K(9.12, s.but(R=front), go=True), *_round(s, 9.38, True, .24), K(9.96, s)], alive(.8, 3.5))


# 爷爷左手一直背着：右手慢慢往外一挥，指一指老远的地方；手垂下来，往外一摊，摇摇头，「早没喽」，再背回去；最后手心朝下按两下，「不着急」。
@move("Talk_elder", sex="m", who=WHO[1], face=((0, "neutral"), (1.0, "distant"), (3.0, "concerned"), (5.2, "neutral"), (7.6, "gentle"), (10.0, "neutral")))
def elder_talk_m(b):
    s = _elder(b); arm = lambda *a: Arm("chest", *a); mid = arm((.260, -.150, .190), (.5, -1, -.45), (.10, -.10, 1), (-.80, -.55, .10), PASS, 4); low = mid.but(at=(.240, -.220, .180), fingers=(.05, -.55, .83))
    far = _shift(s.but(head=(-5, 22, 3), spine=(22, 12, .4), r=Leg(.116, .006, 34, 0, .26), R=arm((.325, .055, .165), (.35, -1, -.40), (.85, .43, .22), (-.25, -.50, .80), Grip(.05, .96, 1.02, 1.08, .8, .9, -.25), 4)), 1, .6)
    side = s.but(R=Arm("shoulder", (.082, -.372, .060), (.4, -.1, -1), (-.04, -1, .16), (-1, 0, -.28), LIGHT, 2))
    none = _shift(s.but(R=arm((.316, -.145, .108), (0, -1, -.6), (.86, .14, .46), (-.20, .90, .38), GIVE, 8)), -1, .5); no = lambda a, r=0: none.but(head=(5, a, -3 + r), spine=(24, a * .25, .5))
    calm = _shift(s.but(head=(3, 6, -3), spine=(25, 3, .4), R=arm((.290, -.090, .140), (.5, -1, -.4), (.80, .14, .58), (.10, -.98, .15), Grip(.06, .09, .13, .18, .2, .3, -.6), 3)), -1, .6); press = calm.but(R=calm.R.but(at=(.292, -.158, .146), fingers=(.78, .30, .55), palm=(.16, -.94, .28))).add(head=(1.6, 0, 0))
    return Loop(11, [K(0, s), *_round(s, .22, gap=.17), K(.70, step(s, far, "r", .5, R=mid, head=(-3, 18, 2)), go=True), K(1.30, far), K(1.80, far.add(R=(.010, .008, -.004), head=(-1, 2, 0))), K(2.15, far.but(head=(1, 4, 0))), K(2.50, step(far, side, "r", .5, R=low), go=True), K(2.92, side),
                     K(3.10, side), K(3.54, no(-12)), K(3.92, no(10)), K(4.28, no(-7)), K(4.64, no(2, 1).add(R=(-.004, -.016, 0), shrugR=-7)), *_round(s, 5.05, True, .23), K(5.72, s), K(6.24, s.add(head=(-3, 8, 4))),
                     K(7.08, s), *_round(s, 7.28, gap=.17), K(7.76, s.but(R=mid, head=(2, 2, -3)), go=True), K(8.10, calm), K(8.36, press), K(8.64, calm), K(8.90, press), K(9.24, calm.add(R=(0, -.016, 0))), K(9.58, s.but(R=low), go=True), *_round(s, 9.82, True, .22), K(10.44, s)], alive(.8, 3.7))
