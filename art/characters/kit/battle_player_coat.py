"""战斗服的长风衣：高立领、宽翻领、荧光滚边、肩章、袖披、臂带、腰带、侧面吊带、开衩的衣摆。

衣身和袖子用开衫的那套布线（肩头、袖窿、权重都现成），换成合身的纸样；腰以下是自己的一圈放射裁片，挂十条飘动链。
男女同一套纸样：收腰、开衩、侧缝开叉和几条带子不同。
"""
from dataclasses import dataclass
from functools import lru_cache
from types import SimpleNamespace

import numpy as np
from scipy.interpolate import CubicSpline, PchipInterpolator
from scipy.spatial import cKDTree

import battle_player_tools as T
from battle_player_tools import Mesh, Ride, Suit, arc, along, curve, join, slash, step, unit
from parts import Mat

# ---- 纸样（站姿，左半边，厘米）-------------------------------------------------------------------------
WAIST = 108.0                           # 衣身和衣摆在这个高度接上，腰带盖着
SECT = np.array([                       # z，后中 y，后背中段、后角、侧面、前角、门襟边的 (x, y)
    [102.0, 9.4, 6.2, 9.0, 10.4, 6.3, 12.6, 1.0, 11.2, -5.8, 8.6, -8.4],
    [108.0, 9.3, 6.0, 8.9, 10.0, 6.3, 12.2, 1.0, 10.9, -5.7, 8.3, -8.6],
    [111.5, 10.0, 6.2, 9.7, 10.7, 7.0, 13.0, 1.2, 11.8, -5.9, 8.1, -9.2],
    [115.0, 10.7, 6.5, 10.5, 11.9, 8.0, 13.5, 1.5, 12.8, -5.8, 7.7, -10.0]])
SEAM = np.array([[8.3, -8.6, 108.0], [8.1, -9.2, 111.5], [7.7, -10.0, 115.0], [7.3, -10.9, 119], [7.0, -10.8, 123], [6.7, -9.4, 127.5], [6.6, -7.2, 131], [7.0, -3.3, 134.5], [7.7, 2.8, 136.7]])
NECK = np.array([[7.7, 2.8, 136.7], [7.3, 5.4, 136.7], [5.9, 7.9, 136.5], [3.4, 9.7, 136.2], [0, 10.2, 136.1]])
SHOULDER = np.array([[7.7, 2.8, 136.7], [10, 2.7, 136.2], [12.4, 2.6, 135.6], [14.4, 2.5, 134.8], [15.9, 2.4, 133.6], [16.8, 2.3, 131.8]])
HOLE_F = np.array([[13.3, -3.6, 116.0], [13.7, -5.0, 118.4], [14.0, -5.7, 121], [14.3, -5.7, 124], [14.9, -4.8, 127], [15.9, -2.3, 130.1], [16.8, 2.3, 131.8]])
HOLE_B = np.array([[13.2, 6.6, 116.0], [13.7, 8.7, 118.5], [14.1, 9.6, 121], [14.4, 9.5, 124], [15.0, 8.7, 127], [16.0, 6.3, 130.1], [16.8, 2.3, 131.8]])
CROTCH = (12.7, 1.8, 113.9)
SPINE = np.array([[0, 10.7, 115.0], [0, 11.3, 119], [0, 11.5, 124], [0, 11.3, 130], [0, 10.6, 134], [0, 10.2, 136.1]])
BLADE_X = np.array([0, 4, 8, 12, 15.0])
BLADE = np.array([[108, 9.3, 9.2, 8.0, 4.6, 1.0], [115, 10.7, 10.7, 10.1, 8.2, 5.0], [119, 11.3, 11.3, 10.9, 9.8, 7.8], [124, 11.5, 11.5, 11.2, 10.1, 8.4],
                  [128, 11.5, 11.4, 10.8, 9.3, 7.2], [131, 11.2, 11.1, 10.3, 8.4, 5.9], [134, 10.6, 10.4, 9.3, 6.8, 4.3]])
SLEEVE = np.array([                     # s，外、内、前、后
    [3, 6.0, 4.6, 5.9, 5.9], [8, 5.7, 4.7, 5.8, 5.8], [13, 5.3, 4.5, 5.6, 5.6], [17, 5.1, 4.4, 5.4, 5.8], [20.5, 5.6, 4.0, 5.3, 6.5],
    [24, 5.5, 3.9, 5.6, 6.0], [28, 5.2, 3.9, 5.4, 5.5], [33, 5.0, 3.9, 5.1, 5.1], [35.5, 4.8, 3.8, 5.0, 5.0]])
CUFF_R = (5.3, 4.3, 5.35, 5.35)
CUFF = (30.6, 38.7)                     # 袖口翻边从哪到哪（沿手臂离肩关节）
KEEP = 21                               # 袖子只留到翻边底下这一圈

# 领子：上沿，后中到领尖；下沿
COLLAR_LOW = np.array([[0, 10.3, 135.8], [3.4, 9.8, 135.9], [6.0, 8.0, 136.2], [7.6, 5.0, 136.4], [7.9, 2.0, 136.1], [7.6, -1.5, 134.9], [7.3, -4.4, 133.2], [7.4, -6.4, 131.9]])
COLLAR_TOP = np.array([[0, 13.4, 142.5], [4.6, 12.7, 142.7], [8.7, 10.3, 143.0], [11.4, 6.4, 143.2], [12.6, 2.2, 142.9], [13.1, -1.5, 142.1], [13.3, -3.4, 141.6], [13.5, -5.2, 141.0]])
# 翻领：外沿从腰往上到领尖，再到领口；翻折线就是门襟边
LAPEL = np.array([[8.3, 109.6], [9.6, 113.6], [11.2, 119], [12.5, 124.4], [13.4, 129.0]])
LAPEL_TOP = np.array([6.9, 132.5])
# 下摆：t（0 后中，1 门襟边）、x、y、z
HEM = np.array([[0, 0, 31.0, 41.5], [.15, 9.5, 30.6, 41.6], [.32, 20.5, 27.0, 41.0], [.48, 29.5, 19.5, 39.8], [.62, 35.0, 12.0, 37.6], [.76, 36.4, 6.6, 34.4], [.88, 32.8, 3.4, 31.0], [1, 26.3, 1.6, 27.6]])

CHAINS = (0, .27, .52, .76, 1.0)        # 半边五条链在哪几列
JOINTS = (.055, .28, .52, .76, 1.0)     # 链的关节在衣摆的哪几个高度
ROWS = 24


@dataclass(frozen=True)
class Style:
    """尺寸是厘米。"""
    male: bool = False
    vent: float = 88.5                  # 后开衩从多高开始
    vent_open: float = 2.6              # 开衩在下摆张开多少（半边）
    room: float = 2.2                   # 门襟在裙腰到裙摆那一段往外让多少
    room_low: float = 72.0              # 这一段往下到多高
    vent_trim: bool = False             # 开衩边上也滚荧光边
    cuff: tuple = CUFF                  # 袖口翻边从哪到哪；袖子跟着变长
    slit: float = 0.                    # 侧面开叉从多高开始，0 不开
    wave: float = 1.25                  # 衣摆波浪多大
    piping: tuple = (1.15, 1.85)        # 滚边离布边多远
    main: str = "#36353B"
    light: str = "#54535C"
    deep: str = "#1E1D22"
    line: str = "#121117"
    lining: str = "#24564A"
    lining_light: str = "#32705F"
    lining_deep: str = "#143630"
    strap: str = "#2C2B31"
    strap_light: str = "#9997A3"
    neon: str = "#35E892"
    glow: str = "#1C6B4B"               # 荧光映在布上
    metal: str = "#B9B5AC"
    metal_shade: str = "#6F6B78"
    shade: str = "#C3BFCB"
    ink: str = "#131218"


FEMALE = Style()
MALE = Style(male=True, vent=94.5, vent_open=9.5, room=1.5, room_low=62., vent_trim=True, slit=78.)


@lru_cache(1)
def tailor():
    """开衫布线的私有副本，换上风衣的纸样。"""
    C = T.own("cardigan")
    C.LOW, C.UP, C.RINGS, C.STACK = 8, 14, 28, 12
    C.TOP = C.LOW + C.UP
    C.SECT, C.SEAM, C.NECK, C.SHOULDER, C.HOLE_F, C.HOLE_B, C.CROTCH = SECT, SEAM, NECK, SHOULDER, HOLE_F, HOLE_B, CROTCH
    C.SPINE, C.BLADE_X, C.BLADE, C.SLEEVE, C.CUFF = SPINE, BLADE_X, BLADE, SLEEVE, (4.2, 3.5, 4.3, 4.3)
    C._SEC = PchipInterpolator(SECT[:, 0], SECT[:, 1:])
    C._SL = [PchipInterpolator(SLEEVE[:, 0], SLEEVE[:, k]) for k in range(1, 5)]
    pile = np.array([[a, 31.0, 33.0, 35.4, 0, 0, 0] for a in range(-180, 181, 30)], float)
    C._PL = CubicSpline(pile[:, 0], np.concatenate([pile[:-1, 1:], pile[:1, 1:]]), axis=0, bc_type="periodic")
    C.SWAY = np.array([[0, 0], [1, 0.]])
    F = C.Fold
    C.FOLDS = tuple(f for f in C.FOLDS if f.chart == "s") + (
        # 袖口翻边上面压出来的两道，手肘后面的一道拐角
        F("s", ((-60, 24.5, .05, .1, 0, .1), (-30, 26.6, .2, 1.0, .22, .55), (5, 28.2, .22, 1.2, .26, .6), (40, 28.8, .06, .2, .05, .2)), 1),
        F("s", ((20, 21.5, .05, .1, 0, .1), (48, 24.6, .2, .9, .2, .5), (80, 28.0, .05, .2, .04, .2)), -1),
        F("s", ((-100, 17.0, .05, .1, 0, 0), (-84, 19.4, .2, 1.1, .3, .6), (-60, 21.0, .06, .2, .05, .3)), 1),
        # 衣身：腋下往腰里甩，后背从肩胛往腰窝收
        F("f", ((13.6, 121.5, .05, .1, 0, .2), (13.1, 117.0, .2, .8, .12, .5), (12.0, 111.8, .06, .2, .05, .3)), 1),
        F("k", ((11.6, 128, .06, .1, 0, 0), (11.6, 122, .22, 1.4, .16, .4), (10.4, 115.5, .22, 1.3, .20, .45), (8.6, 109.5, .05, .2, .05, .3)), 1),
        F("k", ((-11.6, 128, .06, .1, 0, 0), (-11.6, 122, .22, 1.4, .16, .4), (-10.4, 115.5, .22, 1.3, .20, .45), (-8.6, 109.5, .05, .2, .05, .3)), -1),
        F("k", ((3.4, 121, .05, .1, 0, 0), (3.0, 116, .2, 1.1, .12, .32), (2.0, 110.5, .05, .2, .04, .2)), 1),
        F("k", ((-3.4, 121, .05, .1, 0, 0), (-3.0, 116, .2, 1.1, .12, .32), (-2.0, 110.5, .05, .2, .04, .2)), -1))
    return C


HOLD = np.array([[114, .35, .60], [118, .42, .80], [122, .45, .80], [125, .64, .80], [127.5, .72, .76], [131, .70, .70]])


def upper(st):
    """衣身和袖子。返回 (g, {片名: Mesh})；Mesh 上的 df 是离门襟边多远，arc 是绕身子的弧长（0 后中）。"""
    C = tailor()
    cst = SimpleNamespace(over=-2.4 + st.cuff[1] - CUFF[1], cuff=0., pocket=())
    g, X = C.base(cst)
    mid = g.body[:, 0]
    X[mid, 0] = 0
    N = C.vnormals(X, g.F)
    N[mid, 0] = 0
    N = unit(N)
    cloth = C.Cloth(g, X, N)
    g.folds, g.lines = C.FOLDS, [cloth.lift(f) for f in C.FOLDS]
    h = C.press(g, X, N, g.lines, g.folds)
    g.X, g.N = X, N
    X1 = X - N * h[:, None]
    Nx, cap = C.shading(g, X, X1, .45, .7)
    net = C.Net(X1, Nx)
    C.patterns(g, net)
    P = X1
    follow = C.follow
    C.follow = lambda g, X: follow(g, X, HOLD)
    W = C.weights(g, P, np.arange(g.n))
    C.follow = follow
    w = {k: W[:, i] for i, k in enumerate(C.BONES) if W[:, i].any()}
    G, R = g.body, g.slv
    J = C.J
    edge = cKDTree(curve(X1[G[:, J]], 600))
    df = edge.query(X1)[0]
    ar = np.full(g.n, 99.)
    for i in range(C.TOP + 1):
        j = G[i] >= 0
        ar[G[i][j]] = arc(X1[G[i][j]])
    ringed = np.zeros(g.n)
    ringed[R] = g.ring_s
    phi = np.full(g.n, 0.)
    phi[R] = g.phi
    hole, nook = C.rim(g, X1)
    dh, i = cKDTree(hole).query(X1)
    base = dict(df=df, arc=ar, s=ringed, hole=dh, nook=nook[i])
    ij = [(i, j) for i in range(C.TOP) for j in range(C.J) if i < C.LOW or j < C.JB or j >= C.JF]
    out = {}
    for name in ("back", "front"):
        F = [f for f, (_, j) in zip(g.F, ij) if (j < C.JB + C.SEW) == (name == "back")]
        m = Mesh(P, Nx, F, {**base, "a": 0, "b": 0}, w)
        for k, q in net.uv[name].items():
            m.a["a"][k], m.a["b"][k] = q
        out[name] = m.tidy()
    # 袖子：接缝那列拆开，角度也跟着拆
    m = (np.arange(C.M + 1) + C.SEW) % C.M
    ids = R[:KEEP + 1][:, m]
    q = np.array([[net.uv["sleeve"][int(i)] for i in r[:-1]] + [net.wrap["sleeve"][int(r[-1])]] for r in ids])
    n = C.M + 1
    F = [[k * n + t, (k + 1) * n + t, (k + 1) * n + t + 1, k * n + t + 1] for k in range(KEEP) for t in range(C.M)]
    s = Mesh(P, Nx, [[0, 1, 2]], base, w).pick(ids.ravel())
    s.F = F
    s.N[:n] = cap[m]
    s.a["phi"] = np.tile(g.phi[m], KEEP + 1)
    # 袖底缝两边角度差一圈，按片里连续的来
    s.a["phi"] = np.where((np.arange(len(s.P)) % n) > C.M / 2, np.where(s.a["phi"] > 90, s.a["phi"] - 360, s.a["phi"]), s.a["phi"])
    s.a["a"], s.a["b"] = q[..., 0].ravel(), q[..., 1].ravel()
    out["sleeve"] = s
    return g, out


def ramp(x, a, b):
    return step(x, a, b)


def tail_w(t, r, z, W0):
    """衣摆的权重。t 横向、r 从腰到下摆、W0 是腰线那一圈（和衣身焊在一起）在这一列的权重。"""
    n = len(t)
    up = ramp(z, 103.0, 107.8)
    pos = np.clip(np.interp(t, CHAINS, np.arange(5)), 0, 3.9999)
    j0 = pos.astype(int)
    a = 1 - (pos - j0)
    q = sum(ramp(r, j - .10, j + .10) for j in JOINTS[1:4]) + ramp(r, JOINTS[0] - .05, JOINTS[0] + .10)
    lo = np.clip(np.floor(q), 0, 3).astype(int)
    b = 1 - (q - lo)
    S = np.zeros((n, 5, 5))                                  # 第 0 节是胯
    i = np.arange(n)
    m = np.minimum(a, b)
    for j, s, w in ((j0, lo, m), (j0, lo + 1, a - m), (j0 + 1, lo, b - m), (j0 + 1, lo + 1, 1 - np.maximum(a, b))):
        S[i, j, s] += w
    leg = np.interp(t, [0, .12, .35, .6, .85, 1], [0, .15, .5, .9, 1, .85]) * .20 * ramp(z, 94, 74)
    out = {"Hips": S[:, :, 0].sum(1) * (1 - leg)}
    for j in range(5):
        for s in range(1, 5):
            out[f"hem{j}_l:{s - 1}"] = S[:, j, s] * (1 - leg)
    # 开衩以上后中是缝住的：左右两条后中链各出一半，两边才不会裂
    k = .5 * ramp(z, W0["vent"] - 6, W0["vent"]) * np.clip(1 - t / .16, 0, 1)
    for s in range(4):
        x = out[f"hem0_l:{s}"]
        out[f"hem0_r:{s}"] = x * k
        out[f"hem0_l:{s}"] = x * (1 - k)
    out["LeftUpLeg"] = leg
    w = {b_: x * (1 - up) for b_, x in out.items()}
    for b_, x in W0["w"].items():
        w[b_] = w.get(b_, 0) + x * up
    return T.few(w)


def lower(st, g, up):
    """衣摆：外面、里子、滚圆的边。返回 (外, 里, 边, 链)。"""
    C = tailor()
    G = g.body
    ids = G[0]
    b, f = up["back"], up["front"]
    # 腰线一圈：从后片、前片里照原样取，位置、法线、权重都不变
    tree = cKDTree(np.concatenate([b.P, f.P]))
    src = join([b, f])
    P0 = np.array([g.low[i] for i in ids])
    top = tree.query(P0)[1]
    P0, N0 = src.P[top], src.N[top]
    n = len(ids)
    t = np.linspace(0, 1, n)
    H = np.stack([PchipInterpolator(HEM[:, 0], HEM[:, c])(t) for c in (1, 2, 3)], -1)
    r = np.linspace(0, 1, ROWS + 1) ** .95
    R_, T_ = np.meshgrid(r, t, indexing="ij")
    g_ = R_ ** .97
    P = P0[None] * (1 - g_[..., None]) + H[None] * g_[..., None]
    P[..., 2] = P0[None, :, 2] * (1 - R_) + H[None, :, 2] * R_
    out = unit(np.stack([np.gradient(P[..., 1], axis=1), -np.gradient(P[..., 0], axis=1), 0 * T_], -1))
    out *= np.sign((out * (P - [0, 0, 0]) * [1, 1, 0]).sum(-1, keepdims=True))
    out[:, 0] = 0, 1, 0
    # 波浪：谷窄棱宽，像布一样垂着
    w = lambda c, h: np.exp(-((T_ - c) / h) ** 2)
    drop = R_ ** 1.35
    A = st.wave
    P += out * (drop * A * (1.0 * w(.20, .055) - 1.15 * w(.31, .050) + 1.1 * w(.43, .06) - 1.25 * w(.55, .045) + .9 * w(.66, .055) - 1.1 * w(.79, .045) + .9 * w(.90, .06)))[..., None]
    P += out * (st.room * step(P[..., 2], st.room_low - 7, st.room_low + 8) * step(P[..., 2], 106, 99) * step(T_, .70, .95))[..., None]
    vt = np.clip((st.vent - P[..., 2]) / (st.vent - 41.5), 0, 1)
    P[..., 0] += st.vent_open * vt ** 1.05 * np.clip(1 - T_ / .42, 0, 1) ** 1.6
    P[..., 1] -= 1.2 * vt * np.clip(1 - T_ / .2, 0, 1)
    P[:, 0, 0] = np.where(vt[:, 0] > 0, P[:, 0, 0], 0)
    P[0] = P0
    N = unit(np.cross(np.gradient(P, axis=0), np.gradient(P, axis=1)))
    N *= np.sign((N * out).sum(-1, keepdims=True))
    N[:, 0, 0] = np.where(vt[:, 0] > 0, N[:, 0, 0], 0)
    N = unit(N * [1, 1, .6])
    k = ramp(R_, .10, 0)[..., None]
    N = unit(N * (1 - k) + N0[None] * k)
    m = T.sheet(P, N=N)
    if not T.outward(m):
        T.flipped(m)
    edge = lambda q: cKDTree(curve(q, 900)).query(m.P)[0]
    m.a["df"], m.a["dh"] = edge(P[:, -1]), edge(P[-1])
    m.a["dv"] = np.where(m.P[:, 2] < st.vent + 2, edge(P[P[:, 0, 2] <= st.vent + 1, 0]), 9.)
    m.a["t"], m.a["r"] = T_.ravel(), R_.ravel()
    a, bb = T.lengths(P, n // 2)
    m.a["a"], m.a["b"] = a.ravel(), bb.ravel() * -1
    W0 = dict(vent=st.vent, w={k_: np.tile(x[top], ROWS + 1) for k_, x in src.w.items() if x[top].any()})
    m.w = tail_w(m.a["t"], m.a["r"], m.P[:, 2], W0)
    # 里子：竖着全要，横着隔一列；离外层四毫米半
    js = np.arange(0, n, 2)
    gap = .45
    idx = np.arange(len(m.P)).reshape(P.shape[:2])
    inn = m.pick(idx[:, js].ravel())
    q = inn.P.reshape(ROWS + 1, len(js), 3) - inn.N.reshape(ROWS + 1, len(js), 3) * gap
    q[-1, :, 2] += .25
    q[:, -1] += unit(P[:, -4] - P[:, -1]) * .25
    q[:, 0] += unit(P[:, 3] - P[:, 0]) * .25 * (vt[:, 0] > 0)[:, None]
    q[:, 0, 0] = np.where(vt[:, 0] > 0, q[:, 0, 0], 0)
    inn.P, inn.N = q.reshape(-1, 3), -inn.N
    c = len(js)
    inn.F = [[i * c + j, i * c + j + 1, (i + 1) * c + j + 1, (i + 1) * c + j] for i in range(ROWS) for j in range(c - 1)]
    if not T.outward(inn):
        T.flipped(inn)
    # 边：外层和里子之间那一条
    rim = join([m.pick(np.concatenate([idx[:, -1], idx[-1], idx[:, 0]])), inn.pick(np.concatenate([np.arange(ROWS + 1) * c + c - 1, ROWS * c + np.arange(c), np.arange(ROWS + 1) * c]))])
    o1, o2, o3 = np.arange(ROWS + 1), ROWS + 1 + np.arange(n), ROWS + 1 + n + np.arange(ROWS + 1)
    e = 2 * (ROWS + 1) + n
    i1, i2, i3 = e + np.arange(ROWS + 1), e + ROWS + 1 + np.arange(c), e + ROWS + 1 + c + np.arange(ROWS + 1)
    F = [[o1[i], o1[i + 1], i1[i + 1], i1[i]] for i in range(ROWS)]
    F += [[i2[j], i2[j + 1], o2[2 * j + 2], o2[2 * j + 1], o2[2 * j]] for j in range(c - 1)]
    lowv = np.nonzero(P[:, 0, 0] > 1e-6)[0]
    v0 = max(lowv.min() - 1, 0) if len(lowv) else ROWS
    F += [[o3[i + 1], o3[i], i3[i], i3[i + 1]] for i in range(v0, ROWS)]
    rim.F = F
    rim.a.update({k_: x for k_, x in rim.a.items()})
    side = np.concatenate([np.zeros(e), np.ones(len(rim.P) - e)])
    along_ = np.concatenate([arc(P[:, -1]), arc(P[-1]), arc(P[:, 0]), arc(P[:, -1]), arc(P[-1])[js], arc(P[:, 0])])
    base = np.concatenate([np.full(ROWS + 1, 0), np.full(n, 1.2), np.full(ROWS + 1, 2.4), np.full(ROWS + 1, 0), np.full(c, 1.2), np.full(ROWS + 1, 2.4)])
    rim.a["a"], rim.a["b"] = along_, base + side * .7
    down = np.array([0, 0, -1.])
    fr = unit(P[:, -1] - P[:, -4])
    vn = unit(P[:, 0] - P[:, 3])
    nn = [fr * .8 + N[:, -1] * .3, down + N[-1] * .3, vn * .8 + N[:, 0] * .3]
    nn += [fr * .8 - N[:, -1] * .3, down - N[-1, js] * .3, vn * .8 - N[:, 0] * .3]
    rim.N = unit(np.concatenate(nn))
    rim = rim.tidy()
    # 拐角的前后朝向逐面对一下
    fn = lambda q: np.cross(rim.P[q[1]] - rim.P[q[0]], rim.P[q[2]] - rim.P[q[0]]) @ rim.N[q].sum(0)
    rim.F = [q if fn(q) > 0 else q[::-1] for q in rim.F]
    ch = {}
    for j, tt in enumerate(CHAINS):
        i = int(round(tt * (n - 1)))
        p = np.stack([np.interp(JOINTS, r, P[:, i, c_]) for c_ in range(3)], -1) - np.array([np.interp(JOINTS, r, N[:, i, c_]) for c_ in range(3)]).T * .2
        lead = .030 if 0 < tt < 1 else .036
        ch[f"hem{j}_l"] = dict(parent="Hips", points=(p * .01).tolist(), feel=dict(kind="skirt", stiff=.20, drag=.46, gravity=.42, radius=lead, limit=(30 if j == 0 else 34)))
    return m, inn, rim, ch


def pipe(m, field, st, more=(), lift=.05):
    """离布边 field 那么远的一条滚边：从布上裁一条垫高。more 是别的边：[(场, 至少多远)]。"""
    a, b = st.piping
    q = m
    for f, least in more:
        q = q.cut(q.a[f], least)
    q = q.cut(q.a[field], a)
    q = q.cut(-q.a[field], -b)
    return q.raised(lift, wall=False)


@lru_cache(4)
def design(st):
    """整件风衣：返回 (布 Suit, 皮带 Suit, 荧光 [Mesh], 金属 [Mesh], 链)。"""
    C = tailor()
    g, up = upper(st)
    back, front, sleeve = up["back"], up["front"], up["sleeve"]
    allb = join([back, front])
    # 腰线：g.X 是没折痕的底形，衣身已经压过折痕，按编号找回来
    g.low = {}
    tree = cKDTree(allb.P)
    for i in g.body[0]:
        g.low[i] = allb.P[tree.query(g.X[i])[1]]
    skirt, lining, rim, chains = lower(st, g, up)
    suit, straps = Suit("bp_coat", 2048, 24, ink_color=st.ink), Suit("bp_strap", 1024, 40, ink=.0008, ink_color=st.ink)
    neon, metal = [], []
    suit.add(back, "back", brush=paint_back)
    suit.add(front, "front", brush=paint_front)
    suit.add(sleeve, "sleeve", brush=paint_sleeve)
    suit.add(skirt, "skirt", brush=paint_skirt, st=st)
    suit.add(lining, "lining", brush=paint_lining, k=.5, ink=0, st=st)
    suit.add(rim, "rim", brush=paint_rim, k=.5)
    body, arm, tail = Ride(allb), Ride(sleeve), Ride(skirt)
    # 门襟里侧的贴边
    G, J = g.body, C.J
    idx = [tree.query(g.X[i])[1] for i in G[:, J]]
    e = allb.pick(np.array(idx))
    e.P = np.array([allb.P[i] for i in idx])
    Tn = unit(np.gradient(e.P, axis=0))
    inw = unit(np.cross(e.N, Tn))
    inw *= np.sign(inw[:, :1])                               # 朝侧面
    n = len(idx)
    cols = [e.P, e.P - e.N * .30 - inw * .08, e.P - e.N * .55 + inw * .25, e.P - e.N * .75 + inw * 3.2]
    m = T.sheet(np.stack(cols, 1), dict(a=np.repeat(arc(e.P)[:, None], 4, 1), b=np.tile([0, .35, .8, 3.8], (n, 1))), {k: np.repeat(x[:, None], 4, 1) for k, x in e.w.items()},
                N=np.stack([unit(e.N * .4 - inw), unit(-inw), unit(-e.N - inw * .6), -e.N], 1))
    suit.add(m if T.outward(m) else T.flipped(m), "facing", brush=paint_plain, k=.5, ink=0)
    lapel(st, suit, neon, metal, body)
    collar(st, suit, neon, body)
    cuffs(st, suit, neon, metal, arm)
    # 滚边：门襟、下摆、（男）开衩
    neon.append(pipe(front.cut(-front.P[:, 2], -109.9), "df", st))
    a, b = st.piping
    q = skirt.cut(skirt.a["dv"], a) if st.vent_trim else skirt
    neon.append(pipe(q, "df", st, [("dh", a)]))
    neon.append(pipe(q, "dh", st, [("df", b)]))
    if st.vent_trim:
        neon.append(pipe(skirt.cut(-skirt.P[:, 2], -st.vent), "dv", st, [("dh", b)]))
    # 后背的过肩：一层垫高的布
    f = back.P[:, 2] - (126.4 - .9 * np.exp(-(back.P[:, 0] / 3.2) ** 2) + .35 * np.clip(back.P[:, 0] - 8, 0, 9))
    y = back.cut(np.minimum(f, 9))
    y.a["flap"] = np.minimum(y.P[:, 2] - 126.4, 9)
    y = y.raised(.32 * step(y.a["hole"], .0, 1.6) * step(136.6 - y.P[:, 2], .0, 1.5) + .02)
    suit.add(y, "yoke", brush=paint_yoke)
    # 袖披：盖住上臂的一片
    f = 6.4 - sleeve.a["s"] - 7.5 * step(np.abs((sleeve.a["phi"] + 180) % 360 - 180), 95, 140)
    cap = sleeve.cut(f)
    cap.a["flap"] = 6.4 - cap.a["s"]
    cap = cap.raised(.08 + 1.05 * step(cap.a["hole"], .2, 5.5) * (.35 + .65 * step(np.abs((cap.a["phi"] + 180) % 360 - 180), 110, 60)))
    suit.add(cap, "cap", brush=paint_cap)
    trims(st, straps, metal, back, front, sleeve, skirt, body, arm, tail)
    return suit, straps, neon, metal, chains


# ---- 领子、翻领、袖口 ------------------------------------------------------------------------------------
def lapel(st, suit, neon, metal, body):
    nu, nv = 13, 7
    u = np.linspace(0, 1, nu)
    outer = along(curve(LAPEL, 200), u)
    zr = LAPEL[0, 1] + (LAPEL_TOP[1] - LAPEL[0, 1]) * u
    roll = np.stack([PchipInterpolator(SEAM[:, 2], SEAM[:, 0])(zr) - .25, zr], -1)
    v = np.array([0, .10, .26, .48, .72, .93, 1.0])
    lift = np.array([-.05, .75, .95, .85, .66, .52, .44])
    P, N, W = np.zeros((nu, nv, 3)), np.zeros((nu, nv, 3)), []
    for i in range(nu):
        for j in range(nv):
            q = roll[i] * (1 - v[j]) + outer[i] * v[j]
            c, n, w = body.ray([q[0], -40, q[1]], [0, 1, 0]) if q[0] > roll[i, 0] + .4 else body.near([q[0], np.interp(q[1], SEAM[:, 2], SEAM[:, 1]), q[1]])
            k = lift[j] * (.35 + .65 * step(u[i], 0, .3))
            P[i, j], N[i, j] = c + n * k, n
            W.append(w)
    P[:, 0, 0] = roll[:, 0]
    L = T.bag_w(W)
    a, b = np.meshgrid(v, u)
    width = np.linalg.norm(P[:, -1] - P[:, 0], axis=1)
    A = np.repeat(arc(P[:, 0])[:, None], nv, 1) * .5 + np.repeat(arc(P[:, -1])[:, None], nv, 1) * .5
    n = unit(np.cross(np.gradient(P, axis=1), np.gradient(P, axis=0)))
    n *= np.sign((n * N).sum(-1, keepdims=True))
    m = T.sheet(P, dict(a=a * width[:, None], b=A), {k: x.reshape(nu, nv) for k, x in L.items()}, N=unit(n * .6 + N * .4))
    if not T.outward(m):
        T.flipped(m)
    ed = np.concatenate([P[:, -1], P[-1, ::-1][1:]])
    m.a["de"] = np.minimum(cKDTree(along(P[:, -1], np.linspace(0, 1, 500))).query(m.P)[0], cKDTree(along(P[-1], np.linspace(0, 1, 300))).query(m.P)[0])
    m.a["do"] = cKDTree(along(P[:, -1], np.linspace(0, 1, 500))).query(m.P)[0]
    m.a["dt"] = cKDTree(along(P[-1], np.linspace(0, 1, 300))).query(m.P)[0]
    m.a["dr"] = cKDTree(along(P[:, 0], np.linspace(0, 1, 500))).query(m.P)[0]
    suit.add(m, "lapel", brush=paint_lapel)
    # 背面和边：翻过去一圈
    idx = np.arange(nu * nv).reshape(nu, nv)
    ring = np.concatenate([idx[:, -1], idx[-1, ::-1][1:]])
    back = m.pick(ring)
    c = unit(np.gradient(ed, axis=0))
    o = unit(np.cross(c, back.N))
    mid = P[:, 2:5].mean((0, 1))
    o *= np.sign((o * (ed - mid)).sum(-1, keepdims=True))
    k = len(ring)
    e1, e2, e3 = ed + o * .06 - back.N * .16, ed - back.N * .34, ed - o * 2.0 - back.N * .40
    w = {b_: np.tile(x, 4) for b_, x in back.w.items()}
    q = Mesh(np.concatenate([ed, e1, e2, e3]), np.concatenate([unit(back.N * .6 + o * .6), o, unit(-back.N + o * .4), -back.N]),
             [[i * k + j, i * k + j + 1, (i + 1) * k + j + 1, (i + 1) * k + j] for i in range(3) for j in range(k - 1)],
             dict(a=np.tile(arc(ed), 4), b=np.repeat([0, .2, .5, 2.4], k)), w)
    suit.add(q if T.outward(q) else T.flipped(q), "lapel_back", brush=paint_plain, k=.6)
    m.N[ring] = unit(m.N[ring] + o * .35)
    # 荧光条：顺着外沿和上沿量进来，点都落在翻领的网格线上，线才直
    def at(u_, v_):
        i, j = min(int(np.searchsorted(u, u_, "right")) - 1, nu - 2), min(int(np.searchsorted(v, v_, "right")) - 1, nv - 2)
        s_, t_ = (u_ - u[i]) / (u[i + 1] - u[i]), (v_ - v[j]) / (v[j + 1] - v[j])
        k = np.array([[(1 - s_) * (1 - t_), (1 - s_) * t_], [s_ * (1 - t_), s_ * t_]])
        ids = idx[i:i + 2, j:j + 2]
        return (m.P[ids] * k[..., None]).sum((0, 1)), (m.N[ids] * k[..., None]).sum((0, 1)), {b_: float((x[ids] * k).sum()) for b_, x in m.w.items()}
    far = [cKDTree(along(q, np.linspace(0, 1, 800))) for q in (P[:, -1], P[-1])]

    def inside(which, d, fixed):
        """从边往里走到离边正好 d：which 0 是外沿（沿着一行走），1 是上沿（沿着一列走）。"""
        s_ = np.linspace(1, .3, 60)
        q = np.array([at(*((fixed, x) if which == 0 else (x, fixed)))[0] for x in s_])
        return float(np.interp(d, np.maximum.accumulate(far[which].query(q)[0] + np.arange(60) * 1e-7), s_))

    def corner(d):
        x, y = 1., 1.
        for _ in range(8):
            y = inside(0, d, x)
            x = inside(1, d, y)
        return x, y
    ca, cb = corner(.85), corner(1.45)
    for which in (0, 1):
        g_ = u if which == 0 else v
        near_ = [x for x in g_ if (x < cb[which] - .02) and (which == 0 or x > .12)]
        pa, pb = [[(x, inside(0, d, x)) if which == 0 else (inside(1, d, x), x) for x in near_] + [c_] for d, c_ in ((.85, ca), (1.45, cb))]
        q = [at(*x) for r in zip(pa, pb) for x in r]
        w_ = T.bag_w([x[2] for x in q])
        s_ = Mesh([x[0] for x in q], [x[1] for x in q], [[2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2] for i in range(len(pa) - 1)], None, w_)
        neon.append((s_ if T.outward(s_) else T.flipped(s_)).raised(.06, wall=False))
    i = np.argmin(np.abs(m.a["do"] - 1.9) + np.abs(m.a["dt"] - 1.9))
    metal.append(T.stud(m.P[i], m.N[i], .52, {b_: float(x[i]) for b_, x in m.w.items() if x[i] > 0}))


def collar(st, suit, neon, body):
    nu = 19
    u = np.linspace(0, 1, nu)
    lo, hi = along(curve(COLLAR_LOW, 400), u), along(curve(COLLAR_TOP, 400), u)
    h = np.array([0, .13, .30, .50, .70, .88, 1.0])
    d = hi - lo
    mid = lo + np.stack([d[:, 0] * .22, d[:, 1] * .22, d[:, 2] * .60], -1)
    P = np.stack([(1 - k) ** 2 * lo + 2 * k * (1 - k) * mid + k * k * hi for k in h], 0)
    P[:, 0, 0] = 0
    N = unit(np.cross(np.gradient(P, axis=1), np.gradient(P, axis=0)))
    c = np.array([0, 2.5, 0])
    N *= np.sign((N * (P - c) * [1, 1, 0]).sum(-1, keepdims=True))
    N[:, 0, 0] = 0
    N = unit(N)
    a, b = T.lengths(P, 0)
    base = [body.near(p) for p in lo]
    w0 = T.bag_w([q[2] for q in base])
    # 领子是硬挺的一圈：下沿跟大身，往上渐渐只跟 Spine2，头一转、肩一耸都不塌
    k = step(h, 0, .55)[:, None]
    w = {b_: x[None] * (1 - k) for b_, x in w0.items()}
    w["Spine2"] = w.get("Spine2", 0) + .85 * k
    w["Neck"] = w.get("Neck", 0) + .15 * k
    m = T.sheet(P, dict(a=a, b=b), w, N=N)
    m.w = T.few(m.w)
    if not T.outward(m):
        T.flipped(m)
    dense = lambda q: cKDTree(along(q, np.linspace(0, 1, 600)))
    m.a["dt"], m.a["de"] = dense(P[-1]).query(m.P)[0], dense(P[:, -1]).query(m.P)[0]
    inn = m.copy()
    inn.P, inn.N = m.P - m.N * .42, -m.N
    inn.F = [q[::-1] for q in m.F]
    q = inn.P.reshape(P.shape)
    q[-1] -= [0, 0, .12]
    suit.add(m, "collar", brush=paint_collar)
    suit.add(inn, "collar_in", brush=paint_collar, ink=0, inner=True)
    # 上沿和前边
    shape = P.shape[:2]
    idx = np.arange(len(m.P)).reshape(shape)
    ring = np.concatenate([idx[-1], idx[::-1, -1][1:]])
    A, B = m.pick(ring), inn.pick(ring)
    o = np.concatenate([np.tile([0, 0, 1.], (shape[1], 1)), unit(P[::-1, -1] - P[::-1, -3])[1:]])
    o[shape[1] - 1] = unit(o[shape[1] - 1] + unit(P[-1, -1] - P[-1, -3]))
    M = A.copy()
    M.P, M.N = (A.P + B.P) / 2 + o * .07, unit(o)
    e = join([A, M, B])
    n = len(ring)
    e.N = unit(np.concatenate([A.N + o * .6, o, B.N + o * .6]))
    e.F = [[i * n + j, i * n + j + 1, (i + 1) * n + j + 1, (i + 1) * n + j] for i in range(2) for j in range(n - 1)]
    e.a["a"], e.a["b"] = np.tile(arc(A.P), 3), np.repeat([0, .3, .6], n)
    suit.add(e if T.outward(e) else T.flipped(e), "collar_rim", brush=paint_plain, k=.6)
    a_, b_ = .85, 1.45
    for s in (m, inn):
        p = s.cut(s.a["dt"], a_)
        p = p.cut(-p.a["dt"], -b_)
        p1 = p.cut(p.a["de"], a_)
        p = s.cut(s.a["de"], a_)
        p = p.cut(-p.a["de"], -b_)
        p2 = p.cut(p.a["dt"], b_)
        neon += [p1.raised(.05, wall=False), p2.raised(.05, wall=False)]


def cuffs(st, suit, neon, metal, arm):
    """袖口的翻边：上沿张开，下沿收回去，里面折进一截。"""
    C = tailor()
    M = 36
    phi = 195 - np.arange(M + 1) * 360 / M
    s0, s1 = st.cuff
    prof = ((s0 + 1.0, -.35, -.6), (s0, .55, -.1), (s0 - .12, .95, .45), (s0 + .3, 1.22, 1.), (s0 + 2.8, 1.08, 1.), (s0 + 5.4, .92, 1.), (s1 - .5, .82, 1.), (s1, .55, .3), (s1 - .1, .12, -.5), (s1 - 3.6, -.35, -1.))
    rows, nn, out = [], [], None
    for s, dr, k in prof:
        r = [x + dr for x in CUFF_R]
        p = C.ring(phi, np.full(M + 1, s), r)
        q = C.ring(phi, np.full(M + 1, s), [x * 1.1 for x in r])
        t = np.array([np.cos(C.A1), 0, -np.sin(C.A1)])
        rows.append(p)
        way = -1 if s < s0 + 2 else 1
        nn.append(unit(unit(q - p) * k + t * way * (1 - abs(k)) + t * .08))
    P, N = np.array(rows), np.array(nn)
    a, b = T.lengths(P[3:4].repeat(len(P), 0), 0)[0], np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=-1).mean(1))])
    m = T.sheet(P, dict(a=a, b=-b[:, None], ss=np.array([q[0] for q in prof])[:, None], k=np.arange(len(P))[:, None], ph=phi[None]), None, N=N)
    # 越靠近手腕越跟手，和开衫的袖口一样
    ss = m.a["ss"]
    ha = .35 * step(ss, C.WRIST - 4, C.WRIST + 5)
    m.w = {"LeftForeArm": 1 - ha, "LeftHand": ha}
    if not T.outward(m):
        T.flipped(m)
    suit.add(m, "cuff", brush=paint_cuff, st=st)
    p = m.take([m.a["k"][q].min() >= 2 and m.a["k"][q].max() <= 7 for q in m.F])
    p = p.cut(p.a["ss"], s0 + 1.9)
    neon.append(p.cut(-p.a["ss"], -(s0 + 2.6)).raised(.05, wall=False))
    if st.male:                                              # 袖口上一只小方扣
        i = np.argmin(np.abs(m.a["ph"] - 40) + 9 * np.abs(m.a["ss"] - s0 - 1.0) + 99 * (m.a["k"] != 3))
        q = Ride(m)
        c, n, w = q.near(C.ring(np.array([40.]), np.array([s0 + 1.6]), [x + 1.3 for x in CUFF_R])[0])
        metal.append(T.buckle(c + n * .15, C.ring(np.array([60.]), np.array([s0 + 1.6]), CUFF_R)[0] - C.ring(np.array([20.]), np.array([s0 + 1.6]), CUFF_R)[0], n, 1.9, 2.0, w))


# ---- 带子和扣件 -----------------------------------------------------------------------------------------
def trims(st, straps, metal, back, front, sleeve, skirt, body, arm, tail):
    C = tailor()
    # 腰带：从衣身上裁一圈
    half = 1.75
    for m in (back, front):
        z = m.P[:, 2] - 110.2
        q = m.cut(half - np.abs(z))
        q = q.cut(q.a["df"], 3.4)
        q.a["b"], q.a["a"] = q.P[:, 2] - 110.2, q.a["arc"]
        q.a["across"], q.a["half"], q.a["left"] = q.a["b"], np.full(len(q.P), half), np.full(len(q.P), 9.)
        straps.add(q.raised(.42), "belt", brush=paint_strap)
    a_end = front.a["arc"][(np.abs(front.P[:, 2] - 110.2) < 1.5) & (front.a["df"] > 3.4)].max()
    e = front.P[(np.abs(front.P[:, 2] - 110.2) < 2) & (np.abs(front.a["df"] - 4.0) < 1.2)].mean(0)
    h = body.near(e)
    metal.append(T.buckle(h[0] + h[1] * .55, np.cross([0, 0, 1.], h[1]), h[1], 4.5, 3.6, h[2], .42))
    for x in ((3.6,) if not st.male else (5.4,)):
        h = body.ray([x, 40, 110.2], [0, -1, 0])
        metal.append(T.stud(h[0] + h[1] * .45, h[1], .62, h[2]))
    # 肩章：从领根到肩头
    c = curve(SHOULDER, 60)
    p = along(c[(c[:, 0] > 9.6)], np.linspace(0, 1, 7)) + [0, -.4, 1.]
    q = T.ribbon(arm_or(body, arm), p, 3.7, .30, .3, side=[0, -1, 0])
    straps.add(q, "epaulette", brush=paint_strap)
    P, Tn, N, S, w = q.spine
    metal.append(T.stud(P[1] + N[1] * .05, N[1], .5, w[1]))
    metal.append(T.buckle(P[4] + N[4] * .10, Tn[4], N[4], 4.2, 1.9, w[4], .30, prong=False))
    # 臂带：绕上臂一圈，外侧一只方扣，扣下吊一截带头
    s0, hw = 11.2, 1.35
    m = sleeve.cut(hw - np.abs(sleeve.a["s"] - s0))
    m.a["b"], m.a["a"] = -(m.a["s"] - s0), m.a["phi"] * .115 * .95
    m.a["across"], m.a["half"], m.a["left"] = m.a["b"], np.full(len(m.P), hw), np.full(len(m.P), 9.)
    straps.add(m.raised(.40), "armband", brush=paint_strap)
    on = lambda ph, s: C.ring(np.array([float(ph)]), np.array([float(s)]), C.sleeve_r(np.array([float(s)])))[0]
    for ph, w_, l_, wire in ((8, 3.7, 3.3, .42), (84, 3.3, 2.0, .34)):
        h = arm.near(on(ph, s0))
        metal.append(T.buckle(h[0] + h[1] * .52, on(ph + 12, s0) - on(ph - 12, s0), h[1], w_, l_, h[2], wire))
    q = T.ribbon(arm, [on(8, s) for s in np.linspace(s0 + 1.2, s0 + 7.0, 6)], 2.7, .52, .3)
    straps.add(q, "tab", brush=paint_strap)
    P, Tn, N, S, w = q.spine
    metal.append(T.buckle(P[-2] + N[-2] * .06, Tn[-2], N[-2], 3.5, 3.0, w[-2], .40, prong=False))
    # 侧面吊带：挂在腰带下面，贴着衣摆走
    n = 33
    A = skirt.P.reshape(ROWS + 1, n, 3)
    r = skirt.a["r"].reshape(ROWS + 1, n)[:, 0]

    def path(t0, t1, z0, z1, k):
        z = np.linspace(z0, z1, k)
        t = np.linspace(t0, t1, k) * (n - 1)
        j = np.clip(t.astype(int), 0, n - 2)
        out = []
        for a, b, f in zip(z, j, t - j):
            line = A[:, b] * (1 - f) + A[:, b + 1] * f
            out.append([np.interp(-a, -line[:, 2], line[:, c]) for c in range(3)])
        return out
    for t0, t1, z0, z1, wd, at in ((.74, .80, 108.0, 86.5, 2.5, (.30, .62, .92)), (.56, .60, 107.0, 61.0, 2.0, (.55, .97))):
        q = T.ribbon(tail, path(t0, t1, z0, z1, 14), wd, .45 + .25 * np.linspace(0, 1, 14)[:, None], .28)
        straps.add(q, f"hang{wd}", brush=paint_strap)
        P, Tn, N, S, w = q.spine
        for f in at:
            i = int(round(f * 13))
            metal.append(T.buckle(P[i] + N[i] * .06, Tn[i], N[i], wd + 1.0, wd + (.7 if f < .9 else .1), w[i], .38, prong=f < .9))
    # 门襟上一排扣：衣身下段和衣摆
    J = A[:, -1]
    for z in (104.0, 97.0, 88.0):
        h = tail.near([np.interp(-z, -J[:, 2], J[:, 0]) + 3.2, np.interp(-z, -J[:, 2], J[:, 1]) + .6, z])
        metal.append(T.stud(h[0], h[1], .62, h[2]))
    # 胸侧斜带和小方扣
    q = T.ribbon(body, [body.ray([x, -40, z], [0, 1, 0])[0] for x, z in ((12.9, 121.5), (12.6, 119.6), (12.3, 117.6), (11.9, 115.6), (11.5, 113.6))], 1.9, .18, .24)
    straps.add(q, "chest", brush=paint_strap)
    P, Tn, N, S, w = q.spine
    metal.append(T.buckle(P[2] + N[2] * .05, Tn[2], N[2], 2.6, 2.2, w[2], .32))
    # 后背：女款过肩正中一颗扣，开衩两边各一颗；男款一条带扣的竖带
    if not st.male:
        h = body.ray([0, 40, 127.2], [0, -1, 0])
        metal.append(("mid", T.stud(h[0] + h[1] * .33, h[1], .62, h[2])))
        h = tail.near([st.vent_open + 2.6, 29, 46])
        metal.append(T.stud(h[0], h[1], .62, h[2]))
    else:
        q = T.ribbon(body, [body.ray([0, 40, z], [0, -1, 0])[0] for z in (130.2, 128, 126, 124, 122, 119.6)], 2.0, .50, .28)
        q.w = T.few({k: (x + T_other(q.w, k)) / 2 for k, x in {**{T.swap(b): 0 for b in q.w}, **q.w}.items()})
        straps.add(q, "spine", sides=(1,), brush=paint_strap)
        P, Tn, N, S, w = q.spine
        for i, l_ in ((1, 2.6), (5, 2.2)):
            metal.append(("mid", T.buckle(P[i] + N[i] * .06, Tn[i], N[i], 3.0, l_, w[i], .38)))


def T_other(w, k):
    return w.get(T.swap(k), 0)


def arm_or(body, arm):
    """衣身和袖子并成一张面来贴，肩章跨着肩缝。"""
    return Ride(join([body.m, arm.m]))


# ---- 贴图 ----------------------------------------------------------------------------------------------
def glow(I, d, st, a=None, b=None, k=.55):
    """荧光滚边映在两旁布上的一圈绿。"""
    a, b = (a, b) if a else st.piping
    m = (a + b) / 2
    T.tint(I, k * np.exp(-((d - m) / .85) ** 2), "#1C6B4B")
    I.draw(d - a + .03, .045, .7), I.draw(d - b - .03, .045, .7)
    T.tint(I, step(d, a + .08, a + .18) * step(d, b - .08, b - .18), st.neon)      # 荧光条底下也是绿的，条子短一截也看不出断口


def folds(I, A, sleeve, g=None):
    """衣身和袖子共用折痕表：形体在哪儿陷，影子就画在哪儿。"""
    C = tailor()
    g = _g()
    P = np.stack([A["x"], A["y"], A["z"]], -1)
    C.crease(I, sleeve, P, np.asarray(A["n"], float), np.ones(P.shape[:2], bool), g)


@lru_cache(1)
def _g():
    return upper(FEMALE)[0]


def paint_back(I, A):
    X, Z = A["x"], A["z"]
    T.patches(I, X * np.where(X < 0, -1, 1), Z, 3, 6, .13)
    folds(I, A, False)
    I.cover(.45 * A["nook"] * (1 - step(A["hole"], .2, 4)) ** 1.5)
    I.sew(np.where(A["hole"] < 5, A["hole"], 9), .85)
    I.draw(X, .05, .8), I.add(.25, T.cardigan.bump(X - .16, .05, .05))
    d = X - (7.4 + .06 * (Z - 108) + .0045 * (Z - 118) ** 2)         # 后背的公主线
    T.seam(I, np.where(Z < 126, d, 9), .7, .28)
    I.cover(.55 * step(Z, 126.6, 125.2) * step(Z, 122.5, 125.6))     # 过肩压下来的影子
    I.cover(.45 * step(Z, 113.6, 112.2)), I.cover(.6 * step(Z, 109.0, 108.0))


def paint_front(I, A):
    X, Z = A["x"], A["z"]
    folds(I, A, False)
    I.cover(.45 * A["nook"] * (1 - step(A["hole"], .2, 4)) ** 1.5)
    I.sew(np.where(A["hole"] < 5, A["hole"], 9), .85)
    I.cover(.45 * step(Z, 113.6, 112.2)), I.cover(.6 * step(Z, 109.0, 108.0))
    I.cover(.65 * step(A["df"], 7.6, 5.0) * step(Z, 110.5, 114))
    d = X - (11.2 + .10 * (Z - 112))
    T.seam(I, np.where((Z < 124) & (Z > 107), d, 9), .55, .25)


def paint_sleeve(I, A):
    s, ph = A["s"], A["phi"]
    X = ((ph + 180) % 360 - 180) * .115
    T.patches(I, A["a"], A["b"], 5, 12, .10, (6, 13))
    folds(I, A, True)
    I.cover(.50 * A["nook"] * (1 - step(A["hole"], .2, 4)) ** 1.5)
    I.sew(np.where(A["hole"] < 5, A["hole"], 9), .85)
    I.cover(.55 * step(s, 8.6, 6.0) * (np.abs(X) < 14))               # 袖披的影子
    I.cover(.45 * step(np.abs(s - 11.2 - .5), 2.3, 1.7))
    I.cover(.60 * step(s, 29.2, 31.2))
    # 肘部几片利落的影子
    for n in (((-2.5, 15.6, .05, .1, .1), (.5, 18.4, .3, 1.2, .55), (4.8, 20.4, .1, .4, .3)), ((3.2, 21.6, .05, .1, .1), (-.5, 24.0, .3, 1.5, .6), (-5.2, 25.2, .1, .4, .3)),
              ((-7.5, 13.2, .05, .1, .1), (-7.0, 17, .25, 1.1, .5), (-8.6, 21, .1, .3, .2))):
        slash(I, X, s, n, 1, line=.35)
    I.draw(np.abs(X) - 12.2, .045, .6)


def tailfolds(I, a, b, w, k):
    """衣摆上从腰里放射出来的几道折：谷里深、棱上亮，越往下越宽。a 是横向的列（0–1），b 是 0–1 的高，w 是这一行每单位列多宽。"""
    for c, tilt, r0, side, tone in ((.31, .012, .10, 1, .50), (.55, -.010, .16, -1, .55), (.79, .010, .12, 1, .48), (.13, .010, .50, -1, .30), (.42, -.02, .55, 1, .26)):
        d = (a - c - tilt * (b - .5)) * w * side
        t = np.clip((b - r0) / (1 - r0), 0, 1)
        wide = (.5 + 5.0 * t ** 1.2) * k
        m = step(b, r0, r0 + .10) * step(d, -.02, .06) * (1 - step(d, wide * .25, wide))
        I.cover(tone * m)
        I.add(.42 * tone, step(b, r0, r0 + .1) * np.exp(-((d + .35) / .40) ** 2) * (d < 0))


def paint_skirt(I, A, st):
    t, r = A["t"], A["r"]
    w = 24 + 42 * r
    T.patches(I, A["a"], A["b"], 11, 16, .13, (14, 34))
    tailfolds(I, t, r, w, 1.0)
    for c, k in ((.22, .75), (.485, .8), (.74, .65)):                 # 片与片的拼缝，一道明线
        T.seam(I, (t - c) * w, k, .30)
    I.cover(.70 * step(r, .035, .0)), I.cover(.40 * step(r, .075, .03))
    I.draw(A["dh"] - 2.9, .035, .5), I.draw(np.where(A["dh"] > 2.9, A["df"] - 2.9, 9), .035, .5)
    glow(I, np.minimum(A["df"], A["dh"]) if not st.vent_trim else np.minimum(np.minimum(A["df"], A["dh"]), A["dv"]), st)
    I.draw(np.where(A["z"] > st.vent - .5, t * w, 9), .05, .8)
    if st.slit:
        d = (t - .60) * w
        I.draw(np.where(A["z"] < st.slit, d, 9), .07, 1.), I.cover(.6 * (A["z"] < st.slit) * step(d, 1.6, .05) * (d > 0))


def paint_lining(I, A, st):
    t, r = A["t"], A["r"]
    w = 24 + 42 * r
    T.patches(I, A["a"], A["b"], 23, 12, .16, (18, 40))
    tailfolds(I, 1 - t, r, w, 1.35)
    I.cover(.85 * step(r, .34, .05)), I.cover(.35 * step(r, .6, .3))
    for c in (.22, .485, .74):
        I.draw((t - c) * w, .06, .45)
    e = np.minimum(A["dh"], A["df"])
    I.draw(e - 3.0, .06, .6)
    I.cover(.25 * step(e, 3.0, 2.9))
    return dict(main=st.lining, light=st.lining_light, deep=st.lining_deep, line="#0E2822")


def paint_rim(I, A):
    I.add(.35, I.b * 0 + 1)


def paint_plain(I, A):
    I.cover(I.a * 0 + .35)


def paint_yoke(I, A):
    T.patches(I, A["x"], A["z"], 6, 4, .08)
    I.sew(np.where(A["hole"] < 5, A["hole"], 9), .7)
    d = A["flap"] + .9 * np.exp(-(A["x"] / 3.2) ** 2)
    I.draw(d - .42, .035, .55), I.add(.45, step(d, .22, .05))
    I.cover(.30 * step(A["z"], 134.2, 136))
    I.draw(A["x"], .04, .4)


def paint_cap(I, A):
    d = A["flap"]
    I.sew(np.where(A["hole"] < 4, A["hole"], 9), .8)
    I.draw(d - .45, .035, .55), I.add(.5, step(d, .24, .05))
    X = ((A["phi"] + 180) % 360 - 180) * .115
    for n in (((-3, -1, .05, .2, .1), (-3.6, 3, .2, 1.0, .5), (-3.2, 6.6, .1, .7, .4)), ((4.4, 0, .05, .2, .1), (4.8, 3.6, .2, .9, .45), (4.2, 6.6, .1, .6, .35))):
        slash(I, X, A["s"], n, 1)


def paint_lapel(I, A):
    T.patches(I, I.a, I.b, 4, 3, .10, (8, 16))
    I.cover(.45 * step(A["dr"], .7, .0)), I.add(.35, np.exp(-((A["dr"] - 1.0) / .4) ** 2))
    glow(I, A["de"], FEMALE, .85, 1.45)
    I.add(.5, step(A["de"], .22, .04))


def paint_collar(I, A, inner=False):
    T.patches(I, I.a, I.b, 8, 5, .10, (6, 12))
    e = np.minimum(A["dt"], A["de"])
    glow(I, e, FEMALE, .85, 1.45)
    I.add(.5, step(e, .22, .04))
    b = I.b
    if inner:
        I.cover(.75 * step(b, 4.6, 1.0))
    else:
        I.cover(.60 * step(b, 1.0, .0)), I.sew(b - .8, .6)
    slash(I, I.a, b, ((15.5, 0, .1, .4, .3), (16.5, 3, .2, 1.2, .5), (18.5, 6.4, .05, .3, .1)), 1)


def paint_cuff(I, A, st):
    s0, s1 = st.cuff
    d = A["ss"] - s0
    k = A["k"]
    outer = (k >= 2.5) & (k <= 7)
    T.patches(I, I.a, I.b, 9, 4, .10, (4, 9))
    glow(I, np.where(outer, d, 9), st, 1.9, 2.6)
    I.draw(np.where(outer, s1 - A["ss"] - .55, 9), .035, .5), I.draw(np.where(outer, d - .45, 9), .035, .45)
    I.add(.45, outer * step(d, .35, .1))
    I.cover(.9 * step(k, 7.6, 8.2)), I.cover(.6 * step(k, 1.5, .8))
    for a in (4, 13, 21, 30):
        slash(I, I.a, d, ((a, 1, .05, .2, .1), (a + .5, 4, .15, .9, .4), (a + .2, 7.6, .1, .7, .35)), 1)


def paint_strap(I, A):
    """皮带：两边压线、边上一线亮，中间一条柔光，隔一段一个孔。"""
    d = A["half"] - np.abs(A["across"])
    I.add(.9, step(d, .20, .05) * np.where(A["across"] > 0, 1., .65))
    I.draw(d - .30, .035, .7)
    I.add(.42, np.exp(-((A["across"] - .35 * A["half"]) / (.30 * A["half"])) ** 2) * (.6 + .4 * np.cos(I.a * .8)))
    p = np.abs((I.a + 1.1) % 2.2 - 1.1)
    I.draw(np.hypot(p, A["across"]) * (A["left"] < 8) + 9 * (A["left"] >= 8), .12, .9)
    return None


# ---- 对外 ----------------------------------------------------------------------------------------------
def plain(ms, mat, ink, ink_color, chains, part, size=(1., 1.)):
    """没有贴图的一堆小件拼成一个 Part。"""
    from battle_player_tools import Suit as S
    s = S(mat, 64, 6., ink, ink_color, part)
    for m in ms:
        mid = isinstance(m, tuple)
        m = m[1] if mid else m
        m = m.copy()
        m.a["a"] = m.a["b"] = np.zeros(len(m.P))
        s.add(m, "c", sides=(1,) if mid else (1, -1))
    p = s.parts(chains)
    p.uv = np.full((len(p.v), 2), .5)
    return p


def build(st=None):
    st = st or FEMALE
    suit, straps, neon, metal, ch = design(st)
    return [suit.parts(ch), straps.parts(ch), *(plain(q, "bp_neon", 0, "#0F3D2A", ch, "bp_coat_neon" + e) for e, q in zip(("", "_in"), T.apart(suit.parts(ch), [m for m in neon if m.F])) if q), plain(metal, "bp_metal", .0006, "#1D1B22", ch, "bp_coat_metal")]


def mats(tex, st=None):
    st = st or FEMALE
    suit, straps, *_ = design(st)
    c = dict(main=st.main, light=st.light, deep=st.deep, line=st.line)
    return {"bp_coat": Mat("#FFFFFF", st.shade, suit.paint(tex + "/bp_coat.png", c)),
            "bp_strap": Mat("#FFFFFF", st.shade, straps.paint(tex + "/bp_strap.png", dict(main=st.strap, light=st.strap_light, deep="#17161C", line="#0C0B10")), kind="leather"),
            "bp_neon": Mat(st.neon, st.neon, kind="flat"), "bp_metal": Mat(st.metal, st.metal_shade, kind="metal")}
