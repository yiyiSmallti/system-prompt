"""静默书库 maze_library：一条命令从零重建所有产物（随机种子固定，重跑产物逐字节一致）。

    python build.py              贴图 → 建模 → FBX / json / .blend → 验收 report.json → 预览图和平面图
    python build.py --products   只出产物，不验收不渲染
    python build.py --products --out DIR   产物写到别处（verify.py 用它核对两次重跑是否一致）

需要 bpy 5.x（pip install bpy）、numpy、scipy、pillow 和思源字体（fonts-noto-cjk）。
"""
import os
import sys
if os.environ.get('PYTHONHASHSEED') != '0': os.environ['PYTHONHASHSEED'] = '0'; os.execv(sys.executable, [sys.executable] + sys.argv)      # 集合的遍历次序也要固定
import argparse
import datetime
import json
import math
import subprocess
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.dont_write_bytecode = True
KEY = 'maze_library'
ROOT = HERE.parents[2]
OUT = ROOT / 'game/Assets/SystemPrompt/Resources/World' / KEY
CHUNK = 48.0

import bpy
import numpy as np
from mathutils import Matrix

SETTINGS = dict(axis_forward='-Z', axis_up='Y', apply_scale_options='FBX_SCALE_UNITS', bake_space_transform=True, mesh_smooth_type='FACE', object_types={'MESH', 'EMPTY'},
                use_selection=True, add_leaf_bones=False, bake_anim=False, use_mesh_modifiers=True, path_mode='STRIP', use_custom_props=True)
HALF = np.array([-1.0, -1.0, 1.0])                                                         # 场景件导出前绕 Z 转 180°，直接乘进顶点和法线，物体上只剩位移

def frozen_fbx():
    """让导出器不写时间、路径和随机号，文件才能逐字节一致。"""
    from io_scene_fbx import export_fbx_bin as E, fbx_utils as U
    class Stamp(datetime.datetime):
        @classmethod
        def now(cls, tz=None): return cls(2026, 1, 1, 0, 0, 0, tzinfo=tz)
    E.datetime.datetime = Stamp
    U._keys_to_uuids.clear(); U._uuids_to_keys.clear()

def split_chunks(buf):
    """静态件按 48 米见方切块：四边形中心落在哪块就归哪块。返回 {(列, 行): 四边形掩码}。"""
    c = buf.P[:buf.n].mean(1); col = np.floor((c[:, 0] + 72) / CHUNK).astype(int); row = np.floor((c[:, 1] + 4) / CHUNK).astype(int); return {(int(a), int(b)): (col == a) & (row == b) for a, b in sorted(set(zip(col.tolist(), row.tolist())))}

class Part:
    """缓冲的一部分，供 bl.finish 使用。"""
    def __init__(s, b, m):
        s.n = int(m.sum())
        for a in ('P', 'N', 'UV', 'C', 'M', 'S'): setattr(s, a, getattr(b, a)[:b.n][m])

def turned(d):
    e = dict(d); e['v'] = d['v'] * HALF
    if 'n' in d: e['n'] = d['n'] * HALF
    return e

def export(path, name, meshes, mats, bl):
    """meshes: {物体名: (网格数组, 原点)}。每个 FBX 一个原点处的根 Empty，网格直接挂在下面。"""
    bpy.ops.wm.read_factory_settings(use_empty=True) if mats is None else None
    sc = bpy.context.scene; sc.unit_settings.system = 'METRIC'; sc.unit_settings.scale_length = 1; root = bpy.data.objects.new(name, None); sc.collection.objects.link(root); obs = [root]
    for n, (d, o) in meshes.items(): ob = bpy.data.objects.new(n, bl.make_mesh(n, turned(d), mats)); ob.parent = root; ob.location = np.asarray(o, float) * HALF; sc.collection.objects.link(ob); obs.append(ob)
    bpy.context.view_layer.update(); bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in obs]; bpy.context.view_layer.objects.active = root; frozen_fbx(); bpy.ops.export_scene.fbx(filepath=str(path), **SETTINGS)
    for o in obs: me = o.data; bpy.data.objects.remove(o); me and bpy.data.meshes.remove(me)

def dump(path, data):
    """一条一行的 json：看得清改了什么。"""
    J = lambda v: json.dumps(v, ensure_ascii=False, separators=(',', ':')); rows = []
    for k, v in data.items():
        if isinstance(v, list) and v and isinstance(v[0], (dict, list)): rows.append(f' {J(k)}:[\n  ' + ',\n  '.join(map(J, v)) + ']')
        elif k == 'walk': rows.append(f' {J(k)}:{{\n  "nodes":{J(v["nodes"])},\n  "edges":{J(v["edges"])}}}')
        else: rows.append(f' {J(k)}:{J(v)}')
    path.write_text('{\n' + ',\n'.join(rows) + '\n}\n', encoding='utf-8')

def plain(x):
    if isinstance(x, dict): return {k: plain(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)): return [plain(v) for v in x]
    if isinstance(x, np.integer): return int(x)
    if isinstance(x, (float, np.floating)): v = round(float(x), 3); return int(v) if v == int(v) else v
    return x

def products(out, blend):
    t = time.time(); say = lambda *a: print(f'[{time.time() - t:5.1f}s]', *a, flush=True)
    import textures, assemble, layout, cull, bl
    (out / 'tex').mkdir(parents=True, exist_ok=True); atlas = textures.make_all(out / 'tex'); say('贴图')
    w = assemble.build(atlas); a = sum(cull.dedupe(w, n) for n in list(w.g.bufs)); b = cull.run(w); say('建模；去掉重复面', a, '看不见的面', b)
    V = w.g.bufs['V']; art = {f'V_{c}_{r}': (bl.finish(Part(V, m)), (0, 0, 0)) for (c, r), m in split_chunks(V).items()}
    for n in sorted(w.g.bufs):
        if n != 'V': o = tuple(float(q) for q in w.g.origin[n]); art[n] = (bl.finish(w.g.bufs[n], o), o)
    col = {}
    for n in ['C_static'] + sorted(k for k in w.col if k != 'C_static'):
        o = np.asarray(w.corigin.get(n, (0, 0, 0)), float); q = np.round((np.asarray(w.col[n], float).reshape(-1, 3) - o) * 1e4).astype(np.int64); v, ix = np.unique(q, axis=0, return_inverse=True); f = ix.reshape(-1, 3); f = f[(f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 0] != f[:, 2])]; col[n] = (dict(v=v / 1e4, t=f), tuple(o.tolist()))
    dump(out / 'materials.json', bl.MATERIALS); dump(out / 'layout.json', plain(layout.layout(w))); say('json')
    bpy.ops.wm.read_factory_settings(use_empty=True); mats = {}
    for n, m in bl.MATERIALS.items(): mats[n] = bpy.data.materials.new(n); mats[n].diffuse_color = (*bl.hexrgb(m['color']), m.get('alpha', 1))
    export(out / f'{KEY}.fbx', KEY, art, mats, bl); say('FBX', sum(len(d['t']) for d, _ in art.values()), '面'); export(out / f'{KEY}_col.fbx', f'{KEY}_col', col, {}, bl); say('碰撞 FBX', sum(len(d['t']) for d, _ in col.values()), '面')
    # .blend：按作者坐标（Blender x,y,z = Unity x,z,y）存一份，材质带两段平涂预览
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; sc.unit_settings.system = 'METRIC'; pm, _ = bl.preview_materials(out / 'tex', 'day', normal='geo'); bl.background(sc)
    for title, items, ms in ((KEY, art, pm), (f'{KEY}_col', col, {})):
        cl = bpy.data.collections.new(title); sc.collection.children.link(cl); root = bpy.data.objects.new(title, None); cl.objects.link(root)
        for n, (d, o) in items.items(): ob = bpy.data.objects.new(n, bl.make_mesh(n, d, ms)); ob.parent = root; ob.location = o; cl.objects.link(ob)
        if title != KEY: cl.hide_viewport = cl.hide_render = True
    cam = bpy.data.cameras.new('入口人眼'); ob = bpy.data.objects.new('入口人眼', cam); sc.collection.objects.link(ob); sc.camera = ob; cam.clip_end = 600; bl.aim(ob, (0, 1.6, 1.6), (0, 14, 4.2), 62); sc.view_settings.view_transform = 'Standard'
    blend.parent.mkdir(parents=True, exist_ok=True); bpy.context.preferences.filepaths.save_version = 0; bpy.ops.wm.save_as_mainfile(filepath=str(blend), compress=True, relative_remap=True); say('.blend', round(blend.stat().st_size / 1e6, 1), 'MB')

def main():
    p = argparse.ArgumentParser(); p.add_argument('--products', action='store_true'); p.add_argument('--out', type=Path); a = p.parse_args(); out = a.out.resolve() if a.out else OUT; blend = out / f'{KEY}.blend' if a.out else HERE / f'{KEY}.blend'
    products(out, blend)
    if a.products or a.out: return
    run = lambda *c: subprocess.run([sys.executable, *map(str, c)], cwd=HERE, check=True)
    run(HERE / 'verify.py', '--again'); run(HERE / 'render.py'); run(HERE / 'plan.py')

if __name__ == '__main__': main()
