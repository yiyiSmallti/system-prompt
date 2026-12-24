# -*- coding: utf-8 -*-
"""验收：重新导入每个 FBX 核对，检查布局、路网、可达性、碰撞封闭、共面重叠、贴图。结果写进 report.json。

    python check.py            单独对现有产物跑一遍（不含「和建模时的网格逐件对比」那一项）
"""
import hashlib
import json
import math
import os
import sys
from collections import deque
from multiprocessing import get_context
import numpy as np

HALF, STEP, RAD = 73., .2, .4                                        # 街区半宽、网格步长、人的半径
CLIMB = .24                                                          # 相邻两格允许的高差（坡 31° 以内）
BODY = (.68, 1.05, 1.42)                                             # 身体三个高度，各查一个半径 0.4 的球


def snapshot(*groups):
    """建模时的网格摘要：名字 → 面数、包围盒、材质。坐标是 Blender 世界（没翻转）。"""
    out = []
    for g in groups:
        d = {}
        for o in g:
            me = o.data; co = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3) + np.array(o.location, np.float32)
            t = np.empty(len(me.loops), np.int32); me.loops.foreach_get('vertex_index', t); p = co[t].reshape(-1, 3, 3); h = hashlib.sha256(np.round(p, 5).astype('<f4').tobytes())
            if me.uv_layers: u = np.empty(len(t) * 2, np.float32); me.uv_layers[0].uv.foreach_get('vector', u); h.update(u.tobytes())
            if me.color_attributes: c = np.empty(len(t) * 4, np.float32); me.color_attributes[0].data.foreach_get('color_srgb', c); h.update(c.tobytes())
            d[o.name] = dict(sha=h.hexdigest(), tris=len(me.polygons), lo=co.min(0).tolist(), hi=co.max(0).tolist(), area=float(np.linalg.norm(np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]), axis=1).sum() / 2), mats=sorted(m.name for m in me.materials), origin=list(o.location))
        out.append(d)
    return out


def load(path):
    """读回 FBX：每个网格的世界三角形（翻回建模坐标）、材质、UV、颜色。"""
    import bpy
    old = set(bpy.data.objects); mats = set(bpy.data.materials)
    bpy.ops.import_scene.fbx(filepath=path)
    new = [o for o in bpy.data.objects if o not in old]; root = [o for o in new if o.type == 'EMPTY']; out = {}; bpy.context.view_layer.update()
    for o in new:
        if o.type != 'MESH': continue
        me = o.data; n = len(me.loops); co = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', co); M = np.array(o.matrix_world); w = co.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]; w = w * [-1, -1, 1]
        t = np.empty(n, np.int32); me.loops.foreach_get('vertex_index', t); mi = np.empty(len(me.polygons), np.int32); me.polygons.foreach_get('material_index', mi)
        d = dict(ngon=sum(1 for p in me.polygons if p.loop_total != 3), P=w[t].reshape(-1, 3, 3) if n % 3 == 0 else None, mats=[m.name.split('.')[0] for m in me.materials], mi=mi, origin=(np.array(o.matrix_world.translation) * [-1, -1, 1]).tolist(), uv=None, col=None, parent=o.parent.name.split('.')[0] if o.parent else None)
        if me.uv_layers: u = np.empty(n * 2, np.float32); me.uv_layers[0].uv.foreach_get('vector', u); d['uv'] = u.reshape(-1, 2)
        if me.color_attributes: c = np.empty(n * 4, np.float32); a = me.color_attributes[0]; a.data.foreach_get('color_srgb', c); d['col'] = c.reshape(-1, 4); d['colname'] = a.name
        out[o.name.split('.')[0]] = d
    info = dict(root=[(o.name.split('.')[0], [round(q, 5) for q in o.matrix_world.translation]) for o in root])
    for o in new: bpy.data.objects.remove(o)
    for m in set(bpy.data.materials) - mats: bpy.data.materials.remove(m)
    return out, info


# ===================== 可达性 =====================
_G = {}


def _row(rng):
    """每个格子从上往下打射线，收集能站的高度；再查身体有没有碰到东西。"""
    from mathutils import Vector
    B, xs, ys = _G['bvh'], _G['xs'], _G['ys']; out = []; dn = Vector((0, 0, -1))
    for i in rng:
        for j in range(len(ys)):
            x, y = xs[i], ys[j]; z = 12.5; k = 0; up = 99.
            while k < 12:
                p, n, idx, d = B.ray_cast(Vector((x, y, z)), dn, z + 1)
                if p is None: break
                k += 1; z = p.z - .02; room = up - p.z; up = p.z
                if n.z < .6 or room < 1.7: continue
                if all(B.find_nearest(Vector((x, y, p.z + h)), RAD)[0] is None for h in BODY): out.append((i, j, round(p.z, 4)))
    return out


def solids(layout):
    """公共道具占地：旋转的盒子；树按树干算。"""
    from world import PROP_SIZE, TREES, NOSOLID
    out = []
    for p in layout['props']:
        if p['id'] in NOSOLID: continue
        w, d, h = PROP_SIZE.get(p['id'], (1, 1, 1)); k = p['scale']
        if p['id'] in TREES: w = d = .5
        out.append((p['pos'][0], p['pos'][2], p['pos'][1], w * k / 2, d * k / 2, h * k, math.radians(p['yaw']), p['id']))
    return out


def blocked(S, x, y, z, r=RAD):
    """点到每个道具盒子的平面距离小于 r 即算挡住。x,y 可以是数组。"""
    m = np.zeros(np.shape(x), bool)
    for px, py, pz, w, d, h, a, _ in S:
        c, s = math.cos(a), math.sin(a); u, v = (x - px) * c - (y - py) * s, (x - px) * s + (y - py) * c
        m |= (np.hypot(np.maximum(np.abs(u) - w, 0), np.maximum(np.abs(v) - d, 0)) < r) & (np.abs(z - pz) < max(1.2, h)) & (z < pz + h)
    return m


def reach(bvh, layout, procs=4):
    n = int(round(2 * HALF / STEP)); xs = [-HALF + STEP * (i + .5) for i in range(n)]; _G.update(bvh=bvh, xs=xs, ys=xs)
    jobs = [list(range(i, min(n, i + 12))) for i in range(0, n, 12)]
    with get_context('fork').Pool(procs) as p: R = [q for r in p.map(_row, jobs, 1) for q in r]
    _G.clear(); I, J, Z = np.array([r[0] for r in R]), np.array([r[1] for r in R]), np.array([r[2] for r in R]); X, Y = np.array(xs)[I], np.array(xs)[J]
    ok = ~blocked(solids(layout), X, Y, Z); cell = {}
    for q in np.nonzero(ok)[0]: cell.setdefault((int(I[q]), int(J[q])), []).append(float(Z[q]))
    sp = layout['spawns'][0]['pos']; s = (int((sp[0] + HALF) / STEP), int((sp[2] + HALF) / STEP)); seen = {}
    z0 = min(cell.get(s, [9]), key=lambda z: abs(z - sp[1])); q = deque([(s[0], s[1], z0)]); seen[(s[0], s[1], z0)] = 0
    while q:
        i, j, z = q.popleft()
        for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            for h in cell.get((i + a, j + b), ()):
                if abs(h - z) <= CLIMB and (i + a, j + b, h) not in seen: seen[(i + a, j + b, h)] = seen[(i, j, z)] + 1; q.append((i + a, j + b, h))
    P = np.array([(xs[i], xs[j], z) for i, j, z in seen]); return P, cell, xs


def tri_bvh(P):
    from mathutils.bvhtree import BVHTree
    V = P.reshape(-1, 3); return BVHTree.FromPolygons(V.tolist(), np.arange(len(V)).reshape(-1, 3).tolist(), all_triangles=True)


# ===================== 共面重叠 =====================
def within(T, p, eps=2e-3):
    """点投到三角形平面上，是不是严格落在里面（双精度重心坐标，狭长三角形也准）。"""
    a, b, c = T; e = [b[i] - a[i] for i in range(3)]; f = [c[i] - a[i] for i in range(3)]; g = [p[i] - a[i] for i in range(3)]; dt = lambda u, v: u[0] * v[0] + u[1] * v[1] + u[2] * v[2]
    ee, ef, ff, eg, fg = dt(e, e), dt(e, f), dt(f, f), dt(e, g), dt(f, g); D = ee * ff - ef * ef
    if D < 1e-16: return False
    v, w = (ff * eg - ef * fg) / D, (ee * fg - ef * eg) / D; return v > eps and w > eps and v + w < 1 - eps


def _over(rng):
    from mathutils import Vector
    B, C, N = _G['bvh'], _G['C'], _G['N']; bad = []
    for i in rng:
        n, c = Vector(N[i]), Vector(C[i])
        for loc, m, k, d in B.find_nearest_range(c, .0022):
            if k == i or m.dot(n) < .995: continue
            if within(_G['P'][k], C[i]): bad.append((i, k))                       # 投影落在对方三角形里面才算
    return bad


def overlaps(P, mat, procs=4):
    """同朝向、相距不到 2 毫米、互相盖住的面（会闪）。用面心和三个内点取样。"""
    n = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]); l = np.linalg.norm(n, axis=1); keep = l > 2e-4; P, mat = P[keep], mat[keep]; n = n[keep] / l[keep][:, None]; bvh = tri_bvh(P); out = set()
    _G.update(bvh=bvh, N=n.tolist(), P=P.tolist())
    for w in ((1 / 3, 1 / 3, 1 / 3), (.7, .15, .15), (.15, .7, .15), (.15, .15, .7)):
        _G['C'] = (P[:, 0] * w[0] + P[:, 1] * w[1] + P[:, 2] * w[2]).tolist()
        with get_context('fork').Pool(procs) as p: out |= {tuple(sorted(q)) for r in p.map(_over, [range(i, min(len(P), i + 6000)) for i in range(0, len(P), 6000)], 1) for q in r}
    _G.clear(); return [(P[a].mean(0), P[b].mean(0), int(mat[a]), int(mat[b]), l[keep][a] / 2) for a, b in out]


# ===================== 反面和漏缝 =====================
def _look(rng):
    from mathutils import Vector
    B, D = _G['bvh'], [Vector(d) for d in _G['D']]; back, hole = [], []; fr = lambda v: v - math.floor(v)
    for i in rng:
        name, p = _G['eyes'][i]; e = Vector(p); high = p[2] > 20
        for d in D if not high else [(Vector((146 * fr(q * .75488) - 73, 146 * fr(q * .56984) - 73, 9 * fr(q * .41421))) - e).normalized() for q in range(1, len(D) + 1)]:
            far = 400
            if d.z < 0:                                              # 场外的地面归隔壁街区，视线到那里为止
                g = e + d * ((.12 - e.z) / d.z)
                if max(abs(g.x), abs(g.y)) > 73: far = (g - e).length
            loc, n, k, t = B.ray_cast(e, d, far)
            if k is not None:
                if n.dot(d) > .02: back.append((name, [round(q, 2) for q in loc]))
            elif d.z < -.03:                                         # 朝下看却什么都没打到：地面或墙根有缝
                q = e + d * ((.1 - e.z) / d.z)
                if max(abs(q.x), abs(q.y)) < 72.7 and (high or (q - e).length < 60): hole.append((name, [round(q.x, 2), round(q.y, 2)]))
    return back, hole


def see_through(P, L, rays=1100, procs=4):
    """站在路网节点、各点位、围墙外 3 米，再加四周 30 米高处往场里打射线：第一个碰到的面必须正对着人，往下看必须有东西。玻璃和镂空的面不算。"""
    pts = [('node%d' % i, q) for i, q in enumerate(L['walk']['nodes'])] + [(q['id'], q['pos']) for k in ('spots', 'spawns') for q in L[k]]; eyes = []
    for n, p in pts:
        if all((p[0] - q[0]) ** 2 + (p[2] - q[1]) ** 2 + 4 * (p[1] + 1.55 - q[2]) ** 2 > 2.2 ** 2 for _, q in eyes): eyes.append((n, (p[0], p[2], p[1] + 1.55)))
    inside_ = len(eyes); eyes += [('墙外', e) for t in range(-66, 67, 12) for e in ((t, -76., 1.67), (t, 76., 1.67), (-76., t, 1.67), (76., t, 1.67))]; eyes += [('高处', (110 * math.cos(a), 110 * math.sin(a), 32.)) for a in [k * math.pi / 6 for k in range(12)]]
    D = []
    for i in range(rays):                                            # 俯角 60° 到仰角 50°，等面积撒点
        z = -.866 + (.866 + .766) * (i + .5) / rays; a = i * 2.399963; r = math.sqrt(1 - z * z); D.append((r * math.cos(a), r * math.sin(a), z))
    _G.update(bvh=tri_bvh(P), eyes=eyes, D=D)
    with get_context('fork').Pool(procs) as p: R = p.map(_look, [range(i, min(len(eyes), i + 4)) for i in range(0, len(eyes), 4)], 1)
    _G.clear(); back, hole = [b for r in R for b in r[0]], [h for r in R for h in r[1]]
    return dict(stations=len(eyes), outside=len(eyes) - inside_, rays=len(eyes) * rays, back_faces=len(back), holes=len(hole), back_samples=back[:12], hole_samples=hole[:12])


# ===================== 总检查 =====================
def layout_checks(rep, L, bvh, fail):
    """点位、路网、可达性、封闭。"""
    from mathutils import Vector
    P, cell, xs = reach(bvh, L); from scipy.spatial import cKDTree
    T = cKDTree(P * [1, 1, 1.6]); near = lambda p, r: T.query(np.array([p[0], p[2], p[1] * 1.6]))[0] <= r
    S = solids(L); ground = lambda p, d=.06: (lambda h: h is not None and abs(h.z - p[1]) <= d)(bvh.ray_cast(Vector((p[0], p[2], p[1] + .4)), Vector((0, 0, -1)), 2)[0])
    free = lambda p, r=.3: all(bvh.find_nearest(Vector((p[0], p[2], p[1] + h)), r)[0] is None for h in (.55, 1., 1.45)) and not blocked(S, np.array([p[0]]), np.array([p[2]]), p[1], .28)[0]
    out = lambda d, k: [d['pos'][0] + math.sin(math.radians(d['yaw'])) * k, d['pos'][1], d['pos'][2] + math.cos(math.radians(d['yaw'])) * k]
    r = rep['layout'] = dict(counts={k: len(v) if isinstance(v, list) else [len(v['nodes']), len(v['edges'])] for k, v in L.items() if isinstance(v, (list, dict))}); sit = [s for s in L['spots'] if s['kind'] == 'sit']
    r['off_ground'] = [str(e.get('id') or e['pos']) for k in ('spawns', 'spots', 'stands') for e in L[k] if e not in sit and not ground(e['pos'])] + ['node%d' % i for i, p in enumerate(L['walk']['nodes']) if not ground(p)] + [d['id'] for d in L['doors'] if not ground(out(d, .4), .08)]
    r['inside_collider'] = [str(e.get('id') or e['pos']) for k in ('spawns', 'spots', 'stands') for e in L[k] if e not in sit and not free(e['pos'], .24 if k == 'stands' else .3)] + ['node%d' % i for i, p in enumerate(L['walk']['nodes']) if not free(p)]
    mouths = {'西南口': (-72.8, .12, -30), '西口': (-72.8, .12, 0), '西北口': (-72.8, .12, 40), '南侧门': (0, .12, -72.8)}
    r['unreachable'] = [d['id'] for d in L['doors'] if not near(out(d, .75), .4)] + [s['id'] for s in L['spots'] if not near(s['pos'] if s['kind'] != 'sit' else [out(s, .6)[0], s['pos'][1] - .43, out(s, .6)[2]], .45 if s['kind'] != 'sit' else .75)] + [k for k, p in mouths.items() if not near(p, .3)] + [s['id'] for s in L['spawns'] if not near(s['pos'], .3)] + [str(s['pos']) for s in L['stands'] if not near(s['pos'], .6)]
    # 走到边界上的格子只能在口子里；没有口子的地方不许出去
    e = P[(np.abs(P[:, 0]) > 72.6) | (np.abs(P[:, 1]) > 72.6)]; okm = ((e[:, 0] < -72) & ((np.abs(e[:, 1] + 30) < 3.6) | (np.abs(e[:, 1]) < 3.6) | (np.abs(e[:, 1] - 40) < 3.6))) | ((e[:, 1] < -72) & (np.abs(e[:, 0]) < 3.9)); r['leaks'] = [[round(float(q), 1) for q in p] for p in e[~okm][:20]]
    pool = P[(P[:, 0] > -70) & (P[:, 0] < -32.5) & (P[:, 1] > 46.5) & (P[:, 1] < 70.5)]; r['pool_locked'] = len(pool) == 0
    side = lambda p, d, h, o: (lambda q: q if q is not None else 9.)(bvh.ray_cast(Vector((p[0], p[2], h)) + Vector(o), Vector(d), 9.)[3])
    wid = {k: round(min(sum(side(p, [q * s for q in ((0, 1, 0) if p[0] < -70 else (1, 0, 0))], h, (o, 0, 0) if p[0] < -70 else (0, o, 0)) for s in (-1, 1)) for h in (.4, .9, 1.4) for o in (0, .3, .8)), 2) for k, p in mouths.items()}; r['mouth_width'] = wid      # 口子净宽：从中线往两边打射线
    r['reachable_cells'] = len(P); r['reachable_m2'] = round(len(P) * STEP * STEP); r['top_reached'] = round(float(P[:, 2].max()), 2)
    # 路网
    N, E = L['walk']['nodes'], L['walk']['edges']; adj = {i: [] for i in range(len(N))}; [(adj[a].append(b), adj[b].append(a)) for a, b, w in E]; seen, q = {0}, [0]
    while q:
        for b in adj[q.pop()]:
            if b not in seen: seen.add(b); q.append(b)
    bad = []; drop = lambda p: (lambda h: p if h is None else [p[0], h.z, p[2]])(bvh.ray_cast(Vector((p[0], p[2], p[1] + .55)), Vector((0, 0, -1)), 1.2)[0])      # 线是直的，地面有台阶：取线正下方的地面
    for a, b, w in E:
        A, B = np.array(N[a]), np.array(N[b]); l = np.linalg.norm(B - A); m = max(2, int(l / .5)); miss = sum(not near(drop((A + (B - A) * t).tolist()), .32) for t in np.linspace(0, 1, m))
        if miss: bad.append([a, b, round(miss / m, 2), [round(float(v), 1) for v in (A[0], A[2], B[0], B[2])]])
    ends = {k: min(math.hypot(p[0] - n[0], p[2] - n[2]) for n in N) for k, p in mouths.items()}; r['walk'] = dict(nodes=len(N), edges=len(E), connected=len(seen) == len(N), blocked_edges=bad, mouth_gap={k: round(v, 2) for k, v in ends.items()})
    w = [s for s in L['spots'] if s['kind'] == 'wifi']; r['wifi_clear'] = len(w) == 1 and bvh.find_nearest(Vector((w[0]['pos'][0], w[0]['pos'][2], w[0]['pos'][1] + 1.2)), 1.1)[0] is None and not blocked(S, np.array([w[0]['pos'][0]]), np.array([w[0]['pos'][2]]), .2, 1.)[0]
    talk = sum(s['kind'] == 'talk' for s in L['spots']); r['talk'] = talk; r['student_stands'] = sum(s['who'] == 'student' for s in L['stands'])
    for k in ('off_ground', 'inside_collider', 'unreachable', 'leaks'): r[k] and fail.append('%s: %s' % (k, r[k][:12]))
    bad and fail.append('路网有边走不通: %s' % bad[:8]); len(seen) == len(N) or fail.append('路网不连通'); max(ends.values()) <= .6 or fail.append('路网没接到口子'); min(wid.values()) >= 6 or fail.append('口子不够宽 %s' % wid)
    r['wifi_clear'] or fail.append('wifi 点有遮挡'); r['pool_locked'] or fail.append('泳池没锁住'); talk >= 6 or fail.append('talk 不够'); len(L['stands']) >= 25 or fail.append('stands 不够'); len(L['spots']) >= 12 or fail.append('spots 不够')
    ids = [s['id'] for s in L['spots']] + [s['id'] for s in L['spawns']]; len(set(ids)) == len(ids) or fail.append('id 重复')
    return P


def run(HERE, GAME, snap, log=print):
    rep = dict(key='campus_sports'); fail = []; J = lambda f: json.load(open(os.path.join(GAME, f), encoding='utf-8'))
    M, L = J('materials.json'), J('layout.json'); lim = dict(campus_sports=300000, campus_sports_col=8000, campus_sports_far=6000); data = {}; rep['fbx'] = {}
    for i, (n, cap) in enumerate(lim.items()):
        p = os.path.join(GAME, n + '.fbx'); D, info = load(p); data[n] = D; tris = sum(len(d['mi']) for d in D.values()); r = rep['fbx'][n] = dict(bytes=os.path.getsize(p), tris=tris, limit=cap, objects={k: len(d['mi']) for k, d in D.items()}, root=info['root'])
        tris <= cap or fail.append('%s 面数 %d 超过 %d' % (n, tris, cap)); any(d['ngon'] for d in D.values()) and fail.append(n + ' 有没三角化的面')
        (len(info['root']) == 1 and max(abs(q) for q in info['root'][0][1]) < 1e-4) or fail.append(n + ' 根节点不对'); all(d['parent'] for d in D.values()) or fail.append(n + ' 有网格没挂在根下')
        if i != 1:
            names = sorted({m for d in D.values() for m in d['mats']}); r['materials'] = names; r['max_slots'] = max(len(d['mats']) for d in D.values()); set(names) <= set(M) or fail.append(n + ' 材质不在 materials.json 里: %s' % (set(names) - set(M))); r['max_slots'] <= 12 or fail.append('材质槽超过 12')
            for k, d in D.items():
                (d['uv'] is not None and np.isfinite(d['uv']).all()) or fail.append('%s/%s 没有 UV' % (n, k)); (d['col'] is not None and d.get('colname') == 'Col') or fail.append('%s/%s 没有顶点色 Col' % (n, k))
            c = np.concatenate([d['col'] for d in D.values() if d['col'] is not None]); r['color'] = dict(R=[round(float(q), 3) for q in (c[:, 0].min(), c[:, 0].mean(), c[:, 0].max())], G_max=round(float(c[:, 1].max()), 3), B=[round(float(q), 3) for q in (c[:, 2].min(), c[:, 2].max())], A_min=round(float(c[:, 3].min()), 3)); r['color']['A_min'] > .99 or fail.append(n + ' 顶点色 A 不是 1')
        if snap:
            worst = 0
            set(D) == set(snap[i]) or fail.append(n + ' 对象名对不上 %s' % (set(D) ^ set(snap[i])))
            for k, d in D.items():
                s = snap[i].get(k)
                if not s or d['P'] is None: continue
                q = d['P'].reshape(-1, 3); worst = max(worst, float(np.abs(q.min(0) - s['lo']).max()), float(np.abs(q.max(0) - s['hi']).max()), float(np.abs(np.array(d['origin']) - s['origin']).max())); len(d['mi']) == s['tris'] or fail.append('%s/%s 面数变了' % (n, k))
                ar = np.linalg.norm(np.cross(d['P'][:, 1] - d['P'][:, 0], d['P'][:, 2] - d['P'][:, 0]), axis=1).sum() / 2; abs(ar - s['area']) < max(.05, 2e-4 * s['area']) or fail.append('%s/%s 面积变了' % (n, k))
            r['max_coord_error_m'] = round(worst, 5); worst < .002 or fail.append(n + ' 坐标误差 %.4f' % worst)
    log('FBX 回导', {k: v['tris'] for k, v in rep['fbx'].items()})
    V = data['campus_sports']; mv = set(m['object'] for m in L['movers']); an = {k for k in V if k.startswith('A_')}; mv == an or fail.append('movers 和 A_* 对不上 %s' % (mv ^ an)); blocks = sorted(k for k in V if k.startswith('V_')); rep['blocks'] = blocks; len(blocks) == 9 or fail.append('分块数 %d' % len(blocks))
    W = np.concatenate([d['P'] for d in V.values()]); lo, hi = W.reshape(-1, 3).min(0), W.reshape(-1, 3).max(0); rep['bounds'] = [[round(float(q), 2) for q in v] for v in (lo, hi)]; (lo[:2].min() > -73.3 and hi[:2].max() < 73.3) or fail.append('超出街区边界 %s' % rep['bounds'])
    col = np.concatenate([d['P'] for d in data['campus_sports_col'].values()]); layout_checks(rep, L, tri_bvh(col), fail); log('布局和可达性', rep['layout']['reachable_m2'], '平方米')
    S = sorted(M); fm = np.concatenate([np.array([S.index(m) for m in d['mats']])[d['mi']] for d in V.values()]); ov = overlaps(W, fm); cut = S.index('M_cut'); leaf = [a for a in ov if a[2] == a[3] == cut]; ov = [a for a in ov if not a[2] == a[3] == cut]
    rep['overlap_faces'] = len(ov); rep['overlap_leaf_cards'] = len(leaf); rep['overlap_samples'] = [[S[a[2]], S[a[3]], [round(float(q), 2) for q in a[0]]] for a in sorted(ov, key=lambda a: -a[4])[:12]]; log('共面重叠', len(ov), '另有交叉的叶片', len(leaf)); len(ov) <= 12 or fail.append('共面重叠 %d 对' % len(ov))
    r = rep['see_through'] = see_through(W[~np.isin(fm, [S.index('M_glass'), cut])], L); log('反面', r['back_faces'], '漏缝', r['holes'], '共', r['rays'], '条射线'); r['back_faces'] <= r['rays'] * 2e-4 or fail.append('看得见反面 %d 处' % r['back_faces']); r['holes'] <= r['rays'] * 1e-4 or fail.append('漏缝 %d 处' % r['holes'])
    from PIL import Image
    tex = {}; t = os.path.join(GAME, 'tex')
    for f in sorted(os.listdir(t)):
        if f.endswith('.meta'): continue
        im = Image.open(os.path.join(t, f)); tex[f] = [*im.size, os.path.getsize(os.path.join(t, f))]; all(s & (s - 1) == 0 and s <= 2048 for s in im.size) or fail.append('贴图尺寸不对 ' + f)
    rep['textures'] = tex; tot = sum(v[2] for v in tex.values()); rep['texture_bytes'] = tot; tot <= 12 * 2 ** 20 or fail.append('贴图合计超过 12 MB'); used = {m['tex'] for m in M.values() if 'tex' in m}; used == set(tex) or fail.append('贴图和 materials.json 对不上 %s' % (used ^ set(tex)))
    b = os.path.join(HERE, 'campus_sports.blend'); rep['blend_bytes'] = os.path.getsize(b) if os.path.exists(b) else None; (rep['blend_bytes'] or 0) <= 20 * 2 ** 20 or fail.append('.blend 超过 20 MB')
    rep['sha256'] = {f: hashlib.sha256(open(os.path.join(GAME, f), 'rb').read()).hexdigest() for f in ['campus_sports.fbx', 'campus_sports_col.fbx', 'campus_sports_far.fbx', 'layout.json', 'materials.json'] + ['tex/' + f for f in tex]}
    rep['failed'] = fail; rep['passed'] = not fail
    for f in fail: log('没过：', f)
    old = os.path.join(HERE, 'report.json'); was = json.load(open(old, encoding='utf-8')) if os.path.exists(old) else {}
    if snap: rep['mesh_sha256'] = hashlib.sha256(json.dumps([{k: d[k]['sha'] for k in sorted(d)} for d in snap]).encode()).hexdigest()
    if was.get('sha256') == rep['sha256']: rep.update({k: was[k] for k in ('rebuild', 'mesh_sha256') if k in was and k not in rep})      # 产物没变，从零重跑的结论仍然有效
    json.dump(rep, open(old, 'w', encoding='utf-8'), ensure_ascii=False, indent=1); return not fail


if __name__ == '__main__':
    import bpy
    H = os.path.dirname(os.path.abspath(__file__)); bpy.ops.wm.read_factory_settings(use_empty=True)
    sys.exit(0 if run(H, os.path.normpath(os.path.join(H, '../../../game/Assets/SystemPrompt/Resources/World/campus_sports')), None) else 1)
