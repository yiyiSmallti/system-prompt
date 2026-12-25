"""把拆层原画里的连帽衫、帽子贴到模型上，做法和 wear.py 一样：形体是模型的，颜色、折影、口袋和线是画里的。

    python wear_deepseek.py          # 重新烘 art/deepseek/wear_hoodie.png、wear_hood.png；衣服、帽子的形或者站姿改过以后要再跑一次

连帽衫左右共用一份贴图，按她左手那边烘。画里盖在布上的东西（抽绳、绣花、鳍、眼睛、帽口白边）模型都有自己的一件，先从画里抠掉再补平。"""
import os
import sys

import numpy as np
from PIL import Image
from scipy.ndimage import binary_dilation, binary_erosion, gaussian_filter, gaussian_filter1d, grey_closing

import art_deepseek as ART
import wear as W
import whale as WH

OUT = ART.HERE
K, FOOT, CHIN, UP = 14.818, 1938.0, 129.056, 1.04       # 连帽衫那几张一厘米多少像素、脚底在哪一行；下巴多高、头放大多少
ZS = np.arange(58.0, 130.0, .5)
row = lambda z: FOOT - K * z
W_ = 2048                                               # 贴图边长，whale.TEX


def read(name):
    a = np.asarray(Image.open(f"{OUT}/{name}.jpg").convert("RGB"), np.float32) / 255
    bg = np.median(np.concatenate([a[:16].reshape(-1, 3), a[-16:].reshape(-1, 3)]), 0)
    return a, np.abs(a - bg).max(-1) > .16


def line(pts, r):
    """折线在每一行的列。"""
    p = np.array(pts, float)
    p = p[np.argsort(p[:, 1])]
    return np.interp(r, p[:, 1], p[:, 0])


def cloth(a, low=.50, high=.80):
    """浅蓝的布：墨线、白边、里子、深蓝的鳍都不算。"""
    r, b = a[..., 0], a[..., 2]
    return (b > .84) & (r > low) & (r < high) & (b - r > .13)


def piece(uv, f, box, v=None):
    """贴图上落在 box（像素：左、上、宽、高）里的面；给了 v 就只要她左手那半身的（左右共用一份贴图）。"""
    q = np.where(f >= 0, f, f[:, :1])
    c = uv[q].mean(1) * [W_, -W_] + [0, W_]
    x, y, w, h = box
    ok = (c[:, 0] > x) & (c[:, 0] < x + w) & (c[:, 1] > y) & (c[:, 1] < y + h)
    return f[ok & (v[q, 0].mean(1) > 0) if v is not None else ok]


# ---- 连帽衫 ---------------------------------------------------------------------------------------------
# hoodie_f 右半张：拉链外沿、袖子贴身那条线、袖子外沿；hoodie_b 左半张是她的左手，后背和袖子之间那条线
IN = [(819, 168), (836, 296), (843, 382), (852, 467), (879, 581), (930, 660), (948, 700), (958, 745), (968, 790)]
OUTER = [(866, 180), (876, 201), (900, 296), (927, 400), (986, 474), (1043, 553), (1074, 617), (1126, 638), (1146, 681), (1146, 720), (1130, 800)]
CUFF = [(970, 800), (985, 770), (1010, 735), (1040, 715), (1075, 702), (1110, 704), (1130, 730), (1254, 740), (1254, 900), (970, 900)]
FIN = [(872, 250), (908, 250), (960, 300), (1032, 400), (1032, 440), (960, 440), (905, 400)]
BACK_IN = [(340, 305), (380, 335), (402, 385), (396, 450), (385, 500), (340, 640), (300, 740), (286, 800), (286, 850)]
BACK_OUT = [(470, 188), (400, 205), (372, 235), (335, 305), (290, 385), (240, 480), (195, 560), (150, 610), (143, 640), (110, 680), (108, 710), (130, 800)]
BACK_CUFF = [(100, 716), (130, 712), (165, 730), (200, 765), (240, 790), (285, 800), (285, 900), (0, 900), (0, 716)]
SIDE_L = [(520, 180), (494, 229), (480, 362), (473, 482), (460, 567), (463, 632), (494, 672)]            # mid_l：她左胳膊，左边朝前
SIDE_R = [(600, 180), (632, 217), (663, 362), (687, 482), (699, 579), (684, 651), (651, 689)]
# 画里袖子的中线，从袖口缝往肩头
FRONT_AXIS = [(1045, 740), (1012, 690), (968, 600), (928, 500), (896, 400), (868, 300), (850, 205)]
BACK_AXIS = [(209, 745), (238, 690), (283, 600), (323, 500), (352, 400), (375, 320), (392, 225)]
SIDE_AXIS = [(572, 684), (580, 560), (578, 450), (572, 330), (566, 200)]
SIDE_FIN = [(530, 282), (590, 282), (650, 340), (674, 430), (668, 516), (630, 516), (560, 440), (534, 370)]


def edges(a, ok, start, stop, step=1):
    """每一行从 start 往 stop 走，头一段够宽的布从哪一列开始。"""
    out = []
    for r in range(len(a)):
        q = ok[r, start:stop:step]
        run = np.convolve(q, np.ones(9), "valid") >= 9
        out.append(start + step * int(np.argmax(run)) if run.any() else np.nan)
    out = np.array(out, float)
    good = ~np.isnan(out)
    return np.interp(np.arange(len(a)), np.flatnonzero(good), out[good])


def hoodie(S, base, path):
    v, n, uv, f = S["whale_hoodie"]
    cells = WH.H.cells_of(WH.Style().cut())

    def get(name, half=True):
        c = cells[name, 0]
        w, h = c.size[::-1] if c.turn else c.size
        return piece(uv, f, (c.x, c.y, w, h), v if half else None)
    front, sleeve, back = get("front"), get("sleeve"), get("back", False)
    r_ = np.arange(1254)
    at = lambda z, q: np.interp(z, ZS, q)
    pics_f, img = [], base

    # 前襟：从拉链外沿量起，一厘米对一厘米；下摆的缝对到缝
    a, al = read("hoodie_f")
    blue = cloth(a)
    zipper = gaussian_filter1d(edges(a, blue, 700, 1000), 3)
    rows = (r_ > 218) & (r_ < 850)
    body = al & rows[:, None] & (np.arange(1254)[None] > zipper[:, None] + 3) & (np.arange(1254)[None] < line(IN, r_)[:, None] - np.interp(r_, (240, 340), (26, 6))[:, None])
    seam_p = lambda c: np.interp(c, (820, 860, 920, 965), (824, 826, 832, 846))
    for p in ([(776, 150), (812, 150), (826, 455), (776, 455)], [(738, 240), (792, 240), (792, 326), (738, 326)]):      # 抽绳、胸口的绣花
        body &= ~W.polygon(body.shape, p)
    body = binary_erosion(body, iterations=2) & (r_[:, None] < seam_p(np.arange(1254))[None] - 6)
    dark = grey_closing(a.mean(-1), (13, 13)) - a.mean(-1) > .035
    body &= ~(binary_dilation(dark, iterations=2) & ~binary_erosion(body, iterations=22))      # 画到头的地方往外要用最近的颜色补：碰着边的墨线先去掉，不然拖出一长道
    zip_m = W.span(v, front, 0, ZS)[:, 0]
    low = v[front.ravel()[front.ravel() >= 0]]
    seam_m = lambda x: np.interp(x, *hem_line(low))

    def drop(P, seam, x):
        """离下摆十五厘米以内，把模型的缝慢慢对到画里的缝。"""
        s = seam_m(x)
        return row(P[:, 2]) + (seam - row(s)) * W.smooth(1 - (P[:, 2] - s) / 15)

    def to_front(P):
        c = np.interp(row(P[:, 2]), r_, zipper) + (np.abs(P[:, 0]) - at(P[:, 2], zip_m)) * K
        return c, drop(P, seam_p(c), np.abs(P[:, 0]))
    img, h1 = W.bake(img, [(v, n, uv, front)], [W.Pic(W.spread(a, body, 10), (0, -1, 0), to_front, both=True), W.Pic(W.spread(a, body, 10), (1, 0, 0), to_front, both=True, gain=.6)])

    # 袖子：沿手臂离袖口缝多远、横着在两条边之间几成，画里和模型一一对上；正面、背面、外侧三张
    cols = np.arange(1254)[None]
    arm = Arm(v, uv, sleeve)
    b, bl = read("hoodie_b")
    c, cl = read("mid_l")
    left = lambda pts: line(pts, r_)[:, None]
    zone = (cols > left(IN) + 5) & (cols < left(OUTER) - 5) & (r_[:, None] > 222) & ~W.polygon(al.shape, CUFF)
    zone_b = (cols < left(BACK_IN) - 5) & (cols > left(BACK_OUT) + 5) & (r_[:, None] > 290) & ~W.polygon(bl.shape, BACK_CUFF)
    zone_c = (cols > left(SIDE_L) + 6) & (cols < left(SIDE_R) - 6) & (r_[:, None] > 215) & (r_[:, None] < 684)
    pics = []
    for img_, on, z_, fin, axis, face, both in ((a, al, zone, FIN, FRONT_AXIS, (0, -1, 0), False), (b, bl, zone_b, None, BACK_AXIS, (0, 1, 0), False), (c, cl, zone_c, SIDE_FIN, SIDE_AXIS, (1, 0, 0), True)):
        ok = on & z_
        if fin:
            ok &= ~W.polygon(ok.shape, fin)
        ok &= ~ink(img_)
        pics.append(W.Pic(W.spread(img_, binary_erosion(ok, iterations=1), 8), face, arm.to(z_, axis, abs(face[0]) > .5), both=both))
    img, h2 = W.bake(img, [(v, n, uv, sleeve)], pics)

    # 后背：直接投过去，背面图镜像过来
    top = np.interp(cols[0], (380, 470, 627, 790, 880), (240, 196, 206, 196, 240))
    seam_b = lambda q: np.interp(np.abs(q - 627), (0, 180, 300, 342), (806, 815, 838, 850))
    in_r = 1254 - line(BACK_IN, r_)
    on = bl & cloth(b) & (r_[:, None] > top[None] + 8) & (r_[:, None] < seam_b(cols[0])[None] - 6) & (cols > line(BACK_IN, r_)[:, None] + 5) & (cols < in_r[:, None] - 5)
    low_b = v[back.ravel()[back.ravel() >= 0]]
    rear = hem_line(low_b)

    def to_back(P):
        c = 627 - P[:, 0] * K
        s = np.interp(np.abs(P[:, 0]), *rear)
        return c, row(P[:, 2]) + (seam_b(c) - row(s)) * W.smooth(1 - (P[:, 2] - s) / 15)
    img, h3 = W.bake(img, [(v, n, uv, back)], [W.Pic(W.spread(b, on, 10), (0, 1, 0), to_back, both=True), W.Pic(W.spread(b, on, 10), (1, 0, 0), to_back, both=True, gain=.6)])

    # 里子：敞着的前襟中间看得见的那一块
    deep = (a[..., 2] > .6) & (a[..., 0] < .42) & (a[..., 2] - a[..., 0] > .3)
    mid = np.interp(r_, r_, 1254 - zipper) + 14
    inside = al & deep & (cols > mid[:, None] + 8) & (cols < zipper[:, None] - 22) & (r_[:, None] > 130) & (r_[:, None] < 985)
    pic = W.spread(a, inside, 14)
    img, h4 = W.bake(img, [(v, n, uv, get("in_back", False))], [W.Pic(pic, (0, -1, 0), lambda P: (627 + P[:, 0] * K, row(P[:, 2])), both=True)])
    for k in ("in_front", "in_band", "in_hem", "in_vent", "in_top", "cuff_in"):       # 前襟、领口、下摆、袖口的里面
        tint(img, v, n, uv, get(k, False), a[inside])
    # 罗纹：竖条还是模型自己的，颜色对到画里
    tint(img, v, n, uv, get("hem", False), a[830:896, 870:965][blue[830:896, 870:965]])
    tint(img, v, n, uv, get("cuff", False), a[W.polygon(al.shape, [(1055, 715), (1120, 720), (1150, 770), (1085, 805)]) & cloth(a, .42)])
    W.save(bleed(img, v, n, uv, f), path)


def ink(a):
    """墨线：比布暗得多的细线，连同它两边发灰的一像素。"""
    return binary_dilation((a[..., 2] < .72) & (a[..., 0] < .45), iterations=1)


def bleed(img, v, n, uv, f, far=14):
    """贴图上每一片往外再铺一圈自己的颜色，缩小了看缝边也不露别的颜色。"""
    on = np.zeros(img.shape[:2], bool)
    R, C, _, _ = W.texels(v, n, uv, f, len(img))
    on[R, C] = True
    near = binary_dilation(on, iterations=far)
    return np.where(near[..., None], W.spread(img, on), img)


class Arm:
    """袖子的坐标：s 离袖口缝多远（厘米，往肩头为正），t 从贴身那边到朝外那边 0–1。"""

    def __init__(self, v, uv, f, step=1.0):
        q = v[np.unique(f[f >= 0])]
        w = uv[np.unique(f[f >= 0])][:, 1]
        # 贴图上的高和沿手臂的长是一条直线：先用袖筒那段量出比例，再按比例分段
        lo = w.min()
        a, b = (q[np.abs(w - lo - d) < .006].mean(0) for d in (.02, .12))
        self.k = np.linalg.norm(b - a) / .10
        s = (w - lo) * self.k
        self.s = np.arange(0, s.max(), step)
        tube = [q[np.abs(s - x) < step] for x in self.s]
        full = [i for i, p in enumerate(tube) if len(p) > 12 and np.ptp(p[:, 1]) > 11]
        c = np.array([(tube[i].min(0) + tube[i].max(0)) / 2 for i in full])
        c = gaussian_filter1d(c, 1.5, axis=0, mode="nearest")
        d = np.gradient(c, axis=0)
        d /= np.linalg.norm(d, axis=1, keepdims=True)
        out = np.stack([d[:, 2], 0 * d[:, 0], -d[:, 0]], -1)                        # 在正面那个平面里朝外
        self.at, self.c, self.d, self.out = self.s[full], c, d, out
        lim = np.array([[((tube[i] - c[j]) @ out[j]).min(), ((tube[i] - c[j]) @ out[j]).max(), tube[i][:, 1].min(), tube[i][:, 1].max()] for j, i in enumerate(full)])
        self.lim = gaussian_filter1d(lim, 1.0, axis=0, mode="nearest")
        self.len = self.s[full[-1]]

    def find(self, P):
        """每个点的 s：附近几截各量一次，按远近平均，转弯的地方才不会一格一格地跳。"""
        s = np.interp((P - self.c[0]) @ (self.c[-1] - self.c[0]), [0, ((self.c[-1] - self.c[0]) ** 2).sum()], [self.at[0], self.at[-1]])
        for _ in range(3):
            for k in range(0, len(P), 40000):
                Q, q = P[k:k + 40000], s[k:k + 40000]
                w = np.exp(-((q[:, None] - self.at[None]) / 3.0) ** 2) + 1e-9
                h = np.einsum("nij,ij->ni", Q[:, None] - self.c[None], self.d) + self.at
                s[k:k + 40000] = (h * w).sum(1) / w.sum(1)
        return s

    def to(self, zone, axis, side):
        """zone 是画里袖子的范围，axis 是画里从袖口缝往肩头走的中线（像素）。"""
        p = np.array(axis, float)
        l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))] / K
        if side:
            l = l / l[-1] * self.len
        g = np.arange(-2.0, l[-1] + .01, .5)
        c = np.stack([np.interp(g, l, p[:, i]) for i in (0, 1)], -1)
        d = gaussian_filter1d(np.gradient(c, axis=0), 6, axis=0, mode="nearest")
        c[g < 0] += (g[g < 0][:, None] * K) * (d[g >= 0][0] / np.linalg.norm(d[g >= 0][0]))
        d /= np.linalg.norm(d, axis=1, keepdims=True)
        o = np.stack([-d[:, 1], d[:, 0]], -1)
        o *= np.sign((o @ np.array([1.0, 0]))[:, None])
        grid, ends = np.arange(0, 190, 1.0), []
        for sign in (-1, 1):
            q = c[:, None] + sign * grid[None, :, None] * o[:, None]
            r_, c_ = np.clip(q[..., 1].round().astype(int), 0, 1253), np.clip(q[..., 0].round().astype(int), 0, 1253)
            hit = zone[r_, c_]
            last = np.array([np.flatnonzero(h)[-1] if h.any() else np.nan for h in hit])
            ok = ~np.isnan(last)
            ends.append(sign * gaussian_filter1d(np.interp(g, g[ok], last[ok]), 1.5, mode="nearest"))
        flip = axis is BACK_AXIS

        def f(P):
            s = np.clip(self.find(P), 0, self.len)
            C = np.stack([np.interp(s, self.at, self.c[:, i]) for i in range(3)], -1)
            O = np.stack([np.interp(s, self.at, self.out[:, i]) for i in range(3)], -1)
            L = np.stack([np.interp(s, self.at, self.lim[:, i]) for i in range(4)], -1)
            t = (P[:, 1] - L[:, 2]) / (L[:, 3] - L[:, 2]) if side else (((P - C) * O).sum(1) - L[:, 0]) / (L[:, 1] - L[:, 0])
            t = np.clip(t, .02, .98)
            t = 1 - t if flip else t
            m = np.interp(s, g, ends[0]) * (1 - t) + np.interp(s, g, ends[1]) * t
            return np.interp(s, g, c[:, 0]) + np.interp(s, g, o[:, 0]) * m, np.interp(s, g, c[:, 1]) + np.interp(s, g, o[:, 1]) * m
        return f


def hem_line(p):
    """这些点在每个 |x| 上最低到哪：衣身和罗纹之间那条缝。"""
    x = np.arange(0, 24, 1.0)
    z = np.array([p[np.abs(np.abs(p[:, 0]) - q) < 1.2][:, 2].min() if (np.abs(np.abs(p[:, 0]) - q) < 1.2).any() else np.nan for q in x])
    ok = ~np.isnan(z)
    z = np.interp(x, x[ok], z[ok])
    return x, gaussian_filter1d(np.where(z > z.min() + 9, z.min() + 5, z), 1.0, mode="nearest")


def tint(img, v, n, uv, f, ref):
    """这些面上原来的深浅留着，颜色按分位数对到 ref。"""
    if not len(f) or not len(ref):
        return
    R, C, _, _ = W.texels(v, n, uv, f, len(img))
    img[R, C] = W.curve(img[R, C], ref)(img[R, C])


# ---- 帽子 ------------------------------------------------------------------------------------------------
def hood(S, base, path):
    v, n, uv, f = S["whale_hood"]
    dome = piece(uv, f, WH.RECT["hood"], v)                                                  # 左右共用一块贴图，两半都贴会一格一格地互相盖
    head = lambda P: np.stack([P[:, 0], -P[:, 1], P[:, 2] - CHIN], -1) / UP
    pics = []
    for name, view, k, at in (("hood_f", ART.VIEW, ART.K, ART.AT), ("hood_l", ART.HEAD["l"], 1, (0, 0)), ("hood_b", ART.HEAD["b"], 1, (0, 0))):
        a, al = read(name)
        ok = binary_erosion(cloth(a, .52, .78), iterations=2) & binary_erosion(al, iterations=9)
        far = binary_dilation(al & ~cloth(a, .52, .90) & (a[..., 0] < .45), iterations=7)              # 眼睛、鳍、里子和它们的墨线
        img = W.spread(a, ok & ~far, 12)
        if name == "hood_b":                                                                    # 左右镜像，中线附近的折影收淡，不然对成一个蝴蝶形
            fade = W.smooth(1 - (np.abs(np.arange(img.shape[1]) - view.px(np.zeros((1, 3)))[0, 0]) / 28.73 - 1) / 6)[None, :, None]
            img = img * (1 - fade) + np.stack([gaussian_filter(img[..., i], 60) for i in range(3)], -1) * fade
        face = view.f * [1, -1, 1]
        pics.append(W.Pic(img, face / np.linalg.norm(face), (lambda view, k, at: lambda P: tuple(((view.px(head(P)) - at) * k).T))(view, k, at), gain=1.0))
    pics.append(W.Pic(pics[0].img, (0, 0, 1), pics[0].to, both=True, gain=.45))                 # 朝天的那一条哪张画都不正对，拿正面那张补
    img, hit = W.bake(base, [(v, n, uv, dome)], pics)
    W.save(img, path)
    return hit


def stance():
    import stage
    sys.path.insert(0, os.path.join(W.HERE, "..", "looks"))
    import deepseek as me
    L = me.make(painted=False)
    return W.stand(L, stage.WHO["deepseek"].arms, skip=("hair", "leg", "shoe", "nail", "hand", "neck", "fin_")), {k: L.mats[k].image for k in ("whale_hoodie", "whale_hood")}


if __name__ == "__main__":
    S, B = stance()
    hoodie(S, B["whale_hoodie"], OUT + "/wear_hoodie.png")
    hood(S, B["whale_hood"], OUT + "/wear_hood.png")
