"""战斗服腰以下：系带靴（女款及膝、男款短靴）、男款束脚长裤、大腿环和腿包、百褶裙的荧光边。"""
from dataclasses import dataclass
from functools import lru_cache

import numpy as np
from scipy.interpolate import PchipInterpolator
from scipy.spatial import cKDTree

import battle_player_tools as T
import body as B
import legs
import mesh
import parts as PT
import shoes
import skirt as SK
from battle_player_inner import _hard
from battle_player_tools import Mesh, Ride, Suit, arc, slash, step, unit
from parts import Mat, Part

BODY = B.Body()

# 鞋面的一圈圈：前 (y, z)、后 (y, z)、半宽、方圆。筒口 -> 脚踝 -> 绕过脚背 -> 鞋尖（厘米）
LAST = np.array([
    [-4.7, 38.8, 7.5, 38.8, 5.45, 2.1], [-4.4, 35.5, 7.5, 35.5, 5.25, 2.1], [-3.5, 31.0, 7.2, 31.0, 4.65, 2.1], [-2.7, 26.5, 6.8, 26.5, 4.10, 2.1],
    [-2.3, 22.0, 6.5, 22.0, 3.80, 2.1], [-2.5, 18.0, 6.6, 17.4, 3.85, 2.15], [-3.4, 14.8, 7.0, 13.0, 4.05, 2.2], [-4.8, 12.6, 7.4, 9.2, 4.30, 2.3],
    [-6.3, 11.0, 7.5, 5.8, 4.55, 2.4], [-7.8, 9.9, 6.6, 3.3, 4.70, 2.5], [-9.3, 9.2, 2.2, 3.2, 4.80, 2.5], [-10.8, 8.9, -2.6, 3.2, 5.00, 2.5],
    [-12.3, 8.6, -6.6, 3.2, 5.15, 2.5], [-13.8, 8.0, -10.2, 3.2, 5.05, 2.45], [-15.1, 6.9, -13.0, 3.2, 4.50, 2.35], [-16.0, 5.5, -14.9, 3.2, 3.35, 2.2], [-16.35, 4.3, -15.9, 3.2, 1.7, 2.1]])
# 大底轮廓：y、内侧半宽、外侧半宽
SOLE = np.array([[-17.0, 1.0, 1.0], [-16.6, 2.6, 2.6], [-15.6, 4.2, 4.2], [-14.0, 5.2, 5.4], [-12.0, 5.6, 5.9], [-9.6, 5.5, 5.9], [-6.8, 5.0, 5.5], [-3.8, 4.7, 5.0], [-1.6, 4.6, 4.8], [-1.0, 4.6, 4.8],
                 [2.2, 4.6, 4.7], [2.9, 4.6, 4.7], [4.8, 4.7, 4.7], [6.8, 4.3, 4.3], [8.1, 3.1, 3.1], [8.7, 1.2, 1.2]])


@dataclass(frozen=True)
class Style:
    male: bool = False
    top: float = 38.8                   # 靴口多高（厘米）
    laces: int = 9
    band: float = 74.4                  # 大腿环的高度，0 不要
    boot: str = "#232228"
    boot_light: str = "#5C5B68"
    boot_deep: str = "#111015"
    boot_shade: str = "#B4AEC4"
    pants: str = "#2F2E35"
    pants_light: str = "#4A4953"
    pants_deep: str = "#19181E"
    shade: str = "#C6C1D0"
    ink: str = "#121117"


FEMALE, MALE = Style(), Style(male=True, top=29.4, laces=6, band=0.)
X0 = 8.9                                                       # 脚在哪条线上


# ---- 靴子 ----------------------------------------------------------------------------------------------
class Boot:
    """鞋面。at(u, ph)：u 是第几圈，ph 0 正前（鞋面中线）、90 外侧、180 后面和底下（度）。"""

    def __init__(self, st):
        self.st = st
        # 靴筒要包得住小腿：前后、两侧都比腿大出一圈
        tab, L, a = LAST.copy(), legs.Leg(BODY, legs.Style()), np.linspace(0, 2 * np.pi, 73)
        room = .85 if st.male else .60
        for q in tab[:6]:
            p = L.at(a, np.full(73, (q[1] + q[3]) * .005)) * 100
            q[0], q[2] = min(q[0], p[:, 1].min() - room), max(q[2], p[:, 1].max() + room)
            q[4] = max(q[4], np.abs(p[:, 0] - X0).max() + room)
        self.f = PchipInterpolator(np.arange(len(tab)), tab)
        u = np.linspace(0, len(LAST) - 1, 4000)
        self.u0 = float(u[np.argmin(np.abs(self.f(u)[:, 1] - st.top) + (u > 6) * 99)])
        self._zu = (self.f(u)[:, 1][::-1], u[::-1])

    def at(self, u, ph, off=0.):
        u, ph = np.broadcast_arrays(np.asarray(u, float), np.radians(np.asarray(ph, float)))
        q = self.f(u)
        fy, fz, by, bz, w, n = np.moveaxis(q, -1, 0)
        flare = .45 * step(u, self.u0 + 1.2, self.u0) if self.st.male else 0
        c, s = np.cos(ph), np.sin(ph)
        C, S = np.sign(c) * np.abs(c) ** (2 / n), np.sign(s) * np.abs(s) ** (2 / n)
        z = (fz + bz) / 2 + (fz - bz) / 2 * C
        foot = step(u, 8, 11)
        # 脚踝上下堆着几道软褶
        sag = .26 * np.sin(z * 1.75 + 1.3 * np.sin(ph)) * step(z, 10.5, 13.5) * step(z, 30, 24) * (.35 + .65 * np.abs(S))
        w = (w + flare + sag + off) * (1 + .10 * foot * -C)
        e = (fy - by) / 2 * (1 + (flare + sag * .7 + off) / 5.5)
        y = (fy + by) / 2 + e * C
        return np.stack([X0 + .35 * step(u, 9, 15) + w * S, y, z], -1)

    def front(self, z):
        """鞋面中线高 z 处是第几圈。"""
        return np.interp(z, self._zu[0][::1], self._zu[1][::1])


def boot_w(P):
    """靴筒跟小腿，脚背跟脚，鞋头跟脚趾。"""
    v = (P - [X0, 0, 0])
    toe = shoes.weights(v)
    leg = step(P[:, 2] + .35 * (P[:, 1] - 2.4), 8.0, 16.5)
    t = toe["ToeBase"] / np.maximum(toe["ToeBase"] + toe["Foot"], 1e-9)
    return T.few({"LeftLeg": leg, "LeftFoot": (1 - leg) * (1 - t), "LeftToeBase": (1 - leg) * t})


def boots(st, suit, metal):
    K = Boot(st)
    M = 28
    ph = 180 - np.arange(M + 1) * 360 / M                      # 后中起，先外侧（+90）
    us = np.concatenate([np.linspace(K.u0, 9, 19 if not st.male else 16)[:-1], np.linspace(9, len(LAST) - 1, 10)])
    G = np.array([K.at(u, ph) for u in us])
    a, b = T.lengths(G, M // 2)
    m = T.sheet(G, dict(a=a, b=-b, ph=ph[None], u=us[:, None]))
    PTn = PT.normals(m.P, m.F)
    m.N = PTn if (PTn * (m.P - G.mean(1).repeat(M + 1, 0))).sum() > 0 else -PTn
    if not T.outward(m):
        T.flipped(m)
    # 鞋尖收口
    tip = np.arange(len(us) * (M + 1) - M - 1, len(us) * (M + 1) - 1)
    cap = m.pick(tip)
    c = Mesh([cap.P.mean(0) + [0, -.12, 0]], [[0, -1, 0]], [], {k: [x.mean()] for k, x in cap.a.items()})
    m = T.join([m, c])
    m.F += [[int(tip[i]), int(tip[(i + 1) % M]), len(m.P) - 1] for i in range(M)]
    for i in range(len(m.F) - M, len(m.F)):
        q = m.F[i]
        if np.cross(m.P[q[1]] - m.P[q[0]], m.P[q[2]] - m.P[q[0]])[1] > 0:
            m.F[i] = q[::-1]
    # 底下那面压在大底里，不要
    m = m.take([not (m.P[q, 2].max() < 3.6 and m.N[q, 2].mean() < -.5) for q in m.F])
    m.w = boot_w(m.P)
    suit.add(m, "upper", brush=paint_boot, st=st)
    ride = Ride(m)
    # 筒口：翻边和里面一截
    rows = [K.at(K.u0, ph), K.at(K.u0, ph, .02) + [0, 0, .22], K.at(K.u0, ph, -.30) + [0, 0, .20], K.at(K.u0, ph, -.45) - [0, 0, 3.4]]
    R = np.array(rows)
    o = unit((R[0] - R[0].mean(0)) * [1, 1, 0])
    r = T.sheet(R, dict(a=a[0], b=np.array([0, .3, .6, 4.0])[:, None]), N=np.stack([o, o * .5 + [0, 0, 1], -o * .5 + [0, 0, 1], -o]))
    r.w = boot_w(r.P)
    suit.add(r if T.outward(r) else T.flipped(r), "mouth", brush=paint_mouth, k=.5)
    # 鞋头盖、后跟包
    y = m.P[:, 1]
    cap = m.cut(-(m.P[:, 1] + 10.4 + .035 * (m.P[:, 0] - X0) ** 2 * -1))
    cap = cap.cut(cap.P[:, 2], 3.0)
    cap.a["d"] = -(cap.P[:, 1] + 10.4 - .035 * (cap.P[:, 0] - X0) ** 2)
    suit.add(cap.raised(.14), "cap", brush=paint_toe, k=1.3)
    # 系带的两条贴边
    w0 = lambda z: np.interp(z, [9, 13, 22, 38], [1.15, 1.25, 1.3, 1.55])
    lo, hi = 11.2, st.top - 5.4
    x = np.abs(m.P[:, 0] - X0)
    front = np.cos(np.radians(m.a["ph"])) > .2
    f = np.where(front, np.minimum(np.minimum(x - w0(m.P[:, 2]), w0(m.P[:, 2]) + 1.5 - x), np.minimum(m.P[:, 2] - lo + 1.0, hi + .8 - m.P[:, 2])), -9)
    stay = m.cut(f)
    stay.a["d"] = np.minimum(np.abs(stay.P[:, 0] - X0) - w0(stay.P[:, 2]), w0(stay.P[:, 2]) + 1.5 - np.abs(stay.P[:, 0] - X0))
    suit.add(stay.raised(.16), "stay", brush=paint_stay)
    zs = np.linspace(lo + .6, hi, st.laces)

    def on(z, x):
        u = K.front(z)
        w = K.at(u, 90.)[0] - K.at(u, 0.)[0]
        return K.at(u, np.degrees(np.arcsin(np.clip(x / w, -1, 1))))
    eye = lambda z, s: (w0(z) + .62) * s
    lace = dict(a0=0.)
    for i in range(len(zs)):
        if i + 1 < len(zs):
            for s, up in ((1, .22), (-1, .36)):
                p = [on(zs[i] + (zs[i + 1] - zs[i]) * t, eye(zs[i], s) * (1 - t) + eye(zs[i + 1], -s) * t) for t in np.linspace(0, 1, 5)]
                suit.add(T.ribbon(ride, p, .46, up, .16), "lace", brush=paint_lace, k=.8, ink=.5)
        for s in (1, -1):
            h = ride.near(on(zs[i], eye(zs[i], s)))
            e = T.stud(h[0] + h[1] * .12, h[1], .27, h[2], 6, .2)
            e.a["a"] = e.a["b"] = np.zeros(len(e.P))
            suit.add(e, "eye", brush=paint_eye, ink=.4)
    # 打好的结垂在外侧：两个圈、两个带头
    z = hi + .2
    top = ride.near(on(z, eye(z, 1)))
    base, n = top[0] + top[1] * .45, top[1]
    out = unit(np.array([1., -.35, 0]))
    down = np.array([0, 0, -1.])
    for path, wd in ((((0, 0), (1.0, 1.2), (1.9, 3.6), (1.8, 6.0), (1.0, 7.2), (.35, 6.0), (.15, 3.2), (0, .4)), .34), (((0, 0), (.4, 2.0), (.2, 4.6), (.7, 8.4)), .32), (((0, 0), (-.9, .8), (-1.7, 2.6), (-1.6, 4.6), (-.9, 5.2), (-.3, 3.4), (0, .3)), .34)):
        q = np.array([base + out * a_ * .55 + n * (.15 + .35 * np.sin(min(d / 5, 1) * np.pi / 2)) + down * d for a_, d in path])
        q = mesh.catmull(q, 11)
        suit.add(wire(q, wd, n, top[2]), "lace", brush=paint_lace, k=.8, ink=.5)
    # 筒口的扣带
    s = m.cut(1.45 - np.abs(m.P[:, 2] - (st.top - 3.1)))
    s.a["across"], s.a["half"] = s.P[:, 2] - (st.top - 3.1), np.full(len(s.P), 1.45)
    suit.add(s.raised(.36), "cuff", brush=paint_belt)
    u = K.front(st.top - 3.1)
    h = ride.near(K.at(u, 74))
    metal.append((0, T.buckle(h[0] + h[1] * .46, K.at(u, 90) - K.at(u, 58), h[1], 3.6, 2.8, h[2], .36)))
    sole(st, suit)


def wire(P, w, n, w8):
    """空中的一截鞋带：菱形截面。"""
    t = unit(np.gradient(P, axis=0))
    s = unit(np.cross(t, n))
    m_ = np.cross(s, t)
    ang = np.radians([0, 90, 180, 270, 360])
    G = np.stack([P + s * w / 2 * np.cos(a) + m_ * w * .36 * np.sin(a) for a in ang], 1)
    N = np.stack([s * np.cos(a) + m_ * np.sin(a) for a in ang], 1)
    L = arc(P)
    m = T.sheet(G, dict(a=L[:, None], b=np.linspace(-.3, .3, 5)[None], across=np.linspace(-.3, .3, 5)[None]), N=N)
    m.w = {k: np.full(len(m.P), v) for k, v in w8.items()}
    return m if T.outward(m) else T.flipped(m)


def sole(st, suit):
    """厚底：前掌和后跟着地，中间抬空。"""
    n = len(SOLE)
    y = SOLE[:, 0]
    L = np.stack([X0 + .3 - SOLE[:, 1], y], -1)
    R = np.stack([X0 + .3 + SOLE[:, 2], y], -1)
    ring = np.concatenate([L, R[::-1]])                         # 鞋尖 -> 内侧 -> 后跟 -> 外侧
    t = np.roll(ring, -1, 0) - np.roll(ring, 1, 0)
    o = unit(np.stack([t[:, 1], -t[:, 0]], -1))
    o *= np.sign((o * (ring - ring.mean(0))).sum(1).sum())
    arch = np.where((ring[:, 1] > -1.3) & (ring[:, 1] < 2.6), 1.9, 0.)
    rows, N = [], []
    for z, ins, k in ((3.55, 1.6, 1.2), (3.70, .30, .9), (3.45, .02, .2), (2.1, .0, 0), (.45, -.02, 0), (0, .35, -.7)):
        q = ring - o * ins
        rows.append(np.column_stack([q, np.maximum(z, arch + (0 if z < 1 else .0)) if z < 2 else np.full(len(q), z)]))
        N.append(np.column_stack([o, np.full(len(q), k)]))
    G, N = np.array(rows), unit(np.array(N))
    G[4][:, 2] = np.where(arch > 0, 1.92, G[4][:, 2])
    G, N = np.concatenate([G, G[:, :1]], 1), np.concatenate([N, N[:, :1]], 1)
    a = arc(np.column_stack([ring, 0 * ring[:, 0]]))
    a = np.append(a, a[-1] + np.linalg.norm(ring[0] - ring[-1]))
    zz = np.array([4.4, 3.75, 3.45, 2.1, .45, 0])[:, None]
    m = T.sheet(G, dict(a=a[None], b=zz), N=N)
    if not T.outward(m):
        T.flipped(m)
    m.w = boot_w(m.P)
    suit.add(m, "sole", brush=paint_sole)
    q = G[-1][:-1]
    F = [[i, i + 1, 2 * n - 2 - i, 2 * n - 1 - i] for i in range(n - 1)]
    b = Mesh(q, np.tile([0, 0, -1.], (len(q), 1)), F, dict(a=q[:, 1], b=q[:, 0]))
    b.w = boot_w(b.P)
    suit.add(b if T.outward(b) else T.flipped(b), "tread", brush=paint_tread, k=.5)


# ---- 长裤 ----------------------------------------------------------------------------------------------
EASE = np.array([[104, .55], [98, .75], [90, .85], [84, .95], [77, 1.0], [66, 1.15], [56, 1.05], [50, 1.0], [43, 1.05], [38, 1.3], [34.5, 1.75], [32.0, 1.55], [30.4, .75], [28.5, .35], [25, .25]])


def trousers(st, suit):
    n, k = 20, 6
    L = legs.Leg(BODY, legs.Style())
    ease = PchipInterpolator(EASE[::-1, 0], EASE[::-1, 1])
    th = np.linspace(0, np.pi, n + 1)
    zh = np.array([104.5, 101, 97.5, 94, 90.5, 87.5, 85.0])
    rows = [BODY.torso_at(th, np.full(n + 1, z * .01), ease(z) * .01) * 100 for z in zh]
    f, b = rows[-1][0], rows[-1][-1]
    seam = np.array([[b[1], b[2]], [10.4, 82.2], [7.6, 80.0], [3.5, 78.9], [-.6, 78.8], [-4.4, 79.6], [-7.0, 81.8], [f[1], f[2]]])
    c = mesh.catmull(seam, k + 2)[1:-1]
    top = np.concatenate([rows[-1], np.column_stack([np.zeros(k), c])])
    w = np.radians(38)
    a = np.concatenate([np.linspace(-w, np.pi + w, n + 1), np.linspace(np.pi + w, 2 * np.pi - w, k + 2)[1:-1]])

    def leg(z):
        r = ease(z)
        # 膝盖后面、裤脚上面几道堆褶，绕着腿斜着走
        r = r + .22 * np.sin(z * .95 + 1.6 * np.sin(a) + .6) * step(z, 62, 54) * step(z, 40, 46) + .34 * np.sin(z * 1.35 + 1.2 * np.sin(a + .8)) * step(z, 44, 38) * step(z, 30, 32.5)
        return L.at(a, np.full(len(a), z * .01), r * .01) * 100
    end = leg(75.0)
    ring = [top, top * .66 + end * .34, top * .32 + end * .68, end]
    for _ in range(3):
        for i in (1, 2):
            q = (ring[i - 1] + ring[i + 1] + np.roll(ring[i], 1, 0) + np.roll(ring[i], -1, 0)) / 4
            ring[i] = ring[i] * .5 + q * .5
    zl = [71, 67, 63, 60, 57.4, 55.2, 53.2, 51.4, 49.6, 47.8, 46, 44.2, 42.4, 40.8, 39.4, 38.2, 37, 35.8, 34.6, 33.4, 32.2, 31, 29.6, 27.8, 25.5]
    ring += [leg(z) for z in zl]
    H = np.array(rows)
    H[..., 0] = np.maximum(H[..., 0], 0)
    H[:, 0, 0] = H[:, -1, 0] = 0
    Rn = np.array(ring)
    Rn[..., 0] = np.maximum(Rn[..., 0], 0)
    Rn[0, :n + 1] = H[-1]
    # 裤腿从内侧剪开
    s = n + 1 + k // 2
    order = np.concatenate([np.arange(s, n + 1 + k), np.arange(0, s + 1)])
    leg_ = Rn[:, order]
    fold = np.where(order <= n, order / n, 1 + (order - n) / (k + 1)) - (np.arange(len(order)) < k - k // 2) * 2.
    ha, hb = T.lengths(H, 0)
    la, lb = T.lengths(leg_, len(order) // 2)
    A = T.sheet(H, dict(a=ha, b=-hb, t=np.linspace(0, 1, n + 1)[None]))
    C = T.sheet(leg_, dict(a=la, b=-lb, t=fold[None]))
    both = T.join([A, C])
    P2 = np.concatenate([both.P, both.P * [-1, 1, 1]])
    N = PT.normals(P2 * .01, both.F + [[i + len(both.P) for i in q[::-1]] for q in both.F])[:len(both.P)]
    if (N * (both.P - [8, 1, 0]) * [1, 1, 0])[len(A.P):].sum() < 0:
        N = -N
    for m, o in ((A, 0), (C, len(A.P))):
        m.N = N[o:o + len(m.P)]
        if not T.outward(m):
            T.flipped(m)
        q = m.P * .01
        hw, lw = legs.hip_weights(q), legs.leg_weights(q, "Left")
        low = {b_: x for b_, x in lw.items() if b_ in ("LeftLeg", "LeftFoot", "LeftToeBase")}
        up = 1 - sum(low.values())
        m.w = T.few({"Hips": hw["Hips"] * up, "LeftUpLeg": hw["LeftUpLeg"] * up, "RightUpLeg": hw["RightUpLeg"] * up, **low})
    # 弯膝盖时裤腿和里面的腿同一套权重
    suit.add(A, "hips", brush=paint_pants, hips=True)
    suit.add(C, "leg", brush=paint_pants)
    return Ride(T.join([A, C]))


# ---- 大腿环、腿包 ------------------------------------------------------------------------------------------
def hoop(at, z, width, w8, tilt=0., thick=.30, n=30):
    """绕大腿一圈的皮带。at(角度, 高, 往外多少)。"""
    a = np.linspace(-np.pi, np.pi, n + 1)
    prof = ((-1, -.02), (-1, thick * .7), (-.84, thick), (.84, thick), (1, thick * .7), (1, -.02))
    G = np.array([at(a, z + s * width / 2 + tilt * np.sin(a), h) for s, h in prof])
    out = unit((at(a, np.full(n + 1, z), 1.) - at(a, np.full(n + 1, z), 0.)))
    N = np.array([unit(out * o + np.array([0, 0, u])) for o, u in ((.6, -.8), (.7, -.6), (1, -.12), (1, .12), (.7, .6), (.6, .8))])
    L = arc(G[2])
    m = T.sheet(G, dict(a=L[None], b=np.array([-1.3, -1, -.84, .84, 1, 1.3])[:, None] * width / 2, across=np.array([-1.2, -1, -.84, .84, 1, 1.2])[:, None] * width / 2, half=np.full((6, 1), width / 2)), N=N)
    m.w = w8(m.P)
    return m if T.outward(m) else T.flipped(m)


def bands(st, suit, metal, pants=None):
    L = legs.Leg(BODY, legs.Style())
    lw = lambda P: T.few({k: x for k, x in legs.leg_weights(P * .01, "Left").items()})
    if not st.male:
        at = lambda a, z, o: L.at(a, np.asarray(z) * .01, (np.asarray(o) + .02) * .01) * 100
        m = hoop(at, st.band, 2.5, lw)
        suit.add(m, "band", sides=(1,), brush=paint_belt)
        c, d = at(np.array([.62, .82]), st.band, .35), at(np.array([.72]), st.band, 1.)[0] - at(np.array([.72]), st.band, 0.)[0]
        metal.append((1, T.buckle(c.mean(0) + unit(d) * .05, c[1] - c[0], unit(d), 3.6, 3.2, {"LeftUpLeg": 1.}, .40)))
        return
    e = PchipInterpolator(EASE[::-1, 0], EASE[::-1, 1])
    at = lambda a, z, o: L.at(a, np.asarray(z) * .01, (np.asarray(o) + e(np.asarray(z, float)) + .02) * .01) * 100
    for z, tilt, wd, sides in ((77.2, .25, 2.4, (1,)), (71.0, .15, 1.7, (1,)), (63.0, .9, 1.7, (-1,))):
        suit.add(hoop(at, z, wd, lw, tilt), f"band{wd}", sides=sides, brush=paint_belt)
    c, d = at(np.array([.08, .28]), 77.3, .35), at(np.array([.18]), 77.3, 1.)[0] - at(np.array([.18]), 77.3, 0.)[0]
    metal.append((1, T.buckle(c.mean(0) + unit(d) * .06, c[1] - c[0], unit(d), 3.4, 3.0, {"LeftUpLeg": 1.}, .38)))
    # 腿包：外侧偏前，带盖和夹扣
    a0 = .74
    c = at(np.array([a0]), 72.6, .1)[0]
    n = unit((at(np.array([a0]), 72.6, 1.)[0] - at(np.array([a0]), 72.6, 0.)[0]) * [1, 1, 0])
    x = unit(np.cross([0, 0, 1.], n))
    for (w, h0, h1, d, name) in ((5.4, -6.0, 5.2, 2.7, "pouch"), (5.7, 1.2, 5.5, 3.0, "flap")):
        r = .7
        q = []
        for sx, sz, a_ in ((1, 1, 0), (-1, 1, 90), (-1, 0, 180), (1, 0, 270)):
            for k_ in (15, 75):
                q.append([sx * (w / 2 - r) + r * np.cos(np.radians(a_ + k_)), (h1 - r if sz else h0 + r) + r * np.sin(np.radians(a_ + k_))])
        q = np.array(q)
        o = unit(q - q.mean(0))
        lv = ((1, -.6, 0), (1, d - .45, .3), (.965, d - .10, 1.2), (.90, d, 3))
        mid = q.mean(0)
        G = np.array([[c + x * p[0] + np.array([0, 0, p[1]]) + n * z for p in mid + (q - mid) * k_] for k_, z, _ in lv])
        N = np.array([[unit(x * p[0] + np.array([0, 0, p[1]]) + n * e_) for p in o] for _, _, e_ in lv])
        G, N = np.concatenate([G, G[:, :1]], 1), np.concatenate([N, N[:, :1]], 1)
        qq = np.concatenate([q, q[:1]])
        k_ = np.array([1.45, 1.10, 1.0, .9])
        m = T.sheet(G, dict(a=np.array([(mid + (qq - mid) * s)[:, 0] for s in k_]), b=np.array([(mid + (qq - mid) * s)[:, 1] for s in k_]), d=np.array([-1, 0, .3, .6])[:, None]), N=N)
        if not T.outward(m):
            T.flipped(m)
        m.F.append(list(range(27, 35)))
        f = m.F[-1]
        if np.cross(m.P[f[1]] - m.P[f[0]], m.P[f[2]] - m.P[f[0]]) @ n < 0:
            m.F[-1] = f[::-1]
        m.w = {"LeftUpLeg": np.ones(len(m.P))}
        suit.add(m, name, sides=(1,), brush=paint_pouch)
    metal.append((1, T.buckle(c + n * 3.05 + np.array([0, 0, 1.0]), np.array([0, 0, 1.]), n, 1.9, 1.9, {"LeftUpLeg": 1.}, .34)))


# ---- 裙子：黑裙配一条荧光边 ----------------------------------------------------------------------------------
SKIRT = SK.Style(hem=.8100, hem_r=(.1800, .1540), lines=((.0110, .0165),), shorts_hem=.7900, lining_top=.955, main="#38373F", light="#474650", dark="#26252C", deep="#121117", edge="#5C5B66",
                 line="#1C6B4B", inside="#1D1C22", shorts="#1D1C22", pull="#4A4952", shade="#C6C1D0")
LEGS = legs.Style(top=.838, sock=.704, hem_shadow=.800)


def skirt_parts(st=SKIRT):
    """[裙子, 安全裤, 荧光边]。安全裤外侧往上提一点，裙摆短了才不露出来。"""
    out = SK.build(BODY, st)
    body, shorts = out[0], out[1]
    v = shorts.v.copy()
    k = np.clip((np.abs(v[:, 0]) - .020) / .045, 0, 1)
    low = np.clip((.830 - v[:, 2]) / .04, 0, 1)
    v[:, 2] += (.036 * k + .006) * low
    shorts.v = v
    C, G = SK.Cone(BODY, st), SK.Folds(st)
    P = SK.body_grid(C, G, st)
    m_, n_ = P[0][0].shape[:2]
    cnt = 2 * m_ * n_
    h = np.tile(np.repeat((1 - np.asarray(SK.ROWS)) * (st.waist[0] - st.hem), n_), 2)
    F = [q for q in body.f if max(q) < cnt]
    w = {k: x[:cnt] for k, x in body.bones.items()}
    for c in body.springs:
        w.update({f"{c['name']}:{i}": x[:cnt] for i, x in c["w"].items()})
    m = Mesh(body.v[:cnt] * 100, body.normals[:cnt], F, dict(h=h * 100), w)
    q = m.cut(m.a["h"], st.lines[0][0] * 100)
    q = q.cut(-q.a["h"], -st.lines[0][1] * 100).raised(.05, wall=False)
    trims = []
    for e, r in zip(("", "_in"), T.apart(body, [q], (1,))):
        for r in r:
            sp = [{**c, "w": {int(k.split(":")[1]): x for k, x in r.w.items() if k.split(":")[0] == c["name"] and ":" in k}} for c in body.springs]
            trims.append(Part("bp_skirt_neon" + e, r.P * .01, r.F, "bp_neon", np.full((len(r.P), 2), .5), 0, bones={k: x for k, x in r.w.items() if ":" not in k},
                              springs=[c for c in sp if c["w"]], normals=r.N))
    return [body, shorts, *trims]


# ---- 组装 ----------------------------------------------------------------------------------------------
@lru_cache(4)
def design(st):
    boot = Suit("bp_boot", 1024, 40, .0010, ink_color=st.ink)
    leg = Suit("bp_leg", 1024 if st.male else 256, 40, ink_color=st.ink)
    m1, m2 = [], []
    boots(st, boot, m1)
    if st.male:
        trousers(st, leg)
    bands(st, leg, m2)
    return boot, leg, m1, m2


def build(st=None):
    st = st or FEMALE
    boot, leg, m1, m2 = design(st)
    out = [boot.parts(), leg.parts()]
    for ms, name in ((m1, "bp_boot_metal"), (m2, "bp_leg_metal")):
        p = _hard(ms, "bp_metal", name, .0005, "#1D1B22").parts()
        p.uv = np.full((len(p.v), 2), .5)
        out.append(p)
    return out + ([] if st.male else skirt_parts())


def mats(tex, st=None):
    st = st or FEMALE
    boot, leg, *_ = design(st)
    out = {"bp_boot": Mat("#FFFFFF", st.boot_shade, boot.paint(tex + "/bp_boot.png", dict(main=st.boot, light=st.boot_light, deep=st.boot_deep, line="#08070A")), kind="leather"),
           "bp_leg": Mat("#FFFFFF", st.shade, leg.paint(tex + "/bp_leg.png", dict(main=st.pants, light=st.pants_light, deep=st.pants_deep, line="#121117")))}
    return out if st.male else {**out, **SK.mats(tex, SKIRT)}


# ---- 贴图 ----------------------------------------------------------------------------------------------
STRAP = dict(main="#2B2A32", light="#5A5964", deep="#17161C", line="#0C0B10")


def shine(I, x, y, c, r, k=1.6, a=0., hard=.12):
    """漆皮上的一块高光，边缘利落。"""
    u = (x - c[0]) * np.cos(a) + (y - c[1]) * np.sin(a)
    v = -(x - c[0]) * np.sin(a) + (y - c[1]) * np.cos(a)
    I.add(k, step(np.hypot(u / r[0], v / r[1]), 1 + hard, 1 - hard))


def paint_boot(I, A, st):
    ph, z, y = A["ph"], A["z"], A["y"]
    s = ph / 180 * 13.0                                          # 绕靴筒大约多少厘米，外侧正
    # 靴筒竖着的两道反光，褶子打断它
    for c, w, k in ((4.9, .42, 1.15), (-5.4, .30, .75), (9.6, .55, .55)):
        wob = c + .45 * np.sin(z * .9 + c)
        I.add(k, step(np.abs(s - wob), w * 1.15, w * .8) * step(z, 9.5, 12) * (.45 + .55 * step(np.sin(z * 1.75 + 1.3), -.5, .2)))
    for z0, c, d in ((12.6, 4.6, 1), (15.4, -5.0, -1), (18.0, 5.4, 1), (20.6, -4.8, -1), (23.4, 5.0, 1), (14.0, 10.2, 1), (17.2, -10.0, -1), (20.0, 10.6, 1)):
        slash(I, s, z, ((c - 3.2 * d, z0 + .9, .05, .1, .1), (c, z0, .18, .8, .85), (c + 3.0 * d, z0 + .8, .05, .2, .2)), 1, line=.5, lit=.6)
    x = A["x"] - X0
    tongue = step(np.abs(x), 1.55, 1.35) * (np.cos(np.radians(ph)) > 0) * step(z, 9.6, 10.4) * step(z, st.top - 3.8, st.top - 4.4)
    I.cover(.75 * tongue)
    I.cover(.6 * step(z, 5.2, 3.4))
    # 后跟包、后缝、踝骨处的拼缝
    d = y - (3.2 + .10 * (z - 6) ** 1.0)
    T.seam(I, np.where((z < 11.5) & (u_foot(A) > .5), d, 9), .8, .28)
    I.draw(np.where((np.abs(ph) > 100) & (z > 10), 180 - np.abs(ph), 99) * .07, .05, .8)
    I.draw(np.where((d > 0) & (y > 0), z - 11.5, 9), .06, .9)
    I.cover(.55 * step(np.abs(z - (st.top - 3.4)), 2.1, 1.5))
    shine(I, y, z, (-7.0, 7.4), (1.6, .45), 1.1, -.35)
    e = -(y + 10.4 - .035 * x ** 2)
    I.cover(.7 * step(np.abs(e), .5, .1))


def u_foot(A):
    return step(A["u"], 4, 6)


def paint_toe(I, A):
    x, y, z = A["x"] - X0, A["y"], A["z"]
    I.draw(A["d"] - .35, .04, .8), I.add(.6, step(A["d"], .22, .05))
    I.cover(.65 * step(z, 5.4, 4.2))
    shine(I, x, y, (1.4, -12.6), (1.5, .62), 2.0, .25), shine(I, x, y, (-1.6, -12.2), (.6, .34), 1.5)
    I.add(.8, step(np.abs(z - 5.9 + .02 * x ** 2), .32, .2) * step(np.abs(x), 4.6, 3.6))


def paint_stay(I, A):
    I.draw(A["d"] - .22, .035, .7), I.add(.45, step(A["d"], .16, .02))
    I.add(.25, I.a * 0 + 1)


def paint_eye(I, A):
    return dict(main="#B4B3B6")


def paint_lace(I, A):
    I.add(.5, np.exp(-((A["across"] - .06) / .08) ** 2)), I.cover(.6 * step(np.abs(A["across"]), .14, .24))
    I.cover(.4 * step(np.abs((I.a % .5) - .25), .06, .02))
    return dict(main="#201F25", light="#4E4D58", deep="#0D0C10", line="#08070A")


def paint_belt(I, A):
    d = A["half"] - np.abs(A["across"])
    I.add(.6, step(d, .18, .03) * (A["across"] > 0)), I.cover(.45 * step(d, .18, .03) * (A["across"] < 0))
    I.draw(d - .30, .035, .7)
    I.add(.42, np.exp(-((A["across"] - .4) / .34) ** 2) * (.55 + .45 * np.cos(I.a * .7)))
    return STRAP


def paint_mouth(I, A):
    I.cover(step(I.b, .5, 1.2))


def paint_sole(I, A):
    b = I.b
    I.draw(b - 3.05, .06, 1.), I.add(.7, step(np.abs(b - 3.42), .22, .08))
    I.add(.40, step(np.abs(b - 2.2), .5, .2) * (.5 + .5 * np.cos(I.a * .55)))
    I.cover(.5 * step(b, 1.3, .9))
    p = np.abs((I.a % 2.1) - 1.05)
    I.cover(.95 * step(p, .22, .14) * step(b, 1.05, .9))
    return dict(main="#26252C", light="#514F5C", deep="#0E0D12", line="#070609")


def paint_tread(I, A):
    I.cover(I.a * 0 + .6)
    I.cover(.8 * step(np.abs((I.a % 2.1) - 1.05), .3, .2))


def paint_pants(I, A, hips=False):
    t, z = A["t"], A["z"]
    X = t * 22.0                                                 # 绕腿：0 前中（裆那边），11 外侧，22 后中
    T.patches(I, I.a, I.b, 41, 12, .10, (8, 18))
    T.seam(I, (t - .5) * 26, .8, .28)
    if hips:
        I.draw(X, .05, .8), I.draw(np.where(X > 0, 22 - X, 9), .05, .8)
        d = (X - 6.6) - (z - 97) * .55                           # 斜插袋
        T.seam(I, np.where((z < 101) & (z > 91), d * .9, 9), .85, .3)
        I.cover(.75 * step(z, 99.5, 101.5))
        for n in (((.3, 88, .05, .2, .2), (3.0, 90.2, .18, .9, .65), (6.0, 92.4, .05, .3, .2)), ((.3, 86, .05, .2, .2), (3.6, 86.6, .18, 1.0, .6), (7.0, 88, .05, .3, .2)),
                  ((21.4, 88, .05, .2, .2), (18.0, 89.4, .2, 1.0, .5), (14.6, 91.8, .05, .3, .2))):
            slash(I, X, z, n, 1, line=.4)
        return
    # 膝盖上下、膝窝、裤脚的褶
    for n in (((1.0, 82, .05, .2, .2), (4.0, 79.4, .2, 1.1, .6), (8.6, 78.6, .05, .3, .1)), ((2.0, 57.5, .05, .2, .1), (5.4, 55.2, .2, 1.1, .65), (9.6, 56.4, .05, .3, .1)), ((1.4, 47.6, .05, .2, .1), (5.6, 46.4, .2, 1.2, .6), (9.8, 48.6, .05, .3, .1)),
              ((13.0, 54.8, .05, .2, .1), (17.6, 52.2, .22, 1.3, .7), (21.6, 53.6, .05, .3, .2)), ((13.6, 48.6, .05, .2, .1), (17.4, 47.0, .2, 1.1, .6), (21.0, 48.2, .05, .3, .2)),
              ((1.6, 70, .05, .2, .1), (2.6, 64, .2, 1.2, .35), (2.4, 58.5, .05, .3, .1)), ((13.4, 74, .05, .2, .1), (14.6, 67, .2, 1.4, .4), (14.0, 59, .05, .3, .1)),
              ((-1, 38.6, .05, .2, .1), (4.8, 36.8, .2, 1.0, .75), (10.4, 38.4, .05, .3, .1)), ((3.4, 34.4, .05, .2, .1), (8.0, 33.2, .2, .9, .75), (13.6, 34.8, .05, .3, .1)), ((11.6, 38.0, .05, .2, .1), (16.6, 36.0, .2, 1.0, .75), (22, 37.6, .05, .3, .1)),
              ((15.0, 34.0, .05, .2, .1), (19.0, 32.8, .2, .9, .7), (23, 34.0, .05, .3, .1))):
        slash(I, X, z, n, 1, line=.45, lit=.4)
    I.add(.32, np.exp(-((X - 5.4) / .22) ** 2) * step(z, 40, 44) * step(z, 84, 78)), I.cover(.30 * step(X, 5.2, 4.6) * step(X, 3.4, 5.1) * step(z, 42, 46))      # 熨出来的裤线
    I.cover(.8 * step(z, 31.4, 29.8))
    for q in (77.2, 71.0):
        I.cover(.0 * z)


def paint_pouch(I, A):
    d = A["d"]
    I.draw(d - .28, .05, .0)
    I.add(.5, step(np.abs(d - .1), .16, .05)), I.cover(.55 * step(d, -.1, -.7))
    I.add(.5, step(np.hypot((I.a + .9) / .5, (I.b - 1.0) / 3.4), 1.1, .9))
    return STRAP
