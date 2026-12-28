"""脸的全部部件：皮肤、口腔、眼白、虹膜、高光、睫毛、双眼皮、眉毛、唇线，外加表情和贴图。

build(st=) -> [Part]，mats(texdir) -> {键: Mat}；shapes() 给每个表情的顶点位移（拓扑不变，直接做形态键）。
Style.paint 给了 eyes.Paint，睫毛、眉毛、虹膜就用照原画画好的大图（见 eyes.py），不给就是这里用网格捏的。
"""
import math
import os
from dataclasses import dataclass, field, replace

import numpy as np
from PIL import Image, ImageDraw
from scipy.interpolate import PchipInterpolator

import eyes as EY
import head as H
import mesh

CHIN = 1.409                       # 下巴尖离地（米）


@dataclass
class Style:
    """一个角色的脸。颜色都是 sRGB 十六进制，长度厘米。"""
    face: H.Face = field(default_factory=H.Face)
    # 虹膜：从上到下的颜色（高度 1 = 上缘，-1 = 下缘），下缘亮弧
    iris: tuple = ((.95, "#1A1920"), (.42, "#25232B"), (.05, "#403D47"), (-.38, "#6C6772"), (-.80, "#A7A1AC"))
    iris_arc: str = "#D6D2DC"
    iris_rim: str = "#232028"
    pupil: str = "#0F0F16"
    iris_at: tuple = (3.62, 7.98)
    iris_r: tuple = (1.22, 1.38)
    sclera: str = "#F6F3F6"
    sclera_shade: str = "#B9B4CC"
    lash: str = "#17161D"
    lash_tip: str = "#6B3A38"                             # 睫毛两头的棕红
    lash_w: tuple = (.10, .17, .24, .30, .28, .18)         # 上睫毛从内到外的粗细
    wing: tuple = (.70, .16)                              # 眼尾的尖往外、往上挑到哪里
    wing_shut: tuple = (.56, .06)
    # 另外几根尖：(底边在睫毛上的起止（0 内眼角 1 眼尾 2 眼尾的尖）, 尖离底边外端多远（往外, 往上）, 闭眼时多远)；往下的长在下沿
    spikes: tuple = ((.70, 1.00, (.55, .20), (.38, .17)), (1.00, 1.35, (.12, -.15), (.10, -.26)), (.52, .69, (.36, .24), (.24, -.22)))
    lower: float = .048                                   # 下睫毛线的粗细，0 不画
    crease: float = .20                                   # 双眼皮离睫毛上缘的高度，0 不画
    crease_color: str = "#B27A6E"
    brow: tuple = ((1.56, 10.14), (2.36, 10.33), (3.46, 10.42), (4.66, 10.34), (5.80, 10.06))       # 内高外低一点，平时是有点困、不凶的样子
    brow_w: tuple = (.02, .22, .20, .12, .008)
    brow_color: str = "#33343D"
    skin: str = "#FDEDE3"
    skin_shade: str = "#EDC6BC"
    ink: str = "#8A5A56"
    line: str = "#8E4A48"                                 # 唇线
    blush: float = .15
    blush_at: tuple = (4.25, 5.70, 1.45, .80)             # 腮红的中心 (x, z) 和半宽、半高
    hatch: float = 0.0                                    # 腮红上的斜线，0 不画
    lip: str = "#E79C92"
    lid: float = .34                                      # 眼皮上的淡红
    paint: EY.Paint = None                                # 手绘的睫毛、眉毛、虹膜
    expr: dict = field(default_factory=dict)              # 这个人自己的表情，写法同 EXPR，盖过那里的同名项
    through: float = .60                                  # 眉毛、睫毛被头发挡住时还透出几成
    ear: dict = field(default_factory=dict)               # 耳朵哪里和母版不一样，ear.Ear 的几项
    edge: float = .5                                      # 脸的明暗交界：0.5 是正侧着光的地方，小一点脸上更亮


# 表情：名字 -> (Eye 的改动, Mouth 的改动, 眉毛 (内端 dz, 外端 dz, 内端 dx[, 中段 dz, 眉头翘多少]))，眉毛的五个数见 eyes.lift
EXPR = {
    "Blink": (dict(close=1.0), {}, (-.06, -.04, 0)),
    "BlinkSmile": (dict(close=1.0, smile=1.0), {}, (.10, .06, 0)),
    "Wide": (dict(wide=1.0), {}, (.30, .26, 0)),
    "Sleepy": (dict(close=.44), {}, (.06, -.06, 0)),
    "Angry": (dict(tilt=.46, squint=.14), {}, (0, 0, 0)),
    "Sad": (dict(tilt=-.46, squint=.08), {}, (0, 0, 0)),
    "A": ({}, dict(open_up=.12, open_down=.88, half=.98), (0, 0, 0)),
    "I": ({}, dict(open_up=.08, open_down=.30, half=1.16), (0, 0, 0)),
    "U": ({}, dict(open_up=.13, open_down=.28, half=.62, round=.8, push=.24), (0, 0, 0)),
    "E": ({}, dict(open_up=.10, open_down=.52, half=1.08), (0, 0, 0)),
    "O": ({}, dict(open_up=.22, open_down=.68, half=.78, round=.8, push=.16), (0, 0, 0)),
    "Smile": ({}, dict(curve=.27, half=1.02), (.06, .02, 0)),
    "Frown": ({}, dict(curve=-.23, half=.80), (0, 0, 0)),
    "Grin": ({}, dict(curve=.32, open_up=.03, open_down=.66, half=1.22), (.08, .04, 0)),
    "Surprised": ({}, dict(open_up=.24, open_down=.56, half=.64, round=1.0, push=.06), (0, 0, 0)),
    "Pout": ({}, dict(curve=-.16, half=.58, push=.22, puff=.36), (0, 0, 0)),
    "Ajar": ({}, dict(curve=-.20, open_up=.13, open_down=.35, half=.73), (0, 0, 0)),          # 担心、为难时微微张着的嘴
    "BrowUp": ({}, {}, (.46, .38, 0)),
    "BrowSad": ({}, {}, (.95, -.45, -.10)),
    "BrowAngry": ({}, {}, (-.60, .24, -.20)),
}


def expression(st, *names):
    """几个表情叠在一起 -> (Face, 眉毛)。张嘴自动带下巴。"""
    e, m, b = {}, {}, np.zeros(5)
    for n in names:
        a = st.expr.get(n) or EXPR[n]
        e.update(a[0]), m.update(a[1])
        b[:len(a[2])] += a[2]
    f = replace(st.face, eye=replace(st.face.eye, **e), mouth=replace(st.face.mouth, **m))
    return replace(f, jaw_drop=.42 * f.mouth.open_down), tuple(b)


# ---- 几何 --------------------------------------------------------------------------------------------
def skin_at(S, f, x, z, lift=0.0):
    x, z = np.atleast_1d(np.asarray(x, float)), np.atleast_1d(np.asarray(z, float))
    return H.pose(f, H.on_face(S, f, x, z, np.broadcast_to(lift, x.shape)))


def depth(S, f, x, z):
    """脸面在真实 (x,z) 处的 d。起伏是沿法线推的，会带着 x 走一点，这里反推回去。"""
    x, z = np.atleast_1d(np.asarray(x, float)), np.atleast_1d(np.asarray(z, float))
    a, b = x.copy(), z.copy()
    for _ in range(4):
        p = skin_at(S, f, a, b)
        a, b = np.clip(a + x - p[:, 0], .02, None), b + z - p[:, 2]
    return p[:, 1]


def eyeball(S, f):
    """眼球面 (x,z) -> d：拿睁眼时眼睑一圈的深度拟合一张缓弧面再往里退；闭眼时再退一截，任何表情都不会从眼皮外面露出来。"""
    e = replace(f.eye, close=0.0, wide=0.0, tilt=0.0, squint=0.0)
    x, up, lo, _ = H.lid_curves(e, 16)
    q = np.concatenate([skin_at(S, f, x, up), skin_at(S, f, x, lo)])
    A = lambda x, z: np.stack([np.ones_like(x), x - 3.7, z - 7.6, (x - 3.7) ** 2], -1)
    c = np.linalg.lstsq(A(q[:, 0], q[:, 2]), q[:, 1], rcond=None)[0]
    back = (A(q[:, 0], q[:, 2]) @ c - q[:, 1]).max() + .07

    def d(x, z, lift=0.0):
        x, z = np.asarray(x, float), np.asarray(z, float)
        gap = .12 + .09 * H._step(4.7, 5.6, x)                                 # 眼尾处脸转过去了，多退一点才藏得住
        return np.minimum(A(x, z) @ c - back, depth(S, f, x.ravel(), z.ravel()).reshape(x.shape) - gap) - .28 * f.eye.close + lift
    return d


def _disc(plane, c, r, lift, rings, seg):
    a = 2 * np.pi * np.arange(seg) / seg
    q = np.concatenate([[0.0], np.repeat(np.arange(1, rings + 1) / rings, seg)])
    a = np.concatenate([[0.0], np.tile(a, rings)])
    x, z = c[0] + r[0] * q * np.cos(a), c[1] + r[1] * q * np.sin(a)
    uv = np.stack([.5 + .5 * q * np.cos(a), .5 + .5 * q * np.sin(a)], -1)
    F = [[0, 1 + (k + 1) % seg, 1 + k] for k in range(seg)]
    for i in range(1, rings):
        A, B = 1 + (i - 1) * seg, 1 + i * seg
        F += [[A + (k + 1) % seg, B + (k + 1) % seg, B + k, A + k] for k in range(seg)]
    return np.stack([x, plane(x, z, lift), z], -1), mesh.flip(F), uv


def _strip(cols, closed=False):
    """几列点（每列 (n,3)）之间铺四边面。"""
    n = len(cols[0])
    F = [[a * n + k, a * n + k + 1, (a + 1) * n + k + 1, (a + 1) * n + k] for a in range(len(cols) - 1) for k in range(n - 1)]
    return np.concatenate(cols), F


def _fin(c, tip, n=6):
    """一根弯尖：底边两端 c[0]（靠内）、c[1]（靠外），先顺着底边走再翘出去。返回 (下边, 上边, 尖)，下边总在下面。"""
    a, b = c
    t = (b - a) / np.linalg.norm(b - a)
    p = b + tip
    q = np.linspace(0, 1, n)[:-1, None]
    edge = lambda o, k: (1 - q) ** 2 * o + 2 * q * (1 - q) * (o + t * np.linalg.norm(p - o) * k) + q * q * p
    A, B = edge(a, .58), edge(b, .42)
    return (B, A, p) if tip[1] > 0 else (A, B, p)


def _lash2d(st, e, shut):
    """上睫毛的平面形状：下沿、上沿各 K 个点（最后几个是眼尾挑出去的尖，收成一点），和几根弯尖。"""
    N, M = 20, 6
    x, up, lo, t = H.lid_curves(replace(e, close=1.0 if shut else 0.0), N - 1)
    L = np.stack([x, up], -1)
    T = np.gradient(L, axis=0)
    T /= np.linalg.norm(T, axis=1, keepdims=True)
    nor = np.stack([-T[:, 1], T[:, 0]], -1)
    w = PchipInterpolator(np.linspace(0, 1, len(st.lash_w)), st.lash_w)(t)[:, None]
    off = -(.10 + .52 * H._step(0, .22, t)[:, None]) * w if shut else 0 * w
    end = L[-1]
    tip = end + np.array(st.wing_shut if shut else st.wing)
    w[0] = .015
    hi, lw = L + nor * (w + off), L + nor * (off - .03 * H._step(-.1, .3, t)[:, None])
    tuck = np.zeros((N, 2))                                                      # 内眼角往外多探一点收成尖，盖住眼角
    tuck[0], tuck[1] = ((-.15, .02), (-.05, .01)) if shut else ((-.13, -.12), (-.05, -.04))
    hi, lw = hi + tuck, lw + tuck
    # 上沿从 t=.70 起离开眼睑，直接顺到尖上；下沿走到眼尾再出去
    j = int(np.searchsorted(t, .70))
    k1 = tip + (hi[j] - tip) * .46 + np.array([.03, .10])
    top = np.concatenate([hi[:j], mesh.catmull([hi[j - 2], hi[j - 1], hi[j], k1, tip], 60)])
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(top[j:], axis=0), axis=1))])
    a = int(np.argmin(np.linalg.norm(top[j:] - hi[j], axis=1)))
    q = np.linspace(s[a], s[-1], N - j + M)
    hi = np.concatenate([hi[:j], np.stack([np.interp(q, s, top[j:, i]) for i in range(2)], -1)])
    k2 = end + (tip - end) * .5 + np.array([0, -.04])
    r = np.linspace(0, 1, M + 1)[1:, None]
    lw = np.concatenate([lw, (1 - r) ** 2 * lw[-1] + 2 * r * (1 - r) * k2 + r * r * tip])
    B = []
    g = np.concatenate([t, 1 + r[:, 0]])                                         # 每个点的位置参数
    for t0, t1, o, c in st.spikes:
        d = np.array(c if shut else o)
        edge, k = (hi, -.30) if d[1] > 0 else (lw, .30)                         # 底边埋进带子里一点
        at = lambda v, z: np.array([np.interp(v, g, z[:, i]) for i in range(2)])
        B.append(_fin([at(v, edge) + (at(v, lw if edge is hi else hi) - at(v, edge)) * abs(k) for v in (t0, t1)], d))
    return lw, hi, B


def _sheet(cols, tip):
    """几列点之间铺四边面，末端收到一个点上。"""
    n, m = len(cols[0]), len(cols)
    P, F = _strip(cols)
    return np.concatenate([P, tip.reshape(1, -1)]), F + [[a * n + n - 1, m * n, (a + 1) * n + n - 1] for a in range(m - 1)]


def _lash(S, f, st):
    """上睫毛：贴着眼睑、往前探出来的厚带，眼尾挑成尖，再搭几根弯尖。闭眼时带子翻到眼睑线下面。"""
    if st.paint:
        return EY.upper(S, f, st, skin_at)
    e, c = f.eye, f.eye.close
    a, b = _lash2d(st, e, False), _lash2d(st, e, True)
    mix = lambda p, q, c=c: p + (q - p) * c
    lw, hi = mix(a[0], b[0]), mix(a[1], b[1])
    K = len(lw)
    u = np.linspace(0, 1, K)
    out = PchipInterpolator([0, .25, .6, .8, 1], [.04, .13, .18, .10, .02])(u)
    xo = e.outer[0]
    s = skin_at(S, f, [xo - .05, xo + .05], [e.outer[1]] * 2)
    slope = (s[1, 1] - s[0, 1]) / (s[1, 0] - s[0, 0])         # 眼尾以外顺着眼角那一点的斜度走，贴着太阳穴

    def put(q, lift):
        q = np.atleast_2d(q)
        p = skin_at(S, f, np.clip(np.minimum(q[:, 0], xo), .2, None), q[:, 1], lift)
        ex = np.maximum(q[:, 0] - xo, 0)
        p[:, 0] += ex
        p[:, 1] += slope * ex
        return p
    md = lw + (hi - lw) * .45
    k = slice(0, K - 1)
    thin = H._step(-.02, .16, u)                                # 内眼角那头前后也收薄，侧面看才是尖的
    cols = [put(lw + (hi - lw) * .05, .01 - .11 * thin), put(lw, .01 + (out - .01) * thin), put(md, .012 + (out * .85 + .008) * thin), put(hi, .01 + .01 * thin + .06 * u ** 4)]
    P, F = _sheet([q[k] for q in cols], (cols[1][-1] + cols[2][-1]) / 2)
    parts, uvs = [(P, F)], [np.concatenate([np.stack([u[k], np.full(K - 1, v)], -1) for v in (0, .1, .5, 1)] + [[[1, .5]]])]
    c2 = H._step(.5, 1.0, c)                                    # 半闭时尖还朝上
    for (l0, h0, p0), (l1, h1, p1), sp in zip(a[2], b[2], st.spikes):
        n = len(l0)
        q = np.linspace(0, 1, n + 1)
        base = np.interp(min((sp[0] + sp[1]) / 2 * .76, 1), u, out)
        lift = base * .55 + .03 + .10 * q
        dz = lw_shift(a, b, c, c2, sp)
        parts.append(_sheet([put(mix(l0, l1, c2) + dz, lift[:n]), put(mix(h0, h1, c2) + dz, lift[:n])], put(mix(p0, p1, c2) + dz, lift[n:])))
        g = np.clip(.62 + .38 * q, 0, 1) if sp[0] > .7 else .42 + .22 * q
        uvs.append(np.concatenate([np.stack([g[:n], np.full(n, .5)], -1)] * 2 + [[[g[n], .5]]]))
    return (*mesh.join(parts), np.concatenate(uvs))


def lw_shift(a, b, c, c2, sp):
    """弯尖按 c2 变形、带子按 c 变形，差的那一段补给弯尖，底边才不离开带子。"""
    n = len(a[0])
    v = (sp[0] + sp[1]) / 2
    i = int(round(v * (n - 7) if v <= 1 else n - 7 + (v - 1) * 6))
    m = lambda s: (s[0][i] + s[1][i]) / 2
    return (m(b) - m(a)) * (c - c2)


def _lower(S, f, st):
    """下睫毛：外侧六成一条细线，加四根短毛。闭眼时躲到上睫毛后面。"""
    if st.paint:
        return EY.lower(S, f, st, skin_at)
    x, _, lo, t = H.lid_curves(f.eye, 25)
    q = np.linspace(.36, .92, 14)
    X, Z = np.interp(q, t, x), np.interp(q, t, lo) - .012 - .10 * f.eye.close
    s = (q - q[0]) / (q[-1] - q[0])
    w = st.lower * PchipInterpolator([0, .3, .75, 1], [.15, .75, 1.1, .8])(s)
    P = [H.ribbon(S, f, np.stack([X, Z], -1), w, lift=.006, up=-1, bulge=.006)]
    at = lambda v: np.array([np.interp(v, t, x), np.interp(v, t, lo) + .005 - .10 * f.eye.close])
    for t0, wd, tip in ((.55, .030, (.03, -.19)), (.67, .034, (.09, -.25)), (.78, .036, (.15, -.26)), (.88, .036, (.21, -.21))):
        l, h, p = _fin([at(t0 - wd / 2), at(t0 + wd / 2)], np.array(tip), 4)
        g = lambda v, k: skin_at(S, f, np.atleast_2d(v)[:, 0], np.atleast_2d(v)[:, 1], k)
        P.append(_sheet([g(l, .045), g(h, .045)], g(p, .06)))
    return (*mesh.join(P), None)


def _lips(S, f, st):
    """唇线：上下各一条。闭着时两条叠成一条中间细、两边深的线。"""
    m = f.mouth
    x, up, lo = H.mouth_curves(m, 12)
    o = min((m.open_up + m.open_down) / .12, 1.0)
    mid = (up + lo) / 2
    u = x / max(x[0], 1e-6)
    shut = .020 + .034 * np.exp(-((u - .62) / .30) ** 2) - .012 * u ** 6
    out = []
    for z, w, k in ((mid + (up - mid) * o, .050 * (1 - .55 * u ** 4), 1), (mid + (lo - mid) * o - .005 * (1 - o), .032 * (1 - .4 * u ** 4), -1)):
        w = shut + (w - shut) * o
        q = np.stack([x * (1 - .012 * o), z - k * .014 * o], -1)[::-1]            # 张嘴时线往里压一点，盖住唇边
        P, F = H.ribbon(S, f, q, w[::-1], lift=.012 + .003 * k, both=True, bulge=.012)
        out.append((H.pose(f, P), F))
    P, F = mesh.join(out)
    return P, F, (EY.uv("lip", .5 * (1 - np.clip(P[:, 0] / max(x[0], 1e-6), 0, 1)), .5) if st.paint else None)


def _glow(S, f):
    """鼻尖和下唇上两小点高光（右半）。"""
    P, F, U = [], [], []
    for z, rx, rz in ((5.44, .085, .19), (f.mouth.z - f.mouth.open_down - .21, .20, .045)):
        a, k = np.linspace(-np.pi / 2, np.pi / 2, 9), sum(len(q) for q in P)
        x, y = np.append(0, np.cos(a)), np.append(0, np.sin(a))
        P.append(skin_at(S, f, x * rx, z + y * rz, .02))
        F += [[k, k + i + 1, k + i] for i in range(1, 9)]
        c = (EY.ROWS["glow"][0][1] - EY.ROWS["glow"][0][0]) / 2 / EY.SIZE
        U.append(np.stack([c + x * c, 1 - EY.ROWS["glow"][0][0] / EY.SIZE - c + y * c], -1))
    return np.concatenate(P), F, np.concatenate(U)


def _teeth(S, f):
    """上排牙：跟着上唇的一条弧，只露一窄条；嘴张得小就缩回去。"""
    m = f.mouth
    x, up, lo = H.mouth_curves(m, 8)
    gap = m.open_up + m.open_down
    show = .26 * np.clip((gap - .10) / .35, 0, 1) * (1 - H._step(.2, .7, m.round)) - .16 * H._step(.2, .7, m.round)
    X, u = x * .97, x / max(x[0], 1e-6)                          # 做到嘴角，越靠嘴角越贴嘴唇
    lip = skin_at(S, f, x, up)
    d = lip[:, 1] - .20 + .15 * u ** 2 - .9 * (1 - H._step(.03, .22, gap))   # 闭嘴时往里收
    z = [up + .24 * (1 - .85 * u ** 4), np.maximum(up - show, lo + .015), np.maximum(up - show, lo + .015)]
    P = np.concatenate([np.stack([X, d - b, k], -1) for k, b in zip(z, (0, 0, .15))])
    n = len(x)
    return P, [[(r + 1) * n + k, (r + 1) * n + k + 1, r * n + k + 1, r * n + k] for r in range(2) for k in range(n - 1)], None


def _tongue(S, f):
    m = f.mouth
    x, up, lo = H.mouth_curves(m, 8)
    gap = m.open_up + m.open_down
    p = skin_at(S, f, [0.0], [m.z - m.open_down])[0]
    rx, rz = .74 * m.half * (1 - .30 * m.round), max(.56 * (gap + .4 * f.jaw_drop), .02)
    a, q = np.linspace(0, np.pi / 2, 7), np.linspace(0, 1, 5)
    P = np.array([[rx * math.sin(t) * math.cos(.5 * np.pi * v) ** .6, p[1] - .42 - .75 * v - .25 * (1 - math.cos(t)), p[2] - .06 + rz * math.sin(.5 * np.pi * min(v * 1.25, 1)) * (.55 + .45 * math.cos(t))]
                  for v in q for t in a])
    n = len(a)
    return P, [[r * n + k, r * n + k + 1, (r + 1) * n + k + 1, (r + 1) * n + k] for r in range(len(q) - 1) for k in range(n - 1)], None


def compose(st: Style, face=None, brow=(0, 0, 0)):
    """按参数算出右半（x>=0）所有部件。返回 {名字: (P, F, uv 或 None)}，单位厘米 (x,d,z)。"""
    f = face or st.face
    h = H.build(f)
    S = h["surface"]
    out = {}
    p = h["p"]
    out["skin"] = (p, h["parts"]["skin"], None)
    out["mouth"] = (p, h["parts"]["mouth"], None)

    plane = eyeball(S, f)
    # 眼白：比眼眶大一圈，边缘藏在眼皮后面
    x, up, lo, _ = H.lid_curves(replace(f.eye, close=0.0, tilt=0.0, squint=0.0), 14)
    rim = np.concatenate([np.stack([x, up], -1)[:-1], np.stack([x, lo], -1)[::-1][:-1]])
    c0 = np.array([x.mean(), (up + lo).mean() / 2])
    v = rim - c0
    q = [(c0 + v * (1 + .13 / np.linalg.norm(v, axis=1, keepdims=True)), -.26)] + [(c0 + v * k, 0) for k in (1.0, .66, .28)]
    P, F = mesh.loft([np.stack([r[:, 0], plane(r[:, 0], r[:, 1], dz), r[:, 1]], -1) for r, dz in q], closed=True, caps=(False, True))
    out["sclera"] = (P, F, np.stack([(P[:, 0] - EYEBOX[0]) / (EYEBOX[1] - EYEBOX[0]), (P[:, 2] - EYEBOX[2]) / (EYEBOX[3] - EYEBOX[2])], -1))
    r = np.array(st.iris_r) * (1 - .10 * f.eye.wide)                              # 睁大时虹膜缩一点，才像吃惊
    out["iris"] = _disc(plane, st.iris_at, r, .02, 4, 28)
    out["shine"] = _disc(plane, st.iris_at, r, .035, 2, 16)
    out["teeth"], out["tongue"] = _teeth(S, f), _tongue(S, f)
    out["lash"] = _lash(S, f, st)
    if st.lower:
        out["lower"] = _lower(S, f, st)
    if st.paint:
        out["shut"], out["glow"] = EY.shut(S, f, st, skin_at), _glow(S, f)
    # 双眼皮线
    if st.crease:
        x, up, _, t = H.lid_curves(f.eye, 21)
        c = f.eye.close
        q = np.linspace(.05, .97, 18)
        w = PchipInterpolator(np.linspace(0, 1, len(st.lash_w)), st.lash_w)(q)
        s = (q - q[0]) / (q[-1] - q[0])
        zz = np.interp(q, t, up) + w * (1 - .5 * c) + st.crease * (.25 + .75 * np.sin(np.pi * np.clip(s * .94 + .06, 0, 1)) ** .7) * (1 + .5 * c)
        P, F = H.ribbon(S, f, np.stack([np.interp(q, t, x) + .03, zz], -1), (.070 if st.paint else .042) * np.sin(np.pi * np.clip(s, .02, .98)) ** .6, lift=.03, both=True)
        out["crease"] = (P, F, EY.uv("line", .5 + .5 * np.tile(s, 3), .5) if st.paint else None)
    # 眉
    if st.paint:
        out["brow"] = EY.brow(S, f, st, skin_at, brow)
    else:
        b = np.array(st.brow, float)
        k = np.linspace(0, 1, len(b))
        b[:, 1] += EY.lift(brow, k)
        b[:, 0] += brow[2] * (1 - k)
        L = mesh.catmull(b, 16)
        out["brow"] = (*H.ribbon(S, f, L, PchipInterpolator(k, st.brow_w)(np.linspace(0, 1, 16)), lift=.05, both=True), None)
    out["lipline"] = _lips(S, f, st)
    return out, h


PAINTED = {**dict.fromkeys(("lash", "shut", "brow"), "face_lash"), **dict.fromkeys(("lower", "crease", "lipline", "glow"), "face_line")}      # 手绘时这几件共用一张图集；face_lash 的会透过头发露出来
EYEBOX = (1.5, 6.1, 6.3, 9.1)          # 眼白贴图对应的范围：x0 x1 z0 z1


def half(st, h):
    """皮肤和口腔的贴图坐标（右半，u 0.5 是中线）。"""
    S, P2, p = h["surface"], h["th"], h["p"]
    uv = np.zeros((len(p), 2))
    n = len(P2)
    uv[:n] = head_uv(S, P2[:, 0], P2[:, 1])
    e, m = h["eye_loop"], h["mouth_loop"]
    uv[n:n + len(e)] = uv[e] + (uv[e].mean(0) - uv[e]) * .14            # 眼睑厚度：摊在眼眶空出来的地方
    i, k = n + len(e), len(m)
    uv[i:] = uv[m[0]]
    top = i + 2 * k + 1
    nc = len(p) - top - 2
    c = np.concatenate([[0], np.interp(np.arange(1, nc), np.arange(nc), np.arange(nc))]).astype(int)
    u0, v0 = head_uv(S, np.array([0.0]), np.array([17.0]))[0]
    ring = head_uv(S, h["cols"], np.full(nc, 17.0))
    uv[top:top + nc] = np.stack([.5 + (ring[:, 0] - .5) * .55, np.full(nc, v0 + .020)], -1)
    uv[-2] = (.5, v0 + .036)
    uv[-1] = (.5, head_uv(S, np.array([0.0]), np.array([-3.0]))[0, 1] - .014)
    # 口腔：v 1 在唇边，0 在喉咙
    mu = np.zeros((len(p), 2))
    mu[m] = np.stack([np.linspace(0, 1, k), np.ones(k)], -1)
    for a in range(2):
        mu[i + a * k:i + (a + 1) * k] = np.stack([np.linspace(0, 1, k), np.full(k, (.5, .12)[a])], -1)
    mu[i + 2 * k] = (.5, .03)
    return uv, mu


ISLAND = {}


def _layout(S):
    """头皮展开成一整片：横向是绕头的弧长（耳后压缩），纵向跟着圈号；眼睛鼻子嘴一带接近正投影，不变形。"""
    key = S.s.c.tobytes()[:4096]
    if key in ISLAND:
        return ISLAND[key]
    th, r = np.linspace(0, 180, 181), np.linspace(S.lo, S.hi, 241)
    P = S.base(*np.meshgrid(th, r, indexing="ij"))
    g = 1 - .66 * H._step(92, 112, .5 * (th[1:] + th[:-1]))
    U = np.concatenate([np.zeros((1, len(r))), np.cumsum(np.linalg.norm(np.diff(P[..., :2], axis=0), axis=-1) * g[:, None], 0)])
    d = np.linalg.norm(np.diff(P, axis=1), axis=-1)
    m = .5 * (r[1:] + r[:-1])
    dv = (.75 * d[0] + .25 * d[70]) * (1 - .62 * H._step(12.0, 13.5, m)) * (1 - .62 * H._step(0, -.8, m))     # 头顶和下颌底面看不见，压短
    V = np.concatenate([[0], np.cumsum(dv)])
    k = .5 / (U.max() + .25)
    ISLAND[key] = (th, r, U * k, 1 - (V[-1] - V) * 2 * k - .044, k)               # 贴图宽是高的两倍，下面两个空角给耳朵
    return ISLAND[key]


def density(st):
    """脸皮贴图里每厘米多少 u。"""
    return _layout(H.Surface(st.face.rings))[4]


def head_uv(S, th, r):
    from scipy.interpolate import RegularGridInterpolator
    T, R, U, V, _ = _layout(S)
    u = RegularGridInterpolator((T, R), U)(np.stack([np.clip(np.abs(th), 0, 180), np.clip(r, R[0], R[-1])], -1))
    return np.stack([.5 + u, np.interp(r, R, V)], -1)


def build(b=None, st=None, face=None, brow=(0, 0, 0), ears=True):
    """头的全部部件（含两只耳朵）。给 face / brow 就是某个表情，贴图坐标和明暗法线仍用不带表情的脸。"""
    import parts as PT
    st = st or Style()
    raw, h = compose(st, face, brow)
    h0 = h if face is None else H.build(st.face)
    uv, mu = half(st, h0)
    nor = H.shading(h0)
    out = []
    for k, (p, F, t) in raw.items():
        n = None
        if k in ("skin", "mouth"):
            t = uv if k == "skin" else mu
            v, fc, _ = H.mirror(p, F)
            on = np.abs(p[:, 0]) < 1e-5
            back = np.where(on & (t[:, 0] > .501))[0]        # 脑后正中是贴图的接缝，左半边另用一份点
            twin = dict(zip(back.tolist(), range(len(v), len(v) + len(back))))
            fc = [[twin.get(i, i) for i in g] if max(g) >= len(p) else g for g in fc]
            v = np.concatenate([v, v[back]])
            m = np.concatenate([np.where(~on)[0], back])
            t = np.concatenate([t, np.stack([1 - t[m, 0], t[m, 1]], -1)])
            n = np.concatenate([nor, nor[m] * [-1, 1, 1]])
            v, fc, used = mesh.prune(v, fc)
            t, n = t[used], (n[used] if k == "skin" else None)
        else:
            q, g = mesh.mirror_x(p, F)
            v, fc = mesh.join([(p, F), (q, g)])
            if t is not None:                               # 虹膜和高光两边朝同一个方向，不镜像，不然像玻璃珠
                t = np.concatenate([t, np.stack([1 - t[:, 0], t[:, 1]], -1) if k in ("iris", "shine") else t])
        if t is None:                                       # 纯色的小件：正面投影凑一份贴图坐标，导出时格式才一致
            t = np.stack([.5 + v[:, 0] / 16, .05 + v[:, 2] / 16], -1)
        q = PT.Part("face_" + k, H.world(v, CHIN), fc, PAINTED.get(k, "face_" + k) if st.paint else "face_" + k, t, .0007 if k == "skin" else 0, st.ink,
                    bones={"Head": np.ones(len(v))})
        if n is not None:
            q.normals = np.stack([n[:, 0], -n[:, 1], n[:, 2]], -1)
        out.append(q)
    if ears:
        import ear
        out += ear.build(st=st)
    return out


def shapes(st=None, names=None):
    """{表情: {部件名: (n,3) 位移，米}}，只列会动的部件。"""
    st = st or Style()
    base = {p.name: p.v for p in build(st=st, ears=False)}
    out = {}
    for n in names or EXPR:
        f, b = expression(st, n)
        d = {p.name: p.v - base[p.name] for p in build(st=st, face=f, brow=b, ears=False)}
        out[n] = {k: v for k, v in d.items() if np.abs(v).max() > 1e-6}
    return out


# ---- 贴图 --------------------------------------------------------------------------------------------
def _rgb(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], float) / 255


_smooth = H._step


def _save(a, path, mode="RGB"):
    Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype("uint8"), mode).save(path)
    return path


def _over(col, c, a):
    return col + (_rgb(c) - col) * np.clip(a, 0, 1)[..., None]


def paint_iris(st, path, n=1024, seed=5):
    """虹膜：上深下亮，下缘一弯亮边，两层放射纹，竖瞳孔，上半截压着眼皮的影子。"""
    y, x = np.mgrid[0:n, 0:n]
    u, v = (x + .5) / n * 2 - 1, 1 - (y + .5) / n * 2
    r = np.hypot(u, v)
    a = np.arctan2(v, u)
    hs = np.array([k for k, _ in st.iris])[::-1]
    cs = np.array([_rgb(c) for _, c in st.iris])[::-1]
    col = np.stack([PchipInterpolator(hs, cs[:, j], extrapolate=False)(np.clip(v + .06 * u, hs[0], hs[-1])) for j in range(3)], -1)
    # 冷暖两块淡淡的反光，灰眼才不死
    col = _over(col, "#9AA3C2", .12 * np.exp(-(((u + .42) / .40) ** 2 + ((v + .30) / .42) ** 2)))
    col = _over(col, "#C3B4C0", .24 * np.exp(-(((u - .46) / .34) ** 2 + ((v + .42) / .40) ** 2)))
    # 放射纹：外圈长纹，瞳孔外一圈短瓣
    g = np.random.default_rng(seed)
    A = np.linspace(-np.pi, np.pi, 4096, endpoint=False)

    def rays(k, w, lo, hi):
        s = np.zeros_like(A)
        for c in np.linspace(-np.pi, np.pi, k, endpoint=False) + g.uniform(-.5, .5, k) * 2 * np.pi / k:
            s += g.uniform(lo, hi) * np.exp(-(np.angle(np.exp(1j * (A - c))) / (w * g.uniform(.6, 1.4))) ** 2)
        return np.interp(a.ravel(), A, s).reshape(a.shape)
    below = _smooth(.55, -.35, v)
    col = np.clip(col * (1 + (rays(54, .022, -.9, 1.0) * _smooth(.42, .58, r) * _smooth(.93, .74, r) * (.05 + .13 * below))[..., None]), 0, 1)
    pet = np.clip(rays(30, .045, .2, 1.0), 0, 1) * np.exp(-((r - .585) / .055) ** 2)
    col = _over(col, st.iris_arc, pet * (.05 + .30 * below))
    # 下缘亮弧
    low = _smooth(-.08, -.66, v)
    arc = _smooth(.52, .74, r) * _smooth(.905, .85, r) * low
    col = _over(col, st.iris_arc, arc * .80)
    col = _over(col, st.iris_arc, .42 * np.exp(-((u / .50) ** 2 + ((v + .56) / .22) ** 2)))
    # 瞳孔和外面一圈光晕
    pr = np.hypot(u / .250, (v - .03) / .340)
    col = _over(col, st.iris_arc, .20 * np.exp(-((pr - 1.42) / .16) ** 2) * (.3 + .7 * below))
    col = _over(col, st.pupil, _smooth(1.10, .93, pr))
    col = _over(col, st.iris[2][1], .55 * np.exp(-((u / .15) ** 2 + ((v + .16) / .12) ** 2)) * (pr < 1))
    # 外圈深边：上重下轻
    rim = _smooth(.86, .955, r)
    col = _over(col, st.iris_rim, rim * (.96 - .22 * low) * (1 - .62 * _smooth(-.25, -.75, v)))
    col = _over(col, st.iris_rim, _smooth(.62, .92, r) * .42 * (1 - .75 * low))
    # 眼皮的影子：边是一条弧
    col = _over(col, st.iris[0][1], .62 * _smooth(.13, .23, v + .16 * u * u))
    al = _smooth(1.0, .985, r)
    return _save(np.dstack([col, al]), path, "RGBA")


def paint_shine(path, n=512):
    """高光：左上一块竖椭圆，右下一点。"""
    y, x = np.mgrid[0:n, 0:n]
    u, v = (x + .5) / n * 2 - 1, 1 - (y + .5) / n * 2

    def el(cx, cy, rx, ry, ang):
        c, s = math.cos(math.radians(ang)), math.sin(math.radians(ang))
        a, b = (u - cx) * c + (v - cy) * s, -(u - cx) * s + (v - cy) * c
        q = np.hypot(a / rx, b / ry)
        return _smooth(1 + 2.0 / n / min(rx, ry), 1 - 2.0 / n / min(rx, ry), q)
    a = np.maximum(el(-.34, -.02, .085, .115, 0), el(.38, -.46, .05, .058, 0) * .85)
    return _save(np.dstack([np.ones((n, n, 3)), a]), path, "RGBA")


def paint_sclera(st, path, n=512):
    """眼白：上缘压一道眼皮的影子（硬边），两头收暗，内眼角带一点肉色。"""
    y, x = np.mgrid[0:n, 0:n]
    X = EYEBOX[0] + (x + .5) / n * (EYEBOX[1] - EYEBOX[0])
    Z = EYEBOX[3] - (y + .5) / n * (EYEBOX[3] - EYEBOX[2])
    lx, up, lo, _ = H.lid_curves(st.face.eye, 40)
    top, low = np.interp(X, lx, up), np.interp(X, lx, lo)
    col = np.ones((n, n, 3)) * _rgb(st.sclera)
    t = (X - lx[0]) / (lx[-1] - lx[0])
    col = _over(col, st.sclera_shade, .28 * (_smooth(.20, .0, t) + _smooth(.80, 1.0, t)))
    col = _over(col, st.sclera_shade, .80 * _smooth(.40, .34, top - Z))
    col = _over(col, "#8F8AA8", .35 * _smooth(.22, .05, top - Z))
    col = _over(col, "#E9B7B2", .55 * np.exp(-(((X - lx[0] - .06) / .16) ** 2 + ((Z - st.face.eye.inner[1] + .02) / .20) ** 2)))
    return _save(col, path)


def paint_lash(st, path, n=256):
    """睫毛：中段近黑，两头透出棕红。"""
    u = np.broadcast_to((np.arange(n) + .5) / n, (n // 4, n))
    v = 1 - (np.arange(n // 4)[:, None] + .5) / (n // 4)
    col = np.ones((n // 4, n, 3)) * _rgb(st.lash)
    col = _over(col, st.lash_tip, .85 * _smooth(.20, .0, u) + .75 * _smooth(.80, 1.0, u))
    col = _over(col, st.lash_tip, .22 * _smooth(.5, 1.0, v) * np.ones_like(u))
    return _save(col, path)


def paint_mouth(path, n=64):
    v = 1 - (np.arange(n)[:, None] + .5) / n
    col = np.ones((n, n, 3)) * _rgb("#9A3E46")
    col = _over(col, "#6E2731", _smooth(.62, .15, v) * np.ones((n, n)))
    return _save(_over(col, "#C06A68", _smooth(.80, 1.0, v) * np.ones((n, n))), path)


def paint_skin(st, path, n=2048):
    """脸皮贴图（宽 n、高 n/2），乘在肤色上。先把每个像素换算回脸上的位置，再按厘米画。"""
    S = H.Surface(st.face.rings)
    T, R, U, V, k = _layout(S)
    m = n // 2
    y = 1 - (np.arange(m) + .5) / m
    x = np.abs((np.arange(n) + .5) / n - .5)
    r = np.interp(y, V, R)
    j = np.interp(r, R, np.arange(len(R)))
    a = np.clip(j.astype(int), 0, len(R) - 2)
    w = (j - a)[:, None]
    Ur = U[:, a].T * (1 - w) + U[:, a + 1].T * w
    th = np.stack([np.interp(x, Ur[i], T) for i in range(m)])
    P = S.base(th, r[:, None]).astype(np.float32)
    X, D, Z = P[..., 0] * np.sign((np.arange(n) + .5) / n - .5), P[..., 1], P[..., 2]
    ax = np.abs(X)
    front = (_smooth(1.2, 3.6, D) * (th < 89)).astype(np.float32)
    col = np.ones((m, n, 3), np.float32)

    def tint(mask, c):
        nonlocal col
        col = col * (1 + (_rgb(c) - 1).astype(np.float32) * np.clip(mask, 0, 1).astype(np.float32)[..., None])
    B = H.bump
    # 腮红
    bx, bz, bw, bh = st.blush_at
    tint(front * st.blush * np.exp(-((ax - bx) / bw) ** 2 - ((Z - bz) / bh) ** 2), "#FFAA9C")
    thin = .020 if st.paint else .03
    for i in range(3):
        d = (ax - bx + .50 - i * .42) - (Z - bz + .05) * .45
        tint(front * st.hatch * np.exp(-(d / thin) ** 2) * _smooth(.34, .22, np.abs(Z - bz + .05)), "#F08C80")
    if st.paint:                                                                  # 眉头底下、鼻梁根旁边一抹淡红
        tint(front * st.paint.warm * np.exp(-((ax - 2.35) / .75) ** 2 - ((Z - 9.95) / .38) ** 2), "#F6B4A2")
    # 眼皮：睫毛到双眼皮之间，眼尾最重
    e = st.face.eye
    lx, up, lo, lt = H.lid_curves(e, 40)
    t = (ax - lx[0]) / (lx[-1] - lx[0])
    top, low = np.interp(ax, lx, up), np.interp(ax, lx, lo)
    over = Z - top
    side = _smooth(-.10, .12, t) * _smooth(1.18, .92, t)
    rise = PchipInterpolator(np.linspace(0, 1, len(st.lash_w)), st.lash_w)(np.clip(t, 0, 1)) if st.paint else .17
    fold = rise + st.crease * (.25 + .75 * np.sin(np.pi * np.clip(t * .94 + .03, .001, 1)) ** .7)            # 双眼皮线离眼睑多高
    tint(front * st.lid * side * _smooth(-.2, .0, over) * (.64 * _smooth(fold + .20, fold - .12, over) * _smooth(1.02, .74, t) + .30 * _smooth(.80, .20, over)), "#DFABA5")
    tint(front * st.lid * .5 * np.exp(-((ax - e.outer[0] + .05) / .42) ** 2 - ((Z - e.outer[1] + .10) / .40) ** 2), "#E58F84")
    tint(front * st.lid * .45 * side * np.exp(-((Z - low + .12) / .16) ** 2), "#F0A89C")
    inside = front * (t > -.02) * (t < 1.02) * _smooth(.02, -.03, over) * _smooth(-.02, .03, Z - low)
    up_ = _smooth(.40, .70, (Z - low) / np.maximum(top - low, 1e-3))
    tint(inside * up_, "#CFAFA9"), tint(inside * (1 - up_), "#FBE7DF")         # 眼睑厚度那一圈：上面压暗，下面是一线浅粉
    # 鼻尖下一小撇、鼻头一点红
    tint(front * .55 * np.exp(-(X / .42) ** 2 - ((Z - 5.32) / .34) ** 2) * .30, "#F2A294")
    q = (Z - 4.96) / .17
    tint(front * (.42 if st.paint else .78) * np.exp(-np.abs((X - .03 * q) / (.050 * np.clip(1.2 - .55 * q, .3, 2))) ** 2.4) * np.exp(-np.abs(q) ** 3), "#B86A60")
    # 嘴：下唇一抹，唇下一道短影
    mz = st.face.mouth.z
    tint(front * .34 * np.exp(-np.abs(X / .50) ** 3) * np.exp(-((Z - (mz - .24)) / .12) ** 2), st.lip)
    tint(front * .30 * np.exp(-np.abs(X / .26) ** 3) * np.exp(-((Z - (mz - .56)) / .040) ** 2), "#D99A8C")
    # 脸边往下淡淡压暗
    tint(front * .16 * _smooth(2.6, .2, Z) * _smooth(.5, 2.6, ax), "#F2C2B4")
    import ear
    return _save(ear.paint(st, col, k), path)


def mats(texdir, st=None, size=2048):
    import parts as PT
    st = st or Style()
    os.makedirs(texdir, exist_ok=True)
    M, t = PT.Mat, texdir
    flat = lambda c, **k: M(c, kind="flat", **k)
    if st.paint:
        return {
            "face_skin": M(st.skin, st.skin_shade, paint_skin(st, t + "/face_skin.png", size), kind="skin", edge=st.edge),
            "face_mouth": flat("#FFFFFF", image=paint_mouth(t + "/face_mouth.png")),
            "face_teeth": flat("#F7F3F4"), "face_tongue": flat("#E08E89"),
            "face_sclera": flat("#FFFFFF", image=paint_sclera(st, t + "/face_sclera.png")),
            "face_iris": flat("#FFFFFF", image=EY.iris(st, t + "/face_iris.png"), alpha=True),
            "face_shine": flat("#FFFFFF", image=EY.shine(t + "/face_shine.png"), alpha=True),
            "face_line": flat("#FFFFFF", image=EY.atlas(st, t + "/face_lash.png"), alpha=True),
            "face_lash": flat("#FFFFFF", image=t + "/face_lash.png", alpha=True, through=st.through),
        }
    return {
        "face_skin": M(st.skin, st.skin_shade, paint_skin(st, t + "/face_skin.png", size), kind="skin", edge=st.edge),
        "face_mouth": flat("#FFFFFF", image=paint_mouth(t + "/face_mouth.png")),
        "face_teeth": flat("#F7F3F4"), "face_tongue": flat("#E08E89"),
        "face_sclera": flat("#FFFFFF", image=paint_sclera(st, t + "/face_sclera.png")),
        "face_iris": flat("#FFFFFF", image=paint_iris(st, t + "/face_iris.png"), alpha=True),
        "face_shine": flat("#FFFFFF", image=paint_shine(t + "/face_shine.png"), alpha=True),
        "face_lash": flat("#FFFFFF", image=paint_lash(st, t + "/face_lash.png"), through=st.through),
        "face_lower": flat(st.lash_tip), "face_crease": flat(st.crease_color), "face_brow": flat(st.brow_color, through=st.through), "face_lipline": flat(st.line),
    }
