"""验收：重新导入每个 FBX 和源数据逐点核对，查点位、路网、可达性、封闭性、共面重叠、贴图，结果写进 report.json。"""
import hashlib
import json
import math
import sys
from pathlib import Path

import numpy as np

BASE = Path(__file__).resolve().parent
LIMIT = {'player_home': 120000, 'train_inside': 60000}
KINDS = {'opaque', 'ground', 'cutout', 'glass', 'window', 'sign', 'lamp', 'water'}
SPOT = {'talk', 'shop', 'sit', 'look', 'item', 'photo', 'stall', 'board', 'cat', 'wifi', 'phone'}
POSE = {'stand', 'sit', 'lean', 'phone', 'queue', 'work', 'chat'}
WHO = {'student', 'adult', 'elder', 'child', 'staff', 'any'}


def fresh(path):
    import bpy
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=str(path), use_custom_normals=True)
    bpy.context.view_layer.update()
    return {o.name: o for o in bpy.data.objects}


def world_tris(o):
    """导入后的世界坐标，再把导出时绕 Z 转的 180° 转回来"""
    me = o.data
    v = np.empty(len(me.vertices) * 3, np.float32)
    me.vertices.foreach_get('co', v)
    M = np.array(o.matrix_world)
    w = np.c_[v.reshape(-1, 3), np.ones(len(me.vertices))] @ M.T
    w = w[:, :3] * (-1, -1, 1)
    t = np.empty(len(me.loops), np.int32)
    me.loops.foreach_get('vertex_index', t)
    return w, t.reshape(-1, 3)


def fbx(path, root, src, full, err):
    """源数据 src={对象: 数组} 和重新导入的结果逐点比"""
    ob = fresh(path)
    r = dict(file=path.name, sha256=hashlib.sha256(path.read_bytes()).hexdigest(), bytes=path.stat().st_size, objects={})
    e = ob.get(root)
    if e is None or e.type != 'EMPTY' or e.matrix_world.translation.length > 1e-6 or max(abs(x - 1) for x in e.scale) > 1e-6:
        err.append('%s 根节点不对' % path.name)
    names = {n for n, o in ob.items() if o.type == 'MESH'}
    if names != set(src):
        err.append('%s 对象不一致：%s' % (path.name, names ^ set(src)))
    worst = 0.0
    for n, d in src.items():
        o = ob.get(n)
        if o is None:
            continue
        if o.parent is not e:
            err.append('%s 没有直接挂在根节点下' % n)
        v, t = world_tris(o)
        if len(t) != len(d['T']) or any(len(p.vertices) != 3 for p in o.data.polygons[:50]):
            err.append('%s 三角面数不对' % n)
            continue
        dv = float(np.abs(v[t] - d['V'][d['T']]).max())
        worst = max(worst, dv)
        piv = np.array(o.matrix_world.translation) * (-1, -1, 1)
        if np.abs(piv - d['pivot']).max() > 1e-4:
            err.append('%s 原点不对' % n)
        row = dict(triangles=len(t), pivot_unity=[round(float(x), 4) for x in (d['pivot'][0], d['pivot'][2], d['pivot'][1])])
        if full:
            mats = [m.name for m in o.data.materials]
            row['materials'] = mats
            if mats != d['names']:
                err.append('%s 材质不一致' % n)
            if len(mats) > 12:
                err.append('%s 材质超过 12 个' % n)
            if len(o.data.uv_layers) != 1:
                err.append('%s UV 层数不对' % n)
            else:
                uv = np.empty(len(o.data.loops) * 2, np.float32)
                o.data.uv_layers[0].data.foreach_get('uv', uv)
                if np.abs(uv.reshape(-1, 3, 2) - d['UV']).max() > 1e-4:
                    err.append('%s UV 不一致' % n)
            ca = o.data.color_attributes
            if [c.name for c in ca] != ['Col']:
                err.append('%s 顶点色不对：%s' % (n, [c.name for c in ca]))
            else:
                c = np.empty(len(o.data.loops) * 4, np.float32)
                ca[0].data.foreach_get('color_srgb', c)
                c = c.reshape(-1, 3, 4)
                a = np.stack([d['R'], d['G'], d['B']], -1)
                if np.abs(c[..., :3] - a).max() > .006 or c[..., 3].min() < .999:
                    err.append('%s 顶点色数值不一致 %.3f' % (n, np.abs(c[..., :3] - a).max()))
                row['ao_min'] = round(float(d['R'].min()), 3)
        r['objects'][n] = row
    r['max_position_error_m'] = round(worst, 6)
    r['triangles'] = int(sum(q['triangles'] for q in r['objects'].values()))
    if worst > .001:
        err.append('%s 坐标误差 %.4f' % (path.name, worst))
    return r


def coplanar(data):
    """同一平面、同一朝向、又互相压住的三角形（会闪烁）。返回 [(面积, 对象, 位置)...]"""
    P, N, who = [], [], []
    for n, d in data.items():
        a = d['V'][d['T']]
        keep = ~np.isin(d['M'], [i for i, m in enumerate(d['names']) if m in ('M_glass', 'M_sheer')])
        P.append(a[keep]); N.append(np.full(keep.sum(), len(who))); who.append(n)
    P, W = np.concatenate(P), np.concatenate(N)
    nn = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])
    ar = np.linalg.norm(nn, axis=1)
    nn = nn / ar[:, None]
    dd = np.einsum('ij,ij->i', nn, P[:, 0])
    big = np.nonzero(ar > 2e-5)[0]
    key = np.c_[np.round(nn[big] * 500), np.round(dd[big] / .0005)].astype(np.int64)
    _, inv = np.unique(key, axis=0, return_inverse=True)
    inv = inv.reshape(-1)
    order = np.argsort(inv, kind='stable')
    out = []
    cuts = np.r_[0, np.nonzero(np.diff(inv[order]))[0] + 1, len(order)]
    for a, b in zip(cuts[:-1], cuts[1:]):
        g = big[order[a:b]]
        if len(g) < 2:
            continue
        n = nn[g[0]]
        k = int(np.argmax(np.abs(n)))
        ax = [i for i in range(3) if i != k]
        q = P[g][:, :, ax]
        lo, hi = q.min(1), q.max(1)
        s = np.argsort(lo[:, 0])
        q, lo, hi, gg = q[s], lo[s], hi[s], g[s]
        for i in range(len(gg) - 1):
            j = np.arange(i + 1, min(len(gg), i + 400))
            j = j[(lo[j, 0] < hi[i, 0] - 1e-4) & (lo[j, 1] < hi[i, 1] - 1e-4) & (hi[j, 1] > lo[i, 1] + 1e-4)]
            for m in j:
                A = overlap(q[i], q[m])
                if A > 4e-6:
                    c = (P[gg[i]].mean(0) + P[gg[m]].mean(0)) / 2
                    out.append((A, who[W[gg[i]]], who[W[gg[m]]], [round(float(x), 3) for x in c]))
    return sorted(out, key=lambda r: -r[0])


def overlap(a, b):
    """两个 2D 三角形的重叠面积（裁剪）"""
    def ccw(t):
        u, v = t[1] - t[0], t[2] - t[0]
        return t if u[0] * v[1] - u[1] * v[0] > 0 else t[::-1]
    a, b = ccw(a), ccw(b)
    poly = [tuple(p) for p in a]
    for i in range(3):
        p, q = b[i], b[(i + 1) % 3]
        e = q - p
        side = lambda r: e[0] * (r[1] - p[1]) - e[1] * (r[0] - p[0])
        new = []
        for k in range(len(poly)):
            c, d = poly[k], poly[(k + 1) % len(poly)]
            sc, sd = side(c), side(d)
            if sc >= 0:
                new.append(c)
            if (sc > 0) != (sd > 0) and abs(sc - sd) > 1e-15:
                t = sc / (sc - sd)
                new.append((c[0] + (d[0] - c[0]) * t, c[1] + (d[1] - c[1]) * t))
        poly = new
        if len(poly) < 3:
            return 0.0
    x = np.array(poly)
    return abs(0.5 * np.sum(x[:, 0] * np.roll(x[:, 1], -1) - np.roll(x[:, 0], -1) * x[:, 1]))


class Nav:
    """用静态碰撞体做的可达性检查：半径 0.4 米的人，会动的门按打开算"""
    CELL, RAD = .06, .40

    def __init__(s, cols):
        from mathutils.bvhtree import BVHTree
        V, T, off = [], [], 0
        for n, d in cols.items():
            if n != 'C_static' and n != 'C_platform':
                continue
            V.append(d['V']); T.append(d['T'] + off); off += len(d['V'])
        V, T = np.concatenate(V), np.concatenate(T)
        s.bvh = BVHTree.FromPolygons(V.tolist(), T.tolist(), all_triangles=True)
        s.seen, s.leaks = {}, []

    def floor(s, x, y, z):
        h = s.bvh.ray_cast((x, y, z + .32), (0, 0, -1), 1.2)
        return None if h[0] is None or h[1][2] < .7 else h[0][2]

    def free(s, x, y, z, rad=None):
        rad = rad or s.RAD
        for k in (.46, .92, 1.34):
            r = rad if k > .46 else min(rad, .40)
            if s.bvh.find_nearest((x, y, z + k), r)[0] is not None:
                return False
        return True

    def flood(s, x, y, z):
        """从出生点铺开；没有挡住却也没有地面的地方算漏"""
        c = s.CELL
        k0 = (round(x / c), round(y / c))
        z0 = s.floor(x, y, z)
        assert z0 is not None and s.free(x, y, z0), '出生点站不住 %s' % ((x, y, z),)
        s.seen[k0] = z0
        q = [k0]
        while q:
            i, j = q.pop()
            h = s.seen[i, j]
            for di, dj in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                k = (i + di, j + dj)
                if k in s.seen:
                    continue
                X, Y = k[0] * c, k[1] * c
                f = s.floor(X, Y, h)
                if f is None:
                    if s.free(X, Y, h):
                        s.leaks.append((round(X, 2), round(Y, 2), round(h, 2)))
                    continue
                if abs(f - h) > .07 or not s.free(X, Y, f):
                    continue
                s.seen[k] = f
                q.append(k)
        s.pts = np.array([(i * c, j * c, h) for (i, j), h in s.seen.items()])

    def near(s, x, y, z=None):
        d = np.hypot(s.pts[:, 0] - x, s.pts[:, 1] - y)
        if z is not None:
            d = d + 10 * (np.abs(s.pts[:, 2] - z) > .6)
        return float(d.min())


def layout(key, lay, cols, err):
    B = lambda p: (p[0], p[2], p[1])                      # Unity -> Blender
    nav = Nav(cols)
    sp = [B(q['pos']) for q in lay['spawns']]
    nav.flood(*sp[0])
    r = dict(reachable_area_m2=round(len(nav.pts) * nav.CELL ** 2, 1), leaks=len(nav.leaks), spots={}, doors={})
    if nav.leaks:
        err.append('%s 碰撞体有漏洞：%s' % (key, nav.leaks[:3]))

    def ground(name, p, rad=.2):
        f = nav.floor(*p)
        if f is None or abs(f - p[2]) > .03:
            err.append('%s %s 不在地面上（地面 %s）' % (key, name, f))
        elif not nav.free(p[0], p[1], f, rad):
            err.append('%s %s 在碰撞体里' % (key, name))
    for q in lay['spawns']:
        ground('出生点 ' + q['id'], B(q['pos']), .4)
        if nav.near(*B(q['pos'])) > .1:
            err.append('%s 出生点 %s 走不到' % (key, q['id']))
    for q in lay['doors']:
        p = B(q['pos'])
        d = nav.near(*p)
        r['doors'][q['id']] = round(d, 2)
        ground('门 ' + q['id'], p, .3)
        if d > .15:
            err.append('%s 门 %s 走不到 %.2f' % (key, q['id'], d))
    seat = 0
    for q in lay['spots']:
        p = B(q['pos'])
        if q['kind'] not in SPOT:
            err.append('spot 类型不对 ' + q['id'])
        up = q['kind'] in ('sit', 'phone', 'item') and nav.floor(*p) is not None
        d = nav.near(p[0], p[1])
        r['spots'][q['id']] = round(d, 2)
        if q['kind'] in ('sit', 'phone') or (q['kind'] == 'item' and p[2] > .3):
            h = nav.bvh.ray_cast((p[0], p[1], p[2] + .10), (0, 0, -1), .3)[0]
            if h is None or abs(h[2] - p[2]) > .09:
                err.append('%s %s 没有贴在家具上（碰撞面 %s，点 %.2f）' % (key, q['id'], None if h is None else round(h[2], 3), p[2]))
            if d > 1.0:
                err.append('%s %s 够不着 %.2f' % (key, q['id'], d))
            if q['kind'] == 'sit':
                seat += 1
                a = math.radians(q['yaw'])
                if nav.bvh.ray_cast((p[0], p[1], p[2] + .35), (math.sin(a), math.cos(a), 0), .30)[0] is not None:
                    err.append('%s %s 坐着面朝墙' % (key, q['id']))
        else:
            ground('点 ' + q['id'], p, .25)
            if d > .10:
                err.append('%s 点 %s 走不到 %.2f' % (key, q['id'], d))
    for i, q in enumerate(lay['stands']):
        p = B(q['pos'])
        if q['pose'] not in POSE or q['who'] not in WHO:
            err.append('stand 字段不对 %d' % i)
        if q['pose'] != 'sit':
            ground('站位 %d' % i, p, .22)
            if nav.near(*p) > .30:
                err.append('%s 站位 %d 走不到' % (key, i))
    ids = [q['id'] for q in lay['spots']]
    if len(ids) != len(set(ids)):
        err.append('spot id 重复')
    W = lay['walk']
    n = len(W['nodes'])
    par = list(range(n))

    def find(a):
        while par[a] != a:
            a = par[a]
        return a
    for i, j, w in W['edges']:
        par[find(i)] = find(j)
        a, b = np.array(B(W['nodes'][i])), np.array(B(W['nodes'][j]))
        L = np.linalg.norm(b - a)
        for t in np.linspace(0, 1, int(L / .1) + 2):
            c = a + (b - a) * t
            f = nav.floor(*c)
            if f is None or not nav.free(c[0], c[1], f, .30):
                err.append('%s 路网 %d-%d 在 (%.2f, %.2f) 被挡住' % (key, i, j, c[0], c[1]))
                break
    comp = len({find(i) for i in range(n)})
    if comp != 1:
        err.append('%s 路网不连通：%d 块' % (key, comp))
    fields(key, lay, nav, err)
    r.update(walk_nodes=n, walk_edges=len(W['edges']), walk_components=comp, seats=seat, stands=len(lay['stands']), lamps=len(lay['lamps']), movers=len(lay['movers']))
    return r


def fields(key, lay, nav, err):
    """其余字段：区域要罩得住点位，灯、声音、活动件的取值要合法"""
    A = lay['areas']
    inn = lambda x, z, m=.01: [q['name'] for q in A if all(abs(v - c) <= s / 2 + m for v, c, s in zip((x, z), q['center'], q['size']))]
    for q in A:
        if min(q['size']) <= 0:
            err.append('%s 区域尺寸不对 %s %s' % (key, q['name'], q['size']))
        elif not any(q['name'] in inn(p[0], p[1]) for p in nav.pts):
            err.append('%s 区域里没有能站的地方 %s' % (key, q['name']))
    for f in ('spawns', 'doors', 'spots', 'stands'):
        for q in lay[f]:
            if not inn(q['pos'][0], q['pos'][2]):
                err.append('%s %s 不在任何区域里 %s' % (key, f, q['pos']))
    for i, p in enumerate(lay['walk']['nodes']):
        if not inn(p[0], p[2]):
            err.append('%s 路网节点 %d 不在任何区域里' % (key, i))
    mats = json.loads((OUT_() / 'materials.json').read_text())
    for q in lay['lamps']:
        if q['kind'] not in ('street', 'lantern', 'neon', 'indoor') or q['range'] <= 0 or mats.get(q['mat'], {}).get('kind') != 'lamp' or len(q['color']) != 7:
            err.append('%s 灯的字段不对 %s' % (key, q['id']))
    for q in lay['sounds']:
        if q['kind'] not in ('street', 'park', 'river', 'station', 'school', 'shrine', 'indoor') or q['radius'] <= 0:
            err.append('%s 声音的字段不对 %s' % (key, q))
    for q in lay['movers']:
        if q['kind'] not in ('slide', 'turn') or q['on'] not in ('near', 'switch', 'loop') or q['seconds'] <= 0 or not q['amount'] or abs(math.dist(q['axis'], (0, 0, 0)) - 1) > 1e-6:
            err.append('%s 活动件的字段不对 %s' % (key, q['object']))


def OUT_():
    from out import OUT
    return OUT


def one(key):
    import bpy  # noqa: F401
    import build
    from out import OUT
    err = []
    d = build.load(key)
    r = dict(room=key)
    r['fbx'] = fbx(OUT / (key + '.fbx'), key, d['data'], True, err)
    r['collision'] = fbx(OUT / (key + '_col.fbx'), key + '_col', d['cols'], False, err)
    r['hidden_triangles_removed'] = int(sum(d['cut'].values()))
    if r['fbx']['triangles'] > LIMIT[key]:
        err.append('%s 面数 %d 超过 %d' % (key, r['fbx']['triangles'], LIMIT[key]))
    if r['collision']['triangles'] > 8000:
        err.append(key + ' 碰撞面太多')
    mats = json.loads((OUT / 'materials.json').read_text())
    miss = {m for q in r['fbx']['objects'].values() for m in q['materials']} - set(mats)
    if miss:
        err.append('材质不在 materials.json：%s' % miss)
    lay = json.loads((OUT / (key + '.json')).read_text())
    if lay != json.loads(json.dumps(d['lay'])):
        err.append(key + '.json 和源数据不一致')
    for q in lay['movers']:
        if q['object'] not in r['fbx']['objects']:
            err.append('会动的对象不存在 ' + q['object'])
    for n in r['collision']['objects']:
        if n != 'C_static' and 'A_' + n[2:] not in r['fbx']['objects']:
            err.append('碰撞体没有对应的活动件 ' + n)
    r['layout'] = layout(key, lay, d['cols'], err)
    z = coplanar(d['data'])
    r['coplanar_overlaps'] = dict(count=len(z), area_cm2=round(sum(q[0] for q in z) * 1e4, 1), worst=[[round(q[0] * 1e4, 1), *q[1:]] for q in z[:12]])
    r['errors'] = err
    (build.WORK / ('check_%s.json' % key)).write_text(json.dumps(r, ensure_ascii=False, indent=1))
    print(key, '面数', r['fbx']['triangles'], '碰撞', r['collision']['triangles'], '误差', r['fbx']['max_position_error_m'], '可走面积', r['layout']['reachable_area_m2'], '共面', r['coplanar_overlaps']['count'], r['coplanar_overlaps']['area_cm2'], 'cm2')
    for q in r['coplanar_overlaps']['worst'][:10]:
        print('   共面', q)
    for e in err:
        print('  ✗', e)


def textures(err):
    from PIL import Image
    from out import OUT
    mats = json.loads((OUT / 'materials.json').read_text())
    r, tot = {}, 0
    for p in sorted((OUT / 'tex').glob('*.png')):
        im = Image.open(p)
        tot += p.stat().st_size
        r[p.name] = dict(size=list(im.size), mode=im.mode, bytes=p.stat().st_size, sha256=hashlib.sha256(p.read_bytes()).hexdigest())
        if any(x & (x - 1) or x > 2048 for x in im.size):
            err.append('贴图尺寸不合规 ' + p.name)
    for n, m in mats.items():
        if m['kind'] not in KINDS:
            err.append('材质类型不对 ' + n)
        if m['tex'] and m['tex'] not in r:
            err.append('缺贴图 ' + m['tex'])
        if not 0 <= m['night'] <= 3:
            err.append('night 越界 ' + n)
    un = set(r) - {m['tex'] for m in mats.values()}
    if un:
        err.append('没用到的贴图 %s' % un)
    if tot > 12e6:
        err.append('贴图总量 %.1f MB 超过 12 MB' % (tot / 1e6))
    return dict(files=r, total_bytes=tot)


def run(a):
    import subprocess
    import build
    if a and a[0] == '_one':
        return one(a[1])
    keys = a or build.ROOMS
    ps = [subprocess.Popen([sys.executable, str(BASE / 'build.py'), 'check', '_one', k]) for k in keys]
    if any([p.wait() for p in ps]):
        raise SystemExit('验收脚本出错')
    err = []
    rep = dict(key='home_rooms', textures=textures(err), rooms=[json.loads((build.WORK / ('check_%s.json' % k)).read_text()) for k in keys])
    err += [e for q in rep['rooms'] for e in q['errors']]
    rep['errors'], rep['passed'] = err, not err
    old = BASE / 'report.json'
    if old.exists():                                 # 产物没变，上次的重跑结论才算数
        from out import OUT
        q = json.loads(old.read_text()).get('rebuild')
        rep['rebuild'] = q if q and q['files'] == build.hashes(OUT) else None
    if len(keys) == len(build.ROOMS):
        old.write_text(json.dumps(rep, ensure_ascii=False, indent=1) + '\n')
    print('验收', '通过' if not err else '没过：%d 条' % len(err))
