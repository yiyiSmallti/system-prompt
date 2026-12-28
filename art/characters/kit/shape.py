"""体型。所有部件都按母版（1.62 米的女高中生）做；别的体型在这里按骨头一节节拉伸得到，衣服、手、鞋、头发一起变。

每根骨头一个仿射：把母版的关节搬到新关节，沿骨头方向按长度比拉伸，横向按粗细比缩放；顶点按蒙皮权重混合，所以接缝处是平滑的。
"""
from dataclasses import dataclass, field, replace

import numpy as np

import body as B
import parts as PT

TORSO = ("Hips", "Spine", "Spine1", "Spine2")


@dataclass
class Shape:
    name: str = "girl"
    height: float = 1.62              # 身高（脚底到头顶，不算头发）
    head: float = 1.0                 # 头的大小
    legs: float = 1.0                 # 腿占身高的比例，1 是母版的比例
    shoulder: float = 1.0             # 肩宽
    chest: tuple = (1.0, 1.0)         # 胸廓的宽、厚
    waist: tuple = (1.0, 1.0)
    hips: tuple = (1.0, 1.0)
    arm: float = 1.0                  # 手臂长（相对身高应有的长度）
    limb: tuple = (1.0, 1.0)          # 手臂、腿的粗细
    neck: tuple = (1.0, 1.0)          # 脖子的粗细、长度
    hand: float = 1.0
    foot: float = 1.0
    high: float = 0.0                 # 腰线往上提（只管宽窄）：0 照母版，1 最细的地方提高约 3 厘米，胸下面就收、胯上面就放


SHAPES = {s.name: s for s in (
    Shape(),
    Shape("girl_s", 1.54, 1.0, 1.0, .97, limb=(.98, .98)),
    Shape("girl_t", 1.70, 1.0, 1.02, 1.02),
    Shape("boy", 1.74, 1.0, 1.0, 1.15, (1.08, 1.02), (1.10, 1.08), (.93, .96), 1.03, (1.12, 1.04), (1.16, 1.02), 1.12, 1.12),
    Shape("boy_t", 1.82, 1.01, 1.03, 1.18, (1.10, 1.04), (1.10, 1.08), (.94, .97), 1.03, (1.14, 1.05), (1.18, 1.04), 1.14, 1.16),
    Shape("woman", 1.64, .98, 1.0, 1.02, (1.03, 1.03), (1.06, 1.06), (1.04, 1.03), limb=(1.03, 1.02)),
    Shape("man", 1.76, 1.0, .99, 1.20, (1.16, 1.12), (1.24, 1.22), (1.00, 1.04), 1.03, (1.24, 1.12), (1.28, .98), 1.16, 1.16),
    Shape("man_big", 1.80, 1.03, .97, 1.26, (1.28, 1.26), (1.46, 1.48), (1.14, 1.18), 1.02, (1.38, 1.24), (1.42, .92), 1.20, 1.18),
    Shape("granny", 1.50, 1.0, .95, .94, (1.02, 1.10), (1.16, 1.26), (1.00, 1.08), .98, (.98, .92), (1.02, .92), .98, .98),
    Shape("grandpa", 1.63, 1.02, .97, 1.08, (1.08, 1.08), (1.20, 1.24), (.92, 1.02), 1.02, (1.04, .94), (1.12, .95), 1.10, 1.08),
    Shape("child", 1.16, .93, .90, .74, (.80, .92), (.92, 1.04), (.72, .84), .94, (.80, .76), (.74, .86), .86, .90),
    Shape("kid", 1.34, .96, .95, .82, (.86, .94), (.94, 1.02), (.79, .88), .97, (.84, .80), (.80, .92), .90, .94),
)}


def joints(s, base):
    """新关节表（左半边）。base 是母版的 joints。"""
    J = {k: np.array(v, float) for k, v in base.items()}
    H0 = J["HeadTop"][2]
    head0 = H0 - J["Head"][2]
    hd = head0 * s.head
    neck0 = J["Head"][2] - J["Neck"][2]
    hip0 = J["Hips"][2]
    body0 = J["Neck"][2]                                   # 脚底到脖子根
    nk = neck0 * s.neck[1] * (s.height / H0)
    body = s.height - hd - nk
    leg = body * (hip0 / body0) * s.legs                   # 脚底到髋
    kl, kt = leg / hip0, (body - leg) / (body0 - hip0)
    out = {}
    foot = s.foot * (s.height / H0) ** .5
    for k in ("ToeBase", "ToeEnd", "Foot"):
        d = J[k] - np.array([J["Foot"][0], J["Foot"][1], 0])
        out[k] = np.array([J["Foot"][0], J["Foot"][1], 0]) + d * foot
    for k in ("UpLeg", "Leg"):
        z = out["Foot"][2] + (J[k][2] - J["Foot"][2]) * (leg - (hip0 - J["UpLeg"][2]) * kl - out["Foot"][2]) / (J["UpLeg"][2] - J["Foot"][2])
        out[k] = np.array([J[k][0], J[k][1], z])
    dx = J["UpLeg"][0] * (s.hips[0] - 1)
    for k in ("UpLeg", "Leg", "Foot", "ToeBase", "ToeEnd"):
        out[k][0] += dx
    for k in TORSO + ("Neck",):
        out[k] = np.array([0, J[k][1] * s.chest[1], leg + (J[k][2] - hip0) * kt])
    out["Head"] = out["Neck"] + (J["Head"] - J["Neck"]) * [1, s.neck[1], nk / neck0]
    out["HeadTop"] = out["Head"] + (J["HeadTop"] - J["Head"]) * s.head
    ka = s.arm * kt ** .4 * (s.height / H0) ** .6
    up = lambda z: leg + (z - hip0) * kt
    out["Shoulder"] = np.array([J["Shoulder"][0] * s.shoulder, J["Shoulder"][1] * s.chest[1], up(J["Shoulder"][2])])
    out["Arm"] = np.array([J["Arm"][0] * s.shoulder, J["Arm"][1] * s.chest[1], up(J["Arm"][2])])
    for a, b in (("Arm", "ForeArm"), ("ForeArm", "Hand")):
        d = (J[b] - J[a]) * [ka, 1, 1]
        out[b] = out[a] + d
    return {k: tuple(map(float, v)) for k, v in out.items()}


class Fit:
    """把母版坐标搬到新体型。names 是骨头全名（mixamorig:…），飘动骨跟父骨。"""

    def __init__(self, s, base=None):
        self.s, b = s, base or B.Body()
        self.J0 = {k: np.array(v, float) for k, v in b.joints.items()}
        self.J1 = {k: np.array(v, float) for k, v in joints(s, b.joints).items()}
        J0, J1 = self.J0, self.J1
        H = s.height / J0["HeadTop"][2]
        r = lambda a, b_, i: (J1[b_][i] - J1[a][i]) / (J0[b_][i] - J0[a][i])
        S = {}
        mid = lambda p, q, *k: tuple(p[i] * (1 - k[i]) + q[i] * k[i] for i in (0, 1))
        S["Hips"] = (*s.hips, r("Hips", "Spine", 2))
        S["Spine"] = (*mid(s.hips, s.waist, .7 - .25 * s.high, .7), r("Spine", "Spine1", 2))
        S["Spine1"] = (*mid(s.waist, s.chest, .4 - .2 * s.high, .4), r("Spine1", "Spine2", 2))
        S["Spine2"] = ((s.chest[0] + s.shoulder) / 2, s.chest[1], r("Spine2", "Neck", 2))
        S["Neck"] = (s.neck[0], s.neck[0], r("Neck", "Head", 2))
        S["Head"] = (s.head,) * 3
        S["Shoulder"] = (r("Shoulder", "Arm", 0), s.chest[1], (s.limb[0] + S["Spine2"][2]) / 2)
        S["Arm"] = (r("Arm", "ForeArm", 0), s.limb[0], s.limb[0])
        S["ForeArm"] = (r("ForeArm", "Hand", 0), s.limb[0], s.limb[0])
        S["Hand"] = (s.hand * H ** .5,) * 3
        S["UpLeg"] = (s.limb[1], s.limb[1], r("UpLeg", "Leg", 2))
        S["Leg"] = (s.limb[1], s.limb[1], r("Leg", "Foot", 2))
        S["Foot"] = S["ToeBase"] = (s.foot * H ** .5,) * 3
        self.S = {k: np.array(v, float) for k, v in S.items()}

    def _affine(self, name):
        n = name.split(":")[-1]
        side = 1
        for p, k in (("Left", 1), ("Right", -1)):
            if n.startswith(p):
                n, side = n[len(p):], k
        if n.startswith("Hand"):
            n = "Hand"
        if n not in self.S:
            raise KeyError(name)
        m = np.array([side, 1, 1.])
        return self.S[n], self.J0[n] * m, self.J1[n] * m

    def points(self, v, bone):
        """整块跟一根骨头走的点（关节、飘动链）。"""
        S, a, b = self._affine(bone)
        return b + (np.asarray(v, float) - a) * S

    def verts(self, v, W, names, parent=None):
        """v (n,3)，W (n, 骨数)。parent: 飘动骨名 -> 所属身体骨名。"""
        out = np.zeros_like(v)
        for j, n in enumerate(names):
            w = W[:, j]
            if w.max(initial=0) <= 0:
                continue
            q = (parent or {}).get(n, n)
            out += w[:, None] * self.points(v, q)
        return out

    def move(self, p, W, names, parent=None):
        """整个部件搬到新体型，返回 (顶点, 法线)。法线跟着面一起转，部件自己柔化过的明暗留得住。"""
        v = self.verts(p.v, W, names, parent)
        a, b = PT.normals(p.v, p.f), PT.normals(v, p.f)
        if p.normals is None:
            return v, b
        n = np.asarray(p.normals, float)
        t, c = np.cross(a, b), (a * b).sum(1, keepdims=True)
        n = n * c + np.cross(t, n) + t * (t * n).sum(1, keepdims=True) / np.maximum(1 + c, 1e-6)
        return v, n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)

    def body(self):
        """给骨架和碰撞用的 Body（只有关节和身高是新的）。"""
        return replace(B.Body(), joints={k: tuple(v) for k, v in self.J1.items()}, height=self.s.height)

    def fingers(self, f):
        return None if f is None else {k: tuple(self.points(v, "mixamorig:LeftHand")) for k, v in f.items()}
