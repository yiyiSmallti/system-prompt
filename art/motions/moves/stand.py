"""站着：大家共用的六样，女生男生各一份。没有自己一套动作的街坊和同学都用它们，一条街上几十个人同时在演，所以平常、动得少。
脚从 b.stand 那两处起（抱胳膊的另站一副）；换重心就抬脚挪一步，每段挪法不一样。看手机、打电话走路时只借上半身，样子不靠腿。"""
from k import *

EASY = Grip(.16, .20, .24, .28, .60, .10, -.60)      # 垂着的手：手指并着，拇指收到掌边
SHOW = Grip(.08, .12, .17, .23, .16, .30, -.55)      # 说话时摊开的手
HUG = Grip(.20, .24, .28, .32, .20, .45, -.65)       # 搭在胳膊外面，四指顺着袖子弯
CUP = Grip(.28, .34, .40, .46, .25, .50, -.40)       # 从底下兜住胳膊肘
CASE = Grip(.19, .25, .295, .335, .30, .75)          # 拿手机：四指斜着绕过背面，拇指悬在屏幕上
HELD = replace(CELL, at=(-.0387, .0241, .0262), turn=(-27.5, 154.9, -43.9))      # 各人自己的手机斜搁在手里，配 CASE；平贴着手掌放的，手指一弯就从屏幕里穿出来
POCKET = Arm("hips", (.108, .022, .006), (.8, .1, -1), (-.04, -1, .16), (-1, 0, .10), Grip(.55, .60, .65, .70, .55, .9), 2)      # 男生插兜，整只手藏在裤子里面，左右手都能用
TO_POCKET = Arm("hips", (.176, .085, .070), (.8, .1, -1), (-.42, -1, -.10), (-.85, .30, -.45), Grip(.22, .27, .32, .38, .30, .7, -.35), 3)      # 手到兜口：指尖朝里，正要往下滑

def both(name, **k): return move(name, sex="fm", who=("crowd_girl_b", "crowd_boy_a"), **k)
def up(b):
    """这一组站着的底子：脚和身子照 b.stand，膝盖伸直；两手垂着，一前一后不成对：女生右手贴着裙子前面，男生左手在腿前、右手在腿侧。"""
    s = b.stand
    if b.f: return s.but(hips=(-.010, -.0065, .003), L=s.L.but(at=(.084, -.374, .016), fingers=(-.03, -1, .12), palm=(-1, 0, -.20), grip=EASY), R=s.R.but(at=(.048, -.346, .142), fingers=(-.20, -1, .22), palm=(-.60, 0, -.80), grip=EASY))
    return s.but(hips=(.008, -.0055, .010), pelvis=(-1, -6, -1.6), spine=(4, 3, 1.2), head=(1, 3, -2), L=s.L.but(at=(.066, -.369, .072), fingers=(-.07, -1, .30), palm=(-.92, 0, -.45), grip=EASY), R=s.R.but(at=(.060, -.377, -.004), fingers=(-.02, -1, .04), palm=(-1, 0, -.15), grip=EASY))
def way(a, b, k, fingers):
    """手从 a 到 b（都从胸前量）的半路：手腕走了 k，手还拖在后面，手指朝 fingers。"""
    return b.but(at=tuple(p + (q - p) * k for p, q in zip(a.at, b.at)), fingers=fingers, palm=a.palm, grip=EASY)
def step(p, q, leg, k=.6, **more):
    """从 p 到 q 挪一只脚（leg 是 "l" 或 "r"）的半路：身子走了 k，那只脚离地。手照 p，另写的用 more。"""
    a, c = getattr(p, leg), getattr(q, leg); mid = lambda n: tuple(x + (y - x) * k for x, y in zip(getattr(p, n), getattr(q, n)))
    return p.but(**{**{n: mid(n) for n in ("hips", "pelvis", "spine", "head")}, leg: Leg((a.x + c.x) / 2, (a.z + c.z) / 2, (a.yaw + c.yaw) / 2, 5, (a.knee + c.knee) / 2, .030), **more})


# 站着等人。女生：左手横过来搭着右胳膊，左脚退到身后点着，往旁边看；换到左腿上，伸出右脚看鞋尖，脚跟支着地左右摆两下，手指捻着裙边。
# 男生：左手插兜，右脚跨开半步往旁边看；伸出右脚低头看，磕两下地；换成右手插兜，抬头看看天。
@both("Stand")
def stand(b):
    s = up(b)
    if b.f:
        hold = Arm("chest", (-.140, -.176, .106), (1, -.8, 1.2), (-.95, .35, -.58), (.85, .02, -.80), Grip(.34, .36, .38, .40, .40, .10, -.70))
        side = s.but(hips=(.012, -.0065, .004), pelvis=(3, -4, -1.8), spine=(0, -7, 1.4), head=(0, -30, -4), l=Leg(.040, -.070, 6, 34, -.20), r=s.r.but(heel=0), L=hold, R=s.R.but(at=(.060, -.362, .104), fingers=(-.08, -1, .20)))
        back = side.add(head=(2, 9, 1), spine=(0, 2, 0)); mid = side.but(hips=(0, -.0065, 0), pelvis=(3, 0, -.4), spine=(1, -3, .2), head=(7, -4, 0), l=s.l)
        toe = mid.but(hips=(-.008, -.0065, -.012), pelvis=(4, 3, 1.4), spine=(3, 2, -1), head=(13, 9, -3), r=Leg(.085, .150, 14, -15, -.04), R=Arm("shoulder", (.062, -.352, .118), (.45, 0, -1), (-.10, -1, .10), (-.75, .10, -.66), Grip(.36, .42, .50, .58, .42, .80, -.35)))
        def swing(yaw): a = math.radians(yaw); return toe.but(r=toe.r.but(x=.0475 + .155 * math.sin(a), z=-.0004 + .155 * math.cos(a), yaw=yaw), head=(13, 9 + yaw * .12, -3))
        around = Arm("chest", (.070, -.290, .180), (.8, -.8, -.6), (-.55, -.75, .35), (-.6, .2, -.8), EASY)      # 左手从裙子前面绕过去
        return Loop(12, [K(0, s), K(.4, s.add(head=(0, 2, -1))), K(1.0, step(s, side, "l", L=around, head=(1, -14, -1)), go=True), K(1.9, side), K(3.3, side.add(head=(0, -3, 0))), K(4.0, back), K(5.0, back.add(head=(0, -1, 1))), K(5.45, step(back, mid, "l", .5), go=True), K(5.85, mid, go=True), K(6.25, step(mid, toe, "r"), go=True), K(6.8, toe),
                         K(7.3, swing(32)), K(7.7, swing(2)), K(8.1, swing(28)), K(8.6, toe), K(9.7, toe.add(head=(-1, 2, -1))), K(10.3, step(toe, s, "r", .5), go=True), K(10.85, s.but(L=around, head=(3, -3, 1)), go=True), K(11.6, s)],
                    alive(), pulse((8.9, 9.3), .3, R=(.010, .004, .018), head=(2.5, 0, 0)), pulse(10.4, 1.0, shrug=3), lag=dict(head=-.12, arms=.14, grips=.20))
    side = s.but(hips=(-.014, -.003, .034), pelvis=(-1, 3, 1.8), spine=(4, 7, -1.4), head=(0, 30, 4), L=POCKET, r=Leg(.120, .030, 22, 10, .20))
    toe = side.but(hips=(-.012, -.004, .026), pelvis=(0, 2, 1.4), spine=(6, 3, -1), head=(13, 8, -3), r=Leg(.100, .130, 16, -16, .10)); tap = toe.but(r=toe.r.but(heel=-4))
    sky = s.but(hips=(.010, -.006, .006), pelvis=(-1, -5, -1.2), spine=(2, -4, 1), head=(-8, -14, -5), R=POCKET)
    return Loop(11, [K(0, s), K(.2, s.add(head=(1, -1, 0))), K(.7, s.but(L=TO_POCKET, head=(4, -4, 0)), go=True), K(1.3, s.but(L=POCKET, head=(1, 6, 1))), K(1.75, step(s.but(L=POCKET), side, "r", head=(0, 20, 3)), go=True), K(2.3, side), K(3.8, side.add(head=(1, 4, -1))), K(4.25, step(side, toe, "r", head=(8, 16, 0)), go=True), K(4.8, toe), K(5.3, toe.add(head=(-1, 1, 0))), K(5.45, tap), K(5.62, toe), K(5.80, tap), K(6.0, toe),
                     K(6.7, toe.add(head=(-1, -2, 1))), K(7.15, step(toe, sky, "r", L=TO_POCKET, head=(3, -1, -1)), go=True), K(7.6, sky.but(R=TO_POCKET, head=(0, -7, -2)), go=True), K(8.1, sky), K(9.6, sky.add(head=(1, -3, 0))), K(10.2, sky.but(R=TO_POCKET, head=(1, -6, -2)), go=True), K(10.8, s)],
                alive(), pulse(8.9, 1.1, shrug=5, head=(-1.5, 0, 0)), lag=dict(head=-.12, arms=.10, grips=.16))


# 站着说话，眼睛看着对面。三处开口（全长的 0、.27、.64）两手都收着。女生：右手往旁边一托、换条腿两手从小到大比个大小、手贴着胸口说自己，左手平时搭在裙子前面；男生左手一直插兜，右手往前递、横着切两下、绕到后脖子上不好意思地揉一揉。
@both("Talk", pose="chat talk", rest="Stand", say="Talk")
def talk(b):
    if b.f:
        s = up(b).but(head=(0, 1, 3), L=Arm("chest", (.040, -.298, .150), (.7, -1, -.4), (-.85, -.50, .25), (-.20, -.18, -1), Grip(.14, .16, .18, .20, .25, .60, -.55)), R=Arm("chest", (.070, -.280, .177), (.7, -1, -.4), (-.85, -.55, .25), (-.25, .06, -1), Grip(.14, .17, .21, .26, .25, .60, -.50)))
        one = s.but(hips=(-.012, -.0065, .004), spine=(1, 3, -1), head=(0, -3, 5), R=Arm("chest", (.142, -.150, .205), (0, -1, -.3), (.50, .40, .78), (-.25, 1, -.10), SHOW))
        two = s.but(hips=(.010, -.0065, .008), pelvis=(3, 2, -1.4), spine=(2, -2, 1), head=(2, 2, -3), l=s.l.but(heel=16, knee=-.18), L=Arm("chest", (.074, -.180, .215), (.7, -1, -.2), (-.10, .55, .85), (-.95, .25, -.10), SHOW), R=Arm("chest", (.068, -.150, .225), (.7, -1, -.2), (-.10, .70, .75), (-.95, .20, -.05), SHOW))
        big = two.add(L=(.057, .004, 0), R=(.062, .008, 0), head=(-3, 0, 1))
        me = s.but(hips=(-.014, -.007, .004), pelvis=(3, 3, 1.6), spine=(0, 1, -1.8), head=(3, -4, 5), r=Leg(.036, -.098, 5, 32, -.13), L=s.L.move(z=.008), R=Arm("chest", (.045, -.125, .135), (.8, -1, -.1), (-1, .45, 0), (-.05, -.10, -1), Grip(.12, .14, .17, .21, .20, .50, -.55)))
        beat, turn_ = dict(R=(.004, -.020, .012)), step(s, me, "r", R=way(s.R, me.R, .62, (-.95, -.05, .20)))
        rise = one.but(R=way(s.R, one.R, .62, (-.20, .10, .95))), two.but(R=way(s.R, two.R, .62, (-.60, -.05, .80)), L=way(s.L, two.L, .62, (-.60, -.05, .80)))
        mid = [K(3.10, two), K(3.36, two.add(L=(-.004, 0, 0), R=(-.004, 0, 0), head=(1, 0, 0))), K(3.76, big, "out"), K(4.05, big.add(L=(0, -.010, .004), R=(0, -.010, .004), head=(3, 0, 0))), K(4.45, big)]
        last = [K(5.28, s.add(head=(-1, 0, 1), R=(0, -.004, 0))), K(5.62, turn_, go=True), K(6.02, me), K(6.30, me.add(head=(4, 0, 0))), K(6.58, me), K(7.05, me.add(head=(-1, 1, 1))), K(7.42, turn_.but(head=(1, 0, 3)), go=True)]
    else:
        s = up(b).but(L=POCKET, head=(1, 2, -2)); low = s.R.move(x=.115)      # 垂着的手是从肩上量的，换成从胸前量
        one = s.but(hips=(.002, -.0055, .014), spine=(6, 1, .4), head=(0, -2, 3), R=Arm("chest", (.175, -.180, .215), (0, -1, -.45), (.45, .32, .82), (-.55, 1, -.15), SHOW))
        two = s.but(hips=(-.004, -.0055, .010), spine=(5, 5, .4), head=(1, 3, -3), R=Arm("chest", (.095, -.130, .225), (.9, -1, -.1), (-.80, .42, .45), (-.55, -.25, -.80), Grip(.05, .05, .06, .07, .20, .80, -.75)))
        big = two.but(head=(4, 3, -3), R=two.R.but(at=(.099, -.188, .240), fingers=(-.82, .10, .55), palm=(-.58, -.20, -.78)))
        me = s.but(hips=(.012, -.0080, .002), pelvis=(-1, -6, -1.4), spine=(2, -3, 1), head=(4, -8, -5), l=Leg(.120, .090, 26, 0, .20), R=Arm("head", (.092, -.012, -.050), (1, .42, -.05), (-.80, .10, -.55), (-.62, -.10, .78), Grip(.34, .38, .42, .46, .25, .2), 5))
        down = step(s, me, "l", .35, R=Arm("chest", (.300, -.250, .110), (.6, -.6, -1), (.15, -.45, .85), (-.95, -.25, -.05), EASY, 1)); off = step(s, me, "l", .8, R=Arm("chest", (.292, .092, .045), (1, -.55, 0), (-.40, 1, -.30), (-.90, -.10, .40), EASY, 3))      # 手从身侧绕上去，原路下来
        beat, rise = dict(R=(.004, -.018, .012)), [p.but(R=way(low, p.R, .62, v)) for p, v in ((one, (-.05, -.30, .95)), (two, (-.35, -.25, .90)))]
        mid = [K(3.10, two), K(3.34, big, "out"), K(3.62, two), K(3.86, big, "out"), K(4.40, big.add(R=(.003, .008, 0), head=(-1, 0, 0)))]
        last = [K(5.18, s.add(head=(-1, 0, 1), R=(0, -.004, 0))), K(5.46, down, go=True), K(5.80, off, go=True), K(6.26, me), K(6.48, me.add(head=(2, -2, -1), R=(.004, .018, -.006))), K(6.64, me.add(R=(-.002, -.010, .004))), K(6.80, me.add(head=(-1, 1, 1))), K(7.18, me.but(R=off.R, head=(2, -5, -2)), go=True), K(7.48, down.but(head=(1, -1, -2)), go=True)]
    return Loop(8, [K(0, s), K(.18, s.add(head=(-1, 0, 0), R=(0, -.004, 0))), K(.52, rise[0], go=True), K(.92, one), K(1.16, one.add(head=(3, 0, 0), **beat)), K(1.42, one), K(1.62, one.add(R=(.006, -.004, 0))), K(2.12, s), K(2.36, s.add(head=(1, 0, -2), R=(0, -.004, 0))), K(2.70, rise[1], go=True), *mid, K(5.06, s), *last, K(7.84, s)], alive(.7))


# 排队：女生两手叠着搭在裙子上，踮起脚往左边探头看看前面还有几个，落下来把右脚收到身后，低头看手，食指点两下；男生右手握着左手腕搭在皮带前，往右边探头，看完叹口气，右脚跨开半步，抬头看看招牌。
@both("Queue", pose="queue clasp wait")
def queue(b):
    if b.f:
        s = up(b).but(head=(1, 3, -3), L=Arm("hips", (.044, .074, .164), (1, .1, -.5), (-.56, -1, .36), (-.04, .16, -1), Grip(.10, .14, .18, .22, .25, .5, -.75), 4), R=Arm("hips", (.040, .084, .192), (1, .1, -.5), (-.46, -1, .34), (-.06, .16, -1), Grip(.10, .16, .22, .28, .2, .4, -.75), 4))
        peek = s.but(hips=(-.012, .027, .010), pelvis=(2, 2, -1), spine=(-1, -7, -3.5), head=(-6, -14, -9), l=s.l.but(heel=22), r=s.r.but(heel=25)).add(L=(0, .010, 0), R=(0, .010, 0))
        other = s.but(hips=(-.016, -.008, .006), pelvis=(3, 6, 2), spine=(0, 2, -1.8), head=(12, 3, 3), r=Leg(.032, -.100, 3, 34, -.14)); more = [pulse((7.75, 8.12), .22, gripR=(-.30, -.10, 0, 0, 0, 0, 0), head=(1.5, 0, 0))]
    else:
        s = up(b).but(head=(1, -3, 2), L=Arm("hips", (.040, .065, .134), (.45, -.4, -1), (-.70, -.95, .26), (-.20, .10, -1), Grip(.20, .25, .30, .36, .25, .60, -.50)), R=Arm("hips", (.068, .101, .172), (.7, -.6, -.6), (-.90, -.70, .42), (-.06, .20, -1), Grip(.33, .34, .29, .25, .35, .35, -.40)))
        peek = s.but(hips=(.010, -.004, .012), pelvis=(-1, -3, 1.5), spine=(4, 10, 4), head=(-3, 19, 10), l=s.l.but(heel=12))
        other = s.but(hips=(-.014, -.004, .034), pelvis=(-1, 3, 1.8), spine=(3, 0, -1.2), head=(-7, -12, -4), r=Leg(.120, .030, 22, 10, .20)); more = []
    return Loop(11, [K(0, s), K(1.45, s.add(head=(0, -2, 1))), K(1.85, s.add(hips=(0, -.008, 0), head=(2, -4, 0))), K(2.55, peek.add(hips=(0, .003, 0))), K(2.95, peek), K(3.5, peek.add(head=(1, -4 if b.f else 4, 0))), K(4.2, peek.add(head=(0, 1, 0))), K(4.85, s.add(hips=(0, -.008, 0), head=(3, 0, 0))), K(5.25, s), K(6.1, s.add(head=(1, 2, 0))), K(6.5, step(s, other, "r"), go=True), K(7.0, other), K(8.9, other.add(head=(-1, 3, -1))), K(9.45, step(other, s, "r"), go=True), K(10.1, s)],
                alive(.8), pulse(5.3, 1.1, shrug=3 if b.f else 6), *more, lag=dict(head=-.10))


# 抱着胳膊等：两条小臂真的叠着，右手搭在左上臂外面，左手夹在里头。手指敲两下，换条腿，抬头看看，再低下来。
@both("Fold", pose="fold foldarms")
def fold(b):
    if b.f:
        s = up(b).but(hips=(.014, -.0065, 0), pelvis=(2, -6, -1.6), spine=(-1, -3, 1.2), head=(2, -6, 4), l=Leg(.056, .080, 18, 0, -.02), r=Leg(.046, -.010, 6, 0, -.08),
                      R=Arm("chest", (-.125, -.104, .170), (1, -.9, .3), (-1, .24, -.62), (.80, -.25, -.85), HUG), L=Arm("chest", (-.030, -.176, .130), (1, -1, .2), (-1, .12, -.45), (.30, .10, -1), CUP))
        look = s.but(hips=(-.006, -.0075, -.014), pelvis=(1, 2, 1.6), spine=(-3, 1, -1.4), head=(-7, 12, -4), l=Leg(.050, -.050, 14, 0, -.04), r=Leg(.046, -.010, 6, 16, -.22))
    else:
        s = up(b).but(hips=(.004, -.0055, -.004), pelvis=(-1, -4, -1), spine=(-1, 3, .6), head=(3, -5, -3), l=Leg(.115, .085, 24, 0, .16), r=Leg(.100, -.026, 14, 0, .08),
                      R=Arm("chest", (-.122, -.100, .182), (1, -.9, .3), (-1, .26, -.60), (.85, -.28, -.72), HUG), L=Arm("chest", (-.034, -.175, .150), (1, -1, .2), (-1, .12, -.45), (.30, .10, -1), CUP))
        look = s.but(hips=(-.008, -.006, 0), pelvis=(-1, 2, 1), spine=(-3, 1, -.6), head=(-7, 10, 4), l=Leg(.140, -.010, 30, 0, .20))
    return Loop(10, [K(0, s), K(2.7, s.add(head=(1, 2, -1))), K(3.2, step(s, look, "l"), go=True), K(3.8, look), K(6.1, look.add(head=(1, 4, 0))), K(6.7, step(look, s, "l"), go=True), K(7.3, s.add(head=(2, 2, 1))), K(8.7, s.add(head=(1, -2, 0)))], alive(.8), pulse((1.30, 1.62), .24, gripR=(-.18, -.12, -.05, 0, 0, 0, 0)), pulse(4.6, 1.2, shrug=-2.5), pulse(7.4, 1.1, shrug=3), lag=dict(head=-.10))


# 低头看手机：右手拿着，拇指往上划两下、停下来看，换只脚，手机凑近一点再划。女生左手兜着右肘，男生左手插兜。
@both("Phone", pose="phone", held=[HELD], walks=True)
def phone(b):
    if b.f:
        s = up(b).but(spine=(3, 0, -1), head=(14, 3, 3), R=Arm("chest", (.080, -.130, .235), (.55, -1, -.35), (-.62, .55, .60), (-.45, .50, -.80), CASE), L=Arm("chest", (-.036, -.224, .136), (1, -.9, .2), (-1, .06, -.30), (.05, 1, -.85), CUP))
        near = s.but(hips=(.010, -.0045, .006), pelvis=(3, -2, -1.6), spine=(1, -3, 1), head=(13, -3, -3), l=Leg(.036, -.068, 6, 32, -.18)).add(R=(-.002, .008, -.010)); leg = "l"
    else:
        s = up(b).but(spine=(5, 3, .6), head=(14, 2, -2), R=Arm("chest", (.095, -.110, .245), (.55, -1, -.35), (-.62, .55, .60), (-.45, .50, -.80), CASE), L=POCKET)
        near = s.but(hips=(-.014, -.004, .032), pelvis=(-1, -1, 1.8), spine=(4, 2, -1.4), head=(12, 5, 3), r=Leg(.120, .030, 22, 10, .20)).add(R=(.002, .008, -.012)); leg = "r"
    return Loop(9, [K(0, s), K(3.3, s.add(head=(1, 0, -1))), K(3.8, step(s, near, leg), go=True), K(4.4, near), K(7.1, near.add(head=(1, 1, 1))), K(7.6, step(near, s, leg), go=True), K(8.2, s)], alive(.7), pulse((.7, 1.25, 2.6, 5.4, 5.95), .32, gripR=(0, 0, 0, 0, .25, .10, 0), R=(0, -.004, 0), head=(1, 0, 0)))


# 打电话：手机贴着右耳，听着点两下头；说到一半转开看别处。女生右脚往旁边迈开、身子靠到左腿上，托着右肘的左手松开往旁边比划一下再托回去；男生左脚朝那边打开，抬头想一想，左肩耸一下，左手一直插兜。
@both("Call", pose="call", held=[HELD], walks=True)
def call(b):
    ear = Arm("head", (.084, -.090, .078), (.15, -1, .40) if b.f else (.05, -1, .45), (.42, .88, -.20), (-.84, .44, .28), CASE)
    if b.f:
        s = up(b).but(spine=(0, -3, -1.2), head=(2, -7, 5), R=ear, L=Arm("chest", (-.064, -.182, .146), (1, -.9, .2), (-1, .10, -.35), (.05, 1, -.85), CUP))
        away = s.but(hips=(-.008, -.0080, .010), pelvis=(2, 1, 2), spine=(-1, -7, -2.2), head=(-2, -22, 3), r=Leg(.080, .065, 6, 0, -.12)); leg = "r"
        say = away.but(L=Arm("chest", (.205, -.140, .160), (.10, -1, -.45), (.55, .38, .74), (-.35, 1, -.10), SHOW)); beat = say.add(L=(.006, -.022, .010), head=(3, 2, 0)); loose = say.but(L=way(s.L, say.L, .6, (-.70, -.05, .70)))
    else:
        s = up(b).but(spine=(3, 3, .6), head=(2, 6, 4), R=ear, L=POCKET)
        away = s.but(hips=(.010, -.0055, .006), pelvis=(-1, -8, -1.2), spine=(1, -8, .8), head=(-6, -20, 3), l=Leg(.128, .060, 38, 0, .30)); leg = "l"
        say = loose = away.add(head=(1, 2, -1)); beat = say.add(head=(-3, -3, 0), shrugL=8, L=(.004, .004, 0))
    return Loop(10, [K(0, s), K(3.0, s.add(head=(0, -2, 0))), K(3.55, step(s, away, leg), go=True), K(4.2, away), K(4.6, loose, go=True), K(5.05, say), K(5.36, beat), K(5.68, say), K(6.4, say.add(head=(1, 2, 1))), K(6.95, step(say, s, leg, L=loose.L), go=True), K(7.6, s), K(8.8, s.add(head=(1, 1, 0)))], alive(.7), pulse((1.0, 1.42, 8.2), .4, head=(4, 0, 0)))
