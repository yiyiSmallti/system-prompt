# -*- coding: utf-8 -*-
"""从零重建全部产物：贴图、materials.json、每辆车的 FBX 和 _far、catalog.json、vehicles.blend、report.json。

    python build.py                 全部重建并验收（不含预览）
    python build.py --only car_kei  只做几辆，产物照样写进游戏目录
    python preview.py               渲预览（见 preview.py）

需要 Python 3.13 + bpy 5.2.3、numpy、scipy、pillow，以及系统字体 fonts-noto-cjk。
"""
import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE.parents[2] / 'game/Assets/SystemPrompt/Resources/World/vehicles'
if os.environ.get('PYTHONHASHSEED') != '0':
    # FBX 的节点编号来自 hash()，种子固定才能逐字节复现
    os.execve(sys.executable, [sys.executable, *sys.argv], {**os.environ, 'PYTHONHASHSEED': '0', 'PYTHONDONTWRITEBYTECODE': '1'})
sys.path.insert(0, str(HERE))


def makers():
    import bpy  # noqa: F401  先载入 bpy 才有 mathutils

    import cars
    import scooter
    import transit
    import vans
    return {**cars.CARS, **vans.CARS, **scooter.CARS, **transit.CARS}


def assemble(key, tmp, out):
    """做一辆车：建模 → 遮蔽 → 网格 → FBX → 临时 .blend。"""
    import bpy
    import numpy as np

    import forge
    t0 = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.unit_settings.system, sc.unit_settings.scale_length = 'METRIC', 1
    c = makers()[key]()
    t1 = time.time()
    parts = {}
    for n, s in c.out.items():
        if s.tris:
            parts[{'body': 'Body', 'glass': 'Glass'}[n]] = (forge.gather(s, c.paint_z), np.zeros(3))
    for n, (s, o) in c.moving.items():
        parts[n] = (forge.gather(s.move(*o), c.paint_z), o)
    solid = [g for n, (g, _) in parts.items() if not n.startswith('A_door')]      # 车门会滑开，不在车身上留暗斑
    tree, big = forge.bvh(solid), forge.bvh(solid, small=False)
    info = dict(objects={}, tris=0)
    root = bpy.data.objects.new(key, None)
    sc.collection.objects.link(root)
    objs = []
    for n, (g, o) in parts.items():
        if n.startswith('A_'):
            forge.occlusion(g, forge.bvh([g], ground=False), dist=c.reach)      # 活动件只算自身的遮蔽：转起来、滑开后才不会带着原位的暗斑
        else:
            forge.occlusion(g, tree, big, dist=c.reach)
        g['co'] = g['co'] - o
        me = forge.to_mesh(n, g)
        ob = bpy.data.objects.new(n, me)
        sc.collection.objects.link(ob)
        ob.parent = root
        ob.location = o
        objs.append(ob)
        info['objects'][n] = dict(tris=len(me.polygons), verts=len(me.vertices), materials=[m.name for m in me.materials],
                                  origin=[round(float(v), 4) for v in o], flipped=forge.vertex_check(me))
        info['tris'] += len(me.polygons)
    bpy.context.view_layer.update()
    forge.export(out / f'{key}.fbx', root, objs)
    lo = np.min([np.min([ob.matrix_world @ v.co for v in ob.data.vertices], 0) for ob in objs], 0)
    hi = np.max([np.max([ob.matrix_world @ v.co for v in ob.data.vertices], 0) for ob in objs], 0)
    info.update(min=[round(float(v), 4) for v in lo], max=[round(float(v), 4) for v in hi], meta=c.meta, paint_z=c.paint_z)
    q = np.concatenate([g['co'][g['F'][~g['fine'] if (~g['fine']).any() else slice(None)]].reshape(-1, 3) for n, (g, _) in parts.items() if n == 'Body'])
    info['shell'] = [q.min(0).round(4).tolist(), q.max(0).round(4).tolist()]      # 车身大面的范围，不含后视镜、天线这些小件
    fars = []
    if c.far is not None:
        g = forge.gather(c.far, c.paint_z)
        forge.occlusion(g, forge.bvh([g]), forge.bvh([g], small=False))
        me = forge.to_mesh('Far', g)
        r2 = bpy.data.objects.new(key + '_far', None)
        ob = bpy.data.objects.new('Far', me)
        for o in (r2, ob):
            sc.collection.objects.link(o)
        ob.parent = r2
        bpy.context.view_layer.update()
        forge.export(out / f'{key}_far.fbx', r2, [ob])
        info['far'] = dict(tris=len(me.polygons), materials=[m.name for m in me.materials], flipped=forge.vertex_check(me))
        fars = [r2, ob]
    # 合进总 .blend 时对象名要唯一，前面加上车名
    col = bpy.data.collections.new(key)
    sc.collection.children.link(col)
    for ob in [root, *objs, *fars]:
        sc.collection.objects.unlink(ob)
        col.objects.link(ob)
        if ob.type == 'MESH':
            ob.name = ob.data.name = f'{key}.{ob.name}'
        ob.hide_render = ob in fars
        ob.hide_set(ob in fars)
    bpy.ops.wm.save_as_mainfile(filepath=str(tmp / f'{key}.blend'), compress=True)
    info['seconds'] = [round(t1 - t0, 2), round(time.time() - t1, 2)]
    (tmp / f'{key}.json').write_text(json.dumps(info, ensure_ascii=False, indent=1))
    print('BUILT', key, info['tris'], 'far', info.get('far', {}).get('tris'), info['seconds'], flush=True)


def run(keys, tmp, out, jobs):
    """每辆车一个子进程，并行。"""
    todo, live, bad = list(keys), {}, []
    while todo or live:
        while todo and len(live) < jobs:
            k = todo.pop(0)
            log = open(tmp / f'{k}.log', 'w')
            live[k] = subprocess.Popen([sys.executable, __file__, '--worker', k, '--tmp', str(tmp), '--out', str(out)], stdout=log, stderr=subprocess.STDOUT)
        for k, p in list(live.items()):
            if p.poll() is not None:
                del live[k]
                if p.returncode:
                    bad.append(k)
                    print('FAILED', k, (tmp / f'{k}.log').read_text()[-3000:], flush=True)
                else:
                    print([l for l in (tmp / f'{k}.log').read_text().splitlines() if l.startswith('BUILT')][-1], flush=True)
        time.sleep(.1)
    assert not bad, bad


# ------------------------------------------------------------------ 目录表、总 .blend、验收

NAMES = dict(car_kei='方头小车', car_sedan='轿车', car_taxi='出租车', car_van='面包车', truck_small='送货小货车', bus_city='城市公交', scooter='送餐小摩托',
             car_ice='冰淇淋车', car_police='巡逻小车', train_head='电车头车', train_car='电车中间车')
BUDGET = dict(scooter=6000, bus_city=20000, train_head=20000, train_car=20000)      # 其余小车 12000
FAR = 500


def unity(p):
    return [round(-p[0] + 0., 3), round(p[2] + 0., 3), round(-p[1] + 0., 3)]


def catalog(keys, tmp, out):
    """catalog.json：尺寸、碰撞盒、座位、灯、车轮、车门、可换车漆。坐标全是 Unity 的（x 右、y 上、z 前），相对车底中心。"""
    import preview
    cat = {}
    for k in keys:
        d = json.loads((tmp / f'{k}.json').read_text())
        m = d['meta']
        x, h, y0, y1 = m.get('box') or (max(-d['shell'][0][0], d['shell'][1][0]), d['shell'][1][2], d['shell'][0][1], d['shell'][1][1])
        lo, hi = unity((d['max'][0], d['max'][1], d['min'][2])), unity((d['min'][0], d['min'][1], d['max'][2]))
        c = dict(name=NAMES[k], size=[round(2 * x, 3), round(h, 3), round(y1 - y0, 3)], collider='box', center=[0.0, round(h / 2, 3), round(-(y0 + y1) / 2 + 0., 3)],
                 bounds=dict(min=lo, max=hi), drive='right', sits=m['sits'], lamps=m['lamps'], movers=m['movers'])
        c['wheels'] = [dict(object=n, radius=o['origin'][2]) for n, o in d['objects'].items() if n.startswith(('A_wheel', 'A_axle'))]
        if m.get('stands'):
            c['stands'] = m['stands']
        c['paints'] = m['paints']
        c['paintShades'] = [preview.shade_of(q) for q in m['paints']]
        cat[k] = c
    text = json.dumps(cat, ensure_ascii=False, indent=1)
    text = re.sub(r'\[\s+([^\[\]{}]*?)\s+\]', lambda q: '[' + re.sub(r'\s*\n\s*', ' ', q[1]) + ']', text)      # 短数组写在一行
    (out / 'catalog.json').write_text(text + '\n', encoding='utf-8')
    return cat


def pack(keys, tmp, out, path):
    """所有车排成一排存进一个 .blend：每辆车一个集合，材质合并成同一套，贴图用相对路径。"""
    import bpy

    import atlas
    import preview
    bpy.ops.wm.read_factory_settings(use_empty=True)
    st = preview.Stage(out / 'tex')
    mats = {n: preview.toon(n, v, out / 'tex' / v['tex'] if v.get('tex') else None) for n, v in atlas.MATS.items()}
    x = 0.
    for k in keys:
        d = json.loads((tmp / f'{k}.json').read_text())
        with bpy.data.libraries.load(str(tmp / f'{k}.blend'), link=False) as (src, dst):
            dst.collections = [k]
        col = dst.collections[0]
        st.sc.collection.children.link(col)
        x += d['max'][0] + .8
        for o in col.objects:
            if o.type == 'EMPTY':
                o.location = (x, -d['min'][1], 0)
            else:
                for i, m in enumerate(o.data.materials):
                    o.data.materials[i] = mats[m.name.split('.')[0]]
        x += -d['min'][0] + .8
    for m in [m for m in bpy.data.materials if m not in mats.values()]:
        bpy.data.materials.remove(m)
    st.look((x + 10, -20, 11), (x * .52, 5, 0), 35)
    path.parent.mkdir(parents=True, exist_ok=True)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(path), compress=True)
    bpy.ops.file.make_paths_relative()
    bpy.ops.wm.save_as_mainfile(filepath=str(path), compress=True)
    print('PACKED', path, round(path.stat().st_size / 1e6, 2), 'MB')


def digest(folder):
    return {str(p.relative_to(folder)): hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(folder.rglob('*')) if p.is_file() and p.suffix != '.meta'}


def accept(keys, tmp, out, jobs, twin, blend):
    """重新导入每个 FBX 逐项核对，结果写进 report.json。twin 是第二次重建的目录，用来核对能否逐字节复现。"""
    from PIL import Image

    import audit
    todo, live = [(k + s, s) for k in keys for s in ('', '_far')], {}
    while todo or live:
        while todo and len(live) < jobs:
            n, far = todo.pop(0)
            live[n] = subprocess.Popen([sys.executable, str(HERE / 'audit.py'), '--fbx', str(out / f'{n}.fbx'), '--mats', str(out / 'materials.json'), '--out', str(tmp / f'{n}.audit')]
                                       + (['--shallow'] if far else []), stdout=subprocess.DEVNULL, stderr=open(tmp / f'{n}.err', 'w'))
        for n, p in list(live.items()):
            if p.poll() is not None:
                del live[n]
                assert p.returncode == 0, (tmp / f'{n}.err').read_text()[-2000:]
        time.sleep(.05)
    checks, files = [], {}

    def ok(name, good, detail=''):
        checks.append(dict(check=name, ok=bool(good), detail=detail))
    cat = json.loads((out / 'catalog.json').read_text())
    A = {k + s: json.loads((tmp / f'{k + s}.audit').read_text()) for k in keys for s in ('', '_far')}
    bad = {k: a['problems'] for k, a in A.items() if a['problems']}
    ok('根物体唯一、网格直接挂根下、已三角化、绕向正确、材质名都在 materials.json、UV 和顶点色 Col 合规', not bad, bad or f'{len(A)} 个 FBX 全部通过')
    over = {k: a['tris'] for k, a in A.items() if a['tris'] > (FAR if k.endswith('_far') else BUDGET.get(k, 12000))}
    ok('面数：小车 12000、公交和电车 20000、摩托 6000、_far 500 以内', not over, over or {k: a['tris'] for k, a in A.items()})
    q = {k: a['backfaces']['ratio'] for k, a in A.items() if 'backfaces' in a}
    ok('背面：人在车周围往车上看，先看到背面的比例低于千分之一', max(q.values()) < 1e-3, q)
    q = {k: a['coplanar']['cm2'] for k, a in A.items() if 'coplanar' in a}
    ok('共面重叠：逐对三角形算出的面积，每辆车低于 100 平方厘米', max(q.values()) < 100, q)
    q = {k: a['exposed']['cm2'] for k, a in A.items() if 'exposed' in a}
    ok('内饰不外露：从车外不隔玻璃就能看见的内饰，每辆车低于 100 平方厘米', max(q.values()) < 100, q)
    q = {k: a['inside']['ratio'] for k, a in A.items() if 'inside' in a}
    ok('车内看不穿：坐在座位上往四周看，先看到背面的比例低于千分之二', max(q.values()) < 2e-3, q)
    q = {k: a['floating']['loose'] for k, a in A.items() if 'floating' in a}
    ok('悬空件：没有和车身脱开的零件', not any(q.values()), q)
    q = {}
    for k in keys:
        o, a = A[k]['objects'], A[k]
        want = {'scooter': ['A_wheel_f', 'A_wheel_r'], 'train_head': [f'A_axle_{i}' for i in range(1, 5)] + [f'A_door_{i}' for i in range(1, 9)]}
        want['train_car'] = want['train_head']
        miss = [n for n in want.get(k, ['A_wheel_fl', 'A_wheel_fr', 'A_wheel_rl', 'A_wheel_rr']) + (['A_door'] if k == 'bus_city' else []) if n not in o]
        ground = .026 if k.startswith('train') else .002
        off = [n for n, v in o.items() if n.startswith(('A_wheel', 'A_axle')) and (v['off'] > .001 or not -ground - .001 < v['bottom'] < .002)]
        if miss or off or abs(a['min'][2]) > ground + .001:
            q[k] = dict(缺=miss, 轮心不对=off, 最低点=a['min'][2])
    ok('活动件齐全，车轮原点在轮心、轮底贴地（电车轮缘低于轨面 2.6 厘米）', not q, q)
    q = {k: {v: audit.poke(A[k]['outline'][v], A[k + '_far']['outline'][v]) for v in ('side', 'front')} for k in keys}
    ok('_far 和近景的剪影对得上：侧面、正面偏差超过 8 厘米（50 米外约 1.5 像素）的面积不到 2%', all(x < .02 for v in q.values() for x in v.values()), q)
    tex = {}
    for p in sorted((out / 'tex').glob('*.png')):
        w, h = Image.open(p).size
        tex[p.name] = dict(size=[w, h], kb=round(p.stat().st_size / 1024, 1))
    total = sum(p.stat().st_size for p in (out / 'tex').glob('*.png')) / 2 ** 20
    ok('贴图边长是 2 的幂且不超过 2048，合计不超过 12 MB', total < 12 and all(v & (v - 1) == 0 and v <= 2048 for t in tex.values() for v in t['size']), f'{total:.2f} MB')
    mats = json.loads((out / 'materials.json').read_text())
    used = {m for a in A.values() for o in a['objects'].values() for m in o['materials']}
    ok('materials.json 没有多余或缺失的材质，贴图都在', used == set(mats) and all((out / 'tex' / v['tex']).exists() for v in mats.values() if v.get('tex')), sorted(used ^ set(mats)))
    q = {}
    for k, c in cat.items():
        e, w = [], [v / 2 + .02 for v in (c['size'][0], 0, c['size'][2])]
        for s in c['sits']:
            if abs(s['pos'][0]) > w[0] or abs(s['pos'][2] - c['center'][2]) > w[2]:
                e.append(f"座位出界 {s['pos']}")
        for m in c['movers'] + c['wheels']:
            if m['object'] not in A[k]['objects']:
                e.append(f"没有对象 {m['object']}")
        if len(c['paints']) < 5 or len(set(c['paints'])) != len(c['paints']):
            e.append('车漆少于 5 种')
        if not c['lamps'] or not c['sits']:
            e.append('缺灯或座位')
        if e:
            q[k] = e
    ok('catalog.json：座位在车里、活动件都存在、每款车至少 5 种车漆', not q and set(cat) == set(keys), q)
    if twin:
        a, b = digest(out), digest(twin)
        diff = sorted(k for k in a.keys() | b.keys() if a.get(k) != b.get(k))
        ok('build.py 从零重跑，FBX、贴图、JSON 逐字节一致', not diff, diff or f'{len(a)} 个文件')
    if blend.exists():
        mb = blend.stat().st_size / 1e6
        ok('vehicles.blend 不超过 20 MB', mb < 20, f'{mb:.1f} MB')
    for k, a in A.items():
        files[k] = {n: a[n] for n in ('kb', 'tris', 'min', 'max', 'objects')}
        for n in ('backfaces', 'coplanar', 'exposed', 'inside', 'floating'):
            if n in a:
                files[k][n] = {x: y for x, y in a[n].items() if x != 'top'}
    r = dict(key='vehicles', passed=all(c['ok'] for c in checks), checks=checks, textures=tex, files=files, sha256=digest(out))
    text = json.dumps(r, ensure_ascii=False, indent=1)
    text = re.sub(r'\[\s+([^\[\]{}]*?)\s+\]', lambda q: '[' + re.sub(r'\s*\n\s*', ' ', q[1]) + ']', text)
    (HERE / 'report.json').write_text(text + '\n', encoding='utf-8')
    for c in checks:
        print('通过' if c['ok'] else '不过', c['check'], '' if c['ok'] else c['detail'])
    return r['passed']


def produce(keys, tmp, out, jobs):
    import atlas
    out.mkdir(parents=True, exist_ok=True)
    tmp.mkdir(parents=True, exist_ok=True)
    atlas.write(out / 'tex')
    (out / 'materials.json').write_text(json.dumps(atlas.MATS, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    run(keys, tmp, out, jobs)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--only', default='', help='只做几辆，不打包也不验收')
    ap.add_argument('--worker')
    ap.add_argument('--pack')
    ap.add_argument('--tmp')
    ap.add_argument('--out', default=str(OUT))
    ap.add_argument('--jobs', type=int, default=os.cpu_count())
    ap.add_argument('--no-twin', action='store_true', help='不做第二次重建的逐字节核对')
    ap.add_argument('--check', action='store_true', help='不重建，只对现有产物重新验收')
    a = ap.parse_args()
    out = Path(a.out)
    if a.worker:
        return assemble(a.worker, Path(a.tmp), out)
    if a.pack:
        return pack(list(NAMES), Path(a.tmp), out, Path(a.pack))
    tmp = Path(a.tmp or tempfile.mkdtemp())
    keys = [k for k in a.only.split(',') if k] or list(NAMES)
    blend = HERE / 'vehicles.blend'
    if a.check:
        sys.exit(not accept(keys, tmp, out, a.jobs, None, blend))
    produce(keys, tmp, out, a.jobs)
    if a.only:
        return
    catalog(keys, tmp, out)
    subprocess.run([sys.executable, __file__, '--pack', str(blend), '--tmp', str(tmp), '--out', str(out)], check=True, stdout=subprocess.DEVNULL)
    twin = None
    if not a.no_twin:
        twin = Path(tempfile.mkdtemp())
        produce(keys, twin / 'tmp', twin / 'out', a.jobs)
        catalog(keys, twin / 'tmp', twin / 'out')
    if not accept(keys, tmp, out, a.jobs, twin and twin / 'out', blend):
        sys.exit(1)


if __name__ == '__main__':
    main()
