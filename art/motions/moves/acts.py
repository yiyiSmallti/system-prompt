"""大家共用的一次性动作（上半场）：点头、摇头、没问题、挥手、鞠躬、按、递、拿。
五位主角也放：只动右手，左手挂在身上不动；除了鞠躬，胯和腿都不动——游戏里只取上半身，动了也看不见。"""
from k import *

WHO = ("crowd_girl_b", "crowd_boy_a")

def start(b):
    """b.stand，左手改成挂在上胸骨上：身子怎么弯怎么转，它和身子的角度一点不变，和游戏里没用到的手一样。"""
    s, a = b.stand, b.stand.L; C = angles(s.spine); f = turn(C, Z); own = mul(inv(C), about(math.degrees(math.atan2(f[0], f[2])), Y)); flip = V(-1, 1, 1); to = lambda v: turn(own, V(*v) * flip) * flip
    return s.but(L=a.but(on="chest", at=tuple(to(a.at) + V(.110 if b.f else .118, 0, 0)), elbow=tuple(to(a.elbow)), fingers=tuple(to(a.fingers)), palm=tuple(to(a.palm))))

def tip(x, y, z, fingers, palm, grip, elbow, reach, shrug=0):
    """把指尖（reach 是手腕到指尖多远）放到地面坐标的 x y z。"""
    n = math.sqrt(sum(v * v for v in fingers)); return Arm("root", tuple(t - v / n * reach for t, v in zip((x, y, z), fingers)), elbow, fingers, palm, grip, shrug)


# 点头：下巴先往上抬一下，胸跟着点到底，回来带半下。女生慢一点、带着歪；男生干脆，歪着头随口答应。
@move("Nod", sex="fm", act="nod", head=True, in_=.05, who=WHO)
def nod(b):
    s = b.stand; d, r, q = (14, 2.5, 1) if b.f else (17, -3, .94)
    up, dn, half = s.add(spine=(-2.5, 0, 0), head=(-8, 0, 0)), s.add(spine=(6, 0, 0), head=(d, 0, r)), s.add(spine=(3, 0, 0), head=(d * .5, 0, r))
    return Keys(K(0, s), K(.15 * q, up), K(.36 * q, dn), K(.55 * q, s.add(head=(1, 0, r * .8))), K(.70 * q, half), K(.95 * q, s), K(1.0 * q, s), lag=dict(head=0, spine=.05))


# 摇头：一下比一下小，往转的那边歪，胸和领子跟着带一点。
@move("Shake", sex="fm", act="shake no refuse", head=True, in_=.05, who=WHO)
def shake_(b):
    s = b.stand; a, r = (1, 0) if b.f else (.9, -1.5)
    y = lambda t, w: K(t, s.add(spine=(1, w * .30 * a, 0), head=(3, w * a, w * .25 * a + r)), go=True)
    return Keys(K(0, s), y(.17, 20), y(.38, -15), y(.59, 9), y(.78, -4), K(1.04, s), K(1.1, s), lag=dict(head=0, spine=.05))


# 没问题：拳头先收到腰侧，一把推到脸前边，手腕一翻大拇指朝上，肩和身子跟着送过去；冲过一点，弹回来停住。
@move("Yes", sex="fm", act="yes thumbsup ok", face="smile", who=WHO)
def yes(b):
    s = start(b)
    if b.f:
        up = s.but(spine=(9, -19, -1), head=(-1, 3, 9), R=Arm("chest", (.345, .060, .195), (.4, -1, -.3), (-.22, 1, .62), (-1, .1, -.35), THUMB, 4))
        wind = s.but(spine=(-1, 4, 0), head=(-1, 1, 0), R=Arm("chest", (.205, -.165, .060), (.5, -1, -.8), (-.25, .35, 1), (-.45, -1, .3), FIST, 2))
    else:
        up = s.but(spine=(8, -20, -1), head=(-6, 2, 9), R=Arm("chest", (.370, .055, .210), (.4, -1, -.3), (-.20, 1, .62), (-1, .1, -.30), THUMB, 3))
        wind = s.but(spine=(-2, 5, 0), head=(0, 0, 0), R=Arm("chest", (.215, -.185, .055), (.5, -1, -.8), (-.2, .3, 1), (-.45, -1, .3), FIST, 2))
    return Keys(K(0, s), K(.23, wind), K(.42, up.add(spine=(3, -3, 0), head=(-2, 0, 1), R=(0, 0, .006))), K(.57, up), K(.77, up.add(head=(3, 0, 1), R=(0, -.005, .003))), K(1.14, up.add(spine=(-.5, 0, 0), head=(0, 0, 1.5), R=(0, -.009, 0))), K(1.60, s), K(1.66, s), lag=dict(arms=.02, grips=.02))


# 挥手：女生手在脸旁，只晃手腕；男生举高，从胳膊肘往外随便甩两下，第二下只甩一半。头歪向挥手那边，身子让开。
@move("Wave", sex="fm", act="wave hello bye greet", in_=.22, face="smile", who=WHO)
def wave_(b):
    s = start(b)
    if b.f:
        p = s.but(spine=(2, -5, -2), head=(0, 3, 11)); R = lambda f: Arm("chest", (.245 + f * .035, .090, .130), (.40, -1, -.25), (f, 1, .12), (0, -.12, 1), Grip(.08, .13, .20, .28, .12, .15, .35), 7)
        way = s.but(spine=(1, -2, -1), head=(0, 1, 3), R=Arm("chest", (.190, -.170, .200), (.5, -1, -.3), (-.1, .4, 1), (-.7, -.6, .3), LOOSE, 3)); back = way.but(R=way.R.but(at=(.215, -.150, .190), fingers=(.1, .5, 1), palm=(-.3, -1, .4)))
        a, c, rest = p.but(R=R(.38)), p.but(R=R(-.15)).add(head=(0, 0, -1.5)), p.but(R=R(.24))
        return Keys(K(0, s), K(.21, way, go=True), K(.40, a), K(.56, c, go=True), K(.72, a, go=True), K(.88, c, go=True), K(1.06, rest), K(1.24, rest.add(head=(1, 0, 1))), K(1.45, back, go=True), K(1.72, s), K(1.78, s), lag=dict(head=.02, arms=.03, grips=.06))
    p = lambda x, y, z, f, r, g=Grip(.05, .08, .13, .20, .10, .20, .15), up=.08: s.but(spine=(0, -8, r), head=(-1 + r * .7, 2, 4 - r), R=Arm("chest", (x, y, z), (.20, -1, -.30), (f, 1, up), (0, -.1, 1), g, 4))      # 肘不动，小臂甩
    way = s.but(spine=(0, -2, -1), head=(-1, 0, 2), R=Arm("chest", (.260, -.120, .200), (.9, -1, -.3), (0, .5, 1), (-.6, -.6, .4), LOOSE, 2)); back = way.but(R=way.R.but(at=(.285, -.110, .180), fingers=(.1, .5, 1), palm=(-.3, -1, .4)))
    rest = p(.395, .095, .155, .42, -5); loose = p(.397, .091, .159, .46, -5, Grip(.10, .15, .22, .30, .15, .25, .10), .28).add(head=(1, 0, 1))
    return Keys(K(0, s), K(.23, way, go=True), K(.43, p(.325, .115, .165, -.08, -4)), K(.64, p(.425, .075, .150, .62, -7), go=True), K(.85, p(.340, .112, .165, .05, -5), go=True), K(1.05, rest), K(1.24, loose), K(1.47, back, go=True), K(1.74, s), K(1.8, s), lag=dict(head=.02, arms=.03, grips=.07))


# 鞠躬：女生手叠到裙前，男生并脚、手贴裤缝；从胯上折下去三十度，背是平的，头跟着背。停半秒，慢慢起来，头最后抬。
@move("Bow", sex="fm", act="bow thanks sorry", upper=False, in_=.2, who=WHO)
def bow(b):
    s = b.stand
    if b.f:
        up = s.but(spine=(-1, 0, 0), head=(-1, 0, 1), R=Arm("hips", (.056, .085, .225), (1, .1, -.5), (-.46, -1, .30), (-.12, .30, -1), Grip(.10, .13, .16, .19, .8, .5, -.35), 2), L=Arm("hips", (.066, .071, .195), (1, .1, -.5), (-.56, -1, .32), (-.10, .32, -1), Grip(.10, .13, .16, .19, .7, .7, -.35), 2))
        way = s.but(R=Arm("hips", (.165, .090, .235), (1, 0, -.6), (-.3, -1, .3), (-.8, .1, -.6), LOOSE), L=Arm("hips", (.115, .074, .212), (1, 0, -.6), (-.42, -1, .3), (-.5, .2, -.8), LOOSE))      # 左手先到，右手盖上去；放开时右手先走
        dn = up.but(hips=(-.004, -.012, -.070), pelvis=(20, 1, 0), spine=(31, 0, 0), head=(33, 0, 0), R=up.R.but(at=(.056, .090, .270), fingers=(-.46, -1, .55), palm=(-.12, .55, -1)), L=up.L.but(at=(.066, .076, .240), fingers=(-.56, -1, .57), palm=(-.10, .57, -1)))      # 裙子前片还是垂着的，手跟着往前让
        return Keys(K(0, s), K(.16, way, go=True), K(.36, up), K(.44, up), K(.88, dn), K(1.42, dn.add(spine=(1, 0, 0), head=(1.5, 0, 0))), K(2.16, up), K(2.28, up.add(head=(1, 0, 1))), K(2.50, way, go=True), K(2.72, s), K(2.78, s), lag=dict(head=.07, arms=.02))
    seam = lambda x, y, z, f: Arm("root", (x, y, z), (.3, .1, -1), f, (-1, 0, -.1), Grip(.06, .08, .10, .12, .8, .3, -.35))
    up = s.but(hips=(0, -.004, 0), spine=(-2, 0, 0), head=(-2, 0, 0), both=seam(.158, .881, -.015, (-.03, -1, .02)), l=Leg(.078, -.018, 14, 0, .06), r=s.r.but(x=.078)); step = s.but(hips=(.008, -.004, .004), spine=(0, 0, 0), l=Leg(.090, .014, 16, 16, .10, .030))
    dn = up.but(hips=(0, -.012, -.078), pelvis=(18, 0, 0), spine=(31, 0, 0), head=(33, 0, 0), both=seam(.158, .857, -.045, (-.03, -1, .02)))
    return Keys(K(0, s), K(.13, step, go=True), K(.27, up), K(.38, up), K(.78, dn), K(1.30, dn.add(spine=(1, 0, 0), head=(1.5, 0, 0))), K(1.98, up), K(2.10, up), K(2.26, step, go=True), K(2.42, s), K(2.5, s), lag=dict(head=.07, spine=0, arms=0))


# 按、敲、指：眼睛先看过去，食指仰着抬到跟前顿一下，肩一送按到底，弹开，收手。男主角刘海长，男生少低几度头（d），眼睛才露得出来；拿也一样。
@move("Interact", sex="fm", act="interact use press", hit=(.52,), who=WHO)
def interact(b):
    s = start(b); d = 0 if b.f else -3; at = lambda x, y, z, f, palm, sh: tip(x, y, z, f, palm, Grip(.04, .85, .92, .97, 1, .72), (.5, -1, -.3), .154 if b.f else .171, sh)
    way = s.but(spine=(2, -4, 0), head=(9 + d, 0, 3), R=Arm("root", (.160, 1.030, .180), (.6, -1, -.5), (-.1, .1, 1), (-.7, -.8, 0), SOFT))
    ready = s.but(spine=(1, -5, 0), head=(9 + d, 0, 4), R=at(.150, 1.215, .315, (.05, 1.1, 1), (-.35, -1, 1.1), 1)); push = s.but(spine=(10, -23, 0), head=(8 + d, 1, 5), R=at(.085, 1.150, .450, (.04, .50, 1), (-.40, -1, .50), 4))
    off = push.but(spine=(5, -13, 0), R=at(.130, 1.185, .365, (.05, .95, 1), (-.35, -1, .95), 1))
    return Keys(K(0, s), K(.17, way, go=True), K(.34, ready), K(.42, ready.add(R=(.004, .006, -.012))), K(.52, push, "in"), K(.68, push.add(spine=(.8, -1, 0), R=(0, 0, .003))), K(.82, off, go=True), K(1.22, s), K(1.28, s), lag=dict(head=0, spine=0, arms=0, grips=.02))


# 递东西：掌心摊开托着，从腰前送到两人中间，肩跟着出去、微微欠身，抬脸看着对方；等人接的时候再往前送一下，像说「给你呀」；接走了手指一收，直起来。
@move("Give", sex="fm", act="give offer hand", hit=(1.2,), lent=(.2, 1.2), face="smile", who=WHO)
def give(b):
    s = start(b); at = lambda x, y, z, f, p, e: tip(x, y, z, f, p, Grip(.04, .10, .18, .28, .05, .1, .28), e, .085, 3)      # 量到掌心
    out = s.but(spine=(14, -26, 0) if b.f else (13, -26, 0), head=(-1, 2, 9) if b.f else (-2, 2, 7), R=at(.080, 1.055, .430, (.02, -.22, 1), (-.85, 1, .32), (1.0, -1, -.1)))
    way = s.but(spine=(3, -5, 0), head=(5, 0, 2), R=at(.130, 1.000, .260, (-.30, .10, 1), (-.7, .7, 0), (.6, -1, -.2)))
    taken = out.add(spine=(-2, 3, 1), head=(2, 0, -1), R=(0, .008, -.030)); taken = taken.but(R=taken.R.but(grip=Grip(.50, .56, .62, .68, .35, .6)))
    return Keys(K(0, s), K(.22, way, go=True), K(.46, out.add(spine=(1, -1, 0), R=(0, .004, .010))), K(.60, out), K(.86, out.add(spine=(1.5, -2, 0), head=(0, 0, 3), R=(0, .010, .015))), K(1.10, out.add(head=(0, 0, 1), R=(0, -.002, 0))), K(1.28, taken), K(1.68, s), K(1.74, s), lag=dict(head=0, spine=.03, arms=.05))


# 拿起来：张着拇指食指伸手过去捏住，绕一道弧举到眼睛旁边，右肩一直送在前面，扭过头歪着转看一眼，再收到身侧。
@move("PickUp", sex="fm", act="pickup take grab buy", hit=(.48,), lent=(.48, 1.78), who=WHO)
def pickup(b):
    s = start(b); d = 0 if b.f else -4; open_, pin, show = Grip(.14, .30, .42, .52, .05, .35, .15), Grip(.42, .54, .64, .74, .30, 1), Grip(.42, .38, .42, .48, .30, 1, .12)      # pin 和 show 的拇指尖正好碰着食指尖
    at = lambda x, y, z, f, p, g, e=(.8, -.8, -.3): tip(x, y, z, f, p, g, e, .14 if b.f else .155); low = lambda y, g: at(.085, y, .420, (-.10, -.40, 1), (-1, -.60, -.30), g, (1.4, -.8, -.2))
    reach = s.but(spine=(13, -19, 0), head=(14 + d, -1, 3), R=low(.955, open_)); grab = reach.but(spine=(14, -20, 0), R=low(.940, pin))
    way = s.but(spine=(8, -21, 0), head=(11 + d, 6, 0), R=at(.125, 1.180, .420, (-.2, .3, 1), (-.9, -.5, 0), pin))
    eye = at(*((.178, 1.485, .383) if b.f else (.188, 1.505, .393)), (-.20, 1, .45), (-.9, .05, .25), show, (.6, -1, -.2))
    look_ = s.but(spine=(4, -21, 0), head=(4 + d, 24, -6), R=eye); turn_ = look_.but(head=(5 + d, 25, -8), R=eye.but(fingers=(-.14, 1, .38), palm=(-.80, .05, .48)))
    tuck = s.but(spine=(3, 5, 1), head=(8 + d, 10, 2), R=Arm("hips", (.215, .070, .170), (.6, 0, -1), (0, -.75, 1), (-1, -.2, -.1), Grip(.80, .88, .94, 1, .7, .9)))
    return Keys(K(0, s), K(.36, reach), K(.48, grab), K(.68, way, go=True), K(.92, look_), K(1.18, turn_), K(1.36, turn_.add(head=(1, 0, 0), R=(0, -.004, 0))), K(1.78, tuck), K(1.88, tuck), K(2.18, s), K(2.24, s), lag=dict(head=0, spine=.03, arms=.04, grips=.03))
