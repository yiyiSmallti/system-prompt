"""高斯丝的导出：splat.grow 算好的一节一节，换成引擎里显卡直接读的一块数据（World/FigureStrands.cs、Shaders/PersonStrands.*）。

    trim(F, f, keep)                       部件剪掉看不见的面以后，长在那些面上的丝也不要，顶点号换成新的
    save(name, mat, group, names, path)    一组（同一种材质的几件）写成一个文件，返回 json 里 strands 的一行

丝不记自己在哪，只记长在哪个三角形、离三个角多远，引擎里先把三个角按骨头摆好再算，和底下的网格一点不差地一起动。
文件前面是顶点，每个 28 字节：位置 3 个 float（T 姿的模型坐标，Unity 轴）、法线、四根骨头、四个权重、影子倾向（只有毛线读：发片用不着）。
后面是一节一节的丝，每个 32 字节，按抬起的高低排好：
    0  角 1、角 2            1  角 3、粗细           2  重心坐标的后两个      3  走向：沿两条边各几倍
    4  走向沿法线几米、抬起几米   5  颜色、浓淡           6  反光、露出多少、背面看时暗几成、第几根的随机数
    7  毛线：法线往两条边歪多少
"""
import os

import numpy as np

import splat

FEW = 4                                       # 一个顶点最多几根骨头，和 FBX 导入时一样


def _some(F, on):
    from dataclasses import fields, replace
    return replace(F, **{c.name: getattr(F, c.name)[on] for c in fields(F) if isinstance(getattr(F, c.name), np.ndarray)})


def trim(F, f, keep):
    """f 是剪之前的面，keep 每个面留不留（person.trim 用的同一份）。"""
    T, n = splat.triangles(f), max(max(q) for q in f) + 1
    own = np.repeat(np.arange(len(f)), [len(q) - 2 for q in f])
    key = lambda t: (t[:, 0].astype(np.int64) * n + t[:, 1]) * n + t[:, 2]
    k = key(T)
    order = np.argsort(k)
    at = order[np.minimum(np.searchsorted(k[order], key(F.tri)), len(k) - 1)]
    if (k[at] != key(F.tri)).any():
        raise ValueError(f"{F.mat} 上有丝长在不存在的三角形上")
    ok = np.asarray(keep)[own[at]]
    ids = np.unique(np.concatenate([q for q, x in zip(f, keep) if x]))
    new = np.full(n, -1, np.int32)
    new[ids] = np.arange(len(ids))
    G = _some(F, ok)
    G.tri = new[G.tri]
    return G


def _unit(x):
    return x / np.maximum(np.linalg.norm(x, axis=1, keepdims=True), 1e-12)


def _two(a, b):
    """两个 16 位拼成一个 32 位，a 在低位。"""
    return a.astype(np.uint32) | b.astype(np.uint32) << 16


def _half(a, b):
    return _two(*(np.asarray(x, np.float16).view(np.uint16) for x in (a, b)))


def _bytes(*c):
    """四个 0–1 的数拼成一个 32 位。"""
    q = [np.round(np.clip(x, 0, 1) * 255).astype(np.uint32) for x in c]
    return q[0] | q[1] << 8 | q[2] << 16 | q[3] << 24


def _oct(n):
    """单位向量压成两个 16 位（八面体展开）。"""
    p = n[:, :2] / np.maximum(np.abs(n).sum(1, keepdims=True), 1e-12)
    sign = np.where(p >= 0, 1.0, -1.0)
    p = np.where(n[:, 2:] < 0, (1 - np.abs(p[:, ::-1])) * sign, p)
    return _two(*np.round((np.clip(p, -1, 1) * .5 + .5) * 65535).astype(np.uint32).T)


def _bones(W):
    """每个顶点最重的四根骨头，权重凑成 255。返回 (骨号, 权重)，重的在前。"""
    b = np.argsort(-W, 1)[:, :FEW]
    w = np.take_along_axis(W, b, 1)
    w = w / np.maximum(w.sum(1, keepdims=True), 1e-9) * 255
    q = np.floor(w).astype(int)
    for _ in range(FEW):                                                              # 舍掉的零头给零头最大的
        i = (w - q).argmax(1)
        q[np.arange(len(q)), i] += q.sum(1) < 255
    b[q == 0] = 0
    return b, q


def _firm(F, v):
    """长在细长条三角形上的不要：走向是两条几乎平行的边相减出来的，骨头一动、数字一舍入，就横着甩出去了。"""
    Q = np.asarray(v, float)[F.tri]
    e = Q[:, [1, 2, 2]] - Q[:, [0, 0, 1]]
    high = np.linalg.norm(np.cross(e[:, 0], e[:, 1]), axis=1) / np.maximum(np.linalg.norm(e, axis=2).max(1), 1e-12)
    return (high > .25e-3) & (np.abs(F.axis[:, :2]).max(1) < 12)


def save(name, mat, group, names, path):
    """group: [(Fur, 部件, 权重 (n,骨), 影子倾向 (n,))]；names 是全部骨头的名字。"""
    st = group[0][0].st
    yarn = group[0][0].lean is not None
    if any((F.lean is not None) != yarn or F.st != st for F, *_ in group):
        raise ValueError(f"{mat}：同一种材质上的丝长法不一样")
    V, S, first = [], [], 0
    for F, p, W, bias in group:
        F = _some(F, _firm(F, p.v))
        ids, T = np.unique(F.tri, return_inverse=True)
        T = T.reshape(-1, 3) + first
        n = np.asarray(p.normals)[ids]
        flip = lambda v: np.stack([-v[:, 0], v[:, 2], -v[:, 1]], 1)                   # Blender 轴 -> Unity 轴
        V.append((flip(np.asarray(p.v)[ids]), flip(_unit(n)), W[ids], bias[ids]))
        first += len(ids)
        # Unity 的轴是镜像的，三角形的绕向也反过来：第二、第三个角对调，跟着边走的数也对调
        inner = F.inner if F.inner is not None else np.zeros(len(F))
        lean = F.lean if yarn else np.zeros((len(F), 2))
        S.append((T[:, [0, 2, 1]], F.wide, F.at[:, [2, 1]], F.axis[:, [1, 0]], F.axis[:, 2], F.lift, F.tint, F.dens, F.shine, F.dim, inner, F.strand, lean[:, ::-1]))
    if first > 65535:
        raise ValueError(f"{mat}：长丝的部件有 {first} 个顶点，超过六万五")
    v, n, W, bias = (np.concatenate(x) for x in zip(*V))
    used = np.flatnonzero((W > 0).any(0))
    b, w = _bones(W[:, used])
    keep = np.unique(b[w > 0])                                                        # 只记用得着的骨头
    if len(keep) > 255:
        raise ValueError(f"{mat}：用了 {len(keep)} 根骨头，超过 255")
    b = np.searchsorted(keep, np.where(w > 0, b, keep[0]))
    four = lambda q: q[:, 0].astype(np.uint32) | q[:, 1].astype(np.uint32) << 8 | q[:, 2].astype(np.uint32) << 16 | q[:, 3].astype(np.uint32) << 24
    verts = np.zeros((len(v), 7), "<u4")
    verts[:, :3] = v.astype("<f4").view("<u4")
    verts[:, 3], verts[:, 4], verts[:, 5] = _oct(n), four(b), four(w)
    verts[:, 6] = np.round(np.clip(bias, 0, 1) * 255).astype(np.uint32)
    # 一根丝一个随机数：反光的强弱、走远了先收掉哪些都看它
    shift, seq = 0, []
    for q in S:
        seq.append(q[11] + shift)
        shift += int(q[11].max()) + 1 if len(q[11]) else 0
    tri, wide, at, axis, rise, lift, tint, dens, shine, dim, inner, _, lean = (np.concatenate(x) for x in zip(*S))
    luck = np.random.default_rng(3).random(shift)[np.concatenate(seq)]
    most = float(wide.max())
    rows = np.zeros((len(tri), 8), "<u4")
    rows[:, 0] = _two(tri[:, 0], tri[:, 1])
    rows[:, 1] = _two(tri[:, 2], np.round(wide / most * 65535).astype(np.uint32))
    rows[:, 2], rows[:, 3], rows[:, 4] = _half(at[:, 0], at[:, 1]), _half(axis[:, 0], axis[:, 1]), _half(rise, lift)
    rows[:, 5] = _bytes(tint[:, 0], tint[:, 1], tint[:, 2], dens)
    rows[:, 6] = _bytes(shine, dim, inner, luck)
    rows[:, 7] = _half(lean[:, 0], lean[:, 1])
    rows = rows[np.argsort(lift, kind="stable")]
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as fh:
        fh.write(verts.tobytes() + rows.tobytes())
    return dict(name=name, material=mat, verts=len(verts), count=len(rows), wide=most, soft=st.soft, relief=getattr(st, "relief", 0.0), yarn=yarn, two=group[0][0].inner is not None,
                bones=[names[used[i]] for i in keep])
