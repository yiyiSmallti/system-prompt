"""重建 campus_rooms 的全部产物。
  python build.py                       从零：贴图、五间房、.blend、验收、预览
  python build.py room <房间> [--shots 0,1,2|all] [--cam 机位] [--night] [--rays 24] [--out 目录]   只做一间，给自查用
"""
import os, sys, time
os.environ.setdefault('PYTHONHASHSEED', '0')
if os.environ['PYTHONHASHSEED'] != '0' or not sys.flags.hash_randomization == 0 and os.environ.get('CR_REEXEC') != '1':
    os.environ.update(PYTHONHASHSEED='0', CR_REEXEC='1')
    os.execv(sys.executable, [sys.executable, *sys.argv])
sys.dont_write_bytecode = True
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from spec import *


def arg(k, d=None):
    return sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d


def make(room, rays=40):
    import importlib
    import kit
    m = importlib.import_module('room_' + room)
    g = kit.Kit(room)
    m.build(g)
    g.lay['sun'] = [round(v, 3) for v in (m.SUN[0], m.SUN[2], m.SUN[1])]      # 指向太阳的方向，给接入时参考
    g.lay['backdrop'] = 'V_0_1'
    g.bake(rays)
    return m, g


def room_job(room):
    import bpy
    t = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    m, g = make(room, int(arg('--rays', 24)))
    c = g.counts()
    tot = {}
    for (o, _), n in c.items():
        tot[o] = tot.get(o, 0) + n
    print(room, '面数', sum(tot.values()), {k: v for k, v in sorted(tot.items(), key=lambda a: -a[1])}, '碰撞', sum(len(f) for q in g.cols.values() for _, f in q), f'{time.time() - t:.1f}s', flush=True)
    by = {}
    for (o, k), n in c.items():
        by[k] = by.get(k, 0) + n
    print('  ' + '  '.join(f'{k} {v}' for k, v in sorted(by.items(), key=lambda a: -a[1])[:40]), flush=True)
    for h in g.overlaps()[:14]:
        print('  共面', h, flush=True)
    root, objs, croot, cobs = g.build()
    import render
    out = Path(arg('--out', '/tmp'))
    render.setup(tuple(int(v) for v in arg('--size', '1280x720').split('x')), int(arg('--spp', 12)))
    render.style(sun=m.SUN, patches='--patches' in sys.argv)
    which = arg('--shots', 'all')
    ids = range(len(m.CAMS)) if which == 'all' else [int(i) for i in which.split(',') if i]
    cams = [m.CAMS[i] for i in ids]
    if arg('--cam'):                                                    # 临时机位：x,y,z:tx,ty,tz:视角[;…]
        cams = []
        for q in arg('--cam').split(';'):
            p, t, f = q.split(':')
            cams.append((q, tuple(float(v) for v in p.split(',')), tuple(float(v) for v in t.split(',')), float(f)))
    nm = arg('--name', room)
    ps = [render.shot(out / f'{nm}_{i}.png', *c[1:]) for i, c in enumerate(cams)]
    if ps:
        render.sheet(ps, out / f'{nm}.jpg', labels=[f'{i} {c[0]}' for i, c in enumerate(cams)])
    print(room, '完成', f'{time.time() - t:.1f}s', flush=True)


if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == 'room':
        room_job(sys.argv[2])
