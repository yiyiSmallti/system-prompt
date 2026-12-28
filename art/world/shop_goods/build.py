#!/usr/bin/env python3
"""shop_goods：一条命令从零重建 50 件商品的模型、贴图、图标、预览和验收报告。

    python build.py            全部重建（四核约两三分钟）
    python build.py --check    再到临时目录里重建一遍，逐个文件比对哈希，写进 report.json
    PYTHONHASHSEED=0 python build.py --only 甲,乙 [--world 目录]    只补这几件的 FBX 和 catalog.json 里它们自己的行

需要 Python 3.13、bpy 5.2.3、numpy、scipy、pillow、fonttools。随机种子固定，不联网，不需要显卡。
"""
import argparse
import hashlib
import json
import math
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
KEY = 'shop_goods'
ATLAS = 2048
GAP = 4
PAGES = ('food', 'pack')
TEX = {p: f'sg_{p}.png' for p in PAGES}
CPU = max(1, min(4, os.cpu_count() or 1))

# 原样照抄 assets/scenes/cache_sea_deep/export_fbx.py
SETTINGS = dict(axis_forward='-Z', axis_up='Y', apply_scale_options='FBX_SCALE_UNITS',
                bake_space_transform=True, mesh_smooth_type='FACE', object_types={'MESH', 'EMPTY'},
                use_selection=True, add_leaf_bones=False, bake_anim=False, use_mesh_modifiers=True,
                path_mode='STRIP', use_custom_props=True)

sys.dont_write_bytecode = True
sys.path.insert(0, str(HERE))


class Out:
    """产物放哪：默认就是仓库里规定的两个目录；--out 时整套写到别处，用来比对。"""

    def __init__(s, root, tmp):
        s.art = Path(root) / 'art' if root else HERE
        s.game = Path(root) / 'game' if root else REPO / 'game/Assets/SystemPrompt/Resources/World' / KEY
        s.tmp = Path(tmp)
        for d in (s.art / 'preview', s.game / 'tex', s.game / 'icons', s.tmp):
            d.mkdir(parents=True, exist_ok=True)


def kit():
    import sg_all  # noqa: F401  登记全部商品
    import sg_base as B
    import sg_mesh as M
    import sg_paint as P
    return B, M, P


def solid_parts(B, id, q=1.0):
    return [p for p in B.build(id, q) if not p.dress]


def tiles_of(p):
    return {p.tex} if isinstance(p.tex, str) else {str(t) for t in p.tex}


# ---------------------------------------------------------------- 图集

def layout():
    """把模型真正用到的贴图块装进两张图集。能放大就放大，直到一张刚好装满。"""
    B, M, P = kit()
    used = set()
    for id in B.ITEMS:
        for p in solid_parts(B, id):
            used |= tiles_of(p)
    out = {}
    for page in PAGES:
        names = sorted(n for n in used if P.TILES[n]['page'] == page)
        best = None
        for k in range(20, 9, -1):
            size = {n: (round(P.TILES[n]['w'] * k / 10), round(P.TILES[n]['h'] * k / 10)) for n in names}
            where = shelves(size)
            if where:
                best = (k / 10, where)
                break
        assert best, page
        out[page] = best
    return out


def shelves(size):
    """货架式装箱；一张放不下返回 None。"""
    rows, where = [], {}
    for n in sorted(size, key=lambda n: (-size[n][1], -size[n][0], n)):
        w, h = size[n][0] + 2 * GAP, size[n][1] + 2 * GAP
        row = next((r for r in rows if h <= r[1] and r[2] + w <= ATLAS and h >= r[1] * 0.5), None)
        if row is None:
            y = sum(r[1] for r in rows)
            if y + h > ATLAS:
                row = next((r for r in rows if h <= r[1] and r[2] + w <= ATLAS), None)
                if row is None:
                    return None
            else:
                row = [y, h, 0]
                rows.append(row)
        where[n] = (row[2] + GAP, row[0] + GAP, *size[n])
        row[2] += w
    return where


def paint_tile(args):
    import numpy as np
    from PIL import Image
    n, w, h = args
    _, _, P = kit()
    log = []
    P.TEXT_LOG = log
    a = P.paint(n, True)[..., :3]
    P.TEXT_LOG = None
    im = Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8), 'RGB').resize((w, h), Image.LANCZOS)
    return n, np.asarray(im), log


def step_atlas(o):
    import multiprocessing as mp
    import numpy as np
    from PIL import Image
    lay = layout()
    texts = {}
    with mp.Pool(CPU) as pool:
        for page, (k, where) in lay.items():
            img = np.full((ATLAS, ATLAS, 3), 216, np.uint8)
            for n, a, log in pool.imap(paint_tile, [(n, w[2], w[3]) for n, w in where.items()], 4):
                x, y, w, h = where[n]
                img[y - GAP:y + h + GAP, x - GAP:x + w + GAP] = np.pad(a, ((GAP, GAP), (GAP, GAP), (0, 0)), mode='edge')
                if log:
                    texts[n] = log
            Image.fromarray(img, 'RGB').save(o.game / 'tex' / TEX[page], optimize=True)
            print(f'图集 {page}: {len(where)} 块, 放大 {k}')
    (o.tmp / 'texts.json').write_text(json.dumps(texts, ensure_ascii=False, sort_keys=True), 'utf-8')


# ---------------------------------------------------------------- 模型

def mat_name(B, P, p, t):
    """材质名 = 类 + 图集；透明度跟本类不一样的单独一种。"""
    n = f"M_SG_{p.mat}_{'F' if P.TILES[t]['page'] == 'food' else 'P'}"
    a = p.fx.get('alpha')
    if a is not None and B.MATS[p.mat]['kind'] == 'glass' and abs(a - B.MATS[p.mat]['alpha']) > 1e-6:
        n += f'_a{round(a * 100):02d}'
    return n


def mat_entry(B, name):
    cls, page = name.split('_')[2:4]
    m = B.MATS[cls]
    e = dict(kind=m['kind'], color=m['color'], shade=m['shade'], tex=TEX['food' if page == 'F' else 'pack'], night=m.get('night', 0))
    if m['kind'] == 'glass':
        e['alpha'] = int(name.rsplit('_a', 1)[1]) / 100 if '_a' in name else m['alpha']
    return e


def arrays(id, lay):
    """一件商品的网格数据（米）：身体一份，热气一份，会转的零件（fx 里写了 node）各一份、带转轴中心 pivot。"""
    import numpy as np
    B, M, P = kit()
    parts = solid_parts(B, id)
    ao = M.bake_ao(parts, rays=48)
    blue = round((int(hashlib.md5(id.encode()).hexdigest()[:6], 16) % 200 + 28) / 255, 4)
    out = {}
    node = lambda p: p.fx.get('node') or id + ('_steam' if p.mat == 'Steam' else '_mesh')
    for name in sorted({node(p) for p in parts}, key=lambda n: (n[:2] == 'A_', n)):
        V, F, N, UV, C, S, slots, off = [], [], [], [], [], [], [], 0
        for p, a in zip(parts, ao):
            if node(p) != name:
                continue
            tri = p.v[p.f]
            ar = np.linalg.norm(np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]), axis=1)
            ok = ar > 1e-7
            tx = np.array([p.tex] * p.tris) if isinstance(p.tex, str) else np.asarray(p.tex, str)
            uv = M.uv01(p.uv)
            q = np.zeros_like(uv)
            sl = np.zeros(p.tris, int)
            for t in np.unique(tx):
                m = tx == t
                x, y, w, h = lay[P.TILES[t]['page']][1][str(t)]
                q[m, :, 0] = (x + uv[m, :, 0] * w) / ATLAS
                q[m, :, 1] = 1 - (y + (1 - uv[m, :, 1]) * h) / ATLAS
                mn = mat_name(B, P, p, str(t))
                if mn not in slots:
                    slots.append(mn)
                sl[m] = slots.index(mn)
            f = p.f[ok]
            use, inv = np.unique(f, return_inverse=True)
            V.append(p.v[use] * 0.01)
            F.append(inv.reshape(-1, 3) + off)
            off += len(use)
            N.append(p.normals()[ok])
            UV.append(q[ok])
            C.append(np.asarray(a)[ok])
            S.append(sl[ok])
        hub = [p.v[np.unique(p.f)] * 0.01 for p in parts if node(p) == name and p.fx.get('pivot')]
        out[name] = dict(v=np.concatenate(V), f=np.concatenate(F), n=np.concatenate(N), uv=np.concatenate(UV),
                         ao=np.concatenate(C), slot=np.concatenate(S), slots=slots, blue=blue, pivot=(hub[0].min(0) + hub[0].max(0)) / 2 if hub else np.zeros(3))
    return out


def fixed_time():
    """导出器会写当前时间，换成固定时间；对象号由 hash() 来，靠 PYTHONHASHSEED=0 固定。"""
    import datetime
    from io_scene_fbx import export_fbx_bin as X
    if not hasattr(X, '_sg'):
        X._sg = X.fbx_header_elements
        X.fbx_header_elements = lambda root, data, time=None: X._sg(root, data, time=datetime.datetime(2026, 1, 1))


def preview_material(bpy, name, e, images):
    """预览材质：N·L 一刀切两段，亮 = color×贴图，暗 = shade×贴图，再乘顶点色 R。"""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    t, n = m.node_tree, m.node_tree.nodes
    n.clear()
    lin = lambda h: tuple((c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4) for c in (int(h[i:i + 2], 16) / 255 for i in (1, 3, 5))) + (1,)

    def node(kind, x, y, **kw):
        d = n.new(kind)
        d.location = (x, y)
        for k, v in kw.items():
            setattr(d, k, v)
        return d
    tex = node('ShaderNodeTexImage', -900, 200, image=images[e['tex']])
    dif = node('ShaderNodeBsdfDiffuse', -900, -100)
    rgb = node('ShaderNodeShaderToRGB', -700, -100)
    ramp = node('ShaderNodeValToRGB', -500, -100)
    ramp.color_ramp.interpolation = 'CONSTANT'
    ramp.color_ramp.elements[1].position = 0.06
    two = node('ShaderNodeMix', -200, 0, data_type='RGBA')
    two.inputs[6].default_value, two.inputs[7].default_value = lin(e['shade']), lin(e['color'])
    mul = node('ShaderNodeMix', 0, 100, data_type='RGBA', blend_type='MULTIPLY')
    mul.inputs[0].default_value = 1
    col = node('ShaderNodeVertexColor', -900, -300, layer_name='Col')
    sep = node('ShaderNodeSeparateColor', -700, -300)
    ao = node('ShaderNodeMix', 200, 100, data_type='RGBA', blend_type='MULTIPLY')
    ao.inputs[0].default_value = 1
    em = node('ShaderNodeEmission', 400, 100)
    end = node('ShaderNodeOutputMaterial', 800, 100)
    L = t.links.new
    L(dif.outputs[0], rgb.inputs[0])
    L(rgb.outputs[0], ramp.inputs[0])
    L(ramp.outputs[0], two.inputs[0])
    L(two.outputs[2], mul.inputs[6])
    L(tex.outputs[0], mul.inputs[7])
    L(col.outputs[0], sep.inputs[0])
    L(mul.outputs[2], ao.inputs[6])
    L(sep.outputs[0], ao.inputs[7])
    L(ao.outputs[2], em.inputs[0])
    if e['kind'] == 'glass':
        tr = node('ShaderNodeBsdfTransparent', 400, -60)
        mx = node('ShaderNodeMixShader', 600, 60)
        mx.inputs[0].default_value = e['alpha']
        L(tr.outputs[0], mx.inputs[1])
        L(em.outputs[0], mx.inputs[2])
        L(mx.outputs[0], end.inputs[0])
        m.surface_render_method = 'BLENDED'
        m.use_backface_culling = True
    else:
        L(em.outputs[0], end.inputs[0])
        m.use_backface_culling = True
    return m


def preview_materials(bpy, mats, tex):
    images = {}
    for f in TEX.values():
        images[f] = bpy.data.images.load(str(tex / f))
        images[f].name = f
    return {n: preview_material(bpy, n, e, images) for n, e in mats.items()}


def one_model(bpy, id, data, bm, path):
    """一件商品：建网格、写 FBX。返回根节点和 catalog.json 里的那一条。"""
    import numpy as np
    B, M, P = kit()
    it, sc = B.ITEMS[id], bpy.context.scene
    c = bpy.data.collections.new(it['cat'] + '_' + id)
    sc.collection.children.link(c)
    root = bpy.data.objects.new(id, None)
    root.empty_display_size = 0.05
    c.objects.link(root)
    obs = [root]
    for name, a in data.items():
        me = bpy.data.meshes.new(name)
        T = len(a['f'])
        me.vertices.add(len(a['v']))
        me.vertices.foreach_set('co', (a['v'] - a['pivot']).astype(np.float32).ravel())
        me.loops.add(3 * T)
        me.loops.foreach_set('vertex_index', a['f'].astype(np.int32).ravel())
        me.polygons.add(T)
        me.polygons.foreach_set('loop_start', np.arange(0, 3 * T, 3, dtype=np.int32))
        for s in a['slots']:
            me.materials.append(bm[s])
        me.polygons.foreach_set('material_index', a['slot'].astype(np.int32))
        me.update(calc_edges=True)
        assert not me.validate(), f'{name} 有坏面'
        uv = me.uv_layers.new(name='UVMap')
        uv.data.foreach_set('uv', a['uv'].astype(np.float32).ravel())
        col = me.color_attributes.new(name='Col', type='BYTE_COLOR', domain='CORNER')
        r = a['ao'].reshape(-1)
        rgba = np.stack([r, np.zeros_like(r), np.full_like(r, a['blue']), np.ones_like(r)], 1)
        col.data.foreach_set('color_srgb', rgba.astype(np.float32).ravel())
        me.polygons.foreach_set('use_smooth', np.ones(T, bool))
        me.normals_split_custom_set(a['n'].reshape(-1, 3).astype(np.float32))
        ob = bpy.data.objects.new(name, me)
        c.objects.link(ob)
        ob.location = a['pivot']
        ob.parent = root
        obs.append(ob)
    bpy.context.view_layer.update()
    bpy.ops.object.select_all(action='DESELECT')
    for ob in obs:
        ob.select_set(True)
    bpy.context.view_layer.objects.active = root
    bpy.ops.export_scene.fbx(filepath=str(path), **SETTINGS)
    v = np.vstack([a['v'] for n, a in data.items() if not n.endswith('_steam')])
    size = v.max(0) - v.min(0)
    lamps = []
    for l in it['lamps']:
        # 灯放在发光件中间、往前挪 3 厘米；写成 Unity 坐标：x 反号、z 朝前
        g = np.vstack([p.v[p.f].reshape(-1, 3) for p in solid_parts(B, id) if p.mat in ('Glow', 'Holo')]) * 0.01
        q = (g.min(0) + g.max(0)) / 2
        lamps.append(dict(pos=[round(float(-q[0]), 3) + 0.0, round(float(q[2]), 3), round(float(-g[:, 1].min()) + 0.03, 3)], color=l['color'], range=l['range']))
    e = dict(name=it['name']) if it['named'] else {}
    return root, dict(e, size=[round(float(size[0]), 3), round(float(size[2]), 3), round(float(size[1]), 3)], collider=it['collider'], sits=[], lamps=lamps)


def step_only(ids, world):
    """只补这几件：写它们自己的 FBX，往 catalog.json 里插它们自己的行。
    图集、材质表和别的 FBX 都不碰，所以只能用图集里已有的格子、材质表里已有的材质，缺了就停。"""
    B, M, P = kit()
    lay = layout()
    rows = json.loads((world / 'catalog.json').read_text('utf-8'))
    old = {t for i in B.ITEMS if i in rows for p in solid_parts(B, i) for t in tiles_of(p)}
    for id in ids:
        new = {t for p in solid_parts(B, id) for t in tiles_of(p)} - old
        assert not new, f'{id} 用了图集里没有的格子 {sorted(new)}'
    data = {id: arrays(id, lay) for id in ids}
    mats = json.loads((world / 'materials.json').read_text('utf-8'))
    lack = {s for d in data.values() for a in d.values() for s in a['slots']} - set(mats)
    assert not lack, f'材质表里没有 {sorted(lack)}'
    import bpy
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.unit_settings.system, sc.unit_settings.scale_length = 'METRIC', 1
    fixed_time()
    bm = preview_materials(bpy, mats, world / 'tex')
    for id in ids:
        rows[id] = one_model(bpy, id, data[id], bm, world / f'{id}.fbx')[1]
        print(id, rows[id]['size'], sum(len(a['f']) for a in data[id].values()), '面', f"最暗 {min(a['ao'].min() for a in data[id].values()):.2f}")
    dump(world / 'catalog.json', {id: rows[id] for id in B.ITEMS if id in rows})


def step_models(o):
    import multiprocessing as mp
    import pickle
    B, M, P = kit()
    lay = layout()
    with mp.Pool(CPU) as pool:                      # 先算完再载入 bpy，免得带着它分叉
        data = dict(zip(B.ITEMS, pool.starmap(arrays, [(id, lay) for id in B.ITEMS], 2)))
    (o.tmp / 'arrays.pkl').write_bytes(pickle.dumps(data))
    import bpy
    import numpy as np
    from mathutils import Euler
    names = sorted({s for d in data.values() for a in d.values() for s in a['slots']})
    mats = {n: mat_entry(B, n) for n in names}
    dump(o.game / 'materials.json', mats)

    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.unit_settings.system, sc.unit_settings.scale_length = 'METRIC', 1
    fixed_time()
    bm = preview_materials(bpy, mats, o.game / 'tex')
    catalog, roots = {}, {}
    for id in B.ITEMS:
        roots[id], catalog[id] = one_model(bpy, id, data[id], bm, o.game / f'{id}.fbx')
    dump(o.game / 'catalog.json', catalog)

    # .blend 里按分类摆成一排排货架，方便打开看
    cols, x, y, cat = 10, 0, 0, None
    for id, it in B.ITEMS.items():
        if x == cols or (cat is not None and cat != it['cat']):
            x, y = 0, y + 1
        cat = it['cat']
        roots[id].location = ((x - cols / 2 + 0.5) * 0.45, y * 0.5, 0)
        x += 1
    sun = bpy.data.objects.new('Sun', bpy.data.lights.new('Sun', 'SUN'))
    sun.data.energy = 3.2
    sun.rotation_euler = Euler((math.radians(42), math.radians(-28), 0))
    sc.collection.objects.link(sun)
    cam = bpy.data.objects.new('Camera', bpy.data.cameras.new('Camera'))
    cam.data.lens = 50
    cam.location, cam.rotation_euler = (0, -4.3, 4.6), Euler((math.radians(50), 0, 0))
    sc.collection.objects.link(cam)
    sc.camera = cam
    w = bpy.data.worlds.new('World')
    sc.world = w
    w.color = (0.86, 0.90, 0.97)
    sc.render.engine = 'BLENDER_EEVEE'
    sc.view_settings.view_transform = 'Standard'
    sc.render.resolution_x, sc.render.resolution_y = 1920, 1080
    bpy.context.preferences.filepaths.save_version = 0
    dst = o.art / f'{KEY}.blend'
    bpy.ops.wm.save_as_mainfile(filepath=str(dst), compress=True, relative_remap=True)
    h = hashlib.sha256()
    for id in data:
        for a in data[id].values():
            for k in ('v', 'f', 'n', 'uv', 'ao', 'slot', 'pivot'):
                h.update(np.round(np.asarray(a[k], float), 6).tobytes())
    (o.tmp / 'mesh_hash.txt').write_text(h.hexdigest())
    print('模型', len(data), '件')


def dump(path, obj):
    """一条一行，方便看差异。"""
    rows = [f'  {json.dumps(k, ensure_ascii=False)}: {json.dumps(v, ensure_ascii=False)}' for k, v in obj.items()]
    Path(path).write_text('{\n' + ',\n'.join(rows) + '\n}\n', 'utf-8')


# ---------------------------------------------------------------- 图标

def step_icons(o):
    import multiprocessing as mp
    import sg_icon as I
    ids = list(I.B.ITEMS)
    with mp.Pool(CPU) as pool:
        box = dict(pool.imap_unordered(I.save_icon, [(i, str(o.game / 'icons' / f'{i}.png'), 512, 4) for i in ids]))
    (o.tmp / 'icons.json').write_text(json.dumps({i: box[i] for i in ids}))
    print('图标', len(box), '张')


def step_verify(o):
    import sg_verify
    sg_verify.run(o, SETTINGS)


def step_preview(o):
    import sg_sheet
    sg_sheet.run(o)


STEPS = dict(atlas=step_atlas, models=step_models, icons=step_icons, verify=step_verify, preview=step_preview)


def spawn(step, root, tmp):
    cmd = [sys.executable, '-W', 'ignore', str(Path(__file__).resolve()), '--step', step, '--tmp', str(tmp)] + (['--out', str(root)] if root else [])
    return subprocess.Popen(cmd, env=dict(os.environ, PYTHONHASHSEED='0', PYTHONDONTWRITEBYTECODE='1', OMP_NUM_THREADS='1'))


def run_all(steps, root, tmp):
    t = time.time()
    for group in (['atlas'], ['models', 'icons'], ['verify'], ['preview']):
        ps = [(s, spawn(s, root, tmp)) for s in group if s in steps]
        bad = [s for s, p in ps if p.wait()]
        if bad:
            sys.exit(f'这几步没跑通：{bad}')
        if ps:
            print(f"[{time.time() - t:5.0f}s] {'、'.join(s for s, _ in ps)} 完成", flush=True)


def files(o):
    out = {}
    for p in sorted(o.game.rglob('*')) + sorted((o.art / 'preview').glob('*')):
        if p.is_file() and p.suffix != '.meta':
            out[('game/' + str(p.relative_to(o.game))) if o.game in p.parents else 'preview/' + p.name] = hashlib.sha256(p.read_bytes()).hexdigest()
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--step', choices=STEPS)
    ap.add_argument('--steps', default='atlas,models,icons,verify,preview', help='只跑其中几步')
    ap.add_argument('--out')
    ap.add_argument('--tmp')
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--only', help='只补这几件，逗号隔开')
    ap.add_argument('--world', help='--only 时成品在哪个目录（里面已有 tex、materials.json、catalog.json）')
    a = ap.parse_args()
    if a.only:
        assert os.environ.get('PYTHONHASHSEED') == '0', '先 export PYTHONHASHSEED=0，FBX 里的对象号才固定'
        return step_only(a.only.split(','), Path(a.world) if a.world else REPO / 'game/Assets/SystemPrompt/Resources/World' / KEY)
    if a.step:
        return STEPS[a.step](Out(a.out, a.tmp))
    tmp = Path(a.tmp or tempfile.mkdtemp(prefix='shop_goods_'))
    if not a.check:
        run_all(a.steps.split(','), a.out, tmp)
    else:
        root = tmp / 'again'
        run_all(['atlas', 'models', 'icons', 'verify', 'preview'], root, tmp / 'work')
        x, y = files(Out(None, tmp)), files(Out(root, tmp))
        diff = sorted(k for k in x.keys() | y.keys() if x.get(k) != y.get(k))
        rep = json.loads((HERE / 'report.json').read_text('utf-8'))
        rep['rebuild'] = dict(files=len(x), different=diff, same_mesh=rep['mesh_hash'] == (tmp / 'work/mesh_hash.txt').read_text(),
                              note='.blend 里带内存地址，不能逐字节比，改比网格数据的哈希')
        rep['ok'] = rep['ok'] and not diff and rep['rebuild']['same_mesh']
        (HERE / 'report.json').write_text(json.dumps(rep, ensure_ascii=False, indent=1) + '\n', 'utf-8')
        print('重跑一致' if not diff else f'不一致：{diff}')
    if not a.tmp:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == '__main__':
    main()
