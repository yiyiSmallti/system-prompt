"""顶点环境光遮蔽、切块、把三角面写成网格并导出 FBX。"""
import math
import multiprocessing as mp
import os
import numpy as np
import bpy
from mathutils.bvhtree import BVHTree
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

COLS = (-43.5, 0.0, 43.5)               # 切块的列边界、行边界
ROWS = (-24.3, 24.3)
SETTINGS = dict(axis_forward='-Z', axis_up='Y', apply_scale_options='FBX_SCALE_UNITS', bake_space_transform=True, mesh_smooth_type='FACE', object_types={'MESH', 'EMPTY'}, use_selection=True, add_leaf_bones=False, bake_anim=False, use_mesh_modifiers=True, path_mode='STRIP', use_custom_props=True)
_J = {}


def _dirs(n):
    """余弦加权的半球方向，固定不变，所以同一面墙上不会有噪点。"""
    i = np.arange(n)+.5; r = np.sqrt(i/n); a = i*2.399963; return np.stack([r*np.cos(a), r*np.sin(a), np.sqrt(1-i/n)], 1)


def _part(rg):
    bv, O, K, NU, D, dist = (_J[k] for k in ('bv', 'O', 'K', 'NU', 'D', 'dist')); rc = bv.ray_cast; out = np.zeros(rg[1]-rg[0], np.float32); cache = {}; n = len(D); inv = 1/dist
    for j in range(*rg):
        k = int(K[j]); ds = cache.get(k)
        if ds is None:
            z = NU[k]/np.linalg.norm(NU[k]); x = np.cross((0, 0, 1.0) if abs(z[2]) < .9 else (1.0, 0, 0), z); x /= np.linalg.norm(x); y = np.cross(z, x); ds = cache[k] = [tuple(v) for v in (D @ np.stack([x, y, z])).tolist()]
        o = tuple(O[j]); s = 0.0
        for d in ds:
            t = rc(o, d, dist)[3]
            if t is not None: s += 1-t*inv
        out[j-rg[0]] = s/n
    return out


def hidden(bv, O, N, rays, dist):
    """每个采样点被挡住的程度，0 到 1，越近的遮挡越重。"""
    k = np.round(N*8).astype(int); k[(k == 0).all(1)] = (0, 0, 1); NU, KU = np.unique(k, axis=0, return_inverse=True); _J.update(bv=bv, O=O.tolist(), K=KU.ravel(), NU=NU.astype(float), D=_dirs(rays), dist=dist); e = np.linspace(0, len(O), 65).astype(int)
    with mp.get_context('fork').Pool(min(4, os.cpu_count() or 1)) as p: f = np.concatenate(p.map(_part, list(zip(e, e[1:])), chunksize=1))
    _J.clear(); return f


def _solid(F): M = F['M'].astype(str); return ~np.isin(M, ['M_Cut', 'M_Glass', 'M_Water', 'M_Lamp']) & (F['G'].max(1) < .02)


def tree(F, small=0.0):
    """遮挡体。small > 0 时，对角线比它短的独立小件（外机、壁灯、电表、花盆）和细长件（水管、栏杆）不算进去。"""
    S = F['P'][_solid(F)]
    if small:
        n = len(S); _, v = np.unique(np.round(S.reshape(-1, 3)*1000).astype(np.int64), axis=0, return_inverse=True); v = v.reshape(n, 3); m = v.max()+1; k, c = connected_components(coo_matrix((np.ones(n*2), (np.concatenate([v[:, 0], v[:, 1]]), np.concatenate([v[:, 1], v[:, 2]]))), (m, m)), directed=False); c = c[v[:, 0]]; lo, hi = np.full((k, 3), 1e9), np.full((k, 3), -1e9); np.minimum.at(lo, c, S.min(1)); np.maximum.at(hi, c, S.max(1)); S = S[((np.linalg.norm(hi-lo, axis=1) > small) & (np.sort(hi-lo, axis=1)[:, 1] > .3))[c]]
    S = S.reshape(-1, 3); return BVHTree.FromPolygons(S.tolist(), np.arange(len(S)).reshape(-1, 3).tolist(), all_triangles=True)


def lift(F):
    """采样点离开表面多远。大墙面和地面抬高 22 厘米，窗台、外机、水管、路沿这些贴着的小件就不会在整面墙上摊出一块块脏影；混凝土墙同一面上的碎面也一起抬，免得一块深一块浅。"""
    P = F['P']; ln = np.linalg.norm(P[:, [1, 2, 0]]-P, axis=2).max(1); ar = np.linalg.norm(np.cross(P[:, 1]-P[:, 0], P[:, 2]-P[:, 0]), axis=1)/2; big = _solid(F) & (ln > .9) & (ar > .09); i = np.nonzero(F['M'].astype(str) == 'M_Concrete')[0]; n = np.cross(P[i, 1]-P[i, 0], P[i, 2]-P[i, 0]); n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12); _, k = np.unique(np.concatenate([np.round(n*20), np.round((P[i, 0]*n).sum(1)*50)[:, None]], 1), axis=0, return_inverse=True); k = k.ravel(); big[i] |= np.bincount(k, ar[i])[k] > 6; return np.where(big, .22, .012)[:, None]


def refine(F, bv, limit, dist, rays=12, long=.8, thr=.06):
    """大面上环境光变化快的地方沿最长边对半加密，相邻的面一起切，不留 T 形接缝。"""
    F = {k: F[k] for k in ('P', 'N', 'U', 'M', 'G', 'B')}; n = len(F['P']); err = np.full(n, np.nan)
    for it in range(6):
        P, M = F['P'], F['M'].astype(str); n = len(P); ln = np.linalg.norm(P[:, [1, 2, 0]]-P, axis=2); mx = ln.max(1); ar = np.linalg.norm(np.cross(P[:, 1]-P[:, 0], P[:, 2]-P[:, 0]), axis=1)/2; E = _solid(F) & ~np.isin(M, ['M_Window', 'M_Sign']) & (mx > long); err[~E | (ar < .10)] = 0; q = np.nonzero(np.isnan(err))[0]; LU = lift(F)
        if len(q):
            p, N = P[q], F['N'][q]; c = p.mean(1, keepdims=True); k = ln[q].argmax(1); r = np.arange(len(q)); mid = (p[r, k]+p[r, (k+1) % 3])/2; nm = N[r, k]+N[r, (k+1) % 3]; nm /= np.linalg.norm(nm, axis=1, keepdims=True); up = LU[q]; v = c-p; l = np.linalg.norm(v, axis=2, keepdims=True); O = np.concatenate([(p+v/np.maximum(l, 1e-6)*.05+N*up[:, None])[:, i] for i in range(3)]+[c[:, 0]+N[:, 0]*up, mid+(c[:, 0]-mid)*.04+nm*up]); f = hidden(bv, O, np.concatenate([N[:, 0], N[:, 1], N[:, 2], N[:, 0], nm]), rays, dist).reshape(5, -1); err[q] = np.maximum(abs(f[3]-f[:3].mean(0)), abs(f[4]-(f[k, r]+f[(k+1) % 3, r])/2))
        w = np.where(err > thr, err*np.minimum(ar, 1.6), 0); room = (limit-n)//2; pick = np.argsort(-w, kind='stable')[:max(0, room if it > 3 else room//2)]; pick = pick[w[pick] > 0]
        if len(pick) < 40: break
        idx = np.nonzero(E)[0]; _, vi = np.unique(np.round(P[idx].reshape(-1, 3)*2000).astype(np.int64), axis=0, return_inverse=True); vi = vi.reshape(-1, 3); a, b = vi, vi[:, [1, 2, 0]]; key = np.minimum(a, b)*(vi.max()+1)+np.maximum(a, b); lg = ln[idx].argmax(1); r = np.arange(len(idx)); pos = np.full(n, -1); pos[idx] = r; mk = np.unique(key[pos[pick], lg[pos[pick]]])
        while True:                                 # 边被切的面，最长边也得切
            m = np.isin(key, mk); more = np.setdiff1d(key[r, lg][m.any(1)], mk)
            if not len(more): break
            mk = np.union1d(mk, more)
        s = np.nonzero(m.any(1))[0]; t = idx[s]; R = (lg[s][:, None]+np.arange(3)) % 3; g = lambda A: np.take_along_axis(A[t], R.reshape(-1, 3, *[1]*(A.ndim-2)), 1); mm = np.take_along_axis(m[s], R, 1); X = {k: g(F[k]) for k in ('P', 'N', 'U', 'G')}; out = {k: [] for k in X}; src = []
        def emit(sel, tri):
            if not sel.any(): return
            for k, A in X.items():
                A = A[sel]; cs = []
                for z in tri: c = A[:, z] if isinstance(z, int) else (A[:, z[0]]+A[:, z[1]])/2; cs.append(c/np.linalg.norm(c, axis=1, keepdims=True) if k == 'N' else c)
                out[k].append(np.stack(cs, 1))
            src.append(t[sel])
        A, B, C = (0, 1), (1, 2), (2, 0); b1, b2 = mm[:, 1], mm[:, 2]; emit(~b1, (A, 1, 2)); emit(b1, (A, 1, B)); emit(b1, (A, B, 2)); emit(~b2, (0, A, 2)); emit(b2, (0, A, C)); emit(b2, (A, 2, C)); keep = np.ones(n, bool); keep[t] = False; src = np.concatenate(src)
        F = {**{k: np.concatenate([F[k][keep], *out[k]]) for k in X}, 'M': np.concatenate([F['M'][keep], F['M'][src]]), 'B': np.concatenate([F['B'][keep], F['B'][src]])}; err = np.concatenate([err[keep], np.full(len(src), np.nan)])
    return F


def ao(F, bv=None, rays=28, dist=2.3):
    """返回 (n,3) 的 R 通道：1 亮，墙角、檐下 0.55 到 0.8。大面按面内的真实平均亮度校正，不会整面发暗。"""
    bv, big_bv = bv or (tree(F), tree(F, 1.3)); P, N, M, G = F['P'], F['N'], F['M'].astype(str), F['G']; n = len(P); leaf = (M == 'M_Cut') | (G.max(1) >= .02); c = P.mean(1, keepdims=True); v = c-P; l = np.linalg.norm(v, axis=2, keepdims=True); up = lift(F); Q = P+v/np.maximum(l, 1e-6)*np.minimum(.05, l*.35)+N*up[:, None]; Q[leaf] = (c+N.mean(1, keepdims=True)*.12)[leaf]
    Q = Q.reshape(-1, 3); K = np.concatenate([np.round(P.reshape(-1, 3)*400), np.round(N.reshape(-1, 3)*8), np.repeat(up > .1, 3, 0)], 1).astype(np.int64); w = np.repeat(leaf, 3); K[w, :3] = np.round(np.repeat(c[:, 0], 3, 0)[w]*400).astype(np.int64)
    _, first, inv = np.unique(K, axis=0, return_index=True, return_inverse=True); inv = inv.ravel(); u = len(first); cnt = np.bincount(inv); mean = np.stack([np.bincount(inv, Q[:, a])/cnt for a in range(3)], 1)      # 同一个顶点的几个角取平均位置
    ar = np.linalg.norm(np.cross(P[:, 1]-P[:, 0], P[:, 2]-P[:, 0]), axis=1)/2; big = np.nonzero(_solid(F) & (ar > .12))[0]; W = np.array([[1, 1, 1], [3, 1, 1], [1, 3, 1], [1, 1, 3]])/[[3], [5], [5], [5]]; far = np.repeat(up[:, 0] > .1, 3)[first]; f = np.zeros(u+4*len(big), np.float32); ON = N.reshape(-1, 3)[first]; f[:u][~far] = hidden(bv, mean[~far], ON[~far], rays, dist); g = hidden(big_bv, np.concatenate([mean[far], *[np.einsum('ijk,j->ik', P[big], q)+N[big, 0]*up[big] for q in W]]), np.concatenate([ON[far], *[N[big, 0]]*4]), rays, dist); f[:u][far] = g[:far.sum()]; f[u:] = g[far.sum():]; tone = lambda f: np.clip(1.05-1.16*f, .56, 1); fv = tone(f[:u]); inner = tone(f[u:]).reshape(4, -1).mean(0)
    d = inner-fv[inv].reshape(n, 3)[big].mean(1); i3 = inv.reshape(n, 3)[big].ravel(); wt = np.repeat(np.minimum(ar[big], 2), 3); s = np.bincount(i3, np.repeat(d, 3)*wt, u)/np.maximum(np.bincount(i3, wt, u), 1e-9); fv = np.clip(fv+.75*np.maximum(s, 0), .55, 1); a = fv[inv].reshape(n, 3)
    a[leaf] = np.clip(.62+.62*(a[leaf]-.40), .70, 1)*np.clip(.90+.14*N[leaf][..., 2], .80, 1)       # 花叶：朝下的一面、夹在花团之间的暗一点
    a[np.isin(M, ['M_Lamp', 'M_Sign', 'M_Water'])] = 1; q = M == 'M_Grass'; a[q] = np.clip(a[q]*lawn(P[q][..., 0], P[q][..., 1]), .55, 1); return a


def lawn(x, y):
    """草坪大块的深浅，几米一片，压在顶点色里，不占贴图。"""
    s = np.sin(x*.31+1.7*np.sin(y*.17+.4))*np.sin(y*.36+1.3*np.sin(x*.21+2.0))+.5*np.sin(x*.83+y*.47)*np.sin(y*.71-x*.39); return .945+.055*np.clip(s*1.4, -1, 1)


def chunks(F, slots=12):
    """按重心分到 4×3 块。某块材质超过 12 种时，把面数最少的那种挪给左右相邻、已经有这种材质的块。"""
    c = F['P'].mean(1); a = np.digitize(c[:, 0], COLS); b = np.digitize(c[:, 1], ROWS); M = F['M'].astype(str)
    for i in range(4):
        for j in range(3):
            while True:
                k = (a == i) & (b == j); n, m = np.unique(M[k], return_counts=True)
                if len(n) <= slots: break
                t, name, q = min((int(t), str(s), q) for s, t in zip(n, m) for q in (i-1, i+1) if ((a == q) & (b == j) & (M == s)).any()); a[k & (M == name)] = q
    return {f'V_{i}_{j}': (a == i) & (b == j) for i in range(4) for j in range(3)}


def mesh(name, F, mats, keep=None, uv=True, color=True):
    """三角面汤写成网格；绕 Z 转 180 度已经乘进顶点。"""
    s = slice(None) if keep is None else keep; P, N, U, M, C = F['P'][s], F['N'][s], F['U'][s], F['M'][s].astype(str), F['C'][s] if 'C' in F else None; P = P*[-1, -1, 1]; N = N*[-1, -1, 1]
    v, inv = np.unique(np.round(P.reshape(-1, 3), 4), axis=0, return_inverse=True); f = inv.reshape(-1, 3); ok = (f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 0] != f[:, 2]); f, N, U, M = f[ok], N[ok], U[ok], M[ok]; C = C[ok] if C is not None else None; n = len(f)
    used = [m for m in mats if (M == m).any()]; me = bpy.data.meshes.new(name); me.vertices.add(len(v)); me.vertices.foreach_set('co', v.astype(np.float32).ravel()); me.loops.add(n*3); me.loops.foreach_set('vertex_index', f.astype(np.int32).ravel()); me.polygons.add(n); me.polygons.foreach_set('loop_start', np.arange(0, n*3, 3, dtype=np.int32))
    [me.materials.append(mats[m]) for m in used]; idx = np.zeros(n, np.int32)
    for i, m in enumerate(used): idx[M == m] = i
    me.polygons.foreach_set('material_index', idx); me.polygons.foreach_set('use_smooth', np.zeros(n, bool))
    if uv: me.uv_layers.new(name='UVMap').data.foreach_set('uv', U.astype(np.float32).ravel())
    if color and C is not None: a = me.color_attributes.new('Col', 'BYTE_COLOR', 'CORNER'); a.data.foreach_set('color_srgb', (np.round(np.clip(C, 0, 1)*255)/255).astype(np.float32).ravel()); me.color_attributes.active_color = a
    me.update(calc_edges=True); me.normals_split_custom_set(N.reshape(-1, 3).astype(np.float32).tolist()) if uv else None; me.validate(); ob = bpy.data.objects.new(name, me); return ob


def export(path, root, objs):
    """根 Empty 在原点，网格直接挂在下面。导出时间写死，重跑才能逐字节一致。"""
    import datetime
    import io_scene_fbx.export_fbx_bin as fb

    class Fixed(datetime.datetime):
        @classmethod
        def now(cls, tz=None): return cls(2026, 4, 7, 8, 30, 0, 0, tz)
    fb.datetime = type('dt', (), {'datetime': Fixed, 'timezone': datetime.timezone, 'timedelta': datetime.timedelta}); sc = bpy.context.scene; e = bpy.data.objects.new(root, None); sc.collection.objects.link(e)
    for o in objs:
        if o.name not in sc.collection.objects: sc.collection.objects.link(o)
        o.parent = e
    bpy.context.view_layer.update(); bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in [e, *objs]]; bpy.context.view_layer.objects.active = e; bpy.ops.export_scene.fbx(filepath=str(path), **SETTINGS); return e
