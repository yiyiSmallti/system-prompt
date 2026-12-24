"""静默书库：碰撞体上的可走性检查。把碰撞体切成 0.25 米的格子，多层地面都算，角色半径 0.4 米、能迈 0.35 米。"""
import math
import multiprocessing as mp
import numpy as np

RAD, STEP, CELL = .40, .35, .25
X0, X1, Y0, Y1, LAY = -67.9863, 68.0, -.9907, 134.0, 4                                    # 零头是为了不让射线正好打在共边上
_job = None

def bvh(tris):
    from mathutils.bvhtree import BVHTree
    V = np.asarray(tris, float).reshape(-1, 3); return BVHTree.FromPolygons(V.tolist(), np.arange(len(V)).reshape(-1, 3).tolist(), all_triangles=True)

class Nav:
    """单点查询：地面高度、能不能站人、能不能沿直线走过去。"""
    def __init__(s, tris): s.t = bvh(tris)
    def floor(s, x, y, z, up=.6, down=1.0):
        q = z + up; x += .0011; y += .0007                                                # 错开一点，免得正好落在两块面的共边上
        while True:
            h, n, _, _ = s.t.ray_cast((x, y, q), (0, 0, -1), up + down)
            if h is None or h.z < z - down: return None
            if n.z > .75: return h.z
            q = h.z - .01
    def clear(s, x, y, z, r=RAD): return s.t.find_nearest((x, y, z + .76), r)[0] is None and s.t.find_nearest((x, y, z + 1.25), r)[0] is None
    def ray(s, p, d, far=30.0): h = s.t.ray_cast(p, d, far); return far if h[0] is None else h[3]
    def walk(s, a, b, step=.25):
        """从 a 沿直线走到 b：返回 (通不通, 沿途的点)。"""
        a, b = np.asarray(a, float), np.asarray(b, float); n = max(1, int(math.dist(a[:2], b[:2]) / step)); z = s.floor(a[0], a[1], a[2]); pts = []
        if z is None: return False, pts
        for i in range(n + 1):
            x, y = a[:2] + (b[:2] - a[:2]) * i / n; q = s.floor(x, y, z, STEP + .02, STEP + .02)
            if q is None or not s.clear(x, y, q): return False, pts
            z = q; pts.append((x, y, z))
        return abs(z - b[2]) < .5, pts
    def width(s, pts, cap=8.0, h=1.0):
        """沿途最窄处的净宽。"""
        P = np.asarray(pts, float); d = P[-1][:2] - P[0][:2]; l = np.linalg.norm(d)
        if l < .2: return cap
        r = (d[1] / l, -d[0] / l, 0); return min(min(cap, s.ray((x, y, z + h), r, cap) + s.ray((x, y, z + h), (-r[0], -r[1], 0), cap)) for x, y, z in pts)

def _strip(ixs):
    t = _job; out = []
    for ix in ixs:
        x = X0 + ix * CELL
        for iy in range(int((Y1 - Y0) / CELL) + 1):
            y = Y0 + iy * CELL; q = 40.0; k = 0
            while k < LAY:
                h, n, _, _ = t.ray_cast((x, y, q), (0, 0, -1), 60)
                if h is None: break
                q = h.z - .01
                if n.z > .75: out.append((ix, iy, k, h.z, t.find_nearest((x, y, h.z + .76), RAD)[0] is None and t.find_nearest((x, y, h.z + 1.25), RAD)[0] is None)); k += 1
    return out

class Grid:
    """整座迷宫的可走格子图。"""
    def __init__(s, tris, procs=4):
        global _job
        _job = s.t = bvh(tris); nx = int((X1 - X0) / CELL) + 1; ny = int((Y1 - Y0) / CELL) + 1; parts = [list(range(i, nx, procs * 4)) for i in range(procs * 4)]
        with mp.get_context('fork').Pool(procs) as pool: rows = [r for part in pool.map(_strip, parts, chunksize=1) for r in part]
        R = np.array(rows, float); s.ix, s.iy, s.k = R[:, 0].astype(int), R[:, 1].astype(int), R[:, 2].astype(int); s.z = R[:, 3]; s.ok = R[:, 4] > 0; s.n = len(R); s.xy = np.stack([X0 + s.ix * CELL, Y0 + s.iy * CELL], 1)
        s.id = np.full((nx + 1, ny + 1, LAY), -1, np.int64); s.id[s.ix, s.iy, s.k] = np.arange(s.n); E = []
        for dx, dy in ((1, 0), (0, 1), (1, 1), (1, -1)):
            for k in range(LAY):
                a = np.nonzero(s.ok & (s.ix + dx < nx) & (s.iy + dy < ny) & (s.iy + dy >= 0))[0]; b = s.id[s.ix[a] + dx, s.iy[a] + dy, k]; m = b >= 0; a, b = a[m], b[m]; m = s.ok[b] & (np.abs(s.z[a] - s.z[b]) <= STEP); E.append(np.stack([a[m], b[m]], 1))
        s.E = np.concatenate(E)
    def labels(s, blocked=None):
        from scipy.sparse import coo_matrix
        from scipy.sparse.csgraph import connected_components
        E = s.E if blocked is None else s.E[~(blocked[s.E[:, 0]] | blocked[s.E[:, 1]])]; lab = connected_components(coo_matrix((np.ones(len(E), np.int8), (E[:, 0], E[:, 1])), shape=(s.n, s.n)), directed=False)[1]; lab = lab.copy(); lab[~s.ok] = -1
        if blocked is not None: lab[blocked] = -1
        return lab
    def near(s, p, r=.6, dz=.45):
        """p 附近能站人的格子。"""
        m = np.nonzero((np.abs(s.xy[:, 0] - p[0]) <= r) & (np.abs(s.xy[:, 1] - p[1]) <= r) & (np.abs(s.z - p[2]) <= dz) & s.ok)[0]; return m[np.hypot(*(s.xy[m] - np.asarray(p[:2])).T) <= r]
    def blocked_by(s, tris):
        """被某个活动件的碰撞体挡住的格子。"""
        V = np.asarray(tris, float).reshape(-1, 3); lo, hi = V.min(0) - .6, V.max(0) + .6; t = bvh(tris); out = np.zeros(s.n, bool)
        for i in np.nonzero(s.ok & (s.xy[:, 0] > lo[0]) & (s.xy[:, 0] < hi[0]) & (s.xy[:, 1] > lo[1]) & (s.xy[:, 1] < hi[1]) & (s.z > lo[2] - 2) & (s.z < hi[2]))[0]: x, y = s.xy[i]; z = s.z[i]; out[i] = t.find_nearest((x, y, z + .76), RAD)[0] is not None or t.find_nearest((x, y, z + 1.25), RAD)[0] is not None
        return out
    def falls(s, reach):
        """走得到、旁边却没有护栏也没有地面的格子：会掉下去的地方。"""
        out = []
        for i in np.nonzero(reach)[0]:
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                ix, iy = s.ix[i] + dx, s.iy[i] + dy
                if ix < 0 or iy < 0: continue
                ids = s.id[ix, iy]; ids = ids[ids >= 0]
                if len(ids) and (np.abs(s.z[ids] - s.z[i]) <= STEP + .2).any(): continue
                x, y, z = X0 + ix * CELL, Y0 + iy * CELL, s.z[i]
                if any((h := s.t.ray_cast((x + a, y + b, z + .8), (0, 0, -1), 1.6))[0] is not None and abs(h[0].z - z) <= STEP + .2 for a, b in ((.03, .02), (-.03, .02), (.02, -.03), (-.02, -.03))): continue      # 只是擦着共边漏过去的射线
                if s.t.find_nearest((x, y, z + .76), .33)[0] is None and s.t.find_nearest((x, y, z + 1.25), .33)[0] is None and s.t.find_nearest((x, y, z + .4), .1)[0] is None: out.append((round(x, 2), round(y, 2), round(float(z), 2)))
        return out
