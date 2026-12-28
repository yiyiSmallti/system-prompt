"""神社后院那顿长桌饭，和别处剧本里也用得上的几段：弯着腰看桌上的东西、凑过去看一眼、端着碗吃饭、捂住自己的嘴。女生男生各有各的样子，Claude 看东西、ChatGPT 凑过去看各有自己的一份。"""
from dataclasses import replace
from k import *
from .chatgpt import S as CHATGPT
from .claude import BOOK, OUT, UP, S as CLAUDE
from .desk import STICKS, TIP, _aim, _bite, _during
from .street import put

WHO = ("crowd_girl_b", "crowd_boy_a")


# ---------------------------------------------------------------- 弯着腰看桌上的东西
# 从胯上折，背是平的，头抬着。桌沿在身前 0.32 米，手和身子都在它外面。
@move("Peer", who=WHO[0], pose="peer", face=((0, "neutral"), (2.9, "focus"), (4.4, "smile"), (6.1, "neutral")))
def peer(b):
    """左手在背后握着右手腕，右脚尖点在后面，从左往右看；看到一半停住，右脚跟上来蹲低凑近，头发别到耳后，食指点着下巴琢磨；看明白了，手落下来按着裙子，重心换到右脚，看完右边。"""
    a = b.stand.but(hips=(-.010, -.012, -.050), pelvis=(12, -4, .4), spine=(33, -9, .2), head=(9, -23, 5), l=Leg(.050, .050, 6, 0, -.02), r=Leg(.030, -.150, 14, 34, -.10),
                    L=Arm("hips", (.014, .072, -.118), (1, -.3, -.6), (-.96, -.10, -.18), (-.18, .06, -1), Grip(.34, .39, .45, .52, .35, .2, -.7)), R=Arm("hips", (.034, .084, -.180), (1, -.3, -.6), (-.28, -.95, .16), (-.94, .28, -.02), Grip(.30, .36, .42, .50, .35, .7, -.85)))
    let = a.but(L=a.L.move(.014, 0, 0).but(fingers=(-.90, -.40, -.18), grip=Grip(.18, .22, .27, .33, .25, .1, -.7)))      # 左手松开，右手才抽得走、放得进
    side, up = Arm("chest", (.222, -.345, -.020), (.6, .1, -1), (-.04, -.98, .15), (-.95, .10, -.10), LOOSE), Arm("chest", (.168, -.205, .165), (1, -.6, -.4), (-.66, .20, .50), (-.45, .05, -.90), LOOSE)
    mid = a.but(pelvis=(12.5, 0, .4), spine=(34, -1, 0), head=(11, -3, 2)); at = lambda p, *h, **k: p.but(R=Arm("head", *h), **k)
    near = at(mid, (.150, -.030, .085), (.35, -1, .05), (-.38, .87, -.31), (-.72, -.47, -.46), Grip(.25, .29, .33, .38, .60, .2, -.8), hips=(.002, -.040, -.050), pelvis=(13, 2, .4), spine=(41, 2, -.4), head=(16, 1, -6), l=Leg(.050, .050, 2, 0, -.06), r=Leg(.054, -.040, -6, 16, -.14), L=a.L.but(at=(.068, .086, -.116), fingers=(-.92, -.36, .14), palm=(.02, .10, -1), grip=Grip(.38, .47, .56, .66, .45, .7, -.8)))
    past, chin = at(near, (.134, -.082, .100), (.38, -1, 0), (-.46, .86, -.10), (-.62, -.36, -.70), Grip(.24, .38, .46, .53, .48, .4, -.7)), at(near, (.090, -.128, .100), (.40, -1, -.05), (-.50, .85, .14), (-.50, -.20, -.84), Grip(.22, .56, .66, .74, .35, .6, -.6), head=(16, 3, -4))
    right = near.but(hips=(.012, -.018, -.046), pelvis=(12, 5, -.6), spine=(33, 11, .4), head=(9, 22, -5), l=Leg(.050, .050, 2, 24, -.10), r=Leg(.054, -.040, 4, 0, -.04), R=Arm("hips", (.062, .070, .152), (.8, -.1, -1), (-.40, -.80, .46), (-.06, -.44, -.90), Grip(.10, .13, .17, .22, .30, 1, -.8)))
    return Loop(9.6, [K(0, a), K(1.1, a.add(head=(1, 3, 0))), K(2.45, mid), K(2.75, mid.add(head=(-1.5, 2, 1)).but(L=let.L)), K(3.10, step(mid, near, "r", .4, L=near.L, R=side, r=Leg(.042, -.094, 4, 14, -.12, .045)), go=True), K(3.48, near.but(hips=(0, -.034, -.050), spine=(39, 1, -.3), head=(16, 0, -5), R=up), go=True), K(3.95, near), K(4.25, near.add(head=(.5, 0, 0))), K(4.45, past, go=True), K(4.72, chin), K(5.6, chin.add(head=(1, 3, .5), spine=(.6, .5, 0))),
                      K(6.0, right.but(hips=(.006, -.030, -.048), spine=(37, 6, 0), head=(13, 11, -4), R=up.but(at=(.150, -.215, .185), fingers=(-.76, -.12, .44))), go=True), K(6.35, right.but(R=right.R.move(.022, .062, .040).but(fingers=(-.52, -.66, .50))), go=True), K(6.85, right), K(8.0, right.add(head=(1, 3, -.5))), K(8.34, step(right, a, "r", .35, R=side.move(.024, .030, .085), r=Leg(.042, -.094, 8, 18, -.08, .045)), go=True), K(8.72, let.but(spine=(33, -4, 0), head=(11, -8, 2), R=side.move(0, .005, -.045)), go=True), K(9.26, let)], alive(.6))


@move("Peer", sex="m", who=WHO[1], pose="peer", face=((0, "neutral"), (2.5, "surprised"), (3.0, "focus"), (5.2, "smile"), (7.6, "neutral")))
def peer_m(b):
    """左手撑在大腿上，右手叉着腰，大剌剌地扫过去；看到一半咦了一下，右手也撑到膝盖上，踮起后脚跟蹲低了凑过去；看明白了，换左手叉腰，左脚收回来，撑着右腿往右看完。"""
    prop = Grip(.10, .13, .18, .24, .15, .15, -.6)
    on = lambda x, y, z, fingers, palm: Arm("root", (x, y, z), (1, .1, -.6), fingers, palm, prop, 5)      # 掌心压实在大腿外前侧，手指顺着腿朝膝盖
    waist, side = Arm("hips", (.170, .100, .030), (1, -.15, -.7), (-.56, -.42, .72), (-.90, -.14, -.55), Grip(.14, .17, .21, .26, .25, .5, -.6)), Arm("root", (.258, .752, -.050), (.4, 0, -1), (-.02, -1, -.02), (-1, 0, -.20), LOOSE); by = waist.but(at=(.226, .066, -.050), fingers=(-.10, -.90, .40), palm=(-1, .05, -.10), grip=LOOSE)      # 叉在胯上的手；垂在身侧；两者之间绕过胯
    a = b.stand.but(hips=(.004, -.124, -.138), pelvis=(29, 3, -.4), spine=(43, -3, .2), head=(9, -21, -4), l=Leg(.120, .090, 22, 0, .24), r=Leg(.112, -.090, 14, 0, .20), L=on(.111, .679, .059, (.30, -.71, .64), (-.34, -.71, -.62)), R=waist)
    mid = a.but(pelvis=(29, 1, -.2), spine=(43, 2, .2), head=(10, -4, 0))
    low = a.but(hips=(.004, -.158, -.143), pelvis=(32, 0, .4), spine=(48, -4, .4), head=(13, 2, 5), r=Leg(.112, -.090, 14, 24, .20), L=on(.108, .680, .044, (.34, -.63, .70), (-.32, -.78, -.55)), R=on(.136, .632, .091, (.30, -.65, .71), (-.35, -.76, -.55)).but(grip=Grip(.26, .29, .32, .34, .15, .15, -.6)))
    right = a.but(hips=(-.014, -.132, -.128), pelvis=(30, 2, .8), spine=(46, 7, 1.2), head=(11, 24, 3), l=Leg(.118, .030, 22, 6, .22), L=waist, R=on(.109, .674, .018, (.21, -.79, .58), (-.35, -.62, -.70)))
    part = lambda p, q, k, **more: step(p, q, "r", k, r=p.r, **more)
    return Loop(9, [K(0, a), K(.9, a.add(head=(1, 3, 0))), K(2.2, mid), K(2.6, mid.add(head=(-3, 5, 6))), K(2.82, part(mid, low, .3, head=(8, 3, 6), R=by), go=True), K(3.04, part(mid, low, .65, head=(12, 0, 5), R=side), go=True), K(3.55, low), K(5.2, low.add(head=(1, 3, -1), spine=(.6, 1, 0))),
                    K(5.55, step(low, right, "l", .45, L=side, R=low.R.move(-.012, .018, -.034), l=Leg(.120, .060, 22, 10, .22, .045)), go=True), K(5.84, part(right, low, .15, L=by), go=True), K(6.25, right), K(7.4, right.add(head=(1, 3, .5))),
                    K(7.58, part(right, a, .15, L=by), go=True), K(7.80, step(right, a, "l", .5, L=side, R=right.R.move(0, .008, -.008), l=Leg(.120, .060, 22, 8, .22, .045)), go=True), K(8.15, a.but(hips=(-.002, -.130, -.133), spine=(45, 1, .5), head=(10, 0, 0), R=right.R.move(0, .012, -.012))), K(8.52, a.but(spine=(43.5, -1, .2), head=(10, -9, -2), R=side), go=True), K(8.74, a.but(head=(9, -16, -3), R=by), go=True)], alive(.6))


# 剧本里写 peer，Claude 自己放的就是这份，按名字找，不登记。
@move("Peer_claude", who="claude", held=[BOOK], face=((0, "focus"), (5.0, "gentle"), (6.7, "focus")))
def peer_claude(b):
    """左臂抱着书弯下来，眼睛从左边一枚一枚数过去；数到当中停住，凑近，右手扶一下镜框、放回书边，嘴角动一下，再接着数完。"""
    a = CLAUDE.but(hips=(-.004, -.018, -.066), pelvis=(14, 3, .4), spine=(33, -7, -.4), head=(11, -20, 4), l=Leg(.044, -.044, 10, 0, -.02), r=Leg(.040, .050, 3, 0, -.08), R=CLAUDE.R.but(elbow=(1, -.6, .6)))
    stop = a.but(hips=(-.004, -.028, -.054), pelvis=(15, 4, .4), spine=(38, 1, -.4), head=(17, 1, -4), l=Leg(.044, -.044, 10, 20, -.06))
    push = stop.but(spine=(36, 0, -.4), head=(15, 0, 3), R=Arm("head", (.067, -.048, .170), (.35, -1, -.15), (-.499, .798, -.339), (-.640, -.603, -.477), Grip(.04, .60, .72, .80, .55, .75, -.40)))
    out, up = OUT.but(elbow=(1, -.7, .4)), UP.but(elbow=(.9, -1, .2))      # 弯着腰头发垂到身前，肘往前让，别从头发里穿过去
    def count(t, *looks):                                 # 一枚一枚数：眼睛跳到下一枚，停一下，头跟着点一点
        return [k for i, (y, z) in enumerate(looks) for p in [a.but(spine=(33, y * .55, -.4), head=(11, y * .82, z))] for k in (K(t + i * .68, p, "out"), K(t + i * .68 + .32, p.add(head=(4, .6, 0))))]
    return Loop(11, [*count(0, (-20, 4), (-14, 3), (-8, 2), (-2, 1)), K(3.0, stop.but(head=(16, 3, 0))), K(3.35, stop), K(3.6, stop.but(R=out), go=True), K(3.85, push.but(head=(16, 0, 1), R=up), go=True), K(4.10, push.add(R=(.012, -.004, .026)), go=True), K(4.26, push.add(R=(0, -.005, .001), head=(1, 0, 0))), K(4.42, push), K(4.80, push.add(head=(-1, 1, .5))),
                     K(5.05, stop.but(R=up), go=True), K(5.30, stop.but(head=(16, 1, -3), R=out), go=True), K(5.65, stop.but(head=(16, 1, -5))), K(6.6, stop.but(head=(17, 2, -6), spine=(38.6, 1, -.4))), *count(7.2, (4, -1), (10, -2), (16, -3), (22, -4)), K(10.2, a.but(head=(11, 3, 0), spine=(33, 1, -.4)), go=True)], alive(.4))


# ---------------------------------------------------------------- 凑过去看一眼
# 只动上半身。脊柱叠上去只吃七成，所以写得比看到的深。没用到的手钉在胸前的坐标里，一动不动。
LEAN = dict(in_=.32, out_=.4, hit=(.52,), face=((0, "neutral"), (.34, "focus"), (.94, "asleep"), (1.09, "focus"), (1.55, "neutral")))
def _lean(b, s, sag=0):
    """头先转过去，肩晚一点跟上，低头盯住；收的时候肩先回，头最后离开。s 是起手的姿势，sag 是左手贴着裙子不跟着胸往下沉，自己让出多少。"""
    if b.f:
        see = s.but(spine=(33, 9, -.6), head=(14, 15, 6), R=Arm("head", (.060, -.090, .122), (.4, -1, -.10), (-.56, .82, -.12), (-.60, -.30, -.74), Grip(.44, .74, .84, .92, .25, .3, -.5)))
        lift = Arm("chest", (.186, -.140, .165), (.6, -1, -.4), (-.22, .80, .56), (-.90, .05, -.43), SOFT); low = lift.move(.012, -.100, -.040).but(fingers=(-.10, -.25, .96), palm=(-.95, -.15, -.27)); near = see.R.move(.008, -.030, .012)
    else: see = s.but(spine=(36, 11, .4), head=(15, 20, -6)); lift = low = near = s.R
    at = lambda k, spine, head, R: s.but(spine=spine, head=head, L=s.L.move(y=-sag * k), R=R); see = see.but(L=s.L.move(y=-sag)); side = see.head[2] / 6; more = see.add(head=(3, 1.5, side), spine=(4, 1, 0))
    stay = [K(1.28, see.add(head=(1.5, 1, .8 * side), spine=(.8, .4, 0)))] if b.f else [K(1.08, see.add(head=(.6, .4, .3 * side), spine=(.4, .2, 0))), K(1.25, more), K(1.36, more)]
    return Keys(K(0, s), K(.16, at(.3, (7, 3, 0), (4, 9, side), low), go=True), K(.34, at(.65, (20, 6, -.4), (7, 14, 3 * side), lift), go=True), K(.52, see.add(head=(1, 0, 0)).but(R=near), go=True), K(.68, see), *stay,
                K(1.56, at(.6, (18, 5, 0), (9, 12, 3 * side), near), go=True), K(1.74, at(.3, (9, 3, 0), (6, 7, side), lift), go=True), K(1.92, at(.1, (3, 0, 0), (3, 2, side), low), go=True), K(2.16, s), K(2.25, s), lag=dict(spine=.06, head=.02))


@move("LeanIn", sex="fm", who=WHO, act="lean_in", **LEAN)
def lean_in(b):
    """右前方有个东西：扭头看见，脖子和上胸跟着探出去，低头盯住，眨一下眼，看清了收回来。女生食指抵到下巴底下；男生两手不动，头歪着，眨完眼又往前凑近一点。"""
    return _lean(b, b.pin(b.stand, "L" if b.f else "LR"))


# ChatGPT 站着时左手贴在裙子前面，照大家那份会被带进裙子里；她自己放的是这份，按名字找，不登记。
@move("LeanIn_chatgpt", who="chatgpt", **LEAN)
def lean_in_chatgpt(b):
    """同一个凑过去看一眼，左手留在裙子前面原处。"""
    return _lean(b, CHATGPT, .034)


# ---------------------------------------------------------------- 长桌边端着碗吃饭
# 桌面高 .71、桌沿在身前 .25。碗斜靠在虎口里，碗底搁在手指上；筷子照 SitEat 的拿法，筷尖对着饭、菜、嘴走。
BOWL, CUP = Held("white_rice", "L", (-.012, .028, .022), (-90, -166, 26)), Grip(.30, .36, .43, .50, .20, .20, -.40)
RICE, DISH = (lambda a, z: replace(_bite(a), id="rice_bite", scale=1, when=(a, z))), (lambda a, z: replace(_bite(a), when=(a, z)))      # 筷尖上的一团饭、一块菜：从 a 夹起来，z 进了嘴
def _cup(b, x, y, z, front=(-.5, 0, .87), top=(0, 1, -.10), elbow=(.7, -1, 0)): return put(b, BOWL, "root", (x, y, z), front, top, elbow, CUP)      # 碗底放在哪，x 朝她左边
def _tip(b, x, y, z, fingers=(-.65, .53, .54), palm=(-.75, -.36, -.55), elbow=(.25, -1, -.35)): return _aim(b, STICKS, TIP, (x, y, z), fingers, palm, elbow)      # 筷尖放在哪
def _far(b, x, y, z): return _tip(b, x, y, z, (-.15, .30, .94), (-.90, -.42, .02), (.7, -1, -.3))      # 伸到桌子当中，筷子朝下夹
def _rest(b, x, z): return _tip(b, x, .742, z, (-.14, .19, .97), (-.97, .15, -.17), (.7, -1, -.4) if b.f else (1, -.5, -.4))      # 手腕搭在桌沿上歇着，筷子朝斜前
def _eat(b, p):
    """筷尖送到嘴边：肘收在身边，筷子斜着往上，手跟着头。"""
    T, _, _ = b.body.solve([(p, 1.0)]); return b.pin(p.but(R=_tip(b, *b.body.at["Head"] + turn(T["Head"], V(.004, .008, .098)), (-.30, .95, -.06), (-.76, -.28, -.58), (.2, -1, -.2))), "R", "head")
def _sit(b):
    """坐在小板凳上：(胯往前挪多少, 脊柱, 头, 胯)，两只手另写。女生并着膝盖，两脚偏在左边、后面那只踮着；男生左脚往后收。"""
    legs = dict(l=Leg(.150, .215, 6, 0, -.24), r=Leg(-.040, .130, 0, 22, .02)) if b.f else dict(l=Leg(.108, .090, 12, 38, .28), r=Leg(.130, .300, 16, 0, .26))
    return lambda z, spine, head, pelvis=(-4, 0, 0), **k: b.sit.but(hips=(0, -.377, z), pelvis=pelvis, spine=spine, head=head, **legs, **k)

DINNER = dict(pose="sit_bowl", seat=True, desk=True, on=("stool", "desk"))
@move("SitBowl", who=WHO[0], held=[BOWL, STICKS, RICE(.30, .80), RICE(2.55, 3.03), DISH(5.98, 7.72)], face=((0, "smile"), (.55, "excited"), (.95, "happy"), (2.2, "smile"), (2.78, "excited"), (3.2, "happy"), (3.85, "grin"), (5.2, "focus"), (6.4, "smile"), (7.45, "excited"), (7.95, "relief"), (9.6, "smile")), **DINNER)
def sit_bowl(b):
    """碗端得高高的，小口扒了两口，抬头冲左手边的人笑一下；探过去从桌子当中夹一块菜，在饭上搁一搁，一口吃掉，眯起眼睛嚼。"""
    sit = _sit(b); hang = (-.45, .56, .70), (-.86, -.14, -.49), (.55, -1, -.25)      # 筷子悬在碗上，手在下巴的高度
    a = sit(-.020, (8, 0, 0), (12, -4, 2), L=_cup(b, .030, .885, .210), R=_tip(b, -.005, .970, .200, *hang)); bite = lambda *head: _eat(b, sit(-.016, (10, 0, 0), head, L=_cup(b, .035, .880, .215), R=a.R))
    chew = a.but(hips=(0, -.377, -.026), spine=(4, 0, 0), head=(3, 3, 6), L=_cup(b, .040, .850, .230), R=_tip(b, -.020, .930, .225, (-.27, .58, .77), (-.93, .06, -.37), (.6, -1, -.2)))
    side = sit(-.030, (0, -9, 0), (-2, -28, -10), L=_cup(b, .055, .815, .235), R=_rest(b, .020, .440))
    dish = sit(.012, (24, -10, 0), (14, 4, -2), L=_cup(b, .070, .835, .245), R=_far(b, .020, .775, .650)); on = a.but(head=(13, -3, -2), R=_tip(b, -.010, .992, .215, *hang))
    return Loop(10, [K(0, a), K(.28, a.add(R=(.004, -.010, .002))), K(.72, bite(8, 0, -2)), K(.95, bite(7, 0, -2)), K(1.40, chew), K(1.95, chew.add(head=(2, -3, -3))), K(2.25, a.but(head=(13, -4, -1))), K(2.52, a.but(head=(13, -4, -1)).add(R=(-.004, -.010, .004))), K(2.95, bite(8, -2, 3)), K(3.18, bite(7, -2, 3)), K(3.55, chew.but(head=(2, -8, 0)), go=True),
                     K(4.0, side), K(4.4, side.add(head=(6, 1, 0))), K(4.7, side.add(head=(-1, 0, 1))), K(5.1, side.add(head=(0, 2, 2))), K(5.5, dish.but(spine=(18, -8, 0), head=(12, 0, -2)).add(R=(.010, .060, -.060)), go=True), K(5.82, dish), K(6.0, dish.add(R=(0, -.004, 0))), K(6.2, dish.add(R=(0, .035, -.020)), go=True), K(6.75, on.add(R=(.010, .030, .020)), go=True), K(6.98, on), K(7.2, on),
                     K(7.6, bite(7, 2, -3)), K(7.85, bite(6, 2, -3)), K(8.3, chew.but(head=(1, 4, 7))), K(9.3, chew.but(head=(3, 0, 4)))], alive(.5), _during((1.3, 2.2), (3.4, 5.2), (8.1, 9.7), hz=2, head=(1.2, 0, .4)))


# 男生的碗平时放在桌上，左手扶着碗边；端起来的那几秒才在手里。换的那一刻碗正斜着、一边挨着桌面，两只碗对得上。
LIFT, DROP = (.50, 6.74), (2.52, 8.72)
@move("SitBowl", sex="m", who=WHO[1], held=[*(replace(BOWL, when=w) for w in zip(LIFT, DROP)), *(Held("white_rice", "desk", (-.100, 0, .345), (0, 15, 0), when=w) for w in ((0, LIFT[0]), (DROP[0], LIFT[1]), (DROP[1], 10.01))), STICKS, DISH(5.42, 7.3)],
      face=((0, "neutral"), (.8, "excited"), (2.5, "grin"), (4.7, "focus"), (5.9, "smile"), (7.0, "excited"), (8.7, "relief"), (9.8, "neutral")), **DINNER)
def sit_bowl_m(b):
    """埋头大口：抄起碗凑到嘴边一顿猛扒，往桌上一顿，扭头冲右手边的人咧嘴一笑；探过去夹一大块菜搁进碗里，又是一顿猛扒，再一顿，靠回来，手腕搭着桌沿舒坦地嚼。"""
    sit = _sit(b); hold = Arm("root", (.212, .765, .256), (.8, -1, -.3), (-.20, -.10, .97), (-.95, -.28, -.20), Grip(.30, .35, .41, .48, .25, .2, -.3))
    edge = _cup(b, .100, .728, .345, (-.26, 0, .97), (-.41, .91, 0), (.8, -1, -.3))      # 手垫在翘起来的那一边底下
    a = sit(-.010, (24, 0, 0), (17, -6, 0), (4, 0, 0), L=hold, R=_tip(b, -.085, .800, .345))
    gulp = sit(-.005, (29, 0, 0), (17, -2, -2), (4, 0, 0), L=_cup(b, .030, .893, .298, top=(-.05, 1, -.46)), R=_tip(b, -.010, .984, .262, (-.46, .82, .34), (-.72, -.18, -.67), (.2, -1, -.3)))
    rise = a.but(spine=(26, 0, 0), head=(17, -4, -1), L=_cup(b, .062, .820, .330, top=(-.10, 1, -.16)), R=_tip(b, -.050, .905, .315))
    side = sit(-.030, (12, 8, 0), (0, 26, 5), (-6, 0, 0), L=hold, R=_rest(b, .020, .400)); full = sit(-.028, (9, 0, 0), (-4, -7, -5), (-7, 0, 0), L=hold, R=_rest(b, .080, .390))
    dish = sit(.010, (32, -12, 0), (13, 4, 3), (8, 0, 0), L=hold, R=_far(b, 0, .775, .680)); on = a.but(R=_tip(b, -.092, .815, .350))
    shovel = lambda p, t: [K(t, p.but(L=edge)), K(t + .28, rise, go=True), K(t + .52, gulp), K(t + 1.60, gulp.add(head=(-2, 0, 0)))]
    slam = lambda p, t: [K(t - .20, p.but(L=edge.move(y=.120), R=p.R.move(.010, .040, -.015)), go=True), K(t, p.but(L=edge), "in"), K(t + .15, p)]
    return Loop(10, [K(0, a), K(.25, a.add(R=(0, -.008, 0))), *shovel(a, LIFT[0]), *slam(side.but(spine=(15, 4, 0), head=(6, 8, 2)), DROP[0]), K(3.0, side), K(3.6, side.add(head=(3, 2, -3))), K(4.3, side.add(head=(-1, -2, 0))),
                     K(4.9, dish.but(spine=(26, -8, 0), head=(12, 2, 2)).add(R=(.010, .060, -.060)), go=True), K(5.22, dish), K(5.42, dish.add(R=(0, -.004, 0))), K(5.62, dish.add(R=(0, .035, -.020)), go=True), K(6.1, on.add(R=(.010, .040, .020)), go=True), K(6.34, on), K(6.52, on.add(R=(0, -.006, 0))), *shovel(on, LIFT[1]),
                     *slam(full.but(spine=(14, 0, 0), head=(4, -3, 0)), DROP[1]), K(9.2, full), K(9.6, full.add(head=(2, 2, 2)))],
                alive(.5), _during((1.05, 2.1), (7.3, 8.3), hz=2.9, R=(0, .016, -.028), L=(0, .003, -.004), head=(2, 0, 0)), _during((2.8, 4.6), (9.0, 9.8), hz=2.2, head=(1.4, 0, .4)), pulse((2.56, 8.76), .22, head=(3, 0, 0), spine=(1.5, 0, 0)), lag=dict(arms=.02, grips=.04))


# ---------------------------------------------------------------- 捂住自己的嘴
# 两只手都从头上量，头怎么甩它们都跟着；右手贴着嘴，左手叠在外面。
@move("CoverMouth", who=WHO[0], act="cover_mouth", both=True, in_=.26, out_=.28, hit=(.38,), face=((0, "surprised"), (1.26, "plead"), (1.84, "shy")))
def cover_mouth(b):
    """话差点说漏了：两手啪地叠着扣到嘴上，肩膀耸起来，瞪圆了眼使劲摇头；两手往上一滑盖住脸，从右手指缝里偷看对方一眼，再慢慢放下来。"""
    s = b.stand; up = lambda x, y, z, k, fingers=(-.45, .85, .25): Arm("chest", (x, y, z), (.6, -1, -.4), fingers, (-.60, -.20, -.75), LOOSE, k)
    hush = s.but(spine=(5, 0, -.4), head=(6, 0, 3), R=Arm("head", (.074, -.004, .128), (.5, -1, .1), (-.94, .26, -.12), (-.10, -.32, -.95), Grip(.06, .10, .17, .25, .40, .8, -.8), 12), L=Arm("head", (.076, -.040, .146), (.35, -1, .1), (-.90, .42, -.12), (.02, -.35, -.94), Grip(.14, .17, .22, .28, .45, .9, -.8), 14))
    peek = s.but(spine=(8, 3, -.4), head=(10, 4, 7), R=Arm("head", (.012, -.052, .128), (.9, -1, -.2), (-.02, 1, -.12), (-.02, -.08, -1), Grip(.03, .05, .30, .42, .45, .8, 2), 12), L=Arm("head", (.106, -.014, .160), (.55, -1, -.2), (-.97, .16, -.10), (.02, -.40, -.92), Grip(.14, .17, .22, .28, .45, .9, -.8), 13))
    return Keys(K(0, s), K(.12, s.but(spine=(-3, -2, -1), head=(-4, -1, 2), R=up(.250, -.270, .130, 4, (-.20, .10, .95)), L=up(.244, -.300, .135, 4, (-.20, 0, .95))), go=True), K(.23, s.but(spine=(0, 0, -.6), head=(-2, 0, 2), R=up(.112, -.030, .225, 9, (-.62, .70, .35)), L=up(.108, -.070, .235, 10, (-.60, .74, .30))), go=True), K(.37, hush.add(spine=(3, 0, 0), head=(4, 0, 0), shrug=3)), K(.47, hush), K(1.17, hush), K(1.32, hush.but(R=Arm("head", (.078, -.030, .142), (.8, -1, -.15), (-.60, .80, -.02), (.02, -.14, -1), Grip(.10, .12, .24, .32, .32, .4, .6), 12), L=peek.L), go=True), K(1.44, peek), K(1.98, peek.add(head=(-2, -2, 1))),
                K(2.26, s.but(spine=(4, 1, -.6), head=(5, 2, 4), R=up(.196, -.190, .165, 4, (-.30, .10, .95)), L=up(.078, -.105, .200, 7, (-.72, .55, .42))), go=True), K(2.46, s.but(spine=(2, 1, -.4), head=(3, 1, 2), R=s.R, L=up(.186, -.235, .165, 3, (-.30, .10, .95))), go=True), K(2.72, s), K(2.90, s), lag=dict(arms=.02, grips=.03), layers=[_during((.46, 1.30), hz=2.9, fade=.2, head=(0, 20, -3), spine=(0, 5, 0))])
