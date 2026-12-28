"""时间轴：关键姿势 → 每一帧。一段动作写成一个函数，挂上 @move 就登记了。

    @move("Giggle", act="giggle", who="claude")                       # act 一次性；pose 一直待着；都不写就是站、走这类按名字找的
    def giggle(b):                                                    # b 是底子（k/base.py）：b.stand b.sit b.hang …
        s = b.stand
        up = s.but(spine=(4, 0, -2), head=(9, 5, 4), R=Arm("head", …))
        return Keys(K(0, s), K(.35, up, "out"), K(1.2, up.add(head=(3, 0, 0))), K(1.7, s))

K(秒, 姿势, 曲线)：从上一个关键姿势到这个姿势怎么走。曲线 io 慢快慢（默认）、out 快起慢停、in 慢起快停、snap 一下到位再微微回、over 冲过一点再回来、lin 匀速；
go=True 是路过，不停，曲线从中间圆着过去（挥手、转圈这种连着的）；它后面那个用默认的 io，接 out、over 会在路过那一下突然加速。
"""
import math
from dataclasses import dataclass, field
from .skel import *
from .base import Base

FPS = 30
MOVES = {}
EASE = {
    "io": lambda u: u * u * (3 - 2 * u), "lin": lambda u: u, "out": lambda u: 1 - (1 - u) ** 3, "in": lambda u: u ** 3,
    "io5": lambda u: u ** 3 * (u * (6 * u - 15) + 10),
    "over": lambda u: 1 + 2.2 * (u - 1) ** 3 + 1.2 * (u - 1) ** 2,
    "snap": lambda u: 1 - math.exp(-7.5 * u) * math.cos(7 * u) * (1 - u) ** .5 if u < 1 else 1,
}


@dataclass
class K:
    t: float; pose: Pose; ease: str = "io"; go: bool = False


@dataclass
class Clip:
    keys: list = None; fn: object = None; length: float = 0; loop: bool = False; layers: tuple = (); lag: dict = None


# 各部分比胯晚多少秒动：脊柱、头、手、手指。一起动、一起停是木偶；错开一点点才像活人。手要准准地搭到东西上、或者动作很快时调小。
LAG = dict(spine=.03, head=.05, arms=.05, grips=.09)

def Keys(*keys, layers=(), lag=None): return Clip(keys=list(keys), length=keys[-1].t, layers=tuple(layers), lag=LAG if lag is None else {**LAG, **lag} if lag else {})
def Loop(length, what, *layers, lag=None):
    """循环。what 是一副姿势（只靠 layers 动），或者一串 K（最后自动回到第一个，时间就是 length）。"""
    keys = [K(0, what)] if isinstance(what, Pose) else list(what)
    return Clip(keys=keys + [K(length, keys[0].pose, go=keys[0].go)], length=length, loop=True, layers=layers, lag=LAG if lag is None else {**LAG, **lag} if lag else {})
def Cycle(length, fn, *layers): return Clip(fn=fn, length=length, loop=True, layers=layers, lag={})     # fn(0–1) → Pose，走路用


# ---------------------------------------------------------------- 叠加层：f(秒, 全长) → Pose.add 的参数。循环里每样都转整数圈，接得上
def wave(t, T, times, phase=0): return math.sin((t / T * times + phase) * 2 * math.pi)
def alive(much=1, breath=3.7):
    """活着的动静：呼吸，重心慢慢晃，头不是钉住的。站着坐着的循环都要叠一层。"""
    def f(t, T):
        n = max(1, round(T / breath)); b = wave(t, T, n)
        return dict(spine=tuple(much * v for v in (-b * .8, wave(t, T, 1, .15) * .8, wave(t, T, 1, .42) * .5)), hips=(wave(t, T, 1, .40) * .005 * much, 0, wave(t, T, 2, .72) * .002 * much),
                    pelvis=(0, wave(t, T, 1, .55) * .7 * much, wave(t, T, 1, .40) * .5 * much),
                    head=tuple(much * v for v in (wave(t, T, 2, .2) * .8 + wave(t, T, n, .55) * .4, wave(t, T, 1, .66) * 2 + wave(t, T, 3, .1) * .6, wave(t, T, 1, .9) * .9)), shrug=b * .9 * much)
    return f
def rock(times, phase=0, **amount):
    """按正弦来回：rock(2, head=(3, 0, 0)) 一圈里点两下头。"""
    return lambda t, T: {n: tuple(v * wave(t, T, times, phase) for v in a) if isinstance(a, (tuple, list)) else a * wave(t, T, times, phase) for n, a in amount.items()}
def pulse(at, width, **amount):
    """在 at 秒鼓一下再回去（敲一下、拍一下、咽一口）。at 可以是一串时刻。"""
    ats = at if isinstance(at, (tuple, list)) else (at,)
    def f(t, T):
        k = sum(math.exp(-((t - a) / (width / 2.5)) ** 2) for a in ats)
        return {n: tuple(v * k for v in a) if isinstance(a, (tuple, list)) else a * k for n, a in amount.items()}
    return f
def shake(from_, to, hz=9, **amount):
    """这一段里发抖（生气、冷、憋笑），两头慢慢收。"""
    def f(t, T):
        k = max(0, min(1, (t - from_) / .15, (to - t) / .15)) * math.sin(t * hz * 2 * math.pi)
        return {n: tuple(v * k for v in a) if isinstance(a, (tuple, list)) else a * k for n, a in amount.items()}
    return f


# ---------------------------------------------------------------- 登记
def move(name, *, sex="f", who=None, on=(), pose="", act="", held=(), **more):
    """name 动作名（存成 <name>.anim，男生那份自动加 M；各人自己的一套写 Stand_claude 这样）。
    sex "f"、"m" 或 "fm"（两份）。who 预览用谁，两份各用一个人写 ("女生", "男生")。on 预览里摆什么："chair" "desk" "bed" "mat" "stool" "step" "counter" "rail" "sill" "wall" "board" "wheel"（车里的方向盘）。
    pose / act：剧本里叫它的名字，几个名字用空格隔开。held：手里拿的，Held(...) 的列表。
    face：表情，一个名字；中途要换的写成 ((0, "sleepy"), (1.8, "surprised"))。
    其余是交给游戏的说明，写在 README 的「登记时能写什么」：seat lie desk free beat walks arm wall drop rest say talk upper head both rate hit lent，in_ out_ 是淡入淡出秒数。
    pocket "L"、"R"、"LR"：插在兜里的手，量毛病时不管它陷在身子里；只给这边用，不写进登记表。"""
    def deco(fn):
        for s in sex:
            full = name + ("M" if s == "m" else "")
            assert full not in MOVES, f"{full} 写了两遍"
            MOVES[full] = dict(name=full, base=name, sex=s, fn=fn, who=(who[s == "m"] if isinstance(who, tuple) else who) or ("player_male" if s == "m" else "claude"), on=on, pose=pose.split(), act=act.split(), held=list(held), more=more, group=fn.__module__.split(".")[-1])
        return fn
    return deco


@dataclass
class Held:
    """手里的东西。id 是道具目录里的名字，"phone" 是各人自己的手机；hand "R" "L"；at（米）、turn（度，俯转歪的 Euler）在掌心的坐标里：y 沿手指往外，z 从掌心出去，x 右手朝小指、左手朝拇指。
    hand="chest"、"hips" 是挂在身上（吉他、背包）：从上胸骨、胯骨的关节量，x 朝她的右手边、y 朝上、z 朝前，跟着身子转。
    hand="desk" 是摆在面前桌上、台面上：y 从桌面量，x 右、z 前从人脚下（坐着是座位中心）量；换了坐法、被人搭话也不收，人离开才收。
    挂在身上的按身材放大缩小，手里的、桌上的不变。
    when=(从, 到)：一次性动作里只在这几秒拿着（掏出来、放下、递出去），不写就是从头到尾。boy：男生手大，at 另有一份；游戏里按每个人手的大小在两份中间取。
    目录里写了拿法的用 Take（parts.py），别抄数。bone 由 Take 填，见 save.py 的 SLIP。"""
    id: str; hand: str = "R"; at: tuple = (0, 0, 0); turn: tuple = (0, 0, 0); scale: float = 1; when: tuple = (); boy: tuple = (); bone: bool = False
    def spot(self, sex, grasp=None):
        """挂在哪儿。grasp 是手有多大（0 女生、1 男生，同 PersonModel.cs 的 Grasp），不给就按男女。"""
        if not self.boy: return self.at
        g = (sex == "m") if grasp is None else grasp; return tuple(a + (b - a) * g for a, b in zip(self.at, self.boy))


def face_at(m, t):
    """第 t 秒脸上是什么表情。"""
    f = m["more"].get("face", ""); return f if isinstance(f, str) else [n for s, n in f if s <= t + 1e-6][-1]


# ---------------------------------------------------------------- 算出每一帧
def _weights(keys, t, loop):
    T = keys[-1].t
    t = t % T if loop else min(max(t, 0), T)
    i = 0
    while i < len(keys) - 2 and t >= keys[i + 1].t: i += 1
    a, b = keys[i], keys[i + 1]; h = b.t - a.t; u = (t - a.t) / h if h > 1e-6 else 1
    if not a.go and not b.go: w = EASE[b.ease](u); return [(a.pose, 1 - w), (b.pose, w)]
    if b.ease != "io": u = EASE[b.ease](u)
    out = [[a.pose, 2 * u ** 3 - 3 * u ** 2 + 1], [b.pose, -2 * u ** 3 + 3 * u ** 2]]
    def slope(k, w):                                   # 路过的关键姿势：斜率取前后两个的连线
        n = len(keys)
        if loop: p, q = (keys[k - 1], keys[k + 1]) if 0 < k < n - 1 else (keys[n - 2], keys[1]); gap = (q.t - p.t) if 0 < k < n - 1 else (keys[1].t + T - keys[n - 2].t)
        elif 0 < k < n - 1: p, q = keys[k - 1], keys[k + 1]; gap = q.t - p.t
        else: return
        out.append([q.pose, w * h / gap]); out.append([p.pose, -w * h / gap])
    if a.go: slope(i, u ** 3 - 2 * u ** 2 + u)
    if b.go: slope(i + 1, u ** 3 - u ** 2)
    return out

def frames(m, body, want=None):
    """m 是 MOVES 里的一条。返回 dict：turns [{骨头: 四元数}]、hips（离 T 姿，按 0.905 的身材）、at [{骨头: 位置}]、fingers（14 个数）、times。
    want(总帧数, 全长, 循环吗) 返回要哪几帧，别的不算，空着；不给就全算。"""
    c = m["fn"](Base(m["sex"])); n = max(2, round(c.length * FPS) + 1); lag = c.lag or {}
    out = dict(turns=[], hips=[], at=[], fingers=[], times=[], loop=c.loop, length=c.length)
    need = None if want is None else set(want(n, c.length, c.loop))
    for k in range(n):
        t = c.length * k / (n - 1)
        if need is not None and k not in need:
            for v in ("turns", "hips", "at", "fingers"): out[v].append(None)
            out["times"].append(t); continue
        def parts(late=0):
            ps = [(c.fn((t / c.length) % 1.0), 1.0)] if c.fn else _weights(c.keys, t - late, c.loop)
            for f in c.layers:
                d = f((t - late) % c.length if c.loop else max(0, t - late), c.length); ps = [(p.add(**d), w) for p, w in ps]
            return ps
        base = parts()
        if c.fn or not lag: T, hips, fingers = body.solve(base)
        else: T, hips, fingers = body.solve(base, spine=parts(lag["spine"]), head=parts(lag["head"]), arms=parts(lag["arms"]), grips=(parts(lag["grips"]),) * 2)
        out["turns"].append(T); out["hips"].append((hips - body.rest["Hips"]) / body.size); out["at"].append(body.at); out["fingers"].append(np.concatenate(fingers)); out["times"].append(t)
    return out
