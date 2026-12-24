# -*- coding: utf-8 -*-
"""隐藏面剔除：从街面、巷子、周边马路、屋顶和空中的视点投射线，哪里都看不见的三角删掉。

分两遍，都偏保守：
一、从每个视点往四面八方撒随机射线，打中谁就留谁（只露一条边的大面靠这一遍）；
二、剩下的三角逐个取采样点，任何一点被任何一个视点看到就保留。
挡在中间的面如果是背对镜头的（游戏里会被剔除），不算遮挡；玻璃、叶子和活动件也不算。
"""
import multiprocessing as mp
from math import sqrt

import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

from geo import MI

_C = {}


def viewpoints():
    """(近处视点, 空中视点)。"""
    S = set()
    r = lambda a, b, s: np.arange(a, b + .01, s)
    for y in r(-82, 82, 4.5):                              # 主街
        for x in (-3., 0., 3.):
            for z in (1.5, 4.6):
                S.add((x, y, z))
    for y in r(-71, 71, 2.5):
        for x in (-4.1, 4.1):
            S.add((x, y, 1.6))
            S.add((x, y, .7))
    for x in r(15, 82, 4.5):                               # 横街
        for s in (-1, 1):
            for y in (-2.6, 0., 2.6):
                for z in (1.5, 4.6):
                    S.add((s * x, y, z))
    for x in r(15, 71, 2.5):
        for s in (-1, 1):
            for y in (-3.5, 3.5):
                S.add((s * x, y, 1.6))
                S.add((s * x, y, .7))
    for x in r(-12, 12, 3):                                # 广场
        for y in r(-12, 12, 3):
            if abs(x) + abs(y) < 17:
                for z in (1.5, 4.6, 8.):
                    S.add((x, y, z))
    for a in r(5.5, 28, 1.5):                              # 后巷
        for z in (1.5, 3.4):
            S |= {(a, 45., z), (a, 44.3, z), (a, 45.7, z)}
    for a in r(5, 57, 1.5):
        for z in (1.5, 3.4):
            S |= {(27.5, a, z), (26.8, a, z), (28.2, a, z)}
    for a in r(5.5, 35.5, 1.5):
        for z in (1.5, 3.4):
            S |= {(-a, -43.5, z), (-a, -44.2, z), (-a, -42.8, z)}
    for a in r(5, 55, 1.5):
        for z in (1.5, 3.4):
            S |= {(-34.5, -a, z), (-35.2, -a, z), (-33.8, -a, z)}
    for t in r(-84, 84, 5):                                # 周边马路
        for d in (75, 84):
            for z in (1.6, 5.):
                S |= {(t, d, z), (t, -d, z), (d, t, z), (-d, t, z)}
    for y in r(-60, 60, 15):                               # 街道上方的抬高镜头
        S |= {(0., y, 13.), (y, 0., 11.)}
    A = {(x, y, z) for x in r(-90, 90, 30) for y in r(-90, 90, 30) for z in (32., 60.)}
    A |= {(x * q, y * q, 26.) for q in (110, 135) for x, y in ((1, 0), (-1, 0), (0, 1), (0, -1), (.75, .75), (-.75, .75), (.75, -.75), (-.75, -.75), (1, .4), (-1, .4), (1, -.4), (-1, -.4), (.4, 1), (.4, -1), (-.4, 1), (-.4, -1))}
    return np.array(sorted(S)), np.array(sorted(A))


def _job(rng):
    tree, C, N, V0, V1, nor = _C['tree'], _C['C'], _C['N'], _C['near'], _C['air'], _C['occ_n']
    ray = tree.ray_cast
    keep = np.zeros(rng[1] - rng[0], bool)
    for o, i in enumerate(range(*rng)):
        s4, n = C[i], N[i]
        c = s4[0]
        d = V0 - c
        front = np.nonzero(d @ n > .02)[0]
        l = np.linalg.norm(d[front], axis=1)
        front = front[np.argsort(l, kind='stable')]
        if len(front) > 40:                                # 近的全取，远的隔着取
            front = np.concatenate([front[:18], front[18:][np.linspace(0, len(front) - 19, 22).astype(int)]])
        air = np.nonzero((V1 - c) @ n > .02)[0]
        if len(air) > 16:
            air = air[np.linspace(0, len(air) - 1, 16).astype(int)]
        # 朝上的面先试空中视点，其他先试近处
        views = [*V1[air], *V0[front]] if n[2] > .6 or c[2] > 9 else [*V0[front], *V1[air]]
        off = n * .006
        hit = False
        for v in views:
            for p in s4:
                a = p + off
                q = v - a
                L = sqrt(q[0] * q[0] + q[1] * q[1] + q[2] * q[2])
                u = Vector((q[0] / L, q[1] / L, q[2] / L))
                a = Vector(a)
                left = L
                for _ in range(12):
                    h = ray(a, u, left)
                    if h[0] is None:
                        hit = True
                        break
                    m = nor[h[2]]
                    if m[0] * u[0] + m[1] * u[1] + m[2] * u[2] > 0:
                        break                              # 正面朝着镜头：真的挡住了
                    a = h[0] + u * .002
                    left -= h[3] + .002
                    if left <= 0:
                        hit = True
                        break
                if hit:
                    break
            if hit:
                break
        keep[o] = hit
    return keep


def _shoot(job):
    """从一批视点撒射线，返回打中的三角编号（正面朝镜头的第一个）。"""
    seed, V, n = job
    ray, nor, ids = _C['tree'].ray_cast, _C['occ_n'], _C['ids']
    r = np.random.default_rng(seed)
    got = set()
    for v in V:
        z = r.uniform(-.8, .85, n) if v[2] < 9 else r.uniform(-.95, .05, n)
        a = r.uniform(0, 2 * np.pi, n)
        q = np.sqrt(1 - z * z)
        o = Vector(v + r.uniform(-.25, .25, 3))
        for u in np.stack([q * np.cos(a), q * np.sin(a), z], 1).tolist():
            p, u = o, Vector(u)
            for _ in range(12):
                h = ray(p, u, 170)
                if h[0] is None:
                    break
                m = nor[h[2]]
                if m[0] * u[0] + m[1] * u[1] + m[2] * u[2] < 0:
                    got.add(h[2])
                    break
                p = h[0] + u * .002
    return ids[np.fromiter(got, int, len(got))]


def shoot(pool, near, air, seed, rays):
    V = np.concatenate([near, air])
    jobs = [(seed * 1000 + i, V[i::96], rays) for i in range(96)]
    return np.unique(np.concatenate(pool.map(_shoot, jobs, chunksize=1)))


def cull(T, workers=4, test_leak=False):
    """返回保留的三角布尔数组。test_leak 时另撒一组不同的射线，报告打中被删面的比例。"""
    P, V = T['P'], T['V']
    a, b, c = P[V[:, 0]], P[V[:, 1]], P[V[:, 2]]
    n = np.cross(b - a, c - a)
    size = np.linalg.norm(n, axis=1) / 2
    n /= np.maximum(size[:, None] * 2, 1e-12)
    m = (a + b + c) / 3
    pts = lambda f: [a * f + m * (1 - f), b * f + m * (1 - f), c * f + m * (1 - f)]
    mid = [(p + q) * .47 + o * .06 for p, q, o in ((a, b, c), (b, c, a), (c, a, b))]
    S = np.stack([m, *pts(.82), *pts(.96), *mid], 1)
    still = T['obj'] == 0
    occ = still & ~np.isin(T['mat'], [MI['M_Glass'], MI['M_Roof'], MI['M_Leaf']])
    near, air = viewpoints()
    q = P[V[occ]].reshape(-1, 3)
    keep = ~still | (T['mat'] == MI['M_Ground'])
    _C.update(tree=BVHTree.FromPolygons([tuple(p) for p in q], [(i, i + 1, i + 2) for i in range(0, len(q), 3)], all_triangles=True),
              ids=np.nonzero(occ)[0], occ_n=n[occ].tolist(), near=near, air=air)
    ctx = mp.get_context('fork')
    with ctx.Pool(workers) as pool:
        keep[shoot(pool, near, air, 1, 900)] = True
    test = np.nonzero(~keep)[0]
    # 小三角只查四个点，大的查十个
    _C.update(C=[S[i] if size[i] > .012 else S[i, :4] for i in test], N=n[test])
    step = 600
    jobs = [(i, min(i + step, len(test))) for i in range(0, len(test), step)]
    with ctx.Pool(workers) as pool:
        keep[test] = np.concatenate(pool.map(_job, jobs, chunksize=1))
        if test_leak:
            seen = shoot(pool, near, air, 7, 900)
            lost = seen[~keep[seen]]
            print(f'剔除查漏：另一组射线看见 {len(seen)} 个三角，其中 {len(lost)} 个被误删')
            keep[lost] = True
    _C.clear()
    return keep
