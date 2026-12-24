# -*- coding: utf-8 -*-
"""终稿预览：白天人眼高度 8 张、夜景 2 张、俯视 1 张、白模 1 张。

    python preview.py              全部，结果在 preview/
    python preview.py --only night_plaza,day_gate --res 960x540 --samples 6 --to /tmp/x
从 shopping.blend 打开成品来渲；公共道具用同尺寸的占位体代替。
"""
import argparse
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
KEY = 'shopping'
E = 1.72                                                      # 地面 0.12 加人眼 1.6
SHOTS = [
    ('day_1_gate', 'day', (.8, 88.5, E), (.0, 66, 5.7), 25),
    ('day_2_arcade', 'day', (-1.5, 60.5, E), (.7, 30, 4.3), 21),
    ('day_3_plaza_screen', 'day', (10.2, -2.6, E), (-7.4, 9.6, 6.3), 19),
    ('day_4_pixel_land', 'day', (1.2, -12.2, E), (8.6, 9.0, 5.4), 19),
    ('day_5_wardrobe', 'day', (-2.4, 9.4, E), (-9.4, -8.6, 4.2), 20),
    ('day_6_south_street', 'day', (-2.6, -17.5, E), (2.4, -44, 4.6), 21),
    ('day_7_cross_street', 'day', (26.5, -1.9, E), (50, 2.4, 4.6), 21),
    ('day_8_cat_alley', 'day', (-34.0, -49.0, E), (-34.7, -56, 1.5), 22),
    ('night_1_plaza', 'night', (4.6, -11.9, E), (-.6, 11, 5.9), 17),
    ('night_2_arcade', 'night', (1.7, 16.6, E), (-.7, 45, 4.4), 21),
    ('top', 'day', (-30, -126, 120), (0, -16, 0), 22.5),
    ('white', 'white', (10.2, -2.6, E), (-7.4, 9.6, 6.3), 19),
]


def render(names, root, to, res, samples):
    import bpy
    sys.path.insert(0, str(HERE))
    sys.dont_write_bytecode = True
    import shots
    res_dir = root / 'game/Assets/SystemPrompt/Resources/World' / KEY
    mats = json.loads((res_dir / 'materials.json').read_text(encoding='utf-8'))
    L = json.loads((res_dir / 'layout.json').read_text(encoding='utf-8'))
    lamps = [((q['pos'][0], q['pos'][2], q['pos'][1]), q['color'], q['range'], q['kind']) for q in L['lamps']]
    bpy.ops.wm.open_mainfile(filepath=str(root / 'art/world' / KEY / f'{KEY}.blend'), load_ui=False)
    for mode in ('day', 'night', 'white'):
        v = [(n, *q) for n, m, *q in SHOTS if n in names and m == mode]
        if v:
            shots.setup(mats, res_dir / 'tex', mode == 'night', mode == 'white', lamps, res, samples)
            shots.proxies(L['props'], mode == 'night')
            with tempfile.TemporaryDirectory() as tmp:          # 两个进程各用各的临时目录，免得帧文件互相盖掉
                shots.batch(v, Path(tmp), lamps, mode == 'night')
                for p in Path(tmp).glob('*.jpg'):
                    shutil.copy(p, to / p.name)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--root', type=Path, default=HERE.parents[2])
    ap.add_argument('--only')
    ap.add_argument('--res', default='1280x720')
    ap.add_argument('--samples', type=int, default=10)
    ap.add_argument('--to', type=Path)
    ap.add_argument('--worker', action='store_true')
    a = ap.parse_args()
    to = a.to or a.root / 'art/world' / KEY / 'preview'
    to.mkdir(parents=True, exist_ok=True)
    names = a.only.split(',') if a.only else [s[0] for s in SHOTS]
    res = tuple(int(q) for q in a.res.split('x'))
    if a.worker or len(names) < 3:
        return render(names, a.root, to, res, a.samples)
    # 分两个进程各渲一半
    ps = [subprocess.Popen([sys.executable, __file__, '--worker', '--root', str(a.root), '--to', str(to), '--res', a.res, '--samples', str(a.samples), '--only', ','.join(names[i::2])]) for i in (0, 1)]
    if any(p.wait() for p in ps):
        raise SystemExit('预览渲染失败')


if __name__ == '__main__':
    main()
