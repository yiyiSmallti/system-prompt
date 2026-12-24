"""几何内核：所有形体都是 numpy 三角形集合，最后一次性写进 Blender。

材质写成「类.名字」：paint.white（色板）、stone.ashlar / wood.deck（条带贴图）、print.xxx / sign.xxx / leaf.xxx（图集）、
grass / pave / brick / bike / sand / water / glass / window。名字后面加 ! 表示用浅一号的棱边色。
朝向：yaw 与 Unity 相同（0 朝北、90 朝东），部件在自己的坐标里正面朝 -Y。
"""
import math
import numpy as np
import bpy  # noqa: F401  先载入 bpy，才有 mathutils
from mathutils import geometry

import paint as tx

PI, TAU = math.pi, math.tau
RNG = np.random.default_rng(20261224)
A = np.array


def rad(d):
    return d * PI / 180


def rx(a):
    c, s = math.cos(a), math.sin(a)
    return A([[1, 0, 0], [0, c, -s], [0, s, c]], float)


def ry(a):
    c, s = math.cos(a), math.sin(a)
    return A([[c, 0, s], [0, 1, 0], [-s, 0, c]], float)


def rz(a):
    c, s = math.cos(a), math.sin(a)
    return A([[c, -s, 0], [s, c, 0], [0, 0, 1]], float)


def yaw_m(yaw):
    """把正面朝 -Y 的部件转到 Unity 的 yaw。"""
    return rz(PI - rad(yaw))


def norm(v):
    v = np.asarray(v, float)
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)


# ---------------------------------------------------------------- 贴图坐标
def uv_auto(mat, P, N, S=None, T=None, Tm=None):
    """按材质给 (T,3,2) 贴图坐标。S/T 是面上的米制坐标，Tm 是 T 方向总长。"""
    cls, _, key = mat.partition('.')
    hi = key.endswith('!'); key = key.rstrip('!')
    if cls in ('paint', 'lamp', 'play'):
        z = P[..., 2]; lo, h = z.min(), z.max()
        t = np.full(z.shape, .72) if h - lo < 2e-3 else (z - lo) / (h - lo)
        u, v0, v1 = tx.swatch(key, hi)
        return np.stack([np.full(z.shape, u), v0 + (v1 - v0) * t], -1)
    if S is None:
        n = np.abs(N.mean(1)); ax = np.argmax(n, 1)
        S = np.where((ax == 0)[:, None], P[..., 1], P[..., 0])
        T = np.where((ax == 2)[:, None], P[..., 1], P[..., 2])
        if cls in ('stone', 'wood'):
            T = T - T.min(); Tm = max(T.max(), 1e-3)
    if cls in ('stone', 'wood'):
        if hi:
            key = 'edge'
        if cls == 'wood':
            key = tx.wood_variant(key, RNG)
        v0, v1, hgt, ulen, fit = tx.STRIP[cls][key]
        t = T / max(Tm if fit else max(hgt, Tm), 1e-6)
        off = RNG.random() if fit else 0.
        return np.stack([S / ulen + off, v0 + (v1 - v0) * np.clip(t, 0, 1)], -1)
    if cls in ('glass', 'window'):
        Tm = Tm or max(float(T.max()), 1e-3)
        return np.stack([S / max(float(np.ptp(S)), 1e-3), T / Tm], -1)
    k = tx.TILE[cls]
    return np.stack([S / k, T / k], -1)


class Part:
    """一组三角形：[材质, P(T,3,3), N(T,3,3), UV(T,3,2), R, G, B(T,3)]。R<0 表示交给环境光遮蔽去算。"""

    def __init__(s):
        s.b = []

    def emit(s, mat, P, N, UV=None, g=0., b=0., r=-1.):
        P = np.asarray(P, float)
        if not len(P):
            return s
        cr = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])
        ok = np.linalg.norm(cr, axis=1) > 2e-8
        N = np.asarray(N, float)
        if N.ndim == 2:
            N = np.repeat(N[:, None], 3, 1)
        if UV is None:
            UV = uv_auto(mat, P, N)
        f = lambda v: np.broadcast_to(np.asarray(v, float), P.shape[:2])[ok].copy()
        s.b.append([mat.rstrip('!'), P[ok], N[ok], np.asarray(UV, float)[ok], f(r), f(g), f(b)])
        return s

    def quads(s, mat, Q, N=None, ST=None, **k):
        """Q (n,4,3) 逆时针。N 缺省为平面法线。ST (n,4,2) 是米制坐标，不给就按各面的边长算。"""
        Q = np.asarray(Q, float).reshape(-1, 4, 3)
        if N is None:
            n = norm(np.cross(Q[:, 2] - Q[:, 0], Q[:, 3] - Q[:, 1])); N = np.repeat(n[:, None], 4, 1)
        i, j = [0, 1, 2], [0, 2, 3]
        P = np.concatenate([Q[:, i], Q[:, j]]); NN = np.concatenate([N[:, i], N[:, j]])
        UV = None
        if mat.split('.')[0] not in ('paint', 'lamp', 'play'):
            if ST is None:
                a = np.linalg.norm(Q[:, 1] - Q[:, 0], axis=1); b = np.linalg.norm(Q[:, 3] - Q[:, 0], axis=1); z = 0 * a
                ST = np.stack([np.stack([z, z], 1), np.stack([a, z], 1), np.stack([a, b], 1), np.stack([z, b], 1)], 1)
            ST = np.concatenate([ST[:, i], ST[:, j]])
            UV = uv_auto(mat, P, NN, ST[..., 0], ST[..., 1], float(max(np.ptp(ST[..., 1]), 1e-4)))
        return s.emit(mat, P, NN, UV, **k)

    def rect(s, mat, Q, uv=(0, 0, 1, 1), N=None, **k):
        """贴图集里一张图的四边形：Q 左下、右下、右上、左上。"""
        Q = np.asarray(Q, float); n = norm(np.cross(Q[1] - Q[0], Q[3] - Q[0])) if N is None else A(N, float)
        u0, v0, u1, v1 = tx.atlas(mat, uv)
        U = A([[u0, v0], [u1, v0], [u1, v1], [u0, v1]])
        return s.emit(mat, Q[[[0, 1, 2], [0, 2, 3]]], np.broadcast_to(n, (2, 3, 3)), U[[[0, 1, 2], [0, 2, 3]]], **k)

    # ------------------------------------------------ 组合与变换
    def tf(s, M=None, t=(0, 0, 0), k=1.):
        """返回变换后的副本：先缩放，再乘 3×3 矩阵，再平移。"""
        o = Part(); M = np.eye(3) if M is None else np.asarray(M, float)
        K = M @ np.diag(np.broadcast_to(np.asarray(k, float), 3)); inv = np.linalg.inv(K).T; flip = np.linalg.det(K) < 0
        for m, P, N, UV, r, g, b in s.b:
            e = [m, P @ K.T + A(t, float), norm(N @ inv.T), UV, r, g, b]
            if flip:
                e = [m] + [x[:, ::-1] for x in e[1:]]
            o.b.append(e)
        return o

    def at(s, x=0, y=0, z=0, yaw=None, k=1.):
        return s.tf(None if yaw is None else yaw_m(yaw), (x, y, z), k)

    def add(s, *ps):
        for p in ps:
            s.b += [list(e) for e in p.b]
        return s

    def tris(s):
        return sum(len(e[1]) for e in s.b)

    def bounds(s):
        P = np.concatenate([e[1].reshape(-1, 3) for e in s.b]); return P.min(0), P.max(0)

    def rnd(s, v=None):
        v = float(RNG.random()) if v is None else v
        for e in s.b:
            e[6] = np.full_like(e[6], v)
        return s

    # ------------------------------------------------ 盒子
    def box(s, c, size, mat, bev=.02, R=None, skip='', mid=False, top=None, yaw=None, **k):
        """c 是底面中心（mid=True 时是体心）。skip：b 底 t 顶 l -X r +X f -Y k +Y。top 另给顶面材质。"""
        h = A(size, float) / 2; bv = min(bev, h.min() * .7)
        O = A(c, float) + (0 if mid else A([0, 0, h[2]]))
        if yaw is not None:
            R = yaw_m(yaw)
        M = np.eye(3) if R is None else R
        if R is not None and not mid:
            O = A(c, float) + M @ A([0, 0, h[2]])
        cls = mat.split('.')[0]
        for f, (n, u, v) in _FACES.items():
            if f in skip:
                continue
            hn, hu, hv = abs(n @ h), abs(u @ h), abs(v @ h)
            u0, u1, v0_, v1_ = (0. if _side(w) in skip else bv for w in (-u, u, -v, v))       # 挨着省掉的面：不留倒角，直接到边
            q = A([n * hn - u * (hu - u0) - v * (hv - v0_), n * hn + u * (hu - u1) - v * (hv - v0_),
                   n * hn + u * (hu - u1) + v * (hv - v1_), n * hn - u * (hu - u0) + v * (hv - v1_)])
            ST = None; m = (top if top and f == 't' else mat)
            if cls == 'wood':
                a, b = 2 * hu - u0 - u1, 2 * hv - v0_ - v1_
                if max(a, b) < 3.2 * min(a, b) and min(a, b) < .3 and max(a, b) < .35 and max(2 * h) > .5:
                    m = 'wood.end'
                ST = A([[[0, 0], [a, 0], [a, b], [0, b]]]) if a >= b else A([[[0, 0], [0, a], [b, a], [b, 0]]])
            if cls == 'paint' and m == mat:   # 整个盒子共用一条上浅下深的渐变
                P = q @ M.T + O; t = (P[:, 2] - (O[2] - _ext(M, h))) / (2 * _ext(M, h))
                uu, v0, v1 = tx.swatch(m.split('.')[1].rstrip('!'), m.endswith('!'))
                U = np.stack([np.full(4, uu), v0 + (v1 - v0) * np.clip(t, 0, 1)], 1)
                i = [[0, 1, 2], [0, 2, 3]]
                s.emit(m, P[i], np.broadcast_to(M @ n, (2, 3, 3)), U[i], **k)
            else:
                s.quads(m, [q @ M.T + O], ST=ST, **k)
        if bv > 1e-4:
            lm = mat if mat.endswith('!') else mat + '!' if '.' in mat else mat
            E = []
            for a, b in _EDGES:
                if a in skip or b in skip:
                    continue
                n1, n2 = _FACES[a][0], _FACES[b][0]; e = np.cross(n1, n2)
                h1, h2 = abs(n1 @ h), abs(n2 @ h); e0, e1 = (abs(e @ h) - (0. if _side(w) in skip else bv) for w in (-e, e))
                p, q = n1 * h1 + n2 * (h2 - bv), n2 * h2 + n1 * (h1 - bv)
                E.append(A([p - e * e0, q - e * e0, q + e * e1, p + e * e1]))
            if E:
                Q = np.stack(E) @ M.T + O
                s.quads(lm, Q, **k)
            C = []
            for sx, a in ((-1, 'l'), (1, 'r')):
                for sy, b in ((-1, 'f'), (1, 'k')):
                    for sz, d in ((-1, 'b'), (1, 't')):
                        if a in skip or b in skip or d in skip:
                            continue
                        g = A([sx, sy, sz], float); i = h - bv
                        t = [g * A([h[0], i[1], i[2]]), g * A([i[0], h[1], i[2]]), g * A([i[0], i[1], h[2]])]
                        C.append(t if sx * sy * sz > 0 else t[::-1])
            if C:
                P = A(C) @ M.T + O
                s.emit(lm, P, norm(np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])), **k)
        return s

    def bar(s, a, b, w, mat, h=None, bev=.008, up=(0, 0, 1), **k):
        """从 a 到 b 的方料，w 宽 h 高。"""
        a, b = A(a, float), A(b, float); d = b - a; L = np.linalg.norm(d); x = d / L
        y = np.cross(A(up, float), x)
        y = norm(y) if np.linalg.norm(y) > 1e-4 else A([0, 1., 0]); z = np.cross(x, y)
        return s.box((a + b) / 2, (L, w, h or w), mat, bev, R=np.stack([x, y, z], 1), mid=True, **k)

    # ------------------------------------------------ 网格曲面
    def grid(s, G, mat, cu=False, cv=False, ang=40, flip=False, ST=None, **k):
        """G (nu,nv,3)。法线朝 dP/du × dP/dv。相邻面夹角小于 ang 度的平滑。"""
        G = np.asarray(G, float)
        if cu: G = np.concatenate([G, G[:1]], 0)
        if cv: G = np.concatenate([G, G[:, :1]], 1)
        p00, p10, p11, p01 = G[:-1, :-1], G[1:, :-1], G[1:, 1:], G[:-1, 1:]
        W = np.cross(p11 - p00, p01 - p10); F = norm(W); W = W / 2
        nu, nv = F.shape[:2]; Wp = np.zeros((nu + 2, nv + 2, 3)); Fp = np.zeros_like(Wp)
        Wp[1:-1, 1:-1] = W; Fp[1:-1, 1:-1] = F
        for X in (Wp, Fp):
            if cu: X[0, :], X[-1, :] = X[-2, :], X[1, :]
            if cv: X[:, 0], X[:, -1] = X[:, -2], X[:, 1]
        co = math.cos(rad(ang)); NN = []
        for a, b in ((0, 0), (1, 0), (1, 1), (0, 1)):
            t = W.copy()
            for di, dj in ((2 * a - 1, 0), (0, 2 * b - 1), (2 * a - 1, 2 * b - 1)):
                i = slice(1 + di, nu + 1 + di); j = slice(1 + dj, nv + 1 + dj)
                m = (np.einsum('ijk,ijk->ij', Fp[i, j], F) > co)[..., None]
                t += Wp[i, j] * m
            NN.append(norm(t))
        Q = np.stack([p00, p10, p11, p01], 2).reshape(-1, 4, 3); N = np.stack(NN, 2).reshape(-1, 4, 3)
        if ST is None:
            su = np.r_[0, np.cumsum(np.linalg.norm(np.diff(G, axis=0), axis=2).max(1))]
            sv = np.r_[0, np.cumsum(np.linalg.norm(np.diff(G, axis=1), axis=2).max(0))]
            S, T = np.meshgrid(su, sv, indexing='ij'); ST = np.stack([S, T], -1)
        st = np.stack([ST[:-1, :-1], ST[1:, :-1], ST[1:, 1:], ST[:-1, 1:]], 2).reshape(-1, 4, 2)
        for q in ('g', 'b', 'r'):
            if q in k and np.ndim(k[q]) == 2:
                X = np.asarray(k[q]); X = np.stack([X[:-1, :-1], X[1:, :-1], X[1:, 1:], X[:-1, 1:]], 2).reshape(-1, 4)
                k[q] = np.concatenate([X[:, [0, 1, 2]], X[:, [0, 2, 3]]])
        if flip:
            o = [0, 3, 2, 1]; Q, N, st = Q[:, o], -N[:, o], st[:, o]
            for q in ('g', 'b', 'r'):
                if q in k and np.ndim(k[q]) == 2: k[q] = k[q][:, [0, 2, 1]]
        return s.quads(mat, Q, N, st, **k)

    def fan(s, ring, mat, flip=False, **k):
        """平的或近似平的多边形盖子（凸），逆时针朝上。"""
        R = np.asarray(ring, float); c = R.mean(0); n = len(R)
        P = np.stack([np.broadcast_to(c, (n, 3)), R, np.roll(R, -1, 0)], 1)
        if flip: P = P[:, ::-1]
        N = norm(np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]).sum(0))
        return s.emit(mat, P, np.broadcast_to(N, (n, 3)), **k)

    def lathe(s, prof, mat, seg=16, c=(0, 0, 0), ang=35, a0=0., a1=TAU, bot=False, top=False, R=None, **k):
        """绕 Z 旋转。prof 从下到上 (半径, 高)。"""
        full = abs(a1 - a0 - TAU) < 1e-6
        t = np.linspace(a0, a1, seg + 1)[:-1] if full else np.linspace(a0, a1, seg + 1)
        p = A(prof, float); M = np.eye(3) if R is None else R
        G = np.stack([np.outer(np.cos(t), p[:, 0]), np.outer(np.sin(t), p[:, 0]), np.broadcast_to(p[:, 1], (len(t), len(p)))], -1) @ M.T + A(c, float)
        s.grid(G, mat, cu=full, ang=ang, **k)
        if bot: s.fan(G[:, 0], mat, flip=True, **k)
        if top: s.fan(G[:, -1], mat, **k)
        return s

    def cyl(s, c, r, h, mat, seg=12, r2=None, bev=.01, cap='tb', R=None, **k):
        r2 = r if r2 is None else r2; b = min(bev, min(r, r2) * .4, h * .3)
        p = [(r, 0), (r2, h)] if b <= 0 else ([(r - b, 0), (r, b)] if 'b' in cap else [(r, 0)]) + ([(r2, h - b), (r2 - b, h)] if 't' in cap else [(r2, h)])
        return s.lathe(p, mat, seg, c, bot='b' in cap, top='t' in cap, R=R, **k)

    def ball(s, c, r, mat, seg=10, rings=6, k3=(1, 1, 1), z0=-1., **k):
        a = np.linspace(math.asin(max(z0, -1)), PI / 2, rings + 1)
        p = A([(max(math.cos(t), 1e-5) * r, math.sin(t) * r) for t in a])
        return s.add(Part().lathe(p, mat, seg, ang=80, **k).tf(np.diag(A(k3, float)), c))

    def tube(s, pts, r, mat, seg=6, closed=False, caps=True, ang=70, twist=0., **k):
        P = np.asarray(pts, float); n = len(P)
        d = np.roll(P, -1, 0) - np.roll(P, 1, 0) if closed else np.gradient(P, axis=0)
        T = norm(d); X = np.zeros_like(P)
        ref = A([0, 0, 1.]) if abs(T[0, 2]) < .9 else A([1., 0, 0])
        X[0] = norm(np.cross(np.cross(T[0], ref), T[0]))
        for i in range(1, n):
            v = X[i - 1] - T[i] * (X[i - 1] @ T[i]); X[i] = norm(v)
        Y = np.cross(T, X); t = np.arange(seg) / seg * TAU + twist
        rr = np.broadcast_to(np.asarray(r, float), n)[None, :, None]
        G = P[None] + rr * (np.cos(t)[:, None, None] * X[None] + np.sin(t)[:, None, None] * Y[None])
        s.grid(G, mat, cu=True, cv=closed, ang=ang, **k)
        if caps and not closed:
            s.fan(G[:, 0], mat, flip=True, **k); s.fan(G[:, -1], mat, **k)
        return s

    def sweep(s, pts, prof, mat, closed=False, caps=True, ang=30, mats=None, up=(0, 0, 1), **k):
        """prof 是 (向右, 向上) 的截面，看着前进方向逆时针；拐角斜接。mats 可给每条边单独的材质。"""
        P = np.asarray(pts, float); n = len(P); U = A(up, float)
        d = norm(np.roll(P, -1, 0) - P)
        if not closed: d[-1] = d[-2]
        dp = np.roll(d, 1, 0)
        if not closed: dp[0] = d[0]
        fl = lambda v: norm(v - np.outer(v @ U, U))
        r0, r1 = norm(np.cross(fl(dp), U)), norm(np.cross(fl(d), U))
        m = norm(r0 + r1); m = m / np.maximum(np.einsum('ij,ij->i', m, r1), .35)[:, None]
        q = A(prof, float); m_ = len(q)
        G = P[:, None] + q[None, :, 0, None] * m[:, None] + q[None, :, 1, None] * U
        if mats is None:
            s.grid(G, mat, cu=closed, cv=True, ang=ang, **k)
        else:
            Gc = np.concatenate([G, G[:, :1]], 1)
            for j in range(m_):
                if mats[j]: s.grid(Gc[:, j:j + 2], mats[j], cu=closed, ang=ang, **k)
        if caps and not closed:
            s.poly(G[0], mat, **k); s.poly(G[-1], mat, flip=True, **k)
        return s

    def poly(s, ring, mat, flip=False, holes=(), **k):
        """任意平面多边形（可凹、可带洞）。"""
        rings = [np.asarray(ring, float)] + [np.asarray(h, float) for h in holes]
        V = np.concatenate(rings)
        n = np.zeros(3); R = rings[0]
        n = norm(np.cross(R - R[0], np.roll(R, -1, 0) - R[0]).sum(0))
        tri = geometry.tessellate_polygon([[tuple(p) for p in r] for r in rings])
        if not tri: return s
        P = V[np.asarray(tri)]
        fn = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]); bad = fn @ n < 0
        P[bad] = P[bad][:, ::-1]
        if flip: P = P[:, ::-1]; n = -n
        x = norm(np.cross(A([0, 0, 1.]), n)) if abs(n[2]) < .95 else A([1., 0, 0]); y = np.cross(n, x)
        if mat.split('.')[0] in ('paint', 'lamp', 'play'):
            return s.emit(mat, P, np.broadcast_to(n, P.shape), **k)
        S, T = P @ x, P @ y
        if mat.split('.')[0] in ('stone', 'wood'): T = T - T.min()
        return s.emit(mat, P, np.broadcast_to(n, P.shape), uv_auto(mat, P, np.broadcast_to(n, P.shape), S, T, float(max(np.ptp(T), 1e-4))), **k)

    def prism(s, xy, h, mat, bev=0., side=None, M=None, t=(0, 0, 0), bot=True, top=True, ang=25, holes=(), **k):
        """多边形（逆时针）沿 +Z 拉出 h。M、t 再摆位。side 另给侧面材质。"""
        p = A(xy, float); q = Part(); side = side or mat
        ins = inset(p, bev) if bev else p
        z = lambda P, v: np.c_[P, np.full(len(P), v)]
        L = [z(p, 0)] if not (bev and bot) else [z(ins, 0), z(p, bev)]
        L += [z(p, h)] if not (bev and top) else [z(p, h - bev), z(ins, h)]
        G = np.stack(L, 1)
        if bev and '.' in side:
            for j in range(G.shape[1] - 1):
                lm = side if (len(L[0]) and abs(L[j + 1][0, 2] - L[j][0, 2]) > bev * 1.01) else side.rstrip('!') + '!'
                q.grid(G[:, j:j + 2], lm, cu=True, ang=ang, **k)
        else:
            q.grid(G, side, cu=True, ang=ang, **k)
        for hh in holes:
            H = A(hh, float); q.grid(np.stack([z(H, 0), z(H, h)], 1), side, cu=True, ang=ang, flip=True, **k)
        if top: q.poly(z(ins, h), mat, holes=[z(A(hh, float), h) for hh in holes], **k)
        if bot: q.poly(z(ins if bev else p, 0), mat, flip=True, holes=[z(A(hh, float), 0) for hh in holes], **k)
        return s.add(q.tf(M, t))

    def loft(s, rings, mat, caps=(True, True), ang=45, closed=True, **k):
        """rings (n,m,3)：每圈逆时针（顺着 +方向看），沿 n 方向蒙皮，外侧为正。"""
        G = np.asarray(rings, float).transpose(1, 0, 2)
        s.grid(G, mat, cu=closed, ang=ang, **k)
        if caps[0]: s.poly(G[:, 0], mat, flip=True, **k)
        if caps[1]: s.poly(G[:, -1], mat, **k)
        return s

    def rock(s, c, r, mat, seed=0, k3=(1, 1, .7), sub=1, ang=28, rough=.22, sink=.3):
        g = np.random.default_rng(seed + 7919); Vt, F = icosphere(sub)
        d = norm(g.normal(size=(9, 3))); cut = g.uniform(.72, .97, 9)
        V = Vt * (1 + rough * (g.random(len(Vt)) - .5))[:, None]
        for n, q in zip(d, cut):          # 用平面削出石头的大面
            e = V @ n - q; V = np.where((e > 0)[:, None], V - np.outer(np.maximum(e, 0), n), V)
        V = V @ rz(g.uniform(0, TAU)).T * A(k3, float) * r
        z = V[:, 2]; V[:, 2] = np.maximum(z, -sink * r)
        return s.tri(V + A(c, float), F, mat, ang)

    def tri(s, V, F, mat, ang=30, **k):
        """带索引的三角网格，按夹角平滑。"""
        V = np.asarray(V, float); F = np.asarray(F, int)
        W = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); n = norm(W)
        o = np.argsort(F.ravel(), kind='stable'); fc = o // 3; cnt = np.bincount(F.ravel(), minlength=len(V)); st = np.r_[0, np.cumsum(cnt)]
        v = F.ravel(); k_ = cnt[v]; ci = np.repeat(np.arange(len(v)), k_); off = np.arange(k_.sum()) - np.repeat(np.r_[0, np.cumsum(k_)[:-1]], k_); other = fc[st[v][ci] + off]
        m = np.einsum('ij,ij->i', n[other], n[ci // 3]) > math.cos(rad(ang)); N = np.zeros((len(v), 3))
        for j in range(3): N[:, j] = np.bincount(ci, weights=W[other, j] * m, minlength=len(v))
        N = N.reshape(-1, 3, 3)
        return s.emit(mat, V[F], norm(N), **k)

    # ------------------------------------------------ 叶片
    def card(s, mat, p, w, h, yaw=0., lean=0., sway=.6, nup=1., bend=0., rows=1, r=(.72, 1.), cross=1, b=0.):
        """立着的叶片：p 是根部中点。法线混向上方，两段受光和草地一致。"""
        u0, v0, u1, v1 = tx.atlas(mat, (0, 0, 1, 1)); p = A(p, float)
        for c in range(cross):
            a = yaw + c * PI / cross; x = A([math.cos(a), math.sin(a), 0.]); f = A([-math.sin(a), math.cos(a), 0.])
            t = np.linspace(0, 1, rows + 1); up = A([0, 0, 1.])
            C = p + np.outer(t * h * math.cos(lean), up) + np.outer(t * h * math.sin(lean) + bend * t * t * h, f)
            G = np.stack([C - x * w / 2, C + x * w / 2], 1)
            Q = np.stack([G[:-1, 0], G[:-1, 1], G[1:, 1], G[1:, 0]], 1)
            U = np.stack([np.stack([np.full(rows, u0), v0 + (v1 - v0) * t[:-1]], 1), np.stack([np.full(rows, u1), v0 + (v1 - v0) * t[:-1]], 1),
                          np.stack([np.full(rows, u1), v0 + (v1 - v0) * t[1:]], 1), np.stack([np.full(rows, u0), v0 + (v1 - v0) * t[1:]], 1)], 1)
            T = np.stack([t[:-1], t[:-1], t[1:], t[1:]], 1)
            n = norm(up * nup + f * (1 - nup)); i = [0, 1, 2, 0, 2, 3]
            s.emit(mat, Q[:, i].reshape(-1, 3, 3), np.broadcast_to(n, (rows * 2, 3, 3)), U[:, i].reshape(-1, 3, 2),
                   g=(sway * T ** 1.5)[:, i].reshape(-1, 3), r=(r[0] + (r[1] - r[0]) * T)[:, i].reshape(-1, 3), b=b)
        return s

    def scatter(s, part, pos, yaw=None, k=None):
        """同一个小件撒很多份（只绕 Z 转）。pos (n,3)，yaw 弧度。"""
        pos = np.asarray(pos, float).reshape(-1, 3); n = len(pos)
        if not n: return s
        yaw = np.zeros(n) if yaw is None else np.asarray(yaw, float); k = np.ones(n) if k is None else np.broadcast_to(np.asarray(k, float), n)
        c, z = np.cos(yaw), np.sin(yaw)
        M = np.zeros((n, 3, 3)); M[:, 0, 0] = c; M[:, 0, 1] = -z; M[:, 1, 0] = z; M[:, 1, 1] = c; M[:, 2, 2] = 1
        for m, P, N, UV, r, g, b in part.b:
            Pn = np.einsum('nij,tcj->ntci', M, P) * k[:, None, None, None] + pos[:, None, None]
            Nn = np.einsum('nij,tcj->ntci', M, N)
            rep = lambda x: np.broadcast_to(x, (n,) + x.shape).reshape((-1,) + x.shape[1:]).copy()
            s.b.append([m, Pn.reshape(-1, 3, 3), Nn.reshape(-1, 3, 3), rep(UV), rep(r), rep(g), rep(b)])
        return s


_FACES = {'r': (A([1., 0, 0]), A([0, 1., 0]), A([0, 0, 1.])), 'l': (A([-1., 0, 0]), A([0, -1., 0]), A([0, 0, 1.])),
          'k': (A([0, 1., 0]), A([-1., 0, 0]), A([0, 0, 1.])), 'f': (A([0, -1., 0]), A([1., 0, 0]), A([0, 0, 1.])),
          't': (A([0, 0, 1.]), A([1., 0, 0]), A([0, 1., 0])), 'b': (A([0, 0, -1.]), A([1., 0, 0]), A([0, -1., 0]))}
_EDGES = [(a, b) for a in 'rl' for b in 'kftb'] + [(a, b) for a in 'kf' for b in 'tb']


def _side(w):
    """单位方向 → 盒子那一面的名字。"""
    return 'lfbrkt'[int(np.abs(w).argmax()) + (3 if w.sum() > 0 else 0)]


def _ext(M, h):
    return float(np.abs(M[2]) @ h)


def inset(p, d):
    """逆时针多边形整体内缩 d（斜接）。"""
    p = A(p, float); e = norm(np.roll(p, -1, 0) - p); ep = np.roll(e, 1, 0)
    n, m = np.stack([-e[:, 1], e[:, 0]], 1), np.stack([-ep[:, 1], ep[:, 0]], 1)
    v = norm(n + m); return p + v * (d / np.maximum(np.einsum('ij,ij->i', v, n), .4))[:, None]


def rrect(w, h, r, n=4, c=(0, 0)):
    """圆角矩形，逆时针。"""
    r = min(r, w / 2 - 1e-4, h / 2 - 1e-4); out = []
    for i, (sx, sy) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1))):
        for t in np.linspace(0, PI / 2, n + 1):
            a = i * PI / 2 + t; out.append((sx * (w / 2 - r) + r * math.cos(a) + c[0], sy * (h / 2 - r) + r * math.sin(a) + c[1]))
    return A(out)


def arc(r, a0, a1, n, c=(0, 0), z=None):
    t = np.linspace(a0, a1, n + 1); p = np.stack([c[0] + r * np.cos(t), c[1] + r * np.sin(t)], 1)
    return p if z is None else np.c_[p, np.full(n + 1, z)]


def arch(w, h, n=8):
    """拱门轮廓（底边在 0，总高 h，半圆顶），逆时针。"""
    r = w / 2; t = np.linspace(0, PI, n + 1)
    return A([(-r, 0), (r, 0)] + [(r * math.cos(a), h - r + r * math.sin(a)) for a in t])


_ico = {}


def icosphere(sub):
    if sub in _ico: return _ico[sub]
    g = (1 + 5 ** .5) / 2
    V = [(-1, g, 0), (1, g, 0), (-1, -g, 0), (1, -g, 0), (0, -1, g), (0, 1, g), (0, -1, -g), (0, 1, -g), (g, 0, -1), (g, 0, 1), (-g, 0, -1), (-g, 0, 1)]
    F = [(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6), (7, 1, 8), (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5), (2, 4, 11), (6, 2, 10), (8, 6, 7), (9, 8, 1)]
    V = [tuple(norm(v)) for v in V]
    for _ in range(sub):
        mid = {}; F2 = []
        def m(a, b):
            k = (min(a, b), max(a, b))
            if k not in mid:
                mid[k] = len(V); V.append(tuple(norm(A(V[a]) + A(V[b]))))
            return mid[k]
        for a, b, c in F:
            x, y, z = m(a, b), m(b, c), m(c, a); F2 += [(a, x, z), (b, y, x), (c, z, y), (x, y, z)]
        F = F2
    _ico[sub] = A(V), A(F); return _ico[sub]


# ---------------------------------------------------------------- 等值线和带约束的三角剖分
def contours(F, xs, ys, level=0.):
    """F[iy,ix] 的等值线，返回折线列表 [(pts, closed)]，F<level 在左手边。"""
    F = np.where(F == level, level + 1e-9, F) - level; ny, nx = F.shape; s = F < 0
    H = np.where(s[:, :-1] != s[:, 1:]); Vv = np.where(s[:-1] != s[1:])
    pt = {}
    for j, i in zip(*H):
        a, b = F[j, i], F[j, i + 1]; pt[(0, j, i)] = (xs[i] + (xs[i + 1] - xs[i]) * a / (a - b), ys[j])
    for j, i in zip(*Vv):
        a, b = F[j, i], F[j + 1, i]; pt[(1, j, i)] = (xs[i], ys[j] + (ys[j + 1] - ys[j]) * a / (a - b))
    code = s[:-1, :-1] * 1 + s[:-1, 1:] * 2 + s[1:, 1:] * 4 + s[1:, :-1] * 8
    nxt = {}
    B, R, T, L = (lambda j, i: (0, j, i)), (lambda j, i: (1, j, i + 1)), (lambda j, i: (0, j + 1, i)), (lambda j, i: (1, j, i))
    seg = {1: [(L, B)], 2: [(B, R)], 3: [(L, R)], 4: [(R, T)], 5: [(L, B), (R, T)], 6: [(B, T)], 7: [(L, T)], 8: [(T, L)], 9: [(T, B)], 10: [(B, R), (T, L)], 11: [(T, R)], 12: [(R, L)], 13: [(R, B)], 14: [(B, L)]}
    for j, i in zip(*np.where((code > 0) & (code < 15))):
        for a, b in seg[int(code[j, i])]:
            nxt[b(j, i)] = a(j, i)
    out = []; has = set(nxt.values()); left = set(nxt)
    starts = [k for k in nxt if k not in has] + list(nxt)
    for k in starts:
        if k not in left: continue
        line = [k]; left.discard(k); c = nxt[k]
        while c in left:
            line.append(c); left.discard(c); c = nxt[c]
        closed = c == line[0]
        if not closed: line.append(c)
        out.append((A([pt[q] for q in line]), closed))
    return out


def simplify(P, tol, closed=False):
    if closed:
        k = int(np.argmax(np.linalg.norm(P - P[0], axis=1)))
        return np.vstack([simplify(P[:k + 1], tol)[:-1], simplify(np.vstack([P[k:], P[:1]]), tol)[:-1]])
    keep = np.zeros(len(P), bool); keep[[0, -1]] = True; st = [(0, len(P) - 1)]
    while st:
        a, b = st.pop()
        if b - a < 2: continue
        d = P[b] - P[a]; L = np.hypot(*d); q = P[a + 1:b] - P[a]
        e = np.abs(q[:, 0] * d[1] - q[:, 1] * d[0]) / L if L > 1e-9 else np.hypot(*q.T)
        k = int(np.argmax(e))
        if e[k] > tol: keep[a + 1 + k] = True; st += [(a, a + 1 + k), (a + 1 + k, b)]
    return P[keep]


def resample(P, step, closed=False):
    """太长的边再分段，保留原有顶点。"""
    Q = np.vstack([P, P[:1]]) if closed else P; out = []
    for a, b in zip(Q[:-1], Q[1:]):
        n = max(1, int(math.ceil(np.linalg.norm(b - a) / step - .15)))
        out += [a + (b - a) * i / n for i in range(n)]
    return A(out if closed else out + [Q[-1]])


def cdt(lines, points):
    """lines: [(pts, closed)]，points: 内部加密点。返回 (V, 三角形索引)。"""
    V, E = [], []
    for P, closed in lines:
        k = len(V); n = len(P); V += [tuple(p) for p in P]
        E += [(k + i, k + i + 1) for i in range(n - 1)] + ([(k + n - 1, k)] if closed else [])
    V += [tuple(p) for p in points]
    r = geometry.delaunay_2d_cdt(V, E, [], 0, 1e-4, False)
    F = A([f if len(f) == 3 else f[:3] for f in r[2]]); X = A([tuple(p) for p in r[0]])
    a = X[F]; ar = (a[:, 1, 0] - a[:, 0, 0]) * (a[:, 2, 1] - a[:, 0, 1]) - (a[:, 1, 1] - a[:, 0, 1]) * (a[:, 2, 0] - a[:, 0, 0])
    F[ar < 0] = F[ar < 0][:, ::-1]
    return X, F[np.abs(ar) > 1e-7]


def boundary(F, inside):
    """两类三角形的分界边串成折线（inside 在左手边），返回顶点索引列表 [(idx, closed)]。"""
    e = np.concatenate([F[inside][:, [0, 1]], F[inside][:, [1, 2]], F[inside][:, [2, 0]]])
    o = np.concatenate([F[~inside][:, [1, 0]], F[~inside][:, [2, 1]], F[~inside][:, [0, 2]]])
    n = int(F.max()) + 1; key = e[:, 0] * n + e[:, 1]
    e = e[np.isin(key, o[:, 0] * n + o[:, 1])]
    nxt = {}
    for a, b in e: nxt.setdefault(int(a), []).append(int(b))
    ends = set(nxt) - set(int(b) for b in e[:, 1]); out = []
    for s in list(ends) + list(nxt):
        while nxt.get(s):
            L = [s]; c = nxt[s].pop()
            while c != s:
                L.append(c)
                if not nxt.get(c): break
                c = nxt[c].pop()
            out.append((L, c == s))
    return out
