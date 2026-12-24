"""预览渲染：打开 sakura.blend，按 layout.json 摆道具替身，两段平涂出图。

    python preview.py                    终稿 12 张：8 白天、2 夜景、1 俯视、1 白模；另加 1 张照相馆橱窗特写
    python preview.py 名字…              只渲其中几张
    python preview.py --dev out.jpg 'ex,ey,ez>ax,ay,az@视角' …   开发用：任意机位拼成联系表（坐标为 Blender：x 东 y 北 z 上）
"""
import argparse
import json
import os
import subprocess
import sys
import time

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
RES = os.path.join(ROOT, 'game', 'Assets', 'SystemPrompt', 'Resources', 'World', 'sakura')

# 名字: (模式, 眼, 看向, 视角或正交宽)
SHOTS = {
    'day_1_arch': ('day', (0, -71.2, 1.6), (0, -40, 3.3), 58),
    'day_2_cafe': ('day', (-4.2, -70.4, 1.6), (-12.6, -63.6, 3.2), 66),
    'day_3_plaza': ('day', (-7.8, -9.6, 1.6), (.4, 1, 2.7), 58),
    'day_4_canal': ('day', (7.3, 33.0, 1.75), (10.6, 8, .7), 62),
    'day_5_bakery': ('day', (-7.9, 67.9, 1.55), (-11.7, 62.2, 2.75), 74),
    'day_6_park': ('day', (61.4, 41.4, 1.6), (46, 48.4, 1.5), 60),
    'day_7_hill': ('day', (46.6, -61.8, 1.7), (46.4, -46.5, 3.0), 60),
    'day_8_florist': ('day', (-8.8, -1.6, 1.6), (-19.4, 8.6, 2.6), 64),
    'night_1_arch': ('night', (.6, -56, 1.6), (-.4, -20, 3.2), 60),
    'night_2_canal': ('night', (13.7, 2.4, 1.9), (8.6, 26, .9), 64),
    'top': ('day', (0, 0, 120), (0, .001, 0), -262),
    'clay': ('clay', (-44, -98, 56), (2, -12, 0), 50),
    'detail_photo': ('day', (26.45, .7, 1.7), (26.45, 6.6, 1.72), 74),
}


def scene(art, res, mode, outside=True):
    import bpy
    import stage
    from atlas import MATERIALS, MAT_NAMES
    bpy.ops.wm.open_mainfile(filepath=f'{art}/sakura.blend')
    keep = [o for o in bpy.data.objects if o.name[:2] in ('V_', 'A_')]
    data = [(o.name, o.data, tuple(o.location), [m.name for m in o.data.materials]) for o in keep]
    for c in list(bpy.data.collections):
        bpy.data.collections.remove(c)
    night, clay = mode == 'night', mode == 'clay'
    sc = stage.setup()
    for m in list(bpy.data.materials):
        m.name = 'old_' + m.name
    mats = {n: stage.material(n, MATERIALS[n], res + '/tex', night, clay) for n in MAT_NAMES}
    tmp = os.path.join(os.environ.get('TMPDIR', '/tmp'), f'sakura_{os.getpid()}')
    os.makedirs(tmp, exist_ok=True)
    for n in ('M_Leaf', 'M_Blossom'):                          # 替身树的叶和花
        mats[n + '_tree'] = stage.material(n + '_tree', MATERIALS[n], res + '/tex', night, clay, shadow=False)
    for name, me, loc, slots in data:
        stage.floats(me)
        for i, s in enumerate(slots):
            me.materials[i] = mats[s]
        for o in [o for o in bpy.data.objects if o.data == me]:
            bpy.data.objects.remove(o)
        o = bpy.data.objects.new(name, me)
        o.location = loc
        sc.collection.objects.link(o)
    L = json.load(open(f'{res}/layout.json'))
    stage.sky_png(tmp + '/sky.png', night)
    stage.dome(tmp + '/sky.png', night=night)
    stage.sun(night)
    if night:
        stage.NIGHT[:] = stage.lights(L['lamps'], L['props'])
    miss = stage.place_props([q for q in L['props'] if not clay or q['id'][:4] not in ('saku', 'tree')], mats, night)   # 白模不摆树，免得挡住模型
    if miss:
        print('没有替身', miss)
    if outside:
        stage.outside(night)
    return sc


def job(argv):
    """子进程：一个模式下的几张"""
    q = json.loads(argv)
    import stage
    scene(q['art'], q['res'], q['mode'], q['outside'])
    for path, eye, at, fov in q['shots']:
        t = time.time()
        stage.shoot(path, eye, at, fov if fov > 0 else 60, q['samples'], ortho=-fov if fov < 0 else None, size=tuple(q['size']), night=q['mode'] == 'night')
        print(os.path.basename(path), round(time.time() - t, 1), flush=True)


def run(shots, art, res, samples=12, size=(1280, 720), outside=True, procs=1):
    """shots = [(路径, 模式, 眼, 看, 视角)]，按模式分组，拆成几个进程同时渲"""
    groups = {}
    for p, m, e, a, f in shots:
        groups.setdefault(m, []).append((p, e, a, f))
    todo = []
    for m, g in groups.items():
        k = max(1, min(procs, round(len(g) / max(1, len(shots)) * procs), (len(g) + 1) // 2))
        todo += [(m, g[i::k]) for i in range(k)]
    todo.sort(key=lambda q: -len(q[1]))
    live = []
    fail = 0
    while todo or live:
        while todo and len(live) < procs:
            m, g = todo.pop(0)
            q = dict(art=art, res=res, mode=m, shots=g, samples=samples, size=size, outside=outside)
            live.append(subprocess.Popen([sys.executable, os.path.abspath(__file__), '--job', json.dumps(q)], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True))
        p = live.pop(0)
        out = p.communicate()[0]
        if p.returncode:
            fail += 1
            print(out[-1500:])
    return fail


def main():
    if len(sys.argv) > 2 and sys.argv[1] == '--job':
        return job(sys.argv[2])
    ap = argparse.ArgumentParser()
    ap.add_argument('names', nargs='*')
    ap.add_argument('--src')
    ap.add_argument('--dev')
    ap.add_argument('--mode', default='day')
    ap.add_argument('--size', default='1280x720')
    ap.add_argument('--samples', type=int, default=12)
    ap.add_argument('--cols', type=int, default=2)
    ap.add_argument('--w', type=int, default=960)
    ap.add_argument('--procs', type=int, default=1)
    A = ap.parse_args()
    art, res = (A.src + '/art', A.src + '/res') if A.src else (HERE, RES)
    size = tuple(int(v) for v in A.size.split('x'))
    t = time.time()
    if A.dev:
        import stage
        d = os.path.splitext(A.dev)[0] + '_f'
        os.makedirs(d, exist_ok=True)
        shots = []
        for i, c in enumerate(A.names):
            if c in SHOTS:
                m, e, a, f = SHOTS[c]
            else:
                mode, _, c = c.rpartition(':')
                c, _, fov = c.partition('@')
                e, a = [[float(v) for v in s.split(',')] for s in c.split('>')]
                m, f = mode or A.mode, (-float(fov[1:]) if fov.startswith('o') else float(fov or 60))
            shots.append((f'{d}/{i}.jpg', m, e, a, f))
        bad = run(shots, art, res, A.samples, size, procs=A.procs)
        stage.sheet([s[0] for s in shots if os.path.exists(s[0])], A.dev, cols=A.cols, w=A.w, labels=False)
    else:
        os.makedirs(HERE + '/preview', exist_ok=True)
        shots = [(f'{HERE}/preview/{n}.jpg', *v) for n, v in SHOTS.items() if not A.names or n in A.names]
        bad = run(shots, art, res, A.samples, size, procs=A.procs)
    print(f'{len(shots)} 张 {time.time() - t:.0f}s', '失败' if bad else '')


if __name__ == '__main__':
    main()
