"""照立绘描：反推出立绘里那颗头的朝向和比例，立绘上量的像素就能落到头上，模型也能用同一个角度、同一个取景和立绘叠着看。

    v = View(13.47, -10.54, -3.56, -11.14, 521.9, 250.4)      比例（像素/厘米）、转头、抬头、歪头、头坐标 (0, 0, 6) 落在哪个像素
    v.on(shell, [(px, py), …], off)     这些像素落在头发外壳外面 off 厘米处的点；剪影外面的取离外壳最近的一点
    v.at([(px, py), …], d)              这些像素、往前 d 厘米处的点
    v.edge(shell, 描的一串, off, n)     落上去再按长度匀成 n 个点，给 locks.sheet 当边；写 (px, py) 的落在外壳上，写 (px, py, d) 的用给的深度
    Flat(f, r, X, Y)                    正侧、正背的设定图用这个，用法一样

头坐标和 head.py 一致：(x 人物左侧, d 脸前, z 从下巴尖往上)，厘米。朝向用 fit() 从几个五官点反推。
"""
import numpy as np
from scipy.interpolate import PchipInterpolator

from hair import unit


def turn(yaw, pitch, roll):
    """头坐标 -> 画面 (右, 上)。yaw 正是脸朝画面右边转，pitch 正是抬头，roll 正是头顶往画面右边倒；度。"""
    y, p, r = np.radians([yaw, pitch, roll])
    Y = np.array([[np.cos(y), np.sin(y), 0], [-np.sin(y), np.cos(y), 0], [0, 0, 1]])
    X = np.array([[1, 0, 0], [0, np.cos(p), -np.sin(p)], [0, np.sin(p), np.cos(p)]])
    return np.array([[np.cos(r), np.sin(r)], [-np.sin(r), np.cos(r)]]) @ (X @ Y)[[0, 2]]


def fit(points, pixels, start=(13, 0, 0, 0, 500, 250), mid=6.0):
    """points (n, 3) 是模型上的五官点，pixels (n, 2) 是立绘上同样几处。返回 View 的六个数和每点差多少厘米。"""
    from scipy.optimize import least_squares
    P, U = np.asarray(points, float) - [0, 0, mid], np.asarray(pixels, float)
    f = lambda v: ((P @ turn(*v[1:4]).T * v[0]) * [1, -1] + v[4:] - U).ravel()
    r = min((least_squares(f, [start[0], y, p, start[3], *start[4:]], x_scale=[1, 5, 5, 5, 10, 10]) for y in (-20, 0, 20) for p in (-10, 10)), key=lambda r: r.cost)
    return r.x, r.fun.reshape(-1, 2) / r.x[0]


class View:
    def __init__(self, scale, yaw, pitch, roll, cx, cy, mid=6.0):
        self.s, self.c, self.mid = scale, np.array([cx, cy], float), np.array([0, 0, mid], float)
        self.A = turn(yaw, pitch, roll)
        self.f = unit(np.cross(self.A[1], self.A[0]))                             # 朝镜头
        if self.f[1] < 0:
            self.f = -self.f

    def px(self, p):
        return self.c + (np.asarray(p, float) - self.mid) @ self.A.T * self.s * [1, -1]

    def base(self, q):
        """过这个像素、垂直画面的线上离头心最近的一点。"""
        q = np.atleast_2d(np.asarray(q, float))
        return self.mid + ((q - self.c) / self.s * [1, -1]) @ np.linalg.pinv(self.A).T

    def at(self, q, d):
        b = self.base(q)
        return b + self.f * ((np.asarray(d, float) - b[:, 1]) / self.f[1])[:, None]

    def on(self, shell, q, off=0.0, near=26.0, far=-14.0, n=320):
        b = self.base(q)
        t = np.linspace(near, far, n)
        off = np.broadcast_to(np.asarray(off, float), (len(b),))
        out = np.zeros_like(b)
        for i, (p, o) in enumerate(zip(b, off)):
            d = shell.sd(p + self.f * t[:, None])[0] - o
            k = np.flatnonzero(d <= 0)
            if len(k) and k[0]:
                j = k[0]
                s = t[j - 1] + (t[j] - t[j - 1]) * d[j - 1] / (d[j - 1] - d[j])
            else:
                s = t[np.argmin(d)]
            out[i] = p + self.f * s
        return out

    def edge(self, shell, q, off=0.0, n=12):
        """off 可以是一个数，也可以是沿长度匀着给的几个数。"""
        p = np.array([c[:2] for c in q], float)
        s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])
        s /= s[-1]
        off = np.atleast_1d(np.asarray(off, float))
        P = self.on(shell, p, np.interp(s, np.linspace(0, 1, len(off)), off))
        for i, c in enumerate(q):
            if len(c) > 2:
                P[i] = self.at(p[i], c[2])[0]
        return PchipInterpolator(s, P)(np.linspace(0, 1, n))


class Flat(View):
    """设定图里正侧、正背的画：镜头是平的，左右和上下各照几个对得上的点弯一弯，画里的五官、剪影就和模型落在一起。
    f 朝镜头的方向，r 画面往右是哪个方向；X = ((沿 r 多少厘米, 像素), …)，Y = ((z, 像素), …)，两头照最后一段接着走。
    头和身子画得比例不一样时，low = (X2, 从哪个 z 开始换, 到哪个 z 换完)。"""

    def __init__(self, f, r, X, Y, low=None):
        self.f, self.r = unit(np.array(f, float)), unit(np.array(r, float))
        self._x, self._y = self._bend(X), self._bend(Y)
        self._low = (self._bend(low[0]), *low[1:]) if low else None

    def _across(self, h, z):
        a = np.interp(h, *self._x)
        if self._low is None:
            return a
        t, z0, z1 = self._low
        k = np.clip((z0 - np.asarray(z)) / (z0 - z1), 0, 1)
        return a + (np.interp(h, *t) - a) * k * k * (3 - 2 * k)

    @staticmethod
    def _bend(q):
        q = np.array(sorted(q), float)
        k0, k1 = ((q[j, 1] - q[i, 1]) / (q[j, 0] - q[i, 0]) for i, j in ((0, 1), (-2, -1)))
        q = np.concatenate([[q[0] - [200, 200 * k0]], [q[0] - [20, 20 * k0]], q, [q[-1] + [20, 20 * k1]], [q[-1] + [200, 200 * k1]]])
        g = np.linspace(q[0, 0], q[-1, 0], 8001)
        return g, PchipInterpolator(*q.T)(g)

    def px(self, p):
        p = np.asarray(p, float)
        return np.stack([self._across(p @ self.r, p[..., 2]), np.interp(p[..., 2], *self._y)], -1)

    def base(self, q):
        q = np.atleast_2d(np.asarray(q, float))
        inv = lambda v, t: np.interp(v, t[1], t[0]) if t[1][-1] > t[1][0] else np.interp(-v, -t[1], t[0])
        z = inv(q[:, 1], self._y)
        if self._low is None:
            h = inv(q[:, 0], self._x)
        else:                                                                         # 往右一直变大，二分
            a, b = np.full(len(q), -150.0), np.full(len(q), 150.0)
            for _ in range(28):
                h = (a + b) / 2
                big = self._across(h, z) > q[:, 0]
                a, b = np.where(big, a, h), np.where(big, h, b)
        return h[:, None] * self.r + z[:, None] * np.array([0, 0, 1.0])


class Above(View):
    """正上方往下看：画面右是人物左边（x+），画面下是脸。每厘米 s 像素，头的正中 (0, 0) 落在 (cx, cy)。"""

    def __init__(self, s, cx, cy):
        self.f, self.r, self.s, self.c = np.array([0, 0, 1.0]), np.array([1.0, 0, 0]), s, np.array([cx, cy], float)

    def px(self, p):
        return self.c + np.asarray(p, float)[..., :2] * self.s
