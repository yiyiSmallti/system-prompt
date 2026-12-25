"""女学生的发型，和男生（cuts_boys.py）共用的剪发台。头发全是 kit/sheets 里手绘的发束，照外壳弯好贴上去（locks.py）。

    build(b=None, st=Style) -> [hair, hair_tail, hair_ahoge, hair_tie]      没有的不在列表里
    mats(texdir, st=Style) -> {"hair_drawn": Mat, "hair_tie": Mat}
    WEAR = {人物 id: Style}；COLORS = {路人 id: ((名字, 发色), …)}，第一个就是 WEAR 里那身

一个发型是一个函数 cut(c)：c 是 Comb，从里到外一片片铺。坐标同 hair.py：厘米 (x, d, z)，下巴尖 z=0，d 朝脸前为正；方位 0 是正前，90 是人物左侧，180 正后。
    c.fall(画, 方位a, 方位b, 垂到多低, …)   一挂：从发旋（或 top 那么高）贴着外壳垂下来，发尾可以外翘、内扣
    c.over(画, 左边线, 右边线)              刘海、鬓发：两条边直接照正面看过去的 (x, z) 描
    c.lock(画, 路径, 宽)                    单独一绺
路人的贴图画成中性的灰，乘上 Style.tint 才是发色：换一种发色只换材质的 base，不多一张贴图。
"""
import functools
import math
import os
from dataclasses import dataclass, replace

import numpy as np
from scipy.interpolate import PchipInterpolator
from scipy.spatial import cKDTree

import hair as HR
import head as H
import locks as LK
import mesh
from hair import CHIN, smooth, unit
from parts import Mat, Part

# 扎起来的头发贴着头：每行同 hair.SHELL，高度、前深、半宽、后深、最宽处的深度
TIGHT = np.array([
    [-9.0, 6.0, 4.6, -6.0, -1.5], [-5.0, 6.6, 4.7, -6.1, -1.5], [-1.0, 7.4, 5.0, -6.3, -1.5], [1.0, 8.0, 5.6, -6.6, -1.5], [3.0, 8.6, 6.7, -7.4, -1.5],
    [5.0, 9.1, 7.8, -8.8, -1.5], [7.0, 9.5, 8.6, -10.5, -1.5], [9.0, 9.8, 9.1, -11.7, -1.5], [11.0, 10.0, 9.3, -12.2, -1.5], [13.0, 10.0, 9.2, -12.2, -1.48],
    [15.0, 9.7, 9.0, -11.7, -1.42], [16.8, 9.05, 8.2, -10.8, -1.32], [18.4, 8.05, 7.2, -9.7, -1.15], [19.8, 6.8, 6.05, -8.4, -.92], [21.0, 5.45, 4.85, -6.95, -.62],
    [22.0, 4.05, 3.65, -5.35, -.28], [22.75, 2.7, 2.4, -3.6, .08], [23.2, 1.5, 1.2, -1.65, .32], [23.35, .4, 0, .4, .4]])
HAIRLINE = ((0, 15.6), (30, 15.2), (48, 13.0), (62, 8.6), (78, 6.6), (100, 4.2), (125, 2.6), (150, 1.8), (180, 1.8))      # 底帽铺到多低


@dataclass(frozen=True)
class Style:
    cut: object = None                   # 怎么剪
    ramp: tuple = ()                     # 色阶：墨线、最深、暗面、过渡、本色、亮部、高光
    tint: str = "#FFFFFF"                # 整张贴图再乘上的颜色
    shade: str = "#D6CFE2"               # 背光面（乘在贴图上）
    under: str = "#B9AEC6"               # 压在底下的地方
    volume: float = 1.0                  # 头发多蓬
    side: float = 1.0                    # 只把两边撑开
    taper: float = 0.0                   # 耳朵以下往脖子收多少：0 直直垂着，1 贴住后颈（男生）
    tight: bool = False                  # 头皮上梳紧
    shell: tuple = ()                    # 整张外壳自己给，行同 hair.SHELL；男生的短发用
    drape: tuple = ()                    # 垂到背后的面：(高度, 离身体中线往后多深, 半宽)
    hairline: tuple = HAIRLINE
    tie: tuple = ()                      # 发圈：((中心, 朝向, 半径, 粗, 褶子起伏), …)
    tie_color: str = "#26252C"
    size: tuple = (1024, 1024)
    ink_w: float = .0008

    @property
    def ink(self):
        return "#%02X%02X%02X" % tuple(int(round(255 * a * b)) for a, b in zip(LK.rgb(self.ramp[0]), LK.rgb(self.tint)))


# ---- 贴着走的面 ---------------------------------------------------------------------------------------
class Core:
    """一根弯的芯，粗细沿长度变；对发片来说和外壳是一回事。马尾、辫子、丸子用。"""

    def __init__(self, axis, r):
        self.C = mesh.catmull(np.array(axis, float), 160)
        self.r = PchipInterpolator(np.linspace(0, 1, len(r)), r)(np.linspace(0, 1, 160))
        self.T = unit(np.gradient(self.C, axis=0))
        n = unit(np.cross(self.T[0], [0, 0, 1.0]) if abs(self.T[0][2]) < .95 else np.array([1.0, 0, 0]))
        self.X = np.empty_like(self.C)
        for i, t in enumerate(self.T):
            n = unit(n - t * (n @ t))
            self.X[i] = n
        self.Y = np.cross(self.T, self.X)
        self.t = cKDTree(self.C)

    def sd(self, q):
        q = np.asarray(q, float)
        d, i = self.t.query(q, k=3)
        w = 1 / (d ** 2 + 1e-4)
        w /= w.sum(-1, keepdims=True)
        c, t, r = ((A[i] * w[..., None]).sum(-2) for A in (self.C, self.T, self.r[:, None]))
        t = unit(t)
        p = q - c
        p = p - t * (p * t).sum(-1, keepdims=True)
        return np.linalg.norm(p, axis=-1) - r[..., 0], unit(p + 1e-7)

    def at(self, u, phi, k=1.0):
        """沿长度 u、绕芯 phi 度、离芯 k 倍半径处的点。"""
        i = np.clip(np.asarray(u, float) * 159, 0, 159)
        g = lambda A: np.stack([np.interp(i, np.arange(160), A[:, j]) for j in range(3)], -1)
        a = np.radians(phi)
        r = np.interp(i, np.arange(160), self.r) * k
        return g(self.C) + g(self.X) * (r * np.cos(a))[..., None] + g(self.Y) * (r * np.sin(a))[..., None]


def shell_of(st):
    t = np.array(st.shell if st.shell else TIGHT if st.tight else HR.SHELL, float)
    if not st.shell:
        k = np.interp(t[:, 0], [14, 17.5, 19.8, 21.5, 23.3], [1, 1.05, 1.11, 1.26, 1.32])        # 头顶撑圆，发旋那里才不是一个尖
        t[:, 1], t[:, 2], t[:, 3] = (t[:, 1] - t[:, 4]) * k + t[:, 4], t[:, 2] * k, (t[:, 3] - t[:, 4]) * k + t[:, 4]
        t[:, 2] *= np.interp(t[:, 0], [14.5, 17.3, 19.3, 20.3], [1, 1.06, 1.12, 1.15]) if st.tight else np.interp(t[:, 0], [11.5, 13.3, 15.3, 17.3, 19.3, 20.3], [1, 1.05, 1.09, 1.12, 1.13, 1.15])      # 正面看头顶是圆的：照三视图的轮廓量的
    v = 1 + (st.volume - 1) * smooth((t[:, 0] + 6) / 8)
    t[:, 1], t[:, 3], t[:, 2] = (t[:, 1] - t[:, 4]) * v + t[:, 4], (t[:, 3] - t[:, 4]) * v + t[:, 4], t[:, 2] * v * (1 + (st.side - 1) * smooth((20 - t[:, 0]) / 8))
    k = t[:, 0] > 18
    t[k, 0] = 18 + (t[k, 0] - 18) * st.volume
    if st.taper:                                                               # 往头皮、后颈那张面上靠，离它一指
        z = t[:, 0]
        k = st.taper * np.interp(z, (1, 3, 5, 7, 9, 12), (1, .92, .80, .60, .32, 0))
        t[:, 2] += (np.interp(z, TIGHT[:, 0], TIGHT[:, 2]) + .9 - t[:, 2]) * k
        t[:, 3] += (np.interp(z, TIGHT[:, 0], TIGHT[:, 3]) - 1.0 - t[:, 3]) * k
    if st.drape:                                                               # 往下接一段垂在背后的面：过了脖子整片退到肩膀后面
        z, b, w = np.array(st.drape, float).T
        low = np.stack([z, np.interp(z, [-10, 6], [9.0, 9.6]), w, b, np.interp(z, [-8, 6], [0, 1]) * (-1.5 - b - 1.9) + b + 1.9], -1)[np.argsort(z)]
        t = t[t[:, 0] >= 7]
        t = np.concatenate([low, t])
    return HR.Shell(t)


# ---- 剪发台 -------------------------------------------------------------------------------------------
class Comb:
    def __init__(self, st):
        self.st, self.sh, self.sk, self.cards, self.n = st, shell_of(st), HR.Skull(), [], 0
        self.top = float(self.sh._q[-1, 0])

    def put(self, m, shell=None, part="hair", ring=None, **k):
        m.update(part=part, home=shell or self.sh, **k)
        self.cards.append(m)
        return m

    def name(self, k):
        self.n += 1
        return f"{k}{self.n}"

    def edge(self, az, low, top=None, lift=0.0, flip=(0, 0), lean=0.0, sink=.7, hug=0.0, waist=0.0, M=26):
        """贴着外壳从发旋（top 空着）或者 top 那么高垂到 low 的一条线。flip = (最后多少厘米, 往外转多少度，负数往里扣[, 转得多早：1.5 是到末尾才翘，小于 1 是一上来就翘])；lean 走到底时往旁边偏几度；
        从半腰起头的先压在上一层底下 sink 厘米，再浮上来；hug 走到底时往头皮、后颈上收几成（短发用）；waist 翘起来之前先往里收几厘米。"""
        sh, (L, deg, bend) = self.sh, (*flip, 1.5)[:3]
        q = np.linspace(0, 1, 30)
        th = np.radians(deg) * q ** bend
        dz = np.concatenate([[0], np.cumsum(np.cos((th[1:] + th[:-1]) / 2))]) * L / 29
        do = np.concatenate([[0], np.cumsum(np.sin((th[1:] + th[:-1]) / 2))]) * L / 29
        z0, z1 = self.top - .35 if top is None else top, low + dz[-1]
        zs = np.linspace(z0, z1, 60)
        P = np.array([sh.at(az, z) for z in zs])
        s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
        if top is None:                                                          # 头顶是平的，多取几个点
            r = np.linspace(.35, 3.0, 6)
            head = [sh.root(az, k, lift - .35 * (1 - k / 3)) for k in r]
            s0 = float(np.linalg.norm(P[0] - np.array([0, sh.pole, P[0][2]])))
        else:
            head, s0 = [], 0.0
        total = s0 + s[-1] + L
        need = M - (8 if L else 0) - len(head)
        at = np.linspace(max(3.6 - s0, 0) if top is None else 0, s[-1], need)
        zz = np.interp(at, s, zs)
        out = list(head)
        for a, z in zip(at, zz):
            u = (s0 + a) / total
            out.append(sh.at(az + lean * smooth(u) * u, z, lift - waist * smooth(1 - (z - z1) / 7.5) - (sink * (1 - smooth(a / 3.5)) if top is not None else 0)))
        if L:
            for i in np.linspace(3, 29, 8).astype(int):
                u = (s0 + s[-1] + L * q[i]) / total
                out.append(sh.at(az + lean * smooth(u) * u, z1 - dz[i], lift - waist + do[i]))
        out = np.array(out)
        if hug:
            d, n = self.sk.sd(out)
            out = out - n * ((d - .5) * hug * smooth((np.linspace(0, 1, len(out)) - .35) / .6))[:, None]
        return out

    def fall(self, p, a, b, low, top=None, lift=0.0, flip=(0, 0), lean=0.0, ring=None, rows=14, cols=5, cup=.07, part="hair", name="fall", near=.35, sink=.7, inner=.8, hug=0.0, waist=0.0, **k):
        """一挂头发，左右两条边在方位 a、b 上（从外面看，a 是画的左边）。low、lean 可以给两个数，左右各一。"""
        two = lambda v: v if isinstance(v, tuple) else (v, v)
        (la, lb), (na, nb) = two(low), two(lean)
        A, B = (self.edge(z, l, top, lift, flip, n, sink, hug, waist) for z, l, n in ((a, la, na), (b, lb, nb)))
        return self.put(LK.sheet(self.sh, p, A, B, self.name(name), cup=cup, rows=rows, cols=cols, ring=ring, skull=self.sk, near=near, inner=inner, **k), part=part)

    def base(self, low=13.0, front=15.6, lift=-.45):
        """打底：发旋下来一整圈，上面的发片之间露出来的也是头发，不是底帽。"""
        for i, a in enumerate(range(-180, 180, 60)):
            self.fall(f"crown{i % 4 + 1}", a - 3, a + 63, tuple(front if abs((q + 180) % 360 - 180) < 50 else low for q in (a, a + 60)), lift=lift, ring=17.0, rows=9, cols=4, name="base")

    def over(self, p, a, b, lift=0.0, root=True, ring=None, rows=14, cols=5, cup=.10, name="bang", near=.35, tuck=0.0, start=.9, sink=1.1, **k):
        """刘海、鬓发。a、b 是正面看过去的 (x, z)，或者 (x, d, z) 直接给落点；root 从发旋接过来，不接的话头上一截沉到别的头发底下 sink 厘米。tuck 发尾往里收几厘米。"""
        sh = self.sh

        def line(q):
            P = [sh.front(*v) if len(v) == 2 else np.array(v, float) for v in q]
            z = np.array([v[2] for v in P])
            g = smooth((z.max() - z) / max(np.ptp(z), 1e-6))
            P = [v + sh.sd(v)[1] * (lift - tuck * k_) for v, k_ in zip(P, g)]
            if not root:
                return [P[0] - sh.sd(P[0])[1] * sink] + [P[0] * .55 + P[1] * .45 - sh.sd(P[0])[1] * sink * .15] + P[1:]
            v = P[0]
            az = math.degrees(math.atan2(v[0], v[1] - sh.pole)) * start
            r = math.hypot(v[0], v[1] - sh.pole)
            return [sh.root(az, k_, lift - .3) for k_ in (.35, r * .35, r * .7)] + P
        A, B = line(a), line(b)
        t = np.linspace(0, 1, 24)
        A, B = (PchipInterpolator(np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]) / np.linalg.norm(np.diff(q, axis=0), axis=1).sum(), q)(t) for q in (np.array(A), np.array(B)))
        return self.put(LK.sheet(sh, p, A, B, self.name(name), cup=cup, rows=rows, cols=cols, ring=ring, skull=self.sk, near=near, **k))

    def arc(self, p, q, lift=0.0, M=24, mid=(0, -1.5, 11)):
        """外壳上 p 到 q 最近的一条线。"""
        o = np.array(mid, float)
        a, b = unit(np.array(p, float) - o), unit(np.array(q, float) - o)
        w = math.acos(float(np.clip(a @ b, -1, 1)))
        t = np.linspace(0, 1, M)[:, None]
        e = (np.sin((1 - t) * w) * a + np.sin(t * w) * b) / math.sin(w)
        r = np.full(M, 10.0)
        for _ in range(14):
            d, n = self.sh.sd(o + e * r[:, None])
            r -= (d - lift) / np.maximum((n * e).sum(1), .4)
        return o + e * r[:, None]

    def rein(self, p, tie, a, b, lift=0.0, rows=14, cols=4, cup=.05, name="rein", up=.5, over=.45, hug=True, **k):
        """梳紧的一片：从发圈 tie 往外散开，拉到发际线上 a、b 两点。画里的尖头在发圈那边。两边各多铺 over 厘米压住邻片，末端收到头皮上（hug 是 a、b 两头各收几成，落在头缝上的那头给 0）。"""
        A, B = self.arc(tie, a, lift), self.arc(tie, b, lift)
        t = np.linspace(0, 1, 24)
        side = unit(A - B) * (over * smooth(t / .12))[:, None]
        g, h = (up * (1 - t) ** 3)[:, None], smooth((t - .62) / .38)[:, None]
        hug = hug if isinstance(hug, tuple) else (hug, hug)

        def rest(P, k):
            P = P + self.sh.sd(P)[1] * g
            d, n = self.sk.sd(P)
            return P - n * (d - .22)[:, None] * h * k
        m = LK.sheet(self.sh, p, rest(A + side, hug[0]), rest(B - side, hug[1]), self.name(name), cup=cup, rows=rows, cols=cols, skull=self.sk, near=.16, **k)
        return self.put(m, dim=np.ones(len(m["v"])))                                    # 梳紧的片一样高，不分谁压着谁

    def bangs(self, strips, top=19.0, lift=.15, ring=17.0, root=True, bow=1.25, **k):
        """一排刘海：(画, 上面左右两边的 x, 下面左右两边的 x, 左右两边垂到多高)。"""
        for q in strips:
            p, (a0, b0), (a1, b1), (za, zb) = q[:4]
            line = lambda x0, x1, z1: [(x0 + (x1 - x0) * t ** bow, top + (z1 - top) * t) for t in (0, .35, .7, 1.0)]
            self.over(p, line(a0, a1, za), line(b0, b1, zb), lift=lift + (q[4] if len(q) > 4 else 0), ring=ring, root=root, **k)

    def flicks(self, rows, lift=.35, L=5.0, deg=88, bend=.8, **k):
        """支棱出来的小撮：(画, 方位a, 方位b, 尖在多高, 从多高起)。"""
        for p, a, b, z, top in rows:
            self.fall(p, a, b, z, top=top, lift=lift, flip=(L, deg, bend), name="flick", rows=9, cols=3, **k)

    def temple(self, s, p, low, inner=(7.2, 7.0, 6.6, 6.5), outer=(10.4, 10.6, 10.0, 8.4), d=(6.6, 1.4), top=15.0, lift=-.5, rows=10, cols=4, root=False, **k):
        """一边的鬓发（s 是 1 左 -1 右）：inner、outer 是靠脸、靠外两条边从上到下的 |x|。"""
        z = np.linspace(top, low, 4)
        a, b = [(s * x, d[0], h) for x, h in zip(inner, z)], [(s * x, d[1], h) for x, h in zip(outer, z)]
        return self.over(p, *((a, b) if s > 0 else (b, a)), root=root, lift=lift, name="temple", rows=rows, cols=cols, **k)

    def lock(self, p, path, width, name="lock", rows=14, cols=4, part="hair", shell=None, **k):
        """单独一绺。"""
        return self.put(LK.card(shell or self.sh, p, path, width, self.name(name), rows=rows, cols=cols, skull=self.sk, **k), shell, part)

    def tail(self, core, p, a, b, u0=0.0, u1=1.0, k0=1.0, k1=1.0, rows=14, cols=5, cup=.10, name="tail", **k):
        """马尾的一片：绕着芯从 a 度到 b 度，沿长度 u0 到 u1；k0、k1 是头尾离芯几倍半径。"""
        u = np.linspace(u0, u1, 24)
        q = k0 + (k1 - k0) * np.linspace(0, 1, 24)
        two = lambda v: v if isinstance(v, tuple) else (v, v)
        (a0, a1), (b0, b1) = two(a), two(b)
        g = np.linspace(0, 1, 24)
        A, B = core.at(u, a0 + (a1 - a0) * g, q), core.at(u, b0 + (b1 - b0) * g, q)
        return self.put(LK.sheet(core, p, A, B, self.name(name), cup=cup, rows=rows, cols=cols, **k), core, "hair_tail")

    def plait(self, core, p, width, name="braid", phi=(0, 180), part="hair_tail", per=3, cols=6, **k):
        """麻花辫：里外两根半圆管合成一根。画的边是一节节凹进去的，横着拉直了贴，两半之间才不透光。"""
        g = np.linspace(0, 1, len(LK.piece(p).left))
        for a in phi:
            path = core.at(np.linspace(0, 1, 40), a, .02)
            up = tuple(unit(core.at(.5, a) - core.at(.5, 0, 0)))
            m = self.put(LK.plait(core, p, path, width, self.name(name), up=up, per=per, cols=cols, **k), core, part)
            x, v = m["xv"].T
            l, r = np.interp(v, g, m["piece"].left) + .03, np.interp(v, g, m["piece"].right) - .03
            m["xv"] = np.stack([l + (r - l) * x, v], -1)

    def bun(self, at, r, p, out=(0, -1, .15), rows=6, cols=12):
        """小揪：一颗扁球，朝外的一面贴一整朵卷。"""
        w = unit(np.array(out, float))
        x = unit(np.cross([0, 0, 1.0], w))
        y = np.cross(w, x)
        P = LK.piece(p)
        th, ph = np.linspace(0, math.pi * .86, rows + 1), np.linspace(0, 2 * math.pi, cols + 1)
        T, Q = np.meshgrid(th, ph, indexing="ij")
        n = x * (np.sin(T) * np.cos(Q))[..., None] + y * (np.sin(T) * np.sin(Q))[..., None] + w * np.cos(T)[..., None]
        V = (np.array(at, float) + n * r * np.array([1, 1, 1]) - w * (n @ w)[..., None] * r * .22).reshape(-1, 3)
        q = np.minimum(T / (math.pi * .86), 1) ** .9 * .47                             # 画的中间落在正后方
        F = [[i * (cols + 1) + j, i * (cols + 1) + j + 1, (i + 1) * (cols + 1) + j + 1, (i + 1) * (cols + 1) + j] for i in range(rows) for j in range(cols)]
        if HR.volume(V, F) < 0:
            F = mesh.flip(F)
        v = .5 - (q * np.sin(Q)).ravel()
        g = np.linspace(0, 1, len(P.left))
        l, rr = np.interp(v, g, P.left) + .03, np.interp(v, g, P.right) - .03
        self.cards.append(dict(name=self.name("bun"), key=p, piece=P, v=V, f=F, xv=np.stack([l + (rr - l) * (.5 + (q * np.cos(Q)).ravel()), v], -1), u=np.zeros(len(V)), n=n.reshape(-1, 3), dim=np.ones(len(V)), part="hair", home=self.sh, whole=True))

    def loop(self, path, width, name="ahoge", rows=22, taper=3.5, shine=True):
        """呆毛：细细一条实心的带子，两头收尖，哪边看都有粗细。"""
        C = mesh.catmull(np.array(path, float), rows + 1)
        T = unit(np.gradient(C, axis=0))
        s = np.linspace(0, 1, rows + 1)
        w = width / 2 * np.minimum(.55 + .45 * smooth(s / .25), 1) * (1 - s ** taper * .96)
        flat = np.linalg.svd(C - C.mean(0), full_matrices=False)[2][2]
        N = unit(np.cross(T, flat))
        B = np.cross(T, N)
        ring = np.array([(1, 0), (0, .55), (-1, 0), (0, -.55)])
        V = np.concatenate([C[:, None] + N[:, None] * (ring[None, :, :1] * w[:, None, None]) + B[:, None] * (ring[None, :, 1:] * w[:, None, None])], 0).reshape(-1, 3)
        F = [[i * 4 + j, i * 4 + (j + 1) % 4, (i + 1) * 4 + (j + 1) % 4, (i + 1) * 4 + j] for i in range(rows) for j in range(4)] + [[3, 2, 1, 0]]
        if HR.volume(V, F) < 0:
            F = mesh.flip(F)
        n = unit(V - np.repeat(C, 4, 0) + 1e-9)
        lit = np.tile([.5, .2, .5, .8], rows + 1)
        self.cards.append(dict(name=self.name(name), key="swatch", v=V, f=F, xv=np.stack([np.where(np.repeat((s > .12) & (s < .34) & shine, 4), .9, .5), np.full(len(V), .5)], -1), u=np.repeat(s, 4), n=n, dim=np.ones(len(V)),
                               part="hair_ahoge", home=self.sh, solid=True, lit=lit))
        return self


# ---- 组装 ---------------------------------------------------------------------------------------------
def cap(c):
    """贴着头皮的底帽：发束之间漏不出皮肤。"""
    q = HR.scalp(c.sh, c.sk, c.st.hairline)
    n = c.sh.sd(q["v"])[1]
    if (np.cross(q["v"][q["f"][60][1]] - q["v"][q["f"][60][0]], q["v"][q["f"][60][2]] - q["v"][q["f"][60][0]]) @ n[q["f"][60][0]]) < 0:
        q["f"] = mesh.flip(q["f"])
    return dict(name="cap", key="swatch", v=q["v"], f=q["f"], xv=np.tile([.1, .5], (len(q["v"]), 1)), u=np.zeros(len(q["v"])), n=n, dim=np.ones(len(q["v"])), part="hair", home=c.sh, solid=True)


@functools.lru_cache(4)
def compose(st):
    c = Comb(st)
    st.cut(c)
    base = cap(c)
    cards = [m for m in c.cards if not m.get("solid")]
    for m in cards:
        if "n" not in m:
            m["n"] = LK.face_out(m["home"], m, .10)
    LK.bury([m for m in cards if "dim" not in m], [(m["v"], m["f"]) for m in cards if "dim" in m] + [(base["v"], base["f"])])
    a = LK.Atlas(st.size)
    for m in cards:
        a.add(m["key"], LK.dye(m["piece"], st.ramp), m.get("weight", 1.0))
    s = np.ones((24, 72, 4), np.float32)                                           # 纯色三格：底帽的最深、呆毛的本色、亮部
    for i, k in enumerate((1, 4, 5)):
        s[:, i * 24:(i + 1) * 24, :3] = LK.rgb(st.ramp[k])
    a.add("swatch", s, .4)
    a.pack()
    return c, [base] + c.cards, a


def sway(c, cards, chains):
    """飘动链按位置分权重：chains 是 [(名字, 从根到梢的点 (k, 3), 离多远还跟着它, 哪些部件, 手感)]。返回 [Part.springs 的一条…]。"""
    V = np.concatenate([m["v"] for m in cards])
    who = np.concatenate([np.full(len(m["v"]), m["part"]) for m in cards])
    free = np.concatenate([np.full(len(m["v"]), float(m.get("free", 1.0))) for m in cards])
    share, along = [], []
    for name, P, reach, where, feel in chains:
        C = mesh.catmull(np.array(P, float), 80)
        d, i = cKDTree(C).query(V)
        t = i / 79 * (len(P) - 1)
        t = np.where(i == 0, np.minimum(((V - C[0]) @ unit(C[4] - C[0])) / np.linalg.norm(C[-1] - C[0]) * (len(P) - 1), 0), t)
        share.append(np.exp(-(d / reach) ** 2) * np.isin(who, where)), along.append(t)
    S = np.array(share)
    total = S.sum(0)
    S = S / np.maximum(total, 1e-9) * np.clip(total / .25, 0, 1) * free
    out = []
    for (name, P, _, _, feel), k, t in zip(chains, S, along):
        n = len(P) - 1
        w = np.array([np.clip(t - j + .5, 0, 1) for j in range(n)] + [np.zeros(len(t))]) * k
        s = dict(name=name, parent="Head", points=[tuple(map(float, p)) for p in H.world(np.array(P, float), CHIN)], w={j: w[j] - w[j + 1] for j in range(n)})
        out.append(dict(s, feel=feel) if feel else s)
    return out


def ties(st):
    """发圈：st.tie 每条是 (中心, 朝向, 半径, 粗, 褶子起伏)。"""
    V, F, UV = [], [], []
    n, m = 15, 7
    for o, t, R, r, puff in st.tie:
        t = unit(np.array(t, float))
        x = unit(np.cross(t, [0, 1.0, 0] if abs(t[1]) < .9 else [1.0, 0, 0]))
        y = np.cross(t, x)
        th, ph = np.linspace(0, 2 * math.pi, n), np.linspace(0, 2 * math.pi, m)
        w, w2 = 1 + puff * np.cos(th * 6), 1 + puff * .8 * np.sin(th * 6 + 1)
        q = np.array(o, float) + (x * np.cos(th)[:, None] + y * np.sin(th)[:, None])[:, None] * (R + r * w[:, None] * np.cos(ph)[None])[..., None] + t * (r * 1.25 * w2[:, None] * np.sin(ph)[None])[..., None]
        q[-1], q[:, -1] = q[0], q[:, 0]
        f = [[p * m + s, p * m + s + 1, (p + 1) * m + s + 1, (p + 1) * m + s] for p in range(n - 1) for s in range(m - 1)]
        q = q.reshape(-1, 3)
        V.append(q), F.append(mesh.flip(f) if HR.volume(q, f) > 0 else f)
        UV.append(np.stack(np.meshgrid(np.linspace(0, 1, n), np.linspace(0, 1, m), indexing="ij"), -1).reshape(-1, 2))
    v, f = mesh.join(list(zip(V, F)))
    return Part("hair_tie", H.world(v, CHIN), f, "hair_tie", np.concatenate(UV), .0007, "#17161D", bones={"Head": np.ones(len(v))})


def build(b=None, st=None):
    st = st or WEAR["crowd_girl_a"]
    c, cards, atlas = compose(st)
    out, chains = [], getattr(c, "chains", [])
    for name in ("hair", "hair_tail", "hair_ahoge"):
        g = [m for m in cards if m["part"] == name]
        if not g:
            continue
        # 发尾的墨线画在贴图里，反壳到那里收没；中间实心的一段才靠它描剪影
        thin = np.concatenate([np.full(len(m["v"]), .8) if m.get("solid") or m.get("whole") else .15 + .85 * smooth((m["piece"].bend + .08 - m["xv"][:, 1]) / .16) for m in g])
        out.append(LK.part(name, g, atlas, "hair_drawn", st.ink_w, st.ink, thin, sway(c, g, chains) if chains else ()))
    if st.tie:
        t = ties(st)
        host = next((p for p in out if p.name == "hair_tail" and p.springs), None)
        if host is not None:                                                    # 辫梢的发圈跟着辫子走
            near = cKDTree(host.v).query(t.v)[1]
            t.springs = [dict(s, w={j: np.asarray(w)[near] for j, w in s["w"].items()}) for s in host.springs]
        out.append(t)
    return out


def paint_tie(st, path, n=128):
    """发圈：细皮筋是一圈圈的纹，布发圈是放射的褶。"""
    from PIL import Image
    c = LK.rgb(st.tie_color)
    y, x = np.mgrid[0:n, 0:n] / n
    k = .5 + .5 * np.cos(x * 7 * 2 * np.pi + .9 * np.cos(y * 2 * np.pi)) if st.tie[0][4] else .5 + .5 * np.cos(x * 60 * np.pi + y * 6.28)
    a = c * np.array([.62, .60, .72]) + (c * 1.06 - c * np.array([.62, .60, .72])) * smooth((k - .10) / .22)[..., None]
    a = a + (np.minimum(c * 1.35 + .05, 1) - a) * (smooth((k - .86) / .08) * .5)[..., None]
    Image.fromarray((np.clip(a, 0, 1) * 255).astype("uint8"), "RGB").save(path)
    return path


def dusted(path, least=160):
    """发梢最细的地方缩小以后会断成一粒一粒，远看像灰：和整片不相连的小块擦掉。"""
    from PIL import Image
    from scipy.ndimage import label
    a = np.asarray(Image.open(path)).copy()
    lab, n = label(a[..., 3] > 60, np.ones((3, 3)))
    size = np.bincount(lab.ravel())
    a[..., 3] = np.where((size[lab] < least) & (lab > 0), 0, a[..., 3])
    Image.fromarray(a, "RGBA").save(path)
    return path


def mats(texdir, st=None):
    st = st or WEAR["crowd_girl_a"]
    os.makedirs(texdir, exist_ok=True)
    out = {"hair_drawn": Mat(st.tint, _by(st.tint, st.shade), dusted(compose(st)[2].paint(texdir + "/hair_drawn.png")), alpha=True, kind="hair", edge=.36, blend="cutout", under=st.under)}
    if st.tie:
        out["hair_tie"] = Mat("#FFFFFF", "#BDB6D6", paint_tie(st, texdir + "/hair_tie.png"))
    return out


def _by(a, b):
    return "#%02X%02X%02X" % tuple(int(round(255 * x * y)) for x, y in zip(LK.rgb(a), LK.rgb(b)))


# ---- 颜色 ---------------------------------------------------------------------------------------------
# 路人用的中性灰阶：暗处偏紫、亮处偏暖，乘上 tint 就是那种发色
NEUTRAL = ("#352D36", "#5E5362", "#7B7080", "#958B95", "#AAA1A4", "#D0C6C0", "#FFF6EC")
BROWN, BLACK, LINEN, CHESTNUT, ASH = "#946B58", "#5A5462", "#FFDCB8", "#BE7056", "#A89CAA"


# ---- 发型 ---------------------------------------------------------------------------------------------
_BACK = ((5, -14.2, 11.85), (3, -14.0, 11.8), (0, -13.9, 11.7), (-4, -14.0, 11.6), (-8, -14.4, 11.2), (-14, -14.8, 11.0), (-22, -14.9, 11.0), (-32, -14.9, 11.0), (-46, -15.1, 10.8), (-60, -15.4, 10.6))      # 校服加开衫，离布两厘米
_CAPE = ((5, -14.3, 11.9), (3, -14.3, 11.9), (0, -14.3, 12.0), (-4, -14.6, 12.2), (-8, -15.0, 12.4), (-14, -15.8, 12.6), (-22, -17.0, 12.6), (-32, -18.4, 12.2), (-46, -19.9, 11.4), (-60, -20.6, 10.6))      # 披到手肘的斗篷外面


SOFT = dict(kind="hair", stiff=.66, drag=.46, gravity=.24, radius=.016, limit=24)
_EAR = ((0, 16.6), (30, 16.2), (46, 14.6), (58, 12.2), (70, 10.5), (84, 10.4), (96, 9.0), (108, 5.6), (126, 2.8), (145, 1.9), (180, 1.8))      # 扎起来露出耳朵：底帽下沿绕着耳朵走


def swing(c, name, P, reach, parts=("hair",), feel=None):
    """一条飘动链。"""
    c.chains = getattr(c, "chains", []) + [(name, [tuple(p) for p in P], reach, parts, feel)]


def skirting(c, az, z0, z1, n, reach, feel=None):
    """贴着外壳往下，几个方位各一条。"""
    for i, a in enumerate(az):
        swing(c, f"hair_{i}", [c.sh.at(a, z) for z in np.linspace(z0, z1, n + 1)], reach, ("hair",), feel)


def shag(c, bits, **k):
    """支棱的一圈：(画, 正中在哪个方位, 多宽（度）, 尖在多高, 从多高起（None 是发旋）, 垫高, 翘多长, 翘多少度)。"""
    for p, a, w, z, top, lift, L, d in bits:
        c.fall(p, a - w / 2, a + w / 2, z, top=top, lift=lift, flip=(L, d, .72), name="shag", **{**dict(rows=12, cols=3, cup=.16, near=.3), **k})


def waves(c, bits, p=("fringe7", "tuft4", "bang7", "tuft5", "fringe3", "fringe4"), rows=11, cols=3, cup=.18, name="wave"):
    """弯着往下的大绺：(方位, 从多高起, 尖在多高, 先往哪边弯 1 或 -1, 垫高, 梢上翘出去几厘米, 宽)。左右、里外都在晃，盖住谁由垫高定。"""
    t = np.linspace(0, 1, 11)
    for i, (a, top, low, s, l, r, w) in enumerate(bits):
        k = 60 / max(math.pi * 10.0, 1)                                              # 一厘米大约几度
        az = a + s * (1.9 * np.sin(t * 2 * math.pi * .95) * (.35 + .65 * t)) * k * 3
        z = top + (low - top) * t ** .95
        off = l * smooth(t / .22) - .7 * (1 - smooth(t / .22)) + .35 * np.sin(t * 2 * math.pi * 1.4 + i) * smooth(t / .3) + r * smooth((t - .62) / .38) ** 1.3
        c.lock(p[i % len(p)], [c.sh.at(x, h, o) for x, h, o in zip(az, z, off)], w, name, rows=rows, cols=cols, near=.3, cup=cup)


def spikes(c, bits, width=2.3, at=None):
    """支出来的实心小尖：(方位, 根在多高, 尖在多高, 伸出去几厘米, 往旁边歪几度)。发片侧着对镜头只剩一条线，正面、侧面的剪影靠它。"""
    at = at or c.sh.at
    for a, z, tip, r, s in bits:
        c.loop([at(a + s * q ** 1.5, z + (tip - z) * h, o) for q, h, o in ((0, -.45, -.9), (.3, .1, .2), (.62, .62, r * .45), (1, 1, r))], width, "spike", rows=6, taper=1.7, shine=False)


def hooks(c, bits, width=1.6):
    """带钩的小卷：(方位, 根在多高, 伸出去几厘米, 梢往上勾 1 还是往下勾 -1, 往旁边歪几度)。"""
    for a, z, r, u, s in bits:
        line = ((2.3, -.9), (.9, .5), (-.3, r * .62), (-.4, r * .98), (.7, r * 1.12), (1.5, r * .8)) if u > 0 else ((2.3, -.9), (1.2, .6), (.7, r * .66), (-.4, r), (-1.6, r * .92), (-2.2, r * .55))
        c.loop([c.sh.at(a + s * k / 5, z + h, o) for k, (h, o) in enumerate(line)], width, "hook", rows=9, taper=1.8, shine=False)


def mid_long(c):
    """路人甲：中长直发，刘海从中间稍偏的地方往两边拨，耳前各一束搭到胸前，发尾往里扣。"""
    c.base()
    low = -19
    for i, (p, a, b, z) in enumerate((("crown6", 196, 250, low + .6), ("crown5", 110, 164, low + .4), ("crown5", 152, 208, low))):      # 后背先铺两边再压正中
        c.fall(p, a, b, z, lift=-.25 + .25 * (i == 2), flip=(6, -34), ring=17.2, rows=26, cols=6, wide=9)
    for p, a, b in (("crown5", 62, 116), ("crown6", -116, -62)):
        c.fall(p, a, b, low + 2.5, flip=(6, -30), ring=17.2, rows=26, cols=6, name="flank", wide=9)
    c.over("bang2", ((-8.6, 17.0), (-9.6, 13.0), (-9.4, 9.6), (-8.4, 6.6)), ((-.2, 19.2), (-1.0, 16.0), (-2.6, 12.4), (-4.6, 9.2)), lift=.15, ring=17.0)
    c.over("bang3", ((.0, 19.2), (.6, 16.0), (2.0, 12.4), (4.0, 9.2)), ((8.6, 17.0), (9.6, 13.0), (9.4, 9.6), (8.4, 6.4)), lift=.15, ring=17.0)
    c.over("bang1", ((-3.6, 18.8), (-3.6, 15.0), (-3.0, 11.6), (-2.2, 8.8)), ((3.2, 18.8), (3.4, 15.0), (3.0, 11.6), (2.4, 8.8)), lift=.0, ring=17.0)
    c.temple(1, "tuft2", .0), c.temple(-1, "tuft3", .0)                                  # 贴着脸颊的鬓发，把耳朵和两边的空档盖住
    front = ((9.4, .4, 11.0), (9.4, .9, 7.8), (9.1, 1.6, 4.4), (8.8, 2.6, 1.0), (8.5, 4.2, -2.6), (8.3, 6.6, -6.4), (8.0, 8.9, -10.4), (7.6, 10.5, -14.6))
    for s, p, n in ((1, "sleek4", "side_l"), (-1, "sleek1", "side_r")):
        P = [(s * x, d, z) for x, d, z in front]
        c.lock(p, P, 5.2, "front", free=2.0, near=.4)
        swing(c, n, P[3:], 4.0)
    skirting(c, (84, 130, 180, 230, 276), 0, low, 4, 6.5, SOFT)


def wisps(c):
    """梳起来的头发，后颈发际线上散下来的一层碎发，不然像推出来的一条边。"""
    for p, a, b, z in (("tuft9", 122, 184, -.6), ("tuft9", 176, 238, -.8)):
        c.fall(p, a, b, z, top=5.6, lift=-.55, flip=(2.4, 8), sink=.2, name="wisp", rows=7, cols=5, near=.18, wide=11)


def pony(c, tie, axis, girth, tail, wave=0.0):
    """往后梳紧、扎一把：一片片从发圈散开拉到发际线，马尾绕着芯铺一圈。"""
    line = PchipInterpolator(*np.array(c.st.hairline, float).T)
    T = c.sh.top(tie[0], tie[1]) if tie[2] > 18 else c.sh.back(tie[0], tie[2])
    cuts = (0, 34, 64, 92, 122, 152, 180)
    Q = {s * a: c.sh.at(s * a, float(line(a)) - .7) for a in cuts for s in (1, -1)}
    for i, (a, b) in enumerate(zip(cuts, cuts[1:])):
        c.rein(f"crown{i % 4 + 1}", T, Q[a], Q[b], lift=.12 * (i % 2), rows=17 if a < 60 else 12)
        c.rein(f"crown{(i + 1) % 4 + 1}", T, Q[-b], Q[-a], lift=.12 * (i % 2), rows=17 if a < 60 else 12)
    core = Core(axis, girth)
    if wave:                                                                       # 芯左右摆一点，马尾就有波浪
        s = np.linspace(0, 1, 160)
        core.C = core.C + core.X * (wave * np.sin(s * 9.5) * smooth(s / .25))[:, None]
        core.t = cKDTree(core.C)
    for p, a, b, u1, k1 in tail:
        c.tail(core, p, a, b, 0.0, u1, 1.0, k1, inner=.7)
    wisps(c)
    swing(c, "hair_tail", core.C[np.linspace(12, 159, 6).astype(int)], 9.0, ("hair_tail",), SOFT)
    return core


def high_tail(c):
    """路人乙：高马尾，从头顶后面翘起来再落下，正面也看得见；薄刘海，脸两边各一绺到下巴，大肠发圈。"""
    pony(c, (0, -9.4, 18.8), ((0, -10.0, 19.2), (.3, -12.4, 21.8), (1.0, -15.4, 22.0), (2.0, -17.6, 18.8), (3.2, -18.2, 13.0), (4.2, -17.6, 6.6), (4.8, -16.8, .4), (5.0, -16.4, -5.4), (4.8, -16.6, -11.0)), (1.3, 2.7, 3.8, 4.3, 4.3, 4.0, 3.3, 2.1),
         (("sleek1", 200, 290, .97, 1), ("sleek2", 70, 160, .98, 1), ("sleek4", 250, 340, .94, 1.05), ("sleek4", 20, 110, .95, 1.05), ("sleek1", 135, 225, 1.0, 1.05), ("sleek2", 312, 408, 1.0, 1.05)))
    c.bangs((("bang2", (-6.8, -2.2), (-8.4, -3.8), (6.8, 8.4)), ("bang5", (-3.0, 1.4), (-3.8, .8), (8.2, 8.0), .1), ("bang8", (.4, 3.4), (.8, 4.0), (8.6, 8.2)), ("bang3", (2.0, 6.8), (3.4, 8.4), (8.4, 6.6), .1)), top=18.6, lift=.45, ring=16.4, rows=13, cols=4)
    for s, p in ((1, "bang6"), (-1, "bang2")):
        c.temple(s, p, .4, (6.2, 7.5, 7.1, 6.9), (8.2, 9.9, 9.4, 8.2), (5.6, 2.0), 17.4, .35, rows=15, root=True, ring=16.4)


def braids(c):
    """路人丙：中分往两边梳，耳后各编一条低辫，齐眉的软刘海。"""
    line = PchipInterpolator(*np.array(c.st.hairline, float).T)
    axis = np.array(((7.0, -4.3, 2.0), (8.1, -3.5, -.4), (8.8, -1.4, -2.4), (9.0, 1.8, -4.0), (9.0, 5.0, -6.6), (8.8, 7.6, -10.2), (8.6, 9.4, -14.6), (8.4, 10.6, -19.2), (8.2, 11.2, -24.0)))
    for s, n in ((1, "l"), (-1, "r")):
        T = c.sh.at(s * 118, 3.4)
        Q = [c.sh.at(s * 60, float(line(60)) - .7), c.sh.at(s * 34, float(line(34)) - .7), c.sh.front(0, 16.4), c.sh.top(0, 4.6), c.sh.top(0, -3.4), c.sh.back(0, 17.0), c.sh.back(0, 9.6), c.sh.back(0, 2.6)]
        for i, (a, b) in enumerate(zip(Q, Q[1:])):
            u, v = (1.0 if i < 2 else 0.0), (1.0 if i < 1 or i == 6 else 0.0)                 # 发际线和后颈那两头贴住头皮，头缝上的不收
            a, b, u, v = (a, b, u, v) if s > 0 else (b, a, v, u)
            c.rein(f"crown{(i + (s < 0)) % 4 + 1}", T, b, a, lift=.10 * (i % 2), rows=15, hug=(v, u))
        P = axis * [s, 1, 1]
        core = Core(P, (1.2, 1.75, 1.95, 1.95, 1.85, 1.75, 1.55, 1.3))
        c.plait(core, "braid1" if s > 0 else "braid2", 3.7, "braid_" + n, taper=4.0)
        end = P[-1]
        c.lock("tuft1", [end + [0, -.2, 1.4], end + [0, .2, -.6], end + [s * .1, .3, -3.0], end + [s * .1, .2, -5.6]], 3.0, "brush", rows=6, up=(0, 1, 0), part="hair_tail")
        c.lock("tuft1", [end + [0, .2, 1.4], end + [0, -.2, -.6], end + [s * .1, -.3, -3.0], end + [s * .1, -.2, -5.4]], 3.0, "brush", rows=6, up=(0, -1, 0), part="hair_tail")
        swing(c, "hair_braid_" + n, np.concatenate([P[2:], [end - [0, 0, 5]]])[::2], 5.0, ("hair_tail",), SOFT)
    wisps(c)
    c.bangs((("fringe5", (-6.6, -1.4), (-8.6, -2.4), (8.0, 9.0)), ("bang1", (-3.0, 3.0), (-3.4, 3.4), (8.7, 8.7), -.1), ("fringe3", (1.4, 6.6), (2.4, 8.6), (9.0, 8.0))), top=18.8, lift=.45, ring=16.6, rows=13)
    c.temple(1, "tuft2", 2.4, (7.6, 7.1, 6.8, 6.6), (9.3, 9.3, 8.7, 7.6), (4.6, 2.0), 12.6, -.2), c.temple(-1, "tuft3", 2.4, (7.6, 7.1, 6.8, 6.6), (9.3, 9.3, 8.7, 7.6), (4.6, 2.0), 12.6, -.2)


def flipped(c):
    """夏鸣：蓬松的短发，从腮边起一层层往外翘，后颈贴着脖子收成一排尖；头顶弯一根呆毛。"""
    c.base()
    for p, a, b, z in (("bob6", 98, 148, -4.8), ("tuft9", 140, 184, -6.6), ("bob6", 176, 222, -6.2), ("bob6", 212, 262, -4.6)):
        c.fall(p, a, b, z, top=9.0, lift=-.2, flip=(4.0, 58, 1.1), name="nape", rows=13, near=.3)
    for p, a, b, z, L, d in (("bob3", 56, 104, -2.4, 6.5, 100), ("bob3", 94, 142, -3.4, 6.0, 82), ("bob1", 218, 266, -3.2, 6.0, 82), ("bob1", 256, 304, -2.2, 6.5, 100)):
        c.fall(p, a, b, z, top=11.0, lift=-.1, flip=(L, d, .8), name="nape", rows=16, near=.3)
    for p, a, b, z, L, d in (("crown7", 56, 102, 3.8, 7.5, 118), ("crown7", 96, 142, 2.6, 7.0, 96), ("crown6", 136, 184, .2, 6.5, 60), ("crown5", 178, 226, .4, 6.5, 60), ("crown6", 220, 264, 2.6, 7.0, 96), ("crown5", 258, 304, 4.0, 7.5, 118)):
        c.fall(p, a, b, z, flip=(L, d, .75), ring=16.8, rows=20, wide=14, cup=.10)
    shag(c, (("tuft8", 74, 26, 8.6, None, .5, 5.0, 96), ("tuft3", 108, 32, 6.4, None, .45, 5.5, 84), ("tuft6", 146, 30, 4.4, None, .4, 5.0, 56), ("tuft1", 180, 30, 5.2, None, .5, 5.0, 50), ("tuft6", 212, 30, 4.0, None, .4, 5.0, 56), ("tuft2", 250, 32, 6.2, None, .45, 5.5, 84), ("tuft4", 286, 26, 9.0, None, .5, 5.0, 96)), ring=16.8, rows=17)
    c.bangs((("bang9", (-8.4, -3.4), (-9.2, -4.8), (4.6, 7.0)), ("bang3", (2.6, 8.4), (4.0, 9.2), (7.0, 4.6)), ("bang1", (-5.0, .8), (-5.2, .8), (6.4, 6.4), .1), ("bang4", (-.6, 3.6), (-1.0, 3.4), (6.2, 6.8), .25), ("bang6", (2.0, 5.8), (2.6, 6.8), (6.4, 6.0), .2)), rows=15)
    spikes(c, ((78, 5.2, 3.4, 4.2, 10), (96, 2.4, .4, 4.0, 12), (110, -.4, -2.6, 3.0, 8), (282, 5.6, 3.8, 4.2, -10), (264, 2.0, .2, 4.0, -12), (250, -.6, -2.8, 3.0, -8), (150, 2.6, .2, 3.0, 8), (184, 4.0, 1.4, 3.0, -6), (212, 2.2, -.2, 3.0, -8)))
    c.temple(1, "bang6", -1.2, (6.7, 6.0, 5.6, 6.6), (10.4, 10.4, 10.0, 10.6), (7.5, 1.4)), c.temple(-1, "bang2", -1.2, (6.7, 6.0, 5.6, 6.6), (10.4, 10.4, 10.0, 10.6), (7.5, 1.4))
    c.loop(((-.2, .6, 23.0), (-.2, 1.2, 25.6), (1.0, 3.2, 28.0), (3.4, 5.8, 28.6), (5.4, 7.8, 27.0), (6.0, 8.8, 25.0)), .8)
    skirting(c, (80, 135, 180, 225, 280), 6, -2.5, 2, 6.0)


def sleepy(c):
    """沈望舒：蓬蓬的短发，耳朵上面两边支着翅膀，往下一层层收到脖子上；后脑勺睡翘一撮。"""
    c.base()
    for p, a, b, z in (("bob3", 60, 108, -4.4), ("bob6", 102, 150, -6.0), ("bob2", 144, 184, -7.0), ("bob5", 178, 218, -6.8), ("bob6", 210, 258, -5.8), ("bob1", 252, 300, -4.2)):
        c.fall(p, a, b, z, top=10.5, lift=-.2, flip=(4.0, 46, 1.2), name="nape", rows=15)
    for p, a, b, z, d in (("crown7", 58, 106, 2.0, 88), ("crown5", 98, 146, -.4, 66), ("crown6", 138, 186, -2.2, 40), ("crown5", 178, 224, -1.4, 44), ("crown7", 216, 262, -.6, 66), ("crown6", 254, 302, 2.4, 88)):
        c.fall(p, a, b, z, flip=(6.0, d, .8), ring=16.8, rows=20, wide=13, cup=.12)
    shag(c, (("tuft8", 72, 28, 8.4, None, .5, 6.0, 98), ("tuft3", 106, 32, 5.2, None, .45, 5.5, 84), ("tuft6", 146, 30, 3.6, None, .4, 4.5, 50), ("tuft6", 212, 30, 4.2, None, .4, 4.5, 50), ("tuft2", 252, 32, 5.6, None, .45, 5.5, 84), ("tuft4", 288, 28, 8.0, None, .5, 6.0, 98)), ring=16.8, rows=17)
    shag(c, (("tuft8", 84, 26, 4.4, 12.0, .3, 5.0, 100), ("tuft4", 276, 26, 4.8, 12.0, .3, 5.0, 100)))
    c.bangs((("fringe5", (-8.4, -3.2), (-9.0, -4.0), (4.4, 6.4)), ("bang3", (2.4, 8.4), (3.4, 9.0), (6.6, 4.4)), ("bang1", (-4.8, .8), (-5.0, .6), (6.2, 6.0), .1), ("fringe4", (-1.0, 3.8), (-1.0, 4.2), (5.8, 6.4), .2)), rows=15)
    spikes(c, ((76, 9.6, 8.0, 3.8, 10), (92, 5.4, 3.6, 3.4, 10), (106, 1.6, -.6, 2.6, 8), (284, 9.4, 7.8, 3.8, -10), (268, 5.6, 3.8, 3.4, -10), (254, 1.4, -.8, 2.6, -8), (150, 4.0, 1.6, 2.4, 8), (184, 5.4, 3.0, 2.4, -6), (214, 3.4, 1.0, 2.4, -8)))
    c.temple(1, "bang6", -5.0, (6.9, 6.3, 6.0, 6.4), (10.4, 10.4, 9.6, 8.6), (7.2, 1.4)), c.temple(-1, "bang2", -5.0, (6.9, 6.3, 6.0, 6.4), (10.4, 10.4, 9.6, 8.6), (7.2, 1.4))
    c.loop(((-.2, -7.4, 20.4), (.0, -10.6, 22.0), (.8, -12.6, 24.6), (2.6, -12.9, 27.4), (5.2, -12.2, 28.6), (7.2, -11.2, 27.4), (7.7, -10.6, 25.6)), 1.7)
    c.loop(((-.6, -7.8, 20.4), (-.6, -11.4, 21.6), (.2, -14.0, 23.6), (1.4, -14.8, 26.0)), 1.2, rows=9)
    skirting(c, (80, 135, 180, 225, 280), 6, -3, 2, 6.0)


def hime(c):
    """殷半夏：黑直长发过腰，发尾中间长两边短；齐刘海，两颊公主切到腮边，下面接一束细的，扎白绳，垂到斗篷前面。"""
    c.base()
    low = -48
    for p, a, b, z, l in (("crown2", 104, 146, (-41, -45.5), -.2), ("crown3", 214, 256, (-45.5, -41), -.2), ("crown1", 140, 182, (-45, low), 0), ("crown4", 178, 220, (low, -45), 0), ("crown3", 62, 110, (-34, -41), .1), ("crown2", 250, 298, (-41, -34), .1)):
        c.fall(p, a, b, z, lift=l, ring=17.0, rows=30, cols=5)
    c.bangs((("bob4", (-8.4, -2.6), (-9.6, -3.0), (8.4, 8.7)), ("bob4", (2.6, 8.4), (3.0, 9.6), (8.7, 8.4)), ("bob2", (-3.4, 3.4), (-3.8, 3.8), (8.5, 8.5), .1)), rows=14, bow=1.0, lift=.3)
    for s, n in ((1, "side_l"), (-1, "side_r")):
        c.temple(s, "sleek3", 3.0, (7.2, 6.6, 6.2, 6.2), (9.3, 10.4, 10.2, 9.2), (6.4, .8), 15.0, .0, rows=12)
        P = [(s * x, d, z) for x, d, z in ((8.7, .8, 8.0), (8.5, 1.4, 4.6), (8.2, 2.6, 1.6), (7.9, 5.0, -1.4), (7.5, 8.2, -4.6), (7.1, 10.4, -8.4), (6.9, 11.2, -12.6))]
        c.lock("sleek1", P, 4.2, "front", free=2.0, near=.4)
        swing(c, n, P[2:], 4.0)
    skirting(c, (84, 130, 180, 230, 276), 0, low + 6, 6, 6.5, SOFT)


def wavy_tail(c):
    """闻风：扎得很高的大马尾，盖过头顶甩到左肩后面，发梢散着；眼前碎刘海，鬓边两绺长的。"""
    core = pony(c, (.4, -8.2, 20.4), ((.4, -8.6, 21.0), (1.0, -10.4, 23.0), (2.4, -12.8, 23.4), (4.6, -14.6, 20.4), (6.4, -15.0, 14.8), (7.2, -15.1, 9.0), (7.2, -15.2, 3.0), (6.8, -15.6, -3.0), (6.0, -16.3, -8.6), (5.0, -17.0, -13.6)), (1.4, 2.8, 4.0, 4.8, 5.1, 4.8, 4.0, 2.6),
                (("crown7", 190, 285, .95, 1), ("crown6", 75, 170, .97, 1), ("crown6", 250, 345, .98, 1.1), ("crown7", 15, 110, .90, 1.1), ("tuft3", 130, 230, 1.0, 1.1), ("crown5", 310, 410, 1.0, 1.1)), wave=1.0)
    for u, a, r in ((.34, 95, 2.0), (.52, 80, 2.6), (.66, 110, 2.6), (.80, 70, 2.4), (.46, 265, 2.2), (.62, 285, 2.6), (.76, 250, 2.4), (.58, 0, 2.4), (.72, 185, 2.4)):      # 马尾边上散出来的
        c.loop([core.at(np.array([u + k]), a, 1 + q / 4.6)[0] for k, q in ((-.07, -.9), (-.03, .1), (.03, r * .5), (.075, r))], 2.0, "wisp", rows=6, taper=1.7, shine=False)
        c.cards[-1].update(part="hair_tail", home=core)
    c.bangs((("bang9", (-7.6, -3.0), (-8.8, -4.6), (4.4, 7.2)), ("bang3", (1.8, 7.4), (3.0, 8.8), (7.2, 4.6)), ("bang2", (-4.6, .4), (-5.2, .2), (6.4, 7.2), .1), ("bang5", (-.6, 3.6), (-1.0, 3.8), (6.8, 6.6), .25)), top=18.6, lift=.5, ring=16.4, rows=15)
    for s, p, q, z in ((1, "bang6", "bang8", .6), (-1, "bang2", "bang8", 1.0)):
        c.temple(s, p, z, (6.4, 7.6, 7.2, 7.0), (8.4, 10.0, 9.6, 8.2), (5.6, 2.0), 17.4, .35, rows=15, root=True, ring=16.4)
        c.temple(s, q, z - 3.6, (7.4, 8.4, 7.8, 7.4), (8.6, 10.2, 9.8, 8.6), (3.8, 1.6), 17.0, .25, rows=15, root=True, ring=16.4)
    spikes(c, ((64, 15.6, 14.4, 2.0, 8), (296, 15.0, 13.8, 2.0, -8)), 1.7)


WEAR = {
    "band_vocal": Style(flipped, ("#4F1526", "#772A3C", "#8E394E", "#A5495F", "#B3526A", "#C6677D", "#E093A2"), volume=1.09, side=1.06, taper=.36, shade="#D6B9CF", under="#C79DB2"),
    "astro": Style(sleepy, ("#564D63", "#7F7686", "#968C9D", "#B1A6B9", "#BFB3C7", "#CDC3D3", "#E4DDE9"), volume=1.03, taper=.72, shade="#D4CCDF", under="#BEB2CB"),
    "occult_head": Style(hime, ("#1B1922", "#2A2732", "#34313C", "#3B3742", "#423F4A", "#4C4856", "#6A6578"), volume=1.0, drape=_CAPE, tie=(((8.15, 2.5, 2.2), (0, .06, -1), 1.5, .24, 0), ((-8.15, 2.5, 2.2), (0, .06, -1), 1.5, .24, 0)), tie_color="#F4F2F6", shade="#CFCADF"),
    "reporter": Style(wavy_tail, ("#43301F", "#634834", "#7D604A", "#9E7E65", "#B9977B", "#CBAC90", "#F0DAC2"), volume=1.03, tight=True, hairline=_EAR, tie=(((.5, -9.2, 22.0), (0, -.5, .87), 1.9, .6, 0),), tie_color="#33313A", shade="#CFC0DC", under="#C0A6B0"),
    "crowd_girl_a": Style(mid_long, NEUTRAL, BROWN, drape=_BACK),
    "crowd_girl_b": Style(high_tail, NEUTRAL, BLACK, tight=True, hairline=_EAR, tie=(((0, -10.6, 20.0), (0, -.8, .8), 1.8, .95, .20),), tie_color="#5C86C8"),
    "crowd_girl_c": Style(braids, NEUTRAL, CHESTNUT, tight=True, hairline=_EAR, tie=(((7.4, -4.0, 1.2), (.4, .3, -1), 1.35, .34, 0), ((-7.4, -4.0, 1.2), (-.4, .3, -1), 1.35, .34, 0), ((8.2, 11.1, -23.2), (0, .15, -1), 1.0, .32, 0), ((-8.2, 11.1, -23.2), (0, .15, -1), 1.0, .32, 0)),
                          tie_color="#2E4A86"),
}
COLORS = {"crowd_girl_a": (("茶棕", BROWN), ("黑", BLACK), ("亚麻", LINEN)), "crowd_girl_b": (("黑", BLACK), ("栗", CHESTNUT), ("亚麻", LINEN)), "crowd_girl_c": (("栗", CHESTNUT), ("茶棕", BROWN), ("黑", BLACK))}


def recolor(who):
    """路人的几种发色 {名字: (base, shade)}，写进 variants。"""
    return {n: (c, _by(c, WEAR[who].shade)) for n, c in COLORS[who]}
