"""材质登记：生成贴图、写 materials.json，并给建模代码提供取贴图的短函数。"""
import json, os
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np
from geo import Strip, Pal, Rect, Surf

MATS = {
    'M_OT_Ground': dict(kind='ground', color='#FFFFFF', shade='#A9A0CC', tex='ground.png', night=0),
    'M_OT_Wall':   dict(kind='opaque', color='#FFFFFF', shade='#B4A8D0', tex='wall.png', night=0),
    'M_OT_Wood':   dict(kind='opaque', color='#FFFFFF', shade='#A294C0', tex='wood.png', night=0),
    'M_OT_Roof':   dict(kind='opaque', color='#FFFFFF', shade='#9C98C8', tex='roof.png', night=0),
    'M_OT_Paint':  dict(kind='opaque', color='#FFFFFF', shade='#AEA2CC', tex='paint.png', night=0),
    'M_OT_Print':  dict(kind='opaque', color='#FFFFFF', shade='#B4AAD0', tex='print.png', night=0),
    'M_OT_Sign':   dict(kind='sign', color='#FFFFFF', shade='#BDB2D6', tex='sign.png', night=1.0),
    'M_OT_Window': dict(kind='window', color='#FFFFFF', shade='#A6A8D2', tex='window.png', night=1.2),
    'M_OT_Lamp':   dict(kind='lamp', color='#FFFFFF', shade='#E4CFCB', tex='lamp.png', night=1.8),
    'M_OT_Leaf':   dict(kind='cutout', color='#FFFFFF', shade='#8FA6B8', tex='leaf.png', night=0),
    'M_OT_Water':  dict(kind='water', color='#FFFFFF', shade='#8FA6D2', tex='water.png', night=0),
    'M_OT_Glass':  dict(kind='glass', color='#FFFFFF', shade='#B8C0E0', tex='glass.png', night=0, alpha=.34),
}
NAMES = list(MATS)
UV = {}


def _job(a):
    n, out = a
    import tex_atlas as Q, tex_print as R, tex_trim as X, art2d
    used = None
    if n in ('wall', 'wood', 'roof', 'ground'): im, r = getattr(X, n + '_sheet')()
    elif n == 'paint': im, r = X.paint_sheet(), {}
    elif n == 'water': im, r = X.water_sheet(), {}
    elif n == 'glass': im, r = X.glass_sheet(), {}
    elif n == 'lamp': im, r = X.lamp_sheet(Q.LANTERNS)
    elif n == 'leaf': im, r, _ = Q.leafs()
    elif n == 'print': im, r, _ = R.prints(); im = im.convert('RGB')
    else: A = getattr(Q, dict(sign='signs', window='windows')[n])(); im, r = A.build(); im = im.convert('RGB')
    im.save(os.path.join(out, n + '.png'), optimize=True)
    return n, r, {k: ''.join(sorted(v)) for k, v in art2d.USED.items()}


def build(tex_dir, cache):
    """重画所有贴图（四个进程），返回用到的字。"""
    tex_dir = Path(tex_dir); tex_dir.mkdir(parents=True, exist_ok=True); used = {}
    with ProcessPoolExecutor(4) as e:
        for n, r, u in e.map(_job, [(k, str(tex_dir)) for k in ('ground', 'wood', 'wall', 'sign', 'print', 'leaf', 'water', 'roof', 'lamp', 'window', 'paint', 'glass')]):
            UV[n] = r
            for k, v in u.items(): used[k] = ''.join(sorted(set(used.get(k, '')) | set(v)))
    Path(cache).write_text(json.dumps(dict(uv=UV, used=used), ensure_ascii=False)); return used


def load(cache): UV.update(json.loads(Path(cache).read_text())['uv'])


class Tile(Surf):
    def __init__(s, mat, size): s.mat, s.size = mat, size
    def uv(s, a, b, A, B, rng, off=None): return np.stack([a / s.size, b / s.size], -1)


_c = {}
def _get(k, f):
    if k not in _c: _c[k] = f()
    return _c[k]


FITW = {'cream', 'white', 'blue', 'peach', 'sage', 'concrete'}
def W(n): v = UV['wall'][n]; return _get(('W', n), lambda: Strip('M_OT_Wall', *v, wrap=n not in FITW))
def D(n): v = UV['wood'][n]; return _get(('D', n), lambda: Strip('M_OT_Wood', *v, wrap=n in ('dark', 'warm', 'shutter', 'crate')))
def R(n): v = UV['roof'][n]; return _get(('R', n), lambda: Strip('M_OT_Roof', *v, wrap=False))
def G(n): v = UV['ground'][n]; return _get(('G', n), lambda: Strip('M_OT_Ground', *v, wrap=True))
def P(n):
    from tex_trim import PNAMES
    return _get(('P', n), lambda: Pal('M_OT_Paint', PNAMES.index(n)))
def _rect(m, t, n): r = UV[t][n]; return _get((t, n), lambda: Rect(m, *r))
def I(n): return _rect('M_OT_Print', 'print', n)
def SG(n): return _rect('M_OT_Sign', 'sign', n)
def L(n): return _rect('M_OT_Lamp', 'lamp', n)
def F(n): return _rect('M_OT_Leaf', 'leaf', n)
def WN(i): return _rect('M_OT_Window', 'window', f'w{i % 16:02d}')
def water(): return _get('water', lambda: Tile('M_OT_Water', 5.0))
def glass(): return _get('glass', lambda: Rect('M_OT_Glass', 0, 0, 1, 1))


def aspect(n, kind='sign'):
    """图块宽高比（用来定模型尺寸，避免拉伸）。"""
    S = dict(sign=2048, print=2048, leaf=1024, window=1024, lamp=1024)[kind]; u0, v0, u1, v1 = UV[kind][n]; return (u1 - u0) / (v1 - v0)
