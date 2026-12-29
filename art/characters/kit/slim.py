"""收身：宽外套离身子太远，看着像大了两号。在站姿里把布往身体上收：袖子朝胳膊、衣身朝躯干（下摆朝裙子），离得越远收得越多，贴着的不动。
缝在外套上的东西（扣子、口袋、鳍、拉链）跟着最近的那块布走。里面的衬衫随后由 person.settle 照新的外套收。"""
import os
import bpy
import numpy as np
from scipy.spatial import cKDTree

COAT = None                               # 收的是哪一件，gusset.py 要问；没有外套是 None
SLEEVE, TRUNK, HEM = .40, .42, .62        # 多出来的空当留几成：袖子、衣身、腰以下
MOST = .04                                # 最多收这么多，长外衣张开的下摆不会被收没
GAP = dict(sleeve=.013, trunk=.016)       # 这么近就不再收（底下还有衬衫），米
LOOSE = set()                             # 这几件（按部件名）本来就要这么宽，不收；腋下骨照样算


def apply(arm, parts, W, names, start, specs, skin, R, moved, carry, regrip, blur, tuck):
    col = lambda *k: [i for i, n in enumerate(names) if n.split(":")[-1] in k]
    limb = lambda w: w[:, col("LeftArm", "LeftForeArm", "LeftHand", "RightArm", "RightForeArm", "RightHand")].sum(1)
    cloth = [a for a in range(start, len(parts)) if specs[parts[a].mat].kind in ("cloth", "leather")]
    sleeved = [a for a in cloth if (W[a][:, col("LeftForeArm", "LeftHand")].sum(1) > .9).sum() > 60]
    coats = [a for a in sleeved if parts[a].name.endswith("coat")] or [a for a in sleeved if parts[a].name in [q[1] for q in tuck]]          # 盖着衬衫的那件
    global COAT
    COAT = parts[coats[0]].name if coats else None
    if not coats:
        return
    if COAT in LOOSE:
        return
    a = coats[0]; p = parts[a]; print("收身：", p.name, flush=True)
    R.pose(arm, "stand"); bpy.context.view_layer.update()
    ix = {n: i for i, n in enumerate(names)}; Ws = np.zeros((len(skin.V), len(names)))
    for j, n in enumerate(skin.names):
        if n in ix: Ws[:, ix[n]] = skin.W[:, j]
    B = carry(moved(arm, Ws, names), skin.V); on = limb(Ws); P = carry(moved(arm, W[a], names), p.v); s = limb(W[a])
    skirt = [carry(moved(arm, W[i], names), parts[i].v) for i in cloth if "skirt" in parts[i].name or "trouser" in parts[i].name]
    waist = np.array(arm.pose.bones["mixamorig:Spine"].matrix.to_translation())[2]
    trunk = np.concatenate([B[on < .5]] + skirt); sleeve = B[on > .35]

    def pull(ref, keep, gap):
        d, i = cKDTree(ref).query(P, 24); w = 1 / (d + .01) ** 2; c = (ref[i] * w[..., None]).sum(1) / w.sum(1)[:, None]
        n = P - c; r = np.linalg.norm(n, axis=1); to = np.where(r > gap, gap + (r - gap) * keep, r); return n * ((to / np.maximum(r, 1e-6)) - 1)[:, None]
    low = np.clip((waist + .02 - P[:, 2]) / .10, 0, 1); keep = TRUNK * (1 - low) + HEM * low
    m = np.clip((s - .15) / .6, 0, 1); m = (m * m * (3 - 2 * m))[:, None]
    D = pull(trunk, keep, GAP["trunk"]) * (1 - m) + pull(sleeve, SLEEVE, GAP["sleeve"]) * m
    D = blur(D, p, 14)
    D = D * np.minimum(1, MOST / np.maximum(np.linalg.norm(D, axis=1, keepdims=True), 1e-9))
    # 领边、门襟和衣身是分开的几块网格，按空间远近再抹一遍，才不会错出台阶；袖子和贴着它的衣身分开算
    d, i = cKDTree(P).query(P, 160)
    k = np.exp(-(d / .035) ** 2) * np.exp(-((s[i] - s[:, None]) / .3) ** 2)
    for _ in range(4):
        D = (D[i] * k[..., None]).sum(1) / k.sum(1)[:, None]
    print(f"  最多收 {np.linalg.norm(D, axis=1).max() * 100:.1f} 厘米，平均 {np.linalg.norm(D, axis=1).mean() * 100:.1f}", flush=True)
    tree = cKDTree(P); inner = set(sleeved) - {a}; move = {a: D}
    for b in range(start, len(parts)):
        if b == a or b in inner or "skirt" in parts[b].name or specs[parts[b].mat].kind in ("hair", "skin", "face", "eye"): continue
        Q = carry(moved(arm, W[b], names), parts[b].v); d, i = tree.query(Q, 4); near = np.clip(1.6 - d[:, 0] / .012, 0, 1)
        if (near > .3).mean() < .3: continue
        w = 1 / (d + .003); move[b] = ((D[i] * w[..., None]).sum(1) / w.sum(1)[:, None]) * (1.0 if parts[b].name.endswith(("_knob", "_metal")) else near.mean() if parts[b].bones and len(parts[b].v) < 400 else blur(near[:, None], parts[b], 4))
    print("  跟着收的：", [parts[b].name for b in move if b != a], flush=True)
    from dataclasses import replace
    import parts as PT
    for b, d in move.items():
        T = moved(arm, W[b], names); q = carry(T, parts[b].v); old = PT.normals(q, parts[b].f); new = q + d
        v = np.linalg.solve(T[:, :3, :3], (new - T[:, :3, 3])[..., None])[..., 0]
        n = parts[b].normals
        if n is not None:        # 法线按布面转了多少跟着转
            fresh = PT.normals(new, parts[b].f); n = np.asarray(n, float); g = np.linalg.solve(T[:, :3, :3].transpose(0, 2, 1), n[..., None])[..., 0]; g = g / np.maximum(np.linalg.norm(g, axis=1, keepdims=True), 1e-9) + (fresh - old)
            n = (T[:, :3, :3].transpose(0, 2, 1) @ g[..., None])[..., 0]; n = n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
        parts[b] = replace(parts[b], v=v, normals=n)
    R.rest(arm)
