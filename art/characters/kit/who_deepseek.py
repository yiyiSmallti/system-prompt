"""DeepSeek 的脸和肤色：又圆又大的亮蓝眼睛，脸比母版短一点圆一点，眉毛平平地挑着，看着有点呆。还有校服里高腰的白衬衫和到膝盖下面的短袜。

    stage.show(..., who="deepseek", style=who_deepseek.FACE)      person.Look(..., style=who_deepseek.FACE)
    closet.outfit(hands=dict(mats=dict(tone=who_deepseek.TONE)), who_deepseek={})      # 后一个出衬衫、腿和袜子，代替 shirt、legs
"""
from dataclasses import dataclass, replace

import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import gaussian_filter
from scipy.spatial import cKDTree

import blouse
import eyes as EY
import face as FC
import hands as HD
import head as H
import legs
import shirt


def _rings():
    """脸颊往外鼓一点，下颌不削尖；下巴尖收短靠 Face.chin。r>=5 的圈号头发要用，只改粗细不挪位置。"""
    t = H.RINGS.copy()
    r = np.arange(len(t)) - 3
    low = np.clip((8 - r) / 5, 0, 1) * (r >= -1)
    t[:, 3] *= 1 + .045 * low                                      # 宽
    t[:, 7] += .06 * low                                           # 正面更方圆，下颌不削尖
    return t


EYE = H.Eye(inner=(2.12, 7.42), outer=(6.12, 7.92),
            upper=((.045, 7.92), (.12, 8.25), (.195, 8.49), (.32, 8.69), (.445, 8.78), (.62, 8.79), (.72, 8.72), (.82, 8.58), (.92, 8.31)),
            lower=((.07, 7.02), (.1325, 6.82), (.2075, 6.64), (.295, 6.51), (.4575, 6.43), (.62, 6.45), (.77, 6.64), (.8825, 6.97), (.9575, 7.42)),
            closed=((0, 7.22), (.22, 6.92), (.52, 6.79), (.80, 6.95), (1, 7.40)))


@dataclass(frozen=True)
class Paint(EY.Paint):
    """手绘眉眼的画法。虹膜不用 sheets/eyes 里琥珀色那张：她的虹膜上半是一整块宝蓝，下半亮成一汪浅水，瞳孔中间透灰，见 _iris。"""
    lash: tuple = ((0, "#C0674F"), (.09, "#8A4038"), (.20, "#532A32"), (.40, "#2C1B2A"), (.72, "#21121D"), (.88, "#43212B"), (1, "#9A4A3E"))
    glint: str = "#6E5568"
    lash_grow: float = 1.50
    spike: float = .56
    brow: tuple = ("#252658", "#2D3077", "#363C88", "#5560A8")
    brow_grow: float = 1.62
    lower: tuple = ("#C4695E", "#D27F74", "#E3A096", "#F0BFB5")
    lower_grow: float = .85
    lower_at: tuple = (.24, .04)
    lip: tuple = ("#8A1712", "#A83A32")
    gap: float = .52                               # 唇线从嘴角往中间画到几成就断开：原画只有左右两小撇


EYES = Paint()
_paint = EY.iris, EY.shine, EY.atlas, EY.lower, FC._lips, FC.build      # 公共模块把虹膜的琥珀色、高光的位置写死了，只在画她的脸时换掉
_mine = [False]


def _iris(st, path, n=1024):
    """虹膜。坐标以虹膜半径为 1，y 朝上；形状都是照立绘左眼（front 图层 729,689，半径 37.7 像素）量的。"""
    if not isinstance(st.paint, Paint):
        _mine[0] = False
        return _paint[0](st, path, n)
    _mine[0] = True
    m = n * 2
    y, x = np.mgrid[0:m, 0:m].astype(np.float32)
    x, y = (x + .5) / m * 2 - 1, 1 - (y + .5) / m * 2
    r, S = np.hypot(x, y), H._step
    c = np.zeros((m, m, 3), np.float32)

    def lay(k, a):
        c[...] = c + (EY.rgb(k).astype(np.float32) - c) * np.clip(a, 0, 1).astype(np.float32)[..., None]
    oval = lambda cx, cy, w, h, soft=.06: S(1 + soft, 1 - soft, np.hypot((x - cx) / w, (y - cy) / h))
    t = y + .22 * x * x - .14 * x                                                 # 宝蓝压下来的边：中间高、两边低
    tones = ((-1, "#EDEBEA"), (-.74, "#DCE6EF"), (-.55, "#B7DAF2"), (-.34, "#93CDF5"), (-.14, "#62AFEC"), (.04, "#3B88E0"), (.13, "#3566CC"), (.19, "#2A40AE"), (.50, "#2D46B6"), (1, "#26368F"))
    for i in range(3):
        c[..., i] = np.interp(t, [q for q, _ in tones], [EY.rgb(q)[i] for _, q in tones])

    def patch(pts, k, a):                                                         # 笔触：几块有棱角的深浅，像玻璃珠里的折光
        im = Image.new("L", (m, m))
        ImageDraw.Draw(im).polygon([((px + 1) / 2 * m, (1 - py) / 2 * m) for px, py in pts], fill=255)
        lay(k, a * gaussian_filter(np.asarray(im, np.float32) / 255, m * .003))
    lay("#EFF1F3", .85 * oval(.02, -.98, .56, .42, .2))
    patch(((-.86, .10), (-.58, .16), (-.68, -.02), (-.88, -.20)), "#2A3392", .75)
    patch(((.62, .22), (.96, .32), (.96, .02), (.74, .13)), "#202E8C", .85)
    patch(((-.78, -.22), (-.60, -.02), (-.44, -.08), (-.50, -.30), (-.68, -.40)), "#3C90E8", .85)
    patch(((-.56, -.34), (-.36, -.20), (-.25, -.34), (-.42, -.52), (-.60, -.50)), "#86CBF8", .80)
    patch(((.33, -.02), (.76, .07), (.86, -.10), (.74, -.28), (.50, -.13)), "#3A8CE6", .85)
    patch(((.56, -.36), (.74, -.26), (.82, -.44), (.66, -.54)), "#92C8F4", .80)
    patch(((-.24, -.40), (.05, -.30), (.34, -.42), (.20, -.52), (-.16, -.54)), "#A9DCF9", .60)
    patch(((.24, .72), (.42, .62), (.62, .24), (.54, .22), (.33, .54)), "#4562D2", .60)
    patch(((.74, .43), (.92, .40), (.90, .24), (.72, .28)), "#4468DA", .65)
    patch(((-.60, .56), (-.34, .66), (-.76, .18), (-.84, .24)), "#3A50C4", .55)
    lay("#A6DCFA", .60 * S(1.75, 1.05, np.hypot(x / .215, (y + .01) / .305)) * S(.25, -.15, y))
    lay("#1B1B62", oval(0, -.01, .215, .305))
    lay("#7F88C4", oval(0, .06, .100, .150, .10))
    lay("#5B63AA", .8 * oval(0, .05, .045, .10, .3))
    lay("#6C65A8", oval(0, -.195, .125, .085, .12))
    side = S(-.80, -.10, y)                                                       # 外圈：上面、两边是近黑的深边，往下变蓝变细，正底下没有
    lay("#2F56C4", .85 * S(.90, .97, r) * S(-.97, -.62, y))
    lay("#12103A", S(.955 - .075 * side, 1.0 - .055 * side, r) * side)
    lay("#1C2476", .45 * S(.62, .95, r) * S(.0, .55, y))

    def glint(cx, cy, w, h, deg, k, a=1.0):
        q = np.radians(deg)
        u, v = (x - cx) * np.cos(q) + (y - cy) * np.sin(q), -(x - cx) * np.sin(q) + (y - cy) * np.cos(q)
        lay(k, a * S(1.12, .88, np.maximum(np.abs(u) / w, np.abs(v) / h)))
    glint(-.69, -.52, .075, .075, 22, "#FFFFFF"), glint(.78, -.42, .055, .065, -20, "#EEF1FA"), glint(.66, -.68, .035, .075, 28, "#FFFFFF")
    lay("#DCC2F0", .9 * oval(-.79, .17, .042, .036, .2)), lay("#A79BE4", .9 * oval(-.65, .14, .052, .040, .2))
    a = np.dstack([c, S(1.0, .985, r)])
    a = a.reshape(n, 2, n, 2, 4).mean((1, 3))
    Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype("uint8"), "RGBA").save(path)
    return path


def _shine(path, n=256):
    """高光：瞳孔左上一大点，瞳孔顶上叠着两小点。"""
    if not _mine[0]:
        return _paint[1](path, n)
    y, x = np.mgrid[0:n, 0:n]
    x, y = (x + .5) / n * 2 - 1, 1 - (y + .5) / n * 2
    d = lambda cx, cy, r: np.hypot(x - cx, y - cy) / r
    a = np.maximum.reduce([H._step(1.12, .88, d(-.12, .54, .105)), H._step(1.2, .8, d(-.02, .355, .055)), H._step(1.25, .75, d(.035, .455, .036))])
    edge = H._step(1.45, 1.0, d(-.12, .54, .105))                                 # 大的一点外面有一圈亮蓝
    c = EY.rgb("#3F6BE0") + (1 - EY.rgb("#3F6BE0")) * a[..., None]
    Image.fromarray((np.clip(np.dstack([c, np.maximum(a, .55 * edge)]), 0, 1) * 255 + .5).astype("uint8"), "RGBA").save(path)
    return path


def _atlas(st, path):
    _paint[2](st, path)
    if isinstance(st.paint, Paint):
        a = np.asarray(Image.open(path)).copy()
        (r0, r1), _ = EY.ROWS["lip"]
        n = EY.SIZE // 2
        a[r0:r1, :n, 3] = (255 * H._step(st.paint.gap + .16, st.paint.gap - .10, (np.arange(n) + .5) / n)).astype("uint8")
        (r0, r1), _ = EY.ROWS["glow"]                                             # 高光只占这几行的最左头，后面空着的画眼尾那道深红
        s, v = np.meshgrid((np.arange(TAIL[1] - TAIL[0]) + .5) / (TAIL[1] - TAIL[0]), (np.arange(r1 - r0) + .5) / (r1 - r0))
        c = np.stack([np.interp(s + .10 * v, (0, .22, .50, .78, 1), [EY.rgb(q)[i] for q in ("#3A1C26", "#5A262C", "#7C3A3C", "#B06A64", "#D89A92")]) for i in range(3)], -1)
        c = c * (1 - .16 * np.abs(np.sin(v * 9 + s * 5)) ** 6)[..., None]
        al = H._step(.0, .10, v) * H._step(1.0, .74 - .3 * s, v) * H._step(1.0, .80, s)
        a[r0:r1, TAIL[0]:TAIL[1]] = (np.dstack([c, al]) * 255 + .5).astype("uint8")
        Image.fromarray(a, "RGBA").save(path)
    return path


TAIL = (140, 1000)                    # 眼尾那道深红在图集里占哪几列


def _lower(S, f, st, skin_at):
    """下睫毛，再加眼尾那道深红：从睫毛尾巴接下来，贴着外眼角往下收尖，眼睛才不是敞着的。位置和粗细照立绘两只眼量的。"""
    P, F, U = _paint[3](S, f, st, skin_at)
    if not isinstance(st.paint, Paint):
        return P, F, U
    e, k = f.eye, 1 - H._step(.35, .9, f.eye.close)
    x, _, lo, t = H.lid_curves(e, 60)
    q = np.array([1, .985, .965, .94, .91, .88, .85, .82, .79])
    c = np.stack([np.interp(q, t, x), np.interp(q, t, lo)], -1)
    c = np.concatenate([c[:1] + np.array([[.30, .36], [.14, .15]]) * k, c])
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))])
    c, s = np.stack([np.interp(np.linspace(0, s[-1], 15), s, gaussian_filter(c[:, i], .8, mode="nearest")) for i in range(2)], -1), np.linspace(0, 1, 15)
    T = np.gradient(c, axis=0)
    n = np.stack([-T[:, 1], T[:, 0]], -1) / np.linalg.norm(T, axis=1)[:, None]            # 朝眼睛外面
    a, b = -np.interp(s, (0, .3, .6, 1), (.02, .14, .17, .04)) * k, np.interp(s, (0, .25, .5, .8, 1), (.20, .34, .28, .13, .05)) * k
    g = [EY._put(S, f, skin_at)(c + n * (a + (b - a) * w)[:, None], .05) for w in (0, .34, .67, 1)]
    m, o = len(s), len(P)
    G = [[o + i * m + j, o + i * m + j + 1, o + (i + 1) * m + j + 1, o + (i + 1) * m + j] for i in range(3) for j in range(m - 1)]
    (r0, r1), _ = EY.ROWS["glow"]
    uv = np.concatenate([np.stack([(TAIL[0] + 2 + s * (TAIL[1] - TAIL[0] - 4)) / EY.SIZE, np.full(m, 1 - (r0 + 2 + w * (r1 - r0 - 4)) / EY.SIZE)], -1) for w in (0, .34, .67, 1)])
    return np.concatenate([P] + g), list(F) + [q[::-1] for q in G], np.concatenate([U, uv])


def _lips(S, f, st):
    """唇线闭着时加粗：原画嘴角那两小撇有一毫米粗。"""
    P, F, U = _paint[4](S, f, st)
    if isinstance(st.paint, Paint):
        x, up, lo = H.mouth_curves(f.mouth, 12)
        mid = np.interp(P[:, 0], x[::-1], ((up + lo) / 2)[::-1])
        P = P.copy()
        P[:, 2] = mid + (P[:, 2] - mid) * (1 + 1.0 * (1 - min((f.mouth.open_up + f.mouth.open_down) / .12, 1)))
    return P, F, U


_rims = {}


def _build(b=None, st=None, face=None, brow=(0, 0, 0), ears=True):
    """眼眶一圈单独拆成一片不描边的皮 face_rim：她的眼睛又大又圆，描边的壳会从眼皮折进去的地方漏出一截一截的碎线。"""
    out = _paint[5](b, st, face, brow, ears)
    if st is None or not isinstance(st.paint, Paint):
        return out
    key = repr(st.face.eye)
    if key not in _rims:                                                          # 哪些面算眼眶照没有表情的脸定，形态键的点数才对得上
        p = next(q for q in (out if face is None else _paint[5](b, st, None, (0, 0, 0), False)) if q.name == "face_skin")
        x, up, lo, _ = H.lid_curves(st.face.eye, 60)
        d = cKDTree(np.concatenate([np.stack([x, up], -1), np.stack([x, lo], -1)])).query(np.stack([np.abs(p.v[:, 0]), p.v[:, 2] - FC.CHIN], -1) * 100)[0]
        near = (p.v[:, 1] < -.02) & (d < .45)
        _rims[key] = [all(near[list(g)]) for g in p.f]
    n = next(n for n, q in enumerate(out) if q.name == "face_skin")
    p, two = out[n], []
    for name, rim, ink in (("face_skin", False, p.ink), ("face_rim", True, 0)):
        f = [g for g, r in zip(p.f, _rims[key]) if r == rim]
        used = np.unique(np.concatenate(f))
        new = np.zeros(len(p.v), int)
        new[used] = np.arange(len(used))
        two.append(replace(p, name=name, v=p.v[used], f=[[int(new[a]) for a in g] for g in f], uv=p.uv[used], normals=p.normals[used], bones={"Head": np.ones(len(used))}, ink=ink))
    return out[:n] + two + out[n + 1:]


EY.iris, EY.shine, EY.atlas, EY.lower, FC._lips, FC.build      # 公共模块把虹膜的琥珀色、高光的位置写死了，只在画她的脸时换掉
_mine = [False]


def _iris(st, path, n=1024):
    """虹膜。坐标以虹膜半径为 1，y 朝上；形状都是照立绘左眼（front 图层 729,689，半径 37.7 像素）量的。"""
    if not isinstance(st.paint, Paint):
        _mine[0] = False
        return _paint[0](st, path, n)
    _mine[0] = True
    m = n * 2
    y, x = np.mgrid[0:m, 0:m].astype(np.float32)
    x, y = (x + .5) / m * 2 - 1, 1 - (y + .5) / m * 2
    r, S = np.hypot(x, y), H._step
    c = np.zeros((m, m, 3), np.float32)

    def lay(k, a):
        c[...] = c + (EY.rgb(k).astype(np.float32) - c) * np.clip(a, 0, 1).astype(np.float32)[..., None]
    oval = lambda cx, cy, w, h, soft=.06: S(1 + soft, 1 - soft, np.hypot((x - cx) / w, (y - cy) / h))
    t = y + .22 * x * x - .14 * x                                                 # 宝蓝压下来的边：中间高、两边低
    tones = ((-1, "#EDEBEA"), (-.74, "#DCE6EF"), (-.55, "#B7DAF2"), (-.34, "#93CDF5"), (-.14, "#62AFEC"), (.04, "#3B88E0"), (.13, "#3566CC"), (.19, "#2A40AE"), (.50, "#2D46B6"), (1, "#26368F"))
    for i in range(3):
        c[..., i] = np.interp(t, [q for q, _ in tones], [EY.rgb(q)[i] for _, q in tones])

    def patch(pts, k, a):                                                         # 笔触：几块有棱角的深浅，像玻璃珠里的折光
        im = Image.new("L", (m, m))
        ImageDraw.Draw(im).polygon([((px + 1) / 2 * m, (1 - py) / 2 * m) for px, py in pts], fill=255)
        lay(k, a * gaussian_filter(np.asarray(im, np.float32) / 255, m * .003))
    lay("#EFF1F3", .85 * oval(.02, -.98, .56, .42, .2))
    patch(((-.86, .10), (-.58, .16), (-.68, -.02), (-.88, -.20)), "#2A3392", .75)
    patch(((.62, .22), (.96, .32), (.96, .02), (.74, .13)), "#202E8C", .85)
    patch(((-.78, -.22), (-.60, -.02), (-.44, -.08), (-.50, -.30), (-.68, -.40)), "#3C90E8", .85)
    patch(((-.56, -.34), (-.36, -.20), (-.25, -.34), (-.42, -.52), (-.60, -.50)), "#86CBF8", .80)
    patch(((.33, -.02), (.76, .07), (.86, -.10), (.74, -.28), (.50, -.13)), "#3A8CE6", .85)
    patch(((.56, -.36), (.74, -.26), (.82, -.44), (.66, -.54)), "#92C8F4", .80)
    patch(((-.24, -.40), (.05, -.30), (.34, -.42), (.20, -.52), (-.16, -.54)), "#A9DCF9", .60)
    patch(((.24, .72), (.42, .62), (.62, .24), (.54, .22), (.33, .54)), "#4562D2", .60)
    patch(((.74, .43), (.92, .40), (.90, .24), (.72, .28)), "#4468DA", .65)
    patch(((-.60, .56), (-.34, .66), (-.76, .18), (-.84, .24)), "#3A50C4", .55)
    lay("#A6DCFA", .60 * S(1.75, 1.05, np.hypot(x / .215, (y + .01) / .305)) * S(.25, -.15, y))
    lay("#1B1B62", oval(0, -.01, .215, .305))
    lay("#7F88C4", oval(0, .06, .100, .150, .10))
    lay("#5B63AA", .8 * oval(0, .05, .045, .10, .3))
    lay("#6C65A8", oval(0, -.195, .125, .085, .12))
    side = S(-.80, -.10, y)                                                       # 外圈：上面、两边是近黑的深边，往下变蓝变细，正底下没有
    lay("#2F56C4", .85 * S(.90, .97, r) * S(-.97, -.62, y))
    lay("#12103A", S(.955 - .075 * side, 1.0 - .055 * side, r) * side)
    lay("#1C2476", .45 * S(.62, .95, r) * S(.0, .55, y))

    def glint(cx, cy, w, h, deg, k, a=1.0):
        q = np.radians(deg)
        u, v = (x - cx) * np.cos(q) + (y - cy) * np.sin(q), -(x - cx) * np.sin(q) + (y - cy) * np.cos(q)
        lay(k, a * S(1.12, .88, np.maximum(np.abs(u) / w, np.abs(v) / h)))
    glint(-.69, -.52, .075, .075, 22, "#FFFFFF"), glint(.78, -.42, .055, .065, -20, "#EEF1FA"), glint(.66, -.68, .035, .075, 28, "#FFFFFF")
    lay("#DCC2F0", .9 * oval(-.79, .17, .042, .036, .2)), lay("#A79BE4", .9 * oval(-.65, .14, .052, .040, .2))
    a = np.dstack([c, S(1.0, .985, r)])
    a = a.reshape(n, 2, n, 2, 4).mean((1, 3))
    Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype("uint8"), "RGBA").save(path)
    return path


def _shine(path, n=256):
    """高光：瞳孔左上一大点，瞳孔顶上叠着两小点。"""
    if not _mine[0]:
        return _paint[1](path, n)
    y, x = np.mgrid[0:n, 0:n]
    x, y = (x + .5) / n * 2 - 1, 1 - (y + .5) / n * 2
    d = lambda cx, cy, r: np.hypot(x - cx, y - cy) / r
    a = np.maximum.reduce([H._step(1.12, .88, d(-.12, .54, .105)), H._step(1.2, .8, d(-.02, .355, .055)), H._step(1.25, .75, d(.035, .455, .036))])
    edge = H._step(1.45, 1.0, d(-.12, .54, .105))                                 # 大的一点外面有一圈亮蓝
    c = EY.rgb("#3F6BE0") + (1 - EY.rgb("#3F6BE0")) * a[..., None]
    Image.fromarray((np.clip(np.dstack([c, np.maximum(a, .55 * edge)]), 0, 1) * 255 + .5).astype("uint8"), "RGBA").save(path)
    return path


def _atlas(st, path):
    _paint[2](st, path)
    if isinstance(st.paint, Paint):
        a = np.asarray(Image.open(path)).copy()
        (r0, r1), _ = EY.ROWS["lip"]
        n = EY.SIZE // 2
        a[r0:r1, :n, 3] = (255 * H._step(st.paint.gap + .16, st.paint.gap - .10, (np.arange(n) + .5) / n)).astype("uint8")
        (r0, r1), _ = EY.ROWS["glow"]                                             # 高光只占这几行的最左头，后面空着的画眼尾那道深红
        s, v = np.meshgrid((np.arange(TAIL[1] - TAIL[0]) + .5) / (TAIL[1] - TAIL[0]), (np.arange(r1 - r0) + .5) / (r1 - r0))
        c = np.stack([np.interp(s + .10 * v, (0, .22, .50, .78, 1), [EY.rgb(q)[i] for q in ("#3A1C26", "#5A262C", "#7C3A3C", "#B06A64", "#D89A92")]) for i in range(3)], -1)
        c = c * (1 - .16 * np.abs(np.sin(v * 9 + s * 5)) ** 6)[..., None]
        al = H._step(.0, .10, v) * H._step(1.0, .74 - .3 * s, v) * H._step(1.0, .80, s)
        a[r0:r1, TAIL[0]:TAIL[1]] = (np.dstack([c, al]) * 255 + .5).astype("uint8")
        Image.fromarray(a, "RGBA").save(path)
    return path


TAIL = (140, 1000)                    # 眼尾那道深红在图集里占哪几列


def _lower(S, f, st, skin_at):
    """下睫毛，再加眼尾那道深红：从睫毛尾巴接下来，贴着外眼角往下收尖，眼睛才不是敞着的。位置和粗细照立绘两只眼量的。"""
    P, F, U = _paint[3](S, f, st, skin_at)
    if not isinstance(st.paint, Paint):
        return P, F, U
    e, k = f.eye, 1 - H._step(.35, .9, f.eye.close)
    x, _, lo, t = H.lid_curves(e, 60)
    q = np.array([1, .985, .965, .94, .91, .88, .85, .82, .79])
    c = np.stack([np.interp(q, t, x), np.interp(q, t, lo)], -1)
    c = np.concatenate([c[:1] + np.array([[.30, .36], [.14, .15]]) * k, c])
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))])
    c, s = np.stack([np.interp(np.linspace(0, s[-1], 15), s, gaussian_filter(c[:, i], .8, mode="nearest")) for i in range(2)], -1), np.linspace(0, 1, 15)
    T = np.gradient(c, axis=0)
    n = np.stack([-T[:, 1], T[:, 0]], -1) / np.linalg.norm(T, axis=1)[:, None]            # 朝眼睛外面
    a, b = -np.interp(s, (0, .3, .6, 1), (.02, .14, .17, .04)) * k, np.interp(s, (0, .25, .5, .8, 1), (.20, .34, .28, .13, .05)) * k
    g = [EY._put(S, f, skin_at)(c + n * (a + (b - a) * w)[:, None], .05) for w in (0, .34, .67, 1)]
    m, o = len(s), len(P)
    G = [[o + i * m + j, o + i * m + j + 1, o + (i + 1) * m + j + 1, o + (i + 1) * m + j] for i in range(3) for j in range(m - 1)]
    (r0, r1), _ = EY.ROWS["glow"]
    uv = np.concatenate([np.stack([(TAIL[0] + 2 + s * (TAIL[1] - TAIL[0] - 4)) / EY.SIZE, np.full(m, 1 - (r0 + 2 + w * (r1 - r0 - 4)) / EY.SIZE)], -1) for w in (0, .34, .67, 1)])
    return np.concatenate([P] + g), list(F) + [q[::-1] for q in G], np.concatenate([U, uv])


def _lips(S, f, st):
    """唇线闭着时加粗：原画嘴角那两小撇有一毫米粗。"""
    P, F, U = _paint[4](S, f, st)
    if isinstance(st.paint, Paint):
        x, up, lo = H.mouth_curves(f.mouth, 12)
        mid = np.interp(P[:, 0], x[::-1], ((up + lo) / 2)[::-1])
        P = P.copy()
        P[:, 2] = mid + (P[:, 2] - mid) * (1 + 1.0 * (1 - min((f.mouth.open_up + f.mouth.open_down) / .12, 1)))
    return P, F, U


def _build(b=None, st=None, face=None, brow=(0, 0, 0), ears=True):
    """眼眶一圈不描边：她的眼睛又大又圆，描边的壳会从眼皮折进去的地方漏出一截一截的碎线。"""
    out = _paint[5](b, st, face, brow, ears)
    if st is not None and isinstance(st.paint, Paint):
        x, up, lo, _ = H.lid_curves(st.face.eye, 60)
        for p in out:
            if p.name == "face_skin":
                d = cKDTree(np.concatenate([np.stack([x, up], -1), np.stack([x, lo], -1)])).query(np.stack([np.abs(p.v[:, 0]), p.v[:, 2] - FC.CHIN], -1) * 100)[0]
                p.thin = np.where(p.v[:, 1] < -.02, H._step(.15, .60, d), 1.0)
    return out


EY.iris, EY.shine, EY.atlas, EY.lower, FC._lips, FC.build = _iris, _shine, _atlas, _lower, _lips, _build

FACE = FC.Style(
    face=H.Face(rings=_rings(), eye=EYE, mouth=H.Mouth(half=.53, z=3.11, curve=-.10), nose=.86, cheek=1.35, chin=.60), paint=EYES,
    iris_at=(3.93, 7.76), iris_r=(1.28, 1.31), sclera="#FCFAFC", sclera_shade="#C3BBD8",
    lash_w=(.24, .40, .48, .50, .52, .56), wing=(.85, .46), wing_shut=(.60, .34), spikes=(),
    crease=.28, crease_color="#DC8D84", brow=((2.05, 11.50), (3.00, 11.70), (3.90, 11.79), (5.00, 11.64), (5.90, 11.37), (6.60, 11.08)),
    skin="#FEF0E9", skin_shade="#F0C3C1", ink="#6B2A2C", line="#8A1712", blush=.32, blush_at=(4.25, 5.68, 1.45, .90), hatch=.26, lip="#F2A8A2", lid=.30)

TONE = HD.Tone(skin=FACE.skin, shade=FACE.skin_shade)


def _slim():
    """大腿外侧收一点、往前挪一点：设定图裙摆底下露出来的那截比母版细六七毫米，小腿本来就对得上。"""
    t = legs.SHAPE.copy()
    z, cut, fore = np.array([(46, 0, 0), (50.4, .20, 0), (52.5, .30, 0), (55, .48, .1), (59.3, .60, .2), (63.8, .82, .4), (66, .80, .6), (68.2, .40, .8), (72, 0, .8), (80, 0, .3), (84, 0, 0)]).T
    d = np.interp(t[:, 0], z, cut) / 2
    t[:, 1] -= d                                                    # 里侧不动，只收外侧
    t[:, 3] -= d
    t[:, 2] -= np.interp(t[:, 0], z, fore)
    return t


LIFT = 6.0                            # 裙腰比母版高几厘米，衬衫的腰线和 looks 里的裙子都按它抬
SHIRT = blouse.Style(lift=LIFT, with_pocket=False, with_badge=False, bow="#A3CBFF", bow_deep="#7FAEF6", bow_shade="#C6CFF6", bow_ink="#2C4488")
SOCKS = legs.Style(top=.800, sock=.427, band=.017, hem_shadow=.728, shape=_slim(), skin=FACE.skin, skin_shade=FACE.skin_shade,
                   main="#55474F", dark="#40343F", deep="#30273A", sheer="#7A625F", glint="#8E7674")
FOLDS = tuple(replace(f, pts=tuple((x, float(blouse.raised(z, LIFT))) for x, z in f.pts)) if f.at in "fb" else f for f in shirt.FOLDS)


def _rows(st):
    """legs.py 的皮肤只为过膝袜分段，膝盖那里是一整截直筒；膝盖露出来就要照袜子的圈高补上，弯腿才圆。"""
    s = st.sock
    return [st.top, .776, .757, .741, .728] + [z for z in legs.ROWS if s + .03 < z < .72] + [s + .0215, s + .0145, s + .0085, s + .0035, s - .0035]


def _adapt():
    """这两样在公共模块里是写死的：露膝盖的皮肤分段；衬衫折痕的高度不跟腰线走，原样画会落到布外面。"""
    legs.skin_rows, shirt.FOLDS = _rows, FOLDS


def build(b=None, st=None):
    """st 是 (衬衫, 腿和袜子)，不给就是春秋校服那套。"""
    shirt_, socks = st or (SHIRT, SOCKS)
    _adapt()
    return blouse.build(b, shirt_) + legs.build(b, socks)


def mats(texdir, st=None):
    shirt_, socks = st or (SHIRT, SOCKS)
    _adapt()
    return {**blouse.mats(texdir, shirt_), **legs.mats(texdir, socks)}
