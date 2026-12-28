"""三角形集合 → 环境光遮蔽 → 分块网格 → FBX。导出设置照抄 assets/scenes/cache_sea_deep/export_fbx.py。"""
import datetime
import math
import multiprocessing as mp
import numpy as np
import bpy
from mathutils import Matrix
from mathutils.bvhtree import BVHTree

import paint as tx
import plan as pl
from kit import norm

HALF = Matrix.Diagonal((-1., -1., 1., 1.))         # 绕 Z 转 180°
SETTINGS = dict(axis_forward='-Z', axis_up='Y', apply_scale_options='FBX_SCALE_UNITS',
                bake_space_transform=True, mesh_smooth_type='FACE', object_types={'MESH', 'EMPTY'},
                use_selection=True, add_leaf_bones=False, bake_anim=False, use_mesh_modifiers=True,
                path_mode='STRIP', use_custom_props=True)
CX = [-73.0, -32.5, 8.0, 48.5, 88.01, 170.0]        # 分块边界，约 40×49 米
CY = [-73.0, -24.4, 24.4, 73.01]
_bvh = None


def flat(part, soft=None):
    """合并成一组大数组。soft 是不遮挡别人的小件，S 记着谁能挡光。"""
    b = part.b + (soft.b if soft else []); ms = sorted({tx.mat_name(e[0]) for e in b}); ix = {m: i for i, m in enumerate(ms)}
    cat = lambda k: np.concatenate([e[k] for e in b]); see = [not any(k in m for k in ('leaf', 'glass', 'water')) for m in ms]
    M = np.concatenate([np.full(len(e[1]), ix[tx.mat_name(e[0])], np.int32) for e in b])
    S = np.concatenate([np.full(len(e[1]), i < len(part.b) and see[ix[tx.mat_name(e[0])]]) for i, e in enumerate(b)])
    return dict(P=cat(1), N=cat(2), UV=cat(3), R=cat(4), G=cat(5), B=cat(6), M=M, S=S, mats=ms)


def hemi(n=26):
    """余弦分布的固定方向（局部坐标，Z 是法线）。"""
    i = np.arange(n) + .5; r = np.sqrt(i / n) * .985; a = i * math.pi * (3 - 5 ** .5)
    return np.stack([r * np.cos(a), r * np.sin(a), np.sqrt(1 - r * r)], 1)


def _cast(job):
    O, D, dist = job; out = np.zeros(len(O)); rc = _bvh.ray_cast
    for i, (o, ds) in enumerate(zip(O.tolist(), D.tolist())):
        t = 0.
        for d in ds:
            h = rc(o, d, dist)[3]
            if h is not None: t += (1 - h / dist) ** .8
        out[i] = t / len(ds)
    return out


def tree(P):
    V = np.round(P.reshape(-1, 3), 4); U, inv = np.unique(V, axis=0, return_inverse=True); F = inv.reshape(-1, 3)
    F = F[(F[:, 0] != F[:, 1]) & (F[:, 1] != F[:, 2]) & (F[:, 0] != F[:, 2])]
    return BVHTree.FromPolygons(U.tolist(), F.tolist(), all_triangles=True)


def occlusion(d, extra=None, dist=2.3, rays=26):
    """顶点色 R：对着整个场景投射线。R<0 的顶点才算，绝对值当作底色倍率。"""
    global _bvh
    solid = d['P'][d['S']]; _bvh = tree(solid if extra is None else np.concatenate([solid, extra]))
    need = d['R'] < 0; c = d['P'].mean(1, keepdims=True); p = (d['P'] + (c - d['P']) * .03)[need]; n = d['N'][need]
    key = np.c_[np.round(d['P'][need] * 250), np.round(n * 6)].astype(np.int32)
    _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True); p, n = p[first], norm(n[first])
    a = np.where(np.abs(n[:, 2:3]) < .9, [[0, 0, 1.]], [[1., 0, 0]]); x = norm(np.cross(a, n)); y = np.cross(n, x); L = hemi(rays)
    D = lambda s: x[s, None] * L[None, :, 0, None] + y[s, None] * L[None, :, 1, None] + n[s, None] * L[None, :, 2, None]
    jobs = ((p[i:i + 4000] + n[i:i + 4000] * .012, D(slice(i, i + 4000)), dist) for i in range(0, len(p), 4000))
    with mp.get_context('fork').Pool(4) as pool: occ = np.concatenate(pool.map(_cast, jobs, chunksize=1)) if len(p) else np.zeros(0)
    ao = np.clip(1 - occ, 0, 1); r = np.clip(.57 + .43 * np.clip((ao - .10) / .72, 0, 1) ** .85, .57, 1)
    r = r[inv.ravel()]; gnd = np.array([tx.KIND[m] == 'ground' for m in d['mats']])[d['M']]; gr_ = np.broadcast_to(gnd[:, None], d['R'].shape)[need]; r = np.where(gr_, .72 + .28 * (r - .57) / .43, r)      # 地面只留淡淡的接触暗部
    R = d['R'].copy(); R[need] = r * -d['R'][need]; d['R'] = np.clip(R, .5, 1); return len(p)


def cull(d):
    """去掉贴在地上的底面。"""
    P, N = d['P'], d['N']; c = P.mean(1); g = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]); down = norm(g)[:, 2] < -.96
    k = np.zeros(len(P), bool); i = np.where(down & (c[:, 0] < 88))[0]; h = pl.height(*P[i].reshape(-1, 3)[:, :2].T).reshape(-1, 3); e = P[i][..., 2] - h; k[i] = ((e > -.06) & (e < .022)).all(1)       # 三个角都贴着地才算埋住，跨在坎边上的、翘起来的留着
    for q in ('P', 'N', 'UV', 'R', 'G', 'B', 'M', 'S'): d[q] = d[q][~k]
    return int(k.sum())


def new_collection(name):
    c = bpy.data.collections.new(name); bpy.context.scene.collection.children.link(c); return c


def material(name):
    return bpy.data.materials.get(name) or bpy.data.materials.new(name)


def mesh(name, d, sel, coll, origin=(0, 0, 0)):
    """写成 Blender 网格：UV、顶点色 Col、自定义法线。"""
    P = d['P'][sel] - np.asarray(origin, float); T = len(P); used, mi = np.unique(d['M'][sel], return_inverse=True)
    V, inv = np.unique(np.round(P.reshape(-1, 3), 4), axis=0, return_inverse=True); inv = inv.ravel(); F = inv.reshape(-1, 3)
    ok = (F[:, 0] != F[:, 1]) & (F[:, 1] != F[:, 2]) & (F[:, 0] != F[:, 2]); idx = np.where(sel)[0][ok] if sel.dtype == bool else np.asarray(sel)[ok]; F = F[ok]; mi = mi[ok]; T = len(F)
    for _ in range(3):             # 双面薄片正反两层共用同三个点，有的导入器会当重复面删掉：给第二层另配一套顶点，再朝它自己的正面错开 1 毫米
        first, k = np.unique(np.sort(F, 1), axis=0, return_index=True, return_inverse=True)[1:]; dup = first[k.ravel()] != np.arange(T)
        if not dup.any(): break
        q = V[F[dup]]; u, w = np.unique(F[dup], return_inverse=True); w = w.reshape(-1, 3); n = np.zeros((len(u), 3)); f = np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0])
        for k in range(3): np.add.at(n, w[:, k], f)
        F[dup] = len(V) + w; V = np.concatenate([V, V[u] + .001 * n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)])
    me = bpy.data.meshes.new(name); me.vertices.add(len(V)); me.vertices.foreach_set('co', V.astype(np.float32).ravel())
    me.loops.add(3 * T); me.loops.foreach_set('vertex_index', F.astype(np.int32).ravel()); me.polygons.add(T); me.polygons.foreach_set('loop_start', np.arange(T, dtype=np.int32) * 3)
    for m in used: me.materials.append(material(d['mats'][m]))
    me.polygons.foreach_set('material_index', mi.astype(np.int32)); me.polygons.foreach_set('use_smooth', np.ones(T, bool))
    uv = me.uv_layers.new(name='UVMap'); uv.data.foreach_set('uv', d['UV'][idx].astype(np.float32).ravel())
    col = me.color_attributes.new('Col', 'BYTE_COLOR', 'CORNER'); C = np.stack([d['R'][idx], d['G'][idx], d['B'][idx], np.ones((T, 3))], -1); col.data.foreach_set('color_srgb', np.clip(C, 0, 1).astype(np.float32).ravel())
    me.update(); me.normals_split_custom_set(norm(d['N'][idx]).astype(np.float32).reshape(-1, 3).tolist())
    o = bpy.data.objects.new(name, me); o.location = origin; coll.objects.link(o); return o


def chunks(d, coll, cap=12):
    """按格子分块；材质超过 cap 种的块，把面数最少、邻块已经在用的材质让给最近的邻块。"""
    c = d['P'].mean(1); i = np.clip(np.searchsorted(CX, c[:, 0], 'right') - 1, 0, 4); j = np.clip(np.searchsorted(CY, c[:, 1], 'right') - 1, 0, 2); out = []; M = d['M']; mid = lambda a, b: np.array([(CX[a] + CX[a + 1]) / 2, (CY[b] + CY[b + 1]) / 2])
    use = lambda a, b: set(np.unique(M[(i == a) & (j == b)]).tolist())
    for a in range(5):
        for b in range(3):
            dead = set()
            while len(use(a, b)) > cap:
                U = sorted(use(a, b) - dead, key=lambda m: int(((i == a) & (j == b) & (M == m)).sum())); done = False
                if not U: raise RuntimeError(f'V_{a}_{b} 材质太多')
                s = (i == a) & (j == b) & (M == U[0]); g = c[s][:, :2].mean(0); N = [(p, q) for p in range(5) for q in range(3) if (p, q) != (a, b) and abs(p - a) < 2 and abs(q - b) < 2 and U[0] in use(p, q)]
                if N: p, q = min(N, key=lambda v: np.linalg.norm(mid(*v) - g)); i[s], j[s] = p, q; print(f'  V_{a}_{b} 的 {d["mats"][U[0]]}（{int(s.sum())} 面）并入 V_{p}_{q}')
                else: dead.add(U[0])
    for a in range(5):
        for b in range(3):
            s = (i == a) & (j == b)
            if s.any(): out.append(mesh(f'V_{a}_{b}', d, s, coll))
    return out


def root(name, coll):
    e = bpy.data.objects.new(name, None); e.empty_display_size = 1; coll.objects.link(e); return e


class _Now(datetime.datetime):
    """FBX 文件头里的时间写死，重跑产物才能逐字节一致。"""
    @classmethod
    def now(cls, tz=None): return cls(2026, 4, 7, 8, 0, 0)


def export(path, rt, objs):
    """场景件：整体绕 Z 转 180° 再导出（和 export_fbx.py 的 scene=True 结果一样）。转角直接乘进网格，物体自己没有旋转，活动件的轴就是 Unity 的轴。"""
    from io_scene_fbx import export_fbx_bin
    export_fbx_bin.datetime = type('d', (), dict(datetime=_Now, timezone=datetime.timezone, timedelta=datetime.timedelta))

    def half():
        for o in objs: o.data.transform(HALF); o.location = (-o.location.x, -o.location.y, o.location.z)
        bpy.context.view_layer.update()
    for o in objs: o.parent = rt
    half(); bpy.ops.object.select_all(action='DESELECT')
    for o in [rt] + objs: o.hide_set(False); o.select_set(True)
    try: bpy.context.view_layer.objects.active = rt; bpy.ops.export_scene.fbx(filepath=str(path), **SETTINGS)
    finally: half()
