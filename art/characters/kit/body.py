"""身体的尺寸表和曲面：衣服、腿、脖子、手臂都按这张表来做。T 姿，面朝 -Y，左手 +X，脚底 z=0，单位米。

躯干只是给衣服定形用的素体（光滑的人台，不进游戏）；露在外面的只有脖子、手和大腿那一小截。
"""
from dataclasses import dataclass, field

import numpy as np
from scipy.interpolate import PchipInterpolator

import mesh

# 躯干：z, 半宽, 前深, 后深, 前后中心 y（都是厘米，y 正数朝后）
TORSO = np.array([
    [78.0, 14.2, 7.6, 9.2, 0.6],
    [82.0, 15.6, 8.4, 10.4, 0.4],
    [87.0, 15.9, 8.7, 10.9, 0.2],
    [92.0, 14.8, 8.7, 10.2, 0.0],
    [97.0, 12.9, 8.4, 8.9, -0.1],
    [102.0, 10.4, 8.0, 7.8, -0.1],
    [106.0, 10.0, 7.9, 7.5, 0.0],
    [110.0, 10.9, 8.2, 7.7, 0.1],
    [115.0, 12.5, 9.2, 8.3, 0.2],
    [120.0, 13.3, 10.3, 8.9, 0.3],
    [124.0, 13.8, 9.9, 9.2, 0.5],
    [128.0, 14.2, 8.5, 9.0, 0.9],
    [131.0, 13.6, 7.0, 8.1, 1.5],
    [133.0, 11.4, 5.9, 7.0, 2.1],
    [134.6, 8.0, 5.0, 5.8, 2.7],
    [136.0, 5.4, 4.3, 4.7, 3.0],
])
NECK = np.array([          # z, 半宽, 前后半深, 中心 y
    [133.6, 5.8, 5.0, 3.0],
    [135.4, 4.2, 4.2, 3.1],
    [137.4, 3.35, 3.6, 2.9],
    [140.0, 3.05, 3.35, 2.5],
    [143.0, 3.05, 3.35, 2.1],
    [146.0, 3.3, 3.5, 1.9],
])
LEG = np.array([           # z, 半宽, 半深, 中心 x, 中心 y
    [84.0, 8.0, 8.6, 8.1, 0.9],
    [79.0, 7.5, 8.0, 8.2, 0.7],
    [74.0, 6.35, 7.0, 8.3, 0.4],
    [68.0, 5.45, 6.15, 8.4, 0.1],
    [62.0, 4.85, 5.40, 8.45, -0.2],
    [56.0, 4.45, 4.90, 8.5, -0.3],
    [51.0, 4.35, 4.85, 8.5, -0.2],
    [46.5, 4.45, 4.90, 8.5, 0.4],
    [42.0, 4.80, 5.25, 8.6, 1.1],
    [38.5, 4.85, 5.35, 8.65, 1.5],
    [35.0, 4.55, 5.15, 8.65, 1.8],
    [31.0, 3.95, 4.60, 8.6, 2.0],
    [27.0, 3.30, 3.95, 8.55, 2.2],
    [23.0, 2.85, 3.55, 8.5, 2.4],
    [19.0, 2.70, 3.40, 8.5, 2.6],
    [15.0, 2.80, 3.60, 8.5, 2.6],
    [11.0, 3.00, 4.10, 8.5, 2.2],
    [8.0, 3.10, 4.90, 8.5, 1.4],
])
ARM = np.array([           # x, 上下半高, 前后半深, 中心 z, 中心 y
    [9.0, 5.6, 5.0, 127.2, 1.8],
    [12.0, 5.0, 4.6, 128.0, 1.9],
    [15.0, 4.2, 4.1, 128.4, 2.0],
    [20.0, 3.6, 3.65, 128.5, 2.1],
    [26.0, 3.25, 3.35, 128.5, 2.2],
    [31.8, 2.95, 3.05, 128.5, 2.3],
    [37.0, 2.95, 2.95, 128.5, 2.2],
    [43.0, 2.60, 2.55, 128.5, 2.1],
    [48.0, 2.15, 2.25, 128.5, 2.0],
    [52.0, 1.75, 2.35, 128.5, 2.0],
])


@dataclass
class Body:
    torso: np.ndarray = field(default_factory=lambda: TORSO.copy())
    neck: np.ndarray = field(default_factory=lambda: NECK.copy())
    leg: np.ndarray = field(default_factory=lambda: LEG.copy())
    arm: np.ndarray = field(default_factory=lambda: ARM.copy())
    height: float = 1.62
    joints: dict = field(default_factory=lambda: {          # 左半边，右边把 x 取负
        "Hips": (0, .004, .905), "Spine": (0, .002, .985), "Spine1": (0, .004, 1.085), "Spine2": (0, .010, 1.190),
        "Neck": (0, .031, 1.335), "Head": (0, .022, 1.425), "HeadTop": (0, .010, 1.620),
        "Shoulder": (.022, .018, 1.300), "Arm": (.112, .019, 1.285), "ForeArm": (.318, .023, 1.285),
        "Hand": (.520, .020, 1.285), "UpLeg": (.081, .006, .870), "Leg": (.085, -.002, .495),
        "Foot": (.085, .024, .095), "ToeBase": (.085, -.085, .022), "ToeEnd": (.085, -.150, .020)})

    def __post_init__(self):
        o = np.argsort(self.torso[:, 0])
        self._t = PchipInterpolator(self.torso[o, 0], self.torso[o, 1:])
        o = np.argsort(self.neck[:, 0])
        self._n = PchipInterpolator(self.neck[o, 0], self.neck[o, 1:])
        o = np.argsort(self.leg[:, 0])
        self._l = PchipInterpolator(self.leg[o, 0], self.leg[o, 1:])
        o = np.argsort(self.arm[:, 0])
        self._a = PchipInterpolator(self.arm[o, 0], self.arm[o, 1:])

    # 角度 th（弧度）：0 正前（-Y），+π/2 是左边（+X），π 正后
    def torso_at(self, th, z, off=0.0):
        """躯干表面的点（米）。th、z（米）、off（米，往外）可以是数组。"""
        th, z, off = np.broadcast_arrays(np.asarray(th, float), np.asarray(z, float), np.asarray(off, float))
        q = self._t(np.clip(z * 100, self.torso[:, 0].min(), self.torso[:, 0].max())) * .01
        w, f, b, y0 = np.moveaxis(q, -1, 0)
        s, c = np.sin(th), np.cos(th)
        dep = np.where(c > 0, f, b) + off
        e = 2 / 2.25                                       # 稍方一点的椭圆
        x = (w + off) * np.sign(s) * np.abs(s) ** e
        y = y0 - dep * np.sign(c) * np.abs(c) ** e
        return np.stack([x, y, z], -1)

    def leg_at(self, th, z, off=0.0, side=1):
        th, z, off = np.broadcast_arrays(np.asarray(th, float), np.asarray(z, float), np.asarray(off, float))
        q = self._l(np.clip(z * 100, self.leg[:, 0].min(), self.leg[:, 0].max())) * .01
        rx, ry, cx, cy = np.moveaxis(q, -1, 0)
        return np.stack([side * cx + (rx + off) * np.sin(th), cy - (ry + off) * np.cos(th), z], -1)

    def arm_at(self, th, x, off=0.0, side=1):
        """手臂：x 是离身体中线的距离（米）；th 0 朝前（-Y），π/2 朝上。"""
        th, x, off = np.broadcast_arrays(np.asarray(th, float), np.asarray(x, float), np.asarray(off, float))
        q = self._a(np.clip(x * 100, self.arm[:, 0].min(), self.arm[:, 0].max())) * .01
        rz, ry, cz, cy = np.moveaxis(q, -1, 0)
        return np.stack([side * x, cy - (ry + off) * np.cos(th), cz + (rz + off) * np.sin(th)], -1)

    def neck_at(self, th, z, off=0.0):
        th, z, off = np.broadcast_arrays(np.asarray(th, float), np.asarray(z, float), np.asarray(off, float))
        q = self._n(np.clip(z * 100, self.neck[:, 0].min(), self.neck[:, 0].max())) * .01
        rx, ry, cy = np.moveaxis(q, -1, 0)
        return np.stack([(rx + off) * np.sin(th), cy - (ry + off) * np.cos(th), z], -1)


def _rings(fn, ths, us):
    return np.stack([fn(ths, np.full(len(ths), u)) for u in us])


def tube(fn, us, n=32, caps=(True, True)):
    """把 *_at 函数铺成管子。返回 (verts, faces)，法线朝外。"""
    th = np.linspace(0, 2 * np.pi, n + 1)[:-1]
    return mesh.loft(_rings(fn, th, us), closed=True, caps=caps)


def outward(v, f):
    """整体法线朝里就翻过来（只对封闭或近似封闭的网格有意义）。"""
    v = np.asarray(v)
    vol = 0.0
    for q in f:
        a = v[q[0]]
        for i in range(1, len(q) - 1):
            vol += np.dot(a, np.cross(v[q[i]], v[q[i + 1]]))
    return mesh.flip(f) if vol < 0 else f


def mannequin(b=None, voxel=0.006, name="mannequin", mat=None):
    """素体人台：躯干、脖子、手臂、腿并成一张网格，给衣服做碰撞和对比用。"""
    import bpy
    b = b or Body()
    parts = [tube(b.torso_at, np.linspace(.78, 1.36, 40)), tube(b.neck_at, np.linspace(1.336, 1.46, 14))]
    for s in (1, -1):
        parts.append(tube(lambda t, z: b.leg_at(t, z, 0, s), np.linspace(.84, .08, 60)))
        parts.append(tube(lambda t, x: b.arm_at(t, x, 0, s), np.linspace(.09, .52, 36)))
    parts = [(v, outward(v, f)) for v, f in parts]
    v, f = mesh.join(parts)
    ob = mesh.make(name, v, f, mat)
    m = ob.modifiers.new("vox", "REMESH")
    m.mode, m.voxel_size, m.use_smooth_shade = "VOXEL", voxel, True
    m = ob.modifiers.new("smooth", "SMOOTH")
    m.factor, m.iterations = 0.5, 12
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)
    bpy.ops.object.convert(target="MESH")
    return bpy.context.view_layer.objects.active


def closest(ob):
    """返回 f(points) -> (带符号距离, 最近点, 法线)，衣服用来避免穿进身体。"""
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    me = ob.data
    t = BVHTree.FromPolygons([v.co[:] for v in me.vertices], [p.vertices[:] for p in me.polygons])

    def f(pts):
        d, q, n = [], [], []
        for p in np.asarray(pts, float):
            c, nn, _, dist = t.find_nearest(Vector(p))
            s = 1.0 if (Vector(p) - c).dot(nn) >= 0 else -1.0
            d.append(dist * s), q.append(c[:]), n.append(nn[:])
        return np.array(d), np.array(q), np.array(n)
    return f
