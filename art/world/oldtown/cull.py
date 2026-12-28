"""剔除哪儿都看不见的三角面：从走得到的地方（人眼和相机高度）、山上、屋顶平台、外路和空中几圈往回打射线。"""
import math
import multiprocessing as mp
import numpy as np
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
import plan as PL


def eyes(I):
    """观察点：街面每 1.5 米一处、高 1.0/2.7/4.4；山上、台阶、屋顶平台；外路；空中几圈。"""
    ys, xs = np.nonzero(I['flood']); P_ = np.stack([I['ax'][xs], I['ax'][ys]], 1); _, i = np.unique(np.round(P_ / 1.5).astype(int), axis=0, return_index=True); G = P_[np.sort(i)]
    A = [np.column_stack([G, np.full(len(G), PL.H0 + h)]) for h in (.9, 2.6, 4.3)]
    q = np.stack(np.meshgrid(np.arange(-72, 2, 2.2), np.arange(-72, 5, 2.2)), -1).reshape(-1, 2); free = ~np.any([PL.inside(l['poly'], q) for l in PL.build_lots().L if l['h'] > .2], 0); q = q[free & PL.inside(PL.HILL, q)]; h = np.where(PL.inside(PL.TOP, q), PL.H2, PL.H1); A += [np.column_stack([q, h + e]) for e in (1.0, 2.8)]
    for a, b, w, za, zb in PL.STAIRS.values(): A.append(np.array([[*(a + (b - a) * t), za + (zb - za) * t + e] for t in np.linspace(0, 1, 6) for e in (1.2, 3.)]))
    import catpath as C; A.append(np.array([(C.FR @ np.array([x, y, z + e, 1.]))[:3] for x, y, z in C.WAY for e in (.9, 1.8, 3.)])); r = C._p3['poly'].mean(0); A.append(np.array([[r[0] + dx, r[1] + dy, C.TOPZ + .3 + e] for dx in (-2, 0, 2) for dy in (-2, 0, 2) for e in (.9, 1.8, 3.)]))
    t = np.arange(-86, 90, 5.); A.append(np.array([[*p, e] for p in [(x, v) for v in t for x in (76, 86, -79)] + [(v, y) for v in t for y in (76, 86, -80)] for e in (1.2, 3.2)], float))
    A += [np.array([[R * math.cos(a), R * math.sin(a), z] for a in np.arange(n) * 2 * math.pi / n]) for R, z, n in ((112, 14, 40), (100, 38, 40), (62, 62, 24), (30, 80, 10))]; return np.vstack(A)


def story():
    """剧情镜头会到的机位 {地点: (中心, 机位)}：坐在占卜桌前、绕到摊主身后、算力桌两侧、猫道尽头的屋顶、土地庙供桌前、拉面店门口。街面的观察点离得远，这些近景要单独查。"""
    import market as MK, catpath as C; from geo import T, face_yaw
    grid = lambda xs, ys, zs: [(x, y, z) for x in xs for y in ys for z in zs]; O = {}
    def put(n, x, y, z, yaw, c, P_): f = lambda p: (T(x, y, z) @ face_yaw(yaw) @ np.array([*p, 1.]))[:3]; O[n] = (f(c), np.array([f(p) for p in P_]))
    x, y, w, z = MK.POS['oracle']; put('oracle', x, y, z, w, (0, .8, 1.1), grid((-.5, -.25, 0, .25, .5), (-.3, -.9, -1.7), (1.1, 1.5, 1.9)) + grid((-.6, 0, .6), (1.36, 2.3), (1.2, 1.65)))
    x, y, w, z = MK.POS['chip']; put('chip', x, y, z, w, (-.2, .8, 1.1), grid((-1.7, -1.1, -.5, .1, .8, 1.5), (-.3, -.9, -1.7), (1.2, 1.6, 2.)) + grid((-1.3, -.5, .3), (1.5,), (1.25, 1.65)))
    c = C._p3['c']; put('roof', *c, PL.H0, C._p3['yaw'], (-1.9, 4.3, C.TOPZ + .3), grid((-2.1, -.9, .2), (3.0, 4.3, 5.1), (C.TOPZ + .8, C.TOPZ + 1.3, C.TOPZ + 1.8)))
    c = PL.bs(26.2, 0); put('shrine', *c, PL.H2, math.degrees(math.atan2(-PL.AA[0], -PL.AA[1])), (.4, -.5, .8), grid((-.8, 0, .8, 1.4), (-1.3, -1.9, -2.7), (.7, 1.2, 1.7)))
    put('ramen', -3.689, 19.82, PL.H0, 149.7, (0, 0, 1.5), grid((-3., -2., -1., 0, 1., 2.), (-1., -2.2), (1.2, 1.6))); return O


_G = {}


def _work(ij):
    G = _G; V, F, N, L, C, near, E, Ef, cast = (G[k] for k in ('V', 'F', 'N', 'L', 'C', 'near', 'E', 'Ef', 'cast')); out = []
    for i in G['idx'][ij[0]:ij[1]]:
        n, c = N[i], C[i]; s = [c] if L[i] < .02 else [c] + [c * .3 + V[k] * .7 for k in F[i]]; e = np.concatenate([E[near[i]], Ef]); e = [Vector(t) for t in e[(e - c) @ n > .03]]; seen = -1.
        for q in s:
            o = Vector(q + n * .004)
            for t in e:
                w = t - o
                if cast(o, w, w.length)[0] is None: seen = w.length; break
            if seen > 0: break
        out.append(seen)
    return out


def _close(job):
    G = _G; cast = G['cast']; V, F, N, C = G['V'], G['F'], G['N'], G['C']; E, ids = job; out = []; W = np.array([(1, 1, 1), (2.6, .2, .2), (.2, 2.6, .2), (.2, .2, 2.6), (1.4, 1.4, .2), (.2, 1.4, 1.4), (1.4, .2, 1.4)]) / 3
    for i in ids:
        n = N[i]; r = E - C[i]; d = np.linalg.norm(r, axis=1); q = [Vector(p) for p in W @ V[F[i]] + n * .003]; best = -1.
        for j in np.argsort(d):
            if r[j] @ n < .004: continue
            t = Vector(E[j])
            if any(cast(o, t - o, (t - o).length)[0] is None for o in q): best = d[j]; break
        out.append(best)
    return out


def close(a, s, opaque, R=4.2, workers=4):
    """剧情机位专查：每处四米内的面撒七个点，从任一机位看得到就留下，并把最近距离记进 s（紧跟在 sight 后面用，借它的遮挡体）。"""
    s = s.copy(); ok = np.isin(a['MI'], opaque) & (a['OB'] == 0) & (_G['L'] > 1e-10)
    for c, E in story().values():
        ix = np.nonzero(ok & (np.linalg.norm(_G['C'] - c, axis=1) < R))[0]; jobs = [(E, ix[k:k + 400]) for k in range(0, len(ix), 400)]
        with mp.get_context('fork').Pool(workers) as p: d = np.array([v for q in p.map(_close, jobs, chunksize=1) for v in q])
        hit = d > 0; ix, d = ix[hit], d[hit]; s[ix] = np.where(s[ix] < 0, d, np.minimum(s[ix], d))
    return s


def _first(j):
    """从一处往四面八方看，记下第一眼看到的正面里哪些是先前判成看不见的。"""
    G = _G; o = Vector(G['E'][j]); cast = G['cast']; an = .53 * j; c, s = math.cos(an), math.sin(an); out = []; nb = 0; lost = G['lost']
    for x, y, z in G['S']:
        d = Vector((c * x - s * y, s * x + c * y, z)); h = cast(o, d, 160)
        if h[0] is None: continue
        if h[1].dot(d) > 1e-4: nb += 1
        elif lost[h[2]]: out.append(h[2])
    return [] if nb > .08 * len(G['S']) else out


def regain(a, keep, lost, E, skip=(), K=1300, workers=4):
    """sight 每个面只查四个点，半遮着的大面会漏判。整场景再打一遍射线，把误剔的面找回来。返回各面被看到的次数。"""
    ix = np.nonzero((keep | lost) & ~np.isin(a['MI'], skip))[0]; F = a['F'][ix]; k = np.arange(K) + .5; ph = np.arccos(1 - 2 * k / K); th = math.pi * (1 + 5 ** .5) * k
    _G.update(E=E.tolist(), S=np.stack([np.cos(th) * np.sin(ph), np.sin(th) * np.sin(ph), np.cos(ph)], 1).tolist(), lost=lost[ix].tolist(), cast=BVHTree.FromPolygons(a['V'].tolist(), F.tolist(), all_triangles=True).ray_cast)
    with mp.get_context('fork').Pool(workers) as p: hit = [h for r in p.map(_first, range(len(E)), chunksize=4) for h in r]
    c = np.zeros(len(keep), np.int64); np.add.at(c, ix[np.array(hit, np.int64)], 1); return c


def edge(cast, p, n, t):
    """第一眼看到背面 (点 p，法线 n，距离 t) 时：贴着它迎面有没有反向的另一片。有就是从薄片夹缝边上钻进来的，不算洞。"""
    q = p + n * 5e-4; lim = max(.007, .004 * t); s = 0.
    for _ in range(4):
        u = cast(q, -n, lim + 6e-4 - s)
        if u[0] is None: return False
        if u[1].dot(n) < -.9: return True
        s += u[3] + 1e-5; q = u[0] - n * 1e-5
    return False


def _shoot(j):
    """从一处往四面八方看。只认正面；穿过背面后隔了 12 厘米以上才见到东西，就是露空。"""
    G = _G; o = Vector(G['E'][j]); cast = G['cast']; an = .37 * j; c, s = math.cos(an), math.sin(an); out = []; nb = 0
    for x, y, z in G['S']:
        d = Vector((c * x - s * y, s * x + c * y, z)); h = cast(o, d, 75)
        if h[0] is None: continue
        k = h[1].dot(d)
        if k < 1e-4: continue
        nb += 1; f, t = h[2], h[3]
        if k < .10 or t < .35: continue
        q = h[0] + d * .002; e = 99.
        for _ in range(12):
            u = cast(q, d, 75)
            if u[0] is None: break
            if u[1].dot(d) < 0: e = (u[0] - o).length - t; break
            q = u[0] + d * .002
        if e > .12 and not edge(cast, h[0], h[1], t): out.append((f, k / (t * t)))
    return [] if nb > .08 * len(G['S']) else out          # 这个点在实体里面


def leaks(a, keep, E, skip=(), n=6400, K=1300, workers=4):
    """找出会从背后看到的单面。游戏里背面不画，不补就是洞。返回要补背面的面号、露空射线数、逐面次数。n 为空就用全部观察点。"""
    ix = np.nonzero(keep & ~np.isin(a['MI'], skip))[0]; F = a['F'][ix]; V = a['V']; k = np.arange(K) + .5; ph = np.arccos(1 - 2 * k / K); th = math.pi * (1 + 5 ** .5) * k; E = E[np.sort(np.random.default_rng(5).permutation(len(E) - 114)[:n])] if n else E
    P = V[F]; N = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]); A = np.linalg.norm(N, axis=1) / 2; N /= np.maximum(2 * A, 1e-12)[:, None]; r = np.round(P * 1000).astype(np.int64); r = np.take_along_axis(r, np.lexsort((r[..., 2], r[..., 1], r[..., 0]), axis=1)[..., None], 1).reshape(len(F), 9)
    _, inv, cnt = np.unique(r, axis=0, return_inverse=True, return_counts=True); pair = cnt[inv.ravel()] > 1      # 正反两片叠在一处的双面片
    _G.update(E=E.tolist(), S=np.stack([np.cos(th) * np.sin(ph), np.sin(th) * np.sin(ph), np.cos(ph)], 1).tolist(), cast=BVHTree.FromPolygons(V.tolist(), F.tolist(), all_triangles=True).ray_cast)
    with mp.get_context('fork').Pool(workers) as p: hit = [h for r in p.map(_shoot, range(len(E)), chunksize=4) for h in r]
    if not hit: return ix[:0], 0, ix[:0]
    f, w = np.array([h[0] for h in hit]), np.array([h[1] for h in hit]); o = ~pair[f]; f, w = f[o], w[o]; c = np.bincount(f, minlength=len(F)); big = np.zeros(len(F)); np.maximum.at(big, f, w); big *= A; leaf = a['MI'][ix] == _G['leaf']
    ok = (c > 0) & np.where(leaf, c > 7, (c > 2) | (big > 4e-4)); ed = {}                      # 同一块平面的另一半三角一起补
    for q in range(len(F)):
        for i in range(3): ed.setdefault((min(F[q, i], F[q, i - 1]), max(F[q, i], F[q, i - 1])), []).append(q)
    sel = np.nonzero(ok)[0]; more = {g for q in sel for i in range(3) for g in ed[(min(F[q, i], F[q, i - 1]), max(F[q, i], F[q, i - 1]))] if N[q] @ N[g] > .9995 and not pair[g]}; sel = np.array(sorted(more | set(sel.tolist()))); return ix[sel], len(f), c[sel]


def fuse(a, keep, kill, dist, tol=.0018, far=.2):
    """细边不挖掉，改成捏合：窄条的短边收成一点，落在相邻大面的交线上，倒角变直角，不留缝。kill 是要去掉的面，dist 是每个面最近的观察距离。返回新顶点和还留着的面。"""
    V, F, SM = a['V'], a['F'], a['SM']; n = len(V); ob = np.zeros(n, np.int64); ob[F] = a['OB'][:, None]
    q = np.round(V * 2000).astype(np.int64) + 400000; w = np.unique((q[:, 0] * 1000003 + q[:, 1]) * 1000003 + q[:, 2] + ob * 7919, return_inverse=True)[1]; W = w[F]; nw = int(w.max()) + 1
    P = V[F]; N = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]); A = np.linalg.norm(N, axis=1); N = N / np.maximum(A, 1e-12)[:, None]; A = A / 2
    k = np.nonzero(kill)[0]; e = np.stack([np.linalg.norm(P[k][:, i] - P[k][:, (i + 1) % 3], axis=1) for i in range(3)], 1); i = e.argmin(1); m = e.min(1); ok = (m < tol * dist[k]) & (m < far); k, i = k[ok], i[ok]
    lim = np.full(nw, 1e9); kv = np.nonzero(keep)[0]; np.minimum.at(lim, W[kv].ravel(), np.repeat(dist[kv], 3)); bad = np.zeros(nw, bool); live = keep & ~kill; pos = np.zeros((nw, 3)); pos[w] = V
    for turn in range(6):                                   # 捏得太远或者把别的面翻过去的，退回来
        u, v = W[k, i], W[k, (i + 1) % 3]; o = ~(bad[u] | bad[v]); lab = connected_components(coo_matrix((np.ones(o.sum()), (u[o], v[o])), (nw, nw)), False)[1]; size = np.bincount(lab, minlength=nw); big = size[lab] > 1
        L = lab[W]; f, c = np.nonzero(big[W] & live[:, None]); l = L[f, c]; x0 = np.zeros((nw, 3)); cn = np.bincount(lab, minlength=nw); [np.add.at(x0[:, t], lab, pos[:, t]) for t in range(3)]; x0 /= np.maximum(cn, 1)[:, None]
        g = A[f] / (A[f] + 4e-4); p = P[f, c] - x0[l]; nn = N[f]; M = np.zeros((nw, 3, 3)); b = np.zeros((nw, 3)); cen = np.zeros((nw, 3)); tot = np.zeros(nw); np.add.at(M, l, g[:, None, None] * nn[:, :, None] * nn[:, None, :]); np.add.at(b, l, (g * (nn * p).sum(1))[:, None] * nn); np.add.at(cen, l, g[:, None] * p); np.add.at(tot, l, g); cen /= np.maximum(tot, 1e-9)[:, None]
        eps = .01; M += np.eye(3) * eps; b += eps * cen; j = np.nonzero(size > 1)[0]; x = x0.copy(); x[j] += np.linalg.solve(M[j], b[j][..., None])[..., 0]
        d = np.linalg.norm(pos - x[lab], axis=1) * big;  cl = np.full(nw, 1e9); np.minimum.at(cl, lab, lim); dm = np.zeros(nw); np.maximum.at(dm, lab, d); wrong = (dm > np.minimum(tol * 1.2 * cl, far)) & (size > 1)
        new = np.where(big[:, None], x[lab], pos)[w]; new = np.where(big[w][:, None], new, V); T = live & big[W].any(1); t = np.nonzero(T)[0]; dead = (L[t][:, 0] == L[t][:, 1]) | (L[t][:, 1] == L[t][:, 2]) | (L[t][:, 2] == L[t][:, 0]); R = new[F[t]]; NN = np.cross(R[:, 1] - R[:, 0], R[:, 2] - R[:, 0]); NN /= np.maximum(np.linalg.norm(NN, axis=1), 1e-12)[:, None]; flip = ~dead & ((NN * N[t]).sum(1) < .5) & ~SM[t]
        for q_ in t[flip]:
            for z in L[q_]: wrong[z] |= size[z] > 1
        if not wrong.any(): break
        bad |= wrong[lab] & big
    gone = np.zeros(len(F), bool); D = (L[:, 0] == L[:, 1]) | (L[:, 1] == L[:, 2]) | (L[:, 2] == L[:, 0]); gone[D & keep] = True; return new, keep & ~gone


def twin(a, ix):
    """给这些面各加一个反向的，往背后挪 2 毫米。"""
    F = a['F'][ix]; V = a['V']; P = V[F]; N = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]); N /= np.maximum(np.linalg.norm(N, axis=1), 1e-12)[:, None]; n, k = len(V), len(ix); b = dict(a); v = F.ravel()
    b['V'] = np.concatenate([V, (P - N[:, None] * .002).reshape(-1, 3)]); b['F'] = np.concatenate([a['F'], (np.arange(3 * k).reshape(-1, 3) + n)[:, ::-1]]); b['UV'] = np.concatenate([a['UV'], a['UV'][ix][:, ::-1]])
    for c, m in (('AO', .86), ('WD', 1.)): b[c] = np.concatenate([a[c], a[c][v] * m])
    for c in ('MI', 'SM', 'RN', 'OB', 'TG'): b[c] = np.concatenate([a[c], a[c][ix]])
    b['SM'][len(a['F']):] = False; return b


def sight(a, E, opaque, K=70, far=220, workers=4):
    """a 为 geo.arrays()；返回每个面最近从多远处看得到（米），-1 为哪儿都看不见。opaque 之外的材质（叶子、玻璃、水）不挡视线，也不参加，记 0。"""
    from scipy.spatial import cKDTree
    V, F, MI = a['V'], a['F'], a['MI']; P0, P1, P2 = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]; N = np.cross(P1 - P0, P2 - P0); L = np.linalg.norm(N, axis=1); N = N / np.maximum(L, 1e-12)[:, None]; C = (P0 + P1 + P2) / 3; op = np.isin(MI, opaque); occ = op & (a['OB'] == 0)
    bvh = BVHTree.FromPolygons(V.tolist(), F[occ].tolist(), all_triangles=True); near = cKDTree(E).query(C, k=K, workers=workers)[1]; Ef = E[np.random.default_rng(3).permutation(len(E))[:far]]; Ef = np.concatenate([Ef, E[-114:]])
    idx = np.nonzero(op & (a['OB'] == 0) & (L > 1e-10))[0]; idx = np.random.default_rng(9).permutation(idx); _G.update(V=V, F=F, N=N, L=L, C=C, near=near, E=E, Ef=Ef, cast=bvh.ray_cast, idx=idx); n = len(idx); st = 4000; jobs = [(k, min(k + st, n)) for k in range(0, n, st)]
    with mp.get_context('fork').Pool(workers) as p: r = p.map(_work, jobs, chunksize=1)
    m = np.zeros(len(F)); m[idx] = [v for q in r for v in q]; return m
