"""DeepSeek 头上的小件：两只鳍耳（上面深靛蓝、下面白色波浪边）替代人耳，根部各系一只亮蓝蝴蝶结，垂一对白丝带。

    closet.outfit(charms_deepseek={})                                       # 不戴帽子
    closet.outfit(charms_deepseek=dict(st=charms_deepseek.HOODED))          # 帽檐外面，整套往外挪一点
build(b=None, st=None) -> [fin_ears, fin_frills, fin_bows, fin_ribbons]，一张贴图，材质键 charms_deepseek。
单位厘米，坐标 (x, d, z) 和 hair.py 一样；先做左边，右边镜像。鳍耳不占 Face 组（部件名不能以 ear 开头），也不跟表情动。
"""
import math
import os
from dataclasses import dataclass

import numpy as np
from scipy.interpolate import PchipInterpolator

import head as H
import mesh
from battle_deepseek_tool import slim
from parts import Mat, Part

CHIN = 1.409


@dataclass(frozen=True)
class Style:
    fin: str = "#2F3570"
    fin_dark: str = "#20244F"
    fin_light: str = "#5160B4"
    frill: str = "#F8F9FF"
    bow: str = "#3EAEF2"
    ribbon: str = "#FAFAFF"
    shade: str = "#B8BCE4"
    ink: str = "#1C2352"
    ink_w: float = .0009
    out: float = 0.0                     # 整套往外挪多少厘米：帽子、发箍厚的时候用
    up: float = 0.0
    knot: tuple = (11.3, -3.3, 12.3)     # 蝴蝶结的结在哪 (x, d, z)，丝带从这里垂下去
    knot_size: float = 1.0
    root: tuple = (9.3, -3.6)            # 鳍耳根的 (x, d)
    span: tuple = (10.6, -10.2)          # 整只耳朵伸出去多少
    tall: float = 1.0                    # 鳍耳高矮的倍数，尖的高度不变
    belly: float = .75                   # 中间往前外侧拱多少
    wide: float = 1.0                    # 丝带宽窄的倍数
    slim: float = .62                    # 交出去前减到几成
    scallop: float = 0.0                 # 深色下缘做成一片片扇贝形，往下鼓多少厘米；0 是直的
    has_bow: bool = True
    has_ribbon: bool = True
    size: int = 1024


# 照鲸鱼帽子的帽口：蝴蝶结压在帽檐上，耳朵根藏在结后头，从帽檐前面绕出来往后斜着伸
HOODED = Style(out=1.7, up=.6, knot=(11.5, -2.4, 10.8), knot_size=.95, root=(9.5, -1.9), span=(10.7, -11.0), tall=1.1, belly=1.1, wide=1.3, slim=1.0, scallop=.62)

# 鳍耳沿长度 s（0 根部 1 尖）的三条边高：深色上缘、深色下缘、白边下缘。照正面图量的，侧面图同一组数也对得上
EDGE = np.array([[0, 12.0, 7.5, 5.7], [.12, 11.35, 7.3, 4.75], [.28, 10.25, 6.95, 4.05], [.45, 8.95, 6.45, 3.75], [.62, 7.55, 5.85, 3.8], [.80, 6.1, 5.2, 4.1], [.93, 5.1, 4.72, 4.35], [1, 4.6, 4.5, 4.44]])
FEEL_EAR = dict(kind="tail", stiff=.80, drag=.50, gravity=.04, radius=.008, limit=22)
FEEL_RIBBON = dict(kind="ribbon", stiff=.50, drag=.40, gravity=.30, radius=.006, limit=40)
# 图集四格：u0 v0 宽 高
CELL = {"fin": (0, .5, .5, .5), "frill": (.5, .5, .5, .5), "bow": (0, 0, .5, .5), "ribbon": (.5, 0, .5, .5)}


def _uv(cell, s, t):
    x, y, w, h = CELL[cell]
    return np.stack([x + (.03 + .94 * np.clip(s, 0, 1)) * w, y + (.03 + .94 * np.clip(t, 0, 1)) * h], -1)


def leaf(mid, across, out, half, thick, s, cell, m=6, shape=.6, caps=True):
    """一片有厚度的叶子：沿 s 走，每一段是一圈前后两面共用边的点。mid、across、out 是每段的中心、宽的方向、朝外的方向。"""
    t = np.linspace(-1, 1, m + 1)
    h = np.maximum(1 - t ** 2, 0) ** shape
    t2, side = np.concatenate([t, t[-2:0:-1]]), np.concatenate([h, -h[-2:0:-1]])
    P = mid[:, None] + across[:, None] * (t2[None, :, None] * half[:, None, None]) + out[:, None] * (side[None, :, None] * thick[:, None, None])
    V, F = mesh.loft(P, closed=True, caps=(caps, caps))
    uv = np.concatenate([_uv(cell, np.full(len(t2), a), (t2 + 1) / 2) for a in s] + ([_uv(cell, a, np.array(.5))[None] for a in (s[0], s[-1])] if caps else []))
    return [V, F, uv]


def outward(p):
    """闭合的小件统一成朝外（这里是 d 朝前的坐标，换到世界坐标会翻一次）。"""
    import hair
    if hair.volume(p[0], p[1]) > 0:
        p[1] = mesh.flip(p[1])
    return p


def fin(st):
    """左边一只鳍耳：深色厚叶子，底下夹着一片波浪边。返回 (深色, 白边, 链上三个点)。"""
    e = [PchipInterpolator(EDGE[:, 0], EDGE[-1, j] + (EDGE[:, j] - EDGE[-1, j]) * st.tall) for j in (1, 2, 3)]
    n0 = np.array([.70, .71, 0.0])                                                # 耳朵平面的法线，朝前外侧
    base = np.array([st.out, 0, st.up])

    def at(s, z, bend=0.0):
        s = np.asarray(s, float)
        q = np.stack([st.root[0] + st.span[0] * s, st.root[1] + st.span[1] * s, np.broadcast_to(z, s.shape)], -1) + base
        belly = st.belly * np.sin(np.pi * np.clip(s, 0, 1) ** .8)                      # 中间往前拱一点，尖往后收
        return q + n0 * (belly + bend)[..., None]
    s = np.linspace(0, 1, 41 if st.scallop else 17)
    top, low = e[0](s), e[1](s)
    a, b = at(s, top, -.18 * (1 - s)), at(s, low, .30 * (1 - s))
    d = (a - b) / 2
    half = np.linalg.norm(d, axis=1)
    dark = leaf((a + b) / 2, d / half[:, None], np.tile(n0, (len(s), 1)), half, .52 * np.sqrt(np.sin(np.pi * np.clip(s * .86 + .14, 0, 1))) * (1 - .55 * s) + .03, s, "fin", 7, .55)
    if st.scallop:                                                                # 只挪下缘那两排点，往前搭在白边上
        t = np.linspace(-1, 1, 8)
        w = np.clip((-np.concatenate([t, t[-2:0:-1]]) - .3) / .7, 0, 1) * np.minimum(1, (1 - s) * 5)[:, None]
        lobe = np.abs(np.sin(np.pi * 5 * s ** .85)) ** .6
        dark[0][:w.size] += ((-d / half[:, None])[:, None] * ((.28 + st.scallop * lobe)[:, None] * w)[..., None] + n0 * (.36 * w)[..., None]).reshape(-1, 3)
    # 波浪边：下沿按扇贝起伏，同时前后打褶
    s2 = np.linspace(.015, .955, 49)
    k = s2 * 6.0 % 1.0
    lobe = np.abs(np.sin(np.pi * k)) ** .55
    fade = np.clip((1 - s2) * 3.2, 0, 1)
    up = e[1](s2) + .42 * np.minimum(1, (1 - s2) * 4)
    dn = e[2](s2) + (.52 * (1 - lobe)) * fade * np.clip(s2 * 14, .4, 1)
    dn = np.minimum(dn, up - .07)
    ruff = .26 * np.sin(2 * np.pi * (s2 * 6.0 + .25)) * fade
    a, b = at(s2, up, .06 * np.ones_like(s2)), at(s2, dn, .22 + ruff)
    d = (a - b) / 2
    half = np.linalg.norm(d, axis=1)
    white = leaf((a + b) / 2, d / half[:, None], np.tile(n0, (len(s2), 1)), half, np.full(len(s2), .085) * (.4 + .6 * fade), s2, "frill", 3, .5)
    c = np.array([0.06, .36, .68, 1.0])
    return outward(dark), outward(white), at(c, (e[0](c) + e[2](c)) / 2)


def bow(st):
    """蝴蝶结：两只鼓起来的环、两根短尾、中间一个结。"""
    c = np.array(st.knot) + [st.out, 0, st.up]
    n = np.array([.72, .66, .20])
    n /= np.linalg.norm(n)
    e2 = np.array([0, 0, 1.0]) - n * n[2]
    e2 /= np.linalg.norm(e2)
    e1 = np.cross(e2, n)                                                          # 沿着蝴蝶结左右的方向
    e1 = e1 if e1[0] > 0 else -e1
    out = []
    for k in (1, -1):
        s = np.linspace(0, 1, 12)
        lean = k * e1 * math.cos(.26) + e2 * math.sin(.26)                        # 两只环往上挑
        x = .28 + 2.35 * s
        half = PchipInterpolator([0, .2, .55, .85, 1], [.38, .72, 1.28, 1.52, 1.36])(s)
        thick = PchipInterpolator([0, .25, .6, .9, 1], [.32, .56, .70, .50, .10])(s)
        mid = c + lean * x[:, None] + n * (.10 + .22 * np.sin(np.pi * s))[:, None]
        q = leaf(mid, np.tile(e2 * math.cos(.26) - k * e1 * math.sin(.26), (12, 1)), np.tile(n, (12, 1)), half, thick, s, "bow", 8, .5)
        # 上下两角比中间伸得远，环口才是方的；根部压两道褶
        m = 14 + 2
        t = np.tile(np.concatenate([np.linspace(-1, 1, 9), np.linspace(-1, 1, 9)[-2:0:-1]]), 12)
        ss = np.repeat(s, m)
        q[0][:len(t)] += lean * (.30 * (np.abs(t) ** 2 - .35) * ss ** 3)[:, None] - n * (.20 * np.exp(-((np.abs(t) - .32) / .16) ** 2) * (1 - ss) ** .8 * np.sin(np.pi * np.clip(ss * 1.4 + .12, 0, 1)) * np.sign(np.where(np.arange(len(t)) % m <= 8, 1, -1)))[:, None]
        out.append(outward(q))
        s = np.linspace(0, 1, 7)
        down = -e2 * math.cos(.62) + k * e1 * math.sin(.62)
        w = np.cross(n, down)
        q = leaf(c + down * (.15 + 2.1 * s)[:, None] + n * (-.12 + .10 * s)[:, None], np.tile(w, (7, 1)), np.tile(n, (7, 1)), .30 + .50 * s, .16 - .08 * s, .08 + .5 * s, "bow", 4, .5)
        q[0][6 * 8:7 * 8] += down * (.34 * np.tile(np.concatenate([np.linspace(-1, 1, 5), np.linspace(-1, 1, 5)[-2:0:-1]]), 1) * k)[:, None]      # 尾巴斜剪
        out.append(outward(q))
    a = np.linspace(-1, 1, 7)
    r = np.maximum(1 - np.abs(a) ** 3.2, .06) ** .5
    q = leaf(c + e2 * (.52 * a)[:, None] + n * .22, np.tile(e1, (7, 1)), np.tile(n, (7, 1)), .40 * r, .36 * r, .10 + .06 * (a + 1), "bow", 6, .45)
    out.append(outward(q))
    for q in out:
        q[0] = c + (q[0] - c) * st.knot_size
    return out, c, n, e1


def ribbons(st, c, n, e1):
    """白丝带：前短后长两条，从结底下垂到下巴，越往下越宽，尾端斜剪。"""
    out, ways = [], []
    for ln, dx, dd, w0, w1, ph in ((8.9, .10, 1.1, .45, 1.15, .0), (11.6, .25, -.9, .45, 1.05, 1.6)):
        s = np.linspace(0, 1, 15)
        P = c + np.stack([dx + .55 * s + .25 * np.sin(2.6 * s + ph) * s, dd * s ** .8 + .20 * np.sin(5 * s + ph) * s, -.2 - ln * s], -1) - n * (.30 * (1 - s))[:, None]
        turn = .30 * np.sin(4.2 * s + ph)                                         # 垂着微微拧
        o = np.stack([.86 * np.cos(turn) + .50 * np.sin(turn), .50 * np.cos(turn) - .86 * np.sin(turn), 0 * s], -1)
        w = np.cross(o, [0, 0, 1.0])
        q = leaf(P, w, o, (w0 + (w1 - w0) * s ** .7) * st.wide, np.full(15, .075), s, "ribbon", 3, .4)
        t = np.array([-1, -1 / 3, 1 / 3, 1, 1 / 3, -1 / 3])
        q[0][14 * 6:15 * 6, 2] += .62 * t
        q[0][13 * 6:14 * 6, 2] += .20 * t
        out.append(outward(q)), ways.append(P)
    m = (ways[0] + ways[1]) / 2
    return out, m[[0, 5, 10, 14]]


def _chain(name, P, v, feel):
    """顶点落在链的第几节上，按离链的投影算；根上那半节归头。"""
    seg = np.diff(P, axis=0)
    ln = np.linalg.norm(seg, axis=1)
    best, q = np.full(len(v), 1e9), np.zeros(len(v))
    for j in range(len(seg)):
        t = ((v - P[j]) @ seg[j]) / ln[j] ** 2
        tc = np.clip(t, 0 if j else -9, 1 if j < len(seg) - 1 else 9)
        d = np.linalg.norm(v - P[j] - seg[j] * np.clip(tc, 0, 1)[:, None], axis=1)
        k = d < best
        best[k], q[k] = d[k], j + tc[k]
    n = len(seg)
    w = np.array([np.clip(q - j + .5, 0, 1) for j in range(n)] + [np.zeros(len(v))])
    return dict(name=name, parent="Head", points=P, w={j: w[j] - w[j + 1] for j in range(n)}, feel=feel)


def build(b=None, st=None):
    st = st or Style()
    dark, white, ear = fin(st)
    knot, c, n, e1 = bow(st)
    tails, way = ribbons(st, c, n, e1)
    items = [("fin_ears", [dark], ("ear", ear, FEEL_EAR), 1), ("fin_frills", [white], ("ear", ear, FEEL_EAR), .8)]
    if st.has_bow:
        items.append(("fin_bows", knot, None, .8))
    if st.has_ribbon:
        items.append(("fin_ribbons", tails, ("ribbon", way, FEEL_RIBBON), .8))
    out = []
    for name, q, chain, ink in items:
        v, f = mesh.join([(a[0], a[1]) for a in q])
        uv = np.concatenate([a[2] for a in q])
        V, F, sp, N = [], [], [], len(v)
        for k, side in ((1, "l"), (-1, "r")):
            V.append(H.world(v * [k, 1, 1], CHIN))
            F += [[i + len(F and V[0]) * (k < 0) for i in g] for g in (f if k > 0 else mesh.flip(f))]
            if chain:
                x = _chain(f"{chain[0]}_{side}", chain[1] * [k, 1, 1], v * [k, 1, 1], chain[2])
                x["points"] = [tuple(map(float, p)) for p in H.world(x["points"], CHIN)]
                x["w"] = {j: np.concatenate([w, 0 * w] if k > 0 else [0 * w, w]) for j, w in x["w"].items()}
                sp.append(x)
        out.append(Part(name, np.concatenate(V), F, "charms_deepseek", np.concatenate([uv, uv]), st.ink_w * ink, st.ink, bones={"Head": np.ones(2 * N)}, springs=sp))
    return [slim(p, st.slim) for p in out]


# ---- 贴图 ---------------------------------------------------------------------------------------------
def paint(st, path):
    from PIL import Image
    n = st.size // 2 * 2                                                          # 每格先画两倍再缩小
    y, x = np.mgrid[0:n, 0:n]
    s, t = ((x + .5) / n - .03) / .94, ((1 - (y + .5) / n) - .03) / .94
    c = lambda h: np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)], float) / 255
    up = H._step

    def over(col, h, a):
        return col + (c(h) - col) * np.clip(a, 0, 1)[..., None]
    line = lambda d, w: np.clip((w - np.abs(d)) / .004 + .5, 0, 1)
    out = np.ones((n * 2, n * 2, 3))
    cell = {}
    # 鳍：上缘一道亮边，几条顺着往尖上收的软骨纹，根部和下缘沉下去
    col = np.ones((n, n, 3)) * c(st.fin)
    col = over(col, st.fin_light, .34 * up(.30, .95, t) * up(1.05, .55, s))
    col = over(col, st.fin_dark, .75 * up(.30, .02, t + .06 * np.sin(9 * s)))
    col = over(col, st.fin_dark, .70 * up(.20, .0, s + .10 * np.abs(t - .5)))
    for t0, d in ((.30, .10), (.52, .02), (.72, -.05)):
        w = .010 * np.clip(1.15 - s, .15, 1)
        e = t - (t0 + d * s + .035 * np.sin(3.2 * s))
        col = over(col, st.fin_dark, .62 * line(e, w) * up(.10, .25, s) * up(.96, .80, s))
        col = over(col, st.fin_light, .42 * line(e - .030, w * .7) * up(.14, .32, s) * up(.90, .70, s))
    col = over(col, "#7F90E0", .60 * line(t - .925, .012) * up(.06, .2, s) * up(.97, .85, s))
    cell["fin"] = col
    # 白边：贴着耳朵的一条落影（硬边），每个褶谷一道收尖的影子，下缘一条细线
    col = np.ones((n, n, 3)) * c(st.frill)
    ph = (s * .94 / .94) * 6.0
    k = np.abs(ph - np.round(ph))
    col = over(col, "#C3C8EA", .90 * up(.03, .0, .70 + .05 * np.cos(2 * np.pi * ph) - t))
    col = over(col, "#CDD1EE", .85 * up(.012, -.012, k - .15 * np.clip(t * 1.25, 0, 1) ** 1.3))
    col = over(col, "#9AA2D2", .55 * line(k, .028 * np.clip(t, 0, 1) + .006) * up(.0, .2, t))
    col = over(col, "#A9B0DA", .70 * line(t - .085, .012))
    cell["frill"] = col
    # 蝴蝶结：从结上放射出去的褶子，边上亮
    col = np.ones((n, n, 3)) * c(st.bow)
    v = (t - .5) * 2
    col = over(col, "#7FD3FF", .55 * up(.35, .9, s) * up(-.1, .7, v))
    col = over(col, "#1F7DCB", .80 * up(.02, -.02, np.abs(np.abs(v) / (.16 + .62 * s) - .62) - .26 * (1 - s) ** .7 * up(.80, .45, s)))
    col = over(col, "#1C70BC", .70 * up(.16, .03, s + .04 * np.abs(v)))
    col = over(col, "#1F7DCB", .55 * line(np.abs(v) - .86, .016) * up(.12, .3, s))
    col = over(col, "#C9F0FF", .75 * np.exp(-(((s - .66) / .10) ** 2 + ((v - .46) / .12) ** 2) ** 2))
    cell["bow"] = col
    # 丝带：两道竖褶，两边锁边线
    col = np.ones((n, n, 3)) * c(st.ribbon)
    col = over(col, "#C9CDEB", .85 * up(.012, -.012, np.abs(t - .34 - .10 * np.sin(2.4 * s)) - .10 * (1 - s) ** .8 * up(.92, .5, s)))
    col = over(col, "#D5D8F0", .80 * up(.012, -.012, np.abs(t - .74 + .06 * s) - .06 * np.sin(np.pi * np.clip(s * 1.1, 0, 1))))
    col = over(col, "#BFC4E6", .80 * up(.10, .0, s))
    col = over(col, "#AEB4DC", .55 * (line(t - .07, .010) + line(t - .93, .010)))
    cell["ribbon"] = col
    for k, (x0, y0, _, _) in CELL.items():
        a, b = int(x0 * 2 * n), int((.5 - y0) * 2 * n)
        out[b:b + n, a:a + n] = cell[k]
    Image.fromarray((np.clip(out, 0, 1) * 255 + .5).astype("uint8"), "RGB").resize((st.size, st.size), Image.LANCZOS).save(path)
    return path


def mats(texdir, st=None):
    st = st or Style()
    os.makedirs(texdir, exist_ok=True)
    return {"charms_deepseek": Mat("#FFFFFF", st.shade, paint(st, texdir + "/charms_deepseek.png"), kind="cloth")}
