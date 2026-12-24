"""几何工具：带倒角的方块、圆角板、弯管、旋转体、布面、叶片、书排，自带环境光遮蔽；碰撞体、路网、点位；建网格和导出。

坐标：Blender x 东、y 往屋里、z 上，和 Unity 的 (x, z, y) 对应，导出前整体绕 z 转半圈。
家具正面朝局部 -y；墙的局部坐标里屋内在 -y 一侧，x 向右。
"""
import datetime, json, math, os, random, types
from contextlib import contextmanager
from collections import defaultdict
import numpy as np
import bpy
from mathutils import Vector, Matrix, geometry
from mathutils.bvhtree import BVHTree
from spec import *

TILE = dict(Honey=1.0, Birch=1.0, Walnut=1.0, Wall=2.0, WallLilac=2.0, WallMint=2.0, Ceil=1.2, Stone=2.56, FloorWood=1.6, FloorHall=1.8, FloorLilac=1.8, FloorMint=1.8, FloorLib=1.6)
WOODS = {'Honey', 'Birch', 'Walnut'}
AX = {'l': (0, -1), 'r': (0, 1), 'f': (1, -1), 'b': (1, 1), 'd': (2, -1), 'u': (2, 1)}
NB = {0: 'lr', 1: 'fb', 2: 'du'}
PI = math.pi


def pal(m):
    """调色板颜色；'cloth:颜色' 是透光的布。"""
    return m in PAL or m.startswith('cloth:')


def unit(v):
    v = np.asarray(v, float)
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)


def rrect(x0, x1, y0, y1, r, n=4, sub=0):
    """圆角矩形的轮廓，逆时针。r 可以给四个：左下 右下 右上 左上。sub：上下两条边各加几个点，掰弯用。"""
    r = [r] * 4 if np.isscalar(r) else list(r)
    out = []
    for (cx, cy, a), q in zip(((x0, y0, 180), (x1, y0, 270), (x1, y1, 0), (x0, y1, 90)), r):
        sx, sy = (1 if cx == x0 else -1), (1 if cy == y0 else -1)
        if q <= 0:
            out.append((cx, cy))
            continue
        for i in range(n + 1):
            t = math.radians(a + 90 * i / n)
            out.append((cx + sx * q + math.cos(t) * q, cy + sy * q + math.sin(t) * q))
        if sub and (cx, cy) in ((x0, y0), (x1, y1)):
            k = r[1] if cx == x0 else r[3]
            a0, a1 = out[-1][0], (x1 - k if cx == x0 else x0 + k)
            out += [(a0 + (a1 - a0) * i / (sub + 1), cy) for i in range(1, sub + 1)]
    return out


def circle(r, n=16, cx=0, cy=0, a0=0, a1=360):
    full = abs(a1 - a0 - 360) < 1e-6
    k = n if full else n + 1
    return [(cx + math.cos(math.radians(a0 + (a1 - a0) * i / n)) * r, cy + math.sin(math.radians(a0 + (a1 - a0) * i / n)) * r) for i in range(k)]


def fillet(pts, r, k=3, closed=False):
    """把折线的拐角磨圆。r 可以是一个数或每点一个。"""
    P = [np.array(p, float) for p in pts]
    n = len(P)
    out = []
    for i in range(n):
        q = r[i] if not np.isscalar(r) else r
        if (not closed and i in (0, n - 1)) or q <= 0:
            out.append(P[i])
            continue
        a, b = P[i - 1] - P[i], P[(i + 1) % n] - P[i]
        la, lb = np.linalg.norm(a), np.linalg.norm(b)
        a, b = a / la, b / lb
        half = math.acos(max(-1, min(1, float(a @ b)))) / 2
        if half > PI / 2 - .02:
            out.append(P[i])
            continue
        d = min(q / math.tan(half), la * .49, lb * .49)
        q = d * math.tan(half)
        c = P[i] + unit(a + b) * (q / math.sin(half))
        s, e = P[i] + a * d - c, P[i] + b * d - c
        w = math.acos(max(-1, min(1, float(s @ e) / (q * q))))
        for j in range(k + 1):
            t = j / k
            out.append(c + (s * math.sin((1 - t) * w) + e * math.sin(t * w)) / math.sin(w))
    return [tuple(p) for p in out]


def arc3(c, r, a0, a1, n, plane='xz'):
    """平面里的一段圆弧上的点。"""
    i, j = {'xy': (0, 1), 'xz': (0, 2), 'yz': (1, 2)}[plane]
    out = []
    for k in range(n + 1):
        t = math.radians(a0 + (a1 - a0) * k / n)
        p = list(c)
        p[i] += math.cos(t) * r
        p[j] += math.sin(t) * r
        out.append(tuple(p))
    return out


def comb_fill(q):
    """凸轮廓沿 x 一条条地填。以后要弯的板子用它，不会冒出三点一线的碎三角。"""
    n, x, y = len(q), np.round(q[:, 0], 6), q[:, 1]
    l, r = min(range(n), key=lambda i: (x[i], y[i])), max(range(n), key=lambda i: (x[i], -y[i]))
    A, B = [(l + i) % n for i in range((r - l) % n + 1)], [(l - i) % n for i in range((l - r) % n + 1)]      # 下边、上边，都从左到右
    i = j = 0
    out = []
    while i < len(A) - 1 or j < len(B) - 1:
        if j == len(B) - 1 or (i < len(A) - 1 and x[A[i + 1]] <= x[B[j + 1]]):
            t, i = (A[i], A[i + 1], B[j]), i + 1
        else:
            t, j = (A[i], B[j + 1], B[j]), j + 1
        if len(set(t)) == 3:
            out.append(t)
    return out


class Kit:
    def __init__(s, room):
        s.room = room
        s.R = random.Random(f'{SEED}/{room}')
        s.M, s.stack = np.eye(4), []
        s.cur, s.label, s.occ, s.rmin, s.defs = 'V_0_0', '-', True, .58, []
        s.q, s.bq = 1.0, 1.0                      # 省面：圆的东西分几段、书几本算一组
        s.pivots, s.parts, s.patches = {}, [], []
        s.cols = defaultdict(list)                # 碰撞体：对象名 -> [(顶点, 三角)]
        s.colpivot = {}
        s.lay = dict(key=room, version=1, spawns=[], doors=[], spots=[], stands=[], walk=dict(nodes=[], edges=[]), props=[], lamps=[], sounds=[], movers=[], areas=[])
        s.names = {}

    # ------------------------------------------------------------ 坐标
    @contextmanager
    def at(s, x=0, y=0, z=0, rz=0, rx=0, ry=0, k=1):
        s.stack.append(s.M)
        M = Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(rz), 4, 'Z') @ Matrix.Rotation(math.radians(rx), 4, 'X') @ Matrix.Rotation(math.radians(ry), 4, 'Y') @ Matrix.Scale(k, 4)
        s.M = s.M @ np.array(M)
        try:
            yield s
        finally:
            s.M = s.stack.pop()

    @contextmanager
    def into(s, name, pivot=None):
        """后面的几何放进另一个对象；pivot 是当前坐标系里的转轴点。"""
        old, s.cur = s.cur, name
        if pivot is not None:
            s.pivots[name] = s.world(pivot)
        try:
            yield s
        finally:
            s.cur = old

    @contextmanager
    def warp(s, fn):
        """里面的几何先过一遍变形函数 fn((n,3)) -> (n,3)，在当时的局部坐标里。"""
        s.defs.append(fn)
        try:
            yield s
        finally:
            s.defs.pop()

    @contextmanager
    def thin(s):
        """里面的几何不挡别人的光：线脚、海报这类薄片。"""
        old, s.occ = s.occ, False
        try:
            yield s
        finally:
            s.occ = old

    @contextmanager
    def lit(s, r=.88):
        """里面的几何最暗也有 r 这么亮：带灯的陈列柜、楼梯底这类地方。"""
        old, s.rmin = s.rmin, r
        try:
            yield s
        finally:
            s.rmin = old

    @contextmanager
    def tag(s, name):
        old, s.label = s.label, name
        try:
            yield s
        finally:
            s.label = old

    def world(s, p):
        return tuple(float(v) for v in (s.M @ np.array((*p, 1.0)))[:3])

    def wdir(s, d):
        return unit(s.M[:3, :3] @ np.asarray(d, float))

    def yaw(s, d=(0, -1, 0)):
        """局部方向 -> Unity 的 yaw（0 朝 +z 也就是 Blender +y，90 朝 +x）。"""
        w = s.wdir(d)
        return round(math.degrees(math.atan2(w[0], w[1])) % 360, 1)

    # ------------------------------------------------------------ 出面
    def emit(s, V, F, mat, N, UV=None, t=None, grain=None, sway=None, rand=None, r=None, off=None):
        V, N = np.asarray(V, float).reshape(-1, 3), unit(np.asarray(N, float).reshape(-1, 3))
        F = np.asarray(F, int).reshape(-1, 3)
        n = len(V)
        t, sway, r = (v if v is None or np.isscalar(v) else np.ravel(v) for v in (t, sway, r))
        name, uv = s.resolve(mat, V, N, UV, t, grain, off)
        for fn in reversed(s.defs):
            a, b, c = ((fn(V + e) - fn(V - e)) / 2e-4 for e in np.eye(3) * 1e-4)
            N = unit(N[:, :1] * np.cross(b, c) + N[:, 1:2] * np.cross(c, a) + N[:, 2:] * np.cross(a, b))
            V = fn(V)
        A = s.M[:3, :3]
        W = V @ A.T + s.M[:3, 3]
        NW = unit(N @ np.linalg.inv(A))
        g = np.cross(W[F[:, 1]] - W[F[:, 0]], W[F[:, 2]] - W[F[:, 0]])
        keep = np.linalg.norm(g, axis=1) > 1e-10
        F, g = F[keep], g[keep]
        flip = (g * NW[F].sum(1)).sum(1) < 0
        F[flip] = F[flip][:, ::-1]
        if rand is None:
            rand = s.R.random() if name in ('M_Lamp', 'M_Sign', 'M_Glass') else 0
        s.parts.append(dict(obj=s.cur, mat=name, V=W, F=F, N=NW, UV=uv, G=np.zeros(n) if sway is None else np.broadcast_to(np.asarray(sway, float), (n,)).copy(), B=np.full(n, rand), R=None if r is None else np.broadcast_to(np.asarray(r, float), (n,)).copy(), tag=s.label, occ=s.occ, rmin=s.rmin))
        return s.parts[-1]

    def resolve(s, mat, V, N, UV, t, grain, off):
        n = len(V)
        if pal(mat):
            if t is None:
                z = V[:, 2]
                lo, hi = z.min(), z.max()
                t = .68 + ((z - lo) / (hi - lo) - .5) * .32 if hi - lo > 1e-6 else np.full(n, .72)
            t = np.clip(np.broadcast_to(np.asarray(t, float), (n,)), 0, 1)
            i = PAL_KEYS.index(mat.split(':')[-1])
            c, rw, m = i % PAL_N, i // PAL_N, .14
            return 'M_Cloth' if ':' in mat else 'M_Paint', np.stack([np.full(n, (c + .5) / PAL_N), 1 - (rw + 1 - m - (1 - 2 * m) * t) / PAL_N], -1)
        if ':' in mat:
            k, nm = mat.split(':')
            rect, name = {'print': lambda: (print_uv(s.room, nm)[0], 'M_Print_' + s.room), 'sign': lambda: (sign_uv(nm), 'M_Sign'), 'leaf': lambda: (leaf_uv(nm), 'M_Leaf')}[k]()
            UV = np.full((n, 2), .5) if UV is None else np.asarray(UV, float).reshape(-1, 2)
            return name, np.stack([rect[0] + (rect[2] - rect[0]) * UV[:, 0], rect[1] + (rect[3] - rect[1]) * UV[:, 1]], -1)
        name = 'M_' + mat
        assert name in MATS, mat
        if mat not in TILE:                                             # 书、远景、玻璃、灯：UV 直接给，或者用不到
            return name, np.zeros((n, 2)) + .5 if UV is None else np.asarray(UV, float).reshape(-1, 2)
        if UV is None:
            if mat in WOODS:
                g = {'x': 0, 'y': 1, 'z': 2}[grain] if grain else int(np.argmax(np.ptp(V, 0)))
                a, b = [i for i in range(3) if i != g]
                side = np.abs(N[:, g]) < .7
                UV = np.stack([np.where(side, V[:, g], V[:, b]), np.where(side, V[:, a] + V[:, b], V[:, a])], -1)
            else:
                k = np.argmax(np.abs(N), 1)
                UV = np.stack([np.where(k == 0, V[:, 1], V[:, 0]), np.where(k == 2, V[:, 1], V[:, 2])], -1)
        UV = np.asarray(UV, float).reshape(-1, 2) / TILE[mat]
        if mat in WOODS:
            UV = UV + (off if off is not None else (s.R.random(), s.R.random()))
        return name, UV

    # ------------------------------------------------------------ 方块
    def box(s, x0, x1, y0, y1, z0, z1, mat, b=.006, skip='', cut=None, **k):
        """倒角方块。skip 里的面不出（l r 左右，f b 前后，d u 下上），相邻的边也不倒角。cut={轴: 坐标列表} 多切几刀，给遮蔽用。"""
        lo, hi = np.array((x0, y0, z0), float), np.array((x1, y1, z1), float)
        assert (hi > lo).all(), (s.label, lo, hi)
        b = min(b, float((hi - lo).min()) * .45)
        on = {f: f not in skip for f in AX}
        cut = {'xyz'.index(a): sorted(v) for a, v in (cut or {}).items()}
        L = {}
        for ax in range(3):
            l0, l1 = lo[ax] + (b if on[NB[ax][0]] else 0), hi[ax] - (b if on[NB[ax][1]] else 0)
            L[ax] = [l0, *[c for c in cut.get(ax, ()) if l0 + 1e-3 < c < l1 - 1e-3], l1]
        V, N, F, G, c0 = [], [], [], {}, 0
        for f, (a, sg) in AX.items():
            if not on[f]:
                continue
            u, v = ((1, 2), (0, 2), (0, 1))[a]
            U, W = np.meshgrid(L[u], L[v], indexing='ij')
            P = np.zeros((U.size, 3))
            P[:, a], P[:, u], P[:, v] = hi[a] if sg > 0 else lo[a], U.ravel(), W.ravel()
            nn = np.zeros((U.size, 3))
            nn[:, a] = sg
            I = np.arange(U.size).reshape(U.shape) + c0
            G[f] = I
            c0 += U.size
            V.append(P), N.append(nn)
            F += quads(I)
        if b > 0:
            for f, g in ((p, q) for p in 'lrfb' for q in 'fbdu' if AX[p][0] < AX[q][0]):
                if on[f] and on[g]:
                    F += quads(np.stack([edge(G[f], AX[f][0], g), edge(G[g], AX[g][0], f)]))
            for p in 'lr':
                for q in 'fb':
                    for w in 'du':
                        if on[p] and on[q] and on[w]:
                            F.append((corner(G[p], 0, q, w), corner(G[q], 1, p, w), corner(G[w], 2, p, q)))
        return s.emit(np.concatenate(V), F, mat, np.concatenate(N), **k)

    def cube(s, cx, cy, z0, w, d, h, mat, b=.006, skip='d', **k):
        """按中心和底面给的方块，默认不出底面。"""
        return s.box(cx - w / 2, cx + w / 2, cy - d / 2, cy + d / 2, z0, z0 + h, mat, b, skip, **k)

    # ------------------------------------------------------------ 轮廓拉伸
    def slab(s, pts, z0, z1, mat, b=.006, bot=True, top=True, smooth=40, side=True, grain='x', holes=(), comb=False, **k):
        """把平面轮廓（逆时针）从 z0 拉到 z1，上下边倒角。"""
        P = np.array(pts, float)
        if ((P[:, 0] * np.roll(P[:, 1], -1)) - (np.roll(P[:, 0], -1) * P[:, 1])).sum() < 0:
            P = P[::-1]
        n = len(P)
        e = unit(np.roll(P, -1, 0) - P)
        en = np.stack([e[:, 1], -e[:, 0]], -1)
        pn = np.roll(en, 1, 0)
        dot = np.clip((en * pn).sum(1), -1, 1)
        mit = (en + pn) / np.maximum(1 + dot, .15)[:, None]
        sm = dot > math.cos(math.radians(smooth))
        b = min(b, (z1 - z0) * .45)
        V, N, F = [], [], []
        first, last = [], []
        cols = []
        for i in range(n):
            first.append(len(cols))
            cols.append((i, unit(en[i] + pn[i]) if sm[i] else pn[i]))
            if not sm[i]:
                cols.append((i, en[i]))
            last.append(len(cols) - 1)
        ci = np.array([c[0] for c in cols])
        cn = np.array([c[1] for c in cols])
        m = len(cols)
        zs = [z0 + (b if bot else 0), z1 - (b if top else 0)]
        if side:
            for z in zs:
                V.append(np.column_stack([P[ci], np.full(m, z)]))
                N.append(np.column_stack([cn, np.zeros(m)]))
            for i in range(n):
                a, c = last[i], first[(i + 1) % n]
                F += [(a, c, c + m), (a, c + m, a + m)]
        base = 2 * m if side else 0
        for flag, z, sg, ring in ((top, z1, 1, 1), (bot, z0, -1, 0)):
            if not flag:
                continue
            q = P - mit * (b if side else 0)
            V.append(np.column_stack([q, np.full(n, z)]))
            N.append(np.tile((0, 0, sg), (n, 1)))
            tri = comb_fill(q) if comb else geometry.tessellate_polygon([[Vector((*p, 0)) for p in q]])
            F += [(a + base, c + base, d + base) for a, c, d in tri]
            if side and b > 0:
                for i in range(n):
                    a, c, d = last[i] + ring * m, first[(i + 1) % n] + ring * m, base + (i + 1) % n
                    F += [(a, c, d), (a, d, base + i)]
            base += n
        return s.emit(np.concatenate(V), F, mat, np.concatenate(N), grain=grain, **k)

    def panel(s, pts, y0, y1, mat, b=.006, back=True, grain=None, **k):
        """竖着的板：轮廓在 (x, z) 里，前面在 y0，背面在 y1。"""
        with s.at(rx=90):
            return s.slab(pts, -y1, -y0, mat, b, bot=back, grain={'x': 'x', 'z': 'y', None: None}[grain], **k)

    def frame(s, x0, x1, z0, z1, y0, y1, w, mat, b=.005, back=False, outer=True, inner=True, **k):
        """竖着的矩形框，正面朝 -y，四角斜接。w 是框料宽，或 (左, 右, 下, 上)。"""
        wl, wr, wb, wt = (w,) * 4 if np.isscalar(w) else w
        b = min(b, .4 * min(wl, wr, wb, wt), .45 * (y1 - y0))
        sec = []                                                        # (离外沿几成宽, 加减倒角, y, 法线种类)
        if outer:
            sec += [(0, 0, y1, 'o'), (0, 0, y0 + b, 'o')]
        sec += [(0, b if outer else 0, y0, 'f'), (1, -b if inner else 0, y0, 'f')]
        if inner:
            sec += [(1, 0, y0 + b, 'i'), (1, 0, y1, 'i')]
        for side in range(4):
            V, N, UV = [], [], []
            along0 = 0 if side < 2 else 0
            for q, db, y, kind in sec:
                l, r, d, u = x0 + wl * q + db, x1 - wr * q - db, z0 + wb * q + db, z1 - wt * q - db
                a, c = (((l, d), (r, d)), ((l, u), (r, u)), ((l, d), (l, u)), ((r, d), (r, u)))[side]
                out = ((0, -1), (0, 1), (-1, 0), (1, 0))[side]
                nn = {'o': (out[0], 0, out[1]), 'i': (-out[0], 0, -out[1]), 'f': (0, -1, 0)}[kind]
                for p in (a, c):
                    V.append((p[0], y, p[1]))
                    N.append(nn)
                    al = p[0] if side < 2 else p[1]
                    UV.append((al, (p[1] if side < 2 else p[0]) + y + along0))
            I = np.arange(len(V)).reshape(-1, 2)
            s.emit(V, quads(I), mat, N, UV=UV if mat in TILE else None, **k)
            if back:
                (l, r, d, u), (l2, r2, d2, u2) = (x0, x1, z0, z1), (x0 + wl, x1 - wr, z0 + wb, z1 - wt)
                Q = (((l, d), (r, d), (r2, d2), (l2, d2)), ((l, u), (r, u), (r2, u2), (l2, u2)), ((l, d), (l, u), (l2, u2), (l2, d2)), ((r, d), (r, u), (r2, u2), (r2, d2)))[side]
                s.emit([(p[0], y1, p[1]) for p in Q], [(0, 1, 2), (0, 2, 3)], mat, [(0, 1, 0)] * 4, UV=[(p[0], p[1]) for p in Q] if mat in TILE else None, **k)

    # ------------------------------------------------------------ 弯管、旋转体
    def tube(s, path, r, mat, n=8, closed=False, caps=(True, True), **k):
        P = np.array(path, float)
        n = max(4, round(n * s.q)) if n > 4 else n
        m = len(P)
        r = np.broadcast_to(np.asarray(r, float), (m,))
        seg = unit(np.roll(P, -1, 0) - P)
        tin = np.roll(seg, 1, 0).copy()
        tout = seg.copy()
        if not closed:
            tin[0], tout[-1] = seg[0], seg[-2]
        t0 = tin[0] if not closed else tout[0]
        up = np.array((0, 0, 1.0)) if abs(t0[2]) < .9 else np.array((1.0, 0, 0))
        e1 = unit(np.cross(up, t0))
        V, N = [], []
        w = int(mat in WOODS and not closed and 'UV' not in k)               # 木头的管子：木纹顺着走，接缝处多一列点
        ang = np.arange(n + w) * 2 * PI / n + PI / n
        cur = t0
        for i in range(m):
            ti = tin[i] if (closed or i) else tout[i]
            e1 = rotate_to(e1, cur, ti)
            cur = ti
            e2 = np.cross(ti, e1)
            E = np.cos(ang)[:, None] * e1 + np.sin(ang)[:, None] * e2
            ta = unit(ti + tout[i])
            off = E - ti * ((E @ ta) / max(float(ti @ ta), .3))[:, None]
            V.append(P[i] + off * r[i])
            nn = E if float(ti @ tout[i]) > .9999 else unit(E + np.array([rotate_to(q, ti, tout[i]) for q in E]))
            N.append(nn)
            e1 = rotate_to(e1, ti, tout[i])
            cur = tout[i]
        I = np.arange(m * (n + w)).reshape(m, n + w)
        if not w:
            I = np.concatenate([I, I[:, :1]], 1)
        if closed:
            # 收口处的起始角可能错开，找最近的一格接上
            d = np.linalg.norm(V[0] - V[-1][:1] - (P[0] - P[-1]), axis=1)
            I = np.concatenate([I, np.roll(np.arange(n), -int(np.argmin(d)))[np.r_[0:n, 0]][None]], 0)
        F = quads(I)
        V, N = np.concatenate(V), np.concatenate(N)
        if 't' not in k:
            k['t'] = .62 + .28 * N[:, 2]
        if w:
            L = np.concatenate([[0], np.cumsum(np.linalg.norm(P[1:] - P[:-1], axis=1))])
            k['UV'] = np.column_stack([np.repeat(L, n + 1), np.tile((ang - ang[0]) * r.mean(), m)])
        if not closed:
            for c, i, sg in ((caps[0], 0, -1), (caps[1], m - 1, 1)):
                if c:
                    b0 = len(V)
                    V = np.concatenate([V, V[i * (n + w):i * (n + w) + n]])
                    if w:
                        k['UV'] = np.concatenate([k['UV'], np.column_stack([np.cos(ang[:n]), np.sin(ang[:n])]) * r[i]])
                    N = np.concatenate([N, np.tile((tin if sg < 0 else tout)[i] * sg if i else tout[0] * sg, (n, 1))])
                    F += [(b0, b0 + j, b0 + j + 1) for j in range(1, n - 1)]
                    if not np.isscalar(k['t']):
                        k['t'] = np.concatenate([k['t'], np.full(n, .6)])
        return s.emit(V, F, mat, N, **k)

    def lathe(s, prof, mat, n=16, smooth=45, a0=0.0, a1=360.0, wrap=False, **k):
        """绕 z 轴的旋转体。prof 从下到上 [(半径, 高)]，外侧在行进方向的右手边。"""
        P = np.array(prof, float)
        if smooth > 12:
            n = max(5, round(n * s.q))
        d = unit(P[1:] - P[:-1])
        sn = np.stack([d[:, 1], -d[:, 0]], -1)
        rows, link = [], []
        for i in range(len(P)):
            if i == 0 or i == len(P) - 1:
                rows.append((P[i], sn[min(i, len(sn) - 1)]))
                link.append((len(rows) - 1,) * 2)
            elif sn[i - 1] @ sn[i] > math.cos(math.radians(smooth)):
                rows.append((P[i], unit(sn[i - 1] + sn[i])))
                link.append((len(rows) - 1,) * 2)
            else:
                rows += [(P[i], sn[i - 1]), (P[i], sn[i])]
                link.append((len(rows) - 2, len(rows) - 1))
        full = abs(a1 - a0 - 360) < 1e-6
        ang = np.radians(np.linspace(a0, a1, n + 1))
        C, S = np.cos(ang), np.sin(ang)
        if full:
            C[-1], S[-1] = C[0], S[0]
        V = np.array([[(p[0] * c, p[0] * q, p[1]) for c, q in zip(C, S)] for p, _ in rows]).reshape(-1, 3)
        N = np.array([[(m[0] * c, m[0] * q, m[1]) for c, q in zip(C, S)] for _, m in rows]).reshape(-1, 3)
        I = np.arange(len(rows) * (n + 1)).reshape(len(rows), n + 1)
        F = []
        for i in range(len(P) - 1):
            F += quads(np.stack([I[link[i][1]], I[link[i + 1][0]]]))
        if wrap:
            L = np.concatenate([[0], np.cumsum(np.linalg.norm(P[1:] - P[:-1], axis=1))])
            L = L / L[-1]
            vv = []
            for i, (a, b) in enumerate(link):
                vv += [L[i]] * (1 if a == b else 2)
            k['UV'] = np.array([[(j / n, v) for j in range(n + 1)] for v in vv]).reshape(-1, 2)
        elif pal(mat) and 't' not in k:
            z = V[:, 2]
            h = max(np.ptp(z), 1e-6)
            k['t'] = .60 + .20 * N[:, 2] + .24 * ((z - z.min()) / h - .4)
        elif mat in TILE and 'UV' not in k:
            w = np.linalg.norm(P[1:] - P[:-1], axis=1)                     # 平的圈按平面贴，立着的沿轮廓展开，一圈的长度按平均半径算
            L, up = np.concatenate([[0], np.cumsum(w)]), abs(sn[:, 1]) <= .75
            rm = float((w * (P[1:, 0] + P[:-1, 0]) / 2)[up].sum() / w[up].sum()) if up.any() else 0
            at = [L[i] for i, (a, b) in enumerate(link) for _ in range(b - a + 1)]
            k['UV'] = np.array([[(p[0] * c, p[0] * q) if abs(m[1]) > .75 else (z, a * rm) for a, c, q in zip(ang, C, S)] for (p, m), z in zip(rows, at)]).reshape(-1, 2)
        return s.emit(V, F, mat, N, **k)

    def cyl(s, r, z0, z1, mat, n=14, r2=None, b=.004, bot=False, top=True, **k):
        r2 = r if r2 is None else r2
        b = min(b, r * .4, r2 * .4, (z1 - z0) * .4)
        p = ([(0, z0), (r - b, z0), (r, z0 + b)] if bot else [(r, z0)]) + ([(r2, z1 - b), (r2 - b, z1), (0, z1)] if top else [(r2, z1)])
        return s.lathe(p, mat, n, smooth=50 if b else 30, **k)

    # ------------------------------------------------------------ 曲面
    def surf(s, P, mat, closed=False, both=False, thick=0.0, caps=False, N=None, **k):
        """网格面 P (行, 列, 3)。closed：列首尾相接。both：背面再出一层，往回缩 thick。"""
        P = np.asarray(P, float)
        m, n = P.shape[:2]
        if N is None:
            du = np.gradient(P, axis=0)
            if closed:
                dv = (np.roll(P, -1, 1) - np.roll(P, 1, 1)) / 2
            else:
                dv = np.gradient(P, axis=1)
            N = unit(np.cross(dv, du))
        I = np.arange(m * n).reshape(m, n)
        if closed:
            I = np.concatenate([I, I[:, :1]], 1)
        F = quads(I)
        V, NN = P.reshape(-1, 3), N.reshape(-1, 3)
        if both:
            q = len(V)
            V, NN = np.concatenate([V, V - NN * thick]), np.concatenate([NN, -NN])
            F = F + [(a + q, c + q, b + q) for a, b, c in F]
            for key in ('t', 'sway', 'r'):
                if key in k and not np.isscalar(k[key]) and k[key] is not None:
                    k[key] = np.concatenate([np.ravel(k[key])] * 2)
            if k.get('UV') is not None:
                k['UV'] = np.concatenate([np.reshape(k['UV'], (-1, 2))] * 2)
        elif caps:
            for i, sg in ((0, -1), (m - 1, 1)):
                b0 = len(V)
                c = P[i]
                nn = unit(np.cross(c[1] - c[0], c[2] - c[1]))
                nn = nn * (1 if nn @ (P[i] - P[1 if i == 0 else m - 2]).mean(0) > 0 else -1)
                V, NN = np.concatenate([V, c]), np.concatenate([NN, np.tile(nn, (n, 1))])
                F += [(b0, b0 + j, b0 + j + 1) for j in range(1, n - 1)]
        if pal(mat) and 't' not in k:
            z = V[:, 2]
            k['t'] = .60 + .20 * NN[:, 2] + .24 * ((z - z.min()) / max(np.ptp(z), 1e-6) - .4)
        return s.emit(V, F, mat, NN, **k)

    def puff(s, w, d, h, mat, e=.45, nu=16, nv=8, z=0, lo=-90, squash=None, **k):
        """鼓鼓的软垫：超椭球，中心在底面中点。e 越小越方。lo 是从多低的纬度开始。"""
        def p(c, q):
            return 0.0 if abs(c) < 1e-9 else math.copysign(abs(c) ** q, c)
        nu, nv = max(8, round(nu * s.q)), max(4, round(nv * s.q))
        P = []
        for i in range(nv + 1):
            f = math.radians(lo + (90 - lo) * i / nv)
            row = []
            for j in range(nu):
                t = 2 * PI * (j + .5) / nu
                row.append((w / 2 * p(math.cos(f), e) * p(math.cos(t), e), d / 2 * p(math.cos(f), e) * p(math.sin(t), e), z + h / 2 + h / 2 * p(math.sin(f), min(1, e * 1.8))))
            P.append(row)
        P = np.array(P)
        if squash is not None:
            P = squash(P)
        N = P - np.array((0, 0, z + h / 2))
        N = unit(np.sign(N) * (np.abs(N) / np.array((w / 2, d / 2, h / 2))) ** (min(4, 2 / e) - 1) / np.array((w, d, h)))
        N[-1] = (0, 0, 1)
        if lo == -90:
            N[0] = (0, 0, -1)
        return s.surf(P, mat, closed=True, N=N, **k)

    def soft(s, x0, x1, y0, y1, z0, z1, r, mat, k=2, fat=0.0, skip=False, **kw):
        """圆角都磨过的软方块：坐垫、沙发身。r 是圆角半径，或 (rx, ry, rz)。fat：几个大面往外鼓多少。"""
        c, hf = np.array([(x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2]), np.array([(x1 - x0) / 2, (y1 - y0) / 2, (z1 - z0) / 2])
        r = np.minimum(np.broadcast_to(np.asarray(r, float), (3,)), hf * .98)
        k = max(1, k - 1) if s.q < .9 else k
        la = np.radians(np.concatenate([np.linspace(-90, 0, k + 1), np.linspace(0, 90, k + 1)]))
        lo = np.radians(np.concatenate([np.linspace(90 * q, 90 * q + 90, k + 1) for q in range(4)]))
        sg = np.concatenate([np.full(k + 1, -1), np.full(k + 1, 1)])
        sx, sy = np.repeat([1, -1, -1, 1], k + 1), np.repeat([1, 1, -1, -1], k + 1)
        P, N = np.zeros((len(la), len(lo), 3)), np.zeros((len(la), len(lo), 3))
        for i, a in enumerate(la):
            n = np.stack([math.cos(a) * np.cos(lo), math.cos(a) * np.sin(lo), np.full(len(lo), math.sin(a))], -1)
            S = np.stack([sx, sy, np.full(len(lo), sg[i])], -1)
            P[i], N[i] = c + S * (hf - r) + n * r, n / r
        if fat:
            q = (P - c) / hf
            b = np.stack([(1 - q[..., 1] ** 2) * (1 - q[..., 2] ** 2), (1 - q[..., 0] ** 2) * (1 - q[..., 2] ** 2), (1 - q[..., 0] ** 2) * (1 - q[..., 1] ** 2)], -1)
            P = P + np.sign(q) * np.clip(b, 0, 1) * fat * (np.abs(q) > .9)
        s.surf(P, mat, closed=True, N=unit(N), **kw)
        if not skip:                                                   # 顶面和底面中间那块
            m = 4 * (k + 1)
            for i, z in ((0, -1), (len(la) - 1, 1)):
                Q = P[i][[0, k + 1, 2 * k + 2, 3 * k + 3]]
                if np.ptp(Q[:, 0]) > 1e-4 and np.ptp(Q[:, 1]) > 1e-4:
                    s.emit(Q, [(0, 1, 2), (0, 2, 3)], mat, [(0, 0, z)] * 4, **({} if not pal(mat) else dict(t=.80 if z > 0 else .4)))

    def quad(s, a, b, c, d, mat, uv=((0, 0), (1, 0), (1, 1), (0, 1)), n=None, **k):
        """四边形，a b c d 逆时针；uv 默认铺满。"""
        P = np.array((a, b, c, d), float)
        n = unit(np.cross(P[1] - P[0], P[3] - P[0])) if n is None else n
        return s.emit(P, [(0, 1, 2), (0, 2, 3)], mat, np.tile(n, (4, 1)), UV=None if pal(mat) or mat in TILE else uv, **k)

    # ------------------------------------------------------------ 印刷品
    def size(s, name):
        return PRINTS[s.room][name][:2]

    def art(s, name, x=0, z=0, y=0, w=None, h=None, **k):
        """贴在竖面上的印刷品，(x, z) 是中心，朝 -y。返回 (宽, 高)。"""
        pw, ph = s.size(name)
        w, h = (w or (pw * h / ph if h else pw)), (h or (ph * w / pw if w else ph))
        s.quad((x - w / 2, y, z - h / 2), (x + w / 2, y, z - h / 2), (x + w / 2, y, z + h / 2), (x - w / 2, y, z + h / 2), 'print:' + name, **k)
        return w, h

    def paper(s, name, x, z, y=0, rot=0, w=None, curl=.012, pins=None, tape=None):
        """贴在墙上的纸：下边微微翘起，有厚度感的一层影子靠遮蔽，不另画。pins 图钉颜色，tape 胶带颜色。"""
        pw, ph = s.size(name)
        h = ph * (w / pw) if w else ph
        w = w or pw
        with s.at(x, y, z, ry=rot), s.thin():
            Y = [-.004, -.006, -.006 - curl]
            Z = [h / 2, -h * .18, -h / 2]
            P = [[(-w / 2, yy, zz), (w / 2, yy, zz)] for yy, zz in zip(Y, Z)]
            s.surf(P[::-1], 'print:' + name, UV=[(u, (zz + h / 2) / h) for zz in Z[::-1] for u in (0, 1)])
            for sx in (-1, 1):
                if pins:
                    with s.at(sx * (w / 2 - .022), -.005, h / 2 - .022, rx=90):
                        s.lathe([(.009, 0), (.009, .004), (.0055, .007), (.0065, .013), (0, .014)], pins if isinstance(pins, str) else s.R.choice(pins), n=6)
                if tape:
                    with s.at(sx * (w / 2 - .01), -.0072, h / 2 - .01, ry=sx * 42):
                        s.quad((-.03, 0, -.009), (.03, 0, -.009), (.03, 0, .009), (-.03, 0, .009), tape)
        return w, h

    def framed(s, name, x, z, y=0, fw=.03, fd=.022, mat='Walnut', mount=None, w=None, mt=.04):
        """带框的画或奖状。"""
        pw, ph = s.size(name)
        h = ph * (w / pw) if w else ph
        w = w or pw
        m = mt if mount else 0
        x0, x1, z0, z1 = x - w / 2 - m, x + w / 2 + m, z - h / 2 - m, z + h / 2 + m
        with s.thin():
            s.frame(x0 - fw, x1 + fw, z0 - fw, z1 + fw, y - fd, y, fw, mat, b=.004)
            if mount:
                s.frame(x0, x1, z0, z1, y - fd * .45, y, m, mount, b=0, outer=False, inner=False)
            s.art(name, x, z, y - fd * .42, w)
        return x1 - x0 + 2 * fw, z1 - z0 + 2 * fw

    # ------------------------------------------------------------ 叶子
    def leaf(s, name, w, h, seg=2, bend=0.0, droop=0.0, r=(.72, 1.0), sway=(0, .5), cup=0.0, flip=False):
        """一片叶卡：根在原点，朝 +z 长，正面朝 -y；bend 往前弯的角度。两面都出，法线朝上偏外，两面一样亮。"""
        P, UV, V0, G = [], [], [], []
        y, z, a = 0.0, 0.0, 0.0
        for i in range(seg + 1):
            t = i / seg
            for q in ((0, 1) if not cup else (0, .5, 1)):
                P.append(((q - .5) * w, y + cup * w * (abs(q - .5) * 2) ** 2 * -1, z))
                UV.append((1 - q if flip else q, t))
                V0.append(r[0] + (r[1] - r[0]) * t)
                G.append(sway[0] + (sway[1] - sway[0]) * t)
            a += math.radians(bend) / seg
            y -= math.sin(a) * h / seg
            z += math.cos(a) * h / seg
        c = 3 if cup else 2
        I = np.arange(len(P)).reshape(seg + 1, c)
        f = quads(I)
        n = unit(np.array((0, -.25, .97)))
        name = 'leaf:' + name
        for _ in (0, 1):
            nm = np.tile(n, (len(P), 1))
            s.leafpart(P, f if _ == 0 else [(a, c2, b) for a, b, c2 in f], name, nm, UV, V0, G)

    def leafpart(s, P, F, mat, N, UV, r, sway):
        """叶片不按法线翻面：正反两面各出一次。"""
        V = np.asarray(P, float)
        name, uv = s.resolve(mat, V, N, UV, None, None, None)
        A = s.M[:3, :3]
        n = len(V)
        s.parts.append(dict(obj=s.cur, mat=name, V=V @ A.T + s.M[:3, 3], F=np.asarray(F, int), N=unit(np.asarray(N, float) @ np.linalg.inv(A)), UV=uv, G=np.asarray(sway, float), B=np.zeros(n), R=np.asarray(r, float), tag=s.label, occ=False))

    # ------------------------------------------------------------ 书
    def bookrow(s, x0, x1, y, z, rows=(0, 1, 2), h=(.19, .255), depth=.16, fine=False, gap=.12, maxh=None, top=True, group=(4, 11), loose=.06, back=False, ends=False):
        """架上的一排书，书脊在 y 朝 -y。fine：一本一本地做；否则几本一组（同高）省面，侧面只出比邻居高的那截。"""
        R = s.R
        x = x0 + R.uniform(0, .008)
        end = x1 - R.uniform(0, loose)
        maxh = maxh or 9
        group, gap = (round(group[0] * s.bq), round(group[1] * s.bq)), gap / s.bq ** 2
        out = []
        while x < end - .03:
            row = R.choice(rows)
            sp = BOOKS[row]
            lim = 1 if fine else R.randint(*group) * (3 if row == 4 else 1)
            i = R.randrange(max(1, len(sp) - max(2, lim)))
            left = end - x
            q, w = i, 0.0
            while q < len(sp) and q - i < lim and (sp[q][1] - sp[i][0]) / BOOK_PPM <= left:
                w = (sp[q][1] - sp[i][0]) / BOOK_PPM
                q += 1
            if w == 0:
                break
            hh = min(R.uniform(*h), maxh)
            if row == 5:
                hh = min(.30, maxh)
            out.append((x, x + w, hh, R.uniform(0, .018) if fine else 0, (row, sp[i][0], sp[q - 1][1])))
            x += w + .0008
            if not fine and R.random() < gap and x < end - .16:         # 一本斜靠着的
                a = R.uniform(8, 17)
                j = R.randrange(len(sp) - 1)
                bw = (sp[j][1] - sp[j][0]) / BOOK_PPM
                bh = min(R.uniform(*h), maxh * .97)
                ox = x + bh * math.sin(math.radians(a)) + .002
                with s.at(ox, 0, z + .0005, ry=-a):
                    s.book_block(0, bw, y + .006, 0, bh, depth - .01, (row, *sp[j]), back=back)
                x = ox + bw * math.cos(math.radians(a)) + .05
                out.append(None)
        for i, b in enumerate(out):
            if b:
                p, n = out[i - 1] if i else None, out[i + 1] if i + 1 < len(out) else None
                lo = (0 if ends else b[2]) if i == 0 else p[2] if p and not fine else 0
                hi = n[2] if n and not fine else 0
                s.book_block(b[0], b[1], y + b[3], z, b[2], depth - b[3], b[4], lo, hi, top, back)

    def book_block(s, x0, x1, y, z, h, d, uv, lo=0.0, hi=0.0, top=True, back=False):
        """一组书：书脊、书顶，左右两侧各从 lo、hi 的高度往上露出来。back：背后看得见的（桌上、推车上）也封上。"""
        u0, v0, u1, v1 = book_uv(*uv)
        F = [(0, 1, 2), (0, 2, 3)]
        V = [(x0, y, z), (x1, y, z), (x1, y, z + h), (x0, y, z + h)]
        N = [(0, -1, 0)] * 4
        U = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
        if top:
            V += [(x0, y, z + h), (x1, y, z + h), (x1, y + d, z + h), (x0, y + d, z + h)]
            N += [(0, 0, 1)] * 4
            U += [PAGES_UV] * 4
            F += [(4, 5, 6), (4, 6, 7)]
        e = 3 / BOOK_W
        if back:
            b = len(V)
            V += [(x1, y + d, z), (x0, y + d, z), (x0, y + d, z + h), (x1, y + d, z + h)]
            N += [(0, 1, 0)] * 4
            U += [PAGES_UV] * 4
            F += [(b, b + 1, b + 2), (b, b + 2, b + 3)]
        for x, sg, uu, q in ((x0, -1, u0 + e, lo), (x1, 1, u1 - e, hi)):
            if h - q > .004:
                b = len(V)
                V += [(x, y, z + q), (x, y + d, z + q), (x, y + d, z + h), (x, y, z + h)]
                N += [(sg, 0, 0)] * 4
                U += [(uu, v0 + .02), (uu, v0 + .02), (uu, v0 + .03), (uu, v0 + .03)]
                F += [(b, b + 1, b + 2), (b, b + 2, b + 3)]
        s.emit(V, F, 'Books', N, UV=U)

    def bookstack(s, n, rows=(1, 2), w=.17, d=.24, turn=8, cover=None):
        """平放的一摞书，书脊朝 -y，原点在底面中心。返回高。"""
        z = 0.0
        for i in range(n):
            row = s.R.choice(rows)
            sp = s.R.choice(BOOKS[row])
            t = (sp[1] - sp[0]) / BOOK_PPM * .72
            k = s.R.uniform(.86, 1.04)
            u0, v0, u1, v1 = book_uv(row, *sp)
            with s.at(s.R.uniform(-.006, .006), s.R.uniform(-.006, .006), z, rz=s.R.uniform(-turn, turn)):
                a, b = d * k / 2, w * k / 2
                V = [(-a, -b, 0), (a, -b, 0), (a, -b, t), (-a, -b, t)]
                U = [(u1, v1), (u1, v0), (u0, v0), (u0, v1)]
                s.emit(V, [(0, 1, 2), (0, 2, 3)], 'Books', [(0, -1, 0)] * 4, UV=U)
                e = 3 / BOOK_W
                cu = (u0 + e, v0 + .02)
                V, N, F = [(-a, -b, t), (a, -b, t), (a, b, t), (-a, b, t)], [(0, 0, 1)] * 4, [(0, 1, 2), (0, 2, 3)]
                U = [cu] * 4
                for x, sg in ((-a, -1), (a, 1)):
                    q = len(V)
                    V += [(x, -b, 0), (x, b, 0), (x, b, t), (x, -b, t)]
                    N += [(sg, 0, 0)] * 4
                    U += [PAGES_UV] * 4
                    F += [(q, q + 1, q + 2), (q, q + 2, q + 3)]
                q = len(V)
                V += [(-a, b, 0), (a, b, 0), (a, b, t), (-a, b, t)]
                N += [(0, 1, 0)] * 4
                U += [PAGES_UV] * 4
                F += [(q, q + 1, q + 2), (q, q + 2, q + 3)]
                s.emit(V, F, 'Books', N, UV=U)
            z += t + .0006
        if cover:
            pw, ph = s.size(cover)
            with s.at(z=z, rz=s.R.uniform(-turn, turn)):
                s.box(-ph / 2, ph / 2, -pw / 2, pw / 2, 0, .012, 'paper', b=.002, skip='du')
                s.quad((-ph / 2, pw / 2, .0125), (-ph / 2, -pw / 2, .0125), (ph / 2, -pw / 2, .0125), (ph / 2, pw / 2, .0125), 'print:' + cover, uv=((1, 0), (0, 0), (0, 1), (1, 1)))
            z += .013
        return z

    def flat(s, name, x, y, z, rz=0, w=None, thick=.0):
        """平放在桌面上的纸或本子，读的人在 -y 一侧。"""
        pw, ph = s.size(name)
        h = ph * (w / pw) if w else ph
        w = w or pw
        with s.at(x, y, z, rz=rz):
            if thick:
                s.box(-w / 2, w / 2, -h / 2, h / 2, 0, thick, 'paper', b=.0015, skip='du')
            s.quad((-w / 2, -h / 2, thick + .0015), (w / 2, -h / 2, thick + .0015), (w / 2, h / 2, thick + .0015), (-w / 2, h / 2, thick + .0015), 'print:' + name)
        return w, h

    # ------------------------------------------------------------ 大平面（墙、地、顶），带孔，遮蔽自适应加密
    def patch(s, O, U, V, w, h, mat, holes=(), tol=.03, step=.1, cap=900, uv0=(0, 0), dist=.9, floor=.60, t=None):
        O, U, V = np.array(s.world(O)), s.wdir(U), s.wdir(V)
        hs = []
        for a0, a1, b0, b1 in holes:
            a0, a1, b0, b1 = max(a0, 0), min(a1, w), max(b0, 0), min(b1, h)
            if a1 - a0 > 1e-4 and b1 - b0 > 1e-4:
                hs.append((a0, a1, b0, b1))
        s.patches.append(dict(O=O, U=U, V=V, N=np.cross(U, V), w=w, h=h, mat=mat, holes=hs, tol=tol, step=step, cap=cap, uv0=uv0, obj=s.cur, tag=s.label, dist=dist, floor=floor, t=t))

    # ------------------------------------------------------------ 碰撞体
    def solid(s, x0, x1, y0, y1, z0, z1, name='C_static'):
        P = [s.world((x, y, z)) for z in (z0, z1) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]
        F = [(0, 2, 1), (0, 3, 2), (4, 5, 6), (4, 6, 7)] + [f for i in range(4) for f in ((i, (i + 1) % 4, (i + 1) % 4 + 4), (i, (i + 1) % 4 + 4, i + 4))]
        s.cols[name].append((np.array(P), np.array(F)))

    def hull(s, base, z0, z1, name='C_static'):
        """平面轮廓拉起来的碰撞体。z0、z1 可以每点一个（做斜坡）。"""
        n = len(base)
        z0 = np.broadcast_to(np.asarray(z0, float), (n,))
        z1 = np.broadcast_to(np.asarray(z1, float), (n,))
        P = [s.world((x, y, z)) for (x, y), z in zip(base, z0)] + [s.world((x, y, z)) for (x, y), z in zip(base, z1)]
        F = [(0, i + 1, i) for i in range(1, n - 1)] + [(n, n + i, n + i + 1) for i in range(1, n - 1)]
        F += [f for i in range(n) for f in ((i, (i + 1) % n, (i + 1) % n + n), (i, (i + 1) % n + n, i + n))]
        s.cols[name].append((np.array(P), np.array(F)))

    # ------------------------------------------------------------ 点位
    def u3(s, p):
        w = s.world(p)
        return [round(w[0], 3), round(w[2], 3), round(w[1], 3)]

    def spot(s, id, kind, name, p, face=(0, -1, 0), **k):
        s.lay['spots'].append(dict(id=id, kind=kind, name=name, pos=s.u3(p), yaw=s.yaw(face), **k))

    def spawn(s, id, p, face):
        s.lay['spawns'].append(dict(id=id, pos=s.u3(p), yaw=s.yaw(face)))

    def door(s, id, name, p, face, width):
        s.lay['doors'].append(dict(id=id, name=name, pos=s.u3(p), yaw=s.yaw(face), width=width))

    def stand(s, p, face, pose='stand', who='student'):
        s.lay['stands'].append(dict(pos=s.u3(p), yaw=s.yaw(face), pose=pose, who=who))

    def lamp(s, p, color='#FFF1D6', range=5.0):
        s.lay['lamps'].append(dict(pos=s.u3(p), color=color, range=range, kind='indoor'))

    def sound(s, p, radius, kind='indoor'):
        s.lay['sounds'].append(dict(kind=kind, pos=s.u3(p), radius=radius))

    def mover(s, obj, kind, axis, amount, seconds, on, collider=None):
        w = s.wdir(axis)
        a = [round(float(w[0]), 4) + 0.0, round(float(w[2]), 4) + 0.0, round(float(w[1]), 4) + 0.0]
        d = dict(object=obj, kind=kind, axis=a, amount=amount, seconds=seconds, on=on)
        if collider:
            d['collider'] = collider
        s.lay['movers'].append(d)

    def area(s, name, x0, x1, y0, y1):
        s.lay['areas'].append(dict(name=name, center=[round((x0 + x1) / 2, 2), round((y0 + y1) / 2, 2)], size=[round(x1 - x0, 2), round(y1 - y0, 2)]))

    def walk(s, nodes, edges):
        """nodes {名字: (x, y[, z])}，edges [(名字, 名字, 宽)]"""
        for k, p in nodes.items():
            s.names[k] = len(s.lay['walk']['nodes'])
            s.lay['walk']['nodes'].append(s.u3((p[0], p[1], p[2] if len(p) > 2 else 0)))
        for a, b, w in edges:
            s.lay['walk']['edges'].append([s.names[a], s.names[b], w])

    # ------------------------------------------------------------ 环境光遮蔽
    def bake(s, rays=36):
        """收尾：建射线树，给每个顶点算遮蔽，把大平面按遮蔽的变化切细。返回 {对象: {材质: 数组}}"""
        V, F, c = [], [], 0
        for p in s.parts:
            if p['mat'] in ('M_Glass', 'M_Leaf', 'M_View') or not p['occ']:
                continue
            V.append(p['V']), F.append(p['F'] + c)
            c += len(p['V'])
        for q in s.patches:
            P, T = rects(q['w'], q['h'], q['holes'])
            V.append(q['O'] + P[:, :1] * q['U'] + P[:, 1:] * q['V']), F.append(T + c)
            c += len(P)
        s.bvh = BVHTree.FromPolygons(np.concatenate(V).tolist(), np.concatenate(F).tolist())
        for q in s.patches:
            s.adapt(q, rays)
        todo = [p for p in s.parts if p['R'] is None and p['mat'] not in ('M_Glass', 'M_View', 'M_Lamp')]
        P, N = [], []
        for p in todo:
            C = p['V'][p['F']].mean(1)
            acc, cnt = np.zeros_like(p['V']), np.zeros(len(p['V']))
            for j in range(3):
                np.add.at(acc, p['F'][:, j], C)
                np.add.at(cnt, p['F'][:, j], 1)
            d = acc / np.maximum(cnt, 1)[:, None] - p['V']
            d -= p['N'] * (d * p['N']).sum(1, keepdims=True)
            L = np.linalg.norm(d, axis=1, keepdims=True)
            P.append(p['V'] + d / np.maximum(L, 1e-9) * np.minimum(.03, L * .3) + p['N'] * .003), N.append(p['N'])
        if todo:
            A = s.occl(np.concatenate(P), np.concatenate(N), rays)
            c = 0
            for p in todo:
                p['R'] = np.clip(A[c:c + len(p['V'])], p['rmin'], 1)
                c += len(p['V'])
        for p in s.parts:
            if p['R'] is None:
                p['R'] = np.ones(len(p['V']))

    def occl(s, P, N, rays, dist=.8, k=.50):
        i = np.arange(rays)
        rr, ph = np.sqrt((i + .5) / rays), i * 2.399963
        H = np.stack([rr * np.cos(ph), rr * np.sin(ph), np.sqrt(1 - rr * rr)], -1)
        key = np.round(np.hstack([P * 400, N * 40])).astype(np.int64)
        _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
        PU, NU = P[first], np.round(N[first] * 40) / 40
        _, nf, ni = np.unique(np.round(NU * 40).astype(np.int64), axis=0, return_index=True, return_inverse=True)
        ni = ni.ravel()
        NN = unit(NU[nf])
        ref = np.where(np.abs(NN[:, 2:]) < .9, (0, 0, 1.0), (1.0, 0, 0))
        T = unit(np.cross(ref, NN))
        B = np.cross(NN, T)
        D = H[None, :, :1] * T[:, None] + H[None, :, 1:2] * B[:, None] + H[None, :, 2:] * NN[:, None]
        sets = {}
        rc, out = s.bvh.ray_cast, np.zeros(len(PU))
        for j, (p, q) in enumerate(zip(PU.tolist(), ni.tolist())):
            if q not in sets:
                sets[q] = [Vector(d) for d in D[q].tolist()]
            o, a = Vector(p), 0.0
            for d in sets[q]:
                h = rc(o, d, dist)[3]
                if h is not None:
                    a += 1 - h / dist
            out[j] = a
        return (1 - k * out / rays)[inv.ravel()]

    def adapt(s, q, rays):
        """大平面：先在密格上算遮蔽，再挑误差大的点一轮一轮加进去，最后做带孔的三角剖分。"""
        from scipy.spatial import Delaunay
        from scipy import ndimage as ndi
        w, h, st = q['w'], q['h'], q['step']
        nx, ny = max(3, int(round(w / st)) + 1), max(3, int(round(h / st)) + 1)
        X, Y = np.meshgrid(np.linspace(0, w, nx), np.linspace(0, h, ny))
        pts = np.stack([X.ravel(), Y.ravel()], -1)
        inside = np.zeros(len(pts), bool)
        for a0, a1, b0, b1 in q['holes']:
            inside |= (pts[:, 0] > a0 + 1e-6) & (pts[:, 0] < a1 - 1e-6) & (pts[:, 1] > b0 + 1e-6) & (pts[:, 1] < b1 - 1e-6)

        def light(p):
            p = p.copy()
            e = .02
            p[:, 0], p[:, 1] = np.clip(p[:, 0], e, w - e), np.clip(p[:, 1], e, h - e)
            for a0, a1, b0, b1 in q['holes']:
                m = (p[:, 0] > a0 - e) & (p[:, 0] < a1 + e) & (p[:, 1] > b0 - e) & (p[:, 1] < b1 + e)
                if m.any():
                    d = np.stack([p[m, 0] - (a0 - e), (a1 + e) - p[m, 0], p[m, 1] - (b0 - e), (b1 + e) - p[m, 1]], -1)
                    lim = np.array([a0 - e > 0, a1 + e < w, b0 - e > 0, b1 + e < h])
                    d = np.where(lim, d, 9)
                    k = d.argmin(1)
                    pm = p[m]
                    pm[:, 0] = np.where(k == 0, a0 - e, np.where(k == 1, a1 + e, pm[:, 0]))
                    pm[:, 1] = np.where(k == 2, b0 - e, np.where(k == 3, b1 + e, pm[:, 1]))
                    p[m] = pm
            W = q['O'] + p[:, :1] * q['U'] + p[:, 1:] * q['V'] + q['N'] * .003
            return s.occl(W, np.tile(q['N'], (len(W), 1)), rays, q['dist'])

        def covered(p):
            """被板子、柜子贴身盖住的点：看不见，也不该把黑漏到旁边。"""
            W, n = q['O'] + p[:, :1] * q['U'] + p[:, 1:] * q['V'] + q['N'] * .002, Vector(q['N'])
            rc = s.bvh.ray_cast
            return np.array([rc(Vector(o), n, .07)[3] is not None for o in W.tolist()], bool)
        A = np.ones(len(pts))
        A[~inside] = light(pts[~inside])
        hid = inside.copy()
        hid[~inside] = covered(pts[~inside])
        G = A.reshape(ny, nx)
        if hid.any() and not hid.all():
            G = G[tuple(ndi.distance_transform_edt(hid.reshape(ny, nx), return_distances=False, return_indices=True))]
        G = ndi.gaussian_filter(ndi.median_filter(G, 3, mode='nearest'), .6, mode='nearest')
        A = np.clip(G.ravel(), q['floor'], 1)
        ok = np.flatnonzero(~hid) if not hid.all() else np.flatnonzero(~inside)
        # 起始点：四角、孔的角、边上每隔一段
        base, edges = [], []

        def ring(a0, a1, b0, b1, gap):
            n1, n2 = max(1, int(math.ceil((a1 - a0) / gap))), max(1, int(math.ceil((b1 - b0) / gap)))
            r = [(a0 + (a1 - a0) * i / n1, b0) for i in range(n1)] + [(a1, b0 + (b1 - b0) * i / n2) for i in range(n2)] + [(a1 - (a1 - a0) * i / n1, b1) for i in range(n1)] + [(a0, b1 - (b1 - b0) * i / n2) for i in range(n2)]
            c = len(base)
            base.extend(r)
            edges.extend((c + i, c + (i + 1) % len(r)) for i in range(len(r)))
        ring(0, w, 0, h, max(1.2, max(w, h) / 12))
        for H in q['holes']:
            ring(*H, .8)
        B = np.array(base)
        bv = np.clip(light(B), q['floor'], 1)
        cb = covered(B)
        if cb.any():
            bv[cb] = A[np.clip(np.rint(B[cb, 1] / h * (ny - 1)), 0, ny - 1).astype(int) * nx + np.clip(np.rint(B[cb, 0] / w * (nx - 1)), 0, nx - 1).astype(int)]
        extra = np.zeros((0, 2))
        ev = np.zeros(0)
        for it in range(14):
            Q, val = np.concatenate([B, extra]), np.concatenate([bv, ev])
            uq, ix = np.unique(np.round(Q, 5), axis=0, return_index=True)
            val = val[ix]
            D = Delaunay(uq)
            sx = D.find_simplex(pts[ok], tol=1e-9)
            g = sx >= 0
            T = D.transform[sx[g]]
            bc = np.einsum('nij,nj->ni', T[:, :2], pts[ok][g] - T[:, 2])
            bc = np.concatenate([bc, 1 - bc.sum(1, keepdims=True)], 1)
            est = (val[D.simplices[sx[g]]] * bc).sum(1)
            err = np.abs(est - A[ok][g])
            order = np.argsort(-err)
            _, fi = np.unique(sx[g][order], return_index=True)
            pick = order[fi]
            pick = pick[err[pick] > q['tol']]
            room = q['cap'] // 2 - len(uq)
            if len(pick) == 0 or room <= 0:
                break
            pick = pick[np.argsort(-err[pick])][:room]
            ids = ok[g][pick]
            extra, ev = np.concatenate([extra, pts[ids]]), np.concatenate([ev, A[ids]])
        s.fit = getattr(s, 'fit', []) + [(round(float(np.sort(err)[-max(1, len(err) // 200)]), 3), len(uq), q['cap'], q['tag'], q['mat'], round(w, 1), round(h, 1))]
        allp = np.concatenate([B, extra])
        vs, _, fs, *_ = geometry.delaunay_2d_cdt([Vector(p) for p in allp.tolist()], edges, [], 0, 1e-5)
        P2 = np.array([tuple(v) for v in vs])
        T = np.array([f for f in fs if len(f) == 3])
        c = P2[T].mean(1)
        bad = np.zeros(len(T), bool)
        for a0, a1, b0, b1 in q['holes']:
            bad |= (c[:, 0] > a0) & (c[:, 0] < a1) & (c[:, 1] > b0) & (c[:, 1] < b1)
        T = T[~bad]
        used = np.unique(T)
        re = np.full(len(P2), -1)
        re[used] = np.arange(len(used))
        P2, T = P2[used], re[T]
        from scipy.spatial import cKDTree
        d, j = cKDTree(allp).query(P2)
        r = np.concatenate([bv, ev])[j]
        W = q['O'] + P2[:, :1] * q['U'] + P2[:, 1:] * q['V']
        N = np.tile(q['N'], (len(P2), 1))
        old, s.M, oc, ol = s.M, np.eye(4), s.cur, s.label
        s.cur, s.label = q['obj'], q['tag']
        uv = P2 + np.array(q['uv0'])
        tt = q['t'] if q['t'] is None or np.isscalar(q['t']) else q['t'][0] + (q['t'][1] - q['t'][0]) * P2[:, 1] / h
        s.emit(W, T, q['mat'], N, UV=None if pal(q['mat']) else uv, r=r, off=(0, 0), t=tt if tt is not None else .62 if pal(q['mat']) else None)
        s.M, s.cur, s.label = old, oc, ol

    # ------------------------------------------------------------ 自查
    def overlaps(s, eps=.0012):
        """找共面重叠：从每个三角的几个内点往里短短打一条线，撞到另一件同向的面就算。"""
        V, F, O, c = [], [], [], 0
        for i, p in enumerate(s.parts):
            if p['mat'] in ('M_Leaf', 'M_View'):
                continue
            V.append(p['V']), F.append(p['F'] + c), O.append(np.full(len(p['F']), i))
            c += len(p['V'])
        V, F, O = np.concatenate(V), np.concatenate(F), np.concatenate(O)
        T = V[F]
        n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])
        area = np.linalg.norm(n, axis=1) / 2
        n = unit(n)
        tree = BVHTree.FromPolygons(V.tolist(), F.tolist())
        hits = defaultdict(lambda: [0.0, None])
        for w in ((1 / 3, 1 / 3, 1 / 3), (.6, .2, .2), (.2, .6, .2), (.2, .2, .6)):
            C = (T * np.array(w)[None, :, None]).sum(1)
            for i in np.flatnonzero(area > 4e-5).tolist():
                o = C[i] + n[i] * eps
                r = tree.ray_cast(Vector(o), Vector(-n[i]), eps * 2)
                if r[2] is not None and O[r[2]] != O[i] and float(np.dot(n[r[2]], n[i])) > .98:
                    a, b = s.parts[O[i]], s.parts[O[r[2]]]
                    h = hits[tuple(sorted((a['tag'] + '/' + a['mat'], b['tag'] + '/' + b['mat'])))]
                    h[0] += area[i] / 4
                    h[1] = tuple(np.round(C[i], 3).tolist())
                    if os.environ.get('CR_WHO'):
                        h[1] += tuple(tuple(np.round(np.concatenate([q['V'].min(0), q['V'].max(0)]), 3).tolist()) for q in (a, b))
        return sorted(((round(v[0], 5), *k, v[1]) for k, v in hits.items() if v[0] > 1e-4), reverse=True)

    def counts(s):
        d = defaultdict(int)
        for p in s.parts:
            d[p['obj'], p['tag']] += len(p['F'])
        return d

    # ------------------------------------------------------------ 建 bpy 对象
    def build(s):
        """返回 (根, 网格对象, 碰撞根, 碰撞对象)。"""
        col = bpy.data.collections.new(s.room)
        bpy.context.scene.collection.children.link(col)
        root = bpy.data.objects.new(s.room, None)
        col.objects.link(root)
        groups = defaultdict(list)
        for p in s.parts:
            groups[p['obj']].append(p)
        out = []
        for name in sorted(groups):
            ps = groups[name]
            mats = sorted({p['mat'] for p in ps}, key=lambda m: list(MATS).index(m))
            assert len(mats) <= 12, (name, len(mats), mats)
            piv = np.array(s.pivots.get(name, (0, 0, 0)))
            ps = sorted(ps, key=lambda p: mats.index(p['mat']))
            V, F, N, UV, C, MI, c = [], [], [], [], [], [], 0
            for p in ps:
                V.append(p['V'] - piv), F.append(p['F'] + c), N.append(p['N']), UV.append(p['UV'])
                C.append(np.stack([p['R'], p['G'], p['B'], np.ones(len(p['V']))], -1))
                MI.append(np.full(len(p['F']), mats.index(p['mat'])))
                c += len(p['V'])
            o = mesh_object(name, np.concatenate(V), np.concatenate(F), np.concatenate(N), np.concatenate(UV), np.concatenate(C), np.concatenate(MI), mats)
            o.location = piv
            col.objects.link(o)
            o.parent = root
            out.append(o)
        croot = bpy.data.objects.new(s.room + '_col', None)
        col.objects.link(croot)
        cout = []
        for name in sorted(s.cols):
            piv = np.array(s.colpivot.get(name, (0, 0, 0)))
            V, F, c = [], [], 0
            for a, b in s.cols[name]:
                V.append(a - piv), F.append(b + c)
                c += len(a)
            me = bpy.data.meshes.new(name)
            me.from_pydata(np.concatenate(V).tolist(), [], np.concatenate(F).tolist())
            me.update()
            o = bpy.data.objects.new(name, me)
            o.location = piv
            o.hide_render = True
            o.display_type = 'WIRE'
            col.objects.link(o)
            o.parent = croot
            cout.append(o)
        return root, out, croot, cout


# ---------------------------------------------------------------- 小工具
def quads(I):
    a, b, c, d = I[:-1, :-1].ravel(), I[1:, :-1].ravel(), I[1:, 1:].ravel(), I[:-1, 1:].ravel()
    return [t for q in zip(a.tolist(), b.tolist(), c.tolist(), d.tolist()) for t in ((q[0], q[1], q[2]), (q[0], q[2], q[3]))]


def edge(G, a, g):
    """面 a 轴的网格 G 上，靠着面 g 的那一行。"""
    u, v = ((1, 2), (0, 2), (0, 1))[a]
    ax, sg = AX[g]
    i = 0 if sg < 0 else -1
    return G[i, :] if ax == u else G[:, i]


def corner(G, a, p, q):
    u, v = ((1, 2), (0, 2), (0, 1))[a]
    i = {AX[f][0]: (0 if AX[f][1] < 0 else -1) for f in (p, q)}
    return int(G[i[u], i[v]])


def rotate_to(v, a, b):
    """把 a 转到 b 的最小旋转作用在 v 上。"""
    c = float(np.dot(a, b))
    if c > .999999:
        return np.asarray(v, float)
    ax = np.cross(a, b)
    q = np.linalg.norm(ax)
    if q < 1e-9:
        return np.asarray(v, float)
    ax = ax / q
    sn = q
    return v * c + np.cross(ax, v) * sn + ax * float(np.dot(ax, v)) * (1 - c)


def rects(w, h, holes):
    """带孔矩形拆成小矩形，粗略版，给射线树用。"""
    xs = sorted({0, w, *[v for H in holes for v in H[:2]]})
    ys = sorted({0, h, *[v for H in holes for v in H[2:]]})
    P, T = [], []
    for x0, x1 in zip(xs, xs[1:]):
        for y0, y1 in zip(ys, ys[1:]):
            cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
            if any(a0 < cx < a1 and b0 < cy < b1 for a0, a1, b0, b1 in holes):
                continue
            c = len(P)
            P += [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
            T += [(c, c + 1, c + 2), (c, c + 2, c + 3)]
    return np.array(P, float), np.array(T)


def material(name):
    m = bpy.data.materials.get(name)
    if not m:
        m = bpy.data.materials.new(name)
    return m


def mesh_object(name, V, F, N, UV, C, MI, mats):
    me = bpy.data.meshes.new(name)
    n, m = len(V), len(F)
    me.vertices.add(n)
    me.vertices.foreach_set('co', V.astype(np.float32).ravel())
    me.loops.add(m * 3)
    me.loops.foreach_set('vertex_index', F.astype(np.int32).ravel())
    me.polygons.add(m)
    me.polygons.foreach_set('loop_start', np.arange(0, m * 3, 3, dtype=np.int32))
    me.polygons.foreach_set('material_index', MI.astype(np.int32))
    me.polygons.foreach_set('use_smooth', np.ones(m, bool))
    for k in mats:
        me.materials.append(material(k))
    me.update(calc_edges=True)
    L = F.ravel()
    uv = me.uv_layers.new(name='UVMap')
    uv.data.foreach_set('uv', UV[L].astype(np.float32).ravel())
    ca = me.color_attributes.new('Col', 'BYTE_COLOR', 'CORNER')
    ca.data.foreach_set('color_srgb', np.clip(C[L], 0, 1).astype(np.float32).ravel())
    me.color_attributes.active_color = ca
    me.normals_split_custom_set(N[L].astype(np.float32))
    o = bpy.data.objects.new(name, me)
    return o


# ---------------------------------------------------------------- 导出（设置照抄 assets/scenes/cache_sea_deep/export_fbx.py）
SCENE_ROTATION = Matrix.Rotation(PI, 4, 'Z')
SETTINGS = dict(axis_forward='-Z', axis_up='Y', apply_scale_options='FBX_SCALE_UNITS', bake_space_transform=True, mesh_smooth_type='FACE', object_types={'MESH', 'EMPTY'}, use_selection=True, add_leaf_bones=False, bake_anim=False, use_mesh_modifiers=True, path_mode='STRIP', use_custom_props=True)


class Still(datetime.datetime):
    """导出器会把当前时间写进文件头，换成固定的一刻，重跑才逐字节一致。"""
    @classmethod
    def now(cls, tz=None):
        return cls(2026, 4, 8, 8, 20)


def export(root, objs, path):
    import io_scene_fbx.export_fbx_bin as fb
    fb.datetime = types.SimpleNamespace(datetime=Still)
    bpy.context.view_layer.update()                                     # 不刷新的话，刚建的活动件位置读出来全是 0
    turn = Matrix(((-1, 0, 0, 0), (0, -1, 0, 0), (0, 0, 1, 0), (0, 0, 0, 1)))   # 规格要的绕 z 转 180°：直接转顶点，对象自己只留轴心位置
    keep = {o: o.location.copy() for o in objs}
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs:
        o.data.transform(turn)
        o.location = turn @ keep[o]
        o.select_set(True)
    root.select_set(True)
    bpy.context.view_layer.objects.active = root
    bpy.context.view_layer.update()
    bpy.ops.export_scene.fbx(filepath=str(path), **SETTINGS)
    for o in objs:
        o.data.transform(turn)
        o.location = keep[o]
    bpy.context.view_layer.update()


def dump(obj, path):
    """json：数组短的写一行，读起来舒服。"""
    def enc(v, ind):
        if isinstance(v, dict):
            if ind > 4 or all(not isinstance(x, (dict, list)) or (isinstance(x, list) and all(not isinstance(q, (dict, list)) for q in x)) for x in v.values()) and ind > 0:
                return '{' + ', '.join(json.dumps(k, ensure_ascii=False) + ': ' + enc(x, 9) for k, x in v.items()) + '}'
            pad = ' ' * (ind + 1)
            return '{\n' + ',\n'.join(pad + json.dumps(k, ensure_ascii=False) + ': ' + enc(x, ind + 1) for k, x in v.items()) + '\n' + ' ' * ind + '}'
        if isinstance(v, list):
            if not v or all(not isinstance(x, (dict, list)) for x in v):
                return json.dumps(v, ensure_ascii=False)
            if all(isinstance(x, list) for x in v):
                return '[' + ', '.join(enc(x, 9) for x in v) + ']'
            pad = ' ' * (ind + 1)
            return '[\n' + ',\n'.join(pad + enc(x, 9) for x in v) + '\n' + ' ' * ind + ']'
        return json.dumps(v, ensure_ascii=False)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(enc(obj, 0) + '\n', encoding='utf-8')
