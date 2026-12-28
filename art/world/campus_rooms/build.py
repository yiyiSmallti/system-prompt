"""重建 campus_rooms 的全部产物。
  python build.py                 从零：贴图、五间房（FBX、碰撞体、json）、materials.json、.blend、验收、预览，最后另起一处再建一遍比对
  python build.py room <房间> …   只做一间，给自查用：
      --shots 0,1|all|spots|""    渲哪几个机位；spots 是站到每个点位上看；空串只算几何
      --cam "x,y,z:tx,ty,tz:视角;…"  临时机位      --check 几何自查
      --size 1280x720 --spp 12 --rays 24 --patches（模拟太阳投影）--night --clay --out 目录 --name 输出名
  python build.py sheets          只做单张的薄片（spec.SHEETS）：贴图、FBX、catalog.json
产物位置可以用环境变量 CR_OUT 改，中间文件放 CR_WORK（默认系统临时目录）。"""
import os, sys, time
if os.environ.get('PYTHONHASHSEED') != '0':                             # FBX 里的编号来自字符串哈希，种子固定才能重跑一致
    os.environ['PYTHONHASHSEED'] = '0'
    os.execv(sys.executable, [sys.executable, *sys.argv])
sys.dont_write_bytecode = True
import json, hashlib, shutil, subprocess, tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from spec import *

ME = str(Path(__file__).resolve())
WORK = Path(os.environ.get('CR_WORK') or Path(tempfile.gettempdir()) / 'campus_rooms_work')
RAYS = 48


def arg(k, d=None):
    return sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d


# ---------------------------------------------------------------- 一间房
def make(room, rays=40):
    import importlib
    import numpy as np
    import kit, nav
    m = importlib.import_module('room_' + room)
    g = kit.Kit(room)
    m.build(g)
    L = g.lay
    L['sun'] = [round(v, 3) for v in (m.SUN[0], m.SUN[2], m.SUN[1])]      # 指向太阳的方向（Unity 坐标），给接入时参考
    L['backdrop'] = 'V_0_1'
    V, F, c = [], [], 0
    for k, q in g.cols.items():
        if k in ('C_static', 'C_Ceiling'):
            for a, b in q:
                V.append(a), F.append(b + c)
                c += len(a)
    nav.tighten(L, nav.Nav(np.concatenate(V), np.concatenate(F)))
    g.bake(rays)
    return m, g


def eyes(g):
    """站着看的位置：出生点、点位、路网，三种高度。"""
    import nav
    P = [nav.b3(s['pos']) for s in g.lay['spawns'] + [s for s in g.lay['spots'] if s['kind'] != 'sit']] + [nav.b3(p) for p in g.lay['walk']['nodes']]
    return [(x, y, z + h) for x, y, z in P for h in (1.0, 1.6, 2.2)]


def spot_cams(g):
    import math, nav
    out = []
    for s in g.lay['spots']:
        x, y, z = nav.b3(s['pos'])
        a, e = math.radians(s['yaw']), z + (.72 if s['kind'] == 'sit' else 1.55)
        d = (math.sin(a), math.cos(a))
        out.append((f"{s['kind']} {s['name']}", (x - d[0] * .15, y - d[1] * .15, e), (x + d[0] * 2, y + d[1] * 2, e - .42), 72))
    return out


def lamps(g):
    from render import hexrgb
    return [((p['pos'][0], p['pos'][2], p['pos'][1]), hexrgb(p['color']), p['range']) for p in g.lay['lamps']]


NIGHT = dict(ambient=(.30, .32, .52), gain=.95)


def room_job(room):
    import bpy
    t0 = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    m, g = make(room, int(arg('--rays', 24)))
    c = g.counts()
    tot, by = {}, {}
    for (o, k), n in c.items():
        tot[o] = tot.get(o, 0) + n
        by[k] = by.get(k, 0) + n
    print(room, '面数', sum(tot.values()), {k: v for k, v in sorted(tot.items(), key=lambda a: -a[1])}, '碰撞', sum(len(f) for q in g.cols.values() for _, f in q), f'{time.time() - t0:.1f}s', flush=True)
    print('  ' + '  '.join(f'{k} {v}' for k, v in sorted(by.items(), key=lambda a: -a[1])[:40]), flush=True)
    if '--check' in sys.argv:
        import checks
        r = checks.everything(g, eyes(g))
        print(f"  小件 {r['pieces']}", flush=True)
        for h in r['overlap']:
            print('  共面', h, flush=True)
        for k, nm in (('floating', '悬空'), ('pierce', '穿插'), ('stretch', '贴图'), ('inward', '反了')):
            for q in r[k][:int(arg('--top', 30))]:
                print('  ' + nm, ' '.join(str(v) for v in (q.values() if isinstance(q, dict) else q)), flush=True)
        for q in r['sight']['back'][:30]:
            print('  反面', ' '.join(str(v) for v in q.values()), flush=True)
        print('  看穿', r['sight']['rays'], r['sight']['void'][:8], flush=True)
    elif '--quiet' not in sys.argv:
        for h in g.overlaps()[:14]:
            print('  共面', h, flush=True)
    which = arg('--shots', 'all')
    if arg('--cam'):
        cams = []
        for q in arg('--cam').split(';'):
            a, b, f = q.split(':')
            cams.append((q, tuple(float(v) for v in a.split(',')), tuple(float(v) for v in b.split(',')), float(f)))
    elif which == 'spots':
        cams = spot_cams(g)
    else:
        cams = [m.CAMS[i] for i in (range(len(m.CAMS)) if which == 'all' else [int(i) for i in which.split(',') if i])]
    if cams:
        import render
        g.build()
        out, nm = Path(arg('--out', '/tmp')), arg('--name', room)
        render.setup(tuple(int(v) for v in arg('--size', '1280x720').split('x')), int(arg('--spp', 12)))
        render.style(sun=m.SUN, patches='--patches' in sys.argv, clay='--clay' in sys.argv, night=dict(NIGHT, lamps=lamps(g)) if '--night' in sys.argv else None)
        ps = [render.shot(out / f'{nm}_{i}.png', *q[1:]) for i, q in enumerate(cams)]
        render.sheet(ps, out / f'{nm}.jpg', cols=3 if len(ps) > 12 else 2, w=533 if len(ps) > 12 else 800, labels=[f'{i} {q[0]}' for i, q in enumerate(cams)])
    print(room, '完成', f'{time.time() - t0:.1f}s', flush=True)


def export_job(room):
    """一间房的 FBX、碰撞体、json，外加给后面几步用的 .blend 和对照数据。"""
    import bpy, numpy as np
    import kit, checks, render
    bpy.ops.wm.read_factory_settings(use_empty=True)
    m, g = make(room, RAYS)
    OUT.mkdir(parents=True, exist_ok=True)
    WORK.mkdir(parents=True, exist_ok=True)
    root, objs, croot, cobs = g.build()
    kit.export(root, objs, OUT / f'{room}.fbx')
    kit.export(croot, cobs, OUT / f'{room}_col.fbx')
    kit.dump(g.lay, OUT / f'{room}.json')
    if '--bare' in sys.argv:
        return
    exp = {}
    for o in objs + cobs:
        V = np.array([o.matrix_world @ v.co for v in o.data.vertices])
        exp[o.name] = dict(tris=len(o.data.polygons), lo=V.min(0).round(4).tolist(), hi=V.max(0).round(4).tolist(), mats=[x.name for x in o.data.materials], pivot=[round(v, 4) for v in o.matrix_world.translation])
    (WORK / f'{room}_expect.json').write_text(json.dumps(exp, ensure_ascii=False))
    (WORK / f'{room}_checks.json').write_text(json.dumps(checks.everything(g, eyes(g)), ensure_ascii=False))
    sc = render.setup((1280, 720), 16)
    render.style(sun=m.SUN)
    for i, (nm, p, q, f) in enumerate(m.CAMS):
        cam = bpy.data.objects.new(f'{room} {i + 1} {nm}', bpy.data.cameras.new(f'{room} {i + 1}'))
        sc.collection.objects.link(cam)
        render.look(cam, p, q, f)
        if i == 0:
            old, sc.camera = sc.camera, cam
            bpy.data.objects.remove(old)
    sc.name = room
    bpy.ops.wm.save_as_mainfile(filepath=str(WORK / f'{room}.blend'), compress=False)


def sheets_job():
    """单张的薄片：一片面，原点在正中，正面朝 Unity 的 +z，不烘遮蔽。清单写进 catalog.json。"""
    import bpy
    import kit
    OUT.mkdir(parents=True, exist_ok=True)
    if '--bare' not in sys.argv:                                        # 整套重建时贴图在 textures 里已经画过
        run([[str(HERE / 'paint.py'), k] for k in SHEETS], 1)
    rows = []
    for name, (w, h, _, _, title, r) in SHEETS.items():
        bpy.ops.wm.read_factory_settings(use_empty=True)
        g = kit.Kit(name)
        with g.at(rz=180), g.into(name + '_mesh'):
            g.quad((-w / 2, 0, -h / 2), (w / 2, 0, -h / 2), (w / 2, 0, h / 2), (-w / 2, 0, h / 2), 'Print_' + name, r=r)
        root, objs, _, _ = g.build()
        kit.export(root, objs, OUT / f'{name}.fbx')
        rows.append(f'  "{name}": ' + json.dumps(dict(name=title, size=[w, h, 0.0], collider='none', sits=[], lamps=[]), ensure_ascii=False))
    (OUT / 'catalog.json').write_text('{\n' + ',\n'.join(rows) + '\n}\n', encoding='utf-8')


def materials_job():
    import kit
    kit.dump({k: {a: d.get(a, '') for a in ('kind', 'color', 'shade', 'tex', 'night')} | {a: v for a, v in d.items() if a == 'alpha'} for k, d in MATS.items()}, OUT / 'materials.json')


def blend_job():
    """五间房各是一个场景，合进一个 .blend；贴图用相对路径指到 tex/。"""
    import bpy
    bpy.ops.wm.read_factory_settings(use_empty=True)
    first = bpy.context.scene
    for r in ROOMS:
        with bpy.data.libraries.load(str(WORK / f'{r}.blend'), link=False) as (a, b):
            b.scenes = [r]
    bpy.data.scenes.remove(first)
    for kind in (bpy.data.materials, bpy.data.images, bpy.data.worlds):  # 每间都带了一份同样的材质，合成一份
        for x in list(kind):
            base = x.name.rsplit('.', 1)[0] if x.name[-4:-3] == '.' and x.name[-3:].isdigit() else x.name
            if base != x.name and base in kind:
                x.user_remap(kind[base])
                kind.remove(x)
    path = HERE / f'{KEY}.blend'
    bpy.context.window.scene = bpy.data.scenes[ROOMS[0]]
    bpy.ops.wm.save_as_mainfile(filepath=str(path), compress=True)
    bpy.ops.file.make_paths_relative()
    bpy.ops.wm.save_as_mainfile(filepath=str(path), compress=True)
    for p in HERE.glob('*.blend1'):
        p.unlink()


def preview_job(room):
    """最终预览：白天 8 张、夜里 2 张、俯视 1 张、白模 1 张。"""
    import importlib, bpy
    import render
    from PIL import Image
    m = importlib.import_module('room_' + room)
    bpy.ops.wm.open_mainfile(filepath=str(WORK / f'{room}.blend'))
    lay = json.loads((OUT / f'{room}.json').read_text())
    pre = HERE / 'preview'
    pre.mkdir(exist_ok=True)
    render.setup((1280, 720), 16)

    class G:
        pass
    G.lay = lay

    def go(tag, cam, **k):
        p = render.shot(WORK / f'{room}_{tag}.png', *cam, **k)
        Image.open(p).convert('RGB').save(pre / f'{room}_{tag}.jpg', quality=84, optimize=True, subsampling=0)
    day = getattr(m, 'BEST', range(8))
    for n, i in enumerate(day):
        go(f'day{n + 1}', m.CAMS[i][1:])
    render.style(sun=m.SUN, clay=True)
    go('clay', m.CAMS[day[0]][1:])
    render.style(sun=m.SUN, night=dict(NIGHT, lamps=lamps(G)))
    for n, i in enumerate(getattr(m, 'DUSK', (0, day[1]))):
        go(f'night{n + 1}', m.CAMS[i][1:])
    render.style(sun=m.SUN)
    for o in bpy.data.objects:
        if o.name in ('Ceiling', 'V_0_1') or o.name in getattr(m, 'ROOF', ()):
            o.hide_render = True
    x, y = m.TOP[:2]
    go('top', ((x, y, 40), (x, y + .001, 0), 40), ortho=getattr(m, 'WIDE', 16), bg=(236, 239, 247))


# ---------------------------------------------------------------- 总流程
def run(jobs, n=5, env=None):
    """并行跑几个子进程；有一个失败就停下来，把它的输出打出来。"""
    def one(a):
        t = time.time()
        p = subprocess.run([sys.executable, *a], capture_output=True, text=True, env={**os.environ, **(env or {})}, cwd=HERE)
        return a, p, time.time() - t
    with ThreadPoolExecutor(n) as ex:
        for a, p, t in ex.map(one, jobs):
            out = [q for q in p.stdout.splitlines() if q.startswith('漏空') or 'Traceback' in q]
            print(f"  {' '.join(Path(v).name for v in a)}  {t:.0f}s", *out, sep='\n    ' if out else ' ', flush=True)
            if p.returncode:
                sys.exit(p.stdout[-3000:] + p.stderr[-5000:])


def textures(env=None):
    jobs = ['view', 'print_classroom_2c', 'leaf', 'print_corridor_2f', 'print_library', 'print_council', 'print_infirmary', *SHEETS, 'books', 'floor_lib', 'floor_wood', 'floor_tile', 'wood', 'stone', 'wall', 'sign', 'ceil', 'palette']
    run([[str(HERE / 'paint.py'), j] for j in jobs], 4, env)


def digest(d):
    return {str(p.relative_to(d)): hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(d.rglob('*')) if p.is_file() and p.suffix != '.meta'}


def again():
    """换个地方从零再建一遍，逐个文件比哈希，结果写进 report.json。"""
    tmp = WORK / 'again'
    shutil.rmtree(tmp, ignore_errors=True)
    env = dict(CR_OUT=str(tmp))
    textures(env)
    run([[ME, 'materials'], [ME, 'sheets', '--bare']] + [[ME, 'export', r, '--bare'] for r in ROOMS], 5, env)
    a, b = digest(OUT), digest(tmp)
    diff = sorted(k for k in a.keys() | b.keys() if a.get(k) != b.get(k))
    p = HERE / 'report.json'
    rep = json.loads(p.read_text())
    rep['rerun'] = dict(files=len(a), identical=not diff, different=diff, sha256=a)
    rep['ok'] = bool(rep['ok'] and not diff)
    import kit
    kit.dump(rep, p)
    shutil.rmtree(tmp)
    print('重跑一致' if not diff else f'重跑不一致：{diff}', len(a), '个文件', flush=True)


def full():
    t0 = time.time()
    for p in OUT.rglob('*'):                                             # .meta 是 Unity 那边的，留着，不然引用会断
        if p.is_file() and p.suffix != '.meta':
            p.unlink()
    shutil.rmtree(WORK, ignore_errors=True)
    for title, f in (('贴图', textures), ('房间', lambda: run([[ME, 'materials'], [ME, 'sheets', '--bare']] + [[ME, 'export', r] for r in ROOMS])), ('验收', lambda: run([[str(HERE / 'verify.py')]])),
                     ('.blend', lambda: run([[ME, 'blend']])), ('预览', lambda: run([[ME, 'preview', r] for r in ROOMS])), ('再建一遍', again)):
        print(f'{title}（{time.time() - t0:.0f}s）', flush=True)
        f()
    print(f'全部完成 {time.time() - t0:.0f}s', flush=True)


if __name__ == '__main__':
    a = sys.argv[1:]
    jobs = dict(room=lambda: room_job(a[1]), export=lambda: export_job(a[1]), preview=lambda: preview_job(a[1]), sheets=sheets_job, materials=materials_job, blend=blend_job, textures=textures, again=again)
    jobs[a[0]]() if a else full()
