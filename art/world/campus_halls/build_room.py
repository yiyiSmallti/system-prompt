"""造一间房：python build_room.py <房间id> [--fast]。几何 → 遮蔽 → FBX、碰撞体、json、一份 .blend 零件。"""
import sys, json, time, importlib, hashlib
import numpy as np
import bpy
import kit as K
MOD = {'canteen': 'room_canteen', 'gym': 'room_gym', 'club_music': 'room_music', 'club_ai': 'room_ai'}
def main(rid, tmp, fast=False):
    t0 = time.time(); bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; sc.name = rid; sc.unit_settings.system = 'METRIC'; K.frozen_exporter()
    R = importlib.import_module(MOD[rid]).build(); t1 = time.time(); R.light(rays=20 if fast else 56); t2 = time.time(); tr = R.tris(); print(f'[{rid}] 几何 {t1 - t0:.1f}s 遮蔽 {t2 - t1:.1f}s（{R.nao} 点） 三角面 {sum(tr.values())} {({k: v for k, v in tr.items() if v > 900})}')
    mats = {n: bpy.data.materials.new(n) for n in K.MATS}
    for n, m in mats.items(): m.diffuse_color = [int(K.MATS[n]['color'][i:i+2], 16) / 255 for i in (1, 3, 5)] + [K.MATS[n].get('alpha', 1)]
    root = bpy.data.objects.new(rid, None); sc.collection.objects.link(root); objs = []
    for n, L in R.parts.items():
        s = L[0]; o = K.mesh_object(n, s, R.ao[n], mats); sc.collection.objects.link(o); o.location = R.anim.get(n, (0, 0, 0)); objs.append(o); u = len(o.data.materials); assert u <= 12, (n, u)
    used = {m.name for o in objs for m in o.data.materials}
    bpy.context.view_layer.update(); K.export(K.OUT / f'{rid}.fbx', root, objs)
    cm = bpy.data.materials.new('M_collider'); croot = bpy.data.objects.new(rid + '_col', None); sc.collection.objects.link(croot); cols = [K.col_object(n, h, cm) for n, h in R.cols.items()]
    for o in cols: sc.collection.objects.link(o)
    nc = sum(len(o.data.polygons) for o in cols); assert nc <= 8000, nc; bpy.context.view_layer.update(); K.export(K.OUT / f'{rid}_col.fbx', croot, cols); (K.OUT / f'{rid}.json').write_text(json.dumps(R.J, ensure_ascii=False, indent=1) + '\n')
    dig = hashlib.sha256()
    for n in sorted(R.parts): s = R.parts[n][0]; dig.update(n.encode()); dig.update(np.round(s.p, 5).tobytes()); dig.update(np.round(s.uv, 5).tobytes()); dig.update(np.round(R.ao[n], 4).tobytes())
    (tmp / f'{rid}.info.json').write_text(json.dumps(dict(id=rid, tris=tr, total=sum(tr.values()), collider=nc, materials=sorted(used), digest=dig.hexdigest(), notes=R.notes, room=[R.x0, R.x1, R.y0, R.y1, R.h], pivots={k: [round(float(c), 4) for c in v] for k, v in R.anim.items()}), ensure_ascii=False, indent=1))
    for o in cols: o.hide_render = True
    bpy.ops.wm.save_as_mainfile(filepath=str(tmp / f'{rid}.blend'), compress=True); print(f'[{rid}] 完成 {time.time() - t0:.1f}s 碰撞 {nc} 面')
if __name__ == '__main__':
    from pathlib import Path
    main(sys.argv[1], Path(sys.argv[2]), '--fast' in sys.argv)
