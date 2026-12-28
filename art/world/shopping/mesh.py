# -*- coding: utf-8 -*-
"""把几何内核里的面收成 Blender 网格：三角化、遮蔽、切块、写顶点色。"""
import bpy
import numpy as np

from geo import MATS, MI, bake_ao, weld_normals

HALF, CHUNK = 73., 146 / 3


def _fan(n, start):
    """每个面按扇形切三角，返回 (角下标 (t,3), 面号)。"""
    out, own = [], []
    for c in np.unique(n):
        f = np.nonzero(n == c)[0]
        s = start[f]
        for i in range(1, c - 1):
            out.append(np.stack([s, s + i, s + i + 1], 1))
            own.append(f)
    return np.concatenate(out), np.concatenate(own)


def finish(k, ao=True):
    """返回三角形数组（按角展开）。"""
    P, n, start, L, UV, G = k.arrays()
    face = {q: np.array(v) for q, v in dict(mat=k.Mt, b=k.Bs, smooth=k.Sm, obj=k.Ob, tag=k.Tg).items()}
    tc, own = _fan(n, start)
    N, _ = weld_normals(P, L[tc], None)
    if ao:
        skip = np.isin(face['mat'][own], [MI['M_Glass'], MI['M_Roof'], MI['M_Leaf'], MI['M_Lamp']])
        used = np.zeros(len(P), bool)
        used[L[tc].ravel()] = True
        A = np.ones(len(P), np.float32)
        idx = np.nonzero(used)[0]
        back = np.full(len(P), -1)
        back[idx] = np.arange(len(idx))
        t = L[tc]
        size = np.zeros(len(P))
        ar = np.linalg.norm(np.cross(P[t[:, 1]] - P[t[:, 0]], P[t[:, 2]] - P[t[:, 0]]), axis=1) / 2
        for i in range(3):
            np.maximum.at(size, t[:, i], ar)
        A[idx] = bake_ao(P[idx], back[t], N[idx], skip, size[idx] > .22)
        A[np.isin(np.arange(len(P)), np.unique(L[tc][face['mat'][own] == MI['M_Lamp']]))] = 1.
    else:
        A = np.ones(len(P), np.float32)
    # 四边形沿遮蔽更均匀的对角线切
    four = np.nonzero(n == 4)[0]
    s = start[four]
    q = [A[L[s + i]] for i in range(4)]
    flip = np.zeros(len(n), bool)
    flip[four] = (q[0] + q[2]) < (q[1] + q[3]) - 1e-4
    fl = flip[own]
    base = start[own]
    first = tc[:, 1] == base + 1
    tc[fl & first] = np.stack([base, base + 1, base + 3], 1)[fl & first]
    tc[fl & ~first] = np.stack([base + 1, base + 2, base + 3], 1)[fl & ~first]
    V = L[tc]
    e1, e2 = P[V[:, 1]] - P[V[:, 0]], P[V[:, 2]] - P[V[:, 0]]
    area = np.linalg.norm(np.cross(e1, e2), axis=1) / 2
    ok = area > 2e-7
    tc, own, V = tc[ok], own[ok], V[ok]
    return dict(P=P, V=V, uv=UV[tc], g=G[tc], a=A[V], **{q: v[own] for q, v in face.items()})


def groups(k, T):
    """按对象分组：静态的按 3×3 切块，活动件各自成对象。"""
    c = T['P'][T['V']].mean(1)
    col = np.clip(((c[:, 0] + HALF) / CHUNK).astype(int), 0, 2)
    row = np.clip(((c[:, 1] + HALF) / CHUNK).astype(int), 0, 2)
    out = {}
    st = T['obj'] == 0
    for i in range(3):
        for j in range(3):
            m = st & (col == i) & (row == j)
            if m.any():
                out[f'V_{i}_{j}'] = (np.nonzero(m)[0], (0, 0, 0))
    for i, name in enumerate(k.objs[1:], 1):
        m = np.nonzero(T['obj'] == i)[0]
        if len(m):
            out[name] = (m, k.pivot[name])
    return out


def material(name):
    return bpy.data.materials.get(name) or bpy.data.materials.new(name)


def make(name, T, idx, pivot=(0, 0, 0), coll=None):
    """建一个三角网格对象，原点在 pivot。"""
    V = T['V'][idx]
    vid, inv = np.unique(V.ravel(), return_inverse=True)
    me = bpy.data.meshes.new(name)
    nt = len(idx)
    me.vertices.add(len(vid))
    me.vertices.foreach_set('co', (T['P'][vid] - np.array(pivot)).astype(np.float32).ravel())
    me.loops.add(nt * 3)
    me.loops.foreach_set('vertex_index', inv.astype(np.int32).ravel())
    me.polygons.add(nt)
    me.polygons.foreach_set('loop_start', np.arange(0, nt * 3, 3, dtype=np.int32))
    mats = np.unique(T['mat'][idx])
    remap = np.zeros(len(MATS), np.int32)
    for i, m in enumerate(mats):
        remap[m] = i
        me.materials.append(material(MATS[m]))
    me.polygons.foreach_set('material_index', remap[T['mat'][idx]])
    me.polygons.foreach_set('use_smooth', T['smooth'][idx])
    me.update(calc_edges=True)
    uv = me.uv_layers.new(name='UVMap')
    uv.uv.foreach_set('vector', T['uv'][idx].astype(np.float32).ravel())
    col = me.color_attributes.new('Col', 'BYTE_COLOR', 'CORNER')
    C = np.ones((nt, 3, 4), np.float32)
    C[..., 0] = np.round(T['a'][idx] * 255) / 255
    C[..., 1] = np.round(np.clip(T['g'][idx], 0, 1) * 255) / 255
    C[..., 2] = np.round(T['b'][idx][:, None] * 255) / 255
    col.data.foreach_set('color_srgb', C.ravel())
    me.color_attributes.active_color = col
    me.validate()
    ob = bpy.data.objects.new(name, me)
    ob.location = pivot
    (coll or bpy.context.scene.collection).objects.link(ob)
    return ob
