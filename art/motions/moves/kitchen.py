"""台面上的活：讲台后面讲话的、煮面的、搅锅的、手冲咖啡的、揉面的、修表的、算命的。
都是干了十年的人：肩松着、手上准、不费多余的劲，隔一阵抬头看一眼客人。台面高 .90、沿在身前 .30；桌面高 .71、沿在身前 .25。"""
from k import *

BOTH = ("crowd_girl_b", "crowd_boy_a")
PALM = Grip(.06, .10, .15, .21, .10, .15, -.45)       # 摊开的手
CURL = Grip(.36, .42, .48, .54, .30, .35, -.4)        # 拢着


def _tool(b, h, to, long, face, elbow, point=(0, 0, 0), on="root", shrug=0, grip=None):
    """手里的东西先摆好，倒推手：它身上的 point（它自己的坐标，米）落到 to，它的 y 轴朝 long、z 轴朝 face；三样都照 on 的坐标，x 朝人的右手边。东西不跟着人放大，离手腕那一截按常见的身材缩一点。"""
    left = h.hand == "L"; out = -X if left else X; y = unit(V(*long)); q = look(flat(V(*face), y), y); r = lambda v: tuple(round(float(x) * (-1 if left and not i else 1), 4) for i, x in enumerate(v))
    axes = mul(q, inv(euler(*h.turn))); hand = mul(axes, inv(look(-Y, out))); off = turn(q, V(*point)) + turn(axes, V(*h.spot(b.sex))) + turn(hand, out * .085 - Y * .012)
    return Arm(on, r(V(*to) - off / (1.02 if b.f else 1.07)), elbow, r(turn(hand, out)), r(turn(hand, -Y)), grip or b.grip(h.id), shrug)


def _press(x, z=.305, yaw=-10, y=.925, elbow=(.35, -.5, -1)):
    """手掌撑在台面靠身子的那一边：掌根压实，身子的重量在上面。yaw 手指朝外转多少度，朝里写负的。"""
    s, c = math.sin(math.radians(yaw)), math.cos(math.radians(yaw)); return Arm("root", (x, y, z), elbow, (s, .08, c), (0, -1, .08), Grip(.08, .06, .08, .13, .15, .45, -.35))


def _point(b, x, y, z, fingers=(-.40, -.45, .80), palm=(-.35, -.85, -.35), elbow=(.4, -1, -.5)):
    """食指尖正好落到地面坐标的 x（朝外）y z，别的手指收起来。"""
    f = unit(V(*fingers)); p = unit(flat(V(*palm), f)); k = 1 if b.f else 1.1; return Arm("root", tuple(V(x, y, z) - (f * .146 + p * .031 - cross(f, p) * .024) * k), elbow, fingers, palm, Grip(.08, .68, .78, .84, .45, .75, -.35))


# ---------------------------------------------------------------- 讲台
def _side(x, y, z, fingers=(-.15, .15, 1)): return Arm("root", (x, y, z), (.8, -1, -.4), fingers, (-.95, -.10, -.10), SOFT)      # 手从摊开到放下的半路：虎口朝上

# 学生上台发言：左手一直撑着台沿。低头拿指头找到念哪一行，抬头朝左边的人摊开手说；再转向右边，捏着指头把一个词说重；说完右手搭到左手背上，朝底下笑一笑。
SCRIPT = Take("clipboard", "desk", at=(.02, .012, .44), turn=(-90, 180, 0))
@move("Podium", pose="podium", who=BOTH[0], on=("counter",), held=(SCRIPT,), face=((0, "focus"), (1.5, "smile"), (5.2, "focus"), (8.6, "gentle"), (11.2, "focus")))
def podium(b):
    s = b.stand.but(hips=(-.008, -.006, .096), pelvis=(4, 3, 1.4), spine=(4, -2, -1), l=Leg(.048, .126, 8), r=Leg(.050, .066, 9, 2, -.10), L=_press(.158))
    note = s.but(spine=(9, 2, 0), head=(14, 3, 3), R=_point(b, .070, .906, .400))
    show = s.but(spine=(6, -5, -1), head=(0, -20, 4), R=Arm("root", (.250, 1.135, .265), (.7, -1, -.3), (.42, .50, .75), (-.62, .70, -.12), PALM))
    word = s.but(hips=(.008, -.009, .096), pelvis=(3, 6, -1.4), spine=(4, 8, .8), head=(-1, 20, -3), r=Leg(.056, .054, 13), R=Arm("root", (.190, 1.215, .265), (.8, -1, -.2), (-.10, .93, .35), (-.75, .20, .62), Grip(.42, .30, .24, .20, .42, .95, -.1)))
    done = s.but(spine=(7, -5, -.6), head=(2, 4, -4), R=Arm("root", (-.054, .993, .337), (.9, -.8, -.3), (-.96, -.18, .21), (.14, -.96, -.22), HUG))
    return Loop(12, [K(0, note), K(.8, note.add(head=(1, 3, 0), R=(-.030, 0, 0))), K(1.35, note.but(head=(2, -10, 3), R=_side(.170, 1.040, .310)), go=True), K(1.9, show), K(2.7, show.add(R=(.012, -.022, .006), head=(3, 1, 0))), K(3.2, show.add(R=(.020, .004, 0))), K(4.6, show.add(R=(.014, -.006, 0), head=(1, 4, -1))),
                     K(5.2, step(show, word, "r", R=_side(.225, 1.160, .270, (0, .65, .75))), go=True), K(5.8, word), K(6.2, word.add(R=(0, -.028, .012), head=(4, 0, 0))), K(6.55, word.add(R=(0, .004, 0)), "out"), K(7.0, word.add(R=(.004, -.024, .010), head=(3, -4, 0))), K(8.1, word.add(R=(.002, -.006, .002), head=(1, -4, 0))),
                     K(8.7, step(word, done, "r", R=_side(.165, 1.070, .300)), go=True), K(9.3, done), K(10.9, done.add(head=(1, 4, 1))), K(11.45, note.but(spine=(8, 0, 0), head=(9, 4, 1), R=Arm("root", (.050, 1.050, .325), (.8, -1, -.4), (-.68, -.25, .68), (-.25, -.95, -.15), SOFT)), go=True)], alive(.7, 3.8))

# 班主任：重心压在撑台沿的左手上，右手插兜。抽出手竖一根指头「听好」，点两下；再朝右边一个学生摊手让他说，听着点头；低头在讲稿上点一点，手插回兜里接着讲。
@move("Podium", sex="m", pocket="R", pose="podium", who=BOTH[1], on=("counter",), held=(SCRIPT,), face=((0, "neutral"), (3.4, "gentle"), (7.6, "focus"), (10.4, "neutral")))
def podium_m(b):
    s = b.stand.but(hips=(.004, -.003, .082), pelvis=(2, -5, -1.2), spine=(5, -3, 1), l=Leg(.110, .115, 17, 0, .14), r=Leg(.098, .030, 14, 2, .08), L=_press(.195, .305, -6, .934))
    one = s.but(hips=(-.004, -.003, .084), pelvis=(2, -7, .8), spine=(6, -7, -.6), head=(0, -18, 3), R=Arm("root", (.235, 1.235, .255), (.9, -1, -.1), (-.05, .97, .22), (-.60, .10, .79), POINT))
    you = s.but(spine=(6, 11, 1), head=(0, 20, -4), r=Leg(.106, .070, 21, 0, .10), R=Arm("root", (.330, 1.085, .225), (.5, -1, -.45), (.75, .30, .58), (-.76, .62, .02), PALM))
    read = s.but(spine=(12, -3, 0), head=(15, -4, -2), R=_point(b, .055, .897, .400))
    up = read.but(spine=(7, -4, .5), head=(1, -4, 2), R=POCKET)
    return Loop(11.6, [K(0, up), K(.36, up.but(R=TO_POCKET), go=True), K(.86, up.but(spine=(6, -6, 0), R=_side(.195, 1.110, .290, (-.10, .55, .80))), go=True), K(1.3, one), K(1.6, one.add(R=(0, -.026, .014), head=(4, 0, 0))), K(1.9, one, "out"), K(2.3, one.add(R=(0, -.024, .012), head=(4, 3, 0))), K(3.0, one.add(R=(0, -.004, .002), head=(1, 4, 0))),
                       K(3.55, step(one, you, "r", R=_side(.285, 1.160, .280, (.20, .60, .75))), go=True), K(4.1, you), K(5.0, you.add(head=(5, 1, 0), R=(.004, -.010, 0))), K(5.4, you.add(head=(0, 1, 0))), K(5.8, you.add(head=(5, 0, 0))), K(6.6, you.add(head=(1, 0, 0), R=(0, -.008, 0))),
                       K(7.25, step(you, read, "r", R=_side(.180, 1.050, .330)), go=True), K(7.9, read), K(8.3, read.add(R=(0, .022, -.004))), K(8.5, read, "in"), K(9.2, read.add(R=(.030, .003, 0), head=(0, 4, 0))), K(9.85, up.but(head=(6, -4, 1), R=TO_POCKET), go=True), K(10.4, up)], alive(.7, 3.9))


# ---------------------------------------------------------------- 煮面
NET, PICK = Take("noodle_strainer", turn=(-29.7, -175.4, 80.8)), Take("cook_chopsticks")      # 漏勺绕着柄转过来拿：网口朝上，手腕是直的

# 拉面师傅：左手端着漏勺，右手长筷子把面拨散，筷子提起来抬眼看一下客人；沉一沉，提起来，右手往台沿上一撑，颠两下，停住控水；水滴干了，筷子回来把面理顺。
@move("Cook", sex="m", pose="cook", who=BOTH[1], on=("counter",), held=(NET, PICK), face=((0, "focus"), (1.8, "smile"), (3.3, "focus"), (8.6, "neutral")))
def cook(b):
    st = b.stand.but(hips=(-.006, -.004, .070), pelvis=(3, -3, 0), spine=(9, -3, 0), head=(12, -3, 3), l=Leg(.115, .095, 18, 0, .14), r=Leg(.105, .020, 16, 0, .10))
    net = lambda x, y, z, dip=-.15, sh=0, long=(.98, .17), elbow=(.4, -1, -.5): _tool(b, NET, (x, y, z), (long[0], dip, long[1]), (0, 1, 0), elbow, (0, .31, -.015), shrug=sh)
    pick = lambda x, y, z, long=(-.35, -.6, .72), face=(.21, .7, .68): _tool(b, PICK, (x, y, z), long, face, (.45, -1, -.6), (0, .20, 0))
    rest = Arm("root", (.215, .955, .300), (1, -.6, -.5), (-.25, -.12, 1), (-1, -.25, -.2), b.grip("cook_chopsticks"))
    a = st.but(L=net(.05, 1.04, .47), R=pick(.05, 1.08, .48)); hi = a.but(hips=(.004, -.004, .070), pelvis=(3, 1, 0), spine=(5, 5, 0), head=(0, 14, -4), R=pick(.105, 1.190, .41))
    sink = a.but(hips=(-.006, -.022, .090), spine=(12, -3, 0), L=net(.05, 1.005, .48), R=rest.move(x=.010, y=.055, z=.010))
    up = st.but(hips=(-.004, -.004, .070), pelvis=(2, -4, 0), spine=(4, -5, 1), head=(4, -10, 3), L=net(.05, 1.24, .46, -.08, 2), R=rest); hang = up.add(L=(0, -.030, .004), spine=(2, 0, 0), head=(3, 2, -1))
    down = st.but(hips=(-.006, -.032, .080), spine=(13, -4, 0), head=(11, -6, 2), L=net(.05, 1.05, .47, -.28), R=rest)
    flick = lambda t, y=0: (K(t, down.add(L=(0, y, 0)), "in"), K(t + .1, down.add(L=(0, y - .014, .002), spine=(1, 0, 0)), "out"))      # 一下子刹住，网兜里的水甩出去
    tidy = st.but(hips=(.003, -.004, .070), pelvis=(3, 2, -.5), spine=(10, 5, -.6), head=(14, 6, -6), L=net(.05, 1.08, .47, -.10, long=(.97, .21)), R=pick(.07, 1.12, .47, (-.50, -.52, .69), (.10, .78, .62)))
    return Loop(11, [K(0, a), K(.4, a.add(R=(.030, .010, .010)), go=True), K(.8, a.add(R=(-.012, -.012, .022)), go=True), K(1.2, a.add(R=(.026, .012, -.006)), go=True), K(1.65, a.add(R=(-.006, -.004, .012))), K(2.15, hi), K(2.6, hi.add(R=(.022, .010, .008), head=(1, 0, 0)), go=True), K(3.05, hi.add(R=(0, -.004, .006))),
                     K(3.65, sink), K(4.0, up.add(L=(0, .022, 0), spine=(-1, 0, 0))), K(4.25, up), *flick(4.45), K(4.8, up.add(L=(0, .008, 0)), "out"), K(4.95, up), *flick(5.15, -.012), K(5.5, up.add(L=(0, .006, 0)), "out"), K(6.0, hang), K(6.9, hang.add(L=(0, -.010, .002), head=(1, 1, 0))),
                     K(7.45, up.but(spine=(6, -3, 0), head=(9, -5, -1), L=net(.045, 1.17, .45, -.12), R=pick(.18, 1.15, .40)), go=True), K(8.0, tidy), K(8.4, tidy.add(R=(.022, .012, 0)), go=True), K(8.8, tidy.add(R=(-.008, -.006, .016)), go=True), K(9.2, tidy.add(R=(.004, 0, .004))), K(9.8, tidy.add(L=(0, -.006, 0), head=(1, 0, 0)))], alive(.6, 4.2), lag=dict(arms=0, spine=0))


# ---------------------------------------------------------------- 搅锅
LADLE = Take("ladle_soup", turn=(-59.8, -6.9, -82.0))      # 掉个头拿，勺头在小指那边：搅的时候竖着攥，舀起来不用翻手腕
HIP = Arm("hips", (.202, .120, -.012), (1, .10, -.45), (-.84, -.34, .42), (-.44, -.30, -.85), Grip(.80, .84, .88, .92, .7, .85, -.4), 1)      # 松松攥着拳叉在腰上
def _bowl(b, x, y, z, long=(-.15, -.95, .27), face=(-.73, .29, .62), elbow=(.8, -1, -.4)): return _tool(b, LADLE, (x, y, z), long, face, elbow, (0, .235, -.01))      # 勺底在哪

def _rounds(p, bowl, t, dt, n, r=.055, x=.02, z=.475):
    """勺底贴着锅底画 n 圈，身子跟着晃：往前推的那半圈慢，带回来快。"""
    out = []
    for i in range(n * 4 + 1):
        a = i * math.pi / 2; s, c = math.sin(a), math.cos(a)
        out.append(K(t + dt * (i + .18 * s), p.but(R=bowl(x + r * s, .945, z + r * .8 * c)).add(hips=(.004 * s, 0, .005 * c), spine=(1.5 * c, 1.5 * s, 0)), go=True))
    return out

# 叉着腰搅两圈半；舀起一勺凑近了闻，左手离了腰跟到底下接着，闭上眼；勺子放回锅里，左手撑到台沿上，抬头冲客人笑，手还慢慢搅着。
@move("Stir", pose="stir", who=BOTH[0], on=("counter",), held=(LADLE,), face=((0, "focus"), (4.9, "relief"), (7.15, "gentle"), (11.0, "focus")))
def stir(b):
    bowl = lambda *a, **k: _bowl(b, *a, **k)
    s = b.stand.but(hips=(-.010, -.008, .072), pelvis=(4, 3, 1.4), spine=(9, -3, -1.2), head=(12, -3, 3), l=Leg(.050, .040, 8), r=Leg(.050, .098, 7, 2, -.10), L=HIP, R=bowl(.02, .945, .475))
    cup = Arm("chest", (.018, -.115, .262), (.9, -1, -.2), (-.92, .02, .40), (.05, .78, -.62), Grip(.22, .26, .30, .36, .25, .25, -.4))
    smell = s.but(spine=(12, -3, -1), head=(12, 3, 7), L=cup.move(y=.028, z=.010), R=bowl(0, 1.262, .368, (-.74, -.26, .62), (-.2, 1, -.1), (.4, -1, -.2)))
    scoop = s.but(spine=(10, -3, -1), head=(14, 0, 4), L=way(HIP, HIP.move(x=.01, z=.10), 1, (-.5, .2, .8)), R=bowl(.03, .985, .45, (-.40, -.85, .35), (-.55, .60, .58)))
    rise = smell.but(spine=(11, -3, -1), head=(13, 2, 5), L=Arm("root", (.120, 1.050, .280), (.9, -1, -.3), (-.82, -.10, .56), (-.30, .30, -.90), SOFT), R=bowl(.015, 1.110, .415, (-.56, -.62, .55), (-.40, .80, .40), (.6, -1, -.3)))
    look_ = s.but(hips=(.008, -.004, .080), pelvis=(4, -4, -1.4), spine=(12, -6, 1.2), head=(-1, -14, -4), r=Leg(.058, -.004, 12, 16, -.04), L=_press(.180, y=.932))
    slow = lambda x, z: look_.but(R=bowl(.02 + x, .945, .475 + z))
    return Loop(12.6, [*_rounds(s, bowl, 0, .36, 2), K(3.3, s.but(R=bowl(.05, .945, .47))), K(3.7, scoop, go=True), K(4.15, rise, go=True), K(4.7, smell), K(5.6, smell.add(head=(4, 1, 0), R=(0, .004, -.002), L=(0, .004, 0))), K(6.7, smell.add(head=(-3, 1, 1))),
                       K(7.3, step(smell, look_, "r", L=Arm("root", (.110, 1.030, .300), (.8, -1, -.4), (-.55, -.20, .82), (-.80, -.25, -.55), SOFT), R=bowl(.04, 1.06, .42, (-.45, -.80, .40), (-.45, .70, .55))), go=True), K(7.9, slow(.03, 0)), K(8.6, slow(0, -.035), go=True), K(9.2, slow(-.035, 0), go=True), K(9.8, slow(0, .030), go=True), K(10.5, slow(.030, .010)),
                       K(11.3, step(look_, s, "r", L=way(look_.L, look_.L.move(x=.09, y=.10, z=-.13), 1, (-.2, -.5, .8), SOFT), R=bowl(.045, .945, .465)), go=True), K(12.0, s.but(R=bowl(.02, .945, .43)))], alive(.5, 4.2), lag=dict(arms=0))

# 男生左手朝外撑着台沿搅，搅得大；舀起一勺举高了看汤色，送回锅口上手腕一歪倒下去；左手叉回腰上，冲客人咧嘴一笑。
@move("Stir", sex="m", pose="stir", who=BOTH[1], on=("counter",), held=(LADLE,), face=((0, "neutral"), (4.4, "focus"), (7.7, "grin"), (10.6, "neutral")))
def stir_m(b):
    bowl = lambda *a, **k: _bowl(b, *a, **k)
    edge = _press(.210, .305, 34, .930, (.25, -.4, -1))
    s = b.stand.but(hips=(.004, -.008, .087), pelvis=(4, -4, -1), spine=(12, -5, .8), head=(12, 0, -3), l=Leg(.115, .095, 18, 0, .14), r=Leg(.105, .020, 16, 0, .10), L=edge, R=bowl(.02, .945, .48))
    high = s.but(hips=(0, -.007, .080), spine=(6, -4, .5), head=(10, -2, 4), R=bowl(0, 1.225, .41, (-.62, -.46, .64), (.05, 1, .20), (.4, -1, -.4)))
    pour = high.but(spine=(7, -5, .5), head=(17, -4, 5), R=bowl(-.03, 1.10, .49, (-.42, -.75, .51), (-.89, .45, -.07), (.4, -1, -.4)))
    grin_ = s.but(hips=(.012, -.004, .066), pelvis=(2, 2, 1), spine=(5, 0, -.8), head=(-1, 10, 4), l=Leg(.125, .105, 24, 0, .10), L=HIP)
    slow = lambda x, z: grin_.but(R=bowl(.02 + x, .945, .475 + z))
    return Loop(12, [*_rounds(s, bowl, 0, .34, 2, .062), K(3.2, s.but(R=bowl(.055, .945, .47))), K(3.65, s.but(spine=(10, -4, .8), R=bowl(.03, 1.0, .46, (-.40, -.82, .41), (-.45, .65, .60))), go=True), K(4.35, high), K(5.1, high.add(head=(1, 1, 1), R=(0, -.004, 0))), K(5.45, high.but(head=(14, -3, 5), R=bowl(-.015, 1.15, .465, (-.55, -.60, .58), (-.10, .95, .30), (.4, -1, -.4))), go=True), K(5.9, pour), K(6.5, pour.add(head=(1, 0, 0), R=(0, .006, 0))),
                     K(7.2, step(high, grin_, "l", L=way(edge, edge.move(x=.07, y=.09, z=-.12), 1, (-.1, -.5, .8), SOFT), R=bowl(.04, 1.04, .46, (-.35, -.85, .39), (-.55, .60, .58))), go=True), K(7.9, slow(.035, 0)), K(8.5, slow(0, -.040), go=True), K(9.1, slow(-.040, 0), go=True), K(9.7, slow(0, .030), go=True), K(10.3, slow(.030, .010)),
                     K(10.9, step(grin_, s, "l", L=way(edge, edge.move(x=.06, y=.09, z=-.12), 1, (-.1, -.5, .8), SOFT), R=bowl(.045, .945, .465)), go=True), K(11.5, s.but(R=bowl(.02, .945, .43)))], alive(.5, 4.0), lag=dict(arms=0))


# ---------------------------------------------------------------- 手冲咖啡
KETTLE, DRIP = Take("kettle_drip", turn=(-69.6, -10.8, 101.6)), Take("dripper_set", "desk", at=(-.15, 0, .43), turn=(0, 127, 0))      # 壶绕着柄转过来一点拿，搁在台面上手腕也不折
def _kettle(b, x, y, z, tilt=14, yaw=-62, elbow=(1, -.45, -.6)):
    """壶嘴尖在 (x, y, z)，往下歪 tilt 度，嘴朝 yaw 度（负的朝她左边）。"""
    a, t = math.radians(yaw), math.radians(tilt); s, c = math.sin(t), math.cos(t); return _tool(b, KETTLE, (x, y, z), (math.sin(a) * s, c, math.cos(a) * s), (math.sin(a) * c, -s, math.cos(a) * c), elbow, (0, .05, .275))

# 左手捏着滤杯的小把手（男生背在身后），右手提细嘴壶：先绕一小圈，把壶搁下、歪头等粉鼓包；再由里往外慢慢画三圈，低头盯着水线；一收水，又搁下壶，抬头看客人，等它滴完（女生左手搭到右手上）。
@move("Coffee", sex="fm", pose="coffee", who=BOTH, on=("counter",), held=(KETTLE, DRIP), face=((0, "focus"), (9.8, "gentle"), (12.4, "focus")))
def coffee(b):
    def rings(t, dt, n, r0, r1):
        for i in range(n * 4 + 1): a, r = i * math.pi / 2, r0 + (r1 - r0) * i / (n * 4); yield K(t + dt * i, p.but(R=_kettle(b, -.15 + r * math.sin(a), 1.135, .43 + r * math.cos(a))).add(spine=(.6 * math.cos(a), .8 * math.sin(a), 0)), go=True)
    if b.f:
        L = Arm("root", (.284, 1.075, .312), (.3, -1, -.5), (-.28, -.20, .94), (-.80, -.55, -.30), Grip(.48, .54, .62, .70, .40, .85, -.45))
        p = b.stand.but(hips=(-.008, -.008, .075), pelvis=(4, -8, 1.2), spine=(8, -12, -.8), head=(14, -12, 3), l=Leg(.050, .090, 8), r=Leg(.050, .030, 8, 2, -.10), L=L)
        look_ = p.but(hips=(.006, -.003, .068), pelvis=(3, 6, -1.2), spine=(5, 8, .8), head=(1, -5, -4), r=Leg(.058, .000, 13, 12, -.04), R=_kettle(b, .017, 1.034, .473, 0, -45, (1, -.6, -.5)), L=Arm("root", (-.136, 1.065, .278), (1, -.8, .1), (-.88, -.31, .35), (.16, -.89, -.41), Grip(.20, .24, .30, .36, .25, .4, -.45)))
        off, back = Arm("root", (.060, 1.080, .285), (.9, -1, 0), (-.90, .05, .40), (-.10, -.80, -.55), SOFT), Arm("root", (.075, 1.085, .290), (.9, -1, 0), (-.80, -.10, .60), (-.30, -.85, -.35), SOFT)
    else:
        L = off = back = Arm("hips", (.034, .135, -.112), (1, -.1, -.5), (-1, .12, -.06), (.05, .05, -1), Grip(.72, .80, .86, .92, .55, .7, -.5))
        p = b.stand.but(hips=(.004, -.006, .060), pelvis=(3, -10, -1), spine=(7, -14, .8), head=(14, -14, -3), l=Leg(.110, .125, 18, 0, .10), r=Leg(.100, .025, 22, 0, .06), L=L)
        look_ = p.but(hips=(-.004, -.004, .052), pelvis=(1, 2, -1), spine=(4, 2, .8), head=(2, 4, 4), r=Leg(.100, .012, 22, 0, .04), R=_kettle(b, .030, 1.034, .466, 0, -45, (1, -.6, -.5)))
    wait = p.but(hips=((-.008, -.010, .085) if b.f else (0, -.007, .066)), spine=(17, -14, -1), head=(18, -14, 8 if b.f else -6), R=_kettle(b, -.026, 1.034, .545, 0, -40, (1, -.6, -.5)))
    cut = p.but(R=_kettle(b, -.125, 1.180, .45, 0, -58, (1, -.6, -.5)))
    return Loop(13.4, [K(0, p.but(R=_kettle(b, -.15, 1.135, .44))), *rings(.4, .37, 1, .010, .016), K(2.45, wait), K(3.7, wait.add(head=(2, 1, 2))), *rings(4.5, .34, 3, .012, .034), K(8.95, cut),
                       K(9.45, step(cut, look_, "r", L=off, R=_kettle(b, .010, 1.165, .50, 0, -42, (.9, -.8, -.45))), go=True), K(10.1, look_), K(11.2, look_.add(head=(1, 3, 1))), K(12.1, look_.add(head=(0, -1, 0))), K(12.75, step(look_, p, "r", L=back, R=_kettle(b, -.020, 1.180, .48, 4, -46, (.9, -.8, -.45))), go=True)], alive(.5, 3.9), lag=dict(arms=0))


# ---------------------------------------------------------------- 揉面
# 两手拢住面，叠着掌根整个人压上去往前推，右手勾住远边往回折，三个来回；左手按住，右手拍两下，直起身拿手背抹一把汗，冲客人笑。
DOUGH = Take("dough", "desk", at=(0, 0, .44))
@move("Knead", pose="knead", who=BOTH[0], on=("counter",), held=(DOUGH,), face=((0, "focus"), (7.5, "grin"), (10.6, "focus")))
def knead(b):
    h = lambda x, y, z, f, p=(0, -1, .2), g=CURL, sh=0: Arm("root", (x, y, z), (.45, -.6, -.8), f, p, g, sh); HEEL, FLAT = Grip(.12, .15, .19, .24, .20, .45, -.4), Grip(.13, .16, .20, .26, .15, .35, -.4)
    s = b.stand.but(hips=(-.006, -.010, .055), pelvis=(5, -3, 1), spine=(11, -4, -.8), head=(11, -2, 3), l=Leg(.055, .105, 8), r=Leg(.062, -.015, 12, 4, -.06), L=h(.138, .974, .362, (-.40, -.20, .90), (-.92, -.40, .1)), R=h(.108, 1.006, .405, (-.62, -.25, .74), (-.70, -.70, .1)))
    over = s.but(hips=(-.006, -.006, .050), spine=(9, -3, -.6), L=h(.040, 1.045, .375, (-.30, .10, 1), g=HEEL), R=h(.060, 1.070, .350, (-.60, .02, .80)))
    push = s.but(hips=(-.002, -.014, .068), pelvis=(12, -4, .6), spine=(20, -5, 0), head=(14, -2, 2), L=h(.012, .998, .402, (-.22, .02, 1), g=Grip(.26, .31, .37, .43, .22, .45, -.4), sh=2), R=h(.034, 1.024, .396, (-.62, -.02, .80), g=Grip(.28, .33, .38, .44, .30, .35, -.4), sh=2), r=Leg(.062, -.015, 12, 20, -.06))
    hook = s.but(hips=(-.004, -.014, .080), pelvis=(8, 0, .8), spine=(18, 2, 0), head=(13, 0, 2), L=h(.110, .990, .390, (-.45, -.05, .90), (-.75, -.65, .1)), R=h(.040, 1.020, .455, (-.45, -.45, .80), (-.2, -.85, -.4)), r=Leg(.062, -.015, 12, 10, -.06))
    fold = s.but(hips=(-.006, -.010, .040), pelvis=(4, 3, 1), spine=(8, 6, -.6), head=(12, 2, 3), L=h(.125, .985, .365, (-.40, -.05, .90), (-.75, -.65, .1)), R=h(.050, 1.058, .385, (-.55, -.60, .60), (-.2, -.80, -.6)))
    ready = s.but(spine=(8, 0, -.4), head=(7, -2, 0), L=h(.140, .970, .358, (-.40, -.20, .90), (-.92, -.40, .1)), R=h(.070, 1.105, .350, (-.45, .20, .88), g=FLAT)); slap = ready.but(spine=(12, 0, -.4), head=(6, -2, 0), R=h(.050, 1.012, .372, (-.45, -.02, .90), g=FLAT)); pat = lambda t: (K(t, slap, "in"), K(t + .1, slap.add(R=(0, -.020, .005), spine=(1.5, 0, 0)), "out"))      # 拍下去，手还往面里陷一点
    wipe = s.but(hips=(.010, -.004, .062), pelvis=(3, 3, -1.2), spine=(5, 5, 1), head=(-6, -4, -5), r=Leg(.062, -.015, 12, 12, -.06), L=_press(.150, .285, y=.935), R=Arm("head", (.090, .158, .128), (1, -.12, .08), (-.95, .05, -.10), (-.10, .05, 1), Grip(.50, .55, .60, .65, .45, .5, -.4), 6))
    raise_ = wipe.but(R=Arm("head", (.235, -.030, .130), (1, -.8, 0), (-.30, .92, .20), (-.45, .05, .88), SOFT, 4)); keys = []
    for i in range(3): t = 2 * i; keys += [K(t, s), K(t + .32, over, go=True), K(t + .78, push), K(t + 1.02, push.add(hips=(0, -.004, .006), spine=(2, 0, 0), L=(0, -.004, .008), R=(0, -.004, .008)), "out"), K(t + 1.36, hook, go=True), K(t + 1.72, fold)]
    return Loop(11.6, keys + [K(6, s), K(6.35, ready), *pat(6.54), K(6.88, ready.add(R=(0, .010, 0))), *pat(7.08), K(7.5, slap), K(7.9, raise_, go=True), K(8.4, wipe), K(9.0, wipe.add(R=(-.012, .003, .003), head=(0, 3, 1))), K(10.0, wipe.add(R=(-.008, -.001, .003), head=(1, 1, 0))), K(10.6, raise_.but(head=(3, -4, -2)), go=True)], alive(.4, 3.9), lag=dict(arms=0, spine=0))


# ---------------------------------------------------------------- 修表
PUT = 9.5                                             # 放大镜搁到桌上的那一刻：手里那只收起来，桌上那只露出来
TWEEZE, LOUPE = Take("tweezers"), Take("loupe_eye", "L", at=(.0165, -.0087, .0379), boy=(.0195, 0, .0415), when=(0, PUT)); BENCH = (Take("watch_open", "desk", at=(0, 0, .40), turn=(-90, 180, 0)), Take("loupe_eye", "desk", at=(-.150, .018, .360), turn=(0, -60, -90), when=(PUT, 99)))

# 修表匠：把放大镜夹到左眼上，凑近了拿镊子一点一点拨；夹起个零件对着光看看（男生往后靠着看），放回去；搁下放大镜，直起腰，左手搭过去捏一捏发酸的右肩，闭眼缓一口气，又拿起来。
@move("Repair", sex="fm", pose="repair", seat=True, desk=True, who=BOTH, on=("chair", "desk"), held=(TWEEZE, LOUPE, *BENCH), face=((0, "focus"), (10.3, "relief"), (12.9, "neutral")))
def repair(b):
    near = .035 if b.f else .025; sit = b.table.but(l=b.table.l.but(z=b.table.l.z + near), r=b.table.r.but(z=b.table.r.z + near))      # 往桌子跟前坐，胳膊肘才搁得到桌面上
    lean = lambda z, low, high, head, **k: sit.but(hips=(0, -.377, z + near), pelvis=low, spine=high, head=head, **k)
    lens, fine = Grip(.44, .53, .67, .78, .30, .83, -.2) if b.f else Grip(.58, .73, .78, .84, .56, .85, -.2), Grip(.45, .48, .56, .66, .62, .90, 0)      # 捏放大镜、捏镊子
    eye = lambda *gaze: _tool(b, LOUPE, (-.038, .066, .110), turn(about(20, unit(V(*gaze))), flat(V(.10, 1, -.25), unit(V(*gaze)))), gaze, (.10, -1, .30), (0, 0, -.027), "head", grip=lens)      # 从下面托着，小臂竖着靠在桌沿上，手才稳
    pick = lambda x=0, y=.728, z=.40, long=(-.75, -.64, .13), face=(.57, -.54, .62), elbow=(.9, -.4, -.6): _tool(b, TWEEZE, (x, y, z), long, face, elbow, (0, .082, 0), grip=fine)
    work = lean(-.030, (10, 0, 0), (35 if b.f else 36, -2, 0), (17, -2, 4), L=eye(.05, -.40, .92), R=pick())
    light = lean(-.030, (8, 0, 0), (24, 2, -1), (4, 9, 6), L=eye(.12, -.12, 1), R=pick(.100, 1.020, .46, (-.84, .54, .05), (-.30, -.60, .74), (1, -.9, -.2))) if b.f else lean(-.045, (3, 0, 0), (15, 4, -1), (-2, 12, 6), L=eye(.18, -.02, 1), R=pick(.170, 1.080, .34, (-.84, .54, .05), (-.30, -.60, .74), (1, -.8, 0)))
    lay = Arm("root", (.150, .757, .300), (1, -.35, -.4), (-.35, -.02, .93), (-.93, -.25, -.30), fine)
    down = lean(-.030, (7, 0, 0), (22, -2, 0), (10, -10, 2), L=_tool(b, LOUPE, (-.150, .728, .360), (.50, 0, .87), (-.87, 0, .50), (.3, -1, -.7), grip=lens), R=pick(.012, .952, .405, (-.92, .34, -.19), (-.36, -.59, .72), (.4, -1, -.4))); let = down.but(L=Arm("root", (.215, .800, .290), (.7, -.8, -.7), (-.30, -.05, .95), (-.55, -.80, -.10), SOFT))
    rest = lean(-.040, *(((2, 0, 0), (7, 3, -1), (-3, -4, -10)) if b.f else ((1, 0, 0), (5, 2, 0), (-5, -5, -9))), R=lay, L=Arm("chest", *(((-.062, .090, .099), (.55, -.85, .5), (-.88, .27, -.39), (-.22, -.95, -.19)) if b.f else ((-.080, .068, .097), (.5, -1, .5), (-.77, .38, -.51), (-.41, -.91, -.07))), Grip(.32, .40, .48, .56, .25, .45, -.4), 2)); half = rest.but(L=Arm("chest", (.050, -.095, .235), (.7, -1, 0), (-.75, .50, .45), (-.55, -.45, -.70), SOFT))
    knead_ = rest.add(gripL=(.16, .16, .16, .16, 0, 0, 0), head=(1, 0, -3)); keys = [K(0, down), K(.6, down.but(spine=(25, -2, 0), head=(12, -4, 3), L=Arm("root", (.140, .860, .330), (.8, -1, -.2), (-.25, .70, .65), (-.90, -.10, -.35), lens)), go=True), K(1.2, work)]
    for t, x, y, z in ((1.75, -.003, .006, .002), (2.1, .003, 0, .004), (2.6, .002, .001, .003), (2.95, -.004, .008, -.002), (3.35, -.002, 0, .001), (4.0, .001, .001, 0), (4.35, .004, .007, .003), (4.7, 0, 0, 0)): keys.append(K(t, work.add(R=(x, y, z), head=(0, 60 * x, 0)), "out"))
    return Loop(13.8, keys + [K(5.35, work.but(spine=(30, -2, 0), head=(11, 1, 5), R=pick(.060, .865, .43, (-.85, -.35, .12), (.30, -.75, .68), (1, -.9, -.2))), go=True), K(6.0, light), K(6.9, light.add(R=(.008, .006, 0), head=(0, 2, 2))), K(7.6, light.add(R=(0, .002, .004), head=(1, -1, -1))), K(8.15, work.but(spine=(31, -2, 0), R=pick(.060, .855, .43, (-.85, -.40, .12), (.35, -.75, .68), (1, -.9, -.2))), go=True), K(8.5, work),
                              K(9.05, down.but(L=down.L.move(y=.080, z=-.010)), go=True), K(9.4, down), K(9.65, let), K(10.1, half, go=True), K(10.6, rest), K(11.1, knead_), K(11.5, rest.add(head=(0, 1, 1))), K(11.9, knead_), K(12.4, rest.add(head=(1, 2, 3))), K(13.0, half, go=True), K(13.45, let)], alive(.35, 4.6), lag=dict(arms=0))


# ---------------------------------------------------------------- 算命
BALL = Take("crystal_ball", "desk", at=(0, 0, .42)); AIR = Grip(.06, .12, .20, .29, .10, .15, -.15)
def _orb(side, high, gap=.045, fingers=(-.2, .4, .85), elbow=(1, -.8, -.3), grip=AIR):
    """掌心隔着 gap 对着水晶球：side 是绕到球的哪一边（0 正侧面，90 靠她这边，负的绕到前面），high 从球心往上几度。"""
    a, e = math.radians(side), math.radians(high); n = V(math.cos(e) * math.cos(a), math.sin(e), -math.cos(e) * math.sin(a)); f = unit(flat(V(*fingers), n)); return Arm("root", tuple(V(0, .798, .42) + n * (.082 + gap) - f * .085), elbow, tuple(f), tuple(-n), grip)

# 算命的：两只手一高一低绕着水晶球慢慢转，眼神放空，中间越过球瞟客人一眼；忽然看见什么，凑过去拿指尖点在球上；坐直了，一手悬在球上、一手托在旁边，抬起眼睛看着人笑。
@move("Fortune", pose="fortune", seat=True, desk=True, who=BOTH[0], on=("chair", "desk"), held=(BALL,), face=((0, "distant"), (6.4, "focus"), (9.1, "smug"), (12.0, "distant")))
def fortune(b):
    lean = lambda z, low, high, head, **k: b.table.but(hips=(0, -.377, z), pelvis=low, spine=high, head=head, **k)
    def turn_(u, lag=.40):
        """转到第几圈了。右手比左手晚 lag 圈。"""
        def hand(v): c, s = math.cos(2 * math.pi * v), math.sin(2 * math.pi * v); return _orb(6 + 28 * c, 26 + 14 * c + 18 * s, .045 + .008 * s, (-.20 + .08 * c - .10 * s, .37 + .25 * c, .88))
        c, s = math.cos(2 * math.pi * u), math.sin(2 * math.pi * u); return lean(-.020, (5, 0, 0), (13 + s, 3 * c, c), (10 + s, 4 * c, 1 + 3.5 * c), L=hand(u), R=hand(u - lag))
    def glance(t, T):
        """第二圈转到一半，抬起头越过球看客人一眼，停半秒再低回去；手不停。"""
        w = max(0, min(1, (t - 4.0) / .45, (5.4 - t) / .5)); w *= w * (3 - 2 * w); return dict(spine=(-2 * w, 0, 0), head=(-13 * w, 4 * w, 0))
    tap = lambda x, y: _point(b, x, .798 + y, .42 - math.sqrt(.065 ** 2 - x * x - y * y), (-.55, .02, .83), (-.70, -.62, -.35), (1, -1, -.3))      # 指尖贴着球面
    peer = lean(.015, (11, 0, 0), (28, -4, 0), (13, 3, 7), L=_orb(0, -22, .016, (-.30, .10, .95), grip=Grip(.24, .22, .20, .18, .30, .3, -.3)), R=tap(.040, .036))
    look_ = lean(-.030, (3, 0, 0), (9, 4, 1), (5, -3, -6), L=_orb(-10, -25, .030, (-.5, .1, .85)), R=_orb(75, 72, .060, (-.75, .1, .65)))
    return Loop(12.6, [*[K(.78 * i, turn_(i / 4), go=True) for i in range(9)], K(6.9, peer), K(7.4, peer.but(R=tap(.029, .042), head=(13, 1, 8))), K(8.4, peer.but(R=tap(.036, .031), head=(14, 2, 7))), K(9.3, look_), K(10.4, look_.add(head=(1, 1, -1), R=(.006, .008, 0))), K(11.5, look_.add(head=(0, 1, 0), R=(0, .002, 0)))], alive(.6, 3.7), glance, lag=dict(arms=.02))
