"""主角的战斗：武器是手机，打法是拍照。普通高中生，动作不花哨，但出手快、站得住。"""
from k import *

HOLD_PHONE = Held("phone_player", "R", (-.050, -.018, .013), (0, 180, -60))
GRAB = Grip(.66, .70, .73, .77, .30, .05)          # 四指从机身侧边包过来，指肚搭在屏幕边上，镜头和取景框都露着
WHO = dict(f="player_female_battle", m="player_male_battle")


def hero(name, act="", held=(HOLD_PHONE,), **more):
    """男女各登记一份，预览用各自的战斗装。"""
    def deco(fn):
        for s in "fm": move(name, sex=s, who=WHO[s], act=act, held=held, **more)(fn)
        return fn
    return deco


def hands(p, **arms):
    """手按世界方向写（离两肩中间多远、朝哪），换算进这副姿势的胸口坐标，转身、前倾都不用自己折算。"""
    q = inv(angles(p.spine)); out = {}
    for n, (at, elbow, fingers, palm, grip, *up) in arms.items():
        s = -1 if n == "L" else 1
        v = lambda a: tuple(float(x) * (s if i == 0 else 1) for i, x in enumerate(turn(q, V(a[0] * s, a[1], a[2]))))
        out[n] = Arm("chest", v(at), v(elbow), v(fingers), v(palm), grip, *up)
    return p.but(**out)


def mid(a, b, u=.5, up=(0, 0), **arms):
    """两副姿势中间的一副，路过时用：up 左、右脚这时抬多高，arms 同 hands。"""
    m = lambda p, q: tuple(x + (y - x) * u for x, y in zip(p, q)); step = lambda p, q, y: Leg(*m((p.x, p.z, p.yaw, p.heel, p.knee, p.y), (q.x, q.z, q.yaw, q.heel, q.knee, q.y + y / u)))
    arm = lambda p, q: replace(p, at=m(p.at, q.at), elbow=m(p.elbow, q.elbow), fingers=m(p.fingers, q.fingers), palm=m(p.palm, q.palm), grip=Grip(*m(p.grip.row(), q.grip.row())), shrug=p.shrug + (q.shrug - p.shrug) * u)
    p = Pose(m(a.hips, b.hips), m(a.pelvis, b.pelvis), m(a.spine, b.spine), m(a.head, b.head), arm(a.L, b.L), arm(a.R, b.R), step(a.l, b.l, up[0]), step(a.r, b.r, up[1])); return hands(p, **arms)


# 右手的手指和掌心，镜头都对着敌人：手机竖着；男生的架势；胳膊递直了；收在脸旁蓄力；后坐掀起来；举高，手机接着胳膊那条斜线
AIM, UP, REACH, COCK, KICK, HIGH = ((-.72, .50, .25), (-.30, 0, -1)), ((-.62, .70, .35), (-.42, .08, -.90)), ((-.70, .50, .42), (-.47, .03, -.88)), ((-.80, .25, .52), (-.60, -.34, -.72)), ((-.80, .56, .22), (-.42, -.35, -.80)), ((-.45, .86, .22), (-.36, .05, -.93))
CLAW, SPLAY = Grip(.20, .30, .42, .52, .22, .3, .1), Grip(.12, .20, .30, .40, .15, .1, .35)      # 护在下巴前松松弯着的左手；甩出去张开的左手
def aim(x, y, z, elbow=(.8, -1, -.1), shrug=0, way=AIM): return ((x, y, z), elbow, *way, GRAB, shrug)
def guard(x, y, z, elbow=(.7, -1, -.1), shrug=0): return ((x, y, z), elbow, (-.48, .80, .28), (-.47, -.47, -.65), CLAW, shrug)
def trail(x, y, z, elbow=(.6, -.1, -.8), shrug=0): return ((x, y, z), elbow, (.62, -.62, -.48), (-.15, -.60, .75), SPLAY, shrug)      # 甩在身后，和手机拉成一条斜线
def stop(x, y, z, elbow=(.8, -1, 0), shrug=0): return ((x, y, z), elbow, (-.10, .85, .50), (-.15, -.45, .88), SPLAY, shrug)          # 掌心朝前推出去
def sweep(x, y, z, elbow=(.8, -.5, -.5)): return ((x, y, z), elbow, (.35, -.25, .90), (-.45, -.85, -.05), CLAW)                        # 左手从身前划到身后，或者划回来，路过


def ready(b):
    """架势，这一组和 battle_hero2 的动作都从这副起、回到这副。女生右脚在前，手机像剑一样递在前面；男生照立绘左脚在前、扎得更低，手机端到胸口高。左手都护在下巴前。"""
    if b.f: return hands(Pose(hips=(.012, -.140, -.020), pelvis=(9, -48, 4), spine=(16, -40, 8), head=(4, -5, -4), r=Leg(.190, .240, 10, 0, -.02), l=Leg(.250, -.215, 24, 10, .12)), R=aim(.25, -.02, .34), L=guard(.095, .005, .22))
    return hands(Pose(hips=(-.045, -.190, -.030), pelvis=(12, 26, -1), spine=(24, 12, -2), head=(5, -2, 3), l=Leg(.270, .290, 4, 0, .10), r=Leg(.300, -.225, 52, 0, .85)), R=aim(.29, -.05, .30, (.7, -1, -.4), way=UP), L=guard(.085, -.005, .24))


@hero("Stance_hero", face="focus")
def stance(b):
    s = ready(b)
    return Loop(2.4, s, rock(2, 0, hips=(0, -.013, 0), pelvis=(.8, 0, 0), spine=(1.4, 0, 0), L=(0, .010, .004), R=(0, .008, 0)), rock(2, -.10, head=(-1, 0, 0), shrug=1.2), rock(1, 0, hips=(.010, 0, .012), spine=(0, 2, .8), head=(0, -1, -.5)))


# 一枪：重心坐到后腿，手机收到脸旁、左掌推出去，像拉开一张弓；弓步蹬出去，胳膊一直递到头，停住咔嚓一下；后坐把手机掀过头顶，压回来。
@hero("Battle_shot", act="battle_shot", upper=False, face=((0, "focus"), (.17, "angry"), (.68, "focus")), hit=[.32])
def shot(b):
    s = ready(b)
    if b.f:
        draw = hands(s.but(hips=(-.050, -.175, -.110), pelvis=(11, -34, -4), spine=(3, -6, -8), head=(3, -4, -7), r=s.r.but(z=.225, yaw=8, heel=-14), l=s.l.but(yaw=30, heel=0, knee=.22)), R=aim(.235, .085, .06, (1, -.45, -.5), 6, COCK), L=stop(.155, -.04, .38))
        out = hands(s.but(hips=(.045, -.195, .190), pelvis=(12, -70, 12), spine=(22, -64, 24), head=(1, -6, 4), r=Leg(.150, .480, 4, 0, -.03), l=Leg(.240, -.310, 46, 6, .45)), R=aim(.25, .06, .44, shrug=4, way=REACH), L=trail(.38, -.12, -.26))
        jolt = hands(out.but(hips=(.025, -.170, .125), pelvis=(14, -64, 5), spine=(4, -50, 7), head=(-3, -5, -2), l=out.l.but(knee=.35)), R=aim(.265, .27, .27, (.5, -1, .4), 8, KICK), L=trail(.36, -.07, -.21))
        up = (.02, .05)
    else:
        draw = hands(s.but(hips=(.025, -.195, -.120), pelvis=(6, 44, 4), spine=(6, 50, 8), head=(5, 1, 6), l=s.l.but(z=.275, yaw=2, heel=-10, knee=.08), r=s.r.but(yaw=56, knee=.95)), R=aim(.26, .07, 0, (1, -.10, -.6), 6, COCK), L=stop(.075, -.05, .39))
        out = hands(s.but(hips=(-.085, -.265, .150), pelvis=(18, -2, 3), spine=(30, -40, 13), head=(1, -3, 5), l=Leg(.320, .380, 10, 0, .14), r=Leg(.350, -.290, 50, 10, .65)), R=aim(.25, .06, .44, shrug=5, way=REACH), L=trail(.41, -.17, -.18, (.5, .2, -.8)))
        jolt = hands(out.but(hips=(-.080, -.230, .085), pelvis=(9, 2, 1), spine=(8, -28, 4), head=(-3, -2, 2)), R=aim(.24, .27, .27, (.5, -1, .4), 9, KICK), L=trail(.41, -.11, -.15, (.5, .2, -.8)))
        up = (.05, .02)
    hold = mid(jolt, out, .7)
    push = ((.25, -.17, .18), (.8, -.5, -.5), (.64, .12, .60), (-.35, -.58, .70), SPLAY)          # 左掌往外一拨，顺着甩到身后
    return Keys(K(0, s), K(.13, draw, "out"), K(.17, draw.add(hips=(0, -.004, -.004))), K(.23, mid(draw, out, .45, up, L=push), go=True), K(.30, out), K(.37, out.add(hips=(0, -.004, .006))),
                K(.46, jolt), K(.61, hold), K(.68, hold.add(hips=(0, -.004, 0))), K(.84, mid(hold, s, .55, up, L=sweep(.24, -.22, .12)), go=True), K(1.0, s), lag=dict(spine=.0, head=.02, arms=.015, grips=.02))


# 连拍：往左滑一步，左手托着肘端稳了拍；往右一闪，举高从上往下压一张；扎到最低，两手顶住正中最狠的一张，震得人往后一坐，手机掀过头顶，前脚尖翘起来，左手往旁边压住。
@hero("Battle_burst", act="battle_burst", upper=False, face=((0, "focus"), (.14, "angry"), (1.27, "focus")), hit=[.25, .61, .98])
def burst(b):
    s = ready(b)
    if b.f:
        one = s.but(hips=(-.205, -.200, -.02), pelvis=(9, -52, -3), spine=(15, -46, -14), head=(3, -5, 5), l=Leg(.375, -.130, 32, 0, .25), r=Leg(.080, .230, 14, 14))
        two = s.but(hips=(.195, -.095, .01), pelvis=(12, -44, 7), spine=(10, -34, 19), head=(5, -4, 7), l=Leg(.115, -.190, 34, 26, .06), r=Leg(.335, .100, 20, 0, .15))
        low = s.but(hips=(.030, -.225, .165), pelvis=(13, -68, 8), spine=(24, -44, 11), head=(1, -6, 2), l=Leg(.240, -.330, 46, 10, .45), r=Leg(.150, .480, 4, 0, -.03))
        back = low.but(hips=(.009, -.187, -.035), pelvis=(16, -62, -2), spine=(-17, -43, -10), head=(3, -2, -7), l=low.l.but(knee=.36), r=low.r.but(heel=-16))
    else:
        one = s.but(hips=(-.205, -.215, 0), pelvis=(12, 20, -4), spine=(20, -6, -14), head=(4, -2, 6), l=Leg(.375, .235, 8, 0, .20), r=Leg(.095, -.200, 46, 18, .55))
        two = s.but(hips=(.190, -.120, -.02), pelvis=(6, 14, 6), spine=(10, -14, 18), head=(5, -3, 7), l=Leg(.090, .190, 2, 26), r=Leg(.400, -.080, 46, 0, .70))
        low = s.but(hips=(-.050, -.330, .070), pelvis=(16, 8, 2), spine=(24, -22, 7), head=(1, -3, 4), l=Leg(.300, .370, 8, 0, .16), r=Leg(.290, -.330, 34, 34, .38))
        back = low.but(hips=(-.045, -.275, -.060), pelvis=(-2, 14, 0), spine=(-17, -12, -8), head=(3, 0, -5), l=low.l.but(heel=-15))
    prop = lambda x, y, z: ((x, y, z), (.6, -1, .1), (-.80, .30, .50), (-.25, .95, -.15), SOFT)
    one = hands(one, R=aim(.150, .02, .38), L=prop(-.075, -.175 if b.f else -.14, .21)); kick1 = hands(one.add(hips=(-.010, .015, -.030), pelvis=(-4, 4, 0), spine=(-11, 6, 2), head=(-4, 1, -2)), R=aim(.185, .155, .30, (.7, -1, 0), 6, KICK), L=prop(-.07, -.05, .22))
    two = hands(two, R=aim(.20, .335, .20, (.4, -.4, .9), 8, HIGH), L=trail(.36, -.17, -.10) if b.f else trail(.41, -.16, -.10, (.5, .2, -.8))); kick2 = hands(two.add(hips=(.005, .010, -.030), pelvis=(-3, 4, 0), spine=(-12, 8, -3), head=(-4, 2, -3)), R=aim(.235, .385, .08, (.65, -.7, .75), 9, KICK), L=trail(.37, -.08, -.10))
    low = hands(low, R=aim(.125, 0, .385, shrug=2), L=((.02 if b.f else -.02, -.085, .345), (.9, -1, -.1), (-.80, .35, .48), (-.30, .72, -.62), SOFT))
    back = hands(back, R=aim(.235, .33, .17, (.5, -.7, .6), 9, KICK), L=((.36, -.24, .08), (.7, -.3, -.7), (.70, -.35, .62), (-.15, -.95, -.35), SPLAY, 2)); hold = mid(back, low, .5, L=guard(.10, -.03, .24))
    sink = lambda p: p.add(hips=(0, -.004, .003))
    return Keys(K(0, s), K(.11, mid(s, one, .5, (.05, .03)), go=True), K(.21, one), K(.28, sink(one)), K(.37, kick1), K(.47, mid(kick1, two, .5, (.06, .04), L=((.21, -.20, .17), (.8, -.5, -.5), (.15, -.10, 1), (-1, -.15, .1), CLAW)), go=True), K(.57, two), K(.64, sink(two)), K(.74, kick2),
                K(.84, mid(kick2, low, .5, (.04, .06), L=sweep(.24, -.16, .20)), go=True), K(.94, low), K(1.02, sink(low)), K(1.15, back), K(1.29, hold), K(1.44, mid(hold, s, .55, (.04, .04)), go=True), K(1.6, s), lag=dict(spine=.0, head=.02, arms=.01, grips=.02))


# 踢：女生垫一步，侧着身子用前腿低低地踹对面的小腿，胯不转过去，裙子就不起来；男生后腿提膝，蹬直到腰高，人往后仰成一条斜线。左手甩开压住身子。
@hero("Battle_kick", act="battle_kick", upper=False, face=((0, "focus"), (.18, "angry"), (.56, "focus")), hit=[.32])
def kick(b):
    s = ready(b); open_, close = sweep(.25, -.19, .08), sweep(.22, -.20, .16)
    if b.f:
        load = hands(s.add(hips=(.020, -.030, .075), pelvis=(3, 0, 2), spine=(4, -4, 4)).but(l=s.l.but(x=.215, z=-.18, heel=20, knee=.05, y=.035)), R=aim(.235, -.05, .32), L=guard(.085, -.01, .23))
        knee = hands(s.but(hips=(0, -.085, .010), pelvis=(12, -60, -2), spine=(10, -46, 0), head=(4, -5, -1), l=Leg(.050, -.030, 44, 0, .25), r=Leg(.095, .270, -6, 18, 0, .15, (-.05, .30, 1))), R=aim(.225, 0, .33), L=open_)
        hit = hands(s.but(hips=(-.033, -.145, .027), pelvis=(8, -66, -10), spine=(-2, -52, -18), head=(-1, -8, -5), l=Leg(.050, -.030, 56, 0, .42), r=Leg(.130, .780, -28, -50, 0, .20, (-.6, .75, .3))), R=aim(.23, .025, .36, (.7, -1, -.2), 3), L=trail(.40, -.08, -.20))
        hop = mid(load, knee, .6).but(l=Leg(.075, -.065, 38, 8, .20, .035), r=Leg(.135, .265, 2, 10, 0, .10)); fold = hands(knee.but(pelvis=(11, -56, 0), spine=(11, -46, 3), r=Leg(.120, .320, 0, 6, 0, .10)), L=close)
        land = mid(fold, s, .55, L=guard(.12, -.08, .20)).add(hips=(.025, 0, .02)).but(l=Leg(.050, -.030, 50, 8, .28), r=s.r); after = K(.49, fold, go=True), K(.61, land, go=True), K(.73, mid(land, s, .5, (.055, 0)), go=True)
    else:
        load = hands(s.add(hips=(-.015, -.020, .080), pelvis=(2, -6, 0), spine=(4, -8, 0)).but(r=s.r.but(yaw=46, heel=20, knee=.60)), R=aim(.27, -.08, .28, (.7, -1, -.4), way=UP), L=guard(.085, -.01, .24))
        knee = hands(s.but(hips=(-.120, -.055, .120), pelvis=(-6, 2, -3), spine=(0, -14, -5), head=(5, -3, -1), l=s.l.but(yaw=24, knee=.20), r=Leg(.060, .330, 2, 6, .12, .42)), R=aim(.25, -.01, .34, (.7, -1, -.2), 3), L=open_)
        hit = hands(s.but(hips=(-.110, -.040, .165), pelvis=(-20, -40, -10), spine=(-20, -50, -17), head=(4, -8, -5), l=s.l.but(yaw=42, knee=.35), r=Leg(.030, 1.10, 0, -62, .15, .66)), R=aim(.25, .02, .35, (.7, -1, -.2), 4), L=trail(.41, -.10, -.24))
        hop = mid(load, knee, .5, (0, .06)); fold = hands(knee.but(spine=(6, -12, -3), r=Leg(.080, .300, 4, 6, .15, .34)), L=close); after = K(.51, fold, go=True), K(.68, mid(knee, s, .6, L=guard(.10, -.04, .23)).but(r=Leg(.200, -.050, 40, 16, .60, .09)), go=True)
    return Keys(K(0, s), K(.08, load), K(.14, hop, go=True), K(.20, knee, go=True), K(.29, hit), K(.37, hit.add(hips=(0, -.004, .004))), *after, K(.86, s.add(hips=(0, -.022, -.008), spine=(3, 0, 0))), K(1.1, s), lag=dict(spine=.0, head=.02, arms=.015, grips=.02))


# 放技能：重心坐到后腿，手机横着收到左胯边、左手压住，像要拔刀；往前跨开，一把举过头顶，左手甩到身后低处，从指尖到指尖拉成一条斜线，撑住半秒。
@hero("Battle_cast", act="battle_cast", upper=False, face=((0, "focus"), (.36, "angry"), (1.06, "focus")), hit=[.62])
def cast(b):
    s = ready(b)
    if b.f:
        coil = s.but(hips=(-.055, -.205, -.105), pelvis=(12, -60, -2), spine=(25, -76, -2), head=(4, -7, 4), l=s.l.but(yaw=30, heel=0, knee=.22), r=s.r.but(z=.265, yaw=6, heel=-10, knee=-.05))
        top = s.but(hips=(.030, -.125, .115), pelvis=(12, -58, 7), spine=(-6, -40, 10), head=(-6, -5, 3), l=Leg(.225, -.320, 42, 16, .24), r=Leg(.165, .420, 6, 0, -.02)); L, up = trail(.385, -.24, -.165), (.03, .06)
    else:
        coil = s.but(hips=(.020, -.225, -.100), pelvis=(12, 6, -1), spine=(28, -44, -6), head=(4, -5, 4), l=s.l.but(heel=-10))
        top = s.but(hips=(-.015, -.185, .060), pelvis=(4, 4, 4), spine=(-8, -22, 9), head=(-6, -4, 2), l=Leg(.370, .320, 14, 0, .18), r=Leg(.350, -.200, 50, 8, .60)); L, up = trail(.41, -.25, -.13), (.06, .03)
    coil = hands(coil, R=((-.17, -.28, .115), (.9, -.2, .5), (-.55, -.35, -.75), (-.15, -.90, .35), GRAB), L=((.215, -.25, .01), (.6, -.5, -1), (-.35, -.35, .85), (-.75, -.45, -.45), CLAW))
    top = hands(top, R=aim(.335 if b.f else .35, .35, .10, (.45, -.4, .85), 12, HIGH), L=L); held = top.add(hips=(0, -.012, -.010), spine=(-3, 2, 0), R=(0, -.012, -.010), L=(0, .015, 0))
    return Keys(K(0, s), K(.11, mid(s, coil, .5, R=((.08, -.16, .33), (.9, -.6, 0), (-.95, .05, -.10), (-.25, -.65, -.70), GRAB)), go=True), K(.22, coil), K(.33, coil.add(hips=(0, -.008, -.008), spine=(1.5, -2, 0))),
                K(.44, mid(coil, top, .5, up, R=aim(.09, .02, .38), L=trail(.33, -.28, -.02)), go=True), K(.55, top), K(.64, top.add(hips=(0, .006, .006), R=(0, .008, 0))), K(.75, held),
                K(1.02, held.add(hips=(0, -.006, 0), spine=(1.5, 0, 0), L=(0, -.010, 0))), K(1.26, mid(held, s, .55, up, R=aim(.27, .16, .30, (.5, -.7, .6)), L=sweep(.24, -.21, .13)), go=True), K(1.5, s), lag=dict(spine=.0, head=.03, arms=.015, grips=.03))


# 给道具：往下一沉，两手一齐往腰后探，像西部片里拔枪；右手把手机收进兜里，左手掏出来的是一罐饮料，一把举过头顶，仰着脸咧嘴笑。举完塞回腰后，手机再掏出来。
CAN = Held("energy_drink", "L", (-.045, -.003, .0345), (0, 0, -90), when=(.21, 1.22))
@hero("Battle_item", act="battle_item", upper=False, held=(replace(HOLD_PHONE, when=(0, .21)), CAN, replace(HOLD_PHONE, when=(1.22, 9))), face=((0, "focus"), (.36, "grin"), (1.14, "focus")), hit=[.66])
def item(b):
    s = ready(b); wrap = Grip(.35, .38, .41, .45, .21, .22)
    pocket = Arm("hips", (.170, .055, .010), (.3, 0, -1), (-.10, -1, .10), (-1, .05, .05), GRAB, 2); behind = Arm("hips", (.183, .050, -.100), (.8, .35, -1), (-.12, -1, .05), (-1, .05, .15), wrap, 2)
    lift = lambda x, y, z: ((x, y, z), (.8, .4, -.5), (.85, .50, .15), (-.10, -.05, 1), wrap, 14); out = lambda x, y, z, elbow=(.8, -.8, -.4): ((x, y, z), elbow, (.20, .25, 1), (-1, .05, .2), wrap, 3)
    if b.f:
        rest = Arm("hips", (.215, .105, .020), (1, .05, -.55), (-.30, -.60, .74), (-1, -.10, -.35), Grip(.10, .14, .20, .26, .05, -.1), 3)          # 右手叉腰，搭在大衣外面
        dig = s.but(hips=(-.030, -.190, -.035), pelvis=(12, -34, 1), spine=(27, 2, -11), head=(7, -13, -3), r=s.r.but(x=.10, yaw=14)); draw = dig.but(hips=(.005, -.130, .020), pelvis=(8, -38, 0), spine=(12, -30, -6), head=(0, -9, 2), l=Leg(.210, -.170, 26, 8, .14, .035))
        top = s.but(hips=(0, -.045, .035), pelvis=(14, -52, -3), spine=(-9, -29, 13), head=(-17, -20, 13), l=Leg(.170, -.120, 28, 0, .14), r=Leg(.100, .240, 16, 0, .02)); at = (.30, .385, .03)
    else:
        rest = Arm("hips", (.150, .004, .012), (1, .15, -.9), (-.10, -1, .20), (-1, 0, .05), FIST, 3)          # 右手就揣在兜里
        dig = s.but(hips=(-.030, -.220, -.045), pelvis=(14, 16, -1), spine=(31, 12, -12), head=(8, -14, -2)); draw = s.but(hips=(-.010, -.145, 0), pelvis=(8, 14, 0), spine=(12, -2, -6), head=(0, -9, 2), r=Leg(.270, -.180, 44, 8, .60, .035))
        top = s.but(hips=(-.015, -.060, .030), pelvis=(4, 8, -4), spine=(-10, 4, 14), head=(-20, -26, 14), l=s.l.but(yaw=14), r=Leg(.235, -.120, 36, 0, .25)); at = (.31, .37, .02)
    dig = dig.but(L=behind, R=pocket); draw = hands(draw, L=out(.34, -.12, .20)).but(R=rest); top = hands(top, L=lift(*at)).but(R=rest); held = top.add(hips=(0, -.010, 0))
    down = hands(draw.add(hips=(0, .025, 0), spine=(-4, 0, 3)), L=out(.36, -.12, .08, (.8, -.4, -.8))).but(R=rest); away = dig.add(hips=(0, .055, 0), spine=(-10, 0, 0))
    round_ = lambda p: mid(s, p, .5, (0, .03 if b.f else 0), L=sweep(.27, -.21, .09), R=((.28, -.20, .16), (1, -.3, -.6), (-.60, -.45, .40), (-.75, .05, -.65), GRAB))          # 两只手都从身子外面绕，不穿过胯
    return Keys(K(0, s), K(.10, round_(dig), go=True), K(.20, dig), K(.29, dig.add(hips=(0, -.008, -.004), spine=(1, 0, 0))), K(.42, draw, go=True), K(.55, top), K(.66, top.add(hips=(0, .008, 0), L=(0, .012, 0))), K(.77, held), K(.93, held.add(hips=(0, -.005, 0), spine=(1, 0, 0))),
                K(1.08, down, go=True), K(1.24, away), K(1.37, round_(away), go=True), K(1.5, s), lag=dict(spine=.0, head=.03, arms=.015, grips=.02))
