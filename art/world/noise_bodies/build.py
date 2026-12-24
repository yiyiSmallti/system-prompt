# -*- coding: utf-8 -*-
"""噪声体（key = noise_bodies）：一条命令从零重建全部产物，种子固定。

    python build.py              贴图 → 模型 → 清单 → 图标和预览 → .blend → 验收 → 重跑对照（四核约 6 分钟）
    python build.py --fast       不渲图：贴图、模型、清单、验收
    python build.py --verify     只做重跑对照：另建一份到临时目录，逐字节比

环境：Python 3.13，bpy 5.2.3、numpy、scipy、pillow；字体用游戏自带的思源黑体 Black 和 JetBrains Mono Bold（在 LFS 里，要先按需拉下来）。
"""
import os, sys
if __name__ == '__main__' and os.environ.get('PYTHONHASHSEED') != '0':  # FBX 里的对象编号来自字符串哈希，不固定就没法逐字节重现
    os.environ['PYTHONHASHSEED'] = '0'; os.execv(sys.executable, [sys.executable] + sys.argv)
import hashlib, json, math, shutil, subprocess, tempfile, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[2]; OUT = ROOT / 'game/Assets/SystemPrompt/Resources/World/noise_bodies'
WORK = Path(os.environ.get('NB_WORK', Path(tempfile.gettempdir()) / 'noise_bodies_work')); os.environ['NB_WORK'] = str(WORK); os.environ['PYTHONDONTWRITEBYTECODE'] = '1'
SMALL = ['spam_ghost', 'phish_lure', 'mirage', 'popup', 'captcha', 'buffer']; BIG = ['boss_queue', 'boss_index', 'boss_compactor', 'elite_loop']; IDS = SMALL + BIG
RAYS = 40


def dump(x, ind=0, width=360):
    """紧凑的 JSON：短的写一行，长的才换行。"""
    s = json.dumps(x, ensure_ascii=False)
    if len(s) + ind <= width or not isinstance(x, (dict, list)) or not x: return s
    pad = ' ' * (ind + 1); it = [f'{json.dumps(k, ensure_ascii=False)}: {dump(v, ind + 1, width)}' for k, v in x.items()] if isinstance(x, dict) else [dump(v, ind + 1, width) for v in x]
    a, b = '{}' if isinstance(x, dict) else '[]'; return a + '\n' + ',\n'.join(pad + i for i in it) + '\n' + ' ' * ind + b


def make(id):
    """按 id 造一只，贴图 UV 解析好，还没挪原点。"""
    import kit, small, big, tex
    A = getattr(tex, id)(); cr = (getattr(small, id, None) or getattr(big, id))(A)
    for p in cr.parts: kit.resolve(p.geo, f'M_{id}_Print', A)
    if cr.far: kit.resolve(cr.far, f'M_{id}_Print', A)
    return cr, A


# ================================================================ 清单（Unity 坐标）
def entry(cr, tris, clear):
    """catalog.json 里的一条。Unity 坐标 = (-x, z, -y)；转轴直接喂 Quaternion.AngleAxis。"""
    from mathutils import Euler, Vector
    from scene import UNITY as C, unity
    r4 = lambda v: [round(float(q), 4) + 0.0 for q in v]; lo, hi = cr.bounds(); s = hi - lo; by = {p.name: p for p in cr.parts}; parts, poses = [], {}
    for p in cr.parts:
        if p.name == 'Body': continue
        a = C @ Vector(p.axis).normalized(); a = a if p.kind == 'slide' else Vector([abs(q) / max(map(abs, a)) for q in a]) if p.kind == 'scale' else -a; parts.append(dict(name=p.name, parent=p.parent, pivot=unity(p.pivot), move=p.kind, axis=r4(a), range=list(p.rng), **({} if tuple(clear[p.name]) == tuple(p.rng) else {'clear': list(clear[p.name])}), note=p.note))
    for k, pose in cr.poses.items():
        d = {}
        for n, q in pose.items():
            q = tuple(q) + (0.0,) * (6 - len(q)) if len(q) < 6 else tuple(q); R = C @ Euler([math.radians(a) for a in q[:3]]).to_matrix() @ C.transposed(); u = R.to_quaternion(); u.normalize(); e = {'rot': r4((u.x, u.y, u.z, u.w))}
            if any(abs(v) > 1e-6 for v in q[3:6]): e['pos'] = r4(C @ Vector(q[3:6]))
            if len(q) > 6: sc = q[6] if isinstance(q[6], (tuple, list)) else (q[6],) * 3; e['scale'] = r4((sc[0], sc[2], sc[1]))
            d[n] = e
        poses[k] = d
    small = cr.id in SMALL; e = dict(name=cr.title, tier='small' if small else 'elite' if cr.id.startswith('elite') else 'boss', size=r4((s[0], s[2], s[1])), ground=round(-cr.floor, 4), hover=cr.hover, collider=cr.collider, sits=[], lamps=[dict(pos=unity(l['pos']), color=l['color'], range=l['range']) for l in cr.lamps],
        glow=list(cr.palette), core='A_core' if 'A_core' in by else '', icon=f'icons/{cr.id}.png', far='' if small else f'{cr.id}_far', tris=tris)
    if cr.notes: e['note'] = cr.notes
    return dict(e, parts=parts, poses=poses)


# ================================================================ 子进程：造一只
def job_model(id, out):
    import pickle
    import numpy as np, bpy, checks, mats, scene, tex
    cr, A = make(id); rep, bad = checks.inspect(cr, verbose=False); st = checks.stretch(cr, A)[0]; rep['stretch'] = dict(ratio=st[0], part=st[1], region=st[2], px_per_m=st[3:]); T = Path(out) / 'tex'; A.write(T); tex.extra(T, id); cr.recenter(); scene.reset()
    if st[0] > 1.3: bad.append(f'贴图拉伸 {st}')
    clear, stuck = checks.clearance(cr); bad += [f'{n} 转一圈会碰到 {h}' for n, h in stuck.items() if not n.startswith('A_Shell')]  # 幻觉型的虚壳本来就穿来穿去
    t = checks.Touch(cr); rep['pose_hits'] = {k: sum(t.new(q).values()) for k, q in cr.poses.items()}
    objs, root, far, stats = scene.build(cr, mats.MATS, T, rays=RAYS); scene.export_fbx(Path(out) / f'{id}.fbx', root, [objs[p.name] for p in cr.parts])
    if far: scene.export_fbx(Path(out) / f'{id}_far.fbx', far.parent, [far])

    def snap(o):  # 验收时拿来对的标准答案，直接取自建好的网格，不经过 FBX
        me = o.data; n = len(me.polygons); g = lambda seq, a, k, t=np.float32: (lambda b: (seq.foreach_get(a, b), b.reshape(-1, k))[1])(np.empty(len(seq) * k, t)); v = g(me.vertices, 'co', 3); L = g(me.loops, 'vertex_index', 1, np.int32)[:, 0]
        return dict(loc=tuple(o.location), pos=v[L] + np.array(o.location), uv=g(me.uv_layers[0].data, 'uv', 2), col=g(me.color_attributes['Col'].data, 'color_srgb', 4), nor=g(me.corner_normals, 'vector', 3), mat=[me.materials[i].name for i in g(me.polygons, 'material_index', 1, np.int32)[:, 0]], n=n)
    exp = {f'{id}.fbx': {p.name: snap(objs[p.name]) for p in cr.parts}}
    if far: exp[f'{id}_far.fbx'] = {'Far': snap(far)}
    with open(WORK / f'{id}.expect', 'wb') as f: pickle.dump(exp, f)
    tris = sum(v for k, v in stats.items() if k != 'Far'); (WORK / f'{id}.model.json').write_text(json.dumps(dict(entry=entry(cr, tris, clear), checks=rep, problems=bad, budget=list(cr.budget), far=stats.get('Far'), mats=sorted({m for p in cr.parts for m in p.geo.m} | set(cr.far.m if cr.far else ()))), ensure_ascii=False))
    for o in [far.parent, far] if far else []: o.hide_render = True; o.hide_viewport = True
    for o in list(bpy.data.objects): o.name = f'{id}/{o.name}' if o.name not in (id, id + '_far') else o.name
    bpy.ops.wm.save_as_mainfile(filepath=str(WORK / f'{id}.blend'), compress=True); print(id, tris, 'ok')


# ================================================================ 子进程：重新导入核对
def job_audit(id, out):
    import pickle
    import numpy as np, bpy
    from mathutils import Matrix, Vector, Quaternion
    out = Path(out); M = json.loads((out / 'materials.json').read_text('utf-8')); cat = json.loads((out / 'catalog.json').read_text('utf-8'))[id]; res, bad = {}, []
    with open(WORK / f'{id}.expect', 'rb') as f: exp = pickle.load(f)
    for name, parts in exp.items():
        bpy.ops.wm.read_factory_settings(use_empty=True); bpy.context.scene.unit_settings.system = 'METRIC'; bpy.context.scene.unit_settings.scale_length = 1; bpy.ops.import_scene.fbx(filepath=str(out / name), use_custom_normals=True); bpy.context.view_layer.update(); stem = name[:-4]; ob = list(bpy.data.objects); em = [o for o in ob if o.type == 'EMPTY']; ms = {o.name: o for o in ob if o.type == 'MESH'}; e = dict(pos=0.0, pivot=0.0, uv=0.0, col=0.0, nor=0.0, rot=0.0); tris = 0
        if len(em) != 1 or em[0].name != stem or em[0].parent: bad.append(f'{name}: 根节点不对 {[o.name for o in em]}')
        if set(ms) != set(parts): bad.append(f'{name}: 对象对不上 {sorted(set(ms) ^ set(parts))}')
        for n, x in parts.items():
            o = ms[n]; me = o.data; tris += len(me.polygons)
            if o.parent != em[0]: bad.append(f'{name}/{n}: 没有直接挂在根下面')
            if any(p.loop_total != 3 for p in me.polygons): bad.append(f'{name}/{n}: 有非三角面')
            g = lambda seq, a, k, t=np.float32: (lambda b: (seq.foreach_get(a, b), b.reshape(-1, k))[1])(np.empty(len(seq) * k, t)); L = g(me.loops, 'vertex_index', 1, np.int32)[:, 0]; W = np.array(o.matrix_world); v = g(me.vertices, 'co', 3)[L] @ W[:3, :3].T + W[:3, 3]
            loc = o.matrix_local; t = loc.to_translation(); u = (-t.x, t.y, t.z); want = (-x['loc'][0], x['loc'][2], -x['loc'][1]); e['pivot'] = max(e['pivot'], max(abs(a - b) for a, b in zip(u, want))); e['rot'] = max(e['rot'], max(abs(loc[i][j] - (i == j)) for i in range(3) for j in range(3)))  # FBX 局部坐标取反 x 就是 Unity 的 localPosition，旋转必须是零
            if len(v) != len(x['pos']): bad.append(f'{name}/{n}: 面数对不上'); continue
            e['pos'] = max(e['pos'], float(np.abs(v - x['pos']).max())); mats_ = [me.materials[i].name for i in g(me.polygons, 'material_index', 1, np.int32)[:, 0]]
            if mats_ != x['mat']: bad.append(f'{name}/{n}: 材质对不上')
            if set(mats_) - set(M): bad.append(f'{name}/{n}: materials.json 里没有 {sorted(set(mats_) - set(M))}')
            if not me.uv_layers: bad.append(f'{name}/{n}: 没有 UV')
            else: e['uv'] = max(e['uv'], float(np.abs(g(me.uv_layers[0].data, 'uv', 2) - x['uv']).max()))
            c = me.color_attributes.get('Col')
            if c is None or c.data_type != 'BYTE_COLOR' or c.domain != 'CORNER': bad.append(f'{name}/{n}: 顶点色 Col 不对')
            else: q = g(c.data, 'color_srgb', 4); e['col'] = max(e['col'], float(np.abs(q - x['col']).max())); bad += [f'{name}/{n}: 顶点色范围不对'] if q[:, 0].min() < 0.54 or q[:, 3].min() < 0.999 else []
            nn = g(me.corner_normals, 'vector', 3) @ np.linalg.inv(W[:3, :3]); nn /= np.linalg.norm(nn, axis=1)[:, None]; e['nor'] = max(e['nor'], float(np.degrees(np.arccos(np.clip((nn * x['nor']).sum(1), -1, 1))).max()))
        for k, lim in (('pos', 2e-4), ('pivot', 2e-4), ('rot', 1e-5), ('uv', 1e-4), ('col', 0.006), ('nor', 1.0)):
            if e[k] > lim: bad.append(f'{name}: {k} 误差 {e[k]:.5f} 超过 {lim}')
        res[name] = dict(tris=tris, objects=len(ms), max_error={k: round(v, 6) for k, v in e.items()})
    # 清单里的姿势按 Unity 的算法（父子 TRS 连乘）重放一遍，和 Blender 里的对照
    from scene import UNITY as C
    cr, _ = make(id); cr.recenter(); C4 = C.to_4x4(); rest = {p['name']: p for p in cat['parts']}; worst = 0.0
    for k, pose in cat['poses'].items():
        W = {}

        def world(n):
            if n in W: return W[n]
            q = pose.get(n, {}); r = q.get('rot', [0, 0, 0, 1]); d = Vector(q.get('pos', [0, 0, 0])); s = q.get('scale', [1, 1, 1]); par = rest[n]['parent'] if n != 'Body' else None; piv = Vector(rest[n]['pivot']) if n != 'Body' else Vector((0, 0, 0)) + Vector(body); up = world(par) if par else Matrix.Identity(4); pp = (Vector(rest[par]['pivot']) if par != 'Body' else Vector(body)) if par else Vector((0, 0, 0))
            W[n] = up @ Matrix.Translation(piv - pp + d) @ Quaternion((r[3], r[0], r[1], r[2])).to_matrix().to_4x4() @ Matrix.Diagonal((*s, 1.0)); return W[n]
        b = [p for p in cr.parts if p.name == 'Body'][0].pivot; body = (-b[0], b[2], -b[1]); ref = cr.matrices(cr.poses[k])
        for p in cr.parts:
            a, z = world(p.name), C4 @ ref[p.name] @ C4.inverted()
            for q in (np.array(p.geo.v)[::max(1, len(p.geo.v) // 40)] - np.array(p.pivot)): v = C @ Vector(q); worst = max(worst, (a @ v - z @ v).length)
    if worst > 0.004 * max(1.0, max(cat['size']) / 2): bad.append(f'姿势换算误差 {worst:.4f} 米')
    lo, hi = cr.bounds()
    if max(abs(a + b) for a, b in zip(lo, hi)) > 1e-3: bad.append('原点不在身体中心')
    import checks
    sl = [] if os.environ.get('NB_FAST') else checks.slivers(cr)
    (WORK / f'{id}.audit.json').write_text(json.dumps(dict(files=res, pose_error=round(worst, 5), slivers=dict(pixels=sum(q['pixels'] for q in sl), top=sl[:4]), problems=bad), ensure_ascii=False)); print(id, 'audit', 'ok' if not bad else bad)


def job_blend(path):
    """把十只拼进一个源文件，按身高对比图的顺序排开。"""
    import bpy
    bpy.ops.wm.read_factory_settings(use_empty=True); s = bpy.context.scene; s.unit_settings.system = 'METRIC'; s.view_settings.view_transform = 'Standard'; x = 0.0
    for id in SMALL + ['elite_loop', 'boss_index', 'boss_queue', 'boss_compactor']:
        with bpy.data.libraries.load(str(WORK / f'{id}.blend'), link=False) as (a, b): b.collections = [id]
        c = b.collections[0]; s.collection.children.link(c); e = json.loads((WORK / f'{id}.model.json').read_text('utf-8'))['entry']; w = e['size'][0]; x += w / 2
        for r in [o for o in c.objects if o.type == 'EMPTY']: r.location = (x, 0, e['ground'])
        x += w / 2 + (0.3 if id in SMALL else 1.0)
    for db in (bpy.data.materials, bpy.data.node_groups, bpy.data.images):  # 追加进来的同名材质、贴图合成一份
        for q in sorted(db, key=lambda q: q.name):
            n = q.name.rsplit('.', 1)
            if len(n) == 2 and n[1].isdigit() and n[0] in db: q.user_remap(db[n[0]]); db.remove(q)
    for im in bpy.data.images: im.filepath = str(OUT / 'tex' / Path(bpy.path.abspath(im.filepath)).name)
    bpy.data.orphans_purge(do_recursive=True); bpy.context.preferences.filepaths.save_version = 0; path = Path(path); path.unlink(missing_ok=True); bpy.ops.wm.save_as_mainfile(filepath=str(path), compress=True); bpy.ops.file.make_paths_relative(); bpy.ops.wm.save_as_mainfile(filepath=str(path), compress=True)
    print('blend', round(path.stat().st_size / 1e6, 2), 'MB')


# ================================================================ 总控
def pool(cmds, n=None):
    """子进程并行跑，一个失败就停。"""
    def go(c):
        r = subprocess.run([sys.executable, *map(str, c)], cwd=HERE, capture_output=True, text=True)
        if r.returncode: raise SystemExit(f'失败：{" ".join(map(str, c))}\n{(r.stdout + r.stderr)[-3000:]}')
        return [l for l in r.stdout.splitlines() if l.rstrip().endswith('ok') or 'audit' in l or 'MB' in l]
    with ThreadPoolExecutor(n or min(4, os.cpu_count() or 1)) as ex:
        for lines in ex.map(go, cmds): print(*lines, sep='\n')


def models(out):
    """贴图、模型、materials.json、catalog.json。"""
    import mats, tex
    out = Path(out); (out / 'tex').mkdir(parents=True, exist_ok=True); WORK.mkdir(parents=True, exist_ok=True)
    for f in [*out.glob('*.fbx'), *(out / 'tex').glob('*.png')]: f.unlink()
    tex.grad_tex(out / 'tex'); order = BIG + SMALL; pool([[__file__, '--model', i, out] for i in order]); J = {i: json.loads((WORK / f'{i}.model.json').read_text('utf-8')) for i in IDS}; used = {m for j in J.values() for m in j['mats']}
    (out / 'materials.json').write_text(dump({k: {a: b for a, b in v.items() if a not in ('map', 'ao')} for k, v in mats.MATS.items() if k in used}) + '\n', 'utf-8'); (out / 'catalog.json').write_text(dump({i: J[i]['entry'] for i in IDS}) + '\n', 'utf-8'); return J


def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def products(out): out = Path(out); return sorted([*out.glob('*.fbx'), *out.glob('*.json'), *(out / 'tex').glob('*.png')])


def validate(J, again=None):
    """验收：逐个 FBX 重新导入核对，查贴图、图标、面数、几何自检。"""
    import numpy as np
    from PIL import Image
    pool([[__file__, '--audit', i, OUT] for i in BIG + SMALL]); bad, rep = [], {}
    for i in IDS:
        a = json.loads((WORK / f'{i}.audit.json').read_text('utf-8')); j = J[i]; c = {k: v for k, v in j['checks'].items() if k in ('groups',)}; c.update({k: {a_: b_ for a_, b_ in v.items()} for k, v in j['checks'].items() if isinstance(v, dict)}); rep[i] = dict(name=j['entry']['name'], size=j['entry']['size'], tris=j['entry']['tris'], budget=j['budget'], far_tris=j['far'], parts=len(j['entry']['parts']), materials=len(j['mats']), fbx=a['files'], pose_error=a['pose_error'], geometry=c, slivers=a['slivers']); bad += [f'{i}: {p}' for p in a['problems'] + j['problems']]
        if a['files'][f'{i}.fbx']['tris'] != j['entry']['tris'] or not j['budget'][0] <= j['entry']['tris'] <= j['budget'][1]: bad.append(f'{i}: 面数不对')
        if j['far'] and j['far'] > 300: bad.append(f'{i}: 远看简模超过 300 面')
        if i in SMALL and (j['entry']['size'][1] > 1.2): bad.append(f'{i}: 高过 1.2 米')
        if i in BIG and not 3.5 <= j['entry']['size'][1] <= 6: bad.append(f'{i}: 不在 3.5–6 米')
        p = OUT / 'icons' / f'{i}.png'
        if p.exists():
            im = Image.open(p); al = np.asarray(im.convert('RGBA'))[..., 3]
            if im.size != (512, 512) or im.mode != 'RGBA' or al[0].max() or al[-1].max() or al[:, 0].max() or al[:, -1].max(): bad.append(f'{i}: 图标尺寸或透明边不对')
        else: bad.append(f'{i}: 没有图标')
    T = {}; M = json.loads((OUT / 'materials.json').read_text('utf-8')); pw = lambda n: n & (n - 1) == 0
    for p in sorted((OUT / 'tex').glob('*.png')): w, h = Image.open(p).size; T[p.name] = [w, h, p.stat().st_size]; bad += [f'{p.name}: 尺寸不是 2 的幂或超过 2048'] if not (pw(w) and pw(h) and max(w, h) <= 2048) else []
    tot = sum(t[2] for t in T.values()); bad += ['贴图超过 12 MB'] if tot > 12e6 else []; bad += [f'缺贴图 {m["tex"]}' for m in M.values() if 'tex' in m and m['tex'] not in T]; bad += [f'没人用的贴图 {t}' for t in T if t not in {m.get('tex') for m in M.values()}]
    bl = HERE / 'noise_bodies.blend'; bad += ['.blend 超过 20 MB'] if bl.exists() and bl.stat().st_size > 20e6 else []
    if again and not again['identical']: bad.append(f'重跑不一致：{again["different"]}')
    r = dict(key='noise_bodies', ok=not bad, problems=bad, creatures=rep, textures={k: dict(size=v[:2], bytes=v[2]) for k, v in T.items()}, texture_bytes=tot, materials=len(M), blend_bytes=bl.stat().st_size if bl.exists() else 0, rebuild=again or {}, sha256={str(p.relative_to(OUT)): sha(p)[:16] for p in products(OUT) + sorted((OUT / 'icons').glob('*.png'))})
    (HERE / 'report.json').write_text(dump(r) + '\n', 'utf-8'); print('验收', '全过' if not bad else '有问题：\n  ' + '\n  '.join(bad)); return r


def rebuild():
    """从零再建一份到临时目录，和现有产物逐字节对照。"""
    tmp = WORK / 'again'; shutil.rmtree(tmp, ignore_errors=True); keep = {f.name: f.read_bytes() for f in [*WORK.glob('*.model.json'), *WORK.glob('*.expect')]}; models(tmp)
    for n, b in keep.items(): (WORK / n).write_bytes(b)
    a, b = ({p.relative_to(o).as_posix(): sha(p) for p in products(o)} for o in (OUT, tmp)); diff = sorted(k for k in set(a) | set(b) if a.get(k) != b.get(k)); shutil.rmtree(tmp); print('重跑对照', len(a), '个文件', '全部一致' if not diff else f'不一致：{diff}'); return dict(compared=len(a), identical=not diff, different=diff)


def main(a):
    t0 = time.time(); fast = '--fast' in a
    if fast: os.environ['NB_FAST'] = '1'
    if '--verify' in a: J = {i: json.loads((WORK / f'{i}.model.json').read_text('utf-8')) for i in IDS}; r = validate(J, rebuild()); return 0 if r['ok'] and r['rebuild']['identical'] else 1
    J = models(OUT); print(f'模型 {time.time() - t0:.0f} 秒')
    if not fast:
        pool([['render.py', i] for i in BIG + SMALL]); pool([['render.py', '--sheets']]); print(f'图标和预览 {time.time() - t0:.0f} 秒')
        pool([[__file__, '--blend', HERE / 'noise_bodies.blend']])
    r = validate(J, None if fast else rebuild()); print(f'总共 {time.time() - t0:.0f} 秒'); return 0 if r['ok'] else 1


if __name__ == '__main__':
    a = sys.argv[1:]
    if a[:1] == ['--model']: job_model(a[1], a[2])
    elif a[:1] == ['--audit']: job_audit(a[1], a[2])
    elif a[:1] == ['--blend']: job_blend(a[1])
    else: sys.exit(main(a))
