"""头发：先定一层蓬松后的外壳，每一束是贴着外壳走的实心发片，分叉后各自收尖；贴图按束画进一张图集。

单位厘米，坐标 (x, d, z)，和 head.py 一致：下巴尖 z=0，d 朝脸前为正，x 正是人物左侧。

    build(b=None, style=Style()) -> [hair_cap, hair, hair_clip, hair_ahoge, hair_wisp]      按名字取，关掉的部件不在列表里
    mats(texdir, style=Style()) -> {"hair": Mat, "hair_clip": Mat}

换颜色、蓬松、长短、发夹、呆毛、链数：改 Style。
换发型：写一个 cut(shell) -> [Lock] 交给 Style.cut。Lock.path 是从发根到主发尖的控制点，用 shell 上的落点来写：
root(方位) 发旋一圈，top(x, d) 头顶，front / back(x, z) 正面和背面，side(d, z, 离开外壳多远, 左 1 右 -1) 侧面，at(方位, z) 任意方位；
方位 0 是正前，90 是人物左侧。上层贴着外壳，压在下面的束至少往里收 1.6 厘米，等过了上层的发尖再浮出来。
layer 决定怎么画、跟谁动：bang 跟头，side 归鬓角链，top / mid / nape 按方位归后面的链。
"""
import functools
import math
import os
from dataclasses import dataclass

import numpy as np
from scipy.interpolate import CubicSpline, LinearNDInterpolator, NearestNDInterpolator, PchipInterpolator
from scipy.ndimage import distance_transform_edt, gaussian_filter, gaussian_filter1d, map_coordinates, zoom
from scipy.spatial import cKDTree

import head as H
import mesh
from parts import Mat, Part

CHIN = 1.409
# 外壳（照设定图的剪影量的），从下往上每行是 高度、前深、半宽、后深、最宽处的深度；最上一行收成发旋
SHELL = np.array([
    [-9.0, 6.0, 8.2, -9.4, -1.5],
    [-7.0, 6.3, 8.5, -9.8, -1.5],
    [-5.0, 6.8, 8.9, -10.4, -1.5],
    [-3.0, 7.4, 9.5, -11.2, -1.5],
    [-1.0, 8.0, 10.2, -12.1, -1.5],
    [1.0, 8.6, 10.9, -12.95, -1.5],
    [3.0, 9.1, 11.45, -13.65, -1.5],
    [5.0, 9.5, 11.85, -14.1, -1.5],
    [7.0, 9.8, 12.0, -14.3, -1.5],
    [9.0, 10.05, 11.85, -14.25, -1.5],
    [11.0, 10.2, 11.4, -14.0, -1.5],
    [13.0, 10.15, 10.65, -13.5, -1.48],
    [15.0, 9.8, 9.65, -12.7, -1.42],
    [16.8, 9.1, 8.6, -11.7, -1.32],
    [18.4, 8.05, 7.45, -10.5, -1.15],
    [19.8, 6.8, 6.2, -9.1, -0.92],
    [21.0, 5.45, 4.95, -7.55, -0.62],
    [22.0, 4.05, 3.7, -5.85, -0.28],
    [22.75, 2.7, 2.45, -3.95, 0.08],
    [23.2, 1.5, 1.2, -1.75, 0.32],
    [23.35, 0.4, 0.0, 0.4, 0.4],
])


def smooth(x):
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


def unit(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


# ---- 外壳和头皮 ---------------------------------------------------------------------------------------
class Field:
    """一层光滑曲面的带符号距离：外正里负。"""

    def _tree(self, p, n):
        m = p[:, 0] > 1e-6
        self.p = np.concatenate([p, p[m] * [-1, 1, 1]])
        self.nrm = np.concatenate([n, n[m] * [-1, 1, 1]])
        self.t = cKDTree(self.p)

    def sd(self, q):
        q = np.asarray(q, float)
        d, i = self.t.query(q, k=8)
        w = 1 / (d ** 2 + 1e-3)
        w /= w.sum(-1, keepdims=True)
        n = unit((self.nrm[i] * w[..., None]).sum(-2))
        return (((q[..., None, :] - self.p[i]) * self.nrm[i]).sum(-1) * w).sum(-1), n


class Shell(H.Surface, Field):
    """头发外壳。front / back / side / top 是从那个方向看过去的落点，描设定图时直接照着写坐标。"""

    def __init__(self, table=SHELL, n=(2.2, 2.1)):
        t = np.asarray(table, float)
        k = np.ones(len(t))
        self.pole, self.n, self.e = t[-1, 1], len(t), n
        self.s = CubicSpline(np.arange(len(t)), np.stack(
            [t[:, 0], t[:, 1], t[:, 0], t[:, 2], t[:, 4], t[:, 0], t[:, 3], k * n[0], k * n[1]], -1), axis=0, bc_type="natural")
        self._r = np.linspace(0, len(t) - 1, 3000)
        self._q = self.s(self._r)
        th, r = np.meshgrid(np.arange(0, 180.1, 2.5), np.linspace(0, len(t) - 1.02, 190), indexing="ij")
        th, r = th.ravel(), r.ravel()
        p, nn = self.base(th, r), self.normal(np.clip(th, .1, 179.9), r)
        p[:, 0] = np.abs(p[:, 0])
        nn[p[:, 0] < 1e-6, 0] = 0
        self._tree(p, nn)

    def row(self, z):
        q = self.s(np.interp(z, self._q[:, 0], self._r))
        return q[1], q[3], q[6], q[4]

    def lift(self, x, d, z, off):
        p = np.array([x, d, z], float)
        return p + self.sd(p)[1] * off if off else p

    def _sec(self, a, e):
        return math.sqrt(max(1 - min(a, 1) ** e, 0)) ** (2 / e)

    def front(self, x, z, off=0.0):
        f, w, _, m = self.row(z)
        return self.lift(x, m + (f - m) * self._sec(abs(x) / w, self.e[0]), z, off)

    def back(self, x, z, off=0.0):
        _, w, b, m = self.row(z)
        return self.lift(x, m + (b - m) * self._sec(abs(x) / w, self.e[1]), z, off)

    def side(self, d, z, off=0.0, k=1):
        f, w, b, m = self.row(z)
        e, r = (self.e[0], f) if d > m else (self.e[1], b)
        return self.lift(k * w * self._sec((d - m) / (r - m), e), d, z, off)

    def top(self, x, d, off=0.0):
        P = self.p[self.p[:, 2] > 12]
        g = ((P[:, :2] - [x, d]) ** 2).sum(1)
        i = np.argsort(g)[:6]
        w = 1 / (g[i] + 1e-4)
        return self.lift(x, d, float((P[i, 2] * w).sum() / w.sum()), off)

    def at(self, az, z, off=0.0):
        a = (az + 180) % 360 - 180
        p = self.base(np.array([abs(a)]), np.array([np.interp(z, self._q[:, 0], self._r)]))[0]
        return self.lift(abs(p[0]) * (1 if a >= 0 else -1), p[1], z, off)

    def root(self, az, r=.4, off=-.55):
        a = math.radians(az)
        return self.top(r * math.sin(a), self.pole + r * math.cos(a), off)


class Skull(Field):
    """带五官起伏的头面，给头发避让用。"""

    def __init__(self, face=None):
        f = face or H.Face()
        S = H.Surface(f.rings)
        th, r = np.meshgrid(np.arange(0, 180.1, 2.5), np.linspace(.2, S.n - 1.1, 150), indexing="ij")
        th, r = th.ravel(), r.ravel()
        p, n = S.base(th, r), S.normal(np.clip(th, .1, 179.9), r)
        p[:, 0] = np.abs(p[:, 0])
        dn, dd = H.features(f, p)
        p = p + n * dn[:, None]
        p[:, 1] += dd
        self._tree(p, n)


# ---- 一束头发 -----------------------------------------------------------------------------------------
@dataclass
class Lock:
    """一大束。path 是控制点，走到主发尖为止；tips 从左到右（从外面看）列出每个发尖。"""
    name: str
    path: list
    width: float
    tips: tuple = ((1, 1, 1, 0, 0),)     # (占宽份额, 从哪里分出去 0..1, 尖到哪里, 往旁边甩, 往外翘)；分叉写 1 的是主尖
    fan: float = 12.5                    # 离发根多远才张到全宽；0 表示从里层冒出来，不收根
    prof: tuple = (1, 1, 1)              # 分叉前再乘一条宽度曲线
    taper: float = .42                   # 只有一个尖时从哪里开始收
    tail: float = 1.5                    # 发尾收尖的弧度：1 是直着收，越大越鼓
    thick: float = .55                   # 整片中间鼓多高
    ridge: float = .30                   # 每个尖自己的脊，和半宽之比
    rows: tuple = (9, 5)                 # 分叉前、后各几段
    cols: int = 3                        # 每个尖正面几条面
    layer: str = "top"
    up: tuple = None                     # 不贴外壳的（呆毛）给一个起始朝向
    shine: tuple = None                  # 不过天使环的，另给一块高光：(沿长度位置, 长短厘米)
    hug: tuple = None                    # (a, b)：沿长度从 a 到 b 由跟着外壳改成跟着头面走，鬓角用


class Frame:
    """中心线和沿线的坐标架：T 沿发束，N 朝外，B 朝右（从外面看）。"""

    def __init__(self, shell, pts, up=None, skull=None, hug=None, M=141):
        self.shell, self.skull = shell, skull
        C = mesh.catmull(np.array(pts, float), M)
        d, n = shell.sd(C) if up is None else (None, None)                          # 给了 up 就不看外壳
        s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))])
        self.s, self.u = s, s / s[-1]
        self.h = smooth((self.u - hug[0]) / (hug[1] - hug[0])) if hug else np.zeros(M)
        self.loose = np.zeros(M)                                                  # 1 是自己垂着，不跟着外壳弯
        self.e = np.zeros(M)
        if hug:
            self.e, k = skull.sd(C)
            if up is None:
                n = unit(n * (1 - self.h[:, None]) + k * self.h[:, None])
        if up is not None:
            d, n = np.full(M, 99.0), np.tile(np.array(up, float), (M, 1))
        T = unit(np.gradient(C, axis=0))
        N, prev = np.empty_like(T), None
        for i in range(M):
            q = n[i] - T[i] * (n[i] @ T[i])
            l = np.linalg.norm(q)
            a = q / max(l, 1e-9)
            if prev is not None:
                g = unit(prev - T[i] * (prev @ T[i]))
                a = g if up is not None else unit(g + (a - g) * .16 * np.clip((l - .25) / .4, 0, 1))      # 翘起来的地方外壳法线不可靠，改为沿线平移
            N[i] = prev = a
        self.C, self.T, self.N, self.B, self.d = C, T, N, np.cross(T, N), d
        turn = np.concatenate([[0], np.arccos(np.clip((T[1:] * T[:-1]).sum(1), -1, 1))])
        self.m = self.u + .42 * np.cumsum(turn)                                   # 弯的地方多分几段

    def at(self, u):
        f = lambda A: np.stack([np.interp(u, self.u, A[:, k]) for k in range(3)], -1)
        return f(self.C), f(self.T), f(self.N), f(self.B), np.interp(u, self.u, self.d)

    def rows(self, a, b, n):
        ma, mb = np.interp([a, b], self.u, self.m)
        return np.interp(np.linspace(ma, mb, n + 1), self.m, self.u)

    def point(self, u, b, h):
        u, b, h = np.broadcast_arrays(np.asarray(u, float), np.asarray(b, float), np.asarray(h, float))
        c, t, n, bb, d = self.at(u)
        q = c + bb * b[..., None]
        nn = n
        a = np.interp(u, self.u, self.h)
        for fld, d0, k in ((self.shell, d, np.clip((3.2 - np.abs(d)) / 1.4, 0, 1) * (1 - a) * (1 - np.interp(u, self.u, self.loose))), (self.skull, np.interp(u, self.u, self.e), a)):
            if k.max() > 0:
                dq, nq = fld.sd(q)
                q = q - nq * ((dq - d0) * k)[..., None]                            # 宽的一片跟着头的弧度包过去
                nn = unit(nq - t * (nq * t).sum(-1, keepdims=True)) * k[..., None] + nn * (1 - k)[..., None]
        return q + unit(nn) * h[..., None]


def solid(shell, L, skull=None):
    """一束 -> 封闭的实心发片。"""
    fr = Frame(shell, L.path, L.up, skull, L.hug)
    tips = [tuple(t) + (0,) * (5 - len(t)) for t in L.tips]
    m = len(tips)
    share = np.array([t[0] for t in tips], float)
    cum = np.concatenate([[0], np.cumsum(share / share.sum())])
    split = [t[1] for t in tips]
    op = [min(split[j], split[j + 1]) for j in range(m - 1)]                      # 相邻两尖之间的沟从哪里张开
    start = [max([op[k] for k in (j - 1, j) if 0 <= k < m - 1], default=L.taper) for j in range(m)]
    top = max(start)
    base = fr.rows(0, top, L.rows[0])
    for x in set(op + start):
        base[1 + np.argmin(np.abs(base[1:] - x))] = x
    prof = PchipInterpolator(np.linspace(0, 1, len(L.prof)), L.prof)

    def W(u):
        s = u * fr.s[-1]
        g = max(math.sin(min(s / L.fan, 1) * math.pi / 2), .04) ** .9 if L.fan else .62 + .38 * smooth(s / 3.0)
        return L.width * g * float(prof(np.clip(u / top, 0, 1)))
    F1 = np.array([-1, -.42, .42, 1]) if L.cols == 3 else np.linspace(-1, 1, L.cols + 1)
    V, UV, back, F, thin, memo, wall = [], [], [], [], [], {}, {}

    def add(u, b, h, x, key=None, bk=0.0, ink=1.0):
        if key in memo:
            return memo[key]
        V.append((u, b, h)), UV.append(x), back.append(bk), thin.append(ink)
        if key is not None:
            memo[key] = len(V) - 1
        return len(V) - 1
    for j in range(m):
        c0, c1, t0, end, main = cum[j], cum[j + 1], start[j], tips[j][2], split[j] >= 1
        us = list(base[base <= t0 + 1e-9])
        prev = None
        for ri, u in enumerate(us + list(fr.rows(t0, end, L.rows[1])[1:])):
            if L.fan and ri == 0:                                                     # 从发旋出来的，发根收成一点
                continue
            t = np.clip((u - t0) / max(end - t0, 1e-6), 0, 1)
            w = W(u)
            hw = (c1 - c0) * w / 2 * max(1 - t ** L.tail, 0)
            cen = ((c0 + c1) / 2 - .5) * w * (1 - (smooth(t) if main else 0)) + tips[j][3] * t ** 1.7
            up = tips[j][4] * t ** 1.9
            if t >= 1 - 1e-9:
                k = add(u, cen, up, (c0 + c1) / 2, ink=.25)
                a, b = prev
                F += [[a[i], a[i + 1], k] for i in range(len(a) - 1)] + [[b[i + 1], b[i], k] for i in range(len(b) - 1)]
                F += ([[b[0], a[0], k]] if a[0] != b[0] else []) + ([[a[-1], b[-1], k]] if a[-1] != b[-1] else [])
                break
            g = math.sqrt(max(w / L.width, 0)) * (1 - .85 * smooth(t)) * (smooth(u * fr.s[-1] / 10) if L.fan else 1)
            sx = (c0 + (c1 - c0) * (F1 + 1) / 2) * 2 - 1
            hs = up + L.thick * g * (1 - sx ** 2) + L.ridge * hw * (1 - np.abs(F1) ** 2.2) * smooth(u / max(t0, 1e-6)) ** .8
            shared, fine = ri < len(us), 1 - .7 * smooth((t - .35) / .65)
            ids = []
            for a, f in enumerate(F1):
                gv = j - 1 if a == 0 else j if a == len(F1) - 1 else -1
                key = ("f", ri, gv) if shared and 0 <= gv < m - 1 and u <= op[gv] + 1e-9 else None
                ids.append(add(u, cen + hw * f, hs[a], c0 + (c1 - c0) * (f + 1) / 2, key, ink=fine))
            bk = []
            for f, gv, k, h in ((-1, j - 1, ids[0], hs[0]), (1, j, ids[-1], hs[-1])):
                if not 0 <= gv < m - 1:
                    bk.append(k)
                    continue
                shut = shared and u <= op[gv] + 1e-9
                tg = .20 * math.sqrt(w / L.width) * (1 - .8 * smooth(3 * (u - op[gv]) / max(end - op[gv], 1e-6)))
                bk.append(add(u, cen + hw * f * (1 if shut else .97), h - tg, c0 if f < 0 else c1, ("b", ri, gv) if shut else None, 1.0, fine))
            if m == 1 or not shared:                                              # 单独一根时背面也有脊，截面是菱形
                bk.insert(1, add(u, cen, (hs[0] + hs[-1]) / 2 - .30 * hw, (c0 + c1) / 2, None, 1.0, fine))
            if prev is None:
                k = add(0 if L.fan else u, 0, 0, .5, "root", 0.0 if L.fan else 1.0)
                F += [[ids[a + 1], ids[a], k] for a in range(len(ids) - 1)] + [[bk[a], bk[a + 1], k] for a in range(len(bk) - 1)]
            else:
                a, b = prev
                F += [[a[i], a[i + 1], ids[i + 1], ids[i]] for i in range(len(ids) - 1)]
                if len(b) == len(bk):
                    F += [[b[i + 1], b[i], bk[i], bk[i + 1]] for i in range(len(bk) - 1)]
                else:
                    F += [[b[1], b[0], bk[0], bk[1]], [b[1], bk[1], bk[2]]]
                if j > 0 and u > op[j - 1] + 1e-9:
                    wall[len(F)] = smooth(t / .6)
                    F.append([b[0], a[0], ids[0], bk[0]])
                if j < m - 1 and u > op[j] + 1e-9:
                    wall[len(F)] = smooth(t / .6)
                    F.append([a[-1], b[-1], bk[-1], ids[-1]])
            prev = (ids, bk)
    A = np.array(V)                                                                # 背面的 UV 挪到发根那段深色上，掀起来看不到天使环
    P = fr.point(A[:, 0], A[:, 1], A[:, 2])
    if volume(P, F) > 0:                                                          # d 朝前，换到世界坐标会翻一次面
        F = mesh.flip(F)
    back = np.array(back)
    return dict(v=P, f=F, uv=np.stack([np.array(UV, float), A[:, 0] * np.where(back > 0, .10, 1)], -1), back=back, u=A[:, 0], frame=fr, lock=L, thin=np.array(thin), wall=wall,
                grooves=[(cum[j + 1], op[j]) for j in range(m - 1)])


def volume(v, f):
    vol = 0.0
    for q in f:
        for i in range(1, len(q) - 1):
            vol += np.dot(v[q[0]], np.cross(v[q[i]], v[q[i + 1]]))
    return vol / 6


# ---- 女主角的发型 --------------------------------------------------------------------------------------
def curl(pts, length, angle, out=None, power=1.25, n=5):
    """在一串控制点后面接一段翘起来的发尾：从原方向逐渐转向 out，共转 angle 度。"""
    p = np.array(pts, float)
    c = mesh.catmull(p, 40)
    t = unit(c[-1] - c[-3])
    o = unit(np.array([p[-1][0], p[-1][1] + 1.5, 0.0])) if out is None else unit(np.array(out, float))
    o = unit(o - t * (o @ t))
    q, k = c[-1].copy(), np.linspace(0, 1, 41)
    res = []
    for i in range(1, 41):
        a = math.radians(angle) * ((k[i] + k[i - 1]) / 2) ** power
        q = q + (t * math.cos(a) + o * math.sin(a)) * length / 40
        if i % (40 // n) == 0:
            res.append(q.copy())
    return list(pts) + res


def wolf_bob(sh):
    """蓬松微乱、长到领口的短发。坐标照设定图四个方向描的。"""
    F, K, S, A = sh.front, sh.back, sh.side, sh.at
    X = lambda *p: np.array(p, float)
    # 发旋：根都收到一点往里陷，离开一圈先拱起来再落下去
    R = lambda az, off=-1.4: sh.root(az, .22, off)
    T = lambda x, d, off=0.0: sh.top(x, d, off + .30 * max(0, 1 - abs(math.hypot(x, d - sh.pole) - 2.2) / 1.6))
    out = []

    def L(name, path, width, tips=((1, 1, 1),), **k):
        out.append(Lock(name, path, width, tips, **k))

    def two(k, tips):                                                             # 左右对称的束，右边把发尖次序和侧甩反过来
        t = [tuple(q) + (0,) * (5 - len(q)) for q in tips]
        return t if k > 0 else [(q[0], q[1], q[2], -q[3], q[4]) for q in t[::-1]]

    def push(path, a, j0=0):                                                      # 整条往外（负数往里）挪，a 可以逐点给
        return [q + sh.sd(q)[1] * (a(j) if callable(a) else a if j >= j0 else 0) for j, q in enumerate(np.array(path, float))]
    # ---- 刘海：中间两束交叉成一个楔形，落到两眼之间；两边各一束让开眼睛，扫到眼尾 ----
    g = dict(layer="bang", fan=12, prof=(1, 1, 1.03, .95, .66), tail=1.35, rows=(19, 9))
    L("bang_b", [R(14), T(.3, 1.8, -.28), T(.6, 3.4, -.35), F(1.0, 20.2, -.3), F(1.4, 17.4, -.15), F(1.4, 14.6, -.15), F(1.15, 12.1, -.4), F(.5, 9.8, -.85), F(-1.1, 6.9, -1.35)], 4.4,
      ((1.9, 1, 1), (1.2, .78, .94, .5, .1)), **g)
    L("bang_a", [R(-14), T(-.3, 1.8, -.20), T(-.65, 3.4, -.15), F(-1.3, 20.2, .05), F(-2.0, 17.4, .25), F(-2.1, 14.7, .25), F(-1.7, 12.3, .05), F(-.6, 9.8, -.35), F(1.7, 6.8, -.95)], 4.4,
      ((1.2, .80, .95, -.5, .1), (1.9, 1, 1)), **g)
    g.update(prof=(1, 1, 1.03, .98, .80), tail=1.1, rows=(19, 10))
    for k, n, w in ((-1, "r", 5.4), (1, "l", 5.9)):                               # 扫到外眼角外面收尖，正侧面看也不挡眼珠
        top = [R(-30), T(-1.5, 3.0, -.5), F(-3.25, 20.0, -.25), F(-4.6, 17.4, -.1), F(-5.65, 14.6, -.1)] if k < 0 else [R(30), T(1.4, 3.0, -.2), F(3.2, 20.0, .1), F(4.45, 17.4, .25), F(5.5, 14.6, .25)]
        L("bang_" + n, top + [F(k * 6.4, 12.1, -.2), X(k * 6.95, 7.1, 10.0), X(k * 7.05, 5.95, 7.9), X(k * 6.65, 4.95, 5.7)], w,
          two(-k, ((1.5, 1, 1), (1.2, .74, .88, .45, .1), (.9, .60, .72, .6, 0))), **g)
    g = dict(layer="bang", fan=0, thick=.22, ridge=.34, prof=(1, 1, .95), taper=.42, tail=1.25, rows=(5, 8), cols=2)
    L("bang_c", [F(3.2, 17.0, -1.3), F(3.35, 14.8, -1.2), F(3.35, 12.6, -1.15), F(3.1, 10.7, -1.2), F(2.45, 8.9, -1.45)], 1.5, **g)
    L("bang_d", [F(-3.3, 17.0, -1.3), F(-3.5, 14.8, -1.2), F(-3.55, 12.6, -1.15), F(-3.35, 11.0, -1.2), F(-2.8, 9.5, -1.45)], 1.4, **g)
    g = dict(layer="bang", fan=0, thick=.10, ridge=.34, prof=(.5, 1, 1), taper=.40, tail=1.05, rows=(5, 8), cols=2)
    for i, (w, pts) in enumerate([                                                # 额头空档里的细丝
            (.55, [F(-2.3, 17.2, -.5), F(-2.75, 14.8, -.25), F(-3.0, 12.4, -.3), F(-2.8, 10.3, -.55), F(-2.1, 8.3, -1.1)]),
            (.42, [F(-4.4, 16.4, -.5), F(-5.0, 14.0, -.3), F(-5.0, 11.8, -.4), F(-4.5, 9.8, -.8), F(-3.8, 8.6, -1.2)]),
            (.50, [F(2.5, 17.2, -.6), F(3.0, 14.8, -.3), F(3.1, 12.4, -.35), F(2.7, 10.3, -.7), F(1.9, 8.0, -1.25)]),
            (.42, [F(4.5, 16.4, -.4), F(5.0, 14.0, -.2), F(4.9, 11.8, -.35), F(4.3, 9.8, -.8), F(3.5, 8.7, -1.2)])]):
        L("bang_s%d" % i, pts, w, **g)
    # ---- 鬓：最靠前的两束，从发旋拱起来压着刘海根部，垂在耳朵前面 ----
    for k, n in ((-1, "r"), (1, "l")):
        L("temple_in_" + n, [A(k * 38, 18.0, -1.2), A(k * 39, 16.4, -.9), A(k * 40, 14.8, -.7), X(k * 7.6, 6.1, 13.0), X(k * 7.5, 5.6, 11.4), X(k * 7.3, 4.9, 9.8), X(k * 7.1, 4.2, 8.4), X(k * 6.8, 3.7, 7.2)], 3.6, thick=.25,
          prof=(1, 1, .92), taper=.66, tail=1.5, fan=0, rows=(9, 7), layer="side", hug=(.3, .5))
        L("temple_" + n, [R(k * 38), T(k * 1.05, 1.5, -.35), T(k * 2.5, 2.8), F(k * 4.9, 19.9, .1), S(4.4, 17.4, -.15, k), S(4.4, 14.9, -.60, k), X(k * 8.15, 4.3, 12.4),
                          X(k * 7.7, 4.1, 10.2), X(k * 7.35, 4.1, 8.2), X(k * 6.95, 4.1, 6.4), X(k * 6.4, 4.5, 4.8), X(k * 5.6, 5.3, 3.4)], 6.2,
          two(k, ((.8, .62, .84, -.35, .1), (1.7, 1, 1), (1.2, .66, .86, .25, .1))), prof=(1, .98, .95, .90, .76), layer="side", rows=(21, 10), hug=(.22, .80))
        L("ear_" + n, [X(k * 8.3, .9, 14.4), X(k * 8.3, .8, 12.8), X(k * 8.2, .6, 11.2), X(k * 8.2, .2, 9.8), X(k * 8.35, -.3, 8.6), X(k * 8.4, -.8, 7.6)], 3.2,      # 盖住耳朵上沿
          two(k, ((1.2, .52, .82, -.2, 0), (1.5, 1, 1))), prof=(1, 1, .95, .8), taper=.45, tail=1.1, thick=.25, ridge=.2, layer="mid", fan=0, rows=(6, 7))
    # ---- 最外一层：从发旋放射，一束高一束低地搭着。耳后一束弯到领口前，后面两束末端翘出去 ----
    g = dict(prof=(1, 1, 1, .92, .72), tail=1.2, rows=(20, 10))
    for k, n in ((-1, "r"), (1, "l")):
        L("side1_" + n, [R(k * 66), T(k * 2.25, .3, 0), S(.8, 19.9, 0, k), S(-.15, 17, 0, k), S(-1.6, 14.2, -.15, k), S(-2.45, 11.4, -.35, k), S(-3.5, 8.6, -.45, k), S(-4.8, 5.8, -.5, k),
                         S(-5.4, 3.0, -.35, k), S(-5.0, .4, -.30, k), S(-4.2, -1.9, -.35, k), S(-3.2, -4.2, -.5, k)], 5.9,
          two(k, ((2.0, 1, 1), (1.3, .74, .92, .6, .2), (1.0, .68, .84, 1.0, .4))), **g)
        L("side2_" + n, curl([R(k * 94), T(k * 2.5, -1.7, .0), S(-3.0, 19.5, .05, k), S(-4.9, 16.5, .1, k), S(-6.6, 13.2, .15, k), S(-7.5, 10, .2, k), S(-7.9, 7.6, .15, k), S(-7.9, 6.0, .0, k)],
                             8.8, 78, (k * 1.0, -.16, 0)), 5.7, two(k, ((1.1, .68, .86, -.6, .2), (2.3, 1, 1))), **g)
    # 后脑勺三大片，发尾往中间收、互相压着，外侧各甩出一小撮
    g = dict(tail=1.2, rows=(19, 10), prof=(1, 1, 1, .92, .68))
    s3 = ((2.3, 1, 1), (1.1, .70, .88, .5, .2))
    top = lambda k: [R(k * 122), T(k * 1.75, -2.5, .1), T(k * 3.65, -5.2, .2), S(-7.4, 18.0, .25, k), S(-9.35, 15.0, .3, k)]
    L("side3_l", curl([*top(1), S(-10.7, 12.2, .3), K(6.8, 9.2, .3)], 8.4, 56, (.5, -1, 0)), 6.2, two(1, s3), **g)      # 左后这一处外翘最大
    L("side3_r", curl([*top(-1), S(-10.7, 12.4, .3, -1), K(-6.9, 9.6, .3), K(-6.6, 6.6, .3), K(-5.9, 4.0, .35)], 5.4, 46, (-.5, -1, 0)), 6.2, two(-1, s3), **g)
    L("back_l", [R(152), T(.9, -2.1, -.1), T(1.95, -5.1, -.1), K(2.9, 19.0, -.1), K(3.9, 16.6, -.1), K(4.1, 14, -.05), K(3.8, 11, 0), K(3.0, 8.4, .1), K(2.1, 5.8, .3), K(.1, 3.0, .7)], 5.8,
      ((1.0, .66, .84, -.6, .3), (2.4, 1, 1)), **g)
    L("back_r", [R(-150), T(-.95, -2.1, .05), T(-2.1, -5.1, .1), K(-3.1, 19.0, .1), K(-4.2, 16.6, -.1), K(-4.8, 14, -.1), K(-4.7, 11, -.1), K(-4.0, 8.2, -.05), K(-2.7, 5.2, .1), K(-.7, 2.0, .5)], 5.8,
      ((2.4, 1, 1), (1.0, .66, .84, .6, .3)), **g)
    L("back_c", [R(180), T(0, -2.3, .05), T(-.1, -5.4, .1), K(-.2, 19.2, .3), K(-.3, 16.6, .45), K(-.35, 14, .55), K(-.2, 11, .6), K(.3, 8.4, .65), K(1.3, 5.6, .9), K(2.9, 2.6, 1.4)], 5.6,
      ((2.4, 1, 1), (1.0, .66, .84, .5, .2)), **g)
    # ---- 搭在最外面的几束短的：剪影上部往外翘的就靠它们 ----
    g = dict(taper=.34, tail=1.15, thick=.55, prof=(1, 1, .9))
    L("over_r1", curl([R(-120), T(-2.2, -1.5, .1), S(-3.4, 20.6, .3, -1), S(-5.0, 18.6, .5, -1), S(-6.2, 16.6, .55, -1), S(-6.9, 15.2, .55, -1)], 6.4, 60, (-1, -.35, 0)), 2.2, rows=(9, 11), **g)
    L("over_r2", curl([R(-125), T(-2.15, -1.1, .1), T(-3.8, -2.3, .35), S(-4.6, 19.4, .5, -1), S(-6.0, 16.2, .6, -1), S(-6.8, 13.2, .6, -1), S(-7.0, 11.8, .6, -1)], 8.6, 62, (-1, -.55, 0)), 3.8, rows=(10, 11), **g)
    L("over_l", curl([R(82), T(2.35, -.9, .0), S(-1.6, 19.6, .3), S(-3.0, 16.2, .5), S(-3.9, 12.8, .55), S(-4.2, 10.0, .55)], 7.0, 74, (1, -.45, 0)), 2.8, rows=(9, 11), **g)
    g = dict(taper=.42, tail=1.2, thick=.5, prof=(1, 1, .9), rows=(8, 10))
    L("over_b1", curl([R(150), T(1.4, -3.1, .05), T(3.0, -5.9, .25), K(4.5, 17.4, .5), K(5.6, 14.8, .6), K(6.1, 13.2, .6)], 6.6, 60, (.3, -1, 0)), 2.2, **g)
    L("over_b2", curl([R(-140), T(-1.6, -2.6, .05), T(-3.3, -5.4, .3), S(-8.0, 17.4, .65, -1), S(-10.4, 13.6, .85, -1), S(-11.4, 9.6, .95, -1), K(-6.6, 6.6, .95)], 8.6, 56, (-.6, -1, 0)), 4.4, **g)
    # ---- 下层：从外层底下露出来的长尾，先往里收再外翘 ----
    for i, (az, zt, l, ang, tw, up, to, w, n) in enumerate([
            (103, 2.4, 7.6, 80, 4, -.5, 98, 4.8, 2), (118, .4, 7.6, 62, 8, -.1, 104, 4.6, 1), (133, 3.0, 8.4, 74, 5, .25, 140, 5.2, 2), (149, 1.4, 8.2, 66, 8, .1, 126, 4.8, 2), (165, 1.2, 7.8, 62, 7, .0, 140, 5.0, 2), (181, 2.4, 8.0, 72, 5, -.15, 176, 5.6, 2),
            (-101, 2.0, 7.8, 82, -4, -.5, -96, 4.8, 2), (-116, .2, 7.6, 64, -8, -.1, -102, 4.6, 1), (-132, 3.4, 8.4, 76, -5, .25, -156, 5.2, 2), (-148, 1.0, 8.2, 64, -8, .1, -174, 4.8, 2), (-168, 1.8, 7.8, 62, -7, .0, -138, 5.6, 2)]):
        q, sg, s = math.radians(to), 1 if az > 0 else -1, 2.6 * (-1) ** i
        tuck = {0: lambda j: -min(.9, .3 * j), 6: lambda j: -min(.9, .3 * j), 5: lambda j: .45 * (j > 2), 10: lambda j: -.35 * (j > 2)}.get(i, 0)      # 让开 side1；后面三片分出上下
        L("mid_%d" % i, push(curl([A(az - tw * 1.2, 18.6, -2.7), A(az - tw * 1.2, 16, -2.2), A(az - tw, 13, -1.8), A(az - tw * .7 + s, 10, -1.6), A(az - tw * .1 + s, 7.2, up - 1.35), A(az + tw * .4 - s, zt + 2.4, up - 1.05), A(az + tw * .7 - s, zt, up - .75)],
                                  l, ang, (math.sin(q), math.cos(q), 0)), tuck), w, two(sg if i % 3 else -sg, ((1.2, .66, .86, -.8, .4), (2.2, 1, 1))) if n == 2 else ((1, 1, 1),),
          prof=(1, 1, .95, .82) if n == 2 else (1, 1, .95), taper=.44, tail=1.15, layer="mid", fan=0, rows=(7, 9))
    for k, n in ((-1, "r"), (1, "l")):                                           # 耳垂底下绕到前面的一片，大面朝前，搭在领子两边
        L("front_" + n, [X(k * 8.4, -4.6, 13.4), X(k * 9.1, -4.3, 10.8), X(k * 9.6, -3.8, 8.2), X(k * 9.8, -3.1, 5.6), X(k * 9.4, -2.1, 3.1), X(k * 8.7, -.8, .7), X(k * 7.8, .7, -1.6), X(k * 6.9, 2.1, -3.6), X(k * 6.2, 3.2, -4.8)], 3.6,
          two(k, ((1.7, 1, 1), (1.2, .66, .86, .35, .1), (.9, .58, .74, .7, .2))), prof=(1, 1, .95, .8), taper=.45, tail=1.1, layer="mid", fan=0, rows=(8, 9), up=(k * .75, 1, 0))
    # ---- 后颈：贴着脖子垂到领口，末端搭在领子外面往两边撇 ----
    for i, (az, zt, l, ang, sw, to, w, n) in enumerate([
            (115, .4, 5.4, 52, -5, 98, 4.4, 1), (128, -.6, 6.2, 60, -8, 112, 4.8, 2), (146, .4, 6.2, 60, -7, 166, 4.6, 2), (163, -.8, 6.4, 58, -7, 128, 4.8, 2), (180, -1.0, 6.4, 56, 6, 176, 5.4, 2),
            (-163, -.6, 6.4, 58, 7, -130, 4.8, 2), (-146, .6, 6.2, 60, 7, -168, 4.6, 2), (-128, -.4, 6.2, 60, 8, -112, 4.8, 2), (-114, .2, 5.4, 52, 5, -98, 4.4, 1)]):
        lv, q, sg = -3.7 if i % 2 else -4.2, math.radians(to), 1 if az > 0 else -1
        L("nape_%d" % i, push(curl([A(az - sw * 1.4, 11, lv - 1.3), A(az - sw * .4, 7.4, lv - .2), A(az + sw * .4, 4.2, lv), A(az + sw * .4, zt + 1.6, lv + .5), A(az, zt, lv + 1.0)],
                                   l, ang, (math.sin(q), math.cos(q), 0)), -.8 if i == 4 else 0), w, two(sg if i % 2 else -sg, ((1.1, .60, .84, -.9, .3), (2.2, 1, 1))) if n == 2 else ((1, 1, 1),),
          prof=(1, 1, .95, .82) if n == 2 else (1, 1, .95), taper=.40, tail=1.15, layer="nape", fan=0, rows=(5, 9))
    for i, (az, zt) in enumerate([(143, -3.0), (161, -3.8), (180, -3.4), (-162, -4.0), (-144, -3.2)]):             # 后颈再垫一层，发尾之间不露脖子
        L("nape_in_%d" % i, [A(az, 9, -5.2), A(az, 6, -5.2), A(az, 3, -4.9), A(az, 0, -4.2), A(az, -2.2, -3.0), A(az, zt, -2.0)], 4.8, taper=.60, prof=(1, 1, 1), layer="nape", fan=0, rows=(3, 4))
    # ---- 几缕窄的压在大束的接缝上，大小才有主次 ----
    g = dict(taper=.36, tail=1.15, thick=.34, ridge=.34, prof=(1, 1, .9), rows=(12, 12), cols=2, fan=6)
    L("lock_1", [R(74, -1.75), T(2.1, -.2, .1), S(-.6, 19.8, .35), S(-2.8, 16.8, .5), S(-4.6, 13.6, .5), S(-5.7, 10.6, .45), S(-6.0, 7.8, .4), S(-5.4, 5.0, .4), S(-3.9, 2.8, .5)], 1.7, **g)
    L("lock_2", [R(-98, -1.75), T(-2.6, .0, -.5), S(-1.3, 19.6, -.3, -1), S(-3.0, 16.4, .1, -1), S(-4.6, 13.2, .5, -1), S(-5.6, 10.2, .45, -1), S(-5.4, 7.4, .4, -1), S(-4.4, 4.8, .4, -1), S(-2.7, 3.0, .5, -1)], 1.6, **g)
    L("lock_5", [R(-30), T(-1.4, 3.1, -.05), F(-3.6, 19.9, .5), F(-5.5, 17.2, .55), F(-7.0, 14.4, .4), F(-7.9, 11.6, .1), F(-7.7, 9.2, -.3), F(-7.0, 7.2, -.7)], 1.4, **g)
    L("lock_6", [R(60, -1.75), T(2.0, .7, .0), S(1.75, 20.3, .4), S(1.6, 18.2, .6), S(1.6, 16.0, .6), S(1.75, 14.0, .5), S(1.75, 12.2, .35), S(2.2, 10.6, .1)], 1.8, **{**g, "rows": (10, 9)})
    L("lock_7", [R(-60, -1.75), T(-2.0, .7, .0), S(1.75, 20.3, .4, -1), S(1.65, 18.2, .6, -1), S(1.65, 16.0, .6, -1), S(1.7, 14.0, .5, -1), S(1.75, 12.2, .35, -1), S(2.2, 10.6, .1, -1)], 1.9, **{**g, "rows": (10, 9)})
    # ---- 细碎的飞丝：设定图两侧那几根弧线 ----
    for i, (w, pts) in enumerate([
            (.26, [R(62, -1.55), T(2.1, 1.3, .1), S(1.3, 21.2, .7), S(.6, 18.4, 1.3), S(.2, 15.2, 1.7), S(.2, 12, 1.8), S(.8, 9.4, 1.2)]),
            (.24, [S(-1.8, 17.2, -.3), S(-2.3, 15.2, .7), S(-2.6, 12.6, 1.6), S(-2.8, 9.6, 2.3), S(-3.0, 6.8, 2.2), S(-3.4, 4.8, 1.1)]),
            (.26, [R(-58, -1.55), T(-2.1, 1.3, .1), S(1.4, 21.2, .7, -1), S(.8, 18.4, 1.3, -1), S(.4, 15.4, 1.6, -1), S(.6, 12.8, 1.4, -1), S(1.2, 11, .7, -1)]),
            (.24, [S(-2.6, 11.8, -.3, -1), S(-3.0, 9.8, .8, -1), S(-3.4, 7, 1.7, -1), S(-3.6, 4.4, 2.0, -1), S(-4.0, 2.2, 1.0, -1)])]):
        L("wisp_%d" % i, pts, w, taper=.45, fan=0, prof=(.4, 1, 1), thick=.03, ridge=.5, rows=(9, 9), cols=2, layer="wisp")
    return out


@dataclass(frozen=True)
class Style:
    dark: str = "#24242A"                # 根部和暗处
    mid: str = "#3D3D44"                 # 大面
    tip: str = "#62606B"                 # 发梢
    gloss: str = "#757282"               # 天使环
    line: str = "#1D1D23"                # 发丝线
    warm: str = "#7A6266"                # 刘海尖透出来的肤色
    shade: str = "#DCDBE4"               # 背光面，乘在贴图上
    ink: str = "#15141B"
    ink_w: float = 0.0008
    ring: tuple = (16.6, 2.7)            # 天使环的高度、齿长（厘米）
    clip: str = "#3FBF7F"
    has_clip: bool = True
    clip_at: tuple = (6.5, 12.9)         # 从正面看发夹在哪里 (x, z)
    has_ahoge: bool = True
    volume: float = 1.0                  # 蓬松程度
    length: float = 1.0                  # 垂下来的部分长短
    chains: int = 8                      # 后面分几条飘动链（两鬓和呆毛另算）
    hairline: tuple = ((0, 16.4), (30, 16.0), (48, 15.6), (60, 14.0), (71, 11.6), (80, 10.6), (96, 9.4), (106, 7.0), (126, 4.4), (145, 3.4), (180, 3.0))      # 底帽下沿：(方位, 高度)
    size: int = 2048
    cut: object = wolf_bob


# ---- 组装 ---------------------------------------------------------------------------------------------
def shell_of(st):
    t = SHELL.copy()
    t[:, 1], t[:, 3], t[:, 2] = (t[:, 1] - t[:, 4]) * st.volume + t[:, 4], (t[:, 3] - t[:, 4]) * st.volume + t[:, 4], t[:, 2] * st.volume
    k = t[:, 0] > 18
    t[k, 0] = 18 + (t[k, 0] - 18) * st.volume
    return Shell(t)


def world_n(n):
    return n * [1, -1, 1]


@functools.lru_cache(4)
def compose(st):
    """全部发束（厘米）和它们在图集里的位置。build 和 mats 都从这里取，UV 和贴图才对得上。"""
    sh, sk = shell_of(st), Skull()
    locks = st.cut(sh) + (ahoge(sh) if st.has_ahoge else [])
    ms = []
    for L in locks:
        if st.length != 1:
            L.path = [np.array([p[0], p[1], p[2] if p[2] > 9 else 9 - (9 - p[2]) * st.length]) for p in L.path]
        m = solid(sh, L, sk)
        if L.up is None:
            near = np.where(m["back"] > 0, *((.38, .5) if L.layer == "bang" else (.22, .34)))
            if not L.fan:                                                         # 里层的根埋进底帽，看不到齐头的断面
                near = near - .75 * (1 - smooth(m["u"] / .16))
            for _ in range(3):                                                    # 不穿进头皮和脸
                d, n = sk.sd(m["v"])
                m["v"] = m["v"] + n * np.clip(near - d, 0, None)[:, None]
        ms.append(m)
    ms.append(scalp(sh, sk, st.hairline))
    pack(ms, st.size)
    occlude(ms)
    return sh, sk, ms


def scalp(sh, sk, line):
    """贴着头皮的底帽：发束之间漏不出皮肤。"""
    line = PchipInterpolator(*np.array(line, float).T)
    az = np.linspace(-180, 180, 41)
    q = np.linspace(0, 1, 13)
    P = np.zeros((len(q), len(az), 3))
    for j, a in enumerate(az):
        r1 = np.interp(float(line(abs(a))), sh._q[:, 0], sh._r)
        r = (sh.n - 1.25) + (r1 - (sh.n - 1.25)) * q
        p = sh.base(np.full(len(q), abs(a)), r)
        p[:, 0] = np.abs(p[:, 0]) * (1 if a >= 0 else -1)
        P[:, j] = p
    P -= sh.sd(P)[1] * np.interp(q, [0, .06, .16, .32, .60], [1.75, 1.45, 1.15, 1.1, 2.5])[:, None, None]      # 发旋底下垫高，缝里不透光
    d, n = sk.sd(P)
    off = np.append(np.full(len(q) - 1, .26), -.45)
    P -= n * ((d - off[:, None]) * smooth((q[:, None] - .50) / .42))[..., None]
    d, n = sk.sd(P)
    P += n * np.clip(off[:, None] - d, 0, None)[..., None]
    P[:, -1] = P[:, 0]
    V, F = mesh.loft(P, closed=False)
    V = np.concatenate([V, P[0].mean(0)[None] + [0, 0, .05]])
    F += [[j + 1, j, len(V) - 1] for j in range(len(az) - 1)]
    U, Q = np.meshgrid(np.linspace(0, 1, len(az)), q)
    uv = np.concatenate([np.stack([U.ravel(), Q.ravel()], -1), [[.5, 0]]])
    if (np.cross(V[F[3][1]] - V[F[3][0]], V[F[3][2]] - V[F[3][0]]) * sh.sd(V[F[3][0]][None])[1][0]).sum() > 0:
        F = mesh.flip(F)
    return dict(v=V, f=F, uv=uv, back=np.zeros(len(V)), u=uv[:, 1], frame=None, thin=np.ones(len(V)), lock=Lock("scalp", [], 60, layer="scalp"), grooves=[])


def ahoge(sh):
    """头顶一大一小两根呆毛，根陷在发缝里。坐标是相对根部的 (x, d, z)，正面、侧面两张设定图合起来量的。"""
    o = sh.top(0, sh.pole + .5, -1.6)
    big = [(0, -.1, -.6), (-.1, .4, .6), (-.35, 1.4, 2.0), (-.25, 2.1, 3.5), (.55, 2.2, 5.1), (2.0, 1.6, 6.5), (3.6, .4, 7.2), (5.0, -.9, 7.1), (6.0, -2.1, 6.3),
           (6.4, -2.9, 5.3), (6.3, -3.4, 4.5)]
    small = [(.2, -.3, -.5), (.5, -.8, .8), (1.4, -1.6, 2.2), (3.0, -2.7, 2.9), (4.7, -3.9, 2.6), (6.2, -5.0, 1.6), (7.1, -5.8, .4)]
    return [Lock("ahoge_big", [o + p for p in np.array(big)], .95, fan=0, prof=(.25, .8, 1, .9), taper=.30, thick=.08, ridge=.42, rows=(8, 16), cols=2, layer="ahoge", up=(.45, 1, 0),
                 shine=(.30, 1.2)),
            Lock("ahoge_small", [o + p for p in np.array(small)], .42, fan=0, prof=(.4, 1, 1), taper=.30, thick=.05, ridge=.42, rows=(5, 11), cols=2, layer="ahoge", up=(0, 0, 1))]


def pack(ms, size, pad=5):
    """每束在图集里占一条竖带：从高到矮，往当前最低的位置放。"""
    box = np.array([(16 if m["frame"] is None else max(m["lock"].width, .7), 3.2 if m["frame"] is None else m["frame"].s[-1]) for m in ms])
    order = np.lexsort((-box[:, 0], -np.round(box[:, 1], 1)))

    def lay(k):
        sky = np.zeros(size, int)
        at = {}
        for i in order:
            w, h = int(math.ceil(box[i, 0] * k)) + 2 * pad, int(math.ceil(box[i, 1] * k)) + 2 * pad
            if w > size:
                return None
            top = sky.copy()                                                      # 从每个横坐标起、宽 w 之内的最高处
            n = 1
            while n < w:
                j = min(n, w - n)
                top[:size - j] = np.maximum(top[:size - j], top[j:])
                n += j
            x = int(np.argmin(top[:size - w + 1]))
            y = int(top[x])
            if y + h > size:
                return None
            sky[x:x + w] = y + h
            at[i] = (x + pad, y + pad, w - 2 * pad, h - 2 * pad)
        return at
    a, b = 4.0, 200.0
    for _ in range(24):
        c = (a + b) / 2
        a, b = (c, b) if lay(c) else (a, c)
    at = lay(a)
    for i, m in enumerate(ms):
        m["rect"] = at[i]
        x, y, w, h = at[i]
        m["tex"] = np.stack([(x + m["uv"][:, 0] * w) / size, 1 - (y + m["uv"][:, 1] * h) / size], -1)


def occlude(ms, nx=11, step=.5):
    """给每束算两张小图：ao 是周围有多挤，lee 是上方有没有别的发束压着（画成落影）。"""
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    v, f = mesh.join([(m["v"], m["f"]) for m in ms if m["lock"].layer not in ("wisp", "ahoge") and m["lock"].width > 1.8])      # 细束的影子太碎，看着像污点
    ray = BVHTree.FromPolygons(v.tolist(), f).ray_cast
    k = np.arange(9) + .5
    z = 1 - k / 9 * .86
    a = k * math.pi * (1 + 5 ** .5)
    D = np.stack([np.sqrt(1 - z * z) * np.cos(a), np.sqrt(1 - z * z) * np.sin(a), z], -1)
    J = np.array([[0, 0, 0], [.32, 0, .1], [-.32, 0, .1], [0, .3, -.15], [0, -.3, .2]])
    for m in ms:
        front = m["back"] < .5
        uv = m["uv"][front]
        ny = max(int(m["uv"][:, 1].max() * (m["frame"].s[-1] if m["frame"] else 20) / step), 8)
        gx, gy = np.meshgrid(np.linspace(0, 1, nx), np.linspace(0, 1, ny))
        val = np.concatenate([m["v"], vertex_normals(m["v"], m["f"])], 1)[front]
        q = LinearNDInterpolator(uv, val)(gx, gy)
        q = np.where(np.isnan(q), NearestNDInterpolator(uv, val)(gx, gy), q).reshape(-1, 6)
        n = unit(q[:, 3:])
        o = q[:, :3] + n * .09
        x = unit(np.cross(n, np.where(np.abs(n[:, 2:3]) < .9, [[0, 0, 1.]], [[1., 0, 0]])))
        y = np.cross(n, x)
        W = x[:, None] * D[None, :, :1] + y[:, None] * D[None, :, 1:2] + n[:, None] * D[None, :, 2:]
        U = unit(n[:, None] * .45 + np.array([0, .2, 1.0]) + J[None])
        ao, lee, sunk = np.ones(len(o)), np.ones(len(o)), np.zeros(len(o), bool)
        for i in range(len(o)):
            c = Vector(o[i])
            r = ray(c, Vector(n[i]), 9)
            sunk[i] = r[3] is not None and (r[3] < .4 or r[1].dot(Vector(n[i])) < 0)      # 埋在别的发束里面或者紧贴在底下：看不见，值也不能算数，不然露头的一角是个黑点
            ao[i] -= sum(1 - r[3] / 2.6 for r in (ray(c, Vector(d), 2.6) for d in W[i]) if r[3] is not None) / 9
            lee[i] -= sum(1 - (r[3] / 3.4) ** 2 for r in (ray(c, Vector(d), 3.4) for d in U[i]) if r[3] is not None) / 5
        near = distance_transform_edt(sunk.reshape(gx.shape), return_distances=False, return_indices=True) if not sunk.all() else np.indices(gx.shape)
        ao, lee = (gaussian_filter(a.reshape(gx.shape)[tuple(near)], .8) for a in (ao, lee))
        m["maps"] = np.stack([q[:, 2].reshape(gx.shape), ao, lee], -1)


def vertex_normals(v, f, weight=None):
    """d 朝前的左手坐标里算，朝外为正。weight 给个别面打折：{面号: 0..1}。"""
    acc, weight = np.zeros_like(v), weight or {}
    for j, q in enumerate(f):
        for i in range(1, len(q) - 1):
            c = np.cross(v[q[i + 1]] - v[q[0]], v[q[i]] - v[q[0]]) * weight.get(j, 1)
            for k in (q[0], q[i], q[i + 1]):
                acc[k] += c
    return unit(acc)


# ---- 飘动链 -------------------------------------------------------------------------------------------
def chains(ms, n=8):
    """两鬓各一条，耳后到后颈按方位分 n 条，呆毛各一条，每条三节。整束归一条链，摆起来发片不会被撕开。
    返回 {链名: (四个点, {束号: 各顶点走到第几节})}；刘海、头顶那几束短的、底帽和发夹都跟着头。"""
    g = {}
    for i, m in enumerate(ms):
        L, fr = m["lock"], m["frame"]
        if fr is None or L.layer == "bang":
            continue
        z0 = 10.5 if L.layer == "side" else 9.5                                            # 从多高往下开始能动
        low = np.nonzero(fr.u > 1 / 7 if L.layer == "ahoge" else fr.C[:, 2] < z0)[0]
        if len(low) < 8:
            continue
        x, d = fr.C[low, 0].mean(), fr.C[low, 1].mean() + 1.5
        if L.layer == "ahoge":
            name = L.name
        elif L.layer == "side":
            name = "side_" + ("l" if x > 0 else "r")
        else:
            name = "hair_%d" % np.clip((math.degrees(math.atan2(x, d)) % 360 - 95) / 170 * n, 0, n - 1)
        g.setdefault(name, []).append((i, fr, fr.s[low[0]], L.width * (fr.s[-1] - fr.s[low[0]])))
    out = {}
    for name, q in sorted(g.items()):
        w = np.array([a[3] for a in q])
        w = w / w.sum()
        l = sum(k * (fr.s[-1] - s0) for k, (_, fr, s0, _) in zip(w, q)) / 3                # 一节多长
        P = [sum(k * fr.at(min(s0 + l * j, fr.s[-1]) / fr.s[-1])[0] for k, (_, fr, s0, _) in zip(w, q)) for j in range(4)]
        out[name] = (np.array(P), {i: (ms[i]["u"] * fr.s[-1] - s0) / l for i, fr, s0, _ in q})
    return out


def springs(ch, ids, ms):
    """部件里是 ids 这几束时的 Part.springs。每节的权重在节的正中到 1，往两头线性过渡；第一节上面半截渐渐归头。"""
    o = np.concatenate([[0], np.cumsum([len(ms[i]["v"]) for i in ids])])
    out = []
    for name, (P, q) in ch.items():
        w = np.zeros((4, o[-1]))
        for k, i in enumerate(ids):
            if i in q:
                w[:3, o[k]:o[k + 1]] = [np.clip(q[i] - j + .5, 0, 1) for j in range(3)]
        if w.any():
            out.append(dict(name=name, parent="Head", points=[tuple(map(float, p)) for p in H.world(P, CHIN)], w={j: w[j] - w[j + 1] for j in range(3)}))
    return out


# ---- 发夹 ---------------------------------------------------------------------------------------------
def hairclip(sh, ms, st):
    """2.2 厘米圆角方块：外框、下沉的屏幕、中间凸起的光标块（照 base/hairclip.png）。"""
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    v, f = mesh.join([(m["v"], m["f"]) for m in ms if m["lock"].layer != "ahoge"])
    t = BVHTree.FromPolygons(v.tolist(), f)
    c = sh.front(*st.clip_at, 0)
    n = unit(sh.sd(c[None])[1][0] + [0, .45, 0])                                   # 比发面更朝前一点，正面看才是方的
    up = unit(np.array([-.10, 0, 1.0]) - n * (np.array([-.10, 0, 1.0]) @ n))
    rt = np.cross(n, up)                                                          # 看着人物时的右手边
    pts = []
    for a, b in ((0, 0), (.9, 0), (-.9, 0), (0, .9), (0, -.9)):
        q = c + rt * a + up * b
        h = t.ray_cast(Vector(q + n * 4), Vector(-n), 4.6)
        pts.append(q + n * .6 if h[0] is None else np.array(h[0][:]))
    e1, e2 = pts[1] - pts[2], pts[3] - pts[4]
    n2 = unit(np.cross(e1, e2))
    n2 = unit(n2 * np.sign(n2 @ n) + n * 2.5)
    up = unit(up - n2 * (up @ n2))
    rt = np.cross(n2, up)
    o = np.mean(pts, 0)
    o = o + n2 * (max((p - o) @ n2 for p in pts) + .10)
    #      半边长 圆角  高   贴图上的半边长
    rows = [(.96, .30, -.20, 1.28), (1.06, .34, -.13, 1.20), (1.10, .36, -.04, 1.15), (1.10, .36, .08, 1.10), (1.03, .32, .16, 1.03), (.68, .17, .16, .68), (.64, .15, .10, .64),
            (.62, .14, .03, .60), (.52, .13, .03, .52), (.50, .12, .13, .48), (.44, .10, .18, .44)]
    P, uv = [], []
    for s, r, h, q in rows:
        L = []
        for k in range(4):
            a = math.pi / 2 * k + np.linspace(0, math.pi / 2, 4)
            cx, cy = (s - r) * (1 if k in (0, 3) else -1), (s - r) * (1 if k in (0, 1) else -1)
            L += [(cx + r * math.cos(x), cy + r * math.sin(x)) for x in a]
        L = np.array(L)
        P.append(o + rt * L[:, :1] + up * L[:, 1:] + n2 * h)
        uv.append(L * q / s / 2.6 + .5)
    V, F = mesh.loft(P, closed=True, caps=(True, True))
    uv = np.concatenate([*uv, [[.5, .5]], [[.5, .5]]])
    if volume(V, F) > 0:
        F = mesh.flip(F)
    return V, F, uv


# ---- 贴图 ---------------------------------------------------------------------------------------------
def rgb(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], np.float32) / 255


def streaks(g, W, H, n, sig, run):
    """一组沿发束走的宽条纹，沿长度慢慢变强变弱。返回大致 -1..1 的 (H, W)。"""
    x = g.uniform(0, 1, n)
    s = g.uniform(*sig, n)
    G = np.exp(-((np.linspace(0, 1, W)[None] - x[:, None]) / s[:, None]) ** 2)
    k = max(int(run), 4)
    A = zoom(g.normal(size=(n, k)), (1, H / k), order=1)[:, :H]
    A = A if A.shape[1] == H else np.pad(A, ((0, 0), (0, H - A.shape[1])), mode="edge")
    f = (A.T @ G).astype(np.float32)
    return f / max(np.abs(f).std() * 2.2, 1e-6)


def strokes(g, W, H, wc, n, wide, long, span=(0, 1)):
    """n 根两头尖的发丝线，返回 0..1 的遮罩。wide 是厘米，long 和 span 是占全长的比例。"""
    A = np.zeros((H, W), np.float32)
    xs = (np.arange(W, dtype=np.float32) + .5) / W * wc
    for _ in range(n):
        l = g.uniform(*long)
        y0 = g.uniform(span[0], max(span[1] - l, span[0] + .01))
        a, b = int(y0 * H), int(min(y0 + l, 1) * H)
        if b - a < 8:
            continue
        t = np.linspace(0, 1, b - a, dtype=np.float32)
        r = wide * g.uniform(.6, 1.25) / 2 * np.sin(np.pi * np.minimum(t, .999) ** g.uniform(.6, 1.3)) ** .8
        x = g.uniform(.05, .95) * wc + g.normal() * .10 * (t - .5)
        i, j = np.searchsorted(xs, [x.min() - wide, x.max() + wide])
        if j <= i:
            continue
        k = np.clip((r[:, None] - np.abs(xs[None, i:j] - x[:, None])) * W / wc + .5, 0, 1) * g.uniform(.45, 1)
        A[a:b, i:j] = np.maximum(A[a:b, i:j], k)
    return A


def halo(g, X, Y, x, wc, mid, high):
    """天使环在这一束上的一块：三五个大齿，上沿利落、下沿顺着发丝淡出去；束与束之间断开。"""
    c0, w0 = g.uniform(.42, .58), g.uniform(.46, .60)
    cut = np.cumsum(np.concatenate([[-g.uniform(0, .6)], np.exp(g.normal(-.20, .40, 160)).clip(.45, 1.7)]))
    n = len(cut)
    i = np.clip(np.searchsorted(cut, X, side="right") - 1, 0, n - 2)
    e = 1 - np.abs((X - cut[i]) / (cut[i + 1] - cut[i]) * 2 - 1)                       # 一个齿从边到中间 0..1
    env = np.clip(1 - ((x - c0) / w0) ** 2, 0, 1) ** .7                                # 中间高，往两边收
    r = g.uniform(0, 1, (2, n))
    lo = mid + high * env * (.22 + (.25 + .75 * r[0])[i] * e ** .9)
    up = mid - high * env * (.14 + (.10 + .34 * r[1])[i] * e ** 1.1)
    k = smooth((Y - up) / (.07 + .04 * high)) * smooth((lo - Y) / (.12 + .10 * high)) * (env > .02)
    return k * (.86 + .14 * g.uniform(0, 1, n)[i]) * np.clip(env * 2.2, 0, 1)


def paint_lock(st, m, w, h, seed):
    g = np.random.default_rng(seed)
    L, fr = m["lock"], m["frame"]
    W, HH = w * 2, h * 2                                                          # 先画两倍再缩小
    wc, hc = (60.0, 16.0) if fr is None else (max(L.width, .5), fr.s[-1])
    x, y = (np.arange(W, dtype=np.float32) + .5) / W, ((np.arange(HH, dtype=np.float32) + .5) / HH)[:, None]
    X, Y = x * wc, y * hc
    q = m["maps"]
    co = np.meshgrid(np.linspace(0, q.shape[0] - 1, HH), np.linspace(0, q.shape[1] - 1, W), indexing="ij")
    ao, lee = (map_coordinates(q[..., k], co, order=1).astype(np.float32) for k in (1, 2))
    dark, mid, tip, gloss, line = map(rgb, (st.dark, st.mid, st.tip, st.gloss, st.line))
    crown = L.layer in ("top", "side", "bang")
    # 上下渐变：发根深、中段是本色、发梢略浅
    a = smooth(Y / 10.0) if crown else smooth(Y / 4.0) if L.layer != "ahoge" else smooth(y / .3)
    col = dark + (mid - dark) * (.10 + .90 * a)[..., None]
    col = col + (tip - col) * (smooth((y - .40) / .60))[..., None]
    col = np.broadcast_to(col, (HH, W, 3)).astype(np.float32).copy()
    if fr is not None:
        n = lambda cm: max(int(wc / cm), 1)
        col *= (1 + .085 * np.clip(streaks(g, W, HH, n(.75) + 1, (.30 / wc, .75 / wc), hc / 9), -1.6, 1.6))[..., None]      # 宽的一层，再叠细的一层
        col *= (1 + .045 * np.clip(streaks(g, W, HH, n(.22) + 1, (.05 / wc, .14 / wc), hc / 5), -1.6, 1.6))[..., None]
        col *= (1 + .07 * (1 - 2 * (2 * x - 1) ** 2))[None, :, None]                    # 每束中间略亮，两边略暗
        # 离束边、分叉沟有多远：越近越深，贴边一条细线
        ex = np.broadcast_to(np.minimum(X, wc - X)[None], (HH, W)).copy()
        for c, o in m["grooves"]:
            ex = np.minimum(ex, np.abs(X - c * wc)[None] + 1.5 * (1 - smooth((y - (o - .30)) / .30)))
        col *= (1 - .17 * np.exp(-ex / .42))[..., None]
        if wc > .8:
            k = strokes(g, W, HH, wc, n(.62), .050, (.22, .62))
            col += (line - col) * (k * .55)[..., None]
            k = strokes(g, W, HH, wc, n(.80), .045, (.18, .45), (.10, .95))
            col += (gloss - col) * (k * .20)[..., None]
        # 天使环
        ring = None
        if crown and wc > 2.4 and L.name[:4] != "over":
            az = math.atan2(*fr.at(.45)[0][:2])
            d = np.abs(q[..., 0] - st.ring[0] - 2.2 * math.sin(az) ** 2 - g.uniform(-.5, .5))
            top = max(int(len(d) * .62), 2)
            if d[:top].min() < .9:
                r = gaussian_filter1d(d[:top].argmin(0).astype(float), 1.6) / (len(d) - 1)
                ring = np.interp(x, np.linspace(0, 1, q.shape[1]), r) * hc + .6 * (1 - (2 * x - 1) ** 2) + g.uniform(-.5, .5)
                high = st.ring[1] * g.uniform(.65, 1.25)
        elif L.shine:
            ring, high = np.full(W, L.shine[0] * hc), L.shine[1] / 2
        if ring is not None:
            k = halo(g, X, Y, x, wc, ring, high) * smooth((ao - .30) / .30) * smooth((lee - .15) / .4)
            k *= g.uniform(.80, 1.05)
            wide = np.exp(-((Y - ring) / (high * 1.15)) ** 2) * np.clip(1.2 - ((x - .5) / .5) ** 2, 0, 1)      # 环周围一大片淡淡的光泽
            col += (gloss - col) * (wide * .17)[..., None]
            col += (gloss - col) * (k * .50)[..., None]
            core = np.exp(-((Y - ring) / (high * .30)) ** 2)
            col += (np.minimum(gloss * 1.28, 1) - col) * (k * core * .45)[..., None]
        col += (line - col) * (.62 * np.exp(-(ex / .055) ** 2))[..., None]
        rim = np.exp(-((ex - .17) / .045) ** 2) * np.clip(streaks(g, W, HH, 3, (.5, .9), 5) + .35, 0, 1) * smooth(y / .15) * smooth((.88 - y) / .25)
        col += (gloss - col) * (.42 * rim)[..., None]
    # 缝隙里和被上层压住的地方暗下去，留住紫调，不糊成黑
    f = np.array([.86, .84, .90] if L.name[:5] == "front" else [.76, .74, .80] if L.layer in ("mid", "nape") else [.66, .64, .70], np.float32)      # 垂在下面的要比头顶亮
    k = np.minimum(smooth((ao - .18) / .52), .12 + .88 * smooth((lee - .15) / .5))
    col *= f + (1 - f) * k[..., None]
    if L.layer == "bang":
        col += (rgb(st.warm) - col) * (smooth((y - .82) / .18) * .5)[..., None]
    if L.layer == "scalp":
        col *= .72
    col = np.clip(col, 0, 1)
    return (col[::2, ::2] + col[1::2, ::2] + col[::2, 1::2] + col[1::2, 1::2]) / 4


def paint_hair(st, path):
    from PIL import Image
    _, _, ms = compose(st)
    S = st.size
    img = np.tile(rgb(st.dark), (S, S, 1))
    for i, m in enumerate(ms):
        x, y, w, h = m["rect"]
        p = np.pad(paint_lock(st, m, w, h, 40 + i), ((5, 5), (5, 5), (0, 0)), mode="edge")
        img[y - 5:y + h + 5, x - 5:x + w + 5] = p
    Image.fromarray((np.clip(img, 0, 1) * 255 + .5).astype("uint8"), "RGB").save(path)
    return path


def paint_clip(st, path, n=256):
    from PIL import Image, ImageDraw
    k = 4
    N = n * k
    im = Image.new("RGB", (N, N))
    d = ImageDraw.Draw(im)
    c = rgb(st.clip)
    T = lambda a: tuple(int(255 * v) for v in np.clip(a, 0, 1))
    pt = lambda a: (a / 2.6 + .5) * N
    d.rectangle((0, 0, N, N), fill=T(c * .62))

    def box(s, r, col):
        d.rounded_rectangle((pt(-s), pt(-s), pt(s), pt(s)), radius=r / 2.6 * N, fill=T(col))
    white = np.ones(3)
    box(1.16, .40, c * .80)
    box(1.10, .36, c + (white - c) * .42)
    box(1.03, .32, c)
    box(.69, .18, c * .50)
    box(.62, .15, c * .42)
    box(.53, .14, c * .50)
    box(.485, .12, c + (white - c) * .50)
    box(.44, .10, c * 1.04)
    m = T(c + (white - c) * .86)
    w = int(.105 / 2.6 * N)
    q = [(-.24, -.17), (-.03, .02), (-.24, .21)]
    d.line([(pt(a), pt(b)) for a, b in q], fill=m, width=w, joint="curve")
    for a, b in q:
        d.ellipse((pt(a) - w / 2, pt(b) - w / 2, pt(a) + w / 2, pt(b) + w / 2), fill=m)
    d.rounded_rectangle((pt(.06), pt(.15), pt(.30), pt(.255)), radius=w * .3, fill=m)
    im.resize((n, n), Image.LANCZOS).save(path)
    return path


# ---- 对外 ---------------------------------------------------------------------------------------------
@dataclass
class Strands(Part):
    thin: np.ndarray = None              # 每个顶点的描边粗细，0–1，发梢处收细


def shading(sh, m, soft=.42):
    """正面法线往外壳法线靠，明暗交界才是一条整的边；背面朝下，里层永远在暗处。"""
    n = vertex_normals(m["v"], m["f"], m.get("wall"))                          # 分叉口的侧壁先不算，往尖上走再慢慢算进来
    if m["lock"].up is not None:
        return world_n(n)
    e = np.array([q for q in m["f"] if len(q) == 4])
    e = np.concatenate([e[:, [0, 3]], e[:, [1, 2]]])                              # 每个四边形里顺着发束的两条边
    for _ in range(4):                                                            # 沿发束抹匀，明暗交界不冒方斑
        a = n.copy()
        np.add.at(a, e[:, 0], n[e[:, 1]])
        np.add.at(a, e[:, 1], n[e[:, 0]])
        n = unit(a)
    d, h = sh.sd(m["v"])
    fr = m["frame"]
    if fr is not None:                                                            # 每束的朝向错开一点，明暗交界在束与束之间断开，不是一整条弧
        g = np.random.default_rng(sum(map(ord, m["lock"].name)) * 7 + 3)
        _, t, _, b, _ = fr.at(m["u"])
        h = unit(h + b * g.uniform(-.17, .17) + t * g.uniform(-.13, .13))
    k = (soft + (.66 - soft) * smooth((d - .9) / 2.2))[:, None]                    # 翘出去的尖不再单独吃光，和所在的一侧同明暗
    front = unit(n * (1 - k) + h * k)
    back = unit(n * .45 + np.array([0, 0, -.9]))
    return world_n(np.where(m["back"][:, None] > .5, back, front))


def build(b=None, style=None):
    st = style or Style()
    sh, _, ms = compose(st)
    ch, out = chains(ms, st.chains), []
    for name, layers, ink, color in (("hair_cap", ("scalp",), 0, st.ink), ("hair", ("bang", "side", "top", "mid", "nape"), st.ink_w, st.ink), ("hair_clip", (), 0, ""),
                                     ("hair_ahoge", ("ahoge",), st.ink_w, st.ink), ("hair_wisp", ("wisp",), st.ink_w * .35, st.dark)):
        if name == "hair_clip" and st.has_clip:
            v, f, uv = hairclip(sh, ms, st)
            out.append(Part(name, H.world(v, CHIN), f, "hair_clip", uv, .0007, "#123A2A", bones={"Head": np.ones(len(v))}))
        ids = [i for i, m in enumerate(ms) if m["lock"].layer in layers]
        if not ids:
            continue
        g = [ms[i] for i in ids]
        v, f = mesh.join([(m["v"], m["f"]) for m in g])
        out.append(Strands(name, H.world(v, CHIN), f, "hair", np.concatenate([m["tex"] for m in g]), ink, color, bones={"Head": np.ones(len(v))},
                           springs=springs(ch, ids, ms), normals=np.concatenate([shading(sh, m) for m in g]), thin=np.concatenate([m["thin"] for m in g])))
    return out


def mats(texdir, style=None):
    st = style or Style()
    os.makedirs(texdir, exist_ok=True)
    out = {"hair": Mat("#FFFFFF", st.shade, paint_hair(st, texdir + "/hair.png"), kind="hair", edge=.44)}
    if st.has_clip:
        out["hair_clip"] = Mat("#FFFFFF", "#A6B9CF", paint_clip(st, texdir + "/hair_clip.png"), kind="metal")
    return out
