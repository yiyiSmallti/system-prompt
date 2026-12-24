"""单间流水线：贴图 → 模型 → AO → .blend → FBX/json → 预览。由 build.py 并行调用，也能单独跑：

  python kit/run.py conbini --work /tmp/x --tex --export --views all --modes day
"""
import argparse
import importlib
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import bpy  # noqa: E402
import numpy as np  # noqa: E402

from kit import preview  # noqa: E402
from kit.room import OUT  # noqa: E402


HERE = Path(__file__).resolve().parent.parent


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('room')
    ap.add_argument('--work', required=True, help='中间文件目录（预览 PNG、单间 .blend）')
    ap.add_argument('--tex', action='store_true', help='重画贴图；不给就只算图集位置')
    ap.add_argument('--export', action='store_true')
    ap.add_argument('--views', default='', help='all、数字（前 n 个）或逗号分隔的名字')
    ap.add_argument('--modes', default='day')
    ap.add_argument('--size', default='1280x720')
    ap.add_argument('--samples', type=int, default=12)
    ap.add_argument('--threads', type=int, default=0)
    ap.add_argument('--rays', type=int, default=18)
    ap.add_argument('--no-cull', action='store_true', help='调画面时跳过「去掉看不到的面」，快二三十秒')
    ap.add_argument('--final', action='store_true', help='渲终稿预览（日景 8、夜景 2、俯视 1、白模 1）写进 preview/，并把带预览材质的场景存给 assemble.py')
    ap.add_argument('--sheet', default='', help='把日景拼成一张联系表')
    ap.add_argument('--cam', default='', help='临时机位，用来看细节：名:x,y,z:x,y,z:视角;…')
    a = ap.parse_args()
    t0 = time.time()
    log = lambda *m: print(f'[{a.room} {time.time() - t0:5.1f}s]', *m, flush=True)
    work = Path(a.work); work.mkdir(parents=True, exist_ok=True)
    mod = importlib.import_module(f'rooms.{a.room}')
    R = mod.make()
    R.pack(draw=a.tex)
    if a.tex:
        mod.textures()
    log('图集', {x.short: f'{x.fill:.0%}' for x in R.atlases})
    mod.build(R)
    mod.layout(R)
    tally = dict(sorted(R.b.tally.items(), key=lambda kv: -kv[1]))
    total = sum(p.tris for p in R.b.parts.values())
    log('三角面', total, tally)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    R.to_blender(rays=a.rays, cull=not a.no_cull)
    log('网格', {k: tuple(v.values()) for k, v in R.stats.items()})
    log('去掉看不到的面', R.hidden, '剩', sum(v['tris'] for k, v in R.stats.items() if not k.startswith('C_')))
    ps = R.b.parts.values()                                   # 剔除前的完整网格，共面/悬空/反面的检查要用它
    np.savez_compressed(work / f'{a.room}.full.npz', P=np.array([v for p in ps for v in p.P], 'f8').reshape(-1, 3, 3), M=np.array([m for p in ps for m in p.M]))
    (work / f'{a.room}.stats.json').write_text(json.dumps(dict(stats=R.stats, hidden=R.hidden, tally=tally, atlases={x.name: round(x.fill, 3) for x in R.atlases}, materials=R.materials()), ensure_ascii=False))
    if a.export:
        R.write_json()
        R.export()
        bpy.ops.wm.save_as_mainfile(filepath=str(work / f'{a.room}.blend'), compress=True)
        log('导出', f'{(OUT / (a.room + ".fbx")).stat().st_size / 1e6:.2f} MB')
    if a.final:
        from PIL import Image
        out = HERE / 'preview'; out.mkdir(exist_ok=True)
        preview.prepare(R)
        preview.setup(1280, 720, 14, a.threads)
        eye, top = [v for v in R.views if v['kind'] == 'eye'][:8], [v for v in R.views if v['kind'] == 'top'][:1]
        shots = [('clay', 'clay', eye[0])] + [('night', f'night{i + 1}', v) for i, v in enumerate((eye[0], eye[2]))] + [('day', 'top', v) for v in top] + [('day', f'day{i + 1}', v) for i, v in enumerate(eye)]
        last = None
        for mode, tag, v in shots:
            if mode != last: preview.shade_all(R, mode); last = mode
            f = work / f'{a.room}_{tag}.png'
            preview.render(R, v, f, mode)
            Image.open(f).convert('RGB').save(out / f'{a.room}_{tag}.jpg', quality=84, optimize=True, progressive=True)
        for o in list(bpy.data.objects):                      # 五间放进一个文件时名字不能撞
            if o.type == 'CAMERA': bpy.data.objects.remove(o)
            elif not o.name.startswith(a.room): o.name = f'{a.room}|{o.name}'
        bpy.ops.wm.save_as_mainfile(filepath=str(work / f'{a.room}.scene.blend'), compress=True)
        log('终稿预览', len(shots))
    for q in filter(None, a.cam.split(';')):
        nm, p, l, f = q.split(':')
        R.view(nm, tuple(map(float, p.split(','))), tuple(map(float, l.split(','))), float(f))
        a.views += (',' if a.views else '') + nm
    if a.views:
        w, h = map(int, a.size.split('x'))
        preview.prepare(R)
        preview.setup(w, h, a.samples, a.threads)
        vs = R.views
        if a.views.isdigit():
            vs = vs[:int(a.views)]
        elif a.views != 'all':
            pick = a.views.split(',')
            vs = [v for v in vs if v['name'] in pick]
        done = []
        for mode in a.modes.split(','):
            preview.shade_all(R, mode)
            for v in vs:
                p = work / f'{a.room}_{mode}_{v["name"]}.png'
                preview.render(R, v, p, mode)
                done.append((p, v['name'] + ('' if mode == 'day' else f'·{mode}')))
        log('预览', len(done))
        if a.sheet:
            preview.sheet([d[0] for d in done], a.sheet, labels=[d[1] for d in done])
    log('完成')


if __name__ == '__main__':
    main()
