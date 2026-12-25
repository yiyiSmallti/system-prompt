"""草履、草鞋、木屐，连里面的足袋或光脚。一个 Style 就是一双。

    w = closet.outfit(hands={}, zori=dict(st=zori.WEAR["miko"]))

内部用厘米、左脚局部坐标：u 正数朝脚外侧，y 负数朝脚尖，z 朝上，脚中心 u = 0（世界 x = 8.5 厘米）；出口处换成米，镜像出右脚。
脚是一张隐式曲面（负数在里面）：几段椭圆截面和五根脚趾的胶囊顺滑地并在一起，取等值面、减面、再贴回曲面，法线直接用梯度。
脚底的高度和乐福鞋里那只脚一致（前掌 1.8、脚跟 3.4 厘米），换鞋不用抬人。
"""
import os
from dataclasses import dataclass, replace

import numpy as np
from PIL import Image
from scipy.interpolate import CubicSpline, PchipInterpolator
from scipy.ndimage import map_coordinates
from scipy.spatial import cKDTree

import body as B
import legs
import mesh
import parts as PT
import shoes
from parts import Mat, Part

X0 = 8.5
TOP = PchipInterpolator(shoes.SOLE_TOP[:, 0], shoes.SOLE_TOP[:, 1])            # 鞋底上表面，按 y
# 脚掌的横截面：(y, 中心 u, 半宽, 脚背高, 脚底高)
SECTION = np.array([[-13.2, .3, 2.75, 3.35, 1.9], [-12.0, .3, 3.15, 3.80, 1.8], [-10.4, .2, 3.35, 4.40, 1.75], [-8.2, .0, 3.22, 5.30, 1.8], [-5.8, -.1, 2.90, 6.55, 2.2], [-3.4, -.1, 2.68, 8.0, 2.6],
                    [-1.0, .0, 2.60, 9.2, 3.0], [1.5, .0, 2.55, 9.4, 3.2], [4.0, .0, 2.45, 8.6, 3.3]])
# 脚趾：根、关节、趾尖三个球 (u, y, z, 半径)，从大脚趾到小脚趾
TOES = np.array([[[-1.85, -11.2, 3.05, 1.35], [-1.95, -13.2, 3.02, 1.12], [-1.88, -14.75, 2.92, 1.10]],
                 [[.25, -11.6, 3.10, .86], [.22, -13.4, 3.12, .72], [.20, -14.72, 2.62, .74]],
                 [[1.42, -11.4, 3.00, .80], [1.42, -13.0, 3.02, .67], [1.36, -14.18, 2.55, .69]],
                 [[2.46, -10.9, 2.85, .76], [2.48, -12.3, 2.90, .63], [2.36, -13.36, 2.48, .65]],
                 [[3.34, -10.0, 2.65, .74], [3.34, -11.2, 2.70, .61], [3.16, -12.18, 2.42, .63]]])
WEB = np.array([-.78, -12.55])                                                 # 鼻绪从大脚趾缝里穿下去的地方


@dataclass(frozen=True)
class Style:
    """一双。kind：zori 平底草履 / waraji 草绳绑脚踝的草鞋 / geta 两齿木屐。"""
    kind: str = "zori"
    top: str = "#E3CDA4"                     # 踩脚的面
    side: str = "#D8C096"                    # 鞋底侧面
    line: str = "#8E7048"                    # 编线、木纹
    weave: str = "layer"                     # 鞋面鞋侧的花样：layer 一层层压的软木和席面 / straw 编草 / rope 草绳 / wood 木头
    strap: str = "#C0263A"
    strap_light: str = "#D8485A"
    strap_deep: str = "#7C1428"
    twist: bool = False                      # 带子是搓的草绳
    width: float = 1.15                      # 带子多宽、多厚
    thick: float = .62
    tabi: str = None                         # 足袋颜色，不给就是光脚
    tabi_shade: str = "#CFC9E2"
    tabi_line: str = "#9C94B2"
    height: float = 17.                      # 脚（或足袋）做到多高，厘米
    leg: float = 0.                          # 足袋上面的小腿再接到多高，0 不接
    old: float = 0.                          # 脚背上的筋和皱纹，0–1
    skin: str = None                         # 不给就跟脸走；要和 hands.Tone 一致
    skin_shade: str = None
    ink: str = "#4A2A2A"
    skin_ink: str = "#8A5A56"
    tris: int = 1000                         # 一只脚留多少个三角面


WEAR = {
    "miko": Style(tabi="#F8F6FA", height=18.5, leg=50., tris=760, skin="#FEF1EA"),
    "mask_seller": Style(top="#DDBE7E", side="#D2AE68", line="#8A6430", weave="straw", strap="#7C2C40", strap_light="#964458", strap_deep="#481728", height=17., skin="#FCEADD"),
    "river_grandpa": Style("waraji", "#DCC08A", "#D6B87E", "#8C6A3A", "rope", "#D8BC84", "#EBD6A6", "#8C6A3A", True, .74, .62, height=38., old=1., skin="#B87F58", skin_ink="#5E3524", tris=700),
}
GETA = Style("geta", "#C99A62", "#B9864E", "#7E5228", "wood", "#2E3450", "#454C6E", "#171A30", width=1.25, thick=.7)       # 光脚木屐；套足袋就再给 tabi


# ==== 小工具 ==============================================================================================
def unit(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


def step(x, a, b):
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def bump(x, w, s):
    return step(np.abs(x), w + s, np.maximum(w - s, 0))


def smin(a, b, k):
    h = np.clip(.5 + .5 * (b - a) / k, 0, 1)
    return b + (a - b) * h - k * h * (1 - h)


def smax(a, b, k):
    return -smin(-a, -b, k)


rgb = legs.rgb
lay = legs.lay


def arc(p):
    return np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])


# ==== 脚 ==================================================================================================
class Foot:
    """左脚连小腿的隐式曲面。f(P) 负数在里面，单位厘米。"""

    def __init__(self, b, st):
        self.st = st
        self.sec = PchipInterpolator(SECTION[:, 0], SECTION[:, 1:])
        L = legs.Leg(b, legs.Style())
        self.zl, th = np.linspace(7, 52, 91), np.linspace(-np.pi, np.pi, 65)
        q = np.array([L.at(th, np.full(65, z * .01)) for z in self.zl]) * 100 - [X0, 0, 0]
        self.c = np.stack([(q[:, 0, k] + q[:, 32, k]) / 2 if k else (q[:, 16, 0] + q[:, 48, 0]) / 2 for k in (0, 1)], -1)
        d = q[..., :2] - self.c[:, None]
        r, a = np.hypot(*np.moveaxis(d, -1, 0)), np.unwrap(np.arctan2(d[..., 0], -d[..., 1]), axis=1)
        self.R = np.array([np.interp(th, x - 2 * np.pi * np.round(x[32] / 2 / np.pi), y) for x, y in zip(a, r)])

    def mid(self, z):
        return np.stack([np.interp(z, self.zl, self.c[:, k]) for k in (0, 1)], -1)

    def leg(self, P):
        z = P[..., 2]
        d = P[..., :2] - self.mid(z)
        a = np.arctan2(d[..., 0], -d[..., 1])
        i = np.clip((z - self.zl[0]) / (self.zl[1] - self.zl[0]), 0, len(self.zl) - 1)
        R = map_coordinates(self.R, [i, (a + np.pi) / (2 * np.pi) * 64], order=1, mode="nearest")
        return np.hypot(d[..., 0], d[..., 1]) - R

    def f(self, P):
        P = np.asarray(P, float)
        u, y, z = P[..., 0], P[..., 1], P[..., 2]
        c, w, t, b = np.moveaxis(self.sec(np.clip(y, SECTION[0, 0], SECTION[-1, 0])), -1, 0)
        t = t - .13 * (u - c) * step(y, 0, -6)                                 # 脚背的高处偏大脚趾一侧
        zc, h = b + (t - b) * .42, (t - b)
        hz = np.where(z > zc, h * .58, h * .42)
        k = np.sqrt(((u - c) / w) ** 2 + ((z - zc) / hz) ** 2 + 1e-6)
        d = (k - 1) * np.minimum(w, hz) * .92
        d = smax(d, np.maximum(-12.6 - y, y - 4.0), .9)
        q = np.sqrt((u / 2.62) ** 2 + ((y - 3.55) / 3.05) ** 2 + ((z - 5.4) / 2.75) ** 2 + 1e-6)
        d = smin(d, (q - 1) * 2.6, 1.2)                                        # 脚跟
        d = smin(d, smax(self.leg(P), 6.6 - z, 1.0), 1.7)
        for s, yy, zz in ((1, 2.3, 9.2), (-1, 1.5, 10.0)):                     # 踝骨
            d = smin(d, np.sqrt((u - s * 2.05) ** 2 + (y - yy) ** 2 + (z - zz) ** 2) - .95, 1.3)
        if self.st.old:                                                        # 脚背上两根筋、小腿前面的骨头
            for a, e in (((-.4, -4.4), (-1.6, -10.4)), ((.7, -4.6), (1.2, -10.6))):
                s = np.clip((y - a[1]) / (e[1] - a[1]), 0, 1)
                d = d - .16 * self.st.old * np.exp(-((u - a[0] - (e[0] - a[0]) * s) / .30) ** 2) * step(y, -3.8, -5.5) * step(y, -11.6, -9.5) * (z > 3.5)
        toes = [self._toe(P, q) for q in TOES]
        if self.st.tabi:
            rest = toes[1]
            for q in toes[2:]:
                rest = smin(rest, q, 1.1)
            toes = smin(toes[0], rest - .10, .06)
            d = smin(d, toes, .8) - .10
        else:
            e = toes[0]
            for q in toes[1:]:
                e = smin(e, q, .10)
            d = smin(d, e, .75)
        return smax(d, TOP(np.clip(y, -17, 7.5)) - z, .35)

    @staticmethod
    def _toe(P, q):
        out = None
        for a, b in zip(q[:-1], q[1:]):
            v = b[:3] - a[:3]
            s = np.clip(((P - a[:3]) @ v) / (v @ v), 0, 1)
            d = np.linalg.norm(P - a[:3] - s[..., None] * v, axis=-1) - (a[3] + (b[3] - a[3]) * s)
            out = d if out is None else smin(out, d, .3)
        return out

    def grad(self, P, e=.03):
        E = np.eye(3) * e
        return np.stack([self.f(P + q) - self.f(P - q) for q in E], -1) / (2 * e)

    def cast(self, at, way, off):
        """从外面沿 way 的反方向往 at 走，停在离脚面 off 的地方。"""
        at, way = np.broadcast_arrays(np.atleast_2d(np.asarray(at, float)), np.atleast_2d(unit(np.asarray(way, float))))
        t = np.full(len(at), 11.)
        for _ in range(70):
            t = t - np.maximum(self.f(at + way * t[..., None]) - off, 0) * .8
        return at + way * t[..., None]


def _decimate(v, f, n):
    """用 Blender 的减面，平的地方少留点。"""
    import bpy
    me = bpy.data.meshes.new("_zori")
    me.from_pydata(v.tolist(), [], f.tolist())
    ob = bpy.data.objects.new("_zori", me)
    bpy.context.scene.collection.objects.link(ob)
    m = ob.modifiers.new("d", "DECIMATE")
    m.ratio = n / len(f)
    e = ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
    q = e.to_mesh()
    v = np.array([x.co[:] for x in q.vertices])
    f = [list(p.vertices) for p in q.polygons]
    e.to_mesh_clear()
    bpy.data.objects.remove(ob)
    bpy.data.meshes.remove(me)
    return v, [t for p in f for t in ([p[0], p[i], p[i + 1]] for i in range(1, len(p) - 1))]


def foot(F, st):
    """(点, 面, 法线)，左脚。"""
    from skimage.measure import marching_cubes
    x, y = np.arange(-6.4, 6.41, .2), np.arange(-16.6, 9.01, .2)
    z = np.concatenate([np.arange(1.2, 13, .2), np.arange(13, st.height, .8), [st.height]])
    G = np.stack(np.meshgrid(x, y, z, indexing="ij"), -1)
    v, f, _, _ = marching_cubes(F.f(G), 0.)
    v = np.stack([np.interp(v[:, k], np.arange(len(a)), a) for k, a in enumerate((x, y, z))], -1)
    v, f = _decimate(v, f, st.tris)
    rim = v[:, 2] > st.height - .02
    for _ in range(6):
        g = F.grad(v)
        g[rim, 2] = 0
        v = v - np.clip(F.f(v), -.2, .2)[:, None] * g / np.maximum((g ** 2).sum(1, keepdims=True), .2)
    v[rim, 2] = st.height
    n = unit(F.grad(v, .10))
    f = np.array(f)
    a = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    bad = (a * n[f].sum(1)).sum(1) < 0
    f[bad] = f[bad][:, ::-1]
    f = f[np.linalg.norm(a, axis=1) > 1e-4]
    return v, f.tolist(), n


CUT = 8.6                                                                     # 脚背那张平面图和脚踝那张筒图在哪个高度换手


def foot_uv(F, st, v, f, n):
    """脚踝以下从上往下照的一张图，以上绕着小腿展开的一张；换手处和筒的接缝处拆点。"""
    v = np.asarray(v)
    d = v[:, :2] - F.mid(v[:, 2])
    a = (np.arctan2(d[:, 0], -d[:, 1]) + np.radians(135)) % (2 * np.pi)        # 接缝在内侧偏后
    key, V, N, U, out = {}, [], [], [], []
    for q in f:
        up = v[q, 2].mean() > CUT
        wrap = up and np.ptp(a[q]) > np.pi
        g = []
        for i in q:
            k = (i, up, bool(wrap and a[i] < np.pi))
            if k not in key:
                key[k] = len(V)
                V.append(v[i]), N.append(n[i])
                U.append((.42 + .52 * (a[i] + 2 * np.pi * k[2]) / (2 * np.pi) / 1.3, .02 + .96 * (v[i, 2] - 6) / (st.height + 1 - 6)) if up else (.02 + .36 * (v[i, 0] + 6.5) / 13, .02 + .96 * (v[i, 1] + 17) / 27))
            g.append(key[k])
        out.append(g)
    return np.array(V), out, np.array(N), np.array(U)


def weights(v, side, stiff=False):
    """v 是米。鞋底、带子、脚用同一份，走路时带子不会离开脚背。"""
    W = legs.leg_weights(v, side)
    y, z = v[:, 1] * 100, v[:, 2] * 100
    foot_ = W[side + "Foot"] + W[side + "ToeBase"]
    if stiff:
        return {**W, side + "Foot": foot_, side + "ToeBase": 0 * foot_}
    toe = np.clip((-y - 6.4 + .30 * np.maximum(z - 2.2, 0)) / (4.4 + .8 * np.maximum(z - 2.2, 0)), 0, 1)
    toe = toe * toe * (3 - 2 * toe) * (z < 9.5)
    return {**W, side + "Foot": foot_ * (1 - toe), side + "ToeBase": foot_ * toe}


# ==== 鞋 ==================================================================================================
class Bag:
    def __init__(self):
        self.v, self.f, self.n, self.u, self.k = [], [], [], [], 0

    def add(self, v, f, uv, n=None):
        v = np.asarray(v, float).reshape(-1, 3)
        self.v.append(v), self.u.append(np.asarray(uv, float).reshape(-1, 2))
        self.n.append(PT.normals(v * .01, f) if n is None else np.asarray(n, float).reshape(-1, 3))
        self.f += [[int(i) + self.k for i in q] for q in f]
        self.k += len(v)


def outline(st, n=30, inset=0.):
    """鞋底的外轮廓，从脚跟正中绕外侧到脚尖再回来，(n, 2)；第 i 个和第 n-i 个左右相对。"""
    o = shoes.OUT * [.95, 1.0] + [0, .25]
    if st.kind == "geta":                                                      # 木屐是圆角长方
        a = np.linspace(0, 2 * np.pi, 400, endpoint=False)
        o = np.stack([3.95 * np.sign(np.sin(a)) * np.abs(np.sin(a)) ** .55, -4.7 + 12.5 * np.sign(np.cos(a)) * np.abs(np.cos(a)) ** .62], -1)
    o = np.concatenate([o, o[:1]])
    d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(o, axis=0), axis=1))])
    c = CubicSpline(d, o, bc_type="periodic")(np.linspace(0, d[-1], 901)[:-1])
    c = np.roll(c, -int(np.argmax(c[:, 1] - np.abs(c[:, 0]) * .2)), 0)
    if c[60, 0] < 0:
        c = np.roll(c[::-1], 1, 0)
    y = np.linspace(0, 1, n // 2 + 1)
    tip = int(np.argmin(c[:, 1]))
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(np.concatenate([c, c[:1]]), axis=0), axis=1))])
    q = np.concatenate([y[:-1] * s[tip], s[tip] + y[:-1] * (s[-1] - s[tip])])
    P = np.stack([np.interp(q, s, np.append(c[:, k], c[0, k])) for k in (0, 1)], -1)
    t = unit(np.roll(P, -1, 0) - np.roll(P, 1, 0))
    m = np.stack([-t[:, 1], t[:, 0]], -1)
    if (m * (P - P.mean(0))).sum() < 0:
        m = -m
    return P - m * inset, m, q / s[-1]


def deck(st):
    if st.kind == "geta":
        return lambda y: np.interp(y, [-17.2, -13, -8, 3, 8], [1.84, 1.76, 1.80, 3.30, 3.52])
    return lambda y: TOP(np.clip(y, -17, 7.5))


def sole(bag, st):
    n = 36 if st.kind == "waraji" else 32
    P, m, s = outline(st, n)
    top = deck(st)
    y = P[:, 1]
    zt = top(y) + .02
    lo = .06 + .45 * step(y, -14.0, -17.4) if st.kind != "geta" else zt - 1.15
    if st.kind == "waraji":                                                    # 草绳盘的边：一鼓一鼓，上下两股
        w = .13 * np.cos(np.arange(n) * np.pi)
        prof = [(.55, 0, .02), (.12, 0, .12), (-.12, .25, 0), (.10, .5, 0), (-.16, .74, 0), (.10, .98, .06), (.62, 1, .04)]
    elif st.kind == "geta":
        w = 0 * s
        prof = [(.10, 0, 0), (0, 0, .12), (0, 1, -.14), (.12, 1, 0)]
    else:
        w = 0 * s
        prof = [(.30, 0, 0), (.06, 0, .14), (-.05, .35, 0), (.0, 1, -.20), (.10, 1, -.05), (.36, 1, .02)]
    R, N = [], []
    for i, (ins, t, dz) in enumerate(prof):
        q = P - m * (ins - w * (0 < i < len(prof) - 2) * (1 if i % 2 else -1))[:, None] if st.kind == "waraji" else P - m * ins
        R.append(np.column_stack([q, lo + (zt - lo) * t + dz]))
        up = (-1, -.6, 0, 0, .6, 1)[min(int(i / max(len(prof) - 1, 1) * 5.99), 5)]
        N.append(unit(np.column_stack([m, np.full(n, up * 1.6)])) if abs(up) < 1 else np.tile([0, 0, float(up)], (n, 1)))
    R, N = np.array(R), np.array(N)
    k = len(R)
    g = np.array([arc(R[:, j]) for j in range(n)]).mean(0)
    g = g / g[-1]
    loop = lambda A: np.concatenate([A, A[:, :1]], 1)
    u = np.append(s, 1.)
    uv = np.stack(np.broadcast_arrays(.01 + .98 * u[None], .01 + .13 * g[:, None]), -1)
    F = [[i * (n + 1) + j, i * (n + 1) + j + 1, (i + 1) * (n + 1) + j + 1, (i + 1) * (n + 1) + j] for i in range(k - 1) for j in range(n)]
    bag.add(loop(R), _out(loop(R).reshape(-1, 3), F, loop(N).reshape(-1, 3)), uv, loop(N))
    for ring, up in ((R[-1], 1), (R[0], -1)):
        f = [[0, 1, n - 1]] + [[i, i + 1, n - i - 1, n - i] for i in range(1, n // 2 - 1)] + [[n // 2 - 1, n // 2, n // 2 + 1]]
        n_ = np.tile([0, 0, float(up)], (n, 1))
        bag.add(ring, _out(ring, f, n_), _deck_uv(ring[:, :2]) if up > 0 else np.tile([.5, .148], (n, 1)) + ring[:, :2] * [.0004, .0002], n_)
    if st.kind == "geta":                                                      # 两条齿
        for a, b in ((-10.4, -8.2), (.6, 2.8)):
            c = np.array([[x, q, z] for z in (0, 1) for q in (a, b) for x in (-3.55, 3.55)], float)
            c[4:, 2] = top(c[4:, 1]) - .6
            c[:4, 2] = .03
            for q in ([0, 1, 3, 2], [0, 1, 5, 4], [2, 3, 7, 6], [0, 2, 6, 4], [1, 3, 7, 5]):
                p = c[q]
                nn = unit(np.cross(p[1] - p[0], p[2] - p[0]))
                nn = nn * np.sign(nn @ (p.mean(0) - c.mean(0)))
                bag.add(p, _out(p, [[0, 1, 2, 3]], np.tile(nn, (4, 1))), np.array([[.30, .02], [.42, .02], [.42, .12], [.30, .12]]), np.tile(nn, (4, 1)))


def _deck_uv(p):
    return np.stack([.02 + .36 * (p[:, 0] + 5) / 10, .17 + .81 * (p[:, 1] + 17.5) / 26], -1)


def _out(v, f, n):
    out = []
    for q in f:
        a = v[q]
        c = sum(np.cross(a[k] - a[0], a[k + 1] - a[0]) for k in range(1, len(q) - 1))
        out.append(list(q)[::-1] if c @ n[q].sum(0) < 0 else list(q))
    return out


def tube(bag, P, N, w, h, uv0, uv1, cols=6, shut=False, caps=True):
    """带子：沿 P 走，N 是离开脚面的方向，w、h 宽和厚。贴图占 uv0–uv1 那一格，横着是长。"""
    T = np.gradient(P, axis=0)
    if shut:
        T[0] = T[-1] = P[1] - P[-2]
    T = unit(T)
    N = unit(N - T * (N * T).sum(1, keepdims=True))
    W = np.cross(T, N)
    a = np.linspace(0, 2 * np.pi, cols + 1) - np.pi / 2
    w, h = np.broadcast_to(w, len(P)) / 2, np.broadcast_to(h, len(P)) / 2
    c, s = np.cos(a), np.sin(a)
    V = P[:, None] + W[:, None] * (w[:, None] * c)[..., None] + N[:, None] * (h[:, None] * s)[..., None]
    n = unit(W[:, None] * (c / w[:, None])[..., None] + N[:, None] * (s / h[:, None])[..., None])
    m = len(P)
    L = arc(P)
    uv = np.stack(np.broadcast_arrays(uv0[0] + (uv1[0] - uv0[0]) * (L / max(22., L[-1]))[:, None], uv0[1] + (uv1[1] - uv0[1]) * np.linspace(0, 1, cols + 1)[None]), -1)
    f = [[i * (cols + 1) + j, i * (cols + 1) + j + 1, (i + 1) * (cols + 1) + j + 1, (i + 1) * (cols + 1) + j] for i in range(m - 1) for j in range(cols)]
    v, n = V.reshape(-1, 3), n.reshape(-1, 3)
    if caps and not shut:
        f += [[j for j in range(cols)], [(m - 1) * (cols + 1) + j for j in range(cols)]]
        f = _out(v, f[:-2], n) + [f[-2], f[-1][::-1]] if (np.cross(V[0, 1] - V[0, 0], V[0, 2] - V[0, 0]) @ (P[0] - P[1])) > 0 else _out(v, f[:-2], n) + [f[-2][::-1], f[-1]]
    else:
        f = _out(v, f, n)
    bag.add(v, f, uv, n)


def straps(bag, F, st):
    """鼻绪：大脚趾缝里一根柱，分成两股越过脚背，落到脚两侧的鞋底上。"""
    w, h = st.width, st.thick
    top = deck(st)
    lie = h * .5 + .02
    cell = (.42, .20), (.98, .30)
    t = np.linspace(0, 1, 11)
    for s, y1 in ((1, .2), (-1, -.6)):
        y = -11.55 + (y1 + 11.55) * t ** .92
        a = np.radians(-22 + 100 * t if s > 0 else 22 + 78 * t)                # 从趾缝起，绕着脚背翻到两侧
        c = np.stack([F.sec(np.clip(y, -13, 4))[:, 0], y, np.interp(y, [-12, -6, 0], [2.9, 3.5, 4.2])], -1)
        way = np.stack([s * np.sin(a), 0 * a, np.cos(a)], -1)
        P = F.cast(c, way, lie)
        P[0] = P[0] * .5 + np.array([WEB[0], WEB[1] + .55, P[0, 2] + .05]) * .5
        P = np.concatenate([P[:-1], [[P[-1, 0] + s * .02, y1, (P[-1, 2] + top(y1)) / 2 + .2], [np.sign(s) * min(abs(P[-1, 0]), 3.25), y1 + .15, top(y1) - .15]]])
        for _ in range(2):
            P[1:-1] = P[1:-1] * .5 + (P[:-2] + P[2:]) * .25
        d = F.f(P[1:-2])                                                       # 抹匀以后再顶出来，不能陷进脚背
        g = unit(F.grad(P))
        P[1:-2] += g[1:-2] * np.maximum(lie - d, 0)[:, None]
        N = g * [1, 1, 1.]
        N[-2:] = [s, 0, .0]
        tube(bag, P, N, w * (.62 + .38 * step(np.arange(len(P)), 0, 3.5)), h, *cell)
    z1 = F.cast(np.array([WEB[0], WEB[1] + .35, 2.9]), np.array([0, -.25, 1.]), .05)[0, 2]
    P = np.array([[WEB[0], WEB[1] - .05, top(WEB[1]) - .2], [WEB[0], WEB[1] - .1, 2.7], [WEB[0], WEB[1] + .05, max(z1, 3.5) - .1], [WEB[0], WEB[1] + .55, max(z1, 3.5) + .32], [WEB[0], WEB[1] + 1.3, max(z1, 3.5) + .52]])
    tube(bag, P, np.tile([0, -1., .2], (5, 1)), w * .62, h * .95, *cell)
    if st.kind == "waraji":
        ankle(bag, F, st, cell)


def ankle(bag, F, st, cell):
    """草鞋绑在脚踝上的绳：贴着脚踝绕一圈，两侧各一股拉到鞋底，前面打个小结。"""
    r = .60
    a = np.linspace(0, 2 * np.pi, 19)
    z = 10.6 - .9 * np.cos(a)
    c = np.column_stack([F.mid(z), z])
    P = F.cast(c, np.stack([np.sin(a), -np.cos(a), 0 * a], -1), r * .5)
    P[-1] = P[0]
    N = unit(F.grad(P))
    N[-1] = N[0]
    tube(bag, P, N, r, r, *cell, cols=5, shut=True)
    for s in (1, -1):
        t = np.linspace(0, 1, 6)
        z = 3.0 + 7.8 * t
        q = F.cast(np.stack([0 * t, .4 + 1.6 * t, z], -1), np.array([s, 0, 0.]), r * .5)
        q[0, 2] = deck(st)(.4) - .1
        tube(bag, q, np.tile([s, 0, 0.], (6, 1)), r, r, *cell, cols=5)
    k = P[0] + N[0] * .25                                                      # 结：一个疙瘩两只小耳朵、两根绳头
    t = np.linspace(0, 1, 7)
    for s in (1, -1):
        go = np.sin(np.pi * t)
        q = k + np.stack([s * (.15 + 1.5 * go), -.25 - .35 * go + .45 * np.cos(np.pi * t), -.5 * go], -1)
        tube(bag, q, np.tile([0, -.8, .6], (7, 1)), .40, .40, *cell, cols=4)
        q = k + np.stack([s * np.array([.1, .6, .9]), [-.3, -.75, -1.0], [-.05, -.9, -2.0]], -1)
        tube(bag, q, np.tile([0, -1, .2], (3, 1)), .38, .38, *cell, cols=4)
    q = k + np.stack([[-.42, 0, .42], [-.35, -.55, -.35], [0, .05, 0]], -1)
    tube(bag, q, np.tile([0, -1, 0.], (3, 1)), .8, .7, *cell, cols=5)


# ==== 组装 ================================================================================================
def _pair(name, mat, v, f, uv, n, stiff=False, **kw):
    v = np.asarray(v) * .01 + [X0 * .01, 0, 0]
    q, g = mesh.mirror_x(v, f)
    V, F = mesh.join([(v, f), (q, g)])
    m, bones = len(v), {}
    for p, side, o in ((v, "Left", 0), (q, "Right", m)):
        for k, w in weights(p, side, stiff).items():
            if w.max() > 0:
                bones.setdefault(k, np.zeros(2 * m))[o:o + m] = w
    for k in ("thin",):
        if kw.get(k) is not None:
            kw[k] = np.concatenate([kw[k]] * 2)
    return Part(name, V, F, mat, np.concatenate([uv, uv]), bones=bones, normals=np.concatenate([n, n * [-1, 1, 1]]), **kw)


def build(b=None, st=None):
    """返回 [脚或足袋, 鞋, 小腿]，部件名和材质键：zori_foot（材质 zori_tabi 或 zori_skin）、zori、zori_leg（材质 zori_skin）。"""
    b, st = b or B.Body(), st or WEAR["miko"]
    F = Foot(b, st)
    v, f, n = foot(F, st)
    v, f, n, uv = foot_uv(F, st, v, f, n)
    stiff = st.kind == "geta"
    thin = 1 - .45 * step(v[:, 1], -11.0, -12.4)
    out = [_pair("zori_foot", "zori_tabi" if st.tabi else "zori_skin", v, f, uv, n, stiff, ink=.0010 if st.tabi else .0009, ink_color="#6A6480" if st.tabi else st.skin_ink, thin=thin)]
    bag = Bag()
    sole(bag, st), straps(bag, F, st)
    out.append(_pair("zori", "zori", np.concatenate(bag.v), bag.f, np.concatenate(bag.u), np.concatenate(bag.n), stiff, ink=.0010, ink_color=st.ink))
    if st.tabi and st.leg:
        L, th = legs.Leg(b, legs.Style()), np.linspace(-np.pi * .75, np.pi * 1.25, 19)
        z = np.array([st.height - .8, st.height + .8, 24, 29, 34, 39, 44, st.leg]) * .01
        P = np.array([L.at(th, np.full(19, q), -.0008 if i == 0 else 0) for i, q in enumerate(z)])
        v, f = mesh.loft(P, closed=False)
        f = B.outward(v, f)
        uv = np.stack([np.tile(np.linspace(.44, .92, 19), len(z)), np.repeat(np.linspace(.7, .95, len(z)), 19)], -1)
        q = v * 100 - [X0, 0, 0]
        out.append(_pair("zori_leg", "zori_skin", q, f, uv, PT.normals(v, f), ink=.0009, ink_color=st.skin_ink))
    return out


# ==== 贴图 ================================================================================================
def _chart(st, W):
    """脚的贴图上每个像素落在哪儿：(是不是筒图, u, y, 绕腿角度, 高度)。"""
    y, x = np.mgrid[0:W, 0:W].astype(np.float32)
    s, t = (x + .5) / W, 1 - (y + .5) / W
    up = s > .40
    a = (s - .42) / .52 * 1.3 * 2 * np.pi - np.radians(135)
    return up, (s - .02) / .36 * 13 - 6.5, (t - .02) / .96 * 27 - 17, (a + np.pi) % (2 * np.pi) - np.pi, (t - .02) / .96 * (st.height - 5) + 6


def paint_skin(st, skin, shade, path, n=1024):
    """乘在肤色上：指甲、趾根的血色、踝骨，年纪大的再加筋和皱纹。"""
    W = n * 2
    up, u, y, a, z = _chart(st, W)
    warm = np.clip(rgb(shade) / rgb(skin), 0, 1)
    rose = warm * np.array([1.0, .93, .93], np.float32)
    col = np.ones((W, W, 3), np.float32)
    col = lay(col, rose, np.where(up, 0, .55 * step(y, -12.4, -15.2) + .30 * step(y, 4.5, 7.0)))
    for i, q in enumerate(TOES):
        x0, y0, r = q[2][0], q[2][1] - q[2][3] * .30, q[2][3]
        rx, ry = r * .62, r * (.62 if i == 0 else .55)
        d = (np.abs((u - x0) / rx) ** 2.6 + np.abs((y - y0) / ry) ** 2.6) ** (1 / 2.6)
        d = np.where(up, 9, d)
        col = lay(col, rose * np.array([.92, .80, .80], np.float32), step(d, 1.22, 1.08))
        nail = np.clip(np.array([1.0, .97, .97]) * (1.02 if st.old < .5 else .98), 0, 1).astype(np.float32)
        col = lay(col, nail, step(d, 1.05, .95))
        col = lay(col, np.ones(3, np.float32), .8 * step(d, 1.0, .9) * step(y, y0 - ry * .45, y0 - ry * .6))
        k = q[1]                                                               # 趾关节上一道浅褶
        col = lay(col, warm, np.where(up, 0, .55 * np.exp(-((y - k[1] - .25 * ((u - k[0]) / k[3]) ** 2) / .07) ** 2) * step(np.abs(u - k[0]), k[3] * .75, k[3] * .35)))
    if st.old:
        for c, p, q in ((-.35, -4.0, -10.2), (.75, -4.4, -10.0)):
            m = c + (p - y) * .12 * np.sign(c)
            col = lay(col, warm, np.where(up, 0, .75 * st.old * bump(u - m - .22, .08, .07) * step(y, p, p - 1.2) * step(y, q, q + 1.5)))
        for c, z0, z1, s in ((.35, 14, 30, .012), (1.9, 18, 36, -.010), (-1.5, 20, 40, .008), (2.7, 26, 40, .0)):
            m = c + (z - z0) * s + .05 * np.sin(z * .5 + c)
            col = lay(col, warm, np.where(up, .55 * st.old * bump(np.angle(np.exp(1j * (a - m))) * 4, .10 + .12 * np.sin(np.clip((z - z0) / (z1 - z0), 0, 1) * np.pi), .06) * step(z, z0, z0 + 3) * step(z, z1, z1 - 3), 0))
    Image.fromarray((np.clip(col, 0, 1) * 255 + .5).astype("uint8")).resize((n, n), Image.LANCZOS).save(path)
    return path


def paint_tabi(st, path, n=1024):
    W = n * 2
    up, u, y, a, z = _chart(st, W)
    col = np.ones((W, W, 3), np.float32) * rgb(st.tabi)
    sh, ln = rgb(st.tabi_shade), rgb(st.tabi_line)
    m = np.interp(y, [-13, -11, -6, 2], [-.80, -.75, -.35, 0])                 # 正中一道缝，从趾缝一直上到脚踝
    col = lay(col, ln, np.where(up, bump(a * 2.9, .045, .03) * .8, bump(u - m, .045, .03) * .85 * step(y, 3, 1)))
    for c, z0, w, l in ((.0, 9.6, .8, 1.5), (.35, 10.8, .55, 1.3), (-.4, 11.3, .5, 1.1), (2.2, 10.6, .55, 1.2), (-2.3, 11.6, .55, 1.2), (1.2, 12.2, .45, 1.0)):      # 脚踝堆的几道横褶
        d = z - z0 - .5 * (a - c) ** 2 * np.sign(np.cos(c))
        col = lay(col, sh, np.where(up, step(np.abs(d), w * .34 * np.clip(1 - np.abs(np.angle(np.exp(1j * (a - c)))) / l, 0, 1) + 1e-3, 0) * .95, 0))
    for c, y0, l in ((-1.9, -10.8, 1.0), (1.4, -10.4, 1.7), (.4, -5.6, 1.6), (-1.2, -4.8, 1.0)):
        d = y - y0 - .25 * (u - c) ** 2
        col = lay(col, sh, np.where(up, 0, step(np.abs(d), .22 * np.clip(1 - np.abs(u - c) / l, 0, 1) + 1e-3, 0) * .9))
    k = np.angle(np.exp(1j * (a + 2.45))) * 2.9                                # 内侧后面一条开口和四个金属小钩
    col = lay(col, ln, np.where(up, bump(k, .04, .03) * .8, 0))
    for q in (10.2, 11.9, 13.6, 15.3):
        col = lay(col, rgb("#D9B25A"), np.where(up, step(np.maximum(np.abs(k - .42) - .30, np.abs(z - q) - .20), .04, -.02), 0))
    col = lay(col, ln, np.where(up, bump(z - st.height + .9, .035, .03) * .7, 0))
    Image.fromarray((np.clip(col, 0, 1) * 255 + .5).astype("uint8")).resize((n, n), Image.LANCZOS).save(path)
    return path


def _weave(st, a, b, base, side):
    """鞋面（a 横、b 纵，厘米）或侧面（a 绕一圈、b 从下往上 0–1）的花样。"""
    line, light = rgb(st.line), np.clip(base * 1.10 + .02, 0, 1)
    dark = base + (line - base) * .45
    col = np.broadcast_to(base, (*a.shape, 3)).copy()
    if st.weave == "layer":
        if side:
            for q, w in ((.30, .05), (.52, .04), (.74, .05)):
                col = lay(col, dark, bump(b - q, .012, .012) * .8)
            col = lay(col, dark, step(b, .30, .10) * .55)
            col = lay(col, light, step(b, .76, .82) * .8)
            col = lay(col, line, bump(b - .90, .012, .01) * .6)
        else:
            col = lay(col, dark, (bump((a / .30) % 1 - .5, .10, .12)) * .22)
            col = lay(col, light, bump((b / 1.1 + np.floor(a / .30) * .5) % 1 - .5, .16, .12) * .35)
    elif st.weave == "straw":
        if side:
            k = b * 5
            c = (a / 1.05 + .5 * (np.floor(k) % 2)) % 1
            col = lay(col, dark, bump(k % 1 - .02, .08, .08) * .9)
            col = lay(col, line, bump(c - .5 - .22 * (k % 1 - .5), .045, .04) * .75)
            col = lay(col, light, step(k % 1, .45, .8) * step(np.abs(c - .0) % 1, .1, .3) * .5)
            col = lay(col, dark, step(b, .22, .05) * .5)
        else:
            r = np.floor(b / .62)
            q, c = (b / .62) % 1, (a / 1.0 + .5 * (r % 2)) % 1
            col = lay(col, dark, bump(q, .10, .08) * .75 + bump(q - 1, .10, .08) * .75)
            col = lay(col, line, bump(c - .5 - .30 * (q - .5), .05, .04) * .55)
            col = lay(col, light, step(np.abs(c - .5), .18, .36) * step(np.abs(q - .5), .34, .12) * .65)
    elif st.weave == "rope":
        if side:
            for lo, hi in ((.10, .50), (.50, .93)):
                k = (b - lo) / (hi - lo)
                on = (k > 0) & (k < 1)
                c = (a / 1.35 + k * .55 + lo) % 1
                col = lay(col, line, on * bump(c - .5, .055, .05) * .95)
                col = lay(col, dark, on * step(np.abs(k - .5), .32, .5) * .8 + on * step(c, .35, .5) * (c < .5) * .5)
                col = lay(col, light, on * step(np.abs(k - .55), .30, .10) * step(np.abs(c - .95), .30, .12) * .9)
            col = lay(col, line, bump(b - .50, .02, .02))
        else:
            r = np.floor(b / .85)
            q = (b / .85) % 1
            c = (a / .72 + q * .7 + .4 * (r % 2)) % 1
            col = lay(col, line, bump(q, .07, .06) * .8 + bump(q - 1, .07, .06) * .8)
            col = lay(col, dark, step(np.abs(q - .5), .25, .5) * .5)
            col = lay(col, line, bump(c - .5, .05, .05) * .7)
            col = lay(col, light, step(np.abs(c), .30, .12) * step(np.abs(q - .5), .3, .1) * .8)
    else:
        if side:
            col = lay(col, dark, bump((b * 4 + .25 * np.sin(a * .35) + .12 * np.sin(a * 1.1)) % 1 - .5, .05, .05) * .6 + step(b, .3, .1) * .4)
        else:
            g = a + .35 * np.exp(-((b + 3) / 5) ** 2) * np.sin(a * 1.3) + .10 * np.sin(b * .5)
            col = lay(col, dark, bump((g / .95) % 1 - .5, .05, .06) * .65 + bump((g / 2.3 + .3) % 1 - .5, .12, .12) * .35)
            col = lay(col, light, bump((g / .95) % 1, .16, .12) * .4)
    return col


def paint(st, path, n=1024):
    """鞋的贴图：最下面一条是侧面，左边是踩脚的面，右边是带子。"""
    W = n * 2
    y, x = np.mgrid[0:W, 0:W].astype(np.float32)
    s, t = (x + .5) / W, 1 - (y + .5) / W
    col = np.empty((W, W, 3), np.float32)
    col[:] = rgb(st.side) * .55
    k = t < .143
    e = _weave(st, (s - .01) / .98 * 60, (t - .01) / .13, rgb(st.side), True)
    col = np.where(k[..., None], e, col)
    u, v = (s - .02) / .36 * 10 - 5, (t - .17) / .81 * 26 - 17.5
    e = _weave(st, u, v, rgb(st.top), False)
    P, m, _ = outline(st, 120)
    i = (s < .40) & (t > .155)
    d = np.full(s.shape, 9., np.float32)
    d[i] = cKDTree(np.concatenate([P + (np.roll(P, -1, 0) - P) * r for r in (0, .33, .66)])).query(np.stack([u[i], v[i]], -1))[0]
    dark = rgb(st.top) + (rgb(st.line) - rgb(st.top)) * .5
    if st.weave != "wood":
        e = lay(e, dark, bump(d - .62, .05, .04) * .9)
    # 脚踩出来的影子：脚掌、脚跟
    foot_ = np.minimum(np.hypot(u / 3.3, (v + 9.5) / 4.6), np.hypot(u / 2.6, (v - 3.3) / 3.6))
    e = lay(e, dark, step(foot_, 1.18, .92) * .45)
    col = np.where(i[..., None], e, col)
    k = (s > .40) & (t > .19) & (t < .31)
    a, b = (s - .42) / .56 * 22, (t - .20) / .10                               # 带子：长、绕一圈 0–1，.5 是外面
    c, lt, dp = rgb(st.strap), rgb(st.strap_light), rgb(st.strap_deep)
    e = np.broadcast_to(c, col.shape).copy()
    r = np.abs(b - .5)
    if st.twist:
        q = (a / .78 + b * 1.6) % 1
        e = lay(e, dp, bump(q - .5, .06, .05) * .95 + step(q, .30, .5) * (q < .5) * .45)
        e = lay(e, lt, step(np.abs(q - .92), .26, .10) * .85)
    else:
        e = lay(e, dp, step(r, .20, .33) * .75)
        e = lay(e, lt, bump(b - .56, .045, .03) * .85)
        e = lay(e, dp, bump(r - .175, .010, .008) * .5)
    col = np.where(k[..., None], e, col)
    Image.fromarray((np.clip(col, 0, 1) * 255 + .5).astype("uint8")).resize((n, n), Image.LANCZOS).save(path)
    return path


def mats(texdir, st=None):
    """材质键：zori，光脚或接小腿时 zori_skin，足袋 zori_tabi。"""
    st = st or WEAR["miko"]
    os.makedirs(texdir, exist_ok=True)
    at = lambda k: os.path.join(texdir, k + ".png")
    out = {"zori": Mat("#FFFFFF", "#C4AFCB", paint(st, at("zori")), kind="cloth")}
    if st.tabi:
        out["zori_tabi"] = Mat("#FFFFFF", st.tabi_shade, paint_tabi(st, at("zori_tabi")), kind="cloth")
    if not st.tabi or st.leg:
        import face
        d = face.Style()
        skin = st.skin or d.skin
        shade = st.skin_shade or (shade_of(skin) if st.skin else d.skin_shade)
        out["zori_skin"] = Mat(skin, shade, paint_skin(replace(st, height=max(st.height, 12.)), skin, shade, at("zori_skin")), kind="skin")
    return out


def shade_of(skin):
    """只给了肤色时的背光色：肤色越深压得越重，和各人的脸用同一个比例。"""
    k = np.clip((.93 - rgb(skin).mean()) / .40, 0, 1)
    c = rgb(skin) * (np.array([.935, .830, .830]) * (1 - k) + np.array([.83, .72, .76]) * k)
    return "#%02X%02X%02X" % tuple(int(round(float(x) * 255)) for x in np.clip(c, 0, 1))
