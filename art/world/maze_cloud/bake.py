"""射线活儿都在这里（Embree，四个进程）：剔除永远看不见的面、烘顶点 AO。结果与进程数无关。"""
import multiprocessing as mp
import numpy as np
from embreex import rtcore_scene as rtcs
from embreex.mesh_construction import TriangleMesh
from geo import MID, RECT

CLEAR = [MID[m] for m in ('M_Glass', 'M_Leaf', 'M_Paper')]                # 透得过去的，不当遮挡物
_scene = None


def opaque(parts, mat):
    """哪些面算遮挡物：玻璃、叶片、纸不算；树篱的大面（贴图那一块是满的）算。"""
    ok = ~np.isin(mat, CLEAR); uv = np.concatenate([a[2] for a in parts.values()]); lf = np.nonzero(mat == MID['M_Leaf'])[0]
    for n in ('hedge', 'hedge_x'): r = RECT['leaf'][n]; q = uv[lf]; ok[lf[((q[:, :, 0] >= r[0] - 1e-6) & (q[:, :, 0] <= r[2] + 1e-6) & (q[:, :, 1] >= r[1] - 1e-6) & (q[:, :, 1] <= r[3] + 1e-6)).all(1)]] = True
    return ok


class Rays:
    """一堆三角面 → 可以大批量发射线的场景。"""
    def __init__(s, tri): s.sc = rtcs.EmbreeScene(); s.mesh = TriangleMesh(s.sc, np.ascontiguousarray(tri, np.float32)); s.sc.run(np.zeros((1, 3), np.float32), np.ones((1, 3), np.float32))
    def hit(s, o, d, far=1e6):
        """命中的面号，没打中 -1。"""
        return s.sc.run(np.ascontiguousarray(o, np.float32), np.ascontiguousarray(d, np.float32), dists=np.broadcast_to(np.float32(far), (len(o),)).copy())
    def blocked(s, o, d, far): return s.sc.run(np.ascontiguousarray(o, np.float32), np.ascontiguousarray(d, np.float32), dists=np.broadcast_to(np.float32(far), (len(o),)).copy(), query='OCCLUDED') >= 0
    def dist(s, o, d, far): return s.sc.run(np.ascontiguousarray(o, np.float32), np.ascontiguousarray(d, np.float32), dists=np.broadcast_to(np.float32(far), (len(o),)).copy(), query='DISTANCE')


def pool(fn, jobs, tri, n=4):
    """把场景建好再分叉，子进程共用同一份。"""
    global _scene
    _scene = Rays(tri)
    with mp.get_context('fork').Pool(n) as p: return p.map(fn, jobs, chunksize=1)


def soup(parts):
    """{名: 数组} → 全部三角面 (n,3,3)、法线、材质、每个物体的起止。"""
    t = []; m = []; at = {}; k = 0
    for n, a in parts.items(): t.append(a[0][a[1]]); m.append(a[3]); at[n] = (k, k + len(a[1])); k += len(a[1])
    t = np.concatenate(t); n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]); ar = np.linalg.norm(n, axis=1); return t, n / np.maximum(ar, 1e-12)[:, None], ar / 2, np.concatenate(m), at


# ---------------------------------------------------------------- 剔除
BARY = np.array([(1, 1, 1), (8, 1, 1), (1, 8, 1), (1, 1, 8), (4, 4, 1), (1, 4, 4), (4, 1, 4), (5, 2, 2), (2, 5, 2), (2, 2, 5), (14, 1, 1), (1, 14, 1), (1, 1, 14)], float); BARY /= BARY.sum(1)[:, None]


def _see(job):
    """这一小块空间里的三角面：先问最近的眼睛，再问远处的，问到有人看得见为止。"""
    tri, nor, area, eyes, seed = job; n = len(tri); seen = np.zeros(n, bool); c = tri.mean((0, 1)); d2 = ((eyes - c) ** 2).sum(1); o = np.argsort(d2, kind='stable'); rs = np.random.RandomState(seed); near = o[:90]; far = o[90:]; far = far[d2[far] < 85 ** 2]; far = far[rs.permutation(len(far))[:150]]; cand = eyes[np.concatenate([near, far])]
    k = np.where(area < .3, 4, np.where(area < 2, 7, 13))
    for q in range(13):
        i = np.nonzero(~seen & (k > q))[0]
        if not len(i): continue
        p = (tri[i] * BARY[q][None, :, None]).sum(1) + nor[i] * .008
        for a in range(0, len(cand), 24):
            j = np.nonzero(~seen[i])[0]
            if not len(j): break
            e = cand[a:a + 24]; v = e[None] - p[j][:, None]; L = np.linalg.norm(v, axis=2); front = (v * nor[i][j][:, None]).sum(2) > .02 * L; J, E = np.nonzero(front)
            if not len(J): continue
            free = ~_scene.blocked(p[j][J], v[J, E] / L[J, E][:, None], L[J, E] - .02); hit = np.unique(J[free]); seen[i[j[hit]]] = True
    return seen


def cull(parts, eyes, sky=True, verbose=True):
    """返回剔除后的 parts。任何一个 1.6～3.4 米高的站位看得见的面都留；大块的面从天上看得见也留（俯视图、投影用）。"""
    tri, nor, area, mat, at = soup(parts); solid = opaque(parts, mat); key = np.floor(tri.mean(1) / 3.3).astype(int); u, inv = np.unique(key, axis=0, return_inverse=True); inv = inv.ravel(); order = np.argsort(inv, kind='stable'); cut = np.searchsorted(inv[order], np.arange(len(u) + 1)); jobs = []
    for i in range(len(u)): k = order[cut[i]:cut[i + 1]]; jobs.append((tri[k], nor[k], area[k], eyes, i))
    r = pool(_see, jobs, tri[solid]); seen = np.zeros(len(tri), bool)
    for i in range(len(u)): seen[order[cut[i]:cut[i + 1]]] = r[i]
    n0 = seen.sum()
    if sky:
        big = np.nonzero(~seen & (area > .30))[0]; D = [(0, 0, 1.)] + [(np.cos(a) * .72, np.sin(a) * .72, .69) for a in np.arange(8) / 8 * np.pi * 2]; s = Rays(tri[solid])
        for d in D:
            d = np.array(d); j = big[~seen[big] & (nor[big] @ d > .05)]
            for q in (0, 1, 2, 3): p = (tri[j] * BARY[q][None, :, None]).sum(1) + nor[j] * .01; seen[j[~s.blocked(p, np.broadcast_to(d, p.shape), 400.)]] = True
    n1 = seen.sum(); out = {}; keep = {}
    for n, a in parts.items():
        lo, hi = at[n]; k = keep[n] = seen[lo:hi]; F = a[1][k]; use, new = np.unique(F, return_inverse=True); out[n] = [a[0][use], new.reshape(-1, 3), a[2][k], a[3][k], a[4][k], a[5][use], a[6][k]]
    if verbose: print('剔除：', len(tri), '→ 人看得见', n0, '＋天上看得见', n1 - n0, '=', n1)
    return out, keep


# ---------------------------------------------------------------- AO
def _dirs(n):
    i = np.arange(n) + .5; r = np.sqrt(i / n); a = np.pi * (1 + 5 ** .5) * i; return np.stack([r * np.cos(a), r * np.sin(a), np.sqrt(1 - r * r)], 1)


def _occ(job):
    p, n, far, dirs = job; t = np.where(np.abs(n[:, 2:3]) < .9, np.array([[0, 0, 1.]]), np.array([[1., 0, 0]])); x = np.cross(t, n); x /= np.linalg.norm(x, axis=1)[:, None]; y = np.cross(n, x); m = len(dirs); d = (x[:, None] * dirs[None, :, :1] + y[:, None] * dirs[None, :, 1:2] + n[:, None] * dirs[None, :, 2:]).reshape(-1, 3); L = _scene.dist(np.repeat(p, m, 0), d, far); return np.clip(1 - L.reshape(len(p), m) / far, 0, 1).mean(1)


def ao(parts, occluders, far=2.8, rays=48, floor=.55, gain=1.25):
    """逐角 AO：采样点往面心挪一点（躲开插在柱子里的墙角），同一位置同一朝向的角取平均。返回 {名: R}。"""
    T, _, _, M, _ = soup(occluders); T = T[~np.isin(M, [MID['M_Glass']])]; tri, nor, area, mat, at = soup(parts); C = tri.mean(1, keepdims=True); v = C - tri; L = np.linalg.norm(v, axis=2, keepdims=True); P = tri + v * np.minimum(.33, .30 / np.maximum(L, 1e-6)); N = np.repeat(nor[:, None], 3, 1)
    sm = np.concatenate([a[4] for a in parts.values()]); k = 0; VN = np.zeros_like(N)
    for n, a in parts.items(): m = len(a[1]); w = np.zeros((len(a[0]), 3)); np.add.at(w, a[1].ravel(), np.repeat(nor[k:k + m] * area[k:k + m, None], 3, 0)); w /= np.maximum(np.linalg.norm(w, axis=1), 1e-12)[:, None]; VN[k:k + m] = w[a[1]]; k += m
    N = np.where(sm[:, None, None], VN, N); key = np.concatenate([np.round(tri.reshape(-1, 3) / .004), np.round(N.reshape(-1, 3) * 6)], 1).astype(np.int64); _, inv = np.unique(key, axis=0, return_inverse=True); inv = inv.ravel(); n = inv.max() + 1; cnt = np.bincount(inv, minlength=n)
    q = np.stack([np.bincount(inv, P.reshape(-1, 3)[:, i], n) / cnt for i in range(3)], 1); m = np.stack([np.bincount(inv, N.reshape(-1, 3)[:, i], n) / cnt for i in range(3)], 1); m /= np.maximum(np.linalg.norm(m, axis=1), 1e-9)[:, None]; dirs = _dirs(rays); q = q + m * .012; B = 20000
    r = np.concatenate(pool(_occ, [(q[i:i + B], m[i:i + B], far, dirs) for i in range(0, n, B)], T)); R = np.clip(1 - (1 - floor) * np.clip(r * gain, 0, 1), floor, 1)[inv].reshape(-1, 3); return {k: R[a:b].ravel() for k, (a, b) in at.items()}
