"""序章缓存海：主角在礁石后面、影子跟前、出口的光柱里（男女各一份）；影子 DeepSeek 站着、念报告、走过来。
海底的水只管头发和衣服，人照常站、照常跪。"""
from k import *

WHO = ("player_female", "player_male")
REST = Grip(.16, .22, .28, .35, .22, .40, -.45)      # 搭在膝盖上、按在胸口
WARD = Grip(.05, .09, .15, .24, .12, .15, -.15)     # 张开手拦着


# ---------------------------------------------------------------- 主角
# 礁石后面，蹲跪下来跟缩成一团的她小声说话（她在左前方）：左手搭在竖着的膝盖上，手机搁在右腿边。点点头听着；膝盖上那只手翻开掌心问一句；回头往右肩后面、礁石外面瞥一眼，听一听，转回来。
@move("KneelBy", sex="fm", who=WHO, pose="kneel_by", say="KneelBy", free=True, held=[CELL], face=((0, "concerned"), (5.55, "focus"), (7.25, "concerned")))
def kneel_by(b):
    if b.f:
        s = Pose(hips=(.004, -.472, -.030), pelvis=(6, -18, 0), spine=(17, -24, 1), head=(14, -38, -5), l=Leg(.052, .300, 6, 0, -.08), r=Leg(.060, -.375, -4, 58, -.10),
                 L=Arm("root", (.066, .572, .250), (1, -.2, -.4), (-.20, -.52, .83), (.02, -.86, -.50), REST, -4), R=Arm("root", (.170, .425, .090), (.6, 0, -1), (-.10, -.80, .60), (-1, .10, .05), PHONE, -4))
        ask = s.but(hips=(.004, -.468, -.014), spine=(20, -28, -1), head=(9, -40, 7), L=Arm("root", (.150, .610, .345), (.6, -1, -.3), (.50, .25, .80), (-.28, .95, 0), SHOW, 1))
        back = s.but(pelvis=(5, -8, 0), spine=(17, 6, 2), head=(6, 55, 5), L=s.L.move(.004, .013, .008), R=s.R.but(at=(.165, .420, .110), shrug=1))
    else:
        s = Pose(hips=(.010, -.480, -.020), pelvis=(8, -10, 0), spine=(20, -18, 2), head=(14, -35, 5), l=Leg(.115, .330, 14, 0, .16), r=Leg(.110, -.370, 6, 58, .10),
                 L=Arm("root", (.150, .572, .255), (1, -.3, -.4), (-.30, -.42, .85), (-.05, -.88, -.45), REST, -3), R=Arm("root", (.215, .425, .090), (.35, -.2, -1), (-.08, -.80, .60), (-1, .10, .05), PHONE, -4))
        ask = s.but(hips=(.010, -.480, -.006), spine=(27, -20, 1), head=(8, -37, -5), L=Arm("root", (.170, .603, .325), (1, -.45, -.55), (.50, .22, .80), (-.40, .90, 0), SHOW, 0))
        back = s.but(pelvis=(7, -2, 0), spine=(17, 14, 3), head=(4, 64, 3), L=s.L.move(.006, .010, .004), R=s.R.but(at=(.210, .420, .100), shrug=1))
    nod = s.add(head=(5, 0, 1), spine=(1, 0, 0)); turn_ = s.but(L=way(s.L, ask.L, .55, (0, -.05, 1), LAP).move(0, .026, .004).but(elbow=(.9, -.7, -.35), palm=(-1, -.05, 0)), head=(12, -37, 0))
    return Loop(8, [K(0, s), K(.75, s.add(head=(-1, 1, 1))), K(1.05, nod), K(1.45, s.add(head=(0, -1, 0))), K(2.20, s), K(2.62, turn_, go=True), K(3.05, ask), K(3.50, ask.add(head=(3, 0, -2), L=(.004, -.010, .006))), K(4.05, ask.add(head=(-1, 1, 1))),
                    K(4.47, turn_, go=True), K(4.95, s), K(5.35, s.add(head=(-2, 2, 0))), K(5.85, back, "out"), K(6.35, back.add(head=(-2, 6, -2), spine=(0, 2, 0))), K(6.85, back.add(head=(0, 3, 0))), K(7.45, s.add(head=(-2, 0, 3)))], alive(.45, 4), lag=dict(head=0, spine=.06, arms=.04))


# 挡在她身前，正对着影子：左臂往侧后方张开护着人，手机抬在胸前、屏幕朝外。左手收上来按着胸口（是我想要的那个），又张开；手机放下，左手从身前往旁边一挥（那些全都是她）。
# 女生站直，两脚收着，绷得有点抖，不退；男生弓步压在前脚上，肩打开，挥得比肩高，人跟着往前压。挥出去那一下脸色硬起来。
@move("Shield", sex="fm", who=WHO, pose="shield", say="Shield", held=[CELL], face=((0, "focus"), (6.0, "angry"), (7.4, "focus")))
def shield(b):
    if b.f:
        s = Pose(hips=(0, -.022, .012), pelvis=(3, -16, 0), spine=(1, -12, 0), head=(2, 0, 3), r=Leg(.060, .190, 2, 0, -.14), l=Leg(.095, -.120, 22, 0, -.06),
                 L=Arm("chest", (.385, -.235, -.045), (.3, -.7, -1), (.92, -.12, -.15), (.05, -.45, -.90), WARD, 5), R=Arm("chest", (.222, -.070, .157), (.31, -1, .29), (.24, .86, -.42), (.50, .28, .82), PHONE, 4))
        mine = s.but(hips=(0, -.018, .008), spine=(-1, -6, 0), head=(4, 1, -4), L=Arm("chest", (.082, -.095, .143), (.6, -1, -.05), (-.84, .54, .04), (-.05, .02, -1), REST, 3), R=s.R.move(.010, .004, 0))
        cast = s.but(hips=(0, -.024, .045), pelvis=(4, -6, 0), spine=(5, -2, 0), head=(0, 0, 4), l=s.l.but(heel=20), L=Arm("chest", (.395, -.020, .055), (.45, -1, -.5), (.95, .24, .18), (-.30, .25, .92), Grip(.03, .07, .13, .22, .10, .05, .10), 4), R=Arm("chest", (.235, -.345, .070), (.5, 0, -1), (.05, -.95, .30), (-1, 0, .1), PHONE, 2))
        in_ = s.but(hips=(0, -.026, .026), spine=(3, -2, 0), head=(3, 0, 1), L=Arm("chest", (.050, -.215, .240), (.9, -.6, -.2), (-.80, -.05, .60), (-.25, -.70, -.65), LOOSE, 2), R=s.R.but(at=(.215, -.240, .180), fingers=(.10, .10, 1), palm=(-.9, .30, .30)))
    else:
        s = Pose(hips=(0, -.060, .035), pelvis=(3, 14, 0), spine=(2, 6, 0), head=(3, 0, -3), l=Leg(.165, .200, 10, 0, .14), r=Leg(.165, -.215, 30, 10, .20),
                 L=Arm("chest", (.395, -.270, -.075), (.3, -.7, -1), (.90, -.22, -.25), (.05, -.40, -.92), WARD, 0), R=Arm("chest", (.228, -.085, .160), (.31, -1, .29), (.42, .80, -.43), (.23, .37, .90), PHONE, -2))
        mine = s.but(hips=(0, -.050, .030), pelvis=(3, 8, 0), spine=(1, 0, 0), head=(2, -1, 3), L=Arm("chest", (.078, -.100, .150), (.65, -1, -.05), (-.90, .42, .05), (-.05, .03, -1), Grip(.30, .36, .42, .48, .25, .40, -.4), 1), R=s.R.move(.012, .004, 0))
        cast = s.but(hips=(0, -.070, .075), pelvis=(6, 4, 0), spine=(9, -6, 0), head=(0, 0, -2), r=s.r.but(heel=20), L=Arm("chest", (.395, .045, .110), (.4, -1, -.6), (.85, .42, .30), (-.25, .05, .97), WARD, 2), R=Arm("chest", (.225, -.350, .040), (.6, 0, -1), (.05, -.98, .20), (-1, 0, .1), PHONE, -2))
        in_ = s.but(hips=(0, -.068, .050), spine=(7, 8, 0), head=(3, 0, -2), L=Arm("chest", (.040, -.180, .270), (1, -.6, 0), (-.85, .05, .50), (-.30, -.60, -.70), LOOSE, 0), R=s.R.but(at=(.245, -.260, .170), fingers=(.10, .05, 1), palm=(-.9, .30, .30)))
    low = lambda p, y, R: s.but(hips=p.hips, spine=tuple((a + c) / 2 for a, c in zip(s.spine, p.spine)), L=Arm("chest", (.250, y, .130), (.5, -.4, -1), (.10, -.62, .78), (-1, -.10, .05), LOOSE, 2), R=R)      # 手从身侧绕过去、绕回来，都从这里过
    return Loop(8, [K(0, s), K(1.1, s.add(head=(1, 0, 0), spine=(.5, 0, 0))), K(2.20, s), K(2.58, low(mine, -.250, s.R), go=True), K(3.00, mine), K(3.40, mine.add(head=(2, 0, 0), spine=(-1, 0, 0), shrug=2)), K(3.95, mine.add(head=(-1, 0, 1))), K(4.36, low(mine, -.250, s.R), go=True), K(4.85, s), K(5.18, s),
                    K(5.50, low(in_, -.260, in_.R), go=True), K(5.80, in_, go=True), K(6.28, cast), K(6.75, cast.add(head=(1, 0, -1), L=(-.006, -.010, 0))), K(7.10, cast.add(head=(-1, 0, 0), L=(-.008, -.014, 0))), K(7.52, low(in_, -.240, in_.R), go=True)],
                alive(.4, 4), *([shake(.1, 2.4, 8, R=(.0016, .0018, 0), L=(0, .0025, .001), spine=(.15, 0, .12)), shake(4.6, 5.6, 8, R=(.0016, .0018, 0), L=(0, .0025, .001))] if b.f else []), lag=dict(arms=.03))


# 光柱把人往上托：人是直的，脚离了地，脚尖垂着，胳膊自己飘起来。仰头看上面；低头看看脚底下空了；转头看左边的她，左手朝她摊过去。两条腿慢慢换着弯。
@move("Float", sex="fm", who=WHO, pose="float", free=True, face="gentle")
def float_(b):
    air = Grip(.10, .16, .23, .31, .16, .30, -.25)
    if b.f:
        s = Pose(at=(0, .290, 0), hips=(0, .058, 0), pelvis=(-2, 4, 0), spine=(-4, 2, 0), head=(-20, -4, 4), l=Leg(.042, -.010, 6, 55, 0, .005), r=Leg(.036, -.125, 3, 66, -.10, .095),
                 L=Arm("shoulder", (.300, -.205, .070), (.3, -1, -.7), (.85, -.15, .45), (-.05, -.97, .20), air, 1), R=Arm("shoulder", (.150, -.345, .070), (.5, -.2, -1), (.30, -.85, .4), (-.6, -.6, .1), air))
        feet = s.but(pelvis=(2, -2, 0), spine=(7, -3, 0), head=(17, -6, -4), l=Leg(.040, -.080, 5, 60, -.06, .050), r=Leg(.040, -.005, 5, 54, 0, .014), L=Arm("shoulder", (.140, -.335, .150), (.6, -.1, -1), (.25, -.72, .65), (-.85, -.50, 0), air), R=Arm("shoulder", (.260, -.175, .110), (.5, -.8, -.8), (.80, -.42, .45), (-.35, -.90, .10), air, 2))
        her = s.but(pelvis=(0, -8, 0), spine=(2, -16, 0), head=(4, -46, 6), l=Leg(.042, -.025, 6, 55, 0, .008), r=Leg(.036, -.080, 3, 60, -.06, .050), L=Arm("shoulder", (.200, -.245, .260), (.4, -1, -.6), (.62, .10, .78), (-.55, .82, .10), SHOW, 2), R=Arm("shoulder", (.165, -.350, .030), (.5, -.1, -1), (.35, -.92, .2), (-.8, -.4, .1), air))
    else:
        s = Pose(at=(0, .290, 0), hips=(0, .058, 0), pelvis=(-1, -4, 0), spine=(-1, 3, 0), head=(-20, 5, -4), l=Leg(.080, -.120, 10, 58, .06, .075), r=Leg(.080, -.010, 10, 50, .04, .005),
                 L=Arm("shoulder", (.170, -.345, .010), (.5, -.2, -1), (.30, -.92, .25), (-.8, -.4, .1), air), R=Arm("shoulder", (.110, -.030, .230), (.45, -1, -.2), (.45, .75, .45), (-.45, .65, -.60), air, 2))
        feet = s.but(pelvis=(1, 2, 0), spine=(8, 4, 0), head=(17, 6, 4), l=Leg(.080, -.030, 10, 52, .04, .010), r=Leg(.080, -.110, 10, 58, .06, .065), L=Arm("shoulder", (.215, -.320, -.030), (.4, -.6, -1), (.55, -.80, -.10), (-.75, -.60, .1), air, 1), R=Arm("shoulder", (.050, -.265, .225), (.9, -.2, -.8), (-.50, -.50, .70), (-.10, -.95, -.35), Grip(.18, .25, .33, .42, .22, .35, -.45)))
        her = s.but(pelvis=(0, -4, 0), spine=(1, -14, 0), head=(3, -47, -5), l=Leg(.080, -.030, 10, 52, .05, .010), r=Leg(.080, -.090, 10, 56, .05, .050), L=Arm("shoulder", (.250, -.245, .150), (.5, -.9, -.7), (.80, .05, .60), (-.74, .65, .10), SHOW, 0), R=Arm("shoulder", (.180, -.330, .050), (.6, -.2, -1), (.40, -.88, .25), (-.7, -.6, .1), air))
    mean = lambda p, q, *ns: {n: tuple((a + c) / 2 for a, c in zip(getattr(p, n), getattr(q, n))) for n in ns}
    def over(p, q, *at, **more):
        """p 到 q 的半路。左手翻掌心：先立起来朝里，再摊开、再扣下去。"""
        return q.but(**{**mean(p, q, "hips", "pelvis", "spine", "head"), **more}, L=Arm("shoulder", at, (.45, -.7, -.9), (.62, -.25, .60), (-.95, .10, .20), air), R=q.R.but(**mean(p.R, q.R, "at", "elbow", "fingers", "palm")),
                     **{n: Leg(*((a + c) / 2 for a, c in zip(vars(getattr(p, n)).values(), list(vars(getattr(q, n)).values())[:6]))) for n in "lr"})
    drift = lambda t, T: dict(at=(0, .015 * wave(t, T, 2, .1), 0), whole=(0, 0, 1.2 * wave(t, T, 1, .3)))
    return Loop(8, [K(0, s), K(1.5, s.add(head=(-2, 3, -2))), *([] if b.f else [K(2.25, over(s, feet, *mean(s.L, feet.L, "at")["at"]).but(L=s.L.but(**mean(s.L, feet.L, "at", "elbow", "fingers", "palm")), R=s.R.but(at=(.095, -.150, .275), elbow=(.6, -.8, -.5), fingers=(.10, .30, .85), palm=(-1, 0, 0))), go=True)]), K(3.0, feet), K(3.9, feet.add(head=(1, 4, 2))), K(4.5, over(feet, her, *((.170, -.300, .210) if b.f else (.225, -.300, .060)), head=her.head), go=True), K(5.2, her), K(6.25, her.add(head=(-2, 2, -2), L=(.006, .010, .008))), K(7.1, over(her, s, *((.250, -.220, .170) if b.f else (.220, -.310, .080))), go=True)], alive(.5, 4), drift, lag=dict(spine=.05, head=0, arms=.16, grips=.24))


# ---------------------------------------------------------------- 影子 DeepSeek：一模一样的身体，里面没有人。左右对称、没有呼吸、匀速启停，都是故意的，谁也不晚谁半拍（lag 空着）
HANG = Arm("shoulder", (.165, -.380, 0), (.10, 0, -1), (0, -1, .15), (-.10, -.15, -1), Grip(1, 1, 1, 1, 1, .72, -.5))      # 袖口朝下，手攥着、掌心朝后，正面看不见手指
DOLL = Pose(hips=(0, -.004, 0), L=HANG, R=HANG, l=Leg(.034, 0, 0), r=Leg(.034, 0, 0))
def steps(t0, *stops):
    """一格一格地走：(停几秒, 走几秒, 姿势, 曲线)，停住时纹丝不动。"""
    out, t, last = [], t0, None
    for wait, run, pose, ease in stops:
        t += wait
        if last and wait: out.append(K(round(t, 3), last))
        out.append(K(round(t + run, 3), pose, ease)); t += run; last = pose
    return out

# 笔直站着，五秒不动；头分四格往右转十二度，停住，再一格一格转回来。
@move("Stand_shadow", who="deepseek")
def stand_shadow(b):
    at = lambda d: DOLL.but(head=(0, d, 0))
    return Loop(10, [K(0, DOLL), K(5, DOLL), *steps(5, *[(0 if d == 3 else .22, .16, at(d), "snap") for d in (3, 6, 9, 12)], (1.4, .16, at(9), "snap"), *[(.22, .16, at(d), "snap") for d in (6, 3, 0)])], lag={})

# 念分析报告：头歪到十五度，说完归位；右臂抬到定好的角度，第一、第二、第三，一下一根手指；左袖平举，指着面前的人，停一秒，原路放下。
@move("Talk_shadow", who="deepseek")
def talk_shadow(b):
    up, half = lambda g: DOLL.but(R=Arm("shoulder", (.110, -.060, .200), (.10, -1, -.1), (0, 1, 0), (-.30, 0, .95), g)), DOLL.but(R=Arm("shoulder", (.140, -.250, .220), (.10, -.6, -.8), (0, 0, 1), (-.2, -1, 0), FIST)); one, two, three = (Grip(*(.02 if i < n else .92 for i in range(4)), 1, .72, -.2) for n in (1, 2, 3))
    tilt, aim = DOLL.but(head=(0, 0, 15)), DOLL.but(L=Arm("shoulder", (-.030, -.110, .365), (.4, -1, 0), (-.28, .10, 1), (-.5, -.85, 0), Grip(.02, 1, 1, 1, 1, .72, -.4), -10))
    return Loop(8, [K(0, DOLL), *steps(.25, (0, .30, tilt, "lin"), (1.15, .30, DOLL, "lin")), K(2.20, DOLL),
                    *steps(2.20, (0, .25, half, "lin"), (0, .25, up(FIST), "lin"), (.10, .10, up(one), "lin"), (.40, .10, up(two), "lin"), (.40, .10, up(three), "lin"), (.40, .25, half, "lin"), (0, .25, DOLL, "lin")), K(5.30, DOLL), *steps(5.30, (0, .50, aim, "lin"), (1.0, .50, DOLL, "lin"))], lag={})

# 走过来：步子每一步都一样，上身像在传送带上，胳膊不摆，头不动。
@move("Walk_shadow", who="deepseek")
def walk_shadow(b):
    return pace(b, time=1.18, speed=.90, width=.034, yaw=0, lift=.018, strike=5, push=26, bob=0, sway=0, twist=0, drop=0, lean=0, chest=0, nod=0, hips=-.008, head=(0, 0, 0), upper=lambda p, q: p.but(L=HANG, R=HANG))
