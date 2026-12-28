"""社团活动：画画、速写、拍照、打球、跑前拉伸、广播、下棋。画布在身前 .45，桌面照 k 的课桌。"""
from k import *

SIZE = dict(f=1.03, m=1.07)          # 道具不跟着人放大，离手腕那一截按常见的身材缩一点

def _put(b, held, pos, up, face, elbow, on="root", grip=None, shrug=0):   # 倒着摆手：道具原点在 pos、竖轴朝 up、正面朝 face（x 都朝她的右手边）
    z = unit(np.array(face, float)); y = unit(flat(np.array(up, float), z)); q = euler(*held.turn); A = np.array((cross(y, z), y, z)).T @ np.array([turn(q, e) for e in (X, Y, Z)]); f, p = A[:, 1], A[:, 2]
    w = np.array(pos, float) - (A @ np.array(held.spot(b.sex), float) + f * .085 + p * .012) / SIZE[b.sex]; out = lambda v: tuple(round(float(x), 4) for x in v * ((-1, 1, 1) if held.hand == "L" else (1, 1, 1)))
    return Arm(on, out(w), elbow, out(f), out(p), grip or b.grip(held.id), shrug)

def _rod(b, held, tip, along, roll, reach, elbow, **k):                    # 笔尖点在 tip、笔杆朝 along（从尖往尾），绕杆转 roll 度；reach 是握处到笔尖（画笔 .085、铅笔 .038）
    u = unit(np.array(along, float)); a = unit(cross(u, Y if abs(u[1]) < .9 else X)); r = math.radians(roll)
    return _put(b, held, np.array(tip, float) + u * reach / SIZE[b.sex], u, a * math.cos(r) + cross(u, a) * math.sin(r), elbow, **k)

def _feet(l, r, *steps):                                                   # 两只脚走自己的：steps 是 ("l", 从几秒, 到几秒, 挪到的 Leg[, 抬多高])，循环里挪出去的要挪回来
    def one(n, p, t):
        for w, a, b, q, *up in steps:
            if w != n or t <= a: continue
            u = min(1, (t - a) / (b - a)); s = EASE["io"](max(0, min(1, (u - .12) / .76))); m = lambda k: getattr(p, k) + (getattr(q, k) - getattr(p, k)) * s; h = (up or [.022])[0] * math.sin(math.pi * u) ** 1.6 if u < 1 else 0; p = Leg(m("x"), m("z"), m("yaw"), m("heel") + 420 * h, m("knee"), h)
        return p
    return lambda t, T: dict(l=one("l", l, t), r=one("r", r, t))


# 站在画架前：往画布上点两下、拖一笔，退半步立起笔来眯着眼比一比，手往腰上一叉、满意了；迈回来低头蘸颜料，接着画。
PALETTE, BRUSH = Take("palette"), Take("brush_paint")
@move("Paint", pose="paint", who="crowd_girl_b", face=((0, "focus"), (3.2, "smug"), (5.7, "smile"), (7.7, "neutral"), (10.3, "focus")), held=[PALETTE, BRUSH])
def paint(b):
    def pal(x, y, z, face=(.12, .76, .62), up=(.50, -.59, .63)): return _put(b, PALETTE, (x, y, z), up, face, (0, -1, -.4))        # (x, y, z) 是拇指穿过去的那个洞
    def dab(i, j, off, o=(-.07, 1.06, .24), n=unit(V(.10, .90, .40))): v = unit(flat(V(.86, -.28, .42), n)); return _rod(b, BRUSH, V(*o) + (cross(v, n) * i + v * j + n * off) / SIZE[b.sex], (.65, .6, .2), 235, .085, (.8, -.8, -.15))      # 蘸颜料：笔尖在板子上 (i, j)，离板面 off
    on = lambda x, y, z=.43: _rod(b, BRUSH, (x, y, z), (.35, .35, -.85), 195, .085, (.5, -1, -.2))
    near = Leg(.078, -.080, 24, 14, .02), Leg(.050, .085, 4, 0, -.02); back = Leg(.070, -.165, 20, 0, .02), Leg(.070, -.030, 14, 12, -.08)
    a = b.stand.but(hips=(.006, -.0015, .030), pelvis=(4, -10, 1), spine=(6, -19, -1), head=(-3, 3, 6), L=pal(-.19, 1.06, .20), R=on(.18, 1.38, .40))
    at = lambda x, y, z=.43, turn_=0, **k: a.but(R=on(x, y, z), spine=(6 + (z - .40) * 40, -19 + turn_, -1), head=(-3 + (1.38 - y) * 50, 3 + (x - .18) * 80, 6), **k)
    see = b.stand.but(hips=(-.010, -.012, -.125), pelvis=(-3, 12, 1), spine=(-6, 10, 0), head=(-2, 9, -6), L=pal(-.21, 1.02, .09), R=_rod(b, BRUSH, (.165, 1.50, .24), (.30, -1, -.1), 240, .085, (0, -1, 0)))
    flat_ = see.but(hips=(.008, -.006, -.055), pelvis=(2, 6, 0), spine=(3, 8, 0), head=(0, 5, 7), L=pal(-.20, 1.04, .13), R=_rod(b, BRUSH, (.07, 1.385, .30), (1, .12, -.1), 245, .085, (.7, -1, 0)))
    proud = see.but(hips=(-.014, -.012, -.115), pelvis=(0, 10, 1), spine=(-5, 12, -1), head=(-6, -2, 7), L=pal(-.20, 1.05, .10, (-.05, .72, .70), (.64, -.51, .57)), R=Arm("root", (.202, 1.045, -.104), (1, 0, -.35), (-.60, -.76, .16), (.12, -.18, -.98), b.grip("brush_paint")))
    mix = b.stand.but(hips=(0, -.004, .010), pelvis=(3, -8, 0), spine=(9, -9, -1), head=(12, -8, 6), L=pal(-.07, 1.06, .24, (.10, .90, .40), (.86, -.28, .42))); stir = lambda i, j, off=.010: mix.but(R=dab(i, j, off))
    return Loop(12, [K(0, a), K(.24, at(.18, 1.375)), K(.42, at(.19, 1.365, .395), "out"), K(.70, at(.215, 1.335)), K(.90, at(.205, 1.335, .39), "out"), K(1.25, at(.155, 1.315, .41)), K(1.38, at(.155, 1.315)), K(2.05, at(.225, 1.36, turn_=4)), K(2.40, at(.24, 1.36, .36, 5)),
                     K(3.30, see), K(4.05, see.add(head=(0, 1, -1))), K(4.55, flat_), K(5.25, flat_.add(head=(1, 1, 1), spine=(1, 0, 0))), K(5.60, see.but(pelvis=(-1, 11, 1), spine=(-4, 12, -1), head=(2, 0, 6), R=Arm("root", (.240, 1.150, .040), (.7, -.5, -.8), (-.10, -.45, .90), (-.80, -.50, -.35), b.grip("brush_paint"))), go=True), K(5.95, proud), K(7.20, proud.add(head=(1, 1, -1))),
                     K(7.66, proud.but(hips=(-.008, -.010, -.050), pelvis=(2, 4, 0), spine=(3, 8, -1), head=(8, -8, 5), L=pal(-.16, 1.05, .21), R=_rod(b, BRUSH, (.06, 1.13, .30), (.75, .15, -.45), 215, .085, (.9, -1, -.3))), go=True), K(8.10, stir(.13, 0, .05)), K(8.30, stir(.13, 0)), K(8.55, stir(.155, .01), go=True), K(8.80, stir(.145, .035), go=True), K(9.05, stir(.12, .025), go=True), K(9.35, stir(.135, 0)), K(9.55, stir(.13, -.01, .04), "out"), K(10.5, at(.16, 1.35, .39)), K(10.7, at(.155, 1.35)), K(11.3, at(.21, 1.385)), K(11.55, at(.21, 1.385, .39), "out")],
                alive(.5), _feet(*near, ("l", 2.45, 2.80, back[0].but(heel=14)), ("l", 2.80, 3.15, back[0], 0), ("r", 2.70, 3.08, back[1]), ("l", 4.05, 4.45, back[0].but(heel=16), 0), ("r", 4.05, 4.45, back[1].but(heel=0, knee=-.02), 0), ("l", 5.40, 5.80, back[0], 0), ("r", 5.40, 5.80, back[1], 0), ("r", 7.38, 7.72, near[1]), ("l", 7.36, 7.62, back[0].but(heel=20), 0), ("l", 7.62, 7.98, near[0])), lag=dict(arms=.02))


# 坐着速写：本子搁在并着的腿上，左手扣着边，低头沙沙地画；抬头瞄一眼要画的，再画两笔；本子立起来，握笔的手抵着下巴端详，往后靠远一点再看看，想明白了接着改。
PAD, PENCIL = Held("sketchbook", "L", (-.0786, -.1495, .1114), (30, 81.3, 0)), Take("pencil")      # 本子搁在腿上，手从旁边扣着边；目录里那种托在掌心的拿法，坐着够不到腿面
@move("Sketch", pose="sketch", seat=True, who="crowd_girl_b", on=("chair",), face=((0, "neutral"), (6.7, "think"), (9.0, "smile"), (11.2, "neutral")), held=[PAD, PENCIL])
def sketch(b):
    def page(o, up):                                              # 本子下沿正中在 o，上沿朝 up。返回扣着它左边的左手、笔尖点在纸上 (i, j) 的右手
        u = unit(V(*up)); n = unit(flat(V(0, 1, -.3), u)); x = cross(n, u)
        return (_put(b, PAD, o, u, n, (.35, -1, -.4), grip=Grip(.42, .46, .52, .58, .25, .55, -.45)),
                lambda i, j, off=0: _rod(b, PENCIL, V(*o) + (x * i + u * j + n * (.013 + off)) / SIZE[b.sex], (.45, .75, -.3), 195, .038, (.9, -.6, -.35)))
    L, on = page((-.005, .585, .185), (-.10, .36, .93)); a = b.sit.but(pelvis=(2, 4, 0), spine=(14, -3, -.6), head=(17, -5, 5), L=L, R=on(.03, .15), l=Leg(.110, .285, 8, 0, -.24), r=Leg(-.050, .190, 2, 24, .04))
    L2, on2 = page((-.005, .590, .175), (-.10, .50, .86)); look = a.but(pelvis=(0, 4, 0), spine=(8, 3, -.6), head=(-2, 20, -5), L=L2, R=on2(-.03, .13, .035))
    hum = a.but(pelvis=(-1, 4, 0), spine=(5, 0, 0), head=(11, -6, 8), L=page((-.005, .590, .165), (-.10, .55, .84))[0], R=Arm("head", (.041, -.085, .139), (.6, -1, .1), (-.61, .74, -.28), (-.51, -.64, -.58), b.grip("pencil")))
    away = hum.but(pelvis=(-6, 4, 0), spine=(-3, 1, 0), head=(5, -4, 1), L=page((-.005, .592, .155), (-.10, .74, .67))[0])
    far = lambda i, j, **k: a.but(R=on(i, j), head=(17 - j * 12, -5 + i * 90, 5), **k); mid = a.but(pelvis=(0, 4, 0), spine=(9, -2, -.6), head=(13, -4, 6), L=L2, R=Arm("root", (.140, .850, .200), (.9, -.7, -.3), (-.60, .35, .70), (-.60, -.60, -.50), b.grip("pencil")))
    def scratch(t, T):                                            # 画的时候笔尖来回划短线
        k = sum(max(0, min(1, (t - p) / .15, (q - t) / .15)) for p, q in ((0, 1.0), (1.35, 2.5), (4.25, 5.1), (5.4, 6.2), (9.5, 10.2), (10.5, 12))); s = math.sin(t * 6 * math.pi); return dict(R=(.009 * k * s, .0035 * k * s, .009 * k * s))
    return Loop(12, [K(0, a), K(1.0, far(.05, .17)), K(1.35, far(-.04, .20)), K(2.5, far(.01, .13)), K(2.62, a.but(R=on2(0, .13, .03))), K(3.0, look), K(3.8, look.add(head=(1, 1, 0))), K(4.2, far(-.05, .13)), K(5.1, far(.0, .20)), K(5.4, far(.04, .10)), K(6.2, far(-.02, .16)),
                     K(6.5, mid, go=True), K(6.95, hum), K(7.75, hum.add(head=(0, 1, -1))), K(8.25, away), K(8.8, away.add(head=(1, 1, 0))), K(9.15, mid, go=True), K(9.5, far(.03, .12)), K(10.2, far(-.03, .15)), K(10.5, far(.05, .19)), K(11.3, far(-.01, .11))],
                alive(.6), scratch, _feet(a.l, a.r, ("r", 2.62, 3.0, Leg(-.050, .155, 2, 28, .04), .013), ("r", 3.85, 4.2, a.r, .013), ("l", 7.95, 8.35, Leg(.112, .330, 10, 0, -.24), .014), ("l", 9.2, 9.55, a.l, .014)), lag=dict(arms=.0))


# 单膝跪地拍照：左肘抵着左膝，眼睛贴住取景框左右找一找，屏住气按一张；右肘抬起来、相机斜着竖过来，换个角度再按一张；放低了翻翻屏幕，拍着了，相机往膝头上一搁，抬头朝那边招招手：再来一张！两手一合，又举起来。
CAM, _lens = Take("camera_dslr"), hold("camera_dslr")["other"]; CAM_L = Held("camera_dslr", "L", tuple(_lens["at"]), tuple(_lens["turn"]))      # 右手腾出去招呼的时候，相机归托着镜头的左手
@move("PhotoKneel", sex="m", pose="photo_kneel", free=True, who="crowd_boy_a", face=((0, "focus"), (5.7, "smile"), (6.6, "grin"), (9.4, "focus")), held=[replace(CAM, when=(0, 7.2)), replace(CAM_L, when=(7.2, 9.35)), replace(CAM, when=(9.35, 10.6))], hit=[2.2, 4.5])
def photo_kneel(b):
    def org(y, z, at, spot): return V(*at) - (cross(y, z) * spot[0] + y * spot[1] + z * spot[2]) / SIZE["m"]
    def hold(p, eye, up, face, elbow, left, on="head", spot=(-.058, .039, -.027), level=None):         # 机身上 spot 那一处（不写是取景框）放在 eye，机顶朝 up，镜头朝 face；level：竖着拍，左手还照平拿的样子托在镜头底下
        z = unit(V(*face)); y = unit(flat(V(*up), z)); o = org(y, z, eye, spot); R = _put(b, CAM, o, y, z, elbow, on=on)
        if not level: return b.join(p.but(R=R), CAM, elbow=left, on=on)
        flat_ = unit(flat(V(*level), z)); lens = V(*o) + (cross(y, z) * -.058 + y * -.005) / SIZE["m"]; return p.but(R=R, L=b.join(p.but(R=_put(b, CAM, org(flat_, z, lens, (-.058, -.005, 0)), flat_, z, elbow, on=on)), CAM, elbow=left, on=on).L)
    s = b.stand.but(hips=(0, -.535, -.050), pelvis=(12, 4, 0), spine=(38, -4, 0), head=(3, 2, 5), l=Leg(.145, .235, 10, 0, .10), r=Leg(.110, -.335, 4, 74, .12)); tilt = (-.25, .93, -.10)
    wide = lambda p: hold(p, (.036, .062, .118), tilt, (-.10, .10, 1), (.7, -1, .1), (0, -1, .2)); one = wide(s); pan = wide(s.but(spine=(37, 2, 0), head=(2, 10, 4))); set_ = wide(s.but(spine=(39, -7, 0), head=(3, -4, 6)))
    two = hold(s.but(pelvis=(14, 2, 0), spine=(39, -7, -2), head=(0, 5, -7)), (.036, .070, .118), (-.72, .69, -.05), (-.02, .05, 1), (1, -1, .1), (-.05, -1, .1), level=(-.20, .94, -.10))
    low = lambda p, y=.655: hold(p, (.03, y, .36), (.15, .83, .45), (-.20, -.45, .87), (.35, -1, -.3), (-.1, -1, 0), on="root", spot=(-.058, 0, -.02)); down = s.but(hips=(0, -.527, -.047), pelvis=(6, 4, 0), spine=(22, 0, 0), head=(16, 0, -3)); see = low(down); meet = low(down.but(pelvis=(8, 4, 0), spine=(26, 2, 0), head=(3, 5, 4)), .710)
    hail = lambda k, y=.613, z=.386: down.but(pelvis=(5, 5, 0), spine=(14, 6, 0), head=(-5, 8, 5), L=_put(b, CAM_L, (-.030, y, z), (.15, .90, .32), (-.30, -.07, .95), (.3, -1, -.5), grip=b.grip("camera_dslr", "other")),
                              R=Arm("chest", (.222 + .012 * k, .045, .170), (.7, -1, -.2), (.12 + .22 * k, .96, .24), (-.66, .05, .74), Grip(.06, .08, .13, .20, .15, .2, -.3)))
    free = lambda x, y, z, f: Arm("root", (x, y, z), (.7, -1, -.4), f, (-.80, -.15, .55), SOFT)
    return Loop(10.6, [K(0, one), K(.9, pan), K(1.6, set_), K(2.2, set_.add(spine=(.6, 0, 0))), K(2.45, set_.add(spine=(-.8, 0, 0), head=(-1, 0, 0))), K(2.75, set_.add(spine=(-.4, 0, 0))), K(3.5, two, "io5"), K(4.5, two.add(spine=(.8, 0, 0))), K(4.75, two.add(spine=(-.8, 0, 0), head=(-1, 0, 0))), K(5.0, two.add(spine=(-.4, 0, 0))),
                     K(5.8, see, "io5"), K(6.7, see.add(head=(1, 2, 6))), K(7.2, see.add(head=(-1, 0, 4))), K(7.5, hail(0, .645, .375).but(spine=(17, 4, 0), head=(1, 5, 5), R=free(.235, .640, .270, (.10, .45, .90))), go=True), K(7.88, hail(-.3)), K(8.08, hail(1), go=True), K(8.30, hail(-.7), go=True), K(8.52, hail(1), go=True), K(8.76, hail(0)),
                     K(9.06, meet.but(R=free(.215, .690, .275, (-.10, .60, .80))), go=True), K(9.35, meet), K(10.1, one, "io5")],
                alive(.35), pulse((2.2, 4.5), .18, gripR=(.22, 0, 0, 0, 0, 0, 0)), pulse((6.2, 6.6), .2, gripR=(0, 0, 0, 0, .12, .10, 0)), lag=dict(arms=.0, head=0, spine=0, grips=0))


BALL = Take("basketball")
def _grab(b, c, palm, fingers, elbow, side="R", on="root", shrug=0):       # 手贴着球：球心在 c（x 朝他的右手边），掌心朝 palm 压着球面（x 朝外）
    f = unit(V(*fingers)); p = unit(flat(V(*palm), f)); w = V(*c) * V(-1 if side == "L" else 1, 1, 1) - (f * (.085 + BALL.at[1]) + p * (.012 + BALL.at[2])) / SIZE["m"]; return Arm(on, tuple(w), elbow, tuple(f), tuple(p), b.grip("basketball"), shrug)

def _bounce(fn, *legs):
    """真的弹起来的球。legs 是 (哪只手, 第几帧放, 哪只手, 第几帧接)：在手里的几段跟着手，飞在半空的一帧一颗，挂在胯上，从放手那一处砸到地上再弹进接球的那只手。"""
    body = Base("m").body; F = frames(dict(fn=fn, sex="m"), body, lambda N, L, loop: [k for _, i, _, j in legs for k in range(i, j + 1)]); s = SIZE["m"]; end = F["length"]; out = []; got = legs[-1][2], legs[-1][3] / FPS, end
    def ball(k, side):
        h = Take("basketball", side); q = F["turns"][k][{"L": "Left", "R": "Right"}[side] + "Hand"]; o = -X if side == "L" else X; axes = mul(q, look(-Y, o)); return F["at"][k][{"L": "Left", "R": "Right"}[side] + "Hand"] + (turn(q, o * .085 - Y * .012) + turn(axes, V(*h.at))) / s, mul(axes, euler(*h.turn))
    for n, (a, i, c, j) in enumerate(legs):
        out.append(Take("basketball", a, when=(legs[n - 1][3] / FPS if n else 0, i / FPS))); (p, qp), (r, qr) = ball(i, a), ball(j, c); low = .123 / s
        for k in range(i, j):
            u = (k + .5 - i) / (j - i); y = p[1] + (low - p[1]) * (.8 * u / .46 + .2 * (u / .46) ** 2) if u < .46 else low + (r[1] - low) * (1 - (1 - (u - .46) / .54) ** 1.4); T = F["turns"][k]["Hips"]; H = (F["at"][k]["Hips"] + F["at"][k + 1]["Hips"]) / 2
            v = turn(inv(T), V(p[0] + (r[0] - p[0]) * u, y, p[2] + (r[2] - p[2]) * u) - H); q = mul(inv(T), slerp(qp, qr, u)); R = np.array([turn(q, e) for e in (X, Y, Z)]).T
            out.append(Held("basketball", "hips", tuple(round(float(x), 4) for x in v), tuple(round(math.degrees(e), 1) for e in (math.asin(max(-1, min(1, -R[1, 2]))), math.atan2(R[0, 2], R[2, 2]), math.atan2(R[1, 0], R[1, 1]))), 1 / s, (k / FPS, (k + 1) / FPS)))
    return out + [Take("basketball", got[0], when=got[1:])]

# 运球：球夹在腰上歇着，两手捧到身前，压低了身子右手拍两下，体前一换到左手、再换回来；两手一收直起身，低头把球转个面，单手托着往前一递：来一局？往腰上一夹，接着歇。
def ball(b):
    R = lambda y, x=.33, z=.20, palm=(-.10, -1, -.15), f=(-.05, -.6, 1): _grab(b, (x, y, z), palm, f, (.8, -.2, -1)); L = lambda y, x=-.33, z=.20, palm=(-.10, -1, -.15), f=(-.05, -.6, 1): _grab(b, (x, y, z), palm, f, (.8, -.2, -1), "L")
    curl = Grip(.38, .45, .52, .59, .36, .5, -.45); swing = lambda x, y, z, f: Arm("root", (x, y, z), (1, -.5, -.4), f, (-.75, -.60, -.1), Grip(.14, .18, .24, .30, .2, .3, -.1))
    low = b.stand.but(hips=(.010, -.250, -.050), pelvis=(23, 12, 0), spine=(42, 10, 0), head=(-3, -3, 2), R=R(.64), L=Arm("root", (.13, .815, .335), (1, -.45, -.3), (-.82, .06, .57), (-.52, -.48, -.70), curl)); down = lambda p, **k: p.but(hips=(p.hips[0], p.hips[1] - .018, p.hips[2]), spine=(p.spine[0] + 2, *p.spine[1:]), **k)
    left = low.but(hips=(-.015, -.220, -.045), pelvis=(19, -18, 0), spine=(36, -18, 0), head=(-1, 7, -5), L=L(.65), R=Arm("root", (.255, .770, .170), (.5, -.2, -1), (.04, -.40, .90), (-.97, -.18, .02), curl))
    dip = lambda yaw, **k: low.but(hips=(yaw * .001, -.285, -.050), pelvis=(24, yaw, 0), spine=(46, yaw, 0), head=(-2, 0, 0), **k); push = (-.75, -.65, 0), (-.45, -.40, 1); take = (-.45, -.90, -.10)
    gather = low.but(hips=(0, -.120, -.010), pelvis=(12, 6, 0), spine=(22, 4, 0), head=(8, 0, 2)); hug = lambda p, c, palm=(-1, -.35, .15), y=.35: b.join(p.but(R=_grab(b, c, palm, (-.10, y, 1), (.8, -1, -.4), on="chest")), BALL, elbow=(.6, -1, -.2))
    both = b.stand.but(hips=(.010, -.007, 0), pelvis=(4, 10, 0), spine=(9, 12, 0), head=(12, 2, 6))
    offer = b.stand.but(hips=(.012, -.008, .010), pelvis=(1, -8, 0), spine=(3, -13, 1), head=(-3, 2, -8), R=_grab(b, (.285, 1.200, .290), (-.70, 1, .05), (.50, 0, 1), (.45, -1, -.7)), L=POCKET)
    rest = b.stand.but(hips=(.016, -.0055, .004), pelvis=(-1, -6, -1.5), spine=(1, 5, 1), head=(-5, -4, -5), R=_grab(b, (.236, .985, .060), (-1, .35, -.25), (-.15, -.55, .85), (.7, -.2, -1)), L=POCKET)
    f = lambda n: n / FPS; stand = Leg(.150, .070, 28, 0, .22), Leg(.095, -.020, 10, 0, .04); fwd, rear = Leg(.215, .170, 16, 0, .12), Leg(.220, -.150, 28, 14, .12)
    return Loop(9, [K(0, rest), K(f(21), rest.add(head=(1, 2, 1))), K(f(28), rest.but(hips=(.010, -.030, .002), spine=(8, 4, 0), head=(3, -2, -1), R=_grab(b, (.200, 1.000, .150), (-1, .20, -.20), (-.20, -.20, 1), (.75, -.5, -.9)), L=TO_POCKET), go=True), K(f(37), hug(gather, (.02, -.170, .290))), K(f(50), low), K(f(55), down(low, R=R(.495, .32)), go=True), K(f(59), down(low, R=R(.505, .32)), go=True), K(f(65), low, go=True), K(f(70), down(low, R=R(.495, .32)), go=True), K(f(74), down(low, R=R(.505, .32)), go=True), K(f(80), low.but(R=R(.64, .35)), go=True),
                    K(f(86), dip(5, R=R(.500, .20, .30, *push), L=L(.58, -.30, .26, take)), go=True), K(f(91), dip(-5, L=L(.52, -.26, .28, take), R=swing(.150, .670, .370, (-.55, -.60, .60))), go=True), K(f(95), down(left, L=L(.520, -.29, .25), R=swing(.170, .735, .395, (-.50, -.40, .78))), go=True), K(f(100), left, go=True),
                    K(f(107), dip(-5, L=L(.500, -.20, .30, *push), R=R(.58, .30, .26, take)), go=True), K(f(112), dip(5, R=R(.52, .25, .28, take), L=swing(.150, .670, .370, (-.55, -.60, .60))), go=True), K(f(117), down(low, R=R(.520, .29, .25), L=swing(.165, .745, .400, (-.50, -.35, .80))), go=True), K(f(122), low.but(R=R(.66)), go=True),
                    K(f(133), hug(gather, (.02, -.170, .290))), K(f(145), hug(both, (.02, -.170, .300), (-.92, -.42, .08), .22)), K(f(152), hug(both.add(head=(1, 1, 0)), (.02, -.170, .300), (-.92, -.42, .08), .22)), K(f(164), hug(both.but(head=(9, -5, 3)), (.0, -.125, .300), (-.75, .4, .3))), K(f(173), offer.but(head=(4, -3, -4), R=_grab(b, (.140, 1.130, .345), (-.80, .7, .2), (.10, .20, 1), (.60, -1, -.55)), L=TO_POCKET), go=True), K(f(182), offer), K(f(210), offer.add(head=(-1, 2, 3), R=(0, .004, .004))), K(f(217), offer.but(head=(-4, 0, -6), R=_grab(b, (.270, 1.130, .230), (-.95, .75, -.05), (.12, -.25, 1), (.60, -.7, -.85))), go=True), K(f(230), rest)],
                alive(.6), _feet(*stand, ("l", f(34), f(44), fwd), ("r", f(38), f(49), rear), ("r", f(82), f(91), fwd), ("l", f(85), f(95), rear), ("r", f(105), f(114), rear), ("l", f(108), f(117), fwd), ("l", f(134), f(144), stand[0]), ("r", f(137), f(148), stand[1])), lag=dict(arms=0, grips=.03, spine=.02, head=.04))
move("Ball", sex="m", pose="ball", free=True, who="crowd_boy_a", pocket="L", face=((0, "smile"), (1.3, "focus"), (4.4, "smile"), (5.9, "grin"), (7.7, "smile")), held=_bounce(ball, ("R", 54, "R", 62), ("R", 69, "R", 77), ("R", 86, "L", 95), ("L", 107, "R", 117)))(ball)


# 跑步前拉伸：叉着腰歇一口气，迈开弓步压三下，一蹦换腿，再压两下；收回来踮着脚颠一颠、甩甩手，叉腰、看着跑道：好了。
# 女生压腿时一手叉腰、一手按着大腿，换了腿横过胳膊拉肩；男生弓步大，两手叠在膝头往下压，换了腿一手撑膝、另一只手举过头往旁边拉。
@move("StretchRun", sex="fm", pose="stretch_run", free=True, who=("crowd_girl_b", "crowd_boy_a"), face=((0, "smile"), (.8, "neutral"), (3.1, "smile"), (5.4, "grin"), (7.5, "smile")))
def stretch_run(b):
    waist = Arm("hips", (.176, .138, -.014), (1, .05, -.55), (-.45, -.15, .88), (-1, -.10, -.35), Grip(.18, .22, .28, .34, .05, -.1), 3); chest = lambda *a: Arm("chest", *a)
    s = b.stand.but(hips=(.004, -.010, .004), pelvis=(1, 5, 0), spine=(-1, -4, 0), head=(-4, 3, 4), R=waist)
    if b.f:
        stand = Leg(.075, -.030, 16, 0, .02), Leg(.062, .050, 6); front, back = lambda k: Leg(.066, .29 + k, 4), lambda k: Leg(.078, -.485 + k, 8, 37, .04); deep = 1
        thigh = Arm("root", (.118, .815, .212), (.6, 0, -1), (-.10, -.84, .53), (-.05, -.52, -.85), Grip(.08, .11, .16, .22, .2, .5, -.6))
        one = b.stand.but(hips=(0, -.150, .085), pelvis=(12, 3, 0), spine=(24, -8, 0), head=(-4, 2, 3), R=waist.but(at=(.170, .095, -.020), elbow=(.85, -.3, -.9), fingers=(-.35, -.35, .87), palm=(-1, 0, -.40), shrug=0), L=thigh); out = one.but(hips=(0, -.070, -.030), pelvis=(5, 4, 0), spine=(8, -6, 0), L=thigh.but(at=(.185, .860, .115), fingers=(-.02, -.92, .38)))
        two = b.stand.but(hips=(0, -.118, .080), pelvis=(5, -4, 0), spine=(2, 8, 1), head=(-3, -14, 5), L=chest((-.228, -.050, .202), (.2, -1, .4), (-1, .05, -.10), (0, -.35, -1), SOFT), R=chest((.015, -.103, .190), (.5, -1, 0), (-.62, .78, -.05), (-.20, -.22, -1), Grip(.30, .36, .42, .48, .3, .5, -.45)))
        mid = two.but(hips=(0, -.130, .070), spine=(5, 2, 0), head=(-1, -7, 3), L=chest((-.110, .010, .255), (.4, -1, .2), (-.9, .10, .42), (-.2, -.45, -.85), SOFT), R=chest((.105, -.215, .245), (.6, -1, -.3), (-.45, .60, .65), (-.7, -.2, -.65), SOFT))
    else:
        stand = Leg(.110, -.020, 20, 0, .16), Leg(.095, .050, 10, 0, .08); front, back = lambda k: Leg(.100, .37 + k, 8, 0, .06), lambda k: Leg(.105, -.545 + k, 10, 41, .08); deep = 1.25; knee = lambda x, y, z, f, e=(1, -.1, -.6), p=(0, -.84, -.53): Arm("root", (x, y, z), e, f, p, Grip(.10, .13, .18, .24, .2, .5, -.6))
        one = b.stand.but(hips=(0, -.215, .110), pelvis=(18, 4, 0), spine=(41, -6, 0), head=(-4, 2, 3), L=knee(.105, .652, .345, (-.03, -.55, .83)), R=knee(-.045, .688, .335, (-.45, -.44, .78), (.8, -.6, -.5)))
        two = b.stand.but(hips=(-.010, -.205, .090), pelvis=(8, -6, 0), spine=(12, -10, 14), head=(-3, -4, 5), R=knee(.092, .682, .268, (-.08, -.50, .86)), L=chest((.03, .438, -.03), (1, .2, -.6), (-.35, .94, 0), (-.7, -.4, .4), FLAT))
        mid = two.but(hips=(0, -.215, .080), spine=(20, -8, 6), head=(-1, -2, 3), R=knee(.092, .700, .285, (-.02, -.45, .89)), L=chest((.285, .235, .110), (.8, -.6, -.3), (.05, 1, .15), (-.8, .1, .55), SOFT))
        out = one.but(hips=(0, -.110, -.060), pelvis=(10, 4, 0), spine=(18, -6, 0), L=chest((.17, -.24, .15), (.6, -.4, -.8), (-.1, -.2, 1), (-.8, -.5, 0), SOFT), R=chest((.15, -.22, .19), (.6, -.4, -.8), (-.1, -.1, 1), (-.8, -.5, 0), SOFT))
    up = one.but(hips=(0, -.075, .040), pelvis=(4, 0, 0), spine=(6, 0, 0), head=(-3, 0, 2), L=chest((.17, -.20, .16), (.6, -.6, -.6), (-.1, .2, 1), (-.8, -.5, 0), SOFT), R=chest((.16, -.17, .20), (.6, -.6, -.6), (-.1, .3, 1), (-.8, -.5, 0), SOFT)); press = lambda p, k: p.add(hips=(0, -.018 * k * deep, 0), spine=(k * deep, 0, 0), **({"L": (0, -.010 * k, 0)} if b.f and p is one else {}))
    def flap(side, k):                                            # 甩手：side 那只提起来、手腕松着，k 从 0 到 1 往下一甩；另一只垂着
        w = 0 if b.f else .020; hi = lambda x, y, z: chest((x + w + .010 * k, y - .055 * k, z + .020 * k), (.55, -.6, -.8), (.30 + .25 * k, -.92 + .40 * k, .30 + .40 * k), (-.62, -.30, -.72), Grip(.22, .28, .35, .42, .25, .4, -.5), 5 - 4 * k); lo = lambda x, y, z: chest((x + w, y, z), (.30, -.1, -1), (.12, -1, .12), (-.92, 0, -.40), LOOSE)
        return s.but(hips=(.008 * (1 if side == "L" else -1), -.004, .006), pelvis=(1, 2, 0), spine=(0, -2, 1.6 if side == "L" else -1.6), head=(-3, -3, -2 if side == "R" else -5), **({"R": hi(.235, -.250, .130), "L": lo(.190, -.375, .035)} if side == "R" else {"L": hi(.225, -.270, .140), "R": lo(.195, -.365, .045)}))
    shakes = [K(5.72 + .15 * i, flap("RRLL"[i % 4], i % 2), go=True) for i in range(12)]
    def jog(t, T): k = max(0, min(1, (t - 5.55) / .15, (7.55 - t) / .2)); w = math.cos((t - 5.795) * 2 * math.pi / .60); return dict(hips=(0, .006 * k * (1 - abs(w)), 0), l=dict(heel=k * (14 - 14 * w)), r=dict(heel=k * (14 + 14 * w)))
    return Loop(8.6, [K(0, s), K(.32, s.add(head=(3, 0, -2))), K(.62, out, go=True), K(1.0, one), K(1.35, press(one, 1)), K(1.65, one), K(2.05, press(one, 1.2)), K(2.35, one), K(2.58, press(one, 1.3)), K(2.84, up, go=True), K(3.14, mid, go=True), K(3.50, two), K(3.85, press(two, 1)), K(4.15, two), K(4.50, press(two, 1.2)), K(4.75, two), K(5.04, mid.add(hips=(0, .020, .020)), go=True), K(5.38, up.but(hips=(0, -.025, .020)), go=True), *shakes, K(7.68, s.but(hips=(0, -.006, .004), spine=(-3, -2, 0), head=(-7, 0, 1)).add(shrug=4)), K(8.2, s)],
                alive(.5), _feet(*stand, ("r", .34, .72, back(0)), ("l", .68, 1.02, front(0)), ("l", 2.64, 3.10, back(.03 if b.f else .01), .030), ("r", 2.62, 3.04, front(-.01), .030), ("l", 4.86, 5.28, stand[0]), ("r", 5.24, 5.52, stand[1])), jog, lag=dict(arms=.02))


# 校园广播：右手两根手指按着耳朵听、左手举着稿子念；念到要紧的抬起头，手往旁边一摊「接下来这首歌，送给……」；歌放出来了，一只脚收到椅子底下点着拍子，按着耳朵闭眼跟着晃；听够了举起稿子接着念。
SHEET = Held("flyer", "L", (-.03, .015, .017), (0, 0, -25))      # 稿子靠在左手四指上、拇指压着角，字朝自己；目录里那种拿法是递给别人的
@move("Broadcast", pose="broadcast", seat=True, desk=True, who="crowd_girl_b", on=("chair", "desk"), face=((0, "smile"), (2.9, "grin"), (5.5, "relief"), (8.7, "smile")), held=[SHEET])
def broadcast(b):
    sheet = lambda x, y, z, face=(.35, .45, -.82), up=(.07, .86, .50): _put(b, SHEET, (x, y, z), up, face, (.6, -1, -.3), grip=Grip(0, .01, .02, .05, .26, .5, -.5)); press = Grip(.07, .09, .40, .52, .30, .45, -.6); half = Grip(.30, .36, .42, .48, .28, .40, -.45)
    read = b.table.but(hips=(0, -.377, -.040), pelvis=(6, 2, 0), spine=(13, 3, 0), head=(9, -6, 5), L=sheet(-.060, .845, .285), R=Arm("head", (.166, -.054, .068), (.7, -1, .2), (-.32, .82, -.46), (-.95, -.10, .30), press, 2))
    tell = b.table.but(hips=(0, -.377, -.045), pelvis=(4, -3, 0), spine=(8, -5, 0), head=(-2, 3, -6), L=sheet(-.055, .815, .265, (.30, .75, -.60), (0, .63, .78)), R=Arm("root", (.295, .905, .235), (.1, -1, -.6), (.70, .30, .64), (-.60, .75, -.10), Grip(.05, .08, .12, .17, .12, .25, -.5)))
    hear = b.table.but(hips=(0, -.377, -.060), pelvis=(0, 2, 0), spine=(2, 4, 0), head=(3, 3, 9), L=sheet(-.040, .785, .250, (.25, .86, -.45), (.30, .38, .87)), R=Arm("head", (.166, -.054, .066), (.7, -1, .1), (-.32, .83, -.45), (-.95, -.10, .28), press, 2))
    drop = lambda p, at, f: p.but(R=Arm("root", at, (.8, -1, -.4), f, (-.95, .20, -.10), half)); legs = b.table.l, b.table.r; beat = Leg(-.055, .080, 2, 34, .04)
    def sway(t, T): k = max(0, min(1, (t - 5.9) / .5, (8.5 - t) / .5)); w = math.sin((t - 5.9) * 2 * math.pi / 1.3); return dict(head=(0, 0, 5 * k * w), spine=(0, 0, 1.6 * k * w), r=dict(heel=5 * k * (1 - math.cos((t - 5.9) * 4 * math.pi / 1.3))))
    return Loop(11, [K(0, read), K(.9, read.add(head=(1, -3, 0))), K(1.6, read.add(head=(-1, 2, 0))), K(2.5, read.add(head=(1, -2, 0))), K(2.88, drop(tell.but(spine=(11, -1, 0), head=(4, -2, -1)), (.225, .900, .255), (.20, .30, .93)), go=True), K(3.25, tell), K(3.8, tell.add(R=(.014, -.012, .010), head=(2, 0, -1))), K(4.4, tell), K(4.95, tell.add(head=(0, 1, 1))),
                     K(5.36, drop(hear.but(spine=(5, 0, 0), head=(2, 2, 2)), (.220, .915, .240), (.02, .42, .91)), go=True), K(5.8, hear), K(8.3, hear), K(9.1, read)], alive(.6), _feet(*legs, ("r", 5.35, 5.85, beat, .016), ("r", 8.45, 9.0, legs[1], .016)), sway, lag=dict(arms=.02))


KNIGHT = Held("chess_knight", "R", (-.0242, -.0044, .039), (-5.1, -84.6, 96.2))      # 照目录捏着马头，底座往手心底下收 40 度：落子时马是立着的，手腕不用折
def _prop(b, p, hands="LR", y=.750):                                       # 肘落到桌上、朝外，手腕不动
    T, _, _ = b.body.solve([(p, 1.0)]); At = b.body.at; new = {}
    for n, s in (("L", "Left"), ("R", "Right")):
        if n not in hands: continue
        a, e, h = (At[s + i] for i in ("UpperArm", "LowerArm", "Hand")); u = unit(h - a); d, la, lb = (float(np.linalg.norm(v)) for v in (h - a, e - a, h - e)); x = (la * la + d * d - lb * lb) / (2 * d)
        down = unit(flat(-Y, u)); side = cross(u, down); side = side if (side[0] > 0) == (n == "R") else -side; c = max(-1, min(1, (y - (a + u * x)[1]) / (math.sqrt(la * la - x * x) * down[1])))
        arm = getattr(p, n); new[n] = arm.but(elbow=tuple(b.body._side(turn(inv(b.body._frame(arm.on, s + "UpperArm", T, At)[1]), down * c + side * math.sqrt(1 - c * c)), s)))
    return p.but(**new)

# 下棋：托着腮盯着棋盘，指头在脸上点两下；捏起马，悬在一格上想想、又挪到另一格上想想，往回一抡，啪地落下，抬眼看对面。女生手背托着下巴、一只脚收到椅子底下，笑眯眯地等；男生往椅背上一靠，两手往脑后一枕、脚伸出去。忽然看见不对，一把抓起来放回原处，接着想。
def chess(b):
    spot = lambda x, z, up=0, lean=0, g=None: _put(b, KNIGHT, (x, .7662 + up, z), (0, 1, -lean), (-.87, .25 * lean, -.5), (.8, -.8, -.35), grip=g)      # 马底悬在桌上 up 高、马顶往回倒 lean
    lay = lambda x, z, dz=.1: Arm("root", (x, .743 if b.f else .747, z), (1, -.3, -.4), (-1, .12, dz), (.3 * dz, -1, .3), Grip(.18, .21, .25, .29, .2, .5, -.6))
    wide = Grip(.24, .27, .33, .38, .22, .85, -.15); there, here = (.120, .450), (.050, .590); air = Arm("root", (.205, .860, .375), (1, -.8, -.2), (.02, .76, .65), (-.90, .10, -.30), LOOSE)
    if b.f:
        legs = b.table.l, b.table.r; idle = Leg(.105, .150, 8, 32, -.26), Leg(-.066, .270, 5, 0, .03)
        sit = b.table.but(hips=(0, -.377, .040), pelvis=(15, 3, -2), spine=(33, -2, -5), L=Arm("head", (.066, -.060, .050), (.5, -1, .2), (.14, .96, -.10), (-.92, .20, -.30), Grip(.14, .18, .36, .48, .15, .35, -.6), 3))
        a = sit.but(head=(9, 4, -9), R=lay(.050, .355, .3)); down = sit.but(hips=(0, -.377, .055), pelvis=(18, -5, 0), spine=(38, -10, 0), head=(6, 6, 2), L=lay(.130, .340, .6))
        d = _prop(b, sit.but(pelvis=(13, -2, 1), spine=(28, 2, 4), head=(0, -4, 9), L=lay(.060, .355), R=Arm("head", (.066, -.078, .070), (.5, -1, .2), (-.70, .66, -.20), (-.55, -.72, -.25), Grip(.34, .40, .47, .54, .2, .5, -.6), 5)))
        off = _prop(b, down.but(spine=(31, -4, 2), head=(-3, 4, 5), L=lay(.040, .350, .15), R=Arm("root", (.170, .860, .390), (1, -.6, -.3), (-.55, .10, .83), (-.45, -.88, -.15), LOOSE)), "L")
        part = None; gasp = d.but(pelvis=(20, -3, 1), spine=(40, -2, 1), head=(-3, 3, 3), L=lay(.090, .395, .5).move(0, .032, 0).but(shrug=4), R=Arm("root", (.190, .885, .385), (1, -.8, -.1), (-.40, .62, .66), (-.62, -.40, -.68), Grip(.06, .08, .12, .18, .1, .3, -.1), 4)); mid = gasp.but(spine=(38, -6, 0), head=(3, 5, 2), L=down.L, R=Arm("root", (.165, .895, .470), (.9, -.8, -.3), (-.50, .05, .86), (-.55, -.80, -.20), LOOSE))
    else:
        legs = Leg(.120, .470, 14, -8, .22), Leg(.095, .230, 10, 22, .26); idle = Leg(.150, .550, 20, -14, .20), Leg(.085, .290, 8, 0, .22)
        sit = b.table.but(hips=(0, -.377, .045), pelvis=(18, 0, -2), spine=(38, 0, -5), L=Arm("head", (.070, -.092, .098), (.65, -1, .10), (-.70, .60, -.10), (-.05, -.35, -.92), Grip(.40, .62, .72, .80, .10, 0), 3))
        a = sit.but(head=(8, 4, -7), R=lay(.030, .355)); down = sit.but(hips=(0, -.377, .060), pelvis=(21, -8, 0), spine=(44, -14, 0), head=(4, 10, 2), L=lay(.150, .345, .6))
        back = lambda at, e, s: Arm("head", at, e, (-.86, .20, -.30), (.15, -.05, 1), Grip(.16, .20, .25, .30, .2, .3, -.3), s)
        d = b.table.but(hips=(0, -.377, -.010), pelvis=(-20, 2, 3), spine=(-20, 4, 6), head=(-6, -2, -3), R=back((.095, .035, -.080), (1, -1.6, .8), 2), L=back((.105, .010, -.092), (1, .8, -.10), 5))
        rise = Arm("chest", (.245, .020, .235), (1, -.5, .1), (-.15, .60, .80), (-.80, -.40, .10), LOOSE); wide_ = Arm("chest", (.300, .100, .030), (1, -.5, 0), (-.10, .90, .35), (-.90, .10, .30), LOOSE, 3)
        off = d.but(hips=(0, -.377, .020), pelvis=(4, -3, 0), spine=(12, -5, 0), head=(-6, 6, 3), R=rise, L=rise.but(on="root", at=(.275, .880, .290))); part = d.but(hips=(0, -.377, -.010), pelvis=(-6, -1, 0), spine=(-3, -2, 0), head=(-6, 3, 3), R=wide_, L=wide_.move(0, -.03, .02))
        gasp = d.but(hips=(0, -.377, .000), pelvis=(-2, 0, 0), spine=(8, -2, 0), head=(6, 4, 2)); mid = off.but(hips=(0, -.377, .035), pelvis=(12, -4, 0), spine=(28, -8, 0), head=(4, 8, 2), L=rise.but(on="root", at=(.240, .850, .370)))
    first, then = "lr" if b.f else "rl"; (lx, ly, lz), (hx, hy, hz) = sit.spine, a.head; a = _prop(b, a); down = _prop(b, down, "L"); over = lambda x, z, up, lean, **k: _prop(b, sit.but(R=spot(x, z, up, lean), **k)); take = lambda p, at, up=0, g=wide: p.but(R=spot(*at, up, g=g))
    hover = over(.030, .540, .100, .8, spine=(lx + 1, ly - 3, lz), head=(hx - 2, hy - 1, hz + 2)); other = over(-.040, .570, .055, .6, pelvis=(sit.pelvis[0] + 2, sit.pelvis[1] - 3, sit.pelvis[2]), spine=(lx + 4, ly - 8, lz + 2), head=(hx - 1, hy - 7, hz + 5)); hit = take(down, here, 0, None); look_ = hit.but(head=(-4 if b.f else -8, 10, 5))
    wind = down.but(spine=(lx, ly - 2, 0), head=(hx - 9, hy + 3, 2), R=spot(.100, .520, .150, .5), L=down.L.move(.010, .050, .010)); home = down.but(hips=sit.hips, pelvis=sit.pelvis, spine=sit.spine, head=(hx, hy + 2, 0))
    return Loop(13.4, [K(0, a), K(1.6, a.add(head=(1, -3, 1), spine=(1, 0, 0))), K(2.2, take(a.add(spine=(-1, 1, 0), head=(-1, 1, 1)), there, .045), go=True), K(2.65, take(a, there)), K(2.85, take(a, there, 0, None)), K(3.2, over(.095, .480, .080, .4), go=True), K(3.7, hover), K(4.6, hover.add(head=(1, 2, -2), R=(0, .004, 0))), K(5.05, other), K(5.85, other.add(head=(1, 0, 2), R=(0, .005, 0))),
                       K(6.05, other.but(L=air).add(head=(-3, 3, -2)), go=True), K(6.28, wind), K(6.52, hit, "in"), K(6.64, hit.add(spine=(1, 0, 0), head=(1, 0, 0))), K(7.0, look_), K(7.35, look_.add(head=(0, 1, 1))), K(7.55, take(look_, here, .012)), K(7.92, off, go=True), *([K(8.22, part, go=True)] if b.m else []), K(8.62, d), K(9.8, d.add(head=(1, 3, 2), spine=(1, 0, 0))),
                       K(10.1, gasp), K(10.4 if b.m else 10.6, gasp.add(head=(1, 1, 0))), *([K(10.68, part.but(pelvis=(2, -2, 0), spine=(12, -4, 0), head=(4, 6, 2)), go=True)] if b.m else []), K(10.94, mid, go=True), K(11.22, take(hit, here, .012)), K(11.34, hit), K(11.62, take(down, (.090, .515), .070, None), go=True), K(11.92, take(home, there, 0, None), "in"), K(12.08, take(home, there, .022)),
                       K(12.35, a.but(R=lay(.080, .380, .4).move(0, .050, 0), L=air).add(head=(-3, 0, 5)), go=True), K(12.95, a)], alive(.6), pulse((.9, 1.2), .18, gripL=(-.16, -.14, -.1, 0, 0, 0, 0)), _feet(*legs, *((n, t0, t1, q["lr".index(n)], .013) for n, t0, t1, q in ((first, 7.82, 8.26, idle), (then, 8.08, 8.52, idle), (then, 10.60, 10.94, legs), (first, 10.72, 11.08, legs)))), lag=dict(arms=.0, grips=.02))
_spot = lambda at, *when: Take("chess_knight", "desk", at=(at[0], .0562, at[1]), turn=(0, -120, 0), when=when)
move("Chess", sex="fm", pose="chess", seat=True, desk=True, who=("crowd_girl_b", "crowd_boy_a"), on=("chair", "desk"), face=((0, "think"), (6.55, "smug"), (9.9, "surprised"), (11.9, "think")),
     held=[_spot((.120, .450), 0, 2.85), replace(KNIGHT, when=(2.85, 7.5)), _spot((.050, .590), 7.5, 11.34), replace(KNIGHT, when=(11.34, 12.0)), _spot((.120, .450), 12.0, 13.4)])(chess)
