# -*- coding: utf-8 -*-
"""把 kit 里的几何变成 Blender 网格（法线、环境光遮蔽、UV、顶点色、材质）、导出 FBX、摆姿势、渲染预览。"""
import math, datetime, os
from pathlib import Path
import numpy as np
import bpy
from mathutils import Matrix, Vector, Euler
from mathutils.bvhtree import BVHTree
from mathutils.geometry import tessellate_polygon
from kit import T

# 与 assets/scenes/cache_sea_deep/export_fbx.py 的 SETTINGS 相同
SETTINGS = dict(axis_forward='-Z', axis_up='Y', apply_scale_options='FBX_SCALE_UNITS',
                bake_space_transform=True, mesh_smooth_type='FACE', object_types={'MESH', 'EMPTY'},
                use_selection=True, add_leaf_bones=False, bake_anim=False, use_mesh_modifiers=True,
                path_mode='STRIP', use_custom_props=True)
QUALITY = float(os.environ.get('NB_Q', 1))  # 打草稿时调低采样
UNITY = Matrix(((-1, 0, 0), (0, 0, 1), (0, -1, 0)))  # 单件：Blender (x, y, z) -> Unity (-x, z, -y)


def unity(p, nd=4): return [round(float(q), nd) + 0.0 for q in (-p[0], p[2], -p[1])]


class Part:
    """一个可动部件：几何（静止姿势、怪物坐标）、转轴点、父部件、主要动作。"""

    def __init__(self, name, geo, pivot=(0, 0, 0), parent='Body', kind='turn', axis=(1, 0, 0), rng=(-30, 30), note=''):
        self.name, self.geo, self.pivot, self.parent = name, geo, tuple(pivot), None if name == 'Body' else parent
        self.kind, self.axis, self.rng, self.note = kind, tuple(axis), tuple(rng), note


class Creature:
    def __init__(self, id, title, parts, poses, palette, budget, far=None, ink=0.006, ao=0.25, lamps=(), hero=None, icon=None, collider='cylinder', hover=0.0, notes='', floats=(), hidden=()):
        self.id, self.title, self.parts, self.poses, self.palette, self.budget = id, title, parts, poses, palette, budget
        self.far, self.ink, self.ao, self.lamps, self.hero, self.icon = far, ink, ao, list(lamps), hero or {}, icon or {}
        self.collider, self.hover, self.notes, self.floats, self.hidden = collider, hover, notes, floats, hidden

    def recenter(self):
        """静止姿势的包围盒中心挪到原点；站在地上的，摆姿势时脚不许踩进地里。"""
        lo, hi = self.bounds(); self.shift(-(lo + hi) / 2); lo = self.bounds()[0]
        for k, p in self.poses.items():
            up = lo[2] - self.points(k)[:, 2].min()
            if up > 1e-4 and not self.hover: q = list(p.get('Body', ())); q += [0.0] * (6 - len(q)); q[5] += float(up); self.poses[k] = dict(p, Body=tuple(q))
        self.floor = float(lo[2]) - self.hover

    def shift(self, d):
        m = T(*d)
        for p in self.parts:
            p.geo = p.geo.at(m); p.pivot = tuple(np.array(p.pivot) + d)
        if self.far: self.far = self.far.at(m)
        self.lamps = [dict(l, pos=tuple(np.array(l['pos']) + d)) for l in self.lamps]
        for k in ('look',):
            for h in (self.hero, self.icon):
                if k in h: h[k] = tuple(np.array(h[k]) + d)

    def bounds(self):
        b = [p.geo.bounds() for p in self.parts]
        return np.min([q[0] for q in b], 0), np.max([q[1] for q in b], 0)

    def tris(self): return sum(p.geo.tris() for p in self.parts)

    def points(self, pose=None, only=None):
        """某个姿势下全部顶点的位置。"""
        M = self.matrices(self.poses.get(pose) if isinstance(pose, str) else pose); P = []
        for p in self.parts:
            if only and not any(p.name.startswith(o) for o in only): continue
            m = np.array(M[p.name] @ T(*(-np.array(p.pivot)))); P.append(np.array(p.geo.v) @ m[:3, :3].T + m[:3, 3])
        return np.vstack(P)

    def matrices(self, pose=None):
        """每个部件在某个姿势下的世界矩阵。姿势：{部件: (rx, ry, rz[, dx, dy, dz[, 缩放或 (sx, sy, sz)]])}，角度用度。"""
        pose = pose or {}; by = {p.name: p for p in self.parts}; out = {}

        def get(n):
            if n in out: return out[n]
            p = by[n]; q = tuple(pose.get(n, ())); q = q + (0,) * (6 - len(q)) if len(q) < 6 else q
            s = q[6] if len(q) > 6 else 1.0; s = (s, s, s) if isinstance(s, (int, float)) else s
            loc = T(*q[3:6]) @ Euler([math.radians(a) for a in q[:3]]).to_matrix().to_4x4() @ Matrix.Diagonal((*s, 1.0))
            if p.parent and p.parent in by:
                up = get(p.parent) @ T(*(np.array(p.pivot) - np.array(by[p.parent].pivot)))
            else: up = T(*p.pivot)
            out[n] = up @ loc; return out[n]
        for n in by: get(n)
        return out


# ---------------------------------------------------------------- 几何收尾
def drive(cr, amounts):
    """按清单里的 move 和 axis 推部件，和游戏里的写法一样，返回 Blender 里的姿势。
    amounts：{部件名，或去掉编号、左右的前缀: 沿轴推多少}；给元组就是直接给姿势，给 {'orbit': 度} 就是绕弱点公转。"""
    out = {}
    for p in cr.parts:
        v = amounts.get(p.name, amounts.get(p.name.rstrip('0123456789LR'))); a = Vector(p.axis).normalized()
        if v is None: continue
        if isinstance(v, dict): out[p.name] = orbit(cr, p, v['orbit'])
        elif isinstance(v, tuple): out[p.name] = v
        elif p.kind == 'slide': out[p.name] = (0, 0, 0, *(a * v))
        elif p.kind == 'scale': m = max(map(abs, a)); out[p.name] = (0, 0, 0, 0, 0, 0, tuple(1 + abs(q) / m * (v - 1) for q in a))
        else: out[p.name] = tuple(math.degrees(q) for q in Matrix.Rotation(math.radians(v), 3, a).to_euler())
    return out


def orbit(cr, p, deg, about='A_core'):
    """绕着另一个部件的中心公转：自己转多少，原点也跟着绕多少。死循环整条蛇就是这么转的。"""
    a = Vector(p.axis).normalized(); R = Matrix.Rotation(math.radians(deg), 3, a); d = Vector(p.pivot) - Vector(next(q.pivot for q in cr.parts if q.name == about)); d -= a * d.dot(a)
    return tuple(math.degrees(q) for q in R.to_euler()) + tuple(R @ d - d)


def triangulate(g):
    """返回 (顶点, 三角形, 每三角形材质, 每角法线, 每角 UV 或 None, 每三角形随机数)。"""
    V = np.array(g.v, float); F = g.f; nf = len(F)
    N = np.zeros((nf, 3)); A = np.zeros(nf)
    for i, f in enumerate(F):
        p = V[list(f)]; n = np.zeros(3)
        for k in range(1, len(f) - 1): n += np.cross(p[k] - p[0], p[k + 1] - p[0])
        a = np.linalg.norm(n); A[i] = a / 2; N[i] = n / a if a > 1e-14 else (0, 0, 1)
    adj = [[] for _ in range(len(V))]
    for i, f in enumerate(F):
        for k in f: adj[k].append(i)
    W = np.array(g.w) * A; cl = [math.cos(math.radians(l)) if l > 0 else 2.0 for l in g.lim]
    Nl = N.tolist(); Wl = W.tolist()
    tris, mats, cn, cuv, tb = [], [], [], [], []
    for i, f in enumerate(F):
        if A[i] < 1e-12: continue
        a, b, c = Nl[i]; lim = cl[i]; ns = []
        for k in f:
            x = y = z = 0.0
            for j in adj[k]:
                q = Nl[j]
                if j == i or q[0] * a + q[1] * b + q[2] * c >= lim:
                    w = Wl[j]; x += q[0] * w; y += q[1] * w; z += q[2] * w
            L = math.sqrt(x * x + y * y + z * z)
            ns.append((x / L, y / L, z / L) if L > 1e-14 else (a, b, c))
        n = len(f)
        if n == 3: T3 = [(0, 1, 2)]
        elif n == 4:
            p = V[list(f)]

            def score(ts):
                q = [np.cross(p[t[1]] - p[t[0]], p[t[2]] - p[t[0]]) for t in ts]; l = [np.linalg.norm(r) + 1e-15 for r in q]
                return float(np.dot(q[0], q[1]) / (l[0] * l[1])), min(l) / max(l)
            s0, s1 = score([(0, 1, 2), (0, 2, 3)]), score([(0, 1, 3), (1, 2, 3)])
            d0, d1 = np.linalg.norm(p[2] - p[0]), np.linalg.norm(p[3] - p[1])
            pick0 = s0[0] > s1[0] if abs(s0[0] - s1[0]) > 1e-3 else d0 <= d1 + 1e-7
            T3 = [(0, 1, 2), (0, 2, 3)] if pick0 else [(0, 1, 3), (1, 2, 3)]
        else:
            nn = Vector(N[i]); u = nn.orthogonal().normalized(); v = nn.cross(u); p = [Vector(q) for q in V[list(f)]]
            pts = [Vector((q.dot(u), q.dot(v), 0)) for q in p]; T3 = []
            for t in tessellate_polygon([pts]):
                q = [pts[k] for k in t]; s = (q[1] - q[0]).cross(q[2] - q[0]).z
                if abs(s) > 1e-12: T3.append(tuple(t) if s > 0 else tuple(t)[::-1])
        for t in T3:
            ids = [f[k] for k in t]
            if np.linalg.norm(np.cross(V[ids[1]] - V[ids[0]], V[ids[2]] - V[ids[0]])) < 1e-10: continue
            tris.append(ids); mats.append(g.m[i]); cn.append([ns[k] for k in t]); tb.append(g.b[i])
            cuv.append([g.uv[i][k] for k in t] if g.uv[i] is not None else None)
    return V, tris, mats, cn, cuv, tb


def hemisphere(n):
    """余弦分布的半球方向（斐波那契）。"""
    k = np.arange(n) + 0.5; r = np.sqrt(k / n); a = k * math.pi * (3 - math.sqrt(5))
    return np.stack([r * np.cos(a), r * np.sin(a), np.sqrt(1 - r * r)], 1)


def bake_ao(data, solid, dist, rays=26, gain=1.0, floor=0.6, soft=None):
    """每个部件每角的遮蔽值（静止姿势，全身互相遮挡）。data = {部件: triangulate 结果}。"""
    vs, fs = [], []
    for V, tr, mats, *_ in data.values():
        o = len(vs); vs += V.tolist(); fs += [[o + k for k in t] for t, m in zip(tr, mats) if solid(m)]
    bvh = BVHTree.FromPolygons(vs, fs) if fs else None; D = hemisphere(rays); out = {}
    for name, (V, tr, mats, cn, cuv, tb) in data.items():
        acc = {}; keys = []
        for t, m, ns in zip(tr, mats, cn):
            c = (V[t[0]] + V[t[1]] + V[t[2]]) / 3; row = []
            for k, n in zip(t, ns):
                key = (k, round(n[0], 2), round(n[1], 2), round(n[2], 2)); row.append(key)
                e = acc.setdefault(key, [n, np.zeros(3), 0]); e[1] += c; e[2] += 1
            keys.append(row)
        val = {}
        for key, (n, s, cnt) in acc.items():
            n = np.array(n); p = V[key[0]]; c = s / cnt; d = c - p
            o = p + n * dist * 0.012 + d * 0.42  # 往面心里收，大面不会因为角上压着边框就整片发黑
            u = np.cross(n, (0, 0, 1) if abs(n[2]) < 0.9 else (1, 0, 0)); u /= np.linalg.norm(u); v = np.cross(n, u)
            occ = 0.0; o = Vector(o)
            for q in (D[:, :1] * u + D[:, 1:2] * v + D[:, 2:] * n).tolist():
                hit = bvh.ray_cast(o, Vector(q), dist)
                if hit[0] is not None: occ += 1.0 - hit[3] / dist
            val[key] = max(floor, min(1.0, 1.0 - gain * occ / rays))
        near = {}
        for row in keys:
            for a in range(3):
                for b in range(3):
                    if a != b and sum(row[a][q] * row[b][q] for q in (1, 2, 3)) > 0.7: near.setdefault(row[a], set()).add(row[b])
        for _ in range(2): val = {k: 0.6 * v + 0.4 * sum(val[q] for q in sorted(near[k])) / len(near[k]) if k in near else v for k, v in val.items()}
        out[name] = [[1.0 - (1.0 - val[k]) * (soft(m) if soft else 1.0) if solid(m) else 1.0 for k in row] for row, m in zip(keys, mats)]
    return out


# ---------------------------------------------------------------- 材质（预览用两段平涂）
def lin(h):
    h = h.lstrip('#'); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(q / 12.92 if q <= 0.04045 else ((q + 0.055) / 1.055) ** 2.4 for q in c) + (1.0,)


def globals_group():
    g = bpy.data.node_groups.get('PreviewGlobals')
    if g: return g
    g = bpy.data.node_groups.new('PreviewGlobals', 'ShaderNodeTree'); o = g.nodes.new('NodeGroupOutput')
    for n, k in (('Light', 'NodeSocketVector'), ('Night', 'NodeSocketFloat'), ('GlowOnly', 'NodeSocketFloat'), ('Clay', 'NodeSocketFloat')):
        g.interface.new_socket(n, in_out='OUTPUT', socket_type=k)
    c = g.nodes.new('ShaderNodeCombineXYZ'); c.name = 'L'; g.links.new(c.outputs[0], o.inputs[0])
    for i, n in enumerate(('Night', 'GlowOnly', 'Clay')):
        v = g.nodes.new('ShaderNodeValue'); v.name = n; v.outputs[0].default_value = 0.0; g.links.new(v.outputs[0], o.inputs[i + 1])
    return g


def set_globals(light=None, night=0.0, glow=0.0, clay=0.0):
    g = globals_group()
    if light is not None:
        l = Vector(light).normalized()
        for i in range(3): g.nodes['L'].inputs[i].default_value = l[i]
    for n, v in (('Night', night), ('GlowOnly', glow), ('Clay', clay)): g.nodes[n].outputs[0].default_value = v


def make_material(name, spec, texdir):
    m = bpy.data.materials.get(name)
    if m: return m
    m = bpy.data.materials.new(name)
    if m.node_tree is None: m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear(); N, L = nt.nodes.new, nt.links.new
    m.diffuse_color = lin(spec['color']); kind = spec['kind']; lamp = kind == 'lamp'

    def mix(a, b, f=None, mode='MIX', fac=1.0):
        n = N('ShaderNodeMix'); n.data_type = 'RGBA'; n.blend_type = mode; n.clamp_factor = True
        for i, v in ((6, a), (7, b)):
            if hasattr(v, 'links'): L(v, n.inputs[i])
            else: n.inputs[i].default_value = v
        if f is not None: L(f, n.inputs[0])
        else: n.inputs[0].default_value = fac
        return n.outputs[2]
    gl = N('ShaderNodeGroup'); gl.node_tree = globals_group(); geo = N('ShaderNodeNewGeometry')
    dot = N('ShaderNodeVectorMath'); dot.operation = 'DOT_PRODUCT'; L(geo.outputs['Normal'], dot.inputs[0]); L(gl.outputs['Light'], dot.inputs[1])
    ramp = N('ShaderNodeMapRange'); ramp.inputs[1].default_value = -0.015; ramp.inputs[2].default_value = 0.045; L(dot.outputs['Value'], ramp.inputs[0])
    white = (1, 1, 1, 1); tex = white
    if spec.get('tex'):
        t = N('ShaderNodeTexImage'); t.image = bpy.data.images.load(str(Path(texdir) / spec['tex']), check_existing=True); tex = t.outputs[0]
        uv = N('ShaderNodeUVMap'); uv.uv_map = 'UVMap'; L(uv.outputs[0], t.inputs[0])
    col = N('ShaderNodeVertexColor'); col.layer_name = 'Col'; sep = N('ShaderNodeSeparateColor'); L(col.outputs[0], sep.inputs[0])
    if lamp: base = mix(tex, lin(spec['color']), mode='MULTIPLY')
    else:
        base = mix(mix(lin(spec['shade']), lin(spec['color']), ramp.outputs[0]), tex, mode='MULTIPLY')
        ao = N('ShaderNodeCombineColor')
        for i in range(3): L(sep.outputs[0], ao.inputs[i])
        base = mix(base, ao.outputs[0], mode='MULTIPLY')
    if kind == 'sign': day = base; dark = mix(base, (1.05, 1.05, 1.1, 1), mode='MULTIPLY')
    elif lamp: day = base; dark = base
    else: day = base; dark = mix(base, (0.16, 0.2, 0.42, 1), mode='MULTIPLY')
    out = mix(day, dark, gl.outputs['Night'])
    g0 = base if (lamp or kind == 'sign') else (0, 0, 0, 1)
    if kind == 'sign': g0 = mix(base, (0.35, 0.35, 0.35, 1), mode='MULTIPLY')
    out = mix(out, g0, gl.outputs['GlowOnly'])
    soft = N('ShaderNodeMapRange'); soft.inputs[1].default_value = -0.75; soft.inputs[2].default_value = 1.0; L(dot.outputs['Value'], soft.inputs[0]); clay = mix((0.07, 0.08, 0.15, 1), (0.80, 0.82, 0.88, 1), soft.outputs[0])
    ao2 = N('ShaderNodeCombineColor')
    for i in range(3): L(sep.outputs[0], ao2.inputs[i])
    clay = mix(clay, ao2.outputs[0], mode='MULTIPLY'); clay = clay if kind == 'glass' else mix(clay, (1.0, 0.02, 0.02, 1), geo.outputs['Backfacing'])
    out = mix(out, clay, gl.outputs['Clay'])
    em = N('ShaderNodeEmission'); L(out, em.inputs[0]); o = N('ShaderNodeOutputMaterial')
    if kind == 'glass':
        tr = N('ShaderNodeBsdfTransparent'); mx = N('ShaderNodeMixShader'); lw = N('ShaderNodeLayerWeight'); lw.inputs[0].default_value = 0.35
        mr = N('ShaderNodeMapRange'); mr.inputs[3].default_value = spec['alpha']; mr.inputs[4].default_value = min(1, spec['alpha'] * 2.2); L(lw.outputs[1], mr.inputs[0])
        L(mr.outputs[0], mx.inputs[0]); L(tr.outputs[0], mx.inputs[1]); L(em.outputs[0], mx.inputs[2]); L(mx.outputs[0], o.inputs[0])
    else: L(em.outputs[0], o.inputs[0])
    return m


def ink_material():
    m = bpy.data.materials.get('Preview_Ink')
    if m: return m
    m = bpy.data.materials.new('Preview_Ink')
    if m.node_tree is None: m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear(); N, L = nt.nodes.new, nt.links.new
    g = N('ShaderNodeNewGeometry'); t = N('ShaderNodeBsdfTransparent'); e = N('ShaderNodeEmission'); e.inputs[0].default_value = lin('#140F24')
    x = N('ShaderNodeMixShader'); o = N('ShaderNodeOutputMaterial'); gl = N('ShaderNodeGroup'); gl.node_tree = globals_group()
    c = N('ShaderNodeMix'); c.data_type = 'RGBA'; c.inputs[6].default_value = lin('#140F24'); c.inputs[7].default_value = (0, 0, 0, 1); L(gl.outputs['GlowOnly'], c.inputs[0]); L(c.outputs[2], e.inputs[0])
    L(g.outputs['Backfacing'], x.inputs[0]); L(e.outputs[0], x.inputs[1]); L(t.outputs[0], x.inputs[2]); L(x.outputs[0], o.inputs[0])
    return m


def flat_material(name, color, alpha=None):
    m = bpy.data.materials.get(name)
    if m: return m
    m = bpy.data.materials.new(name)
    if m.node_tree is None: m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear(); N, L = nt.nodes.new, nt.links.new
    e = N('ShaderNodeEmission'); e.inputs[0].default_value = lin(color); o = N('ShaderNodeOutputMaterial')
    if alpha is None: L(e.outputs[0], o.inputs[0]); return m
    t = N('ShaderNodeBsdfTransparent'); x = N('ShaderNodeMixShader'); v = N('ShaderNodeVertexColor'); v.layer_name = 'Col'
    p = N('ShaderNodeMath'); p.operation = 'MULTIPLY'; p.inputs[1].default_value = alpha; s = N('ShaderNodeSeparateColor')
    L(v.outputs[0], s.inputs[0]); L(s.outputs[0], p.inputs[0]); L(p.outputs[0], x.inputs[0]); L(t.outputs[0], x.inputs[1]); L(e.outputs[0], x.inputs[2]); L(x.outputs[0], o.inputs[0])
    return m


# ---------------------------------------------------------------- 建对象
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene; s.unit_settings.system = 'METRIC'; s.unit_settings.scale_length = 1
    s.view_settings.view_transform = 'Standard'; s.view_settings.look = 'None'; s.render.film_transparent = True
    s.render.engine = 'CYCLES'; c = s.cycles; c.device = 'CPU'; c.use_denoising = False; c.max_bounces = 0; c.transparent_max_bounces = 24; c.seed = 7
    c.use_adaptive_sampling = False; c.pixel_filter_type = 'BLACKMAN_HARRIS'; s.render.use_persistent_data = False


def auto_uv(spec, V, tris, cn, span):
    """没有手工 UV 的材质：渐变贴图按高度取 v，平铺贴图按最朝向的轴投影。"""
    mp = spec.get('map', 'grad'); lo, hi = span; out = []
    for t, ns in zip(tris, cn):
        P = V[t]
        if mp == 'grad': out.append([(0.5, float(np.clip((p[2] - lo) / (hi - lo), 0.004, 0.996))) for p in P])
        else:
            n = np.abs(np.cross(P[1] - P[0], P[2] - P[0])); ax = int(np.argmax(n)); k = mp[1]
            a, b = ((1, 2), (0, 2), (0, 1))[ax]; out.append([(float(p[a]) / k, float(p[b]) / k) for p in P])
    return out


def build(cr, mats, texdir, rays=26, with_far=True):
    """建一只的全部对象：根 Empty 下平铺挂着各部件（原点在转轴上）。返回 {部件: 对象}, 根, 统计。"""
    sc = bpy.context.scene; coll = bpy.data.collections.new(cr.id); sc.collection.children.link(coll)
    root = bpy.data.objects.new(cr.id, None); root.empty_display_size = 0.3; coll.objects.link(root)
    solid = lambda m: mats[m]['kind'] not in ('glass', 'lamp')
    data = {p.name: triangulate(p.geo) for p in cr.parts}; lo, hi = cr.bounds()
    soft = lambda m: mats[m].get('ao', 1.0)
    ao = bake_ao(data, solid, cr.ao, rays, soft=soft); objs, stats = {}, {}
    todo = [(p.name, p.pivot, p.geo, data[p.name], ao[p.name]) for p in cr.parts]
    for name, pivot, geo, (V, tris, tm, cn, cuv, tb), A in todo:
        me = make_mesh(name if name != 'Body' else 'Body', V - np.array(pivot), V, tris, tm, cn, cuv, tb, A, geo.g, mats, texdir, (lo[2], hi[2]))
        o = bpy.data.objects.new(name, me); coll.objects.link(o); o.parent = root; o.location = pivot; objs[name] = o; stats[name] = len(tris)
    far = None
    if with_far and cr.far:
        d = triangulate(cr.far); A = bake_ao({'Far': d}, solid, cr.ao * 0.6, 24, gain=0.7)['Far']
        fr = bpy.data.objects.new(cr.id + '_far', None); coll.objects.link(fr)
        me = make_mesh('Far', d[0], d[0], *d[1:], A, cr.far.g, mats, texdir, (lo[2], hi[2])); far = bpy.data.objects.new('Far', me); coll.objects.link(far); far.parent = fr
        far.hide_render = True; stats['Far'] = len(d[1])
    bpy.context.view_layer.update()
    return objs, root, far, stats


def make_mesh(name, L, V, tris, tm, cn, cuv, tb, A, sway, mats, texdir, span):
    names = sorted(set(tm)); ix = {n: i for i, n in enumerate(names)}; used = sorted({k for t in tris for k in t}); re = {k: i for i, k in enumerate(used)}
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(L[k]) for k in used], [], [[re[k] for k in t] for t in tris])
    assert len(me.polygons) == len(tris), name
    for n in names: me.materials.append(make_material(n, mats[n], texdir))
    me.polygons.foreach_set('material_index', [ix[m] for m in tm]); me.polygons.foreach_set('use_smooth', [True] * len(tris))
    uv = [None] * len(tris)
    for n in names:
        idx = [i for i, m in enumerate(tm) if m == n]; miss = [i for i in idx if cuv[i] is None]
        for i in idx: uv[i] = cuv[i]
        if miss:
            for i, q in zip(miss, auto_uv(mats[n], V, [tris[i] for i in miss], [cn[i] for i in miss], span)): uv[i] = q
    me.uv_layers.new(name='UVMap').data.foreach_set('uv', [c for t in uv for q in t for c in q])
    col = me.color_attributes.new('Col', 'BYTE_COLOR', 'CORNER'); buf = []
    for t, a, b in zip(tris, A, tb):
        for k, r in zip(t, a): buf += [r, sway[k], b, 1.0]
    col.data.foreach_set('color_srgb', buf); me.color_attributes.active_color = col; me.color_attributes.render_color_index = 0
    me.normals_split_custom_set([n for t in cn for n in t]); me.update()
    return me


def apply_pose(cr, objs, pose=None, base=None):
    base = base or Matrix.Identity(4)
    for n, m in cr.matrices(pose).items(): objs[n].matrix_world = base @ m
    bpy.context.view_layer.update()


def add_ink(cr, objs, mats, width):
    """反壳描边：每个部件一份去掉发光和玻璃面的外扩壳，只在预览里用。"""
    out = []; ink = ink_material()
    for n, o in objs.items():
        me = o.data.copy(); keep = [mats[m.name]['kind'] not in ('lamp', 'glass') for m in me.materials]
        import bmesh
        bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.delete(bm, geom=[f for f in bm.faces if not keep[f.material_index]], context='FACES')
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
        if not bm.faces: bm.free(); continue
        bm.normal_update(); nm = bpy.data.meshes.new(n + '_ink')
        for v in bm.verts: v.co += v.normal * width
        bmesh.ops.reverse_faces(bm, faces=bm.faces); bm.to_mesh(nm); bm.free(); nm.materials.clear(); nm.materials.append(ink)
        nm.polygons.foreach_set('material_index', [0] * len(nm.polygons))
        k = bpy.data.objects.new(n + '_ink', nm); bpy.context.scene.collection.objects.link(k); k.parent = o; out.append(k)
    return out


# ---------------------------------------------------------------- 导出
class _Fixed(datetime.datetime):
    @classmethod
    def now(cls, tz=None): return cls(2026, 12, 24, 0, 0, 0)


def export_fbx(path, root, meshes):
    """导出一个根 Empty 和直接挂在它下面的网格。时间戳写死，重跑逐字节一致（配合 PYTHONHASHSEED=0）。"""
    import io_scene_fbx.export_fbx_bin as ex
    ex.datetime.datetime = _Fixed if hasattr(ex.datetime, 'datetime') else ex.datetime
    name = root.name; root.name = Path(path).stem
    bpy.ops.object.select_all(action='DESELECT')
    for o in [root] + meshes: o.hide_set(False); o.select_set(True)
    bpy.context.view_layer.objects.active = root
    bpy.ops.export_scene.fbx(filepath=str(path), **SETTINGS); root.name = name


# ---------------------------------------------------------------- 相机与渲染
def camera():
    s = bpy.context.scene; c = bpy.data.objects.get('PreviewCam')
    if not c: c = bpy.data.objects.new('PreviewCam', bpy.data.cameras.new('PreviewCam')); s.collection.objects.link(c)
    s.camera = c; return c


def look(eye, at, ortho=None, lens=50.0, light=(-0.55, 0.55, 0.62), roll=0.0):
    """摆相机；light 是相机坐标里的光向（左上前方），换算到世界坐标，保证每个角度都是左上光。"""
    c = camera(); d = Vector(at) - Vector(eye); q = d.to_track_quat('-Z', 'Y'); c.location = eye
    c.rotation_mode = 'QUATERNION'; c.rotation_quaternion = q @ Matrix.Rotation(math.radians(roll), 3, 'Z').to_quaternion()
    c.data.type = 'ORTHO' if ortho else 'PERSP'; c.data.clip_start = 0.01; c.data.clip_end = 200
    c.data.sensor_fit = 'HORIZONTAL'
    if ortho: c.data.ortho_scale = ortho
    else: c.data.lens = lens
    g = globals_group(); l = (q.to_matrix() @ Vector((light[0], light[1], light[2]))).normalized()
    for i in range(3): g.nodes['L'].inputs[i].default_value = l[i]
    bpy.context.view_layer.update()


def rot(d0, u0, d1, u1):
    """把「方向 d0、朝上 u0」转到「方向 d1、朝上 u1」的旋转。"""
    def n(v): v = np.array(v, float); return v / np.linalg.norm(v)

    def b(d, u): d = n(d); u = np.array(u, float); u = n(u - d * u.dot(d)); return Matrix(np.stack([d, u, np.cross(d, u)], 1).tolist())
    return b(d1, u1) @ b(d0, u0).transposed()


class Rig:
    """按世界朝向摆姿势（先摆父部件，再摆子部件），存成相对父部件的角度。"""

    def __init__(self, parts, pose): self.p, self.pose = {q.name: q for q in parts}, dict(pose)

    def world(self, n):
        if not n or n not in self.p: return Matrix.Identity(3)
        return self.world(self.p[n].parent) @ Euler([math.radians(a) for a in self.pose.get(n, (0, 0, 0))[:3]]).to_matrix()

    def aim(self, n, d0, u0, d1, u1, *more):
        e = (self.world(self.p[n].parent).inverted() @ rot(d0, u0, d1, u1)).to_euler(); self.pose[n] = (*(round(math.degrees(a), 3) for a in e), *more); return self


def frame(cr, pose, view, lens=46.0, aspect=16 / 9, margin=0.06, only=None, shift=(0.0, 0.0), extra=()):
    """按视线方向自动退到刚好装下整只（posed 以后的真实顶点），返回 (相机位置, 注视点)。view 是从怪物指向相机的方向。"""
    P = [np.array(q, float).reshape(1, 3) for q in extra] + [cr.points(pose, only)]
    P = np.vstack(P); f = -np.array(view, float); f /= np.linalg.norm(f); r = np.cross(f, (0, 0, 1)); r /= np.linalg.norm(r); u = np.cross(r, f); a, b, c = P @ r, P @ u, P @ f
    tx = 18.0 / lens * (1 - margin * 2); ty = tx / aspect; tx, ty = tx, 18.0 / lens / aspect * (1 - margin * 2)
    m1, m2, m3, m4 = (a - tx * c).max(), (-a - tx * c).max(), (b - ty * c).max(), (-b - ty * c).max(); d = min(-(m1 + m2) / (2 * tx), -(m3 + m4) / (2 * ty)); A, B = (m1 - m2) / 2, (m3 - m4) / 2; k = float(np.median(c)) - d
    A += shift[0] * k * 36 / lens; B += shift[1] * k * 36 / lens / aspect
    e = r * A + u * B + f * d; return tuple(e), tuple(e + f * k)


def shoot(w, h, samples=12, tmp='/tmp/_nb_shot.png'):
    """渲一张 RGBA，返回 PIL 图。"""
    from PIL import Image
    s = bpy.context.scene; s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = int(w), int(h), 100
    s.cycles.samples = max(3, round(samples * QUALITY)); s.render.image_settings.file_format = 'PNG'; s.render.image_settings.color_mode = 'RGBA'; s.render.filepath = str(tmp)
    bpy.ops.render.render(write_still=True)
    im = Image.open(tmp).convert('RGBA'); im.load(); return im


def blob(r, z, at=(0, 0), k=0.45, sy=1.0):
    """脚下的软影子：一块中心浓、边缘透明的圆盘，只在预览里用。"""
    n = 40; vs = [(at[0], at[1], z)]; col = [1.0]
    for f, a in ((0.45, 0.8), (0.75, 0.38), (1.0, 0.0)):
        for j in range(n): vs.append((at[0] + r * f * math.cos(math.tau * j / n), at[1] + r * f * sy * math.sin(math.tau * j / n), z)); col.append(a)
    fs = [(0, 1 + j, 1 + (j + 1) % n) for j in range(n)]
    for i in range(2):
        for j in range(n): a, b = 1 + i * n, 1 + (i + 1) * n; fs.append((a + j, b + j, b + (j + 1) % n, a + (j + 1) % n))
    me = bpy.data.meshes.new('Blob'); me.from_pydata(vs, [], fs); c = me.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT')
    c.data.foreach_set('color', [q for a in col for q in (a, a, a, 1)]); me.materials.append(flat_material('Preview_Blob', '#1A1236', k))
    o = bpy.data.objects.new('Blob', me); bpy.context.scene.collection.objects.link(o); return o
