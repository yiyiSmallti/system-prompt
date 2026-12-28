"""把五间房的场景合进一个 shop_rooms_a.blend：每间一个场景，材质是预览用的两段平涂，贴图走相对路径。"""
import argparse
from pathlib import Path

import bpy

HERE = Path(__file__).resolve().parent.parent
ROOMS = ('conbini', 'bookshop', 'phone_shop', 'homeware', 'accessory')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--work', required=True)
    work = Path(ap.parse_args().work)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    first = bpy.context.scene
    for r in ROOMS:
        with bpy.data.libraries.load(str(work / f'{r}.scene.blend')) as (src, dst):
            dst.scenes = list(src.scenes)
        for c in dst.scenes[0].collection.children:
            c.name = f'{r} ' + c.name.split('.')[0]
            if 'Collision' in c.name:
                c.hide_render = True
                for o in c.objects: o.hide_set(True, view_layer=dst.scenes[0].view_layers[0])
    bpy.data.scenes.remove(first)
    bpy.context.window.scene = bpy.data.scenes[ROOMS[0]]
    seen = {}
    for im in list(bpy.data.images):                          # 公用贴图只留一份
        if not im.filepath: continue
        k = Path(bpy.path.abspath(im.filepath)).name
        if k in seen: im.user_remap(seen[k]); bpy.data.images.remove(im)
        else: seen[k] = im; im.name = k
    bpy.data.orphans_purge(do_recursive=True)
    out = HERE / 'shop_rooms_a.blend'
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(out), compress=True, relative_remap=True)
    bpy.ops.file.make_paths_relative()
    bpy.ops.wm.save_mainfile(compress=True)
    print(out.name, f'{out.stat().st_size / 1e6:.1f} MB', len(bpy.data.scenes), '个场景', len(bpy.data.images), '张贴图', [i.filepath for i in bpy.data.images][:1])


if __name__ == '__main__':
    main()
