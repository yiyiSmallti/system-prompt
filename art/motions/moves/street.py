"""站着干活的人：发传单的、吆喝的、拍照的、柜台后面的、打饭的、打街机的、讲课的。循环，立直了站，重心和朝向跟着手上的活走；女生男生各有各的样子。
手里的东西先摆到想要的地方，再倒推手在哪（put），所以改姿势改的是东西的位置和朝向。"""
from k import *

GIRL, BOY = "crowd_girl_b", "crowd_boy_a"


def put(b, h, on, at, front, top, elbow, grip=None, shrug=0):
    """拿着 h 的那只手：东西的原点放在 at，正面朝 front、上头朝 top（照 on 的坐标，x 朝这只手那边）。东西不跟着人放大，离手腕那一截按常见的身材缩一点。"""
    left = h.hand == "L"; f = lambda v: V(-v[0], v[1], v[2]) if left else V(*v); out = -X if left else X; r = lambda v: tuple(round(float(x), 4) for x in f(v))
    axes = mul(look(f(front), f(top)), inv(euler(*h.turn))); q = mul(axes, inv(look(-Y, out))); hand = turn(axes, V(*h.spot(b.sex))) + turn(q, out * .085 - Y * .012)
    return Arm(on, r(f(at) - hand / (1.02 if b.f else 1.07)), elbow, r(turn(q, out)), r(turn(q, -Y)), grip or b.grip(h.id), shrug)


# ---------------------------------------------------------------- 社团招新发传单
STACK, DEEP = Take("flyer_stack"), dict(at=(-.0345, .0125, .0245), boy=(-.0380, .0287, .0317)); FLY = Take("flyer", **DEEP)      # 比目录里捏深一厘米多，指肚压在纸上，纸不是粘在指尖
FLYERS = dict(pose="flyers", held=[STACK, Take("flyer", **DEEP, when=(0, 2.95)), Take("flyer", **DEEP, when=(4.95, 12.01))])      # 2.95 递出去了，4.95 又抽一张
EDGE, PLUCK = Grip(.40, .46, .54, .62, .20, .55, -.50), Grip(.38, .64, .73, .80, .22, .60, -.50)      # 捏着一张；从那沓里往外抽：食指拇指捏住，其余三根蜷进去
def fly(b, at, front, top, elbow=(.45, -1, -.5), shrug=0, grip=EDGE): return put(b, FLY, "chest", at, front, top, elbow, grip, shrug)
def pile(b, at, front, top=(.06, 1, -.22), elbow=(.7, -1, -.7)): return put(b, STACK, "chest", at, front, top, elbow)
def pluck(b, a, b_): return [fly(b, at, (-.66, .11, .74), top, (1.4, -.35, -.5), grip=PLUCK) for at, top in ((a, (-.72, .17, -.66)), (b_, (-.69, .29, -.65)))]      # 插在那沓里面露出一截，捏住、抽出来：和那沓一个面才不会穿进去，肘往外撑，小臂横过身前

# 举在脸旁边轻轻晃；右边来人了，跨一步欠身递过去；退回来挥挥手，再抽一张；往左边递，没人接，传单垂下来，眼睛跟着人家走远，收回来接着招。
@move("Flyers", who=GIRL, **FLYERS, face=((0, "smile"), (1.6, "grin"), (3.1, "happy"), (4.6, "smile"), (5.7, "grin"), (7.5, "concerned"), (9.1, "smile")))
def flyers(b):
    s = b.stand; L = pile(b, (.060, -.255, .190), (.9, .15, 1)); (p0, p1) = pluck(b, (.020, -.130, .222), (.135, -.095, .255))
    a = s.but(hips=(-.008, -.0065, -.004), pelvis=(3, 5, 1.6), spine=(0, 4, -1.6), head=(-1, 9, 5), l=Leg(.044, .036, 5, 0, -.02), r=Leg(.058, -.052, 27, 0, .02), L=L, R=fly(b, (.222, -.052, .180), (.10, .10, 1), (.16, 1, -.10)))
    off = s.but(hips=(-.004, -.0075, .080), pelvis=(8, 12, 0), spine=(17, 20, 0), head=(-1, 18, 7), l=Leg(.044, .036, 5, 10, -.04), r=Leg(.066, .165, 14, 0, .02), L=L, R=fly(b, (.225, -.135, .275), (-.10, .22, 1), (.10, 1, -.20)))
    thx, wave1, wave2 = [a.but(pelvis=(4, 4, 1), spine=(5, 8, 0), head=(7, 10, -5), R=Arm("chest", (x, y, .165), (.4, -1, -.4), (f, 1, .20), (-.45, -.1, .9), Grip(.08, .12, .18, .25, .16, .30, -.50), 2)) for x, y, f in ((.225, -.020, .16), (.247, -.024, .46), (.211, -.016, -.12))]
    draw, pull = a.but(spine=(4, 0, -1), head=(11, -8, 3), R=p0), a.but(spine=(4, 8, -1), head=(11, -8, 3), R=p1)
    left = s.but(hips=(.024, -.007, -.006), pelvis=(6, -20, 0), spine=(9, -34, 0), head=(-2, -36, -5), l=Leg(.098, .036, 40, 0, .10), r=Leg(.058, -.052, 4, 6, -.02), L=pile(b, (.150, -.270, .160), (1, .15, .32), (-.08, .97, .24)), R=fly(b, (.010, -.040, .375), (.10, .20, 1), (.10, 1, -.20), (.5, -1, -.2)))
    miss = left.but(hips=(.004, -.0065, -.004), pelvis=(1, -10, 0), spine=(5, -12, 0), head=(6, -48, 6), L=pile(b, (.085, -.262, .185), (.9, .15, .8)), R=fly(b, (.205, -.262, .200), (.05, -.46, .88), (.32, .85, .42), (.4, -1, -.6), -3))
    return Loop(12, [K(0, a), K(1.1, a.add(head=(0, 4, 1))), K(1.5, step(a, off, "r", R=way(a.R, off.R, .45, (.15, .8, .6), a.R.grip)), go=True), K(1.95, off), K(2.75, off.add(spine=(2, 1, 0), head=(3, 0, 1), R=(0, .004, .016))),
                     K(3.15, step(off, thx, "r"), go=True), K(3.55, wave1), *[K(3.80 + .24 * i, (wave2, wave1)[i % 2], go=True) for i in range(3)], K(4.5, thx), K(4.95, draw), K(5.05, draw), K(5.35, pull), K(5.7, step(pull, left, "l", R=way(pull.R, left.R, .5, (-.1, .7, .7), pull.R.grip)), go=True), K(6.15, left),
                     K(7.2, left.add(spine=(1, -2, 0), head=(1, -4, -1), R=(0, .004, .012))), K(7.8, miss), K(8.5, miss.add(head=(1, -4, 0))), K(8.95, step(miss, a, "l", R=fly(b, (.250, -.150, .190), (.20, .10, 1), (.12, 1, -.05), (.5, -1, -.4))), go=True), K(9.6, a)], alive(.8), pulse((.35, .75, 10.6, 11), .3, R=(.010, .012, .004)))

# 举得老高招人；跨一大步递出去；立起一只手掌道谢；又抽一张，转到左边干脆把整沓送上去让人自己拿，没人理，叹口气，拿传单给自己扇扇风，再举起来。
@move("Flyers", sex="m", who=BOY, **FLYERS, face=((0, "grin"), (3.1, "happy"), (4.6, "smile"), (5.7, "grin"), (7.4, "sigh"), (9.3, "smile"), (10.4, "grin")))
def flyers_m(b):
    s = b.stand; L = pile(b, (.084, -.214, .177), (.8, .1, 1), (.1, 1, -.12)); (p0, p1) = pluck(b, (0, -.092, .212), (.120, -.060, .250))
    a = s.but(hips=(-.010, -.0055, .010), pelvis=(0, -4, 1.4), spine=(2, -6, -3), head=(-3, 4, 4), l=Leg(.100, -.020, 16, 0, .08), r=Leg(.125, .060, 26, 0, .16), L=L, R=fly(b, (.300, .125, .150), (.10, -.02, 1), (.27, 1, 0), (.8, -.8, -.1), 3))
    off = s.but(hips=(-.006, -.0095, .090), pelvis=(9, 12, 0), spine=(21, 20, 0), head=(-2, 16, 6), l=Leg(.100, -.020, 16, 12, .06), r=Leg(.125, .172, 24, 0, .14), L=L, R=fly(b, (.225, -.150, .310), (-.10, .22, 1), (.10, 1, -.20)))
    thx = a.but(spine=(9, -2, 0), head=(12, 2, -4), R=Arm("chest", (.050, -.035, .270), (.8, -1, -.1), (-.12, 1, .10), (-1, -.05, .25), Grip(.04, .05, .06, .08, .25, .55, -.6), 2))
    draw, pull = a.but(spine=(7, -2, -1), head=(13, -10, 2), R=p0), a.but(spine=(7, 6, -1), head=(13, -10, 2), R=p1)
    left = s.but(hips=(.044, -.010, .018), pelvis=(6, -18, 0), spine=(12, -32, 0), head=(-2, -38, -4), l=Leg(.130, .060, 44, 0, .20), r=Leg(.125, .060, 0, 8, .06), L=pile(b, (.095, -.065, .355), (.50, .18, 1), (.03, 1, -.20), (.7, -1, -.4)), R=fly(b, (.245, -.170, .150), (.30, .05, 1), (.25, 1, .05), (.5, -1, -.6)))
    fan, out = [a.but(spine=(-1, -10, -1), head=(-9, -14, -6), R=fly(b, (x, .045, .165), front, top, (.5, -1, .1))) for x, front, top in ((.255, (.78, .09, .61), (-.32, .91, .27)), (.235, (.63, .44, .63), (-.31, .90, -.31)))]
    return Loop(12, [K(0, a), K(1.1, a.add(head=(0, 4, 1))), K(1.5, step(a, off, "r", R=way(a.R, off.R, .45, (.2, 1, .3), a.R.grip)), go=True), K(1.95, off), K(2.75, off.add(spine=(2, 1, 0), head=(3, 0, 1), R=(0, .004, .016))),
                     K(3.15, step(off, thx, "r"), go=True), K(3.6, thx), K(4.3, thx.add(head=(-2, 0, 1))), K(4.9, draw), K(5.02, draw), K(5.35, pull), K(5.7, step(pull, left, "l", R=way(pull.R, left.R, .5, (-.1, .7, .7), pull.R.grip)), go=True), K(6.15, left),
                     K(7, left.add(spine=(1, -2, 0), head=(1, -4, -1), L=(0, .004, .014))), K(7.5, step(left, fan, "l", L=pile(b, (.090, -.150, .270), (.45, .15, 1), (.05, 1, -.18))), go=True), K(8, fan), *[K(8.22 + .22 * i, (out, fan)[i % 2], go=True) for i in range(5)], K(9.35, fan), K(10, a)], alive(.8), pulse((.35, .75, 10.8, 11.2), .3, R=(.012, .014, .004)))


# ---------------------------------------------------------------- 摆摊吆喝
MEGA = Take("megaphone")
WAIST = Arm("hips", (.165, .110, .010), (1, .1, -.5), (-.55, -.35, .75), (-1, -.1, -.5), Grip(.25, .30, .36, .42, .1, .1, -.4))      # 叉腰
def mouth(b, yaw, up, elbow=(.45, -1, -.1)):
    """喇叭后盖对着嘴，离三厘米；喇叭口往她右边偏 yaw 度、往上抬 up 度，脸露得出来。"""
    a, u = math.radians(yaw), math.radians(up); f = V(math.sin(a) * math.cos(u), math.sin(u), math.cos(a) * math.cos(u)); t = unit(flat(Y, f))
    return put(b, MEGA, "head", tuple(V(.004, .008, .096) + f * .125 - t * .085), tuple(f), tuple(t), elbow)

# 叉着腰喊两声；左手往摊子上一引，再喊两声；喊累了，放下喇叭拍拍胸口；食指点着下巴，看看人都上哪去了；吸一口气又举起来。
@move("Hawk", who=GIRL, pose="hawk", held=[MEGA], face=((0, "excited"), (4.5, "relief"), (6.6, "think"), (8.4, "excited")))
def hawk(b):
    s = b.stand; home, out = dict(l=Leg(.050, -.022, 12, 0, .02), r=Leg(.062, .060, 18, 5, -.04)), dict(l=Leg(.098, .030, 34, 0, .10), r=Leg(.062, .060, 18, 22, -.04))
    a = s.but(hips=(-.004, -.008, .004), pelvis=(0, 6, 1), spine=(-4, 14, 1), head=(-6, 20, 3), **home, R=mouth(b, 22, 10), L=WAIST)
    show = s.but(hips=(-.004, -.012, .014), pelvis=(2, 2, 0), spine=(1, 7, 0), head=(-4, 16, 4), **out, R=mouth(b, 24, 8), L=Arm("chest", (.310, -.120, .150), (.4, -1, -.4), (.88, .16, .45), (-.10, 1, .55), SHOW))
    low = s.but(hips=(-.010, -.0075, .004), pelvis=(2, 2, 1.4), spine=(4, -4, -1), head=(3, -10, -5), **home, R=put(b, MEGA, "chest", (.140, -.330, .170), (.35, -.45, 1), (.05, 1, .45), (.8, -1, -.6)), L=Arm("chest", (.012, -.105, .138), (.9, -1, -.1), (-1, .34, .02), (-.05, -.05, -1), LOOSE))
    see = low.but(spine=(1, 4, 0), head=(0, 22, 6), l=Leg(.050, -.022, 12, 20, -.08), L=Arm("head", (.098, -.117, .106), (.7, -1, -.1), (-.50, .86, -.02), (-.55, -.25, -.80), Grip(.08, .56, .70, .78, .35, .5, -.40)))
    up = low.but(spine=(-2, 6, 0), head=(-8, 10, 2), R=put(b, MEGA, "chest", (.200, -.150, .230), (.55, .05, 1), (.1, 1, 0), (.6, -1, -.3)), L=Arm("chest", (.230, -.150, .130), (.9, -1, -.3), (-.35, .10, 1), (-.95, -.20, -.30), LOOSE))
    return Loop(10, [K(0, a), K(1.6, a.add(head=(1, 3, 1))), K(1.95, step(a, show, "l", L=way(b.pin(a, "L").L, show.L, .5, (.5, -.7, .6))), go=True), K(2.35, show), K(4.1, show.add(spine=(1, -2, 0), head=(0, -4, 1))),
                     K(4.6, step(show, low, "l"), go=True), K(5.1, low), K(6.3, low.add(spine=(2, 0, 0), head=(2, 2, -1))), K(6.9, see), K(8, see.add(head=(0, 6, 0))), K(8.6, up), K(9.2, a)],
                alive(.8), pulse((.55, 1.1, 2.75, 3.3), .4, head=(-4, 0, 0), spine=(-2, 0, 0), shrug=2), pulse((2.75, 3.3), .4, L=(.012, .020, 0)), pulse((5.45, 5.85), .22, L=(0, 0, .022)), pulse((7.35, 7.65), .2, gripL=(.11, 0, 0, 0, 0, 0, 0)))

# 一只胳膊举过头顶挥着喊；往旁边摊子上一摊手；喊完胳膊一垂，喇叭口朝下拎在腿边，叉着腰看一圈，拿喇叭磕两下大腿，扯松领带透口气，歇够了接着来。
@move("Hawk", sex="m", who=BOY, pose="hawk", held=[MEGA], face=((0, "excited"), (4.6, "relief"), (5.6, "grin"), (9.2, "excited")))
def hawk_m(b):
    s = b.stand; home, out = dict(l=Leg(.110, -.030, 20, 0, .10), r=Leg(.105, .070, 26, 0, .13)), dict(l=Leg(.150, .030, 40, 0, .20), r=Leg(.105, .070, 26, 4, .10)); horn = mouth(b, 32, 6, (.3, -1, .2))
    a, sway = [s.but(hips=(0, -.0055, .008), pelvis=(-1, 8, 0), spine=(0, 14, -1), head=(-6, 20, 3), **home, R=horn, L=Arm("chest", at, (1, -.2, -.1), f, (-.20, -.1, 1), SHOW, 9)) for at, f in (((.286, .334, .060), (.08, 1, .02)), ((.336, .312, .060), (.46, 1, .02)))]
    show = s.but(hips=(-.010, -.0045, .012), pelvis=(2, 0, 0), spine=(4, 8, 0), head=(-3, 16, 4), **out, R=horn, L=Arm("chest", (.385, -.060, .040), (.3, -1, -.6), (.97, .22, .05), (-.15, 1, .45), SHOW))
    rest = s.but(hips=(-.004, -.0055, .010), pelvis=(-1, -8, 1.4), spine=(2, -12, -1), head=(-3, -20, -4), **home, R=put(b, MEGA, "hips", (.285, -.130, .075), (.12, -.90, .42), (.05, .42, .90), (.6, 0, -1)), L=WAIST.but(at=(.150, .100, -.005)))
    see = rest.but(spine=(4, -2, 0), head=(-2, 18, 5), L=Arm("chest", (.060, -.030, .165), (.9, -1, -.1), (-.80, .58, .12), (-.35, -.35, -.87), Grip(.62, .68, .80, .86, .35, .8, -.5)))
    swing = put(b, MEGA, "chest", (.300, -.170, .235), (.30, .05, 1), (-.05, 1, -.05), (.8, -1, -.5)); side = Arm("chest", (.260, -.130, .140), (.9, -1, -.4), (-.35, .20, 1), (-.95, -.15, -.30), LOOSE)      # 喇叭放下去、举起来都从身子右前方绕；左手离了胯，从身子外侧抬到领口
    return Loop(10, [K(0, a), *[K(.35 + .3 * i, (sway, a)[i % 2], go=True) for i in range(4)], K(1.7, a.add(head=(1, 3, 1))), K(2.05, step(a, show, "l", L=way(a.L, show.L, .5, (.6, .8, .2))), go=True), K(2.45, show), K(4, show.add(spine=(1, -2, 0), head=(0, -4, 1))),
                     K(4.5, step(show, rest, "l", R=swing), go=True), K(5.05, rest), K(6.2, rest.add(spine=(1, 0, 0), head=(1, -4, -1))), K(6.5, rest.but(spine=(3, -8, 0), head=(-2, -4, 1), L=side), go=True), K(6.95, see), K(8.1, see.add(head=(-2, 4, -8))), K(8.6, a.but(spine=(-1, 4, 0), head=(-4, 8, 0), R=swing, L=Arm("chest", (.330, -.010, .170), (1, -.8, -.3), (.55, .80, .25), (-.35, -.05, .95), SHOW, 4)), go=True), K(9.25, a)],
                alive(.8), pulse((.55, 1.15, 2.85, 3.4), .4, head=(-4, 0, 0), spine=(-2, 0, 0), shrug=2), pulse((2.85, 3.4), .4, L=(.012, .020, 0)), pulse(5.7, .9, spine=(-1.5, 0, 0)), pulse((5.75, 6.05), .22, R=(-.022, 0, 0)), pulse((7.3, 7.65), .3, L=(-.010, -.016, .006)))


# ---------------------------------------------------------------- 拍照
CAM = Take("camera_dslr"); SHOTS = dict(pose="camera_stand", held=[CAM], hit=[1.2, 8.8])      # 两回按快门的时刻
CLICK = pulse(SHOTS["hit"], .2, gripR=(.14, 0, 0, 0, 0, 0, 0))
CUP = Grip(.32, .37, .43, .49, .10, .60, -.50)
def grab(b, on, at, front, top, R, L):
    """两只手端着相机：右手握机身，左手从左下兜住镜头，端到哪都是这一个拿法。R、L 是两只手的肘。"""
    q = look(V(*front), V(*top)); o = lambda *v: turn(q, V(*v)); r = lambda v: tuple(round(float(x), 4) for x in v * (-1, 1, 1))
    return dict(R=put(b, CAM, on, at, front, top, R), L=Arm(on, r(o(-.103, -.098, -.034) + at), L, r(o(.42, .52, .74)), r(o(.30, .80, -.52)), CUP))
def eye(b, up=0):
    """取景框贴着右眼，左眼露在外面；镜头往上抬 up 度。"""
    u = math.radians(up); f = V(0, math.sin(u), math.cos(u)); t = cross(f, X)
    return grab(b, "head", tuple(V(.043, .062, .092) + f * .042 + X * .056 - t * .038), tuple(f), tuple(t), (.2, -1, .3), (.25, -1, .1))
def cam(b, at, tilt, L=(.2, -1, -.2)): return grab(b, "chest", at, (0, -tilt, 1), (0, 1, tilt), (.5, -1, -.4), L)      # 端在胸前，屏幕朝自己

# 侧过身子端稳了拍一张；放下来看看屏幕，满意；抬头往左边找，迈一步，把相机竖起来，右手翻到上面，换个样子再来一张。
@move("CameraStand", who=GIRL, **SHOTS, face=((0, "focus"), (1.5, "smile"), (2.5, "happy"), (4.6, "neutral"), (7, "focus"), (9.2, "grin"), (10.6, "focus")))
def camera(b):
    s = b.stand; feet = dict(l=Leg(.075, .062, 4, 4, -.02), r=Leg(.066, -.040, 26)); mid = cam(b, (.072, -.010, .240), .1, (.3, -1, .1))
    a = s.but(hips=(-.010, -.0070, .010), pelvis=(3, 14, 1), spine=(5, 14, 0), head=(1, 12, 3), l=Leg(.075, .062, 4, 0, .02), r=Leg(.066, -.040, 26, 4, .02), **eye(b))
    scr = s.but(hips=(-.010, -.009, -.004), pelvis=(3, 8, -1), spine=(4, 4, 0), head=(15, 2, 6), **feet, **cam(b, (.080, -.120, .235), .34))
    seek = s.but(hips=(-.002, .026, .006), pelvis=(2, -6, -1), spine=(-1, -20, 0), head=(-7, -26, -4), l=Leg(.075, .062, 4, 24, -.04), r=Leg(.066, -.040, 26, 22), **cam(b, (.095, -.110, .220), .2))
    tall = s.but(hips=(.016, -.0085, .024), pelvis=(4, -10, -1), spine=(7, -14, -1), head=(2, -12, 3), l=Leg(.110, .070, 24, 0, .04), r=Leg(.066, -.040, 10, 5, -.02), R=put(b, CAM, "head", (.093, .107, .134), (0, 0, 1), (-.97, .24, 0), (1, .25, .1), shrug=5), L=Arm("head", (-.018, -.065, .098), (.4, -1, 0), (-.40, .64, .66), (-.30, .68, -.67), CUP))
    return Loop(12, [K(0, a), K(1.7, a.add(head=(1, 0, 0))), K(2.1, a.but(spine=(5, 10, 0), head=(7, 8, 4), **mid), go=True), K(2.6, scr), K(4.2, scr.add(head=(1, -3, 2))), K(4.9, seek), K(6.2, seek.add(head=(-1, -6, -1), spine=(0, -2, 0))), K(6.75, step(seek, tall, "l", **mid), go=True), K(7.4, tall),
                     K(9.6, tall.add(head=(1, 0, 0))), K(10.2, step(tall, a, "l", **mid), go=True), K(10.9, a)], alive(.5), CLICK, lag=dict(arms=.03))

# 站开了端着拍；放下来看屏幕；一只手拎着相机，另一只手搭在眉毛上往远处找；找着了，跨出去蹲低一截，从下往上来一张。
@move("CameraStand", sex="m", who=BOY, **SHOTS, face=((0, "focus"), (1.5, "smile"), (2.5, "grin"), (4.5, "neutral"), (7, "focus"), (9.2, "grin"), (10.6, "focus")))
def camera_m(b):
    s = b.stand; feet = dict(l=Leg(.125, .085, 18, 0, .12), r=Leg(.110, -.060, 34, 0, .16)); mid = cam(b, (.075, 0, .250), .1, (.3, -1, .1)); side = Arm("chest", (.270, -.030, .180), (.8, -1, -.1), (-.10, 1, .30), (-1, -.10, -.10), LOOSE)      # 手从身子外侧抬上去、放下来，不从脸前抹过
    a = s.but(hips=(-.006, -.0085, .012), pelvis=(2, 10, 0), spine=(6, 10, 0), head=(2, 8, 2), **feet, **eye(b))
    scr = s.but(hips=(-.010, -.0065, .004), pelvis=(0, 4, 1.4), spine=(7, 0, -1), head=(17, 4, -5), **feet, **cam(b, (.080, -.100, .250), .34))
    far = b.pin(s.but(hips=(-.010, -.0065, .004), pelvis=(0, -4, 1.4), spine=(3, -14, -1), head=(-4, -30, -3), **feet, R=put(b, CAM, "chest", (.150, -.225, .190), (-.25, -.75, .65), (0, .65, .75), (.7, -1, -.6)), L=Arm("head", (.150, .070, .130), (.8, -1, .5), (-.85, .45, .25), (-.10, -1, -.20), FLAT)), "L")
    low = s.but(hips=(0, -.100, .030), pelvis=(8, -8, 0), spine=(16, -10, 0), head=(4, -10, 3), l=Leg(.170, .150, 24, 0, .22), r=Leg(.110, -.060, 34, 14, .30), **eye(b, 6))
    return Loop(12, [K(0, a), K(1.7, a.add(head=(1, 0, 0))), K(2.1, a.but(head=(8, 6, 1), **mid), go=True), K(2.6, scr), K(3.9, scr.add(head=(1, 2, -1))), K(4.35, far.but(spine=(5, -8, -1), head=(6, -14, -4), L=side), go=True), K(4.85, far), K(6.2, far.add(head=(-1, -7, -1), spine=(0, -3, 0))), K(6.6, far.but(hips=(0, -.04, .01), spine=(6, -13, -1), L=side), go=True), K(7.05, step(far, low, "l", **mid), go=True), K(7.6, low),
                     K(9.6, low.add(head=(1, 0, 0))), K(10.2, step(low, a, "l", **mid), go=True), K(10.9, a)], alive(.5), CLICK, lag=dict(arms=.03))


# ---------------------------------------------------------------- 柜台后面修表
TW, WATCH = Take("tweezers"), Take("watch_open"); TINKER = dict(pose="tinker", on=("counter",), held=[TW, WATCH])
NIP, CRADLE = Grip(.42, .40, .52, .62, .42, .75, -.50), Grip(.15, .17, .21, .27, .95, .60, -.50)      # 食指中指拇指捏着镊子；手心托着表，拇指搭在表沿上
def nip(b, tip, d):
    """右手捏着镊子，尖点在地面坐标的 tip，从手指往尖的方向是 d。"""
    d = unit(V(*d)); side = unit(cross(d, V(.6, 0, 1))); return put(b, TW, "root", tuple(V(*tip) - d * .080), tuple(cross(side, d)), tuple(d), (1.1, -.6, -.2), NIP)
def watch(b, at, front, top, on="root", elbow=(.55, -1, -.1)): return put(b, WATCH, on, at, front, top, elbow, CRADLE)
def lay(x): return Arm("root", (x, .968, .278), (.9, -.6, -.6), (-.45, -.12, .88), (-.45, -.85, -.35), NIP)      # 捏着镊子的手搁在台面上
POKE = lambda *at: pulse(at, .35, R=(-.004, -.008, .002), head=(.8, 0, 0))      # 镊子往里探一下

# 俯在台面上，表托在左手心里，镊子从上头一下一下往里探；修累了直起腰，手背抹一把额头；先把表举到耳边，另一只手才放下来撑着台面，听一听，走起来了；接着修。
@move("Tinker", who=GIRL, **TINKER, face=((0, "focus"), (4.1, "sigh"), (6, "neutral"), (6.9, "happy"), (9.5, "focus")))
def tinker(b):
    s = b.stand; feet = dict(l=Leg(.060, .030, 10), r=Leg(.060, -.030, 18, 6, -.08))
    work = s.but(hips=(0, -.008, -.006), pelvis=(9, 0, 0), spine=(41, -3, 0), head=(14, -4, 7), l=Leg(.060, .030, 10), r=Leg(.060, -.030, 18, 6, -.04), L=watch(b, (.020, .982, .365), (.05, .95, -.32), (-.35, .30, 1)), R=nip(b, (-.012, .995, .366), (-.38, -.78, .45)))
    hold = watch(b, (.055, -.290, .235), (.05, 1, -.35), (-.55, .30, 1), "chest", (.7, -1, -.5)); wipe = lambda x: Arm("head", (x, .122, .116), (1, -.9, .1), (-.92, .25, .12), (0, -.12, 1), NIP, 2)
    a = s.but(hips=(-.004, -.0075, .020), pelvis=(2, 2, 1), spine=(-1, 6, 0), head=(-3, 6, -7), **feet, L=hold, R=wipe(.142))
    ear = s.but(hips=(-.004, -.0075, .030), pelvis=(3, -2, 1), spine=(5, -8, 0), head=(5, -4, -11), **feet, L=watch(b, (.122, .045, .022), (-1, 0, .12), (0, 1, -.25), "head", (.6, -1, .3)), R=lay(.190))
    side = lambda y, f: Arm("chest", (.245, y, .190), (.7, -1, -.3), f, (-1, -.1, -.1), NIP)
    return Loop(12, [K(0, work), K(3.4, work.add(head=(1, 0, 1))), K(3.85, a.but(spine=(12, 3, 0), head=(6, 2, 0), R=side(-.10, (-.3, .6, .9))), go=True), K(4.4, a), K(5.2, a.but(head=(-4, 5, -8), R=wipe(.112))), K(5.7, a.but(R=wipe(.128))),
                     K(6.1, a.but(spine=(1, 2, 0), head=(0, 4, -5), L=watch(b, (.120, -.120, .255), (-.55, .75, -.30), (-.25, .60, .75), "chest", (.8, -1, -.2)), R=wipe(.150)), go=True), K(6.5, ear.but(spine=(4, -4, 0), R=side(-.12, (-.2, .3, .95))), go=True), K(7, ear), K(8.7, ear.add(head=(1, -2, -1))),
                     K(9.3, work.but(hips=(0, -.010, .012), spine=(20, -6, 0), head=(12, -4, 0), L=hold.move(x=.060, y=.070)), go=True), K(10, work)], alive(.5), POKE(.6, 1.5, 2.5, 10.7, 11.4))

# 俯身修着；直起来往后一仰，手叉着后腰，脖子左右拧一拧；把表端到胸前凑近看看，行了；接着修下一处。
@move("Tinker", sex="m", who=BOY, **TINKER, face=((0, "focus"), (4.3, "relief"), (6.9, "think"), (8.7, "smile"), (10.1, "focus")))
def tinker_m(b):
    s = b.stand; feet = dict(l=Leg(.110, -.030, 20, 0, .10), r=Leg(.100, .040, 16, 0, .10))
    work = s.but(hips=(0, -.0085, -.012), pelvis=(10, 0, 0), spine=(42, 3, 0), head=(15, 5, -6), **feet, L=watch(b, (.028, .990, .368), (.05, .95, -.32), (-.35, .30, 1)), R=nip(b, (-.006, 1.003, .369), (-.38, -.78, .45)))
    back = s.but(hips=(.002, -.0080, .042), pelvis=(-6, 4, 0), spine=(1, 6, 0), head=(-15, 10, 9), **feet, L=watch(b, (.110, .922, .300), (.05, 1, -.10), (-.35, .10, 1), elbow=(.5, -.6, -.8)), R=Arm("hips", (.165, .085, -.095), (1, -.1, -.8), (-.75, -.62, -.25), (-.35, .15, -.93), NIP, 2))
    exam = s.but(hips=(0, -.0065, .020), pelvis=(2, -8, 0), spine=(7, -12, 0), head=(12, -10, -9), **feet, L=watch(b, (.085, -.060, .275), (.05, .90, -.42), (-.45, .35, 1), "chest", (.25, -1, -.3)), R=lay(.200))
    side = Arm("chest", (.290, -.250, .040), (.5, -.2, -1), (-.1, -.6, .8), (-1, -.1, -.1), NIP)      # 手从身子外侧绕到后腰，再从外侧绕回来
    return Loop(12, [K(0, work), K(3.5, work.add(head=(1, 0, -1))), K(4, back.but(spine=(18, 4, 0), head=(8, 6, 0), R=side), go=True), K(4.6, back), K(5.3, back.but(head=(-4, 0, 1))), K(6.2, back.but(head=(-7, -10, -9))),
                     K(6.75, exam.but(spine=(5, 0, 0), head=(6, -4, -4), L=exam.L.move(y=-.12), R=side), go=True), K(7.4, exam), K(9.3, exam.add(head=(-2, 1, 1))),
                     K(9.9, work.but(hips=(0, -.010, .010), spine=(24, 0, 0), head=(15, 0, -4), L=exam.L.move(y=-.10), R=side), go=True), K(10.5, work)], alive(.5), POKE(.6, 1.5, 2.6, 11.3))


# ---------------------------------------------------------------- 擦杯子
MUG, RAG = Take("mug_empty", "L", turn=(84, 90, 0)), Take("cloth_wipe", scale=.62); WIPE = dict(pose="wipe", held=[MUG, RAG])      # 目录里的杯子是右手拿的，照镜像翻过来把手会跑到手背那边，左手要再转半圈。布是一块硬板，缩到手掌大才不挡手
def mug(b, c, top, side, elbow, on="chest"):
    """左手捏着把手：杯身中心在 c，杯口朝 top，把手朝 side。"""
    t = unit(V(*top)); r = unit(flat(V(*side), t)); return put(b, MUG, on, tuple(V(*c) + r * .0685), tuple(cross(t, r)), tuple(t), elbow)
def rag(b, c, out, along, elbow):
    """右手掌心垫着叠好的布：布外面那层的中心贴着 c、朝 out，手指朝 along。"""
    n = unit(V(*out)); return put(b, RAG, "chest", tuple(V(*c) - n * .0147), tuple(flat(V(*along), n)), tuple(-n), elbow, Grip(.05, .05, .06, .07, .12, .35, -.55))

# 杯子斜着，布贴着杯身一下一下地擦；举到亮处转着看一眼，满意；杯子放倒，再擦擦杯底；搁回布上，抬头对客人笑一笑，点点头。
@move("WipeCup", who=GIRL, **WIPE, face=((0, "gentle"), (3.2, "think"), (4.8, "happy"), (6, "gentle"), (8.3, "smile"), (11.2, "gentle")))
def wipe(b):
    s = b.stand; l0, l1, r = Leg(.048, -.022, 14), Leg(.082, .020, 30), lambda yaw, heel, knee: Leg(.054, .060, yaw, heel, knee)
    roll, back = [s.but(hips=(-.008, -.0065, .006), pelvis=(3, 4, 1.2), spine=(5, 4, -.6), head=(14, -4, 6), l=l0, r=r(6, 4, -.06), L=mug(b, (.016, -.125, .235), (-.34, .90, -.30), side, (.45, -1, -.4)), R=rag(b, at, out, (-.72, .34, .30), (.75, -1, -.35))) for side, at, out in (((1, .30, .30), (.014, -.148, .262), (-.66, .10, -.74)), ((1, .30, -.25), (-.002, -.102, .274), (-.34, -.02, -.94)))]
    see, turned = [s.but(hips=(.008, -.0085, .008), pelvis=(2, -6, -1), spine=(-1, -10, .6), head=(-12, -26, nod), l=l1, r=r(-4, 14, -.10), L=mug(b, (.055, .115, .262), top, (.8, -.15, -.6), (.55, -1, .1), "head"), R=rag(b, (.205, -.335, .150), (-.95, .10, .20), (-.10, -.80, .60), (.6, -1, -.9))) for nod, top in ((6, (-.6, .15, -.8)), (-3, (-.8, -.15, -.55)))]
    foot, round_ = [s.but(hips=(.006, -.0085, .008), pelvis=(3, -4, -.6), spine=(5, -4, 0), head=(12, -8, -5), l=l1, r=r(4, 0, -.04), L=mug(b, (.018, -.092, .250), (.66, .50, -.46), (.40, -1, .10), (.45, -1, -.4)), R=rag(b, at, (-.66, .50, -.46), along, (1, -.7, -.3))) for at, along in (((.017, -.106, .274), (.2, .50, .85)), ((.017, -.127, .279), (0, .20, 1)))]
    guest = s.but(hips=(-.011, -.0075, .006), pelvis=(3, 10, 1.2), spine=(4, 10, -.6), head=(-1, 18, 8), l=l0, r=r(24, 0, 0), L=mug(b, (.005, -.120, .225), (.05, .96, -.28), (1, 0, .10), (.6, -1, -.4)), R=rag(b, (0, -.170, .225), (-.1, 1, 0), (-.6, 0, 1), (.7, -1, -.5)))
    up = step(roll, see, "l", L=mug(b, (.110, -.020, .270), (-.8, .4, -.5), (.6, .6, -.3), (.6, -1, 0))); tilt = guest.but(pelvis=(3, 7, 1.2), spine=(4, 6, -.6), head=(7, 6, 7), r=r(14, 5, -.05), L=mug(b, (0, -.090, .230), (-.6, .65, -.45), (.6, .7, 0), (.8, -.8, -.4)))
    return Loop(12, [K(0, roll), *[K(.45 + .45 * i, (back, roll)[i % 2]) for i in range(5)], K(2.7, roll), K(3.2, up, go=True), K(3.7, see), K(4.5, turned), K(5.2, turned.add(head=(4, 0, 0))), K(5.65, foot.but(spine=(3, -7, 0), head=(4, -14, -4), L=mug(b, (.090, 0, .270), (.20, .60, -.70), (.9, -.5, -.2), (.6, -1, 0)), R=rag(b, (.110, -.230, .250), (-.90, .30, -.10), (0, -.10, 1), (.8, -1, -.5))), go=True), K(6.1, foot), *[K(6.45 + .35 * i, (round_, foot)[i % 2]) for i in range(4)],
                     K(8.1, step(foot, guest, "l", L=mug(b, (.020, -.070, .245), (.40, .80, -.40), (.9, -.4, 0), (.55, -1, -.4)), R=rag(b, (.050, -.165, .240), (-.60, .75, -.20), (-.2, .1, 1), (.8, -1, -.4))), go=True), K(8.65, guest), K(10.7, guest.add(head=(0, 3, 1))), K(11.35, tilt, go=True)], alive(.8), pulse(9.4, .5, head=(5, 0, 0), spine=(1, 0, 0)))

# 杯子斜端着，布按进杯口里拧；叉着腰举得远远地看，看见一块印子；架起胳膊肘，布压在那一块上使劲蹭几下；擦亮了，端给客人看。
@move("WipeCup", sex="m", who=BOY, **WIPE, face=((0, "neutral"), (3.1, "think"), (5.4, "focus"), (7.9, "grin"), (11, "neutral")))
def wipe_m(b):
    s = b.stand; l, r0, r1 = lambda yaw, heel, knee: Leg(.110, .050, yaw, heel, knee), Leg(.105, -.030, 14, 0, .08), Leg(.145, -.050, 36, 0, .16)
    swab, back = [s.but(hips=(-.002, -.0065, .010), pelvis=(0, -4, 1), spine=(7, -4, -.6), head=(15, 2, -5), l=l(24, 0, .14), r=r0, L=mug(b, (.026, -.170, .245), (-.62, .74, -.25), side, (.45, -1, -.4)), R=rag(b, (.010, -.128, .230), out, (-.70, -.66, .28), (1, -.55, -.35))) for side, out in (((1, .60, .30), (-.55, .15, -.82)), ((1, .55, -.20), (-.15, -.20, -.97)))]
    see = s.but(hips=(-.004, -.0075, .008), pelvis=(-1, -6, 1), spine=(-1, -10, 0), head=(-19, -24, -4), l=l(24, 0, .14), r=r1, L=mug(b, (.050, .115, .300), (-.45, -.35, -.8), (.9, -.2, -.4), (.8, -.6, .2), "head"), R=Arm("hips", (.175, .105, -.005), (1, .1, -.5), (-.22, -.95, -.20), (.85, -.1, -.5), Grip(.03, .03, .035, .04, .10, .30, -.35)))
    rub = s.but(hips=(.004, -.0070, .012), pelvis=(2, 0, 0), spine=(8, 0, 0), head=(13, -2, 6), l=l(24, 0, .14), r=r1, L=mug(b, (.030, -.080, .265), (.30, .80, -.50), (.9, -.2, 0), (.4, -1, -.3)), R=rag(b, (-.014, -.045, .290), (-.35, -.75, -.55), (-.85, .10, .45), (1, .1, -.4)))
    show = s.but(hips=(0, -.0065, .010), pelvis=(1, 6, 0), spine=(3, 8, 0), head=(0, 14, -6), l=l(4, 4, .10), r=r0, L=mug(b, (.075, -.020, .290), (-.10, 1, -.15), (1, .1, -.1), (.5, -1, -.4)), R=rag(b, (.235, -.345, .130), (-.95, .10, .20), (-.10, -.85, .50), (.6, -1, -.9)))
    side = rag(b, (.255, -.240, .130), (-.6, .3, 0), (0, -.4, 1), (.9, -1, -.6))      # 手从胯外侧绕，不穿过身子
    return Loop(12, [K(0, swab), *[K(.4 + .4 * i, (back, swab)[i % 2]) for i in range(6)], K(2.95, step(swab, see, "r", L=mug(b, (.120, -.010, .290), (-.6, .4, -.7), (.8, .3, -.4), (.6, -1, 0)), R=side), go=True), K(3.5, see), K(5, see.add(head=(-1, -3, 9), L=(.012, .008, 0))), K(5.45, rub.but(hips=(0, -.0072, .010), spine=(5, -6, 0), head=(4, -12, 2), L=mug(b, (.110, -.020, .290), (-.5, .7, -.5), (.9, .3, -.3), (.6, -1, 0)), R=side), go=True), K(6, rub), K(7.6, rub.add(head=(1, 2, -3))),
                     K(8.1, step(rub, show, "r", R=rag(b, (.215, -.180, .220), (-.75, -.30, -.20), (-.3, -.2, 1), (1, -.6, -.6))), go=True), K(8.6, show), K(10.6, show.add(head=(1, 3, -1))), K(11.4, swab)], alive(.8), pulse((6.25, 6.6, 6.95, 7.3), .25, R=(-.030, .008, .010), spine=(.6, 0, 0)), pulse(9.2, .4, L=(0, .016, .014), head=(2, 0, 0)))


# ---------------------------------------------------------------- 食堂阿姨打饭
RICE, PADDLE = Held("white_rice", "L", (0, .004, .010), (-90, 180, 0)), Take("spatula", turn=(0, 0, 45))      # 目录里没写饭碗怎么拿：手掌托着碗底。锅铲的柄斜着穿过掌心、铲面和手掌一个方向，翻手腕就是翻铲子
def bowl(b, at, on="chest", front=(-.2, 0, 1), top=(0, 1, 0), elbow=(.5, -1, -.4)): return put(b, RICE, on, at, front, top, elbow, Grip(.16, .18, .20, .24, .25, .10, -.20))
def paddle(b, blade, d, up, elbow, on="chest"):
    """右手拿锅铲：铲面中心放在 blade，铲头朝 d，凹的一面朝 up。"""
    d = unit(V(*d)); return put(b, PADDLE, on, tuple(V(*blade) - d * .190), tuple(flat(V(*up), d)), tuple(d), elbow)

# 侧过身从右前方的饭桶里铲起冒尖一勺，手腕一翻扣进碗里，拍两下压实；碗往前一递，笑着点点头；收回来，举着锅铲看看下一位。
@move("Scoop", who=GIRL, pose="scoop", on=("counter",), held=[RICE, PADDLE], face=((0, "focus"), (3.9, "grin"), (4.7, "laugh"), (6.8, "smile"), (9.2, "focus")))
def scoop(b):
    s = b.stand; l, r = lambda heel=0, knee=0: Leg(.058, .024, 14, heel, knee), lambda heel=0, knee=0: Leg(.056, -.030, 18, heel, knee)
    near = bowl(b, (.085, -.235, .200), top=(-.05, 1, .10)); reach = s.but(hips=(.004, -.012, -.004), pelvis=(6, 10, 0), spine=(17, 16, 0), head=(17, 14, 5), l=l(), r=r(6, -.08), L=near)
    dip = reach.but(R=paddle(b, (.250, .975, .455), (-.45, -.60, .65), (.5, -.8, -.3), (.9, -.5, -.4), "root"))
    lift = reach.but(spine=(12, 14, 0), head=(15, 14, 3), R=paddle(b, (.340, 1.090, .420), (.60, .12, .79), (-.35, .92, .1), (.8, -.9, -.4), "root"))
    pat = s.but(hips=(0, -.009, .008), pelvis=(3, 0, 0), spine=(8, -2, 0), head=(15, -4, 5), l=l(), r=r(6, -.08), L=bowl(b, (.025, -.215, .250)), R=paddle(b, (.010, -.098, .285), (-.94, -.14, .22), (-.14, -.98, .1), (.8, -1, -.5)))
    give = s.but(hips=(0, -.008, .040), pelvis=(7, -5, 0), spine=(13, -9, 0), head=(-6, 2, -7), l=l(), r=r(8, -.04), L=bowl(b, (.085, 1.105, .520), "root", (0, 0, 1), elbow=(.3, -1, -.2)), R=paddle(b, (.310, .055, .220), (.15, 1, .20), (-.80, 0, .60), (.6, -1, -.3)))
    who = s.but(hips=(-.006, -.0085, .008), pelvis=(2, 6, 1), spine=(1, 8, 0), head=(-3, 16, 7), l=l(8, -.10), r=r(), L=bowl(b, (.080, -.205, .210)), R=paddle(b, (.205, .075, .185), (.10, 1, .30), (-.90, 0, .45), (.7, -1, -.3)))
    over = pat.but(spine=(8, 4, 0), head=(15, 2, 4), R=paddle(b, (.040, .010, .290), (-.35, .10, .90), (-.9, .30, -.3), (1, -.6, -.4)))      # 端到碗上头，正在翻
    return Loop(10, [K(0, dip), K(.5, dip.add(spine=(2, 0, 0), R=(-.030, -.016, .020))), K(.85, dip.but(spine=(15, 15, 0), R=paddle(b, (.215, .985, .480), (-.15, -.35, .92), (-1, .15, -.1), (.9, -.7, -.4), "root")), go=True), K(1.25, lift), K(1.6, lift), K(2.05, over, go=True), K(2.5, pat), K(3.7, pat), K(4.4, give), K(6.4, give.add(head=(0, -2, -1))), K(7.2, who), K(8.8, who.add(head=(0, 4, 1)))],
                alive(.8), pulse((2.9, 3.35), .24, R=(0, -.030, 0), head=(1, 0, 0)), pulse((5.1, 5.5), .3, head=(6, 0, 0), spine=(1.5, 0, 0)))


# ---------------------------------------------------------------- 打街机：台面高 .9，摇杆在左手边，按键在右手边，屏幕在身前半米、高 1.25
FISTED = Grip(1.05, 1.05, 1.05, 1, 1.3, .7, -.50)      # 攥实的拳头，拇指压在食指、中指外面
def stick(x, z, elbow): return Arm("root", (.125 + x, .990, .295 + z), elbow, (-.30, -.12, 1), (-.95, -.15, -.30), Grip(.78, .84, .88, .92, .45, .60, -.55))      # 四指握着杆头，拇指搭在上面
def keys(x, z, elbow, shrug=0): return tip(x, .932, z, (-.12, -.42, .90), (-.10, -.90, -.42), Grip(.24, .24, .34, .42, .32, .65, -.62), elbow, .165, shrug)      # 食指、中指、无名指并着搭在按键上，指尖弯下去刚好碰到
def play(*spans):
    """(从, 到, 隔多久)：食指、中指、无名指轮着敲，摇杆跟着左一下右一下。"""
    t = [a + i * gap for a, b, gap in spans for i in range(int((b - a) / gap))]
    return [pulse(t[k::3], .16, R=(0, -.004, 0), gripR=tuple(.26 * (j == k) for j in range(7))) for k in range(3)] + [pulse(t[k::8], .42, L=d) for k, d in ((0, (.022, 0, 0)), (3, (-.020, 0, .010)), (5, (0, 0, -.022)))]

# 盯着屏幕打；急了，踮起脚往前凑，按得飞快；整个人跟着摇杆往左拧；赢了，攥拳笑出来，肩膀一松，接着下一局。
@move("PlayArcade", who=GIRL, pose="play_arcade", on=("counter",), face=((0, "focus"), (2.9, "excited"), (4.9, "angry"), (6.9, "laugh"), (8.6, "grin"), (9.5, "focus")))
def arcade(b):
    s = b.stand; l, r = lambda yaw=12, heel=0, knee=0: Leg(.070, .040, yaw, heel, knee), lambda yaw, heel, knee=-.10: Leg(.062, -.040, yaw, heel, knee)
    a = s.but(hips=(-.016, -.0085, -.010), pelvis=(6, 10, .5), spine=(13, 14, -1), head=(9, -4, 5), l=l(), r=r(26, 5, -.02), L=stick(0, 0, (.15, -1, -.45)), R=keys(.140, .400, (1.4, -.25, -.5)))
    push = s.but(hips=(.012, .020, .078), pelvis=(7, -4, 0), spine=(33, -12, 0), head=(-4, -2, -6), l=l(12, 26, -.04), r=r(20, 34), L=stick(-.015, .040, (.15, -1, -.6)).but(shrug=3), R=keys(.150, .435, (1.4, .35, -.4), 10))
    twist = s.but(hips=(.046, -.013, .006), pelvis=(6, -10, -2), spine=(15, -24, -4), head=(7, -10, -8), l=l(6), r=r(8, 14, -.08), L=stick(.045, -.010, (.6, -1, -.5)), R=keys(.150, .410, (1.4, .3, -.4), 5))
    win = s.but(hips=(-.016, -.008, .016), pelvis=(0, 6, .5), spine=(-3, 12, 0), head=(-7, 4, 8), l=l(), r=r(20, 5, -.02), L=stick(0, -.01, (.3, -1, -.6)), R=Arm("chest", (.205, .060, .185), (.9, -1, -.2), (-.12, 1, .10), (-.55, .05, -.80), FISTED, 5))
    return Loop(10, [K(0, a), K(2.6, a.add(head=(1, 1, -2), spine=(2, 0, 0))), K(3.1, push), K(4.6, push.add(spine=(2, 0, 0), head=(-1, 0, 2))), K(5.1, twist), K(6.5, twist.add(spine=(1, -3, 0), head=(0, 2, -1))), K(7, win), K(7.9, win), K(8.5, win.but(spine=(4, 8, -1), head=(2, 4, 9), R=win.R.but(shrug=-3).move(y=-.05))), K(9.4, a)],
                alive(.6), *play((.2, 2.7, .24), (3.1, 6.6, .15), (9.5, 10, .24)), pulse((7.25, 7.6), .2, R=(0, .022, .010)))

# 斜着身子稳稳地打；抡起拳头往按键上连砸三下；赢了，挠着后脑勺仰头咧嘴笑，肩膀松下来。
@move("PlayArcade", sex="m", who=BOY, pose="play_arcade", on=("counter",), face=((0, "focus"), (2.8, "angry"), (5.6, "surprised"), (6.4, "grin"), (9.3, "focus")))
def arcade_m(b):
    s = b.stand; l, r = Leg(.120, .060, 20, 0, .10), lambda heel=0, knee=.12: Leg(.120, -.030, 26, heel, knee)
    a = s.but(hips=(.014, -.0085, -.008), pelvis=(5, -8, -.5), spine=(19, -14, 0), head=(9, 0, -8), l=l, r=r(), L=stick(.015, .010, (.5, -1, -.4)), R=keys(.155, .410, (1.3, -.2, -.4)))
    up = s.but(hips=(-.004, -.0090, .010), pelvis=(3, 10, 0), spine=(11, 24, 3), head=(8, 2, -8), l=l, r=r(10, .06), L=stick(0, .02, (.4, -1, -.4)), R=Arm("chest", (.262, .150, .090), (1, -.3, -.3), (-.30, .94, .15), (-.92, -.15, -.15), FISTED, 8))
    slam = up.but(hips=(0, -.0090, .016), pelvis=(6, 6, 0), spine=(25, -4, 5), head=(9, 0, -8), L=stick(0, .02, (.25, -1, -.5))); hit = lambda x, z, y, p=slam: p.but(R=b.pin(p.but(R=Arm("root", (x, y, z), (1.3, .3, -.4), (-.30, -.10, 1), (-1, -.05, -.25), FISTED)), "R").R)      # 照这一副自己的胸算，拳头才落得到按键上
    rest = s.but(hips=(-.006, -.0080, .012), pelvis=(0, 4, 0), spine=(1, 6, 0), head=(-7, 4, 9), l=l, r=r(), L=stick(.015, -.01, (.8, -1, -.6)), R=Arm("head", (.124, .008, -.056), (1, .25, .35), (-.72, .42, -.50), (-.45, 0, 1), Grip(.48, .50, .53, .57, .20, .5, -.80), 6))
    by = lambda p, **k: p.but(R=Arm("head", (.225, -.030, .060), (1, -.4, .1), (-.35, .92, -.10), (-.90, -.15, -.40), LOOSE, 3), **k)      # 手从耳朵外侧绕到脑后，再从外侧绕回来
    return Loop(10, [K(0, a), K(2.5, a.add(head=(1, 1, 2), spine=(1, 0, 0))), K(3, up), K(3.32, hit(.150, .355, .944)), K(3.72, up), K(4.04, hit(.138, .365, .938)), K(4.44, up), K(4.80, hit(.142, .360, .934, slam.add(spine=(3, 0, 0), head=(3, 0, 0)))), K(5.25, hit(.142, .360, .962, slam.add(spine=(5, 0, 0), head=(6, 0, 0)))),
                     K(5.75, by(a, spine=(6, 0, 0), head=(0, 4, 4)), go=True), K(6.3, rest), K(7.4, rest), K(8.5, rest.but(spine=(4, 4, 0), head=(-4, 0, 7), R=rest.R.but(shrug=0))), K(9, by(a, spine=(9, -4, 0), head=(2, 0, 0)), go=True), K(9.6, a)],
                alive(.6), *play((.2, 2.5, .24)))


# ---------------------------------------------------------------- 讲课
TEXT, CHALK = Take("book_open", turn=(2, 5, -38)), Take("chalk"); LESSON = dict(pose="lecture", held=[TEXT, CHALK])      # 课本在手掌上斜过来一点，四指从书脊底下斜着托，手腕不用往外拧
NIB, TAP = Grip(.40, .42, .52, .60, .42, .80, -.50), Grip(.36, .64, .74, .82, .40, .90, -.50)      # 捏着粉笔；点着书页时食指顺着粉笔，后三根蜷起来
def text(b, at, tilt, yaw=0):
    """左手托着翻开的课本，放在 at；tilt 是书面往天上躺多少度，yaw 是书头往她左边偏多少度。"""
    u, w = math.radians(tilt), math.radians(yaw); return put(b, TEXT, "chest", at, (-math.sin(w) * math.cos(u), math.sin(u), -math.cos(w) * math.cos(u)), (math.sin(w) * math.sin(u), math.cos(u), math.cos(w) * math.sin(u)), (.7, -1, -.4), Grip(.22, .26, .30, .36, .18, .30, -.50))
def chalk(b, end, d, top, elbow, grip=NIB):
    """右手捏着粉笔，写字那头在 end、朝 d；top 管手绕着粉笔转到哪边。"""
    d = unit(V(*d)); return put(b, CHALK, "chest", tuple(V(*end) - d * .030), tuple(flat(V(*top), d)), tuple(-d), elbow, grip)

# 一只脚退在后面，粉笔顺着书上那一行划过去；抬起头往前上半步，粉笔在肩膀旁边一点一点地讲，眼睛从右边看到左边；手心一摊问一句，歪着头等；听到答案，退回来捧着书，笑着点两下头。
@move("Lecture", who=GIRL, **LESSON, face=((0, "neutral"), (2.4, "grin"), (5.4, "surprised"), (6.3, "smile"), (8.4, "happy"), (10.8, "neutral")))
def lecture(b):
    s = b.stand; l, back, out = lambda heel=0, knee=0: Leg(.050, -.020, 14, heel, knee), Leg(.066, -.085, 28, 4, .02), Leg(.088, .040, 26)
    read = s.but(hips=(-.010, -.0065, -.034), pelvis=(2, 4, 1.4), spine=(3, -2, -.6), head=(14, -8, 4), l=l(), r=back, L=text(b, (.050, -.170, .235), 52), R=chalk(b, (.012, -.066, .250), (-.85, -.42, .30), (.10, -.80, .55), (1, -.8, -.3)))
    talk = s.but(hips=(.006, -.0068, .010), pelvis=(1, 8, -.8), spine=(1, 8, .4), head=(-2, 14, 5), l=l(6, -.05), r=out, L=text(b, (.085, -.205, .215), 60, 10), R=chalk(b, (.250, .100, .230), (-.1, .5, .85), (.17, -.84, .51), (.6, -1, -.4)))
    ask = s.but(hips=(.002, -.0068, .010), pelvis=(3, -2, 0), spine=(5, -4, 0), head=(1, -6, 9), l=l(), r=out, L=text(b, (.085, -.210, .210), 60, 10), R=Arm("chest", (.300, -.110, .150), (.2, -1, -.5), (.84, .34, .42), (-.42, .74, .54), NIB))
    nod = read.but(spine=(3, 6, -.6), head=(3, 4, 9), L=text(b, (.080, -.195, .205), 60, 10), R=Arm("chest", (.128, -.212, .190), (.7, -1, -.5), (-.50, .22, .84), (-.45, .82, -.35), Grip(.24, .28, .34, .40, .25, .35, -.50)))
    edge = nod.but(spine=(3, 2, -.6), head=(9, -1, 6), L=text(b, (.065, -.183, .220), 56, 5), R=Arm("chest", (.225, -.120, .185), (.8, -1, -.4), (-.15, .15, 1), (-1, 0, .10), NIB))      # 手从书底下绕过书边再搭上来
    return Loop(12, [K(0, read), K(1.7, read.add(head=(0, 6, -1), R=(.034, 0, 0))), K(2.2, step(read, talk, "r"), go=True), K(2.7, talk), K(3.8, talk.add(head=(0, 4, 0))), K(4.9, talk.but(spine=(1, 0, .4), head=(-2, -18, 3))), K(5.6, ask), K(7.8, ask.add(head=(-1, -3, 3))),
                     K(8.25, step(ask, nod, "r"), go=True), K(8.7, nod), K(10.4, nod.add(head=(-2, 5, 1))), K(10.85, edge, go=True), K(11.4, read)], alive(.8), pulse((3.1, 3.7, 4.4), .4, R=(0, -.030, .012), head=(2, 0, 0)), pulse((9, 9.5), .34, head=(8, 0, 0), spine=(1.5, 0, 0)))

# 粉笔在半空画着圈讲；一手叉腰看一眼书；往右边一让，请台下一位同学来答；听着，粉笔头点着书页连连点头。
@move("Lecture", sex="m", who=BOY, **LESSON, face=((0, "grin"), (2.6, "neutral"), (5, "smile"), (8.2, "happy"), (10.8, "grin")))
def lecture_m(b):
    s = b.stand; l, near, out = lambda yaw=22, heel=0, knee=.12: Leg(.110, .045, yaw, heel, knee), Leg(.108, -.030, 18, 0, .10), Leg(.140, .030, 34, 0, .16)
    draw = s.but(hips=(-.002, -.0058, .010), pelvis=(-1, 8, 0), spine=(2, 14, -1), head=(-4, 12, -5), l=l(), r=near, L=text(b, (.120, -.250, .190), 74, 12), R=chalk(b, (.255, .180, .270), (-.15, .55, .8), (.53, -.65, .55), (.8, -.8, -.3)))
    read = s.but(hips=(0, -.0058, .008), pelvis=(1, -4, 0), spine=(5, -8, 0), head=(14, -10, -5), l=l(), r=near, L=text(b, (.060, -.170, .245), 55, 6), R=Arm("hips", (.185, .115, -.030), (1, .05, -.50), (-.60, -.45, .66), (-.60, -.35, -.70), Grip(.62, .68, .74, .80, .5, .8, -.5), 2))
    ask = s.but(hips=(.010, -.0065, .022), pelvis=(2, 6, 0), spine=(6, 14, -1), head=(-1, 16, 7), l=l(22, 5, .08), r=out, L=text(b, (.115, -.245, .195), 74, 12), R=Arm("chest", (.320, -.085, .165), (.2, -1, -.4), (.88, .20, .42), (-.45, .65, .62), NIB, 2))
    nod = s.but(hips=(0, -.0058, .008), pelvis=(0, 0, 0), spine=(4, 2, 0), head=(2, 4, -6), l=l(), r=near, L=text(b, (.075, -.200, .215), 66, 8), R=chalk(b, (.060, -.120, .256), (-.60, -.60, .50), (.45, -.80, .10), (.7, -1, -.3), TAP))
    side = Arm("chest", (.275, -.200, .130), (1, -1, -.5), (-.1, -.3, 1), (-.9, -.3, .1), NIB); over = Arm("chest", (.245, -.080, .210), (.5, -1, -.4), (.20, .10, 1), (-1, -.1, .2), NIB)      # 手从腰上放下来、再抬起来；手心翻过去搭到书上
    return Loop(12, [K(0, draw), *[K(.3 * i, draw.add(R=(.045 * math.sin(i * math.pi / 3), .035 * math.cos(i * math.pi / 3) - .035, 0)), go=True) for i in range(1, 7)], K(2.2, draw.add(head=(1, -10, 3), spine=(0, -6, 0))), K(2.75, read.but(spine=(4, 0, 0), head=(6, -4, -4), R=side), go=True), K(3.3, read), K(4.6, read.add(head=(0, 4, -1))),
                     K(5.05, step(read, ask, "r", R=side), go=True), K(5.6, ask), K(7.6, ask.add(head=(1, 2, 2))), K(8.1, step(ask, nod, "r", R=over), go=True), K(8.6, nod), K(10.7, nod.add(head=(-1, 3, -1)))], alive(.8),
                pulse((5.85,), .3, R=(0, .012, .030)), pulse((8.95, 9.35, 9.75), .3, R=(0, -.014, 0), head=(6, 0, 0)))
