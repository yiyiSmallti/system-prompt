"""主角的战斗，下半：中招、挡、闪、倒下、起来、收招、总攻。架势和拿手机的写法都用 battle_hero.py 的，头尾接得上。"""
from k import *
from .battle_hero import CLAW, GRAB, HOLD_PHONE, SPLAY, WHO, hands, hero, mid, ready


def side(b, p):
    """身子和脚照男生写（左脚在前、往右侧身）；女生的架势正好反过来，左右对调。手另外写。"""
    if b.m: return p
    m = lambda v: (v[0], -v[1], -v[2]); x = lambda v: (-v[0], v[1], v[2])
    return Pose(x(p.hips), m(p.pelvis), m(p.spine), m(p.head), p.R, p.L, p.r, p.l, m(p.whole), x(p.at))


def spin(p, deg, x=0, z=0):
    """朝正前写好的跪姿、坐姿，连脚一起转 deg 度，再挪到 (x, z)。不用 whole，脚在地上的位置才和站着的姿势连得上。"""
    q = about(deg, Y)
    def leg(l, s):
        at, to = turn(q, V(s * l.x, 0, l.z + .086)), turn(q, unit(V(s * l.aim[0], *l.aim[1:]) if l.aim else V(s * l.knee, 0, 1)))
        return l.but(x=s * (float(at[0]) + x), z=float(at[2]) - .086 + z, yaw=l.yaw + s * deg, aim=(s * float(to[0]), float(to[1]), float(to[2])))
    h = turn(q, V(p.hips[0], 0, p.hips[2])); y = lambda v: (v[0], v[1] + deg, v[2])
    return p.but(hips=(float(h[0]) + x, p.hips[1], float(h[2]) + z), pelvis=y(p.pelvis), spine=y(p.spine), head=y(p.head), l=leg(p.l, -1), r=leg(p.r, 1))


def feet(b): return ("r", "l", lambda front, rear: (rear, front)) if b.f else ("l", "r", lambda front, rear: (front, rear))          # 前脚、后脚、两脚各抬多高（按前后写）


LIMP = Grip(.16, .24, .32, .40, .15, .2, .35)          # 被打得甩出去的手，手指跟不上


# 中招：胸口挨一下，人往后一仰，一条胳膊甩出去，前脚翘着脚尖蹭着退；后脚退半步踩住，弓着背按住胸口喘一口，再一脚一脚挪回来。
@hero("Battle_hit", act="battle_hit", upper=False, face=((0, "surprised"), (.26, "hurt"), (.37, "dizzy"), (.50, "focus")), hit=[.06], in_=.05)
def hurt(b):
    s = ready(b); fr, bk, up = feet(b)
    front, rear = getattr(s, fr), getattr(s, bk); far = rear.but(z=rear.z - .125, yaw=48, heel=4, knee=.5)
    bent = side(b, Pose(hips=(.02, -.14, -.17), pelvis=(-8, 42, -6) if b.m else (10, 58, -3), spine=(-32, 46, 20), head=(-24, 40, 28))).but(**{fr: front.but(x=front.x - (.06 if b.f else 0), z=.12, heel=-34, knee=0), bk: far})
    hunch = side(b, Pose(hips=(0, -.215, -.13), pelvis=(12, 34, 0) if b.m else (21, 54, 0), spine=(32, 26, 5), head=(8, 12, 6))).but(**{fr: front.but(x=front.x - .03, z=.13, heel=0), bk: far.but(heel=14)})
    chest = lambda x, y, z, dip: ((x, y, z), (.9, -.7, .1), (-.85, .45, dip), (.05, -.1, -1), CLAW, 6)          # 左手按着胸口，dip 是手指往胸口扣多少
    drop = lambda x, y, z, out=.6: ((x, y, z), (out, -.6, -.55), (.08, -.74, .67), (-.92, -.30, -.20), GRAB, 3)          # 手机垂在胯边
    if b.f:          # 右胳膊连着手机甩出去：先甩胳膊，手拖在后头，再把手甩直；手机朝下荡回来
        limp = lambda fingers, palm: ((.32, -.08, .20), (.6, -.8, -.4), fingers, palm, LIMP, 8)
        off = dict(R=((.30, .06, .23), (.55, -.82, -.2), (-.38, .55, .74), (-.80, -.12, -.52), GRAB, 6), L=((.20, -.04, .25), (.65, -.9, -.25), (-.46, .55, .70), (-.58, -.74, -.30), LIMP, 4))
        fling = dict(R=((.40, .10, .04), (.1, -.88, -.45), (.12, .12, .98), (-.90, -.40, .14), GRAB, 8), L=limp((-.22, -.05, .97), (-.32, -.90, -.25)))
        flung = dict(R=((.45, .20, -.05), (.1, -.82, -.55), (.64, -.46, .61), (-.72, -.12, .68), GRAB, 9), L=limp((.35, -.30, .88), (-.30, -.90, -.20)))
        back = dict(R=((.37, -.10, .12), (.5, -.72, -.45), (.30, -.62, .72), (-.90, -.15, .10), GRAB, 5)); fold = dict(R=drop(.27, -.31, .13), L=chest(.05, -.14, .150, .1))
    else:
        low = lambda fingers, palm: ((.33, -.26, .08), (.85, -.15, -.5), fingers, palm, GRAB, 4)
        off = dict(L=((.27, .04, .23), (.55, -.82, -.2), (-.50, .66, .55), (-.76, -.10, -.64), LIMP, 6), R=((.32, -.13, .20), (.8, -.3, -.5), (-.52, .12, .84), (-.76, .08, -.62), GRAB, 2))
        fling = dict(L=((.40, .10, .04), (.1, -.88, -.45), (.30, .45, .84), (-.92, 0, .33), LIMP, 8), R=low((-.42, -.45, .78), (-.88, .16, -.38)))
        flung = dict(L=((.46, .12, -.02), (.1, -.82, -.55), (.80, .45, .40), (-.30, -.30, .90), LIMP, 9), R=low((-.35, -.75, .56), (-.90, .20, -.30)))
        back = dict(L=((.215, -.10, .245), (.60, -.82, -.15), (-.25, .62, .72), (-.93, -.05, -.30), LIMP, 6)); fold = dict(R=drop(.30, -.31, .14, .8), L=chest(.04, -.14, .145, -.3))
    bent = hands(bent, **flung); hunch = hands(hunch, **fold); step = mid(hunch, s, .45, up(.035, 0)).but(**{bk: far.but(heel=18)}); land = mid(hunch, s, .85, up(0, .03)).but(**{fr: front})
    return Keys(K(0, s), K(.07, hands(mid(s, bent, .5, up(0, .035)), **off), go=True), K(.13, hands(bent, **fling), go=True), K(.21, bent.add(hips=(0, -.014, -.022), spine=(3, 0, 0))), K(.32, hands(mid(bent, hunch, .5, up(.02, 0)), **back), go=True), K(.42, hunch), K(.46, hunch.add(hips=(0, -.006, 0))), K(.54, step, go=True), K(.62, land, go=True), K(.70, s), lag=dict(spine=.0, head=.02, arms=.01, grips=.03))


# 挡：蹲低，手机横过来顶在身前，左手从底下托住手腕，头缩在后面；挨上那一下，两脚蹭着地往后滑一截，顶住，再拨开，一脚一脚踩回来。
@hero("Battle_guard", act="battle_guard", upper=False, face="focus", hit=[.18])
def block(b):
    s = ready(b); w = 0 if b.f else .03; fr, bk, up = feet(b)
    wall = lambda p, z=.28, y=.09, palm=(-.10, -.33, .94): hands(p, R=((.07 + w, y, z), (.92, -.28, -.10), (-.65, -.76, .08), (.10, -.19, -.98), GRAB, 8), L=((-.02, y - .125, z - .05), (.87, -.45, .20), (-.72, .66, .20), palm, Grip(.78, .82, .86, .90, .45, .2), 4))
    if b.f: low = Pose(hips=(0, -.27, -.05), pelvis=(20, -50, 0), spine=(28, -24, 0), head=(8, -2, -4), r=Leg(.19, .235, 2, 0, -.08), l=Leg(.25, -.22, 38, 22, .2))
    else: low = Pose(hips=(0, -.29, -.04), pelvis=(14, 30, 0), spine=(32, 18, 0), head=(8, 2, 4), l=Leg(.27, .20, 4, 0, .12), r=Leg(.255, -.24, 54, 8, .7))
    slid = low.but(l=low.l.but(z=low.l.z - .12), r=low.r.but(z=low.r.z - .12))
    set_ = wall(low.add(hips=(0, .03, 0)), palm=(-.62, -.50, .60))          # 手机先架起来，托着的手翻过来慢一拍
    push = wall(slid.add(hips=(0, -.03, -.16), pelvis=(4, 0, 0), spine=(7, 0, 0), head=(5, 0, 0)), .22, .10); firm = wall(slid.add(hips=(0, 0, -.11), head=(4, 0, 0)), .30, .135)
    swat = mid(firm, s, .4, up(.03, 0), R=((.26 + w, .03, .33), (.68, -.72, -.10), (-.68, .56, .46), (-.50, .08, -.86), GRAB), L=((.12, -.08, .24), (.8, -.8, .05), (-.52, .80, .27), (-.78, -.60, -.10), CLAW)); swat = swat.but(**{bk: getattr(slid, bk)}); back = mid(swat, s, .7, up(0, .03)).but(**{fr: getattr(s, fr)})
    return Keys(K(0, s), K(.08, mid(s, set_, .5, up(.035, .012)), go=True), K(.16, set_), K(.32, push, "out"), K(.46, firm), K(.66, firm.add(hips=(0, -.008, .004), head=(-1, 0, 0))), K(.79, swat, go=True), K(.91, back, go=True), K(1.04, s, "out"), lag=dict(spine=.0, head=.02, arms=.01, grips=.02))


# 闪：头先让开，后脚往边上滑出去一大步，人压得低低的斜着，一条胳膊往后甩开找平衡；蹬一下地弹回来，胳膊从身边低低地荡回架势。
@hero("Battle_dodge", act="battle_dodge", upper=False, face="focus", hit=[.2])
def dodge(b):
    s = ready(b); _, _, up = feet(b); arm, out = ("R", -1) if b.f else ("L", 1)
    away = side(b, Pose(hips=(.30, -.35 if b.m else -.31, -.02), pelvis=(12 if b.m else 18, 66, 0), spine=(40, 76, 0), head=(0 if b.m else 5, 14, 11), l=Leg(.24, .13, -30, 26, 0), r=Leg(.62, -.06, 78, 0, .9)))
    if b.f:
        away = hands(away, R=((.32, .18, -.11), (.09, -.75, -.66), (.84, -.28, .36), (-.50, .05, .86), GRAB, 8), L=((.10, -.03, .20), (.70, -.72, -.2), (-.55, .75, .35), (-.60, -.30, -.74), Grip(.55, .60, .66, .70, .45, .5, .05), 3))
        loose, fling, swing, tuck = ((.28, -.01, .31), (.7, -.95, -.15), (-.60, .55, .45), (-.58, .02, -.80), GRAB), ((.34, .06, .18), (.5, -.85, -.3), (.02, .32, .94), (-.98, .02, 0), GRAB, 6), ((.37, -.06, .13), (.5, -.75, -.4), (.16, -.02, .98), (-.98, -.02, .1), GRAB, 6), ((.31, -.07, .27), (.7, -.9, -.2), (-.42, .34, .84), (-.78, .02, -.60), GRAB, 2)
    else:
        away = hands(away, L=((.31, .18, -.125), (.18, -.77, -.6), (.77, .62, .16), (-.34, .17, .92), SPLAY, 8), R=((.27, -.28, .04), (.75, .05, -.66), (-.10, -.72, .69), (-.92, -.25, -.30), GRAB))
        loose, fling, swing, tuck = ((.16, -.05, .26), (.7, -.95, -.15), (-.36, .70, .55), (-.85, -.25, -.45), CLAW), ((.34, .01, .18), (.5, -.85, -.3), (.12, .34, .93), (-.97, -.15, .15), SPLAY, 6), ((.35, -.14, .10), (.6, -.5, -.6), (.06, -.14, .98), (-.98, -.2, .02), CLAW, 5), ((.21, -.12, .24), (.8, -.8, -.1), (-.36, .52, .77), (-.84, -.45, -.25), CLAW, 2)
    load = hands(s.add(hips=(-.05 * out, -.05, 0), spine=(4, 0, 0), head=(0, 14 * out, 0)), **{arm: loose}); back = hands(mid(away, s, .5, up(.02, .05)), **{arm: swing})
    return Keys(K(0, s), K(.07, load, "out"), K(.15, hands(mid(load, away, .5, up(.03, .05)), **{arm: fling}), go=True), K(.25, away), K(.41, away.add(hips=(.008 * out, -.012, 0), spine=(2, 0, 0))), K(.54, back, go=True), K(.63, hands(mid(back, s, .62), **{arm: tuck}), go=True), K(.72, s), lag=dict(spine=.0, head=-.02, arms=.02, grips=.02))


# ---- 倒下和起来：跪、躺、侧坐三副，男生往右倒，女生往左倒。near 是贴地那边的手，far 是上面那边的
MID = V(0, HIP, -.004)          # whole 绕着转的那一点
def spot(p, v): return MID + turn(angles(p.whole), V(*v) - MID) + V(*p.at)          # 没转之前的一点，转完在世界里的哪儿
def ball(l, s): return l.x * s, l.y + .022, l.z + .086                              # 前脚掌


def lay(p, **arms):
    """手按它落在世界里的地方写（离脚底中点多远、朝哪，x 朝外）：人倒着、躺着，手也按得住地。"""
    q = inv(angles(p.whole)); out = {}
    for n, (at, elbow, fingers, palm, grip, *up) in arms.items():
        s = -1 if n == "L" else 1; back = lambda v: tuple(float(x) * (s if i == 0 else 1) for i, x in enumerate(v)); way = lambda v: back(turn(q, V(*back(v))))
        out[n] = Arm("root", back(MID + turn(q, V(*back(at)) - V(*p.at) - MID)), way(elbow), way(fingers), way(palm), grip, *up)
    return p.but(**out)


def both(b, near, far):
    low = lambda at, *way: (V(*at) + V(0, .012, 0), *way, LIMP)          # 空手的指头垂着，抬一点，指尖才不陷进地里
    return dict(R=(*near, GRAB), L=low(*far)) if b.m else dict(L=low(*near), R=(*far, GRAB))


def heels(b, spine, head, y=0):
    """坐在自己脚跟上，往旁边侧着一点；女生两膝并着，男生分开一点。spine、head 朝正前写，y 是脚尖：0 蹬着地，.03 放平。"""
    x, k = (.045, 0) if b.f else (.10, .12); t = 1 if b.m else -1
    return spin(side(b, Pose(hips=(0, -.56, -.27), pelvis=(6, 0, 0), spine=spine, head=head, l=Leg(x, -.535, 0, 84, k, y), r=Leg(x + .01, -.545, 2, 84, k / 3, y))), 36 * t, .20 * t, .20)


def lying(b):
    """侧躺：枕着下面那条胳膊，两只手都落在脸前的地上，两条腿一前一后弯着。"""
    def bent(thigh, knee, x):          # 大腿往前抬几度，膝盖弯几度，前脚掌离中线多远
        a, c, h = (math.radians(v) for v in (thigh, knee - thigh, knee - thigh + 30))
        return Leg(x, .375 * math.sin(a) - .401 * math.sin(c) - .073 * math.sin(h) + .109 * math.cos(h) - .091, 0, math.degrees(h), 0, .848 - .375 * math.cos(a) - .401 * math.cos(c) - .073 * math.cos(h) - .109 * math.sin(h), (0, 0, 1))
    t = 1 if b.m else -1; under, over = (bent(9, 48, .118), bent(16, 74, -.09)) if b.f else (bent(26, 84, .118), bent(62, 112, -.085))
    p = Pose(pelvis=(4, 10 * t, 0), spine=(16, 16 * t, -4 * t), head=(14 if b.m else -2, 8 * t, 8 * t), l=over if b.m else under, r=under if b.m else over, whole=(0, (-14 if b.m else -26) * t, 90 * t), at=(.32 * t, -.747, 0))
    return lay(p, **both(b, *DOWN))
DOWN = ((1.02, .045, .34), (.5, .1, -.8), (.80, -.05, .60), (-.1, -1, 0)), ((-.47, .045, .42), (1, .3, 0), (.45, -.08, .89), (0, -1, -.06))          # 躺着时贴地的手、上面那只手


def propped(b):
    """侧坐在地上，贴地那边的手撑着，另一只手搭在膝盖上，头先抬起来。"""
    t = 1 if b.m else -1; p = spin(side(b, Pose(hips=(.17, -.70, -.24), pelvis=(6, 0, 24), spine=(40, -6, 36), head=(2, -30, 10), r=Leg(-.161, -.491, 28, 150, 0, .03, (.1, 0, 1)), l=Leg(.305, -.448, -30, 150, 0, .03, (-.5 if b.f else 0, 0, 1)))), 36 * t, .20 * t, .20)
    return lay(p, **both(b, *PUSH[b.sex]))
PUSH = {s: (((.52, .070, -.06), (.3, .3, -1), (.7, -.25, .65), (-.15, -.95, -.23)), v) for s, v in dict(f=((-.155, .238, .13), (1, .1, -.3), (-.30, -.42, 1), (0, -1, -.42)), m=((-.17, .250, .17), (1, .1, -.3), (-.15, -.35, 1), (-.1, -1, -.3))).items()}          # 撑着地的手、搭在膝盖上的手


def knee(hip, ankle, way, high=None):
    """胯和脚踝定了，膝盖只能在一个圈上转。朝 way 时膝盖离地多高；给了 high，就往前转到离地那么高，返回新的朝向。"""
    d = ankle - hip; n = math.sqrt(float(np.dot(d, d))); d = d / n; x = (n * n - .0202) / (2 * n); r = math.sqrt(max(1e-6, .1406 - x * x)); bend = unit(flat(way, d)); y = hip[1] + d[1] * x
    if high is None: return y + bend[1] * r
    up, ahead = unit(flat(Y, d)), unit(cross(Y, d)); low = max(-1, min(1, (high - y) / (r * up[1])))
    return up * low + ahead * math.copysign(math.sqrt(1 - low * low), ahead[2])


def tip(a, b, u, near, far, sex, sit=lambda u: u * (2 - u)):
    """从 a 倒到 b（或者撑起来）的半路，转了 u。直接插值会绕路，脚会陷进地里、膝盖会浮起来，所以胯、两只脚、膝盖离地的高度都在世界里走直线；胯先坐下去，肩后倒。"""
    m = lambda p, q: tuple(x + (y - x) * u for x, y in zip(p, q)); whole, at = m(a.whole, b.whole), m(a.at, b.at); q = angles(whole); back = lambda v: turn(inv(q), v - V(*at) - MID)
    i, j = spot(a, V(*a.hips) + MID), spot(b, V(*b.hips) + MID); hips = V(*m(i, j)); hips[1] = i[1] + (j[1] - i[1]) * sit(u); pelvis = m(a.pelvis, b.pelvis)
    socket = lambda hips, q, pelvis, s: hips + turn(mul(q, angles(pelvis)), V(s * .076, -.035, -.002)); ankle = lambda toes, q, yaw, heel, s: toes + turn(mul(q, mul(about(s * yaw, Y), about(heel, X))), V(0, .073, -.109))
    def leg(i_, j_, s):
        ends = []
        for p, l, h in ((a, i_, i), (b, j_, j)):
            g = angles(p.whole); toes = spot(p, ball(l, s)); w = l.aim or (l.knee, 0, 1); w = turn(g, V(s * w[0], w[1], w[2])); ends.append((toes, w, knee(socket(h, g, p.pelvis, s), ankle(toes, g, l.yaw, l.heel, s), w)))
        (t1, w1, h1), (t2, w2, h2) = ends; toes, yaw, heel = V(*m(t1, t2)), i_.yaw + (j_.yaw - i_.yaw) * u, i_.heel + (j_.heel - i_.heel) * u; v = back(toes) + MID
        w = turn(inv(q), knee(socket(hips, q, pelvis, s), ankle(toes, q, yaw, heel, s), V(*m(w1, w2)), h1 + (h2 - h1) * u)); return Leg(s * float(v[0]), float(v[2]) - .086, yaw, heel, 0, max(.03, float(v[1]) - .022), (s * float(w[0]), float(w[1]), float(w[2])))
    return lay(Pose(tuple(map(float, back(hips))), pelvis, m(a.spine, b.spine), m(a.head, b.head), l=leg(a.l, b.l, -1), r=leg(a.r, b.r, 1), whole=whole, at=at), **both(sex, near, far))


def roll(a, b, sex, stops, sit=lambda u: u * (2 - u)):
    """从 a 滚到 b，一帧算一副。stops 是（秒，转了多少，贴地的手，上面的手）；手在世界里顺着走，按住了地就不会一沉一浮。"""
    t = np.array([s[0] for s in stops]); v = np.array([[s[1], *sum(s[2] + s[3], ())] for s in stops], float); d = np.gradient(v, t, axis=0); d[-1] = 0; out = []
    for x in np.arange(t[0], t[-1] - .01, 1 / 30):
        i = int(np.searchsorted(t, x, "right")) - 1; h = t[i + 1] - t[i]; u = (x - t[i]) / h
        w = v[i] + (v[i + 1] - v[i]) * u * u * (3 - 2 * u) + h * (d[i] * u * (1 - u) ** 2 - d[i + 1] * u * u * (1 - u)); near, far = w[1:].reshape(2, 4, 3); out.append(K(float(x), tip(a, b, w[0], near, far, sex, sit), go=True))
    return out


def clutch(p, w): return hands(p, R=((.17 + w, -.39, .11), (1, .1, -.6), (-.5, -.85, .2), (-1, -.1, .1), GRAB, 3), L=((-.118 - 1.5 * w, -.165, .170 - 3 * w), (.9, -.6, .2), (-.90, .20, -.35), (-.30, .05, -.95), Grip(.40, .46, .52, .58, .3, .2)))          # 手机垂在身边，左手攥着右胳膊


# 倒下：身子一晃，前脚往后踉跄一步，膝盖一软跪下去，坐到自己脚跟上，攥着胳膊撑了一会儿；没撑住，往旁边一歪，侧着躺倒。
@hero("Battle_down", act="battle_down", upper=False, face=((0, "surprised"), (.16, "hurt"), (.30, "dizzy"), (1.14, "asleep")), hit=[.54, 1.34], out_=.0)
def down(b):
    s = ready(b); w = 0 if b.f else .03; t = 1 if b.m else -1; fr, bk, _ = feet(b); front, rear = getattr(s, fr), getattr(s, bk)
    kneel = clutch(heels(b, (30, -4, 8), (10, -22, -8)), w); f, r = getattr(kneel, fr), getattr(kneel, bk); end = lying(b)
    loose = lambda p: hands(p, R=((.27 + w, -.30, .12), (.9, -.2, -.6), (-.5, -.75, .45), (-.9, 0, -.4), GRAB, 4), L=((.40, -.02, .12), (.5, -.8, -.4), (.72, .22, .66), (-.10, -.95, .30), SPLAY, 6))
    sway = hands(side(b, Pose(hips=(.02, -.12, -.10), pelvis=(-3, 36, -3) if b.m else (6, 46, -2), spine=(-14, 30, 12), head=(-12, 24, 18))).but(**{fr: front.but(z=.10, y=.045, heel=6), bk: rear}),
                 R=((.33 + w, -.16, .25), (.9, -.5, -.4), (-.4, .1, .8), (-.75, -.1, -.6), GRAB, 5), L=((.27 + w, -.08, .21), (.6, -.9, -.3), (.05, .10, .99), (-.55, -.83, .05), LIMP, 5))
    reel = loose(s.but(hips=(-.01 * t, -.24, -.02), pelvis=(14, 36 * t, 0), spine=(36, 30 * t, 13 * t), head=(8, 18 * t, 10 * t), **{fr: f.but(z=f.z + .02, heel=44), bk: rear.but(x=(rear.x + r.x) / 2, y=.035, heel=36)}))
    drop = hands(kneel.but(hips=(kneel.hips[0], -.50, kneel.hips[2] + .05), spine=(36, 32 * t, 6 * t), head=(20, 16 * t, 0)), L=((.20, -.20, .27), (.8, -.7, -.3), (-.15, -.30, .94), (-.60, -.72, -.30), LIMP, 5))
    grab = hands(kneel, L=((.04, -.21, .25), (.9, -.6, -.1), (-.66, -.06, .75), (-.62, -.35, -.62), LOOSE, 3)); sag = clutch(heels(b, (34, -4, 8), (14, -22, -10), .03).add(hips=(0, -.006, 0)), w)          # 膝盖先着地，手再过去攥胳膊
    fall = roll(sag, end, b, (
        (1.06, .07, ((.34, .40, .30), (.85, -.3, -.5), (-.5, -.6, .4), (-.3, -.2, -.9)), ((-.04, .33, .24), (1, .1, -.5), (-.45, -.75, .5), (-.9, -.35, -.05))),
        (1.14, .24, ((.54, .30, .24), (.6, 0, -.8), (.10, -.85, .50), (-.35, -.5, -.75)), ((-.12, .36, .30), (1, .1, -.3), (-.35, -.55, .75), (-.8, -.6, -.1))),
        (1.23, .50, ((.74, .076, .27), (.8, .3, -.5), (.5, -.25, .8), (0, -1, -.2)), ((-.32, .24, .36), (1, .2, -.2), (-.35, -.4, .85), (-.55, -.85, -.2))),
        (1.29, .78, ((.89, .066, .345), (.9, .3, -.4), (.4, -.12, .9), (0, -1, -.1)), ((-.48, .16, .38), (1, .3, -.1), (-.3, -.25, .9), (-.3, -.95, -.1))),
        (1.35, 1, *DOWN)), lambda u: min(1, 2.3 * u))
    bump = end.add(at=(.01 * t, .012, 0), head=(-4, 0, -4 * t), spine=(-2, 0, 0))
    return Keys(K(0, s), K(.13, sway, go=True), K(.33, reel), K(.53, drop, "in"), K(.62, grab, "out"), K(.73, kneel), K(.95, sag), *fall,
                K(1.35, end), K(1.41, bump, "out"), K(1.50, end.add(head=(2, 0, 0)), "in"), K(1.95, end.add(spine=(1.5, 0, 0), head=(2, 0, 1.5 * t))), lag=dict(spine=.0, head=.03, arms=.0, grips=.03))


# 起来：手收回来摸到地，把上身撑起来，坐回脚跟上喘一口，前脚踩出来，按着膝盖站直，架势一抖摆回来。
@hero("Battle_up", act="battle_up", upper=False, face=((0, "asleep"), (.14, "dizzy"), (.56, "angry"), (1.6, "focus")), in_=.0)
def rise(b):
    s = ready(b); w = 0 if b.f else .03; t = 1 if b.m else -1; fr, bk, up = feet(b); front, rear = getattr(s, fr), getattr(s, bk)
    rest = lying(b).add(spine=(1.5, 0, 0), head=(2, 0, 1.5 * t)); prop = propped(b)
    push = roll(rest.add(head=(-10, 0, -12 * t), spine=(-4, 0, -4 * t)), prop, b, (
        (.16, 0, ((.76, .062, .37), (1, .25, -.3), (.1, -.12, 1), (-.1, -1, -.1)), ((-.54, .045, .42), (1, .3, 0), (-.28, -.05, .96), (0, -1, -.06))),
        (.30, .25, ((.72, .066, .27), (1, .05, -.55), (.25, -.1, .95), (-.1, -1, -.1)), ((-.48, .06, .37), (1, .3, -.1), (-.25, -.1, .96), (0, -1, -.1))),
        (.42, .50, ((.68, .060, .16), (.6, .1, -.95), (.5, -.18, .85), (-.05, -1, -.15)), ((-.40, .16, .30), (1, .3, -.2), (-.2, -.2, .96), (-.05, -1, -.2))),
        (.53, .75, ((.62, .066, .03), (.35, .2, -1), (.64, -.24, .72), (-.1, -.96, -.24)), ((-.29, .23, .24), (1, .2, -.25), (-.2, -.3, .95), (-.1, -1, -.25))),
        (.66, 1, *PUSH[b.sex])))
    hold = Grip(.14, .20, .26, .32, .2, .4); hang = lambda x, y, z=.12: ((x + w, y, z), (1, .1, -.6), (-.5, -.85, .2), (-1, -.1, .1), GRAB, 3)          # 手机垂在腿边；左手撑在左边大腿上，手指顺着大腿
    lean = lambda p, y=0, z=0: hands(p, R=hang(.21 if b.f else .23, -.355 + y, .11), L=((.105, -.350 + y, .045 + z), (1, -.1, -.4), (.06, -.66, .75), (-.2, -.75, -.6), hold, 4) if b.f else ((.072, -.353 + y, .022 + z), (1, -.1, -.4), (-.20, -.62, .77), (-.52, -.73, -.45), hold, 4))
    sit = heels(b, (34, -14, 7), (-12, -24, -4), .03); dig = lean(sit.add(spine=(5, 0, 0), head=(2, 2 * t, 0)), .007, -.014); sit = lean(sit); r = getattr(dig, bk).but(y=0)
    turn_ = tip(prop, sit, .5, ((.36, .32, .11), (.7, .15, -.9), (.10, -.80, .55), (-.65, -.45, -.5)), ((-.03, .38, .24), (1, .1, -.4), (-.42, -.70, .55), (-.75, -.45, -.4)), b)          # 胳膊从腿上面绕过去
    if b.f: out = s.but(hips=(.06, -.385, .12), pelvis=(22, -44, -8), spine=(42, -20, -3), head=(5, -4, 0), r=Leg(.10, .20, 4, 0, 0, aim=(-.10, 0, 1)), l=r.but(aim=(-.1, 0, 1))); by, on, off = (.31, -.24, .08), ((-.110, -.343, .10), (-.45, -.40, .9), (0, -1, -.4)), ((-.085, -.350, .12), (-.40, -.50, .85), (-.15, -.92, -.40))          # 女生侧着起来，大腿不高过胯，裙子不掀
    else: out = s.but(hips=(0, -.475, .02), pelvis=(20, 9, 0), spine=(36, 10, 0), head=(5, 5, 2), l=front, r=r.but(aim=(.25, 0, 1))); by, on, off = (.28, -.30, .19), ((.135, -.275, .175), (-.15, -.40, .9), (0, -1, -.4)), ((.155, -.325, .135), (-.12, -.42, .90), (-.40, -.87, -.32))
    plant, r = getattr(out, fr), getattr(out, bk)
    lift = s.but(hips=(0, -.22, .05), pelvis=(18, 26 * t, 0), spine=(30, 22 * t, 2 * t), head=(6, 2 * t, 0), **{fr: plant, bk: rear.but(x=(rear.x + r.x) / 2, y=.03, heel=44)})
    press = lambda p, at, fingers, palm: hands(p, R=(by, (1, -.1, -.6), (-.5, -.5, .7), (-.8, -.5, -.3), GRAB, 4), L=(at, (1, -.1, -.4), fingers, palm, LOOSE if b.f else Grip(.34, .38, .42, .46, .25, .2), 4))          # 左手按着膝盖，人起来了还撑着，胳膊伸直了才离开
    step = hands(mid(dig, out, .5, up(.05, 0)).add(hips=(0, .05 if b.f else 0, 0)), R=hang(.34 if b.f else .28, -.30, .09), L=((.085, -.265, .165) if b.f else (.13, -.14, .20), (1, -.1, -.4), (-.3, -.5, 1), (0, -1, -.5), hold)); out, lift = press(out, *on), press(lift, *off)
    tall = s.add(hips=(0, .030, 0), spine=(-7, 0, 0), head=(-3, 0, 0), R=(0, .02, 0), L=(0, -.02, .01)).but(**{fr: plant}); stamp = mid(tall, s, .5, up(.035, 0))
    return Keys(K(0, rest), *push, K(.66, prop), K(.80, prop.add(head=(-3, 0, 0), spine=(-2, 0, 0))), K(.92, turn_, go=True),
                K(1.03, sit), K(1.14, dig), K(1.26, step, go=True), K(1.39, out), K(1.44, out.add(hips=(0, .01, .01))), K(1.59, lift, go=True), K(1.74, tall), K(1.85, stamp, go=True), K(1.96, s), lag=dict(spine=.0, head=-.02, arms=.0, grips=.03))


def flick(start, rolls, end=9):
    """手机在手里转：start 秒起一帧换一格，rolls 是每格绕掌心的角度；转完停在最后一格，end 秒收走。"""
    t = [0, *(start + i / 30 for i in range(len(rolls) - 1)), end]
    return [replace(HOLD_PHONE, turn=(0, 180, r), when=t[i:i + 2]) for i, r in enumerate(rolls)]


DROP = ((.28, -.21, .16), (.8, -.5, -.4), (-.35, .30, .90), (-.92, -.20, -.30), SOFT, 2)          # 左手从下巴前放下来，路过胸口外侧


# 收招（女生）：站直，手机在掌心一翻往肩上一搭，叉着腰松一口气；脚尖往后一点，歪过头，在脸边比个耶。
@move("Battle_win", sex="f", who=WHO["f"], act="battle_win", held=flick(.48, (-55, -37, -18, 0)), upper=False, face=((0, "focus"), (.70, "relief"), (1.24, "grin")), hit=[1.42])
def win(b):
    s = ready(b); hip = Arm("hips", (.172, .108, .036), (1, .05, -.6), (-.44, -.42, .80), (-1, -.10, -.35), Grip(.10, .14, .20, .26, .05, -.1), 2)
    on = lambda y=0, z=0: ((.195, .045 + y, .075 + z), (1, -.30, .35), (-.45, .62, -.64), (-.35, -.78, -.52), GRAB, 5)          # 手机搭在右肩上
    stand = LEAD["hero"].but(hips=(-.030, -.016, .010), pelvis=(4, 8, 5), spine=(-4, -4, -6), head=(0, -8, 1), l=Leg(.080, -.02, 14, 0, .04), r=Leg(.085, .085, 22, 0, .12))
    half = hands(stand.but(hips=(-.02, -.055, .035), pelvis=(14, -20, 3), spine=(8, -18, -1), head=(4, -8, 0), r=s.r.but(heel=8)), R=((.27, -.10, .31), (.76, -.64, -.11), (-.65, .46, .60), (-.59, .19, -.78), GRAB), L=DROP)
    lift = hands(stand.add(hips=(0, .012, 0), spine=(-3, 0, 0), head=(-2, 0, 0)), R=((.235, .14, .19), (.05, -.90, .43), (-.10, 1, .02), (-.61, -.05, -.79), GRAB, 6)).but(L=hip)
    fall = hands(stand, R=((.228, .105, .145), (.7, -.65, .30), (-.28, .92, -.26), (-.52, -.40, -.75), GRAB, 6)).but(L=hip); tap = hands(stand, R=on()).but(L=hip); sigh = tap.add(hips=(0, -.008, 0), spine=(4, 0, 0), head=(6, 2, 3), shrug=-3)
    vee = hands(stand.but(hips=(-.012, -.024, .004), pelvis=(5, 14, 8), spine=(-5, -12, -6), head=(1, -4, -9), l=Leg(.086, -.01, 16, 0, .02), r=Leg(.075, -.13, 24, 48, -.10)), R=on(), L=((.38, .235, .15), (.9, -1, -.2), (.40, .90, .10), (-.05, 0, 1), Grip(0, 0, .86, .90, .62, .95, 1.9), 6))
    raise_ = hands(mid(sigh, vee, .5, (0, .045)).add(hips=(0, -.022, 0), spine=(3, 0, 0)), R=on(), L=((.28, -.15, .19), (.9, -.7, -.35), (-.15, .45, .88), (-.92, -.10, .25), Grip(.45, .45, .90, .92, .6, .9, 0), 0))
    return Keys(K(0, s), K(.10, s.add(hips=(0, -.018, 0), spine=(2, 0, 0)), "out"), K(.26, mid(s, half, .5, (.05, 0)), go=True), K(.40, half), K(.52, mid(half, lift, .5, (0, .05), L=((.28, -.28, .10), (1, -.2, -.5), (-.4, -.1, .9), (-.95, -.2, -.3), SOFT)), go=True), K(.64, lift), K(.74, fall, go=True), K(.83, tap), K(.88, hands(tap, R=on(.010, .004)).but(L=hip)),
                K(.95, tap), K(1.10, sigh), K(1.27, raise_, go=True), K(1.42, vee), K(1.50, vee.add(head=(0, 0, -1.5), L=(0, .010, 0))), K(1.66, vee), K(2.2, vee.add(hips=(0, -.006, 0), spine=(2, 1, 0), head=(-2, 1, 2), L=(0, -.008, 0), shrug=-2)), K(2.8, vee.add(head=(0, 0, -.5))), lag=dict(spine=.0, head=-.02, arms=.02, grips=.03))


# 收招（男生）：站起来，手机在手里转一圈，插回兜里，拽一下衣襟，肩膀一松；两根手指在眉边一点，往外一甩，算是敬了个礼。
@move("Battle_win", sex="m", who=WHO["m"], act="battle_win", held=flick(.45, [-55 - 40 * i for i in range(10)], .98), upper=False, face=((0, "focus"), (.80, "relief"), (1.28, "grin")), hit=[1.42])
def win_m(b):
    s = ready(b); pocket = replace(LEAD["heroM"].L, at=(.128, -.035, .004)); two = Grip(.02, .06, .95, .97, .9, .9, -.6)
    stand = LEAD["heroM"].but(hips=(.022, -.026, .010), pelvis=(0, -18, -5), spine=(-1, 10, 6), head=(0, 6, -5), l=Leg(.150, .150, 36, 0, .45), r=Leg(.080, -.03, 9, 0, .04), L=b.hang)
    low = lambda y, grip=GRAB: ((.25, y, .31), (.86, -.46, -.23), (-.77, .20, .60), (-.60, .07, -.78), grip, 2)
    half = hands(stand.but(hips=(.02, -.07, .05), pelvis=(6, 14, 0), spine=(12, 8, 0), head=(8, 0, 2), l=s.l.but(heel=8)), R=low(-.17), L=DROP)
    toss, catch = hands(stand.add(spine=(2, -4, 0), head=(8, 4, 2)), R=low(-.08, Grip(.10, .14, .18, .22, .10, .1, .1))), hands(stand.add(hips=(0, -.010, 0), spine=(4, -4, 0), head=(9, 4, 2)), R=low(-.16))
    tuck = hands(stand.add(spine=(3, 0, 0), head=(3, 6, 0)), R=((.32, -.30, .12), (1, -.1, -.6), (-.25, -.80, .55), (-.95, .0, -.15), GRAB, 3), L=((.225, -.255, .165), (1, -.55, -.35), (-.55, .02, .84), (-.80, -.22, -.55), LOOSE, 1))
    tug = ((.145, -.145, .155), (1, -.7, -.2), (-.45, .86, .10), (-.30, -.10, -.95), Grip(.60, .66, .74, .80, .45, .9, -.4), 2)          # 左手拽着外套前襟
    done = hands(stand.but(R=pocket).add(hips=(-.006, .004, 0), spine=(-4, 0, -2), head=(-3, 2, 0)), L=tug).add(shrug=5); sigh = done.add(hips=(.002, -.014, 0), spine=(8, 0, -1), head=(6, 3, 4), shrug=-9)
    salute = hands(stand.but(R=pocket).add(hips=(0, .004, 0), spine=(-3, 0, 0), head=(-2, 2, 2)), L=((.235, .135, .165), (1, -.45, -.15), (-.40, .88, -.05), (-.10, .15, 1), two, 5))
    raise_ = hands(mid(sigh, salute).add(hips=(0, -.014, 0)), L=((.31, -.08, .22), (1, -.6, -.3), (-.45, .52, .73), (-.75, -.45, .10), Grip(.30, .32, .88, .92, .6, .9, 0), 1)).but(R=pocket)
    away = hands(salute.add(spine=(-1, 0, 0), head=(-4, -6, -9)), L=((.38, .185, .16), (.9, -.9, -.3), (.62, .78, .05), (.15, .05, 1), two, 6))
    return Keys(K(0, s), K(.10, s.add(hips=(0, -.018, 0), spine=(2, 0, 0)), "out"), K(.26, mid(s, half, .5, (0, .05)), go=True), K(.40, half), K(.56, mid(half, toss, .7, (.05, 0), R=low(-.07, Grip(.10, .14, .18, .22, .10, .1, .1))), go=True), K(.72, catch), K(.88, tuck, go=True), K(1.00, done),
                K(1.12, sigh), K(1.28, raise_, go=True), K(1.42, salute), K(1.50, salute.add(head=(1, 0, -1))), K(1.64, away, "out"), K(2.2, away.add(hips=(0, -.006, 0), spine=(2, -1, 0), head=(-2, 0, 1.5), L=(0, -.008, 0), shrug=-2)), K(2.8, away.add(head=(0, 0, -.5))), lag=dict(spine=.0, head=.0, arms=.02, grips=.02))


# 总攻：重心坐到后腿，手机收到胯边，左手收到右肩前；蹬出去一大步，左手一挥直指前面，手机从胯边荡到身后，像拖着一把剑，全队跟着上。
@hero("Battle_all", act="battle_all", upper=False, face="angry", hit=[.46])
def rush(b):
    s = ready(b); w = 0 if b.f else .02; fr, bk, up = feet(b); index = Grip(0, .98, 1, 1, .95, .5, 0)          # 只伸食指，其余收死
    if b.f:
        coil = Pose(hips=(-.02, -.20, -.10), pelvis=(14, -52, 0), spine=(14, -8, 4), head=(4, -4, -3), r=Leg(.165, .24, 8, -8, 0), l=Leg(.155, -.205, 34, 8, .16))
        out = Pose(hips=(.02, -.22, .30), pelvis=(20, -44, 2), spine=(24, 20, 4), head=(2, 4, 5), r=Leg(.11, .58, 4, 0, -.05), l=Leg(.14, -.20, 38, 46, .1))
    else:
        coil = Pose(hips=(.02, -.22, -.12), pelvis=(10, 44, 0), spine=(16, 58, 2), head=(4, 4, 4), l=Leg(.215, .275, 2, -8, .1), r=Leg(.190, -.330, 48, 12, .55))
        out = Pose(hips=(-.02, -.25, .30), pelvis=(12, 50, 0), spine=(25, 56, 2), head=(2, 4, 4), l=Leg(.13, .62, -2, 0, 0), r=Leg(.17, -.34, 40, 48, .25))
    drag = (.35 + w, -.25, -.22), (.35, .10, -.90), (.92, .06, -.40), (-.40, -.10, -.91), GRAB, 3          # 手机拖在身后，接着胳膊那条线
    pass_ = lambda z: ((.35 + w, -.27, z), (.5, 0, -.9), (.50, -.56, .64), (-.70, -.70, -.18), GRAB, 3)          # 手机垂着从胯边荡过去
    coil = hands(coil, R=((.31 + w, -.18, .10), (.6, -.2, -.8), (-.18, .03, .98), (-.94, .03, -.32), GRAB, 3), L=((-.08, .02, .22), (.8, -.5, .5), (-.75, .6, -.2), (-.3, -.3, -1), CLAW, 4))
    out = hands(out, R=drag, L=((.16, .07, .44), (.70, -.70, 0), (-.22, .30, .93), (-.90, -.42, -.08), index, 7) if b.f else ((.15, .09, .48), (.70, -.70, 0), (-.10, .48, .87), (-.92, -.38, .10), index, 7))
    lunge = mid(coil, out, .5, up(.06, .012), R=pass_(-.04), L=((.12, .10, .38), (.9, -.35, .1), (-.45, .45, .75), (-.4, -.75, -.4), CLAW, 6))
    home = mid(out, s, .45, up(.05, 0), R=pass_(.12)).but(**{bk: getattr(out, bk)}); land = mid(out, s, .85, up(0, .03), R=((.30 + w, -.12, .25), (.75, -.8, -.3), (-.30, 0, .95), (-.64, -.40, -.66), GRAB)).but(**{fr: getattr(s, fr)})
    return Keys(K(0, s), K(.09, mid(s, coil, .55, up(0, .03)), go=True), K(.18, coil), K(.21, coil.add(hips=(0, -.004, -.004))), K(.33, lunge, go=True), K(.45, hands(out, R=(drag[0], drag[1], (.90, -.14, -.18), (-.48, -.32, -.82), GRAB, 3)).add(hips=(0, -.01, .02), spine=(3, 0, 0))),
                K(.55, out), K(.70, out.add(hips=(0, -.008, .004), spine=(-1.5, 0, 0), head=(-1, 0, 0))), K(.86, home, go=True), K(.97, land, go=True), K(1.08, s), lag=dict(spine=.0, head=-.01, arms=.02, grips=.02))
