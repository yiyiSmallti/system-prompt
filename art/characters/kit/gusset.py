"""腋下骨 armpit_l、armpit_r：抬手时把宽松衣服的袖窿往肩窝里收。

只有衬衫外面还套着外套的人才有。宽袖子的袖窿开在肩下十几二十厘米，抬手时那里的布只能跟胳膊或者跟身子，两头一扯就从手腕连到腰，张成一片蝠翼。这根骨头管袖窿底下那一圈布：
朝向取身子和上臂的正中间，胳膊越抬，离肩越近，布折进腋窝里。垂手（站姿）时它一点不动，衣服站着的样子不变。
引擎里每帧照同一条式子算（Scripts/World/FigureMotor.cs 的 Gusset），看片子的 art/motions/k/see.py 也是，三处要一致。"""
import bpy
import numpy as np
from mathutils import Matrix, Vector

NAMES = ("armpit_l", "armpit_r")
TIGHT = .062          # 收紧以后，袖窿到肩膀的距离按「半个夹角的正弦分之这么多」算（1.62 米的人，米）
MOST = .80            # 往那个距离收几成
WIDE, LOW = .115, .19 # 管多大一片：四周、往下（沿侧腰），米


def arc(a, b, k):
    """把方向 a 转到 b，只转 k 成。"""
    a, b = a / np.linalg.norm(a), b / np.linalg.norm(b)
    ax = np.cross(a, b); s = np.linalg.norm(ax); th = np.arctan2(s, a @ b) * k
    if s < 1e-6:
        return np.eye(3)
    x, y, z = ax / s; K = np.array([[0, -z, y], [z, 0, -x], [-y, x, 0]])
    return np.eye(3) + np.sin(th) * K + (1 - np.cos(th)) * K @ K


def place(torso, shoulder, along, g):
    """站姿里的点搬到姿势里：4×4。torso 3×3 胸口的朝向（站姿是单位阵），shoulder 上臂根在哪，along 上臂指向；g 见 find。"""
    d = torso.T @ along; d = d / np.linalg.norm(d); o = np.asarray(g["o"]); r = np.linalg.norm(o)
    half = np.arccos(np.clip(-d[2], -1, 1)) / 2
    want = min(r, g["tight"] / max(np.sin(half), .05)); was = min(r, g["tight"] / max(np.sin(np.arccos(np.clip(-g["d"][2], -1, 1)) / 2), .05))
    s = 1 + (want - was) / r * MOST; s = min(1., s)
    R = torso @ arc(np.asarray(g["d"]), d, .5); T = np.eye(4)
    T[:3, :3] = R; T[:3, 3] = np.asarray(shoulder) + R @ (o * (s - 1)) - R @ np.asarray(g["s"])
    return T


def posed(arm, g):
    m = lambda n: arm.pose.bones["mixamorig:" + n].matrix; side = "Left" if g["bone"].endswith("l") else "Right"
    chest = np.array((m("Spine2") @ arm.data.bones["mixamorig:Spine2"].matrix_local.inverted()).to_3x3())
    a, b = np.array(m(side + "Arm").to_translation()), np.array(m(side + "ForeArm").to_translation())
    return place(chest @ np.asarray(g["upright"]).T, a, b - a, g)


def apply(arm, parts, W, names, start, specs, look, R, moved, carry, regrip):
    """加两根骨头、分权重。改 parts、W、names，返回写进 json 的 gussets。"""
    size = look.body.height / 1.62
    col = lambda *k: [i for i, n in enumerate(names) if n.split(":")[-1] in k]
    cloth = []
    for a in range(start, len(parts)):
        x, y = W[a][:, col("LeftArm", "RightArm")].sum(1), W[a][:, col("Hips", "Spine", "Spine1", "Spine2", "LeftShoulder", "RightShoulder")].sum(1)
        if specs[parts[a].mat].kind in ("cloth", "leather") and ((x > .05) & (y > .05)).sum() >= 20:
            cloth.append(a)
    # 衬衫外面还套着有袖子的外套才要（slim.py 认的那件）：合身的衬衫、背心、披风袖窿本来就高，加了反而会鼓起来
    import slim
    if slim.COAT is None:
        return []
    R.pose(arm, "stand"); bpy.context.view_layer.update()
    P = {a: carry(moved(arm, W[a], names), parts[a].v) for a in cloth}; out = []
    chest = np.array((arm.pose.bones["mixamorig:Spine2"].matrix @ arm.data.bones["mixamorig:Spine2"].matrix_local.inverted()).to_3x3())
    for k, (nm, side, sg) in enumerate(zip(NAMES, ("Left", "Right"), (1, -1))):
        S, E = (np.array(arm.pose.bones[f"mixamorig:{side}{b}"].matrix.to_translation()) for b in ("Arm", "ForeArm")); best = None
        for a in cloth:
            w = W[a][:, col(side + "Arm")].sum(1); ok = (w > .25) & (w < .75) & (P[a][:, 0] * sg > 0) & (P[a][:, 2] < S[2] - .03)
            if ok.sum() < 6:
                continue
            q = P[a][ok]; q = q[q[:, 2] <= np.percentile(q[:, 2], 15)].mean(0)
            if best is None or np.linalg.norm(q - S) > np.linalg.norm(best - S):
                best = q
        if best is None:
            continue
        d = (E - S) / np.linalg.norm(E - S)
        out.append(dict(bone=nm, s=S.tolist(), o=(best - S).tolist(), d=d.tolist(), upright=chest.tolist(), tight=TIGHT * size))
    # 分多少：手臂张开的姿势里量离袖窿多远，袖子和衣身才分得开
    R.pose(arm, "open"); bpy.context.view_layer.update()
    O = {a: carry(moved(arm, W[a], names), parts[a].v) for a in cloth}
    share = {a: np.zeros((len(W[a]), len(out))) for a in cloth}
    for k, g in enumerate(out):
        c = np.array(g["s"]) + np.array(g["o"]); H = posed(arm, g); c = H[:3, :3] @ c + H[:3, 3]
        for a in cloth:
            r = O[a] - c; z = np.where(r[:, 2] < 0, r[:, 2] / LOW, r[:, 2] / WIDE); t = np.sqrt((r[:, 0] / WIDE) ** 2 + (r[:, 1] / (WIDE * 1.15)) ** 2 + z ** 2) / size
            t = np.clip(1 - np.clip(t - .12, 0, None) / .88, 0, 1); share[a][:, k] = .92 * t * t * (3 - 2 * t)
    R.rest(arm); bpy.context.view_layer.objects.active = arm; bpy.ops.object.mode_set(mode="EDIT")
    for g in out:
        e = arm.data.edit_bones.new(g["bone"]); e.head = arm.data.edit_bones["mixamorig:" + ("Left" if g["bone"].endswith("l") else "Right") + "Arm"].head.copy(); e.tail = e.head + Vector((0, 0, -.05)); e.parent = arm.data.edit_bones["mixamorig:Spine2"]
    bpy.ops.object.mode_set(mode="OBJECT"); old = {a: W[a] for a in cloth}; n = len(names); names += [g["bone"] for g in out]
    for a in range(len(W)):
        W[a] = np.pad(W[a], ((0, 0), (0, len(out))))
    for a in cloth:
        s = share[a]; s = s / np.maximum(s.sum(1, keepdims=True), 1); W[a][:, :n] *= 1 - s.sum(1, keepdims=True); W[a][:, n:] = s; W[a] = R.limit(W[a])
    # 站姿里的样子不变：骨头先摆到站姿该在的地方（站姿的映射是单位阵 → 从 T 姿看就是 T 姿映射的逆）
    R.rest(arm); bpy.context.view_layer.update(); rest = [posed(arm, g) for g in out]
    R.pose(arm, "stand"); bpy.context.view_layer.update()
    for g, m0 in zip(out, rest):
        arm.pose.bones[g["bone"]].matrix = Matrix((posed(arm, g) @ np.linalg.inv(m0)).tolist()) @ arm.data.bones[g["bone"]].matrix_local
    bpy.context.view_layer.update(); keep = [p.matrix.copy() for p in arm.pose.bones]
    for a in cloth:
        regrip(arm, parts, W, names, a, np.pad(old[a], ((0, 0), (0, len(out)))))
        for p, m in zip(arm.pose.bones, keep):      # regrip 会把骨架放回 T 姿，下一件还要站姿
            p.matrix = m; bpy.context.view_layer.update()
    R.rest(arm); g0 = [dict(bone=g["bone"], shoulder=[round(float(v), 5) for v in g["s"]], hem=[round(float(v), 5) for v in g["o"]], along=[round(float(v), 5) for v in g["d"]], tight=round(float(g["tight"]), 5), most=MOST) for g in out]
    print("腋下骨：", {g["bone"]: f"袖窿在肩下 {np.linalg.norm(g['hem']) * 100:.0f} 厘米" for g in g0}, flush=True); return g0


def follow(arm, gussets):
    """出图时摆好姿势以后调一次：腋下骨照引擎的算法摆到位（引擎里每帧自己算）。不调的话袖窿那圈布还停在 T 姿，腋下全是假的碎褶。gussets 是 res["gussets"]。"""
    bpy.context.view_layer.update()
    m, back = (lambda n: arm.pose.bones["mixamorig:" + n].matrix), (lambda n: arm.data.bones["mixamorig:" + n])
    chest = np.array((m("Spine2") @ back("Spine2").matrix_local.inverted()).to_3x3())
    for q in gussets:
        g, s = dict(o=q["hem"], d=q["along"], s=[0, 0, 0], tight=q["tight"]), "Left" if q["bone"].endswith("l") else "Right"
        A, E = (np.array(m(s + n).to_translation()) for n in ("Arm", "ForeArm"))
        A0, E0 = (np.array(back(s + n).head_local) for n in ("Arm", "ForeArm"))
        H = place(chest, A, E - A, g) @ np.linalg.inv(place(np.eye(3), A0, E0 - A0, g))
        arm.pose.bones[q["bone"]].matrix = Matrix(H.tolist()) @ arm.data.bones[q["bone"]].matrix_local
    bpy.context.view_layer.update()
