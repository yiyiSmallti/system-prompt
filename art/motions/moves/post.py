"""靠着、扶着、搬着、开着车：路人和店员待在一处时的七样，女生男生各一份。"""
from k import *
from k.skel import V, unit


def post(name, boy={}, **k):
    """女生男生各登记一份，男生不一样的（表情、插着兜的手）写在 boy 里。"""
    def deco(fn):
        for s in "fm": move(name, sex=s, who=("crowd_girl_b", "crowd_boy_a"), **{**k, **(boy if s == "m" else {})})(fn)
        return fn
    return deco

def feet(p, *steps):
    """两只脚自己走，不跟着关键姿势，踩着的那只就一点不滑。p 是起步时站的样子；steps 每条是 (哪只脚, 从几秒, 到几秒, 落在哪, 抬多高 或者 半路上往哪绕)。先离地再走，走到了再放下；最后都要回到 p。"""
    def f(t, T):
        now = dict(l=p.l, r=p.r)
        for n, a, b, to, up in steps:
            if t <= a: continue
            u = min(1, (t - a) / (b - a)); s = EASE["io"](max(0, min(1, (u - .12) / .76))); via = up if isinstance(up, Leg) else None; h = 0 if via or u >= 1 else math.sin(math.pi * u) ** 1.2; v = now[n]
            m = lambda k: (getattr(v, k) + (getattr(to, k) - getattr(v, k)) * s) if via is None else (1 - s) ** 2 * getattr(v, k) + 2 * s * (1 - s) * getattr(via, k) + s * s * getattr(to, k)
            now[n] = Leg(m("x"), m("z"), m("yaw"), m("heel") + 10 * h, m("knee"), m("y") + (up * h if via is None else 0))
        return now
    return f

AKIMBO = Arm("hips", (.178, .085, -.040), (1, -.15, -.75), (-.50, -.55, .66), (-.80, .05, -.60), Grip(.16, .19, .23, .26, .30, .3, -.80))      # 手叉在胯骨上，四指并着朝前


# 靠着墙看路过的人。女生：两手垫在身后，右脚交叉到前面点着，目光从右边跟到左边；人走远了，换成右脚踩实、左脚尖点着，右手扶住左胳膊肘，低头看自己的鞋尖。
# 男生：右脚蹬着墙，左手插兜、右手搭在抬起来的大腿上，跟着看过去，下巴一抬算打过招呼；看完把脚放下来交叉着，勾住领带结往下松两下，仰头出口气。
@post("Lean", pose="lean wall", wall=.2, on=("wall",), face=((0, "neutral"), (5.0, "distant"), (8.3, "neutral")), boy=dict(pocket="L", face=((0, "neutral"), (2.2, "smile"), (4.0, "neutral"), (6.2, "sigh"), (7.6, "neutral"))))
def lean(b):
    if b.f:
        back = lambda x, y, f: Arm("root", (x, y, -.150), (1, 0, .15), f, (0, 0, -1), LAP)
        s = Pose(hips=(-.030, -.022, -.042), pelvis=(-9, 3, 1), spine=(-3.5, -2, 0), head=(4, -14, 5), l=Leg(.024, .115, 8, 0, 0), r=Leg(-.082, .200, -4, 34, -.24), L=back(.052, .935, (-1, -.12, 0)), R=back(.083, .865, (-.80, -.60, 0)))
        come = s.but(spine=(-3.5, 6, 0), head=(2.5, 34, 6)); gone = s.but(hips=(-.024, -.021, -.042), spine=(-3.5, -7, 0), head=(2, -34, -3))
        toe = s.but(hips=(.012, -.021, -.043), pelvis=(-8, -5, -1), spine=(-4, 0, 0), head=(16, -10, -6), r=Leg(.058, .120, 14, 0, 0), l=Leg(.036, .165, -16, 38, -.55), L=b.hang.but(at=(.112, -.350, .095), elbow=(.6, 0, -.6), fingers=(-.08, -1, .20)), R=Arm("chest", (-.128, -.200, .150), (1, -.8, .6), (-.94, -.06, -.32), (.32, .02, -.95), Grip(.46, .51, .57, .63, .26, .5, -.75)))
        rim = Arm("root", (.188, .860, -.127), (1, 0, -.1), (-.25, -1, .05), (-.35, 0, -1), LAP); out = Arm("root", (.213, .873, -.030), (1, 0, -.4), (-.06, -1, .16), (-1, 0, -.10), Grip(.22, .27, .33, .40, .24, .45, -.70)); front = Arm("chest", (.082, -.275, .190), (1, -.9, .2), (-.66, -.48, .55), (-.50, -.20, -.85), SOFT)      # 手从背后出来，贴着胯边垂着绕，两只手一先一后
        turn_ = lambda a: toe.l.but(yaw=-16 + a)
        walk_ = feet(s, ("r", 4.0, 4.6, toe.r, Leg(-.03, .250, 6, 20, -.1, .10)), ("l", 4.55, 5.1, toe.l, .03), ("l", 5.7, 6.1, turn_(18), 0), ("l", 6.3, 6.8, turn_(-6), 0), ("l", 6.95, 7.4, turn_(12), 0), ("l", 7.5, 7.9, toe.l, 0), ("l", 8.05, 8.6, s.l, .03), ("r", 8.65, 9.35, s.r, Leg(-.03, .250, 6, 20, -.1, .10)))
        by = lambda t, x, y, L, R: K(t, toe.but(hips=(x, -.020, -.043), pelvis=(-8.5, -1, 0), head=(9, y, 0), L=L, R=R), go=True)
        return Loop(10, [K(0, s), K(.9, come), K(3.3, gone), K(3.8, gone.add(hips=(.002, 0, 0), head=(1, 6, 0))), by(4.1, -.005, -26, rim, s.R), by(4.35, 0, -21, out, s.R), by(4.6, .006, -15, toe.L, rim), by(4.86, .009, -13, toe.L, out), by(5.15, .011, -12, toe.L, front), K(5.6, toe), K(6.3, toe.add(head=(0, -2, 1))), K(7.0, toe.add(head=(0, 1, 0))), K(7.9, toe),
                         by(8.2, .009, -9, toe.L, front), by(8.48, .005, -9, toe.L, out), by(8.72, 0, -10, toe.L, rim), by(8.97, -.006, -11, out, s.R), by(9.2, -.012, -12, rim, s.R), K(9.65, s)], alive(.6), walk_, lag=dict(head=-.10))
    s = Pose(hips=(.000, -.031, -.070), pelvis=(-7, -3, 0), spine=(1.5, 3, 0), head=(-5, 8, -3), l=Leg(.045, .140, 14, 0, .08), r=Leg(.085, -.246, 8, 86, .18, .230), L=POCKET.but(at=(.103, .004, .006), elbow=(1, .1, -.3)), R=Arm("root", (.148, .876, .054), (.7, 0, -.6), (-.15, -.62, .77), (-.10, -.78, -.62), Grip(.05, .06, .08, .11, 0, .5, -.85)))
    come = s.but(spine=(1.5, -4, 0), head=(-4, -32, 3)); gone = s.but(spine=(1.5, 8, 0), head=(-4, 34, -3))
    sky = s.but(hips=(-.044, -.031, -.070), pelvis=(-7, 4, 0), spine=(1.5, -4, 0), head=(-9, -18, 3), r=Leg(-.112, .180, 14, 28, .1), R=Arm("chest", (.074, -.046, .166), (.7, -1, -.3), (-.70, .62, -.16), (-.25, -.15, -1), Grip(.46, .62, .78, .88, .35, .75, -.45)))
    half = sky.but(hips=(-.022, -.031, -.070), pelvis=(-7, 0, 0), spine=(1.5, 0, 0), R=Arm("chest", (.165, -.235, .180), (.8, -1, -.6), (-.35, .10, .90), (-.80, -.25, -.45), SOFT))
    walk_ = feet(s, ("r", 4.0, 4.95, sky.r, Leg(.20, .08, 10, 44, .3, .10)), ("r", 7.75, 8.75, s.r, Leg(.20, .06, 10, 46, .3, .115)))
    return Loop(10, [K(0, s), K(.9, come), K(3.3, gone), K(3.9, gone.add(head=(1, 2, 0))), K(4.5, half.but(head=(1, 12, -1)), go=True), K(5.15, sky.but(head=(0, -6, 1))), K(5.75, sky.but(head=(-6, -10, -2))), K(6.35, sky), K(7.7, sky.add(head=(-1, -3, 1))), K(8.25, half.but(head=(-2, -5, 0)), go=True), K(8.9, s)],
                alive(.6), walk_, pulse(2.4, .5, head=(-6, 0, 0)), pulse((5.45, 5.9), .34, R=(.010, -.014, .004), head=(0, 3, 0)), pulse(6.8, 1.3, shrug=4), lag=dict(head=-.10))


# 趴在栏杆上看远处。女生：两条小臂搭着栏杆、右手叠在左手背上，右脚尖往后点着；站久了往前凑一步，右肘支着栏杆托住脸，左小臂横过来搁着，换左脚往后点。
# 男生：两手松松地扣着，垂在栏杆外面，左脚往后点着；凑近了左拳支着下巴，右手从栏杆上垂下去。
@post("Rail", pose="rail", on=("rail",), face=((0, "distant"), (4.8, "gentle"), (8.2, "distant")), boy=dict(face=((0, "distant"), (4.9, "sleepy"), (8.2, "distant"))))
def rail(b):
    if b.f:
        s = Pose(hips=(-.010, -.012, -.070), pelvis=(18, 0, 1), spine=(32, 0, 0), head=(-4, -8, 3), l=Leg(.050, .020, 6, 0, 0), r=Leg(.050, -.260, -4, 40, -.10),
                 L=Arm("root", (.042, 1.082, .407), (1, -.45, -.1), (-.80, -.18, .57), (-.10, -1, -.10), LAP), R=Arm("root", (.092, 1.112, .412), (1, -.70, -.1), (-.86, -.14, .48), (-.14, -1, -.05), Grip(.16, .20, .26, .32, .2, .3)))
        rest = s.but(hips=(.014, -.013, .036), pelvis=(18, -4, -1), spine=(34, -6, 1), head=(3, -6, 10), l=Leg(.050, -.160, -4, 40, -.10), r=Leg(.050, .100, 6, 0, 0),
                     R=Arm("head", (.078, -.085, .060), (.7, -1, .15), (-.10, 1, -.05), (-1, .15, -.10), Grip(.10, .14, .20, .28, .30, .3, -.3), 3), L=Arm("root", (-.030, 1.114, .325), (1, -.15, -.1), (-1, -.05, .05), (0, -1, -.05), LAP))
        lift = Arm("root", (.125, 1.190, .335), (.8, -1, -.1), (-.35, .85, .40), (-.88, -.15, -.45), Grip(.30, .36, .42, .48, .30, .5, -.50)); far = s.but(head=(-6, 14, -2), spine=(32, 3, 0)); drift = rest.add(head=(-1, 4, 1))
        walk_ = feet(s, ("r", 3.7, 4.35, rest.r, .035), ("l", 4.45, 5.05, rest.l, .035), ("l", 8.1, 8.65, s.l, .035), ("r", 8.75, 9.4, s.r, .035)); tap = pulse((6.3, 6.6), .2, gripR=(-.14, -.05, 0, 0, 0, 0, 0))
    else:
        s = Pose(hips=(.008, -.012, -.070), pelvis=(16, 0, -1), spine=(32, 0, 0), head=(-4, 9, -3), l=Leg(.090, -.260, 6, 38, 0), r=Leg(.080, .040, 12, 0, .08),
                 L=Arm("root", (.100, 1.106, .422), (1, -.70, -.1), (-.72, -.32, .62), (-.50, -.62, -.60), Grip(.40, .45, .50, .55, .3, .3, -.4)), R=Arm("root", (.048, 1.088, .414), (1, -.55, -.1), (-.60, -.42, .68), (-.50, -.50, -.70), Grip(.45, .50, .55, .60, .35, .5, -.4)))
        rest = s.but(hips=(-.014, -.013, .036), pelvis=(18, 4, 1), spine=(34, 6, -1), head=(1, 6, -9), l=Leg(.080, .100, 12, 0, .08), r=Leg(.040, -.160, 4, 40, 0),
                     L=Arm("head", (.057, -.092, .070), (.7, -1, .15), (-.10, 1, -.05), (-.80, .20, -.55), Grip(.80, .84, .88, .90, .6, .7, -.35), 2), R=Arm("root", (.052, 1.108, .425), (1, -.6, -.1), (-.75, -.85, .50), (-.45, -.30, -.85), Grip(.22, .28, .36, .44, .5, .4, -.70)))
        lift = Arm("root", (.125, 1.200, .345), (.8, -1, -.1), (-.45, .35, .80), (-.70, -.45, -.50), SOFT); far = s.but(head=(-6, -14, 2), spine=(32, -3, 0)); drift = rest.add(head=(-1, -5, -1))
        walk_ = feet(s, ("l", 3.7, 4.35, rest.l, .035), ("r", 4.45, 5.05, rest.r, .035), ("r", 8.1, 8.65, s.r, .035), ("l", 8.75, 9.4, s.l, .035)); tap = pulse(6.4, 1.2, shrug=-3)
    up, low = ("R", "L") if b.f else ("L", "R"); half = lambda p: p.but(hips=(0, -.012, -.022), spine=(28, 0, 0), head=(0, 0, 0), **{up: lift, low: getattr(rest, low).move(y=.012)})
    return Loop(10, [K(0, s), K(1.4, far), K(3.4, far.add(head=(1, 2, 0))), K(4.2, half(s), go=True), K(5.0, rest), K(6.4, drift), K(7.8, rest), K(8.6, half(s), go=True), K(9.5, s)], alive(.5), walk_, tap)


# 柜台后面干活。女生：左手撑着台面，右手拿抹布来回擦两把，碰上一块脏的，左手把东西往边上一推，小臂往台面上一压，凑近了蹭；擦干净了直起身，左手搭在按着抹布的右手上，朝客人笑着点个头，再拿手心把台面往外抹一把，看看擦干净没有。
# 男生：左手撑着台面，抹布大把大把地推，身子跟着一前一后；趴下去蹭掉脏的，直起腰，左手往腰上一叉，抬抬下巴跟熟人打招呼。
@post("Work", pose="work counter", say="Talk", on=("counter",), held=[Take("cloth_wipe")], face=((0, "focus"), (4.6, "smile"), (7.6, "neutral")), boy=dict(face=((0, "focus"), (4.7, "grin"), (6.3, "neutral"))))
def work(b):
    G = Grip(.03, .03, .05, .08, .03, .2, -.50); rag = lambda x, z, f=-.25: Arm("root", (x, .938, z), (1, -.30, -.55), (f, -.03, 1), (0, -1, -.03), G)      # 抹布的厚薄就这么多：手再抬高一厘米布就离了台面，手指再弯指尖就从布底下戳出来
    flat = Grip(.03, .04, .06, .09, .12, .4, -.70); palm = lambda x, z, f, up=0: Arm("root", (x, (.922 if b.f else .928) + up, z), (.6, -.35, -1), (f, -.01, 1), (0, -1, -.01), flat, 4)      # 手掌平贴在台面上撑着，肩膀跟着耸起一点；人要靠近台子，不然手腕折过了头，袖口就张着嘴
    down = lambda x, z: Arm("root", (x, .953, z), (1, -.30, -.15), (-1, -.02, .05), (0, -1, 0), LAP)      # 小臂横着压在台面上，手从右小臂后头伸过去
    rub = lambda a, z: lambda t, T: (lambda k: dict(R=(.030 * k * math.sin(t * 15), 0, .020 * k * math.cos(t * 15)), spine=(0, 1.2 * k * math.sin(t * 15), 0)))(max(0, min(1, (t - a) / .2, (z - t) / .2)))
    if b.f:
        s = Pose(hips=(-.004, -.012, .045), pelvis=(10, 2, 0), spine=(24, -3, 0), head=(17, 4, 4), l=Leg(.052, .030, 8, 0, 0), r=Leg(.048, -.130, 4, 26, -.10), L=palm(.228, .318, -.40), R=rag(.060, .385))
        at = lambda x, z: s.but(spine=(24, x * 22 - 3, 0), head=(17, x * 60 - 2, 4 - x * 8), R=rag(x, z))
        push = s.but(hips=(-.010, -.012, .048), pelvis=(10, -1, 0), spine=(25, -4, -1), head=(17, -18, 3), L=palm(.262, .322, -.20), R=rag(-.010, .365))
        spot = push.but(hips=(-.012, -.030, .048), pelvis=(16, -4, 0), spine=(38, -10, -4), head=(20, -4, 9), L=down(.060, .345), R=rag(.020, .455)); see = push.but(hips=(-.004, -.010, .045), spine=(20, -3, 0), head=(14, -9, 9), L=palm(.215, .318, -.45), R=rag(.045, .360)); dip = lambda x, z: spot.but(hips=(-.011, -.020, .046), spine=(31, -7, -2), head=(18, -12, 6), L=palm(.180, .335, -1, .045), R=rag(x, z))      # 趴下去、撑起来的半路，左手先离开台面
        lift = Arm("root", (.150, 1.020, .325), (1, -.5, -.5), (-.70, -.10, .75), (0, -1, -.15), Grip(.20, .25, .31, .38, .24, .45, -.70))
        hi = Pose(hips=(.008, -.010, .062), pelvis=(5, -3, 0), spine=(9, 3, 0), head=(-6, 5, 6), l=Leg(.048, .030, 9, 0, 0), r=Leg(.050, .070, 8, 0, 0), L=Arm("root", (.006, .964, .326), (1, -.25, -.35), (-.75, -.02, .66), (0, -1, -.05), Grip(.14, .20, .26, .33, .20, .5, -1)), R=rag(.060, .322, -.60))      # 左手整个搭在右手背上，指尖垂到布上
        nod = hi.add(pelvis=(3, 0, 0), spine=(6, 0, 0), head=(13, 0, 1)); side = hi.but(hips=(-.004, -.010, .062), spine=(9, -4, 0), head=(-4, -17, 4))
        tidy = hi.but(hips=(-.004, -.012, .055), pelvis=(8, -4, 0), spine=(19, -3, -2), head=(16, -4, 4), L=palm(.122, .322, -.28, .006), R=rag(.100, .345, -.30)); sweep = tidy.but(hips=(-.014, -.012, .050), pelvis=(9, -2, 0), spine=(21, -5, -2), head=(16, -15, 3), L=s.L, R=rag(.090, .355, -.30))      # 手心贴着台面从抹布边上往外抹，正好停在撑着的地方
        walk_ = feet(s, ("r", 4.2, 4.8, hi.r, .03), ("r", 8.6, 9.3, s.r, .03))
        return Loop(10, [K(0, s), K(.35, at(.195, .358)), K(.62, at(.12, .336), go=True), K(.95, at(-.015, .360)), K(1.25, at(.09, .392), go=True), K(1.55, at(.170, .378)), K(1.95, push), K(2.15, dip(0, .420), go=True), K(2.45, spot), K(3.4, spot.add(hips=(0, 0, .003), head=(1, 0, 1))), K(3.6, dip(.033, .410), go=True), K(3.9, see, "out"), K(4.2, see.add(head=(0, 2, 1))),
                         K(4.55, hi.but(hips=(.004, -.010, .054), pelvis=(7, -3, 0), spine=(14, 0, 0), head=(5, 0, 6), L=lift, R=rag(.054, .338, -.45)), go=True), K(5.0, hi), K(5.35, nod), K(5.8, hi, "out"), K(6.5, side), K(7.1, side.add(head=(0, -3, 1))), K(7.45, tidy.but(hips=(0, -.011, .058), pelvis=(6, -4, 0), spine=(13, -4, -1), head=(8, -10, 3), L=lift.move(x=-.05, y=-.02), R=rag(.070, .335, -.45)), go=True), K(7.8, tidy), K(8.05, tidy.add(hips=(0, 0, .002), head=(1, 0, 0))), K(8.55, sweep), K(8.95, sweep.add(head=(1, 2, 0))), K(9.6, s)], alive(.5), rub(2.45, 3.55), walk_, lag=dict(arms=.02))
    s = Pose(hips=(.004, -.012, .030), pelvis=(10, -3, 0), spine=(24, 4, 0), head=(15, 6, -3), l=Leg(.110, -.110, 14, 10, .10), r=Leg(.095, .040, 12, 0, .10), L=palm(.256, .318, -.40), R=rag(.060, .390))
    near = lambda x: s.but(hips=(.004, -.013, .028), pelvis=(9, -3, 0), spine=(21, 2, 0), head=(13, x * 40, -3), R=rag(x, .328)); far = lambda x: s.but(hips=(.004, -.016, .054), pelvis=(12, -3, 0), spine=(29, 5, 0), head=(18, x * 40, -3), R=rag(x, .425))
    spot = s.but(hips=(.002, -.026, .046), pelvis=(16, -2, 0), spine=(37, 6, 2), head=(22, 4, -6), L=down(.075, .350), R=rag(.045, .455)); dip = lambda x, z: spot.but(hips=(.003, -.019, .038), pelvis=(12, -2, 0), spine=(29, 4, 1), head=(18, 5, -4), L=palm(.180, .338, -1, .040), R=rag(x, z))
    hi = Pose(hips=(-.006, -.010, .045), pelvis=(4, 5, 0), spine=(9, -4, 0), head=(-5, -12, 4), l=Leg(.105, .040, 16, 0, .10), r=Leg(.095, -.010, 12, 0, .10), L=AKIMBO, R=rag(.110, .312, -.30))
    away = Arm("root", (.240, .985, .205), (1, -.7, -.7), (-.30, -.55, .80), (-.60, -.60, -.45), Grip(.26, .31, .37, .44, .26, .45, -.70)); half = lambda p, L: p.but(hips=(-.001, -.011, .040), pelvis=(7, 1, 0), spine=(16, 0, 0), head=(5, 0, 0), L=L)
    walk_ = feet(s, ("l", 4.0, 4.6, hi.l, .03), ("l", 8.3, 9.0, s.l, .03))
    return Loop(10, [K(0, s), K(.35, far(.03)), K(.85, near(.14)), K(1.35, far(.07)), K(1.85, near(.17)), K(2.13, dip(.105, .390), go=True), K(2.45, spot), K(3.4, spot.add(hips=(0, 0, .003), head=(1, 1, -1))), K(3.6, dip(.060, .395), go=True), K(3.9, s.but(spine=(22, 2, 0), head=(14, 6, -6), R=rag(.075, .352)), "out"), K(4.4, half(hi, away), go=True), K(5.0, hi), K(6.2, hi.but(spine=(9, -6, 0), head=(-4, -17, 4))),
                     K(7.0, hi.but(spine=(9, 2, 0), head=(-3, 14, 1))), K(7.8, hi.but(spine=(9, 1, 0), head=(-2, 11, 0))), K(8.4, half(hi, away), go=True), K(8.95, near(.13)), K(9.45, far(.08)), K(9.9, s.but(R=rag(.07, .392)))], alive(.5), rub(2.45, 3.5), pulse(5.15, .4, head=(-6, 0, 0)), walk_, lag=dict(arms=.02))


# 抱着纸箱站着。女生：箱子搂在胸前，两手从底下托住，右膝松着往里靠，人往后让一点，隔着箱子看前面；抱久了膝盖一沉、往上颠一下，右脚撤到后面点着，右手改扶侧面，从箱子边上探头看看路。
# 男生：重心在右腿上，右手托着箱底，左手兜着边角；颠完换到左腿上，左手改扶侧面，连人带箱子转向左边，肩膀沉下来出口气。
@post("Carry", pose="carry", walks=True, held=[Take("parcel_box", at=(0, -.205, .120))], face=((0, "neutral"), (3.1, "focus"), (4.1, "neutral")), boy=dict(face=((0, "neutral"), (3.1, "focus"), (4.1, "neutral"), (6.1, "sigh"), (7.3, "neutral"))))
def carry(b):
    under = lambda x, z, f: Arm("chest", (x, -.320 if b.f else -.326, z), (.30, -1, -.75), (f, .02, 1), (-.05, 1, 0), Grip(.05, .05, .06, .08, .10, .3, -.45))      # 平托着箱底，手指再弯就陷进纸箱了
    side = lambda x, y, z: Arm("chest", (x, y + .010, z), (1, -.85, -.5), (-.06, -.26, 1), (-1, .10, -.04), Grip(.05, .09, .17, .26, .16, .4, -.55)); edge = Arm("chest", (.226, -.318, .165), (1, -1, -.6), (-.08, -.04, 1), (-.80, .60, 0), Grip(.06, .08, .11, .15, .06, .2, -.40))      # 扶着箱子侧面；从箱底绕到侧面，手要从下边那条棱外头过
    if b.f:
        s = Pose(hips=(-.010, -.012, .036), pelvis=(-5, 3, 2), spine=(-9, -2, -2), head=(2, -14, 4), l=Leg(.046, -.014, 10, 0, 0), r=Leg(.072, .055, -8, 20, -.45), L=under(.095, .114, -.25), R=under(.140, .150, -.60))
        new = s.but(hips=(-.018, -.006, .014), pelvis=(-4, -4, -1), spine=(-6, 8, 5), head=(5, 30, 13), r=Leg(.045, -.093, 2, 34, -.22), L=under(.060, .110, -.25), R=side(.212, -.225, .180)); far = new.add(head=(-1, 5, 1)); free, k, a, loose = "R", "r", 1, ()
    else:
        s = Pose(hips=(.010, -.010, .034), pelvis=(-5, -3, -2), spine=(-9, 2, 2), head=(3, 14, -3), l=Leg(.142, .078, 28, 4, .28), r=Leg(.080, -.030, 10, 0, .05), L=Arm("chest", (.178, -.322, .170), (1, -1, -.6), (-.20, .04, 1), (-.70, 1, 0), Grip(.06, .07, .09, .12, .02, .1, -.30)), R=under(.085, .110, -.25))
        new = s.but(hips=(-.038, -.010, .024), pelvis=(-5, 7, 3), spine=(-8, -10, -4), head=(-2, -26, -7), l=Leg(.140, -.020, 34, 0, .16), L=side(.214, -.240, .200)); far = new.add(head=(4, -4, 0), spine=(1.5, 0, 0)); free, k, a, loose = "L", "l", -1, (("r", 4.85, 5.4, s.r.but(heel=22, knee=0), 0), ("r", 7.2, 7.7, s.r, 0))      # 换到左腿上，右脚跟就松起来
    sink = s.add(hips=(0, -.030, -.012), pelvis=(3, 0, 0), spine=(4, 0, 0), head=(4, 4 * a, 0)); toss = s.add(hips=(0, .001, .006), pelvis=(-2, 0, 0), spine=(-3, 0, 0), head=(-2, 6 * a, 0), shrug=5); half = step(s, new, k, .5, **{"L": new.L, "R": new.R, free: edge})
    walk_ = feet(s, (k, 4.35, 5.0, getattr(new, k), .03), (k, 7.75, 8.4, getattr(s, k), .03), *loose)
    return Loop(9, [K(0, s), K(2.6, s.add(head=(1, 5 * a, 0))), K(3.25, sink), K(3.47, toss, "out"), K(3.85, s.add(hips=(0, -.006, 0), spine=(1, 0, 0), head=(1, 8 * a, 0))), K(4.45, half, go=True), K(5.05, new), K(6.4, far), K(7.5, new), K(8.05, half, go=True), K(8.7, s)], alive(.5), walk_)


# 推车。女生：两手一宽一窄搭在横把上，右脚在后面蹬着往前送，看着前面；停下来等人，直起身，右脚尖点在左脚后头，两手叠在横把中间，偏头看看旁边，手指在把上敲两下。
# 男生：弓着步往把手上压，左脚在后面蹬；停下来直起腰，重心落在右腿上，左手还搭着把，右手叉着腰，看看另一边，叹口气。
@post("Push", pose="push", walks=True, face=((0, "neutral"), (4.7, "gentle"), (7.4, "neutral")), boy=dict(face=((0, "neutral"), (5.8, "sigh"), (6.9, "neutral"))))
def push(b):
    def bar(x, slope, f=0, elbow=(.65, -1, -.7), at=(.95, .38), g=Grip(.60, .64, .68, .72, .50, .6, -.35)):
        """握着横把：slope 是手背往前下方斜多少，f 是手指往外偏多少；at 是把有多高、多靠前。"""
        d = unit(V(f, -slope, 1)); p = unit(V(0, -1, -slope)); return Arm("root", tuple(V(x, *at) - d * .058 - p * .036), elbow, tuple(d), tuple(p), g)
    if b.f:
        s = Pose(hips=(-.004, -.028, .076), pelvis=(11, 2, 0), spine=(18, -2, 0), head=(-2, -6, 4), l=Leg(.050, .100, 8, 0, 0), r=Leg(.050, -.290, 4, 36, -.04), L=bar(.085, .30, -.20, (.30, -1, -.7)), R=bar(.165, .50, -.10, (.30, -1, -.7)))
        lay = Grip(.42, .47, .52, .58, .30, .5, -.80); over = lambda x, y: bar(x, .24, -.66, (1, -.7, -.4), (y, .378), lay)      # 右手搭在左手背上
        new = s.but(hips=(-.016, -.007, .040), pelvis=(2, -4, 1), spine=(5, 4, -1), head=(-1, 26, 7), r=Leg(.012, -.055, 10, 38, -.25), L=bar(-.010, .30, -.35), R=over(.014, .994)); half = new.but(hips=(-.010, -.014, .056), pelvis=(5, -2, 1), spine=(10, 1, 0), head=(-1, 8, 5), L=bar(.045, .32, -.24), R=over(.105, 1.030))
        a, n, more = 1, "r", pulse((5.9, 6.2), .2, gripR=(-.30, -.12, 0, 0, 0, 0, 0))
    else:
        s = Pose(hips=(.004, -.034, .082), pelvis=(13, -2, 0), spine=(23, 2, 0), head=(-4, 8, -3), l=Leg(.090, -.330, 12, 36, .06), r=Leg(.090, .110, 12, 0, .10), L=bar(.178, .42, -.08, (.30, -1, -.7)), R=bar(.120, .28, -.20, (.30, -1, -.7)))
        new = s.but(hips=(.020, -.012, .044), pelvis=(1, 5, -3), spine=(6, -2, 3), head=(-3, -28, 4), l=Leg(.122, -.065, 24, 22, .48), L=bar(.150, .40, -.10), R=AKIMBO)
        half = new.but(hips=(.011, -.018, .060), pelvis=(5, 2, 0), spine=(12, 0, 0), head=(-3, -8, 1), L=bar(.180, .40, -.08), R=Arm("root", (.262, 1.000, .180), (1, -.2, -.6), (-.10, -.55, .80), (-.55, -.75, -.30), LOOSE)); a, n, more = -1, "l", pulse(6.1, 1.2, shrug=6, spine=(-2, 0, 0), hips=(0, .002, 0))
    walk_ = feet(s, (n, 3.3, 4.2, getattr(new, n), .035), (n, 7.4, 8.3, getattr(s, n), .035))
    return Loop(9, [K(0, s), K(1.2, s.add(head=(0, -10 * a, 0), spine=(0, -1, 0))), K(3.1, s.add(hips=(0, 0, .003), head=(1, -8 * a, 0))), K(3.75, half, go=True), K(4.4, new), K(5.6, new.add(head=(0, 5 * a, 1))), K(7.2, new.add(head=(-1, -20 * a, -2), spine=(0, -3 * a, 0))), K(7.85, half, go=True), K(8.5, s)], alive(.5), more, walk_)


# 蹲着逗猫，猫脸朝人。女生：侧着蹲，膝盖并着，左手按着裙子；右手从头往背上顺两把，挠挠耳朵根，收回来叠在腿上歪着头看它，再伸手指头让它闻。
# 男生：蹲得开，左小臂搁在膝上；顺两把、挠两下，两条小臂都往膝上一搭，抬头看看来人，又低下去拿手指逗它。
@post("Crouch", pose="crouch pet", free=True, face=((0, "gentle"), (4.3, "smile"), (8.2, "gentle")), boy=dict(face=((0, "gentle"), (4.2, "neutral"), (7.4, "grin"), (9.3, "gentle"))))
def crouch(b):
    soft = Grip(.20, .27, .35, .44, .24, .5, -.80); curl = Grip(.35, .42, .50, .56, .30, .5, -.30); on_ = lambda x, y, z, g=soft: Arm("root", (x, y, z), (1, -.2, -.5), (-.10, -.35, 1), (-.10, -1, -.30), g)
    def scratch(t, T): k = max(0, min(1, (t - 2.15) / .15, (3.45 - t) / .15)); w = math.sin(t * 30); return dict(R=(0, .004 * k * w, .006 * k * w), gripR=(.16 * k * w, .18 * k * w, .14 * k * w, .08 * k * w, 0, 0, 0))
    if b.f:
        s = Pose(hips=(-.027, -.535, .118), pelvis=(8, -54, 0), spine=(32, -38, 21), head=(12, -8, 9), l=Leg(.085, .015, 52, 18, 1.30), r=Leg(.062, -.045, -54, 46, -1.45), L=Arm("hips", (.088, .102, .150), (1, -.1, -.5), (-.78, -.28, .56), (.10, -1, -.40), Grip(.18, .24, .31, .38, .20, .45, -.50)), R=on_(.038, .325, .330))
        back = s.but(spine=(41, -38, 28), head=(15, -4, 11), R=on_(.060, .270, .412)); over = s.but(spine=(36, -38, 24), R=on_(.060, .345, .385)); ear = s.but(spine=(33, -37, 21), head=(12, -3, 14), R=on_(.034, .316, .336, curl))
        rest = s.but(hips=(-.030, -.540, .110), pelvis=(6, -54, 5), spine=(14, -34, -3), head=(13, 0, -10), r=Leg(.062, -.045, -54, 52, -1.45), R=Arm("root", (-.138, .476, .200), (1, -1, .6), (-.92, -.24, .32), (.18, -.92, -.33), Grip(.34, .40, .46, .52, .28, .5, -.75))); half = rest.but(pelvis=(7, -54, 3), spine=(21, -36, 7), head=(12, -4, 4), R=Arm("root", (.075, .425, .300), (1, -.4, -.4), (-.45, -.35, 1), (-.20, -1, -.30), soft))
        sniff = s.but(hips=(-.028, -.530, .114), spine=(31, -38, 18), head=(12, -6, 6), R=Arm("root", (.055, .318, .318), (1, -.2, -.5), (-.15, -.45, 1), (-.10, -1, -.45), curl)); lick = sniff.add(head=(0, 0, 6), R=(0, -.004, .010))
        return Loop(10, [K(0, s), K(.55, back), K(.80, over, go=True), K(1.02, s), K(1.57, back), K(1.82, over, go=True), K(2.10, ear), K(3.5, ear.add(head=(0, 1, 2))), K(3.95, half, go=True), K(4.5, rest), K(6.0, rest.add(spine=(0, 0, 1), head=(0, 2, -3))), K(7.4, rest), K(7.9, half, go=True), K(8.35, sniff), K(9.1, lick), K(9.72, s.add(R=(0, .006, 0)))], alive(.5), scratch, lag=dict(arms=.02))
    knee = Grip(.18, .23, .30, .37, .22, .4, -.55)
    s = Pose(hips=(.012, -.565, .012), pelvis=(12, -6, 2), spine=(36, -30, 20), head=(16, -10, -10), l=Leg(.115, .165, 18, 0, .30), r=Leg(.092, -.022, 24, 48, .62), L=Arm("root", (.090, .523, .345), (1, -.35, -.3), (-.75, -.45, .50), (-.10, -1, -.1), LOOSE), R=on_(.038, .315, .330))
    back = s.but(spine=(41, -36, 26), head=(17, -8, -11), R=on_(.062, .262, .420)); over = s.but(spine=(38, -33, 23), R=on_(.060, .335, .385)); ear = s.but(head=(16, -6, -14), R=on_(.034, .306, .336, curl))
    rest = s.but(hips=(.004, -.560, .000), spine=(30, -4, 0), head=(-2, 18, -4), L=Arm("root", (.140, .535, .300), (1, -.2, -.4), (-.20, -.45, 1), (-.10, -1, -.40), knee), R=Arm("root", (.205, .462, .370), (1, -.30, -.3), (.05, -.85, .50), (-.40, -.45, -.80), knee)); down = rest.but(spine=(32, -10, 4), head=(16, -4, -7)); half = rest.but(spine=(33, -18, 11), head=(9, 2, -7), R=Arm("root", (.095, .420, .345), (1, -.35, -.4), (-.25, -.65, .75), (-.30, -.75, -.60), soft))
    tease = s.but(spine=(35, -26, 16), head=(17, -12, -6), R=Arm("root", (.062, .355, .325), (1, -.25, -.4), (-.15, -.80, .60), (-.20, -.60, -.80), Grip(.10, .45, .60, .68, .35, .5, -.35)))
    wag = lambda t, T: (lambda k: dict(R=(.028 * k * math.sin((t - 7.6) * 9), .010 * k * math.cos((t - 7.6) * 18), 0), gripR=(.10 * k * math.sin((t - 7.6) * 18), 0, 0, 0, 0, 0, 0)))(max(0, min(1, (t - 7.6) / .25, (9.15 - t) / .25)))
    return Loop(10, [K(0, s), K(.60, back), K(.87, over, go=True), K(1.10, s), K(1.68, back), K(1.93, over, go=True), K(2.15, ear), K(3.45, ear.add(head=(0, 1, -2))), K(3.85, half, go=True), K(4.35, rest), K(5.7, rest.add(head=(0, 4, 1))), K(6.6, down), K(7.05, half.but(head=(14, -4, -7)), go=True), K(7.5, tease), K(9.2, tease.add(head=(0, 2, -2))), K(9.72, s.add(R=(0, .008, 0)))], alive(.5), scratch, wag, lag=dict(arms=.02))


# 开车，隔着车窗看见胸以上。女生：坐得靠前，左手两点、右手九点握着盘，看着路；往右带一把方向再回正，抬眼扫一下后视镜，松开手指重新握好。
# 男生：左手搭在盘顶上，右手握着下沿；手指在盘上打两下拍子，瞄一眼左边的反光镜，往左并过去，回正，再看看后视镜。
# 胳膊短，两手要够到盘，背就离椅背十来厘米。
@post("Drive", pose="drive", seat=True, astride=True, drop=.3, on=("chair", "wheel"), face=((0, "neutral"), (2.9, "focus"), (6.9, "neutral")), boy=dict(face=((0, "gentle"), (2.1, "focus"), (7.2, "neutral"), (8.0, "gentle"))))
def drive(b):
    def rim(clock, roll, elbow=None):
        """握着方向盘：clock 是从正上方往自己这一边转多少度，roll 是手腕从盘的外侧往靠自己这一面绕多少度。"""
        c, n = math.cos(math.radians(clock)), math.sin(math.radians(clock)); near = V(0, .454, -.891); out = V(n, c * .891, c * .454); c, n = math.cos(math.radians(roll)), math.sin(math.radians(roll)); d, p = out * n - near * c, -out * c - near * n
        return Arm("root", tuple(V(0, .815, .40) + out * .178 - d * .062 - p * .036), elbow or ((.40, -1, -.35) if b.f else (.7, -1, -.4)), tuple(d), tuple(p), Grip(.66, .70, .74, .78, .55, .5, -.35))
    turn_ = lambda p, by, **k: p.but(L=rim((62 if b.f else 26) - by, 56 if b.f else 58), R=rim((86 if b.f else 122) + by, 20, (.75, -1, -.35) if b.f else None), **k)      # 往右打 by 度，两只手跟着盘走
    if b.f:
        s = turn_(Pose(hips=(.004, -.374, .022), pelvis=(2, 2, 0), spine=(3, -2, 0), head=(0, -5, 4), l=Leg(.062, .44, 4, 0, -.145), r=Leg(.040, .53, 2, 0, -.165)), 0)
        right = turn_(s, 12, spine=(3, 2, 2), head=(1, 13, 1)); mirror = turn_(s, -2, spine=(2, 5, 1), head=(-4, 31, 8))
        return Loop(10, [K(0, s), K(1.3, s.add(head=(0, 9, -1))), K(2.3, s.add(head=(1, 2, 0))), K(3.1, right), K(4.2, right.add(head=(0, 3, 0))), K(5.0, turn_(s, -3, head=(0, 2, 2))), K(5.55, mirror, "out"), K(6.5, mirror.add(head=(0, 2, 1))), K(7.0, s.but(head=(1, -8, 3))), K(8.8, s.add(head=(0, 4, -1)))], alive(.5), pulse(7.9, .5, gripR=(-.34, -.30, -.24, -.16, -.10, 0, .1)))
    s = turn_(Pose(hips=(-.004, -.374, -.014), pelvis=(-2, 4, 0), spine=(7, 9, 0), head=(-5, -6, -3), l=Leg(.13, .42, 12, 0, .20), r=Leg(.10, .54, 8, 0, .10)), 0)
    door = s.but(spine=(7, 5, 0), head=(0, -38, -4)); left = turn_(s, -14, spine=(7, 4, -2), head=(-4, -16, -4)); mirror = s.but(spine=(6, 17, 2), head=(-8, 26, 8))
    return Loop(10, [K(0, s), K(1.8, s.add(head=(1, 4, 1))), K(2.25, door, "out"), K(2.75, door.add(head=(0, -2, 0))), K(3.4, left), K(4.4, left.add(head=(0, 3, 0))), K(5.3, turn_(s, 2, head=(-5, -2, -2))), K(5.9, mirror, "out"), K(6.8, mirror.add(head=(0, 2, 1))), K(7.35, s.but(head=(-4, -3, -2))), K(9.0, s.add(head=(-1, 3, 0)))], alive(.5), pulse((.5, .85, 1.35, 8.1, 8.45), .16, gripL=(-.22, -.30, -.12, 0, 0, 0, 0)))
