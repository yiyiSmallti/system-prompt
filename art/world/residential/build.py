"""一条命令从零重建坡上住宅区的全部产物。

python build.py                 贴图 → 建模导出 → 验收 → 再从零重跑一遍比对 → 预览图
python build.py --no-preview    不出预览图
python build.py --no-verify     不做第二遍重跑
python build.py --preview-only  只重出预览图

Python 3.13，pip install bpy==5.2.3 numpy pillow OpenEXR；系统字体要有 fonts-noto-cjk。随机数全部由固定种子和坐标哈希来。
"""
import hashlib, json, os, shutil, subprocess, sys, tempfile, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE.parents[2] / 'game/Assets/SystemPrompt/Resources/World/residential'
ENV = dict(os.environ, PYTHONHASHSEED='0', PYTHONDONTWRITEBYTECODE='1')      # FBX 里的编号来自字符串哈希，要固定
DAY = dict(day_01_east_gate='gate', day_02_apartment='apt', day_03_home_door='door', day_04_grand_steps='axis', day_05_lookout='view', day_06_park='park2', day_07_laundry='laundry', day_08_cat_path='path')
NIGHT = dict(night_01_street='nstreet', night_02_plaza='nplaza')


def run(*a, quiet=True, wait=True):
    p = subprocess.Popen([sys.executable, *map(str, a)], env=ENV, stdout=subprocess.PIPE if quiet else None, stderr=subprocess.STDOUT if quiet else None, text=True)
    return done(p) if wait else p


def done(p):
    t = p.communicate()[0] or ''
    if p.returncode:
        print(t[-3000:])
        raise SystemExit('失败：%s' % p.args[1:4])
    return t


def make(out, blend, tmp):
    """画贴图、建模、导出到 out。"""
    (tmp / 'tex').mkdir(parents=True, exist_ok=True)
    (out / 'tex').mkdir(parents=True, exist_ok=True)
    run(HERE / 'paint.py', tmp / 'tex')
    for f in (tmp / 'tex').glob('*.png'):
        shutil.copyfile(f, out / 'tex' / f.name)
    ENV['REG'] = str(tmp / 'tex' / 'reg.json')
    return run(HERE / 'export.py', out, blend, tmp / 'expect.json', wait=False)


def digest(d):
    return {str(f.relative_to(d)): hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted(d.rglob('*')) if f.suffix in ('.fbx', '.json', '.png')}


def previews(tmp):
    """白天、夜里、白模三个场景同时搭，再分进程出图。"""
    pv = HERE / 'preview'
    pv.mkdir(exist_ok=True)
    tex = tmp / 'tex'
    ps = [run(HERE / 'shots.py', 'stage', tex, tmp / m / 'scene.blend', *([m] if m != 'day' else []), wait=False) for m in ('day', 'night', 'white') if (tmp / m).mkdir(exist_ok=True) or True]
    for p in ps:
        done(p)
    jobs = []
    names = list(DAY.items())
    for g in (names[0:3], names[3:6], names[6:8]):
        jobs.append(('day', g))
    jobs += [('night', list(NIGHT.items())), ('day', [('top_aerial', 'aerial')]), ('white', [('clay_aerial', 'clay')])]
    keep = set()
    for i in range(0, len(jobs), 3):
        ps = [run(HERE / 'shots.py', 'view', tmp / m / 'scene.blend', pv, ','.join('%s=%s' % q for q in g), 1280, 720, 9, 'jpg', wait=False) for m, g in jobs[i:i + 3]]
        for p in ps:
            done(p)
        keep |= {n + '.jpg' for _, g in jobs[i:i + 3] for n, _ in g}
    assert all((pv / n).exists() for n in keep)
    for f in pv.glob('*.jpg'):                                # 改过名的旧图不留
        if f.name not in keep:
            f.unlink()


def main(a):
    t0 = time.time()
    step = lambda s: print('[%4.0f 秒] %s' % (time.time() - t0, s), flush=True)
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        if '--preview-only' in a:
            (td / 'tex').mkdir()
            run(HERE / 'paint.py', td / 'tex')
            previews(td)
            return step('预览完成')
        step('贴图、建模、导出')
        print(''.join(l + '\n' for l in done(make(OUT, HERE / 'residential.blend', td / 'a')).split('\n') if ' 面 ' in l or 'blend ' in l), end='')
        step('验收')
        print(run(HERE / 'check.py', OUT, td / 'a/expect.json', HERE / 'report.json'), end='')
        if '--no-verify' not in a:
            step('从零再跑一遍')
            done(make(td / 'out2', '-', td / 'b'))
            x, y = digest(OUT), digest(td / 'out2')
            diff = sorted(k for k in set(x) | set(y) if x.get(k) != y.get(k))
            r = json.load(open(HERE / 'report.json'))
            r['rebuild'] = dict(ok=not diff, files=len(x), different=diff)
            r['ok'] = bool(r['ok'] and not diff)
            json.dump(r, open(HERE / 'report.json', 'w'), ensure_ascii=False, indent=1)
            print('  两次产物', '逐字节一致' if not diff else '不一致：%s' % diff)
        if '--no-preview' not in a:
            step('预览图')
            previews(td / 'a')
        step('完成')


if __name__ == '__main__':
    main(sys.argv[1:])
