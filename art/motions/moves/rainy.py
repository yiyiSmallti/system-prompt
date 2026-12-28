"""雨天的人：撑着伞站着、走着；站着拿夹板登记；站员掏怀表看一眼。"""
from k import *
from .carry import carry, feet
from .street import put

UMB = Take("umbrella_clear")
ROD = Grip(.88, .92, .94, .96, 1, .80, .75)      # 攥着伞柄，拇指压在食指中指上。手指弯过了直角，spread 的正负就是反的：正的才并拢，负的指尖岔开


# 撑着伞等人。女生：两手一上一下握着柄，右脚斜着靠在左脚后面；左脚跨到伞边，左手伸出去接雨，仰头看天，雨点落在手心里，肩膀一缩；收回来低头看看手心，再握回去。
# 男生：左手一直插着兜，右脚斜着搁在前面；左脚往前探一步，从伞沿底下仰头看天；叹口气，左脚绕到右脚前面点着，往右边街口望。
# 伞比人高多少不随身材变：手放在肩下 15 厘米，1.51 到 1.86 米的人站着、走着，头发离伞面都有 7 到 18 厘米；手再往里挪，伞杆就压着右鬓。右臂整个循环里不动，走起来借的就是它。
@carry("Umbrella", pose="umbrella", walks=True, arm="R", held=[UMB], face=((0, "gentle"), (1.5, "neutral"), (2.6, "surprised"), (3.1, "excited"), (5.6, "gentle")), boy=dict(pocket="L", face=((0, "neutral"), (4.2, "sigh"), (5.0, "neutral"))))
def umbrella(b):
    s = b.stand
    if b.f:
        at, shaft = (.165, -.148, .182), (-.035, 1, .045); R = put(b, UMB, "chest", at, (-.25, 0, .97), shaft, (.3, -1, -.5), ROD); L = put(b, Take("umbrella_clear", "L"), "chest", (-at[0], at[1] - .075, at[2] - .005), (-.92, 0, .39), (.035, 1, .045), (1, -.6, .1), ROD)
        a = s.but(hips=(-.012, -.0085, .000), pelvis=(2, -4, 1), spine=(0, -4, -.8), head=(-2, -2, 7), l=Leg(.042, .064, 10, 0, -.04), r=Leg(.056, -.032, 28, 0, .01), R=R, L=L)
        out = a.but(hips=(-.014, -.006, .024), pelvis=(1, -8, -1), spine=(-2, -14, 1), head=(-14, -32, 9), l=Leg(.104, .056, 30, 0, .06), r=Leg(.052, -.028, 8, 24, -.14), L=Arm("chest", (.330, -.040, .220), (-.12, -1, -.30), (.82, .32, .48), (-.26, .96, -.10), Grip(.10, .14, .20, .27, .12, .25, -.4), 2))
        palm = a.but(hips=(.004, -.006, -.006), pelvis=(2, -3, .4), spine=(3, -9, -.4), head=(11, -10, -8), l=Leg(.042, .045, -4, 14, -.14), r=a.r, L=Arm("chest", (.120, -.075, .225), (.35, -1, -.35), (-.82, .32, .46), (-.24, .72, -.65), Grip(.16, .20, .26, .33, .16, .30, -.45), 3))
        off, draw, back = Arm("chest", (.130, -.200, .245), (.6, -1, -.1), (-.45, -.25, .86), (-.55, .75, -.35), SOFT), Arm("chest", (.265, -.110, .265), (.3, -1, -.2), (.05, .30, .95), (-.42, .80, -.43), out.L.grip), Arm("chest", (.055, -.205, .235), (.8, -1, 0), (-.88, -.20, .43), (-.40, .30, -.86), SOFT)
        return Loop(8, [K(0, a), K(1.2, a.add(head=(-5, -3, -2))), K(1.65, step(a, out, "l", .5, L=off), go=True), K(2.1, out), K(2.6, out.add(head=(-2, 1, 1))), K(3.2, out.add(head=(8, -2, -3), L=(-.004, -.006, .004))), K(3.7, step(out, palm, "l", .5, L=draw), go=True), K(4.2, palm), K(5.5, palm.add(head=(-1, 2, 2))),
                        K(5.95, step(palm, a, "l", .5, L=back), go=True), K(6.5, a), K(7.3, a.add(head=(1, 3, -1)))], alive(.7), feet(a, ("l", 1.35, 1.95, out.l), ("r", 1.8, 2.2, out.r), ("r", 3.35, 3.75, a.r), ("l", 3.45, 4.05, palm.l), ("l", 5.8, 6.3, a.l)), pulse(2.68, .30, L=(0, -.012, 0), shrug=4, head=(0, 0, 0)))
    R = put(b, UMB, "chest", (.175, -.145, .195), (-.25, 0, .97), (-.035, 1, .025), (.3, -1, -.5), ROD)
    a = s.but(hips=(-.014, -.005, -.012), pelvis=(-2, 2, 2.4), spine=(3, 2, -2), head=(0, 5, 3), R=R, L=POCKET, l=Leg(.096, -.034, 8, 0, .05), r=Leg(.110, .040, 30, 0, .24))
    sky = a.but(hips=(-.014, -.0115, .046), pelvis=(-3, -4, 2), spine=(0, -8, -1.6), head=(-20, -24, 5), l=Leg(.124, .124, 38, 0, .28), r=Leg(.088, -.010, 12, 26, .06))
    far = a.but(hips=(.012, -.006, .000), pelvis=(-1, 6, -2), spine=(4, 12, 1.4), head=(2, 30, -3), l=Leg(-.020, .115, -4, 34, .06), r=Leg(.080, -.022, 20, 0, .10))
    walk = feet(a, ("l", 1.45, 2.05, sky.l), ("r", 1.95, 2.35, sky.r), ("r", 4.3, 4.7, far.r), ("l", 4.6, 5.25, far.l), ("l", 6.75, 7.3, a.l), ("r", 7.25, 7.7, a.r))
    return Loop(8, [K(0, a), K(1.3, a.add(head=(1, 3, 0))), K(1.7, step(a, sky, "l", .45, hips=(.008, -.010, -.002)), go=True), K(2.25, sky), K(3.9, sky.add(head=(-1, 4, 1))), K(4.6, sky.but(hips=(.004, -.013, .010), pelvis=(-1, 0, 0), spine=(5, -2, 0), head=(9, -6, 2)), go=True), K(5.35, far), K(6.7, far.add(head=(1, 4, 0))), K(7.15, step(far, a, "l", .5, hips=(.010, -.008, -.004)), go=True), K(7.75, a)], alive(.7), walk)


# ---------------------------------------------------------------- 拿夹板登记
PAD, PEN_ = Take("clipboard"), Take("pen")
TAIL = Held("pen", "R", (.0015, -.0202, .0395), (2.2, 2.6, 50.3), boy=(.0015, -.0102, .0475))      # 笔倒过来捏在拇指食指中间，笔尾朝上
PINCHED = Grip(.44, .50, .44, .46, .5, .75, -.35)


def _twirl(k, *when):
    """笔在指间转过去的半路，只露一两帧。"""
    q = slerp(euler(*PEN_.turn), euler(*TAIL.turn), k); f, y, x = (turn(q, v) for v in (Z, Y, X)); mix = lambda a, b: tuple(round(p + (r - p) * k, 4) for p, r in zip(a, b))
    return Held("pen", "R", mix(PEN_.at, TAIL.at), tuple(round(math.degrees(v), 1) for v in (-math.asin(f[1]), math.atan2(f[0], f[2]), math.atan2(x[1], y[1]))), when=when, boy=mix(PEN_.boy, TAIL.boy))


def _board(b, x, y, z, tilt, yaw, elbow=(.5, -1, -.6)):
    """左手托着夹板：板子中心在胸坐标 (x 往右, y, z)，仰起 tilt 度，夹子那头往左偏 yaw 度。返回左手和纸面：左边沿中点在哪，往右、离纸、往夹子各朝哪。"""
    q = mul(about(-yaw, Y), about(-tilt, X)); right, off, top = turn(q, X), turn(q, Y), turn(q, Z); at = V(x, y, z) - right * .114 / (1.02 if b.f else 1.07); m = lambda v: (-v[0], v[1], v[2])
    return put(b, PAD, "chest", m(at), m(off), m(top), elbow), (at, right, off, top)


def _nib(b, page, u, v, up=.003, elbow=(.6, -1, -.6)):
    """右手写字：笔尖落在离纸左边 u、比中线高 v 米的地方，离纸 up 米；女生再抬 5 毫米，个子小的笔尖和指头才不扎穿板子。"""
    at, *axes = page; d = lambda *n: sum(a * w for a, w in zip(axes, n)); f, p = d(-.28, -.42, .86), d(-.74, -.48, -.47); q = look(p, f); k = 1.02 if b.f else 1.07
    w = at + (d(u, up + .005 * b.f, v) - f * .085 - p * .012 - turn(q, V(*PEN_.spot(b.sex)) + turn(euler(*PEN_.turn), V(0, -.034, 0)))) / k; r = lambda v: tuple(round(float(x), 4) for x in v)
    return Arm("chest", r(w), elbow, r(f), r(p), b.grip("pen"))


def _chin(b, fingers, palm, at=(.014, -.004, .081), elbow=(.35, -1, -.2)):
    """倒捏着笔，笔尾点在下巴上（at 从头上量），头动它跟着动。"""
    f = unit(V(*fingers)); p = unit(flat(V(*palm), f)); w = V(*at) - (f * .085 + p * .012 + turn(look(p, f), V(*TAIL.spot(b.sex)) + turn(euler(*TAIL.turn), V(0, .106, 0)))) / (1.02 if b.f else 1.07)
    return Arm("head", tuple(round(float(x), 4) for x in w), elbow, fingers, tuple(p), PINCHED)


def _ink(page, *lines):
    """一行一行地写：笔尖抖着往右走，写完提起来回到行首。lines 是每行的 (从, 到)。"""
    _, right, off, top = page
    def f(t, T):
        for a, z in lines:
            if a < t < z: k = min(1, (t - a) / .1, (z - t) / .25); return dict(R=tuple(right * (.065 * min(1, (t - a) / (z - a - .25)) + .002 * math.sin(t * 23)) * k + top * .003 * math.sin(t * 31) * k + off * .012 * (1 - k) * (t > (a + z) / 2)))
        return {}
    return f


def _tick(page, at):
    """at 秒打一个勾：往右下短短一顿，往右上长长一挑，提起来。"""
    path = lambda t, *v: np.interp(t - at, (0, .13, .32, .55, .80), (0, *v, v[-1], 0)); _, right, off, top = page
    return lambda t, T: dict(R=tuple(right * path(t, .008, .030) + top * path(t, -.013, .020) + off * path(t, 0, .012)))


NOTES = [PAD, replace(PEN_, when=(0, 5.2)), _twirl(.35, 5.2, 5.24), _twirl(.7, 5.24, 5.28), replace(TAIL, when=(5.28, 7.62)), _twirl(.7, 7.62, 7.66), _twirl(.35, 7.66, 7.7), replace(PEN_, when=(7.7, 10.01))]


# 站着拿夹板登记：写完一行，抬头看着对面的人点一下头，低头打个勾，笔在指间一转，笔尾点着下巴想，想到了接着写。
# 女生左脚在前，重心在后脚；抬头时重心挪到前脚，板子收到身前立起来，笔停在半空；想的时候右脚绕到后面点着，歪头往右看。
# 男生两脚分开；抬头时垂下右手，听人说；想的时候右脚伸到外边，仰头往左看。
@carry("NoteStand", pose="take_notes", talk="take_notes", held=NOTES, face=((0, "focus"), (1.9, "gentle"), (2.7, "smile"), (4.1, "focus"), (5.2, "think"), (7.2, "happy"), (8.1, "focus")), boy=dict(face=((0, "focus"), (1.9, "neutral"), (4.1, "focus"), (5.2, "think"), (7.2, "smile"), (8.1, "focus"))))
def notes(b):
    s = b.stand
    if b.f:
        L, page = _board(b, -.070, -.188, .296, 35, 28); Lu, _ = _board(b, -.060, -.195, .262, 56, 27); Lt, tick = _board(b, -.060, -.165, .290, 42, 26); Lc, _ = _board(b, -.075, -.215, .277, 48, 28)
        a = s.but(hips=(.002, -.0105, -.012), pelvis=(1, -8, .6), spine=(4, -6, -.6), head=(12, -12, 5), l=Leg(.048, .075, 16, 0, -.02), r=Leg(.046, -.040, 10, 0, -.04), L=L, R=_nib(b, page, .062, .050))
        yes = a.but(hips=(-.002, -.006, .012), pelvis=(1, -2, -.6), spine=(0, 2, .6), head=(-3, 4, -5), r=Leg(.046, -.040, 10, 24, -.18), L=Lu, R=Arm("chest", (.135, -.120, .215), (.4, -1, -.6), (-.50, .45, .74), (-.62, -.66, -.10), Grip(.45, .55, .72, .80, .5, .7, -.45), 1))
        mark = yes.but(hips=(0, -.007, .010), pelvis=(1, -6, -.2), spine=(5, -8, .2), head=(13, -14, -4), L=Lt, R=_nib(b, tick, .142, .030))
        think = a.but(hips=(-.004, -.0065, .010), pelvis=(1, 2, 1), spine=(-1, 4, -1), head=(-5, 14, 8), r=Leg(.020, -.075, -4, 36, -.24), L=Lc, R=_chin(b, (-.55, .80, .25), (-.80, -.45, -.40)))
    else:
        L, page = _board(b, -.060, -.215, .310, 30, 28); Lu, _ = _board(b, -.075, -.215, .280, 46, 28); Lt, tick = _board(b, -.045, -.185, .300, 38, 26); Lc, _ = _board(b, -.100, -.225, .285, 56, 32)
        a = s.but(hips=(-.008, -.008, .000), pelvis=(0, -4, 1.4), spine=(7, -5, -1), head=(13, -9, -4), l=Leg(.128, .040, 22, 0, .16), r=Leg(.112, -.030, 14, 0, .10), L=L, R=_nib(b, page, .062, .050))
        yes = a.but(hips=(.012, -.006, .004), pelvis=(-1, 2, -2), spine=(2, 4, 1.6), head=(-4, 6, 4), l=Leg(.150, .070, 34, 0, .30), L=Lu, R=Arm("shoulder", (.165, -.372, .030), (.5, .1, -1), (-.06, -1, .16), (-.96, -.05, -.25), Grip(.30, .42, .50, .56, .38, .75, -.45), -2))
        mark = yes.but(hips=(.010, -.007, .006), pelvis=(0, -2, -1.6), spine=(8, -5, 1.2), head=(13, -12, 5), L=Lt, R=_nib(b, tick, .142, .030))
        think = a.but(hips=(-.014, -.007, .004), pelvis=(-2, 4, 2.4), spine=(1, -4, -2), head=(-9, -16, -5), l=Leg(.106, .000, 14, 0, .08), r=Leg(.140, .060, 34, 10, .34), L=Lc, R=_chin(b, (-.45, .84, .30), (-.85, -.35, -.35), (.014, -.004, .077)))
    first = a.add(R=tuple(page[3] * .015)); swing = Arm("chest", (.125, -.100, .255), (.6, -1, -.3), (-.50, .40, .77), (-.75, -.55, -.25), b.grip("pen"))      # first 是上一行的行首；swing 右手从纸上到下巴、从下巴回到纸上都打这儿过
    walk = (("r", 2.0, 2.4, yes.r), ("r", 5.05, 5.65, think.r), ("r", 7.55, 8.1, a.r)) if b.f else (("l", 1.9, 2.4, yes.l), ("l", 4.95, 5.4, think.l), ("r", 5.35, 5.85, think.r), ("r", 7.4, 7.85, a.r), ("l", 7.8, 8.25, a.l))
    rise, land = step(a, yes, "l", .45, head=(3, -3, 0), R=_nib(b, page, .150, .060, .055)), step(yes, mark, "l", .5, head=(8, -8, 0), L=mark.L, R=_nib(b, tick, .155, .035, .045))
    down, up = ([K(t_, p.but(R=Arm("chest", (.265, -.225, .165), (.5, -.5, -1), (-.20, -.45, .87), (-.92, -.28, -.28), b.grip("pen"))), go=True)] if b.m else [] for t_, p in ((2.2, step(a, yes, "l", .8)), (3.92, step(yes, mark, "l", .2))))      # 男生的右手垂下去、抬回来，从板子外边绕
    return Loop(10, [K(0, a), K(1.55, a), K(1.95, rise, go=True), *down, K(2.45, yes), K(3.65, yes.add(head=(1, -2, 1))), *up, K(4.12, land, go=True), K(4.5, mark), K(5.0, mark.add(head=(-2, 2, 0))),
                     K(5.3, step(mark, think, "l", .5, R=swing), go=True), K(5.75, think), K(7.1, think.add(head=(1, 3 if b.f else -3, 1))), K(7.35, think.add(head=(-4, -4, -2), R=(.004, -.010, .012))), K(7.7, step(think, a, "l", .55, L=a.L, R=swing), go=True), K(8.2, first), K(9.8, first)],
                alive(.6), feet(a, *walk), _ink(page, (.05, 1.5), (8.3, 9.75)), _tick(tick, 4.6), pulse(3.0, .5, head=(9, 0, 0), spine=(1.5, 0, 0)), pulse((6.05, 6.42), .26, R=(.004, -.011, .013)), lag=dict(head=-.08))


# ---------------------------------------------------------------- 站员看怀表
# 右手从胸前口袋里摸出怀表，平托在胸口，拇指一拨，低头看一眼，嘴角往下一压；抬起眼，拇指按上，塞回口袋。左手、两脚不动，背着手站岗时也能放。
@move("PocketWatch", sex="m", act="pocket_watch", who="crowd_boy_a", hit=[1.2], held=[Take("pocket_watch", when=(.64, 2.26))], face=((0, "focus"), (1.5, "pout"), (2.0, "neutral")))
def pocket_watch(b):
    s = b.pin(b.stand, "LR"); W = Take("pocket_watch"); A = lambda *a: Arm("chest", *a); palm = lambda thumb, in_: Grip(.10, .12, .13, .15, thumb, in_, -.55)      # 四指只微微拢着，再弯就挡在表前面；拇指 (.90, .50) 按着表盘，(.70, .35) 搭在表冠上
    def cup(x, y, z, thumb, in_, shrug):      # 托在手心：手指朝左横在胸前，表盘朝自己仰着，链子正好竖直垂下去
        t, w = math.radians(23), math.radians(-30); q = lambda k, v: (math.sin(w) * k, v, math.cos(w) * k); return put(b, W, "chest", (x, y, z), q(-math.sin(t), math.cos(t)), q(math.cos(t), math.sin(t)), (.60, -1, -.25), palm(thumb, in_), shrug)
    dip = s.but(spine=(4, -1, 1), head=(9, -13, 3), R=A((.010, -.012, .170), (.92, -.95, .02), (-.85, -.38, -.36), (.1, -.2, -1), Grip(.10, .13, .55, .62, .34, .85, -.55), 1)); blind = dict(spine=(3, 1, 1), head=(4, -3, 1))      # blind：放回去时眼睛不看口袋
    pull = dip.but(spine=(4, -2, 1), R=A((.008, -.004, .196), (.9, -1, .0), (-.95, -.10, -.10), (.05, .58, -.81), palm(.90, .50), 1)); out = dip.but(spine=(4, -3, 1), head=(10, -10, 4), R=A((.012, -.018, .224), (.7, -1, -.1), (-.88, .10, .34), (.10, .72, -.69), palm(.90, .50), 1))
    look_ = s.but(spine=(4, -4, .8), head=(13, -8, 5), R=cup(-.032, -.040, .243, .70, .35, 1)); shut = look_.but(spine=(2, 1, 1), head=(0, 9, -3), R=cup(-.024, -.052, .236, .90, .50, 0))
    reach = s.but(spine=(4, 1, 1), head=(5, -6, 1), R=A((.140, -.110, .195), (.7, -1, .0), (-.70, .40, .60), (-.50, -.25, -.80), SOFT, 1)); down = s.but(R=A((.165, -.150, .195), (.6, -1, -.3), (-.40, -.15, .90), (-.80, -.40, -.35), LOOSE, 0))
    return Keys(K(0, s), K(.22, reach, go=True), K(.43, dip.add(R=(.004, .012, .003))), K(.50, dip), K(.66, pull, go=True), K(.82, out, go=True), K(.99, look_.but(head=(11, -9, 4), R=cup(-.030, -.048, .237, .90, .50, 0))), K(1.08, look_.but(R=look_.R.but(grip=palm(.15, .15)))), K(1.2, look_), K(1.66, look_.add(spine=(1, 0, 0), head=(2, 0, 2), R=(0, .004, -.005))),
                K(1.89, shut), K(2.07, out.but(spine=(3, 0, 1), head=(3, 2, 0)), go=True), K(2.24, pull.but(**blind), go=True), K(2.40, dip.but(**blind)), K(2.47, dip.but(**blind).add(R=(.003, .010, .002))), K(2.70, down, go=True), K(2.98, s), lag=dict(arms=0, head=.02, grips=.03))
