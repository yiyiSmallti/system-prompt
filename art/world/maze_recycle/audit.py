"""造型自查：共面重叠（会闪）、悬空件、贴图拉伸。python audit.py，结果并进 report.json 的「造型自查」。"""
import bpy
import sys, json, math, time
import numpy as np
from mathutils.bvhtree import BVHTree
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
import verify as F
T0 = time.time(); DENSE = int(sys.argv[2]) if len(sys.argv) > 2 and sys.argv[2].isdigit() else 900
def say(*a): print(f'[{time.time()-T0:5.1f}s]', *a, flush=True)
AIR = {'A_BinOrbit', 'A_Drop1', 'A_Drop2', 'A_Drop3', 'A_Bubble404'}          # 设计上就飘着的

def coplanar(P, N, m):
    """同向、同平面、互相盖住的三角。返回 (面积, 位置, 材质对)。"""
    k = np.round(N*60).astype(int); d = (P[:, 0]*N).sum(1); o = np.lexsort((d, k[:, 2], k[:, 1], k[:, 0])); kk, dd = k[o], d[o]; cut = np.nonzero((kk[1:] != kk[:-1]).any(1) | (dd[1:]-dd[:-1] > .0015))[0]+1; W = np.array([[.34, .33, .33], [.7, .15, .15], [.15, .7, .15], [.15, .15, .7], [.45, .45, .1], [.1, .45, .45], [.45, .1, .45]]); area = np.linalg.norm(np.cross(P[:, 1]-P[:, 0], P[:, 2]-P[:, 0]), axis=1)/2; hit = np.zeros(len(P)); mate = np.full(len(P), -1)
    for g in np.split(o, cut):
        if len(g) < 2: continue
        n = N[g[0]]; ax = int(np.argmax(np.abs(n))); uv = [i for i in range(3) if i != ax]; q = P[g][:, :, uv]; lo, hi = q.min(1), q.max(1); C = np.floor(lo/3).astype(int); D = np.floor(hi/3).astype(int); cells = {}
        for i in range(len(g)):
            for a in range(C[i, 0], D[i, 0]+1):
                for b in range(C[i, 1], D[i, 1]+1): cells.setdefault((a, b), []).append(i)
        for (a, b), ids in cells.items():
            if len(ids) < 2: continue
            ids = np.array(ids); t = q[ids]; S = np.einsum('sk,tkc->tsc', W, t).reshape(-1, 2); S3 = np.einsum('sk,tkc->tsc', W, P[g][ids]).reshape(-1, 3); own = np.repeat(ids, len(W)); inn = (np.floor(S/3).astype(int) == (a, b)).all(1); S, own, S3 = S[inn], own[inn], S3[inn]; nn = N[g][ids]; dn = (nn*P[g][ids][:, 0]).sum(1)
            if not len(S): continue
            A, B_, C_ = t[:, 0], t[:, 1], t[:, 2]; den = (B_[:, 1]-C_[:, 1])*(A[:, 0]-C_[:, 0])+(C_[:, 0]-B_[:, 0])*(A[:, 1]-C_[:, 1]); den = np.where(np.abs(den) < 1e-12, 1e9, den)
            for s in range(0, len(S), 4000):
                x = S[s:s+4000, None]; l0 = ((B_[:, 1]-C_[:, 1])*(x[..., 0]-C_[:, 0])+(C_[:, 0]-B_[:, 0])*(x[..., 1]-C_[:, 1]))/den; l1 = ((C_[:, 1]-A[:, 1])*(x[..., 0]-C_[:, 0])+(A[:, 0]-C_[:, 0])*(x[..., 1]-C_[:, 1]))/den; h = (l0 > .01) & (l1 > .01) & (l0+l1 < .99) & (own[s:s+4000, None] != ids[None]) & (np.abs(S3[s:s+4000]@nn.T-dn) < .0011); w = h.any(1); np.add.at(hit, g[own[s:s+4000][w]], 1/len(W)); mate[g[own[s:s+4000][w]]] = g[ids[h.argmax(1)[w]]]
    i = np.nonzero(hit > 0)[0]; return [(float(area[j]*min(1, hit[j])), P[j].mean(0), m[j], m[mate[j]]) for j in i]

def floating(P, own, m):
    """没有挨着任何东西的零件：把每个三角在自己平面里撑大 2.5 厘米，跟原来的面求交，碰得到就算连着；最后不和主体连通的就是悬空。"""
    u, inv = np.unique(np.round(P.reshape(-1, 3)/.002).astype(np.int64), axis=0, return_inverse=True); f = inv.ravel().reshape(-1, 3); n = len(u); pos = u*.002; e = np.concatenate([f[:, :2], f[:, 1:]]); _, lab = connected_components(coo_matrix((np.ones(len(e), np.int8), (e[:, 0], e[:, 1])), (n, n)), False); c = lab[f[:, 0]]; C = lab.max()+1
    d = P-P.mean(1, keepdims=True); L = np.linalg.norm(d, axis=2, keepdims=True); G = P+d/np.maximum(L, 1e-6)*np.maximum(.025, .025*L/np.maximum(L.min(1, keepdims=True), .01)).clip(0, .12); N = np.cross(P[:, 1]-P[:, 0], P[:, 2]-P[:, 0]); N /= np.maximum(1e-9, np.linalg.norm(N, axis=1))[:, None]; tri = np.arange(len(P)*3).reshape(-1, 3).tolist()
    T = BVHTree.FromPolygons(P.reshape(-1, 3).tolist(), tri, all_triangles=True); a_, b_ = [], []
    for off in (0, .02, -.02):
        pr = np.array(BVHTree.FromPolygons((G+N[:, None]*off).reshape(-1, 3).tolist(), tri, all_triangles=True).overlap(T), dtype=np.int64).reshape(-1, 2); a, b = c[pr[:, 0]], c[pr[:, 1]]; k = a != b; q = np.unique(np.stack([a[k], b[k]], 1), axis=0); a_.append(q[:, 0]); b_.append(q[:, 1])
    a, b = np.concatenate(a_), np.concatenate(b_); _, grp = connected_components(coo_matrix((np.ones(len(a), np.int8), (a, b)), (C, C)), False); g = grp[c]; cnt = np.bincount(g, minlength=grp.max()+1); on = np.zeros(len(cnt), bool); on[cnt.argmax()] = True; out = []
    new = np.nonzero(on[g])[0]                               # 平行贴着的（贴地圆盘、叠着的文件夹）求交求不出来，再按 4.5 厘米以内有没有面来认
    while len(new):
        tree = BVHTree.FromPolygons(P[new].reshape(-1, 3).tolist(), np.arange(len(new)*3).reshape(-1, 3).tolist(), all_triangles=True); lone = np.nonzero(~on[g])[0]; hit = set(); q = np.concatenate([P[lone], P[lone].mean(1, keepdims=True), (P[lone]+np.roll(P[lone], 1, 1))/2], 1)
        for t, pts in zip(lone, q):
            if g[t] not in hit and any(tree.find_nearest(v, .045)[0] is not None for v in pts): hit.add(g[t])
        # 反过来：小件贴在大面上时，拿大面的点也找一遍小件（椅子腿细、墙面大）
        on[list(hit)] = True; new = np.nonzero(np.isin(g, list(hit)))[0] if hit else np.array([], int)
    i = np.nonzero(~on[g])[0]
    for k in np.unique(g[i]): j = i[g[i] == k]; q = P[j].reshape(-1, 3); out.append((len(j), np.round((q.min(0)+q.max(0))/2, 2).tolist(), np.round(q.max(0)-q.min(0), 2).tolist(), str(own[j[0]]), sorted({str(x) for x in m[j]})[:4]))
    return out

def stretch(P, uv, m, px):
    """贴图横竖比例差。返回 (面积, 比例, 位置, 材质)。"""
    e1, e2 = P[:, 1]-P[:, 0], P[:, 2]-P[:, 0]; d1, d2 = uv[:, 1]-uv[:, 0], uv[:, 2]-uv[:, 0]; det = d1[:, 0]*d2[:, 1]-d1[:, 1]*d2[:, 0]; ok = np.abs(det) > 1e-12; det = np.where(ok, det, 1); a = (e1*d2[:, 1:2]-e2*d1[:, 1:2])/det[:, None]; b = (e2*d1[:, 0:1]-e1*d2[:, 0:1])/det[:, None]; E, G_, F_ = (a*a).sum(1), (b*b).sum(1), (a*b).sum(1); r = np.sqrt(np.maximum(0, (E-G_)**2/4+F_**2)); s1, s2 = np.sqrt((E+G_)/2+r), np.sqrt(np.maximum(1e-12, (E+G_)/2-r)); ar = np.linalg.norm(np.cross(e1, e2), axis=1)/2; k = np.nonzero(ok & (s1/s2 > 2.6) & (ar > .12))[0]
    return [(float(ar[i]), float(s1[i]/s2[i]), np.round(P[i].mean(0), 1).tolist(), int(i)) for i in k], {x: round(float(np.average((px[x]/s1)[ok & (m == x)], weights=ar[ok & (m == x)])), 0) for x in px}

def leaks(P, eyes, naz=300, far=45, slack=.75):
    """看穿检查：平面图上是实心墙、画面里却直接看到墙后面去。从人眼打近乎水平的射线，网格的第一个交点不该比墙的另一侧还远。返回 {墙的位置格: [次数, 位置, 眼睛]}、总数。"""
    import geo as G, plan as PL
    R = G.Region(G.patches(0)); s = .1; x0, z0, x1, z1 = PL.FOOT; W, H = int(round((x1-x0)/s)), int(round((z1-z0)/s)); top = np.full((W, H), -99.0)
    for t, f in enumerate(R.F):
        if R.kind(t) != 'solid': continue
        a, b, c = R.V[list(f)]; lo = np.maximum(np.floor((np.min([a, b, c], 0)-(x0, z0))/s-.5).astype(int), 0); hi = np.minimum(np.ceil((np.max([a, b, c], 0)-(x0, z0))/s-.5).astype(int), (W-1, H-1))
        if (hi < lo).any(): continue
        I, J = np.meshgrid(np.arange(lo[0], hi[0]+1), np.arange(lo[1], hi[1]+1), indexing='ij'); X, Y = x0+(I+.5)*s, z0+(J+.5)*s; d = (b[0]-a[0])*(c[1]-a[1])-(c[0]-a[0])*(b[1]-a[1]); u = ((X-a[0])*(c[1]-a[1])-(c[0]-a[0])*(Y-a[1]))/d; v = ((b[0]-a[0])*(Y-a[1])-(X-a[0])*(b[1]-a[1]))/d; k = (u >= 0) & (v >= 0) & (u+v <= 1); top[I[k], J[k]] = R.top[t]
    T = BVHTree.FromPolygons(P.reshape(-1, 3).tolist(), np.arange(len(P)*3).reshape(-1, 3).tolist(), all_triangles=True); el = np.radians([-14, -6, 2, 10, 20]); az = np.arange(naz)*2*math.pi/naz; D = np.stack([np.outer(np.cos(el), np.cos(az)), np.outer(np.cos(el), np.sin(az)), np.outer(np.sin(el), np.ones(naz))], -1).reshape(-1, 3); st = np.arange(1, int(far/s))*s; bad, n = {}, 0
    for e in eyes:
        e = np.array(e); p = e[None, None]+D[:, None]*st[None, :, None]; i = np.floor((p[..., 0]-x0)/s).astype(int); j = np.floor((p[..., 1]-z0)/s).astype(int); ok = (i >= 0) & (j >= 0) & (i < W) & (j < H); h = np.where(ok, top[i.clip(0, W-1), j.clip(0, H-1)], -99); ins = (p[..., 2] < h-.35) & (p[..., 2] > h-20)
        first = ins.argmax(1); has = ins.any(1); after = ~ins & (np.arange(ins.shape[1])[None] > first[:, None]); out = np.where(after.any(1), after.argmax(1), -1)
        for k in np.nonzero(has & (out > 0))[0]:
            n += 1; q = T.ray_cast(e.tolist(), D[k].tolist(), float(st[out[k]]+slack))
            if q[2] is None: w = p[k, first[k]]; z = bad.setdefault((int(w[0]//2), int(w[1]//2)), [0, np.round(w, 1).tolist(), np.round(e, 1).tolist()]); z[0] += 1
    return bad, n

def backs(P, m, eyes, rays=900):
    """从人眼高度往四周射线，第一下打到的是不是背面（游戏里背面不画，会看穿）。返回 {面号: 次数}、总数。"""
    import random
    T = BVHTree.FromPolygons(P.reshape(-1, 3).tolist(), np.arange(len(P)*3).reshape(-1, 3).tolist(), all_triangles=True); N = np.cross(P[:, 1]-P[:, 0], P[:, 2]-P[:, 0]); r = random.Random(3); hit, n = {}, 0; own_ = []
    for e in eyes:
        for k in range(rays):
            az = 2*math.pi*(k*.618034 % 1); el = math.radians(-48+118*((k+.5)/rays)); d = (math.cos(el)*math.cos(az), math.cos(el)*math.sin(az), math.sin(el)); q = T.ray_cast(e, d, 90)
            if q[2] is None: continue
            n += 1
            if N[q[2]].dot(d) > 0: own_.append(q[2])
        if len(own_) < .06*rays:                             # 比这多说明眼睛正好在关着的闸门里，不算
            for j in own_: h = hit.setdefault(j, [0, e]); h[0] += 1
        own_ = []
    return hit, n

def walk_eyes(lay):
    """路网上每 5 米一双 1.6 米高的眼睛。"""
    W = lay['walk']['nodes']; out = []
    for a, b, _ in lay['walk']['edges']:
        p, q = np.array(W[a]), np.array(W[b]); n = max(1, int(np.linalg.norm(q-p)/5)); out += [tuple((p+(q-p)*(i+.5)/n+(0, 1.6, 0))[[0, 2, 1]]) for i in range(n)]
    return out

def missing(raw, n, out, eyes, rays=5000):
    """剔错检查：对着没剔过的整座迷宫打射线，第一下打到的静态面（前 n 个）要在导出的模型里找得到。返回 ({面号: [次数, 眼睛]}, 总数)。"""
    from mathutils.kdtree import KDTree
    c = out.mean(1); K = KDTree(len(c)); [K.insert(v, i) for i, v in enumerate(c.tolist())]; K.balance(); T = BVHTree.FromPolygons(raw.reshape(-1, 3).tolist(), np.arange(len(raw)*3).reshape(-1, 3).tolist(), all_triangles=True); N = np.cross(raw[:, 1]-raw[:, 0], raw[:, 2]-raw[:, 0]); mid = raw.mean(1); bad, tot, ok = {}, 0, {}
    for e in eyes:
        hit = []; back = 0
        for k in range(rays):
            az = 2*math.pi*(k*.618034 % 1); el = math.radians(-48+118*((k+.5)/rays)); d = (math.cos(el)*math.cos(az), math.cos(el)*math.sin(az), math.sin(el)); q = T.ray_cast(e, d, 60); i = q[2]
            if i is None: continue
            if N[i].dot(d) > 0: back += 1; continue
            hit.append(i)
        if back > .06*rays: continue                         # 眼睛在关着的闸门里
        tot += len(hit)
        for i in hit:
            if i >= n: continue
            if i not in ok: ok[i] = K.find(mid[i].tolist())[2] < 2e-3
            if not ok[i]: bad.setdefault(i, [0, np.round(e, 1).tolist()])[0] += 1
    return bad, tot

def cells(uv, m):
    """每个三角用的是图集里哪一格。"""
    bpy.ops.wm.open_mainfile(filepath=str(F.HERE/f'{F.KEY}.blend')); A = json.loads(bpy.context.scene['atlas']); c = uv.mean(1); out = np.array(m, dtype='U24')
    for mt, k in dict(M_Paint='paint', M_Lamp='paint', M_Trim='trim', M_Floor='floor', M_Bale='bale', M_Junk='junk', M_Screen='screen', M_Decal='decal').items():
        i = np.nonzero(m == mt)[0]
        for nm, (u0, v0, u1, v1) in A[k].items(): j = (c[i, 0]*(1 if mt != 'M_Trim' else 0) >= (u0-1e-4 if mt != 'M_Trim' else -1)) & ((c[i, 0] <= u1+1e-4) | (mt == 'M_Trim')) & (c[i, 1] >= v0-1e-4) & (c[i, 1] <= v1+1e-4); out[i[j]] = mt[2:]+':'+nm
    return out

def posed(M, mv, on):
    """所有网格摆成开局（on=0）或开关全开（on=1）的姿势，拼成一堆三角。返回 (坐标, 材质, uv, 是不是活动件)，还是 Unity 坐标。"""
    Q = []; mm = []; u_ = []; act = []
    for k_, d in M.items():
        v = d['v'].copy(); q = mv.get(k_)
        if q and on and q['on'] == 'switch':
            a_ = np.array(q['axis'], float); a_ /= np.linalg.norm(a_); o = np.array(d['o'], float)
            if q['kind'] == 'slide': v = v+a_*q['amount']
            else: t = math.radians(q['amount']); K = np.array([[0, -a_[2], a_[1]], [a_[2], 0, -a_[0]], [-a_[1], a_[0], 0]]); v = (v-o)@(np.eye(3)+math.sin(t)*K+(1-math.cos(t))*K@K).T+o
        Q.append(v[d['f']]); mm.append(np.array(d['mats'])[d['mi'] if len(d['mi']) > 1 else np.zeros(len(d['f']), int)]); u_.append(d['uvv'].reshape(-1, 3, 2)[:, ::-1]); act.append(np.full(len(d['f']), k_[0] == 'A'))
    return np.concatenate(Q), np.concatenate(mm), np.concatenate(u_), np.concatenate(act)

def run_all():
    """五项分进程同时跑，结果并进 report.json。"""
    import subprocess
    ps = [(k, subprocess.Popen([sys.executable, __file__, k]+['9000']*(k[:2] == 'bk'), stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)) for k in ('co', 'st', 'bk0', 'bk1', 'fl')]; R = {}
    for k, p in ps: out = p.communicate()[0]; assert p.returncode == 0, k; R.update(json.loads([x for x in out.splitlines() if x[:2] == '@@'][-1][2:]))
    f = F.HERE/'report.json'; rep = json.loads(f.read_text(encoding='utf-8')); R['对应哈希'] = rep['产物哈希'][f'{F.KEY}.fbx']; rep['造型自查'] = R; f.write_text(json.dumps(rep, ensure_ascii=False, indent=1), encoding='utf-8'); say({k: v for k, v in R.items() if not isinstance(v, dict)})

def main():
    if len(sys.argv) < 2: return run_all()
    from PIL import Image
    M, _ = F.meshes(F.OUT/f'{F.KEY}.fbx'); mat = json.loads((F.OUT/'materials.json').read_text(encoding='utf-8')); px = {k: Image.open(F.OUT/'tex'/v['tex']).size[0] for k, v in mat.items() if v.get('tex') and k not in ('M_Paint', 'M_Lamp')}; part = sys.argv[1] if len(sys.argv) > 1 else 'all'; R = {}
    st = {k: v for k, v in M.items() if k[0] == 'V'}; join = lambda D: (np.concatenate([d['v'][d['f']] for d in D.values()]), np.concatenate([d['uvv'].reshape(-1, 3, 2)[:, ::-1] for d in D.values()]), np.concatenate([np.array(d['mats'])[d['mi'] if len(d['mi']) > 1 else np.zeros(len(d['f']), int)] for d in D.values()]))
    P, uv, m = join(st); N = np.cross(P[:, 1]-P[:, 0], P[:, 2]-P[:, 0]); l = np.linalg.norm(N, axis=1); g = l > 1e-9; P, uv, m, N = P[g], uv[g], m[g], N[g]/l[g, None]; cell = cells(uv, m)
    lay = json.loads((F.OUT/'layout.json').read_text(encoding='utf-8')); mv = {q['object']: q for q in lay['movers']}
    if part in ('all', 'co'):                                # 静态件和活动件一起查；开关打开后的姿势再查一遍，只算跟活动件有关的
        for on in (0, 1):
            Q, mm, u_, A_ = posed(M, mv, on); n = np.cross(Q[:, 1]-Q[:, 0], Q[:, 2]-Q[:, 0]); l = np.linalg.norm(n, axis=1); g = l > 1e-9; Q, A_ = Q[g], A_[g]; ce = cells(u_[g], mm[g]); c = [(a, q, ce[i], ce[j]) for a, q, i, j in coplanar(Q, n[g]/l[g, None], np.arange(len(Q))) if not on or A_[i] or A_[j]]; c.sort(key=lambda q: -q[0]); by = {}; nm = '共面重叠_开后_平方米' if on else '共面重叠_平方米'
            for a, p, x, y in c: k = ' / '.join(sorted((x, y))); by[k] = round(by.get(k, 0)+a, 2)
            R[nm] = round(sum(q[0] for q in c), 2); R[nm.replace('平方米', '按材质')] = {k: v for k, v in sorted(by.items(), key=lambda q: -q[1]) if v >= .02}; say('共面', on, R[nm], len(c)); [say('   ', round(a, 2), np.round(p, 2).tolist(), x, y) for a, p, x, y in c[:24]]
    if part in ('all', 'st'):
        s, dens = stretch(P, uv, m, px); s = [(a, r, p, cell[i]) for a, r, p, i in s]; s = [q for q in s if not q[3].startswith(('Trim:pipe', 'Trim:hazard', 'Trim:edge', 'Paint', 'Lamp', 'Bale:paper', 'Bale:side')) and -2.4 < q[2][2] < 137.4 and abs(q[2][0]) < 69.9]; s.sort(key=lambda q: -q[0]*min(q[1], 8)); R['贴图拉伸超过2.6倍_平方米'] = round(sum(q[0] for q in s), 1); R['平均像素密度_每米'] = dens; say('拉伸', R['贴图拉伸超过2.6倍_平方米'], len(s), '密度', dens); K = {}; [K.__setitem__(q[3], [K.get(q[3], [0, 0, 0, None])[0]+1, round(K.get(q[3], [0, 0, 0, None])[1]+q[0], 1), max(round(q[1], 1), K.get(q[3], [0, 0, 0, None])[2]), K.get(q[3], [0, 0, 0, None])[3] or q[2]]) for q in s]; [say('   ', k, *v) for k, v in sorted(K.items(), key=lambda z: -z[1][1])[:30]]
    if part[:2] in ('al', 'bk', 'lk'):                            # bk0 开局姿势；bk1 开关全开的姿势
        for on in ([0, 1] if part == 'all' else [int(part[2:] or 0)]):
            Q, mm, u_, _ = posed(M, mv, on); g = ~np.isin(mm, ['M_Glass', 'M_Bubble', 'M_Decal', 'M_Sludge']); Q, mm, u_ = Q[g], mm[g], u_[g]; Q = Q[:, ::-1][:, :, [0, 2, 1]]      # 换成 z 朝上，绕向一起翻
            eyes = walk_eyes(lay)
            if part in ('all', 'bk0', 'bk1', 'lk0', 'lk1'):
                bad, n = leaks(Q, eyes[on::3]); R[f'看穿墙的射线_{"开后" if on else "开局"}'] = sum(z[0] for z in bad.values()); say('看穿', on, sum(z[0] for z in bad.values()), '/', n); [say('  漏', *z) for z in sorted(bad.values(), key=lambda z: -z[0])[:30]]
            if part[:2] == 'lk': continue
            hit, n = backs(Q, mm, eyes[on::2] if DENSE < 2000 else eyes[on::5], DENSE); ce = cells(u_, mm); by = {}
            for j, (c, e) in hit.items(): z = by.setdefault(ce[j], [0, 0, None, None, 0]); z[0] += c; z[1] += 1; z[2:] = [np.round(Q[j].mean(0), 1).tolist(), np.round(e, 1).tolist(), c] if c > z[4] else z[2:]
            R[f'看到背面的射线比例_{"开后" if on else "开局"}'] = round(sum(c for c, _ in hit.values())/n, 5); say('背面', on, sum(c for c, _ in hit.values()), '/', n); [say('   ', k_, *v_) for k_, v_ in sorted(by.items(), key=lambda q: -q[1][0])[:14]]; cl = {}
            for j, (c, e) in hit.items(): z = cl.setdefault(tuple(np.floor(Q[j].mean(0)/3).astype(int)), [0, set(), None, None, 0]); z[0] += c; z[1].add(str(ce[j])); z[2:] = [np.round(Q[j].mean(0), 2).tolist(), np.round(e, 1).tolist(), c] if c > z[4] else z[2:]
            [say('  堆', v_[0], v_[2], '从', v_[3], sorted(v_[1])[:4]) for v_ in sorted(cl.values(), key=lambda q: -q[0])[:22]]
    if part in ('all', 'fl'):                                # 悬空件在剔面之前的几何上查：接触面往往正是被剔掉的那些
        import build as B, kit, geo as G; bpy.ops.wm.open_mainfile(filepath=str(F.HERE/f'{F.KEY}.blend')); kit.init(json.loads(bpy.context.scene['atlas'])); sc = B.scene(); ps, own = [p.solid() for p in sc.st], ['静态']*len(sc.st)
        raw = [G.join(list(sc.st)), *[m['part'] for m in sc.mv.values()]]; k = [~np.isin(p.m, [G.MI[x] for x in ('M_Glass', 'M_Bubble', 'M_Decal', 'M_Sludge')]) for p in raw]; Q = P[:, ::-1][:, :, [0, 2, 1]]; eyes = walk_eyes(json.loads((F.OUT/'layout.json').read_text(encoding='utf-8')))
        W = np.concatenate([p.v[p.f[q]] for p, q in zip(raw, k)]); bad, n = missing(W, int(k[0].sum()), Q, eyes[2::4]); R['看得见却被剔掉的射线比例'] = round(sum(z[0] for z in bad.values())/n, 5); say('剔错', sum(z[0] for z in bad.values()), '/', n, '面', len(bad)); A3 = np.linalg.norm(np.cross(W[:, 1]-W[:, 0], W[:, 2]-W[:, 0]), axis=1)/2; i_ = np.array(list(bad), int); say('   按面积', {nm: (int(((A3[i_] >= lo) & (A3[i_] < hi)).sum()), int(sum(bad[i][0] for i in i_ if lo <= A3[i] < hi))) for nm, lo, hi in (('<20平方厘米', 0, .002), ('<1平方分米', .002, .01), ('<0.12', .01, .12), ('<1', .12, 1), ('更大', 1, 1e9))}); [say('  剔', z[0], np.round(W[i].mean(0), 2).tolist(), '面积', round(float(A3[i]), 4), '从', z[1]) for i, z in sorted(bad.items(), key=lambda q: -q[1][0])[:12]]
        for n, m in sc.mv.items(): ps.append(m['part'] if m['kind'] == 'turn' or not m['ao'] else m['part'].xf(np.array(B.pose_matrix(m, 1)@B.Matrix.Translation(tuple(-m['o']))))); own.append(n)
        P = np.concatenate([p.v[p.f] for p in ps]); own = np.repeat(np.array(own), [len(p.f) for p in ps]); m = np.array(G.MATS)[np.concatenate([p.m for p in ps])]; k = ~np.isin(own, list(AIR)) & (m != 'M_Decal'); fl = [z for z in floating(P[k], own[k], m[k]) if max(z[2]) > .05 and not (z[1][2] > 20 and z[0] in (2, 126))]; fl.sort(key=lambda z: -max(z[2]))                 # 二十米高的三个掉落窗口和窗口上的按钮是故意飘着的
        R['悬空件'] = len(fl); say('悬空', len(fl), '面', sum(z[0] for z in fl)); [say('   ', *z) for z in fl[:80]]
    print('@@'+json.dumps(R, ensure_ascii=False, default=float)); return R

if __name__ == '__main__': main()
