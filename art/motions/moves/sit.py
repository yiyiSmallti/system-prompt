"""坐着：大家共用的五样，男女各一份。女生两腿并着偏到一边、手叠在腿上；男生膝盖松开、一只脚收着，上身转过去一点，左手扣着膝头、右手搁在大腿根。
五段都是 _sit(b) 这一副坐法，互相接得上；看手机的脚不挪地方，坐下、起身的另一头是 b.stand。"""
from k import *

LAP = Grip(.10, .14, .19, .25, .2, .55, -.9)         # 搁在自己腿上：手指并着，顺着腿面
OVER = Grip(.10, .14, .15, .03, .2, .55, -.9)        # 叠在另一只手背上：小指放直，不从手背里穿过去
KNEE = Grip(.16, .20, .25, .31, .25, .55, -.6)       # 平搭在大腿上
SHOW = Grip(.05, .11, .19, .27, .08, .1, .05)        # 掌心朝上翻开
SMOOTH = Grip(.10, .14, .18, .24, .2, .5, -.4)       # 抚着裙子
CASE = Grip(0, .01, .03, .05, .5, .5, -.4)           # 拿手机：离掌面只有一厘米多，手指一弯就穿过去，所以并拢贴在背后，拇指扣着边
CASEM = Grip(0, 0, -.02, -.03, .5, .5, -.4)          # 男生手大，无名指、小指还得再放直一点

def seated(name, **k): return move(name, sex="fm", who=("crowd_girl_b", "crowd_boy_a"), seat=True, on=("chair",), **k)

class Sitter(Pose):
    """叠加层里多认 l r：脚单独走自己的，不跟着关键姿势。"""
    def add(self, l=None, r=None, **k): q = super().add(**k); q.l, q.r = l or q.l, r or q.r; return q

def _step(p, q, t, from_, to, lift, part=0):
    """脚从 p 挪到 q：先离地再走，走到了再放下。part：半路上膝盖分开一点，两条腿才不互相穿过去。"""
    u = max(0, min(1, (t - from_) / (to - from_))); s = EASE["io"](max(0, min(1, (u - .14) / .72))); m = lambda n: getattr(p, n) + (getattr(q, n) - getattr(p, n)) * s; up = math.sin(math.pi * u) ** 1.2 if 0 < u < 1 else 0
    return Leg(m("x"), m("z"), m("yaw"), m("heel") + 200 * lift * up, m("knee") + part * 4 * s * (1 - s), lift * up)

def _edge(z, shrug=0):
    """手撑着椅沿：掌根压在板子边上（椅面宽 .40、高 .43），四指勾到下面。女生 z 至少 .08，在垂下来的裙角前面。"""
    return Arm("root", (.206, .508, z), (.3, 0, -1), (.28, -.70, .64), (-.62, -.70, -.40), Grip(.34, .40, .46, .52, .05, .1, -.4), shrug)

def _sit(b):
    if b.f: return Sitter(hips=(.004, -.377, -.062), pelvis=(-5, 5, 0), spine=(1, -2, -1.4), head=(2, -4, 4), l=Leg(.126, .303, 10, 0, -.28), r=Leg(-.068, .208, 4, 22, .04),
                          L=Arm("root", (.064, .600, .134), (.35, -.2, -1), (-.62, -.12, .78), (-.02, -1, -.10), LAP), R=Arm("root", (.043, .629, .168), (.5, -.2, -1), (-.88, -.20, .44), (-.05, -1, -.22), OVER))
    return Sitter(hips=(0, -.377, -.055), pelvis=(-12, 0, 0), spine=(15, 10, 1.6), head=(2, -4, -4), l=Leg(.135, .340, 16, 0, .24), r=Leg(.108, .222, 12, 14, .26),
                  L=Arm("root", (.150, .627, .250), (.30, -.3, -1), (-.08, -.58, .81), (-.05, -.83, -.56), Grip(.22, .24, .18, .16, .25, .5, -.5)), R=Arm("root", (.138, .608, .070), (.35, 0, -1), (-.34, -.12, .93), (-.06, -1, -.14), Grip(.16, .19, .19, .15, .25, .55, -.6)))


# 坐着：待一会儿往右边看看，坐久了换个姿势——女生并着的两只脚从左边挪到右边，左手从腿上挪去扶椅沿；男生左脚收进来、右脚伸出去，右手撑着椅沿。往左边看一会儿，换回来。
@seated("Sit", pose="sit seat", say="SitTalk", face="neutral")
def sit(b):
    a = _sit(b); n, m = "LR" if b.f else "RL"; hand = getattr(a, n)              # n：挪去椅沿的那只手；m：留在腿上的
    if b.f:
        side = a.but(spine=(2, 4, -1), head=(-1, 24, 6)); there, back = ((5.00, 5.66), (4.90, 5.56)), ((10.20, 10.86), (10.30, 10.96)); how = .030, .10
        c = a.but(hips=(-.012, -.377, -.056), pelvis=(1, -5, -1), spine=(11, -5, -8), head=(1, -6, -3), l=Leg(-.068, .208, 4, 22, .04), r=Leg(.126, .300, 10, 0, -.28),
                  L=_edge(.080, -2), R=Arm("root", (.028, .602, .156), (.35, -.2, -1), (-.64, -.20, .74), (-.05, -1, -.20), LAP))
    else:
        side = a.but(spine=(13, 15, 1), head=(-1, 21, -2)); there, back = ((4.85, 5.35), (5.25, 5.80)), ((10.55, 11.05), (10.15, 10.65)); how = .016,
        c = a.but(hips=(.006, -.377, -.050), pelvis=(-9, 5, 0), spine=(3, -4, 5), head=(0, -4, -2), l=Leg(.112, .225, 12, 16, .26), r=Leg(.140, .345, 18, 0, .24),
                  L=Arm("root", (.140, .616, .170), (.30, -.3, -1), (-.20, -.20, .96), (.02, -.98, -.20), Grip(.18, .20, .16, .12, .25, .5, -.6)), R=_edge(0, 5))
    away = c.add(spine=(0, -3, 0)).but(head=(-2, -24, -6)); up = hand.but(at=(.150, .645, .150) if b.f else (.132, .682, .150), fingers=(-.45, -.35, .80), grip=LOOSE); over = hand.but(at=(.226, .645, .080), fingers=(.15, -.50, .85), palm=(-.40, -.85, -.35), grip=LOOSE)
    mix = lambda p, q, k: V(*p) + (V(*q) - V(*p)) * k; still = lambda k: getattr(c, m).but(at=tuple(mix(getattr(a, m).at, getattr(c, m).at, k) + V(0, .086 if b.f else .016, 0)))
    half = lambda k, arm, nod: a.but(hips=tuple(mix(a.hips, c.hips, k)), pelvis=tuple(mix(a.pelvis, c.pelvis, k) + V(2, 0, 0)), spine=tuple(mix(a.spine, c.spine, k) + V(4, 0, 0)), head=(nod, -4, 0), **{n: arm, m: still(k)})
    feet = lambda p, q, when, t: dict(l=_step(p.l, q.l, t, *when[0], *how), r=_step(p.r, q.r, t, *when[1], *how))
    tap = pulse((8.4, 8.74), .22, gripR=(-.16, -.08, 0, 0, 0, 0, 0)) if b.f else pulse((3.0, 3.34), .22, gripL=(-.16, -.08, 0, 0, 0, 0, 0))             # 食指在腿上点两下
    slip = lambda t, nod: [K(t, a.but(head=(nod, -4, 1), L=a.L.move(.014, .004, 0), R=a.R.move(.004, .042, -.004)), go=True)] if b.f else []       # 女生两手叠着：右手先抬一抬，左手从底下滑出去、滑回来
    return Loop(12, [K(0, a), K(1.5, a.add(head=(1, -2, -1))), K(2.3, side), K(4.0, side.add(head=(1, 2, -1))), K(4.8, a.add(head=(4, 0, -2))), *slip(4.97, 7), K(5.12, half(.35, up, 9), go=True), K(5.42, half(.75, over, 7), go=True), K(5.85, c), K(6.7, c.add(head=(0, 2, 0))), K(7.4, away), K(9.2, away.add(head=(1, 3, 1))),
                     K(10.0, c.add(head=(4, 0, 0))), K(10.34, half(.75, over, 7), go=True), K(10.66, half(.35, up, 8), go=True), *slip(10.92, 5), K(11.2, a)], alive(.7), tap, lambda t, T: feet(a, c, there, t) if t < 8 else feet(c, a, back, t))


# 坐着说话：右手翻开起个头，收回来；说到要紧处往前倾，女生用指尖点着手心、男生竖着手掌一下一下地点；手收回来停一停（男生小臂搁在腿上，两手握着），说完靠回去，女生两手低低摊开、男生左手往前一递。
@seated("SitTalk", pose="sit_chat sit_talk", rest="Sit", say="SitTalk", face="smile")
def sit_talk(b):
    a = _sit(b); rise = lambda x, y: Arm("chest", (x, y, .200), (.7, -1, -.4), (-.20, -.05, 1), (-.75, -.45, -.30), LOOSE)             # 手从腿上抬起来的半路
    if b.f:
        one = a.but(pelvis=(-3, 5, 0), spine=(4, 4, 0), head=(-1, 3, 7), R=Arm("chest", (.262, -.095, .178), (.3, -1, -.55), (.85, .36, .40), (-.34, .92, .16), SHOW), L=a.L.but(at=(.036, .604, .156)))
        two = a.but(pelvis=(7, 4, 0), spine=(19, 0, 0), head=(3, 1, -4), L=Arm("chest", (.085, -.140, .225), (.7, -1, -.45), (-.66, .16, .73), (-.40, .90, -.10), Grip(.14, .18, .24, .31, .15, .2, -.3)), R=Arm("chest", (.100, -.030, .235), (.7, -1, -.35), (-.74, -.36, .56), (-.30, -.80, -.45), Grip(.05, .55, .66, .74, .35, .5)))
        low = a.but(pelvis=(3, 5, 0), spine=(13, 0, -.6), head=(3, -1, 0), L=a.L.move(0, .008, 0), R=a.R.move(0, .008, 0)); tap = dict(R=(-.004, -.030, .004), L=(0, -.006, 0))
        three = a.but(pelvis=(-8, 5, 0), spine=(-3, -1, 1.5), head=(-2, 2, -6), L=Arm("chest", (.185, -.140, .235), (.45, -1, -.5), (.52, .22, .82), (-.42, .90, .02), SHOW, 3), R=Arm("chest", (.166, -.190, .222), (.45, -1, -.5), (.44, .08, .89), (-.40, .90, .05), SHOW, 3))
        lift, spread = a.but(spine=(4, 3, 0), head=(2, 2, 3), R=rise(.13, -.215)), a.but(spine=(4, 0, 0), head=(1, 1, -2), L=rise(.13, -.165), R=rise(.13, -.150)); flip = Arm("root", (.112, .716, .232), (1, -.4, -.5), (-.70, -.05, .70), (-.75, -.05, -.65), LOOSE)
        # 两手本来叠着：右手先让开，左手才翻得过来（flip 是掌心朝里立着的半路），放回去也是左手先到
        turns = [K(2.48, a.but(pelvis=(-3, 5, 0), spine=(4, -1, -1), head=(3, 0, 1), L=a.L.but(at=(.070, .614, .146), palm=(-.25, -1, -.25)), R=a.R.move(.021, .065, 0)), go=True), K(2.65, a.but(pelvis=(0, 5, 0), spine=(9, -1, -.6), head=(4, 0, -1), L=flip, R=a.R.move(.066, .175, .030)), go=True),
                 K(4.52, low.but(spine=(16, 0, -.4), L=flip, R=low.R.move(.061, .170, .020)), go=True), K(4.72, low.but(spine=(14, 0, -.5), L=a.L.but(at=(.070, .614, .138), palm=(-.30, -1, -.20)), R=low.R.move(.021, .075, -.006)), go=True),
                 K(5.42, low.but(spine=(8, 0, 0), L=a.L.but(at=(.076, .620, .134), fingers=(-.50, -.10, .86), palm=(-.22, -1, -.16)), R=low.R.but(fingers=(-.62, -.14, .77), palm=(-.35, -.90, -.25)).move(.031, .080, 0)), go=True), K(7.00, a.but(L=a.L.move(.006, .014, 0), R=a.R.move(.031, .085, 0)), go=True)]
    else:
        one = a.but(spine=(13, 9, 1), head=(-1, -5, -6), R=Arm("chest", (.284, -.100, .180), (.3, -1, -.55), (.84, .36, .42), (-.34, .92, .16), SHOW))
        two = a.but(pelvis=(6, 0, 0), spine=(25, 4, 0), head=(5, -4, 3), R=Arm("root", (.130, .770, .320), (.35, -1, -.6), (-.25, .80, .55), (-.90, -.10, -.40), Grip(.05, .10, .18, .28, .15, .35, -.4)))
        low = a.but(pelvis=(7, -3, 0), spine=(28, -4, .6), head=(4, 2, -2), L=Arm("root", (.072, .602, .250), (.6, -.2, -.9), (-.90, -.06, .42), (-.25, -.60, -.75), Grip(.88, .90, .92, .94, .6, .8)), R=Arm("root", (.055, .610, .296), (.6, -.3, -.8), (-.88, -.20, .34), (-.30, -.28, -.90), Grip(.34, .40, .46, .52, .5, .7, -.8)))
        three = a.but(spine=(7, 2, 1.6), head=(-2, -3, 5), L=Arm("chest", (.205, -.150, .275), (.35, -1, -.5), (.44, .24, .87), (-.36, .92, -.12), Grip(.08, .14, .22, .30, .1, .1, .05), 2), R=a.R.but(shrug=2))
        lift, spread = a.but(spine=(13, 9, 0), head=(2, -4, -4), R=rise(.17, -.215)), a.but(spine=(12, 3, 0), head=(1, 1, -2), L=rise(.19, -.165)); tap = dict(R=(0, -.034, .012)); turns = []
    hit = two.add(head=(4, 0, 0), spine=(1.5, 0, 0), **tap)
    keys = [K(0, a), K(.38, a.add(head=(-1, 1, 1))), K(.66, lift, go=True), K(1.0, one), K(1.20, one.add(head=(4, 0, 0), R=(.006, -.026, .014)), "out"), K(1.42, one.add(R=(.008, -.004, .004)), "out"), K(1.68, one.add(R=(.012, -.012, .006), head=(1, 0, -1))), K(2.08, a), K(2.40, a.add(head=(2, -1, -2))),
            K(2.86, two), K(3.02, hit, "in"), K(3.24, two, "out"), K(3.40, hit, "in"), K(3.66, two.add(R=(0, -.012, 0)), "out"), K(4.25, two.add(head=(1, 1, 1), R=(0, -.020, .004))), K(4.92, low), K(5.28, low.add(head=(1, 0, 1))), K(5.56, spread, go=True), K(5.92, three), K(6.55, three.add(L=(.008, -.016, .004), head=(2, 0, 1), shrug=-2)), K(7.24, a)]
    return Loop(8, sorted(keys + turns, key=lambda k: k.t), alive(.6))


# 坐着看手机：女生两手捧着往下翻，翻到有意思的举高一点、左手托住右肘接着看，中间抬头望一眼；男生左手扣着膝头看，看入神了往前趴、右肘架到腿上、右脚跟踮起来，再直起身抬头望一眼。
@seated("SitPhone", pose="sit_phone", held=[Held("phone", "R", (0, .012, .012), (0, 180, 0))], face="neutral")
def sit_phone(b):
    a = _sit(b)
    if b.f:
        one = a.but(pelvis=(-3, 5, 0), spine=(9, -1, -1), head=(15, 3, 4), R=Arm("chest", (.050, -.080, .290), (.6, -1, -.15), (-.38, .82, .42), (-.28, .36, -.89), CASE), L=Arm("chest", (.053, -.123, .276), (.6, -1, -.15), (-.70, .60, .40), (-.30, .52, -.80), Grip(.10, .13, .17, .21, .3, .2, -.4)))
        two = a.but(pelvis=(-4, 5, 0), spine=(6, -1, -1), head=(14, 6, 3), R=Arm("chest", (.104, -.064, .264), (.15, -1, .25), (-.24, .86, .45), (-.24, .38, -.89), CASE), L=Arm("chest", (-.045, -.208, .168), (1, -.6, -.3), (-1, .08, -.02), (-.05, .95, -.30), Grip(.26, .30, .34, .38, .3, .2, -.1)))
        go = two.but(spine=(8, -1, -1), head=(14, 4, 4), L=Arm("chest", (.070, -.200, .235), (1, -.8, -.3), (-.80, .30, .50), (-.62, .72, -.30), LOOSE)).add(R=(-.016, -.020, .014))
        look = two.but(head=(2, -16, -2), spine=(4, -3, -1)).add(R=(.006, -.018, .006))
        keys = [K(0, one), K(1.9, one.add(head=(1, -1, 1), spine=(1, 0, 0))), K(3.3, one.add(head=(-1, 1, 3), R=(.002, .006, -.006), L=(.002, .006, -.006))), K(3.95, go, go=True), K(4.45, two), K(6.1, two.add(head=(1, -1, 2))), K(6.55, look), K(7.5, look.add(head=(1, -2, 1))), K(8.1, two), K(8.7, go, go=True), K(9.2, one)]
    else:
        one = a.but(spine=(14, 9, 1.4), head=(14, -4, -4), R=Arm("chest", (.100, -.115, .285), (.5, -1, -.35), (-.30, .84, .44), (-.26, .40, -.88), CASEM))
        two = a.but(hips=(0, -.377, -.040), pelvis=(22, -3, 0), spine=(54, 1, 0), head=(16, 2, -3), r=a.r.but(heel=36), R=Arm("root", (.086, .688, .398), (.24, -1, -.25), (-.34, .60, .82), (-.22, .74, -.60), CASEM), L=Arm("root", (.136, .594, .312), (.45, -.8, -.7), (-.18, -.70, .69), (-.22, -.70, -.66), Grip(.22, .27, .33, .40, .25, .5, -.5)))
        look = one.but(head=(1, -21, -1), spine=(13, 6, 1)).add(R=(.004, -.022, .004))
        keys = [K(0, one), K(1.2, one.add(head=(1, 1, -1))), K(2.1, one.add(head=(2, 0, 0), spine=(2, 0, 0))), K(3.3, two), K(4.7, two.add(head=(0, 1, 2))), K(6.0, two.add(head=(-1, 0, 1), spine=(1, 0, 0))), K(7.1, one), K(7.6, look), K(8.6, look.add(head=(1, -2, 0))), K(9.2, one)]
    return Loop(10, keys, alive(.6), pulse((.7, 1.25, 2.6, 5.0, 5.5, 9.5), .22, gripR=(0, 0, 0, 0, .28, .25, 0)))


GO = .45                                             # 坐下时游戏头 0.6 秒把人从椅子前面这么远（米）挪到座位上，起身是最后 0.5 秒挪回去，都是慢快慢（WorldPlayer.StepSeat）

def _feet(p, q, root, lift, **when):
    """坐下、起身的两只脚：在世界里踩着不动，到点了各挪一步。root(t) 是人这时离座位多远，脚的数从这里减掉。"""
    def one(n, t, T): u, v = getattr(p, n), getattr(q, n); s = _step(u.but(z=u.z + root(0)), v.but(z=v.z + root(T)), t, *when[n], lift); return s.but(z=s.z - root(t))
    return lambda t, T: {n: one(n, t, T) for n in when}


# 坐下：扭头看一眼椅子，女生右手把裙子后面抚平、左手按着裙子前面，男生左手先扶到椅沿、右手撑着腿；上身前倾，胯往后往下坐实了，背再直起来，脚一只一只收好。
@seated("SitDown", face="neutral")
def sit_down(b):
    a = _sit(b); s = a.but(**vars(b.stand)); root = lambda t: GO * (1 - EASE["io"](min(1, t / .6)))
    if b.f:                                          # 右手贴在裙子外面，指头顺着裙摆张开的方向：裙子宽、外套长的人手才不会插进衣服里
        look = s.but(hips=(-.004, -.032, .020), pelvis=(9, 9, 1), spine=(9, 20, -1), head=(12, 58, 8), R=Arm("hips", (.190, .012, -.096), (.25, 0, -1), (.12, -1, -.09), (-.80, -.05, .60), SMOOTH), L=Arm("hips", (.118, .026, .202), (.9, -.1, -.8), (-.34, -.80, .50), (-.35, -.35, -1), LOOSE))
        bend = s.but(hips=(0, -.160, .038), pelvis=(20, 6, 0), spine=(30, 8, 0), head=(15, 26, 4), R=Arm("hips", (.152, .034, -.122), (.25, 0, -1), (.06, -1, -.09), (-.65, .03, .76), SMOOTH), L=Arm("hips", (.090, .105, .240), (.9, -.1, -.8), (-.40, -.62, .68), (-.20, -.68, -.70), LAP))
        near = s.but(hips=(.003, -.330, -.050), pelvis=(16, 5, 0), spine=(31, 1, 0), head=(12, 6, 3), R=Arm("hips", (.224, .080, .005), (.15, -.1, -1), (-.04, -.40, .91), (-.80, -.58, -.20), SMOOTH), L=Arm("hips", (.070, .165, .225), (.9, -.1, -.8), (-.65, -.35, .70), (-.10, -1, -.25), LAP))
        down = a.but(pelvis=(7, 5, 0), spine=(22, 0, -.6), head=(9, 0, 3), R=Arm("root", (.132, .682, .112), (.1, -.3, -1), (-.46, -.10, .88), (-.12, -1, -.18), SMOOTH), L=a.L.but(at=(.060, .616, .188)))
        up = a.but(pelvis=(-1, 5, 0), spine=(10, -1, -1), head=(5, -3, 3), R=a.R.move(.016, .030, -.012))
        return Keys(K(0, s), K(.16, look, go=True), K(.36, bend, go=True), K(.60, near, go=True), K(.75, down), K(.98, up, go=True), K(1.25, a),
                    layers=(_feet(s, a, root, .03, l=(.14, .40), r=(.64, .90)), pulse(.64, .56, L=(0, .028, .020)), pulse(.72, .20, R=(.010, .034, -.016))))             # 裙子搭到腿上时左手让着裙边；右手从后面收回来，抬高一点越过它
    look = s.but(hips=(.004, -.037, .024), pelvis=(6, -8, 0), spine=(10, -16, 1), head=(14, -50, -6), L=Arm("hips", (.195, -.010, -.030), (.5, .1, -1), (.05, -1, .10), (-1, -.05, -.1), LOOSE), R=Arm("hips", (.130, -.010, .140), (.8, 0, -.8), (-.25, -.80, .55), (-.50, -.30, -.85), LOOSE))
    bend = s.but(hips=(0, -.170, .042), pelvis=(16, -5, 0), spine=(28, -7, 1), head=(14, -28, -4), L=Arm("root", (.215, .712, -.015), (.5, .1, -1), (.30, -.75, .45), (-.30, -.80, -.42), LOOSE), R=Arm("root", (.140, .690, .215), (.35, -.1, -1), (-.20, -.45, .88), (-.10, -1, -.40), LOOSE))
    near = s.but(hips=(0, -.335, -.045), pelvis=(13, -3, 0), spine=(30, 1, 1), head=(12, -5, -2), L=_edge(.040), R=Arm("root", (.140, .618, .230), (.35, -.2, -1), (-.20, -.38, .90), (-.08, -1, -.36), KNEE))
    down = a.but(pelvis=(3, -1, 0), spine=(25, 3, 1), head=(9, -2, -2), L=_edge(.032), R=a.R.move(.004, .006, .090))
    up = a.but(pelvis=(-7, 0, 0), spine=(19, 7, 1.4), head=(5, -4, -3), L=Arm("root", (.180, .640, .205), (.28, -.3, -1), (0, -.38, .92), (-.26, -1, -.20), LOOSE), R=a.R.move(0, .002, .022))
    return Keys(K(0, s), K(.15, look, go=True), K(.34, bend, go=True), K(.55, near, go=True), K(.68, down), K(.90, up, go=True), K(1.15, a), layers=(_feet(s, a, root, .024, r=(.14, .38), l=(.62, .86)),))


# 起身：往前倾，左手撑着膝盖、右手在椅沿上一撑，胯离了座往前往上；女生右手顺势绕到身后把裙子抚平。边起边往前迈，一只脚一步，站直。
@seated("StandUp", face="neutral")
def stand_up(b):
    a = _sit(b); s = a.but(**vars(b.stand)); T = 1.05 if b.f else 1; root = lambda t: GO * EASE["io"](max(0, (t - T + .5) / .5))
    if b.f:                                          # 右手从外侧绕过裙角再落到椅沿上
        over = a.but(hips=(.004, -.377, -.044), pelvis=(3, 5, 0), spine=(14, -1, -.8), head=(6, -3, 4), L=a.L.move(.002, .026, .059), R=Arm("root", (.262, .660, .150), (.5, 0, -1), (.14, -.30, .94), (-.35, -.90, -.30), LOOSE))
        lean = a.but(hips=(.004, -.377, -.020), pelvis=(14, 5, 0), spine=(31, 0, 0), head=(9, -2, 3), L=Arm("root", (.070, .606, .262), (.4, -.3, -1), (-.42, -.30, .86), (-.08, -1, -.30), KNEE), R=_edge(.130).move(.006))
        off = lean.but(hips=(.022, -.300, .060), pelvis=(21, 5, 0), spine=(36, 0, 0), head=(9, -1, 3), L=lean.L.but(fingers=(-.34, -.50, .79), palm=(-.10, -.87, -.48)).move(.006, .034, .058), R=Arm("hips", (.212, .040, -.004), (.15, -.1, -1), (.10, -.92, .38), (-1, -.10, .10), SMOOTH))
        rise = s.but(hips=(.026, -.130, .096), pelvis=(14, 5, .8), spine=(23, -1, -.6), head=(5, -1, 2), L=Arm("hips", (.098, .045, .200), (.5, -.1, -1), (-.32, -.85, .42), (-.25, -.35, -.90), KNEE), R=Arm("hips", (.158, .048, -.122), (.25, 0, -1), (.06, -1, -.09), (-.65, .03, .76), SMOOTH))
        tall = s.but(hips=(-.008, -.033, .022), pelvis=(6, 4, 1.4), spine=(6, -2, -1.2), head=(1, -1, 2), L=s.L.move(.004, .008, .040), R=Arm("hips", (.202, .008, -.052), (.45, 0, -1), (.12, -1, -.04), (-.82, -.05, .58), LOOSE))
        return Keys(K(0, a), K(.11, over, go=True), K(.24, lean), K(.43, off, go=True), K(.63, rise, go=True), K(.84, tall, go=True), K(T, s),
                    layers=(_feet(a, s, root, .03, r=(.56, .80), l=(.76, 1.01)), pulse(.60, .34, L=(.004, .022, .034))))             # 大腿立起来、裙子落下来时左手往前往上让，指头不陷进腿里，裙边不压到手上
    over = a.but(hips=(0, -.377, -.040), pelvis=(2, -1, 0), spine=(26, 8, 1), head=(7, -4, -3), R=Arm("root", (.212, .660, .056), (.3, 0, -1), (.06, -.40, .92), (-.35, -.88, -.32), LOOSE))
    lean = a.but(hips=(0, -.377, -.015), pelvis=(15, -2, 0), spine=(35, 6, .6), head=(11, -4, -2), L=a.L.but(at=(.150, .630, .262), fingers=(-.08, -.48, .87)), R=_edge(.012, 3))
    off = lean.but(hips=(0, -.295, .064), pelvis=(23, -3, 0), spine=(39, 3, .4), head=(10, -1, -2), L=lean.L.move(0, .022, .028), R=Arm("hips", (.212, .020, .000), (.4, 0, -1), (.10, -.80, .60), (-.85, -.50, -.10), LOOSE))
    rise = s.but(hips=(.002, -.125, .098), pelvis=(14, -5, -.5), spine=(26, 2, .6), head=(6, 1, -1), L=Arm("hips", (.168, .020, .135), (.35, -.1, -1), (-.06, -.94, .33), (-.70, -.30, -.60), LOOSE), R=Arm("hips", (.195, -.040, -.020), (.4, 0, -1), (.02, -1, .15), (-1, 0, -.30), LOOSE))
    tall = s.but(hips=(.004, -.033, .026), pelvis=(3, -6, -.8), spine=(9, 3, .6), head=(1, 1, -1), L=s.L.move(.004, .004, .025), R=s.R.move(.006, .004, -.010))
    return Keys(K(0, a), K(.10, over, go=True), K(.22, lean), K(.40, off, go=True), K(.58, rise, go=True), K(.79, tall, go=True), K(T, s),
                layers=(_feet(a, s, root, .024, r=(.50, .73), l=(.70, .95)), pulse(.49, .24, L=(.030, .054, .034))))             # 大腿立起来时左手跟着抬，指头不陷进裤子
