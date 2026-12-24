"""验收：重新导入 FBX，核对规格里的每一条，写 report.json。"""
import glob, hashlib, json, math, os, time
import numpy as np
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from PIL import Image
import bl, copl, plan, walk
from layout import SIZE
from nav import Nav

LIMIT = dict(oldtown=300000, oldtown_col=8000, oldtown_far=6000)


def load(path):
    """导回空场景，把 180 度转回来，返回 {对象: 数组} 和结构信息。"""
    bl.reset(); bpy.ops.import_scene.fbx(filepath=path, use_custom_normals=True); bpy.context.view_layer.update(); R = np.diag([-1., -1., 1.]); O, bad = {}, []; roots = [o for o in bpy.data.objects if o.parent is None]
    AX = np.array([[1, 0, 0, 0], [0, 0, -1, 0], [0, 1, 0, 0], [0, 0, 0, 1]], float)       # 导回 Blender 时整棵树只多一个 Y 朝上到 Z 朝上的换轴
    if len(roots) != 1 or roots[0].type != 'EMPTY' or np.abs(np.array(roots[0].matrix_world) - AX).max() > 1e-4: bad.append('根节点不是原点处的唯一 Empty')
    for o in bpy.data.objects:
        if o.type != 'MESH': continue
        me = o.data; m = np.array(o.matrix_world); n, k = len(me.vertices), len(me.polygons); v = np.empty(n * 3, np.float32); me.vertices.foreach_get('co', v); lt = np.empty(k, int); me.polygons.foreach_get('loop_total', lt); mi = np.empty(k, int); me.polygons.foreach_get('material_index', mi)
        if (lt != 3).any(): bad.append(f'{o.name} 有非三角面')
        if np.abs(np.array(o.matrix_local)[:3, :3] - np.eye(3)).max() > 1e-4: bad.append(f'{o.name} 变换没应用')
        if o.parent != roots[0]: bad.append(f'{o.name} 没直接挂在根下')
        f = np.empty(len(me.loops), int); me.loops.foreach_get('vertex_index', f); d = dict(V=(v.reshape(-1, 3) @ m[:3, :3].T + m[:3, 3]) @ R, F=f.reshape(-1, 3), MI=mi, mats=[s.material.name for s in o.material_slots if s.material], pivot=(R @ m[:3, 3]), uv=[u.name for u in me.uv_layers], col=[c.name for c in me.color_attributes])
        if me.uv_layers: u = np.empty(len(me.loops) * 2, np.float32); me.uv_layers[0].data.foreach_get('uv', u); d['UV'] = u.reshape(-1, 3, 2)
        if me.color_attributes: c = np.empty(len(me.loops) * 4, np.float32); me.color_attributes[0].data.foreach_get('color_srgb', c); d['C'] = c.reshape(-1, 3, 4)
        O[o.name] = d
    return O, bad


def merge(O, ok=lambda n: True): L = [d for n, d in O.items() if ok(n)]; k = np.cumsum([0] + [len(d['V']) for d in L]); return np.vstack([d['V'] for d in L]), np.vstack([d['F'] + i for d, i in zip(L, k)])


def inside(bvh, p):
    """从一点朝八方看：先碰到的都是背面，就是在实体里面。"""
    n = b = 0
    for a in np.arange(8) * math.pi / 4 + .2:
        d = Vector((math.cos(a), math.sin(a), 0)); h, nr, _, _ = bvh.ray_cast(Vector(p), d, 60)
        if h is not None: n += 1; b += nr.dot(d) > 0
    return n > 0 and b >= max(5, n - 1)


def keep(T, c, h, yaw=0., half=None, r=None, wall=9.):
    """一处要空着的地方：附近的近景面按 1.5 厘米撒点，数落在里面的点；圆形的另给离中心最近的东西有多远。"""
    t = math.radians(yaw); R_ = np.array([[math.cos(t), math.sin(t)], [-math.sin(t), math.cos(t)]]); w = r or max(half); lo, hi = np.array([*(np.array(c[:2]) - w * 1.5), c[2] + .01]), np.array([*(np.array(c[:2]) + w * 1.5), c[2] + h]); n, near = 0, 9.
    for a, b, d in T[(T.max(1) > lo).all(1) & (T.min(1) < hi).all(1)]:
        k = int(min(400, max(np.linalg.norm(b - a), np.linalg.norm(d - a), np.linalg.norm(d - b)) / .015)) + 2; u, v = np.meshgrid(np.linspace(0, 1, k), np.linspace(0, 1, k)); s = u + v <= 1 + 1e-9; q = a + u[s][:, None] * (b - a) + v[s][:, None] * (d - a); q = q[(q[:, 2] > lo[2]) & (q[:, 2] < hi[2])]
        if not len(q): continue
        e = (q[:, :2] - c[:2]) @ R_; e = e[e[:, 0] < wall]
        if len(e): near = min(near, float(np.linalg.norm(e, axis=1).min())); n += int((np.linalg.norm(e, axis=1) < r).sum() if r else (np.abs(e) < half).all(1).sum())
    return n, round(near, 2)


def mouth(bvh, m):
    """口子净宽：边界往里 0–3 米，每 0.1 米在三个高度往两侧量，取最窄。"""
    k = 1 if m[0] else 0; o = []
    for d in np.arange(.05, 3, .1):
        for e in (.3, .9, 1.5):
            p = [0., 0., .12 + e]; p[1 - k] = m[1 - k] - np.sign(m[1 - k]) * d; r = [bvh.ray_cast(Vector(p), Vector([s if t == k else 0. for t in range(3)]), 9)[3] for s in (-1, 1)]; o.append(sum(9 if x is None else x for x in r))
    return round(float(min(o)), 2)


def run(art, game, twin=None):
    t0 = time.time(); J = json.load(open(f'{game}/layout.json')); M = json.load(open(f'{game}/materials.json')); rep = dict(key='oldtown'); fail = []; ck = lambda ok, msg: ok or fail.append(msg); B = lambda p: np.array([p[0], p[2], p[1]], float)
    # —— FBX
    A = {}; fb = rep['fbx'] = {}
    for n in LIMIT:
        O, bad = load(f'{game}/{n}.fbx'); A[n] = O; [ck(False, f'{n}: {b}') for b in bad]; V, F = merge(O); nt = len(F); mats = sorted({m for d in O.values() for m in d['mats']}); a = np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1)
        fb[n] = dict(triangles=nt, limit=LIMIT[n], objects=len(O), max_slots=max(len(d['mats']) for d in O.values()), bounds_blender=[np.round(V.min(0), 3).tolist(), np.round(V.max(0), 3).tolist()], degenerate=int((a < 1e-9).sum()), bytes=os.path.getsize(f'{game}/{n}.fbx')); ck(nt <= LIMIT[n], f'{n} 面数超限 {nt}'); ck(all(m in M for m in mats), f'{n} 有不在表里的材质'); ck(fb[n]['max_slots'] <= 12, f'{n} 材质槽超过 12')
        if n != 'oldtown_col':
            for o, d in O.items(): ck('UV' in d and np.isfinite(d['UV']).all(), f'{n}/{o} 没有 UV'); ck(d['col'][:1] == ['Col'], f'{n}/{o} 没有顶点色 Col'); ck(len(d['mats']) == d['MI'].max() + 1, f'{n}/{o} 有空材质槽')
            C = np.concatenate([d['C'].reshape(-1, 4) for d in O.values()]); mt = np.concatenate([np.array(d['mats'])[d['MI']] for d in O.values()]).repeat(3); wd = np.isin(mt, ['M_OT_Leaf']) ; fb[n].update(ao_range=[round(float(C[:, 0].min()), 3), round(float(C[:, 0].max()), 3)], ao_mean=round(float(C[:, 0].mean()), 3), wind_corners=int((C[:, 1] > .01).sum()), alpha_min=float(C[:, 3].min()), materials=mats)
        if n == 'oldtown': rep['blocks'] = {o: dict(triangles=len(d['F']), slots=len(d['mats']), size=np.round(np.ptp(d['V'], 0), 1).tolist()) for o, d in O.items() if o[:2] == 'V_'}; rep['moving'] = {o: dict(triangles=len(d['F']), pivot_unity=[round(float(d['pivot'][i]), 3) for i in (0, 2, 1)]) for o, d in O.items() if o[:2] == 'A_'}; lim = np.abs(V[:, :2]).max(); ck(lim < 75.2, f'出界 {lim:.2f}')
    ck(set(m['object'] for m in J['movers']) <= set(rep['moving']), '有 mover 找不到对象'); ck('C_static' in A['oldtown_col'], '缺 C_static')
    # —— 共面重叠
    al, vi, worst = copl.shown(A['oldtown'], M, f'{game}/tex'); rep['coplanar'] = dict(same_plane_m2=round(al, 2), flicker_m2=round(vi, 2), worst=worst); ck(vi < 1., f'会闪的共面重叠 {vi:.2f} 平方米')
    # —— 贴图
    tx = rep['textures'] = {}; tot = 0
    for p in sorted(glob.glob(f'{game}/tex/*.png')): w, h = Image.open(p).size; b = os.path.getsize(p); tot += b; tx[os.path.basename(p)] = [w, h, b]; ck(w & (w - 1) == 0 and h & (h - 1) == 0 and max(w, h) <= 2048, f'{p} 尺寸不合规')
    rep['texture_bytes'] = tot; ck(tot <= 12 * 1024 * 1024, '贴图超过 12 MB'); ck({m['tex'] for m in M.values() if m.get('tex')} == set(tx), '贴图和材质表对不上'); ck({m['kind'] for m in M.values()} <= {'opaque', 'ground', 'cutout', 'glass', 'window', 'sign', 'lamp', 'water'}, '材质 kind 不对'); bp = f'{art}/oldtown.blend'; rep['blend_bytes'] = os.path.getsize(bp); ck(rep['blend_bytes'] <= 20 * 1024 * 1024, '.blend 超过 20 MB')
    # —— 布局点
    V, F = merge(A['oldtown_col'], lambda n: n == 'C_static'); bvh = BVHTree.FromPolygons(V.tolist(), F.tolist(), all_triangles=True); pts = []
    for k in ('spawns', 'doors', 'spots', 'stands'): pts += [(k, p.get('id') or f'{k}{i}', B(p['pos']), p.get('pose') == 'sit' or p.get('kind') == 'sit') for i, p in enumerate(J[k])]
    off, ins, tight = [], [], []
    for k, i, p, sit in pts:
        h, nr, _, d = bvh.ray_cast(Vector((*p[:2], p[2] + .35)), Vector((0, 0, -1)), 6); z = None if h is None else p[2] - h.z
        if z is None or not ((-.06 < z < .75) if sit else abs(z) < .06 or i[:4] == 'cat_' and abs(z) < .15): off.append([k, i, np.round(p, 2).tolist(), None if z is None else round(z, 2)])
        if inside(bvh, (*p[:2], p[2] + .9)): ins.append([k, i, np.round(p, 2).tolist()])
        elif not sit and k != 'doors':
            r = min((bvh.find_nearest(Vector((*p[:2], p[2] + e)), .22)[3] or 9) for e in (.5, 1.0, 1.5))
            if r < .15: tight.append([k, i, np.round(p, 2).tolist(), round(r, 2)])
    rep['points'] = dict(spawns=len(J['spawns']), doors=len(J['doors']), spots=len(J['spots']), stands=len(J['stands']), stalls=sum(s['kind'] == 'stall' for s in J['spots']), wifi=sum(s['kind'] == 'wifi' for s in J['spots']), off_ground=off, inside_collision=ins, touching_collision=tight); ck(not off, f'{len(off)} 个点不在地面'); ck(not ins, f'{len(ins)} 个点在碰撞体里'); ck(not tight, f'{len(tight)} 个点贴着碰撞体'); ck(len(J['stands']) >= 25 and len(J['spots']) >= 12 and rep['points']['wifi'] >= 1, '站位或点数不够'); ck(rep['points']['stalls'] >= 14, '摊位不够'); ck({p['id'] for p in J['props']} <= set(SIZE), '有未知公共道具')
    # —— 可达性
    bx = walk.prop_boxes([(p['id'], B(p['pos']), p['yaw'], p['scale']) for p in J['props']]); sd = next(B(s['pos']) for s in J['spawns'] if s['id'] == 'plaza'); nv = Nav(V, F, [sd], extra=bx); nv.clear(); far = {}
    tgt = [('口子', k, np.array([*m, .12]), .5) for k, m in walk.MOUTH.items()] + [('门', d['id'], B(d['pos']), .75) for d in J['doors']] + [('点', s['id'], B(s['pos']), 1.3 if s['kind'] == 'sit' else .95) for s in J['spots']] + [('出生', s['id'], B(s['pos']), .4) for s in J['spawns']] + [('站位', str(i), B(s['pos']), 2.2 if s['pose'] in ('work', 'sit') else 1.2) for i, s in enumerate(J['stands'])]
    for k, i, p, r in tgt:
        d, z = nv.gap(p)
        if d > r: far.setdefault(k, []).append([i, np.round(p, 2).tolist(), round(d, 2)])
    q = nv.P[nv.ok]; edge = q[(np.abs(q[:, :2]) > 72.6).any(1)]; leak = [np.round(p, 2).tolist() for p in edge if min(p[0], p[1]) < -72.6 and not any(abs(p[0] - m[0]) < 5.2 and abs(p[1] - m[1]) < 5.2 for m in walk.MOUTH.values())]; mw = {k: mouth(nv.bvh, m) for k, m in walk.MOUTH.items()}
    rep['reach'] = dict(radius=.4, cells=int(nv.ok.sum()), area_m2=round(float(nv.ok.sum()) * .0625, 1), unreachable=far, leaks=leak[:20], leak_count=len(leak), mouth_clear_width=mw); ck(not far, f'走不到：{ {k: len(v) for k, v in far.items()} }'); ck(not leak, f'边界漏了 {len(leak)} 格'); ck(min(mw.values()) >= 6, f'口子净宽不够 {mw}')
    # —— 路网
    N = np.array([B(p) for p in J['walk']['nodes']]); E = J['walk']['edges']; g = {i: set() for i in range(len(N))}; blocked = []
    for a, b, w in E:
        g[a].add(b); g[b].add(a); s = np.array([.9975 if abs(v) > 72.9 else 1. for v in N[a][:2]] + [1.]), np.array([.9975 if abs(v) > 72.9 else 1. for v in N[b][:2]] + [1.])
        if nv.seg(N[a] * s[0], N[b] * s[1]) <= 0: blocked.append([a, b])
    seen = {0}; st = [0]
    while st:
        for j in g[st.pop()] - seen: seen.add(j); st.append(j)
    ends = {k: bool((np.linalg.norm(N[:, :2] - np.array(m), axis=1) < .01).any()) for k, m in walk.MOUTH.items()}; rep['walk'] = dict(nodes=len(N), edges=len(E), connected=len(seen) == len(N), mouths=ends, blocked=blocked, width=[min(e[2] for e in E), max(e[2] for e in E)]); ck(len(seen) == len(N), '路网不连通'); ck(all(ends.values()), '路网没接到口子'); ck(not blocked, f'{len(blocked)} 条边走不通')
    # —— wifi 空地
    for s in J['spots']:
        if s['kind'] == 'wifi': p = B(s['pos']); d = bvh.find_nearest(Vector((*p[:2], p[2] + 1.)))[3]; dp = min([float(np.linalg.norm(b[0][:4, :2].mean(0) - p[:2])) for b in bx] or [9]); rep['wifi_clear_radius'] = round(min(d, dp), 2); ck(min(d, dp) >= 1., 'wifi 信标周围不够空')
    # —— 剧情要用的空处：里面不许有东西，底面高度要对得上
    KV, KF = merge(A['oldtown']); KT = KV[KF]; kb = BVHTree.FromPolygons(KV.tolist(), KF.tolist(), all_triangles=True); kc = rep['kept_clear'] = {}
    for k, s in plan.KEEP.items():
        n, near = keep(KT, **s); f = kb.ray_cast(Vector((*s['c'][:2], s['c'][2] + s['h'] * .9)), Vector((0, 0, -1)), 3)[0]; z = None if f is None else round(f.z, 3); kc[k] = dict(center_unity=[s['c'][0], s['c'][2], s['c'][1]], hits=n, nearest=near, floor=z); ck(n == 0, f'{k} 里有东西 {n}'); ck(z is not None and abs(z - s['c'][2]) < .02, f'{k} 底面高度不对 {z}')
    # —— 重跑比对
    fs = sorted(glob.glob(f'{game}/*.*') + glob.glob(f'{game}/tex/*.png')); H = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); rep['sha256'] = {os.path.relpath(p, game): H(p) for p in fs}
    if twin: other = {n: H(f'{twin}/game/{n}') if os.path.exists(f'{twin}/game/{n}') else None for n in rep['sha256']}; diff = [n for n in other if other[n] != rep['sha256'][n]]; rep['rebuild'] = dict(identical=not diff, different=diff); ck(not diff, f'重跑不一致 {diff}')
    rep['passed'] = not fail; rep['failures'] = fail; json.dump(rep, open(f'{art}/report.json', 'w'), ensure_ascii=False, indent=1); print('验收', '通过' if not fail else fail, round(time.time() - t0, 1), '秒')
