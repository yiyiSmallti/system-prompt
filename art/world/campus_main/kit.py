"""建模工具：三角面汤，每个角带 UV、法线、摆动量、随机数。单位米，Blender 轴向（x 东、y 北、z 上）。

墙面零件在「墙面空间」里做：x 沿墙向右（从墙外看）、y 向上、z 朝墙外，用 wall() 的矩阵摆到世界里。
石墙、屋面这类满铺贴图的 UV 不在零件里算，最后按世界坐标统一投影（Tile），所以拼起来的墙砖缝是连续的。
"""
import math
import numpy as np
import bpy  # noqa: F401  mathutils 跟着 bpy 来
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt

TAU = math.tau


# ---------------------------------------------------------------- 表面：决定一个零件怎么取 UV
class Tile:
    """满铺贴图，size = 贴图一格多少米。"""
    def __init__(s, mat, size): s.mat, s.size = mat, size


class Cell:
    """色板里的一格，贴图里画了上亮下暗的渐变，v 跟着零件的高度走。"""
    def __init__(s, mat, rect): s.mat, s.rect = mat, rect


class Band:
    """横向可重复的一条（线脚、砖带），period = u 走 1 是多少米。"""
    def __init__(s, mat, v0, v1, period): s.mat, s.v0, s.v1, s.period = mat, v0, v1, period


class Pic:
    """图集里的一幅画，四边形的四个角按 左下、右下、右上、左上 对上。"""
    def __init__(s, mat, rect): s.mat, s.rect = mat, rect
    def sub(s, x0, y0, x1, y1):
        a, b, c, d = s.rect
        return Pic(s.mat, (a+(c-a)*x0, b+(d-b)*y0, a+(c-a)*x1, b+(d-b)*y1))


def rotz(a, o=(0, 0, 0)):
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, -s, 0, o[0]], [s, c, 0, o[1]], [0, 0, 1, o[2]], [0, 0, 0, 1]], float)


def shift(x=0, y=0, z=0):
    m = np.eye(4); m[:3, 3] = x, y, z; return m


def scale(x=1, y=1, z=1): return np.diag([x, y, z, 1.0])


def wall(o, n):
    """墙面空间 -> 世界：o 是墙面原点，n 是朝外的水平方向。"""
    n = np.array([n[0], n[1], 0.0]); n /= np.linalg.norm(n)
    up = np.array([0, 0, 1.0]); s = np.cross(up, n)
    m = np.eye(4); m[:3, 0], m[:3, 1], m[:3, 2], m[:3, 3] = s, up, n, o
    return m


def basis(o, x, y, z):
    m = np.eye(4); m[:3, 0], m[:3, 1], m[:3, 2], m[:3, 3] = x, y, z, o; return m


# ---------------------------------------------------------------- 倒角盒的拓扑，按省掉的面缓存
_BOX = {}


def _box_topo(skip):
    if skip in _BOX: return _BOX[skip]
    inc = {}
    for a, (lo, hi) in enumerate((('x', 'X'), ('y', 'Y'), ('z', 'Z'))):
        inc[a, 0] = lo not in skip; inc[a, 1] = hi not in skip
    bit = [[c >> 2 & 1, c >> 1 & 1, c & 1] for c in range(8)]
    ins = np.zeros((8, 3, 3))                      # 角 c、所属面 a、坐标轴 b：往里缩几个倒角
    for c in range(8):
        for a in range(3):
            for b in range(3):
                if a != b and inc[b, bit[c][b]]: ins[c, a, b] = 1 if bit[c][b] == 0 else -1
    V = np.array(bit, float)[:, None, :] + ins*.1    # 单位盒，用来定朝向
    V = V.reshape(-1, 3)
    ix = lambda c, a: c*3+a
    quads, tris = [], []

    def orient(f, out):
        p = V[list(f)]; n = np.cross(p[1]-p[0], p[2]-p[0])
        return list(f) if n @ np.asarray(out) > 0 else list(f)[::-1]
    for a in range(3):
        b, c = (a+1) % 3, (a+2) % 3
        for side in (0, 1):
            if not inc[a, side]: continue
            ring = []
            for u, v in ((0, 0), (1, 0), (1, 1), (0, 1)):
                k = [0, 0, 0]; k[a], k[b], k[c] = side, u, v
                ring.append(ix(k[0]*4+k[1]*2+k[2], a))
            out = np.zeros(3); out[a] = 1 if side else -1
            quads.append(orient(ring, out))
    nface = len(quads)
    for a in range(3):
        b, c = (a+1) % 3, (a+2) % 3                  # 沿 c 轴的棱，在 a、b 两个面之间
        for sa in (0, 1):
            for sb in (0, 1):
                if not (inc[a, sa] and inc[b, sb]): continue
                e = []
                for w in (0, 1):
                    k = [0, 0, 0]; k[a], k[b], k[c] = sa, sb, w; e.append(k[0]*4+k[1]*2+k[2])
                out = np.zeros(3); out[a] = sa*2-1; out[b] = sb*2-1
                quads.append(orient([ix(e[0], a), ix(e[1], a), ix(e[1], b), ix(e[0], b)], out))
    for c in range(8):
        if all(inc[a, bit[c][a]] for a in range(3)):
            tris.append(orient([ix(c, 0), ix(c, 1), ix(c, 2)], np.array(bit[c])*2-1.0))
    _BOX[skip] = (np.array(bit, float), ins, np.array(quads), np.array(tris).reshape(-1, 3), nface)
    return _BOX[skip]


def cdt(outer, holes=(), extra=(), edges=()):
    """带孔多边形的约束三角化，返回 (点, 三角索引)，逆时针。"""
    pts, faces = [], []
    for ring in (outer, *holes):
        faces.append(list(range(len(pts), len(pts)+len(ring)))); pts += [tuple(p) for p in ring]
    pts += [tuple(p) for p in extra]
    v, _, f, *_ = delaunay_2d_cdt([Vector(p) for p in pts], [], faces, 0, 1e-6, False)
    v = np.array([tuple(p) for p in v]); f = np.array(f)
    c = v[f].mean(1)
    keep = inside(c, outer)
    for h in holes: keep &= ~inside(c, h)
    f = f[keep]
    a, b, d = v[f[:, 0]], v[f[:, 1]], v[f[:, 2]]
    area = (b[:, 0]-a[:, 0])*(d[:, 1]-a[:, 1])-(b[:, 1]-a[:, 1])*(d[:, 0]-a[:, 0])
    f[area < 0] = f[area < 0][:, ::-1]
    return v, f[abs(area) > 1e-8]


def inside(p, poly):
    """点在多边形内（射线法），p (n,2)。"""
    p = np.atleast_2d(p); q = np.asarray(poly, float); r = np.roll(q, -1, 0); hit = np.zeros(len(p), bool)
    for (x0, y0), (x1, y1) in zip(q, r):
        cond = (y0 > p[:, 1]) != (y1 > p[:, 1])
        if y0 != y1: hit ^= cond & (p[:, 0] < (x1-x0)*(p[:, 1]-y0)/(y1-y0)+x0)
    return hit


class Geo:
    def __init__(s, up=2):
        s.up = up; s.P = []; s.U = []; s.N = []; s.M = []; s.T = []; s.G = []; s.B = []; s.X = None; s._st = []

    # ---- 变换栈
    def push(s, m): s._st.append(s.X); s.X = m if s.X is None else s.X @ m; return s
    def pop(s): s.X = s._st.pop()
    def __enter__(s): return s
    def __exit__(s, *a): s.pop()

    def tri_count(s): return sum(len(p) for p in s.P)

    def _put(s, P, U, N, mat, tile, g=0.0, b=0.5):
        n = len(P)
        if not n: return
        if N is None: N = np.full((n, 3, 3), np.nan)
        if s.X is not None:
            R = s.X[:3, :3]; P = P @ R.T + s.X[:3, 3]; N = N @ np.linalg.inv(R)
            N = N/np.maximum(np.linalg.norm(N, axis=2, keepdims=True), 1e-12)
            if np.linalg.det(R) < 0: P = P[:, ::-1]; U = U[:, ::-1]; N = N[:, ::-1]; g = g[:, ::-1] if isinstance(g, np.ndarray) else g
        s.P.append(P); s.U.append(U); s.N.append(N); s.M += [(mat, n)]
        s.T.append(np.full(n, tile, float)); s.G.append(np.broadcast_to(np.asarray(g, float), (n, 3)).copy())
        s.B.append(np.broadcast_to(np.asarray(b, float), (n,)).copy())

    def add(s, o, m=None, b=None, keep=None):
        """把另一个 Geo 摆进来；b 换掉随机数。"""
        if not o.P: return s
        if m is not None: s.push(m)
        i = 0
        for P, U, N, (mat, n), T, G, B in zip(o.P, o.U, o.N, o.M, o.T, o.G, o.B):
            if keep is None or keep(mat):
                cnt = len(s.P); s._put(P, U, N, mat, 0, G, B if b is None else b)
                s.T[cnt] = T.copy()
        if m is not None: s.pop()
        return s

    # ---- UV
    def _uv(s, surf, Q, N, zr):
        n, k = Q.shape[:2]; tile = 0.0
        if isinstance(surf, Tile): return np.zeros((n, k, 2)), surf.size
        z = Q[..., s.up]
        z0, z1 = zr if zr else (z.min(), z.max())
        t = np.clip((z-z0)/max(z1-z0, 1e-6), 0, 1)
        if isinstance(surf, Cell):
            u0, v0, u1, v1 = surf.rect
            return np.stack([np.full((n, k), (u0+u1)/2), v0+(v1-v0)*t], 2), tile
        if isinstance(surf, Band):
            U = np.zeros((n, k, 2)); up = np.zeros(3); up[s.up] = 1
            flat = abs(N[:, s.up]) > .8
            tang = np.cross(up, N); ln = np.linalg.norm(tang, axis=1); ln[ln < 1e-9] = 1; tang /= ln[:, None]
            U[..., 0] = np.einsum('nkj,nj->nk', Q, tang)/surf.period; U[..., 1] = surf.v0+(surf.v1-surf.v0)*t
            if flat.any():
                h = [a for a in range(3) if a != s.up]; q = Q[flat]; e = np.ptp(q, axis=1)
                a = np.where(e[:, h[0]] >= e[:, h[1]], h[0], h[1]); b = np.where(a == h[0], h[1], h[0]); i = np.arange(len(q))
                al = q[i, :, a]; ac = q[i, :, b]; lo = ac.min(1, keepdims=True); w = np.maximum(np.ptp(ac, axis=1)[:, None], 1e-6)
                U[flat, :, 0] = al/surf.period; U[flat, :, 1] = surf.v0+(surf.v1-surf.v0)*(.25+.5*(ac-lo)/w)
            return U, tile
        u0, v0, u1, v1 = surf.rect
        c = np.array([[u0, v0], [u1, v0], [u1, v1], [u0, v1]])[:k]
        return np.broadcast_to(c, (n, k, 2)).copy(), tile

    # ---- 基本面
    def quads(s, Q, surf, N=None, U=None, zr=None, g=0.0, b=0.5):
        Q = np.asarray(Q, float).reshape(-1, 4, 3)
        fn = np.cross(Q[:, 2]-Q[:, 0], Q[:, 3]-Q[:, 1]); fn /= np.maximum(np.linalg.norm(fn, axis=1, keepdims=True), 1e-12)
        if U is None: U, tile = s._uv(surf, Q, fn, zr)
        else: U = np.asarray(U, float).reshape(-1, 4, 2); tile = 0.0
        a, c = [0, 1, 2], [0, 2, 3]
        P = np.concatenate([Q[:, a], Q[:, c]]); U = np.concatenate([U[:, a], U[:, c]])
        if N is not None: N = np.concatenate([N[:, a], N[:, c]])
        if isinstance(g, np.ndarray): g = np.concatenate([g[:, a], g[:, c]])
        if isinstance(b, np.ndarray): b = np.concatenate([b, b])
        s._put(P, U, N, surf.mat, tile, g, b)

    def tris(s, T, surf, N=None, U=None, zr=None, g=0.0, b=0.5):
        T = np.asarray(T, float).reshape(-1, 3, 3)
        if not len(T): return
        fn = np.cross(T[:, 1]-T[:, 0], T[:, 2]-T[:, 0]); fn /= np.maximum(np.linalg.norm(fn, axis=1, keepdims=True), 1e-12)
        if U is None: U, tile = s._uv(surf, T, fn, zr)
        else: U = np.asarray(U, float).reshape(-1, 3, 2); tile = 0.0
        s._put(T, U, N, surf.mat, tile, g, b)

    def quad(s, p0, p1, p2, p3, surf, **k): s.quads([[p0, p1, p2, p3]], surf, **k)

    def grid(s, p0, p1, p2, p3, nx, ny, surf, g=None, fn=None, **k):
        """双线性细分的四边形；fn(P,u,v) 可以把点推弯。"""
        a, b, c, d = (np.asarray(p, float) for p in (p0, p1, p2, p3))
        u = np.linspace(0, 1, nx+1); v = np.linspace(0, 1, ny+1); V, U = np.meshgrid(v, u, indexing='ij')
        P = ((1-U)*(1-V))[..., None]*a+(U*(1-V))[..., None]*b+(U*V)[..., None]*c+((1-U)*V)[..., None]*d
        if fn: P = fn(P, U, V)
        i = lambda A: np.stack([A[:-1, :-1], A[:-1, 1:], A[1:, 1:], A[1:, :-1]], 2).reshape(-1, 4, *A.shape[2:])
        uv = None
        if isinstance(surf, Pic):
            r = surf.rect; uv = i(np.stack([r[0]+(r[2]-r[0])*U, r[1]+(r[3]-r[1])*V], 2))
        nn = None
        if fn:
            du = np.gradient(P, axis=1); dv = np.gradient(P, axis=0); nn = np.cross(du, dv); nn /= np.maximum(np.linalg.norm(nn, axis=2, keepdims=True), 1e-12); nn = i(nn)
        s.quads(i(P), surf, U=uv, N=nn, g=0.0 if g is None else i(g(U, V)), **k)

    # ---- 盒子
    def box(s, lo, hi, surf, bevel=0.0, skip='', front=None, g=0.0, b=0.5, zr=None):
        """front={'X':surf} 给某个面单独的表面。"""
        lo, hi = np.minimum(lo, hi).astype(float), np.maximum(lo, hi).astype(float); d = hi-lo
        bevel = min(bevel, d.min()*.45)
        bits, ins, quads, tris, nface = _box_topo(skip)
        V = (lo+bits*d)[:, None, :]+ins*bevel; V = V.reshape(-1, 3)
        z = zr or (lo[s.up], hi[s.up])
        if bevel <= 0: quads, tris = quads[:nface], tris[:0]
        if front:
            order = [f for f in 'xXyYzZ' if f not in skip]; keep = [i for i in range(len(quads)) if i >= nface or order[i] not in front]
            for i, f in enumerate(order):
                if f in front and front[f] is not None: s.quads(s._face(V[quads[i]], f)[None], front[f], g=g, b=b, zr=z)
            quads = quads[keep]
        if len(quads): s.quads(V[quads], surf, zr=z, g=g, b=b)
        if len(tris): s.tris(V[tris], surf, zr=z, g=g, b=b)

    def _face(s, q, f):
        """让正面四角从左下开始逆时针，贴画用。"""
        up = s.up; c = q.mean(0); n = np.cross(q[2]-q[0], q[3]-q[1]); upv = np.zeros(3); upv[up] = 1
        if abs(n[up]) > .8*np.linalg.norm(n): upv = np.zeros(3); upv[1 if up == 2 else 2] = 1
        r = np.cross(upv, n); r /= np.linalg.norm(r); a = [((p-c) @ r, (p-c) @ upv) for p in q]
        k = min(range(4), key=lambda i: a[i][0]+a[i][1]); return np.roll(q, -k, 0)

    def cbox(s, c, d, surf, **k):
        c, d = np.asarray(c, float), np.asarray(d, float); s.box(c-d/2, c+d/2, surf, **k)

    # ---- 平面多边形、挤出
    def poly(s, outer, d, surf, holes=(), flip=False, pic=None, extra=(), b=0.5):
        """墙面空间里 z=d 的带孔平面，朝 +z（flip 朝 -z）。pic=(x0,y0,x1,y1) 把画按这个框贴上去。"""
        v, f = cdt(outer, holes, extra)
        P = np.concatenate([v[f], np.full((*f.shape, 1), float(d))], 2)
        U = None
        if pic is not None:
            r = surf.rect; x0, y0, x1, y1 = pic
            U = np.stack([r[0]+(r[2]-r[0])*(P[..., 0]-x0)/(x1-x0), r[1]+(r[3]-r[1])*(P[..., 1]-y0)/(y1-y0)], 2)
        if flip: P = P[:, ::-1]; U = U[:, ::-1] if U is not None else None
        s.tris(P, surf, U=U, b=b)

    def rim(s, pts, d0, d1, surf, inward=False, closed=True, smooth=38, zr=None):
        """轮廓沿 z 从 d0 到 d1 的侧面；轮廓逆时针时朝外，inward 朝里（孔的侧壁）。"""
        p = np.asarray(pts, float); q = np.roll(p, -1, 0)
        if not closed: p, q = p[:-1], q[:-1]
        e = q-p; ln = np.linalg.norm(e, axis=1); ok = ln > 1e-7; p, q, e, ln = p[ok], q[ok], e[ok], ln[ok]
        n = np.stack([e[:, 1], -e[:, 0]], 1)/ln[:, None]
        cosl = math.cos(math.radians(smooth)); k = len(n)
        pn, nn = np.roll(n, 1, 0), np.roll(n, -1, 0)
        a = np.where(((pn*n).sum(1) > cosl)[:, None], pn+n, n); b = np.where(((nn*n).sum(1) > cosl)[:, None], nn+n, n)
        if not closed: a[0], b[-1] = n[0], n[-1]
        a /= np.linalg.norm(a, axis=1, keepdims=True); b /= np.linalg.norm(b, axis=1, keepdims=True)
        z = lambda A, d: np.concatenate([A, np.full((k, 1), float(d))], 1)
        Q = np.stack([z(p, d0), z(q, d0), z(q, d1), z(p, d1)], 1); N = np.stack([z(a, 0), z(b, 0), z(b, 0), z(a, 0)], 1)
        if inward: Q, N = Q[:, ::-1], -N[:, ::-1]
        U = None
        if isinstance(surf, Tile) or isinstance(surf, Band):
            c = np.concatenate([[0], np.cumsum(ln)]); u0, u1 = c[:-1], c[1:]
            if isinstance(surf, Tile):
                sz = surf.size; U = np.stack([np.stack([u0*0+d0, u0], 1), np.stack([u0*0+d0, u1], 1), np.stack([u0*0+d1, u1], 1), np.stack([u0*0+d1, u0], 1)], 1)/sz
            else:
                pr = surf.period; U = np.stack([np.stack([u0/pr, u0*0+surf.v0], 1), np.stack([u1/pr, u0*0+surf.v0], 1), np.stack([u1/pr, u0*0+surf.v1], 1), np.stack([u0/pr, u0*0+surf.v1], 1)], 1)
            if inward: U = U[:, ::-1]
        s.quads(Q, surf, N=N, U=U, zr=zr)

    def slab(s, outer, d0, d1, surf, holes=(), side=None, back=False, hole_side=None, smooth=38):
        """带孔的板：正面在 d1，侧壁 d0..d1。"""
        s.poly(outer, d1, surf, holes)
        if back: s.poly(outer, d0, surf, holes, flip=True)
        s.rim(outer, d0, d1, side or surf, smooth=smooth)
        for h in holes: s.rim(h, d0, d1, hole_side or side or surf, inward=True, smooth=smooth)

    # ---- 沿路径扫掠一个截面（线脚、拱券、扶手、路缘）
    def sweep(s, path, n, prof, surf, closed=False, caps=False, smooth=38, flip=False, prof_smooth=0, zr=None):
        """n 是路径平面的法线；截面坐标 (a,b)：a 指向行进方向右侧、b 沿 n。
        截面顺序：楼在路径左侧时从下往上列就是朝外的。"""
        p = np.asarray(path, float); n = np.asarray(n, float); m = len(p)
        nxt = np.roll(p, -1, 0); t = nxt-p
        if not closed: t[-1] = t[-2]
        t /= np.maximum(np.linalg.norm(t, axis=1, keepdims=True), 1e-12); a = np.cross(t, n); a /= np.linalg.norm(a, axis=1, keepdims=True)
        prev = np.roll(a, 1, 0)
        if not closed: prev[0] = a[0]
        mit = a+prev; mit /= np.maximum(1+(a*prev).sum(1, keepdims=True), .25)
        if not closed: mit[-1] = a[-1]
        pr = np.asarray(prof, float); V = p[:, None]+pr[None, :, :1]*mit[:, None]+pr[None, :, 1:]*n
        W = np.roll(V, -1, 0) if closed else V[1:]; V0 = V if closed else V[:-1]
        k = len(V0); j = len(pr)-1
        Q = np.stack([V0[:, :-1], W[:, :-1], W[:, 1:], V0[:, 1:]], 2)             # (k,j,4,3)
        e = pr[1:]-pr[:-1]; en = np.stack([e[:, 1], -e[:, 0]], 1); en /= np.maximum(np.linalg.norm(en, axis=1, keepdims=True), 1e-12)
        ea = eb = en
        if prof_smooth:
            c = math.cos(math.radians(prof_smooth)); L = np.roll(en, 1, 0); R = np.roll(en, -1, 0)
            la = (L*en).sum(1) > c; lb = (R*en).sum(1) > c; la[0] = lb[-1] = False
            if np.allclose(pr[0], pr[-1]): la[0] = (en[-1] @ en[0]) > c; lb[-1] = la[0]
            ea = np.where(la[:, None], L+en, en); eb = np.where(lb[:, None], R+en, en)
            ea = ea/np.linalg.norm(ea, axis=1, keepdims=True); eb = eb/np.linalg.norm(eb, axis=1, keepdims=True)
        cl = math.cos(math.radians(smooth)); seg = a[:k]
        pa = np.where(((prev[:k]*seg).sum(1) > cl)[:, None], prev[:k]+seg, seg); na_ = np.roll(a, -1, 0)[:k]
        if not closed: na_[-1] = seg[-1]
        qa = np.where(((na_*seg).sum(1) > cl)[:, None], na_+seg, seg)
        pa /= np.linalg.norm(pa, axis=1, keepdims=True); qa /= np.linalg.norm(qa, axis=1, keepdims=True)
        nv = lambda A, E: A[:, None]*E[None, :, :1]+n*E[None, :, 1:]
        N = np.stack([nv(pa, ea), nv(qa, ea), nv(qa, eb), nv(pa, eb)], 2); N /= np.maximum(np.linalg.norm(N, axis=3, keepdims=True), 1e-12)
        U = None
        if isinstance(surf, (Band, Tile)):
            L = np.linalg.norm(W[:, 0]-V0[:, 0], axis=1); c = np.concatenate([[0], np.cumsum(L)])
            pl = np.concatenate([[0], np.cumsum(np.linalg.norm(e, axis=1))])
            if isinstance(surf, Band): c = c/surf.period; w = surf.v0+(surf.v1-surf.v0)*pl/pl[-1]
            else: c = c/surf.size; w = pl/surf.size
            u0 = np.repeat(c[:-1, None], j, 1); u1 = np.repeat(c[1:, None], j, 1); w0 = np.repeat(w[None, :-1], k, 0); w1 = np.repeat(w[None, 1:], k, 0)
            U = np.stack([np.stack([u0, w0], 2), np.stack([u1, w0], 2), np.stack([u1, w1], 2), np.stack([u0, w1], 2)], 2).reshape(-1, 4, 2)
        Q = Q.reshape(-1, 4, 3); N = N.reshape(-1, 4, 3)
        if flip: Q, N = Q[:, ::-1], -N[:, ::-1]; U = U[:, ::-1] if U is not None else None
        s.quads(Q, surf, N=N, U=U, zr=zr)
        if caps and not closed:
            v, f = cdt(pr[:-1] if np.allclose(pr[0], pr[-1]) else pr)
            sg = 1 if _area(pr) > 0 else -1
            for i, sd in ((0, -1), (-1, 1)):
                P = (p[i]+v[:, :1]*mit[i]+v[:, 1:]*n)[f]
                nn = np.cross(P[0, 1]-P[0, 0], P[0, 2]-P[0, 0]); want = t[i]*sd
                s.tris(P if nn @ want > 0 else P[:, ::-1], surf, zr=zr)

    # ---- 车削、管子
    def lathe(s, prof, c, seg, surf, a0=0.0, a1=TAU, smooth=True, prof_smooth=45, axis=2, zr=None, vperiod=None):
        """prof [(r,z)…] 从下往上列（外侧朝外）。"""
        pr = np.asarray(prof, float); th = np.linspace(a0, a1, seg+1); full = abs(a1-a0-TAU) < 1e-6
        C, S = np.cos(th), np.sin(th)
        P = np.stack([pr[None, :, 0]*C[:, None], pr[None, :, 0]*S[:, None], np.repeat(pr[None, :, 1], seg+1, 0)], 2)
        if full: P[-1] = P[0]
        e = pr[1:]-pr[:-1]; en = np.stack([e[:, 1], -e[:, 0]], 1); L = np.linalg.norm(e, axis=1); en /= np.maximum(L[:, None], 1e-12)
        ea, eb = en.copy(), en.copy(); cl = math.cos(math.radians(prof_smooth))
        for i in range(1, len(en)):
            if en[i-1] @ en[i] > cl: m = en[i-1]+en[i]; m /= np.linalg.norm(m); eb[i-1] = m; ea[i] = m
        Q = np.stack([P[:-1, :-1], P[1:, :-1], P[1:, 1:], P[:-1, 1:]], 2).reshape(-1, 4, 3)
        if smooth:
            nv = lambda i, E: np.stack([E[None, :, 0]*C[i][:, None], E[None, :, 0]*S[i][:, None], np.repeat(E[None, :, 1], seg, 0)], 2)
            A, B = slice(0, seg), slice(1, seg+1); N = np.stack([nv(A, ea), nv(B, ea), nv(B, eb), nv(A, eb)], 2).reshape(-1, 4, 3)
        else: N = None
        U = None; j = len(en)
        if isinstance(surf, (Tile, Band)):
            R = max(pr[:, 0].max(), .01); pl = np.concatenate([[0], np.cumsum(L)])
            if isinstance(surf, Tile): u = th*R/surf.size; w = pl/surf.size
            else: u = th*R/surf.period; w = surf.v0+(surf.v1-surf.v0)*pl/pl[-1]
            u0 = np.repeat(u[:-1, None], j, 1); u1 = np.repeat(u[1:, None], j, 1); w0 = np.repeat(w[None, :-1], seg, 0); w1 = np.repeat(w[None, 1:], seg, 0)
            U = np.stack([np.stack([u0, w0], 2), np.stack([u1, w0], 2), np.stack([u1, w1], 2), np.stack([u0, w1], 2)], 2).reshape(-1, 4, 2)
        deg = np.linalg.norm(np.cross(Q[:, 2]-Q[:, 0], Q[:, 3]-Q[:, 1]), axis=1) > 1e-10
        Q = Q[deg]; N = N[deg] if N is not None else None; U = U[deg] if U is not None else None
        if axis == 1:                                       # 绕墙面空间的 y（上）轴
            f = lambda A: np.stack([A[..., 0], A[..., 2], -A[..., 1]], -1); Q = f(Q); N = f(N) if N is not None else None
        elif axis == 0:
            f = lambda A: np.stack([A[..., 2], A[..., 0], A[..., 1]], -1); Q = f(Q); N = f(N) if N is not None else None
        s.quads(Q+np.asarray(c, float), surf, N=N, U=U, zr=zr)

    def cyl(s, c, r, h, seg, surf, top=True, bot=False, bevel=0.0, r1=None, axis=2, zr=None):
        r1 = r if r1 is None else r1; p = [(r, 0), (r1, h-bevel)]
        if bot: p = [(0, 0)]+p
        if bevel: p += [(r1-bevel, h)]
        if top: p += [(0, h)]
        s.lathe(p, c, seg, surf, axis=axis, zr=zr)

    def ball(s, c, r, surf, seg=10, rings=6, sz=1.0):
        a = np.linspace(-math.pi/2, math.pi/2, rings+1); s.lathe([(abs(r*math.cos(t)) if abs(math.cos(t)) > 1e-6 else 0, r*sz*math.sin(t)) for t in a], c, seg, surf, prof_smooth=80)

    def tube(s, pts, r, sides, surf, caps=True, closed=False, smooth=True, zr=None):
        p = np.asarray(pts, float); n = len(p); r = np.broadcast_to(np.asarray(r, float), (n,))
        t = np.empty_like(p); d = p[1:]-p[:-1]; d = d/np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-12)
        if closed: dd = np.vstack([d, (p[0]-p[-1])/max(np.linalg.norm(p[0]-p[-1]), 1e-12)]); t = dd+np.roll(dd, 1, 0)
        else: t[0], t[-1] = d[0], d[-1]; t[1:-1] = d[1:]+d[:-1]
        t /= np.maximum(np.linalg.norm(t, axis=1, keepdims=True), 1e-12)
        ref = np.array([0, 0, 1.0]) if abs(t[0, 2]) < .9 else np.array([1.0, 0, 0])
        A = np.empty_like(p); x = np.cross(t[0], ref); A[0] = x/np.linalg.norm(x)
        for i in range(1, n): x = A[i-1]-t[i]*(A[i-1] @ t[i]); A[i] = x/max(np.linalg.norm(x), 1e-12)
        B = np.cross(t, A); th = np.linspace(0, TAU, sides, endpoint=False)+(TAU/sides/2 if sides == 4 else 0)
        O = A[:, None]*np.cos(th)[None, :, None]+B[:, None]*np.sin(th)[None, :, None]
        # 折角处把截面放大到斜接，方管转弯不会变细
        k = np.ones(n)
        if n > 2:
            c = np.clip((d[1:]*d[:-1]).sum(1), -.5, 1); k[1:-1] = 1/np.sqrt((1+c)/2)
        V = p[:, None]+O*(r*k)[:, None, None]
        idx = np.arange(n) if closed else np.arange(n-1); jdx = (idx+1) % n; a = np.arange(sides); b = (a+1) % sides
        Q = np.stack([V[idx][:, a], V[idx][:, b], V[jdx][:, b], V[jdx][:, a]], 2).reshape(-1, 4, 3)
        N = np.stack([O[idx][:, a], O[idx][:, b], O[jdx][:, b], O[jdx][:, a]], 2).reshape(-1, 4, 3) if smooth and sides > 4 else None
        U = None
        if isinstance(surf, (Tile, Band)):
            L = np.concatenate([[0], np.cumsum(np.linalg.norm(p[1:]-p[:-1], axis=1))]); sz = surf.size if isinstance(surf, Tile) else surf.period
            w = (np.arange(sides+1)/sides); w = w*max(r.max()*TAU/sz, .05) if isinstance(surf, Tile) else surf.v0+(surf.v1-surf.v0)*w
            u0 = np.repeat(L[idx][:, None]/sz, sides, 1); u1 = np.repeat(L[jdx][:, None]/sz, sides, 1); w0 = np.repeat(w[None, :-1], len(idx), 0); w1 = np.repeat(w[None, 1:], len(idx), 0)
            U = np.stack([np.stack([u0, w0], 2), np.stack([u0, w1], 2), np.stack([u1, w1], 2), np.stack([u1, w0], 2)], 2).reshape(-1, 4, 2)
        zr = zr or (V[..., s.up].min(), V[..., s.up].max())
        s.quads(Q, surf, N=N, U=U, zr=zr)
        if caps and not closed:
            f = np.array([[0, i, i+1] for i in range(1, sides-1)])
            s.tris(V[0][f][:, ::-1], surf, zr=zr); s.tris(V[-1][f], surf, zr=zr)

    def bar(s, a, b, w, surf, h=None, caps=False, up=(0, 0, 1), zr=None):
        """方条：从 a 到 b，宽 w、高 h（沿 up）。"""
        a, b = np.asarray(a, float), np.asarray(b, float); t = b-a; L = np.linalg.norm(t); t = t/L; up = np.asarray(up, float)
        if abs(t @ up) > .99: up = np.array([1.0, 0, 0]) if abs(t[0]) < .9 else np.array([0, 1.0, 0])
        x = np.cross(t, up); x /= np.linalg.norm(x); y = np.cross(x, t); h = w if h is None else h
        c = [(-w/2, -h/2), (w/2, -h/2), (w/2, h/2), (-w/2, h/2)]
        V = np.array([[p+x*u+y*v for u, v in c] for p in (a, b)])
        Q = [[V[0, i], V[0, (i+1) % 4], V[1, (i+1) % 4], V[1, i]] for i in range(4)]
        if caps: Q += [[V[0, 3], V[0, 2], V[0, 1], V[0, 0]], [V[1, 0], V[1, 1], V[1, 2], V[1, 3]]]
        Q = np.array(Q); n = np.cross(Q[:, 2]-Q[:, 0], Q[:, 3]-Q[:, 1]); m = Q.mean(1)-(a+b)/2
        bad = (n*m).sum(1) < 0; Q[bad] = Q[bad][:, ::-1]
        s.quads(Q, surf, zr=zr)

    def bars(s, C, r, z0, z1, surf, sides=4, tip=0.0, tip_surf=None, flare=0.0):
        """一排竖杆（栅栏），C (n,2) 是平面位置；tip 是矛尖高度。"""
        C = np.asarray(C, float).reshape(-1, 2); n = len(C); th = np.arange(sides)*TAU/sides+TAU/sides/2
        o = np.stack([np.cos(th), np.sin(th)], 1)*r; a = np.arange(sides); b = (a+1) % sides
        v = lambda off, z: np.concatenate([C[:, None]+off[None], np.broadcast_to(np.asarray(z, float).reshape(-1, 1, 1), (n, sides, 1))], 2)
        A, B = v(o, z0), v(o, z1); s.quads(np.stack([A[:, a], A[:, b], B[:, b], B[:, a]], 2).reshape(-1, 4, 3), surf)
        if tip:
            z1 = np.broadcast_to(np.asarray(z1, float), (n,)); ts = tip_surf or surf; base = B; zt = z1
            if flare:
                F = v(o*flare, z1+tip*.3); s.quads(np.stack([B[:, a], B[:, b], F[:, b], F[:, a]], 2).reshape(-1, 4, 3), ts); base = F
            apex = np.concatenate([C, (z1+tip)[:, None]], 1); s.tris(np.stack([base[:, a], base[:, b], np.repeat(apex[:, None], sides, 1)], 2).reshape(-1, 3, 3), ts)


def _area(p):
    p = np.asarray(p); x, y = p[:, 0], p[:, 1]; return ((x*np.roll(y, -1)-np.roll(x, -1)*y).sum())/2


# ---------------------------------------------------------------- 二维轮廓
def arch(cx, hw, y0, rise, n=8):
    """尖拱：从右起拱点经拱尖到左起拱点（逆时针），rise>=hw 是两心拱，矮的按比例压扁。"""
    r = max(rise, hw*1.0001); k = rise/r; R = (hw*hw+r*r)/(2*hw); th = math.atan2(r, R-hw)
    f = [((R*math.cos(t)-(R-hw)), R*math.sin(t)*k) for t in np.linspace(0, th, n+1)]
    right = [(cx+x, y0+y) for x, y in f]; right[-1] = (cx, y0+rise)
    return right+[(2*cx-x, y) for x, y in right[-2::-1]]


def lancet(cx, hw, sill, spring, rise, n=8):
    """尖拱窗的整圈轮廓，逆时针，从左下角起。"""
    return [(cx-hw, sill), (cx+hw, sill)]+arch(cx, hw, spring, rise, n)


def round_arch(cx, hw, y0, n=10): return [(cx+hw*math.cos(t), y0+hw*math.sin(t)) for t in np.linspace(0, math.pi, n+1)]


def circle(cx, cy, r, n=16, a0=0.0): return [(cx+r*math.cos(a0+TAU*i/n), cy+r*math.sin(a0+TAU*i/n)) for i in range(n)]


def foil(cx, cy, r, lobes=4, n=5, a0=math.pi/4):
    """三叶、四叶、六叶饰：lobes 个圆的外包络，外接圆半径 r。"""
    half = math.pi/lobes; rl = r*math.sin(half)/(1+math.sin(half))*1.1; rc = r-rl
    rho = rc*math.cos(half)+math.sqrt(rl*rl-(rc*math.sin(half))**2); ang = math.atan2(rho*math.sin(half), rho*math.cos(half)-rc)
    out = []
    for i in range(lobes):
        a = a0+i*TAU/lobes; x, y = cx+rc*math.cos(a), cy+rc*math.sin(a)
        out += [(x+rl*math.cos(a+t), y+rl*math.sin(a+t)) for t in np.linspace(-ang, ang, n+1)[:-1]]
    return out


def rrect(x0, y0, x1, y1, r, n=4):
    o = []
    for cx, cy, a in ((x1-r, y0+r, -90), (x1-r, y1-r, 0), (x0+r, y1-r, 90), (x0+r, y0+r, 180)):
        o += [(cx+r*math.cos(math.radians(a+90*i/n)), cy+r*math.sin(math.radians(a+90*i/n))) for i in range(n+1)]
    return o


# ---------------------------------------------------------------- 收尾：摊平成数组
def flatten(g):
    """返回 P(n,3,3) U(n,3,2) N(n,3,3) M(名字数组) G(n,3) B(n,)。满铺贴图在这里按世界坐标投影。"""
    P = np.concatenate(g.P); U = np.concatenate(g.U).copy(); N = np.concatenate(g.N).copy(); T = np.concatenate(g.T); G = np.concatenate(g.G); B = np.concatenate(g.B)
    M = np.concatenate([np.full(n, m, dtype=object) for m, n in g.M])
    fn = np.cross(P[:, 1]-P[:, 0], P[:, 2]-P[:, 0]); L = np.linalg.norm(fn, axis=1); ok = L > 2e-7
    P, U, N, T, G, B, M, fn = P[ok], U[ok], N[ok], T[ok], G[ok], B[ok], M[ok], fn[ok]/L[ok][:, None]
    flat = np.isnan(N).any((1, 2)); N[flat] = fn[flat][:, None]
    i = T > 0
    if i.any():
        q = np.round(fn[i], 3); z = np.array([0, 0, 1.0]); t = np.cross(z, q); l = np.linalg.norm(t, axis=1); h = l < .05
        l[h] = 1; t = t/l[:, None]; b = np.cross(q, t); t[h] = (1, 0, 0); b[h] = (0, 1, 0)
        p = P[i]; sz = T[i][:, None]; u = np.einsum('nkj,nj->nk', p, t)/sz; v = np.einsum('nkj,nj->nk', p, b)/sz
        # 竖直墙的 v 用真高度，斜面沿坡走；整数部分去掉一层，免得浮点误差
        U[i] = np.stack([u, v], 2)-np.floor(np.stack([u, v], 2).mean(1, keepdims=True))
    return dict(P=P, U=U, N=N, M=M, G=G, B=B, F=fn)
