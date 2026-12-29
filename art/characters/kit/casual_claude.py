"""Claude 的周末便服：奶白荷叶边衬衫、焦橙灯芯绒背带长裙、黑皮带、白色系带中跟靴、印花帆布包。

    w = closet.outfit(casual_claude=dict(st=casual_claude.Style()), footwear=casual_claude.boots(), hands=…, …)
    casual_claude.carry(w)                              # 挎上帆布包：贴着穿好的这一身量，放在最后做

部件：blouse 衬衫；casual_frill 荷叶边（立领、胸前三层、袖口两层）；arm_l、arm_r 露出来的小臂；
casual_skirt 裙子（三层、接缝上的细荷叶边、底下一层衬裙、皮带），casual_top 前后片和背带。
衬衫借 blouse.py，裙子借 skirts.py，这里只加荷叶边、灯芯绒、皮带。组装时 tuck=(("blouse", "casual_top"),)。内部用厘米。
"""
import hashlib
import os
from contextlib import contextmanager
from dataclasses import dataclass, field, replace

import numpy as np

import blouse as BL
import body as B
import cast
import footwear as FW
import gear as G
import parts as PT
import shirt as S
import skirts as SK
import stage
import tops
import who_claude
from skirt import mix, ramp

GATHER = 41.0                                        # 袖子在小臂上收口的地方，离身体中线
CREAM = dict(cloth="#FDF8F4", crease="#D3B7B5", seam="#A07F7C", white_shade="#DCCBD6", white_ink="#6A4A48")
BLOUSE = BL.Style(puff=((12, .85), (14, 1.15), (18, 1.25), (24, 1.45), (29, 2.1), (33, 3.0), (36, 3.7), (38.4, 3.6), (39.8, 2.5), (40.8, 1.2), (42, .35)), under=.35, shoulder=.8, pouch=.2,
                  with_bow=False, with_pocket=False, with_badge=False, gathers=True, vee=132.7, cuff_end=GATHER + 4.8, cuff_len=4.8, buttons=(), **CREAM)
SKIRT = SK.Style(waist=(1.0660, 1.1000), hem=.300, hem_r=(.3350, .3050), flare=(-.45, 2.4), ease=.0110, folds="soft", count=(14, 24, 30), depth=(.0036, .0130), uneven=.55, tiers=(.590, .425), wave=.005, band="belt",
                 thigh=.30, calf=.80, main="#BE6236", dark=(.83, .75, .74), deep=(.60, .48, .50), light=1.07, collar=None, shade="#BFA0B8", ink="#46190F", button="#54403C", tex=2048, seed=11,
                 top=SK.Top(neck="bib", bib=(9.4, 121.3, 9.0, 117.5), strap=(7.2, 9.2, 7.4, 4.2), over=1.45, clasp=False))


@dataclass(frozen=True)
class Style:
    blouse: BL.Style = field(default_factory=lambda: BLOUSE)
    skirt: SK.Style = SKIRT
    petti: tuple = (.440, .268)                      # 衬裙从哪到哪，下摆从裙子底下露一圈
    buttons: tuple = ((7.2, 119.4), (6.4, 112.6))    # 前片上两排扣子 (离中线, 高度)
    low: tuple = (7.6, 102.3)                        # 皮带下面那一排
    step: tuple = (.075, .262, .734, 12.4)           # 左前侧多出来的一小层：绕腰从哪到哪、高度、多长；下沿正好搭到第一道接缝上，短了像贴上去的口袋
    belt: str = "#302725"
    rib: float = .55                                 # 灯芯绒一道棱多宽
    ink: str = "#8E6C68"


# ---- 荷叶边 -------------------------------------------------------------------------------------------
WAVES, COLS = 8, 6                                   # 贴图里横着画几个波，一个波几列点


def ruffle(P, N, D, prof, k, cell, seed=0, back=None, w=None, bank=.55):
    """沿 P（收褶的那条线）铺 k 个波的荷叶边。N 朝外，D 往下摆走。prof：[(走多远, 离开多远, 波多大, 贴图上的位置 0–1)]。
    N、D 的长短就是那一处往外鼓多少、往下垂多少的倍数。波顶往两边挤成葫芦形，所以看着是打褶的布，不是波浪瓦。back 给贴图格子就再做一层背面。返回 [(点, 面, 贴图坐标, 沿线位置)]。"""
    g = np.random.default_rng(seed)
    wide = 1 + g.uniform(-.22, .22, k)
    s = np.concatenate([[0], np.cumsum(wide)]) / wide.sum()
    j = np.arange(k * COLS + 1)
    q, r = np.minimum(j // COLS, k - 1), j / COLS
    at = s[q] + (s[q + 1] - s[q]) * (r - q)
    a = 2 * np.pi * r
    big = np.interp(r, np.arange(k + 1), np.append(b := g.uniform(.72, 1.25, k), b[0]))
    L = S.arclen(P)
    get = lambda X, t: np.stack([np.interp(t, L / L[-1], X[:, i]) for i in range(3)], -1)
    n, d = get(N, at), get(D, at) / np.linalg.norm(D, axis=1).mean()                 # 两样都可以一处长一处短：领子后面收得小，前面放得长
    p, one = get(P, at), L[-1] / k
    T = S.unit(np.gradient(P, axis=0))
    T = S.unit(get(T, at))
    rows, V = [], []
    prof = list(prof)
    if back:                                                                         # 背面离正面一毫米，边上折过去，不漏缝
        prof = prof + [(x - (.06 if i == 0 else 0), o - .10, m, v) for i, (x, o, m, v) in enumerate(prof[::-1])]
    for x, o, m, v in prof:
        rows.append(p + d * (x + m * .10 * np.cos(a) * big)[:, None] + n * (o + m * big * (.5 + .5 * np.cos(a)))[:, None] + T * (min(m * bank, .24 * one) * np.sin(2 * a))[:, None])
        V.append(v)
    R = np.array(rows)
    if np.linalg.norm(P[0] - P[-1]) < 1e-6:
        R[:, -1] = R[:, 0]
    out, half = [], len(rows) // 2 if back else 0
    for i in range(0, k, WAVES):                                                     # 贴图只有八个波，每八个波拆一次
        c = np.arange(i * COLS, min(i + WAVES, k) * COLS + 1)
        u = (r[c] - i) / WAVES
        for r0, r1, cl, way in ((0, len(rows) - half, cell, 1), (len(rows) - half, len(rows), back, -1)):
            if cl is None or r1 - r0 < 2:
                continue
            Q = R[r0:r1][:, c]
            f = S._quads(np.arange(Q[..., 0].size).reshape(Q.shape[:2]))
            m = (r1 - r0) // 2 - 1
            e = np.cross(Q[m, 1] - Q[m, 0], Q[m + 1, 0] - Q[m, 0]) @ n[c[0]] * way
            f = f if e > 0 else [x[::-1] for x in f]
            uv = np.stack([np.tile(cl[0] + u * cl[2], r1 - r0), 1 - np.repeat(cl[1] + np.array(V[r0:r1]) * cl[3], len(c))], -1)
            out.append((Q.reshape(-1, 3), f, uv, np.tile(at[c], r1 - r0)))
        if back:                                                                     # 边上把两面缝起来的一条
            m = len(rows) - half
            Q = R[m - 1:m + 1][:, c]
            f = S._quads(np.arange(Q[..., 0].size).reshape(Q.shape[:2]))
            e = np.cross(Q[0, 1] - Q[0, 0], Q[1, 0] - Q[0, 0]) @ d[c[0]]
            uv = np.stack([np.tile(cell[0] + u * cell[2], 2), np.full(2 * len(c), 1 - cell[1] - .985 * cell[3])], -1)
            out.append((Q.reshape(-1, 3), f if e > 0 else [x[::-1] for x in f], uv, np.tile(at[c], 2)))
    return out


# 白荷叶边那张图（占整张的几成）：正面、背面、平的一条
FACE, REAR, FLAT = (0, .01, 1, .42), (0, .45, 1, .30), (0, .78, 1, .10)


def _fall(L, out, wave, open_=1.0):
    """往下垂的一层：收褶处贴着，越往下离得越远、波越大。"""
    return [(L * k, out[0] + (out[1] - out[0]) * k ** open_, wave * k ** .8 * (1 if k else 0) + .06, .03 + .95 * k) for k in (0, .14, .38, .68, 1.0)]


def _chest(F, z0, L, w0, w1, off, bow, n=60):
    """胸前的一层：上窄下宽的扇面。返回 (收褶线, 朝外, 往下)。"""
    u = np.linspace(-1, 1, n)
    put = lambda k: (lambda x, z: np.stack([x, F.front(x, z, off), z], -1))(u * (w0 + (w1 - w0) * k), z0 + bow * u * u - L * k * (1 - .10 * u * u))
    a, c = put(0.), put(1.)
    N = np.stack([u * .45, -np.ones(n), np.full(n, .10)], -1)
    return a, S.unit(N), c - a


def frills(b, st):
    """领子、胸前、袖口。返回 [Part]。"""
    F, bits = S.Form(b), []
    # 立领：脖子上一圈平布，上口一圈往外翻的褶，下口一圈盖住肩颈的褶
    th = np.linspace(0, 2 * np.pi, 73)
    fr = .5 + .5 * np.cos(th)
    ring = lambda z, o: b.neck_at(th, z * .01, o * .01) * 100
    out = np.stack([np.sin(th), -np.cos(th), 0 * th], -1)
    tie = 136.9 - .5 * fr
    base = ring(tie, .52)
    band = [ring(tie - 1.4, .70), ring(tie - .6, .58), ring(tie - .18, .60), base, ring(tie + .5, .50), ring(tie + 1.2, .52)]
    Q = np.array(band)
    f = S._quads(np.arange(Q[..., 0].size).reshape(Q.shape[:2]))
    e = np.cross(Q[2, 1] - Q[2, 0], Q[3, 0] - Q[2, 0]) @ out[0]
    bits.append((Q.reshape(-1, 3), f if e > 0 else [x[::-1] for x in f], np.stack([np.tile(np.linspace(0, 1, 73), 6), 1 - np.repeat(FLAT[1] + np.linspace(.1, .9, 6) * FLAT[3], 73)], -1), None))
    up = np.tile([0, 0, 1.], (73, 1))
    tall = 2.75
    less = (.30 + .70 * np.clip(fr * 1.6, 0, 1))[:, None]                             # 后颈贴着长发，那边收小、放低，不从头发里顶出来
    bits += ruffle(ring(tie + .1, .56), out * less, up * (.55 + .45 * less), [(tall * k, .10 + .75 * k ** 1.3, .05 + .55 * k, .03 + .95 * k) for k in (0, .2, .5, .8, 1.0)], 17, FACE, 3, REAR)
    # 从领圈往下翻的一圈：前面长、后面短，沿着肩颈的坡走
    f2 = np.clip(fr * 1.25 - .25, 0, 1)
    low = F.put(ring(tie, .6) + out * (1.0 + 1.5 * fr + 1.2 * f2)[:, None] + [0, 0, -1.] * (1.6 + 4.6 * f2)[:, None], 2.0, 8)
    way = low - base
    bits += ruffle(base + out * .10, S.unit(out + [0, 0, .75]) * less, way, _fall(np.linalg.norm(way, axis=1).mean() * 1.04, (.05, .30), .80), 18, FACE, 5, REAR)
    # 胸前三层，下面的先铺
    for z0, L, w0, w1, off, bow, k, sd, lay in ((130.6, 8.2, 4.2, 7.0, 1.05, .8, 6, 7, 0), (132.4, 7.2, 2.4, 5.8, 1.55, .5, 5, 8, .25)):
        a, N, D = _chest(F, z0, L, w0, w1, off, bow)
        bits += ruffle(a, N, D, _fall(L, (.0, .25 + lay), 1.05), k, FACE, sd, REAR)
    trunk = _part("casual_frill", bits, st, only=("Neck", "Spine1", "Spine2", "LeftShoulder", "RightShoulder"))
    arms = []
    for sd in (1, -1):                                                               # 袖口：长短两层，套在小臂上
        cy, cz = b._a(GATHER)[3], 128.5
        a = np.linspace(0, 2 * np.pi, 61)
        o = np.stack([0 * a, np.sin(a), np.cos(a)], -1)
        P = np.stack([0 * a + GATHER - .3, cy + 3.35 * np.sin(a), cz + 3.35 * np.cos(a)], -1)
        D = np.tile([1., 0, 0], (61, 1))
        q = [((x := P - o * .25), o, D, _fall(8.0, (0, 1.5), .75, 1.2), 12, FACE, 11, REAR), (P, o, D, _fall(6.1, (.05, 2.1), .95, 1.1), 11, FACE, 12, REAR)]
        c = []
        for z in q:
            c += ruffle(*z)
        # 收口上面挤出来的一圈小褶
        c += ruffle(P, o, -D, [(0, .0, .05, .03), (.35, .28, .25, .2), (.8, .30, .45, .4), (1.1, -.25, .2, .6)], 13, FACE, 13)
        m = np.array([sd, 1, 1])
        c = [(v * m, f if sd > 0 else [x[::-1] for x in f], u, t) for v, f, u, t in c]
        arms.append(_part("casual_cuff_" + "lr"[sd < 0], c, st, bones=("Left" if sd > 0 else "Right") + "ForeArm"))
    return [trunk, *arms]


def _part(name, bits, st, only=None, bones=None):
    n = np.cumsum([0] + [len(q[0]) for q in bits])
    v = np.concatenate([q[0] for q in bits]) * .01
    f = [[int(i + o) for i in q] for (_, F, _, _), o in zip(bits, n) for q in F]
    return PT.Part(name, v, f, "casual_frill", np.concatenate([q[2] for q in bits]), .0006, st.ink, only=only, bones={bones: np.ones(len(v))} if bones else None)


# ---- 裙子 --------------------------------------------------------------------------------------------
class Petti(SK.Shell):
    """裙子里面的一层衬裙，和最下面那层共用一格贴图。"""

    def shift(self, f):
        return .0250


class Again:
    """衬裙贴图借最下面一层的那一格。"""

    def __init__(self, sheet, sh, st):
        self.sheet, self.cell = sheet, sheet.tier(sh.i, sh.many, sh.z0, sh.z1, st.waist[0], st.hem)

    def tier(self, *_):
        return self.cell

    def chip(self, *a):
        return self.sheet.chip(*a)


def _spot(sheet):
    """橙色荷叶边在裙子图集里的那一格（占整张的几成）：背带右边空着的一块。上半细边，下半宽的一层。"""
    return (614 / 1024, (sheet.low + 4) / 1024, 400 / 1024, 60 / 1024), (614 / 1024, (sheet.low + 72) / 1024, 400 / 1024, 200 / 1024)


THIN = [(-.75, .02, .10, .02), (-.70, .22, .22, .06), (-.10, .20, .05, .36), (.12, .20, .05, .46), (.95, .34, .42, .95), (1.0, .02, .30, .99)]


def _hang(bag, C, bits, sd, t, z, cell_t):
    """荷叶边并进裙子：绕腰的位置、高度跟着它贴的那块布，飘起来不分家。"""
    for v, f, u, at in bits:
        bag.add(v * .01, f, u, np.interp(at, *cell_t), z(v[:, 2] * .01), ink=.8)


def skirt(b, st):
    k = st.skirt
    C, sheet, bag = SK.K.Cone(b, k), SK.Sheet(k), SK.Bag()
    sh = SK.shells(C, k)
    for q in sh:
        SK.skirt_body(bag, C, k, sheet, q)
    SK.lining(bag, b, C, k, sheet, sh)
    SK.ring_band(bag, C, k, sheet)
    p = Petti(C, k, *st.petti, k.count[-1], sh[-1].i, sh[-1].many)
    SK.skirt_body(bag, C, k, Again(sheet, sh[-1], k), p)
    thin, wide = _spot(sheet)

    def path(q, sd, z, out, t0=None, t1=None):
        """沿一层裙面在高度 z 的那圈褶走，往外 out 米。"""
        P, t = q.point(sd, z)
        if t0 is not None:
            on = np.linspace(t0, t1, 40)
            o = np.argsort(t)
            P, t = np.stack([np.interp(on, t[o], P[o, i]) for i in range(3)], -1), on
        N = S.unit((C.at(t, z, -1.) - C.at(t, z)) * [1, 1, 0])
        return (P + N * out) * 100, N, t
    for i, q in enumerate(sh[:-1]):                                                  # 每道接缝上一圈细荷叶边
        for sd in (1, -1):
            P, N, t = path(q, sd, q.z1 + .006, .0016)
            L = S.arclen(P)
            bits = ruffle(P, N, np.tile([0, 0, -1.], (len(P), 1)), THIN, int(L[-1] / 2.3), thin, 20 + i, bank=.4)
            _hang(bag, C, bits, sd, t, lambda z: z, (L / L[-1], t))
    t0, t1, z, long = st.step                                                        # 左前侧多一小层，上口也有一圈细边

    def over(z, out):
        """这一小层盖在褶顶上，不跟着褶往里陷：上下两圈的褶错开一点，中间就会有褶顶戳出来。"""
        from scipy.ndimage import maximum_filter1d, uniform_filter1d
        P, N, t = path(sh[0], 1, z, 0, t0, t1)
        e = np.sum((P - C.at(t, z) * 100) * N, 1)
        return P + N * (uniform_filter1d(maximum_filter1d(e, 13), 7) - e + out * 100)[:, None], N, t
    P, N, t = over(z, .0025)
    low = over(z - long * .01, .0050)[0]
    L = S.arclen(P)
    bits = ruffle(P, N, low - P, [(long * a, .05 + .90 * a ** .5, .10 + .85 * a, .03 + .95 * a) for a in (0, .15, .4, .7, 1.)], 6, wide, 31, wide, bank=.15)
    bits += ruffle(P + N * .12, N, np.tile([0, 0, -1.], (len(P), 1)), THIN, int(L[-1] / 2.3), thin, 32, bank=.4)
    _hang(bag, C, bits, 1, t, lambda z: z, (L / L[-1], t))
    for s in (1, -1):                                                                # 皮带下面一排扣子，钉在裙面上
        zz = st.low[1] * .01
        t = st.low[0] / 100 / C.around(zz)
        t = t if s > 0 else 1 - t
        o = SK.stud(bag, C, sheet, t, zz, .0012, .0118, 12)
        n = bag.n - o
        bag.t[-1], bag.z[-1] = np.full(n, t), np.full(n, zz)
    buckle(bag, C, k, sheet)
    out = SK.finish(bag, C, k, "casual_skirt", True)
    v, f, _ = SK.K.shorts(b, k)
    a = 1 - .17 * ramp(v[:, 2], .795, .850)
    v = np.column_stack([v[:, 0] * a, (v[:, 1] - .004) * a + .004, v[:, 2]])
    safe = PT.Part("casual_skirt_shorts", v, f, "casual_skirt", sheet.chip(SK.CHIP["shorts"], len(v)), 0, bones=SK.legs.hip_weights(v))
    top = SK.Bag()
    SK.bib(top, b, C, k, sheet)
    F = S.Form(b)
    for i, v in enumerate(top.v):                                                    # 背带是平的一条，胸口是弯的：两边陷进衬衫的地方托出来
        if len(v) == 120:
            q = v.reshape(20, 6, 3) * 100
            at = k.top.over + np.array([.10, .30, .38, .38, .30, .10])
            top.v[i] = F.put(q, np.maximum(F.at(q)[0], at), 6).reshape(-1, 3) * .01
    for x, z in st.buttons:
        for s in (1, -1):
            y = float(F.front(x, z, k.top.over))
            e = .3
            n = S.unit(np.cross([0, float(F.front(x, z + e, k.top.over)) - y, e], [e, float(F.front(x + e, z, k.top.over)) - y, 0]))
            n = n if n[1] < 0 else -n
            m = np.array([s, 1, 1])
            SK.stud(top, C, sheet, 0, 0, 0, .0122, 12, at=((np.array([x, y, z]) * .01 + n * .0010) * m, n * m))
    top = SK.finish(top, C, k, "casual_top", False)
    return [replace(q, mat="casual_skirt") for q in (out, safe, top)]


def buckle(bag, C, k, sheet):
    """金色方扣：一圈方框、一根扣针，弯着贴在皮带上。"""
    zc = sum(k.waist) / 2

    def on(x, z, o):
        return C.at(np.array([x * .01 / C.around(zc)]), zc + z * .01, -o * .01)[0]
    ring = []
    for grow, o in ((0, .30), (.0, .86), (-.14, .96), (-.40, .96), (-.52, .86), (-.52, .30)):
        ring.append([on(x, z, o) for x, z in G.rrect(4.5 + 2 * grow, 4.0 + 2 * grow, .45 + grow * .5, None, 3, 1.2)])
    m = min(len(q) for q in ring)
    R = np.array([q[:m] for q in ring])
    R = np.concatenate([R, R[:, :1]], 1)
    f = SK.quads(*R.shape[:2])
    if np.cross(R[3, 0] - R[2, 0], R[2, 1] - R[2, 0])[1] > 0:                        # quads 先走行再走列
        f = [q[::-1] for q in f]
    chip = lambda n: sheet.chip(SK.CHIP["metal"], n)
    bag.add(R, f, chip(R[..., 0].size), ink=.6)
    x = np.linspace(-1.9, 1.9, 7)
    Q = np.array([[on(q, h, o) for q in x] for h, o in ((-.22, .55), (-.18, 1.02), (.18, 1.02), (.22, .55))])
    f = SK.quads(4, 7)
    if np.cross(Q[2, 0] - Q[1, 0], Q[1, 1] - Q[1, 0])[1] > 0:
        f = [q[::-1] for q in f]
    bag.add(Q, f, chip(28), ink=.4)


# ---- 画 ----------------------------------------------------------------------------------------------
def _pleats(h, w, waves, tall, cloth, crease, seam, seed, hem=True, back=False):
    """荷叶边的画：收褶处密密的短线，波谷里一条尖头朝上的影子，底边一道卷边。波顶在整数处。返回 (h, w, 3)。"""
    g = np.random.default_rng(seed)
    X, Y = np.meshgrid((np.arange(w) + .5) / w * waves, (np.arange(h) + .5) / h * tall)
    c, d, n = (SK.rgb(q) for q in (cloth, crease, seam))
    col = np.empty((h, w, 3), np.float32)
    col[:] = c
    lay = lambda col, k, m: col + (k - col) * np.clip(m, 0, 1)[..., None]
    a, b_ = [], []
    for q in range(waves):
        r = g.uniform(-1, 1, 4)
        if not back:
            a.append((((q + .5 + .05 * r[0], tall * 1.02), (q + .5 + .04 * r[1], tall * .5), (q + .5 + .03 * r[2], -.05)), .20, 0))
            b_.append((((q + .44 + .04 * r[0], tall * 1.02), (q + .47, tall * .55), (q + .5, tall * .12)), .070, 0))
        else:
            a.append((((q + .04 * r[1], tall * 1.02), (q, tall * .5), (q, -.05)), .30, 0))
        for s in range(3):                                                           # 收褶处的短线
            x = q + g.uniform(0, 1)
            a.append((((x, -.05), (x + g.uniform(-.05, .05), tall * g.uniform(.16, .42))), g.uniform(.03, .055), 0))
    # slivers 按厘米画，横竖比例先凑成一样
    s1, s2 = SK.slivers(X, Y, a), SK.slivers(X, Y, b_) if b_ else 0 * X
    col = lay(col, d, .52 * s1 + (.30 if back else 0))
    col = lay(col, d * .86, .75 * s2)
    col = lay(col, d, .9 * np.clip(1 - Y / (.05 * tall), 0, 1))
    if hem:
        z = tall - Y
        col = lay(col, n, .55 * np.clip(1 - np.abs(z - .07 * tall) / (.010 * tall), 0, 1))
    return col


def _shrink(a, k=2):
    h, w = a.shape[0] // k, a.shape[1] // k
    return a[:h * k, :w * k].reshape(h, k, w, k, 3).mean((1, 3))


def _put(img, cell, a):
    h, w = img.shape[:2]
    x, y = int(round(cell[0] * w)), int(round(cell[1] * h))
    a = a[:max(h - y, 0), :max(w - x, 0)]
    img[y:y + a.shape[0], x:x + a.shape[1]] = a


def _save(img, path):
    from PIL import Image
    Image.fromarray((np.clip(img, 0, 1) * 255 + .5).astype("uint8")).save(path)
    return path


def paint_frill(st, path, n=1024):
    q = st.blouse
    img = np.ones((n, n, 3), np.float32) * SK.rgb(q.cloth)
    size = lambda c: (int(c[3] * n) * 2, int(c[2] * n) * 2)
    _put(img, FACE, _shrink(_pleats(*size(FACE), WAVES, 3.0, q.cloth, q.crease, q.seam, 4)))
    _put(img, REAR, _shrink(_pleats(*size(REAR), WAVES, 3.0, mix_hex(q.cloth, q.crease, .35), mix_hex(q.crease, q.seam, .25), q.seam, 5, back=True)))
    a = np.ones((*size(FLAT), 3), np.float32) * SK.rgb(q.cloth)
    y = (np.arange(a.shape[0]) + .5) / a.shape[0]
    a += (SK.rgb(q.crease) - a) * (.7 * np.clip(1 - np.abs(y - .55) / .10, 0, 1))[:, None, None]
    _put(img, FLAT, _shrink(a))
    return _save(img, path)


def mix_hex(a, b, k):
    return "#%02X%02X%02X" % tuple(int(round(255 * float(q))) for q in SK.rgb(a) * (1 - k) + SK.rgb(b) * k)


def ribs(x, pitch, a=.13):
    """灯芯绒：一道道竖棱，棱沟里细细一条深的，棱面上一线亮。x 是横着的厘米。"""
    p = x / pitch % 1
    return (1 - a * np.array([.8, 1.1, 1.1]) * np.clip(1 - np.abs(p - .5) / .20, 0, 1)[..., None]) * (1 + .035 * np.clip(1 - np.abs(p - .12) / .22, 0, 1)[..., None])


def paint_skirt(b, st, path):
    from PIL import Image
    k = st.skirt
    SK.paint(b, k, path)
    img = np.asarray(Image.open(path).convert("RGB"), np.float32) / 255
    n = img.shape[0]
    z = n / 1024
    C, sheet = SK.K.Cone(b, k), SK.Sheet(k)
    box = lambda x, y, w, h: (slice(int(round(y * z)), int(round((y + h) * z))), slice(int(round(x * z)), int(round((x + w) * z))))

    def cord(x, y, w, h, wide, a=.13):
        s = box(x, y, w, h)
        i = np.arange(img[s].shape[1])
        img[s] *= ribs((i + .5) / len(i) * wide, st.rib, a)[None]
    for sh in SK.shells(C, k):
        x, y, w, h = sheet.tier(sh.i, sh.many, sh.z0, sh.z1, k.waist[0], k.hem)
        cord(x, y - 3, w, h + 6, sh.wide(mix(sh.z0, sh.z1, .75)))
    y, h = sheet.low, 996 - sheet.low - 6
    cord(4, y, 256, h, 21), cord(270, y, 256, h, 21), cord(540, y, 60, h, 4.4)
    # 皮带：黑皮，两边各一道明线，上沿一线反光
    x, y, w, h = sheet.belt
    s = box(x, y - 3, w, h + 6)
    e = ((np.arange(img[s].shape[0]) + .5) / z - 3 - 7) / (h - 14)
    u = (np.arange(img[s].shape[1]) + .5) / img[s].shape[1] * 35
    a = np.ones_like(img[s]) * SK.rgb(st.belt)
    lay = lambda a, c, m: a + (SK.rgb(c) - a) * np.clip(m, 0, 1)[..., None]
    line = lambda c, r: np.clip((r - np.abs(e - c)) / .02 + .5, 0, 1)[:, None]
    a = lay(a, "#6C5D59", .75 * line(.24, .05) * (.55 + .45 * np.sin(u * .9 + 1.2 * np.sin(u * .31)))[None])
    a = lay(a, "#8A7568", (line(.10, .016) + line(.90, .016)) * (np.abs(u % .5 - .25) < .17)[None])
    a = lay(a, "#171110", np.clip((e - .95) / .03, 0, 1)[:, None] * np.ones(len(u)))
    img[s] = a
    x = (SK.CHIP["metal"] * 32)                                                      # 方扣的金色：平的一格，明暗靠受光
    img[box(x, sheet.chips[1], 32, 28)] = SK.rgb("#EDC06A")
    main, dark, deep = SK.rgb(k.main), SK.rgb(k.main) * k.dark, SK.rgb(k.main) * k.deep
    hexa = lambda c: "#%02X%02X%02X" % tuple(int(round(255 * float(q))) for q in np.clip(c, 0, 1))
    thin, wide = _spot(sheet)
    size = lambda c: (int(round(c[3] * n)) * 2, int(round(c[2] * n)) * 2)
    a = _pleats(*size(thin), WAVES, 1.2, hexa(main * 1.03), hexa(deep), hexa(deep * .8), 6, hem=False)
    y = (np.arange(a.shape[0]) + .5) / a.shape[0]
    a += (deep - a) * (.85 * np.clip(1 - np.abs(y - .41) / .06, 0, 1))[:, None, None]                 # 车在裙子上的那道线
    _put(img, thin, _shrink(a))
    a = _pleats(*size(wide), WAVES, 3.0, hexa(main), hexa(mix(main, deep, .7)), hexa(deep * .8), 7)
    a *= ribs(np.linspace(0, 8 * 3.4, a.shape[1]), st.rib)[None]
    _put(img, wide, _shrink(a))
    return _save(img, path)


# ---- 对外 --------------------------------------------------------------------------------------------
@contextmanager
def _short():
    """衬衫的袖子按 shirt.Style 的袖长折算圈距，这件的袖口在手肘下面：做的时候把基准挪过来，圈距才不会挤成一团。"""
    was, S.Style.cuff_end = S.Style.cuff_end, BLOUSE.cuff_end
    try:
        yield
    finally:
        S.Style.cuff_end = was


def kept(p, f):
    ids = np.unique(np.concatenate([np.asarray(q) for q in f]))
    at = np.full(len(p.v), -1)
    at[ids] = np.arange(len(ids))
    get = lambda a: None if a is None else np.asarray(a)[ids]
    return replace(p, v=get(p.v), f=[[int(at[i]) for i in q] for q in f], uv=get(p.uv), normals=get(p.normals), thin=get(p.thin), bones=p.bones and {k: get(w) for k, w in p.bones.items()})


def cinched(p, b):
    """衬衫靠近皮带的一截贴回身上：校服衬衫是松松盖在裙腰外面的，这件掖在里面。"""
    F, v = S.Form(b), np.array(p.v, float) * 100
    on = (np.abs(v[:, 0]) < 18) & (v[:, 2] < 119)
    d, lim = F.at(v[on])[0], .60 + 1.1 * S.step(109.5, 119, v[on, 2])
    v[on] = F.put(v[on], np.minimum(d, lim), 6, (1, 1, 0))
    return replace(p, v=v * .01, normals=None)


def build(b=None, st=None):
    b, st = b or B.Body(), st or Style()
    with _short():
        top = [p for p in BL.build(b, st.blouse) if p.name == "blouse"]                # 翻领不要，领子是荷叶边
    out = []
    for p in top:                                                                    # 硬袖口剪掉换荷叶边；裙腰以下掖进去的也不要
        c = np.array([p.v[list(q)].mean(0) for q in p.f]) * 100
        ok = (np.abs(c[:, 0]) < GATHER + .1) & ((c[:, 2] > 107.4) | (np.abs(c[:, 0]) > 20))
        ok &= ~((np.abs(c[:, 0]) < 8.6) & (c[:, 2] < 113.5))                         # 前后片底下看不见的一块去掉，不从腰带上面顶出来
        out.append(cinched(kept(p, [q for q, k in zip(p.f, ok) if k]), b))
    return out + frills(b, st) + tops.arms(b, start=38.0) + skirt(b, st)


def mats(texdir, st=None, b=None):
    b, st = b or B.Body(), st or Style()
    os.makedirs(texdir, exist_ok=True)
    with _short():
        out = {k: m for k, m in BL.mats(texdir, st.blouse, b).items() if k == "blouse"}
    out.update(tops.arm_mats(texdir, who_claude.TONE))
    out["casual_frill"] = PT.Mat("#FFFFFF", st.blouse.white_shade, paint_frill(st, texdir + "/casual_frill.png"))
    out["casual_skirt"] = PT.Mat("#FFFFFF", st.skirt.shade, paint_skirt(b, st, texdir + "/casual_skirt.png"))
    return out


# ---- 靴子 --------------------------------------------------------------------------------------------
BOOT = replace(FW.HEELED, kind="laceup", base="#F4EBE3", trim="#F4EBE3", lace="#6E3E2C", solec="#7A4633", heelc="#F1E7DE", tread="#5A3226", lining="#D9C6BC", insole="#C9B0A2", eyelet="#8A5A44", thread="#CDB6AA", shade="#D8C8D4", ink="#7A5A50", gloss=.5, zipper=None,
               top=((-17, 1.9), (-15, 1.75), (-11, 1.75), (-6.5, 2.5), (-1.5, 4.2), (4, 5.0), (7.5, 5.1)),
               low=((-17, .4), (-15.5, .16), (-13.5, .03), (-9, 0), (-6.5, .5), (-4, 1.6), (-1.5, 2.9), (1, 3.7), (4, 4.15), (7.5, 4.25)),
               rim=((-3, 25.6), (0, 25.2), (7, 25.4)), shaft=((8, .4, .5, .4), (14, .6, .7, .5), (20, 1.0, 1.1, .8), (27, 1.4, 1.4, 1.2)), rows=13,
               laces=(12.2, 1.4, 10, 1.15, 1.75, True, .95, .34), tongue=(2.6, 1.0, 1.9, .26),
               lines=(FW.Line("cap", ((-5, -10.8), (-2.4, -11.9), (0, -12.1), (2.4, -11.9), (5, -10.8)), (.22,)),
                      FW.Line("lt", ((2.5, 34.), (2.4, 24), (2.2, 17), (1.7, 11.8), (0, 11.0)), (.22,)),
                      FW.Line("side", ((7.6, 7.4), (4.4, 7.0), (2.4, 5.6), (1.8, 2.8)), (.24,)), FW.Line("heel", ((.0, 6.0), (.0, 14.0), (.0, 25.0)), ()), FW.Line("heel", ((.0, 5.6), (.45, 6.4), (.45, 14.0), (.45, 25.0)), (.2,))))


def boots():
    legs = replace(FW.BARE, main=who_claude.FACE.skin)
    return dict(st=BOOT, build=dict(socks=legs), mats=dict(socks=legs))


# ---- 帆布包 -------------------------------------------------------------------------------------------
THIGH = .65                                          # 包身几成跟着大腿走
RISE = 2.50                                          # 包带离身体多远，厘米：背带的外面是 2.0


class _Taut:
    """绷包带：原来的做法只离最近的一片布，遇到背带的边会钻到底下。绷好以后按离身体的高度再托一遍。"""

    def __init__(self, shell):
        self._s = shell

    def __getattr__(self, n):
        return getattr(self._s, n)

    def taut(self, ctrl, n, off, hold=.04, **kw):
        ctrl = np.array(ctrl, float)                                                     # 两条都往肩头挪一点：里面那条正好压在背带上，不挤着领子
        ctrl[:, 0] += np.sign(ctrl[:, 0]) * .004 * S.step(1.10, 1.28, ctrl[:, 2])
        P, N = self._s.taut(ctrl, n, off, hold, **kw)
        F, Q = S.Form(B.Body()), P * 100
        on = S.step(108, 113, Q[:, 2])[:, None]
        rise = RISE - .8 * S.step(8.6, 10.4, np.abs(Q[:, 0]))                            # 靠肩头那条底下只有衬衫，低一点
        for _ in range(14):                                                              # 肩上、胸口：离身体的高度一样，下面的衬衫、背带都压得住
            q = Q.copy()
            q[1:-1] = (Q[:-2] + 2 * Q[1:-1] + Q[2:]) / 4
            q = q + (F.put(q, np.maximum(F.at(q)[0], rise), 6) - q) * on
            Q = np.where(on > 0, q, Q)
        g = S.unit(F.at(Q)[1])
        N = S.unit(N * (1 - on) + g * on)
        for _ in range(3):
            N = S.unit(G.smooth(N, 1, False))
        return Q * .01, N


class _Hand:
    """借 gear.Tote 的做法，只换三样：正面画花、外侧那条带子是棕皮的、包身照裙子的坡度斜一点。"""

    def __init__(self, k, c):
        self._k, self._c = k, c

    def __getattr__(self, n):
        return getattr(self._k, n)

    def __setattr__(self, n, v):
        if n in ("_k", "_c", "_mix"):
            object.__setattr__(self, n, v)
        else:
            setattr(self._k, n, v)

    @property
    def shell(self):
        return _Taut(self._k.shell)

    def frame(self, at, z, up=(0, 0, 1), **kw):
        W = self._k.spot(at)
        goal = sum(w * self._k.fit.points(at, "mixamorig:" + n) for n, w in W.items())
        A, Sm = 0, 0                                                                 # 包身一份跟胯、一份跟大腿，两根骨头的缩放不一样，合起来反推
        for n, w in (("Hips", 1 - THIGH), ("RightUpLeg" if self._c.side < 0 else "LeftUpLeg", THIGH)):
            s, a, b_ = self._k.fit._affine("mixamorig:" + n)
            A, Sm = A + w * (b_ - a * s), Sm + w * s
        self._c.seen[:] = []
        object.__setattr__(self, "_mix", (A, Sm))
        return G.Frame((goal - A) / Sm, np.asarray(z, float) + [0, 0, self._c.tilt], up, W, Sm)

    def chain(self, name, parent, pts, **feel):
        """原来挂在胸椎上：她的腰比胯收得多，带子下半截会跟着腰收进裙子里，改挂胯骨。"""
        s, a, b_ = self._k.fit._affine("mixamorig:Hips")
        A, Sm = self._mix
        return self._k.chain(name, "Hips", [(A + np.asarray(p) * Sm - b_) / s + a for p in pts], **feel)

    def block(self, chart, F, out, prof, a, b, front, side, back=None, **kw):
        def face(p):
            front(p)
            flowers(p, self._c)
        c = self._c
        cover = lambda p: (p.fill("#5E3627"), p.line([(1.2, 0), (1.2, p.h)], .12, "#C79A58"), p.line([(0, p.h - 1.0), (p.w, p.h - 1.0)], .10, "#C79A58"))
        book = G.rrect(13.5, 20., .7) + [1.6, c.h / 2 - 7.6]                               # 包口露出一角书，设定图右侧面有
        self._k.block("book", F, book, [(2.0, .1), (2.1, 0), (3.7, 0), (3.8, .1)], 1, 2, cover, lambda p: p.fill("#EADCC6"), cover, **{q: v for q, v in kw.items() if q in ("sway", "ink")})
        out = G.rrect(c.w, c.h, 1.4, 2.6, 3, 5.6)                                          # 圆角要比倒角收进去的 1.2 大，不然角上的面翻过来，包面上冒出虚线
        return self._k.block(chart, F, out, prof, a, b, face, side, face, **kw)

    def ribbon(self, P, N, w, t, chart, paint, **kw):
        if not self._c.seen:                                                         # 先做的那条在外侧
            chart, paint = chart + ".skin", G.strap_paint("#7A5040", "#54342A", "#93685A", None, .16)
        self._c.seen.append(1)
        return self._k.ribbon(P, N, w, t, chart, paint, **kw)


def flowers(p, c):
    """包面上一枝印花：细枝、几片尖叶、两朵小菊和一串花苞，单色橙。"""
    W, H = c.w, c.h
    x, y = lambda q: W * (.5 + q * .5), lambda q: H * q
    leaf = lambda a, l, r, ang: p.lay(p.soft(p.poly([(a[0] + l * (t * np.cos(ang)) - s * r * np.sin(np.pi * t ** .8) * np.sin(ang), a[1] + l * t * np.sin(ang) + s * r * np.sin(np.pi * t ** .8) * np.cos(ang))
                                                     for s, ts in ((1, np.linspace(0, 1, 7)), (-1, np.linspace(1, 0, 7)[1:-1])) for t in ts])), c.print)
    stem = [(x(-.10), y(.08)), (x(-.06), y(.20)), (x(.04), y(.32)), (x(.02), y(.44))]
    p.line(stem, .22, c.print)
    side = [(x(-.02), y(.26)), (x(.18), y(.36)), (x(.30), y(.50)), (x(.38), y(.62))]
    p.line(side, .18, c.print)
    p.line([(x(-.07), y(.18)), (x(-.26), y(.24))], .16, c.print), p.line([(x(-.05), y(.21)), (x(.20), y(.20))], .16, c.print)
    for (a, r) in (((x(.0), y(.46)), 3.3), ((x(-.30), y(.26)), 2.5), ((x(.25), y(.19)), 2.0)):
        for i in range(9):
            t = 2 * np.pi * i / 9 + .3
            leaf((a[0] + .55 * np.cos(t), a[1] + .55 * np.sin(t)), r - .5, r * .17, t)
        p.lay(p.soft(p.disc(*a, .42)), c.print)
    for i, q in enumerate(np.linspace(.25, 1, 6)):                                   # 右边那枝的对生叶
        a = np.array([np.interp(q, np.linspace(0, 1, 4), [s[k] for s in side]) for k in (0, 1)])
        for s in (1, -1):
            leaf(a, 1.9 - .5 * q, .36, 1.0 + s * .85)
    leaf(side[-1], 1.7, .36, 1.1)
    for a, t in ((stem[0], 2.6), (stem[0], .5), (stem[1], 2.9), (stem[1], .1)):
        leaf(a, 2.0, .42, t)


@dataclass(frozen=True)
class Canvas(G.Tote):
    print: str = "#E27C3C"
    tilt: float = .16                                # 包面往上仰多少：搁在张开的裙摆上，不扎进去

    def make(self, k):
        object.__setattr__(self, "seen", [])
        super().make(_Hand(k, self))
        leg = "RightUpLeg" if self.side < 0 else "LeftUpLeg"
        for q in k.items["tote", False]:                                             # 迈步时大腿把裙子往前顶，包得跟着让开
            (ch, _), s = next((c, w) for c, w in q["sway"].items() if c[1] == 1)
            rest = 1 - sum(q["sway"].values())
            q["sway"][ch, 1] = s * (1 - THIGH)
            now = np.maximum(rest + THIGH * s, 1e-6)
            q["W"] = {leg: np.ones(len(s))} if "strap" not in q["chart"] else {**{n: w * rest / now for n, w in q["W"].items()}, leg: THIGH * s / now}


BAG = G.Style("claude_casual", (Canvas(-1, 25.5, 29., 6.2, .955, th=52., soft=True, main="#F2E9DF", deep="#CDB9AE", light="#FBF6F0", line="#A48A80", thread="#CDB9AE", inner="#A08A80", strap=2.5, apart=-.029),), loose=.02, shade="#CDBFD2")


def locks(w):
    """两鬓垂到胸前的长发挪到衣服外面。头发跟着头放大、衣服跟着躯干收窄，母版上看不出来，要在她自己的体型上量；
    整绺按高度一起往前挪，链子也跟着挪，发绺的形状不变。"""
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree

    import mesh
    import shape as SH
    fit = SH.Fit(stage.WHO["claude"].shape, B.Body())
    V, Q = mesh.join([(p.v, p.f) for p in w.parts if p.name in ("blouse", "casual_top", "casual_frill", "casual_skirt")])
    V = np.asarray(V, float)
    V = sum(k[:, None] * fit.points(V, "mixamorig:" + n) for n, k in SK.torso_w(V).items())
    tree = BVHTree.FromPolygons(V.tolist(), [[int(i) for i in q] for q in Q if np.abs(V[list(q), 0]).max() < .19 and V[list(q), 2].min() > .9])
    wall = lambda x, z: (lambda h: h[1] if h is not None else np.inf)(tree.ray_cast(Vector((x, -.6, z)), Vector((0, 1, 0)), .75)[0])
    S_, J0, J1 = fit._affine("mixamorig:Head")
    for i, p in enumerate(w.parts):
        side = [c for c in p.springs if c["name"].startswith("side_")]
        if not side:
            continue
        p = w.parts[i] = replace(p, v=np.array(p.v, float), springs=[dict(c) for c in p.springs])
        for c in p.springs:
            if not c["name"].startswith("side_"):
                continue
            on = np.sum([np.asarray(k) for k in c["w"].values()], 0) > .05
            v = fit.points(p.v, "mixamorig:Head")
            zs = np.arange(1.04, 1.47, .012)
            need = np.zeros(len(zs))
            for q in v[on & (v[:, 2] < 1.45)]:
                gap = q[1] - (wall(q[0], q[2]) - .010)
                if np.isfinite(gap):
                    k = np.abs(zs - q[2]) < .014
                    need[k] = np.maximum(need[k], gap)
            for _ in range(5):
                need = np.maximum(need, np.convolve(np.pad(need, 2, "edge"), np.ones(5) / 5, "valid"))
            need *= ramp(zs, 1.46, 1.38)
            go = lambda z: -np.interp(z, zs, need) / S_[1]
            p.v[on, 1] += go(v[on, 2])
            P = np.array(c["points"], float)
            P[:, 1] += go(fit.points(P, "mixamorig:Head")[:, 2])
            c["points"] = P
            print("鬓发往前挪", c["name"], round(float(need.max()) * 100, 1), "厘米", flush=True)
    return w


def carry(w, bag=BAG):
    """给 closet.outfit 凑好的一身挎上包。gear 的缓存只认自己的源码，这里的画改了要另开一格。"""
    import closet
    cast.SHAPE.setdefault("claude_casual", stage.WHO["claude"].shape)
    src = open(__file__, encoding="utf-8").read() + open(G.__file__, encoding="utf-8").read() + repr(bag)
    soft = [p for p in w.parts if p.name == "casual_frill"]                           # 荷叶边是软的，包带不绕着它鼓
    w.parts = [p for p in w.parts if p.name != "casual_frill"]
    G.wear(w, bag, f"{closet.CACHE}/gear_{hashlib.md5(src.encode()).hexdigest()[:14]}")
    w.parts += soft
    i, p = next((i, p) for i, p in enumerate(w.parts) if p.name == "gear_tote")
    w.parts[i] = replace(p, normals=flat_faces(p, S.unit(G.way(bag.items[0].th * bag.items[0].side) + [0, 0, bag.items[0].tilt])))
    return w


def flat_faces(p, out):
    """包的两个大面是平的：袋口往下坠，那一圈的法线被边上的小面拉歪，光一打就是一块三角形的影子。面上的点改用整面的法线。out 是包面朝哪边。"""
    N = np.array(p.normals if p.normals is not None else PT.normals(p.v, p.f), float)
    n = np.array([np.cross(p.v[f[2]] - p.v[f[0]], p.v[f[-1]] - p.v[f[1]]) if len(f) > 3 else np.cross(p.v[f[1]] - p.v[f[0]], p.v[f[2]] - p.v[f[0]]) for f in p.f])
    a = np.linalg.norm(n, axis=1)
    k = n / np.maximum(a, 1e-12)[:, None]
    for s in (1, -1):
        m = S.unit(n[(k @ out * s > .96) & (a > 5e-4)].sum(0))
        N[np.unique(np.concatenate([f for f, q in zip(p.f, k) if q @ m > .985]))] = m
    return N
