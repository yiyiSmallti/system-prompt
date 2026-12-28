"""街坊干活：老师、店员、保洁、园丁、站务员、保安。做熟了的人不费多余的劲，手快，身子稳，中间会歇一口气、看一眼。"""
from k import *
from k.skel import V, replace, turn, unit

CHALK = Take("chalk")
REST = Grip(.34, .42, .50, .58, .40, .7, -.5)
BACK = dict(f=Arm("hips", (.058, .080, -.134), (1, -.10, -.05), (-1, -.22, 0), (.03, .1, -1), REST), m=Arm("hips", (.070, .075, -.112), (1, -.10, -.35), (-.97, -.22, -.06), (-.05, .1, -1), Grip(.50, .56, .62, .68, .40, .7, -.8)))      # 一只手背在腰后，手背贴着腰


def _grab(b, held, p, up, face, elbow, grip, at=(0, 0, 0), shrug=0):
    """握着道具的手：道具身上的 at 这一点落在 p（从脚底中点量，x 朝她右边），道具的竖轴朝 up、正面朝 face，手腕倒推出来。"""
    def axes(y, z): y = unit(V(*y)); z = unit(V(*z) - y * float(np.dot(V(*z), y))); return np.stack([np.cross(y, z), y, z], 1)
    A = axes(up, face); H = A @ np.stack([turn(euler(*held.turn), e) for e in np.eye(3)]); w = V(*p) - A @ V(*at) - H @ (V(*held.spot(b.sex)) + V(0, .085, .012))
    m = lambda v: (round(float(v[0]) * (-1 if held.hand == "L" else 1), 4), round(float(v[1]), 4), round(float(v[2]), 4))
    return Arm("root", m(w), elbow, m(H[:, 1]), m(H[:, 2]), grip, shrug)


def _write(*spans):
    """写字的手：在这几段时间里，粉笔尖上下左右划着小笔画，笔画之间离开黑板一点。"""
    def f(t, T):
        for a, z in spans:
            if a < t < z:
                k, u = min(1, (t - a) / .10, (z - t) / .10), (t - a) * 2 * math.pi
                return dict(R=(k * .007 * math.sin(u * 2.7), k * (.013 * math.sin(u * 2.1 + .8) + .006 * math.sin(u * 4.3)), -k * .009 * max(0, math.sin(u * 2.7 + 1.2))), head=(k * .5 * math.sin(u * .8), 0, 0))
        return {}
    return f


def _side(p, dx, l=1, r=1):
    """整个人往右挪 dx，l、r 是两只脚各跟过去几成；脚没跟上的时候身子低一点，腿才够得着。"""
    e = dx * max(abs(1 - l), abs(1 - r)); return p.add(hips=(dx, -1.2 * e * e, 0), l=dict(x=-dx * l), r=dict(x=dx * r))


# 写板书：一笔一画写半行，点上句号，退半步歪头看一眼，满意了凑上去写第二行；写完粉笔还点在字上，回过身看底下跟上没有。左手一直背在腰后；退开时女老师的粉笔停在肩边，男老师的垂在腿边；回身是连脚带人一起转。
@move("WriteBoard", sex="fm", pose="write_board", who=("crowd_girl_a", "crowd_boy_a"), on=("board",), held=[CHALK], face=((0, "focus"), (4.0, "think"), (5.2, "smile"), (6.5, "focus"), (9.4, "neutral")))
def write_board(b):
    f, G, back = b.f, b.grip("chalk"), BACK[b.sex]
    def pen(x, y, off=0): return _grab(b, CHALK, (x, y, .46 - off), (.17, -.42, -.89), (.48, -.75, .45), (.35, -1, -.1), G, (0, -.024, 0), 2)
    near = b.stand.but(hips=(-.010, -.003, .136) if f else (.006, -.0055, .138), pelvis=(3, -6, 1) if f else (0, -8, 0), spine=(-1, -11, 0) if f else (3, -13, 0), head=(-3, 24, 5) if f else (-2, 24, 3), L=back, R=pen(.14, 1.47),
                       l=Leg(.046, .105, 10, 9, -.08) if f else Leg(.098, .176, 14, 0, .14), r=Leg(.046, .185, 6) if f else Leg(.096, .100, 16, 3, .08))
    def at(x, y, off=0): u = (x - .14) / .16; return near.but(R=pen(x, y, off)).add(spine=(0, 7 * u, 0), head=((1.47 - y) * 60, 13 * u, 0), hips=(.030 * u, 0, 0))
    far = b.stand.but(hips=(-.010, -.0035, -.030) if f else (.006, -.0055, -.014), pelvis=(1, 6, 0) if f else (-1, -4, 0), spine=(-3, 8, 0) if f else (0, 6, 0), head=(-5, 6, -9) if f else (-5, -6, 7), L=back,
                      R=Arm("chest", (.262, -.080, .140), (.45, -1, -.35), (.10, .92, .38), (-.80, .12, .58), G) if f else Arm("hips", (.208, .024, .055), (.45, -.3, -1), (-.08, -.95, .30), (-.93, .05, -.20), G),
                      l=Leg(.046, .010, 7, 6, -.10) if f else Leg(.104, -.046, 18, 0, .16), r=Leg(.050, -.045, 14) if f else Leg(.092, .022, 10, 0, .08))
    one, two = ("r", "l") if f else ("l", "r"); out = Arm("chest", (.262, -.020, .225), (.4, -1, -.4), (-.05, .90, .45), (-.85, -.10, .50), G) if f else Arm("chest", (.200, -.020, .235), (.4, -1, -.4), (-.30, .80, .50), (-.85, -.40, .15), G); low = out.move(y=-.120, z=-.050) if f else Arm("hips", (.232, .075, .165), (1, -.3, -.7), (-.15, -.66, .74), (-.93, -.10, -.22), G); mid = out if f else out.move(x=.012, y=-.130, z=-.020)
    half = far.but(hips=(far.hips[0], -.012, .055), pelvis=(2, 0, 0), spine=(0, -2, 0), R=mid, **{two: getattr(near, two)})
    glance = near.but(hips=(near.hips[0], near.hips[1] - (.005 if f else .0085), .112), pelvis=(2, -44, 0), spine=(-1, -77, 0), head=(-1, -128, 6) if f else (0, -128, -5), R=pen(.25, 1.385), l=Leg(.082, .088, 56, 0, -.05) if f else Leg(.122, .148, 54, 0, .10))
    dot, b0, up = at(.283, 1.458), at(.14, 1.40), {one: dict(y=.018)}
    return Loop(12.4, [K(0, at(.14, 1.47)), K(.95, at(.18, 1.47), "lin"), K(1.10, at(.19, 1.475, .02), go=True), K(1.95, at(.225, 1.47), "lin"), K(2.10, at(.235, 1.475, .02), go=True), K(2.95, at(.27, 1.47), "lin"), K(3.12, at(.283, 1.462, .016)), K(3.20, dot),
                       K(3.45, step(dot, half, one, R=out.move(z=.05, y=.06)).add(**up), go=True), K(3.68, half), K(3.90, step(half, far, two, .7, R=far.R if f else low), go=True), K(4.12, far), K(4.9, far.add(head=(1, -3, 1), spine=(1, 0, 0))), K(5.3, far.add(head=(6, -2, 2), spine=(2, 0, 0))), K(5.7, far.add(head=(0, 2, 1))),
                       K(6.05, step(far, half, two, R=out.move(y=-.05) if f else low), go=True), K(6.28, half), K(6.50, step(half, b0, one, .7, R=pen(.15, 1.41, .05)).add(**up), go=True), K(6.72, b0), K(7.6, at(.18, 1.40), "lin"), K(7.75, at(.19, 1.405, .02), go=True), K(8.6, at(.23, 1.40), "lin"), K(8.75, at(.24, 1.39, .02)), K(8.85, at(.24, 1.385)),
                       K(9.20, step(at(.24, 1.385), glance, "l", R=pen(.245, 1.385)).add(l=dict(y=.02)), go=True), K(9.68, glance), K(10.35, glance.add(head=(1, -5, 1))), K(11.2, glance.add(head=(-1, 15, -1), spine=(0, 4, 0))), K(11.62, step(glance, at(.20, 1.42, .03), "l", .5, R=pen(.21, 1.41, .03)).add(l=dict(y=.02)), go=True), K(11.95, at(.16, 1.45, .03), go=True)],
                _write((.0, .98), (1.18, 1.98), (2.18, 2.98), (6.75, 7.62), (7.83, 8.63)), alive(.4, 4.1), lag=dict(arms=0, grips=.04))

# 粉笔在讲台上敲三下：身子往前一探，手腕抖着敲，敲完粉笔按在台面上不动，抬起下巴把底下扫一遍；安静了，粉笔提到肩边，点点头：好，看这边。左手不动。
@move("TapChalk", sex="fm", act="tap_chalk", who=("crowd_girl_a", "crowd_boy_a"), on=("counter",), held=[CHALK], hit=[.52, .76, 1.00], face=((0, "focus"), (1.75, "smile")))
def tap_chalk(b):
    s, G = b.stand, b.grip("chalk"); q = b.pin(s, "L")
    def tip_(x, y, z, up=(.45, .85, -.25), face=(.65, -.51, -.56)): return _grab(b, CHALK, (x, y, z), up, face, (1, -.5, -.6), G, (0, -.024, 0))
    hit = q.but(hips=(-.010, -.0065, .006), pelvis=(4, 2, 1), spine=(10, -9, 0), head=(4, -2, 2), R=tip_(.005, .90, .358)); up = hit.but(spine=(8, -8, 0), head=(2, -2, 2), R=tip_(.022, .990, .336, (.64, .72, .02)))
    hush = q.but(pelvis=(2, 3, 1), spine=(2, -8, 0), head=(-4, 14, -4), R=tip_(.020, .90, .353)); show = q.but(spine=(3, -4, 0), head=(-4, 3, 4), R=Arm("chest", (.250, .015, .180), (.5, -1, -.3), (-.05, .93, .36), (-.72, -.05, .68), G))
    way = Arm("chest", (.190, -.215, .240), (.8, -1, -.5), (-.35, .05, .95), (-.75, -.60, -.20), G)
    return Keys(K(0, s), K(.20, q.but(pelvis=(3, 3, 1), spine=(4, -4, 0), head=(1, -2, 2), R=way), go=True), K(.40, up), K(.52, hit, "in"), K(.64, up), K(.76, hit, "in"), K(.88, up), K(1.00, hit, "in"), K(1.08, hit.but(R=tip_(.007, .918, .356, (.50, .84, -.20)))), K(1.27, hush), K(1.62, hush.add(head=(0, -28, 8), spine=(0, 2, 0))),
                K(1.94, show), K(2.10, show.add(head=(5, 0, 1))), K(2.32, show.add(head=(0, 0, 1), R=(0, -.004, 0))), K(2.58, q.but(R=way.move(x=.02)), go=True), K(2.95, s), lag=dict(spine=0, arms=0, grips=.04))

# 收银：左手指尖按着台沿上的价签，右手食指在键上飞快地点，斜一眼价签接着点，最后一下按得重；抬头一笑，女店员两手叠在身前欠欠身，男店员两手撑着台沿往前一探；再摊开一只手报数，转头又去点下一单。
@move("Register", sex="fm", pose="register", who=("crowd_girl_a", "crowd_boy_a"), on=("counter",), face=((0, "focus"), (3.3, "smile"), (7.7, "focus")))
def register(b):
    f, edge = b.f, Grip(.10, .13, .18, .24, .18, .3, -.35)
    def keys(x, z): return s.but(R=tip(.066 + x, .937, .392 + z, (-.38, -.62, .68), (-.45, -.72, -.53), Grip(.12, .46, .56, .64, .40, .55, -.35), (1, -.45, -.75), .175))
    s = b.stand.but(hips=(-.010, -.0065, .010) if f else (.008, -.0055, .014), pelvis=(4, 3, 1) if f else (3, -4, 0), spine=(10, 6, 0) if f else (12, 7, 0), head=(13, 9, 2) if f else (14, 10, -2),
                    L=Arm("root", (.215 if f else .250, .966, .262), (.8, -.6, -.9), (-.12, -.34, .93), (-.12, -.92, -.34), edge))
    if f:
        smile = b.stand.but(spine=(3, 2, 0), head=(-2, -2, 5), L=Arm("hips", (.092, .098, .165), (1, -.3, -.75), (-.93, -.30, .20), (-.16, .06, -1), Grip(.12, .16, .20, .25, .45, .1, -.6)), R=Arm("hips", (.060, .112, .196), (1, -.3, -.6), (-.92, -.36, .10), (-.10, .10, -1), Grip(.16, .20, .25, .30, .60, .05, -.6)))
        nod, tell = smile.add(pelvis=(4, 0, 0), spine=(9, -2, 0), head=(12, 2, 0)), smile.but(spine=(2, 9, 0), head=(-2, -7, 5), L=s.L)
    else:
        smile = b.stand.but(hips=(.010, -.0065, .030), pelvis=(6, 5, 0), spine=(15, 14, 0), head=(-3, -3, 6), L=Arm("root", (.215, .962, .335), (.9, -.5, -.6), (-.45, -.20, .87), (-.15, -.97, -.20), edge), R=Arm("root", (.300, .985, .285), (.9, -.2, -1), (.15, -.55, .82), (-.20, -.82, -.54), Grip(.42, .48, .54, .60, .35, .4, -.45)))
        nod, tell = smile.add(spine=(2, 0, 0), head=(8, -2, 1)), smile.but(spine=(13, 9, 0), head=(-2, -7, -4))
    tell = tell.but(R=Arm("chest", (.270, -.120, .150), (.5, -1, -.6), (.70, .34, .62), (-.60, .78, .20), Grip(.08, .13, .19, .26, .14, .28, -.05)))
    way = Arm("chest", (.170, -.215, .240), (.7, -1, -.6), (-.10, .10, 1), (-.70, -.60, .20), SOFT); tag = keys(.03, .01).but(pelvis=(4, -2, 0), spine=(11, -9, 0), head=(14, -28, 6)); enter = keys(.045, .035)
    taps = [n / 30 for n in (6, 11, 17, 25, 30, 37, 67, 72, 77, 252, 260, 269, 278)]
    return Loop(9.6, [K(0, keys(0, 0)), K(.30, keys(.03, 0)), K(.50, keys(0, .028)), K(.70, keys(.03, .028)), K(1.00, keys(.03, .028)), K(1.24, keys(-.028, .014)), K(1.62, tag), K(1.78, tag.add(L=(0, .010, 0))), K(1.95, tag.add(head=(1, 2, 0))), K(2.20, keys(0, 0)), K(2.38, keys(0, .028)), K(2.55, keys(.03, 0)), K(2.78, enter.add(R=(0, .018, -.010), head=(-2, 0, 0))), K(3.10, enter),
                      K(3.45, smile.but(spine=(8, 4, 0), R=way), go=True), K(3.85, smile), K(4.15, smile.add(head=(0, 1, 1))), K(4.55, nod), K(4.75, nod.add(head=(1, 0, 0))), K(5.20, smile), K(5.55, tell.but(R=way.move(x=.03)), go=True), K(5.95, tell), K(6.5, tell.add(head=(3, 3, 0), R=(0, -.010, .004))), K(7.10, tell.add(head=(-1, 1, 1))),
                      K(7.55, s.but(R=way), go=True), K(7.95, keys(-.028, .014).but(head=(11, -8, 3))), K(8.35, keys(0, 0)), K(8.70, keys(.03, .028)), K(9.15, keys(.03, 0))],
                pulse(taps, .10, R=(0, -.031, .004), gripR=(.08, 0, 0, 0, 0, 0, 0)), pulse(89 / 30, .20, R=(0, -.032, .006), spine=(1.5, 0, 0), head=(4, 0, 0)), alive(.4, 3.6), lag=dict(arms=0, grips=.02))

BOOK = Held("book_hard", "R", (-.0085, .0126, .0299), (-22, -180, -52)); SPINE = Grip(.12, .12, .13, .15, .05, 1.05, -.4)      # 右手从书脊那边夹住一本：四指顺着封面，拇指在另一面，书立着时手指斜着朝上
PILE = [Held("book_hard", "L", (.040, .020, .030), (0, 180, 90)), Held("book_hard", "L", (.052, .006, .068), (0, 183, 86))]      # 左臂搂着的两本：小臂横在封面外头，手指包住书脊

# 上架：左臂搂着两本，右手举着一本看书脊上的号；抬头找位置，女生踮起脚把它插进高处，伸手顶着书上沿往里推两下推齐，落下来端详一眼——女生两手搂着书歪着头，男生捏着下巴——满意；再挪一步，食指顺着齐眼那排书脊划过去，发现一本放错的，勾出来看号，退回来接着上。
@move("Shelve", sex="fm", pose="shelve", who=("crowd_girl_a", "crowd_boy_a"), held=[*PILE, replace(BOOK, when=(0, 2.2)), replace(BOOK, when=(7.1, 10.4))], face=((0, "focus"), (3.4, "smile"), (5.0, "focus"), (6.7, "think"), (8.3, "focus")))
def shelve(b):
    f, S = b.f, b.stand.but(L=Arm("chest", (-.018, -.205, .208), (.6, -1, -.25), (-1, .12, -.10), (-.06, .02, -1), Grip(.22, .26, .30, .35, .30, .25, -.45)))
    def book(x, y, z, up=(0, 1, 0), face=(1, .05, 0), el=(.7, -1, -.25), shrug=1): return _grab(b, BOOK, (x, y, z), up, face, el, SPINE, shrug=shrug)
    def touch(x, y, z, fingers, palm, grip, shrug=1): return tip(x, y, z, fingers, palm, grip, (.7, -1, -.25), .175, shrug)
    look = S.but(spine=(0, 2, 0) if f else (3, 2, 0), head=(8, 14, 5) if f else (10, 14, -3), R=book(.165, 1.255, .258, (-.22, 1, .21), (.68, .04, .73), (.6, -1, -.4)))
    top = 1.62 if f else 1.72; toes = dict(l=b.stand.l.but(heel=26 if f else 10), r=b.stand.r.but(heel=30 if f else 20))
    high = S.but(hips=(-.004, .038, .036) if f else (.010, .0155, .018), pelvis=(1, 4, -2) if f else (1, -8, 0), spine=(-3, 8, -3) if f else (-1, -10, -2), head=(-20, 8, 3) if f else (-15, 4, -3), R=book(.155, top, .345, shrug=3), **toes)
    push = high.but(R=book(.155, top, .395, shrug=4)).add(hips=(0, 0, .010)); FLUSH = Grip(.08, .10, .14, .19, .30, .55, -.7); hi = top + (.10 if f else .03); flush = push.but(R=touch(.165, hi, .390, (-.10, .79, .61), (-.35, -.57, .74), FLUSH, 4)); off = push.but(R=touch(.170, hi - .01, .345, (-.10, .83, .55), (-.35, -.53, .77), FLUSH, 3))
    done = S.but(L=S.L.move(y=.06, z=-.012) if f else S.L, pelvis=(3, 0, 0) if f else b.stand.pelvis, spine=(-2, 2, 0) if f else (1, 3, 0), head=(-9, 6, -6) if f else (-7, 8, 4),
                 R=Arm("chest", (.120, -.105, .200), (1, -1, -.35), (-.62, .72, .25), (-.55, -.25, -.78), Grip(.24, .28, .33, .39, .25, .35, -.5)) if f else Arm("head", (.066, -.082, .108), (.65, -1, .10), (-.80, .52, -.10), (-.05, -.35, -.92), Grip(.40, .62, .72, .80, .10, 0)))
    row, dx = 1.41 if f else 1.47, .11; TOUCH = Grip(.10, .34, .46, .56, .38, .55, -.35); bend = S.but(spine=(2, 0, 0) if f else (5, 0, 0), head=(0, 0, 4) if f else (1, 0, -3))
    def run(x, turn): return bend.add(spine=(0, turn, 0), head=(0, turn * 1.6, 0)).but(R=touch(x, row, .365, (-.44 + x * .55, .55, .75), (-.55, -.70, .30), TOUCH))
    r0, r2 = run(.15, 0), _side(run(.42, 16), dx); hook = r2.but(R=touch(.425, row + .065, .365, (-.32, .53, .78), (-.64, -.66, .22), Grip(.30, .62, .72, .80, .45, .5, -.4))); grip = r2.but(R=book(.425, row - .108, .35)); pull = r2.but(spine=(1, 4, 0) if f else (4, 4, 0), head=(9, 8, 4) if f else (10, 9, -3), R=book(.345, row - .108, .29))
    way = Arm("chest", (.215, -.020, .230), (.7, -1, -.4), (-.05, .60, .80), (-.80, -.35, .30), SOFT)
    return Loop(10.4, [K(0, look), K(.75, look.add(head=(1, 4, 1), R=(0, .006, 0))), K(1.20, look.but(head=(-12, 8, 2) if f else (-9, 6, -2)).add(R=(.02, .02, 0))), K(1.50, high.but(hips=S.hips, l=S.l, r=S.r, R=book(.150, 1.44, .30, shrug=2)), go=True), K(1.90, high), K(2.17, push), K(2.50, off), K(2.63, flush, "in"), K(2.78, off), K(2.91, flush, "in"), K(3.08, flush.add(head=(1, 0, 1))),
                       K(3.42, S.but(spine=(0, 5, 0), head=(-14, 7, 0), R=way), go=True), K(3.85, done), K(4.65, done.add(head=(2, -2, 2) if f else (2, -2, -1), spine=(1, 0, 0))), K(4.95, r0.but(R=way.move(x=-.05, y=-.03)), go=True), K(5.25, r0), K(5.60, _side(run(.21, 3), .05, 0, 1).add(r=dict(y=.042, heel=7)), go=True), K(5.85, _side(run(.29, 8), .09, 0, dx / .09), go=True), K(6.10, _side(run(.36, 12), dx, .5).add(l=dict(y=.042, heel=7)), go=True), K(6.45, r2), K(6.75, hook), K(6.92, hook.add(R=(0, -.02, -.02), head=(1, 2, 3))), K(7.10, grip), K(7.45, pull),
                       K(7.72, _side(look.but(R=book(.255, 1.29, .275, (-.11, 1, .10), (.88, .04, .42))), dx * .75, .6, 1 / .75).add(l=dict(y=.042, heel=7)), go=True), K(7.98, _side(look, dx * .35, 0, 1 / .35), go=True), K(8.22, _side(look, dx * .15, 0, .5 / .15).add(r=dict(y=.042, heel=7)), go=True), K(8.50, look), K(9.45, look.add(head=(2, -3, -1), R=(0, -.004, 0)))],
                alive(.5, 3.5), lag=dict(arms=.01))

BROOM, BROOM_L = Take("broom_bamboo", turn=(0, 0, 97)), Take("broom_bamboo", "L")      # 右手离扫帚头 1.03 米，杆子在手里斜一点，手腕才不折；左手在它上面

# 扫地：扫帚从右往左一带，腰和眼睛跟着送过去，轻轻提回来再扫；挪一步，扫一长下，再把扫帚伸到身前，往脚边归拢两下，直起腰歇口气：女生两手扶着竖起来的扫帚，抬头看花往下落；男生把扫帚立在身边，叉着腰看看扫过的地。
@move("Sweep", sex="fm", pose="sweep", talk="hold_broom", who=("crowd_girl_a", "crowd_boy_a"), walks=True, held=[BROOM], face=((0, "focus"), (6.1, "smile"), (9.0, "focus")))
def sweep(b):
    f, G, tall = b.f, b.grip("broom_bamboo"), 1.012 if b.f else .985      # 扫帚是真的尺寸，男生个子高，握的地方在身上就低一点
    base = b.stand.but(hips=(0, -.005, .008), l=Leg(.060, .065, 10, 0, 0) if f else Leg(.112, .085, 20, 0, .16), r=Leg(.058, -.050, 14, 5, .02) if f else Leg(.102, -.065, 20, 6, .12))
    def on(q, x, z, up, fr, fl, y=0, along=.25):
        """两手握着扫帚：右手握的那一处在 x、z，扫帚头擦着地，y 是提起来多高。"""
        u = unit(V(*up)); p = V(x, tall * u[1] + y, z); return q.but(R=_grab(b, BROOM, p, up, fr, (.4, -1, -.5), G), L=_grab(b, BROOM_L, p + u * along, up, fl, (.6, -1, -.3), G))
    def at(u, dx=0, y=0, l=0, r=0):
        """扫到哪儿了：u 从 1（最右）到 -1（最左）；dx 是人往右挪了多少，l、r 两只脚各跟了几成。"""
        mix = lambda a, m, z: tuple(j + (i - j) * u if u > 0 else j - (k - j) * u for i, j, k in zip(a, m, z))
        q = base.but(pelvis=(3, 14 * u, 0), spine=(7 if f else 9, 30 * u, -2 * u), head=(13, 33 * u, (3 if f else -2) * u)).add(hips=(.016 * u, 0, -.008 * u)); x, z = mix((.18, .215), (.065, .285), (-.05, .29))
        return _side(on(q, x + dx, z, mix((-.27, .955, -.12), (-.05, .955, -.22), (.15, .955, -.24)), mix((-.94, -.29, -.15), (-.95, -.11, -.28), (-.88, .02, -.46)), mix((.48, .03, -.87), (.74, -.11, -.67), (.82, -.26, -.51)), y), dx, l, r)
    dx = .13; lift = dict(y=.042, heel=7)
    if f: rest = on(base.but(hips=(0, -.004, .008), pelvis=(2, 2, 0), spine=(0, 4, 0), head=(-12, -14, -5)), .115 + dx, .245, (0, 1, 0), (-.98, 0, -.17), (.64, 0, -.77), along=.21)
    else: rest = base.but(hips=(0, -.005, .010), pelvis=(-1, -4, 0), spine=(2, 8, 0), head=(2, 18, 3), R=_grab(b, BROOM, (.235 + dx, tall, .17), (0, 1, 0), (-.94, 0, -.34), (.6, -1, -.6), G), L=Arm("hips", (.190, .104, -.027), (1, .05, -.50), (-.53, -.48, .70), (-.78, -.04, -.62), Grip(.19, .22, .47, .51, .35, .40, -.4), 3))
    def rake(out, y=0):
        """往脚边归拢：out 是 1 的时候扫帚伸在身前，0 的时候拖到脚尖前头。"""
        mix = lambda a, z: tuple(i + (j - i) * out for i, j in zip(a, z))
        q = base.but(pelvis=(7 + 3 * out, 2, 0), spine=(15 + 10 * out, 2, 0), head=(20, 0, 2 if f else -2)).add(hips=(0, -.011 - .004 * out, -.008 - .026 * out))
        return _side(on(q, .045 + dx, .275 + .025 * out, mix((.05, .972, -.22), (.03, .915, -.40)), (-.90, -.02, -.42), (.80, -.22, -.55), y + .012 * out), dx, 1, 1)
    gather = rake(0)
    rest = _side(rest, dx); look = rest.add(hips=(.014, -.001, 0), pelvis=(0, 8, 0), spine=(2, 16, 0), head=(14, 34, 8)) if f else rest.add(hips=(-.014, -.001, 0), pelvis=(0, -10, 0), spine=(0, -30, 0), head=(-2, -62, -7))
    return Loop(9.8, [K(0, at(1)), K(.55, at(-1)), K(.72, at(-1.05, y=.035)), K(1.02, at(.1, y=.06), go=True), K(1.30, at(1)), K(1.85, at(-1)), K(2.02, at(-1.05, y=.035)), K(2.32, at(-.1, dx * .45, .06, 0, .5 / .45).add(r=lift), go=True), K(2.55, at(.5, dx * .75, .05, 0, 1 / .75), go=True), K(2.80, at(.8, dx * .9, .03, .5 / .9, 1 / .9).add(l=lift), go=True), K(3.02, at(1, dx, 0, 1, 1)),
                      K(3.60, at(-1, dx, 0, 1, 1)), K(3.78, at(-1, dx, .035, 1, 1)), K(4.02, rake(.9, .04), go=True), K(4.14, rake(1)), K(4.38, gather), K(4.56, rake(.9, .03), go=True), K(4.66, rake(1)), K(4.90, gather), K(5.20, gather.add(head=(2, 0, 1))),
                      K(5.55, at(.1, dx, .04, 1, 1).but(spine=(3, 4, 0), head=(2, 4, 0)), go=True), K(6.00, rest), K(7.00, rest.add(head=(-2, -3, 0) if f else (2, 3, 0))), K(7.70, look), K(8.25, look.add(head=(1, 2, 0))),
                      K(8.75, at(.4, dx * .6, .05, .5 / .6, 1 / .6).add(l=lift).but(spine=(4, 12, 0)), go=True), K(9.00, at(.6, dx * .35, .05, 0, 1 / .35), go=True), K(9.28, at(.9, dx * .1, .04, 0, .5 / .1).add(r=lift), go=True), K(9.52, at(1.02, 0, .015))],
                alive(.4, 4.9), lag=dict(arms=0, grips=0))

CAN, GRIP_CAN = Held("watering_can", "R", (.0561, .0372, .2514), (75, 0, 138.5)), (-.120, .220, 0)      # 四指从上面压过壶把，拇指朝壶嘴；GRIP_CAN 是把手中间在水壶身上哪儿

# 浇花：右手提着壶，左手在壶嘴边扶着，整个上身带着壶从左慢慢淋到右，中间挪一步；扶平收住水。女生弯下腰，指尖托起一片叶子看看，笑了；男生提着壶，左手在眉毛上搭个凉棚看看日头。再退回去接着浇。
@move("Water", sex="fm", pose="water", who=("crowd_girl_a", "crowd_boy_a"), held=[CAN], face=((0, "gentle"), (6.4, "smile"), (9.4, "gentle")))
def water(b):
    f, G = b.f, b.grip("broom_bamboo"); base = b.stand.but(hips=(0, -.006 if f else -.0090, -.004), l=Leg(.055, .060, 10) if f else Leg(.110, .080, 18, 0, .14), r=Leg(.052, -.050, 12, 5) if f else Leg(.100, -.055, 18, 4, .10))
    def pot(q, p, yaw, tilt, el, both=True):
        """提着壶：把手在 p，壶嘴朝左前方偏 yaw 度，往下歪 tilt 度；both 是左手扶在壶嘴那边的壶身上。"""
        d, k = V(-math.sin(math.radians(yaw)), 0, math.cos(math.radians(yaw))), math.radians(tilt); x, y = d * math.cos(k) - Y * math.sin(k), Y * math.cos(k) + d * math.sin(k); A = np.stack([x, y, np.cross(x, y)], 1)
        q = q.but(R=_grab(b, CAN, p, y, A[:, 2], el, G, GRIP_CAN)); fi, pa = A @ V(0, -.77, -.64), A @ V(-.995, .1, 0); w = V(*p) + A @ (V(.045, .115, 0) - V(*GRIP_CAN)) - fi * .085 - pa * .012; m = lambda v: (-float(v[0]), float(v[1]), float(v[2]))
        return q.but(L=Arm("root", m(w), (.2, -1, -.2), m(fi), m(pa), Grip(.22, .26, .31, .37, .30, .2, -.35))) if both else q
    def pour(u, dx=0, l=0, r=0, tilt=28):
        """浇到哪儿了：u 从 -1（左）到 1（右），上身转多少壶就跟着转多少；dx 是人往右挪了多少，l、r 两只脚各跟了几成。"""
        a = 7 + 23 * u; k = math.radians(a); q = base.but(pelvis=(6, .28 * a, 0), spine=(14 if f else 13, a, 0), head=(15, -31 + 21 * u, 4 if f else -3)).add(hips=((.006 if f else .016) - .0006 * a, 0, 0))
        return _side(pot(q, (.155 * math.cos(k) + .235 * math.sin(k) + dx, 1.075, .235 * math.cos(k) - .155 * math.sin(k)), 78 - a, tilt, (.8, -1, -.6)), dx, l, r)
    dx = .11; lift = dict(y=.044, heel=7); free = Arm("chest", (.115, -.262, .215), (.6, -1, -.5), (-.35, -.35, .87), (-.80, -.50, -.30), SOFT)
    if f:
        rest = pot(base.but(hips=(.006, -.058, -.070), pelvis=(25, -5, 0), spine=(37, -10, 0), head=(16, -15, 8)), (.245 + dx, .900, .180), 25, -4, (.5, -1, -.6), False).but(L=Arm("root", (.090 - dx, .880, .325), (.5, -1, -.3), (-.40, -.05, .91), (-.50, .84, -.10), Grip(.12, .20, .30, .40, .34, .75, -.35)))
        more = rest.add(head=(0, 5, -14), spine=(0, 2, 0), L=(0, .016, 0))
    else:
        rest = pot(base.but(hips=(0, -.005, .004), pelvis=(1, 2, 0), spine=(-1, -4, 0), head=(-10, -12, 3)), (.185 + dx, 1.04, .215), 62, -4, (.5, -1, -.6), False).but(L=Arm("head", (.080, .092, .150), (1, -.75, .05), (-.90, .18, .40), (-.10, -.93, -.35), Grip(.05, .06, .08, .10, .10, .5, -.8)))
        more = rest.add(head=(-1, -16, 2), spine=(0, -8, 0))
    rest, more = _side(rest, dx), _side(more, dx); flat = pour(.7, dx, 1, 1, -4).but(spine=(5, 6, 0), head=(8, 8, 3)); go = flat.but(L=free, spine=(6, 4, 0), head=(6, 0, 2))
    def sway(t, T): k = max(0, min(1, (t - .2) / .4, (5.0 - t) / .4)); x = k * .009 * math.sin(t * 5.2); return dict(R=(x, k * .003 * math.sin(t * 10.4), 0), L=(-x, k * .003 * math.sin(t * 10.4), 0))
    return Loop(11.2, [K(0, pour(-1)), K(1.35, pour(-.5)), K(2.45, pour(-.15)), K(2.75, pour(-.1, dx * .4, 0, .5 / .4).add(r=lift), go=True), K(3.00, pour(0, dx * .7, 0, 1 / .7), go=True), K(3.28, pour(.15, dx * .95, .5 / .95, 1 / .95).add(l=lift), go=True), K(3.55, pour(.3, dx, 1, 1), go=True), K(3.62, pour(.34, dx, 1, 1), go=True), K(4.75, pour(1, dx, 1, 1)), K(5.35, flat), K(5.62, flat.add(head=(1, 0, 1), R=(0, -.004, 0), L=(0, -.004, 0))),
                       K(6.00, go, go=True), K(6.75, rest), K(7.60, more), K(8.35, more.add(head=(1, -2, 1))), K(8.95, go.but(L=free.move(x=.02)), go=True), K(9.35, pour(-.1, dx, 1, 1, -4).but(spine=(6, 0, 0), head=(8, -4, 2))), K(9.65, pour(-.4, dx * .55, .5 / .55, 1 / .55, 0).add(l=lift), go=True), K(9.92, pour(-.6, dx * .25, 0, 1 / .25, 6), go=True), K(10.20, pour(-.8, dx * .05, 0, .5 / .05, 14).add(r=lift), go=True), K(10.48, pour(-.95, 0, tilt=22), go=True), K(10.55, pour(-.96, 0, tilt=23), go=True)],
                sway, alive(.5, 3.7), lag=dict(arms=0, grips=.04))

# 指差确认：眼睛先找到信号灯，手收到耳边，食指竖着；胳膊一下子伸得笔直点出去，停住，点一下头「好！」，干脆地收回来。左手不动，背着手、抱着东西都能放。
@move("PointCall", sex="fm", act="point_call", who=("crowd_girl_a", "crowd_boy_a"), face=((0, "focus"), (1.5, "smile")))
def point_call(b):
    s = b.stand; q = b.pin(s, "L"); G = Grip(0, .96, .98, 1, .82, .95, -.4)
    def aim(yaw, y, far): a = math.radians(yaw); return Arm("shoulder", (far * math.sin(a), y, far * math.cos(a)), (1, -.35, -.3), (math.sin(a), y / far, math.cos(a)), (-.52, -.68, .50), G)
    ear = q.but(pelvis=(1, 5, 1), spine=(3, 12, -1), head=(-1, 42, 3), R=Arm("shoulder", (.075, .090, .110), (1, -.8, .1), (-.10, .97, -.20), (-.90, -.05, .40), G)); point = q.but(pelvis=(1, 8, 1), spine=(4, 19, -1), head=(-1, 48, -2), R=aim(37, .035, .4046))
    return Keys(K(0, s), K(.20, q.but(spine=(0, 4, -1), head=(0, 26, 1), R=Arm("chest", (.170, -.200, .200), (.8, -1, -.5), (-.25, .45, .85), (-.90, -.35, .10), G)), go=True), K(.44, ear), K(.56, ear.add(spine=(-1, 3, 0), R=(.006, .012, -.018))), K(.83, point), K(.96, point.add(spine=(1, 1, 0), R=(0, .008, -.001))), K(1.10, point.add(head=(6, 0, 0), R=(0, -.004, 0))), K(1.28, point.add(head=(0, 0, -1))), K(1.46, point.add(head=(-1, -1, 0), R=(0, -.003, 0))),
                K(1.72, q.but(spine=(0, 6, -1), head=(0, 18, 1), R=Arm("chest", (.190, -.170, .215), (.8, -1, -.5), (-.05, .10, 1), (-.88, -.45, .10), HOLD)), go=True), K(2.05, s), lag=dict(arms=0, grips=.03))

# 站岗：两脚分开，右手在背后攥着左手腕，不紧不慢地看着；左脚往外半步，目光从左边扫过来；抬起左腕看一眼几点了，手又背回去；转过去把右边也扫一遍。
@move("Guard", sex="m", pose="guard", who="crowd_boy_a", face=((0, "neutral"), (2.0, "focus"), (5.2, "neutral"), (8.1, "focus"), (10.9, "neutral")))
def guard(b):
    back = BACK["m"]; hold_ = Arm("hips", (.020, .110, -.146), (1, .05, -.75), (-.80, -.60, .10), (.05, .15, -1), Grip(.62, .68, .72, .76, .55, .8, -.35)); alone = back.but(at=(.100, .085, -.105), grip=Grip(.62, .68, .72, .76, .55, .8, -.6))
    s = b.stand.but(hips=(.012, -.0050, .006), pelvis=(-1, -4, 0), spine=(-2, 6, 0), head=(-1, 10, -4), L=back, R=hold_, l=Leg(.132, .045, 22, 0, .16), r=Leg(.128, -.022, 12, 0, .06))
    left = s.but(hips=(.004, -.0075, .010), pelvis=(-1, -16, 0), spine=(-2, -28, 0), head=(0, -54, 3), l=Leg(.146, .062, 34, 0, .20)); right = s.but(hips=(-.004, -.0075, .008), pelvis=(-1, 14, 0), spine=(-1, 26, 0), head=(-1, 52, -3), r=Leg(.150, .040, 34, 0, .20))
    time = s.but(hips=(.006, -.0045, .006), pelvis=(0, 4, 0), spine=(3, 8, 0), head=(14, -4, -4), R=alone, L=Arm("chest", (.040, -.125, .232), (1, -.85, -.15), (-.90, .14, .40), (-.08, -.78, .62), Grip(.62, .68, .74, .80, .60, .75, -.35)))
    side = Arm("hips", (.235, .055, .015), (1, .05, -.8), (-.10, -.85, .50), (-.98, .10, -.05), SOFT); out = Arm("hips", (.215, .085, -.115), (1, .05, -.75), (-.45, -.85, -.28), (-.85, .35, -.40), SOFT); lift = dict(y=.012)
    return Loop(12.6, [K(0, s), K(1.5, s.add(head=(2, -5, 1))), K(1.85, step(s, left, "l").add(l=lift), go=True), K(2.25, left), K(3.2, left.add(head=(1, 14, -1), spine=(0, 4, 0))), K(4.1, left.add(head=(1, 30, -3), spine=(0, 8, 0))), K(4.5, step(left, s, "l").but(head=(0, -8, 0)).add(l=lift), go=True), K(4.72, s.but(L=out, R=alone, head=(2, -2, 0)), go=True), K(4.95, s.but(L=side, R=alone, head=(5, 2, -1)), go=True),
                       K(5.42, time), K(6.05, time.add(head=(2, -2, -1), L=(0, .006, 0))), K(6.6, time.add(head=(1, 0, 0))), K(7.08, s.but(L=side, R=alone, spine=(-1, 4, 0), head=(0, 14, -2)), go=True), K(7.30, s.but(L=out, R=alone, head=(0, 20, -2)), go=True), K(7.60, s.but(R=alone.move(x=-.03, z=-.03), head=(-1, 24, -2))), K(7.95, step(s, right, "r").add(r=lift), go=True), K(8.35, right), K(9.3, right.add(head=(1, -14, 1), spine=(0, -4, 0))), K(10.3, right.add(head=(1, -32, 2), spine=(0, -9, 0))),
                       K(10.75, step(right, s, "r").add(r=lift), go=True), K(11.2, s.add(head=(0, -2, 0)))], alive(.8, 3.9))
