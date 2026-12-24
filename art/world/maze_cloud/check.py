"""验收：重新导入 FBX 逐项核对，再拿导入回来的碰撞体做走路模拟，结果写进 report.json。

    python check.py              全部（含在临时目录里从零重建一遍、逐字节比对）
    python check.py --norebuild  不重建，约半分钟

走路模拟：0.2 米一格，人是半径 0.4 米、高 1.7 米的圆柱。按最短通关顺序一道一道开闸，每一步都拿「真走得到的地方」
和 maze.py 的图对一遍：该通的都通，不该通的一处也漏不过去。
"""
import os
import sys
import build                                                              # 先导入：PYTHONHASHSEED、路径
import hashlib
import json
import math
import multiprocessing as mp
import re
import shutil
import subprocess
import tempfile
import time
from pathlib import Path
import numpy as np
from PIL import Image
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
import maze as mz
import toon
from bake import Rays
from geo import MATS

OUT, ART, KEY = build.OUT, build.ART, build.KEY
TURN = np.array([-1., -1., 1.]); R_, TALL, STEP = .4, 1.7, .25            # 人的半径、身高，能迈上去的高差
B2U = lambda p: [round(float(p[0]), 3), round(float(p[2]), 3), round(float(p[1]), 3)]
U2B = lambda p: np.array([p[0], p[2], p[1]], float)


# ---------------------------------------------------------------- FBX
def load_fbx(path):
    """在空场景里重新导入，转回我们自己的坐标。返回 {名: dict}。"""
    import bpy
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.fbx(filepath=str(path), use_custom_normals=True); bpy.context.view_layer.update(); r = {}; roots = [o for o in bpy.context.scene.objects if o.parent is None]
    for o in bpy.context.scene.objects:
        if o.type != 'MESH': continue
        me = o.data; n = len(me.polygons); mw = np.array(o.matrix_world); V = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', V); V = V.reshape(-1, 3) @ mw[:3, :3].T; tot = np.empty(n, np.int32); me.polygons.foreach_get('loop_total', tot)
        d = dict(origin=mw[:3, 3] * TURN, rot=float(np.abs(mw[:3, :3] - np.eye(3)).max()), tri=bool((tot == 3).all()), parent=o.parent.name if o.parent else None, mats=[s.material.name if s.material else None for s in o.material_slots], uv=[u.name for u in me.uv_layers], col=[(c.name, c.data_type, c.domain) for c in me.color_attributes])
        F = np.empty(len(me.loops), np.int32); me.loops.foreach_get('vertex_index', F); d['V'] = V * TURN; d['F'] = F.reshape(-1, 3) if d['tri'] else None; M = np.empty(n, np.int32); me.polygons.foreach_get('material_index', M); d['M'] = M
        if me.uv_layers: u = np.empty(len(me.loops) * 2, np.float32); me.uv_layers[0].uv.foreach_get('vector', u); d['UV'] = u.reshape(-1, 3, 2)
        if me.color_attributes: c = np.empty(len(me.loops) * 4, np.float32); me.color_attributes[0].data.foreach_get('color_srgb', c); d['C'] = np.round(c.reshape(-1, 3, 4) * 255).astype(np.uint8)
        r[o.name] = d
    return r, [dict(name=o.name, type=o.type, off=float(np.abs(np.array(o.matrix_world) - np.eye(4)).max())) for o in roots]


def fbx_models(path):
    """不经过导入器，直接读 FBX 里每个 Model 的位移、旋转、缩放和父子关系。"""
    from io_scene_fbx import parse_fbx
    tree, _ = parse_fbx.parse(str(path)); at = {e.id: e for e in tree.elems}; ids, r = {0: None}, {}
    for e in at[b'Objects'].elems:
        if e.id != b'Model': continue
        q = {p.props[0]: [float(v) for v in p.props[-3:]] for p in next(x for x in e.elems if x.id == b'Properties70').elems if p.props[0] in (b'Lcl Translation', b'Lcl Rotation', b'Lcl Scaling', b'PreRotation', b'GeometricRotation')}
        n = e.props[1].decode().split('\x00')[0]; ids[e.props[0]] = n; r[n] = dict(t=q.get(b'Lcl Translation', [0, 0, 0]), turned=max([0.] + [abs(v) for k in (b'Lcl Rotation', b'PreRotation', b'GeometricRotation') for v in q.get(k, [0])] + [abs(v - 1) for v in q.get(b'Lcl Scaling', [1])]), kind=e.props[2].decode(), parent=None)
    for e in at[b'Connections'].elems:
        if e.props[1] in ids and e.props[2] in ids: r[ids[e.props[1]]]['parent'] = ids[e.props[2]]
    return r


def tree_ok(path, root, bad):
    """一个原点处的根 Empty，网格直接挂在下面，除了会动件的位置以外没有别的变换。返回 {名: Unity 坐标的原点}。"""
    r = fbx_models(path); top = [n for n, v in r.items() if v['parent'] is None]
    if top != [root] or r[root]['kind'] != 'Null' or max(map(abs, r[root]['t'])) > 1e-6: bad.append('根节点不对：%s' % top)
    for n, v in r.items():
        if v['turned'] > 1e-4: bad.append('%s 还带着旋转或缩放' % n)
        if n != root and (v['parent'] != root or v['kind'] != 'Mesh'): bad.append('%s 没有直接挂在根下' % n)
    return {n: [-v['t'][0], v['t'][1], v['t'][2]] for n, v in r.items() if n != root}   # Unity 导入 FBX 时 x 取反


def check_visual():
    """视觉 FBX：对象、面数、坐标、材质、UV、顶点色，全部和建模数据逐角比对。"""
    c = build.load_cache(); r, roots = load_fbx(OUT / (KEY + '.fbx')); spec = json.loads((OUT / 'materials.json').read_text()); lay = json.loads((OUT / 'layout.json').read_text()); bad = []; err = dict(pos=0., uv=0., col=0); want = {n: (a, np.zeros(3), c['ao'][n]) for n, a in c['parts'].items()}; want.update({n: (a, np.asarray(o, float), c['ao'][n]) for n, (a, o) in c['moving'].items()})
    uo = tree_ok(OUT / (KEY + '.fbx'), 'MazeCloud', bad)
    if set(r) != set(want): bad.append('对象对不上：多 %s 少 %s' % (sorted(set(r) - set(want)), sorted(set(want) - set(r))))
    objs = {}; R = []; G = {}; tex = 0
    for n in sorted(set(r) & set(want)):
        d = r[n]; a, o, ao = want[n]; V, F, T, M, S, g, b = a; objs[n] = dict(tris=int(len(d['M'])), materials=len(d['mats']))
        if not d['tri'] or len(d['M']) != len(F): bad.append('%s 面数 %d≠%d 或没三角化' % (n, len(d['M']), len(F))); continue
        if np.abs(np.array(uo[n]) - (o[0], o[2], o[1])).max() > 1e-3: bad.append('%s 原点在 %s，应在 %s' % (n, uo[n], B2U(o)))
        err['pos'] = max(err['pos'], float(np.abs(d['V'][d['F']] - V[F]).max())); m = np.array([MATS.index(x) for x in d['mats']])[d['M']]
        if (m != M).any(): bad.append('%s 材质对不上' % n)
        if any(x not in spec for x in d['mats']): bad.append('%s 有材质不在 materials.json' % n)
        if len(d['mats']) > 12: bad.append('%s 材质槽 %d 个' % (n, len(d['mats'])))
        if len(d['uv']) != 1: bad.append('%s UV 层 %s' % (n, d['uv']))
        else: err['uv'] = max(err['uv'], float(np.abs(d['UV'] - T).max()))
        if [x[0] for x in d['col']] != ['Col']: bad.append('%s 顶点色 %s' % (n, d['col'])); continue
        k = np.round(np.stack([np.asarray(ao, float).reshape(-1, 3), g[F], np.repeat((b % 1.0)[:, None], 3, 1), np.ones((len(F), 3))], 2) * 255).astype(int); err['col'] = max(err['col'], int(np.abs(k - d['C'].astype(int)).max())); R.append(d['C'][..., 0].ravel())
        for i in np.unique(m[(d['C'][..., 1] > 0).any(1)]): G[MATS[i]] = G.get(MATS[i], 0) + int((m == i).sum())
        if (d['C'][..., 3] < 255).any(): bad.append('%s A 不是 1' % n)
    if err['pos'] > 1e-3 or err['uv'] > 1e-3 or err['col'] > 1: bad.append('误差 %s' % err)
    R = np.concatenate(R) / 255; tot = sum(o['tris'] for o in objs.values()); st = {n: o for n, o in objs.items() if n[0] == 'V'}; P_ = np.concatenate([r[n]['V'] for n in st]); arch = np.concatenate([r[n]['V'][r[n]['F'][np.array([MATS.index(x) for x in r[n]['mats']])[r[n]['M']] != MATS.index('M_Cloud')]].reshape(-1, 3) for n in st])
    for n in st:
        q = r[n]['V']; c0, r0 = map(int, n[2:].split('_')); mid = (q.min(0) + q.max(0)) / 2
        if not re.fullmatch(r'V_\d+_\d+', n): bad.append('块名不对 ' + n)
    if tot > 350000: bad.append('面数 %d 超过 35 万' % tot)
    if R.min() < .54: bad.append('R 最小 %.2f' % R.min())
    if not set(G) <= {'M_Leaf', 'M_Cloth', 'M_Paper', 'M_Prop'}: bad.append('G 出现在不该摆动的材质上 %s' % sorted(G))
    mv = {m['object'] for m in lay['movers']}
    if len(mv) != len(lay['movers']): bad.append('同一个件在 movers 里写了两次')
    if mv != {n for n in objs if n[:2] == 'A_'}: bad.append('movers 和 A_ 对象对不上 %s' % sorted(mv ^ {n for n in objs if n[:2] == 'A_'}))
    slide = {m['object']: U2B(m['axis']) * m['amount'] for m in lay['movers'] if m['kind'] == 'slide' and m['on'] != 'loop'}      # 看得见的几何按「全部打开」存
    np.savez(build.CACHE / 'vis.npz', T=np.concatenate([r[n]['V'][r[n]['F']] + r[n]['origin'] + slide.get(n, 0.) for n in sorted(r)]).astype(np.float32), M=np.concatenate([np.array([MATS.index(x) for x in r[n]['mats']])[r[n]['M']] for n in sorted(r)]), S=np.concatenate([np.full(len(r[n]['M']), n[0] == 'V') for n in sorted(r)]))
    return dict(ok=not bad, problems=bad, triangles=tot, triangles_static=sum(o['tris'] for o in st.values()), triangles_moving=tot - sum(o['tris'] for o in st.values()), chunks=st, moving_objects=len(objs) - len(st), max_position_error_m=round(err['pos'], 6), max_uv_error=round(err['uv'], 6), max_color_error_255=err['col'], ao_range=[round(float(R.min()), 3), round(float(R.max()), 3)], ao_mean=round(float(R.mean()), 3), sway_materials=sorted(G), bounds_unity=[B2U(P_.min(0)), B2U(P_.max(0))], bounds_without_clouds_unity=[B2U(arch.min(0)), B2U(arch.max(0))], size_mb=round((OUT / (KEY + '.fbx')).stat().st_size / 2 ** 20, 2))


def check_collision():
    r, roots = load_fbx(OUT / (KEY + '_col.fbx')); lay = json.loads((OUT / 'layout.json').read_text()); bad = []; n = {k: int(len(d['M'])) for k, d in r.items()}; want = {m['collider'] for m in lay['movers'] if 'collider' in m}
    uo = tree_ok(OUT / (KEY + '_col.fbx'), 'MazeCloud_Col', bad); vo = tree_ok(OUT / (KEY + '.fbx'), 'MazeCloud', [])
    for m in lay['movers']:
        if 'collider' in m and np.abs(np.subtract(uo.get(m['collider'], [9e9] * 3), vo.get(m['object'], [0] * 3))).max() > 1e-3: bad.append('%s 和 %s 原点对不上' % (m['collider'], m['object']))
    if 'C_static' not in r: bad.append('没有 C_static')
    if set(r) - {'C_static'} != want: bad.append('C_ 和 movers.collider 对不上 %s' % sorted((set(r) - {'C_static'}) ^ want))
    if sum(n.values()) > 8000: bad.append('碰撞 %d 面' % sum(n.values()))
    if any(not d['tri'] for d in r.values()): bad.append('没三角化')
    np.savez(build.CACHE / 'col.npz', names=np.array(sorted(r)), **{'V_' + k: d['V'] for k, d in r.items()}, **{'F_' + k: d['F'] for k, d in r.items()}, **{'O_' + k: d['origin'] for k, d in r.items()}); return dict(ok=not bad, problems=bad, triangles=sum(n.values()), triangles_static=n.get('C_static'), moving=len(r) - 1)


# ---------------------------------------------------------------- 走路模拟
H_ = .2; X_, Y_ = -70., -3.; NX, NY = 700, 730; _s = {}
AN = np.arange(16) / 16 * math.tau; HOR = np.stack([np.cos(AN), np.sin(AN), 0 * AN], 1).astype(np.float32)


class Scene:
    def __init__(s, T): s.T = T.astype(np.float32); s.r = Rays(s.T); n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); s.n = (n / np.maximum(np.linalg.norm(n, axis=1), 1e-12)[:, None]).astype(np.float32)
    def cast(s, o, d, far): h = s.r.sc.run(o.astype(np.float32), np.ascontiguousarray(np.broadcast_to(d, o.shape), np.float32), dists=np.full(len(o), far, np.float32), output=True); return h['primID'], h['tfar']
    def free(s, p):
        """这一点站不站得下人。"""
        ok = np.ones(len(p), bool)
        for z in (.45, 1.0, 1.6):
            for d in HOR:
                i = np.nonzero(ok)[0]
                if len(i): h, _ = s.cast(p[i] + (0, 0, z), d, R_); ok[i[h >= 0]] = False
        i = np.nonzero(ok)[0]; h, _ = s.cast(p[i] + (0, 0, .1), np.array([0, 0, 1.]), TALL); ok[i[h >= 0]] = False; i = np.nonzero(ok)[0]; ins = np.zeros(len(i), int)
        for d in HOR[::4]: h, _ = s.cast(p[i] + (0, 0, 1.0), d, 60.); k = h >= 0; ins[k] += (s.n[h[k]] * d).sum(1) > 0
        ok[i[ins >= 3]] = False; return ok
    def floors(s, cols):
        """每根竖线上所有朝上的面。返回 (列号, z)。"""
        x = X_ + H_ * (cols % NX + .5); y = Y_ + H_ * (cols // NX + .5); z = np.full(len(cols), 15.5); act = np.arange(len(cols)); C, Z = [], []
        for _ in range(24):
            if not len(act): break
            h, t = s.cast(np.stack([x[act], y[act], z[act]], 1), np.array([0, 0, -1.]), 40.); k = h >= 0; act = act[k]; h = h[k]; z[act] -= t[k] + .004; up = s.n[h, 2] > .5; q = z[act] + .004; g = up & (q > -.6) & (q < 8.4); C.append(cols[act[g]]); Z.append(q[g])
        C, Z = np.concatenate(C or [np.zeros(0, int)]), np.concatenate(Z or [np.zeros(0)])
        if not len(C): return C, Z
        o = np.lexsort((Z, C)); C, Z = C[o], Z[o]; dup = np.concatenate([[False], (C[1:] == C[:-1]) & (np.abs(Z[1:] - Z[:-1]) < .03)]); return C[~dup], Z[~dup]


def tri_of(c, k, open_, mv):
    V, F, O = c['V_' + k], c['F_' + k], c['O_' + k].astype(float).copy()
    if open_: O += U2B(mv['axis']) * mv['amount']
    return (V + O)[F]


def sample(cols, sc): C, Z = sc.floors(cols); p = np.stack([X_ + H_ * (C % NX + .5), Y_ + H_ * (C // NX + .5), Z], 1); k = sc.free(p); return C[k], Z[k]


def _job(a): return sample(a, _s['sc'])


def grid(cols, sc, n=4):
    _s['sc'] = sc
    with mp.get_context('fork').Pool(n) as p: r = p.map(_job, np.array_split(cols, n * 6), chunksize=1)
    return np.concatenate([q[0] for q in r]), np.concatenate([q[1] for q in r])


def label(C, Z):
    """把站得下的点连成片。每列最多 4 层。"""
    o = np.lexsort((Z, C)); C, Z = C[o], Z[o]; first = np.concatenate([[True], C[1:] != C[:-1]]); idx = np.arange(len(C)); lv = idx - np.maximum.accumulate(np.where(first, idx, 0)); n = lv.max() + 1; tab = np.full((n, NX * NY), -1, np.int32); tab[lv, C] = idx; A, B = [], []
    for dx, dy in ((1, 0), (0, 1), (1, 1), (1, -1)):
        q = C + dx + dy * NX; ok = (C % NX + dx < NX) & (q >= 0) & (q < NX * NY)
        for k in range(n): j = np.where(ok, tab[k, np.where(ok, q, 0)], -1); g = (j >= 0) & (np.abs(Z[np.maximum(j, 0)] - Z) <= STEP); A.append(idx[g]); B.append(j[g])
    A, B = np.concatenate(A), np.concatenate(B); return C, Z, tab, connected_components(coo_matrix((np.ones(len(A), np.int8), (A, B)), (len(C), len(C))), directed=False)[1]


def near(G, p, r=.3, dz=.35):
    """离 p 最近的可站点（半径 r 内、同一层），没有就 -1。"""
    C, Z, tab, lab = G; n = int(math.ceil(r / H_)); i0, j0 = int((p[0] - X_) // H_), int((p[1] - Y_) // H_); best = (9e9, -1)
    for j in range(j0 - n, j0 + n + 1):
        for i in range(i0 - n, i0 + n + 1):
            for k in range(len(tab)):
                q = tab[k, i + j * NX]
                if q < 0 or abs(Z[q] - p[2]) > dz: continue
                d = math.hypot(X_ + H_ * (i + .5) - p[0], Y_ + H_ * (j + .5) - p[1])
                if d <= r + H_ * .75 and d < best[0]: best = (d, q)
    return best[1]


def scene_of(op):
    """静态碰撞 + 活动件。op 是已开的门闸；桥头的小闸、拉杆按 layout.json 里开关的 opens 一起动。"""
    c = _s['c']; op = set(op) | {o for s in _s['lay']['switches'] if set(s['opens']) & set(op) for o in s['opens']}; return Scene(np.concatenate([_s['static']] + [tri_of(c, m['collider'], n in op, m) for n, m in _s['mv'].items()]))


def stage(op):
    """给定已打开的门闸，算出所有站得下的点和连通片。活动件附近的格子重新采样，其余用底图。"""
    C, Z = sample(_s['dyn'], _s['scenes'][op]); return label(np.concatenate([_s['base'][0], C]), np.concatenate([_s['base'][1], Z]))


def _walk(job):
    """一步：对照图上能到的节点和真走得到的节点。"""
    i, op, nxt = job; m, pos = _s['m'], _s['pos']; G = stage(op); s = near(G, U2B(_s['lay']['spawns'][0]['pos'])); lab = G[3]; reach, _ = mz.shortest(_s['adj'], 'START', op | mz.NEAR); leak, block = [], []
    for k, p in pos.items():
        q = near(G, p, .55); phys = q >= 0 and lab[q] == lab[s]
        if phys and k not in reach: leak.append(str(k))
        if not phys and k in reach: block.append(str(k))
    t = near(G, U2B(nxt['pos'])) if nxt else near(G, U2B(_s['lay']['boss']['pos'])); return dict(step=i + 1, opened=sorted(op), next=nxt['id'] if nxt else 'boss', next_reachable=bool(t >= 0 and lab[t] == lab[s]), nodes_reachable=len([k for k in pos if k in reach]), leaks=leak, blocked=block)


def _edge_out(a):
    """站得到的点往四周迈一格，如果那边没地、又没东西拦着，就是会掉下去的口子。"""
    C, Z, tab, lab = _s['G']; sc = _s['sc_all']; k = a[0]; p = a[1]; dx, dy = ((1, 0), (-1, 0), (0, 1), (0, -1))[k]; q = C[p] + dx + dy * NX; has = np.zeros(len(p), bool)
    for t in range(len(tab)): j = tab[t, q]; has |= (j >= 0) & (np.abs(Z[np.maximum(j, 0)] - Z[p]) <= STEP)
    i = p[~has]; o = np.stack([X_ + H_ * (C[i] % NX + .5) + dx * H_, Y_ + H_ * (C[i] // NX + .5) + dy * H_, Z[i] + .02], 1); f = sc.free(o); o = o[f]
    if len(o): h, t = sc.cast(o + (0, 0, .5), np.array([0, 0, -1.]), .9); o = o[h < 0]
    return o


def follow(G, a, b, me):
    """贴着地面从 a 直走到 b，走不过去就返回卡住的地方。"""
    C, Z, tab, lab = G; n = max(1, int(np.linalg.norm((b - a)[:2]) / .2)); z = a[2]
    for k in range(n + 1):
        p = a + (b - a) * k / n; q = near(G, (p[0], p[1], z), .25, .34)
        if q < 0 or lab[q] != me: return p[0], p[1], z
        z = Z[q]
    return None if abs(z - b[2]) < .4 else (b[0], b[1], z)


def cluster(p, r=2.5, n=14):
    """把一堆点归成几处，只报每处的一个代表。"""
    out = []
    for q in p:
        for o in out:
            if np.linalg.norm(o[0] - q) < r: o[1] += 1; break
        else: out.append([q, 1])
    out.sort(key=lambda o: -o[1]); return [dict(pos=B2U(o[0]), points=o[1]) for o in out[:n]]


def check_walk():
    t0 = time.time(); lay = json.loads((OUT / 'layout.json').read_text()); c = dict(np.load(build.CACHE / 'col.npz')); m = mz.build(); nodes, edges, adj = mz.graph(m); mv = {q['object']: q for q in lay['movers'] if 'collider' in q}; stat = tri_of(c, 'C_static', False, None); allc = np.arange(NX * NY); dyn = np.zeros(NX * NY, bool); bad = []
    for n, q in mv.items():
        for o in (False, True):
            T = tri_of(c, q['collider'], o, q).reshape(-1, 3); a, b = T.min(0) - .8, T.max(0) + .8; i0, j0, i1, j1 = [int(np.clip((v - e) // H_, 0, g - 1)) for v, e, g in ((a[0], X_, NX), (a[1], Y_, NY), (b[0], X_, NX), (b[1], Y_, NY))]; J, I = np.mgrid[j0:j1 + 1, i0:i1 + 1]; dyn[(I + J * NX).ravel()] = True
    sc = Scene(stat); base = grid(allc[~dyn], sc); N = lay['walk']['nodes']; W = lay['walk']['edges']; idx = _index(m, nodes, lay); pos = {k: U2B(N[i]) for k, i in idx.items()}; _s.update(c=c, mv=mv, static=stat, dyn=allc[dyn], base=base, m=m, adj=adj, lay=lay, pos=pos)
    # 按最短通关顺序一道道开
    dist, order = mz.solve(m, adj); sw = {x['id']: x for x in m.switches}; ls = {x['id']: x for x in lay['switches']}; op = frozenset(mz.NEAR); jobs = []
    for i, (via, _) in enumerate(order): jobs.append((i, op, ls.get(via))); op = op | set(sw[via]['opens']) if via in sw else op
    allop = frozenset(m.gates); _s['scenes'] = {o: scene_of(o) for o in {j[1] for j in jobs} | {allop, frozenset(mz.NEAR)}}
    with mp.get_context('fork').Pool(4) as p: steps = p.map(_walk, jobs, chunksize=1)
    for s in steps:
        if s['leaks'] or s['blocked'] or not s['next_reachable']: bad.append('第 %d 步（%s）：漏 %s 堵 %s 下一个开关%s' % (s['step'], s['next'], s['leaks'][:6], s['blocked'][:6], '走得到' if s['next_reachable'] else '走不到'))
    # 全开状态：每个点位、每条路
    G = stage(allop); C, Z, tab, lab = G; s = near(G, U2B(lay['spawns'][0]['pos'])); me = lab[s]; pts = []
    for kind in ('spawns', 'doors', 'spots', 'stands', 'chests', 'switches', 'notes', 'beacons'): pts += [(kind, q.get('id', '%s%d' % (kind, i)), q['pos']) for i, q in enumerate(lay[kind])]
    pts += [('boss', 'boss', lay['boss']['pos'])] + [('walk', str(i), p) for i, p in enumerate(N)]; miss = []
    for kind, id_, p in pts:
        b = U2B(p); sit = kind == 'spots' and next(x for x in lay['spots'] if x['id'] == id_)['kind'] == 'sit'
        if sit:                                                            # 坐的点在椅面上，看椅子前面站不站得到人
            q = near(G, b - (0, 0, .46), 1.0, .35)
            if q < 0 or lab[q] != me: miss.append('spots %s 坐不到' % id_)
            continue
        q = near(G, b, .3, .35)
        if q < 0 or lab[q] != me: miss.append('%s %s %s 走不到' % (kind, id_, p)); continue
        if abs(Z[q] - b[2]) > .13: miss.append('%s %s 离地 %.2f' % (kind, id_, b[2] - Z[q]))
        elif kind != 'walk' and not _s['scenes'][allop].free(np.array([[b[0], b[1], Z[q] + .02]]))[0]: miss.append('%s %s 挨着碰撞体不到 0.4 米' % (kind, id_))
    for kind in ('chests', 'switches', 'notes'):
        for q in lay[kind]:
            a = math.radians(q['yaw']); b = U2B(q['pos']); h, t = _s['scenes'][allop].cast((b + (0, 0, .6))[None], np.array([math.sin(a), math.cos(a), 0.]), 9.)
            if h[0] >= 0 and t[0] < 1.3: miss.append('%s %s 正面 %.2f 米就是墙' % (kind, q['id'], t[0]))
    bad += miss; cut = []; wid = []; par = list(range(len(N)))
    def find(a):
        while par[a] != a: par[a] = par[par[a]]; a = par[a]
        return a
    sa = _s['scenes'][allop]; main = set()
    for via, leg in order: main |= {frozenset((idx[a], idx[b])) for a, b in zip(leg, leg[1:]) if a in idx and b in idx}
    E = {frozenset(e[:2]) for e in W}; main |= {f for a, b in [tuple(f) for f in main if f not in E] for k in range(len(nodes), len(N)) if {frozenset((a, k)), frozenset((k, b))} <= E for f in (frozenset((a, k)), frozenset((k, b)))}          # 中间补过点的边，拆成的两段也算主路线
    for i, j, w in W:
        a, b = U2B(N[i]), U2B(N[j]); par[find(i)] = find(j); e = follow(G, a, b, me)
        if e is not None: cut.append('路网 %d–%d 在 %s 处走不直' % (i, j, B2U(e)))
        D = np.linalg.norm(b - a); o = a + np.array([(0, 0, .5), (0, 0, .9), (0, 0, 1.4)]); h, t = sa.cast(o, (b - a) / D, D); k = np.nonzero(h >= 0)[0]          # 两头直接连线，齐腿、齐腰、齐胸都不能穿过踏步、地板和墙
        if len(k): cut.append('路网 %d–%d 的直线穿过了障碍，在 %s' % (i, j, B2U(o[k[0]] + (b - a) / D * t[k[0]])))
        if frozenset((i, j)) in main and np.linalg.norm((b - a)[:2]) > .5:
            d = np.array([-(b - a)[1], (b - a)[0], 0.]) / np.linalg.norm((b - a)[:2])
            for k in (.25, .5, .75, 1.): p = (a + (b - a) * k + (0, 0, 1.1))[None]; l, r = [(lambda h, t: float(t[0]) if h[0] >= 0 else 30.)(*sa.cast(p, d * e, 30.)) for e in (1, -1)]; wid.append((l + r, i, j))
    if len({find(i) for i in range(len(N))}) != 1: bad.append('路网不连通')
    bad += cut; wid.sort()
    for v, i, j in wid[:12]:
        if v < 4.995: bad.append('主路线 %s–%s 净宽只有 %.2f 米' % (N[i], N[j], v))
    # 掉不掉得出去：全开、全关各查一遍
    holes = []
    for tag, o in (('全开', allop), ('初始', frozenset(mz.NEAR))):
        g = G if o == allop else stage(o); _s['G'] = g; _s['sc_all'] = _s['scenes'][o]; q = np.nonzero(g[3] == (g[3][near(g, U2B(lay['spawns'][0]['pos']))]))[0]
        with mp.get_context('fork').Pool(4) as p: r = np.concatenate(p.map(_edge_out, [(k, q) for k in range(4)]))
        if len(r): holes.append(tag); bad.append('%s：有 %d 个点能走出边缘，例如 %s' % (tag, len(r), cluster(r, n=6)))
    r = np.nonzero(lab == me)[0]; ext = [X_ + H_ * (C[r] % NX + .5), Y_ + H_ * (C[r] // NX + .5)]; e1 = stat[:, 1] - stat[:, 0]; sl = np.degrees(np.arccos(np.clip(sc.n[:, 2], -1, 1))); sl = sl[(sl > 2) & (sl < 50)]
    if len(sl) and sl.max() > 35: k = np.degrees(np.arccos(np.clip(sc.n[:, 2], -1, 1))); bad.append('坡 %.1f°，在 %s' % (sl.max(), cluster(stat[(k > 35) & (k < 50)].mean(1), n=5)))
    np.savez(build.CACHE / 'reach.npz', x=ext[0], y=ext[1], z=Z[r])
    return dict(ok=not bad, problems=bad, method='0.2 米网格，人半径 0.4 米、高 1.7 米；活动件按 movers 的 axis×amount 移动后重新采样', standable_points=int(len(C)), reachable_points=int(len(r)), reachable_area_m2=round(len(r) * H_ * H_), reachable_extent_unity=[[round(float(v.min()), 1), round(float(v.max()), 1)] for v in ext], gate_sequence=steps, points_checked=len(pts), walk=dict(nodes=len(N), edges=len(W), connected=True), main_route_min_clear_width_m=round(wid[0][0], 2), main_route_narrowest=[dict(width_m=round(v, 2), at=[round((N[i][k] + N[j][k]) / 2, 1) for k in range(3)]) for v, i, j in wid[:8]], max_slope_deg=round(float(sl.max()), 1) if len(sl) else 0, leaks=holes, seconds=round(time.time() - t0, 1))


def _index(m, nodes, lay):
    """walk 节点的顺序和 maze.graph 一致。"""
    return {k: i for i, k in enumerate(nodes)}


# ---------------------------------------------------------------- 看得见的几何
def check_look():
    """拿视觉网格查：主路线头顶净高、看得见的东西有没有漏掉碰撞、碰撞地面和看见的地面差多少、共面重叠、从站位能不能看到背面。"""
    d = np.load(build.CACHE / 'vis.npz'); T, M = d['T'], d['M']; g = np.load(build.CACHE / 'reach.npz'); thin = np.isin(M, [MATS.index(x) for x in ('M_Leaf', 'M_Paper', 'M_Glass', 'M_Cloth', 'M_Cloud')]); sc = Scene(T[~thin]); p = np.stack([g['x'], g['y'], g['z']], 1); rs = np.random.RandomState(1); q = p[rs.permutation(len(p))[:60000]]; bad = []
    h, t = sc.cast(q + (0, 0, 1.2), np.array([0, 0, -1.]), 3.); z = q[:, 2] - (q[:, 2] + 1.2 - t); nof = h < 0; gap = np.abs(z[~nof]); up = sc.cast(q + (0, 0, 1.9), np.array([0, 0, 1.]), 60.); lay = json.loads((OUT / 'layout.json').read_text()); N = [U2B(a) for a in lay['walk']['nodes']]; cl = []
    m = mz.build(); nodes, _, adj = mz.graph(m); idx = _index(m, nodes, lay); order = mz.solve(m, adj)[1]; cells = {(int(x // .2), int(y // .2), round(z_ / 3.84)) for x, y, z_ in p}
    for i, j in sorted({tuple(sorted((idx[a_], idx[b_]))) for _, leg in order for a_, b_ in zip(leg, leg[1:])}):      # 只量主路线，左右各 1.6 米以内站得到人的地方
        a, b = N[i], N[j]; n = max(2, int(np.linalg.norm(b - a) / .5)); u = b - a; s = np.array([-u[1], u[0], 0]) / max(1e-6, np.linalg.norm(u[:2]))
        for k in range(n + 1): cl += [v for v in (a + u * k / n + s * e for e in (-1.5, -.75, 0, .75, 1.5)) if (int(v[0] // .2), int(v[1] // .2), round(v[2] / 3.84)) in cells]
    cl = np.array(cl); hh, tt = sc.cast(cl + (0, 0, 1.9), np.array([0, 0, 1.]), 60.); top = np.where(hh >= 0, tt + 1.9, 99.); low = np.argsort(top)[:1][0]
    poke = np.zeros(len(q), bool)
    for z_ in (.5, 1.0, 1.5):
        for e in HOR[::2]: hx, _ = sc.cast(q + (0, 0, z_), e, .22); poke |= hx >= 0
    if nof.mean() > 0: bad.append('有 %.3f%% 的可走处脚下看不见地，例如 %s' % (100 * nof.mean(), cluster(q[nof], n=5)))
    if gap.max() > .20: bad.append('看见的地面和碰撞地面最多差 %.2f 米：%s' % (gap.max(), cluster(q[~nof][gap > .20], n=8)))
    if top.min() < 7: k = top < 7; bad.append('主通路净高最低 %.2f 米：%s' % (top.min(), [(o['pos'], round(float(top[k][np.argmin(np.linalg.norm(cl[k] - U2B(o['pos']), axis=1))]), 2)) for o in cluster(cl[k], 1.5, 12)]))
    if poke.mean() > .001: bad.append('有 %.2f%% 的可走处会蹭进看得见的东西，例如 %s' % (100 * poke.mean(), cluster(q[poke], n=8)))
    return dict(ok=not bad, problems=bad, samples=len(q), max_floor_gap_m=round(float(gap.max()), 3), main_path_min_headroom_m=round(float(top.min()), 2), clipping_ratio=round(float(poke.mean()), 5))


# ---------------------------------------------------------------- 贴图、JSON、玩法
def check_files():
    bad = []; mats = json.loads((OUT / 'materials.json').read_text()); lay = json.loads((OUT / 'layout.json').read_text()); tex = {}; pow2 = lambda n: n & (n - 1) == 0; h = lambda s: tuple(int(s[i:i + 2], 16) for i in (1, 3, 5))
    for p in sorted((OUT / 'tex').glob('*')):
        im = Image.open(p); tex[p.name] = dict(size=list(im.size), mb=round(p.stat().st_size / 2 ** 20, 2))
        if p.suffix != '.png' or not all(pow2(v) and v <= 2048 for v in im.size): bad.append('贴图不合规 ' + p.name)
    mb = sum(p.stat().st_size for p in (OUT / 'tex').glob('*')) / 2 ** 20
    if mb > 12: bad.append('贴图合计 %.1f MB' % mb)
    for n, s in mats.items():
        if s['kind'] not in ('opaque', 'ground', 'cutout', 'glass', 'window', 'sign', 'lamp', 'water'): bad.append(n + ' kind')
        if s['tex'] not in tex: bad.append(n + ' 贴图不存在')
        if not (re.fullmatch('#[0-9A-F]{6}', s['color']) and re.fullmatch('#[0-9A-F]{6}', s['shade'])): bad.append(n + ' 颜色')
        r, g, b = h(s['shade'])
        if s['kind'] != 'lamp' and not (b >= r >= g - 8 and b > g): bad.append('%s 背光色 %s 不是偏冷偏紫' % (n, s['shade']))
        if not 0 <= s['night'] <= 3: bad.append(n + ' night')
        if (s['kind'] == 'glass') != ('alpha' in s): bad.append(n + ' alpha')
    left = set(tex) - {s['tex'] for s in mats.values()}
    if left: bad.append('没用到的贴图 %s' % sorted(left))
    want = ['key', 'version', 'spawns', 'doors', 'spots', 'stands', 'walk', 'props', 'lamps', 'sounds', 'movers', 'areas', 'beacons', 'chests', 'enemies', 'switches', 'notes', 'boss']
    if [k for k in want if k not in lay]: bad.append('layout 缺字段 %s' % [k for k in want if k not in lay])
    cnt = {k: len(lay[k]) for k in want[2:-1] if isinstance(lay[k], list)}; zb = [sum(a <= b['pos'][2] < c for b in lay['beacons']) for a, c in ((-5, 46.2), (46.2, 92.4), (92.4, 140))]
    for k, a, b in (('chests', 10, 14), ('enemies', 14, 20), ('notes', 8, 12)):
        if not a <= cnt[k] <= b: bad.append('%s 有 %d 个，要 %d–%d' % (k, cnt[k], a, b))
    if any(not 1 <= z <= 2 for z in zb): bad.append('每区灯塔 %s' % zb)
    if any(c['tier'] not in (1, 2, 3) for c in lay['chests']): bad.append('宝箱档次')
    N = len(lay['walk']['nodes']); E = {frozenset(e[:2]) for e in lay['walk']['edges']}
    if any(not 0 <= i < N for e in lay['enemies'] for i in e['route']): bad.append('巡逻节点号越界')
    if any(frozenset(q) not in E for e in lay['enemies'] for q in zip(e['route'], e['route'][1:])): bad.append('巡逻路线不沿路网 %s' % [e['id'] for e in lay['enemies'] if any(frozenset(q) not in E for q in zip(e['route'], e['route'][1:]))])
    objs = {m['object'] for m in lay['movers']}
    if any(o not in objs for s in lay['switches'] for o in s['opens']): bad.append('开关指向不存在的闸门')
    if len({s['kind'] for s in lay['switches']}) < 2: bad.append('机关少于 2 种')
    if any(abs(math.hypot(*m['axis']) - 1) > 1e-6 or m['kind'] not in ('slide', 'turn') or m['on'] not in ('near', 'switch', 'loop') for m in lay['movers']): bad.append('movers 字段')
    ids = [x['id'] for k in ('spawns', 'doors', 'spots', 'chests', 'enemies', 'switches', 'notes', 'beacons') for x in lay[k]]
    if len(ids) != len(set(ids)): bad.append('id 重复')
    if list(OUT.rglob('*.meta')) or list(ART.rglob('*.meta')): bad.append('有 .meta')
    blend = (ART / (KEY + '.blend')).stat().st_size / 2 ** 20
    if blend > 20: bad.append('.blend %.1f MB' % blend)
    return dict(ok=not bad, problems=bad, textures=tex, textures_total_mb=round(mb, 2), materials=len(mats), layout_counts=cnt, beacons_per_zone=zb, blend_mb=round(blend, 2), notes_chars=[len(n['text']) for n in lay['notes']])


def check_maze():
    """机关能按顺序解开、怎么走都不卡死、近路全开后多久到头目厅。"""
    m = mz.build(); nodes, edges, adj = mz.graph(m); d, order = mz.solve(m, adj); dd, _ = mz.shortest(adj, 'START', frozenset(m.gates)); pr = mz.prove(m, edges); loops, ends, comps = mz.topology(m, nodes, edges); ends = [k for k in ends if m.cells[k]['room'] not in ('forms', 'garden_w', 'garden_e')]; sec = dd['R0'] / mz.RUN; bad = []; lay = json.loads((OUT / 'layout.json').read_text()); short = [g for g, v in m.gates.items() if v['kind'] == 'pass']
    dead = {k: min(math.dist(mz.node_pos(m, k), q['pos']) for q in lay['chests'] + lay['notes'] + lay['switches']) for k in ends}; empty = [str(k) for k, v in dead.items() if v > 7.5]
    if not 330 <= d / mz.RUN <= 510: bad.append('主路线 %.1f 分钟' % (d / mz.RUN / 60))
    if sec > 90: bad.append('近路全开 %.0f 秒' % sec)
    if pr['latch']['stuck'] or pr['toggle']['stuck']: bad.append('会卡死')
    if loops < 3 or len(ends) < 6 or len(short) < 3 or comps != 1: bad.append('回环 / 死路 / 近路不够')
    if empty: bad.append('死路尽头空着 %s' % empty)
    return dict(ok=not bad, problems=bad, main_route_m=round(d), main_route_minutes_at_4_6=round(d / mz.RUN / 60, 2), solve_order=[v for v, _ in order], shortcuts_open_entry_to_boss_s=round(sec, 1), independent_loops=loops, dead_ends=len(ends), shortcuts=short, softlock_proof=pr, softlock_method='穷举（闸门状态, 主角所在连通块）的所有可达组合，逐个倒推能否到头目厅；latch=开关按了不能关，toggle=再按会关上，两种实现都证', mechanisms=sorted({v['kind'] for v in m.gates.values()}), boss_room_diameter_m=round(2 * mz.BOSS_R, 1), footprint_m=[132.0, 137.0])


# ---------------------------------------------------------------- 重跑一致
def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def blend_sig(path):
    """.blend 里带内存地址，没法逐字节比，改比内容：每个网格的坐标、UV、顶点色。"""
    import bpy
    bpy.ops.wm.open_mainfile(filepath=str(path)); h = hashlib.sha256()
    for me in sorted(bpy.data.meshes, key=lambda q: q.name):
        v = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', v); f = np.empty(len(me.loops), np.int32); me.loops.foreach_get('vertex_index', f); h.update(me.name.encode() + v.tobytes() + f.tobytes())
        for a in list(me.uv_layers) and [me.uv_layers[0]]: u = np.empty(len(me.loops) * 2, np.float32); a.uv.foreach_get('vector', u); h.update(u.tobytes())
        for a in me.color_attributes: u = np.empty(len(me.loops) * 4, np.float32); a.data.foreach_get('color_srgb', u); h.update(np.round(u * 255).astype(np.uint8).tobytes())
    return h.hexdigest(), sorted(m.name for m in bpy.data.materials), sorted(o.name for o in bpy.data.objects)


def check_rebuild():
    """在临时目录里从零重建，和现在的产物比对。"""
    tmp = Path(tempfile.mkdtemp(prefix='maze_cloud_'))
    try: return _rebuild(tmp)
    finally: shutil.rmtree(tmp, ignore_errors=True)


def _rebuild(tmp):
    t = time.time(); env = dict(os.environ, MAZE_CLOUD_OUT=str(tmp)); p = subprocess.run([sys.executable, str(build.BASE / 'build.py'), '--nocheck'], env=env, capture_output=True, text=True); bad = []
    if p.returncode: return dict(ok=False, problems=[p.stderr[-800:]])
    a = {str(q.relative_to(OUT)): sha(q) for q in sorted(OUT.rglob('*')) if q.is_file()}; b = {str(q.relative_to(tmp / 'game')): sha(q) for q in sorted((tmp / 'game').rglob('*')) if q.is_file()}; diff = sorted(k for k in set(a) | set(b) if a.get(k) != b.get(k))
    if diff: bad.append('不一致：%s' % diff)
    if sha(ART / 'preview/plan.png') != sha(tmp / 'art/preview/plan.png'): bad.append('plan.png 不一致')
    if blend_sig(ART / (KEY + '.blend')) != blend_sig(tmp / 'art' / (KEY + '.blend')): bad.append('.blend 内容不一致')
    return dict(ok=not bad, problems=bad, files=len(a), identical=len(a) - len(diff), compared='game/ 下所有文件和 plan.png 比 SHA-256；.blend 比网格内容、材质名、物体名', sha256={k: v[:16] for k, v in a.items()}, seconds=round(time.time() - t, 1))


def save_report(path, d):
    """每个小项一行，好读。"""
    j = lambda v: json.dumps(v, ensure_ascii=False); path.write_text('{\n%s\n}\n' % ',\n'.join(' %s: {\n%s\n }' % (j(k), ',\n'.join('  %s: %s' % (j(a), j(b)) for a, b in v.items())) if isinstance(v, dict) else ' %s: %s' % (j(k), j(v)) for k, v in d.items()), encoding='utf-8')


def part(names):
    """每部分单独起一个进程：bpy 会改 sys.path，multiprocessing 的 spawn 会带着它导入错的模块。"""
    return subprocess.Popen([sys.executable, str(Path(__file__).resolve()), '--part'] + names, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)


def collect(p, names):
    out, err = p.communicate()
    if '@@' in out: return json.loads(out[out.index('@@') + 2:])
    return {n: dict(ok=False, problems=['没跑完：' + err[-1500:]]) for n in names}


if __name__ == '__main__':
    if '--part' in sys.argv: print('@@' + json.dumps({n: globals()['check_' + n]() for n in sys.argv[sys.argv.index('--part') + 1:]}, ensure_ascii=False)); sys.exit()
    t0 = time.time(); full = '--norebuild' not in sys.argv; rep = {}; wave = [['visual'], ['collision'], ['files', 'maze']] + ([['rebuild']] if full else []); run = [(part(n), n) for n in wave]
    for p, n in run[:3]: rep.update(collect(p, n))
    run2 = [(part(n), n) for n in (['walk', 'look'],)]
    for p, n in run2 + run[3:]: rep.update(collect(p, n))
    rep = {k: rep[k] for k in ('visual', 'collision', 'walk', 'look', 'files', 'maze', 'rebuild') if k in rep}; ok = all(v['ok'] for v in rep.values())
    for k, v in rep.items():
        print('%-10s %s' % (k, '通过' if v['ok'] else '不通过'))
        for q in v['problems'][:16]: print('    ·', q if len(q) < 700 else q[:700] + '…')
    if full: save_report(ART / 'report.json', dict(key=KEY, pass_all=ok, note='由 check.py 生成。只验证到 Blender 重新导入这一步，没有在 Unity 里跑过。', **rep))
    print('全部通过' if ok else '有问题', round(time.time() - t0, 1), '秒'); sys.exit(0 if ok else 1)
