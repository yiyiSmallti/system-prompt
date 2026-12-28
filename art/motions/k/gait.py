"""走和跑：两只脚按着地、离地的规律走，身子跟着起伏、扭转。各人的味道靠参数和 upper 里自己摆的手。
慢走用 pace（老人、逛街、端着东西），正常走、跑、冲用 stride；walk 是 pace 的底子，别直接用。"""
from .skel import *
from .clip import Cycle


def walk(b, *, time=1.06, speed=1.35, stance=.62, width=.055, yaw=3, lift=.045, strike=16, push=40, knee=0, bob=.016, sway=.016, twist=5, drop=3, lean=3, chest=4, nod=1.5, hips=0,
         arms=(24, 18), bend=(12, 26), out=.10, back=0, head=(2, 0, 0), spine=(0, 0, 0), grip=LOOSE, upper=None, drag=0, run=False, air=.20):
    """一圈两步。time 一圈几秒，speed 米/秒（脚着地时往后滑的速度，要和游戏里走路的速度对上，步长 = time*speed/2）。
    stance 每只脚着地占一圈的多少（走 .6 上下，跑 .35 上下）；width 脚离中线；yaw 脚尖朝外；lift 抬脚高；strike 着地时脚尖翘几度；push 离地时脚跟抬几度；
    bob 身子起伏、sway 左右送胯（米）；twist 胯左右转、drop 胯左右歪（度）；lean 前倾；chest 肩膀反着转几度；nod 头一步一点；hips 胯整个低多少（老人、累了往下坐，负数）；
    arms 摆臂（往前、往后几度）；bend 肘弯（后摆时、前摆时）；out 手离身子多远；back 肩膀往后收几度；drag 拖着脚（0–1）；
    upper(姿势, 相位 0–1) → 姿势：自己改上半身，比如背着手、插口袋。run 是跑，air 跑起来脚在半空最高多高。"""
    S = time * speed
    def foot(q):                                       # q：0 脚跟着地。返回 z、y、脚跟角
        q %= 1
        if q < stance:
            z = S * stance * .52 - speed * time * q; e = max(0, 1 - q / .10); heel = -strike * e * e * (1 - drag)
            late = max(0, (q - (stance - .24)) / .24); heel += push * (1 - .5 * drag) * late ** 2 * (3 - 2 * late)
            return z, 0, heel
        u = (q - stance) / (1 - stance); z0, z1 = S * stance * .52 - S * stance, S * stance * .52; s = u * u * (3 - 2 * u); on = -S * (1 - stance) * .7      # 两头接着地面的速度：离地后还往后荡一点，落地前先往回收
        y = lift * (1 - .75 * drag) * math.sin(math.pi * min(1, u * 1.08)) ** 1.2 if u < .926 else 0
        heel = push * (1 - .5 * drag) * (1 - u) ** 2 * (1 - .35 * u) - strike * (1 - drag) * u ** 3
        if run: y += air * math.sin(math.pi * u) ** 1.5; heel += 35 * math.sin(math.pi * u) ** 2
        return z0 + (z1 - z0) * s + on * u * (1 - u) * (1 - 2 * u), y, heel
    W = lambda q, k=1: math.cos(2 * math.pi * k * q)
    def fn(q):
        zl, yl, hl = foot(q); zr, yr, hr = foot(q + .5)
        up = -W(q - (.055 if not run else .17), 2) * bob                                    # 刚着地最低，单腿撑着最高；跑反过来，腾空最高
        side = -sway * math.sin(2 * math.pi * (q - .06))                                    # 左脚撑着时往左送
        yaw_, roll = twist * W(q + .02), drop * math.sin(2 * math.pi * (q - .06))
        def arm(ph):                                                                         # ph 0：这只手在最前
            a = W(ph); deg = a * arms[0] if a > 0 else a * arms[1]; e = bend[0] + (bend[1] - bend[0]) * (a + 1) / 2
            L1, L2 = .223, .218; th, el = math.radians(deg - back), math.radians(e)
            z = L1 * math.sin(th) + L2 * math.sin(th + el); y = -(L1 * math.cos(th) + L2 * math.cos(th + el))
            f = (0.02, -math.cos(th + el * 1.1), math.sin(th + el * 1.1))
            return Arm("shoulder", (out, y * .985, z), (.45, 0, -1), f, (-1, 0, -.25), grip)
        p = Pose(hips=(side, hips + up - .010, 0), pelvis=(lean * .6, yaw_, roll), spine=(lean + spine[0], -yaw_ * chest / max(twist, .1) * .8 + spine[1], -roll * .55 + spine[2]),
                 head=(head[0] + nod * W(q - .10, 2), head[1] + yaw_ * .15, head[2] + roll * .25), L=arm(q + .5 - .03), R=arm(q - .03),
                 l=Leg(width, zl, yaw, hl, knee, yl), r=Leg(width, zr, yaw, hr, knee, yr))
        return upper(p, q % 1) if upper else p
    return Cycle(time, fn)


def pace(b, trail=.05, spring=0, stance=.62, upper=None, fold=1, kick=.55, *, push, time, rise=.27, **k):
    """慢慢走的都用它，参数同 walk。walk 的两只脚摆得偏前，前脚落地够不着、后腿离了地还拖着，一路直着腿。这里两只脚都往后挪 trail 米；push 是离地时脚跟总共抬几度，其中 kick 这么多
    留到最后一下才蹬，膝盖一路弯着离地；抬起来的那条先折膝盖再往前带（fold 折多少），脚尖离地不快过 rise 米/秒；spring 是撑着的那只脚早早踮起来几度，走到正中最高。"""
    bump = lambda x: math.cos(math.pi / 2 * max(-1, min(1, x))) ** 2
    def up(p, q):
        def f(leg, u):
            u %= 1; v = max(0, (u - stance) / (1 - stance)); off = fold * math.sin(math.pi * v ** .8) ** 2; high = leg.y + .02 * off * (1 - v)
            return leg.but(z=leg.z - trail + .10 * off - .06 * fold * math.sin(math.pi * v ** 3) ** 2, y=high and high * math.tanh(rise * v * (1 - stance) * time / high),
                           heel=leg.heel + spring * bump(2 * u / stance - 1) + 26 * off * (1 - v) + push * kick * bump((u - stance - .03) / .16))
        p = p.but(l=f(p.l, q), r=f(p.r, q + .5))
        return upper(p, q) if upper else p
    return walk(b, time=time, stance=stance, upper=up, push=push * (1 - kick), **k)


# ---------------------------------------------------------------- 大步走、跑、冲刺：先定大腿和膝盖的角度，再倒推脚在哪
TH, SH = .376, .401                                       # 大腿、小腿多长（1.62 米的身材）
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

def swing(ph, reach, bend, out, inn, grip, drag=10, shrug=0, open=0):
    """摆着的一只手，ph 0 在最前、.5 在最后。reach 大臂往前、往后几度，bend 在后、在前时肘弯几度，out 大臂往外张几度，inn 在后、在前时小臂往里收几度（负的是往外撇），open 往后甩到一半时肘张开几度，drag 手腕拖在后面几度。"""
    a = W(ph); f = (a + 1) / 2; up = a * reach[a < 0]; p = math.sin(2 * math.pi * ph); el = up + bend[0] + (bend[1] - bend[0]) * f - open * p * p * (1 if p > 0 else .4); o, i, u, l, w = (math.radians(v) for v in (out, inn[0] + (inn[1] - inn[0]) * f * f, up, el, el + drag * p))
    E = V(math.sin(o), -math.cos(u) * math.cos(o), math.sin(u) * math.cos(o)) * .200; way = lambda l: V(-math.sin(i), -math.cos(l) * math.cos(i), math.sin(l) * math.cos(i))
    return Arm("shoulder", tuple(E + way(l) * .196), tuple(E + V(.02, 0, -.02)), tuple(way(w)), (-1, 0, -.15), grip, shrug)

def stride(b, *, time, speed, land, leave, hips, heel, leg, arm, left={}, bob=1, width=.045, yaw=2, knee=0, far=.78, lag=.03, lean=(12, 12), twist=5, chest=.7, drop=2, sway=.008, head=(0, 0, 0), nod=0):
    """一圈两步，相位 0 是左脚着地。land、leave：脚在身前多远着地、身后多远离地（米，离地的那段身子腾空；加起来超过半圈就是走）。hips 胯低多少，bob 起伏多少倍。
    heel：（着地时脚尖翘几度，踩到几成放平，几成起脚跟，离地时脚跟抬几度，抬得多急，最后前脚掌离地多急）；leg：离地以后的（时刻 0–1，大腿往前几度，膝盖弯几度，脚跟抬几度）。
    arm：swing 的参数；left：左手和右手不一样的那几样，或者一副定住的 Arm。far：左腿在最前的相位，手比它晚 lag。lean 胯、胸往前倾几度；twist 胯转几度，chest 肩反着转它的几成；drop 胯歪几度；nod 头点几度。"""
    S = time * speed; D = (land - leave) / S; air = .5 - D; v = 4.9 * air * time * bob; strike, flat, lift, push, power, roll = heel; left = left if isinstance(left, Arm) else {**arm, **left}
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
                    L=left if isinstance(left, Arm) else swing(ph - .5, **left), R=swing(ph, **arm), l=Leg(width, zl, yaw, hl, knee, yl), r=Leg(width, zr, yaw, hr, knee, yr))
    return Cycle(time, lambda q: fn(q + (.22 if air < 0 else .32)))         # 从最顺的那一刻开始，接头不落在脚着地、离地那一下
