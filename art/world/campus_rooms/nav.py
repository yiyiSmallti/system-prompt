"""碰撞体里能走到哪：每格往下打射线找落脚面，再看人能不能站得下、相邻两格能不能迈过去。
坐标用 Blender 的（x 东、y 北、z 上），Unity 的点先换成 (x, z, y)。建模时用来收紧路网宽度，验收时用来查可达。"""
import math
from collections import deque
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

DOWN = Vector((0, 0, -1))
TALL, LOWEST, STEP = 1.6, .32, .27          # 人高；比这更矮的坎能迈过去；相邻两格的高差上限
SLOPE = math.cos(math.radians(46))
RING = [Vector((math.cos(a), math.sin(a), 0)) for a in np.linspace(0, 2 * math.pi, 25)[:-1]]


def b3(p):
    """Unity 坐标 -> Blender 坐标。"""
    return (p[0], p[2], p[1])


class Nav:
    def __init__(s, V, F):
        V, F = np.asarray(V, float), np.asarray(F, int)
        n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
        L = np.linalg.norm(n, axis=1)
        F, n = F[L > 1e-10], (n / np.maximum(L, 1e-12)[:, None])[L > 1e-10]
        P = V.tolist()
        s.all = BVHTree.FromPolygons(P, F.tolist())
        s.wall = BVHTree.FromPolygons(P, F[n[:, 2] <= SLOPE].tolist())           # 站不上去的面：墙、柜子侧面、底面
        s.lo, s.hi = V.min(0), V.max(0)
        s.memo = {}

    def floors(s, x, y):
        """这一竖线上所有能站的面，从高到低。"""
        out, z = [], float(s.hi[2]) + 1
        for _ in range(24):
            p, n, _, _ = s.all.ray_cast(Vector((x, y, z)), DOWN)
            if p is None:
                break
            if n.z > SLOPE and (not out or out[-1] - p.z > .02):
                out.append(p.z)
            z = p.z - 1e-4
        return out

    def ground(s, p, up=.35, down=.6):
        """点 p 附近的落脚面高度，没有就是 None。"""
        c = [h for h in s.floors(p[0], p[1]) if -down <= h - p[2] <= up]
        return min(c, key=lambda h: abs(h - p[2])) if c else None

    def fits(s, x, y, h, r):
        """半径 r 的人站在这儿碰不碰东西；膝盖以下的矮坎（讲台边、门槛）能迈，不算。"""
        for z in (.36, .75, 1.15, 1.55, .55, .95, 1.35):
            o = Vector((x, y, h + z))
            p = s.wall.find_nearest(o, r)[0]
            if p is None:
                continue
            if p.z >= h + LOWEST - .02:
                return False
            if any(s.wall.ray_cast(o, d, r)[0] is not None for d in RING):      # 最近的是矮坎，再平着扫一圈
                return False
        return True

    def clear(s, x, y, h, far=1.5):
        """到最近障碍的水平距离，最远看 far。"""
        best = far
        for z in np.arange(LOWEST, TALL, .08):
            p = s.wall.find_nearest(Vector((x, y, h + z)), best + .05)[0]
            if p is not None and h + LOWEST - .02 <= p.z <= h + TALL:
                best = min(best, math.hypot(p.x - x, p.y - y))
        return best

    def line(s, a, b, gap=.1):
        """沿 a→b 走一遍：返回 (最窄处的净半径, 离地最多差多少)；中途没地的话差值是 9。"""
        a, b = np.array(a, float), np.array(b, float)
        n = max(2, int(math.dist(a, b) / gap) + 1)
        r, dz = 9.0, 0.0
        for t in np.linspace(0, 1, n):
            p = a + (b - a) * t
            h = s.ground(p)
            if h is None:
                return 0.0, 9.0
            r, dz = min(r, s.clear(p[0], p[1], h)), max(dz, abs(h - p[2]))
        return r, dz

    def flood(s, start, r=.4, cell=.08):
        """从出生点漫开。返回 {(i, j, 第几层): 高度} 和漏口列表。"""
        s.cell, s.r = cell, r
        s.memo = {}

        def col(i, j):
            if (i, j) not in s.memo:
                x, y = i * cell, j * cell
                s.memo[i, j] = [[h, None] for h in s.floors(x, y)]
            return s.memo[i, j]

        def ok(i, j, c):
            if c[1] is None:
                c[1] = s.fits(i * cell, j * cell, c[0], r)
            return c[1]
        i, j = round(start[0] / cell), round(start[1] / cell)
        c = [k for k, c in enumerate(col(i, j)) if abs(c[0] - start[2]) < STEP and ok(i, j, c)]
        s.seen, leaks = {}, []
        if not c:
            return s.seen, leaks
        q = deque([(i, j, c[0])])
        s.seen[i, j, c[0]] = col(i, j)[c[0]][0]
        while q:
            i, j, k = q.popleft()
            h = s.seen[i, j, k]
            for a, b in ((i + 1, j), (i - 1, j), (i, j + 1), (i, j - 1)):
                C = col(a, b)
                near = [m for m, c in enumerate(C) if abs(c[0] - h) <= STEP]
                for m in near:
                    if (a, b, m) not in s.seen and ok(a, b, C[m]):
                        s.seen[a, b, m] = C[m][0]
                        q.append((a, b, m))
                if not near and s.fits(a * cell, b * cell, h, .10):          # 前面没有同高的地，也没东西挡着
                    low = [c[0] for c in C if c[0] < h]
                    leaks.append((round(a * cell, 2), round(b * cell, 2), round(h, 2), round(h - max(low), 2) if low else None))
        return s.seen, leaks

    def reach(s, p, far=1.0):
        """离点 p 最近的、走得到的格子有多远（水平），太远返回 None。"""
        c, best = s.cell, None
        n = int(far / c) + 2
        i0, j0 = round(p[0] / c), round(p[1] / c)
        for i in range(i0 - n, i0 + n + 1):
            for j in range(j0 - n, j0 + n + 1):
                for m, (h, _) in enumerate(s.memo.get((i, j), ())):
                    if (i, j, m) in s.seen and abs(h - p[2]) < .75:
                        d = math.hypot(i * c - p[0], j * c - p[1])
                        if d <= far and (best is None or d < best):
                            best = d
        return best


def tighten(lay, nav):
    """路网每条边的宽度不超过那里真正的净宽。"""
    N = [b3(p) for p in lay['walk']['nodes']]
    for e in lay['walk']['edges']:
        r, _ = nav.line(N[e[0]], N[e[1]])
        e[2] = round(max(.4, min(e[2], math.floor((2 * r - .02) * 10 + 1e-6) / 10)), 1)
