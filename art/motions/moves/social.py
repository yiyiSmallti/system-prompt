"""跟人打交道的小动作：招手、请、连连摆手、敬礼、击掌、头晕、侧耳听。大家共用，从 b.stand 起、回到那里；一只手能演的，另一只手从头到尾不动。
身子前倾、转过去的几段，垂着的左手跟着往后、往外让一点（L.move），胳膊相对身子才是没动的。"""
from k import *

EASY = Grip(.05, .08, .13, .19, .12, .25, .15)       # 摊开的手：伸着，但一根比一根松
WIDE = Grip(.04, .05, .08, .13, .06, .05, .45)       # 张开五指
PAIR = Grip(.03, .05, 1, 1, .95, 1, -.6)            # 食指中指并拢伸直，另外三指握死
WARD = Grip(.08, .12, .18, .26, .12, .20, .28)       # 挡着别人的手：张着，不撑满


# 招手叫人过来：小臂竖在脸旁边不怎么动，手腕带着手往前、往下扣两下，手心朝下，第二下扣得深一点停住；身子往前探着，歪头笑。
@move("Beckon", act="beckon", who="claude", face="smile")
def beckon(b):
    s = b.stand.but(L=b.stand.L.move(z=-.05))
    out = Arm("chest", (.288, .160, .172), (.15, -1, -.42), (.16, .90, .40), (-.04, -.40, .92), EASY, 3)
    paw = out.but(at=(.292, .132, .206), fingers=(.50, .38, .78), palm=(.20, -.91, .34), grip=Grip(.24, .31, .38, .46, .25, .75, .1))
    p = s.but(spine=(11, 0, -3), head=(-3, 0, 5), R=out); q = s.but(spine=(13, 4, -2), head=(1, 0, 6), R=paw)
    deep = q.but(spine=(14, 7, -2), head=(4, 0, 7), R=paw.but(at=(.292, .112, .230), fingers=(.52, .30, .80), palm=(.20, -.94, .24), grip=Grip(.34, .40, .47, .54, .30, .80, .1)))
    way = s.but(spine=(4, 0, -1), head=(0, 0, 4), R=Arm("chest", (.265, -.120, .205), (.4, -1, -.3), (.15, .25, .95), (-.12, -.96, .27), LOOSE))
    return Keys(K(0, b.stand), K(.17, way, go=True), K(.42, p), K(.52, p.add(R=(0, .004, .002))), K(.68, q), K(.88, p.add(R=(-.003, -.004, -.004)), go=True), K(1.05, deep), K(1.36, deep.add(spine=(-1, 0, 0), head=(-3, 0, 1), R=(.002, .006, 0))), K(1.62, way.but(head=(0, 0, 3)), go=True), K(1.92, b.stand), lag=dict(arms=.02, grips=.06))


# 请：手先从身前兜过来，划一道弧往旁边一引，掌心朝上摊开，另一只手贴在身前，微微欠身看着客人；再转头看一眼那边，回过来。
@move("Invite", act="invite", who="claude", face="smile")
def invite(b):
    s = b.stand
    rest = Arm("chest", (.036, -.176, .165), (1, -.8, 0), (-.95, -.19, -.13), (-.12, .05, -1), Grip(.16, .21, .27, .33, .90, .7))
    open_ = Arm("shoulder", (.285, -.185, .150), (.2, -1, -.7), (.90, -.06, .43), (-.15, .82, .55), EASY)
    mid = s.but(spine=(6, -7, 0), head=(4, -4, 4), R=Arm("chest", (.060, -.195, .245), (1, -.8, -.2), (-.62, .10, .78), (-.55, .45, -.70), EASY), L=rest.move(x=.05, y=-.03, z=.03))
    show = s.but(spine=(14, 10, 0), head=(4, -4, 5.5), R=open_, L=rest); there = show.but(spine=(13, 15, 0), head=(6, 30, 3), R=open_.move(x=.018, y=.008))
    back = show.but(spine=(13, 9, 0), head=(3, -2, 5))
    return Keys(K(0, s), K(.28, mid, go=True), K(.68, show, "out"), K(1.06, show.add(spine=(1.5, 0, 0), head=(1, 0, 1), R=(0, -.008, 0))), K(1.34, there), K(1.58, there.add(head=(1, 1, 0), R=(0, -.006, 0))), K(1.88, back), K(2.36, s), K(2.45, s), lag=dict(head=.04, arms=.07))


# 不不不：耸着肩往后一缩，两只手挡在胸前飞快地里外摆，左手比右手低、慢半拍，头跟着摇；最后右手护在脸旁边、左手挡在胸口，脸往一边躲。
@move("NoWay", act="no_way", who="claude", face="surprised")
def no_way(b):
    s = b.stand; T0, beat = .36, .28
    palm = lambda x, y, z, tilt, fwd=.42, el=.45, side=.12: Arm("chest", (x, y, z), (el, -1, -.42), (tilt, 1, fwd), (-side, -fwd, 1), WARD, 10)
    def at(u, k=1):                                                                 # u 摆到第几个来回，k 摆多大
        r, l = k * math.cos(2 * math.pi * u), k * math.cos(2 * math.pi * (u - .18))
        return s.but(spine=(-12, 3 - 2 * r, .5), head=(6, 9 * k * math.sin(2 * math.pi * (u * .75 - .1)), -4), R=palm(.120 + .045 * r, -.045, .225, -.05 + .36 * r), L=palm(.087 + .040 * l, -.125, .225, -.05 + .33 * l, .55, .60, .20))
    way = s.but(spine=(-6, 1, 0), head=(0, 2, -1), R=palm(.190, -.200, .210, .20, 4), L=palm(.150, -.240, .210, .20, 5))
    stop = s.but(spine=(-13, 6, 1), head=(6, -10, -6), R=Arm("chest", (.130, -.018, .280), (.40, -1, -.40), (-.04, .92, .39), (-.24, -.38, .89), WARD, 11), L=Arm("chest", (.055, -.146, .222), (.80, -1, -.35), (-.25, .87, .43), (-.12, -.44, .89), WARD, 9))
    waves = [K(T0 + beat * i / 4, at(i / 4, 1 - .012 * i), go=True) for i in range(1, 11)]
    return Keys(K(0, s), K(.17, way, go=True), K(T0, at(0)), *waves, K(1.32, stop), K(1.60, stop.add(spine=(2, 0, 0), head=(-1, 9, 1), R=(0, -.006, -.012), L=(0, -.004, -.010), shrug=-2)), K(2.12, s), lag=dict(head=.03, arms=.01, grips=.03))


# 俏皮地敬礼：两根手指点到眉梢，歪头一笑，往外一弹，手指斜着留在外头，头歪到另一边。
@move("Salute", act="salute", who="claude", face="grin")
def salute(b):
    s = b.stand
    up = s.but(spine=(-1, -9, -3), head=(0, 3, 8), R=Arm("head", (.192, .002, .060), (1, -.75, .15), (-.68, .72, .14), (-.20, -.38, .90), PAIR, 2))
    way = s.but(spine=(3, -3, 0), head=(2, 1, 4), R=Arm("chest", (.285, -.070, .175), (.8, -1, -.2), (.10, .80, .60), (-.55, -.45, .70), PAIR))
    off = s.but(spine=(3, -10, 3), head=(-3, -3, -9), L=s.L.move(x=.015), R=Arm("chest", (.294, .138, .206), (.12, -1, -.30), (.62, .70, .36), (-.25, -.27, .93), PAIR, 5))
    fling = off.but(spine=(5, -12, 3), R=off.R.but(at=(.330, .146, .215), fingers=(.74, .58, .36), palm=(-.22, -.28, .93)))
    return Keys(K(0, s), K(.20, way, go=True), K(.42, up), K(.72, up.add(spine=(1, 0, 0), head=(2, 0, 1), R=(-.003, 0, 0))), K(.86, fling, "out"), K(1.02, off), K(1.36, off.add(spine=(-.8, 0, 0), head=(1, 0, -1), R=(-.003, -.006, 0))), K(1.85, s), lag=dict(head=.04, arms=.02, grips=.04))


# 击掌：踮着一只脚、翘起另一只，把手举过头顶等着，往后一引，迎上去「啪」，手被震得弹回脸旁边，歪头笑着，再放下。
@move("HighFive", act="high_five", who="claude", upper=False, face="excited", hit=(.80,))
def high_five(b):
    s = b.stand
    hand = lambda x, y, z, f, el=(.7, -.6, -.3): Arm("chest", (x, y, z), el, f, (-.06, -f[2], 1), WIDE, 3)
    dip = s.but(hips=(-.008, -.022, -.004), spine=(5, 0, -1), head=(3, 0, 2), R=Arm("chest", (.245, -.130, .195), (.8, -1, -.3), (.05, .40, .92), (-.35, -.80, .50), LOOSE))
    up = s.but(hips=(-.008, .029, .006), pelvis=(2, 3, 1), spine=(-5, 9, -4), head=(-8, -4, 7), l=s.l.but(z=-.10, y=.045, heel=58, knee=-.10), r=s.r.but(heel=26), R=hand(.150, .370, .060, (.06, 1, -.05)))
    wind = s.but(hips=(-.005, -.016, -.020), pelvis=(-2, 7, 1), spine=(-9, 17, -3), head=(-6, 2, 6), l=s.l.but(knee=-.03), r=s.r.but(knee=-.12), R=hand(.215, .315, -.010, (.10, .95, -.28), (1, -.4, .05)))
    slap = s.but(hips=(-.006, .014, .040), pelvis=(6, -7, 1), spine=(10, -15, -3), head=(-9, -2, -4), l=s.l.but(heel=38), r=s.r.but(heel=14), R=hand(.155, .325, .210, (-.02, .96, .28), (.6, -1, -.2)))
    off = s.but(hips=(-.010, -.008, .008), pelvis=(3, 0, 1), spine=(-5, -5, -1), head=(-6, 2, 9), R=Arm("chest", (.225, .120, .165), (.26, -1, -.32), (.30, .94, -.06), (-.32, .10, .94), WIDE, 6))
    return Keys(K(0, s), K(.16, dip, go=True), K(.40, up), K(.50, up.add(hips=(0, .003, 0), R=(0, .006, 0))), K(.62, wind), K(.80, slap, "in"), K(1.00, off, "out"), K(1.26, off.add(spine=(1, 0, 0), head=(1, 0, 1), R=(.004, -.010, 0))), K(1.72, s), lag=dict(head=.03, arms=0, grips=.02))


# 头晕：手按住额角，身子兜着圈晃，往左一栽、踉跄一步，左手张开稳住；右膝软着站定，喘口气，把脚收回来，手才放下。
@move("Dizzy", act="dizzy", who="claude", upper=False, face="dizzy")
def dizzy(b):
    s = b.stand
    brow = Arm("head", (.150, .070, .112), (.8, -1, .2), (-.74, .66, .02), (-.50, -.54, -.68), Grip(.16, .20, .26, .32, .20, .30, .10), 2)
    wide = Leg(.180, .030, 8, 0, -.08); bal = Arm("shoulder", (.300, -.175, .085), (.3, -.5, -1), (.92, -.05, .30), (-.10, -.98, .15), Grip(.05, .08, .14, .22, .08, .05, .35), 4)
    way = s.but(spine=(4, 2, 2), head=(5, -1, 4), R=Arm("chest", (.235, -.015, .195), (1, -1, 0), (-.25, .85, .45), (-.6, -.5, -.6), LOOSE))
    a = s.but(hips=(.004, -.008, .004), pelvis=(4, 5, 2), spine=(6, 4, 5), head=(8, -2, 11), R=brow)
    c = s.but(hips=(-.022, -.008, .012), pelvis=(5, 1, -1), spine=(10, -1, -3), head=(13, -4, -4), R=brow)
    tip = s.but(hips=(-.055, -.010, .008), pelvis=(3, 1, -4), spine=(4, -6, -12), head=(5, -7, -15), l=wide.but(x=.115, z=.010, y=.055, heel=10), r=s.r.but(heel=10, knee=-.15), R=brow, L=bal.move(x=-.08, y=-.05))
    land = s.but(hips=(-.085, -.032, .010), pelvis=(5, 2, -5), spine=(9, -8, -13), head=(9, -8, -16), l=wide, r=s.r.but(heel=30, knee=-.28), R=brow, L=bal)
    hold = land.but(hips=(-.076, -.026, .012), spine=(11, -6, -8), head=(12, -5, -9), L=bal.move(x=-.03, y=-.07))
    slip = hold.but(hips=(-.060, -.020, .008), pelvis=(4, 3, -1), spine=(8, -1, -2), head=(10, -3, 0), l=Leg(.160, .030, 9, 12, -.10, .030), L=bal.move(x=-.10, y=-.12))
    ok = s.but(hips=(-.040, -.042, .000), pelvis=(6, 3, -1), spine=(9, 0, 1), head=(7, -4, 7), l=Leg(.130, .026, 4, 0, -.08), r=s.r.but(heel=12, knee=-.28), R=brow, L=s.L.but(at=(.120, -.355, .075), fingers=(.25, -.94, .24)))
    step = s.but(hips=(-.016, -.010, .004), pelvis=(4, 3, 0), spine=(4, 0, 0), head=(6, -1, 4), l=s.l.but(x=.104, z=.008, y=.040, heel=12), R=brow, L=s.L.move(x=.02))
    shut = s.but(spine=(3, -1, 0), head=(5, 0, 4), R=brow)
    return Keys(K(0, s), K(.20, way, go=True), K(.44, a), K(.78, c), K(1.02, tip, go=True), K(1.18, land), K(1.44, hold), K(1.62, slip, go=True), K(1.78, ok), K(2.04, ok.add(hips=(0, .008, 0), spine=(-3, 0, 0), head=(-3, 0, 1))), K(2.20, step, go=True), K(2.38, shut), K(2.60, way.but(spine=(2, -1, 0), head=(3, 0, 3)), go=True), K(2.88, s), K(2.95, s), lag=dict(head=.05, arms=.04))


# 听：头先一偏，右手拢在耳朵边，侧着身子往前凑；听清了，抬起头，再点一下。
@move("Listen", act="listen", who="claude", face="neutral")
def listen(b):
    s = b.stand.but(L=b.stand.L.move(x=.012, z=-.105))
    way = s.but(spine=(5, -7, 1), head=(2, -16, 7), R=Arm("chest", (.255, -.040, .180), (1, -.9, -.1), (.05, .90, .42), (-.70, -.25, .65), LOOSE), L=b.stand.L.move(z=-.045))
    p = s.but(spine=(17, -20, 2), head=(4, -31, 10), R=Arm("head", (.158, -.047, -.012), (1, -.8, -.05), (-.18, .98, .04), (-.46, -.05, .88), Grip(.16, .19, .23, .29, .12, .35), 2)); near = p.but(spine=(22, -23, 2), head=(6, -33, 12))
    return Keys(K(0, b.stand), K(.26, way, go=True), K(.58, p), K(1.04, near), K(1.26, near.but(spine=(13, -17, 1), head=(-8, -18, 7))), K(1.46, near.but(spine=(17, -16, 1), head=(14, -16, 5))), K(1.68, near.but(spine=(13, -15, 1), head=(0, -15, 6))), K(1.92, way.but(head=(1, -8, 4)), go=True), K(2.28, b.stand), K(2.35, b.stand), lag=dict(head=.02, arms=.03))
