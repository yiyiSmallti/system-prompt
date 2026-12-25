"""配角和路人的脸：54 个人，十八个底子，每人再改几处。

    import faces
    stage.show(..., style=faces.FACES["guard"], shape=cast.SHAPE["guard"])
    person.Look(..., style=faces.FACES["guard"], shape=cast.SHAPE["guard"])
    closet.outfit(hands=dict(mats=dict(tone=faces.TONES["guard"])))

FACES[id] 是 face.Style 的子类 Style，多出鼻形、耳朵、腮帮子、面部记号几项。这几项 face.py 不认识，所以导入本模块时给 face.build、
face.mats 各套了一层：只对本模块的 Style 起作用，别人的脸照旧。皱纹、胡茬、痣就在这一层里加进脸的部件，表情的形态键自动带上它们，
组装时不用再加一遍 marks(id)；marks(id) 是单独拿出来看用的。

记号是从脸皮上原样揭下来的一层面（同一套布线，抬高四分之一毫米），所以眨眼、张嘴时和皮肤一起动，不会离开也不会陷进去。

造型的写法：mold(底子的参数, 改动) -> Style。参数都是厘米，原点在下巴尖，x 从中线往外，z 往上，左右对称；
眼睛由中心、宽、上下张开多少、眼尾高低和一种眼皮曲线定形，睁着就是眯的、耷拉的，表情在这个样子上再加。
"""
import colorsys
import functools
from dataclasses import dataclass, field, replace

import numpy as np
from PIL import Image, ImageDraw
from scipy.spatial import cKDTree

import face as FC
import hands as HD
import head as H
import mesh
import parts as PT

CHIN = FC.CHIN
LIFT = .025                                         # 记号离脸皮多远；双眼皮线是 .03，眉毛是 .05，唇线到 .024


@dataclass
class Style(FC.Style):
    who: str = ""
    marks: tuple = ()                               # 记号，见 PEN
    nose3: tuple = (0, 0, 0, 0)                     # 鼻子：宽多少（成）、鼻尖往下、往前、鼻梁中段鼓出来
    ear: tuple = (1.0, 0.0)                         # 耳朵大小、往下挪
    jowl: float = 0.0                               # 腮帮子往外鼓多少
    sag: float = 0.0                                # 嘴角两旁的肉往下坠多少
    square: float = 0.0                             # 下巴多宽多平，0 是尖的
    short: float = 0.0                              # 下巴尖往上收多少（小孩、圆脸）
    fang: float = 0.0                               # 左边一颗小虎牙露多长
    lipw: float = 1.0                               # 唇线粗细，成年人的嘴画得更实
    beard: object = None                            # beard.py 的一副胡子，用 bearded(id) 取


# ---- 颜色 --------------------------------------------------------------------------------------------
def _rgb(h):
    return np.array([int(h.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4)], float) / 255


def _hex(c):
    return "#%02X%02X%02X" % tuple(int(round(v * 255)) for v in np.clip(c, 0, 1))


def _mix(a, b, k):
    return _hex(_rgb(a) + (_rgb(b) - _rgb(a)) * k)


def _mul(a, k):
    return _hex(_rgb(a) * np.array(k))


def skin_set(skin):
    """一个肤色配出背光、墨线、唇线。越深的皮肤背光压得越重，不然看不出明暗。"""
    k = np.clip((.93 - _rgb(skin).mean()) / .40, 0, 1)
    f = lambda a, b: np.array(a) + (np.array(b) - np.array(a)) * k
    return dict(skin=skin, skin_shade=_mul(skin, f((.935, .830, .830), (.83, .72, .76))), ink=_mul(skin, f((.54, .37, .37), (.46, .34, .34))),
                line=_mul(skin, f((.55, .31, .31), (.50, .32, .32))), crease_color=_mul(skin, f((.71, .53, .49), (.62, .50, .48))))


def iris_set(c, dark=1.0):
    """一个主色铺成上深下亮的虹膜。"""
    hue, light, sat = colorsys.rgb_to_hls(*_rgb(c))
    c = _hex(colorsys.hls_to_rgb(hue, light, min(sat * 1.3, 1)))
    k = lambda v: _mul(c, (v * dark,) * 3)
    w = lambda v: _hex(colorsys.hls_to_rgb(hue, light + (1 - light) * v, min(sat * 1.25, 1)))          # 直接掺白会发灰，大眼睛像玻璃珠
    return dict(iris=((.95, k(.30)), (.42, k(.54)), (.05, c), (-.38, w(.26)), (-.80, w(.55))), iris_arc=w(.76), iris_rim=k(.34), pupil=_mix(k(.16), "#0D0D14", .5))


# ---- 眼、眉、脸型 -------------------------------------------------------------------------------------
_T, _B = (.06, .17, .34, .56, .77, .91), (.10, .30, .55, .78, .92)
LID = {     # 上眼皮、下眼皮离眼角连线多高（成）：形状的差别全在这里
    "soft": ((.54, .87, .99, .92, .69, .36), (.41, .79, 1.0, .92, .56)),        # 母版那种
    "round": ((.60, .92, 1.0, .98, .80, .46), (.50, .86, 1.0, .90, .58)),
    "cat": ((.42, .72, .93, 1.0, .88, .54), (.46, .84, 1.0, .82, .44)),         # 最高点靠外
    "flat": ((.66, .94, 1.0, .97, .86, .56), (.42, .80, 1.0, .94, .60)),        # 上眼皮一条平线，半睁
    "droop": ((.62, .95, 1.0, .88, .60, .26), (.36, .72, .96, 1.0, .72)),       # 外半边耷下来
    "hood": ((.52, .86, 1.0, .84, .48, .12), (.40, .80, 1.0, .88, .50)),        # 老人，眼皮压住眼尾
    "smile": ((.60, .92, 1.0, .94, .74, .40), (.30, .52, .60, .52, .30)),       # 下眼皮往上托，笑模样
}


def _eye(x, w, z, tilt, up, lo, kind):
    """眼中心 x、宽、眼角连线中点的高度、眼尾比内眼角高多少、上下各张开多少。"""
    U, L = LID[kind]
    a, b = (x - w / 2, z - tilt / 2), (x + w / 2, z + tilt / 2)
    base = lambda t: a[1] + (b[1] - a[1]) * t
    q = min(lo, .82) / .82
    line = [(t, base(t) - k * (.35 + .65 * q)) for t, k in zip((0, .22, .52, .80, 1), (.02, .38, .62, .62, .36))]
    return H.Eye(a, b, tuple((t, base(t) + up * k) for t, k in zip(_T, U)), tuple((t, base(t) - lo * k) for t, k in zip(_B, L)), closed=tuple(line))


def _brow(x0, x1, z, arch, slope, w, kind="girl"):
    """眉：内端、外端、高度、拱多高、外端比内端高多少、最粗多少。"""
    q = np.array([0, .19, .45, .73, 1])
    peak = {"girl": (0, .62, 1, .85, .05), "straight": (.1, .5, .8, 1, .15), "arch": (0, .35, .8, 1.0, .0), "old": (.2, .8, 1, .55, -.45), "bushy": (.1, .65, 1, .75, -.10)}[kind]
    w = w * (1.10 if kind in ("girl", "arch") else 1.42 if w < .45 else 1.18)
    z = z - (.0 if kind in ("girl", "arch") else .12)
    ws = {"girl": (.10, 1, .90, .55, .04), "straight": (.45, .95, 1, .72, .05), "arch": (.35, 1, .82, .50, .04), "old": (.35, .85, 1, .90, .10), "bushy": (.55, .95, 1, .85, .12)}[kind]
    return (dict(brow=tuple((float(x0 + (x1 - x0) * a), float(z + arch * p + slope * (a - .5))) for a, p in zip(q, peak)), brow_w=tuple(max(w * v, .008) for v in ws)))


def _rings(cheek=0.0, jaw=0.0, blunt=0.0, chin=0.0):
    """下半张脸：cheek 颧骨下面宽多少，jaw 下颌角宽多少，blunt 下巴多方（0 是母版的尖下巴），chin 下巴尖降多少（负数，长脸）。
    只改粗细，r>=5 的圈号不挪位置：头发按圈号找头皮。"""
    t = H.RINGS.copy()
    i = np.arange(len(t))
    g = lambda c, s: np.exp(-((i - c) / s) ** 2)
    t[:, 3] += cheek * g(7.5, 2.6) * np.where(i > 10, 0, 1) + jaw * g(4, 2.4)
    t[:, 7] *= 1 + blunt * g(4.2, 2.6)
    t[:, 0] += chin * np.clip((8 - i) / 4, 0, 1)                    # 往上抬会让 head.contour 取不到最底下一行，抬的那份走 Style.short
    return t


LASHES = {   # 睫毛：上缘粗细、眼尾的尖、闭眼时的尖、弯尖、下睫毛粗细
    "girl": ((.10, .17, .24, .30, .28, .18), (.70, .16), (.56, .06), FC.Style.spikes, .048),
    "cat": ((.08, .15, .23, .32, .33, .24), (.86, .42), (.66, .16), ((.72, 1.00, (.52, .34), (.38, .20)), (1.00, 1.35, (.14, -.10), (.10, -.24))), .044),
    "long": ((.10, .18, .27, .34, .33, .22), (.80, .10), (.62, .04), ((.70, 1.00, (.62, .26), (.42, .18)), (1.00, 1.35, (.16, -.18), (.12, -.28)), (.50, .68, (.40, .30), (.26, -.24)), (.32, .46, (.22, .24), (.16, -.20))), .052),
    "soft": ((.08, .14, .19, .23, .21, .13), (.50, .04), (.42, .02), ((.76, 1.00, (.36, .10), (.28, .08)), (1.00, 1.35, (.10, -.14), (.08, -.20))), .040),
    "boy": ((.07, .13, .19, .23, .22, .15), (.42, .02), (.36, .00), ((.80, 1.00, (.28, .05), (.22, .03)),), .034),
    "man": ((.06, .13, .19, .23, .22, .14), (.36, -.02), (.30, -.02), ((.80, 1.00, (.20, .02), (.16, .00)),), .036),
    "old": ((.05, .10, .14, .16, .15, .10), (.36, -.15), (.28, -.10), (), .030),
    "kid": ((.09, .17, .25, .30, .27, .16), (.46, .10), (.40, .04), ((.72, 1.00, (.40, .20), (.30, .14)),), .044),
}


def mold(who, base, **k):
    """底子加改动 -> Style。改动里认得的词：
    skin iris(主色) hair(眉毛的颜色) lash(LASHES 的键) eye=(x, 宽, z, 眼尾高低, 上, 下, 曲线) open(整体睁大几成) ball=(虹膜横、竖半径) gaze(虹膜中心在开口的几成高)
    brow=(内, 外, z, 拱, 斜, 粗, 式样) cheek jaw blunt chin 见 _rings；tip 下巴尖；hollow 两颊鼓(正)凹(负)；mouth=(半宽, z, 嘴角)；
    nose 鼻子高低；其余直接是 Style 的字段。"""
    q = {**BASE[base], **k}
    p = lambda n, d=None: q.pop(n, d)
    x, w, z, tilt, up, lo, kind = p("eye")
    o = p("open", 1.0)
    e = _eye(x, w, z, tilt, up * o, lo * (1 + (o - 1) * .6), kind)
    ball, gaze = p("ball"), p("gaze", .66)
    hi, bot = max(v for _, v in e.upper), min(v for _, v in e.lower)
    lw, wing, shut, spikes, lower = LASHES[p("lash", "girl")]
    b, hair = p("brow"), p("hair", "#33343D")
    m, chin = p("mouth"), p("chin", 0)
    st = dict(who=who, short=max(chin, 0), iris_at=(x - .16 * w / 3.72, bot + (hi - bot) * gaze), iris_r=ball, lash_w=lw, wing=wing, wing_shut=shut, spikes=spikes, lower=lower,
              brow_color=hair, **iris_set(p("iris"), p("deep", 1.0)), **skin_set(p("skin")), **_brow(*b))
    st["face"] = H.Face(rings=_rings(p("cheek", 0), p("jaw", 0), p("blunt", 0), min(chin, 0)), eye=e, mouth=H.Mouth(half=m[0], z=m[1], curve=m[2]),
                        nose=p("nose", 1.0), socket=p("socket", 1.0), cheek=p("hollow", 1.0), chin=p("tip", 1.0))
    st.update(q)
    return Style(**st)


# ---- 记号 --------------------------------------------------------------------------------------------
# 一笔一项：(笔, 参数…)。点写右半边，左右都画；笔名第一个字母大写只画人物左侧，前面带减号只画右侧。
def lines(*names, k=1.0):
    """老人脸上的几组皱纹，按名字取。k 是深浅。"""
    out = []
    for n in names:
        for m in WRINKLES[n]:
            out.append((m[0], *m[1:-1], min(m[-1] * k * 1.1, 1)))
    return tuple(out)


WRINKLES = {
    # ("fold", 点, 线粗, 旁边影子多宽（正数在线的下侧或外侧）, 深浅)；("line", 点, 线粗, 深浅)
    "smile": (("fold", ((1.18, 4.92), (1.72, 4.34), (2.12, 3.70), (2.34, 3.06)), .052, .10, .80),),
    "deep": (("fold", ((1.18, 5.02), (1.78, 4.36), (2.26, 3.60), (2.56, 2.80), (2.66, 2.30)), .066, .15, 1.0),),
    "hint": (("line", ((1.50, 4.62), (1.86, 4.16), (2.04, 3.66)), .042, .60),),
    "mouth": (("line", ((1.62, 2.50), (1.86, 2.06), (1.88, 1.52)), .044, .75),),
    "chin": (("line", ((.0, 1.62), (.42, 1.66), (.80, 1.52)), .040, .60),),
    "crow": (("line", ("crow", .10, .75), .036, .70), ("line", ("crow", -.22, .82), .036, .75), ("line", ("crow", -.55, .70), .032, .60)),
    "crow1": (("line", ("crow", -.05, .55), .030, .50), ("line", ("crow", -.36, .55), .030, .50)),
    "brow": (("line", ((.0, 12.16), (1.2, 12.24), (2.4, 12.18), (3.5, 11.90)), .046, .60), ("line", ((.0, 13.12), (1.0, 13.20), (2.0, 13.14), (2.8, 12.98)), .040, .48)),
    "brow3": (("line", ((.0, 11.62), (1.0, 11.78), (2.4, 11.84), (4.1, 11.36)), .054, .80), ("line", ((.0, 12.56), (1.4, 12.62), (2.9, 12.56), (4.3, 12.14)), .052, .74),
              ("line", ((.0, 13.46), (1.2, 13.52), (2.4, 13.42), (3.5, 13.12)), .044, .56)),
    "frown": (("line", ((.62, 9.15), (.52, 9.75), (.66, 10.35)), .044, .72),),
    "pouch": (("pouch", .62, .046, .85),),
    "pouch1": (("pouch", .46, .034, .55),),
    "lid": (("lid", .34, .036, .62),),
    "hollow": (("line", ((4.85, 4.95), (4.38, 4.05), (4.08, 3.10)), .044, .62), ("line", ((4.35, 4.75), (4.02, 4.10), (3.80, 3.50)), .032, .40)),
    "bone": (("line", ((5.0, 6.15), (4.45, 5.75), (3.75, 5.55)), .034, .50),),
    "jowl": (("line", ((2.55, 1.95), (3.05, 1.42), (3.75, 1.38)), .038, .55),),
    "nose": (("line", ((.84, 5.46), (.99, 5.14), (.86, 4.84)), .050, .90), ("line", ((.62, 4.80), (.36, 4.70), (.16, 4.80)), .046, .85)),
    "ridge": (("-line", ((.74, 7.75), (.50, 7.10), (.52, 6.30), (.70, 5.72)), .044, .70),),       # 侧着的一笔鼻梁，只画背光那边
    "lip": (("lip", .42, .55),),
    "bridge": (("line", ((.60, 7.55), (.52, 7.05), (.58, 6.55)), .034, .50),),
    "upper": (("line", ((.50, 3.78), (.56, 3.50)), .026, .45), ("line", ((.92, 3.68), (1.00, 3.42)), .026, .45)),
}


def _pix(S, box, n):
    """贴图每个像素落在脸上哪里：(X 带正负, Z, 绕头角度)。box 是脸皮贴图坐标里的一块。"""
    T, R, U, V, _ = FC._layout(S)
    h, w = n
    u = box[0] + (np.arange(w) + .5) / w * (box[1] - box[0]) - .5
    v = box[3] - (np.arange(h) + .5) / h * (box[3] - box[2])
    r = np.interp(v, V, R)
    j = np.interp(r, R, np.arange(len(R)))
    a = np.clip(j.astype(int), 0, len(R) - 2)
    k = (j - a)[:, None]
    Ur = U[:, a].T * (1 - k) + U[:, a + 1].T * k
    th = np.stack([np.interp(np.abs(u), Ur[i], T) for i in range(h)])
    P = S.base(th, r[:, None])
    return P[..., 0] * np.sign(u), P[..., 2], th


class _Paper:
    """往一块透明底上一层层叠颜色（直通 alpha）。"""

    def __init__(self, st, S, box, n):
        self.st, self.S, self.box, self.n = st, S, box, n
        self.X, self.Z, self.th = _pix(S, box, n)
        self.px = (box[3] - box[2]) / n[0] / (2 * FC._layout(S)[4])                # 一个像素多少厘米
        self.c, self.a = np.zeros((*n, 3)), np.zeros(n)

    def lay(self, mask, color, at=None):
        at = at or (slice(None), slice(None))
        m = np.clip(mask, 0, 1) * (self.th[at] < 96)
        self.c[at] = self.c[at] * (1 - m[..., None]) + _rgb(color) * m[..., None]
        self.a[at] = self.a[at] * (1 - m) + m

    def near(self, pts, reach):
        """离曲线多远、在曲线的几成、在哪一侧；只算附近一块。"""
        c = mesh.catmull(np.array(pts, float), 90)
        lo, hi = c.min(0) - reach, c.max(0) + reach
        m = (self.X > lo[0]) & (self.X < hi[0]) & (self.Z > lo[1]) & (self.Z < hi[1]) & (self.th < 96)
        if not m.any():
            return None
        r, q = np.where(m.any(1))[0], np.where(m.any(0))[0]
        at = (slice(r[0], r[-1] + 1), slice(q[0], q[-1] + 1))
        p = np.stack([self.X[at], self.Z[at]], -1)
        d, i = cKDTree(c).query(p.reshape(-1, 2))
        t = np.gradient(c, axis=0)[i]
        v = p.reshape(-1, 2) - c[i]
        side = np.sign(t[:, 0] * v[:, 1] - t[:, 1] * v[:, 0])
        s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))])
        return at, d.reshape(p.shape[:2]), (s[i] / s[-1]).reshape(p.shape[:2]), side.reshape(p.shape[:2])

    def line(self, pts, w, color, a=1.0, whole=False):
        q = self.near(pts, w + .1)
        if q is None:
            return
        at, d, t, _ = q
        end = np.sin(np.pi * np.clip(.5 + .5 * t if whole else t, .015, .985)) ** .7                # whole：从中线起笔，只收外端
        half, soft = np.maximum(w / 2 * end, self.px * .45), max(self.px * 1.3, .012)
        self.lay(np.clip((half - d) / soft + .5, 0, 1) * np.clip(end * 1.6, 0, 1) * a, color, at)

    def shade(self, pts, w, color, a, k):
        """线的一侧压一片影子，外边是硬的。"""
        q = self.near(pts, abs(w) + .1)
        if q is None:
            return
        at, d, t, side = q
        far = abs(w) * np.sin(np.pi * np.clip(t, 0, 1)) ** .8
        self.lay(np.clip((far - d) / (2 * self.px) + .5, 0, 1) * (side * np.sign(w) * k > 0) * (t > .01) * (t < .99) * a, color, at)

    def dot(self, x, z, rx, rz, color, a=1.0):
        m = (np.abs(self.X - x) < rx + .1) & (np.abs(self.Z - z) < rz + .1) & (self.th < 96)
        if m.any():
            r, q = np.where(m.any(1))[0], np.where(m.any(0))[0]
            at = (slice(r[0], r[-1] + 1), slice(q[0], q[-1] + 1))
            d = np.hypot((self.X[at] - x) / rx, (self.Z[at] - z) / rz)
            self.lay(np.clip((1 - d) * min(rx, rz) / (1.5 * self.px) + .5, 0, 1) * a, color, at)

    def hairs(self, pts, color, a, w):
        """一把短须：每根给两头的 (x,z)，按脸皮的展开位置画。"""
        h, wd = self.n
        k = 3
        im = Image.new("L", (wd * k, h * k))
        d = ImageDraw.Draw(im)
        th, r = self.S.find(np.abs(pts[:, :, 0]).ravel(), pts[:, :, 1].ravel())
        uv = FC.head_uv(self.S, th, r)
        u = .5 + (uv[:, 0] - .5) * np.sign(pts[:, :, 0].ravel())
        x = (u - self.box[0]) / (self.box[1] - self.box[0]) * wd * k
        y = (self.box[3] - uv[:, 1]) / (self.box[3] - self.box[2]) * h * k
        for i in range(0, len(x), 2):
            d.line([(x[i], y[i]), (x[i + 1], y[i + 1])], fill=255, width=max(int(round(w / self.px * k)), 1))
        self.lay(np.asarray(im.resize((wd, h), Image.BOX), float) / 255 * a, color)


def _draw(st, S, box, n):
    """把 st.marks 画成 RGBA。眼睛开口和嘴唇一圈不画。"""
    P = _Paper(st, S, box, n)
    dark = _mix(_mul(st.skin, (.50, .33, .31)), st.ink, .40)
    soft = _mix(st.skin, st.skin_shade, .95)
    e, m = st.face.eye, st.face.mouth
    lx, up, lo, _ = H.lid_curves(e, 40)
    out = np.array(e.outer)
    ax = np.abs(P.X)
    t = (ax - lx[0]) / (lx[-1] - lx[0])
    under = np.interp(ax, lx, lo) - P.Z
    bell = np.sin(np.pi * np.clip(t * .94 + .03, 0, 1)) ** .7

    def path(p):
        if p[0] == "crow":                                                        # 眼尾往外散开的一根
            a = out + [.42, p[1] * .55 - .05]
            return [tuple(a), tuple(a + [p[2] * .5, p[1] * .22]), tuple(a + [p[2], p[1] * .55 - .06])]
        return p
    for pen, *q in st.marks:
        sides, pen = (1,) if pen[0].isupper() else (-1,) if pen[0] == "-" else (1, -1), pen.lower().lstrip("-")
        for s in sides:
            R = lambda pts: [(x * s, z) for x, z in pts]
            if pen == "line":
                pts = path(q[0])
                P.line(R(pts), q[1] * 1.2, dark, q[2], whole=pts[0][0] == 0)
            elif pen == "fold":
                P.shade(R(q[0]), q[2], soft, .85 * min(q[3], 1), s)
                P.line(R(q[0]), q[1] * 1.15, dark, q[3])
            elif pen == "lip" and s > 0:                                          # 下唇底下的一笔 (半宽, 深浅)
                P.line([(-q[0], m.z - .50), (0, m.z - .58), (q[0], m.z - .50)], .046, dark, q[1])
            elif pen == "dot":                                                    # ((x, z), 半径, 颜色)
                P.dot(q[0][0] * s, q[0][1], q[1], q[1], q[2])
            elif pen in ("pouch", "lid"):                                         # (离眼皮多远, 线粗, 深浅)
                c = np.linspace(.10, .96, 12) if pen == "pouch" else np.linspace(.18, 1.10, 12)
                bz = np.sin(np.pi * np.clip(c * .86 + .07, 0, 1)) ** .8
                if pen == "pouch":
                    z = np.interp(c, (lx - lx[0]) / (lx[-1] - lx[0]), lo) - .10 - q[0] * bz
                else:
                    z = np.interp(c, (lx - lx[0]) / (lx[-1] - lx[0]), up) + .24 + st.crease + q[0] * bz - .5 * np.clip(c - .8, 0, 1)
                P.line(R(zip(lx[0] + (lx[-1] - lx[0]) * c, z)), q[1], dark, q[2])
        if pen == "rings":                                                        # 黑眼圈 (多高, 颜色, 深浅)
            g = np.clip((q[0] * bell - under) / (2.5 * P.px) + .5, 0, 1) * (t > 0) * (t < 1) * (under > 0)
            P.lay(g * q[2], q[1])
        elif pen == "tone":                                                       # 剃得发青的下巴 (颜色, 深浅)
            P.lay(_beard(ax, P.Z, m, .75) * q[1], q[0])
        elif pen == "stubble":                                                    # 胡茬 (根数, 颜色, 深浅, 种子)
            g = np.random.default_rng(q[3])
            x, z = g.uniform(-5.6, 5.6, 40000), g.uniform(.25, 4.6, 40000)
            ok = np.where(g.uniform(0, 1, 40000) < _beard(np.abs(x), z, m, .5) * np.exp(-(np.abs(x) / 3.6) ** 2))[0][:q[0]]
            x, z = x[ok], z[ok]
            a = np.radians(g.normal(0, 24, len(ok))) + np.sign(x) * np.radians(np.clip(np.abs(x) * 9, 0, 40))
            ln = g.uniform(.10, .19, len(ok))
            flat = np.clip(1.05 - np.abs(x) / 5.6, .08, 1)                          # 脸侧转过去了，横着的一点点展开就很长
            P.hairs(np.stack([np.stack([x, z], -1), np.stack([x + np.sin(a) * ln * flat, z - np.cos(a) * ln], -1)], 1), q[1], q[2], .026)
        elif pen == "freckles":                                                   # 雀斑 (个数, 种子, 深浅)
            g = np.random.default_rng(q[1])
            for i in range(q[0]):
                x = g.normal(0, 1) * .95 + (3.15 if i % 5 else 0)
                r = g.uniform(.045, .090)
                P.dot(x * (1 if i % 2 else -1), 5.70 + g.normal(0, .36) + (.55 if not i % 5 else 0), r * 1.15, r, _mul(st.skin, (.80, .60, .50)), q[2])
        elif pen == "flour":                                                      # 蹭上去的面粉 ((x, z), 大小)
            (x, z), r = q[0], q[1]
            for dx, dz, rx, rz in ((0, 0, .85, .40), (.55, .28, .62, .30), (-.55, -.22, .52, .24), (.95, -.18, .24, .13), (-1.02, .20, .16, .10), (.30, .74, .13, .09), (1.25, .30, .10, .07), (-.30, -.62, .12, .08)):
                P.dot(x + dx * r, z + dz * r, rx * r, rz * r, "#FFFFFF", .92)
    inside = (t > -.02) & (t < 1.02) & (P.Z < np.interp(ax, lx, up) + .02) & (under < .03)
    a = P.a * ~inside * np.where((np.abs(P.Z - m.z - m.curve * np.minimum(ax / m.half, 1.2) ** 2) < .15) & (ax < m.half + .12), 0, 1)
    c = np.where(P.a[..., None] > 1e-4, P.c / np.maximum(P.a, 1e-4)[..., None], _rgb(dark))
    from scipy.ndimage import distance_transform_edt
    i = distance_transform_edt(P.a <= .02, return_distances=False, return_indices=True)       # 透明处的颜色取最近一笔的，缩小时边上不发灰
    return np.dstack([c[i[0], i[1]], a])


def _beard(x, z, m, soft):
    """长胡子的地方（0..1）：人中两侧、下巴、沿下颌往耳朵走，让开嘴唇。"""
    s = H._step
    chin = s(2.05 + soft, 2.05 - soft, z - .42 * np.clip(x - 1.4, 0, 9)) * s(.1, .5, z)
    lip = s(1.75 + soft, 1.75 - soft, x) * s(m.z + .32, m.z + .32 + soft * .5, z) * s(4.35, 4.35 - soft, z + .35 * x)
    side = s(1.30, 1.30 + soft, x) * s(2.0 + soft, 2.0 - soft, x) * s(3.3, 2.4, z)
    away = s(.75, 1.15, np.hypot(x / (m.half + .30), (z - m.z + .05) / .52))
    return np.clip(np.maximum(np.maximum(chin, lip), side), 0, 1) * away


@functools.lru_cache(64)
def _box(key):
    """这个人的记号在脸皮贴图里占哪一块，和一张粗的透明度图（挑面用）。"""
    st = _KEY[key]
    S = H.Surface(st.face.rings)
    full = (.18, .82, .10, .93)
    a = _draw(st, S, full, (512, 768))[..., 3] > .02
    r, c = np.where(a.any(1))[0], np.where(a.any(0))[0]
    g = lambda i, n, lo, hi: lo + (hi - lo) * i / n
    box = (g(c[0] - 3, 768, *full[:2]), g(c[-1] + 4, 768, *full[:2]), g(512 - r[-1] - 4, 512, *full[2:]), g(512 - r[0] + 3, 512, *full[2:]))
    from scipy.ndimage import binary_dilation
    return box, full, binary_dilation(a, iterations=2)


_KEY = {}


def _key(st):
    k = repr((st.marks, st.skin, st.face.eye, st.face.mouth, st.crease)) + str(hash(np.asarray(st.face.rings).tobytes()))
    _KEY[k] = st
    return k


def _overlay(st, skin):
    """从脸皮上揭下有记号的那些面，往外抬一点。"""
    box, full, a = _box(_key(st))
    h, w = a.shape
    x = (skin.uv[:, 0] - full[0]) / (full[1] - full[0]) * w
    y = (full[3] - skin.uv[:, 1]) / (full[3] - full[2]) * h
    acc = np.concatenate([np.zeros((1, w + 1)), np.concatenate([np.zeros((h, 1)), np.cumsum(np.cumsum(a, 0), 1)], 1)])             # 积分图：一个面盖住的范围里有没有墨
    F = []
    for q in skin.f:
        x0, x1 = (int(np.clip(v, 0, w)) for v in (np.floor(x[q].min()), np.ceil(x[q].max())))
        y0, y1 = (int(np.clip(v, 0, h)) for v in (np.floor(y[q].min()), np.ceil(y[q].max())))
        if x1 > x0 and y1 > y0 and acc[y1, x1] - acc[y0, x1] - acc[y1, x0] + acc[y0, x0] > 0:
            F.append(q)
    v = skin.v + PT.normals(skin.v, skin.f) * LIFT * .01
    v, F, used = mesh.prune(v, F)
    uv = np.stack([(skin.uv[used, 0] - box[0]) / (box[1] - box[0]), (skin.uv[used, 1] - box[2]) / (box[3] - box[2])], -1)
    ok = [q for q in F if uv[q].min() > -.6 and uv[q].max() < 1.6]
    return PT.Part("face_marks", v, ok, "face_marks", np.clip(uv, 0, 1), 0, bones={"Head": np.ones(len(v))}, normals=skin.normals[used])


# ---- 鼻形、耳朵、腮帮子 -------------------------------------------------------------------------------
def _warp(st, v, ear=False):
    """face.py 不分鼻形，这里把做好的点整个搬一下：位移只跟位置有关、处处光滑，所以睫毛、唇线、记号和每个表情都一起走，不会脱开。"""
    s = H._step
    x, d, z = v[:, 0] * 100, -v[:, 1] * 100, (v[:, 2] - CHIN) * 100
    X = np.abs(x)
    if ear:
        k, low = st.ear
        d, z = -1 + (d + 1) * k, 6.62 + (z - 6.62) * k - low
        x = x + np.sign(x) * (st.jowl * .35 * s(.3, -1.6, d) + (k - 1) * 1.2 * s(0, -1.8, d))
        return np.stack([x * .01, -d * .01, z * .01 + CHIN], -1)
    wide, drop, fore, hump = st.nose3
    front = s(4.0, 6.2, d)
    near = np.exp(-(X / 1.15) ** 4) * front
    tip = near * s(3.9, 4.9, z) * s(7.4, 5.5, z)
    x = x * (1 + wide * tip)
    dz = -drop * tip - st.sag * np.exp(-((X - 2.7) / 1.4) ** 2 - ((z - 2.6) / 1.5) ** 2) * front + st.short * s(2.5, .3, z) * s(-2.0, 4.0, d)
    d = d + fore * tip * np.exp(-(X / .55) ** 2) + hump * np.exp(-(X / .50) ** 2 - ((z - 6.75) / .75) ** 2) * front
    low = s(-2.5, 3.5, d)
    x = x * (1 + 1.15 * st.square * np.exp(-(X / 3.0) ** 2) * s(3.4, .3, z) * low)        # 只撑开正中，下颌角不跟着变方
    dz = dz + .34 * st.square * np.exp(-(X / 1.0) ** 2) * s(1.3, .1, z) * low
    g = np.exp(-((z - 3.0) / 1.9) ** 2) * s(1.2, 4.0, X) * s(-2.0, 1.0, d)
    x = x + np.sign(x) * st.jowl * g
    return np.stack([x * .01, -d * .01, (z + dz) * .01 + CHIN], -1)


def _fang(st, face):
    """小虎牙：挂在上唇线上，张嘴时留在上面。"""
    f = face or st.face
    S = H.Surface(f.rings)
    x, up, _ = H.mouth_curves(f.mouth, 16)
    c, w = -(.55 - .20 * f.mouth.round) * f.mouth.half, .16 * (1 - .5 * f.mouth.round)                                                # 三视图画在右边（画面左侧）
    q = np.array([c - w, c - w * .45, c, c + w * .45, c + w])
    top = np.interp(np.abs(q), x[::-1], up[::-1]) + .015
    long = st.fang * (.55 + .45 * min((f.mouth.open_up + f.mouth.open_down) / .4, 1))       # 闭嘴时短一截
    low = top - long * np.array([.03, .62, 1.0, .72, .03]) - .012
    P = np.concatenate([FC.skin_at(S, f, np.abs(q), np.full(5, f.mouth.z + .10), .055) * [1, 1, 0] + np.stack([np.zeros(5), np.zeros(5), z], -1) for z in (top, low)])
    P[:, 0] = np.tile(q, 2)
    F = [[i + 5, i + 6, i + 1, i] for i in range(4)]
    v = H.world(P, CHIN)
    n = np.tile([0, -1., 0], (10, 1))
    return PT.Part("face_fang", v, F, "face_teeth", np.stack([np.tile(np.linspace(.1, .9, 5), 2), np.repeat([.9, .1], 5)], -1), .0006, st.ink, bones={"Head": np.ones(10)}, normals=n)


def _finish(st, out, face):
    skin = None
    if st.fang:
        out.append(_fang(st, face))
    for p in out:
        if p.name == "face_lipline" and st.lipw != 1:                             # 四条带子（右上右下、左上左下），每条是下沿、中线、上沿三排点
            q = p.v.reshape(4, 3, -1, 3)
            p.v = (q[:, 1:2] + (q - q[:, 1:2]) * np.array([1, 1, st.lipw])).reshape(-1, 3)
        elif p.name == "face_sclera":                                             # 小孩的眼睛大，下缘出了眼白贴图的范围，会绕回去取到上面的影子
            p.uv = np.clip(p.uv, .002, .998)
        p.v = _warp(st, p.v, p.name.startswith("ear"))
        if p.name == "face_skin":
            skin = p
    if st.marks:
        out.append(_overlay(st, skin))
    return out


def paint(st, path, n=1024):
    """记号的贴图。小痣用不着大图：每厘米 90 个像素封顶。"""
    S = H.Surface(st.face.rings)
    box = _box(_key(st))[0]
    k = FC._layout(S)[4]
    size = [int(np.clip(2 ** np.ceil(np.log2(v / (k * m) * 62)), 64, n)) for v, m in ((box[3] - box[2], 2), (box[1] - box[0], 1))]
    a = _draw(st, S, box, tuple(size))
    Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype("uint8"), "RGBA").save(path)
    return path


def _calm(st, f):
    """表情的幅度是按母版的大眼睛、平嘴角定的：小眼睛照样睁大、弯成笑眼会吓人，天生上翘的嘴角撮起嘴来会变成一顶皇冠。按这张脸的大小收一收。"""
    e, m, e0, m0 = f.eye, f.mouth, st.face.eye, st.face.mouth
    k = float(np.clip((max(v for _, v in e0.upper) - min(v for _, v in e0.lower)) / 1.62, .30, 1))
    e = replace(e, wide=e.wide * k, smile=e.smile * (.40 + .60 * k), tilt=e.tilt * (.55 + .45 * k), squint=e.squint * (.4 + .6 * k))
    if m.curve == m0.curve and (m.round or m.half != m0.half):                      # 这个表情自己没有动嘴角
        m = replace(m, curve=m.curve * min(m.half * (1 - .34 * m.round) / m0.half, 1) ** 2 * (1 - .8 * m.round))
    elif m.curve > 0:                                                             # 平时就笑眯眯的人，笑起来不能反而收了
        m = replace(m, curve=max(m.curve, m0.curve * 1.15), half=max(m.half, m0.half * 1.05))
    if not m.round and m.open_down > .2:
        m = replace(m, half=max(m.half, m0.half * .84))                              # 嘴宽的人张开也宽
    return replace(f, eye=e, mouth=m)


def _attach():
    """给 face.build、face.mats 套一层。重复导入只套一次。"""
    if getattr(FC, "_with_faces", False):
        return
    make, dye = FC.build, FC.mats

    def build(b=None, st=None, face=None, brow=(0, 0, 0), ears=True):
        if not hasattr(st, "nose3"):
            return make(b, st, face, brow, ears)
        face = None if face is None else _calm(st, face)
        return _finish(st, make(b, st, face, brow, ears), face)

    def mats(texdir, st=None, size=2048):
        out = dye(texdir, st, size)
        if getattr(st, "marks", None) and hasattr(st, "nose3"):
            out["face_marks"] = PT.Mat("#FFFFFF", image=paint(st, texdir + "/face_marks.png"), alpha=True, kind="flat")
        return out
    FC.build, FC.mats, FC._with_faces = build, mats, True


_attach()


# ---- 底子 --------------------------------------------------------------------------------------------
_G = dict(skin="#FDEDE3", iris="#6B4A3E", lash="girl", ball=(1.22, 1.38), gaze=.79, mouth=(.74, 2.90, -.04), blush=.17)
_M = dict(skin="#F8E2D3", iris="#5A4A42", lash="man", ball=(.84, .90), gaze=.60, nose=1.12, blush=.03, lid=.14, crease=.13, lipw=1.7, nose3=(.12, .22, .06, .05))
BASE = {
    # 少女：圆的、挑的、困的
    "girl_round": dict(_G, eye=(3.80, 3.66, 7.46, .34, .92, .86, "round"), brow=(1.62, 5.60, 10.20, .30, -.06, .19, "girl"), cheek=.12, hollow=1.25),
    "girl_cat": dict(_G, lash="cat", eye=(3.80, 3.80, 7.56, .82, .72, .70, "cat"), ball=(1.12, 1.24), brow=(1.55, 5.75, 9.92, .22, .46, .19, "arch"), mouth=(.72, 2.94, -.08), jaw=-.06, blush=.10),
    "girl_sleepy": dict(_G, eye=(3.80, 3.72, 7.40, .10, .42, .80, "flat"), ball=(1.20, 1.32), gaze=.70, brow=(1.70, 5.50, 10.34, .22, -.34, .16, "girl"), mouth=(.60, 2.96, -.05), cheek=.14, hollow=1.35, chin=.10),
    # 少年：和气的、冷的、精神的
    "boy_mild": dict(_G, lipw=1.25, lash="boy", eye=(3.76, 3.42, 7.68, .10, .70, .62, "droop"), ball=(1.06, 1.16), gaze=.72, brow=(1.58, 5.70, 9.92, .26, -.12, .25, "girl"), mouth=(.90, 2.98, .05),
                     jaw=.18, blunt=.10, nose=1.04, hollow=.6, blush=.07, lid=.22, crease=.16, nose3=(.04, .08, 0, 0), square=0.1),
    "boy_cool": dict(_G, lipw=1.25, lash="boy", eye=(3.76, 3.50, 7.84, .34, .42, .52, "flat"), ball=(.98, 1.06), gaze=.66, brow=(1.50, 5.80, 9.52, .16, .24, .27, "straight"), mouth=(.80, 3.00, -.10),
                     jaw=.16, blunt=.06, nose=1.08, hollow=.3, blush=.03, lid=.20, crease=.14, chin=-.12, nose3=(.02, .16, .04, 0), square=0.1),
    "boy_lively": dict(_G, lipw=1.25, lash="boy", eye=(3.78, 3.44, 7.72, .40, .62, .60, "cat"), ball=(1.02, 1.12), gaze=.70, brow=(1.52, 5.78, 9.72, .24, .34, .32, "straight"), mouth=(.92, 3.00, .02),
                       jaw=.24, blunt=.12, nose=1.05, hollow=.5, blush=.06, lid=.20, crease=.15, nose3=(.06, .08, 0, 0), square=0.14),
    # 成年女：温和的、利落的
    "woman_soft": dict(_G, lipw=1.25, eye=(3.76, 3.48, 7.68, .30, .68, .64, "soft"), ball=(1.08, 1.18), gaze=.74, brow=(1.62, 5.62, 9.98, .28, -.10, .19, "girl"), mouth=(.86, 2.92, .02), lip="#D9787A",
                       nose=1.04, blush=.12, nose3=(0, .10, .02, 0), cheek=.04, square=0.05),
    "woman_cool": dict(_G, lipw=1.35, lash="cat", eye=(3.76, 3.50, 7.80, .52, .50, .54, "flat"), ball=(1.00, 1.08), gaze=.68, brow=(1.52, 5.72, 9.66, .24, .30, .18, "arch"), mouth=(.84, 2.96, -.08), lip="#C9666E",
                       nose=1.10, blush=.05, hollow=.4, jaw=-.04, chin=-.10, nose3=(-.04, .16, .04, .03)),
    # 成年男：清瘦、方脸、壮
    "man_lean": dict(_M, eye=(3.72, 3.22, 8.02, .24, .40, .42, "flat"), brow=(1.48, 5.62, 9.52, .16, .18, .27, "straight"), mouth=(1.16, 2.86, -.06), jaw=.10, blunt=.12, chin=-.34, hollow=-.5, square=0.14),
    "man_square": dict(_M, eye=(3.74, 3.16, 7.98, .16, .40, .40, "soft"), brow=(1.44, 5.72, 9.44, .20, .12, .38, "straight"), mouth=(1.28, 2.78, -.05), jaw=.36, blunt=.24, chin=-.30, hollow=.1, cheek=.04, tip=.55,
                       nose3=(.24, .22, .06, .06), square=0.24),
    "man_soft": dict(_M, lash="soft", eye=(3.74, 3.38, 7.88, .02, .52, .48, "droop"), ball=(.94, 1.02), gaze=.66, brow=(1.62, 5.60, 9.78, .22, -.12, .22, "girl"), mouth=(1.08, 2.90, .0), jaw=.08, blunt=.08, chin=-.26,
                     hollow=.1, nose=1.08, lid=.22, nose3=(.0, .16, .04, 0), square=0.10),
    "man_big": dict(_M, eye=(3.78, 3.10, 7.90, .10, .36, .38, "soft"), brow=(1.36, 5.86, 9.36, .22, .22, .58, "bushy"), mouth=(1.46, 2.74, .03), jaw=.66, blunt=.40, cheek=.34, chin=-.26, hollow=.8, tip=.30, jowl=.40,
                    nose3=(.42, .20, .10, .04), ear=(1.05, 0), square=0.38),
    # 中老年女：圆脸
    "auntie": dict(_G, lipw=1.6, skin="#FBE4D4", lash="soft", eye=(3.78, 3.22, 7.66, .10, .52, .44, "smile"), ball=(.94, 1.00), gaze=.60, brow=(1.62, 5.60, 9.62, .34, -.10, .24, "arch"), mouth=(1.10, 2.86, .12), lip="#D27C74",
                   cheek=.24, jaw=.06, blunt=.20, chin=.06, hollow=1.8, tip=.35, jowl=.36, nose=1.05, blush=.20, lid=.22, crease=.15, nose3=(.22, .10, 0, 0), square=0.36),
    # 老人：瘦的、圆的、敦实的
    "grandpa": dict(_M, skin="#F6DECE", iris="#6E7076", lash="old", eye=(3.70, 3.02, 8.00, -.12, .34, .34, "hood"), ball=(.76, .80), gaze=.58, brow=(1.42, 5.60, 9.50, .22, -.20, .34, "old"), hair="#C9C6CC", lash_tip="#7A5A52",
                    mouth=(1.28, 2.76, -.14), jaw=.06, blunt=.16, chin=-.32, hollow=-1.5, tip=.55, sag=.10, nose3=(.26, .42, .10, .16), ear=(1.14, .22), socket=1.5, square=0.22),
    "granny": dict(_G, lipw=1.6, skin="#F8E0D0", iris="#665E5C", lash="old", eye=(3.72, 2.94, 7.62, -.10, .36, .32, "smile"), ball=(.76, .80), gaze=.58, brow=(1.70, 5.40, 9.62, .30, -.34, .20, "old"), hair="#B9B3BA",
                   mouth=(1.06, 2.84, .10), lip="#CF8F86", cheek=.20, jaw=.06, blunt=.18, chin=.04, hollow=1.2, tip=.35, jowl=.34, sag=.16, blush=.16, lid=.20, crease=.13, nose3=(.24, .26, 0, .02), ear=(1.08, .14), square=0.36),
    "elder_stout": dict(_M, skin="#F1CFB4", iris="#5E5A58", lash="old", eye=(3.74, 3.02, 7.92, .10, .32, .34, "hood"), ball=(.78, .82), gaze=.58, brow=(1.34, 5.84, 9.30, .22, .22, .56, "bushy"), hair="#8E8C92",
                        mouth=(1.34, 2.72, -.10), jaw=.40, blunt=.36, cheek=.30, chin=-.06, hollow=.8, tip=.25, jowl=.58, sag=.16, nose3=(.46, .32, .12, .08), ear=(1.12, .16), square=0.46),
    # 小孩
    "kid_girl": dict(_G, skin="#FEEFE6", lash="kid", eye=(3.82, 3.74, 7.06, .16, 1.14, 1.00, "round"), ball=(1.42, 1.58), gaze=.70, brow=(1.90, 5.10, 10.20, .28, -.16, .16, "girl"), mouth=(.58, 2.96, .02),
                     cheek=.30, jaw=.20, blunt=.26, chin=.34, hollow=2.4, tip=.20, nose=.72, blush=.36, nose3=(0, -.22, 0, 0), ear=(.94, -.05), square=0.22),
    "kid_boy": dict(_G, skin="#F9DFCB", lash="kid", eye=(3.80, 3.50, 7.20, .22, .98, .84, "round"), ball=(1.28, 1.42), gaze=.70, brow=(1.66, 5.40, 9.86, .22, .16, .30, "straight"), mouth=(.80, 2.96, .08),
                    cheek=.28, jaw=.28, blunt=.30, chin=.26, hollow=2.0, tip=.20, nose=.78, blush=.24, crease=.16, nose3=(.10, -.18, 0, 0), ear=(1.02, 0), square=0.28),
}

# ---- 每个人 -------------------------------------------------------------------------------------------
_CAST = {
    # 校园
    "teacher_homeroom": ("man_lean", dict(iris="#55504E", hair="#3A302D", eye=(3.72, 3.26, 8.02, .34, .38, .42, "flat"), mouth=(1.22, 2.86, -.07), brow=(1.44, 5.66, 9.46, .14, .30, .30, "straight"), marks=lines("hint", "nose", "lip", "pouch1", "ridge", k=.85))),
    "canteen_aunt": ("auntie", dict(iris="#5B4334", hair="#4A3830", jowl=.74, square=.48, hollow=2.2, blunt=.26, eye=(3.80, 3.24, 7.58, .06, .74, .56, "round"), brow=(1.60, 5.55, 9.62, .30, -.18, .28, "girl"), ball=(1.0, 1.08), mouth=(1.36, 2.96, .36),
                                    marks=lines("crow1", "nose", k=.8) + lines("smile", k=.45))),
    "librarian": ("man_soft", dict(skin="#FBE8DC", iris="#6B5444", hair="#6B4F43", eye=(3.76, 3.50, 7.86, -.16, .50, .52, "droop"), mouth=(.96, 2.96, -.03), marks=lines("nose", k=.6))),
    "nurse": ("woman_cool", dict(skin="#FCEAE2", iris="#5F5A78", hair="#3E3448", marks=(("-dot", (4.62, 6.36), .15, "#4A2F36"),) + lines("pouch1", k=.35))),
    "guard": ("elder_stout", dict(brow=(1.24, 5.84, 9.32, .16, .62, .60, "bushy"), hair="#77757C", mouth=(1.50, 2.68, -.16), marks=lines("deep", "pouch", "crow", "brow3", "frown", "nose", "lip", "lid", "jowl", "ridge", "chin"))),
    "band_vocal": ("girl_round", dict(iris="#B2434F", hair="#8E2F45", eye=(3.82, 3.70, 7.50, .48, 1.00, .84, "round"), ball=(1.26, 1.42), brow=(1.66, 5.55, 10.42, .34, .10, .19, "arch"), mouth=(1.00, 2.96, .26), blush=.26, fang=.62)),
    "band_bass": ("boy_cool", dict(skin="#F9E6DA", iris="#4E5A5C", hair="#23302E", eye=(3.78, 3.56, 7.86, .20, .34, .52, "flat"), brow=(1.55, 5.75, 9.42, .10, .06, .27, "straight"), mouth=(.74, 2.98, -.12), chin=-.26, lid=.26)),
    "band_guitar": ("boy_mild", dict(iris="#8A5B3C", hair="#5E4032", mouth=(1.00, 3.00, .22), eye=(3.78, 3.46, 7.62, .06, .76, .60, "smile"))),
    "club_ai_head": ("boy_cool", dict(skin="#FAE8DD", iris="#66705F", hair="#36413C", eye=(3.70, 3.34, 7.76, .06, .48, .58, "flat"), ball=(.84, .90), gaze=.60, brow=(1.62, 5.55, 9.74, .14, -.22, .24, "straight"), mouth=(.70, 3.06, -.09),
                                      jaw=.04, hollow=-.2, marks=(("rings", .62, "#A58496", .45),) + lines("pouch1", k=1.0))),
    "occult_head": ("girl_cat", dict(skin="#FEF2EC", iris="#9C86D2", hair="#2A2733", lash="girl", eye=(3.84, 3.76, 7.48, .36, .66, .82, "flat"), ball=(1.24, 1.38), gaze=.74, brow=(1.70, 5.40, 10.12, .06, .0, .16, "straight"), mouth=(.56, 2.92, -.02), blush=.06)),
    "astro": ("girl_sleepy", dict(skin="#FEF0E9", iris="#8E80B8", hair="#8A82A6", blush=.24, eye=(3.80, 3.74, 7.40, .0, .26, .80, "flat"))),
    "reporter": ("girl_cat", dict(iris="#A86A34", hair="#7C5A40", eye=(3.78, 3.72, 7.62, .90, .74, .62, "cat"), brow=(1.42, 5.75, 9.70, .16, .74, .22, "arch"), mouth=(.80, 2.96, -.05), nose=1.08, chin=-.08)),
    "gardener": ("boy_mild", dict(skin="#D3996C", iris="#A07A3C", hair="#7A5A40", eye=(3.74, 3.26, 7.90, .04, .46, .48, "droop"), ball=(.92, .98), gaze=.64, brow=(1.44, 5.80, 9.60, .22, -.04, .38, "straight"), mouth=(1.20, 2.90, .14),
                                  jaw=.44, blunt=.30, chin=-.14, hollow=.2, nose3=(.24, .18, .06, .03), sclera="#F4EFEE", blush=.10, lip="#B9675A", marks=lines("nose", "lip", "ridge", k=.7))),
    # 城里
    "clerk_day": ("woman_soft", dict(iris="#8A6246", hair="#6E5140", eye=(3.80, 3.54, 7.58, .24, .80, .70, "round"), ball=(1.16, 1.28), mouth=(.80, 2.94, .06), cheek=.10)),
    "clerk_night": ("woman_cool", dict(skin="#FBECE6", iris="#5B6272", hair="#24242C", lash="girl", eye=(3.78, 3.56, 7.62, .16, .40, .62, "flat"), ball=(1.08, 1.18), gaze=.70, brow=(1.66, 5.50, 9.92, .12, -.16, .17, "girl"), mouth=(.72, 2.92, -.06), chin=-.04,
                                       marks=(("rings", .58, "#A38BA4", .50),) + lines("pouch1", k=.65))),
    "book_owner": ("man_lean", dict(skin="#F5DECE", mouth=(1.22, 2.86, -.07), iris="#6A6650", hair="#2F2E28", lash="soft", eye=(3.70, 3.34, 7.94, -.08, .46, .46, "droop"), ball=(.90, .96), gaze=.64, brow=(1.52, 5.60, 9.56, .18, -.04, .30, "straight"), hollow=-.9,
                                    marks=(("tone", "#C3A79C", .34), ("stubble", 330, "#5A4A42", .85, 4)) + lines("hint", "nose", "lip", "pouch1", "ridge", k=.85))),
    "phone_master": ("man_square", dict(skin="#F6DBC7", iris="#5C6660", hair="#4A3B30", eye=(3.64, 3.22, 8.00, .46, .36, .36, "cat"), brow=(1.36, 5.70, 9.36, .10, .50, .34, "straight"), mouth=(1.30, 2.86, -.12), jaw=.24, blunt=.14,
                                        marks=(("tone", "#C9AFA2", .24), ("stubble", 120, "#6B574B", .70, 9)) + lines("frown", "nose", "lip", "ridge", k=.8))),
    "homeware_boss": ("auntie", dict(iris="#6E4430", hair="#7A2F30", lash="long", eye=(3.80, 3.34, 7.72, .34, .66, .54, "soft"), brow=(1.50, 5.80, 9.62, .42, -.04, .27, "arch"), mouth=(1.56, 2.88, .40), lip="#C2414A", jaw=.20, jowl=.30, chin=-.04, hollow=1.4,
                                     nose3=(.30, .14, .04, .03), marks=lines("smile", "crow", "nose", k=.8) + lines("brow", k=.45))),
    "accessory_owner": ("woman_soft", dict(skin="#FDEEE6", iris="#8C6076", hair="#8A6C76", lash="long", eye=(3.74, 3.60, 7.70, .34, .60, .58, "soft"), ball=(1.08, 1.16), brow=(1.66, 5.56, 9.86, .26, -.02, .15, "arch"), mouth=(.78, 2.94, .03), lip="#CC6676", jaw=-.08, chin=-.10)),
    "boutique_staff": ("boy_cool", dict(skin="#FCEBDF", iris="#8D8F88", hair="#A08F78", lash="soft", eye=(3.74, 3.48, 7.86, .62, .42, .44, "cat"), brow=(1.58, 5.72, 9.74, .24, .30, .19, "arch"), mouth=(.88, 2.96, .04), jaw=-.02, blunt=.0, nose=1.12)),
    "arcade_staff": ("girl_cat", dict(skin="#FCEAE1", iris="#7C7C98", hair="#4E7C6A", eye=(3.80, 3.74, 7.56, .66, .56, .66, "cat"), brow=(1.60, 5.70, 9.90, .20, .34, .20, "arch"), mouth=(.78, 2.92, -.10))),
    "record_owner": ("man_lean", dict(skin="#F4DBC9", iris="#6A5240", hair="#6F625A", eye=(3.72, 3.12, 8.04, .06, .38, .38, "hood"), brow=(1.44, 5.64, 9.62, .30, .10, .28, "arch"), mouth=(1.34, 2.82, -.05), jaw=.22, blunt=.22, chin=-.34, hollow=-1.6, jowl=-.10,
                                      nose3=(.16, .34, .10, .12), sag=.08, marks=lines("smile", "brow", "crow1", "nose", "lip", "hollow", "ridge", "pouch1", k=.85))),
    "cafe_owner": ("woman_soft", dict(iris="#7A5038", hair="#42302C", eye=(3.76, 3.44, 7.74, .20, .62, .60, "soft"), brow=(1.60, 5.66, 9.88, .22, -.04, .20, "straight"), mouth=(.92, 2.90, .07), lip="#CC6C68")),
    "baker": ("woman_soft", dict(skin="#FDEBDD", iris="#C38432", hair="#A8743A", eye=(3.82, 3.56, 7.52, .22, .84, .68, "round"), ball=(1.18, 1.30), mouth=(.96, 2.94, .20), cheek=.20, hollow=1.6, blunt=.10, blush=.28, marks=(("Flour", (4.05, 4.85), .92),))),
    "photographer": ("man_square", dict(skin="#F3D8C4", iris="#5F6A62", hair="#2A2A2E", eye=(3.74, 3.26, 7.98, .04, .44, .38, "smile"), brow=(1.42, 5.76, 9.50, .22, .02, .40, "straight"), jaw=.20, blunt=.16, chin=-.36, mouth=(1.34, 2.78, -.02), marks=lines("smile", "crow1", "nose", "lip", "pouch1", "ridge", k=.8))),
    "ramen_uncle": ("man_big", dict(skin="#EBBE96", iris="#4A3D36", hair="#25232A", lip="#BC6E5C", brow=(1.34, 5.90, 9.40, .22, .34, .62, "bushy"), mouth=(1.56, 2.76, .14), marks=(("tone", "#B99C8E", .30),) + lines("smile", "nose", "lip", "crow1", "frown", "ridge", "chin", k=.85))),
    "clocksmith": ("grandpa", dict(skin="#F8E3D6", iris="#6C7C8C", hair="#BDBAC2", eye=(3.60, 3.04, 8.06, -.02, .34, .32, "hood"), brow=(1.46, 5.60, 9.52, .18, .16, .36, "arch"), hollow=-2.6, chin=-.40, jowl=-.22, mouth=(1.20, 2.74, -.18), nose3=(.10, .46, .12, .24),
                                  marks=lines("deep", "brow3", "crow", "pouch", "hollow", "bone", "nose", "lip", "ridge", "chin", k=.95))),
    "scrap_seller": ("boy_lively", dict(skin="#F4DAC6", iris="#8A7748", hair="#2E2722", eye=(3.72, 3.40, 7.80, .18, .44, .54, "flat"), ball=(.88, .94), gaze=.62, brow=(1.44, 5.70, 9.46, .12, .16, .33, "straight"), mouth=(.96, 2.92, -.08), hollow=-.3, chin=-.16, nose3=(.12, .18, .04, .04),
                                        marks=(("rings", .42, "#B28C86", .35),) + lines("nose", "pouch1", k=.7))),
    "mask_seller": ("woman_cool", dict(skin="#FCEADD", iris="#7A6480", hair="#3A2C3C", eye=(3.76, 3.54, 7.74, .60, .54, .50, "smile"), brow=(1.62, 5.60, 9.88, .30, .10, .17, "arch"), mouth=(.96, 2.94, .18), lip="#B93D48", blush=.10)),
    "lost_child": ("kid_girl", dict(iris="#8A4E44", hair="#3B302E", brow=(1.90, 5.00, 10.24, .22, -.52, .16, "girl"), mouth=(.50, 2.96, -.10))),
    "courier": ("boy_lively", dict(skin="#F7DFCF", iris="#565E72", hair="#25262E", eye=(3.76, 3.40, 7.82, .42, .52, .50, "cat"), chin=-.10, marks=lines("nose", k=.45))),
    "river_grandpa": ("grandpa", dict(skin="#B87F58", iris="#5A4C44", hair="#EDEBEC", sclera="#EFE8E4", eye=(3.72, 3.04, 7.96, -.20, .32, .34, "hood"), brow=(1.34, 5.80, 9.42, .26, -.34, .52, "old"), jaw=.24, blunt=.26, hollow=-.8, mouth=(1.42, 2.74, -.08),
                                      nose3=(.44, .38, .14, .10), ear=(1.18, .26), lip="#9E5A4C", blush=.08, marks=lines("deep", "brow3", "crow", "pouch", "bone", "nose", "lip", "lid", "frown", "ridge", "chin"))),
    "cat_granny": ("granny", dict(jowl=.85, square=.52, short=.12, hollow=2.0, cheek=.30, mouth=(1.56, 2.98, .46), eye=(3.74, 2.90, 7.60, -.18, .36, .26, "smile"), marks=lines("deep", "crow", "pouch", "brow", "nose", "jowl", k=.85) + lines("upper", "lid", "bone", k=.8))),
    # 夜里
    "miko": ("girl_round", dict(skin="#FEF1EA", iris="#5E5C66", hair="#26252B", eye=(3.80, 3.58, 7.56, .40, .72, .72, "soft"), ball=(1.12, 1.24), gaze=.76, brow=(1.64, 5.56, 9.96, .10, .10, .19, "straight"), mouth=(.68, 2.92, .0), cheek=.0, hollow=.9, blush=.12)),
    "fortune": ("woman_cool", dict(skin="#F9E2D4", iris="#9A4A62", hair="#5A2234", lash="long", eye=(3.76, 3.66, 7.72, .44, .48, .58, "flat"), ball=(1.08, 1.16), brow=(1.60, 5.78, 9.80, .36, .22, .19, "arch"), mouth=(.94, 2.94, .06), lip="#A81F3C", blush=.08)),
    "station_staff": ("grandpa", dict(skin="#F7E0D0", iris="#66727C", hair="#8F8E96", eye=(3.72, 3.12, 8.02, .14, .38, .36, "soft"), brow=(1.42, 5.66, 9.52, .16, .18, .33, "straight"), hollow=-.4, jaw=.26, chin=-.24, sag=.04, mouth=(1.38, 2.78, -.03), nose3=(.16, .30, .08, .10), ear=(1.08, .12),
                                     marks=lines("smile", "crow", "nose", "lip", "pouch1", "brow", "ridge", k=.8))),
    "landlord": ("auntie", dict(skin="#FBE6D8", iris="#5A463E", hair="#2C2A2E", eye=(3.76, 3.16, 7.68, -.06, .48, .46, "droop"), brow=(1.66, 5.56, 9.72, .30, -.26, .20, "arch"), mouth=(1.06, 2.90, .24), jowl=.42, marks=lines("smile", "crow1", "pouch1", "nose", k=.85))),
    "cap_kid": ("kid_boy", dict(skin="#F6D6BC", iris="#5E4032", hair="#33261F", eye=(3.78, 3.44, 7.24, .36, .96, .78, "cat"), brow=(1.50, 5.40, 9.62, .16, .42, .36, "straight"), mouth=(1.00, 2.98, .26))),
    # 路人
    "crowd_girl_a": ("girl_round", dict(iris="#7A5A44", hair="#4A3A34", eye=(3.76, 3.50, 7.48, .20, .78, .76, "soft"), ball=(1.12, 1.24), mouth=(.72, 2.92, .02))),
    "crowd_girl_b": ("girl_cat", dict(skin="#F8DECC", iris="#5A6E58", hair="#3A3634", lash="girl", eye=(3.84, 3.58, 7.58, .50, .66, .56, "cat"), ball=(1.04, 1.14), brow=(1.52, 5.70, 9.86, .20, .26, .25, "straight"), mouth=(.96, 2.90, .17), jaw=.10, blunt=.08)),
    "crowd_girl_c": ("girl_sleepy", dict(iris="#6E7C94", hair="#6A5648", lash="soft", eye=(3.96, 3.38, 7.40, -.10, .66, .62, "droop"), ball=(1.04, 1.14), gaze=.74, brow=(1.86, 5.40, 9.90, .24, -.30, .20, "girl"), mouth=(.66, 2.98, .03), cheek=.26, blunt=.20, hollow=1.8, marks=(("freckles", 34, 3, .75),))),
    "crowd_boy_a": ("boy_lively", dict(iris="#5C4A40", hair="#2E2A2C", eye=(3.76, 3.36, 7.68, .22, .58, .56, "soft"), brow=(1.56, 5.62, 9.70, .22, .08, .27, "straight"), mouth=(.84, 2.96, .02))),
    "crowd_boy_b": ("boy_mild", dict(skin="#FBE6D9", iris="#6E5648", hair="#54433A", eye=(3.86, 3.22, 7.60, -.04, .56, .60, "round"), ball=(.94, 1.02), brow=(1.72, 5.50, 9.92, .20, -.30, .21, "girl"), mouth=(.72, 3.04, -.04), cheek=.22, blunt=.22, hollow=1.4, blush=.14, nose3=(.16, .02, 0, 0))),
    "crowd_office_f": ("woman_cool", dict(iris="#5E4A42", hair="#33292A", eye=(3.72, 3.36, 7.80, .36, .52, .52, "soft"), ball=(.98, 1.06), brow=(1.54, 5.62, 9.70, .22, .16, .20, "straight"), mouth=(.90, 2.90, .0), lip="#C75A5E", nose3=(.06, .16, .02, 0))),
    "crowd_office_m": ("man_lean", dict(iris="#4C423E", hair="#25242A", eye=(3.70, 3.10, 7.94, -.02, .38, .42, "soft"), brow=(1.56, 5.50, 9.60, .16, -.14, .26, "straight"), mouth=(1.12, 2.84, -.09), jaw=.24, blunt=.22, square=.26, hollow=.2, marks=(("rings", .44, "#B69489", .35),) + lines("pouch1", "hint", "nose", "lip", "ridge", k=.8))),
    "crowd_casual_f": ("woman_soft", dict(skin="#FAE1D0", iris="#6A4E3A", hair="#5C4236", eye=(3.84, 3.30, 7.58, .12, .62, .56, "smile"), ball=(1.00, 1.08), brow=(1.70, 5.60, 9.84, .26, -.14, .23, "girl"), mouth=(1.02, 2.88, .16), blunt=.22, cheek=.18, hollow=1.5, nose3=(.18, .08, 0, 0))),
    "crowd_casual_m": ("man_soft", dict(skin="#F3D7C2", iris="#6A5A48", hair="#4A3C34", eye=(3.76, 3.24, 7.86, .12, .48, .42, "soft"), brow=(1.46, 5.66, 9.54, .22, .04, .33, "straight"), mouth=(1.18, 2.84, .06), jaw=.26, blunt=.24, nose3=(.22, .18, .04, .02),
                                        marks=(("tone", "#C6A999", .26), ("stubble", 170, "#6A5448", .65, 12)) + lines("nose", "lip", k=.6))),
    "crowd_mother": ("woman_soft", dict(iris="#6E5040", hair="#4E3A34", lash="soft", eye=(3.74, 3.28, 7.72, -.04, .56, .52, "droop"), ball=(.98, 1.06), brow=(1.70, 5.56, 9.82, .24, -.20, .19, "girl"), mouth=(.96, 2.88, .16), blunt=.12, cheek=.10, marks=lines("hint", "pouch1", k=.7))),
    "crowd_granny": ("granny", dict(skin="#F5DAC8", iris="#5C5048", hair="#9E989E", eye=(3.70, 3.04, 7.74, -.22, .36, .38, "hood"), brow=(1.62, 5.40, 9.70, .24, -.30, .18, "old"), mouth=(.96, 2.76, -.03), cheek=.02, jaw=.10, blunt=.18, hollow=-.6, jowl=.12, sag=.22, chin=-.06,
                                    marks=lines("smile", "mouth", "crow", "pouch", "brow", "nose", "upper", k=.8))),
    "crowd_grandpa": ("elder_stout", dict(skin="#EFC8AA", iris="#5A5048", hair="#C2BEC2", eye=(3.76, 2.92, 7.84, -.14, .34, .28, "smile"), brow=(1.50, 5.66, 9.50, .28, -.24, .40, "old"), mouth=(1.24, 2.80, .28), jowl=.40, jaw=.44, marks=lines("deep", "crow", "brow", "nose", "lip", "pouch1", k=.85))),
    "crowd_kid_f": ("kid_girl", dict(skin="#FCE6D6", iris="#5E4A3C", hair="#5A4030", eye=(3.94, 3.36, 7.16, .04, .92, .84, "round"), ball=(1.22, 1.34), brow=(1.90, 5.20, 9.94, .26, -.10, .19, "girl"), mouth=(.74, 2.98, .12), blunt=.36, nose3=(.12, -.16, 0, 0))),
    "crowd_kid_m": ("kid_boy", dict(skin="#EEC6A4", iris="#4E3C32", hair="#2A2422", eye=(3.84, 3.24, 7.28, -.02, .80, .74, "round"), ball=(1.12, 1.24), brow=(1.70, 5.30, 9.70, .18, -.06, .32, "straight"), mouth=(.90, 2.92, .10), jaw=.36, blunt=.38, marks=(("freckles", 26, 8, .65),))),
    "crowd_staff_f": ("woman_soft", dict(skin="#FCE8DA", iris="#8A6A3E", hair="#7E5A3C", lash="girl", eye=(3.80, 3.42, 7.62, .46, .70, .56, "smile"), ball=(1.06, 1.16), brow=(1.60, 5.64, 9.92, .32, .12, .19, "arch"), mouth=(1.04, 2.92, .24), blush=.20, chin=.04)),
    "crowd_staff_m": ("man_soft", dict(skin="#F9E4D6", iris="#54484A", hair="#33282A", lash="man", eye=(3.62, 3.10, 7.78, .06, .56, .50, "soft"), brow=(1.70, 5.10, 9.72, .16, .02, .36, "straight"), mouth=(1.04, 2.90, .03), cheek=.20, jaw=.30, blunt=.34, square=.34, ear=(1.12, 0), chin=-.06, nose=1.16, nose3=(.10, .12, .04, .06), marks=lines("nose", k=.5))),
}

FACES = {k: mold(k, base, **q) for k, (base, q) in _CAST.items()}
WEAR = {k: FACES[k] for k in _CAST}
_OLD = {"grandpa", "granny", "elder_stout"}


def _tone(k):
    st, base = FACES[k], _CAST[k][0]
    n = np.clip((.93 - _rgb(st.skin).mean()) / .40, 0, 1)
    rosy = .55 if base in _OLD else .75 if base.startswith("man") else 1.15 if base.startswith("kid") else .9
    return HD.Tone(skin=st.skin, shade=st.skin_shade, rosy=float(rosy), line=_mul(st.skin, (.80, .55, .50) if base not in _OLD else (.74, .52, .47)),
                   nail=_hex(_rgb("#FFD2CF") * (1 - .10 * n)), cast=float(.32 - .08 * n))


TONES = {k: _tone(k) for k in FACES}


def marks(who, expr=None):
    """脸上的记号（没有的人是空表）。FACES 的脸已经自带，组装时别再加；expr 给表情名就是那个表情里的样子。"""
    st = FACES[who] if isinstance(who, str) else who
    f, b = FC.expression(st, *([expr] if isinstance(expr, str) else expr)) if expr else (None, (0, 0, 0))
    return [p for p in FC.build(st=st, face=f, brow=b, ears=False) if p.name in ("face_marks", "face_fang")]


def bearded(who):
    """带上 beard.py 里这个人的胡子，没有就是原来的脸。组装 guard、record_owner、photographer、river_grandpa 用它。"""
    import beard
    return replace(FACES[who], beard=beard.WEAR.get(who))


def build(b=None, st=None):
    return FC.build(b, st or FACES["crowd_girl_a"])


def mats(texdir, st=None, size=2048):
    return FC.mats(texdir, st or FACES["crowd_girl_a"], size)
