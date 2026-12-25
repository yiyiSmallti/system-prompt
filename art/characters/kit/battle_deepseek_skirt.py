"""DeepSeek 战斗装的下半身：藏青外裙（前、侧、后三片搭着，下摆一高一低）、蓝格内裙、两层白荷叶裙、围裙、腰后大蝴蝶结、吊带牌。

所有布的权重只看顶点在哪个方向、多高（skw），一层叠一层的布因此一起动，互相不会穿。飘动链直接用 skirt.py 的那十二条。
"""
import numpy as np
from scipy.interpolate import PchipInterpolator

import body as B
import legs
import skirt as SK
from battle_deepseek_tool import *

# 裙子外轮廓：高度、半宽、前沿 y、后沿 y（厘米），照设定图正面和侧面的剪影量的
ENV = np.array([
    [120, 10.5, -9.2, 8.9], [111, 10.5, -9.2, 8.9], [108, 11.3, -10.1, 9.6], [105, 13.2, -11.3, 10.7], [100, 17.4, -13.4, 12.6],
    [95, 21.4, -15.6, 14.5], [90, 24.6, -17.5, 16.3], [85, 27.0, -19.1, 17.9], [80, 28.6, -20.4, 19.2], [75, 29.4, -21.2, 20.1], [66, 30.0, -21.8, 20.8]])
TOP = 112.2
CHAIN = SK.Style(waist=(1.040, 1.110), hem=.740, shorts_hem=.790)


class Env:
    """裙子最外面那层的光滑曲面。角度 0 正前、90 她的左侧、180 正后（度）。"""

    def __init__(self):
        o = np.argsort(ENV[:, 0])
        self.f = PchipInterpolator(ENV[o, 0], ENV[o, 1:])

    def axes(self, z):
        w, yf, yb = np.moveaxis(self.f(np.clip(z, ENV[-1, 0], ENV[0, 0])), -1, 0)
        c = mix(yf, yb, .48)
        return w, c - yf, yb - c, c

    def at(self, phi, z, off=0.0):
        phi, z, off = np.broadcast_arrays(np.radians(phi), np.asarray(z, float), np.asarray(off, float))
        w, f, b, c = self.axes(z)
        s, k = np.sin(phi), np.cos(phi)
        d = np.where(k > 0, f, b)
        n = unit(np.stack([s / w, -k / d], -1))
        return np.stack([w * s + n[..., 0] * off, c - d * k + n[..., 1] * off, z], -1)

    def phi(self, x, z, back=False):
        w = self.axes(np.asarray(z, float))[0]
        a = np.degrees(np.arcsin(np.clip(np.asarray(x, float) / w, -1, 1)))
        return 180 - a if back else a

    def face(self, x, z, off=0.0, back=False):
        """正面（背面）看过去 x、z 处的点。"""
        return self.at(self.phi(x, z, back), z, off)

    def way(self, P):
        w, f, b, c = self.axes(P[..., 2])
        y = P[..., 1] - c
        return np.degrees(np.arctan2(P[..., 0] / w, -y / np.where(y < 0, f, b)))

    def frame(self, x, z, off=0.0, back=False, tip=0.0):
        """在裙面上立坐标架：(原点, 右, 上, 外)，tip 是在布面里转多少度。"""
        p = self.face(x, z, off, back)
        e = .4
        u, r = self.face(x, z + e, off, back) - self.face(x, z - e, off, back), self.face(x + e, z, off, back) - self.face(x - e, z, off, back)
        r = r if not back else -r
        n = unit(np.cross(r, u))
        r = unit(np.cross(u, n))
        u = np.cross(n, r)
        t = np.radians(tip)
        return p, r * np.cos(t) + u * np.sin(t), u * np.cos(t) - r * np.sin(t), n


E = Env()


def step(x, a, b):
    return ramp(x, a, b)


def torso_w(z):
    """躯干上只看高度的权重（厘米）。"""
    z = np.atleast_1d(np.asarray(z, float))
    a, b, c = step(z, 92.5, 104.5), step(z, 103.5, 113.5), step(z, 114, 124)
    return weigh(len(z), Hips=1 - a, Spine=a - b, Spine1=b - c, Spine2=c)


def skw(P):
    """裙子一带每个点的权重。"""
    P = np.asarray(P, float)
    sh = P.shape[:-1]
    P = P.reshape(-1, 3)
    t, z = E.way(P) / 360 % 1, P[:, 2] * .01
    hips, C = SK.chain_weights(t, z, CHAIN)
    L, R = SK.thigh_share(t, z, CHAIN)
    keep = 1 - L - R
    W = torso_w(P[:, 2]) * (hips * keep)[:, None]
    W[:, AT["LeftUpLeg"]] += L
    W[:, AT["RightUpLeg"]] += R
    k = AT["skirt00:0"]
    W[:, k:k + 36] = C.reshape(len(P), -1) * keep[:, None]
    return top4(W).reshape(*sh, -1)


def chains():
    class C:
        at = staticmethod(lambda t, z, d=0: E.at(np.asarray(t) * 360, z * 100) * .01)
    _, sp = SK.springs(C, np.zeros(1), np.ones(1), CHAIN)
    return {c["name"]: dict(parent="Hips", points=c["points"], feel=c["feel"]) for c in sp}


# ---- 外裙 --------------------------------------------------------------------------------------------
ROWS = np.array([0, .10, .26, .43, .59, .73, .85, .94, 1.0])
OVER_H = 32.0
PANEL = dict(                                   # 上沿和下摆的左右角度、下摆高低（从前往后）、离轮廓多远、褶、贴图多宽
    front=dict(a=(9, 11.5), b=(66, 65), hem=((0, 81.6), (.18, 82.6), (.42, 86.0), (.68, 88.0), (.86, 87.6), (1, 85.4)), off=(.35, 1.1), waves=((1.5, .15, 1.0), (3.2, .55, .45)), w=27.0, cols=22),
    side=dict(a=(56, 55), b=(124, 126), hem=((0, 84.6), (.14, 83.6), (.32, 81.6), (.5, 82.4), (.68, 81.4), (.86, 83.4), (1, 84.6)), off=(.05, -.10), waves=((2.5, .5, .95), (4.6, .2, .35)), w=34.0, cols=26),
    back=dict(a=(114, 115), b=(180, 180), hem=((0, 85.6), (.14, 87.6), (.34, 88.0), (.60, 85.6), (.84, 82.8), (1, 82.2)), off=(.35, 1.1), waves=((1.5, .35, 1.0), (3.5, .0, .40)), w=28.0, cols=22))


def over_panel(p, key):
    q = PANEL[key]
    sym = (0, key == "back")

    def surf(u, v):
        U, V_ = np.meshgrid(u, v)
        hem = PchipInterpolator(*np.array(q["hem"]).T)(U)
        z = mix(TOP, hem, V_)
        phi = mix(mix(*q["a"], V_), mix(*q["b"], V_), U)
        k = ramp(V_, .12, 1.0) ** 1.25
        off = mix(q["off"][0], q["off"][1], ramp(V_, 0, .5))
        for n, ph, a in q["waves"]:
            off = off + k * a * np.cos(2 * np.pi * (n * U + ph)) * (ramp(U, 0, .35) if key == "front" else 1 - ramp(U, .8, 1) if key == "back" else 1)
        P = E.at(phi, z)
        return E.at(phi, z, off), P
    G, P = surf(np.linspace(0, 1, q["cols"] + 1), ROWS)
    ln = np.linalg.norm(np.diff(G, axis=0), axis=-1).sum(0)
    A, Bb = np.linspace(0, q["w"], q["cols"] + 1)[None], OVER_H - (1 - ROWS[:, None]) * ln
    p.sheet(G, skw(P), "over_" + key, A, Bb, back=("blue", A / q["w"], ROWS[:, None]), th=.16, rims=(1, 1, 1, not sym[1]), sym=sym)
    G, P = surf(np.linspace(0, 1, 121), np.linspace(0, 1, 81))
    S = Surf(G, skw(P), grid_normals(G, sym=sym))
    S.len = np.interp(np.linspace(0, 1, 121), np.linspace(0, 1, q["cols"] + 1), ln)
    return S


def over(p):
    """外裙三片，加上金边和侧面的折角金线。返回曲面，别的零件往上挂。"""
    S = {k: over_panel(p, k) for k in ("side", "front", "back")}
    for k, s in S.items():
        u = np.linspace(.005, 1 if k == "back" else .995, 28)
        v = 1 - 3.3 / np.interp(u, np.linspace(0, 1, 121), s.len)
        P, N = s.at(u, v, .08)
        if k == "back":
            N[-1, 0], P[-1, 0] = 0, 0
        p.braid(P, N, s.w(u, v), .42, "gold", h=.12, kx=0, ends=(1, k != "back"))
    # 腰侧垂下来一条金线，到底往外折
    s = S["front"]
    q = np.array([(.80, .12), (.815, .24), (.835, .36), (.855, .46), (.875, .505), (.92, .51), (.985, .50)])
    c = along(smooth(q, 60), np.linspace(0, 1, 26))
    P, N = s.at(c[:, 0], c[:, 1], .08)
    p.braid(P, N, s.w(c[:, 0], c[:, 1]), .30, "gold", h=.10, kx=0)
    return S


def plaid(p):
    """蓝格内裙：只有前面开口那一段看得见，两边压在外裙底下。"""
    n = 9
    x, d = [], []
    for k in range(n):
        x += [k, k + .10, k + .90, k + .97]
        d += [-.55, -.10, .30, .05]
    x, d = np.array(x + [n]) / n, np.array(d + [-.55])
    v = np.array([0, .3, .6, .85, 1])[:, None]
    phi = mix(0, 44, x)[None]
    z = mix(97.0, 79.2, v)
    G = E.at(phi, z, mix(-1.0, .55, v) + d * ramp(v, -.2, 1))
    A = x[None] * 22 * np.ones_like(v)
    p.sheet(G, skw(E.at(phi, z)), "plaid", A, v * 18, back=("blue", x[None], v), th=.12, rims=(1, 1, 0, 1), sym=(1, 0))


def petti_hem(phi):
    """两层白荷叶边的下沿：前面高、两侧和后面低，腿和袜口才露得出来。"""
    a = np.abs((np.asarray(phi) + 180) % 360 - 180)
    return np.interp(a, [0, 40, 90, 140, 180], [76.4, 76.8, 75.2, 74.6, 74.8]), np.interp(a, [0, 32, 62, 95, 140, 180], [75.4, 75.0, 72.4, 70.6, 68.6, 68.2])


def petti(p, navy):
    for k, (z0, folds, amp, seed) in enumerate(((90.0, 24, 1.75, 3), (85.0, 24, 1.9, 8))):
        def place(s, r):
            phi = s * 360
            z = mix(z0, petti_hem(phi)[k], r)
            a = np.abs((phi + 180) % 360 - 180)
            tuck = np.interp(z, [66, 74, 78, 82, 86, 92], [1.3, .6, -.1, -1.2, -2.3, -2.6]) - (.0 if k == 0 else np.interp(a, [0, 40, 80], [1.6, 1.3, .8]))
            tuck = tuck - 1.5 * np.interp(a, [0, 40, 58], [1, 1, 0]) * np.interp(z, [77, 79.5, 84, 90], [0, 1, 1, 0])
            return E.at(phi, z, tuck), E.at(phi, z, tuck + 1) - E.at(phi, z, tuck)
        rows = (0, .40, .60, .80, 1) if k == 0 else (0, .45, .72, 1)
        p.ruffle(place, skw, "petti", folds, lambda r: amp * ramp(r, .22, 1.0), rows=rows, cols=8, omega=.42, th=.12, seed=seed, close=True, hem=.25, dip=.28, wild=.30, puff=.5, back="petti_in" if k else None, inner=True)
    # 里子：从裙撑收进安全裤，从下往上看不到里面
    b = B.Body()
    phi = np.linspace(0, 360, 49)
    G = [E.at(phi, 84.6, -4.4), E.at(phi, 89, -5.2)]
    for z in (94.6,):
        q = E.at(phi, z)
        y0 = b._t(z)[3]
        G.append(b.torso_at(np.arctan2(q[:, 0], y0 - q[:, 1]), np.full(49, z * .01), SK.slim(z * .01) - .004) * 100)
    G = np.array(G)
    W = np.array([skw(G[0]), skw(G[1]), weigh(49, Hips=1.0)])
    p.add(G, grid_faces(3, 49), "petti_in", np.tile(np.linspace(0, 8, 49), 3), np.repeat([.6, .3, .0], 49), W.reshape(3 * 49, -1), 0)
    v, f, _ = SK.shorts(b, CHAIN)
    h = legs.hip_weights(v)
    navy.add(v * 100, f, "dark", .5, .5, weigh(len(v), **h), 0)


# ---- 围裙 --------------------------------------------------------------------------------------------
def apron_off(z):
    return np.interp(z, [88, 97, 103, 108, 110.5, 112], [2.6, 2.2, 1.8, 1.35, .75, .35])


def bib(u, v):
    """围裙的 (x, z)：上窄下宽，底边是圆的。"""
    u, v = np.broadcast_arrays(np.asarray(u, float), np.asarray(v, float))
    w = PchipInterpolator([0, .2, .5, .8, 1], [6.9, 7.8, 9.0, 9.3, 8.5])(v)
    return u * w, TOP - v * 21.6 + ramp(v, .25, 1) * np.abs(u) ** 2.6 * 6.2


def apron(p):
    v = np.array([0, .06, .16, .28, .40, .52, .64, .75, .85, .93, 1.0])[:, None]
    u = np.linspace(-1, 1, 21)[None]
    x, z = bib(u, v)
    fold = .30 * np.sin(u * 8.5 + .6) * ramp(v, .1, .9) + .16 * np.sin(u * 17 + 2) * ramp(v, .5, 1)
    p.sheet(E.face(x, z, apron_off(z) + fold), skw(E.face(x, z)), "apron", x + 10, TOP - z, back=("petti_in", .5 + u * .3, v), th=.14, rims=(1, 1, 1, 1))
    e = np.concatenate([np.stack(bib(-1.0, np.linspace(.27, 1, 30)), -1), np.stack(bib(np.linspace(-1, 1, 41)[1:-1], 1.0), -1), np.stack(bib(1.0, np.linspace(1, .27, 30)), -1)])
    e = along(e, np.linspace(0, 1, 400))
    d = unit(np.gradient(e, axis=0))
    d = np.stack([np.convolve(np.pad(d[:, i], 25, mode="edge"), np.ones(51) / 51, "valid") for i in (0, 1)], -1)
    n = np.stack([d[:, 1], -d[:, 0]], -1)

    def place(s, r):
        i = s * 399
        g = lambda a: np.stack([np.interp(i, np.arange(400), a[:, j]) for j in (0, 1)], -1)
        full = np.minimum(np.minimum(s, 1 - s) / .06, 1) ** .6
        q = g(e) + unit(g(n)) * ((r * 4.3 * mix(.35, 1, full)) - .35)[:, None]
        o = apron_off(q[:, 1]) + .28 + r * .15
        P = E.face(q[:, 0], q[:, 1], o)
        return P, unit(E.face(q[:, 0], q[:, 1], o + 1) - P)
    p.ruffle(place, skw, "frill", 20, lambda r: .85 * ramp(r, -.05, 1), rows=(0, .3, .65, 1), cols=8, omega=.42, th=.10, seed=5, hem=.12, dip=.22, fade=lambda s: ramp(np.minimum(s, 1 - s), -.02, .13))


# ---- 挂件 --------------------------------------------------------------------------------------------
def tabs(cloth, metal):
    """四条尖头的皮带牌：前后各两条，从金饰底下垂到荷叶边外面。只做左边，右边镜像。"""
    for phi in (26.0, 151.0):
        q, t = np.linspace(-1, 1, 5), np.linspace(0, 1, 8)
        Q, T = np.meshgrid(q, t)
        z = mix(89.2, 78.6, T) - ramp(T, .86, 1) * (1 - np.abs(Q)) * 2.0
        off = np.interp(z, [76, 82, 90], [3.7, 3.0, 2.0])
        c = E.at(phi, z, off)
        r = unit(E.at(phi + 1, z, off) - c)
        G = c + r * (Q * 1.55)[..., None]
        W = skw(E.at(phi, z))
        cloth.sheet(G, W, "tab", Q * .5 + .5, T, th=.20)
        # 金饰：菱形框、横着的一对叶子、蓝宝石
        z0 = 89.6
        o = E.at(phi, z0, 2.55)
        n = unit(E.at(phi, z0, 3.5) - E.at(phi, z0, 2.5))
        up = unit(E.at(phi, z0 + 1, 2) - E.at(phi, z0 - 1, 2))
        up = unit(up - n * (up @ n))
        R = np.cross(up, n)
        w = skw(o[None])[0]
        at = lambda dx, dz, dn=0, a=0: (o + R * dx + up * dz + n * dn, R * np.cos(a) + up * np.sin(a), up * np.cos(a) - R * np.sin(a), n)
        metal.frame(at(0, 0), diamond(2.6, 4.4), w, width=.36, h=.28)
        for s in (1, -1):
            metal.dome(at(s * 2.2, .2, .02, s * .30), diamond(2.6, .95), w, "gold2", h=.28)
        metal.dome(at(0, 2.9, .02), diamond(.75, 2.4), w, "gold2", h=.26)
        metal.dome(at(0, 0, .05), diamond(1.35, 2.4), w, "gem", h=.34)
        o = E.at(phi, 80.0, np.interp(80, [76, 82, 90], [3.7, 3.0, 2.0]) + .12)
        W1 = skw(o[None])[0]
        metal.dome((o, R, up, n), diamond(.85, 1.6), W1, "pearl", h=.22)


def hips(cloth, metal):
    """围裙两角：黑蝴蝶结、心形蓝宝石扣、斜挂的金边吊牌。左边。"""
    x, z = 7.0, 110.3
    fr = E.frame(x + 2.3, z - .1, 1.6, tip=-12)
    w = skw(E.face(x + 1.5, z)[None])[0]
    cloth.bow(fr, w, (4.4, 2.1, .75), tails=(), knot=(1.2, 1.4, .5), cells=("bow", "bowtail", "bowknot"), th=.12, pinch=.2, steps=11, rows=6)
    p, r, u, n = E.frame(x, z, 3.05, tip=0)
    metal.frame((p, r, u, n), heart(3.5, 3.5), w, width=.52, h=.42)
    metal.dome((p, r, u, n), heart(3.15, 3.15), w, "gem", h=.50)
    p, r, u, n = E.frame(x + 2.1, z - 4.6, 2.55, tip=26)
    w = skw(E.face(x + 2.1, z - 4.6)[None])[0]
    metal.frame((p, r, u, n), box(2.7, 7.0, 1.0), w, width=.42, h=.42, base=-.12)
    cloth.dome((p, r, u, n), box(2.4, 6.7, .9), w, "tag", prof=((1, -.6), (1, .5), (.94, .7)), h=.3)
    metal.dome((p - u * 2.4, r, u, n), oval(1.15, 1.15, 12), w, "pearl", h=.42)


def waist_bow(p):
    """腰后的大白蝴蝶结。尾巴从它底下出来，两条垂带往两边让开。"""
    z0 = 108.6
    O = E.face(0, z0, 1.9, back=True)
    at = (O, np.array([-1., 0, 0]), np.array([0, 0, 1.]), np.array([0, 1., 0]))

    def out(x, dz):
        return float(E.face(x, z0 + dz, 0, back=True)[1] - O[1]) + 2.7
    tails = []
    for s in (1, -1):
        c = [(.9, -.6), (3.6, -7.0), (6.4, -13.5), (8.2, -18.2)]
        tails.append(([(s * x, d, out(x, d) if i else .0) for i, (x, d) in enumerate(c)], (2.8, 8.6), s * 2.6))
    p.bow(at, torso_w(z0)[0], (10.2, 4.5, 2.6), tails, knot=(2.7, 3.1, 1.1), sweep=.42, cells=("bigloop", "bigtail", "bigknot"), wt=lambda P, t, s: skw(P), th=.16, tilt=.06, pinch=.45, rows=9, steps=15)


# ---- 贴图 --------------------------------------------------------------------------------------------
def almond(k, a, b, deg, l, w, c):
    """一片柳叶：从 (a, b) 朝 deg 度（0 向右、90 向上）长 l。"""
    t = np.linspace(0, 1, 12)
    y = w / 2 * np.sin(np.pi * t ** .8)
    q = np.radians(deg)
    P = np.concatenate([np.stack([t * l, y], -1), np.stack([t * l, -y], -1)[::-1]])
    k.poly(np.stack([a + P[:, 0] * np.cos(q) - P[:, 1] * np.sin(q), b - P[:, 0] * np.sin(q) - P[:, 1] * np.cos(q)], -1), c)


def fleur(k, a, b, h, st, w=.17):
    """十字花：底下一对卷草、两对叶子、竖梗，顶上四瓣尖花。b 是花脚，往上长 h。深色垫一层，像绣出来有厚度。"""
    for d, c in ((.07, st.gold_deep), (0, st.gold)):
        A, B_ = a + d, b + d
        L = lambda q, ww=w, e=(.1, .35): k.stroke([(A + x * h, B_ - y * h) for x, y in q], ww, c, 1, e)
        L([(0, -.02), (0, .70)], w * .95, (0, 0))
        for s in (1, -1):
            L([(0, .04), (s * .20, -.01), (s * .37, .08), (s * .36, .22), (s * .24, .25), (s * .22, .16)])
            L([(0, .28), (s * .14, .30), (s * .27, .40), (s * .24, .52), (s * .15, .50)], w * .85)
            almond(k, A, B_ - .14 * h, 90 - s * 48, .30 * h, .13 * h, c)
            almond(k, A, B_ - .44 * h, 90 - s * 40, .20 * h, .10 * h, c)
            almond(k, A, B_ - .74 * h, 90 - s * 90, .23 * h, .13 * h, c)
            k.disc((A + s * .30 * h, B_ - .62 * h), w * .52, c)
        almond(k, A, B_ - .74 * h, 90, .34 * h, .14 * h, c)
        almond(k, A, B_ - .74 * h, -90, .16 * h, .10 * h, c)
    k.disc((a, b - .74 * h), w * .62, st.gold_light)


def vine(k, a0, a1, b, st, amp=.45, pitch=2.6, w=.16):
    """花和花之间的卷藤，带小叶子和圆点。"""
    x = np.arange(a0, a1 + .01, .2)
    y = lambda q: b - amp - amp * np.sin((q - a0) / pitch * 2 * np.pi)
    for d, c in ((.06, st.gold_deep), (0, st.gold)):
        k.stroke(np.stack([x + d, y(x) + d], -1), w, c, 1, (.06, .06), curve=False)
        for i, q in enumerate(np.arange(a0 + pitch * .25, a1, pitch * .5)):
            s = 1 if i % 2 else -1
            almond(k, q + d, y(q) + d, s * 62, .95, .34, c)
            almond(k, q + d, y(q) + d, 180 - s * 38, .62, .24, c)
            k.disc((q - .42 + d, y(q) - s * .78 + d), w * .62, c)


def paint_over(key, st):
    q = PANEL[key]
    ks = {"front": (7.2, 14.8, 21.8), "side": (4.6, 11.4, 18.4, 26.2), "back": (4.2, 11.0, 18.4, 24.8)}[key]

    def paint(k):
        H = OVER_H
        k.fill(st.navy)
        up = H - k.B                                                       # 离下摆多高
        k.lay(st.navy_light, .5 * ramp(up, 6, 15) * ramp(up, 27, 18))
        k.lay(st.navy_dark, .75 * ramp(up, 24, 30))
        g = np.random.default_rng(len(key) + 3)
        # 从腰里压出来的褶：上尖下宽的深色长楔子，旁边跟一条亮边
        x = 1.2
        while x < q["w"] - .8:
            l, w = g.uniform(11, 21), g.uniform(.7, 1.5)
            dx = g.uniform(-.6, .8)
            k.poly([(x, 1.0), (x + w * .35 + dx * .5, 1 + l * .55), (x + dx, 1 + l), (x - w * .55 + dx * .5, 1 + l * .6)], st.navy_dark, .85)
            k.stroke([(x + w * .30, 2.0), (x + w * .62 + dx * .5, 1 + l * .5), (x + dx + .5, l * .92)], .22, st.navy_light, .8)
            x += g.uniform(2.9, 4.8)
        for c in ks:                                                       # 下摆兜起来的阴影
            k.poly([(c - 3.2, H - 2.6), (c - 2.5, H - 8.6), (c - 1.6, H - 12.5), (c - 1.8, H - 7), (c - 1.5, H - 2.6)], st.navy_dark, .55)
        k.twill()
        vine(k, .5, q["w"] - .5, H - 3.9, st)
        for i, c in enumerate(ks):
            fleur(k, c, H - 4.1, 4.7 if i % 2 == (key == "side") else 3.7, st)
        # 下摆：金线（另有立体的一道）、藏青、发亮的青线、蓝边
        k.lay(st.navy_dark, ramp(up, 2.9, 2.8) * .55)
        k.lay(st.blue_deep, ramp(up, 1.62, 1.55))
        k.lay(st.cyan, ramp(up, 1.62, 1.56) * ramp(up, .98, 1.04))
        k.lay("#D9F6FF", ramp(np.abs(up - 1.34), .15, .08) * (.45 + .55 * (np.sin(k.A * 1.1 + 1) > .1)))
        k.lay(st.blue_deep, ramp(np.abs(up - 1.80), .12, .06) * .8)
        k.stitch([(0, H - .45), (q["w"], H - .45)], .06, st.blue, .8)
    return paint


def paint_plaid(st):
    def paint(k):
        k.fill(st.plaid)
        x, y = k.A, k.B
        c = x % (22 / 9)
        k.lay(st.plaid_light, .55 * ramp(np.abs(c - 1.35), .72, .68))
        for o, w, a in ((.62, .07, .9), (.92, .04, .8), (1.35, .09, .95), (1.78, .04, .8), (2.05, .07, .9)):
            k.lay("#F2F8FF", a * ramp(np.abs(c - o), w + .03, w))
        for o, w in ((15.0, .10), (15.45, .04), (10.4, .10), (10.85, .04), (5.8, .10)):
            k.lay("#F2F8FF", .85 * ramp(np.abs(y - o), w + .03, w))
        k.lay(st.blue_deep, .70 * ramp(c, .30, .24) + .9 * ramp(c, 22 / 9 - .20, 22 / 9 - .14))
        k.lay(st.plaid_light, ramp(np.abs(c - 2.18), .05, .02))
        k.lay(st.blue_deep, .62 * ramp(y, 10.4, 9.0))                      # 围裙和外裙罩下来的影子
        k.stitch([(0, 17.3), (22, 17.3)], .06, st.blue_deep, .8)
    return paint


def paint_frill(st, w, h, deep=1.0, trim=None, inside=False, seed=2):
    """一段荷叶边，8 道褶（横坐标就是第几道褶）、竖 0–1。褶谷里一道利落的影子，缝线往下散开细褶。"""
    def paint(k):
        k.fill(st.white if not inside else st.white_soft)
        g = np.random.default_rng(seed)
        A, Bb = k.A, k.B
        c = (A - .25) % 1                                                  # 0 褶峰，.5 褶谷
        lo, hi = mix(.40, .30, ramp(Bb, 0, 1)), mix(.62, .80, ramp(Bb, .05, 1))
        k.lay(st.white_soft, ramp(c, lo - .02, lo) * ramp(c, hi + .02, hi) * .95)
        lo2 = mix(.44, .40, Bb)
        hi2 = lo2 + mix(.10, .20, Bb) * ramp(Bb, 1.05, .55)
        k.lay(st.white_fold, ramp(c, lo2 - .015, lo2) * ramp(c, hi2 + .015, hi2) * ramp(Bb, .97, .80) * deep)
        for i in range(8):
            for _ in range(3):
                a = i + g.uniform(.02, .98)
                l = g.uniform(.18, .46)
                k.stroke([(a, 0), (a + g.uniform(-.06, .06), l)], g.uniform(.05, .10), st.white_fold, .9 * deep, (0, .9))
        k.lay(st.white_deep, ramp(Bb, .045, .012) * .8)
        if inside:
            k.lay(st.white_deep, .35 + 0 * A)
            k.lay(st.white_deep, ramp(Bb, .8, 0) * .45)
        if trim:
            k.lay(trim, ramp(Bb, .885, .90))
            k.lay(st.navy_light, ramp(np.abs(Bb - .945), .022, .010) * .7)
        else:
            k.lay(st.white_deep, ramp(np.abs(Bb - .925), .010, .004) * .65)
    return paint


def whale(k, x, y, s, c, light="#FFFFFF"):
    """围裙角上的小鲸鱼：圆身子、翘尾巴、喷三滴水。"""
    q = lambda P: [(x + a * s, y - b * s) for a, b in P]
    body = smooth([(-1.0, .10), (-.92, .48), (-.55, .78), (-.05, .80), (.42, .55), (.78, .22), (1.02, .26), (1.10, .55), (1.26, .58), (1.22, .20), (.98, -.18), (.60, -.44), (.05, -.60), (-.50, -.56), (-.86, -.30), (-1.0, .10)], 80)
    k.poly(q(body), c)
    for P in ([(1.12, .48), (.88, .72), (.72, 1.0), (1.02, .98), (1.18, .80)], [(1.16, .50), (1.24, .80), (1.44, 1.02), (1.56, .74), (1.40, .56)]):
        k.poly(q(smooth(P + P[:1], 40)), c)
    k.stroke(q([(-.93, -.06), (-.52, -.30), (.02, -.34), (.40, -.20)]), .07 * s, light, 1, (.2, .3))
    k.disc(q([(-.46, .16)])[0], .075 * s, light)
    k.disc(q([(.16, .10)])[0], .075 * s, light)
    for a, b, r in ((-.42, 1.30, .11), (-.16, 1.62, .13), (.12, 1.28, .11)):
        k.poly(q(smooth([(a, b + r * 1.6), (a + r, b - r * .2), (a, b - r), (a - r, b - r * .2), (a, b + r * 1.6)], 30)), c)


def paint_apron(st):
    def paint(k):
        k.fill(st.white)
        F, D, S = st.white_fold, st.white_deep, st.white_soft
        # 两角往中间扯出来的褶，底下兜着的软影
        for s, seed in ((1, 0), (-1, 1)):
            X = lambda a: 10 + s * a
            k.poly(np.stack([X(np.array([6.8, 6.0, 4.6, 5.6, 6.9])), np.array([.4, 6.0, 12.5, 6.5, 3.0])], -1), S)
            k.stroke([(X(6.4), .6), (X(5.0), 5.2), (X(3.3), 9.6)], .42, F, 1, (.1, .8))
            k.stroke([(X(6.0), .5), (X(3.6), 3.2), (X(1.0), 4.6)], .34, F, 1, (.1, .8))
            k.stroke([(X(7.4), 4.6), (X(7.6), 9.4), (X(6.9), 14.4)], .40, F, .9, (.3, .7))
            k.stroke([(X(8.6), 9.0), (X(8.5), 13.0), (X(7.6), 16.0)], .30, F, .9, (.3, .7))
            k.stroke([(X(3.2), 21.2), (X(3.6), 17.0), (X(3.0), 13.4)], .36, F, .8, (.1, .8))
        k.poly(smooth([(9.2, 21.4), (9.0, 17), (9.6, 12.5), (10.2, 16.5), (10.5, 21.4)], 30), S)
        k.stroke([(12.2, 21.4), (12.6, 18.4), (12.0, 15.8)], .30, F, .8, (.1, .8))
        k.lay(D, ramp(k.B, .9, .2) * .7)
        for a in np.arange(3.6, 16.6, .75):                                 # 腰上的碎褶
            k.stroke([(a, 0), (a + .1 * np.sin(a * 7), 1.5 + .8 * np.sin(a * 3.3) ** 2)], .16, D, .75, (0, .9))
        # 沿边一道缉线
        e = np.concatenate([np.stack(bib(-.955, np.linspace(.05, .97, 40)), -1), np.stack(bib(np.linspace(-.955, .955, 41), .975), -1), np.stack(bib(.955, np.linspace(.97, .05, 40)), -1)])
        k.stitch(np.stack([e[:, 0] + 10, TOP - e[:, 1]], -1), .07, D, .9)
        whale(k, 15.0, 15.0, 1.75, st.whale)
    return paint


def paint_leather(st, w, h, edge=.0, line=None, gem=False, point=False):
    """窄条皮带：四周一圈金边，中间一道柔光。坐标 0–1。"""
    def paint(k):
        k.fill(st.navy)
        a, b = np.minimum(k.A, 1 - k.A) * w, k.B * h
        k.lay(st.navy_light, ramp(np.abs(k.A - .36), .13, .10) * ramp(k.B, .05, .12) * ramp(k.B, .92, .8) * .8)
        k.lay(st.navy_dark, ramp(k.A, .70, .74) * .8)
        d = np.minimum(a, np.minimum(b, h - b) + (0 if not point else 9 * (b < h / 2)))
        if edge:
            k.lay(st.gold_deep, ramp(d, edge + .06, edge + .03))
            k.lay(st.gold, ramp(d, edge, edge - .03))
            k.lay(st.gold_light, ramp(np.abs(d - edge * .45), edge * .22, edge * .1) * (k.A < .5))
    return paint


def paint_loop(st, main, light, dark, deep, L, H, edge=None):
    """蝴蝶结的耳朵：从结里散开的尖褶，边上一道缉线或金边。a 沿丝带、b 竖着。"""
    def paint(k):
        k.fill(main)
        l = L * 2.3
        g = np.random.default_rng(int(L * 10))
        for e, s in ((0, 1), (l, -1)):
            for t in np.linspace(.16, .84, 5):
                r, y0 = g.uniform(.24, .46) * L, H * 2 * mix(.5, t, .55)
                y1 = 2 * H * t + g.uniform(-.1, .1) * H
                k.stroke([(e, y0), (e + s * r * .5, mix(y0, y1, .6)), (e + s * r * 1.25, y1)], H * .20, dark, 1, (0, .9))
                k.stroke([(e, y0), (e + s * r * .4, mix(y0, y1, .5)), (e + s * r * .8, y1)], H * .09, deep, 1, (0, .9))
        k.poly(smooth([(L * .72, 2 * H), (L * .86, H * 1.35), (L * 1.02, H * .9), (L * 1.10, H * 1.4), (L * 1.16, 2 * H)], 40), dark, .8)
        k.poly(smooth([(L * .40, H * .55), (L * .70, H * .42), (L * .96, H * .60), (L * .70, H * .70), (L * .40, H * .55)], 40), light, .9)
        k.lay(deep, ramp(k.A, L * .10, 0) * .5 + ramp(k.A, l - L * .10, l) * .5)
        k.lay(dark, .55 * ramp(k.A, L * 1.28, L * 1.34))
        d = np.minimum(k.B, 2 * H - k.B)
        if edge:
            k.lay(st.gold_deep, ramp(d, .30, .27))
            k.lay(st.gold, ramp(d, .25, .22) * ramp(d, .07, .10))
        else:
            q = min(.35, H * .16)
            k.stitch([(0, q), (l, q)], .06, deep, .8)
            k.stitch([(0, 2 * H - q), (l, 2 * H - q)], .06, deep, .8)
    return paint


def paint_tail(st, main, light, dark, deep, edge=None):
    """垂带：0–1 坐标，两三道长褶。"""
    def paint(k):
        k.fill(main)
        k.poly(smooth([(.30, 0), (.26, .35), (.36, .80), (.48, .55), (.44, .2), (.40, 0)], 40), dark)
        k.stroke([(.52, 0), (.60, .3), (.66, .62)], .07, deep, .9, (0, .8))
        k.stroke([(.38, 0), (.34, .2), (.26, .45)], .06, deep, .9, (0, .8))
        k.stroke([(.80, 1), (.76, .8), (.82, .5)], .08, dark, 1, (0, .8))
        k.stroke([(.10, .25), (.12, .6), (.09, .95)], .05, light, .9)
        k.lay(deep, ramp(k.B, .10, .0) * .8)
        d = np.minimum(np.minimum(k.A, 1 - k.A), (1 - k.B) * k.h * k.ky / (k.w * k.kx))
        if edge:
            k.lay(st.gold_deep, ramp(d, .125, .11))
            k.lay(st.gold, ramp(d, .10, .085) * ramp(d, .03, .045))
        else:
            k.lay(deep, ramp(np.abs(d - .075), .012, .005) * .7)
    return paint


def paint_knot(st, main, light, dark, deep, edge=None):
    def paint(k):
        k.fill(main)
        c = (k.A + .5) % 1                                                 # .5 正前
        k.lay(dark, ramp(np.abs(c - .5), .17, .24))
        for a, w in ((.44, .03), (.53, .035), (.60, .025)):
            k.stroke([(a - .5 + (a < .5), .05), ((a - .5 + (a < .5)) + .01, .5), (a - .5 + (a < .5), .95)], w, deep, .9, (.3, .3))
        k.lay(light, ramp(np.abs(c - .485), .022, .012) * ramp(np.abs(k.B - .5), .34, .2))
        k.lay(deep, ramp(np.abs(k.B - .5), .43, .48) * .7)
        if edge:
            k.lay(st.gold, ramp(np.abs(np.abs(k.B - .5) - .36), .05, .035))
    return paint


def flat(c, c2=None):
    def paint(k):
        k.fill(c)
        if c2:
            k.lay(c2, ramp(k.B / k.h, .9, .1) * .8)
    return paint


def cells(navy, white, st):
    """登记这一部分要用的格子。"""
    for k, q in PANEL.items():
        navy.cell("over_" + k, q["w"], OVER_H, 23, paint_over(k, st))
    navy.cell("plaid", 22, 18, 22, paint_plaid(st))
    navy.cell("blue", 1, 1, 160, flat(st.lining, st.blue_deep), 260)
    navy.cell("dark", 1, 1, 20, flat(st.shorts))
    navy.cell("tab", 1, 1, 90, paint_leather(st, 3.1, 12, .34, point=True), 330)
    navy.cell("tag", 1, 1, 70, paint_leather(st, 2.4, 6.7, 0), 180)
    n = (st.navy, st.navy_light, st.navy_dark, st.navy_deep)
    w = (st.white, "#FFFFFF", st.white_fold, st.white_deep)
    navy.cell("bow", 4.4 * 2.3, 4.2, 30, paint_loop(st, *n, 4.4, 2.1, True))
    navy.cell("bowtail", 1, 1, 90, paint_tail(st, *n, True), 200)
    navy.cell("bowknot", 1, 1, 170, paint_knot(st, *n), 70)
    white.cell("petti", 8, 1, 120, paint_frill(st, 32, 13), 300)
    white.cell("petti_in", 8, 1, 60, paint_frill(st, 32, 13, inside=True), 150)
    white.cell("frill", 8, 1, 78, paint_frill(st, 16, 4, seed=6), 150)
    white.cell("apron", 20, 22.6, 38, paint_apron(st))
    white.cell("bigloop", 10.2 * 2.3, 9.0, 24, paint_loop(st, *w, 10.2, 4.5))
    white.cell("bigtail", 1, 1, 230, paint_tail(st, *w), 520)
    white.cell("bigknot", 1, 1, 240, paint_knot(st, *w), 100)


def build(P, st):
    """P: {"cloth", "petti", "apron", "knot", "metal"} 五个 Piece。"""
    c, m = P["cloth"], P["metal"]
    i = c.mark()
    over(c)
    plaid(c)
    c.mirror(i)
    petti(P["petti"], c)
    apron(P["apron"])
    waist_bow(P["knot"])
    d = P["trim"]
    i, j = d.mark(), m.mark()
    tabs(d, m)
    hips(d, m)
    d.mirror(i)
    m.mirror(j)
