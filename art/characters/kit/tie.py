"""领带：压在领面底下的一圈、结、垂到皮带上沿的大片，可加领带夹。飘动链一条三节，根在结底下、挂在 Spine1 上：
大片盖着的是肚子，跟 Spine2 走的话身子一扭就陷进衬衫。

    w = closet.outfit(shirt=dict(st=shirt.Style(with_bow=False)), tie=dict(st=tie.WEAR["player_male"]))

贴着母版衬衫的前胸做：CHEST 是衬衫前中的 y，按默认松量量的；里面换成别的衣服、胸口更厚时加 lift。
内部用厘米，出口处换成米。
"""
import os
from dataclasses import dataclass

import numpy as np
from PIL import Image

import legs
import mesh
import parts as PT
from parts import Mat, Part
from trousers import dash, lay, rgb, track, unit

# 衬衫前中外表面：高度、y（厘米）。领口以上是敞着的，顺着领边的斜率延上去
CHEST = np.array([[98, -9.1], [101, -9.6], [104, -10.0], [107, -10.25], [110, -10.4], [113, -10.55], [116, -10.8], [119, -11.0], [121, -11.02], [123, -10.6],
                  [125, -10.2], [127, -9.2], [128, -8.68], [129, -8.10], [130, -7.40], [131, -6.70], [132, -6.05], [133, -5.45], [134.5, -4.75]])
# 脖子上那一圈只做领面前沿露出来的一截，根部藏在领面底下。绕到后面的不做：它整圈被领子盖着，
# 组装时剪暗面会连带把前面露着的也当成藏在领子里剪掉
NECK = ((5.0, -1.9, 135.3), (4.2, -3.3, 134.5))


@dataclass
class Style:
    main: str = "#8DB6EF"
    light: str = "#B4D2F8"
    dark: str = "#6A95E0"
    deep: str = "#4A6CB8"
    shade: str = "#B0C0F0"
    ink: str = "#33457A"
    knot: float = 132.4                 # 结的上沿高度（厘米）；衬衫领口敞到 131.75
    loose: float = 0.0                  # 结往下松几厘米，脖子那圈跟着拉下来
    skew: float = 0.0                   # 整条往人物左侧歪几度
    slide: float = 0.0                  # 结往人物左侧偏几厘米
    tip: float = 103.2                  # 尖端高度（厘米）
    width: float = 6.4                  # 最宽处
    size: float = 1.0                   # 结的大小
    lift: float = 0.0                   # 离胸口再远几厘米
    stripe: tuple = ()                  # 斜纹：(颜色, 间距, 半宽)，厘米
    clip: str = None                    # 领带夹颜色
    clip_z: float = 117.5


def tones(main):
    c = rgb(main).astype(float)
    L = c.mean()
    h = lambda q: "#%02X%02X%02X" % tuple(np.round(np.clip(q, 0, 1) * 255).astype(int))
    return dict(main=main, light=h(c + (1 - c) * (.12 + .25 * L)), dark=h(c * [.76, .77, .86]), deep=h(c * [.50, .52, .66]), shade="#B6AFCB", ink=h(c * [.30, .30, .40]))


def dye(main, **kw):
    return Style(**{**tones(main), **kw})


# 拆成四个部件：背面和侧边总对着衬衫、结的两侧斜对着胸口、脖子那圈压在领面底下，和正面放在一起的话，
# 组装时会以为整条领带穿在衬衫里面，正面也跟着剪掉几块
GROUPS = ("tie", "tie_knot", "tie_loop", "tie_back")
ramp, mix, bell = legs.ramp, legs.mix, legs.bell
TW, TH = 512, 1024                       # 贴图：左边大片正面，右边依次是背面、结、脖子那圈、领带夹


def px(x, y):
    return np.stack([np.asarray(x, float) / TW, 1 - np.asarray(y, float) / TH], -1)


class Hang:
    """领带挂在哪里：结的位置、大片的中线和宽窄。"""

    def __init__(self, st):
        self.st = st
        self.top = st.knot - st.loose                                      # 结的上沿
        self.low = self.top - 3.1 * st.size                                # 结的下沿
        self.x0 = st.slide

    def chest(self, z):
        return np.interp(z, CHEST[:, 0], CHEST[:, 1]) - .50 - self.st.lift

    def mid(self, z):
        """中线的 x。歪的时候越往下偏得越多，到尖端又垂回来一点。"""
        d = self.top - np.asarray(z, float)
        return self.x0 + np.tan(np.radians(self.st.skew)) * d * (1 - .018 * d)

    def lie(self, x, z, off=0.0):
        """贴着胸口的点：横向跟着胸口略微弯。"""
        r = np.asarray(x, float)
        return np.stack(np.broadcast_arrays(r, self.chest(z) + .013 * r ** 2 - off, z), -1)


def blade(H, st):
    """大片。返回 (正面 (行, 列, 3), 每行离结多远 cm, 列 -1..1, 厚度方向)。"""
    u = np.array([-1, -.62, -.30, 0, .30, .62, 1])
    s = np.array([0, .035, .08, .14, .21, .30, .40, .50, .60, .69, .77, .84, .90, .95, 1.0])
    L = H.low + .5 - st.tip
    vee = .62 * st.width * np.abs(u)
    z = H.low + .5 - s[:, None] * (L - vee[None])
    hw = np.interp(s, [0, .06, .2, .45, .75, .87, 1.0], [.80, .98, 1.55, 2.30, 2.95, 3.20, 3.20]) * st.width / 6.4
    hw[0] *= st.size ** .5
    x = H.mid(z) + hw[:, None] * u[None]
    # 结下面捏出来的一个窝，两边两道棱往下散；整片中间略鼓，下摆轻轻荡出一道弯
    pinch = np.exp(-s / .085)[:, None]
    off = .10 - pinch * (.42 * bell(u, 0, .28) - .16 * bell(np.abs(u), .55, .25))[None]
    off = off + .16 * ramp(s, .1, .5)[:, None] * (1 - u ** 2)[None] + .10 * np.sin(s * 7.5)[:, None] * ramp(s, .3, .7)[:, None]
    P = H.lie(x, z, off)
    return P, s, u, hw


def build(b=None, st=None, **kw):
    st = st or Style(**kw)
    H = Hang(st)
    V, F, U, S, K, G = [], [], [], [], [], []

    def add(v, f, uv, s=None, ink=1.0, group="tie"):
        n = sum(len(q) for q in V)
        v = np.asarray(v, float).reshape(-1, 3)
        V.append(v), U.append(np.asarray(uv).reshape(-1, 2)), F.extend([[int(i) + n for i in q] for q in f])
        S.append(np.full(len(v), -1.0) if s is None else np.asarray(s, float).ravel()), K.append(np.broadcast_to(ink, len(v))), G.append(np.full(len(v), GROUPS.index(group)))
    # 大片：正面、收边、背面一张皮
    P, s, u, hw = blade(H, st)
    m, n = P.shape[:2]
    thick = .32
    back = np.array([1, .55, 0, -.55, -1])
    B_ = np.stack([np.stack([np.interp(q, u, P[i, :, k]) for k in range(3)], -1) for i in range(m) for q in back]).reshape(m, 5, 3)
    B_[..., 1] += thick
    inset = np.array([.985, 1, 1, 1, .985])
    B_[..., 0] = H.mid(B_[..., 2]) + (B_[..., 0] - H.mid(B_[..., 2])) * inset
    y = 8 + (P[:1, 3, 2] - P[..., 2]) * 33.5
    front = px(136 + u[None] * hw[:, None] * 36, y)
    add(P, legs.grid_faces(m, n), front, np.repeat(s, n))
    yb = 8 + (P[0, 3, 2] - B_[..., 2]) * 33.5
    # 侧边一条单独接：正面右边 -> 背面右边，背面左边 -> 正面左边
    for a_, b_, xs in ((P[:, -1:], B_[:, :1], (272, 278)), (B_[:, -1:], P[:, :1], (334, 340))):
        add(np.concatenate([a_, b_], 1), legs.grid_faces(m, 2), px(np.broadcast_to(xs, (m, 2)), np.repeat(yb[:, :1], 2, 1)), np.repeat(s, 2), group="tie_back")
    add(B_, legs.grid_faces(m, 5), px(np.broadcast_to([278, 295, 306, 317, 334], (m, 5)), yb), np.repeat(s, 5), group="tie_back")
    # 尖端封口
    e = [P[-1], B_[-1][::-1]]
    r0, r1 = e[0], np.stack([np.interp(u, back[::-1], e[1][:, k]) for k in range(3)], -1)
    r1[[0, -1]] = B_[-1][[4, 0]]
    r1[3] = B_[-1][2]
    add(np.stack([r0, r1]), legs.grid_faces(2, n), px(np.tile(np.linspace(272, 340, n), 2), np.repeat([1000, 1006], n)), np.ones(2 * n), group="tie_back")
    # 结：上宽下窄的梯形，正面三道折面，两侧收进去
    z = H.low + np.array([-.10, .10, .55, 1.15, 1.8, 2.4, 2.85, 3.10]) * st.size
    w = np.array([.86, 1.02, 1.12, 1.26, 1.42, 1.56, 1.60, 1.42]) * st.size
    d = np.array([.62, .92, 1.05, 1.12, 1.12, 1.02, .80, .42]) * st.size
    a = np.radians([-100, -72, -48, -22, 0, 22, 48, 72, 100])
    R = []
    for zz, ww, dd in zip(z, w, d):
        sq = np.sign(np.sin(a)) * np.abs(np.sin(a)) ** .80
        tilt = .10 * np.sin(a) * st.size                                  # 一边高一边低，缠过去的那片
        cz = zz + tilt
        R.append(H.lie(H.mid(zz) + ww * sq, cz, dd * np.cos(a) + .02))
    R = np.array(R)[::-1]
    uu = 422 + 78 * np.sin(np.clip(a, -np.pi / 2, np.pi / 2)) + np.array([-4, 0, 0, 0, 0, 0, 0, 0, 4])
    vv = 14 + (R[0, 4, 2] - R[:, 4, 2]) / (R[0, 4, 2] - R[-1, 4, 2]) * 176
    add(R, legs.grid_faces(8, 9), px(np.tile(uu, 8), np.repeat(vv, 9)), group="tie_knot")
    for i, way in ((0, 1), (-1, -1)):                                     # 上下口封住
        c = R[i].mean(0) + [0, .15, 0]
        f = [[j, 9, j + 1] if way < 0 else [j + 1, 9, j] for j in range(8)]
        add(np.concatenate([R[i], c[None]]), f, px(np.full(10, 422.), np.full(10, 14. if i == 0 else 192.)), ink=0, group="tie_back")
    # 脖子那圈：左右各半，前端钻进结里
    for sd in (1, -1):
        kz = H.top - .55 * st.size
        end = H.lie(H.mid(kz) + sd * .75 * st.size, kz, .30)
        near = np.array([sd * 2.6 + H.x0 * .5, 0, mix(kz, 134.0, .58)])
        near[1] = H.chest(near[2]) + .20
        pts = [np.array(q) * [sd, 1, 1] for q in NECK] + ([near] if st.loose < 2 else [np.array([sd * 3.3 + H.x0 * .3, H.chest(132.6) + .1, 132.6]), near]) + [end]
        m_ = 9 if st.loose < 2 else 12
        q = mesh.catmull(np.array(pts), m_)
        t = np.gradient(q, axis=0)
        c = q - [0, 2.9, 0]
        c[:, 2] = 0
        k = np.linspace(0, 1, m_)
        q[:, 1] = np.where(k > (.35 if st.loose < .8 else .28), np.minimum(q[:, 1], H.chest(q[:, 2]) + .20 - 1.05 * ramp(st.loose, .8, 1.6) * ramp(k, .32, .58)), q[:, 1])
        # 顺着胸口走，不抄近路钻进衬衫；松开的那种离胸口一厘米多，再近就会被当成穿在衬衫里面剪掉
        fr = ramp(k, 0, .45)[:, None]
        nn = unit(unit(c) * (1 - fr) + np.array([sd * .10, -1, .45]) * fr)
        dd = -unit(np.cross(nn, t)) * sd                                   # 横着走时朝上，拐下来以后朝外
        wide = np.interp(k, [0, .35, .7, 1], [.80, .95, 1.10, .85])[:, None]
        rows = np.stack([q + dd * wide + nn * -.10, q + dd * wide * .8 + nn * .04, q + nn * .10, q - dd * wide * .8 + nn * .04, q - dd * wide - nn * .10], 1)
        f = legs.grid_faces(m_, 5)
        a0 = rows[4]
        nrm = np.cross(rows[5][1] - a0[1], a0[3] - a0[1])
        if nrm @ nn[4] < 0:
            f = mesh.flip(f)
        add(rows, f, px(np.tile([345, 360, 422, 484, 500], m_), np.repeat(212 + 250 * k, 5)), group="tie_loop")
    if st.clip:
        # 领带夹：一根扁条横着别在大片上，右端（人物右侧）齐着边
        zc = st.clip_z
        i = np.interp(-zc, -P[:, 3, 2], np.arange(m))
        hwz = np.interp(i, np.arange(m), hw)
        x = H.mid(zc) + np.array([-hwz - .12, -hwz * .4, hwz * .35, hwz * .80])
        yc = np.interp(i, np.arange(m), P[:, 3, 1])
        prof = [(.02, .30), (-.24, .28), (-.30, .16), (-.30, -.16), (-.24, -.28), (.02, -.30)]
        R = np.array([[[xx, yc + .013 * (xx - H.mid(zc)) ** 2 - .03 + o, zc + h] for xx in x] for o, h in prof])
        sc = np.full(R.shape[:2], np.interp(i, np.arange(m), s))
        add(R, legs.grid_faces(6, 4), px(np.tile([350, 390, 440, 490], 6), np.repeat([484, 490, 500, 530, 540, 546], 4)), sc, .6)
        for j, way in ((0, 1), (3, -1)):
            f = [[5, 4, 3, 2], [5, 2, 1, 0]]
            add(R[:, j], f if way > 0 else mesh.flip(f), px(np.full(6, 350. + 140 * (j > 0)), [484, 490, 500, 530, 540, 546]), sc[:, 0], 0)
    zs = np.array([H.low + .3, mix(H.low, st.tip, .34), mix(H.low, st.tip, .68), st.tip])
    pts = [tuple(float(q) * .01 for q in H.lie(H.mid(q), q, .1)) for q in zs]
    feel = dict(kind="ribbon", stiff=.74, drag=.50, gravity=.40, radius=.012, limit=24)

    v, uv, s, ink, g = (np.concatenate(q) for q in (V, U, S, K, G))
    nm, out = PT.normals(v, F), []                                          # 法线合在一起算，拆开以后墨线照样包得住边
    for i, name in enumerate(GROUPS):
        on = g == i
        new = np.cumsum(on) - 1
        w, bones = weights(v[on], s[on])
        out.append(Part(name, v[on] * .01, [[int(new[k]) for k in q] for q in F if on[q[0]]], "tie", uv[on], .0010, st.ink, bones=bones, thin=ink[on],
                        normals=nm[on], springs=[dict(name="tie", parent="Spine1", points=pts, w=w, feel=feel)]))
    return out


def weights(v, s):
    """结和脖子那圈（s 是 -1）跟上胸；大片（s 0–1）越往下越归飘动链，留两成给腰，弯腰时不会离开肚子太远。返回 (链, 骨)。"""
    hang = s >= 0
    k = ramp(s, .02, .30) * .82 * hang
    zz = v[:, 2]
    sp2 = ramp(zz, 113, 124)
    sp1 = (1 - sp2) * ramp(zz, 100, 108)
    neck = np.where(hang, 0, .55 * ramp(zz, 133.5, 136.5))
    g = np.interp(s, [.05, .34, .68, 1.0], [0, .55, 1.5, 2.3])            # 0–2 对应三节
    w = {i: k * np.clip(1 - np.abs(g - i), 0, 1) for i in range(3)}
    w[2] = k * np.where(g > 2, 1, np.clip(1 - np.abs(g - 2), 0, 1))
    return w, {"Spine2": sp2 * (1 - neck), "Spine1": sp1, "Spine": 1 - sp2 - sp1, "Neck": neck}


# ---- 贴图 --------------------------------------------------------------------------------------------
def paint(st, path, ss=2):
    c = {k: rgb(getattr(st, k)) for k in ("main", "light", "dark", "deep")}
    y, x = np.mgrid[0:TH * ss, 0:TW * ss].astype(np.float32)
    x, y = (x + .5) / ss, (y + .5) / ss
    col = np.empty((*x.shape, 3), np.float32)
    col[:] = c["main"]
    H = Hang(st)
    X, Z = (x - 136) / 36, (y - 8) / 33.5                                 # 大片正面：离中线、离结底下多少厘米
    L = H.low + .5 - st.tip
    face = x < 268
    k = st.width / 6.4
    zz = Z / L
    half = np.interp(zz, [0, .06, .2, .45, .75, .87, 1.0], [.80, .98, 1.55, 2.30, 2.95, 3.20, 3.20]) * k
    if st.stripe:
        s, gap, w = st.stripe
        on = face * ramp(np.abs((X * .75 + Z) * .8 % gap - gap / 2), w + .03, w - .03)
        q = (x > 340) * (y < 205) * ramp(np.abs(((x - 422) / 45 * .75 + y / 50) * .8 % gap - gap / 2), w + .03, w - .03)
        col = lay(col, rgb(s), np.maximum(on, q))
    # 人物右侧（贴图左边）受光，左边一条暗面收得利落，跟着宽窄走
    edge = half - .55 * k - .25 * np.sin(Z * .23 + .6)
    col = lay(col, c["dark"], face * ramp(X, edge + .02, edge + .06) * ramp(Z, 1.2, 3.5) * .55)
    for sd in (1, -1):                                                    # 两条长边一线亮
        col = lay(col, c["light"], face * ramp(np.abs(X * sd - half + .16), .07, .03) * ramp(Z, .8, 2) * .8)
    b = 3.97 * k
    d = np.abs(Z - (L - np.abs(X) * .62 * st.width / (3.2 * k)) + .20)       # 尖端两条斜边
    col = lay(col, c["light"], face * ramp(d, .09, .04) * .8)

    def wedge(P, w, tone, m, lean=.35, sharp=1.3):
        nonlocal col
        P = mesh.catmull(np.array(P, float), 26)
        d, t = track(X, Z, P)
        f = np.where(t < lean, np.clip(t / lean, 0, 1) ** .7, np.clip((1 - t) / (1 - lean), 0, 1) ** sharp) * w
        col = lay(col, c[tone], face * (t > .001) * (t < .999) * ramp(np.abs(d), f + .02, f - .03) * m * (f > .02))
    # 结底下的窝：一头齐、一头尖的影子，两边各一道细折
    col = lay(col, c["dark"], face * ramp(Z, .95, .80) * .9)
    wedge([(0, .4), (.05, 2.0), (.12, 4.4)], .36, "dark", .95, .10, 1.1)
    wedge([(.02, .4), (.06, 1.5), (.10, 3.0)], .19, "deep", .9, .10, 1.1)
    wedge([(-.52, .6), (-.72, 2.4), (-.82, 5.2)], .12, "dark", .9, .15)
    wedge([(.55, .6), (.86, 2.6), (1.0, 4.6)], .14, "dark", .9, .15)
    wedge([(-.30, .7), (-.36, 2.0), (-.46, 3.8)], .10, "light", .9, .2)
    # 大片上一道斜着的软折，另一侧一道浅的反光
    wedge([(2.9 * k, L * .56), (1.6 * k, L * .60), (.2, L * .70)], .30, "dark", .42, .25, 1.6)
    wedge([(-2.4 * k, L * .40), (-1.5 * k, L * .47), (-1.0, L * .60)], .22, "light", .45, .3, 1.5)
    # 背面、侧边
    side = (x >= 268) & (x < 343)
    col = lay(col, c["dark"] * .92, side)
    # 结
    kn = (x >= 343) & (y < 205)
    u, v = (x - 422) / 78, (y - 14) / 176
    col = lay(col, c["light"], kn * bell(u, -.18, .34) * ramp(v, .10, .22) * ramp(v, .62, .40) * .5)
    lip = u * .14 + .06                                                   # 上沿翻过去的一道
    col = lay(col, c["dark"], kn * ramp(v, lip + .01, lip - .01) * .8)
    fold = -.40 + .52 * v                                                 # 缠过去那片的斜边
    col = lay(col, c["dark"], kn * ramp(u, fold - .01, fold + .01) * ramp(u, fold + .34 * np.clip(1 - v, 0, 1), fold + .32 * np.clip(1 - v, 0, 1)) * .75)
    col = lay(col, c["deep"], kn * ramp(np.abs(u - fold), .035 * np.clip(1.1 - v, 0, 1) + .004, .008) * .8)
    col = lay(col, c["dark"], kn * ramp(u, .74, .77) * .9)
    col = lay(col, c["dark"], kn * ramp(v, .90, .93) * .7)
    # 脖子那圈：越靠领面里越暗
    nb = (x >= 343) & (y >= 206) & (y < 470)
    t = (y - 212) / 250
    col = lay(col, c["dark"], nb * ramp(t, .34, .26))
    col = lay(col, c["dark"], nb * ramp(x, 470, 476) * .8)
    col = lay(col, c["light"], nb * ramp(np.abs(x - 366), 5, 3) * ramp(t, .36, .42) * .7)
    # 织纹
    g = np.sin((x + y) * 2 * np.pi / 4.2)
    col = col * (1 + .010 * g)[..., None]
    if st.clip:
        m = rgb(st.clip)
        cl = (x >= 343) & (y >= 476) & (y < 552)
        col = lay(col, m, cl)
        col = lay(col, m * [.55, .53, .60], cl * ramp(y, 520, 522))
        col = lay(col, np.ones(3, np.float32), cl * ramp(np.abs(x + (y - 512) * .8 - 395), 14, 12) * (y < 521) * .9)
    im = Image.fromarray((np.clip(col, 0, 1) * 255 + .5).astype("uint8"))
    im.resize((TW, TH), Image.LANCZOS).save(path)
    return path


def mats(texdir, st=None, **kw):
    st = st or Style(**kw)
    os.makedirs(texdir, exist_ok=True)
    return {"tie": Mat("#FFFFFF", st.shade, paint(st, os.path.join(texdir, "tie.png")), kind="cloth")}


# ---- 谁系哪条 ----------------------------------------------------------------------------------------
SCHOOL = Style()
WEAR = {
    "player_male": Style(loose=.70, slide=.08, skew=.4, size=1.05, tip=98.6),
    "crowd_boy_a": Style(loose=.0),
    "crowd_boy_b": Style(loose=.5, skew=-.5),
    "band_bass": Style(loose=.6, skew=.6),
    "gardener": Style(loose=.8, skew=.8),
    "band_guitar": Style(loose=5.0, slide=-.5, skew=2.4, tip=102.0),            # 领口敞着，松松垮垮
    "club_ai_head": Style(loose=2.2, slide=.8, skew=-5.0, tip=103.4),           # 歪着
    "teacher_homeroom": dye("#53535C", light="#74747F", width=6.0, clip="#C9CBD2", knot=135.2, lift=-.2),
    "guard": dye("#2E3F70", knot=135.2, lift=-.2),
    "station_staff": dye("#A8303C", knot=135.2, lift=-.2),
    "crowd_office_m": dye("#7A3140", light="#9A4A58", stripe=("#C9B9A8", 2.6, .16), width=6.2, knot=135.2, lift=-.32),
}
