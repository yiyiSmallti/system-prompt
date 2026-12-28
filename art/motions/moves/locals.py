"""坐着做自己事的街坊：钓鱼、织毛线、摇蒲扇、打游戏、练琴，和坐不住的小孩。动得少，一圈里只出一两件小事。"""
from k import *


def local(name, sex, face="neutral", **k): return move(name, sex=sex, who="crowd_boy_a" if sex == "m" else "crowd_girl_b", seat=True, on=("chair",), face=face, **k)

def grab(b, held, at, q, elbow):
    """要 held 握着的那一处在 at、朝向 q（y 是它的竖轴，z 是它的正面），倒推拿着它的右手。"""
    h = mul(q, inv(euler(*held.turn))); f, p = turn(h, Y), turn(h, Z)
    return Arm("root", tuple(V(*at) - turn(h, V(*held.spot(b.sex))) - f * .085 - p * .012), elbow, tuple(f), tuple(p), b.grip(held.id))

def both(b, p, held, at, q, elbow, other):
    """两只手握着 held：右手拿到位，左手凑过去。"""
    return b.join(p.but(R=grab(b, held, at, q, elbow)), held, other, on="root")


ROD = Take("fishing_rod")
def rod(b, p, at, yaw, up=40, elbow=(1, -.8, -.5), other=(.5, -1, -.8)):
    """竿子抬 up 度，往右偏 yaw 度。"""
    return both(b, p, ROD, at, euler(90 - up, yaw, 0), elbow, other)

# 钓鱼：靠着盯浮漂，挑一下竿尖；困了，左手离开竿子掩着嘴打哈欠；打到一半浮漂好像动了，往前一凑，手还停在下巴边上；没有，背一弯肩膀一塌，手翻过来软在腿上，慢慢靠回去。
@local("SitFish", "f", ((0, "neutral"), (2.6, "sleepy"), (3.4, "sigh"), (4.85, "surprised"), (6.9, "down"), (9.3, "neutral")), pose="sit_fish", held=[ROD])
def sit_fish(b):
    a = rod(b, b.sit.but(pelvis=(-6, 6, 0), spine=(0, 4, -1), head=(6, 11, 5)), (.055, .735, .262), 24)
    flick = rod(b, a.but(spine=(1, 4, -1), head=(5, 12, 4)), (.055, .748, .254), 24, 47)
    yawn = a.but(pelvis=(-6, 6, 0), spine=(-1, 1, 1), head=(7, -6, -7), L=Arm("head", (.082, -.050, .128), (.7, -1, 0), (-.75, .55, -.10), (-.10, .10, -1), Grip(.12, .16, .21, .28, .2, .65, -.6), 6))
    bite = rod(b, a.but(hips=(.004, -.377, -.030), pelvis=(12, 6, 0), spine=(31, 8, 0), head=(2, 14, 4)), (.085, .750, .410), 22, 34, (1, -.8, -.4)).but(L=Arm("head", (.078, -.110, .106), (.6, -1, -.2), (-.55, .82, .05), (-.40, -.10, -.9), Grip(.30, .36, .43, .50, .25, .4, -.55), 5))
    none = rod(b, a.but(pelvis=(-9, 5, 0), spine=(25, 3, 4), head=(15, 2, -10)), (.075, .672, .290), 24, 28).but(L=Arm("root", (.102, .592, .086), (.4, -.2, -1), (-.36, -.03, .92), (-.42, .88, .10), Grip(.26, .32, .39, .47, .26, .35, -.5), -5))
    off = a.but(spine=(3, 3, 0), head=(9, 3, -1), L=Arm("root", (.130, .735, .235), (.6, -1, -.5), (-.55, .55, .62), (-.45, -.40, -.80), LOOSE, 3))
    back = a.but(pelvis=(-3, 5, 0), spine=(7, 4, 0), head=(9, 8, -1), L=Arm("root", (.108, .628, .128), (.5, -.8, -.8), (-.50, -.16, .85), (-.60, .72, -.35), LOOSE))
    return Loop(12, [K(0, a), K(1.2, a), K(1.42, flick, "out"), K(1.75, rod(b, a, (.055, .733, .264), 24, 38)), K(2.1, a), K(2.95, a.add(spine=(3, 0, 1), head=(6, -3, 2))), K(3.25, off, go=True), K(3.65, yawn), K(4.55, yawn.add(spine=(-3, 0, 0), head=(-5, 0, -1), shrug=2)),
                     K(4.88, yawn.add(spine=(3, 2, 0), head=(-2, 9, 4))), K(5.28, bite.add(spine=(3, 0, 0), head=(-3, 0, 0))), K(5.6, bite), K(6.0, bite.add(spine=(2, 1, 0), head=(-1, 1, 1))), K(6.45, bite.add(spine=(2, 0, 0), head=(1, 2, 2))), K(7.05, none), K(7.9, none.add(spine=(2, 0, 0), head=(1, 0, -2), shrug=-2)), K(8.7, none), K(9.35, back, go=True), K(10.1, a)], alive(.7))

# 男生（大爷）那份：弓着背、两肘架在腿上盯；直起身来握拳掩着嘴打哈欠；忽然两手抓住竿子往前一扑，右脚跟踮起来；没有，左手一松搭在膝上，竿子塌下去，头歪到一边，慢慢弓回原样。
@local("SitFish", "m", ((0, "neutral"), (3.2, "sigh"), (4.85, "surprised"), (6.9, "down"), (9.3, "neutral")), pose="sit_fish", held=[ROD])
def sit_fish_m(b):
    lean = dict(elbow=(.7, -1, -.35), other=(1.2, -1, -.45))
    a = rod(b, b.sit.but(hips=(0, -.377, -.045), pelvis=(20, 2, 0), spine=(54, 4, 1), head=(4, 8, -4), l=Leg(.190, .305, 28, 14, .37), r=Leg(.135, .205, 8, 29, .27)), (.056, .580, .486), 12, **lean)
    flick = rod(b, a.but(spine=(53, 4, 1), head=(3, 9, -4)), (.058, .598, .478), 12, 47, **lean)
    yawn = rod(b, a.but(hips=(0, -.377, -.050), pelvis=(-5, 2, 0), spine=(5, 2, 2), head=(-10, -2, -5)), (.110, .685, .345), 12, elbow=(.5, -1, -.6)).but(L=Arm("head", (.068, -.044, .134), (.7, -1, .1), (-.84, .54, .04), (-.20, -.22, -.95), Grip(.90, .94, .98, 1, .75, .9, 1), 5))
    bite = rod(b, a.but(hips=(0, -.372, 0), pelvis=(26, 2, 0), spine=(44, 5, 0), head=(-6, 9, -2), r=a.r.but(heel=34)), (.090, .690, .560), 14, 34, elbow=(.7, -1, -.4), other=(.9, -.9, -.3))
    none = rod(b, a.but(pelvis=(8, 2, 0), spine=(43, -3, 4), head=(17, -6, 10)), (.085, .585, .440), 16, 20, elbow=(.7, -1, -.4)).but(L=Arm("root", (.172, .576, .362), (.4, -1, -.6), (-.24, -.70, .67), (-.10, -.66, -.74), Grip(.22, .28, .34, .41, .28, .5, -.5), -6))
    off = rod(b, a.but(hips=(0, -.377, -.050), pelvis=(4, 2, 0), spine=(24, 3, 1), head=(4, 3, -4)), (.085, .665, .410), 12, elbow=(.5, -1, -.6)).but(L=Arm("root", (.150, .780, .330), (.7, -1, -.4), (-.50, .60, .62), (-.55, -.35, -.75), SOFT))
    drop = rod(b, a.but(hips=(0, -.376, -.035), pelvis=(8, 2, 0), spine=(18, 4, 0), head=(-6, 6, -3)), (.100, .720, .420), 13, 36, elbow=(.5, -1, -.6)).but(L=Arm("root", (.105, .790, .340), (.8, -1, -.3), (-.55, .10, .83), (-.55, -.60, -.55), SOFT))
    return Loop(12, [K(0, a), K(1.5, a), K(1.72, flick, "out"), K(2.05, rod(b, a, (.056, .578, .488), 12, 38, **lean)), K(2.4, a), K(2.75, a.add(head=(4, -2, 0))), K(3.1, off, go=True), K(3.55, yawn), K(4.5, yawn.add(spine=(-3, 0, 0), head=(-4, 0, -1), shrug=2)),
                     K(4.95, drop, go=True), K(5.2, bite), K(5.8, bite.add(spine=(2, 0, 0), head=(-2, 1, 0))), K(6.4, bite), K(7.0, none), K(7.9, none.add(spine=(2, 0, 0), head=(1, 0, 1))), K(8.8, none), K(10.0, a)], alive(.7))


KNIT = Take("knitting")
def knit(b, p, at, tip, roll=7, yaw=-6):
    """围巾挂在两根针上：at 是两根针交叉的地方，tip 下摆往前甩多少度，roll 右边低，yaw 往右转。"""
    return both(b, p, KNIT, at, euler(-tip, yaw, -roll), (.4, -1, -.9), (.9, -1, -.6))

# 织毛线：两脚偏在一边，弓着背拢着手里的活，两根针带着两只手一挑一挑；织一会儿举到亮处，围巾斜着歪头看看，搁回腿上，身子转过去瞧一眼街上，手里又挑起来，再低头织。
@local("SitKnit", "f", ((0, "gentle"), (3.9, "happy"), (6.3, "gentle")), pose="sit_knit", held=[KNIT])
def sit_knit(b):
    s = b.sit.but(pelvis=(0, 2, 0), spine=(20, 4, 1), head=(10, 0, 4), l=Leg(-.050, .200, 3, 20, .03), r=Leg(.112, .290, 8, 0, -.26))
    low, lap = (V(-.012, .752, .240), 28, 10, -5), (V(-.020, .712, .222), 35, 8, -12)
    show, road = s.but(pelvis=(-4, -2, 0), spine=(8, -8, -2), head=(4, -6, -8)), s.but(pelvis=(-4, -3, 0), spine=(8, -14, 0), head=(-6, -30, 5))
    def pick(t, p, at=low):              # 一针 .7 秒，来回各半：右针挑起来，再压下去
        up = round(t / .35) % 2; c, tip, roll, yaw = at; return K(t, knit(b, p, c + V(.003, .008, .004) * up, tip - 3 * up, roll - 3 + 6 * up, yaw + 2 - 5 * up).add(gripR=(.12 * up, .06 * up, 0, 0, .06 * up, 0, 0)), go=True)
    return Loop(10.5, [*(pick(.35 * i, s) for i in range(10)), K(3.75, knit(b, s.add(head=(-3, 0, 0)), *low)), K(4.4, knit(b, show, (-.020, .905, .285), 9, 16, -8)), K(5.1, knit(b, show.add(head=(0, 2, -3)), (-.020, .908, .287), 7, 9, -5)), K(5.7, knit(b, show.add(head=(1, 0, 2)), (-.020, .903, .285), 9, 17, -10)),
                       K(6.3, knit(b, road.but(head=(4, -10, 0)), *lap)), K(7.0, knit(b, road, *lap)), *(pick(.35 * i, road.add(head=(0, -.5 * (i - 19), 0)), lap) for i in range(21, 24)), *(pick(.35 * i, s) for i in range(25, 30))], alive(.6))


FAN = Take("paper_fan_shop", turn=(0, 0, 64))          # 目录里是直直捏着；摇起来要柄斜着穿过掌心，手腕才不折
def fan(b, p, at, y, z, elbow=(.8, -1, -.4)): return p.but(R=grab(b, FAN, at, look(V(*z), V(*y)), elbow))

# 大爷乘凉：弓着背，左手撑在膝头上，左脚蹬出去、右脚收到椅子底下，右手摇蒲扇；停一停，直起身子伸长胳膊拿扇子指一下远处，又接着摇。
@local("SitFan", "m", ((0, "gentle"), (1.6, "relief"), (4.2, "smile"), (7.4, "gentle")), pose="sit_fan", held=[FAN])
def sit_fan(b):
    s = b.sit.but(hips=(0, -.377, -.045), pelvis=(0, 3, 1), spine=(32, 6, -5), head=(-4, 0, -4), l=Leg(.205, .340, 32, 0, .46), r=Leg(.108, .150, 6, 24, .27), L=Arm("root", (.232, .607, .213), (1, -.05, -.45), (-.28, -.39, .88), (-.06, -.91, -.42), Grip(.17, .16, .17, .20, .25, .45, -.8), 5))
    a, i, o = fan(b, s, (.150, .735, .220), (-.42, .90, .12), (-.60, .10, -.80)), fan(b, s, (.120, .740, .200), (-.62, .78, 0), (-.30, .05, -.95), (.9, -1, -.3)), fan(b, s, (.185, .735, .240), (-.16, .96, .22), (-.85, .10, -.50))
    far = fan(b, s.but(spine=(14, 18, 0), head=(-6, 26, 2)), (.350, .912, .335), (.62, .42, .66), (-.68, .64, .24), (.8, -1, -.3))
    def swing(*ts):                      # 一秒一个来回；摇到 1–3.5 秒，身子跟着眼睛往左边街上转过去再转回来
        for t in ts: h = max(0, 1 - ((t - 2.25) / 1.4) ** 2); yield K(t, (o if round(t * 2) % 2 else i).add(spine=(0, -7 * h, 0), head=(0, -15 * h, 3 * h)), go=True)
    return Loop(10, [*swing(0, .5, 1, 1.5, 2, 2.5, 3, 3.5), K(4.1, i), K(4.6, a.but(head=(1, 12, -1))), K(5.2, far, "over"), K(5.45, far.add(R=(0, -.018, .006))), K(5.7, far), K(5.95, far.add(R=(0, -.014, .006))), K(6.5, far.add(head=(3, -4, 0))), K(7.1, a.add(head=(2, 4, 0)), go=True), *swing(7.5, 8, 8.5, 9, 9.5)], alive(.6), rock(5, head=(4, 0, 0)))


PAD = Take("gamepad")
def pad(b, p, at, up=30, roll=5, yaw=0, elbow=(.6, -1, -.5), other=(.6, -1, -.5)):
    """手柄：按键朝着脸，up 是前沿抬多少度，roll 往右边歪，yaw 往右转。"""
    wrap = 0, .04, .15, .18, 0, 0, 0     # 目录里的握法无名指小指是翘着的，绕到握把底下去
    return both(b, p, PAD, at, mul(euler(0, yaw, -roll), euler(up - 90, 180, 0)), elbow, other).add(gripR=wrap, gripL=wrap)

def thumbs(*at):
    """两根拇指轮着按：时刻一串，单数右手、双数左手。"""
    press = (0, 0, 0, 0, .26, .22, 0); return pulse(at[::2], .13, gripR=press), pulse(at[1::2], .13, gripL=press)

PRESS = .15, .32, .46, .70, .78, 1.05, 1.18, 1.36, 1.6, 1.9, 2.1, 2.3, 2.42, 2.62, 2.8, 3.0, 3.3, 3.45, 3.7, 3.85, 3.95, 4.15, 4.3, 4.5, 4.62, 4.85

# 打游戏：两脚偏在一边，捧着手柄，拇指按得飞快；过弯时上身和手柄一起往右歪，再往左歪得更狠；快过关了，手柄端到胸口、耸着肩憋住气；过了，往后一塌，松拳按着胸口，手柄搁在腿上，又接着打。
@local("SitGame", "f", ((0, "focus"), (3.4, "scared"), (5.9, "relief"), (7.4, "focus")), pose="sit_game", held=[PAD])
def sit_game(b):
    s = b.sit.but(hips=(.002, -.377, -.040), pelvis=(6, -4, -1), spine=(20, -8, 4), head=(3, -5, 7), l=Leg(.118, .290, 8, 0, -.26), r=Leg(-.050, .190, 2, 24, .03)); near = (.15, -1, -.8), (.8, -1, -.35)
    a = pad(b, s, (-.016, .724, .270), 35, 10, -8, *near)
    right = pad(b, s.but(pelvis=(6, 4, 4), spine=(17, 5, 14), head=(3, -2, 12)), (.075, .745, .285), 30, 26)
    left = pad(b, s.but(pelvis=(6, -4, -5), spine=(20, -6, -18), head=(2, 3, -16)), (-.090, .755, .285), 30, -30)
    gasp = pad(b, s.but(pelvis=(2, 2, 0), spine=(7, 7, -3), head=(-3, -5, -5), l=s.l.but(heel=16), r=s.r.but(heel=38)), (.016, .838, .236), 62, -8, 6, (.7, -1, -.3), (.2, -1, -.6)).add(shrug=7)
    phew = pad(b, s.but(hips=(.002, -.377, -.030), pelvis=(-24, 3, 0), spine=(4, 5, 5), head=(12, -8, 13)), (.088, .598, .210), 14, 10, -10).add(shrugR=-7).but(L=Arm("chest", (.016, -.125, .176), (1, -.8, .05), (-.72, .66, .16), (.10, -.05, -1), Grip(.60, .66, .72, .78, .5, .8, .1), -9))
    off = a.but(spine=(12, 1, 0), head=(0, -1, 2), L=Arm("chest", (.090, -.170, .205), (1, -.9, -.3), (-.72, .45, .50), (-.45, .05, -.90), LOOSE, 5))
    return Loop(9.5, [K(0, a), K(1.4, a.add(spine=(2, 0, 0), head=(1, 1, 0))), K(1.75, pad(b, s.but(spine=(20, -8, -3), head=(3, -4, 0)), (-.030, .727, .272), 35, 2, -8, *near)), K(2.2, right, "out"), K(3.0, right.add(spine=(1, 0, 2), head=(0, 0, 1))), K(3.6, left), K(4.5, left.add(spine=(1, 0, -2), head=(0, 0, -2))), K(5.1, a.add(spine=(2, 0, 0), head=(-1, 0, 0))),
                      K(5.55, gasp), K(5.7, gasp.add(shrug=1)), K(6.25, phew), K(7.15, phew.add(head=(2, 1, 1), spine=(-1, 0, 0))), K(7.62, off, go=True), K(8.05, a)], alive(.6), *thumbs(*PRESS, 8.1, 8.24, 8.4, 8.5, 8.72, 8.86, 9.05, 9.2))

# 男生那份：两肘架在腿上打，右脚缩在椅子底下踮着；憋着气端起手柄；过关以后滑下去瘫在椅背上，左脚蹬出去，左手垂在椅子边，头往后一歪出一口气。
@local("SitGame", "m", ((0, "focus"), (3.4, "scared"), (5.9, "relief"), (7.4, "focus")), pose="sit_game", held=[PAD])
def sit_game_m(b):
    s = b.sit.but(hips=(0, -.377, -.030), pelvis=(19, 2, 0), spine=(54, 10, 2), head=(1, 1, -8), l=Leg(.195, .310, 26, 17, .37), r=Leg(.135, .125, 12, 34, .31)); rest = (.9, -1, -.25), (.6, -1, -.3)
    a = pad(b, s, (.030, .590, .440), 32, -12, 4, *rest)
    right = pad(b, s.but(pelvis=(12, 4, 5), spine=(36, 6, 16), head=(2, -2, 14)), (.095, .665, .420), 30, 28)
    left = pad(b, s.but(pelvis=(12, -4, -5), spine=(38, -6, -20), head=(0, 3, -17)), (-.105, .675, .420), 30, -32)
    gasp = pad(b, s.but(pelvis=(4, 2, 0), spine=(17, 8, -3), head=(-7, -3, -5), l=s.l.but(heel=26), r=s.r.but(heel=38)), (.022, .785, .315), 50, -9, 6, (.8, -1, -.3), (.3, -1, -.6)).add(shrug=8)
    phew = pad(b, s.but(hips=(.006, -.377, .030), pelvis=(-24, -2, -2), spine=(-13, -6, -6), head=(-20, -12, 10), l=Leg(.215, .455, 32, -6, .40), r=s.r.but(heel=25)), (.138, .582, .190), 9, 20, -14).but(L=b.hang.but(at=(.140, -.350, .030), fingers=(-.12, -.98, .14), shrug=-4))
    off = a.but(pelvis=(8, 0, 0), spine=(32, 1, 0), head=(2, 1, -1), L=Arm("root", (.130, .690, .310), (.6, -.8, -.7), (-.40, .05, .90), (-.35, -.88, -.25), LOOSE))
    side = Arm("root", (.290, .640, .165), (.3, -.5, -1), (-.04, -.58, .81), (-.75, -.55, -.35), LOOSE, 1)         # 左手垂下去、拿回来都绕到腿外侧
    return Loop(9.5, [K(0, a), K(1.4, a.add(spine=(2, 0, 0), head=(1, 1, 0))), K(1.75, pad(b, s.but(spine=(51, 3, -5), head=(1, 0, -11)), (-.012, .600, .436), 32, -20, 0, *rest)), K(2.2, right, "out"), K(3.0, right.add(spine=(1, 0, 2), head=(0, 0, 1))), K(3.6, left), K(4.5, left.add(spine=(1, 0, -2), head=(0, 0, -2))), K(5.0, a.add(spine=(-4, 0, 0), head=(-2, 0, 0))),
                      K(5.5, gasp), K(5.7, gasp.add(shrug=1)), K(5.98, step(gasp, phew, "l", L=side), go=True), K(6.35, phew), K(7.1, phew.add(head=(3, 1, 1), spine=(1, 0, 0))), K(7.45, step(phew, off, "l", L=side).add(R=(-.015, .050, .040)), go=True), K(7.75, off, go=True), K(8.1, a)], alive(.6), *thumbs(*PRESS, 8.1, 8.24, 8.4, 8.5, 8.72, 8.86, 9.05, 9.2))


GUITAR = Take("guitar_electric", at=(.022, .034, .010), turn=(0, 8, 8))         # 坐着弹：绕着左肩的背带转过来，琴身落在右大腿上
def lap(b, hand, elbow, fret=3):
    """b.strings 是照站着的琴摆的手，这里跟着琴一起转、一起挪。"""
    a, s, q, m = b.strings(GUITAR.id, hand, elbow, fret), {"L": "Left", "R": "Right"}[hand], euler(*GUITAR.turn), b.body.middle; side = lambda v: b.body._side(v, s); spin = lambda v: tuple(side(turn(q, side(v))))
    return a.but(at=tuple(side(turn(q, side(a.at) + m) + V(*GUITAR.at) - m)), fingers=spin(a.fingers), palm=spin(a.palm))

# 坐在沙发上练琴：低头看着指板，右手一下一下扫弦，左手三个把位来回换，左脚尖点着拍子，抬头朝街上笑一笑手里也没停；停下来，左手去拧弦钮，侧着耳朵听，拨两下，准了，接着弹。
@local("SitGuitar", "m", ((0, "gentle"), (2.0, "smile"), (3.5, "gentle"), (5.7, "think"), (8.0, "smile"), (9.4, "gentle")), pose="sit_guitar", held=[GUITAR])
def sit_guitar(b):
    R, down, off, beat = lap(b, "R", (1, -.55, 0)), V(-.21, -.97, .12), V(.15, .09, .98), .3125          # down 顺着琴面往下，off 离开琴面：手腕抬高一点，小臂才压在琴边上面
    def hand(k): return R.but(at=tuple(V(*R.at) + down * (.011 * k - .024) + off * .012), fingers=tuple(V(*R.fingers) + down * .25 * k), grip=Grip(*(R.grip.row() + ((-.14 * k,) * 5 + (0, 0)))))
    def neck(fret, grip=Grip(.46, .50, .54, .58, .35, .70, -.40)): L = lap(b, "L", (.1, -1, -.15), fret); return L.but(at=tuple(V(*L.at) + V(0, .014, .004)), grip=grip)          # 手掌贴着琴颈底下，四指绕上来按弦
    s = b.sit.but(hips=(0, -.377, -.010), pelvis=(-4, 0, 0), spine=(15, 3, 2), head=(3, -17, 5), l=Leg(.165, .345, 22, 0, .28), r=Leg(.112, .222, 10, 14, .22), L=neck(5), R=hand(-1))
    def play(i):                         # 每拍两下：往下扫、往上带；换把位前手指先松开；弹到 1.9–3.3 秒抬头看着街上，手里接着弹
        street = min(1, max(0, 1.8 * (1 - ((i * beat - 2.6) / 1.1) ** 2))); L = neck((5, 7, 5, 6)[i // 4 % 4], *[Grip(.22, .24, .24, .24, .20, .70, 0)] * (i % 4 == 3))
        return K(i * beat, s.but(L=L, R=hand(1 if i % 2 else -1)).add(spine=(-5 * street, 5 * street, -street), head=((1.6 if i % 2 else -.8) - 9 * street, 29 * street, 1.5 * math.cos(i * math.pi / 8) + street)), go=True)
    def tap(t, T): return dict(l=dict(heel=-10 * max(0, wave(t, T, 16, .25)) * (t < 4.8 or t > 8.6)))         # 脚跟不离地，往下扫的那一下脚尖落地
    tune = s.but(pelvis=(-4, -3, 0), spine=(9, -8, -4), head=(5, -32, -9), L=Arm("chest", (.370, -.105, .153), (.5, -1, -.3), (.33, .86, .38), (-.53, -.16, .83), Grip(.42, .55, .62, .68, .42, .80, -.4)))
    over = tune.L.but(at=(.314, -.228, .135), fingers=(.75, .40, .41), palm=(-.60, .53, .51), grip=LOOSE)          # 从琴颈底下绕到弦钮后面
    return Loop(10, [*(play(i) for i in range(16)), K(5.3, s), K(5.65, s.but(head=(6, -20, -3), L=over), go=True), K(6.05, tune), K(7.0, tune.add(head=(-1, 0, -3))), K(7.7, tune.add(head=(3, 2, 3))), K(8.1, s.but(L=over), go=True), K(8.45, s), *(play(i) for i in range(28, 32))],
                alive(.5), tap, pulse((6.4, 7.25), .24, R=tuple(down * .022 - off * .020), gripR=(-.28,) * 5 + (0, 0)), pulse((6.75, 7.55), .32, gripL=(.10, 0, 0, 0, .15, -.08, 0)))


# 小孩坐着：两手撑在椅沿，两条腿离开地面一前一后地晃；看见左边有好玩的，整个人歪过去，腿也忘了晃；低头看看自己的脚，又扭到右边张望，等不及了，腿快快地晃两下，坐不住。
@move("Sit_child", who="deepseek", seat=True, on=("chair",), face=((0, "neutral"), (.8, "excited"), (3.4, "neutral"), (4.2, "pout"), (5.9, "think"), (8.4, "neutral")))
def sit_child(b):
    edge = lambda x, z, turn: Arm("root", (x, .525, z), (.25, .1, -1), (turn, -.74, .66), (-.35, -.66, -.66), Grip(.40, .46, .52, .58, .1, .1, -.45), 3)
    s = b.sit.but(hips=(0, -.377, -.030), pelvis=(7, 3, 0), spine=(18, 6, 2.5), head=(-2, -3, -7), L=edge(.166, .146, .05), R=edge(.178, .058, .30)); rest = b.body.rest; ankle, toe = rest["RightFoot"], rest["RightToes"]; shin = float(np.linalg.norm(rest["RightLowerLeg"] - ankle))
    def dangle(deg, x, yaw):             # 小腿垂着，绕着膝盖往前荡 deg 度，脚尖微微勾着；倒推脚掌在哪
        a, heel = math.radians(deg), 2 - deg; q = about(heel, X); ball = V(0, .505 - shin * math.cos(a), .33 + shin * math.sin(a)) - turn(q, V(0, ankle[1] - toe[1], ankle[2] - toe[2])); back = V(0, -toe[1], -.155)
        if heel < 0: ball = ball - back + turn(q, back)
        return Leg(x, float(ball[2] - toe[2]), yaw, heel, -.14, float(ball[1] - toe[1]))
    def swing(t, T):
        near = lambda at, wide: math.exp(-((t - at) / wide) ** 2); u = min(1, max(0, (t - 6.2) / 1.8)); a = 2 * math.pi * (8 * t / T + u * u * (3 - 2 * u))         # 6.2–8 秒里多晃一个来回
        k = 20 * (1 - .7 * near(1.7, .55) - .6 * near(4.9, .9) + .35 * near(7.1, .7)); mid = max(23, 3 + k); return dict(l=dangle(mid + k * math.cos(a), .050, 2), r=dangle(mid - 1 - k * math.cos(a - .1 * math.pi), .046, 4))
    left = s.but(hips=(-.006, -.377, -.030), pelvis=(9, -4, -2), spine=(16, -12, -5), head=(-4, -34, -9), R=edge(.170, .085, .30).but(shrug=-4))
    right = s.but(hips=(.006, -.377, -.030), pelvis=(9, 4, 2), spine=(20, 12, 5), head=(-4, 36, 10), L=edge(.164, .150, .05).but(shrug=-4)); feet = s.but(spine=(26, 0, 2), head=(17, 4, -6))
    return Loop(9.6, [K(0, s), K(.5, s), K(1.0, left), K(2.6, left.add(head=(1, -4, -2))), K(3.6, s.add(head=(4, -5, 1))), K(4.3, feet), K(5.3, feet.add(head=(1, -3, 2))), K(6.1, right), K(8.0, right.add(head=(-1, 4, 2))), K(8.8, s)], alive(.6), rock(8, hips=(.004, 0, 0), spine=(0, 0, .8)), swing)
