"""社团和玩：乐队四个人、台下的、跳舞机、谢幕、「成了！」。都按 120 拍，一拍 .5 秒；跟着拍子的一律 8 秒，四小节。"""
from k import *
from k.clip import _weights


def _mix(ps):
    """几副姿势按份量加成一副，一个数一个数地加（手要从同一处量）。"""
    a = ps[0][0]
    if a is None or isinstance(a, str): return a
    if isinstance(a, (int, float)): return sum(p * w for p, w in ps)
    if isinstance(a, tuple): return tuple(_mix([(p[i], w) for p, w in ps]) for i in range(len(a)))
    return replace(a, **{n: _mix([(getattr(p, n), w) for p, w in ps]) for n in a.__dataclass_fields__})
def _ease(u): u = max(0, min(1, u)); return u * u * (3 - 2 * u)
def _hump(t, a, z, edge): return min(_ease((t - a) / edge), _ease((z - t) / edge))
def _beat(t, late=0, n=1): return .5 + .5 * math.cos(2 * math.pi * n * (t - late) / .5)          # 踩在拍子上是 1，两拍中间是 0
def _play(keys, hands, *layers):
    """身子照关键姿势走，手每一帧现摆：按着弦、敲着鼓的手不能晚半拍。hands(这一刻的姿势, 秒) → 姿势。"""
    ks = Loop(8, keys).keys; return Cycle(8, lambda u: hands(_mix(_weights(ks, u * 8, True)), u * 8), *layers)


# ---------------------------------------------------------------- 乐队
_UP = (.404, .910, -.094)                                  # 琴弦的横向：右手往上抬是正
# 左手怎么握住琴颈，照他俩的手指一节一节算的：比目录里的按弦点挪多少、手指朝哪、掌心朝哪、四指和拇指。虎口卡着琴颈，四指从下沿绕上来按弦，拇指从背后顶到上沿。
_HOLD = dict(guitar_electric=((-.055, .051, -.012), (.544, .044, .838), (-.225, .970, .095), Grip(.33, .42, .45, .47, -.02, 1.16, -.48)), bass_electric=((-.079, .051, -.045), (.514, .210, .832), (-.466, .882, .066), Grip(.315, .415, .45, .47, -.015, 1.16, -.44)))
def _hold(b, id, elbow, f):
    """左手握在第 f 品。"""
    move, fingers, palm, grip = _HOLD[id]; return replace(b.strings(id, "L", elbow, f).move(*move), fingers=fingers, palm=palm, grip=grip)
def _neck(b, id, elbow, t, moves, slide=.14):
    """弹到这一刻左手在哪。moves：[(秒, 品), …]，到点就已经按下去了，之前 slide 秒里松开一点滑过去；单数、双数两个和弦手指按得不一样。"""
    i = max(k for k, m in enumerate(moves) if m[0] <= t + 1e-6); f, (z, g) = moves[i][1], moves[(i + 1) % len(moves)]; u = _ease((t - (z or 8)) / slide + 1); off = 4 * u * (1 - u) * (f != g)
    p = _hold(b, id, elbow, f + (g - f) * u); odd = (i + u) % 2; odd = min(odd, 2 - odd)
    return replace(p, at=tuple(v - .014 * off * n for v, n in zip(p.at, p.palm)), grip=Grip(*(p.grip.row() * (1 - .35 * off) + np.array((.01, -.07, .02, -.09, 0, 0, -.12)) * odd)))

# 吉他：重心压在右腿上，低着头看左手，一路扫；第二小节末尾头一甩抬起来冲台下笑；右脚退半步，仰着身子推高把位；埋下头狠扫一拍，手顺着甩过头顶等它响着，再砸下来接着扫。
GUITAR = [Take("guitar_electric")]
@move("Guitar", sex="m", pose="guitar", beat=True, who="crowd_boy_a", say="GuitarHold", held=GUITAR, face=((0, "gentle"), (2.9, "grin"), (4.1, "laugh"), (6.0, "gentle"), (7.0, "grin")))
def guitar(b):
    look = Pose(hips=(.036, -.026, .010), pelvis=(-2, -8, -6), spine=(6, -10, 4), head=(6, -24, -6), l=Leg(.165, .075, 28, 0, .34), r=Leg(.150, -.050, 12, 0, .10))
    up = look.but(hips=(-.026, -.022, .015), pelvis=(-3, 4, 4), spine=(-8, 2, 6), head=(-10, 12, 2), l=Leg(.165, .075, 28, 0, .20), r=Leg(.150, -.050, 12, 20, .16))
    solo = look.but(hips=(-.030, -.050, .050), pelvis=(-4, -4, 2), spine=(-10, -6, 11), head=(-20, -6, -2), l=Leg(.165, .075, 28, 0, .16), r=Leg(.185, -.110, 20, 6, .10))
    dig = solo.but(hips=(.012, -.056, .012), pelvis=(0, -6, -4), spine=(9, -10, 4), head=(5, -20, -5))
    ring = solo.but(hips=(-.010, -.014, .008), pelvis=(-4, 6, 3), spine=(-6, 10, 1), head=(-6, 3, -7), l=Leg(.165, .075, 28, 0, .20), r=Leg(.185, -.110, 20, 18, .16))
    keys = [K(0, look), K(2.45, look.add(spine=(1, 1, 0), head=(0, 5, 2))), K(2.68, look.add(hips=(-.008, -.010, 0), spine=(5, 2, 0), head=(9, 4, -2)), go=True), K(2.96, up.add(spine=(-2, 0, 0), head=(-5, 1, 2))), K(3.18, up), K(3.72, up.add(head=(2, -4, -3))), K(3.96, step(up, solo, "r"), go=True), K(4.22, solo), K(5.70, solo.add(spine=(-2, 1, 1), head=(-3, 4, 2))), K(6.30, dig), K(6.82, dig.add(hips=(0, -.012, 0), spine=(3, 0, 0), head=(2, 0, 0)), go=True), K(7.10, ring.add(spine=(-2, 0, 0), head=(-3, 0, 0))), K(7.55, ring), K(7.80, step(ring, look, "r"), go=True)]
    frets = [(0, 3), (1, 5), (2, 1), (3, 3), (4, 7), (5, 5), (5.5, 7), (6, 5), (6.5, 3), (7, 1)]
    fling = Arm("chest", (.400, .255, .058), (.7, -1, -.2), (.50, .85, .14), (-.78, .34, .52), Grip(.24, .27, .34, .42, .25, .5, -.15), 7)
    def hands(p, t):
        lead, w = _hump(t, 4.0, 6.0, .3), min(_ease((t - 7.02) / .50), _ease((7.97 - t) / .39)); s = -math.sin(2 * math.pi * t / .5) * (1 - .70 * lead) * (1 - w) * (1.2 if int(t / .5 + .25) % 2 else .85); arc = 4 * w * (1 - w)
        R = b.strings("guitar_electric", "R", (1, -.6, -.35)); R = replace(R, at=tuple(v + .046 * s * u + (.050 * arc, 0, .010 * abs(s) + .035 * arc)[i] for i, (v, u) in enumerate(zip(R.at, _UP))), fingers=tuple(v + .42 * s * u for v, u in zip(R.fingers, _UP)))
        return p.but(L=_neck(b, "guitar_electric", (-.05, -1, -.10), t, frets), R=_mix([(R, 1 - w), (fling, w)]))
    def beat(t, T): n = 1 - _hump(t, 7.0, 7.95, .15); a = 1 - _hump(t, 2.6, 7.95, .3); return dict(hips=(0, -.010 * _beat(t) * n, 0), head=(3.5 * _beat(t, .04) * n, 0, 0), spine=(1.5 * _beat(t, .02) * n, 0, 0), l=dict(heel=12 * (1 - _beat(t)) * a), r=dict(heel=-12 * _beat(t) * _hump(t, 2.9, 3.9, .2)))
    return _play(keys, hands, beat)

# 吉他手停下来跟人说话：右手搭在琴角上，左手扶着琴颈；说到一半手翻起来比划一下；右脚往里收，换条腿站，手搭到琴尾上，再摊一下手。
@move("GuitarHold", sex="m", who="crowd_boy_a", held=GUITAR, face=((0, "smile"), (2.7, "grin"), (4.7, "gentle"), (6.0, "grin"), (7.4, "smile")))
def guitar_hold(b):
    neck = lambda f: _hold(b, "guitar_electric", (-.05, -1, -.10), f); horn = Arm("chest", (.125, -.092, .150), (.9, -.9, -.5), (-.62, -.28, .73), (-.18, -.90, -.38), Grip(.42, .48, .56, .66, .10, .20, -.50)); tail = Arm("chest", (.312, -.158, .118), (.5, -.5, -1), (-.42, -.30, .86), (-.35, -.90, -.25), Grip(.30, .36, .44, .52, .05, .10, -.45))
    a = Pose(hips=(.022, -.012, .010), pelvis=(-2, -8, -4), spine=(1, -5, 3), head=(-3, 6, -6), l=Leg(.165, .075, 28, 0, .20), r=Leg(.150, -.050, 12, 0, .08), L=neck(3), R=horn)
    say = a.but(hips=(-.006, -.012, .010), pelvis=(-2, 0, 0), spine=(-2, 8, -1), head=(-2, -3, 6), R=Arm("chest", (.268, -.070, .195), (.45, -1, -.45), (.62, .52, .58), (-.45, .82, .05), Grip(.08, .16, .27, .38, .10, .25, -.35)))
    c = a.but(hips=(-.036, -.014, .012), pelvis=(-1, 14, 5), spine=(1, 14, -4), head=(-6, -20, 5), l=Leg(.165, .075, 28, 0, .24), r=Leg(.110, -.030, 24, 0, .06), L=neck(5), R=tail)
    you = c.but(hips=(-.004, -.014, .012), pelvis=(-1, 6, 0), spine=(4, 2, 0), head=(2, -10, -5), R=Arm("chest", (.330, -.125, .130), (.45, -1, -.55), (.82, .28, .50), (-.50, .84, .18), Grip(.10, .17, .26, .37, .12, .25, -.35)))
    up = lambda p, q, k: replace(q.R, at=tuple(u + (v - u) * k + w for u, v, w in zip(p.R.at, q.R.at, (.020, .012, .015))), fingers=(-.05, -.20, 1), palm=(-1, .25, .05), grip=SOFT)                # 手从弦前面绕出来：先竖着提起来，再翻开
    return Loop(8, [K(0, a), K(2.25, a.add(spine=(1, 1, 0), head=(1, -5, 2))), K(2.62, a.but(hips=(.010, -.014, .010), spine=(2, -2, 2), head=(3, 2, 0), R=up(a, say, .45)), go=True), K(2.98, say.add(spine=(-1, 1, 0), head=(-2, 0, 1), R=(.008, .016, 0))), K(3.25, say), K(4.10, say.add(spine=(1, -1, 0), head=(2, 3, -2), R=(-.006, -.012, .004))), K(4.52, step(say, c, "r", R=up(c, say, .5)), go=True), K(4.98, c), K(5.70, c.add(spine=(1, 0, 0), head=(1, 3, -1))), K(6.02, you.but(hips=(-.014, -.014, .012), spine=(2, 9, -1), head=(4, -4, 2), R=up(c, you, .5)), go=True), K(6.36, you), K(7.05, you.add(spine=(1, 1, 0), head=(-1, 2, 2), R=(-.004, -.010, 0))), K(7.44, step(you, a, "r", R=up(a, you, .5)), go=True), K(7.85, a.add(spine=(0, -1, 0)))], alive(.8))

# 贝斯：两脚开得宽，右脚在前点着拍子，半天才点一下头；第二小节末尾右脚收回来，扭头跟鼓手对一眼；再沉下膝盖低头闷弹一小节。弹的是江渡，个子高、手臂短，导出和按弦都照他的骨架。
BASS = [Take("bass_electric")]
@move("Bass", sex="m", pose="bass", beat=True, who="band_bass", say="BassHold", held=BASS, face=((0, "neutral"), (3.4, "grin"), (5.3, "focus"), (7.5, "neutral")))
def bass(b):
    a = Pose(hips=(-.014, -.026, .012), pelvis=(-4, 12, 4), spine=(3, 8, -2), head=(-1, 4, 4), l=Leg(.165, .000, 20, 0, .22), r=Leg(.205, .110, 26, 0, .34))
    eye = a.but(hips=(.010, -.020, .010), pelvis=(-4, 16, 0), spine=(-2, 18, 1), head=(-6, 22, -5), l=Leg(.165, .000, 20, 0, .16), r=Leg(.185, .020, 34, 0, .24))
    dig = eye.but(hips=(-.004, -.036, -.012), pelvis=(2, -8, -1), spine=(5, -12, 1), head=(2, -18, -6), l=Leg(.165, .000, 20, 0, .30), r=Leg(.185, .020, 34, 0, .44))
    keys = [K(0, a), K(1.5, a.add(hips=(.004, 0, 0), spine=(0, 2, 0), head=(1, -6, -2))), K(2.85, a.add(head=(0, 4, 1))), K(3.22, step(a, eye, "r", head=(0, 16, 0)), go=True), K(3.62, eye), K(5.05, eye.add(spine=(1, -2, 0), head=(2, -5, 3))), K(5.62, dig), K(7.05, dig.add(hips=(.004, -.004, 0), spine=(1, 1, 0), head=(1, 4, 3))), K(7.50, step(dig, a, "r"), go=True), K(7.88, a)]
    frets = [(0, 3), (1, 1), (2, 3), (3, 5), (4, 7), (5, 5), (5.5, 7), (6, 5), (6.5, 3), (7, 1)]
    def hands(p, t):                                       # 食指、中指一下一下轮着拨，拨在八分音符上
        i, m = (_beat(t, .04 + d) ** 2 for d in (0, .25)); R = b.strings("bass_electric", "R", (1, -.6, -.35)).move(-.025 - .004 * (i + m), -.015 + .006 * (i + m), -.004)
        return p.but(L=_neck(b, "bass_electric", (-.10, -1, .02), t, frets), R=replace(R, grip=Grip(.30 + .20 * i, .32 + .20 * m, .44, .50, .37, .9, -.3)))
    def beat(t, T): put = 1 - _hump(t, 2.9, 7.95, .2); return dict(hips=(0, -.011 * _beat(t), 0), head=(4.5 * _beat(t, .08, .5) - 1, 0, 0), spine=(1.2 * _beat(t, .05), 0, 0), r=dict(heel=-11 * (1 - _beat(t)) * put), l=dict(heel=9 * (1 - _beat(t)) * _hump(t, 3.6, 7.2, .3)))
    return _play(keys, hands, beat)

# 贝斯手停下来听人说话：右手搭在琴身上沿，左手扶着琴颈，话少，眼睛往旁边躲；抬手扶一下脖子上的耳机；换条腿站，手搭到琴角上，后来翻一下手，算是回答了。
@move("BassHold", sex="m", who="band_bass", held=BASS, face=((0, "neutral"), (2.7, "shy"), (4.7, "neutral"), (6.2, "gentle"), (7.4, "neutral")))
def bass_hold(b):
    neck = lambda f: _hold(b, "bass_electric", (-.10, -1, .02), f); lay = Arm("chest", (.236, -.178, .098), (.6, -.5, -.9), (-.36, -.42, .83), (-.12, -.95, -.35), Grip(.30, .36, .44, .54, .26, .35, -.45))
    a = Pose(hips=(-.006, -.022, .010), pelvis=(-3, 10, 3), spine=(4, 6, -1), head=(-1, 10, -4), l=Leg(.165, .000, 20, 0, .16), r=Leg(.205, .110, 26, 0, .24), L=neck(3), R=lay)
    ear = a.but(hips=(-.002, -.020, .006), pelvis=(-3, 6, 2), spine=(1, 2, -2), head=(2, -16, 6), R=Arm("chest", (.146, -.035, .118), (.4, -1, -.45), (-.42, .90, .08), (-.80, -.32, -.50), Grip(.24, .26, .30, .36, .40, .50, -.50)))
    c = a.but(hips=(.024, -.016, .004), pelvis=(-2, -4, -4), spine=(4, -6, 3), head=(4, -18, 5), l=Leg(.165, .000, 20, 0, .06), r=Leg(.180, .060, 34, 0, .30), L=neck(4), R=Arm("chest", (.118, -.108, .150), (.9, -.9, -.5), (-.64, -.30, .71), (-.18, -.89, -.42), Grip(.42, .48, .56, .66, .10, .20, -.50)))
    meh = c.but(hips=(.006, -.014, .004), spine=(3, 2, 1), head=(-1, 8, -5), R=Arm("chest", (.318, -.135, .112), (.4, -1, -.65), (.82, .26, .50), (-.54, .82, .18), Grip(.16, .24, .34, .46, .14, .3, -.35)))
    lift = Arm("chest", (.215, -.105, .175), (.8, -1, -.5), (-.30, .35, .88), (-.75, -.55, -.10), Grip(.34, .40, .48, .56, .24, .4, -.45)); off = Arm("chest", (.250, -.150, .145), (.6, -.9, -.6), (-.05, -.10, 1), (-.75, -.35, -.10), SOFT)      # 手离开琴身、放回去都从这儿过
    return Loop(8, [K(0, a), K(2.25, a.add(spine=(-1, -1, 0), head=(1, 5, 2))), K(2.68, a.but(hips=(-.004, -.024, .008), spine=(3, 4, -1), head=(3, 0, 2), R=lift), go=True), K(3.10, ear), K(4.15, ear.add(spine=(1, 1, 0), head=(1, 3, -2))), K(4.58, step(ear, c, "r", R=lift), go=True), K(5.00, c), K(5.85, c.add(spine=(1, 0, 0), head=(1, -4, -1))), K(6.12, c.but(spine=(4, -1, 2), head=(1, 0, 0), R=off), go=True), K(6.45, meh), K(7.00, meh.add(spine=(1, 0, 0), head=(1, 2, 1), R=(-.002, -.006, 0))), K(7.40, step(meh, a, "r", R=off), go=True), K(7.80, a.add(head=(1, 2, 0)))], alive(.7))

# 主唱：右手一直扶着架子上的话筒（话筒头高 1.35、身前 .22 米，朝人斜着），两小节换一个样子：左手摊在身侧，像把歌递给台下；两只手捧住话筒闭眼轻轻唱；踏出一步把手伸向台下；攥着拳往下一蓄，仰头闭眼把高音顶上去，手张开举到头边上。
@move("Sing", pose="sing", beat=True, who="band_vocal", say="Talk", face=((0, "grin"), (1.95, "sigh"), (3.8, "excited"), (5.8, "laugh"), (7.6, "grin")))
def sing(b):
    hold = b.grip("mic_hand"); mic = Arm("root", (.054, 1.262, .286), (.6, -1, -.3), (-.56, .78, .27), (-.73, -.32, -.60), hold)
    a = Pose(hips=(-.008, -.006, .004), pelvis=(2, 8, 2), spine=(3, -2, -2), head=(-2, 4, 6), l=Leg(.075, -.020, 8, 0, .02), r=Leg(.062, .045, 14, 16, -.14), R=mic, L=Arm("chest", (.345, -.205, .075), (.3, -.85, -.7), (.93, .02, .36), (-.22, .80, .56), Grip(.08, .14, .21, .30, .10, .2, -.25)))
    soft = a.but(hips=(.008, -.007, -.004), pelvis=(3, -6, -2), spine=(6, -8, 2), head=(3, -8, -7), l=Leg(.050, -.085, 16, 26, -.16), r=Leg(.078, -.024, 10, 0, .02), L=Arm("root", (.040, 1.180, .300), (.15, -1, -.35), (-.38, .85, .36), (-.87, -.20, -.45), hold))
    out = soft.but(hips=(-.014, -.010, .006), pelvis=(1, -8, 2), spine=(-1, -18, -2), head=(-2, -20, 5), l=Leg(.110, .045, 18, 0, .06), r=Leg(.078, -.024, 8, 18, -.08), L=Arm("chest", (.375, .010, .170), (.3, -1, -.2), (.82, .30, .48), (-.40, .91, .12), Grip(.05, .10, .17, .26, .08, .2, -.15), 3))
    high = out.but(hips=(.004, .006, .010), pelvis=(-8, 2, 0), spine=(-15, 4, 1), head=(-24, 2, -7), l=Leg(.110, .045, 18, 14, .02), r=Leg(.078, -.024, 8, 28, -.08), L=Arm("chest", (.380, .240, .060), (.8, -1, -.10), (.68, .73, .10), (-.32, .24, .92), Grip(.05, .09, .15, .23, .08, .1, .05), 7))
    turn_ = Arm("chest", (.170, -.120, .235), (.6, -1, -.4), (.10, .45, .89), (-.88, .40, -.10), SOFT); heart = Arm("chest", (.075, -.040, .200), (.8, -1, -.2), (-.55, .80, .22), (-.55, -.22, -.80), Grip(.92, .95, .95, .95, .75, .9, -.35))      # 手进来、出去从 turn_ 过；蓄力时攥在胸口
    back = step(a, soft, "r", .3, L=way(b.pin(a, "L").L, turn_, .7, turn_.fingers, SOFT).but(palm=(-.80, .55, .05))); half = a.but(hips=(.002, -.018, 0), spine=(5, -5, 0), head=(3, -2, 0), r=soft.r, L=turn_)
    dip = out.but(hips=(.004, -.050, -.010), pelvis=(6, 0, 0), spine=(13, -4, 0), head=(10, -4, -2), l=Leg(.110, .045, 18, 0, .06), r=Leg(.078, -.024, 8, 10, -.02), L=heart)
    down = high.but(hips=(-.004, -.006, .006), pelvis=(-2, 4, 1), spine=(-4, 2, 0), head=(-6, 4, 0), l=Leg(.092, .012, 12, 4, .02, .028), r=Leg(.078, -.024, 8, 10, -.04), L=Arm("chest", (.285, -.030, .180), (.7, -1, -.4), (.55, .60, .58), (-.75, .45, .30), SOFT, 2)); in_ = a.but(hips=(-.016, -.014, .004), spine=(3, 0, -2), l=a.l, r=Leg(.070, .010, 11, 8, -.06, .028), L=a.L.but(at=(.325, -.190, .100), fingers=(.70, -.10, .70)))
    keys = [K(0, a), K(1.42, a.add(hips=(.004, 0, 0), spine=(-1, 3, 1), head=(-3, 5, -4), L=(.012, .020, .010))), K(1.64, back, go=True), K(1.80, half, go=True), K(1.94, step(half, soft, "l", .6, l=Leg(.062, -.052, 12, 5, -.07, .050), L=soft.L.but(at=(.080, 1.200, .320), grip=SOFT)), go=True), K(2.14, soft), K(3.00, soft.add(hips=(-.012, 0, 0), spine=(1, 5, -3), head=(1, 9, 11))), K(3.52, soft.add(hips=(-.004, -.006, 0), spine=(3, 2, -1), head=(4, 4, 4))), K(3.76, step(soft, out, "l", .55, l=Leg(.080, -.020, 17, 5, -.05, .050), L=turn_), go=True), K(4.02, out.add(spine=(-1, -2, 0), head=(-2, -2, 1), L=(.014, .014, 0))), K(4.26, out), K(5.25, out.add(hips=(.004, 0, 0), spine=(0, 8, 1), head=(0, 14, -3), L=(.004, .012, .010))), K(5.66, dip), K(5.78, dip.add(hips=(0, -.004, 0)), go=True), K(6.04, high.add(hips=(0, .004, 0), spine=(-2, 0, 0), head=(-2, 0, -1), L=(.004, .020, 0))), K(6.28, high), K(7.18, high.add(spine=(1, 0, 0), head=(2, 3, 2))), K(7.52, down, go=True), K(7.78, in_, go=True)]
    def beat(t, T): n = 1 - .85 * _hump(t, 5.7, 7.5, .25); return dict(hips=(.007 * math.sin(math.pi * t) * n, -.010 * _beat(t) * n, 0), spine=(1 * _beat(t) * n, 0, -1.2 * math.sin(math.pi * t) * n), head=(1.6 * _beat(t) * n, 0, 2 * math.sin(math.pi * t - .4) * n))
    return Loop(8, keys, beat, shake(6.3, 7.2, 6, head=(.5, 0, .3), L=(0, .002, 0)))

# 鼓手（柏老师）：身子朝军鼓偏着坐，左手在踩镲上打八分，右手落二四拍的军鼓；第二小节身子往后一靠看台下，棒子举到耳朵边再砸；第三小节右手敞开去打叮叮镲，抬头冲大家笑；第四小节两根棒子轮着从军鼓一路滚过两只嗵，高高举住，一起砸在两片镲上，从头再来。
# 打点是照他坐在街上那套架子鼓后面量的（1.62 身材的坐标，x 朝外）：棒尖在哪、棒子朝外几度、手背翻几度、肘往哪。
STICKS = [Take("drumstick"), Take("drumstick", "L")]
_HAT, _CRASH = ((.475, .768, .365), -4, 0, (.5, -1, -.3)), ((.395, 1.045, .690), 10, 20, (.8, -1, -.2))
_SNARE_R, _SNARE_L, _RIDE = ((-.235, .597, .285), -80, -25, (.8, -1, -.4)), ((.300, .597, .290), -20, -30, (.8, -1, -.4)), ((.385, .905, .575), -8, 20, (.9, -.8, -.2))
_TOM_R, _TOM_L = [((-.135, .722, .520), -55, -10, (.8, -1, -.4)), ((.165, .722, .520), -40, 0, (1, -.7, -.2))], [((.185, .722, .520), -30, -20, (.8, -1, -.4)), ((-.135, .722, .520), -55, 0, (1, -.7, -.2))]
def _stick(wrist, az, el, tilt, elbow, grip, sex, tip=False):
    """棒子朝外 az 度、抬 el 度时的手。wrist 是手腕；tip=True 时给的是棒尖，返回手腕该在哪。"""
    a, e = math.radians(az), math.radians(el); d = V(math.sin(a) * math.cos(e), math.sin(e), math.cos(a) * math.cos(e)); own = look(-Y, X); q = mul(mul(look(d, Y), about(tilt, Z)), inv(look(turn(mul(own, euler(*STICKS[0].turn)), Y), Y)))
    if tip: return tuple(np.array(wrist) - (turn(q, X * .085 - Y * .012) + turn(mul(q, own), np.array(STICKS[0].spot(sex))) + d * .29) / 1.126)
    return Arm("root", tuple(wrist), elbow, tuple(turn(q, X)), tuple(turn(q, -Y)), grip)
@move("Drums", sex="m", pose="drums", beat=True, seat=True, free=True, who="crowd_boy_a", on=("stool",), held=STICKS, face=((0, "excited"), (.6, "focus"), (3.9, "grin"), (5.9, "focus"), (7.3, "excited")))
def drums(b):
    at = lambda hit, el=-8: (*_stick(hit[0], hit[1], el, hit[2], hit[3], None, b.sex, True), hit[1], el, hit[2], *hit[3]); top = lambda wrist, *a, elbow: (*wrist, *a, *elbow)
    R = [(0, at(_RIDE, 8), 0), *((t, at(_SNARE_R), k) for t, k in ((.5, 1), (1.5, 1))), (2.18, top((.255, 1.020, .150), -30, 66, 10, elbow=(1, -.7, -.2)), None), *((t, at(_SNARE_R), k) for t, k in ((2.5, 1), (3.25, .8), (3.5, .45))), *((t, at((*_RIDE[:3], (.3, -1, -.3)), 8), .45 if t == 4 else .30) for t in (4, 4.5, 5, 5.5)), (6, at(_SNARE_R), 1), (6.5, at(_TOM_R[0]), .8), (7, at(_TOM_R[1]), .8), (7.42, top((.235, 1.215, .090), -40, 68, 10, elbow=(1, -.6, -.1)), None), (7.71, top((.245, 1.232, .082), -40, 78, 10, elbow=(1, -.6, -.1)), None)]
    L = [(0, at(_CRASH, 10), 0), (.5, at(_HAT), .8), *((.75 + i * .25, at(_HAT), .5 if i % 2 else .35) for i in range(13)), (4.5, at(_SNARE_L), 1.2), (5.5, at(_SNARE_L), 1.2), (6.25, at(_SNARE_L), .9), (6.75, at(_TOM_L[0]), .8), (7.25, at(_TOM_L[1]), .7), (7.54, top((.255, 1.165, .150), -58, 48, 10, elbow=(1, -.7, 0)), None), (7.71, top((.262, 1.185, .140), -58, 58, 10, elbow=(1, -.7, 0)), None)]
    def hand(track, t):
        """这一刻手在哪：棒子打完弹起来，前七成的时间挪过去，最后五帧落下去打在点上。挪得远的往身前绕，不从胸口穿过去；砸完镲（抬高写 0）直接往回收；写 None 的不是打点，是举着的样子。"""
        i = max(k for k, h in enumerate(track) if h[0] <= t + 1e-6); (t0, p, a), (t1, q, up) = track[i], track[(i + 1) % len(track)]; d = (t1 or 8) - t0; u = t - t0; p, q = np.array(p), np.array(q); v = u / d
        if up is None: s = p + (q - p) * (1 - (1 - v) ** 2 if t0 < 7 and a is not None else _ease(v)) + (4 * _ease(v) * (1 - _ease(v)) * np.array((.07, -.05, .05, 34, -14, 0, 0, 0, 0)) if t0 > 7.2 and a is not None else 0)
        elif a is None: s = p + (q - p) * v * v * (1.9 - .9 * v)
        else:
            w = _ease(v / .72) if a else 1 - (1 - min(1, v / .8)) ** 2; far = min(1, np.linalg.norm(q[:3] - p[:3]) / .4) * (.10 if a or q[0] < .2 else 0); h = up * (1 - (1 - min(1, v / .55)) ** 2) * min(1, (d - u) / min(.17, .45 * d)) ** .8
            s = p + (q - p) * w + h * np.array((.030, .13, .015, 0, 52, 0, 0, 0, 0)) + 4 * w * (1 - w) * far * np.array((0, 0, 1, 0, 0, 0, 0, 0, 0))
        return _stick(s[:3], s[3], s[4], s[5], tuple(s[6:]), b.grip("drumstick"), b.sex)
    sit = lambda yaw, lean, head, roll=0, z=-.045, x=0: b.sit.but(hips=(x, -.377, z), pelvis=(2, yaw * .6 - 8, roll * .3), spine=(lean, yaw, roll), head=head, r=Leg(-.016, .300, 6, 14, .10, .012), l=Leg(.555, .185, 38, 4, .8, .012))
    hit, groove, back = sit(6, 27, (14, 8, 3), 2, .012, .010), sit(-24, 7, (4, -14, -5), 1), sit(-14, 1, (-7, 12, 7), -2, -.058); open_, up = sit(6, 18, (-9, 14, 6), 5, -.012, .028), sit(-4, -6, (-11, 2, -5), 0)
    keys = [K(0, hit), K(.62, groove), K(1.9, groove.add(spine=(1, 2, 0), head=(1, 4, 3))), K(2.45, back), K(3.3, back.add(head=(1, 4, -2))), K(3.75, sit(-6, 7, (1, 8, 2), 1), go=True), K(4.1, open_), K(5.45, open_.add(spine=(-1, 2, 0), head=(-1, -10, -3))), K(6.0, sit(-14, 10, (6, -12, -4), -1), go=True), K(6.6, sit(-6, 9, (4, -6, 2), 0), go=True), K(7.1, sit(4, 8, (3, 4, 4), 1), go=True), K(7.46, up), K(7.70, up.add(spine=(-1, 0, 0), head=(-2, 0, 0)))]
    def beat(t, T):
        kick = max(_ease(1 - abs(t - a) / .12) for a in (0, 1, 1.25, 2, 3, 4, 5, 5.25, 6, 7, 8))
        return dict(hips=(0, -.003 * _beat(t), 0), head=(4 * _beat(t, .03) * (1 - _hump(t, 7.2, 8, .1)), 0, 0), spine=(1.2 * _beat(t, .02), 0, 0), l=dict(heel=11 * (1 - _beat(t))), r=dict(heel=-10 * kick, y=-.010 * kick))
    return _play(keys, lambda p, t: p.but(R=hand(R, t), L=hand(L, t)), beat)

# ---------------------------------------------------------------- 台下
def _put(t, x, z, yaw=8, heel=0, knee=-.06, high=.05, dur=.22, kick=0, toe=0, tuck=0): return t, Leg(x, z, yaw, heel, knee), high, dur, kick, toe, tuck      # 一步：t 秒落地，之前 dur 秒离地，抬 high 高
def _foot(track, t):
    """一只脚这一刻在哪。track 是一串 _put：前脚掌先着地再放平（或者踮着），要走之前脚跟先离地，落地正好在拍子上。"""
    i = max((k for k, s in enumerate(track) if s[0] <= t + 1e-6), default=-1); (t0, a, *_), (t1, q, high, dur, kick, toe, tuck) = track[i], track[(i + 1) % len(track)]; t0 -= 8 * (t0 > t + 1e-6); t1 += 8 * (t1 < t0 + 1e-6); peel = max(a.heel, 14); u = (t - t1 + dur) / dur
    if u <= 0: return replace(a, heel=7 + (a.heel - 7) * _ease((t - t0) / .10) + (peel - a.heel) * _ease((u * dur + .10) / .10))
    w = _ease(u / .92); return Leg(a.x + (q.x - a.x) * w - tuck * math.sin(math.pi * min(1, u / .88)) ** 2, a.z + (q.z - a.z) * w - kick * math.sin(math.pi * min(1, u / .88)) ** 2, a.yaw + (q.yaw - a.yaw) * w, peel + (7 - peel) * min(1, 1.6 * u) + 5 * math.sin(math.pi * u) + toe * math.sin(math.pi * min(1, u / .92)) ** 2, a.knee + (q.knee - a.knee) * w, (high + .55 * kick) * math.sin(math.pi * u ** 1.4))

# 跳舞机：前后分着脚起拍，左、右、后，一步交叉踩过去，叉着腰打个响指停两拍；往左的踏板不灵，点一下没反应，一手叉腰一手指着它瞪一眼，抬脚狠狠补一跺；再跳开、手脚张成大字，并拢、小碎步，最后一根手指往天上一指。
# 脚按格子走，格子中心离中间 28 厘米。
@move("DanceGame", pose="dance_game", beat=True, free=True, who="band_vocal", face=((0, "grin"), (1.8, "smug"), (3.3, "grin"), (3.62, "pout"), (5.25, "laugh"), (5.9, "focus"), (6.85, "excited"), (7.6, "grin")))
def dance_game(b):
    A = lambda at, elbow, fingers, palm, grip, shrug=0: Arm("chest", at, elbow, fingers, palm, grip, shrug)
    easy, jog, loose, air = Grip(.24, .30, .36, .44, .22, .4, -.40), Grip(.46, .54, .64, .74, .40, .6, -.40), Grip(.72, .78, .84, .88, .55, .7, -.35), Grip(.06, .10, .16, .24, .08, .2, .05)
    fore, aft = A((.095, -.140, .235), (.9, -1, -.3), (-.30, .70, .65), (-.92, .05, -.35), SOFT), A((.190, -.285, -.020), (.1, -.5, -1), (.05, -.75, .65), (-.97, -.10, -.10), easy)      # 手一前一后地甩
    over, out = A((.045, -.050, .215), (1, -1, -.2), (-.72, .66, .20), (-.45, -.20, -.87), loose), A((.325, -.270, .020), (.5, -.6, -1), (.62, -.35, .70), (-.55, -.80, -.05), loose)      # 两只手往一边甩：一只横过肚子，一只张在外面
    up = Pose(hips=(-.004, -.052, -.010), pelvis=(3, -26, 0), spine=(4, -10, -2), head=(-1, -6, 5), L=fore, R=aft)
    left = up.but(hips=(-.095, -.038, 0), pelvis=(3, -4, -2), spine=(2, 6, -2), head=(-1, 0, 4), L=over, R=out); right = up.but(hips=(.080, -.046, 0), pelvis=(3, 4, 2), spine=(3, -8, 2), head=(-1, 0, -5), L=out, R=over)
    back = up.but(hips=(.004, -.044, -.060), pelvis=(4, -16, 0), spine=(7, -4, 0), head=(2, -2, 0), L=fore.move(.04, -.06, -.03), R=aft.move(.02, .04, .08))
    waist = A((.188, -.238, .050), (.9, -.1, -1), (-.12, -.20, 1), (-1, 0, -.12), FIST, 3); cross = up.but(hips=(-.140, -.050, -.060), pelvis=(3, -40, 0), spine=(4, -20, 2), head=(0, -4, 6), L=waist, R=A((.300, .100, .110), (.8, -1, -.2), (.25, .95, .18), (-.70, .02, .70), Grip(.20, .88, .92, .95, .30, 1.0, -.30), 5))
    run = lambda k, x=0: up.but(hips=(x, -.030, 0), pelvis=(4, -5 * k, 0), spine=(6, 7 * k, 0), head=(2, 0, 2 * k), L=(fore if k > 0 else aft).but(grip=jog), R=(aft if k > 0 else fore).but(grip=jog))
    tap = left.but(hips=(-.085, -.040, 0), L=fore, R=aft.move(.01, .04, .05)); cock = up.but(hips=(.034, -.014, 0), pelvis=(-2, -8, 3), spine=(-3, -8, 2), head=(9, -20, -2), L=A((.235, -.075, .120), (.9, -.8, -.6), (-.05, .85, .55), (-.95, .1, -.2), FIST, 9), R=A((.205, .050, .150), (.9, -1, -.2), (-.10, 1, .20), (-.85, .1, -.5), FIST, 9))
    glare = tap.but(spine=(8, -4, -2), head=(11, -26, -5), L=A((.285, -.285, .120), (.8, -.5, -.8), (.30, -.92, .28), (-.80, -.10, -.50), POINT, 3), R=waist)
    stomp = up.but(hips=(-.100, -.066, 0), pelvis=(6, -4, -1), spine=(9, -6, -2), head=(2, -12, -5), L=A((.205, -.260, .100), (.8, -.1, -1), (.05, -.30, 1), (-1, 0, -.1), FIST, 3), R=A((.165, -.150, .145), (.7, -.7, -1), (-.10, .45, .90), (-.95, .1, .1), FIST, 5))
    wide = up.but(hips=(.010, -.070, 0), pelvis=(5, 4, 1), spine=(3, 8, 2), head=(-4, 2, -6), L=A((.330, -.205, .050), (.4, -.8, -.8), (.80, -.32, .50), (-.42, .20, .88), air), R=A((.340, .165, .060), (.7, -1, -.2), (.62, .77, .14), (-.45, .30, .84), air, 5))
    end = up.but(hips=(-.014, -.012, .005), pelvis=(1, 5, 2), spine=(-3, 2, -1), head=(-7, 4, 6), L=A((.165, -.215, .100), (.8, -.35, -1), (-.10, .10, 1), (-1, -.05, -.1), FIST, 2), R=A((.180, .385, .040), (1, -.4, -.3), (.20, 1, .06), (-.62, .10, .78), POINT, 6))
    crouch = up.but(hips=(-.030, -.090, -.010), pelvis=(8, 0, 0), spine=(14, 0, 0), head=(4, 0, 0), L=aft.move(.02, 0, .04), R=A((.200, -.215, .090), (.6, -.3, -1), (0, -.10, 1), (-1, 0, 0), easy)); fly = wide.but(hips=(0, .050, 0), spine=(-2, 4, 0), L=wide.L.move(-.04, .05, 0), R=wide.R.move(-.03, -.04, .02))
    in_ = run(1).but(spine=(5, 2, 0), L=A((.262, -.200, .020), (.3, -.6, -1), (.50, -.10, .80), (-.65, -.75, .1), easy), R=A((.165, -.010, .185), (.8, -1, -.2), (.02, .95, .30), (-.90, .10, .1), easy))
    keys = [K(0, up), K(.28, up.add(spine=(0, 2, 0), head=(0, 1, -2))), K(.5, left, go=True), K(.75, right.but(hips=(0, -.046, 0), spine=(3, -1, 0), L=A((.190, -.165, .170), (.6, -1, -.7), (.25, .25, .93), (-.90, -.35, .10), SOFT), R=A((.190, -.165, .170), (.6, -1, -.7), (.10, .45, .88), (-.92, -.10, -.35), SOFT)), go=True), K(1, right, go=True), K(1.5, back, go=True), K(1.78, _mix([(back, .45), (cross, .55)]).but(R=cross.R.but(at=(.292, -.060, .165), fingers=(.10, .72, .68), palm=(-.85, .10, .50))), go=True), K(2, cross.add(spine=(-1, -1, 0), R=(.006, .020, 0))), K(2.16, cross), K(2.68, cross.add(hips=(.012, .006, 0), spine=(-2, 3, -2), head=(-2, 3, -5), R=(.012, .02, 0))),
            K(3, right.but(hips=(.070, -.046, -.03)), go=True), K(3.5, tap), K(3.76, glare.add(L=(0, .024, -.010)), go=True), K(3.98, glare.add(spine=(2, 0, 0), head=(2, -3, -2), L=(.004, -.012, .010))), K(4.18, glare.but(hips=(-.030, -.026, 0), spine=(3, -6, 0), head=(9, -23, -3), L=A((.262, -.240, .125), (.9, -.6, -.8), (.12, .05, 1), (-.95, 0, -.2), FIST, 5), R=A((.225, -.120, .110), (.9, -.7, -.7), (-.05, .60, .80), (-.95, .05, -.3), FIST, 5)), go=True),
            K(4.35, cock, go=True), K(4.55, stomp.add(hips=(0, -.012, 0), spine=(4, 0, 0), head=(2, 0, 0))), K(4.72, stomp), K(5.02, stomp.add(spine=(-2, 2, 0), head=(-2, 4, 2))), K(5.18, crouch, go=True), K(5.39, fly, go=True), K(5.54, wide.add(hips=(0, -.014, 0), spine=(3, 0, 0))), K(5.74, wide),
            K(5.90, in_.add(hips=(0, .046, 0), L=(.03, .03, .02), R=(.05, .05, -.04)), go=True), K(6.04, in_, go=True), K(6.25, run(-1, -.02), go=True), K(6.5, run(1, .02), go=True), K(6.75, run(-1, -.02).but(hips=(-.02, -.042, 0), L=A((.195, -.250, .020), (.3, -.4, -1), (.02, -.30, .95), (-.98, -.10, -.05), easy), R=A((.165, -.070, .165), (.8, -1, -.3), (-.15, .90, .40), (-.85, .1, -.5), SOFT)), go=True), K(6.90, end.but(hips=(-.014, -.022, .005), R=end.R.but(at=(.230, .185, .130), fingers=(.05, .95, .45), palm=(-.85, .10, .30))), go=True), K(7.06, end.add(hips=(0, .010, 0), spine=(-2, 0, 0), R=(0, .012, 0))), K(7.20, end), K(7.44, end.add(spine=(1, 1, 0), head=(1, -2, -3), R=(.006, -.010, 0))), K(7.60, back.but(hips=(-.004, -.022, -.030), pelvis=(3, -8, 0), spine=(3, -1, 0), L=A((.115, -.165, .165), (.9, -.8, -.6), (-.30, .45, .80), (-.85, -.05, -.4), SOFT), R=A((.255, .100, .150), (.8, -1, -.3), (.12, .75, .65), (-.90, .05, .1), easy)), go=True), K(7.75, back.but(hips=(0, -.030, -.050), L=fore.move(.03, -.05, -.03), R=A((.240, -.120, .095), (.5, -.5, -1), (.12, .05, 1), (-1, -.10, .05), easy)), go=True)]
    L = [_put(.5, .28, .01, 14, knee=.02), _put(1.5, .03, -.30, 34, 24, .10), _put(3.5, .28, .01, 14, knee=.02), _put(4.5, .28, .01, 14, knee=.06, high=.31, dur=.34, kick=-.15, toe=16, tuck=.15), _put(5.5, .28, 0, 12, knee=.04, dur=.24), _put(6, .07, 0, dur=.2), _put(6.25, .07, 0, dur=.17), _put(6.75, .06, .01, 10, knee=.02, dur=.17), _put(7.75, .06, -.30, 34, 28, .02)]
    R = [_put(0, .04, .19, -6, knee=-.04), _put(1, .28, .01, 12, knee=.02), _put(2, -.28, .01, -34, knee=-.10, dur=.28), _put(3, .28, .01, 12, knee=.02, dur=.28), _put(3.80, .10, -.01, 10, dur=.20), _put(5.5, .28, .02, 10, knee=.04, dur=.24), _put(6, .07, 0, dur=.2), _put(6.5, .07, 0, dur=.17), _put(7, .13, -.02, 4, 32, -.34, dur=.2)]
    def beat(t, T): return dict(hips=(0, -.010 * _beat(t, .04, 1 + (6 < t < 7)), 0), head=(2 * _beat(t, .05), 0, 0), l=_foot(L, t), r=_foot(R, t), gripR=tuple(_hump(t, 1.62, 1.96, .07) * v for v in (.15, -.38, -.10, -.05, .20, 0, 0)))
    return Loop(8, keys, beat)

# 台下举着荧光棒，跟台上同一首歌：第一小节跟拍子挥；第二小节慢下来；第三小节一拍一跳；第四小节唱到高音，跟着喊。
# 女生左右踏着步子挥，慢的那段一只手按着胸口、棒子在肩旁慢慢晃，喊的时候手拢在嘴边；男生一拍一举喊「噢」，慢的那段一只手高高举着晃、一只手攥着书包带，喊的时候两只胳膊全张开。
LIGHT = [Take("glowstick")]
def _lit(b, at, elbow, stick, shrug=4):
    """右手举着荧光棒：棒子朝 stick（朝外、朝上、朝前），掌心朝里。举过头时肘往前送、棒子往后仰一点，手腕才不折死。"""
    d = unit(V(*stick)); p = unit(flat(-X, d)); a = math.radians(LIGHT[0].turn[2]); return Arm("chest", at, elbow, tuple(d * math.cos(a) - cross(p, d) * math.sin(a)), tuple(p), b.grip("glowstick"), shrug)
@move("CheerOn", sex="fm", pose="cheer_on", beat=True, free=True, who=("crowd_girl_a", "crowd_boy_b"), held=LIGHT, face=((0, "grin"), (1.8, "happy"), (3.7, "laugh"), (5.95, "excited"), (7.6, "grin")))
def cheer_on(b):
    A = lambda at, elbow, fingers, palm, grip, shrug=0: Arm("chest", at, elbow, fingers, palm, grip, shrug); lit = lambda *a, **k: _lit(b, *a, **k)
    if b.f:
        curl = Grip(.62, .68, .74, .80, .5, .6, -.35); fist = A((.085, -.135, .205), (.7, -1, -.5), (-.35, .80, .45), (-.85, .1, -.4), curl)
        right = Pose(hips=(.014, -.010, .004), pelvis=(2, 4, 1), spine=(-2, 2, 1), head=(-3, 3, 6), R=lit((.255, .290, .120), (.9, -.6, .4), (.45, 1, -.15)), L=fist)
        left = right.but(hips=(-.014, -.010, .004), pelvis=(2, -4, -1), spine=(-2, -4, -1), head=(-3, -4, -5), R=lit((.115, .372, .085), (.9, -.6, .3), (-.38, 1, -.15)), L=fist.move(.01, .03, .02))
        soft = right.but(hips=(.006, -.005, .002), pelvis=(2, 3, .5), spine=(2, -2, 0), head=(2, 2, 7), R=lit((.200, .045, .180), (.9, -1, -.2), (.30, 1, .06), 3), L=A((.052, -.128, .158), (.8, -1, -.3), (-.92, .36, .12), (-.05, -.10, -1), Grip(.14, .16, .20, .25, .20, .5, -.50)))
        sway = soft.but(hips=(-.008, -.007, .002), pelvis=(2, -4, -.5), spine=(1, 5, 0), head=(-1, 6, -5), R=lit((.172, .070, .185), (.9, -1, -.1), (-.08, 1, .06), 3))
        hop = right.but(hips=(0, -.004, .004), pelvis=(2, -4, 0), spine=(-3, 4, 0), head=(-5, 2, 4), R=lit((.150, .355, .070), (.9, -.8, .5), (.10, 1, -.24)), L=A((.200, .020, .180), (.9, -1, -.2), (-.05, 1, .30), (-.92, .05, -.35), FIST, 4))
        call = right.but(hips=(-.002, -.008, .010), pelvis=(-1, 8, 1), spine=(-5, 10, 0), head=(-6, 6, -4), R=lit((.190, .370, .060), (.9, -.6, .5), (.22, 1, -.15)), L=Arm("head", (.140, -.116, .112), (.9, -1, -.3), (-.22, 1, .06), (-.55, -.05, .84), Grip(.14, .16, .20, .26, .10, .5, -.50)))
        gather = soft.but(hips=(0, -.030, 0), spine=(6, 0, 0), head=(4, 0, 0), R=lit((.185, .020, .215), (.8, -1, -.4), (.05, 1, .20)), L=fist.move(.03, .02, .01)); aside = lit((.262, .120, .195), (.9, -1, -.3), (.12, 1, .25))      # 手举上去、放下来都从身子外面过，不从脸前面抹
        keys = [K(0, right), K(.52, right.add(spine=(0, 1, 0), head=(1, 2, 1), R=(.008, -.010, 0))), K(1, left), K(1.48, left.add(spine=(0, -1, 0), head=(1, -2, -1), R=(-.006, -.010, 0))), K(1.80, soft.but(hips=(-.002, -.016, .003), spine=(3, 0, 0), head=(3, 2, 0), R=aside, L=fist.move(-.01, .01, .02)), go=True), K(2.18, soft), K(2.95, sway), K(3.45, sway.add(spine=(1, 1, 0), head=(2, 2, 2))), K(3.72, gather, go=True)]
        keys += [K(4, hop), K(4.5, hop.but(pelvis=(2, 4, 0), spine=(-3, -5, 0), head=(-4, -2, -4)), go=True), K(5, hop, go=True), K(5.5, hop.but(pelvis=(2, 4, 0), spine=(-3, -5, 0), head=(-4, -2, -4)), go=True), K(5.8, hop.but(pelvis=(0, 6, 0), spine=(-2, 4, 0), L=fist.move(.05, .06, .0)), go=True), K(6.2, call.add(spine=(-1, 0, 0), head=(-2, 0, -1)))]
        keys += [K(6.62, call.add(hips=(0, -.006, .008), spine=(5, -1, 0), head=(4, 0, 1))), K(7.0, call), K(7.42, call.add(spine=(3, -2, 0), head=(3, -2, 3))), K(7.72, right.but(hips=(.004, -.018, .006), spine=(-1, 6, 0), head=(0, 4, 2), R=lit((.225, .335, .100), (.9, -.6, .4), (.30, 1, -.15)), L=fist.move(.05, -.02, -.01)), go=True)]
        L = [_put(0, .040, .030, 10, 20, -.14, .04), _put(.84, .080, .010, 10, 0, 0, .035), _put(2.3, .045, .045, 10, 16, -.14, .035), _put(4, .055, .010, high=.045, toe=8, dur=.30), _put(4.5, .058, 0, high=.045, kick=.13, toe=18, dur=.30), _put(5, .055, .012, high=.045, toe=8, dur=.30), _put(5.5, .058, 0, high=.045, kick=.13, toe=18, dur=.30), _put(6, .070, .070, 14, 0, .02, .045)]
        R = [_put(1, .030, -.030, 8, 20, -.14, .04), _put(2, .060, -.040, 12, 0, .02, .035), _put(4, .060, -.020, high=.040, kick=.13, toe=18, dur=.30), _put(4.5, .056, 0, high=.040, toe=8, dur=.30), _put(5, .060, -.020, high=.040, kick=.13, toe=18, dur=.30), _put(5.5, .056, 0, high=.040, toe=8, dur=.30), _put(6, .075, -.045, 10, 20, -.10, .045), _put(7.84, .080, -.010, 8, 0, 0, .035)]
    else:
        knuckle = Grip(.80, .84, .88, .92, .6, .8, -.35)
        up = Pose(hips=(.006, -.020, .012), pelvis=(-2, -10, 0), spine=(3, -12, 0), head=(-3, -4, -4), R=lit((.225, .275, .165), (.8, -1, .3), (.12, 1, .05)), L=A((.195, -.235, .085), (.6, -.3, -1), (-.05, .05, 1), (-1, 0, 0), knuckle))
        down = up.but(hips=(.006, -.012, .004), pelvis=(-2, -4, 0), spine=(-1, 4, 0), head=(-1, 2, -5), R=lit((.240, .075, .125), (.8, -1, -.5), (.10, 1, .05), 3), L=A((.165, -.150, .190), (.7, -.9, -.6), (-.15, .50, .85), (-.95, 0, -.2), knuckle))
        slow = up.but(hips=(.010, -.014, .008), pelvis=(-2, 6, 1), spine=(1, 8, 0), head=(-1, 6, 5), R=lit((.245, .322, .090), (.9, -.6, .5), (.38, 1, -.15)), L=A((.172, -.098, .150), (.6, -1, -.30), (-.70, .70, .22), (-.50, -.20, -.85), Grip(.68, .76, .84, .94, .50, .8, -.40), 2))
        over = slow.but(hips=(-.010, -.014, .008), pelvis=(-2, -2, -1), spine=(1, -4, 0), head=(-1, -6, -5), R=lit((.120, .375, .080), (.9, -.6, .3), (-.35, 1, -.15)))
        hop = up.but(hips=(0, -.006, .004), pelvis=(-2, 5, 0), spine=(-2, -4, 0), head=(-5, -2, -5), R=lit((.175, .345, .060), (.9, -.8, .4), (.12, 1, -.18)), L=A((.240, .030, .135), (.8, -1, -.2), (.04, 1, .18), (-.95, .05, -.30), FIST, 4))
        roar = up.but(hips=(-.004, -.008, .014), pelvis=(-1, -6, 0), spine=(-3, -8, 0), head=(-11, -4, 5), R=lit((.195, .405, .035), (.9, -.6, .5), (.18, 1, -.15), 8), L=A((.345, .020, .060), (.4, -1, -.4), (.92, .30, .24), (-.25, .92, .30), Grip(.05, .08, .13, .20, .05, .1, .10), 3))
        gather = up.but(hips=(0, -.040, 0), pelvis=(2, 0, 0), spine=(8, 0, 0), head=(4, 0, 0), R=lit((.215, .120, .170), (.8, -1, -.4), (.05, 1, .20)), L=down.L.move(.02, -.04, 0))
        keys = [K(0, up), K(.26, down, go=True), K(.5, up.add(spine=(1, 2, 0), head=(2, 3, 2))), K(.76, down, go=True), K(1, up), K(1.26, down, go=True), K(1.5, up.add(spine=(1, 2, 0), head=(2, 3, 2))), K(2.1, slow), K(3, over), K(3.42, over.add(spine=(1, 2, 0), head=(2, 3, 2), R=(.02, -.01, 0))), K(3.72, gather, go=True)]
        keys += [K(4, hop), K(4.5, hop.but(pelvis=(-2, -5, 0), spine=(-2, 5, 0), head=(-4, 3, 3)), go=True), K(5, hop, go=True), K(5.5, hop.but(pelvis=(-2, -5, 0), spine=(-2, 5, 0), head=(-4, 3, 3)), go=True), K(5.8, hop.but(pelvis=(-3, -5, 0), spine=(3, -4, 0), head=(0, -2, 0)), go=True), K(6.2, roar.add(spine=(-1, 0, 0), head=(-3, 0, 1)))]
        keys += [K(6.62, roar.add(hips=(0, -.008, 0), spine=(4, 4, 0), head=(4, 3, -4), R=(0, -.02, .02), L=(-.01, -.02, .02))), K(7.05, roar), K(7.42, roar.add(spine=(2, 2, 0), head=(3, 2, -2))), K(7.75, down.but(L=down.L.move(.05, .02, -.03)), go=True)]
        L = [_put(0, .125, .055, 20, 0, .12, .04), _put(2.1, .140, .010, 22, 0, .10, .035), *(_put(t, .105, z, 18, 0, .10, .055, toe=16 if k else 8, dur=.30, kick=k) for t, z, k in ((4, .02, 0), (4.5, 0, .15), (5, .02, 0), (5.5, 0, .15))), _put(6, .110, -.030, 18, 14, .10)]
        R = [_put(1.92, .095, -.010, 10, 0, .05, .035), *(_put(t, .100, z, 16, 0, .10, .055, toe=16 if k else 8, dur=.30, kick=k) for t, z, k in ((4, -.02, .15), (4.5, 0, 0), (5, -.02, .15), (5.5, 0, 0))), _put(6, .110, .060, 16, 0, .10), _put(7.8, .105, -.040, 14, 0, .14)]
    def beat(t, T):
        """跳：落地在拍子上，蹲一下弹起来，最后四成时间在半空；棒子在最高的时候举到头。"""
        jump = _hump(t, 3.5, 6.3, .25); u = t / .5 % 1; y = .012 - .054 * math.sin(math.pi * u / .56) if u < .56 else .012 + .045 * math.sin(math.pi * (u - .56) / .44); pump = -math.cos(2 * math.pi * (u - .28))
        n = (1 - jump) * (.4 if 1.8 < t < 3.6 else 1); return dict(hips=(0, y * jump - .012 * _beat(t, .04) * n, 0), head=(2.5 * _beat(t, .06) * n - 2 * pump * jump, 0, 0), R=(0, .038 * pump * jump, 0), L=(0, .022 * pump * jump, 0), l=_foot(L, t), r=_foot(R, t))
    return Loop(8, keys, beat)

# 谢幕：右脚往后一点，右手按上胸口、左手朝台下展开，笑着站定；吸一口气，深深鞠下去，左胳膊像翅膀一样留在身侧；停一停，抬起头来咧嘴一笑，站好。
@move("BowStage", act="bow_stage", upper=False, who="band_vocal", face=((0, "smile"), (2.15, "grin"), (3.1, "smile")))
def bow_stage(b):
    s = b.stand; A = lambda *a: Arm("chest", *a); show = Grip(.06, .11, .18, .27, .08, .25, -.25)
    open_ = s.but(hips=(-.006, -.006, -.012), pelvis=(1, 5, 1), spine=(-5, 6, -1), head=(-5, 2, 5), r=Leg(.040, -.110, 16, 28, -.10), R=A((.052, -.075, .165), (1, -.42, -.05), (-1, .12, -.02), (-.05, -.10, -1), Grip(.12, .14, .17, .21, .20, .50, -.55)), L=A((.385, -.075, .115), (.1, -1, -.3), (.90, .20, .38), (-.40, .88, .20), show))
    bow = open_.but(hips=(-.008, -.014, -.085), pelvis=(18, 3, 1), spine=(48, 4, 1), head=(50, 2, 3), L=A((.340, -.150, .100), (.2, -1, -.1), (.90, -.02, .44), (-.30, .93, .20), show))
    rise = open_.but(hips=(-.008, -.006, -.012), spine=(1, 2, -1), head=(-1, -2, 7), L=A((.348, -.245, .088), (.15, -.95, -.5), (.86, -.28, .42), (-.38, .74, .55), show))
    up, out = A((.205, -.150, .075), (1, -1, -.6), (-.62, .42, .66), (-.70, .05, -.72), SOFT), A((.285, -.255, .140), (.5, -.6, -.9), (.40, -.45, .80), (-.80, .45, .30), SOFT)      # 手抬上去、放下来都从这儿过
    go = step(s, open_, "r", .5, R=up, L=out)
    return Keys(K(0, s), K(.24, go.add(spine=(4, 0, 0), head=(5, 0, 0)), go=True), K(.50, open_.add(spine=(-2, 0, 0), head=(-3, 0, 1), L=(.006, .018, 0))), K(.66, open_), K(.84, open_.add(spine=(1, -1, 0), head=(2, -1, 0), L=(0, -.006, 0))), K(1.02, open_.add(hips=(0, .004, 0), spine=(-3, 0, 0), head=(-4, 0, 0), L=(0, .024, .005)), go=True),
                K(1.50, bow.add(spine=(2, 0, 0), head=(3, 0, 0))), K(1.68, bow), K(2.02, bow.add(spine=(1.5, 0, 0), head=(2, 0, 1), L=(0, .012, 0))), K(2.50, rise.add(spine=(-4, 0, 0), head=(-5, 0, 1), L=(0, .014, 0))), K(2.70, rise), K(2.90, rise.add(spine=(1, 0, 0), head=(2, 2, -2), L=(0, -.006, 0))), K(3.14, step(rise, s, "r", .5, R=up.move(-.02, -.05, 0), L=out), go=True), K(3.42, s), K(3.52, s), lag=dict(head=.07))

# 「成了！」：拳头在腰前攥起来，举到脑袋边上，猛地往下一拉，胳膊肘砸到肋骨旁，闭着眼咬住这股劲，再慢慢松开。女生拳头收在脸颊边，头歪向拳头；男生身子跟着拧过去，肘往后砸。
@move("FistPump", sex="fm", act="fist_pump", who=("crowd_girl_b", "crowd_boy_a"), in_=.1, face=((0, "excited"), (.53, "laugh"), (1.25, "grin")))
def fist_pump(b):
    s = b.pin(b.stand, "L"); A = lambda *a: Arm("chest", *a); fist = Grip(1, 1, 1, 1, 1, .6, -.2)
    if b.f:
        load = s.but(spine=(4, -4, 0), head=(6, -2, 1), R=A((.205, -.240, .120), (.5, -.4, -1), (.02, .02, 1), (-1, -.10, 0), fist, 2)); up = s.but(spine=(-4, -5, -1), head=(-5, 1, 2), R=A((.200, .140, .150), (.8, -1, 0), (.06, 1, .10), (-.82, .05, -.56), fist, 6))
        yes = s.but(spine=(5, 8, 3), head=(3, -1, 8), R=A((.122, .045, .156), (.8, -1, -.1), (-.27, 1, .08), (-.83, -.09, -.52), fist, 6))
    else:
        load = s.but(spine=(8, 0, 0), head=(7, 2, -1), R=A((.215, -.255, .130), (.7, -.3, -1), (0, -.05, 1), (-1, -.05, 0), fist, 1)); up = s.but(spine=(-3, -7, -1), head=(-7, 0, -3), R=A((.243, .200, .128), (.9, -.95, .02), (.10, 1, .06), (-.88, .06, -.47), fist, 7))
        yes = s.but(spine=(8, 22, 3), head=(4, -10, -5), R=A((.245, -.015, .140), (.7, -1, -.35), (-.10, .98, .16), (-.92, -.02, -.38), fist, 4))
    off = s.but(spine=(2, 3, 1), head=(1, 1, 2 if b.f else -2), R=A((.235, -.215, .120), (.5, -.7, -.8), (-.05, .10, 1), (-.95, -.15, -.10), SOFT))
    return Keys(K(0, s), K(.18, load, go=True), K(.405 if b.f else .43, up), K(.58 if b.f else .62, yes.add(spine=(12, 1, 1), head=(4, 0, 1), R=(.010, -.060, .010) if b.f else (0, -.050, .012)), go=True), K(.70, yes.add(spine=(-1.5, 0, 0), head=(-2, 0, 0), R=(0, .010, 0))), K(.88, yes), K(1.22, yes.add(spine=(-2, -1, 0), head=(-4, 1, -1), R=(0, -.006, .002))), K(1.46, off, go=True), K(1.72, s), K(1.80, s), layers=(shake(.60, 1.05, 11, R=(.0025, .002, 0)),), lag=dict(arms=.0, head=.03, grips=.02))
