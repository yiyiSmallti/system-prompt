"""胡子：八字胡、山羊胡、修短的络腮胡、短白胡。一簇簇实心发片贴着这张脸的皮肤长，表情动起来跟着皮肤走。

    st = beard.wear(faces.FACES["guard"], beard.WEAR["guard"])   # 之后凡是用脸的地方都传它：stage.show(..., style=st)、person.Look(..., style=st)

胡子要有形态键，只能算作脸的一件：部件叫 face_beard，材质键 beard。脸的部件由 stage.face_parts / face_mats 给出，公共模块里没有留口子，
所以这个文件一 import 就把那两个函数包一层：带 beard 的脸多给一件，别的脸原样。person.py 做表情时逐个调 face_parts，形态键就有了。
上唇的胡子只认嘴缝以上的皮肤、下巴的只认以下的，张嘴时才会各走各的。shapes() 单独给出每个表情的位移。
单位厘米，坐标 (x, d, z) 和 head.py 一样。
"""
import functools
import math
import os
from dataclasses import dataclass, field, replace

import numpy as np
from scipy.interpolate import PchipInterpolator
from scipy.spatial import cKDTree

import cuts_man as CM
import face as FC
import hair
import head as H
import mesh
import parts as PT
import stage
from hair import CHIN, Lock, rgb, smooth, unit


@dataclass(frozen=True)
class Style:
    # ---- 颜色，和 cuts_man.Style 同名同义 ----
    dark: str = "#24252F"
    mid: str = "#383A49"
    tip: str = "#4B4E61"
    gloss: str = "#7A7F98"
    line: str = "#1A1B23"
    warm: str = "#6A5862"
    shade: str = "#CFCEE2"
    ink: str = "#15141B"
    ink_w: float = .0007
    ring: tuple = (99., 1.)                 # 胡子没有天使环
    # ---- 嘴唇上面：每一束是 (离中线多远, 高度, 抬高) 的一串点，左右对称 ----
    lip: tuple = ()                         # ((宽, 厚, 几个尖, 点…), …)
    # ---- 嘴角往下、下唇底下、下巴尖 ----
    side: tuple = ()
    soul: tuple = ()                        # 正中的，不镜像
    # ---- 沿下颌一圈：从鬓角到下巴 ----
    jaw: tuple = ()                         # ((绕头角度, 上沿圈号), …)，不给就没有
    row: int = 0                            # 腮上另外铺几层发簇，0 只有贴着的一片
    long: float = .3                        # 下巴底下伸出去多长
    long_side: float = .1                   # 腮边伸出去多长
    fat: float = .22                        # 离皮肤多厚
    wide: float = 1.5
    edge: float = .35                       # 下巴和腮上的描边粗细
    seed: int = 1
    size: int = 512


@dataclass
class Bearded(FC.Style):
    """长胡子的脸。"""
    beard: Style = None


def wear(style, st):
    """给一张脸戴上胡子。faces.py 的脸自己有 beard 这一项（也可以直接用 faces.bearded(id)），母版的脸另加。"""
    if hasattr(style, "beard"):
        return replace(style, beard=st)
    kw = {k: getattr(style, k) for k in FC.Style.__dataclass_fields__}
    return Bearded(**kw, beard=st)


# ---- 皮肤 ---------------------------------------------------------------------------------------------
def _cm(v):
    v = np.asarray(v, float)
    return np.stack([v[:, 0] * 100, -v[:, 1] * 100, (v[:, 2] - CHIN) * 100], -1)


class Skin(hair.Field):
    """这张脸带五官起伏的皮肤（下巴底下也有），给发片贴着走。"""

    def __init__(self, part):
        v = _cm(part.v)
        n = PT.normals(part.v, part.f) * [1, -1, 1]
        s = np.asarray(part.normals) * [1, -1, 1]                                  # 脸的明暗法线：胡子跟着它亮，才不会在平涂的脸上单独吃光
        k = (v[:, 2] < 11) & (v[:, 1] > -3.5)
        self.ids = np.nonzero(k)[0]
        self.p, self.nrm, self.tone = v[k], n[k], s[k]
        self.t = cKDTree(self.p)

    def near(self, q, k=6):
        d, i = self.t.query(q, k=k)
        w = 1 / (d ** 2 + 1e-3)
        return i, w / w.sum(-1, keepdims=True)


class Trim:
    def __init__(self, st, f, skin):
        self.st, self.f, self.S, self.skin = st, f, H.Surface(f.rings), skin
        self.g, self.out = np.random.default_rng(st.seed), []

    def _down(self, p, off):
        """落到这张脸真正的皮肤上：faces.py 会另外鼓腮、坠肉，环表里没有。"""
        for _ in range(2):
            d, n = self.skin.sd(p[None])
            p = p - n[0] * np.clip(d[0], -.9, .9)
        return p + self.skin.sd(p[None])[1][0] * off

    def on(self, x, z, off):
        """正面投影 (x, z) 处的皮肤，抬高 off。"""
        w = abs(x)
        w += (self.f.mouth.half - 1.05) * float(smooth(w / 1.0))                    # 嘴宽的人胡子也跟着往外让
        p = FC.skin_at(self.S, self.f, w, z, 0.0)[0]
        return self._down(p, off) * [1 if x >= 0 else -1, 1, 1]

    def at(self, th, r, off):
        """绕头角度 th、圈号 r（0 是下颌线，往上数）处的皮肤，抬高 off。"""
        a = np.array([abs(th)], float)
        p, n = self.S.base(a, np.array([r])), self.S.normal(np.clip(a, .1, 179), np.array([r]))
        dn, dd = H.features(self.f, p)
        p = p + n * dn[:, None]
        p[:, 1] += dd
        p = self._down(H.pose(self.f, p)[0], off)
        return p * [1 if th >= 0 else -1, 1, 1]

    def L(self, name, path, width, tips=1, k=1, split=.55, **o):
        j = self.g.uniform(.9, 1.1, 3)
        t = {1: ((1, 1, 1, 0, 0),), 2: ((1.0, split * j[0], split + (1 - split) * .6, -.16, .05), (1.7, 1, 1, 0, 0)), 3: ((.9, split * .92 * j[0], split + (1 - split) * .5, -.18, .05), (1.6, 1, 1, 0, 0), (.9, split * 1.08 * j[1], split + (1 - split) * .7, .18, .05))}[tips]
        if k < 0:
            t = tuple((q[0], q[1], q[2], -q[3], q[4]) for q in t[::-1])
        o = {**dict(fan=0, thick=.10, ridge=.10, taper=.4, tail=1.25, prof=(.75, 1, 1), rows=(3, 3), cols=2, layer="mid"), **o}
        self.out.append(Lock(name, [np.asarray(q, float) for q in path], width, t, **o))

    def patch(self):
        """沿下颌贴着皮肤的一整片：上下沿埋进皮肤里，上沿剪成一排短尖。"""
        st, g = self.st, self.g
        k = np.array(st.jaw, float)
        th0 = k[:, 0] * np.where(k[:, 0] < 24, 1 + .45 * (self.f.mouth.half - 1.05), 1)
        top = PchipInterpolator(th0, k[:, 1])
        b = np.concatenate([np.arange(0, min(24, th0[-1]), 1.0), np.linspace(24, th0[-1], max(int((th0[-1] - 24) / 2.1), 2)) if th0[-1] > 25 else [th0[-1]]])      # 嘴边转折多，密一点
        n = len(b)
        jag = np.where(np.arange(n) % 2, .28, -.12) * g.uniform(.6, 1.3, n)
        jag[0] = 0
        r0 = top(b) + jag * np.interp(b, [0, 20, 40], [.4, .5, 1])
        r1 = np.interp(b, [0, 30, 70, 90], [-1.5, -1.2, -.7, -.3])
        q = np.array([0, .18, .42, .66, .86, 1])
        h = np.array([-.05, .55, 1, 1, .8, -.3]) * st.fat
        t = np.linspace(0, b[-1], 240)
        x = lambda r: np.abs(self.S.base(t, np.full(240, r))[:, 0])
        f = np.interp(b, t, x(2.0)) / x(2.0)[-1]                                    # 下巴底下的圈在正中挤成一团，按左右距离重新匀开

        def col(i, r):
            w = smooth((1.0 - r) / 1.5)
            c = x(r)
            return b[i] * (1 - w) + np.interp(f[i] * c[-1], c, t) * w
        G = np.array([[self.at(col(i, r), r, h[j]) for j, r in enumerate(r0[i] + (r1[i] - r0[i]) * q)] for i in range(n)])
        a = G[0, -1]
        for i in range(1, n):                                                      # 埋在下巴底下的那条边点太密，凑成一毫米多一个
            a = G[i, -1] = a if np.linalg.norm(G[i, -1] - a) < .135 else G[i, -1].copy()
        G = np.concatenate([G[:0:-1] * [-1, 1, 1], G])
        G[n - 1, :, 0] = 0
        m = len(G)
        V, F = mesh.loft(G, closed=False)
        uv = np.stack(np.meshgrid(np.linspace(0, 1, m), q, indexing="ij"), -1).reshape(-1, 2)
        i = F[len(F) // 2]
        if np.cross(V[i[1]] - V[i[0]], V[i[2]] - V[i[0]]) @ self.skin.sd(V[i[0]][None])[1][0] > 0:      # d 朝前，换到世界坐标会翻一次面
            F = mesh.flip(F)
        return dict(v=V, f=F, uv=uv, back=np.zeros(len(V)), u=uv[:, 1], frame=None, thin=np.full(len(V), st.edge), lock=Lock("jaw", [], 16, layer="patch"), grooves=[], up=False)

    def grow(self):
        st, g = self.st, self.g
        if st.row:                                                                # 先铺腮，再压下巴和嘴边的
            th = np.array(st.jaw, float)
            top = PchipInterpolator(th[:, 0], th[:, 1])
            for row in range(st.row):
                n = int(round(2 * th[-1, 0] / 13)) + row % 2
                for i, a in enumerate(np.linspace(-th[-1, 0], th[-1, 0], n)):
                    b, s = abs(a), 1 if a >= 0 else -1
                    g = np.random.default_rng(st.seed * 100 + row * 40 + min(i, n - 1 - i))          # 左右两边长短一样
                    hi, lo = float(top(b)), -.5 + .9 * smooth((44 - b) / 26)                  # 下巴正面的到下颌线就离开皮肤往下垂，不往底下包
                    u = row / st.row
                    r0 = hi + (lo - hi) * u * .72 + (.35 if row else 0) + g.uniform(-.25, .25)
                    r1 = hi + (lo - hi) * min((row + 1.5) / st.row, 1)
                    o = st.fat * (.7 + .5 * u + g.uniform(-.1, .1))
                    lean = 4.5 * smooth(b / 25)                                    # 往下颌前面斜
                    l = (st.long + (st.long_side - st.long) * smooth((b - 14) / 34)) * g.uniform(.7, 1.15) * (.55 + .45 * (row == st.row - 1))
                    P = [self.at(a + s * lean * (1 - 2 * q), r0 + (r1 - r0) * q, h) for q, h in ((0, -.06), (.3, o * .8), (.65, o), (1, o * 1.05))]
                    if row == st.row - 1:
                        P.append(P[-1] + np.array([-.12 * s * min(b / 20, 1), -.12 - .16 * float(smooth((40 - b) / 20)), -1.0]) * l)
                    self.L("jaw_%d_%d" % (row, i), P, st.wide * (1 - .25 * smooth((b - 60) / 25)), 1 + min(i, n - 1 - i) % 2, s, split=.72, taper=.62, rows=(4, 3))
        for i, (w, t, n, *pts) in enumerate(st.side):
            for s in (-1, 1):
                self.L("side_%d_%s" % (i, "l" if s > 0 else "r"), [self.on(s * x, z, o) for x, z, o in pts], w, n, s, thick=t)
        for i, (w, t, n, *pts) in enumerate(st.soul):
            self.L("soul_%d" % i, prof=(.25, .9, 1), split=.7, rows=(4, 4), path=[self.on(x, z, o) if z > .55 else self.on(x, .55, o) + [0, -.18 * (.55 - z), z - .55] for x, z, o in pts], width=w, tips=n, k=1, thick=t)
        for i, (w, t, n, *pts) in enumerate(st.lip):
            for s in (-1, 1):
                self.L("up_%d_%s" % (i, "l" if s > 0 else "r"), [self.on(s * x, z, o) for x, z, o in pts], w, n, s, thick=t, ridge=.24, prof=(.8, 1, 1), rows=(5, 4), cols=3)
        return self.out


_done = {}


def compose(st, style, skin_part=None):
    """某张脸上的胡子：发束和它们在图集里的位置。"""
    part = skin_part or _neutral(style)
    key = (st, part.v.tobytes())
    if key not in _done:
        skin = Skin(part)
        ms = []
        trim = Trim(st, style.face, skin)
        if st.jaw:
            m = trim.patch()
            m["maps"] = np.ones((12, 11, 3))
            ms.append(m)
        for L in trim.grow():
            m = hair.solid(skin, L)
            up = L.name[:3] == "up_"
            near = np.where(m["back"] > 0, .01, .05) - .12 * (1 - smooth(m["u"] / .22))
            for _ in range(2):
                d, n = skin.sd(m["v"])
                on = np.abs(d) < 1.2                                               # 伸到下巴外面的尖不管
                m["v"] = m["v"] + n * (np.clip(near - d, 0, None) * on)[:, None]
            z = m["v"][:, 2]
            ny = 12
            q = np.ones((ny, 11, 3))
            q[..., 0] = np.linspace(z.max(), z.min(), ny)[:, None]
            m["maps"], m["up"] = q, up
            if not up:                                                            # 修短的胡子只在外沿勾线
                m["thin"] = m["thin"] * st.edge
            ms.append(m)
        hair.pack(ms, st.size, pad=3)
        _done[key] = (skin, ms)
    return _done[key]


# ---- 跟着表情走 ----------------------------------------------------------------------------------------
def _mask(p, f, up):
    """嘴缝以上（或以下）的皮肤。嘴角以外不分。"""
    m = f.mouth
    x = np.abs(p[:, 0])
    line = m.z + m.curve * np.clip(x / m.half, 0, 1) ** 2
    return np.where(x > m.half + .05, True, p[:, 2] > line if up else p[:, 2] < line)


def follow(skin, ms, f, move):
    """皮肤的位移 (n,3 厘米) -> 胡子每个点的位移。取附近一小片皮肤的平均，胡子整簇走，不会揉皱。"""
    out = []
    now = skin.p + move
    for m in ms:
        ids = np.nonzero(_mask(skin.p, f, m["up"]))[0]
        root = m["frame"].at(m["u"] * .75)[0] if m["frame"] else m["v"]             # 按中心线走，一束里左右两边不会被拉开
        q = m["v"] * .45 + root * .55
        d, i = cKDTree(skin.p[ids]).query(q, k=14)
        w = np.exp(-((d - d[:, :1]) / .38) ** 2)
        w /= w.sum(1, keepdims=True)
        out.append((move[ids][i] * w[..., None]).sum(1))
    v = np.concatenate([m["v"] for m in ms])
    dv = np.concatenate(out)
    # 皮肤鼓起来（笑的时候腮、嘴角）把胡子顶住：离皮肤不比原来近
    i, w = skin.near(v)
    n = unit((skin.nrm[i] * w[..., None]).sum(1))
    gap0 = (((v[:, None] - skin.p[i]) * skin.nrm[i]).sum(-1) * w).sum(1)
    j = cKDTree(now).query(v + dv, k=6)
    w2 = 1 / (j[0] ** 2 + 1e-3)
    w2 /= w2.sum(1, keepdims=True)
    gap1 = ((((v + dv)[:, None] - now[j[1]]) * skin.nrm[j[1]]).sum(-1) * w2).sum(1)
    push = np.clip(np.minimum(gap0, .10) - gap1, 0, .35) * (np.abs(gap0) < 1.0)
    return dv + n * push[:, None]


def _part(st, style, base, now=None):
    skin, ms = compose(st, style, base)
    v, f = mesh.join([(m["v"], m["f"]) for m in ms])
    n = []
    for m in ms:
        at = m["frame"].at(np.minimum(m["u"], .62))[0] * .6 + m["v"] * .4 if m["frame"] else m["v"]        # 伸到下巴外面的尖沿用根部的明暗，不然底下一片碎光
        i, w = skin.near(at)
        t = unit((skin.tone[i] * w[..., None]).sum(1))
        g = hair.vertex_normals(m["v"], m["f"])
        k = np.where(m["back"] > .5, .8, .30)[:, None]
        n.append(hair.world_n(unit(t * (1 - k) + g * k)))
    if now is not None:
        v = v + follow(skin, ms, style.face, (_cm(now.v) - _cm(base.v))[skin.ids])
    q = hair.Strands("face_beard", H.world(v, CHIN), f, "beard", np.concatenate([m["tex"] for m in ms]), st.ink_w, st.ink, bones={"Head": np.ones(len(v))},
                     normals=np.concatenate(n), thin=np.concatenate([m["thin"] for m in ms]))
    return q


_skin_of = {}


def _neutral(style):
    if id(style) not in _skin_of:
        _skin_of.clear()
        _skin_of[id(style)] = (style, next(p for p in FC.build(st=style, ears=False) if p.name == "face_skin"))
    return _skin_of[id(style)][1]


def build(b=None, st=None, style=None):
    """单独要胡子这一件（不带表情）。style 是脸。"""
    style = style or FC.Style()
    return [_part(st or WEAR["guard"], style, _neutral(style))]


def shapes(st=None, style=None, names=None):
    """{表情: (n,3) 位移，米}。"""
    style = style or FC.Style()
    st, base = st or getattr(style, "beard", None) or WEAR["guard"], _neutral(style)
    v0, out = _part(st, style, base).v, {}
    for k in names or FC.EXPR:
        f, brow = FC.expression(style, k)
        now = next(p for p in FC.build(st=style, face=f, brow=brow, ears=False) if p.name == "face_skin")
        out[k] = _part(st, style, base, now).v - v0
    return out


def mats(texdir, st=None, style=None):
    from PIL import Image
    st = st or WEAR["guard"]
    os.makedirs(texdir, exist_ok=True)
    _, ms = compose(st, style or FC.Style())
    S = st.size
    img = np.tile(rgb(st.dark), (S, S, 1))
    for i, m in enumerate(ms):
        x, y, w, h = m["rect"]
        p = hair.paint_lock(st, m, w, h, 700 + i)
        if m["frame"] is None:                                                    # 贴着的那一片：整片本色，上面一根根短茬
            g = np.random.default_rng(7)
            p = np.tile(rgb(st.mid), (h, w, 1))
            for c, k in ((st.line, .5), (st.tip, .5)):
                p = p + (rgb(c) - p) * (hair.strokes(g, w, h, 30., 420, .10, (.18, .42)) * k)[..., None]
        img[y - 3:y + h + 3, x - 3:x + w + 3] = np.pad(p, ((3, 3), (3, 3), (0, 0)), mode="edge")
    Image.fromarray((np.clip(img, 0, 1) * 255 + .5).astype("uint8"), "RGB").save(texdir + "/beard.png")
    return {"beard": PT.Mat("#FFFFFF", st.shade, texdir + "/beard.png", kind="hair", edge=.46)}


# ---- 接到脸上 ------------------------------------------------------------------------------------------
def _hook():
    if getattr(stage.face_parts, "bearded", False):
        return
    parts, paint = stage.face_parts, stage.face_mats

    def face_parts(st=None, expr=None):
        out = parts(st, expr)
        k = getattr(st, "beard", None)
        if k is None:
            return out
        now = next(p for p in out if p.name == "face_skin") if expr else None
        return out + [_part(k, st, _neutral(st), now)]

    def face_mats(tex, st=None):
        out = paint(tex, st)
        k = getattr(st, "beard", None)
        return out if k is None else {**out, **mats(tex, k, st)}
    face_parts.bearded = True
    stage.face_parts, stage.face_mats = face_parts, face_mats


_hook()

_ink = lambda dye: {k: v for k, v in dye.items() if k in Style.__dataclass_fields__}
_JAW = ((0, 3.7), (3.2, 3.5), (5.2, 2.0), (7.5, 2.0), (10, 4.3), (15, 4.5), (20, 3.1), (34, 3.0), (48, 4.2), (62, 5.6), (76, 7.4), (87, 9.4))      # 嘴角旁边那一竖接上胡子
_STACHE = (                                                                       # 修短的一字胡，两头搭到嘴角外面
    (.62, .14, 2, (.06, 3.86, .05), (.45, 3.80, .20), (.95, 3.55, .20), (1.42, 3.12, .16), (1.72, 2.60, .10)),
    (.44, .10, 1, (.10, 3.52, .10), (.50, 3.46, .22), (.95, 3.24, .20), (1.30, 2.92, .14)))
WEAR = {
    # 盖住嘴的大八字胡，从人中两边鼓出来，往下弯，尖稍稍外翘
    "guard": Style(**_ink({**CM.IRON, "mid": "#B9BBC4", "dark": "#8E909C", "tip": "#D3D5DB", "line": "#6E707C", "gloss": "#F2F3F6"}), seed=2, lip=(
        (1.80, .62, 2, (.02, 3.98, .15), (.60, 4.02, .75), (1.40, 3.70, .95), (2.20, 2.95, .85), (2.80, 2.05, .62), (3.25, 1.30, .55)),
        (1.55, .45, 3, (.02, 3.42, .20), (.50, 3.30, .72), (1.15, 2.90, .85), (1.75, 2.20, .72), (2.20, 1.40, .55)),
        (1.15, .32, 2, (.02, 3.10, .25), (.38, 2.80, .62), (.80, 2.35, .66), (1.20, 1.85, .52)))),
    # 细胡子沿嘴角绕下来，接下巴上修尖的一撮
    "record_owner": Style(**_ink({**CM.TAUPE, "mid": "#75665F", "dark": "#6B5D57", "tip": "#7C6D66"}), seed=3, lip=_STACHE[:1] + ((.40, .08, 1, (.12, 3.55, .08), (.5, 3.5, .16), (.95, 3.3, .14), (1.25, 3.0, .10)),),
                          jaw=((0, 3.7), (3.2, 3.6), (5.2, 2.9), (7.5, 2.9), (10, 4.3), (14.5, 4.4), (18, 2.4), (25, .1)), fat=.18, ink_w=.0005,
                          soul=((2.0, .13, 2, (0, 1.9, .06), (0, 1.15, .22), (0, .4, .30), (0, -.70, .22)),)),
    # 从鬓角沿下颌一圈，修得很短
    "photographer": Style(**_ink({**CM.NAVY, "mid": "#4F505B", "dark": "#474853", "tip": "#5A5B67", "line": "#3A3B46"}), ink_w=.0005, seed=4, jaw=_JAW, fat=.17, lip=_STACHE),
    # 白短胡，蓬一点，下巴底下参差着
    "river_grandpa": Style(**_ink(CM.WHITE), seed=5, jaw=((0, 3.7), (3.6, 3.7), (6, 3.6), (8, 3.7), (10.5, 4.3), (16, 4.7), (22, 3.6), (34, 3.8), (48, 5.0), (62, 6.4), (76, 8.0), (87, 9.6)), row=1, long=1.25, long_side=.45, fat=.30, wide=2.7, edge=.7,
                           lip=((1.25, .36, 2, (.02, 3.90, .10), (.55, 3.86, .48), (1.20, 3.50, .54), (1.85, 2.75, .46), (2.30, 1.75, .32)),
                                (.95, .26, 2, (.02, 3.40, .18), (.45, 3.26, .48), (.95, 2.98, .50), (1.45, 2.42, .40))),),
}
