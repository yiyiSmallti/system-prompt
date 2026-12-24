"""一条命令从零重建「云端回廊」：贴图 → 组装 → AO → 碰撞体 → FBX / JSON / .blend。

    python build.py              全部重建，产物写进 game/Assets/SystemPrompt/Resources/World/maze_cloud/
    python build.py --quick      只组装，不烘 AO、不导出（给 render.py 看构图用）

随机种子全部固定；同一台机器上重跑，产物逐字节一致（见 check.py 的「重跑一致」）。
"""
import os
import sys
if os.environ.get('PYTHONHASHSEED') != '0':                              # FBX 的 uuid 用 hash()，先把它定住
    os.environ['PYTHONHASHSEED'] = '0'
    if __name__ == '__main__': os.execv(sys.executable, [sys.executable] + sys.argv)
import json
import math
import pickle
import time
from pathlib import Path
import bpy
import numpy as np
BASE = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE))
import bake
import geo
import paint
import toon
from geo import MATS, MID, Geo

KEY = 'maze_cloud'
REPO = BASE.parents[2]
OUT = REPO / 'game/Assets/SystemPrompt/Resources/World' / KEY
CACHE = BASE / '.cache'                                                   # 图集坐标等中间数据，不提交


def textures(force=False):
    """画贴图；已经画过就直接用。"""
    tex, meta = OUT / 'tex', CACHE / 'meta'
    names = [m['tex'] for m in toon.MATERIALS.values()]
    if force or not meta.exists() or any(not (tex / n).exists() for n in names):
        tex.mkdir(parents=True, exist_ok=True); meta.mkdir(parents=True, exist_ok=True); paint.run(list(paint.JOBS), str(tex), str(meta))
    R, T = paint.load_meta(str(meta)); geo.RECT.update(R); geo.TRIM.update(T); return tex


def tags(w):
    """每个三角面来自哪种构件（只用来数面）。"""
    return {'V_%d_%d' % k: np.repeat([t for t, _ in v], [n for _, n in v]) for k, v in w.runs.items()}


def finish(g):
    """收尾：地砖按世界坐标重新贴（13.2 米一循环），删掉退化面。"""
    V, F, T, M, S, G, B = g.arrays(); k = M == MID['M_Floor']; T[k] = V[F[k]][:, :, :2] / 13.2
    a = np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1); ok = a > 1e-7
    return [V, F[ok], T[ok], M[ok], S[ok], G, B[ok]]


def assemble():
    from world import World
    w = World(); w.parts = {'V_%d_%d' % k: finish(g) for k, g in sorted(w.ch.items())}
    w.moving = {n: (finish_moving(g, o), o) for n, (g, o) in sorted(w.mv.items())}
    return w


def finish_moving(g, o):
    V, F, T, M, S, G, B = finish(g); return [V, F, T, M, S, G, B]


def collection(name):
    c = bpy.data.collections.get(name) or bpy.data.collections.new(name)
    if name not in bpy.context.scene.collection.children: bpy.context.scene.collection.children.link(c)
    return c


def to_scene(w, tex, ao=None, night=0., clay=False):
    """把数组变成 Blender 物体。ao：{物体名: 每个角的 R}。"""
    toon.reset()
    for n, m in toon.MATERIALS.items(): toon.material(n, m, str(tex), night, clay)
    V_, A_ = collection('Visual'), collection('Moving'); ob = {}
    for n, arr in w.parts.items(): ob[n] = toon.to_object(n, arr, V_, None if ao is None else ao[n])
    for n, (arr, o) in w.moving.items(): ob[n] = toon.to_object(n, arr, A_, None if ao is None else ao[n]); ob[n].location = o
    return ob


def save_cache(w, ao=None):
    """把最终的数组存进 .cache/scene.pkl，看图、检查都从这里读，不用重新组装。"""
    CACHE.mkdir(exist_ok=True); pickle.dump(dict(parts=w.parts, moving=w.moving, ao=ao), open(CACHE / 'scene.pkl', 'wb'))


def load_cache(): return pickle.load(open(CACHE / 'scene.pkl', 'rb'))


def summary(w):
    tot = 0
    for n, a in w.parts.items(): tot += len(a[1]); print('%-8s 面 %6d 材质 %2d  %s' % (n, len(a[1]), len(np.unique(a[3])), ' '.join('%s:%d' % (MATS[i][2:], (a[3] == i).sum()) for i in np.unique(a[3]))))
    mv = sum(len(a[1]) for a, _ in w.moving.values()); print('静态', tot, ' 会动', mv, '（%d 个）' % len(w.moving), ' 合计', tot + mv, ' 碰撞', w.col.geo().nf + sum(g.nf for g, _ in w.col.mv.values()))


if __name__ == '__main__':
    t = time.time(); tex = textures(); print('贴图', round(time.time() - t, 1)); w = assemble(); print('组装', round(time.time() - t, 1)); summary(w)
    if '--cull' in sys.argv:
        t = time.time(); tg = tags(w); raw = {n: w.ch[tuple(map(int, n[2:].split('_')))].arrays() for n in w.parts}; w.parts, keep = bake.cull(w.parts, w.eyes()); print('剔除用时', round(time.time() - t, 1)); summary(w)
        if '--count' in sys.argv:
            from collections import Counter
            a = Counter(); c = Counter(); q = Counter()
            for n, v in w.runs.items(): q.update(k for k, _ in v)
            for n, k in keep.items(): V, F = raw[n][:2]; ok = np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1) > 1e-7; g = tg[n][ok]; a.update(g); c.update(g[k])
            for n, v in c.most_common(46): print('%-14s ×%4d  原 %6d  留 %6d  每个留 %5d' % (n, q[n], a[n], v, v / q[n]))
    save_cache(w)
