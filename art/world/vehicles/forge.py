# -*- coding: utf-8 -*-
"""Blender 侧：三角面汤 → 网格（焊接、自定义法线、UV、顶点色 Col）、环境光遮蔽、FBX 导出。"""
import math

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

import atlas
from geo import arr, unit

# 原样照抄 assets/scenes/cache_sea_deep/export_fbx.py
SETTINGS = dict(axis_forward='-Z', axis_up='Y', apply_scale_options='FBX_SCALE_UNITS',
                bake_space_transform=True, mesh_smooth_type='FACE', object_types={'MESH', 'EMPTY'},
                use_selection=True, add_leaf_bones=False, bake_anim=False, use_mesh_modifiers=True,
                path_mode='STRIP', use_custom_props=True)

FLOOR = .55          # 顶点色 R 的下限
NO_AO = ('M_glass', 'M_head', 'M_tail', 'M_turn', 'M_sign', 'M_light', 'M_beacon_a', 'M_beacon_b')


def material(name):
    m = bpy.data.materials.get(name)
    if m is None:
        m = bpy.data.materials.new(name)
        c = atlas.MATS[name]['color']
        m.diffuse_color = [int(c[i:i + 2], 16) / 255 for i in (1, 3, 5)] + [atlas.MATS[name].get('alpha', 1)]
    return m


def fine(chunk):
    return len(chunk) > 5 and chunk[5]


def resolve(chunk, paint_z):
    """'@色块' 归到图集材质 M_kit，'%色块' 归到夜里会亮的室内材质 M_inside；没有 UV 的面按投影补上。"""
    P, N, m, uv, b = chunk[:5]
    if m[0] in '@%':
        # 整车映射进一个色块：色块自带的上下渐变就成了一点手绘的明暗
        u0, v0, u1, v1 = atlas.swatch(m[1:])
        U = np.empty(P.shape[:2] + (2,))
        U[..., 0] = u0 + (u1 - u0) * (.5 + .4 * np.sin(P[..., 1] * .37 + P[..., 0] * .21))
        U[..., 1] = v0 + (v1 - v0) * np.clip(.08 + .84 * P[..., 2] / paint_z[2], .04, .96)
        return P, N, 'M_inside' if m[0] == '%' else 'M_kit', U, b
    bad = np.isnan(uv).any(axis=(1, 2))
    if bad.any():
        assert m in ('M_paint', 'M_glass') or atlas.MATS[m]['kind'] == 'lamp', f'{m} 有 {bad.sum()} 个面没给图集坐标，位置 {P[bad].min((0, 1)).round(2)}–{P[bad].max((0, 1)).round(2)}'
        uv = uv.copy()
        if m == 'M_paint':
            uv[bad] = atlas.paint_uv(P[bad], N[bad], paint_z)
        elif atlas.MATS[m]['kind'] == 'lamp':
            uv[bad] = atlas.lamp_uv('plain', .5 + .4 * np.sin(P[bad][..., 0] * 3 + P[bad][..., 1] * 3), .5 + .4 * np.sin(P[bad][..., 2] * 9))
        else:
            q, n = P[bad], np.abs(N[bad].mean(1))
            a = n.argmax(1)
            U = np.where((a == 0)[:, None, None], q[..., [1, 2]],
                         np.where((a == 1)[:, None, None], q[..., [0, 2]], q[..., [0, 1]]))
            if m == 'M_glass':
                U = np.stack([(q[..., 1] + q[..., 0] * .8) / 2.6, q[..., 2] / 2.6], -1)
            uv[bad] = U
    return P, N, m, uv, b


def gather(soup, paint_z):
    c = [resolve(x, paint_z) for x in soup.c if len(x[0])]
    names = sorted({x[2] for x in c}, key=lambda n: (list(atlas.MATS).index(n)))
    P = np.concatenate([x[0] for x in c])
    N = np.concatenate([x[1] for x in c])
    M = np.concatenate([np.full(len(x[0]), names.index(x[2])) for x in c])
    U = np.concatenate([x[3] for x in c])
    B = np.concatenate([x[4] for x in c])
    S = np.concatenate([np.full(len(x[0]), fine(x)) for x in soup.c if len(x[0])])
    key = np.round(P.reshape(-1, 3) * 1e5).astype(np.int64)
    _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
    F = inv.reshape(-1, 3)
    co = P.reshape(-1, 3)[first]
    ok = (F[:, 0] != F[:, 1]) & (F[:, 1] != F[:, 2]) & (F[:, 0] != F[:, 2])
    e = co[F]
    ok &= np.linalg.norm(np.cross(e[:, 1] - e[:, 0], e[:, 2] - e[:, 0]), axis=1) > 2e-9
    _, uq = np.unique(np.sort(F, 1), axis=0, return_index=True)
    m = np.zeros(len(F), bool)
    m[uq] = True
    ok &= m
    F, N, M, U, B, S = F[ok], N[ok], M[ok], U[ok], B[ok], S[ok]
    used, F2 = np.unique(F, return_inverse=True)
    return dict(co=co[used], F=F2.reshape(-1, 3), N=N, M=M, U=U, B=B, fine=S, names=names)


_G = (1 + 5 ** .5) / 2


def _dirs(n):
    i = np.arange(n) + .5
    r = np.sqrt(i / n)
    a = 2 * math.pi * i / _G
    return np.stack([r * np.cos(a), r * np.sin(a), np.sqrt(1 - i / n)], 1)


def bvh(parts, ground=True, small=True):
    """射线用的树；small=False 时不含小件（标了 fine 的面），免得门把手、雨刷把车漆弄脏。"""
    V, F, k = [], [], 0
    for g in parts:
        V.append(g['co'])
        F.append((g['F'] if small else g['F'][~g['fine']]) + k)
        k += len(g['co'])
    V, F = np.concatenate(V), np.concatenate(F)
    if ground:
        lo, hi = V.min(0) - 3, V.max(0) + 3
        V = np.vstack([V, [[lo[0], lo[1], 0], [hi[0], lo[1], 0], [hi[0], hi[1], 0], [lo[0], hi[1], 0]]])
        F = np.vstack([F, [[k, k + 1, k + 2], [k, k + 2, k + 3]]])
    return BVHTree.FromPolygons([Vector(v) for v in V], [tuple(map(int, f)) for f in F], all_triangles=True)


def occlusion(g, tree, big=None, rays=28, dist=.5, gain=1.05):
    """逐角点的遮蔽值，写进 g['ao']。大面只受大件（big）遮挡，小件受全部遮挡。"""
    P, N = g['co'][g['F']], g['N']
    out = np.ones(len(P) * 3)
    free = [i for i, n in enumerate(g['names']) if n in NO_AO]
    need = np.repeat(~np.isin(g['M'], free), 3)
    Pf, Nf = P.reshape(-1, 3)[need], N.reshape(-1, 3)[need]
    if len(Pf):
        key = np.hstack([np.round(Pf * 1e4), np.round(Nf * 12)]).astype(np.int64)
        _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
        inv = inv.reshape(-1)
        p, n = Pf[first], unit(Nf[first])
        a = np.where(np.abs(n[:, 2:]) < .9, [[0., 0, 1]], [[1., 0, 0]])
        t = unit(np.cross(a, n))
        b = np.cross(n, t)
        D = _dirs(rays)
        w = D[:, 0, None, None] * t[None] + D[:, 1, None, None] * b[None] + D[:, 2, None, None] * n[None]
        o = p + n * .0075
        occ = np.zeros(len(p))
        small = np.repeat(g['fine'], 3)[need][first]
        for i in range(len(p)):
            cast = (tree if small[i] or big is None else big).ray_cast
            q, s = Vector(o[i]), 0.
            for j in range(rays):
                h = cast(q, Vector(w[j, i]), dist)[3]
                if h is not None:
                    s += 1 - h / dist
            occ[i] = s / rays
        r = np.clip(1.03 - gain * occ, FLOOR, 1)
        out[need] = r[inv]
    g['ao'] = out.reshape(-1, 3)


def to_mesh(name, g):
    me = bpy.data.meshes.new(name)
    co, F = g['co'], g['F']
    n = len(F)
    me.vertices.add(len(co))
    me.vertices.foreach_set('co', co.astype(np.float32).ravel())
    me.loops.add(n * 3)
    me.loops.foreach_set('vertex_index', F.astype(np.int32).ravel())
    me.polygons.add(n)
    me.polygons.foreach_set('loop_start', np.arange(n, dtype=np.int32) * 3)
    for m in g['names']:
        me.materials.append(material(m))
    me.polygons.foreach_set('material_index', g['M'].astype(np.int32))
    me.polygons.foreach_set('use_smooth', np.ones(n, bool))
    me.update(calc_edges=True)
    uv = me.uv_layers.new(name='UVMap')
    uv.uv.foreach_set('vector', g['U'].astype(np.float32).ravel())
    ao = g.get('ao', np.ones((n, 3)))
    col = np.zeros((n * 3, 4), np.float32)
    col[:, 0] = ao.ravel()
    col[:, 2] = np.repeat(g['B'], 3)
    col[:, 3] = 1
    ca = me.color_attributes.new('Col', 'BYTE_COLOR', 'CORNER')
    ca.data.foreach_set('color_srgb', col.ravel())
    me.color_attributes.active_color = ca
    me.normals_split_custom_set(g['N'].reshape(-1, 3).astype(np.float32).tolist())
    bad = me.validate(verbose=False)
    assert not bad, (name, '网格校验改动了数据')
    assert len(me.polygons) == n, (name, len(me.polygons), n)
    return me


class _Clock:
    """导出器里的 datetime 替身：时间戳固定，重跑逐字节一致。"""
    class datetime:
        @staticmethod
        def now(tz=None):
            import datetime as d
            return d.datetime(2026, 4, 7, 8, 0, 0)


def export(path, root, meshes):
    from io_scene_fbx import export_fbx_bin
    export_fbx_bin.datetime = _Clock
    bpy.ops.object.select_all(action='DESELECT')
    for o in [root, *meshes]:
        o.hide_set(False)
        o.select_set(True)
    bpy.context.view_layer.objects.active = root
    bpy.ops.export_scene.fbx(filepath=str(path), **SETTINGS)


def vertex_check(me):
    """自定义法线与几何法线夹角超过 90° 的面，多半是绕向反了；厚度不到 1.5 毫米的狭长碎面不算。"""
    n = len(me.polygons)
    fn = np.empty(n * 3, np.float32)
    me.polygons.foreach_get('normal', fn)
    cn = np.empty(n * 9, np.float32)
    me.corner_normals.foreach_get('vector', cn)
    d = (arr(fn).reshape(-1, 1, 3) * arr(cn).reshape(-1, 3, 3)).sum(2).mean(1)
    co = np.empty(len(me.vertices) * 3, np.float32)
    me.vertices.foreach_get('co', co)
    vi = np.empty(n * 3, np.int32)
    me.loops.foreach_get('vertex_index', vi)
    p = arr(co).reshape(-1, 3)[vi].reshape(-1, 3, 3)
    e = np.linalg.norm(p - np.roll(p, -1, 1), axis=2).max(1)
    ar = np.linalg.norm(np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]), axis=1)
    return int(((d < 0) & (ar / np.maximum(e, 1e-9) > 1.5e-3)).sum())
