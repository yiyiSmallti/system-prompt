# -*- coding: utf-8 -*-
"""潜川学园运动区：一条命令从零重建全部产物。

    python build.py                  贴图 → 建模 → 遮蔽 → 三份 FBX → layout/materials → .blend → 验收 → report.json
    python build.py --draft 目录      只建模并存一份快照，给自查渲染用（加 --tex 连贴图一起重画）
    python build.py --verify         重建之后，另起进程在临时目录里从零再来一遍，逐个文件比哈希
    python build.py --preview        重建之后再渲染最终预览（纯 CPU 约二十分钟）
    python build.py --out 目录        全部产物写到别处，不动仓库里的
"""
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
if os.environ.get('PYTHONHASHSEED') != '0':                          # FBX 的编号来自 hash()，固定种子才能逐字节一致
    os.environ['PYTHONHASHSEED'] = '0'; os.environ['PYTHONDONTWRITEBYTECODE'] = '1'
    os.execv(sys.executable, [sys.executable] + sys.argv)
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)
OUT = sys.argv[sys.argv.index('--out') + 1] if '--out' in sys.argv else None
GAME = os.path.join(OUT, 'game') if OUT else os.path.normpath(os.path.join(HERE, '../../../game/Assets/SystemPrompt/Resources/World/campus_sports'))
ART = OUT or HERE                                                    # .blend 和 report.json 放这里
TEX = os.path.join(GAME, 'tex')


def verify(log):
    """另起一个进程从零重建到临时目录，逐个文件比哈希。.blend 自带存盘时间，只比里面的网格。"""
    import shutil
    import subprocess
    import tempfile
    tmp = tempfile.mkdtemp(prefix='campus_sports_'); rp = os.path.join(ART, 'report.json')
    try:
        p = subprocess.run([sys.executable, os.path.abspath(__file__), '--out', tmp], capture_output=True, text=True)
        if not os.path.exists(os.path.join(tmp, 'report.json')): log('重跑失败', p.stdout[-800:], p.stderr[-1500:]); return False
        a, b = (json.load(open(q, encoding='utf-8')) for q in (rp, os.path.join(tmp, 'report.json')))
    finally: shutil.rmtree(tmp, ignore_errors=True)
    diff = sorted(f for f in {**a['sha256'], **b['sha256']} if a['sha256'].get(f) != b['sha256'].get(f)) + ([] if a['mesh_sha256'] == b['mesh_sha256'] else ['campus_sports.blend 里的网格'])
    a['rebuild'] = dict(files=len(a['sha256']), identical=not diff, different=diff); json.dump(a, open(rp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    log('从零重跑', len(a['sha256']), '个文件', '逐字节一致' if not diff else '不一致：%s' % diff); return not diff


def main():
    t0 = time.time(); arg = sys.argv[1:]; draft = arg[arg.index('--draft') + 1] if '--draft' in arg else None
    log = lambda *a: print('[%6.1fs]' % (time.time() - t0), *a, flush=True)
    import tex
    if not draft or '--tex' in arg: tex.main(TEX); log('贴图')
    import bpy
    import numpy as np
    import out
    import look
    import scene
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene; sc.unit_settings.system = 'METRIC'; sc.unit_settings.scale_length = 1
    W = scene.build(); log('建模', W.K.tris(), '面，活动件', len(W.A.d))
    T = out.tri(W.K); bvh, n = out.bake_ao(T, 6 if draft else 16); log('遮蔽', n, '个采样点')
    if draft:
        ref = [(out.tri(k), (0, 0, 0)) for k in scene.reference(W).values()]; act = [(out.tri(k), o) for k, o in W.A.d.values()]
        np.savez(os.path.join(draft, 'col.npz'), **{n: np.array(g) for n, g in W.C.G.items()}); json.dump(W.layout, open(os.path.join(draft, 'layout.json'), 'w'), ensure_ascii=False)
        open(os.path.join(draft, 'nvis.txt'), 'w').write('%d %d' % (len(T), len(T) + sum(len(a[0]) for a in act))); out.dump(os.path.join(draft, 'draft.npz'), [(T, (0, 0, 0))] + act + ref); log('草稿', len(T) + sum(len(a[0]) for a in act), '面，碰撞', W.C.tris()); return
    sw = look.switches(); mats = {m: look.toon(m, TEX, sw) for m in look.SPEC}
    col = {}
    for name in ('Export', 'Collision', 'Far', 'Reference'):
        col[name] = bpy.data.collections.new(name); sc.collection.children.link(col[name])
    vis = []
    for (a, b), t in out.blocks(T).items():
        if len(t): vis.append(out.mesh('V_%d_%d' % (a, b), t, mats))
    for name, (k, o) in W.A.d.items():
        t = out.tri(k); t.co = t.co + np.array(o); vis.append(out.mesh(name, t, mats, o))
    for o in vis: col['Export'].objects.link(o)
    hidden = bpy.data.materials.new('M_col'); hidden.diffuse_color = (.2, .9, .5, .4)
    cols = []
    for name, g in W.C.G.items(): cols.append(out.plain(name, g, hidden)); col['Collision'].objects.link(cols[-1])
    far = []
    tf = out.tri(W.F); out.bake_ao(tf, 8); far.append(out.mesh('Far', tf, mats)); col['Far'].objects.link(far[0])
    ref = scene.reference(W)
    for name, k in ref.items(): col['Reference'].objects.link(out.mesh(name, out.tri(k), mats))
    for n in ('Collision', 'Far'):
        for o in col[n].objects: o.hide_render = True; o.hide_set(True)
    sc['layout'] = json.dumps(W.layout, ensure_ascii=False)
    log('网格', {o.name: len(o.data.polygons) for o in vis}, '碰撞', sum(len(o.data.polygons) for o in cols), '远景', sum(len(o.data.polygons) for o in far))
    out.fixed_clock()
    import check
    os.makedirs(GAME, exist_ok=True)
    out.export(os.path.join(GAME, 'campus_sports.fbx'), vis, 'campus_sports'); out.export(os.path.join(GAME, 'campus_sports_col.fbx'), cols, 'campus_sports_col'); out.export(os.path.join(GAME, 'campus_sports_far.fbx'), far, 'campus_sports_far'); log('FBX')
    dump = lambda p, d: open(p, 'w', encoding='utf-8', newline='\n').write(d + '\n')
    dump(os.path.join(GAME, 'layout.json'), scene.layout_text(W.layout)); dump(os.path.join(GAME, 'materials.json'), json.dumps(look.spec_json(), ensure_ascii=False, indent=1))
    snap = check.snapshot(vis, cols, far)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(ART, 'campus_sports.blend'), compress=True, relative_remap=True); log('blend')
    if os.path.exists(os.path.join(ART, 'campus_sports.blend1')): os.remove(os.path.join(ART, 'campus_sports.blend1'))
    ok = check.run(ART, GAME, snap, log); log('验收', '全部通过' if ok else '有没过的项')
    if '--verify' in arg: ok = verify(log) and ok
    if '--preview' in arg:
        import preview; preview.final(HERE)
    if not ok: sys.exit(1)


if __name__ == '__main__': main()
