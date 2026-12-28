"""DeepSeek 的战斗服：武器是一把跟她半个人一样长的饭勺。平时扎着马步、斜拖着勺子打瞌睡；一动手就又重又狠，抡完被勺子拽着转。

勺子比手重要，所以这里先定勺子在哪、朝哪，再倒推两只手：身子、勺子、左手、脚各有各的时间轴，逐帧算好交给 Keys。
"""
from dataclasses import dataclass, replace
from k import *
from k import see
from k.clip import _weights
from k.skel import V, X, Y, Z, ONE, unit, flat, turn, inv, mul, look, blend, about

WHO = "deepseek_battle"
TILT = 20                                                  # 柄在拳头里斜着：勺头往指尖那边倒几度
AT = (0, -.026, .016)                                      # 柄往掌根收、离开掌心一点，才是攥在拳头里
SPOON = Held("ladle_steel", "R", AT, (90 - TILT, -90, 0))
GRASP = Grip(.60, .62, .66, .70, .45, .75)


@dataclass
class G:
    """右手握住的勺子。at 握把中心，to 勺头朝哪，fingers 手指那一面朝哪（勺面也朝那边），elbow 肘尖；都在 on 里量：air 两肩中间、方向按地面的（身子怎么拧都不变），chest 跟着胸口转，root 地面。
    firm：fingers 有多要紧，0 就让手自己找舒服的握法。"""
    at: tuple; to: tuple; fingers: tuple = (0, 0, 1); elbow: tuple = (.6, -1, -.2); on: str = "air"; firm: float = 0
    def but(self, **k): return replace(self, **k)

@dataclass
class Two:
    """左手也握在柄上，离右手 s 米（负的在柄尾那头）；elbow 按地面的方向，x 朝外。"""
    s: float = -.10; elbow: tuple = (.1, -1, .1)


_body = None
def _who():
    global _body
    if _body is None: _body = see.body(WHO)
    return _body

def _from(B, on, T, At):
    o, ax = B._frame("chest" if on == "air" else on, "", T, At); return o, ONE if on == "air" else ax

def _fist(to, f):
    """勺子朝 to、手指朝 f 时，手的坐标（y 手指，z 掌心）。"""
    to = unit(to); f = unit(flat(f, to)); a = math.radians(TILT); y = f * math.cos(a) + to * math.sin(a); return look(np.cross(f, to), y)

def _reach(B, side, At, wrist):
    """够不着就软软地收住，胳膊不绷成一根棍。"""
    a, b, c = (B.rest[side + n] for n in ("UpperArm", "LowerArm", "Hand")); full = np.linalg.norm(b - a) + np.linalg.norm(c - b); v = wrist - At[side + "UpperArm"]; d = np.linalg.norm(v); k = .92 * full
    return wrist if d < k else At[side + "UpperArm"] + v / d * (k + .065 * full * math.tanh((d - k) / (.065 * full)))

def _mix(track, t, *names):
    ps = _weights(track, t, False); return [sum(np.array(getattr(p, n), float) * w for p, w in ps) for n in names]

def bake(T, body, spoon, left, spin=None, feet=None, layers=(), lag=(.03, .05)):
    """body：K(秒, Pose)；spoon：K(秒, G)；left：K(秒, Arm 或 Two)；spin：[(秒, 往右转几度, 曲线)]；feet：{"l": [(起, 落, Leg, 朝向, 抬多高)], "r": …}，不写就用 Pose 里的。"""
    B = _who(); S = B.size; n = round(T * FPS); out = []; one = lambda tr: tr if len(tr) > 1 else tr + [K(T, tr[0].pose)]
    body, spoon, left = one(body), one(spoon), one(left); ends = [K(a, Pose(whole=(0, b, 0)), c) for a, b, c in (spin or [(0, 0, "io"), (T, 0, "io")])]
    facing = lambda t: ends[0].pose.whole[1] if t <= 0 else _mix(ends, t, "whole")[0][1]
    toe = V(0, 0, B.rest["LeftToes"][2] / S)
    def foot(s, t, th):
        k = -1 if s == "l" else 1; now, ang, up, tip = getattr(body[0].pose, s), 0, 0, 0
        for a, b, leg, to, lift in feet.get(s, ()):
            if t <= a: break
            u = min(1, (t - a) / (b - a)); e = u * u * (3 - 2 * u); mix = lambda f: getattr(now, f) * (1 - e) + getattr(leg, f) * e
            nxt = Leg(*(mix(f) for f in ("x", "z", "yaw", "heel", "knee", "y"))); arc = math.sin(math.pi * u)
            now, ang, up, tip = nxt if u < 1 else leg, ang + (to - ang) * e, lift * arc, 26 * arc * min(1, lift / .05)
        p = turn(about(ang - th, Y), V(k * now.x, 0, now.z) + toe) - toe; off = ang - th; hold = max(-32, min(32, off))
        return Leg(k * p[0], p[2], now.yaw + k * hold, now.heel + tip + min(16, abs(off - hold) * .5), now.knee, now.y + up)
    # 第一遍：身子、脚、勺子的位置和朝向；手绕着柄怎么握先不定
    rows = []; reach = V(0, .085 + AT[1], .012 + AT[2]); axis = V(-math.cos(math.radians(TILT)), math.sin(math.radians(TILT)), 0)
    for i in range(n + 1):
        t = T * i / n; P = Pose(*(tuple(v) for v in _mix(body, t, "hips", "pelvis")), *(tuple(v) for v in _mix(body, max(0, t - lag[0]), "spine")), *(tuple(v) for v in _mix(body, max(0, t - lag[1]), "head")))
        th = facing(t); ps = _weights(body, t, False)
        for s in "lr":
            setattr(P, s, foot(s, t, th) if feet else Leg(*(sum(getattr(getattr(p, s), f) * w for p, w in ps) for f in ("x", "z", "yaw", "heel", "knee", "y"))))
        for f in layers: P = _plus(P, f(t, T))
        P.L = P.R = Arm("chest", (.2, -.3, .1), (1, -.5, 0), (0, -1, 0), (-1, 0, 0)); Q, _, _ = B.solve([(P, 1)]); At = B.at
        pos = np.zeros(3); el = np.zeros(3); hs = []; firm = 0
        for g, w in _weights(spoon, t, False):
            o, ax = _from(B, g.on, Q, At); pos += (o + turn(ax, V(*g.at) * S)) * w; el += turn(ax, unit(V(*g.elbow))) * w; hs.append((_fist(turn(ax, V(*g.to)), turn(ax, V(*g.fingers))), w)); firm += g.firm * w
        rows.append((t, th, P, Q, At, pos, el, blend(hs), firm))
    def right(row, roll):
        t, th, P, Q, At, pos, el, H, _ = row; H = mul(about(roll, turn(H, axis)), H); wrist = _reach(B, "Right", At, pos - turn(H, reach))
        return Arm("root", tuple(wrist / S), tuple(el), tuple(turn(H, Y)), tuple(turn(H, Z)), GRASP), H, wrist
    rolls = _comfy(B, "Right", rows, lambda k, a: right(rows[k], a)[0], lambda k: .25 + 12 * rows[k][8], (0, n))
    # 第二遍：右手定了，勺子就定了；左手跟上去
    flip = lambda v: np.array((-v[0], v[1], v[2])); held = []
    for row, roll in zip(rows, rolls):
        t, th, P, Q, At = row[:5]; P.R, H, wrist = right(row, roll); real = wrist + turn(H, reach); to = turn(H, axis); held.append((H, real, to))
    def left_(k, roll):
        t, th, P, Q, At = rows[k][:5]; H, real, to = held[k]; pos = np.zeros(3); el = np.zeros(3); hs = []; gr = np.zeros(7)
        for l, w in _weights(left, t, False):
            if isinstance(l, Two):
                c = real + to * l.s; h = _fist(flip(to), flip(turn(about(roll, to), turn(H, Y)))); pos += (flip(c) - turn(h, reach)) * w; el += unit(V(*l.elbow)) * w; gr += GRASP.row() * w
            else:
                o, ax = _from(B, l.on, Q, At); out_ = lambda v: flip(turn(ax, flip(V(*v)))); pos += flip(o + turn(ax, flip(V(*l.at)) * S)) * w; el += unit(out_(l.elbow)) * w; h = look(out_(l.palm), out_(l.fingers)); gr += l.grip.row() * w
            hs.append((h, w))
        h = blend(hs); got = _reach(B, "Left", At, flip(pos)); return Arm("root", tuple(flip(got) / S), tuple(el), tuple(turn(h, Y)), tuple(turn(h, Z)), Grip(*gr))
    both = [sum(w for l, w in _weights(left, r[0], False) if isinstance(l, Two)) for r in rows]
    rolls = _comfy(B, "Left", rows, lambda k, a: left_(k, a), lambda k: .02, (), both)
    for k, (row, roll) in enumerate(zip(rows, rolls)):
        P = row[2]; P.L = left_(k, roll); P.whole = (0, row[1], 0); out.append(K(row[0], P, "lin"))
    return Keys(*out, lag=False)

def _wrist(B, side, row, arm):
    T, At = dict(row[3]), dict(row[4]); B._arm(side, [(Pose(L=arm, R=arm), 1)], [(Pose(L=arm, R=arm), 1)], T, At); q = mul(inv(T[side + "LowerArm"]), T[side + "Hand"]); x = X if side == "Right" else -X
    return (math.degrees(2 * math.atan2(q[0], q[3])) + 180) % 360 - 180, math.degrees(math.acos(max(-1, min(1, float(np.dot(turn(q, x), x))))))

def _comfy(B, side, rows, arm, keep, fixed, on=None):
    """手绕着柄转多少最舒服：每帧试一圈，手腕少拧少折，手转得顺，小臂不从 180 度那头翻过去（动态规划找一条最省的路）。keep 是尽量别偏离原来写的朝向，fixed 这几帧必须照写的。"""
    N, M = len(rows), 36; deg = np.arange(M) * 10.0; off = np.minimum(deg, 360 - deg); cost = np.zeros((N, M)); tw = np.zeros((N, M)); hand = np.zeros((N, M, 4))
    for k in range(N):
        for j in range(M):
            a = arm(k, deg[j]); hand[k, j] = look(V(*a.palm), V(*a.fingers)); free = on and on[k] < .05
            if not free: tw[k, j], fo = _wrist(B, side, rows[k], a); cost[k, j] = (max(0, abs(tw[k, j]) - 45) / 35) ** 2 + (max(0, fo - 40) / 25) ** 2 + keep(k) * (off[j] / 60) ** 2
    for k in fixed: cost[k] += np.where(off > 0, 1e4, 0)
    best = cost[0].copy(); back = []; bend = lambda a, b: np.degrees(2 * np.arccos(np.minimum(1, abs(a @ b.T))))
    for k in range(1, N):
        tot = best[None] + (bend(hand[k], hand[k - 1]) / 16) ** 2 + (np.maximum(0, abs(tw[k][:, None] - tw[k - 1][None]) - 40) / 50) ** 2; j = tot.argmin(1); back.append(j); best = tot[np.arange(M), j] + cost[k]
    path = [int(best.argmin())]
    for j in reversed(back): path.append(int(j[path[-1]]))
    way = np.degrees(np.unwrap(np.radians(deg[path[::-1]]))); soft = way.copy()
    for _ in range(4): soft[1:-1] = soft[1:-1] * .5 + (soft[:-2] + soft[2:]) * .25
    return soft

def _plus(p, d):
    q = copy(p)
    for n in ("hips", "pelvis", "spine", "head"):
        if n in d: setattr(q, n, tuple(a + b for a, b in zip(getattr(q, n), d[n])))
    return q


# ---------------------------------------------------------------- 待机的那副样子，所有招式从这里起、回到这里
REST = Pose(hips=(-.034, -.164, -.006), pelvis=(6, 26, -1), spine=(9, 20, -1), head=(5, -2, 10), l=Leg(.235, .15, 8, 0, .04), r=Leg(.262, -.17, 36, 0, .25))
CARRY = G((.305, .81, 0), (.68, -.64, -.36), (.46, -.47, .75), (1, -.5, .2), "root", firm=1)
CHIN = Arm("chest", (.145, .008, .172), (.35, -1, .05), (-.56, .80, .05), (-.36, -.15, -1), Grip(.20, .34, .48, .60, .30, .55, -.3))

# 收招共用的：勺子落过头一点再颠回去，人跟着坠一下，左手先在身侧荡一下再抬回下巴底下
LOW = CARRY.but(at=(.306, .78, .01), to=(.62, -.72, -.30))
HEAVY = REST.add(hips=(.006, -.028, 0), pelvis=(4, 0, 0), spine=(4, -3, 2), head=(11, 1, 1)); LAZY = Arm("air", (.25, -.26, .18), (.6, -1, -.4), (-.2, -.2, 1), (-.8, -.3, .1), SOFT)


def play(T, body, spoon, left, **more):
    """一次性的招：头尾自动接上待机的样子。"""
    ends = lambda track, rest: [K(0, rest), *track, *([K(T, rest)] if track[-1].t < T else [])]
    return bake(T, ends(body, REST), ends(spoon, CARRY), ends(left, CHIN), **more)

act = lambda name, hit, **k: move(name + "_deepseek", act=name, who=WHO, held=[SPOON], upper=False, hit=hit, **{"in_": .08, "out_": .15, **k})


# 平时：扎着低马步，勺子斜拖在身侧，沉得把那边肩膀都坠下去。眼皮打架，脑袋跟着勺头一点点往下掉，真睡着了，一下惊醒弹起来，把勺子往上颠一颠，又困回去。
@move("Stance_deepseek", who=WHO, held=[SPOON], face=((0, "sleepy"), (3.1, "asleep"), (4.6, "surprised"), (5.5, "sleepy")))
def stance(b):
    doze = REST.add(hips=(.004, -.012, .020), pelvis=(-1, -2, 0), spine=(7, -3, 1), head=(16, 1, 4)); wake = REST.add(hips=(-.004, .020, 0), spine=(-6, 1, -1), head=(-8, 2, -6))
    up = CARRY.but(at=(.31, .86, .02), to=(.80, -.36, -.42), fingers=(.46, -.40, .78)); drop = CARRY.but(at=(.306, .756, .01), to=(.60, -.76, -.27), fingers=(.34, -.58, .70))
    c = bake(8, [K(0, REST), K(1.2, REST), K(3.9, doze), K(4.55, doze.add(head=(3, 0, 1))), K(4.78, wake, "out"), K(5.7, REST), K(8, REST)], [K(0, CARRY), K(1.4, CARRY), K(4.1, drop), K(4.57, drop), K(4.82, up, "out"), K(5.8, CARRY), K(8, CARRY)],
             [K(0, CHIN), K(1.5, CHIN), K(4.2, CHIN.move(x=.004, y=-.030, z=-.006)), K(4.6, CHIN.move(x=.004, y=-.032, z=-.006)), K(4.84, CHIN.move(y=.022, z=.004), "out"), K(5.9, CHIN), K(8, CHIN)], layers=[alive(1.1, 4), rock(1, .2, hips=(.007, 0, 0), pelvis=(0, 1.2, .6))]); c.loop = True; return c


# 横抡：拧身蓄住，一步跨出去平着扫过半圈，从后脚到勺头拉成一条线；收不住，被勺子拽着转一整圈，单脚晃两下才站稳。
@act("ds_swing", [.33], face=((0, "sleepy"), (.12, "angry"), (.62, "dizzy"), (1.16, "sleepy")))
def swing(b):
    coil = REST.but(hips=(.115, -.26, -.060), pelvis=(13, 50, 0), spine=(16, 64, 12), head=(4, 10, -6))
    hit = REST.but(hips=(-.05, -.195, .05), pelvis=(17, 0, 0), spine=(24, -2, -2), head=(8, -2, -2))
    line = REST.but(hips=(-.165, -.255, .03), pelvis=(14, -48, -2), spine=(40, -82, 0), head=(8, -34, -12))
    whirl = REST.but(hips=(.06, -.07, -.03), pelvis=(4, -10, 4), spine=(-8, -30, 20), head=(-4, -22, 14)); teeter = whirl.but(hips=(-.045, -.085, .02), pelvis=(6, -6, -4), spine=(14, -14, -12), head=(10, -10, -10))
    out = G((-.37, .00, .13), (-.80, .48, -.34), (-.5, -.5, .65), (.2, -1, .6), firm=.3); pull = G((-.38, .02, .08), (-.80, .45, .20), (.4, -1, 0), (.6, -.4, .7)); drag = Two(elbow=(.5, -1, -.2))
    return play(1.4, [K(.17, coil, "out"), K(.30, hit, "io", True), K(.42, line), K(.53, line.add(hips=(-.01, -.006, 0), spine=(2, -3, 0))), K(.72, whirl), K(.90, whirl.add(spine=(2, 4, 3))), K(1.07, teeter)],
                [K(.08, G((.41, -.17, -.07), (.42, -.41, -.78), (.6, -.2, .5), (.8, -.2, .6)), "io", True), K(.18, G((.36, -.16, -.02), (.80, .16, -.58), (.9, -.2, -.6), (.9, -.6, .3))), K(.26, G((.28, -.14, .28), (.86, .36, .36), (0, -.3, 1), (-.4, -1, 0)), "io", True), K(.34, G((-.02, -.12, .42), (-.10, .20, .98), (-1, 0, .1), (.1, -1, 0)), "io", True), K(.43, out), K(.54, out.but(elbow=(.1, -.4, .9))), K(.70, pull), K(.91, pull.but(at=(-.42, 0, .12), to=(-.88, .40, -.05))), K(1.18, G((.02, -.36, .30), (.02, -.95, .30), (.4, 0, .9), (.45, -.8, .45)), "io", True)],
                [K(.18, Two(-.13, (.2, -1, .4))), K(.30, Two(-.09, (.8, -.3, -.5))), K(.43, Two(-.14, (0, -1, -.4))), K(.72, drag), K(.96, drag), K(1.10, Arm("air", (.39, -.07, .04), (.4, -1, -.4), (.90, .10, .40), (-.30, .45, .85), OPEN))],
                spin=[(0, 0, "io"), (.48, 0, "io"), (1.00, -336, "io"), (1.18, -360, "io")],
                feet=dict(l=[(.03, .15, Leg(.235, .16, 8, 34, 0), 0, 0), (.16, .31, Leg(.30, .12, 34, 0, .55), 0, .012), (.67, .85, Leg(.08, .03, 8, 6, .1), -345, .06), (1.18, 1.32, REST.l, -360, .03)], r=[(.22, .41, Leg(.48, -.14, 24, 52, .1), 0, .02), (.52, .69, Leg(.09, .02, 6, 20, 0), -190, .05), (.82, .98, Leg(.05, -.20, 6, 62, 0, .18), -335, .03), (1.05, 1.18, REST.r, -360, .02)]))


# 三连：一下比一下大。先懒洋洋单手往左上一撩，再双手抓住往右横扫出去，最后迈一大步从头顶劈到地上。
@act("ds_combo", [.34, .80, 1.30], face=((0, "sleepy"), (.52, "angry"), (1.72, "sleepy")))
def combo(b):
    dip = REST.but(hips=(.02, -.185, -.03), pelvis=(14, 34, 0), spine=(8, 40, 6), head=(8, 4, 5))
    h1 = REST.but(hips=(-.065, -.100, .03), pelvis=(4, -8, -3), spine=(-14, -34, -10), head=(0, -10, 9))
    turn2 = REST.but(hips=(-.085, -.24, .0), pelvis=(14, -26, 0), spine=(14, -66, -6), head=(8, -14, -2)); mid2 = REST.but(hips=(.05, -.195, .03), pelvis=(22, 10, 0), spine=(20, 4, 0), head=(8, 2, 0))
    h2 = REST.but(hips=(.175, -.235, .04), pelvis=(14, 42, 2), spine=(38, 72, 4), head=(6, 22, -6))
    top = REST.but(hips=(0, .045, .07), pelvis=(4, 12, 0), spine=(-28, 22, 6), head=(0, 0, 8)); mid3 = REST.but(hips=(-.01, -.10, .11), pelvis=(20, 2, 0), spine=(8, 6, 3), head=(8, -4, 6))
    h3 = REST.but(hips=(-.02, -.34, .15), pelvis=(42, -8, 0), spine=(62, -22, 0), head=(16, -8, 2)); up = REST.but(hips=(0, -.19, .06), pelvis=(34, 6, 0), spine=(24, 6, 2), head=(14, 0, 5))
    floor = G((-.03, .335, .60), (-.52, -.64, .56), (0, -.6, -.8), (.3, -1, -.2), "root"); side = G((.38, -.10, .10), (1, .10, .05), (.1, -1, .5), (0, -1, -.4))
    return play(2.1, [K(.14, dip, "out"), K(.33, h1), K(.47, h1.add(hips=(-.004, -.010, 0), spine=(1, -3, -1))), K(.62, turn2), K(.76, mid2, "io", True), K(.88, h2), K(.99, h2.add(hips=(.01, -.008, 0), spine=(2, 3, 0))), K(1.14, top), K(1.23, mid3, "io", True), K(1.29, h3), K(1.40, h3.add(hips=(0, -.015, .005), spine=(3, 0, 0))), K(1.62, h3.add(hips=(0, .02, 0), spine=(-4, 0, 2), head=(6, 0, 5))), K(1.86, up)],
                [K(.15, CARRY.but(at=(.30, .77, -.10), to=(.62, -.50, -.60))), K(.29, G((.09, -.10, .45), (-.20, -.36, .92), (0, .3, 1), (.86, -.29, .36)), "io", True), K(.39, G((-.27, .14, .26), (-.50, .86, -.08), (-.4, .3, .9), (0, -1, .3))), K(.48, G((-.27, .15, .25), (-.54, .82, -.20), (-.4, .3, .9), (0, -1, .3))),
                 K(.63, G((-.28, -.22, .10), (-.62, -.30, -.72), (0, 0, 1), (.1, -1, .2))), K(.79, G((.05, -.14, .36), (0, .25, .97), (1, .3, .2), (0, -1, -.4)), "io", True), K(.89, side), K(1.00, side.but(to=(1, .14, -.02))),
                 K(1.08, G((.28, .20, .26), (.70, .70, .10), (0, .5, 1), (.6, -.8, .2)), "io", True), K(1.16, G((.06, .47, .05), (.55, .46, -.70), (0, 1, -.2), (.6, 0, .8))), K(1.23, G((.03, .22, .40), (-.05, .80, .60), (0, -.5, 1), (.6, -.6, .2)), "io", True), K(1.30, floor), K(1.36, floor.but(at=(-.03, .365, .595), to=(-.52, -.60, .61))), K(1.46, floor), K(1.62, floor.but(at=(-.01, .335, .59))),
                 K(1.90, G((.45, -.34, .38), (-.58, -.67, -.12), (.4, 0, .9), (.8, .6, -.23)), "io", True)],
                [K(.15, Arm("air", (.10, -.12, .20), (.6, -1, -.2), (-.6, .7, .3), (-.3, -.2, -1), SOFT)), K(.36, Arm("air", (.33, -.23, -.10), (.4, .1, -1), (.50, -.80, -.1), (-.6, -.3, .6), LOOSE)), K(.48, Arm("air", (.33, -.24, -.10), (.4, .1, -1), (.50, -.80, -.1), (-.6, -.3, .6), LOOSE)), K(.62, Two(elbow=(.4, -1, 0))), K(.88, Two()), K(1.16, Two(elbow=(.8, .1, .55))), K(1.30, Two(elbow=(.7, -.9, 0))), K(1.62, Two(elbow=(.7, -.9, 0))), K(1.80, LAZY)],
                feet=dict(l=[(.20, .34, Leg(.21, .22, 6, 0, .05), 0, .012), (.70, .86, Leg(.37, -.02, 26, 48, .1), 0, .02), (1.02, 1.15, Leg(.10, .15, 2, 20, -.1, .16), 0, .03), (1.17, 1.29, Leg(.15, .42, 4, 0, .05), 0, .02), (1.74, 1.96, REST.l, 0, .03)], r=[(.64, .79, Leg(.31, .12, 30, 0, .5), 0, .018), (1.04, 1.16, Leg(.13, -.46, 14, 74, 0, .12), 0, 0), (1.18, 1.28, Leg(.17, -.50, 22, 58, .05), 0, 0), (1.64, 1.86, REST.r, 0, .02)]), lag=(.02, .04))


# 抡起来砸：先沉下去，勺子拖在身后；踮着一只脚高高抡过头顶，整个人往后弓成一张弓，被勺子坠得晃一下；跃起来连人带勺砸到地上，单膝跪着喘两口，拄着勺子撑起来。
@act("ds_smash", [.76], face=((0, "sleepy"), (.12, "angry"), (1.00, "sleepy")))
def smash(b):
    gather = REST.but(hips=(.060, -.325, -.08), pelvis=(36, 34, 0), spine=(35, 58, 8), head=(4, 10, -4))
    hoist = REST.but(hips=(-.02, .030, .135), pelvis=(-5, 12, 0), spine=(-38, 20, 6), head=(-2, 0, 9)); mid = REST.but(hips=(-.01, -.10, .13), pelvis=(26, 10, 0), spine=(10, 14, 3), head=(8, 2, 6))
    slam = REST.but(hips=(0, -.36, .18), pelvis=(46, 8, 0), spine=(61, 0, 0), head=(18, 4, 0)); sink = slam.but(hips=(0, -.44, .18), spine=(67, -2, 0), head=(25, 3, 2)); pant = slam.but(hips=(.005, -.42, .175), spine=(57, 0, 2), head=(23, 1, 8)); up = REST.but(hips=(0, -.22, .08), pelvis=(36, 14, 0), spine=(26, 14, 2), head=(16, 0, 5))
    over = G((.06, .47, .00), (.46, .60, -.65), (0, 1, -.2), (.6, 0, .8)); floor = G((.065, .335, .65), (.26, -.64, .71), (.15, -.6, -.75), (-.1, -.5, -.8), "root", firm=.2); lift = Two(elbow=(.8, .1, .55))
    return play(1.7, [K(.21, gather, "out"), K(.27, gather.add(hips=(0, -.01, 0))), K(.48, hoist), K(.62, hoist.add(spine=(-5, 2, -3), hips=(.004, .008, .012), head=(-2, 0, 2))), K(.69, mid, "io", True), K(.75, slam), K(.88, sink), K(1.02, pant), K(1.18, pant.add(hips=(0, -.012, 0), spine=(6, 0, 0), head=(5, 0, 1))), K(1.44, up)],
                [K(.07, G((.27, -.33, -.04), (.24, -.81, -.56), (.6, -.4, .4), (1, 0, .4)), "io", True), K(.22, G((.30, -.34, -.08), (.74, -.40, -.54), (.9, .2, -.6), (.3, -.15, 1))), K(.29, G((.36, -.17, .08), (.86, .31, -.49), (.6, .4, .2), (.2, -.3, 1)), "io", True), K(.40, G((.23, .21, .18), (.26, .65, -.67), (.2, .6, .7), (.2, -.2, 1)), "io", True), K(.50, over), K(.63, over.but(at=(.06, .46, -.03), to=(.52, .34, -.78))),
                 K(.68, G((.05, .25, .50), (.60, .72, .12), (0, -.5, 1), (.5, -.8, .3)), "io", True), K(.76, floor), K(.82, floor.but(at=(.065, .365, .645), to=(.26, -.57, .77))), K(.92, floor.but(at=(.065, .355, .65))), K(1.20, floor.but(at=(.065, .355, .645))), K(1.28, floor.but(at=(.085, .39, .60), to=(.24, -.70, .67))),
                 K(1.46, G((.38, -.38, .28), (-.50, -.82, .31), (.4, 0, .9), (.6, .4, -.4)), "io", True)],
                [K(.22, Two(elbow=(.8, -.8, .3))), K(.50, lift), K(.62, lift), K(.76, Two(-.09, (.8, -.6, .1))), K(1.28, Two(-.09, (.7, -.8, 0))), K(1.46, LAZY)],
                feet=dict(l=[(.06, .22, Leg(.15, .17, 0, 0, -.12), 0, .02), (.30, .46, Leg(.055, .04, 0, 48, 0), 0, .03), (.62, .76, Leg(.085, -.23, 8, 62, 0), 0, .012), (1.17, 1.42, REST.l, 0, .025)], r=[(.28, .48, Leg(.105, -.34, 8, 72, 0, .13), 0, .02), (.58, .75, Leg(.22, .45, 20, 0, .2), 0, .04), (1.40, 1.62, REST.r, 0, .03)]), lag=(.015, .03))


# 觉醒：抱着勺子跪下去缩成一团，脸贴着勺柄像要睡着了；抖着抖着憋不住，整个人蹦起来炸开，扎着大步落地，勺头到左手指尖拉成一条斜线；勺子从外面绕一圈落回来。
@act("ds_burst", [.98], face=((0, "sleepy"), (.24, "asleep"), (.88, "angry"), (1.72, "sleepy")))
def burst(b):
    curl = REST.but(hips=(0, -.61, -.13), pelvis=(26, 6, 0), spine=(56, 8, 5), head=(36, -6, 16)); tight = curl.add(hips=(0, -.015, -.01), spine=(5, 0, 0), head=(4, 0, 1)); spring = REST.but(hips=(0, -.28, -.02), pelvis=(24, 2, -2), spine=(22, -2, -4), head=(14, 0, 8))
    fly = REST.but(hips=(-.01, .08, .03), pelvis=(15, -4, -4), spine=(-20, -14, -12), head=(-5, 4, 6)); land = REST.but(hips=(.07, -.27, .03), pelvis=(20, 2, -2), spine=(2, -12, -10), head=(3, 4, 6)); open_ = land.but(hips=(.07, -.23, .03), pelvis=(18, 2, -2), spine=(-9, -12, -12), head=(-4, 4, 6))
    hug = G((.075, -.15, .215), (.28, .95, .03), (-.7, -.2, .6), (.15, -1, .3)); high = G((.42, .33, .02), (.70, .71, -.05), (0, 0, 1), (.7, -1, -.2), firm=1); both = Two(.09, (.15, -1, .3))
    fling = Arm("air", (.40, -.20, -.09), (.3, -.1, -1), (.82, -.55, -.1), (.05, .1, 1), OPEN)
    sag = REST.but(hips=(0, -.22, .0), pelvis=(26, 12, 0), spine=(26, 14, 3), head=(18, -2, 10))
    return play(2.2, [K(.17, sag, "io", True), K(.38, curl), K(.84, tight), K(.91, spring, "io", True), K(.99, fly), K(1.18, land), K(1.36, open_), K(1.56, open_.add(hips=(0, -.012, 0), spine=(2, 0, 1), head=(2, 0, 0))), K(1.98, HEAVY)],
                [K(.16, G((.46, -.28, .10), (.79, .13, -.58), (.6, .2, .4), (.3, -1, .5)), "io", True), K(.24, G((.26, -.27, .30), (.36, .91, .11), (.2, .4, .8), (.3, -1, .5)), "io", True), K(.36, hug), K(.85, hug), K(.92, G((.22, .06, .30), (.42, .90, .12), (0, -.2, 1), (.7, -1, 0)), "io", True), K(1.00, high), K(1.18, high.but(at=(.43, .20, .04), to=(.86, .50, 0))), K(1.36, high), K(1.58, high.but(to=(.64, .77, 0))),
                 K(1.80, G((.52, -.09, .36), (.79, .57, .40), (0, -.2, 1), (.5, -.3, .9)), "io", True), K(2.03, LOW)],
                [K(.34, both), K(.85, both), K(.92, Arm("air", (.27, -.14, .20), (.6, -.8, -.3), (.62, .10, .78), (-.55, .20, .75), SOFT), "io", True), K(1.00, fling.move(y=.05, z=-.02)), K(1.18, fling.move(y=.02)), K(1.56, fling.move(y=-.01)), K(1.90, LAZY)],
                feet=dict(r=[(.02, .20, Leg(.080, -.37, 4, 84, -.03), 0, .02), (.85, .98, Leg(.27, .05, 22, 12, .1, .08), 0, 0), (1.00, 1.15, Leg(.36, -.14, 34, 0, .25), 0, 0), (1.78, 1.96, REST.r, 0, .02)], l=[(.12, .30, Leg(.075, -.32, 0, 80, -.03), 0, .02), (.87, .99, Leg(.20, -.18, 8, 56, 0, .20), 0, 0), (1.00, 1.17, Leg(.30, .13, 18, 0, .2), 0, 0), (1.62, 1.80, REST.l, 0, .01)]),
                layers=[shake(.42, .88, 11, spine=(1.4, 0, 1.2), head=(1.2, 1.4, 0), hips=(.003, 0, 0))])


# 召浪：左掌往前瞄着，坐到后腿上，勺子拖到身后最低处；整个人扑出去，勺子贴着地兜过来，左掌跟着一起往前推；浪起来了，两只手把它往上托；勺子搭过右肩往身后坠，把人拽得仰一下。
@act("ds_wave", [.50], face=((0, "sleepy"), (.14, "angry"), (.80, "smug"), (1.28, "sleepy")))
def surge(b):
    scoop = REST.but(hips=(.05, -.32, -.15), pelvis=(40, 28, 0), spine=(31, 70, 10), head=(6, 2, -3)); mid = REST.but(hips=(.01, -.285, -.02), pelvis=(54, 14, 0), spine=(41, 22, 3), head=(10, 4, 0))
    push = REST.but(hips=(-.02, -.27, .13), pelvis=(34, 10, 0), spine=(20, 32, -3), head=(8, 0, 4)); heave = REST.but(hips=(-.03, -.10, .10), pelvis=(14, -10, -4), spine=(-17, -16, -10), head=(-7, 6, 8))
    low = G((.30, -.42, -.13), (.62, -.60, -.50), (.3, -1, -.2), (.2, -.2, 1)); out = G((.29, -.22, .33), (.55, -.36, .75), (0, 1, .3), (-.4, -1, 0)); high = G((.31, .36, .12), (.34, .92, .12), (0, -.3, 1), (.7, -1, .1), firm=.5)
    aim = Arm("air", (.22, .03, .42), (1, -.5, 0), (.05, .88, .45), (.05, -.42, .90), OPEN); palm = Arm("air", (.15, .00, .58), (.6, -1, 0), (.10, .95, .25), (.10, -.22, .97), OPEN); lift = Arm("air", (.40, .02, .17), (.6, -1, 0), (.60, .62, .40), (-.25, .55, .80), OPEN)
    return play(1.7, [K(.25, scoop), K(.33, scoop.add(hips=(.004, -.008, -.006), spine=(2, 2, 0))), K(.42, mid, "io", True), K(.50, push), K(.62, push.add(hips=(0, -.010, .015), spine=(3, -2, 0))), K(.90, heave), K(1.08, heave.add(hips=(0, .006, -.004), spine=(-3, 0, -1), head=(-1, 0, 1))), K(1.32, HEAVY.add(hips=(.014, .014, -.012), pelvis=(8, 0, 0), spine=(-13, 10, 6), head=(-9, -4, 3))), K(1.50, HEAVY)],
                [K(.26, low), K(.34, low.but(at=(.30, -.42, -.16), to=(.60, -.57, -.55))), K(.43, G((.26, -.425, .12), (.30, -.90, .30), (0, -.3, 1), (-.4, -1, 0)), "io", True), K(.51, out, "io", True), K(.62, out.but(at=(.29, -.19, .34), to=(.68, -.06, .72))), K(.92, high), K(1.09, high.but(at=(.32, .355, .11), to=(.40, .90, .10))),
                 K(1.22, G((.38, .20, .06), (.36, .74, -.57), (.2, 0, 1), (.8, -1, 0)), "io", True), K(1.33, G((.46, .02, .04), (.60, .22, -.77), (.4, -.1, .9), (.6, -.3, .8)), "io", True), K(1.44, G((.44, -.14, .03), (.80, -.30, -.52), (.4, -.3, .9), (.7, .2, .7)), "io", True), K(1.56, LOW)],
                [K(.11, Arm("air", (.10, -.03, .30), (.6, -1, -.1), (-.3, .90, .35), (-1, -.25, -.05), SOFT), "io", True), K(.24, aim), K(.33, aim.move(y=.01)), K(.40, Arm("air", (.22, -.06, .30), (.6, -1, -.1), (.10, .95, .25), (.10, -.22, .97), OPEN), "io", True), K(.50, palm), K(.62, palm.move(y=.01, z=.01)), K(.92, lift), K(1.09, lift.move(x=.01)), K(1.40, LAZY)],
                feet=dict(r=[(.03, .20, Leg(.235, -.36, 40, 0, .15), 0, .022), (.38, .52, Leg(.24, -.40, 32, 52, .05), 0, 0), (.67, .86, Leg(.23, -.27, 32, 40, .05), 0, .02), (1.28, 1.46, REST.r, 0, .02)], l=[(.08, .24, Leg(.185, .27, 4, 0, -.12), 0, .015), (.36, .49, Leg(.21, .34, 12, 0, .15), 0, .015), (1.12, 1.32, REST.l, 0, .028)]))
