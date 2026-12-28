"""走、跑、冲刺、跳：大家共用的一套，加上主角、Claude、ChatGPT 自己的跑法。
劲都在腿上：踩着地的脚匀速往后，离地以后照大腿和膝盖的角度摆回来；身子往前倾着不左右拧，头不晃。"""
from k import *

TH, SH = .376, .401                                       # 大腿、小腿多长（1.62 米的身材）
GIRL, BOY, HERO, HERO_M, CLAUDE, CHAT = (.198, .194), (.211, .207), (.212, .208), (.214, .210), (.209, .205), (.199, .195)      # 各人的大臂、小臂：填错了，多出来的长度全挤进肘弯
W = lambda q: math.cos(2 * math.pi * q)

def _ankle(h):
    """脚跟抬 h 度时脚踝在前脚掌的后面、上面多少。脚跟着地（负的）时绕脚跟转。"""
    s, c = math.sin(math.radians(h)), math.cos(math.radians(h)); return (.073 * s - .109 * c, .073 * c + .109 * s) if h > 0 else (.095 * s + .046 * c - .155, .095 * c - .046 * s - .022)
def _bend(z, y, h, hip):
    """脚在哪 → 大腿往前几度、膝盖弯几度。"""
    dz, dy = _ankle(h); dz += z + .091; dy += y + .022 - hip; d = min(math.hypot(dz, dy), .9985 * (TH + SH)); k = math.acos((d * d - TH * TH - SH * SH) / (2 * TH * SH))
    return math.degrees(math.atan2(dz, -dy) + math.asin(SH * math.sin(k) / d)), math.degrees(k)
def _foot(t, k, h, hip):
    """反过来：大腿、膝盖的角度 → 脚在哪。"""
    a, b = math.radians(t), math.radians(t - k); dz, dy = _ankle(h)
    return TH * math.sin(a) + SH * math.sin(b) - dz - .091, hip - TH * math.cos(a) - SH * math.cos(b) - dy - .022
def _glide(u, keys, v0, v1):
    """圆滑地过这几个点，keys：[(时刻, 几个数)]，两头的快慢是给定的。"""
    n = len(keys); i = max(j for j in range(n - 1) if j == 0 or u >= keys[j][0]); slope = lambda j: v0 if j == 0 else v1 if j == n - 1 else (keys[j + 1][1] - keys[j - 1][1]) / (keys[j + 1][0] - keys[j - 1][0])
    h = keys[i + 1][0] - keys[i][0]; s = (u - keys[i][0]) / h; a, b = keys[i][1], keys[i + 1][1]
    return a * (2 * s ** 3 - 3 * s * s + 1) + b * (3 * s * s - 2 * s ** 3) + slope(i) * h * (s ** 3 - 2 * s * s + s) + slope(i + 1) * h * (s ** 3 - s * s)

def swing(ph, size, reach, bend, out, inn, grip, drag=4, hang=0, back=0, shrug=0, face=.15):
    """摆着的一只手，ph 0 在最前、.5 在最后。size 大臂、小臂多长；reach 大臂往前、往后几度，back 整条胳膊再往后挪几度；bend 在后、在前时肘弯几度；out 大臂往外张几度，inn 在后、在前时小臂往里收几度（负的是往外撇）；drag 手腕拖在后面几度，hang 手往下垂几度，face 手背往前转多少（0 掌心正对着腿）。"""
    a = W(ph); f = (a + 1) / 2; up = a * reach[a < 0] - back; el = up + bend[0] + (bend[1] - bend[0]) * f; o, i, u, l, w = (math.radians(v) for v in (out, inn[0] + (inn[1] - inn[0]) * f * f, up, el, el + drag * math.sin(2 * math.pi * ph) - hang))
    E = V(math.sin(o), -math.cos(u) * math.cos(o), math.sin(u) * math.cos(o)) * size[0]; way = lambda l: V(-math.sin(i), -math.cos(l) * math.cos(i), math.sin(l) * math.cos(i))
    return Arm("shoulder", tuple(E + way(l) * size[1]), tuple(E + V(.02, 0, -.02)), tuple(way(w)), (-1, 0, -face), grip, shrug)

def stride(b, *, time, speed, land, leave, hips, heel, leg, arm, left={}, bob=1, width=.045, yaw=2, knee=0, far=.78, lag=.03, lean=(12, 12), twist=8, chest=1.1, drop=2, sway=.008, head=(0, 0, 0), nod=0):
    """一圈两步，相位 0 是左脚着地。land、leave：脚在身前多远着地、身后多远离地（米，离地的那段身子腾空；加起来超过半圈就是走）。hips 胯低多少，bob 起伏多少倍。
    heel：（着地时脚尖翘几度，踩到几成放平，几成起脚跟，离地时脚跟抬几度，抬得多急，最后前脚掌离地多急）；leg：离地以后的（时刻 0–1，大腿往前几度，膝盖弯几度，脚跟抬几度）。
    arm：swing 的参数；left：左手和右手不一样的那几样，或者自己写的（相位 → Arm）。far：左腿在最前的相位，手比它晚 lag。lean 胯、胸往前倾几度；twist 胯转几度，chest 肩反着转它的几成；drop 胯歪几度；nod 头点几度。"""
    S = time * speed; D = (land - leave) / S; air = .5 - D; v = 4.9 * air * time * bob; strike, flat, lift, push, power, roll = heel; L = left if callable(left) else lambda p: swing(p, **{**arm, **left})
    def hop(q):                                           # 胯的起伏：走路是双脚着地时最低；跑起来腾空照抛物线，踩着地时往下沉一下
        q %= .5
        if air < 0: return -bob * (.0175 * W(2 * q - .02) + .004 * W(4 * q - .04))
        return (-v * D * time / math.pi * math.sin(math.pi * q / D) if q < D else v * air * time / 4 * (1 - ((q - D) / air * 2 - 1) ** 2)) - .010 * W(2 * q)
    def tread(q): return land - S * q, .030 * max(0, q / D * 2 - 1) ** roll, push * (max(0, q / D - lift) / (1 - lift)) ** power - strike * max(0, 1 - q / D / flat) ** 1.4
    def bent(q): z, y, h = tread(q); return np.array((*_bend(z, y, h, .87 + hips + hop(q)), h))
    e = .002; keys = [(0, bent(D))] + [(k[0], np.array(k[1:], float)) for k in leg] + [(1, bent(0))]; v0, v1 = (bent(D) - bent(D - e)) / e * (1 - D), (bent(e) - bent(0)) / e * (1 - D)
    def foot(q):
        q %= 1
        if q <= D: return tread(q)
        t, k, h = _glide((q - D) / (1 - D), keys, v0, v1); return (*_foot(t, k, h, .87 + hips + hop(q)), h)
    def fn(q):
        (zl, yl, hl), (zr, yr, hr) = foot(q), foot(q + .5); ph = q - far - lag; r = drop * W(q - D / 2)
        return Pose(hips=(-sway * W(q - D / 2), hips + hop(q), 0), pelvis=(lean[0], twist * W(q - far), r), spine=(lean[1], -chest * twist * W(q - far - .02), -.3 * r), head=(head[0] + nod * W(2 * q - .2), head[1], head[2]),
                    L=L(ph - .5), R=swing(ph, **arm), l=Leg(width, zl, yaw, hl, knee, yl), r=Leg(width, zr, yaw, hr, knee, yr))
    return Cycle(time, lambda q: fn(q + (.22 if air < 0 else .32)))         # 从最顺的那一刻开始，接头不落在脚着地、离地那一下

EASY = Grip(.26, .33, .40, .46, .45, .25, -.70)           # 走路：松着，手指并拢，拇指贴着食指
KNOT = Grip(.98, 1, .99, .97, .95, .60, -.3)              # 跑：握住的拳头，拇指压在食指外面
BLADE = Grip(.16, .20, .25, .31, .55, .45, -1.0)          # 冲刺：并着的手掌，拇指收住

WALK = dict(twist=5, chest=.7, time=28 / 30, speed=1.6, land=.355, leave=-.465, hips=-.023, heel=(18, .24, .52, 46, 2.2, 3), leg=((.11, -8, 46, 62), (.21, 2, 56, 57), (.33, 12, 60, 44), (.51, 22, 52, 20), (.68, 30, 31, -3), (.84, 32, 13, -17)), far=.98)
RUN = dict(time=18 / 30, speed=4.6, land=.20, leave=-.46, hips=-.026, bob=.85, heel=(5, .3, .15, 64, 1.8, 1.1), leg=((.08, -23, 40, 72), (.16, -16, 72, 80), (.26, -2, 101, 83), (.39, 18, 114, 80), (.53, 38, 108, 66), (.67, 50, 92, 42), (.77, 49, 68, 20), (.85, 42, 42, 4), (.925, 33, 28, -3)))
DASH = dict(time=15 / 30, speed=6.6, land=.17, leave=-.55, hips=-.045, bob=.85, heel=(3, .3, .1, 66, 1.8, 1.1), leg=((.075, -31, 33, 78), (.15, -27, 64, 82), (.25, -14, 97, 85), (.38, 9, 116, 81), (.52, 38, 112, 61), (.66, 57, 94, 34), (.75, 61, 74, 16), (.83, 56, 53, 6), (.914, 47, 41, -1)))

# 走路：轻快，脚跟先着地、脚尖蹬出去，手顺着步子前后摆。女生两只脚落在一条线旁边，男生站得宽一点、脚尖朝外。
@move("Walk", sex="fm", who=("crowd_girl_b", "crowd_boy_a"))
def walk_(b):
    if b.f: return stride(b, **WALK, width=.042, yaw=3, lean=(4, 5), sway=.012, drop=3, nod=.5, head=(-2, 0, 0), arm=dict(size=GIRL, reach=(20, 24), bend=(18, 34), out=12, inn=(-14, -4), grip=EASY, drag=14, hang=10, face=.45))
    return stride(b, **WALK, width=.070, yaw=7, knee=.05, lean=(2, 7), sway=.016, drop=2.5, nod=.5, arm=dict(size=BOY, reach=(18, 22), bend=(14, 24), out=11, inn=(-6, -2), grip=EASY, drag=14, hang=8, face=.7))

# 跑：整个人往前送，后腿蹬直了才离地，脚跟收到身子底下；肘弯着，握着拳，后手甩过胯。
@move("Run", sex="fm", who=("crowd_girl_b", "crowd_boy_a"))
def run_(b):
    if b.f: return stride(b, **RUN, lean=(8, 16), arm=dict(size=GIRL, reach=(34, 62), bend=(74, 100), out=12, inn=(-8, 12), grip=KNOT))
    return stride(b, **RUN, width=.062, yaw=0, knee=.02, lean=(8, 16), arm=dict(size=BOY, reach=(36, 66), bend=(74, 100), out=13, inn=(-8, 12), grip=KNOT))

# 冲刺：压得更低，前膝抬得更高，手掌并着切风，往后甩的那只手甩过腰。
@move("Sprint", sex="fm", who=("crowd_girl_b", "crowd_boy_a"))
def sprint_(b):
    if b.f: return stride(b, **DASH, lean=(13, 30), head=(-4, 0, 0), arm=dict(size=GIRL, reach=(40, 62), back=12, bend=(66, 104), out=15, inn=(-12, 6), grip=BLADE))
    return stride(b, **DASH, width=.060, yaw=0, knee=.02, lean=(16, 32), head=(-4, 0, 0), arm=dict(size=BOY, reach=(42, 64), back=12, bend=(66, 104), out=12, inn=(-8, 8), grip=BLADE))

# 女主角走路：懒洋洋的，背有点弯，头往一边歪；左肩塌着，左手缩在袖子里几乎不动，右手松松地荡。
@move("Walk_hero", who="player_female")
def lazy(b):
    return stride(b, **WALK, width=.048, yaw=6, lean=(1, 10), sway=.018, drop=3.5, nod=.6, head=(1, 0, 5), arm=dict(size=HERO, reach=(9, 24), bend=(26, 28), out=18, inn=(-10, -4), grip=EASY, drag=14, hang=8, shrug=-1, face=.45),
                  left=lambda p: Arm("shoulder", (.092, -.386, .004 + .012 * W(p)), (1, 0, -.8), (-.60, -1, .02), (-.85, -.10, -.36), FIST, -9))

# 男主角走路：驼着背，左手插兜、肘往外鼓着，右手垂在裤缝边荡。鞋子自己就朝外撇着，yaw 要往回补。
@move("Walk_hero", sex="m", who="player_male")
def lazy_m(b):
    return stride(b, **WALK, width=.080, yaw=-6, lean=(-2, 14), sway=.020, drop=3, nod=.6, head=(-1, 0, -4), arm=dict(size=HERO_M, reach=(5, 24), bend=(14, 24), out=18, inn=(-4, -2), grip=EASY, drag=14, hang=8, shrug=-4),
                  left=lambda p: LEAD["heroM"].L.but(at=(.128, .040, -.018), elbow=(1, .1, -.7), shrug=2))

# 女主角跑：真赶时间，步子比别人急，胳膊夹得紧、右边比左边甩得开。
@move("Run_hero", who="player_female")
def hurry(b): return stride(b, **RUN, lean=(9, 17), head=(-1, 0, 0), arm=dict(size=HERO, reach=(32, 64), bend=(74, 104), out=12, inn=(-12, 12), grip=KNOT), left=dict(reach=(28, 58), bend=(80, 106)))

# 男主角跑：一样干脆，步子更宽，手甩得更开。
@move("Run_hero", sex="m", who="player_male")
def hurry_m(b): return stride(b, **RUN, width=.060, yaw=-10, lean=(9, 17), head=(-3, 0, 0), arm=dict(size=HERO_M, reach=(34, 68), bend=(72, 104), out=13, inn=(-12, 12), grip=KNOT))

# 女主角冲刺：豁出去了，胸往前压，前面那只胳膊折紧，后面那只甩过胯，两只手刀子一样前后切。
@move("Sprint_hero", who="player_female")
def dash(b): return stride(b, **DASH, lean=(13, 28), head=(-4, 0, 0), arm=dict(size=HERO, reach=(40, 66), back=10, bend=(66, 114), out=13, inn=(-12, 12), grip=BLADE))

# 男主角冲刺：比她压得还低。
@move("Sprint_hero", sex="m", who="player_male")
def dash_m(b): return stride(b, **DASH, width=.058, yaw=-10, lean=(16, 29), head=(-4, 0, 0), arm=dict(size=HERO_M, reach=(42, 68), back=10, bend=(66, 114), out=13, inn=(-12, 12), grip=BLADE))

# Claude 跑：左臂一直抱着书，右手只在身子旁边和身后甩，不碰书；头低着看路，步子小而快。
@move("Run_claude", held=[BOOK])
def hug(b):
    return stride(b, **{**RUN, "time": 16 / 30, "land": .15, "leave": -.49, "leg": ((.075, -25, 32, 73), (.15, -22, 56, 78), (.25, -13, 82, 81), (.38, 4, 98, 79), (.53, 25, 97, 65), (.66, 39, 85, 42), (.76, 43, 60, 18), (.84, 42, 42, 4), (.914, 40, 39, -2))}, width=.040, yaw=1, lean=(9, 11), head=(8, 0, 0),
                  arm=dict(size=CLAUDE, reach=(18, 26), back=26, bend=(70, 62), out=20, inn=(-12, -16), grip=KNOT), left=lambda p: LEAD["claude"].L.but(at=(-.045, -.190, .188)))

# Claude 冲刺：书还是抱着，左肩压下去护住它，右手甩得开一些；身子比跑的时候低，头抬起来看前面。
@move("Sprint_claude", held=[BOOK])
def rush(b):
    return stride(b, **DASH, width=.040, yaw=1, lean=(13, 20), head=(0, 0, 0), arm=dict(size=CLAUDE, reach=(24, 44), back=22, bend=(68, 84), out=24, inn=(-12, -22), grip=KNOT), left=lambda p: LEAD["claude"].L.but(at=(-.045, -.190, .188)))

# ChatGPT 跑：练过的样子，身子整个往前送，手臂贴着身子前后摆得利落，起伏比别人小一点。
@move("Run_chatgpt", who="chatgpt")
def trained(b): return stride(b, **{**RUN, "bob": .7}, width=.040, yaw=1, lean=(10, 17), twist=7, drop=1.5, sway=.005, head=(-2, 0, 0), arm=dict(size=CHAT, reach=(34, 62), bend=(76, 100), out=13, inn=(-12, 12), grip=Grip(.74, .80, .85, .89, .75, .60, -.3), drag=2))

# 跳：程序按升得多快、落得多快来取。0 秒左脚尖蹬直，右膝提起来；.5 秒最高，右膝收在身前，左脚收在后面，身子舒展开；1 秒右腿伸下去够地，左腿还留在后面。
# 女生右手往前上方扬着把人带起来，落地时放低到胯边，左手从头到尾按着裙边；男生左拳在前面往上带、右拳甩在后面，腾空时两手张开稳住，左边靠前、右边靠后，落地时左手往下压、右手收到胯后。
@move("Jump", sex="fm", who=("crowd_girl_b", "crowd_boy_a"))
def jump(b):
    def leg(t, k, h, hip=0, **more): z, y = _foot(t, k, h, .87 + hip); return Leg(z=z, y=max(0, y), heel=h, **more)
    flat = Grip(.05, .10, .16, .23, .2, .35, -.2)
    if b.f:
        w = dict(x=.046, yaw=4); press = Arm("hips", (.125, .070, .205), (1, .1, -.6), (-.22, -1, .22), (-.30, .15, -1), Grip(.10, .15, .21, .28, .2, .5, -.3), 2)
        wing = lambda at, aim, up: Arm("shoulder", at, (.3, -.9, -.5), aim, (.10, -1, .15), flat, up)
        go = Pose(hips=(0, .055, .02), pelvis=(0, -4, 0), spine=(-6, 6, 0), head=(-10, 0, 1), R=wing((.200, .310, .080), (.40, .92, .15), 8), L=press.but(at=(.175, .060, .110), shrug=0), l=leg(-13, 2, 66, .055, **w), r=leg(58, 96, 40, .055, **w))
        top = Pose(hips=(0, .01, 0), pelvis=(4, -4, 1), spine=(-2, 5, -1), head=(-3, 0, 4), R=wing((.235, .240, .200), (.50, .80, .38), 7), L=press, r=leg(60, 100, 50, .01, **w), l=leg(-20, 96, 92, .01, **w))
        down = Pose(hips=(0, -.004, 0), pelvis=(5, -2, 0), spine=(6, 2, 0), head=(6, 0, 1), R=wing((.215, -.275, .150), (.55, -.52, .50), 0), L=press.but(at=(.150, .110, .190)), r=leg(24, 10, 4, -.004, **w), l=leg(-8, 44, 56, -.004, **w))
    else:
        w = dict(x=.072, yaw=4, knee=.03); lift = lambda up, bend, out, inn, grip=KNOT, **more: swing(0, BOY, (up, 0), (0, bend), out, (0, inn), grip).but(**more)
        go = Pose(hips=(0, .055, .02), pelvis=(1, 5, 0), spine=(-4, -8, 0), head=(-10, 0, -1), L=lift(66, 74, 40, -22), R=lift(-52, 60, 16, 0), l=leg(-13, 2, 66, .055, **w), r=leg(64, 100, 38, .055, **w))
        top = Pose(hips=(0, .01, 0), pelvis=(6, -5, 1), spine=(2, 6, -1), head=(-2, 0, -3), L=lift(46, 50, 46, -36, flat, fingers=(.82, .12, .55), palm=(-.06, -1, .15), shrug=1), R=lift(-38, 42, 38, -20, flat, fingers=(.68, -.70, .05), palm=(-.70, -.70, -.10)), r=leg(80, 112, 46, .01, **w), l=leg(-20, 92, 90, .01, **w))
        down = Pose(hips=(0, -.004, 0), pelvis=(6, -2, 0), spine=(9, 2, 0), head=(7, 0, -1), L=lift(18, 44, 36, -26, flat, fingers=(.72, -.44, .54), palm=(-.46, -.88, .1)), R=lift(-34, 32, 20, -12, flat, fingers=(.56, -.82, .05), palm=(-.82, -.56, -.1)), r=leg(26, 10, 2, -.004, **w), l=leg(-8, 46, 56, -.004, **w))
    return Keys(K(0, go), K(.5, top), K(1, down), lag=dict(spine=0, head=.02, arms=.03, grips=.04))
