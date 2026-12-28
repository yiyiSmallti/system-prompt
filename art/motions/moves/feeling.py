"""大家共用的情绪动作：全城对话里反复用。情绪到顶的那一下剪影要一眼认得出，从 b.stand 起、回到那里。
只用右手的那几段（掩嘴、捂脸），左胳膊比起手时最多差十来度：超过 16 度游戏就当它也在动，会把插着兜、拿着东西的那只手扯出来。"""
from k import *

WHO = ("crowd_girl_b", "crowd_boy_a")
TIGHT = Grip(1, 1, 1, 1, 1.0, .6)      # 攥实的拳：拇指压在食指上，不支出来
AKIMBO = Arm("hips", (.176, .142, -.020), (1, .05, -.55), (-.35, -.32, .88), (-1, -.10, -.35), Grip(.30, .34, .40, .46, .35, .5), 3)      # 叉腰：虎口卡在腰上，四指搭着毛衣的罗纹
PASS = Arm("chest", (.150, -.190, .210), (.8, -1, -.3), (-.60, .10, .75), (-.55, -.65, -.40), SOFT, 3)      # 手抬起来、放下去半路上的样子
RUB = Arm("head", (.090, .004, .118), (1, -.9, .1), (-.55, .95, -.10), (-.85, -.55, .15), Grip(.90, .94, .96, .98, 1.0, .6), 10)      # 拳头用食指侧面揉眼睛，嘴和脸都露着

def jolts(at, up=.09, down=.10, **amount):
    """一下一下地抽（笑、抽泣）：猛地一提，慢慢松下来。at 是一串 (第几秒, 多大)。"""
    def f(t, T):
        k = 0
        for a, big in at:
            u = t - a
            if u > 0: k += big * (u / up * u / up * (3 - 2 * u / up) if u < up else math.exp(-((u - up) / down) ** 2))
        return {n: tuple(v * k for v in a) if isinstance(a, (tuple, list)) else a * k for n, a in amount.items()}
    return f

# 大笑：一口气憋不住，两条胳膊抱着肚子笑折下去；笑到仰起头，左手撑着腰；最后右手还捂着肚子，左手抹掉笑出来的眼泪。
@move("Laugh", act="laugh", upper=False, who=WHO[0], face="laugh")
def laugh(b):
    s = b.stand; hold = Grip(.24, .28, .34, .40, .3, .5); belly = Arm("hips", (-.004, .190, .134), (1, -.45, -.25), (-.97, .10, -.24), (-.25, 0, -1), hold, 6)
    feet = lambda heel, y=.012: dict(l=s.l.but(yaw=4, knee=-.10), r=Leg(.058, -.078, -13, heel, -.24, y))      # 重心在左脚，右脚退到后面点着
    gasp = s.but(hips=(-.008, -.008, -.006), spine=(-9, -2, 0), head=(-12, -2, 3), l=s.l.but(yaw=5, knee=-.06), r=Leg(.054, -.020, -4, 30, -.18, .045), R=Arm("hips", (.120, .165, .200), (1, -.4, -.5), (-.9, .25, .30), (-.3, -.1, -1), SOFT, 11), L=Arm("hips", (.150, .115, .215), (1, -.4, -.5), (-.75, .15, .60), (-.4, -.1, -1), SOFT, 10))
    fold = s.but(hips=(-.006, -.090, -.080), pelvis=(11, -6, 1), spine=(61, -15, 6), head=(12, -15, 17), **feet(32), R=Arm("hips", (-.050, .105, .150), (1, -.25, -.30), (-.92, -.20, -.40), (-.35, .10, -1), Grip(.34, .38, .44, .50, .35, .5), 9), L=Arm("hips", (.030, .135, .205), (1, -.40, -.15), (-.98, -.10, -.15), (-.10, 0, -1), Grip(.50, .54, .60, .66, .20, 1.1), 7))
    back = s.but(hips=(-.010, -.022, .040), pelvis=(-5, -4, 3), spine=(-24, -14, -8), head=(-27, -12, -17), **feet(36, .014), R=belly, L=Arm("hips", (.182, .128, -.030), (1, .05, -.50), (-.56, -.40, .72), (-1, -.10, -.35), TIGHT, 8))
    out = back.but(hips=(-.008, -.050, -.010), pelvis=(3, -5, 2), spine=(16, -14, 0), head=(-6, -13, 0), L=Arm("hips", (.170, .165, .190), (1, .1, -.6), (-.75, -.10, .65), (-.55, -.10, -.80), SOFT, 8))
    tear = Arm("head", (.086, -.036, .120), (1, -.9, .1), (-.45, 1, -.25), (-.50, -.25, -.9), Grip(.22, .70, .80, .88, .9, .6), 6)
    wipe = s.but(hips=(-.006, -.018, -.010), pelvis=(4, -2, 1), spine=(9, -5, 2), head=(9, -6, 10), **feet(20, .006), R=belly.but(at=(.004, .164, .142)), L=tear)
    rise = wipe.but(spine=(-6, -6, -1), head=(-10, -7, -3), L=Arm("chest", (.170, -.170, .250), (.8, -1, -.3), (-.55, .70, .40), (-.5, -.3, -.8), SOFT, 5))
    way = s.but(spine=(4, -2, 1), head=(5, -3, 4), r=Leg(.052, -.016, -2, 16, -.14, .030), R=Arm("hips", (.140, .080, .195), (1, -.4, -.6), (-.55, -.80, .20), (-.70, .10, -.70), SOFT, 2), L=Arm("chest", (.190, -.110, .190), (.8, -1, -.3), (-.5, .6, .5), (-.6, -.3, -.6), SOFT, 2))
    return Keys(K(0, s), K(.24, gasp), K(.46, fold), K(1.14, fold.add(spine=(5, -4, 1), head=(0, -4, 3), hips=(0, -.012, -.006))), K(1.26, out, go=True), K(1.44, back), K(1.96, back.add(spine=(-2, 4, 2), head=(0, 6, 5))),
                K(2.14, rise, go=True), K(2.32, wipe), K(2.52, wipe.but(L=tear.move(x=.014, z=-.008), head=(8, -6, 11))), K(2.68, wipe), K(2.92, way, go=True), K(3.25, s),
                layers=[jolts([(.50, 1), (.72, 1), (.94, .8)], spine=(8, 0, 0), head=(6, 0, 0), hips=(0, -.018, 0), shrug=11), jolts([(1.46, 1), (1.67, 1), (1.87, .7)], spine=(-4, 0, 0), head=(-3, 0, 0), hips=(0, .008, 0), shrug=12), jolts([(2.34, 1), (2.56, .7)], spine=(4, 0, 0), head=(4, 0, 0), shrug=9)])

# 掩嘴轻笑，只用右手：女生手背朝外拢着嘴，缩着脖子、头歪到一边，肩膀一耸一耸，歇一口气又笑两下；男生脸别开，拳头抵着嘴憋笑，中间没憋住喷了一下。
@move("Giggle", sex="fm", act="giggle", who=WHO, face=((0, "smile"), (.46, "laugh"), (1.4, "smile")))
def giggle(b):
    s = b.stand
    if b.f:
        up = s.but(spine=(12, -8, -1), head=(2, -14, 10), l=s.l.but(yaw=3, knee=-.06), r=s.r.but(heel=24, knee=-.26), L=s.L.but(at=(.092, -.369, .020), fingers=(-.03, -1, .10), shrug=4), R=Arm("head", (.080, -.031, .131), (.8, -1.4, 0), (-.95, .26, -.13), (-.10, -.18, -1), Grip(.20, .26, .32, .38, .15, 1.2, -.5), 9))
        way = PASS.but(at=(.165, -.070, .230), fingers=(-.80, .50, .40), palm=(-.20, -.40, -.85)); k1, k2 = up.add(spine=(1, 0, 0)), up.add(spine=(5, -5, -1), head=(5, -8, 3))
        puff = [jolts([(.46, .8), (.68, 1), (.90, .9), (1.24, 1), (1.46, .8)], shrugR=18, shrugL=9, head=(6, 0, 2))]
    else:
        up = s.but(hips=(-.010, -.006, .006), spine=(17, -11, -2), head=(5, -31, 9), r=s.r.but(x=.088, heel=26, knee=-.12, y=.010), L=s.L.but(at=(.088, -.362, .010), fingers=(-.05, -1, .08), shrug=4), R=Arm("head", (.068, -.038, .124), (.7, -1, -.2), (-.80, .55, -.15), (-.35, -.55, -.75), Grip(.86, .92, .96, 1, .9, .6), 10))
        way = Arm("chest", (.170, -.080, .230), (.8, -1, -.2), (-.50, .90, .15), (-.4, -.1, -1), SOFT, 4); k1, k2 = up.add(spine=(1, 0, 0), head=(1, 0, 0)), up.add(spine=(4, -5, 0), head=(4, -6, 1))
        puff = [jolts([(.46, .8), (.68, 1), (1.24, 1), (1.46, .7)], shrugR=14, shrugL=9, head=(5, 0, 0)), jolts([(.88, 1)], .10, .14, shrugR=14, shrugL=5, spine=(7, 0, 0), head=(12, 0, 0))]
    return Keys(K(0, s), K(.23, up.but(spine=(3, -2, -1), head=(3, -4, 3), L=s.L, R=way), go=True), K(.44, up), K(.84, k1), K(1.12, up), K(1.40, k2), K(1.62, s.but(spine=(4, -3, 0), head=(3, -5, 3), R=PASS.but(at=(.155, -.150, .205))), go=True), K(1.9, s), layers=puff)

# 生气：女生提脚往后一仰，狠狠跺下去，两条胳膊绷直了、拳头攥在身侧，身子冲着对方压过去瞪着；男生右拳抡过耳边，一拳砸进自己左手掌心，左手包住了还往里拧。
@move("Angry", sex="fm", act="angry", upper=False, who=WHO, face="angry", hit=(.60,))
def angry(b):
    s = b.stand
    if b.f:
        R = Arm("shoulder", (.134, -.364, .020), (.3, 0, -1), (.02, -1, .10), (-1, -.05, -.10), TIGHT, 16); L = Arm("shoulder", (.155, -.324, -.149), (.3, .1, -1), (.10, -1, -.32), (-1, -.05, -.1), TIGHT, 16)
        tense = s.but(spine=(4, -2, 0), head=(7, -2, 0), R=s.R.but(grip=TIGHT, shrug=8), L=s.L.but(grip=TIGHT, shrug=8))
        lift = s.but(hips=(-.026, -.002, -.010), pelvis=(-3, -3, -2), spine=(-10, -3, 2), head=(2, -3, -3), r=Leg(.056, -.095, 2, 46, -.10, .088), R=Arm("chest", (.185, -.180, .120), (.7, -.6, -1), (-.15, -.10, 1), (-1, .05, -.1), TIGHT, 12), L=Arm("chest", (.185, -.255, .030), (.7, -.5, -1), (-.12, -.45, .90), (-1, 0, -.1), TIGHT, 12))
        glare = s.but(hips=(.034, -.028, .004), pelvis=(15, -8, 1), spine=(32, -15, 1), head=(-3, -3, -7), r=Leg(.118, .165, 16, 0, .06), l=s.l.but(knee=0), R=R, L=L)
        slam = glare.but(hips=(.034, -.042, .004), spine=(35, -15, 1), head=(3, -3, -6)); bounce = glare.but(hips=(.034, -.018, .002), spine=(29, -15, 1), head=(6, -3, -6))
        step = s.but(hips=(-.006, -.012, -.002), pelvis=(6, -2, 1), spine=(9, -7, 0), head=(4, -2, -1), r=s.r.but(x=.080, z=.090, yaw=11, y=.022, heel=10), R=s.R.but(grip=SOFT, shrug=5), L=s.L.but(grip=SOFT, shrug=5))
        return Keys(K(0, s), K(.18, tense, "out"), K(.40, lift), K(.60, slam, "in"), K(.69, bounce, "out"), K(.86, glare), K(1.12, glare.add(spine=(-2, 0, 0), head=(-2, 1, 0))), K(1.38, glare.add(spine=(2, -1, 0), head=(-1, 0, -1))), K(1.66, step, go=True), K(1.95, s),
                    layers=[shake(.76, 1.52, hz=7, spine=(.7, 0, 0), head=(.8, .6, 0), shrug=2)], lag=dict(arms=.01))
    catch = Arm("chest", (.034, -.060, .322), (.35, -1, -.25), (-.80, .34, .50), (-.45, 1, -.45), Grip(.34, .40, .46, .52, .62, .55), 4); wrap = Grip(.62, .66, .72, .78, .62, .60)
    ready = s.but(hips=(.018, -.012, -.010), spine=(0, 10, 1), head=(3, 1, -1), l=s.l.but(x=.108, z=.055, y=.040, heel=10), L=catch.but(at=(.120, -.170, .220), fingers=(-.50, .25, .80), palm=(-.45, .80, -.20)), R=Arm("chest", (.245, -.080, .070), (1, -.2, -.9), (-.12, .60, .80), (-1, 0, .1), TIGHT, 8))
    wind = s.but(hips=(.034, -.012, -.030), pelvis=(-4, 8, 0), spine=(-10, 24, 2), head=(4, -2, -3), l=s.l.but(x=.112, z=.110, y=.092, heel=-3, yaw=16), r=s.r.but(knee=.10), L=catch.but(at=(.060, -.105, .300), fingers=(-.70, .35, .62), palm=(-.35, 1, -.30)), R=Arm("chest", (.235, .130, .020), (1, -.1, -.5), (-.30, 1, .12), (-.90, 0, .25), TIGHT, 14))
    smash = s.but(hips=(-.002, -.024, .022), pelvis=(9, -8, -1), spine=(28, -11, 1), head=(3, -3, -6), l=s.l.but(x=.120, z=.165, yaw=18, knee=.10), r=s.r.but(heel=6, knee=.06), L=catch, R=Arm("chest", (.078, .006, .320), (1, .30, -.55), (-.88, -.36, .10), (-.30, -.10, -1), TIGHT, 9))
    swing = wind.but(hips=(.018, -.016, -.010), spine=(4, 10, 2), head=(2, -2, -4), l=s.l.but(x=.118, z=.150, y=.060, yaw=18), R=Arm("chest", (.222, .126, .160), (1, .05, -.6), (-.45, .50, .70), (-.85, -.20, -.15), TIGHT, 12), L=catch)
    give = smash.add(hips=(0, -.004, 0), spine=(3, -2, 0), head=(4, 0, 0), L=(0, -.020, .004), R=(0, -.020, .004)); press = smash.but(hips=(-.002, -.024, .018), spine=(25, -10, 1), head=(-3, -3, -6), L=catch.but(grip=wrap))
    twist = press.add(spine=(5, -8, 3), head=(0, 2, -5)).but(R=smash.R.but(at=(.062, -.004, .330), elbow=(1, .55, -.45), fingers=(-.80, -.52, .20), palm=(-.55, -.30, -.80), shrug=16), L=catch.but(at=(.050, -.072, .330), grip=wrap, shrug=9)); way = s.but(hips=(.010, -.014, .004), spine=(9, -2, 1), head=(4, -1, -2), l=s.l.but(x=.112, z=.090, y=.026, heel=10), L=catch.but(at=(.130, -.190, .215), fingers=(-.40, .10, .90), palm=(-.60, .60, -.20), grip=SOFT), R=Arm("chest", (.190, -.210, .170), (1, -.6, -.6), (-.35, -.60, .75), (-.9, -.3, -.1), SOFT, 3))
    return Keys(K(0, s), K(.17, ready, go=True), K(.32, wind), K(.49, swing, "in"), K(.60, smash, "lin"), K(.67, give, "out"), K(.84, press), K(1.08, twist), K(1.38, press.add(spine=(1, 0, 0), head=(-1, 0, -1))), K(1.66, way, go=True), K(1.95, s),
                layers=[shake(.90, 1.45, hz=8, spine=(.5, 0, 0), shrug=1.4)], lag=dict(arms=0, grips=.03))

# 哭，两只手轮着抹眼睛，肩膀一抽一抽：女生先低着头拿右拳慢慢揉，左手攥在胸口；再换左拳使劲抹，右胳膊抱着自己，身子越弯越低；男生不让人看见，先拿右袖子横着挡住，再放下来换左拳抹两把，最后左手抓着自己的右小臂，头埋下去。
@move("Cry", sex="fm", act="cry", upper=False, who=WHO, face="cry")
def cry(b):
    s = b.stand; sob = lambda *at: jolts(at, .08, .15, shrug=16, spine=(-7, 0, 0), head=(-6, 0, 0))
    if b.m:
        R, L = s.R.but(grip=TIGHT, shrug=9), s.L.but(grip=TIGHT, shrug=9); legs = dict(hips=(-.006, -.012, -.002), l=s.l.but(yaw=8, knee=0), r=s.r.but(x=.086, z=-.050, yaw=2, heel=30, knee=-.14, y=.012))
        hide = s.but(spine=(18, -3, 2), head=(15, -4, 5), R=Arm("head", (-.070, .085, .150), (1, -.25, .35), (-1, -.05, -.20), (-.05, -.75, -.65), TIGHT, 11), L=L, **legs)
        wipe = hide.but(spine=(17, 5, -1), head=(15, 3, -6), R=R, L=RUB.but(at=(.092, -.008, .120))); rub = wipe.but(L=RUB.but(at=(.108, .002, .120)), head=(17, 6, -8))
        mid = hide.but(spine=(15, 1, 0), head=(12, 0, 0), R=Arm("shoulder", (.090, -.270, .200), (.3, -1, -.6), (-.30, -.45, .85), (-.90, -.45, -.10), TIGHT, 9), L=PASS.but(at=(.140, -.080, .230), fingers=(-.55, .75, .30), palm=(-.80, -.45, -.10), grip=TIGHT, shrug=9))
        bare = hide.but(hips=(-.010, -.012, -.012), pelvis=(4, -3, 1), spine=(21, 3, 1), head=(24, 7, -6), R=Arm("shoulder", (.030, -.395, .120), (.6, -.1, -1), (-.10, -1, .15), (-1, -.05, .10), TIGHT, 15), L=Arm("hips", (-.068, .155, .207), (1, -.40, -.35), (-.94, .08, -.24), (-.22, -.1, -1), Grip(.40, .46, .52, .58, .5, .5), 11))
        drop = hide.but(spine=(18, 4, 0), head=(18, 6, -6), R=Arm("shoulder", (.050, -.385, .110), (.6, -.1, -1), (-.10, -1, .18), (-1, -.05, .05), TIGHT, 12), L=Arm("chest", (.090, -.230, .240), (1, -.7, -.2), (-.85, .20, .10), (-.45, -.3, -.85), SOFT, 10))
        return Keys(K(0, s), K(.26, s.but(spine=(7, -1, 1), head=(10, 0, 2), L=L, R=Arm("chest", (.080, .030, .270), (1, -.5, .1), (-.9, .4, 0), (0, -.6, -.8), TIGHT, 7)), go=True), K(.52, hide), K(1.18, hide.add(spine=(2, 0, 0), head=(3, 1, 0))),
                    K(1.42, mid, go=True), K(1.62, wipe), K(1.82, rub), K(1.96, wipe), K(2.10, rub.add(head=(1, 2, -1))), K(2.27, drop, go=True), K(2.46, bare), K(2.78, bare.add(spine=(2, 0, 0), head=(2, 0, 1))), K(2.98, s.but(spine=(12, 2, 0), head=(11, 3, -2), R=s.R.but(grip=SOFT, shrug=6), L=Arm("hips", (.110, .090, .200), (1, -.2, -.5), (-.55, -.75, .30), (-.60, .1, -.75), SOFT, 6)), go=True), K(3.2, s), layers=[sob((.66, 1), (1.04, .8), (1.72, .8), (2.44, 1), (2.66, .6))])
    knees = dict(hips=(-.010, -.018, 0), l=s.l.but(yaw=-6, knee=-.14), r=s.r.but(x=.066, z=-.044, yaw=-14, heel=30, knee=-.26, y=.012)); pick = s.r.but(x=.052, z=.004, yaw=-4, heel=28, knee=-.18, y=.044)      # pick：右脚抬起来退、抬起来放回去
    a = s.but(spine=(19, 3, 1), head=(16, 5, 7), R=RUB, L=Arm("chest", (.040, -.085, .160), (.7, -1, -.35), (-.55, .80, .10), (-.50, -.10, -1), TIGHT, 9), **knees); a2 = a.but(R=RUB.move(x=.016, y=.001), head=(18, 8, 9))
    c = s.but(spine=(23, -8, -1), head=(13, -14, -6), L=RUB, R=Arm("hips", (-.045, .205, .150), (1, -.45, -.25), (-.95, .22, -.20), (-.25, 0, -1), Grip(.30, .36, .42, .48, .3, .5), 8), **knees); c2 = c.but(L=RUB.move(x=.020, y=.002), head=(15, -20, -9), spine=(26, -10, -1))
    mid = a.but(spine=(15, 0, 0), head=(13, 0, 1), R=Arm("chest", (.150, -.010, .250), (1, -1, -.1), (-.55, .75, .30), (-.80, -.50, -.10), TIGHT, 8), L=Arm("chest", (.130, -.040, .205), (.8, -1, -.2), (-.45, .90, .10), (-.75, -.35, -.55), TIGHT, 8))
    return Keys(K(0, s), K(.27, s.but(spine=(5, 1, 1), head=(9, 0, 2), r=pick, R=PASS.but(at=(.150, -.070, .240), fingers=(-.50, .75, .40), grip=Grip(.7, .75, .8, .85, .7, .6)), L=PASS.but(at=(.120, -.190, .190), grip=Grip(.7, .75, .8, .85, .7, .6))), go=True), K(.54, a), K(.84, a2), K(1.14, a), K(1.38, mid, go=True), K(1.54, c), K(1.74, c2), K(1.90, c), K(2.06, c2), K(2.24, c),
                K(2.68, s.but(spine=(5, 0, 0), head=(8, -4, -1), r=pick, R=PASS.but(at=(.140, -.210, .180)), L=PASS.but(at=(.150, -.150, .220))), go=True), K(3.2, s), layers=[sob((.68, .8), (1.12, .8), (1.62, 1), (2.02, 1), (2.24, .8))])

# 害羞，只用右手：头往左边别开，脚尖在地上来回画小弧，身子跟着扭；女生捂着半边脸，男生一巴掌捂住口鼻、只露眼睛。中间女生把鬓发别到耳后、男生拿食指挠挠脸颊，偷看对方一眼，对上了肩膀一缩，赶紧又捂回去。
@move("Shy", sex="fm", act="shy", upper=False, who=WHO, face="shy")
def shy(b):
    s = b.stand
    if b.f:
        toe = s.r.but(x=.060, z=-.050, yaw=-10, heel=54, knee=-.20, y=.034); cover = Arm("head", (.060, -.060, .112), (.7, -1, -.3), (-.20, 1, -.20), (-.40, 0, -1), Grip(.14, .18, .24, .32, .30, .3), 14)
        a = s.but(hips=(-.014, -.012, .004), pelvis=(3, -6, 1), spine=(6, -11, -1), head=(10, -26, -6), r=toe, l=s.l.but(yaw=5, knee=-.06), R=cover)
        way = a.but(spine=(2, -4, 0), head=(5, -10, -1), r=toe.but(heel=30, y=.034), R=Arm("chest", (.170, -.060, .210), (.8, -1, -.3), (-.30, 1, .20), (-.5, 0, -1), LOOSE, 6))
        peek = a.but(spine=(7, -6, 0), head=(9, -6, 9), R=Arm("head", (.128, -.020, .062), (.75, -1, .05), (-.42, .80, -.45), (-.75, -.10, -.60), Grip(.22, .34, .44, .54, .40, .4), 8))
        side = a.but(spine=(7, -8, 0), head=(9, -15, 3), R=Arm("head", (.120, -.052, .100), (.75, -1, -.10), (-.30, .95, -.25), (-.70, 0, -.75), Grip(.18, .26, .34, .42, .35, .4), 11))
    else:
        toe = s.r.but(x=.080, z=-.120, yaw=2, heel=52, knee=.02, y=.034); cover = Arm("head", (.080, -.050, .126), (.9, -1, -.2), (-.90, .42, -.12), (-.18, 0, -1), Grip(.16, .20, .26, .32, .60, .8, -.5), 12)
        a = s.but(hips=(-.004, -.012, .012), spine=(9, -10, 0), head=(8, -28, 4), r=toe, R=cover)
        way = a.but(spine=(4, -4, 0), head=(4, -10, 1), r=toe.but(heel=28, y=.034), R=Arm("chest", (.170, -.070, .240), (.9, -1, -.2), (-.8, .5, .2), (-.3, -.5, -.6), SOFT, 5))
        peek = a.but(spine=(8, -5, 0), head=(8, -10, -6), R=Arm("head", (.096, -.090, .110), (.9, -1, -.1), (-.46, 1, -.14), (-.70, -.10, -.70), Grip(.14, .56, .66, .74, .75, .7), 10))
    twist = lambda dx, dz, yaw, k: a.but(r=toe.but(x=toe.x + dx, z=toe.z + dz, yaw=toe.yaw + yaw)).add(spine=(1.5, 8 * k, -2 * k), head=(2, 5 * k, 2.5 * k), shrugR=3 * k); flinch = a.add(head=(2, -6, 0), spine=(2, -2, 0), shrugR=6)
    if b.m:
        rub = peek.but(R=peek.R.but(at=(.098, -.077, .110), grip=Grip(.34, .58, .68, .76, .75, .7))).add(head=(1.5, -2, -1.5))
        return Keys(K(0, s), K(.28, way, go=True), K(.52, a), K(.74, twist(.034, .010, 18, 1), go=True), K(.96, twist(-.014, 0, -6, -.8)), K(1.18, twist(.030, .012, 16, 1), go=True), K(1.36, a), K(1.58, peek, "out"), K(1.70, rub), K(1.82, peek), K(1.94, rub), K(2.06, peek), K(2.20, flinch, "out"), K(2.46, a),
                    K(2.76, s.but(spine=(3, -4, 0), head=(5, -8, 0), r=toe.but(heel=20, y=.026, z=toe.z * .5), R=PASS), go=True), K(3.1, s))
    return Keys(K(0, s), K(.28, way, go=True), K(.52, a), K(.74, twist(.034, .010, 18, 1), go=True), K(.96, twist(-.014, 0, -6, -.8)), K(1.18, twist(.030, .012, 16, 1), go=True), K(1.36, a), K(1.50, side, go=True), K(1.66, peek), K(1.98, peek.add(head=(1, 1, -1))), K(2.14, side, go=True), K(2.28, flinch, "out"), K(2.48, a),
                K(2.74, s.but(spine=(3, -4, 0), head=(5, -8, 0), r=toe.but(heel=20, y=.026, z=toe.z * .5), R=PASS), go=True), K(3.1, s))

# 得意：左手叉腰、下巴一抬，右手在胸口拍两下「包在我身上」；然后从鼻子里哼一声，胸一挺、下巴扬到天上，侧过脸斜着眼看人。
@move("Proud", act="proud", upper=False, who=WHO[0], face="smug")
def proud(b):
    s = b.stand; tap = Arm("chest", (.070, -.125, .170), (1, -.75, -.3), (-.85, .52, -.18), (-.05, -.10, -1), Grip(.10, .14, .20, .28, .25, .4), 4); foot = Leg(.084, .140, 21, 0, .13)
    dip = s.but(spine=(7, 1, 0), head=(10, 0, 0), l=Leg(.068, .088, 16, 12, .08, .034), L=AKIMBO.move(x=.05, y=-.02, z=.03), R=PASS)
    up = s.but(hips=(-.022, -.008, .014), pelvis=(-1, -5, -3), spine=(-8, -6, 1), head=(-6, -3, 5), l=foot, L=AKIMBO, R=tap); off = up.but(R=tap.but(at=(.082, -.105, .245), fingers=(-.80, .60, .05)))
    pat = lambda n: up.add(spine=(-n, 0, 0), head=(-.6 * n, 0, 0))
    humph = s.but(hips=(-.022, -.010, .026), pelvis=(-4, -6, -3), spine=(-17, -11, 1), head=(-22, 14, 9), l=foot, L=AKIMBO.but(shrug=7), R=tap.but(shrug=7))
    return Keys(K(0, s), K(.24, dip), K(.50, pat(3)), K(.62, up), K(.74, off), K(.86, pat(2), "in"), K(.99, off), K(1.10, pat(4), "in"), K(1.22, up.add(spine=(3, 0, 0), head=(5, 2, 0))), K(1.42, humph.add(spine=(-2, 0, 0), head=(-4, 0, 1)), "out"), K(1.62, humph), K(1.88, humph.add(spine=(1, 0, 0), head=(1, 1, 0))),
                K(2.12, s.but(spine=(-2, -3, 0), head=(-2, 1, 3), l=Leg(.064, .070, 14, 12, .06, .034), L=AKIMBO.move(x=.05, y=-.06, z=.03), R=PASS), go=True), K(2.4, s), lag=dict(arms=.02))

# 拜托：两掌啪地合上，举到额头前面、埋下脸去深深一拜，左脚错到后面；再歪着头、越过指尖往上看，左脚往后一翘，合着的手晃两下。
@move("Plead", act="plead", upper=False, who=WHO[0], face="plead")
def plead(b):
    s = b.stand; J = Grip(0, 0, .01, .02, .30, .55, -1)
    def pray(on, x, y, z, t=0, f=.10, gap=.016, out=(1, -1, -.1)):      # 两掌合着：gap 是手腕离中线多远，指尖往里收到挨着；t 是两只手一起往哪边歪
        k = (gap - .011) * 6; return dict(R=Arm(on, (gap + x, y, z), out, (t - k, 1, f), (-1, t, 0), J, 6), L=Arm(on, (gap - x, y, z), out, (-t - k, 1, f), (-1, -t, 0), J, 6))
    open_ = s.but(spine=(-3, 0, 0), head=(-2, 0, 1), both=Arm("chest", (.130, -.080, .230), (1, -.8, -.2), (.1, 1, .3), (-1, 0, 0), J, 3))
    clap = s.but(spine=(5, 0, 0), head=(6, 0, 1), l=s.l.but(z=-.060, heel=16, y=.024), **pray("chest", 0, .040, .245, gap=.021))
    lift = clap.but(hips=(.005, -.017, -.022), pelvis=(6, -1, 0), spine=(18, -1, 0), head=(24, -1, 2), l=s.l.but(x=.055, z=-.085, heel=28, y=.024), **pray("chest", 0, .150, .262, 0, 0, .026))      # 半路把手腕撑开一点，不然两只手会穿过去
    bow = s.but(hips=(.010, -.034, -.045), pelvis=(12, -2, 0), spine=(34, -3, 0), head=(39, -2, 3), l=s.l.but(x=.050, z=-.110, heel=34, y=.012), **pray("chest", 0, .275, .238, 0, -.14, .017, (1, -.7, .1)))
    peek = s.but(hips=(.022, -.045, -.050), pelvis=(12, -4, 0), spine=(30, -8, -2), head=(-4, -5, 10), r=s.r.but(x=.030, yaw=2, knee=-.05), l=s.l.but(x=.046, z=-.400, yaw=-4, heel=80, knee=-.06, y=.100), **pray("head", -.004, -.150, .160, -.12))
    kick = peek.but(**pray("chest", 0, .095, .222, -.05, gap=.024), l=s.l.but(x=.046, z=-.180, yaw=0, heel=60, knee=-.06, y=.050), hips=(.012, -.040, -.045), spine=(28, -4, -1), head=(8, -2, 5))
    return Keys(K(0, s), K(.28, open_), K(.44, clap, "in"), K(.54, lift, go=True), K(.70, bow), K(.96, bow.add(spine=(2, 0, 0))), K(1.16, kick, go=True), K(1.38, peek), K(1.62, peek.add(head=(3, 0, 1), spine=(2, 0, 0))), K(1.86, peek), K(2.12, kick, go=True), K(2.6, s), layers=[jolts([(1.44, 1), (1.66, 1)], R=(0, -.022, 0), L=(0, -.022, 0), head=(2.5, 0, 1))], lag=dict(arms=.01, grips=.02))

# 训人：左手叉腰，右手竖着食指，一下一下朝对方点，点三下，一下比一下压得近；最后凑到跟前盯着，手指还竖在脸旁边晃了晃。
@move("Scold", act="scold", upper=False, who=WHO[0], face="angry")
def scold(b):
    s = b.stand; P = Grip(.02, .84, .92, .98, 1.0, .6); hip = AKIMBO.but(shrug=5); feet = dict(l=s.l.but(x=.062, yaw=16, knee=.04), r=Leg(.082, .125, 12, 0, .02))
    up = lambda n: s.but(hips=(.012, -.014 - .003 * n, .004 - .002 * n), pelvis=(5 + n, -4, 0), spine=(12 + 3 * n, -4 - n, 1), head=(-n, -3, -5 - n), L=hip, R=Arm("chest", (.215, .075, .170 + .006 * n), (.8, -1, -.5), (.05, 1, -.08), (-.55, -.10, .80), P, 6), **feet)
    jab = lambda n: up(n).but(hips=(.012, -.020 - .003 * n, .004 - .003 * n), pelvis=(8 + n, -4, 0), spine=(20 + 3 * n, -8 - n, 1), head=(1 - n, -2, -6 - n), R=Arm("chest", (.165, .020, .290), (.8, -1, -.4), (-.12, .72, .70), (-.60, -.35, .60), P, 8))
    near = up(0).but(hips=(.012, -.030, -.014), pelvis=(14, -6, 0), spine=(30, -10, 1), head=(-4, -3, -9), R=Arm("chest", (.235, .120, .165), (.35, -1, -.15), (-.02, 1, -.30), (-.50, .14, .85), P, 8)); wag = lambda x: near.but(R=near.R.but(at=(.235 + .03 * x, .120, .165), fingers=(-.02 + .30 * x, 1, -.30)))
    way = s.but(spine=(3, -1, 0), L=AKIMBO.move(x=.05, y=-.02, z=.03), r=Leg(.066, .090, 10, 10, -.02, .026), R=Arm("chest", (.225, -.100, .200), (1, -1, -.1), (-.1, .8, .7), (-.5, -.5, .4), SOFT, 3))
    return Keys(K(0, s), K(.20, way, go=True), K(.42, up(0)), K(.55, jab(0), "in"), K(.73, up(1)), K(.86, jab(1), "in"), K(1.04, up(2)), K(1.17, jab(2), "in"), K(1.40, near, "out"), K(1.55, wag(-1)), K(1.70, wag(1)), K(1.86, near.add(spine=(2, 0, 0), head=(-1, 0, -1))),
                K(2.14, s.but(spine=(6, -2, 0), head=(3, -1, -1), r=Leg(.066, .090, 10, 10, -.02, .024), L=AKIMBO.move(x=.05, y=-.06, z=.03), R=Arm("chest", (.215, -.130, .200), (1, -1, -.2), (-.3, .3, .9), (-.7, -.6, .1), SOFT, 3)), go=True), K(2.45, s), lag=dict(arms=.02, grips=.03))
