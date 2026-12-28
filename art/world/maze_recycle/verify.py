"""验收：python verify.py [--repro]。结果写 report.json，任何一条不过就以非零码退出。
  网格   直接解析 FBX 二进制（按 Unity 的读法换算坐标），再用 Blender 重新导入一次，与 .blend 里的原件逐顶点对照
  可达   把碰撞体摊到 0.2 米网格上，0.4 米半径的人从出生点洪水填充；照解谜顺序真的去够开关、挪活动件
  机关   plan.explore 全状态搜索：最短解、有没有会卡死的状态、近路全开的用时
  --repro  再从零跑一遍 build.py，逐文件比对哈希"""
import bpy
import sys, json, math, struct, zlib, hashlib, pathlib, time, subprocess, tempfile, os
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree
HERE = pathlib.Path(__file__).resolve().parent; sys.path.insert(0, str(HERE))
import plan as PL
KEY = PL.KEY; OUT = HERE.parents[2]/'game/Assets/SystemPrompt/Resources/World'/KEY
T0 = time.time(); REP = {'key': KEY}; BAD = []
def say(*a): print(f'[{time.time()-T0:5.1f}s]', *a, flush=True)
def need(ok, what):
    if not ok: BAD.append(what); say('✗', what)
    return bool(ok)

# ───────────────────────── FBX 二进制 ─────────────────────────
def fbx(path):
    b = path.read_bytes(); assert b[:18] == b'Kaydara FBX Binary'; big = struct.unpack('<I', b[23:27])[0] >= 7500; H = struct.Struct('<QQQ' if big else '<III')
    def node(o):
        end, n, _ = H.unpack_from(b, o); o += H.size; k = b[o]; name = b[o+1:o+1+k].decode(); o += 1+k; pr, kids = [], []
        if not end: return None, o
        for _ in range(n):
            t = chr(b[o]); o += 1
            if t in 'YCIFDL': f = {'Y': '<h', 'C': '<?', 'I': '<i', 'F': '<f', 'D': '<d', 'L': '<q'}[t]; pr.append(struct.unpack_from(f, b, o)[0]); o += struct.calcsize(f)
            elif t in 'SR': k = struct.unpack_from('<I', b, o)[0]; pr.append(b[o+4:o+4+k]); o += 4+k
            else:
                c, e, k = struct.unpack_from('<III', b, o); d = b[o+12:o+12+k]; pr.append(np.frombuffer(zlib.decompress(d) if e else d, {'f': '<f4', 'd': '<f8', 'l': '<i8', 'i': '<i4', 'b': '?', 'c': 'u1'}[t])); o += 12+k
        while o < end:
            c, o = node(o)
            if c: kids.append(c)
        return (name, pr, kids), end
    o = 27; top = {}
    while True:
        c, o = node(o)
        if c is None: break
        top[c[0]] = c
    return top
def kid(n, name): return next((c for c in n[2] if c[0] == name), None)
def props(n): return {p[1][0].decode(): p[1][4:] for p in (kid(n, 'Properties70') or (0, 0, []))[2]}
def meshes(path):
    """对象名 → 顶点（Unity 世界坐标）、三角、材质名、有没有 UV 和顶点色。Unity 读 FBX 时把 X 取反、三角绕向一并翻转。"""
    t = fbx(path); ob = t['Objects'][2]; unit = props(t['GlobalSettings'])['UnitScaleFactor'][0]/100; nm = lambda n: n[1][1].split(b'\x00')[0].decode()
    models = {n[1][0]: n for n in ob if n[0] == 'Model'}; geos = {n[1][0]: n for n in ob if n[0] == 'Geometry'}; mats = {n[1][0]: nm(n) for n in ob if n[0] == 'Material'}
    up, down = {}, {}
    for c in t['Connections'][2]: up[c[1][1]] = c[1][2]; down.setdefault(c[1][2], []).append(c[1][1])
    out, roots = {}, []
    for i, m in models.items():
        p = props(m); tr = np.array(p.get('Lcl Translation', (0, 0, 0)), float); clean = all(np.allclose(p.get(k, d), d, atol=1e-6) for k, d in (('Lcl Rotation', (0, 0, 0)), ('Lcl Scaling', (1, 1, 1)))); par = up.get(i, 0)
        if par == 0: roots.append((nm(m), tr.tolist(), clean)); continue
        g = next((geos[c] for c in down[i] if c in geos), None); v = kid(g, 'Vertices')[1][0].reshape(-1, 3); ix = kid(g, 'PolygonVertexIndex')[1][0]; tri = len(ix) % 3 == 0 and (ix[2::3] < 0).all() and (ix[0::3] >= 0).all(); f = ix.copy(); f[f < 0] = ~f[f < 0]
        ms = [mats[c] for c in down[i] if c in mats]; mi = kid(g, 'LayerElementMaterial'); uv = kid(g, 'LayerElementUV'); co = kid(g, 'LayerElementColor'); k = np.array([-1, 1, 1])*unit; r = dict(v=(v+tr)*k, f=f.reshape(-1, 3)[:, ::-1] if tri else None, o=tr*k, tri=bool(tri), clean=clean, root=nm(models[par]) if par in models else None, mats=ms, uv=uv is not None, col=nm_(co) if co else None)
        if uv is not None: u = kid(uv, 'UV')[1][0].reshape(-1, 2); w = kid(uv, 'UVIndex'); r['uvv'] = u[w[1][0]] if w else u
        if co: c = kid(co, 'Colors')[1][0].reshape(-1, 4); w = kid(co, 'ColorIndex'); r['cv'] = c[w[1][0]] if w else c
        if mi: r['mi'] = kid(mi, 'Materials')[1][0]
        out[nm(m)] = r
    return out, roots
def nm_(n): return kid(n, 'Name')[1][0].decode()

# ───────────────────────── 一、网格 ─────────────────────────
def check_meshes(M, C, roots, mat, L):
    r = {}; vis = {k: m for k, m in M.items()}; tri = {k: len(m['f']) for k, m in M.items()}; ch = {k: v for k, v in tri.items() if k[0] == 'V'}
    r['三角面'] = sum(tri.values()); r['分块'] = ch; r['活动件'] = {k: v for k, v in tri.items() if k[0] == 'A'}; r['碰撞面'] = sum(len(m['f']) for m in C.values()); r['碰撞对象'] = sorted(C)
    need(r['三角面'] <= 350000, '三角面超过 35 万'); need(r['碰撞面'] <= 8000, '碰撞体超过 8000 面')
    need(all(x[0] in (KEY, KEY+'_col') and np.allclose(x[1], 0) and x[2] for x in roots) and len(roots) == 2, '每个 FBX 要有且只有一个原点处的根')
    for k, m in {**M, **C}.items(): need(m['tri'], f'{k} 没有三角化'); need(m['clean'], f'{k} 变换没有应用')
    for k, m in M.items():
        need(k[0] == 'A' or (k[:2] == 'V_' and len(k.split('_')) == 3), f'对象名 {k}'); need(k[0] == 'A' or np.allclose(m['o'], 0), f'{k} 原点不在 0'); need(len(m['mats']) <= 12, f'{k} 材质槽 {len(m["mats"])}'); need(set(m['mats']) <= set(mat), f'{k} 材质不在表里'); need(m['uv'], f'{k} 没有 UV'); need(m['col'] == 'Col', f'{k} 顶点色名 {m["col"]}')
        need(np.isfinite(m['v']).all() and np.isfinite(m['uvv']).all(), f'{k} 有坏数'); c = m['cv']; need(c[:, 0].min() > .5 and np.allclose(c[:, 3], 1), f'{k} 顶点色越界')
        e = m['v'][m['f']]; a = np.linalg.norm(np.cross(e[:, 1]-e[:, 0], e[:, 2]-e[:, 0]), axis=1); need((a < 1e-9).mean() < .002, f'{k} 退化三角 {(a < 1e-9).sum()}')
    r['材质槽最多'] = max(len(m['mats']) for m in M.values()); r['用到的材质'] = sorted({x for m in M.values() for x in m['mats']}); need(set(r['用到的材质']) == set(mat), '材质表里有没用到的材质')
    R_ = np.concatenate([m['cv'][:, 0] for m in M.values()]); r['环境光遮蔽 R 分位'] = {q: round(float(np.percentile(R_, q)), 2) for q in (1, 10, 50, 90)}
    A = np.concatenate([m['v'] for m in M.values()]); r['外形范围'] = [np.round(A.min(0), 2).tolist(), np.round(A.max(0), 2).tolist()]; need((A.max(0)-A.min(0))[[0, 2]].max() <= 140.01, '占地超过 140 米')
    need({k for k in M if k[0] == 'A'} == {m['object'] for m in L['movers']}, '活动件和 layout 对不上')
    need({'C_'+m['object'] for m in L['movers'] if 'collider' in m} | {'C_static'} == set(C), '碰撞体和 layout 对不上')
    need(all(o in M for s in L['switches'] for o in s['opens']), 'switches 里有不存在的对象'); return r

def check_import(M, C):
    """Blender 重新导入，与 .blend 原件逐顶点对照（导出时转了 180°）。"""
    bpy.ops.wm.open_mainfile(filepath=str(HERE/f'{KEY}.blend')); src = {}; rig = json.loads(bpy.context.scene['rig'])
    def grab(o): me = o.data; v = np.empty(len(me.vertices)*3); me.vertices.foreach_get('co', v); M4 = np.array(o.matrix_world if o.parent else o.matrix_basis); return v.reshape(-1, 3)@M4[:3, :3].T+M4[:3, 3], len(me.polygons)
    for o in bpy.data.objects:
        if o.type == 'MESH': src[o.name] = grab(o)
    worst = 0; r = {}
    for f in (KEY, KEY+'_col'):
        bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.wm.fbx_import(filepath=str(OUT/f'{f}.fbx')); bpy.context.view_layer.update(); n = 0; names = set()
        for o in bpy.data.objects:
            if o.type != 'MESH': continue
            v, t = grab(o); w, t0 = src[o.name]; names.add(o.name); n += t; need(t == t0 and len(v) == len(w), f'{o.name} 重新导入后面数不对 {t} {t0}'); d = np.abs(v*[-1, -1, 1]-w).max() if len(v) == len(w) else 9; worst = max(worst, float(d))
            if f == KEY: need({s.material.name for s in o.material_slots} == set(M[o.name]['mats']) and o.data.uv_layers and o.data.color_attributes.get('Col'), f'{o.name} 重新导入后缺材质、UV 或顶点色')
        need(names == {k for k in src if (k[0] == 'C') == (f != KEY)}, f'{f} 对象不齐'); r[f] = dict(对象=len(names), 三角面=n)
    need(worst < 2e-3, f'重新导入坐标偏差 {worst}'); r['最大坐标偏差_米'] = round(worst, 6)
    # 直接按 Unity 读法换算出来的坐标，也要等于「Blender (x,y,z) = Unity (x,z,y)」
    d = max(float(np.abs({**M, **C}[k]['v'][:, [0, 2, 1]]-w).max()) for k, (w, _) in src.items()); need(d < 2e-3, f'换算成 Unity 坐标后偏差 {d}'); r['Unity坐标最大偏差_米'] = round(d, 6)
    p = max(float(np.abs(M[k]['o'][[0, 2, 1]]-np.array(m['o'])).max()) for k, m in rig.items()); need(p < 1e-3, f'活动件原点偏差 {p}'); r['转轴最大偏差_米'] = round(p, 6); return r, rig

# ───────────────────────── 二、可达性 ─────────────────────────
CELL, R_MAN, STEP = .2, .4, .3; X0, Z0, NX, NZ, K = -70.0, -2.0, 700, 712, 4
def tri_split(v, f):
    t = v[f]; n = np.cross(t[:, 1]-t[:, 0], t[:, 2]-t[:, 0]); l = np.linalg.norm(n, axis=1); t, n = t[l > 1e-9], n[l > 1e-9]/l[l > 1e-9, None]; return t, n
def floors(H, t, n):
    """朝上的面写进高度层。左手系里算出来的外法线朝上也是 +y（三角绕向已按 Unity 翻过，这里取绝对值再用朝向过滤）。"""
    for q in t:
        x, y, z = q[:, 0], q[:, 1], q[:, 2]; i0, i1 = max(0, int((x.min()-X0)/CELL)), min(NX-1, int((x.max()-X0)/CELL)); j0, j1 = max(0, int((z.min()-Z0)/CELL)), min(NZ-1, int((z.max()-Z0)/CELL))
        if i1 < i0 or j1 < j0: continue
        gx, gz = np.meshgrid(X0+(np.arange(i0, i1+1)+.5)*CELL, Z0+(np.arange(j0, j1+1)+.5)*CELL, indexing='ij'); d = (z[1]-z[2])*(x[0]-x[2])+(x[2]-x[1])*(z[0]-z[2])
        if abs(d) < 1e-12: continue
        a = ((z[1]-z[2])*(gx-x[2])+(x[2]-x[1])*(gz-z[2]))/d; b = ((z[2]-z[0])*(gx-x[2])+(x[0]-x[2])*(gz-z[2]))/d; c = 1-a-b; ok = (a >= -1e-6) & (b >= -1e-6) & (c >= -1e-6)
        if not ok.any(): continue
        h = a*y[0]+b*y[1]+c*y[2]; sub = H[:, i0:i1+1, j0:j1+1]
        for k in range(K):
            s = sub[k]; same = ok & (np.abs(s-h) < .05); ok &= ~same; put = ok & np.isnan(s); s[put] = h[put]; ok &= ~put
            if not ok.any(): break
def samples(t, step=.1):
    """陡面 → 一串 (x, z, 低, 高) 竖条。"""
    out = []
    for q in t:
        p = q[:, [0, 2]]; e = [(0, 1), (1, 2), (2, 0)]; L = [np.linalg.norm(p[a]-p[b]) for a, b in e]; a, b = e[int(np.argmax(L))]; m = max(1, int(math.ceil(max(L)/step))); u = p[b]-p[a]; l2 = u@u
        s = np.array([(p[k]-p[a])@u/l2 if l2 > 1e-12 else 0 for k in range(3)]); T = (np.arange(m)+.5)/m; lo, hi = np.full(m, 1e9), np.full(m, -1e9)
        for i, j in e:
            s0, s1 = s[i], s[j]
            if abs(s1-s0) < 1e-9: continue
            w = (T-s0)/(s1-s0); k = (w >= -1e-9) & (w <= 1+1e-9); y = q[i, 1]+(q[j, 1]-q[i, 1])*w; lo[k] = np.minimum(lo[k], y[k]); hi[k] = np.maximum(hi[k], y[k])
        k = hi > lo-1e-9; out.append(np.stack([p[a, 0]+u[0]*T[k], p[a, 1]+u[1]*T[k], lo[k], hi[k]], 1))
    return np.concatenate(out) if out else np.zeros((0, 4))
OFF = [(i, j) for i in range(-3, 4) for j in range(-3, 4)]
def block(H, S, B):
    i, j = np.floor((S[:, 0]-X0)/CELL).astype(int), np.floor((S[:, 1]-Z0)/CELL).astype(int)
    for a, b in OFF:
        p, q = i+a, j+b; k = (p >= 0) & (p < NX) & (q >= 0) & (q < NZ); p, q, s = p[k], q[k], S[k]; near = (X0+(p+.5)*CELL-s[:, 0])**2+(Z0+(q+.5)*CELL-s[:, 1])**2 < R_MAN**2; p, q, s = p[near], q[near], s[near]
        for l in range(K):
            h = H[l, p, q]; hit = (s[:, 2] < h+1.7) & (s[:, 3] > h+STEP); B[l, p[hit], q[hit]] = True
def label(H, B):
    ok = ~np.isnan(H) & ~B; idx = np.full(H.shape, -1); idx[ok] = np.arange(ok.sum()); I, J = [], []
    for di, dj in ((1, 0), (0, 1), (1, 1), (1, -1)):
        a = (slice(None, -1) if di else slice(None), slice(None, -1) if dj == 1 else slice(1, None) if dj == -1 else slice(None)); b = (slice(1, None) if di else slice(None), slice(1, None) if dj == 1 else slice(None, -1) if dj == -1 else slice(None))
        for k in range(K):
            for l in range(K): m = ok[k][a] & ok[l][b]; m &= np.abs(np.where(m, H[k][a]-H[l][b], 9)) < STEP; I.append(idx[k][a][m]); J.append(idx[l][b][m])
    I, J = np.concatenate(I), np.concatenate(J); n = int(ok.sum()); _, lab = connected_components(coo_matrix((np.ones(len(I), np.int8), (I, J)), (n, n)), False); out = np.full(H.shape, -1); out[ok] = lab; return out
def move(v, m, t):
    """按 layout.movers 的说明（Unity 坐标）把顶点摆到 t。"""
    a = np.array(m['axis'], float)
    if m['kind'] == 'slide': return v+a*m['amount']*t
    th = math.radians(m['amount']*t); o = m['_o']; p = v-o; return o+p*math.cos(th)+np.cross(a, p)*math.sin(th)+np.outer(p@a, a)*(1-math.cos(th))

class World:
    def __init__(s, C, L):
        t, n = tri_split(C['C_static']['v'], C['C_static']['f']); up = n[:, 1] > .6; s.facing = [int((n[:, 1] > .6).sum()), int((n[:, 1] < -.6).sum())]; s.H = np.full((K, NX, NZ), np.nan); floors(s.H, t[up], n[up]); s.S = samples(t[np.abs(n[:, 1]) <= .6]); s.B = np.zeros(s.H.shape, bool); block(s.H, s.S, s.B)
        s.mv = {m['object']: m for m in L['movers']}; s.C = C
        for k, m in s.mv.items(): m['_o'] = C['C_'+k]['o'] if 'C_'+k in C else None
        # 公共道具：游戏里会自动加方盒碰撞
        from preview import PROP
        q = []
        for p in L['props']:
            w, d, h = PROP[p['id']]; a = math.radians(p['yaw']); r, f = np.array([math.cos(a), -math.sin(a)]), np.array([math.sin(a), math.cos(a)]); c = np.array([p['pos'][0], p['pos'][2]]); P = [c+r*x*w/2+f*y*d/2 for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
            for i in range(4): u, v = P[i], P[(i+1) % 4]; m = max(2, int(np.linalg.norm(v-u)/.1)); T = np.linspace(0, 1, m)[:, None]; q.append(np.concatenate([u+(v-u)*T, np.full((m, 1), p['pos'][1]), np.full((m, 1), p['pos'][1]+h)], 1))
        s.P = np.concatenate(q); s.BP = s.B.copy(); block(s.H, s.P, s.BP)
    def state(s, on):
        """on: 活动件名 → 0/1。返回 (高度层, 挡住, 连通标号, 全部障碍)。"""
        H, B, S = s.H.copy(), s.BP.copy(), [s.S, s.P]
        for k in s.C:
            if k == 'C_static': continue
            n = k[2:]; t, nn = tri_split(move(s.C[k]['v'], s.mv[n], on.get(n, 0)), s.C[k]['f'])
            if 'Bridge' in n or 'Stair' in n and 'Bar' not in n: H0 = H.copy(); floors(H, t[nn[:, 1] > .6], None); new = np.isnan(H0) & ~np.isnan(H)
            S.append(samples(t[np.abs(nn[:, 1]) <= .6]))
        A = np.concatenate(S); B = np.zeros(H.shape, bool); block(H, A, B); return H, B, label(H, B), A
    def cell(s, x, z): return min(NX-1, max(0, int((x-X0)/CELL))), min(NZ-1, max(0, int((z-Z0)/CELL)))
    def near(s, H, ok, p, rad):
        """离 p 不超过 rad、同一层高的可站格子到 p 的最近距离。"""
        i, j = s.cell(p[0], p[2]); k = int(rad/CELL)+1; a, b = slice(max(0, i-k), i+k+1), slice(max(0, j-k), j+k+1); q = np.argwhere(ok[:, a, b] & (np.abs(np.where(np.isnan(H[:, a, b]), 99, H[:, a, b])-p[1]) < .5))
        if not len(q): return 9.0
        return float(np.hypot(X0+(q[:, 1]+a.start+.5)*CELL-p[0], Z0+(q[:, 2]+b.start+.5)*CELL-p[2]).min())

def check_reach(C, L):
    r = {}; W = World(C, L); say('碰撞网格', W.facing); need(W.facing[1] == 0 or W.facing[0] > W.facing[1]*5, '地面碰撞面朝下'); sp = L['spawns'][0]['pos']; sw = {s['id']: s for s in L['switches']}; q = PL.explore(); on = {}; seen = np.zeros(W.H.shape, bool); HM = W.H; steps = []; leak = 0
    def look(tag, at):                                       # at：人这会儿站的地方（刚扳过的开关旁边）
        nonlocal seen, HM, leak
        H, B, lab, A = W.state(on); i, j = W.cell(at[0], at[2]); k = 7; a, b = slice(max(0, i-k), i+k+1), slice(max(0, j-k), j+k+1); q = np.argwhere((lab[:, a, b] >= 0) & (np.abs(np.where(np.isnan(H[:, a, b]), 99, H[:, a, b])-at[1]) < .5)); need(len(q), f'{tag} 旁边站不住'); q = q[np.argmin(np.hypot(X0+(q[:, 1]+a.start+.5)*CELL-at[0], Z0+(q[:, 2]+b.start+.5)*CELL-at[2]))]; l0 = lab[q[0], q[1]+a.start, q[2]+b.start]; ok = lab == l0; seen |= ok; HM = np.where(np.isnan(HM), H, HM)
        # 漏风：能站的格子旁边没有地面，附近又没有墙
        bad = 0; edge = []
        for di, dj in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            for k in range(K):
                p = np.argwhere(ok[k]); a, b = p[:, 0]+di, p[:, 1]+dj; h = H[k, p[:, 0], p[:, 1]]; nb = np.nanmin(np.abs(np.where(np.isnan(H[:, a, b]), 99, H[:, a, b])-h), 0); m = nb > STEP
                if m.any(): edge.append(np.stack([X0+(p[m, 0]+.5)*CELL, Z0+(p[m, 1]+.5)*CELL, h[m]], 1))
        if edge:
            e = np.unique(np.concatenate(edge), axis=0); T = cKDTree(A[:, :2])
            for x, z, h in e:
                near = A[T.query_ball_point((x, z), R_MAN+CELL*1.6)]
                if not ((near[:, 2] < h+1.7) & (near[:, 3] > h+STEP)).any(): bad += 1; WH.append((tag, round(x, 1), round(z, 1), round(h, 1)))
        leak += bad; return H, ok
    WH = []; H, ok = look('开局', sp); steps.append(dict(步='开局', 可站面积=round(float(ok.sum())*CELL**2)))
    for a in q['acts']:
        s = sw[a]; d = W.near(H, ok, s['pos'], 1.4); need(d < 1.3, f'按顺序走不到开关 {a}（{d:.2f}）')
        for o in s['opens']: on[o] = 1 if o in s.get('keepOpen', ()) or s['mode'] == 'once' else 1-on.get(o, 0)
        H, ok = look(a, s['pos']); steps.append(dict(步=s['name'], 够到距离=round(d, 2), 可站面积=round(float(ok.sum())*CELL**2)))
    b = L['boss']['pos']; need(W.near(H, ok, b, 1) < .5, '解完机关走不到头目厅')
    for s in sw.values():
        if s['id'] in q['acts']: continue
        d = W.near(H, ok, s['pos'], 1.4); need(d < 1.3, f'走不到近路开关 {s["id"]}'); on.update({o: 1 for o in s['opens']}); H, ok = look(s['id'], s['pos']); steps.append(dict(步=s['name'], 够到距离=round(d, 2), 可站面积=round(float(ok.sum())*CELL**2)))
    on['A_Diverter1'] = 1-on['A_Diverter1']; H, ok = look('道岔扳回', sw['sw_yard_lever']['pos']); steps.append(dict(步='道岔扳回', 可站面积=round(float(ok.sum())*CELL**2))); r['按解谜顺序实走'] = steps; r['漏缝格子'] = leak; need(leak == 0, f'碰撞体漏缝 {leak} {WH[:6]}')
    # 每个点：在地面上、不在碰撞体里、走得到
    Hall = np.where(np.isnan(W.H), HM, W.H); res = {}; tree = cKDTree(np.concatenate([W.S, W.P])[:, :2]); obs = np.concatenate([W.S, W.P])
    def floor_at(p): i, j = W.cell(p[0], p[2]); h = Hall[:, i, j]; return float(np.nanmin(np.abs(h-p[1]))) if not np.isnan(h).all() else 9.0
    def clear(p, own=0):
        d, k = tree.query((p[0], p[2]), 60); m = (obs[k, 2] < p[1]+1.7) & (obs[k, 3] > p[1]+STEP) & (d > own); return float(d[m].min()) if m.any() else 9.0
    groups = [('spawns', [x['pos'] for x in L['spawns']], .3, .4), ('doors', [x['pos'] for x in L['doors']], .5, .3), ('spots', [x['pos'] for x in L['spots']], .3, .4), ('chests', [x['pos'] for x in L['chests']], 1.3, .45), ('notes', [x['pos'] for x in L['notes']], 1.3, .2), ('switches', [x['pos'] for x in L['switches']], 1.3, .2), ('beacons', [x['pos'] for x in L['beacons']], 2.0, 0), ('walk', L['walk']['nodes'], .5, .4), ('boss', [b], .3, .4)]
    for g, pts, rad, cl in groups:
        f = [floor_at(p) for p in pts]; d = [W.near(Hall, seen, p, rad) for p in pts]; c = [clear(p) for p in pts]; bad = [i for i in range(len(pts)) if f[i] > .06 or d[i] > rad or c[i] < cl]
        res[g] = dict(数量=len(pts), 离地最大=round(max(f), 3), 最近可站格=round(max(d), 2), 离障碍最近=round(min(c), 2)); need(not bad, f'{g} 有点不合格 {[(i, pts[i], round(f[i], 2), round(d[i], 2), round(c[i], 2)) for i in bad[:6]]}')
    pr = []                                                  # 道具四角都在地面上、不插墙
    for p in L['props']:
        from preview import PROP
        w, d, h = PROP[p['id']]; a = math.radians(p['yaw']); rr, ff = np.array([math.cos(a), -math.sin(a)]), np.array([math.sin(a), math.cos(a)]); c = np.array([p['pos'][0], p['pos'][2]]); P = [c+rr*x*w/2+ff*y*d/2 for x in (-1, 0, 1) for y in (-1, 0, 1)]; fl = max(min(floor_at((q_[0]+u, p['pos'][1], q_[1]+v_)) for u in (-.1, .1) for v_ in (-.1, .1)) for q_ in P)
        in_ = [s_ for s_ in W.S[cKDTree(W.S[:, :2]).query_ball_point(c, math.hypot(w, d)/2)] if s_[2] < p['pos'][1]+h and s_[3] > p['pos'][1]+.05 and abs((s_[:2]-c)@rr) < w/2-.03 and abs((s_[:2]-c)@ff) < d/2-.03] if fl < .06 else [1]
        if fl > .06 or in_: pr.append((p['id'], p['pos'], round(fl, 2), len(in_)))
    res['props'] = dict(数量=len(L['props']), 不合格=len(pr)); need(not pr, f'道具悬空或插墙 {pr[:8]}'); r['点位'] = res; r['可站面积合计_平方米'] = round(float(seen.any(0).sum())*CELL**2)
    # 路网：连通、每条边沿线走得通、主路净宽
    n = len(L['walk']['nodes']); E = np.array([e[:2] for e in L['walk']['edges']]); c, _ = connected_components(coo_matrix((np.ones(len(E)), (E[:, 0], E[:, 1])), (n, n)), False); need(c == 1, f'路网断成 {c} 块'); P = np.array(L['walk']['nodes']); bad = []; stat = cKDTree(W.S[:, :2]); names = list(PL.walk()[0]); path = PL.explore()['path']; main = {tuple(sorted((names.index(a), names.index(b_)))) for a, b_ in zip(path, path[1:])}; wid = []; where = []
    for i, j, w in L['walk']['edges']:
        m = max(2, int(np.linalg.norm(P[i]-P[j])/.25)); T = np.linspace(0, 1, m)[:, None]; q_ = P[i]+(P[j]-P[i])*T; u = P[j]-P[i]; l = np.linalg.norm(u)
        for x in q_:
            a, b_ = W.cell(x[0], x[2])
            if not seen[:, a, b_].any() and W.near(np.where(np.isnan(Hall), 99, Hall), seen, (x[0], Hall[:, a, b_][~np.isnan(Hall[:, a, b_])].max() if (~np.isnan(Hall[:, a, b_])).any() else x[1], x[2]), .6) > .5: bad.append((names[i], names[j], np.round(x, 1).tolist())); break
        if tuple(sorted((i, j))) in main and l > 4:
            nr = np.array([-u[2], u[0]])/math.hypot(u[0], u[2])
            for x in q_[m//4:3*m//4+1]:                      # 向左右各探一次墙
                s_ = W.S[stat.query_ball_point((x[0], x[2]), 4.5)]; s_ = s_[(s_[:, 2] < x[1]+1.7) & (s_[:, 3] > x[1]+STEP)]; v = s_[:, :2]-x[[0, 2]]; al = np.abs(v@(u[[0, 2]]/math.hypot(u[0], u[2]))) < .15; d = v[al]@nr; a = d[d > 0].min() if (d > 0).any() else 4.5; b_ = -d[d < 0].max() if (d < 0).any() else 4.5; wid.append(a+b_); where.append((round(a+b_, 2), names[i], names[j], np.round(x, 1).tolist()))
    need(not bad, f'路网有边走不通 {bad[:8]}'); wid = np.array(wid); r['路网'] = dict(节点=n, 边=len(E), 连通块=int(c), 主路净宽_最窄=round(float(wid.min()), 2), 主路净宽_中位=round(float(np.median(wid)), 2)); need(wid.min() >= 4.95, f'主路最窄处 {sorted(where)[:5]}'); return r, W, seen

# ───────────────────────── 三、主程序 ─────────────────────────
def main():
    global REP
    L = json.loads((OUT/'layout.json').read_text(encoding='utf-8')); mat = json.loads((OUT/'materials.json').read_text(encoding='utf-8')); M, r1 = meshes(OUT/f'{KEY}.fbx'); C, r2 = meshes(OUT/f'{KEY}_col.fbx'); say('解析 FBX')
    REP['网格'] = check_meshes(M, C, r1+r2, mat, L); REP['重新导入'], rig = check_import(M, C); say('重新导入', REP['重新导入'])
    for m in L['movers']: m['_o'] = M[m['object']]['o']
    from mathutils import Matrix, Vector                     # 活动件：layout 的写法和 Blender 里的走法一致
    w = 0
    for m in L['movers']:
        k = rig[m['object']]; ax = Vector(k['axis']).normalized(); v = M[m['object']]['v'][::max(1, len(M[m['object']]['v'])//60)]; a = move(v, m, .7); X = Matrix.Translation(ax*k['amount']*.7) if k['kind'] == 'slide' else Matrix.Translation(k['o'])@Matrix.Rotation(math.radians(k['amount']*.7), 4, ax)@Matrix.Translation(-Vector(k['o'])); B = np.array(X); b = v[:, [0, 2, 1]]@B[:3, :3].T+B[:3, 3]; w = max(w, float(np.abs(a[:, [0, 2, 1]]-b).max()))
    need(w < 5e-3, f'活动件走法不一致 {w}'); REP['活动件走法最大偏差_米'] = round(w, 5)
    REP['可达'], W, seen = check_reach(C, L); say('可达', REP['可达']['点位'])
    q = PL.report(); q.pop('path'); d = q['design']; REP['机关'] = dict(解开顺序=d['order'], 主路线_米=d['length_m'], 主路线_分钟=d['minutes'], 搜索={k: dict(状态数=q[k]['states'], 走不到头目厅的状态=q[k]['stuck_goal'], 回不了入口的状态=q[k]['stuck_exit']) for k in ('design', 'once', 'toggle')}, 近路全开_米=q['shortcut_m'], 近路全开_秒=q['shortcut_s'], 回环_不靠机关=q['loops_static'], 回环_全开=q['loops_open'], 死路=len(q['dead_ends']))
    need(all(q[k]['stuck_goal'] == 0 and q[k]['stuck_exit'] == 0 for k in ('design', 'once', 'toggle')), '存在卡死状态'); need(q['shortcut_s'] <= 90, '近路全开超过 90 秒'); need(6 <= d['minutes'] <= 8, f'主路线 {d["minutes"]} 分钟'); need(q['loops_static'] >= 3 and len(q['dead_ends']) >= 6, '回环或死路不够')
    ends = {}                                                # 每条死路尽头都要有宝箱或字条
    it = [np.array(x['pos']) for x in L['chests']+L['notes']+L['beacons']+L['switches']]
    for n in q['dead_ends']: p = PL.N[n]; ends[n] = round(min(float(np.linalg.norm(x-[p[0], p[2], p[1]])) for x in it), 1)
    REP['机关']['死路尽头离奖励_米'] = ends; need(max(ends.values()) < 7, f'死路尽头是空的 {ends}')
    from PIL import Image
    tx = {}; tot = 0
    for f in sorted((OUT/'tex').glob('*')): s = Image.open(f).size; k = f.stat().st_size; tot += k; tx[f.name] = [*s, round(k/1024)]; need(f.suffix == '.png' and all(v <= 2048 and v & (v-1) == 0 for v in s), f'贴图 {f.name} {s}')
    REP['贴图'] = dict(文件_宽高KB=tx, 合计MB=round(tot/2**20, 2)); need(tot < 12*2**20, '贴图超过 12 MB'); need({d_['tex'] for d_ in mat.values() if d_.get('tex')} == set(tx), '贴图和材质表对不上'); need(all(d_['kind'] in ('opaque', 'ground', 'cutout', 'glass', 'window', 'sign', 'lamp', 'water') for d_ in mat.values()), '材质 kind')
    cnt = {k: len(L[k]) for k in ('spawns', 'doors', 'spots', 'props', 'lamps', 'sounds', 'movers', 'areas', 'beacons', 'chests', 'enemies', 'switches', 'notes')}; REP['数量'] = cnt; need(10 <= cnt['chests'] <= 14 and 14 <= cnt['enemies'] <= 20 and 8 <= cnt['notes'] <= 12, f'数量 {cnt}'); need(L['boss']['radius'] >= 13, '头目厅太小'); need(all(0 <= n < len(L['walk']['nodes']) for e in L['enemies'] for n in e['route']), '巡逻路线节点号')
    sz = {f.name: round(f.stat().st_size/2**20, 2) for f in [*OUT.glob('*.*'), HERE/f'{KEY}.blend']}; REP['文件MB'] = sz; need(sz[f'{KEY}.blend'] <= 20, '.blend 超过 20 MB')
    H = lambda d: {str(f.relative_to(d)): hashlib.sha256(f.read_bytes()).hexdigest()[:16] for f in sorted(d.rglob('*')) if f.is_file() and f.suffix != '.meta'}; REP['产物哈希'] = H(OUT); old = {}
    if (HERE/'report.json').exists(): old = json.loads((HERE/'report.json').read_text(encoding='utf-8'))
    if '--repro' in sys.argv:
        with tempfile.TemporaryDirectory() as t: subprocess.run([sys.executable, str(HERE/'build.py'), '--out', t], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); h = H(pathlib.Path(t))
        diff = [k for k in h.keys() | REP['产物哈希'].keys() if h.get(k) != REP['产物哈希'].get(k)]; need(not diff, f'重跑不一致 {diff}'); REP['从零重跑'] = dict(一致=not diff, 比对文件数=len(h), 对应哈希=REP['产物哈希'][f'{KEY}.fbx'])
    elif old.get('从零重跑', {}).get('对应哈希') == REP['产物哈希'][f'{KEY}.fbx']: REP['从零重跑'] = old['从零重跑']
    if old.get('造型自查', {}).get('对应哈希') == REP['产物哈希'][f'{KEY}.fbx']: REP['造型自查'] = old['造型自查']
    REP['不合格'] = BAD; REP['通过'] = not BAD; (HERE/'report.json').write_text(json.dumps(REP, ensure_ascii=False, indent=1), encoding='utf-8'); say('通过' if not BAD else f'{len(BAD)} 条不过'); return seen, W

if __name__ == '__main__':
    main(); sys.exit(1 if BAD else 0)
