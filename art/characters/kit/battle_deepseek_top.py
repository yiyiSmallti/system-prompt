"""DeepSeek 战斗装的上半身：衬衫（衣身和翻领用 shirt.py 的）、泡泡袖、胸前荷叶边、背带、束腰、短斗篷和翻下来的兜帽领、
领口黑蝴蝶结和蓝宝石、手套和袖口荷叶边、头箍、脑后白蝴蝶结。

斗篷按站着垂手的样子做，再按权重倒回 T 姿：两侧跟着上臂走，前襟和后背跟胸。
"""
import functools
import os
from dataclasses import replace

import numpy as np
from scipy.interpolate import LinearNDInterpolator, NearestNDInterpolator, PchipInterpolator
from scipy.spatial import cKDTree

import body as B
import hair
import hands
import parts as PT
import shirt
from battle_deepseek_skirt import E, flat, paint_frill, paint_knot, paint_leather, paint_loop, paint_tail, skw, torso_w
from battle_deepseek_tool import *
from parts import Mat
import wear_deepseek_battle as WR

CHIN = 140.9
CORSET = (111.0, 120.8)
CINCH = PchipInterpolator([105, 111, 114, 117.5, 120.8, 124.5, 129, 134], [.76, .76, .765, .715, .715, .82, .94, 1.0])       # 束腰把腰勒细多少：里面没有身体，只看外形
REF = B.Body().joints


# ---- 站姿 --------------------------------------------------------------------------------------------
@functools.lru_cache(1)
def stand():
    """垂手站着时肩和上臂各骨的 4×4（厘米），和 rig.pose("stand") 一致。"""
    out = {}
    for s, k in (("Left", 1), ("Right", -1)):
        M = np.eye(4)
        for n, deg in (("Shoulder", 7), ("Arm", 64)):
            h = M @ np.array([*np.array(REF[n]) * [k * 100, 100, 100], 1])
            a = np.radians(deg * k)
            R = np.eye(4)
            R[0, 0], R[0, 2], R[2, 0], R[2, 2] = np.cos(a), np.sin(a), -np.sin(a), np.cos(a)
            R[:3, 3] = h[:3] - R[:3, :3] @ h[:3]
            M = R @ M
            out[s + n] = M
    return out


def arm_w(x):
    x = np.atleast_1d(np.asarray(x, float))
    f, h = ramp(x, 27.3, 36.3), ramp(x, 48.5, 55.5)
    return weigh(len(x), LeftArm=1 - f, LeftForeArm=f * (1 - h), LeftHand=f * h)


# ---- 衬衫 --------------------------------------------------------------------------------------------
@functools.lru_cache(2)
def _shirt(st):
    s = shirt.Style(white="#FFFFFF", with_bow=False, with_pocket=False, with_badge=False, shoulder=.3, vee=132.6, buttons=(126.8, 122.9), pouch=.6)
    return s, shirt.build(st=s)


class Blouse:
    """衬衫的衣身：给别的零件当底子，问正面某处的点和权重。"""

    def __init__(self, st):
        self.st, self.parts = _shirt(st)
        p = self.p = self.parts[0]
        self.v = p.v * 100
        self.W = weigh(len(p.v))
        for k, w in p.bones.items():
            self.W[:, AT[k]] = w
        n = PT.normals(p.v, p.f)
        k = (n[:, 1] < -.12) & (np.abs(self.v[:, 0]) < 13.5) & (self.v[:, 1] < 0)
        self.f, self.g = LinearNDInterpolator(self.v[k][:, [0, 2]], self.v[k][:, 1]), NearestNDInterpolator(self.v[k][:, [0, 2]], self.v[k][:, 1])
        self.t = cKDTree(self.v)

    def y(self, x, z):
        a = self.f(x, z)
        return np.where(np.isnan(a), self.g(x, z), a)

    def at(self, x, z, off=0.0, e=.9):
        """胸前的点和法线，法线取一小片的平均，细褶不带着跳。"""
        x, z = np.broadcast_arrays(np.asarray(x, float), np.asarray(z, float))
        y = np.mean([self.y(x + a * e, z + b * e) for a in (-1, 0, 1) for b in (-1, 0, 1)], 0)
        dx = (self.y(x + 1.5, z) - self.y(x - 1.5, z)) / 3
        dz = (self.y(x, z + 1.5) - self.y(x, z - 1.5)) / 3
        n = unit(np.stack([dx, -np.ones_like(dx), dz], -1))
        y = np.minimum(y, self.y(x, z))
        return np.stack([x, y, z], -1) + n * np.asarray(off, float)[..., None], n

    def w(self, P, k=8):
        d, i = self.t.query(np.asarray(P, float).reshape(-1, 3), k)
        w = 1 / (d + .3) ** 2
        return top4((self.W[i] * w[..., None]).sum(1) / w.sum(1)[:, None]).reshape(*np.shape(P)[:-1], -1)

    def cut(self):
        """去掉长袖和塞在束腰里的下半截，束腰上沿往里收紧。"""
        p = self.p
        v = self.v
        c = np.array([v[q].mean(0) for q in p.f])
        keep = (np.abs(c[:, 0]) < 16.5) & (c[:, 2] > CORSET[1] - 3.0)
        b = B.Body()
        th = np.arctan2(v[:, 0], b._t(np.clip(v[:, 2], 78, 136))[:, 3] - v[:, 1])
        lim = torso(b, th, v[:, 2], .40)
        k = ramp(v[:, 2], CORSET[1] + 2.2, CORSET[1] - .2) * (np.abs(v[:, 0]) < 13.6)
        out = np.hypot(v[:, 0], v[:, 1] - .3) > np.hypot(lim[:, 0], lim[:, 1] - .3)
        q = v + (lim - v) * (k * out)[:, None]
        q[:, 2] = v[:, 2]
        f = [r for r, a in zip(p.f, keep) if a]
        ids = np.unique(np.concatenate(f))
        new = np.full(len(v), -1)
        new[ids] = np.arange(len(ids))
        body = replace(p, name="battle_shirt", mat="battle_deepseek_shirt", v=q[ids] * .01, f=[[int(new[i]) for i in r] for r in f], uv=p.uv[ids],
                       bones={k: w[ids] for k, w in p.bones.items()}, normals=None, thin=None if p.thin is None else p.thin[ids])
        return [body]


# 翻领：立起来绕脖子一圈再翻下来，前面两个尖搭在斗篷外头。T 形姿势里的控制点，行是里侧、折边、中间、外沿，列从前中到后中
COLLAR = [
    [(0.8, -5.5, 135.5), (4.2, -4.1, 136.6), (6.1, 0.8, 137.9), (4.6, 5.4, 138.1), (0.0, 7.0, 138.1)],
    [(1.1, -6.1, 137.6), (4.6, -4.5, 138.9), (6.6, 0.9, 140.3), (5.0, 6.1, 140.6), (0.0, 7.8, 140.6)],
    [(1.9, -6.7, 136.6), (5.4, -4.9, 138.0), (7.9, 1.1, 139.0), (6.0, 7.1, 139.2), (0.0, 9.1, 139.2)],
    [(3.2, -7.0, 135.0), (5.7, -5.2, 137.2), (9.0, 1.2, 137.6), (6.9, 8.1, 137.8), (0.0, 10.2, 137.8)]]


def collar(p, st):
    u, v = np.linspace(0, 1, 25), np.array([0, .18, .30, .38, .50, .68, .85, 1])
    G = net(COLLAR, u, v, np.linspace(0, 1, 5))
    G[:, -1, 0] = 0
    k = np.repeat(np.interp(v, [0, .33, .66, 1], [.15, .2, .12, .05]), 25)
    p.sheet(G, weigh(len(k), Spine2=1 - k, Neck=k).reshape(8, 25, -1), "collar", u * 12, v[:, None] * 3, th=.14, rims=(0, 1, 1, 0), sym=(0, 1))


def sleeves(p, lace, bl, st):
    """泡泡袖：肩头和袖口抽碎褶，中间鼓起来；袖口一道束带、一圈荷叶边、外侧一只青色小蝴蝶结。"""
    xs = np.array([11.8, 12.8, 14.2, 15.9, 17.8, 19.7, 21.3, 22.6, 23.4, 23.9])
    rr = PchipInterpolator([11.8, 13.4, 15.6, 18.6, 21.0, 22.8, 23.9], np.array([5.2, 6.7, 7.75, 8.0, 7.3, 5.9, 4.55]))(xs)
    rr = 4.4 + (rr - 4.4) * st.puff
    n = 60
    th = np.linspace(0, 2 * np.pi, n + 1)
    g = np.random.default_rng(4)
    ph = np.interp(th, np.linspace(0, 2 * np.pi, 16), np.append(q := g.uniform(-.5, .5, 15), q[0]))

    def at(th, x, r):
        th, x, r = np.broadcast_arrays(np.asarray(th, float), np.asarray(x, float), np.asarray(r, float))
        c = np.stack([np.interp(x, B.ARM[:, 0], B.ARM[:, 3]), np.interp(x, B.ARM[:, 0], B.ARM[:, 4])])
        sag = .92 + .10 * np.sin(th) ** 2                                       # 前后扁一点
        return np.stack([x, c[1] - r * sag * np.cos(th), c[0] + r * np.sin(th)], -1)
    G = []
    for x, r in zip(xs, rr):
        k = max(ramp(x, 15.5, 12), ramp(x, 19.5, 23.6))
        rip = np.sin(15 * th + ph) * (.10 + .24 * k) * ramp(x, 24.4, 23.6) + .22 * np.sin(4 * th + 1) * (1 - k)
        G.append(at(th, np.full(n + 1, x) + .25 * np.sin(3 * th) * (1 - k), r + rip))
    G = np.array(G)
    a = ramp(G[..., 0], 14.5, 19.5)[..., None]
    W = bl.w(G) * (1 - a) + arm_w(G[..., 0].ravel()).reshape(*G.shape[:2], -1) * a
    W[:, -1] = W[:, 0]
    p.add(G, grid_faces(len(xs), n + 1), "puff", np.tile(np.linspace(0, 45, n + 1), len(xs)), np.repeat((xs - xs[0]) * .9, n + 1), W.reshape(-1, W.shape[-1]))
    v = np.array([23.4, 23.7, 24.4, 25.1, 25.4])
    G = np.array([at(th[::3], np.full(21, x), 4.62 + d) for x, d in zip(v, (-.1, .08, .12, .08, -.1))])
    p.sheet(G, arm_w(G[..., 0].ravel()).reshape(5, 21, -1), "plain", .5, np.linspace(0, 1, 5)[:, None], th=.14, close=True, rims=(1, 1, 0, 0))

    def place(s, r):
        t = 2 * np.pi * s
        P = at(t, 24.9 + 2.6 * r, 4.55 + 1.35 * r ** .8)
        return P, unit(at(t, 24.9 + 2.6 * r, 9) - at(t, 24.9 + 2.6 * r, 4))
    lace.ruffle(place, lambda P: arm_w(P[:, 0]), "frill", 16, lambda r: .42 * r, rows=(0, .4, 1), cols=6, omega=.3, th=.08, seed=9, close=True, hem=.12)
    return at


# ---- 胸前 --------------------------------------------------------------------------------------------
def chest(trim, lace, metal, bl, st):
    """左边的一条荷叶边和一条背带，右边镜像。"""
    def place(s, r):
        z = mix(120.6, 132.2, s)
        x = 4.5 + .5 * np.sin(np.pi * s) + r * 2.5 * mix(1, .75, s)
        P, n = bl.at(x, z, .30 + .25 * r)
        return P, n
    lace.ruffle(place, bl.w, "frill", 11, lambda r: .36 * ramp(r, -.1, 1), rows=(0, .4, .75, 1), cols=6, omega=.34, th=.08, seed=12, hem=.10, inner=False)
    z = np.linspace(120.0, 132.4, 12)
    x = np.interp(z, [120, 126, 133], [8.5, 8.9, 9.0])
    P, n = bl.at(x, z, .32, 1.6)
    for _ in range(3):
        P[1:-1] = (P[:-2] + 2 * P[1:-1] + P[2:]) / 4
    trim.braid(P, n, bl.w(P), 1.9, "strap", h=.16, kx=.05, bury=.35, thin=.8)


def torso(b, th, z, off):
    P = b.torso_at(th, np.asarray(z) * .01, np.asarray(off) * .01) * 100
    P[..., 0] *= CINCH(np.clip(P[..., 2], 105, 134))
    return P


def corset(p, trim, metal, b, st):
    """束腰：前片两道金滚边、四颗金扣，上下沿压一条窄边。"""
    zs = np.array([CORSET[1], 120.2, 118.4, 116.6, 114.8, 113.0, 111.7, CORSET[0]])
    off = PchipInterpolator([111, 112, 114, 117, 121], [2.65, 2.15, 1.35, 1.02, 1.10])
    th = np.linspace(0, np.pi, 25)
    c = 30.0

    def G_(th, z, extra=0):
        th, z = np.broadcast_arrays(np.asarray(th, float), np.asarray(z, float))
        return torso(b, th, z, off(z) + extra)
    G = np.array([G_(th, np.full(25, z)) for z in zs])
    G[:, 0, 0] = G[:, -1, 0] = 0
    s = np.linspace(0, 1, 25)
    p.sheet(G, np.array([np.tile(torso_w(z), (25, 1)) for z in zs]), "corset", s * c * 1.24, (CORSET[1] - zs)[:, None], back=("blue", s, .5), th=.22, rims=(1, 1, 0, 0), sym=(1, 1))
    # 立体的上下边和金滚边
    for z, w in ((CORSET[1] - .40, .75), (CORSET[0] + .42, .80)):
        P = G_(th, np.full(25, z), .10)
        n = unit(G_(th, np.full(25, z), 1) - P)
        P[[0, -1], 0] = n[[0, -1], 0] = 0
        trim.braid(P, n, torso_w(z), w, "edge", h=.13, kx=.05, ends=(0, 0), thin=.8)
    z = np.linspace(CORSET[1] - .8, CORSET[0] + .8, 9)
    t = np.interp(z, [111, 121], [.34, .40])
    P = G_(t, z, .10)
    trim.braid(P, unit(G_(t, z, 1) - P), torso_w(z), .42, "gold", h=.12, kx=0, thin=.7)
    for z in (118.5, 113.7):
        t = np.interp(z, [111, 121], [.215, .245])
        P, Q = G_(t, z, .12), G_(t, z, 1.0)
        n = unit(Q - P)
        r = unit(np.cross([0, 0, 1.], n))
        metal.dome((P, r, np.cross(n, r), n), oval(1.75, 1.75, 14), torso_w(z)[0], "button", prof=((1, 0), (1.0, .45), (.86, .80), (.62, .78), (.40, 1.0)), h=.55)


# ---- 斗篷 --------------------------------------------------------------------------------------------
# 站姿里的控制点（厘米）：行是从领口到下摆，列是前襟、前侧、正侧、后侧、后中。照 cape_f、cape_b、mid_l 量出成品该在哪，再按权重反解回来的
CAPE = [
    [(1.6, -6.2, 136.0), (5.8, -2.8, 138.2), (8.0, 1.6, 138.9), (5.8, 6.5, 138.6), (0, 8.2, 138.0)],
    [(5.4, -5.4, 133.9), (10.7, -4.0, 135.1), (14.6, 2.0, 136.4), (11.2, 11.9, 134.0), (0, 13.0, 132.6)],
    [(7.5, -6.6, 130.8), (13.2, -6.4, 130.5), (20.2, 3.3, 131.1), (15.1, 15.5, 127.5), (0, 15.4, 126.2)],
    [(8.4, -8.0, 128.1), (14.4, -6.8, 125.3), (24.6, 6.5, 123.5), (18.0, 17.2, 120.0), (0, 16.3, 119.3)],
    [(9.4, -7.7, 125.9), (15.9, -3.9, 120.8), (28.5, 11.6, 115.8), (19.4, 17.5, 112.7), (0, 16.1, 112.4)]]
CW, CH = 54.0, 25.0                                     # 贴图上半件斗篷多宽多高
CK = np.array([0, .22, .47, .73, 1.0])


def cape_w(u, v):
    """斗篷权重：两侧跟上臂，肩线上掺一点肩，前襟后背跟胸；后背的下半截挂三条飘动链。"""
    u, v = np.broadcast_arrays(np.asarray(u, float), np.asarray(v, float))
    a = np.interp(u, [0, .12, .24, .40, .58, .74, .88, 1], [.06, .26, .62, .86, .86, .52, .12, 0]) * np.interp(v, [0, .2, .42, .65, 1], [0, .22, .72, .96, 1])
    s = .42 * np.interp(u, [0, .2, .4, .62, .85, 1], [.2, .8, 1, .9, .3, 0]) * np.interp(v, [0, .15, .4, .7], [.4, 1, .5, .0])
    h = ramp(v, .30, .95) * .85
    kb, kl = np.interp(u, [.80, 1], [0, 1]) * h, np.interp(u, [.60, .80, 1], [0, .75, 0]) * h
    s = s * (1 - a)
    n = u.size
    W = weigh(n, LeftArm=a.ravel(), LeftShoulder=s.ravel())
    rest = (1 - a - s) * (1 - kb - kl)
    W[:, AT["Spine2"]] = rest.ravel()
    for k, w in (("cape_b", kb), ("cape_l", kl)):
        w = (1 - a - s) * w
        t = ramp(v, .60, .95)
        W[:, AT[k + ":0"]], W[:, AT[k + ":1"]] = (w * (1 - t)).ravel(), (w * t).ravel()
    return top4(W).reshape(*u.shape, -1)


def cape_grid(u, v):
    G = net(CAPE, np.asarray(u, float), np.asarray(v, float), CK)
    G[..., 0] = np.where(np.asarray(u) > .9999, 0, G[..., 0])
    U, V = np.meshgrid(u, v)
    N = grid_normals(net(CAPE, u, v, CK), sym=(0, 1)) if len(u) > 2 else 0
    f = .85 * np.cos(2 * np.pi * (4.2 * U + .12)) + .40 * np.cos(2 * np.pi * (7.9 * U + .3))
    f = f * ramp(V, .15, 1) ** 1.3 * ramp(U, 0, .16) * (.45 + .55 * ramp(np.abs(U - .47), .05, .25))
    f = f + .5 * np.cos(2 * np.pi * 3 * (1 - U)) * ramp(V, .3, 1) * ramp(U, .8, 1)
    G = G + N * f[..., None]
    return G


def cape(p, trim, metal, st):
    u = np.linspace(0, 1, 45)
    v = np.array([0, .09, .19, .29, .39, .50, .60, .70, .80, .90, 1.0])
    G = cape_grid(u, v)
    W = cape_w(*np.meshgrid(u, v))
    ln = np.linalg.norm(np.diff(G, axis=0), axis=-1).sum(0)
    deep = .13 + .45 * ramp(u, 0, .08)[None] * ramp(v, 1, .86)[:, None]                 # 里子离面子远一点，褶子拐弯的地方才不透出来
    p.sheet(G, W, "cape", u[None] * CW, CH - (1 - v[:, None]) * ln, back=("blue", u[None], v[:, None]), th=.26, rims=(1, 1, 1, 0), sym=(0, 1), deep=deep)
    d = np.linspace(0, 1, 181), np.linspace(0, 1, 91)
    g = cape_grid(*d)
    S = Surf(g, cape_w(*np.meshgrid(*d)), grid_normals(g, sym=(0, 1)))
    ln = np.interp(d[0], u, ln)
    # 金边：前襟下来，拐圆角，沿下摆走到后中
    c = [(.030, .10), (.030, .35), (.030, .62), (.030, .82), (.042, .905), (.075, .935)] + [(x, 1 - 1.55 / np.interp(x, d[0], ln)) for x in np.linspace(.13, 1, 22)]
    c = along(smooth(c, 300), np.linspace(0, 1, 60))
    c[-1, 0] = 1
    P, N = S.at(c[:, 0], c[:, 1], .13)
    P[-1, 0] = N[-1, 0] = 0
    p.braid(P, N, S.w(c[:, 0], c[:, 1]), .62, "gold", h=.13, kx=0, ends=(1, 0))
    # 前襟上角：金托蓝宝石，挂两股链子搭到胸前
    o, r, up, n = S.frame(.035, .40, .30)
    w = S.w(np.array([.035]), np.array([.40]))[0]
    metal.frame((o, r, up, n), oval(2.0, 2.5, 14), w, width=.42, h=.34)
    metal.dome((o, r, up, n), oval(1.7, 2.2, 14), w, "gem", h=.55)
    o, r, up, n = S.frame(.032, .56, .22)
    w = S.w(np.array([.032]), np.array([.56]))[0]
    for dz, a, b in ((.9, 1.5, 2.3), (-1.5, 1.15, 1.9)):                              # 底下吊着两颗菱形坠子
        metal.frame((o + up * dz, r, up, n), diamond(a, b), w, width=.26, h=.24)
        metal.dome((o + up * dz, r, up, n), diamond(a * .8, b * .8), w, "gem", h=.36)
    return S


# 翻下来的兜帽：一圈宽边从颈前绕过肩头搭到背后，肩头外侧垂下一个尖，尖底下露出一弯亮蓝里子；往里到领口也是亮蓝。
# 六列从颈前到后中匀着排，行是从帽口到外沿（HOOD_C 是从帽口往里到脖子）。同样是照 cape_f、mid_l 定好成品的位置再反解的
HK = np.linspace(0, 1, 6)
HOOD_A = [
    [(1.0, -7.2, 135.5), (9.3, -6.1, 135.5), (14.0, 3.3, 138.8), (14.7, 10.2, 137.8), (10.5, 15.0, 132.7), (0, 17.8, 127.8)],
    [(1.0, -7.6, 135.2), (10.1, -7.2, 135.0), (15.7, 3.4, 138.5), (16.9, 10.8, 136.6), (12.5, 15.8, 131.8), (0, 19.0, 127.3)],
    [(1.0, -7.9, 134.9), (10.7, -7.9, 134.5), (16.9, 3.5, 137.9), (18.7, 11.2, 135.1), (14.3, 16.2, 130.6), (0, 19.7, 126.5)],
    [(1.0, -8.0, 134.6), (11.1, -8.2, 133.8), (17.5, 3.7, 137.0), (20.0, 11.3, 133.1), (15.6, 16.0, 129.1), (0, 19.5, 125.5)],
    [(1.0, -7.8, 134.2), (11.3, -8.3, 132.9), (17.6, 3.8, 135.8), (20.8, 11.1, 130.8), (16.7, 15.2, 127.3), (0, 18.7, 124.2)]]
HOOD_B = [
    [(1.0, -7.6, 134.4), (10.7, -7.5, 133.4), (16.3, 3.5, 135.7), (19.4, 10.2, 132.1), (15.9, 14.5, 128.0), (0, 18.2, 124.8)],
    [(1.0, -7.7, 134.3), (11.2, -7.9, 133.1), (17.5, 3.8, 134.6), (20.2, 11.2, 131.2), (16.2, 14.9, 127.5), (0, 18.3, 124.4)],
    [(1.0, -7.7, 134.1), (11.8, -8.2, 132.7), (19.1, 4.2, 133.5), (21.4, 12.2, 130.3), (16.5, 15.4, 127.0), (0, 18.5, 124.1)]]
HOOD_C = [
    [(1.0, -7.2, 135.3), (9.2, -6.1, 135.3), (13.8, 3.3, 138.5), (14.5, 10.1, 137.4), (10.3, 14.8, 132.5), (0.0, 17.6, 127.8)],
    [(1.3, -7.6, 136.0), (7.9, -5.7, 137.4), (11.1, 2.1, 139.3), (10.9, 8.0, 138.9), (7.3, 11.8, 136.4), (0.0, 13.9, 134.1)],
    [(1.5, -7.2, 136.1), (5.4, -3.9, 138.2), (7.8, 1.0, 139.1), (6.9, 5.3, 139.0), (4.0, 7.6, 138.6), (0.0, 8.4, 138.4)]]

SINK = ((0, 4, 8, 12, 15), (1.2, 3.0, 3.5, 2.4, 0))                              # 颈前那一段贴着胸口：离正中多远 -> 往后收多少
HOOD_A, HOOD_B, HOOD_C = ([[(x, y + (np.interp(x, *SINK) if y < 0 else 0), z) for x, y, z in q] for q in h] for h in (HOOD_A, HOOD_B, HOOD_C))


def hood(p, st):
    u = np.linspace(0, 1, 41)

    def W(U, V, rise):
        a = .30 * np.interp(U, [0, .25, .45, .65, .9, 1], [0, .6, 1, .7, 0, 0]) * V * rise
        s = .40 * np.interp(U, [0, .25, .45, .65, .9, 1], [.1, .8, 1, .8, .2, 0]) * V
        return weigh(U.size, LeftArm=a.ravel(), LeftShoulder=s.ravel(), Spine2=(1 - a - s).ravel()).reshape(*U.shape, -1)
    for key, C, v, rise in (("lining", HOOD_C, np.linspace(0, 1, 5), 0), ("hood_b", HOOD_B, np.linspace(0, 1, 4), 1.6), ("hood_a", HOOD_A, np.array([0, .10, .22, .36, .5, .64, .78, .9, 1]), .8)):
        G = net(C, u, v, HK)
        U, V = np.meshgrid(u, v)
        if key == "hood_a":
            f = .20 * np.cos(2 * np.pi * 5.3 * U + .5) + .14 * np.cos(2 * np.pi * 9.1 * U)
            G = G + grid_normals(G, sym=(0, 1)) * (f * ramp(V, .2, 1) * ramp(U, 0, .15) * ramp(U, 1, .85))[..., None]
        G[:, -1, 0] = 0
        w = W(U, V if rise else 0 * V, rise)
        if key == "lining":
            p.sheet(G, w, "blue", U, .15 + .8 * V, th=.12, rims=(1, 1, 1, 0), sym=(0, 1))
            continue
        p.sheet(G, w, key, U * 40, V * (17 if key == "hood_a" else 6), back=("blue", U, V), th=.26, rims=(1, 1, 1, 0), sym=(0, 1), deep=.13 + .30 * ramp(np.minimum(V, 1 - V), 0, .15))
        if key == "hood_a":
            d, e = np.linspace(0, 1, 121), np.linspace(0, 1, 61)
            g = net(C, d, e, HK)
            S = Surf(g, W(*np.meshgrid(d, e), rise), grid_normals(g, sym=(0, 1)))
            q = np.linspace(.03, 1, 40)
            P, N = S.at(q, .17, .16)
            P[-1, 0] = N[-1, 0] = 0
            p.braid(P, N, S.w(q, np.full(40, .17)), .46, "gold", h=.12, kx=0, ends=(1, 0))


# ---- 领口 --------------------------------------------------------------------------------------------
def neck_bow(trim, metal, bl, st):
    """黑蝴蝶结、金边，结上压一颗大蓝宝石。"""
    z = 134.0
    y = -7.5                                                                      # 贴着领口，不跟着下面的胸口走，侧面看才不悬空
    n = unit([0, -1, .22])
    at = (np.array([0, y, z]), np.array([1., 0, 0]), np.cross(n, [1., 0, 0]), n)
    w = bl.w(np.array([[2.0, y + 1, 130.0], [-2.0, y + 1, 130.0]])).mean(0)
    w = (w + w[SWAP]) / 2
    tails = []
    for s in (1, -1):
        c = []
        for x, dz in ((.7, -.5), (1.7, -2.9), (2.6, -5.4), (3.3, -7.6)):
            P = bl.at(s * x, z + dz, .85)[0]
            d = P - at[0]
            c.append((d @ at[1], d @ at[2], max(d @ n, -.6)))
        tails.append((c, (1.7, 3.5), s * .9))

    def wt(P, t, s):
        k = "bow_neck_l" if s > 0 else "bow_neck_r"
        W = np.tile(w, (len(P), 1)) * (1 - ramp(t, .05, .4))[:, None]
        W[:, AT[k + ":0"]] = ramp(t, .05, .4) * (1 - ramp(t, .4, .8))
        W[:, AT[k + ":1"]] = ramp(t, .4, .8)
        return W
    trim.bow(at, w, (5.6, 2.4, 1.0), tails, knot=(1.7, 2.0, .7), cells=("neckloop", "bowtail", "bowknot"), wt=wt, th=.14, tilt=.05, pinch=.3, rows=8, steps=13)
    o = at[0] + n * 1.0
    metal.frame((o, *at[1:]), oval(2.9, 3.6, 20), w, width=.55, h=.42)
    metal.dome((o, *at[1:]), oval(2.5, 3.2, 20), w, "gem", prof=((1, 0), (1, .5), (.84, .85), (.5, 1)), h=.62)
    # 两边蓝宝石之间搭着的链子
    for s in (1, -1):
        for sag, x0 in ((2.6, 6.9), (4.2, 7.3)):
            t = np.linspace(0, 1, 14)
            x, zz = mix(1.2, x0, t), mix(132.6, 131.4, t) - sag * 4 * t * (1 - t)
            P = bl.at(s * x, zz, .75 + .3 * np.sin(np.pi * t))[0]
            metal.tube(P if s > 0 else P[::-1], .13, bl.w(P if s > 0 else P[::-1]), "gold2", sides=4)
    ch = {}
    for s, k in ((1, "bow_neck_l"), (-1, "bow_neck_r")):
        C = np.array(tails[0 if s > 0 else 1][0])
        P = at[0] + C @ np.array([at[1], at[2], n])
        ch[k] = [tuple(P[i] * .01) for i in (0, 1, 3)]
    return ch


# ---- 手 ---------------------------------------------------------------------------------------------
def gloves(p, lace, trim, metal, st):
    """白手套：手的网格往外鼓一层；腕上一大一小两圈荷叶边，中间青色缎带、小蝴蝶结和蓝宝石。返回手套（权重带手指，单独一件）。"""
    out = []
    for h in hands.build(neck=False, nails=False):
        side = 1 if h.name.endswith("_l") else -1
        v = np.asarray(h.v)
        n = PT.normals(v, h.f)
        d = .0011 + .0006 * ramp(np.abs(v[:, 0]), .50, .47)
        q = v + n * np.asarray(d)[:, None]
        back = ramp(n[:, 2], -.2, .2)
        uv = p.atlas.uv("glove", (np.abs(v[:, 0]) * 100 - 45.6), v[:, 1] * 100 + 6.2)
        out.append(PT.Part("battle_glove_" + ("l" if side > 0 else "r"), q, h.f, p.mat, uv, .0009, p.color, bones=h.bones))
    c = np.array([2.0, 128.5])
    rad = lambda x: (np.interp(x, B.ARM[:, 0], B.ARM[:, 2]), np.interp(x, B.ARM[:, 0], B.ARM[:, 1]))

    def ring(t, x, off):
        ry, rz = rad(x)
        return np.stack([np.broadcast_to(x, np.shape(t)).astype(float), c[0] - (ry + off) * np.cos(t), c[1] + (rz + off) * np.sin(t)], -1)
    w = weigh(1, LeftForeArm=.62, LeftHand=.38)
    W = lambda P: np.tile(w, (len(P), 1))
    for x0, dx, r0, r1, amp, folds, sg, seed in ((50.1, -4.4, .32, 2.5, .60, 16, -1, 21), (51.1, 2.2, .32, 1.6, .40, 16, 1, 22)):
        def place(s, r):
            t = 2 * np.pi * s * sg
            x = np.full(len(s), x0 + dx * r)
            o = np.full(len(s), r0 + (r1 - r0) * r ** .75)
            return ring(t, x, o), unit(ring(t, x, o + 1) - ring(t, x, o))
        lace.ruffle(place, W, "frill", folds, lambda r: amp * ramp(r, -.05, 1), rows=(0, .35, .7, 1), cols=6, omega=.32, th=.10, seed=seed, close=True, hem=.2)
    t = np.linspace(0, 2 * np.pi, 21)
    G = np.array([ring(t, x, o) for x, o in ((49.6, .30), (49.85, .64), (50.6, .72), (51.35, .64), (51.6, .30))])
    trim.sheet(G, w, "ribbon", np.linspace(0, 1, 21)[None], np.linspace(0, 1, 5)[:, None], th=.14, close=True, rims=(1, 1, 0, 0))
    ribbon_bow(trim, metal, ring(np.array(1.05), 50.6, .86), unit(ring(np.array(1.05), 50.6, 2) - ring(np.array(1.05), 50.6, 1)), [1., 0, 0], w[0], 1.0)
    return out


def ribbon_bow(trim, metal, o, n, right, w, k):
    """青色缎带小蝴蝶结，结上一颗小宝石。"""
    r = unit(np.asarray(right, float) - n * (n @ np.asarray(right, float)))
    u = np.cross(n, r)
    tails = [([(s * .3 * k, -.2, .1), (s * .9 * k, -1.3 * k, .25), (s * 1.3 * k, -2.5 * k, .1)], (.5 * k, 1.1 * k), s * .4) for s in (1, -1)]
    trim.bow((o, r, u, n), w, (2.1 * k, 1.05 * k, .45 * k), tails, knot=(.8 * k, .9 * k, .35), cells=("ribloop", "ribtail", "ribknot"), th=.10, pinch=.12, rows=5, steps=9)
    metal.dome((o + n * .55, r, u, n), oval(.95 * k, 1.15 * k, 12), w, "gem", h=.4)


# ---- 头上 --------------------------------------------------------------------------------------------
def headband(p, st, ch):
    """荷叶边头箍：一条窄白箍贴着头发，从一边的蓝蝴蝶结斜着绕过头顶到另一边；白荷叶边从箍后沿往后上方立起来，边上露出一圈藏青的衬边。脑后另有一只垂着长带的白蝴蝶结。"""
    sh = hair.Shell(np.array(st.head_shell))
    W = weigh(1, Head=1.0)
    to = lambda q: np.stack([q[..., 0], -q[..., 1], q[..., 2] + CHIN], -1)              # 头的坐标 (x, 往前, 离下巴) -> 世界
    if st.headwear:
        c = np.array([0, st.band[0], 12.6])
        a = np.radians(np.linspace(-93, 93, 121))
        up = unit([0, st.band[1], 1.0])                                                 # 从侧面看头箍是斜的：越往上越靠前
        D = np.sin(a)[:, None] * [1.0, 0, 0] + np.cos(a)[:, None] * up
        r = np.linspace(6, 17, 221)
        P = np.array([c + d * np.interp(0, sh.sd(c + d * r[:, None])[0], r) for d in D])
        N = unit(sh.sd(P)[1])
        P = to(P + N * st.head_off)
        N = N * [1, -1, 1]
        for _ in range(4):
            P[1:-1] = (P[:-2] + 2 * P[1:-1] + P[2:]) / 4
        T = unit(np.gradient(P, axis=0))
        N = unit(N - T * (N * T).sum(1, keepdims=True))
        S = np.cross(N, T)
        S = S * np.sign(S[60, 1])                                                       # 往脑后
        k = np.arange(0, 121, 4)
        p.braid(P[k], N[k], W, 1.3, "band", h=.22, kx=.05, bury=.6, thin=.9)

        def place(s, r, h, x0, lift, lean):
            i = s * 120
            g = lambda A: np.stack([np.interp(i, np.arange(121), A[:, j]) for j in range(3)], -1)
            small = mix(.50, 1, np.minimum(np.minimum(s, 1 - s) / .14, 1) ** .7)
            b, n = g(P) + g(S) * x0, unit(g(N))
            d = unit(n + g(S) * mix(*lean, r))
            return b + d * (r * h * small)[:, None] + n * lift, unit(np.cross(d, g(T))) * -1
        flat = lambda P: np.tile(W, (len(P), 1))
        p.ruffle(lambda s, r: place(s, r, 3.15, .10, .16, (.50, 1.05)), flat, "hfrill", 12, lambda r: .42 * ramp(r, -.05, 1), rows=(0, .3, .65, 1), cols=8, omega=.40, th=.12, seed=31, hem=.05, dip=.40, puff=.5)
    if st.hair_bow:
        z0 = 13.4
        o = to(np.array(sh.back(0, z0, st.bow_off)))
        at = (o, np.array([-1., 0, 0]), np.array([0, 0, 1.]), np.array([0, 1., 0]))
        y = lambda z: -float(sh.back(0, max(z, -11), st.bow_off)[1]) - o[1] + .10
        tails = [([(s * x, d, y(z0 + d) + .06 * i ** 2 if i else .1) for i, (x, d) in enumerate(((.7, -.4), (1.5, -5.0), (2.4, -10.5), (3.1, -15.6)))], (1.1, 3.4), s * 1.1) for s in (1, -1)]

        def wt(P, t, s):
            k = "bow_head_r" if s > 0 else "bow_head_l"                                  # 从背后看的右是她的右
            Q = np.zeros((len(P), len(COLS)))
            Q[:, AT["Head"]] = 1 - ramp(t, .05, .35)
            Q[:, AT[k + ":0"]] = ramp(t, .05, .35) * (1 - ramp(t, .4, .8))
            Q[:, AT[k + ":1"]] = ramp(t, .05, .35) * ramp(t, .4, .8)
            return Q
        p.bow(at, W[0], (4.5, 2.4, .60), tails, knot=(1.5, 1.6, .7), sweep=-.12, droop=.70, cells=("headloop", "headtail", "headknot"), wt=wt, th=.14, tilt=-.10, pinch=.28, rows=7, steps=13)
        for s, k in ((1, "bow_head_r"), (-1, "bow_head_l")):
            C = np.array(tails[0 if s > 0 else 1][0])
            Q = o + C @ np.array(at[1:])
            ch[k]["points"] = [tuple(Q[i] * .01) for i in (0, 1, 3)]


# ---- 飘动链 -------------------------------------------------------------------------------------------
def chains(b, st):
    """斗篷后背三条；领结、脑后蝴蝶结的垂带在做的时候填位置。"""
    out = {}
    M = stand()
    feel = dict(kind="coat", stiff=.74, drag=.5, gravity=.30, radius=.02, limit=16)
    for k, u in (("cape_b", 1.0), ("cape_l", .80)):
        q = cape_grid(np.linspace(0, 1, 101), np.linspace(0, 1, 21))
        P = np.array([q[int(v * 20), int(round(u * 100))] for v in (.30, .65, 1.0)])
        w = top4(cape_w(np.full(3, u), np.array([.30, .65, 1.0])))
        w = np.where(np.char.startswith(np.array(COLS), "cape"), 0, w)
        w /= w.sum(1, keepdims=True)
        A = np.einsum("nb,bij->nij", w, np.stack([M.get(c, np.eye(4)) for c in COLS]))
        P = np.linalg.solve(A[:, :3, :3], (P - A[:, :3, 3])[..., None])[..., 0] * .01
        out[k] = dict(parent="Spine2", points=[tuple(p) for p in P], feel=feel)
        if k == "cape_l":
            out["cape_r"] = dict(parent="Spine2", points=[(-x, y, z) for x, y, z in P], feel=feel)
    ribbon = dict(kind="ribbon", stiff=.62, drag=.38, gravity=.25, radius=.010, limit=28)
    for k, par in (("bow_neck_l", "Spine2"), ("bow_neck_r", "Spine2"), ("bow_head_l", "Head"), ("bow_head_r", "Head")):
        out[k] = dict(parent=par, points=None, feel=ribbon)
    return out


# ---- 贴图 --------------------------------------------------------------------------------------------
def paint_cape(st):
    def paint(k):
        H = CH
        k.fill(st.navy)
        up = H - k.B
        k.lay(st.navy_light, .55 * bell(k.A, 24, 7) * bell(up, 17, 5))
        k.lay(st.navy_dark, .7 * ramp(up, 20, 25))
        # 从肩上挂下来的褶
        for x, l, w, d in ((8.5, 15, 1.2, -1.2), (14.5, 12, 1.0, -.6), (30, 16, 1.6, 1.0), (36, 18, 1.3, .8), (42, 15, 1.5, .5), (48.5, 19, 1.2, .2)):
            k.poly(smooth([(x, H - 1.6), (x + w, H - 1.6), (x + w * .6 + d * .5, H - l * .55), (x + d, H - l), (x - w * .1 + d * .5, H - l * .5), (x, H - 1.6)], 40), st.navy_dark, .9)
            k.stroke([(x + w + .25, H - 2.2), (x + w * .9 + d * .5, H - l * .5), (x + d + .5, H - l * .9)], .24, st.navy_light, .8)
        k.twill()
        WR.paste(k, WR.vines(), 3.4, CW, H - 1.55, 14.2)                    # 花纹：前襟到后中一路金线卷草，取自原画
        k.lay(st.blue, ramp(np.abs(up - .30), .16, .10) * .9)                # 最底下一道蓝边
        k.lay(st.navy_dark, ramp(up, .95, .85) * .8)
        k.stitch([(0, H - .42), (CW, H - .42)], .06, st.navy_light, .7)
        k.stitch([(.55, 0), (.55, H)], .06, st.navy_light, .7)
    return paint


def paint_hood(st, w, h, rim):
    def paint(k):
        k.fill(st.lining if rim else st.navy)
        if rim:                                                             # 露出来的里子：上头压着影子，外沿一道藏青
            k.lay(st.blue_deep, .75 * ramp(k.B, h * .42, h * .10))
            for a in np.arange(3, w, 5.3):
                k.poly([(a, 0), (a + 1.3, 0), (a + .9, h * .62)], st.blue_deep, .45)
            k.lay(st.navy_deep, ramp(k.B, h * .72, h * .73))
            k.lay(st.navy, ramp(k.B, h * .75, h * .76))
        else:
            k.lay(st.navy_light, bell(k.B, h * .40, 2.2) * .5)
            k.lay(st.navy_dark, ramp(k.B, h * .66, h * .92) * .8)
            for a, l, d in ((5, 9, 1), (10.5, 11, -.8), (16, 8, .6), (22, 12, 1.2), (28, 9, -.5), (34, 10, .8)):
                k.poly([(a, h), (a + 1.3, h), (a + .7 + d, h - l)], st.navy_dark, .7)
                k.stroke([(a + 1.6, h - .3), (a + 1.2 + d * .5, h - l * .5), (a + 1.0 + d, h - l * .85)], .2, st.navy_light, .6)
            k.lay(st.blue, ramp(k.B, .75, .45) * .9)                        # 帽口一线亮蓝
            k.twill()
    return paint


def paint_corset(st):
    H = CORSET[1] - CORSET[0]

    def paint(k):
        k.fill(st.navy)
        k.lay(st.navy_light, .55 * bell(k.A, 2.2, 1.6) * bell(k.B, 4.8, 3.2))
        k.lay(st.navy_dark, .55 * ramp(k.A, 13, 19))
        for a in (4.55, 10.6, 17.5, 25.0, 32.0):                            # 撑条和拼缝
            k.line([(a, 0), (a, H)], .10, st.navy_deep)
            k.line([(a + .13, .8), (a + .13, H - .8)], .06, st.navy_light, .8)
            k.stitch([(a + .42, .9), (a + .42, H - .9)], .06, st.navy_light, .55)
        # 腰上横着勒出来的褶：短、尖、两头收
        for a, b, l, w in ((7.4, 4.4, 3.0, .30), (11.0, 6.2, 3.8, .36), (12.4, 8.2, 3.2, .30), (18.0, 5.4, 4.2, .34), (19.2, 7.6, 3.6, .30), (26.0, 4.8, 3.8, .34), (27, 7.2, 3.4, .28)):
            k.stroke([(a, b), (a + l * .5, b - .35), (a + l, b + .15)], w, st.navy_dark, 1, (.15, .7))
        for z in (118.5, 113.7):                                            # 扣子底下的影子
            k.disc((2.95, CORSET[1] - z + .22), (1.05, .95), st.navy_dark, .9)
        k.lay(st.navy_deep, ramp(k.B, .95, .85) * .5 + ramp(k.B, H - .95, H - .85) * .5)
        k.twill()
    return paint


def paint_puff(st):
    """泡泡袖：a 绕一圈（45），b 从肩到袖口（11）。"""
    def paint(k):
        k.fill(st.white)
        g = np.random.default_rng(11)
        S, F, D = st.white_soft, st.white_fold, st.white_deep
        L = 10.9
        for i in range(17):
            a = (i + g.uniform(.1, .8)) * 45 / 17
            l, w = g.uniform(3.2, 6.6), g.uniform(.5, 1.0)
            k.poly(smooth([(a - w / 2, L), (a - w * .4 + .2, L - l * .5), (a + g.uniform(-.5, .5), L - l), (a + w * .5, L - l * .45), (a + w / 2, L), (a - w / 2, L)], 30), S if i % 2 else F, .95)
            l = g.uniform(1.6, 3.4)
            k.stroke([(a + .9, L), (a + 1.0, L - l * .5), (a + .8 + g.uniform(-.4, .4), L - l)], .26, D, .8, (0, .9))
            l = g.uniform(1.8, 4.2)
            k.stroke([(a + .4, 0), (a + .5, l * .5), (a + .4 + g.uniform(-.5, .5), l)], .42, F, .95, (0, .9))
        k.poly(smooth([(0, 5.6), (6, 7.2), (14, 6.6), (18, 7.4), (24, 6.8), (24, 8.0), (16, 8.6), (6, 8.4), (0, 7.0)], 60), S, .6)
        k.lay(D, ramp(k.B, L - .5, L) * .7)
    return paint


def paint_band(st):
    def paint(k):
        k.fill(st.white)
        k.lay(st.white_soft, ramp(k.B, .55, .62))
        for q in (.18, .82):
            k.stitch([(0, q), (1, q)], .03, st.white_deep, .9, .04, .025)
    return paint


def paint_collar(st):
    def paint(k):
        k.fill(st.white)
        k.lay(st.white_soft, ramp(k.B, 1.35, 1.05))
        k.lay(st.white_fold, ramp(k.B, .95, .45) * .8)
        k.stitch([(.42, 1.2), (.42, 2.62), (12, 2.62)], .055, st.white_deep, .8)
    return paint


def paint_glove(st):
    """手套：a 沿手（腕到指尖）、b 从食指侧到小指侧。手背三道明线。"""
    def paint(k):
        k.fill(st.white)
        for b0, b1, l in ((3.7, 3.4, 6.4), (4.6, 4.7, 6.8), (5.6, 6.0, 6.4)):
            k.stroke([(8.4 - .2, b0), (8.4 + l * .5, (b0 + b1) / 2 - .05), (8.4 + l, b1)], .13, st.white_deep, .9, (.2, .3))
            k.stroke([(8.4 - .1, b0 + .14), (8.4 + l * .5, (b0 + b1) / 2 + .09), (8.4 + l * .95, b1 + .14)], .16, st.white_fold, .9, (.2, .5))
        for a, b, l in ((6.4, 3.2, 1.6), (6.9, 4.4, 1.3), (6.3, 5.6, 1.5), (7.4, 6.4, 1.2), (12.5, .9, 1.0)):
            k.stroke([(a, b), (a + l * .2, b + .5), (a, b + 1.0)], .18, st.white_fold, .9)
        k.lay(st.white_soft, ramp(k.A, 6.4, 5.2) * .8)
    return paint


def paint_strap(st):
    def paint(k):
        k.fill(st.navy)
        for q in (.22, .78):
            k.lay(st.gold, ramp(np.abs(k.B - q), .075, .055))
        k.lay(st.navy_light, ramp(np.abs(k.B - .42), .10, .05) * .8)
        k.lay(st.navy_dark, ramp(k.B, .60, .66) * ramp(k.B, .71, .69))
    return paint


def paint_edge(st):
    def paint(k):
        k.fill(st.navy_dark)
        k.lay(st.navy_light, ramp(np.abs(k.B - .34), .10, .05))
        k.stitch([(0, .68), (k.w, .68)], .035, st.navy_light, .6, .05, .03)
    return paint


def paint_scallop(st):
    """头箍的荷叶边：褶峰上白边一直到头，褶谷里露出藏青的衬边。"""
    base = paint_frill(st, 16, 4, seed=7)

    def paint(k):
        base(k)
        top = .64 + .12 * np.abs(np.cos(np.pi * (k.A - .25))) ** .7                       # 白边到哪
        k.lay(st.navy_dark, ramp(k.B, top, top + .02))
        k.lay(st.navy_light, ramp(np.abs(k.B - .945), .022, .010) * .8)
        k.lay(st.white_ink, ramp(np.abs(k.B - top - .01), .022, .010))
    return paint


def paint_ribbon(st):
    def paint(k):
        k.fill(st.cyan)
        k.lay(st.cyan_deep, ramp(k.B, .62, .68))
        k.lay("#A9E6FF", ramp(np.abs(k.B - .30), .10, .06) * (np.sin(k.A * 34) > -.2))
    return paint


def paint_gem(st):
    def paint(k):
        x, y = k.A - .5, k.B - .5
        r = np.hypot(x, y)
        k.fill(st.gem)
        k.lay("#1583C4", ramp(y - x * .35, .02, .10))
        k.lay("#7DE9F7", ramp(np.hypot(x - .07, y - .22), .20, .17) * .85)
        k.lay("#0F5FA6", ramp(r, .43, .46))
        k.poly(smooth([(.20, .42), (.24, .26), (.42, .16), (.60, .17), (.44, .28), (.32, .42), (.20, .42)], 40), "#F2FFFF")
        k.disc((.70, .30), .045, "#F2FFFF")
    return paint


def paint_gold(st, soft=False):
    def paint(k):
        k.fill(st.gold)
        k.lay(st.gold_light, ramp(k.B, .30, .24) * ramp(k.B, .06, .12))
        k.lay(st.gold_deep, ramp(k.B, .72, .80) + ramp(k.B, .07, .03))
        if soft:
            k.fill(st.gold)
            k.lay(st.gold_light, ramp(k.B + k.A * .4, .52, .46))
            k.lay(st.gold_deep, ramp(k.B + k.A * .3, .88, .94))
    return paint


def paint_button(st):
    def paint(k):
        x, y = k.A - .5, k.B - .5
        r = np.hypot(x, y)
        k.fill(st.gold)
        k.lay(st.gold_deep, ramp(np.abs(r - .33), .035, .02))
        k.lay(st.gold_light, ramp(np.abs(r - .41), .05, .03) * ramp(x + y, .05, -.05))
        k.lay(st.gold_deep, ramp(r, .455, .475))
        k.lay(st.gold_light, ramp(np.hypot(x + .08, y + .09), .13, .10))
        k.lay(st.gold_deep, ramp(np.hypot(x, y), .30, .28) * ramp(x + y, .16, .20) * .7)
    return paint


def paint_pearl(st):
    def paint(k):
        k.fill("#EDF1FA")
        k.lay("#A9B4D4", ramp(k.A * .4 + k.B, .84, .90))
        k.lay("#FFFFFF", ramp(np.hypot(k.A - .38, k.B - .34), .17, .13))
    return paint


def cells(navy, white, metal, st):
    n = (st.navy, st.navy_light, st.navy_dark, st.navy_deep)
    w = (st.white, "#FFFFFF", st.white_fold, st.white_deep)
    c = (st.cyan, "#A9E6FF", st.cyan_deep, st.blue_deep)
    navy.cell("cape", CW, CH, 27, paint_cape(st))
    navy.cell("hood_a", 40, 17, 14, paint_hood(st, 40, 17, False))
    navy.cell("hood_b", 40, 6, 16, paint_hood(st, 40, 6, True))
    navy.cell("corset", 30 * 1.24, CORSET[1] - CORSET[0], 27, paint_corset(st))
    navy.cell("strap", 1, 1, 60, paint_strap(st))
    navy.cell("edge", 2, 1, 60, paint_edge(st))
    navy.cell("gold", 1, 1, 30, paint_gold(st), 60)
    navy.cell("neckloop", 6.4 * 2.3, 5.4, 26, paint_loop(st, *n, 6.4, 2.7, True))
    navy.cell("ribbon", 1, 1, 160, paint_ribbon(st), 40)
    navy.cell("ribloop", 2.1 * 2.3, 2.1, 30, paint_loop(st, *c, 2.1, 1.05))
    navy.cell("ribtail", 1, 1, 50, paint_tail(st, *c), 90)
    navy.cell("ribknot", 1, 1, 70, paint_knot(st, *c), 40)
    white.cell("puff", 45, 10.9, 19, paint_puff(st))
    white.cell("plain", 1, 1, 60, paint_band(st))
    white.cell("collar", 12, 3, 40, paint_collar(st))
    white.cell("band", 3, 1, 60, paint_band(st))
    white.cell("hfrill", 8, 1, 78, paint_scallop(st), 150)
    white.cell("glove", 23.5, 12.6, 30, paint_glove(st))
    white.cell("headloop", 4.9 * 2.3, 5.0, 26, paint_loop(st, *w, 4.9, 2.5))
    white.cell("headtail", 1, 1, 100, paint_tail(st, *w), 330)
    white.cell("headknot", 1, 1, 120, paint_knot(st, *w), 60)
    metal.cell("gold", 1, 1, 40, paint_gold(st), 100)
    metal.cell("gold2", 1, 1, 100, paint_gold(st, True))
    metal.cell("gem", 1, 1, 150, paint_gem(st))
    metal.cell("button", 1, 1, 130, paint_button(st))
    metal.cell("pearl", 1, 1, 60, paint_pearl(st))


def arms(b, st):
    """露着的小臂，两头塞在袖口和手套里。"""
    xs = np.array([19.0, 21, 23.5, 26, 28.2, 30, 31.8, 33.6, 35.6, 38, 40.5, 43, 45.5, 48.0])
    th = np.linspace(0, 2 * np.pi, 21)
    G = np.stack([b.arm_at(th, np.full(21, x * .01)) for x in xs]) * 100
    W = arm_w(np.repeat(xs, 21))
    W = W * (1 - W[:, [AT["LeftHand"]]])
    v, f = G.reshape(-1, 3), grid_faces(len(xs), 21)
    uv = np.stack([np.tile(np.linspace(0, 1, 21), len(xs)), 1 - np.repeat((xs - 19) / 29, 21)], -1) * .98 + .01
    V, F = mesh.join([(v, f), (v * [-1, 1, 1], [q[::-1] for q in f])])
    W = np.concatenate([W, W[:, SWAP]])
    return PT.Part("battle_arm", V * .01, F, "battle_deepseek_skin", np.concatenate([uv, uv]), .0008, st.skin_ink, bones={k: W[:, i] for i, k in enumerate(BONES) if W[:, i].max() > 0})


def build(P, b, st, ch):
    bl = Blouse(st)
    # 左右对称的先做左边
    pc = [P[k] for k in ("sleeve", "lace", "trim", "metal", "corset", "cape", "hood", "cape_metal")]
    marks = [p.mark() for p in pc]
    at = sleeves(P["sleeve"], P["lace"], bl, st)
    chest(P["trim"], P["lace"], P["metal"], bl, st)
    corset(P["corset"], P["trim"], P["metal"], b, st)
    collar(P["lace"], st)
    cape(P["cape"], P["cape"], P["cape_metal"], st)
    hood(P["hood"], st)
    extra = gloves(P["glove"], P["lace"], P["trim"], P["metal"], st)
    t = np.array(.9)
    o, q = at(t, 24.4, 4.95), at(t, 24.4, 6)
    ribbon_bow(P["trim"], P["metal"], o, unit(q - o), [0, 1., .0], arm_w(24.4)[0], 1.15)
    for k in ("cape", "hood", "cape_metal"):
        P[k].unpose(stand())
    for p, m in zip(pc, marks):
        p.mirror(m)
    for k, v in neck_bow(P["trim"], P["metal"], bl, st).items():
        ch[k]["points"] = v
    if not (st.hair_bow and st.headwear is not None):
        ch.pop("bow_head_l", None), ch.pop("bow_head_r", None)
    headband(P["head"], st, ch)
    return bl.cut() + [arms(b, st)] + extra


def mats(texdir, st):
    s, _ = _shirt(st)
    m = shirt.mats(texdir, st=s)["shirt"]
    f = os.path.join(texdir, "battle_deepseek_shirt.png")
    im = np.asarray(Image.open(m.image).convert("RGB"), float) / 255
    k = len(im) / 2048
    q = im[int(1966 * k):, int(1958 * k):]                                              # 衬衫扣子那一格：原画里是藏青的
    q[:] = rgb(st.navy_dark) * (.55 + .75 * q.mean(-1, keepdims=True) ** 2)
    Image.fromarray((np.clip(im, 0, 1) * 255).astype(np.uint8)).save(f)
    os.remove(m.image)
    t = hands.Tone()
    im = np.ones((256, 64, 3))
    y = np.linspace(0, 1, 256)[:, None, None]
    warm = np.array([1.0, .90, .89])
    im = im * (1 - .32 * bell(y, .44, .06) * (1 - warm)) * (1 - 1.0 * ramp(y, .235, .215) * (1 - warm * [.95, .92, .94]))      # 胳膊肘的血色、袖口的影子
    g = os.path.join(texdir, "battle_deepseek_skin.png")
    Image.fromarray((np.clip(im, 0, 1) * 255).astype(np.uint8)).save(g)
    return {"battle_deepseek_shirt": replace(m, image=f, shade=st.white_shade), "battle_deepseek_skin": Mat(st.skin or t.skin, st.skin_shade or t.shade, g, kind="skin")}
