#!/usr/bin/env python3
"""key=gear：主角四人的武器、插件、外装。一条命令从零重建全部产物。

    python build.py                 贴图、模型、FBX、图标、预览、.blend、验收，全部重来
    python build.py --fam phone     只做某几个系列（逗号分隔）
    python build.py --stage model,icons   只跑某几步：model icons preview blend check
    python build.py --repeat        另找一个空目录从零再做一遍，逐文件对哈希，结果写进 report.json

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
OUT = Path(os.environ.get('GEAR_OUT', REPO / 'game/Assets/SystemPrompt/Resources/World/gear'))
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


def repeat():
    """从零再做一遍（模型、图标、预览），逐文件比哈希。"""
    import hashlib
    import shutil
    import subprocess
    tmp = CACHE / 'repeat'
    shutil.rmtree(tmp, ignore_errors=True)
    t0 = time.time()
    env = {k: v for k, v in os.environ.items() if k not in ('GEAR_OUT', 'GEAR_CACHE')}
    subprocess.run([sys.executable, str(HERE / 'build.py'), '--out', str(tmp), '--stage', 'model,icons,preview'], check=True, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    H = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
    pairs = [(OUT, tmp / 'world'), (HERE / 'preview', tmp / 'preview')]
    same, diff = 0, []
    for x, y in pairs:
        names = sorted({str(p.relative_to(r)) for r in (x, y) for p in r.rglob('*') if p.is_file() and p.suffix != '.meta'})
        for n in names:
            if (x / n).exists() and (y / n).exists() and H(x / n) == H(y / n):
                same += 1
            else:
                diff.append(n)
    rep = json.loads((HERE / 'report.json').read_text(encoding='utf-8'))
    rep['repeat'] = dict(same=same, different=diff, seconds=round(time.time() - t0))
    (HERE / 'report.json').write_text(json.dumps(rep, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    print(f'[repeat] 从零重跑 {time.time() - t0:.0f}s：{same} 个文件逐字节一致，{len(diff)} 个不同 {diff[:12]}', flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--fam', default='')
    ap.add_argument('--only', default='')
    ap.add_argument('--stage', default='model,icons,preview,blend,check')
    ap.add_argument('--shots', default='', help='只出某几张预览：' + ' '.join(['catalog icons group_* scale night white']))
    ap.add_argument('--fast', action='store_true', help='图标和预览用低采样，迭代时看')
    ap.add_argument('--out', default='', help='产物改写到别的目录（给 --repeat 用），仓库里的一个也不碰')
    ap.add_argument('--repeat', action='store_true')
    a = ap.parse_args()
    global OUT, CACHE
    if a.repeat:
        return repeat()
    if a.out:
        OUT, CACHE = Path(a.out) / 'world', Path(a.out) / 'cache'
        for q in ('OUT', 'CACHE'):                        # 子进程是重新导入本文件的，靠环境变量跟上
            os.environ['GEAR_' + q] = str(globals()[q])
    PREV = Path(a.out) / 'preview' if a.out else HERE / 'preview'
    fams = [f for f in (a.fam.split(',') if a.fam else FAMS) if (HERE / f'gearlib/{f}.py').exists()]
    stages = a.stage.split(',')
    for d in (OUT / 'tex', OUT / 'icons', PREV, CACHE):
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
            f = [ex.submit(views.preview, (n, str(OUT), str(CACHE), str(PREV), look, a.fast)) for n in shots if n not in ('catalog', 'night', 'white')]
            list(ex.map(views.thumb, need, chunksize=4))
            f += [ex.submit(views.preview, (n, str(OUT), str(CACHE), str(PREV), look, a.fast)) for n in shots if n in ('catalog', 'night', 'white')]
            [q.result() for q in f]
        print(f'[preview] {len(shots)} 张，累计 {time.time() - t0:.1f}s', flush=True)
    if 'blend' in stages:
        check.blend(HERE / 'gear.blend', OUT, CACHE, mats, fams)
        print(f'[blend] {(HERE / "gear.blend").stat().st_size / 2 ** 20:.1f} MB，累计 {time.time() - t0:.1f}s', flush=True)
    if 'check' in stages:
        check.run(HERE, OUT, CACHE, mats, look, ids if a.only or a.fam else None)
    print(f'[done] {time.time() - t0:.1f}s', flush=True)


if __name__ == '__main__':
    main()
