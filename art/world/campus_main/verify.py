"""验收：重新导入 FBX 核对，检查布局落点、路网、可达性、贴图、网格质量。结果写进 report.json。"""
import collections
import json
import math
import multiprocessing as mp
from pathlib import Path
import bpy
import numpy as np
from mathutils.bvhtree import BVHTree
from PIL import Image

HERE = Path(__file__).resolve().parent
OUT = HERE.parents[2]/'game/Assets/SystemPrompt/Resources/World/campus_main'
KEY = 'campus_main'
# 公共道具的占地：宽、深、高；树只算树干
SIZE = dict(vending_a=(1.15, .75, 1.83), vending_b=(1.15, .75, 1.83), bench_wood=(1.6, .6, .45), bench_stone=(1.8, .5, .45), bins=(1.2, .5, 1), mailbox=(.5, .5, 1.35), bike_a=(.55, 1.7, 1.05), bike_b=(.55, 1.7, 1.05), bike_rack=(2.5, .8, .9), lamp_retro=(.4, .4, 3.8), road_mirror=(.2, .2, 2.8), planter=(1.2, .45, .6), pots=(.9, .5, .6), a_board=(.6, .6, .9), cone=(.36, .36, .7), fountain_drink=(.4, .4, .95), crates=(.9, .6, .9), boxes=(1, .8, .8), parasol_set=(1.9, 1.9, .9), wifi_beacon=(.8, .8, 3.2), hedge=(2, .7, .9), bush_round=(1, 1, .8), flowers_a=(0, 0, 0), flowers_b=(0, 0, 0), grass=(0, 0, 0))
TREE = dict(sakura_a=.34, sakura_b=.34, sakura_c=.34, sakura_young=.2, tree_green_a=.3, tree_green_b=.3, pine=.28, ginkgo=.28)
_G = {}


def back(p): p = np.asarray(p, float); return p*[-1, -1, 1]          # 导出时转过 180 度，这里转回来


def load(path):
    """空场景里重新导入一个 FBX，返回每个网格的数据（已换回制作坐标）。"""
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.fbx(filepath=str(path), use_custom_normals=True); bpy.context.view_layer.update(); R = {}; roots = [o for o in bpy.context.scene.objects if o.type == 'EMPTY']; info = dict(root=[o.name for o in roots])
    for o in sorted(bpy.context.scene.objects, key=lambda o: o.name):
        if o.type != 'MESH': continue
        me = o.data; me.calc_loop_triangles(); n, nl = len(me.polygons), len(me.loops); M = np.array(o.matrix_world); co = np.empty(len(me.vertices)*3); me.vertices.foreach_get('co', co); co = back(co.reshape(-1, 3) @ M[:3, :3].T+M[:3, 3]); vi = np.empty(nl, int); me.loops.foreach_get('vertex_index', vi); mi = np.empty(n, int); me.polygons.foreach_get('material_index', mi); d = dict(tris=len(me.loop_triangles), polys=n, tri_only=nl == n*3, mats=[m.name if m else None for m in me.materials], P=co[vi].reshape(-1, 3, 3) if nl == n*3 else None, mi=mi, origin=back(M[:3, 3]).tolist(), rot=float(np.abs(M[:3, :3]/np.linalg.norm(M[:3, :3], axis=0)-np.eye(3)).max()), scale=np.linalg.norm(M[:3, :3], axis=0).tolist(), parent=o.parent.name if o.parent else None, uv=bool(me.uv_layers), color=[a.name for a in me.color_attributes])
        if me.uv_layers: u = np.empty(nl*2); me.uv_layers[0].data.foreach_get('uv', u); d['U'] = u.reshape(-1, 3, 2)
        if me.color_attributes: c = np.empty(nl*4); me.color_attributes[0].data.foreach_get('color_srgb', c); d['C'] = c.reshape(-1, 3, 4)
        nn = np.empty(nl*3); me.corner_normals.foreach_get('vector', nn); d['N'] = back((nn.reshape(-1, 3) @ np.linalg.inv(M[:3, :3])).reshape(-1, 3, 3)) if nl == n*3 else None; R[o.name] = d
    return R, info


def local(path):
    """FBX 里每个 Model 写下的位移、旋转、缩放。旋转和缩放必须是单位值。"""
    from io_scene_fbx import parse_fbx
    tree, ver = parse_fbx.parse(str(path)); out = {}; ax = {}
    for e in next(e for e in tree.elems if e.id == b'GlobalSettings').elems:
        if e.id == b'Properties70': ax = {q.props[0].decode(): q.props[-1] for q in e.elems if q.props[0] in (b'UnitScaleFactor', b'UpAxis', b'UpAxisSign', b'FrontAxis', b'FrontAxisSign', b'CoordAxis', b'CoordAxisSign')}
    for e in next(e for e in tree.elems if e.id == b'Objects').elems:
        if e.id != b'Model': continue
        t = {'Lcl Translation': [0, 0, 0], 'Lcl Rotation': [0, 0, 0], 'Lcl Scaling': [1, 1, 1]}; [t.update({q.props[0].decode(): list(q.props[-3:])}) for p in e.elems if p.id == b'Properties70' for q in p.elems if q.props[0].decode() in t]; out[e.props[1].decode().split('\x00')[0]] = t
    return out, ver, ax


def bvh(P): P = np.asarray(P).reshape(-1, 3); return BVHTree.FromPolygons(P.tolist(), np.arange(len(P)).reshape(-1, 3).tolist(), all_triangles=True)


def pool(fn, items, k=64):
    with mp.get_context('fork').Pool(4) as p: return p.map(fn, [items[i::k] for i in range(k)], chunksize=1)


def prop_boxes(props, pad=0.0):
    T = []
    for p in props:
        x, z, y = p['pos']; s = p['scale']; a = -math.radians(p['yaw'])
        if p['id'] in TREE: r = TREE[p['id']]*s+pad; w = d = r*1.7; h = 3
        else: w, d, h = SIZE[p['id']]; w, d, h = w*s+pad*2, d*s+pad*2, h*s
        if h <= 0: continue
        c, q = math.cos(a), math.sin(a)
        for v0, v1, hh in [(-d/2, d/2, h)]+([(-d/2, -d/2+.12, .8*s)] if p['id'] == 'bench_wood' else []):          # 长椅另加靠背
            C = [(x+u*c-v*q, y+u*q+v*c) for u, v in ((-w/2, v0), (w/2, v0), (w/2, v1), (-w/2, v1))]; f = lambda i, zz: (*C[i % 4], zz); [T.extend([[f(i, z), f(i+1, z), f(i+1, z+hh)], [f(i, z), f(i+1, z+hh), f(i, z+hh)]]) for i in range(4)]; T += [[f(0, z+hh), f(1, z+hh), f(2, z+hh)], [f(0, z+hh), f(2, z+hh), f(3, z+hh)]]
    return np.array(T, float).reshape(-1, 3, 3)


# 公共道具真正占住的体积（比外形每边收 3 厘米）：(u0, v0, z0, u1, v1, z1)，u 沿宽，+v 是正面
SOLID = dict(bench_wood=[(-.77, -.25, .08, .77, .27, .46), (-.77, -.28, .46, .77, -.19, .79)], lamp_retro=[(-.14, -.14, .08, .14, .14, 3.0), (-.24, -.24, 3.05, .24, .24, 3.75)], bike_a=[(-.2, -.8, .1, .2, .8, 1.0)], bike_b=[(-.2, -.8, .1, .2, .8, 1.0)], parasol_set=[(-.92, -.92, .08, .92, .92, .85), (-1.0, -1.0, 2.0, 1.0, 1.0, 2.35)], road_mirror=[(-.08, -.08, .1, .08, .08, 2.4), (-.3, -.1, 2.42, .3, .14, 2.75)], wifi_beacon=[(-.36, -.36, .08, .36, .36, 3.1)])
CROWN = dict(sakura_young=(.9, 1.9, 3.7), sakura=(2.3, 3.6, 6.0), tree_green=(1.9, 3.0, 6.4), ginkgo=(1.4, 2.8, 6.4), pine=(.9, 1.6, 6.5))


def solids(p):
    """一件公共道具的实体盒，返回 [(标签, 四个底角, z0, z1)]。"""
    x, z, y = p['pos']; s = p['scale']; a = -math.radians(p['yaw']); c, q = math.cos(a), math.sin(a); k = p['id']; B = []
    if k in TREE:
        r = TREE[k]*.75; B = [('干', (-r, -r, .4, r, r, 2.0))]; w, z0, z1 = next(v for n, v in CROWN.items() if k.startswith(n)); B.append(('冠', (-w, -w, z0, w, w, z1)))
    elif k in SOLID: B = [('', b) for b in SOLID[k]]
    elif SIZE[k][2] > 0: w, d, h = SIZE[k]; B = [('', (-w/2+.03, -d/2+.03, .07, w/2-.03, d/2-.03, h-.03))]
    return [(t, [(x+(u*c-v*q)*s, y+(u*q+v*c)*s) for u, v in ((b[0], b[1]), (b[3], b[1]), (b[3], b[4]), (b[0], b[4]))], z+b[2]*s, z+b[5]*s) for t, b in B]


def _sat(A, B):
    for Q in (A, B):
        for i in range(4):
            n = (Q[(i+1) % 4][1]-Q[i][1], Q[i][0]-Q[(i+1) % 4][0]); a = [n[0]*p[0]+n[1]*p[1] for p in A]; b = [n[0]*p[0]+n[1]*p[1] for p in B]
            if max(a) <= min(b) or max(b) <= min(a): return False
    return True


def clash(vis, props):
    """公共道具和场景网格、道具和道具之间的穿插。草叶花瓣这类面片不算。"""
    P = np.concatenate([d['P'][np.array(d['mats'], dtype=object)[d['mi']] != 'M_Cut'] for d in vis.values()]); bv = bvh(P); mat = np.concatenate([(m := np.array(d['mats'], dtype=object)[d['mi']])[m != 'M_Cut'] for d in vis.values()]); C = P.mean(1); B = [(i, t, q, a, b) for i, p in enumerate(props) for t, q, a, b in solids(p)]; T, own, bad = [], [], []; at = lambda i: [round(props[i]['pos'][0], 1), round(props[i]['pos'][2], 1)]
    for j, (i, t, q, a, b) in enumerate(B): f = lambda k, z: (*q[k % 4], z); T += [t_ for k in range(4) for t_ in ([f(k, a), f(k+1, a), f(k+1, b)], [f(k, a), f(k+1, b), f(k, b)])]+[[f(0, z), f(1, z), f(2, z)] for z in (a, b)]+[[f(0, z), f(2, z), f(3, z)] for z in (a, b)]; own += [j]*12
    hit = collections.defaultdict(set); [hit[own[u]].add(v) for u, v in bvh(np.array(T)).overlap(bv)]; big = np.linalg.norm(P.max(1)-P.min(1), axis=1)
    for j, (i, t, q, a, b) in enumerate(B):          # 整个缩在盒子里、不碰盒面的小件
        q = np.array(q); u, v = q[1]-q[0], q[3]-q[0]; m = (C[:, 2] > a) & (C[:, 2] < b); r = C[m][:, :2]-q[0]; k = np.nonzero(m)[0][(r @ u > 0) & (r @ u < u @ u) & (r @ v > 0) & (r @ v < v @ v)]; hit[j] |= set(k.tolist())
    for j, h in sorted(hit.items()):
        if h: i, t, *_ = B[j]; k = max(h, key=lambda k: big[k]); bad.append(f"props {props[i]['id']}{t} {at(i)} 穿进 {mat[k]} {np.round(C[k], 1).tolist()}（{len(h)} 面）")
    pair = lambda a, b: {a.split('_')[0], b.split('_')[0]}
    for p in props:                                  # 灯头不要埋进树冠
        r = {'sakura_young': 1.9, 'pine': 0}.get(p['id'], 3.3 if p['id'][:6] == 'sakura' else 2.9)
        if p['id'] in TREE: bad += [f"路灯埋进树冠 {p['id']} {[round(p['pos'][0], 1), round(p['pos'][2], 1)]} 灯 {[round(q['pos'][0], 1), round(q['pos'][2], 1)]}" for q in props if q['id'] == 'lamp_retro' and math.hypot(p['pos'][0]-q['pos'][0], p['pos'][2]-q['pos'][2]) < r*p['scale']]
    for x, (i, t, q, a, b) in enumerate(B):
        for j, t2, q2, a2, b2 in B[x+1:]:
            if i == j or a >= b2 or a2 >= b or abs(q[0][0]-q2[0][0]) > 9 or abs(q[0][1]-q2[0][1]) > 9 or not _sat(q, q2): continue
            k = pair(props[i]['id'], props[j]['id'])
            if k == {'bike'} or k == {'hedge'} or (t == '冠' and t2 == '冠'): continue
            bad.append(f"props {props[i]['id']}{t} {at(i)} 和 {props[j]['id']}{t2} {at(j)} 相交")
    return bad


DIR = [(math.cos(k*math.tau/12), math.sin(k*math.tau/12), 0.0) for k in range(12)]


def free(bv, x, y, z, r, hs=(.40, 1.0, 1.6)):
    return not any(bv.ray_cast((x, y, z+h), d, r)[0] is not None for h in hs for d in DIR) and bv.ray_cast((x, y, z+.05), (0, 0, 1), 1.72)[0] is None


def _col(items):
    bv = _G['bv']; out = []
    for i, j, x, y in items:
        z = 42.0
        for _ in range(14):
            h = bv.ray_cast((x, y, z), (0, 0, -1), 60)
            if h[0] is None: break
            z = h[0][2]
            if h[1][2] > .69: out.append((i, j, z, free(bv, x, y, z, .4)))
            z -= .012
    return out


def flood(bv, starts, step=.25, box=(-87.4, -73.4, 87.4, 73.4)):
    """从出生点按 0.4 米半径走一遍。返回能走到的格子和「掉下去就上不来」的格子。"""
    _G['bv'] = bv; xs = np.arange(box[0], box[2]+1e-6, step); ys = np.arange(box[1], box[3]+1e-6, step); cells = collections.defaultdict(list); solid = collections.defaultdict(list); items = [(i, j, float(x), float(y)) for i, x in enumerate(xs) for j, y in enumerate(ys)]
    for part in pool(_col, items):
        for i, j, z, ok in part: solid[i, j].append(z); cells[i, j].append((z, ok)) if ok else None
    def near(p, r=1.0):
        c = [(abs(z-p[2])*2+math.hypot(xs[i]-p[0], ys[j]-p[1]), i, j, z) for i in range(int((p[0]-r-box[0])/step), int((p[0]+r-box[0])/step)+2) for j in range(int((p[1]-r-box[1])/step), int((p[1]+r-box[1])/step)+2) for z, _ in cells.get((i, j), []) if abs(z-p[2]) < .8 and math.hypot(xs[i]-p[0], ys[j]-p[1]) <= r]; return min(c)[1:] if c else None
    def walk(s, drop):
        seen = {s}; q = collections.deque([s])
        while q:
            i, j, z = q.popleft()
            for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                top = max((h for h in solid.get((i+a, j+b), []) if h <= z+.36), default=None) if drop else None
                for zz, _ in cells.get((i+a, j+b), []):
                    if (abs(zz-z) <= .36 or zz == top) and (i+a, j+b, zz) not in seen: seen.add((i+a, j+b, zz)); q.append((i+a, j+b, zz))
        return seen
    s = near(starts[0]); return xs, ys, cells, near, walk(s, False), walk(s, True)


def layout(L, col, rep):
    """布局落点、路网、可达性。"""
    P = np.concatenate([d['P'] for n, d in col.items() if n == 'C_static']+[d['P'] for n, d in col.items() if n != 'C_static']); st = bvh(P); full = bvh(np.concatenate([P, prop_boxes(L['props'])])); bad = []; b = lambda p: (p[0], p[2], p[1])
    def ground(p, tol, tag):
        h = st.ray_cast((p[0], p[1], p[2]+.25), (0, 0, -1), 3); z = h[0][2] if h[0] is not None else None
        if z is None or abs(z-p[2]) > tol: bad.append(f'{tag} 不在地面上 {[round(v, 2) for v in p]} 地面 {z}')
    for k in ('spawns', 'doors', 'spots', 'stands'):
        for i, s in enumerate(L[k]):
            p = b(s['pos']); tag = f"{k}:{s.get('id', i)}"; sit = s.get('kind') == 'sit' or s.get('pose') == 'sit'
            if sit:
                h = full.ray_cast((p[0], p[1], p[2]+.5), (0, 0, -1), 3); z = h[0][2] if h[0] is not None else None
                if z is None or not -.12 < p[2]-z < .5: bad.append(f'{tag} 坐面下面没有座 {[round(v, 2) for v in p]} {z}')
                a = math.radians(s['yaw']); f = (math.sin(a), math.cos(a), 0)
                if full.ray_cast((p[0]+f[0]*.32, p[1]+f[1]*.32, p[2]+.25), f, .35)[0] is not None: bad.append(f'{tag} 坐着面前被挡')
                continue
            ground(p, .05, tag); r = .02 if k == 'doors' else .30
            if any(full.ray_cast((p[0], p[1], p[2]+h), d, r)[0] is not None for h in (.4, 1.0, 1.5) for d in DIR): bad.append(f'{tag} 太贴碰撞体 {[round(v, 2) for v in p]}')
            up = st.ray_cast((p[0], p[1], p[2]+.03), (0, 0, 1), 1.75)
            if up[0] is not None: bad.append(f'{tag} 头顶净高不够')
    for s in L['spots']:
        if s['kind'] == 'wifi':
            p = b(s['pos']); Q = bvh(np.concatenate([P, prop_boxes([q for q in L['props'] if q['id'] != 'wifi_beacon'])]))
            if any(Q.ray_cast((p[0], p[1], p[2]+h), d, 1.0)[0] is not None for h in (.2, 1.0, 2.0, 3.0) for d in DIR) or Q.ray_cast((p[0], p[1], p[2]+.05), (0, 0, 1), 6)[0] is not None: bad.append(f"信标 {s['id']} 直径两米内有遮挡")
    for i, q in enumerate(L['props']):
        p = b(q['pos']); h = st.ray_cast((p[0], p[1], p[2]+.3), (0, 0, -1), 3); z = h[0][2] if h[0] is not None else -9
        if not (abs(z-p[2]) < .06 or (q['id'] == 'pine')): bad.append(f"props {q['id']} 悬空或陷地 {[round(v, 2) for v in p]} {round(z, 2)}")
        if q['id'] != 'pine' and any(st.ray_cast((p[0], p[1], p[2]+.5), d, .16)[0] is not None for d in DIR): bad.append(f"props {q['id']} 插进碰撞体 {[round(v, 2) for v in p]}")
    # 路网
    N = [b(p) for p in L['walk']['nodes']]; adj = collections.defaultdict(set); [(adj[i].add(j), adj[j].add(i)) for i, j, _ in L['walk']['edges']]; seen = {0}; q = [0]
    while q: i = q.pop(); new = adj[i]-seen; seen |= new; q += list(new)
    if len(seen) != len(N): bad.append(f'路网不连通 {sorted(set(range(len(N)))-seen)}')
    gates = dict(south=(0, -73), east_s=(87, -30), east_m=(87, 0), east_n=(87, 40)); [bad.append(f'路网没接到口子 {k}') for k, g in gates.items() if not any(math.hypot(p[0]-g[0], p[1]-g[1]) < .05 for p in N)]
    for i, j, w in L['walk']['edges']:
        a, c = np.array(N[i]), np.array(N[j]); l = np.linalg.norm(c[:2]-a[:2]); m = max(2, int(l/.4)); r = .75 if w >= 1.5 else .40          # 标宽不到 1.5 米的是门口接线，容得下 0.4 米半径的人就行
        for t in np.linspace(0, 1, m):
            p = a+(c-a)*t; h = st.ray_cast((p[0], p[1], p[2]+.9), (0, 0, -1), 3); z = h[0][2] if h[0] is not None else p[2]
            if abs(z-p[2]) > .5 or any(full.ray_cast((p[0], p[1], z+hh), d, r)[0] is not None for hh in (.42, 1.0, 1.6) for d in DIR): bad.append(f'路网边 {i}-{j} 在 {[round(float(v), 1) for v in p]} 净宽不足 {r*2:.1f} 米'); break
    # 可达性
    xs, ys, cells, near, R, D = flood(full, [b(s['pos']) for s in L['spawns'] if s['id'] == 'gate']); idx = collections.defaultdict(list); [idx[i, j].append(z) for i, j, z in R]; miss = []
    def reach(p, r):
        k = int(r/.25)+1; i0, j0 = round((p[0]-xs[0])/.25), round((p[1]-ys[0])/.25); return any(math.hypot(xs[i]-p[0], ys[j]-p[1]) <= r and abs(z-p[2]) < .75 for i in range(i0-k, i0+k+1) for j in range(j0-k, j0+k+1) if 0 <= i < len(xs) and 0 <= j < len(ys) for z in idx.get((i, j), []))
    for k, r in (('spawns', .4), ('doors', .75), ('spots', .75), ('stands', .75)): miss += [f"{k}:{s.get('id', i)}" for i, s in enumerate(L[k]) if not reach(b(s['pos']), 1.05 if 'sit' in (s.get('kind'), s.get('pose')) or s.get('kind') == 'wifi' else r)]
    miss += [f'口子 {k}' for k, g in gates.items() if not reach((*g, .12), .6)]; trap = D-R; low = [c for c in D if c[2] < 0]; rep['reach'] = dict(cells=len(R), area_m2=round(len(R)*.0625), unreachable=miss, one_way_drop_cells=len(trap), below_ground=len(low), roof_reached=any(c[2] > 15 for c in R), trap_samples=[[round(float(xs[i]), 1), round(float(ys[j]), 1), round(z, 2)] for i, j, z in sorted(trap)[::max(1, len(trap)//12)]][:12]); rep['layout'] = dict(problems=bad, counts={k: len(v) for k, v in L.items() if isinstance(v, list)}, walk_nodes=len(N), walk_edges=len(L['walk']['edges'])); return bad, miss, R, xs, ys


def footing(L, col, step=.15):
    """Unity 的碰撞只认正面。沿每条行走线每隔 0.15 米，从线上方 0.9 米往下打射线，先碰到的面必须朝上，不然人会从反面穿过去。"""
    st = bvh(np.concatenate([d['P'] for d in col.values()])); bad = []; n = k = 0; low = 1.0
    N = [np.array((np.clip(p[0], -86.99, 86.99), np.clip(p[2], -72.99, 72.99), p[1]), float) for p in L['walk']['nodes']]      # 口子的节点正好压在街区边线上，收进 1 厘米
    for i, j, _ in L['walk']['edges']:
        a, c = N[i], N[j]; hit = []
        for t in np.linspace(0, 1, math.ceil(np.linalg.norm(c-a)/step)+1):
            p = a+(c-a)*t; h = st.ray_cast((p[0], p[1], p[2]+.9), (0, 0, -1), 3); up = h[1][2] if h[0] is not None else -1.0; n += 1; low = min(low, up); hit += [p] if up < .67 else []
        if hit: k += len(hit); bad.append(f'行走线 {i}-{j} 从 {[round(float(v), 1) for v in hit[0]]} 起有 {len(hit)} 处，脚下的碰撞面没朝上')
    return bad, dict(step_m=step, samples=n, bad_samples=k, min_up=round(low, 3))


def _over(items):
    bv, P, F, C, A = (_G[k] for k in ('v', 'P', 'F', 'C', 'A')); out = []
    for i in items:
        p = C[i]
        for loc, n, j, d in bv.find_nearest_range(tuple(p), .0016):
            if j <= i or A[j] < 4e-4 or abs(F[i] @ F[j]) < .9995: continue
            q = np.array(loc)-p; q -= F[i]*(q @ F[i])
            if q @ q > 1e-9: continue
            out.append((i, j, F[i] @ F[j] > 0)); break
    return out


def _seen(items):
    bv, F = _G['v'], _G['F']; out = []; rng = np.random.default_rng(items[0][0]) if items else None
    for k, x, y, z in items:
        v = rng.normal(0, 1, (300, 3))*[1, 1, .7]; v /= np.linalg.norm(v, axis=1, keepdims=True)
        for d in v:
            h = bv.ray_cast((x, y, z+1.6), tuple(d), 160)
            if h[0] is not None and F[h[2]] @ d > .02 and not any(F[j] @ d < -.02 for _, _, j, _ in bv.find_nearest_range(h[0], .004)): out.append(h[2])          # 正反两层贴在一起的布不算
    return out


def _touch(items):
    bv, comp = _G['v'], _G['comp']; out = set()
    for k, p in items:
        for loc, n, j, d in bv.find_nearest_range(p, .028):
            if comp[j] != k: out.add((k, int(comp[j])))
    return out


def geometry(vis, mats, R, xs, ys, rep, full=24):
    """共面重叠、反面、悬空件。"""
    P, M, name = [], [], []
    for n, d in vis.items(): P.append(d['P']); M.append(np.array(d['mats'], dtype=object)[d['mi']]); name += [n]*len(d['P'])
    P = np.concatenate(P); M = np.concatenate(M).astype(str); fn = np.cross(P[:, 1]-P[:, 0], P[:, 2]-P[:, 0]); L = np.linalg.norm(fn, axis=1); keep = L > 1e-9; P, M, fn, L = P[keep], M[keep], fn[keep], L[keep]; F = fn/L[:, None]; hard = ~np.isin(M, ['M_Cut', 'M_Glass']); Ph, Fh, Ah, Mh = P[hard], F[hard], L[hard]/2, M[hard]; _G.update(v=bvh(Ph), P=Ph, F=Fh, C=Ph.mean(1), A=Ah)
    big = np.nonzero(Ah > 4e-3)[0].tolist(); ov = [o for r in pool(_over, big) for o in r]; same = [(i, j) for i, j, s in ov if s and Mh[i] != Mh[j] or s and Ah[min(i, j)] > .02]; rep['overlap'] = dict(coplanar_same_facing=len(same), samples=[[*np.round(Ph[i].mean(0), 2).tolist(), Mh[i], Mh[j]] for i, j in same[::max(1, len(same)//full)][:full]])
    g = np.random.default_rng(3); C = sorted(R); C = [C[i] for i in g.integers(0, len(C), 1100)]; items = [(k, float(xs[i]), float(ys[j]), float(z)) for k, (i, j, z) in enumerate(C)]; items += [(2000+k, float(x), float(y), float(z)) for k, (x, y, z) in enumerate(zip(g.uniform(-80, 80, 260), g.uniform(-70, 70, 260), g.uniform(24, 60, 260)))]; bk = collections.Counter(b for r in pool(_seen, items) for b in r); rep['backface'] = dict(rays=len(items)*300, hits=sum(bk.values()), samples=[[*np.round(Ph[i].mean(0), 2).tolist(), Mh[i], c] for i, c in bk.most_common(full)])
    # 悬空：先按共用顶点分块，再把贴着的块连起来，和地面连不上的就是悬空
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components as cc
    u, inv = np.unique(np.round(Ph.reshape(-1, 3), 3), axis=0, return_inverse=True); t = inv.reshape(-1, 3); m = len(u); _, lab = cc(coo_matrix((np.ones(len(t)*2), (np.r_[t[:, 0], t[:, 1]], np.r_[t[:, 1], t[:, 2]])), (m, m)), directed=False); comp = lab[t[:, 0]]; k = comp.max()+1; _G['comp'] = comp; S = {}
    order = np.argsort(comp, kind='stable'); cut = np.searchsorted(comp[order], np.arange(k+1)); items = []
    for c in range(k):
        T = order[cut[c]:cut[c+1]]; q = Ph[T]; pts = np.concatenate([q.reshape(-1, 3), q.mean(1), (q[:, 0]+q[:, 1])/2, (q[:, 1]+q[:, 2])/2, (q[:, 2]+q[:, 0])/2])
        if len(pts) > 90: pts = pts[np.linspace(0, len(pts)-1, 90).astype(int)]
        items += [(c, tuple(p)) for p in pts.tolist()]
    def join(E): e = np.array(sorted(E)).reshape(-1, 2); return cc(coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), (k, k)), directed=False)[1]
    E = set().union(*pool(_touch, items, 128)); size = np.bincount(comp, minlength=k); grp = join(E); far = np.nonzero(grp != np.bincount(grp, size).argmax())[0]; items = []
    for c in far:                       # 剩下的沿每条棱每 3 厘米再查一遍
        q = Ph[order[cut[c]:cut[c+1]]]; A0, B0 = q.reshape(-1, 3), q[:, [1, 2, 0]].reshape(-1, 3); n = np.clip(np.ceil(np.linalg.norm(B0-A0, axis=1)/.03), 1, 240).astype(int); i = np.repeat(np.arange(len(n)), n); t = np.concatenate([np.arange(m)/m for m in n]); pts = A0[i]+(B0-A0)[i]*t[:, None]
        if len(pts) > 6000: pts = pts[np.linspace(0, len(pts)-1, 6000).astype(int)]
        items += [(int(c), tuple(p)) for p in pts.tolist()]
    E |= set().union(*pool(_touch, items, 128)); grp = join(E); fl = np.nonzero(grp != np.bincount(grp, size).argmax())[0]; big = collections.defaultdict(list); [big[grp[c]].append(c) for c in fl]; rows = []; far = set(fl.tolist()); mainf = np.array([c not in far for c in comp]); bm = bvh(Ph[mainf])
    while True:                         # 细枝从大面当中穿过去、离棱都远的，用真正的相交再认一遍
        ok = [k for k, cs in big.items() if bvh(Ph[np.concatenate([order[cut[c]:cut[c+1]] for c in cs])]).overlap(bm)]
        if not ok: break
        for k in ok: mainf |= np.isin(comp, big.pop(k))
        bm = bvh(Ph[mainf])
    for cs in big.values():
        T = np.concatenate([order[cut[c]:cut[c+1]] for c in cs]); q = Ph[T].reshape(-1, 3); lo, hi = q.min(0), q.max(0); pts = np.concatenate([q, Ph[T].mean(1)]); gap = min(bm.find_nearest(tuple(p))[3] for p in pts[:: max(1, len(pts)//600)].tolist()); rows.append(dict(at=np.round((lo+hi)/2, 2).tolist(), size=np.round(hi-lo, 2).tolist(), gap=round(gap, 3), tris=len(T), mat=str(Mh[T[0]])))
    rows.sort(key=lambda r: -r['gap']); rep['floating'] = dict(components=int(k), floating_groups=len(rows), samples=rows[:full]); _G.clear()


def run(expect=None, geo=True):
    rep = {'key': KEY, 'fbx': {}}; mats = json.loads((OUT/'materials.json').read_text(encoding='utf-8')); L = json.loads((OUT/'layout.json').read_text(encoding='utf-8')); err = []; data = {}
    lim = {'': 400000, '_col': 8000, '_far': 6000}
    for s, mx in lim.items():
        f = OUT/f'{KEY}{s}.fbx'; R, info = load(f); data[s] = R; tri = sum(d['tris'] for d in R.values()); P = np.concatenate([d['P'].reshape(-1, 3) for d in R.values()]); r = dict(mb=round(f.stat().st_size/1e6, 2), objects=len(R), triangles=tri, limit=mx, bounds_unity=dict(min=[round(float(v), 3) for v in P.min(0)[[0, 2, 1]]], max=[round(float(v), 3) for v in P.max(0)[[0, 2, 1]]]), root=info['root'], materials=sorted({m for d in R.values() for m in d['mats'] if m})); rep['fbx'][f.name] = r
        if tri > mx: err.append(f'{f.name} 超面数')
        loc, r['fbx_version'], r['axis_units'] = local(f); bad_t = [n for n, t in loc.items() if max(abs(v) for v in t['Lcl Rotation']) > 1e-4 or max(abs(v-1) for v in t['Lcl Scaling']) > 1e-5 or (n[:2] != 'A_' and max(abs(v) for v in t['Lcl Translation']) > 1e-6)]; r['identity_transforms'] = not bad_t
        if info['root'] != [KEY+s]: err.append(f'{f.name} 根节点不对 {info}')
        err += [f'{f.name} {n} 变换没应用 {loc[n]}' for n in bad_t]
        err += [f'{n} 材质不在 materials.json: {m}' for n, d in R.items() for m in d['mats'] if m not in mats]; err += [f'{n} 没三角化' for n, d in R.items() if not d['tri_only']]; err += [f'{n} 没挂在根下' for n, d in R.items() if d['parent'] != KEY+s]
        if s != '_col': err += [f'{n} 缺 UV 或顶点色' for n, d in R.items() if not d['uv'] or d['color'] != ['Col']]; r['ao_range'] = [round(float(min(d['C'][..., 0].min() for d in R.values())), 3), round(float(max(d['C'][..., 0].max() for d in R.values())), 3)]; r['alpha_one'] = all(d['C'][..., 3].min() > .999 for d in R.values()); r['uv_nan'] = any(not np.isfinite(d['U']).all() for d in R.values())
        if s == '': r['slots_max'] = max(len(d['mats']) for d in R.values()); err += [f"{n} 材质槽 {len(d['mats'])}" for n, d in R.items() if len(d['mats']) > 12]; r['chunks'] = {n: d['tris'] for n, d in R.items() if n[0] == 'V'}; r['animated'] = {n: dict(tris=d['tris'], pivot_unity=[round(d['origin'][i], 3) for i in (0, 2, 1)]) for n, d in R.items() if n[0] == 'A'}
        if expect and s in expect:
            e = expect[s]; err += [f'{f.name} 物体数不符'] if set(e['tris']) != set(R) else []; err += [f"{n} 面数 {R[n]['tris']} 应为 {t}" for n, t in e['tris'].items() if n in R and R[n]['tris'] != t]; d = float(np.abs(np.r_[P.min(0)-e['min'], P.max(0)-e['max']]).max()); r['bounds_error_m'] = round(d, 5); err += [f'{f.name} 坐标误差 {d}'] if d > .001 else []
            if 'nrm' in e: k = {n: float(np.abs(np.sort(R[n]['N'].reshape(-1, 3).sum(0))-np.sort(v)).max()/max(1, R[n]['tris'])) for n, v in e['nrm'].items() if n in R}; r['normal_drift'] = round(max(k.values()), 5)
    names = set(data['']); err += [f"mover 找不到物体 {m['object']}" for m in L['movers'] if m['object'] not in names]; err += [f'活动件没有 mover: {n}' for n in names if n[0] == 'A' and n not in {m['object'] for m in L['movers']}]
    tx = {}; 
    for t in sorted((OUT/'tex').glob('*.png')): w, h = Image.open(t).size; tx[t.name] = dict(size=[w, h], kb=round(t.stat().st_size/1024)); err += [f'{t.name} 尺寸不合规 {w}×{h}'] if w > 2048 or h > 2048 or w & (w-1) or h & (h-1) else []
    mb = sum(v['kb'] for v in tx.values())/1024; rep['textures'] = dict(total_mb=round(mb, 2), files=tx); err += ['贴图超过 12 MB'] if mb > 12 else []; err += [f"贴图不存在 {m['tex']}" for m in mats.values() if m['tex'] not in tx]
    bad, miss, R, xs, ys = layout(L, data['_col'], rep); err += bad+[f'走不到 {m}' for m in miss]; c = rep['layout']['counts']; err += [f'{k} 数量不够 {c[k]}<{n}' for k, n in (('stands', 25), ('spots', 12)) if c[k] < n]; err += ['没有 wifi 信标位'] if not any(s['kind'] == 'wifi' for s in L['spots']) else []; err += [f'缺出生点 {k}' for k in ('gate', 'rooftop', 'courtyard') if k not in {s['id'] for s in L['spawns']}]; err += [f'缺门 {k}' for k in ('library', 'corridor_2f', 'infirmary', 'rooftop') if k not in {s['id'] for s in L['doors']}]
    if rep['reach']['one_way_drop_cells'] > 0: err.append(f"有 {rep['reach']['one_way_drop_cells']} 格掉下去上不来")
    c, rep['walk_footing'] = footing(L, data['_col']); err += c
    c = clash(data[''], L['props']); rep['prop_clash'] = c; err += c
    if geo: geometry(data[''], mats, R, xs, ys, rep)
    rep['errors'] = err; rep['passed'] = not err; return rep


if __name__ == '__main__':
    r = run(); (HERE/'report.json').write_text(json.dumps(r, ensure_ascii=False, indent=1)+'\n', encoding='utf-8'); print(json.dumps(r, ensure_ascii=False, indent=1))
