"""说话时的手势：指远处、指眼前、敲三下、举手，还有蹲着说话。前四样只动头、上身和右胳膊，坐着的、左手抱着书的都能放；高兴生气都要用，不带表情，留给台词。
抬手收手都往外绕：Claude 左手扶着书横在身前，贴着肚子走就从她手里穿过去。穿开衫卫衣的胳膊抬高了、往里收了，肩前腋下要裂出白衬衫，改了先在男主角和江渡（band_bass）身上看。"""
from k import *

AIM = Grip(.16, .50, .58, .66, .45, .60, -.40)         # 食指正要伸出来的手，指之前、指完都从这里过
def act(name, act, **k): return move(name, sex="fm", who=("crowd_girl_b", "crowd_boy_a"), act=act, **k)
def hand(pitch, yaw, roll):
    """指尖抬 pitch 度、往外偏 yaw 度（负的往身子中间）的手，掌心从朝下往身子中间转 roll 度：手指朝哪、掌心朝哪。"""
    p, y, r = map(math.radians, (pitch, yaw, roll)); down, in_ = V(math.sin(p) * math.sin(y), -math.cos(p), math.sin(p) * math.cos(y)), V(-math.cos(y), 0, math.sin(y))
    return (math.cos(p) * math.sin(y), math.sin(p), math.cos(p) * math.cos(y)), tuple(math.cos(r) * down + math.sin(r) * in_)
def squat_(sex, **k): return move("Squat", sex=sex, who="crowd_girl_b" if sex == "f" else "crowd_boy_a", pose="squat", free=True, face=((0, "neutral"), (3.6, "gentle"), (7.2, "neutral")), **k)


# 指路：眼睛和头先看过去，右胳膊随后从身前低低地划出去，食指点住那个方向；头转回来看着对方，手还指着，晚一拍才放下。女生手腕软软地压着，男生整条胳膊甩出去。
# 大臂比胸口朝外 50 度往上、肘留点弯：再往前收，穿卫衣开衫的肩前就顶出一块白衬衫；指的方向靠小臂收回来。
@act("PointWay", "point_way", hit=[.6])
def point_way(b):
    s = b.pin(b.stand, "LR")
    if b.f:
        on_ = lambda at, f, p, g: Arm("shoulder", at, (.45, -1, -.5), f, p, g, -4); far, soft = Grip(-.05, .78, .88, .96, .88, .62, -.38), Grip(-.03, .70, .80, .90, .80, .62, -.38)      # 食指弯 0 时骨头本身还往下耷拉一点，-.05 才是直的
        look_, on = s.but(spine=(0, 2, -1.4), head=(-3, 26, 4)), s.but(spine=(0, 7, -1.8), head=(-5, 38, 5), R=on_((.241, -.098, .277), (.60, .03, .80), (-.45, -1, .02), far))
        back = s.but(spine=(1, 4, -1.2), head=(1, 0, -4), R=on_((.230, -.112, .256), (.62, -.03, .78), (-.50, -1, -.05), soft)); via, drop = Arm("chest", (.215, -.250, .170), (.8, -1, -.5), (.05, -.55, 1), (-.80, -.60, -.10), AIM), Arm("chest", (.225, -.225, .185), (.8, -1, -.5), (.12, -.75, .65), (-.75, -.60, .05), LOOSE)
    else:
        on_ = lambda at, f, p, g: Arm("shoulder", at, (.6, -1, -.4), f, p, g, -6); far, soft = Grip(-.05, .72, .82, .92, .62, .85, -.40), Grip(-.03, .64, .76, .86, .55, .80, -.40)
        look_, on = s.but(spine=(3, 5, 1), head=(-2, 28, -3)), s.but(spine=(3, 10, .8), head=(-4, 42, -4), R=on_((.250, -.103, .259), (.56, .07, .82), (-.70, -.70, .45), far))
        back = s.but(spine=(4, 7, .8), head=(1, 3, 3), R=on_((.241, -.121, .241), (.57, .02, .81), (-.74, -.66, .42), soft)); via, drop = Arm("chest", (.200, -.260, .210), (.8, -1, -.5), (.02, -.60, 1), (-.90, -.35, -.05), AIM), Arm("chest", (.230, -.240, .205), (.8, -1, -.5), (.15, -.80, .60), (-.85, -.50, .15), LOOSE)
    return Keys(K(0, s), K(.2, look_.but(R=way(s.R, via, .35, (-.10, -1, .35))), go=True), K(.367, on.but(R=via), go=True), K(.6, on.add(R=(.004, .010, .006))), K(.733, on), K(1.1, on.add(head=(0, 1, 1), R=(-.002, -.006, 0))), K(1.3, back), K(1.4, back.add(R=(0, -.004, 0))), K(1.6, back.but(spine=s.spine, head=(1, -1, -1), R=drop), go=True), K(1.967, s), lag=dict(arms=0, grips=.05, head=0))


# 指眼前：上身转过去、右胳膊抬起来，食指在身前胸口下面斜着朝下点两下，手腕先翘后沉，头歪过去一点看着。女生胳膊端着、只动手腕；男生身子往前送，胳膊伸得更出去，随手一指。
@act("Point", "point", hit=[.433])
def point(b):
    s = b.pin(b.stand, "LR")
    if b.f:
        out = lambda deg, y=0: Arm("root", (.195, 1.100 + y, .350), (.95, -.55, -.20), *hand(deg, -10, 45), Grip(-.05, .82, .91, .98, 1.1, .58, -.30))
        tap = s.but(spine=(7, -12, -1), head=(8, 3, 8), R=out(-38)); up, mid = tap.but(spine=(4, -10, -1), head=(4, 2, 6), R=out(-4, .022)), tap.but(R=out(-13, .013))
    else:
        out = lambda deg, y=0, z=0: Arm("root", (.228, 1.090 + y, .372 + z), (1, -.40, -.22), *hand(deg, -9, 45), Grip(-.05, .86, .92, .97, 1.05, .60, -.30))
        tap = s.but(spine=(17, -13, 1), head=(1, 6, -6), R=out(-38)); up, mid = tap.but(spine=(7, -11, 1), head=(3, 5, -4), R=out(-4, .035, -.022)), tap.but(spine=(14, -12, 1), R=out(-12, .018, -.010))
    via = Arm("chest", (.215, -.225, .165), (.8, -1, -.5), (.02, -.30, 1), (-.70, -.70, -.20), AIM)
    return Keys(K(0, s), K(.2, up.but(R=via), go=True), K(.333, up), K(.433, tap), K(.6, mid), K(.7, tap), K(1.033, tap.add(head=(-2, -1, 1), R=(0, .006, 0))), K(1.233, up.but(R=via, head=(2, 1, 3)), go=True), K(1.567, s), lag=dict(arms=0, grips=.03, head=.02))


# 敲三下：先看一眼要敲的地方，右手虚握着提起来，食指中指的指节朝下，手腕一抖一抖敲三下；手还搁在台面上，抬头看人，然后才收。女生站直了轻轻敲，男生俯过去敲得实。
def knocks(b):
    """站着、手绕出去、提起来、两下之间、敲着、敲完抬头看人。只敲一下的（moves/quest.py）也用这几副。"""
    s = b.pin(b.stand, "LR"); fist, loose = Grip(.95, .92, 1.0, 1.04, .95, .60, .70), Grip(.86, .82, .90, .95, .92, .72, .10)
    on_ = lambda deg, x, y, z: Arm("root", (x, y, z), (.95, -.85, -.5) if b.f else (.55, -.9, -.5), *(hand(deg, -14, 14) if b.f else hand(deg, -9, 11)), fist)
    if b.f: hit = s.but(spine=(10, -12, -1), head=(12, 12, 5), R=on_(-29, .185, .968, .280)); up, mid, see = hit.but(R=on_(4, .191, 1.025, .266)), hit.but(R=on_(-8, .188, 1.000, .272)), hit.but(spine=(7, -12, -1), head=(-4, 5, -6))
    else: hit = s.but(spine=(17, -8, 1), head=(14, 2, -5), R=on_(-29, .146, .974, .272)); up, mid, see = hit.but(R=on_(8, .152, 1.050, .256)), hit.but(R=on_(-6, .149, 1.012, .264)), hit.but(spine=(14, -8, 1), head=(-4, -2, 6))
    see = see.but(R=see.R.move(y=.011).but(grip=loose)); via = Arm("chest", (.215, -.225, .170) if b.f else (.170, -.225, .185), (.8, -1, -.5), (-.05, -.60, 1), (-.80, -.60, -.10), LOOSE)
    return s, via, up, mid, hit, see

@act("Knock", "knock", on=("counter",), hit=[.5, .733, .967])
def knock(b):
    s, via, up, mid, hit, see = knocks(b)
    return Keys(K(0, s), K(.2, hit.but(R=via), go=True), K(.4, up), K(.5, hit), K(.633, mid), K(.733, hit), K(.867, mid), K(.967, hit), K(1.233, see), K(1.333, see.add(head=(0, -1, -1))), K(1.5, s.but(head=(0, -2, -2), R=via), go=True), K(1.8, s), lag=dict(arms=0, spine=0, grips=.04, head=.02))


# 举手：手先收到肩膀前面，再往上一送，手心朝前举着，看看左边、看看右边还有谁举，身子和手跟着往那边带一点，然后原路放下。女生小臂往头这边靠，手刚过头顶；男生举得直、举得痛快。
@act("RaiseHand", "raise_hand", hit=[.567])
def raise_hand(b):
    s = b.pin(b.stand, "LR"); flat, lift = Grip(.05, .07, .09, .13, .35, .70, -.85), Grip(.16, .21, .27, .34, .22, .45, -.70)
    if b.f: high = s.but(spine=(-1, -2, -1.6), head=(-2, -2, 3), R=Arm("shoulder", (.122, .316, .039), (.085, -.025, -.045), (-.12, 1, .04), (-.06, -.04, 1), flat, -4))
    else: high = s.but(spine=(0, 3, 1.4), head=(-1, 3, -2), R=Arm("shoulder", (.120, .357, .073), (.64, .77, -.02), (.02, 1, .03), (-.12, -.02, 1), flat))
    fold = s.but(R=Arm("chest", (.205, -.030, .190), (.7, -1, -.30), (-.10, 1, .30), (-.10, -.30, 1), lift)); drop = Arm("chest", (.222, -.225, .188), (.65, -1, -.45), (-.05, -.20, 1), (-.62, -.74, -.12), LOOSE)
    def look_(yaw, roll, y, k):      # 往左上身只能带一点，多了男主角右肩要裂
        way_ = math.copysign(1, yaw); p = high.add(head=(2, yaw, roll), spine=(0, yaw * k, 0), R=(.010 * way_, y, 0)); f = p.R.fingers; return p.but(R=p.R.but(fingers=(f[0] + .07 * way_, *f[1:])))
    return Keys(K(0, s), K(.167, s.but(R=drop), go=True), K(.333, fold.add(head=(-1, 0, 1)), go=True), K(.567, high.add(R=(0, .010, 0))), K(.7, high), K(.967, look_(-24, 1, -.003, .12)), K(1.3, look_(24, -2, -.006, .25)), K(1.467, look_(6, 0, -.008, .25)), K(1.733, fold.add(head=(1, 2, 1)), go=True), K(1.967, s.but(R=drop), go=True), K(2.3, s), lag=dict(arms=0, head=.02))


# 蹲着说话、看地上的东西。女生并着膝盖蹲，腿朝右边侧着，左手搭在膝头，右手扶着左胳膊肘，两条小臂叠在膝上；抬头看人时直起身子，两只手叠着按在膝盖上。
@squat_("f")
def squat(b):
    drape, hold_, under, over = Grip(.20, .24, .29, .35, .22, .50, -.75), Grip(.24, .30, .36, .42, .22, .50, -.80), Grip(.18, .21, .25, .30, .45, 1.0, -.85), Grip(.12, .15, .19, .24, .22, .72, -1.0); A = lambda at, e, f, p, g=drape: Arm("root", at, e, f, p, g)
    s = b.stand.but(hips=(-.038, -.475, .039), pelvis=(8, 28, 0), spine=(36, 15, -2), head=(17, 3, 6), l=Leg(.071, -.008, -28, 54, -.65), r=Leg(.011, -.052, 28, 60, .42),
                    L=A((-.085, .452, .345), (1, -.2, -.4), (-.80, -.30, .52), (-.20, -1, -.25)), R=A((.002, .604, .347), (1, -.35, -.2), (-.92, -.28, .05), (-.10, -.45, -.90), hold_))
    up = s.but(pelvis=(6, 28, 0), spine=(20, 12, 1), head=(-7, -4, -7), L=A((-.040, .482, .320), (1, -.3, -.5), (-.85, -.22, .45), (-.15, -1, -.15), under), R=A((.185, .534, .315), (1, -.3, -.5), (-.75, -.12, .65), (-.12, -1, -.15), over))
    half = s.but(spine=(28, 13, 0), head=(4, 0, 0), L=A((-.080, .475, .345), (1, -.2, -.4), (-.85, -.25, .48), (-.15, -1, -.20)), R=A((.105, .612, .360), (1, -.35, -.3), (-.90, -.25, .30), (-.10, -.90, -.40)))      # 右手从左胳膊上面绕，贴着走会钻进厚袖子
    return Loop(8, [K(0, s), K(1.5, s.add(head=(1, 4, 1))), K(3.0, s.add(head=(-1, -2, 0))), K(3.4, half, go=True), K(3.9, up), K(6.6, up.add(head=(1, -4, 1))), K(7.1, half, go=True), K(7.6, s)], alive(.6), lag=dict(arms=0))


# 男生脚踩实了蹲，两肘搁在膝盖上，手松松垂着，右手捏着左手腕；抬头看人时手松开，右胳膊往前一搭，两只手各垂各的。
# 肘朝外撑、身子俯低：大臂贴着身子往前伸，开衫卫衣右腋下前面就要顶出一块白衬衫。
@squat_("m")
def squat_m(b):
    hang, clasp = Grip(.22, .30, .38, .46, .32, .80, -.55), Grip(.42, .48, .54, .60, .35, .55, -.50); A = lambda at, f, p, g=hang: Arm("root", at, (1, -.3, 0), f, p, g)
    s = b.stand.but(hips=(.002, -.545, -.150), pelvis=(31, -4, 0), spine=(49, -5, 0), head=(15, 4, -4), l=Leg(.118, .025, 26, 0, .34), r=Leg(.112, .045, 22, 0, .20),
                    L=A((.060, .428, .305), (-.30, -.92, .22), (-.86, .05, -.50)), R=A((.015, .468, .330), (-.72, -.62, .30), (-.45, .05, -.90), clasp))
    up = s.but(hips=(.012, -.545, -.143), spine=(47, -8, 0), head=(-14, 3, -5), L=s.L.move(x=.008, z=.011), R=A((.150, .452, .345), (-.02, -.80, .60), (-.40, -.50, -.77)))
    half = s.but(hips=(.007, -.545, -.147), spine=(48, -7, 0), head=(0, 4, -5), R=A((.090, .492, .350), (-.36, -.74, .50), (-.46, -.22, -.86)))      # 松手、搭手都从上面绕，手指不打架
    return Loop(8, [K(0, s), K(1.5, s.add(head=(1, -4, 0))), K(3.0, s.add(head=(-1, 3, 1))), K(3.4, half, go=True), K(3.9, up), K(6.6, up.add(head=(1, -4, 1))), K(7.1, half, go=True), K(7.6, s)], alive(.6), lag=dict(arms=0))
