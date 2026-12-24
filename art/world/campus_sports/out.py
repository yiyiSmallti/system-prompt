# -*- coding: utf-8 -*-
"""把面片篮子变成网格：三角化、环境光遮蔽、按 48 米分块合并、写 FBX。"""
import math
import os
import time
from multiprocessing import get_context
import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

KEY = 'campus_sports'
MATS = ['M_build', 'M_prop', 'M_sign', 'M_glass', 'M_window', 'M_lamp', 'M_cut', 'M_water', 'M_grass', 'M_pave', 'M_track', 'M_court']
MID = {n: i for i, n in enumerate(MATS)}
NOAO = [MID[n] for n in ('M_glass', 'M_cut', 'M_lamp', 'M_water')]
HALF = 73.
BLOCK = 146 / 3
FLIP = Matrix(((-1, 0, 0, 0), (0, -1, 0, 0), (0, 0, 1, 0), (0, 0, 0, 1)))      # 绕 Z 转 180°


class Tri:
    """一堆三角形：co (T,3,3)，uv (T,3,2)，sw (T,3)，mat/sg/b/mul (T,)。"""

    def __init__(s, co, uv, sw, mat, sg, b, mul):
        s.co, s.uv, s.sw, s.mat, s.sg, s.b, s.mul = co, uv, sw, mat, sg, b, mul
        s.ao = np.ones(sw.shape)

    def pick(s, m):
        r = Tri(s.co[m], s.uv[m], s.sw[m], s.mat[m], s.sg[m], s.b[m], s.mul[m]); r.ao = s.ao[m]
        return r

    def __len__(s): return len(s.mat)

    def normals(s):
        n = np.cross(s.co[:, 1] - s.co[:, 0], s.co[:, 2] - s.co[:, 0]); l = np.linalg.norm(n, axis=1)
        return n / np.maximum(l, 1e-12)[:, None], l / 2


def tri(K):
    co, uv, sw = np.array(K.co, float).reshape(-1, 3), np.array(K.uv, float).reshape(-1, 2), np.array(K.sw, float)
    fn = np.array(K.fn, int); st = np.concatenate([[0], np.cumsum(fn)[:-1]]).astype(int)
    I, F = [], []
    q = np.nonzero(fn == 3)[0]; I.append(st[q][:, None] + np.arange(3)); F.append(q)
    q = np.nonzero(fn == 4)[0]
    if len(q):
        p = co[st[q][:, None] + np.arange(4)]
        a = (np.linalg.norm(p[:, 0] - p[:, 2], axis=1) <= np.linalg.norm(p[:, 1] - p[:, 3], axis=1) + 1e-9)[:, None]
        for u, v in (((0, 1, 2), (1, 2, 3)), ((0, 2, 3), (1, 3, 0))): I.append(st[q][:, None] + np.where(a, u, v)); F.append(q)
    for n in sorted(set(fn[fn > 4])):
        q = np.nonzero(fn == n)[0]
        for k in range(1, n - 1): I.append(st[q][:, None] + np.array([0, k, k + 1])); F.append(q)
    I, F = np.concatenate(I), np.concatenate(F)
    o = np.argsort(F, kind='stable'); I, F = I[o], F[o]
    c = co[I]
    ok = np.linalg.norm(np.cross(c[:, 1] - c[:, 0], c[:, 2] - c[:, 0]), axis=1) > 2e-8
    I, F = I[ok], F[ok]
    m = np.array([MID[x] for x in K.fm])
    return Tri(co[I], uv[I], sw[I], m[F], np.array(K.fs)[F], np.array(K.fb, float)[F], np.array(K.fr, float)[F])


# ---------- 环境光遮蔽 ----------
_J = {}


def _dirs(n):
    out = []
    for i in range(n):
        u, v = (i + .5) / n, (i * .61803398875) % 1
        r, t = math.sqrt(u), 2 * math.pi * v
        out.append((r * math.cos(t), r * math.sin(t), math.sqrt(max(0, 1 - u))))
    return out


def _work(rng):
    P, N, bvh, D, R = _J['P'], _J['N'], _J['bvh'], _J['D'], _J['R']
    out = np.empty(rng[1] - rng[0])
    for q in range(*rng):
        p, n = P[q], Vector(N[q])
        t = n.orthogonal().normalized(); b = n.cross(t); o = Vector(p); s = 0.
        for x, y, z in D:
            h = bvh.ray_cast(o, t * x + b * y + n * z, R)[3]
            if h is not None: s += 1 - h / R
        out[q - rng[0]] = s / len(D)
    return out


def bake_ao(T, rays=16, dist=2.4, procs=4):
    """顶点上打半球射线，近处有遮挡就压暗。玻璃、叶子、灯不挡光。"""
    solid = ~np.isin(T.mat, NOAO)
    V = T.co[solid].reshape(-1, 3)
    bvh = BVHTree.FromPolygons(V.tolist(), np.arange(len(V)).reshape(-1, 3).tolist(), all_triangles=True)
    n, _ = T.normals(); c = T.co.mean(1)
    d = c[:, None] - T.co; l = np.linalg.norm(d, axis=2, keepdims=True)
    P = (T.co + d * np.minimum(.3, np.clip(.22 * l, .02, .55) / np.maximum(l, 1e-6)) + n[:, None] * .014).reshape(-1, 3)
    N = np.repeat(n, 3, 0)
    k = np.concatenate([np.round(P * 100), np.round(N * 16)], 1).astype(np.int64)
    _, first, inv = np.unique(k, axis=0, return_index=True, return_inverse=True)
    _J.update(P=P[first].tolist(), N=N[first].tolist(), bvh=bvh, D=_dirs(rays), R=dist)
    m = len(first); e = np.linspace(0, m, procs * 8 + 1).astype(int); jobs = list(zip(e[:-1], e[1:]))
    with get_context('fork').Pool(procs) as p: r = np.concatenate(p.map(_work, jobs, 1))
    _J.clear()
    a = r[inv.reshape(-1)]
    k = np.concatenate([np.round(T.co.reshape(-1, 3) * 500), np.round(N * 12)], 1).astype(np.int64)      # 同一点同一朝向取平均，大墙面不出拼缝
    _, inv = np.unique(k, axis=0, return_inverse=True); inv = inv.reshape(-1)
    w = np.repeat(np.sqrt(np.maximum(T.normals()[1], 1e-6)), 3); a = (np.bincount(inv, a * w) / np.bincount(inv, w))[inv]
    a = np.clip(1.03 - .86 * a, .58, 1.).reshape(-1, 3)
    soft = np.isin(T.mat, NOAO); a[soft] = np.maximum(a[soft], .8)
    T.ao = a
    return bvh, m


def dump(path, items):
    """自查用的快照：位置、法线、UV、颜色、材质号。items 为 [(Tri, 平移)]。"""
    A_ = [[], [], [], [], []]
    for T, o in items:
        co = T.co + np.array(o); n, ar = T.normals(); nn = np.repeat(n, 3, 0); sm = np.repeat(T.sg > 0, 3)
        k = np.concatenate([np.round(co.reshape(-1, 3) * 1e4), np.repeat(T.sg, 3)[:, None]], 1).astype(np.int64)
        _, inv = np.unique(k, axis=0, return_inverse=True); inv = inv.reshape(-1); w = np.repeat(ar, 3)
        av = np.stack([np.bincount(inv, nn[:, i] * w) for i in range(3)], 1)[inv]; av /= np.maximum(np.linalg.norm(av, axis=1), 1e-12)[:, None]
        nn = np.where(sm[:, None], av, nn)
        c = np.stack([np.clip(T.ao * T.mul[:, None], 0, 1).ravel(), np.repeat(np.clip(T.b, 0, 1), 3)], 1)
        for q, v in zip(A_, (co.reshape(-1, 3), nn, T.uv.reshape(-1, 2), c, T.mat)): q.append(v)
    np.savez(path, **{k: np.concatenate(v).astype(np.float32 if k != 'mat' else np.int32) for k, v in zip(('co', 'no', 'uv', 'c', 'mat'), A_)})


# ---------- 网格 ----------
def mesh(name, T, mats, origin=(0, 0, 0)):
    co = (T.co - np.array(origin)).reshape(-1, 3)
    k = np.concatenate([np.round(co * 1e4).astype(np.int64), np.repeat(T.sg, 3)[:, None]], 1)
    _, inv = np.unique(k, axis=0, return_inverse=True); F = inv.reshape(-1, 3); ok = (F[:, 0] != F[:, 1]) & (F[:, 1] != F[:, 2]) & (F[:, 0] != F[:, 2])
    if not ok.all(): return mesh(name, T.pick(ok), mats, origin)      # 合并顶点后塌成一条线的碎面
    _, g = np.unique(np.sort(F, 1), axis=0, return_inverse=True); g = g.reshape(-1); o = np.argsort(g, kind='stable'); h = g[o]; nth = np.empty(len(o), np.int64); nth[o] = np.arange(len(o)) - np.searchsorted(h, h)
    k = np.concatenate([k, np.repeat(nth, 3)[:, None]], 1)            # 玻璃那种正反两张面：第二张自己留一份顶点，否则会被当成重复面删掉
    _, first, inv = np.unique(k, axis=0, return_index=True, return_inverse=True); inv = inv.reshape(-1)
    me = bpy.data.meshes.new(name); n = len(T)
    me.vertices.add(len(first)); me.vertices.foreach_set('co', co[first].astype(np.float32).ravel())
    me.loops.add(n * 3); me.loops.foreach_set('vertex_index', inv.astype(np.int32))
    me.polygons.add(n); me.polygons.foreach_set('loop_start', np.arange(0, n * 3, 3, dtype=np.int32))
    used = sorted(set(T.mat.tolist())); slot = {m: i for i, m in enumerate(used)}
    for m in used: me.materials.append(mats[MATS[m]])
    me.polygons.foreach_set('material_index', np.array([slot[m] for m in T.mat.tolist()], np.int32))
    me.polygons.foreach_set('use_smooth', T.sg > 0)
    uv = me.uv_layers.new(name='UVMap'); uv.uv.foreach_set('vector', T.uv.astype(np.float32).ravel())
    col = me.color_attributes.new('Col', 'BYTE_COLOR', 'CORNER')
    r = np.clip(T.ao * T.mul[:, None], 0, 1).reshape(-1); g = np.clip(T.sw, 0, 1).reshape(-1); b = np.repeat(np.clip(T.b, 0, 1), 3)
    col.data.foreach_set('color_srgb', np.stack([r, g, b, np.ones_like(r)], 1).astype(np.float32).ravel())
    me.update(calc_edges=True)
    bad = me.validate(verbose=False)
    assert not bad or name.startswith('REF_'), name + ' 有非法面'
    ob = bpy.data.objects.new(name, me); ob.location = origin
    return ob


def blocks(T):
    c = T.co.mean(1); q = np.clip(np.floor((c[:, :2] + HALF) / BLOCK), 0, 2).astype(int)
    return {(a, b): T.pick((q[:, 0] == a) & (q[:, 1] == b)) for a in range(3) for b in range(3)}


# ---------- FBX：设置照抄 assets/scenes/cache_sea_deep/export_fbx.py ----------
SETTINGS = dict(axis_forward='-Z', axis_up='Y', apply_scale_options='FBX_SCALE_UNITS', bake_space_transform=True, mesh_smooth_type='FACE',
                object_types={'MESH', 'EMPTY'}, use_selection=True, add_leaf_bones=False, bake_anim=False, use_mesh_modifiers=True,
                path_mode='STRIP', use_custom_props=True)


def fixed_clock():
    """FBX 头里写死时间，重跑才能逐字节一致。"""
    import datetime as D
    from io_scene_fbx import export_fbx_bin as E

    class Clock(D.datetime):
        @classmethod
        def now(cls, tz=None): return cls(2026, 4, 6, 16, 30, 0)

    class Mod:
        datetime = Clock
    E.datetime = Mod


def export(path, obs, rootname):
    """根 Empty 在原点；每个网格左乘绕 Z 180°，旋转直接烤进顶点，活动件只留位移。"""
    root = bpy.data.objects.new(rootname, None); bpy.context.scene.collection.objects.link(root)
    keep = [(o, o.parent, o.location.copy()) for o in obs]
    for o in obs:
        o.data.transform(FLIP); o.parent = root; o.location = FLIP @ o.location
    bpy.context.view_layer.update()
    bpy.ops.object.select_all(action='DESELECT')
    for o in [root] + obs: o.hide_set(False); o.select_set(True)
    bpy.context.view_layer.objects.active = root
    bpy.ops.export_scene.fbx(filepath=str(path), **SETTINGS)
    for o, p, l in keep: o.data.transform(FLIP); o.parent = p; o.location = l
    bpy.data.objects.remove(root); bpy.context.view_layer.update()
    return os.path.getsize(path)


def plain(name, tris, mat):
    """碰撞体：只有位置，没有 UV 和颜色。"""
    P = np.round(np.array(tris, float).reshape(-1, 3), 4); u, inv = np.unique(P, axis=0, return_inverse=True)
    F = inv.reshape(-1, 3); F = F[(F[:, 0] != F[:, 1]) & (F[:, 1] != F[:, 2]) & (F[:, 0] != F[:, 2])]
    me = bpy.data.meshes.new(name); me.from_pydata(u.tolist(), [], F.tolist()); me.materials.append(mat); me.update()
    return bpy.data.objects.new(name, me)
