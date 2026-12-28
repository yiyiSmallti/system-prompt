"""导出 FBX、json、materials.json，拷贝贴图，组装 .blend。"""
import os
import shutil

import bpy

import mats as M
import view
from out import BASE, OUT, build_scene, dump_json, export, freeze_fbx


def clean():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    u = bpy.context.scene.unit_settings
    u.system, u.scale_length = 'METRIC', 1


def names(rooms):
    have = {n for r in rooms for d in r['data'].values() for n in d['names']}
    return [n for n in M.MATS if n in have]


def run(rooms, work):
    tex = OUT / 'tex'
    tex.mkdir(parents=True, exist_ok=True)
    used = names(rooms)
    want = {M.MATS[n]['tex'] for n in used} - {''}
    for p in tex.glob('*.png'):
        if p.name not in want:
            p.unlink()
    for n in sorted(want):
        shutil.copyfile(work / 'tex' / n, tex / n)
    M.dump(OUT / 'materials.json', used)
    for r in rooms:                                  # 每间单独清场：两间都有 V_0_0、Ceiling、C_static，放一起会被改名
        k = r['key']
        clean()
        build_scene([(k, r['data'], r['cols'])], {n: view.material(n, tex, 'day') for n in names([r])})
        freeze_fbx()
        export(OUT / (k + '.fbx'), bpy.data.objects[k])
        export(OUT / (k + '_col.fbx'), bpy.data.objects[k + '_col'])
        dump_json(OUT / (k + '.json'), r['lay'])
    if not os.environ.get('HOME_ROOMS_OUT'):
        blend(rooms, tex, used)
    print('导出完成', {p.name: p.stat().st_size // 1024 for p in sorted(OUT.rglob('*.*')) if p.is_file()}, 'KB')


def blend(rooms, tex, used):
    """两间放进一个 .blend，错开摆；对象名前面加房间名，免得重名"""
    clean()
    mats = {n: view.material(n, tex, 'day') for n in used}
    for i, r in enumerate(rooms):
        k = r['key']
        pre = lambda q: {k + '/' + n: d for n, d in q.items()}
        build_scene([(k, pre(r['data']), pre(r['cols']))], mats)
        for q in (k, k + '_col'):
            bpy.data.objects[q].location = (0, -14 * i, 0)
        c = bpy.data.collections[k + '_col']
        c.hide_render = True
        for o in c.objects:
            o.hide_viewport = True
    p = BASE / 'home_rooms.blend'
    for im in bpy.data.images:
        if im.filepath:
            im.filepath = bpy.path.relpath(im.filepath, start=str(BASE))
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(p), compress=True, relative_remap=False)
    print('home_rooms.blend', p.stat().st_size // 1024, 'KB')
