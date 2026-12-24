# -*- coding: utf-8 -*-
"""五家店的室内，一条命令从零重建：python build.py

  --only cafe,ramen   只做这几间            --shots door,bar|all|final|none  渲哪些机位
  --size 960x540      预览尺寸              --modes day,night,clay           渲哪些光
  --out DIR           预览放哪（默认只有 final 写进 preview/）
  --keep-tex          平铺贴图已经在了就不重画   --no-verify                     不跑验收
"""
import os
import sys

if os.environ.get('PYTHONHASHSEED') != '0':
    os.environ['PYTHONHASHSEED'] = '0'
    os.execv(sys.executable, [sys.executable] + sys.argv)
sys.dont_write_bytecode = True

import argparse
import importlib
import json
import subprocess
import tempfile
import time
from pathlib import Path

BASE = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE))
KEY = 'shop_rooms_b'
ROOMS = ['boutique', 'cafe', 'arcade', 'ramen', 'bakery']
WORK = Path(os.environ.get('SRB_WORK') or Path(tempfile.gettempdir()) / 'shop_rooms_b_work')


def tiles():
    """平铺贴图：名字 → (依赖木纹, 画法)。颜色都接近白，由材质的 color 染。"""
    import paint as P
    W = lambda f: (True, f)
    N = lambda f: (False, f)
    return {
        'plaster.png': N(lambda: P.tex_plaster(512)),
        'floor_herring.png': W(lambda w: P.tex_herring(w, 1024)),
        'floor_planks.png': W(lambda w: P.tex_planks(w, 1024)),
        'tile_kit.png': N(lambda: P.tex_tiles(512, 2, 8, 3, '#D9D3D4', 2.4, .10, .5, 3)),
        'tile_square.png': N(lambda: P.tex_tiles(512, 5, 5, 6, '#CFC8CC', 2.6, .06, 0, 4)),
        'brick.png': N(lambda: P.tex_brick(1024)),
        'terrazzo.png': N(lambda: P.tex_terrazzo(1024)),
        'sky.png': N(lambda: P.tex_sky()),
        'steam.png': N(lambda: P.tex_steam()),
        'beam.png': N(lambda: P.tex_beam()),
        'carpet.png': N(lambda: P.tex_carpet()),
        'pixwall.png': N(lambda: P.tex_pixwall()),
    }


def stage_tex(names):
    import bake
    import paint as P
    import props
    T = tiles()
    bake.TEX.mkdir(parents=True, exist_ok=True)
    wood = None
    for n in names:
        if n == 'leaf.png':
            props.LEAF.pack()
            props.LEAF.render(bake.TEX / n)
            continue
        if n == 'wood.png' or T[n][0]:
            wood = wood if wood is not None else P.tex_wood()
        im = wood if n == 'wood.png' else (T[n][1](wood) if T[n][0] else T[n][1]())
        P.save_png(im, bake.TEX / n)
        print('TEX', n, im.size, (bake.TEX / n).stat().st_size // 1024, 'KB', flush=True)


def stage_room(a):
    import numpy as np
    import bake
    import bpy
    import paint
    import props
    t0 = time.time()
    rid = a.room
    props.shared_mats()
    mod = importlib.import_module('room_' + rid)
    K = mod.build()
    r = K.r
    for at in (K.A, K.S):
        at.pack()
    props.LEAF.pack()
    for at in (K.A, K.S):
        im = at.render(BASE / '.x', save=False)
        paint.save_png(im, bake.TEX / at.tex)
    t1 = time.time()
    objs = [o for o in r.b.objs.values() if o.f]
    baked = [bake.bake_obj(o) for o in objs]
    bake.bake_ao(baked)
    t2 = time.time()
    tris = {o.name: len(o.T) for o in baked}
    used = sorted({n for o in baked for n in o.names})
    by = {}
    for o in baked:
        for f in o.own:
            k = r.b.parts[o.part[f]][1]
            by[k] = by.get(k, 0) + 1
    print(f'{rid}: 图集 {K.A.fill:.2f}/{K.S.fill:.2f} 三角 {sum(tris.values())} 对象 {len(tris)} V材质 {len(baked[0].names)} 建模+画 {t1 - t0:.1f}s AO {t2 - t1:.1f}s', flush=True)
    if a.stats:
        print('  ' + ' '.join(f'{k}:{v}' for k, v in sorted(by.items(), key=lambda q: -q[1])[:28]))
    bake.reset()
    sc = bpy.context.scene.collection
    bake.export(bake.OUT / f'{rid}.fbx', rid, [bake.make_mesh(o, sc, spin=True) for o in baked])
    cols = sorted(r.cols.items(), key=lambda q: (q[0] != 'C_static', q[0]))
    bake.export(bake.OUT / f'{rid}_col.fbx', rid + '_col', [bake.col_mesh(n, bx, sc, r.piv.get(n, (0, 0, 0)), True) for n, bx in cols])
    (bake.OUT / f'{rid}.json').write_text(dump_layout(r.lay), encoding='utf-8')
    # 给总装、验收、预览用的中间文件
    WORK.mkdir(parents=True, exist_ok=True)
    mats = {n: paint.MATS[n] for n in used}
    info = dict(id=rid, name=r.name, cams=r.cams, mats=mats, tris=tris, by=by, used={k: ''.join(sorted(v)) for k, v in paint.USED.items()}, texts=sorted(set(paint.TEXTS)),
                parts=[[q[0], q[1], bool(q[2])] for q in r.b.parts], lamps=r.lay['lamps'], look=getattr(mod, 'LOOK', None), breads=sorted(getattr(sys.modules.get('food'), 'SHOWN', ())))
    (WORK / f'{rid}.info.json').write_text(json.dumps(info, ensure_ascii=False), encoding='utf-8')
    np.savez_compressed(WORK / f'{rid}.parts.npz', **{o.name + '__part': o.part[o.own] for o in baked})
    root = bpy.data.objects.new(rid, None)
    coll = bpy.data.collections.new(rid)
    sc.children.link(coll)
    coll.objects.link(root)
    for o in baked:
        ob = bake.make_mesh(o, coll, f'{rid}/{o.name}')
        ob.parent = root
    cc = bpy.data.collections.new(rid + '_col')
    sc.children.link(cc)
    for n, bx in cols:
        ob = bake.col_mesh(n, bx, cc, r.piv.get(n, (0, 0, 0)), obname=f'{rid}/{n}')
        ob.parent = root
        ob.hide_render = True
        ob.display_type = 'WIRE'
    bpy.ops.wm.save_as_mainfile(filepath=str(WORK / f'{rid}.blend'), compress=False)
    print(f'{rid}: 导出完 {time.time() - t2:.1f}s', flush=True)


def dump_layout(d):
    """每个条目一行，好读也好比对。"""
    out = ['{']
    ks = list(d)
    for i, k in enumerate(ks):
        v = d[k]
        end = ',' if i < len(ks) - 1 else ''
        if isinstance(v, list) and v:
            out.append(f' "{k}": [')
            out += ['  ' + json.dumps(e, ensure_ascii=False) + (',' if j < len(v) - 1 else '') for j, e in enumerate(v)]
            out.append(' ]' + end)
        else:
            out.append(f' "{k}": {json.dumps(v, ensure_ascii=False)}{end}')
    return '\n'.join(out + ['}']) + '\n'


def stage_shoot(a):
    import bake
    import bpy
    import paint
    rid = a.room
    info = json.loads((WORK / f'{rid}.info.json').read_text(encoding='utf-8'))
    paint.MATS.update(info['mats'])
    bpy.ops.wm.open_mainfile(filepath=str(WORK / f'{rid}.blend'))
    bake.scene_setup()
    g = bake.toon_group(info['lamps'], (1, 1, 1))
    bake.dress(g)
    w, h = (int(v) for v in a.size.split('x'))
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    look = info.get('look') or {}
    for job in a.shots.split(','):
        name, _, mode = job.partition(':')
        mode = mode or 'day'
        cam = next(c for c in info['cams'] if c['name'] == name)
        for o in bpy.data.objects:
            if o.name == f'{rid}/Ceiling':
                o.hide_render = bool(cam.get('ortho'))
        bake.set_mode(g, mode, look.get(mode))
        p = out / f'{rid}_{name}_{mode}.png'
        bake.shoot(p, cam, w, h)
        if mode == 'night' or look.get('bloom'):
            bake.bloom(p, **(look.get('bloom') or {}))
        print('SHOT', p, flush=True)


def stage_blend():
    """五间拼进一个 blend，每间一个集合，沿 X 错开摆放；贴图用相对路径。"""
    import bake
    import bpy
    import paint
    bake.reset()
    sc = bpy.context.scene
    x = 0
    mats = json.loads((bake.OUT / 'materials.json').read_text(encoding='utf-8'))
    paint.MATS.update(mats)
    for rid in ROOMS:
        with bpy.data.libraries.load(str(WORK / f'{rid}.blend')) as (src, dst):
            dst.collections = [rid, rid + '_col']
        for c in dst.collections:
            sc.collection.children.link(c)
        root = bpy.data.objects[rid]
        root.location.x = x
        x += 20
    for m in list(bpy.data.materials):
        base = m.name.split('.')[0]
        if base != m.name:
            m.user_remap(bpy.data.materials[base])
            bpy.data.materials.remove(m)
    g = bake.toon_group([], (1, 1, 1))
    bake.dress(g)
    p = BASE / f'{KEY}.blend'
    bpy.ops.wm.save_as_mainfile(filepath=str(p), compress=True)
    bpy.ops.file.make_paths_relative()
    bpy.ops.wm.save_as_mainfile(filepath=str(p), compress=True)
    for q in BASE.glob('*.blend1'):
        q.unlink()
    print('BLEND', p.stat().st_size // 1024, 'KB')


def run(cmds, n=4):
    """最多 n 个子进程并行，谁失败就停。"""
    todo, live = list(cmds), []
    while todo or live:
        while todo and len(live) < n:
            live.append(subprocess.Popen([sys.executable, str(BASE / 'build.py')] + todo.pop(0), stderr=subprocess.PIPE, text=True))
        for p in list(live):
            try:
                _, err = p.communicate(timeout=.2)
            except subprocess.TimeoutExpired:
                continue
            live.remove(p)
            if p.returncode:
                for q in live:
                    q.kill()
                keep = [l for l in err.splitlines() if 'EGL' not in l]
                sys.exit('\n'.join(keep[-30:]) or f'子进程返回 {p.returncode}')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--only', default=','.join(ROOMS))
    ap.add_argument('--shots', default='final')
    ap.add_argument('--modes', default='day')
    ap.add_argument('--size', default='1280x720')
    ap.add_argument('--out', default=str(WORK / 'shots'))
    ap.add_argument('--keep-tex', action='store_true')
    ap.add_argument('--no-verify', action='store_true')
    ap.add_argument('--no-model', action='store_true')
    ap.add_argument('--stats', action='store_true')
    ap.add_argument('--stage')
    ap.add_argument('--room')
    ap.add_argument('--tex')
    a = ap.parse_args()
    if a.stage == 'tex':
        return stage_tex(a.tex.split(','))
    if a.stage == 'room':
        return stage_room(a)
    if a.stage == 'shoot':
        return stage_shoot(a)
    if a.stage == 'blend':
        return stage_blend()
    t0 = time.time()
    import bake
    rooms = a.only.split(',')
    full = set(rooms) == set(ROOMS)
    if not a.no_model:
        need = [n for n in tiles()] + ['wood.png', 'leaf.png']
        if a.keep_tex:
            need = [n for n in need if not (bake.TEX / n).exists()]
        woody = [n for n in need if n == 'wood.png' or tiles().get(n, (0,))[0]]
        rest = [n for n in need if n not in woody]
        jobs = ([woody] if woody else []) + [rest[i::3] for i in range(3) if rest[i::3]]
        run([['--stage', 'tex', '--tex', ','.join(j)] for j in jobs])
        run([['--stage', 'room', '--room', r] + (['--stats'] if a.stats else []) for r in rooms])
        merge(rooms, full)
    if a.shots != 'none':
        jobs = []
        for r in rooms:
            info = json.loads((WORK / f'{r}.info.json').read_text(encoding='utf-8'))
            names = [c['name'] for c in info['cams']]
            want = names if a.shots == 'all' else [n for n in a.shots.split(',') if n in names]
            jobs.append(['--stage', 'shoot', '--room', r, '--size', a.size, '--out', a.out, '--shots', ','.join(f'{n}:{m}' for m in a.modes.split(',') for n in want)])
        run([j for j in jobs if j[-1]], 3)
    print(f'共 {time.time() - t0:.0f}s')


def merge(rooms, full):
    """汇总 materials.json，删掉没人用的贴图。"""
    import bake
    mats = {}
    p = bake.OUT / 'materials.json'
    if not full and p.exists():
        mats = json.loads(p.read_text(encoding='utf-8'))
    for r in rooms:
        for k, v in json.loads((WORK / f'{r}.info.json').read_text(encoding='utf-8'))['mats'].items():
            assert full is False or mats.get(k, v) == v, (r, k, mats.get(k), v)
            mats[k] = v
    mats = {k: mats[k] for k in sorted(mats)}
    p.write_text('{\n' + ',\n'.join(f' "{k}": ' + json.dumps(v, ensure_ascii=False) for k, v in mats.items()) + '\n}\n', encoding='utf-8')
    if full:
        use = {v['tex'] for v in mats.values() if v['tex']}
        for q in bake.TEX.glob('*.png'):
            if q.name not in use:
                q.unlink()


if __name__ == '__main__':
    main()
