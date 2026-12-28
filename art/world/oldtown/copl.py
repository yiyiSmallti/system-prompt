"""找共面重叠：同一处有两张朝向相同、贴在一起的面，游戏里会闪。"""
import multiprocessing as mp
import numpy as np
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

_G = {}


def _work(r):
    P, N, bvh, eps = _G['P'], _G['N'], _G['bvh'], _G['eps']; out = []
    for i in range(*r):
        n = N[i]; T_ = P[i]; c = T_.mean(0); hits = 0; other = -1; opp = 0
        for q in (c, c * .4 + T_[0] * .6, c * .4 + T_[1] * .6, c * .4 + T_[2] * .6):
            for _, nn, j, d in bvh.find_nearest_range(Vector(q), eps):
                if j == i: continue
                k = nn.x * n[0] + nn.y * n[1] + nn.z * n[2]
                if k > .9995: hits += 1; other = j; break
                if k < -.9995: opp += 1
        if hits or opp >= 3: out.append((i, hits, other, opp))
    return out


def find(V, F, eps=.0008, amin=2e-4, workers=4):
    """返回 [(面, 命中点数, 对方, 反向命中数)]。"""
    P = V[F]; N = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]); L = np.linalg.norm(N, axis=1); ok = L > amin; idx = np.nonzero(ok)[0]; P, N = P[ok], N[ok] / L[ok][:, None]
    _G.update(P=P, N=N, eps=eps, bvh=BVHTree.FromPolygons(V.tolist(), F[ok].tolist(), all_triangles=True)); n = len(P); st = 5000
    with mp.get_context('fork').Pool(workers) as p: r = p.map(_work, [(k, min(n, k + st)) for k in range(0, n, st)], chunksize=1)
    return [(int(idx[i]), h, int(idx[j]) if j >= 0 else -1, o) for q in r for i, h, j, o in q], L


def _near(s):
    G = _G; Q, own, N, bvh, eps = (G[k] for k in ('Q', 'own', 'N', 'bvh', 'eps')); out = []
    for i in range(s, min(s + 4000, len(own))):
        n = N[own[i]]
        for _, m, j, _ in bvh.find_nearest_range(Vector(Q[i]), eps):
            if j != own[i] and m.x * n[0] + m.y * n[1] + m.z * n[2] > .9995: out.append((i, j)); break
    return out


def shown(O, M, texdir, eps=.0006, workers=4):
    """在成品网格上按面积撒点，量同向贴在一起的面积。返回 (全部, 其中两片颜色看得出差别、会闪的, 最大的几处)，单位平方米。"""
    from PIL import Image
    L = list(O.values()); k = np.cumsum([0] + [len(d['V']) for d in L]); V = np.vstack([d['V'] for d in L]).astype(float); F = np.vstack([d['F'] + i for d, i in zip(L, k)]); UV = np.concatenate([d['UV'] for d in L]).astype(float); AO = np.concatenate([d['C'][..., 0] for d in L]).astype(float); mt = np.concatenate([np.array(d['mats'])[d['MI']] for d in L])
    P = V[F]; N = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]); A = np.linalg.norm(N, axis=1) / 2; N /= np.maximum(2 * A, 1e-12)[:, None]; big = np.nonzero(A > .0008)[0]; c = np.clip((A[big] / .02).astype(int), 2, 24); own = np.repeat(big, c); w = np.repeat(A[big] / c, c); Q = np.einsum('ij,ijk->ik', np.random.default_rng(3).dirichlet((1., 1., 1.), len(own)) * .94 + .02, P[own])
    _G.update(Q=Q.tolist(), own=own.tolist(), N=N.tolist(), eps=eps, bvh=BVHTree.FromPolygons(V.tolist(), F.tolist(), all_triangles=True))
    with mp.get_context('fork').Pool(workers) as p: H = np.array([h for r in p.map(_near, range(0, len(own), 4000)) for h in r], int).reshape(-1, 2)
    i, g = H.T; f = own[i]; q = Q[i]; w = w[i] / 2                                             # 两片各算一次，折半

    def colour(ff):
        a, b, d = P[ff][:, 1] - P[ff][:, 0], P[ff][:, 2] - P[ff][:, 0], q - P[ff][:, 0]; s = lambda x, y: np.einsum('ij,ij->i', x, y); aa, ab, bb, da, db = s(a, a), s(a, b), s(b, b), s(d, a), s(d, b); de = np.maximum(aa * bb - ab * ab, 1e-18); u, v = (bb * da - ab * db) / de, (aa * db - ab * da) / de; B = np.stack([1 - u - v, u, v], 1); t = np.einsum('ij,ijk->ik', B, UV[ff]); out = np.ones((len(ff), 4))
        for m in np.unique(mt[ff]):
            e = mt[ff] == m; out[e, :3] = [int(M[m]['color'][j:j + 2], 16) / 255 for j in (1, 3, 5)]
            if M[m].get('tex'): T = np.asarray(Image.open(f"{texdir}/{M[m]['tex']}").convert('RGBA'), float) / 255; h, l = T.shape[:2]; out[e] *= T[np.clip(((1 - t[e, 1] % 1) * h).astype(int), 0, h - 1), np.clip((t[e, 0] % 1 * l).astype(int), 0, l - 1)]
        out[:, :3] *= s(B, AO[ff])[:, None]; return out
    a, b = colour(f), colour(g); see = (np.abs(a[:, :3] - b[:, :3]).max(1) > .045) & (a[:, 3] > .5) & (b[:, 3] > .5); S = {}
    for x, y, m, n in zip(w[see], q[see], mt[f[see]], mt[g[see]]): r = S.setdefault((*np.round(y / 2.5).astype(int), *sorted((m, n))), [0., np.round(y, 2).tolist()]); r[0] += x
    return float(w.sum()), float(w[see].sum()), [[round(float(v[0]), 3), v[1], '/'.join(x[5:] for x in k[3:])] for k, v in sorted(S.items(), key=lambda z: -z[1][0])[:6]]
