"""花木 plants：一条命令从零重建全部产物。

    python build.py                贴图 → 网格 → FBX → materials/catalog.json → plants.blend → 验收 → 预览
    python build.py --no-preview   只要产物和验收，不渲预览
    python build.py --twice        另外从零再造一遍到临时目录，逐个文件比哈希，结果写进 report.json

环境：Python 3.13，bpy==5.2.3 numpy scipy pillow。随机种子全部由名字推出，FBX 时间戳写死，重跑逐字节一致。
重活分给几个子进程并行（同一个脚本带 --stage 再起一份）。
"""
import argparse, hashlib, json, os, subprocess, sys, tempfile, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
GAME = HERE.parents[2] / 'game/Assets/SystemPrompt/Resources/World/plants'
sys.path.insert(0, str(HERE))
ENV = dict(os.environ, PYTHONHASHSEED='0', PYTHONDONTWRITEBYTECODE='1')          # FBX 的 UUID 由 hash() 来，种子要固定
sys.dont_write_bytecode = True

# assets/scenes/cache_sea_deep/export_fbx.py 的导出设置，原样照抄
SETTINGS = dict(axis_forward='-Z', axis_up='Y', apply_scale_options='FBX_SCALE_UNITS',
                bake_space_transform=True, mesh_smooth_type='FACE', object_types={'MESH', 'EMPTY'},
                use_selection=True, add_leaf_bones=False, bake_anim=False, use_mesh_modifiers=True,
                path_mode='STRIP', use_custom_props=True)

# 分给四个进程的单件，按耗时配平
GROUPS = ('sakura_a,sakura_young,tree_green_a,ginkgo,bush_round,potted_a', 'sakura_b,tree_green_b,maple,hedge,flowers_a,flowers_b,ivy',
          'sakura_c,pine,bamboo,grass,lotus,potted_b', 'sakura_big,willow,wisteria,potted_c')
SHOTS = ('01_avenue,02_avenue_walk,13_avenue_up,11_avenue_top,12_avenue_clay', '09_avenue_night,05_shrine', '03_yard,10_yard_night,04_home,08_pergola', '06_river,07_street')

# 规定：高、宽、深的范围（米）和近景面数上限
TREE, H1 = 8000, lambda h: (h - .02, h + .02)
SPEC = {'sakura_a': ((6, 7.5), (6, 7), (6, 7), TREE), 'sakura_b': ((6, 7.5), (6, 7), (6, 7), TREE), 'sakura_c': ((6, 7.5), (6, 7), (6, 7), TREE),
        'sakura_young': (H1(4), None, None, 2500), 'sakura_big': (H1(11), (12.5, 13.5), (12.5, 13.5), TREE), 'tree_green_a': (H1(7), None, None, TREE), 'tree_green_b': (H1(7), None, None, TREE),
        'pine': (H1(8), None, None, TREE), 'ginkgo': (H1(7), None, None, TREE), 'maple': (H1(6), None, None, TREE), 'willow': (H1(8), None, None, TREE), 'bamboo': (H1(6), None, None, TREE),
        'bush_round': (H1(.8), H1(1), H1(1), 600), 'hedge': (H1(.9), H1(2), H1(.7), 600), 'flowers_a': (H1(.3), H1(1), H1(1), 200), 'flowers_b': (H1(.3), H1(1), H1(1), 200), 'grass': (H1(.3), H1(.6), H1(.6), 200),
        'wisteria': (None, None, None, 600), 'ivy': (H1(2.5), H1(2), None, 600), 'lotus': (None, None, None, 1200), 'potted_a': (None, None, None, 1200), 'potted_b': (None, None, None, 1200), 'potted_c': (None, None, None, 1200)}


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def parallel(jobs):
    """并行跑子进程：jobs=[(名字, [命令行参数])]。有失败就把输出打出来并退出。"""
    ps = [(n, subprocess.Popen([sys.executable, *map(str, c)], env=ENV, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)) for n, c in jobs]
    bad = []
    for n, p in ps:
        out = p.communicate()[0]
        for l in out.splitlines():
            if l.startswith(('  [', 'SHOT')):
                print('   ', l)
        if p.returncode:
            bad.append(f'==== {n} 失败（{p.returncode}）\n{out[-4000:]}')
    if bad:
        sys.exit('\n'.join(bad))


# ------------------------------------------------------------------ 导出
def stage_fbx(out, ids):
    import datetime, types
    import bpy
    import grow, look
    from io_scene_fbx import export_fbx_bin

    class Fixed(datetime.datetime):
        @classmethod
        def now(cls, tz=None):
            return cls(2026, 1, 1)
    export_fbx_bin.datetime = types.SimpleNamespace(datetime=Fixed)
    for i in ids:
        for name, m in zip((i, i + '_far'), grow.ASSETS[i][0]()):
            if m is None:
                continue
            sc = look.reset()
            root = bpy.data.objects.new(name, None)
            ob = bpy.data.objects.new('V_' + name, look.mesh_from('V_' + name, m.arrays(), look.plant_materials()))
            for o in (root, ob):
                sc.collection.objects.link(o); o.select_set(True)
            ob.parent = root
            bpy.context.view_layer.update()
            bpy.context.view_layer.objects.active = root
            bpy.ops.export_scene.fbx(filepath=str(Path(out) / f'{name}.fbx'), **SETTINGS)


def products(out, procs=4):
    """贴图、FBX、materials.json 造到 out。"""
    out = Path(out); (out / 'tex').mkdir(parents=True, exist_ok=True)
    t = time.time()
    parallel([('贴图', [HERE / 'paint.py', out / 'tex'])]); print(f'贴图 {time.time() - t:.0f} 秒', flush=True); t = time.time()
    (out / 'tex/cells.json').unlink(missing_ok=True)
    parallel([(g, [HERE / 'build.py', '--stage', 'fbx', out, g]) for g in GROUPS]); print(f'FBX {time.time() - t:.0f} 秒', flush=True)
    from look import MATERIALS
    (out / 'materials.json').write_text(json.dumps(MATERIALS, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')


# ------------------------------------------------------------------ plants.blend
def stage_blend(out):
    import bpy
    from mathutils import Vector
    import grow, look
    sc = look.reset()
    bpy.context.preferences.filepaths.save_version = 0
    mats = look.plant_materials(Path(out) / 'tex')
    cols = {}
    for n in ('近景', '远景_far', '预览地面'):
        cols[n] = bpy.data.collections.new(n); sc.collection.children.link(cols[n])

    def place(name, m, loc, col):
        root = bpy.data.objects.new(name, None); root.empty_display_size = .3
        ob = bpy.data.objects.new('V_' + name, look.mesh_from('V_' + name, m.arrays(), mats))
        for o in (root, ob):
            cols[col].objects.link(o)
        ob.parent = root; root.location = loc
    x = y = 0.
    for i in grow.ASSETS:
        m, f = grow.ASSETS[i][0]()
        P = m.arrays()['P']; w = P[:, 0].max() - P[:, 0].min()
        if f:
            x += w / 2; place(i, m, (x, 0, 0), '近景'); place(i + '_far', f, (x, 18, 0), '远景_far'); x += w / 2 + 1.5
        else:
            y += w / 2; place(i, m, (y * 2.4, -9, 2.4 if i == 'wisteria' else 0), '近景'); y += w / 2 + .9
    g = bpy.data.meshes.new('地面'); g.from_pydata([(-20, -25, -.03), (x + 20, -25, -.03), (x + 20, 60, -.03), (-20, 60, -.03)], [], [(0, 1, 2, 3)])
    g.materials.append(look.toon(bpy.data.materials.new('Preview_Ground'), look.hex3('#DCE8C8'), look.hex3('#ABB8D2')))
    cols['预览地面'].objects.link(bpy.data.objects.new('地面', g))
    cam = bpy.data.objects.new('相机', bpy.data.cameras.new('相机')); cols['预览地面'].objects.link(cam); sc.camera = cam
    cam.location = (x / 2, -58, 14); cam.rotation_euler = (Vector((x / 2, 4, 2)) - cam.location).to_track_quat('-Z', 'Y').to_euler(); cam.data.lens = 26
    w = bpy.data.worlds.new('天空'); sc.world = w; w.use_nodes = True
    bg = w.node_tree.nodes.get('Background') or w.node_tree.nodes.new('ShaderNodeBackground')
    bg.inputs[0].default_value = (.33, .60, .92, 1)
    sc.view_settings.view_transform = 'Standard'
    for im in bpy.data.images:
        if im.source == 'FILE':
            im.pack(); im.filepath = im.filepath_raw = '//' + Path(im.filepath).name
    bpy.ops.wm.save_as_mainfile(filepath=str(HERE / 'plants.blend'), compress=True)


# ------------------------------------------------------------------ 验收
def components(P, T):
    """按位置焊接后的连通块编号（每个三角形一个）。"""
    import numpy as np
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    _, w = np.unique(np.round(P, 5), axis=0, return_inverse=True)
    w = w.ravel(); t = w[T]; n = w.max() + 1
    _, lab = connected_components(coo_matrix((np.ones(len(t) * 2), (np.r_[t[:, 0], t[:, 1]], np.r_[t[:, 1], t[:, 2]])), (n, n)), directed=False)
    return lab[t[:, 0]]


def geometry(i, a, opaque):
    """几何自查：零面积、重复面、反面、共面重叠、离地或离枝的飘块、贴图拉伸。"""
    import numpy as np
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    from scipy.spatial import cKDTree
    from grow import ATLAS, BARK_W, BARK_H
    P, T, M = a['P'], a['T'], np.array(a['M'])
    V = P[T]; e1, e2 = V[:, 1] - V[:, 0], V[:, 2] - V[:, 0]
    n = np.cross(e1, e2); ar = np.linalg.norm(n, axis=1); n = n / np.maximum(ar, 1e-12)[:, None]
    out = dict(zero_area=int((ar / 2 < 1e-9).sum()))
    k = np.sort(np.unique(np.round(P, 5), axis=0, return_inverse=True)[1].ravel()[T], 1)
    out['duplicate'] = int(len(k) - len(np.unique(k, axis=0)))
    op = np.isin(M, opaque)
    out['reversed'] = int(((n * a['N'][T].mean(1)).sum(1)[op] < -.05).sum())
    # 共面重叠：不同块的两个面，法线平行、间距不到 1 毫米、中心挨着
    lab, c, r = components(P, T), V.mean(1), np.sqrt(ar)
    q = cKDTree(c).query_pairs(.16, output_type='ndarray')
    if len(q):
        x, y = q.T
        s = (lab[x] != lab[y]) & (np.abs((n[x] * n[y]).sum(1)) > .9998) & (np.abs(((c[y] - c[x]) * n[x]).sum(1)) < .001) & (np.linalg.norm(c[y] - c[x], axis=1) < .3 * np.minimum(r[x], r[y]))
        out['coplanar'] = int(s.sum())
    else:
        out['coplanar'] = 0
    # 飘块：每个三角形按 thr 的间距撒点，块间最近距离在 thr 以内算连着；每一串都要连到地面（或墙、藤架、水面）
    thr = .13 if np.ptp(P[:, 2]) > 3 else .05
    div = np.ceil(np.linalg.norm(V - np.roll(V, 1, 1), axis=2).max(1) / thr).astype(int).clip(1, 40)
    S, L = [], []
    for d in np.unique(div):
        b = np.array([(x, y, d - x - y) for x in range(d + 1) for y in range(d + 1 - x)]) / d
        s = div == d
        S.append(np.einsum('kb,nbi->nki', b, V[s]).reshape(-1, 3)); L.append(np.repeat(lab[s], len(b)))
    S, L = np.concatenate(S), np.concatenate(L)
    _, one = np.unique(np.c_[np.round(S / thr * 2), L].astype(int), axis=0, return_index=True)          # 同一块里挤在一起的点只留一个
    S, L = S[one], L[one]
    u, L = np.unique(L, return_inverse=True); L = L.ravel()
    pr = cKDTree(S).query_pairs(thr, output_type='ndarray')
    g = L[pr]; g = np.unique(g[g[:, 0] != g[:, 1]], axis=0)
    _, isl = connected_components(coo_matrix((np.ones(len(g)), (g[:, 0], g[:, 1])), (len(u), len(u))), directed=False)
    base = {'wisteria': S[:, 2] > -.06, 'ivy': (S[:, 1] > -.05) | (S[:, 2] < .05), 'lotus': np.abs(S[:, 2]) < .05}.get(i, S[:, 2] < .05)
    out['floating'] = int(len(set(isl.tolist()) - set(isl[L[base]].tolist())))
    # 贴图拉伸：每米多少像素，横竖差几倍
    st = {}
    for m in dict.fromkeys(a['M']):
        s = (M == m) & (ar > 1e-7)
        W, Hh = (BARK_W, BARK_H) if m in opaque else (ATLAS, ATLAS)
        uv = a['UV'][T[s]] * [W, Hh]
        b1 = e1[s] / np.linalg.norm(e1[s], axis=1)[:, None]; b2 = np.cross(n[s], b1)
        X = np.stack([np.stack([(e1[s] * b1).sum(1), (e2[s] * b1).sum(1)], -1), np.stack([(e1[s] * b2).sum(1), (e2[s] * b2).sum(1)], -1)], 1)
        U = np.stack([uv[:, 1] - uv[:, 0], uv[:, 2] - uv[:, 0]], -1)
        sv = np.linalg.svd(U @ np.linalg.inv(X), compute_uv=False)
        good = sv[:, 1] > 1e-3
        w = ar[s][good]; o = np.argsort(sv[good, 0] / sv[good, 1]); cw = np.cumsum(w[o]) / max(w.sum(), 1e-9)
        ratio = (sv[good, 0] / sv[good, 1])[o]
        st[m] = dict(px_per_m=int(np.median(np.sqrt(sv[good].prod(1)))) if good.any() else 0, stretch_p50=round(float(ratio[np.searchsorted(cw, .5)]), 2) if good.any() else 0, stretch_p90=round(float(ratio[min(np.searchsorted(cw, .9), len(ratio) - 1)]), 2) if good.any() else 0)
    out['texture'] = st
    return out


def model_transforms(path):
    """直接读 FBX 二进制：每个物体写了哪些不是单位的平移、旋转、缩放。"""
    from io_scene_fbx import parse_fbx
    tree, _ = parse_fbx.parse(str(path))
    out = {}
    for e in next(e for e in tree.elems if e.id == b'Objects').elems:
        if e.id == b'Model':
            pr = next(q for q in e.elems if q.id == b'Properties70')
            out[e.props[1].decode().split('\x00')[0]] = {q.props[0].decode(): list(q.props[-3:]) for q in pr.elems if q.props[0] in (b'Lcl Translation', b'Lcl Rotation', b'Lcl Scaling')
                                                         and max(abs(v - (q.props[0] == b'Lcl Scaling')) for v in q.props[-3:]) > 1e-6}
    return out


def check_fbx(name, i, m, path, mats, far):
    """在空场景里重新导入一个 FBX，和生成器的数据逐项核对。"""
    import bpy
    import numpy as np
    import look
    bad = []
    def ok(c, msg):
        if not c:
            bad.append(f'{name}: {msg}')
    look.reset()
    bpy.ops.import_scene.fbx(filepath=str(path), use_custom_normals=True)
    bpy.context.view_layer.update()
    obs = list(bpy.context.scene.objects); roots = [o for o in obs if o.parent is None]; ms = [o for o in obs if o.type == 'MESH']
    ok(len(roots) == 1 and roots[0].type == 'EMPTY' and roots[0].name == name, '根不是单个同名 Empty')
    ok(len(ms) == 1 and len(obs) == 2 and ms[0].parent == roots[0], '网格没有直接挂在根下')
    tr = model_transforms(path)
    ok(set(tr) == {name, 'V_' + name}, f'FBX 里的物体 {sorted(tr)}'); ok(not any(tr.values()), f'FBX 里有没应用的变换 {tr}')
    me, a = ms[0].data, m.arrays()
    n = len(me.loops)
    vi, co, no, uv, tot = np.empty(n, np.int32), np.empty(len(me.vertices) * 3, np.float32), np.empty(n * 3, np.float32), np.empty(n * 2, np.float32), np.empty(len(me.polygons), np.int32)
    me.loops.foreach_get('vertex_index', vi); me.vertices.foreach_get('co', co); me.corner_normals.foreach_get('vector', no); me.polygons.foreach_get('loop_total', tot)
    tris = len(me.polygons)
    ok((tot == 3).all(), '没有三角化'); ok(tris == len(a['T']), f"面数 {tris} 和生成器 {len(a['T'])} 对不上")
    names = [s.material.name for s in ms[0].material_slots]; mi = np.empty(tris, np.int32); me.polygons.foreach_get('material_index', mi)
    ok(all(x in mats for x in names), f'材质名不在 materials.json：{names}'); ok(len(names) <= 2, f'材质槽 {len(names)} 个'); ok(set(mi.tolist()) == set(range(len(names))), '有空的材质槽')
    ok(len(me.uv_layers) == 1, f'UV 层 {len(me.uv_layers)} 个'); me.uv_layers[0].uv.foreach_get('vector', uv)
    ca = me.color_attributes.get('Col'); ok(ca is not None and len(me.color_attributes) == 1, '没有顶点色 Col'); ok(ca.data_type == 'BYTE_COLOR', f'顶点色类型 {ca.data_type}')
    col = np.empty(n * 4, np.float32); ca.data.foreach_get('color_srgb', col); col = col.reshape(-1, 4)
    W = np.array(ms[0].matrix_world)          # 导入器把 Y 朝上转 Z 朝上放在物体矩阵里，乘回去再比
    P, N, UV = (co.reshape(-1, 3) @ W[:3, :3].T + W[:3, 3])[vi], no.reshape(-1, 3) @ np.linalg.inv(W[:3, :3]), uv.reshape(-1, 2)
    N = N / np.linalg.norm(N, axis=1, keepdims=True)
    err = {}
    if tris == len(a['T']):
        t = a['T'].ravel()
        err = dict(pos=float(np.abs(P - a['P'][t]).max()), uv=float(np.abs(UV - a['UV'][t]).max()), col=float(np.abs(col[:, :3] - a['C'][t]).max()), normal_deg=float(np.degrees(np.arccos(np.clip((N * a['N'][t]).sum(1), -1, 1)).max())))
        ok(err['pos'] < 2e-4, f"坐标差 {err['pos']:.5f} 米"); ok(err['uv'] < 1e-4, f"UV 差 {err['uv']:.5f}"); ok(err['col'] < .0045, f"顶点色差 {err['col']:.4f}"); ok(err['normal_deg'] < 1.5, f"法线差 {err['normal_deg']:.2f} 度")
        ok([names[k] for k in mi] == list(a['M']), '材质分配对不上')
    leaf = np.repeat(np.array([mats[names[k]]['kind'] == 'cutout' for k in mi]), 3)
    ok(UV[leaf].size == 0 or (UV[leaf].min() >= 0 and UV[leaf].max() <= 1), '叶子 UV 出格'); ok(leaf.all() or (UV[~leaf][:, 1].min() >= 0 and UV[~leaf][:, 1].max() <= 1), '树皮 V 出格')
    R, G = col[:, 0], col[:, 1]
    ok(R.min() >= .545 and R.max() <= 1, f'R 范围 {R.min():.2f}–{R.max():.2f}'); ok(np.abs(col[:, 3] - 1).max() < 1e-3, 'A 不是 1')
    lo, hi = P.min(0), P.max(0); s = hi - lo
    if i not in ('wisteria', 'ivy', 'lotus') and not leaf.all():
        g0 = G[~leaf & (P[:, 2] < .35)]; ok(g0.size == 0 or g0.max() < .02, f'树根在晃（G={g0.max() if g0.size else 0:.2f}）')
    ok(G.max() > .1 or i == 'ivy', '梢头不晃')
    ground = {'wisteria': abs(hi[2]) < .002, 'ivy': hi[1] <= 0 and lo[2] >= -.001, 'lotus': lo[2] > -.03}.get(i, abs(lo[2]) < .002)
    ok(ground, f'没贴在原点平面上：z {lo[2]:.3f}–{hi[2]:.3f}')
    cap = 300 if far else SPEC[i][3]
    ok(tris <= cap, f'{tris} 面，超过 {cap}')
    if not far:
        for lab, v, lim in zip('高宽深', (s[2], s[0], s[1]), SPEC[i][:3]):
            ok(lim is None or lim[0] <= v <= lim[1], f'{lab} {v:.2f}，规定 {lim}')
    geo = geometry(i, a, [x for x in mats if mats[x]['kind'] == 'opaque'])
    for k, msg in (('zero_area', '零面积面'), ('duplicate', '重复面'), ('reversed', '反面'), ('coplanar', '共面重叠'), ('floating', '飘着的块')):
        ok(geo[k] == 0, f'{geo[k]} 处{msg}')
    return dict(tris=tris, size=[round(float(v), 3) for v in (s[0], s[2], s[1])], materials=names, ao=[round(float(R.min()), 2), round(float(R.max()), 2)], sway=[round(float(G.min()), 2), round(float(G.max()), 2)],
                import_error={k: round(v, 6) for k, v in err.items()}, **geo), bad


def stage_verify(out, tmp, ids):
    import grow
    out = Path(out); mats = json.loads((out / 'materials.json').read_text(encoding='utf-8'))
    rep = {}
    for i in ids:
        m, f = grow.ASSETS[i][0]()
        r, bad = check_fbx(i, i, m, out / f'{i}.fbx', mats, False)
        rep[i] = dict(near=r)
        if f:
            rep[i]['far'], b2 = check_fbx(i + '_far', i, f, out / f'{i}_far.fbx', mats, True); bad += b2
        if grow.ASSETS[i][1] == 'cylinder':       # 碰撞半径对着树干实测：离地 0.2–1.6 米内树皮离中轴的距离
            import numpy as np
            a = m.arrays(); s = np.array(a['M']) == grow.BARKM; p = a['P'][a['T'][s]].reshape(-1, 3); p = p[(p[:, 2] > .2) & (p[:, 2] < 1.6)]
            rep[i]['trunk_measured'] = [round(float(v), 3) for v in np.percentile(np.hypot(p[:, 0], p[:, 1]), [50, 90, 100])] if len(p) else None
        rep[i]['problems'] = bad
    (Path(tmp) / f'{ids[0]}.json').write_text(json.dumps(rep, ensure_ascii=False))


def verify(out, tmp, extra=None):
    """并行验收，写 catalog.json 和 report.json。返回问题清单。"""
    import grow
    from PIL import Image
    out = Path(out); tmp = Path(tmp)
    parallel([(g, [HERE / 'build.py', '--stage', 'verify', out, tmp, g]) for g in GROUPS])
    rep = {}
    for g in GROUPS:
        rep.update(json.loads((tmp / f"{g.split(',')[0]}.json").read_text()))
    rep = {i: rep[i] for i in grow.ASSETS}
    bad = [b for r in rep.values() for b in r.pop('problems')]
    cat = {}
    for i, (_, col, tr) in grow.ASSETS.items():
        cat[i] = dict(size=[round(v, 2) for v in rep[i]['near']['size']], collider=col, sits=[], lamps=[], **({'trunk': tr} if tr else {}))
    (out / 'catalog.json').write_text('{\n' + ',\n'.join(f' {json.dumps(k)}: {json.dumps(v)}' for k, v in cat.items()) + '\n}\n', encoding='utf-8')
    readme_table(rep, cat)
    mats = json.loads((out / 'materials.json').read_text(encoding='utf-8'))
    tex = {}
    for p in sorted((out / 'tex').iterdir()):
        w, h = Image.open(p).size
        tex[p.name] = dict(size=[w, h], bytes=p.stat().st_size)
        if p.suffix != '.png' or any(v > 2048 or v & (v - 1) for v in (w, h)):
            bad.append(f'贴图 {p.name} 尺寸 {w}×{h} 不合规')
    if sum(t['bytes'] for t in tex.values()) > 12e6:
        bad.append('贴图合计超过 12 MB')
    used = {n for r in rep.values() for q in ('near', 'far') if q in r for n in r[q]['materials']}
    if used != set(mats) or {m['tex'] for m in mats.values()} != set(tex):
        bad.append(f'materials.json 和实际用到的对不上：{used ^ set(mats)}')
    want = {f'{i}{s}.fbx' for i, r in rep.items() for s in ('', '_far') if (s == '' or 'far' in r)}
    if want != {p.name for p in out.glob('*.fbx')}:
        bad.append(f"FBX 多了或少了：{want ^ {p.name for p in out.glob('*.fbx')}}")
    blend = HERE / 'plants.blend'
    if blend.exists() and blend.stat().st_size > 20e6:
        bad.append('plants.blend 超过 20 MB')
    import bpy
    old = HERE / 'report.json'
    rebuild = extra or (json.loads(old.read_text(encoding='utf-8')).get('rebuild') if old.exists() else None)
    if extra and not extra['same']:
        bad.append(f"从零重跑不一致：{extra['differ']}")
    old.write_text(json.dumps(dict(key='plants', ok=not bad, problems=bad, bpy=bpy.app.version_string, assets=len(rep), tris_near=sum(r['near']['tris'] for r in rep.values()),
                                   texture_bytes=sum(t['bytes'] for t in tex.values()), blend_bytes=blend.stat().st_size if blend.exists() else 0, rebuild=rebuild, textures=tex, detail=rep), ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    return bad


DESC = {'sakura_a': '行道樱，舒展的伞形', 'sakura_b': '行道樱，低分叉、斜干，冠更宽扁', 'sakura_c': '行道樱，高瘦，花团分层，色略深', 'sakura_young': '新栽小苗，带木桩和草绳', 'sakura_big': '中庭大樱花，粗枝平伸，走得进树下',
        'tree_green_a': '香樟，圆冠嫩绿', 'tree_green_b': '榉树，主枝上扬，叶色偏青', 'pine': '松，S 形弯干，一层层云片', 'ginkgo': '银杏，直干尖塔形，黄绿', 'maple': '鸡爪枫，红叶横着分层', 'willow': '垂柳，柳条离地一到两米',
        'bamboo': '一丛九竿竹', 'bush_round': '圆灌木，点缀杜鹃', 'hedge': '修剪过的绿篱，可首尾相接', 'flowers_a': '郁金香', 'flowers_b': '粉蝶花和雏菊', 'grass': '草丛',
        'wisteria': '紫藤花穗挂件，原点在顶', 'ivy': '墙面常春藤', 'lotus': '荷叶荷花组，原点在水面', 'potted_a': '龟背竹，白瓷盆', 'potted_b': '橄榄棒棒糖，陶盆', 'potted_c': '天竺葵和蕨，蓝釉盆'}


def readme_table(rep, cat):
    """README 里的清单表跟着实测数字走。"""
    p = HERE / 'README.md'
    a, b = '<!-- 清单开始 -->', '<!-- 清单结束 -->'
    rows = ['| id | 宽×高×深 | 近景面数 | 远景面数 | 碰撞 | 说明 |', '|---|---|---|---|---|---|']
    for i, c in cat.items():
        far = rep[i]['far']['tris'] if 'far' in rep[i] else '—'
        rows.append(f"| `{i}` | {'×'.join(f'{v:.2f}' for v in c['size'])} | {rep[i]['near']['tris']} | {far} | {c['collider']}{f' {c['trunk']}' if 'trunk' in c else ''} | {DESC[i]} |")
    s = p.read_text(encoding='utf-8')
    p.write_text(s[:s.index(a) + len(a)] + '\n' + '\n'.join(rows) + '\n' + s[s.index(b):], encoding='utf-8')


def previews(out):
    pv, dst = HERE / 'preview.py', HERE / 'preview'
    dst.mkdir(exist_ok=True)
    com = ['--tex', out / 'tex', '--fbx', out, '--out', dst]
    parallel([(s, [pv, 'scenes', *com, '--shots', s]) for s in SHOTS])
    parallel([(g, [pv, 'sheet', *com, '--w', 640, '--h', 640, '--ids', g]) for g in GROUPS])
    parallel([('远近对比', [pv, 'far', *com])])


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--stage', nargs='+'); p.add_argument('--no-preview', action='store_true'); p.add_argument('--twice', action='store_true'); p.add_argument('--only-verify', action='store_true')
    a = p.parse_args()
    if a.stage:
        k, *r = a.stage
        return {'fbx': lambda: stage_fbx(r[0], r[1].split(',')), 'blend': lambda: stage_blend(r[0]), 'verify': lambda: stage_verify(r[0], r[1], r[2].split(','))}[k]()
    if os.environ.get('PYTHONHASHSEED') != '0':
        os.execve(sys.executable, [sys.executable, str(HERE / 'build.py'), *sys.argv[1:]], ENV)
    t0, extra = time.time(), None
    ENV.pop('PLANTS_CELL_CACHE', None)
    with tempfile.TemporaryDirectory(prefix='plants_') as tmp:
        if not a.only_verify:
            GAME.mkdir(parents=True, exist_ok=True)
            products(GAME)
            t = time.time(); parallel([('plants.blend', [HERE / 'build.py', '--stage', 'blend', GAME])]); print(f'plants.blend {time.time() - t:.0f} 秒', flush=True)
        if a.twice:
            b = Path(tmp) / 'again'; products(b)
            fs = sorted(str(q.relative_to(b)) for q in b.rglob('*') if q.is_file())
            differ = [f for f in fs if not (GAME / f).exists() or sha(b / f) != sha(GAME / f)]
            extra = dict(same=not differ, files=len(fs), differ=differ)
        t = time.time(); bad = verify(GAME, tmp, extra); print(f'验收 {time.time() - t:.0f} 秒：' + ('全部通过' if not bad else f'{len(bad)} 个问题'), flush=True)
        for b in bad:
            print('  -', b)
    if not a.no_preview and not a.only_verify:
        t = time.time(); previews(GAME); print(f'预览 {time.time() - t:.0f} 秒')
    print(f'合计 {time.time() - t0:.0f} 秒')
    sys.exit(bool(bad))


if __name__ == '__main__':
    main()
