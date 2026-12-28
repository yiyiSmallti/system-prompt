"""路人换色。

    dress.person(…, dyes=(("名字", 发型的 Style 或 None, {材质名: "#换成的颜色", …}), …))

颜色写的是换完以后布面的本色，不是乘数；一件上有好几种颜色时写成 ("#要换掉的", "#换成的")。整件差不多一个颜色的：贴图去色调浅，本色挪到材质的 base 上，几套共用一张贴图。
领子、花纹是别的颜色的（去色会把浅的地方冲白）：另画一张贴图，只换和本色同一个色相的地方。头发按 Style 重画一张。
"""
import hashlib
import importlib
import os
import pickle
from dataclasses import replace

import numpy as np
from PIL import Image

import closet

ROOM = .80                # 去色以后布面本色有多亮，上面留给高光


def rgb(h):
    return np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)], float) / 255


def hexa(c):
    return "#%02X%02X%02X" % tuple(int(round(255 * min(max(v, 0), 1))) for v in c)


def _seen(img, parts):
    """布面上真用到的颜色和各占多大：每个面中心取一点，按面积算。"""
    h, w = img.shape[:2]
    col, area = [], []
    for p in parts:
        v, uv = np.asarray(p.v, float), np.asarray(p.uv, float)
        for q in p.f:
            c = uv[list(q)].mean(0)
            col.append(img[int(np.clip((1 - c[1]) * h, 0, h - 1)), int(np.clip(c[0] * w, 0, w - 1)), :3])
            area.append(sum(np.linalg.norm(np.cross(v[q[i]] - v[q[0]], v[q[i + 1]] - v[q[0]])) for i in range(1, len(q) - 1)))
    return np.array(col), np.array(area)


def _main(col, area):
    """布的本色：16 级一格数面积，占得多的几格里挑最亮的，褶子里的影子有时比受光的还大。"""
    k = (col * 15.99).astype(int) @ [256, 16, 1]
    ids, at = np.unique(k, return_inverse=True)
    much = np.bincount(at, area)
    tone = lambda i: np.average(col[at == i], axis=0, weights=area[at == i])
    return max((tone(i) for i in np.flatnonzero(much > much.max() * .35)), key=lambda c: c.sum())


def _kin(img, main):
    """每个像素像不像本色：色相一致的是 1，白的、灰的、别的颜色的是 0。"""
    c, m = img - img.mean(-1, keepdims=True), main - main.mean()
    n = np.linalg.norm(c, axis=-1)
    same = (c @ m) / np.maximum(n * np.linalg.norm(m), 1e-6)
    s = n / np.maximum(img.max(-1), .05) / max(np.linalg.norm(m) / main.max(), 1e-3)
    if np.ptp(main) < .22 * main.max():                                              # 米白、灰这种素底：颜色不艳的都是它，艳的是上面的花
        d = np.ptp(img, axis=-1) / np.maximum(img.max(-1), .05)
        t = np.clip((d - .30) / .15, 0, 1)
        return 1 - t * t * (3 - 2 * t)
    st = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
    return st(.70, .92, same) * st(.25, .6, s)


def _save(arr, *key):
    path = f"{closet.CACHE}/dye_{hashlib.md5(repr(key).encode() + arr.tobytes()).hexdigest()[:14]}.png"
    if not os.path.exists(path):
        tmp = f"{path}.{os.getpid()}.png"
        Image.fromarray(arr).save(tmp)
        os.replace(tmp, path)
    return path


def _hair(mod, st):
    """这一款头发的材质，贴图画一次存起来。"""
    import dress

    def make(tmp):
        out = importlib.import_module(mod).mats(tmp, st=st)
        for m in out.values():
            m.image = m.image and os.path.basename(m.image)
        with open(tmp + "/mats.pkl", "wb") as f:
            pickle.dump(out, f)
    with open(f"{closet.KIT}/{mod}.py", "rb") as f:
        folder = dress._filed("dyedhair_" + hashlib.md5(repr(st).encode() + f.read()).hexdigest()[:14], make)
    with open(folder + "/mats.pkl", "rb") as f:
        return {k: replace(m, image=m.image and f"{folder}/{m.image}") for k, m in pickle.load(f).items()}


def variants(w, dyes, mods, small):
    """给 w（closet.Worn）备好换色：能去色的材质当场改掉，返回写进 json 的 variants；头一套是本来的样子。"""
    if not dyes:
        return []
    plain, own = {}, {}
    for k in sorted({k for _, _, c in dyes for k in c}):
        m, parts = w.mats[k], [p for p in w.parts if p.mat == k]
        img = np.asarray(Image.open(m.image).convert("RGBA"), float) / 255
        col, area = _seen(img, parts)
        told = next((c[k][0] for _, _, c in dyes if isinstance(c.get(k), tuple)), None)
        main = _main(col, area) if told is None else rgb(told)
        b = np.clip(main / ROOM, .05, 1)
        lost = 1 if told else area[(col / b).max(-1) > 1.03].sum() / area.sum()
        if lost < .02:
            pale = np.dstack([np.clip(img[..., :3] / b, 0, 1), img[..., 3]])
            base, fall = rgb(m.base), rgb(m.shade) / np.maximum(rgb(m.base), .02)
            w.mats[k] = replace(m, image=_save((pale * 255 + .5).astype("u1"), k), base=hexa(base * b), shade=hexa(base * b * fall))
            plain[k] = (main / b, fall)
        else:
            own[k] = (m, img, main)
        print(f"换色 {k}：本色 {hexa(main)}，{'共用一张' if k in plain else f'另画贴图（{lost:.0%} 会冲白）'}", flush=True)
    out = [dict(name="本来", set=[])]
    mod = next(q for q in mods if q.startswith("cuts_"))
    for name, st, colors in dyes:
        put = []
        for k, m in (_hair(mod, st) if st is not None else {}).items():
            key = k if k in w.mats else f"{mod}_{k}"
            if m.image and key in w.mats:
                put.append(dict(material=key, base=m.base, shade=m.shade, image=small(m).image))
        for k, c in colors.items():
            c = c[1] if isinstance(c, tuple) else c
            if k in plain:
                at, fall = plain[k]
                put.append(dict(material=k, base=hexa(rgb(c) / at), shade=hexa(rgb(c) / at * fall)))
            else:
                m, img, main = own[k]
                y = _kin(img[..., :3], main)[..., None]
                lit = (img[..., :3].mean(-1) / main.mean())[..., None]                    # 比本色亮的地方（磨白、高光）只按明暗提一点，按通道乘会发黄发亮
                put_on = rgb(c) * np.where(lit > 1, 1 + (lit - 1) * .35, img[..., :3] / np.maximum(main, .04))
                new = np.dstack([np.clip(img[..., :3] * (1 - y) + y * put_on, 0, 1), img[..., 3]])
                put.append(dict(material=k, base=m.base, shade=m.shade, image=small(replace(m, image=_save((new * 255 + .5).astype("u1"), k, c))).image))
        out.append(dict(name=name, set=put))
    return out
