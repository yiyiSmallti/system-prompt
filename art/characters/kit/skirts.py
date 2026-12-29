"""校服裙以外的裙子：直筒裙、大摆长裙、碎褶长裙、百褶长裙、分层长裙、背带裙、连衣裙、长罩衫。

    import skirts
    parts = skirts.build(st=skirts.WEAR["nurse"])       # [skirts（裙身、腰头、里子）, skirts_shorts, skirts_top（上身，有才给）]
    skirts.drape(res["arm"], res["chains"], body)       # 摆好姿势以后调：照引擎的算法把裙摆算到停稳，预览里才看得到布搭在腿上

裙面是 skirt.Cone 那张光滑曲面加一圈褶。左右两半共用贴图，褶的宽窄深浅各随各的，看不出是镜像。
上身是离身体一定松量的一张网，和 shirt.py 同一种铺法、同一套权重，跟别人做的内搭、外套能一起动。
"""
import os
from dataclasses import dataclass, field, replace

import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import map_coordinates

import body as B
import legs
import mesh
import parts as PT
import shirt as S
import skirt as K
from parts import Mat, Part
from skirt import mix, ramp

CHAINS = 12


@dataclass(frozen=True)
class Top:
    """连着的上身。长度是厘米。"""
    neck: str = "round"                 # round 贴着脖子根的圆领；scoop 大圆领；bib 背带裙的前后片加背带
    z: tuple = (104, 110, 114, 119, 124, 130, 137)       # 下面几行松量对应的高度
    ease: tuple = (.9, 1.1, 1.1, 1.0, .9, .8, .6)        # 离身体多远
    sleeve: float = 52.0                # 袖子到哪（离身体中线）
    arm: tuple = ((12, .8), (18, 1.3), (26, 1.5), (34, 1.5), (44, 2.0), (49, 2.6), (52, 1.2))     # 袖子的松量：(离中线, 松量)
    cuff: tuple = (3.0, .55)            # 袖口多宽、离手臂多远
    collar: str = ""                    # peter 圆角翻领；shirt 小尖领；空着只包一道边
    collar_w: float = 5.0
    front: tuple = ()                   # 前襟扣子的高度；给了就画门襟
    gather: tuple = (0, 0)              # 领口、腰上各画多少道碎褶（半边）
    bib: tuple = (8.8, 121.5, 9.6, 116.5)         # 背带裙：前片上沿半宽、高度，后片上沿半宽、高度
    strap: tuple = (7.4, 8.6, 6.8, 3.0)           # 背带：前、肩、后离中线多远，带宽
    over: float = 1.35                  # 背带裙离身体多远，里面要穿 T 恤
    clasp: bool = True                  # 背带接前片的铜扣和方环；False 就是直接缝上去的


@dataclass(frozen=True)
class Style:
    """一条裙子。长度是米。"""
    waist: tuple = (1.0200, 1.0540)     # 腰头下沿、上沿
    hem: float = .460
    hem_r: tuple = (.2000, .1700)       # 下摆半宽、半深
    hem_y: float = .0040
    ease: float = .0056                 # 腰口离身体多远
    hip: float = .0064
    flare: tuple = (.35, 2.4)           # 侧影里多少成走弧线、弧线多急
    folds: str = "soft"                 # none 没有褶；soft 碎褶；box 工字褶；knife 顺风褶（从前中往两边倒）
    count: tuple = (20,)                # 一圈几道褶（双数），分层的每层一个数
    depth: tuple = (.0035, .0140)       # 褶深：腰、下摆
    groove: float = .22                 # box、knife：褶沟在下摆露出多宽，占一道褶的比例
    uneven: float = .30                 # 各道褶宽窄深浅差多少
    wave: float = .0050                 # 下摆整圈慢慢起伏多少
    tiers: tuple = ()                   # 分层：接缝的高度，从上往下
    band: str = "plain"                 # plain 腰头；button 宽腰头带四颗扣；belt 布腰带；seam 只有一道缝；none 没有
    thigh: float = .35                  # 大腿最多带动裙子几成
    calf: float = 0.                    # 长裙后片的下半截让小腿带动几成
    loose: tuple = (.400, .560)         # 大腿带动到哪儿为止（高度，米）；下摆上挂着外套的角、流苏时抬高，它们才跟得住链子
    radius: tuple = (.026, .042, .070)  # 链子离腿多远：两侧、前后、正中，道理见 skirt.py
    inner: tuple = (.5, 3.0)
    feel: tuple = (("stiff", .72), ("limit", 80), ("hinge", True))
    cling: bool = False                 # 贴着腿的直筒裙：权重直接给大腿，不挂链子
    shorts: bool = True
    shorts_hem: float = .7870
    pocket: str = ""                    # slant 斜插袋；cargo 两侧带盖的贴袋；bib 前片一个贴袋
    bell: tuple = (0., 0.)               # 同 skirt.Style 的 bell，借 skirt.py 的裙壳时要读
    top: Top = None
    # 颜色。dark、deep 是折痕两档影子，乘在布的本色上
    main: str = "#3A3E57"
    dark: tuple = (.79, .75, .85)
    deep: tuple = (.56, .52, .66)
    light: float = 1.10
    inside: str = None                  # 里子
    trim: str = None                    # 每层下摆一道镶边
    collar: str = "#FFFFFF"             # 领子和袖口另配的颜色；None 同主色
    stitch: str = "dark"                # dark、light：明线
    button: str = "#8A6A4A"
    print: tuple = ()                   # 碎花：(花瓣, 花心, 叶子, 每平方分米几朵, 花瓣半径厘米)
    shade: str = "#B4AFCF"
    ink: str = "#1E1E30"
    tex: int = 1024
    seed: int = 5


# ---- 褶 ----------------------------------------------------------------------------------------------
def unit(kind, groove, o):
    """一道褶的横截面，从褶面正中到下一道褶面正中：绕腰位置 s、深度占比 d、是不是藏在底下。o 是张开多少。"""
    if kind == "soft":
        return np.array([0, .20, .37, .5, .63, .80]), np.array([0, .10, .46, 1, .46, .10]), np.zeros(6, bool)
    if kind == "box":
        g = groove * (.10 + .90 * o)
        e = .5 - g / 2
        u = e - .10
        s = np.array([0, e * .55, e - .030, e, u, .5])
        d = np.array([0, .01, .05, .26, .86, 1.0])
        h = np.array([0, 0, 0, 0, 1, 1], bool) & np.array([0, 0, 0, 0, 1, 0], bool)
        return np.concatenate([s, 1 - s[4:0:-1]]), np.concatenate([d, d[4:0:-1]]), np.concatenate([h, h[4:0:-1]])
    if kind == "knife":
        g = groove * (.10 + .90 * o)
        e = .66
        s = np.array([0, .34, e - .035, e, e - .20, e + g, mix(e + g, 1, .55)])
        d = np.array([.20, .06, 0, .16, 1.0, .84, .44])
        return s, d, np.array([0, 0, 0, 0, 1, 0, 0], bool)
    n = 2
    return np.arange(n) / n, np.zeros(n), np.zeros(n, bool)


class Shell:
    """一层裙面：从 z0 到 z1，n 道褶。cone 上再往外、往里挪 shift。"""

    def __init__(self, C, st, z0, z1, n, i=0, many=1):
        self.C, self.st, self.z0, self.z1, self.n, self.i, self.many = C, st, z0, z1, n, i, many
        g = np.random.default_rng(st.seed + 17 * i)
        h = n // 2
        self.r = {sd: g.uniform(-1, 1, (3, h + 1)) for sd in (1, -1)}
        for r in self.r.values():
            r[1, 0] = r[1, h] = 0
        self.ph = np.random.default_rng(st.seed).uniform(0, 6.28, 2)
        self._room = {}
        step = np.where(st.hem < .42, .058, .066)
        m = max(3, int(np.ceil((z0 - z1 - .010) / (.070 if many > 1 else step))))
        self.z = np.concatenate([[z0 + (.004 if i == 0 else .010)], np.linspace(z0 - .004, z1 + .010, m + 1), [z1]])
        s, d, hide = unit(st.folds, st.groove, 1)
        self.k = len(s)
        self.hide = np.append(np.tile(hide, h), False)
        # 每列在图上占多宽：下摆附近布真的有多宽
        t, dd = self.section(1, .75)
        P = np.stack([t * C.around(mix(z0, z1, .75)), dd], -1)
        w = np.maximum(np.linalg.norm(np.diff(P, axis=0), axis=1), .0016)
        self.x = np.concatenate([[0], np.cumsum(w)]) / w.sum()

    def f(self, z):
        return np.clip((self.z0 - np.asarray(z, float)) / (self.z0 - self.z1), 0, 1)

    def wide(self, z):
        """这个高度半圈多长（厘米）。"""
        return self.C.around(z) * 50

    def section(self, sd, f):
        """半圈的 (t, 深度)。"""
        st, h, r = self.st, self.n // 2, self.r[sd]
        o = f ** 1.15
        D = mix(*st.depth, o)
        s, d, _ = unit(st.folds, st.groove, o)
        T = (np.arange(h + 1) + st.uneven * .40 * (.35 + .65 * o) * r[1]) / self.n
        t = np.concatenate([mix(T[k], T[k + 1], s) for k in range(h)] + [[T[h]]])
        dep = np.concatenate([d * D * (1 + st.uneven * r[0, k] * (s > 0)) for k in range(h)] + [[d[0] * D]])
        return t, dep

    def room(self, z):
        """胯上裙子贴着身体，褶最多压多深才不碰到安全裤。"""
        z = round(float(z), 5)
        if z not in self._room:
            w, yf, yb, y0 = self.C.b._t(np.clip(z * 100, 78, 130)) * .01
            g = np.abs(self.C.axes(z) - [w, y0 - yf, y0 + yb]).min()
            self._room[z] = float(mix(g - .0030 - (K.slim(z) if self.st.shorts else 0), 9., ramp(z, .80, .70))) if z < self.st.waist[0] else 9.
        return max(self._room[z], .0010)

    def shift(self, f):
        return mix(.0040, -.0080, f) if self.many > 1 and self.i else -.0040 * f if self.many > 1 else 0.

    def ripple(self, t, f):
        g = f * float(self.C.frac(mix(self.z0, self.z1, f)).clip(0, 1))
        a = 2 * np.pi * t
        return -self.st.wave * g * (np.sin(3 * a + self.ph[0]) + .8 * np.sin(5 * a + self.ph[1]))

    def spread(self, t):
        """每道褶里的点匀开，不来回折。"""
        k = np.arange(len(t))
        return np.interp(k, k[::self.k], t[::self.k])

    def deepest(self, z):
        f = float(self.f(z))
        return min(mix(*self.st.depth, f ** 1.15) * (1 + self.st.uneven) * (self.st.folds != "none"), self.room(z)) + self.st.wave * 1.8 * f + self.shift(f)

    def point(self, sd, z):
        f = float(self.f(z))
        t, d = self.section(sd, f)
        if z > self.z0:                                                       # 塞进腰头、上一层底下的一圈
            d = np.full(len(t), .0010 if self.i == 0 else .0070)
            t = self.spread(t)
        d = np.minimum(d, self.room(z))
        if sd < 0:
            t = 1 - t
        lift = (.55 * d + .0014 * np.sin(6 * np.pi * t + self.ph[0]) + .0014 * np.sin(10 * np.pi * t + self.ph[1])) * f ** 2 * (self.st.folds != "none")                                              # 褶底比褶面吊得高一点
        p = self.C.at(t, z, d + self.shift(f) + self.ripple(t, f))
        p[:, 2] += lift
        return p, t

    def normals(self, N, t, sd):
        """每列上下用一样的法线，明暗交界顺着褶走；再往光滑曲面上靠一半，整条裙子还看得出大的明暗。"""
        N = N.reshape(len(self.z), -1, 3)
        u, _, n, _ = self.C.ring(mix(self.z0, self.z1, .6))
        c = np.stack([np.interp(t % 1, u, n[:, i]) for i in (0, 1)] + [np.zeros(len(t))], -1)
        a = N[1:-1].mean(0)
        a[:, 2] = np.median(a[:, 2])
        k = .5 if self.st.folds == "soft" else .35 if self.st.folds != "none" else .7
        a = S.unit(a) * (1 - k) + c * k
        a[[0, -1], 0] = 0
        a = np.where(self.hide[:, None], S.unit(N[1:-1].mean(0)), S.unit(a))
        out = np.repeat(a[None], len(self.z), 0)
        out[-1, :, 2] -= .60
        return S.unit(out).reshape(-1, 3)


def quads(m, n, flip=False):
    f = K.grid_faces(m, n)
    return mesh.flip(f) if flip else f


# ---- 贴图排版（按 1024 说话）------------------------------------------------------------------------------
@dataclass
class Sheet:
    """图集：裙面在上，腰头一条，再下面是上身、袖子、领子和一排色块。"""
    st: Style

    def __post_init__(self):
        big = self.st.top is not None and self.st.top.neck != "bib"
        self.skirt = (0, 0, 1024, 556 if big else 800 if self.st.top is None else 640)
        y = self.skirt[3] + 8
        self.belt = (0, y, 1024, 48)
        self.low = y + 56                                                     # 上身从这里开始
        self.chips = (0, 996, 1024, 28)

    def tier(self, i, n, z0, z1, top, hem):
        x, y, w, h = self.skirt
        a, b = (top - z0) / (top - hem), (top - z1) / (top - hem)
        g = 3
        return x, y + a * h + g, w, (b - a) * h - 2 * g

    def chip(self, k, n):
        """一个纯色块的中心。"""
        return np.tile(uv((k + .5) * 32, self.chips[1] + 14), (n, 1))


CHIP = dict(inside=0, shorts=1, button=2, metal=3, main=4, edge=5, dark=6)


def uv(x, y):
    x, y = np.broadcast_arrays(np.asarray(x, float), np.asarray(y, float))
    return np.stack([x / 1024, 1 - y / 1024], -1).reshape(-1, 2)


class Bag:
    """攒零件：点、面、贴图坐标、绕腰位置和高度（算飘动权重用；z 给 9 就全跟身体）、描边、法线。"""

    def __init__(self):
        self.v, self.f, self.u, self.t, self.z, self.k, self.n, self.fix = [], [], [], [], [], [], 0, []

    def add(self, v, f, u, t=None, z=None, ink=1.):
        v = np.asarray(v, float).reshape(-1, 3)
        o, m = self.n, len(v)
        self.v.append(v), self.u.append(u), self.k.append(np.broadcast_to(ink, m).astype(float))
        self.t.append(np.zeros(m) if t is None else np.asarray(t, float).ravel())
        self.z.append(np.full(m, 9.) if t is None else v[:, 2] if z is None else np.asarray(z, float).ravel())
        self.f += [[int(i) + o for i in q] for q in f]
        self.n += m
        return o


# ---- 权重 --------------------------------------------------------------------------------------------
def torso_w(v):
    """躯干权重，和 shirt.skin_weights 的衣身同一条曲线，里外几层才一起动。返回 {骨: w}。"""
    x, y, z = np.abs(v[:, 0]) * 100, v[:, 1] * 100, v[:, 2] * 100
    s1 = S.step(104.8, 109.6, z)
    s2 = np.minimum(s1, S.step(103.5, 113.5, z))
    s3 = np.minimum(s2, S.step(114, 124, z))
    g = s3 * S._girdle(x, y, z)
    L = S.step(-.5, .5, v[:, 0] * 100)
    return {"Hips": 1 - s1, "Spine": s1 - s2, "Spine1": s2 - s3, "Spine2": s3 - g, "LeftShoulder": g * L, "RightShoulder": g * (1 - L)}


def link_points(st, t):
    """飘动链的节点高度，(点, 节点)。坐下时布从腰上搭过大腿再垂下来：前面走得近，折在膝盖上的那处布比膝盖高；
    后面要先落到坐面，那处比膝盖低。所以前、侧、后的节点高度不一样，弯折才都落在膝盖上。"""
    top = min(st.waist[0], 1.020)
    if st.hem < .42:
        T = np.array([(top, .940, .785, .625, st.hem), (top, .895, .715, .530, st.hem), (top, .845, .640, .435, st.hem)])
    else:
        d = top - st.hem
        T = np.repeat([(top, top - .258 * d, top - .627 * d, st.hem)], 3, 0)
    c = np.cos(2 * np.pi * np.asarray(t, float))[..., None]
    return np.where(c > 0, mix(T[1], T[0], np.abs(c)), mix(T[1], T[2], np.abs(c)))


def chain_weights(t, z, st):
    """返回 (留给身体的那份, W[点, 链, 节])。每点最多三根链骨。"""
    t, z = np.asarray(t, float) % 1, np.asarray(z, float)
    J = link_points(st, t).T
    n = len(J) - 1
    u = t * CHAINS
    j0 = np.floor(u).astype(int) % CHAINS
    a = 1 - (u - np.floor(u))
    step = lambda a_, b_: (lambda k: k * k * (3 - 2 * k))(np.clip((z - a_) / (b_ - a_), 0, 1))
    q = step(J[0] - .001, J[0] - .030)
    for i in range(1, n):
        q = q + step(J[i] + np.minimum(.045, .42 * (J[i - 1] - J[i])), J[i] - np.minimum(.045, .42 * (J[i] - J[i + 1])))
    lo = np.clip(np.floor(q), 0, n - 1).astype(int)
    b = 1 - (q - lo)
    W = np.zeros((len(t), CHAINS, n))
    rest = np.where(lo == 0, b, 0.)
    i, j1, m = np.arange(len(t)), (j0 + 1) % CHAINS, np.minimum(a, b)
    for j, s, w in ((j0, lo, m), (j0, lo + 1, a - m), (j1, lo, b - m), (j1, lo + 1, 1 - np.maximum(a, b))):
        ok = s > 0
        W[i[ok], j[ok], s[ok] - 1] += np.where(lo == 0, np.where(j == j0, a, 1 - a) * (1 - b), w)[ok]
    return rest, W


def thigh_share(t, z, st):
    """大腿直接带动几成，曲线同 skirt.thigh_share；长裙到膝盖上面收回去，小腿往后折时裙子不会还跟着大腿。"""
    t = np.asarray(t, float) % 1
    w = np.interp(np.minimum(t, 1 - t), [0, .042, .083, .125, .160, .20, .25, .32, .42, .46, .5], [0, .30, .68, .95, 1.0, .82, .60, .46, .46, .36, 0])
    w = w * st.thigh * ramp(z, .930, .775) * ramp(z, *st.loose)
    return np.where(t < .5, w, 0), np.where(t < .5, 0, w)


def cling(v, t, z, st):
    """直筒裙贴着腿，不挂飘动链：左右两半各跟自己那条大腿，前后正中让出一条过渡，迈开步子时绷在两腿之间。"""
    t = np.asarray(t, float) % 1
    x = np.minimum(t, 1 - t)                                                  # 0 正前，.5 正后
    c = np.cos(2 * np.pi * x)
    # 和安全裤（legs.hip_weights）同一条分界，坐下时臀部那一圈里外一起转
    up = 1 - S.step(np.where(c > 0, .835, .815) + .040 * (1 - c * c), np.where(c > 0, .925, .915) + .030 * (1 - c * c), z)
    wide = np.where(c > 0, .070, .090)
    d = np.minimum(x, .5 - x)
    own = .5 + .5 * np.sin(np.pi / 2 * np.clip(d / wide, 0, 1))
    calf = ramp(z, .540, .440) * ramp(-c, -.2, .8) * .45                       # 膝盖后面的下摆让小腿顶开一点
    keep = 1 - up
    bones = {k: w * keep for k, w in torso_w(v).items()}
    for s_, w in (("Left", np.where(t < .5, own, 1 - own)), ("Right", np.where(t < .5, 1 - own, own))):
        bones[s_ + "UpLeg"], bones[s_ + "Leg"] = up * w * (1 - calf), up * w * calf
    return bones


def springs(C, v, t, z, st):
    if st.cling:
        return cling(v, t, z, st), []
    rest, W = chain_weights(t, z, st)
    L, R = thigh_share(t, z, st)
    c = np.cos(2 * np.pi * np.asarray(t, float))
    calf = st.calf * ramp(z, .530, .370) * ramp(-c, -.1, .55) * ramp(np.abs(np.sin(2 * np.pi * np.asarray(t, float))), 0, .45)     # 跑起来小腿往后折，后片只靠链子顶不住
    calf = np.where(z > 5, 0, calf)
    lf = np.asarray(t, float) % 1 < .5
    keep = 1 - L - R - calf
    bones = {k: w * rest * keep for k, w in torso_w(v).items()}
    bones.update({"LeftUpLeg": L, "RightUpLeg": R, "LeftLeg": np.where(lf, calf, 0), "RightLeg": np.where(lf, 0, calf)})
    out = []
    for j in range(CHAINS):
        pts = [tuple(float(q) for q in C.at(np.array([j / CHAINS]), h)[0]) for h in link_points(st, j / CHAINS)]
        c = abs(np.cos(2 * np.pi * j / CHAINS))
        r = st.radius[2] if c > .99 else mix(*st.radius[:2], ramp(c, .25, .6))
        feel = dict(st.feel, inner=round(float(mix(*st.inner, c ** 1.5)), 2), radius=round(float(r), 3))
        feel["wrap"] = True                                                  # 坐下时裹着腿走，见 drape
        out.append(dict(name=f"skirt{j:02d}", parent="Hips", points=pts, w={i: W[:, j, i] * keep for i in range(len(pts) - 1)}, feel=feel))
    return bones, out


# ---- 裙身 --------------------------------------------------------------------------------------------
def shells(C, st):
    z = [st.waist[0], *st.tiers, st.hem]
    n = len(z) - 1
    c = [st.count[min(i, len(st.count) - 1)] for i in range(n)]
    return [Shell(C, st, z[i], z[i + 1], c[i], i, n) for i in range(n)]


def skirt_body(bag, C, st, sheet, sh):
    x0, y0, w, h = sheet.tier(sh.i, sh.many, sh.z0, sh.z1, st.waist[0], st.hem)
    last = sh.i == sh.many - 1
    for sd in (1, -1):
        rows = [sh.point(sd, z) for z in sh.z]
        P, T = np.array([p for p, _ in rows]), np.array([t for _, t in rows])
        m, n = P.shape[:2]
        U = np.stack([uv(x0 + 1.5 + sh.x * (w - 3), y0 + (sh.z0 - z) / (sh.z0 - sh.z1) * (h - 1)) for z in sh.z])
        U[:, :, 1] = np.minimum(U[:, :, 1], 1 - (y0 - 2) / 1024)
        ink = np.tile(np.where(sh.hide, 0., 1.), (m, 1))
        ink[0] = 0
        o = bag.add(P, quads(m, n, sd < 0), U.reshape(-1, 2), T, ink=ink.ravel())
        N = PT.normals(P.reshape(-1, 3), quads(m, n, sd < 0))
        bag.fix.append((o, sh.normals(N, T[len(T) // 2], sd)))
        # 下摆往里折进去的一道，褶和里子之间就不漏了
        deep = sh.deepest(sh.z1) + .0030
        t = sh.spread(T[-1])
        if sh.many > 1:
            deep = sh.shift(1.) + st.depth[1] * (1 + st.uneven) + .003 + sh.ripple(t, 1.)
        up = np.repeat((P[-1][:, 2] - sh.z1)[:, None], 3, 1) * [0, 0, 1]
        R = np.array([P[-1], C.at(t, sh.z1 + .0030, deep) + up, C.at(t, sh.z1 + (.020 if last else .017), deep) + up])
        bag.add(R, quads(3, n, sd < 0), sheet.chip(CHIP["inside"], 3 * n), np.tile(t, 3), ink=0)


def lining(bag, b, C, st, sheet, sh, cols=36):
    """里子：褶里面的一层光面，上沿收进安全裤（没有安全裤就到腰）。"""
    top = .800 if st.shorts else .93
    zs = np.arange(st.hem + .010, top - .05, .080)
    t = np.linspace(0, 1, cols + 1)
    P = []
    for z in zs:
        s = next(q for q in sh if z >= q.z1 - 1e-9)
        d = s.deepest(z) + .0040 - (.0015 if z == zs[0] else 0)
        if s.many > 1:
            d = max(d, st.depth[1] * (1 + st.uneven) + .002)
        P.append(C.at(t, z, d))
    z = top
    q, y0 = C.at(t, z), b._t(z * 100)[3] * .01
    P.append(b.torso_at(np.arctan2(q[:, 0], y0 - q[:, 1]), np.full(cols + 1, z), -.0040) if st.shorts else C.at(t, z, .0050))
    if st.cling:                                                              # 贴身的裙子里外只隔几毫米，里子和面子用同一套格子，弯起来才不会互相穿
        g = sh[0]
        t = np.concatenate([g.section(1, 1.)[0], 1 - g.section(1, 1.)[0][::-1][1:]])
        zs = [z_ for z_ in g.z[::-1][1:] if z_ < .93]
        P = [C.at(t, z_, .0035 + .0065 * ramp(np.abs((t * 2 + .5) % 1 - .5), .20, .08)) for z_ in zs]                   # 两腿之间绷着的那片离远一点
        cols = len(t) - 1
    m = len(P)
    P = np.array(P)
    zz = P[..., 2].copy()
    o = bag.add(P, quads(m, cols + 1), sheet.chip(CHIP["inside"], m * (cols + 1)), np.tile(t, m), zz, 0)          # 从下往上排，朝里
    if st.shorts and not st.cling:
        bag.hip = slice(o + (m - 1) * (cols + 1), o + m * (cols + 1))         # 收口的一圈跟安全裤走


def ring_band(bag, C, st, sheet, cols=44):
    z0, z1 = st.waist
    x, y, w, h = sheet.belt
    if st.band == "seam":
        z0, z1 = z0 - .004, z0 + .006
    th = {"belt": .0050, "seam": .0022}.get(st.band, .0024)
    e = .0016
    prof = [(.0002, z0 + .0014), (th - .0008, z0 - .0006), (th, z0 + .0010), (th, z1 - .0018), (th - .0010, z1), (-.0040, z1 - .0004), (-.0044, z1 - .0050)]
    if st.band == "belt":                                                     # 布腰带：中间勒进去一点，上下鼓
        prof[3:3] = [(th + .0012, mix(z0, z1, .22)), (th - .0004, mix(z0, z1, .50)), (th + .0010, mix(z0, z1, .80))]
    t = np.linspace(0, 1, cols + 1)
    P = np.array([C.at(t, z, -o) for o, z in prof])[::-1]
    v = np.linspace(1, h - 1, len(prof))
    zs = np.array([z for _, z in prof])[::-1]
    front = np.clip((z1 - zs) / (z1 - z0), 0, 1) * (h - 14) + 7
    front[0], front[1], front[-1] = 1, 4, h - 1
    U = np.stack([uv(1 + t * (w - 2), y + q) for q in front])
    m = len(prof)
    o = bag.add(P, quads(m, cols + 1), U.reshape(-1, 2), ink=1.)
    bag.fix.append((o, None))                                                 # 法线取水平
    bag.level = (o, m, cols + 1)
    if st.band == "button":
        for a in (.026, .058):
            for q in (.30, .72):
                stud(bag, C, sheet, a, mix(z0, z1, q), th, .0062)


def stud(bag, C, sheet, t, z, off, r, n=8, chip="button", at=None):
    """一颗扣子。at 给 (中心, 法线)，不给就钉在裙面上。"""
    if at is None:
        c = C.at(np.array([t]), z, -off)[0]
        nn = S.unit(C.at(np.array([t]), z, -1 - off)[0] - c)
    else:
        c, nn = at
    a = S.unit(np.cross([0, 0, 1.], nn))
    b_ = np.cross(nn, a)
    k = np.linspace(0, 2 * np.pi, n + 1)[:-1]
    ring = lambda r_, h: c + nn * h + (a * np.cos(k)[:, None] + b_ * np.sin(k)[:, None]) * r_
    V = np.concatenate([ring(r * .96, -.0004), ring(r, .0010), ring(r * .72, .0017), [c + nn * .0011]])
    F = [[i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j] for i in range(2) for j in range(n)] + [[2 * n + j, 2 * n + (j + 1) % n, 3 * n] for j in range(n)]
    x = (CHIP[chip] + .5) * 32
    U = np.concatenate([uv(x + 11 * q * np.cos(k), sheet.chips[1] + 14 - 11 * q * np.sin(k)) for q in (1, .92, .62)] + [uv(x, sheet.chips[1] + 14)])
    return bag.add(V, F, U, ink=.6)


# ---- 上身 --------------------------------------------------------------------------------------------
NF, NR, NK = 10, 8, 5                     # 前（后）半圈几列、腋下到肩几行、领口占几列
NECK = {
    "round": dict(V=(0, -5.0, 133.9), nf=[(2.7, -4.0, 134.2), (4.4, -2.0, 135.3), (5.3, .6, 136.3)], N=(5.6, 3.3, 136.7), nb=[(4.8, 6.2, 137.0), (2.6, 8.3, 136.8)], C=(0, 8.8, 136.7), sh=[(11.4, 2.2, 134.4), (9.0, 2.6, 135.4), (7.2, 3.0, 136.2)]),
    "scoop": dict(V=(0, -7.2, 131.2), nf=[(3.0, -6.2, 131.5), (5.4, -4.0, 132.9), (6.8, -1.0, 134.5)], N=(7.3, 2.6, 135.6), nb=[(5.8, 6.4, 135.6), (3.0, 8.6, 135.0)], C=(0, 9.3, 134.8), sh=[(12.2, 2.2, 134.0), (10.6, 2.4, 134.6), (9.0, 2.5, 135.2)]),
}


class Bodice:
    """连着的上身：一张网，左右对称。坐标厘米。grid 里是每块布的点号，cm 是每块布摊平后的坐标。"""

    def __init__(self, b, C, st):
        tp = self.tp = st.top
        self.b, self.C, self.st = b, C, st
        F = self.F = S.Form(b)
        ease = S.table(np.array(tp.z, float), np.array(tp.ease, float))
        X, A = np.array(tp.arm, float).T
        arm = S.table(X, A)

        def off(p):
            ax = np.abs(p[..., 0])
            close = np.sqrt(np.clip(1 - np.clip(1 - (tp.sleeve - tp.cuff[0] - ax) / 4.6, 0, 1) ** 2, 0, 1))         # 袖口上面鼓着收拢
            w = S.step(12.0, 17.0, ax)
            cap = .5 * S.step(5, 12, ax) * S.step(27, 13.5, ax) * S.step(124, 133, p[..., 2])
            return ease(p[..., 2]) * (1 - w) + mix(tp.cuff[1], arm(ax), close) * w + cap
        P, n = [], 0

        def add(q):
            nonlocal n
            q = np.asarray(q, float).reshape(-1, 3)
            P.append(q)
            n += len(q)
            return np.arange(n - len(q), n)
        t = np.linspace(0, .5, 2 * NF + 1)
        zb = st.waist[0] * 100 + (0 if st.band == "none" else .8)
        zs = np.linspace(zb, 119.4, max(4, int(round((119.4 - zb) / 2.6)) + 1))
        low = []
        for z in zs:
            c = C.at(t, z * .01) * 100
            q = F.put(c, off, 8, (1, 1, 0))
            k = S.step(zb + 7, zb, z) if st.band == "none" else 0.
            low.append(add(c * k + q * (1 - k)))
        q = C.at(t, 1.209) * 100
        q[:, 2] += .7 * np.sin(2 * np.pi * t) ** 6
        q[NF, 0] = 14.6
        low = np.array(low + [add(F.put(q, off, 12, (1, 1, 0)))])
        Q = np.concatenate(P)
        nk = NECK[tp.neck]
        lin = lambda k: np.linspace(0, 1, k + 1)
        on = lambda *p: F.put(np.array(p, float), off)
        curve = lambda p, k: S.along(F.put(mesh.catmull(np.asarray(p, float), 200), off), lin(k))
        U, Sh, N, V, Cb = Q[low[-1][NF]], on((13.4, 2.0, 133.6))[0], on(nk["N"])[0], on(nk["V"])[0], on(nk["C"])[0]
        hf = curve([U, *on((12.9, -2.4, 123.2), (12.15, -3.6, 127.0), (12.5, -2.0, 131.3)), Sh], NR)
        hb = curve([U, *on((13.1, 6.0, 123.2), (12.5, 7.4, 127.0), (12.9, 6.0, 131.3)), Sh], NR)
        sh = curve([Sh, *on(*nk["sh"]), N], NF - NK)
        nf = curve([V, *on(*nk["nf"]), N], NK)
        nb = curve([N, *on(*nk["nb"]), Cb], NK)
        cf = curve([Q[low[-1][0]], *on((0, -10.2, 124), (0, -8.6, 128)), V], NR)
        cb = curve([Q[low[-1][-1]], *on((0, 10.6, 125), (0, 10.4, 130)), Cb], NR)
        cf[:, 0] = cb[:, 0] = 0

        def coons(bot, tp_, lf, rt):
            a, u = lin(len(lf) - 1)[:, None, None], lin(len(bot) - 1)[None, :, None]
            return (1 - a) * bot[None] + a * tp_[None] + (1 - u) * lf[:, None] + u * rt[:, None] - (
                (1 - a) * ((1 - u) * bot[0] + u * bot[-1]) + a * ((1 - u) * tp_[0] + u * tp_[-1]))
        gf = coons(Q[low[-1][:NF + 1]], np.concatenate([nf, sh[::-1][1:]]), cf, hf)
        gb = coons(Q[low[-1][NF:]], np.concatenate([sh, nb[1:]]), hb, cb)
        FU, BU = np.zeros((NR + 1, NF + 1), int), np.zeros((NR + 1, NF + 1), int)
        FU[0], BU[0] = low[-1][:NF + 1], low[-1][NF:]
        for j in range(1, NR + 1):
            FU[j] = add(gf[j])
        for j in range(1, NR):
            BU[j, 0], BU[j, 1:] = FU[j, NF], 0
        m = NF - NK
        for j in range(1, NR):
            BU[j] = add(gb[j])
        BU[NR][:m + 1] = FU[NR][NK:][::-1]
        BU[NR][m + 1:] = add(gb[NR][m + 1:])
        loop = np.concatenate([[low[-1][NF]], FU[1:NR, NF], [FU[NR, NF]], BU[1:NR, 0][::-1]])
        M = 2 * NR
        A = np.concatenate(P)[loop]
        cy, cz = 1.95, 127.6
        a0 = np.unwrap(np.arctan2(-(A[:, 1] - cy), -(A[:, 2] - cz)))
        a1 = np.arange(M) * 2 * np.pi / M
        end = tp.sleeve
        top = end - tp.cuff[0]
        X = np.concatenate([np.linspace(19.0, top - 4.2, max(3, int(round((top - 23.2) / 2.7)) + 1)), top - np.array([2.6, 1.3, .45, 0])])
        rings, pre, lim = [loop], 4, b.arm[:, 0]
        for k in range(1, pre + len(X)):
            w = min(k / pre, 1.)
            x = A[:, 0] + (X[0] - A[:, 0]) * w if k < pre else np.full(M, X[k - pre])
            a = a0 + (a1 - a0) * S.step(0, 1.2, w)
            rz, ry, z0, y0 = np.moveaxis(b._a(np.clip(x, lim.min(), lim.max())), -1, 0)
            r = np.hypot(ry * np.sin(a), rz * np.cos(a)) + 1.
            q = F.put(np.stack([x, y0 - r * np.sin(a), z0 - r * np.cos(a)], -1), off, 10, (0, 1, 1) if k >= pre else (.3, 1, 1))
            if k >= pre:                                                    # 松的袖子是垂着的：多出来的布挂在下面
                sag = np.clip(arm(x[0]) - .9, 0, 3) * .40
                q[:, 2] -= sag * (.4 + .6 * np.cos(a))
            if k == pre + len(X) - 1:                                       # 收进袖口
                r = np.hypot(ry * np.sin(a), rz * np.cos(a)) * 0
                q[:, 1], q[:, 2] = y0 - (ry + tp.cuff[1] - .10) * np.sin(a), z0 - (rz + tp.cuff[1] - .10) * np.cos(a)
            rings.append(add(q))
        rings = np.array(rings)
        Q = np.concatenate(P)
        fc = S._quads(low) + S._quads(FU) + S._quads(BU) + [q[::-1] for q in S._quads(rings, True)]
        e = np.array([(f[i], f[(i + 1) % 4]) for f in fc for i in range(4)])
        e = np.concatenate([e, e[:, ::-1]])
        deg = np.bincount(e[:, 0], minlength=len(Q))[:, None]
        fix = np.zeros(len(Q), bool)
        for g in (low[:-2], loop, FU[NR], BU[NR], rings[7:]):
            fix[np.ravel(g)] = True
        mid = np.concatenate([low[:, 0], FU[:, 0], low[:, -1], BU[:, -1]])
        for it in range(40):
            g = np.zeros_like(Q)
            np.add.at(g, e[:, 0], Q[e[:, 1]])
            g /= deg
            g[mid, 0] = 0
            Q = np.where(fix[:, None], Q, (Q + g) / 2)
            if it % 5 == 4:
                Q[~fix] = F.put(Q[~fix], off, 3)
                Q[mid, 0] = 0
        # 领口翻进去
        lips = []
        for ed, pv in ((FU[NR][:NK + 1], FU[NR - 1][:NK + 1]), (BU[NR][m:], BU[NR - 1][m:])):
            d = S.unit(Q[pv] - Q[ed])
            o = off(Q[ed])
            lips.append((F.put(Q[ed] - d * .05, o - .17, 4), F.put(Q[ed] + d * 1.3, .2, 4)))
        ids = []
        for l1, l2 in lips:
            ids.append(np.stack([np.arange(len(Q), len(Q) + len(l1)), np.arange(len(Q) + len(l1), len(Q) + 2 * len(l1))]))
            Q = np.concatenate([Q, l1, l2])
        ids[1][:, 0] = ids[0][:, -1]
        # 右半边
        mid = np.unique(np.concatenate([mid, ids[0][:, 0], ids[1][:, -1]]))
        Q[mid, 0] = 0
        other = np.setdiff1d(np.arange(len(Q)), mid)
        to = np.arange(len(Q))
        to[other] = len(Q) + np.arange(len(other))
        self.v = np.concatenate([Q, Q[other] * [-1, 1, 1]])
        G = dict(low=low, FU=FU, BU=BU, rings=rings, lf=ids[0], lb=ids[1])
        self.g = {1: G, -1: {k: to[a] for k, a in G.items()}}
        self.off, self.m = off, m
        fcs = []
        for sd in (1, -1):
            g = self.g[sd]
            r = S._quads(g["low"]) + S._quads(g["FU"]) + S._quads(g["BU"]) + [q[::-1] for q in S._quads(g["rings"], True)]
            r += S._quads(np.concatenate([g["FU"][-1:, :NK + 1], g["lf"]])) + S._quads(np.concatenate([g["BU"][-1:, m:], g["lb"]]))
            fcs += r if sd > 0 else [k[::-1] for k in r]
        self.base, self.weld_faces = self.v, fcs
        self.w, self.names = S.skin_weights(self)
        self.layout()

    def layout(self):
        """摊平：前片从前中量起，后片从后中量起，袖子从袖底剪开。"""
        P, g = self.v, self.g[1]
        cum = lambda G, ax: np.concatenate([np.zeros_like(np.take(G, [0], ax), float), np.cumsum(np.linalg.norm(np.diff(P[G], axis=ax), axis=-1), ax)], ax)
        self.grid, self.cm = {}, {}
        for key, U, L, cols in (("front", g["FU"], g["low"][:, :NF + 1], slice(0, NF + 1)), ("back", g["BU"][:, ::-1], g["low"][:, NF:][:, ::-1], slice(0, NF + 1))):
            G = np.concatenate([L, U[1:]])
            u = cum(G, 1)
            v = cum(G, 0).mean(1)[:, None] * np.ones(G.shape[1])
            v[len(L):] = v[len(L) - 1] + cum(G[len(L) - 1:], 0)[1:] * .55 + cum(G[len(L) - 1:], 0)[1:].mean(1)[:, None] * .45
            self.grid[key], self.cm[key] = G, np.stack([u, v], -1)
        R = np.concatenate([g["rings"], g["rings"][:, :1]], 1)
        a = cum(R, 1)
        per = a[:, -1].max()
        u = a / a[:, -1:] * per * .5 + a * .5 + (per - a[:, -1:]) * .25
        l = cum(R, 0)
        self.grid["sleeve"], self.cm["sleeve"] = R, np.stack([u, l.mean(1)[:, None] * .6 + l * .4], -1)

    def at(self, key, i, j):
        """布上第 i 行第 j 列（可以是小数）摊平后在哪。"""
        q = np.stack(np.broadcast_arrays(np.asarray(i, float), np.asarray(j, float)))
        c = self.cm[key]
        return np.stack([map_coordinates(c[..., k], q.reshape(2, -1), order=1, mode="nearest").reshape(q.shape[1:]) for k in (0, 1)], -1)


class Cell:
    """图上的一格：厘米 -> 1024 图上的位置。"""

    def __init__(self, x, y, w, h, q):
        q = np.asarray(q, float).reshape(-1, 2)
        self.x, self.y, self.w, self.h = x, y, w, h
        self.lo, hi = q.min(0) - .15, q.max(0) + .15
        self.s = min(w / (hi - self.lo)[0], h / (hi - self.lo)[1])
        self.sx = w / (hi - self.lo)[0]                                       # 两个方向各自铺满
        self.sy = h / (hi - self.lo)[1]
        self.hi = hi

    def uv(self, q):
        q = np.asarray(q, float).reshape(-1, 2)
        return uv(self.x + (q[:, 0] - self.lo[0]) * self.sx, self.y + (self.hi[1] - q[:, 1]) * self.sy)


def leaf(bd, st):
    """翻领的一片（左半边）：从领口往外翻下来。返回 (行, 列, 3) 厘米：列从前中到后中。"""
    tp, F, off = st.top, bd.F, bd.off
    g = bd.g[1]
    ed = np.concatenate([g["FU"][NR][:NK + 1], g["BU"][NR][bd.m + 1:]])
    E = S.along(mesh.catmull(bd.v[ed], 200), np.linspace(.012, 1, 15))
    E[-1, 0] = 0
    k = np.linspace(0, 1, 15)
    W = tp.collar_w
    c = np.array([0, 3.0])
    out = E - np.array([0, 2.6, 0])
    out = np.stack([E[:, 0], E[:, 1] - c[1], np.zeros(15)], -1)
    out = S.unit(out)
    if tp.collar == "peter":
        q = np.clip(k / .30, 0, 1)
        w = W * (.20 + .80 * np.sqrt(1 - (1 - q) ** 2)) * (1 - .06 * k)          # 前角是圆的
        turn = np.array([.62, -.10, 0]) * W * ((1 - S.step(0, .30, k)))[:, None] * .22
    else:
        w = W * (1 + .22 * np.exp(-(k / .10) ** 2)) * (1 - .10 * k)
        turn = np.array([.42, 0, 0]) * W * ((1 - S.step(0, .22, k)))[:, None]
    rise = .9 if tp.collar == "peter" else 1.6
    rows = [F.put(E + [0, 0, -.2], lambda p: off(p) - .10, 4), E + [0, 0, rise * .55] - out * .12, E + [0, 0, rise] + out * .10, E + [0, 0, rise * .75] + out * .55]
    for a in (.30, .55, .80, 1.0):
        q = E + out * (w * a)[:, None] * .80 + turn * a + np.array([0, 0, -1.]) * (w * a)[:, None] * .62
        q = F.put(q, lambda p: off(p) + mix(.62, .30, a), 8)
        rows.append(q)
    rows.append(F.put(rows[-1] - out * .08, lambda p: off(p) + .08, 4))
    R = np.array(rows)
    R[:, -1, 0] = 0
    return R


def cuffs(bd, st, sd):
    """袖口一圈布：外面、下沿、翻进去。"""
    tp, b = st.top, bd.b
    w, o = tp.cuff
    e = tp.sleeve
    a = np.linspace(0, 2 * np.pi, 17)
    rows = []
    for x, d in ((e - w + .30, o - .30), (e - w - .18, o + .10), (e - w + .12, o + .24), (e - .15, o + .22), (e, o + .08), (e - .05, o - .12), (e - w * .7, o - .22)):
        rz, ry, cz, cy = b._a(np.clip(x, b.arm[0, 0], b.arm[-1, 0]))
        rows.append(np.stack([np.full(17, x), cy - (ry + d) * np.sin(a), cz - (rz + d) * np.cos(a)], -1))
    P = np.array(rows) * [sd, 1, 1]
    return P


def bodice(bag, b, C, st, sheet):
    """上身并进 bag 里。返回 (Bodice, 各格)，权重写进 bag.own。"""
    bd = Bodice(b, C, st)
    y, h = sheet.low, 996 - sheet.low - 6
    cells = {"front": Cell(4, y, 262, h, bd.cm["front"]), "back": Cell(270, y, 262, h, bd.cm["back"]), "sleeve": Cell(536, y, 318, h, bd.cm["sleeve"])}
    own = []

    def put(v, f, u, w, ink=1.):
        own.append((bag.add(np.asarray(v).reshape(-1, 3) * .01, f, u, ink=ink), w))
    for sd in (1, -1):
        g = bd.g[sd]
        for key in ("front", "back", "sleeve"):
            G = {"front": np.concatenate([g["low"][:, :NF + 1], g["FU"][1:]]), "back": np.concatenate([g["low"][:, NF:], g["BU"][1:]])[:, ::-1],
                 "sleeve": np.concatenate([g["rings"], g["rings"][:, :1]], 1)}[key]
            m, n = G.shape
            fl = (key != "front") ^ (sd < 0)
            put(bd.v[G], mesh.flip(S._quads(np.arange(m * n).reshape(m, n))) if fl else S._quads(np.arange(m * n).reshape(m, n)), cells[key].uv(bd.cm[key]), bd.w[G.ravel()])
        for ed, lip in ((g["FU"][-1:, :NK + 1], g["lf"]), (g["BU"][-1:, bd.m:], g["lb"])):
            G = np.concatenate([ed, lip])
            m, n = G.shape
            f = S._quads(np.arange(m * n).reshape(m, n))
            put(bd.v[G], mesh.flip(f) if sd < 0 else f, sheet.chip(CHIP["edge"], m * n), bd.w[G.ravel()], np.repeat([1., .5, 0], n))
        # 袖口
        P = cuffs(bd, st, sd)
        m, n = P.shape[:2]
        x = np.abs(P[..., 0]).ravel()
        fo = S.step(26.8, 36.8, x)
        hd = S._wrist(b, x)
        w = np.zeros((m * n, len(bd.names)))
        s = "Left" if sd > 0 else "Right"
        for k, q in (("Arm", 1 - fo), ("ForeArm", fo - hd), ("Hand", hd)):
            w[:, bd.names.index(s + k)] = q
        c = (862, y + 150, 156, 40)
        u = np.stack([uv(c[0] + np.linspace(1, c[2] - 1, n), c[1] + q * c[3]) for q in (.0, .05, .14, .86, .95, 1, 1)]).reshape(-1, 2)
        f = quads(m, n)
        put(P, f if sd > 0 else mesh.flip(f), u, w)
        if st.top.collar:
            R = leaf(bd, st) * [sd, 1, 1]
            m, n = R.shape[:2]
            c = (862, y, 156, 140)
            u = np.stack([uv(c[0] + np.linspace(1, c[2] - 1, n), c[1] + q * c[3]) for q in (.0, .06, .14, .22, .42, .62, .82, .97, 1)]).reshape(-1, 2)
            f = quads(m, n)
            near = nearest_w(bd, R.reshape(-1, 3))
            put(R, f if sd > 0 else mesh.flip(f), u, near)
    if st.top.front:
        col = np.concatenate([bd.grid["front"][:, 0]])
        for z in st.top.front:
            if z < bd.v[col[0], 2]:
                stud(bag, C, sheet, 0, z * .01, .0006, .0056)
            else:
                p = np.array([np.interp(z, bd.v[col, 2], bd.v[col, k]) for k in range(3)])
                d = np.array([np.interp(z + 1, bd.v[col, 2], bd.v[col, k]) for k in range(3)]) - p
                nn = S.unit(np.array([0, -d[2], d[1]]))
                own.append((stud(bag, C, sheet, 0, 0, 0, .0056, at=(p * .01 + nn * .0006, nn)), nearest_w(bd, np.repeat(p[None], 25, 0))))
    bag.own = own, bd.names
    return bd, cells


def nearest_w(bd, p, k=5):
    from scipy.spatial import cKDTree
    d, i = cKDTree(bd.v).query(p, k)
    q = 1 / (d + .15) ** 2
    return (bd.w[i] * q[..., None]).sum(1) / q.sum(1)[:, None]


# ---- 背带裙的前后片和背带 --------------------------------------------------------------------------------
def bib(bag, b, C, st, sheet):
    """前片、后片、两条背带、两只搭扣。权重走 torso_w，和里面的 T 恤一样。返回画贴图用的格子。"""
    tp = st.top
    F = S.Form(b)
    y, h = sheet.low, 996 - sheet.low - 6
    cells = {}
    n, m = 13, 8
    zb = st.waist[1] * 100 - .5

    def face(p, o):
        """把一条线上的点推到离身体 o 厘米处，只动前后。"""
        return F.put(p, o, 10, (.25, 1, 0))
    tops = {}
    for key, w1, z1, s in (("front", tp.bib[0], tp.bib[1], 1), ("back", tp.bib[2], tp.bib[3], -1)):
        z = np.linspace(zb, z1, m)
        w0 = 11.0 if s > 0 else 11.4
        k = (z - zb) / (z1 - zb)
        W = mix(w0, w1, S.step(0, .75, k) * .8 + .2 * k)
        x = np.linspace(-1, 1, n)
        P = np.stack([W[:, None] * x, np.zeros((m, n)), np.repeat(z[:, None], n, 1)], -1)
        P[..., 1] = -9.5 * np.sqrt(np.clip(1 - (P[..., 0] / 15) ** 2, .05, 1)) if s > 0 else 9.8 * np.sqrt(np.clip(1 - (P[..., 0] / 15) ** 2, .05, 1))
        P = face(P, lambda p: mix(1.0, tp.over, S.step(zb, zb + 5, p[..., 2])))
        P[-1, :, 2] += -.10 * np.cos(np.pi * x)
        # 四周翻边：往里一层
        N = np.zeros_like(P)
        N[..., 1] = -1 if s > 0 else 1
        N[..., 0] = P[..., 0] / 14
        N = S.unit(N)
        E = np.concatenate([P[:, 0], P[-1, 1:-1], P[::-1, -1]])
        En = np.concatenate([N[:, 0], N[-1, 1:-1], N[::-1, -1]])
        T = S.unit(np.gradient(E, axis=0))
        side = S.unit(np.cross(T, En)) * (1 if s < 0 else -1)
        side = np.where(((E - P.reshape(-1, 3).mean(0)) * side).sum(1)[:, None] > 0, side, -side)
        L = np.array([E, E + side * .10 - En * .10, E - En * .28, E - side * 1.6 - En * .22])
        x0 = 4 if s > 0 else 270
        cells[key] = (x0, y, 256, h, W, z)
        U = np.stack([uv(x0 + 6 + (x + 1) / 2 * 244, y + h - 6 - q * (h - 12)) for q in k]).reshape(-1, 2)
        f = quads(m, n)
        f = mesh.flip(f) if s > 0 else f
        f = f if s > 0 else f
        ok = np.cross(P[0, 1] - P[0, 0], P[1, 0] - P[0, 0])[1] * s                                      # 保证朝外
        f = quads(m, n, ok < 0)
        g0 = np.cross(P.reshape(-1, 3)[f[0][1]] - P.reshape(-1, 3)[f[0][0]], P.reshape(-1, 3)[f[0][2]] - P.reshape(-1, 3)[f[0][0]])
        f = f if g0[1] * s < 0 else mesh.flip(f)
        bag.add(P * .01, f, U)
        q = quads(4, len(E))
        v = L.reshape(-1, 3)
        g0 = np.cross(v[q[len(E) // 2][1]] - v[q[len(E) // 2][0]], v[q[len(E) // 2][2]] - v[q[len(E) // 2][0]])
        q = q if g0 @ side[len(E) // 2] + g0 @ En[len(E) // 2] * .3 > 0 else mesh.flip(q)
        bag.add(L * .01, q, sheet.chip(CHIP["main"], len(v)), ink=np.repeat([1., 1., .5, 0], len(E)))
        tops[s] = z1
    # 背带
    a, c, d, w = tp.strap
    o = tp.over
    pts = np.array([(a, -9, tops[1] - 2.0), (a, -9, tops[1] + 1.2), (a + .3, -8.5, 126.5), (a + .8, -6.5, 130.5), (c, -2, 134.4), (c, 2.4, 135.4), (c - .1, 6, 134.0), (c - .5, 9.4, 129.0), (mix(c, d, .75), 10, 122.5), (d, 9.5, tops[-1] - 1.0)], float)
    if not tp.clasp:                                                          # 直接缝在前片上沿，不往下搭
        pts[0, 2] = tops[1] - .5
    lay = lambda p: o + .30 + .20 * S.step(128, 133, p[..., 2])
    L0 = F.put(mesh.catmull(F.put(pts, lay, 10, (.15, 1, 1)), 60), lay, 8, (.15, 1, 1))
    for _ in range(3):
        L0[1:-1] = (L0[:-2] + 2 * L0[1:-1] + L0[2:]) / 4
    L0 = S.along(L0, np.linspace(0, 1, 20))
    T = S.unit(np.gradient(L0, axis=0))
    _, G = F.at(L0)
    G = S.unit(G)
    B_ = S.unit(np.cross(T, G))
    G = S.unit(np.cross(B_, T))
    prof = [(-1, -.12), (-1, .06), (-.90, .16), (.90, .16), (1, .06), (1, -.12)]
    R = np.array([[q + B_[i] * u * w / 2 + G[i] * v for u, v in prof] for i, q in enumerate(L0)])
    m_, n_ = R.shape[:2]
    l = S.arclen(L0)
    sx, sy = 540, y
    cells["strap"] = (sx, sy, 60, h)
    U = np.stack([uv(sx + np.array([1, 5, 8, 52, 55, 59]), sy + 2 + q / l[-1] * (h - 4)) for q in l]).reshape(-1, 2)
    f = quads(m_, n_)
    v = R.reshape(-1, 3)
    q = f[2 + 5 * (n_ - 1)]
    out = np.cross(v[q[1]] - v[q[0]], v[q[2]] - v[q[0]]) @ G[5] > 0
    for sd in (1, -1):
        bag.add(R * [sd, 1, 1] * .01, mesh.flip(f) if out ^ (sd > 0) else f, U)
        # 搭扣：扣在前片上沿的一颗铜扣和一只方环
        if not tp.clasp:
            continue
        i = int(np.argmin(np.abs(L0[:6, 2] - (tops[1] - 1.2))))
        c0, nn = L0[i] * [sd, 1, 1], G[i] * [sd, 1, 1]
        stud(bag, C, sheet, 0, 0, 0, .0085, at=((c0 + nn * .20) * .01, nn), chip="metal")
        up = T[i] * [sd, 1, 1]
        sd_ = np.cross(up, nn)
        c1 = c0 + up * 1.75 + nn * .10
        ring = []
        cn = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
        for r_, q_ in ((1.0, 0.), (1.0, .22), (.80, .22), (.80, 0.)):
            ring.append([c1 + sd_ * p * (w / 2 + .35) * (1 - (1 - r_) * .55) + up * s_ * .85 * r_ + nn * q_ for p, s_ in cn])
        V, Fc = mesh.loft(np.array(ring), closed=True)
        V = np.asarray(V)
        q = V[Fc[4]]
        if np.cross(q[1] - q[0], q[2] - q[0]) @ nn < 0:
            Fc = mesh.flip(Fc)
        bag.add(V * .01, Fc, sheet.chip(CHIP["metal"], len(V)), ink=.5)
    return cells


# ---- 组装 --------------------------------------------------------------------------------------------
def finish(bag, C, st, name, chained, own=None):
    """合成一个 Part。chained 的部件按 (t, z) 挂飘动链；其余按躯干、按给定的权重。"""
    v = np.concatenate(bag.v)
    N = PT.normals(v, bag.f)
    for o, n in bag.fix:
        if n is not None:
            N[o:o + len(n)] = n
    if hasattr(bag, "level"):
        o, m, k = bag.level
        q = N[o:o + m * k].reshape(m, k, 3)
        q[2:-2] = S.unit(q[2:-2] * [1, 1, .15])
        N[o:o + m * k] = q.reshape(-1, 3)
    kw = {}
    if chained:
        bones, sp = springs(C, v, np.concatenate(bag.t), np.concatenate(bag.z), st)
        if hasattr(bag, "hip"):
            for q in [*bones.values(), *(w for c in sp for w in c["w"].values())]:
                q[bag.hip] = 0
            for k, w in legs.hip_weights(v[bag.hip]).items():
                bones[k][bag.hip] = w
        kw = dict(bones=bones, springs=sp)
    else:
        bones = torso_w(v)
        if own:
            for rows, names in [own]:
                for o, w in rows:
                    for q in bones.values():
                        q[o:o + len(w)] = 0
                    for j, k in enumerate(names):
                        if w[:, j].max() > 0:
                            bones.setdefault(k, np.zeros(len(v)))[o:o + len(w)] = w[:, j]
        kw = dict(bones=bones)
    return Part(name, v, bag.f, "skirts", np.concatenate(bag.u), .0011, st.ink, thin=np.concatenate(bag.k), normals=N, **kw)


def build(b=None, st=None, **kw):
    """返回 [裙子, 安全裤?, 上身?]，材质键都是 "skirts"。"""
    b, st = b or B.Body(), st or Style(**kw)
    C, sheet, bag = K.Cone(b, st), Sheet(st), Bag()
    sh = shells(C, st)
    for q in sh:
        skirt_body(bag, C, st, sheet, q)
    lining(bag, b, C, st, sheet, sh)
    if st.band != "none":
        ring_band(bag, C, st, sheet)
    if st.pocket == "cargo":
        cargo(bag, C, st, sheet, sh[0])
    if st.top and st.top.front:
        for z in st.top.front:
            if z * .01 < st.waist[0] and st.band == "none":
                o = stud(bag, C, sheet, 0, z * .01, .0010 + .004 * (st.folds != "none"), .0056)
                n = bag.n - o
                bag.t[-1], bag.z[-1] = np.zeros(n), np.full(n, z * .01)
    out = [finish(bag, C, st, "skirts", True)]
    if st.shorts:
        v, f, _ = K.shorts(b, st)
        k = 1 - .17 * ramp(v[:, 2], .795, .850)                               # 胯上再收一圈，坐下时不从臀部顶出来
        v = np.column_stack([v[:, 0] * k, (v[:, 1] - .004) * k + .004, v[:, 2]])
        out.append(Part("skirts_shorts", v, f, "skirts", sheet.chip(CHIP["shorts"], len(v)), 0, bones=legs.hip_weights(v)))
    if st.top:
        bag = Bag()
        if st.top.neck == "bib":
            bib(bag, b, C, st, sheet)
            out.append(finish(bag, C, st, "skirts_top", False))
        else:
            if st.band == "none":
                st_ = replace(st, top=replace(st.top, front=tuple(z for z in st.top.front if z * .01 >= st.waist[0])))
            else:
                st_ = st
            bodice(bag, b, C, st_, sheet)
            out.append(finish(bag, C, st, "skirts_top", False, bag.own))
    return out


def cargo(bag, C, st, sheet, sh):
    """两侧的带盖贴袋：贴着裙面鼓起一点的一片，跟着裙子一起飘。"""
    n, m = 5, 6
    for sd in (1, -1):
        for z0, z1, a, o0, part in ((.905, .765, .034, .0040, 0), (.915, .872, .037, .0074, 1)):
            z = np.linspace(z0, z1, m if part == 0 else 3)
            c = .165
            t = np.stack([c + np.linspace(-a, a, n) * (C.around(.84) / C.around(q)) for q in z])
            on = lambda i, q, d: (lambda s_: C.at(s_, q, d + sh.ripple(s_, float(sh.f(q)))))(t[i] if sd > 0 else 1 - t[i])
            P = np.array([on(i, q, -(o0 + .0015 * float(sh.f(q)) + .0030 * np.sin(np.pi * np.linspace(0, 1, n)))) for i, q in enumerate(z)])
            I = np.array([on(i, q, .0020) for i, q in enumerate(z)])
            T = t if sd > 0 else 1 - t
            x0, y0 = 760 + 132 * part, sheet.low
            U = np.stack([uv(x0 + np.linspace(2, 126, n), y0 + 2 + q * ((200 if part == 0 else 70) - 4)) for q in np.linspace(0, 1, len(z))])
            bag.add(P, quads(len(z), n, sd < 0), U.reshape(-1, 2), T)
            e = lambda G: np.concatenate([G[:, 0], G[-1, 1:], G[::-1, -1][1:], G[0, ::-1][1:]])
            E = np.array([e(P), e(I)])
            k = E.shape[1]
            bag.add(E, quads(2, k, sd < 0), sheet.chip(CHIP["dark"], 2 * k), np.array([e(T[..., None]).ravel()] * 2), ink=np.repeat([1., 0], k))
        t0 = .165 if sd > 0 else 1 - c
        o = stud(bag, C, sheet, t0, .884, .0108, .0052)
        k = bag.n - o
        bag.t[-1], bag.z[-1] = np.full(k, t0), np.full(k, .884)


# ---- 贴图 --------------------------------------------------------------------------------------------
def rgb(h):
    return K.rgb(h)


def lay(col, k, m):
    return col + (k - col) * np.clip(m, 0, 1)[..., None]


class Ink:
    """整张图。乘在布上的影子和盖上去的颜色都在 1024 坐标里说话，内部放大画。"""

    def __init__(self, st, ss=2):
        self.st, self.k = st, st.tex / 1024 * ss
        n = int(1024 * self.k)
        self.n, self.ss = n, ss
        self.a = np.empty((n, n, 3), np.float32)
        self.a[:] = rgb(st.main)

    def box(self, x, y, w, h):
        """返回 (切片, X, Y)：X、Y 是相对左上角的 1024 坐标。"""
        k = self.k
        i0, i1, j0, j1 = [int(round(q * k)) for q in (y, y + h, x, x + w)]
        i0, j0, i1, j1 = max(i0, 0), max(j0, 0), min(i1, self.n), min(j1, self.n)
        Y, X = np.mgrid[i0:i1, j0:j1].astype(np.float32)
        return (slice(i0, i1), slice(j0, j1)), (X + .5) / k - x, (Y + .5) / k - y

    def save(self, path):
        im = Image.fromarray((np.clip(self.a, 0, 1) * 255 + .5).astype("uint8"), "RGB")
        im.resize((self.st.tex, self.st.tex), Image.LANCZOS).save(path)
        return path


def slivers(X, Y, list_):
    """一组两头收尖的笔触：((x0,y0),(x1,y1),…, 半宽)。返回 0–1，边是硬的。"""
    out = np.zeros_like(X)
    for pts, w, *peak in list_:
        P = mesh.catmull(np.array(pts, float), 14) if len(pts) > 2 else np.linspace(pts[0], pts[1], 14)
        k = np.linspace(0, 1, 14)
        c = peak[0] if peak else .35
        wd = w * np.minimum(np.clip(k / c, 0, 1) ** .7, np.clip((1 - k) / (1 - c), 0, 1) ** .9) if c > 0 else w * (1 - k) ** .9
        lo, hi = P.min(0) - w * 1.5 - .1, P.max(0) + w * 1.5 + .1
        i = (Y[:, 0] >= min(lo[1], hi[1])) & (Y[:, 0] <= max(lo[1], hi[1]))
        j = (X[0] >= lo[0]) & (X[0] <= hi[0])
        if not i.any() or not j.any():
            continue
        sl = np.ix_(np.flatnonzero(i), np.flatnonzero(j))
        x, y, m = X[sl], Y[sl], out[sl]
        for a, b, wa, wb in zip(P[:-1], P[1:], wd[:-1], wd[1:]):
            e = b - a
            t = np.clip(((x - a[0]) * e[0] + (y - a[1]) * e[1]) / max(e @ e, 1e-9), 0, 1)
            d, q = np.hypot(x - a[0] - t * e[0], y - a[1] - t * e[1]), wa + (wb - wa) * t
            m = np.maximum(m, np.clip((q - d) / .035 + .5, 0, 1) * (q > .004))
        out[sl] = m
    return out


def tint(col, st, m, k):
    """影子：乘一档颜色。"""
    c = np.array(st.dark if k == 1 else st.deep, np.float32)
    return col * (1 + (c - 1) * np.clip(m, 0, 1)[..., None])


def flowers(ink, st, box, px, seed):
    """碎花。box 是 1024 坐标的一格，px(y) 给这一行横竖各多少像素是一厘米：裙子上窄下宽，花要反着压扁，穿上才是圆的。"""
    if not st.print:
        return
    petal, core, green, dens, r = st.print
    x, y, w, h = box
    g = np.random.default_rng(seed)
    k = ink.k
    sl, X, Y = ink.box(x, y, w, h)
    im = Image.fromarray((ink.a[sl] * 255).astype("uint8"), "RGB")
    d = ImageDraw.Draw(im)
    put, tries = [], 0
    sx, sy = px(h / 2)
    want = int(w / sx * h / sy / 100 * dens)
    gap = 10 / np.sqrt(dens) * .72
    while len(put) < want and tries < want * 60:
        tries += 1
        cy = g.uniform(0, h)
        sx, sy = px(cy)
        cx = g.uniform(0, w)
        big = r * g.choice([1., 1., .72])
        if min(cx, w - cx) < big * 2.4 * sx or min(cy, h - cy) < big * 1.2 * sy:
            continue
        if any(np.hypot((cx - a) / sx, (cy - b_) / sy) < gap for a, b_, _ in put):
            continue
        put.append((cx, cy, big))
        rot = g.uniform(0, 6.28)
        E = lambda ux, uy, ra, rb, c, col: d.polygon([((cx + (ux + ra * np.cos(q) * np.cos(c) - rb * np.sin(q) * np.sin(c)) * sx) * k, (cy + (uy + ra * np.cos(q) * np.sin(c) + rb * np.sin(q) * np.cos(c)) * sy) * k) for q in np.linspace(0, 6.28, 15)[:-1]], fill=col)
        for q in g.permutation(3)[:g.integers(1, 3)]:                         # 叶子
            c = rot + .6 + q * 2.1
            E(np.cos(c) * big * 1.75, np.sin(c) * big * 1.75, big * .62, big * .26, c, green)
        for q in range(5):
            c = rot + q * 1.2566
            E(np.cos(c) * big * .62, np.sin(c) * big * .62, big * .60, big * .46, c, petal)
        E(0, 0, big * .30, big * .30, 0, core)
        if g.random() < .8:                                                   # 旁边一个小花苞
            c = rot + 3.6
            E(np.cos(c) * big * 3.0, np.sin(c) * big * 3.0, big * .30, big * .24, c, petal)
    ink.a[sl] = np.asarray(im, np.float32) / 255


def weave(X, Y):
    return (np.sin((X + Y) * 2 * np.pi / 3.1) * .5 + np.sin((Y - X * .5) * 2 * np.pi / 2.3) * .25)[..., None]


def seam_line(col, st, d, x, a=1.):
    """明线：离边 d 厘米的地方一道针脚。d 是到那条线的距离，x 沿线走多远。"""
    dash = ramp(np.abs(x % .55 - .275), .235, .20)
    if st.stitch == "light":
        return lay(col, np.clip(rgb(st.main) * 1.5 + .16, 0, 1), ramp(np.abs(d), .085, .035) * dash * .62 * a)
    return col * (1 - (1 - np.array(st.deep, np.float32)) * (ramp(np.abs(d), .085, .035) * (.25 + .60 * dash) * a)[..., None])


def paint_shell(ink, st, sheet, sh):
    x0, y0, w, h = sheet.tier(sh.i, sh.many, sh.z0, sh.z1, st.waist[0], st.hem)
    wide = sh.wide(mix(sh.z0, sh.z1, .75))                                    # 半圈在下摆附近多少厘米
    tall = (sh.z0 - sh.z1) * 100
    pcm = lambda y: ((w - 3) / sh.wide(float(np.clip(sh.z0 - y / h * (sh.z0 - sh.z1), sh.z1, sh.z0))), h / tall)
    flowers(ink, st, (x0, y0 - 3, w, h + 6), pcm, st.seed + 90 + sh.i)
    sl, X, Y = ink.box(x0, y0 - 3, w, h + 6)
    Y = Y - 3
    xc = (X - 1.5) / (w - 3) * wide                                           # 横着多少厘米（按下摆附近的宽度）
    yc = Y / (h - 1) * tall                                                   # 离上沿
    f = np.clip(yc / tall, 0, 1)
    hh = tall - yc
    col = ink.a[sl]
    alb = col.copy()
    g = np.random.default_rng(st.seed + 60 + sh.i)
    half, k = sh.n // 2, sh.k
    cx = sh.x * wide                                                          # 每列在哪
    light = np.zeros_like(X)
    s1, s2 = np.zeros_like(X), np.zeros_like(X)
    o = f ** 1.15
    first = sh.i == 0
    if st.folds == "soft":
        for q in range(half):
            c = cx[q * k + 3]
            W = cx[min((q + 1) * k, len(cx) - 1)] - cx[q * k]
            r = g.uniform(-1, 1, 5)
            # 褶底的影子：尖头从上面起，越往下越宽；一侧直一侧斜，像一片叶子
            a, b_ = (.05 + (.20 + .06 * r[0]) * f) * W, (.03 + (.10 + .04 * r[1]) * f) * W
            if r[2] > .25:                                                    # 有的褶走到一半就散了
                fade = ramp(f, .92, .55)
                a, b_ = a * fade, b_ * fade
            d = xc - c + .25 * np.sin(yc / 11 + r[3] * 3) * f
            s1 = np.maximum(s1, np.clip((a + d) / .05, 0, 1) * np.clip((b_ - d) / .05, 0, 1) * (a > .02))
            a, b_ = (.022 + .062 * f) * W, (.018 + .022 * f) * W
            s2 = np.maximum(s2, np.clip((a + d) / .04, 0, 1) * np.clip((b_ - d) / .04, 0, 1) * ramp(f, 1.0, .75))
            light = np.maximum(light, np.exp(-((xc - cx[q * k] - .12 * W) / (.13 * W)) ** 2) * ramp(f, .06, .35))
        n = int(wide / 1.55)
        tips = []
        for q in range(n):                                                    # 腰头底下挤出来的碎褶
            x = (q + g.uniform(.1, .9)) / n * wide
            tips.append((((x, -.2), (x + g.uniform(-.25, .25), g.uniform(.09, .24) * min(tall, 34))), g.uniform(.10, .24), 0))
        s1 = np.maximum(s1, slivers(xc, yc, tips))
        up = [(((x := g.uniform(0, wide)), tall + .2), (x + g.uniform(-.8, .8), tall * g.uniform(.55, .80))) for _ in range(half)]
        s1 = np.maximum(s1, slivers(xc, yc, [(p, g.uniform(.14, .34), 0) for p in up]))
    elif st.folds in ("box", "knife"):
        for q in range(half):
            r = g.uniform(-1, 1, 5)
            c = cx[q * k:q * k + k + 1]
            W = c[-1] - c[0]
            if st.folds == "box":
                e0, u0, v0, e1 = c[3], c[4], c[6], c[7]
                m = np.clip((xc - e0) / .05, 0, 1) * np.clip((e1 - xc) / .05, 0, 1)
                s1 = np.maximum(s1, m)
                mid = c[5]
                s2 = np.maximum(s2, m * np.clip(((.35 + .5 * (1 - f)) * (e1 - e0) * .5 - np.abs(xc - mid - (e0 - mid) * .55)) / .05 + .5, 0, 1))
                # 褶边在褶面上压出来的一窄条影子和旁边的亮线
                a = (.035 + .11 * o * (1 + .4 * r[0])) * W
                s1 = np.maximum(s1, np.clip((xc - e1) / .05, 0, 1) * np.clip((e1 + a - xc) / .05, 0, 1) * ramp(f, 1.02, .80 + .1 * r[1]))
                for e, s_ in ((e0, -1), (e1, 1)):
                    light = np.maximum(light, ramp(np.abs(xc - e - s_ * .30), .16, .06) * .8)
                edges = ((e0 - .32, 1), (e1 + .32, 1))
            else:
                e, v0, u1 = c[2], c[3], c[5]
                m = np.clip((xc - v0) / .05, 0, 1) * np.clip((u1 - xc) / .05, 0, 1)
                s1, s2 = np.maximum(s1, m), np.maximum(s2, np.clip((xc - v0) / .05, 0, 1) * np.clip((mix(v0, u1, .72) - xc) / .05, 0, 1))
                a = (.02 + .12 * o * (1 + .35 * r[0])) * W
                s1 = np.maximum(s1, np.clip((xc - u1 + .05) / .05, 0, 1) * np.clip((u1 + a - xc) / .05, 0, 1))
                light = np.maximum(light, ramp(np.abs(xc - e + .22), .22, .08) * .8)
                edges = ((e - .30, 1),)
            for e, _ in edges:                                                # 腰上缝死的一段明线
                end = 9. + 1.2 * r[3]
                col[:] = seam_line(col, st, np.where(yc < end, xc - e, 9), yc, .8)
        light = light * ramp(f, .02, .30)
        n = int(wide / 6)
        tips = [(((x := g.uniform(0, wide)), -.2), (x + g.uniform(-.6, .6), g.uniform(4, 9))) for _ in range(n)]
        s1 = np.maximum(s1, slivers(xc, yc, [(p, g.uniform(.12, .22), 0) for p in tips]))
    else:
        dr = []
        if st.top is None:                                                    # 直筒裙：前后各两道省，胯上、膝盖上横着绷出来的褶
            for x, l in ((5.4, 9), (8.6, 7), (wide - 5.0, 12), (wide - 8.6, 9)):
                col[:] = seam_line(col, st, np.where(yc < l, (xc - x) - .035 * yc, 9), yc * 0 + .275, 1.)
                dr.append((((x + .1, l - 1), (x + .5, l + 6)), .16, .2))
            H = tall
            m = wide * .5                                                     # 侧缝往前后绷出来的斜褶，左右一样，所以只从侧缝起、收在半路
            for y, a, c, w_ in ((8.5, -5.5, 2.6, .26), (11.5, -4.2, 1.6, .18), (H * .50, -7.5, -2.8, .34), (H * .56, -5.0, -2.4, .22), (H * .80, -6.5, -4.6, .28),
                                (10.0, 6.0, 2.8, .28), (13.5, 4.4, 1.8, .18), (H * .60, 7.5, -3.2, .32), (H * .66, 4.6, -2.0, .20)):
                dr.append((((m + np.sign(a) * .3, y), (m + a * .5, y + c * .35), (m + a, y + c)), w_, .12))
            v = np.where(yc > H * .66, xc - wide + .55, 9)                     # 后中开衩
            s2 = np.maximum(s2, np.clip((.10 + .30 * f - np.abs(v)) / .05, 0, 1) * (yc > H * .66))
            s1 = np.maximum(s1, np.clip((.4 + 1.1 * f - np.abs(v + .7)) / .05, 0, 1) * (yc > H * .70))
            col[:] = seam_line(col, st, xc - wide + .10, yc * 0 + .275, .8)
        else:                                                                 # 长罩衫：竖着的长褶
            for x in np.linspace(3, wide - 2.5, 7):
                x = x + g.uniform(-1, 1)
                l0, l1 = g.uniform(2, tall * .35), g.uniform(tall * .75, tall + 2)
                dr.append((((x, l0), (x + g.uniform(-.8, .8), (l0 + l1) / 2), (x + g.uniform(-1.2, 1.2), l1)), g.uniform(.25, .5), .75))
        s1 = np.maximum(s1, slivers(xc, yc, dr))
        light = np.exp(-((np.abs(xc - wide * .30)) / 3.) ** 2) * .5
        col[:] = seam_line(col, st, xc - wide * .5, yc * 0 + .275, .5)         # 侧缝
    if st.pocket == "slant":
        q = [(((8.0 * wide / 21, .6), (11.2 * wide / 21, 13.5)), .15, .5)]
        a, b_ = np.array(q[0][0][0]), np.array(q[0][0][1])
        e = (b_ - a) / np.linalg.norm(b_ - a)
        l, d = (xc - a[0]) * e[0] + (yc - a[1]) * e[1], (xc - a[0]) * e[1] - (yc - a[1]) * e[0]
        on = (l > 0) & (l < 13.5)
        s2 = np.where((np.abs(d) < .12) & on, 1, s2)
        r = (np.abs(d + .85) < .85) & on
        s1, light = np.where(r, 0, s1), np.where(r, .3, light)
        col[:] = seam_line(col, st, np.where(on, d + 1.70, 9), l * 0 + .275, 1.)
        col[:] = seam_line(col, st, np.where((d < 0) & (d > -1.7), np.minimum(np.abs(l), np.abs(l - 13.4)), 9), d * 0 + .275, 1.)
        s1 = np.maximum(s1, (np.clip((d + .02) / .05, 0, 1) * np.clip((.55 - d) / .05, 0, 1)) * on)
    # 腰头、上一层压在上面的影子
    e = (.75 if first else 1.5) + .35 * np.sin(xc * 1.9 + 1) * np.sin(xc * .83)
    s1 = np.maximum(s1, np.clip((e - yc) / .06, 0, 1) if st.band != "none" or not first else 0)
    s2 = np.maximum(s2, np.clip(((.22 if first else .5) - yc) / .05, 0, 1) if st.band != "none" or not first else 0)
    col = col * (1 + (st.light - 1) * (light * (1 - s1))[..., None])
    col = tint(col, st, s1, 1)
    col = tint(col, st, s2 * (1 - 0 * s1), 2) if st.folds == "none" else col * (1 + (np.array(st.deep, np.float32) / np.array(st.dark, np.float32) - 1) * (s2 * s1)[..., None])
    if st.trim:                                                               # 镶边
        t = rgb(st.trim)
        m = np.clip((hh - .10) / .05, 0, 1) * np.clip((.62 - hh) / .05, 0, 1)
        col = lay(col, t * (1 - .30 * s1)[..., None], m)
        col = tint(col, st, np.clip((hh - .62) / .04, 0, 1) * np.clip((.80 - hh) / .05, 0, 1), 1)
        col = seam_line(col, st, hh - 1.35, xc, .7)
    else:
        col = seam_line(col, st, hh - (1.6 if st.hem < .55 else 1.3), xc, 1.)
        if st.pocket == "cargo":
            col = seam_line(col, st, hh - 1.0, xc + .2, 1.)
    if st.top and st.top.front and st.band == "none":
        k = np.array([sh.wide(z) for z in np.linspace(sh.z0, sh.z1, 24)]) / wide
        col = placket(col, st, xc * np.interp(f, np.linspace(0, 1, 24), k).astype(np.float32))
    ink.a[sl] = col * (1 + .012 * weave(X * ink.k, Y * ink.k))


def placket(col, st, xc):
    """门襟：前中一条，边上一道明线、一道影子。"""
    m = np.clip((np.abs(xc) - 1.45) / .04, 0, 1) * np.clip((1.85 - np.abs(xc)) / .06, 0, 1)
    col = tint(col, st, m, 1)
    col = tint(col, st, ramp(np.abs(np.abs(xc) - 1.45), .07, .03) * .8, 2)
    return seam_line(col, st, np.abs(xc) - 1.18, xc * 0 + .275, .45)


def paint_band(ink, st, sheet):
    x, y, w, h = sheet.belt
    sl, X, Y = ink.box(x, y - 3, w, h + 6)
    Y = Y - 3
    full = 70. * X / w                                                        # 绕腰多少厘米，从前中往左
    e = (Y - 7) / (h - 14)
    col = np.empty((*X.shape, 3), np.float32)
    col[:] = rgb(st.main)
    m = np.zeros_like(X)
    g = np.random.default_rng(st.seed + 7)
    if st.band == "belt":
        l = []
        for q in range(18):
            c, a = g.uniform(0, 70), g.uniform(4, 9)
            z = g.uniform(.15, .85)
            l.append((((c - a / 2, z * 3), (c, z * 3 + g.uniform(-.3, .3)), (c + a / 2, z * 3 + g.uniform(-.3, .3))), .13, .5))
        m = slivers(full, e * 3, l)
        col = col * (1 + (st.light * 1.12 - 1) * ramp(np.abs(e - .24), .12, .05)[..., None])
        m = np.maximum(m, ramp(e, .90, .97))
    else:
        for q in (.10, .90):
            col = seam_line(col, st, (e - q) * 3.2, full, .9)
        m = ramp(e, .955, .985)
    if st.band == "button":                                                   # 右襟搭左襟的一条边，扣子左边
        d = np.minimum(np.abs(full - 6.2), 9)
        m = np.maximum(m, np.clip((full - 6.2) / .05, 0, 1) * np.clip((6.75 - full) / .08, 0, 1))
        col = tint(col, st, ramp(d, .10, .05) * (e > 0) * (e < 1), 2)
        for a in (.026, .058):
            for q in (.30, .72):
                r = np.hypot(full - a * 70, (e - q) * 4.6 - .10)
                m = np.maximum(m, ramp(r, .86, .80))
    elif st.band == "plain":
        m = np.maximum(m, ramp(np.abs(full - 17.5), .07, .03) * .8)
    col = tint(col, st, m, 1)
    col = tint(col, st, ramp(e, 1.0, 1.05) + ramp(e, -.02, -.10), 2)
    ink.a[sl] = col * (1 + .012 * weave(X * ink.k, Y * ink.k))


def paint_chips(ink, st, sheet):
    main = rgb(st.main)
    c = {"inside": rgb(st.inside) if st.inside else main * np.array(st.deep) * 1.12, "shorts": main * np.array(st.deep) * .9 if main.sum() > .8 else main * .62, "button": rgb(st.button), "metal": rgb("#C9A25A"),
         "main": main * .96, "edge": rgb(st.collar) if st.collar and st.top and st.top.neck == "round" else main * .93, "dark": main * np.array(st.dark)}
    for k, i in CHIP.items():
        sl, X, Y = ink.box(i * 32, sheet.chips[1], 32, 28)
        col = np.empty((*X.shape, 3), np.float32)
        col[:] = c[k]
        if k in ("button", "metal"):
            r = np.hypot(X - 16, Y - 14)
            col = col * (1 + .28 * ramp(X + Y, 34, 20) * ramp(r, 9, 7) - .30 * ramp(np.abs(r - 7.4), 1.1, .5))[..., None]
            for a, b in ((-1.7, -1.7), (1.7, -1.7), (-1.7, 1.7), (1.7, 1.7)) if k == "button" else ((0, 0),):
                col = col * (1 - .55 * ramp(np.hypot(X - 16 - a, Y - 14 - b), 1.3, .8))[..., None]
        ink.a[sl] = col


def paint_top(ink, st, sheet, bd, cells):
    g = np.random.default_rng(st.seed + 31)
    tp = st.top
    for key in ("front", "back", "sleeve"):
        c = cells[key]
        flowers(ink, st, (c.x, c.y, c.w, c.h), lambda y: (c.sx, c.sy), st.seed + 70 + len(key))
        sl, X, Y = ink.box(c.x, c.y, c.w, c.h)
        xc, yc = X / c.sx + c.lo[0], c.hi[1] - Y / c.sy
        col = ink.a[sl]
        m = len(bd.grid[key]) - 1
        s1, s2 = [], []
        if key != "sleeve":
            q = lambda i, j: tuple(bd.at(key, i, j))
            nl = m - NR                                                       # 腋下那一行
            for k in range(tp.gather[1]):                                     # 腰上的碎褶
                j = (k + g.uniform(.2, .8)) / tp.gather[1] * NF
                s1.append(((q(0, j), q(g.uniform(1.2, 4.2), j + g.uniform(-.2, .2))), g.uniform(.16, .36), 0))
            for k in range(tp.gather[0]):                                     # 领口的碎褶
                j = (k + g.uniform(.2, .8)) / tp.gather[0] * NK
                s1.append(((q(m, j), q(m - g.uniform(2.0, 6.0), j + g.uniform(-.1, .5))), g.uniform(.15, .32), 0))
            # 腋下拉出来的褶，胳膊放下来布往里挤
            s1 += [((q(nl + .4, 9.6), q(nl - .6, 7.8), q(nl - 1.2, 5.6)), .42, .3), ((q(nl + 1.6, 9.4), q(nl + 1.0, 8.0), q(nl + .2, 6.6)), .26, .3), ((q(nl - 1.0, 9.8), q(nl - 2.4, 8.6), q(nl - 3.2, 7.0)), .36, .4)]
            if tp.gather[1] == 0:
                s1 += [((q(2.6, 9.6), q(2.0, 7.4), q(2.2, 5.0)), .40, .4), ((q(1.0, 8.8), q(.7, 6.6), q(1.1, 4.4)), .30, .5), ((q(nl - .2, 3.0), q(nl - 2.2, 3.4), q(nl - 4.5, 2.6)), .30, .5)]
            if key == "back":
                s1 += [((q(m - 1.2, 8.6), q(m - 3.4, 6.8), q(m - 5.5, 6.4)), .34, .4), ((q(nl, 1.6), q(nl - 2.4, 1.2), q(1.2, 1.8)), .30, .6)]
            # 袖窿一道缝
            e = np.array([bd.at(key, i, NF) for i in np.linspace(nl, m, 12)])
            s2.append((e, .10, .5))
        else:
            q = lambda i, j: tuple(bd.at(key, i, j))
            for k in range(13):                                               # 袖口收拢的碎褶
                j = (k + g.uniform(.2, .8)) / 13 * 16
                s1.append(((q(m + .1, j), q(m - g.uniform(1.0, 2.6), j + g.uniform(-.3, .3))), g.uniform(.12, .26), 0))
            for i, j, a, w in ((3.4, 3, 4.6, .40), (4.6, 12, -4.0, .34), (m * .52, 2.6, 4.4, .46), (m * .60, 13.2, -4.2, .42), (m * .68, 4.0, 3.6, .32), (m * .80, 11.5, -3.6, .30), (1.2, 2.4, 3.0, .34), (1.4, 14, -3.2, .34)):
                s1.append(((q(i, j), q(i + .35, j + a * .5), q(i + .15, j + a)), w, .35))
            s2.append(([q(0, j) for j in np.linspace(0, 16, 14)], .10, .5))
        a, b_ = slivers(xc, yc, s1), slivers(xc, yc, s2)
        if key != "sleeve":                                                   # 腰带、领子压下来的影子
            zb = bd.at(key, 0, 0)[1]
            if st.band != "none":
                a = np.maximum(a, np.clip((zb + .9 - yc) / .05, 0, 1))
            n = np.array([bd.at(key, m, j) for j in np.linspace(0, NK, 9)])
            d = np.min([np.hypot(xc - p[0], yc - p[1]) for p in S.along(n, np.linspace(0, 1, 40))], 0)
            if tp.collar:
                a = np.maximum(a, ramp(d, tp.collar_w * 1.02 + .5, tp.collar_w * 1.02 + .42) if tp.collar != "shirt" else ramp(d, tp.collar_w * .92 + .5, tp.collar_w * .92 + .42))
            else:
                col = seam_line(col, st, d - .9, xc * .8 + yc * .6, .8)
        col = tint(tint(col, st, a, 1), st, b_, 2)
        if key == "front" and tp.front:
            col = placket(col, st, xc)
        ink.a[sl] = col * (1 + .012 * weave(X * ink.k, Y * ink.k))
    # 领子、袖口
    base = rgb(st.collar) if st.collar else rgb(st.main)
    for (x, y, w, h), kind in (((862, sheet.low, 156, 140), "collar"), ((862, sheet.low + 150, 156, 40), "cuff")):
        sl, X, Y = ink.box(x - 3, y - 3, w + 6, h + 6)
        ink.a[sl] = base
        if not st.collar:
            flowers(ink, st, (x, y, w, h), lambda q: ((w / 24, h / 8) if kind == "collar" else (w / 26, h / 3.4)), st.seed + 44)
        col = ink.a[sl]
        X, Y = (X - 3) / w, (Y - 3) / h
        if kind == "collar":
            m = ramp(np.abs(Y - .13), .05, .03) * .5 + ramp(Y, .05, .0)
            col = seam_line(col, replace(st, main=st.collar or st.main), (.86 - Y) * 5, X * 20, .8)
            m = np.maximum(m, slivers(X * 20, Y * 6, [(((4, 1.4), (4.6, 3.0)), .12, .2), (((12, 1.4), (11.6, 3.4)), .14, .2)]))
        else:
            m = ramp(np.abs(Y - .16), .05, .03) * .5
            for q in (.22, .80):
                col = seam_line(col, replace(st, main=st.collar or st.main), (Y - q) * 3.4, X * 22, .8)
        ink.a[sl] = tint(col, st, m, 1)


def paint_bib(ink, st, sheet, cells):
    y, h = sheet.low, 996 - sheet.low - 6
    for key in ("front", "back"):
        x0, _, w, _, W, z = cells[key]
        sl, X, Y = ink.box(x0, y, w, h)
        xx, k = (X - 6) / 244 * 2 - 1, 1 - (Y - 6) / (h - 12)
        ww = np.interp(k, np.linspace(0, 1, len(W)), W)
        xc, yc = xx * ww, k * (z[-1] - z[0])
        H = z[-1] - z[0]
        col = np.empty((*X.shape, 3), np.float32)
        col[:] = rgb(st.main)
        s1 = np.zeros_like(X)
        for d in (ww - np.abs(xc) - .8, ww - np.abs(xc) - 1.25):
            col = seam_line(col, st, d, yc, 1.)
        col = seam_line(col, st, H - yc - 1.9, xc, 1.)
        s1 = np.maximum(s1, slivers(xc, yc, [(((-6, 1.2), (-3, 2.6), (1, 2.2)), .22, .4), (((7.5, 3), (5.2, 4.4), (2.8, 4.0)), .24, .4), (((-8.5, 5.5), (-6.4, 6.8), (-5.6, 9.)), .20, .4)]))
        s1 = np.maximum(s1, np.clip((.7 - yc) / .05, 0, 1))
        if key == "front" and st.pocket in ("cargo", "bib"):                  # 胸前一个贴袋
            p = np.maximum(np.abs(xc) - 5.0, np.maximum(3.6 - yc, yc - (H - 3.6)))
            s1 = np.maximum(s1, np.clip((p + .02) / .05, 0, 1) * np.clip((.42 - p) / .05, 0, 1) * (yc < H - 3.6))
            col = tint(col, st, ramp(np.abs(p), .09, .04), 2)
            col = seam_line(col, st, np.where(p < 0, p + .45, 9), xc + yc, 1.)
            col = seam_line(col, st, np.where((p < 0), yc - (H - 5.4), 9), xc, 1.)
        ink.a[sl] = tint(col, st, s1, 1) * (1 + .012 * weave(X * ink.k, Y * ink.k))
    x0, y0, w, h = cells["strap"]
    sl, X, Y = ink.box(x0 - 2, y0, w + 4, h)
    col = np.empty((*X.shape, 3), np.float32)
    col[:] = rgb(st.main)
    for q in (12, 48):
        col = seam_line(col, st, (X - 2 - q) / 14, Y / 7, 1.)
    ink.a[sl] = col
    # 裙侧两只贴袋
    for part, hh in ((0, 200), (1, 70)):
        x0 = 760 + 132 * part
        sl, X, Y = ink.box(x0 - 2, sheet.low - 1, 132, hh + 2)
        X, Y = X - 2, Y - 1
        xc, yc = X / 128 * 9., Y / hh * (14. if part == 0 else 4.4)
        H = 14. if part == 0 else 4.4
        col = np.empty((*X.shape, 3), np.float32)
        col[:] = rgb(st.main) * (1.02 if part else 1)
        p = np.minimum(np.minimum(xc, 9 - xc), H - yc)
        col = seam_line(col, st, p - .55, xc + yc, 1.)
        s = np.clip((5.1 - yc) / .05, 0, 1) if part == 0 else np.zeros_like(X)
        if part == 0:
            s = np.maximum(s, slivers(xc, yc, [(((2, 13), (3.4, 11.4), (6, 11.8)), .22, .4)]))
        ink.a[sl] = tint(tint(col, st, s, 1), st, ramp(p, .10, .04), 1)


def paint(b, st, path):
    C, sheet = K.Cone(b, st), Sheet(st)
    ink = Ink(st)
    for sh in shells(C, st):
        paint_shell(ink, st, sheet, sh)
    paint_band(ink, st, sheet)
    if st.top:
        if st.top.neck == "bib":
            paint_bib(ink, st, sheet, bib(Bag(), b, C, st, sheet))
        else:
            bd = Bodice(b, C, st)
            y, h = sheet.low, 996 - sheet.low - 6
            paint_top(ink, st, sheet, bd, {"front": Cell(4, y, 262, h, bd.cm["front"]), "back": Cell(270, y, 262, h, bd.cm["back"]), "sleeve": Cell(536, y, 318, h, bd.cm["sleeve"])})
    paint_chips(ink, st, sheet)
    return ink.save(path)


def mats(texdir, st=None, b=None, **kw):
    st = st or Style(**kw)
    os.makedirs(texdir, exist_ok=True)
    return {"skirts": Mat("#FFFFFF", st.shade, paint(b or B.Body(), st, os.path.join(texdir, "skirts.png")), kind="cloth")}


# ---- 款式 --------------------------------------------------------------------------------------------
PENCIL = Style(hem=.462, hem_r=(.1500, .1200), flare=(.9, 3.6), folds="none", count=(24,), wave=0., cling=True)
LONG = Style(hem=.285, hem_r=(.2500, .2250), shorts=False, flare=(.52, 2.6), folds="box", count=(12,), depth=(.0022, .0200), thigh=.30, calf=.70)

WEAR = {
    "nurse": replace(PENCIL, main="#3B4362", shade="#AEB0D6", ink="#191B2E", button="#2A2E48"),
    "crowd_office_f": replace(PENCIL, hem=.500, hem_r=(.1640, .1320), flare=(.6, 2.6), main="#4B4A56", shade="#ADA8C4", ink="#201E2A", seed=9),
    "accessory_owner": replace(LONG, waist=(1.0080, 1.0540), band="button", main="#5C426A", shade="#B2A3D2", ink="#24172F", button="#5E5562", light=1.14),
    "baker": replace(LONG, hem=.190, hem_r=(.2420, .2140), folds="soft", count=(16,), depth=(.0040, .0170), uneven=.45, main="#AB6B49", dark=(.82, .72, .74), deep=(.60, .48, .54), shade="#C3A6BE", ink="#3E1F1C", wave=.006),
    "crowd_casual_f": replace(LONG, hem=.260, hem_r=(.2350, .2100), folds="soft", count=(14,), depth=(.0040, .0180), uneven=.45, main="#EADFCB", dark=(.88, .82, .86), deep=(.70, .62, .70), shade="#CDBFD6", ink="#5A4550", light=1.03,
                              print=("#C9705C", "#F2D58A", "#7E9A84", 2.7, .98), wave=.006, seed=12),
    "cat_granny": replace(LONG, hem=.235, hem_r=(.2800, .2550), flare=(.55, 2.6), folds="knife", count=(20,), depth=(.0020, .0170), groove=.15, main="#6D7169", dark=(.80, .78, .85), deep=(.58, .56, .66), shade="#B4B0C8", ink="#26282C", uneven=.22, wave=.005),
    "fortune": Style(waist=(1.0500, 1.0880), hem=.140, hem_r=(.2900, .2600), flare=(.45, 2.6), ease=.0090, folds="soft", count=(12, 14, 18, 20), depth=(.0045, .0120), tiers=(.865, .640, .400), wave=.005, band="belt", shorts=False, thigh=.30, calf=.90,
                     main="#3B3963", dark=(.68, .66, .78), deep=(.42, .40, .56), light=1.22, trim="#C9A25A", collar=None, stitch="light", shade="#A9A6D8", ink="#14152E",
                     top=Top(neck="scoop", ease=(.8, .85, .95, .9, .85, .8, .6), sleeve=36.5, arm=((12, .8), (18, 1.2), (24, 1.7), (30, 2.2), (33, 2.2), (36, 1.0)), cuff=(1.6, .5), gather=(9, 12))),
    "lost_child": Style(waist=(1.0250, 1.0600), hem=.635, hem_r=(.2200, .1950), ease=.0110, flare=(.30, 2.2), folds="soft", count=(16,), depth=(.0040, .0150), band="plain", pocket="cargo", main="#F4D68A", dark=(.89, .78, .74), deep=(.72, .57, .56), light=1.05,
                        shade="#D3B7C6", ink="#5A3B28", button="#A8763C", wave=.006, seed=3, top=Top(neck="bib")),
    "crowd_kid_f": Style(waist=(1.0350, 1.0550), hem=.610, hem_r=(.2200, .1950), ease=.0100, flare=(.35, 2.2), folds="soft", count=(18,), depth=(.0042, .0150), band="belt", main="#7F8FB3", dark=(.74, .73, .85), deep=(.54, .52, .68), light=1.08,
                         shade="#C3BEDA", ink="#262B48", button="#F4F1EA", collar="#FBFAF7", wave=.006, seed=21, top=Top(neck="round", collar="peter", collar_w=4.6, front=(125.5, 119.5, 113.5), gather=(0, 10))),
    "landlord": Style(waist=(1.0700, 1.0900), hem=.655, hem_r=(.1720, .1400), ease=.0110, hip=.0090, flare=(.5, 2.0), folds="none", count=(40,), wave=.004, band="none", shorts=False, thigh=.45, main="#DD9093", dark=(.86, .74, .82), deep=(.66, .52, .62), light=1.05,
                      shade="#CDB2D0", ink="#57293A", button="#E9A3A0", collar=None, print=("#FFF1DC", "#D9A24C", "#A95A5E", 4.2, .80), seed=8,
                      top=Top(neck="round", ease=(2.2, 2.2, 1.9, 1.5, 1.15, .95, .6), sleeve=48.0, arm=((12, .9), (18, 1.5), (28, 1.8), (36, 2.2), (42, 2.7), (45, 2.4), (48, .9)), cuff=(2.6, .55), collar="shirt", collar_w=5.0,
                              front=(131.0, 125.0, 119.0, 113.0, 105.0, 97.0, 89.0, 81.0, 73.0))),
}


# ---- 预览用：把裙摆算到停稳 --------------------------------------------------------------------------------
def drape(arm, chains, body=None, wind=0., seat=None, wrap=True, rounds=60):
    """姿势摆好以后调。照引擎 FigureSprings 的算法（铰链、碰撞、搭腿、坐面）把每条链算到停稳，写回骨架。
    chains 是 person.assemble 返回的 res["chains"]，body 是体型变过的 Body（res["look"].body）。wind：迎面风速，米每秒。
    seat 坐面高度，不给就看大腿平不平，平了算坐着。wrap 打开时，feel 里有 wrap 的长裙在大腿抬平以后裹着腿走（见下面 around）：
    前片搭过大腿、从膝盖垂到小腿前面，两侧贴着大腿外侧，后片压在腿底下；跑步小腿往后甩平时后片搭在小腿背上。引擎里是 FigureSprings.cs 的 Around、Hug，两边要一致。"""
    import bpy
    import person
    import rig as R
    from mathutils import Matrix, Quaternion
    body = body or B.Body()
    bpy.context.view_layer.update()
    scale = body.height / 1.62
    turn = {b_.name: (arm.pose.bones[b_.name].matrix.to_3x3() @ b_.matrix_local.to_3x3().inverted()).to_quaternion() for b_ in arm.data.bones if ":" in b_.name}
    vec = lambda q, v: np.array(q @ __import__("mathutils").Vector(v))
    world = lambda n, p: np.array(arm.pose.bones[n].matrix @ arm.data.bones[n].matrix_local.inverted() @ __import__("mathutils").Vector(p))
    shapes = []
    for c in person.default_colliders(body):
        n = person.full(c["bone"])
        k = n.split(":")[1]
        if k not in ("Hips", "LeftUpLeg", "RightUpLeg", "LeftLeg", "RightLeg"):
            continue
        a, b_ = np.array(c["at"], float), np.array(c.get("to") or c["at"], float)
        s = dict(a0=a, b0=b_, a=world(n, a), b=world(n, b_), r=c["r"], side=(1 if k == "LeftUpLeg" else -1 if k == "RightUpLeg" else 0), up=0.)
        if s["side"]:
            leg = S.unit(s["b"] - s["a"])
            s["up"] = float(ramp(leg[2], -.75, -.35))
            s["top"] = S.unit(np.cross(leg, [1., 0, 0]))
            s["top"] *= np.sign(s["top"][2]) or 1
        shapes.append(s)
    flat = {s["side"]: s["up"] for s in shapes if s["side"]}
    if seat is None and min(flat.values()) > .9:
        seat = np.array(arm.pose.bones[R.bone("LeftUpLeg")].matrix.to_translation())[2] - .078 * scale

    def near(a, b_, p):
        e = b_ - a
        k = e @ e
        return a + e * np.clip((p - a) @ e / k, 0, 1) if k > 1e-9 else a

    def lean(way, aim, out, lo, hi):
        side = S.unit(out - aim * (out @ aim))
        q = np.clip(np.degrees(np.arctan2(way @ side, way @ aim)), lo, hi)
        return aim * np.cos(np.radians(q)) + side * np.sin(np.radians(q))

    def around(head, tip, ln, side, head0):
        """从 head 出发、长 ln 的一节该往哪走。tip 是梢头在 T 姿的位置：它在腿的哪一侧，跟着腿骨转过去还在哪一侧，
        离腿最多 slack（后面多留一点，不然屁股那里顶出来）；剩下的长度全顺着腿走。走过膝盖就换小腿。"""
        n, slack = R.bone(("Left" if side > 0 else "Right") + "UpLeg"), (.140 if tip[1] - head0[1] > .02 else .100) * scale
        a, b_ = legs_[side]["thigh"]
        axis = S.unit(b_ - a)
        far, far0 = (head - a) @ axis, np.linalg.norm(b_ - a)
        if far > far0 * .78 or (tip[1] - head0[1] > .02 and far + ln > far0 + ln * .35):      # 腿后面的一节要是会从膝盖底下捅出去，就提前拐到小腿后面
            n, slack = n.replace("UpLeg", "Leg"), .098 * scale
            a, b_ = legs_[side]["calf"]
            axis = S.unit(b_ - a)
        a0, b0 = rest_[n]
        u = tip - a0 - S.unit(b0 - a0) * ((tip - a0) @ S.unit(b0 - a0))
        u = vec(turn[n], u) * min(1, slack / max(np.linalg.norm(u), 1e-6))
        h = head - a - axis * ((head - a) @ axis)
        gap = u - h
        return S.unit(gap + axis * np.sqrt(max(ln * ln - gap @ gap, 0)))
    J1 = body.joints
    rest_, legs_ = {}, {1: {}, -1: {}}
    for side, nm in ((1, "Left"), (-1, "Right")):
        m = np.array([side, 1, 1.])
        for k, p0, p1 in (("thigh", "UpLeg", "Leg"), ("calf", "Leg", "Foot")):
            n = R.bone(nm + p0)
            rest_[n] = np.array(J1[p0]) * m, np.array(J1[p1]) * m
            legs_[side][k] = world(n, rest_[n][0]), world(n, rest_[n][1])
    floor = min(legs_[q]["calf"][1][2] for q in (1, -1)) - J1["Foot"][2] + .012
    legs_mid = np.array(J1["UpLeg"])
    kick = {q: float(ramp(S.unit(legs_[q]["calf"][1] - legs_[q]["calf"][0])[1], .50, .95)) for q in (1, -1)}
    I = Quaternion()
    for c in chains.values():
        feel = dict(next((v for k, v in person.FEEL.items() if c["name"].startswith(k)), person.FEEL["hair"]), **(c["feel"] or {}))
        if feel["kind"] != "skirt" or not feel.get("hinge"):
            continue
        P = np.asarray(c["points"], float)
        D = turn[c["parent"]]
        cloth = D.slerp(I, .85)
        head = world(c["parent"], P[0])
        hug = wrap and feel.get("wrap")
        outs = [S.unit((P[i + 1] - P[i]) * [1, 1, 0]) for i in range(len(P) - 1)]
        lap = any(-q[1] > .8 for q in outs)
        for i in range(len(P) - 1):
            a0 = P[i + 1] - P[i]
            ln = np.linalg.norm(a0)
            a0 = a0 / ln
            rest = cloth.slerp(D, 0 if i == 0 else .35)
            aim, out = vec(rest, a0), vec(cloth, outs[i])
            axle = np.cross(vec(cloth, (0, 0, 1)), out)
            pull = (1.3 + 3.9 * feel["stiff"]) * 2 * np.pi
            way = aim * ln + np.array([0, 1., 0]) * wind * 1.5 / pull ** 2 + (np.array([0, 0, -1.]) - vec(D, (0, 0, -1))) * 9.8 * feel["gravity"] * 2 / pull ** 2
            way = lean(way - axle * (way @ axle), aim, out, -feel["inner"], 9)
            nxt = head + way * ln
            side = 1 if outs[i][0] > .3 else -1 if outs[i][0] < -.3 else 0
            up = flat[side] if side else (flat[1] + flat[-1]) / 2
            for _ in range(rounds // 10):
                hit = False
                for s in shapes:
                    off = nxt - near(s["a"], s["b"], nxt)
                    r = min(s["r"] + feel["radius"], np.linalg.norm(P[i + 1] - near(s["a0"], s["b0"], P[i + 1])) - .002)
                    if lap and s["up"] > 0:
                        lie = s["r"] + .005
                        h = off @ s["top"]
                        if outs[i][0] * s["side"] > -.1 and h < lie * s["up"]:
                            hit = True
                            nxt = nxt + s["top"] * (lie * s["up"] - h)
                            w = nxt - head
                            w = w - axle * (w @ axle)
                            nxt = head + S.unit(w) * ln
                            off = nxt - near(s["a"], s["b"], nxt)
                        r = mix(r, min(r, lie), s["up"])
                    d = np.linalg.norm(off)
                    if r <= 0 or d >= r or d < 1e-5:
                        continue
                    hit = True
                    w = near(s["a"], s["b"], nxt) + off * (r / d) - head
                    w = w - axle * (w @ axle)
                    nxt = head + S.unit(w) * ln
                if not hit:
                    break
            way = lean(S.unit(nxt - head), aim, out, -feel["inner"], feel["limit"])
            if hug and up > 0:
                q = [around(head, P[i + 1], ln, s_, legs_mid) for s_ in ((side,) if side else (1, -1))]
                way = S.unit(mix(way, S.unit(np.mean(q, 0)), up))
                if head[2] + way[2] * ln < floor:                             # 拖到地上的布往外铺，不穿进地里
                    drop = np.clip((floor - head[2]) / ln, -1, 1)
                    way = S.unit(out * [1, 1, 0]) * np.sqrt(1 - drop * drop) + np.array([0, 0, 1.]) * drop
            elif hug and outs[i][1] > .3 and P[i + 1][2] < J1["Leg"][2] and max(kick.values()) > 0:
                k_ = {s_: kick[s_] * (1. if side else .8) for s_ in ((side,) if side else (1, -1))}      # 跑步小腿往后甩平：后片搭在小腿背上
                for s_, w_ in k_.items():
                    way = S.unit(mix(way, around(head, P[i + 1], ln, s_, legs_mid), w_))
            elif seat is not None and head[2] + way[2] * ln < seat:
                drop = np.clip((seat - head[2]) / ln, -1, 1)
                f = S.unit(out * [1, 1, 0]) * (1 if -outs[i][1] > .3 else -1)
                way = f * np.sqrt(1 - drop * drop) + np.array([0, 0, 1.]) * drop
            V = __import__("mathutils").Vector
            now = V(aim).rotation_difference(V(way)) @ rest
            b_ = arm.pose.bones[c["bones"][i]]
            r0 = b_.bone.matrix_local.to_quaternion()
            b_.matrix_basis = (r0.inverted() @ D.inverted() @ now @ r0).to_matrix().to_4x4()
            head, D = head + way * ln, now
    bpy.context.view_layer.update()
