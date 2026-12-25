"""骨架、蒙皮、摆姿势。骨名用 Mixamo 那一套（游戏里的 Humanoid 映射认这套名字）。

权重的来路：先给素体人台做一次 Blender 自动权重，再按最近点搬到衣服上，最后在衣服自己的网格上抹匀。
这样任何部件只要贴着身体做，就能直接跟着动；头发、裙摆这类要飘的，由部件自己给 springs。
"""
import functools
import json
import math
import os

import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector
from mathutils.bvhtree import BVHTree

import body as B

PRE = "mixamorig:"
CORE = [("Hips", None), ("Spine", "Hips"), ("Spine1", "Spine"), ("Spine2", "Spine1"), ("Neck", "Spine2"), ("Head", "Neck")]
SIDE = [("Shoulder", "Spine2"), ("Arm", "Shoulder"), ("ForeArm", "Arm"), ("Hand", "ForeArm"),
        ("UpLeg", "Hips"), ("Leg", "UpLeg"), ("Foot", "Leg"), ("ToeBase", "Foot")]
NEXT = {"Hips": "Spine", "Spine": "Spine1", "Spine1": "Spine2", "Spine2": "Neck", "Neck": "Head", "Head": "HeadTop",
        "Shoulder": "Arm", "Arm": "ForeArm", "ForeArm": "Hand", "UpLeg": "Leg", "Leg": "Foot", "Foot": "ToeBase", "ToeBase": "ToeEnd"}


def bone(name):
    return PRE + name


def armature(b=None, fingers=None, extra=(), name="Armature"):
    """fingers: {'Index1': (x,y,z), ... 'Index4': 指尖}（左手，米）。extra: [(名字, 父骨全名, 头, 尾)]。"""
    b = b or B.Body()
    J = {k: Vector(v) for k, v in b.joints.items()}
    arm = bpy.data.armatures.new(name)
    ob = bpy.data.objects.new(name, arm)
    bpy.context.scene.collection.objects.link(ob)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.mode_set(mode="EDIT")
    E = arm.edit_bones

    def add(nm, head, tail, parent, up):
        e = E.new(bone(nm))
        e.head, e.tail = head, tail
        e.align_roll(Vector(up))
        if parent:
            e.parent = E[bone(parent)]
            e.use_connect = False
    for nm, par in CORE:
        add(nm, J[nm], J[NEXT[nm]], par, (0, -1, 0))
    for side, s in (("Left", 1), ("Right", -1)):
        m = lambda v: Vector((v[0] * s, v[1], v[2]))
        for nm, par in SIDE:
            head = m(J[nm])
            tail = m(J[NEXT[nm]]) if nm in NEXT else head + Vector((.08 * s, 0, 0))
            up = (0, 0, 1) if nm in ("Shoulder", "Arm", "ForeArm", "Hand") else (0, -1, 0)
            if nm in ("Foot", "ToeBase"):
                up = (0, 0, 1)
            add(side + nm, head, tail, par if par in ("Hips", "Spine2") else side + par, up)
        for f in ("Thumb", "Index", "Middle", "Ring", "Pinky"):
            if not fingers or f + "1" not in fingers:
                continue
            for k in (1, 2, 3):
                add(f"{side}Hand{f}{k}", m(fingers[f"{f}{k}"]), m(fingers[f"{f}{k + 1}"]),
                    side + "Hand" if k == 1 else f"{side}Hand{f}{k - 1}", (0, 0, 1))
    for nm, par, h, t in extra:
        e = E.new(nm)
        e.head, e.tail = h, t
        e.parent = E[par]
    bpy.ops.object.mode_set(mode="OBJECT")
    return ob


class Skin:
    """素体人台的自动权重，at(points) 取任意点的权重。"""

    def __init__(self, arm, b=None, voxel=0.008):
        b = b or B.Body()
        self.arm = arm
        man = B.mannequin(b, voxel=voxel, name="_skin_source")
        # 头也要有，不然下巴和头发底部会跟着脖子走
        bpy.ops.object.select_all(action="DESELECT")
        man.select_set(True)
        arm.select_set(True)
        bpy.context.view_layer.objects.active = arm
        # 飘动链贴着身体，参加自动权重会把腰胯的份额抢走：先请它们出去
        hang = [x for x in arm.data.bones if ":" not in x.name and x.use_deform]
        for x in hang:
            x.use_deform = False
        bpy.ops.object.parent_set(type="ARMATURE_AUTO")
        for x in hang:
            x.use_deform = True
        me = man.data
        self.names = [g.name for g in man.vertex_groups]
        W = np.zeros((len(me.vertices), len(self.names)))
        for v in me.vertices:
            for g in v.groups:
                W[v.index, g.group] = g.weight
        s = W.sum(1, keepdims=True)
        if (s < 1e-6).any():
            print("素体有", int((s < 1e-6).sum()), "个顶点没拿到权重")
        self.W = W / np.maximum(s, 1e-9)
        self.V = np.array([v.co[:] for v in me.vertices])
        me.calc_loop_triangles()
        self.T = np.array([t.vertices[:] for t in me.loop_triangles])
        self.bvh = BVHTree.FromPolygons(self.V.tolist(), self.T.tolist())
        bpy.data.objects.remove(man)

    def at(self, pts, only=None):
        pts = np.asarray(pts, float)
        out = np.zeros((len(pts), len(self.names)))
        for i, p in enumerate(pts):
            c, _, t, _ = self.bvh.find_nearest(Vector(p))
            ia, ib, ic = self.T[t]
            a, b, d = self.V[ia], self.V[ib], self.V[ic]
            v0, v1, v2 = b - a, d - a, np.array(c) - a
            d00, d01, d11, d20, d21 = v0 @ v0, v0 @ v1, v1 @ v1, v2 @ v0, v2 @ v1
            q = d00 * d11 - d01 * d01
            v = (d11 * d20 - d01 * d21) / q if q > 1e-18 else 0
            w = (d00 * d21 - d01 * d20) / q if q > 1e-18 else 0
            out[i] = self.W[ia] * (1 - v - w) + self.W[ib] * v + self.W[ic] * w
        out = np.clip(out, 0, None)
        if only:
            keep = np.array([any(n.endswith(k) for k in only) for n in self.names])
            z = out * keep
            bad = z.sum(1) < 1e-6
            z[bad] = out[bad]
            out = z
        return out / np.maximum(out.sum(1, keepdims=True), 1e-9)


def smooth(W, faces, n, rounds=6, keep=0.5, pin=None):
    """在网格上把权重抹匀。"""
    a, b = [], []
    for f in faces:
        for i in range(len(f)):
            a.append(f[i]), b.append(f[(i + 1) % len(f)])
    a, b = np.array(a + b), np.array(b + a)
    deg = np.maximum(np.bincount(a, minlength=n), 1)[:, None]
    for _ in range(rounds):
        s = np.zeros_like(W)
        np.add.at(s, a, W[b])
        X = W * keep + s / deg * (1 - keep)
        W = X if pin is None else np.where(pin[:, None], W, X)
    return W


def limit(W, k=4):
    idx = np.argsort(-W, axis=1)[:, k:]
    W = W.copy()
    np.put_along_axis(W, idx, 0, axis=1)
    W[W < .01] = 0
    return W / np.maximum(W.sum(1, keepdims=True), 1e-9)


def bind(ob, arm, W, names):
    """把权重矩阵写进顶点组并挂上骨架。W: (顶点数, 骨数)，names 是全名。"""
    W = limit(W)
    for j, n in enumerate(names):
        idx = np.nonzero(W[:, j] > 0)[0]
        if not len(idx):
            continue
        g = ob.vertex_groups.get(n) or ob.vertex_groups.new(name=n)
        for i in idx:
            g.add([int(i)], float(W[i, j]), "REPLACE")
    ob.parent = arm
    m = ob.modifiers.new("Armature", "ARMATURE")
    m.object = arm
    # 描边要在骨架之后算
    names_ = [x.name for x in ob.modifiers]
    if names_[0] != "Armature":
        bpy.context.view_layer.objects.active = ob
        ob.modifiers.move(len(ob.modifiers) - 1, 0)
    return ob


def bind_auto(ob, skin, rounds=6, only=None):
    V = np.array([v.co[:] for v in ob.data.vertices])
    F = [p.vertices[:] for p in ob.data.polygons]
    W = smooth(skin.at(V, only), F, len(V), rounds)
    return bind(ob, skin.arm, W, skin.names)


# ---- 姿势 ------------------------------------------------------------------------------------------
def turn(arm, name, axis, deg):
    """绕世界轴转一根骨头（在当前姿势基础上）。"""
    p = arm.pose.bones[bone(name)]
    bpy.context.view_layer.update()
    h = p.matrix.to_translation()
    R = Matrix.Rotation(math.radians(deg), 4, Vector(axis))
    p.matrix = Matrix.Translation(h) @ R @ Matrix.Translation(-h) @ p.matrix
    bpy.context.view_layer.update()


def rest(arm):
    for p in arm.pose.bones:
        p.matrix_basis = Matrix()
    bpy.context.view_layer.update()


X, Y, Z = (1, 0, 0), (0, 1, 0), (0, 0, 1)


@functools.lru_cache(1)
def motions():
    """游戏动作里抽出来的姿势 {名字: {"hips": 位移, "rot": {骨名: 相对 T 姿的旋转 wxyz}}}，由引擎导出。"""
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "poses.json")) as f:
        return json.load(f)


def spread(arm, least):
    """垂着的手臂往外张到至少 least 度（穿厚外套时用，不然袖子陷进衣身）；抬起来、收在胸前的手臂不动。
    引擎里 Figure 每帧在动作之后做同一件事，两边的算法要一致。"""
    at = lambda n: arm.pose.bones[bone(n)].matrix.to_translation()
    up = (at("Neck") - at("Spine1")).normalized()
    side = at("LeftArm") - at("RightArm")
    side = (side - up * side.dot(up)).normalized()
    front = side.cross(up)
    for s, w in (("Left", 1), ("Right", -1)):
        a, b, c = at(s + "Arm"), at(s + "ForeArm"), at(s + "Hand")
        t = min(max((-(c - a).dot(up) / ((b - a).length + (c - b).length) - .55) / .3, 0), 1)       # 手垂到底是 1
        d = b - a
        gap = least - math.degrees(math.atan2(d.dot(side) * w, -d.dot(up)))
        more = .5 * (gap + math.hypot(gap, 4)) * t * t * (3 - 2 * t)
        if more > .05:
            turn(arm, s + "Arm", front, more * w)


def motion(arm, kind):
    d, done = motions()[kind], {}

    def turned(b):
        if b.name not in done:
            r, q = b.matrix_local.to_3x3(), d["rot"].get(b.name.replace(PRE, ""))
            follow = turned(b.parent) @ b.parent.matrix_local.to_3x3().inverted() @ r if b.parent else r
            now = Quaternion(q).to_matrix() @ r if q else follow
            m = (follow.inverted() @ now).to_4x4()
            if b.name == bone("Hips"):
                m.translation = r.inverted() @ Vector(d["hips"])
            arm.pose.bones[b.name].matrix_basis = m
            done[b.name] = now
        return done[b.name]
    for b in arm.data.bones:
        turned(b)
    bpy.context.view_layer.update()
    if arm.get("arms"):
        spread(arm, arm["arms"])


def pose(arm, kind, arms=None):
    """stand 垂手站；sheet 照设定图站，手臂收得更拢、两脚并近；open 手臂张开一些，袖子和衣身分得开；walk、run、sit、up（举手）、bow；或者 poses.json 里的游戏动作（idle、walk0–3、run0–3……）。"""
    rest(arm)
    if kind in motions():
        return motion(arm, kind)
    if kind == "tpose":
        return
    down = {"stand": 64, "sheet": 67, "open": 34, "walk": 66, "run": 58, "sit": 62, "up": 66, "bow": 66}[kind]
    shoulder, down, fore, *leg = arms if arms and kind == "sheet" else (7, down, 4)     # 设定图里手臂张开多少各人不一样：肩、上臂、小臂各往里转几度；第四个数是两腿往里并几度，负的是分开
    leg = leg[0] if leg else 2.4
    if kind == "sheet":
        for s, k in (("Left", 1), ("Right", -1)):
            turn(arm, s + "UpLeg", Y, leg * k)
            turn(arm, s + "Foot", Y, -leg * k)
    for s, k in (("Left", 1), ("Right", -1)):
        turn(arm, s + "Shoulder", Y, shoulder * k)
        turn(arm, s + "Arm", Y, down * k)
        turn(arm, s + "ForeArm", Y, fore * k)
    if kind in ("walk", "run"):
        a = 24 if kind == "walk" else 42
        turn(arm, "LeftUpLeg", X, -a)
        turn(arm, "LeftLeg", X, a * .4)
        turn(arm, "RightUpLeg", X, a * .75)
        turn(arm, "RightLeg", X, a * (.7 if kind == "walk" else 1.6))
        turn(arm, "RightFoot", X, 12)
        turn(arm, "LeftArm", X, a * .9)
        turn(arm, "RightArm", X, -a * .9)
        for s in ("Left", "Right"):
            turn(arm, s + "ForeArm", X, -14 if kind == "walk" else -78)
    if kind == "sit":
        for s in ("Left", "Right"):
            turn(arm, s + "UpLeg", X, -84)
            turn(arm, s + "Leg", X, 82)
            turn(arm, s + "Arm", X, -22)
            turn(arm, s + "ForeArm", X, -48)
    if kind == "up":
        turn(arm, "RightArm", Y, -(-150))
        turn(arm, "RightForeArm", X, -20)
    if kind == "bow":
        turn(arm, "Spine", X, 22)
        turn(arm, "Spine1", X, 12)
