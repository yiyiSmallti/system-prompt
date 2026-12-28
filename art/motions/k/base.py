"""底子姿势：站、坐、垂手、搭桌。大家共用的那些动作从这里起、回到这里；五位主角自己的站法在 leads.py。
站要站正：头在两脚中间，身子竖直，样子靠脚的前后、手和头来区分，不靠把人摆歪。两只手一前一后，不成对。"""
import json
from pathlib import Path
from .skel import *
from .props import hold

_NOMINAL = json.loads((Path(__file__).with_name("nominal.json")).read_text())      # 男女主角的骨架，缩到 1.62 米：姿势就是照这个尺寸写的


class Base:
    """b.f 是女生、b.m 是男生。b.stand 站，b.hang 垂着的手，b.sit 坐在椅子上（座位中心在原点，坐面高 0.43），b.table 小臂搭在桌上（桌面高 0.71，桌沿在身前 0.25）。"""
    def __init__(self, sex):
        self.sex, self.f, self.m, self.body = sex, sex == "f", sex == "m", Body(_NOMINAL[sex])
        if self.f:                                      # 右手贴着裙子前面；坐着两腿并着偏到一边，手叠在腿上
            self.hang = Arm("shoulder", (.084, -.374, .016), (.35, 0, -1), (-.03, -1, .12), (-1, 0, -.20), LOOSE)
            self.stand = Pose(hips=(-.010, -.0065, .003), pelvis=(3, 4, 1.6), spine=(0, -2, -1.4), head=(1, -1, 2), L=self.hang, R=self.hang.but(at=(.048, -.346, .142), fingers=(-.20, -1, .22), palm=(-.60, 0, -.80)), l=Leg(.046, -.014, 8), r=Leg(.046, .044, 7, 2, -.10))
            self.sit = Pose(hips=(.004, -.377, -.062), pelvis=(-5, 5, 0), spine=(1, -2, -1.4), head=(2, -4, 4), l=Leg(.126, .303, 10, 0, -.28), r=Leg(-.068, .208, 4, 22, .04),
                            L=Arm("root", (.064, .590, .138), (.35, -.2, -1), (-.62, -.12, .78), (-.02, -1, -.10), LAP), R=Arm("root", (.034, .619, .138), (.5, -.2, -1), (-.90, -.17, .42), (-.05, -1, -.22), LAP))
        else:                                           # 左手在腿前、右手在腿侧；坐着膝盖松开、一只脚收着，左手扣膝头、右手搁大腿根
            self.hang = Arm("shoulder", (.060, -.377, -.004), (.40, 0, -1), (-.02, -1, .04), (-1, 0, -.15), LOOSE)
            self.stand = Pose(hips=(.008, -.0055, .010), pelvis=(-1, -6, -1.6), spine=(4, 3, 1.2), head=(1, 3, -2), L=self.hang.but(at=(.066, -.369, .072), fingers=(-.07, -1, .30), palm=(-.92, 0, -.45)), R=self.hang, l=Leg(.104, .046, 18, 0, .16), r=Leg(.092, -.022, 12, 0, .08))
            self.sit = Pose(hips=(0, -.377, -.055), pelvis=(-12, 0, 0), spine=(15, 10, 1.6), head=(2, -4, -4), l=Leg(.135, .340, 16, 0, .24), r=Leg(.108, .222, 12, 14, .26),
                            L=Arm("root", (.150, .612, .250), (.30, -.3, -1), (-.08, -.58, .81), (-.05, -.83, -.56), Grip(.22, .27, .33, .40, .25, .5, -.5)), R=Arm("root", (.138, .606, .070), (.35, 0, -1), (-.34, -.12, .93), (-.06, -1, -.14), LAP))
        w = 0 if self.f else .043
        self.table = self.sit.but(pelvis=(4, 0, 0), spine=(10, 2, -1), head=(2, 1, 2.5), L=Arm("root", (.062 + w, .742, .300), (1, -.35, -.35), (-.90, -.05, .45), (-.10, -1, .02), LAP),
                                  R=Arm("root", (.052 + w, .764, .278), (1, -.35, -.40), (-.92, -.10, .40), (-.10, -1, .02), LAP))

    def grip(self, id, hand=None):
        """握着这件道具时手指怎么弯，照目录里的拿法；两只手握的，不挂东西的那只写 hand="other"。"""
        h = hold(id); h = h["other"] if hand == "other" else h; g = self.m and h.get("fingers_m") or h.get("fingers")
        return Grip(*g) if g else globals()[h["grip"]]

    def join(self, pose, held, elbow=(.5, -1, -.35), on="chest", along=0, grip=None):
        """两只手握同一件东西：held 挂在一只手上（那只手已经摆好了），另一只手自己凑过去握住。照目录里 other 的拿法，没写的按镜像握（签筒、报纸、扫帚）；along 是沿着东西的竖轴再往上多少米（扫帚上面那只手）。
        每副关键姿势都要过一遍，手才不会从东西上滑开。"""
        h = hold(held.id); o = h.get("other"); a, b = ("Right", "Left") if held.hand == "R" else ("Left", "Right"); T, _, _ = self.body.solve([(pose, 1.0)]); At = self.body.at
        at, spin = (o["at"], o["turn"]) if o else ((-held.spot(self.sex)[0], *held.spot(self.sex)[1:]), (held.turn[0], -held.turn[1], -held.turn[2]))
        out = lambda s: X if s == "Right" else -X; own = lambda s: look(-Y, out(s)); q = T[a + "Hand"]; axes = mul(q, own(a)); Q = mul(axes, euler(*held.turn))
        P = At[a + "Hand"] + turn(q, out(a) * .085 - Y * .012) + turn(axes, np.array(held.spot(self.sex), float)) + turn(Q, Y * along)       # 握的那一处在哪，Q 是东西的朝向
        axes = mul(Q, inv(euler(*spin))); q = mul(axes, inv(own(b))); wrist = P - turn(axes, np.array(at, float)) - turn(q, out(b) * .085 - Y * .012)
        p0, ax = self.body._frame(on, b + "UpperArm", T, At); to = lambda v: tuple(round(float(x), 4) for x in self.body._side(turn(inv(ax), v), b))
        return pose.but(**{b[0]: Arm(on, to((wrist - p0) / self.body.size), elbow, to(turn(q, out(b))), to(turn(q, -Y)), grip or self.grip(held.id, "other" if o else None))})

    def strings(self, id, hand, elbow, fret=3, shrug=0):
        """抱着琴的一只手，照目录：hand="L" 按在第 fret 品（1 3 5 7 12，中间的按比例），"R" 在弦上。"""
        h = hold(id); left = hand == "L"; p = h[("left" if left else "right") + ("_m" if self.m else "")]; w = np.array(p["wrist"], float)
        if left:
            f = {int(k): np.array(v, float) for k, v in h["frets"].items()}; lo, hi = max(k for k in f if k <= fret), min(k for k in f if k >= fret); w = w - f[3] + (f[lo] + (f[hi] - f[lo]) * ((fret - lo) / (hi - lo) if hi > lo else 0))
        o = lambda v: tuple(round(float(x), 4) for x in self.body._side(v, "Left" if left else "Right"))
        return Arm("chest", o(w - self.body.middle), elbow, o(p["point"]), o(p["palm"]), Grip(*p["fingers"]), shrug)

    def pin(self, pose, hands="L", on="chest"):
        """手还在原处，换成从 on 量。一只手的动作里，没事的那只要 pin 到胸上：垂着的手是照地面量的，身子一弯它就和胸错开，超过 16 度游戏当它也有事，手里抱的书、提的袋子会被收掉。"""
        T, _, _ = self.body.solve([(pose, 1.0)]); At, new = self.body.at, {}
        for n in hands:
            s = "Left" if n == "L" else "Right"; o, ax = self.body._frame(on, s + "UpperArm", T, At); to = lambda v: tuple(round(float(x), 4) for x in self.body._side(turn(inv(ax), v), s)); w, e, u = At[s + "Hand"], At[s + "LowerArm"], At[s + "UpperArm"]
            new[n] = replace(getattr(pose, n), on=on, at=to((w - o) / self.body.size), elbow=to(unit(flat(e - u, unit(w - u)))), fingers=to(turn(T[s + "Hand"], -X if n == "L" else X)), palm=to(turn(T[s + "Hand"], -Y)))
        return pose.but(**new)
