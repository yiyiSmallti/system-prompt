"""碰撞体装配：地面、墙、栏杆、楼体（连屋顶）、大件合成 C_static；挡路的活动件各给一个 C_<同名>。"""
import numpy as np
from geo import earclip


def building(i, stands=()):
    """一栋楼：四面墙加屋顶，封闭朝外。敞开的铺面里站着店员的，在墙上挖出一个小隔间，前面用薄墙封住。"""
    A, B, C, D = [np.asarray(p, float) for p in i['poly']]; z0, z1, zr = i['h'] - .06, i['h'] + i['H'], i['h'] + i['zr']; ro = i['st']['roof']; w, d = np.linalg.norm(B - A), np.linalg.norm(D - A); ex, ey = (B - A) / w, (D - A) / d; top = z1 + (.02 if ro == 'flat' else 0)
    ns = sorted((float((p[:2] - A) @ ex), float((p[:2] - A) @ ey)) for p in stands if abs(p[2] - i['h']) < .5 and 0 < (p[:2] - A) @ ex < w and 0 < (p[:2] - A) @ ey < d); P, out = [(0., 0.)], []
    for x, y in ns: a, b, e = max(x - .5, .02), min(x + .5, w - .02), y + .5; P += [(a, 0.), (a, e), (b, e), (b, 0.)]; f = max(.05, y - .45); out.append(slab([A + ex * u + ey * v for u, v in ((a, 0), (b, 0), (b, f), (a, f))], z0, i['h'] + 2.6)); q = [A + ex * u + ey * v for u, v in ((a, 0), (b, 0), (b, e), (a, e))]; out.append((np.array([(*p, top) for p in q]), np.array([[0, 1, 2], [0, 2, 3]])))
    P += [(w, 0.), (w, d), (0., d)]; Q = np.array([A + ex * u + ey * v for u, v in P]); n = len(Q); flat = ro not in ('gable', 'gfront'); V = np.vstack([np.column_stack([Q, np.full(n, z0)]), np.column_stack([Q, np.full(n, top)])]); F = [f for k in range(n) for f in ([k, (k + 1) % n, (k + 1) % n + n], [k, (k + 1) % n + n, k + n])] + ([[a + n, b + n, c + n] for a, b, c in earclip(Q)] if flat else []); out.append((V, np.array(F)))
    if not flat: q = [(*p, z1) for p in (A, B, C, D)]; q += [(*(A + D) / 2, zr), (*(B + C) / 2, zr)] if ro == 'gable' else [(*(A + B) / 2, zr), (*(C + D) / 2, zr)]; out.append((np.array(q), np.array([[0, 1, 5], [0, 5, 4], [2, 3, 4], [2, 4, 5], [1, 2, 5], [3, 0, 4]] if ro == 'gable' else [[1, 2, 5], [1, 5, 4], [3, 0, 4], [3, 4, 5], [0, 1, 4], [2, 3, 5]])))
    return out


def slab(q, z0, z1):
    """四边形底的盒子（无底面），q 逆时针。"""
    return np.array([(*p, z) for z in (z0, z1) for p in q]), np.array([f for k in range(4) for f in ([k, (k + 1) % 4, (k + 1) % 4 + 4], [k, (k + 1) % 4 + 4, k + 4])] + [[4, 5, 6], [4, 6, 7]])


def pocket(V, F, stands, r=.45):
    """摊位的盒子里站着摊主：把盒子换成围着他的一圈，中间留空。"""
    if len(V) != 8 or len(F) != 10 or V[4, 2] - V[0, 2] < .8: return [(V, F)]
    o, e1, e2 = V[0, :2], V[1, :2] - V[0, :2], V[3, :2] - V[0, :2]; w, d = np.linalg.norm(e1), np.linalg.norm(e2); e1, e2 = e1 / w, e2 / d
    if abs(e1 @ e2) > .01: return [(V, F)]
    for p in stands:
        x, y = (p[:2] - o) @ e1, (p[:2] - o) @ e2
        if -.2 < x < w + .2 and -.2 < y < d + .2 and V[0, 2] - .3 < p[2] < V[4, 2]:
            a, b, c, e = max(x - r, 0), min(x + r, w), max(y - r, 0), min(y + r, d); R = [(0, 0, w, c), (0, e, w, d), (0, c, a, e), (b, c, w, e)]; k = []
            for x0, y0, x1, y1 in R:
                if x1 - x0 > .03 and y1 - y0 > .03: k += pocket(*slab([o + e1 * u + e2 * v for u, v in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))], V[0, 2], V[4, 2]), stands, r)
            return k
    return [(V, F)]


def box(M, b):
    x0, y0, z0, x1, y1, z1 = b; c = np.array([[x0, y0, z0], [x1, y0, z0], [x1, y1, z0], [x0, y1, z0], [x0, y0, z1], [x1, y0, z1], [x1, y1, z1], [x0, y1, z1]], float); f = np.array([[4, 5, 6], [4, 6, 7], [0, 1, 5], [0, 5, 4], [1, 2, 6], [1, 6, 5], [2, 3, 7], [2, 7, 6], [3, 0, 4], [3, 4, 7]])
    return c @ M[:3, :3].T + M[:3, 3], f


def clean(V, F):
    """并点、去掉退化面和完全重复的面。"""
    k, inv = np.unique(np.round(V / 1e-3).astype(np.int64), axis=0, return_inverse=True); W = np.zeros((len(k), 3)); np.add.at(W, inv.ravel(), V); W /= np.bincount(inv.ravel())[:, None]; F = inv.ravel()[F]
    a = np.linalg.norm(np.cross(W[F[:, 1]] - W[F[:, 0]], W[F[:, 2]] - W[F[:, 0]]), axis=1); F = F[a > 1e-5]; r = np.argmin(F, 1); G = np.stack([F[np.arange(len(F)), (r + j) % 3] for j in range(3)], 1); _, i = np.unique(G, axis=0, return_index=True); F = F[np.sort(i)]
    u, j = np.unique(F, return_inverse=True); return W[u], j.reshape(F.shape)


def build(g, L_, I):
    parts = {}; st = [np.asarray(s['p'], float) for s in L_.stands if s['pose'] == 'work']
    for n, V, F in g.col: parts.setdefault(n, []).extend(pocket(np.asarray(V, float), np.asarray(F), st) if n == 'C_static' else [(V, F)])
    for i in I['info']: parts['C_static'] += building(i, st) if i['id'] != 'bath' else []
    parts['C_static'] += [box(s[1], s[2]) for s in L_.solid]; out = {}
    for p in st:                                            # 站在高台板上的摊主，脚下补一块
        dz = p[2] - min((h for h in (.12, 2.62, 5.12) if h < p[2] + .01), key=lambda h: p[2] - h)
        if .08 < dz < .45: parts['C_static'].append(slab([p[:2] + np.array(q) for q in ((-.4, -.4), (.4, -.4), (.4, .4), (-.4, .4))], p[2] - dz, p[2]))
    for n, L in parts.items(): k = np.cumsum([0] + [len(v) for v, _ in L]); out[n] = clean(np.vstack([v for v, _ in L]), np.vstack([np.asarray(f) + o for (_, f), o in zip(L, k)]))
    return out
