# -*- coding: utf-8 -*-
"""几何自检：看得见的反面、悬空的碎件、共面打架、合上时露馅的舌头、弱点看不看得见、贴图拉伸、戳穿的小碎片。只用几何，不开渲染。"""
import math
from collections import Counter, defaultdict
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
from scene import triangulate, drive


def sphere(n):
    k = np.arange(n) + 0.5; z = 1 - 2 * k / n; r = np.sqrt(1 - z * z); a = k * math.pi * (3 - math.sqrt(5)); return np.stack([r * np.cos(a), r * np.sin(a), z], 1)


def posed(cr, data, pose=None):
    """某个姿势下全身的三角形：顶点、面、每面的 (部件, 材质)。"""
    M = cr.matrices(pose); V, F, own = [], [], []
    for p in cr.parts:
        v, tr, mt = data[p.name][:3]; m = np.array(M[p.name] @ Matrix.Translation([-q for q in p.pivot])); o = len(V)
        V += (np.asarray(v) @ m[:3, :3].T + m[:3, 3]).tolist(); F += [[o + k for k in t] for t in tr]; own += [(p.name, x) for x in mt]
    return np.array(V), np.array(F), own


def basis(d):
    u = np.cross(d, (0, 0, 1) if abs(d[2]) < 0.95 else (1, 0, 0)); u /= np.linalg.norm(u); return u, np.cross(u, d)


def scan(V, F, own, dirs, n=100):
    """从各个方向平行扫一遍，记下最先碰到的面：{(部件, 材质): 次数}，以及反面朝外的次数和位置。"""
    bvh = BVHTree.FromPolygons(V.tolist(), F.tolist()); lo, hi = V.min(0), V.max(0); c = (lo + hi) / 2; seen, back, where, total = Counter(), Counter(), defaultdict(list), 0
    for d in dirs:
        u, w = basis(d); a = (V - c) @ u; b = (V - c) @ w; r = np.abs((V - c) @ d).max() + 0.5; D = Vector(d)
        ga, gb = ((q.min() + (q.max() - q.min()) * (np.arange(n) + 0.5) / n) for q in (a, b))  # 取格子中心，免得正好擦着轮廓边
        for x in ga:
            for y in gb:
                h = bvh.ray_cast(Vector(c - d * r + u * x + w * y), D)
                if h[0] is None: continue
                total += 1; k = own[h[2]]; seen[k] += 1
                if h[1].dot(D) > 0.05: back[k] += 1; where[k].append((*h[0], *d, *h[1]))
    return bvh, seen, back, where, total


def components(V, F, own):
    """共用顶点（或位置重合的顶点）的面算一块。"""
    key = {}; ids = np.zeros(len(V), int)
    pn = np.empty(len(V), object)
    for f, o in zip(F, own):
        for k in f: pn[k] = o[0]
    for i, p in enumerate(np.round(V, 5).tolist()): ids[i] = key.setdefault((pn[i], *p), len(key))
    par = list(range(len(key)))

    def find(a):
        while par[a] != a: par[a] = par[par[a]]; a = par[a]
        return a
    for f in F:
        a, b, c = (find(ids[k]) for k in f); par[b] = a; par[find(c)] = a
    return np.array([find(ids[f[0]]) for f in F])


def floating(V, F, own, bvh, gap):
    """和别的块离得超过 gap、也没有相交的碎件，按连成的一伙报告（最大的一伙是本体）。"""
    comp = components(V, F, own); names = sorted(set(comp.tolist())); idx = {c: np.nonzero(comp == c)[0] for c in names}; par = {c: c for c in names}

    def find(a):
        while par[a] != a: par[a] = par[par[a]]; a = par[a]
        return a
    cen = V[F].mean(1)
    for c in names:
        t = idx[c]; pts = np.vstack([V[np.unique(F[t])], cen[t]]); hits = set()
        for p in pts.tolist():
            for h in bvh.find_nearest_range(Vector(p), gap): hits.add(int(comp[h[2]]))
        hits.discard(c)
        for h in hits: par[find(h)] = find(c)
    # 只靠棱穿过大面的：再用相交测试补一遍
    group = defaultdict(list)
    for c in names: group[find(c)].append(c)
    if len(group) > 1:
        big = max(group, key=lambda g: sum(len(idx[c]) for c in group[g]))
        for g in list(group):
            if g == big: continue
            t = np.concatenate([idx[c] for c in group[g]]); sub = BVHTree.FromPolygons(V.tolist(), F[t].tolist()); mine = set(t.tolist())
            for a, b in bvh.overlap(sub):
                if a not in mine: par[find(int(comp[a]))] = find(g)
    group = defaultdict(list)
    for c in names: group[find(c)] += idx[c].tolist()
    gs = sorted(group.values(), key=len, reverse=True)
    return [dict(tris=len(t), parts=dict(Counter(own[k][0] for k in t).most_common(3)), mat=Counter(own[k][1] for k in t).most_common(1)[0][0], at=[round(float(q), 3) for q in cen[t].mean(0)]) for t in gs]


def coplanar(V, F, own, bvh, eps, amin):
    """同向、贴在同一个平面上、材质不同、又看得见的两张面。"""
    P = V[F]; N = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]); L = np.linalg.norm(N, axis=1); N = N / (L[:, None] + 1e-15); out = Counter(); spot = {}; H = sphere(14)
    for i in np.nonzero(L / 2 > amin)[0]:
        c = P[i].mean(0); n = N[i]
        for h in bvh.find_nearest_range(Vector(c), eps):
            j = h[2]
            if j == i or own[j] == own[i] or L[j] / 2 < amin or float(N[j] @ n) < 0.9995: continue
            o = Vector(c + n * 0.002)
            if any(bvh.ray_cast(o, Vector(d))[0] is None for d in H if d @ n > 0.2): k = tuple(sorted((own[i], own[j]))); out[k] += 1; spot[k] = [round(float(q), 3) for q in c]
            break
    return [(k, n, spot[k]) for k, n in out.most_common()]


def core_visibility(cr, V, F, own, bvh):
    """从正面一圈视角看，弱点晶体露出来多少（1 = 完全没挡）。"""
    ids = {i for i, o in enumerate(own) if o[0] == 'A_core'}
    if not ids: return None
    t = np.array(sorted(ids)); q = np.unique(F[t]); lo, hi = V[q].min(0), V[q].max(0); c = (lo + hi) / 2; sub = BVHTree.FromPolygons(V.tolist(), F[t].tolist()); res = []
    for yaw in (-40, -20, 0, 20, 40):
        for pitch in (-8, 5, 20):
            a, b = math.radians(yaw), math.radians(pitch); d = np.array((-math.sin(a) * math.cos(b), math.cos(a) * math.cos(b), -math.sin(b))); u, w = basis(d); r = np.linalg.norm(hi - lo) / 2; tot = hit = 0
            for x in np.linspace(-r, r, 15):
                for y in np.linspace(-r, r, 15):
                    p = Vector(c + u * x + w * y - d * 30)
                    if sub.ray_cast(p, Vector(d))[0] is None: continue
                    tot += 1; h = bvh.ray_cast(p, Vector(d)); hit += h[2] in ids
            res.append(hit / max(1, tot))
    return dict(min=round(min(res), 2), mean=round(sum(res) / len(res), 2))


def stretch(cr, A):
    """每块印刷面横竖两个方向像素密度的比（按面积取中位数），1 是不变形。返回 [(比, 部件, 图块, 横 px/m, 竖 px/m)]，从差到好。"""
    reg = {k: r for k, r in A.r.items() if k != '_sw'}; rows = []
    for p in cr.parts:
        g = p.geo; V = np.asarray(g.v, float); acc = defaultdict(list)
        for f, m, uv in zip(g.f, g.m, g.uv):
            if uv is None or not ('Print' in m or 'Screen' in m): continue
            uv = np.asarray(uv, float); c = uv.mean(0)
            if np.ptp(uv, 0).max() < 1e-4: continue
            k = next((k for k, (a, b, x, y) in reg.items() if min(a, x) - 1e-3 <= c[0] <= max(a, x) + 1e-3 and min(b, y) - 1e-3 <= c[1] <= max(b, y) + 1e-3), None)
            if k is None: continue
            for i in range(1, len(f) - 1):
                e1, e2 = V[f[i]] - V[f[0]], V[f[i + 1]] - V[f[0]]; n = np.cross(e1, e2); a = np.linalg.norm(n) / 2
                if a < 1e-7: continue
                x = e1 / np.linalg.norm(e1); y = np.cross(n / (2 * a), x); J = (np.stack([uv[i] - uv[0], uv[i + 1] - uv[0]], 1) * np.array([[A.w], [A.h]])) @ np.linalg.inv(np.array([[e1 @ x, e2 @ x], [e1 @ y, e2 @ y]])); acc[k].append((float(np.linalg.norm(J[0])), float(np.linalg.norm(J[1])), a))
        for k, L in acc.items():
            L.sort(key=lambda q: q[0] / max(1e-9, q[1])); w = np.cumsum([q[2] for q in L]); u, v, _ = L[int(np.searchsorted(w, w[-1] / 2))]; rows.append((round(max(u / v, v / u), 2), p.name, k, round(u), round(v)))
    return sorted(rows, reverse=True)


def slivers(cr, poses=None, n=340, small=14):
    """找戳穿：从八个方向按像素投射，一块零件被别的面盖住、又从那张面中间露出一小点，记一次。
    本来就该是细条的（书页线、缝线）也会被记进来，所以只当线索看，不判不合格。返回 [{pose, piece, through, spots, pixels, at}]。"""
    from scipy import ndimage as nd
    data = {p.name: triangulate(p.geo) for p in cr.parts}; out = {}; one = np.ones((3, 3))
    for pose in poses or [None] + [k for k in cr.poses if k != 'peek']:
        V, F, own = posed(cr, data, cr.poses[pose] if pose else None); comp = components(V, F, own); num = {c: i + 1 for i, c in enumerate(sorted(set(comp.tolist())))}; cid = np.array([num[c] for c in comp]); name = defaultdict(Counter)
        for c, o in zip(cid.tolist(), own): name[c][o] += 1
        name = {c: '/'.join(q.most_common(1)[0][0]).replace(f'M_{cr.id}_', '') for c, q in name.items()}; bvh = BVHTree.FromPolygons(V.tolist(), F.tolist()); lo, hi = V.min(0), V.max(0); mid = (lo + hi) / 2; far = np.linalg.norm(hi - lo) / 2 + 1; step = max(hi - lo) * 1.02 / n
        for yaw, pitch in ((0, 4), (-32, 8), (32, 8), (-70, 6), (75, 14), (180, 8), (145, 18), (-15, -14)):
            a, b = math.radians(yaw), math.radians(pitch); d = np.array((-math.sin(a) * math.cos(b), math.cos(a) * math.cos(b), -math.sin(b))); u, w = basis(d); D = Vector(d); P = V - mid; x0, x1, y0, y1 = (P @ u).min(), (P @ u).max(), (P @ w).min(), (P @ w).max(); nx, ny = int((x1 - x0) / step) + 3, int((y1 - y0) / step) + 3; I = np.zeros((ny, nx), int); o = mid - d * far
            for j in range(ny):
                q = o + w * (y0 + (j - 1) * step)
                for i in range(nx):
                    h = bvh.ray_cast(Vector(q + u * (x0 + (i - 1) * step)), D)[2]
                    if h is not None: I[j, i] = cid[h]
            Q = V[F]; full = np.bincount(cid, np.maximum(0, -(np.cross(Q[:, 1] - Q[:, 0], Q[:, 2] - Q[:, 0]) / 2 @ d)) / step ** 2, minlength=len(num) + 1)  # 不被挡时大约该露多少像素
            for c in np.unique(I)[np.unique(I) > 0]:
                L, k = nd.label(I == c, one); sz = nd.sum(I == c, L, range(1, k + 1))
                for t in range(k):
                    if sz[t] > small or (k == 1 and sz.sum() > 0.30 * full[c]): continue
                    m = L == t + 1; ring = set(I[nd.binary_dilation(m, one) & ~m].tolist())
                    if len(ring) != 1 or ring == {0}: continue
                    jj, ii = np.argwhere(m).mean(0); p = bvh.ray_cast(Vector(o + w * (y0 + (jj - 1) * step) + u * (x0 + (ii - 1) * step)), D)[0]; r = out.setdefault((pose or 'rest', name[c], name[ring.pop()]), [0, 0, None]); r[0] += 1; r[1] += int(sz[t]); r[2] = [round(float(z), 2) for z in p] if p else r[2]
    return [dict(pose=k[0], piece=k[1], through=k[2], spots=v[0], pixels=v[1], at=v[2]) for k, v in sorted(out.items(), key=lambda q: (-q[1][1], q[0]))]


def inspect(cr, ndir=26, n=96, verbose=True):
    """跑完全部自检，返回 (报告, 问题列表)。"""
    data = {p.name: triangulate(p.geo) for p in cr.parts}; big = cr.budget[1] > 5000; rep, bad = {}, []
    tris = {k: len(d[1]) for k, d in data.items()}; rep['tris'] = sum(tris.values())
    if not cr.budget[0] <= rep['tris'] <= cr.budget[1]: bad.append(f"面数 {rep['tris']} 不在 {cr.budget}")
    if cr.far:
        rep['far'] = len(triangulate(cr.far)[1])
        if rep['far'] > 300: bad.append(f"远看简模 {rep['far']} 面，超过 300")
    lo, hi = cr.bounds(); rep['size'] = [round(float(q), 3) for q in hi - lo]; D = sphere(ndir)
    for pose in [None] + sorted(set(cr.poses) & {'attack', 'open'}):
        V, F, own = posed(cr, data, cr.poses.get(pose)); bvh, seen, back, where, tot = scan(V, F, own, D, n); r = rep.setdefault(pose or 'rest', {})
        r['backfaces'] = [(f'{k[0]}/{k[1]}', c, [round(float(q), 2) for q in np.median(where[k], 0)]) for k, c in back.most_common(8) if c > max(3, tot * 7e-5)]
        if r['backfaces']: bad.append(f"{pose or '静止'} 看得见反面 {sum(b[1] for b in r['backfaces'])}/{tot}：{r['backfaces'][:5]}")
        hide = [p for p in getattr(cr, 'hidden', ())]; leak = {k[0]: c for k, c in seen.items() if pose is None and any(k[0].startswith(h) for h in hide)}
        if leak: bad.append(f'合上时露馅：{leak}')
        cv = core_visibility(cr, V, F, own, bvh)
        if cv: r['core_visible'] = cv
        if pose is None:
            gs = floating(V, F, own, bvh, 0.012 if big else 0.005); fl = [g for g in gs[1:] if not all(any(q.startswith(f) for f in getattr(cr, 'floats', ())) for q in g['parts'])]; rep['groups'] = len(gs)
            if fl: bad.append(f'悬空碎件 {len(fl)} 处：{fl[:6]}')
            cp = coplanar(V, F, own, bvh, 0.0016 if big else 0.0007, 4e-4 if big else 2.5e-5)
            if cp: bad.append(f'共面 {len(cp)} 对：{cp[:6]}')
    if verbose:
        print(cr.id, {k: rep[k] for k in ('tris', 'far', 'size', 'groups') if k in rep}, 'core', [rep[p].get('core_visible') for p in rep if isinstance(rep[p], dict)])
        for b in bad: print('   ✗', b)
    return rep, bad


# ================================================================ 活动范围
class Touch:
    """记住静止时谁挨着谁，再看换个姿势多撞上了谁。"""
    def __init__(self, cr):
        self.cr = cr; self.by = {p.name: p for p in cr.parts}; d = {p.name: triangulate(p.geo)[:2] for p in cr.parts}; self.names = list(d)
        self.V = {n: np.asarray(v, float) for n, (v, _) in d.items()}; self.F = {n: [tuple(int(k) for k in t) for t in f] for n, (_, f) in d.items()}
        self.W = self.world(None); self.B = {n: (v.min(0), v.max(0)) for n, v in self.W.items()}; self.T = {n: self.tree(self.W, n) for n in d}
        self.rest = {(a, b) for i, a in enumerate(self.names) for b in self.names[i + 1:] if self.near(self.B[a], self.B[b]) and self.T[a].overlap(self.T[b])}; self.rest |= {(b, a) for a, b in self.rest}

    def world(self, pose, only=None):
        M = self.cr.matrices(pose); out = {}
        for n in only or self.names: m = np.array(M[n] @ Matrix.Translation([-q for q in self.by[n].pivot])); out[n] = self.V[n] @ m[:3, :3].T + m[:3, 3]
        return out

    def tree(self, W, n): return BVHTree.FromPolygons(W[n].tolist(), self.F[n])

    @staticmethod
    def near(a, b): return not ((a[0] > b[1]).any() or (b[0] > a[1]).any())

    def under(self, n): return [n] + [q for p in self.cr.parts if p.parent == n for q in self.under(p.name)]

    def new(self, pose, moving=None):
        """比静止时多出来的碰撞：{(部件, 部件): 三角形对数}。给 moving 就只查这些部件和不动的部件之间。"""
        W = self.world(pose, moving); B = {n: (v.min(0), v.max(0)) for n, v in W.items()}; tr = {}; out = Counter(); ms = list(W)
        for i, a in enumerate(ms):
            for b in ([n for n in self.names if n not in W] if moving else ms[i + 1:]):
                if (a, b) in self.rest or not self.near(B[a], self.B[b] if moving else B[b]): continue
                for n in (a,) if moving else (a, b): tr[n] = tr.get(n) or self.tree(W, n)
                k = len(tr[a].overlap(self.T[b] if moving else tr[b]))
                if k > 2: out[a, b] = k
        return out


def clearance(cr, n=24):
    """每个部件单独从静止沿清单里的轴推出去，别的都不动，推到多远才碰上原来没挨着的部件。
    返回 {部件: (下限, 上限)}，单位同 range；第二个返回值是转一整圈会碰到东西的部件。"""
    t = Touch(cr); out, stuck = {}, {}
    for p in cr.parts:
        if p.name == 'Body': continue
        mv = t.under(p.name); lo, hi = p.rng; zero = 1.0 if p.kind == 'scale' else 0.0; res = []; full = (lo, hi) == (0, 360)
        for end in (lo, hi):
            ok = zero
            for k in range(1, (48 if full else n) + 1) if end != zero else ():
                v = zero + (end - zero) * k / (48 if full else n); h = t.new(drive(cr, {p.name: v}), mv)
                if h: stuck.update({p.name: (round(v, 1), *next(iter(h)))} if full else {}); break
                ok = v
            res.append(end if ok == end else math.trunc(ok * 1000) / 1000)
        out[p.name] = tuple(res)
    return out, stuck
