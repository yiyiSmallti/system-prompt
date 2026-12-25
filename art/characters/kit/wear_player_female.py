"""女主角自己的小东西：胸前口袋上的徽章，和发夹是一套（套着的方框，绿底、一圈细白线、正中一小块淡绿）。
衬衫是公用的，它自带的那枚关掉（with_badge=False），照原位置换成这一枚。plate / paint_plate 发夹也用。

    build(b, st=Style()) -> [player_badge]        mats(texdir, st=Style()) -> {"player_badge": Mat}
"""
import dataclasses
import math
import os
from dataclasses import dataclass

import numpy as np

import mesh
import shirt
from hair import unit
from locks import rgb
from parts import Mat

GREEN = "#2CBD6C"


def plate(o, n, up, half, thick, bevel=.10, r=.22):
    """圆角方片，朝 n 平放在 o 处：(点, 面, 贴图坐标)。half 是半边长，也可以给 (横, 竖)。"""
    w, h_ = np.broadcast_to(half, 2)
    n = unit(np.asarray(n, float))
    up = unit(up - n * (np.asarray(up, float) @ n))
    rt = np.cross(up, n)                                                            # 对着它看的右手边
    P, uv = [], []
    for s, h, q in ((1, -thick, .99), (1, 0, .97), (1 - bevel * .35, thick * .7, .95), (1 - bevel, thick, .90)):
        c = np.array([[sx * (1 - r) + r * math.cos(t), sy * (1 - r) + r * math.sin(t)] for sx, sy, t0 in ((1, 1, 0), (-1, 1, 1), (-1, -1, 2), (1, -1, 3)) for t in (t0 + np.linspace(0, 1, 5)) * math.pi / 2])
        P.append(o + (rt * c[:, :1] * w + up * c[:, 1:] * h_) * s + n * h)
        uv.append(c * [.5, -.5] * q + .5)
    v, f = mesh.loft(P, closed=True, caps=(True, True))
    return _outward(v, f), np.concatenate([*uv, [[.5, .5]], [[.5, .5]]])


def _outward(v, f):
    """面一律朝外，朝里的组装时会被当成看不见剔掉。"""
    o = v.mean(0)
    return (v, f) if sum(np.cross(v[q[1]] - v[q[0]], v[q[2]] - v[q[0]]) @ (v[q[0]] - o) for q in f) > 0 else (v, [list(q)[::-1] for q in f])


def paint_plate(path, color, n=256):
    """套着的方框：绿底，一圈细白线，正中一小块淡绿。发夹和胸前的徽章是一套。"""
    from PIL import Image, ImageDraw
    k = 4
    im = Image.new("RGB", (n * k, n * k))
    d, c, white = ImageDraw.Draw(im), rgb(color), np.ones(3)
    T = lambda a: tuple(int(255 * v) for v in np.clip(a, 0, 1))
    box = lambda s, r, col, w=0: d.rounded_rectangle([(.5 - s / 2) * n * k, (.5 - s / 2) * n * k, (.5 + s / 2) * n * k, (.5 + s / 2) * n * k], radius=r * n * k, **(dict(outline=T(col), width=int(w * n * k)) if w else dict(fill=T(col))))
    d.rectangle((0, 0, n * k, n * k), fill=T(c * .55))
    box(.93, .10, c * .82)
    box(.88, .09, c + (white - c) * .10)
    box(.62, .02, c + (white - c) * .86, .042)
    box(.25, .02, c + (white - c) * .62)
    im.resize((n, n), Image.LANCZOS).save(path)
    return path


@dataclass(frozen=True)
class Style:
    badge: str = GREEN
    size: float = .77                    # 衬衫自带的那枚边长 2.4 厘米，原画里只有 1.8


def build(b=None, st=None):
    p = next(q for q in shirt.build(b, shirt.Style()) if q.name == "badge")
    uv = np.asarray(p.uv, float)
    lo, hi = uv.min(0), uv.max(0)
    v = np.asarray(p.v, float)
    mid = (v.min(0) + v.max(0)) / 2
    return [dataclasses.replace(p, name="player_badge", mat="player_badge", v=mid + (v - mid) * (st or Style()).size, uv=(uv - lo) / (hi - lo) * .96 + .02)]


def mats(texdir, st=None):
    os.makedirs(texdir, exist_ok=True)
    return {"player_badge": Mat("#FFFFFF", "#A6B9CF", paint_plate(texdir + "/player_badge.png", (st or Style()).badge), kind="metal")}
