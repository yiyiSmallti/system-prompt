"""手里拿着东西的路人：拎购物袋、端纸杯、举冰淇淋，还有靠着墙看手机的。都是循环，女生男生各有各的停法。
前三样走起来只有右臂照这里的，别的跟着走路摆：右手的样子单独拿出来也要成立，整个循环里只许小小地动，戏都在左手、头和脚上。右肘一律垂在肋边，不往外支。"""
from k import *

WHO = ("crowd_girl_b", "crowd_boy_a")
UNDER = Grip(.31, .33, .36, .52, .25, .36, -.45)     # 从外面兜着胳膊肘
CLASP = replace(PHONE, spread=-.45)                  # 拿手机，四指并着托在背面
GRIPPED = Grip(1.02, 1.05, 1.06, 1.06, 1.3, .7, -.8)     # 握实的拳头，拇指压在食指外面
PASS = Arm("chest", (.185, -.265, .130), (.9, -.6, -.5), (-.30, -.55, .75), (-.72, -.62, -.25), SOFT)      # 左手从身侧、兜口到胸前，从胸前放下去，都从这里绕


def feet(p, *steps):
    """两只脚自己挪，踩着的那只一点不滑；关键姿势里的脚只管停住的那几副，半路用 step 借的是身子。steps 每条是 (哪只脚, 从几秒, 到几秒, 落在哪[, 半路往哪绕，y 是另外抬多高])，最后都要回到 p。
    先离地再走，走到了再放下；挪得少抬得低，原地换重心、踮脚跟就不离地。"""
    def f(t, T):
        now = dict(l=p.l, r=p.r)
        for n, a, b, to, *via in steps:
            if t <= a: continue
            old = now[n]; u = min(1, (t - a) / (b - a)); s = EASE["io"](max(0, min(1, (u - .12) / .76))); h = 0 if u == 1 else math.sin(math.pi * u) ** 1.2 * (1 if via else min(1, math.hypot(to.x - old.x, to.z - old.z) / .04))
            m = lambda k: getattr(old, k) * (1 - s) + getattr(to, k) * s + (2 * s * (1 - s) * (getattr(via[0], k) - (getattr(old, k) + getattr(to, k)) / 2) if via else 0)
            now[n] = Leg(m("x"), m("z"), m("yaw"), m("heel") + (0 if via else 10 * h), m("knee"), old.y * (1 - s) + to.y * s + h * (via[0].y if via else .035))
        return now
    return f


def carry(name, boy={}, **k):
    """女生男生各登记一份，男生不一样的（表情、插着兜的手）写在 boy 里。"""
    def deco(fn):
        for s in "fm": move(name, sex=s, who=WHO, **{**k, **(boy if s == "m" else {})})(fn)
        return fn
    return deco


# 拎着购物袋等人。女生：左手背在身后；往左看看来了没有，顺手把头发别到耳后；低头看看袋子，左手扶着胳膊往上掂两下。
# 男生：左手插兜；掏出来叉着腰往右看，换只脚站；拎久了，左手横过来捏一捏右边肩膀。两人最后都把手指重新扣好提手。
@carry("BagHand", pose="bag_hand", walks=True, talk="bag_hand", arm="R", held=[Take("bag_shopping")], face=((0, "gentle"), (5.5, "smile"), (8.2, "gentle")), boy=dict(pocket="L", face=((0, "neutral"), (5.4, "sigh"), (7.6, "neutral"))))
def bag(b): return hang(b, "bag_shopping")


# 垂着手握一支羽毛球拍，拍头朝前：和拎袋子一样站，低头看的是拍子。
@carry("RacketHand", pose="racket_hand", walks=True, talk="racket_hand", arm="R", held=[Take("shuttle_racket")], face=((0, "gentle"), (5.5, "smile"), (8.2, "gentle")), boy=dict(pocket="L", face=((0, "neutral"), (5.4, "smile"), (7.6, "neutral"))))
def racket(b): return hang(b, "shuttle_racket")


def hang(b, item):
    s = b.stand; R = Arm("shoulder", (.140, -.354, .037) if b.f else (.170, -.362, .036), (.4, 0, -1), (-.03, -1, .05), (-1, 0, -.12), b.grip(item), -4); regrip = lambda t: pulse(t, .4, gripR=(-.30, -.25, -.20, -.15, 0, 0, 0))
    if b.f:
        a = s.but(hips=(-.004, -.0085, .002), pelvis=(3, -7, 1.4), spine=(1, -9, -1.2), head=(0, 1, 5), l=Leg(.056, -.038, 26, 0, .02), r=Leg(.034, .062, 0, 0, -.06), R=R,
                  L=Arm("hips", (.055, .075, -.145), (1, .1, -.6), (-1, -.16, .10), (.05, .10, -1), Grip(.22, .28, .34, .40, .3, .5, -.5), -2))
        ear = Arm("head", (.117, -.040, .054), (.27, -1, .40), (-.15, .89, -.44), (-.92, -.23, -.31), Grip(.18, .29, .41, .53, .30, .52, -.45), 4)
        look = a.but(hips=(.010, -.007, .006), pelvis=(3, -4, -1.6), spine=(0, -8, 1.4), head=(0, -19, -7), l=Leg(.044, -.066, 4, 32, -.20), R=R.but(at=(.130, -.356, .037)), L=ear)
        peek = a.but(hips=(.012, -.0075, .006), pelvis=(3, 4, -1.6), spine=(4, 8, .8), head=(10, 21, 5), l=Leg(.054, .000, 10, 0, -.02), r=Leg(.034, .062, -6, 28, -.28), R=R.but(at=(.122, -.341, .040), shrug=2), L=Arm("chest", (-.120, -.222, .130), (1, -1, .15), (-.94, -.06, -.34), (.40, .02, -.92), replace(HUG, spread=-.70)))
        behind = Arm("hips", (.232, .058, -.100), (1, .1, -.6), (-.45, -.85, -.25), (-.35, .30, -.90), LOOSE); out = Arm("shoulder", (.165, -.320, .000), (.7, 0, -1), (.10, -1, .10), (-1, 0, .10), LOOSE); up = Arm("chest", (.150, -.110, .150), (.6, -1, .1), (-.42, .82, .38), (-.70, -.05, -.70), Grip(.20, .28, .36, .44, .30, .55, -.5))
        return Loop(9.2, [K(0, a), K(1.6, a.add(head=(1, -3, 0))), K(1.85, a.add(head=(1, -8, -2)).but(L=behind), go=True), K(2.1, step(a, look, "l", .35, L=out), go=True), K(2.55, look.but(head=(0, -22, -3), L=up), go=True), K(3.1, look.but(L=ear.move(y=-.006, z=.030))), K(3.6, look), K(4.6, look.add(head=(1, -2, 0))),
                          K(5.1, step(look, peek, "l", .5, L=Arm("chest", (.110, -.180, .170), (.8, -1, .1), (-.78, .46, .42), (-.45, .05, -.88), SOFT)), go=True), K(5.7, peek), K(7.3, peek.add(head=(1, 1, 0))), K(7.85, step(peek, a, "l", .5, L=out.move(z=.03)), go=True), K(8.2, a.but(L=behind), go=True), K(8.7, a)],
                    alive(.8), feet(a, ("l", 1.75, 2.4, look.l), ("l", 4.8, 5.35, peek.l), ("r", 5.2, 5.7, peek.r), ("r", 7.35, 7.75, a.r), ("l", 7.6, 8.15, a.l)), pulse((6.25, 6.75), .30, R=(0, .018, 0), shrugR=2), regrip(7.1), lag=dict(head=-.10))
    a = s.but(hips=(.012, -.0005, .000), pelvis=(-1, -6, -2.6), spine=(3, -3, 2), head=(0, -9, -3), R=R, L=POCKET, l=Leg(.096, -.010, 6, 0, .05), r=Leg(.122, .070, 30, 13, .34))
    look = a.but(hips=(-.014, -.0005, .002), pelvis=(-1, 3, 2.8), spine=(3, 8, -2.2), head=(-3, 26, 4), l=Leg(.142, .080, 36, 13, .40), r=Leg(.084, -.004, 5, 0, .04), L=Arm("hips", (.170, .096, -.020), (1, 0, -.70), (-.55, -.45, .70), (-.80, -.10, -.62), Grip(.22, .27, .33, .40, .12, -.1, -.5), 1))
    sore = a.but(hips=(.014, -.0005, .012), pelvis=(-1, 0, -2.4), spine=(3, 4, 1.6), head=(4, 10, -12), l=Leg(.092, .070, 8, 0, .05), r=Leg(.118, -.060, 34, 16, .34), R=R.but(shrug=5), L=Arm("chest", (-.043, .028, .125), (.9, -1.4, .5), (-.258, .735, -.627), (-.403, -.671, -.622), Grip(.28, .31, .30, .34, .26, .39, -.50)))
    walk = feet(a, ("r", 1.75, 2.15, look.r), ("l", 2.15, 2.7, look.l), ("l", 4.6, 5.05, sore.l), ("r", 5.05, 5.55, sore.r), ("r", 7.45, 7.95, a.r), ("l", 7.95, 8.4, a.l))
    return Loop(9.4, [K(0, a), K(1.7, a.add(head=(1, 3, 0))), K(2.15, a.but(hips=(.002, -.007, .001), spine=(3, 2, 0), head=(-1, 12, 0), L=TO_POCKET), go=True), K(2.8, look), K(4.5, look.add(head=(1, -5, -1))), K(5.05, sore.but(hips=(0, -.007, .010), head=(2, 18, -3), R=R, L=Arm("chest", (.090, -.150, .215), (.9, -1, 0), (-.60, .35, .70), (-.50, -.30, -.80), SOFT)), go=True), K(5.6, sore), K(7.3, sore.add(head=(1, -3, -1))),
                      K(7.85, a.but(hips=(.012, -.002, .008), spine=(3, 1, 0), head=(2, 0, -6), L=PASS), go=True), K(8.25, a.but(L=TO_POCKET), go=True), K(8.8, a)], alive(.7), walk, pulse((6.0, 6.5, 7.0), .30, L=(-.002, .011, -.005), gripL=(.10, .10, .10, .10, .10, 0, 0), shrugR=3, head=(0, 0, -1)), regrip(8.7), lag=dict(head=-.10))


# 端着刚买的热饮。女生：左手托着右肘；低头凑近，两手捧着，闭上眼闻一闻；左脚迈出半步，左手放下来，往左看着街上，笑一下。
# 男生：左手一直插着兜；右脚往后撤开，弯下来吸一口香气；右脚再迈到外边，杯子端低些，抬头往右看着街上。都不喝。
@carry("CupHand", pose="cup_hand", walks=True, talk="cup_hand", arm="R", held=[Take("cup_paper", at=(-.004, -.026, .037))], face=((0, "gentle"), (2.6, "relief"), (5.2, "smile"), (8.4, "gentle")), boy=dict(pocket="L", face=((0, "neutral"), (2.6, "relief"), (5.2, "gentle"), (8.4, "neutral"))))
def cup(b):
    s = b.stand; sniff = pulse((3.2, 3.85), .5, spine=(-1.6, 0, 0), shrug=3, head=(-1.2, 0, 0))
    if b.f:
        g = Grip(.43, .45, .42, .39, .10, 1, -.45); R = Arm("chest", (.104, -.105, .212), (.30, -1, -.38), (-.814, -.013, .581), (-.580, -.034, -.814), g); near = Arm("chest", (.081, -.019, .186), (.45, -1, -.32), (-.857, .040, .515), (-.515, -.110, -.850), g, 5)
        a = s.but(hips=(-.006, -.0085, .002), pelvis=(3, -5, 1.6), spine=(0, -5, -1.6), head=(1, 3, 6), l=Leg(.052, -.036, 22, 0, .02), r=Leg(.036, .060, 0, 0, -.06), R=R, L=Arm("chest", (-.090, -.232, .110), (1, -.9, .1), (-.971, .10, -.215), (.13, .86, -.49), UNDER))
        smell = a.but(hips=(.006, -.008, .000), pelvis=(3, -2, -1), spine=(9, 2, .8), head=(19, 5, 6), l=Leg(.042, -.062, 6, 32, -.20), R=near, L=Arm("chest", (.045, -.108, .165), (.7, -1, -.4), (-.86, .30, .38), (-.20, .80, -.57), Grip(.24, .28, .32, .37, .15, .2, -.5), 5))
        far = a.but(hips=(.010, -.0075, .004), pelvis=(2, -7, -1.6), spine=(-2, -13, 1.4), head=(-4, -30, -4), l=Leg(.048, .050, 8, 0, -.06), r=Leg(.050, -.058, -4, 34, -.24), L=Arm("shoulder", (.125, -.366, .020), (.4, 0, -1), (.04, -1, .12), (-1, .05, -.12), LOOSE))
        return Loop(9.4, [K(0, a), K(1.6, a.add(head=(1, 2, 0))), K(2.1, step(a, smell, "l", .5, L=smell.L.move(x=-.05, y=-.04)), go=True), K(2.8, smell), K(4.5, smell.add(head=(-2, 0, 1))), K(5.0, step(smell, far, "l", .5, R=R, L=PASS), go=True), K(5.7, far), K(7.4, far.add(head=(1, -5, 0))), K(8.0, step(far, a, "l", .5, L=PASS), go=True), K(8.7, a)],
                    alive(.8), feet(a, ("l", 1.8, 2.45, smell.l), ("l", 4.6, 5.15, far.l, Leg(.10, 0, 8, 16, -.1, .03)), ("r", 5.1, 5.6, far.r), ("r", 7.5, 8.0, a.r), ("l", 7.95, 8.5, a.l)), sniff, lag=dict(head=-.10))
    g = Grip(.53, .56, .53, .49, .90, 1, -.45); R = Arm("chest", (.130, -.135, .219), (.30, -1, -.38), (-.731, -.008, .682), (-.682, -.035, -.731), g); near = Arm("chest", (.089, -.023, .188), (.50, -1, -.30), (-.800, .080, .595), (-.590, -.120, -.798), g, 3)
    a = s.but(hips=(-.012, -.001, .000), pelvis=(-1, -4, 2.6), spine=(2, -5, -2), head=(0, -12, 3), R=R, L=POCKET, l=Leg(.126, .066, 28, 13, .34), r=Leg(.092, -.012, 6, 0, .05))
    smell = a.but(hips=(.008, -.004, -.002), pelvis=(4, 3, -.6), spine=(13, 3, .6), head=(19, 8, -4), l=Leg(.104, .020, 10, 0, .08), r=Leg(.124, -.105, 33, 25, .34), R=near, L=POCKET.but(shrug=4))
    far = a.but(hips=(.014, -.001, .006), pelvis=(-1, 3, -2.4), spine=(-1, 8, 2), head=(-6, 26, -3), R=R.move(y=-.037), l=Leg(.104, .020, 8, 0, .05), r=Leg(.146, .084, 38, 10, .42))
    walk = feet(a, ("l", 1.75, 2.2, smell.l), ("r", 2.1, 2.75, smell.r), ("r", 4.6, 5.4, far.r), ("l", 4.6, 5.4, far.l), ("r", 7.4, 7.9, a.r), ("l", 7.9, 8.4, a.l))
    return Loop(9.6, [K(0, a), K(1.7, a.add(head=(1, 3, 0))), K(2.8, smell), K(4.4, smell.add(head=(-2, 0, 1))), K(5.0, far.but(hips=(.014, -.003, .002), spine=(4, 6, 1.4), head=(5, 15, -3)), go=True), K(5.7, far), K(7.3, far.add(head=(1, 6, 0))), K(7.95, a.but(hips=(.004, -.002, .006), pelvis=(-1, 0, 0), spine=(1, 1, 0), head=(-1, 4, 0)), go=True), K(8.6, a)],
                alive(.7), walk, sniff, lag=dict(head=-.10))


# 举着双球冰淇淋。女生：脚尖点在后面，左手翘着；左手在底下接着，歪过头舔一口、再舔一口；踮起脚捧着脸，好吃得缩了缩肩。
# 男生：左手插兜，脚尖打着拍子；左脚往后撤开，伸脖子咬一大口，拿开一点，闭着嘴眯着眼抿；左脚迈到前面踩住，左拳收在腰边一拽：好吃！
@carry("ConeHand", pose="cone_hand", walks=True, arm="R", held=[Take("icecream_cone")], face=((0, "happy"), (2.1, "laugh"), (3.5, "happy"), (4.2, "laugh"), (6.6, "happy")), boy=dict(pocket="L", face=((0, "happy"), (2.0, "excited"), (2.75, "relief"), (4.0, "laugh"), (6.4, "happy"))))
def cone(b):
    s = b.stand; g = Grip(.66, .75, .82, .88, .75, .5, -.45) if b.f else Grip(.78, .86, .90, .92, .75, .5, -.45)
    if b.f:
        R = Arm("chest", (.128, -.070, .150), (.30, -1, -.35), (-.589, .047, .807), (-.796, -.203, -.570), g)
        a = s.but(hips=(-.008, -.007, .004), pelvis=(3, 5, 1.6), spine=(-1, 2, -1.8), head=(-2, 1, 7), l=Leg(.050, .010, 4, 0, -.04), r=Leg(.046, -.066, -4, 34, -.24), R=R, L=Arm("shoulder", (.172, -.335, .030), (.4, .1, -1), (.62, -.74, .25), (-.35, -.90, .05), Grip(.06, .11, .17, .25, .15, .30, -.35), 2))
        lick = a.but(hips=(.008, -.0065, -.002), pelvis=(2, 2, -.9), spine=(9, 4, 1.4), head=(22, 18, 9), l=Leg(.048, -.020, 2, 24, -.22), r=Leg(.050, .036, -2, 0, -.08), R=Arm("chest", (.130, -.015, .108), (.25, -1, -.25), (-.630, .113, .769), (-.750, -.344, -.565), g),
                     L=Arm("chest", (-.040, -.125, .150), (1, -1, -.3), (-.90, .05, .42), (-.10, .93, -.33), Grip(.22, .26, .30, .35, .20, .25, -.45)))
        yum = lick.but(hips=(.006, .012, .008), pelvis=(1, -3, -1), spine=(-4, -4, 1.2), head=(-2, -4, -12), l=Leg(.046, .004, 2, 12, -.10), r=Leg(.044, -.040, -8, 40, -.34), R=R.but(shrug=5), L=Arm("head", (.088, -.066, .134), (.30, -.80, .30), (-.10, .90, -.42), (-.74, -.36, -.56), Grip(.06, .08, .10, .14, .14, .45, -.70), 5))
        return Loop(9, [K(0, a), K(1.3, a.add(head=(1, 3, 0))), K(1.75, step(a, lick, "r", .5, L=PASS), go=True), K(2.3, lick), K(2.75, lick.add(head=(-5, -2, 0), hips=(0, .003, 0), R=(.006, -.008, .008))), K(3.2, lick.add(head=(1, 1, 1))),
                        K(3.75, step(lick, yum, "r", .5, head=(6, 6, 0), R=R, L=Arm("chest", (.070, -.070, .190), (.7, -1, 0), (-.3, .8, .4), (-.8, .2, -.5), SOFT)), go=True), K(4.4, yum), K(6.3, yum.add(head=(1, 2, -2))),
                        K(6.9, step(yum, a, "r", .6, L=PASS), go=True), K(7.5, a)], alive(.8), feet(a, ("r", 1.45, 2.0, lick.r), ("l", 1.95, 2.4, lick.l), ("l", 3.45, 4.2, yum.l), ("r", 3.45, 4.05, yum.r), ("l", 6.55, 7.25, a.l), ("r", 6.5, 7.15, a.r)), pulse((5.0, 5.5), .35, hips=(0, .007, 0), shrug=2), lag=dict(head=-.08))
    R = Arm("chest", (.135, -.060, .150), (.30, -1, -.35), (-.560, .059, .827), (-.814, -.227, -.535), g)
    a = s.but(hips=(.014, -.005, -.002), pelvis=(-1, -8, -2.6), spine=(2, -2, 1.8), head=(-2, 2, -4), R=R, L=POCKET, l=Leg(.094, -.014, 8, 0, .06), r=Leg(.148, .062, 40, -14, .50))
    bite = a.but(hips=(-.010, -.007, -.002), pelvis=(5, -2, .6), spine=(9, 4, -.2), head=(24, 24, 10), l=Leg(.124, -.105, 33, 25, .34), r=Leg(.102, .018, 10, 0, .08), R=Arm("chest", (.136, .007, .101), (.25, -1, -.25), (-.578, .128, .806), (-.781, -.374, -.500), g), L=POCKET.but(shrug=5))
    yes = a.but(hips=(-.012, -.002, .006), pelvis=(-2, 4, 2.6), spine=(-1, 3, -2), head=(-7, 6, 5), l=Leg(.134, .080, 32, 14, .36), r=Leg(.102, .018, 8, 0, .05), L=Arm("chest", (.175, -.235, .120), (.45, -.5, -1), (-.25, .45, .86), (-.95, .05, -.30), GRIPPED, 2))
    beat = (.35, .8, 8.2, 8.65); tap = lambda t: (("r", t - .16, t, replace(a.r, heel=-2)), ("r", t, t + .16, a.r))
    walk = feet(a, *tap(.35), *tap(.8), ("r", 1.3, 1.7, bite.r), ("l", 1.6, 2.15, bite.l), ("r", 3.3, 4.2, yes.r), ("l", 3.4, 4.2, yes.l), ("l", 6.2, 6.7, a.l), ("r", 6.7, 7.15, a.r), *tap(8.2), *tap(8.65))
    return Loop(9, [K(0, a), K(1.3, a.add(head=(1, 3, 0))), K(2.1, bite), K(2.5, bite.add(head=(-10, -3, -1), R=(.010, -.020, .020))), K(3.05, bite.add(head=(-9, -4, 1), hips=(0, .001, 0), R=(.010, -.022, .020))), K(3.5, yes.but(hips=(-.012, -.004, .002), spine=(4, 3, 0), head=(8, 12, 4), L=TO_POCKET), go=True), K(3.9, yes.but(head=(2, 6, 2), L=PASS.but(grip=GRIPPED)), go=True), K(4.4, yes),
                    K(6.1, yes.add(head=(1, 2, 1))), K(6.6, a.but(hips=(.002, -.007, .000), L=PASS), go=True), K(7.0, a.but(L=TO_POCKET), go=True), K(7.6, a)], alive(.7), walk, pulse(beat, .32, head=(2, 0, 0)), pulse((4.85, 5.3), .32, L=(.006, .004, -.055), hips=(0, -.008, 0), spine=(3, 0, 0), head=(4, 0, 0), shrugL=-3), lag=dict(head=-.08))


# 背靠着墙看手机，拇指往上划，背和脚照 moves/post.py 的 Lean。女生：右脚交叉过去脚尖点地，左手托着右肘；换左脚交叉，左手垫到身后，放低手机往左看看街上；又低头看，看到好笑的，手背抵着嘴笑。
# 男生：右脚蹬着墙，左手插兜；脚放下来交叉着，抬头往街那头看；左手托着肘接着看，笑了一下，再把脚蹬回去。
@carry("LeanPhone", pose="lean_phone", wall=.2, on=("wall",), held=[CELL], face=((0, "neutral"), (5.6, "laugh"), (7.6, "smile"), (9.2, "neutral")), boy=dict(pocket="L", face=((0, "neutral"), (5.9, "grin"), (8.6, "neutral"))))
def lean(b):
    swipe = pulse((.7, 1.5, 6.5, 9.2), .35, gripR=(0, 0, 0, 0, .25, .12, 0)); hold = lambda at, elbow, fingers, palm: Arm("chest", at, elbow, fingers, palm, UNDER)
    if b.f:
        R = Arm("chest", (.140, -.090, .215), (.15, -1, .25), (-.38, .62, .69), (-.78, .20, -.59), CLASP); over = Leg(.02, .250, 8, 20, 0, .024)      # 从另一只脚的脚尖前面绕过去
        a = Pose(hips=(-.018, -.022, -.036), pelvis=(-10, 4, 1), spine=(-9, 2, -.6), head=(9, 6, 5), l=Leg(.024, .115, 8), r=Leg(-.082, .200, -4, 34, -.24), R=R, L=hold((-.084, -.232, .124), (1, -.88, .13), (-.971, .051, -.235), (.178, .813, -.555)))
        look = a.but(hips=(.042, -.024, -.036), pelvis=(-10, -3, -1), spine=(-6, -4, .6), head=(4, -26, -5), l=Leg(-.114, .200, -4, 34, -.24), r=Leg(.058, .115, 0), R=R.but(at=(.140, -.155, .215), fingers=(-.55, .38, .74), palm=(-.72, .35, -.60)), L=Arm("root", (.105, .882, -.150), (1, 0, .1), (-.72, -.69, 0), (0, 0, -1), LAP))
        fun = look.but(hips=(.010, -.024, -.036), pelvis=(-10, 3, -.8), spine=(-8, 5, .8), head=(9, 10, 9), l=Leg(.024, .115, 4, 28, -.24), r=Leg(.060, .085, 18), R=R.but(at=(.166, -.108, .205), shrug=5), L=Arm("head", (.072, -.050, .112), (.7, -1.3, 0), (-.90, .40, -.12), (0, -.28, -.96), Grip(.34, .40, .47, .54, .45, .9, -.4), 7))
        up = Arm("chest", (.060, -.130, .200), (.8, -1, 0), (-.60, .60, .50), (-.50, .10, -.85), SOFT)
        low = Arm("chest", (.080, -.270, .195), (1, -.9, .2), (-.70, -.05, .70), (-.35, -.30, -.90), SOFT); side = Arm("root", (.232, .925, -.040), (1, 0, -.6), (-.10, -1, .10), (-.95, 0, -.25), LOOSE); rim = Arm("root", (.182, .905, -.133), (1, 0, -.2), (-.62, -.78, -.05), (-.15, 0, -1), LAP)      # 从胯边绕到身后
        return Loop(10, [K(0, a), K(2.2, a.add(head=(1, 1, 0))), K(2.52, step(a, look, "r", .26, L=low), go=True), K(2.86, step(a, look, "r", .60, L=side), go=True), K(3.12, step(a, look, "r", .86, L=rim), go=True), K(3.4, look), K(4.7, look.add(head=(0, 8, 1))), K(4.9, step(look, fun, "l", .10, L=rim), go=True), K(5.1, step(look, fun, "l", .26, L=side), go=True), K(5.33, step(look, fun, "l", .48, L=low), go=True), K(5.58, step(look, fun, "l", .72, L=up), go=True), K(6.0, fun), K(7.3, fun.add(head=(-1, 1, 1))),
                         K(7.9, a.but(hips=(.000, -.022, -.036), head=(9, 8, 6), L=up), go=True), K(8.7, a)], alive(.6), swipe, feet(a, ("r", 2.0, 2.7, look.r, over), ("l", 2.65, 3.4, look.l, over), ("l", 4.75, 5.45, fun.l, over.but(z=.22, heel=30)), ("r", 5.35, 5.8, fun.r), ("l", 7.3, 7.7, a.l), ("r", 7.7, 8.5, a.r, over)),
                    pulse((6.15, 6.5), .25, shrug=2, spine=(1.2, 0, 0)), lag=dict(head=-.10))
    R = Arm("chest", (.145, -.100, .200), (.55, -1, -.35), (-.38, .62, .69), (-.78, .20, -.59), CLASP); tuck = POCKET.but(at=(.130, .012, .030), elbow=(1, .05, -.45), fingers=(-.60, -1, .10), palm=(-1, .10, -.70), grip=replace(POCKET.grip, thumb=.9, thumb_in=1.3)); mouth = TO_POCKET.but(elbow=(1, .1, -.3)); over = Leg(.12, .30, 10, 30, .3, .06)      # 手绕开身后的墙，脚从另一只脚的脚尖前面跨过去
    a = Pose(hips=(0, -.030, -.062), pelvis=(-7, -4, 0), spine=(-4, 0, 0), head=(12, 3, -3), l=Leg(.045, .140, 14, 0, .08), r=Leg(.085, -.246, 8, 86, .18, .230), R=R, L=tuck)
    look = a.but(hips=(-.044, -.034, -.062), pelvis=(-7, 3, 0), spine=(-4, 5, 0), head=(-2, 28, 3), r=Leg(-.145, .178, 8, 34, .1), R=R.but(at=(.170, -.190, .195), fingers=(-.45, .30, .84), palm=(-.78, .42, -.46)))
    fun = look.but(pelvis=(-7, -1, 0), spine=(-4, -3, 0), head=(11, -2, -5), R=R.but(at=(.140, -.090, .215), elbow=(.15, -1, .25), shrug=2), L=hold((-.103, -.240, .136), (1, -.68, .41), (-.940, .138, -.312), (.321, .670, -.670)))
    return Loop(10, [K(0, a), K(1.7, a.add(head=(1, 1, 0))), K(2.35, step(a, look, "r", .5, R=R.but(at=(.158, -.145, .198), fingers=(-.42, .46, .78), palm=(-.78, .31, -.54))), go=True), K(3.1, look), K(4.6, look.add(head=(0, -8, -1))),
                     K(5.0, look.but(head=(2, 12, 0), L=mouth), go=True), K(5.35, fun.but(head=(6, 4, -3), L=PASS), go=True), K(5.9, fun), K(7.4, fun.add(head=(1, 1, -1))), K(7.85, step(fun, a, "r", .4, R=R, L=PASS), go=True), K(8.25, step(fun, a, "r", .75, R=R, L=mouth), go=True), K(8.9, a)],
                alive(.6), swipe, feet(a, ("r", 1.75, 2.8, look.r, over), ("r", 7.5, 8.6, a.r, over)), pulse((6.2, 6.5, 6.8), .2, shrug=2.5, spine=(1, 0, 0)), lag=dict(head=-.10))
