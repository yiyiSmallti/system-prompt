# -*- coding: utf-8 -*-
"""几何落到 Blender：法线、三角化、顶点色 AO、材质、FBX 导出、预览渲染。"""
import datetime
import json
import math
import os
import time
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
from mathutils.geometry import tessellate_polygon
from PIL import Image, ImageDraw, ImageFilter, ImageFont

import paint

BASE = Path(__file__).resolve().parent
REPO = BASE.parents[2]
OUT = Path(os.environ.get('SRB_OUT') or REPO / 'game/Assets/SystemPrompt/Resources/World/shop_rooms_b')
TEX = OUT / 'tex'
SUN = Vector((-.42, -.62, .72)).normalized()       # 预览用的主光方向（指向光源），从门窗一侧照进来

# 与 assets/scenes/cache_sea_deep/export_fbx.py 原样一致
SCENE_ROTATION = Matrix.Rotation(math.pi, 4, 'Z')
SETTINGS = dict(axis_forward='-Z', axis_up='Y', apply_scale_options='FBX_SCALE_UNITS',
                bake_space_transform=True, mesh_smooth_type='FACE', object_types={'MESH', 'EMPTY'},
                use_selection=True, add_leaf_bones=False, bake_anim=False, use_mesh_modifiers=True,
                path_mode='STRIP', use_custom_props=True)


# ------------------------------------------------------------------ 数组

def corner_normals(V, F, crease):
    """面积加权、按折角分组的角法线。大平面保持平直，倒角自然过渡。"""
    ln = np.array([len(f) for f in F])
    cv = np.fromiter((i for f in F for i in f), np.int64, ln.sum())
    cf = np.repeat(np.arange(len(F)), ln)
    st = np.concatenate([[0], np.cumsum(ln)[:-1]])
    idx = np.arange(len(cv))
    nx = idx + 1
    end = st + ln
    nx[end - 1] = st
    P, Q = V[cv], V[cv[nx]]
    N = np.zeros((len(F), 3))
    np.add.at(N, cf, np.cross(P, Q))
    ar = np.linalg.norm(N, axis=1)
    FN = N / np.maximum(ar, 1e-12)[:, None]
    order = np.argsort(cv, kind='stable')
    scv = cv[order]
    uniq, start, cnt = np.unique(scv, return_index=True, return_counts=True)
    per = np.repeat(cnt, cnt)
    gs = np.repeat(start, cnt)
    a = np.repeat(order, per)
    off = np.arange(per.sum()) - np.repeat(np.concatenate([[0], np.cumsum(per)[:-1]]), per)
    b = order[np.repeat(gs, per) + off]
    ct = np.cos(np.radians(np.asarray(crease, float)))
    fa, fb = cf[a], cf[b]
    dot = (FN[fa] * FN[fb]).sum(1)
    ok = (dot > np.maximum(ct[fa], ct[fb])) | (fa == fb)
    CN = np.zeros((len(cv), 3))
    np.add.at(CN, a[ok], FN[fb[ok]] * (ar[fb[ok]] + 1e-9)[:, None])
    l = np.linalg.norm(CN, axis=1)
    bad = l < 1e-9
    CN[bad] = FN[cf[bad]]
    l[bad] = 1
    return FN, CN / l[:, None], ar / 2, st


def triangulate(V, F, st):
    """返回每个三角的角序号（指向多边形角数组）和所属面。"""
    T, own = [], []
    for i, f in enumerate(F):
        s, n = st[i], len(f)
        if n == 3:
            T.append((s, s + 1, s + 2))
            own.append(i)
        elif n == 4:
            p = V[list(f)]
            if ((p[0] - p[2]) ** 2).sum() <= ((p[1] - p[3]) ** 2).sum() + 1e-9:
                T += [(s, s + 1, s + 2), (s, s + 2, s + 3)]
            else:
                T += [(s, s + 1, s + 3), (s + 1, s + 2, s + 3)]
            own += [i, i]
        else:
            p = [Vector(V[k]) for k in f]
            nrm = Vector((0, 0, 0))
            for k in range(n):
                nrm += p[k].cross(p[(k + 1) % n])
            for t in tessellate_polygon([p]):
                a, b, c = t
                cr = (p[b] - p[a]).cross(p[c] - p[a])
                if cr.length < 1e-10:
                    continue
                T.append((s + a, s + b, s + c) if cr.dot(nrm) > 0 else (s + a, s + c, s + b))
                own.append(i)
    return np.array(T, np.int64).reshape(-1, 3), np.array(own, np.int64)


class Baked:
    pass


def _area(V, f):
    a = b = c = 0.0
    x0, y0, z0 = V[f[0]]
    for i in range(1, len(f) - 1):
        p, q = V[f[i]], V[f[i + 1]]
        ux, uy, uz, vx, vy, vz = p[0] - x0, p[1] - y0, p[2] - z0, q[0] - x0, q[1] - y0, q[2] - z0
        a += uy * vz - uz * vy
        b += uz * vx - ux * vz
        c += ux * vy - uy * vx
    return math.sqrt(a * a + b * b + c * c) / 2


def bake_obj(o):
    r = Baked()
    r.name, r.pivot = o.name, o.pivot
    r.V = np.array(o.v, float)
    # 去掉没有面积的面
    ok = [i for i, f in enumerate(o.f) if len(set(f)) > 2 and _area(o.v, f) > 1e-9]
    if len(ok) < len(o.f):
        for k in ('f', 'uv', 'cell', 'mat', 'cr', 'rnd', 'part', 'big', 'lit'):
            q = getattr(o, k)
            setattr(o, k, [q[i] for i in ok])
    r.FN, r.CN, r.area, st = corner_normals(r.V, o.f, o.cr)
    r.T, r.own = triangulate(r.V, o.f, st)
    r.cv = np.fromiter((i for f in o.f for i in f), np.int64)
    uv = []
    for c, q in zip(o.cell, o.uv):
        uv += c.atlas.resolve(c, q) if c is not None else q
    r.UV = np.array(uv, float)
    r.names = sorted(set(o.mat))
    k = {n: i for i, n in enumerate(r.names)}
    r.M = np.array([k[m] for m in o.mat])[r.own]
    r.rnd = np.array(o.rnd)
    r.part = np.array(o.part)
    r.big = np.array(o.big, bool)
    r.lit = np.array(o.lit, float)
    r.sw = np.array(o.sw)
    r.cf = np.repeat(np.arange(len(o.f)), [len(f) for f in o.f])
    return r


def _dirs(n):
    out = []
    for i in range(n):
        u = (i + .5) / n
        ph = i * 2.399963
        s = math.sqrt(u)
        out.append((s * math.cos(ph), s * math.sin(ph), math.sqrt(max(0, 1 - u))))
    return np.array(out)


NOAO = ('glass', 'water')


def _tree(V, T):
    return BVHTree.FromPolygons(V.tolist(), T.tolist(), all_triangles=True)


def bake_ao(objs, dist=.80, rays=26, lo=.58, gain=.92, wall=.78, wdist=.58, off=.022, big=.75):
    """逐角 AO。墙、地、顶只被大件（最长边超过 big 米）遮，免得挂件在墙上留下一团团脏影。"""
    V, T, B, base = [], [], [], 0
    for r in objs:
        V.append(r.V)
        keep = np.array([paint.MATS[r.names[m]]['kind'] not in NOAO and not r.names[m].startswith('M_Sky') for m in r.M], bool)
        pid = r.part[r.own]
        n = pid.max() + 1
        lo_, hi_ = np.full((n, 3), 1e9), np.full((n, 3), -1e9)
        P = r.V[r.cv[r.T]]
        for k in range(3):
            np.minimum.at(lo_, pid, P[:, k])
            np.maximum.at(hi_, pid, P[:, k])
        ext = np.sort(np.maximum(hi_ - lo_, 0), axis=1)
        isbig = ((ext[:, 2] > big) & (ext[:, 1] > .12) & (ext[:, 0] > .06))[pid] | r.big[r.own]
        T.append(r.cv[r.T[keep]] + base)
        B.append(r.cv[r.T[keep & isbig]] + base)
        base += len(r.V)
    V = np.concatenate(V)
    full, coarse = _tree(V, np.concatenate(T)), _tree(V, np.concatenate(B))
    D = _dirs(rays)
    for r in objs:
        bg = r.big[r.cf]
        q = np.round(r.CN * 200).astype(np.int64)
        key = np.stack([r.cv, q[:, 0], q[:, 1], q[:, 2], bg.astype(np.int64)], 1)
        # 四角都不和别的同向面共用的平面，采样点往面心收，免得边框把整张画压黑
        _, i0, c0 = np.unique(key, axis=0, return_inverse=True, return_counts=True)
        alone = np.ones(len(r.FN), bool)
        np.logical_and.at(alone, r.cf, (c0[i0.reshape(-1)] == 1) & ~bg)
        cen = np.zeros((len(r.FN), 3))
        np.add.at(cen, r.cf, r.V[r.cv])
        cen /= np.bincount(r.cf)[:, None]
        to = cen[r.cf] - r.V[r.cv]
        dc = np.linalg.norm(to, axis=1)
        pull = alone[r.cf] & (dc > .10)
        key = np.concatenate([key, np.where(pull, np.arange(len(pull)), -1)[:, None]], 1)
        uq, inv = np.unique(key, axis=0, return_inverse=True)
        inv = inv.reshape(-1)
        first = np.zeros(len(uq), np.int64)
        first[inv] = np.arange(len(inv))
        N = r.CN[first]
        P = r.V[uq[:, 0]] + N * off
        q = pull[first]
        P[q] += to[first][q] * np.minimum(.45, .16 / dc[first][q])[:, None] + N[q] * .02
        up = np.where(np.abs(N[:, 2:3]) < .95, np.array([[0, 0, 1.0]]), np.array([[1.0, 0, 0]]))
        X = np.cross(up, N)
        X /= np.linalg.norm(X, axis=1)[:, None]
        Y = np.cross(N, X)
        W = D[None, :, 0, None] * X[:, None] + D[None, :, 1, None] * Y[:, None] + D[None, :, 2, None] * N[:, None]
        res = np.empty(len(uq))
        Wl, Pl, Bl = W.tolist(), P.tolist(), uq[:, 4].tolist()
        for i in range(len(uq)):
            cast = coarse.ray_cast if Bl[i] else full.ray_cast
            oc = 0.0
            p = Pl[i]
            far = wdist if Bl[i] else dist
            for d in Wl[i]:
                h = cast(p, d, far)[3]
                if h is not None:
                    oc += 1 - h / far
            res[i] = oc / rays
        a = np.clip(1 - np.where(uq[:, 4] > 0, wall, gain) * res, lo, 1)
        r.ao = 1 - (1 - a[inv]) * (1 - r.lit[r.cf])
        glow = np.array([paint.MATS[n]['kind'] in ('sign', 'lamp') or n.startswith('M_Sky') for n in r.names], bool)
        fm = np.zeros(len(r.FN), np.int64)
        fm[r.own] = r.M
        r.ao[glow[fm][r.cf]] = 1.0


# ------------------------------------------------------------------ Blender

def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.unit_settings.system = 'METRIC'
    s.unit_settings.scale_length = 1


def get_mat(name):
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    return m


def make_mesh(r, coll, name=None, spin=False):
    """spin=True 时把绕 Z 的 180° 直接转进顶点和法线，节点本身不带旋转（导出用）。"""
    name = name or r.name
    q = np.array([-1.0, -1.0, 1.0]) if spin else np.ones(3)
    me = bpy.data.meshes.new(name)
    V = (r.V - np.array(r.pivot)[None]) * q
    n = len(r.T)
    me.vertices.add(len(V))
    me.vertices.foreach_set('co', V.astype(np.float32).ravel())
    me.loops.add(n * 3)
    L = r.T.ravel()
    me.loops.foreach_set('vertex_index', r.cv[L].astype(np.int32))
    me.polygons.add(n)
    me.polygons.foreach_set('loop_start', np.arange(0, n * 3, 3, dtype=np.int32))
    for nm in r.names:
        me.materials.append(get_mat(nm))
    me.polygons.foreach_set('material_index', r.M.astype(np.int32))
    me.polygons.foreach_set('use_smooth', np.ones(n, bool))
    uvl = me.uv_layers.new(name='UVMap')
    uvl.data.foreach_set('uv', r.UV[L].astype(np.float32).ravel())
    col = me.color_attributes.new('Col', 'BYTE_COLOR', 'CORNER')
    C = np.ones((n * 3, 4), np.float32)
    C[:, 0] = r.ao[L]
    C[:, 1] = r.sw[r.cv[L]]
    C[:, 2] = r.rnd[r.cf[L]]
    col.data.foreach_set('color_srgb', C.ravel())
    me.color_attributes.active_color = col
    me.update(calc_edges=True)
    bad = me.validate(verbose=True)
    assert not bad, r.name + ' 有非法面'
    me.normals_split_custom_set((r.CN[L] * q).tolist())
    me.update()
    ob = bpy.data.objects.new(name, me)
    ob.location = tuple(float(a) * b for a, b in zip(r.pivot, q))
    coll.objects.link(ob)
    return ob


def col_mesh(name, boxes, coll, pivot=(0, 0, 0), spin=False, obname=None):
    q = (-1, -1, 1) if spin else (1, 1, 1)
    v, f = [], []
    for m, (w, d, h) in boxes:
        n = len(v)
        for z in (0, h):
            for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                p = m @ Vector((x * w / 2, y * d / 2, z))
                v.append(tuple((p[i] - pivot[i]) * q[i] for i in range(3)))
        for t in ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)):
            f += [(n + t[0], n + t[1], n + t[2]), (n + t[0], n + t[2], n + t[3])]
    me = bpy.data.meshes.new(obname or name)
    me.from_pydata(v, [], f)
    me.update()
    ob = bpy.data.objects.new(obname or name, me)
    ob.location = tuple(pivot[i] * q[i] for i in range(3))
    coll.objects.link(ob)
    return ob


class _Fixed(datetime.datetime):
    @classmethod
    def now(cls, tz=None):
        return cls(2026, 12, 24, 0, 0, 0)


class _FixedModule:
    datetime = _Fixed


def export(path, root_name, objs):
    """根 Empty 在原点、单位变换，网格直接挂在它下面；导出后把暂存对象删掉。时间戳固定，重跑逐字节一致。"""
    import io_scene_fbx.export_fbx_bin as fb
    fb.datetime = _FixedModule
    coll = bpy.context.scene.collection
    root = bpy.data.objects.new(root_name, None)
    coll.objects.link(root)
    assert root.name == root_name, root.name
    for o in objs:
        o.parent = root
    bpy.context.view_layer.update()
    bpy.ops.object.select_all(action='DESELECT')
    for o in [root] + objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = root
    path.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.export_scene.fbx(filepath=str(path), **SETTINGS)
    for o in [root] + objs:
        d = o.data
        bpy.data.objects.remove(o)
        if d:
            bpy.data.meshes.remove(d)


# ------------------------------------------------------------------ 预览材质：两段平涂

def toon_group(lamps, amb):
    """亮 = color×贴图，暗 = shade×贴图，乘顶点色 R，再加灯。全在一个节点组里，切换昼夜只改几个值。"""
    g = bpy.data.node_groups.new('Toon', 'ShaderNodeTree')
    I = g.interface
    for n, t in (('Tex', 'NodeSocketColor'), ('Lit', 'NodeSocketColor'), ('Shade', 'NodeSocketColor'), ('Night', 'NodeSocketFloat')):
        I.new_socket(name=n, in_out='INPUT', socket_type=t)
    I.new_socket(name='Color', in_out='OUTPUT', socket_type='NodeSocketColor')
    N, K = g.nodes, g.links
    gi, go = N.new('NodeGroupInput'), N.new('NodeGroupOutput')

    def val(name, v):
        n = N.new('ShaderNodeValue')
        n.name = name
        n.outputs[0].default_value = v
        return n.outputs[0]

    def col(name, v):
        n = N.new('ShaderNodeRGB')
        n.name = name
        n.outputs[0].default_value = v
        return n.outputs[0]

    def vm(op, a, b=None, s=None):
        n = N.new('ShaderNodeVectorMath')
        n.operation = op
        for i, q in enumerate((a, b)):
            if q is None:
                continue
            if isinstance(q, (tuple, list, Vector)):
                n.inputs[i].default_value = tuple(q)[:3]
            else:
                K.new(q, n.inputs[i])
        if s is not None:
            if isinstance(s, (int, float)):
                n.inputs['Scale'].default_value = s
            else:
                K.new(s, n.inputs['Scale'])
        return n.outputs['Value'] if op in ('DOT_PRODUCT', 'LENGTH', 'DISTANCE') else n.outputs['Vector']

    def ma(op, a, b=0.0, c=0.0, clamp=False):
        n = N.new('ShaderNodeMath')
        n.operation = op
        n.use_clamp = clamp
        for i, q in enumerate((a, b, c)):
            if isinstance(q, (int, float)):
                n.inputs[i].default_value = q
            else:
                K.new(q, n.inputs[i])
        return n.outputs[0]

    def mx(f, a, b):
        n = N.new('ShaderNodeMix')
        n.data_type = 'RGBA'
        n.clamp_factor = True
        for s, q in ((0, f), (6, a), (7, b)):
            if isinstance(q, (int, float)):
                n.inputs[s].default_value = q
            elif isinstance(q, tuple):
                n.inputs[s].default_value = q
            else:
                K.new(q, n.inputs[s])
        return n.outputs[2]

    geo = N.new('ShaderNodeNewGeometry')
    at = N.new('ShaderNodeAttribute')
    at.attribute_name = 'Col'
    sep = N.new('ShaderNodeSeparateColor')
    K.new(at.outputs['Color'], sep.inputs[0])
    ao = sep.outputs[0]
    clay = val('Clay', 0)
    ndl = vm('DOT_PRODUCT', geo.outputs['Normal'], SUN)
    step = ma('MULTIPLY_ADD', ndl, 26.0, .0, True)
    half = ma('MULTIPLY_ADD', ndl, .5, .5, True)
    litc = mx(clay, gi.outputs['Lit'], (.80, .80, .82, 1))
    shc = mx(clay, gi.outputs['Shade'], (.30, .31, .37, 1))
    tex = mx(clay, gi.outputs['Tex'], (1, 1, 1, 1))
    stepc = mx(clay, step, half)
    b2 = N.new('ShaderNodeRGBToBW')
    K.new(stepc, b2.inputs[0])
    base = mx(b2.outputs[0], shc, litc)
    amb_c = col('Ambient', (*amb, 1))
    c = vm('MULTIPLY', base, amb_c)
    tot = None
    for l in lamps:
        p = l['pos']
        P = (p[0], p[2], p[1])
        d = vm('SUBTRACT', P, geo.outputs['Position'])
        dist = vm('LENGTH', d)
        q = ma('DIVIDE', dist, l['range'])
        at_ = ma('SUBTRACT', 1.0, ma('MULTIPLY', q, q), clamp=True)
        at_ = ma('MULTIPLY', at_, at_)
        nl = vm('DOT_PRODUCT', geo.outputs['Normal'], vm('NORMALIZE', d))
        nl = ma('MULTIPLY_ADD', nl, 5.0, .85, True)
        f = ma('MULTIPLY', at_, nl)
        # 灯罩挡住往上的光，天花板不会被照爆
        sx = N.new('ShaderNodeSeparateXYZ')
        K.new(d, sx.inputs[0])
        f = ma('MULTIPLY', f, ma('MAXIMUM', ma('MULTIPLY_ADD', sx.outputs[2], 1.6, .9, True), .2))
        lc = paint.rgb(l['color'])
        k = 1.0
        s = vm('SCALE', tuple((v / 255) ** 2.2 * k for v in lc), s=f)
        tot = s if tot is None else vm('ADD', tot, s)
    if tot is not None:
        tot = vm('SCALE', tot, s=val('LampAmt', .3))
        # 灯叠加后压一压，避免过曝
        lit2 = vm('MULTIPLY', litc, tot)
        c = vm('ADD', c, lit2)
    c = vm('SCALE', c, s=ao)
    glow = ma('MULTIPLY', gi.outputs['Night'], val('Glow', 0))
    c = vm('ADD', c, vm('SCALE', litc, s=glow))
    c = vm('MULTIPLY', c, tex)
    K.new(c, go.inputs[0])
    return g


def lin(c):
    out = []
    for v in paint.rgb(c)[:3]:
        v /= 255
        out.append(v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4)
    return (*out, 1)


def dress(group):
    """按 materials.json 给每个材质建预览节点。"""
    for m in bpy.data.materials:
        d = paint.MATS.get(m.name)
        if not d:
            continue
        m.use_nodes = True
        t = m.node_tree
        t.nodes.clear()
        out = t.nodes.new('ShaderNodeOutputMaterial')
        g = t.nodes.new('ShaderNodeGroup')
        g.node_tree = group
        g.inputs['Lit'].default_value = lin(d['color'])
        g.inputs['Shade'].default_value = lin(d['shade'])
        g.inputs['Tex'].default_value = (1, 1, 1, 1)
        g.inputs['Night'].default_value = d.get('night', 0)
        em = t.nodes.new('ShaderNodeEmission')
        t.links.new(g.outputs[0], em.inputs[0])
        sh = em.outputs[0]
        alpha = None
        if d['tex']:
            im = t.nodes.new('ShaderNodeTexImage')
            p = TEX / d['tex']
            im.image = bpy.data.images.get(p.name) or bpy.data.images.load(str(p))
            t.links.new(im.outputs[0], g.inputs['Tex'])
            alpha = im.outputs[1]
        m.use_backface_culling = True
        if d['kind'] in ('cutout', 'glass'):
            mixn = t.nodes.new('ShaderNodeMixShader')
            tr = t.nodes.new('ShaderNodeBsdfTransparent')
            mt = t.nodes.new('ShaderNodeMath')
            if d['kind'] == 'cutout':
                mt.operation = 'GREATER_THAN'
                t.links.new(alpha, mt.inputs[0])
                mt.inputs[1].default_value = .5
                m.surface_render_method = 'DITHERED'
            else:
                mt.operation = 'MULTIPLY'
                mt.inputs[0].default_value = d.get('alpha', .25)
                mt.inputs[1].default_value = 1
                if alpha is not None:
                    t.links.new(alpha, mt.inputs[1])
                m.surface_render_method = 'BLENDED'
            t.links.new(mt.outputs[0], mixn.inputs[0])
            t.links.new(tr.outputs[0], mixn.inputs[1])
            t.links.new(em.outputs[0], mixn.inputs[2])
            sh = mixn.outputs[0]
        t.links.new(sh, out.inputs[0])


MODES = {
    # Ambient 乘在两段平涂上，LampAmt 是灯的叠加量，Glow 是夜里自发光
    'day': dict(Ambient=(1, 1, 1), LampAmt=.22, Glow=0, Clay=0),
    'night': dict(Ambient=(.13, .13, .27), LampAmt=1.15, Glow=.75, Clay=0),
    'clay': dict(Ambient=(1, 1, 1), LampAmt=0, Glow=0, Clay=1),
}


def set_mode(group, mode, over=None):
    d = dict(MODES[mode])
    d.update(over or {})
    for k, v in d.items():
        n = group.nodes.get(k)
        if n:
            n.outputs[0].default_value = (*v, 1) if isinstance(v, (tuple, list)) else v


def scene_setup(w=1280, h=720, samples=10):
    s = bpy.context.scene
    try:
        s.render.engine = 'BLENDER_EEVEE_NEXT'
    except TypeError:
        s.render.engine = 'BLENDER_EEVEE'
    s.render.resolution_x, s.render.resolution_y = w, h
    s.render.resolution_percentage = 100
    s.render.image_settings.file_format = 'PNG'
    s.view_settings.view_transform = 'Standard'
    s.view_settings.look = 'None'
    e = s.eevee
    e.taa_render_samples = samples
    for k, v in (('use_raytracing', False), ('use_shadows', False), ('use_volumetric_shadows', False)):
        if hasattr(e, k):
            setattr(e, k, v)
    wd = bpy.data.worlds.new('W')
    wd.use_nodes = True
    bg = wd.node_tree.nodes.get('Background') or wd.node_tree.nodes.new('ShaderNodeBackground')
    bg.inputs[0].default_value = (.55, .75, .95, 1)
    s.world = wd
    c = bpy.data.objects.new('Cam', bpy.data.cameras.new('Cam'))
    c.data.clip_start = .05
    s.collection.objects.link(c)
    s.camera = c
    return s


def shoot(path, cam, w, h):
    s = bpy.context.scene
    s.render.resolution_x, s.render.resolution_y = w, h
    c = s.camera
    if cam.get('ortho'):
        c.data.type = 'ORTHO'
        c.data.ortho_scale = cam['ortho']
        c.location = cam['eye']
        c.rotation_euler = (0, 0, 0)
    else:
        c.data.type = 'PERSP'
        c.data.angle = math.radians(cam['fov'])
        c.location = cam['eye']
        c.rotation_euler = (Vector(cam['at']) - c.location).to_track_quat('-Z', 'Y').to_euler()
    s.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)


def bloom(path, k=.55, thr=205, r=16):
    """夜景的辉光（后期加，游戏里由 Bloom 做）。"""
    im = Image.open(path).convert('RGB')
    a = np.asarray(im).astype(np.float32)
    br = np.clip((a.max(-1, keepdims=True) - thr) / (255 - thr), 0, 1) * a
    g = np.zeros_like(a)
    for q, w in ((r * .5, .5), (r * 1.6, .5)):
        g += np.asarray(Image.fromarray(br.astype(np.uint8)).filter(ImageFilter.GaussianBlur(q))).astype(np.float32) * w
    out = 255 - (255 - a) * (255 - np.clip(g * k, 0, 255)) / 255
    Image.fromarray(out.astype(np.uint8)).save(path)


def sheet(files, out, cols=3, w=640, labels=None):
    ims = [Image.open(f).convert('RGB') for f in files]
    h = int(w * 9 / 16)
    rows = math.ceil(len(ims) / cols)
    S = Image.new('RGB', (cols * w, rows * h), '#222')
    d = ImageDraw.Draw(S)
    f = ImageFont.load_default(18)
    for i, im in enumerate(ims):
        q = im.copy()
        q.thumbnail((w, h), Image.LANCZOS)
        x, y = (i % cols) * w, (i // cols) * h
        S.paste(q, (x + (w - q.width) // 2, y + (h - q.height) // 2))
        if labels:
            d.rectangle([x, y, x + 10 + 10 * len(labels[i]), y + 24], fill='#000')
            d.text((x + 5, y + 2), labels[i], fill='#FF0', font=f)
    S.save(out, quality=90)
