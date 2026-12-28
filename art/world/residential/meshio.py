"""把 Python 列表变成 Blender 网格：三角化、按块切开、算环境光遮蔽、写 UV 和顶点色。"""
import math, os, subprocess, sys, tempfile
from pathlib import Path
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

HERE = Path(__file__).resolve().parent

# 名字 -> 类型、受光色、背光色、贴图、夜里亮度。受光和背光色都会乘到贴图上。
MATS = {
    'M_wall':   dict(kind='opaque', color='#FFFFFF', shade='#C8C3E3', tex='wall.png', night=0),
    'M_stone':  dict(kind='opaque', color='#FFFFFF', shade='#B9B5DA', tex='stone.png', night=0),
    'M_roof':   dict(kind='opaque', color='#FFFFFF', shade='#B2B0DC', tex='roof.png', night=0),
    'M_ground': dict(kind='ground', color='#FFFFFF', shade='#B3B6DD', tex='ground.png', night=0),
    'M_paint':  dict(kind='opaque', color='#FFFFFF', shade='#C2BDDF', tex='paint.png', night=0),
    'M_window': dict(kind='window', color='#FFFFFF', shade='#CBCDEC', tex='window.png', night=1.2),
    'M_glass':  dict(kind='glass', color='#D8EEF8', shade='#A9BFE0', tex='', night=0, alpha=.3),
    'M_sign':   dict(kind='sign', color='#FFFFFF', shade='#C4C1E2', tex='sign.png', night=1.4),
    'M_print':  dict(kind='opaque', color='#FFFFFF', shade='#C4C1E2', tex='sign.png', night=0),
    'M_leaf':   dict(kind='cutout', color='#FFFFFF', shade='#AABBD6', tex='leaf.png', night=0),
    'M_lamp':   dict(kind='lamp', color='#FFF3D6', shade='#E6DCE6', tex='', night=2.4),
}
ORDER = list(MATS)


def full_reg(reg):
    """补上没有贴图的两种材质。"""
    one = dict(kind='sw', u0=0., v0=0., u1=1., v1=1., w=.6, h=.6)
    reg = dict(reg)
    reg['glass'] = dict(one, mat='M_glass')
    reg['M_lamp'] = dict(one, mat='M_lamp')
    return reg


def arrays(s, wind=True):
    """Sink -> 三角形数组。"""
    V = np.array(s.V, np.float64).reshape(-1, 3)
    T, U, M, S, G, B, A, Q = [], [], [], [], [], [], [], []
    for mat, sm, idx, uv, b, g, a in s.F:
        m = ORDER.index(mat)
        n = len(idx)
        g = g or (0.,) * n
        nb = [(idx[i - 1], idx[(i + 1) % n]) for i in range(n)]
        for i in range(1, n - 1):
            T.append((idx[0], idx[i], idx[i + 1]))
            Q.append((nb[0], nb[i], nb[i + 1]))
            U.append((uv[0], uv[i], uv[i + 1]))
            G.append((g[0], g[i], g[i + 1]))
            M.append(m)
            S.append(sm)
            B.append(b)
            A.append(a)
    T, U = np.array(T, np.int64).reshape(-1, 3), np.array(U, np.float64).reshape(-1, 3, 2)
    P = V[T]
    ar = np.linalg.norm(np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]), axis=1)
    ok = ar > 1e-9
    return dict(V=V, Q=np.array(Q, np.int64).reshape(-1, 3, 2)[ok], T=T[ok], U=U[ok], M=np.array(M, np.int64)[ok], S=np.array(S, bool)[ok], G=np.array(G, np.float64).reshape(-1, 3)[ok],
                B=np.array(B, np.float64)[ok], A=np.array(A, np.float64)[ok], dropped=int((~ok).sum()))


def normals(d):
    """每个三角形的面法线，以及每个角用来着色的法线（平滑面取顶点平均）。"""
    P = d['V'][d['T']]
    n = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])
    f = n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
    c = np.repeat(f[:, None], 3, 1)
    sm = d['S']
    if sm.any():
        acc = np.zeros_like(d['V'])
        for i in range(3):
            np.add.at(acc, d['T'][sm, i], n[sm])
        acc /= np.maximum(np.linalg.norm(acc, axis=1, keepdims=True), 1e-12)
        c[sm] = acc[d['T'][sm]]
    return f, c


def hemi(n):
    out = []
    for i in range(n):
        r = math.sqrt((i + .5) / n)
        t = math.pi * (3 - math.sqrt(5)) * i
        out.append((r * math.cos(t), r * math.sin(t), math.sqrt(max(0., 1 - r * r))))
    return out


RAYS, REACH = 26, 1.7


def ao_part(path, k, n):
    """子进程：给第 k 份采样点打射线。"""
    z = np.load(path)
    bvh = BVHTree.FromPolygons([tuple(p) for p in z['V'].tolist()], z['T'].tolist(), all_triangles=True)
    P, N = z['P'][k::n].tolist(), z['N'][k::n].tolist()
    H = hemi(RAYS)
    cache = {}
    out = np.empty(len(P))
    cast = bvh.ray_cast
    for i, (p, q) in enumerate(zip(P, N)):
        key = (round(q[0], 2), round(q[1], 2), round(q[2], 2))
        D = cache.get(key)
        if D is None:
            a = Vector(q)
            t = a.orthogonal().normalized()
            b = a.cross(t)
            D = cache[key] = [t * x + b * y + a * z for x, y, z in H]
        o = Vector(p)
        s = 0.
        for d in D:
            h = cast(o, d, REACH)[3]
            if h is not None:
                s += 1. - .75 * h / REACH
        out[i] = s / RAYS
    np.save(path[:-4] + '_%d.npy' % k, out)


def bake_ao(d, occl, jobs=4):
    """给 d 的每个三角形角算 R。occl：参与遮挡的数组列表。"""
    f, _ = normals(d)
    P = d['V'][d['T']]
    c = P.mean(1, keepdims=True)
    S = P + f[:, None] * .012
    for j in (0, 1):                             # 沿原多边形的两条边各往里挪一截，躲开窗框、线脚；边越长挪得越多
        e = d['V'][d['Q'][:, :, j]] - P
        L = np.linalg.norm(e, axis=2, keepdims=True)
        S = S + e / np.maximum(L, 1e-9) * np.minimum(L * .42, np.maximum(.14, L * .16))
    N = np.repeat(f[:, None], 3, 1)
    big = np.maximum.reduce([np.linalg.norm(P[:, i] - P[:, i - 1], axis=1) for i in range(3)])
    small = big < .16
    S[small] = c[small] + f[small][:, None] * .012
    S, N = S.reshape(-1, 3), N.reshape(-1, 3)
    q = np.round(np.concatenate([S * 50, N * 20], 1)).astype(np.int64)          # 2 厘米内同朝向的点只打一次
    _, first, inv = np.unique(q, axis=0, return_index=True, return_inverse=True)
    inv = inv.reshape(-1)
    vs, ts, o = [], [], 0
    skip = [ORDER.index('M_leaf'), ORDER.index('M_glass')]
    for a in occl:
        t = a['T'][~np.isin(a['M'], skip)]
        vs.append(a['V'])
        ts.append(t + o)
        o += len(a['V'])
    with tempfile.TemporaryDirectory() as td:
        path = td + '/ao.npz'
        np.savez(path, V=np.concatenate(vs), T=np.concatenate(ts), P=S[first], N=N[first])
        ps = [subprocess.Popen([sys.executable, str(HERE / 'meshio.py'), 'ao', path, str(i), str(jobs)]) for i in range(jobs)]
        assert all(p.wait() == 0 for p in ps)
        occ = np.empty(len(first))
        for i in range(jobs):
            occ[i::jobs] = np.load(path[:-4] + '_%d.npy' % i)
    occ = occ[inv]
    # 同一位置、同一朝向的角再平均一次，去掉三角形之间的跳变
    p = P.reshape(-1, 3)
    q = np.round(np.concatenate([p * 100, N * 10], 1)).astype(np.int64)
    _, inv = np.unique(q, axis=0, return_inverse=True)
    inv = inv.reshape(-1)
    m = np.bincount(inv, occ) / np.bincount(inv)
    occ = m[inv].reshape(-1, 3)
    sm = d['S']                                  # 曲面：共用顶点的角取平均，圆管、球、罐子上才不会一格格的
    if sm.any():
        t, n = d['T'][sm].reshape(-1), len(d['V'])
        occ[sm] = (np.bincount(t, occ[sm].reshape(-1), n) / np.maximum(np.bincount(t, minlength=n), 1))[t].reshape(-1, 3)
    R = np.clip(1.03 - .66 * occ, .52, 1.) * d['A'][:, None]
    R[np.isin(d['M'], [ORDER.index(n) for n in ('M_leaf', 'M_lamp', 'M_glass')])] = 1.
    return np.clip(R, .5, 1.)


def subset(d, mask):
    """取一部分三角形并压紧顶点。"""
    T = d['T'][mask]
    u, inv = np.unique(T.reshape(-1), return_inverse=True)
    o = {k: d[k][mask] for k in ('U', 'M', 'S', 'G', 'B', 'A')}
    if 'R' in d:
        o['R'] = d['R'][mask]
    o['V'], o['T'] = d['V'][u], inv.reshape(-1, 3)
    return o


def make(name, d, mats, coll, origin=(0., 0., 0.), root=None):
    """建一个对象，origin 是它的原点（活动件放在转轴上）。"""
    me = bpy.data.meshes.new(name)
    V, T = d['V'] - np.array(origin), d['T']
    n = len(T)
    me.vertices.add(len(V))
    me.vertices.foreach_set('co', V.astype(np.float32).reshape(-1))
    me.loops.add(3 * n)
    me.loops.foreach_set('vertex_index', T.astype(np.int32).reshape(-1))
    me.polygons.add(n)
    me.polygons.foreach_set('loop_start', np.arange(0, 3 * n, 3, dtype=np.int32))
    used = sorted(set(d['M'].tolist()))
    for m in used:
        me.materials.append(mats[ORDER[m]])
    lut = np.zeros(len(ORDER), np.int32)
    lut[used] = np.arange(len(used))
    me.polygons.foreach_set('material_index', lut[d['M']])
    me.update(calc_edges=True)
    me.polygons.foreach_set('use_smooth', d['S'])
    uv = me.uv_layers.new(name='UVMap')
    uv.data.foreach_set('uv', d['U'].astype(np.float32).reshape(-1))
    col = me.color_attributes.new('Col', 'BYTE_COLOR', 'CORNER')
    c = np.ones((n, 3, 4), np.float32)
    c[..., 0] = d['R'] if 'R' in d else 1.
    c[..., 1] = d['G']
    c[..., 2] = d['B'][:, None]
    col.data.foreach_set('color_srgb', c.reshape(-1))
    me.color_attributes.active_color_index = 0
    me.color_attributes.render_color_index = 0
    assert not me.validate(verbose=False), name
    o = bpy.data.objects.new(name, me)
    o.location = origin
    coll.objects.link(o)
    if root:
        o.parent = root
    return o


if __name__ == '__main__' and len(sys.argv) > 1 and sys.argv[1] == 'ao':
    ao_part(sys.argv[2], int(sys.argv[3]), int(sys.argv[4]))
