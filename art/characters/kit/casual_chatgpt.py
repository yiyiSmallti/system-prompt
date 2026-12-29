"""ChatGPT 的周末便服：白色无袖连衣裙、淡紫长开衫、银链流苏、白色绑带低跟鞋。

    w = casual_chatgpt.dressed()          # 整身的 Worn，looks/chatgpt_casual.py 用
    closet.outfit(casual_chatgpt=dict(st=casual_chatgpt.COAT))       # 单要开衫（部件 cardigan）
    closet.outfit(casual_chatgpt=dict(st=casual_chatgpt.TRIM))       # 单要小饰品：腰链、领口的银饰、鞋花、开衫角上的流苏

连衣裙的上身是 blouse.py 的无袖衬衫去掉分体袖，裙子是 skirts.py 的一片摆。开衫是 cardigan.py 另载一份、改长了版型：腰以下照裙子的外轮廓往外放，
后片当中弯上去让出尾巴，前角和侧后各垂一个尖角挂流苏。设定图里开衫滑到手肘，这里好好穿在肩上。
下摆跟裙子的飘动链走（组装时 ride），所以流苏的链子接在裙子的链子上，裙子要排在它前面。
"""
import importlib.util
import os
import sys
from dataclasses import dataclass, replace
from functools import lru_cache

import numpy as np
from scipy.interpolate import PchipInterpolator
from scipy.spatial import cKDTree

import blouse
import cardigan
import charms_chatgpt as CH
import footwear as FW
import mesh
import skirt
import skirts
import who_chatgpt
from parts import Mat, Part

# ---- 尺寸和颜色 ---------------------------------------------------------------------------------------
BODY = who_chatgpt.slim()
TOP = replace(blouse.WEAR["chatgpt"], lift=7.5, with_bow=False, armband=False, vee=133.5, throat=135.5, buttons=(130.2, 125.4, 120.6, 115.8), fold=.35, stand=.7)
# 下摆前后一样长，到膝盖；后面撑得比前面深，尾巴整根走在裙子里面，从下摆底下出来
SKIRT = skirts.Style(waist=(1.095, 1.129), hem=.490, hem_r=(.245, .220), hem_y=.035, flare=(.38, 2.2), folds="soft", count=(12,), depth=(.0030, .0250), uneven=.60, wave=.0075, band="plain", thigh=.35, loose=(.520, .680),
                     main="#FBFAFF", dark=(.875, .855, .945), deep=(.74, .70, .86), light=1.0, inside="#D9D2EE", collar=None, shade="#DED8F0", ink="#4E4870", button="#D8D2E6", tex=2048, seed=4)
LEGS = FW.Sock(bare=True, sock=.792, band=.010, squeeze=0, bulge=0, cloth=0., shape=who_chatgpt.leg_shape(), main="#FFF5F1", dark="#F4CDCA", deep="#E3AFAE", sheer="#FFF5F1", glint="#FFFFFF", hem_shadow=0,
               skin=who_chatgpt.FACE.skin, skin_shade=who_chatgpt.FACE.skin_shade)
SILVER = "#D6D0E4"
_X = ((.27, 4.2), (.34, 6.2), (.42, 8.6), (.50, 10.4), (.58, 11.9), (.68, 12.9), (.78, 13.5), (.88, 13.9), (1.0, 14.4))      # 从外侧鞋帮斜上去，绕过脚背，到脚后跟上面收进脚踝那圈带子底下
SHOES = replace(FW.PUMP, kind="ankle_strap", base="#FBFAFF", solec="#D9D3EA", tread="#B9B1D0", lining="#D8CFE6", insole="#E7E0F0", trim=SILVER, metal="#BDB4D2", thread="#CFC7E2", ink="#57507A", shade="#D8D1EC", point=.42, gloss=.6, top=((-17, .95), (-15, .85), (-11, .98), (-6.5, 1.5), (-1.5, 2.6), (4, 3.2), (7.5, 3.3)), low=((-17, .35), (-15.5, .15), (-13.5, .03), (-9, 0), (-6.5, .35), (-4, .95), (-1.5, 1.75), (1, 2.35), (4, 2.6), (7.5, 2.65)),
                straps=(FW.Strap(on="ring", path=_X, w=.62, thick=.16, color=SILVER, n=26), FW.Strap(on="ring", path=tuple((1 - a, h) for a, h in _X), w=.62, thick=.16, lift=.07, color=SILVER, n=26),
                        FW.Strap(on="ring", path=tuple((a, 15.0) for a in np.linspace(0, 1, 13)), w=1.05, thick=.20, lift=.05, color=SILVER, buckle=.30, n=36)))


@dataclass(frozen=True)
class Style:
    piece: str = "coat"
    hem: float = 47.0                     # 开衫下摆罗纹的上沿离地多高（侧面），厘米
    gap: float = 1.9                      # 开衫外层离裙子外轮廓多远
    main: str = "#DACFFC"
    light: str = "#ECE5FF"
    deep: str = "#AB98E0"
    line: str = "#8874C0"
    inside: str = "#BDADEA"
    wood: str = "#A48CDB"
    shade: str = "#D0C6F0"
    ink: str = "#4A3F78"


COAT, TRIM = Style(), Style(piece="trim")
# 下摆各处高低：从后中 0 到门襟缝 1。后中弯上去，侧后和前角各垂一个尖
DIP = np.array([[0, 12.0], [.12, 10.0], [.26, 3.0], [.42, -3.6], [.476, -4.8], [.55, -2.0], [.68, 1.0], [.80, -.5], [.92, -5.5], [1, -8.0]])
FRONT, SIDE_BACK = 1.0, .476              # 流苏挂在哪两处，正对着裙子的第 2、4 条链


# ---- 开衫 ----------------------------------------------------------------------------------------------
def _copy(mod):
    """同一份源码另载一份，改它的模块常量不影响别人的开衫。"""
    spec = importlib.util.spec_from_file_location("_casual_chatgpt_" + mod.__name__, mod.__file__)
    m = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = m
    spec.loader.exec_module(m)
    return m


def _at(cone, z, t, gap):
    """裙子外轮廓往外 gap 厘米处的 (x, y)。t 从正前 0 到正后 .5。"""
    gap = gap + 1.7 * float(cardigan.step(z, 82, 55))                          # 裙摆一圈有起伏，越往下离得越开
    return cone.at(np.array([t]), min(z, 108.) * .01, -gap * .01)[0, :2] * 100


@lru_cache(4)
def loom(st):
    m = _copy(cardigan)
    cone, was, low = skirt.Cone(BODY, SKIRT), PchipInterpolator(cardigan.SECT[:, 0], cardigan.SECT[:, 1:]), cardigan.OPEN
    edge = lambda z: np.interp(z, (st.hem, 80, 95), (.1625, .158, .146))
    rows, open_ = [], []
    for z in np.concatenate([np.linspace(st.hem - 9, st.hem, 2), np.linspace(st.hem, 86, 6)[1:], [92, 98]]):
        e, k = edge(z), float(cardigan.step(z, 80, 100))
        new = np.array([_at(cone, z, .5, st.gap)[1], *np.concatenate([_at(cone, z, t, st.gap) for t in (.435, .365, .25, e + .042, e)])])
        rows.append([z, *(new * (1 - k) + was(max(z, 78.)) * k)])
    out = lambda q, z: q + np.array([1.3, .9]) * (1 - cardigan.step(z, 111, 126))[:, None]             # 前襟在腰上再敞开一点，露出腰链
    top, seam, low = cardigan.SECT[-4:].copy(), cardigan.SEAM.copy(), low.copy()
    top[:, 10:12] = out(top[:, 10:12], top[:, 0])
    seam[:, :2], low[7:, :2] = out(seam[:, :2], seam[:, 2]), out(low[7:, :2], low[7:, 2])
    m.SEAM = seam
    m.SECT = np.concatenate([rows, top])
    sec = PchipInterpolator(m.SECT[:, 0], m.SECT[:, 1:])
    lean = PchipInterpolator(low[:7, 2], low[:7, :2] - was(low[:7, 2])[:, 9:11])                     # 门襟从缝往哪边伸：高处照原来的，低处顺着裙子
    for z in (st.hem - 9, st.hem + 2, 58, 70, 82, 94, 103):
        k = float(cardigan.step(z, 72, 98))
        p = sec(z)[9:11]
        a = _at(cone, z, edge(z) - .024, st.gap + .5) - _at(cone, z, edge(z), st.gap)
        open_.append([*(p + a * (1 - k) + lean(max(z, 73.)) * k), z])
    m.OPEN = np.concatenate([open_, low[7:]])
    m._SEC = sec
    m.SWAY = DIP
    m.droop = lambda u, z: PchipInterpolator(DIP[:, 0], DIP[:, 1])(np.clip(u, 0, 1)) * m.step(z, 102, st.hem - 2)
    F = m.Fold
    keep = [f for f in cardigan.FOLDS if f.chart == "s" or min(n[1] for n in f.nodes) > 93]
    long_ = lambda x0, z0, x1, w, hard: F("k", ((x0, z0, .06, .1, 0, 0), (x0 * .8 + x1 * .2, z0 - 9, .22, w * .7, .12, .26), (x0 * .4 + x1 * .6, (z0 + st.hem) / 2, .28, w, .30, .34), (x1, st.hem + 9, .20, w, .28, .34), (x1 * 1.02, st.hem + 2, .1, w * .8, .16, .30)), hard)
    ahead = lambda x0, z0, x1, w, hard: replace(long_(x0, z0, x1, w, hard), chart="f")
    calm = lambda f: tuple((*n[:4], n[4] * .8, n[5] * (.55 if n[1] > 118 else 1)) for n in f.nodes) if f.chart in "fb" else f.nodes            # 浅色的布，折影放淡；肩头吊下来的那几滴干脆不要，看着像污渍
    keep = [f for f in keep if not (f.chart in "fb" and f.nodes[0][1] > 129 and f.nodes[0][0] > 15)]
    m.FOLDS = tuple(F(f.chart, calm(f), f.hard, f.soft, f.line) for f in keep) + (
        long_(9.0, 112, 15.5, 1.9, 1), long_(-9.6, 110, -15.0, 2.2, -1), long_(5.0, 100, 9.4, 1.7, 1), long_(-5.6, 97, -9.8, 1.6, -1), long_(12.4, 92, 20.0, 1.6, 1), long_(-12.8, 95, -20.6, 1.5, -1),
        ahead(15.4, 106, 22.6, 1.4, -1))
    rim, m.nook = m.rim, None

    def faint(g, X):
        """腋下那团影子放淡：浅色的布上原来的深浅像一块污渍。顺手记下腋下在哪，斜格要让开。"""
        C, nook = rim(g, X)
        m.nook = cKDTree(C[nook > .5])
        return C, nook * .30
    m.rim = faint
    crease = m.crease
    m.crease = lambda I, sleeve, P, N, hit, g: (crease(I, sleeve, P, N, hit, g), pattern(m, I, sleeve, P, g))[0]
    return m


CABLE, TURN = 7.4, 7.2                    # 麻花离门襟缝多远、多长绞一圈，厘米


def pattern(m, I, sleeve, P, g):
    """袖子上斜格的针路，前片下半截一条麻花。只画在图上。"""
    if sleeve:
        free = m.nook.query(np.nan_to_num(np.abs(P[..., :1]) * [1, 0, 0] + P * [0, 1, 1]).reshape(-1, 3), distance_upper_bound=12)[0].reshape(I.a.shape)
        free = m.step(free, 2, 7)                                                # 腋下的布收得紧，斜格到这里会拧成一团
        for sgn in (1, -1):
            q = (I.a * .84 + sgn * I.b * .54) / 5.6
            d = np.abs(q - np.floor(q) - .5) * 5.6
            I.cover(free * .20 * (1 - m.step(d, .10, .42))), I.add(.16, free * m.bump(d - .62, .16, .16))
        return
    edge = cKDTree(m.along(g.X[g.body[:, m.J]], np.linspace(0, 1, 900)))
    d = np.minimum(edge.query(np.nan_to_num(P).reshape(-1, 3), distance_upper_bound=14)[0], 99).reshape(I.a.shape)
    z = P[..., 2]
    on = m.step(z, 101, 95) * (P[..., 1] < 9) * (P[..., 0] > 0)
    u = d - CABLE
    w = 2 * np.pi * z / TURN
    for s in (-1, 1):                                                         # 麻花两边的沟
        I.cover(on * .34 * (1 - m.step(np.abs(u - s * 3.1), .10, .50)))
    top = np.full(I.a.shape, -9.)
    dark, lit, ink = [np.zeros(I.a.shape, np.float32) for _ in range(3)]
    for k in range(3):                                                        # 三股辫：谁在上面谁盖住别人
        p = w + 2 * np.pi * k / 3
        c, h = 1.75 * np.sin(p), np.sin(2 * p)
        e = np.abs(u - c)
        mine = (e < 1.0) & (h > top)
        top = np.where(mine, h, top)
        dark = np.where(mine, .55 * m.step(e, .45, 1.0), dark)
        lit = np.where(mine, .55 * (1 - m.step(e, .0, .7)), lit)
        ink = np.where(mine, .60 * m.bump(e - .93, .07, .05), ink)
    I.cover(on * dark), I.add(on, lit), I.ink.__setitem__(slice(None), np.maximum(I.ink, on * ink))


def coat(st):
    own = cardigan.Style(band=2.8, hem=4.6, cuff=5.6, over=-1.6, drop=0., pocket=(), buttons=(101.0, 86.0, 70.0, 55.0), main=st.main, light=st.light, deep=st.deep, line=st.line, inside=st.inside, wood=st.wood, shade=st.shade, ink=st.ink,
                         sleeve=((4, 7.6, 5.4, 6.4, 6.4), (10, 7.7, 5.4, 6.6, 6.5), (14, 7.9, 5.4, 7.0, 6.8), (18, 8.3, 5.4, 7.4, 7.2), (22, 8.8, 5.2, 7.9, 7.7), (26, 9.4, 4.8, 8.3, 8.2), (30, 9.8, 4.7, 8.5, 8.6), (33, 9.7, 4.7, 8.3, 8.4), (35.5, 9.0, 4.6, 7.7, 7.9)),
                         wrist=(5.4, 4.3, 5.3, 5.3), tone=.75, melt=.25, knit=.6, heap=1.1, fade=(9, 12, 10, 12, 7, 7))
    return loom(st), own


# ---- 小饰品 --------------------------------------------------------------------------------------------
TASSEL = replace(CH.Style(), silver="#BBA5F2", silver_dark="#8670CB", under="#7563B2")      # 淡紫流苏
_CONE = lru_cache(1)(lambda: skirt.Cone(BODY, SKIRT))


def on_skirt(x, z, out):
    """裙子前面 (x, z) 处往外 out 厘米的点和朝外方向，世界坐标厘米。"""
    c = _CONE()
    t = np.linspace(-.25, .25, 401)
    p = c.at(t, z * .01, -out * .01) * 100
    i = int(np.argmin(np.abs(p[:, 0] - x)))
    n = p[i] - c.at(t[i:i + 1], z * .01, 0)[0] * 100
    return p[i], n / np.linalg.norm(n)


def flower(at, out, size, turn=0.):
    """花：charms_chatgpt 那一朵缩放后摆到世界坐标（厘米）。返回 (点, 面, uv, 法线)。"""
    o = np.array([out[0], -out[1], out[2]], float)
    v, f, uv, n = CH.rose(replace(CH.Style(), at=(0, 0, 0), face=tuple(o)))
    m = lambda q: np.stack([q[:, 0], -q[:, 1], q[:, 2]], -1)
    return m(v) * size + at, mesh.flip(f), uv, m(n)


class Bag:
    """攒小件：每件一套权重；最后并成一个部件。"""

    def __init__(self):
        self.v, self.f, self.u, self.n, self.w, self.k = [], [], [], [], [], 0

    def add(self, item, w, n=None):
        v, f, uv = item[:3]
        self.v.append(np.asarray(v, float)), self.u.append(uv), self.n.append(item[3] if len(item) > 3 else None)
        self.f += [[i + self.k for i in q] for q in f]
        self.w.append({b: np.broadcast_to(x, len(v)).astype(float) for b, x in w.items()} if isinstance(w, dict) else w(np.asarray(v, float)))
        self.k += len(v)

    def part(self, name, mat, ink=.0007, springs=()):
        import parts as PT
        v = np.concatenate(self.v) * .01
        n = PT.normals(v, self.f)
        i = 0
        for q, x in zip(self.v, self.n):
            if x is not None:
                n[i:i + len(q)] = x
            i += len(q)
        names = list(dict.fromkeys(b for w in self.w for b in w))
        bones = {b: np.concatenate([w.get(b, np.zeros(len(q))) for w, q in zip(self.w, self.v)]) for b in names}
        out = []
        for s in springs:
            k = len(s["points"]) - 1
            out.append(dict(s, w={i: bones.pop(f"{s['name']}_{i}", np.zeros(len(v))) for i in range(k)}))
        if not bones:
            bones = {"Hips": np.zeros(len(v))}
        return Part(name, v, self.f, mat, np.concatenate(self.u), ink, "#575070", bones=bones, normals=n, springs=out)


def hang(bag, name, parent, points, items, rigid=None, limit=42):
    """挂着的一串：points 上中下三个点两节链；最上头一点点跟 rigid（不给就全归第一节）。返回链子。"""
    a, m, _ = [np.asarray(p, float) for p in points]

    def w(v):
        k1 = np.clip((m[2] + .5 - v[:, 2]) / 1.0, 0, 1)
        k0 = np.clip((a[2] + .1 - v[:, 2]) / .8, 0, 1) if rigid else np.ones(len(v))
        out = {f"{name}_0": k0 * (1 - k1), f"{name}_1": k0 * k1}
        return {**out, **({rigid: 1 - k0} if rigid else {})}
    for it in items:
        bag.add(it, w)
    return dict(name=name, parent=parent, points=[tuple(float(x) * .01 for x in p) for p in points], feel=dict(kind="ribbon", stiff=.34, drag=.30, gravity=.55, radius=.012, limit=limit))


def tassel(c, size=1., out=(0, -1, 0), long=7.2):
    """流苏：扎紧的头、往下散开的穗。c 是顶上，厘米。返回 (件, 全长)。"""
    s = size
    rows = [(0, .18), (.10, .50), (.75, .78), (1.25, .62), (1.45, .70), (2.6, .96), (long - .5, 1.40), (long, 1.32), (long, .08)]
    return CH.turned(c, (0, 0, -1.), [(h * s, r * s) for h, r in rows], 12, CH.TASSEL, out), long * s


def knob(c, r, out=(0, -1, 0), box=CH.SILVER):
    return CH.turned(c, (0, 0, -1.), [(0, r * .3), (r * .5, r * .87), (r * 1.5, r * .87), (r * 2, r * .3)], 8, box, out)


def swag(a, b, sag, n):
    """两点之间垂下来的链子，贴着裙子前面。"""
    x = np.linspace(a[0], b[0], 200)
    t = (x - a[0]) / (b[0] - a[0])
    z = a[2] + (b[2] - a[2]) * t - sag * 4 * t * (1 - t)
    P = np.array([on_skirt(p, q, .55)[0] for p, q in zip(x, z)])
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
    at = lambda u: np.stack([np.interp(u * s[-1], s, P[:, k]) for k in range(3)], -1)
    u = (np.arange(n) + .5) / n
    c, d = at(u), at(np.clip(u + .01, 0, 1)) - at(np.clip(u - .01, 0, 1))
    half = s[-1] / n * .66
    return [CH.link(c[i], d[i], (0, -1, .1) if i % 2 else np.cross(d[i], (0, -1, 0)), half, half * .52, .11, seg=8, m=3) for i in range(n)]


def waist(st):
    """腰上：左右各一朵小花夹，中间一条垂链；她右边挂银流苏和紫晶，左边挂大绳结花再垂银流苏；流苏和耳边那只同色，淡紫的只在开衫角上。"""
    silver, sp = Bag(), []
    lo = {"Hips": 1.}
    R, nr = on_skirt(-5.4, 110.4, .55)
    L, nl = on_skirt(5.4, 110.4, .55)
    silver.add(flower(R, nr, .62), lo), silver.add(flower(L, nl, .46), lo)
    for it in swag(R + [1.4, 0, -.9], L + [-1.2, 0, -.9], 2.1, 13):
        silver.add(it, lo)
    for it in swag(R + [-1.3, 0, -.2], on_skirt(-8.8, 109.6, .5)[0], .5, 4) + swag(L + [1.2, 0, -.2], on_skirt(8.8, 109.6, .5)[0], .5, 4):
        silver.add(it, lo)
    down = np.array([0, 0, -1.])

    def line(x, z0, z1, thick):
        """从 z0 直着垂到 z1 的一条线，整条都在裙面外头；thick 高度以下是流苏，要多让出它的半径。"""
        y0 = on_skirt(x, z0, .75)[0][1]
        z = np.linspace(z0 - 3, z1, 40)
        need = [on_skirt(x, q, .6 if q > thick else 2.35)[0][1] for q in z]
        k = min((q - y0) / (z0 - h) for q, h in zip(need, z))
        return lambda q: np.array([x, y0 + k * (z0 - q), q])
    p = line(-5.9, 108.4, 94.8, 101.0)                                          # 她右边：链、珠、银流苏、紫晶
    it = [CH.link(p(z), p(z - 1) - p(z), (0, -1, 0) if i % 2 else (1, 0, 0), .62, .36, .11, seg=8, m=3) for i, z in enumerate(np.arange(107.8, 103.6, -.92))]
    it += [knob(p(103.4), .42), knob(p(102.5), .30)]
    t, l = tassel(p(102.0), .92, long=7.0)
    pr = p(108.2), p(102.4), p(92.2)
    b = (p(102.0) + p(93.5)) / 2                                             # 坠子跟着流苏正中往前一点，不碰裙面
    it += [t, CH.link([b[0], b[1], 95.2], down, (0, -1, 0), .40, .26, .08, seg=8, m=3), CH.gem([b[0], b[1], 94.8], down, 2.6, .62, (0, -1, 0))]
    sp.append(hang(silver, "waist_tassel_r", "Hips", pr, it, "Hips"))
    q = line(6.3, 108.4, 89.6, 96.0)                                           # 她左边：短链、大花、珠、银流苏
    it = [CH.link(q(z), q(z - 1) - q(z), (0, -1, 0) if i % 2 else (1, 0, 0), .55, .32, .10, seg=8, m=3) for i, z in enumerate(np.arange(108.0, 106.2, -.82))]
    c = q(103.2)
    it.append(flower(c, on_skirt(6.3, 103.2, 1.)[1], .86))
    it += [CH.link(q(z), down, (0, -1, 0) if i % 2 else (1, 0, 0), .50, .30, .10, seg=8, m=3) for i, z in enumerate((100.0, 99.2))]
    it += [knob(q(98.7), .44), knob(q(97.8), .30), tassel(q(97.2), .92, long=7.4)[0]]
    pl = (q(108.4), q(99.6), q(90.4))
    sp.append(hang(silver, "waist_tassel_l", "Hips", pl, it, "Hips"))
    return [silver.part("casual_waist", "charm_cg", springs=sp)]


def brooch():
    """领口的银饰：一朵小花，上下几颗珠，底下一颗小坠。"""
    bag, w = Bag(), {"Spine2": 1.}
    c = np.array([0, BROOCH[0], BROOCH[1]])
    n = np.array([0, -1., .30]) / np.hypot(1, .3)
    bag.add(flower(c, n, .40), w)
    for x, z in ((-1.0, 1.0), (1.0, 1.0), (-.62, -1.35), (.62, -1.35)):
        bag.add(knob(c + [x, .15 + .1 * (z > 0), z + .25], .24), w)
    bag.add(CH.gem(c + [0, -.10, -1.35], (0, 0, -1.), 1.7, .42, (0, -1, 0)), w)
    return bag.part("casual_brooch", "charm_cg", .0006)


BROOCH = (-7.6, 133.6)                    # y、z，厘米


def shoe_flowers():
    """鞋头的绳结花。"""
    F = FW.pieces(SHOES)[0]
    y = -11.6
    h = np.linspace(2, 9, 200)
    P = F.at(np.full(200, .5), h)
    c = P[int(np.argmin(np.abs(P[:, 1] - y)))]
    v = np.array([0, -.62, .78])
    bag = Bag()
    for s in (1, -1):
        at = np.array([(c[0] * SHOES.wide + 8.5) * s, c[1], c[2] + .02])
        w = {k: float(x[0]) for k, x in FW.weights(c[None], SHOES).items()}
        bag.add(flower(at, v, .46), {("Left" if s > 0 else "Right") + k: x for k, x in w.items()})
    # 脚踝外侧的小流苏
    for s in (1, -1):
        a = F.at(np.array([.20]), 14.6, .55)[0]
        at = np.array([(a[0] * SHOES.wide + 8.5) * s, a[1], a[2]])
        leg = {("Left" if s > 0 else "Right") + "Leg": 1.}
        bag.add(knob(at, .30), leg), bag.add(tassel(at + [0, 0, -.5], .42, long=8.6)[0], leg)
    return bag.part("casual_shoe_flower", "charm_cg", .0006)


def frill():
    """前襟两边的细荷叶边：贴着衬衫的面，外沿一起一伏。布色取裙子贴图里的本色块。"""
    from scipy.interpolate import LinearNDInterpolator
    p = next(q for q in blouse.build(BODY, TOP) if q.name == "blouse")
    v = p.v * 100
    v = v[(np.abs(v[:, 0]) < 7) & (v[:, 1] < 1) & (v[:, 2] > 110) & (v[:, 2] < 137)]
    q = np.round(v[:, [0, 2]], 2)
    i = np.lexsort((v[:, 1], q[:, 1], q[:, 0]))
    i = i[np.r_[True, np.any(np.diff(q[i], axis=0) != 0, axis=1)]]             # 同一处叠着几层布时取最外一层
    face = LinearNDInterpolator(q[i], v[i, 1])
    z = np.linspace(114.2, 131.8, 85)
    k = np.sin(np.linspace(0, 85 / 7 * 2 * np.pi, 85)) * np.interp(z, (114, 115.5, 130, 132), (.3, 1, 1, .2))
    wide = np.interp(z, (114, 116, 130, 132), (.5, 1, 1, .5))
    V, Fc, Nn = [], [], []
    for s in (1, -1):
        rows = [(1.30, .06 + 0 * k), (1.62, .34 + .05 * k), (1.62 + .62 * wide, .36 + .10 * k), (1.62 + 1.02 * wide + .16 * k, .30 + .12 * k)]
        G = [np.stack([np.broadcast_to(x, z.shape) * s, face(np.broadcast_to(x, z.shape) * s, z) - o, z], -1) for x, o in rows]
        G += [g + [0, .07, 0] for g in G[:0:-1]]                               # 背面一层，薄片两面都看得见
        G = np.array(G)
        m, n = G.shape[:2]
        f = [[a * n + b, a * n + b + 1, (a + 1) * n + b + 1, (a + 1) * n + b] for a in range(m - 1) for b in range(n - 1)]
        if np.cross(G[0, 1] - G[0, 0], G[1, 0] - G[0, 0])[1] > 0:
            f = [c[::-1] for c in f]
        Fc += [[c + sum(len(x) for x in V) for c in a] for a in f]
        V.append(G.reshape(-1, 3))
        side = np.array([0, .1, .3, 1.6, .3, .1, 0])[:, None] * s                                   # 外沿的法线朝外撇，描边才连成一条线
        face_ = np.array([-1, -1, -1, -1, .6, 1, 1.])[:, None]
        Nn.append(np.stack(np.broadcast_arrays(side - .25 * s * np.gradient(k), face_, 0. * k), -1).reshape(-1, 3))
    V, Nn = np.concatenate(V), np.concatenate(Nn)
    h = np.linspace(100, 137, 800)
    low = V.copy()
    low[:, 2] = np.interp(V[:, 2], blouse.raised(h, TOP.lift), h)               # 衬衫腰线抬高过，权重照原来的高度分
    return Part("casual_frill", V * .01, Fc, "skirts", skirts.Sheet(SKIRT).chip(skirts.CHIP["main"], len(V)), .0006, SKIRT.ink, bones=skirts.torso_w(low * .01), normals=Nn / np.linalg.norm(Nn, axis=1, keepdims=True))


def neckband():
    """小立领：一圈立在翻领里面，前面正中开个小缺口。权重从素体搬，跟着脖子动。"""
    th = np.linspace(-np.pi, np.pi, 73)
    a = np.abs(th)
    c = np.cos(th)                                                            # 1 正前，-1 正后
    low = 136.2 - 1.4 * c
    top = 139.75 - .55 * c - 1.3 * np.clip(1 - a / .17, 0, 1) ** .7
    G = [BODY.neck_at(th, (low + (top - low) * k) * .01, o * .01) * 100 for k, o in ((0, .34), (.5, .46), (.85, .56), (.98, .70), (1.0, .64), (.96, .54), (.6, .30), (.2, .20))]
    G = np.array(G)
    G[:, -1] = G[:, 0]
    m, n = G.shape[:2]
    f = [[i * n + j, i * n + j + 1, (i + 1) * n + j + 1, (i + 1) * n + j] for i in range(m - 1) for j in range(n - 1)]
    q = G.reshape(-1, 3)[f[36]]
    if np.cross(q[1] - q[0], q[3] - q[0])[1] > 0:                             # 这一格在正前面，要朝前
        f = [k[::-1] for k in f]
    return Part("casual_neckband", G.reshape(-1, 3) * .01, f, "skirts", skirts.Sheet(SKIRT).chip(skirts.CHIP["main"], m * n), .0009, SKIRT.ink)


def slender(p):
    """鞋头收尖、跟往下收细：footwear 的鞋头宽、跟上下一样粗，看着像乐福鞋。脚跟着鞋头一起收，不会顶出来。"""
    v = p.v.copy() * 100
    s = np.sign(v[:, 0])
    if p.name == "casual_shoe_flower":
        return replace(p, v=np.column_stack([v[:, 0], v[:, 1] - .3 * (v[:, 1] < -5), v[:, 2]]) * .01)
    q = np.clip((-7.5 - v[:, 1]) / 9.5, 0, 1) * (v[:, 2] < 9)
    mid = 8.5 - .5 * q
    v[:, 0] = (mid + (np.abs(v[:, 0]) - mid) * (1 - (.46 if p.name != "leg_skin" else .60) * q ** 1.3)) * s
    v[:, 1] -= 1.5 * q ** 2 * (p.name != "leg_skin")
    # 后跟：鞋帮后半截收窄；跟加高，占掉鞋帮下面一截（鞋口、脚都不动），看着是细高跟的比例
    x, y, z = np.abs(v[:, 0]) - 8.5, v[:, 1], v[:, 2]
    back = np.clip((y + 3) / 6, 0, 1)
    back = back * back * (3 - 2 * back)
    x = x * (1 - .22 * back * np.clip((9.5 - z) / 2, 0, 1)) * (1 - .07 * np.clip((-1 - y) / 4, 0, 1) * (z < 9))
    rear = (y > .9) & (p.name != "leg_skin")                                                             # 跟这一块，前脸的 y 是 2.4、往前斜
    k = np.clip((2.6 - z) / 2.6, 0, 1) * rear
    up = HEEL * np.clip((y + 7) / 8, 0, 1) ** 1.4
    base = np.interp(y, *zip(*SHOES.low))                                     # 底面原来多高
    lift = np.where(rear & (z < base), z * (base + up) / np.maximum(base, .1), np.where(z < 8, base + up + (z - base) * (8 - base - up) / (8 - base), z))
    v[:, 0] = (8.5 + x * (1 - .60 * k ** .7)) * s
    v[:, 1] = np.where(rear, 5.6 + (y - 5.6) * (1 - .60 * k ** .7), y)
    v[:, 2] = np.where(z < 8, lift, z)
    return replace(p, v=v * .01)


HEEL = 1.9                                # 跟比 footwear 的加高多少，厘米


def corner(st, u, down=0.):
    """开衫下摆 u 处的底边，站姿、左半边、厘米。"""
    m, own = coat(st)
    z = st.hem - own.hem
    c = m.section(z)
    L = m.arc(c)
    p = np.array([np.interp(u * L[-1], L, c[:, k]) for k in range(3)])
    return p + [0, 0, float(m.droop(np.array([u]), z)[0]) - down]


def coat_tassels(st):
    """开衫四个角的流苏。链子接在裙子离得最近的那条链的末节上，下摆怎么飘它跟到哪儿。"""
    cone, bag, metal, sp, sm = _CONE(), Bag(), Bag(), [], []
    top = np.array([cone.at(np.array([j / 12]), .60)[0] for j in range(12)]) * 100
    for s, side in ((1, "l"), (-1, "r")):
        for name, u, big in (("front", FRONT, 1.), ("back", SIDE_BACK, .95)):
            p = corner(st, u) * [s, 1, 1] + np.array([-1.4 * s * (u == FRONT), 0, .4])
            j = int(np.argmin(np.linalg.norm(top[:, :2] - p[:2], axis=1)))
            out = np.array([p[0], p[1] - 3.5, 0]) / np.hypot(p[0], p[1] - 3.5)
            a = p
            t, l = tassel(a + [0, 0, -2.4], big, out, long=7.6)
            chain = f"coat_tassel_{name}_{side}"
            pts = (a + [0, 0, .6], a + [0, 0, -2.4], a + [0, 0, -2.4 - l])
            k = hang(bag, chain, f"skirt{j:02d}_2", pts, [t], limit=120)         # 坐下时衣角会放平，流苏还得垂得下来
            sp.append(k)
            it = [CH.link(a + [0, 0, -.35], (0, 0, 1.), out, .62, .40, .13, seg=8, m=3), knob(a + [0, 0, -.9], .46, out), knob(a + [0, 0, -1.75], .34, out)]
            sm.append(hang(metal, chain, f"skirt{j:02d}_2", pts, it, limit=120))
    return [bag.part("casual_tassel", "casual_tassel", .0008, sp), metal.part("casual_tassel_ring", "charm_cg", .0006, sm)]


# ---- 出口 ----------------------------------------------------------------------------------------------
def build(b=None, st=None):
    st = st or COAT
    if st.piece == "coat":
        m, own = coat(st)
        out = m.build(st=own)[0]
        n = len(own.buttons) * (4 * 14 + 1)                                   # 扣子排在最后。收身时布和扣子收得不一样多，先垫高一点，不然埋进门襟里
        N = np.zeros_like(out.v)
        for i in range(len(out.v) - n, len(out.v), n // len(own.buttons)):
            q = slice(i, i + n // len(own.buttons))
            N[q] = out.normals[q].mean(0) / np.linalg.norm(out.normals[q].mean(0))
        return [replace(out, v=out.v + N * .0040)]
    return [*waist(st), brooch(), shoe_flowers(), frill(), neckband(), *coat_tassels(st)]


def mats(texdir, st=None):
    st = st or COAT
    os.makedirs(texdir, exist_ok=True)
    if st.piece == "coat":
        m, own = coat(st)
        return m.mats(texdir, own)
    return {"casual_tassel": Mat("#FFFFFF", "#B7A6E2", CH.paint(TASSEL, texdir + "/casual_tassel.png"), kind="cloth")}


def outside(hair, coat, gap=1.0):
    """长发挪到开衫外面：开衫腰以下放得比校服裙宽，原来的头发往里收的那一截陷在布里，从背后看像被剪断了，梢子还从下摆底下、裙子旁边露出来。
    每个高度整层往外推，推到朝外的那层刚好离开布面，几层的次序和间距不变；朝里的那层留在布里面看不见。飘动链一起挪。"""
    from scipy.ndimage import gaussian_filter
    c, v = coat.v * 100, hair.v * 100
    c = c[c[:, 2] < 102]
    polar = lambda q: (np.degrees(np.arctan2(q[:, 0], q[:, 1] - 2)), np.hypot(q[:, 0], q[:, 1] - 2))      # 0 正后，左右各 180
    a, r = polar(c)
    Z, A = np.arange(34, 101, 2.), np.arange(-130, 131, 5.)
    R = np.array([[max(r[(np.abs(c[:, 2] - z) < 2.5) & (np.abs(a - t) < 5)], default=0.) for t in A] for z in Z])
    cloth = R > 0
    for i in range(len(Z) - 2, -1, -1):                                       # 下摆以下没有布，照上面的宽度往下续，梢子不会忽然收进去
        R[i] = np.where(cloth[i], R[i], R[i + 1])
    R = gaussian_filter(R, (1.5, 1.2), mode="nearest")

    def table(T, q, order=1):
        from scipy.ndimage import map_coordinates
        a = polar(q)[0]
        return map_coordinates(T, [(q[:, 2] - Z[0]) / 2, (a - A[0]) / 5], order=order, mode="nearest")
    tri = np.array([f[:3] for f in hair.f])
    mid = np.array([v[f].mean(0) for f in hair.f])
    n = np.cross(v[tri[:, 1]] - v[tri[:, 0]], v[tri[:, 2]] - v[tri[:, 0]])
    ma, mr = polar(mid)
    out = n[:, 0] * mid[:, 0] + n[:, 1] * (mid[:, 1] - 2) > 0
    low = []
    for part in (np.abs(ma) < 30, (np.abs(ma) > 35) & (np.abs(ma) < 110)):    # 背后正中那片和两侧的分开量
        q = [mr[part & out & (np.abs(mid[:, 2] - z) < 3)] for z in Z]
        q = [np.percentile(x, 8) if len(x) > 3 else np.nan for x in q]
        ok = ~np.isnan(q)
        low.append(np.interp(Z, Z[ok], np.array(q)[ok]))
    side = cardigan.step(np.abs(A), 25, 40)
    go = np.maximum(R + gap - (low[0][:, None] * (1 - side) + low[1][:, None] * side), 0)
    go = gaussian_filter(go, (1.5, 1.5), mode="nearest") * cardigan.step(Z, 100, 90)[:, None]

    def push(q):
        a, r = polar(q)
        k = 1 + table(go, q) * cardigan.step(np.abs(a), 128, 112) / np.maximum(r, 1)
        return np.stack([q[:, 0] * k, 2 + (q[:, 1] - 2) * k, q[:, 2]], -1)
    new = push(v)
    P = lambda pts: [tuple(float(x) for x in p) for p in push(np.asarray(pts, float) * 100) * .01]
    return replace(hair, v=new * .01, springs=[dict(s, points=P(s["points"])) for s in hair.springs])


def dressed():
    import closet
    import dragon                                                             # noqa: F401
    w = closet.outfit(cut_chatgpt={}, dragon=dict(build=dict(face=who_chatgpt.FACE)), charms_chatgpt={}, hands=who_chatgpt.HANDS, blouse=dict(st=TOP, build=dict(b=BODY), mats=dict(b=BODY)),
                      skirts=dict(st=SKIRT, build=dict(b=BODY), mats=dict(b=BODY)), footwear=dict(st=SHOES, build=dict(socks=LEGS), mats=dict(socks=LEGS)))
    for st in (COAT, TRIM):
        q = closet.outfit(casual_chatgpt=dict(st=st))
        w.parts += q.parts
        w.mats.update(q.mats)
    white = skirts.Sheet(SKIRT).chip(skirts.CHIP["main"], 1)
    w.parts = [replace(p, mat="skirts", uv=np.repeat(white, len(p.v), 0)) if p.name == "blouse_skin" else p for p in w.parts]      # 袖窿里那圈肩膀做成白里衬：开衫敞着，斜看进去不露皮肤
    w.parts = [slender(p) if p.name in ("footwear_ankle_strap", "leg_skin", "casual_shoe_flower") else p for p in w.parts if p.name != "blouse_sleeves"]              # 设定图无袖，外面有开衫
    shell = next(p for p in w.parts if p.name == "cardigan")
    w.parts = [outside(p, shell) if p.name == "chatgpt_hair_long" else p for p in w.parts]
    return w
