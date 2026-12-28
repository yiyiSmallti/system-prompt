"""一间房：材质表、碰撞体、layout、转成 Blender 网格、导出 FBX。"""
import json
import math
import os
from collections import OrderedDict
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector

from .mesh import Builder, bake_ao, unseen
from .paint import Atlas, draw_palette

KEY = 'shop_rooms_a'
REPO = Path(__file__).resolve().parents[4]
ART = REPO / 'art/world' / KEY
OUT = Path(os.environ.get('SHOP_ROOMS_OUT') or REPO / 'game/Assets/SystemPrompt/Resources/World' / KEY)   # 环境变量只给重跑一致性检查用
TEX = OUT / 'tex'

# 照抄 assets/scenes/cache_sea_deep/export_fbx.py
SCENE_ROTATION = Matrix.Rotation(math.pi, 4, 'Z')
SETTINGS = dict(axis_forward='-Z', axis_up='Y', apply_scale_options='FBX_SCALE_UNITS',
                bake_space_transform=True, mesh_smooth_type='FACE', object_types={'MESH', 'EMPTY'},
                use_selection=True, add_leaf_bones=False, bake_anim=False, use_mesh_modifiers=True,
                path_mode='STRIP', use_custom_props=True)
OPEN = {'glass', 'lamp', 'sky', 'tint'}  # 不参与 AO 的材质


def U(x, y, z=0.):
    """Blender 坐标 -> Unity 坐标。"""
    return [round(float(x) + 0., 3), round(float(z) + 0., 3), round(float(y) + 0., 3)]


class Room:
    def __init__(self, key, name, seed):
        self.key, self.name = key, name
        self.cp = []                       # 碰撞块的平面轮廓，给路网量净宽
        self.b = Builder(seed)
        self.mats = OrderedDict()
        self.atlases = []
        self.cols = OrderedDict()
        self.views = []
        self.soft = {'wall': .6, 'ceil': .6}   # 大块墙面的 AO 减弱，免得白墙发脏
        self.lay = OrderedDict([('key', key), ('version', 1)] + [(k, []) for k in ('spawns', 'doors', 'spots', 'stands')]
                               + [('walk', {'nodes': [], 'edges': []})] + [(k, []) for k in ('props', 'lamps', 'sounds', 'movers', 'areas')])

    # ------------------------------------------------ 材质
    def mat(self, short, kind='opaque', color='#FFFFFF', shade='#C4BCE0', tex=None, night=0., alpha=None, tile=None, edge=None):
        d = OrderedDict(kind=kind, color=color, shade=shade)
        if tex: d['tex'] = tex
        d['night'] = night
        if alpha is not None: d['alpha'] = alpha
        self.mats[short] = d
        if tile:
            self.b.tiles[short] = tile if isinstance(tile, tuple) else (tile, tile)
        if edge:
            self.b.edge_of[short] = edge

    def atlas(self, short, w, h=None, **k):
        a = Atlas(f'{self.key}_{short}', w, h, **k)
        a.short = short
        self.atlases.append(a)
        return a

    def pack(self, draw=True):
        for a in self.atlases:
            if not draw:
                a.items = [(k, w, h, None, (), {}) for k, w, h, *_ in a.items]
            a.pack(TEX / f'{a.name}.png' if draw else None)
            for k in a.rects:
                assert k not in self.b.regions, k
                self.b.regions[k] = (a.short, a.uv(k))

    # ------------------------------------------------ 碰撞体
    def _c(self, name):
        return self.cols.setdefault(name, ([], []))

    def col(self, x0, y0, z0, x1, y1, z1, name='C_static', rz=0, at=(0, 0)):
        x0, x1, y0, y1, z0, z1 = min(x0, x1), max(x0, x1), min(y0, y1), max(y0, y1), min(z0, z1), max(z0, z1)
        self.colprism([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], z0, z1, name, rz, at)

    def colprism(self, pts, z0, z1, name='C_static', rz=0, at=(0, 0)):
        """凸多边形（逆时针）柱体；z0、z1 也可以给每个角一个高度（斜坡）。"""
        vs, fs = self._c(name)
        n, b = len(pts), len(vs)
        c, s = math.cos(math.radians(rz)), math.sin(math.radians(rz))
        pts = [(p[0] * c - p[1] * s + at[0], p[0] * s + p[1] * c + at[1]) for p in pts]
        lo = z0 if isinstance(z0, (list, tuple)) else [z0] * n
        hi = z1 if isinstance(z1, (list, tuple)) else [z1] * n
        if 'door' not in name: self.cp.append((pts, lo, hi))
        vs += [(*p, q) for p, q in zip(pts, lo)] + [(*p, q) for p, q in zip(pts, hi)]
        for i in range(1, n - 1):
            fs += [(b, b + i + 1, b + i), (b + n, b + n + i, b + n + i + 1)]
        for i in range(n):
            j = (i + 1) % n
            fs += [(b + i, b + j, b + n + j), (b + i, b + n + j, b + n + i)]

    def colcyl(self, x, y, r, z0, z1, n=10, name='C_static'):
        self.colprism(Builder.ngon(x, y, r / math.cos(math.pi / n), n, 180 / n), z0, z1, name)

    # ------------------------------------------------ layout（入参用 Blender 坐标和 Unity 朝向）
    def spawn(self, id, x, y, yaw=0, z=0.):
        self.lay['spawns'].append(dict(id=id, pos=U(x, y, z), yaw=yaw))

    def door(self, id, name, x, y, yaw, width, z=0.):
        self.lay['doors'].append(dict(id=id, name=name, pos=U(x, y, z), yaw=yaw, width=width))

    def spot(self, id, kind, name, x, y, yaw, z=0.):
        self.lay['spots'].append(dict(id=id, kind=kind, name=name, pos=U(x, y, z), yaw=yaw))

    def stand(self, x, y, yaw, pose='stand', who='any', z=0.):
        self.lay['stands'].append(dict(pos=U(x, y, z), yaw=yaw, pose=pose, who=who))

    def lamp(self, x, y, z, color, rng, kind='indoor'):
        self.lay['lamps'].append(dict(pos=U(x, y, z), color=color, range=rng, kind=kind))

    def sound(self, x, y, z, radius=8, kind='indoor'):
        self.lay['sounds'].append(dict(kind=kind, pos=U(x, y, z), radius=radius))

    def mover(self, obj, kind, axis, amount, seconds, on):
        self.lay['movers'].append(dict(object=obj, kind=kind, axis=list(axis), amount=amount, seconds=seconds, on=on))

    def area(self, name, x0, y0, x1, y1):
        self.lay['areas'].append(dict(name=name, center=[round((x0 + x1) / 2, 3), round((y0 + y1) / 2, 3)], size=[round(x1 - x0, 3), round(y1 - y0, 3)]))

    def walk(self, nodes, edges):
        base = len(self.lay['walk']['nodes'])
        self.lay['walk']['nodes'] += [U(*n) for n in nodes]
        self.lay['walk']['edges'] += [[a + base, b + base, w] for a, b, w in edges]

    def clearance(self, x, y, z):
        """站在这里，身子（离地 0.3 到 1.7 米）离最近的碰撞体多远。"""
        best = 9.
        for pts, lo, hi in self.cp:
            n, ins, d, q = len(pts), True, 9., (x, y)
            for i in range(n):
                (ax, ay), (bx, by) = pts[i], pts[(i + 1) % n]
                ex, ey = bx - ax, by - ay
                if ex * (y - ay) - ey * (x - ax) < 0: ins = False
                t = max(0., min(1., ((x - ax) * ex + (y - ay) * ey) / (ex * ex + ey * ey + 1e-12)))
                px, py = ax + ex * t, ay + ey * t
                e = math.hypot(x - px, y - py)
                if e < d: d, q = e, (px, py)
            if ins: d, q = 0., (x, y)
            if d >= best: continue

            def h(zs):                                  # 斜顶：按前三个角定平面
                (ax, ay), (bx, by), (cx, cy) = pts[:3]
                u, v = (bx - ax, by - ay, zs[1] - zs[0]), (cx - ax, cy - ay, zs[2] - zs[0])
                nx, ny, nz = u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]
                return zs[0] - (nx * (q[0] - ax) + ny * (q[1] - ay)) / nz
            if h(hi) > z + .3 and h(lo) < z + 1.7: best = d
        return best

    def fit_walk(self):
        """路段宽度不许写得比实际净宽还大；太窄的点报出来。"""
        N, out = self.lay['walk']['nodes'], []
        for k, (a, b, w) in enumerate(self.lay['walk']['edges']):
            p, q = N[a], N[b]
            m = max(2, int(math.dist(p, q) / .08))
            d = min(self.clearance(*(p[i] + (q[i] - p[i]) * t / m for i in (0, 2, 1))) for t in range(m + 1))
            if d < .42: out.append(f'{a}-{b}:{d * 2:.2f}')
            self.lay['walk']['edges'][k][2] = min(w, math.floor(d * 20 + 1e-6) / 10)
        if out: print(f'{self.key} 路段太窄：', ' '.join(out))

    def view(self, name, pos, look, fov=68, kind='eye', hide=()):
        self.views.append(dict(name=name, pos=pos, look=look, fov=fov, kind=kind, hide=hide))

    # ------------------------------------------------ 写文件
    def write_json(self):
        self.fit_walk()
        OUT.mkdir(parents=True, exist_ok=True)
        (OUT / f'{self.key}.json').write_text(compact(self.lay), encoding='utf-8')

    def materials(self):
        return OrderedDict((f'M_{self.key}_{k}', v) for k, v in self.mats.items())

    # ------------------------------------------------ Blender
    def to_blender(self, rays=18, ao_dist=.8, ao_strength=.72, cull=True):
        ao = bake_ao(self.b.parts, OPEN, rays, ao_dist, ao_strength, soft=self.soft)
        seen, eyes = unseen(self.b.parts, self.box) if cull else ({n: np.ones(len(p.M), bool) for n, p in self.b.parts.items()}, 0)
        self.hidden = dict(eyes=eyes, tris=sum(int((~v).sum()) for v in seen.values()))
        sc = bpy.context.scene
        sc.name = self.key
        sc.unit_settings.system = 'METRIC'
        sc.unit_settings.scale_length = 1
        mats = {}
        for k, m in self.mats.items():
            bm = bpy.data.materials.new(f'M_{self.key}_{k}')
            c = [int(m['color'][i:i + 2], 16) / 255 for i in (1, 3, 5)]
            bm.diffuse_color = (*[((v + .055) / 1.055) ** 2.4 if v > .04045 else v / 12.92 for v in c], 1)
            mats[k] = bm
        cv = bpy.data.collections.new('Visual'); cc = bpy.data.collections.new('Collision')
        sc.collection.children.link(cv); sc.collection.children.link(cc)
        root = bpy.data.objects.new(self.key, None); cv.objects.link(root)
        croot = bpy.data.objects.new(f'{self.key}_col', None); cc.objects.link(croot)
        self.stats = OrderedDict()
        for name, p in self.b.parts.items():
            me, removed = make_mesh(name, p, ao[name], mats, seen[name])
            ob = bpy.data.objects.new(name, me)
            ob.location = p.pivot
            ob.parent = root
            cv.objects.link(ob)
            self.stats[name] = dict(tris=len(me.polygons), slots=len(me.materials), dropped=removed)
        for name, (vs, fs) in self.cols.items():
            piv = self.b.parts[name[2:]].pivot if name[2:] in self.b.parts else (0, 0, 0)
            me = bpy.data.meshes.new(name)
            me.from_pydata([tuple(v[i] - piv[i] for i in range(3)) for v in vs], [], fs)
            me.update()
            ob = bpy.data.objects.new(name, me)
            ob.location = piv
            ob.parent = croot
            cc.objects.link(ob)
            ob.display_type = 'WIRE'
            self.stats[name] = dict(tris=len(me.polygons))
        bpy.context.view_layer.update()

    def export(self):
        OUT.mkdir(parents=True, exist_ok=True)
        export_fbx(OUT / f'{self.key}.fbx', self.key)
        export_fbx(OUT / f'{self.key}_col.fbx', f'{self.key}_col')


def make_mesh(name, p, ao, mats, seen):
    n = len(p.M)
    P = np.round(np.array(p.P, 'f8') - np.array(p.pivot), 5) + 0.
    uniq, inv = np.unique(P, axis=0, return_inverse=True)
    T = inv.reshape(-1, 3)
    # 去掉退化面和完全重复的面
    keep = (T[:, 0] != T[:, 1]) & (T[:, 1] != T[:, 2]) & (T[:, 0] != T[:, 2])
    S = np.sort(T, 1)
    _, first = np.unique(S, axis=0, return_index=True)
    mask = np.zeros(n, bool); mask[first] = True
    keep &= mask
    dropped = int(n - keep.sum())
    for i in np.flatnonzero(~keep)[:6]:
        print(f'  丢弃的面 {name}: {np.round(uniq[T[i]].mean(0) + np.array(p.pivot), 3).tolist()} {p.M[i]}')
    keep &= seen
    T = T[keep]
    m = len(T)
    order = [k for k in mats if k in set(np.array(p.M)[keep])]
    idx = {k: i for i, k in enumerate(order)}
    corner = np.repeat(keep, 3)
    me = bpy.data.meshes.new(name)
    me.vertices.add(len(uniq)); me.vertices.foreach_set('co', uniq.astype('f4').ravel())
    me.loops.add(3 * m); me.loops.foreach_set('vertex_index', T.astype('i4').ravel())
    me.polygons.add(m); me.polygons.foreach_set('loop_start', np.arange(0, 3 * m, 3, dtype='i4'))
    me.polygons.foreach_set('material_index', np.array([idx[k] for k, q in zip(p.M, keep) if q], 'i4'))
    me.polygons.foreach_set('use_smooth', np.ones(m, bool))
    for k in order:
        me.materials.append(mats[k])
    me.update(calc_edges=True)
    uv = me.uv_layers.new(name='UVMap')
    uv.data.foreach_set('uv', np.array(p.UV, 'f4')[corner].ravel())
    col = me.color_attributes.new('Col', 'BYTE_COLOR', 'CORNER')
    rgba = np.ones((3 * m, 4), 'f4')
    rgba[:, 0] = ao[corner]
    rgba[:, 1] = np.clip(np.array(p.G, 'f4'), 0, 1)[corner]
    rgba[:, 2] = np.repeat(np.array(p.B, 'f4')[keep], 3)
    col.data.foreach_set('color_srgb', rgba.ravel())
    me.normals_split_custom_set(np.array(p.N, 'f4')[corner].tolist())
    me.update()
    assert not me.validate(verbose=False), name
    return me, dropped


def _fixed_time():
    """FBX 头里的创建时间固定下来，重跑产物才能逐字节一致（哈希种子由 build.py 用环境变量固定）。"""
    import datetime
    from io_scene_fbx import export_fbx_bin as e
    if getattr(e, '_sp_fixed', False):
        return
    old = e.fbx_header_elements

    def header(root, scene_data, time=None):
        return old(root, scene_data, datetime.datetime(2026, 12, 24, 0, 0, 0))
    e.fbx_header_elements = header
    e._sp_fixed = True


def export_fbx(path, root_name):
    """和 export_fbx.py 的 scene=True 一样：网格直接挂根下，世界矩阵左乘绕 Z 转 180 度，导完还原。"""
    _fixed_time()
    root = bpy.data.objects[root_name]
    obs = [o for o in root.children if o.type == 'MESH']
    keep = [(o, o.matrix_world.copy()) for o in obs]
    try:
        for o, m in keep:
            o.matrix_world = SCENE_ROTATION @ m
        bpy.context.view_layer.update()
        bpy.ops.object.select_all(action='DESELECT')
        for o in [root] + obs:
            o.hide_set(False); o.select_set(True)
        bpy.context.view_layer.objects.active = root
        bpy.ops.export_scene.fbx(filepath=str(path), **SETTINGS)
    finally:
        for o, m in keep:
            o.matrix_world = m
        bpy.context.view_layer.update()


def compact(d):
    """每个条目一行，方便看差异。"""
    J = lambda v: json.dumps(v, ensure_ascii=False, separators=(',', ':'))
    out = []
    for k, v in d.items():
        if isinstance(v, list) and v:
            out.append(f'{J(k)}:[\n  ' + ',\n  '.join(J(i) for i in v) + '\n ]')
        elif k == 'walk':
            out.append(f'"walk":{{\n  "nodes":{J(v["nodes"])},\n  "edges":{J(v["edges"])}}}')
        else:
            out.append(f'{J(k)}:{J(v)}')
    s = '{\n ' + ',\n '.join(out) + '\n}\n'
    json.loads(s)
    return s


def write_materials(rooms_mats):
    J = lambda v: json.dumps(v, ensure_ascii=False)
    lines = [f' {J(k)}: {J(v)}' for k, v in rooms_mats.items()]
    (OUT / 'materials.json').write_text('{\n' + ',\n'.join(lines) + '\n}\n', encoding='utf-8')


def palette():
    draw_palette(TEX / 'shop_pal.png')
