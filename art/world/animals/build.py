# -*- coding: utf-8 -*-
"""一条命令从零重建：python build.py            全部动物 + 合并 + 预览 + 验收
             python build.py --only cat,dog   只做几只（其余沿用上次的中间文件）
             python build.py --fast           贴图不超采样，看造型用
             python build.py --anim           模型和贴图用上次的，只重做权重、动作和导出
             python build.py --anim --paint   再加上重画猫和狗的毛色
每只动物一个子进程并行跑；中间文件放系统临时目录，不进仓库。"""
import os, sys, json, time, subprocess, tempfile, shutil
from pathlib import Path
HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[2]; OUT = Path(os.environ.get('ANIMALS_OUT', ROOT / 'game/Assets/SystemPrompt/Resources/World/animals'))
TMP = Path(os.environ.get('ANIMALS_TMP', Path(tempfile.gettempdir()) / 'animals_build')); sys.path.insert(0, str(HERE))
IDS = ['cat', 'dog', 'pigeon', 'crow', 'sparrow', 'gull', 'duck', 'koi', 'whale_sky']
SHADE = '#B9A9CF'; EYE = '#E3DCF0'

def mat(tex=None, color='#FFFFFF', shade=SHADE, kind='opaque', night=0, **kw):
    d = {'kind': kind, 'color': color, 'shade': shade}; d.update({'tex': tex} if tex else {}); d.update(kw); d['night'] = night; return d

def quad(id, ss, anim=False):
    from kit import Rig, Model, attach; import quadruped as q, pickle
    A = {'cat': q.Cat, 'dog': q.Dog}[id](); A.setup(); B, J = q.joints(A); rig = Rig(id, B); arm = rig.make(); pk = TMP / f'{id}.pkl'
    if not anim: parts = q.assemble(A, 3000); parts[0].W = q.body_weights(A, parts[0], rig, J); q.seal_mouth(parts)
    k0 = A.kinds[0]; mt = [f'M_{id}_{k0}', f'M_{id}_eye_{k0}'] + ([f'M_{id}_whisker'] if A.whisk else []); M = pickle.load(open(pk, 'rb')) if anim else Model(id.capitalize(), parts, mt, 1024); mats = {}
    if anim: M.parts[0].W = q.body_weights(A, M.parts[0], rig, J); q.seal_mouth(M.parts); M.reweight()   # 权重不用缓存，改了就生效
    anim or (q.calm_normals(A, M), q.eye_light(A, M))
    for k in A.kinds:
        t = f'{id}_{k}.png'; (anim and '--paint' not in sys.argv) or q.paint_quad(A, M, k, str(OUT / 'tex' / t), ss); mats[f'M_{id}_{k}'] = mat(t); mats[f'M_{id}_eye_{k}'] = mat(t, shade=EYE, night=.4 if id == 'cat' else .1)
    if A.whisk: mats[f'M_{id}_whisker'] = mat(f'{id}_{k0}.png')
    if not anim: x = M.__dict__.pop('tx', None); pickle.dump(M, open(pk, 'wb')); M.tx = x
    o = M.build(); attach(o, arm); meshes = [(o, M)]; extra = {}
    if id == 'cat':
        C = q.collar(A, M, str(OUT / 'tex' / 'cat_collar.png'), ss); c = C.build(); attach(c, arm); meshes.append((c, C)); mats['M_cat_collar'] = mat('cat_collar.png'); extra['optional'] = {'Collar': '项圈，不想要就隐藏这个网格'}
    mv = q.Mover(A, rig, J, M); mo = {'cat': q.CatMoves, 'dog': q.DogMoves}[id](mv); clips = {n: (f, l, lambda t, fn=fn: dict(fn(t).P)) for n, (f, l, fn) in mo.table().items()}
    extra['variants'] = {k: [f'M_{id}_{k}', f'M_{id}_eye_{k}'] + mt[2:] for k in A.kinds}
    return dict(rig=rig, meshes=meshes, clips=clips, mats=mats, pace=mo.pace, collider='cylinder', extra=extra, far=(296, ('bag', 'tongue', 'fang', 'whisker'), 50 if id == 'cat' else 44), pose0='idle', sc=A.sc)

def one(id, ss, anim=False):
    t0 = time.time(); import bpy, numpy as np; from kit import bake_action, export, far_mesh, FPS
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.context.scene.render.fps = FPS
    if id in ('cat', 'dog'): R = quad(id, ss, anim)
    elif id in ('koi', 'whale_sky'): import swimmer; R = swimmer.make(id, ss, OUT, mat, anim, TMP / f'{id}.pkl')
    else: import bird; R = bird.make(id, ss, OUT, mat, anim, TMP / f'{id}.pkl')
    rig, arm = R['rig'], R['rig'].obj; clips = {}; t1 = time.time()
    for n, (f, loop, fn) in R['clips'].items(): bake_action(rig, n, f, fn, loop); clips[n] = {'frames': f, 'loop': bool(loop), 'seconds': round(f / FPS, 3)}
    t2 = time.time(); obs = [o for o, _ in R['meshes']]; arm.animation_data.action = bpy.data.actions[R['pose0']]; arm.animation_data.action_slot = arm.animation_data.action.slots[0]; bpy.context.scene.frame_set(0); export(OUT / f'{id}.fbx', arm, obs, True); t3 = time.time()
    if R.get('far'):
        o, M = R['meshes'][0]; d = far_mesh(M, o, *R['far']); from kit import attach; attach(d, arm); export(OUT / f'{id}_far.fbx', arm, [d], False); far = len(d.data.polygons); bpy.data.objects.remove(d)
    arm.animation_data.action = bpy.data.actions[R['pose0']]; arm.animation_data.action_slot = arm.animation_data.action.slots[0]; bpy.context.scene.frame_set(0); dg = bpy.context.evaluated_depsgraph_get(); V = np.array([v.co for v in obs[0].evaluated_get(dg).to_mesh().vertices]); lo, hi = V.min(0), V.max(0); e = R['extra']   # 尺寸按站姿量
    cat = {'size': [round(float(x), 3) for x in (hi[0] - lo[0], hi[2] - min(lo[2], 0), hi[1] - lo[1])], 'collider': R['collider'], 'sits': [], 'lamps': e.pop('lamps', [])}
    if R.get('pace'): cat['pace'] = {k: round(v, 3) for k, v in R['pace'].items()}
    for n, x in e.pop('clip_info', {}).items(): clips[n].update(x)
    cat['clips'] = clips; cat.update(e)
    for o, M in R['meshes']:
        g = o.vertex_groups.new(name='LINE'); [g.add([int(i)], float(l), 'REPLACE') for i, l in enumerate(M.LN) if l > 0]
    tris = {o.name: len(o.data.polygons) for o in obs}; TMP.mkdir(parents=True, exist_ok=True); bpy.ops.wm.save_as_mainfile(filepath=str(TMP / f'{id}.blend'), compress=True)
    json.dump({'catalog': cat, 'materials': R['mats'], 'tris': tris, 'far_tris': far if R.get('far') else None, 'sc': R['sc'], 'bones': len(rig.names)}, open(TMP / f'{id}.json', 'w'), ensure_ascii=False, indent=1)
    print(f'[{id}] 面 {tris} 远景 {far if R.get("far") else "-"} 骨 {len(rig.names)} 动作 {len(clips)}  建模贴图 {t1 - t0:.0f}s 动作 {t2 - t1:.0f}s 导出 {t3 - t2:.0f}s', flush=True)

def merge(ids):
    cat, mats = {}, {}
    for i in ids:
        d = json.load(open(TMP / f'{i}.json')); cat[i] = d['catalog']; mats.update(d['materials'])
    OUT.mkdir(parents=True, exist_ok=True)
    json.dump(cat, open(OUT / 'catalog.json', 'w'), ensure_ascii=False, indent=1); json.dump(mats, open(OUT / 'materials.json', 'w'), ensure_ascii=False, indent=1)

def run(ids, *args, jobs=None):
    """几个子进程同时跑，全部成功才算数。"""
    env = {**os.environ, 'PYTHONHASHSEED': '0', 'ANIMALS_TMP': str(TMP), 'OMP_NUM_THREADS': '1', 'OPENBLAS_NUM_THREADS': '1'}; todo = list(ids); live = {}; bad = []; jobs = jobs or max(1, min(4, os.cpu_count() or 1)); TMP.mkdir(parents=True, exist_ok=True)
    while todo or live:
        while todo and len(live) < jobs: i = todo.pop(0); lg = open(TMP / f'{i}.log', 'w'); live[i] = subprocess.Popen([sys.executable, str(HERE / 'build.py'), '--one', i, *args], env=env, stdout=lg, stderr=subprocess.STDOUT)
        time.sleep(.2)
        for i, p in list(live.items()):
            if p.poll() is None: continue
            del live[i]; tx = open(TMP / f'{i}.log').read(); print('\n'.join(l for l in tx.splitlines() if l.startswith('[')) if p.returncode == 0 else f'!! {i} 失败\n' + tx[-2500:], flush=True)
            if p.returncode: bad.append(i)
    if bad: sys.exit('失败：' + '、'.join(bad))

if __name__ == '__main__':
    a = sys.argv[1:]; fast = '--fast' in a; val = lambda k: a[a.index(k) + 1] if k in a else None
    if '--one' in a: one(val('--one'), 1 if fast else 2, '--anim' in a); sys.exit()
    ids = val('--only').split(',') if '--only' in a else IDS; t = time.time()
    run(ids, *[x for x in ('--fast', '--anim', '--paint') if x in a]); have = [i for i in IDS if (TMP / f'{i}.json').exists()]; merge(have); print('合并', have, f'{time.time() - t:.0f}s', flush=True)
    if '--no-post' not in a:
        env = {**os.environ, 'PYTHONHASHSEED': '0', 'ANIMALS_TMP': str(TMP)}
        for f in ('blend.py', 'preview.py', 'check.py'):
            if (HERE / f).exists(): subprocess.run([sys.executable, str(HERE / f)], env=env, check=True)
        print(f'全部完成 {time.time() - t:.0f}s')
