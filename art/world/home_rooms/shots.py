"""预览渲染。

    python build.py shots round <房间> [镜头名...]   自查用：小图拼成一张联系表，放临时目录
    python build.py shots final                      最终预览，写进 preview/

坐标是 Blender 的（x 东、y 北、z 上）。人眼高度 1.6 米，玄关以外的屋里地面是 0.12。
"""
import math
import os
import sys
from pathlib import Path

E = 1.72                                             # 屋里人眼：地面 .12 + 1.6
# 名字: (模式, 眼睛, 看向, 视角, 夜里亮的灯)
HOME = {
    'door': ('day', (-.75, -1.38, 1.6), (.35, .3, 1.12), 72, ()),
    'genkan': ('day', (-.35, 2.9, E), (.55, .2, .55), 62, ()),
    'leave': ('day', (.10, 2.6, E), (-.05, -1.4, 1.2), 62, ()),
    'leave2': ('day', (.95, -1.30, 1.6), (-.35, .30, 1.05), 72, ()),
    'porch': ('day', (.0, -.25, 1.6), (.0, -9, .9), 74, ()),
    'porch2': ('day', (1.2, -.35, 1.6), (-6, -5.5, 1.2), 70, ()),
    'hall': ('day', (.30, 1.75, E), (-.15, 6.5, 1.25), 60, ()),
    'kitchen': ('day', (.35, 7.9, E), (-3.2, 6.2, .95), 58, ()),
    'dining': ('day', (.6, 7.4, E), (-2.6, 10.2, .95), 58, ()),
    'living': ('day', (-.6, 8.9, E), (2.7, 6.2, .85), 60, ()),
    'sofa': ('day', (.4, 5.9, E), (2.6, 9.8, .9), 60, ()),
    'room': ('day', (.24, 11.30, E), (-.10, 15.2, 1.20), 66, ()),
    'desk': ('day', (-.75, 13.0, E), (1.9, 14.35, .98), 58, ()),
    'bed': ('day', (1.25, 12.4, E), (-1.75, 14.7, .85), 60, ()),
    'back': ('day', (.35, 15.55, E), (.3, 11.4, 1.05), 66, ()),
    'balcony': ('day', (1.95, 16.55, 1.7), (-.55, 18.5, 1.32), 64, ()),
    'balcony2': ('day', (.45, 14.7, E), (.25, 18.5, 1.42), 60, ()),
    'top': ('top', (.1, 8.1, 26), (.1, 8.1, 0), 11.6, ()),
    'clay': ('clay', (.24, 11.30, E), (-.10, 15.2, 1.20), 66, ()),
    'n_desk': ('night', (-.75, 13.0, E), (1.9, 14.5, .98), 58, ('desk',)),
    'n_room': ('night', (.24, 11.30, E), (-.10, 15.2, 1.20), 66, ('desk', 'bed')),
    'n_ldk': ('night', (-.6, 8.9, E), (2.7, 6.2, .85), 60, ('living', 'dining')),
}
TRAIN = {
    'aisle': ('day', (-8.6, 1.42, 1.6), (6.0, 1.62, 1.18), 58, ()),
    'enter': ('day', (.0, -.75, 1.6), (.2, 3.0, 1.25), 62, ()),
    'bench': ('day', (.9, .75, 1.6), (4.2, 2.8, .95), 60, ()),
    'window': ('day', (3.2, 1.0, 1.35), (3.4, 3.4, 1.32), 62, ()),
    'doors': ('day', (-1.5, 1.0, 1.6), (.45, 3.0, 1.45), 60, ()),
    'end': ('day', (6.2, 1.5, 1.6), (10.0, 1.5, 1.2), 64, ()),
    'priority': ('day', (-6.2, 1.9, 1.6), (-9.6, .4, .9), 62, ()),
    'ads': ('day', (-4.5, 1.25, 1.5), (-.6, 1.60, 1.93), 62, ()),
    'rack': ('day', (-1.15, 1.95, 1.6), (-2.65, .15, 1.86), 58, ()),
    'rack2': ('day', (3.9, 1.2, 1.6), (2.6, 2.95, 1.80), 62, ()),
    'plat': ('day', (-1.55, -1.18, 1.6), (.55, .10, 1.12), 70, ()),
    'out': ('day', (.35, 1.9, 1.6), (-.05, -1.4, 1.10), 62, ()),
    'c_seat': ('day', (3.0, 1.35, 1.2), (3.72, 2.72, .62), 50, ()),
    'c_strap': ('day', (1.95, 1.45, 1.62), (1.6, 2.6, 1.86), 50, ()),
    'c_wing': ('day', (.30, 1.75, 1.35), (1.10, 2.72, 1.02), 52, ()),
    'c_door': ('day', (.05, 1.5, 1.35), (.12, 2.97, 1.12), 54, ()),
    'c_whale': ('day', (-1.62, 1.42, 1.6), (-1.755, .3, 1.96), 46, ()),
    'c_umb': ('day', (7.0, 1.3, 1.45), (7.80, 2.55, .72), 52, ()),
    'c_ext': ('day', (8.9, 1.35, 1.45), (10.0, .30, .55), 52, ()),
    'plat2': ('day', (1.72, -1.22, 1.6), (-1.25, .15, 1.40), 72, ()),
    'top': ('top', (0, 1.5, 20), (0, 1.5, 0), 12.0, ()),
    'top_w': ('top', (-5.1, .75, 20), (-5.1, .75, 0), 5.9, ()),
    'top_e': ('top', (5.1, .75, 20), (5.1, .75, 0), 5.9, ()),
    'clay': ('clay', (-8.6, 1.42, 1.6), (6.0, 1.62, 1.18), 58, ()),
    'n_aisle': ('night', (-8.6, 1.42, 1.6), (6.0, 1.62, 1.18), 58, ('car_1', 'car_2', 'car_3', 'car_4', 'car_5')),
}
VIEWS = {'player_home': HOME, 'train_inside': TRAIN}


OPEN = dict.fromkeys(('enter', 'out'), ('A_door_s1_l', 'A_door_s1_r'))      # 这些镜头先把门打开
OPEN.update(leave=('A_door_front',), leave2=('A_door_front',), porch=('A_door_front',), balcony2=('A_window_slide',))


def render(key, names, out, size=(960, 540), samples=10):
    """一个进程渲一间房的若干镜头"""
    import bpy
    import build
    import view
    from mats import MATS
    from out import build_scene
    d = build.load(key)
    lamps = {q['id']: q for q in d['lay']['lamps'] if 'id' in q}
    bpy.ops.wm.read_factory_settings(use_empty=True)
    names = sorted(names, key=lambda n: VIEWS[key][n][0])
    used = sorted({m for q in d['data'].values() for m in q['names']})
    mats, cur, cam = {}, None, None
    for n in names:
        mode, eye, to, fov, on = VIEWS[key][n]
        sig = (mode, on)
        if sig != cur:
            pts = []
            for i in on:
                q = lamps[i]
                p = q['pos']
                c = q['color'].lstrip('#')
                pts.append(((p[0], p[2], p[1]), tuple(int(c[k:k + 2], 16) / 255 * q.get('gain', 1.25) for k in (0, 2, 4)), q['range']))
            lit = {q['mat'] for i, q in lamps.items() if i in on and 'mat' in q}
            new = {m: view.material(m, build.TEX, {'top': 'day'}.get(mode, mode), pts, True, lit) for m in used}
            if cur is None:
                build_scene([(key, d['data'], {})], new)
                cam = view.setup(*size, samples)
            else:
                for o in bpy.data.objects:
                    if o.type == 'MESH':
                        for i, m in enumerate(o.data.materials):
                            o.data.materials[i] = new[m.name.split('.')[0]]
            for m in used:
                new[m]['src'] = m
            mats, cur = new, sig
        for o in bpy.data.objects:
            if o.name == 'Ceiling' or o.name == 'V_0_1' or o.name.startswith('B_'):
                o.hide_render = mode == 'top'
        for q in d['lay']['movers']:
            if q['on'] != 'loop' and q['object'] in bpy.data.objects:
                k = q['amount'] if q['object'] in OPEN.get(n, ()) else 0
                p, a, o = d['data'][q['object']]['pivot'], q['axis'], bpy.data.objects[q['object']]
                if q['kind'] == 'slide':
                    o.location = (p[0] + a[0] * k, p[1] + a[2] * k, p[2] + a[1] * k)
                else:                                # Unity 左手系，正角度在 Blender 里是反着转
                    o.rotation_mode, o.rotation_axis_angle = 'AXIS_ANGLE', (math.radians(-k), a[0], a[2], a[1])
        if mode == 'top':
            view.ortho(cam, eye, to, fov)
            cam.rotation_euler = (0, 0, 1.5707963 if key == 'player_home' else 0)
        else:
            view.aim(cam, eye, to, fov)
        view.shoot(Path(out) / ('%s_%s.png' % (key, n)))
    return


def run(a):
    import build
    if a and a[0] == '_one':                         # 子进程入口：房间 输出目录 宽 高 采样 镜头...
        render(a[1], a[6:], a[2], (int(a[3]), int(a[4])), int(a[5]))
        return
    if a and a[0] == 'round':
        key = a[1]
        names = a[2:] or [n for n, v in VIEWS[key].items() if v[0] == 'day']
        out = build.WORK / 'round'
        out.mkdir(exist_ok=True)
        jobs(key, names, out, (960, 540), 10)
        import view
        print(view.sheet_of([out / ('%s_%s.png' % (key, n)) for n in names], build.WORK / ('sheet_%s.jpg' % key), 3 if len(names) > 4 else 2, 960 if len(names) < 7 else 880, names))
        return
    final()


def jobs(key, names, out, size, samples, k=2):
    import subprocess
    B = Path(__file__).resolve().parent / 'build.py'
    parts = [names[i::k] for i in range(k)]
    ps = [subprocess.Popen([sys.executable, str(B), 'shots', '_one', key, str(out), str(size[0]), str(size[1]), str(samples), *p], stdout=subprocess.DEVNULL) for p in parts if p]
    if any([p.wait() for p in ps]):
        raise SystemExit('渲染失败')


FINAL = {                                            # 房间: {镜头: 文件名}
    'player_home': dict(room='day_1_room', desk='day_2_desk', back='day_3_room_back', hall='day_4_hall', dining='day_5_dining', kitchen='day_6_kitchen',
                        living='day_7_living', balcony='day_8_balcony', n_desk='night_1_desk', n_room='night_2_room', top='top', clay='clay'),
    'train_inside': dict(aisle='day_1_aisle', bench='day_2_bench', doors='day_3_doors', end='day_4_end', n_aisle='night_1_aisle', top_w='top_west', top_e='top_east', clay='clay'),
}


def final():
    import shutil

    import build
    from PIL import Image
    tmp, out = build.WORK / 'final', build.BASE / 'preview'
    shutil.rmtree(tmp, ignore_errors=True)
    tmp.mkdir(parents=True)
    out.mkdir(exist_ok=True)
    for p in out.glob('*.jpg'):
        p.unlink()
    for key, q in FINAL.items():
        jobs(key, list(q), tmp, (1600, 900), 14)
        for n, f in q.items():
            Image.open(tmp / ('%s_%s.png' % (key, n))).convert('RGB').save(out / ('%s_%s.jpg' % (key, f)), quality=88, optimize=True, subsampling=0)
    print('最终预览', len(list(out.glob('*.jpg'))), '张', sum(p.stat().st_size for p in out.glob('*.jpg')) // 1024, 'KB')
