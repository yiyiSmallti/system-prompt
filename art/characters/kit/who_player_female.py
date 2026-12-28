"""女主角的长相：FACE 给 face / stage / person 用，TONE、HANDS 给 hands 用，SKIN 是腿的肤色；build、mats 出她自己的虹膜，盖过 eyes.py 那张。

眼睑、睫毛、眉、嘴的位置是把立绘（Resources/Art/Portraits/player_female）那张脸按反推的朝向摊平以后量的，两只眼取平均：
眼睛窄长，睫毛又厚又黑，压住虹膜的上沿，眼尾平平地挑出去；虹膜上半近黑的褐，往下化成灰粉，瞳孔是中间细细一圈。
"""
from dataclasses import dataclass, fields, replace

import numpy as np
from PIL import Image
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import gaussian_filter
from scipy.spatial import cKDTree

import eyes as EY
import face as FC
import hands as HD
import head as H
import parts as PT

EYE = H.Eye(inner=(2.20, 7.62), outer=(5.70, 7.88),
            upper=((.04, 7.85), (.127, 8.17), (.298, 8.38), (.465, 8.48), (.62, 8.50), (.766, 8.46), (.873, 8.35), (.962, 8.11)),
            lower=((.066, 7.12), (.188, 6.86), (.315, 6.75), (.517, 6.66), (.668, 6.69), (.795, 6.82), (.922, 7.10), (.983, 7.52)),
            closed=((0, 7.42), (.22, 7.10), (.52, 6.96), (.80, 7.10), (1, 7.50)))

LASH = EY.Paint(lash=((0, "#B4604A"), (.07, "#8E3E2C"), (.17, "#5E2419"), (.29, "#2A1418"), (.50, "#1E1219"), (.80, "#120508"), (.94, "#170709"), (1, "#4A2226")), glint="#5A4C5E",
                lash_grow=2.15, spike=.60, tail=(-.44, -.20), shut_grow=1.5,
                brow=("#231B24", "#352A34", "#463A45", "#62555F"), brow_grow=1.0,
                lower=("#7A4A48", "#96605A", "#B07A72", "#CFA39A"), lower_grow=1.0, lip=("#8A4A44", "#D08E80"))

FACE = FC.Style(
    face=H.Face(eye=EYE, mouth=H.Mouth(half=.58, z=3.05, curve=-.07)), paint=LASH,
    iris_at=(3.88, 7.70), iris_r=(1.22, 1.25), sclera="#F6F1F6", sclera_shade="#B3A8C8",
    lash_w=(.30, .42, .42, .44, .46, .55), wing=(.98, .30), wing_shut=(.58, .24), spikes=(),
    crease=.30, crease_color="#C07C6B", brow=((1.45, 10.42), (2.20, 10.62), (3.20, 10.72), (4.40, 10.72), (5.50, 10.58), (6.20, 10.38)),
    skin="#FCEBE2", skin_shade="#E9B7AE", ink="#6A3730", line="#8A4A44", blush=.26, blush_at=(4.1, 6.0, 1.7, .95), lip="#F0B9AB",
    ear=dict(at=(6.70, -1.6, 6.95), size=1.02, wide=1.08, flare=30), edge=.42)

TONE = HD.Tone(skin=FACE.skin, shade=FACE.skin_shade, cast=1.0, edge=(4.85, .34, .63, .6), cords=0)
HANDS = dict(build=dict(neck=HD.Neck(drawn=True)), mats=dict(tone=TONE))    # 给 closet.outfit(hands=…)
SKIN = dict(skin=FACE.skin, skin_shade="#F3D2C8", cast="#E6B3AB")           # 给 legs.Style(**SKIN, …)


class Neck(PT.Part):
    """脖子。person.trim 剪掉藏在衣服里的面时没有跟着裁 drawn，长短对不上，组装会报错；这里每次按贴图坐标现查，剪掉多少都对得上。"""
    table = None
    drawn = property(lambda s: None if s.table is None else s.table[1][s.table[0].query(s.uv)[1]], lambda s, v: None)


def mended(parts):
    """画死了下巴影子的脖子换成上面那种。"""
    out = []
    for p in parts:
        if p.name == "neck" and p.drawn is not None:
            Neck.table = cKDTree(p.uv), np.asarray(p.drawn, float)
            p = Neck(**{f.name: getattr(p, f.name) for f in fields(p) if f.name != "drawn"})
        out.append(p)
    return out


@dataclass(frozen=True)
class Iris:
    """虹膜。tones 从下（-1）到上（1）；ring 是瞳孔那一圈，core 是圈里面；lights 是高光：(x, y, 半宽, 半高, 方不方, 多亮)，虹膜半径是 1。"""
    tones: tuple = ((-1, "#EBD0C6"), (-.76, "#E0C2BA"), (-.50, "#D9BAB2"), (-.29, "#C2A09B"), (-.09, "#8E6C6C"), (.08, "#6C5055"), (.25, "#4A343B"), (.42, "#392732"), (.62, "#3E2F42"), (1, "#2A1E2C"))
    rim: str = "#2A1C27"
    rim_low: str = "#94706E"
    ring: str = "#33212A"
    core: str = "#7E5F5F"
    glow: str = "#F6E4DB"                         # 底下那团亮
    sky: str = "#8E86B4"                          # 上沿映着的一弯紫灰
    hole: tuple = (.185, .245, -.05)              # 瞳孔：半宽、半高、比虹膜中心高多少
    lights: tuple = ((.05, .52, .10, .12, 1, 1.0), (-.74, -.20, .11, .065, 0, .95), (.78, -.36, .075, .085, 0, .85))
    streak: float = .55                           # 笔触的深浅
    flat: float = 0.0                             # 自己发亮几成，觉醒时用


IRIS = Iris()
AWAKE = Iris(tones=((-1, "#D8FFF4"), (-.70, "#9CF6E0"), (-.35, "#4FDCC0"), (0, "#22AE9C"), (.35, "#157A78"), (1, "#123F4A")), rim="#0E3540", rim_low="#3CC3AC", ring="#0F4A50", core="#7CF2DC", glow="#F2FFFB", sky="#8FE9DA")


def _iris(st, path, n=1024):
    c = np.asarray(Image.open(f"{EY.SHEETS}/iris_amber.png").convert("L").resize((n, n), Image.LANCZOS), float) / 255
    y, x = np.mgrid[0:n, 0:n]
    x, y = (x + .5) / n * 2 - 1, 1 - (y + .5) / n * 2
    r, rgb, step = np.hypot(x, y), EY.rgb, H._step
    lay = lambda c, k, a: c + (rgb(k) - c) * np.clip(a, 0, 1)[..., None]
    on = ((r < .95) & (np.hypot(x / .30, (y - .02) / .45) > 1)).astype(float)                        # 只借那张画里的笔触，瞳孔和边不要
    soft = gaussian_filter(c * on, n * .05) / np.maximum(gaussian_filter(on, n * .05), 1e-3)
    k = np.where(on > 0, np.clip(1 + (c / np.maximum(soft, 1e-3) - 1) * st.streak, .82, 1.22), 1.0)
    t = np.clip(y + .16 * x * x, -1, 1)
    q = np.stack([PchipInterpolator([a for a, _ in st.tones], v)(t) for v in np.array([rgb(b) for _, b in st.tones]).T], -1)
    q = np.clip(q * k[..., None], 0, 1)
    q = lay(q, st.glow, .60 * np.exp(-(x / .42) ** 2 - ((y + .74) / .15) ** 2))
    w, h, up = st.hole
    e = np.hypot(x / w, (y - up) / h)
    q = lay(q, st.sky, .42 * np.exp(-((r - .74) / .11) ** 2) * step(.10, .42, y) * (.55 + .45 * np.cos(9 * np.arctan2(x, y + 1e-9))))
    q = lay(q, st.ring, step(1.8, 1.05, e) * .30)                                                   # 圈外晕开一点
    q = lay(q, st.ring, step(1.12, 1.0, e))
    q = lay(q, st.core, step(.72, .56, e) * (.45 + .45 * step(.7, -.7, (y - up) / h)))              # 细细一圈，里面透亮
    q = lay(q, st.rim_low, step(.89, .965, r) * step(.10, -.45, y) * .9)
    q = lay(q, st.rim, step(.885, .965, r) * step(-.62, .0, y))
    q = lay(q, st.rim, .30 * step(.62, .95, r) * step(-.25, .35, y))
    Image.fromarray((np.clip(np.dstack([q, step(1.0, .985, r)]), 0, 1) * 255 + .5).astype("uint8"), "RGBA").save(path)
    return path


def _shine(st, path, n=512):
    """高光：瞳孔上头一小块方的，左右下角各一点。"""
    y, x = np.mgrid[0:n, 0:n]
    x, y = (x + .5) / n * 2 - 1, 1 - (y + .5) / n * 2
    a = np.zeros((n, n))
    for cx, cy, w, h, square, k in st.lights:
        u, v = np.abs((x - cx) / w), np.abs((y - cy) / h)
        d = (u ** 5 + v ** 5) ** .2 if square else np.hypot(u, v)
        a = np.maximum(a, k * H._step(1.10, .90, d))
    Image.fromarray((np.dstack([np.ones((n, n, 3)), a]) * 255 + .5).astype("uint8"), "RGBA").save(path)
    return path


def _sclera(st, path, n=512):
    """眼白照 face.paint_sclera，再加外眼角：睫毛底下一道红褐顺着下眼睑收进来，越往里越细。"""
    FC.paint_sclera(st, path, n)
    c = np.asarray(Image.open(path).convert("RGB"), float) / 255
    y, x = np.mgrid[0:n, 0:n]
    b = FC.EYEBOX
    X, Z = b[0] + (x + .5) / n * (b[1] - b[0]), b[3] - (y + .5) / n * (b[3] - b[2])
    lx, up, lo, t = H.lid_curves(st.face.eye, 60)
    k = t > .5
    d, i = cKDTree(np.stack([lx[k], lo[k]], -1)).query(np.stack([X, Z], -1).reshape(-1, 2))
    d, u = d.reshape(n, n), t[k][i].reshape(n, n)
    w = .30 * H._step(.56, .95, u)                                              # 这道红褐有多宽（厘米）
    a = H._step(1.0, .35, d / np.maximum(w, 1e-3)) * (w > .01)
    c += ((EY.rgb("#D9A392") + (EY.rgb("#7E3323") - EY.rgb("#D9A392")) * H._step(.60, .92, u)[..., None]) - c) * (.92 * a)[..., None]
    Image.fromarray((np.clip(c, 0, 1) * 255 + .5).astype("uint8"), "RGB").save(path)
    return path


def build(b=None, st=None):
    return []


def mats(texdir, st=None):
    st = st or IRIS
    flat = lambda p: PT.Mat("#FFFFFF", kind="flat", image=p, alpha=True)
    return {"face_iris": flat(_iris(st, texdir + "/face_iris.png")), "face_shine": flat(_shine(st, texdir + "/face_shine.png")),
            "face_sclera": PT.Mat("#FFFFFF", kind="flat", image=_sclera(FACE, texdir + "/face_sclera.png"))}
