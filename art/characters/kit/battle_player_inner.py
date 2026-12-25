"""战斗服里面那几件：灰黑双排扣马甲、白衬衫前胸和领子、黑领带、荧光徽章、半指手套。

马甲左右两片分开做，她左边那片压在右边上面；风衣敞着，看得见的是前面，后背和腋下只做到能被外衣盖住为止。
"""
from dataclasses import dataclass
from functools import lru_cache
from types import SimpleNamespace

import numpy as np
from PIL import Image, ImageDraw
from scipy.interpolate import PchipInterpolator
from scipy.spatial import cKDTree

import battle_player_tools as T
import body as B
import hands as HD
from battle_player_tools import Mesh, Ride, Suit, along, arc, curve, slash, step, unit
from parts import Mat, Part

BODY = B.Body()


@dataclass(frozen=True)
class Style:
    male: bool = False
    low: float = 2.75                   # 马甲下摆前面离身体多远：女款要罩住裙腰，男款贴着裤腰
    vest: str = "#444349"
    vest_light: str = "#5E5D67"
    vest_deep: str = "#2C2B33"
    line: str = "#17161C"
    shirt: str = "#FFFFFF"
    shirt_deep: str = "#C9CCE2"
    shirt_line: str = "#8F90AE"
    shirt_shade: str = "#E0E1EE"
    tie: str = "#2A2930"
    tie_light: str = "#45444D"
    glove: str = "#2B2A31"
    glove_light: str = "#4D4C57"
    hand: tuple = ()                    # 手套照哪只手做：hands.Hand 的参数 ((名, 值), …)，要和 hands 用的同一只
    edge: tuple = ()                    # 白衬衫领面外沿另给一条线（后中到领尖）
    neon: str = "#35E892"
    shade: str = "#C6C1D0"
    ink: str = "#15141A"


FEMALE, MALE = Style(), Style(male=True, low=1.15, hand=(("thick", 1.05), ("wide", 1.04), ("nail", .85)))


def torso(th, z, off):
    """躯干面，厘米。"""
    return BODY.torso_at(th, np.asarray(z, float) * .01, np.asarray(off, float) * .01) * 100


def turn(x, z, off):
    """正面 x 处的角度。"""
    q = BODY._t(np.clip(z, BODY.torso[:, 0].min(), BODY.torso[:, 0].max()))
    s = np.clip(np.asarray(x, float) / (q[..., 0] + off), -.999, .999)
    return np.arcsin(np.sign(s) * np.abs(s) ** (2.25 / 2))


def torso_w(P):
    """和风衣衣身同一套分法（不含手臂那份），里外两层一起动。"""
    J = T.cardigan.REF.joints
    x, z = P[:, 0], P[:, 2]
    up = np.stack([step(z, J[k][2] * 100 - r, J[k][2] * 100 + r) for k, r in (("Spine", 6), ("Spine1", 5), ("Spine2", 5))], -1)
    sh = up[:, 2] * step(np.abs(x), 3.5, 11.0) * step(z, 117, 128)
    nk = .8 * step(z, 134.5, 138.5)
    w = {"Hips": 1 - up[:, 0], "Spine": up[:, 0] - up[:, 1], "Spine1": up[:, 1] - up[:, 2], "Spine2": (up[:, 2] - sh) * (1 - nk), "Neck": (up[:, 2] - sh) * nk}
    w["LeftShoulder"], w["RightShoulder"] = sh * (x >= 0), sh * (x < 0)
    return T.few(w)


# ---- 马甲 ----------------------------------------------------------------------------------------------
# 前边：(x, z)，下摆的尖 -> 斜着上去 -> 直边 -> V 领口 -> 肩。under 是压在底下的右片（照左片的写法）
OVER = np.array([[2.9, 96.3], [-3.0, 104.4], [-3.1, 114.9], [.1, 122.3], [2.9, 127.0], [5.2, 131.5], [6.3, 134.8]])
UNDER = np.array([[2.5, 96.5], [-1.6, 103.4], [-2.6, 114.9], [.1, 122.3], [2.9, 127.0], [5.2, 131.5], [6.3, 134.8]])
KEYS = np.array([0, .21, .483, .675, .797, .914, 1.0])


def panel(st, edge, front):
    """半片马甲：行从下摆到上沿，列从前边绕到后中。"""
    v = np.sort(np.unique(np.concatenate([KEYS, np.linspace(0, KEYS[1], 5), np.linspace(KEYS[1], KEYS[2], 7), np.linspace(KEYS[2], KEYS[3], 6), np.linspace(KEYS[3], 1, 8)])))
    u = np.array([0, .02, .06, .12, .19, .27, .36, .46, .56, .66, .76, .88, 1.0])
    ze = np.interp(v, KEYS, edge[:, 1])
    xe = np.interp(v, KEYS, edge[:, 0])
    off = lambda z, a=0.: 1.0 + (min(st.low, 1.45) - 1.0) * step(z, 104, 97.5) + max(st.low - 1.45, 0) * step(z, 105, 96.8) * step(np.abs(a), 1.5, .95) - .25 * step(z, 124, 133)
    th = np.array([turn(x, z, off(z)) for x, z in zip(xe, ze)])
    side = np.linspace(0, 1, 40)
    zt = lambda a: np.interp(np.degrees(a), [0, 28, 44, 58, 70, 85, 180], [134.8, 134.4, 133.2, 129.0, 124.0, 121.0, 121.0])
    zl = lambda a: np.interp(np.degrees(a), [0, 16, 50, 80, 120, 180], [96.3, 96.4, 97.6, 98.6, 98.8, 98.6])
    G = np.zeros((len(v), len(u), 3))
    for i in range(len(v)):
        for j in range(len(u)):
            a = th[i] + (np.pi - th[i]) * u[j]
            z = ze[i] * (1 - step(u[j], 0, .10)) + (zl(a) + (zt(a) - zl(a)) * v[i]) * step(u[j], 0, .10)
            x = 0 if j == len(u) - 1 else None
            G[i, j] = torso(a, z, off(z, a) + (front if front else 0) * step(torso(a, z, 1.0)[0], 9, 4))
            if x is not None:
                G[i, j, 0] = 0
    N = unit(np.cross(np.gradient(G, axis=1), np.gradient(G, axis=0)))
    c = np.array([0, .5, 0])
    N *= np.sign((N * (G - c) * [1, 1, 0]).sum(-1, keepdims=True))
    N[:, -1] = 0, 1, 0
    a, b = T.lengths(G, 6)
    m = T.sheet(G, dict(a=-a, b=b), None, N=N)
    m.w = torso_w(m.P)
    if not T.outward(m):
        T.flipped(m)
    m.a["de"] = cKDTree(along(G[:, 0], np.linspace(0, 1, 900))).query(m.P)[0]
    m.a["dh"] = cKDTree(along(G[0], np.linspace(0, 1, 900))).query(m.P)[0]
    return m, G


def border(m, G, inner=1.6):
    """前边、下摆的厚度和翻进去的一条。"""
    idx = np.arange(len(m.P)).reshape(G.shape[:2])
    ring = np.concatenate([idx[::-1, 0], idx[0, 1:]])
    q = m.pick(ring)
    t = unit(np.gradient(q.P, axis=0))
    k = G.shape[0]
    o = np.concatenate([unit(G[::-1, 0] - G[::-1, 2]), unit(G[0, 1:] - G[2, 1:])])
    o[k - 1] = unit(o[k - 1] + unit(G[0, 0] - G[2, 0]))
    n = len(ring)
    rows = [q.P, q.P + o * .05 - q.N * .16, q.P - q.N * .34, q.P - o * inner - q.N * .40]
    M = Mesh(np.concatenate(rows), np.concatenate([q.N + o * .6, o, -q.N + o * .4, -q.N]), [[i * n + j, i * n + j + 1, (i + 1) * n + j + 1, (i + 1) * n + j] for i in range(3) for j in range(n - 1)],
             dict(a=np.tile(arc(q.P), 4), b=np.repeat([0, .2, .5, 2.0], n)), {b_: np.tile(x, 4) for b_, x in q.w.items()})
    m.N[ring] = unit(m.N[ring] + o * .3)
    return M if T.outward(M) else T.flipped(M)


def above(p, q, x, z):
    """点在直线 pq 上方多远。"""
    d = unit(np.array(q, float) - p)
    n = np.array([-d[1], d[0]]) * np.sign(d[0])
    return (x - p[0]) * n[0] + (z - p[1]) * n[1]


def vest(st, suit, metal):
    out = {}
    for name, edge, front, sides in (("over", OVER, .38, (1,)), ("under", UNDER, 0., (-1,))):
        m, G = panel(st, edge, front)
        suit.add(m, "vest_" + name, sides=sides, brush=paint_vest, under=name == "under")
        suit.add(border(m, G), "vest_rim", sides=sides, brush=paint_dim, k=.6)
        x, z = m.P[:, 0], m.P[:, 2]
        front_ = m.P[:, 1] < 0
        # 驳头：下边从直边上端斜到领尖，上边是缺口
        f = np.minimum(above([-3.1, 114.9], [7.4, 124.7], x, z), above([7.4, 124.7], [2.2, 129.8], x, z) * -1)
        lap = m.cut(np.where(front_, f, -9))
        lap.a["dl"] = np.minimum(above([-3.1, 114.9], [7.4, 124.7], lap.P[:, 0], lap.P[:, 2]), -above([7.4, 124.7], [2.2, 129.8], lap.P[:, 0], lap.P[:, 2]))
        suit.add(lap.raised(.26), "vest_lapel", sides=sides, brush=paint_vlapel)
        # 缺口上面接着的领子
        f = np.minimum(3.0 - m.a["de"], above([7.4, 124.7], [2.2, 129.8], x, z) - .10)
        col = m.cut(np.where(front_, f, -9))
        suit.add(col.raised(.20), "vest_collar", sides=sides, brush=paint_vlapel, collar=True)
        out[name] = Ride(m)
    pts = dict(over=((5.6, 119.6), (4.9, 114.2), (4.9, 109.3), (5.5, 103.9), (-1.6, 114.0), (-1.7, 109.3), (-1.7, 104.9)), under=((3.9, 119.6),))
    for k, q in pts.items():
        for x, z in q:
            h = out[k].ray([x, -40, z], [0, 1, 0])
            metal.append((1 if k == "over" else -1, T.stud(h[0], h[1], .60, h[2])))
    return out


# ---- 衬衫、领带、徽章 --------------------------------------------------------------------------------------
def shirt(st, suit):
    zs, xs = np.linspace(116.5, 136.2, 14), np.linspace(0, 1, 8)
    G = np.zeros((len(zs), len(xs), 3))
    for i, z in enumerate(zs):
        a = turn(np.interp(z, [116.5, 130, 134, 136.2], [8.5, 9.0, 6.6, 5.4]), z, .35)
        G[i] = torso(a * xs, z, .35)
    G[:, 0, 0] = 0
    a, b = T.lengths(G, 0)
    m = T.sheet(G, dict(a=a, b=b))
    m.w = torso_w(m.P)
    m.N[np.arange(len(zs)) * len(xs)] = unit(m.N[np.arange(len(zs)) * len(xs)] * [0, 1, 1])
    if not T.outward(m) or m.N[len(xs) * 5 + 2, 1] > 0:
        T.flipped(m)
    if m.N[len(xs) * 5 + 2, 1] > 0:
        m.N *= -1
    suit.add(m, "shirt", brush=paint_shirt)
    # 领子：借衬衫的翻领做法，前面合拢、领尖往两边撇
    S = T.own("shirt")
    S.SEAM = ((0, 8.2, 136.2), (3.0, 7.4, 136.5), (4.85, 4.7, 136.5), (5.05, 2.0, 136.1), (4.5, -.5, 135.3), (2.9, -2.9, 134.0), (.45, -4.1, 133.2))
    S.ROLL = ((0, 7.4, 140.0), (2.5, 6.6, 139.9), (4.15, 4.2, 139.6), (4.45, 1.5, 138.9), (4.05, -1.2, 137.7), (2.7, -3.6, 136.0), (.75, -4.9, 134.9))
    S.EDGE = ((0, 10.1, 135.7), (3.5, 9.3, 135.9), (6.0, 6.6, 136.1), (6.9, 3.2, 136.0), (6.8, .1, 135.1), (6.1, -3.6, 133.4), (4.0, -7.0, 131.4))
    S.EDGE = st.edge or S.EDGE
    F = S.Form(BODY)
    zz = np.linspace(128, 141, 14)
    th = np.linspace(0, 2 * np.pi, 25)[:-1]
    ref = np.concatenate([BODY.neck_at(th, np.full(24, z * .01)) * 100 for z in zz])
    w = torso_w(ref)
    keys = list(w)
    sh = SimpleNamespace(st=S.Style(), F=F, b=BODY, v=ref, w=np.stack([w[k] for k in keys], 1))
    v, f, uv, back, W, _ = S._collar(sh, .26)
    m = Mesh(v, None, f, dict(a=uv[:, 0], b=uv[:, 1], back=np.asarray(back, float)), T.few({k: W[:, i] for i, k in enumerate(keys)}))
    import parts as PT
    m.N = PT.normals(v, f)
    m.a["edge"] = -uv[:, 1]
    under = np.array([m.a["back"][q].min() > .5 for q in m.F])      # 领面和领里纸样重叠，各画一格
    suit.add(m.take(~under), "collar", sides=(1,), brush=paint_scollar)
    suit.add(m.take(under), "collar_in", sides=(1,), brush=paint_scollar)
    return F


def tie(st, suit, ride):
    """领带：上宽下窄的结，底下一片掖进马甲。中间鼓、两边薄。"""
    y0 = lambda z: float(torso(0., z, 0)[1])
    def loft(rows, name, back):
        """rows: (z, 半宽, 离胸口多远, 鼓多少)"""
        s = np.array([-1, -.96, -.6, 0, .6, .96, 1])
        G = np.array([[[x * w, y0(z) - o - b * np.sqrt(max(0, 1 - (x * .98) ** 2)) + (.25 if abs(x) == 1 else 0), z] for x in s] for z, w, o, b in rows])
        a, b = T.lengths(G, 3)
        m = T.sheet(G, dict(a=a, b=b, s=np.tile(s, (len(rows), 1)), v=np.repeat(np.linspace(0, 1, len(rows))[:, None], len(s), 1)))
        if m.N[len(s) + 3, 1] > 0:
            m.N *= -1
        if not T.outward(m):
            T.flipped(m)
        m.w = torso_w(np.concatenate([m.P[:, :1] * 0, m.P[:, 1:]], 1))
        m.w = {k: x for k, x in m.w.items() if x.any()}
        suit.add(m, name, sides=(1,), brush=paint_tie, knot=name == "knot")
    loft([(119.5, 2.15, .75, .3), (123.0, 2.15, .80, .4), (126.5, 1.85, .85, .45), (129.4, 1.4, .8, .5), (131.2, 1.05, .75, .5), (132.2, .95, .7, .5)], "blade", 0)
    loft([(131.2, .75, .95, .3), (131.5, 1.15, 1.0, .75), (132.6, 1.55, 1.0, .95), (133.8, 2.0, .85, .95), (134.7, 2.2, .6, .7), (135.0, 2.0, .3, .3)], "knot", 0)


def badge(st, ride, neon, icon):
    """左胸的荧光徽章：圆角方片，四周一圈亮边，中间是个浅色的框。"""
    h = ride.ray([5.4, -40, 128.4], [0, 1, 0])
    n = unit(h[1] + [0, -.8, 0])
    x = unit(np.cross([0, 0, 1.], n))
    y = np.cross(n, x)
    c = h[0] + n * .62

    def slab(r, z0, z1, k=.28):
        q = []
        for sx, sy, a0 in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)):
            for a in (a0 + 10, a0 + 80):
                q.append([sx * r * (1 - k) + k * r * np.cos(np.radians(a)), sy * r * (1 - k) + k * r * np.sin(np.radians(a))])
        q = np.array(q)
        o = unit(q)
        L = [(1, z0), (1, z1 - .06), (.94, z1)]
        G = np.array([[c + (p * k_)[0] * x + (p * k_)[1] * y + n * z for p in q] for k_, z in L])
        M = np.array([[unit(d[0] * x + d[1] * y + n * e) for d in o] for e in (0, .4, 1.6)])
        m = T.sheet(G, close=True, N=M)
        m.F.append(list(range(16, 24)))
        if not T.outward(m):
            T.flipped(m)
        f = m.F[-1]
        if np.cross(m.P[f[1]] - m.P[f[0]], m.P[f[2]] - m.P[f[0]]) @ n < 0:
            m.F[-1] = f[::-1]
        loc = np.concatenate([q * k_ for k_, _ in L]) / r
        m.a = dict(a=loc[:, 0], b=loc[:, 1])
        m.w = {k_: np.full(len(m.P), v) for k_, v in h[2].items()}
        return m
    icon.append(slab(1.12, -.35, .22))


# ---- 半指手套 -------------------------------------------------------------------------------------------
def gloves(st, suit, metal):
    """照手的网格垫高一层，手指留到第一节，权重和手一样，握拳也贴着。"""
    hand = HD.build(BODY, hand=HD.Hand(**dict(st.hand)), neck=False, nails=False)[0]
    J = {k: np.array(v) * 100 for k, v in HD.joints(hand=HD.Hand(**dict(st.hand)), b=BODY).items()}
    P = hand.v * 100
    field, tip = np.full(len(P), 9.), np.full(len(P), 9.)
    best = np.full(len(P), 1e9)
    for n, stop in (("Thumb", .72), ("Index", .86), ("Middle", .86), ("Ring", .86), ("Pinky", .84)):
        a, b = (J[n + "1"], J[n + "2"]) if n != "Thumb" else (J["Thumb2"], J["Thumb3"])
        end = J[n + "4"]
        d = unit(b - a)
        t = (P - a) @ d
        L = np.linalg.norm(b - a)
        far = np.linalg.norm(P - (a + np.clip(t, 0, np.linalg.norm(end - a))[:, None] * d), axis=1)
        k = far < best
        best = np.where(k, far, best)
        field = np.where(k, stop * L - t, field)
    U = hand.uv * HD.ATLAS
    m = Mesh(P, hand.normals if hand.normals is not None else None, hand.f, dict(a=U[:, 0], b=U[:, 1], end=np.minimum(field, 9)), dict(hand.bones))
    import parts as PT
    geo = PT.normals(P, hand.f)
    m.N = geo
    x0 = P[:, 0].min()
    wrist = max(x0 + .3, 49.3)
    m.a["wr"] = P[:, 0] - wrist
    q = m.cut(m.a["end"]).cut
    q = m.cut(m.a["end"])
    q = q.cut(q.a["wr"])
    q = q.raised(.13)
    q.a["ph"] = np.arctan2(q.P[:, 2] - 128.5, -(q.P[:, 1] - 2.0))
    suit.add(q, "glove", brush=paint_glove)
    # 手腕上的扣带
    k = m.cut(1.05 - np.abs(m.a["wr"] - 1.9))
    k.a["across"], k.a["half"] = k.a["wr"] - 1.9, np.full(len(k.P), 1.05)
    k = k.raised(.34)
    suit.add(k, "glove", brush=None, same=True, over=True)
    r = Ride(k)
    h = r.near([wrist + 1.9, 2.0, 140])
    metal.append((0, T.buckle(h[0] + h[1] * .08, np.array([0, 1., 0]), h[1], 2.5, 1.6, h[2], .28)))
    return wrist


# ---- 组装 ----------------------------------------------------------------------------------------------
@lru_cache(4)
def design(st):
    suit = Suit("bp_vest", 1024, 40, ink_color=st.ink)
    white = Suit("bp_shirt", 512, 40, ink_color="#4A475E")
    glove = Suit("bp_glove", 512, 40, ink=.0008, ink_color=st.ink)
    metal, neon, icon = [], [], []
    ride = vest(st, suit, metal)
    shirt(st, white)
    tie(st, suit, None)
    badge(st, ride["over"], neon, icon)
    gm = []
    gloves(st, glove, gm)
    return suit, white, glove, metal, icon, gm


def _hard(ms, mat, part, ink, ink_color):
    s = Suit(mat, 64, 6., ink, ink_color, part)
    for side, m in ms:
        m = m.copy()
        m.a["a"] = m.a["b"] = np.zeros(len(m.P))
        s.add(m, "c", sides=(side,) if side else (1, -1))
    return s


def _still(suit):
    """手的部件本来就在 T 姿里做，不用倒回去。"""
    was, T.unpose = T.unpose, lambda m: (m.P, m.N)
    try:
        return suit.parts()
    finally:
        T.unpose = was


def build(st=None):
    st = st or FEMALE
    suit, white, glove, metal, icon, gm = design(st)
    m = _hard(metal, "bp_metal", "bp_vest_metal", .0006, "#1D1B22").parts()
    g = _still(_hard(gm, "bp_metal", "bp_glove_metal", .0005, "#1D1B22"))
    for p in (m, g):
        p.uv = np.full((len(p.v), 2), .5)
    s = Suit("bp_badge", 128, 50, .0007, "#0F3D2A")
    for q in icon:
        s.add(q, "c", sides=(1,))
    b = s.parts()
    q = icon[0]
    b.uv = np.clip(np.stack([q.a["a"], q.a["b"]], 1) * .5 + .5, 0, 1)
    return [suit.parts(), white.parts(), _still(glove), m, g, b]


def mats(tex, st=None):
    st = st or FEMALE
    suit, white, glove, *_ = design(st)
    im = Image.new("RGB", (512, 512), "#17C877")
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((22, 22, 490, 490), 90, outline="#7DFFC4", width=26)
    d.rounded_rectangle((120, 96, 392, 416), 40, fill="#D9FFEE")
    d.rounded_rectangle((176, 150, 336, 236), 22, fill="#17C877")
    d.rounded_rectangle((176, 286, 336, 330), 16, fill="#17C877")
    im.resize((128, 128), Image.LANCZOS).save(tex + "/bp_badge.png")
    return {"bp_vest": Mat("#FFFFFF", st.shade, suit.paint(tex + "/bp_vest.png", dict(main=st.vest, light=st.vest_light, deep=st.vest_deep, line=st.line))),
            "bp_shirt": Mat("#FFFFFF", st.shirt_shade, white.paint(tex + "/bp_shirt.png", dict(main=st.shirt, light="#FFFFFF", deep=st.shirt_deep, line=st.shirt_line))),
            "bp_glove": Mat("#FFFFFF", st.shade, glove.paint(tex + "/bp_glove.png", dict(main=st.glove, light=st.glove_light, deep="#17161C", line="#0C0B10")), kind="leather"),
            "bp_badge": Mat("#FFFFFF", "#FFFFFF", tex + "/bp_badge.png", kind="flat")}


# ---- 贴图 ----------------------------------------------------------------------------------------------
def paint_vest(I, A, under=False):
    X, Z = A["x"], A["z"]
    front = A["y"] < 2
    T.patches(I, X, Z, 31, 9, .10, (7, 15))
    # 驳头压下来的影子
    d = -above([-3.1, 114.9], [7.4, 124.7], X, Z)
    I.cover(front * .55 * step(d, 1.2, .1) * (d > -.2) * step(X, 8.6, 7.6))
    # 腰省和公主线
    for c, k in ((8.6, .75),):
        e = X - (c + .012 * (Z - 108) ** 2 * .55 - .03 * (Z - 108))
        T.seam(I, np.where(front & (Z < 121), e, 9), k, .28)
    for n in (((9.6, 113, .05, .2, .1), (7.0, 109.4, .22, 1.3, .55), (2.6, 107.4, .06, .4, .2)), ((9.8, 108.8, .05, .2, .1), (7.2, 106.0, .2, 1.0, .5), (3.8, 105.2, .06, .3, .2)),
              ((8.0, 118.0, .05, .2, .1), (6.6, 114.5, .2, 1.0, .4), (3.0, 112.0, .05, .3, .2)), ((9.8, 103.6, .05, .2, .1), (8.8, 100.0, .2, 1.1, .5), (8.6, 97.0, .1, .8, .4))):
        slash(I, X, Z, n, 1, line=.3)
    I.draw(A["de"] - .55, .04, .6), I.draw(np.where(A["de"] > .55, A["dh"] - .55, 9), .04, .5)
    I.add(.5, step(A["de"], .2, .04))
    I.cover(.40 * step(X, 8.5, 12))
    if under:
        I.cover(.8 * step(X, 1.2, -.6) * (Z < 122) * (Z > 100))
    # 扣眼
    for x, z in (((5.6, 119.6), (4.9, 114.2), (4.9, 109.3), (5.5, 103.9), (-1.6, 114.0), (-1.7, 109.3), (-1.7, 104.9)) if not under else ((3.9, 119.6),)):
        I.cover(front * .6 * step(np.hypot(X - x - .15, Z - z + .28), .95, .62))


def paint_vlapel(I, A, collar=False):
    I.add(.35, I.a * 0 + 1)
    X, Z = A["x"], A["z"]
    T.patches(I, X, Z, 13, 2, .10, (5, 9))
    e = A["dl"] if not collar else 3.0 - A["de"]
    I.draw(e - .45, .035, .55), I.add(.5, step(e, .22, .04))
    I.add(.4, step(A["de"], .25, .05)), I.cover(.35 * step(np.abs(A["de"] - .45), .3, .05))


def paint_dim(I, A):
    I.cover(I.a * 0 + .5)


def paint_shirt(I, A):
    X, Z = A["x"], A["z"]
    I.draw(np.abs(X - 1.6), .035, .5), I.cover(.22 * step(X, 1.6, 1.4) * step(X, .2, 1.4))
    I.cover(.75 * step(X, 3.2, 2.6) * step(Z, 134, 130) * .6)          # 领带的影子
    I.cover(.8 * step(Z, 131.4, 132.4))
    for n in (((3.4, 131.5, .05, .1, .2), (4.4, 128.0, .15, .8, .6), (3.6, 124.2, .05, .3, .4)), ((6.2, 131.0, .05, .2, .2), (6.0, 128.0, .15, .8, .5), (4.6, 125.0, .05, .3, .3)), ((2.7, 127.5, .05, .1, .2), (3.2, 124.5, .12, .5, .5), (2.4, 121.0, .05, .3, .4))):
        slash(I, X, Z, n, 1, lit=.0)


def paint_scollar(I, A):
    e = A["edge"]
    I.cover(.75 * step(A["back"], .3, .7))
    m = e.max()
    I.draw(np.where(A["back"] < .5, m - e - .45, 9), .03, .55)


def paint_tie(I, A, knot=False):
    s, v = A["s"], A["v"]
    c = dict(main=FEMALE.tie, light=FEMALE.tie_light, deep="#121116", line="#0B0A0E")
    I.add(.85, np.exp(-((s + .38 - .15 * v) / .16) ** 2) * step(np.abs(v - .5), .5, .3))
    I.cover(.65 * step(s, .30, .62))
    if knot:
        slash(I, s * 1.6, v * 3.6, ((-.6, 3.2, .05, .1, .2), (0, 1.8, .06, .3, .7), (.1, .3, .04, .1, .4)), 1, line=.6)
        I.cover(.7 * step(v, .22, .02))
    else:
        I.cover(.85 * step(v, .80, .98))
        slash(I, s * 1.8, v * 12.5, ((.1, 11.5, .04, .1, .3), (.25, 8.5, .08, .5, .7), (-.1, 4.5, .04, .1, .2)), -1, line=.5)
    return c


def paint_glove(I, A):
    I.draw(A["end"] - .38, .045, .8), I.add(.6, step(A["end"], .20, .02))
    I.draw(A["wr"] - .35, .045, .7), I.draw(A["wr"] - 3.3, .05, .85), I.add(.4, T.cardigan.bump(A["wr"] - 3.5, .06, .05))
    up = np.asarray(A["n"][..., 2], float)
    d = np.hypot((A["wr"] - 6.6) / 1.4, (A["y"] - 1.2) / 2.1)
    I.draw(np.where(up > .3, (d - 1) * 1.6, 9), .05, .8), I.add(.35, (up > .3) * step(d, 1, .92))
    I.add(.5, step(up, .85, .95) * step(np.abs(A["wr"] - 8.6), 1.0, .3))
    I.cover(.40 * step(up, -.2, -.6))
    x = A["wr"] - 1.9
    I.add(.3, (np.abs(x) < 1.05) * np.exp(-((x - .3) / .35) ** 2)), I.draw(np.abs(x) - 1.05, .05, 1.), I.draw(np.abs(x) - .78, .03, .6)
