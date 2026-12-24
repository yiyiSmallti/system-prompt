"""静默书库：最终预览。从交付的 FBX + materials.json + layout.json 渲染，看到的就是交出去的东西。

    python render.py                 出 preview/ 里的全套 jpg
    python render.py day a=ex,ey,ez,ax,ay,az,fov ... --to DIR     临时取景（Blender 坐标）
"""
import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE)); sys.dont_write_bytecode = True
KEY = 'maze_library'; OUT = HERE.parents[2] / 'game/Assets/SystemPrompt/Resources/World' / KEY
import bpy
import numpy as np
from PIL import Image
import bl

SIZE = (1600, 900); SAMPLES = 14
# 名字: (眼睛, 看向, 视角[, 正交宽])。人眼高度 = 脚下地面 + 1.6 米
DAY = {'day_01_lobby': ((0, 1.6, 1.6), (0, 14, 4.2), 62), 'day_02_hanging_desk': ((-33.4, 31.2, 1.6), (-43, 40, 6.4), 66), 'day_03_long_aisle': ((-11.5, 3.5, 1.6), (-60, 3.6, 2.4), 55), 'day_04_well': ((42.3, 27.8, 1.6), (43.4, 46, 6.3), 73),
       'day_05_well_floor': ((42.0, 57.8, -6.4), (43.2, 42, -.4), 66), 'day_06_book_tree': ((-42, 86, 9.7), (-42, 101.5, 15.5), 66), 'day_07_forecourt': ((0, 73, 9.7), (0, 98, 14), 62), 'day_08_unsent_room': ((0, 103.2, 9.7), (0, 117, 13.2), 66)}
NIGHT = {'night_01_orrery': ((36.5, 31.2, 1.6), (43, 47, 7.0), 66), 'night_02_unsent_room': ((4.6, 105.5, 9.7), (-1.0, 118.5, 12.4), 66)}
TOP = {'top_01': ((0, 67, 160), (0, 67.01, 0), 55, 252)}; CLAY = {'clay_01_book_tree': ((-29.5, 88.5, 9.7), (-44, 103, 14.5), 66)}

def load():
    """读交付的 FBX，还原到作者坐标，法线存进 PN 供两段平涂用。"""
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.fbx(filepath=str(OUT / f'{KEY}.fbx'), use_custom_normals=True); bpy.context.view_layer.update(); half = np.diag([-1.0, -1.0, 1.0]); obs = []
    for ob in [o for o in bpy.context.scene.objects if o.type == 'MESH']:
        M = np.array(ob.matrix_world); me = ob.data; R = half @ M[:3, :3]; v = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', v); n = np.empty(len(me.loops) * 3, np.float32); me.corner_normals.foreach_get('vector', n); n = n.reshape(-1, 3) @ R.T; n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
        me.vertices.foreach_set('co', (v.reshape(-1, 3) @ R.T + half @ M[:3, 3]).astype(np.float32).ravel()); me.attributes.new('PN', 'FLOAT_VECTOR', 'CORNER').data.foreach_set('vector', n.astype(np.float32).ravel()); me.update(); ob.parent = None; ob.matrix_world.identity(); obs.append(ob)
    lay = json.loads((OUT / 'layout.json').read_text(encoding='utf-8')); hexv = lambda c: tuple(int(c[i:i + 2], 16) / 255 for i in (1, 3, 5)); return obs, [(l['pos'][0], l['pos'][2], l['pos'][1], l['range'], hexv(l['color'])) for l in lay['lamps']]

def shoot(mode, shots, to, ext='jpg'):
    obs, lamps = load(); bl.MATERIALS = json.loads((OUT / 'materials.json').read_text(encoding='utf-8')); mats, pool = bl.preview_materials(OUT / 'tex', 'night' if mode == 'night' else 'day', clay=mode == 'clay'); sc, cam = bl.setup_scene(*SIZE, SAMPLES); bl.background(sc, 'night' if mode == 'night' else 'day'); to.mkdir(parents=True, exist_ok=True)
    for ob in obs:
        for s in ob.material_slots: s.material = mats[s.material.name.split('.')[0]]
    for name, v in shots.items():
        t = time.time(); eye, at, fov = v[:3]; ortho = v[3] if len(v) > 3 else None; sc.render.resolution_x, sc.render.resolution_y = (1500, 1500) if ortho else SIZE
        if mode == 'night': bl.set_lamps(pool, lamps, eye, at)
        bl.aim(cam, eye, at, fov, ortho=152 if ortho else None); png = to / f'{name}.png'; sc.render.filepath = str(png); bpy.ops.render.render(write_still=True)
        if ext == 'jpg': Image.open(png).convert('RGB').save(to / f'{name}.jpg', quality=90, subsampling=0); png.unlink()
        print(name, round(time.time() - t, 1), 's', flush=True)

def main():
    a = sys.argv[1:]; to = Path(a[a.index('--to') + 1]) if '--to' in a else HERE / 'preview'; a = a[:a.index('--to')] if '--to' in a else a
    if a and a[0] in ('day', 'night', 'clay') and len(a) > 1: shots = {k: (lambda q: (q[:3], q[3:6], q[6], *q[7:8]))([float(x) for x in v.split(',')]) for k, v in (s.split('=') for s in a[1:])}; return shoot(a[0], shots, to)
    pick = a[0] if a else None
    for mode, shots in (('day', DAY), ('day', TOP), ('night', NIGHT), ('clay', CLAY)):
        if pick in (None, mode, 'top' if shots is TOP else mode) and not (pick == 'top' and shots is not TOP) and not (pick == 'day' and shots is TOP): shoot(mode, shots, to)

if __name__ == '__main__': main()
