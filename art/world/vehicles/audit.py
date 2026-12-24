# -*- coding: utf-8 -*-
"""验收：把写出去的 FBX 重新读进来逐项检查，不看内存里的模型。

    python audit.py --fbx car_kei.fbx --mats materials.json --out a.json

查的是：对象名与原点、朝向、面数、材质名、UV、顶点色，以及三样肉眼容易漏的——
反面（从街上的人眼位置打射线，先碰到背面就算）、共面重叠（会闪）、悬空件（和车身没有接触的零件）。
"""
import argparse
import json
import math
import sys
from collections import Counter
from pathlib import Path

import bpy
import numpy as np
from PIL import Image, ImageDraw
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from scipy.ndimage import binary_dilation

THIN = 1.5e-3      # 比这还窄的碎面不参与反面和重叠检查


def load(path):
    """读回 FBX，返回世界坐标的三角面。"""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=str(path), use_custom_normals=True)
    bpy.context.view_layer.update()
    out = []
    for o in bpy.data.objects:
        if o.type != 'MESH':
            continue
        me = o.data
        n, L = len(me.polygons), len(me.loops)
        co = np.empty(len(me.vertices) * 3, np.float32)
        me.vertices.foreach_get('co', co)
        M = np.array(o.matrix_world)
        co = co.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]
        lt = np.empty(n, np.int32)
        me.polygons.foreach_get('loop_total', lt)
        vi = np.empty(L, np.int32)
        me.loops.foreach_get('vertex_index', vi)
        mi = np.empty(n, np.int32)
        me.polygons.foreach_get('material_index', mi)
        cn = np.empty(L * 3, np.float32)
        me.corner_normals.foreach_get('vector', cn)
        uv = np.empty(L * 2, np.float32)
        if me.uv_layers:
            me.uv_layers[0].uv.foreach_get('vector', uv)
        ca = me.color_attributes.get('Col')
        col = None
        if ca is not None:
            col = np.empty(L * 4, np.float32)
            ca.data.foreach_get('color_srgb', col)
            col = col.reshape(-1, 4)
        R = np.linalg.inv(M[:3, :3]).T
        cn = cn.reshape(-1, 3) @ R.T
        cn /= np.maximum(np.linalg.norm(cn, axis=1), 1e-9)[:, None]
        out.append(dict(name=o.name, parent=o.parent.name if o.parent else None, origin=M[:3, 3], tri=bool((lt == 3).all()), P=co[vi].reshape(-1, 3, 3),
                        N=cn.reshape(-1, 3, 3), F=vi.reshape(-1, 3), mats=[m.name if m else None for m in me.materials], mi=mi,
                        uvs=[l.name for l in me.uv_layers], uv=uv.reshape(-1, 2), col=col))
    roots = [o.name for o in bpy.data.objects if o.parent is None]
    return roots, out


def merge(parts, skip=('M_glass',)):
    P, m, k = [], [], []
    for i, p in enumerate(parts):
        nm = np.array(p['mats'])[p['mi']]
        ok = ~np.isin(nm, skip)
        P.append(p['P'][ok])
        m.append(nm[ok])
        k.append(np.full(ok.sum(), i))
    return np.concatenate(P), np.concatenate(m), np.concatenate(k)


def tree(P):
    return BVHTree.FromPolygons([Vector(v) for v in P.reshape(-1, 3)], [(i, i + 1, i + 2) for i in range(0, len(P) * 3, 3)], all_triangles=True)


def geom(P):
    g = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])
    a = np.linalg.norm(g, axis=1)
    e = np.linalg.norm(P - np.roll(P, -1, 1), axis=2).max(1)
    return g / np.maximum(a, 1e-15)[:, None], a / 2, a / np.maximum(e, 1e-9)


def backfaces(P, m, parts, k, rays=260000, seed=7):
    """人站在车周围不同距离、不同高度往车上看，第一下打到背面的比例。"""
    rng = np.random.default_rng(seed)
    n, _, thin = geom(P)
    t = tree(P)
    lo, hi = P.min((0, 1)), P.max((0, 1))
    c, r = (lo + hi) / 2, (hi - lo) / 2
    cams = 130
    hit = back = 0
    where = Counter()
    spot = {}
    for i in range(cams):
        a = math.tau * (i + rng.random()) / cams
        d = np.array([math.sin(a), -math.cos(a)])
        far = min(r[0] / max(abs(d[0]), 1e-6), r[1] / max(abs(d[1]), 1e-6))
        e = np.array([*(c[:2] + d * (far + rng.uniform(.7, 6))), rng.choice([.5, 1.2, 1.6, 1.6, 1.6, 2.6, 5, 9])])
        # 近处为主：目标点按到相机的远近抽
        q = lo + (hi - lo) * rng.random((rays // cams, 3))
        if hi[1] - lo[1] > 7:
            y0 = np.clip(e[1], lo[1], hi[1])
            q[:, 1] = np.clip(y0 + rng.normal(0, 3.2, len(q)), lo[1], hi[1])
        v = q - e
        v /= np.linalg.norm(v, axis=1)[:, None]
        E = Vector(e)
        for w in v:
            h = t.ray_cast(E, Vector(w), 60)
            f = h[2]
            if f is None:
                continue
            hit += 1
            if n[f] @ w > .02 and thin[f] > THIN:
                g = t.ray_cast(h[0] + Vector(w) * 1e-5, Vector(w), 2e-3)      # 双面薄片：正反两张贴在一起
                if g[2] is not None and n[g[2]] @ w < 0:
                    continue
                back += 1
                key = (parts[k[f]]['name'], m[f], *np.round(np.array(h[0]) / .15).astype(int))
                where[key] += 1
                spot.setdefault(key, dict(at=np.round(np.array(h[0]), 3).tolist(), eye=np.round(e, 2).tolist()))
    top = [dict(part=q[0], mat=q[1], hits=c_, **spot[q]) for q, c_ in where.most_common(12)]
    return dict(rays=rays, hits=hit, back=back, ratio=round(back / max(hit, 1), 6), top=top)


def cut(poly, f):
    """凸多边形按线性函数 f ≥ 0 裁一刀。"""
    d, out = [f(p) for p in poly], []
    for p, q, u, v in zip(poly, poly[1:] + poly[:1], d, d[1:] + d[:1]):
        if u >= 0:
            out.append(p)
        if (u >= 0) != (v >= 0):
            out.append(p + (q - p) * (u / (u - v)))
    return out


def coplanar(P, m, k, parts, gap=.0008, edge=1.2e-3):
    """逐对三角形裁剪：朝向相同、相距不到 0.8 毫米、互相盖着的面积（两张面各算一次，边上 1.2 毫米以内不算）。"""
    n, a, thin = geom(P)
    ok = np.where(thin > THIN)[0]
    ok = ok[np.argsort(P[ok, :, 1].min(1), kind='stable')]
    P, n, m, k = P[ok].astype(float), n[ok].astype(float), m[ok], k[ok]
    lo, hi = P.min(1) - gap, P.max(1) + gap
    end = np.searchsorted(lo[:, 1], hi[:, 1], 'right')
    e = np.roll(P, -1, 1) - P
    into = np.cross(n[:, None], e)                              # 每条边朝里的方向
    into /= np.maximum(np.linalg.norm(into, axis=2), 1e-12)[..., None]
    I, J = [], []
    for s in range(0, len(P), 256):
        t = min(s + 256, len(P))
        u = slice(s + 1, end[s:t].max())
        q = np.ones((t - s, max(0, u.stop - u.start)), bool)
        for x in range(3):
            q &= (lo[None, u, x] <= hi[s:t, None, x]) & (hi[None, u, x] >= lo[s:t, None, x])
        i, j = np.nonzero(q)
        i, j = i + s, j + s + 1
        w = (j > i) & ((n[i] * n[j]).sum(1) > .97)
        I.append(i[w])
        J.append(j[w])
    i, j = np.concatenate(I), np.concatenate(J)
    i, j = np.r_[i, j], np.r_[j, i]                             # i 上的点被 j 盖住
    r = P[i][:, :, None] - P[j][:, None]                        # (对, i 的顶点, j 的顶点, 3)
    inside = (r * into[j][:, None]).sum(3)                      # i 的顶点到 j 各边的距离
    h = (r[:, :, 0] * n[j][:, None]).sum(2)
    w = (inside.max(1) > edge).all(1) & (h.min(1) < gap) & (h.max(1) > -gap)
    total, area, spot = 0., Counter(), {}
    for x, y in zip(i[w], j[w]):
        q = [v for v in P[x]]
        for c in range(3):
            q = q and cut(q, lambda v: (v - P[y, c]) @ into[y, c] - edge)
        q = q and cut(q, lambda v: gap - (v - P[y, 0]) @ n[y])
        q = q and cut(q, lambda v: gap + (v - P[y, 0]) @ n[y])
        if len(q) < 3:
            continue
        s = 5e3 * np.linalg.norm(sum(np.cross(q[c] - q[0], q[c + 1] - q[0]) for c in range(1, len(q) - 1)))
        at = np.mean(q, 0)
        key = tuple(sorted((m[x], m[y]))) + (parts[k[x]]['name'],) + tuple(np.round(at / .2).astype(int))
        total += s
        area[key] += s
        spot.setdefault(key, np.round(at, 3).tolist())
    top = [dict(mats=q[:2], part=q[2], cm2=round(float(c), 2), at=spot[q]) for q, c in area.most_common(12)]
    return dict(pairs=int(w.sum()), cm2=round(float(total), 1), top=top)


INSIDE = ('dash', 'seat', 'seat2', 'seatb', 'seatd', 'panel', 'floor', 'roof')        # 只用在车里的色块


def exposed(P, m, k, parts, samples=120000, seed=5):
    """从车外能不能不隔玻璃就看见内饰（仪表台戳出车身、内外壁之间漏缝）。在内饰面上撒点，朝车外各处的人眼连线。"""
    import atlas
    f = []
    for p in parts:
        nm = np.array(p['mats'])[p['mi']]
        uv = p['uv'].reshape(-1, 3, 2).mean(1)
        g = nm == 'M_inside'
        for s in INSIDE:
            a = atlas.swatch(s)
            g |= (nm == 'M_kit') & (uv > np.array(a[:2]) - .002).all(1) & (uv < np.array(a[2:]) + .002).all(1)
        f.append(g)
    f = np.concatenate(f)
    n, a, thin = geom(P)
    pick = np.where(f & (thin > THIN))[0]
    if not len(pick):
        return dict(cm2=0.0, top=[])
    area = a[pick].sum()
    rng = np.random.default_rng(seed)
    pick = pick[rng.choice(len(pick), samples, p=a[pick] / area)]
    u = rng.random((samples, 2))
    s = np.sqrt(u[:, 0])
    q = (P[pick] * np.stack([1 - s, s * (1 - u[:, 1]), s * u[:, 1]], 1)[..., None]).sum(1)
    lo, hi = P.min((0, 1)), P.max((0, 1))
    c, h = (lo + hi) / 2, (hi - lo) / 2
    w, d = rng.random(samples) * math.tau, 1.5 + rng.random(samples) * 7
    eye = np.stack([c[0] + np.cos(w) * (h[0] + d), c[1] + np.sin(w) * (h[1] + d), .4 + rng.random(samples) * 4.5], 1)
    v = eye - q
    far = np.linalg.norm(v, axis=1)
    v /= far[:, None]
    t = tree(P)
    where, spot = Counter(), {}
    for i in np.where((v * n[pick]).sum(1) > .03)[0]:
        if t.ray_cast(Vector(q[i] + n[pick[i]] * 5e-4), Vector(v[i]), far[i])[0] is None:
            key = (parts[k[pick[i]]]['name'], *np.round(q[i] / .15).astype(int))
            where[key] += 1
            spot.setdefault(key, dict(at=np.round(q[i], 3).tolist(), eye=np.round(eye[i], 2).tolist()))
    one = float(area) / samples * 1e4
    return dict(cm2=round(sum(where.values()) * one, 1), top=[dict(part=x[0], cm2=round(y * one, 1), **spot[x]) for x, y in where.most_common(8)])


def floating(P, m, k, parts, gap=.004):
    """按共用顶点拆成零件，找出和其他零件都不接触的。"""
    key = np.round(P.reshape(-1, 3) * 2e4).astype(np.int64)
    _, inv = np.unique(key, axis=0, return_inverse=True)
    F = inv.reshape(-1, 3)
    up = np.arange(F.max() + 1)

    def find(x):
        while up[x] != x:
            up[x] = up[up[x]]
            x = up[x]
        return x
    for a, b, c in F:
        ra, rb, rc = find(a), find(b), find(c)
        up[rb] = ra
        up[find(rc)] = ra
    comp = np.array([find(x) for x in F[:, 0]])
    ids, comp = np.unique(comp, return_inverse=True)
    n = len(ids)
    g = list(range(n))

    def root(x):
        while g[x] != x:
            g[x] = g[g[x]]
            x = g[x]
        return x
    t = tree(P)
    for i, j in t.overlap(t):
        a, b = comp[i], comp[j]
        if a != b:
            a, b = root(a), root(b)
            if a != b:
                g[b] = a
    # 没有相交、但贴得很近的也算接触
    area = np.zeros(n)
    np.add.at(area, comp, geom(P)[1])
    big = root(int(area.argmax()))
    for _ in range(3):
        for c in range(n):
            if root(c) == root(big):
                continue
            V = np.unique(P[comp == c].reshape(-1, 3).round(5), axis=0)
            for v in V[:400]:
                if any(comp[h[2]] != c and root(comp[h[2]]) == root(big) for h in t.find_nearest_range(Vector(v), gap)):
                    g[root(c)] = root(big)
                    break
    # 反过来：别的零件的顶点贴着这件的大面
    left = [c for c in range(n) if root(c) != root(big)]
    for c in left:
        if root(c) == root(big):
            continue
        q = P[comp == c]
        tc = tree(q)
        lo, hi = q.min((0, 1)) - gap, q.max((0, 1)) + gap
        V = P.reshape(-1, 3)
        near = np.where(((V > lo) & (V < hi)).all(1) & (np.repeat(comp, 3) != c))[0]
        for i in near:
            if root(comp[i // 3]) == root(big) and tc.find_nearest(Vector(V[i]), gap)[2] is not None:
                g[root(c)] = root(big)
                break
    groups = {}
    for c in range(n):
        if root(c) != root(big):
            groups.setdefault(root(c), []).append(c)
    out = []
    for cs in groups.values():
        f = np.isin(comp, cs)
        q = P[f]
        out.append(dict(tris=int(f.sum()), mats=sorted(set(m[f])), part=parts[k[np.where(f)[0][0]]]['name'], min=q.min((0, 1)).round(3).tolist(), max=q.max((0, 1)).round(3).tolist()))
    out.sort(key=lambda d: -d['tris'])
    return dict(pieces=n, loose=len(out), top=out)


CM = 2          # 剪影每格几厘米


def outline(P):
    """正面和侧面的剪影，每行存成十六进制位图，近景和 _far 拿来比重合度。"""
    out = {}
    for n, a in (('side', 1), ('front', 0)):
        w, h = (1100, 260) if n == 'side' else (200, 260)
        im = Image.new('1', (w, h))
        d = ImageDraw.Draw(im)
        q = np.stack([P[..., a] * 100 / CM + w / 2, h - 6 - P[..., 2] * 100 / CM], -1).round(2)
        for t in q.reshape(-1, 6).tolist():
            d.polygon(t, fill=1)
        out[n] = np.packbits(np.asarray(im)).tobytes().hex()
    return out


def poke(a, b, cm=8):
    """两张剪影互相比：一方外扩 cm 厘米后仍盖不住另一方的面积比例，取两个方向里大的。"""
    a, b = (np.unpackbits(np.frombuffer(bytes.fromhex(x), np.uint8)).reshape(260, -1) > 0 for x in (a, b))
    y, x = np.mgrid[-cm // CM:cm // CM + 1, -cm // CM:cm // CM + 1]
    disk = np.hypot(x, y) <= cm / CM + .01
    return round(float(max((p & ~binary_dilation(q, disk)).sum() / p.sum() for p, q in ((a, b), (b, a)))), 4)


def inside(P, m, k, parts, sits, rays=60000, seed=3):
    """坐在座位上往四周看（长车再加站在过道里），第一下碰到背面的比例，也就是能把车壁看穿的比例。碰到玻璃就停。"""
    eyes = [np.array([-x, -z, y + .72]) for x, y, z in sits[::max(1, len(sits) // 7)]]
    if P[..., 1].max() > 5:
        eyes += [np.array([0, y, np.median([s[1] for s in sits]) + 1.15]) for y in (-3, 0, 3)]
    n, _, thin = geom(P)
    t = tree(P)
    rng = np.random.default_rng(seed)
    where, spot, N = Counter(), {}, rays // len(eyes)
    for e in eyes:
        v = rng.normal(size=(N, 3))
        v /= np.linalg.norm(v, axis=1)[:, None]
        E = Vector(e)
        for w in v:
            h = t.ray_cast(E, Vector(w), 60)
            f = h[2]
            if f is None or m[f] == 'M_glass' or n[f] @ w < .02 or thin[f] <= THIN:
                continue
            key = (parts[k[f]]['name'], m[f], *np.round(np.array(h[0]) / .15).astype(int))
            where[key] += 1
            spot.setdefault(key, dict(at=np.round(np.array(h[0]), 3).tolist(), eye=np.round(e, 2).tolist()))
    return dict(ratio=round(sum(where.values()) / (N * len(eyes)), 6), top=[dict(part=q[0], mat=q[1], hits=c, **spot[q]) for q, c in where.most_common(8)])


def check(path, mats, deep=True):
    roots, parts = load(path)
    r = dict(file=path.name, kb=round(path.stat().st_size / 1024, 1), root=roots, objects={}, problems=[])
    bad = r['problems'].append
    key = path.stem
    if roots != [key]:
        bad(f'根物体不是唯一的 {key}：{roots}')
    lo, hi = np.full(3, 9e9), np.full(3, -9e9)
    for p in parts:
        n, a, thin = geom(p['P'])
        d = (n[:, None] * p['N']).sum(2).mean(1)
        flip = int(((d < 0) & (thin > THIN)).sum())
        used = sorted({p['mats'][i] for i in p['mi']})
        c0 = p['P'].min((0, 1))
        r['objects'][p['name']] = dict(tris=len(p['P']), origin=np.round(p['origin'], 4).tolist(), bottom=round(float(c0[2]), 4), materials=used)
        if p['name'].startswith(('A_wheel', 'A_axle')):
            # 最外圈顶点的平均位置就是轮心，应当和原点重合
            v = np.unique(p['P'].reshape(-1, 3).round(5), axis=0) - p['origin']
            d = np.hypot(v[:, 1], v[:, 2])
            r['objects'][p['name']]['off'] = round(float(np.hypot(*v[d > d.max() - 1e-3][:, 1:].mean(0))), 4)
        lo, hi = np.minimum(lo, p['P'].min((0, 1))), np.maximum(hi, p['P'].max((0, 1)))
        if p['parent'] != key:
            bad(f"{p['name']} 没有直接挂在根下")
        if not p['tri']:
            bad(f"{p['name']} 没有三角化")
        if flip:
            bad(f"{p['name']} 有 {flip} 个面的法线和绕向相反")
        if (a < 1e-10).any():
            bad(f"{p['name']} 有 {int((a < 1e-10).sum())} 个零面积面")
        for x in used:
            if x not in mats:
                bad(f"{p['name']} 的材质 {x} 不在 materials.json")
        if set(p['mats']) != set(used):
            bad(f"{p['name']} 有没用到的材质槽 {set(p['mats']) - set(used)}")
        if p['uvs'] != ['UVMap'] or not np.isfinite(p['uv']).all():
            bad(f"{p['name']} 的 UV 不对：{p['uvs']}")
        # 图集类材质的 UV 必须落在 0–1
        atl = np.repeat(np.isin(np.array(p['mats'])[p['mi']], [k for k, v in mats.items() if v.get('tex') and v['kind'] != 'glass']), 3)
        if atl.any() and (p['uv'][atl].min() < -1e-4 or p['uv'][atl].max() > 1 + 1e-4):
            bad(f"{p['name']} 的图集 UV 越界 {p['uv'][atl].min():.4f}–{p['uv'][atl].max():.4f}")
        c = p['col']
        if c is None:
            bad(f"{p['name']} 没有顶点色 Col")
        else:
            if c[:, 1].max() > .003 or c[:, 3].min() < .997:
                bad(f"{p['name']} 的 Col.G 不是 0 或 A 不是 1")
            if c[:, 0].min() < .54:
                bad(f"{p['name']} 的 Col.R 低于 0.55")
            r['objects'][p['name']]['ao'] = [round(float(c[:, 0].min()), 2), round(float(c[:, 0].mean()), 2)]
    r['tris'] = sum(len(p['P']) for p in parts)
    r['min'], r['max'] = lo.round(4).tolist(), hi.round(4).tolist()
    r['outline'] = outline(np.concatenate([p['P'] for p in parts]))
    if deep:
        P, m, k = merge(parts)
        r['backfaces'] = backfaces(P, m, parts, k)
        P, m, k = merge(parts, ())
        r['coplanar'] = coplanar(P, m, k, parts)
        r['exposed'] = exposed(P, m, k, parts)
        if key != 'scooter':
            r['inside'] = inside(P, m, k, parts, [s['pos'] for s in json.loads((path.parent / 'catalog.json').read_text())[key]['sits']])
        # 车身和每个活动件各自成一体，活动件之间隔着间隙是正常的
        r['floating'] = dict(pieces=0, loose=0, top=[])
        fixed = np.array([p['name'] in ('Body', 'Glass') for p in parts])[k]
        for q in [fixed, *[k == i for i, p in enumerate(parts) if p['name'] not in ('Body', 'Glass')]]:
            f = floating(P[q], m[q], k[q], parts)
            r['floating'] = dict(pieces=r['floating']['pieces'] + f['pieces'], loose=r['floating']['loose'] + f['loose'], top=r['floating']['top'] + f['top'])
    return r


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--fbx', required=True)
    ap.add_argument('--mats', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--shallow', action='store_true')
    a = ap.parse_args()
    d = check(Path(a.fbx), json.loads(Path(a.mats).read_text()), not a.shallow)
    Path(a.out).write_text(json.dumps(d, ensure_ascii=False, indent=1))
    sys.exit(0)
