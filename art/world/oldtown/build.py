"""老街夜市：一条命令从零重建全部产物。

    python build.py                 贴图 → 建模 → 导出 → 验收 → 预览
    python build.py --only fbx check  只跑其中几步（tex model fbx check shots）
    python build.py --out DIR       产物写到别处（重跑比对用）

依赖：Python 3.13、bpy==5.2.3、numpy、scipy、pillow、fonttools。随机种子全部固定。
"""
import argparse, os, subprocess, sys, tempfile, time
from pathlib import Path

HERE = Path(__file__).resolve().parent; REPO = HERE.parents[2]; STEPS = ('tex', 'model', 'fbx', 'check', 'shots')


def paths(out):
    art = Path(out) / 'art' if out else HERE; game = Path(out) / 'game' if out else REPO / 'game/Assets/SystemPrompt/Resources/World/oldtown'; work = Path(out) / 'work' if out else Path(tempfile.gettempdir()) / 'oldtown_work'
    [p.mkdir(parents=True, exist_ok=True) for p in (art / 'preview', game / 'tex', work)]; return art, game, work


def step(name, art, game, work, args):
    if name == 'tex': import mat; mat.build(game / 'tex', work / 'uv.json')
    elif name == 'model': import model; model.run(work / 'uv.json', str(game / 'tex'), work / 'model.pkl', args.fast)
    elif name == 'fbx': import pickle, bpy, mat, export; mat.load(work / 'uv.json'); export.run(pickle.load(open(work / 'model.pkl', 'rb')), str(art), str(game))
    elif name == 'check': import check; check.run(str(art), str(game), args.twin)
    elif name == 'shots': import shots; shots.run(str(work), str(game / 'tex'), str(art / 'preview'), args.shot)


if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('--only', nargs='*', default=STEPS); ap.add_argument('--out'); ap.add_argument('--fast', action='store_true', help='跳过剔除和遮蔽（试跑）'); ap.add_argument('--twin', help='另一次重跑的 --out 目录，逐文件比对'); ap.add_argument('--shot', nargs='*'); ap.add_argument('--inner', action='store_true'); args = ap.parse_args(); art, game, work = paths(args.out)
    if args.inner: step(args.only[0], art, game, work, args); sys.stdout.flush(); os._exit(0)
    env = dict(os.environ, PYTHONHASHSEED='0')              # FBX 里的对象编号取自字符串散列，得固定
    for s in [s for s in STEPS if s in args.only]:
        t = time.time(); print(f'—— {s}', flush=True); cmd = [sys.executable, __file__, '--inner', '--only', s] + (['--out', args.out] if args.out else []) + (['--fast'] if args.fast else []) + (['--twin', args.twin] if args.twin else [])
        if s == 'shots':
            import shots; ps = [subprocess.Popen(cmd + ['--shot', *q], env=env) for q in shots.batches(args.shot)]; r = max(p.wait() for p in ps)
        else: r = subprocess.run(cmd, env=env).returncode
        print(f'—— {s} 用时 {time.time() - t:.0f} 秒', flush=True)
        if r: sys.exit(r)
