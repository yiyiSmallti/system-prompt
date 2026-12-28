"""桌前的七样，男女各一份：搭着桌子坐、搭着桌子说话、发呆听讲、认真听课、看书、吃便当、写作业。
桌面高 .71、桌沿在身前 .25。手搁上去袖口挨着桌面、指尖正好碰到（_lay），撑着的胳膊肘落在桌上（_prop），笔尖、筷尖对着东西（_aim），贴着脸的手从头上量，头动它跟着动。"""
from k import *

REST = Grip(.15, .18, .22, .27, .15, .45, -.95)          # 手掌朝下放松搁在桌上，手指并着
CHEEK = Grip(.22, .26, .30, .34, .15, .3, -.95)        # 托着脸
UP = Grip(.06, .13, .24, .37, .09, .12, -.80)          # 说话时翻开的手
AIR = Arm("root", (.226, .838, .375), (1, -.8, -.2), (-.18, .42, .89), (-.84, -.46, -.05), Grip(.30, .36, .42, .48, .25, .5, -.6))      # 手离开脸、送到脸边的半路：先往外绕，不从脸前抹过去
OUT = Arm("root", (.215, .862, .372), (1, -.8, -.2), (.04, .80, .60), (-.88, -.05, -.45), LOOSE)      # 同上，手指立着：看书的男生拳头离开脸
NIB, END, TIP = (0, -.034, 0), (0, .106, 0), (0, .200, 0)      # 笔尖、笔尾、筷尖在它们自己的坐标里
PEN_, STICKS = Take("pen"), Take("cook_chopsticks", scale=.65)
PAD, BOOK = Take("note_pad", "desk", at=(.120, -.032, .420), turn=(0, 168, 0), scale=1.6), Take("book_open", "desk", at=(0, .104, .440), turn=(-16, 180, 0))
BENTO, SHEET = Take("bento", "desk", at=(0, 0, .400), turn=(0, 180, 0)), Take("slip_paper", "desk", at=(.125, .014, .355), turn=(-86, 164, 0), scale=1.9)

def _bite(t):
    """筷尖上夹着的那一块（一小块面包顶着）：t 夹起来，.91 秒后进了嘴。"""
    far = turn(euler(*STICKS.turn), V(0, TIP[1] - .012, 0) * STICKS.scale); spot = lambda p: tuple(round(float(v), 4) for v in V(*p) + far) if p else ()
    return Held("bread_loaf", "R", spot(STICKS.at), STICKS.turn, .14, (t, round(t + .91, 2)), spot(STICKS.boy))

def _leaf(deg, t):
    """翻起来的那一页（一张字条顶着），绕着书脊转到 deg 度：18 平贴在右边，162 平贴在左边。从 t 起只露 .08 秒，一张接一张就翻过去了。"""
    q, r = euler(*BOOK.turn), math.radians(deg); f, u, x = (turn(mul(q, about(deg, Y)), v) for v in (Z, Y, X)); at = V(*BOOK.at) + turn(q, V(-.077 * math.cos(r), -.090, .020 + .077 * math.sin(r)))
    return Held("slip_paper", "desk", tuple(round(float(v), 4) for v in at), tuple(round(math.degrees(v), 1) for v in (-math.asin(f[1]), math.atan2(f[0], f[2]), math.atan2(x[1], u[1]))), 1.52, (t, round(t + .08, 2)))

def at_desk(name, face, boy=None, **k):
    """男女各登记一份；boy：男生脸上另走一套。"""
    def deco(fn):
        def girl(b): c = fn(b); c.keys = [K(x.t, _settle(x.pose), x.ease, x.go) for x in c.keys]; return c
        for s, who, f, g in (("f", "crowd_girl_b", face, girl), ("m", "crowd_boy_a", boy or face, fn)): move(name, sex=s, who=who, face=f, seat=True, desk=True, on=("chair", "desk"), **k)(g)
        return fn
    return deco
def _settle(p):
    """女生坐着：胯往后倒到 -4 度，裙子前摆才落在腿上；座位往前、脊柱多弯，头和肩膀还在原处，手肘都不用动。"""
    d = p.pelvis[0] + 4; return p.but(hips=(p.hips[0], p.hips[1], p.hips[2] + .015 + .0011 * d), pelvis=(-4, *p.pelvis[1:]), spine=(p.spine[0] + .4 * d - 3, *p.spine[1:]))
def _lean(b, z, low, high, head, **k):
    """从桌前的底子起，胯往前挪 z 坐着。女生的腿另给：底子那两只鞋碰在一起。"""
    return b.table.but(**{**(dict(l=Leg(.146, .318, 10, 0, -.28), r=Leg(-.050, .204, 4, 22, .04)) if b.f else {}), **k}, hips=(0, -.377, z), pelvis=low, spine=high, head=head)

def _lay(b, x, z, dx, dz, grip=REST, y=0, elbow=(1, -.3, -.4), up=.14):
    """手掌朝下搁在桌上：手腕在 (x, z)，手指朝 (dx, dz)，x 朝外。y：下面垫着多厚的东西。"""
    n = math.hypot(dx, dz); dx, dz = dx / n, dz / n
    return Arm("root", (x, (.733 if b.f else .737) + y, z), elbow, (dx, up, dz), (.3 * dz, -1, -.3 * dx), grip)

def _aim(b, held, point, to, fingers, palm, elbow=(1, -.6, -.4)):
    """右手里的东西，让它的 point 落到 to，倒推手腕。"""
    f = unit(V(*fingers)); p = unit(flat(V(*palm), f)); A = np.array((cross(f, p), f, p)).T
    w = V(*to) - (f * .085 + p * .012 + A @ (V(*held.spot(b.sex)) + turn(euler(*held.turn), V(*point) * held.scale))) / (1.02 if b.f else 1.07)
    return Arm("root", tuple(w), elbow, fingers, palm, b.grip(held.id))
def _write(b, x, y, z): return _aim(b, PEN_, NIB, (x, .71 + y, z), (-.70, .06, .71), (-.60, -.72, -.36))      # y：笔尖离桌面多高
def _rest(b, x, z, y=.762): return Arm("root", (x, y + (0 if b.f else .007), z), (1, -.3, -.4), (-.62, .05, .78), (-.60, -.72, -.36), b.grip("pen"))      # 拿着笔的手搁着
def _mouth(b, p, held, point, fingers, palm, at=(.004, .008, .098)):
    """笔尾、筷尖送到嘴边（at 从头上量），手跟着头。"""
    T, _, _ = b.body.solve([(p, 1.0)]); m = b.body.at["Head"] + turn(T["Head"], V(*at))
    return b.pin(_prop(b, p.but(R=_aim(b, held, point, m, fingers, palm, (.6, -1, .1)))), "R", "head")

def _prop(b, p, hands="LR", y=.750):
    """撑在桌上的胳膊：手腕不动，肘落到桌面上、朝外的那一边。"""
    T, _, _ = b.body.solve([(p, 1.0)]); At, new = b.body.at, {}
    for n in hands:
        s = "Left" if n == "L" else "Right"; arm = getattr(p, n); a, h = At[s + "UpperArm"], At[s + "Hand"]; u = unit(h - a); d = float(np.linalg.norm(h - a)); la, lb = (float(np.linalg.norm(At[s + i] - At[s + j])) for i, j in (("LowerArm", "UpperArm"), ("Hand", "LowerArm")))
        x = (la * la + d * d - lb * lb) / (2 * d); r = math.sqrt(max(1e-9, la * la - x * x)); down = unit(flat(-Y, u)); side = cross(u, down); side = side if (side[0] > 0) == (n == "R") else -side
        c = max(-1, min(1, (y - (a + u * x)[1]) / (r * down[1]))); pole = down * c + side * math.sqrt(1 - c * c); _, ax = b.body._frame(arm.on, s + "UpperArm", T, At); new[n] = arm.but(elbow=tuple(b.body._side(turn(inv(ax), pole), s)))
    return p.but(**new)

def _during(*spans, fade=.15, **k):
    """只在这几段时间里来回晃：hz 每秒几下，其余是幅度（嚼东西、写字）。"""
    hz = k.pop("hz")
    def f(t, T):
        w = sum(max(0, min(1, (t - a) / fade, (z - t) / fade)) * math.sin((t - a) * hz * 2 * math.pi) for a, z in spans if a < t < z)
        return {n: tuple(v * w for v in a) for n, a in k.items()}
    return f

def _lines(*spans):
    """写字：一段是一行，笔尖抖着往右走，写完提起来收回行首。"""
    def f(t, T):
        for a, z in spans:
            if a < t < z: u = (t - a) / (z - a); k = min(1, (t - a) / .12, (z - t) / .22); return dict(R=(.034 * u * k + .0022 * math.sin(t * 23), .0035 * (1 - k) + .0012 * math.sin(t * 31), .0032 * math.sin(t * 19) * k))
        return {}
    return f

def _drum(hand, *at):
    """小指到食指挨个敲一遍桌子。"""
    return lambda t, T: {"grip" + hand: (*(-.26 * sum(math.exp(-((t - a - .065 * (3 - i)) / .045) ** 2) for a in at) for i in range(4)), 0, 0, 0)}


def _fold(b, p):
    """两臂在桌上叠着：女生右手搁在左小臂上；男生右手抱住左上臂，手照着那条胳膊放。"""
    if b.f: return _prop(b, p.but(L=_lay(b, .070, .380, -1, .05, y=.010, up=.12), R=_lay(b, -.050, .345, -1, .08, y=.095, up=-.02)))
    p = _prop(b, p.but(L=_lay(b, .026, .432, -1, .26)), "L"); b.body.solve([(p, 1.0)]); A, E = b.body.at["LeftUpperArm"], b.body.at["LeftLowerArm"]; d = unit(E - A); n = unit(flat(V(-.6, 0, 1), d)); f = cross(d, n); f = f if f[0] < 0 else -f
    f = unit(flat(unit(f) + Y * .25, n)); return _prop(b, p.but(R=Arm("root", tuple(A + d * .75 * np.linalg.norm(E - A) + n * .084 - f * .085), (1, -.3, -.4), tuple(f), tuple(-n), Grip(.34, .40, .46, .52, .15, .35, -.85))))
def _palm(**k): return Arm("head", (.082, -.084, .096), (.5, -1, .2), (-.14, .94, -.30), (-.86, -.02, -.50), CHEEK, 3).but(**k)      # 掌心斜着托住腮
def _knuckles(**k): return Arm("head", (.080, -.064, .062), (.5, -1, .2), (-.10, .90, -.42), (-.88, .06, -.44), FIST, 4).but(**k)      # 拳头顶着腮


# 小臂搭在桌上坐着。女生左手托着脸，待一会儿放下来，两臂叠着往前凑，看看右边；男生抱着胳膊趴得低一点，抽出右手搭到桌上，手指挨个敲两遍，看看左边。
@at_desk("SitTable", pose="sit_table", say="SitTableTalk", face="neutral")
def sit_table(b):
    if b.f:
        a = _prop(b, _lean(b, .040, (15, 3, -2), (33, -2, -5), (4, 2, -9), L=_palm(), R=_lay(b, .010, .375, -1, .30)))
        c = _fold(b, _lean(b, .032, (15, -4, 0), (32, 8, 2), (1, 28, 6)))
        lift = b.pin(a, "L", "root").add(head=(-4, 11, 6)); over = lambda x, y: c.R.move(x, y, .028); off = a.but(spine=(31, 0, -2), head=(3, 12, 1), L=AIR, R=over(.105, -.030)); on = c.but(spine=(31, 5, 1), head=(4, 15, 2)); back = a.but(spine=(31, 3, -1), head=(3, 10, 3), L=AIR, R=over(.125, -.010))
        return Loop(12, [K(0, a), K(1.7, a.add(head=(2, -2, -1))), K(3.4, a.add(head=(0, 4, 1), spine=(1, 0, 0))), K(3.95, lift, go=True), K(4.35, off, go=True), K(4.68, on.but(L=c.L.move(.045, .008, .008), R=over(.100, .040)), go=True), K(5.0, on.but(R=over(.030, .030)), go=True), K(5.45, c), K(6.7, c.add(head=(1, 3, 1))), K(7.8, c.add(head=(1, -17, -3), spine=(1, -3, 0))), K(8.7, c.add(head=(2, -20, -4), spine=(0, -4, -1))),
                         K(9.0, on.but(R=over(.070, .045)), go=True), K(9.35, back, go=True), K(9.8, lift, go=True), K(10.3, a.add(head=(1, 0, -1), spine=(1, 0, 0))), K(11, a)], alive(.6), pulse((6.0, 6.3), .2, gripR=(-.18, -.10, 0, 0, 0, 0, 0)))
    a = _fold(b, _lean(b, .040, (20, 0, 0), (42, 0, 0), (3, -4, -5))); c = _prop(b, _lean(b, .020, (12, -8, 0), (32, -18, 7), (0, -34, -10), L=_lay(b, .040, .345, -1, .20), R=_lay(b, .212, .428, -.45, .90)))
    out = lambda spine, head, y=0: _prop(b, c.but(pelvis=(16, -3, 0), spine=spine, head=head, R=Arm("root", (.060, .860 + y, .385 - y), (1, -.4, -.4), (-.70, .05, .70), (-.35, -.90, -.10), LOOSE), L=_lay(b, .020, .415, -1, .26)), "L")
    return Loop(12, [K(0, a), K(1.9, a.add(head=(1, 5, 1))), K(3.3, a.add(head=(-1, -6, 0), spine=(-1, 0, 0))), K(3.95, out((35, -8, 1), (5, -14, -3)), go=True), K(4.6, c), K(6.2, c.add(head=(1, -3, 1))), K(7.4, c.add(head=(1, 26, 4), spine=(1, 5, 0))), K(8.5, c.add(head=(2, 30, 5), spine=(2, 7, 0))),
                     K(9.2, out((36, -2, 0), (6, -4, 0), .010), go=True), K(9.9, a.add(spine=(1, 0, 0), head=(3, 0, 0))), K(10.7, a)], alive(.6), _drum("R", 5.1, 5.62))


# 搭着桌子说话：右手翻开起个头，收回来；凑近些，食指在桌上点两下；收回来，最后女生左手随便一摊、男生两手一摊。肘都不离桌。
@at_desk("SitTableTalk", pose="sit_table_talk", rest="SitTable", say="SitTableTalk", face=((0, "smile"), (2.8, "focus"), (5.7, "happy"), (7.3, "smile")))
def sit_table_talk(b):
    dot = Grip(.04, .86, .92, .95, .55, .8, -.35); open_ = lambda *a: Arm("root", a[0], (1, -1, 0), *a[1:], UP)
    if b.f:
        a = low = _prop(b, _lean(b, .022, (13, 2, 0), (28, -2, -1), (2, 0, 3), L=_lay(b, .128, .338, -1, .08, y=.010, up=.12), R=_lay(b, -.012, .370, -1, .16, y=.046, up=-.035)))
        one = _prop(b, a.but(spine=(24, 4, 1), head=(-1, 4, 6), L=_lay(b, .050, .350, -1, .25), R=open_((.222, .872, .392), (.48, .46, .75), (-.46, .86, -.22))))
        two = _prop(b, a.but(pelvis=(16, 2, 0), spine=(35, 3, 0), head=(2, -2, -4), L=_lay(b, .140, .350, -1, .30), R=tip(.060, .696, .500, (-.70, -.46, .55), (-.45, -.80, -.30), dot, (1, -.4, -.3))))
        three = _prop(b, a.but(spine=(22, -4, -1), head=(0, -3, -6), L=open_((.218, .860, .355), (.50, .47, .73), (-.48, .85, -.18)), R=_lay(b, .030, .360, -1, .30)))
    else:
        a = _fold(b, _lean(b, .035, (18, 0, 0), (38, 0, 0), (2, -2, -3)))
        low = _prop(b, a.but(spine=(35, 0, 0), head=(3, 1, 1), L=_lay(b, .100, .365, -1, .10, y=.010, up=.12), R=_lay(b, .000, .392, -1, .12, Grip(.20, .24, .28, .33, .2, .5, -.7), y=.050, up=-.04)))
        one = _prop(b, a.but(spine=(32, 6, 1), head=(0, 4, 5), L=_lay(b, .040, .375, -1, .25), R=open_((.239, .880, .405), (.46, .51, .73), (-.53, .81, -.23))))
        two = _prop(b, a.but(pelvis=(19, 0, 0), spine=(41, -4, 0), head=(3, 4, -3), L=_lay(b, .130, .370, -1, .25), R=tip(.070, .704, .530, (-.70, -.46, .55), (-.45, -.80, -.30), dot, (1, -.4, -.3))))
        three = _prop(b, a.but(spine=(29, 0, 0), head=(-1, 0, 5), L=open_((.215, .824, .402), (.44, .40, .81), (-.61, .78, -.09)), R=open_((.240, .915, .350), (.58, .55, .60), (-.52, .80, -.20))))
    raise_ = Arm("root", (.110, .850, .420), (1, -.8, -.3), (-.30, .15, .94), (-.80, -.50, -.20), LOOSE); lift = raise_.but(at=(.170, .800, .390)); poke = two.add(R=(.004, .034, -.012)); aside = _lay(b, .150, .365, -.75, .65, y=.012)      # aside：左手先从右手底下抽出来，再抬
    away = [(aside, low.R.move(.055, .045, 0)), (lift, low.R.move(.065, .010, .005) if b.f else lift.move(-.020, .030, .010))]; home = [(lift.move(-.010, -.020, 0), a.R.move(.080, .045, .005)), (aside, a.R.move(.050, .040, 0))] if b.f else [(_lay(b, .150, .410, -.80, .60, y=.020), raise_.move(.030, .045, -.010)), (a.L, a.R.move(.060, .040, .030))]
    return Loop(8, [K(0, a), K(.38, a.add(head=(-1, 1, 1), spine=(-1, 0, 0))), K(.68, one.but(spine=a.spine, R=raise_), go=True), K(1.02, one), K(1.24, one.add(head=(4, 0, 0), R=(.004, -.024, .010)), "out"), K(1.48, one.add(R=(.006, -.004, .004)), "out"), K(1.64, one.add(R=(.008, -.012, .004), head=(1, 0, -1))), K(1.92, low.but(R=raise_.move(.010, -.045, -.020)), go=True), K(2.2, low),
                    K(2.52, low.add(head=(1, -1, -1))), K(2.78, two.but(R=raise_.but(at=(.150, .850, .430)), spine=low.spine), go=True), K(3.02, poke), K(3.13, two.add(head=(3, 0, 0), spine=(1, 0, 0)), "in"), K(3.19, two.add(head=(3, 0, 0), spine=(1, 0, 0))), K(3.32, poke, "out"), K(3.41, two.add(head=(3, 0, 0), spine=(1, 0, 0)), "in"), K(3.70, two), K(4.35, two.add(head=(1, 2, 1))), K(4.72, low.add(R=(.080, .050, .020)), go=True), K(5.05, low), K(5.22, low.add(head=(1, 0, 1))), K(5.44, low.but(L=away[0][0], R=away[0][1]), go=True),
                    K(5.66, three.but(spine=low.spine, L=away[1][0], R=away[1][1]), go=True), K(6.0, three), K(6.22, three.add(head=(3, 0, -1 if b.f else 1), L=(.004, -.012, .004)), "out"), K(6.70, three.add(L=(.006, -.008, .002), head=(1, 1, 0))), K(7.06, a.but(L=home[0][0], R=home[0][1]), go=True), K(7.32, a.but(L=home[1][0], R=home[1][1]), go=True), K(7.64, a)], alive(.6))


# 发呆听讲：手里的笔一下一下地晃，听着听着转去看左边窗外——女生放下胳膊，下巴搁到左手背上；男生一直拿拳头顶着腮，右臂往前一伸。回过神来坐直了看回黑板，笔尖在桌上点两下。
@at_desk("SitDesk", pose="sit_desk desk", held=[PEN_], face=((0, "neutral"), (3.7, "distant"), (8.7, "neutral")))
def sit_desk(b):
    g = b.grip("pen"); x, y, z = (.185, .830, .420) if b.f else (.200, .825, .455)
    wag = lambda k, up=0: Arm("root", (x, y + up, z), (1, -.8, -.2), (-.62, .02 + .44 * k, .72), (-.80, -.42 + .30 * k, -.42), g)
    if b.f:
        legs = dict(l=Leg(-.045, .490, 10, -10, -.14), r=Leg(-.050, .280, 14, 16, -.18)); a = _prop(b, _lean(b, .015, (11, 2, 1), (25, 4, 2), (1, 0, 5), L=_lay(b, .060, .345, -1, .12), R=wag(1), **legs))
        c = _prop(b, _lean(b, .050, (18, -4, -3), (37, -8, -6), (-1, -42, -8), L=Arm("head", (.066, -.060, .070), (.5, -1, .2), (-.76, .60, -.20), (-.50, -.75, -.25), Grip(.34, .40, .47, .54, .2, .5, -.6), 5), R=_rest(b, .150, .430), **legs))
        up = _prop(b, a.but(pelvis=(6, -3, 0), spine=(15, -4, 0), head=(-4, 8, -4), L=_lay(b, -.095, .320, -1, .40, y=.105, up=-.03), R=_write(b, .130, .003, .450))); hand = AIR.but(at=(.180, .835, .385), fingers=(-.50, .60, .60), palm=(-.60, -.60, -.50))
        go = [K(3.45, a.but(spine=(28, -2, 0), head=(2, -26, -2), R=_rest(b, .170, .425, .800)), go=True), K(3.9, c.but(spine=(33, -6, -3), head=(-3, -38, -3), L=hand), go=True)]; back = [K(11.5, a)]
    else:
        legs = dict(l=Leg(-.060, .550, 9, -12, .16), r=Leg(-.055, .330, 16, 10, .20)); a = _prop(b, _lean(b, .045, (18, 0, -2), (38, 0, -5), (3, -2, -8), L=_knuckles(), R=wag(1), **legs)); hand = AIR.but(grip=Grip(.50, .55, .60, .65, .4, .6, -.5))
        c = _prop(b, _lean(b, .050, (19, -6, -2), (40, -10, -5), (0, -44, -9), L=_knuckles(), R=_rest(b, .140, .490), **legs))
        up = _prop(b, a.but(hips=(0, -.377, .005), pelvis=(8, -4, 0), spine=(18, -8, 0), head=(-3, 11, 4), L=_lay(b, .085, .325, -1, .04), R=_write(b, .140, .003, .470)))
        go = [K(3.75, a.but(spine=(37, -3, -4), head=(1, -24, -5), R=_rest(b, .180, .460, .805)), go=True)]; back = [K(11.05, a.but(spine=(33, -2, -2), head=(2, 2, -2), L=hand), go=True), K(11.6, a.add(head=(-2, 0, 3)))]
    swing = lambda t0, n: [K(t0 + .19 * i, _prop(b, a.but(R=wag(i % 2, .006 * (i % 2))).add(head=(.6 * (i % 2), 0, 0)), "R"), go=True) for i in range(n)]
    return Loop(12, [K(0, a), *swing(.45, 5), K(1.6, a), *swing(2.1, 3), K(2.95, a.add(head=(0, -4, 0))), *go, K(4.4, c.add(head=(-2, 0, 2))), K(4.8, c.add(spine=(1, 0, 0))), K(6.1, c.add(head=(1, 4, 1))), K(6.9, c.add(spine=(-2, 0, 0), head=(-1, 2, 0))), K(7.6, c.add(spine=(2, 0, 0), head=(2, -3, 0))), K(8.4, c.add(head=(0, -1, 0))),
                     K(8.65, _prop(b, c.add(head=(-4, 4, 2) if b.f else (1, 3, 1)).but(L=c.L.move(.010, -.040, .040) if b.f else c.L.move(.055, 0, .015)), "L"), go=True), K(8.95, up.but(spine=(28, -5, -1), head=(0, -14, -2), L=hand, R=_rest(b, .150, .440, .800)), go=True), K(9.35, up), K(9.75, up.add(R=(0, .026, -.004)), "out"), K(9.86, up.add(head=(1.5, 0, 0)), "in"), K(10.02, up.add(R=(0, .022, -.004)), "out"), K(10.13, up.add(head=(1, 0, 0)), "in"), K(10.7, up), *back], alive(.6))


# 认真听课：看着黑板点点头，低头记一行；抬头，女生歪过去绕开前面的人再看一眼，男生靠回来拿笔点着本子琢磨；想明白了，头换一边歪着又记一行。左手压着本子。
@at_desk("SitClass", pose="sit_class", held=[PEN_, PAD], face=((0, "neutral"), (2.3, "focus"), (4.9, "neutral"), (7.0, "focus"), (9.2, "neutral")))
def sit_class(b):
    legs = dict(l=Leg(.024, .322, 4, 0, -.13), r=Leg(.078, .176, 4, 12, -.12)) if b.f else dict(l=Leg(.175, .300, 22, 0, .34), r=Leg(.140, .180, 12, 16, .30)); press = _lay(b, .082, .350, -1, .22, y=.020, up=.06)
    lean = lambda z, low, high, head, R: _prop(b, _lean(b, z, low, high, head, L=press, R=R, **legs)); pen = lambda x, y, z=.445: _write(b, x, y, z)
    if b.f:
        a, c, c2 = lean(0, (8, 0, 0), (18, 4, 0), (-3, 6, 3), pen(.115, .022, .405)), lean(.012, (11, 0, 0), (26, 2, -1), (17, 5, -3), pen(.095, .013)), lean(.016, (12, 0, 0), (28, -4, 4), (16, -3, 5), pen(.110, .013))
        d = lean(.012, (11, 0, 8), (24, 4, 23), (-4, -8, 1), _rest(b, .215, .420)); d = _prop(b, d.but(L=_lay(b, .100, .335, -.80, .60, y=.020, up=.06))); go, back = [K(4.95, d.but(head=(5, 1, 0)), go=True)], [K(6.95, a.but(head=(4, 2, 0), spine=(23, 2, 0)), go=True)]
    else:
        a, c, c2 = lean(.010, (10, 0, 0), (22, -4, -2), (-2, -4, -4), pen(.120, .022, .425)), lean(.025, (13, 0, 0), (31, 0, 0), (16, 5, 3), pen(.095, .013)), lean(.030, (14, 0, 0), (33, 4, -4), (15, -4, -4), pen(.110, .013))
        d = _prop(b, _lean(b, .015, (12, 0, 0), (28, 6, 2), (6, -8, 5), L=Arm("head", (.060, -.118, .068), (.6, -1, .2), (-.62, .66, .42), (-.30, .45, -.84), Grip(.30, .62, .70, .76, .05, .2, -.6), 4), R=pen(.100, .013), **legs))
        half = Arm("root", (.150, .830, .400), (1, -.8, -.2), (-.72, .36, .59), (-.48, -.45, -.75), Grip(.34, .52, .58, .64, .2, .4, -.7)); go, back = [K(4.82, d.but(head=(10, -2, 4), L=half), go=True)], [K(6.88, c2.but(head=(9, -5, 0), spine=(30, 4, -1), L=half), go=True)]
    dots = [] if b.f else [K(5.75, d.add(R=(0, .024, 0)), "out"), K(5.86, d, "in"), K(6.04, d.add(R=(0, .020, 0)), "out"), K(6.15, d, "in")]
    return Loop(10, [K(0, a), K(1.0, a.add(head=(0, -2, 0))), K(1.35, a.add(head=(6, -1, 0))), K(1.65, a.add(head=(-1, 0, 0))), K(2.15, a.add(head=(9, -2, -2), spine=(2, 0, 0)), go=True), K(2.55, c), K(4.55, c.add(head=(-1, 2, 0))), *go, K(5.35, d), *dots, K(6.6, d.add(head=(-1, 1, 1))), *back, K(7.3, c2), K(8.8, c2.add(head=(-1, 1, 0))), K(9.4, a)], alive(.55), _lines((2.7, 4.5), (7.45, 8.75)))


# 看书：书立在桌上，看完一页，捏着页边翻过去，下一页有意思。女生两手扶着，把头发别到耳后，顺势撑着头往下看；男生一手扶书、拳头顶着腮，翻过去两手扶着看一会儿，又顶回去。
@at_desk("SitRead", pose="sit_read", held=[BOOK, *(_leaf(d, round(4.88 + .08 * i, 2)) for i, d in enumerate((43, 52, 62, 77, 96, 113, 125, 136, 147)))], face=((0, "neutral"), (6.6, "gentle"), (11.4, "neutral")))
def sit_read(b):
    low, high = Arm("root", (.214, .776, .390), (.8, -1, -.2), (-.60, .10, .79), (-.79, .06, -.61), Grip(.46, .49, .53, .58, .30, .60, -.6)), Arm("root", (.206, .824, .386), (.8, -1, -.2), (-.56, .46, .69), (-.78, .06, -.62), Grip(.42, .46, .50, .55, .30, .60, -.8))
    pick = Grip(.36, .42, .50, .58, .35, .8, -.4); page = lambda x, y, z, fx=-.40: Arm("root", (x, y - .014, z), (.9, -1, -.1), (fx, .35, .84), (-.80, -.40, .10), pick)
    if b.f:
        legs = dict(l=b.table.r, r=b.table.l); a = _prop(b, _lean(b, 0, (9, -2, 0), (20, -2, 0), (15, -6, 3), L=low, R=high, **legs)); off = []
        ear = _prop(b, a.but(spine=(19, 2, 1), head=(13, -2, -6), R=Arm("head", (.128, -.050, .070), (.6, -1, .2), (-.22, .90, -.38), (-.92, -.14, -.36), Grip(.10, .34, .48, .58, .3, .5, -.4), 5)))
        c = _prop(b, _lean(b, .020, (13, 0, 1), (28, 0, 5), (12, -4, 9), L=low, R=_palm(at=(.096, -.070, .082), fingers=(-.08, .95, -.30), palm=(-.92, .06, -.38), grip=Grip(.30, .36, .43, .50, .2, .4, -.8)), **legs))
    else:
        legs = dict(l=Leg(.150, .450, 20, -6, .22), r=Leg(.120, .180, 12, 22, .28)); a = _prop(b, _lean(b, .025, (14, 0, 2), (32, -2, 5), (13, -4, 8), L=low, R=_knuckles(), **legs))
        c = _prop(b, a.but(hips=(0, -.377, .005), pelvis=(9, 0, 0), spine=(21, 0, 0), head=(14, -4, -3), R=high)); off = [K(4.12, a.but(spine=(30, -1, 3), head=(12, 2, 3), R=OUT.move(.010, .015, -.035)), go=True)]
    turning = lambda R, yaw, tilt=0: a.but(pelvis=(11, 0, 0) if b.m else a.pelvis, spine=(26, 1, 1) if b.m else (20, 0, 0), head=(14, yaw, tilt), R=R)
    flip = [K(3.9, a.add(head=(1, 10, -2))), *off, K(4.35, turning(page(.236, .885, .300), 6), go=True), K(4.72, turning(page(.212, .892, .308), 7)), K(4.95, turning(page(.176, .902, .284), 5), go=True), K(5.30, turning(page(.040, .900, .286, -.50), -3), go=True), K(5.62, turning(page(-.040, .880, .330, -.60), -8)), K(6.02, turning(page(.090, .860, .290), -8), go=True)]
    if b.f: return Loop(12, [K(0, a), K(1.6, a.add(head=(0, 5, -1))), K(3.0, a.add(head=(1, 11, -2))), *flip, K(6.5, a), K(7.4, a.add(head=(0, 5, -1))), K(7.85, ear.but(R=ear.R.move(.040, -.060, .060)), go=True), K(8.25, ear), K(8.6, ear.add(R=(-.004, -.012, -.030))), K(9.2, c), K(10.2, c.add(head=(1, 6, 0))), K(10.9, c.add(head=(1, 9, -1))), K(11.3, a.but(spine=(23, 0, 2), head=(13, 0, 4), R=c.R.move(.050, -.060, .060)), go=True), K(11.7, a.add(head=(-1, 0, 0)))], alive(.6))
    return Loop(12, [K(0, a), K(1.6, a.add(head=(0, 4, 0))), K(3.0, a.add(head=(1, 9, 0))), *flip, K(6.55, c), K(7.8, c.add(head=(0, 5, 1))), K(9.0, c.add(head=(1, 9, 2))), K(9.5, a.but(spine=(27, 0, 2), head=(12, 2, 1), R=OUT.move(.010, -.005, -.055)), go=True), K(10.1, a.add(head=(-2, 0, -3))), K(10.6, a.add(head=(1, 0, 0))), K(11.2, a)], alive(.6))


# 吃便当：左手扶着盒边，夹起一块送到嘴边，嚼两下，再夹一块。女生每口都坐直了嚼，第二口闭着眼，头跟着晃，嚼完筷子伸到盒子上头挑；男生埋着头连吃两口，中间只抬眼看一下，然后才直起身来慢慢嚼，挑下一样。
@at_desk("SitEat", pose="sit_eat", held=[STICKS, BENTO, _bite(.45), _bite(3.35)], face=((0, "smile"), (.95, "excited"), (1.4, "happy"), (3.85, "excited"), (4.3, "relief"), (8.2, "happy"), (10.7, "smile")),
         boy=((0, "neutral"), (.95, "excited"), (1.4, "happy"), (3.85, "excited"), (4.3, "happy"), (5.2, "relief"), (8.2, "think"), (11.1, "neutral")))
def sit_eat(b):
    legs = dict(l=Leg(.070, .190, -8, 12, -.17), r=Leg(.070, .150, -8, 14, -.17)) if b.f else dict(l=Leg(.108, .090, 12, 38, .28), r=Leg(.130, .300, 16, 0, .26)); g = b.grip("cook_chopsticks")
    edge = Arm("root", (.188 if b.f else .200, .782 if b.f else .790, .306), (1, -.4, -.4), (-.32, -.16, .93), (-.64, -.74, -.30), Grip(.16, .20, .26, .36, .35, .85, -.5)); dip = lambda x, y, z: _aim(b, STICKS, TIP, (x, .71 + y, z), (-.42, .21, .88), (-.81, -.52, -.26))
    sit = lambda z, low, high, head, R=edge: _prop(b, _prop(b, _lean(b, z, low, high, head, L=edge, R=R, **legs), "R"), "L", .720); bite = lambda p: _mouth(b, p, STICKS, TIP, (-.29, .87, .40), (-.74, .07, -.67)); up = lambda p: p.but(R=_prop(b, p.but(R=dip(.060, .150, .385)), "R").R, head=(9, 2, 0)); off = lambda p, *head: p.but(head=head).add(R=(.050, -.020, .030))
    if b.f:
        a = sit(.010, (10, 0, 0), (24, 0, 0), (13, 3, 2), dip(.050, .034, .420)); two = _prop(b, a.but(head=(13, -3, -2), R=dip(.085, .034, .430)), "R"); c = bite(sit(.020, (12, 0, 0), (28, 0, 0), (4, 0, -2)))
        d = sit(0, (7, 0, 0), (16, 0, 0), (-3, 0, 8), Arm("root", (.190, .850, .380), (.8, -1, 0), (-.30, .60, .74), (-.75, -.30, -.55), g)); eat = [K(2.35, d.but(head=(2, -4, -4))), K(2.6, d.but(head=(4, -3, -3)))]
        rest = [K(5.4, d), K(6.5, d.add(head=(1, 2, -9))), K(7.6, d.add(head=(0, 0, 1))), K(8.5, _prop(b, d.but(head=(3, 9, -3), spine=(18, 2, 0), R=dip(.075, .062, .395)), "R")), K(9.2, _prop(b, d.but(head=(2, 12, -3), spine=(18, 2, 0), R=dip(.075, .055, .398)), "R")), K(9.9, _prop(b, d.but(head=(2, 9, -2), spine=(18, 2, 0), R=dip(.070, .062, .400)), "R")), K(10.75, d.but(head=(8, 3, 0), spine=(20, 0, 0)), go=True)]; chew = _during((1.6, 3.0), (4.6, 10.5), hz=2, head=(1.3, 0, .5))
    else:
        a = sit(.030, (16, 0, 0), (36, 0, 0), (12, 3, -2), dip(.050, .034, .420)); two = _prop(b, a.but(head=(13, -3, 0), R=dip(.085, .034, .430)), "R"); c = bite(sit(.035, (18, 0, 0), (40, 0, 0), (4, 0, 2)))
        d = sit(.005, (9, 0, 0), (20, 0, 0), (-2, 6, -5), Arm("root", (.200, .850, .400), (.8, -1, 0), (-.30, .60, .74), (-.75, -.30, -.55), g)); over = lambda x, z, low=13, high=28: sit(.030, (low, 0, 0), (high, 0, 0), (11, 4 if x > 0 else -3, 0), dip(x, .085, z)); eat = [K(2.3, over(.020, .400, 16, 36).but(head=(2, -9, 4))), K(2.62, over(.030, .410, 16, 36).but(head=(3, -7, 3)))]
        rest = [K(5.4, d), K(6.6, d.add(head=(1, -3, 2))), K(7.8, d.add(head=(0, 1, 0))), K(8.5, over(.060, .440)), K(9.0, over(.060, .440).add(R=(.004, .004, 0))), K(9.5, over(-.030, .420)), K(10.1, over(-.030, .420).add(R=(0, .004, .004))), K(10.7, over(.050, .420))]; chew = _during((1.5, 2.9), (4.5, 8.2), hz=1.8, head=(1.5, 0, .3))
    take = lambda p, t: [K(t, p.add(R=(0, -.005, 0))), K(t + .40, up(p), go=True), K(t + .85, c), K(t + 1.08, c.add(head=(-1, 0, 0))), K(t + 1.45, off(c, 1, 0, 2 if b.f else 0), go=True)]
    return Loop(12, [K(0, a), *take(a, .45), *eat, K(3.05, two), *take(two, 3.35), *rest, K(11.4, a)], alive(.5), chew)


# 埋头写作业：左手撑着头，一行一行地写；写不下去了停下来，笔杆抵着嘴想，想到了趴低些接着写，左臂横在纸边上。女生歪着头往上看，男生先抓抓头发，皱着眉盯着纸。
@at_desk("SitWrite", pose="sit_write", held=[PEN_, SHEET], face=((0, "focus"), (4.3, "think"), (8.0, "focus")))
def sit_write(b):
    legs = dict(l=Leg(.040, .290, 6, 0, -.14), r=Leg(.046, .110, 5, 34, -.14)) if b.f else dict(l=b.table.r, r=b.table.l); flat_ = _lay(b, .085, .345, -1, .22, y=.022, up=.12); bite = (-.68, .43, .59), (-.33, -.92, .20), (.005, .011, .090)
    if b.f:
        a = _prop(b, _lean(b, .035, (16, 2, -2), (36, 0, -6), (15, 6, -9), L=Arm("head", (.092, -.058, .092), (.5, -1, .2), (-.12, .90, -.42), (-.88, -.02, -.47), Grip(.55, .60, .66, .72, .45, .6, -.6), 4), R=_write(b, .075, .014, .440), **legs))
        c = _mouth(b, _prop(b, _lean(b, .040, (16, 0, 0), (35, 2, 0), (-3, 12, 6), L=flat_, R=flat_, **legs)), PEN_, END, *bite)
        e = _prop(b, _lean(b, .040, (18, 0, 0), (39, 6, 3), (14, -4, 6), L=_lay(b, .030, .335, -1, .15, y=.022, up=.10), R=_write(b, .095, .014, .450), **legs)); stuck = []
    else:
        a = _prop(b, _lean(b, .040, (20, 0, -2), (44, 0, -6), (12, 6, -8), L=Arm("head", (.096, -.036, .066), (.5, -1, .2), (-.10, .90, -.42), (-.90, .10, -.40), Grip(.55, .60, .65, .70, .4, .5, -.4), 4), R=_write(b, .075, .014, .455), **legs))
        c = _mouth(b, _prop(b, _lean(b, .040, (17, 0, 0), (38, -2, 0), (5, 4, -5), L=flat_, R=flat_, **legs)), PEN_, END, *bite)
        e = _prop(b, _lean(b, .045, (19, 0, 0), (46, -8, -5), (10, 6, -9), L=_lay(b, .045, .425, -.94, .34, y=.012, up=.10), R=_write(b, .100, .014, .440), **legs)); stuck = [K(3.55 + .15 * i, a.but(L=Arm("head", (.118, .050 + .022 * (i % 2), .030), (.7, -1, .1), (-.62, .74, -.25), (-.72, -.66, -.20), Grip(*(.30 + .22 * (i % 2),) * 4, .3, .5, -.2), 6)).add(R=(.010, .022, 0), head=(-3, 2 * (i % 2), 3)), go=True) for i in range(5)] + [K(4.36, a.but(head=(9, 5, -3), L=Arm("root", (.240, .925, .315), (1, -.9, .1), (-.42, .82, .40), (-.80, -.52, -.28), Grip(.48, .56, .64, .70, .3, .5, -.7)), R=_write(b, .085, .060, .440)), go=True)]
    return Loop(12, [K(0, a), K(3.3, a.add(head=(-1, 1, 0))), *(stuck or [K(3.75, a.add(R=(.012, .020, 0), head=(-2, 0, 1)))]), K(4.5 if b.f else 4.62, c.but(spine=(36, 1, -2), head=(9, 5, 0), L=AIR, R=_write(b, .090, .110, .425)), go=True), K(5.05 if b.f else 5.12, c), K(5.9, c.add(head=(-1, 3, -2))), K(6.8, c.add(head=(1, -3, 1))), K(7.55, c.add(head=(-2, -1, 0))), K(7.95, e.but(head=(9, 4, 2), R=_write(b, .085, .100, .425)), go=True), K(8.4, e), K(10.3, e.add(head=(-1, 1, 0))),
                     K(10.75, a.but(spine=(33, 0, -3), head=(12, 5, -3), L=AIR, R=e.R.move(.010, .045, -.010)), go=True), K(11.3, a.add(head=(-2, 0, 2), R=(0, .010, 0)))], alive(.5), _lines((.15, 1.65), (1.8, 3.25), (8.5, 10.25)))
