"""腿：大腿露出的一截皮肤、过膝袜（一直到脚尖，能塞进鞋里）。左腿为准，右腿镜像，两条腿共用一张贴图。

body.LEG 给的是椭圆截面；SHAPE 在上面加人腿该有的不对称：小腿肚外侧高内侧低、胫骨和跟腱那侧收窄、膝盖骨往前鼓。
角度 th：0 正前，+90° 外侧，180° 正后。
"""
import os
from dataclasses import dataclass, field

import numpy as np
from PIL import Image
from scipy.interpolate import PchipInterpolator

import body as B
import mesh
import parts as PT
from parts import Mat, Part

# 在 LEG 上改多少（厘米）：z、中心往外、中心往后、半宽、半深；最后一列是收窄（正数前面窄、负数后面窄）
# 数值按设定图四面的轮廓量出来，扣掉站姿的倾斜：膝盖往里收，小腿往外往后摆成 S 线，脚踝再收回来
SHAPE = np.array([
    [84.0, .00, .00, .00, .00, .00],
    [79.5, -.09, .00, -.62, -.32, .00],
    [76.0, -.17, -.17, -.72, -.30, -.01],
    [72.0, -.27, -.35, -.43, -.17, -.02],
    [69.0, -.35, -.43, -.29, -.18, -.03],
    [65.0, -.45, -.35, -.16, -.17, -.03],
    [61.0, -.62, -.28, -.25, -.35, -.04],
    [58.0, -.80, -.21, -.31, -.40, -.04],
    [56.0, -.89, -.18, -.27, -.38, -.03],
    [54.0, -.92, -.10, -.15, -.25, -.01],
    [52.5, -.83, .07, -.09, -.20, .00],
    [51.0, -.65, .38, -.08, -.23, .02],
    [49.0, -.26, .88, -.12, -.26, .03],
    [47.0, .15, 1.30, -.11, -.17, .05],
    [45.0, .45, 1.55, -.08, -.07, .08],
    [42.5, .63, 1.55, -.08, -.04, .10],
    [40.0, .71, 1.42, -.04, -.03, .10],
    [37.5, .74, 1.26, -.11, -.11, .10],
    [35.0, .73, 1.08, -.17, -.23, .08],
    [32.0, .69, .89, -.19, -.25, .04],
    [29.0, .61, .68, -.19, -.21, .00],
    [26.0, .51, .47, -.19, -.15, -.05],
    [23.0, .39, .30, -.21, -.13, -.10],
    [20.0, .24, .08, -.22, -.11, -.14],
    [18.0, .14, .04, -.19, -.06, -.15],
    [16.0, .06, .02, -.01, .03, -.12],
    [14.2, .01, -.02, .29, .07, -.08],
    [12.4, -.02, .05, .23, .14, -.05],
])
# 脚：每一圈由脚背上一点和脚底（脚跟）上一点撑开。前 y、前 z、后 y、后 z、半宽、底有多平
FOOT = np.array([
    [-1.75, 12.00, 6.28, 10.90, 3.12, 0.0],
    [-2.40, 10.75, 6.55, 8.60, 2.92, 0.0],
    [-3.25, 9.65, 6.60, 6.30, 2.74, .10],
    [-5.80, 7.60, 4.30, 3.35, 2.68, .45],
    [-7.70, 6.45, -0.80, 3.00, 2.96, .50],
    [-12.10, 4.52, -11.90, 1.98, 3.18, .45],
    [-13.50, 3.84, -13.60, 2.18, 2.30, .30],
])
TIP = (-14.30, 3.02)


@dataclass
class Style:
    top: float = .800                    # 皮肤往上到哪里，藏在裙子和安全裤里
    sock: float = .695                   # 袜口高度
    band: float = .015                   # 罗纹边多宽
    cloth: float = .0010                 # 袜子多厚
    squeeze: float = .0015               # 袜口勒进去多少
    bulge: float = .0026                 # 勒出来的那一圈
    shape: np.ndarray = field(default_factory=lambda: SHAPE.copy())
    foot: np.ndarray = field(default_factory=lambda: FOOT.copy())
    tip: tuple = TIP
    skin: str = None                     # 不给就跟脸走
    skin_shade: str = None
    main: str = "#3B363B"
    dark: str = "#2B282D"
    deep: str = "#201D22"
    sheer: str = "#6A595C"               # 撑薄的地方透出来的颜色
    glint: str = "#83787C"               # 竖着的一道柔光
    sock_shade: str = "#CFC8D8"
    sock_ink: str = "#1B181D"
    skin_ink: str = "#8A5A56"
    hem_shadow: float = .748             # 裙摆的影子落到大腿多低，0 不画
    cast: str = None                     # 画在皮肤上的影子和血色用的颜色，不给就用 skin_shade
    hem_k: tuple = None                  # 裙摆的影子从下沿往上：((离下沿几厘米, 几成), …)；不给是一道硬边、五成
    rose: tuple = (.46, .62, 3.0)        # 膝盖的血色：几成、多宽（弧度）、多高（厘米）
    crease: float = .75                  # 膝盖上的折痕画几成
    pinch: float = 1.0                   # 袜口上面勒出来的那道红画几成
    warm: tuple = None                   # 袜子整圈透肉：(几成, 从多高开始, 到多高最透)，厘米
    rib: float = 1.0                     # 袜口罗纹的深浅
    veil: tuple = None                   # 薄袜子：((离地多少厘米, 正对着看透几成), …)。main 是纱自己的颜色，sheer 是底下的腿色，见 parts.Mat.sheer


def ramp(x, a, b):
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def mix(a, b, t):
    return a + (b - a) * t


def bell(x, c, w):
    return np.exp(-((np.asarray(x, float) - c) / w) ** 2)


class Leg:
    """左腿的曲面。at(th, z, off)：off 往外多少米。"""

    def __init__(self, b, st):
        self.b, self.st = b, st
        o = np.argsort(st.shape[:, 0])
        self._d = PchipInterpolator(st.shape[o, 0], st.shape[o, 1:])

    def at(self, th, z, off=0.0):
        th, z, off = np.broadcast_arrays(np.asarray(th, float), np.asarray(z, float), np.asarray(off, float))
        zc = z * 100
        q = self.b._l(np.clip(zc, self.b.leg[:, 0].min(), self.b.leg[:, 0].max()))
        d = self._d(np.clip(zc, self.st.shape[:, 0].min(), self.st.shape[:, 0].max()))
        rx, ry, cx, cy = np.moveaxis(q, -1, 0)
        dx, dy, dw, dh, egg = np.moveaxis(d, -1, 0)
        s, c = np.sin(th), np.cos(th)
        w, h = rx + dw, ry + dh
        a = np.abs((th + np.pi) % (2 * np.pi) - np.pi)
        # 膝盖骨：正前一块圆的，底下两侧各一个浅窝
        r = .20 * bell(a, 0, .60) * bell(zc, 52.4, 2.2) - .10 * bell(a, .80, .30) * bell(zc, 49.4, 1.6)
        n = np.stack([s / w, -c / h], -1)
        n /= np.linalg.norm(n, axis=-1, keepdims=True)
        x = cx + dx + w * s * (1 - egg * c)
        y = cy + dy - h * c
        P = np.stack([x, y], -1) + n * (r + off * 100)[..., None]
        return np.concatenate([P, zc[..., None]], -1) * .01


COLS = 24
KNEE_BACK = .024
TH0 = np.radians(-135)                                   # UV 接缝在内侧偏后


def angles():
    return TH0 + np.linspace(0, 2 * np.pi, COLS + 1)


def press(st, z):
    """袜口把腿勒成什么样：负数往里，正数是上面鼓出来的那一圈。"""
    return -st.squeeze * bell(z, st.sock - st.band * .45, .0125) + st.bulge * bell(z, st.sock + .0070, .0075)


def foot_ring(row, st, th):
    """一圈脚的截面，th 和腿同向：0 在脚背，180° 在脚底。"""
    ty, tz, by, bz, w, flat = row
    c, s = np.cos(th), np.sin(th)
    cy, cz, hy, hz = (ty + by) / 2, (tz + bz) / 2, (ty - by) / 2, (tz - bz) / 2
    lo = c < 0
    # 脚底压平：下半圈用更方的曲线
    e = np.where(lo, 1 - .45 * flat, 1.0)
    cc = np.sign(c) * np.abs(c) ** e
    ss = np.sign(s) * np.abs(s) ** np.where(lo, 1 - .25 * flat, 1.0)
    x = 8.5 + w * ss * (1 - .10 * np.minimum(flat * 2, 1) * c)
    return np.stack([x, cy + hy * cc, cz + hz * cc], -1) * .01


# ---- 网格 --------------------------------------------------------------------------------------------
def grid_faces(m, n):
    return [[i * n + j, (i + 1) * n + j, (i + 1) * n + j + 1, i * n + j + 1] for i in range(m - 1) for j in range(n - 1)]


# 圈高：膝盖（.466–.533）按弯到 45–100 度时前侧轮廓每个点转的角最匀来排，隔 5 毫米一圈；其余按直立时的弧度排，折线离真曲面 0.3 毫米以内
ROWS = (.780, .752, .727, .697, .656, .625, .595, .570, .549, .533, .525, .518, .511, .505, .499, .494, .489, .484, .479, .473, .466,
        .452, .428, .413, .392, .374, .337, .272, .235, .200, .180, .163, .143, .135)


def sock_rows(st):
    """袜身每一圈的 (z, 往外多少)。前几圈是袜口：从腿里翻出来，罗纹边比袜身厚一点。"""
    s, t = st.sock, st.cloth
    e = s - st.band
    top = [(s - .0016, -.0014), (s, .0000), (s + .0001, t - .0002), (s - .0014, t + .0002), (e + .0016, t + .0002), (e, t - .0002)]
    return top + [(z, t) for z in ROWS if z < e - .008]


def build_sock(L, st):
    th = angles()
    R, S = [], []
    for z, o in sock_rows(st):
        R.append(L.at(th, np.full(len(th), z), o + press(st, z)))
    for row in st.foot:
        R.append(foot_ring(row, st, th))
    R = np.array(R)
    mid = R.mean(1)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(mid, axis=0), axis=1))])      # 沿腿的长度
    n = len(th)
    V = np.concatenate([R.reshape(-1, 3), np.tile(np.array([[.085, st.tip[0] * .01, st.tip[1] * .01]]), (COLS, 1))])
    F = grid_faces(len(R), n)
    o = (len(R) - 1) * n
    F += [[o + j, len(R) * n + j, o + j + 1] for j in range(COLS)]
    u = np.linspace(0, 1, n)
    total = s[-1] + .012
    uv = np.concatenate([np.stack([np.tile(u, len(R)), 1 - np.repeat(s, n) / total], -1),
                         np.stack([(np.arange(COLS) + .5) / COLS, np.zeros(COLS)], -1)])
    return V, F, uv * [.992, .992] + .004, dict(s=s, total=total, z=np.array([q[0] for q in sock_rows(st)]))


def skin_rows(st):
    s = st.sock
    return [st.top, .776, .757, .741, .728, s + .0215, s + .0145, s + .0085, s + .0035, s - .0035]


def build_skin(L, st):
    th = angles()
    zs = np.array(skin_rows(st))
    # 上口往里收，藏进安全裤；下口垫在袜子里
    R = np.array([L.at(th, np.full(len(th), z), press(st, z) - (.0016 if z < st.sock else .0085 * (z == st.top))) for z in zs])
    n = len(th)
    uv = np.stack([np.tile(np.linspace(0, 1, n), len(zs)), np.repeat((zs - zs[-1]) / (zs[0] - zs[-1]), n)], -1)
    return R.reshape(-1, 3), grid_faces(len(zs), n), uv * .992 + .004


# ---- 权重 --------------------------------------------------------------------------------------------
def hip_weights(v):
    """胯和左右大腿的分配，安全裤也用这一份，布和腿才不会互相穿。"""
    x, y, z = np.asarray(v, float).T
    ax = np.abs(x)
    a = np.arctan2(ax, -(y - .002))                                       # 0 前，90° 侧，180° 后
    k = np.sin(a) ** 2
    hi = np.where(a < np.pi / 2, .925, .915) + .030 * k
    lo = np.where(a < np.pi / 2, .835, .815) + .040 * k
    up = 1 - ramp(z, lo, hi)
    up = up * mix(.55, 1.0, ramp(ax, .000, .034))                         # 裆中间留一半给胯
    l = ramp(x, -.022, .022)
    return {"Hips": 1 - up, "LeftUpLeg": up * l, "RightUpLeg": up * (1 - l)}


def leg_weights(v, side):
    """一条腿的权重。side：Left / Right。膝盖前面的分界低一些，弯腿时膝盖骨留在大腿上，不会塌。"""
    x, y, z = np.asarray(v, float).T
    c = np.clip(-(y - .000) / .050, -1, 1)                                # 1 正前，-1 正后
    mid = mix(.496, .487, (c + 1) / 2)
    half = mix(KNEE_BACK, .050, (c + 1) / 2)
    knee = 1 - ramp(z, mid - half, mid + half)
    sole = np.clip((-y - .012) / .03, 0, 1)
    foot = 1 - ramp(z + .012 * c, .090, .140)
    foot = np.maximum(foot, sole * (z < .125))
    toe = ramp(-y, .070, .102) * (z < .09)
    h = hip_weights(v)
    up = 1 - knee
    W = {"Hips": h["Hips"] * up, side + "UpLeg": (1 - h["Hips"]) * up, side + "Leg": knee * (1 - foot),
         side + "Foot": knee * foot * (1 - toe), side + "ToeBase": knee * foot * toe}
    return W


def pair(v, f, uv, name, mat, **kw):
    """镜像出右腿，合成一个部件。"""
    q, g = mesh.mirror_x(v, f)
    V, F = mesh.join([(v, f), (q, g)])
    n = len(v)
    L, R = leg_weights(v, "Left"), leg_weights(v, "Right")
    bones = {}
    for W, o in ((L, 0), (R, n)):
        for k, w in W.items():
            bones.setdefault(k, np.zeros(2 * n))[o:o + n] += w
    return Part(name, V, F, mat, np.concatenate([uv, uv]), bones=bones, **kw)


def build(b=None, st=None, **kw):
    """返回 [皮肤, 袜子]，材质键 "leg_skin"、"leg_sock"。"""
    b, st = b or B.Body(), st or Style(**kw)
    L = Leg(b, st)
    v, f, uv = build_skin(L, st)
    skin = pair(v, f, uv, "leg_skin", "leg_skin", ink=.0009, ink_color=st.skin_ink)
    n = PT.normals(skin.v, skin.f) * [1, 1, .25]                          # 袜口上鼓的那一圈不参与明暗，交界才是一条直线
    skin.normals = n / np.linalg.norm(n, axis=1, keepdims=True)
    v, f, uv, _ = build_sock(L, st)
    sock = pair(v, f, uv, "leg_sock", "leg_sock", ink=.0011, ink_color=st.sock_ink)
    if st.veil:                                                           # 越透的地方那道反光越亮
        z, k = np.array(sorted(st.veil)).T
        sock.gloss = (np.interp(sock.v[:, 2] * 100, z, k) / k.max()) ** 2
    return [skin, sock]


# ---- 贴图 --------------------------------------------------------------------------------------------
def rgb(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], np.float32) / 255


def lay(col, k, m):
    return col + (k - col) * np.clip(m, 0, 1)[..., None]


def stroke(T, Z, pts, w, soft=.45):
    """在 (角度, 高度厘米) 上画一笔：pts 是折线，w 是半宽（厘米），两头收尖。返回 0–1。"""
    P = mesh.catmull(np.array(pts, float), 24) * np.array([5.0, 1.0])       # 一弧度约 5 厘米
    k = np.linspace(0, 1, 24)
    wd = w * np.minimum(np.minimum(k / .35, 1) ** .8, np.minimum((1 - k) / .45, 1))
    X = T * 5.0
    out = np.zeros_like(X)
    box = (X > P[:, 0].min() - 2 * w) & (X < P[:, 0].max() + 2 * w) & (Z > P[:, 1].min() - 2 * w) & (Z < P[:, 1].max() + 2 * w)
    x, z = X[box], Z[box]
    m = np.zeros_like(x)
    for a, b, wa, wb in zip(P[:-1], P[1:], wd[:-1], wd[1:]):
        e = b - a
        t = np.clip(((x - a[0]) * e[0] + (z - a[1]) * e[1]) / (e @ e), 0, 1)
        d, q = np.hypot(x - a[0] - t * e[0], z - a[1] - t * e[1]), wa + (wb - wa) * t + 1e-4
        m = np.maximum(m, 1 - ramp(d, q * (1 - soft), q))
    out[box] = m
    return out


def creases(A, Z):
    """膝盖骨底下两侧、膝窝、脚踝的折痕，0–1。A 角度，Z 高度（厘米）。"""
    k = stroke(A, Z, [(-.62, 52.6), (-.70, 50.8), (-.52, 49.2), (-.18, 48.3)], .42, .9) * .50
    k = np.maximum(k, stroke(A, Z, [(.64, 52.0), (.66, 50.4), (.46, 49.1)], .36, .9) * .42)
    B_ = np.where(A < 0, A + 2 * np.pi, A)
    k = np.maximum(k, stroke(B_, Z, [(2.2, 51.5), (2.8, 50.75), (3.45, 50.6)], .26, .8) * .42)
    k = np.maximum(k, stroke(B_, Z, [(2.85, 49.3), (3.5, 49.2), (4.1, 49.9)], .22, .8) * .34)
    k = np.maximum(k, stroke(A, Z, [(-1.0, 13.9), (-.2, 13.0), (.7, 13.6)], .20, .7) * .50)
    return np.maximum(k, stroke(A, Z, [(-.6, 15.3), (.1, 14.7), (.6, 15.1)], .15, .7) * .36)


def paint_sock(b, st, path, w=1024, h=2048, ss=2):
    L = Leg(b, st)
    v, f, uv, info = build_sock(L, st)
    n = COLS + 1
    m = len(info["s"])
    W, H = w * ss // 2, h * ss // 2                                        # 大面先在一半尺寸上算，细线再在全尺寸上加
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    u, t = ((x + .5) / W - .004) / .992, 1 - ((1 - (y + .5) / H) - .004) / .992
    T = TH0 + u * 2 * np.pi
    s = t * info["total"]
    zr = np.concatenate([info["z"], st.foot[:, 1:4:2].mean(1) * .01])
    Z = np.interp(s, info["s"], zr) * 100                                  # 高度（厘米），脚上只是个大概
    A = (T + np.pi) % (2 * np.pi) - np.pi
    c = {k: rgb(getattr(st, k)) for k in ("main", "dark", "deep", "sheer", "glint")}
    col = np.empty((H, W, 3), np.float32)
    col[:] = c["main"]
    col = lay(col, c["dark"], .14 * ramp(np.abs(A), 1.6, 2.7))
    col = lay(col, c["dark"], .60 * ramp(Z, 34, 11))
    if st.warm:
        k, lo, hi = st.warm
        col = lay(col, c["sheer"], k * ramp(Z, lo, hi) * (.5 + .5 * bell(A, 0, .5)))
    # 撑薄透肉：膝盖、大腿前面、小腿外侧
    sh = .46 * bell(A, .05, .50) * bell(Z, 53.0, 3.6) + .26 * bell(A, .12, .60) * ramp(Z, 48, 60) * ramp(Z, 70.5, 64)
    sh = sh + .30 * bell(A, 1.20, .72) * bell(Z, 40.5, 7.0) + .15 * bell(A, 0, .55) * bell(Z, 38, 10)
    col = lay(col, c["sheer"], np.minimum(sh, .50))
    # 竖着的柔光
    g = .20 * bell(A, .30, .085) * ramp(Z, 54.5, 60) * ramp(Z, 69.4, 65) + .10 * bell(A, .16, .24) * bell(Z, 54.0, 1.3)
    g = g + .15 * bell(A, .24, .075) * ramp(Z, 24, 36) * ramp(Z, 47, 42)
    col = lay(col, c["glint"], g)
    col = lay(col, c["deep"], creases(A, Z))
    img = np.asarray(Image.fromarray((np.clip(col, 0, 1) * 255 + .5).astype("uint8")).resize((w * ss, h * ss), Image.BICUBIC), np.float32) / 255
    # 横向的针织细纹、袜口罗纹
    y, x = np.mgrid[0:h * ss, 0:w * ss].astype(np.float32)
    s = (1 - ((1 - (y + .5) / (h * ss)) - .004) / .992) * info["total"] * 100
    u = ((x + .5) / (w * ss) - .004) / .992
    img *= (1 + .020 * np.sin(s * 2 * np.pi / .16))[..., None]
    s0, s1 = info["s"][3] * 100 - .15, info["s"][5] * 100
    e = (s - s0) / (s1 - s0)
    on = ramp(e, -.06, .0) * ramp(e, 1.02, .97)
    rib = np.sin(u * 2 * np.pi * 116) * .5 + .5
    amp = mix(.20, .05, float(c["main"].mean())) * st.rib                 # 浅色袜子的罗纹要淡
    b_ = c["main"] * (1 - amp * .1 + amp * (2 * ramp(rib, .18, .72) - 1))[..., None]
    b_ = b_ * mix(1 + amp * .45, 1 - amp * .45, ramp(e, .1, .95))[..., None]
    img = img * (1 - on[..., None]) + b_ * on[..., None]
    img = lay(img, c["glint"] * .82, ramp(np.abs(e - .04), .055, .02) * .55)
    img = lay(img, c["deep"], ramp(np.abs(e - 1.02), .055, .02) * .85)
    img = lay(img, c["sheer"], ramp(np.abs(e - 1.12), .06, .02) * .22)
    # 袜口底下被扯出来的几道浅坑
    for a in np.linspace(0, 1, 10)[:-1] + .03:
        d = np.abs((u - a) % 1)
        d = np.minimum(d, 1 - d)
        ln = 1 + (1.5 + .6 * np.sin(a * 57))
        img = lay(img, c["deep"], ramp(d, .011 * np.clip((ln - e) / (ln - 1), 0, 1) + 1e-5, 0) * ramp(e, 1.02, 1.10) * .20)
    Image.fromarray((np.clip(img, 0, 1) * 255 + .5).astype("uint8")).resize((w, h), Image.LANCZOS).save(path)
    return path


def paint_veil(b, st, path, w=1024, h=2048):
    """薄袜子：颜色是纱自己的，正对着看透几成写进 alpha。中间透、两边深不画，是看过去的角度算出来的。"""
    _, _, _, info = build_sock(Leg(b, st), st)
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    u, s = ((x + .5) / w - .004) / .992, (1 - ((1 - (y + .5) / h) - .004) / .992) * info["total"]
    Z = np.interp(s, info["s"], np.concatenate([info["z"], st.foot[:, 1:4:2].mean(1) * .01])) * 100
    A = (TH0 + u * 2 * np.pi + np.pi) % (2 * np.pi) - np.pi
    z, k = np.array(sorted(st.veil), np.float32).T
    thin = np.interp(Z, z, k)
    col = np.empty((h, w, 3), np.float32)
    col[:] = rgb(st.main)
    fold = creases(A, Z) * ramp(Z, 24, 20)                                           # 只留脚踝那几道
    col = lay(col, rgb(st.deep), fold)
    e = (s - info["s"][3]) / (info["s"][5] - info["s"][3])                           # 0 袜口上沿，1 收边的下沿
    thin = thin * (1 - .16 * ramp(e, 1.03, .97)) * (1 - .55 * ramp(np.abs(e - 1.0), .055, .015)) * (1 - .8 * fold) * (1 - .8 * ramp(e, .06, -.02))
    out = np.concatenate([col, thin[..., None]], -1)
    Image.fromarray((np.clip(out, 0, 1) * 255 + .5).astype("uint8"), "RGBA").save(path)
    return path


def paint_skin(st, skin, shade, path, w=1024, h=512, ss=2):
    """乘在肤色上：裙摆的影子、袜口上面被勒出来的一道、膝盖的血色（袜子低于膝盖时才露出来）。"""
    W, H = w * ss, h * ss
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    u, t = ((x + .5) / W - .004) / .992, ((1 - (y + .5) / H) - .004) / .992
    zs = skin_rows(st)
    Z = (zs[-1] + t * (zs[0] - zs[-1])) * 100
    A = (TH0 + u * 2 * np.pi + np.pi) % (2 * np.pi) - np.pi
    col = np.ones((H, W, 3), np.float32)
    warm = np.clip(rgb(st.cast or shade) / rgb(skin), 0, 1)
    d = Z - st.sock * 100
    col = lay(col, warm, .28 * st.pinch * ramp(d, 2.4, .3))
    col = lay(col, warm * np.array([.98, .93, .92], np.float32), ramp(d, .55, .28) * .85 * st.pinch)
    if zs[-1] < .56:
        rose = warm * np.array([1.0, .95, .96], np.float32)
        k, wide, tall = st.rose
        col = lay(col, rose, k * bell(A, .02, wide) * bell(Z, 51.6, tall) + .26 / .46 * k * bell(np.abs(A), 3.14, .7) * bell(Z, 50, 2.6))
        col = lay(col, rose * np.array([.95, .84, .86], np.float32), creases(A, Z) * st.crease)
        col = lay(col, np.ones(3, np.float32), .5 * bell(A, .10, .17) * bell(Z, 53.4, .7))
    if st.hem_shadow:
        # 画得淡：背光面和游戏里的投影会再乘一层，画重了发红
        edge = st.hem_shadow * 100 + .40 * np.sin(A * 2 + .6) + .20 * np.sin(A * 5 + 1.0) + .6 * ramp(np.abs(A), .9, 1.6)
        if st.hem_k:
            col = lay(col, warm, np.interp(Z - edge, *zip(*st.hem_k)).astype(np.float32))
        else:
            col = lay(col, warm, ramp(Z, edge - .05, edge + .05) * .50)
            col = lay(col, warm, ramp(Z, 76.4, 80.5) * .40)
    Image.fromarray((np.clip(col, 0, 1) * 255 + .5).astype("uint8")).resize((w, h), Image.LANCZOS).save(path)
    return path


def mats(texdir, st=None, b=None, **kw):
    b, st = b or B.Body(), st or Style(**kw)
    os.makedirs(texdir, exist_ok=True)
    skin, shade = st.skin, st.skin_shade
    if not skin or not shade:
        import face
        d = face.Style()
        skin, shade = skin or d.skin, shade or d.skin_shade
    return {
        "leg_skin": Mat(skin, shade, paint_skin(st, skin, shade, os.path.join(texdir, "leg_skin.png")), kind="skin"),
        "leg_sock": Mat("#FFFFFF", st.sock_shade, (paint_veil if st.veil else paint_sock)(b, st, os.path.join(texdir, "leg_sock.png")), kind="cloth", sheer=st.sheer if st.veil else None),
    }
