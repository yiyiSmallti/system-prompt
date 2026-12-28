"""可达性：在碰撞体上铺 0.25 米的格子，半径 0.4 米的人从出生点能走到哪儿；路网也从这里长出来。"""
import math
import numpy as np
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree


class Nav:
    def __init__(s, V, F, seeds, cell=.25, r=.4, top=9.5, zmin=-.05, zmax=7.2, extra=None):
        """V,F 碰撞三角面；extra 另加的挡路箱子 [(V,F)]。"""
        if extra:
            Vs, Fs, k = [V], [F], len(V)
            for v, f in extra: Vs.append(v); Fs.append(np.asarray(f) + k); k += len(v)
            V, F = np.vstack(Vs), np.vstack(Fs)
        s.V, s.F, s.c, s.r = V, F, cell, r; N = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); N /= np.maximum(np.linalg.norm(N, axis=1), 1e-12)[:, None]; s.bvh = BVHTree.FromPolygons(V.tolist(), F.tolist(), all_triangles=True); up = np.abs(N[:, 2]) > .6; s.wal = BVHTree.FromPolygons(V.tolist(), F[~up].tolist(), all_triangles=True)
        n = s.n = int(round(146 / cell)); ax = s.ax = -73 + (np.arange(n) + .5) * cell; P_, I_ = [], []; cast = s.bvh.ray_cast; near = s.wal.find_nearest; D = Vector((0, 0, -1))
        for iy in range(n):
            y = float(ax[iy])
            for ix in range(n):
                x = float(ax[ix]); z = top; last = 99.
                for _ in range(5):
                    h, nr, _i, _d = cast(Vector((x, y, z)), D)
                    if h is None or h.z < zmin: break
                    if last - h.z > 1.7 and abs(nr.z) > .6 and h.z < zmax and near(Vector((x, y, h.z + .56)), r)[0] is None and near(Vector((x, y, h.z + 1.25)), r)[0] is None: P_.append((x, y, h.z)); I_.append((ix, iy))
                    last = h.z; z = h.z - .03
        s.P = np.array(P_); s.I = np.array(I_); s._link(seeds)

    def _link(s, seeds):
        from scipy import sparse as sp; from scipy.sparse.csgraph import connected_components
        key = s.I[:, 1] * s.n + s.I[:, 0]; o = np.lexsort((s.P[:, 2], key)); s.P, s.I, key = s.P[o], s.I[o], key[o]; first = np.full(s.n * s.n + 1, -1); u, i, c = np.unique(key, return_index=True, return_counts=True); first[u] = i; cnt = np.zeros(s.n * s.n + 1, int); cnt[u] = c; s.first, s.cnt = first, cnt; A, B, W = [], [], []
        for dx, dy in ((1, 0), (0, 1), (1, 1), (1, -1)):
            nx, ny = s.I[:, 0] + dx, s.I[:, 1] + dy; ok = (nx < s.n) & (ny < s.n) & (ny >= 0); k = np.where(ok, ny * s.n + nx, s.n * s.n); L = math.hypot(dx, dy) * s.c
            for j in range(int(cnt.max())):
                m = cnt[k] > j; a = np.nonzero(m)[0]; b = first[k[a]] + j; d = np.abs(s.P[a, 2] - s.P[b, 2]); g = d <= .30 * math.hypot(dx, dy); A.append(a[g]); B.append(b[g]); W.append(np.hypot(L, d[g]))
        s.A, s.B, s.W = np.concatenate(A), np.concatenate(B), np.concatenate(W); m = len(s.P); _, lab = connected_components(sp.coo_matrix((s.W, (s.A, s.B)), shape=(m, m)), directed=False); s.lab = lab; keep = {int(lab[s.idx(p, any_=True)]) for p in seeds}; s.ok = np.isin(lab, list(keep))

    def idx(s, p, any_=False, rad=1.5):
        """离 p 最近的格子编号。"""
        d = np.abs(s.P[:, 0] - p[0]) + np.abs(s.P[:, 1] - p[1]) + 1.5 * np.abs(s.P[:, 2] - p[2]); d = d if any_ else np.where(s.ok, d, 1e9); return int(d.argmin())

    def gap(s, p):
        """离最近的可达格子多远 (水平, 竖直)。"""
        q = s.P[s.ok]; d = np.hypot(q[:, 0] - p[0], q[:, 1] - p[1]); z = np.abs(q[:, 2] - p[2]); k = np.where(z < 1.1, d, 1e9).argmin(); return float(d[k]), float(z[k])

    def clear(s):
        """每个可达格子离最近竖面的距离。"""
        s.clr = np.zeros(len(s.P)); f = s.wal.find_nearest
        for i in np.nonzero(s.ok)[0]: q = f(Vector((s.P[i, 0], s.P[i, 1], s.P[i, 2] + .9)), 4.); s.clr[i] = 4. if q[0] is None else q[3]
        return s.clr

    def graph(s, power=1.6):
        from scipy import sparse as sp
        m = s.ok[s.A] & s.ok[s.B]; c = np.minimum(s.clr[s.A[m]], s.clr[s.B[m]]); w = s.W[m] * (1 + power * np.clip(1.5 - c, 0, 1.1) ** 2 * 2); n = len(s.P); return sp.coo_matrix((w, (s.A[m], s.B[m])), shape=(n, n)).tocsr()

    def snap(s, p, rad=1.2):
        """p 附近最空的格子。"""
        d = np.hypot(s.P[:, 0] - p[0], s.P[:, 1] - p[1]); k = np.nonzero(s.ok & (d < rad) & (np.abs(s.P[:, 2] - p[2]) < .8))[0]
        if not len(k): return s.idx(p)
        return int(k[(np.minimum(s.clr[k], 2.2) - .35 * d[k]).argmax()])

    def seg(s, a, b):
        """a-b 直线能不能走；返回最小净空，不通为 0。"""
        L = np.linalg.norm(b - a); n = max(2, int(L / .12)); q = a + (b - a) * np.linspace(0, 1, n + 1)[:, None]; i = np.clip(((q[:, :2] + 73) / s.c).astype(int), 0, s.n - 1); k = i[:, 1] * s.n + i[:, 0]; best = np.full(len(q), -1)
        for j in range(3): m = s.cnt[k] > j; t = np.where(m, s.first[k] + j, 0); g = m & s.ok[t] & (np.abs(s.P[t, 2] - q[:, 2]) < .24); best = np.where(g, t, best)
        return 0. if (best < 0).any() else float(s.clr[best].min())


def network(s, pts, reach=15., log=None):
    """pts: [(x,y,z)] 关键点。返回 (节点数组, [(i,j,宽)])：相对邻域图，边沿净空大的地方走，再拉直。"""
    from scipy.sparse.csgraph import dijkstra
    G = s.graph(); K = []; seen = []
    for p in pts:
        i = s.snap(p)
        if i in seen or any(np.linalg.norm(s.P[i] - s.P[j]) < 2.2 for j in seen): continue
        seen.append(i)
    K = np.array(seen); D = np.full((len(K), len(K)), np.inf); PR = {}
    for a, i in enumerate(K): d, pr = dijkstra(G, directed=False, indices=int(i), return_predecessors=True, limit=reach * 1.8); D[a] = d[K]; PR[a] = pr
    n = len(K); E = []
    for a in range(n):
        for b in range(a + 1, n):
            if not np.isfinite(D[a, b]): continue
            if not (np.maximum(D[a], D[b]) < D[a, b] * .97)[[k for k in range(n) if k not in (a, b)]].any(): E.append((a, b))
    N = [s.P[i] for i in K]; out = []
    def add(p, a, b):
        for i, q in enumerate(N):                           # 和已有的点并在一起，前提是两头照样走得通
            if np.linalg.norm(q - p) < .8 and i != a and s.seg(N[a], q) > .4 and s.seg(q, b) > .4: return i
        N.append(p); return len(N) - 1
    for a, b in E:
        path = [int(K[b])]
        while path[-1] != K[a]: path.append(int(PR[a][path[-1]]))
        path = path[::-1]; i = 0; last = a
        while i < len(path) - 1:
            hi = len(path) - 1; j = i + 1
            for t in range(hi, i, -1):
                w = s.seg(s.P[path[i]], s.P[path[t]])
                if w >= min(.62, max(.42, .75 * float(s.clr[path[i:t + 1]].min()))): j = t; break
            m = b if j == hi else add(s.P[path[j]], last, s.P[path[min(j + 3, hi)]]); w = max(s.seg(N[last], N[m]), .4)
            if m != last: out.append((last, m, w)); last = m
            i = j
    ed = {}
    for a, b, w in out: k = (min(a, b), max(a, b)); ed[k] = max(ed.get(k, 0), w)
    return np.array(N), [(a, b, round(min(5.6, 2 * w), 2)) for (a, b), w in sorted(ed.items())]
