"""把原画里拆出来的衣服贴到模型的衣服上：形体还是模型的，花纹、折影、颜色都是画里的。

    python wear.py claude          # 重新烘 art/claude/ 里的 wear_*.png；衣服的尺寸、体型改过以后要再跑一次

做法：把人摆成设定图的站姿，衣服贴图上的每个像素找到它在身上的位置和朝向，再从正面、侧面、背面几张画里取色，谁正对谁说了算。
画和模型的宽窄、高低总差一点：每个高度把模型的两边对到画里的两边，中间按比例挪，所以花纹不会错位，画里的墨线也不会落进布面。
"""
import os
import sys

import numpy as np
from PIL import Image
from scipy.ndimage import binary_closing, binary_erosion, binary_fill_holes, binary_opening, distance_transform_edt, gaussian_filter, gaussian_filter1d, label, map_coordinates

HERE = os.path.dirname(os.path.abspath(__file__))
SHARP = 5                                # 越大，两张画之间换得越干脆


def smooth(x):
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


def load(path):
    a = np.asarray(Image.open(path)).astype(np.float32) / 255
    if a.shape[2] == 4 and a[..., 3].min() < .8:
        return a[..., :3], a[..., 3] > .5
    a = a[..., :3]
    bg = np.median(np.concatenate([a[:16].reshape(-1, 3), a[-16:].reshape(-1, 3)]), 0)
    ok = binary_opening(np.abs(a - bg).max(-1) > .045, iterations=2)                # 奶油色和浅灰蓝的底只差不到一成，再高就把布当成底了
    ok = binary_fill_holes(binary_closing(np.pad(ok, 8), iterations=4))[8:-8, 8:-8]
    lab, _ = label(ok)
    return a, lab == np.argmax(np.bincount(lab.ravel())[1:]) + 1


def polygon(shape, pts):
    from PIL import ImageDraw
    im = Image.new("1", shape[::-1])
    ImageDraw.Draw(im).polygon([tuple(p) for p in pts], fill=1)
    return np.asarray(im)


def spread(img, ok, soft=0):
    """ok 以外的地方用最近的 ok 像素填满。"""
    i = distance_transform_edt(~ok, return_distances=False, return_indices=True)
    out = img[tuple(i)]
    if soft:
        far = smooth(distance_transform_edt(~ok) / soft)[..., None]
        out = out * (1 - far) + np.stack([gaussian_filter(out[..., c], soft) for c in range(3)], -1) * far
    return out


def even(img, ok, wide=55, much=.85):
    """大片的明暗抹平，只留花纹和细的折影。身上的明暗引擎会打光，画里再留一层，胸口就多出一道横着的硬影。wide 是多大一片算大（像素）。"""
    w = ok.astype(np.float32)
    k = gaussian_filter(w, wide)
    goal = img[ok].mean(0)
    low = np.stack([gaussian_filter(img[..., c] * w, wide) for c in range(3)], -1) / np.maximum(k, 1e-3)[..., None]
    on = smooth((k - .01) / .1)[..., None] * much
    return np.clip(img * (1 - on + on * goal / np.maximum(low, 1e-3)), 0, 1)


def curve(img, ref, k=33):
    """按分位数把 img（n,3）的颜色一条通道一条通道地对到 ref（m,3），返回可以用到整张图上的函数。"""
    q = np.linspace(.02, .98, k)
    a, b = np.quantile(img, q, axis=0), np.quantile(ref, q, axis=0)

    def f(x):
        return np.clip(np.stack([np.interp(x[..., c], a[:, c], b[:, c], left=None, right=None) + np.clip(x[..., c] - a[-1, c], 0, 1) + np.clip(x[..., c] - a[0, c], -1, 0) for c in range(3)], -1), 0, 1)
    return f


class Pic:
    """一张画：img 是已经补满的颜色，to(P) 给出世界坐标（厘米）落在哪个像素 (列, 行)，face 是画对着的方向；both 背过去的面也从这张取。"""

    def __init__(self, img, face, to, both=False, gain=1.0):
        self.img, self.face, self.to, self.both, self.gain = img, np.array(face, float), to, both, gain

    def take(self, P, N):
        c, r = self.to(P)
        col = np.stack([map_coordinates(self.img[..., k], [r, c], order=1, mode="nearest") for k in range(3)], -1)
        w = N @ self.face
        w = np.clip(np.abs(w) if self.both else w, 0, 1) * self.gain
        return col, w ** SHARP


# ---- 贴图上的每个像素在身上哪里 ----------------------------------------------------------------------------
def texels(v, n, uv, f, size):
    """(行, 列, 位置, 朝向)：把这些面摊在贴图上，每个像素插值出位置和朝向。边上多画一像素，接缝不露底。"""
    t = np.concatenate([f[:, [0, 1, 2]], f[f[:, 3] >= 0][:, [0, 2, 3]]])
    q = uv[t] * [size, -size] + [0, size] - .5
    R, C, I, W = [], [], [], []
    for k, (a, b, c) in enumerate(q):
        x0, y0 = np.maximum(np.floor(np.minimum(np.minimum(a, b), c)).astype(int) - 1, 0)
        x1, y1 = np.minimum(np.ceil(np.maximum(np.maximum(a, b), c)).astype(int) + 1, size - 1)
        d = (b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1])
        if abs(d) < 1e-9 or x1 < x0 or y1 < y0:
            continue
        y, x = np.mgrid[y0:y1 + 1, x0:x1 + 1]
        u = ((x - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (y - a[1])) / d
        w = ((b[0] - a[0]) * (y - a[1]) - (x - a[0]) * (b[1] - a[1])) / d
        pad = 1.2 / max(np.sqrt(abs(d)), 1.0)
        on = (u > -pad) & (w > -pad) & (u + w < 1 + pad)
        R.append(y[on]), C.append(x[on]), I.append(np.full(on.sum(), k)), W.append(np.stack([1 - u[on] - w[on], u[on], w[on]], -1))
    R, C, I, W = map(np.concatenate, (R, C, I, W))
    P, N = np.einsum("ijk,ij->ik", v[t[I]], W), np.einsum("ijk,ij->ik", n[t[I]], W)
    return R, C, P, N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9)


def islands(f, n):
    """每个点属于贴图上的哪一片。"""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    e = np.concatenate([f[:, [i, (i + 1) % 4]] for i in range(4)])
    e = e[(e >= 0).all(1)]
    return connected_components(coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(n, n)), directed=False)[1]


def span(v, f, axis, zs, sign=1):
    """这些面在每个高度上最小、最大到哪（厘米）。"""
    e = np.concatenate([f[:, [i, (i + 1) % 4]] for i in range(4)])
    e = e[(e >= 0).all(1)]
    a, b = v[e[:, 0]], v[e[:, 1]]
    out = np.full((len(zs), 2), np.nan)
    for i, z in enumerate(zs):
        k = (a[:, 2] - z) * (b[:, 2] - z) < 0
        if k.any():
            t = (z - a[k, 2]) / (b[k, 2] - a[k, 2])
            q = sign * (a[k, axis] + (b[k, axis] - a[k, axis]) * t)
            out[i] = q.min(), q.max()
    ok = ~np.isnan(out[:, 0])
    return np.stack([gaussian_filter1d(np.interp(zs, zs[ok], out[ok, j]), 1.2, mode="nearest") for j in (0, 1)], -1)


def bake(base, parts, pics, size=2048):
    """base 是原来的贴图；parts 是 [(v, n, uv, f)]。返回新贴图，和哪些像素是画出来的。"""
    img = np.asarray(Image.open(base).convert("RGB").resize((size, size), Image.LANCZOS)).astype(np.float32) / 255 if isinstance(base, str) else base.copy()
    hit = np.zeros((size, size), bool)
    for v, n, uv, f in parts:
        R, C, P, N = texels(v, n, uv, f, size)
        col, s = np.zeros((len(P), 3), np.float32), np.full(len(P), 1e-9)
        for p in pics:
            c, w = p.take(P, N)
            col, s = col + c * w[:, None], s + w
        ok = s > 1e-6
        img[R[ok], C[ok]] = (col / s[:, None])[ok]
        hit[R[ok], C[ok]] = True
    return img, hit


# ---- 摆好姿势的一身 --------------------------------------------------------------------------------------
def stand(look_, arms=None, skip=()):
    """{部件名: (点, 朝向, uv, 面)}，按设定图的站姿摆好，厘米，高度从地面起。"""
    from dataclasses import replace

    import bpy

    import body as B
    import look
    import parts as PT
    import person as PS
    import rig as R
    import shape as SH
    parts = [p for p in look_.parts if not p.name.startswith(tuple(skip))]
    look.reset()
    b, ch = B.Body(), PS.chains(parts)
    arm = R.armature(b, look_.fingers, PS.chain_bones(ch))
    skin, names = R.Skin(arm, b), [x.name for x in arm.data.bones]
    W = [PS.weights(p, skin, names) for p in parts]
    parts = [p if p.normals is not None else replace(p, normals=PT.normals(p.v, p.f)) for p in parts]
    have = {p.name for p in parts}
    for q in look_.ride:
        PS.ride(arm, parts, W, names, *q)
    for inner, outer, *low in look_.tuck:
        if {inner, outer} <= have:
            PS.share(arm, parts, W, names, inner, outer)
            PS.settle(arm, parts, W, names, inner, outer, *low)
    fit = SH.Fit(look_.shape, b)
    own = {x: c["parent"] for c in ch.values() for x in c["bones"] + [c["name"] + "_end"]}
    moved = [fit.move(p, w, names, own) for p, w in zip(parts, W)]
    for c in ch.values():
        c["points"] = fit.points(c["points"], c["parent"])
    bpy.data.objects.remove(arm)
    arm = R.armature(fit.body(), fit.fingers(look_.fingers), PS.chain_bones(ch))
    R.pose(arm, "sheet", arms)
    bpy.context.view_layer.update()
    M = np.array([np.array(arm.pose.bones[n].matrix @ arm.data.bones[n].matrix_local.inverted()) for n in names])
    out = {}
    for p, w, (v, n) in zip(parts, W, moved):
        T = np.einsum("ij,jkl->ikl", w, M)
        q = np.einsum("ikl,il->ik", T, np.c_[v, np.ones(len(v))])[:, :3] * 100
        m = np.einsum("ikl,il->ik", T[:, :3, :3], n)
        f = np.array([list(k) + [-1] * (4 - len(k)) for k in p.f])
        out[p.name] = q, m / np.maximum(np.linalg.norm(m, axis=1, keepdims=True), 1e-9), np.asarray(p.uv, float), f
    return out


def calm(p, rounds=40):
    """明暗用的法线抹平：布面的折影已经画在贴图里了，形体上的小起伏不再各自分出一块硬影。"""
    import parts as PT
    from scipy.sparse import coo_matrix, diags
    n = np.asarray(p.normals if p.normals is not None else PT.normals(p.v, p.f), float)
    _, i = np.unique(np.round(np.asarray(p.v) * 1e5).astype(int), axis=0, return_inverse=True)      # 贴图接缝两边的点当成一个
    i = i.ravel()
    e = np.array([(i[a], i[b]) for f in p.f for a, b in zip(f, list(f[1:]) + [f[0]])])
    m = i.max() + 1
    A = coo_matrix((np.ones(len(e) * 2), (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]])), shape=(m, m)).tocsr()
    A = diags(1 / np.maximum(np.asarray(A.sum(1)).ravel(), 1)) @ A
    q = np.zeros((m, 3))
    np.add.at(q, i, n)
    q /= np.maximum(np.linalg.norm(q, axis=1, keepdims=True), 1e-9)
    for _ in range(rounds):
        q = (q + A @ q) / 2
    q /= np.maximum(np.linalg.norm(q, axis=1, keepdims=True), 1e-9)
    same = (q[i] * n).sum(1) > -.2                                                 # 里子的朝向是反的，不跟着外面走
    p.normals = np.where(same[:, None], q[i], n)
    return p


def rim(mask, inset=6, blur=2.0):
    """每一行画的左边、右边在哪一列，往里让 inset 像素；没有画的行照最近的行。"""
    rows = np.flatnonzero(mask.any(1))
    a = np.array([np.flatnonzero(mask[r])[[0, -1]] for r in rows], float)
    r = np.arange(len(mask))
    return [gaussian_filter1d(np.interp(r, rows, a[:, i]), blur, mode="nearest") + s * inset for i, s in ((0, 1), (1, -1))]


# ---- Claude：米白背心和白衬衫的袖子 -------------------------------------------------------------------------
ZS = np.arange(88.0, 146.0, .5)


def claude(out):
    import stage
    sys.path.insert(0, os.path.join(HERE, "..", "looks"))
    import claude as me
    art = os.path.join(HERE, "art", "claude", "wear")
    L = me.make(painted=False)
    S = stand(L, stage.WHO["claude"].arms, skip=("claude_hair", "claude_"))
    ref = np.asarray(Image.open(os.path.join(stage.SHEETS, "claude/1-uniform/front.jpg")).convert("RGB")).astype(np.float32) / 255

    # 背心。三张画同一个取景（1254 见方），罗纹边用模型自己的那几条，画里那几条的地方拿旁边的布补上
    v, n, uv, f = S["knit_vest"]
    isl = islands(f, len(v))
    of = lambda ids: f[np.isin(isl[f[:, 0]], ids)]
    c = np.array([v[isl == i].mean(0) for i in range(isl.max() + 1)])
    big = np.argsort(-np.bincount(isl))[:4]                                         # 前后左右四大片
    front, back = [[i for i in big if s * c[i, 1] < 0] for s in (1, -1)]
    half = of([i for i in big if c[i, 0] > 0])
    xf, xb, yy = span(v, of([i for i in front if c[i, 0] > 0]), 0, ZS), span(v, of([i for i in back if c[i, 0] > 0]), 0, ZS), span(v, half, 1, ZS)
    at = lambda z, q: np.interp(z, ZS, q)
    tip, pit, top = ZS[np.flatnonzero(xf[:, 0] > .3)[0]] - .4, v[isl == np.argsort(-np.bincount(isl))[-1]][:, 2].min(), v[half.ravel()[half.ravel() >= 0]][:, 2].max()
    seam, nape = v[half.ravel()[half.ravel() >= 0]][:, 2].min(), v[of([i for i in back if c[i, 0] > 0]).ravel()][:, 2:][np.abs(v[of([i for i in back if c[i, 0] > 0]).ravel()][:, 0]) < .2].max()
    pit = min(v[np.isin(isl, [i])][:, 2].min() for i in range(isl.max() + 1) if i not in big and v[isl == i][:, 2].min() > seam + 6 and abs(c[i, 0]) > 8)
    print(f"背心：罗纹缝 {seam:.1f}，V 领尖 {tip:.1f}，腋下 {pit:.1f}，肩 {top:.1f}，后领 {nape:.1f}")
    VF = np.array([(503, 235), (511, 280), (520, 320), (546, 390), (588, 468), (652, 547)], float)
    HF = np.array([(428, 256), (437, 350), (440, 420), (433, 480), (421, 512)], float)
    m = lambda q, c0: np.c_[2 * c0 - q[:, 0], q[:, 1]][::-1]
    pics = []
    img, al = load(art + "/vest_f.png")
    panel = polygon(al.shape, [*VF, *m(VF, 652), *m(HF, 651)[::-1], (1200, 512), (1200, 930), (914, 944), (850, 936), (652, 933), (450, 936), (384, 944), (100, 930), (100, 512), *HF[::-1]])
    panel = binary_erosion(panel & al, iterations=5)
    lo, hi = rim(al)
    fit = curve(img[panel], cream(ref))
    r_ = np.arange(len(al))
    pin, pout = np.interp(r_, VF[:, 1], 652 - VF[:, 0], right=0), np.where(r_ < 512, np.interp(r_, HF[:, 1], 651 - HF[:, 0]), (hi - lo) / 2)

    def to_front(P):
        z, a, b = P[:, 2], at(P[:, 2], xf[:, 0]), at(P[:, 2], xf[:, 1])
        t = np.clip((np.abs(P[:, 0]) - a) / (b - a), 0, 1)
        r = np.interp(z, (seam, tip, top), (936, 547, 235)) * (1 - t) + np.interp(z, (seam, pit, top), (942, 512, 246)) * t
        r = r + np.interp(z - tip, (-13, -5, -1, 4), (0, 38, 38, 0))                    # 重画的这张，胸底下的影子比设定图低了一厘米多
        return 652 + np.where(P[:, 0] > 0, 1, -1) * (np.interp(r, r_, pin) * (1 - t) + np.interp(r, r_, pout) * t), r
    pics.append(Pic(even(fit(spread(img, panel, 6)), panel), (0, -1, 0), to_front))
    img, al = load(art + "/vest_b.png")
    NB = np.array([(475, 214), (500, 235), (560, 247), (625, 251), (690, 247), (750, 235), (778, 214)], float)
    HB = np.array([(389, 238), (396, 300), (408, 370), (410, 420), (402, 470), (380, 522)], float)
    panel = polygon(al.shape, [*NB, *m(HB, 625.5)[::-1], (1200, 522), (1200, 937), (100, 937), (100, 522), *HB[::-1]])
    panel = binary_erosion(panel & al, iterations=5)
    lo, hi = rim(al)
    back_out = np.where(r_ < 522, np.interp(r_, HB[:, 1], 625.5 - HB[:, 0]), (hi - lo) / 2)

    def to_back(P):
        z = P[:, 2]
        t = np.clip(np.abs(P[:, 0]) / at(z, xb[:, 1]), 0, 1)
        r = np.interp(z, (seam, nape), (937, 251)) * (1 - t) + np.interp(z, (seam, pit, top), (937, 522, 232)) * t
        return 625.5 - np.where(P[:, 0] > 0, 1, -1) * np.interp(r, r_, back_out) * t, r
    pics.append(Pic(even(fit(spread(img, panel, 6)), panel), (0, 1, 0), to_back))
    img, al = load(art + "/vest_l.png")
    hole = [(625, 237), (600, 262), (560, 340), (535, 420), (533, 470), (543, 532), (569, 577), (609, 607), (655, 623), (702, 615), (742, 583), (768, 540), (790, 480), (830, 400), (830, 100)]
    panel = polygon(al.shape, [(398, 489), (0, 700), (0, 942), (450, 934), (700, 934), (1250, 942), (1250, 200), *hole[::-1]])
    panel = binary_erosion(panel & al, iterations=5)
    lo, hi = rim(al)

    def to_side(P):
        z, a, b = P[:, 2], at(P[:, 2], yy[:, 0]), at(P[:, 2], yy[:, 1])
        r = np.interp(z, (seam, pit, top), (938, 622, 230))
        a, b = np.clip((P[:, 1] - a) / (b - a), 0, 1), (np.interp(r, r_, lo), np.interp(r, r_, hi))
        return b[0] * (1 - a) + b[1] * a, r
    pics.append(Pic(even(fit(spread(img, panel, 6)), panel), (1, 0, 0), to_side, both=True, gain=.92))
    img, hit = bake(L.mats["knit"].image, [(v, n, uv, of(big))], pics)
    save(img, out + "/wear_vest.png")

    # 衬衫的袖子。左右共用一份贴图，按她左手烘；侧面那张画贴朝外、朝里的两面，正面那张贴朝前、朝后的
    v, n, uv, f = S["shirt"]
    isl = islands(f, len(v))
    c = np.array([v[isl == i].mean(0) for i in range(isl.max() + 1)])
    k = np.bincount(isl)
    arm = f[isl[f[:, 0]] == next(i for i in np.argsort(-k) if c[i, 0] > 12)]
    xs, ys = span(v, arm, 0, ZS), span(v, arm, 1, ZS)
    cuff = v[isl == next(i for i in np.argsort(-k) if c[i, 0] > 18 and k[i] > 100 and i != isl[arm[0, 0]])]
    top = cuff[cuff[:, 2] > np.quantile(cuff[:, 2], .8)][:, 2].mean()
    print(f"袖子：袖口上沿 {top:.1f}")
    row = lambda z: (950 - z / .17978) * 4                                          # 高清重绘那张图的行
    side, al = load(art + "/sleeve_l.png")
    al[:325, :67] = False                                                           # 袖窿里露出来的那点衬衫不算袖子
    ok = binary_erosion(al, iterations=5)
    ok[1575 - 620:] = False
    a0, b0 = rim(al, 5)
    r_ = np.arange(len(al))

    def out_side(P):
        r = np.clip(np.interp(P[:, 2], (top, top + 17, 139), (1577, row(top + 17), row(139))) - 620, 24, 954)
        a, b = at(P[:, 2], ys[:, 0]), at(P[:, 2], ys[:, 1])
        t = np.clip((P[:, 1] - a) / (b - a), 0, 1)
        return np.interp(r, r_, a0) * (1 - t) + np.interp(r, r_, b0) * t, r
    frontal, al = load(art + "/sleeve_f.png")
    ok2 = binary_erosion(al, iterations=4) & ~polygon(al.shape, [(0, 660), (0, 545), (138, 556), (160, 535), (182, 523), (228, 519), (260, 519), (260, 660)])
    a1, b1 = rim(al, 4)
    r2 = np.arange(len(al))

    def out_front(P):
        r = np.clip((np.interp(P[:, 2], (top - .6, top + 17), (1552, row(top + 17))) - 848) * .75, 0, 548)
        a, b = at(P[:, 2], xs[:, 0]), at(P[:, 2], xs[:, 1])
        t = np.clip((P[:, 0] - a) / (b - a), 0, 1)
        return np.interp(r, r2, a1) * (1 - t) + np.interp(r, r2, b1) * t, r
    pics = [Pic(1 - .8 * (1 - spread(side, ok, 5)), (1, 0, 0), out_side, both=True),        # 重画的这张影子比设定图深两成
            Pic(spread(frontal, ok2, 5), (0, -1, 0), out_front, both=True, gain=1.1)]
    base = np.asarray(Image.open(L.mats["shirt"].image).convert("RGB")).astype(np.float32) / 255
    base = 1 - (1 - base).mean(-1, keepdims=True) * np.float32([.82, 1.25, .93])           # 领子、门襟、袖口还是自己画的：影子从蓝灰换成画里的淡藕色
    img, hit = bake(base, [(v, n, uv, arm)], pics)
    save(img, out + "/wear_shirt.png")
    bow(me.SHIRT, L.mats["bow"].image, art, ref, out)


# 画里领结每一块的两条边（bow.png 的六倍像素），都从结往外走。L 是她左手那边，在画的右边
WING = {"L": (((848, 165), (930, 120), (1040, 103), (1150, 108), (1270, 135), (1435, 180)), ((845, 318), (920, 400), (1030, 480), (1130, 540), (1230, 600), (1312, 642))),
        "R": (((676, 165), (600, 125), (500, 105), (420, 102), (300, 112), (180, 145), (75, 180)), ((680, 320), (600, 400), (500, 475), (400, 535), (300, 600), (225, 642)))}
TAIL = {"L": (((820, 350), (830, 480), (860, 640), (910, 840), (980, 1080), (1045, 1270)), ((845, 330), (950, 430), (1080, 535), (1200, 700), (1300, 850), (1395, 1005))),
        "R": (((710, 355), (705, 450), (690, 600), (655, 800), (600, 1030), (530, 1285)), ((680, 340), (600, 395), (470, 500), (360, 660), (240, 830), (135, 1005)))}
KNOT = ((688, 837), (146, 338))


def bow(st, base, art, ref, out):
    """领结：每片翼、每条带子按自己的两条边对过去，折影连着形一起贴。"""
    import shirt as S
    mk = S._make(None, st)
    pic = np.asarray(Image.open(art + "/bow.png").convert("RGB")).astype(np.float32) / 255
    pic = np.clip(pic + np.median(blue(ref), 0) - np.median(blue(pic), 0), 0, 1)
    img = np.asarray(Image.open(base).convert("RGB")).astype(np.float32) / 255
    run = lambda e, s: (lambda q, l: np.stack([np.interp(s * l[-1], l, q[:, i]) for i in (0, 1)], -1))(np.array(e, float), np.r_[0, np.cumsum(np.linalg.norm(np.diff(np.array(e, float), axis=0), axis=1))])

    def stamp(uv, f, q):
        """uv、q（六倍像素）一一对应，把这些面从画里描过来。"""
        f = np.array([list(k) + [-1] * (4 - len(k)) for k in f])
        R, C, P, _ = texels(np.c_[q, np.zeros(len(q))], np.ones((len(q), 3)), uv, f, len(img))
        img[R, C] = np.stack([map_coordinates(pic[..., k], [P[:, 1] / 6 - .5, P[:, 0] / 6 - .5], order=1, mode="nearest") for k in range(3)], -1)
    for nk in "LR":
        u, _, f = mk.cloth["wing" + nk]
        s, h = np.minimum(np.array(S.WU)[:, 0], .97), .5 + (S.WV + 1 - 1) * .455
        a, b = run(WING[nk][0], s)[:, None], run(WING[nk][1], s)[:, None]
        n = len(S.WV)
        stamp(mk.cells["wing" + nk].uv(u), [k for k in f if max(k) < 10 * n], (b * (1 - h)[None, :, None] + a * h[None, :, None]).reshape(-1, 2))
        u, _, f = mk.cloth["tail" + nk]
        s, h = np.array([0, .10, .22, .35, .48, .61, .74, .86, .965, 1]) * .975, np.array([0, .06, .28, .5, .72, .94, 1]) * .91 + .045
        a, b = run(TAIL[nk][0], s)[:, None], run(TAIL[nk][1], s)[:, None]
        stamp(mk.cells["tail" + nk].uv(u), f, (a * (1 - h)[None, :, None] + b * h[None, :, None]).reshape(-1, 2))
    u, v, f = mk.cloth["knot"]
    q = np.stack([np.interp(v[:, i] - (0, mk.sh.st.bow_z)[i > 0], np.array([-1, 1]) * w * st.bow_size, KNOT[i > 0][::(1, -1)[i > 0]]) for i, w in ((0, .86), (2, .92))], -1)
    stamp(mk.cells["knot"].uv(u), [k for k in f if v[k][:, 1].mean() < np.median(v[:, 1])], q)
    save(img, out + "/wear_bow.png")


def blue(a):
    """领结的像素。"""
    return a[(a[..., 2] > a[..., 0] + .18) & (a[..., 2] > .6)]


def cream(a):
    """设定图里奶油色背心的像素。"""
    k = np.zeros(a.shape[:2], bool)
    k[250:365, 190:310] = True
    s = a.max(-1) - a.min(-1)
    return a[k & (a[..., 0] > .84) & (a[..., 1] > .72) & (s > .05) & (s < .24) & (a[..., 0] > a[..., 2] + .03)]


def save(img, path):
    Image.fromarray((np.clip(img, 0, 1) * 255 + .5).astype("uint8"), "RGB").save(path)
    print("存好", os.path.basename(path), img.shape)


if __name__ == "__main__":
    sys.path.insert(0, HERE)
    for who in sys.argv[1:]:
        {"claude": claude}[who](os.path.join(HERE, "art", who))
