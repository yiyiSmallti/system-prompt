# -*- coding: utf-8 -*-
"""收尾：环境光遮蔽、分块、焊点、三角化、生成 Blender 网格、导出 FBX。"""
import math
import multiprocessing as mp
import os
import re

import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

SETTINGS = dict(axis_forward='-Z', axis_up='Y', apply_scale_options='FBX_SCALE_UNITS',
                bake_space_transform=True, mesh_smooth_type='FACE', object_types={'MESH', 'EMPTY'},
                use_selection=True, add_leaf_bones=False, bake_anim=False, use_mesh_modifiers=True,
                path_mode='STRIP', use_custom_props=True)
HALF = Matrix(((-1, 0, 0, 0), (0, -1, 0, 0), (0, 0, 1, 0), (0, 0, 0, 1)))   # 绕 Z 转半圈，写成整数免得有 1e-8 的零头
XS, YS = (-24.3, 24.3), (-43., -4., 35.)            # 分块线：3 列 × 4 行
SLOTS = 12
LONG = 12.                                          # 比这长的部件按面分块，跨线的切开
NOAO = ('M_Leaf', 'M_Glass', 'M_Water', 'M_Jet')
RAYS, FAR = 26, 2.6


class Tris:
    """一个 Soup 的三角形数组。"""
    def __init__(s, soup):
        size = np.array(soup.size, np.int32)
        start = np.concatenate([[0], np.cumsum(size)[:-1]])
        P = np.array(soup.pos, np.float64).reshape(-1, 3)
        q = size == 4
        a = start[q]
        d1 = np.linalg.norm(P[a] - P[a + 2], axis=1)
        d2 = np.linalg.norm(P[a + 1] - P[a + 3], axis=1)
        k = d1 <= d2 + 1e-6                         # 四边形沿短对角线切
        t1 = np.where(k[:, None], np.stack([a, a + 1, a + 2], 1), np.stack([a, a + 1, a + 3], 1))
        t2 = np.where(k[:, None], np.stack([a, a + 2, a + 3], 1), np.stack([a + 1, a + 2, a + 3], 1))
        b = start[~q]
        c = np.concatenate([np.stack([b, b + 1, b + 2], 1), t1, t2])
        f = np.concatenate([np.nonzero(~q)[0], np.nonzero(q)[0], np.nonzero(q)[0]])
        o = np.argsort(f, kind='stable')
        c, f = c[o], f[o]
        p = P[c]
        area = np.linalg.norm(np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]), axis=1) / 2
        ok = area > 1e-8
        s.dropped = int((~ok).sum())
        c, f = c[ok], f[ok]
        s.c, s.f = c, f
        s.pos, s.uv = P[c], np.array(soup.uv, np.float64).reshape(-1, 2)[c]
        N = np.array(soup.nrm, np.float64).reshape(-1, 3)
        N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9)
        s.nrm = N[c]
        s.col = np.array(soup.col, np.float64).reshape(-1, 3)[c]
        s.mat, s.prim, s.side = (np.array(v, np.int32)[f] for v in (soup.mat, soup.prim, soup.side))
        s.tag = np.array(soup.tag, object)[f]
        s.name, s.pivot = soup.name, np.array(soup.pivot)


def _dirs():
    """固定的一把余弦分布射线。"""
    g = math.pi * (3 - math.sqrt(5))
    return np.array([[math.sqrt((i + .5) / RAYS) * math.cos(i * g), math.sqrt((i + .5) / RAYS) * math.sin(i * g), math.sqrt(1 - (i + .5) / RAYS)] for i in range(RAYS)])


def _ao_job(a):
    V, F, P, N = a
    bvh = BVHTree.FromPolygons(V.tolist(), F.tolist(), all_triangles=True)
    D = _dirs()
    out = np.zeros(len(P))
    for i in range(len(P)):
        n = N[i]
        h = (0., 0., 1.) if abs(n[2]) < .9 else (1., 0., 0.)
        u = np.array((h[1] * n[2] - h[2] * n[1], h[2] * n[0] - h[0] * n[2], h[0] * n[1] - h[1] * n[0]))
        u /= math.sqrt(u @ u)
        v = np.array((n[1] * u[2] - n[2] * u[1], n[2] * u[0] - n[0] * u[2], n[0] * u[1] - n[1] * u[0]))
        W = (D @ np.stack([u, v, n])).tolist()
        p = Vector(P[i])
        w = 0.
        for d in W:
            t = bvh.ray_cast(p, d, FAR)[3]
            if t is not None:
                w += 1 - t / FAR
        out[i] = w / RAYS
    return out


def t_pos(t, o): return t.pos[o]


def bake_ao(T, mats, procs=4):
    """T：Tris 列表，第一个是静态。结果乘进 col[:, :, 0]。"""
    ng = [i for i, m in enumerate(mats) if m in NOAO]
    occ = [~np.isin(t.mat, ng) for t in T]
    st = T[0].pos[occ[0]]
    al = np.concatenate([t.pos[o] for t, o in zip(T, occ)])
    jobs, back = [], []
    for i, t in enumerate(T):
        tri = st if i == 0 else al
        o = occ[i]
        p = t.pos[o].reshape(-1, 3)
        n = t.nrm[o].reshape(-1, 3)
        c = np.repeat(t.pos[o].mean(1), 3, 0)
        key = np.concatenate([np.round(p / 2e-3), np.round(n * 50)], 1).astype(np.int64)
        _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
        inv = inv.reshape(-1)
        d = c - p
        d -= n * (d * n).sum(1, keepdims=True)
        L = np.linalg.norm(d, axis=1, keepdims=True)
        d = d / np.maximum(L, 1e-9) * np.clip(L * .06 + .34 * np.maximum(L - .45, 0.), 0., np.minimum(L * .45, 1.15))   # 大面往里取样，免得整面被边上的暗角拖黑
        s = np.zeros((len(first), 3))
        np.add.at(s, inv, d)
        s /= np.bincount(inv)[:, None]
        q = p[first] + s + n[first] * .018
        back.append((i, o, inv, len(q)))
        jobs.append((i > 0, q, n[first]))
    tasks, order = [], []
    V0, V1 = st.reshape(-1, 3), al.reshape(-1, 3)
    F0, F1 = np.arange(len(V0)).reshape(-1, 3), np.arange(len(V1)).reshape(-1, 3)
    q0, n0 = jobs[0][1], jobs[0][2]
    for a in np.array_split(np.arange(len(q0)), procs):
        tasks.append((V0, F0, q0[a], n0[a]))
    if len(jobs) > 1:
        tasks.append((V1, F1, np.concatenate([j[1] for j in jobs[1:]]), np.concatenate([j[2] for j in jobs[1:]])))
    with mp.get_context('fork').Pool(procs) as p:
        r = p.map(_ao_job, tasks, 1)
    r0 = np.concatenate(r[:procs])
    rest = r[procs] if len(jobs) > 1 else np.zeros(0)
    cur = 0
    for i, o, inv, n in back:
        if i == 0:
            v = r0
        else:
            v, cur = rest[cur:cur + n], cur + n
        val = 1 - .45 * np.clip((v - .12) / .60, 0., 1.)
        q = t_pos(T[i], o)                           # 朝上的大面：边长越长，暗角摊得越开，按边长减淡，地上才不会有成片脏影
        e = (np.linalg.norm(q - np.roll(q, 1, 1), axis=2) + np.linalg.norm(q - np.roll(q, -1, 1), axis=2)).reshape(-1) / 2
        e = np.bincount(inv, e) / np.bincount(inv)
        up = np.zeros(len(e), bool); up[inv] = T[i].nrm[o].reshape(-1, 3)[:, 2] > .99
        val = np.where(up, 1 - (1 - val) * np.clip(.9 / np.maximum(e, 1e-6), .12, 1.), val)
        ao = val[inv].reshape(-1, 3)
        T[i].col[o, :, 0] *= ao
        T[i].col[:, :, 0] = np.clip(T[i].col[:, :, 0], .5, 1.)
    return sum(j[1].shape[0] for j in jobs)


def _big(t):
    """哪些三角形属于长过 LONG 的部件；顺带给每个三角形所在部件的中心。"""
    pid, inv = np.unique(t.prim, return_inverse=True)
    lo = np.full((len(pid), 2), 1e9); hi = -lo
    np.minimum.at(lo, inv, t.pos.min(1)[:, :2]); np.maximum.at(hi, inv, t.pos.max(1)[:, :2])
    return ((hi - lo).max(1) >= LONG)[inv], ((lo + hi) / 2)[inv]


def cut(t):
    """长部件沿分块线切开，免得一块里拖着横贯全场的面。环境遮蔽烘完再切，外观不变。"""
    n = len(t.mat)
    for ax, lines in ((0, XS), (1, YS)):
        for v in lines:
            d = t.pos[:, :, ax] - v
            side = np.where(d > 1e-6, 1, np.where(d < -1e-6, -1, 0))
            big, _ = _big(t)
            i = np.nonzero(big & (side.max(1) == 1) & (side.min(1) == -1))[0]
            if not len(i):
                continue
            s = side[i]
            lone = np.where((s == 1).sum(1) == 1, (s == 1).argmax(1), (s == -1).argmax(1))        # 单独在一侧的那个角
            o = (lone[:, None] + np.arange(3)) % 3
            r = np.arange(len(i))[:, None]
            dd = d[i][r, o]
            new = {}
            for a in ('pos', 'uv', 'nrm', 'col'):
                q = getattr(t, a)[i][r, o]
                w1, w2 = (dd[:, 0] / (dd[:, 0] - dd[:, 1]))[:, None], (dd[:, 0] / (dd[:, 0] - dd[:, 2]))[:, None]
                p1, p2 = q[:, 0] + (q[:, 1] - q[:, 0]) * w1, q[:, 0] + (q[:, 2] - q[:, 0]) * w2
                if a == 'pos':
                    p1[:, ax] = p2[:, ax] = v
                if a == 'nrm':
                    p1 /= np.linalg.norm(p1, axis=1, keepdims=True); p2 /= np.linalg.norm(p2, axis=1, keepdims=True)
                new[a] = np.concatenate([np.stack([q[:, 0], p1, p2], 1), np.stack([p1, q[:, 1], q[:, 2]], 1), np.stack([p1, q[:, 2], p2], 1)])
            ok = np.linalg.norm(np.cross(new['pos'][:, 1] - new['pos'][:, 0], new['pos'][:, 2] - new['pos'][:, 0]), axis=1) > 2e-8
            g = np.round(new['pos'] / 1e-4)              # make() 会按 0.1 毫米合点，合完两角重合的丝状面不能留
            ok &= ~((g[:, 0] == g[:, 1]).all(1) | (g[:, 1] == g[:, 2]).all(1) | (g[:, 0] == g[:, 2]).all(1))
            keep = np.ones(len(t.mat), bool); keep[i] = False
            for a, q in new.items():
                setattr(t, a, np.concatenate([getattr(t, a)[keep], q[ok]]))
            for a in ('mat', 'prim', 'side', 'tag', 'f'):
                q = getattr(t, a)
                setattr(t, a, np.concatenate([q[keep], np.tile(q[i], 3)[ok]]))
    return len(t.mat) - n


def chunks(t):
    """每个三角形归哪一块：小件整件走，大件按面分。"""
    big, mid = _big(t)
    c = np.where(big[:, None], t.pos.mean(1)[:, :2], mid)
    ch = np.searchsorted(XS, c[:, 0]) * 10 + np.searchsorted(YS, c[:, 1])
    lo, hi = t.pos.min(1)[:, :2], t.pos.max(1)[:, :2]
    size = lambda f: float(np.prod(hi[f].max(0) - lo[f].min(0)))
    # 材质槽超过 12 的块：把一种材质挪给已经有它的邻块，挑邻块包围盒涨得最少的那种
    for i in np.unique(ch):
        while True:
            use = {j: set(t.mat[ch == j].tolist()) for j in np.unique(ch)}
            if len(use[i]) <= SLOTS:
                break
            near = [j for j in use if j != i and abs(j // 10 - i // 10) <= 1 and abs(j % 10 - i % 10) <= 1]
            f = {m: (ch == i) & (t.mat == m) for m in use[i]}
            q = [(round(size((ch == j) | f[m]) - size(ch == j), 1), int(f[m].sum()), m, int(j)) for m in use[i] for j in near if m in use[j]]
            if not q:
                break
            _, _, m, j = min(q)
            ch[f[m]] = j
    return ch


def make(name, t, sel, mats, materials, pivot=None):
    """三角形子集 → 网格对象。"""
    pos, uv, nrm, col, mat = t.pos[sel].reshape(-1, 3), t.uv[sel].reshape(-1, 2), t.nrm[sel].reshape(-1, 3), t.col[sel].reshape(-1, 3), t.mat[sel]
    if pivot is not None:
        pos = pos - pivot
    key = np.concatenate([np.round(pos / 1e-4), np.repeat(t.prim[sel], 3)[:, None] * 2 + np.repeat(t.side[sel], 3)[:, None]], 1).astype(np.int64)
    _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
    o = np.argsort(first, kind='stable')               # 顶点按出现顺序排，便于压缩和复现
    rank = np.empty(len(o), np.int64); rank[o] = np.arange(len(o))
    first, inv = first[o], rank[inv.reshape(-1)]
    used, slot = np.unique(mat, return_inverse=True)
    me = bpy.data.meshes.new(name)
    n = len(mat)
    me.vertices.add(len(first)); me.vertices.foreach_set('co', pos[first].astype(np.float32).ravel())
    me.loops.add(n * 3); me.loops.foreach_set('vertex_index', inv.astype(np.int32))
    me.polygons.add(n); me.polygons.foreach_set('loop_start', np.arange(0, n * 3, 3, dtype=np.int32))
    for i in used:
        me.materials.append(materials[mats[i]])
    me.polygons.foreach_set('material_index', slot.astype(np.int32))
    me.update(calc_edges=True)
    u = me.uv_layers.new(name='UVMap'); u.data.foreach_set('uv', uv.astype(np.float32).ravel())
    c = me.color_attributes.new('Col', 'BYTE_COLOR', 'CORNER')
    c.data.foreach_set('color_srgb', np.concatenate([np.round(np.clip(col, 0, 1) * 255) / 255, np.ones((len(col), 1))], 1).astype(np.float32).ravel())
    me.polygons.foreach_set('use_smooth', np.ones(n, bool))
    me.normals_split_custom_set(nrm.astype(np.float32).tolist())
    me.update()
    ob = bpy.data.objects.new(name, me)
    if pivot is not None:
        ob.location = pivot
    return ob


def raw_mesh(name, tris, pivot):
    """碰撞体：只有位置。"""
    P = np.array(tris, np.float64).reshape(-1, 3) - np.array(pivot)
    _, first, inv = np.unique(np.round(P / 1e-4).astype(np.int64), axis=0, return_index=True, return_inverse=True)
    o = np.argsort(first, kind='stable')
    rank = np.empty(len(o), np.int64); rank[o] = np.arange(len(o))
    F = rank[inv.reshape(-1)].reshape(-1, 3)
    F = F[(F[:, 0] != F[:, 1]) & (F[:, 1] != F[:, 2]) & (F[:, 0] != F[:, 2])]
    _, u = np.unique(np.sort(F, 1), axis=0, return_index=True)
    F = F[np.sort(u)]
    me = bpy.data.meshes.new(name)
    me.from_pydata(P[first[o]].tolist(), [], F.tolist())
    ob = bpy.data.objects.new(name, me); ob.location = pivot
    return ob


def export(path, root, objs):
    """root 是原点处的空物体，objs 直接挂它下面；导出时整体绕 Z 转半圈，再还原。

    半圈直接写进顶点和原点，物体自己的旋转是 0：Unity 里 A_* 的局部轴就等于 layout 里的轴。"""
    def half():
        for o in objs:
            o.data.transform(HALF); o.location = HALF @ o.location
    for o in objs:
        o.parent = root
        o.matrix_parent_inverse = Matrix.Identity(4)
    half()
    bpy.context.view_layer.update()
    bpy.ops.object.select_all(action='DESELECT')
    for o in [root] + list(objs):
        o.hide_set(False); o.select_set(True)
    bpy.context.view_layer.objects.active = root
    from io_scene_fbx import export_fbx_bin
    import datetime

    class Fixed(datetime.datetime):                  # 时间戳固定，重跑逐字节一致
        @classmethod
        def now(cls, tz=None): return cls(2025, 4, 1, 3, 0, 0, tzinfo=tz)
    old, export_fbx_bin.datetime = export_fbx_bin.datetime, type('M', (), {'datetime': Fixed, 'timezone': datetime.timezone})
    try:
        bpy.ops.export_scene.fbx(filepath=str(path), **SETTINGS)
    finally:
        export_fbx_bin.datetime = old
    half()
    bpy.context.view_layer.update()
