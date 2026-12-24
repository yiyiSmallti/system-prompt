#!/usr/bin/env python3
"""key=gear：主角四人的武器、插件、外装。一条命令从零重建全部产物。

    python build.py                 贴图、模型、FBX、图标、预览、.blend、验收，全部重来
    python build.py --fam phone     只做某几个系列（逗号分隔）
    python build.py --stage model,icons   只跑某几步：model icons preview blend check

需要 Python 3.13 + bpy==5.2.3 numpy scipy pillow，系统装 fonts-noto-cjk。随机种子和 FBX 时间戳都写死，重跑逐字节一致。
"""
import argparse
import json
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context
from pathlib import Path

if os.environ.get('PYTHONHASHSEED') != '0':          # FBX 的对象编号来自 hash(str)
    os.environ['PYTHONHASHSEED'] = '0'
    os.execv(sys.executable, [sys.executable] + sys.argv)
for k in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS'):
    os.environ.setdefault(k, '1')

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
OUT = REPO / 'game/Assets/SystemPrompt/Resources/World/gear'
CACHE = Path(os.environ.get('GEAR_CACHE', '/tmp/gear_cache'))
sys.path.insert(0, str(HERE))
FAMS = ['phone', 'ladle', 'chain', 'book', 'plug', 'wear']


def modules(names):
    import importlib
    out = {}
    for f in names:
        if (HERE / f'gearlib/{f}.py').exists():
            out[f] = importlib.import_module(f'gearlib.{f}')
    return out


def make_family(args):
    """一个系列：画图集 → 建模（只到三角面数组）。色卡在建模时按需登记，所以图集最后存。"""
    fam, fast = args
    import bpy  # noqa: F401  先进 bpy 才有 mathutils
    from gearlib.mesh import gather
    from gearlib.paint import Atlas
    mod = modules([fam])[fam]
    t0 = time.time()
    A = Atlas(mod.TEX, *mod.SIZE, mod.LAYOUT, getattr(mod, 'SW_ROWS', 4))
    mod.paint_atlas(A)
    jobs = [(iid, gather(fn(A)), getattr(mod, 'AO', {}).get(iid, {}), getattr(mod, 'PIVOT', {}).get(iid, {})) for iid, fn in mod.ITEMS.items()]
    A.save(OUT / 'tex' / mod.TEX, fast)
    return fam, jobs, f'图集缩放 {A.fit:.2f}，{time.time() - t0:.1f}s'


def make_item(job):
    """一件：烤顶点色 → 导出 FBX → 回导 → 存数组。"""
    import bpy  # noqa: F401
    import pickle
    from gearlib import bl
    from gearlib.mesh import bake
    iid, g, kw, piv = job
    arr = bake(iid, g, **kw)
    for k, a in arr.items():
        if k in piv:
            a['pivot'] = piv[k]
    bl.reset()
    root, obs = bl.build_item(iid, arr)
    path = OUT / f'{iid}.fbx'
    bl.export(path, root, obs)
    back, facts = bl.reimport(path)
    with open(CACHE / f'{iid}.pkl', 'wb') as f:
        pickle.dump(dict(arr=arr, back=back, facts=facts, info=g['info']), f)
    return iid, sum(len(a['T']) for a in back.values())


def materials():
    m, look = {}, {}
    for mod in modules(FAMS).values():
        m.update(mod.MATS)
        look.update(mod.LOOK)
    return m, look


def pool(n=4):
    return ProcessPoolExecutor(n, mp_context=get_context('spawn'))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--fam', default='')
    ap.add_argument('--only', default='')
    ap.add_argument('--stage', default='model,icons,preview,blend,check')
    ap.add_argument('--shots', default='', help='只出某几张预览：' + ' '.join(['catalog icons group_* scale night white']))
    ap.add_argument('--fast', action='store_true', help='图标和预览用低采样，迭代时看')
    a = ap.parse_args()
    fams = [f for f in (a.fam.split(',') if a.fam else FAMS) if (HERE / f'gearlib/{f}.py').exists()]
    stages = a.stage.split(',')
    for d in (OUT / 'tex', OUT / 'icons', HERE / 'preview', CACHE):
        d.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    if 'model' in stages:
        with pool() as ex:
            jobs = []
            for fam, js, note in ex.map(make_family, [(f, a.fast) for f in fams]):
                print(f'[paint] {fam} {note}', flush=True)
                jobs += js
            jobs = [j for j in jobs if not a.only or j[0] in a.only.split(',')]
            print('[model] ' + ' '.join(f'{k}={v}' for k, v in ex.map(make_item, jobs)), f'{time.time() - t0:.1f}s', flush=True)
    import bpy  # noqa: F401
    mats, look = materials()
    (OUT / 'materials.json').write_text(json.dumps(mats, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    from gearlib import views, check
    check.catalog(OUT, CACHE, mats)
    ids = [i for f in fams for i in modules([f])[f].ITEMS]
    if a.only:
        ids = [i for i in ids if i in a.only.split(',')]
    if 'icons' in stages:
        with pool() as ex:
            list(ex.map(views.icon, [(i, str(OUT), str(CACHE), look, a.fast) for i in ids]))
        print(f'[icons] {len(ids)} 张，累计 {time.time() - t0:.1f}s', flush=True)
    if 'preview' in stages:
        shots = [n for n in views.PREVIEWS if not a.shots or n in a.shots.split(',')]
        have = [i for i in views.NAMES if (CACHE / f'{i}.pkl').exists()]
        with pool() as ex:
            need = [j for j in views.thumb_jobs(have, str(OUT), str(CACHE), look, a.fast) if (j[1] in ('front', 'side', 'back') and 'catalog' in shots) or j[1] in shots]
            f = [ex.submit(views.preview, (n, str(OUT), str(CACHE), str(HERE / 'preview'), look, a.fast)) for n in shots if n not in ('catalog', 'night', 'white')]
            list(ex.map(views.thumb, need, chunksize=4))
            f += [ex.submit(views.preview, (n, str(OUT), str(CACHE), str(HERE / 'preview'), look, a.fast)) for n in shots if n in ('catalog', 'night', 'white')]
            [q.result() for q in f]
        print(f'[preview] {len(shots)} 张，累计 {time.time() - t0:.1f}s', flush=True)
    if 'blend' in stages:
        check.blend(HERE / 'gear.blend', OUT, CACHE, mats, fams)
        print(f'[blend] {(HERE / "gear.blend").stat().st_size / 2 ** 20:.1f} MB，累计 {time.time() - t0:.1f}s', flush=True)
    if 'check' in stages:
        check.run(HERE, OUT, CACHE, mats, look)
    print(f'[done] {time.time() - t0:.1f}s', flush=True)


if __name__ == '__main__':
    main()
