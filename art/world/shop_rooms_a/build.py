"""从零重建 shop_rooms_a 的全部产物：贴图、五间房的 FBX/碰撞/json、materials.json、.blend、预览、报告。

  PY=装了 bpy 的 python
  $PY build.py                    全部重做（约 3 分钟），最后跑验收并写 report.json
  $PY build.py --rooms bookshop   只重做一间
  $PY build.py --quick            只出模型和贴图，不渲预览、不验收

随机种子写死在各房间脚本里；子进程统一带 PYTHONHASHSEED=0，重跑的 FBX、json、贴图逐字节一致。
"""
import argparse
import json
import os
import subprocess
import sys
import tempfile
import time
from collections import OrderedDict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
ROOMS = ('conbini', 'bookshop', 'phone_shop', 'homeware', 'accessory')
NOISE = ('Fra:', 'Saved:', ' Time:', 'Read blend', 'Info:')


def sh(args, env, log):
    p = subprocess.run([sys.executable, *map(str, args)], cwd=HERE, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    txt = '\n'.join(s for s in p.stdout.splitlines() if s.strip() and not s.startswith(NOISE) and 'render  ' not in s)
    log.write_text(p.stdout)
    print(txt[-3000:], flush=True)
    if p.returncode:
        raise SystemExit(f'失败：{args[0]} {args[1] if len(args) > 1 else ""}，日志 {log}')


def shared_textures():
    from kit.paint import draw_palette, sky_board, tile_squares
    from kit.room import TEX
    TEX.mkdir(parents=True, exist_ok=True)
    draw_palette(TEX / 'shop_pal.png')
    sky_board(TEX / 'shop_sky.png')
    tile_squares(TEX / 'shop_pave.png', ['#EDE9E6', '#E6E1E2', '#F3EFEA'], 3, 512, '#CFC8CF', 3, r=3)


def write_materials(work):
    from kit.room import OUT
    from kit.room import write_materials as wm
    M = OrderedDict()
    for r in ROOMS:
        f = work / f'{r}.stats.json'
        if f.exists():
            M.update(json.loads(f.read_text(), object_pairs_hook=OrderedDict)['materials'])
        else:                                     # 只重做一间时，其余沿用现有的
            M.update((k, v) for k, v in json.loads((OUT / 'materials.json').read_text(), object_pairs_hook=OrderedDict).items() if k.startswith(f'M_{r}_'))
    wm(M)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--rooms', default=','.join(ROOMS))
    ap.add_argument('--work', default='', help='中间文件目录，默认用临时目录')
    ap.add_argument('--quick', action='store_true')
    ap.add_argument('--jobs', type=int, default=min(4, os.cpu_count() or 1))
    a = ap.parse_args()
    t0 = time.time()
    rooms = [r for r in a.rooms.split(',') if r]
    env = {**os.environ, 'PYTHONHASHSEED': '0'}
    tmp = None if a.work else tempfile.TemporaryDirectory(prefix='shop_rooms_')
    work = Path(a.work or tmp.name)
    work.mkdir(parents=True, exist_ok=True)
    shared_textures()
    with ThreadPoolExecutor(a.jobs) as ex:
        list(ex.map(lambda r: sh(['kit/run.py', r, '--work', work, '--tex', '--export'], env, work / f'{r}.log'), rooms))
    write_materials(work)
    print(f'模型完成 {time.time() - t0:.0f}s', flush=True)
    if a.quick:
        return
    jobs = [lambda: sh(['kit/assemble.py', '--work', work], env, work / 'assemble.log')] if len(rooms) == len(ROOMS) else []
    jobs += [lambda r=r: sh(['kit/run.py', r, '--work', work, '--final', '--threads', '2'], env, work / f'{r}.final.log') for r in rooms]
    with ThreadPoolExecutor(max(1, a.jobs - 1)) as ex:
        list(ex.map(lambda f: f(), jobs))
    print(f'预览完成 {time.time() - t0:.0f}s', flush=True)
    sh(['kit/check.py', '--work', work], env, work / 'check.log')
    print(f'全部完成 {time.time() - t0:.0f}s', flush=True)


if __name__ == '__main__':
    main()
