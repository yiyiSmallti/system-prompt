"""DeepSeek 的周末便服：当裙子穿的藏青超大连帽衫（胸前一整片鲸鱼肚皮）、小鲸鱼包、白过膝袜、厚底高帮鞋、脑后的白蝴蝶结、不戴帽子的头发和尾巴。

    closet.outfit(casual_deepseek=dict(st=Style("coat")))      # 一次出一件：coat hair bow tail shoes；hair_down 是不塞帽子、全散下来的头发
    gear.wear(w, BAG, texdir)                                  # 包贴着穿好的衣服量，最后做

衣身是 jackets.py 的套头款换版型：下摆放到膝盖上面一掌，尾巴从后腰一道缝了边的口子里出来，垂在布外面。
jackets、whale、cut_deepseek_battle 的表都是模块里的全局量，这里直接换掉：closet 每件衣服单开一个进程做，不会带到别人身上。
"""
import os
from dataclasses import dataclass, replace

import numpy as np

import footwear
import gear
import who_deepseek
from parts import Mat, Part

NAVY, NAVY_D, NAVY_L, WHITE, BLUE, BLUE_D, BLUE_L = "#3A3F69", "#282B50", "#4A5080", "#FBFAFE", "#5A74B8", "#425A9C", "#8FA9E2"
INK = "#1D2145"


@dataclass(frozen=True)
class Style:
    piece: str = "coat"
    bottom: float = 62.0                 # 连帽衫下摆离地，厘米（母版）
    hem: float = 6.6


rgb = lambda h: np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)], float) / 255
unit = lambda v: v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


def step(x, a=0., b=1.):
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


# ---- 连帽衫 --------------------------------------------------------------------------------------------
# 帽子放在背后，敞着口，头发塞在里面：帽口离后颈远，和领缝差不多高
HOOD = (
    (0.0, ((.0, -.5, .1), (.3, -.35, .2), (.8, -.5, .4), (1.5, -.7, .6), (2.0, -.30, .6), (1.95, .4, .5), (1.35, 1.0, .3), (.5, 1.1, .15), (.0, .55, 0), (.15, .1, -.2), (.4, .0, -.4))),
    (0.2, ((.0, -.5, 0), (.7, .1, 0), (1.6, -.3, 0), (3.1, -1.1, 0), (4.0, -.3, 0), (4.0, 1.0, 0), (2.9, 2.1, 0), (1.3, 2.3, 0), (.5, 1.5, 0), (.8, .8, 0), (1.4, .5, 0))),
    (0.45, ((.0, -.4, 0), (1.0, .0, 0), (2.4, -.5, 0), (4.6, -1.6, 0), (6.0, -.9, 0), (6.2, .8, 0), (5.0, 2.0, 0), (3.2, 2.1, 0), (2.1, 1.4, 0), (2.3, .7, 0), (3.0, .3, 0))),
    (0.72, ((.0, -.4, 0), (1.3, -3.4, 0), (2.1, -8.4, 0), (3.4, -12.6, 0), (6.2, -11.4, 0), (8.6, -6.2, 0), (8.3, -.8, 0), (6.9, .9, 0), (5.7, .0, 0), (5.3, -3.6, 0), (5.2, -7.0, 0))),
    (1.0, ((.0, -.4, 0), (1.3, -5.0, 0), (1.6, -11.5, 0), (2.2, -17.0, 0), (4.8, -17.2, 0), (8.4, -11.2, 0), (9.0, -4.2, 0), (7.9, -.2, 0), (6.6, -.8, 0), (6.0, -5.2, 0), (5.4, -10.4, 0))))


def _jackets(st):
    import jackets as J
    J.HOOD, J.CORD, J.TEX = HOOD, (130.5, 111.5), 2048
    if not hasattr(J.K, "_rib"):
        J.K._rib = J.K.rib

        def rib(a, b, p):                                                      # 设定图里下摆是平平一条宽边，只有袖口看得出罗纹
            v, gap = J.K._rib(a, b, p)
            k = .10 if np.ptp(a) > 34 else .75
            return .35 + (v - .35) * k, gap * k
        J.K.rib = rib
    cut = replace(J.ALT["band_bass"], bottom=st.bottom, hem=st.hem, wide=1.3, bulk=.3, flare=2.2, blouse=1.5, drop=1.0, arm=1.5, puff=2.6, end=47.4, cuff=6.2, spread=27.0, fall=1.08, fold=.85, kangaroo=False,
                  edge=((78, .4), (120, .4), (126, 2.2), (131.4, .4)), main=NAVY, deep=NAVY_D, inside="#2B2F56", cord_c="#FAF8FC", metal="#F2F0F8", shade="#B9BADC", ink=INK)
    return J, cut


# 鲸鱼肚皮，在设定图正面的裁图上点的（像素）：外沿、五道褶线、左下的小鳍；下沿一瓣一瓣鼓出来
BELLY = ((400, 415), (465, 398), (530, 395), (620, 410), (690, 470), (720, 560), (724, 680), (712, 800), (704, 950), (704, 1100), (690, 1240), (672, 1284), (655, 1272), (625, 1300), (592, 1284), (560, 1305), (520, 1300), (485, 1268), (430, 1290), (390, 1272),
         (350, 1230), (300, 1175), (262, 1090), (243, 980), (248, 850), (275, 748), (256, 660), (260, 560), (300, 475), (350, 435))
PLEATS = (((385, 480), (340, 570), (300, 680), (275, 750)), ((452, 500), (400, 640), (352, 790), (330, 960), (332, 1110), (350, 1232)), ((533, 397), (542, 500), (512, 660), (463, 850), (445, 1020), (460, 1170), (486, 1272)),
          ((625, 470), (606, 600), (578, 800), (560, 1000), (572, 1180), (593, 1288)), ((686, 480), (682, 620), (652, 820), (626, 1050), (636, 1190), (656, 1276)))
FLIPPER = ((240, 985), (205, 1040), (184, 1105), (196, 1170), (232, 1196), (258, 1140), (263, 1060), (252, 1005))
AT = lambda q: (np.asarray(q, float) - [512, 0]) * [.0438, -.0438] + [0, 135.6]      # 像素 -> (横, 高) 厘米
TOP, LOW = 118.4, 78.4                                                               # 图里肚皮的上下沿；下摆放长了，整片跟着拉长


def _fronts(J, cut):
    """前片在 jackets 的贴图上是左右共用半张：这里另开一张，两半并排，图案才能不对称。返回 (那一格, 半宽, 高, 一厘米几像素)。"""
    cell = J.cells_of(cut)["front"]
    w, h = (np.array(cell.size) - 10) / cell.k
    return cell, cell.lo[0] + w + .3, cell.lo[1], h, 2040 / (h + .6)


def _seam(J, cut):
    """前片纸样上中线那条边不是直的：胸口鼓出来的地方往外弯。返回 (按高度取弯了多少, 把横坐标扳直, 反过来)。"""
    g, net, *_ = J.design(cut, 1)
    q = np.array([net.uv["front"][int(i)] for i in g.body[:J.KN + 1, J.J]])
    q = q[np.argsort(q[:, 1])]
    off = lambda b: np.interp(b, q[:, 1], q[:, 0])
    fade = lambda a: 1 - step(a, 0, 13)

    def back(a, b):
        x = a
        for _ in range(12):
            x = a + off(b) * fade(x)
        return x
    return off, lambda a, b: a - off(b) * fade(a), back


def _where(J, cut, uv):
    """贴图坐标落在哪一格。"""
    px, out = uv * J.DRAW, {}
    px[:, 1] = J.DRAW - px[:, 1]
    for k, c in J.cells_of(cut).items():
        w, h = c.size[::-1] if c.turn else c.size
        out[k] = (px[:, 0] > c.x) & (px[:, 0] < c.x + w) & (px[:, 1] > c.y) & (px[:, 1] < c.y + h)
    return px, out


def _pattern(c, px):
    """Cell.px 反过来：像素 -> 纸样厘米。"""
    u, v = px[:, 0] - c.x, px[:, 1] - c.y
    if c.turn:
        u, v = v, c.size[1] - u
    return np.stack([(u - 5) / c.k, (c.size[1] - v - 5) / c.k], -1) + c.lo


def _take(p, name, mat, keep, uv=None):
    """拆出几块面，另成一件。"""
    f = [q for q, k in zip(p.f, keep) if k]
    ids = np.unique(np.concatenate(f))
    at = np.full(len(p.v), -1)
    at[ids] = np.arange(len(ids))
    get = lambda a: None if a is None else np.asarray(a)[ids]
    return replace(p, name=name, mat=mat, v=p.v[ids], f=[[int(at[i]) for i in q] for q in f], uv=(p.uv if uv is None else uv)[ids], normals=get(p.normals), thin=get(p.thin), bones={k: w[ids] for k, w in p.bones.items()},
                   springs=[dict(c, w={i: w[ids] for i, w in c["w"].items()}) for c in p.springs])


LEVELS = (.90, .81, .715)                # 下摆的十二条链：根、两个关节，梢在下摆


def _hem(st, p, section):
    """下摆当裙子动：十二条链，正对大腿的地方再分一点给大腿骨。section(角度比例, 高) 给出布在哪。"""
    from types import SimpleNamespace

    import skirt
    s = SimpleNamespace(waist=(LEVELS[0],), at=lambda j: np.array(LEVELS[1:]), joints=None, thigh=skirt.Style().thigh * .9, thigh_z=(.86, .72))
    low = (p.v[:, 2] < LEVELS[0]) & (np.abs(p.v[:, 0]) < .40)
    t, z = np.arctan2(p.v[:, 0], -(p.v[:, 1] - .01)) / (2 * np.pi) % 1, np.where(low, p.v[:, 2], 9.)
    _, W = skirt.chain_weights(t, z, s)
    L, R = skirt.thigh_share(t, z, s)
    keep = 1 - L - R
    bones = {k: np.where(low, 0, w) for k, w in p.bones.items()}
    hips = skirt.chain_weights(t, z, s)[0]
    for k, w in (("Hips", hips * keep), ("LeftUpLeg", L), ("RightUpLeg", R)):
        bones[k] = bones.get(k, np.zeros(len(t))) + np.where(low, w, 0)
    sp = []
    for j in range(12):
        c = abs(np.cos(2 * np.pi * j / 12))
        pts = [tuple(float(q) for q in section(j / 12, z)) for z in (*LEVELS, st.bottom / 100 + .004)]
        sp.append(dict(name=f"skirt{j:02d}", parent="Hips", points=pts, w={i: np.where(low, W[:, j, i] * keep, 0) for i in range(3)},
                       feel=dict(kind="skirt", stiff=.62, drag=.50, gravity=.32, radius=round(.030 - .010 * c, 3), limit=42)))
    return replace(p, bones=bones, springs=sp)


SHEET = {"fin": (0, .5, .25, .5), "slot": (.25, .5, .25, .5)}      # 鳍和尾巴口子的贴图另有一小张：u0 v0 宽 高


def coat(st):
    import whale
    J, cut = _jackets(st)
    p, cords = J.build(st=cut)
    g, net, P, T, W = J.design(cut, 1)
    px, where = _where(J, cut, p.uv.copy())
    cell, amax, b0, h, k = _fronts(J, cut)
    # 前片换贴图坐标：左右两半在新图上并排
    q = _pattern(cell, px)
    q[:, 0] = _seam(J, cut)[1](q[:, 0], q[:, 1])
    half = np.zeros(len(p.v), bool)                                        # 前半截点是左边，后半截是右边
    first = max(i for f in p.f[:len(p.f) // 2] for i in f) + 1
    half[:first] = True
    side = np.where(half, 1., -1.)
    front = where["front"]
    uv = p.uv.copy()
    uv[front] = np.stack([((q[:, 0] * side + amax) * k + 4) / 2048, ((q[:, 1] - b0) * k + 4) / 2048], -1)[front]

    def section(t, z):
        a = 2 * np.pi * t
        v = p.v[(np.abs(p.v[:, 2] - max(z, st.bottom / 100 + .004)) < .018) & (np.abs(p.v[:, 0]) < .40) & (p.thin > 0)]
        d = np.array([np.sin(a), -np.cos(a)])
        r = v[:, :2] - [0, .01]
        near = (r @ d) / np.maximum(np.linalg.norm(r, axis=1), 1e-9) > .97
        return (*(np.array([0, .01]) + d * (r[near] @ d).max()), z)
    p = _hem(st, replace(p, ink_color=INK), section)
    fr = np.array([front[f].all() for f in p.f])
    col = np.array([where["collar"][f].all() for f in p.f])
    out = [_take(p, "casual_front", "casual_front", fr, uv), _take(p, "casual_collar", "casual_coat", col), _take(p, "casual_coat", "casual_coat", ~fr & ~col),
           replace(cords, name="casual_cord", mat="casual_coat", ink_color=INK)]
    out.append(bits(st, whale, J, P, W, out))
    return out


def back_y(X, z):
    """后中的布在 z 高处多深，厘米。"""
    c = X[(np.abs(X[:, 0]) < 1.5) & (X[:, 1] > 5)]
    return float(np.interp(z, *(lambda o: (c[o, 2], c[o, 1]))(np.argsort(c[:, 2]))))


SLOT = 84.5                              # 尾巴的口子离地多高


def bits(st, whale, J, P, W, parts):
    """帽子上两片鳍、下摆两侧两片尾鳍、尾巴口子的包边。先按站姿摆，再跟最近的布倒回 T 姿。"""
    from scipy.spatial import cKDTree
    import cardigan as K
    tree = cKDTree(P)
    V, F, U, B, S = [], [], [], {}, {}
    n0 = 0

    def add(Q, center, w, cell, mirror=True, su=None):
        """Q (行, 列, 3) 厘米，第一列和最后一列是同一条。w 是整片的权重 (骨,)。"""
        nonlocal n0
        m, n, _ = Q.shape
        q = K.unpose(Q.reshape(-1, 3), np.tile(w, (m * n, 1))) if w is not None else Q.reshape(-1, 3)
        c = K.unpose(np.broadcast_to(center, Q.shape).reshape(-1, 3), np.tile(w, (m * n, 1))) if w is not None else np.broadcast_to(center, Q.shape).reshape(-1, 3)
        idx = np.arange(m * n).reshape(m, n)
        f = np.stack([idx[:-1, :-1], idx[1:, :-1], idx[1:, 1:], idx[:-1, 1:]], -1).reshape(-1, 4)
        d = np.cross(q[f[:, 2]] - q[f[:, 0]], q[f[:, 3]] - q[f[:, 1]])
        if (d * (q[f].mean(1) - c[f].mean(1))).sum() < 0:
            f = f[:, ::-1]
        x, y, a, b = SHEET[cell]
        u, v = np.meshgrid(np.linspace(0, 1, n), np.linspace(0, 1, m))
        for s in (1, -1) if mirror else (1,):
            V.append(q * [s, 1, 1] * .01), U.append(np.stack([x + (.03 + .94 * u.ravel()) * a, y + (.03 + .94 * v.ravel()) * b], -1))
            for g in f if s > 0 else f[:, ::-1]:
                g = [int(i) for i in g]
                g = [i for j, i in enumerate(g) if np.abs(q[i] - q[g[j - 1]]).max() > 1e-6]
                if len(g) > 2:
                    F.append([i + n0 for i in g])
            for i, bone in enumerate(K.BONES if w is not None else ("Hips",)):
                a_ = float(w[i]) if w is not None else 1.
                if a_ > 1e-4:
                    B.setdefault(bone if s > 0 else K.other(bone), []).append((n0, m * n, a_))
            n0 += m * n
    near = lambda p: W[tree.query(p, 12)[1]].mean(0)
    # 帽子的鳍：从帽兜两个下角挂下来，朝后外侧
    y = lambda x, z: P[(np.abs(P[:, 0] - x) < 2.2) & (np.abs(P[:, 2] - z) < 2.2), 1].max()
    C = np.array([[8.6, y(8.6, 125) - .6, 126.5], [11.6, y(11.0, 122) + .5, 122.4], [14.2, y(13.0, 118) + 1.0, 117.6], [15.8, y(14.0, 114) + 1.3, 112.2]])
    Q, c = whale.leaf(C, ((0, 0), (.10, 2.2), (.32, 3.7), (.58, 3.5), (.82, 2.0), (.94, .75), (1, 0)), .75, unit(np.array([.10, .97, .16])), m=15, n=12)
    add(Q, c, near(C[0]), "fin")
    # 下摆的尾鳍：从罗纹里面出来，往后外侧垂；跟着侧后方那条下摆链走，权重和它旁边的布一样
    a4 = next(np.array(s["points"][-1]) * 100 for s in parts[0].springs if s["name"] == "skirt04")      # 左侧后方 120 度那条链的梢
    C = np.array([a4 + [-1.8, -1.4, 3.0], a4 + [1.0, .6, -.5], a4 + [4.0, 3.0, -5.0], a4 + [6.8, 5.6, -10.6]])
    Q, c = whale.leaf(C, ((0, 0), (.10, 3.0), (.32, 4.5), (.58, 3.7), (.82, 1.7), (.94, .55), (1, 0)), .8, unit(np.array([.35, -.90, .25])), m=15, n=12)
    fin0 = n0
    add(Q, c, None, "fin")
    S["fin"] = (fin0, Q.shape[0] * Q.shape[1])
    # 尾巴的口子：一圈鼓起来的包边，里面一片深色
    X = parts[2].v[parts[2].thin > 0] * 100
    a = np.linspace(0, 2 * np.pi, 25)
    a[-1] = 0
    rim = np.stack([2.9 * np.sin(a), 0 * a, SLOT + 3.5 * np.cos(a)], -1)
    rim[:, 1] = [back_y(X, q) - .012 * x * x for x, q in zip(rim[:, 0], rim[:, 2])]
    mid = np.array([0, back_y(X, SLOT), SLOT])
    N = unit(np.array([0, 1, 0]) + 0 * rim)
    O = unit(rim - mid)
    t = np.linspace(0, 2 * np.pi, 8)
    t[-1] = 0
    ring = rim[:, None] + O[:, None] * (np.cos(t) * .52)[None, :, None] + N[:, None] * (np.sin(t) * .42 + .12)[None, :, None]
    ring[-1] = ring[0]
    hip = np.eye(len(K.BONES))[K.BONES.index("Hips")]
    add(ring.transpose(1, 0, 2), np.broadcast_to(rim[None], (8, 25, 3)), hip, "slot", mirror=False)
    disc = np.stack([rim + [0, .22, 0], np.tile(mid + [0, .5, 0], (25, 1))])
    add(disc, mid - [0, 5, 0], hip, "slot", mirror=False)
    V, U = np.concatenate(V), np.concatenate(U)
    bones = {}
    for bone, q in B.items():
        w = np.zeros(n0)
        for o, m, a_ in q:
            w[o:o + m] = a_
        bones[bone] = w
    # 下摆的鳍交给链
    o, m = S["fin"]
    sp = []
    for j, s_ in ((4, 0), (8, 1)):
        ch = next(c for c in parts[0].springs if c["name"] == f"skirt{j:02d}")
        w = np.zeros(n0)
        w[o + s_ * m:o + (s_ + 1) * m] = 1
        sp.append(dict(ch, w={2: w}))
    return Part("casual_bits", V, F, "casual_bits", U, .0011, INK, bones=bones, springs=sp)


def paint_bits(path, n=1024):
    from PIL import Image
    y, x = np.mgrid[0:n, 0:n]
    u, v = (x + .5) / n, 1 - (y + .5) / n
    im = np.ones((n, n, 3)) * rgb(BLUE)

    def lay(m, c):
        im[:] = im + (rgb(c) - im) * np.clip(m, 0, 1)[..., None]
    x0, y0, w, h = SHEET["fin"]
    a, b = ((u - x0) / w - .03) / .94, ((v - y0) / h - .03) / .94
    on = (u < .25) & (v > .5)
    e = np.minimum(np.minimum(np.abs(a), np.abs(a - 1)), np.abs(a - .5))        # 离两条边多远
    lay(on * step(b, .55, .0) * .85, BLUE_D)
    lay(on * step(np.abs(np.abs(a % .5 - .25) - .10), .016, .008) * step(b, .12, .3) * step(b, .92, .7) * .5, BLUE_D)      # 两道软骨纹
    lay(on * step(e, .036, .022), BLUE_L)
    slot = (u > .25) & (u < .5) & (v > .5)
    lay(slot * 1., NAVY_L)
    Image.fromarray((np.clip(im, 0, 1) * 255 + .5).astype("u1")).save(path)
    return path


def paint_coat(st, texdir):
    """衣身：jackets 自己画；前片另画一张，把折影搬过来，再把肚皮、星星、圆眼睛画上去。"""
    from PIL import Image, ImageDraw
    from scipy.ndimage import map_coordinates
    import mesh
    J, cut = _jackets(st)
    base = J.mats(texdir, cut)["jacket"]
    old = np.asarray(Image.open(base.image).convert("RGB"), float) / 255
    cell, amax, b0, h, k = _fronts(J, cut)
    n = 2048
    y, x = np.mgrid[0:n, 0:n]
    A, B_ = (x + .5 - 4) / k - amax, (n - y - .5 - 4) / k + b0
    a_ = _seam(J, cut)[2](np.abs(A), B_)
    q = cell.px(np.stack([np.clip(a_, cell.lo[0], amax - .3).ravel(), np.clip(B_, b0, b0 + h).ravel()], -1)) * old.shape[0] / J.DRAW - .5
    im = np.stack([map_coordinates(old[..., c], [q[:, 1], q[:, 0]], order=1, mode="nearest").reshape(n, n) for c in range(3)], -1)
    z0 = st.bottom + st.hem
    low = z0 + 2.6                                                                     # 肚皮的下沿离罗纹这么远
    wide = 1.10

    def at(q, m=0):
        X = AT(q)
        X[:, 1] = np.where(X[:, 1] < TOP, low + (X[:, 1] - LOW) * (TOP - low) / (TOP - LOW), X[:, 1])
        X[:, 0] *= wide
        if m:
            X = mesh.catmull(np.concatenate([X, np.zeros((len(X), 1))], 1), m)[:, :2]
        return X

    def mask(draw):
        s = 2
        w = Image.new("L", (n * s, n * s), 0)
        d = ImageDraw.Draw(w)
        to = lambda X: [tuple(p) for p in np.stack([(X[:, 0] + amax) * k + 4, n - ((X[:, 1] - z0 - b0) * k + 4)], -1) * s]
        draw(d, to, k * s)
        return np.asarray(w.resize((n, n), Image.BOX), float) / 255
    fill = lambda pts: mask(lambda d, to, k_: d.polygon(to(pts), fill=255))
    line = lambda ls, w: mask(lambda d, to, k_: [d.line(to(c), fill=255, width=int(w * k_), joint="curve") for c in ls])
    loop = lambda q, m: at(list(q) + [q[0]], m)
    belly = np.maximum(fill(loop(BELLY, 500)), fill(loop(FLIPPER, 160)))
    L = im @ np.array([.3, .5, .2]) / (rgb(NAVY) @ [.3, .5, .2])
    white = rgb("#C3C6E2") + (rgb(WHITE) - rgb("#C3C6E2")) * step(L, .66, .97)[..., None]
    pleats = [at(c, 90) for c in PLEATS]
    soft = line([c + [.42, 0] for c in pleats], .75)                                    # 每道褶线右边一条淡影
    white = white + (rgb("#DEDFF0") - white) * (.8 * soft)[..., None]
    im = im + (white - im) * belly[..., None]
    ink = np.maximum(line(pleats, .20) * belly, 0)
    im = im + (rgb("#343A66") - im) * ink[..., None]
    t = np.linspace(0, 2 * np.pi, 60)
    dots = [np.stack([8.9 * wide + 1.12 * np.cos(t), 117.6 + 1.45 * np.sin(t)], -1)]
    for cx in (-1.4, 3.1):
        a = np.linspace(0, 2 * np.pi, 41)
        r = .30 + .42 * np.abs(np.cos(2 * a)) ** 3
        dots.append(np.stack([cx + r * np.cos(a), 120.2 + r * np.sin(a)], -1))
    for d in dots:
        im = im + (rgb(WHITE) - im) * fill(d)[..., None]
    path = texdir + "/casual_front.png"
    Image.fromarray((np.clip(im, 0, 1) * 255 + .5).astype("u1")).save(path)
    return {"casual_coat": base, "casual_front": replace(base, image=path), "casual_bits": Mat("#FFFFFF", cut.shade, paint_bits(texdir + "/casual_bits.png"))}


# ---- 尾巴 ----------------------------------------------------------------------------------------------
# 从后腰的口子出来，搭在连帽衫外面垂到下摆，再往后鼓出去；尾叶落在脚后面。每行：高、半宽、半厚、离布多远（下摆以上）
ABOVE = ((86.4, 1.7, 1.1, -2.6), (85.4, 2.1, 1.6, -.9), (82.8, 2.35, 2.1, .1), (78.0, 2.4, 2.3, .3), (72.0, 2.35, 2.4, .3), (66.0, 2.3, 2.6, .3), (61.0, 2.35, 2.9, .3))
BELOW = ((54.0, 2.4, 3.4, .9), (46.0, 2.45, 3.6, 2.6), (39.0, 2.45, 3.4, 4.6), (33.0, 2.35, 2.9, 6.1), (28.0, 2.2, 2.4, 6.9), (24.5, 2.1, 2.0, 7.1))      # 最后一列：比下摆那儿再往后多少


def _tail(st):
    import whale
    J, cut = _jackets(st)
    _, _, P, _, _ = J.design(cut, 1)
    y = [back_y(P, max(z, st.bottom + 1)) + h + d for z, _, h, d in ABOVE]
    y[2:] = np.maximum.accumulate(y[2:])
    stem = np.array([[a, z, x, h] for a, (z, x, h, _) in zip(y, ABOVE)] + [[y[-1] + d, z, x, h] for z, x, h, d in BELOW])
    fluke, t = whale.FLUKE.copy(), np.radians(38)                                      # 尾叶往后下方斜，从背后看得见它的面
    fluke[:, 0] = (20.6, 21.0, 21.7, 22.5, 23.3, 24.0, 24.5)                           # 正中收短，两瓣往下鼓：后缘当中是设定图里那个尖缺口
    fluke[:, 3] = (18.6, 16.6, 15.2, 15.4, 18.6, 24.6, 32.0)                           # 前沿往外就往下斜，两瓣是长的，不是圆的
    fluke[:, 5] = (0, .3, .9, 1.9, 3.2, 4.6, 5.8)
    for i, j in ((0, 1), (3, 4)):
        a, b = fluke[:, i] - 20.6, fluke[:, j] - 23.0
        fluke[:, i], fluke[:, j] = stem[-1, 0] + a * np.cos(t) + b * np.sin(t), stem[-1, 1] - .8 + b * np.cos(t) - a * np.sin(t)
    whale.FORM["casual"] = (stem, fluke, 2.6, (.55, .12, 1.3))
    return whale, whale.Style(wear=("tail",), tail=whale.Tail(form="casual", main=NAVY, light="#555C90", deep=NAVY_D, shade="#B4B3D6"))


# ---- 头发 ----------------------------------------------------------------------------------------------
# 发色：离下巴多高（厘米）决定用哪一套，从墨线到高光各六档，照设定图量的
CROWN = ("#1D2452", "#2C3873", "#3D4D92", "#4E66AE", "#708CCE", "#B8CEF1")
ENDS = ("#27508F", "#3C76BE", "#5597DA", "#76B8EC", "#A2D8F8", "#E2F5FF")
FACE_END = ("#3A4582", "#5563A0", "#7180B6", "#8A98C8", "#A9B5DC", "#D5DDF4")      # 刘海梢上发灰发紫


def _grade(img, z, key):
    """一片发片重新上色：每一行自己的明暗留着，颜色按高度换。"""
    from scipy.ndimage import distance_transform_edt, gaussian_filter1d
    c, a = np.array(img[..., :3], float), img[..., 3]
    bad = (c.max(-1) < .20) & (a > .2)                                                # 拆图时留下的发箍黑边
    if bad.any() and not bad.all():
        i = distance_transform_edt(bad | (a < .2), return_distances=False, return_indices=True)
        c[bad] = c[tuple(k[bad] for k in i)]
    L, w = c @ [.25, .55, .20], np.clip(a, 1e-4, 1)
    mean = gaussian_filter1d((L * w).sum(1), 40, mode="nearest") / gaussian_filter1d(w.sum(1), 40, mode="nearest")
    x = np.clip(.47 + (L - mean[:, None]) * 1.75, 0, 1)
    ramp = lambda q: np.stack([np.interp(x, (0, .22, .42, .56, .76, 1), [rgb(k)[i] for k in q]) for i in range(3)], -1)
    if key.startswith(("side", "drop", "under")):
        t, end = step(z, 3, -9), ENDS
    elif key.startswith(("front", "veil")):
        t, end = step(z, 12.5, 4.5) * .85, FACE_END
    else:
        t, end = step(z, -10, -46), ENDS
    out = ramp(CROWN)
    out += (ramp(end) - out) * t[:, None, None]
    return np.concatenate([out, a[..., None]], -1).astype(np.float32)


def _outside(p):
    """收拢到发旋的那几片有的折过去、背朝外，露出黑的描边壳子（战斗服那儿有发箍盖着）：翻回来。"""
    if p.name not in ("battle_hair_front", "battle_hair_long"):
        return p
    f, mid = [], np.array([0, .025, 1.409 + .12])
    for q in p.f:
        v = p.v[q]
        c, n = v.mean(0) - mid, np.cross(v[2] - v[0], v[-1] - v[1] if len(q) > 3 else v[2] - v[1])
        f.append(q[::-1] if v[:, 2].mean() > 1.409 + .13 and n @ c < -.25 * np.linalg.norm(n) * np.linalg.norm(c) else q)
    return replace(p, f=f)


def _tips(img, n, deep, seed, short=0.):
    """把一片发片的下沿剪成 n 绺长短不一、往一边弯的尖，新剪的边补墨线。deep、short 是占整片高的几成：尖有多深、整体先截掉多少。"""
    from scipy.ndimage import distance_transform_edt, label
    h, w = img.shape[:2]
    rng = np.random.default_rng(seed)
    y, x = np.mgrid[0:h, 0:w].astype(float)
    t = ((1 - short) * h - y) / (deep * h)                                             # 0 是最低的尖，1 是岔口最深处
    u = x / w * n + .30 * np.sin(x / w * 17 + seed) + .75 * np.sin(x / w * 5 + 2 * seed) * np.clip(1 - t, 0, 1.3) ** 2
    i = np.clip(np.floor(u).astype(int) + 2, 0, n + 4)
    up, long_ = rng.uniform(0, .45, n + 5)[i], rng.uniform(.5, 1, n + 5)[i]
    q = np.clip((t - up) / (long_ * (1 - up)), 0, 1)
    keep = (np.abs(u % 1 - .5) * 2 < q ** .62) | (q >= 1)
    a = img[..., 3] * keep
    lab, _ = label(a > .35)                                                            # 剪断了悬在空中的碎末不要
    size = np.bincount(lab.ravel())
    a = a * ((lab > 0) & (size[lab] > .02 * size[1:].max()))
    far = distance_transform_edt(keep)
    out = img.copy()
    out[..., :3] += (rgb(ENDS[0]) - img[..., :3]) * (np.clip(3.4 - far, 0, 1) * keep)[..., None]
    out[..., 3] = a * np.clip(far / 1.5, 0, 1)
    return out


def _hair(down=False):
    """借战斗服那套不戴帽子的头发（也是半扎、后脑勺一只白蝴蝶结）：发箍底下那道缝补上，背后那层收窄、塞进放下来的帽子里，胸前两绺搭在帽领外面，换成这一身的颜色。
    down：没有帽子要塞，背后那层原样散着（夏季校服）。"""
    import cut_deepseek_battle as C
    if getattr(C, "_casual", False):
        return C
    from scipy.interpolate import PchipInterpolator
    from scipy.ndimage import label
    import art_deepseek as A2
    import hair as HR
    chains, wings, fringe, veil, curls, drops, Atlas = C.chains, C.wings, C.fringe, C.veil, C.curls, C.drops, C.LK.Atlas
    rows = {}

    def noted(ms):
        for m in ms if isinstance(ms, list) else [ms]:
            rows[m["key"]] = np.polyfit(m["xv"][:, 1], m["v"][:, 2], 1)
        return ms

    def warp(v):
        if down:
            return v
        f = step(v[:, 2], 3.0, -6.5)
        v = v.copy()
        v[:, 0] *= 1 - .44 * f
        v[:, 1] += (5.4 + .25 * np.clip(-6 - v[:, 2], 0, 9)) * f
        return v

    def mane(side):
        n = 400
        z = C.levels(n, C.TOP, C.HEM, .25)
        more = 2.6 * step(z, 3, 7)                                                    # 前沿往刘海底下多伸一截：没有发箍盖着那道缝了
        more = more + (0 if down else 4.2) * step(z, 3.5, 0)                                           # 耳朵后面到帽领这一截往前盖，侧面看脖子藏在头发里
        u1 = C.gaussian_filter1d(C.cut_at(z, C.edge(z) + .25 + more, False), 3, mode="nearest")
        T = np.linspace(0, 1, n + 1)

        def grid(s, t):
            h, a = np.interp(t, T, z), np.interp(t, T, u1)
            d = C.ring(h, a * s, -.10)[1]
            x, d = C.ring(h, a * s, -.10 - .42 * step(d - C.edge(h), -.9, .3) * step(h, 2, 6))
            G = np.stack([side * x, d, h], -1)
            return C.WHORL + (G - C.WHORL) * np.clip(t * 40, 0, 1)[:, None]

        def fold(P):                                                                  # 画里那儿是发箍：拿它后面的头发折过来用
            lim = C.edge(P[:, 2]) - 1.0
            return np.stack([P[:, 0], np.where((P[:, 1] > lim) & (P[:, 2] > 2), 2 * lim - P[:, 1], P[:, 1]), P[:, 2]], -1)
        A = C.ART
        m = C.PJ.band(grid, [(A.TIER_L if side > 0 else A.TIER_R, None, 1.0, fold), (A.TIER_B, None, 1.0, fold)], "mane_l" if side > 0 else "mane_r", rows=40, cols=22, size=(1000, 1900), comb=.09, layer="long")
        noted(m)
        v = warp(m["v"])
        keep = [f for f in m["f"] if down or v[f, 2].mean() > -11]
        used = np.unique(np.concatenate(keep))
        new = np.cumsum(np.isin(np.arange(len(v)), used)) - 1
        n = len(v)
        return {**{k: (a[used] if isinstance(a, np.ndarray) and len(a) == n else a) for k, a in m.items()}, "v": v[used], "f": [[int(new[i]) for i in f] for f in keep]}

    def hung(c):
        out = chains(c)
        for s, sd in ((1, "l"), (-1, "r")):
            if not down:
                out["hair_c_" + sd] = np.array([[s * 4.5, -14.0, z] for z in (2, -4, -10)])
            z = np.linspace(2, -72, 7)                                                 # 两蓬接长了，链子也接长
            x, d = C.pivots(z)["hair_s"]
            out["hair_s_" + sd] = np.stack([s * x, d, z], -1)
        return out

    class Sheet(Atlas):
        def add(self, key, img, *a, **k):
            if key in rows:
                img = _grade(img, np.polyval(rows[key], np.linspace(0, 1, len(img))), key)
            if key.startswith("wing"):                                                # 两蓬的下沿在画里没画完，一刀切平了：剪成一绺绺弯着的尖，底下另有画完的发梢接着
                img = _tips(img, 11, .24, 1 + key.endswith("r"))
            if key.startswith("drop"):                                                # 侧面这片也是切平的，下半截还会戳进帽领
                img = _tips(img, 3, .30, 3, .20)
            return super().add(key, img, *a, **k)
    def card(key, art, name, hor, zs, dz, lay, rows=9, cols=4, res=18):
        """一片画完整了的发梢，正反两面都有。hor 是在画里横着从哪到哪（带方向），zs 是上下，lay(横, 高) 给出摆在哪。"""
        r = np.asarray(art.view.r, float)
        h, z = np.linspace(*hor, int(res * abs(hor[1] - hor[0]))), np.linspace(*zs, int(res * (zs[0] - zs[1])))
        q = art.px((h[None, :, None] * r + z[:, None, None] * np.array([0, 0, 1.])).reshape(-1, 3))
        img, al, _ = art.cut(name, inset=0, line=0)
        crop = np.concatenate([art.take(q, img), art.take(q, al)], -1).reshape(len(z), len(h), 4).astype(np.float32)
        # 上沿收进蓬里：中间高、两边低，再剪成几个朝上的弯尖，不露一刀切的直边
        crop = _tips(crop[::-1], 5, .22, len(key) + ord(key[8]), 0.)[::-1].copy()
        mid = (crop[..., 3] * np.arange(len(h))).sum() / crop[..., 3].sum()
        x, dn = (np.arange(len(h)) - mid)[None] / res, (zs[0] - z)[:, None]
        far = 3.2 + .55 * dn + 1.2 * np.sin(.85 * dn + np.where(x > 0, 3.4, 1.6)) * step(dn, 0, 4) - np.abs(x)      # 两边的剪口是波浪的，像一个个卷
        crop[..., :3] += (rgb(ENDS[0]) - crop[..., :3]) * (step(far, .22, .12) * (far > 0))[..., None]
        crop[..., 3] *= np.clip(far * res / 1.5, 0, 1)
        lab, _ = label(crop[..., 3] > .35)                                             # 剪下来的碎块不要
        size = np.bincount(lab.ravel())
        crop[..., 3] *= (lab > 0) & (size[lab] > .08 * size[1:].max())
        S, T = (a.ravel() for a in np.meshgrid(np.linspace(0, 1, cols + 1), np.linspace(0, 1, rows + 1)))
        z1 = zs[0] + (zs[1] - zs[0]) * T + dz
        v = np.stack(lay(hor[0] + (hor[1] - hor[0]) * S, z1), -1)
        f = [[int(i) for i in q] for q in np.asarray(C.LK.lattice(rows, cols, v, np.cross(r, [0, 0, 1.]))).reshape(-1, 4)]
        n = len(v)
        two = lambda a: np.concatenate([a, a])
        return dict(name=key, piece=C.LK.Piece(key, crop, np.zeros(97), np.ones(97), own=True), key=key, v=two(v), f=f + [[i + n for i in q[::-1]] for q in f], xv=two(np.stack([S, T], -1)), u=two(np.clip(T, .01, 1)), side=np.zeros(2 * n),
                    frame=HR.Frame(None, v[::cols + 1], up=np.cross(r, [0, 0, 1.])), width=30.0, layer="long")

    def ends():
        """两蓬底下接出来的发梢：校服和战斗服的分层原画里画完了的那几截，前后里外各一片，插在蓬里往下垂到连帽衫下摆。"""
        out = []
        for s, sd in ((1, "l"), (-1, "r")):
            side2, side1 = (A2.LONG_L, C.ART.LONG_L) if s > 0 else (A2.LONG_R, C.ART.LONG_R)
            back = lambda z: -1.5 * step(z, -45, -75)
            out += [card("curl_tip0_" + sd, A2.LONG_IN, "in_" + sd, (s * 6, s * 32), (-34, -76.4), -5, lambda h, z, s=s: (h, -17.5 - .012 * (h - s * 20) ** 2 + 0 * z, z)),
                    card("curl_tip1_" + sd, C.ART.LONG_IN, "in_" + sd, (s * 8, s * 32), (-33, -58), -10, lambda h, z, s=s: (s * 19.0 + .68 * (h - s * 20), -26.0 + .015 * (h - s * 20) ** 2 + back(z), z)),
                    card("curl_tip2_" + sd, side2, "hair", (2 * s, 30 * s), (-33, -59), -8, lambda h, z, s=s: (s * 24.5 - s * .02 * (h * s - 12) ** 2 - s * 2 * step(z, -50, -68), -20.0 - .78 * (h * s - 12.0), z)),
                    card("curl_tip3_" + sd, side1, "hair", (2 * s, 34 * s), (-33, -58), -12, lambda h, z, s=s: (s * 18.0 + 0 * z, -20.6 - .60 * (h * s - 12.8), z))]
        return out
    C.behind, C.chains, C.LK.Atlas = mane, hung, Sheet
    C.wings, C.fringe, C.curls, C.drops = lambda s: noted(wings(s)), lambda: noted(fringe()), lambda: noted(curls() + ends()), lambda: noted(drops())
    C.veil = lambda s: noted(veil(s))
    C.crisp, C.airy = lambda c, much=1.0: c, lambda c: c
    C.LOCK = PchipInterpolator((-14, -11, -8, -5, -2, 0, 2, 5, 9), (10.9, 11.0, 10.7, 9.4, 6.8, 4.3, 2.1, .9, .4))
    C.SLIDE = PchipInterpolator((-14, -9, -6, -2, 1, 4, 9), (8.8, 8.0, 6.4, 3.4, 1.2, .3, 0))
    W = C.WING.copy()                                                                  # 没有斗篷和蓬裙撑着：两边两蓬往身上靠一点
    k = step(W[:, 0], -2, -12)
    W[:, 1] -= 3.6 * k
    W[:, 2] -= .8 * k
    W[:, 3] += 2.2 * k
    W[:, 4] += 1.0 * k
    C._wing = PchipInterpolator(W[::-1, 0], W[::-1, 1:])
    C._casual = True
    return C


# ---- 脑后的蝴蝶结 ----------------------------------------------------------------------------------------
def bow(st):
    """两只环、一个结、两条长带，贴着后脑勺的头发。"""
    import charms_deepseek as CD
    import cut_deepseek_battle as C
    import head as H
    import mesh
    z0 = 9.4
    d = lambda z: float(C.ring(np.array([max(z, 2.5)]), np.array([0.]))[1][0]) - 1.0 + float(step(z, 2.5, -6)) * 2.4
    o = np.array([0, d(z0), z0])
    n, e1, e2 = np.array([0, -1., 0]), np.array([1., 0, 0]), np.array([0, 0, 1.])
    items = []
    for k in (1, -1):
        s = np.linspace(0, 1, 13)
        lean = unit(k * e1 - e2 * .10)
        half = np.interp(s, [0, .2, .55, .85, 1], [.42, .85, 1.55, 1.95, 1.80])
        thick = np.interp(s, [0, .25, .6, .9, 1], [.32, .55, .72, .50, .14])
        mid = o + lean * (.30 + 4.1 * s)[:, None] + n * (.30 + .30 * np.sin(np.pi * s) - .25 * s)[:, None]
        q = CD.leaf(mid, np.tile(unit(e2 + k * e1 * .10), (13, 1)), np.tile(n, (13, 1)), half, thick, s, "ribbon", 8, .5)
        items.append((CD.outward(q), None))
        s = np.linspace(0, 1, 15)
        z = z0 - .3 - 13.2 * s
        mid = np.stack([k * (.35 + 2.9 * s ** .9), [d(a) - .12 for a in z], z], -1)
        q = CD.leaf(mid, np.tile(e1, (15, 1)), np.tile(n, (15, 1)), .50 + 1.05 * s ** .8, np.full(15, .10), s, "ribbon", 4, .4)
        q[0][14 * 8:15 * 8, 2] += .95 * k * np.concatenate([np.linspace(-1, 1, 5), np.linspace(-1, 1, 5)[-2:0:-1]])
        items.append((CD.outward(q), ("bow_head_" + ("l" if k > 0 else "r"), mid[[0, 7, 14]])))
    a = np.linspace(-1, 1, 7)
    r = np.maximum(1 - np.abs(a) ** 3.2, .06) ** .5
    items.append((CD.outward(CD.leaf(o + e2 * (.85 * a)[:, None] + n * .62, np.tile(e1, (7, 1)), np.tile(n, (7, 1)), .62 * r, .50 * r, .10 + .06 * (a + 1), "ribbon", 6, .45)), None))
    V, F = mesh.join([(q[0], q[1]) for q, _ in items])
    U, sp, at = np.concatenate([q[2] for q, _ in items]), [], np.cumsum([0] + [len(q[0]) for q, _ in items])
    for (q, ch), a0, a1 in zip(items, at[:-1], at[1:]):
        if ch:
            name, pts = ch
            x = CD._chain(name, pts, q[0], dict(kind="ribbon", stiff=.60, drag=.40, gravity=.25, radius=.006, limit=30))
            x["w"] = {j: np.concatenate([np.zeros(a0), w, np.zeros(at[-1] - a1)]) for j, w in x["w"].items()}
            x["points"] = [tuple(map(float, p)) for p in H.world(np.asarray(pts), CD.CHIN)]
            sp.append(x)
    return [Part("hair_ribbon", H.world(V, CD.CHIN), F, "charms_deepseek", U, .0008, "#4A4E86", bones={"Head": np.ones(len(V))}, springs=sp)]


# ---- 鞋袜 ----------------------------------------------------------------------------------------------
SHOES = replace(footwear.CANVAS_HIGH, kind="casual_deepseek", paint="leather", gloss=.35, wide=1.25, point=-.10, collar="puff", sole="cup", fox=0,
                top=((-17, 5.4), (-15.5, 5.2), (-12, 5.1), (-6.5, 5.1), (0, 5.4), (7.5, 5.8)), low=((-17, 1.5), (-15.5, .6), (-13.5, .1), (-11.5, 0), (-6.6, 0), (-5.0, 1.05), (-1.6, 1.25), (.4, 0), (5.0, 0), (7.5, .7)), side=30, ledge=(.95, .85, .85), outsole=1.35,
                ridge=((-16.1, 5.8), (-15.8, 6.6), (-14.9, 7.05), (-12.6, 7.3), (-10.2, 7.5), (-8.3, 8.0), (-6.9, 8.7), (-5.6, 9.6), (-4.6, 10.7), (-3.7, 12.0), (-3.1, 13.6), (-2.8, 15.6)),
                rim=((-3, 17.6), (-1, 17.0), (2, 16.4), (4.5, 16.6), (7, 17.4)), shaft=((8, 1.0, .8, 1.0), (12, 1.1, .9, 1.0), (16, 1.1, 1.0, 1.0)), back=((3.4, 7.3), (4.6, 7.65), (6.2, 7.7), (8.2, 7.6), (10, 7.45), (13, 7.3)), laces=(9.8, 3.4, 6, 1.45, 1.9, True, 1.05, .42), tongue=(4.0, 4.2, 3.1, .46),
                straps=tuple(footwear.Strap(on="ring", path=((a, 14.6), (b, 15.2), (c, 15.9)), w=2.6, thick=.55, color="base", n=6, round=.7) for a, b, c in ((.20, .31, .415), (.80, .69, .585))),
                base=NAVY, cap="#444A78", trim=NAVY_D, thread="#6E76A8", lace="#FBFAFE", solec="#F6F5FB", tread=NAVY, lining="#2B2F56", insole="#4A5080", eyelet="#8C93BE", metal="#C9CCE0", ink=INK, shade="#BDBDDE", size=1024)
SOCK = footwear.knit("#F6F5FB", .545, .018, shape=who_deepseek._slim(), skin=who_deepseek.FACE.skin, skin_shade=who_deepseek.FACE.skin_shade)


def shoes_brush(old):
    """大底侧面：白的一圈，底下藏青一条，上沿是一个个梯形的浪。"""
    def go(name, a):
        x = old(name, a)
        if name == "welt":
            s = np.asarray(a["s"], float)
            t = np.abs((s / 7.4) % 1 - .5) * 2
            e = 1.25 + 1.35 * step(t, .40, .62)
            m = step(a["hb"], e + .05, e - .05)[..., None]
            l = step(np.abs(a["hb"] - e), .10, .05)[..., None] * .8
            x = x * (1 - m) + rgb(NAVY) * m
            x = x * (1 - l) + rgb(INK) * l
        if name == "tongue":                                                    # 鞋舌上的圆牌：白底一只小鲸鱼
            on, X, Y = np.asarray(a["i"]) < 6.5, np.asarray(a["t"], float) / 1.24, (2.85 - np.asarray(a["e"], float)) / 1.56
            lay = lambda x, m, h: x + (rgb(h) - x) * np.clip(np.asarray(m, float) * on, 0, 1)[..., None]
            r = np.hypot(X, Y)
            x = lay(lay(x, step(r, 1.66, 1.60), INK), step(r, 1.56, 1.50), WHITE)
            body = np.hypot((X + .20) / .95, (Y - .02) / .80)
            x = lay(x, step(body, 1.04, .98), "#5670B4")
            x = lay(x, step(np.hypot((X + .45) / .62, (Y + .74) / .24), 1.04, .98), WHITE)
            x = lay(x, step(np.minimum(np.hypot((X - .80) / .16, (Y - .28) / .42), np.hypot((X - 1.0) / .26, (Y - .58) / .13)), 1.05, .95), "#5670B4")
        return x
    return go


def _round_sole(along):
    """大底本来是直上直下的方块：上下两道棱都倒圆，脚尖一圈往里收一点。"""
    def go(G, *a):
        if G.ndim == 3 and G.shape[1:] == (6, 3) and G[:, 0, 2].max() > 4:                 # 只认大底侧壁那六行
            G = G.copy() if not G.flags.writeable else G
            n = unit(G[:, 5, :2] - G[:, 3, :2])
            top, low = G[:, 1, 2].copy(), G[:, 4, 2].copy()
            for i, z, d in ((1, top, .42), (2, top - .55, .0), (3, low + .85, .0), (4, low + .12, .50)):
                G[:, i, :2] = G[:, 3, :2] * 1. if i == 3 else base + n * d if i > 1 else G[:, 3, :2] + n * d
                G[:, i, 2] = z
                base = G[:, 3, :2].copy()
        return along(G, *a)
    return go


def shoes():
    """鞋做完以后，后跟上沿各加一只提带的环。"""
    import mesh
    old = footwear.along
    footwear.along = _round_sole(old)
    try:
        out = footwear.build(st=SHOES, socks=SOCK)
    finally:
        footwear.along = old
    i = next(j for j, p in enumerate(out) if p.name == "footwear_casual_deepseek")
    p = out[i]
    for s in (1, -1):
        on = np.flatnonzero((p.v[:, 0] * s > 0) & (p.v[:, 2] > .150))
        j = on[np.argmax(p.v[on, 1])]
        o = p.v[j] * 100
        q = mesh.catmull(o + np.array([(0, -.25, -2.2), (0, .35, -1.0), (0, .75, .8), (0, .55, 2.3), (0, -.10, 2.7), (0, -.55, 1.9), (0, -.55, .2)]), 15)
        tan = unit(np.gradient(q, axis=0))
        side, nn = np.tile([1., 0, 0], (len(q), 1)), np.cross(tan, [1., 0, 0])
        c = [(-.62, -.13), (.62, -.13), (.62, .13), (-.62, .13)]
        v = np.stack([q + side * a + nn * b for a, b in c], 1).reshape(-1, 3) * .01
        f = [[k * 4 + a, k * 4 + (a + 1) % 4, k * 4 + 4 + (a + 1) % 4, k * 4 + 4 + a] for k in range(len(q) - 1) for a in range(4)]
        if (np.cross(v[f[0][2]] - v[f[0][0]], v[f[0][3]] - v[f[0][1]]) @ (v[f[0]].mean(0) - v[:4].mean(0))) < 0:
            f = [g[::-1] for g in f]
        n, m = len(p.v), len(v)
        more = lambda a: None if a is None else np.concatenate([a, np.repeat(np.asarray(a)[j:j + 1], m, 0)])
        p = replace(p, v=np.concatenate([p.v, v]), f=list(p.f) + [[a + n for a in g] for g in f], uv=more(p.uv), thin=more(p.thin), normals=None if p.normals is None else np.concatenate([p.normals, unit(v - np.repeat(q, 4, 0) * .01)]),
                    bones={k: more(w) for k, w in p.bones.items()}, springs=[dict(c_, w={k: np.concatenate([w, np.zeros(m)]) for k, w in c_["w"].items()}) for c_ in p.springs])
    out[i] = p
    return out


def shoe_mats(texdir):
    b = footwear.Brush

    class Mine(b):
        def __call__(self, name, a):
            return shoes_brush(super().__call__)(name, a)
    old = footwear.along
    footwear.Brush, footwear.along = Mine, _round_sole(old)                                 # 底边倒圆以后周长变了，贴图要按同一个形状画
    try:
        return footwear.mats(texdir, replace(SHOES, outsole=0.), SOCK)
    finally:
        footwear.Brush, footwear.along = b, old


# ---- 小鲸鱼包 -------------------------------------------------------------------------------------------
@dataclass(frozen=True)
class WhaleBag:
    """圆滚滚的小鲸鱼：斜挎，带子从右肩到左前胯，两头接金色的环和链子，前头那根链子上还吊着一只更小的。"""
    w: float = 18.0
    h: float = 15.6
    d: float = 8.0
    th: float = 36.
    z: float = .905

    def make(c, k):
        k.item = "whalebag"
        G = gear
        pts = [k.shell.patch((0, .012, z), G.way(c.th), .03)[0] for z in np.linspace(c.z - .05, c.z + .05, 5)]
        r = max(p @ G.way(c.th) for p in pts)
        at = np.array([0, .012, c.z]) * [0, 0, 1] + G.way(c.th) * (r + .001)
        F = k.frame(at, G.way(c.th - 24), bone="Hips")
        ch = k.chain("gear_whalebag", "Hips", [F((0, c.h / 2 + 3, 2)), F((0, 0, c.d * .5)), F((0, -c.h / 2, c.d * .5))], limit=22, stiff=.64)
        sway = {(ch, 0): 1.}
        T = F.move((0, 0, c.d * .28), spin=-12)
        # 身子：前后两半扁球，前面那半画鲸鱼
        W, H = c.w / 2, c.h / 2
        a = np.arange(28) * 2 * np.pi / 28
        for s, D, chart, paint in ((1, c.d * .62, "whale.f", c.face), (-1, c.d * .30, "whale.b", G.plain(NAVY))):
            q = np.linspace(0, 1, 8) * np.pi / 2
            v = np.concatenate([[[0, 0, s * D]], *[np.stack([W * np.sin(b) * np.cos(a), H * np.sin(b) * np.sin(a), 0 * a + s * D * np.cos(b) ** .9], -1) for b in q[1:]]])
            f = [[0, 1 + j, 1 + (j + 1) % 28] for j in range(28)] + [[1 + i * 28 + j, 1 + (i + 1) * 28 + j, 1 + (i + 1) * 28 + (j + 1) % 28, 1 + i * 28 + (j + 1) % 28] for i in range(6) for j in range(28)]
            f = f if s > 0 else [g[::-1] for g in f]
            k.put(G.Piece(v, f, v[:, :2] + [W, H], (c.w, c.h)), chart, paint, T, sway=sway, ink=.0011)

        def fin(at, way, n, L, wide, th, chart, paint, chainw=sway):
            import whale
            C = np.array([at, np.add(at, np.multiply(way, L * .5)) + np.multiply(n, .3), np.add(at, np.multiply(way, L))], float)
            Q, _ = whale.leaf(C, tuple((u, wide * x) for u, x in ((0, .30), (.25, .85), (.55, 1), (.82, .62), (.95, .24), (1, 0))), th, G.unit(np.array(n, float)), m=8, n=8)
            m, nn, _ = Q.shape
            v = Q.reshape(-1, 3)
            i = np.arange(m * nn).reshape(m, nn)
            f = np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4)
            d = np.cross(v[f[:, 2]] - v[f[:, 0]], v[f[:, 3]] - v[f[:, 1]])
            if (d * (v[f].mean(1) - v.mean(0))).sum() < 0:
                f = f[:, ::-1]
            uv = np.stack(np.meshgrid(np.linspace(0, 1, nn), np.linspace(0, 1, m) * 3), -1).reshape(-1, 2)
            k.put(G.Piece(v, f.tolist(), uv, (1., 3.)), chart, paint, T, sway=chainw, ink=.0008)

        def finp(b):
            b.fill("#5B7DC4").lay(b.soft(.8 - b.Y, .5), BLUE)
            b.lay(b.soft(.07 - np.minimum(np.minimum(b.X, 1 - b.X), np.abs(b.X - .5)), .02), "#B9CDF2")
        fin((W - .5, .6, 0), G.unit(np.array([.85, .53, 0])), (0, 0, 1), 4.0, 1.7, .5, "fin", finp)
        fin((W - 1.6, -2.4, 0), G.unit(np.array([.80, -.60, 0])), (0, 0, 1), 5.6, 2.2, .5, "fin", finp)
        fin((-1.2, -H + 1.0, 1.2), G.unit(np.array([-.05, -1, .15])), (0, .15, 1), 3.4, 1.5, .5, "flip", G.plain(NAVY_L))
        # 白丝带：一个小结垂两条
        for x, L in ((5.4, 7.4), (6.9, 6.6)):
            s = np.linspace(0, 1, 7)
            P = np.stack([x + (x - 6.2) * .5 * s, -H + 2.2 - L * s, 1.6 + .3 * np.sin(3 * s)], -1)
            P = T(P)
            k.ribbon(P, np.tile(T.M[2], (7, 1)), 1.6 + 1.0 * s, .12, "tassel", G.strap_paint(WHITE, "#C9CCE6"), S=T.S, W=T.W, sway=sway, ink=.0006)
        cw = c.cloth(k)
        gold = G.metal(*G.GOLD)
        ring = lambda F_, r_, w_=.17, **q: k.put(G.tube(G.oval(r_, r_, 12), w_, 5, True), "gold", gold, F_, hard=True, ink=.0005, **q)
        # 两头的环在布上哪
        L0, R0 = T((-W + .9, H * .52, .4)), T((W - 1.6, H * .72, -.6))
        q = np.array([L0, L0 + [-.012, -.006, .062], (-.050, -.150, 1.120), (-.098, -.120, 1.235), (-.108, -.055, 1.315), (-.100, .010, 1.352), (-.080, .080, 1.330), (-.010, .135, 1.225), (.085, .125, 1.090), R0 + [.026, .040, .055], R0])
        # 只认衣身朝外的那层：帽领压在带子上面，里子会让带子往布里钻
        coat = [_take(p, p.name, p.mat, [p.thin[f].min() > 0 for f in p.f]) for p in k.worn if p.name in ("casual_coat", "casual_front")]
        shell = G.Shell(k.b, coat, k.st.loose)
        P, N = shell.taut(q, 72, .0028, .035)
        s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
        i0, i1 = int(np.searchsorted(s, .072)), int(np.searchsorted(s, s[-1] - .060))
        wp = cw(P[i0:i1])
        k.ribbon(P[i0:i1], N[i0:i1], 1.75, .28, "whale.strap", G.strap_paint(NAVY, NAVY_D, NAVY_L, None, .14), S=k.scale({"Spine2": 1}), off=.0012, hug=.003, shell=shell, L=95, W=wp and {b: np.concatenate([np.repeat(q, 8), q[[0, -1]]]) for b, q in wp.items()})

        def on(f, p):
            """这块硬物跟着 p 那里的布走。"""
            q = cw(np.array([p]))
            f.W = {b: float(x[0]) for b, x in q.items()} if q else f.W
            return f

        def chain(A, B, NA, step_=.0115, **kw):
            """一环套一环，隔一个转九十度。"""
            n = max(int(np.linalg.norm(B - A) / step_), 2)
            t = G.unit(B - A)
            for j in range(n):
                m = A + (B - A) * (j + .5) / n
                up = NA if j % 2 else np.cross(t, NA)
                fr = k.frame(m + NA * .003, G.unit(up), t)
                k.put(G.tube(G.oval(.42, .78, 10), .13, 4, True), "gold", gold, fr, hard=True, ink=.0004, **kw)
        for e, B, j in ((P[i0], L0, i0), (P[i1 - 1], R0, i1 - 1)):
            t = G.unit(B - e)
            ring(on(k.frame(e + t * .004 + N[j] * .004, N[j], t), e), 1.05, .20)
            chain(e + t * .012, B, N[j])
        ib = int(np.argmin(np.abs(P[:40, 2] - 1.19)))
        k.put(G.tube(G.rrect(2.5, 2.0, .4, .4, 2) @ np.eye(2, 3), .19, 4, True), "gold", gold, on(k.frame(P[ib] + N[ib] * .0042, N[ib], P[ib + 1] - P[ib]), P[ib]), hard=True, ink=.0005)
        # 吊着的更小的一只
        A = P[i0] + G.unit(L0 - P[i0]) * .012 + N[i0] * .007
        B = A + [-.004, -.004, -.075]
        ch2 = k.chain("gear_whalecharm", "Hips", [A, (A + B) / 2, B + [0, 0, -.03]], limit=34, stiff=.5)
        chain(A, B, N[i0], sway={(ch2, 0): 1.})
        C = k.frame(B + [0, -.002, -.014], N[i0] * [1, 1, 0], bone="Hips")
        prof = [(np.sin(b) * 1.75, -np.cos(b) * 1.55) for b in np.linspace(.12, np.pi - .12, 9)]
        ball = G.lathe(prof, 14)
        k.put(ball, "charm", lambda b: b.fill(BLUE).lay(b.soft(b.h * .46 - b.Y, .1), WHITE).lay(b.soft(.07 - np.abs(b.Y - b.h * .46)), NAVY_D), C.move((0, 0, 0), tilt=-90), sway={(ch2, 1): 1.}, ink=.0007)
        for sx in (1, -1):
            e = G.lathe([(np.sin(b) * .62, -np.cos(b) * 1.05) for b in np.linspace(.15, np.pi - .15, 6)], 8)
            k.put(e, "charm.t", G.plain(BLUE), C.move((sx * .62, -1.95, 0), spin=sx * 38).move((0, 0, 0), tilt=-90), sway={(ch2, 1): 1.}, ink=.0006)

    def cloth(c, k):
        """离得最近的几处布的权重：带子跟着布走，不能照素体的权重，宽衣服在肩膀底下动得不一样。没穿衣服（只登记贴图）时返回空的。"""
        from scipy.spatial import cKDTree
        on = [p for p in k.worn if p.name in ("casual_coat", "casual_front")]
        if not on:
            return lambda P: None
        tree, names = cKDTree(np.concatenate([p.v for p in on])), sorted({b for p in on for b in p.bones})
        W = np.concatenate([np.stack([p.bones.get(b, np.zeros(len(p.v))) for b in names], 1) for p in on])
        W[:, names.index("Hips")] += 1 - W.sum(1)                                  # 下摆链的那份归胯

        def at(P):
            d, i = tree.query(P, 6)
            w = 1 / (d + .004) ** 2
            q = (W[i] * (w / w.sum(1, keepdims=True))[..., None]).sum(1)
            for _ in range(3):
                q[1:-1] = (q[:-2] + 2 * q[1:-1] + q[2:]) / 4
            q[q < np.sort(q, 1)[:, -4:-3]] = 0
            q /= q.sum(1, keepdims=True)
            return {b: q[:, j] for j, b in enumerate(names) if q[:, j].max() > 0}
        return at

    def face(c, b):
        """正面：下半张白肚皮斜着收上去、几道褶、一只闭着的眼睛、一块白斑。"""
        W, H = c.w / 2, c.h / 2
        b.fill(NAVY)
        x, y = (b.X - W) / W, (b.Y - H) / H
        b.lay(b.soft(.13 - np.hypot((x + .28) * 1.0, (y - .66) * 1.5), .05), NAVY_L, .8)
        e = np.interp(x, [-1, -.80, -.50, -.20, .10, .40, .70, 1], [.42, .30, .08, -.22, -.52, -.72, -.82, -.9])      # 肚皮上沿
        lo = np.interp(x, [-1, -.80, -.50, -.20, .10, .40, .70, 1], [.30, -.10, -.50, -.72, -.86, -.93, -.90, -.9])     # 下沿
        m = b.soft((e - y) * H) * b.soft((y - lo) * H)
        b.lay(m, WHITE)
        for t in (.22, .42, .62, .82):
            b.lay(m * b.soft(.055 - np.abs(y - (e + (lo - e) * t)) * H * .8), "#B9BDDB")
        b.lay(b.soft(.08 - np.abs((y - e) * H)) * (x > -.9) * (x < .72), INK)
        d = np.hypot((x + .30) * W, (y - .30) * H)
        b.lay(b.soft(.09 - np.abs(d - .50)) * ((y - .30) < .02), INK)
        b.lay(b.soft(.95 - np.hypot((x - .47) * W, (y + .02) * H * .92)), WHITE)


BAG = gear.Style("deepseek", (WhaleBag(),), loose=.03, shade="#BDBDDE")
SHORTS = dict(cut="shorts", press=0, hem=.572, tilt=.004, slack=.35, cloth="knit", band="elastic", pockets="none", sock=None)


# ---- 对外 ----------------------------------------------------------------------------------------------
def build(b=None, st=None):
    st = st or Style()
    if st.piece == "coat":
        return coat(st)
    if st.piece in ("hair", "hair_down"):
        import cut_deepseek_battle as C
        _hair(st.piece == "hair_down")
        return [_outside(p) for p in C.build(st=C.Style(ramp=("#1D2452", "#27316A", "#33417F", "#3B4A8F", "#4A5FA8", "#6C87CB", "#B4CBF0")))]
    if st.piece == "bow":
        return bow(st)
    if st.piece == "tail":
        w, s = _tail(st)
        return w.build(st=s)
    return shoes()


def mats(texdir, st=None):
    st = st or Style()
    os.makedirs(texdir, exist_ok=True)
    if st.piece == "coat":
        return paint_coat(st, texdir)
    if st.piece in ("hair", "hair_down"):
        import cut_deepseek_battle as C
        _hair(st.piece == "hair_down")
        return C.mats(texdir, C.Style(ramp=("#1D2452", "#27316A", "#33417F", "#3B4A8F", "#4A5FA8", "#6C87CB", "#B4CBF0"), shade="#BEC4EC"))
    if st.piece == "bow":
        return {}
    if st.piece == "tail":
        w, s = _tail(st)
        return w.mats(texdir, s)
    return shoe_mats(texdir)
