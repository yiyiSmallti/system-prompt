"""把一个人的全部部件装成能进游戏的模型：骨架（手指、飘动链）、蒙皮、表情、顶点色、减面版，导出 FBX、json、贴图。

    look = Look("player_female", parts, mats, fingers=..., style=...)
    p = assemble(look)          # Blender 场景里得到 Armature 和 Face / Hair / Body
    export(p, "<…>/Resources/World/People/player_female")

json 的字段说明见 README.md「人物资产格式」。头发丝、毛线（Look.strands）另写在 Resources/World/Strands/<名字>/，布的织纹在 Resources/World/Weave/，大家共用。
"""
import json
import os
import shutil
from dataclasses import dataclass, field, replace

import numpy as np

import bpy
import body as B
import face as FC
import mesh
import parts as PT
import rig as R
import shape as SH
import stage

KINDS = {"skin", "face", "eye", "hair", "cloth", "leather", "metal", "flat"}
BASE_INK = 0.0011
# 飘动链的手感：按名字开头取
FEEL = {
    "hair": dict(kind="hair", stiff=.62, drag=.42, gravity=.18, radius=.012, limit=38),
    "bang": dict(kind="hair", stiff=.80, drag=.50, gravity=.08, radius=.008, limit=18),
    "side": dict(kind="hair", stiff=.58, drag=.40, gravity=.22, radius=.010, limit=34),
    "ahoge": dict(kind="hair", stiff=.55, drag=.22, gravity=.02, radius=.004, limit=45),
    "skirt": dict(kind="skirt", stiff=.50, drag=.45, gravity=.35, radius=.022, limit=48),
    "hem": dict(kind="coat", stiff=.60, drag=.50, gravity=.35, radius=.022, limit=32),
    "bow": dict(kind="ribbon", stiff=.60, drag=.38, gravity=.25, radius=.008, limit=36),
}
FACES = {
    "neutral": {}, "smile": {"Smile": .85, "BrowUp": .15}, "grin": {"Grin": .8, "BrowUp": .2}, "pout": {"Pout": 1, "BrowAngry": .35},
    "scared": {"Wide": .8, "BrowSad": .8, "O": .25}, "sleepy": {"Sleepy": 1, "BrowSad": .2}, "concerned": {"BrowSad": .9, "Ajar": .9},
    "hurt": {"Blink": .75, "BrowSad": .9, "I": .5}, "down": {"Sleepy": .45, "BrowSad": .75, "Frown": .6}, "think": {"BrowAngry": .25, "Sleepy": .2, "Frown": .2},
    "surprised": {"Wide": 1, "BrowUp": .9, "Surprised": .8}, "angry": {"Angry": .9, "BrowAngry": 1, "Frown": .7},
    "shy": {"Sleepy": .3, "BrowSad": .45, "Smile": .35}, "laugh": {"BlinkSmile": 1, "Grin": 1, "BrowUp": .4},
    "happy": {"Smile": 1, "BlinkSmile": .3, "BrowUp": .35}, "gentle": {"Smile": .5, "Sleepy": .22, "BrowUp": .1}, "smug": {"Smile": .75, "Sleepy": .4, "BrowUp": .5},
    "excited": {"Wide": .5, "Grin": .9, "BrowUp": .6}, "cry": {"Blink": .8, "BrowSad": 1, "Frown": .8, "Ajar": .35}, "plead": {"Wide": .35, "BrowSad": 1, "Ajar": .25},
    "dizzy": {"Sleepy": .85, "BrowSad": .7, "O": .4}, "sigh": {"Blink": .65, "BrowSad": .4, "Ajar": .5}, "relief": {"BlinkSmile": .85, "Smile": .6, "BrowSad": .25},
    "asleep": {"Blink": 1}, "focus": {"BrowAngry": .4, "Sleepy": .12}, "stiff": {"Smile": .8, "BrowSad": .3, "Wide": .25}, "distant": {"Sleepy": .35, "BrowSad": .15},
    "glasses": {"Smile": .3, "Sleepy": .15, "BrowAngry": .1},
}


@dataclass
class Look:
    name: str
    parts: list
    mats: dict
    fingers: dict = None
    style: FC.Style = field(default_factory=FC.Style)
    body: B.Body = field(default_factory=B.Body)
    sex: str = "f"
    tags: tuple = ()
    variants: list = field(default_factory=list)
    colliders: list = None
    face: bool = True                 # 自动带上脸
    shape: SH.Shape = None            # 体型；不给就是母版
    cull: bool = True                 # 去掉被外衣完全盖住的面
    solid: tuple = ()                 # 这几件不剪藏面：草帽檐、贴袋这种薄片偶尔被误认成藏着的，剪出缺口
    arms: float = 0                   # 垂手时上臂至少离开身体多少度，厚外套用；游戏动作里每帧补上
    ride: tuple = ()                  # ((外层, 里层, 从多高开始, 到多高全跟), …)：下摆跟着里面那件走，如开衫跟裙子
    strands: dict = None              # {部件名的开头: splat.Style / yarn.Knit}：这几件表面长高斯细丝，见 kit/splat.py
    tuck: tuple = ()                  # ((里层, 外层[, 塞进裙腰的高度[, 至少隔多远]]), …)：盖在里面的部分按动作往里收，不会顶出外衣，如衬衫在开衫里


# ---- 表情 ------------------------------------------------------------------------------------------
def facing(p):
    """眼白、牙齿这些单层面片朝后的翻过来：Blender 里两面都画看不出来，引擎里只画正面，会空一块。"""
    n = p.normals if p.normals is not None else PT.normals(p.v, p.f)
    if n[:, 1].mean() <= 0:
        return p
    return replace(p, f=[list(q)[::-1] for q in p.f], normals=-np.asarray(n))


def face_with_shapes(st):
    """脸的部件和每个表情的顶点位移 {表情: [每个部件的 (n,3)]}。"""
    base = [facing(p) if p.name in ("face_sclera", "face_iris", "face_shine", "face_teeth") else p for p in stage.face_parts(st)]
    out = {}
    for k in FC.EXPR:
        q = stage.face_parts(st, k)
        ds = []
        for a, b in zip(base, q):
            if len(a.v) != len(b.v):
                raise ValueError(f"表情 {k} 的部件 {a.name} 顶点数变了：{len(a.v)} -> {len(b.v)}")
            ds.append(b.v - a.v)
        out[k] = ds
    return base, out


# ---- 骨架和权重 ---------------------------------------------------------------------------------------
def full(n):
    core = {x for x, _ in R.CORE} | {s + x for s in ("Left", "Right") for x, _ in R.SIDE}
    return n if n.startswith(R.PRE) else R.bone(n) if n in core or "Hand" in n else n


def chains(parts):
    out = {}
    for p in parts:
        for c in p.springs:
            pts = np.asarray(c["points"], float)
            if c["name"] in out:
                if np.abs(out[c["name"]]["points"] - pts).max() > 1e-6:
                    raise ValueError(f"飘动链 {c['name']} 在两个部件里位置不同")
                continue
            out[c["name"]] = dict(name=c["name"], parent=full(c["parent"]), points=pts, feel=c.get("feel"))
    return out


def chain_bones(ch):
    ex = []
    for c in ch.values():
        P, par = c["points"], c["parent"]
        c["bones"] = [f"{c['name']}_{i}" for i in range(len(P) - 1)]
        for i, b in enumerate(c["bones"]):
            ex.append((b, par, P[i], P[i + 1]))
            par = b
        d = P[-1] - P[-2]
        ex.append((c["name"] + "_end", par, P[-1], P[-1] + d / max(np.linalg.norm(d), 1e-9) * .01))
    return ex


def weights(p, skin, names):
    """一个部件对全部骨头的权重。"""
    ix = {n: i for i, n in enumerate(names)}
    W = np.zeros((len(p.v), len(names)))
    if p.bones:
        for k, w in p.bones.items():
            W[:, ix[full(k)]] += w
    else:
        w = R.smooth(skin.at(p.v, p.only), p.f, len(p.v), p.rounds)
        for j, n in enumerate(skin.names):
            W[:, ix[n]] = w[:, j]
    W /= np.maximum(W.sum(1, keepdims=True), 1e-9)
    if p.springs:
        S = np.zeros_like(W)
        for c in p.springs:
            for i, w in c["w"].items():
                S[:, ix[f"{c['name']}_{i}"]] += w
        t = np.clip(S.sum(1, keepdims=True), 0, None)
        S = np.where(t > 1, S / np.maximum(t, 1e-9), S)
        W = W * (1 - np.minimum(t, 1)) + S
    return R.limit(W)


# ---- 顶点色 ------------------------------------------------------------------------------------------
def twins(v, tol=6e-5):
    """叠在同一个位置的顶点（左右两半的中缝、袖窿、UV 接缝）归成一组，返回每个顶点的组号；没有叠着的返回 None。
    它们的位置和权重都要一模一样：差一点点，静止时漏针眼，一动就裂开一条缝。"""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    from scipy.spatial import cKDTree
    e = cKDTree(v).query_pairs(tol, output_type="ndarray")
    return connected_components(coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), (len(v),) * 2), directed=False)[1] if len(e) else None


def even(a, k):
    """每组取平均。"""
    if k is None:
        return a
    t = np.zeros((k.max() + 1, a.shape[1]))
    np.add.at(t, k, a)
    return (t / np.bincount(k)[:, None])[k]


def blur(a, p, rounds):
    """在网格上抹匀。叠在一起的顶点当成一个，抹过接缝两侧还是一样。"""
    k = twins(p.v, 1e-7)
    if k is None:
        return R.smooth(a, p.f, len(a), rounds)
    f = [[k[i] for i in q] for q in p.f]
    g = np.zeros((k.max() + 1, a.shape[1]))
    np.add.at(g, k, a)
    return R.smooth(g / np.bincount(k)[:, None], f, len(g), rounds)[k]


def occlusion(V, N, F, P, Pn, rays=40, reach=.10, seed=1):
    """V、N、F 是全身的网格，P、Pn 是要算的点。返回每点 0（全挡）–1（没挡），只看 reach 米以内。"""
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    t = BVHTree.FromPolygons(V.tolist(), F)
    k = np.arange(rays) + .5
    z = np.sqrt(1 - k / rays)                       # 余弦加权
    a = np.pi * (1 + 5 ** .5) * k + seed
    r = np.sqrt(1 - z * z)
    D = np.stack([r * np.cos(a), r * np.sin(a), z], -1)
    up = np.where(np.abs(Pn[:, 2:3]) < .9, [[0, 0, 1.]], [[1., 0, 0]])
    T = np.cross(up, Pn)
    T /= np.maximum(np.linalg.norm(T, axis=1, keepdims=True), 1e-9)
    U = np.cross(Pn, T)
    out = np.zeros(len(P))
    for i in range(len(P)):
        o = Vector(P[i] + Pn[i] * .0012)
        for d in D:
            w = T[i] * d[0] + U[i] * d[1] + Pn[i] * d[2]
            q = t.ray_cast(o, Vector(w), reach)
            out[i] += 1.0 if q[0] is None else (q[3] / reach) ** .5 * .8
    return out / rays


# ---- 几层衣服一起动 --------------------------------------------------------------------------------------
def moved(arm, W, names):
    """骨架当前姿势下每个顶点的 4×4 变换。"""
    bpy.context.view_layer.update()
    M = np.array([arm.pose.bones[n].matrix @ arm.data.bones[n].matrix_local.inverted() for n in names])
    return np.einsum("nb,bij->nij", W, M)


def carry(T, V):
    return np.einsum("nij,nj->ni", T[:, :3, :3], V) + T[:, :3, 3]


def index(parts, *names):
    return [next(i for i, p in enumerate(parts) if p.name == n) for n in names]


def ride(arm, parts, W, names, outer, inner, z0, z1, hold=True, pins=()):
    """外层在 z0 以下逐渐改用里层最近处的权重（连同飘动链），两层一起被腿顶开、一起飘，不会互相穿。z1 比 z0 高就是反过来，从 z0 往上逐渐跟。
    hold=False：两层本来在 T 姿里是贴着的，手臂放下来也要一直贴着，就不去保持原来站姿的样子。
    pins：((骨头, 点), …)，点（T 姿，米）附近 3 厘米的布全跟这根骨头，到 12 厘米外淡完。衣角上挂着流苏时用，坐下来衣角才不会和流苏分家。"""
    from scipy.spatial import cKDTree
    a, b = index(parts, outer, inner)
    R.pose(arm, "stand")
    P, Q = (carry(moved(arm, W[i], names), parts[i].v) for i in (a, b))
    d, ix = cKDTree(Q).query(P, 12)
    w = 1 / (d + .004) ** 2
    near = (W[b][ix] * w[..., None]).sum(1) / w.sum(1)[:, None]
    # 站姿和 T 姿里都低才是下摆，垂下来的袖口不算
    k = np.clip((z0 - (parts[a].v[:, 2] if z1 > z0 else np.maximum(P[:, 2], parts[a].v[:, 2]))) / (z0 - z1), 0, 1)
    k = (k * k * (3 - 2 * k))[:, None]
    soft = blur(W[a] * (1 - k) + near * k, parts[a], 3)
    g = np.clip(blur(k, parts[a], 3) * 8, 0, 1)                                 # 只抹下摆，上面的权重一点不动
    W0 = W[a]
    W[a] = R.limit(W0 * (1 - g) + soft * g)
    for bone, at in pins:
        u = np.clip((.12 - np.linalg.norm(parts[a].v - np.asarray(at, float), axis=1)) / .09, 0, 1)
        u = (u * u * (3 - 2 * u))[:, None]
        W[a] = R.limit(W[a] * (1 - u) + u * np.eye(len(names))[names.index(bone)])
    if hold:
        regrip(arm, parts, W, names, a, W0)
    else:
        R.rest(arm)


def regrip(arm, parts, W, names, a, old):
    """第 a 个部件的权重从 old 换成 W[a] 以后，把 T 姿的位置和法线反推一遍：站姿（当前姿势）里的样子一点不变。"""
    p = parts[a]
    was, now = moved(arm, old, names), moved(arm, W[a], names)
    P = carry(was, p.v)
    v = np.linalg.solve(now[:, :3, :3], (P - now[:, :3, 3])[..., None])[..., 0]
    n = p.normals if p.normals is not None else PT.normals(p.v, p.f)
    n = np.linalg.solve(was[:, :3, :3].transpose(0, 2, 1), np.asarray(n, float)[..., None])
    n = (now[:, :3, :3].transpose(0, 2, 1) @ n)[..., 0]
    R.rest(arm)
    parts[a] = replace(p, v=v, normals=n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12))


def outward(p, P):
    """每个顶点大致朝外的方向：法线在网格上抹开几厘米。衣服束进裙腰上面鼓出来的那圈，底面朝下，但它还是贴着外衣的。"""
    n = blur(PT.normals(P, p.f), p, 24)
    return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)


def sleeve(W, names):
    """每个顶点有几成跟着手臂走：衣身对衣身、袖子对袖子，靠它分开。"""
    return W[:, [n.endswith(("Arm", "Hand")) or "Hand" in n for n in names]].sum(1)


def beams(p, q, P, Q, Wp, Wq, names, reach=.10, m=14, back=.010):
    """里层的每个顶点朝外打一束射线（约 55 度的锥），逐条给出 (顶点号, 方向余弦, 碰到的点, 外层的面号, 距离, 这块布朝里 1 / 朝外 -1)。
    从往里一点的地方出发，里层已经顶出来几毫米也找得到自己该在哪块布下面；身上的点不认袖子，袖子上的点不认衣身。"""
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    a, b = sleeve(Wp, names), sleeve(Wq, names)
    b = np.array([b[f].mean() for f in q.f])
    tree = BVHTree.FromPolygons(Q.tolist(), q.f)
    N = outward(p, P)
    t = np.arange(m) + .5
    z, ang = 1 - t / m * .42, np.pi * (1 + 5 ** .5) * t
    D = np.stack([np.sqrt(1 - z * z) * np.cos(ang), np.sqrt(1 - z * z) * np.sin(ang), z], -1)
    for i, n in enumerate(N):
        x = np.cross([0, 0, 1.] if abs(n[2]) < .9 else [1., 0, 0], n)
        x /= max(np.linalg.norm(x), 1e-9)
        o = Vector(P[i] - n * back)
        for d, c in zip(D @ np.stack([x, np.cross(n, x), n]), z):
            h, f, j, gone = tree.ray_cast(o, Vector(d), reach)
            if h is not None and abs(a[i] - b[j]) < .6:
                yield i, c, np.array(h), j, gone, -1 if f.dot(Vector(d)) > 0 else 1


def share(arm, parts, W, names, inner, outer, m=14):
    """里层被外衣盖住的地方改用正上方那块外衣的权重：两层隔着的距离在任何姿势里都不变，手臂怎么动都不会互相穿。
    露在外面的地方照旧，中间慢慢过渡。谁盖着谁在手臂张开的姿势里看：垂着手时袖子内侧陷在身体里，找不到自己的那块布。"""
    a, b = index(parts, inner, outer)
    R.pose(arm, "open")
    P, Q = (carry(moved(arm, W[i], names), parts[i].v) for i in (a, b))
    k, tot, near = np.zeros(len(P)), np.zeros(len(P)), np.zeros_like(W[a])
    for i, c, h, j, gone, _ in beams(parts[a], parts[b], P, Q, W[a], W[b], names, m=m):
        r = parts[b].f[j]
        u = 1 / (np.linalg.norm(Q[r] - h, axis=1) + .001) ** 2
        g = c ** 6 / (gone + .004)
        near[i] += (W[b][r] * u[:, None]).sum(0) / u.sum() * g
        tot[i] += g
        k[i] += 1 / m
    has = tot > 0
    near[has] /= tot[has, None]
    k = np.clip((k - .35) / .45, 0, 1)
    k = blur((k * k * (3 - 2 * k))[:, None], parts[a], 6)
    mix = np.where(has[:, None], W[a] * (1 - k) + near * k, W[a])
    g = np.clip(k * 8, 0, 1)
    old = W[a]
    W[a] = even(R.limit(old * (1 - g) + blur(mix, parts[a], 4) * g), twins(parts[a].v))
    R.pose(arm, "stand")
    regrip(arm, parts, W, names, a, old)


SETTLE = ("stand", "idle", "idle_m", "walk0", "walk1", "walk2", "walk3", "run0", "run1", "run2", "run3", "sprint0", "sprint1", "guard", "item", "sit", "up")


def settle(arm, parts, W, names, inner, outer, low=None, gap=.004, rim=None, most=.03, poses=SETTLE, rounds=4, m=14, near=3):
    """里层收在外层里面：手臂张开时记住每个点是哪几块外衣盖着它，到每个姿势里量它跟这几块布的距离，不够 gap 就往里收。
    只跟盖着自己的那块比：手臂贴住身体时，离腰侧最近的是袖子，按最近的算会把衬衫往袖子里推。露在外面的部分不动，越靠近边缘收得越少。
    low 以下已经塞在裙腰里，也不动：往里收会从腰侧漏出一块。rim：肩头靠近外层的边（袖窿、领口）时间隙收到这么小，不然从边上看两层之间空一道。"""
    a, b = index(parts, inner, outer)
    p, q = parts[a], parts[b]
    R.pose(arm, "open")
    P, Q = (carry(moved(arm, W[i], names), parts[i].v) for i in (a, b))
    hits = [[] for _ in P]
    for i, c, _, j, gone, way in beams(p, q, P, Q, W[a], W[b], names, m=m):
        hits[i].append((gone / c, j, way))
    k = np.clip((np.array([len(h) for h in hits]) / m - .35) / .3, 0, 1)
    k = blur(k[:, None], p, 5)[:, 0]
    if rim is not None:
        t = blur(np.clip((np.array([len(h) for h in hits]) / m - .5) / .5, 0, 1)[:, None], p, 6)[:, 0]
        up = np.clip(PT.normals(p.v, p.f)[:, 2] / .5, 0, 1)                      # 只管朝上的肩头；腋下手臂一动就挤，照旧留足
        gap = rim + (gap - rim) * (1 - (1 - t ** 2) * blur(up[:, None], p, 4)[:, 0])
    if low is not None:
        t = np.clip((p.v[:, 2] - low) / .035, 0, 1)
        k = k * t * t * (3 - 2 * t)
    J, w, side = np.zeros((len(P), near), int), np.zeros((len(P), near)), np.ones((len(P), near))
    for i, h in enumerate(hits):
        for n, (d, j, way) in enumerate(sorted(h)[:near]):
            J[i, n], w[i, n], side[i, n] = j, 1 / (d + .002), way
    w /= np.maximum(w.sum(1, keepdims=True), 1e-9)
    ids = np.nonzero((k > .02) & (w.sum(1) > 0))[0]
    J, w, side, gap = J[ids], w[ids], side[ids], np.broadcast_to(gap, len(P))[ids][:, None]
    C = np.array([(f[0], f[1], f[2], f[-1]) for f in q.f])

    def cloth(Q):
        n = np.cross(Q[C[:, 2]] - Q[C[:, 0]], np.where((C[:, 3] == C[:, 2])[:, None], Q[C[:, 2]] - Q[C[:, 1]], Q[C[:, 3]] - Q[C[:, 1]]))
        return Q[C].mean(1), n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
    rigs = {}
    for name in poses:
        R.pose(arm, name)
        rigs[name] = moved(arm, W[a], names), *cloth(carry(moved(arm, W[b], names), q.v))
    R.rest(arm)
    move = np.zeros_like(p.v)

    def depth(name):
        T, mid, n = rigs[name]
        x = carry(T[ids], (p.v + move)[ids])
        n = n[J] * side[..., None]
        return T, n, ((x[:, None] - mid[J]) * n).sum(-1)
    before = sum(int(((w * depth(z)[2]).sum(1) < 0).sum()) for z in poses)
    for r in range(rounds):
        for name in poses:
            T, n, s = depth(name)
            push = (n * (np.clip(gap - s, 0, most) * w)[..., None]).sum(1) * k[ids, None]
            move[ids] += np.linalg.solve(T[ids, :3, :3], push[..., None])[..., 0]
        L = np.linalg.norm(move, axis=1, keepdims=True)
        move *= np.minimum(1, most / np.maximum(L, 1e-9))
        soft = blur(move, p, 3)
        keep = np.linalg.norm(soft, axis=1, keepdims=True) < np.linalg.norm(move, axis=1, keepdims=True)
        move = np.where(keep & (r < rounds - 1), move, soft)
    after = {z: ((w * depth(z)[2]).sum(1) < 0) for z in poses}
    parts[a] = replace(p, v=p.v + move, normals=p.normals if p.normals is not None else PT.normals(p.v, p.f))
    print(f"{inner} 收进 {outer}：最多 {np.linalg.norm(move, axis=1).max() * 1000:.0f} 毫米，戳出 {before} -> {sum(int(x.sum()) for x in after.values())} 处",
          {z: int(x.sum()) for z, x in after.items() if x.any()}, flush=True)


# ---- 藏在里面的面 --------------------------------------------------------------------------------------
def skinned(arm, V, W, names):
    """按骨架当前的姿势算出蒙皮后的顶点。"""
    return carry(moved(arm, W, names), V)


def seen(arm, parts, W, names, test, coats, poses=("stand", "idle", "walk1", "run1", "run3", "sit", "up"), rays=36, margin=.022, shift=.045):
    """每个部件哪些面从外面看得见（任何一个姿势里，朝外的射线有一条能出去），再往里留 margin 米的余地。
    穿在里面看不见的布不要：省面，动起来也不会从外衣里戳出来。手臂张开时记住每个面是谁盖着它（
    coats 是能盖住别人的那几件，手和小件不算；只认穿在外面的那件，见 outside，开衫的衣身贴着自己的袖子就不算盖住），
    到别的姿势里跑到那一层外面去了就是戳穿，不算看得见。这样的面只认离法线 70 度以内的射线：从领口、前襟斜着望进去好几厘米深的布，
    看不看得见都没差别，留着反倒会在手臂一动时戳出来；动起来衣襟会挪开一点，站着看得见的地方往里 shift 米以内才可能露出来，更深的也是戳穿。
    镜头不会贴在脚底往上看，太陡的朝下的射线也不算；盖着的布从低处仰头 20 度以上才看得见的也不算。返回 [每面 bool]。"""
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import dijkstra
    from scipy.spatial import cKDTree
    k = np.arange(rays) + .5
    z = 1 - k / rays * .97
    a, r = np.pi * (1 + 5 ** .5) * k, np.sqrt(1 - z * z)
    D = np.stack([r * np.cos(a), r * np.sin(a), z], -1)
    D = D[np.random.default_rng(3).permutation(rays)]
    ofs = np.cumsum([0] + [len(p.v) for p in parts])
    F = [[i + o for i in q] for p, o in zip(parts, ofs) for q in p.f]
    V, WW = np.concatenate([p.v for p in parts]), np.concatenate(W)
    limb = sleeve(WW, names)
    ok = [np.zeros(len(p.f), bool) for p in parts]
    under = [np.full(len(p.f), -1) for p in parts]                              # 盖着它的是哪一面（全身的面号）
    side = [np.zeros(len(p.f)) for p in parts]                                  # 那一面朝外 1，朝里（里子）-1
    who = np.concatenate([np.full(len(p.f), i) for i, p in enumerate(parts)])
    lids = np.nonzero(np.isin(who, coats))[0]

    def over(lid, o, n, i, most=.30):
        """沿法线往外，依次碰到哪些衣服的面（不含自己）。"""
        out, left = [], most
        for _ in range(12):
            to, _n, k, gone = lid.ray_cast(o, n, left)
            if k is None:
                break
            if who[lids[k]] != i:
                out.append(lids[k])
            o, left = to + n * .0005, left - gone - .0005
        return out

    def outside(lid, P, fc, fn):
        """哪件穿在哪件外面：谁有更大的一片贴身被对方盖着，谁就在里面。返回 {里: {外, …}}。"""
        n = len(parts)
        size = np.array([np.linalg.norm(np.cross(P[q[1]] - P[q[0]], P[q[-1]] - P[q[0]])) for q in F])
        c = np.zeros((n, n))
        for i in set(test) | set(coats):
            ids = np.nonzero(who == i)[0]
            ids = ids[::max(1, len(ids) // 500)]
            for j in ids:
                h = over(lid, Vector(fc[j] + fn[j] * .0015), Vector(fn[j]), i, .10)
                if h:
                    c[i, who[h[0]]] += size[j] / size[ids].sum()
        return {i: {k for k in coats if c[i, k] > c[k, i]} for i in test}
    for name in (("open",) if len(lids) else ()) + tuple(poses):
        R.pose(arm, name)
        P = skinned(arm, V, WW, names)
        tree = BVHTree.FromPolygons(P.tolist(), F)
        lid = BVHTree.FromPolygons(P.tolist(), [F[k] for k in lids]) if name == "open" else None
        fc = np.array([P[q].mean(0) for q in F])
        fn = np.array([np.cross(P[q[1]] - P[q[0]], P[q[2]] - P[q[0]]) for q in F])
        fn /= np.maximum(np.linalg.norm(fn, axis=1, keepdims=True), 1e-14)
        if lid is not None:
            above = outside(lid, P, fc, fn)
        for i in test:
            Q = P[ofs[i]:ofs[i + 1]]
            for j in np.nonzero(~ok[i])[0]:
                q = Q[parts[i].f[j]]
                n = np.cross(q[1] - q[0], q[2] - q[0]) + (np.cross(q[2] - q[0], q[3] - q[0]) if len(q) > 3 else 0)
                m = np.linalg.norm(n)
                if m < 1e-14:
                    continue
                n /= m
                t = np.cross([0, 0, 1.] if abs(n[2]) < .9 else [1., 0, 0], n)
                t /= np.linalg.norm(t)
                o, B_ = Vector(q.mean(0) + n * .0015), np.stack([t, np.cross(n, t), n])
                if lid is not None:
                    arm_ = limb[ofs[i] + np.array(parts[i].f[j])].mean()
                    h = under[i][j] = next((h for h in over(lid, Vector(q.mean(0) - n * .010), Vector(n), i) if who[h] in above[i] and abs(limb[F[h]].mean() - arm_) < .6), -1)
                    side[i][j] = np.sign(fn[h] @ n) if h >= 0 else 0
                    continue
                if under[i][j] >= 0:
                    h = under[i][j]
                    if (fc[h] - q.mean(0)) @ fn[h] * side[i][j] < .002:          # 跑到那一层外面去了
                        continue
                for d in (D if under[i][j] < 0 else D[D[:, 2] > .34]) @ B_:
                    if o.z + d[2] / max(np.hypot(d[0], d[1]), 1e-6) * .8 < .2 or under[i][j] >= 0 and d[2] < -.34:
                        continue
                    if tree.ray_cast(o, Vector(d))[0] is None:
                        ok[i][j] = True
                        break
        if name == poses[0]:
            still = [k.copy() for k in ok]
    R.rest(arm)
    for i in test:
        p = parts[i]
        if p.name.startswith("hand"):
            ok[i] |= under[i] < 0                                               # 手会摆各种手势，只剪袖口里面的
        if ok[i].all() or not ok[i].any():
            continue
        e = np.array([(q[j], q[(j + 1) % len(q)]) for q in p.f for j in range(len(q))])
        near = cKDTree(p.v).query_pairs(2e-5, output_type="ndarray")            # UV 接缝两侧接上
        e = np.concatenate([e, near]) if len(near) else e
        g = coo_matrix((np.linalg.norm(p.v[e[:, 0]] - p.v[e[:, 1]], axis=1) + 1e-7, (e[:, 0], e[:, 1])), (len(p.v),) * 2).tocsr()

        def around(faces, far):
            src = np.unique(np.concatenate([p.f[j] for j in np.nonzero(faces)[0]]))
            d = dijkstra(g, directed=False, indices=src, min_only=True, limit=far)
            return np.array([min(d[q]) <= far for q in p.f])
        if len(lids) and still[i].any():
            ok[i] &= (under[i] < 0) | around(still[i], shift)
        ok[i] = around(ok[i], margin)
    return ok


def trim(p, w, keep):
    """只留 keep 的面，用不着的顶点一起去掉。返回 (部件, 权重)。"""
    f = [q for q, k in zip(p.f, keep) if k]
    ids = np.unique(np.concatenate(f)) if f else np.zeros(0, int)
    new = np.full(len(p.v), -1)
    new[ids] = np.arange(len(ids))
    cut = lambda a: None if a is None else np.asarray(a)[ids]
    q = replace(p, v=p.v[ids], f=[[int(new[i]) for i in x] for x in f], uv=cut(p.uv), normals=cut(p.normals),
                bones=None if p.bones is None else {k: v[ids] for k, v in p.bones.items()},
                springs=[{**c, "w": {k: v[ids] for k, v in c["w"].items()}} for c in p.springs])
    for k in ("thin", "gloss", "dim", "inner", "cloth", "drawn"):
        if getattr(p, k, None) is not None:
            setattr(q, k, cut(getattr(p, k)))
    return q, w[ids]


# ---- 组装 --------------------------------------------------------------------------------------------
GROUP = {"face": "Face", "eye": "Face", "hair": "Hair"}


def group_of(p, m):
    if p.name.startswith(("face_", "ear")):
        return "Face"
    return GROUP.get(m.kind, "Body")


def assemble(look, ao=True):
    """返回 dict：arm、obs {名字: 物体}、chains、mats（用到的材质，按槽顺序）。"""
    import look as LK
    LK.reset()
    parts, shapes, specs, fur = [], {}, dict(look.mats), {}
    if look.strands:                                                                 # 丝记的是长在哪个三角形，按母版尺寸长就行；毛线会把针脚印进贴图，要在做材质之前
        import splat
        fur = splat.grow(look.parts, specs, look.strands)
    if look.face:
        fp, shapes = face_with_shapes(look.style)
        parts += fp
        tex = os.path.join(bpy.app.tempdir, "face_tex")
        specs = {**stage.face_mats(tex, look.style), **specs}
    n_face = len(parts)
    parts += look.parts
    ch = chains(parts)
    arm = R.armature(look.body, look.fingers, chain_bones(ch), name="Armature")
    arm["arms"] = float(look.arms)
    skin = R.Skin(arm, look.body)
    names = [b.name for b in arm.data.bones]
    same = [None if i < n_face else twins(p.v) for i, p in enumerate(parts)]     # 脸有表情位移，自己管
    W = [even(weights(p, skin, names), k) for p, k in zip(parts, same)]
    parts = [p if k is None else replace(p, v=even(p.v, k)) for p, k in zip(parts, same)]
    # 法线先算好：剪掉藏着的面以后边上的法线才不会歪
    parts = [p if p.normals is not None else replace(p, normals=PT.normals(p.v, p.f)) for p in parts]
    import slim
    slim.apply(arm, parts, W, names, n_face, specs, skin, R, moved, carry, regrip, blur, look.tuck)                     # 宽外套收身
    for q in look.ride:
        ride(arm, parts, W, names, *q)
    for inner, outer, *low in look.tuck:
        if not parts[index(parts, inner)[0]].springs:
            share(arm, parts, W, names, inner, outer)
        settle(arm, parts, W, names, inner, outer, *low)
    look = replace(look)
    fit = SH.Fit(look.shape, look.body) if look.shape and look.shape != SH.Shape() else None
    if fit:
        # 法线也在剪面之前转到新体型上
        own = {b: c["parent"] for c in ch.values() for b in c["bones"] + [c["name"] + "_end"]}
        for b in own:                                                                # 接在别的链子上的链（衣摆角上的流苏），跟到身体的骨头为止
            while own[b] in own:
                own[b] = own[own[b]]
        parts = [replace(p, normals=fit.move(p, w, names, own)[1]) for p, w in zip(parts, W)]
    if look.cull:
        test = [i for i in range(n_face, len(parts)) if group_of(parts[i], specs[parts[i].mat]) == "Body" and not parts[i].name.startswith("gear_satchel") and parts[i].name not in look.solid]     # 硬壳书包的侧面是几片大三角，会被张开的袖子当成盖住剪掉
        area = [sum(np.linalg.norm(np.cross(p.v[q[1]] - p.v[q[0]], p.v[q[-1]] - p.v[q[0]])) for q in p.f) for p in parts]
        coats = [i for i in test if specs[parts[i].mat].kind in ("cloth", "leather") and area[i] > .04 and not parts[i].name.startswith("hand")]
        ok = seen(arm, parts, W, names, test, coats)
        was = {p.name: PT.tris([p]) for p in parts}
        for i in test:
            if ok[i].any() and not ok[i].all():
                if parts[i].name in fur:
                    import strands
                    fur[parts[i].name] = strands.trim(fur[parts[i].name], parts[i].f, ok[i])
                parts[i], W[i] = trim(parts[i], W[i], ok[i])
        gone = [i for i in test if not ok[i].any()]
        parts, W = [p for i, p in enumerate(parts) if i not in gone], [w for i, w in enumerate(W) if i not in gone]
        now = {p.name: PT.tris([p]) for p in parts}
        print("去掉藏在里面的三角面：", {k: n - now.get(k, 0) for k, n in was.items() if n != now.get(k, 0)}, flush=True)
    if fit:
        # 权重在母版上算，再把顶点、关节、飘动链搬到新体型，骨架按新关节重建
        for i, p in enumerate(parts):
            if i < n_face:
                for ds in shapes.values():
                    ds[i] = ds[i] * look.shape.head
            parts[i] = replace(p, v=fit.verts(p.v, W[i], names, own))
        for c in ch.values():
            c["points"] = fit.points(c["points"], own.get(c["parent"], c["parent"]))
        look.fingers, look.body = fit.fingers(look.fingers), fit.body()
        bpy.data.objects.remove(arm)
        arm = R.armature(look.body, look.fingers, chain_bones(ch), name="Armature")
        arm["arms"] = float(look.arms)
    import gusset
    pits = gusset.apply(arm, parts, W, names, n_face, specs, look, R, moved, carry, regrip)      # 腋下骨，抬手时把袖窿收进肩窝
    N = [p.normals for p in parts]
    V, F = mesh.join([(p.v, p.f) for p in parts])
    shade = occlusion(V, None, F, V, np.concatenate(N)) if ao else np.ones(len(V))
    ofs = np.cumsum([0] + [len(p.v) for p in parts])
    used = {}
    for p in parts:
        m = used.setdefault(p.mat, dict(spec=specs[p.mat], ink=0, color=p.ink_color))
        m["ink"] = max(m["ink"], p.ink)
    bl = PT.materials({k: specs[k] for k in used})
    tone = [_bias(shade[ofs[i]:ofs[i + 1]], p, specs) for i, p in enumerate(parts)]
    obs, res = {}, dict(arm=arm, chains=ch, used=used, look=look, names=names, skin=skin, specs=specs, parts=parts, W=W, gussets=pits, tone=tone, fur=fur)
    for g in ("Face", "Hair", "Body"):
        idx = [i for i, p in enumerate(parts) if group_of(p, specs[p.mat]) == g]
        if not idx:
            continue
        v, f = mesh.join([(parts[i].v, parts[i].f) for i in idx])
        uv = np.concatenate([parts[i].uv if parts[i].uv is not None else np.zeros((len(parts[i].v), 2)) for i in idx])
        slots = []
        for i in idx:
            if parts[i].mat not in slots:
                slots.append(parts[i].mat)
        ob = mesh.make(g, v, f, [bl[k] for k in slots], uv=uv)
        me = ob.data
        if len(me.polygons) != len(f):
            raise ValueError(f"{g} 有 {len(f) - len(me.polygons)} 个坏面，被 Blender 丢掉了")
        me.polygons.foreach_set("material_index", np.concatenate([np.full(len(parts[i].f), slots.index(parts[i].mat)) for i in idx]).astype("i4"))
        col = np.ones((len(v), 4))
        col[:, 0] = np.concatenate([_ink_of(parts[i], used) for i in idx])
        col[:, 1] = np.concatenate([np.maximum(tone[i], .5 + .5 * _opt(parts[i], "drawn", 0.) if parts[i].drawn is not None else 0) for i in idx])
        col[:, 2] = np.concatenate([_opt(parts[i], "inner", 0.) if specs[parts[i].mat].blend == "cutout" else _opt(parts[i], "gloss", 1.0) for i in idx])
        col[:, 3] = np.concatenate([_opt(parts[i], "dim", 1.0) for i in idx])
        if col[:, 3].min() < 1:
            me.attributes.new("sunk", "FLOAT", "POINT").data.foreach_set("value", (1 - col[:, 3]).astype("f4"))
        at = me.color_attributes.new("Col", "BYTE_COLOR", "POINT")
        at.data.foreach_set("color_srgb", col.ravel())
        if any(parts[i].cloth is not None for i in idx):                             # 第二套 UV：摊平的布上的位置，米
            li = np.empty(len(me.loops), "i4")
            me.loops.foreach_get("vertex_index", li)
            flat = np.concatenate([np.zeros((len(parts[i].v), 2)) if parts[i].cloth is None else np.asarray(parts[i].cloth) * [1, -1] for i in idx])
            me.uv_layers.new(name="cloth").data.foreach_set("uv", flat[li].astype("f4").ravel())
        me.normals_split_custom_set_from_vertices(np.concatenate([N[i] for i in idx]))
        R.bind(ob, arm, np.concatenate([W[i] for i in idx]), names)
        if g == "Face" and shapes:
            ob.shape_key_add(name="Basis")
            for k, ds in shapes.items():
                d = np.zeros_like(v)
                a = 0
                for i in idx:
                    n = len(parts[i].v)
                    if i < n_face:
                        d[a:a + n] = ds[i]
                    a += n
                if np.abs(d).max() < 1e-6:
                    print("表情", k, "没有任何位移")
                sk = ob.shape_key_add(name=k)
                sk.value = 0
                sk.data.foreach_set("co", (v + d).ravel())
        obs[g] = ob
        ob["slots"] = json.dumps(slots)
    res["obs"] = obs
    return res


def _opt(p, name, default):
    a = getattr(p, name, None)
    return np.full(len(p.v), default) if a is None else np.asarray(a, float)


def _ink_of(p, used):
    top = used[p.mat]["ink"]
    return _opt(p, "thin", 1.0) * (p.ink / top if top else 0)


def _bias(ao, p, specs):
    """遮挡换成影子倾向：0.5 中性，越小越容易进影子。脸和眼睛不用；发片自己记着被压住多深（dim），也不用。"""
    k = specs[p.mat].kind
    if p.name.startswith("face_") or k in ("eye", "flat", "face") or p.dim is not None:
        return np.full(len(ao), .5)
    return np.clip(.5 - np.clip(.62 - ao, 0, 1) * .62, 0, .5)


# ---- 导出 --------------------------------------------------------------------------------------------
def _unity(v):
    """Blender 世界坐标 -> Unity 世界坐标（面朝 +Z）。"""
    return [round(float(-v[0]), 5), round(float(v[2]), 5), round(float(-v[1]), 5)]


def grips(arm):
    """手指的几种手势：左手 15 节（拇指、食指、中指、无名指、小指各 3 节）相对父骨转多少，Unity 轴的四元数 xyzw 连着排。右手引擎里镜像。"""
    import hands as HD
    from mathutils import Quaternion
    if R.bone("LeftHandIndex1") not in arm.pose.bones:
        return []
    out = []
    for kind in ("relax", "fist"):
        R.rest(arm)
        HD.pose(arm, kind)
        bpy.context.view_layer.update()
        turns = []
        for f in ("Thumb", "Index", "Middle", "Ring", "Pinky"):
            was = Quaternion()
            for k in (1, 2, 3):
                b = arm.pose.bones[R.bone(f"LeftHand{f}{k}")]
                now = (b.matrix.to_3x3() @ b.bone.matrix_local.to_3x3().inverted()).to_quaternion()
                q = was.inverted() @ now
                turns += [round(x, 5) for x in (q.x, -q.z, q.y, q.w)]
                was = now
        out.append(dict(name=kind, turns=turns))
    R.rest(arm)
    return out


def default_colliders(b, limb=1.0):
    """limb 是腿的粗细（Shape.limb[1]）。"""
    J = b.joints
    k = b.height / 1.62
    up = lambda n, dy, dz: (0, J[n][1] + dy * k, J[n][2] + dz * k)
    out = [dict(bone="Head", at=up("Head", -.026, .075), r=.088 * k ** .5), dict(bone="Neck", at=up("Neck", -.003, .040), r=.040 * k),
           dict(bone="Spine2", at=up("Spine2", .002, .045), r=.105 * k), dict(bone="Spine1", at=up("Spine1", 0, .045), r=.100 * k),
           dict(bone="Hips", at=up("Hips", .002, .025), r=.118 * k)]
    for s, way in (("Left", 1), ("Right", -1)):
        m = lambda q: (q[0] * way, q[1], q[2])
        out.append(dict(bone=s + "Shoulder", at=m((J["Arm"][0] - .017 * k, J["Arm"][1], J["Arm"][2] - .010 * k)), r=.050 * k))
        out.append(dict(bone=s + "Arm", at=m(J["Arm"]), to=m(J["ForeArm"]), r=.040))
        out.append(dict(bone=s + "ForeArm", at=m(J["ForeArm"]), to=m(J["Hand"]), r=.036))
        out.append(dict(bone=s + "UpLeg", at=m((J["UpLeg"][0], J["UpLeg"][1], J["UpLeg"][2] - .07 * k)), to=m(J["Leg"]), r=max(.074 * k, .078 * max(limb, 1))))     # 腿的粗细不随身高缩，碰撞体也不能比腿细，不然跑起来大腿顶穿裙子
        out.append(dict(bone=s + "Leg", at=m(J["Leg"]), to=m(J["Foot"]), r=.050))
    return out


def torso(res, b):
    """胸、腰两段拿什么挡头发：照穿好衣服以后的样子量，各一根横着的胶囊。人是扁的，衣服又有厚度，拿身子里的一个球去挡，胸前两绺会陷进毛衣里。"""
    J, k = b.joints, b.height / 1.62
    spine = [res["names"].index(full(n)) for n in ("Spine", "Spine1", "Spine2")]

    bare = res["skin"]

    def on(p, w):                                                                 # 顶点，加上边上的几个点：减过面的布上顶点稀，3 厘米高的一圈里可能一个都没有
        v, ok = np.asarray(p.v, float), w[:, spine].sum(1) > .6
        e = np.array([(q[i - 1], q[i]) for q in p.f for i in range(len(q))])
        e = e[ok[e].all(1)] if len(e) else np.empty((0, 2), int)
        return np.concatenate([v[ok], *(v[e[:, 0]] * (1 - t) + v[e[:, 1]] * t for t in np.linspace(.1, .9, 9))])
    P = np.concatenate([on(p, w) for p, w in zip(res["parts"], res["W"]) if res["specs"][p.mat].kind != "hair" and not p.name.startswith(("gear", "headwear", "dragon")) and not p.name.endswith(("collar", "hood"))]       # 背着挎着的包、挂在背后的帽子和面具、小翼不算身子
                       + [bare.V[sum(bare.W[:, bare.names.index(q)] for q in bare.names if q.split(":")[-1].endswith(("Spine", "Spine1", "Spine2", "Shoulder", "Neck"))) > .6]])      # 外衣盖着的那层剪掉了，只剩前面一片时靠身子补上后面
    out, edge = [], np.linspace(-.145, .145, 16) * k
    for n in ("Spine2", "Spine1"):
        z = J[n][2] + .045 * k
        q = P[(np.abs(P[:, 2] - z) < .015 * k) & (np.abs(P[:, 0]) < edge[-1])]
        c = np.digitize(q[:, 0], edge) - 1
        mid = [i for i in range(4, 11) if (c == i).any()]
        if len(mid) < 4:
            raise ValueError(f"{res['look'].name}：{n} 那么高的地方没有衣服，量不出胸腰多厚")
        near, far = np.median([q[c == i, 1].min() for i in mid]), np.median([q[c == i, 1].max() for i in mid])
        r = (far - near) / 2
        x = np.abs(edge[:-1] + edge[1:]) / 2                                          # 往两边走，还有多厚：平的那一段多宽，胶囊就多长
        flat = [x[i] - np.sqrt(max(r * r - (np.ptp(q[c == i, 1]) / 2) ** 2, 0)) for i in range(15) if (c == i).any() and .055 * k < x[i] < .105 * k]
        half = max(np.median(flat), .01 * k)
        out.append(dict(bone=n, at=(-half, (near + far) / 2, z), to=(half, (near + far) / 2, z), r=r))
    return out


def lods(res, ratio=(.35, .10)):
    """减面版：Body_L1 保留材质，Body_L2 全身并成一张、每种材质一格颜色；镂空的头发在 L2 也留着自己的贴图，不然发尖会糊成方块。"""
    from PIL import Image
    obs, specs = res["obs"], res["specs"]
    keys = list(res["used"])
    cells = 8
    pal = Image.new("RGB", (cells * 8, cells * 8), "#808080")
    at = {}
    for i, k in enumerate(keys):
        m = specs[k]
        base = np.array([int(m.base[j:j + 2], 16) for j in (1, 3, 5)], float) / 255
        c = base
        if m.image:
            im = np.asarray(Image.open(m.image).convert("RGBA").resize((64, 64), Image.BOX), float) / 255
            w = im[..., 3:]
            if m.sheer:                                                              # 薄料子的 alpha 是透出底下多少
                im, w = im[..., :3] * (1 - w) + np.array([int(m.sheer[j:j + 2], 16) for j in (1, 3, 5)]) / 255 * w, np.ones_like(w)
            c = base * (im[..., :3] * w).sum((0, 1)) / max(w.sum(), 1e-6)
        x, y = i % cells, i // cells
        pal.paste(tuple(int(round(q * 255)) for q in c), (x * 8, y * 8, x * 8 + 8, y * 8 + 8))
        at[k] = ((x + .5) / cells, 1 - (y + .5) / cells)
    path = os.path.join(bpy.app.tempdir, res["look"].name + "_flat.png")
    pal.save(path)
    fm = bpy.data.materials.new("flat")
    out = {}

    def fewer(ob, q):
        bpy.context.view_layer.objects.active = ob
        d = ob.modifiers.new("dec", "DECIMATE")
        d.ratio = q
        d.use_collapse_triangulate = True
        while ob.modifiers[0].name != "dec":
            bpy.ops.object.modifier_move_up(modifier="dec")
        bpy.ops.object.modifier_apply(modifier="dec")
    for lv, q in enumerate(ratio, 1):
        src = [obs[k] for k in (("Body",) if lv == 1 else ("Face", "Hair", "Body")) if k in obs]
        bpy.ops.object.select_all(action="DESELECT")
        cp = []
        for o in src:
            c = o.copy()
            c.data = o.data.copy()
            bpy.context.scene.collection.objects.link(c)
            if c.data.shape_keys:
                c.shape_key_clear()
            c.select_set(True)
            cp.append(c)
            if lv == 2:
                slots = json.loads(o["slots"])
                me = c.data
                mi = np.empty(len(me.polygons), "i4")
                me.polygons.foreach_get("material_index", mi)
                lt = np.empty(len(me.polygons), "i4")
                me.polygons.foreach_get("loop_total", lt)
                cut = [k for k in slots if specs[k].blend == "cutout" and specs[k].kind == "hair"]
                own = np.array([slots[m] in cut for m in mi])[np.repeat(np.arange(len(mi)), lt)]
                was = np.empty(len(own) * 2, "f4")
                me.uv_layers[0].data.foreach_get("uv", was)
                uv = np.array([at[slots[m]] for m in mi])[np.repeat(np.arange(len(mi)), lt)]
                me.uv_layers[0].data.foreach_set("uv", np.where(own[:, None], was.reshape(-1, 2), uv).astype("f4").ravel())
                if "cloth" in me.uv_layers:
                    me.uv_layers.remove(me.uv_layers["cloth"])
                mats = {k: me.materials[slots.index(k)] for k in cut}
                me.materials.clear()
                for m in [fm, *mats.values()]:
                    me.materials.append(m)
                me.polygons.foreach_set("material_index", np.array([cut.index(slots[m]) + 1 if slots[m] in cut else 0 for m in mi], "i4"))
            fewer(c, max(q, .4) if lv == 2 and cut else q)
        bpy.context.view_layer.objects.active = cp[0]
        if len(cp) > 1:
            bpy.ops.object.join()
        ob = bpy.context.view_layer.objects.active
        ob.name = ob.data.name = f"Body_L{lv}"
        bpy.ops.object.vertex_group_limit_total(group_select_mode="ALL", limit=4)       # 减面时合并的点会攒下更多骨头
        bpy.ops.object.vertex_group_normalize_all(group_select_mode="ALL", lock_active=False)
        out[ob.name] = ob
    res["obs"].update(out)
    res["flat"] = path
    return out


def export(res, folder, with_lods=True):
    """写 <folder>/<look>.fbx、<look>.json、tex/*.png；folder 是 …/People/<look>，旁边的 …/Strands/<look>/ 放高斯丝，…/Weave/ 放织纹。"""
    import strands
    import weave
    world = os.path.dirname(os.path.dirname(os.path.abspath(folder)))
    look, arm, specs = res["look"], res["arm"], res["specs"]
    os.makedirs(folder + "/tex", exist_ok=True)
    if with_lods:
        lods(res)
    table, order = [], 0
    for k, u in res["used"].items():
        m = u["spec"]
        t = None
        if m.image:
            t = k
            shutil.copyfile(m.image, f"{folder}/tex/{k}.png")
        kind = m.kind if m.kind in KINDS else "cloth"
        if k.startswith("face_"):
            kind = "face" if k == "face_skin" else "eye" if k in ("face_sclera", "face_iris", "face_shine") else "flat"
        blend = m.blend or ("blend" if m.alpha else "opaque")
        order += blend == "blend"
        if m.weave and m.grain:
            os.makedirs(world + "/Weave", exist_ok=True)
            shutil.copyfile(weave.tile(m.weave), f"{world}/Weave/{m.weave}.png")
        hue, much, narrow = m.sheen or ("#FFFFFF", 0.0, 1.0)
        cloth = dict(sheer=m.sheer, weave=m.weave if m.grain else None, pitch=round(m.pitch * weave.THREADS, 6), grain=m.grain, sheen=hue, sheenPower=much, sheenNarrow=narrow, sheenAcross=m.along == "x")
        table.append(dict(name=k, kind=kind, tex=t, base=m.base, shade=m.base if m.kind == "flat" else m.shade, edge=m.edge, soft=m.soft,
                          ink=u["color"], inkWidth=round(u["ink"] / BASE_INK, 3), blend=blend, gloss=getattr(m, "gloss", 0.0), order=order if blend == "blend" else 0,
                          under=m.under, through=m.through, near=m.near, **(cloth if m.sheer or m.grain or m.sheen else {})))
    if with_lods:
        shutil.copyfile(res["flat"], folder + "/tex/flat.png")
        table.append(dict(name="flat", kind="cloth", tex="flat", base="#FFFFFF", shade="#B9AFCB", edge=.5, soft=.02, ink="#2A2230", inkWidth=0, blend="opaque", gloss=0, order=0))
    sp = []
    for c in res["chains"].values():
        feel = dict(next((v for k, v in FEEL.items() if c["name"].startswith(k)), FEEL["hair"]))
        feel.update(c["feel"] or {})
        sp.append(dict(name=c["name"], parent=c["parent"], bones=c["bones"], **feel))
    inv = {}
    col = []
    solid = {c["bone"]: c for c in torso(res, look.body)}
    for c in look.colliders or [solid.get(c["bone"], c) for c in default_colliders(look.body, look.shape.limb[1] if look.shape else 1)]:
        bn = full(c["bone"])
        # 骨头本地坐标在 Unity 里由导入后的变换决定，这里给世界坐标，读入时换算
        col.append(dict(bone=bn, world=_unity(c["at"]), to=_unity(c["to"]) if c.get("to") else None, radius=c["r"]))
    fur, hold = [], {}
    for p, w, tone in zip(res["parts"], res["W"], res["tone"]):                      # 同一种材质、同一种长法的几件一起画
        if p.name in res["fur"]:
            F = res["fur"][p.name]
            hold.setdefault((p.mat, F.st), []).append((F, p, w, tone))
    shutil.rmtree(f"{world}/Strands/{look.name}", ignore_errors=True)
    for (mat, _), group in hold.items():
        n = mat if mat not in [x["name"] for x in fur] else f"{mat}_{len(fur)}"
        fur.append(strands.save(n, mat, group, res["names"], f"{world}/Strands/{look.name}/{n}.bytes"))
    paints = []
    for i, v in enumerate(look.variants):                                            # 换色另画的贴图也拷过去
        put = []
        for q in v["set"]:
            q = dict(q)
            if q.pop("image", None):
                q["tex"] = f"{q['material']}_{i}"
                shutil.copyfile(v["set"][len(put)]["image"], f"{folder}/tex/{q['tex']}.png")
            put.append(q)
        paints.append(dict(name=v["name"], set=put))
    J = look.body.joints
    top = max(max(v.co.z for v in o.data.vertices) for k, o in res["obs"].items() if not k.startswith("Body_L"))
    has = set(FC.EXPR)
    data = dict(v=1, look=look.name, sex=look.sex, height=round(look.body.height, 4), top=round(float(top), 4),
                eye=round(float(J["Head"][2] + (stage.CHIN + look.style.iris_at[1] * .01 - B.Body().joints["Head"][2]) * (look.shape.head if look.shape else 1)), 4), hip=round(float(J["Hips"][2]), 4), arms=look.arms, grips=grips(arm),
                materials=table, springs=sp, colliders=col, gussets=res["gussets"],
                faces=[dict(name=k, keys=[q for q in f if q in has], weights=[w for q, w in f.items() if q in has]) for k, f in FACES.items()],
                variants=paints, tags=list(look.tags), strands=fur)
    with open(f"{folder}/{look.name}.json", "w", encoding="utf-8") as fh:
        json.dump(data, fh, ensure_ascii=False, indent=1)
    bpy.ops.object.select_all(action="DESELECT")
    arm.select_set(True)
    for o in res["obs"].values():
        for m in list(o.modifiers):
            if m.type != "ARMATURE":
                o.modifiers.remove(m)
        o.select_set(True)
    bpy.context.view_layer.objects.active = arm
    R.rest(arm)
    bpy.ops.export_scene.fbx(filepath=f"{folder}/{look.name}.fbx", use_selection=True, object_types={"ARMATURE", "MESH"}, apply_unit_scale=True,
                             apply_scale_options="FBX_SCALE_ALL", axis_forward="-Z", axis_up="Y", use_mesh_modifiers=False, mesh_smooth_type="OFF",
                             use_tspace=False, add_leaf_bones=False, primary_bone_axis="Y", secondary_bone_axis="X", use_armature_deform_only=True,
                             armature_nodetype="NULL", bake_anim=False, path_mode="STRIP", colors_type="SRGB")
    return data


# ---- 看效果 ------------------------------------------------------------------------------------------
def grip(arm, kind):
    """站、走时手指放松，跑起来虚握；拿东西的动作用动作自己的手指。引擎里也是这么换的。"""
    import hands as HD
    if R.bone("LeftHandIndex1") in arm.pose.bones:
        k = "fist" if kind[:3] in ("run", "spr") else "relax" if kind[:4] in ("stan", "idle", "walk", "sit", "tpos", "up", "bow") else None
        if k:
            HD.pose(arm, k, gain=.8 if k == "fist" else 1)
            if k == "fist":                                                        # 跑起来虚握，拇指还松着：握进去会从袖口里顶出来
                HD.pose(arm, {"Thumb": HD.POSES["relax"]["Thumb"]})


def sheet(res, out, kinds=("stand", "idle", "walk1", "run1"), yaws=(0, 90), center=(0, 0, .84), size=1.8, w=420, h=760, samples=6, pitch=0.0):
    """组装好以后摆几个姿势渲染成一张：每行一个朝向，每列一个姿势。飘动链跟着父骨，不模拟。"""
    import gusset
    import look as LK
    obs = {k: o for k, o in res["obs"].items() if not k.startswith("Body_L")}
    top = max(u["ink"] for u in res["used"].values())
    for o in obs.values():
        if "ink" not in o.modifiers and "Ink" not in o.modifiers:
            LK.outline(o, top, "#2A2230")
    paths = []
    for y in yaws:
        c = LK.camera(f"cam{y}", center, 6, y, pitch, ortho=size)
        for k in kinds:
            R.pose(res["arm"], k)
            grip(res["arm"], k)
            gusset.follow(res["arm"], res["gussets"])
            paths.append(LK.shoot(c, f"{os.path.splitext(out)[0]}_{y}_{k}.png", w, h, samples))
    LK.sheet(paths, out, cols=len(kinds))
    for q in paths:
        os.remove(q)
    R.rest(res["arm"])
