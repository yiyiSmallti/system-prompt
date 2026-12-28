"""把零件收成一间房：按对象和材质合并、算顶点 AO、建 bpy 网格、导出 FBX / 碰撞体 / json。

坐标：Blender (x 东, y 北, z 上) = Unity (x, z, y)。json 一律写 Unity 坐标。
"""
import datetime
import json
import math
import multiprocessing as mp
import os
from pathlib import Path

import numpy as np

import geo
from geo import Grp, Part, corner_normals, face_normals
from paint import PNAMES, PH, PW, PBAND

BASE = Path(__file__).resolve().parent
REPO = BASE.parents[2]
OUT = Path(os.environ.get('HOME_ROOMS_OUT') or REPO / 'game/Assets/SystemPrompt/Resources/World/home_rooms')
EMPTY = dict(spawns=[], doors=[], spots=[], stands=[], walk={'nodes': [], 'edges': []}, props=[], lamps=[], sounds=[], movers=[], areas=[])


def uni(x, y, z):
    """Blender -> Unity，毫米取整"""
    return [round(float(x), 3) + 0.0, round(float(z), 3) + 0.0, round(float(y), 3) + 0.0]


class Room:
    def __init__(s, key, name):
        s.key, s.name = key, name
        s.objs, s.pivot, s.cols, s.cpiv = {}, {}, {}, {}
        s.lay = json.loads(json.dumps(EMPTY))
        s.default = 'M_home'                         # 零件没写材质时用哪个

    # ---- 看得见的
    def add(s, *ps, to='V_0_0'):
        g = Grp().add(*ps)
        s.objs.setdefault(to, Grp()).extend(g)
        return g

    def place(s, g, x, y, z=0.0, yaw=180, solid=None, to='V_0_0', pad=0.0):
        """放一件家具；solid：True 用外接盒，数字是碰撞盒的高度"""
        g = Grp().add(g).put(x, y, z, yaw)
        s.add(g, to=to)
        if solid:
            v = np.concatenate([p.v for p in g])
            lo, hi = v.min(0), v.max(0)
            s.solid(lo[0] - pad, lo[1] - pad, lo[2] if solid is True else z, hi[0] + pad, hi[1] + pad, hi[2] if solid is True else z + solid)
        return g

    def mover(s, name, pivot, g, kind, axis, amount, seconds, on):
        """会动的对象：原点在 pivot（Blender 坐标）；axis 写 Unity 坐标"""
        s.objs[name] = Grp().add(g)
        s.pivot[name] = tuple(pivot)
        s.lay['movers'].append(dict(object=name, kind=kind, axis=list(axis), amount=amount, seconds=seconds, on=on))

    # ---- 碰撞体
    def solid(s, x0, y0, z0, x1, y1, z1, to='C_static', pivot=None):
        p = geo.box(x0, y0, z0, x1, y1, z1, 0)
        s.cols.setdefault(to, []).append((p.v, p.f))
        if pivot is not None:
            s.cpiv[to] = tuple(pivot)

    def solidm(s, v, f, to='C_static'):
        s.cols.setdefault(to, []).append((np.asarray(v, float), np.array([tuple(q) + (-1,) * (4 - len(q)) for q in f])))

    # ---- 点位
    def spot(s, id, kind, name, x, y, z, yaw):
        s.lay['spots'].append(dict(id=id, kind=kind, name=name, pos=uni(x, y, z), yaw=yaw))

    def stand(s, x, y, z, yaw, pose='stand', who='any'):
        s.lay['stands'].append(dict(pos=uni(x, y, z), yaw=yaw, pose=pose, who=who))

    def lamp(s, id, x, y, z, color, rng, kind='indoor'):
        s.lay['lamps'].append(dict(id=id, pos=uni(x, y, z), color=color, range=rng, kind=kind))

    def door(s, id, name, x, y, z, yaw, width):
        s.lay['doors'].append(dict(id=id, name=name, pos=uni(x, y, z), yaw=yaw, width=width))

    def spawn(s, id, x, y, z, yaw):
        s.lay['spawns'].append(dict(id=id, pos=uni(x, y, z), yaw=yaw))

    def walk(s, nodes, edges):
        s.lay['walk'] = dict(nodes=[uni(*n) for n in nodes], edges=[list(e) for e in edges])

    def area(s, name, x0, y0, x1, y1):
        s.lay['areas'].append(dict(name=name, center=[round((x0 + x1) / 2, 3), round((y0 + y1) / 2, 3)], size=[round(x1 - x0, 3), round(y1 - y0, 3)]))

    def sound(s, kind, x, y, z, r):
        s.lay['sounds'].append(dict(kind=kind, pos=uni(x, y, z), radius=r))

    def layout(s):
        return dict(key=s.key, version=1, **{k: s.lay[k] for k in EMPTY})


# ------------------------------------------------------------ 零件 -> 数组

PIX = {n: i for i, n in enumerate(PNAMES)}


def pal_corner(p):
    """调色板 UV：同一零件里按高度取「下深上浅」，棱边面取亮的那条"""
    i = PIX[p.col]
    c, r = i % (2048 // PW), i // (2048 // PW)
    q = np.where(p.f < 0, 0, p.f)
    z = p.v[:, 2]
    lo, hi = p.span if p.span else (z.min(), z.max())
    t = np.full(q.shape, .62) if hi - lo < .012 else np.clip((z[q] - lo) / (hi - lo), 0, 1)
    if hi - lo >= .012 and not p.span:
        k = min(1.0, (hi - lo) / .12)            # 很矮的零件渐变也浅一点
        t = .62 + (t - .62) * (.35 + .65 * k)
    x = c * PW + np.where(p.e, 12, 4)[:, None] + np.zeros(q.shape)
    y = 2048 - PBAND + r * PH + PH - 6 - t * (PH - 12)
    return np.stack([x / 2048, 1 - y / 2048], -1)


def tris_of(parts, default='M_home'):
    """合并成一个对象的三角形数组"""
    V, T, UV, N, G, B, M, O, S, H, names = [], [], [], [], [], [], [], [], [], [], []
    off = 0
    for ip, p in enumerate(parts):
        if p is None or not len(p.f):
            continue
        assert p.uv is not None or p.col, '零件既没有贴图也没有颜色'
        assert np.isfinite(p.v).all(), '坐标有坏数'
        uv = p.uv if p.uv is not None else pal_corner(p)
        if p.nv is not None:
            nn = p.nv[np.where(p.f < 0, 0, p.f)]
        else:
            nn = corner_normals(p.v, p.f, np.full(len(p.f), float(p.ang)))
        m = p.m or default
        if m not in names:
            names.append(m)
        mi = names.index(m)
        f = p.f
        tri = f[:, 3] < 0
        a = p.v[np.where(f < 0, 0, f)]
        d02 = np.linalg.norm(a[:, 0] - a[:, 2], axis=1)
        d13 = np.linalg.norm(a[:, 1] - a[:, 3], axis=1)
        s1 = ~tri & (d02 <= d13 + 1e-7)
        s2 = ~tri & ~s1
        for sel, ix in ((tri, (0, 1, 2)), (s1, (0, 1, 2)), (s1, (0, 2, 3)), (s2, (0, 1, 3)), (s2, (1, 2, 3))):
            if not sel.any():
                continue
            ix = list(ix)
            T.append(f[sel][:, ix] + off)
            UV.append(uv[sel][:, ix])
            N.append(nn[sel][:, ix])
            G.append(p.g[f[sel][:, ix]])
            B.append(np.repeat(p.b[sel][:, None], 3, 1))
            M.append(np.full(sel.sum(), mi))
            O.append(np.full(sel.sum(), p.occ))
            S.append(np.full(sel.sum(), ip))
            H.append(np.ones((sel.sum(), 3)) if p.sh is None else p.sh[f[sel][:, ix]])
        V.append(p.v)
        off += len(p.v)
    V, T, UV, N, G, B, M, O, S, H = (np.concatenate(q) for q in (V, T, UV, N, G, B, M, O, S, H))
    # 去掉退化三角形
    ar = np.linalg.norm(np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]), axis=1) / 2
    ok = ar > 1e-9
    T, UV, N, G, B, M, O, S, H = (q[ok] for q in (T, UV, N, G, B, M, O, S, H))
    used = np.unique(T)
    mp_ = np.zeros(len(V), np.int64)
    mp_[used] = np.arange(len(used))
    o = np.argsort(M, kind='stable')
    return dict(V=V[used], T=mp_[T][o], UV=UV[o], N=N[o], G=G[o], B=B[o], M=M[o], O=O[o], S=S[o], H=H[o], names=names)


# ------------------------------------------------------------ AO

_B = {}


def _dirs(n):
    i = np.arange(n) + .5
    r, a = np.sqrt(i / n), i * math.pi * (3 - math.sqrt(5))
    return np.c_[r * np.cos(a), r * np.sin(a), np.sqrt(1 - r * r)]


def _ao_job(rg):
    from mathutils import Vector
    P, N, D, bvh, far = _B['P'], _B['N'], _B['D'], _B['bvh'], _B['far']
    out = np.zeros(rg[1] - rg[0])
    cast = bvh.ray_cast
    for k in range(*rg):
        n = N[k]
        u = np.cross(n, (0, 0, 1.0) if abs(n[2]) < .9 else (1.0, 0, 0))
        u /= np.linalg.norm(u)
        w = np.cross(n, u)
        W = D[:, :1] * u + D[:, 1:2] * w + D[:, 2:3] * n
        o = Vector(P[k] + n * .0025)
        s = 0.0
        for d in W.tolist():
            h = cast(o, d, far)[3]
            if h is not None:
                s += 1 - h / far
        out[k - rg[0]] = s / len(W)
    return out


def bake_ao(datas, occl, rays=36, far=.60, k=.80, lo=.58):
    """给每个三角形角算 AO。datas：要写结果的对象；occl：挡光的三角形 [(V,T)...]"""
    from mathutils.bvhtree import BVHTree
    V, T, off = [], [], 0
    for v, t in occl:
        V.append(v); T.append(t + off); off += len(v)
    V, T = np.concatenate(V), np.concatenate(T)
    bvh = BVHTree.FromPolygons(V.tolist(), T.tolist(), all_triangles=True)
    keys, spans, a = [], [], 0
    for d in datas:
        P = d['V'][d['T']].reshape(-1, 3)
        N = d['N'].reshape(-1, 3)
        keys.append(np.c_[np.round(P * 400), np.round(N * 6)].astype(np.int64))
        spans.append((a, a + len(P)))
        a += len(P)
    K = np.concatenate(keys)
    U, first, inv = np.unique(K, axis=0, return_index=True, return_inverse=True)
    inv = inv.reshape(-1)
    P = np.concatenate([d['V'][d['T']].reshape(-1, 3) for d in datas])[first]
    N = np.concatenate([d['N'].reshape(-1, 3) for d in datas])[first]
    N = N / (np.linalg.norm(N, axis=1, keepdims=True) + 1e-12)
    _B.update(P=P, N=N, D=_dirs(rays), bvh=bvh, far=far)
    n = len(P)
    step = max(1, n // 64)
    jobs = [(i, min(n, i + step)) for i in range(0, n, step)]
    with mp.get_context('fork').Pool(min(4, os.cpu_count() or 1)) as pool:
        r = np.concatenate(pool.map(_ao_job, jobs))
    _B.clear()
    ao = np.clip(1 - k * r, lo, 1)[inv]
    for d, (a, b) in zip(datas, spans):
        d['R'] = ao[a:b].reshape(-1, 3)
    return n


_C = {}


def _cull_job(rg):
    from mathutils import Vector
    P, N, E, bvh, near = _C['P'], _C['N'], _C['E'], _C['bvh'], _C['near']
    seen = np.zeros(rg[1] - rg[0], bool)
    rs = np.random.RandomState(rg[0])
    cast = bvh.ray_cast
    for k in range(*rg):
        n = N[k]
        for q in P[k]:
            o = q + n * .0015
            d = E - o
            ln = np.linalg.norm(d, axis=1)
            ok = np.nonzero(d @ n > .015 * ln)[0]
            if not len(ok):
                continue
            ok = ok[np.argsort(ln[ok])]
            if len(ok) > near * 2:                    # 近处的都试，远处的抽一些
                ok = np.concatenate([ok[:near], rs.choice(ok[near:], near, False)])
            ov = Vector(o)
            D = (d[ok] / ln[ok, None]).tolist()
            L = (ln[ok] - .004).tolist()
            for a, b in zip(D, L):
                if cast(ov, a, b)[0] is None:
                    seen[k - rg[0]] = True
                    break
            if seen[k - rg[0]]:
                break
    return seen


def _seen(P, N, E, bvh, near):
    """每个三角形的采样点里，有没有哪个能被某个相机位置看到"""
    _C.update(P=P, N=N, E=E, bvh=bvh, near=near)
    m = len(P)
    step = max(1, m // 96)
    with mp.get_context('fork').Pool(min(4, os.cpu_count() or 1)) as pool:
        ok = np.concatenate(pool.map(_cull_job, [(i, min(m, i + step)) for i in range(0, m, step)], chunksize=1))
    _C.clear()
    return ok


def cull(data, eyes, only, soft=(), near=70):
    """删掉从哪儿都看不见的三角形（柜子背面、贴墙贴地的面、埋在里面的面）。

    eyes 是相机可能到的位置；会动的对象和天花板不算遮挡。返回删掉的个数"""
    from mathutils.bvhtree import BVHTree
    V, T, off = [], [], 0
    for n, d in data.items():
        if n.startswith('A_') or n == 'Ceiling':
            continue
        bad = [i for i, m in enumerate(d['names']) if m in soft]
        V.append(d['V']); T.append(d['T'][~np.isin(d['M'], bad)] + off); off += len(d['V'])
    V, T = np.concatenate(V), np.concatenate(T)
    bvh = BVHTree.FromPolygons(V.tolist(), T.tolist(), all_triangles=True)
    E = np.asarray(eyes, float)
    cut = {}
    for n in only:
        d = data[n]
        a = d['V'][d['T']]
        c = a.mean(1)
        fn = np.cross(a[:, 1] - a[:, 0], a[:, 2] - a[:, 0])
        fn /= np.linalg.norm(fn, axis=1, keepdims=True) + 1e-20
        ok = _seen(np.stack([c] + [c + (a[:, i] - c) * .82 for i in range(3)], 1), fn, E, bvh, near)
        # 大块的三角形只露一条窄边时四个点碰不到，被删的再用密点复查一遍
        big = np.linalg.norm(a - np.roll(a, 1, 1), axis=2).max(1) > .10
        re_ = np.where(~ok & big)[0]
        if len(re_):
            g = 7
            W = np.array([(i, j, g - i - j) for i in range(g + 1) for j in range(g + 1 - i)], float)
            W = (W + .10) / (g + .30)
            ok[re_] = _seen(np.einsum('kc,tcx->tkx', W, a[re_]), fn[re_], E, bvh, near)
        for k in ('T', 'UV', 'N', 'G', 'B', 'M', 'O', 'S', 'H'):
            d[k] = d[k][ok]
        used = np.unique(d['T'])
        mp_ = np.zeros(len(d['V']), np.int64)
        mp_[used] = np.arange(len(used))
        d['V'], d['T'] = d['V'][used], mp_[d['T']]
        cut[n] = int((~ok).sum())
    return cut


def finish(room, soft=(), skip=(), eyes=None):
    """算好一间房所有对象的数组。soft 里的材质不挡光（玻璃、纱、背景）；skip 里的对象不算 AO"""
    data = {n: tris_of(g, room.default) for n, g in room.objs.items()}
    occ = []                                         # 挡光的用删面之前的完整模型
    for n, d in data.items():
        if n in skip:
            continue
        bad = [i for i, m in enumerate(d['names']) if m in soft]
        occ.append((d['V'], d['T'][~np.isin(d['M'], bad) & d['O']]))
    room.cut = cull(data, eyes, [n for n in data if n.startswith('V_')], soft) if eyes is not None else {}
    todo = [d for n, d in data.items() if n not in skip]
    pts = bake_ao(todo, occ)
    for n, d in data.items():
        if n in skip:
            d['R'] = np.ones(d['T'].shape)
        d['R'] = np.clip(d['R'] * d['H'], .52, 1)
        for i, m in enumerate(d['names']):          # 发光件和玻璃不压暗
            if m in soft or m.startswith('M_lamp') or m.startswith('M_screen'):
                d['R'][d['M'] == i] = 1.0
        d['pivot'] = np.array(room.pivot.get(n, (0, 0, 0)), float)
    cols = {}
    for n, L in room.cols.items():
        V, T, off = [], [], 0
        for v, f in L:
            t = f[:, 3] < 0
            q = [f[t][:, [0, 1, 2]], f[~t][:, [0, 1, 2]], f[~t][:, [0, 2, 3]]]
            V.append(v); T.append(np.concatenate(q) + off); off += len(v)
        cols[n] = dict(V=np.concatenate(V), T=np.concatenate(T), pivot=np.array(room.cpiv.get(n, (0, 0, 0)), float))
    return data, cols, pts


# ------------------------------------------------------------ bpy

def bpy_mesh(name, d, mats):
    import bpy
    me = bpy.data.meshes.new(name)
    v = d['V'] - d['pivot']
    n = len(d['T'])
    me.vertices.add(len(v))
    me.vertices.foreach_set('co', v.astype(np.float32).ravel())
    me.loops.add(n * 3)
    me.loops.foreach_set('vertex_index', d['T'].astype(np.int32).ravel())
    me.polygons.add(n)
    me.polygons.foreach_set('loop_start', np.arange(0, n * 3, 3, dtype=np.int32))
    if 'UV' in d:
        for m in d['names']:
            me.materials.append(mats[m])
        me.polygons.foreach_set('material_index', d['M'].astype(np.int32))
        uv = me.uv_layers.new(name='UVMap')
        uv.data.foreach_set('uv', d['UV'].astype(np.float32).ravel())
        c = me.color_attributes.new('Col', 'BYTE_COLOR', 'CORNER')
        a = np.stack([d['R'], d['G'], d['B'], np.ones_like(d['R'])], -1)
        c.data.foreach_set('color_srgb', a.astype(np.float32).ravel())
        me.color_attributes.active_color = c
        me.color_attributes.render_color_index = 0
    me.update(calc_edges=True)
    if 'N' in d:
        me.polygons.foreach_set('use_smooth', np.ones(n, bool))
        nn = d['N'].reshape(-1, 3)
        nn = nn / (np.linalg.norm(nn, axis=1, keepdims=True) + 1e-12)
        me.normals_split_custom_set(nn.tolist())
    assert not me.validate(verbose=False), name + ' 网格有问题'
    ob = bpy.data.objects.new(name, me)
    ob.location = d['pivot'].tolist()
    return ob


def build_scene(rooms, mats):
    """rooms=[(房间id, data, cols)]。每间一个集合、一个原点处的根 Empty"""
    import bpy
    for key, data, cols in rooms:
        for suf, src in (('', data), ('_col', cols)):
            col = bpy.data.collections.new(key + suf)
            bpy.context.scene.collection.children.link(col)
            root = bpy.data.objects.new(key + suf, None)
            root.empty_display_size = .3
            col.objects.link(root)
            for n, d in src.items():
                ob = bpy_mesh(n if not suf else n, d, mats)
                ob.parent = root
                col.objects.link(ob)
    bpy.context.view_layer.update()


SETTINGS = dict(axis_forward='-Z', axis_up='Y', apply_scale_options='FBX_SCALE_UNITS',
                bake_space_transform=True, mesh_smooth_type='FACE', object_types={'MESH', 'EMPTY'},
                use_selection=True, add_leaf_bones=False, bake_anim=False, use_mesh_modifiers=True,
                path_mode='STRIP', use_custom_props=True)


def freeze_fbx():
    """FBX 头里的时间写死，同样的输入导出同样的字节"""
    from io_scene_fbx import export_fbx_bin as E

    class _Fixed(datetime.datetime):
        @classmethod
        def now(cls, tz=None):
            return cls(2026, 4, 6, 3, 0, 0, tzinfo=tz)

    class _Mod:
        timezone, timedelta = datetime.timezone, datetime.timedelta
        datetime = _Fixed
    E.datetime = _Mod if hasattr(E.datetime, 'datetime') else _Fixed


def export(path, root):
    """照抄 assets/scenes/cache_sea_deep/export_fbx.py 的 scene=True：世界矩阵左乘绕 Z 转 180°"""
    import bpy
    from mathutils import Matrix
    rotation = Matrix.Rotation(math.pi, 4, 'Z')
    kids = [o for o in root.children if o.type == 'MESH']
    keep = [(o, o.matrix_world.copy()) for o in kids]
    for o, m in keep:
        o.matrix_world = rotation @ m
    bpy.context.view_layer.update()
    bpy.ops.object.select_all(action='DESELECT')
    for o in [root] + kids:
        o.hide_set(False); o.select_set(True)
    bpy.context.view_layer.objects.active = root
    path.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.export_scene.fbx(filepath=str(path), **SETTINGS)
    for o, m in keep:
        o.matrix_world = m
    bpy.context.view_layer.update()


def dump_json(path, obj):
    """每条一行，方便看和比对"""
    def one(x):
        return json.dumps(x, ensure_ascii=False, separators=(', ', ': '))
    L = []
    for k, v in obj.items():
        if isinstance(v, list) and v:
            L.append(' %s: [\n  %s\n ]' % (json.dumps(k), ',\n  '.join(one(x) for x in v)))
        elif k == 'walk':
            L.append(' "walk": {\n  "nodes": %s,\n  "edges": %s\n }' % (one(v['nodes']), one(v['edges'])))
        else:
            L.append(' %s: %s' % (json.dumps(k, ensure_ascii=False), one(v)))
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text('{\n' + ',\n'.join(L) + '\n}\n', encoding='utf-8')
