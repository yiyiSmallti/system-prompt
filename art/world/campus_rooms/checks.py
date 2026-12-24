"""几何自查，对着建模时的每个小件（知道它属于哪样东西）：悬空、穿插、看得见的反面、漏空、贴图拉伸。"""
import math
from collections import defaultdict
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from PIL import Image
from spec import *


class Comps:
    """把整间房拆成一个个连通的小件。"""
    def __init__(s, g, skip=('M_View',)):
        ps = [p for p in g.parts if p['mat'] not in skip and p['obj'] != 'V_0_1' and not p['obj'].startswith('A_')]
        V, F, K, c = [], [], [], 0
        s.parts = ps
        for i, p in enumerate(ps):
            V.append(p['V']), F.append(p['F'] + c), K.append(np.full(len(p['V']), i))
            c += len(p['V'])
        V, F, K = np.concatenate(V), np.concatenate(F), np.concatenate(K)
        _, first, inv = np.unique(np.column_stack([K, np.round(V * 1e4).astype(np.int64)]), axis=0, return_index=True, return_inverse=True)
        s.V, s.F, s.part = V[first], inv.ravel()[F], K[first]
        s.F = s.F[(s.F[:, 0] != s.F[:, 1]) & (s.F[:, 1] != s.F[:, 2]) & (s.F[:, 0] != s.F[:, 2])]
        n = len(s.V)
        e = np.concatenate([s.F[:, :2], s.F[:, 1:]])
        _, s.comp = connected_components(coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(n, n)), directed=False)
        s.fc = s.comp[s.F[:, 0]]
        s.n = s.comp.max() + 1
        s.cpart = np.zeros(s.n, int)
        s.cpart[s.comp] = s.part
        s.tree = BVHTree.FromPolygons(s.V.tolist(), s.F.tolist())
        s.lo, s.hi = np.full((s.n, 3), 9e9), np.full((s.n, 3), -9e9)
        np.minimum.at(s.lo, s.comp, s.V), np.maximum.at(s.hi, s.comp, s.V)

    def tag(s, c):
        return s.parts[s.cpart[c]]['tag']

    def where(s, c):
        return [round(float(v), 2) for v in (s.lo[c] + s.hi[c]) / 2]


HULL = {'墙', '地面', '天花', '梁', '柱子', '壁柱', '顶角线', '北墙', '南墙', '西墙', '东墙', '拱窗', '回廊', '门廊', '北窗', '墙裙线脚', '楼梯间', '旋梯'}      # 房子本身：互相咬合是正常的


def crossing(C):
    """互相穿过的小件对。"""
    a = np.array(C.tree.overlap(C.tree) or [(0, 0)])
    p = np.stack([C.fc[a[:, 0]], C.fc[a[:, 1]]], -1)
    p = p[p[:, 0] < p[:, 1]]
    return np.unique(p, axis=0)


def floating(C, cross, eps=.006, least=.0125):
    """从墙和地出发，隔着不到 eps 的算挨着；挨不到的就是悬空。"""
    E = [tuple(p) for p in cross.tolist()]
    near = C.tree.find_nearest_range
    seen = set()
    fc = C.fc.tolist()
    for v, c in zip(C.V.tolist(), C.comp.tolist()):
        for _, _, i, _ in near(Vector(v), eps):
            d = fc[i]
            if d != c and (c, d) not in seen:
                seen.add((c, d))
    # 面心也查一遍：大件搁在小件上、顶点离得远的情况
    M = C.V[C.F].mean(1)
    for v, c in zip(M.tolist(), fc):
        for _, _, i, _ in near(Vector(v), eps):
            d = fc[i]
            if d != c and (c, d) not in seen:
                seen.add((c, d))
    E = np.array(E + list(seen))
    _, lab = connected_components(coo_matrix((np.ones(len(E)), (E[:, 0], E[:, 1])), shape=(C.n, C.n)), directed=False)
    size = np.zeros(lab.max() + 1)
    np.add.at(size, lab, np.prod(C.hi - C.lo + .01, axis=1))
    main = np.bincount(lab).argmax()
    out = defaultdict(list)
    for c in np.flatnonzero(lab != main).tolist():
        out[lab[c]].append(c)
    res = []
    for cs in out.values():
        if all(C.tag(c) in HULL for c in cs):
            continue
        lo, hi = C.lo[cs].min(0), C.hi[cs].max(0)
        mine = np.isin(C.fc, cs)                                        # 离别的东西到底有多远：太小的缝是做工留的，不算
        rest = BVHTree.FromPolygons(C.V.tolist(), C.F[~mine].tolist())
        own = BVHTree.FromPolygons(C.V.tolist(), C.F[mine].tolist())
        m = np.unique(C.F[mine])
        gap = min((rest.find_nearest(Vector(v), .5)[3] or .5) for v in C.V[m[::max(1, len(m) // 400)]].tolist())
        box = ((C.V > lo - gap) & (C.V < hi + gap)).all(1) & ~np.isin(np.arange(len(C.V)), m)
        q = np.flatnonzero(box)
        for v in C.V[q[::max(1, len(q) // 1500)]].tolist():
            d = own.find_nearest(Vector(v), gap)[3]
            gap = gap if d is None else min(gap, d)
        if gap > least:
            res.append(dict(tag=C.tag(cs[0]), n=len(cs), at=[round(float(v), 3) for v in (lo + hi) / 2], size=[round(float(v), 3) for v in hi - lo], gap=round(gap, 4)))
    return sorted(res, key=lambda r: -r['gap'])


def pierce(C, cross, least=.012):
    """不同东西之间扎进去多深（米）。同一样东西自己的零件互相插是正常的，不算。"""
    res = {}
    trees = {}

    def tree(c):
        if c not in trees:
            trees[c] = BVHTree.FromPolygons(C.V.tolist(), C.F[C.fc == c].tolist()) if (C.fc == c).sum() else None
        return trees[c]
    verts = defaultdict(list)
    order = np.argsort(C.comp, kind='stable')
    cuts = np.searchsorted(C.comp[order], np.arange(C.n + 1))
    for a, b in cross.tolist():
        ta, tb = C.tag(a), C.tag(b)
        if ta == tb or (ta in HULL and tb in HULL) or 'M_Leaf' in (C.parts[C.cpart[a]]['mat'], C.parts[C.cpart[b]]['mat']):
            continue
        deep, at = 0.0, None
        for p, q in ((a, b), (b, a)):
            if C.tag(p) in HULL and C.tag(q) not in HULL:                 # 只查东西有没有扎进墙和地里，不反过来
                continue
            t = tree(q)
            for v in C.V[order[cuts[p]:cuts[p + 1]]].tolist():
                if any(x < l - .001 or x > h + .001 for x, l, h in zip(v, C.lo[q], C.hi[q])):
                    continue
                w, n, _, d = t.find_nearest(Vector(v))
                if w is not None and d > deep and (Vector(v) - w).dot(n) < -.7 * d:
                    deep, at = d, v
        if deep >= least:
            k = tuple(sorted((ta, tb)))
            r = res.setdefault(k, dict(a=k[0], b=k[1], n=0, deep=0.0, at=None))
            r['n'] += 1
            if deep > r['deep']:
                r['deep'], r['at'] = round(deep, 3), [round(x, 2) for x in at]
    return sorted(res.values(), key=lambda r: -r['deep'])


def sphere(n):
    i = np.arange(n) + .5
    z, a = 1 - 2 * i / n, i * 2.399963
    r = np.sqrt(1 - z * z)
    return np.stack([r * np.cos(a), r * np.sin(a), z], -1)


def backs(g, eyes, n=1200):
    """从人能站的地方往四面八方看：先看到反面，或者什么都没看到，都记下来。"""
    V, F, O, c = [], [], [], 0
    for i, p in enumerate(g.parts):
        if p['mat'] in ('M_Glass', 'M_Leaf'):
            continue
        V.append(p['V']), F.append(p['F'] + c), O.append(np.full(len(p['F']), i))
        c += len(p['V'])
    V, F, O = np.concatenate(V), np.concatenate(F), np.concatenate(O)
    tree = BVHTree.FromPolygons(V.tolist(), F.tolist())
    D = [Vector(d) for d in sphere(n).tolist()]
    back, void, m = {}, {}, 0
    for e in eyes:
        o = Vector(e)
        for d in D:
            p, q, i, L = tree.ray_cast(o, d)
            m += 1
            if p is None:
                k = tuple(round(v, 2) for v in e)
                void[k] = (void[k][0] + 1, [round(v, 2) for v in d]) if k in void else (1, [round(v, 2) for v in d])
            elif q.dot(d) > .02:
                t = g.parts[O[i]]
                k = (t['tag'], t['mat'], t['obj'])
                r = back.setdefault(k, dict(tag=k[0], mat=k[1], obj=k[2], n=0, at=None, eye=None))
                r['n'] += 1
                if r['at'] is None:
                    r['at'], r['eye'] = [round(v, 3) for v in p], [round(v, 2) for v in e]
    return dict(rays=m, back=sorted(back.values(), key=lambda r: -r['n']), void=sorted(([*k, *v] for k, v in void.items()), key=lambda r: -r[3]))


CLOTH = {'旗子': 2.0}                                                   # 垂下来的旗面本来就是斜着扯的
LIMIT = dict(Print=1.12, Wall=1.3, Floor=1.3, Ceil=1.3, Stone=2.0, Books=1.9, wood=1.6, View=2.2, Sign=1.6)


def stretch(g):
    """贴图拉伸：每个三角上，贴图横竖两个方向的密度差多少倍；印刷品另外看够不够清楚。"""
    sizes, pic, res = {}, {}, {}
    for p in g.parts:
        if p['obj'] == 'V_0_1' or p['tag'] in ('地球仪', '绿罩台灯'):                  # 远景是有意拉开的；球的两极免不了挤；灯罩只取一条竖向渐变
            continue
        tex = MATS[p['mat']].get('tex')
        key = 'wood' if tex == 'wood.png' else next((k for k in LIMIT if p['mat'].startswith('M_' + k)), None)
        if not tex or not key:
            continue
        if tex not in sizes:
            pic[tex] = np.asarray(Image.open(TEX / tex).convert('RGB')).astype(int)
            sizes[tex] = pic[tex].shape[1::-1]
        T, U = p['V'][p['F']], p['UV'][p['F']] * np.array(sizes[tex])
        (x0, y0), (x1, y1), h = U.reshape(-1, 2).min(0), U.reshape(-1, 2).max(0), sizes[tex][1]
        if x0 >= 0 and y0 >= 0 and x1 <= sizes[tex][0] and y1 <= h and (x1 - x0) * (y1 - y0) < 4e4:      # 贴的那块是一片纯色，拉不拉看不出来
            c = pic[tex][int(h - y1):int(h - y0) + 1, int(x0):int(x1) + 1][::3, ::3].reshape(-1, 3)
            if len(c) and np.ptp(c, 0).max() < 14:
                continue
        a, b = T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]
        L = np.linalg.norm(a, axis=1)
        x = a / np.maximum(L, 1e-12)[:, None]
        bx = (b * x).sum(1)
        by = np.linalg.norm(b - bx[:, None] * x, axis=1)
        area = L * by / 2
        far = np.maximum(L, np.maximum(np.linalg.norm(b, axis=1), np.linalg.norm(b - a, axis=1)))
        ok = (area > 3e-5) & (2 * area / np.maximum(far, 1e-9) > .03)              # 倒角、细杆上看不出来，不查
        ok &= (U.max(1) - U.min(1)).max(1) > 24                       # 只取一小块当纯色用的
        if not ok.any():
            continue
        W = np.stack([np.stack([L, bx], -1), np.stack([np.zeros_like(L), by], -1)], 1)[ok]
        J = np.stack([U[:, 1] - U[:, 0], U[:, 2] - U[:, 0]], -1)[ok] @ np.linalg.inv(W)
        sv = np.linalg.svd(J, compute_uv=False)
        q, den = sv[:, 0] / np.maximum(sv[:, 1], 1e-9), np.sqrt(sv[:, 0] * sv[:, 1])
        A = area[ok]
        bad = (q > CLOTH.get(p['tag'], LIMIT[key])) & (sv[:, 0] > 1)
        dim = (den < 195) & (sv[:, 1] > 1) if key == 'Print' else np.zeros(len(q), bool)
        for m, why in ((bad, '拉伸'), (dim, '糊')):
            if A[m].sum() > 2e-4:
                k = (p['tag'], p['mat'], why)
                r = res.setdefault(k, dict(tag=k[0], mat=k[1], why=why, area=0.0, worst=0.0, at=None))
                r['area'] = round(r['area'] + float(A[m].sum()), 4)
                w = float(q[m].max() if why == '拉伸' else den[m].min())
                if r['at'] is None or w > r['worst']:
                    r['worst'], r['at'] = round(w, 2), [round(float(v), 2) for v in T[ok][m][0].mean(0)]
    return sorted(res.values(), key=lambda r: -r['area'])


def inward(g):
    """封闭的小件体积得是正的，负的就是里外反了；碰撞体也一样。"""
    bad = []
    for n, V, F in [('碰撞 ' + k, a, b) for k, q in g.cols.items() for a, b in q]:
        T = V[F] - V.mean(0)
        v = float(np.einsum('ij,ij->i', T[:, 0], np.cross(T[:, 1], T[:, 2])).sum() / 6)
        if v < 1e-9:
            bad.append((n, round(v, 6), np.round(V.mean(0), 2).tolist()))
    return bad


def everything(g, eyes):
    C = Comps(g)
    X = crossing(C)
    return dict(pieces=int(C.n), overlap=[list(map(lambda v: float(v) if isinstance(v, np.floating) else v, h)) for h in g.overlaps()],
                floating=floating(C, X), pierce=pierce(C, X), sight=backs(g, eyes), stretch=stretch(g), inward=inward(g))
