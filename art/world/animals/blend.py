# -*- coding: utf-8 -*-
"""把九只动物并排放进一个 animals.blend：每只一个集合，动作名加上动物名（cat_idle…），材质接好贴图（相对路径，不打包）。
由 build.py 自动调用；单独跑也行，前提是 build.py 已经跑过一遍。"""
import sys, json
from pathlib import Path
HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE))
import bpy, look
from build import OUT, IDS, TMP
AT = dict(sparrow=(-1.55, -.25), pigeon=(-1.25, -.05), dog=(-.75, .10), cat=(-.20, .0), crow=(.30, .05), gull=(.78, .0), duck=(1.25, -.05), koi=(1.70, -.10), whale_sky=(0., 2.6))
def main():
    dst = HERE / 'animals.blend'; look.reset('#CFE6F3'); sc = bpy.context.scene; sc.render.fps = 30; sc.frame_start, sc.frame_end = 0, 120; cat = json.load(open(OUT / 'catalog.json')); mats = json.load(open(OUT / 'materials.json'))
    for id in IDS:
        with bpy.data.libraries.load(str(TMP / f'{id}.blend')) as (a, b): b.objects = a.objects; b.actions = a.actions
        col = bpy.data.collections.new(id); sc.collection.children.link(col); obs = [o for o in b.objects if o]; [col.objects.link(o) for o in obs]
        for x in b.actions: x.name = f"{id}_{x.name.split('.')[0]}"; x.use_fake_user = True
        arm = next(o for o in obs if o.type == 'ARMATURE'); arm.location = (*AT[id], .9 if id == 'whale_sky' else 0.); arm.show_in_front = False; arm.data.display_type = 'STICK'
        act = {x.name: x for x in b.actions}; first = f'{id}_{next(iter(cat[id]["clips"]))}'; arm.animation_data.action = act[first]; arm.animation_data.action_slot = act[first].slots[0]
        for o in obs: o.hide_render = o.hide_viewport = False; o.hide_set(False)
        extra = sorted(set(cat[id]['clips']) - {n[len(id) + 1:] for n in act}); assert not extra, (id, '缺动作', extra)
    for n, d in mats.items():   # 同名材质换成两段平涂；没用到的花色也留着，换材质就能换毛色
        k = d['kind']; m = look.toon(n, d['color'], d['shade'], image=str(OUT / 'tex' / d['tex']) if d.get('tex') else None, alpha=d.get('alpha') if k == 'glass' else None, rim=d.get('rim'), flat=k == 'lamp'); m.use_fake_user = True
    used = {m.name for o in bpy.data.objects if o.type == 'MESH' for m in o.data.materials}; assert used <= set(mats), used - set(mats)
    look.camera((-3.6, -7.2, 2.6), (.05, .55, .55), fov=26); sc.frame_set(0); sc.render.resolution_x, sc.render.resolution_y = 1600, 900
    dst.unlink(missing_ok=True); bpy.context.preferences.filepaths.save_version = 0; bpy.ops.wm.save_as_mainfile(filepath=str(dst), compress=True, relative_remap=False); bpy.ops.file.make_paths_relative(); bpy.ops.wm.save_mainfile(compress=True)
    mb = dst.stat().st_size / 1e6; bad = [i.filepath for i in bpy.data.images if i.source == 'FILE' and not i.filepath.startswith('//')]; assert mb < 20 and not bad, (mb, bad); print(f'animals.blend {mb:.1f} MB，{len(bpy.data.actions)} 个动作，{len(used)} 个材质在用', flush=True)
if __name__ == '__main__': main()
