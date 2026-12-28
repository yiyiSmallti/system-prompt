"""骨架和解算：一副参数姿势 → 22 根骨头比 T 姿各转了多少。

坐标是 Unity 的：人站在原点朝 +z，x 往右，y 往上，米和度；尺寸按 1.62 米（胯高 0.905）的身材写，
换到别的身材按胯高放大缩小。手脚的 x 是「朝外」，左右两边写法一样。转动写成（俯，转，歪）：低头、往右转、往右倒是正。
"""
import json, math
from copy import copy
from dataclasses import dataclass, field, replace
import numpy as np

HIP = 0.905
BONES = ["Hips", "Spine", "Chest", "UpperChest", "Neck", "Head", "LeftShoulder", "LeftUpperArm", "LeftLowerArm", "LeftHand", "RightShoulder", "RightUpperArm", "RightLowerArm", "RightHand",
         "LeftUpperLeg", "LeftLowerLeg", "LeftFoot", "LeftToes", "RightUpperLeg", "RightLowerLeg", "RightFoot", "RightToes"]
RIG = dict(Hips="Hips", Spine="Spine", Chest="Spine1", UpperChest="Spine2", Neck="Neck", Head="Head",
           **{s + a: s + b for s in ("Left", "Right") for a, b in (("Shoulder", "Shoulder"), ("UpperArm", "Arm"), ("LowerArm", "ForeArm"), ("Hand", "Hand"), ("UpperLeg", "UpLeg"), ("LowerLeg", "Leg"), ("Foot", "Foot"), ("Toes", "ToeBase"))})
UP = {"Spine": "Hips", "Chest": "Spine", "UpperChest": "Chest", "Neck": "UpperChest", "Head": "Neck",
      **{s + a: s + b for s in ("Left", "Right") for a, b in (("UpperArm", "Shoulder"), ("LowerArm", "UpperArm"), ("Hand", "LowerArm"), ("LowerLeg", "UpperLeg"), ("Foot", "LowerLeg"), ("Toes", "Foot"))},
      "LeftShoulder": "UpperChest", "RightShoulder": "UpperChest", "LeftUpperLeg": "Hips", "RightUpperLeg": "Hips"}


def V(x, y, z): return np.array((x, y, z), float)
X, Y, Z = V(1, 0, 0), V(0, 1, 0), V(0, 0, 1)
# 下面这些每帧要算几百次，拆成一个个数算，比 numpy 的叉积快十几倍。
def _n(v): return v.tolist() if isinstance(v, np.ndarray) else v
def cross(a, b):
    ax, ay, az = _n(a); bx, by, bz = _n(b)
    return np.array((ay * bz - az * by, az * bx - ax * bz, ax * by - ay * bx))
def unit(v):
    n = math.sqrt(float(np.dot(v, v)))
    return v / n if n > 1e-9 else np.zeros(3)
def flat(v, n): return v - n * float(np.dot(v, n))


# ---------------------------------------------------------------- 四元数 (x, y, z, w)
ONE = np.array((0, 0, 0, 1.0))
def mul(a, b):
    ax, ay, az, aw = _n(a); bx, by, bz, bw = _n(b)
    return np.array((aw * bx + ax * bw + ay * bz - az * by, aw * by - ax * bz + ay * bw + az * bx, aw * bz + ax * by - ay * bx + az * bw, aw * bw - ax * bx - ay * by - az * bz))
def inv(q): return np.array((-q[0], -q[1], -q[2], q[3]))
def turn(q, v):
    if np.ndim(v) > 1: u = q[:3]; t = 2 * np.cross(u, v); return v + q[3] * t + np.cross(u, t)
    x, y, z, w = _n(q); a, b, c = _n(v); i, j, k = 2 * (y * c - z * b), 2 * (z * a - x * c), 2 * (x * b - y * a)
    return np.array((a + w * i + y * k - z * j, b + w * j + z * i - x * k, c + w * k + x * j - y * i))
def about(deg, axis):
    a = math.radians(deg) / 2
    return np.array((*(axis * math.sin(a)), math.cos(a)))
def euler(x, y, z): return mul(mul(about(y, Y), about(x, X)), about(z, Z))
def angles(a): return euler(a[0], a[1], -a[2])
def look(fwd, up):
    f = unit(fwd); r = unit(cross(up, f))
    if not r.any(): r = unit(cross(X if abs(f[0]) < .9 else Y, f))
    u = cross(f, r); m = np.array((r, u, f)).T
    t = m[0, 0] + m[1, 1] + m[2, 2]
    if t > 0: s = math.sqrt(t + 1) * 2; q = ((m[2, 1] - m[1, 2]) / s, (m[0, 2] - m[2, 0]) / s, (m[1, 0] - m[0, 1]) / s, s / 4)
    elif m[0, 0] > m[1, 1] and m[0, 0] > m[2, 2]: s = math.sqrt(1 + m[0, 0] - m[1, 1] - m[2, 2]) * 2; q = (s / 4, (m[0, 1] + m[1, 0]) / s, (m[0, 2] + m[2, 0]) / s, (m[2, 1] - m[1, 2]) / s)
    elif m[1, 1] > m[2, 2]: s = math.sqrt(1 + m[1, 1] - m[0, 0] - m[2, 2]) * 2; q = ((m[0, 1] + m[1, 0]) / s, s / 4, (m[1, 2] + m[2, 1]) / s, (m[0, 2] - m[2, 0]) / s)
    else: s = math.sqrt(1 + m[2, 2] - m[0, 0] - m[1, 1]) * 2; q = ((m[0, 2] + m[2, 0]) / s, (m[1, 2] + m[2, 1]) / s, s / 4, (m[1, 0] - m[0, 1]) / s)
    return np.array(q)
def slerp(a, b, t):
    d = float(np.dot(a, b))
    if d < 0: a, d = -a, -d
    if d > .9995: q = a + (b - a) * t; return q / np.linalg.norm(q)
    h = math.acos(d); return (a * math.sin((1 - t) * h) + b * math.sin(t * h)) / math.sin(h)
def blend(parts):
    s = np.zeros(4)
    for q, w in parts: s += (q if np.dot(q, s) >= 0 else -q) * w
    return s / np.linalg.norm(s)
def apart(a, b): return math.degrees(2 * math.acos(min(1, abs(float(np.dot(a, b))))))


# ---------------------------------------------------------------- 姿势
@dataclass
class Grip:
    """手指弯多少：0 伸直，1 握紧。thumb_in 拇指往掌心收，spread 张开，负的是并拢：0 看着像耙子，放松的、握着东西的手都在 -.35 到 -.6。"""
    index: float; middle: float; ring: float; little: float; thumb: float; thumb_in: float = .3; spread: float = 0
    def row(self): return np.array((self.index, self.middle, self.ring, self.little, self.thumb, self.thumb_in, self.spread))
LOOSE = Grip(.16, .20, .24, .28, .22, .50, -.55)    # 自然垂着，手指并着
SOFT = Grip(.32, .38, .44, .50, .32, .5, -.45)      # 半握
FLAT = Grip(.04, .05, .07, .10, .15, .72, -.5)      # 并拢伸直
LAP = Grip(.10, .14, .19, .25, .2, .55, -.8)        # 搁在自己腿上、桌上：顺着面，并着
SHOW = Grip(.08, .12, .17, .23, .16, .30, -.4)      # 说话时摊开的手
OPEN = Grip(.02, .03, .06, .10, .05, 0, .5)         # 张开
FIST = Grip(.92, .95, .95, .95, .75, .9, -.35)
POINT = Grip(.04, .85, .92, .97, 1, .72)          # 伸食指：另外三根收紧，拇指压在中指上
TWO = Grip(.03, .04, .90, .94, .65, .95, .25)       # 伸两根
THREE = Grip(.03, .04, .06, .94, .65, .95, .2)
VEE = Grip(.02, .02, .90, .94, .65, .95, 1.05)
THUMB = Grip(.92, .95, .95, .95, 0, -.3)
HOLD = Grip(.48, .52, .55, .58, .4, .55, -.35)      # 握着杯子、棍子
PEN = Grip(.45, .55, .72, .80, .5, .7, -.3)
PINCH = Grip(.42, .30, .32, .38, .42, .75, -.3)     # 捏着
PHONE = Grip(.19, .25, .295, .335, .30, .75)        # 手机斜搁在手里，配 CELL 那个拿法


@dataclass
class Arm:
    """一只手。on：手腕的位置从哪量——"shoulder" 自己的肩（只跟着转身）、"chest" 两肩中间、"head" 头骨、"hips" 胯、"root" 脚底中点。
    at 手腕在哪；elbow 肘尖朝哪；fingers 手指朝哪；palm 掌心朝哪（都是 on 那个坐标里的方向，x 朝外）；shrug 耸肩几度。"""
    on: str; at: tuple; elbow: tuple; fingers: tuple; palm: tuple; grip: Grip = field(default_factory=lambda: LOOSE); shrug: float = 0
    def but(self, **k): return replace(self, **k)
    def move(self, x=0, y=0, z=0): return replace(self, at=(self.at[0] + x, self.at[1] + y, self.at[2] + z))


@dataclass
class Leg:
    """一只脚。x 前脚掌离中线多远，z 比 T 姿时往前多少，y 离地；yaw 脚尖朝外几度；heel 脚跟抬几度（负的是脚跟着地、脚尖翘起）；knee 膝盖往外偏多少。
    aim：膝盖朝哪（x 朝外、y 朝上、z 朝前），不写是 (knee, 0, 1)。坐在地上、蜷腿躺着、趴着时用。"""
    x: float = .075; z: float = 0; yaw: float = 4; heel: float = 0; knee: float = 0; y: float = 0; aim: tuple = None
    def but(self, **k): return replace(self, **k)


@dataclass
class Pose:
    """一副姿势。hips 胯离 T 姿差多少；pelvis、spine、head 朝向（俯，转，歪），都对着地量，不是互相叠加；L R 两只手，l r 两只脚。
    whole、at：整个人先摆好再绕胯转（躺、趴、倒地），再挪。"""
    hips: tuple = (0, 0, 0); pelvis: tuple = (0, 0, 0); spine: tuple = (0, 0, 0); head: tuple = (0, 0, 0)
    L: Arm = None; R: Arm = None; l: Leg = field(default_factory=Leg); r: Leg = field(default_factory=Leg)
    whole: tuple = (0, 0, 0); at: tuple = (0, 0, 0)
    def but(self, **k):
        """换掉几样：p.but(head=(10, 0, 0), R=p.R.move(y=.1))；both=Arm 两只手一起换。"""
        if "both" in k: k["L"] = k["R"] = k.pop("both")
        return replace(self, **k)
    def add(self, **k):
        """在原来的数上加：p.add(spine=(4, 0, 0), L=(0, .02, 0), shrug=3)。L R 加的是手腕的位置；l r 写成 dict(z=.03, heel=8) 是加，写成 Leg(...) 是整只脚换掉（叠加层里让脚自己走）。"""
        q = copy(self)
        for n in ("hips", "pelvis", "spine", "head", "whole", "at"):
            if n in k: setattr(q, n, tuple(a + b for a, b in zip(getattr(q, n), k[n])))
        for n in ("l", "r"):
            if n in k: setattr(q, n, k[n] if isinstance(k[n], Leg) else replace(getattr(q, n), **{a: getattr(getattr(q, n), a) + v for a, v in k[n].items()}))
        for n in ("L", "R"):
            if n in k: setattr(q, n, getattr(q, n).move(*k[n]))
            s = k.get("shrug", 0) + k.get("shrug" + n, 0)
            if s: setattr(q, n, replace(getattr(q, n), shrug=getattr(q, n).shrug + s))
            g = k.get("grip" + n)
            if g is not None: setattr(q, n, replace(getattr(q, n), grip=Grip(*(getattr(q, n).grip.row() + np.array(g, float)))))
        return q


# ---------------------------------------------------------------- 身子
class Body:
    """一个人的骨架：T 姿时每个关节在哪（Unity 坐标，米）。"""
    def __init__(self, data):
        self.look = data["look"]; self.sex = data["sex"]; self.height = data["height"]
        self.rest = {b: np.array(data["rest"][b], float) for b in BONES}
        self.size = self.rest["Hips"][1] / HIP
        self.balls = data.get("colliders", [])
        self.middle = (self.rest["LeftUpperArm"] + self.rest["RightUpperArm"]) / 2 - self.rest["UpperChest"]

    @staticmethod
    def load(path): return Body(json.load(open(path)))

    def solve(self, parts, arms=None, spine=None, head=None, grips=None, legs=None):
        """parts：[(Pose, 份量), …]，份量加起来是 1。arms spine head grips legs 给别的份量（晚半拍的手、头）。返回 {骨头: 四元数}、胯的位置、两只手的手指。"""
        spine, head, legs = spine or parts, head or spine or parts, legs or parts
        aL = aR = arms or parts
        grips = grips or (aL, aR)
        T, At = {}, {}
        mix = lambda ps, n: sum(np.array(getattr(p, n), float) * w for p, w in ps)
        hips = mix(parts, "hips"); low = blend([(angles(p.pelvis), w) for p, w in parts]); high = blend([(angles(p.spine), w) for p, w in spine]); top = blend([(angles(p.head), w) for p, w in head])
        T["Hips"], T["Spine"], T["Chest"], T["UpperChest"], T["Neck"], T["Head"] = low, slerp(low, high, .3), slerp(low, high, .65), high, slerp(high, top, .45), top
        At["Hips"] = self.rest["Hips"] + hips * self.size
        for b in ("Spine", "Chest", "UpperChest", "Neck", "Head"): At[b] = At[UP[b]] + turn(T[UP[b]], self.rest[b] - self.rest[UP[b]])
        for s in ("Left", "Right"): self._leg(s, legs, T, At)
        fingers = [self._arm(s, ps, gs, T, At) for s, ps, gs in (("Left", aL, grips[0]), ("Right", aR, grips[1]))]
        whole = blend([(angles(p.whole), w) for p, w in parts]); at = mix(parts, "at") * self.size
        if apart(whole, ONE) > .01 or np.abs(at).max() > 1e-6:
            c = self.rest["Hips"]
            for b in BONES: At[b] = c + turn(whole, At[b] - c) + at; T[b] = mul(whole, T[b])
        self.at = At
        return T, At["Hips"], fingers

    def _side(self, v, s): return np.array((-v[0], v[1], v[2]), float) if s == "Left" else np.array(v, float)

    def _leg(self, s, parts, T, At):
        g = lambda n: sum(getattr(p.l if s == "Left" else p.r, n) * w for p, w in parts)
        x, y, z, yaw, heel = g("x"), g("y"), g("z"), g("yaw"), g("heel"); leg = lambda p: p.l if s == "Left" else p.r
        knee = sum(np.array(unit(V(*leg(p).aim)) if leg(p).aim else (leg(p).knee, 0, 1), float) * w for p, w in parts)
        foot, toes = self.rest[s + "Foot"], self.rest[s + "Toes"]
        ball = self._side((x, y, z), s) * self.size + V(0, toes[1], toes[2]); way = about(-yaw if s == "Left" else yaw, Y); sole = mul(way, about(heel, X))
        if heel < 0:                                   # 脚跟着地：绕脚跟转，不是绕前脚掌
            back = V(0, -toes[1], -.155 * self.size); ball = ball + turn(way, back) - turn(sole, back)
        air = max(y / .03, sum((abs(p.whole[0]) + abs(p.whole[2])) / 45 * w for p, w in parts), sum(p.at[1] * w for p, w in parts) / .03)
        up = 1 if heel < 0 else min(1, max(0, air)); up *= up * (3 - 2 * up)          # 踩着地抬脚跟时脚趾弯着留在地上，离地三厘米里慢慢并直
        over = max(0, heel * (1 - up) - 40); ball = ball + Y * math.sin(math.radians(over)) * .065 * self.size      # 脚趾最多弯四十度，再弯鞋面就裂开：多出来的靠脚尖立起来
        ankle = ball + turn(sole, foot - toes)
        At[s + "UpperLeg"] = At["Hips"] + turn(T["Hips"], self.rest[s + "UpperLeg"] - self.rest["Hips"])
        self._limb(s + "UpperLeg", s + "LowerLeg", s + "Foot", ankle, self._side(knee, s), -Y, Z, T, At)
        T[s + "Foot"] = sole; T[s + "Toes"] = mul(way, about(heel * up + over, X)); At[s + "Toes"] = At[s + "Foot"] + turn(sole, toes - foot)

    def _arm(self, s, parts, grips, T, At):
        left = s == "Left"; out = -X if left else X; clav, up, low, hand = s + "Shoulder", s + "UpperArm", s + "LowerArm", s + "Hand"
        chest = T["UpperChest"]; T[clav] = chest
        for step in (0, 1):
            At[clav] = At["UpperChest"] + turn(chest, self.rest[clav] - self.rest["UpperChest"]); At[up] = At[clav] + turn(T[clav], self.rest[up] - self.rest[clav])
            way, pole, far, shrug, hands = np.zeros(3), np.zeros(3), 0, 0, []
            for p, w in parts:
                a = p.L if left else p.R; o, ax = self._frame(a.on, up, T, At); v = o + turn(ax, self._side(a.at, s) * self.size) - At[up]
                way += unit(v) * w; far += float(np.linalg.norm(v)) * w; pole += turn(ax, unit(self._side(a.elbow, s))) * w; shrug += a.shrug * w
                hands.append((mul(mul(ax, look(self._side(a.fingers, s), self._side(a.palm, s))), inv(look(out, -Y))), w))
            way = unit(way)
            if step == 0:                              # 手抬过肩，锁骨跟着抬；往前够，锁骨往前送
                q = turn(inv(chest), way); lift = max(0, math.degrees(math.asin(max(-1, min(1, q[1])))) + 35) * .2 + shrug
                reach = min(1, max(0, (far / (.408 * self.size) - .6) / .4)); ahead = max(0, q[2]) * reach * 14 + max(0, q[0] if left else -q[0]) * 12
                T[clav] = mul(chest, euler(0, ahead if left else -ahead, -lift if left else lift)); continue
            self._limb(up, low, hand, At[up] + way * far, pole, out, -Z, T, At); T[hand] = blend(hands)
        return sum((p.L if left else p.R).grip.row() * w for p, w in grips)

    def _frame(self, on, up, T, At):
        if on == "shoulder":
            f = turn(T["UpperChest"], Z); return At[up], about(math.degrees(math.atan2(f[0], f[2])), Y)
        if on == "chest": return At["UpperChest"] + turn(T["UpperChest"], self.middle), T["UpperChest"]
        if on == "head": return At["Head"], T["Head"]
        if on == "hips": return At["Hips"], T["Hips"]
        return np.zeros(3), ONE

    def _limb(self, a, b, c, to, pole, along, bend, T, At):
        la, lb = np.linalg.norm(self.rest[b] - self.rest[a]), np.linalg.norm(self.rest[c] - self.rest[b]); way = to - At[a]
        d = min(max(float(np.linalg.norm(way)), abs(la - lb) + .005), (la + lb) * .9985); dr = unit(way); side = unit(flat(pole, dr)); x = (la * la + d * d - lb * lb) / (2 * d)
        y = math.sqrt(max(0, la * la - x * x)); At[b] = At[a] + dr * x + side * y; At[c] = At[a] + dr * d; base = inv(look(along, bend))
        T[a] = mul(look(At[b] - At[a], side * x - dr * y), base); T[b] = mul(look(At[c] - At[b], side * (d - x) + dr * y), base)      # 折得再紧，朝前的那一面也还朝着弯的方向
