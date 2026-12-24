"""潜川河堤公园（riverside）：一条命令从零重建全部产物。

    python build.py                     建模 → 贴图 → FBX → 布局 → blend → 验收 → 预览
    python build.py --only model        只到 blend
    python build.py --out 目录          产物写到别处（重跑比对用，不动仓库里的文件）

环境：Python 3.13，bpy 5.2.3、numpy、scipy、pillow，系统装有 Noto Sans CJK。随机种子全部写死，重跑逐字节一致。
"""
import os
import sys

if os.environ.get('PYTHONHASHSEED') != '0':          # FBX 里的编号取自字符串哈希，先把哈希种子固定
    os.environ['PYTHONHASHSEED'] = '0'; os.execv(sys.executable, [sys.executable] + sys.argv)

import argparse
import json
import multiprocessing as mp
import shutil
import subprocess
import tempfile
import time
from pathlib import Path

import bpy
import numpy as np

import bake
import far
import garden
import ground
import landmark
import layout
import nav
import paint
import park
import plan
import river
import story

KEY = 'riverside'; BASE = Path(__file__).resolve().parent; GAME = BASE.parents[2] / f'game/Assets/SystemPrompt/Resources/World/{KEY}'
T0 = time.time()


def say(m): print(f'{time.time() - T0:6.1f}s {m}', flush=True)


def materials():
    """materials.json 的内容。"""
    return {v[0]: dict(kind=v[1], color=v[3], shade=v[4], **({'tex': v[2]} if v[2] else {}), night=v[5], **({'alpha': v[6]} if v[6] else {})) for v in paint.MATS.values()}


def model():
    """全部几何：静态、活动件、碰撞体、布局。"""
    W = ground.World(); ground.build(W); ground.greenery(W); [m.build(W) for m in (landmark, river, garden, park, story)]; ground.collision(W); say(f'建模 {sum(W.count.values())} 面')
    c = bake.flat(W.col); N = nav.Nav(c['P']); L, _ = layout.build(W, N); say(f'碰撞体 {len(c["P"])} 面，布局好了'); return W, c, L


def viewport(tex):
    """给 blend 里的材质接上贴图，打开就能看。正式的两段平涂由 preview.py 渲染时搭。"""
    for v in paint.MATS.values():
        m = bpy.data.materials.get(v[0])
        if not m: continue
        m.use_nodes = True; b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'); b.inputs['Roughness'].default_value = 1.; rgb = [(c / 255) ** 2.2 for c in paint.rgb(v[3])]; b.inputs['Base Color'].default_value = (*rgb, 1); m.diffuse_color = (*rgb, 1)
        if v[2]:
            t = m.node_tree.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(str(tex / v[2]), check_existing=True); m.node_tree.links.new(t.outputs['Color'], b.inputs['Base Color'])
            if v[1] == 'cutout': m.node_tree.links.new(t.outputs['Alpha'], b.inputs['Alpha'])


def build(game, blend=None):
    tex = game / 'tex'; shutil.rmtree(tex, ignore_errors=True); tex.mkdir(parents=True); p = mp.get_context('fork').Process(target=paint.make, args=(tex, plan.picture())); p.start()
    W, col, L = model(); bpy.ops.wm.read_factory_settings(use_empty=True); d = bake.flat(W.main, W.soft); bake.occlusion(d); k = bake.cull(d); say(f'环境光遮蔽好了，去掉埋在地里的底面 {k}')
    S, C, F = (bake.new_collection(n) for n in ('Scene', 'Collision', 'Far')); obs = bake.chunks(d, S)
    for n, (part, o) in sorted(W.mov.items()): e = bake.flat(part.tf(None, o)); bake.occlusion(e); e['P'] = e['P'] - np.asarray(o, float); m = bake.mesh(n, e, np.ones(len(e['P']), bool), S); m.location = o; obs.append(m)
    p.join()
    if p.exitcode: raise SystemExit('贴图没画成')
    say('贴图好了'); cs = bake.mesh('C_static', col, np.ones(len(col['P']), bool), C); e, n, size = far.build(W, d, tex); fo = bake.mesh('Far', e, np.ones(len(e['P']), bool), F); say(f'远景 {n} 面')
    for f, r, q in ((KEY, S, obs), (KEY + '_col', C, [cs]), (KEY + '_far', F, [fo])): bake.export(game / f'{f}.fbx', bake.root(f, r), q)
    say('FBX 导出'); json.dump(L, open(game / 'layout.json', 'w'), ensure_ascii=False, separators=(',', ':')); json.dump(materials(), open(game / 'materials.json', 'w'), ensure_ascii=False, indent=1)
    if blend:
        C.hide_render = F.hide_render = True; viewport(tex); bpy.context.preferences.filepaths.save_version = 0; bpy.ops.wm.save_as_mainfile(filepath=str(blend), compress=True, relative_remap=True); say(f'blend {blend.stat().st_size / 1e6:.1f} MB')
    return W, L


if __name__ == '__main__':
    a = argparse.ArgumentParser(); a.add_argument('--out'); a.add_argument('--only', choices=['model', 'verify', 'preview']); k = a.parse_args(); run = lambda *c: subprocess.run([sys.executable, *map(str, c)], cwd=BASE).returncode
    if k.out: build(Path(k.out)); sys.exit()
    if k.only in (None, 'model'): GAME.mkdir(parents=True, exist_ok=True); build(GAME, BASE / f'{KEY}.blend')
    if k.only in (None, 'verify'):
        with tempfile.TemporaryDirectory() as t: r = run(__file__, '--out', t); say('第二遍建好，开始验收'); r = r or run(BASE / 'verify.py', '--again', t, '--report', BASE / 'report.json')
        if r: sys.exit('验收没过，见 report.json')
    if k.only in (None, 'preview'): sys.exit(run(BASE / 'preview.py'))
