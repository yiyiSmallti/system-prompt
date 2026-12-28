"""从零重建 home_rooms 的全部产物。

    python build.py                  全部：贴图 → 模型 → 导出 → 验收 → 预览
    python build.py tex|room|pack|check|shots [参数]   只跑其中一步（调试用）
    python build.py rebuild          在全新的临时目录里从零再跑一遍，和现有产物逐字节比，结果写进 report.json

每一步在自己的子进程里跑，互不依赖的并行。中间文件放临时目录（环境变量 HOME_ROOMS_WORK 可以改）。
"""
import os
import sys

if os.environ.get('PYTHONHASHSEED') != '0':          # 哈希种子固定，产物才能逐字节一致
    os.environ['PYTHONHASHSEED'] = '0'
    os.execv(sys.executable, [sys.executable] + sys.argv)

import hashlib
import json
import pickle
import shutil
import subprocess
import tempfile
import time
from pathlib import Path

BASE = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE))
sys.dont_write_bytecode = True
WORK = Path(os.environ.get('HOME_ROOMS_WORK') or Path(tempfile.gettempdir()) / 'home_rooms_work')
TEX = WORK / 'tex'
ROOMS = ('player_home', 'train_inside')
TEXES = ('home', 'surf', 'wood', 'floor', 'screen', 'city', 'ads', 'train', 'window_scroll')


def step_tex(name):
    import tex_home as H
    TEX.mkdir(parents=True, exist_ok=True)
    p = TEX / (name + '.png')
    if name in ('ads', 'train', 'window_scroll'):
        import tex_train as T
        getattr(T, 'build_' + name)(p)
    elif name == 'city':
        (WORK / 'wins.json').write_text(json.dumps(H.build_city(p)))
    else:
        getattr(H, 'build_' + name)(p)
    import paint
    (WORK / ('used_%s.json' % name)).write_text(json.dumps({k: ''.join(sorted(v)) for k, v in paint.USED.items()}, ensure_ascii=False))


def step_room(key):
    import bpy  # noqa: F401  mathutils 要先有它
    import out
    from mats import SOFT
    wins = json.loads((WORK / 'wins.json').read_text())
    mod = __import__({'player_home': 'home', 'train_inside': 'train'}[key])
    room = mod.make(wins)
    data, cols, pts = out.finish(room, SOFT, getattr(mod, 'SKIP', ()), mod.eyes())
    with open(WORK / (key + '.pkl'), 'wb') as f:
        pickle.dump(dict(key=key, name=room.name, data=data, cols=cols, lay=room.layout(), cut=room.cut), f, 4)
    print(key, '面数', sum(len(d['T']) for d in data.values()), '碰撞', sum(len(d['T']) for d in cols.values()), '删掉看不见的', sum(room.cut.values()), 'AO 点', pts)


def load(key):
    with open(WORK / (key + '.pkl'), 'rb') as f:
        return pickle.load(f)


def step_pack():
    import pack
    pack.run([load(k) for k in ROOMS], WORK)


def make():
    run(*[('tex', n) for n in TEXES[:4]])
    run(*[('tex', n) for n in TEXES[4:8]])
    run(('tex', TEXES[8]))
    for k in ROOMS:                                  # 每间自己就会用满四个核
        run(('room', k))
    run(('pack',))


def hashes(d):
    return {p.relative_to(d).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(d.rglob('*')) if p.is_file() and p.suffix != '.meta'}


def rebuild():
    from out import OUT
    tmp = WORK.with_name(WORK.name + '_rebuild')     # 只会是上次自己留下的
    shutil.rmtree(tmp, ignore_errors=True)
    t = time.time()
    subprocess.check_call([sys.executable, str(BASE / 'build.py'), 'make'], env=dict(os.environ, HOME_ROOMS_WORK=str(tmp / 'work'), HOME_ROOMS_OUT=str(tmp / 'out')))
    a, b = hashes(OUT), hashes(tmp / 'out')
    diff = sorted(k for k in a.keys() | b.keys() if a.get(k) != b.get(k))
    rep = json.loads((BASE / 'report.json').read_text())
    rep['rebuild'] = dict(identical=not diff, different=diff, seconds=round(time.time() - t), files=b)
    (BASE / 'report.json').write_text(json.dumps(rep, ensure_ascii=False, indent=1) + '\n')
    shutil.rmtree(tmp)
    print('从零重跑', '逐字节一致' if not diff else '不一致：%s' % diff, len(b), '个文件')
    if diff:
        raise SystemExit(1)


def run(*jobs):
    """并行跑几步，任何一步失败就停"""
    t = time.time()
    ps = [(j, subprocess.Popen([sys.executable, str(BASE / 'build.py'), *j])) for j in jobs]
    bad = [' '.join(j) for j, p in ps if p.wait()]
    print('--', ' / '.join(' '.join(j) for j in jobs), '%.1f 秒' % (time.time() - t), flush=True)
    if bad:
        raise SystemExit('失败：' + '，'.join(bad))


def main(a):
    if a and a[0] == 'tex':
        for n in a[1:] or TEXES:
            step_tex(n)
    elif a and a[0] == 'room':
        for k in a[1:] or ROOMS:
            step_room(k)
    elif a and a[0] == 'pack':
        step_pack()
    elif a and a[0] == 'check':
        import check
        check.run(a[1:])
    elif a and a[0] == 'shots':
        import shots
        shots.run(a[1:])
    elif a and a[0] == 'make':
        make()
    elif a and a[0] == 'rebuild':
        rebuild()
    elif a:
        raise SystemExit(__doc__)
    else:
        make()
        run(('check',))
        run(('shots', 'final'))


if __name__ == '__main__':
    main(sys.argv[1:])
