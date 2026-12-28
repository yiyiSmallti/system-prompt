# -*- coding: utf-8 -*-
"""公用工具：隐式曲面建形 → 四边面重拓扑 → UV → 按三维位置画贴图 → 骨架、IK、动作 → FBX。

约定：Blender 坐标、米；动物正面朝 -Y，左侧是 +X，脚底 z=0。
骨架的姿势在「轴对齐坐标」里算（每根骨的静止朝向都当成单位阵），最后才换成 Blender 的骨骼局部变换。
"""
import bpy, bmesh, math, json, os
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
from scipy.spatial import cKDTree
from scipy import ndimage
from scipy.interpolate import CubicSpline, PchipInterpolator

FPS = 30
V3 = lambda *a: np.array(a, float)

# ------------------------------------------------------------------ 数学
def rot(ax, deg):
    a = math.radians(deg); c, s = math.cos(a), math.sin(a)
    return np.array({'x': [[1, 0, 0], [0, c, -s], [0, s, c]], 'y': [[c, 0, s], [0, 1, 0], [-s, 0, c]],
                     'z': [[c, -s, 0], [s, c, 0], [0, 0, 1]]}[ax], float)
def eul(x=0, y=0, z=0):
    """先绕 X（俯仰）再绕 Y（侧滚）再绕 Z（偏航），度。"""
    return rot('z', z) @ rot('y', y) @ rot('x', x)
def unit(v): return np.asarray(v, float) / (np.linalg.norm(v) + 1e-12)
def frame(fwd, up):
    """列向量 = 宽(w)、上(u)、前(n)。"""
    n = unit(fwd); w = unit(np.cross(up, n)); u = np.cross(n, w)
    return np.stack([w, u, n], 1)
def sstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def lerp(a, b, t): return a + (b - a) * t
def mirror(v): v = np.array(v, float); v[..., 0] *= -1; return v

# ------------------------------------------------------------------ 隐式曲面
def smin(a, b, k):
    if k <= 0: return np.minimum(a, b)
    h = np.clip(k - np.abs(a - b), 0, None) / k
    return np.minimum(a, b) - h * h * k * .25
def smax(a, b, k): return -smin(-a, -b, k)
def ell(P, c, r, R=None):
    q = P - np.asarray(c, float)
    if R is not None: q = q @ R
    r = np.asarray(r, float)
    k0 = np.sqrt(((q / r) ** 2).sum(1)); k1 = np.sqrt(((q / r ** 2) ** 2).sum(1))
    return np.where(k1 < 1e-9, -r.min(), k0 * (k0 - 1) / np.maximum(k1, 1e-9))
def cone(P, a, b, ra, rb):
    a = np.asarray(a, float); d = np.asarray(b, float) - a
    t = np.clip((P - a) @ d / (d @ d), 0, 1)
    return np.linalg.norm(P - a - t[:, None] * d, axis=1) - (ra + (rb - ra) * t)
def path(pts, rad, n):
    pts = np.asarray(pts, float); rad = np.asarray(rad, float)
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]
    t = np.linspace(0, s[-1], n)
    C = CubicSpline(s, pts, bc_type='natural')(t) if len(pts) > 2 else np.stack([np.interp(t, s, pts[:, i]) for i in range(3)], 1)
    return C, PchipInterpolator(s, rad)(t), t / s[-1]
def tube(P, pts, rad, n=22, flat=None, want_t=False):
    """沿样条的一串圆锥；flat=(轴向量, 系数) 把截面在这个方向压扁。"""
    C, r, tt = path(pts, rad, n)
    if flat is not None:
        ax = unit(flat[0]); k = 1 / flat[1] - 1
        P = P + np.outer((P - C[0]) @ ax, ax) * k; C = C + np.outer((C - C[0]) @ ax, ax) * k
    best = np.full(len(P), 1e9); bt = np.zeros(len(P))
    for i in range(n - 1):
        d = C[i + 1] - C[i]; t = np.clip((P - C[i]) @ d / (d @ d), 0, 1)
        q = np.linalg.norm(P - C[i] - t[:, None] * d, axis=1) - (r[i] + (r[i + 1] - r[i]) * t)
        m = q < best; best[m] = q[m]
        if want_t: bt[m] = (tt[i] + (tt[i + 1] - tt[i]) * t)[m]
    if flat is not None: best = best * min(1, flat[1])
    return (best, bt) if want_t else best
def grad(f, P, e=1.5e-4):
    G = np.empty_like(P)
    for i in range(3):
        d = np.zeros(3); d[i] = e; G[:, i] = (f(P + d) - f(P - d)) / (2 * e)
    return G
def metric(f, P, e=3e-4):
    """把任意隐函数除以梯度长度，近似成真正的距离。"""
    v = f(P); g = np.linalg.norm(grad(f, P, e), axis=1)
    return v / np.clip(g, .15, None)
class Loft:
    """沿 y 的截面：每站 (y, 顶 z, 底 z, 半宽, 指数)；两端按椭球收口。距离用解析梯度归一。"""
    def __init__(self, st, cap0, cap1):
        st = np.array(st, float); y = st[:, 0]; self.c0, self.c1 = cap0, cap1; self.y0, self.y1 = y[0], y[-1]
        t = np.linspace(y[0], y[-1], 600); top, bot, w, n = [PchipInterpolator(y, st[:, i])(t) for i in range(1, 5)]
        g = lambda a: ndimage.gaussian_filter1d(a, 14, mode='nearest')
        self.t = t; self.tab = [g((top + bot) / 2), g((top - bot) / 2), g(w), g(n)]; self.dt = [np.gradient(a, t) for a in self.tab[:3]]
    def dims(self, y): return [np.interp(y, self.t, a) for a in self.tab]
    def __call__(self, P):
        y = P[:, 1]; zc, h, w, n = self.dims(y); dz, dh, dw = [np.interp(y, self.t, a, 0, 0) for a in self.dt]
        a = np.abs(P[:, 0]) / w + 1e-9; z = P[:, 2] - zc; b = np.abs(z) / h + 1e-9; q = (a ** n + b ** n) ** (1 / n); k = q ** (1 - n)
        gx = a ** (n - 1) / w * k; gz = b ** (n - 1) / h * k; gy = -(a ** n * dw / w + b ** n * dh / h) * k - np.sign(z) * gz * dz
        e0 = np.clip((self.y0 + self.c0 - y) / self.c0, 0, None); e1 = np.clip((y - self.y1 + self.c1) / self.c1, 0, None); e = np.maximum(e0, e1)
        ge = np.where(e0 > e1, -1 / self.c0, 1 / self.c1) * (e > 0); r = np.sqrt(q * q + e * e) + 1e-9
        return (r - 1) / np.sqrt((q / r * gx) ** 2 + (q / r * gz) ** 2 + ((q * gy + e * ge) / r) ** 2 + 1e-9)
def cull(P, lo, hi, fn, pad=.045):
    """只在包围盒附近真正求值；远处返回到盒子的距离。"""
    lo = np.asarray(lo, float); hi = np.asarray(hi, float); out = np.linalg.norm(np.maximum(np.maximum(lo - P, P - hi), 0), axis=1); m = out < pad
    if m.any(): out[m] = fn(P[m])
    return out

def polygonize(f, lo, hi, h, block=4):
    """只在表面附近细采样的 surface nets，返回顶点和四边面。"""
    lo = np.asarray(lo, float); hi = np.asarray(hi, float); H = h * block
    nc = np.ceil((hi - lo) / H).astype(int); n = nc * block + 1
    C = np.stack(np.meshgrid(*[lo[i] + (np.arange(nc[i]) + .5) * H for i in range(3)], indexing='ij'), -1).reshape(-1, 3)
    dc = f(C).reshape(nc); up = lambda a: a.repeat(block, 0).repeat(block, 1).repeat(block, 2)
    D = np.pad(up(dc), ((0, 1),) * 3, mode='edge'); mask = np.pad(up(np.abs(dc) < 1.9 * H), ((0, 1),) * 3)
    for ax in range(3): mask = mask | np.roll(mask, 1, ax)
    idx = np.argwhere(mask); D[mask] = np.concatenate([f(lo + c * h) for c in np.array_split(idx, max(1, len(idx) // 200000))])
    S = D < 0; sl = lambda o, m: slice(o, m - 1 + o)
    code = sum(S[sl(i, n[0]), sl(j, n[1]), sl(k, n[2])].astype(np.int16) << (4 * i + 2 * j + k) for i in (0, 1) for j in (0, 1) for k in (0, 1))
    act = (code > 0) & (code < 255); cells = np.argwhere(act); cc = code[act]; LT, NL = _dmc()
    first = np.r_[0, np.cumsum(NL[cc])]; vid = np.full(act.shape, -1); vid[act] = np.arange(len(cells)); pos = np.zeros((first[-1], 3)); wt = np.zeros(first[-1])
    for ax in range(3):
        u, v = (ax + 1) % 3, (ax + 2) % 3
        for cu in (0, 1):
            for cv in (0, 1):
                e = ax * 4 + cu * 2 + cv; g = LT[cc, e]; m = g >= 0; p = cells[m].copy(); p[:, u] += cu; p[:, v] += cv; q = p.copy(); q[:, ax] += 1
                da, db = D[tuple(p.T)], D[tuple(q.T)]; t = np.clip(da / (da - db), .07, .93); r = p - cells[m] + 0.; r[:, ax] += t; i = first[:-1][m] + g[m]; np.add.at(pos, i, r + cells[m]); np.add.at(wt, i, 1)
    V = lo + pos / wt[:, None] * h; F = []
    for ax in range(3):
        u, v = (ax + 1) % 3, (ax + 2) % 3
        A = np.take(S, range(0, n[ax] - 1), ax); B = np.take(S, range(1, n[ax]), ax); e = np.argwhere(A != B)
        e = e[(e[:, u] > 0) & (e[:, u] < n[u] - 1) & (e[:, v] > 0) & (e[:, v] < n[v] - 1)]
        def cell(du, dv): c = e.copy(); c[:, u] += du; c[:, v] += dv; i = vid[tuple(c.T)]; return first[i] + LT[cc[i], ax * 4 - du * 2 - dv]
        q = np.stack([cell(-1, -1), cell(0, -1), cell(0, 0), cell(-1, 0)], 1)
        ins = S[tuple(e.T)]; q[~ins] = q[~ins][:, ::-1]; F.append(q)
    return V, np.concatenate(F)
_T = None
def _dmc():
    """对偶 Marching Cubes 的查找表：每种内外组合下，12 条棱各属于第几个表面环。这样得到的网格一定是流形。"""
    global _T
    if _T is not None: return _T
    LT = np.full((256, 12), -1); NL = np.zeros(256, int)
    for c in range(256):
        s = lambda p: (c >> (4 * p[0] + 2 * p[1] + p[2])) & 1; par = list(range(12))
        def find(x):
            while par[x] != x: x = par[x]
            return x
        def eid(p, ax): return ax * 4 + p[(ax + 1) % 3] * 2 + p[(ax + 2) % 3]
        cr = set()
        for ax in range(3):
            for side in (0, 1):
                u, v = (ax + 1) % 3, (ax + 2) % 3
                def P(a, b): p = [0, 0, 0]; p[ax] = side; p[u] = a; p[v] = b; return p
                ed = [(eid(P(0, b), u), P(0, b), P(1, b)) for b in (0, 1)] + [(eid(P(a, 0), v), P(a, 0), P(a, 1)) for a in (0, 1)]
                x = [(i, p, q) for i, p, q in ed if s(p) != s(q)]; cr |= {i for i, _, _ in x}
                if len(x) == 2: par[find(x[0][0])] = find(x[1][0])
                elif len(x) == 4:
                    for a in (0, 1):
                        for b in (0, 1):
                            if s(P(a, b)): l = [i for i, p, q in x if P(a, b) in (p, q)]; par[find(l[0])] = find(l[1])
        roots = sorted({find(i) for i in cr}); NL[c] = len(roots)
        for i in cr: LT[c, i] = roots.index(find(i))
    _T = (LT, NL); return _T

def project(f, V, it=4, lim=.004):
    V = V.copy()
    for _ in range(it):
        d = f(V); g = grad(f, V); s = d / np.maximum((g * g).sum(1), .05)
        step = g * s[:, None]; L = np.linalg.norm(step, axis=1); step *= (np.minimum(L, lim) / np.maximum(L, 1e-12))[:, None]
        V -= step
    return V
def edges_of(F):
    E = set()
    for f in F:
        for a, b in zip(f, list(f[1:]) + [f[0]]): E.add((min(a, b), max(a, b)))
    return np.array(sorted(E))
def relax(f, V, F, it=2, lam=.5, fix=None):
    E = edges_of(F); n = len(V)
    for _ in range(it):
        S = np.zeros((n, 3)); c = np.zeros(n)
        np.add.at(S, E[:, 0], V[E[:, 1]]); np.add.at(S, E[:, 1], V[E[:, 0]]); np.add.at(c, E[:, 0], 1); np.add.at(c, E[:, 1], 1)
        d = S / np.maximum(c, 1)[:, None] - V; g = grad(f, V); g /= np.linalg.norm(g, axis=1)[:, None] + 1e-9
        d -= g * (d * g).sum(1)[:, None]
        if fix is not None: d[fix] = 0
        V = project(f, V + lam * d, 2)
    return V

# ------------------------------------------------------------------ 重拓扑
def warp(P, W):
    for c, r, s in W:
        v = P - c; P = c + v * (1 + s * np.exp(-(v * v).sum(1) / r ** 2))[:, None]
    return P
def unwarp(Q, W):
    for c, r, s in reversed(W):
        P = Q.copy()
        for _ in range(60):
            v = P - c; e = c + v * (1 + s * np.exp(-(v * v).sum(1) / r ** 2))[:, None] - Q; P = P - e / (1 + s)
        Q = P
    return Q
def both(c, r, s): c = V3(*c); return [(c, r, s), (mirror(c), r, s)]
def new_mesh(name, V, F):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(v) for v in V], [], [tuple(int(i) for i in f) for f in F]); me.update(); return me
def add_obj(name, me):
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); return o
def activate(o):
    if bpy.context.object and bpy.context.object.mode != 'OBJECT': bpy.ops.object.mode_set(mode='OBJECT')
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
def retopo(f, V, F, faces, W, seed=3, it=3, pins=()):
    """放大脸、耳、脚掌附近的空间再做 QuadriFlow，还原后这些地方布线更密；左右镜像。pins：必须有顶点落上去的点（耳尖）。"""
    # 先放大 100 倍：Blender 会把 0.1 毫米以下的边当成零长而拒绝
    me = new_mesh('qf', warp(V, W) * 100, F); o = add_obj('qf', me); activate(o)
    me.use_mirror_x = True
    r = bpy.ops.object.quadriflow_remesh(mode='FACES', target_faces=faces, seed=seed, use_mesh_symmetry=True, use_preserve_sharp=False, use_preserve_boundary=False)
    assert 'FINISHED' in r, r
    Q = np.array([v.co for v in o.data.vertices], float) / 100; G = [tuple(p.vertices) for p in o.data.polygons]
    m = o.data; bpy.data.objects.remove(o); bpy.data.meshes.remove(m)
    # 镜像出来的两半在中线上各有一份顶点，焊起来；先焊正好在中线上的，再按「镜像伙伴」焊剩下的开口边
    def weld(Q, G, mp):
        use = np.unique(mp); re = np.full(len(Q), -1); re[use] = np.arange(len(use)); G = [tuple(re[mp[i]] for i in f) for f in G]; return Q[use], [f for f in G if len(set(f)) == len(f)]
    def border(G):
        c = {}
        for f in G:
            for a, b in zip(f, f[1:] + f[:1]): k = (min(a, b), max(a, b)); c[k] = c.get(k, 0) + 1
        return np.array(sorted({i for k, n in c.items() if n == 1 for i in k}), int)
    mid = np.where(np.abs(Q[:, 0]) < 1e-4)[0]; mp = np.arange(len(Q))
    for a, b in cKDTree(Q[mid]).query_pairs(3e-4): mp[max(mid[a], mid[b])] = min(mp[mid[a]], mp[mid[b]])
    Q, G = weld(Q, G, mp); bd = border(G)
    if len(bd):
        d, j = cKDTree(mirror(Q[bd])).query(Q[bd]); mp = np.arange(len(Q)); m = (d < 2e-3) & (np.abs(Q[bd, 0]) < 6e-3)
        for i in np.where(m)[0]: a, b = bd[i], bd[j[i]]; mp[max(a, b)] = min(a, b); Q[a, 0] = Q[b, 0] = 0
        Q, G = weld(Q, G, mp)
    assert not len(border(G)), ('中线没焊上', Q[border(G)].round(4).tolist())
    Q = unwarp(Q, W); mid = np.abs(Q[:, 0]) < 2e-5; Q[mid, 0] = 0
    Q = project(f, Q, 5)
    Q[mid, 0] = 0; fix = None
    if len(pins): pins = project(f, np.array(pins, float), 6); fix = cKDTree(Q).query(pins)[1]; Q[fix] = pins
    Q = relax(f, Q, G, it, .45, fix); Q[mid, 0] = 0
    return Q, G
def orient_check(f, V, F):
    P = V[[x[0] for x in F]]; c = np.array([V[list(x)].mean(0) for x in F]); n = np.array([np.cross(V[x[1]] - V[x[0]], V[x[2]] - V[x[1]]) for x in F])
    return ((n * grad(f, c)).sum(1) > 0).mean()

# ------------------------------------------------------------------ 零件与拼装
class Part:
    """一块网格和它的逐顶点数据。tp=画贴图用的三维位置，uvp=零件自己的参数坐标。"""
    def __init__(s, V, F, name, N=None, tp=None, uvp=None, mat=0, W=None, island=None, dens=1.0, ao=None, uv=None, line=1.0):
        s.V = np.asarray(V, float); s.F = [tuple(int(i) for i in f) for f in F]; s.name = name; n = len(s.V)
        s.N = N; s.tp = s.V.copy() if tp is None else np.asarray(tp, float); s.uvp = np.zeros((n, 2)) if uvp is None else np.asarray(uvp, float)
        s.mat = mat; s.W = W or {}; s.island = np.zeros(len(s.F), int) if island is None else np.asarray(island)
        s.dens = np.full(len(s.F), float(dens)) if np.isscalar(dens) else np.asarray(dens, float); s.ao = ao; s.uv = uv; s.line = line; s.occl = True
        if s.N is None: s.N = vnormals(s.V, s.F)
    def mirrored(s, name=None, ren=lambda b: b.replace('_L', '_R') if '_L' in b else b.replace('_R', '_L')):
        p = Part(mirror(s.V), [f[::-1] for f in s.F], name or s.name, mirror(s.N), mirror(s.tp), s.uvp.copy(), s.mat,
                 {ren(k): v.copy() for k, v in s.W.items()}, s.island.copy(), s.dens.copy(), s.ao, None, s.line); p.occl = s.occl
        if s.uv is not None: p.uv = [u[::-1] for u in s.uv]
        return p
def vnormals(V, F):
    N = np.zeros_like(V)
    for f in F:
        p = V[list(f)]; n = np.zeros(3)
        for i in range(1, len(f) - 1): n += np.cross(p[i] - p[0], p[i + 1] - p[0])
        N[list(f)] += n
    return N / (np.linalg.norm(N, axis=1)[:, None] + 1e-12)
def grid_faces(nu, nv, wrap=False, off=0, flip=False):
    F = []
    for i in range(nu - 1):
        for j in range(nv if wrap else nv - 1):
            a, b, c, d = i * nv + j, i * nv + (j + 1) % nv, (i + 1) * nv + (j + 1) % nv, (i + 1) * nv + j
            F.append((a, d, c, b) if flip else (a, b, c, d))
    return [tuple(x + off for x in f) for f in F]
def tube_part(pts, rad, name, seg=8, n=10, cap=True, flat=None, squash=None, **kw):
    """规整的管子：一圈 seg 个点，n 环，两头封口。W 由调用者按 t 给。返回 (Part, 每点的 t)。"""
    C, r, t = path(pts, rad, n); T = np.gradient(C, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]
    up = V3(1, 0, 0) if abs(T[0][0]) < .8 else V3(0, 0, 1); V = []; tt = []
    A = unit(np.cross(T[0], up))
    for i in range(n):
        A = unit(A - T[i] * (A @ T[i])); B = np.cross(T[i], A)
        for j in range(seg):
            a = 2 * math.pi * j / seg; o = A * math.cos(a) + B * math.sin(a)
            if squash is not None: ax = unit(squash[0]); o = o - ax * (o @ ax) * (1 - squash[1])
            V.append(C[i] + o * r[i]); tt.append(t[i])
    F = grid_faces(n, seg, True); base = len(V)
    if cap:
        V += [C[0] - T[0] * r[0] * .5, C[-1] + T[-1] * r[-1] * .6]; tt += [0, 1]
        F += [(base, (j + 1) % seg, j) for j in range(seg)] + [(base + 1, (n - 1) * seg + j, (n - 1) * seg + (j + 1) % seg) for j in range(seg)]
    V = np.array(V); tt = np.array(tt); N = vnormals(V, F)
    if (N[:seg * n] * (V[:seg * n] - np.repeat(C, seg, 0))).sum() < 0: F = [f[::-1] for f in F]; N = -N
    uvp = np.stack([np.r_[np.tile(np.arange(seg) / seg, n), [0, 0][:len(V) - seg * n]], tt], 1)
    kw.setdefault('island', [int(min(f, key=lambda i: tt[i] * 0 + (uvp[i, 0] if i < seg * n else 9)) % seg >= seg // 2) if min(f) < seg * n else 0 for f in F])
    return Part(V, F, name, N, uvp=uvp, **kw), tt

def islands(P):
    """同一 island 编号且连通的面算一块。"""
    par = list(range(len(P.F))); 
    def find(a):
        while par[a] != a: par[a] = par[par[a]]; a = par[a]
        return a
    ed = {}
    for i, f in enumerate(P.F):
        for a, b in zip(f, f[1:] + f[:1]):
            k = (min(a, b), max(a, b)); 
            if k in ed and P.island[ed[k]] == P.island[i]: par[find(i)] = find(ed[k])
            else: ed.setdefault(k, i)
    r = np.array([find(i) for i in range(len(P.F))]); return np.unique(r, return_inverse=True)[1]
def smooth_labels(F, lab, it=3):
    ed = {}
    for i, f in enumerate(F):
        for a, b in zip(f, tuple(f[1:]) + (f[0],)): ed.setdefault((min(a, b), max(a, b)), []).append(i)
    nb = [[] for _ in F]
    for l in ed.values():
        if len(l) == 2: nb[l[0]].append(l[1]); nb[l[1]].append(l[0])
    lab = np.array(lab)
    for _ in range(it):
        new = lab.copy()
        for i, n in enumerate(nb):
            v, c = np.unique(lab[n], return_counts=True)
            if len(v) and c.max() >= 3 and v[c.argmax()] != lab[i]: new[i] = v[c.argmax()]
        if (new == lab).all(): break
        lab = new
    # 太碎的小块并给邻居
    for _ in range(4):
        p = Part.__new__(Part); p.F = [tuple(f) for f in F]; p.island = lab; r = islands(p); sz = np.bincount(r); bad = np.where(sz[r] < 6)[0]
        if not len(bad): break
        for i in bad:
            o = [lab[j] for j in nb[i] if lab[j] != lab[i]]
            if o: lab[i] = max(set(o), key=o.count)
    return lab

class Model:
    """把各零件拼成一个网格：UV 展开与排布、AO、权重、材质槽。"""
    def __init__(s, name, parts, mats, size=1024, margin=5, seed=1):
        s.name, s.parts, s.mats, s.size = name, parts, mats, size
        off = 0; V, N, TP, UP, PI, F, FM, FI, FD, AO, LN = [], [], [], [], [], [], [], [], [], [], []
        W = {}; ib = 0; given = []
        for pi, p in enumerate(parts):
            n = len(p.V); r = islands(p)
            V.append(p.V); N.append(p.N); TP.append(p.tp); UP.append(p.uvp); PI += [pi] * n; LN += [p.line] * n
            AO.append(np.full(n, np.nan) if p.ao is None else np.broadcast_to(p.ao, n).astype(float))
            for f, i, d, k in zip(p.F, r, p.dens, range(len(p.F))): F.append(tuple(x + off for x in f)); FM.append(p.mat); FI.append(i + ib); FD.append(d); given.append(None if p.uv is None else p.uv[k])
            for b, w in p.W.items(): W.setdefault(b, np.zeros(0)); W[b] = np.r_[W[b], np.zeros(off - len(W[b])), w]
            off += n; ib += r.max() + 1
        s.V, s.N, s.TP, s.UP = map(np.concatenate, (V, N, TP, UP)); s.PI = np.array(PI); s.F = F; s.FM = np.array(FM); s.FI = np.array(FI); s.FD = np.array(FD)
        s.AO = np.concatenate(AO); s.LN = np.array(LN, float); s.W = {b: np.r_[w, np.zeros(off - len(w))] for b, w in W.items()}
        s.N /= np.linalg.norm(s.N, axis=1)[:, None] + 1e-12
        import time; t0 = time.time(); s._uv(given, margin); t1 = time.time(); s._ao(); print(name, 'UV', round(t1 - t0, 1), 's  AO', round(time.time() - t1, 1), 's', flush=True)
    def reweight(s):
        """零件的权重改过之后，重新并到整只上。"""
        o = np.cumsum([0] + [len(p.V) for p in s.parts]); s.W = {}
        for a, p in zip(o, s.parts):
            for b, w in p.W.items(): s.W.setdefault(b, np.zeros(o[-1]))[a:a + len(p.V)] = w
    def pid(s, name): return [i for i, p in enumerate(s.parts) if p.name == name][0]
    def _uv(s, given, margin):
        me = new_mesh('uvtmp', s.V, s.F); o = add_obj('uvtmp', me); lay = me.uv_layers.new(name='UVMap'); activate(o)
        ed = {}
        for i, f in enumerate(s.F):
            for a, b in zip(f, f[1:] + f[:1]): ed.setdefault((min(a, b), max(a, b)), set()).add(s.FI[i])
        for e in me.edges:
            k = tuple(sorted(e.vertices)); e.use_seam = len(ed[k]) > 1
        bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
        bpy.ops.uv.unwrap(method='ANGLE_BASED', margin=.001, correct_aspect=False)
        bpy.ops.object.mode_set(mode='OBJECT')
        uv = np.empty(len(me.loops) * 2); me.uv_layers[0].data.foreach_get('uv', uv); uv = uv.reshape(-1, 2)
        st = np.array([p.loop_start for p in me.polygons]); ct = np.array([p.loop_total for p in me.polygons])
        a3 = np.array([p.area for p in me.polygons]); a2 = np.zeros(len(st))
        for i in range(len(st)):
            if given[i] is not None: uv[st[i]:st[i] + ct[i]] = given[i]
        for i in range(len(st)):
            q = uv[st[i]:st[i] + ct[i]]; x, y = q[:, 0], q[:, 1]; a2[i] = .5 * abs((x * np.roll(y, -1) - y * np.roll(x, -1)).sum())
        for k in range(s.FI.max() + 1):
            m = np.where(s.FI == k)[0]; fac = math.sqrt((a3[m] * s.FD[m] ** 2).sum() / max(a2[m].sum(), 1e-12))
            li = np.concatenate([np.arange(st[i], st[i] + ct[i]) for i in m]); q = uv[li]; c = q.mean(0); uv[li] = (q - c) * fac + c
        me.uv_layers[0].data.foreach_set('uv', uv.ravel()); activate(o)
        bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.select_all(action='SELECT')
        bpy.ops.uv.pack_islands(udim_source='CLOSEST_UDIM', rotate=True, scale=True, margin_method='FRACTION', margin=margin / s.size, shape_method='CONCAVE')
        bpy.ops.object.mode_set(mode='OBJECT')
        uv = np.empty(len(me.loops) * 2); me.uv_layers[0].data.foreach_get('uv', uv); uv = uv.reshape(-1, 2)
        s.UV = [uv[a:a + c].copy() for a, c in zip(st, ct)]; s.uv_fill = float(sum(a2x for a2x in [0]))
        bpy.data.objects.remove(o); bpy.data.meshes.remove(me)
        # 三角化：沿短对角线切
        T, TU, TM = [], [], []
        for f, u, m in zip(s.F, s.UV, s.FM):
            if len(f) == 3: T.append(f); TU.append(u); TM.append(m); continue
            idx = [0, 1, 2, 3]
            if len(f) == 4:
                d0 = np.linalg.norm(s.V[f[0]] - s.V[f[2]]); d1 = np.linalg.norm(s.V[f[1]] - s.V[f[3]])
                tri = [(0, 1, 2), (0, 2, 3)] if d0 <= d1 else [(1, 2, 3), (1, 3, 0)]
            else: tri = [(0, i, i + 1) for i in range(1, len(f) - 1)]
            for t in tri: T.append(tuple(f[i] for i in t)); TU.append(u[list(t)]); TM.append(m)
        s.T = np.array(T); s.TU = np.array(TU); s.TM = np.array(TM)
    def _ao(s, rays=40, dist=.35, lo=.62):
        """静止姿势下的遮蔽，写进顶点色 R；只压暗到 lo，避免动起来时看着脏。"""
        ext = np.ptp(s.V, axis=0).max(); D = dist * ext; on = np.array([p.occl for p in s.parts])[s.PI]; bvh = BVHTree.FromPolygons([tuple(v) for v in s.V], [tuple(map(int, t)) for t in s.T if on[t[0]]])
        i = np.arange(rays) + .5; ph = np.arccos(1 - i / rays); th = math.pi * (1 + 5 ** .5) * i
        H = np.stack([np.cos(th) * np.sin(ph), np.sin(th) * np.sin(ph), np.cos(ph)], 1); out = np.ones(len(s.V))
        for v in np.where(np.isnan(s.AO))[0]:
            n = s.N[v]; a = unit(np.cross(n, V3(0, 0, 1) if abs(n[2]) < .9 else V3(1, 0, 0))); b = np.cross(n, a); o = Vector(s.V[v] + n * ext * .004); hit = 0; tot = 0
            for h in H:
                d = a * h[0] + b * h[1] + n * h[2]; r = bvh.ray_cast(o, Vector(d), D); tot += h[2]
                if r[0] is not None: hit += h[2] * (1 - r[3] / D)
            out[v] = 1 - hit / tot
        a = np.where(np.isnan(s.AO), out, s.AO); a = np.where(np.isnan(s.AO), np.clip(lo + (1 - lo) * sstep(.30, .88, a), 0, 1), a)
        E = edges_of(s.T)
        for _ in range(2):
            S = a.copy(); c = np.ones(len(a)); np.add.at(S, E[:, 0], a[E[:, 1]]); np.add.at(S, E[:, 1], a[E[:, 0]]); np.add.at(c, E[:, 0], 1); np.add.at(c, E[:, 1], 1); a = S / c
        s.R = a
    # ---- 贴图
    def texels(s, ss=2):
        """每个像素落在哪个三角形、重心坐标多少（ss 倍超采样）。"""
        n = s.size * ss; tri = np.full((n, n), -1, np.int32); bc = np.zeros((n, n, 3), np.float32)
        P = s.TU * n - .5
        for i, (a, b, c) in enumerate(P):
            x0, y0 = np.floor(np.minimum(np.minimum(a, b), c)).astype(int); x1, y1 = np.ceil(np.maximum(np.maximum(a, b), c)).astype(int)
            x0, y0 = max(x0, 0), max(y0, 0); x1, y1 = min(x1, n - 1), min(y1, n - 1)
            if x1 < x0 or y1 < y0: continue
            X, Y = np.meshgrid(np.arange(x0, x1 + 1), np.arange(y0, y1 + 1)); det = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1])
            if abs(det) < 1e-9: continue
            u = ((b[1] - c[1]) * (X - c[0]) + (c[0] - b[0]) * (Y - c[1])) / det; v = ((c[1] - a[1]) * (X - c[0]) + (a[0] - c[0]) * (Y - c[1])) / det; w = 1 - u - v
            m = (u >= -.02) & (v >= -.02) & (w >= -.02); yy, xx = Y[m], X[m]; tri[yy, xx] = i; bc[yy, xx] = np.stack([u[m], v[m], w[m]], 1)
        s.tx = (n, ss, tri, bc); return s
    def sample(s):
        n, ss, tri, bc = s.tx; m = tri >= 0; t = s.T[tri[m]]; b = bc[m].astype(float)
        g = lambda A: (A[t] * b[..., None]).sum(1) if A.ndim > 1 else (A[t] * b).sum(1)
        N = g(s.N); N /= np.linalg.norm(N, axis=1)[:, None] + 1e-12
        return dict(P=g(s.TP), N=N, uvp=g(s.UP), part=s.PI[t[:, 0]], V=g(s.V))
    def image(s, col, path):
        """col：与 sample() 对应的 sRGB；空白处用最近的像素填满，避免 mip 串色。"""
        n, ss, tri, bc = s.tx; m = tri >= 0; A = np.zeros((n, n, 3), np.float32); A[m] = col
        k = s.size; W = m.reshape(k, ss, k, ss).sum((1, 3)); I = (A.reshape(k, ss, k, ss, 3).sum((1, 3))) / np.maximum(W, 1)[..., None]
        idx = ndimage.distance_transform_edt(W == 0, return_distances=False, return_indices=True); I = I[idx[0], idx[1]]
        save_png(I[::-1], path); return I
    # ---- 网格对象
    def build(s, colname='Col', rnd=.5):
        me = bpy.data.meshes.new(s.name); me.from_pydata([tuple(v) for v in s.V], [], [tuple(map(int, t)) for t in s.T]); me.update()
        o = add_obj(s.name, me)
        for m in s.mats: me.materials.append(bpy.data.materials.get(m) or bpy.data.materials.new(m))
        me.polygons.foreach_set('material_index', s.TM); me.polygons.foreach_set('use_smooth', np.ones(len(s.T), bool))
        u = me.uv_layers.new(name='UVMap'); u.data.foreach_set('uv', s.TU.reshape(-1).astype(np.float32))
        ca = me.color_attributes.new(name=colname, type='BYTE_COLOR', domain='CORNER')
        c = np.zeros((len(s.T) * 3, 4), np.float32); c[:, 0] = s.R[s.T.ravel()]; c[:, 2] = rnd; c[:, 3] = 1; ca.data.foreach_set('color_srgb', c.ravel())
        me.normals_split_custom_set_from_vertices([tuple(v) for v in s.N]); 
        for b, w in s.W.items():
            g = o.vertex_groups.new(name=b)
            for i in np.where(w > 1e-4)[0]: g.add([int(i)], float(w[i]), 'REPLACE')
        return o

def save_png(I, path):
    from PIL import Image
    os.makedirs(os.path.dirname(path), exist_ok=True)
    Image.fromarray((np.clip(I, 0, 1) * 255 + .5).astype(np.uint8)).save(path, optimize=True)

# ------------------------------------------------------------------ 画法
def hexc(h): h = h.lstrip('#'); return np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)])
def mix(a, b, t): t = np.asarray(t, float); return a + (b - a) * (t[..., None] if t.ndim else t)
def vnoise(P, scale, seed=0):
    q = P * scale; i = np.floor(q).astype(np.int64); f = q - i; u = f * f * (3 - 2 * f)
    def h(a, b, c):
        x = (a * 374761393 + b * 668265263 + c * 1440662683 + seed * 1274126177) & 0xffffffff
        x = ((x ^ (x >> 13)) * 1274126177) & 0xffffffff; return ((x ^ (x >> 16)) & 0xffff) / 65535.
    r = 0
    for a in (0, 1):
        for b in (0, 1):
            for c in (0, 1):
                w = (u[:, 0] if a else 1 - u[:, 0]) * (u[:, 1] if b else 1 - u[:, 1]) * (u[:, 2] if c else 1 - u[:, 2]); r = r + w * h(i[:, 0] + a, i[:, 1] + b, i[:, 2] + c)
    return r
def fbm(P, scale, seed=0, oct=3):
    return sum(vnoise(P, scale * 2 ** o, seed + o * 17) * .5 ** (o + 1) for o in range(oct)) / (1 - .5 ** oct)
class Tufts:
    """一撮一撮的毛：水滴形，顺着毛流方向互相叠压。撮的颜色取它根部的花纹色，于是色块边缘自然成毛尖。"""
    def __init__(s, V, T, flow, spacing, length, width, seed=5, size=None):
        rng = np.random.default_rng(seed); A = V[T]; ar = np.linalg.norm(np.cross(A[:, 1] - A[:, 0], A[:, 2] - A[:, 0]), axis=1) / 2
        n = int(ar.sum() / spacing ** 2); k = rng.choice(len(T), n, p=ar / ar.sum()); r1 = np.sqrt(rng.random(n)); r2 = rng.random(n)
        s.C = A[k, 0] * (1 - r1)[:, None] + A[k, 1] * (r1 * (1 - r2))[:, None] + A[k, 2] * (r1 * r2)[:, None]
        s.N = np.cross(A[k, 1] - A[k, 0], A[k, 2] - A[k, 0]); s.N /= np.linalg.norm(s.N, axis=1)[:, None] + 1e-15
        D = flow(s.C) + rng.normal(0, .16, (n, 3)); D -= s.N * (D * s.N).sum(1)[:, None]; s.D = D / (np.linalg.norm(D, axis=1)[:, None] + 1e-9)
        s.B = np.cross(s.N, s.D); sz = rng.uniform(.75, 1.25, n) * (1 if size is None else size(s.C)); s.L = length * sz; s.Wd = width * sz
        s.pr = rng.random(n); s.kd = cKDTree(s.C); s.jit = rng.random(n)
    def __call__(s, P, N, root_col, K=9, shade=.05, under=None, soft=.10):
        """root_col：每撮的颜色 (n,3)；under：没被盖住时的底色 (len(P),3)。"""
        out = np.empty((len(P), 3), np.float32)
        for a in range(0, len(P), 150000):
            p = P[a:a + 150000]; nn = N[a:a + 150000]; _, j = s.kd.query(p, K, workers=1); o = np.argsort(s.pr[j], 1); j = np.take_along_axis(j, o, 1)
            c = under[a:a + 150000].astype(np.float32).copy()
            for q in range(K):
                i = j[:, q]; r = p - s.C[i]; u = (r * s.D[i]).sum(1) / s.L[i]; v = (r * s.B[i]).sum(1) / s.Wd[i]
                hw = np.where(u < -.15, np.sqrt(np.clip((u + .5) / .35, 0, 1)), np.clip((.5 - u) / .65, 0, 1) ** .75) * .5
                m = sstep(-soft, soft, hw - np.abs(v)) * ((nn * s.N[i]).sum(1) > .1) * (np.abs(u) < .5)
                k = 1 + shade * ((s.jit[i] - .5) * .9 + (u * .9) - .55 * np.clip(np.abs(v) / np.maximum(hw, .05), 0, 1) ** 3)
                c = c * (1 - m[:, None]) + root_col[i] * k[:, None] * m[:, None]
            out[a:a + 150000] = c
        return np.clip(out, 0, 1)
def eye_paint(uv, iris, deep, glow, pupil='#1B1420', pw=.52, ph=.66, ring=1.0, hi=1.0):
    """动漫眼：上缘压一道眼睑影，下缘透亮，大瞳孔，一大一小两颗高光。uv 以眼裂半径为 1。"""
    x, y = uv[:, 0], uv[:, 1]; r = np.hypot(x, y); I, D, G, K = hexc(iris), hexc(deep), hexc(glow), hexc(pupil)
    c = np.broadcast_to(I, (len(x), 3)).copy(); c = mix(c, G, sstep(.10, -.95, y) * .9); c = mix(c, D, sstep(.0, .85, y) * .85)
    ang = np.arctan2(y, x); c = mix(c, c * .84, (.5 + .5 * np.sin(ang * 20 + 3 * np.sin(ang * 4))) * sstep(.45, .8, r) * .55)
    c = mix(c, D * .8, sstep(ring - .16, ring + .02, r) * .9)
    pr = np.hypot(x / pw, (y - .03) / ph); c = mix(c, D, sstep(1.30, 1.0, pr) * .75); c = mix(c, K, sstep(1.07, .95, pr)); c = mix(c, mix(K, D, .55), sstep(.9, .3, np.hypot(x / pw, (y + .30) / (ph * .62))) * .55)
    c = mix(c, K, .80 * sstep(.46, .84, y + .16 * x * x)); c = mix(c, G, .8 * sstep(.13, .05, np.abs(np.hypot(x, y - .02) - .76)) * sstep(-.42, -.62, y))
    for hx, hy, rx, ry, k in ((-.29, .37, .27, .29, 1.), (.31, -.36, .135, .125, .95), (.10, .60, .07, .055, .8)): c = mix(c, V3(1, 1, 1), sstep(1.06, .92, np.hypot((x - hx) / rx, (y - hy) / ry)) * hi * k)
    return c

# ------------------------------------------------------------------ 骨架
class Rig:
    """bones: [(名, 父, 头, 尾)]，全部在静止姿势的模型坐标里。"""
    def __init__(s, name, bones):
        s.name = name; s.names = [b[0] for b in bones]; s.par = {b[0]: b[1] for b in bones}
        s.head = {b[0]: V3(*b[2]) for b in bones}; s.tail = {b[0]: V3(*b[3]) for b in bones}
    def make(s):
        arm = bpy.data.armatures.new(s.name); o = bpy.data.objects.new(s.name, arm); bpy.context.scene.collection.objects.link(o); activate(o)
        bpy.ops.object.mode_set(mode='EDIT')
        for n in s.names:
            b = arm.edit_bones.new(n); b.head = s.head[n]; b.tail = s.tail[n]
            d = unit(s.tail[n] - s.head[n]); x = V3(1, 0, 0) if abs(d[0]) < .9 else V3(0, 1, 0); b.align_roll(Vector(np.cross(x, d)))
            if s.par[n]: b.parent = arm.edit_bones[s.par[n]]
        bpy.ops.object.mode_set(mode='OBJECT'); s.obj = o
        s.R = {n: np.array(arm.bones[n].matrix_local)[:3, :3] for n in s.names}
        for pb in o.pose.bones: pb.rotation_mode = 'QUATERNION'
        return o
    def fk(s, pose):
        """pose[骨]=dict(r=3×3, t=平移, s=骨骼局部缩放)；返回每根骨的 4×4（轴对齐坐标）。"""
        M = {}
        for n in s.names:
            p = s.par[n]; q = pose.get(n, {}); L = np.eye(4); L[:3, 3] = s.head[n] - (s.head[p] if p else 0) + q.get('t', 0)
            A = q.get('r', np.eye(3))
            if 's' in q: A = A @ s.R[n] @ np.diag(np.broadcast_to(q['s'], 3)) @ s.R[n].T
            L[:3, :3] = A; M[n] = (M[p] @ L) if p else L
        return M
    def basis(s, n, q):
        """换成 Blender 的局部 (位置, 四元数, 缩放)。"""
        R = s.R[n]; r = R.T @ q.get('r', np.eye(3)) @ R; t = R.T @ np.broadcast_to(np.asarray(q.get('t', np.zeros(3)), float), 3)
        return t, quat(r), np.broadcast_to(np.asarray(q.get('s', 1.), float), 3)
def quat(m):
    q = Matrix(m.tolist()).to_quaternion(); return np.array([q.w, q.x, q.y, q.z])
def turn_to(a, b):
    """把单位向量 a 转到 b 的最短旋转。"""
    a, b = unit(a), unit(b); v = np.cross(a, b); c = a @ b
    if c < -.99999: return rot('x', 180)
    K = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]]); return np.eye(3) + K + K @ K / (1 + c)
def aim(a, sa, b, sb):
    """把 (方向 a, 侧轴 sa) 对到 (b, sb)。"""
    def fr(d, x): d = unit(d); x = unit(np.asarray(x, float) - d * (np.asarray(x, float) @ d)); return np.stack([d, x, np.cross(d, x)], 1)
    return fr(b, sb) @ fr(a, sa).T
def ik2(root, target, a, b, pole):
    """两段骨：根、目标点、静止时的两段向量 a、b 长度，pole 是关节朝哪边拱。返回两段的新方向。"""
    la, lb = np.linalg.norm(a), np.linalg.norm(b); d = target - root; L = np.linalg.norm(d); Lc = min(max(L, abs(la - lb) * 1.02 + 1e-6), (la + lb) * .9995)
    u = d / max(L, 1e-9); p = pole - u * (pole @ u); p = unit(p); c = np.clip((la * la + Lc * Lc - lb * lb) / (2 * la * Lc), -1, 1); s = math.sqrt(1 - c * c)
    da = u * c + p * s; k = root + da * la; return da, unit(root + u * Lc - k), abs(L - Lc)

def bind_heat(o, rig, use, prefix='h'):
    """Blender 的骨骼热力权重，只用 use 里的骨。返回 {骨: 权重}。"""
    arm = rig.obj.data
    for b in arm.bones: b.use_deform = b.name in use
    activate(rig.obj); o.select_set(True); bpy.context.view_layer.objects.active = rig.obj
    bpy.ops.object.parent_set(type='ARMATURE_AUTO')
    n = len(o.data.vertices); W = {b: np.zeros(n) for b in use}; gi = {g.index: g.name for g in o.vertex_groups}
    for v in o.data.vertices:
        for g in v.groups:
            if gi[g.group] in W: W[gi[g.group]][v.index] = g.weight
    for b in arm.bones: b.use_deform = True
    return W
def smooth_w(W, F, it=3, lam=.5, lock=None):
    E = edges_of(F); names = list(W); A = np.stack([W[b] for b in names], 1); n = len(A); c = np.zeros(n); np.add.at(c, E[:, 0], 1); np.add.at(c, E[:, 1], 1)
    for _ in range(it):
        S = np.zeros_like(A); np.add.at(S, E[:, 0], A[E[:, 1]]); np.add.at(S, E[:, 1], A[E[:, 0]]); B = A + lam * (S / np.maximum(c, 1)[:, None] - A)
        if lock is not None: B[lock] = A[lock]
        A = B
    return {b: A[:, i] for i, b in enumerate(names)}
def limit4(W):
    names = list(W); A = np.stack([W[b] for b in names], 1); A[A < .012] = 0
    if A.shape[1] > 4: th = np.sort(A, 1)[:, -4][:, None]; A = np.where(A >= th, A, 0)
    # 并列时可能超过 4 个
    for i in np.where((A > 0).sum(1) > 4)[0]: k = np.argsort(-A[i])[:4]; z = np.zeros_like(A[i]); z[k] = A[i][k]; A[i] = z
    s = A.sum(1); assert (s > 0).all(), ('没有权重的顶点', int((s <= 0).sum())); A /= s[:, None]
    return {b: A[:, i] for i, b in enumerate(names) if A[:, i].any()}

def bake_action(rig, name, frames, pose_fn, loop):
    """frames 段（帧 0..frames），逐帧求姿势写关键帧；循环动作最后一帧直接用第 0 帧。"""
    P = [pose_fn(i / frames) for i in range(frames + (0 if loop else 1))]
    if loop: P.append(P[0])
    act = bpy.data.actions.new(name); act.use_fake_user = True; o = rig.obj; ad = o.animation_data or o.animation_data_create()
    slot = act.slots.new(id_type='OBJECT', name=o.name); cb = act.layers.new('Layer').strips.new(type='KEYFRAME').channelbag(slot, ensure=True)
    fr = np.arange(frames + 1, dtype=np.float32)
    for n in rig.names:
        B = [rig.basis(n, p.get(n, {})) for p in P]; T = np.array([b[0] for b in B]); Q = np.array([b[1] for b in B]); S = np.array([b[2] for b in B])
        for i in range(1, len(Q)):
            if Q[i] @ Q[i - 1] < 0: Q[i] *= -1
        if loop and Q[-1] @ Q[0] < 0: Q[-1] *= -1
        for prop, A in (('location', T), ('rotation_quaternion', Q), ('scale', S)):
            for i in range(A.shape[1]):
                fc = cb.fcurves.new(f'pose.bones["{n}"].{prop}', index=i, group_name=n); fc.keyframe_points.add(len(fr))
                co = np.empty(len(fr) * 2, np.float32); co[0::2] = fr; co[1::2] = A[:, i]; fc.keyframe_points.foreach_set('co', co)
                fc.keyframe_points.foreach_set('interpolation', np.full(len(fr), 1, np.int32)); fc.update()
    act.use_frame_range = True; act.frame_start = 0; act.frame_end = frames; act.use_cyclic = bool(loop)
    ad.action = act; ad.action_slot = slot; return act
def cyc(t, keys):
    """周期性关键值：keys=[(t,值)…]，平滑插值，首尾相接。"""
    k = sorted(keys); x = [a[0] for a in k]; y = [np.asarray(a[1], float) for a in k]; x = x + [x[0] + 1]; y = y + [y[0]]
    f = CubicSpline(x, np.array(y), bc_type='periodic'); return f(x[0] + (t - x[0]) % 1)
def keyed(t, keys):
    """不循环的关键值，保形插值（不过冲）。"""
    x = [k[0] for k in keys]; y = np.array([np.asarray(k[1], float) for k in keys]); return PchipInterpolator(x, y)(np.clip(t, x[0], x[-1]))
def bump(t, c, w):
    """以 c 为中心、半宽 w 的单个平滑脉冲，t、c 在 0–1 循环。"""
    d = abs((t - c + .5) % 1 - .5); return float(sstep(1, 0, d / w)) if d < w else 0.
def wave(t, k=1, ph=0): return math.sin(2 * math.pi * (k * t + ph))

# ------------------------------------------------------------------ 导出
SETTINGS = dict(axis_forward='-Z', axis_up='Y', apply_scale_options='FBX_SCALE_UNITS', bake_space_transform=True, mesh_smooth_type='FACE',
                object_types={'ARMATURE', 'MESH'}, use_selection=True, add_leaf_bones=False, bake_anim=True, bake_anim_use_all_actions=True,
                bake_anim_use_nla_strips=False, use_mesh_modifiers=True, path_mode='STRIP', use_custom_props=True)
def attach(mesh, arm):
    mesh.parent = arm; mesh.matrix_parent_inverse = arm.matrix_world.inverted()
    if not any(m.type == 'ARMATURE' for m in mesh.modifiers): m = mesh.modifiers.new('Armature', 'ARMATURE'); m.object = arm
def _patch():
    """动作在 FBX 里就叫 idle、walk，不带「物体名|」前缀；时间戳写死，重跑逐字节一致（另需 PYTHONHASHSEED=0）。"""
    from io_scene_fbx import export_fbx_bin as X
    if getattr(X, '_animals', False): return
    old = X.get_blenderID_name; X.get_blenderID_name = lambda b: b[1].name if isinstance(b, tuple) and len(b) == 2 and isinstance(b[1], bpy.types.Action) else old(b)
    import datetime as D
    class DT(D.datetime):
        @classmethod
        def now(cls, tz=None): return cls(2025, 4, 1, 9, 0, 0, tzinfo=tz)
    if hasattr(X, 'datetime'):
        class Mod: datetime = DT; timezone = D.timezone; timedelta = D.timedelta
        X.datetime = Mod
    X._animals = True
def export(path, arm, meshes, anim=True):
    """导出器会把轴转换矩阵留在骨架物体上（根节点多出 -90°）。导出前让骨架数据先转过去、物体反转回来，FBX 里根节点就是单位变换。"""
    from bpy_extras.io_utils import axis_conversion
    _patch(); G = axis_conversion(to_forward='-Z', to_up='Y').to_4x4(); act = arm.animation_data.action if arm.animation_data else None
    for pb in arm.pose.bones: pb.matrix_basis = Matrix.Identity(4)
    arm.data.transform(G); arm.matrix_world = G.inverted(); bpy.context.view_layer.update()
    for m in meshes: m.matrix_parent_inverse = arm.matrix_world.inverted()
    bpy.context.view_layer.update(); bpy.ops.object.select_all(action='DESELECT')
    for o in [arm] + meshes: o.hide_set(False); o.select_set(True)
    bpy.context.view_layer.objects.active = arm; bpy.context.scene.render.fps = FPS; os.makedirs(os.path.dirname(str(path)), exist_ok=True)
    try: bpy.ops.export_scene.fbx(filepath=str(path), **{**SETTINGS, 'bake_anim': anim})
    finally:
        arm.data.transform(G.inverted()); arm.matrix_world = Matrix.Identity(4); bpy.context.view_layer.update()
        for m in meshes: m.matrix_parent_inverse = Matrix.Identity(4)
        bpy.context.view_layer.update()
def far_mesh(M, o, tris, drop=(), tail=0, name=None):
    """远看用的简模：身子左右对称地减面、尾巴多留几圈，眼睛换成八片的圆贴在脸上；贴图、材质、骨架都和近模共用。
    眼片直接跟眼皮的骨头走，闭眼时转进头里，露出垫在后面的一片，那一片用的是眼皮闭合时的贴图。
    法线、权重、遮蔽都从近模最近的几个点取：减面修改器插值出来的权重会随线程先后变化，每次重建都不一样。"""
    import copy; nm = [p.name for p in M.parts]; small = [i for i, n in enumerate(nm) if n[:4] == 'eye_']; bad = [i for i, n in enumerate(nm) if n in drop or n[:4] in ('eye_', 'lid_')]; keep = np.where(~np.isin(M.PI, bad))[0]; pick = []
    for i in small:   # 圆心加外圈的八个点
        a = np.where(M.PI == i)[0][0]; p = M.parts[i]; seg = sum(0 in f for f in p.F); k = (len(p.V) - 1) // seg; pick.append((i, a + np.r_[0, 1 + (k - 2) * seg + np.round(np.linspace(0, seg, 8, endpoint=False)).astype(int)], np.array([(0, 1 + q, 1 + (q + 1) % 8) for q in range(8)])))
    d = o.copy(); d.data = o.data.copy(); bpy.context.scene.collection.objects.link(d); [d.modifiers.remove(m) for m in list(d.modifiers)]; gone = np.isin(M.PI, bad)
    bm = bmesh.new(); bm.from_mesh(d.data); bm.verts.ensure_lookup_table(); bmesh.ops.delete(bm, geom=[v for v in bm.verts if gone[v.index]], context='VERTS'); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6); bm.to_mesh(d.data); bm.free()   # 顺手焊上嘴缝，减面时不会张开
    P = np.array([v.co for v in d.data.vertices], float); tw = sum((w for b, w in M.W.items() if b.startswith('tail')), np.zeros(len(M.V))); d.vertex_groups.clear(); g = d.vertex_groups.new(name='far'); w = 1 - .97 * tw[keep[cKDTree(M.V[keep]).query(P)[1]]]   # 权重不能正好是 0，那样的边减面器一条都不合并
    for q in range(len(w)): g.add([q], float(w[q]), 'REPLACE')
    m = d.modifiers.new('dec', 'DECIMATE'); want = tris - sum(len(F) * (2 if 'lid' + nm[i][-2:] in M.W else 1) for i, _, F in pick); m.use_collapse_triangulate = True; m.use_symmetry = True; m.symmetry_axis = 'X'; m.vertex_group = 'far'
    def cut(f):
        m.vertex_group_factor = f; a, b = 0., 1.2 * want / len(d.data.polygons); ev = lambda: d.evaluated_get(bpy.context.evaluated_depsgraph_get())
        for _ in range(9):   # 对称减面时面数和比例对不上，直接按面数找比例
            m.ratio = (a + b) / 2; a, b = (m.ratio, b) if len(ev().data.polygons) <= want else (a, m.ratio)
        m.ratio = a; me = bpy.data.meshes.new_from_object(ev()); x = np.array([v.co for v in me.vertices], float); T = np.array([q.vertices[:] for q in me.polygons]); u = np.empty(len(T) * 6); me.uv_layers[0].data.foreach_get('uv', u); tm = np.array([q.material_index for q in me.polygons]); bpy.data.meshes.remove(me)
        r, j = cKDTree(M.V[keep]).query(x, 6); return x, T, u.reshape(-1, 3, 2), tm, r, keep[j], int((tw[keep[j[:, 0]]][T] > .5).all(1).sum())
    lo, hi, best = 1e-11, 1e-5, cut(0.)   # 找一个系数，让尾巴正好留到想要的面数（代价是距离平方乘面积，量级很小，按对数二分）
    for _ in range(10 if best[-1] < tail else 0):
        mid = math.sqrt(lo * hi); c = cut(mid); lo, hi = (mid, hi) if c[-1] < tail else (lo, mid)
        if c[-1] >= tail: best = c
    x, T, U, tm, r, j, _ = best; bpy.data.objects.remove(d); r = 1 / (r + 1e-3 * np.ptp(x, axis=0).max()); r /= r.sum(1)[:, None]
    V, N, A, TT, TU, TM = [x], [M.N[j[:, 0]]], [(M.R[j] * r).sum(1)], [T], [U], [tm]; W = {b: [(w[j] * r).sum(1)] for b, w in M.W.items()}; off = len(x); bvh = BVHTree.FromPolygons([tuple(v) for v in x], [tuple(map(int, t)) for t in T])
    for i, v, F in pick:
        y = M.V[v].copy(); uv = {}; [uv.update(zip(t, u)) for t, u in zip(M.T[M.PI[M.T[:, 0]] == i], M.TU[M.PI[M.T[:, 0]] == i])]
        n = unit(M.N[v[0]]); R = np.linalg.norm(y[1:] - y[0], axis=1).max(); up = 0.   # 粗糙的脸会鼓出来盖住眼睛：量出最多盖了多少，整只往外推这么多
        for q in np.r_[y, (y[1:] + y[0]) / 2, (y[1:] + np.roll(y[1:], -1, 0)) / 2]: h = bvh.ray_cast(Vector(q + n * R), Vector(-n), 2 * R); up = max(up, R - h[3] if h[0] is not None else 0)
        up = min(up, .6 * R); y = M.V[v] + n * (up + .11 * R)
        f = np.cross(y[F[:, 1]] - y[F[:, 0]], y[F[:, 2]] - y[F[:, 0]]); F = np.where(((f * M.N[v][F].mean(1)).sum(1) < 0)[:, None], F[:, ::-1], F)
        V.append(y); N.append(M.N[v]); A.append(M.R[v]); TT.append(F + off); TU.append(np.array([[uv[v[q]] for q in t] for t in F])); TM.append(np.full(len(F), M.parts[i].mat)); off += len(y); lid = 'lid' + nm[i][-2:]; [W[b].append(w[v] if lid not in M.W else np.full(len(v), float(b == lid))) for b, w in M.W.items()]
        if lid in M.W:   # 垫在后面的闭眼片：贴图坐标取闭合时盖在同一位置的那几个眼皮顶点
            q = nm.index(lid); g = np.where(M.PI == q)[0]; uv = {}; [uv.update(zip(t, u)) for t, u in zip(M.T[M.PI[M.T[:, 0]] == q], M.TU[M.PI[M.T[:, 0]] == q])]; z = M.V[v] + n * (up + .03 * R); a, b = cKDTree(M.parts[q].tp).query(M.V[v], 4); a = 1 / (a + 1e-6); a /= a.sum(1)[:, None]
            H = np.array([[uv[g[c]] for c in e] for e in b]); H = (H * a[..., None]).sum(1); V.append(z); N.append(M.N[keep[cKDTree(M.V[keep]).query(z, 12)[1]]].mean(1)); A.append(np.ones(len(z))); TT.append(F + off); TU.append(H[F]); TM.append(np.full(len(F), M.parts[q].mat)); off += len(z); [W[e].append(np.full(len(z), float(e == 'head'))) for e in M.W]
    Q = copy.copy(M); Q.name = name or o.name + '_far'; Q.V, Q.N, Q.R, Q.T, Q.TU, Q.TM = map(np.concatenate, (V, N, A, TT, TU, TM)); Q.W = limit4({b: np.concatenate(w) for b, w in W.items()}); Q.mats = M.mats[:int(Q.TM.max()) + 1]; return Q.build()
