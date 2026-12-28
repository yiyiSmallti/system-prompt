"""部件体检：python lint.py shirt cardigan …　列出肉眼容易漏的毛病：没焊上的缝、坏面、翻面、断口、权重缺失、UV 越界。

也可以在脚本里 lint.report(parts)，返回 {部件名: [问题]}。
"""
import sys
from collections import defaultdict

import numpy as np
from scipy.spatial import cKDTree


def edges(f):
    """{有序边: [面号]}"""
    out = defaultdict(list)
    for i, q in enumerate(f):
        for j in range(len(q)):
            out[(q[j], q[(j + 1) % len(q)])].append(i)
    return out


def where(P, n=3):
    """一堆点聚成几处，给出每处的中心和个数，方便去找。"""
    P = np.asarray(P)
    left, out = np.ones(len(P), bool), []
    while left.any() and len(out) < n:
        i = np.nonzero(left)[0][0]
        k = left & (np.linalg.norm(P - P[i], axis=1) < .05)
        out.append(f"({', '.join(f'{x:.3f}' for x in P[k].mean(0))})×{int(k.sum())}")
        left &= ~k
    return "、".join(out) + ("…" if left.any() else "")


def check(p, weld=2e-5, gap=1.2e-3):
    v, bad = np.asarray(p.v, float), []
    if not np.isfinite(v).all():
        return ["顶点里有 NaN"]
    # 面
    small, twice, seen = [], [], set()
    for i, q in enumerate(p.f):
        if len(set(q)) != len(q):
            twice.append(i)
            continue
        c = v[q]
        a = sum(np.linalg.norm(np.cross(c[j] - c[0], c[j + 1] - c[0])) for j in range(1, len(q) - 1)) / 2
        if a < 2e-10:
            small.append(i)
        k = tuple(sorted(q))
        if k in seen:
            twice.append(i)
        seen.add(k)
    if small:
        bad.append(f"{len(small)} 个面没有面积：{where([v[p.f[i]].mean(0) for i in small])}")
    if twice:
        bad.append(f"{len(twice)} 个面重复或顶点重复：{where([v[list(p.f[i])].mean(0) for i in twice])}")
    # 位置重合的点当成一个（UV 接缝），再看边
    _, new = np.unique(np.round(v / weld).astype(np.int64), axis=0, return_inverse=True)
    new = new.ravel()
    f = [[int(new[i]) for i in q] for q in p.f]
    at = np.zeros((new.max() + 1, 3))
    at[new] = v
    e = edges([[a for j, a in enumerate(q) if a != q[j - 1]] for q in f])
    flip = [k for k, x in e.items() if len(x) > 1]
    if flip:
        bad.append(f"{len(flip)} 条边两侧的面朝向相反或叠了三层：{where([at[list(k)].mean(0) for k in flip])}")
    rim = [k for k, x in e.items() if (k[1], k[0]) not in e]
    ids = np.unique(np.array(rim).ravel()) if rim else np.zeros(0, int)
    if len(ids):
        near = cKDTree(at[ids]).query_pairs(gap, output_type="ndarray")
        joined = {frozenset(k) for k in e}
        near = [q for q in near if frozenset((ids[q[0]], ids[q[1]])) not in joined]
        if near:
            d = [np.linalg.norm(at[ids[a]] - at[ids[b]]) for a, b in near]
            bad.append(f"{len(near)} 对边缘点靠得很近却没焊上（最大 {max(d) * 1000:.2f} 毫米），会露缝：{where([(at[ids[a]] + at[ids[b]]) / 2 for a, b in near])}")
    # 权重
    if p.bones:
        s = sum(np.asarray(w, float) for w in p.bones.values())
        if (s < 1e-6).any() and not p.springs:
            bad.append(f"{int((s < 1e-6).sum())} 个顶点没有权重：{where(v[s < 1e-6])}")
        if any((np.asarray(w) < -1e-9).any() for w in p.bones.values()):
            bad.append("有负权重")
    if p.uv is None:
        bad.append("没有 UV")
    elif np.min(p.uv) < -1e-3 or np.max(p.uv) > 1.001:
        bad.append(f"UV 越界 {np.min(p.uv):.2f}–{np.max(p.uv):.2f}")
    # 没有连到任何面的点
    used = np.zeros(len(v), bool)
    used[np.unique(np.concatenate([np.asarray(q) for q in p.f]))] = True
    if not used.all():
        bad.append(f"{int((~used).sum())} 个顶点没用到")
    return bad


def report(parts):
    out = {}
    for p in parts:
        b = check(p)
        out[p.name] = b
        print(p.name, "好" if not b else "\n    " + "\n    ".join(b))
    return out


if __name__ == "__main__":
    import importlib
    for k in sys.argv[1:]:
        print("==", k)
        report(importlib.import_module(k).build())
