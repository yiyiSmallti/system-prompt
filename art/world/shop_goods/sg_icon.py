"""把一件商品渲成图标。单独一个模块，方便多进程调用。"""
import sys
import os
import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sg_base as B
import sg_mesh as M
import sg_paint as P
import sg_render as R
import sg_all  # noqa: F401  登记全部商品

ICON_Q = 2.0


def images_for(parts, big=True):
    names = set()
    for p in parts:
        names |= {p.tex} if isinstance(p.tex, str) else {str(t) for t in np.unique(np.asarray(p.tex, str))}
    return {n: P.paint(n, big) for n in names}


def pose(it, parts):
    m = np.eye(3)
    for ax, deg in it['tilt'] or []:
        m = M.rotm(ax, deg) @ m
    return m


def render_icon(id, size=512, ss=4, q=ICON_Q, mode='icon', with_dress=True, big=True, yaw=None, pitch=None, bg=None):
    it = B.ITEMS[id]
    parts = B.build(id, q)
    if not with_dress:
        parts = [p for p in parts if not p.dress]
    ao = M.bake_ao(parts, rays=32)
    geo = R.Geo(B.MATS).add(parts, ao, pose(it, parts)).done()
    cam = R.camera(it['yaw'] if yaw is None else yaw, it['pitch'] if pitch is None else pitch, it['roll'])
    soft = np.array([bool(geo.fx[k]['matname'] == 'Steam' or geo.fx[k].get('loose')) for k in geo.part])
    v = R.fit_view(geo.V.reshape(-1, 3), np.repeat(soft, 3), size, cam, fill=it['fill'], ss=ss)
    k = size / 512
    return R.render(geo, v, images_for(parts, big), mode, wo=3.4 * k, wi=1.7 * k, ss=ss, shadow_res=int(1536 * max(0.5, k)), bg=bg)


def save_icon(args):
    id, path, size, ss = args
    a = render_icon(id, size, ss)
    # 光晕到画布边之前收干净
    e = np.minimum(np.arange(size), np.arange(size)[::-1]) / (14 * size / 512)
    e = np.clip(e, 0, 1) ** 2 * (3 - 2 * np.clip(e, 0, 1))
    a[..., 3] *= np.minimum(e[:, None], e[None])
    im = Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8), 'RGBA')
    im.save(path, optimize=True)
    al = np.asarray(im)[..., 3] > 40
    ys, xs = np.nonzero(al)
    return id, [int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())]
