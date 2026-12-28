"""影子 DeepSeek：从校服版的部件变过来。褪色、去尾巴、合上后摆开衩，眼睛换成两块发光的方屏幕，表情只剩三成口型。

    look = shadow_deepseek.turn(deepseek.make())      # person.Look，name 已改成 deepseek_shadow

颜色取自立绘 deepseek_shadow.png；屏幕四角是把立绘上的角点按 portraits 里反推的取景落到脸面上量出来的。
"""
import functools
import json
import os
from dataclasses import dataclass, replace

import numpy as np
from PIL import Image
from scipy.interpolate import LinearNDInterpolator
from scipy.ndimage import gaussian_filter
from scipy.spatial import cKDTree

import closet
import eyes as EY
import face as FC
import head as H
import parts as PT
import person
import whale
import who_deepseek as WD

NAME = "deepseek_shadow"
# 和本人的 json 同一套名字，程序按名字取
FACES = ("neutral smile grin pout scared sleepy concerned hurt down think surprised angry shy laugh happy gentle smug excited "
         "cry plead dizzy sigh relief asleep focus stiff distant glasses").split()

# ---- 褪色 --------------------------------------------------------------------------------------------
# 颜色曲线：(原来的亮度, 换成的颜色)，中间连着插，手绘的明暗和布纹就还在
CLOTH = ((.12, "#474C66"), (.22, "#5A5F78"), (.36, "#9BA6C3"), (.45, "#A4B1CE"), (.52, "#AEBCD6"), (.64, "#CBD6EC"), (.74, "#E5ECFA"), (.84, "#EFF4FD"), (.97, "#FCFCFF"))
WHITE = ((.50, "#A3ABC6"), (.72, "#C6CFE4"), (.86, "#E2E6F3"), (.95, "#F5F6FB"), (1, "#FDFDFF"))
SKIN = ((.35, "#8F8BA5"), (.62, "#BDB8CC"), (.82, "#E3E1EC"), (.93, "#F5F4F9"), (1, "#FFFFFF"))
ROOT = ((.08, "#666D8C"), (.22, "#848CAA"), (.32, "#9EA6C2"), (.45, "#B9C1DA"), (.60, "#D6DCEE"), (.80, "#F0F2FB"))
TIP = ((.15, "#7F93BC"), (.35, "#A9BDDF"), (.50, "#C2D5F0"), (.62, "#D5E8FB"), (.80, "#EDF8FE"))
EAR = ((.08, "#5B617F"), (.20, "#757C99"), (.35, "#959CB9"), (.60, "#C5CCE0"), (1, "#FDFDFF"))
KNOT = ((.35, "#7F93B6"), (.58, "#B4CDE9"), (.70, "#D0E5FA"), (.95, "#F4FAFF"))
# 材质 -> 曲线、base、shade、描边
DYE = {
    "hair_deepseek": (None, "#FFFFFF", "#D0D6E4", "#565E80"),
    "charms_deepseek": (None, "#FFFFFF", "#C3C8DE", "#484E6B"),
    "whale_hoodie": (CLOTH, "#FFFFFF", "#CDD3E3", "#575F7E"),
    "whale_hood": (CLOTH, "#FFFFFF", "#CDD3E3", "#575F7E"),
    "skirt": (((.08, "#373B4E"), (.16, "#4C5168"), (.25, "#676C89"), (.33, "#7B81A0"), (.60, "#B4CBE8"), (.75, "#D6E8FA")), "#FFFFFF", "#BDC0D6", "#33374B"),
    "blouse": (WHITE, "#FFFFFF", "#D3D8EA", "#656C8A"),
    "blouse_bow": (((.38, "#7E8DB0"), (.50, "#9DAECD"), (.60, "#B2C2DD"), (.70, "#C6D5EB"), (.90, "#EAF1FB")), "#FFFFFF", "#CAD4EA", "#5C698D"),
    "leg_skin": (SKIN, "#F1F1F8", "#D5CFDE", "#77708A"),
    "skin": (SKIN, "#F1F1F8", "#D5CFDE", "#77708A"),
    "leg_sock": (((.12, "#4F5469"), (.22, "#666B82"), (.30, "#7A8099"), (.45, "#9AA1B8")), "#FFFFFF", "#C4C8DA", "#3A3E52"),
    "shoe_loafer": (((.06, "#363A4C"), (.17, "#4C5167"), (.27, "#666C84"), (.42, "#8D94AD"), (.70, "#C3C9DC"), (1, "#F6F8FE")), "#FFFFFF", "#C8CCDC", "#33374A"),
    "face_skin": (SKIN, "#F1F1F8", "#D5CFDE", "#5F566E"),
    "face_mouth": (((.2, "#4E4B60"), (.35, "#66627A"), (.55, "#8D889E")), "#FFFFFF", "#FFFFFF", "#6F6780"),
}
rgb = EY.rgb
step = H._step


def dye(a, stops):
    """a 是 (…, 3) 0–1；按亮度换成曲线上的颜色。"""
    l = a @ np.array([.299, .587, .114])
    c = np.array([rgb(k) for _, k in stops])
    return np.stack([np.interp(l, [q for q, _ in stops], c[:, i]) for i in range(3)], -1)


def _dyed(key, a):
    if key == "hair_deepseek":                                                    # 发梢原来是亮青色：越青越走冰蓝那条
        t = gaussian_filter(step(.50, .80, a[..., 1] / np.maximum(a[..., 2], .05)), 6)[..., None]
        n = len(a) / 2048
        t[int(1120 * n):int(1830 * n), int(1490 * n):int(2345 * n)] *= .5           # 刘海只在尖上带一点蓝
        return dye(a, ROOT) * (1 - t) + dye(a, TIP) * t
    if key == "charms_deepseek":                                                  # 一张图四格：鳍耳的深色、白边、蝴蝶结、丝带
        n, out = len(a) // 2, a.copy()
        for i, j, k in ((0, 0, EAR), (0, 1, WHITE), (1, 0, KNOT), (1, 1, WHITE)):
            s = np.s_[i * n:(i + 1) * n, j * n:(j + 1) * n]
            out[s] = dye(a[s], k)
        return out
    out = dye(a, DYE[key][0])
    if key == "whale_hood":                                                       # 鲸鱼眼睛：立绘里是一整块深灰，只有一点高光
        s = np.s_[905:1035, 1771:2020]
        out[s] = dye(a[s], ((.20, "#4E536C"), (.42, "#646A84"), (.60, "#8A91AC"), (.95, "#FDFDFF")))
    return out


def fade(key, m, folder):
    """一种材质整个褪色：贴图、底色、暗面。"""
    _, base, shade, _ = DYE[key]
    im = Image.open(m.image)
    a = np.asarray(im.convert("RGBA"), np.float32) / 255
    c = np.concatenate([_dyed(key, a[..., :3]), a[..., 3:]], -1)
    out = f"{folder}/{key}.png"
    Image.fromarray((np.clip(c, 0, 1) * 255 + .5).astype("uint8"), "RGBA").convert(im.mode).save(out)
    return replace(m, image=out, base=base, shade=shade, under=m.under and "#ABB1C8")


# ---- 脸 ----------------------------------------------------------------------------------------------
@dataclass(frozen=True)
class Paint(WD.Paint):
    """也拿它当记号：脸的样式带着它，下面的 _build、_mats 才动手。"""
    brow: tuple = ("#6B7290", "#7D85A3", "#8E96B4", "#A9B0CA")
    brow_grow: float = .95
    lip: tuple = ("#5E576C", "#A29BB0")
    gap: float = 1.4


SCREEN = np.array([(2.44, 9.06), (6.26, 9.16), (5.68, 6.20), (2.44, 6.14)])         # 左手那只：上内、上外、下外、下内 (x, z) 厘米
ROUND = .30                                                                          # 圆角半径
KEEP = ("face_skin", "face_mouth", "face_teeth", "face_tongue", "face_brow", "face_lipline")
_still, _dim = ({}, {}, (0, 0, 0)), .3


def _vowel(k):
    """口型只张三成。"""
    m = WD.FACE.face.mouth
    return {}, {q: getattr(m, q) + (v - getattr(m, q)) * _dim for q, v in FC.EXPR[k][1].items()}, (0, 0, 0)


# 底下的脸是闭着眼的，眼角也往里收到屏幕后面：盖着的是平的眼皮，不是眼眶那个洞，斜着看也没有东西露出来
FACE = replace(WD.FACE, face=replace(WD.FACE.face, eye=replace(WD.EYE, close=1.0, inner=(2.85, 7.42), outer=(5.45, 7.62))), paint=Paint(), expr={k: _vowel(k) if k in "AIUEO" else _still for k in FC.EXPR},
               skin=DYE["face_skin"][1], skin_shade=DYE["face_skin"][2], ink=DYE["face_skin"][3], blush=0, hatch=0, lid=0, lip="#D9D5E3",
               brow=((1.75, 11.72), (2.60, 11.90), (3.50, 11.92), (4.70, 11.72), (5.70, 11.50), (6.60, 11.26)))


def _outline(edge=5, corner=5):
    """圆角方框一圈，(u, v) ∈ [-1, 1]，逆时针；边角的点数固定。"""
    w, h = np.linalg.norm(SCREEN[1] - SCREEN[0]) / 2, np.linalg.norm(SCREEN[2] - SCREEN[1]) / 2
    a, b, out = ROUND / w, ROUND / h, []
    for i, (sx, sy) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1))):
        t = np.radians(90 * i + np.linspace(0, 90, corner + 1))
        out.append(np.stack([sx * (1 - a) + a * np.cos(t), sy * (1 - b) + b * np.sin(t)], -1))
    P = []
    for i in range(4):
        q = np.linspace(0, 1, edge + 1)[1:-1, None]
        P += [out[i], out[i][-1] + (out[(i + 1) % 4][0] - out[i][-1]) * q]
    return np.concatenate(P)


def _quad(q):
    """(u, v) -> 脸上的 (x, z)。"""
    u, v = (q[:, :1] + 1) / 2, (q[:, 1:] + 1) / 2
    a, b, c, d = SCREEN
    return (a * (1 - u) + b * u) * v + (d * (1 - u) + c * u) * (1 - v)


@functools.lru_cache(None)
def _skin():
    """闭着眼的脸朝前的那一面：(x, z) -> 多靠前（厘米）。"""
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    raw, _ = FC.compose(FACE)
    p, f, _ = raw["skin"]
    t = BVHTree.FromPolygons(p.tolist(), [list(q) for q in f])

    def d(xz):
        """正好打在上下眼皮的缝上就挪一点再打；眼尾以外脸急着往后转，顺着那里的斜度走。"""
        out = []
        for x, z in np.atleast_2d(xz):
            hits = (t.ray_cast(Vector((min(x, 6.55), 30, z + o)), Vector((0, -1, 0)))[0] for o in (0, .03, -.03, .08, -.08))
            out.append(next(h.y for h in hits if h is not None) - 4 * max(x - 6.55, 0))
        return np.array(out)
    return d


@functools.lru_cache(None)
def _tiles():
    """屏幕和睫毛线：[(名字, 点, 面, uv, 材质)]，左手那只，头坐标厘米。屏幕是一片微微鼓的薄片，边上一圈折回去埋进脸里。"""
    skin, ring = _skin(), _outline()
    n = len(ring)
    A = lambda q: np.stack([(q[:, 0] / 2 - 2.15) ** i * (q[:, 1] - 7.6) ** j for j, m in enumerate((8, 5, 2)) for i in range(m)], -1)      # 顺着脸，但抹掉眼皮上的小起伏
    g = np.stack(np.meshgrid(np.linspace(-1, 1, 25), np.linspace(-1, 1, 19)), -1).reshape(-1, 2)
    near = _quad(g)
    y = skin(near)
    c = np.linalg.lstsq(A(near), y, rcond=None)[0]
    up = (y - A(near) @ c).max() + .08
    front = lambda q, lift: A(q) @ c + up + lift
    P, uv = [], []
    for k in (1.0, .97, .72, .40):
        q = _quad(ring * k)
        P.append(np.stack([q[:, 0], front(q, .13 * (1 - k ** 2) - (.05 if k == 1 else 0)), q[:, 1]], -1)), uv.append(ring * k)
    q = _quad(np.zeros((1, 2)))
    P.append(np.stack([q[:, 0], front(q, .13), q[:, 1]], -1)), uv.append(np.zeros((1, 2)))
    q = _quad(ring)
    P.append(np.stack([q[:, 0], skin(q) - .10, q[:, 1]], -1)), uv.append(ring)
    F = [[r * n + i, r * n + (i + 1) % n, (r + 1) * n + (i + 1) % n, (r + 1) * n + i] for r in range(3) for i in range(n)]
    F += [[3 * n + i, 3 * n + (i + 1) % n, 4 * n] for i in range(n)]
    F += [[4 * n + 1 + i, 4 * n + 1 + (i + 1) % n, (i + 1) % n, i] for i in range(n)]
    out = [("face_screen", np.concatenate(P), F, .5 + np.concatenate(uv) * .46, "face_screen")]
    a, b = SCREEN[0], SCREEN[1]                                                    # 睫毛线：顺着屏幕上沿，过了外角再往下弯一点
    path = np.concatenate([[a + (-.22, -.16)], a + (b - a) * np.linspace(.03, .97, 13)[:, None], [b + (.12, -.03), b + (.24, -.10), b + (.33, -.18), b + (.42, -.30)]])
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))]) / np.linalg.norm(np.diff(path, axis=0), axis=1).sum()
    T = np.gradient(path, axis=0)
    N = np.stack([-T[:, 1], T[:, 0]], -1) / np.linalg.norm(T, axis=1)[:, None]
    hs, m = (-.06, .25, .55, .85), len(path)
    rows = [path + N * h for h in hs]
    L = np.concatenate([np.stack([q[:, 0], skin(q) + .08, q[:, 1]], -1) for q in rows])
    F = [[i * m + j, (i + 1) * m + j, (i + 1) * m + j + 1, i * m + j + 1] for i in range(3) for j in range(m - 1)]
    out.append(("face_veil", L, F, np.concatenate([EY.uv("lash", s, np.full(m, (h + .06) / .91 * 1.2 - .06)) for h in hs]), "face_line"))
    return out


_was = FC.build, FC.mats, person.export


def _build(b=None, st=None, face=None, brow=(0, 0, 0), ears=True):
    out = _was[0](b, st, face, brow, ears)
    if st is None or not isinstance(st.paint, Paint):
        return out
    out = [p for p in out if p.name in KEEP or p.name.startswith("ear")]
    p = next(q for q in out if q.name == "face_skin")                              # 屏幕盖着的皮不描边，不然墨壳会从薄片里扎出来
    p.thin = p.thin * np.where(p.v[:, 1] < -.02, step(.05, .45, _away(p.v[:, 0] * 100, (p.v[:, 2] - FC.CHIN) * 100)), 1)
    for name, P, F, uv, mat in _tiles():
        f0 = P[F[0]]
        flip = np.cross(f0[1] - f0[0], f0[2] - f0[0])[1] > 0                       # 头坐标 (x, d, z) 换到世界时 y 反了，绕向跟着反
        V = np.concatenate([P, P * [-1, 1, 1]])
        G = [q[::-1] if flip else list(q) for q in F]
        G += [[i + len(P) for i in q[::-1]] for q in G]
        out.append(PT.Part(name, H.world(V, FC.CHIN), G, mat, np.concatenate([uv, uv]), 0, st.ink, bones={"Head": np.ones(len(V))}))
    return out


def _away(x, z):
    """离屏幕边多远（厘米），里面是 0。"""
    p, q, d, on = np.stack([np.abs(x), z], -1), SCREEN, np.full(x.shape, 99.), np.ones(x.shape, bool)
    for a, b in zip(q, np.roll(q, -1, 0)):
        e = b - a
        w = p - a
        d = np.minimum(d, np.linalg.norm(w - e * np.clip((w @ e) / (e @ e), 0, 1)[..., None], axis=-1))
        on &= e[0] * w[..., 1] - e[1] * w[..., 0] < 0
    return np.where(on, 0, d)


def _halo(path, st):
    """屏幕的光落在周围的皮肤上：贴图上每个像素换算回脸上的位置，离屏幕越近越蓝。"""
    a = np.asarray(Image.open(path).convert("RGB"), np.float32) / 255
    h, w = a.shape[:2]
    p = next(q for q in FC.build(st=st, ears=False) if q.name == "face_skin")
    v, uv, k = p.v, p.uv, p.v[:, 1] < .03
    x, y = np.meshgrid((np.arange(w // 4) + .5) / (w // 4), 1 - (np.arange(h // 4) + .5) / (h // 4))
    q = LinearNDInterpolator(uv[k], np.stack([v[k, 0], v[k, 2] - FC.CHIN, v[k, 1]], -1) * 100, fill_value=99)(x, y)
    d = np.hypot(_away(q[..., 0], q[..., 1]), np.maximum(q[..., 2] + 4.0, 0))        # 脸侧往后转，离得远不远还要算上深度
    t = np.asarray(Image.fromarray((.66 * np.exp(-(d / .42) ** 1.2)).astype(np.float32)).resize((w, h), Image.BICUBIC))[..., None]
    m = np.asarray(Image.fromarray((np.exp(-((np.abs(q[..., 0]) - 2.35) / 1.1) ** 4 - ((q[..., 1] - 9.95) / .85) ** 4)).astype(np.float32)).resize((w, h), Image.BICUBIC))[..., None]
    a = a + (1 - a) * np.clip(m, 0, 1)                                             # 眉头底下那抹红褪了色就成了一块脏灰，抹掉
    a = a * (1 - t) + a * rgb("#BCD0FF") * t
    Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype("uint8")).save(path)


def _screen(path, n=512):
    """屏幕：白里带一点冷蓝，靠边一圈淡蓝。"""
    y, x = np.mgrid[0:n, 0:n]
    x, y = ((x + .5) / n - .5) / .46, (.5 - (y + .5) / n) / .46
    w, h = np.linalg.norm(SCREEN[1] - SCREEN[0]) / 2, np.linalg.norm(SCREEN[2] - SCREEN[1]) / 2
    a, b = np.abs(x) * w - (w - ROUND), np.abs(y) * h - (h - ROUND)
    d = ROUND - np.hypot(np.maximum(a, 0), np.maximum(b, 0)) - np.minimum(np.maximum(a, b), 0)       # 离边多远
    c = np.stack([np.interp(d, (.02, .08, .18, .50), [rgb(k)[i] for k in ("#8CB0FA", "#BFD5FF", "#F0F6FF", "#FCFDFF")]) for i in range(3)], -1)
    Image.fromarray((np.clip(c, 0, 1) * 255 + .5).astype("uint8")).save(path)
    return path


def _veil(path):
    """睫毛线画在图集里睫毛那几行：贴着屏幕上沿一道淡蓝灰，外眼角宽一点，上面再隔开一条细的眼皮线。眉毛也淡一点。"""
    A = np.asarray(Image.open(path)).astype(np.float32) / 255
    (r0, r1), _ = EY.ROWS["lash"]
    u, h = np.meshgrid((np.arange(EY.SIZE) + .5) / EY.SIZE, (r1 - np.arange(r0, r1) - .5) / (r1 - r0) * .94)
    b = np.interp(u, (0, .10, .45, .75, .88, 1), (.05, .15, .24, .34, .30, .10))
    band = step(b + .07, b - .05, h) * step(0, .05, u) * step(.99, .86, u)
    at = np.interp(u, (.05, .25, .55, .80, .95), (.24, .50, .62, .58, .42))
    line = step(.030, .012, np.abs(h - at)) * step(.08, .25, u) * step(.95, .80, u)
    c = rgb("#83A0E8") + (rgb("#8790B4") - rgb("#83A0E8")) * step(.05, .24, h)[..., None]
    A[r0:r1] = np.dstack([c, np.maximum(band * .85, line * .60)])
    (r0, r1), _ = EY.ROWS["brow"]
    A[r0:r1, :, 3] *= .78
    Image.fromarray((np.clip(A, 0, 1) * 255 + .5).astype("uint8"), "RGBA").save(path)


def _mats(texdir, st=None, size=2048):
    M = _was[1](texdir, st, size)
    if st is None or not isinstance(st.paint, Paint):
        return M
    for k in ("face_skin", "face_mouth"):
        M[k] = fade(k, M[k], texdir)
    _halo(M["face_skin"].image, st), _veil(M["face_lash"].image)
    flat = lambda c, **k: PT.Mat(c, kind="flat", **k)
    M.update(face_teeth=flat("#E9E9F1"), face_tongue=flat("#9C97AE"), face_screen=flat("#FFFFFF", image=_screen(texdir + "/face_screen.png")))
    return {k: m for k, m in M.items() if k not in ("face_sclera", "face_iris", "face_shine")}


# ---- 后摆开衩 --------------------------------------------------------------------------------------------
def closed(p):
    """尾巴没了，卫衣后摆给它留的口子补上：照不开衩的版型取出那几块罗纹，边上对齐到现在的口子，贴图用口子旁边那几条罗纹的（以口子边为轴翻过来，接得上）。"""
    C, K = whale.H, whale.VENT
    (g, net, _, T, w), (_, _, _, T2, _) = [C.design(whale.Style(vent=v).cut(), 1) for v in (False, True)]
    q = g.ids
    fold, wide = {}, {}                                                             # 点 -> 翻到口子外面的那个点；口子现在比原来宽几倍
    for row, k in [(r, K) for r in (g.body[0], *q["H"], q["L1"], q["L2"])] + [(q["I"][0], 1)]:
        for c in range(k + 1):
            fold[int(row[c])], wide[int(row[c])] = int(row[2 * k - c]), T2[row[k], 0] / T[row[k], 0]
    faces = [f for f, i in zip(net.F, net.isl) if i in ("hem", "in_hem") and set(f) <= set(fold)]
    was = whale.hoodie(whale.Style())
    mid = cKDTree(np.array([was.v[f].mean(0) for f in was.f]))
    V, F, U, N, thin, W = [], [], [], [], [], {k: [] for k in p.bones}
    for f in faces:
        to = T2[[fold[i] for i in f]] * .01
        near = np.array(was.f[mid.query(to.mean(0))[1]])
        near = near[np.linalg.norm(was.v[near][None] - to[:, None], axis=-1).argmin(1)]
        v = T[f] * [[wide[i], 1, 1] for i in f] * .01
        n = np.cross(v[1] - v[0], v[2] - v[0])
        n = np.tile(n / np.linalg.norm(n), (len(f), 1))
        for side in (1, -1):
            o = sum(map(len, V))
            V.append(v * [side, 1, 1]), N.append(n * [side, 1, 1]), U.append(was.uv[near]), thin.append(was.thin[near])
            F.append([len(p.v) + o + i for i in range(len(f))][::side])
            for k in W:
                b = k if side > 0 else C.other(k)
                W[k].append(w[f, C.BONES.index(b)] if b in C.BONES else np.zeros(len(f)))
    V, N = np.concatenate(V), np.concatenate(N)
    n = p.normals[cKDTree(p.v).query(V, 6)[1]]                                      # 明暗的法线接着旁边的布走
    n = (n * ((n * N[:, None]).sum(-1, keepdims=True) > .3)).sum(1)
    n[np.abs(V[:, 0]) < 1e-5, 0] = 0
    add = lambda a, b: np.concatenate([a, b if isinstance(b, np.ndarray) else np.concatenate(b)])
    return replace(p, v=add(p.v, V), f=list(p.f) + F, uv=add(p.uv, U), bones={k: add(a, W[k]) for k, a in p.bones.items()}, thin=add(p.thin, thin),
                   normals=add(p.normals, n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)))


# ---- 装起来 ---------------------------------------------------------------------------------------------
def _export(res, folder, with_lods=True):
    """公共的导出写完以后再改 json：表情全部不动，屏幕多一个发光的字段。"""
    data = _was[2](res, folder, with_lods)
    if res["look"].name != NAME:
        return data
    data["faces"] = [dict(name=k, keys=[], weights=[]) for k in FACES]
    for m in data["materials"]:
        if m["name"] == "face_screen":
            m["glow"] = 1
        if m["name"] == "flat":
            m.update(shade="#C0C6DC", ink="#66708F")
    with open(f"{folder}/{NAME}.json", "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
    return data


FC.build, FC.mats, person.export = _build, _mats, _export


def turn(look):
    """本人 -> 影子。"""
    folder = f"{closet.CACHE}/shadow"
    os.makedirs(folder, exist_ok=True)
    mats = {k: fade(k, m, folder) for k, m in look.mats.items() if k in DYE}
    parts = [replace(p, ink_color=DYE[p.mat][3]) for p in look.parts if p.name != "whale_tail"]
    parts = [closed(p) if p.name == "whale_hoodie" else p for p in parts]
    return replace(look, name=NAME, parts=parts, mats=mats, style=FACE)
