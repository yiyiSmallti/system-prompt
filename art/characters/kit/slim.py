"""收身：衣服离身子太远，看着像大了两号。在站姿里把布往身体上收：袖子朝胳膊、衣身朝躯干（外套下摆朝裙子）、裤子朝腿，离得越远收得越多，贴着的不动。
里外各收各的：里层留的空当总比外层小，收完次序不变，衬衫不会顶出外套。
缝在衣服上的东西（领子、领结、扣子、口袋、鳍、拉链）跟着最近的那块布走。里面的衬衫随后由 person.settle 照新的外套收。"""
from dataclasses import replace

import bpy
import numpy as np
from scipy.spatial import cKDTree

COAT = None                               # 套在外面的是哪一件，gusset.py 要问；没有外套是 None
MOST = .045                               # 最多收这么多，长外衣张开的下摆不会被收没
# 这么近就不再收（米），多出来的空当留几成。底层：衬衫、T 恤、和服；外层：开衫、夹克、背心；裤子
FIT = {"base": dict(sleeve=(.006, .42), trunk=(.005, .34)), "over": dict(sleeve=(.012, .36), trunk=(.012, .30)), "legs": dict(sleeve=(0, 1), trunk=(.006, .50))}
HEM = .55                                 # 外套腰以下留几成
LOOSE = set()                             # 这几件（按部件名）本来就要这么宽，整身都不收；腋下骨照样算
# 不是衣身的布：跟着走，或者根本不动
APART = ("hair", "fin", "dragon", "whale_tail", "whale_hood", "whale_collar", "headwear", "gear", "glasses", "leg", "shoe", "footwear", "zori", "neck", "hand", "nail", "claude", "charm", "cape", "blanket", "shawl", "apron", "jewel", "tied")


def garment(p, w, low, up, kind):
    """这件是哪一层：base、over（由调用的人按 tuck 改）、legs，或者 None。"""
    if kind not in ("cloth", "leather") or p.name in LOOSE or p.name.startswith(APART) or "skirt" in p.name or p.name.endswith(("bow", "collar", "badge", "tie", "cord", "sock", "skin", "shorts", "belt", "frill")):
        return None
    if "trouser" in p.name:
        return "legs"
    z = p.v[:, 2]
    return "base" if len(p.v) > 500 and np.mean((z > low) & (z < up)) > .3 and np.ptp(p.v[:, 0]) > .2 else None


def apply(arm, parts, W, names, start, specs, skin, R, moved, carry, regrip, blur, tuck):
    global COAT
    col = lambda *k: [i for i, n in enumerate(names) if n.split(":")[-1] in k]
    limb = lambda w: w[:, col("LeftArm", "LeftForeArm", "LeftHand", "RightArm", "RightForeArm", "RightHand")].sum(1)
    cloth = [a for a in range(start, len(parts)) if specs[parts[a].mat].kind in ("cloth", "leather")]
    sleeved = [a for a in cloth if (W[a][:, col("LeftForeArm", "LeftHand")].sum(1) > .9).sum() > 60]
    coats = [a for a in sleeved if parts[a].name.endswith("coat")] or [a for a in sleeved if parts[a].name in [q[1] for q in tuck]]          # 盖着衬衫的那件
    COAT = parts[coats[0]].name if coats else None
    names_ = [p.name for p in parts]
    if LOOSE & set(names_) or COAT is None and any(n.startswith("battle") for n in names_):       # DeepSeek 的战斗服一层压一层，尺寸是照设定图单做的
        return
    worn = {a: k for a in cloth if (k := garment(parts[a], W[a], .93, 1.40, specs[parts[a].mat].kind))}
    over = {q[1] for q in tuck}
    for a in worn:
        if worn[a] == "base" and (parts[a].name in over or a in coats[:1]):
            worn[a] = "over"
    if not worn:
        return
    print("收身：", {parts[a].name: k for a, k in worn.items()}, flush=True)
    R.pose(arm, "stand"); bpy.context.view_layer.update()
    ix = {n: i for i, n in enumerate(names)}; Ws = np.zeros((len(skin.V), len(names)))
    for j, n in enumerate(skin.names):
        if n in ix: Ws[:, ix[n]] = skin.W[:, j]
    B = carry(moved(arm, Ws, names), skin.V); on = limb(Ws)
    skirts = [carry(moved(arm, W[i], names), parts[i].v) for i in cloth if "skirt" in parts[i].name or "trouser" in parts[i].name]
    waist = np.array(arm.pose.bones["mixamorig:Spine"].matrix.to_translation())[2]
    torso, sleeve = B[on < .5], B[on > .35]
    trees = {}

    def pull(P, key, ref, gap, keep):
        if key not in trees:
            trees[key] = cKDTree(ref)
        d, i = trees[key].query(P, 24); w = 1 / (d + .01) ** 2; c = (ref[i] * w[..., None]).sum(1) / w.sum(1)[:, None]
        n = P - c; r = np.linalg.norm(n, axis=1); to = np.where(r > gap, gap + (r - gap) * keep, r); return n * ((to / np.maximum(r, 1e-6)) - 1)[:, None]
    at, move = {}, {}
    for a, layer in worn.items():
        p, f = parts[a], FIT[layer]
        P = at[a] = carry(moved(arm, W[a], names), p.v); s = limb(W[a])
        low = np.clip((waist + .02 - P[:, 2]) / .10, 0, 1); (gap, keep) = f["trunk"]
        if layer == "over":
            keep = keep * (1 - low) + HEM * low
            gap = gap * (1 - low) + .024 * low                              # 裙褶是鼓出来的，下摆离裙子多留一点
        ref = ("hem", np.concatenate([torso] + skirts)) if layer == "over" else ("body", torso)
        m = np.clip((s - .15) / .6, 0, 1); m = (m * m * (3 - 2 * m))[:, None]
        D = pull(P, *ref, gap, keep) * (1 - m)
        if m.max() > 0:
            g, q = f["sleeve"]                                             # 肩头那一段收得更紧，往袖口慢慢放开：肩线才是一条斜线顺下来
            q = q * (.45 + .55 * np.clip((np.abs(p.v[:, 0]) - .15) / .12, 0, 1))
            D = D + pull(P, "arm", sleeve, g, q) * m
        D = blur(D, p, 14)
        D = D * np.minimum(1, MOST / np.maximum(np.linalg.norm(D, axis=1, keepdims=True), 1e-9))
        # 领边、门襟和衣身是分开的几块网格，按空间远近再抹一遍，才不会错出台阶；袖子和贴着它的衣身分开算
        d, i = cKDTree(P).query(P, min(160, len(P)))
        k = np.exp(-(d / .035) ** 2) * np.exp(-((s[i] - s[:, None]) / .3) ** 2)
        for _ in range(4):
            D = (D[i] * k[..., None]).sum(1) / k.sum(1)[:, None]
        if layer == "base" and skirts:                                     # 塞进裙腰、裤腰的那截跟着腰头，不收
            D = D * (1 - np.clip((waist - .03 - P[:, 2]) / .03, 0, 1))[:, None]
            if P[:, 2].min() < waist - .10:                                # 放在外面的：盖着皮带扣，腰那一圈留着原来的空当
                D = D * np.clip((P[:, 2] - waist) / .06, 0, 1)[:, None]
        print(f"  {p.name} 最多收 {np.linalg.norm(D, axis=1).max() * 100:.1f} 厘米，平均 {np.linalg.norm(D, axis=1).mean() * 100:.1f}", flush=True)
        move[a] = D
    allP, allD = np.concatenate([at[a] for a in worn]), np.concatenate([move[a] for a in worn]); tree = cKDTree(allP)
    for b in range(start, len(parts)):
        if b in worn or "skirt" in parts[b].name or parts[b].name in LOOSE or parts[b].name.startswith(("hair", "neck", "hand", "nail", "leg", "shoe", "footwear", "zori")) or specs[parts[b].mat].kind in ("hair", "skin", "face", "eye"): continue
        Q = carry(moved(arm, W[b], names), parts[b].v); d, i = tree.query(Q, 4); near = np.clip(1.6 - d[:, 0] / .012, 0, 1)
        if (near > .3).mean() < .3: continue
        w = 1 / (d + .003); move[b] = ((allD[i] * w[..., None]).sum(1) / w.sum(1)[:, None]) * (1.0 if parts[b].name.endswith(("_knob", "_metal", "collar", "tie", "bow")) else near.mean() if parts[b].bones and len(parts[b].v) < 400 else blur(near[:, None], parts[b], 4))
    print("  跟着收的：", [parts[b].name for b in move if b not in worn], flush=True)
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
