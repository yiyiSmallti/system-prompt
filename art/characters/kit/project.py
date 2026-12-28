"""把原画贴到模型上：每一层头发一张画，铺在自己的弯面上，贴图按展开的样子重取，正对哪张画就用哪张的颜色，剪边是画里自己的墨线。

    a = Art("bangs.png", View(...), k, at, areas=…)           一张画：取景、画上像素和取景像素的换算、每束的地盘
    a.skin("bangs", depth, also=[…])                          一束沿自己的轮廓铺成弯片，给 locks.part 用
    a.look(P, N, names)                                       模型上的点在画里是什么颜色、看不看得见、正不正对
    band(grid, arts, …)                                       一张弯片或一圈：几张画按正对的程度混在一起，剪边照画里的形状
    dome(shell, arts, …)                                      头顶到后脑勺一整张：几张画按正对的程度混在一起
    curls(art, 束名, 哪一头, foot, out, …)                    外轮廓上往外翘的卷，立在大面上，转到边上时露出画里的轮廓
    plait(shell, path, art, …)                                画里编好的辫子拉直了贴到头上

画上的坐标写图片自己的像素。厘米坐标 (x, d, z) 和 hair.py 一致。
"""
import functools
import hashlib
import math
import os

import numpy as np
from scipy.interpolate import PchipInterpolator, RegularGridInterpolator
from scipy.ndimage import binary_closing, binary_dilation, binary_erosion, binary_opening, distance_transform_edt, gaussian_filter, gaussian_filter1d, grey_closing, label, map_coordinates, maximum_filter, maximum_filter1d, minimum_filter1d

import hair as HR
import locks as LK
from hair import smooth, unit

LUM = np.array([.299, .587, .114], np.float32)
INK, INK_W = (.45, .12, .07), .22       # 自己剪出来的边补的墨线：颜色、多粗（厘米）


def hairy(a):
    """橙色头发的像素：比皮肤、衣服、底色都艳。"""
    r, g, b = (gaussian_filter(a[..., i], .8) for i in range(3))
    return ((r - b) / np.maximum(r, .05) > .42) & (r - b > .2) & (r > g + .08) | (r > .95) & (r - b > .28)      # 后半句是发丝上最亮的高光


def keyed(bg, lo=.06, hi=.30):
    """纯色底的图怎么抠，任何发色都行：Art(路径, 取景, …, **keyed("#78BE82"))。bg 是画四周的底色；离底色 lo 以内全是底，hi 以外全是画。"""
    c = np.array([int(bg[i:i + 2], 16) / 255 for i in (1, 3, 5)], np.float32)
    far = lambda a: gaussian_filter(np.abs(a[..., :3] - c).max(-1), .6)
    return dict(hair=lambda a: far(a) > (lo + hi) / 2, fade=lambda a: (far(a) - lo) / (hi - lo))


SHARP = 12                               # 几张画之间换得多干脆：两张画的发丝对不齐，过渡窄才不重影


def facing(N, f):
    return np.clip(N @ f, 1e-3, 1) ** SHARP


def ridge(a):
    """细的暗线。"""
    q = gaussian_filter(a @ LUM, .7)
    return np.clip(grey_closing(q, (11, 11)) - q, 0, 1)


def rounded(poly, r=14.0, step=3.0):
    """多边形的折角磨圆。"""
    q = np.array(list(poly) + [poly[0]], float)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))])
    t = np.arange(0, s[-1], step)
    return gaussian_filter1d(np.stack([np.interp(t, s, q[:, k]) for k in (0, 1)], -1), r / step, axis=0, mode="wrap")


class Art:
    def __init__(self, path, view, k=1.0, at=(0, 0), seeds=None, order=(), hair=hairy, rest=(), patch=(), areas=None, stray=None, fade=None, up=1, keep=()):
        """每束的地盘两种圈法：seeds {名字: [[(x, y), …], …]} 每束里画几笔，沿线稿分开；areas {名字: [(x, y), …]} 直接圈多边形，后写的压着先写的。
        order 从里到外；rest 是不要的那些（脸、背景、手链）；patch 是要抹掉的小块（盖在头发上的眉尾、睫毛），多边形。stray = (第几行, 多宽)：从这一行以上飘出去的、比这还细的丝不要。
        fade(图) 给出每个像素有几成是头发（底色干净的图才给得出），剪边照它取。up：画得小的图先放大几倍再切，边才顺。
        keep 是几个多边形，圈里只要比底色暖就算头发：高光亮得发白，光看颜色认不出来。"""
        areas = {n: [(x * up, y * up) for x, y in q] for n, q in areas.items()} if areas else None
        k, self.up, self.keep = k * up, up, keep
        if keep:
            hair = functools.partial(self._warm, hair)
        self.path, self.view, self.k, self.at0, self.seeds, self.order, self.hair, self.rest, self.patch, self.areas, self.stray, self.fade = path, view, k, np.array(at, float), seeds or areas, tuple(order), hair, tuple(rest), patch, areas, stray, fade

    @functools.cached_property
    def img(self):
        from PIL import Image, ImageDraw
        im = Image.open(self.path).convert("RGB")
        a = np.asarray(im.resize((im.width * self.up, im.height * self.up), Image.LANCZOS) if self.up > 1 else im, np.float32) / 255
        if self.patch:
            m = Image.new("L", a.shape[1::-1], 0)
            for q in self.patch:
                ImageDraw.Draw(m).polygon([tuple(p) for p in q], fill=255)
            a = self._mend(a, np.asarray(m) > 0)
        return a

    def _warm(self, hair, a):
        from PIL import Image, ImageDraw
        m = Image.new("L", a.shape[1::-1], 0)
        for q in self.keep:
            ImageDraw.Draw(m).polygon([(x * self.up, y * self.up) for x, y in q], fill=1)
        return hair(a) | (np.asarray(m) > 0) & (gaussian_filter(a[..., 0] - a[..., 2], .6) > .03)

    @staticmethod
    def _mend(a, bad):
        """抹掉的地方用上下两头的颜色接起来。"""
        a = a.copy()
        for x in np.flatnonzero(bad.any(0)):
            y = np.flatnonzero(bad[:, x])
            ok = np.flatnonzero(~bad[max(y[0] - 4, 0):y[-1] + 5, x]) + max(y[0] - 4, 0)
            for c in range(3):
                a[y, x, c] = np.interp(y, ok, a[ok, x, c])
        return a

    @functools.cached_property
    def labels(self):
        """每个像素属于哪一束（seeds 里的下标）；不要的和不是头发的地方是 -1。算一次存起来。"""
        key = hashlib.sha1(open(self.path, "rb").read() + repr((self.seeds, self.rest, self.patch, self.up, self.keep)).encode() + open(__file__, "rb").read()).hexdigest()[:16]
        file = os.path.join(os.environ.get("SP_KIT_CACHE") or os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".cache"), f"cut_{key}.npz")
        self.names = list(self.seeds)
        if os.path.exists(file):
            return np.load(file)["lab"].astype(np.int32)
        lab = self._split()
        os.makedirs(os.path.dirname(file), exist_ok=True)
        np.savez_compressed(file[:-4] + f".{os.getpid()}.npz", lab=lab.astype(np.int16))
        os.replace(file[:-4] + f".{os.getpid()}.npz", file)
        return lab

    def _split(self):
        from PIL import Image, ImageDraw
        from skimage.segmentation import watershed
        a, names = self.img, list(self.seeds)
        im = Image.new("I", a.shape[1::-1], 0)
        if self.areas:
            for i, n in enumerate(names):
                ImageDraw.Draw(im).polygon([tuple(p) for p in rounded(self.areas[n])], fill=i + 1)
            lab = np.asarray(im).astype(np.int32) - 1
            return np.where(self.hair(a) & ~np.isin(lab, [i for i, n in enumerate(names) if n in self.rest]), lab, -1)
        for i, n in enumerate(names):
            for s in self.seeds[n]:
                ImageDraw.Draw(im).line([tuple(p) for p in s], fill=i + 1, width=5, joint="curve")
        lab = watershed(ridge(a), np.asarray(im).astype(np.int32)) - 1
        hair = self.hair(a)
        out = np.array([n in self.rest for n in names])
        lost = hair & out[lab]                                                      # 粗线芯里串进来的一丝，还给最近的那束
        if lost.any():
            d, i = distance_transform_edt(~(hair & ~out[lab]), return_indices=True)
            lab = np.where(lost & (d < 9), lab[tuple(i)], lab)
        lab[~hair | out[lab]] = -1
        return lab

    @functools.lru_cache(None)
    def region(self, name):
        """这一束的遮罩：去掉碎屑、补上针眼大的洞；和别的头发挨着的边磨顺，挨着脸和底色的边照原样。"""
        if name not in self.seeds:
            raise ValueError(f"{self.path} 里没有 {name}")
        m = self.labels == self.names.index(name)
        for part, least in ((m, 500 if self.areas else 80), (~m, 60)):
            lab, _ = label(part)
            size = np.bincount(lab.ravel())
            m = np.where(part & (size[lab] < least), ~m, m)
        if self.stray:
            thick = binary_dilation(binary_opening(m, np.ones((3, self.stray[1]))), iterations=3)
            lab, n = label(m & ~thick)
            top = np.full(n + 1, m.shape[0])
            np.minimum.at(top, lab.ravel(), np.repeat(np.arange(m.shape[0]), m.shape[1]))
            m = m & ~((lab > 0) & (top < self.stray[0])[lab])
        if self.areas:
            return m
        other = binary_dilation(self.hair(self.img) & ~m, iterations=6)
        return np.where(other, gaussian_filter(m.astype(np.float32), 2.5) > .5, m)

    def px(self, P):
        return (self.view.px(P) - self.at0) * self.k

    def rim(self, M, wide, soft, pad):
        """这一束每个像素行从哪列到哪列，抹顺、两边留一点：(行, 左, 右)。"""
        y = np.flatnonzero(M.any(1))
        Y = np.arange(max(y[0] - pad, 0), min(y[-1] + pad, M.shape[0] - 1) + 1)
        ok = M[Y].any(1)
        lo, hi = (np.interp(Y, Y[ok], v[ok]) for v in (M[Y].argmax(1), M.shape[1] - 1 - M[Y][:, ::-1].argmax(1)))
        lo, hi = gaussian_filter1d(minimum_filter1d(lo, wide), soft, mode="nearest") - pad, gaussian_filter1d(maximum_filter1d(hi, wide), soft, mode="nearest") + pad
        return Y.astype(float), np.maximum(lo, 0), np.minimum(hi, M.shape[1] - 1)      # 铺到画外面，贴图就串到别的画上去了

    def reach(self, names, zs, thin=.9):
        """这几束在每个高度从多左到多右（沿画面往右，厘米）；比 thin 厘米还细的丝不算。"""
        m = np.logical_or.reduce([self.region(n) for n in ([names] if isinstance(names, str) else names)])
        O = np.stack([0 * zs, 0 * zs, zs], -1)
        y, k = np.round(self.px(O)[:, 1]).astype(int), np.abs(self.px(O + self.view.r) - self.px(O))[:, 0].mean()
        m = binary_opening(m, np.ones((3, int(thin * k))))
        got = np.array([(np.flatnonzero(m[i])[[0, -1]] if 0 <= i < len(m) and m[i].any() else (np.nan, np.nan)) for i in y], float)
        ok = ~np.isnan(got[:, 0])
        got = np.stack([np.interp(np.arange(len(zs)), np.flatnonzero(ok), got[ok, j]) for j in (0, 1)], -1)
        return np.stack([self.view.base(np.stack([got[:, j], y], -1) / self.k + self.at0) @ self.view.r for j in (0, 1)], -1)

    def outline(self, names, end, zs, thin=.25, wide=5.0, soft=2.5):
        """画面右头（end = 1）或左头（-1）的外轮廓在每个高度伸到多远（厘米），抹成一条顺的线，每个往外翘的卷都在线里面。"""
        e, step = self.reach(names, zs, thin)[:, (end + 1) // 2] * end, np.abs(np.gradient(zs)).mean()
        return gaussian_filter1d(maximum_filter1d(e, max(int(wide / step), 1)), soft / step, mode="nearest")

    def take(self, q, img=None):
        img = self.img if img is None else img
        img = img if img.ndim == 3 else img[..., None]
        return np.stack([map_coordinates(img[..., c], [q[:, 1], q[:, 0]], order=1, mode="nearest") for c in range(img.shape[2])], -1)

    # ---- 一束 ----
    def cut(self, name, under=0, above=None, inset=7, line=4.5, ink=INK):
        """(上色、补好边的图, 透明, 遮罩)：above 是压在它上面的那些束占的地方（同样大小的遮罩），往底下多留 under 个像素，颜色从边上接过去。
        从别的头发中间切开的边往里让 inset 个像素，沿着切口补一道 line 粗的墨线。"""
        self.labels
        full = self.region(name)
        above = np.zeros_like(full) if above is None else above
        y, x = np.flatnonzero(full.any(1)), np.flatnonzero(full.any(0))
        box = tuple(slice(max(q[0] - under - 12, 0), q[-1] + under + 13) for q in (y, x))      # 只算这一块
        R, img = full[box], self.img[box]
        U, far = above[box], np.full(R.shape, 99.0)
        near = binary_opening(self.hair(img) & ~R & ~U, iterations=3)
        if near.any():
            far = distance_transform_edt(~near)
            R = np.where(far < inset + 20, gaussian_filter((R & (far > inset)).astype(np.float32), 2.5) > .5, R)
        M = R | (binary_dilation(R, iterations=under) & U)
        core = binary_erosion(R, iterations=2)
        i = distance_transform_edt(~core, return_distances=False, return_indices=True)
        back = np.clip(2 * i - np.indices(R.shape), 0, np.array(R.shape)[:, None, None] - 1)      # 边外面照镜子翻过去：发丝接着走，不拖成横条
        i = np.where(core[tuple(back)], back, i)
        out = [np.zeros((*full.shape, 3), np.float32), np.zeros(full.shape, np.float32), np.zeros(full.shape, bool)]
        al, solid = gaussian_filter(M.astype(np.float32), 1.0), R
        if self.fade:                                                               # 底色干净的图照颜色的深浅取，边是顺的
            a = np.clip(self.fade(img), 0, 1)
            open_ = far > inset + 5
            al = np.where(binary_dilation(M, iterations=3) & ~binary_erosion(M, iterations=3) & ~U & open_, a, np.where(open_, M & (al > .5), al)).astype(np.float32)
            solid = R & ((a > .9) | binary_erosion(R, iterations=5))      # 边上那一圈掺着底色，颜色从里面接
            ground = np.median(np.concatenate([self.img[:4].reshape(-1, 3), self.img[-4:].reshape(-1, 3)]), 0)
            rimmed = ~binary_erosion(R, iterations=5)[..., None]
            img = np.where(rimmed, np.clip((img - (1 - a[..., None]) * ground) / np.maximum(a, .35)[..., None], 0, 1), img)      # 边上掺进来的底色减掉
        edge, k = distance_transform_edt(~solid, return_indices=True)
        C = np.where(solid[..., None], img, np.where(((edge < 6) & ~U)[..., None], img[tuple(k)], img[tuple(i)]))
        k = np.clip((inset + line - far) / 1.5, 0, 1)[..., None]
        for o, q in zip(out, (C * (1 - k) + np.array(ink, np.float32) * k, al, M)):
            o[box] = q
        return out

    def skin(self, name, depth, rows=20, cols=12, bend=None, clear=(), firm=None, root=None, under=0, above=None, wide=24, soft=16, pad=4, cut={}, layer="front", key=None, **info):
        """沿这一束自己的轮廓铺一张弯片，贴图就是画里那一块原样搬过来：正对着画看，和画一模一样。每个高度从它的左边到右边是 T = 0–1，depth(P, T) 给出各点多深（P 只有 x 和高度可用）；
        bend(G, T) 把铺好的 (行, 列, 3) 再挪一挪；clear = ((表面, 离多远), …) 不许陷进去，firm(G) 给出各点守多严（0–1）。横着按展开的长度匀开。above 是压在它上面的发束占的地方，往底下多伸 under 个像素；cut 是给 cut() 的别的参数。
        贴图沿着画的方向贴，弯片侧过去超过六十来度花纹就拉开了，depth 的两边不要立得太陡。"""
        img, al, M = self.cut(name, under, above, **cut)
        Y, lo, hi = self.rim(M, wide, soft, pad)
        T = np.linspace(0, 1, 65)
        q = np.stack(np.broadcast_arrays(lo[:, None] + (hi - lo)[:, None] * T, Y[:, None]), -1)[::3]
        t, q0 = np.tile(T, len(q)), q.reshape(-1, 2) / self.k + self.at0
        P = self.view.base(q0)
        for _ in range(4):
            P = self.view.at(q0, depth(P, t))
        G = P.reshape(*q.shape[:2], 3)
        if bend:
            G = bend(G, T)
        hold = firm(G) if firm else 1
        for field, gap in clear:
            g, n = field.sd(G.reshape(-1, 3))
            push = np.clip((gap(G.reshape(-1, 3)) if callable(gap) else gap) - g, 0, None).reshape(q.shape[:2]) * hold
            G = G + n.reshape(G.shape) * np.maximum(push, gaussian_filter(push, (6, 6), mode="nearest"))[..., None]
        if root:                                                                        # 发根：(表面, 最上面几厘米[, 顶上离表面几厘米])，这一截贴回表面，不从侧面看出一个角；顶上不给就钻进去一点
            sit = root[2] if len(root) > 2 else -.3
            z = G[..., 2].ravel()
            k = smooth((z - z.max()) / root[1] + 1)
            for _ in range(4):
                g, n = root[0].sd(G.reshape(-1, 3))
                G = G - (n * (np.maximum(g - (.3 + (sit - .3) * k), 0) * k)[:, None]).reshape(G.shape)
        L = np.concatenate([np.zeros((len(G), 1)), np.cumsum(np.linalg.norm(np.diff(G, axis=1), axis=2), 1)], 1)
        s = np.linspace(0, 1, cols + 1)
        S = gaussian_filter1d(np.array([np.interp(s, l / l[-1], T) for l in L]), 5, axis=0, mode="nearest")
        X = np.array([[np.interp(a, T, x[:, k]) for k in range(5)] for a, x in zip(S, np.concatenate([G, q], -1))]).transpose(0, 2, 1)
        D = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(X[..., :3], axis=0), axis=2).mean(1))])
        i = np.interp(np.linspace(0, D[-1], rows + 1), D, np.arange(len(D)))
        k, r = np.minimum(i.astype(int), len(D) - 2), (i - np.minimum(i.astype(int), len(D) - 2))[:, None, None]
        node = X[k] * (1 - r) + X[k + 1] * r
        y0, x0, y1, x1 = int(Y[0]), max(int(lo.min()), 0), int(Y[-1]) + 1, min(int(hi.max()) + 2, M.shape[1])
        crop = np.concatenate([img[y0:y1, x0:x1], al[y0:y1, x0:x1, None]], -1).astype(np.float32)
        p = node[..., 3:] - [x0, y0]
        show = maximum_filter(crop[..., 3], 5)

        def seen(r, c):
            a = p[r:r + 2, c:c + 2].reshape(4, 2)
            (l, t), (e, b) = np.floor(np.clip(a.min(0), 0, None)).astype(int), np.ceil(a.max(0)).astype(int) + 1
            return (show[t:b, l:e] > .3).any()
        v = node.reshape(-1, 5)[:, :3]
        F = LK.lattice(rows, cols, v, self.view.f)
        used, F = np.unique(np.array([F[r * cols + c] for r in range(rows) for c in range(cols) if seen(r, c)]), return_inverse=True)
        side, t = (a.ravel() for a in np.meshgrid(s, np.linspace(0, 1, rows + 1)))
        return dict(name=name, piece=LK.Piece(name, crop, np.zeros(97), np.ones(97), own=True), key=key or name, grid=(node[..., :3], p / [x1 - x0 - 1, y1 - y0 - 1]), v=v[used], f=[[int(i) for i in f] for f in F.reshape(-1, 4)], xv=(p / [x1 - x0 - 1, y1 - y0 - 1]).reshape(-1, 2)[used],
                    u=t[used], side=side[used], frame=HR.Frame(None, node[:, cols // 2, :3], up=self.view.f), width=30.0, layer=layer, **info)

    # ---- 一大张 ----
    @functools.lru_cache(None)
    def masks(self, names, trim):
        """(这几束合起来的遮罩, 图：束外面顺着发丝上下接过去，不沾底色)。"""
        self.labels
        m = np.zeros(self.img.shape[:2], bool)
        for n in names:
            m |= self.region(n)
        good = m & (self.fade(self.img) > .9 if self.fade else self.hair(self.img))      # 补上的针眼、发丝之间一两个像素宽的缝、边上掺了底色的一圈，颜色都从旁边接
        m = binary_closing(m, iterations=5 if trim else 2) | m
        i = distance_transform_edt(~binary_erosion(good, iterations=6), sampling=(.15, 1), return_distances=False, return_indices=True)
        k = np.clip(distance_transform_edt(good) / 2.5, 0, 1)[..., None]
        return gaussian_filter((binary_erosion(m, iterations=trim) if trim else m).astype(np.float32), 2 if trim else 1), self.img * k + gaussian_filter(self.img[tuple(i)], (3, 0, 0)) * (1 - k)

    def look(self, P, N, names, trim=4):
        """模型上的点在这张画里：(颜色, 多正对镜头, 落在 names 这几束里的程度)。trim 是束的边上不取的一圈。"""
        q = self.px(P)
        soft, img = self.masks(tuple(names), trim)
        on = (q[:, 0] > 1) & (q[:, 1] > 1) & (q[:, 0] < self.img.shape[1] - 2) & (q[:, 1] < self.img.shape[0] - 2)
        return self.take(q, img), facing(N, self.view.f), self.take(q, soft)[:, 0] * on


def brim(m, side, tuck=0.0, more=()):
    """skin 铺出来的一束，画出来的边（side：0 左 1 右）在每一排上落在哪：(排号, 点, [贴图坐标, 再往里 more 厘米处的贴图坐标 …])。tuck 是从边线往里让多少厘米。"""
    P, X = m["grid"]
    al, t, n = m["piece"].img[..., 3], np.linspace(0, P.shape[1] - 1, 481), np.arange(P.shape[1])
    lim = np.array([al.shape[1] - 1, al.shape[0] - 1])
    rows, a, u = [], [], []
    for k in range(len(P)):
        at = lambda A, s: np.stack([np.interp(s, n, A[k, :, c]) for c in range(A.shape[2])], -1)
        i, p = np.round(np.clip(at(X, t), 0, 1) * lim).astype(int), at(P, t)
        on = np.flatnonzero(al[i[:, 1], i[:, 0]] > .5)
        if not len(on):
            continue
        on = max(np.split(on, np.flatnonzero(np.diff(on) > 2) + 1), key=len)              # 旁边散开的小绺不算，只认最宽的那一段
        w = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])
        wide = .9 * (w[on[-1]] - w[on[0]])
        s = np.interp([w[on[-side]] + min(tuck + c, wide) * (-1 if side else 1) for c in (0, *more)], w, t)
        rows.append(k), a.append(at(P, s[:1])[0]), u.append(at(X, s))
    return np.array(rows), np.array(a), np.array(u).transpose(1, 0, 2)


def seam(m, side, field, top, bottom, gap=.1, back=.6, cols=4, tip=4.5):
    """一束的外缘往里卷，接到 field 表面上：从背后看过去是头发翻过去的样子，不透光。贴图从边线起往里镜过来，发丝跟这一束是连着的。
    top、bottom 是只接这两个高度之间，两头都收成尖。"""
    rows, a, U = brim(m, side, .3, np.arange(1.0, 7.0))
    on = (a[:, 2] < top) & (a[:, 2] > bottom)
    ease = lambda q: gaussian_filter1d(q[on], 1.2, axis=0, mode="nearest")
    a, U, back_of = ease(a), np.array([ease(u) for u in U]), ease(brim(m, side, 1.5)[1])
    b, k = a - [0, back, 0], len(a)
    for _ in range(4):
        d, n = field.sd(b)
        b = b - n * (d - gap)[:, None]
    b = a + (b - a) * (smooth((a[:, 2] - bottom) / tip) * smooth((top - a[:, 2]) / 3))[:, None]
    far = np.linalg.norm(b - a, axis=1)
    c = a + unit(a - back_of) * (.45 * far)[:, None]                               # 顺着这一束的弧面卷过去
    s = np.linspace(0, 1, cols + 1)
    v = (1 - s)[:, None, None] ** 2 * a + 2 * (s * (1 - s))[:, None, None] * c + s[:, None, None] ** 2 * b
    q = 1.12 * far[None] * s[:, None]
    i = np.minimum(q.astype(int), len(U) - 2)
    r = (q - i)[..., None]
    xv = U[i, np.arange(k)[None]] * (1 - r) + U[i + 1, np.arange(k)[None]] * r
    f = LK.lattice(cols, k - 1, v.reshape(-1, 3), field.sd(v[cols // 2, k // 2][None])[1][0])
    # 边线上每一排取到的颜色一深一浅，直接贴是一排细横纹：先取出来单独成一条，顺着长度抹匀
    crop = m["piece"].img
    at = RegularGridInterpolator([np.linspace(0, 1, n) for n in crop.shape[:2]], crop[..., :3])
    X = gaussian_filter1d(np.array([[np.interp(np.linspace(0, cols, 40), np.arange(cols + 1), xv[:, j, c]) for c in (1, 0)] for j in range(k)]), 1.0, axis=0, mode="nearest")
    img = np.stack([at(np.clip(X[j].T, 0, 1)) for j in range(k)])
    img = np.stack([np.stack([np.interp(np.linspace(0, k - 1, 6 * k), np.arange(k), col) for col in ch.T], -1) for ch in img.transpose(2, 0, 1)], -1)
    img = gaussian_filter1d(img, 10, axis=0, mode="nearest")
    n, key = m["name"] + "_seam", m["key"] + "_seam"
    p = LK.Piece(n, np.concatenate([img, np.ones((*img.shape[:2], 1))], -1).astype(np.float32), np.zeros(97), np.ones(97), own=True)
    return dict(m, name=n, piece=p, key=key, v=v.reshape(-1, 3), f=f, xv=np.stack([np.repeat(s, k), np.tile(np.linspace(0, 1, k), cols + 1)], -1), u=np.tile(np.linspace(0, 1, k), cols + 1), side=np.repeat(s, k), dim=np.repeat(.92 - .3 * s, k))


def normals(G, out=None, size=None):
    """铺开的点阵 (行, 列, 3) 每一点的朝向；朝 out 那一侧，不给就朝外。size = (行, 列)：再匀到这么大一张图上。"""
    N = np.cross(np.gradient(G, axis=0), np.gradient(G, axis=1))
    P = G.reshape(-1, 3)
    n = N.reshape(-1, 3)
    N = unit(n * np.sign((n @ out).mean() if out is not None else (n * (P - P.mean(0))).sum(1).mean())).reshape(N.shape)
    if size:
        t, s = np.meshgrid(*(np.linspace(0, 1, k) for k in size), indexing="ij")
        N = RegularGridInterpolator([np.linspace(0, 1, k) for k in G.shape[:2]], N)(np.stack([t.ravel(), s.ravel()], -1))
    return unit(N.reshape(-1, 3))


def blend(P, N, arts, trim=4):
    """表面上的点从几张画里取色，谁正对谁说了算。arts 是 [(Art, [束名, …], 倍数（或者函数(点, 朝向) -> 分量，不看正不正对）, 画和模型宽窄不一样时先把点挪到画里的位置（没有给 None）, 这张画单独的 trim), …]。返回 (颜色 × 分量 的和, 分量的和, 落在束里的程度)。"""
    n = len(P)
    C, S, on, all_ = np.zeros((n, 3), np.float32), np.zeros(n, np.float32), np.zeros(n), np.full(n, 1e-9)
    for a, names, gain, *fit in arts:
        c, k, m = a.look(fit[0](P) if fit and fit[0] else P, N, names, fit[1] if len(fit) > 1 else trim)
        k = gain(P, N) if callable(gain) else k * gain ** SHARP
        C, S = C + c * (k * m)[:, None], S + k * m
        on, all_ = on + k * m, all_ + k
    return C, S, on / all_


def snap(want, tone, cm, reach=1.6, step=.08, room=None, near=1.4):
    """剪口跟着画里的墨线走：want 是每个像素离想剪的线多少厘米（正的留下），tone 是画的明暗（透明的地方 0），cm 是一个像素竖着、横着多少厘米。
    沿着想剪的线，两边 reach 厘米以内挑一条最暗、又不乱拐的路，返回离新剪口多少厘米。room 给出每个像素那里往留下的一边最多挪几厘米，往另一边最多 near（再过去就没有面了）；不给就两边都是 reach。"""
    from scipy.spatial import cKDTree
    from skimage.measure import find_contours
    out, cm = want.copy(), np.array(cm)
    if want.min() > 0:
        return out
    tone, off = gaussian_filter(tone, .7), np.arange(-reach, reach + 1e-6, step)
    Q, N, D = [], [], []
    for c in find_contours(want, 0):
        c = c * cm
        L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))])
        if L[-1] < 1:
            continue
        t = np.arange(0, L[-1], step)
        q = gaussian_filter1d(np.stack([np.interp(t, L, c[:, i]) for i in (0, 1)], -1), 5, axis=0, mode="nearest")
        n = unit(np.gradient(q, axis=0) @ [[0, 1], [-1, 0]])
        n *= np.sign(map_coordinates(want, ((q + n * .3) / cm).T, order=1, mode="nearest").mean() - map_coordinates(want, ((q - n * .3) / cm).T, order=1, mode="nearest").mean())
        p = q[:, None] + n[:, None] * off[None, :, None]
        cost = map_coordinates(tone, (p.reshape(-1, 2) / cm).T, order=1, mode="nearest").reshape(len(q), len(off)) + .10 * (off / reach) ** 2
        if room is not None:
            cost += 1e3 * ((off < -near) | (off > map_coordinates(room, (q / cm).T, order=1, mode="nearest")[:, None] + step / 2))
        best, back, wide = cost.copy(), np.zeros(cost.shape, int), 2
        for i in range(1, len(q)):
            r = np.pad(best[i - 1], wide, constant_values=1e9)
            r = np.stack([r[wide + j:wide + j + len(off)] + .10 * abs(j) for j in range(-wide, wide + 1)])
            k = r.argmin(0)
            best[i] += r[k, np.arange(len(off))]
            back[i] = np.clip(np.arange(len(off)) + k - wide, 0, len(off) - 1)
        k = [int(best[-1].argmin())]
        for i in range(len(q) - 1, 0, -1):
            k.append(back[i, k[-1]])
        Q.append(q), N.append(n), D.append(gaussian_filter1d(off[k[::-1]], 1.5, mode="nearest"))
    if Q:
        Q, N, D = map(np.concatenate, (Q, N, D))
        at = np.argwhere(np.abs(want) < reach * 1.5)
        d, i = cKDTree(Q).query(at * cm)
        i = np.minimum(i, len(Q) - 1)
        out[tuple(at.T)] = ((at * cm - Q[i]) * N[i]).sum(1) - D[i]
    return out


def band(grid, arts, name, rows=16, cols=48, size=(1536, 512), trim=0, up=None, keep=None, comb=0.0, layer="long", **info):
    """一张弯片，也可以是绕回来的一圈：grid(s, t) 给出横着 s、从上往下 t（都是 0–1）的点。贴图从几张画里取，谁正对谁说了算；剪边照画里的形状。
    up(s) 顶上往别的发束底下再伸多少（占高的几成）；comb 画没画到顶时，把每一列紧挨着空处的这么长一截（占高的几成）顺着发丝拉长，一直接到最上面；keep(P, s, t) 要剪掉一部分时给出每点离剪口多少厘米（正的留下）和剪口最多能挪几厘米，实际的剪口挪到近旁画里的墨线上。"""
    W, Hh = size
    s, t = (a.ravel() for a in np.meshgrid(np.linspace(0, 1, cols + 1), np.linspace(0, 1, rows + 1)))
    v = grid(s, t)
    S_, T_ = np.meshgrid(np.linspace(0, 1, W), np.linspace(0, 1, Hh))
    P = RegularGridInterpolator((np.linspace(0, 1, rows + 1), np.linspace(0, 1, cols + 1)), v.reshape(rows + 1, cols + 1, 3))(np.stack([T_.ravel(), S_.ravel()], -1))      # 顶点之间走直线，和铺出来的面一样
    g = v.reshape(rows + 1, cols + 1, 3)
    N = normals(g, size=(Hh, W))
    C, S, M = blend(P, normals(gaussian_filter(g, (2.5, 1.5, 0), mode="nearest"), size=(Hh, W)), arts, trim)      # 换画的地方照抹平了的朝向，不然东一块西一块
    ok = (S > .2 ** SHARP).reshape(Hh, W)
    i = distance_transform_edt(~binary_erosion(ok, iterations=2), sampling=(.15, 1), return_distances=False, return_indices=True)
    img = (C / np.maximum(S, 1e-12)[:, None]).reshape(Hh, W, 3)[tuple(i)]
    al = M.reshape(Hh, W)
    if comb:
        first = np.where((al[:Hh // 3] > .95).any(0), (al[:Hh // 3] > .95).argmax(0) + .008 * Hh, 0.0)      # 让过画里的外轮廓线
        first, r = gaussian_filter(first, .02 * W, mode="nearest"), np.arange(Hh)[:, None]
        q = [np.where(r < first + comb * Hh, first + r * (comb * Hh / (first + comb * Hh)), r), np.broadcast_to(np.arange(W), (Hh, W))]
        img = np.stack([map_coordinates(img[..., k], q, order=1, mode="nearest") for k in range(3)], -1)
        al = np.where(r < first, 1.0, np.maximum(al, (r < first + comb * Hh) * map_coordinates(al, q, order=1, mode="nearest")))
    if up is not None:                                                              # 每一列从最上面那个露头的地方再往上接
        first = np.where((al > .5).any(0), (al > .5).argmax(0), Hh)
        al = np.maximum(al, (np.arange(Hh)[:, None] > first - up(np.linspace(0, 1, W)) * Hh) & (np.arange(Hh)[:, None] <= first + 2))
    if keep is not None:
        q = P.reshape(Hh, W, 3)
        want, room = (np.reshape(a, (Hh, W)) for a in keep(P, S_.ravel(), T_.ravel()))
        k = snap(want, img @ LUM * (al > .5), [np.linalg.norm(np.diff(q, axis=i), axis=2).mean() for i in (0, 1)], reach=room.max(), room=room)
        al = al * np.clip(k / .1 + .5, 0, 1)
        line = np.clip((INK_W - k) / .06 + .5, 0, 1)[..., None]                       # 剪出来的边补一道墨线，和画里的边一样
        img = img * (1 - line) + np.array(INK, np.float32) * line
    lab, _ = label(al > .35)                                                        # 剪断了连不上大块的碎片不要
    size = np.bincount(lab.ravel())
    al = gaussian_filter((al * ((lab == 0) | (size[lab] > .02 * size[1:].max()))).astype(np.float32), 1.0)
    n = N.reshape(Hh, W, 3)
    p = LK.Piece(name, np.concatenate([img, al[..., None]], -1).astype(np.float32), np.zeros(97), np.ones(97), own=True)
    near = binary_dilation(al > .3, iterations=2)
    cut = lambda k, i, m: slice(int(i / k * (m - 1)), int(math.ceil((i + 1) / k * (m - 1))) + 1)
    F = LK.lattice(rows, cols, v, n[int((rows // 2 + .5) / rows * (Hh - 1)), int((cols // 2 + .5) / cols * (W - 1))])
    F = [F[r * cols + c] for r in range(rows) for c in range(cols) if near[cut(rows, r, Hh), cut(cols, c, W)].any()]
    if comb:                                                                        # 接到发旋的那一截越收越拢，有几片会折过去、背朝外：都翻到朝头外面
        F = [f if t[f[0]] > .3 or np.dot(np.cross(v[f[2]] - v[f[0]], v[f[3]] - v[f[1]]), v[f].mean(0) - (0, -2.5, 12.0)) >= 0 else f[::-1] for f in map(list, F)]
    used, F = np.unique(np.array(F), return_inverse=True)
    at = np.stack([np.round(t * (Hh - 1)), np.round(s * (W - 1))]).astype(int)
    return dict(name=name, piece=p, key=name, v=v[used], f=[[int(i) for i in f] for f in F.reshape(-1, 4)], xv=np.stack([s, t], -1)[used], u=t[used], side=s[used], own_n=n[tuple(at)][used],
                frame=HR.Frame(None, grid(np.full(12, .3), np.linspace(.02, 1, 12)), up=n[Hh // 2, int(.3 * W)]), width=30.0, layer=layer, **info)


def curls(art, names, end, foot, out, ext, zs, bury=2.0, pad=.4, wave=(.9, 17.0, 0.0), rows=30, cols=3, res=20, name="curls", key=None, layer="long", **info):
    """外轮廓上往外翘的那些卷，立在大面上的一片：转到边上时正好侧对着镜头，露出来的就是画里的外轮廓，而不是大面切出来的一刀。
    图是画面 end 那一头的外轮廓拉直了的一条。zs 是从上到下每一排的高度，foot 和 out 是每一排的脚落在哪、朝哪边伸，ext 伸出去几厘米，bury 埋进大面几厘米；wave = (左右摆几厘米, 多长一个来回, 从哪开始)。res 是每厘米几个像素。"""
    z = np.linspace(zs[0], zs[-1], int(res * (zs[0] - zs[-1])))
    e, x = art.outline(names, end, z), np.linspace(0, 1, int(res * (bury + ext.max() + pad)))
    far = np.interp(-z, -zs, ext)[:, None]
    P = (e[:, None] - far - bury + x * (bury + far + pad))[..., None] * end * art.view.r + z[:, None, None] * np.array([0, 0, 1.0])
    q = art.px(P.reshape(-1, 3))
    img, al, _ = art.cut(names, inset=0, line=0) if isinstance(names, str) else [sum(k) for k in zip(*(art.cut(n, inset=0, line=0) for n in names))]
    al = np.pad(al[:, 2:-2], ((0, 0), (2, 2)))                                      # 画到图边上的卷，到边为止
    crop = np.concatenate([art.take(q, img), art.take(q, al)], -1).reshape(len(z), len(x), 4).astype(np.float32)
    deep = x * (bury + far + pad)                                                   # 埋在大面里的那条边也照画里的墨线剪，从大面的空当里看见时是一绺一绺的
    side = np.minimum(q[:, 0], art.img.shape[1] - 1 - q[:, 0]).reshape(deep.shape) * deep[:, -1].mean() / np.abs(np.ptp(q[:, 0].reshape(deep.shape), 1)).mean()      # 离画的边框几厘米：卷画出了边框的，不留框切出来的直边
    k = snap(np.minimum(deep, side) - bury / 2, crop[..., :3] @ LUM * (crop[..., 3] > .5), [1 / res, deep[:, -1].mean() / len(x)], reach=bury / 2)
    line = np.clip((INK_W - k) / .06 + .5, 0, 1)[..., None]
    crop = np.concatenate([crop[..., :3] * (1 - line) + np.array(INK, np.float32) * line, crop[..., 3:] * np.clip(k / .1 + .5, 0, 1)[..., None]], -1).astype(np.float32)
    lab, _ = label(binary_erosion(crop[..., 3] > .35, iterations=2))                 # 剪断了的、只连着一丝的小碎片不要
    crop[..., 3] *= binary_dilation((lab > 0) & (np.bincount(lab.ravel())[lab] > 14 * res * res), iterations=4)
    s, t = np.linspace(0, 1, cols + 1), np.linspace(0, 1, rows + 1)
    zr = np.interp(t, np.linspace(0, 1, len(zs)), zs)
    F0, O, E = np.stack([np.interp(-zr, -zs, foot[:, k]) for k in range(3)], -1), unit(np.stack([np.interp(-zr, -zs, out[:, k]) for k in range(3)], -1)), np.interp(-zr, -zs, ext)
    side = np.cross([0, 0, 1.0], O)
    bend = wave[0] * np.sin(2 * math.pi * (zr / wave[1]) + wave[2])[:, None] * s ** 1.5 * (E / max(ext.max(), 1e-6))[:, None]
    v = (F0[:, None] + O[:, None] * (s * (bury + E[:, None] + pad) - bury)[..., None] + side[:, None] * bend[..., None]).reshape(-1, 3)
    S, T = (a.ravel() for a in np.meshgrid(s, (zs[0] - zr) / (zs[0] - zs[-1])))
    show = maximum_filter(crop[..., 3], 5)
    F = LK.lattice(rows, cols, v, side[rows // 2])
    cell = lambda k, i, n: slice(int(i / k * (n - 1)), int(math.ceil((i + 1) / k * (n - 1))) + 1)
    F = [F[r * cols + c] for r in range(rows) for c in range(cols) if (show[slice(int(T[r * (cols + 1)] * (len(z) - 1)), int(T[(r + 1) * (cols + 1)] * (len(z) - 1)) + 2), cell(cols, c, len(x))] > .3).any()]
    used, F = np.unique(np.array(F), return_inverse=True)
    return dict(name=name, piece=LK.Piece(key or name, crop, np.zeros(97), np.ones(97), own=True), key=key or name, v=v[used], f=[[int(i) for i in f] for f in F.reshape(-1, 4)], xv=np.stack([S, T], -1)[used], u=np.clip(T, .01, 1)[used], side=np.zeros(len(used)),
                frame=HR.Frame(None, F0[::3], up=O[rows // 2]), width=30.0, layer=layer, **info)


def plait(shell, path, art, part, start, tall=.36, lift=.05, dive=(1.8, .7), name="braid", cols=10, step=.8, layer="braid", **info):
    """把一条画直了的辫子贴在沿 path 走的两道并排的鼓起上。画从左边 start 那一列（正后方）到右边收细的那头（太阳穴），path 从正中往两头各贴一遍，左右对称；粗细照画的比例。
    tall 鼓多高（和宽之比），lift 离头面多远，dive = (最后几厘米往下沉, 沉多少)：两头钻到鬓发底下。"""
    img, al, M = art.cut(part)
    x1 = np.flatnonzero(M.any(0))[-1] - 4
    lo, hi = (np.where(M.any(0), v, M.shape[0] // 2).astype(float)[start:x1] for v in (M.argmax(0), M.shape[0] - 1 - M[::-1].argmax(0)))
    lo, hi = gaussian_filter1d(minimum_filter1d(lo, 120), 30, mode="nearest") - 5, gaussian_filter1d(maximum_filter1d(hi, 120), 30, mode="nearest") + 5
    y0, y1, n = int(lo.min()), int(hi.max()) + 1, x1 - start
    fr = HR.Frame(shell, path)
    L = fr.s[-1] / 2
    px, rows = n / L, int(math.ceil(L / step))
    r, v = np.linspace(0, L, rows + 1), np.linspace(0, 1, cols + 1)
    a, b = (np.interp(r * px, np.arange(n), q) for q in (lo, hi))
    mid, f = ((lo + hi) / 2).mean(), (b - a)[:, None, None] / px
    y = a[:, None] + (b - a)[:, None] * v
    h = np.where((v == 0) | (v == 1), 0, np.where(v == .5, .60, .60 + .40 * np.sin(np.pi * (v * 2 % 1)))) * np.sin(np.pi * v) ** .45      # 两道鼓起，中间一道沟
    sink = lift - dive[1] * np.interp(L - r, (0, dive[0]), (1, 0))[:, None, None]
    V, N, X, U, F = [], [], [], [], []
    for side in (1, -1):
        u = .5 + side * r / L / 2
        C, T, nn, b_, _ = fr.at(u)
        up = b_ * np.sign(b_[:, 2:3].mean())
        P = C[:, None] + up[:, None] * ((mid - y) / px)[..., None] + nn[:, None] * (h[None, :, None] * tall * f + sink)
        G = LK.lattice(rows, cols, P.reshape(-1, 3), nn[rows // 2])
        F += [[i + len(V) * (rows + 1) * (cols + 1) for i in g] for g in G]
        V.append(P.reshape(-1, 3)), U.append(np.repeat(u, cols + 1))
        X.append(np.stack([np.broadcast_to((r * px / n)[:, None], y.shape), (y - y0) / (y1 - y0)], -1).reshape(-1, 2))
        N.append(unit(up[:, None] * (.5 - v)[None, :, None] * 1.3 + nn[:, None] * (.55 + .45 * h)[None, :, None]).reshape(-1, 3))
    crop = np.concatenate([img[y0:y1, start:x1], al[y0:y1, start:x1, None]], -1).astype(np.float32)
    return dict(name=name, piece=LK.Piece(name, crop, np.zeros(97), np.ones(97), own=True), key=name, v=np.concatenate(V), f=F, xv=np.concatenate(X), u=np.concatenate(U), frame=fr, width=float(f.max()), n=np.concatenate(N), dim=np.ones(sum(map(len, V))), layer=layer, **info)


def dome(shell, arts, low, name="dome", rows=16, cols=48, size=(1792, 640), span=(-180, 180), whorl=(1.3, .7), rim=3, edge=None, hug=None, hole=None, mold=None, layer="top", **info):
    """头顶到后脑勺一整张，从发旋铺到 low = ((方位, 高度), …)。arts 是 [(Art, [束名, …], 倍数), …]，谁正对谁说了算；画里看不到的地方顺着发丝方向接过去。
    edge = ([画, …], ((方位, 高度), …))：剪边照这几张画里的发际线，这条线以上的不剪。
    hug = (头面, 离多远, 函数(方位, 高度) -> 0–1)：太阳穴那一段收到贴着皮肤，让位给盖在外面的发束。
    hole(点) -> 0–1：哪里不铺（0），比如耳朵底下。mold(点) -> 点：最后再挪一挪（花压着的地方往里让），画照挪完的样子贴。"""
    e = PchipInterpolator(*zip(*low))
    rows_z = shell._q[:, 0]

    def grid(az, v):
        """方位、从发旋往下走了几成 -> 点。"""
        zl = e(np.abs(az))
        r0 = np.interp(zl, rows_z, shell._r)
        r = r0 + (shell.n - 1.0005 - r0) * (1 - v) ** 1.35                          # 靠近发旋的几排收紧
        p = shell.base(np.abs(az), r)
        p[:, 0] = np.abs(p[:, 0]) * np.where(az < 0, -1, 1)
        if hug:
            k = hug[2](np.abs(az), p[:, 2])
            on = k > 0
            d, n = hug[0].sd(p[on])
            p[on] -= n * (np.clip(d - hug[1], 0, None) * k[on])[:, None]
        return mold(p) if mold else p
    W, Hh = size
    A, V = np.meshgrid(np.linspace(*span, W), np.linspace(0, 1, Hh))
    P = grid(A.ravel(), V.ravel())
    N = normals(P.reshape(Hh, W, 3))                                                # 朝向看铺好的面：贴着头皮的地方外壳给的不准
    top = shell.sd(P)[1]
    N = unit(N + (top - N) * smooth((.06 - V.ravel()) / .04)[:, None])               # 发旋那一圈点挤在一起，算不准
    C, S, _ = blend(P, N, arts, 1)
    img = (C / np.maximum(S, 1e-12)[:, None]).reshape(Hh, W, 3)
    ring = lambda a: np.pad(a, ((0, 0), (W // 4, W // 4)) + ((0, 0),) * (a.ndim - 2), mode="wrap")
    ok = distance_transform_edt(ring((S > .12 ** SHARP).reshape(Hh, W)))            # 离看不到的地方多远；边上那一圈画得暗，不往外接
    i = distance_transform_edt(ok < rim, sampling=(1, 9), return_distances=False, return_indices=True)
    ok, far = ok[:, W // 4:-(W // 4), None], gaussian_filter(ring(img)[tuple(i)], (1, 5, 0))[:, W // 4:-(W // 4)]
    img = far + (img - far) * np.clip(ok / rim, 0, 1)
    r = np.linalg.norm(P - grid(np.zeros(1), np.zeros(1)), axis=1).reshape(Hh, W)
    img = img * (1 - (1 - whorl[1]) * np.exp(-(r / whorl[0]) ** 2)[..., None] * np.array([.5, 1, 1.1]))      # 往里压深，还是橙红，不发灰
    az, vs = np.meshgrid(np.linspace(*span, cols + 1), np.linspace(0, 1, rows + 1))
    v = grid(az.ravel(), vs.ravel())
    xv = np.stack([(az.ravel() - span[0]) / (span[1] - span[0]), vs.ravel()], -1)
    al = np.ones((Hh, W))
    if edge:
        on = blend(P, N, edge[0], 0)[2]
        al = np.maximum(gaussian_filter(on.reshape(Hh, W).astype(np.float32), 1.5), smooth((P[:, 2] - np.interp(np.abs(A.ravel()), *zip(*edge[1]))) / .3 + .5).reshape(Hh, W))
    if hole:
        al = al * hole(P).reshape(Hh, W)
    p = LK.Piece(name, np.concatenate([img, al[..., None]], -1).astype(np.float32), np.zeros(97), np.ones(97), own=True)
    j = (rows // 2) * (cols + 1) + cols // 2
    fr = HR.Frame(shell, grid(np.zeros(12), np.linspace(.02, 1, 12)))
    return dict(name=name, piece=p, key=name, v=v, f=LK.lattice(rows, cols, v, shell.sd(v[j][None])[1][0]), xv=xv, u=vs.ravel(), frame=fr, width=30.0, grid=(rows + 1, cols + 1), layer=layer, **info)
