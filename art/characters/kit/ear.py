"""耳朵：一张极坐标网格，从耳甲腔中间一圈圈往外走到耳轮，再翻到背后埋进头里。前半边贴着脸长，没有接缝。

局部坐标（厘米）：a 朝后、b 朝上、c 朝外。build(b, st=脸的 Style, ear=Ear()) -> [ear_L, ear_R]。
材质用脸的 face_skin；贴图画在脸皮贴图左下、右下两个空角（paint，由 face.paint_skin 调用），两只耳朵共用。
"""
from dataclasses import dataclass

import numpy as np
from scipy.interpolate import CubicSpline
from scipy.spatial import cKDTree

import head as H

CHIN = 1.409
MID = np.array([-.22, -.12])           # 耳甲腔中心
# 外轮廓 (a, b)，从耳垂前面起逆时针（从左耳外侧看：先往后、再往上）
RIM = np.array([(-.92, -1.84), (-.70, -2.24), (-.24, -2.43), (.28, -2.22), (.74, -1.52), (1.08, -.60), (1.33, .38), (1.41, 1.24), (1.18, 1.96), (.64, 2.42),
                (-.02, 2.50), (-.62, 2.24), (-1.04, 1.66), (-1.28, .95), (-1.40, .2), (-1.34, -.45), (-1.12, -1.2)])
RHO = (0, .20, .40, .53, .63, .72, .80, .87, .94, 1.0)
# 每一圈多高（厘米）。耳轮和耳垂那半边从耳朵的平面量，耳屏和耳轮脚那半边从脸的表面量
PROFILE = {
    "helix": (-.44, -.44, -.36, -.02, .16, .13, .03, .09, .21, .13),
    "lobe": (-.44, -.42, -.24, .06, .16, .15, .15, .17, .16, .03),
    "tragus": (.07, .08, .17, .19, .17, .14, .10, .05, -.02, -.16),
    "crus": (.07, .07, .08, .08, .10, .15, .22, .23, .12, -.16),
}
# 角度（度，0 朝后、90 朝上）上哪一段占多少
SPAN = {"helix": ((-62, 122), 26), "crus": ((122, 160), 22), "tragus": ((160, 222), 24), "lobe": ((222, 298), 26)}
BACK = ((.99, -.13), (.80, -.32), (.52, -.80))                                 # 背面三圈：(多大, 比外缘低多少)


@dataclass
class Ear:
    at: tuple = (6.74, -1.0, 6.62)      # 耳甲腔口的中心 (x, d, z)，厘米；整只耳朵的中心在 x 7.3 左右
    tilt: float = 10                    # 往后倒
    flare: float = 25                   # 后缘往外张
    lean: float = 19                    # 上面往外、耳垂往里，跟着头侧的斜度
    size: float = 1.0
    wide: float = 1.0                   # 前后再放宽多少
    relief: float = 1.0
    seg: int = 30


def _wrap(a):
    return (a + 180) % 360 - 180


def _span(phi):
    """每个角度四段剖面的权重 (4, n)。"""
    w = np.array([np.clip(.5 - (np.abs(_wrap(phi - (a + b) / 2)) - (b - a) / 2) / s, 0, 1) for (a, b), s in (SPAN[k] for k in PROFILE)])
    w = w * w * (3 - 2 * w)
    return w / w.sum(0)


def outline(phi):
    """外轮廓到耳甲腔中心的距离。"""
    q = RIM - MID
    t, r = np.degrees(np.arctan2(q[:, 1], q[:, 0])), np.hypot(*q.T)
    o = np.argsort(t)
    t, r = t[o], r[o]
    return CubicSpline(np.append(t, t[0] + 360), np.append(r, r[0]), bc_type="periodic")(t[0] + (phi - t[0]) % 360)


def _angles(n):
    """按轮廓弧长分的角度：弯得急的地方密，埋进脸里的前缘稀。"""
    p = np.linspace(-180, 180, 1441)
    r = outline(p)
    q = np.stack([r * np.cos(np.radians(p)), r * np.sin(np.radians(p))], -1)
    t = np.unwrap(np.arctan2(*np.gradient(q, axis=0).T[::-1]))
    s = np.linalg.norm(np.diff(q, axis=0), axis=1) + .55 * np.abs(np.diff(t))
    s *= 1 - .45 * _span(p)[2][1:]
    s = np.concatenate([[0], np.cumsum(s)])
    return np.interp(np.arange(n) / n * s[-1], s, p)


def grid(e):
    """局部坐标的点 (n,3)、面、每点的 (rho, phi, 背面吗)。"""
    n = e.seg
    phi = _angles(n)
    R, w = outline(phi), _span(phi)
    prof = np.array([PROFILE["helix"], PROFILE["lobe"]])
    share = np.stack([w[0], w[1] + w[2] + w[3]])                                 # 前半边先按耳垂的高低摆着，shape 里再贴到脸上
    d = np.stack([np.cos(np.radians(phi)), np.sin(np.radians(phi))], -1)
    P, tag = [np.array([[*MID, PROFILE["helix"][0]]])], [(0, 0, 0)]
    for i, rho in enumerate(RHO[1:], 1):
        P.append(np.column_stack([MID + d * (R * rho)[:, None], prof[:, i] @ share]))
        tag += [(rho, a, 0) for a in phi]
    edge = P[-1][:, 2]
    for rho, low in BACK:
        P.append(np.column_stack([MID + d * (R * rho)[:, None], edge + low]))
        tag += [(rho, a, 1) for a in phi]
    F = [[0, 1 + k, 1 + (k + 1) % n] for k in range(n)]
    for i in range(len(P) - 2):
        A, B = 1 + i * n, 1 + (i + 1) * n
        F += [[A + k, B + k, B + (k + 1) % n, A + (k + 1) % n] for k in range(n)]
    P = np.concatenate(P)
    P[:, 2] *= e.relief
    return P * [e.size * e.wide, e.size, e.size], F, np.array(tag, float)


def axes(e):
    """局部轴在头的坐标 (x, d, z) 里的方向：a 朝后、b 朝上、c 朝外。左耳。"""
    f, t, l = np.radians(e.flare), np.radians(e.tilt), np.radians(e.lean)
    back, up, out = np.array([np.sin(f), -np.cos(f), 0]), np.array([0, 0, 1.0]), np.array([np.cos(f), np.sin(f), 0])
    up, out = np.cos(l) * up + np.sin(l) * out, np.cos(l) * out - np.sin(l) * up
    return np.stack([np.cos(t) * back - np.sin(t) * up, np.cos(t) * up + np.sin(t) * back, out])


def lobe(e=None):
    """左耳耳垂外面，耳钉的位置 (x, d, z)。"""
    e = e or Ear()
    return np.array(e.at) + np.array([-.025 * e.size * e.wide, -1.855 * e.size, .542 * e.size]) @ axes(e)


class Side:
    """头的侧面：(d, z) -> x，和那里的明暗法线。"""

    def __init__(self, face):
        h = H.build(face)
        S = h["surface"]
        t, r = np.meshgrid(np.arange(55, 141, 1.5), np.linspace(-.5, 12, 160), indexing="ij")
        p = S.base(t.ravel(), r.ravel())
        self.t, self.x = cKDTree(p[:, 1:]), p[:, 0]
        k = np.where((h["th"][:, 0] > 50) & (h["th"][:, 0] < 145))[0]
        self.v, self.n = cKDTree(h["p"][k][:, 1:]), H.shading(h)[k]

    def at(self, dz):
        d, i = self.t.query(dz, k=4)
        w = 1 / (d ** 2 + 1e-3)
        return (self.x[i] * w).sum(1) / w.sum(1)

    def normal(self, dz):
        d, i = self.v.query(dz, k=6)
        w = 1 / (d ** 2 + .02)
        n = (self.n[i] * w[..., None]).sum(1)
        return n / np.linalg.norm(n, axis=1, keepdims=True)


def shape(e, face):
    """左耳：(点 (x,d,z) 厘米, 面, 明暗法线, 标签)。"""
    L, F, tag = grid(e)
    A = axes(e)
    p = np.array(e.at) + L @ A
    side = Side(face)
    x = side.at(p[:, 1:])
    rho, phi, back = tag.T
    W = _span(phi)
    front = W[2] + W[3]
    face_on, k = back == 0, back > 0
    # 前半边从脸的表面长出来，外缘埋进去；耳甲腔的底不能低过脸皮
    lift = W[2] * np.interp(rho, RHO, PROFILE["tragus"]) + W[3] * np.interp(rho, RHO, PROFILE["crus"])
    m = front * H._step(.18, .53, rho)
    p[:, 0] = np.where(face_on, p[:, 0] * (1 - m) + (x + lift / np.maximum(front, 1e-6)) * m, p[:, 0])
    low = x + .07
    p[:, 0] = np.where(face_on & (rho < .60), low + np.logaddexp(0, (p[:, 0] - low) / .05) * .05, p[:, 0])
    # 背面的根埋进头里；前缘的背面全藏起来
    p[k, 0] = np.where(rho[k] < .7, np.minimum(p[k, 0], x[k] - .35), p[k, 0])
    p[k, 0] = p[k, 0] * (1 - front[k]) + np.minimum(p[k, 0], x[k] - .45) * front[k]
    # 明暗法线不跟着起伏走：正面当一片朝外的薄片，边上往外转，翻到背后接着转过去；贴着脸的前缘用脸的法线
    r = np.radians(phi)
    rad = np.cos(r)[:, None] * A[0] + np.sin(r)[:, None] * A[1]
    turn = np.radians(np.where(k, np.interp(rho, [.52, .80, .99], [150, 150, 95]), 34 * rho ** 3))[:, None]
    n = np.cos(turn) * A[2] + np.sin(turn) * rad
    m = (H._step(.45, .85, rho) * front)[:, None]
    n = n * (1 - m) + side.normal(p[:, 1:]) * m
    return p, F, n / np.linalg.norm(n, axis=1, keepdims=True), tag


# ---- 贴图 --------------------------------------------------------------------------------------------
BOX = (-1.40, 1.75, -2.75, 2.80)                                               # 贴图里每只耳朵占的局部范围 a0 a1 b0 b1（厘米）


def _place(k, flip):
    """局部 (a,b) -> uv：正面在左下角，背面翻过来放右下角。k 是脸皮贴图每厘米多少 u；贴图宽是高的两倍。"""
    m = .006
    if flip:
        return lambda a, b: np.stack([1 - m - (a - BOX[0]) * k, 2 * m + (b - BOX[2]) * 2 * k], -1)
    return lambda a, b: np.stack([m + (a - BOX[0]) * k, 2 * m + (b - BOX[2]) * 2 * k], -1)


def build(b=None, st=None, ear=None):
    import face as FC
    import parts as PT
    st = st or FC.Style()
    e = ear or Ear(**st.ear)
    p, F, n, tag = shape(e, st.face)
    L = grid(Ear(seg=e.seg))[0]
    k = FC.density(st)
    w = _span(tag[:, 1])
    edge = np.where((w[2] + w[3] > .5) | ((tag[:, 0] < .6) & (tag[:, 2] == 0)), 0, 1.0)
    # 正面背面在外缘分成两片贴图
    m = 1 + (len(RHO) - 2) * e.seg                                               # 外缘那一圈的起点
    cut = 1 + (len(RHO) - 1) * e.seg
    v = np.concatenate([p, p[m:m + e.seg]])
    nn = np.concatenate([n, n[m:m + e.seg]])
    move = {m + i: len(p) + i for i in range(e.seg)}
    f2 = [[move.get(i, i) for i in q] if max(q) >= cut else q for q in F]
    uv = np.concatenate([_place(k, False)(L[:cut, 0], L[:cut, 1]), _place(k, True)(L[cut:, 0], L[cut:, 1]), _place(k, True)(L[m:cut, 0], L[m:cut, 1])])
    out = []
    for s, name in ((1, "ear_L"), (-1, "ear_R")):
        q = PT.Part(name, H.world(v * [s, 1, 1], CHIN), f2 if s > 0 else [g[::-1] for g in f2], "face_skin", uv.copy(), .0007, st.ink, bones={"Head": np.ones(len(v))})
        q.normals = np.stack([s * nn[:, 0], -nn[:, 1], nn[:, 2]], -1)
        q.thin = np.append(edge, edge[m:m + e.seg])                              # 前半圈贴着脸长，描边会从皮肤里漏出来
        out.append(q)
    return out


def mats(texdir, st=None):
    """耳朵没有自己的材质，单独看它时借脸的。"""
    import face as FC
    return {"face_skin": FC.mats(texdir, st)["face_skin"]}


# 画线用的曲线，角度 -> 离中心多远（外轮廓的几成）
HOLE = [(-90, .43), (-60, .455), (-30, .47), (0, .475), (30, .485), (60, .48), (90, .45), (115, .41), (138, .37), (158, .33), (178, .245), (200, .225), (220, .29), (242, .42), (256, .45)]
FOLD = [(-62, .76), (-40, .785), (0, .80), (45, .81), (90, .80), (122, .75), (150, .60), (170, .50)]


def _curve(q, phi, ring=True):
    t, r = np.array(q, float).T
    if not ring:
        return CubicSpline(t, r)(np.clip(phi, t[0], t[-1]))
    return CubicSpline(np.append(t, t[0] + 360), np.append(r, r[0]), bc_type="periodic")(t[0] + (phi - t[0]) % 360)


def paint(st, col, k):
    """往脸皮贴图的两个空角画耳朵：耳甲腔填暗面的颜色，耳轮里侧和对耳轮各一道线，边上一点红。col 是 (h,w,3) 的乘色。"""
    h, w = col.shape[:2]
    up, near = H._step, lambda d, half, soft: np.clip((half + soft / 2 - np.abs(d)) / soft, 0, 1)

    def tint(mask, c):
        c = np.array([int(c[i:i + 2], 16) for i in (1, 3, 5)], float) / 255
        col[ys, xs] *= (1 + (c - 1) * np.clip(mask, 0, 1)[..., None]).astype(col.dtype)
    for flip in (False, True):
        q = _place(k, flip)(np.array(BOX[:2]), np.array(BOX[2:]))
        x0, x1 = sorted(int(v) for v in q[:, 0] * w)
        y0, y1 = sorted(int(v) for v in (1 - q[:, 1]) * h)
        ys, xs = slice(max(y0, 0), min(y1, h)), slice(max(x0, 0), min(x1, w))
        Y, X = np.mgrid[ys, xs]
        u, v = (X + .5) / w, 1 - (Y + .5) / h
        a = ((1 - .006 - u) if flip else (u - .006)) / k + BOX[0]
        b = (v - .012) / (2 * k) + BOX[2]
        d = np.hypot(a - MID[0], b - MID[1])
        phi = np.degrees(np.arctan2(b - MID[1], a - MID[0]))
        R = outline(phi)
        rho = d / R
        if flip:
            tint(.45 * up(.86, .50, rho), "#F0CBC2")
            continue
        px = 1 / (k * w)                                                        # 一个像素多少厘米
        helix, lobe, tragus, crus = _span(phi.ravel()).reshape(4, *phi.shape)
        tint(.42 * up(.74, 1.0, rho) * (helix + .85 * lobe), "#F6C3B7")                                              # 耳廓边上的红
        fold = _curve(FOLD, phi, False)
        tint(.60 * up(.60, .66, rho) * up(fold, fold - .05, rho) * up(20, 48, phi) * up(132, 104, phi), "#EFC6BC")   # 三角窝
        tint(.62 * up(fold + .02, fold - .07, rho) * up(-70, -10, phi) * up(168, 120, phi), "#EFC4B8")                  # 耳轮里面整片背着光
        e = (_curve(HOLE, phi) - rho) * R
        tint(.78 * np.clip(e / (2.5 * px) + .5, 0, 1), "#E8B0A3")                                                    # 耳甲腔
        tint(.22 * np.clip(e / (2.5 * px) + .5, 0, 1) * up(.95, .30, np.hypot((a + .62) / 1.0, (b + .22) / 1.25)), "#D3978B")       # 耳道口
        # 线：对耳轮的内沿、耳轮的内沿
        t = up(-85, -20, phi) * up(120, 62, phi)
        tint(.95 * near(e, .012 + .030 * t, 2 * px) * (t > 0), "#A5615A")
        g = (fold - rho) * R
        t = up(-62, 10, phi) * up(166, 112, phi)
        tint(.95 * near(g, .012 + .040 * t, 2 * px) * (t > 0), "#A5615A")
        tint(.45 * np.clip(g / .16, 0, 1) * up(.17, .02, g) * (g > 0) * t, "#EBB9AD")
    return col
