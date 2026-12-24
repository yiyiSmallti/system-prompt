"""city_edge 验收：读回交付的 FBX 逐点核对，再查材质、贴图、边墙、layout 和几何毛病，结果写进 report.json。

    python validate.py            约一分钟（先要跑过 build.py，核对用的中间数据在系统临时目录 city_edge_work）
    python validate.py --rebuild  再从零重建一遍，逐文件比 SHA-256（多约两分钟）
"""
import argparse, hashlib, json, math, os, subprocess, sys, tempfile, time
from pathlib import Path
import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import lib, kit                                              # noqa: E402
import cull as C                                             # noqa: E402

KEY = 'city_edge'
OUT = HERE.parents[2] / 'game/Assets/SystemPrompt/Resources/World/city_edge'
WORK = Path(tempfile.gettempdir()) / 'city_edge_work'
BUDGET, SLOTS = 200000, 12
KINDS = {'opaque', 'ground', 'cutout', 'glass', 'window', 'sign', 'lamp', 'water'}
FIELDS = ('spawns', 'doors', 'spots', 'stands', 'props', 'lamps', 'sounds', 'movers', 'areas')
R, BAD, BACK = {}, [], {}
T0 = time.time()


def log(*a):
    print('[%6.1f s]' % (time.time() - T0), *a, flush=True)


def need(ok, what):
    """一条硬性要求；不满足就记下来，最后一起报。"""
    if not ok:
        BAD.append(what)
    return bool(ok)


def load(path):
    z = np.load(path)
    out = {}
    for k in sorted({f.split('|')[0] for f in z.files}):
        out[k] = lib.G(*(z[k + '|' + f].astype(float if f != 'M' else int) for f in ('P', 'UV', 'N', 'C', 'M')))
    return out


# ---------------------------------------------------------------- 读回 FBX
def header(path, pivots={}):
    """直接读二进制：坐标轴、单位、每个节点自己的变换。"""
    from io_scene_fbx import parse_fbx
    tree, version = parse_fbx.parse(str(path))
    get = lambda e, n: next(x for x in e.elems if x.id == n)
    ax = {e.props[0].decode(): e.props[-1] for e in get(get(tree, b'GlobalSettings'), b'Properties70').elems
          if e.props[0] in (b'UnitScaleFactor', b'UpAxis', b'UpAxisSign', b'FrontAxis', b'FrontAxisSign', b'CoordAxis', b'CoordAxisSign')}
    model, err = 0, 0.0
    for e in get(tree, b'Objects').elems:                    # 文件里写的变换就是 Unity 读到的：没有旋转缩放，平移只有活动件的转轴
        if e.id != b'Model':
            continue
        model += 1
        name = e.props[1].decode().split('\x00')[0]
        t = {p.props[0].decode(): list(p.props[-3:]) for p in get(e, b'Properties70').elems if p.props[0] in (b'Lcl Translation', b'Lcl Rotation', b'Lcl Scaling')}
        need(max(map(abs, t.get('Lcl Rotation', [0]))) < 1e-4 and max(abs(x - 1) for x in t.get('Lcl Scaling', [1])) < 1e-6, '%s 的 %s 带了旋转或缩放 %s' % (path.name, name, t))
        x, y, z = pivots.get(name, (0, 0, 0))                # FBX 是右手系，Unity 读入时翻 X
        err = max(err, max(abs(u - v) for u, v in zip(t.get('Lcl Translation', [0, 0, 0]), (-x, y, z))))
    need(err < .001, '%s 里的平移和转轴差 %.4f 米' % (path.name, err))
    return dict(fbx_version=version, axes=ax, models=model, raw_transform_error_m=float('%.2g' % err))


def raw_normals(path, auth):
    """文件里写着的逐角法线（Unity 直接读它），和作者数据比夹角。"""
    from io_scene_fbx import parse_fbx
    get = lambda e, n: next(x for x in e.elems if x.id == n)
    bad, worst = 0, 0.0
    for e in get(parse_fbx.parse(str(path))[0], b'Objects').elems:
        if e.id != b'Geometry':
            continue
        g = auth[e.props[1].decode().split('\x00')[0]]
        l = get(e, b'LayerElementNormal')
        need(get(l, b'MappingInformationType').props[0] == b'ByPolygonVertex', '法线不是逐角写的')
        n = np.array(get(l, b'Normals').props[0], float).reshape(-1, 3)
        if get(l, b'ReferenceInformationType').props[0] == b'IndexToDirect':
            n = n[np.array(get(l, b'NormalsIndex').props[0], int)]
        a = g.N.reshape(-1, 3)[:, [0, 2, 1]] * (1, 1, -1)    # Blender 的 (x, y, z) 在文件里是 (x, z, -y)
        d = np.degrees(np.arccos(np.clip((n * a).sum(1) / np.maximum(np.linalg.norm(n, axis=1) * np.linalg.norm(a, axis=1), 1e-9), -1, 1)))
        bad += int((d > 1).sum())
        worst = max(worst, float(d.max()))
    return bad, worst


def check_fbx(auth, stat):
    import bpy
    p = OUT / (KEY + '.fbx')
    d = header(p, {k: v['pivot'] for k, v in stat.items() if 'pivot' in v})
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=str(p), use_custom_normals=True)
    bpy.context.view_layer.update()
    obs = {o.name: o for o in bpy.context.scene.objects if o.type == 'MESH'}
    em = [o for o in bpy.context.scene.objects if o.type == 'EMPTY']
    need(len(em) == 1 and em[0].name == KEY and all(o.parent == em[0] for o in obs.values()), '层级应当是一个原点处的空根、网格直接挂在下面')
    need(set(obs) == set(auth), '对象名对不上：%s' % (set(obs) ^ set(auth)))
    e = dict(position_m=0.0, uv=0.0, colour=0.0, normal_deg=0.0, pivot_m=0.0)
    objs, tris, lo, hi = {}, 0, np.full(3, 1e9), np.full(3, -1e9)
    for k in sorted(set(obs) & set(auth)):
        o, me, g = obs[k], obs[k].data, auth[k]
        n = len(me.polygons)
        tris += n
        M = np.array(o.matrix_world)
        co, li, mi = np.empty(len(me.vertices) * 3, np.float32), np.empty(len(me.loops), np.int32), np.empty(n, np.int32)
        me.vertices.foreach_get('co', co)
        me.loops.foreach_get('vertex_index', li)
        me.polygons.foreach_get('material_index', mi)
        need(len(li) == n * 3, k + ' 有不是三角形的面')
        if not need(n == len(g), '%s 面数 %d，应为 %d' % (k, n, len(g))):
            continue
        P = (co.reshape(-1, 3).astype(float) @ M[:3, :3].T + M[:3, 3])[li].reshape(-1, 3, 3)
        e['position_m'] = max(e['position_m'], float(np.abs(P - g.P).max()))
        Q = P * (-1, -1, 1)                                  # 转回 X 东 Y 北 Z 上，再写成 Unity 的 (x, y, z)
        BACK[k] = (Q, g.M)
        a, b = Q.reshape(-1, 3).min(0), Q.reshape(-1, 3).max(0)
        lo, hi = np.minimum(lo, a), np.maximum(hi, b)
        names = [m.name for m in me.materials]
        need(np.array_equal(np.array([lib.MID.get(x, -1) for x in names])[mi], g.M), k + ' 的面用错了材质')
        need(len(me.uv_layers) == 1, k + ' 应当只有一套 UV')
        uv = np.empty(n * 6, np.float32)
        me.uv_layers[0].data.foreach_get('uv', uv)
        need(np.isfinite(uv).all(), k + ' 的 UV 有坏数')
        e['uv'] = max(e['uv'], float(np.abs(uv.reshape(-1, 3, 2) - g.UV).max()))
        ca = me.color_attributes.get('Col')
        if need(ca is not None and len(me.color_attributes) == 1, k + ' 应当只有一套叫 Col 的顶点色'):
            c = np.empty(len(ca.data) * 4, np.float32)
            ca.data.foreach_get('color_srgb', c)
            e['colour'] = max(e['colour'], float(np.abs(c.reshape(-1, 3, 4) - np.clip(g.C, 0, 1)).max()))
        if 'pivot' in stat[k]:                               # 活动件原点在转轴上
            x, y, z = stat[k]['pivot']
            e['pivot_m'] = max(e['pivot_m'], float(np.abs(M[:3, 3] - (-x, -z, y)).max()))
        else:
            need(np.abs(M[:3, 3]).max() < 1e-5, k + ' 的原点不在世界原点')
        need(len(names) <= SLOTS, '%s 有 %d 个材质槽' % (k, len(names)))
        objs[k] = dict(triangles=n, before_cull=stat[k]['before_cull'], vertices=len(me.vertices), materials=names,
                       unity_min=[round(float(v), 2) for v in (a[0], a[2], a[1])], unity_max=[round(float(v), 2) for v in (b[0], b[2], b[1])], **({'pivot': stat[k]['pivot']} if 'pivot' in stat[k] else {}))
    e['normals_off'], e['normal_deg'] = raw_normals(p, auth)
    need(e['position_m'] < .001, '读回的坐标差 %.4f 米' % e['position_m'])
    need(e['uv'] < 1e-3 and e['colour'] < .006 and e['normal_deg'] < 1.0 and e['pivot_m'] < .001, '读回的 UV、顶点色、法线或转轴对不上 %s' % e)
    need(tris <= BUDGET, '三角面 %d 超过 %d' % (tris, BUDGET))
    used = sorted({m for v in objs.values() for m in v['materials']})
    need(set(used) <= set(lib.MATS), 'materials.json 里没有 %s' % (set(used) - set(lib.MATS)))
    R['fbx'] = dict(file=p.name, megabytes=round(p.stat().st_size / 1e6, 2), triangles=tris, budget=BUDGET, objects=len(objs), max_material_slots=max(len(v['materials']) for v in objs.values()),
                    unity_min=[round(float(v), 1) for v in (lo[0], lo[2], lo[1])], unity_max=[round(float(v), 1) for v in (hi[0], hi[2], hi[1])], roundtrip_error={k: float('%.3g' % v) for k, v in e.items()}, **d)
    R['objects'] = objs
    R['unused_materials'] = sorted(set(lib.MATS) - set(used))
    log('city_edge.fbx', tris, '三角面', len(objs), '个对象，读回误差', R['fbx']['roundtrip_error'])


def check_brief():
    """任务里写死的数字，直接从读回的 FBX 上量（下面的 x、y 是东和北，h 是高）。"""
    from mathutils.bvhtree import BVHTree
    ks = [k for k in BACK if not k.startswith('A_')]
    P = np.concatenate([BACK[k][0] for k in ks])
    own = np.repeat(np.arange(len(ks)), [len(BACK[k][0]) for k in ks])
    tree = BVHTree.FromPolygons(P.reshape(-1, 3).tolist(), np.arange(len(P) * 3).reshape(-1, 3).tolist(), all_triangles=True)

    def down(x, y, h=2.0):                                   # 从高 h 处往下看到的高度和对象
        r = tree.ray_cast((float(x), float(y), h), (0, 0, -1), 60)
        return (None, '') if r[0] is None else (r[0].z, ks[own[r[2]]])

    def runs(v, ok):                                         # 连续满足条件的区间
        out, a = [], None
        for t, f in zip(v, ok):
            if f and a is None:
                a = t
            if f:
                b = t
            if not f and a is not None:
                out.append((a, b))
                a = None
        return out + ([(a, b)] if a is not None else [])

    d = {}
    # 潜川：水面和两岸
    w = BACK['River'][0][..., 2]
    d['river_level_m'] = [round(float(w.min()), 3), round(float(w.max()), 3)]
    xs = np.arange(240, 320, .05)
    q = max(runs(xs, [down(x, 10.0)[1] == 'River' for x in xs]), key=lambda s: s[1] - s[0])
    d['river_x_at_z10'] = [round(float(t), 2) for t in q]
    need(np.abs(w + 3).max() < .001 and q[0] <= 248.01 and abs(q[1] - 310) < 1.0, '河的水面或两岸位置不对 %s' % d)
    # 铁路：轨道中心、轨面、东西两头、车站那一段空着
    ys, rail = np.arange(-243, -231, .005), {}
    for x in (-498.0, -200.0, 0.0, 300.0, 498.0):
        s = [(a, b) for a, b in runs(ys, [(down(x, y)[0] or -9) > .29 and (down(x, y)[0] or 9) < .31 for y in ys]) if .04 < b - a < .12]
        c = [round((a + b) / 2, 3) for a, b in s]
        if need(len(c) == 4, 'x=%d 处量到 %d 根钢轨，应为 4' % (x, len(c))):
            rail[x] = [round((c[0] + c[1]) / 2, 3), round((c[2] + c[3]) / 2, 3)]
            need(abs(rail[x][0] + 239) < .02 and abs(rail[x][1] + 235) < .02, 'x=%d 处轨道中心在 %s' % (x, rail[x]))
    d['track_centres_z'] = {str(int(k)): v for k, v in rail.items()}
    d['rail_top_m'] = .3
    xs = np.arange(87.05, 233, .1)                           # 车站段：除了两头的收线柱（README 写了），只许有最底下那层垫底的道砟
    q = max(runs(xs, [all((down(x, y, 30.0)[0] or -9) < -.4 for y in np.arange(-240.7, -233.4, .4)) for x in xs]), key=lambda s: s[1] - s[0])
    d['station_gap_clear_x'] = [round(float(t), 1) for t in q]
    need(q[0] < 90 and q[1] > 230, '归车站的那段铁路只空出 x %.1f 到 %.1f' % q)
    # 两座路桥：桥面高、宽
    for n, y0 in (('road_bridge_n', 80), ('road_bridge_s', -80)):
        h = [down(x, y0 + 1.0)[0] for x in np.arange(246, 310, 2.0)]
        v = np.arange(y0 - 9, y0 + 9, .02)
        s = max(runs(v, [t is not None and -.06 < t < .20 for t in (down(281.0, y)[0] for y in v)]), key=lambda s: s[1] - s[0])
        d[n] = dict(deck_m=[round(min(h), 3), round(max(h), 3)], clear_z=[round(float(t), 2) for t in s])
        need(max(map(abs, h)) < .08 and abs(s[0] - y0 + 7) < .45 and abs(s[1] - y0 - 7) < .45, '%s 桥面不对 %s' % (n, d[n]))
    # 人行桥：西端位置
    e = [(x, y) for x in np.arange(248, 250.5, .25) for y in np.arange(66, 80, .25) if down(x, y)[1] == 'E_near_bridge_n' and 0 < down(x, y)[0] < 1 and y < 76.5]
    d['footbridge_west_end'] = [round(float(np.mean([p[i] for p in e])), 1) for i in (0, 1)] if e else None
    need(bool(e), '没量到人行桥的西端')
    # 道口：八根栏木都放下
    b = {k: BACK[k][0][..., 2] for k in BACK if k.startswith('A_xing')}
    d['crossing_booms'] = dict(count=len(b), height_m=[round(float(min(v.min() for v in b.values())), 2), round(float(max(v.max() for v in b.values())), 2)])
    need(len(b) == 8 and max(np.ptp(v) for v in b.values()) < .8, '道口栏木不是八根或没放平 %s' % d['crossing_booms'])
    # 新城：楼数、最高的楼、镜原塔和塔顶绿灯
    S, M = BACK['Skyline_SE']
    tip = S[S[..., 2].argmax() // 3].mean(0)
    near = np.hypot(S[..., 0] - tip[0], S[..., 1] - tip[1]).max(1) < 26
    green = S[(M == lib.MID['M_lamp_green']) & near][..., 2]
    boxes = []
    for k in ('Skyline_SE', 'Skyline_NE', 'Skyline_ground'):
        Q = BACK[k][0][~near] if k == 'Skyline_SE' else BACK[k][0]
        Q = Q[Q[..., 2].max(1) > 35]                         # 35 米以上的部分按平面位置并成一栋一栋
        for a, b_ in zip(Q.min(1), Q.max(1)):
            boxes.append([a[0], a[1], b_[0], b_[1], b_[2]])
    B, merged = np.array(boxes), []
    while len(B):
        c, B = B[0].copy(), B[1:]
        while True:
            hit = (B[:, 0] < c[2]) & (B[:, 2] > c[0]) & (B[:, 1] < c[3]) & (B[:, 3] > c[1])
            if not hit.any():
                break
            c = np.array([min(c[0], B[hit, 0].min()), min(c[1], B[hit, 1].min()), max(c[2], B[hit, 2].max()), max(c[3], B[hit, 3].max()), max(c[4], B[hit, 4].max())])
            B = B[~hit]
        merged.append(c)
    d['skyline'] = dict(towers_over_35m=len(merged), tallest_building_m=round(float(max(c[4] for c in merged)), 1), jingyuan_tower_m=round(float(S[..., 2].max()), 2), jingyuan_tower_xz=[round(float(t), 1) for t in tip[:2]], green_light_m=round(float(green.max()), 1) if len(green) else None)
    need(len(merged) >= 40 and abs(S[..., 2].max() - 210) < .05 and len(green) and green.max() > 200, '新城天际线不合要求 %s' % d['skyline'])
    R['brief'] = d
    log('任务数字', json.dumps(d, ensure_ascii=False))


def check_wall():
    """边墙：从城里向四周和各个高度打射线，每一根都要在规定的线上被挡住。"""
    import bpy
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    p = OUT / (KEY + '_col.fbx')
    d = header(p)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=str(p))
    o = [x for x in bpy.context.scene.objects if x.type == 'MESH']
    need([x.name for x in o] == ['C_static'], '碰撞文件里应当只有 C_static')
    me = o[0].data
    v = np.array([(-(q := o[0].matrix_world @ w.co).x, -q.y, q.z) for w in me.vertices])
    t = [tuple(f.vertices) for f in me.polygons]
    b = BVHTree.FromPolygons([tuple(x) for x in v], t, all_triangles=True)
    ring = [(-233, -233.6), (233, -233.6), (233, -73), (248, -73), (248, 73), (233, 73), (233, 233), (-233, 233)]
    miss, err, n = 0, 0.0, 0
    for i in range(8):
        a, c = np.array(ring[i], float), np.array(ring[(i + 1) % 8], float)
        L = np.linalg.norm(c - a)
        out = np.array(((c - a)[1], -(c - a)[0])) / L
        for u in np.linspace(.02, L - .02, max(3, int(L / 1.5))):
            for z in (.05, 1.6, 3.0, 5.95):
                q = a + (c - a) * u / L - out * .5
                h = b.ray_cast(Vector((*q, z)), Vector((*out, 0)), 3)
                n += 1
                if h[0] is None or h[1].dot(Vector((*out, 0))) > 0:
                    miss += 1
                else:
                    err = max(err, abs(h[3] - .5))
    need(miss == 0 and err < .001, '边墙漏了 %d 根射线，位置差 %.4f' % (miss, err))
    need(abs(v[:, 2].max() - 6) < 1e-4, '边墙顶高不是 6 米')
    R['collider'] = dict(file=p.name, object='C_static', triangles=len(t), top_m=round(float(v[:, 2].max()), 3), rays=n, missed=miss, max_line_error_m=float('%.2g' % err), **d)
    log('边墙', len(t), '面，', n, '根射线全挡住' if not miss else '漏 %d 根' % miss)


# ---------------------------------------------------------------- 材质、贴图、layout
def check_files():
    mats = json.loads((OUT / 'materials.json').read_text(encoding='utf-8'))
    need(list(mats) == list(lib.MATS), 'materials.json 和登记的材质不一致')
    tex, total = {}, 0
    for n, m in mats.items():
        need(n.startswith('M_') and m.get('kind') in KINDS, n + ' 的 kind 不对')
        need(0 <= m.get('night', 0) <= 3, n + ' 的 night 越界')
        need(m['kind'] != 'glass' or 'alpha' in m, n + ' 缺 alpha')
        s = lib.hexrgb(m['shade'])
        need(m['kind'] == 'lamp' or s[2] >= s[0] - .02 and s[2] - s[1] > -.02 and np.ptp(s) > .03, n + ' 的 shade 不够冷')
        lib.hexrgb(m['color'])
        if 'tex' in m:
            need((OUT / 'tex' / m['tex']).exists(), n + ' 的贴图不在')
    for f in sorted((OUT / 'tex').iterdir()):
        need(f.suffix == '.png', '多余的文件 ' + f.name)
        w, h = Image.open(f).size
        need(max(w, h) <= 2048 and w & (w - 1) == 0 and h & (h - 1) == 0, f.name + ' 尺寸不合规')
        need(any(m.get('tex') == f.name for m in mats.values()), f.name + ' 没有材质在用')
        tex[f.name] = [w, h]
        total += f.stat().st_size
    need(total <= 12e6, '贴图合计 %.1f MB' % (total / 1e6))
    extra = sorted(str(p.relative_to(OUT)) for p in OUT.rglob('*') if p.is_file() and p.suffix not in ('.png',) and p.name not in (KEY + '.fbx', KEY + '_col.fbx', 'layout.json', 'materials.json'))
    need(not [e for e in extra if e.endswith('.meta')], '交付目录里有 .meta')
    R['materials'] = dict(count=len(mats), kinds={k: sum(m['kind'] == k for m in mats.values()) for k in sorted(KINDS)})
    R['textures'] = dict(count=len(tex), megabytes=round(total / 1e6, 2), limit_megabytes=12, sizes=tex)
    lay = json.loads((OUT / 'layout.json').read_text(encoding='utf-8'))
    need(lay['key'] == KEY and lay['version'] == 1 and all(isinstance(lay.get(f), list) for f in FIELDS) and set(lay['walk']) == {'nodes', 'edges'}, 'layout.json 结构不对')
    mv = {m['object'] for m in lay['movers']}
    act = {k for k in R['objects'] if k.startswith('A_')}
    need(mv == act, 'movers 和活动件对不上 %s' % (mv ^ act))
    need(all(m['kind'] in ('slide', 'turn') and m['on'] in ('near', 'switch', 'loop') and abs(np.linalg.norm(m['axis']) - 1) < 1e-3 for m in lay['movers']), 'movers 的字段不对')
    need(all(q['kind'] in ('street', 'lantern', 'neon', 'indoor') for q in lay['lamps']) and all(q['kind'] in ('street', 'park', 'river', 'station', 'school', 'shrine', 'indoor') for q in lay['sounds']), 'lamps 或 sounds 的 kind 不对')
    R['layout'] = dict({f: len(lay[f]) for f in FIELDS}, walk_nodes=len(lay['walk']['nodes']), note='外围走不到，按任务要求没有出生点、门、人和点位；对应检查不适用')
    R['sha256'] = sums(OUT)
    log('材质', len(mats), '贴图', len(tex), '张 %.1f MB' % (total / 1e6), 'layout', R['layout'])


def sums(d):
    return {str(p.relative_to(d)): hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(Path(d).rglob('*')) if p.is_file() and p.suffix != '.meta'}


# ---------------------------------------------------------------- 几何毛病
def views():
    """核对用机位：和剔除用的不是同一批，沿边界每 24 米一处、三种眼高、三个方向。"""
    return [(x, y, z, yaw + d, 0) for x, y, yaw in C.ring(24) for z in (1.6, 9.0, 24.0) for d in (-46, 0, 46)]


def cells():
    """每张图集里各块的位置（UV），拉伸按块比较。"""
    T = kit.T
    def r(tex, x, y, w, h):
        W, H = T.SIZE[tex]
        return (x / W, 1 - (y + h) / H, (x + w) / W, 1 - y / H)
    def band(tex, t):
        return [(-1e9, r(tex, 0, y, 1, h)[1], 1e9, r(tex, 0, y, 1, h)[3]) for y, h in t.values()]
    many = lambda t: [q for v in t.values() for q in (v if isinstance(v, list) else [v])]
    out = {'strips.png': band('strips', T.STRIPS), 'ground.png': band('ground', T.GROUND), 'mount.png': band('mount', T.MOUNT)}
    out['strips_far.png'] = out['strips.png']
    out['windows.png'] = out['windows_far.png'] = [r('windows', *q) for q in many(T.WIN)]
    out['detail.png'] = [r('detail', *q) for q in many(T.DET)]
    out['signs.png'] = [r('signs', *q) for q in many(T.SIGN)]
    return out


def stretch(g, vs):
    """贴图拉伸：横、竖两个方向每米的像素比，和同一块花纹最常见的比例相差几倍。树冠、水面、夜景楼面这类没有固定比例的不算。"""
    mats, cl = json.loads((OUT / 'materials.json').read_text(encoding='utf-8')), cells()
    e1, e2 = g.P[:, 1] - g.P[:, 0], g.P[:, 2] - g.P[:, 0]
    L = np.maximum(np.linalg.norm(e1, axis=1), 1e-9)
    ux = e1 / L[:, None]
    x2 = np.einsum('ij,ij->i', e2, ux)
    y2 = np.maximum(np.linalg.norm(e2 - ux * x2[:, None], axis=1), 1e-9)
    d1, d2 = g.UV[:, 1] - g.UV[:, 0], g.UV[:, 2] - g.UV[:, 0]
    a = d1 / L[:, None]                                      # 沿两条正交边的 UV 变化率
    b = (d2 - a * x2[:, None]) / y2[:, None]
    du, dv = np.hypot(a[:, 0], b[:, 0]), np.hypot(a[:, 1], b[:, 1])
    lr = np.log(np.maximum(du, 1e-9) / np.maximum(dv, 1e-9))
    c = g.UV.mean(1)
    r, w = np.ones(len(g)), np.zeros(len(g))
    for i, (n, m) in enumerate(mats.items()):
        for x0, y0, x1, y1 in cl.get(m.get('tex'), []):
            q = np.nonzero((g.M == i) & (c[:, 0] >= x0) & (c[:, 0] < x1) & (c[:, 1] >= y0) & (c[:, 1] < y1) & (vs > 0))[0]
            if len(q):
                o = q[np.argsort(lr[q])]
                k = np.cumsum(vs[o])
                r[q] = np.exp(np.abs(lr[q] - lr[o[np.searchsorted(k, k[-1] / 2)]]))
                w[q] = vs[q]
    return r, w


def floating(full):
    """悬空件：按共用顶点分成连通件；相交，或者顶点、边中点离别的件不到 3 厘米（远处放宽到约一个像素），算接触。
    从地形、道路、水面和伸到水里的件出发，顺着接触走不到的就是悬空。"""
    from mathutils.bvhtree import BVHTree
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    names = list(full)
    g = lib.join([full[k] for k in names])
    own = np.repeat(np.arange(len(names)), [len(full[k]) for k in names])
    grp, n = C.parts(g)
    pts = g.P.reshape(-1, 3)
    tri = np.arange(len(pts)).reshape(-1, 3)
    away = lambda q: np.hypot(np.maximum(np.maximum(-233 - q[..., 0], q[..., 0] - 248), 0), np.maximum(np.maximum(-233.6 - q[..., 1], q[..., 1] - 233), 0))
    t = BVHTree.FromPolygons(pts.tolist(), tri.tolist(), all_triangles=True)
    pr = grp[np.array(t.overlap(t), np.int64).reshape(-1, 2)]
    pairs = [pr[pr[:, 0] < pr[:, 1]]]
    q = np.concatenate([pts, (g.P + np.roll(g.P, 1, 1)).reshape(-1, 3) / 2])
    qg = np.concatenate([np.repeat(grp, 3)] * 2)
    ix = np.unique(np.concatenate([np.round(q, 3), qg[:, None]], 1), axis=0, return_index=True)[1]
    q, qg = q[ix], qg[ix]
    near, G_, hit = t.find_nearest_range, grp.tolist(), set()
    for p, a, r in zip(q.tolist(), qg.tolist(), np.clip(away(q) * .0009, .03, .6).tolist()):
        for h in near(p, r):
            b = G_[h[2]]
            if a != b:
                hit.add((a, b) if a < b else (b, a))
    pairs = np.concatenate(pairs + [np.array(sorted(hit), np.int64).reshape(-1, 2)])
    lo, hi = np.full((n, 3), 1e9), np.full((n, 3), -1e9)
    np.minimum.at(lo, grp, g.P.min(1))
    np.maximum.at(hi, grp, g.P.max(1))
    base = np.nonzero(((hi - lo)[:, :2].max(1) > 40) | (lo[:, 2] < -2.7))[0]
    a, b = np.concatenate([pairs[:, 0], np.full(len(base), base[0])]), np.concatenate([pairs[:, 1], base])
    lab = connected_components(coo_matrix((np.ones(len(a), np.int8), (a, b)), shape=(n, n)), directed=False)[1]
    good = lab[grp] == lab[base[0]]
    T = BVHTree.FromPolygons(pts.tolist(), tri[good].tolist(), all_triangles=True)
    out = []
    for l in np.unique(lab[lab != lab[base[0]]]):
        m = np.nonzero(lab[grp] == l)[0]
        p = np.unique(np.round(g.P[m].reshape(-1, 3), 3), axis=0)
        gap = min(T.find_nearest(v)[3] for v in p[::max(1, len(p) // 300)].tolist())
        a, b = p.min(0), p.max(0)
        c = (a + b) / 2
        out.append(dict(object=names[own[m[0]]], unity_center=[round(float(v), 2) for v in c[[0, 2, 1]]], size=[round(float(v), 2) for v in (b - a)[[0, 2, 1]]],
                        triangles=len(m), gap_m=round(gap, 3), gap_px=round(gap / max(3.0, float(away(c))) / math.radians(52) * 1080, 1)))
    out.sort(key=lambda o: -o['gap_px'])
    return n, out


def check_geometry(auth, full):
    G_ = {k: lib.G(g.P * (-1, -1, 1), g.UV, g.N * (-1, -1, 1), g.C, g.M) for k, g in auth.items()}
    pad = lib.quads([((-233, -233, 0), (248, -233, 0), (248, 233, 0), (-233, 233, 0))], kit.P('conc'))     # 城里的地面由别的会话做，这里垫一块平地，免得算成漏空
    pad = lib.join([pad, lib.quads([((87, -241, -.42), (233, -241, -.42), (233, -233, 0), (87, -233, 0))], kit.P('conc'))])
    names = list(G_) + ['_pad']
    g = lib.join(list(G_.values()) + [pad])
    own = np.repeat(np.arange(len(names)), [len(G_[k]) for k in G_] + [len(pad)])
    ar = np.linalg.norm(np.cross(g.P[:, 1] - g.P[:, 0], g.P[:, 2] - g.P[:, 0]), axis=1) / 2
    V = views()
    mk = C.masks_for(str(OUT / 'tex'))
    bk, bc, fz, fc, pz, vs, hole = C.probe(g, V, mk)
    cut = np.array([m['kind'] == 'cutout' for m in lib.MATS.values()])[g.M]
    ext = np.sort(np.ptp(g.P, 1), 1)[:, 1]
    leaf = np.isin(g.M, [lib.MID[m] for m in ('M_green', 'M_sakura', 'M_green_leaf', 'M_sakura_leaf', 'M_forest')])
    own_ok = own < len(names) - 1
    grp, n = C.parts(g)
    b_ = np.where(cut | (ext < .13) | ~own_ok, 0, bk)
    f_ = np.where((leaf & leaf[pz]) | ~own_ok | (own[pz] == len(names) - 1) | (fz < .12 * vs), 0, fz)
    seen = float(vs.sum())
    c = g.P.mean(1)

    def worst(a, k=8):
        tot = np.bincount(grp, a, n)
        res = []
        for i in np.argsort(-tot)[:k]:
            if tot[i] < 200:
                break
            q = np.nonzero(grp == i)[0]
            t = q[np.argmax(a[q])]
            res.append(dict(object=names[own[t]], unity=[round(float(x), 1) for x in (c[t][0], c[t][2], c[t][1])], pixels=int(tot[i])))
        return res
    r, w = stretch(g, vs)
    o = np.argsort(r)
    cw = np.cumsum(w[o]) / max(w.sum(), 1)
    top = []
    for t in np.argsort(-(w * (r > 3)))[:2000]:
        if w[t] < 300:
            break
        k = (names[own[t]], list(lib.MATS)[g.M[t]])
        if k not in [(x['object'], x['material']) for x in top]:
            top.append(dict(object=k[0], material=k[1], unity=[round(float(x), 1) for x in (c[t][0], c[t][2], c[t][1])], ratio=round(float(r[t]), 1), pixels=int(w[t])))
        if len(top) >= 8:
            break
    log('反面 %.1e 闪面 %.1e 漏空 %.1e（占露出像素）' % (b_.sum() / seen, f_.sum() / seen, hole.sum() / (len(V) * 768 ** 2)))
    np_, fl = floating({k: lib.clean(v) for k, v in full.items()})
    vis = [x for x in fl if x['gap_px'] >= 1.0]
    R['geometry'] = dict(
        degenerate_triangles=int((ar < 1e-7).sum()), views=len(V),
        back_face_share=float('%.2g' % (b_.sum() / seen)), back_face_worst=worst(b_),
        z_fight_share=float('%.2g' % (f_.sum() / seen)), z_fight_worst=worst(f_), z_fight_rule='24 位深度、近裁剪面 0.3 米',
        hole_share=float('%.2g' % (hole.sum() / (len(V) * 768 ** 2))), hole_worst_view_px=int(hole.max()),
        uv_ratio_median=round(float(r[o][np.searchsorted(cw, .5)]), 2), uv_ratio_p95=round(float(r[o][np.searchsorted(cw, .95)]), 2), uv_stretched_share=round(float(w[r > 3].sum() / max(w.sum(), 1)), 4), uv_worst=top,
        connected_parts=np_, floating_parts=len(fl), floating_visible=vis[:40])
    q = R['geometry']
    need(q['degenerate_triangles'] == 0, '有 %d 个退化三角形' % q['degenerate_triangles'])
    need(q['back_face_share'] < 2e-4, '反面露得太多')
    need(q['z_fight_share'] < 5e-5, '贴得太近会闪的面太多')
    need(q['hole_share'] < 2e-4, '地平线以下有漏空')
    need(not vis, '有 %d 个看得出来的悬空件' % len(vis))
    log('贴图比例偏差 中位 %.2f p95 %.2f 超 3 倍 %.2f%%' % (q['uv_ratio_median'], q['uv_ratio_p95'], q['uv_stretched_share'] * 100), '悬空件', len(fl), '看得出来的', len(vis))


def rebuild():
    d = tempfile.mkdtemp(prefix='city_edge_rebuild_')
    subprocess.run([sys.executable, str(HERE / 'build.py'), '--out', d, '--no-blend', '--no-validate'], check=True)
    a, b = sums(OUT), sums(d)
    diff = sorted(k for k in set(a) | set(b) if a.get(k) != b.get(k))
    need(not diff, '从零重建的结果不一致：%s' % diff)
    return dict(files=len(a), identical=not diff, different=diff, sha256_all=hashlib.sha256(json.dumps(b, sort_keys=True).encode()).hexdigest())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--rebuild', action='store_true')
    a = ap.parse_args()
    kit.register()
    auth, stat, full = load(WORK / 'authored.npz'), json.load(open(WORK / 'stat.json')), load(WORK / 'full.npz')
    check_fbx(auth, stat)
    check_brief()
    check_wall()
    check_files()
    check_geometry(auth, full)
    key = hashlib.sha256(json.dumps(R['sha256'], sort_keys=True).encode()).hexdigest()
    old = {}
    if (HERE / 'report.json').exists():
        old = json.loads((HERE / 'report.json').read_text(encoding='utf-8')).get('rebuild', {})
    R['rebuild'] = rebuild() if a.rebuild else old if old.get('sha256_all') == key else dict(identical=None, note='这一版还没跑 --rebuild')
    rep = dict(key=KEY, passed=not BAD, problems=BAD, **{k: R[k] for k in ('fbx', 'brief', 'collider', 'materials', 'textures', 'layout', 'geometry', 'rebuild', 'unused_materials', 'objects', 'sha256')})
    (HERE / 'report.json').write_text(json.dumps(rep, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    log('通过' if not BAD else '没通过：' + '；'.join(BAD))
    sys.exit(1 if BAD else 0)


if __name__ == '__main__':
    main()
