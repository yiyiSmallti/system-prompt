# -*- coding: utf-8 -*-
"""远景简模：同一套壳体函数粗采样，窗、灯、招牌贴成薄片，整车一个网格，不超过 500 面。"""
import math

import numpy as np

import atlas
from geo import Height, Soup, arr, circle, lathe, lerp, rbox, slab, rrect, tri_poly, unit

X, Y, Z = arr([1, 0, 0]), arr([0, 1, 0]), arr([0, 0, 1])
GLASS, LIT = '@glassf', '%glassf'       # 远看的车窗；LIT 用在夜里亮灯的车厢


class Far:
    def __init__(self, c, wheels=True, n=8, xw=0.0):
        """xw：车身半宽，轮子外侧面贴在它外面一点。"""
        self.c, self.s, self.xw = c, Soup(), xw
        c.far = self.s
        if wheels:
            for name, (_, o) in c.moving.items():
                if name.startswith('A_wheel'):
                    self.wheel(o, n)

    def tri(self, P, N, mat, uv=None, small=False):
        """补上绕向后收进来。P、N: (n,3,3)；small 的不参与车身的遮蔽。"""
        P, N = arr(P), arr(N)
        if N.ndim < 3:
            N = np.broadcast_to(N, P.shape)
        g = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])
        bad = (g * N.mean(1)).sum(1) < 0
        P, N = P.copy(), N.copy()
        P[bad], N[bad] = P[bad][:, ::-1], N[bad][:, ::-1]
        q = Soup().add(P, N, mat, None if uv is None else uv(P, N))
        self.s.join(q.small() if small else q)

    def quads(self, P, N, mat, uv=None):
        """(a,b,3) 的点阵。"""
        P, N = arr(P), arr(N)
        for i, j, k in (((0, 0), (1, 0), (1, 1)), ((0, 0), (1, 1), (0, 1))):
            def pick(A, a, b=P.shape[1]):
                return A[a[0]:P.shape[0] - 1 + a[0], a[1]:b - 1 + a[1]].reshape(-1, 3)
            self.tri(np.stack([pick(P, i), pick(P, j), pick(P, k)], 1), np.stack([pick(N, i), pick(N, j), pick(N, k)], 1), mat, uv)

    def wheel(self, o, n=8, w=.06, hub='@rim'):
        R, g = float(o[2]), 1 if o[0] > 0 else -1
        a = math.pi / n
        q = lathe([(R, -w), (R, w), (0, w)], n, mats=['@tread', '@tire'], crease=30, a0=a, a1=a + math.tau)
        q += lathe([(R * .60, w + .012), (0, w + .012)], n, hub, a0=a, a1=a + math.tau)
        x = max(abs(float(o[0])) + .035, self.xw + .012 - w)
        self.s.join(q.rot('y', 90 * g).move(g * x, o[1], o[2]).small())

    def cols(self, sh, k=1, mid=True):
        a = [0, sh.s1, *np.linspace(sh.s1, sh.s2, k + 2)[1:-1], sh.s2] + ([(sh.s2 + sh.s3) / 2] if mid else []) + [sh.s3, (sh.s3 + sh.s4) / 2, sh.s4, sh.S]
        return arr(a)

    def shell(self, sh, rows, cols=None, deck=None, mat=None, crown=False):
        """rows: [(v0, v1, 材质)]，v 是墙高的比例，None 是翻过圆角的上沿。deck 给顶面高度函数时把顶盖上，crown 时中线多一列、保住车顶的拱。"""
        s = self.cols(sh) if cols is None else arr(cols)
        for v0, v1, m in rows:
            v = [sh.V if q is None else q * sh.H for q in (v0, v1)]
            q = arr([[(a, b) for b in v] for a in s])
            P, N = sh.P(q.reshape(-1, 2)).reshape(q.shape[:2] + (3,)), sh.N(q.reshape(-1, 2)).reshape(q.shape[:2] + (3,))
            for g in (1, -1):
                if callable(m):          # 逐列给材质
                    for i in range(len(s) - 1):
                        self.quads(P[i:i + 2] * [g, 1, 1], N[i:i + 2] * [g, 1, 1], m(i))
                else:
                    self.quads(P * [g, 1, 1], N * [g, 1, 1], m)
        if deck is not None:
            P = sh.P(np.column_stack([s, np.full(len(s), sh.V)]))
            f = Height(deck)
            G = np.stack([P * [-1, 1, 1], *([np.column_stack([P[:, 0] * 0, P[:, 1], f.g(P[:, 0] * 0, P[:, 1])])] if crown else []), P], 1)
            n = f.N(G.reshape(-1, 3)[:, :2]).reshape(G.shape)
            for i in range(len(s) - 1):
                # 平头车的端面上，这一格是竖着的
                end = np.ptp(G[i:i + 2, :, 1]) < 1e-3
                self.quads(G[i:i + 2], np.broadcast_to(Y * np.sign(G[i, 0, 1]), G[i:i + 2].shape) if end else n[i:i + 2], mat or rows[-1][2])
        return self

    def tile(self, sh, where, pts, mat, lift=.014, uv=None, sides=(1, -1)):
        """贴在曲面上的薄片：pts 是该视图上的多边形（左半边），两侧各一片。"""
        p = arr([q[:2] for q in pts])
        q = getattr(sh, where)(p)
        P = sh.P(q) + sh.N(q) * lift
        N = sh.N(q)
        vv, tt = tri_poly(p)
        k = [int(np.argmin(((p - v) ** 2).sum(1))) for v in vv]
        t = arr(k).astype(int)[tt]
        for g in sides:
            u = uv(g) if uv else None
            self.tri(P[t] * [g, 1, 1], N[t] * [g, 1, 1], mat, u, True)
        return self

    def screen(self, sh, where, quad, mat, lift=.014, uv=None):
        """横跨正中的片（风挡、面罩、路牌）：quad 是左半边四角（内下、外下、外上、内上），中间加一列贴住弧面。"""
        a, b, c, d = [arr(q[:2]) for q in quad]
        for u0, u1 in ((0, .55), (.55, 1)):
            self.tile(sh, where, [lerp(a, b, u0), lerp(a, b, u1), lerp(d, c, u1), lerp(d, c, u0)], mat, lift, uv)
        return self

    def glass(self, gl, panes, ws, rw, mat=GLASS):
        for p in panes:
            self.tile(gl, 'side', p, mat)
        for w, f in ((ws, 'front'), (rw, 'rear')):
            z0, x0, z1, x1 = w[0][1], w[1][0], w[2][1], w[2][0]
            self.screen(gl, f, [(0, z0), (x0, z0), (x1, z1), (0, z1)], mat)
        return self

    def rect(self, sh, where, x, z, w, h, mat, lift=.018, uv=None, sides=(1, -1)):
        return self.tile(sh, where, rrect(x, z, w, h, 0), mat, lift, uv, sides)

    def box(self, cx, cy, cz, w, d, h, mat, skip='', both=False):
        b = rbox(w, d, h, 0, mat, 0, skip=skip).move(cx, cy, cz)
        self.s.join(*[q.small() for q in ([b, b.mirror('x')] if both else [b])])
        return self

    def add(self, *s):
        self.s.join(*[Soup(q).small() for q in s])
        return self
