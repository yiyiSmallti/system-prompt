"""手绘发片：勾线、平涂、天使环、打卷都是画好的，一束一张带透明的图，贴在顺着头和身体走的弯片上。

单位厘米，坐标 (x, d, z)，和 hair.py 一致：下巴尖 z=0，d 朝脸前为正，x 正是人物左侧。

    piece("bang3")                      一束画。发束表在 kit/sheets，名字和用法见 TABLE
    card(shell, piece, path, width…)    一片：path 是从发根到发尖的控制点（用 hair.Shell 上的落点来写），width 是整幅画的宽
    sheet(shell, piece, a, b…)          一片：直接给两条边，画的左边线落在 a 上、右边线落在 b 上。刘海、分缝翻出来的拱、后脑勺用这个
    Atlas(size).add(…).pack()           把用到的画按发色上好色，排进一张图
    bury(cards, …)                      每个点被上面的头发压住多深（Part.dim），缝里、下层自己暗下去
    part(name, cards, atlas, …)         并成一个部件

发色是一组色阶 ramp：墨线、最深、暗面、暗面和本色之间、本色、亮部、高光，对应统一后的灰阶 GREYS。彩色画的发束表（wave、roll）也可以照原样用：ramp=None。
"""
import functools
import math
import os
from dataclasses import dataclass, field, replace

import numpy as np
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import distance_transform_edt, find_objects, gaussian_filter, gaussian_filter1d, grey_dilation, label

import hair as HR
import head as H
import mesh
from hair import smooth, unit

SHEETS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "sheets")
GREYS = (.12, .35, .50, .65, .745, .86, .97)
ORANGE = ((.13, .12), (.27, .35), (.43, .50), (.53, .65), (.62, .745), (.70, .86), (.79, .97))      # 橙色那两张的明度 -> 统一灰阶
WHITE = ((.60, .30), (.70, .44), (.80, .56), (.88, .68), (.93, .745), (.97, .86), (.995, .97))
# 每张发束表：从左到右几束；bend 是从哪往下算发尾（这以下按原比例，不拉长）；ring 是天使环在画里的高度；flat 是前几束下沿齐平、可以随处截断
TABLE = {
    "bang": dict(n=11, bend=.55, ring=(.185, .185, .19, .17, .18, .18, .15, .15, .18, None, None)),
    "crown": dict(n=8, bend=(1, 1, 1, 1, .50, .50, .45, .40), ring=.268, flat=4),
    "fringe": dict(n=8, bend=(.35, .42, .42, .42, .55, .50, .42, .45), ring=(.185, .184, .179, .176, .189, .193, .182, .183)),
    "tuft": dict(n=9, bend=(.42, .42, .42, .42, .42, .42, .40, .42, .50), ring=(.192, .217, .257, .219, .244, .218, .212, .216, .268)),
    "bob": dict(n=7, bend=(.78, .86, .55, .97, .78, .55, .97), ring=.263),
    "sleek": dict(n=5, bend=(.80, .70, .97, .78, .55), ring=.21),
    "perm": dict(n=8, bend=(.20, .20, .25, .25, .25, .25, .12, .12)),
    "braid": dict(n=5, bend=.5, period=(.0980, .1460, .0622, None, .1429)),
    "silk": dict(n=4, bend=(.40, .42, .45, .42), warm=True, tone=ORANGE),
    "loop": dict(n=5, bend=(.17, .36, .55, .45, .50), warm=True, tone=ORANGE, merge=.05),
    "wave": dict(n=4, bend=(.45, .45, .45, .45), tone=WHITE),
    "roll": dict(n=4, bend=(.42, .42, .42, .42), key="m"),
}


# ---- 发束表 -------------------------------------------------------------------------------------------
@dataclass
class Piece:
    name: str
    img: np.ndarray                      # (h, w, 4)，0..1
    left: np.ndarray                     # 每行画到哪里（0..1），剪边用
    right: np.ndarray
    ring: float = None
    bend: float = .5
    flat: bool = False
    tone: tuple = None
    period: float = None                 # 麻花辫一节多高
    own: bool = False                    # 颜色是画好的（从原画上切下来的），不再按色阶上色

    @property
    def aspect(self):
        return self.img.shape[1] / self.img.shape[0]


def key_out(a, key="g", warm=False):
    """底色抠成透明，发丝边上沾的底色一起去掉。"""
    rgb, al = a[..., :3].copy(), a[..., 3].copy()
    r, g, b = (rgb[..., i] for i in range(3))
    if key == "g":
        top = np.maximum(r, b)
        al *= 1 - smooth((g - top) / .08)
        if warm:                                                                  # 红、橙、棕的头发里发黄发绿的都是绿幕透上来的
            al *= 1 - smooth((g - .74 * r) / (.10 * r + 1e-3)) * smooth((.62 * g - b) / (.14 * g + 1e-3))
        rgb[..., 1] = np.minimum(g, top)
    else:                                                                         # 蓝、紫的头发画在品红上
        al *= 1 - smooth((r - g - .02) / .10)
        rgb[..., 0] = np.minimum(r, g + .02)
    return rgb, al


def split(al, n, merge=.6, least=.0006):
    """连通的墨迹分成 n 束，从左到右。横向大半重叠的碎片归到旁边那束。返回每束的遮罩和外框。"""
    lab, k = label(al > .45, np.ones((3, 3)))
    size = np.bincount(lab.ravel())
    size[0] = 0
    keep = [i for i in range(1, k + 1) if size[i] > least * al.size]
    box = find_objects(lab)
    span = {i: [box[i - 1][1].start, box[i - 1][1].stop] for i in keep}
    group = {i: [i] for i in keep}
    for i in sorted(keep, key=lambda i: size[i]):                                  # 小的并到大的里
        best = max((j for j in group if j != i), key=lambda j: min(span[i][1], span[j][1]) - max(span[i][0], span[j][0]), default=None)
        if best is None or size[best] < size[i]:
            continue
        over = min(span[i][1], span[best][1]) - max(span[i][0], span[best][0])
        if over > merge * (span[i][1] - span[i][0]):
            group[best] += group.pop(i)
            span[best] = [min(span[best][0], span[i][0]), max(span[best][1], span[i][1])]
    if len(group) != n:
        raise ValueError(f"应该有 {n} 束，数出来 {len(group)} 束：{sorted(span[i] for i in group)}")
    out = []
    for i in sorted(group, key=lambda i: sum(span[i])):
        m = np.isin(lab, group[i])
        ys, xs = np.flatnonzero(m.any(1)), np.flatnonzero(m.any(0))
        out.append((m, (slice(ys[0], ys[-1] + 1), slice(xs[0], xs[-1] + 1))))
    return out


@functools.lru_cache(None)
def table(name):
    from PIL import Image
    t = TABLE[name]
    a = np.asarray(Image.open(f"{SHEETS}/{name}.png").convert("RGBA"), np.float32) / 255
    rgb, al = key_out(a, t.get("key", "g"), t.get("warm", False))
    of = lambda k, i, d=None: t[k][i] if isinstance(t.get(k), tuple) else t.get(k, d)
    out = []
    for i, (m, box) in enumerate(split(al, t["n"], t.get("merge", .6))):
        near = distance_transform_edt(~m) < 2.5                                    # 边上半透明的一圈也要
        img = np.concatenate([rgb, np.where(near, al, 0)[..., None]], -1)[box]
        img = np.pad(img, ((2, 2), (2, 2), (0, 0)))
        img = bleed(img)
        img[..., 3] = np.maximum(img[..., 3], .9 * grey_dilation(img[..., 3], footprint=np.array([[0, 1, 0], [1, 1, 1], [0, 1, 0]])))      # 往外长一个像素：墨线留全，细丝不断
        on = img[..., 3] > .4
        h, w, rows = *on.shape, 96
        L, R = np.full(rows + 1, .5), np.full(rows + 1, .5)
        for k in range(rows + 1):
            c = np.flatnonzero(on[int(max((k - 1) / rows * h, 0)):int(min((k + 1) / rows * h, h)) + 1].any(0))
            if len(c):
                L[k], R[k] = c[0] / w, (c[-1] + 1) / w
        out.append(Piece(f"{name}{i + 1}", img, L, R, of("ring", i), of("bend", i, .5), i < t.get("flat", 0), t.get("tone"), of("period", i)))
    return out


def piece(name):
    k = name.rstrip("0123456789")
    return table(k)[int(name[len(k):]) - 1]


@functools.lru_cache(None)
def straight(name):
    """只有一个尖的束横着拉直成长方形，两条墨线正好在两边：贴到描好的形上，边和尖都由形来定，不会毛。"""
    p = piece(name)
    h, w = p.img.shape[:2]
    img = unwarp(p, w, h)
    img[..., 3] = 1
    return replace(p, name=name + "_s", img=img, left=np.zeros_like(p.left), right=np.ones_like(p.right))


# ---- 上色 ---------------------------------------------------------------------------------------------
def rgb(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], np.float32) / 255


def dye(p, ramp=None, tip=None, span=(.45, 1.0)):
    """按色阶上色。tip 给另一组色阶，就从 span[0] 到 span[1] 慢慢换过去（发梢渐变）。ramp=None 照原画。"""
    if ramp is None or p.own:
        return p.img
    g = p.img[..., :3] @ np.array([.299, .587, .114], np.float32)
    if p.tone:
        g = np.interp(g, *zip(*p.tone))
    col = lambda r: np.stack([np.interp(g, GREYS, c) for c in np.array([rgb(q) for q in r]).T], -1)
    c = col(ramp)
    if tip:
        k = smooth((np.linspace(0, 1, len(g)) - span[0]) / (span[1] - span[0]))[:, None, None]
        c = c * (1 - k) + col(tip) * k
    return np.concatenate([c, p.img[..., 3:]], -1).astype(np.float32)


def scaled(img, k):
    """连透明一起缩放，边上不带进底色；放大的话顺手把线条收紧。"""
    from PIL import Image
    h, w = img.shape[:2]
    n = (max(int(round(w * k)), 1), max(int(round(h * k)), 1))
    pre = np.concatenate([img[..., :3] * img[..., 3:], img[..., 3:]], -1).astype(np.float32)
    q = np.stack([np.asarray(Image.fromarray(pre[..., c]).resize(n, Image.LANCZOS)) for c in range(4)], -1)
    al = np.clip(q[..., 3:], 0, 1)
    c = np.clip(q[..., :3] / np.maximum(al, 1e-3), 0, 1)
    if k > 1.05:
        c = np.clip(c + .6 * (c - gaussian_filter(c, (k * .9, k * .9, 0))), 0, 1)
    return np.concatenate([c, al], -1)


def bleed(img):
    """透明处填上最近的发色，缩小成小图时边上才不发白。"""
    i = distance_transform_edt(img[..., 3] < .6, return_distances=False, return_indices=True)
    out = img.copy()
    out[..., :3] = img[..., :3][tuple(i)]
    return out


class Atlas:
    """add(键, 图, 倍数) 先登记，pack() 一起排：整体放大到刚好放下，单幅最多放大到 most 倍。rect[键] = (x, y, w, h)，uv(键, x, v) 换算贴图坐标。"""

    def __init__(self, size, pad=6):
        self.size, self.pad, self.want, self.rect = size, pad, {}, {}

    def add(self, key, img, weight=1.0):
        self.want.setdefault(key, (img, weight))
        return self

    def _lay(self, k, most):
        W, HH = self.size
        s = {q: min(k * w, most) for q, (_, w) in self.want.items()}
        box = {q: (int(math.ceil(i.shape[1] * s[q])) + 2 * self.pad, int(math.ceil(i.shape[0] * s[q])) + 2 * self.pad) for q, (i, _) in self.want.items()}
        sky, at = np.zeros(W, int), {}
        for q in sorted(box, key=lambda q: (-box[q][1], -box[q][0], q)):          # 从高到矮，往当前最低的位置放
            w, h = box[q]
            if w > W:
                return None
            top, n = sky.copy(), 1
            while n < w:
                j = min(n, w - n)
                top[:W - j] = np.maximum(top[:W - j], top[j:])
                n += j
            x = int(np.argmin(top[:W - w + 1]))
            if top[x] + h > HH:
                return None
            sky[x:x + w] = at_y = top[x] + h
            at[q] = (x + self.pad, int(at_y - h) + self.pad, s[q])
        return at

    def pack(self, most=1.6):
        a, b = .05, most / min(w for _, w in self.want.values())
        for _ in range(22):
            c = (a + b) / 2
            a, b = (c, b) if self._lay(c, most) else (a, c)
        for q, (x, y, s) in self._lay(a, most).items():
            img = self.want[q][0]
            self.rect[q] = (x, y, max(int(round(img.shape[1] * s)), 1), max(int(round(img.shape[0] * s)), 1), s)
        self.scale = a
        return self

    def uv(self, key, x, v):
        X, Y, w, h, _ = self.rect[key]
        return np.stack([(X + np.asarray(x) * w) / self.size[0], 1 - (Y + np.asarray(v) * h) / self.size[1]], -1)

    def paint(self, path):
        from PIL import Image
        W, HH = self.size
        out = np.zeros((HH, W, 4), np.float32)
        for q, (x, y, w, h, s) in self.rect.items():
            p = scaled(self.want[q][0], s)
            h, w = p.shape[:2]
            e = self.pad - 1 if p[..., 3].min() > .99 else 0                       # 整块不透明的往外涂一圈，缩小时不渗底色
            out[y - e:y + h + e, x - e:x + w + e] = np.pad(p, ((e, e), (e, e), (0, 0)), mode="edge")
        Image.fromarray((np.clip(bleed(out), 0, 1) * 255 + .5).astype("uint8"), "RGBA").save(path)
        return path


# ---- 发片 ---------------------------------------------------------------------------------------------
def rise(p, width, L, ring=None, root=0.0):
    """沿长度走了 s 厘米时落在画的哪一行。发尾按原比例，多出来的长度由上面顺直的一段拉长；给了 ring（沿长度多少厘米处过天使环）就把画里的环对上去。"""
    n = width / p.aspect                                                          # 整幅画按原比例有多长
    root = max(root, .012)                                                        # 最上面一两行是半透明的切口
    if p.flat:
        a, r = (ring, p.ring) if ring else (1e-6, root)
        k = min(1 / n, (1 - r) / max(L - a, 1e-6))
        return lambda s: np.where(np.asarray(s) < a, root + (r - root) * np.asarray(s) / a, r + (np.asarray(s) - a) * k)
    if ring and p.ring and ring < .7 * L:                                         # 环以下放不下的话，环以下整段按比例缩短
        n = min(n, (L - ring) / (1 - p.bend + .75 * (p.bend - p.ring)))
    low = (1 - p.bend) * n
    if low > .94 * L:                                                             # 太短：从根上裁掉
        return lambda s: 1 - (L - np.asarray(s)) / max(n, L)
    q = [(0, root), (.7 * (L - low), root + .7 * (p.bend - root)), (L - low, p.bend), (L, 1)]      # 拉长的那段匀着拉
    if ring and p.ring and .15 * (L - low) < ring:
        r = min(ring, .85 * (L - low))
        q[1] = (r, root + max(p.ring - root, .02) * min(r / ring, 1))
    return PchipInterpolator(*zip(*q))


def trim(p, vs, pad=.012):
    """每排左右剪到画的边上；两排之间直着连过去，也不会切进画里。"""
    g = np.linspace(0, 1, len(p.left))
    out = []
    for edge, k in ((p.left, 1), (p.right, -1)):
        want = lambda v: np.interp(v, g, edge) - pad * k
        e = want(vs)
        for r in range(len(vs) - 1):
            q = np.linspace(0, 1, 9)
            over = float(((e[r] * (1 - q) + e[r + 1] * q - want(vs[r] + (vs[r + 1] - vs[r]) * q)) * k).max())
            if over > 0:
                e[r:r + 2] -= over * k
        out.append(np.clip(e, 0, 1))
    return out


def lattice(rows, cols, P, out):
    """格子的面，正面朝 out 那一侧。"""
    k = cols + 1
    F = [[r * k + c, r * k + c + 1, (r + 1) * k + c + 1, (r + 1) * k + c] for r in range(rows) for c in range(cols)]
    q = F[(rows // 2) * cols + cols // 2]
    return mesh.flip(F) if np.cross(P[q[1]] - P[q[0]], P[q[3]] - P[q[0]]) @ out < 0 else F


def ringed(fr, ring):
    """中心线走到多长时降到天使环的高度。"""
    if ring is None:
        return None
    z = fr.C[:, 2]
    hit = np.flatnonzero((z[:-1] > ring) & (z[1:] <= ring))
    return float(fr.s[hit[0]]) if len(hit) else None


def sheet(shell, p, a, b, name="sheet", cup=.06, rows=14, cols=5, flow=1.0, ring=None, root=0.0, skull=None, near=.3, wide=None, key=None, fit=False, **info):
    """一片头发，直接给两条边：a、b 是点数相同、一一对应的控制点，从发根到发尖。画的左边线落在 a 上，右边线落在 b 上，中间顺着外壳铺过去。
    fit 只有一个尖的束用：两边一直描到尖，画拉直了铺进去，出来就是描的那个形；不给就是两条边只管到发尾开始的地方，发尾照画里的样子；
    flow 发尾照画里那样往旁边甩多少（0 是沿着两边直直下来）；cup 中间再鼓多高（和半宽之比）；wide 整幅画算多宽（管发尾的长短比例，默认按两边的距离算）。其余同 card。"""
    p = (straight(p) if fit else piece(p)) if isinstance(p, str) else p
    A, B = np.array(a, float), np.array(b, float)
    if A.shape != B.shape:
        raise ValueError(f"{name}：两条边的点数要一样，{len(A)} 和 {len(B)}")
    fr = HR.Frame(shell, (A + B) / 2)
    t = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff((A + B) / 2, axis=0), axis=1))])
    EA, EB = (PchipInterpolator(t / t[-1], q)(fr.u) for q in (A, B))
    dA, dB = shell.sd(EA)[0], shell.sd(EB)[0]
    g = np.linspace(0, 1, len(p.left))
    l, r = (gaussian_filter1d(q, 2, mode="nearest") for q in (p.left, p.right))
    lb, rb = np.interp(p.bend, g, l), np.interp(p.bend, g, r)
    gap = np.linalg.norm(EA - EB, axis=1)
    width = wide or float(gap[(fr.u > .3) & (fr.u < .75)].mean()) / (rb - lb)
    L = fr.s[-1]
    us = fr.rows(0, 1, rows)
    vs = np.clip(rise(p, width, L, ringed(fr, ring), root)(us * L), 0, 1)
    lo, hi = trim(p, vs)
    x = lo[:, None] + (hi - lo)[:, None] * np.linspace(0, 1, cols + 1)[None]
    U = np.repeat(us, cols + 1)
    vb = np.minimum(vs, p.bend)
    lv, rv = np.interp(vb, g, l), np.interp(vb, g, r)
    sway = (1 - flow) * (np.interp(vs, g, (l + r) / 2) - np.interp(vb, g, (l + r) / 2))                              # 发尾往回收多少
    T = ((x - sway[:, None] - lv[:, None]) / (rv - lv)[:, None]).ravel()
    at = lambda q: np.stack([np.interp(U, fr.u, q[:, k]) for k in range(3)], -1)
    P = at(EA) * (1 - T)[:, None] + at(EB) * T[:, None]
    Tc = np.clip(T, -.15, 1.15)
    d0 = np.interp(U, fr.u, dA) * (1 - Tc) + np.interp(U, fr.u, dB) * Tc
    for _ in range(3):
        d, n = shell.sd(P)
        P = P - n * (d - d0)[:, None]
    P = P + shell.sd(P)[1] * (cup * np.interp(U, fr.u, gap) / 2 * (1 - np.clip(2 * T - 1, -1, 1) ** 2) * smooth(U / .25))[:, None]
    if skull is not None:
        for _ in range(3):
            d, n = skull.sd(P)
            P = P + n * np.clip(near - d, 0, None)[:, None]
    out = shell.sd(P[len(P) // 2][None])[1][0]
    return dict(name=name, piece=p, key=key or p.name, v=P, f=lattice(rows, cols, P, out), xv=np.stack([x.ravel(), np.repeat(vs, cols + 1)], -1), u=U, frame=fr, width=width, grid=(rows + 1, cols + 1), **info)


def card(shell, p, path, width, name="card", flip=False, cup=.12, roll=0.0, turn=(.05, .5), sway=0.0, pivot=.5, fan=0.0, rows=14, cols=4, up=None, skull=None, hug=None,
         ring=None, root=0.0, off=0.0, near=.3, free=None, face=None, key=None, **info):
    """一片头发。
    flip 左右翻过来；cup 是中间鼓多高（和半宽之比）；roll 绕自己的轴侧转几度、turn 是沿长度从哪转到哪（None 从头就是），也可以逐点给 roll=((0, 0), (.3, -25), (1, 0))；sway 顺着长度轻轻拧几度；
    pivot 画上哪一列落在中心线上；fan 离发根多远才张到全宽（从发旋出来的给 8–10）；ring 天使环落在多高（z）；root 从画的哪一行开始；
    off 整片再往外挪多少；near 离头皮至少多远（要给 skull）；free 从多高（z）往下不再贴着外壳弯，自己垂着；
    face=((x, d, z), z0, z1) 从 z0 到 z1 慢慢把宽面拧到朝那个方向，同时离开外壳。其余的键原样带着，拼部件、分链时用。"""
    p = piece(p) if isinstance(p, str) else p
    fr = HR.Frame(shell, path, up, skull, hug)
    L = fr.s[-1]
    if free is not None:
        fr.loose = smooth((free - fr.C[:, 2]) / 1.5) * (fr.u > .3)
    if face is not None:
        k = smooth((face[1] - fr.C[:, 2]) / (face[1] - face[2])) * (fr.u > .15)
        n = fr.N * (1 - k)[:, None] + unit(np.array(face[0], float)) * k[:, None]
        fr.N = unit(n - fr.T * (n * fr.T).sum(1, keepdims=True))
        fr.B, fr.loose = np.cross(fr.T, fr.N), np.maximum(fr.loose, smooth(k * 1.6))
    f_v = rise(p, width, L, ringed(fr, ring), root)
    us = fr.rows(0, 1, rows)
    vs = np.clip(f_v(us * L), 0, 1)
    lo, hi = trim(p, vs)
    x = lo[:, None] + (hi - lo)[:, None] * np.linspace(0, 1, cols + 1)[None]
    U = np.repeat(us, cols + 1)
    b = ((x - pivot) * width).ravel() * (-1 if flip else 1)
    if fan:
        b = b * np.maximum(np.sin(np.clip(U * L / fan, 0, 1) * math.pi / 2), .04) ** .9
    half = width / 2
    h = off + cup * half * (1 - np.clip(b / half, -1, 1) ** 2) * smooth(U / .25)
    a = np.radians(PchipInterpolator(*zip(*roll))(U)) if isinstance(roll, tuple) else math.radians(roll) * (smooth((U - turn[0]) / (turn[1] - turn[0])) if turn else 1)
    a = a + math.radians(sway) * np.sin(U * 2 * math.pi * 1.15)
    P = fr.point(U, b * np.cos(a), h + b * np.sin(a))
    if skull is not None:
        for _ in range(3):
            d, n = skull.sd(P)
            P = P + n * np.clip(near - d, 0, None)[:, None]
    F = lattice(rows, cols, P, fr.at(us[rows // 2:rows // 2 + 1])[2][0])
    return dict(name=name, piece=p, key=key or p.name, v=P, f=F, xv=np.stack([x.ravel(), np.repeat(vs, cols + 1)], -1), u=U, frame=fr, width=width, grid=(rows + 1, cols + 1), **info)


def plait(shell, p, path, width, name="braid", tall=.40, taper=5.0, start=.10, per=4, cols=8, up=None, key=None, ends=(.45, .45), **info):
    """一条麻花辫：画贴在沿 path 走的半圆管上，一节一节接着铺。width 宽多少厘米；tall 隆起多高（和宽之比）；taper 两头各用多长收细到 ends；start 从画的哪一行开始取。"""
    p = piece(p) if isinstance(p, str) else p
    fr = HR.Frame(shell, path, up)
    L = fr.s[-1]
    step = p.period * width / p.aspect                                            # 一节多长
    n = max(int(round(L / step)), 1)
    reps = max(int((1 - 2 * start) / p.period), 1)                                # 画里连着取几节，用完了从头接
    g = np.linspace(0, 1, len(p.left))
    q = np.exp(-2j * math.pi * g / p.period)                                      # 左右两边哪一行鼓出来
    mid = (g > .1) & (g < .9)
    swell = [np.angle(((e - e[mid].mean()) * q)[mid].sum() * k) for e, k in ((p.left, -1), (p.right, 1))]
    V, X, U, NN, F = [], [], [], [], []
    a = np.radians(np.linspace(-98, 98, cols + 1))
    x = .5 + .25 * np.sin(a) + .25 * a / a[-1]
    for i in range(n):
        base = len(V) * (cols + 1)
        for j in range(per + 1):
            u = (i + j / per) / n
            v = start + (i % reps + j / per) * p.period
            c, t, nn, b, _ = (q_[0] for q_ in fr.at(np.array([u])))
            f = np.interp(u * L, (0, taper, L - taper, L), (ends[0], 1, 1, ends[1]))
            puff = np.where(a < 0, *(1 + .16 * math.cos(2 * math.pi * v / p.period + s) for s in swell)) * smooth(np.abs(np.sin(a)) / .5) + (1 - smooth(np.abs(np.sin(a)) / .5)) * .96
            off = np.outer(np.sin(a) * width / 2 * f, b) + np.outer(np.cos(a) * width * tall * f * puff, nn)
            V.append(c + off), NN.append(unit(np.outer(np.sin(a) * tall * 2, b) + np.outer(np.cos(a), nn))), U.append(np.full(cols + 1, u)), X.append(np.stack([x, np.full(cols + 1, v)], -1))
        F += [[base + r * (cols + 1) + c, base + r * (cols + 1) + c + 1, base + (r + 1) * (cols + 1) + c + 1, base + (r + 1) * (cols + 1) + c] for r in range(per) for c in range(cols)]
    V, NN = np.concatenate(V), np.concatenate(NN)
    m = F[(per // 2) * cols + cols // 2]
    if np.cross(V[m[1]] - V[m[0]], V[m[3]] - V[m[0]]) @ NN[m[0]] < 0:
        F = mesh.flip(F)
    return dict(name=name, piece=p, key=key or p.name, v=V, f=F, xv=np.concatenate(X), u=np.concatenate(U), frame=fr, width=width, grid=(n * (per + 1), cols + 1), n=NN, dim=np.ones(len(V)), **info)


def bury(cards, solids=(), reach=2.8, gain=1.0):
    """每个点被别的头发压住多深，写进 m["dim"]：1 露在最外面，0 压在底下。solids 是另外的遮挡（辫子、帽子），[(v, f)]。"""
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    v, f = mesh.join([(m["v"], m["f"]) for m in cards] + list(solids))
    ray = BVHTree.FromPolygons(v.tolist(), f).ray_cast
    for m in cards:
        n = m["n"]
        side = unit(np.cross(n, m["frame"].at(m["u"])[1]))
        dim = np.zeros(len(n))
        for k, (a, b, w) in enumerate(((0, 0, .4), (.9, .5, .15), (-.9, .5, .15), (0, 1.1, .3))):      # 正对外面、左上、右上、上方
            d = unit(n + side * a + np.array([0, 0, b]))
            for i in range(len(n)):
                o = m["v"][i] + n[i] * .12
                r = ray(Vector(o), Vector(d[i]), reach)[3]
                if r is not None:
                    dim[i] += w * (1 - .55 * r / reach)
        q = dim.reshape(m["grid"])
        q = gaussian_filter(q, (.8, .8), mode="nearest")
        m["dim"] = 1 - np.clip((q.ravel() - .12) * gain, 0, 1)
    return cards


def face_out(shell, m, wild=.15):
    """明暗跟着外壳走，一整挂同明暗；每片再偏开一点，交界在片与片之间断开。"""
    n = shell.sd(m["v"])[1]
    g = np.random.default_rng(sum(map(ord, m["name"])) * 7 + 3)
    _, t, _, b, _ = m["frame"].at(m["u"])
    return unit(n + b * g.uniform(-wild, wild) + t * g.uniform(-wild, wild) * .7)


@dataclass
class Cards(HR.Strands):
    dim: np.ndarray = None               # 每个顶点露在外面多少，0–1；压在底下的乘上材质的 under
    inner: np.ndarray = None             # 从背面看见时压暗多少，0–1：围成一蓬的发片，里面比外面暗


def part(name, cards, atlas, mat, ink=0.0, ink_color="#2A2230", thin=None, springs=()):
    """几片头发合成一个部件。头的坐标换到世界坐标是照镜子，面的正反跟着翻过来。"""
    v, f = mesh.join([(m["v"], m["f"]) for m in cards])
    return Cards(name, H.world(v, HR.CHIN), mesh.flip(f), mat, np.concatenate([atlas.uv(m["key"], *m["xv"].T) for m in cards]), ink, ink_color, bones={"Head": np.ones(len(v))},
                 springs=list(springs), normals=np.concatenate([HR.world_n(m["n"]) for m in cards]), thin=np.ones(len(v)) if thin is None else thin,
                 dim=np.concatenate([m["dim"] for m in cards]), inner=np.concatenate([np.broadcast_to(m.get("inner", 0.0), len(m["v"])) for m in cards]))


def unwarp(p, w, h, x=(0, 1), v=(0, 1)):
    """把一束画拉直成长方形：每一行都从左边线铺到右边线。给实心的部件（辫子、卷）当贴图用。"""
    from scipy.ndimage import map_coordinates
    H_, W_ = p.img.shape[:2]
    vs = np.linspace(*v, h)
    g = np.linspace(0, 1, len(p.left))
    lo, hi = np.interp(vs, g, p.left) + .01, np.interp(vs, g, p.right) - .01
    xs = lo[:, None] + (hi - lo)[:, None] * np.linspace(*x, w)[None]
    at = [np.repeat(vs * (H_ - 1), w).reshape(h, w), xs * (W_ - 1)]
    return np.stack([map_coordinates(p.img[..., c], at, order=1, mode="nearest") for c in range(4)], -1)
