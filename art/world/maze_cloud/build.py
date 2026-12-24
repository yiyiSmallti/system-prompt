"""一条命令从零重建「云端回廊」：贴图 → 组装 → 剔除 → AO → FBX / JSON / .blend / 平面图 → 预览 → 验收。

    python build.py              全部从零重建（约三分钟）
    python build.py --geo        只重做几何，写进 .cache，看图改图用
    python build.py --export     几何照旧，只重新导出
    MAZE_CLOUD_OUT=目录 python build.py --nocheck     写到别处（check.py 拿它核对「重跑一致」）

随机种子全部固定；同一台机器上重跑，贴图、FBX、JSON 逐字节一致。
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
_o = os.environ.get('MAZE_CLOUD_OUT')
ART = Path(_o) / 'art' if _o else BASE                                    # .blend、preview、report.json
OUT = Path(_o) / 'game' if _o else REPO / 'game/Assets/SystemPrompt/Resources/World' / KEY
CACHE = Path(_o) / 'cache' if _o else BASE / '.cache'                                                   # 图集坐标等中间数据，不提交


def textures(force=False):
    """画贴图；已经画过就直接用。"""
    tex, meta = OUT / 'tex', CACHE / 'meta'
    names = [m['tex'] for m in toon.MATERIALS.values()]
    if force or not meta.exists() or any(not (tex / n).exists() for n in names):
        tex.mkdir(parents=True, exist_ok=True); meta.mkdir(parents=True, exist_ok=True); paint.run(list(paint.JOBS), str(tex), str(meta)); [p.unlink() for p in tex.glob('*.png') if p.name not in names]
    R, T = paint.load_meta(str(meta)); geo.RECT.update(R); geo.TRIM.update(T); return tex


def tags(w):
    """每个三角面来自哪种构件（只用来数面）。"""
    r = {}
    for k, v in w.runs.items(): V, F = w.ch[k].arrays()[:2]; ok = np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1) > 1e-7; r['V_%d_%d' % k] = np.repeat([t for t, _ in v], [n for _, n in v])[ok]
    return r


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
    CACHE.mkdir(parents=True, exist_ok=True); w.ch = w.mv = None; pickle.dump(dict(parts=w.parts, moving=w.moving, ao=ao, lay=w.lay, col=w.col, m=w.m), open(CACHE / 'scene.pkl', 'wb'))


def load_cache(): return pickle.load(open(CACHE / 'scene.pkl', 'rb'))


def shade(w, raw, rawmv):
    """逐角 AO。遮挡物用没剔除过的几何；会动的件只受静止的东西和自己遮挡，不往静止的东西上投。"""
    r = bake.ao(w.parts, raw); far = {}
    for n, (a, o) in w.moving.items(): b = [a[0] + np.asarray(o, float)] + list(a[1:]); c = [rawmv[n][0] + np.asarray(o, float)] + list(rawmv[n][1:]); far[n] = (b, c)
    r.update(bake.ao({n: v[0] for n, v in far.items()}, dict(raw, **{n: v[1] for n, v in far.items()}))); return r


def summary(w):
    tot = 0
    for n, a in w.parts.items(): tot += len(a[1]); print('%-8s 面 %6d 材质 %2d  %s' % (n, len(a[1]), len(np.unique(a[3])), ' '.join('%s:%d' % (MATS[i][2:], (a[3] == i).sum()) for i in np.unique(a[3]))))
    mv = sum(len(a[1]) for a, _ in w.moving.values()); print('静态', tot, ' 会动', mv, '（%d 个）' % len(w.moving), ' 合计', tot + mv, ' 碰撞', w.col.geo().nf + sum(g.nf for g, _ in w.col.mv.values()))


def count(w, raw, tg, keep):
    """每种构件剔除前后各有多少面。"""
    from collections import Counter
    a, c, q = Counter(), Counter(), Counter()
    for v in w.runs.values(): q.update(k for k, _ in v)
    for n, k in keep.items(): a.update(tg[n]); c.update(tg[n][k])
    for n, v in c.most_common(46): print('%-14s ×%4d  原 %6d  留 %6d  每个留 %5d' % (n, q[n], a[n], v, v / q[n]))


def geometry(log=print):
    """组装 → 剔除 → AO，结果存进缓存。"""
    t = time.time(); w = assemble(); tg = tags(w); raw = dict(w.parts); rawmv = {n: a for n, (a, _) in w.moving.items()}; log('组装 %.1f 秒' % (time.time() - t)); t = time.time()
    w.parts, keep = bake.cull(w.parts, w.eyes()); log('剔除 %.1f 秒' % (time.time() - t)); t = time.time(); ao = shade(w, raw, rawmv); log('AO %.1f 秒' % (time.time() - t)); save_cache(w, ao); summary(w)
    if '--count' in sys.argv: count(w, raw, tg, keep)
    return w, ao


class Cached:
    """缓存里的场景，用起来和 World 一样。"""
    def __init__(s): s.__dict__.update(load_cache())


def export_all(w, ao, log=print):
    import export
    import plan
    import render
    t = time.time(); tex = textures(); ART.mkdir(parents=True, exist_ok=True); used = [MATS[i] for i in sorted(set(np.concatenate([np.unique(a[3]) for a in list(w.parts.values()) + [a for a, _ in w.moving.values()]]).tolist()))]
    export.dump(OUT / 'layout.json', w.lay); export.materials(OUT / 'materials.json', used); plan.draw(w, ART / 'preview' / 'plan.png'); log('JSON、平面图 %.1f 秒' % (time.time() - t)); t = time.time()
    export.visual(OUT / (KEY + '.fbx'), w, ao); log('视觉 FBX %.1f 秒' % (time.time() - t)); t = time.time(); export.collision(OUT / (KEY + '_col.fbx'), w); log('碰撞 FBX %.1f 秒' % (time.time() - t)); t = time.time()
    export.blend(ART / (KEY + '.blend'), w, ao, tex, {n: render.look(n) for n in render.FINAL}); log('.blend %.1f 秒' % (time.time() - t))


if __name__ == '__main__':
    if '--geo' in sys.argv or '--count' in sys.argv: textures(); geometry()
    elif '--export' in sys.argv: textures(); w = Cached(); export_all(w, w.ao)
    else:
        textures(True); w, ao = geometry(); export_all(w, ao)
        if '--nocheck' not in sys.argv:
            import subprocess
            subprocess.run([sys.executable, str(BASE / 'render.py')], check=True); subprocess.run([sys.executable, str(BASE / 'check.py')], check=True)
