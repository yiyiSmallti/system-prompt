"""静默书库：删掉从任何能走到的地方都看不见的小面，把面数留给看得见的细节。

相机撒在实际可走的格子上方（0.5–4.6 米，等于跟拍相机能到的范围）和竖井中空处，外加正上方的俯视。
先从这些相机往四面八方撒两百多万条光线，打中的面直接留下；没打中的再逐面对着相机打光线：碰到背面算透（引擎里是单面的），镂空和玻璃不挡；一次都没看见的才删。边长 1.6 米以上的大面一律保留。
"""
import multiprocessing as mp
import numpy as np
import kit as K
import level as L
import nav

NEAR, FAR, REACH, BLOCK, SHOTS, BATCH = 40, 48, 62.0, 6.0, 24, 110000
_d = None

def cameras(col, rng):
    G = nav.Grid(col); lab = G.labels(); s = G.near((0, 2.2, 0)); ok = lab == lab[s[0]]; xy, z = G.xy[ok], G.z[ok]
    key = np.floor(np.c_[xy / 1.9, z / 2.0]).astype(np.int64); p = rng.permutation(len(key)); _, first = np.unique(key[p], axis=0, return_index=True); i = p[first]; C = [np.c_[xy[i] + rng.uniform(-.1, .1, (len(i), 2)), z[i] + h] for h in (.5, 1.6, 3.0, 4.6)]
    a, r = rng.uniform(0, 2 * np.pi, 500), 11.4 * np.sqrt(rng.random(500)); C.append(np.c_[L.WELL[0] + r * np.cos(a), L.WELL[1] + r * np.sin(a), rng.uniform(-7, 11.5, 500)]); return np.concatenate(C), np.c_[xy, z]

def _clear(T, o, p):
    v = p - o; l = float(np.linalg.norm(v)); v = v / l; o = np.array(o, float); left = l - .012
    for _ in range(12):
        h, n, _i, dist = T.ray_cast(o.tolist(), v.tolist(), left)
        if h is None: return True
        if n[0] * v[0] + n[1] * v[1] + n[2] * v[2] < 0: return False                        # 正面挡住了
        left -= dist + .004; o = np.array(h, float) + v * .004                              # 背面在引擎里看得穿
        if left <= 0: return True
    return False

def dedupe(w, name='V'):
    """两件东西各画了一遍的同一块面（四角相同、朝向相同）只留先画的那块，不然会闪。返回删掉的四边形数。"""
    b = w.g.bufs[name]; n = b.n; P = b.P[:n]; d = np.cross(P[:, 2] - P[:, 0], P[:, 3] - P[:, 1]); d /= np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-12); q = np.round(P * 2000).astype(np.int64); o = np.lexsort((q[..., 2], q[..., 1], q[..., 0]), axis=1); q = np.take_along_axis(q, o[..., None], 1).reshape(n, 12)
    _, first = np.unique(np.c_[q, np.round(d * 20).astype(np.int64)], axis=0, return_index=True); keep = np.zeros(n, bool); keep[first] = True; b.keep(keep); return int(n - keep.sum())

def _shoot(seed):
    """随机相机、随机方向，记下第一眼看到的面。"""
    T, stand = _d[4], _d[5]; rg = np.random.default_rng(7000 + seed); hit = set(); E = stand[rg.integers(len(stand), size=BATCH // 50)] + np.c_[np.zeros((BATCH // 50, 2)), rg.uniform(.5, 4.6, BATCH // 50)]
    D = rg.normal(size=(len(E), 50, 3)); D[..., 2] *= .8; D /= np.linalg.norm(D, axis=2, keepdims=True)
    for e, ds in zip(E, D):
        for d in ds:
            o, v, left = e, d.tolist(), 95.0
            for _ in range(12):
                h, n, i, dist = T.ray_cast(o.tolist(), v, left)
                if h is None: break
                if n[0] * v[0] + n[1] * v[1] + n[2] * v[2] < 0: hit.add(i); break
                left -= dist + .004; o = np.array(h, float) + d * .004
                if left <= 0: break
    return np.fromiter(hit, np.int64, len(hit))

def _see(ids):
    """一个街区里的面：先用街区共用的相机表快筛，剩下的再逐面细查。"""
    P, N, two, cams, T = _d[:5]; rg = np.random.default_rng(int(ids[0]) + 11); out = np.ones(len(ids), bool); C = P[ids].mean(1); m = C.mean(0); dm = np.linalg.norm(cams - m, axis=1); near = np.argpartition(dm, 150)[:150]; far = np.nonzero(dm < 45)[0]; pool = cams[np.r_[near, rg.choice(far, min(len(far), 170), False)]]; todo = []
    F = (N[ids] @ pool.T) - (N[ids] * C).sum(1)[:, None] > .05
    for k, i in enumerate(ids):
        j = np.nonzero(F[k] | two[i])[0]
        if (two[i] or N[i][2] > .05) and _clear(T, C[k] + [.013, .017, 60.0], C[k]): continue
        for e in rg.permutation(j)[:7]:
            if _clear(T, pool[e], (P[i] * rg.dirichlet((1, 1, 1, 1))[:, None]).sum(0) * .998 + C[k] * .002): break
        else: todo.append(k)
    for k in todo:
        i = ids[k]; q = P[i]; c = C[k]; dv = cams - c; dist = np.sqrt((dv * dv).sum(1)); ok = dist < REACH
        if not two[i]: ok &= dv @ N[i] > .01 * dist
        j = np.nonzero(ok)[0]
        if len(j):
            n = min(NEAR, len(j)); near = j[np.argpartition(dist[j], n - 1)[:n]]
            for m, e in enumerate(np.r_[near[rg.permutation(n)], rg.choice(j, min(len(j), FAR), False)]):
                t = rg.dirichlet((.6, .6, .6, .6)) if m % 3 else np.full(4, .25)
                if _clear(T, cams[e], (q * t[:, None]).sum(0) * .998 + c * .002): break
            else: out[k] = False
        else: out[k] = False
    return ids, out

def run(w, procs=4):
    """就地删掉静态件 V 里看不见的面，返回删掉的四边形数。"""
    global _d
    from mathutils.bvhtree import BVHTree
    rng = np.random.default_rng(20260417); b = w.g.bufs['V']; n = b.n; P = b.P[:n].astype(float); d = np.cross(P[:, 2] - P[:, 0], P[:, 3] - P[:, 1]); N = d / np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-12)
    two = np.isin(b.M[:n], [K.MATS.index(m) for m in ('M_Foliage', 'M_Glass', 'M_Beam')]); V = P[~two].reshape(-1, 3); T = BVHTree.FromPolygons(V.tolist(), np.arange(len(V)).reshape(-1, 4).tolist())
    cams, stand = cameras(w.col['C_static'], rng); _d = (P, N, two, cams, T, stand); one = np.nonzero(~two)[0]; edge = np.linalg.norm(P - np.roll(P, 1, 1), axis=2).max(1); todo = edge < 1.6
    with mp.get_context('fork').Pool(procs) as pool:
        for h in pool.imap(_shoot, range(SHOTS)): todo[one[h]] = False
    ids = np.nonzero(todo)[0]; blk = np.floor(P[ids].mean(1) / BLOCK).astype(np.int64); order = np.lexsort(blk.T); ids = ids[order]; blk = blk[order]; cut = np.nonzero((np.diff(blk, axis=0) != 0).any(1))[0] + 1; parts = [q for a in np.split(ids, cut) for q in np.array_split(a, max(1, len(a) // 900))]
    with mp.get_context('fork').Pool(procs) as pool: R = pool.map(_see, parts, chunksize=1)
    keep = np.ones(n, bool)
    for i, o in R: keep[i[~o]] = False
    b.keep(keep); _d = None; return n - b.n
