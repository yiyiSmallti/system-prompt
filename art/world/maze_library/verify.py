"""静默书库：验收。只读成品（FBX、json、贴图、.blend），不碰建模时的内存数据，结果写进 report.json。

    python verify.py            全部检查
    python verify.py --again    另外从零重跑一遍 build.py，核对产物逐字节一致
"""
import os
import sys
if os.environ.get('PYTHONHASHSEED') != '0': os.environ['PYTHONHASHSEED'] = '0'; os.execv(sys.executable, [sys.executable] + sys.argv)
import collections
import hashlib
import heapq
import json
import math
import multiprocessing as mp
import shutil
import subprocess
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE)); sys.dont_write_bytecode = True
KEY = 'maze_library'; OUT = HERE.parents[2] / 'game/Assets/SystemPrompt/Resources/World' / KEY; BLEND = HERE / f'{KEY}.blend'
import bpy
import numpy as np
from mathutils.bvhtree import BVHTree
import level as L
import nav

HALF = np.array([-1.0, -1.0, 1.0]); SPEED = 4.6; T0 = time.time(); checks, numbers = [], {}
def check(name, ok, value=None, limit=None): checks.append(dict(name=name, ok=bool(ok), **({'value': value} if value is not None else {}), **({'limit': limit} if limit is not None else {}))); print('  通过' if ok else '✗ 没过', name, '' if value is None else value, '' if limit is None else f'（要求 {limit}）', flush=True)
def say(s): print(f'[{time.time() - T0:5.1f}s] {s}', flush=True)
B = lambda p: (p[0], p[2], p[1])                                                          # Unity → Blender

# ==================================================================== 读成品
def arrays(ob, undo, M=None):
    me = ob.data; nv, nl, nf = len(me.vertices), len(me.loops), len(me.polygons); g = lambda c, k, n, t=np.float32: (lambda a: (c.foreach_get(k, a), a)[1])(np.empty(n, t)); M = np.array(ob.matrix_world) if M is None else M; v = g(me.vertices, 'co', nv * 3).reshape(-1, 3).astype(float) @ M[:3, :3].T + M[:3, 3]; d = dict(v=v * undo, sides=int(g(me.polygons, 'loop_total', nf, np.int32).max()) if nf else 0, o=M[:3, 3] * undo, parent=ob.parent.name if ob.parent else '')
    d['t'] = g(me.loops, 'vertex_index', nl, np.int32).reshape(-1, 3); d['slots'] = [m.name for m in me.materials]; d['m'] = g(me.polygons, 'material_index', nf, np.int32); n = g(me.corner_normals, 'vector', nl * 3).reshape(-1, 3).astype(float) @ M[:3, :3].T; d['n'] = (n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9) * undo).reshape(-1, 3, 3); d['uvs'] = [u.name for u in me.uv_layers]
    if me.uv_layers: d['uv'] = g(me.uv_layers[0].uv, 'vector', nl * 2).reshape(-1, 3, 2)
    d['cols'] = [(c.name, c.data_type, c.domain) for c in me.color_attributes]
    if me.color_attributes: d['c'] = g(me.color_attributes[0].data, 'color_srgb', nl * 4).reshape(-1, 3, 4)
    return d

def load_fbx(path):
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; sc.unit_settings.system = 'METRIC'; sc.unit_settings.scale_length = 1; bpy.ops.import_scene.fbx(filepath=str(path), use_custom_normals=True); bpy.context.view_layer.update(); E = [o for o in sc.objects if o.type == 'EMPTY']; return {o.name: arrays(o, HALF) for o in sc.objects if o.type == 'MESH'}, [(o.name, [round(v, 5) for v in o.matrix_world.translation]) for o in E]

def load_blend(path):
    bpy.ops.wm.open_mainfile(filepath=str(path)); bpy.context.view_layer.update(); return {o.name: arrays(o, np.ones(3), np.array(o.matrix_basis)) for o in bpy.data.objects if o.type == 'MESH'}                # 碰撞体在隐藏集合里，matrix_world 不会更新

def raw_fbx(path):
    """不经过 Blender 的导入器，直接解析文件：Unity 会拿到的坐标 = (-X, Y, Z)。"""
    from io_scene_fbx import parse_fbx
    tree, ver = parse_fbx.parse(str(path)); top = {e.id: e for e in tree.elems}; gs = {p.props[0].decode(): p.props[-1] for e in top[b'GlobalSettings'].elems if e.id == b'Properties70' for p in e.elems}; name = lambda e: e.props[1].decode().split('\x00')[0]; geo, mod = {}, {}
    for e in top[b'Objects'].elems:
        if e.id == b'Geometry': geo[e.props[0]] = np.array(next(q for q in e.elems if q.id == b'Vertices').props[0]).reshape(-1, 3)
        elif e.id == b'Model': P = {p.props[0].decode(): list(p.props[-3:]) for q in e.elems if q.id == b'Properties70' for p in q.elems if p.props[0].startswith(b'Lcl')}; mod[e.props[0]] = (name(e), P)
    out = {}
    for c in top[b'Connections'].elems:
        if c.props[1] in geo and c.props[2] in mod: n, P = mod[c.props[2]]; v = (geo[c.props[1]] + np.array(P.get('Lcl Translation', [0, 0, 0]))) * float(gs['UnitScaleFactor']) / 100; out[n] = (np.c_[-v[:, 0], v[:, 1], v[:, 2]], P)
    return out, gs, ver, {n: P for n, P in mod.values()}

def fbx_checks(tag, F, E, ref, path, mats):
    raw, gs, ver, mods = raw_fbx(path); check(f'{tag}：只有一个根 Empty，在原点', len(E) == 1 and max(map(abs, E[0][1])) < 1e-6 and all(d['parent'] == E[0][0] for d in F.values()), E[0][0])
    check(f'{tag}：物体齐全', set(F) == set(ref), len(F)); err = max(float(np.abs(F[n]['v'] - ref[n]['v']).max()) for n in F); check(f'{tag}：回导坐标误差', err < 1e-3, round(err * 1000, 4), '< 1 毫米')
    e2 = max(float(np.abs(raw[n][0] - ref[n]['v'][:, [0, 2, 1]]).max()) for n in F); check(f'{tag}：Unity 坐标 (x,y,z) = Blender (x,z,y) 误差', e2 < 1e-3, round(e2 * 1000, 4), '< 1 毫米')
    turn = [n for n, P in mods.items() if any(abs(v) > 1e-6 for v in P.get('Lcl Rotation', [0])) or any(abs(v - 1) > 1e-6 for v in P.get('Lcl Scaling', [1]))]; check(f'{tag}：变换已应用（旋转 0、缩放 1）', not turn, turn or None); check(f'{tag}：原点一致', max(float(np.abs(F[n]['o'] - ref[n]['o']).max()) for n in F) < 1e-3)
    check(f'{tag}：全是三角面、面数一致', all(d['sides'] == 3 and len(d['t']) == len(ref[n]['t']) for n, d in F.items()), sum(len(d['t']) for d in F.values()))
    if mats is None: return
    check(f'{tag}：材质名都在 materials.json', {s for d in F.values() for s in d['slots']} == set(mats), len(mats)); check(f'{tag}：每个网格材质槽', max(len(d['slots']) for d in F.values()) <= 12, max(len(d['slots']) for d in F.values()), '≤ 12'); same = lambda a, b: a['slots'] == b['slots'] and np.array_equal(a['m'], b['m']); check(f'{tag}：逐面材质一致', all(same(F[n], ref[n]) for n in F))
    check(f'{tag}：UV0 齐全、数值一致', all(d['uvs'] and np.isfinite(d['uv']).all() and np.abs(d['uv'] - ref[n]['uv']).max() < 1e-4 for n, d in F.items())); check(f'{tag}：顶点色 Col 是 byte color、数值一致', all(d['cols'] and d['cols'][0] == ('Col', 'BYTE_COLOR', 'CORNER') and np.abs(d['c'] - ref[n]['c']).max() < 1.5 / 255 for n, d in F.items()))
    c = np.concatenate([d['c'].reshape(-1, 4) for d in F.values()]); m = np.concatenate([np.repeat(np.array(d['slots'], object)[d['m']], 3) for d in F.values()]); sway = {k: int((c[m == k, 1] > .02).sum()) for k in sorted(set(m))}; check(f'{tag}：A 全为 1，G 只出现在植物布料上', c[:, 3].min() > .999 and {k for k, v in sway.items() if v} <= {'M_Foliage', 'M_Trim'}, {k: v for k, v in sway.items() if v}); numbers['ao'] = dict(min=round(float(c[:, 0].min()), 2), mean=round(float(c[:, 0].mean()), 2))
    flip = 0                                                                              # 贴图方向：带字的面（书脊、招牌、卡片、信格、便签、信封）不能是镜像
    for d in F.values():
        s, u = np.array(d['slots'], object)[d['m']], d['uv']; q = u.mean(1); a, b = u[:, 1] - u[:, 0], u[:, 2] - u[:, 0]; page = (s == 'M_Glow') & ((q[:, 0] < .5) & (q[:, 1] > .6875) | (q[:, 0] > .1875) & (q[:, 0] < .375) & (q[:, 1] > .5) & (q[:, 1] < .6875)); flip += int((((a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0]) < -1e-9) & (np.isin(s, ('M_Books', 'M_Sign', 'M_Cards', 'M_Mail')) | page)).sum())
    check(f'{tag}：带字的面没有镜像字', flip == 0, flip)
    bad = 0; tot = 0
    for d in F.values(): p = d['v'][d['t']]; fn = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]); bad += int(((fn[:, None] * d['n']).sum(2).min(1) < 0).sum()); tot += len(fn)
    check(f'{tag}：法线与面朝向一致', bad / tot < .004, round(bad / tot, 5), '< 0.4% 的面')

# ==================================================================== 视线
_e = None
def _sight(seed):
    """从能走到的地方和身后的跟拍相机打光线：看到单面的反面、地面以下漏天、两层面重合，各记一笔。"""
    T, S, C, P, gate = _e; rg = np.random.default_rng(seed); back, leak, over = [], [], []; n = 0; down = 0
    while n < 60000:
        e = P[rg.integers(len(P))]; o = np.array([e[0], e[1], e[2] + rg.uniform(.9, 2.2)])
        if gate.find_nearest(o.tolist(), .5)[0] is not None: continue
        if rg.random() < .6:
            a, b = rg.uniform(0, 2 * math.pi), rg.uniform(-.10, .60); u = np.array([math.cos(a) * math.cos(b), math.sin(a) * math.cos(b), math.sin(b)]); h = C.ray_cast(o.tolist(), u.tolist(), 7.0); q = (h[3] - .25) if h[0] is not None else 7.0
            while q > .1 and C.find_nearest((o + u * q).tolist(), .25)[0] is not None: q -= .15
            o = o + u * max(0, q)
        for _ in range(40):
            a, b = rg.uniform(0, 2 * math.pi), math.asin(rg.uniform(-.85, .85)); d = np.array((math.cos(a) * math.cos(b), math.sin(a) * math.cos(b), math.sin(b))); dl = d.tolist(); n += 1; down += b < 0; q, nn, i, dist = S.ray_cast(o.tolist(), dl, 260)
            if q is None:
                if b < 0 and T.ray_cast(o.tolist(), dl, 260)[0] is None: leak.append((*o, *d))
                continue
            cs = -nn.dot(dl)
            if cs < -.02:                                                                 # 反面：0.4 米内有正面接住就不算
                x = np.array(q); f = 0.0; ok = False
                while f < 40:
                    q2, n2, _, d2 = S.ray_cast((x + d * .002).tolist(), dl, 40 - f)
                    if q2 is None: break
                    f += d2 + .002; x = np.array(q2)
                    if n2.dot(dl) < 0: ok = True; break
                if not ok or f > .4: back.append((*q, *o))
                if not ok and b < 0: leak.append((*o, *d))
            elif cs > .05:
                p = np.array(q); q2, n2, i2, d2 = S.ray_cast((p + d * 2e-6).tolist(), dl, .0006 / cs)
                if q2 is not None and i2 != i and n2.dot(nn) > .995 and np.abs(np.array(q2) - p).max() < .0006 / cs: over.append((*p, *o))
    return back, leak, over, n, down

def sight(F, col, G, reach, mats):
    global _e
    two = {k for k, m in mats.items() if m['kind'] in ('cutout', 'glass')}; tri = [d['v'][d['t']] for d in F.values()]; mt = np.concatenate([np.array(d['slots'], object)[d['m']] for d in F.values()]); X = np.concatenate(tri); tree = lambda x: BVHTree.FromPolygons(x.reshape(-1, 3).tolist(), np.arange(len(x) * 3).reshape(-1, 3).tolist(), all_triangles=True); solid = ~np.isin(mt, list(two)); gates = np.concatenate([d['v'][d['t']] for n, d in col.items() if n != 'C_static'])
    _e = (tree(X), tree(X[solid]), nav.bvh(np.concatenate([d['v'][d['t']] for d in col.values()])), np.c_[G.xy[reach], G.z[reach]], tree(gates))
    with mp.get_context('fork').Pool(4) as pool: R = pool.map(_sight, range(16), chunksize=1)
    n = sum(r[3] for r in R); dn = sum(r[4] for r in R); bk, lk, ov = ([x for r in R for x in r[k]] for k in range(3)); per = lambda a, b: round(len(a) / b * 1e4, 2); check('视线：看到反面', per(bk, n) < 30, per(bk, n), '< 30 / 万条视线'); check('视线：地面和墙根漏天', per(lk, dn) < 5, per(lk, dn), '< 5 / 万条朝下视线'); check('视线：两层面重合（会闪）', per(ov, n) < 1.5, per(ov, n), '< 1.5 / 万条视线'); numbers['sight_rays'] = n; _e = None

# ==================================================================== 关卡：只凭 layout.json 重新证明一遍
class Maze:
    def __init__(s, lay, N):
        s.lay = lay; s.P = [B(p) for p in lay['walk']['nodes']]; s.gate = {}; s.n = len(s.P); ge = {tuple(sorted(g['edge'])): g['id'] for g in lay['gates']}; s.adj = [[] for _ in s.P]
        for i, j, wd in lay['walk']['edges']: d = math.dist(s.P[i], s.P[j]); g = ge.get((min(i, j), max(i, j))); s.adj[i].append((j, d, g, wd)); s.adj[j].append((i, d, g, wd))
        s.gates = {g['id'] for g in lay['gates']}; obj = {o: g['id'] for g in lay['gates'] for o in g['objects']}; at = lambda p: next(i for _, i in sorted((math.dist(q, p), i) for i, q in enumerate(s.P)) if N.walk(s.P[i], p)[0] or math.dist(s.P[i], p) < .5)
        s.start = at(B(lay['spawns'][0]['pos'])); s.goal = at(B(lay['boss']['pos'])); s.note = {e['id']: at(B(e['pos'])) for e in lay['notes']}; s.chest = {e['id']: at(B(e['pos'])) for e in lay['chests']}; s.sw = {e['id']: dict(at=at(B(e['pos'])), opens={obj[o] for o in e['opens'] if o in obj}, clues=[c for c in e.get('clues', [])]) for e in lay['switches']}
    def dist(s, src, op, wide=0.0):
        D = {src: 0.0}; pv = {}; h = [(0.0, src)]
        while h:
            d, a = heapq.heappop(h)
            if d > D[a]: continue
            for b, w, g, wd in s.adj[a]:
                if (g and g not in op) or wd < wide: continue
                if d + w < D.get(b, 1e18): D[b] = d + w; pv[b] = a; heapq.heappush(h, (d + w, b))
        return D, pv
    def states(s):
        """所有走得出来的「已开闸门」组合；线索没看齐不算能解终端。"""
        seen = {}; st = [frozenset()]
        while st:
            op = st.pop()
            if op in seen: continue
            R = set(s.dist(s.start, op)[0]); nxt = [op | v['opens'] for v in s.sw.values() if not v['opens'] <= op and v['at'] in R and all(s.note[c] in R for c in v['clues'])]; seen[op] = (R, nxt); st += [frozenset(x) for x in nxt]
        return seen
    def tour(s, wide=4.5):
        """看齐线索、开完必经机关再到头目厅的最短一趟（近路、窄旋梯不算）。返回 (米, 经过的节点)。"""
        need = [k for k, v in s.sw.items() if not any(g['kind'] == 'short' and g['id'] in v['opens'] for g in s.lay['gates'])]; poi = [('n', c) for k in need for c in s.sw[k]['clues']] + [('s', k) for k in need]; at = [s.note[k] if t == 'n' else s.sw[k]['at'] for t, k in poi]; ix = {p: i for i, p in enumerate(poi)}; req = [[ix['n', c] for c in s.sw[k]['clues']] if t == 's' else [] for t, k in poi]; memo = {}
        def D(src, mask):
            op = frozenset(g for i, (t, k) in enumerate(poi) if t == 's' and mask >> i & 1 for g in s.sw[k]['opens']); key = (src, op)
            if key not in memo: memo[key] = s.dist(src, op, wide)
            return memo[key]
        full = (1 << len(poi)) - 1; best = {(s.start, 0): 0.0}; pre = {}; h = [(0.0, s.start, 0)]
        while h:
            d, a, m = heapq.heappop(h)
            if d > best[a, m]: continue
            if a == s.goal and m == full: break
            dd = D(a, m)[0]
            for i in range(len(poi)):
                if m >> i & 1 or at[i] not in dd or any(not m >> r & 1 for r in req[i]): continue
                k = (at[i], m | 1 << i)
                if d + dd[at[i]] < best.get(k, 1e18): best[k] = d + dd[at[i]]; pre[k] = (a, m); heapq.heappush(h, (best[k], *k))
            if m == full and s.goal in dd and d + dd[s.goal] < best.get((s.goal, m), 1e18): k = (s.goal, m); best[k] = d + dd[s.goal]; pre[k] = (a, m); heapq.heappush(h, (best[k], *k))
        else: return None, []
        k = (s.goal, full); legs = [k]
        while k in pre: k = pre[k]; legs.append(k)
        path = [s.start]
        for (a, m), (b, _) in zip(legs[::-1], legs[::-1][1:]):
            pv = D(a, m)[1]; q = [b]
            while q[-1] != a: q.append(pv[q[-1]])
            path += q[::-1][1:]
        return best[s.goal, full], path

def moved(d, mv):
    """活动件打开以后的碰撞体。"""
    x = d['v'][d['t']].reshape(-1, 3); ax = np.array(B(mv['axis']), float)
    if mv['kind'] == 'slide': return x + ax * mv['amount']
    a = -math.radians(mv['amount']) * (1 if ax[2] > 0 else -1); R = np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]]); return (x - d['o']) @ R.T + d['o']                # Unity 绕 +y 正角 = 俯视顺时针

def level_checks(lay, col, F):
    st = col['C_static']; tri = st['v'][st['t']]; N = nav.Nav(tri); M = Maze(lay, N); G = nav.Grid(tri); lab = G.labels(); home = G.near(B(lay['spawns'][0]['pos']))[0]; reach = lab == lab[home]; say(f'可走格子 {int(reach.sum())}')
    # 点位
    bad = []
    def on(tag, p, r=.40, tol=.06):
        x, y, z = B(p); f = N.floor(x, y, z)
        if f is None or abs(f - z) > tol: bad.append((tag, '不在地面', None if f is None else round(f - z, 3)))
        elif not N.clear(x, y, z, r): bad.append((tag, '在碰撞体里'))
        elif not (len(i := G.near((x, y, z), .6)) and reach[i].any()): bad.append((tag, '走不到'))
    for k in ('spawns', 'doors', 'beacons', 'chests', 'switches', 'notes'): [on(e['id'], e['pos']) for e in lay[k]]
    [on(f'路点{i}', p) for i, p in enumerate(lay['walk']['nodes'])]; on('boss', lay['boss']['pos'])
    for e in lay['spots']:
        if e['kind'] != 'sit': on(e['id'], e['pos']); continue
        x, y, z = B(e['pos']); f = N.floor(x, y, z, .2, 1.2); i = G.near((x, y, (f if f is not None else z - .5)), 1.6, 1.0)
        if not (len(i) and reach[i].any()): bad.append((e['id'], '座位旁没有站位'))
    n = sum(len(lay[k]) for k in ('spawns', 'doors', 'beacons', 'chests', 'switches', 'notes', 'spots')) + M.n + 1; check('点位都在地面上、不在碰撞体里、0.4 米半径走得到', not bad, bad[:12] or n)
    fall = G.falls(reach); check('可达区域四周封得住，没有会掉下去的边', not fall, fall[:5] or 0)
    wrong = [(i, j) for i, j, _ in lay['walk']['edges'] if not N.walk(M.P[i], M.P[j])[0]]; check('每条路段都能直线走通', not wrong, wrong[:8] or len(lay['walk']['edges'])); allg = frozenset(M.gates); D, pv = M.dist(M.start, allg); check('路网连通', len(D) == M.n, M.n)
    # 机关
    S = M.states(); done = [op for op, (R, nx) in S.items() if not nx]; check('怎么走都不会卡死：每个停得下来的状态都是闸门全开、头目厅可达', all(op == allg and M.goal in S[op][0] for op in done), f'{len(S)} 个状态'); trap = sum(1 for op, (R, _) in S.items() for a in R if M.start not in M.dist(a, op)[0]) if len(S) < 80 else -1; check('没有走进去出不来的地方', trap == 0, trap); pz = L.puzzle_check(); check('目录卡谜题：三条线索合起来唯一，少一条都定不下来', all(v['ok'] for v in pz.values()), {k: v['solutions'] for k, v in pz.items()})
    base = S[frozenset()][0]; sh = [g['id'] for g in lay['gates'] if g['kind'] == 'short']; inner = [k for k, v in M.sw.items() if v['opens'] & set(sh)]; check('近路都从里侧开：开局够不着它们的机关', len(sh) >= 3 and not any(M.sw[k]['at'] in base for k in inner), sh, '≥ 3 条')
    mv = {m['object']: m for m in lay['movers']}; cl = {}; blk = {}
    for g in lay['gates']: q = [(col[mv[o]['collider']], mv[o]) for o in g['objects'] if mv[o].get('collider')]; cl[g['id']] = np.logical_or.reduce([G.blocked_by(d['v'][d['t']]) for d, _ in q]); blk[g['id']] = np.logical_or.reduce([G.blocked_by(moved(d, m)) for d, m in q])
    diff = []; node = [G.near(p, .6) for p in M.P]; jobs = list(S)
    out = [_flood(G, [cl[g] if g not in op else blk[g] for g in sorted(M.gates)], home, node) for op in jobs]
    for op, got in zip(jobs, out): want = S[op][0]; diff += [(sorted(op), i) for i in range(M.n) if (i in want) != got[i]]
    check('碰撞体和路网对得上：每个状态下关着的闸门真的挡住、开了真的能过', not diff, diff[:4] or f'{len(jobs)} 个状态 × {M.n} 个路点')
    # 尺度
    m, path = M.tour(); check('主路线时长（跑步 4.6 米/秒）', m and 6 <= m / SPEED / 60 <= 8, round(m / SPEED / 60, 2), '6–8 分钟'); wd = {(min(i, j), max(i, j)): w for i, j, w in lay['walk']['edges']}; mw = min(wd[min(a, b), max(a, b)] for a, b in zip(path, path[1:]) if a != b); check('主路线最窄处净宽', mw >= 5, mw, '≥ 5 米'); check('近路全开后入口到头目厅', D[M.goal] / SPEED <= 90, round(D[M.goal] / SPEED, 1), '≤ 90 秒')
    s = L.stats(); dead = [i for i in range(M.n) if len({b for b, *_ in M.adj[i]}) == 1]; prize = set(M.note.values()) | set(M.chest.values()); check('回环', s['loops'] >= 3, s['loops'], '≥ 3'); check('死路', len(dead) >= 6, len(dead), '≥ 6'); numbers['dead_ends_with_prize'] = sum(1 for i in dead if i in prize or any(math.dist(M.P[i], M.P[j]) < 7.5 for j in prize)); allv = np.concatenate([d['v'] for d in F.values()]); lo, hi = allv.min(0), allv.max(0); check('占地', max(hi[0] - lo[0], hi[1] - lo[1]) <= 140, [round(float(hi[0] - lo[0]), 1), round(float(hi[1] - lo[1]), 1)], '≤ 140×140 米'); z = [p[1] for p in lay['walk']['nodes']]; numbers.update(main_m=round(m, 1), main_nodes=path, quick_m=round(D[M.goal], 1), reach_cells=int(reach.sum()), levels=[round(min(z), 1), round(max(z), 1)], height=[round(float(lo[2]), 1), round(float(hi[2]), 1)])
    grade = max(abs(M.P[i][2] - M.P[j][2]) / max(.01, math.dist(M.P[i][:2], M.P[j][:2])) for i, j, w in lay['walk']['edges'] if w > 4); check('主通路最陡的坡', math.degrees(math.atan(grade)) <= 35, round(math.degrees(math.atan(grade)), 1), '≤ 35°'); return G, reach

def _flood(G, masks, home, node):
    lab = G.labels(np.logical_or.reduce(masks)); return [bool(len(i) and (lab[i] == lab[home]).any()) for i in node]

def schema(lay, F, col):
    ask = dict(spawns='id pos yaw', doors='id name pos yaw width', spots='id kind name pos yaw', lamps='pos color range kind', sounds='kind pos radius', movers='object kind axis amount seconds on', areas='name center size', beacons='id pos', chests='id pos yaw tier', enemies='id zone route', switches='id kind pos yaw opens', notes='id pos yaw text'); miss = [(k, i, q) for k, f in ask.items() for i, e in enumerate(lay[k]) for q in f.split() if q not in e]; check('layout 字段齐全', not miss and lay['key'] == KEY and lay['version'] == 1 and all(k in lay for k in ('stands', 'props', 'walk', 'boss')), miss[:5] or None); ids = [e['id'] for k in ask for e in lay[k] if 'id' in e]; check('id 不重复', len(ids) == len(set(ids)), len(ids))
    A = {n for n in F if n.startswith('A_')}; mv = {m['object'] for m in lay['movers']}; cl = {m['collider'] for m in lay['movers'] if m.get('collider')}; op = {o for e in lay['switches'] for o in e['opens']}; check('活动件：A_ 物体、movers、opens、C_ 碰撞体互相对得上', mv == A and op <= A and cl == set(col) - {'C_static'} and all(c == 'C_' + o[2:] for m in lay['movers'] if (c := m.get('collider')) for o in [m['object']]), len(A)); check('命名：V_列_行 / A_ / C_', all(n[:2] in ('V_', 'A_') for n in F) and all(n[:2] == 'C_' for n in col) and 'C_static' in col)
    z = collections.Counter(1 if b['pos'][1] < 1 and b['pos'][0] < 17.5 else 2 if b['pos'][1] < 7 else 3 for b in lay['beacons']); check('信标每区 1–2 座', all(1 <= z[k] <= 2 for k in (1, 2, 3)), dict(z)); check('宝箱', 10 <= len(lay['chests']) <= 14 and {c['tier'] for c in lay['chests']} == {1, 2, 3}, len(lay['chests']), '10–14 个，1–3 档'); check('巡逻', 14 <= len(lay['enemies']) <= 20 and {e['zone'] for e in lay['enemies']} == {1, 2, 3}, len(lay['enemies']), '14–20 条'); adj = {frozenset(e[:2]) for e in lay['walk']['edges']}; check('巡逻路线逐段相连', all(frozenset(p) in adj for e in lay['enemies'] for p in zip(e['route'], e['route'][1:]))); check('字条', 8 <= len(lay['notes']) <= 12 and max(len(n['text'].replace('\n', '')) for n in lay['notes']) <= 60, [len(lay['notes']), max(len(n['text']) for n in lay['notes'])], '8–12 张，每张 ≤ 60 字'); check('机关种类', len({s['kind'] for s in lay['switches']}) >= 2, sorted({s['kind'] for s in lay['switches']}), '≥ 2'); check('头目厅直径', 2 * L.R_BOSS >= 26, 2 * L.R_BOSS, '≥ 26 米')

def files(mats):
    from PIL import Image
    T = {p.name: Image.open(p).size for p in sorted((OUT / 'tex').glob('*.png'))}; tot = sum(p.stat().st_size for p in (OUT / 'tex').glob('*.png')) / 1e6; check('贴图边长是 2 的幂且 ≤ 2048', all(a & (a - 1) == 0 and a <= 2048 for s in T.values() for a in s), {k: list(v) for k, v in T.items()}); check('贴图合计', tot <= 12, round(tot, 2), '≤ 12 MB'); check('材质引用的贴图都在、没有多余的', {m['tex'] for m in mats.values() if m['tex']} == set(T)); hx = lambda c: len(c) == 7 and c[0] == '#'; check('materials.json 字段合规', all(m['kind'] in ('opaque', 'ground', 'cutout', 'glass', 'window', 'sign', 'lamp', 'water') and hx(m['color']) and hx(m['shade']) and 0 <= m['night'] <= 3 and (m['kind'] != 'glass' or 'alpha' in m) for m in mats.values())); check('.blend 大小', BLEND.stat().st_size <= 20e6, round(BLEND.stat().st_size / 1e6, 1), '≤ 20 MB'); extra = [str(p) for p in OUT.rglob('*') if p.is_file() and p.suffix not in ('.fbx', '.json', '.png', '.meta')]; check('产物目录里没有多余文件', not extra, extra or None); numbers['bytes'] = {p.relative_to(OUT).as_posix(): p.stat().st_size for p in sorted(OUT.rglob('*')) if p.is_file() and p.suffix != '.meta'}

sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
def digest(D): h = hashlib.sha256(); [h.update(k.encode() + np.round(D[k][q] * 1e4).astype(np.int64).tobytes()) for k in sorted(D) for q in ('v', 't', 'uv', 'c') if q in D[k]]; return h.hexdigest()

def main():
    lay = json.loads((OUT / 'layout.json').read_text(encoding='utf-8')); mats = json.loads((OUT / 'materials.json').read_text(encoding='utf-8')); tmp = Path(tempfile.mkdtemp(prefix='maze_library_')) if '--again' in sys.argv else None
    again = subprocess.Popen([sys.executable, str(HERE / 'build.py'), '--products', '--out', str(tmp)], stdout=subprocess.DEVNULL, stderr=subprocess.PIPE) if tmp else None
    ref = load_blend(BLEND); F, E = load_fbx(OUT / f'{KEY}.fbx'); col, Ec = load_fbx(OUT / f'{KEY}_col.fbx'); say('读完成品'); art = {n: ref[n] for n in ref if n[:2] in ('V_', 'A_')}; bump = {n: ref[n] for n in ref if n[:2] == 'C_'}
    fbx_checks('FBX', F, E, art, OUT / f'{KEY}.fbx', mats); fbx_checks('碰撞 FBX', col, Ec, bump, OUT / f'{KEY}_col.fbx', None); tris = sum(len(d['t']) for d in F.values()); ct = sum(len(d['t']) for d in col.values()); check('三角面', tris <= 350000, tris, '≤ 350000'); check('碰撞面', ct <= 8000, ct, '≤ 8000'); numbers['chunks'] = {n: dict(tris=len(d['t']), slots=len(d['slots'])) for n, d in sorted(F.items()) if n[:2] == 'V_'}; schema(lay, F, col); files(mats); say('文件和字段'); G, reach = level_checks(lay, col, F); say('关卡'); sight(F, col, G, reach, mats); say('视线')
    if again:
        err = again.communicate()[1]; check('从零重跑 build.py 成功', again.returncode == 0, None if again.returncode == 0 else err.decode()[-300:])
        if again.returncode == 0: names = sorted(p.relative_to(OUT).as_posix() for p in OUT.rglob('*') if p.is_file() and p.suffix != '.meta'); off = [n for n in names if not (tmp / n).exists() or sha(OUT / n) != sha(tmp / n)]; check('两次重跑：FBX、json、贴图逐字节一致', not off, off or len(names)); check('两次重跑：.blend 网格内容一致', digest(load_blend(tmp / f'{KEY}.blend')) == digest(ref))
        shutil.rmtree(tmp, ignore_errors=True); say('重跑核对')
    fail = [c['name'] for c in checks if not c['ok']]; rep = dict(key=KEY, passed=not fail, failed=fail, seconds=round(time.time() - T0, 1), checks=checks, numbers=numbers, sha256={p.relative_to(OUT).as_posix(): sha(p) for p in sorted(OUT.rglob('*')) if p.is_file() and p.suffix != '.meta'}); J = lambda v: json.dumps(v, ensure_ascii=False); (HERE / 'report.json').write_text('{\n' + ',\n'.join(f' {J(k)}: ' + ('[\n  ' + ',\n  '.join(map(J, v)) + '\n ]' if k == 'checks' else '{\n  ' + ',\n  '.join(f'{J(a)}: {J(b)}' for a, b in v.items()) + '\n }' if isinstance(v, dict) else J(v)) for k, v in rep.items()) + '\n}\n', encoding='utf-8'); say(f'{len(checks)} 项，没过 {len(fail)} 项 {fail}'); return 1 if fail else 0

if __name__ == '__main__': sys.exit(main())
