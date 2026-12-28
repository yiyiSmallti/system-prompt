"""验收：把交付文件重新读回来逐项核对，结果写进 report.json。

python check.py <产物目录> <期望值.json> <report.json> [地图.png]
内部分四个进程同时跑：python check.py part <fbx|layout|tex> ...
"""
import hashlib, json, math, os, subprocess, sys, tempfile, time
from collections import Counter, deque
from pathlib import Path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

KEY = 'residential'
LIMIT = {KEY + '.fbx': 300000, KEY + '_col.fbx': 8000, KEY + '_far.fbx': 6000}


# ================================================================ 一、FBX 重新导入
def load_fbx(path):
    import bpy
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system = 'METRIC'
    bpy.context.scene.unit_settings.scale_length = 1
    bpy.ops.import_scene.fbx(filepath=str(path), use_custom_normals=True)
    bpy.context.view_layer.update()
    return list(bpy.context.scene.objects)


def part_fbx(out, expect, name):
    import bpy
    import numpy as np
    from mathutils import Matrix
    from export import SCENE_ROTATION, bounds
    exp = json.load(open(expect))[name]
    mats = json.load(open(Path(out) / 'materials.json'))
    objs = load_fbx(Path(out) / name)
    meshes = [o for o in objs if o.type == 'MESH']
    roots = [o for o in objs if o.parent is None]
    bad = []
    err = lambda a, b: max(abs(a[k][i] - b[k][i]) for k in ('min', 'max') for i in range(3))
    undo = SCENE_ROTATION.inverted()
    e0, e1 = err(exp['rotated_bounds'], bounds(meshes)), err(exp['bounds'], bounds(meshes, undo))
    if max(e0, e1) > .001:
        bad.append('包围盒误差 %.4f / %.4f' % (e0, e1))
    if len(roots) != 1 or roots[0].type != 'EMPTY' or roots[0].matrix_world.translation.length > 1e-6:
        bad.append('根节点不对')
    if any(o.parent != roots[0] for o in meshes):
        bad.append('有网格没直接挂在根下')
    if sorted(o.name for o in meshes) != sorted(exp['objects']):
        bad.append('对象名对不上')
    worst, neg = 0., 0
    lo, hi = np.full(4, 9.), np.full(4, -9.)
    for o in meshes:
        e, me = exp['objects'][o.name], o.data
        n = len(me.polygons)
        if n != e['tris'] or any(len(p.vertices) != 3 for p in me.polygons):
            bad.append(o.name + ' 面数不对或没三角化')
        slots = [s.material.name for s in o.material_slots]
        if slots != e['slots'] or len(slots) > 12:
            bad.append(o.name + ' 材质槽不对')
        if dict(sorted(Counter(me.materials[p.material_index].name for p in me.polygons).items())) != e['faces']:
            bad.append(o.name + ' 各材质的面数不对')
        if set(slots) - set(mats):
            bad.append(o.name + ' 有材质不在 materials.json')
        t = undo @ o.matrix_world.translation
        worst = max(worst, max(abs(t[i] - e['origin'][i]) for i in range(3)), err(e['box'], bounds([o], undo)))
        uv = me.uv_layers[0].data if me.uv_layers else None
        if uv is None or len(me.uv_layers) != 1:
            bad.append(o.name + ' 没有 UV0')
        else:
            a = np.empty(len(uv) * 2, np.float32)
            uv.foreach_get('uv', a)
            mi = np.empty(n, np.int32)
            me.polygons.foreach_get('material_index', mi)
            wrap = np.isin(mi, [i for i, q in enumerate(slots) if q in ('M_stone', 'M_roof')])          # 石墙和瓦的条带沿 U 方向重复
            q = a.reshape(-1, 3, 2)
            if not np.isfinite(a).all() or q[..., 1].min() < -1e-4 or q[..., 1].max() > 1.0001 or (q[~wrap][..., 0].size and (q[~wrap][..., 0].min() < -1e-4 or q[~wrap][..., 0].max() > 1.0001)):
                bad.append(o.name + ' UV 出格')
        c = me.color_attributes.get('Col')
        if c is None or c.data_type != 'BYTE_COLOR':
            bad.append(o.name + ' 没有顶点色 Col')
        else:
            a = np.empty(len(c.data) * 4, np.float32)
            c.data.foreach_get('color_srgb', a)
            a = a.reshape(-1, 4)
            lo, hi = np.minimum(lo, a.min(0)), np.maximum(hi, a.max(0))
        V = np.empty(len(me.vertices) * 3, np.float32)
        me.vertices.foreach_get('co', V)
        V = V.reshape(-1, 3)
        T = np.empty(n * 3, np.int32)
        me.loops.foreach_get('vertex_index', T)
        P = V[T.reshape(-1, 3)]
        ar = np.linalg.norm(np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]), axis=1) / 2
        neg += int((ar < 1e-8).sum())
    if worst > .001:
        bad.append('单个对象的原点或包围盒差 %.4f' % worst)
    if neg:
        bad.append('%d 个零面积三角形' % neg)
    tris = sum(len(o.data.polygons) for o in meshes)
    if tris > LIMIT[name]:
        bad.append('超过面数上限')
    from io_scene_fbx import parse_fbx
    tree, ver = parse_fbx.parse(str(Path(out) / name))
    ob = next(e for e in tree.elems if e.id == b'Objects')
    for r in (e for e in ob.elems if e.id == b'Model'):
        nm = r.props[1].decode().split('\x00')[0]
        pr = next(e for e in r.elems if e.id == b'Properties70')
        tr = {e.props[0].decode(): list(e.props[-3:]) for e in pr.elems if e.props[0] in (b'Lcl Translation', b'Lcl Rotation', b'Lcl Scaling')}
        for q, d in (('Lcl Translation', 0.), ('Lcl Rotation', 0.), ('Lcl Scaling', 1.)):
            if q == 'Lcl Translation' and nm in exp['objects'] and any(exp['objects'][nm]['origin']):
                continue                                      # 活动件的平移前面按原点核对过
            if max(abs(x - d) for x in tr.get(q, [d] * 3)) > 1e-6:
                bad.append('%s 的 %s 不是默认值' % (nm, q))
    return {'fbx': {name: dict(ok=not bad, problems=bad, triangles=tris, limit=LIMIT[name], objects=len(meshes), mb=round((Path(out) / name).stat().st_size / 1e6, 2),
                               bounds_error_m=round(max(e0, e1), 6), object_error_m=round(worst, 6), max_slots=max(len(o.material_slots) for o in meshes),
                               col_min=[round(float(x), 3) for x in lo], col_max=[round(float(x), 3) for x in hi], bounds=exp['bounds'])}}


# ================================================================ 二、贴图和材质表
def part_tex(out, *_):
    from PIL import Image
    out = Path(out)
    mats = json.load(open(out / 'materials.json'))
    bad, tex, tot = [], {}, 0
    kinds = {'opaque', 'ground', 'cutout', 'glass', 'window', 'sign', 'lamp', 'water'}
    for n, d in mats.items():
        if d['kind'] not in kinds or not n.startswith('M_') or not 0 <= d['night'] <= 3 or (d['kind'] == 'glass' and 'alpha' not in d):
            bad.append(n + ' 字段不对')
        if d['tex'] and not (out / 'tex' / d['tex']).exists():
            bad.append(n + ' 贴图不存在')
    for f in sorted((out / 'tex').glob('*.png')):
        w, h = Image.open(f).size
        s = f.stat().st_size
        tot += s
        tex[f.name] = dict(size=[w, h], kb=round(s / 1024))
        if w > 2048 or h > 2048 or w & (w - 1) or h & (h - 1):
            bad.append(f.name + ' 边长不合规')
        if f.name not in {d['tex'] for d in mats.values()}:
            bad.append(f.name + ' 没有材质用它')
    if tot > 12 * 1024 * 1024:
        bad.append('贴图总量超过 12 MB')
    return {'textures': dict(ok=not bad, problems=bad, total_mb=round(tot / 1048576, 2), files=tex, materials=len(mats))}


# ================================================================ 三、碰撞体上的行走
# 公共道具在游戏里自带碰撞，这里按规格尺寸放一个替身：('b', 宽, 深, 高) 或 ('c', 半径, 高)
PROPS = dict(vending_a=('b', 1.15, .75, 1.83), vending_b=('b', 1.15, .75, 1.83), bench_wood=('b', 1.6, .6, .8), bench_stone=('b', 1.8, .5, .45), bins=('b', 1.2, .5, 1.), mailbox=('b', .5, .5, 1.35),
             phone_booth=('b', .95, .95, 2.3), bike_a=('b', .55, 1.7, 1.05), bike_b=('b', .55, 1.7, 1.05), bike_rack=('b', 2.5, .8, .9), lamp_street=('c', .12, 6.), lamp_retro=('c', .12, 3.5), utility_pole=('c', .18, 9.),
             road_mirror=('c', .08, 2.8), guard_rail=('b', 2., .15, .8), bollard=('c', .08, .8), planter=('b', 1.2, .45, .6), pots=('b', .9, .5, .6), a_board=('b', .6, .6, .9), cone=('c', .18, .7), ac_unit=('b', .8, .35, .6),
             fountain_drink=('b', .4, .4, .95), crates=('b', .9, .6, .9), boxes=('b', 1., .8, .8), cafe_set=('b', 1.6, 1.6, .75), hedge=('b', 2., .7, .9), car_kei=('b', 1.5, 3.4, 1.7), car_sedan=('b', 1.8, 4.6, 1.5),
             car_van=('b', 1.8, 4.7, 1.95), truck_small=('b', 1.8, 4.7, 1.95), scooter=('b', .6, 1.7, 1.1), pine=('c', .3, 4.), ginkgo=('c', .3, 4.), bamboo=('c', .5, 4.), bush_round=('c', .42, .8),
             sakura_a=('c', .3, 3.), sakura_b=('c', .3, 3.), sakura_c=('c', .3, 3.), sakura_young=('c', .15, 2.), tree_green_a=('c', .3, 3.), tree_green_b=('c', .3, 3.))


class Nav:
    """在碰撞体上一格一格走：0.4 米半径、1.75 米高、台阶 0.32 米。碰撞体只认正面，和 PhysX 一样。"""
    CELL, R, STEP, HEAD, EDGE = .2, .4, .32, 1.75, 72.9

    def __init__(s, V, T, props=()):
        from mathutils import Vector
        from mathutils.bvhtree import BVHTree
        s.Vec = Vector
        V, T = [tuple(p) for p in V], [tuple(t) for t in T]
        for p in props:
            c = PROPS.get(p['id'])
            if not c:
                continue
            x, z, y = p['pos']                                # layout 是 Unity 坐标，这里换回来
            k = p.get('scale', 1.)
            a = math.radians(p['yaw'])
            if c[0] == 'b':
                w, d, h = c[1] / 2 * k, c[2] / 2 * k, c[3] * k
                ring = [(-w, -d), (w, -d), (w, d), (-w, d)]
                ring = [(-u * math.cos(a) - v * math.sin(a), u * math.sin(a) - v * math.cos(a)) for u, v in ring]
            else:
                h = c[2] * k
                ring = [(math.cos(i * math.pi / 4) * c[1] * k, math.sin(i * math.pi / 4) * c[1] * k) for i in range(8)]
            n, o = len(ring), len(V)
            V += [(x + u, y + v, z - .02) for u, v in ring] + [(x + u, y + v, z + h) for u, v in ring]
            for i in range(n):
                j = (i + 1) % n
                T += [(o + i, o + j, o + n + j), (o + i, o + n + j, o + n + i)]
            T += [(o + n, o + n + i, o + n + i + 1) for i in range(1, n - 1)]
        s.t = BVHTree.FromPolygons(V, T, all_triangles=True)
        s.D = [Vector((math.cos(i * math.pi / 4), math.sin(i * math.pi / 4), 0.)) for i in range(8)]
        s.DN, s.UP = Vector((0, 0, -1)), Vector((0, 0, 1))
        s.seen, s.drops, s.edge = {}, [], set()

    def hit(s, o, d, L):
        """第一个迎面的面；背面穿过去。"""
        while L > 1e-4:
            p, n, _, t = s.t.ray_cast(o, d, L)
            if p is None:
                return None
            if n.dot(d) < 0:
                return p, n, t
            o = p + d * 1e-3
            L -= t + 1e-3
        return None

    def floor(s, x, y, z, up=None, down=None):
        up = s.STEP if up is None else up
        h = s.hit(s.Vec((x, y, z + up)), s.DN, up + (s.STEP if down is None else down))
        return h[0].z if h and h[1].z > .7 else None

    def free(s, x, y, z, r=None):
        r = r or s.R
        if s.hit(s.Vec((x, y, z + .3)), s.UP, s.HEAD - .3):
            return False
        for h in (.42, .95, 1.6):
            o = s.Vec((x, y, z + h))
            for d in s.D:
                if s.hit(o, d, r):
                    return False
        return True

    def key(s, x, y):
        return round(x / s.CELL), round(y / s.CELL)

    def flood(s, x, y, z):
        i, j = s.key(x, y)
        z0 = s.floor(i * s.CELL, j * s.CELL, z, .5, .6)
        assert z0 is not None, ('起点脚下没地', x, y, z)
        q = deque([(i, j, z0)])
        s.seen.setdefault((i, j), []).append(z0)
        lim = s.EDGE / s.CELL
        while q:
            i, j, z = q.popleft()
            for di, dj in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                a, b = i + di, j + dj
                if abs(a) > lim or abs(b) > lim:
                    s.edge.add((i, j))
                    continue
                X, Y = a * s.CELL, b * s.CELL
                f = s.floor(X, Y, z)
                if f is None:
                    if s.free(X, Y, z, .38):                  # 前面没东西挡，脚下却是空的
                        g = s.hit(s.Vec((X, Y, z + .1)), s.DN, 30.)
                        s.drops.append((round(X, 1), round(Y, 1), round(z, 2), round(z - g[0].z, 2) if g else None))
                    continue
                v = s.seen.setdefault((a, b), [])
                if any(abs(f - c) < .25 for c in v):
                    continue
                if not s.free(X, Y, f):
                    continue
                v.append(f)
                q.append((a, b, f))

    def near(s, x, y, z, r, dz=.4):
        """离这个点最近的走得到的格子有多远。"""
        n = int(r / s.CELL) + 1
        i, j = s.key(x, y)
        best = None
        for a in range(i - n, i + n + 1):
            for b in range(j - n, j + n + 1):
                for c in s.seen.get((a, b), ()):
                    if abs(c - z) < dz:
                        d = math.hypot(a * s.CELL - x, b * s.CELL - y)
                        if d <= r and (best is None or d < best):
                            best = d
        return best


def part_layout(out, expect, png=''):
    import numpy as np
    L = json.load(open(Path(out) / 'layout.json'))
    objs = load_fbx(Path(out) / (KEY + '_col.fbx'))
    from export import SCENE_ROTATION
    st = next(o for o in objs if o.name == 'C_static')
    m = SCENE_ROTATION.inverted() @ st.matrix_world
    V = [tuple(m @ v.co) for v in st.data.vertices]
    T = [tuple(p.vertices) for p in st.data.polygons]
    B = lambda p: (p[0], p[2], p[1])                          # Unity -> Blender
    bad = []
    bare = Nav(V, T)
    nav = Nav(V, T, L['props'])
    sp = {s['id']: s for s in L['spawns']}
    t0 = time.time()
    nav.flood(*B(sp['home']['pos']))
    cells = sum(len(v) for v in nav.seen.values())
    # 每个点脚下有地、不在碰撞体里
    pts = [('spawn ' + s['id'], s['pos'], 0) for s in L['spawns']] + [('door ' + d['id'], d['pos'], 0) for d in L['doors']]
    pts += [('spot ' + s['id'], s['pos'], .44 if s['kind'] == 'sit' else 0) for s in L['spots']] + [('stand %d' % i, s['pos'], .44 if s['pose'] == 'sit' else 0) for i, s in enumerate(L['stands'])]
    pts += [('walk %d' % i, p, 0) for i, p in enumerate(L['walk']['nodes'])]
    for n, p, seat in pts:
        x, y, z = B(p)
        if n.startswith('door'):                              # 门槛中点在墙面上，往门外退半步再量
            a = math.radians(next(d for d in L['doors'] if 'door ' + d['id'] == n)['yaw'])
            x, y = x + .5 * math.sin(a), y + .5 * math.cos(a)
        x, y = max(-72.75, min(72.75, x)), max(-72.75, min(72.75, y))
        f = bare.floor(x, y, z - seat, .3, .3)
        if f is None or abs(f - (z - seat)) > .08:
            bad.append('%s 不在地面上 %s %s' % (n, p, None if f is None else round(f - z + seat, 2)))
        elif not n.startswith('door') and not bare.free(x, y, f, .18):
            bad.append('%s 在碰撞体里或贴着墙 %s' % (n, p))
        r = 1.1 if n.startswith('door') or seat else .55
        if nav.near(x, y, z - seat, r) is None:
            bad.append('%s 从出生点走不到 %s' % (n, p))
    # 口子：边界中点两侧各 3 米都能走
    mouths = {}
    for n, (x, y) in dict(east=(73, 0), west=(-73, 0), north=(0, 73), south=(0, -73)).items():
        k = [t for t in range(-20, 21) if nav.seen.get((round(x / .2) - (2 if x > 0 else -2) if x else t, round(y / .2) - (2 if y > 0 else -2) if y else t))]
        w = len(k) * .2 + .6
        mouths[n] = round(w, 1)
        if w < 6:
            bad.append('%s 口子净宽只有 %.1f' % (n, w))
    # 路网：连通、每段都走得通
    N, E = L['walk']['nodes'], L['walk']['edges']
    adj = {i: set() for i in range(len(N))}
    for a, b, w in E:
        adj[a].add(b)
        adj[b].add(a)
    q, vis = [0], {0}
    while q:
        for b in adj[q.pop()]:
            if b not in vis:
                vis.add(b)
                q.append(b)
    if len(vis) != len(N):
        bad.append('路网不连通：%d/%d' % (len(vis), len(N)))
    blocked = []
    for a, b, w in E:
        p, r = B(N[a]), B(N[b])
        n = max(2, int(math.dist(p, r) / .4))
        for i in range(n + 1):
            t = i / n
            x, y, z = (p[j] + (r[j] - p[j]) * t for j in range(3))
            x, y = max(-72.7, min(72.7, x)), max(-72.7, min(72.7, y))
            if nav.near(x, y, z, .45, .6) is None:
                blocked.append((a, b, round(x, 1), round(y, 1), round(z, 1)))
                break
    if blocked:
        bad += ['路段 %d-%d 在 (%.1f, %.1f, %.1f) 走不通' % q for q in blocked]
    for x, y in ((73, 0), (-73, 0), (0, 73), (0, -73)):
        if not any(abs(p[0] - x) < .01 and abs(p[2] - y) < .01 for p in N):
            bad.append('路网没接到口子 %s' % ((x, y),))
    # 没有护栏的落差
    big = [d for d in nav.drops if d[3] is None or d[3] > 1.]
    uniq = sorted({(round(d[0]), round(d[1]), d[3]) for d in big}, key=str)
    if big:
        bad.append('有 %d 处没挡住的落差，例如 %s' % (len(uniq), uniq[:6]))
    # 数量和字段
    from collections import Counter
    kinds = Counter(s['kind'] for s in L['spots'])
    ids = [s['id'] for s in L['spots']]
    if len(L['stands']) < 25 or len(ids) < 12 or kinds['wifi'] != 1 or kinds['cat'] < 3 or len(set(ids)) != len(ids):
        bad.append('数量不够或 id 重复')
    if not {'home', 'home_door', 'view'} <= set(sp):
        bad.append('缺出生点')
    names = set()
    for f in (KEY + '.fbx',):
        names |= set(json.load(open(expect))[f]['objects'])
    if any(m['object'] not in names for m in L['movers']):
        bad.append('movers 指到了不存在的对象')
    wf = next(s for s in L['spots'] if s['kind'] == 'wifi')
    x, y, z = B(wf['pos'])
    if not nav.free(x, y, z, 1.):
        bad.append('信标位直径 2 米内有东西')
    far = max(math.hypot(p['pos'][0], p['pos'][2]) for p in L['props'])
    if any(abs(p['pos'][0]) > 73.2 or abs(p['pos'][2]) > 73.2 for p in L['props']):
        bad.append('有道具出了街区')
    if png:
        from PIL import Image
        S = 5
        im = np.full((730 + 1, 730 + 1, 3), 40, np.uint8)
        for (i, j), zs in nav.seen.items():
            if not zs:
                continue
            z = max(zs)
            c = [(120, 200, 120), (150, 190, 230), (240, 210, 130), (240, 150, 150), (200, 120, 220)][0 if z < 1.4 else 1 if z < 4 else 2 if z < 7 else 3 if z < 10 else 4]
            if 0 <= 365 - j < 731 and 0 <= 365 + i < 731:
                im[365 - j, 365 + i] = c
        def dot(p, c, r=2):
            x, y, _ = B(p)
            a, b = int(365 - y * 5), int(365 + x * 5)
            im[max(0, a - r):a + r + 1, max(0, b - r):b + r + 1] = c
        for s in L['spots']:
            dot(s['pos'], (255, 60, 60))
        for s in L['stands']:
            dot(s['pos'], (60, 90, 255))
        for d in big:
            dot((d[0], 0, d[1]), (255, 255, 0), 1)
        for a, b, w in E:
            p, r = N[a], N[b]
            n = int(math.dist(p, r) * 5) + 1
            for i in range(n):
                t = i / n
                dot([p[j] + (r[j] - p[j]) * t for j in range(3)], (0, 0, 0), 0)
        Image.fromarray(im).resize((1462, 1462), 0).save(png)
    return {'layout': dict(ok=not bad, problems=bad, counts={q: len(L[q]) for q in ('spawns', 'doors', 'spots', 'stands', 'props', 'lamps', 'sounds', 'movers', 'areas')}, spot_kinds=dict(sorted(kinds.items())),
                           walk=dict(nodes=len(N), edges=len(E), connected=len(vis) == len(N)), reach=dict(cells=cells, area_m2=round(cells * .04), radius_m=.4, mouths_m=mouths, unguarded_drops=len(uniq)))}


# ================================================================ 合并
def run(out, expect, report, png=''):
    here = os.path.abspath(__file__)
    jobs = [('fbx', KEY + '.fbx'), ('fbx', KEY + '_col.fbx'), ('fbx', KEY + '_far.fbx'), ('tex', ''), ('layout', png)]
    with tempfile.TemporaryDirectory() as td:
        ps = []
        for i, (p, a) in enumerate(jobs):
            ps.append(subprocess.Popen([sys.executable, here, 'part', p, str(out), str(expect), '%s/%d.json' % (td, i), a], stdout=subprocess.DEVNULL, stderr=open('%s/%d.txt' % (td, i), 'w')))
        R = dict(key=KEY, fbx={})
        for i, p in enumerate(ps):
            if p.wait():
                print(open('%s/%d.txt' % (td, i)).read()[-3000:])
                raise SystemExit('验收脚本出错：%s' % (jobs[i],))
            d = json.load(open('%s/%d.json' % (td, i)))
            R['fbx'].update(d.pop('fbx', {}))
            R.update(d)
    out = Path(out)
    R['sha256'] = {str(f.relative_to(out)): hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted(out.rglob('*')) if f.is_file() and f.suffix in ('.fbx', '.json', '.png') and f.name != 'reg.json'}
    R['ok'] = all(v['ok'] for v in R['fbx'].values()) and R['textures']['ok'] and R['layout']['ok']
    if os.path.exists(report):
        old = json.load(open(report))
        if 'rebuild' in old:
            R['rebuild'] = old['rebuild']
    json.dump(R, open(report, 'w'), ensure_ascii=False, indent=1)
    for f, v in R['fbx'].items():
        print('  %-22s %s %d/%d 面 %s' % (f, '通过' if v['ok'] else '没过', v['triangles'], v['limit'], v['problems']))
    print('  贴图', '通过' if R['textures']['ok'] else '没过', R['textures']['total_mb'], 'MB', R['textures']['problems'])
    print('  布局', '通过' if R['layout']['ok'] else '没过', R['layout']['counts'], R['layout']['reach'])
    for b in R['layout']['problems']:
        print('    -', b)
    return R


if __name__ == '__main__':
    if sys.argv[1] == 'part':
        _, _, p, out, expect, dst, arg = sys.argv
        r = dict(fbx=part_fbx, tex=part_tex, layout=part_layout)[p](out, expect, arg)
        json.dump(r, open(dst, 'w'), ensure_ascii=False)
    else:
        run(*sys.argv[1:])
