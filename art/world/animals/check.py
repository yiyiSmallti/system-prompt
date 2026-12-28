# -*- coding: utf-8 -*-
"""验收：不信建模脚本，直接解析 FBX 原始字节，自己算骨骼和蒙皮，再核对。结果写进 report.json。
python check.py [--only cat,dog] [--rebuild]    --rebuild 会从零再建一遍并逐字节比对"""
import sys, os, json, math, hashlib, time, subprocess, tempfile, shutil
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
import numpy as np
HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE))
from build import OUT, IDS, TMP
KT = 46186158000; FPS = 30
CLIPS = {'cat': 'idle sit groom sleep walk run stretch meow pet', 'dog': 'idle sit walk run wag bark sniff', 'pigeon': 'idle peck walk takeoff fly land', 'crow': 'idle peck hop takeoff fly land', 'sparrow': 'idle peck hop takeoff fly land',
         'gull': 'idle peck walk takeoff fly land', 'duck': 'swim idle dive', 'koi': 'swim', 'whale_sky': 'swim breach'}
TRIS = {'cat': (5000, 8000), 'dog': (5000, 8000), **{b: (1500, 2500) for b in ('pigeon', 'crow', 'sparrow', 'gull')}}

def rotm(e):
    x, y, z = np.radians(np.moveaxis(np.asarray(e, float), -1, 0)); cx, sx, cy, sy, cz, sz = np.cos(x), np.sin(x), np.cos(y), np.sin(y), np.cos(z), np.sin(z); o = np.zeros_like(x) + 1; i = np.zeros_like(x)
    m = lambda r: np.stack([np.stack(a, -1) for a in r], -2)
    return m([[cz, -sz, i], [sz, cz, i], [i, i, o]]) @ m([[cy, i, sy], [i, o, i], [-sy, i, cy]]) @ m([[o, i, i], [i, cx, -sx], [i, sx, cx]])
class Fbx:
    """只认 FBX 文件里写了什么。"""
    def __init__(s, path):
        import bpy  # noqa: 让 addons 路径可用
        from io_scene_fbx import parse_fbx
        root, s.version = parse_fbx.parse(str(path)); top = {e.id: e for e in root.elems}; s.sub = lambda e, n: next((x for x in e.elems if x.id == n), None)
        s.obj = {e.props[0]: e for e in top[b'Objects'].elems}; s.kids, s.par = {}, {}
        for c in top[b'Connections'].elems: t, a, b, *p = c.props; s.kids.setdefault(b, []).append((a, p[0] if p else None)); s.par.setdefault(a, []).append((b, p[0] if p else None))
        s.unit = s.props(top[b'GlobalSettings']).get('UnitScaleFactor', [None])[0]
        s.models = {k: e for k, e in s.obj.items() if e.id == b'Model'}; s.name = {k: e.props[1].split(b'\0')[0].decode() for k, e in s.obj.items() if len(e.props) > 1 and isinstance(e.props[1], bytes)}
        s.kind = {k: e.props[2].decode() for k, e in s.models.items()}; s.local = {}
        for k, e in s.models.items():
            p = s.props(e); assert not any(np.abs(p.get(q, [0, 0, 0])).max() > 1e-9 for q in ('PreRotation', 'PostRotation', 'RotationPivot', 'ScalingPivot', 'RotationOffset', 'ScalingOffset')), '有额外的枢轴变换'
            s.local[k] = [np.array(p.get(q, d), float) for q, d in (('Lcl Translation', [0, 0, 0]), ('Lcl Rotation', [0, 0, 0]), ('Lcl Scaling', [1, 1, 1]))]
        s.parent = {k: next((b for b, _ in s.par.get(k, []) if b in s.models), None) for k in s.models}; s.order = []
        todo = [k for k in s.models if s.parent[k] is None]
        while todo: k = todo.pop(0); s.order.append(k); todo += [c for c in s.models if s.parent[c] == k]
        s.stacks = {s.name[k]: k for k, e in s.obj.items() if e.id == b'AnimationStack'}
    def props(s, e):
        q = s.sub(e, b'Properties70'); return {p.props[0].decode(): p.props[4:] for p in q.elems} if q else {}
    def length(s, stack): return s.props(s.obj[s.stacks[stack]]).get('LocalStop', [0])[0] / KT
    def globals(s, stack=None, frames=None):
        """每根骨、每帧的 4×4（FBX 坐标：Y 上，+Z 是动物的前方）。"""
        n = 1 if stack is None else len(frames); T = {k: [np.repeat(v[None], n, 0) for v in s.local[k]] for k in s.models}
        if stack is not None:
            lay = [a for a, _ in s.kids[s.stacks[stack]] if s.obj[a].id == b'AnimationLayer'][0]
            for cn, _ in s.kids[lay]:
                if s.obj[cn].id != b'AnimationCurveNode': continue
                for m, prop in s.par[cn]:
                    if prop is None: continue
                    q = {b'Lcl Translation': 0, b'Lcl Rotation': 1, b'Lcl Scaling': 2}[prop]
                    for cu, ax in s.kids.get(cn, []):
                        kt = np.array(s.sub(s.obj[cu], b'KeyTime').props[0], float) / KT; kv = np.array(s.sub(s.obj[cu], b'KeyValueFloat').props[0], float); T[m][q][:, 'XYZ'.index(ax.decode()[-1])] = np.interp(np.asarray(frames) / FPS, kt, kv)
        G = {}
        for k in s.order:
            t, r, c = T[k]; L = np.zeros((n, 4, 4)); L[:, :3, :3] = rotm(r) * c[:, None, :]; L[:, :3, 3] = t; L[:, 3, 3] = 1; p = s.parent[k]; G[k] = L if p is None else G[p] @ L
        return G
    def mesh(s, k):
        g = [a for a, _ in s.kids[k] if s.obj[a].id == b'Geometry'][0]; e = s.obj[g]; V = np.array(s.sub(e, b'Vertices').props[0], float).reshape(-1, 3); I = np.array(s.sub(e, b'PolygonVertexIndex').props[0]); end = np.where(I < 0)[0]; ct = np.diff(np.r_[-1, end]); F = np.where(I < 0, -I - 1, I)
        lu, lc, lm = s.sub(e, b'LayerElementUV'), s.sub(e, b'LayerElementColor'), s.sub(e, b'LayerElementMaterial'); r = dict(V=V, F=F, ct=ct)
        if lu: uv = np.array(s.sub(lu, b'UV').props[0], float).reshape(-1, 2); r['uv'] = uv[np.array(s.sub(lu, b'UVIndex').props[0])]
        if lc: c = np.array(s.sub(lc, b'Colors').props[0], float).reshape(-1, 4); q = s.sub(lc, b'ColorIndex'); r['col'] = c[np.array(q.props[0])] if q else c; r['colname'] = s.sub(lc, b'Name').props[0].decode()
        ln = s.sub(e, b'LayerElementNormal')
        if ln: n = np.array(s.sub(ln, b'Normals').props[0], float).reshape(-1, 3); q = s.sub(ln, b'NormalsIndex'); r['nrm'] = n[np.array(q.props[0])] if q else n
        r['matidx'] = np.array(s.sub(lm, b'Materials').props[0]) if lm else np.zeros(1); r['mats'] = [s.name[a] for a, _ in s.kids[k] if s.obj[a].id == b'Material']; r['cl'] = []
        for d, _ in s.kids.get(g, []):
            if s.obj[d].id != b'Deformer': continue
            for c, _ in s.kids.get(d, []):
                x = s.obj[c]; b = [a for a, _ in s.kids[c] if a in s.models][0]; i = s.sub(x, b'Indexes')
                if i is None: continue
                r['cl'].append((b, np.array(i.props[0]), np.array(s.sub(x, b'Weights').props[0], float), np.array(s.sub(x, b'Transform').props[0], float).reshape(4, 4).T))
        return r
    def skin(s, m, G):
        n = len(next(iter(G.values()))); out = np.zeros((n, len(m['V']), 3)); H = np.c_[m['V'], np.ones(len(m['V']))]
        for b, i, w, X in m['cl']: out[:, i] += np.einsum('fij,vj->fvi', (G[b] @ X)[:, :3], H[i]) * w[None, :, None]
        return out

def facing(m):
    """面朝向：相邻两面绕向要相反，每个连通块整体要朝外。返回统计和整块朝里的位置。"""
    t = m['F'].reshape(-1, 3); Q = m['V'][t]; g = np.cross(Q[:, 1] - Q[:, 0], Q[:, 2] - Q[:, 0]); ar = np.linalg.norm(g, axis=1); g /= np.maximum(ar, 1e-15)[:, None]; dot = np.einsum('ij,ij->i', g, m['nrm'].reshape(-1, 3, 3).mean(1)); back = (dot < -.05) & (ar > 1e-10)
    _, wd = np.unique(np.round(m['V'], 7), axis=0, return_inverse=True); wd = wd.ravel(); nw = wd.max() + 1; e = np.concatenate([wd[t][:, [i, (i + 1) % 3]] for i in range(3)]); e = e[e[:, 0] != e[:, 1]]; lo, hi = e.min(1), e.max(1)
    un, iv = np.unique(lo * nw + hi, return_inverse=True); bal = np.bincount(iv.ravel(), np.where(e[:, 0] < e[:, 1], 1, -1))   # 一条边上正反两个方向的面要配平；嘴缝处四个面共边也算配平
    cc = connected_components(coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), (nw, nw)), directed=False)[1][wd[t[:, 0]]]; out = np.bincount(cc, ar * dot, cc.max() + 1); inside = [int(c) for c in np.unique(cc) if out[c] <= 0 and ar[cc == c].sum() > 1e-9]
    return {'normal_against_face': int(back.sum()), 'flipped_edges': int((np.abs(bal) >= 2).sum()), 'inside_out_parts': len(inside), 'parts': len(np.unique(cc))}, [np.round(Q[cc == c].mean((0, 1)), 3).tolist() for c in inside][:4]
def one(id):
    R = {'id': id, 'errors': []}; bad = lambda *a: R['errors'].append(' '.join(str(x) for x in a)); cat = json.load(open(OUT / 'catalog.json'))[id]; mats = json.load(open(OUT / 'materials.json')); f = Fbx(OUT / f'{id}.fbx'); nm = f.name
    # 根节点、坐标、单位
    roots = [k for k in f.models if f.parent[k] is None]; R['root'] = [nm[k] for k in roots]; arm = [k for k in roots if f.kind[k] == 'Null']
    if len(arm) != 1 or nm[arm[0]] != id: bad('应当只有一个骨架根节点，名字是 id', R['root'])
    for k in roots:
        t, r, s = f.local[k]
        if np.abs(t).max() > 1e-6 or np.abs(r).max() > 1e-4 or np.abs(s - 1).max() > 1e-6: bad('顶层节点不是单位变换', nm[k], t, r, s)
    if f.unit != 100: bad('单位系数', f.unit)
    bones = [k for k in f.models if f.kind[k] == 'LimbNode']; R['bones'] = len(bones); rb = [k for k in bones if f.parent[k] == arm[0]]
    if [nm[k] for k in rb] != ['root'] or np.abs(f.local[rb[0]][0]).max() > 1e-6: bad('根骨不在原点', [nm[k] for k in rb], f.local[rb[0]][0])
    # 网格
    ms = {nm[k]: f.mesh(k) for k in f.models if f.kind[k] == 'Mesh'}; G0 = f.globals(); R['meshes'] = {}
    for n, m in ms.items():
        c = np.zeros(len(m['V'])); w = np.zeros(len(m['V']))
        for b, i, wt, X in m['cl']: c[i] += 1; w[i] += wt
        P = m['V']; T = m['F'].reshape(-1, 3) if (m['ct'] == 3).all() else None
        if T is None: bad(n, '没有三角化'); continue
        ar = np.linalg.norm(np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]), axis=1) / 2; q = {'tris': len(T), 'verts': len(P), 'max_influences': int(c.max()), 'materials': m['mats'], 'zero_area': int((ar < 1e-10).sum())}
        if c.max() > 4: bad(n, '有顶点超过 4 个权重', int(c.max()))
        if np.abs(w - 1).max() > 2e-3: bad(n, '权重和不为 1', float(np.abs(w - 1).max()))
        w_, where = facing(m); R.setdefault('winding', {})[n] = w_
        if w_['flipped_edges'] or w_['inside_out_parts']: bad(n, '有面朝向反了', w_, where)
        if 'uv' not in m or m['uv'].min() < -1e-4 or m['uv'].max() > 1 + 1e-4: bad(n, 'UV 缺失或越界')
        if m.get('colname') != 'Col': bad(n, '顶点色缺失')
        else: q['ao'] = [round(float(m['col'][:, 0].min()), 3), round(float(m['col'][:, 0].max()), 3)]
        for x in m['mats']:
            if x not in mats: bad(n, '材质不在 materials.json', x)
        m['P0'] = P; m['T'] = T; R['meshes'][n] = q
    main = max(ms, key=lambda n: len(ms[n]['P0'])); tot = sum(q['tris'] for q in R['meshes'].values()); R['tris'] = tot
    if id in TRIS and not TRIS[id][0] <= tot <= TRIS[id][1]: bad('面数超出范围', tot, TRIS[id])
    P = ms[main]['P0']; c0 = 'idle' if 'idle' in f.stacks else 'swim'; Q = f.skin(ms[main], f.globals(c0, [0]))[0]; hd = [k for k in bones if nm[k] in ('head', 'Head')]
    if hd and G0[hd[0]][0, 2, 3] < 0: bad('没有朝向 +Z（Blender -Y）')
    R['size'] = [round(float(x), 3) for x in (np.ptp(Q[:, 0]), Q[:, 1].max() - min(0, Q[:, 1].min()), np.ptp(Q[:, 2]))]; R['ground'] = round(float(Q[:, 1].min()), 4)
    if np.abs(np.array(R['size']) - cat['size']).max() > .004: bad('尺寸和 catalog 不符', R['size'], cat['size'])
    # 贴图
    from PIL import Image
    for n, m in mats.items():
        if n.startswith(f'M_{id}_') or n == f'M_{id}':
            if m.get('tex'):
                p = OUT / 'tex' / m['tex']
                if not p.exists(): bad('缺贴图', m['tex']); continue
                w, h = Image.open(p).size
                if w & (w - 1) or h & (h - 1) or max(w, h) > 2048: bad('贴图尺寸', m['tex'], w, h)
    # 动作
    want = CLIPS[id].split(); R['clips'] = {}
    if sorted(f.stacks) != sorted(want): bad('动作名对不上', sorted(f.stacks), want)
    T = ms[main]['T']; E = np.unique(np.sort(np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]), 1), axis=0); L0 = np.linalg.norm(P[E[:, 0]] - P[E[:, 1]], axis=1); ok = L0 > np.median(L0) * .25; dom = np.zeros(len(P), int); dw = np.zeros(len(P))
    for b, i, w, X in ms[main]['cl']: g = w > dw[i]; dom[i[g]] = b; dw[i[g]] = w[g]
    for n in [x for x in want if x in f.stacks]:
        c = cat['clips'].get(n); fr = int(round(f.length(n) * FPS)); q = {'frames': fr, 'loop': c['loop']}
        if c['frames'] != fr: bad(n, '帧数和 catalog 不符', fr, c['frames'])
        G = f.globals(n, np.arange(fr + 1)); W = f.skin(ms[main], G)
        d = float(np.abs(W[0] - W[-1]).max()); q['first_last_mm'] = round(d * 1000, 4)
        if c['loop'] and d > 2e-5: bad(n, '首尾帧不一致 (mm)', d * 1000)
        q['lowest_mm'] = round(float(W[..., 1].min()) * 1000, 2); st = np.linalg.norm(W[:, E[ok, 0]] - W[:, E[ok, 1]], axis=2) / L0[ok]; sm = st.max(0); q['stretch'] = round(float(np.quantile(sm, .999)), 2); worst = np.argsort(-sm)[:8]; q['worst'] = sorted({'/'.join(sorted({nm[dom[a]], nm[dom[b]]})) for a, b in E[ok][worst]})
        q['step_max_mm'] = round(float(np.linalg.norm(np.diff(W, axis=0), axis=2).max()) * 1000, 1)
        if n == 'swim': q['pace'] = cat['pace'][n]   # 水里、空中游的没有落脚点，不查打滑
        elif n in cat.get('pace', {}):
            v = cat['pace'][n]; D = np.diff(W, axis=0); con = (W[:-1, :, 1] < .0012) & (W[1:, :, 1] < .0012); e = np.linalg.norm(D - V3(0, 0, -v / FPS), axis=2)[con]
            q['pace'] = v; q['contact_samples'] = int(con.sum()); q['slip_mm_per_frame'] = [round(float(np.median(e)) * 1000, 3), round(float(np.quantile(e, .95)) * 1000, 3)]; q['frames_with_contact'] = int(con.any(1).sum())
            if con.sum() < 20 or np.quantile(e, .95) > .0015: bad(n, '脚打滑 (mm/帧)', q['slip_mm_per_frame'], '接触样本', int(con.sum()))
        R['clips'][n] = q
    # 远景简模
    p = OUT / f'{id}_far.fbx'
    if p.exists():
        g = Fbx(p); mm = [g.mesh(k) for k in g.models if g.kind[k] == 'Mesh'][0]; R['far_tris'] = len(mm['ct'])
        if len(mm['ct']) > 300: bad('远景模超过 300 面', len(mm['ct']))
        if {g.name[k] for k in g.models if g.kind[k] == 'LimbNode'} != {nm[k] for k in bones}: bad('远景模骨骼不一致')
        if mm['mats'] != R['meshes'][main]['materials'][:len(mm['mats'])] or any(x not in mats for x in mm['mats']): bad('远景模材质槽和近模对不上', mm['mats'])
        c = np.zeros(len(mm['V'])); w = np.zeros(len(mm['V']))
        for b, i, wt, X in mm['cl']: c[i] += 1; w[i] += wt
        if c.max() > 4 or np.abs(w - 1).max() > 2e-3: bad('远景模权重', int(c.max()), float(np.abs(w - 1).max()))
        w_, where = facing(mm); R['far_winding'] = w_; d = np.abs(np.r_[mm['V'].min(0) - P.min(0), mm['V'].max(0) - P.max(0)]).max(); R['far_size_diff_mm'] = round(float(d) * 1000, 1)
        if w_['flipped_edges'] or w_['inside_out_parts']: bad('远景模有面朝向反了', w_, where)
        if d > .10 * np.ptp(P, axis=0).max(): bad('远景模轮廓差太多 (mm)', d * 1000)
    # 用 Blender 重新导入一遍，核对数量
    import bpy; bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.fbx(filepath=str(OUT / f'{id}.fbx')); o = [x for x in bpy.data.objects if x.type == 'MESH']
    R['reimport'] = {x.name: len(x.data.polygons) for x in o}
    if sum(R['reimport'].values()) != tot: bad('重新导入后面数不一致', R['reimport'])
    if len(bpy.data.actions) != len(want): bad('重新导入后动作数', len(bpy.data.actions))
    return R
V3 = lambda *a: np.array(a, float)
def md5(d): return {str(p.relative_to(d)): hashlib.md5(p.read_bytes()).hexdigest() for p in sorted(Path(d).rglob('*')) if p.is_file() and not p.name.endswith('.meta')}

if __name__ == '__main__':
    a = sys.argv[1:]; t0 = time.time(); ids = a[a.index('--only') + 1].split(',') if '--only' in a else [i for i in IDS if (OUT / f'{i}.fbx').exists()]
    with ProcessPoolExecutor(min(4, len(ids))) as ex: res = list(ex.map(one, ids))
    tex = sum(p.stat().st_size for p in (OUT / 'tex').glob('*.png')); rep = {'key': 'animals', 'fps': FPS, 'texture_MB': round(tex / 1e6, 2), 'animals': {r.pop('id'): r for r in res}}
    errs = [f'{k}：{e}' for k, r in rep['animals'].items() for e in r['errors']]
    if tex > 12e6: errs.append(f'贴图合计 {tex / 1e6:.1f} MB，超过 12 MB')
    sig = hashlib.md5(json.dumps(md5(OUT), sort_keys=True).encode()).hexdigest()   # 产物的总指纹：文件变过，上次的重建结论就作废
    old = json.load(open(HERE / 'report.json')) if (HERE / 'report.json').exists() else {}
    if '--rebuild' in a:
        tmp = Path(tempfile.mkdtemp(prefix='animals_re_')); env = {**os.environ, 'ANIMALS_OUT': str(tmp / 'out'), 'ANIMALS_TMP': str(tmp / 'tmp')}; subprocess.run([sys.executable, str(HERE / 'build.py'), '--no-post'], env=env, check=True); x, y = md5(OUT), md5(tmp / 'out'); diff = sorted(k for k in set(x) | set(y) if x.get(k) != y.get(k)); rep['rebuild'] = {'files': len(x), 'identical': not diff, 'different': diff, 'md5': sig}; shutil.rmtree(tmp)
        if diff: errs.append('重建结果不一致：' + '、'.join(diff))
    elif old.get('rebuild', {}).get('md5') == sig: rep['rebuild'] = old['rebuild']
    rep['errors'] = errs; rep['pass'] = not errs
    if '--only' not in a: json.dump(rep, open(HERE / 'report.json', 'w'), ensure_ascii=False, indent=1)
    for k, r in rep['animals'].items():
        print(f"{k}: 面 {r['tris']} 远 {r.get('far_tris', '-')} {r.get('far_winding', '')} {r.get('far_size_diff_mm', '')} 骨 {r['bones']} 尺寸 {r['size']} 最低点 {r['ground']}")
        for n, q in r['clips'].items(): print('   ', n, ' '.join(f'{a}={b}' for a, b in q.items()))
    print('贴图合计', rep['texture_MB'], 'MB ', '全部通过' if not errs else '问题：\n  ' + '\n  '.join(errs), f'  {time.time() - t0:.0f}s')
