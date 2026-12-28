"""路人的身段：老人、小孩、上班的、酷的、害羞的、店员、大块头、活泼的、温柔的、当班的，远远看剪影就分得出来。
每种人先在 _样子(b) 里摆好一副站姿：站的从它起、回到它，走的借它的手。"""
from k import *
from .run import stride

WHO = ("crowd_girl_b", "crowd_boy_a")
S = lambda q, k=1: math.sin(2 * math.pi * k * q)
# 最后一个数是四指张开多少：手伸着要取负的才并得拢，攥成拳反过来取正的，不然小指尖翘出来。弯到 .4 到 .7 又不包着东西就像鸡爪，别用
EASY = Grip(.12, .15, .18, .22, .5, .2, -1.0)          # 松着，女的垂手
LIGHT = Grip(1.06, 1.08, 1.10, 1.12, 1.2, .6, .65)     # 松松攥着，拇指压在食指外面
FLATLY = Grip(.10, .12, .14, .16, .5, .2, -.9)         # 四指并着，叠手、搭手
HELD = Grip(.62, .64, .66, .68, .6, .6)                # 圈着另一只手、手腕

def _pocket(b, deep=0, swing=0):
    """手插在兜里，只露着袖口，肘朝后。deep 插得更深、肘更靠后多少（两只手别一样）；swing 走路时手指跟着这条大腿往前（1）往后（-1）偏，大腿往前时手腕往后让，免得戳出来。"""
    at, (x, y, z), palm = ((.138, .040, .030), (-.30, -1, .10), (-1, .1, -.05)) if b.f else ((.124, .012, .000), (-.26, -1, .12), (-1, .1, 0))
    return Arm("hips", (at[0] + deep * .2, at[1] + deep * .55, at[2] - deep - .020 * max(0, swing) ** 1.5), (.7, .05, -1), (x, y, z + .25 * swing), palm, FIST)

def _fold(x, y, z, drop, elbow, shrug):
    """两手在身前叠着，右手盖着左手背。x、y、z 左手腕在哪（对着胯量），drop 手指往下斜多少。"""
    return dict(L=Arm("hips", (x, y, z), elbow, (-1, -drop, .02), (-.10, .05, -1), FLATLY, shrug), R=Arm("hips", (x - .008, y + .011, z + .024), elbow, (-1, -drop - .1, 0), (-.08, .05, -1), FLATLY, shrug))

def _shift(p, side, much=1):
    """重心挪到右脚（1）或者左脚（-1）上：胯送过去，肩膀反着收一点，头还在两脚中间。"""
    return p.add(hips=(.012 * side * much, -.003 * much, 0), pelvis=(0, 0, -1.6 * side * much), spine=(0, 0, 1.3 * side * much))

def _walk(b, trail=.05, spring=0, stance=.62, upper=None, fold=1, kick=.55, *, push, time, rise=.27, flop=10, cross=.2, **k):
    """垫在 walk 上：它的两只脚摆得偏前，前脚落地够不着、后腿离了地还拖着，一路直着腿。这里两只脚都往后挪 trail 米；push 是离地时脚跟总共抬几度，其中 kick 这么多
    留到最后一下才蹬，膝盖一路弯着离地；抬起来的那条先折膝盖再往前带（fold 折多少），脚尖离地不快过 rise 米/秒；spring 是撑着的那只脚早早踮起来几度，走到正中最高。
    手腕重算：walk 按 .441 的臂长摆，这些人只有 .39 到 .42，照搬过来胳膊就绷直了。往前甩的手收到身前、往后甩的让开裙子（cross），手腕松着，手比小臂慢 flop 度。"""
    bump = lambda x: math.cos(math.pi / 2 * max(-1, min(1, x))) ** 2
    def leg(a, u):
        u %= 1; v = max(0, (u - stance) / (1 - stance)); off = fold * math.sin(math.pi * v ** .8) ** 2; high = a.y + .02 * off * (1 - v)
        heel = a.heel + spring * bump(2 * u / stance - 1) + 26 * off * (1 - v) + push * kick * bump((u - stance - .03) / .16)
        bent = max(.01, heel / 44); tip = .03 * (.5 - math.sin(math.asin(2 * math.tanh(bent) / bent - 1) / 3))          # 脚尖顶多折 40 度，再折鞋面就裂开、露出袜子；脚跟再往上抬就拿鞋尖点着地
        return a.but(z=a.z - trail + .10 * off - .06 * fold * math.sin(math.pi * v ** 3) ** 2, y=math.hypot(tip, high and high * math.tanh(rise * v * (1 - stance) * time / high)), heel=heel)
    def arm(a, u):
        x, y, z = a.at; x -= cross * z; c = (.889 if b.f else .948) * math.sqrt(1 - x * x / (y * y + z * z))
        return a.but(at=(x, y * c, z * c), elbow=(.2, 0, -1), fingers=tuple(turn(about(-flop * S(u), X), V(*a.fingers))), palm=(-1, 0, -.6))
    def up(p, q):
        p = p.but(l=leg(p.l, q), r=leg(p.r, q + .5), L=arm(p.L, q + .47), R=arm(p.R, q - .03))
        return upper(p, q) if upper else p
    return walk(b, time=time, stance=stance, upper=up, push=push * (1 - kick), **k)


# ---------------------------------------------------------------- 老人
def _elder(b):
    """背驼着、膝盖不伸直，头抬着。奶奶右手攥着拳撑住后腰，左手扶在大腿上；爷爷两脚叉开，手背在身后，右手攥着左手腕。"""
    if b.f: return Pose(hips=(-.002, -.024, -.021), pelvis=(-3, 3, .8), spine=(25, -3, -.6), head=(1, 4, 4), l=Leg(.070, -.016, 22, 0, .10), r=Leg(.074, .040, 16, 0, .08),
                        R=Arm("hips", (.092, .096, -.092), (1, .05, -.60), (-1, -.42, -.10), (.10, .20, -1), LIGHT, 8), L=Arm("hips", (.108, .010, .114), (1, 0, -.6), (-.30, -1, .50), (-.30, -.30, -1), EASY, 8))
    return Pose(hips=(.002, -.026, -.020), pelvis=(-6, -5, -.6), spine=(25, 6, .8), head=(1, -4, -4), l=Leg(.112, .050, 28, 0, .27), r=Leg(.104, -.020, 24, 0, .25),
                L=Arm("hips", (.040, .082, -.146), (1, -.05, -.3), (-1, -.45, .06), (.02, .1, -1), LIGHT, 6), R=Arm("hips", (.046, .084, -.104), (.7, -.15, -.9), (-1, -.10, .02), (.02, .1, -1), HELD, 1))

# 奶奶撑着腰直一直身子、舒口气，捶三下后腰，再扭头看看旁边，点一下头；爷爷扭头听人说话，嗯嗯地点两下，又看看另一边。
@move("Stand_elder", sex="fm", who=WHO)
def elder_stand(b):
    s = _elder(b)
    if b.f:
        up = s.add(hips=(.002, .016, .036), pelvis=(-4, 0, 0), spine=(-28, 0, 0), head=(-12, 0, -3), shrug=-3).but(L=Arm("hips", (.120, .006, .100), (1, 0, -.6), (-.20, -1, .42), (-.40, -.20, -1), EASY, 5)); half = s.add(hips=(.001, .007, .016), pelvis=(-2, 0, 0), spine=(-13, -2, 0), head=(-4, -4, -2), L=(.004, -.004, 0)); off = half.add(R=(.008, .012, -.075)); hit = half.add(hips=(0, 0, .005))
        side = _shift(s.but(head=(2, -24, -4), spine=(23, -12, 0)), -1)
        return Loop(12.5, [K(0, s), K(1.4, s.add(spine=(1, 0, 0), head=(1, 0, 0))), K(1.95, s.add(spine=(4, 0, 0), hips=(0, -.008, -.004), head=(4, 0, 0))), K(3.0, up, "out"), K(4.1, up.add(head=(2, 1, 0), spine=(2, 0, 0))), K(4.65, off, go=True), K(4.85, hit, go=True), K(5.05, off, go=True), K(5.25, hit, go=True), K(5.45, off, go=True), K(5.65, hit),
                           K(6.8, s), K(7.8, side), K(8.7, side.add(head=(0, -2, -1))), K(9.05, side.add(head=(9, 0, 0), spine=(2, 0, 0)), go=True), K(9.5, side), K(11.0, s)], alive(.9, 3.7))
    side = _shift(s.but(head=(-1, 26, 4), spine=(23, 12, 0)), 1); nod = side.add(head=(9, 0, 0), spine=(4, 0, 0), hips=(0, -.004, 0)); other = _shift(s.but(head=(1, -20, -2), spine=(25, -7, .4)), -1)
    return Loop(12, [K(0, s), K(2.2, s.add(spine=(1, 0, 0))), K(3.3, side), K(4.5, side.add(head=(0, 2, 1))), K(4.85, nod, go=True), K(5.2, side.add(head=(1, 0, 0)), go=True), K(5.55, nod.add(head=(-2, 0, 0)), go=True), K(6.1, side), K(7.4, side.add(head=(1, -2, 0))), K(8.6, other), K(10.0, other.add(head=(0, -2, 0))), K(11.2, s)], alive(.9, 3.7))

# 步子碎，脚离地不高，膝盖一直弯着，肩膀跟着步子一沉一沉；手还是那么撑着、背着，头抬着看路。
@move("Walk_elder", sex="fm", who=WHO)
def elder_walk(b):
    e = _elder(b)
    def up(p, q): p = p.but(R=e.R, L=p.L.but(shrug=8) if b.f else e.L); return p.add(spine=(0, 0, 2 * S(q - .06)), head=(0, 0, S(q - .10)))
    return _walk(b, .015, fold=.5, time=.86, speed=.80, stance=.68, width=.058 if b.f else .086, yaw=10 if b.f else 20, lift=.014, strike=4, push=18, knee=.07 if b.f else .20, bob=.007, sway=.016, twist=3, drop=2, lean=-6, chest=2, nod=1.2, hips=-.024,
                arms=(4, 8), bend=(14, 24), out=.092, head=(0, 0, 0), spine=(31, 0, 0), grip=EASY, upper=up)


# ---------------------------------------------------------------- 小孩
WING = Grip(.02, .05, .09, .14, .10, .1, .35)
def _wing(x, y, z, back=0):
    """手掌朝下往两边翘着，像小企鹅。"""
    return Arm("shoulder", (x, y, z), (.5, .1, -1), (.95, -.50, .20 - back), (-.45, -1, .05), WING, 2)
def _child(b): return Pose(hips=(.002, -.005, -.006), pelvis=(3, 2, 0), spine=(-3, -2, .2), head=(-4, 2, 6), L=_wing(.205, -.285, -.030), R=_wing(.140, -.375, -.050), l=Leg(.050, -.014, -4, 0, -.05), r=Leg(.052, .052, -8, 0, -.08))

# 站不住：蹲一下踮起脚、手搭凉棚往远处看，摇摇晃晃撑一会儿落下来；身子左右一转一转地甩手；歪着头伸出一只脚拿脚尖点地。
@move("Stand_child", who="deepseek")
def child_stand(b):
    s = _child(b)
    dip = s.add(hips=(0, -.055, -.018), pelvis=(4, 0, 0), spine=(8, 0, 0), head=(2, 0, -4), L=(-.02, -.010, -.05), R=(-.02, -.010, -.05))
    peek = s.but(hips=(0, .036, .012), pelvis=(-1, 0, 0), spine=(-7, 0, 0), head=(-10, 5, 3), L=_wing(.300, -.220, -.090, .2), R=Arm("head", (.172, .140, .085), (1, -.5, .1), (-.92, .16, .36), (-.05, -1, .10), Grip(.06, .08, .11, .15, .2, .7), 4), l=s.l.but(heel=30), r=s.r.but(heel=40))
    way = s.but(hips=(0, .010, .004), spine=(0, 0, 0), head=(-4, 3, 0), L=_wing(.250, -.270, -.070, .2), R=Arm("chest", (.300, -.060, .190), (.8, -.7, -.3), (.05, .55, .70), (-.40, -.80, .40), WING, 3), l=s.l.but(heel=16), r=s.r.but(heel=20))
    fore, aft = Arm("shoulder", (.020, -.270, .270), (.6, -.2, -.6), (-.55, -.55, .75), (-.4, -.3, -1), OPEN), _wing(.265, -.255, -.180, .7)
    spin = s.but(hips=(0, -.020, -.008), pelvis=(4, 8, 0), spine=(2, 24, 0), head=(-3, 6, 5), L=fore, R=aft); back = spin.but(pelvis=(4, -8, 0), spine=(2, -24, 0), head=(-3, -6, -5), L=aft, R=fore)
    tilt = s.but(hips=(-.006, -.008, -.004), pelvis=(3, 4, .6), spine=(-2, -3, -.4), head=(-3, -8, -8), r=Leg(.050, .165, -6, 35, -.06)); tap = tilt.but(r=Leg(.050, .165, -6, 10, -.06)); step = s.but(hips=(-.005, -.006, -.005), head=(-3, -4, -2), r=Leg(.052, .110, -8, 26, -.08, .050))
    return Loop(10.5, [K(0, s), K(1.2, s.add(head=(0, 0, -1))), K(1.55, dip), K(1.76, way, go=True), K(2.0, peek), K(2.4, peek.add(hips=(.010, .002, 0), head=(-1, 5, -4), L=(.01, .02, 0), R=(0, -.02, 0))), K(3.0, peek.add(hips=(-.008, -.002, 0), head=(0, -10, 1), L=(0, -.02, 0), R=(.01, .02, 0))), K(3.25, way, go=True), K(3.5, dip.add(spine=(-3, 0, 0))), K(3.85, s),
                       K(4.7, s.add(head=(0, 3, -2))), K(5.1, spin, go=True), K(5.55, back, go=True), K(6.0, spin, go=True), K(6.5, back.add(hips=(0, .004, 0))), K(7.1, s), K(7.35, step, go=True), K(7.6, tilt), K(8.1, tap, go=True), K(8.3, tilt, go=True), K(8.5, tap, go=True), K(8.75, tilt), K(9.3, tilt.add(head=(0, 3, 2))), K(9.55, step, go=True), K(9.85, s)], alive(.8, 3))

def _skip(b, up, **k):
    """小孩的腿用 run.py 的 stride，照大腿和膝盖的角度摆，抬得起来；上半身换成 up(姿势, 相位)。"""
    c = stride(b, arm=dict(size=(.2, .2), reach=(0, 0), bend=(0, 0), out=0, inn=(0, 0), grip=WING), yaw=0, **k); return Cycle(c.length, lambda q: up(c.fn(q), q))

# 一蹦一蹦：撑着的那只脚踮起来，另一条膝盖提得高高的，走到正中弹得最高；两只小翅膀一高一低地扇，身子跟着左右摇。
@move("Walk_child", who="deepseek")
def child_walk(b):
    def up(p, q):
        w = S(q + .20); h = lambda k: _wing(.215, -.300 + .080 * k * w, -.020 - .050 * k * w, .1)
        return p.but(L=h(-1), R=h(1)).add(head=(0, 0, -4 * S(q + .16)), spine=(0, 0, -1.2 * S(q + .18)))
    return _skip(b, up, time=.74, speed=1.25, land=.17, leave=-.30, hips=.016, bob=1.7, width=.046, lean=(3, 1), head=(-5, 0, 0), heel=(8, .2, 0, 55, .85, 1.1),
                 leg=((.10, 8, 62, 55), (.22, 17, 82, 48), (.36, 36, 92, 33), (.50, 49, 84, 16), (.64, 48, 62, 4), (.78, 38, 38, -3), (.90, 26, 21, -7)))

# 张开手往后伸着当翅膀，挺着胸往前冲，脚后跟往后踢得老高。
@move("Run_child", who="deepseek")
def child_run(b):
    def up(p, q):
        r = S(q + .28); a = lambda k: Arm("chest", (.392, -.262 + .065 * r * k, -.150), (.2, -.2, -1), (1, -.45, -.45), (-.2, -1, -.1), WING)
        return p.but(L=a(1), R=a(-1)).add(spine=(0, 0, 2.5 * r), head=(0, 0, 2 * r))
    return _skip(b, up, time=.50, speed=3.0, land=.15, leave=-.36, hips=-.020, bob=1.5, width=.042, lean=(11, 15), head=(-9, 0, 0), heel=(4, .3, 0, 50, 1.4, .9),
                 leg=((.08, -21, 40, 56), (.16, -15, 66, 66), (.26, 1, 88, 70), (.39, 23, 94, 60), (.53, 42, 84, 40), (.67, 51, 66, 16), (.77, 48, 48, 4), (.85, 42, 33, 0), (.925, 32, 25, -2)))


# ---------------------------------------------------------------- 上班的
def _bag(b, z=0): return Arm("shoulder", (.118 if b.f else .085, -.369 if b.f else -.404, .025 + z), (.4, 0, -1), (.02, -1, .04), (-1, 0, -.05), LIGHT, -6)      # 拎着包：胳膊坠着，手指勾着提手
def _office(b):
    """右手拎包，站得笔直。女的左手横过来握着右胳膊肘，男的左手按着领带下摆。"""
    if b.f: return Pose(hips=(.006, -.0065, .004), pelvis=(3, -5, -1), spine=(-1, 3, .8), head=(0, 2, -3), R=_bag(b), l=Leg(.038, .056, 2, 2, -.08), r=Leg(.046, -.016, 14),
                        L=Arm("chest", (-.062, -.200, .140), (1, -.7, -.35), (-1, -.05, -.55), (.3, .1, -1), Grip(.26, .30, .34, .38, .5, .2, -1.0)))
    return Pose(hips=(-.004, -.005, .010), pelvis=(-4, 5, .4), spine=(.4, -4, -.2), head=(-2, -3, 2), R=_bag(b), l=Leg(.066, -.010, 10, 0, .04), r=Leg(.062, .026, 14, 0, .06),
                L=Arm("hips", (.084, .114, .130), (1, -.1, -.7), (-1, -.12, .05), (-.1, .05, -1), FLATLY))

# 等车：抬起左腕看一眼表，把手一放，踮起后脚往路那边探着望，望了一会儿没来，肩膀一沉收回来。
@move("Stand_office", sex="fm", held=(Take("briefcase"),), who=WHO)
def office_stand(b):
    s = _office(b); f = b.f
    watch = s.but(head=(13, -10, -4), spine=(3, -3, .4), L=Arm("chest", (.030, -.085, .220), (.8, -1, -.1), (-1, .42, .05), (-.20, -.75, -.6), LIGHT, 2))
    lift = s.but(head=(5, -6, -1), spine=(1, 0, .4), L=Arm("chest", (.000, -.165, .205), (1, -.7, -.5), (-.9, -.1, .10), (-.2, -.3, -1), LIGHT, 1))
    up = s.but(l=s.l.but(heel=9)) if b.m else s.but(r=s.r.but(heel=9)); far = up.but(head=(-3, 30, 3), spine=(3, 13, .4), L=Arm("shoulder", (.120, -.354, .108) if f else (.104, -.392, .062), (.5, 0, -1), (-.04, -1, .28), (-1, 0, -.5), EASY if f else LIGHT, -1)).add(hips=(.004, .005 if f else .001, .022), pelvis=(0, 5, 0)); drop = far.but(L=lift.L, head=(-1, 16, 1)); sigh = s.add(spine=(4, 1, 0), head=(4, 5, 0), hips=(0, -.004, 0), shrug=-3)
    return Loop(14, [K(0, s), K(3.4, s.add(head=(1, -2, 0))), K(3.95, lift, go=True), K(4.55, watch, "out"), K(6.0, watch.add(head=(1, 0, 0), L=(0, -.006, 0))), K(6.5, drop, go=True), K(7.15, far, "out"), K(8.9, far.add(head=(0, 4, 0), spine=(1, 1, 0))), K(9.35, drop, go=True), K(9.9, s.add(head=(0, 8, 0), spine=(-2, 0, 0), shrug=3)), K(10.5, sigh), K(12.0, s)], alive(.7, 4))

# 又快又直，眼睛只看前面；拎包的手坠着几乎不动，另一只手摆得干脆。
@move("Walk_office", sex="fm", held=(Take("briefcase"),), who=WHO)
def office_walk(b):
    def up(p, q): return p.but(R=_bag(b, .020 * S(q + .25)))
    return _walk(b, time=.90, speed=1.48, stance=.60, width=.044 if b.f else .068, yaw=2 if b.f else 7, lift=.042, strike=18, push=66, bob=.021, hips=-.019, sway=.012, twist=4.5, drop=2, lean=6, chest=3.5, nod=.8,
                arms=(20, 28), bend=(14, 34), out=.085 if b.f else .070, head=(-1, 0, 0), grip=EASY if b.f else LIGHT, upper=up)


# ---------------------------------------------------------------- 酷的
def _cool(b):
    """左手深深插在兜里、肘支出去，右手随便垂着，下巴抬一点；重心歇在一条腿上，另一只脚往外一搁。"""
    if b.f: return Pose(hips=(-.010, -.011, .016), pelvis=(-4, 7, 1.4), spine=(-2, -7, -1.2), head=(-4, -8, 5), L=_pocket(b, .040), R=Arm("shoulder", (.124, -.362, .034), (.4, 0, -1), (.02, -1, .16), (-1, 0, -.7), EASY, -1), l=Leg(.046, -.024, 14), r=Leg(.110, .120, 30, 0, .10))
    return Pose(hips=(.009, -.011, .016), pelvis=(-4, -8, -2.2), spine=(.4, 9, 1.8), head=(-6, 9, -5), L=_pocket(b, .020).but(elbow=(1, .1, -.7)), R=Arm("shoulder", (.098, -.398, .026), (.5, 0, -1), (-.02, -1, .14), (-1, 0, -.35), LIGHT, -1), l=Leg(.164, .112, 38, 0, .30), r=Leg(.068, -.026, 10, 0, .06))

# 插着兜懒懒站着，慢慢转头看那边，搁在外面的脚尖跟着点几下，再冲这边抬抬下巴。
@move("Stand_cool", sex="fm", who=WHO)
def cool_stand(b):
    s = _cool(b); k = 1 if b.f else -1; foot = "r" if b.f else "l"
    side = s.but(head=(-2, 26 * k, -2 * k), spine=(0, 3 * k, -.4 * k)); beat = side.but(**{foot: getattr(s, foot).but(heel=-11)}).add(head=(-2, 0, 0)); chin = s.add(head=(-10, 3 * k, 3 * k), spine=(-2 if b.f else 0, 0, 0), hips=(0, .001, .002), shrug=9)
    tap = [K(4.7 + .3 * i, beat if i % 2 == 0 else side.add(head=(1.5, 0, 0)), go=i < 5) for i in range(6)]
    return Loop(12, [K(0, s), K(2.4, s.add(spine=(1.2, 0, 0), head=(1.5, 0, 0))), K(3.8, side, "out"), *tap, K(7.0, side.add(head=(0, 2 * k, 0))), K(8.0, s), K(8.6, chin, "out"), K(9.5, chin.add(head=(1, 0, 0), shrug=-2)), K(10.6, s)], alive(1, 4))

# 一手插兜慢悠悠地走，另一只手懒懒地晃，上身往后靠一点，下巴抬着，肩膀和头比步子慢半拍。
@move("Walk_cool", sex="fm", who=WHO)
def cool_walk(b):
    def up(p, q): return p.but(L=_pocket(b, .040 if b.f else .010, S(q + .25))).add(spine=(0, 0, 4.5 * S(q - .16)), head=(0, 0, 2.5 * S(q - .22)))
    return _walk(b, time=1.12, speed=1.10, width=.050 if b.f else .080, yaw=12 if b.f else 18, knee=0 if b.f else .08, lift=.030, strike=10, push=60, bob=.019, sway=.018, twist=4.5, drop=3, lean=-1, chest=3.5, nod=1.2, hips=-.016,
                arms=(16, 20), bend=(16, 30), out=.106 if b.f else .080, flop=14, head=(-8, 0, 0), grip=EASY if b.f else LIGHT, upper=up)


# ---------------------------------------------------------------- 害羞的
BOOK = Held("book_hard", "L", (.055, -.085, .030), (0, 180, 100))
def _shy(b):
    """书搂在怀里，两条小臂交叉着压住；含着胸，脚尖朝里。"""
    return Pose(hips=(-.006, -.006, -.004), pelvis=(4, -3, -.6), spine=(5, 2, .2), head=(5, -4, 5), l=Leg(.048, .022, -12, 0, -.16), r=Leg(.052, -.010, -8, 0, -.12),
                L=Arm("chest", (-.064, -.160, .176), (1, -1, -.3), (-1, .30, -.45), (.10, .02, -1), Grip(.34, .40, .46, .50, .3, .4), 6), R=Arm("chest", (.004, -.218, .206), (1, -1, -.3), (-1, .34, -.10), (-.10, .12, -1), Grip(.24, .30, .36, .42, .25, .35), 5))

# 抱着书站着，偷偷往旁边瞄一眼，赶紧扭开脸、把书往上搂紧，过一会儿才放松。
@move("Stand_shy", held=(BOOK,), who=WHO[0])
def shy_stand(b):
    s = _shy(b); peek = _shift(s.but(head=(5, 21, 7), spine=(4, 7, .2)), 1); hide = _shift(s.but(head=(8, -23, 4), spine=(7, -8, .2), r=s.r.but(heel=12, yaw=-14, knee=-.20)), -1).add(L=(0, .110, -.006), R=(0, .110, -.006), shrug=7)
    return Loop(11, [K(0, s), K(2.8, s.add(head=(1.5, 0, 0))), K(3.8, peek), K(5.0, peek.add(head=(-1, 3, 0))), K(5.4, hide, "out"), K(7.2, hide.add(spine=(-1, 0, 0))), K(9.0, s)], alive(.8, 3.3))

# 抱着书小步小步地走，书跟着步子轻轻颠，脚几乎踩在一条线上，看着前面不远的地。
@move("Walk_shy", held=(BOOK,), who=WHO[0])
def shy_walk(b):
    e = _shy(b); L = e.L.but(grip=Grip(.34, .40, .46, .50, .5, .2, -.8))
    def up(p, q): d = S(q - .02, 2); return p.but(L=L, R=e.R).add(L=(0, -.016 * d, 0), R=(0, -.016 * d, 0), shrug=2.5 * d, spine=(0, 0, 2.5 * S(q - .08)))
    return _walk(b, .03, time=.86, speed=1.08, width=.040, yaw=-3, lift=.030, strike=9, push=56, knee=-.04, bob=.011, sway=.009, twist=3.5, drop=1.8, lean=4, chest=2.5, nod=1, hips=-.006, head=(5, 0, 5), spine=(2, 0, 0), upper=up)


# ---------------------------------------------------------------- 店员
def _staff(b):
    """两手叠在肚子前面，身子微微往前迎，精精神神的。女的两脚成丁字、头歪一点；男的脚跟并着。"""
    if b.f: return Pose(hips=(-.006, -.006, -.012), pelvis=(6, -3, -.2), spine=(8, 6.5, .2), head=(-2, 1, 7), l=Leg(.034, .034, 4), r=Leg(.040, -.014, 18), **_fold(.080, .112, .132, .50, (.85, -.1, -.8), 1))
    return Pose(hips=(.002, -.005, -.002), pelvis=(1, 5, .2), spine=(-1, -9, -.2), head=(0, 1, -4), l=Leg(.070, .062, 18), r=Leg(.066, -.012, 14), **_fold(.079, .087, .108, .50, (.9, -.1, -.8), 0))

# 守着店：左右照看一圈，看见人了欠一欠身，再站直。
@move("Stand_staff", sex="fm", who=WHO)
def staff_stand(b):
    s = _staff(b); k = 1 if b.f else -1; out = (0, 0, 0) if b.f else (0, .004, .049)
    a = _shift(s.add(head=(1, 21 * k, -3 * k), spine=(-1, 8 * k, 0), pelvis=(0, 2 * k, 0)), k); c = _shift(s.add(head=(2, -24 * k, -8 * k), spine=(0, -10 * k, 0), pelvis=(0, -2 * k, 0)), -k); bow = s.but(pelvis=(12, -2 * k, 0), hips=(s.hips[0], -.008, -.036), spine=(18, 2 * k, 0), head=(15, 0, 2 * k)).add(L=out, R=out)
    return Loop(13, [K(0, s), K(1.8, s.add(spine=(-1, 0, 0))), K(2.7, a, "out"), K(4.5, a.add(head=(0, 2 * k, 0))), K(5.6, c), K(7.1, c.add(head=(0, -2 * k, 0))), K(8.0, s.add(spine=(-2, 0, 0), head=(-1, 0, 0), shrug=2)), K(8.7, bow), K(9.3, bow.add(spine=(1, 0, 0))), K(10.3, s)], alive(.6, 4))

# 小步快快地走，胳膊弯着、两手松松攥着，随时要去接东西的样子。
@move("Walk_staff", sex="fm", who=WHO)
def staff_walk(b):
    def up(p, q): return p.add(head=(0, 0, 3 + 1.5 * S(q - .10))) if b.f else p
    return _walk(b, .03, time=.84, speed=1.38, stance=.60, width=.042 if b.f else .062, yaw=2 if b.f else 6, lift=.040, strike=14, push=62, bob=.018, hips=-.012, sway=.010, twist=4, drop=1.8, lean=4, chest=3, nod=.8,
                arms=(12, 24), bend=(34, 52), cross=.3, out=.074 if b.f else .055, head=(-2, 0, 0), spine=(-3, 0, 0), grip=LIGHT, upper=up)


# ---------------------------------------------------------------- 大块头
def _big(b):
    """两脚叉得开开的，脚尖朝外；左手叉腰，右胳膊离身子老远地垂着。"""
    return Pose(hips=(-.004, -.006, .008), pelvis=(-4, 3, .6), spine=(.4, -3, -.6), head=(0, 3, 2), l=Leg(.156, .034, 24, 0, .28), r=Leg(.148, -.020, 18, 0, .22),
                L=Arm("hips", (.158, .098, -.010), (1, .05, -.45), (-.42, -.40, .85), (-.85, -.10, -.45), Grip(.12, .15, .18, .22, .35, .1, -1.0), 3), R=Arm("shoulder", (.140, -.357, .052), (.65, 0, -.8), (.10, -1, .10), (-.55, 0, -.85), LIGHT, 1))

# 稳稳站着，慢慢看看旁边，歪一下脖子松松筋。
@move("Stand_big", sex="m", who=WHO[1])
def big_stand(b):
    s = _big(b); side = _shift(s.but(head=(0, 26, 2), spine=(1.4, 9, -.4)), 1, 1.4); neck = _shift(s.but(head=(3, -3, -13), spine=(0, -4, -1)).add(shrugR=5), -1, 1.4); back = s.but(head=(-3, -5, 7), spine=(0, -4, 0)).add(shrugL=3)
    return Loop(13, [K(0, s), K(2.4, s.add(spine=(1, 0, 0), head=(1, 0, 0))), K(3.7, side), K(5.6, side.add(head=(0, 3, 0))), K(6.9, s), K(7.8, neck, "out"), K(8.6, neck.add(head=(1, 0, -1))), K(9.5, back), K(10.3, back.add(head=(1, 0, 0))), K(11.6, s)], alive(1.2, 4.2))

# 一步一沉，两脚叉着走，胳膊架得开开的，身子整块往撑地的那边压。
@move("Walk_big", sex="m", who=WHO[1])
def big_walk(b):
    def up(p, q): return p.add(spine=(0, 0, 3 * S(q - .09)), head=(0, 0, 1.5 * S(q - .12)))
    return _walk(b, .06, stance=.63, time=1.18, speed=1.14, width=.112, yaw=16, lift=.032, strike=11, push=62, knee=.16, bob=.030, sway=.032, twist=4.5, drop=2, lean=1, chest=3.5, nod=1.8, hips=-.026,
                arms=(17, 18), bend=(26, 36), out=.150, cross=.1, head=(1, 0, 0), grip=LIGHT, upper=up)


# ---------------------------------------------------------------- 活泼的
def _lively(b):
    """女生两手在背后勾着，歪着头，右脚脚尖点在身后；男生右手搭着后脖子，左手插兜，重心在右腿上、左脚跟抬着。"""
    if b.f: return Pose(hips=(.004, -.004, -.004), pelvis=(4, -6, -1.2), spine=(3, 7, 1.6), head=(-3, -7, -8), l=Leg(.044, -.012, 8), r=Leg(.040, -.120, -4, 42, -.16),
                        L=Arm("hips", (.076, .018, -.132), (1, .2, -.2), (-1, -.45, .02), (.02, .1, -1), HELD, -2), R=Arm("hips", (.050, .040, -.164), (1, .2, -.2), (-1, -.75, .02), (.02, .1, -1), Grip(.76, .80, .84, .86, .55, .75), -1))
    return Pose(hips=(.020, -.006, .010), pelvis=(-1, -5, -1.5), spine=(2, 4, 1), head=(2, -4, -6), l=Leg(.098, .010, 16, 12, .10), r=Leg(.104, .034, 20, 0, .12),
                R=Arm("head", (.118, .006, -.050), (1, .42, -.05), (-.80, .16, -.50), (-.55, -.10, .82), Grip(.50, .54, .58, .62, .3, .3), 5), L=_pocket(b))

# 女生点两下脚尖，脚一转落到前面，探着身子翘脚尖晃一晃，再蹦回去；男生重心在两脚间颠来颠去，挠两下后脑勺。
@move("Stand_lively", sex="fm", who=WHO)
def lively_stand(b):
    s = _lively(b)
    if b.f:
        tap = s.but(r=Leg(.040, -.120, -4, 28, -.16), spine=(3, -6, -.6), head=(-3, -9, 6)); up = s.but(hips=(.003, .010, .002), head=(-7, 3, 1), l=Leg(.044, -.012, 8, 22), r=Leg(.042, -.02, 2, 40, -.04, .10)).add(shrug=5)
        toe = s.but(hips=(.004, -.016, -.045), pelvis=(14, -4, -.6), spine=(18, 6, 1), head=(-4, 5, 11), r=Leg(.040, .150, 6, -26)).add(L=(.012, .028, -.018), R=(.012, .028, -.018)); flat_ = toe.but(r=Leg(.040, .150, 6, -10))
        return Loop(10, [K(0, s), K(1.6, s.add(head=(0, -2, 0))), K(1.9, tap, go=True), K(2.15, s, go=True), K(2.4, tap, go=True), K(2.7, s), K(3.7, s.add(head=(1, 0, 1), hips=(0, -.006, 0))), K(4.0, up, go=True), K(4.35, toe, "out"), K(5.6, toe.add(head=(0, 2, 0))), K(5.85, flat_, go=True), K(6.1, toe, go=True), K(6.35, flat_, go=True), K(6.65, toe), K(7.7, toe.add(head=(1, -3, -2), hips=(0, -.004, 0))), K(8.05, up, go=True), K(8.4, s, "out")], alive(.8, 3))
    o = s.but(hips=(-.020, -.006, .010), head=(1, 5, 5), pelvis=(-1, -4, 1), spine=(2, 3, -.5), l=Leg(.098, .010, 16, 0, .08), r=Leg(.104, .034, 20, 14, .14)); up = s.but(hips=(0, .018, .010), head=(-2, 0, -1), l=Leg(.098, .010, 16, 16, .10), r=Leg(.104, .034, 20, 16, .14)).add(shrug=3)
    rub = s.add(R=(.010, .085, -.012), head=(9, 0, -4), shrugR=4); rub2 = rub.add(R=(-.012, -.034, .004))
    return Loop(10, [K(0, s), K(1.6, s.add(head=(0, 2, 1))), K(1.95, up, go=True), K(2.3, o, "out"), K(3.6, o.add(head=(0, 2, 1))), K(3.95, up, go=True), K(4.3, s, "out"), K(5.7, s.add(head=(1, 0, 0))), K(6.1, rub), K(6.3, rub2, go=True), K(6.5, rub, go=True), K(6.7, rub2, go=True), K(6.95, rub), K(7.5, s)], alive(.8, 3))

# 走起来一弹一弹的，胳膊甩得高，头跟着一颠一颠。
@move("Walk_lively", sex="fm", who=WHO)
def lively_walk(b):
    def up(p, q): hop = max(0, S(q - .115, 2)) ** 2; return p.add(head=(-3 * hop, 0, 5 * S(q - .10)), shrug=3 * hop)
    return _walk(b, .05, 13, .57, up, 1.2, time=.90, speed=1.40, width=.044 if b.f else .070, yaw=1 if b.f else 14, lift=.056, strike=17, push=66, bob=.032, sway=.010, twist=5, drop=2.5, lean=2, chest=4, nod=1.6, hips=-.001,
                arms=(25, 30) if b.f else (24, 32), bend=(14, 42) if b.f else (16, 40), cross=.3 if b.f else .05, flop=14, out=.100 if b.f else .075, head=(-3, 0, 0), spine=(-1, 0, 0), grip=LIGHT)


# ---------------------------------------------------------------- 温柔的
def _gentle(b):
    """两手放在右边身侧前面，左手搭着右手腕；左脚往前半步，膝盖并着，头歪一点。"""
    return Pose(hips=(-.002, -.008, .002), pelvis=(3, -8, -1), spine=(0, 8, 1.2), head=(2, -4, -7), l=Leg(.034, .044, 2, 4, -.12), r=Leg(.042, -.014, 14),
                R=Arm("hips", (.100, .030, .156), (.8, 0, -.8), (-.14, -1, .42), (-.25, .1, -1), Grip(.12, .15, .18, .22, .5, .2, -1.0)), L=Arm("hips", (-.032, .077, .199), (1, -.05, -.6), (-1, -.62, -.04), (-.12, .1, -1), Grip(.44, .46, .48, .50, .5, .6, -1.0)))

# 安安静静地站着，侧过头看看这边，又低一点头看看那边，手跟着身子挪一点。
@move("Stand_gentle", who=WHO[0])
def gentle_stand(b):
    s = _gentle(b); a = _shift(s.but(head=(1, 20, 5), spine=(0, 16, .8), pelvis=(3, -4, -.8)), 1).add(L=(-.012, 0, 0), R=(.012, 0, 0)); c = _shift(s.but(head=(5, -23, -5), spine=(1, -3, 1), pelvis=(3, -10, -1)), -1).add(L=(.016, -.006, .004), R=(-.016, -.006, .004))
    return Loop(12, [K(0, s), K(2.6, s.add(spine=(1, 0, 0), head=(1, 0, 0))), K(4.2, a), K(6.2, a.add(head=(1, 2, 0))), K(7.8, c), K(9.4, c.add(head=(0, -2, -1))), K(11, s)], alive(.9, 4.2))

# 走得轻，步子匀，身子几乎不起伏；手还那么搭着，抬高一点让开往前摆的裙子。
@move("Walk_gentle", who=WHO[0])
def gentle_walk(b):
    e = _gentle(b); L, R = e.L.move(.026, .074, .040), e.R.move(-.026, .074, .040).but(fingers=(-.34, -1, .70))
    def up(p, q): d = (0, .010 * S(q, 2), -.012 * S(q + .25)); return p.but(L=L, R=R).add(L=d, R=d)
    return _walk(b, time=1.00, speed=1.14, width=.036, yaw=2, lift=.032, strike=11, push=60, bob=.016, sway=.011, twist=4, drop=2, lean=2, chest=2.5, nod=.8, hips=-.012, head=(1, 0, -5), upper=up)


# ---------------------------------------------------------------- 当班的
def _formal(b):
    """背挺得笔直。女的两脚成丁字，两手低低地叠在裙子前面，肘贴着身子；男的两脚分开，两手背在身后，右手握着左拳。"""
    if b.f: return Pose(hips=(.003, -.0065, .006), pelvis=(1, 0, 0), spine=(-3, 0, 0), head=(1, 0, 1), l=Leg(.034, -.010, 18), r=Leg(.026, .030, 4), **_fold(.082, .020, .136, .62, (.7, -.2, -.9), -2))
    return Pose(hips=(0, -.005, .010), pelvis=(-1, 0, 0), spine=(-1, 0, 0), head=(1, 0, 0), l=Leg(.156, .004, 18, 0, .10), r=Leg(.150, -.006, 14, 0, .10),
                L=Arm("hips", (.066, .058, -.142), (1, .2, -.2), (-1, -.30, .02), (.02, .1, -1), LIGHT, -3), R=Arm("hips", (.054, .036, -.110), (1, .2, -.2), (-1, .02, .02), (.02, .1, -1), HELD, -3))

# 身子不动，只有头慢慢扫过左右；女的再把背挺一挺，男的踮一踮脚跟。
@move("Stand_formal", sex="fm", who=WHO)
def formal_stand(b):
    s = _formal(b); k = 1 if b.f else -1; a = s.but(head=(1, 26 * k, 0)).add(spine=(0, 11 * k, 0)); c = s.but(head=(0, -24 * k, 0)).add(spine=(0, -11 * k, 0))
    tall = s.add(head=(1, 0, 0), spine=(-4.5, 0, 0), hips=(0, 0, .004), shrug=9, L=(0, .010, 0), R=(0, .010, 0)) if b.f else s.but(l=s.l.but(heel=13), r=s.r.but(heel=13)).add(hips=(0, .026, .012), head=(1, 0, 0), shrug=3)
    return Loop(13, [K(0, s), K(2.8, s.add(spine=(.6, 0, 0))), K(3.6, a, "out"), K(5.4, a.add(head=(0, 2 * k, 0))), K(6.6, c), K(8.2, c.add(head=(0, -2 * k, 0))), K(9.2, s), K(10.0, tall), K(11.0, tall.add(head=(.6, 0, 0))), K(11.9, s)], alive(.5, 4.3))

# 匀匀地走，背挺直，手垂在身侧只摆一点点，头不动。
@move("Walk_formal", sex="fm", who=WHO)
def formal_walk(b):
    return _walk(b, time=.98, speed=1.26, stance=.61, width=.036 if b.f else .062, yaw=3 if b.f else 8, lift=.036, strike=14, push=62, bob=.017, hips=-.006, sway=.009, twist=3.5, drop=1.5, lean=1, chest=2.5, nod=.4,
                arms=(13, 12), bend=(18, 28) if b.f else (14, 22), out=.082 if b.f else .062, spine=(-3, 0, 0), head=(0 if b.f else 2, 0, 0), flop=5, grip=FLATLY if b.f else LIGHT)
