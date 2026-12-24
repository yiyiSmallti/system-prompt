"""numpy 数组和 Blender 网格之间的小工具。"""
import bpy
import numpy as np


def make(name, verts, faces, mat=None, smooth=True, uv=None, collection=None):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(map(float, v)) for v in verts], [], [tuple(int(i) for i in f) for f in faces])
    me.validate(clean_customdata=False)
    me.update()
    if smooth:
        me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    ob = bpy.data.objects.new(name, me)
    (collection or bpy.context.scene.collection).objects.link(ob)
    if mat is not None:
        for m in (mat if isinstance(mat, (list, tuple)) else [mat]):
            me.materials.append(m)
    if uv is not None:
        lay = me.uv_layers.new(name="UVMap")
        uv = np.asarray(uv, float)
        li = np.empty(len(me.loops), int)
        me.loops.foreach_get("vertex_index", li)
        lay.data.foreach_set("uv", uv[li].ravel())
    return ob


def prune(p, faces):
    """去掉没人用的顶点。"""
    used = np.unique(np.concatenate([np.asarray(f) for f in faces]))
    m = -np.ones(len(p), int)
    m[used] = np.arange(len(used))
    return p[used], [[int(m[i]) for i in f] for f in faces], used


def join(parts):
    """[(verts, faces), ...] -> (verts, faces)"""
    P, F, n = [], [], 0
    for p, f in parts:
        P.append(np.asarray(p, float))
        F += [[int(i) + n for i in q] for q in f]
        n += len(p)
    return np.concatenate(P), F


def loft(rings, closed=True, caps=(False, False)):
    """rings: (m, n, 3)。相邻圈之间铺四边面，点序逆时针（从圈的行进方向看）时法线朝外。"""
    R = np.asarray(rings, float)
    m, n, _ = R.shape
    F = []
    for i in range(m - 1):
        for j in range(n if closed else n - 1):
            a, b = i * n + j, i * n + (j + 1) % n
            F.append([a, b, b + n, a + n])
    P = R.reshape(-1, 3)
    if caps[0]:
        P = np.concatenate([P, R[0].mean(0)[None]])
        F += [[(j + 1) % n, j, len(P) - 1] for j in range(n)]
    if caps[1]:
        P = np.concatenate([P, R[-1].mean(0)[None]])
        o = (m - 1) * n
        F += [[o + j, o + (j + 1) % n, len(P) - 1] for j in range(n)]
    return P, F


def mirror_x(p, faces):
    q = np.asarray(p, float).copy()
    q[:, 0] *= -1
    return q, [list(f)[::-1] for f in faces]


def flip(faces):
    return [list(f)[::-1] for f in faces]


def catmull(pts, n, alpha=0.5, closed=False):
    """过点的向心 Catmull-Rom 曲线，等弧长重采样成 n 点。"""
    from scipy.interpolate import CubicSpline
    P = np.asarray(pts, float)
    d = np.linalg.norm(np.diff(P, axis=0), axis=1) ** alpha
    t = np.concatenate([[0], np.cumsum(np.maximum(d, 1e-6))])
    s = CubicSpline(t, P, axis=0, bc_type="natural")
    u = np.linspace(0, t[-1], max(200, n * 8))
    q = s(u)
    L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))])
    v = np.interp(np.linspace(0, L[-1], n), L, u)
    return s(v)
