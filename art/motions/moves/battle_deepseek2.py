"""DeepSeek 战斗服：不出招的那几下——想、吃、中招、挡、倒下、爬起来、赢（出招在 battle_deepseek.py）。武器是一把跟她半个人一样长的饭勺。

勺子比手重要，所以先定勺子在哪、朝哪，再倒推两只手：身子、勺子、左手、脚各有各的时间轴，逐帧算好交给 Keys。
"""
from dataclasses import dataclass, replace
from k import *
from k import see
from k.clip import _weights
from k.skel import V, X, Y, Z, ONE, unit, flat, turn, inv, mul, look, blend, about, angles, apart

WHO = "deepseek_battle"
TILT = 20                                                  # 柄在拳头里斜着：勺头往指尖那边倒几度
AT = (0, -.026, .016)                                      # 柄往掌根收、离开掌心一点，才是攥在拳头里
SPOON = Held("ladle_steel", "R", AT, (90 - TILT, -90, 0))
GRASP = Grip(.60, .62, .66, .70, .45, .75)


@dataclass
class G:
    """右手握住的勺子。at 握把中心，to 勺头朝哪，fingers 手指那一面朝哪（小臂大致的方向），elbow 肘尖；都在 on 里量：chest 两肩中间，hips 胯，root 地面。firm：fingers 有多要紧，0 就让手自己找舒服的握法。"""
    at: tuple; to: tuple; fingers: tuple = (0, .3, 1); elbow: tuple = (.7, -1, -.2); on: str = "chest"; shrug: float = 0; firm: float = 0
    def but(self, **k): return replace(self, **k)

@dataclass
class Two:
    """左手也握在柄上，离右手 s 米（正的在勺头那边）；up：拇指朝柄尾，勺子杵在地上的时候用。"""
    s: float; elbow: tuple = (.8, -1, 0); shrug: float = 0; up: bool = False


_body = None
def _who():
    global _body
    if _body is None: _body = see.body(WHO)
    return _body

def _fist(to, f):
    """勺子朝 to、手指朝 f 时，手的坐标（y 手指，z 掌心）。"""
    to = unit(to); f = unit(flat(f, to)); a = math.radians(TILT); y = f * math.cos(a) + to * math.sin(a); return look(np.cross(f, to), y)

def _reach(B, side, At, wrist):
    """够不着就软软地收住，胳膊不绷成一根棍。"""
    a, b, c = (B.rest[side + n] for n in ("UpperArm", "LowerArm", "Hand")); full = np.linalg.norm(b - a) + np.linalg.norm(c - b); v = wrist - At[side + "UpperArm"]; d = np.linalg.norm(v); k = .92 * full
    return wrist if d < k else At[side + "UpperArm"] + v / d * (k + .065 * full * math.tanh((d - k) / (.065 * full)))

def _tilt(q):
    """四元数换成姿势里写的（俯，转，歪）。"""
    f, r, u = turn(q, Z), turn(q, X), turn(q, Y); return math.degrees(math.asin(max(-1, min(1, -f[1])))), math.degrees(math.atan2(f[0], f[2])), -math.degrees(math.atan2(r[1], u[1]))

def _flat(p):
    """这里的 whole 只管两条腿倒着量，胯、腰、头照旧对着地；换成骨架解算要的写法（全都在 whole 里量）。"""
    W = inv(angles(p.whole)); r = lambda a: _tilt(mul(W, angles(a))); return p.but(hips=(0, 0, 0), at=p.hips, pelvis=r(p.pelvis), spine=r(p.spine), head=r(p.head)) if any(p.whole) else p

def _step(a, b, e):
    aim = lambda l: unit(V(*(l.aim or (l.knee, 0, 1)))); return Leg(*(getattr(a, f) * (1 - e) + getattr(b, f) * e for f in ("x", "z", "yaw", "heel", "knee", "y")), tuple(aim(a) * (1 - e) + aim(b) * e) if a.aim or b.aim else None)


def bake(T, body, spoon, left, feet, lag=(.03, .05)):
    """body：K(秒, Pose)；spoon：K(秒, G)；left：K(秒, Arm 或 Two)；feet：{"l": [(起, 落, Leg, 抬多高)], "r": …}；lag：腰、头比胯晚几秒。
    坐在地上、躺着的那几副写 whole：两条腿绕着胯倒过去量，脚跟着 Pose 走，不看 feet。"""
    B = _who(); S = B.size; C = B.rest["Hips"]; n = round(T * FPS); out = []; toe = {s: V(0, *B.rest[b + "Toes"][1:]) for s, b in (("l", "Left"), ("r", "Right"))}
    idle = Arm("chest", (.2, -.3, .1), (1, -.5, 0), (0, -1, 0), (-1, 0, 0))                  # 只算身子的时候，两只手先随便放着
    def foot(s, t):
        now, up = getattr(body[0].pose, s), 0
        for a, b, leg, lift in feet[s]:
            if t <= a: break
            u = min(1, (t - a) / (b - a)); now = _step(now, leg, u * u * (3 - 2 * u)); up = lift * math.sin(math.pi * u)
        return now.but(heel=now.heel + 300 * up, y=now.y + up)
    spots = {}
    def spot(p):
        """这副姿势在地面上量：两个膝盖在哪、膝盖到前脚掌、脚的朝向。"""
        if id(p) not in spots: Q, _, _ = B.solve([(_flat(p.but(both=idle)), 1)]); spots[id(p)] = {s: (B.at[b + "LowerLeg"], B.at[b + "Toes"] - B.at[b + "LowerLeg"], Q[b + "Foot"]) for s, b in (("l", "Left"), ("r", "Right"))}
        return spots[id(p)]
    def lying(s, ps, R, at, pelvis):
        """腿横在地上的时候：脚和膝盖都在地面坐标里混，混好再换回 whole 的坐标，脚趾、膝盖就不会半路翻个身。膝盖离地多高照混出来的走，大腿够多长伸多远；小腿绕着膝盖甩，甩得越开脚抬得越高，不贴着地刮。"""
        k, b = (-1, "Left") if s == "l" else (1, "Right"); mix = lambda i: sum(spot(p)[s][i] * w for p, w in ps); back = lambda v: C + turn(inv(R), v - C - at)
        hip = C + at + turn(pelvis, B.rest[b + "UpperLeg"] - C); v = mix(0) - hip; thigh = np.linalg.norm(B.rest[b + "LowerLeg"] - B.rest[b + "UpperLeg"]); knee = hip + unit(v * (1, 0, 1)) * math.sqrt(max(0, thigh ** 2 - v[1] ** 2)) + Y * v[1]
        shin = mix(1); near = np.linalg.norm(shin); far = sum(np.linalg.norm(spot(p)[s][1]) * w for p, w in ps); ball = (back(knee + shin / near * far + Y * (far - near) * .35) - toe[s]) / S; aim = back(knee) - back(hip)
        q = mul(inv(R), blend([(spot(p)[s][2], w) for p, w in ps])); r = turn(q, X); a = math.degrees(math.atan2(-r[2], r[0])); q = mul(about(-a, Y), q)
        return Leg(k * ball[0], ball[2], k * a, math.degrees(math.atan2(-turn(q, Z)[1], turn(q, Y)[1])), 0, ball[1], (k * aim[0], aim[1], aim[2]))
    # 第一遍：身子、脚、勺子的位置和朝向；手绕着柄怎么握先不定
    rows = []; reach = V(0, .085 + AT[1], .012 + AT[2]); axis = V(-math.cos(math.radians(TILT)), math.sin(math.radians(TILT)), 0)
    for i in range(n + 1):
        t = T * i / n; ps = _weights(body, t, False); mix = lambda name, late=0: blend([(angles(getattr(p, name)), w) for p, w in _weights(body, max(0, t - late), False)])
        R = mix("whole"); at = sum(V(*p.hips) * w for p, w in ps) * S; down = apart(R, ONE) > .05; low = mix("pelvis"); P = Pose(tuple(at / S), _tilt(low), _tilt(mix("spine", lag[0])), _tilt(mix("head", lag[1])))
        for s in "lr": setattr(P, s, lying(s, ps, R, at, low) if down else foot(s, t))
        if down: P = _flat(P.but(whole=_tilt(R)))
        W, lean = P.whole, P.at; P.whole = P.at = (0, 0, 0); P.L = P.R = idle; Q, _, _ = B.solve([(P, 1)]); At = B.at; P.whole, P.at = W, lean
        frame = lambda on, arm, Q=Q, At=At, g=(C - turn(inv(R), C + at), inv(R)) if down else None: g if g and on == "root" else B._frame(on, arm, Q, At)
        pos = np.zeros(3); el = np.zeros(3); hs = []; shr = firm = 0
        for g, w in _weights(spoon, t, False):
            o, ax = frame(g.on, "RightUpperArm"); pos += (o + turn(ax, V(*g.at) * S)) * w; el += turn(ax, unit(V(*g.elbow))) * w; hs.append((_fist(turn(ax, V(*g.to)), turn(ax, V(*g.fingers))), w)); shr += g.shrug * w; firm += g.firm * w
        rows.append((t, frame, P, Q, At, pos, el, blend(hs), shr, firm))
    def right(row, roll):
        t, _, P, Q, At, pos, el, H, shr, _ = row; H = mul(about(roll, turn(H, axis)), H); wrist = _reach(B, "Right", At, pos - turn(H, reach))
        return Arm("root", tuple(wrist / S), tuple(el), tuple(turn(H, Y)), tuple(turn(H, Z)), GRASP, shr), H, wrist
    rolls = _comfy(B, "Right", rows, lambda k, a: right(rows[k], a)[0], lambda k: .25 + 12 * rows[k][9], (0, n))
    # 第二遍：右手定了，勺子就定了；左手跟上去
    flip = lambda v: np.array((-v[0], v[1], v[2])); held = []
    for row, roll in zip(rows, rolls): row[2].R, H, wrist = right(row, roll); held.append((H, wrist + turn(H, reach), turn(H, axis)))
    def left_(k, roll):
        t, frame, P, Q, At = rows[k][:5]; H, real, to = held[k]; pos = np.zeros(3); el = np.zeros(3); hs = []; shr = 0; gr = np.zeros(7); chest = frame("chest", "LeftUpperArm")[1]
        for l, w in _weights(left, t, False):
            if isinstance(l, Two):
                c = real + to * l.s; h = _fist(flip(to) * (-1 if l.up else 1), flip(turn(about(roll, to), turn(H, Y)))); pos += (flip(c) - turn(h, reach)) * w; el += flip(turn(chest, flip(unit(V(*l.elbow))))) * w; gr += GRASP.row() * w
            else:
                o, ax = frame(l.on, "LeftUpperArm"); out_ = lambda v: flip(turn(ax, flip(V(*v)))); pos += flip(o + turn(ax, flip(V(*l.at)) * S)) * w; el += unit(out_(l.elbow)) * w; h = look(out_(l.palm), out_(l.fingers)); gr += l.grip.row() * w
            hs.append((h, w)); shr += l.shrug * w
        h = blend(hs); got = _reach(B, "Left", At, flip(pos)); return Arm("root", tuple(flip(got) / S), tuple(el), tuple(turn(h, Y)), tuple(turn(h, Z)), Grip(*gr), shr)
    both = [sum(w for l, w in _weights(left, r[0], False) if isinstance(l, Two)) for r in rows]
    rolls = _comfy(B, "Left", rows, left_, lambda k: .02, (), both)
    for k, (row, roll) in enumerate(zip(rows, rolls)): row[2].L = left_(k, roll); out.append(K(row[0], row[2], "lin"))
    return Keys(*out, lag=False)

def _wrist(B, side, row, arm):
    T, At = dict(row[3]), dict(row[4]); B._arm(side, [(Pose(L=arm, R=arm), 1)], [(Pose(L=arm, R=arm), 1)], T, At); q = mul(inv(T[side + "LowerArm"]), T[side + "Hand"]); x = X if side == "Right" else -X
    return (math.degrees(2 * math.atan2(q[0], q[3])) + 180) % 360 - 180, math.degrees(math.acos(max(-1, min(1, float(np.dot(turn(q, x), x))))))

def _comfy(B, side, rows, arm, keep, fixed, on=None):
    """手绕着柄转多少最舒服：每帧试一圈，手腕少拧少折，前后帧连得上（动态规划找一条最省的路）。keep 是尽量别偏离原来写的朝向，fixed 这几帧必须照写的，on 是握没握着柄。"""
    N, M = len(rows), 36; deg = np.arange(M) * 10.0; off = np.minimum(deg, 360 - deg); cost = np.zeros((N, M))
    for k in range(N):
        if on and on[k] < .05: continue
        for j in range(M):
            tw, fo = _wrist(B, side, rows[k], arm(k, deg[j])); cost[k, j] = (max(0, abs(tw) - 45) / 35) ** 2 + (max(0, fo - 40) / 25) ** 2
        cost[k] += keep(k) * (off / 60) ** 2
    for k in fixed: cost[k] += np.where(off > 0, 1e4, 0)
    step = (off[(np.arange(M)[:, None] - np.arange(M)[None]) % M] / 16) ** 2; best = cost[0].copy(); back = []
    for k in range(1, N): tot = best[None] + step; j = tot.argmin(1); back.append(j); best = tot[np.arange(M), j] + cost[k]
    path = [int(best.argmin())]
    for j in reversed(back): path.append(int(j[path[-1]]))
    way = np.degrees(np.unwrap(np.radians(deg[path[::-1]]))); soft = way.copy()
    for _ in range(4): soft[1:-1] = soft[1:-1] * .5 + (soft[:-2] + soft[2:]) * .25
    return soft


# ---------------------------------------------------------------- 待机的那副样子，所有招式从这里起、回到这里；和 battle_deepseek.py 里的一样
REST = Pose(hips=(-.034, -.164, -.006), pelvis=(6, 26, -1), spine=(9, 20, -1), head=(5, -2, 10), l=Leg(.235, .15, 8, 0, .04), r=Leg(.262, -.17, 36, 0, .25))
CARRY = G((.305, .81, 0), (.68, -.64, -.36), (.46, -.47, .75), (1, -.5, .2), "root", firm=1)
CHIN = Arm("chest", (.145, .008, .172), (.35, -1, .05), (-.56, .80, .05), (-.36, -.15, -1), Grip(.20, .34, .48, .60, .30, .55, -.3))


def play(T, body, spoon, left, **more):
    """一次性的招：头尾自动接上待机的样子。"""
    ends = lambda track, rest: [K(0, rest), *track, *([K(T, rest)] if track[-1].t < T else [])]
    return bake(T, ends(body, REST), ends(spoon, CARRY), ends(left, CHIN), **more)

act = lambda name, hit=(), also=(), **k: move(name + "_deepseek", act=name, who=WHO, held=[SPOON, *also], upper=False, **{"in_": .08, "out_": .15, **k}, **({"hit": list(hit)} if hit else {}))

# 勺子拖在右后方，要竖起来得从脚前往左一抄、再从身前往上抬，直接从右边抬手腕会拧过头；放下来反着走
SCOOP = (G((.28, .09, .20), (.10, -.99, 0), (.15, 0, .98), (.84, .54, .07), "hips"), G((.23, .14, .30), (-.45, -.82, .34), (.20, .28, .94), (.94, .25, -.22), "hips"),
         G((.18, .16, .34), (-.89, -.16, .42), (.42, -.05, .90), (.90, -.18, -.39), "hips"), G((.16, .17, .33), (-.40, .52, .76), (.04, -.16, .98), (.90, -.29, -.33), "hips"))

def sweep(a, b, *way):
    """a 秒到 b 秒之间把勺子从 way 头一副抡到最后一副，中间的都路过；按转过的角度分时间，头尾慢一点。"""
    gap = [max(20, math.degrees(math.acos(max(-1, min(1, float(np.dot(unit(V(*x.to)), unit(V(*y.to))))))))) for x, y in zip(way, way[1:])]; gap[0] *= 1.3; gap[-1] *= 1.3
    return [K(a + (b - a) * u, g, "io", g is not way[-1]) for u, g in zip(np.cumsum(gap) / sum(gap), way[1:])]


# 深度思考：抱着勺子站着就睡着了，重量全压在左腿上，人像鼻涕泡一样一鼓一瘪、越晃越歪；泡泡一破，忽然睁眼站定，勺子往下一顿。
@act("ds_think", [1.80], face=((0, "asleep"), (1.80, "focus")))
def think(b):
    nap = Pose(hips=(-.006, -.050, 0), pelvis=(6, -3, 1), spine=(9, 2, 2), head=(9, -2, 13), l=Leg(.066, .025, -9, 0, -.16), r=Leg(.040, -.092, -18, 45, -.45)); wake = Pose(hips=(-.004, -.120, 0), pelvis=(6, 20, 0), spine=(-1, 13, -1), head=(4, -2, 9), l=REST.l, r=REST.r)
    swell = nap.but(hips=(-.022, -.026, -.010), pelvis=(3, -3, -3), spine=(1, 1, -7), head=(0, -3, 3)); sink = nap.but(hips=(.024, -.064, .008), pelvis=(7, -3, 4), spine=(13, 3, 9), head=(16, 0, 23))
    hold = G((-.055, -.135, .205), (.52, .76, -.41), (-1, 0, .6), (.75, -.8, -.7)); up = G((.222, -.212, .176), (.18, 1, .07), (.36, -.01, .93), (.48, -1, -.69), firm=1); way = G((.15, -.18, .27), (.10, 1, .08), (-.40, 0, .90), (.60, -.9, -.70))
    hug = Arm("chest", (-.073, -.112, .156), (.8, -1, .25), (-.80, .22, -.55), (.10, -.10, -1), Grip(.50, .54, .58, .64, .3, .3)); thud = lambda y: up.but(at=(.222, -.212 + y, .176))
    return play(2.58, [K(.46, nap), K(.80, swell), K(1.14, sink), K(1.44, swell.add(hips=(-.006, .010, -.004), spine=(-2, 0, -2), head=(-3, 0, -2))), K(1.66, sink.add(hips=(.006, -.012, .004), spine=(4, 0, 3), head=(6, 0, 3))),
                       K(1.80, wake, "out"), K(1.87, wake.add(hips=(0, -.030, 0), spine=(3, 0, 0), head=(5, 0, 1))), K(1.98, wake.add(hips=(0, .004, 0), head=(-2, 0, -1))), K(2.20, wake.add(hips=(0, -.004, 0)))],
                [*sweep(0, .50, CARRY, *SCOOP, way, hold), K(1.64, hold), K(1.80, up), K(1.87, thud(-.040)), K(1.97, thud(.010)), K(2.06, up), K(2.20, up), *sweep(2.20, 2.58, up, *SCOOP[::-1], CARRY)],
                [K(.10, CHIN), K(.48, hug), K(1.64, hug), K(1.80, CHIN)],
                feet=dict(r=[(.04, .26, nap.r, .025), (1.66, 1.81, REST.r, .04)], l=[(.20, .42, nap.l, .04), (1.68, 1.79, REST.l, .05)]), lag=(.02, .02))


# 吃一口：把勺子从下面一抄端到胸前，左手捏一口塞进嘴里，扶着脸蛋嚼，美得扭来扭去。
@act("ds_eat", [.62], also=[Held("rice_bite", "L", (.0253, -.0085, .0454), (-44.1, 118.3, 160.3), 1, (.40, .72))], face=((0, "smile"), (.24, "excited"), (.67, "happy"), (.84, "relief")))
def eat(b):
    dish = Pose(hips=(.004, -.044, .006), pelvis=(6, -2, 0), spine=(9, -10, 0), head=(16, -16, -6), l=Leg(.064, .030, -14, 0, -.30), r=Leg(.066, -.030, -12, 10, -.34)); bite = dish.but(hips=(.002, -.026, 0), pelvis=(4, 0, 0), spine=(1, -4, 0), head=(-4, -4, -5))
    full = dish.but(hips=(-.026, -.030, .004), pelvis=(4, 2, -4), spine=(-1, 3, 2), head=(2, 2, -12), r=Leg(.040, -.092, -18, 40, -.25)); sway = full.but(hips=(.016, -.044, .002), pelvis=(4, 0, 3), spine=(1, -1, -2), head=(4, 0, -2), l=replace(dish.l, heel=26), r=replace(full.r, heel=12))
    level = G((.262, -.255, .105), (-.852, .40, .32), (.01, -.72, .69), (.62, -.7, -.33), firm=1); low = level.but(at=(.262, -.290, .115), to=(-.80, .46, .36))
    front = G((.24, -.22, .16), (-.36, .62, .70), (.04, -.16, .98), (.60, -.8, -.5)); high = G((.200, -.205, .170), (.14, .97, -.16), (.19, -.13, .97), (.48, -1, -.69))
    pick = Arm("chest", (.196, .016, .220), (.8, -1, -.3), (-.62, -.58, .53), (-.45, -.55, -.70), Grip(.34, .38, .46, .54, .42, .9)); pop = Arm("head", (.036, -.042, .201), (.6, -1, .1), (-.42, .86, -.28), (-.40, -.40, -.82), PINCH); cheek = Arm("head", (.108, -.092, .100), (.15, -1, .80), (-.24, .95, -.05), (-.92, -.20, -.30), Grip(.10, .13, .17, .22, .1, .2), 0)
    return play(1.7, [K(.30, dish), K(.44, dish.add(hips=(0, -.006, 0), spine=(2, 0, 0))), K(.62, bite, "out"), K(.72, bite.add(head=(2, 0, 0))), K(.92, full), K(1.11, sway), K(1.30, full.add(hips=(.004, .004, 0), head=(-2, 0, -1)))],
                [*sweep(0, .37, CARRY, *SCOOP[:2], SCOOP[2].but(at=(.22, .15, .27)), level), K(.48, level), K(.72, low), K(.82, front, "io", True), K(1.00, high), K(1.30, high), *sweep(1.30, 1.7, high, *SCOOP[::-1], CARRY)],
                [K(.29, pick.but(at=(.206, .070, .222), fingers=(-.70, -.20, .68), palm=(-.30, -.78, -.55))), K(.40, pick), K(.62, pop), K(.72, pop), K(.94, cheek), K(1.30, cheek)],
                feet=dict(r=[(.04, .20, dish.r, .04), (.72, .92, full.r, .015), (.94, 1.11, sway.r, 0), (1.13, 1.28, full.r, 0), (1.30, 1.48, REST.r, .03)], l=[(.14, .30, dish.l, .03), (.94, 1.11, sway.l, 0), (1.13, 1.28, dish.l, 0), (1.44, 1.62, REST.l, .04)]))


# 中招：被打得往后一仰，再抱住脑袋缩成一团，脚跟蹭着地往后滑，勺子横在身前；疼过去了再迈回来。
@act("ds_hit", [.06], in_=.04, face="hurt")
def hurt(b):
    jolt = Pose(hips=(-.03, -.10, -.11), pelvis=(4, 18, 0), spine=(-14, 15, 0), head=(-22, 0, 9), l=REST.l, r=REST.r); ball = Pose(hips=(-.040, -.385, -.205), pelvis=(22, 8, 2), spine=(62, 8, 2), head=(34, -4, 10), l=Leg(.070, -.10, -12, -11, -.30), r=Leg(.120, -.32, -4, 34, -.05))
    drag = G((.140, .560, .150), (-.80, -.46, .38), (.50, -.12, .85), (.80, -.6, -.30), "root", 6); back = G((.235, .71, .13), (-.20, -.90, .30), (.38, -.15, .91), (.85, -.6, -.25), "root")      # 放回去的时候勺头从膝盖前面绕
    pate = Arm("head", (.118, .120, .175), (.40, -1, .40), (-.45, .72, -.52), (-.25, -.30, -.92), Grip(.24, .32, .40, .50, .3, .4), 10); lift = Arm("chest", (.130, .080, .210), (.5, -1, .1), (-.80, .60, -.05), (-.35, -.60, -.70), Grip(.25, .32, .38, .46, .3, .4), 6)
    return play(.60, [K(.07, jolt, "out"), K(.21, ball), K(.33, ball.add(hips=(0, -.008, -.012), spine=(2, 0, 0))), K(.56, REST)], [K(.07, CARRY.but(at=(.31, .82, -.12), to=(.62, -.74, -.26)), "io", True), K(.15, G((.24, .66, .06), (-.10, -.98, .15), (.30, -.05, .95), (.9, -.4, -.2), "root"), "io", True), K(.25, drag), K(.34, drag), K(.45, back, "io", True)],
                [K(.11, lift, "io", True), K(.23, pate), K(.29, pate), K(.47, CHIN.but(at=(.13, -.03, .22), elbow=(.5, -1, .3)), "io", True)],
                feet=dict(l=[(.04, .15, ball.l, .03), (.45, .59, REST.l, .02)], r=[(.02, .13, ball.r, .03), (.40, .54, REST.r, .02)]), lag=(.02, .02))


# 挡：勺子往身前一竖，人整个缩到勺子后面，只露一只眼睛；震得往后一缩，再从旁边探头看看走了没有。
@act("ds_guard", [.36], in_=.05, face=((0, "focus"), (.36, "hurt"), (.56, "concerned")))
def guard(b):
    hide = Pose(hips=(-.034, -.270, -.04), pelvis=(16, 22, 0), spine=(30, 22, 0), head=(6, -2, -10), l=Leg(.115, .12, -6, 0, -.28), r=Leg(.108, -.20, -6, 24, -.15))
    shock = hide.but(hips=(-.034, -.300, -.120), pelvis=(20, 18, 0), spine=(36, 16, 0), head=(18, -2, -12)); peek = hide.but(hips=(-.050, -.236, -.03), spine=(18, 10, -7), head=(2, -10, -19))
    wall = G((.196, .705, .205), (-.300, .900, .313), (.2, -.25, .95), (.64, -.95, -.16), "root", 8); pushed = wall.but(at=(.215, .680, .178), to=(-.27, .93, .25), shrug=12); low = G((.200, .775, .222), (-.23, .88, .42), (.35, -.33, .88), (.45, -.55, -.70), "root", 4); two = Two(.20, (.8, -1, 0), 8)
    return play(1.1, [K(.03, REST), K(.28, hide), K(.34, hide), K(.43, shock.add(hips=(0, -.006, -.012), spine=(3, 0, 0), head=(4, 0, 0)), "lin"), K(.54, shock), K(.68, peek), K(.78, peek)],
                [*sweep(0, .31, CARRY, *SCOOP[:3], wall), K(.35, wall), K(.43, pushed, "lin"), K(.54, pushed), K(.68, low), K(.74, low), *sweep(.74, 1.1, low, *SCOOP[::-1], CARRY)], [K(.10, CHIN), K(.29, two), K(.74, two), K(.96, CHIN.move(x=.03, z=.03))],
                feet=dict(l=[(.08, .24, hide.l, .045), (.80, .96, REST.l, .045)], r=[(.01, .15, hide.r, .035), (.87, 1.07, REST.r, .03)]), lag=(.02, .02))


# 倒下和爬起来共用的：横坐在地上，两条小腿并着甩在右边，勺子斜杵在身前、人挂在柄上；勺头往前滑出去；侧躺在地上，枕着左胳膊，头朝左前方
SIT = Pose(whole=(0, -25, -80), hips=(-.015, -.752, -.12), pelvis=(20, -28, -4), spine=(18, -4, 5), head=(20, 2, 12), l=Leg(.033, -.042, 0, 92, 0, .437, (.02, -.32, .95)), r=Leg(-.006, .019, 8, 83, 0, .302, (-.02, -.16, .99)))
LIE = Pose(whole=(10, 28, -87), hips=(-.06, -.752, -.07), pelvis=(10, 28, -87), spine=(26, 40, -88), head=(13, 20, -79), l=Leg(.077, -.20, 0, 100, 0, .13, (-.18, 0, 1)), r=Leg(-.030, -.40, 0, 132, 0, .19, (-.30, .1, 1)))
CANE = G((.303, .470, .110), (-.26, -.79, .56), (.70, .30, .64), (.5, -.5, -1), "root", 8); SLIP = G((.14, .360, .335), (-.40, -.55, .73), (0, -.5, .85), (1, .1, -.5), "root"); FLOOR = G((-.148, .042, .362), (-.552, 0, .837), (.138, -1, .153), (1.024, .9, -.204), "root", firm=1)
REACH = Arm("root", (.677, .05, .382), (-.646, .1, .789), (.70, -.05, .60), (-.135, 1, .04), Grip(.22, .30, .38, .46, .3, .3))

# 撑不住了：踉跄退半步，两膝一软跪下去，再往左一歪坐倒，挂在勺子上晃两下；勺头往前一滑，人跟着侧倒，枕着胳膊不动了。
@act("ds_down", in_=.06, face=((0, "hurt"), (.54, "dizzy"), (1.38, "asleep")))
def down(b):
    reel = REST.add(hips=(.03, .012, -.045), spine=(-12, -3, 0), head=(-8, 0, -2)); buckle = REST.but(hips=(.035, -.225, -.045), pelvis=(4, 14, 1), spine=(-6, 12, 2), head=(-4, 2, 6))
    knees = Pose(hips=(.035, -.50, -.043), pelvis=(10, 2, 2), spine=(2, 8, 2), head=(-2, 2, 8), l=Leg(.035, -.383, 0, 118, -.1, .036), r=Leg(.135, -.37, 6, 118, -.1, .036)); nod = SIT.but(spine=(20, 12, 17), head=(23, 8, 28))
    land = LIE.but(spine=(28, 40, -86), head=(18, 20, -66), l=Leg(.078, -.158, -3, 104, 0, .225, (-.17, .07, .98)), r=Leg(-.015, -.24, -2, 118, 0, .242, (-.21, .22, .95)))
    limp = Arm("root", (.285, .222, .110), (.7, .1, -.7), (.52, -.32, .79), (-.10, -.94, -.32), LOOSE); lap = Arm("root", (.085, .268, .165), (.8, -.6, -.6), (-.62, -.20, .76), (-.10, -1, -.15), Grip(.10, .14, .18, .24, .2, .4))
    return bake(2.1, [K(0, REST), K(.13, reel, "out"), K(.27, buckle, "in"), K(.40, knees, "lin"), K(.60, SIT.add(hips=(0, -.004, 0), spine=(8, 0, 0), head=(10, 0, 0)), "lin"), K(.72, SIT.add(spine=(-3, 0, 0), head=(-5, 0, 0))),
                      K(.90, nod), K(1.08, nod.add(spine=(-3, -5, -9), head=(-5, 0, -14))), K(1.46, land, "in"), K(1.58, land.but(hips=(-.06, -.744, -.07), spine=(26, 40, -86), head=(12, 20, -73), l=LIE.l, r=LIE.r), "out"), K(1.78, LIE), K(2.1, LIE)],
                [K(0, CARRY), K(.12, CARRY.but(at=(.32, .79, -.03))), K(.30, G((.335, .68, .12), (.10, -.95, .30), (.60, .1, .70), (1, .1, -.4), "root"), "io", True), K(.44, CANE), K(1.08, CANE), K(1.28, SLIP, "in"), K(1.38, G((-.03, .185, .400), (-.50, -.27, .82), (.05, -.8, .6), (1, .5, -.4), "root", firm=.5), "lin"), K(1.50, FLOOR, "out"), K(2.1, FLOOR)],
                [K(0, CHIN), K(.06, CHIN), K(.36, Arm("shoulder", (.20, -.26, .08), (.5, -.3, -1), (.35, -.85, .35), (-.75, -.5, -.3), LOOSE), "io", True), K(.62, limp), K(.82, lap), K(1.06, lap),
                 K(1.22, Arm("root", (.30, .36, .26), (.5, -1, .1), (.10, -.15, 1), (-.75, -.65, 0), LOOSE), "io", True), K(1.37, Arm("root", (.53, .20, .34), (.2, -.8, .6), (.62, -.30, .72), (-.75, .35, .55), LOOSE), "io", True), K(1.55, REACH), K(2.1, REACH)],
                feet=dict(l=[(.03, .20, Leg(.09, -.22, 0, 40, -.15, .034), .02), (.17, .40, knees.l, 0)], r=[(.14, .30, Leg(.15, -.24, 14, 45, -.05, .034), .01), (.26, .40, knees.r, 0)]))


# 爬起来：头先抬，撑着坐起来；拽着杵在地上的勺子跪直，右脚往前踩实了，慢吞吞站起来；捂着嘴伸个懒腰，打个大哈欠。
@act("ds_up", in_=.05, face=((0, "asleep"), (.30, "sleepy"), (1.90, "cry"), (2.46, "sleepy")))
def up(b):
    side = Pose(whole=(4, 26, -82), hips=(-.05, -.738, -.09), pelvis=(8, 28, -54), spine=(18, 28, -44), head=(16, 14, -26), l=Leg(.042, -.153, -1, 113, 0, .34, (-.08, .08, 1)), r=Leg(-.006, -.180, -4, 117, 0, .32, (-.15, .2, .97)))
    kneel = Pose(hips=(0, -.545, -.105), pelvis=(8, 2, 0), spine=(24, 18, 6), head=(20, 6, 14), l=Leg(.085, -.43, 0, 140, 0, .036), r=Leg(.100, -.46, 4, 140, 0, .036)); step = kneel.but(hips=(.004, -.45, .035), pelvis=(12, -42, 0), spine=(28, 4, 4), head=(18, 4, 10))
    climb = step.but(hips=(.004, -.32, .010), pelvis=(24, -28, 0), spine=(42, 8, 2), head=(16, 4, 6))
    yawn = Pose(hips=(-.040, -.004, .034), pelvis=(-7, 0, 8), spine=(-17, 4, -12), head=(-20, 4, -18), l=Leg(.050, .030, -8, 0, -.10), r=Leg(.055, -.150, -14, 56, -.35)); rise = yawn.but(hips=(0, -.11, -.02), pelvis=(14, 2, 0), spine=(24, 4, 0), head=(16, 0, 6))
    lean = G((.251, .530, .208), (-.17, -.90, .40), (.60, .30, .70), (1, -.3, -.3), "root", 4); pull = G((.154, .585, .435), (0, -1, 0), (.20, 0, 1), (1, .1, -.2), "root", 4); trail = G((.365, 1.02, .010), (.60, -.72, -.35), (.20, -.52, .83), (.69, .60, .40), "root", 4, firm=1)
    push = Arm("root", (.431, .072, .383), (.22, -.7, -.46), (.26, -.10, .96), (-.86, -.50, .15), LOOSE); prop = Arm("root", (.418, .070, .159), (.68, 0, -.73), (.25, -.10, .96), (-.30, -.95, 0), Grip(.05, .08, .12, .16, .1, .2, .3)); both = Two(-.105, (.7, -1, -.1), 0, True)
    hand = Arm("head", (.071, -.114, .152), (.35, -1, .25), (-.60, .72, -.32), (-.35, -.15, -.92), Grip(.10, .12, .16, .22, .2, .6))
    return bake(2.9, [K(0, LIE), K(.26, LIE.but(spine=(26, 40, -76), head=(14, 24, -58))), K(.48, side, "io", True), K(.64, SIT), K(.92, kneel), K(1.06, step.add(hips=(0, -.006, -.006))), K(1.16, step), K(1.42, climb), K(1.70, rise), K(1.94, yawn.add(hips=(0, -.016, 0), spine=(6, 0, 4), head=(5, 0, 4))), K(2.36, yawn), K(2.9, REST)],
                [K(0, FLOOR), K(.24, FLOOR), K(.46, SLIP, "io", True), K(.66, CANE), K(.90, lean), K(1.24, pull), K(1.52, pull), K(1.72, G((.325, .846, .190), (.20, -.87, -.45), (.33, -.39, .86), (.68, .59, .43), "root"), "io", True), K(1.92, trail), K(2.42, trail), K(2.9, CARRY)],
                [K(0, REACH), K(.10, REACH), K(.29, Arm("root", (.514, .110, .420), (-.35, -.30, .51), (.42, -.05, .90), (-.89, .30, .34), LOOSE), "io", True), K(.42, push, "io", True), K(.52, prop), K(.62, prop), K(.79, Arm("chest", (.10, -.16, .26), (.6, -1, -.6), (-.5, .3, .8), (-.6, -.5, -.6), LOOSE), "io", True), K(.92, both), K(1.52, both), K(1.94, hand), K(2.42, hand), K(2.9, CHIN)],
                # 躺着坐着的时候脚跟着 Pose 走；站起来以后从跪着那副接着挪
                feet=dict(l=[(-.2, -.1, kneel.l, 0), (.94, 1.16, Leg(.085, -.410, 0, 112, 0, .016), 0), (1.08, 1.32, Leg(.085, -.395, 0, 88, -.03, 0), 0), (1.26, 1.46, Leg(.085, -.395, 0, 58, -.05, 0), 0), (1.42, 1.64, yawn.l, .018), (1.92, 2.28, replace(yawn.l, heel=14), 0), (2.36, 2.48, yawn.l, 0), (2.48, 2.68, REST.l, .04)],
                          r=[(-.2, -.1, kneel.r, 0), (.92, 1.16, Leg(.055, .14, -18, 0, -.55), .035), (1.42, 1.62, Leg(.055, .14, -18, 0, -.25), 0), (1.64, 1.82, Leg(.076, -.115, -8, 34, -.08), .025), (1.80, 1.94, yawn.r, 0), (2.42, 2.62, replace(yawn.r, heel=12), 0), (2.66, 2.86, REST.r, .035)]))


# 赢了：勺子从脚前一抄，抡起来往肩上一扛，肩膀压得一沉，叉着腰站住；神气一会儿就困了，拿手背揉眼睛，越揉越慢，揉着揉着就不动了。
@act("ds_win", [.48], face=((0, "focus"), (.48, "smug"), (1.16, "sleepy")))
def win(b):
    dip = REST.add(hips=(.01, -.05, .02), spine=(10, 0, 4), head=(6, 0, 0)); proud = Pose(hips=(-.012, -.036, 0), pelvis=(4, 14, 0), spine=(-4, 16, 0), head=(0, -4, 10), l=Leg(.150, .080, 2, 0, -.02), r=Leg(.175, -.050, 30, 0, .16)); rub = proud.add(hips=(0, -.014, 0), spine=(8, 0, 0), head=(12, 0, -16)); sway = rub.add(spine=(0, 0, -1), head=(-3, 0, -4))
    over = G((.15, -.05, .25), (.08, .98, .18), (-.10, .10, .95), (.90, -.5, -.3)); slung = G((.050, -.050, .205), (.52, .46, -.72), (.20, .84, .50), (.60, -.9, -.60))
    waist = Arm("hips", (.170, .160, -.010), (1, .05, -.55), (-.45, -.15, .88), (-1, -.10, -.35), Grip(.18, .22, .28, .34, .05, -.1), 3); eye = Arm("head", (.094, .052, .182), (.05, -1, .35), (-.53, .65, -.55), (-.45, -.76, -.47), Grip(.62, .68, .74, .80, .5, .6)); off = eye.move(x=.030, y=-.012, z=-.008)
    beat = (1.30, 1.38, 1.47, 1.57, 1.68, 1.80, 1.94)
    return play(2.9, [K(.14, dip, "out"), K(.36, proud.add(hips=(0, .03, .01), spine=(-6, 0, 0), head=(-8, 0, 0))), K(.48, proud.add(hips=(0, -.03, 0), spine=(5, 0, 3), head=(5, 0, 2)), "in"), K(.60, proud), K(.94, proud.add(head=(-1, 0, 0))), *(K(t, (rub, sway)[i % 2]) for i, t in enumerate(beat)), K(2.38, rub.add(hips=(0, -.004, 0)))],
                [*sweep(0, .50, CARRY, *SCOOP, over, slung.but(at=(.050, -.076, .205), shrug=-10)), K(.62, slung), K(2.36, slung), *sweep(2.36, 2.9, slung, over, *SCOOP[::-1], CARRY)],
                [K(.20, CHIN), K(.48, waist), K(.88, waist), K(1.08, Arm("chest", (.16, -.20, .20), (.7, -1, -.4), (-.4, .4, .8), (-.75, -.5, -.2), LOOSE), "io", True), *(K(t, (eye, off)[i % 2]) for i, t in enumerate(beat)), K(2.40, eye)],
                feet=dict(l=[(.24, .44, proud.l, .06), (2.42, 2.62, REST.l, .04)], r=[(.10, .28, proud.r, .03), (2.58, 2.80, REST.r, .04)]))
