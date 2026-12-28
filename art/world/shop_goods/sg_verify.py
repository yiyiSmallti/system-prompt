"""验收：把每个 FBX 重新导入，核对坐标、面数、材质、UV、顶点色，再查反面、悬空、共面重叠，结果写进 report.json。"""
import json
import math
import multiprocessing as mp
import numpy as np
from pathlib import Path


AXIS = np.array([[1, 0, 0, 0], [0, 0, -1, 0], [0, 1, 0, 0], [0, 0, 0, 1.0]])


HITS = []


def tree_checks(v, f, solid):
    """v: 厘米。solid 是不透明面。返回 外面看得到的反面、悬空的小件、共面重叠的面（都是面号）。"""
    from mathutils.bvhtree import BVHTree
    from mathutils import Vector
    import sg_mesh as M
    fs = f[solid]
    t = v[fs]
    n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
    ar = np.linalg.norm(n, axis=1)
    n = n / np.maximum(ar[:, None], 1e-12)
    bvh = BVHTree.FromPolygons([tuple(p) for p in v.tolist()], [tuple(p) for p in fs.tolist()], epsilon=0.0)
    # 反面：从外面一圈往各处看，第一眼碰到的面应当朝外
    g = np.random.default_rng(7)
    c, r = (v.min(0) + v.max(0)) / 2, np.linalg.norm(v.max(0) - v.min(0))
    pick = g.choice(len(fs), 900, p=ar / ar.sum())
    w = g.dirichlet((1, 1, 1), 900)
    aim = np.einsum('ij,ijk->ik', w, t[pick])
    d = g.normal(size=(900, 3))
    d[:, 2] = np.abs(d[:, 2]) + 0.05
    d /= np.linalg.norm(d, axis=1)[:, None]
    back = []
    for a, u in zip(aim, d):
        s = a + u * 2 * r
        h, _, i, _ = bvh.ray_cast(Vector(s), Vector(-u))
        # 零厚度的薄片（花瓣、扇叶）正反两面叠在一起，正面那张也在就不算
        if i is not None and n[i] @ -u > 0.02 and not any(n[j] @ u > 0 for _, _, j, _ in bvh.find_nearest_range(h, 0.004)):
            back.append(i)
            HITS.append((i, tuple(round(q, 2) for q in h), tuple(np.round(-u, 2).tolist())))
    # 共面重叠：每个面取三个内点，看有没有别处的面跟它贴在同一平面上
    over = set()
    for k in ((0.6, 0.2, 0.2), (0.2, 0.6, 0.2), (0.2, 0.2, 0.6)):
        q = np.einsum('j,ijk->ik', np.array(k), t)
        for i, p in enumerate(q):
            if ar[i] < 0.02:
                continue
            for _, _, j, _ in bvh.find_nearest_range(Vector(p), 0.0012):
                if j != i and n[i] @ n[j] > 0.9995 and not set(map(tuple, np.round(t[i], 4))) & set(map(tuple, np.round(t[j], 4))):
                    over.add(i)
    # 悬空：按连通块拆开，每块都要挨着别的块或者地面
    _, key = np.unique(np.round(v, 4), axis=0, return_inverse=True)
    key = key.reshape(-1)
    par = np.arange(key.max() + 1)

    def find(i):
        while par[i] != i:
            par[i] = par[par[i]]
            i = par[i]
        return i
    for a, b, e in key[f]:
        ra, rb, rc = find(a), find(b), find(e)
        par[rb] = ra
        par[find(rc)] = ra
    lab = np.array([find(k) for k in key[f[:, 0]]])
    ids = np.unique(lab)
    alls = BVHTree.FromPolygons([tuple(p) for p in v.tolist()], [tuple(p) for p in f.tolist()], epsilon=0.0)
    near, low = {i: set() for i in ids}, {}
    for i in ids:
        q = v[f[lab == i]]
        p = np.unique(np.round(np.vstack([q.reshape(-1, 3), q.mean(1), (q[:, 0] + q[:, 1]) / 2, (q[:, 1] + q[:, 2]) / 2]), 3), axis=0)
        low[i] = p[:, 2].min()
        if len(p) > 400:
            p = p[g.choice(len(p), 400, replace=False)]
        for c in p:
            for _, _, j, _ in alls.find_nearest_range(Vector(c), 0.25):
                j = lab[j]
                if j != i:
                    near[i].add(j)
                    near[j].add(i)
    for i, j in alls.overlap(alls):                 # 互相插着的也算连着
        i, j = lab[i], lab[j]
        if i != j:
            near[i].add(j)
            near[j].add(i)
    # 从地面往上传：能一块挨一块连到地面的都不算悬空
    seen = {i for i in ids if low[i] < 0.12}
    todo = list(seen)
    while todo:
        for j in near[todo.pop()] - seen:
            seen.add(j)
            todo.append(j)
    loose = [np.nonzero(lab == i)[0] for i in ids if i not in seen]
    idx = np.nonzero(solid)[0]
    return [idx[i] for i in back], loose, [idx[i] for i in sorted(over)]


# 装东西的件：壁的贴图名（把手、绑带、垫在底下的也算进来）。里面的东西不许从壁上冒出来
HOLD = dict(white_rice='bowl_navy white', bento='tray_blk', bento_deluxe='lacq_out lacq_lid lacq_in', espresso='cup_terra cup_terra_h sauc_terra', mints='tin_side steel tin_lid white',
            spicy_pack='spicy_l foil_in', rice_sack='rice_bag rice_back cord masu wood_l', white_roses='wrap_out wrap_in satin', ramen_bowl='bowl_ramen red', curry_rice='plate_blue',
            omurice='plate_cream', set_meal='tray_rim tray_wood bowl_navy bowl_miso plate_blue', latte='cup_sky cup_sky_h sauc_sky', takoyaki='boat', yakitori='slate',
            crepe='crepe_paper crepe_t wood_l', sweet_potato='bag_yam wood_l', tofu_pudding='bowl_cel white', oden='oden_cup', milk_tea='film',
            lunchbox_rice='box_navy hdd_body', lunchbox_raw='box_navy hdd_body', lunchbox_empty='box_navy hdd_body')


def pokes(id):
    """从一圈侧面和斜下方看，找被容器壁整圈围住、又和壁一样远近的一小块“别的东西”。返回 [(贴图名, 像素数, 方向, 俯仰)]。"""
    import sg_base as B
    import sg_render as R
    from scipy import ndimage
    hold = HOLD[id].split()
    ps = [p for p in B.build(id, 1.0) if not p.dress and p.mat not in ('Steam', 'Glass', 'Holo', 'Ice')]
    V = np.concatenate([p.v[p.f] for p in ps])
    tex = np.concatenate([np.full(p.tris, p.tex) if isinstance(p.tex, str) else np.asarray(p.tex, str) for p in ps])
    wall = np.isin(tex, hold)
    size = np.linalg.norm(V.reshape(-1, 3).max(0) - V.reshape(-1, 3).min(0))
    out = []
    for pitch, step in ((-14, 30), (-38, 45)):
        for yaw in range(0, 360, step):
            v = R.fit_view(V.reshape(-1, 3), np.zeros(len(V) * 3, bool), 420, R.camera(yaw, pitch), fill=0.9, most=0.95, ss=1)
            tid, near, _ = R.raster(*v.project(V), 420, 420)
            seen = tid >= 0
            z = v.zc(np.maximum(near, 1e-9))
            w = seen & wall[np.maximum(tid, 0)]
            lab, n = ndimage.label(seen & ~w)
            for i, s in enumerate(ndimage.find_objects(lab), 1):
                s = tuple(slice(max(0, q.start - 1), q.stop + 1) for q in s)
                m = lab[s] == i
                ring = ndimage.binary_dilation(m) & ~m
                edge = m & ~ndimage.binary_erosion(m)
                if m.sum() >= 4 and w[s][ring].all() and abs(np.median(z[s][edge]) - np.median(z[s][ring])) < 0.012 * size:
                    out.append((str(tex[np.bincount(tid[s][m]).argmax()]), int(m.sum()), yaw, pitch))
    return out


CHECKS = ['每件重新导入：一个根 Empty、网格直接挂在下面、节点变换为零（会转的 A_* 只有位移，正好在转轴上）、轴向 Y 朝上、单位 1 米、已三角化',
          '顶点坐标、面数、材质名、UV、顶点色、法线和导出前逐项相同',
          '面数 300–3000，底面贴地，中心在原点，catalog.json 尺寸相符',
          '从外面射 900 条线看不到反面；没有悬空件；没有共面重叠',
          '从 24 个方向看不到镜像的字；22 件容器从 20 个方向看，里面的东西没有从壁上冒出来',
          '包装上每个字在所用字体里都有字形',
          '图标 512×512 透明底、不碰边、占画面 72%–96%；贴图边长是 2 的幂、不超过 2048、合计不超过 12 MB']


def mirrored(args):
    """UV 反着贴、又盖到文字的面，从四面八方看，露出来多少像素。"""
    import sg_render as R
    id, T, hit = args
    worst = {}
    for pitch in (-35, 8, 50):
        for yaw in range(0, 360, 45):
            v = R.fit_view(T.reshape(-1, 3), np.zeros(len(T) * 3, bool), 360, R.camera(yaw, pitch), fill=0.9, most=0.95, ss=1)
            tid = R.raster(*v.project(T), 360, 360)[0]
            n = np.bincount(tid[tid >= 0], minlength=len(T))
            for k, m in hit.items():
                if n[m].sum() > worst.get(k, (24,))[0]:
                    worst[k] = (int(n[m].sum()), yaw, pitch)
    return id, worst


def raw(path):
    """直接读 FBX 里的原始数：单位和朝上轴、每个网格的顶点、每个节点自带的位移旋转缩放。"""
    from io_scene_fbx import parse_fbx
    el = {e.id: e for e in parse_fbx.parse(str(path))[0].elems}
    props = lambda e: {q.props[0].decode(): q.props[4:] for p in e.elems if p.id == b'Properties70' for q in p.elems}
    vs = [np.array(q.props[0]).reshape(-1, 3) for g in el[b'Objects'].elems if g.id == b'Geometry' for q in g.elems if q.id == b'Vertices']
    lcl = {}
    for m in [e for e in el[b'Objects'].elems if e.id == b'Model']:
        p = props(m)
        lcl[m.props[1].split(b'\0')[0].decode()] = np.array([p.get('Lcl ' + k, d) for k, d in (('Translation', (0,) * 3), ('Rotation', (0,) * 3), ('Scaling', (1,) * 3))], float)
    return {k: v[-1] for k, v in props(el[b'GlobalSettings']).items() if v}, vs, lcl


def merged(ds):
    """身体和会转的零件并起来，按一件查。"""
    out, kv, ks = {k: [] for k in ('v', 'f', 'n', 'uv', 'ao', 'mi')}, 0, 0
    for d in ds:
        for k in out:
            out[k].append(d[k] + (kv if k == 'f' else ks if k == 'mi' else 0))
        kv, ks = kv + len(d['v']), ks + len(d['sl'])
    return dict({k: np.concatenate(v) for k, v in out.items()}, sl=[s for d in ds for s in d['sl']])


def readme(o, items):
    """把 50 件的名字、尺寸、面数写进 README 的表格。"""
    p = o.art / 'README.md'
    if not p.exists():
        return
    a, b = '<!-- 表格由 build.py 的 verify 步骤写入 -->\n', '<!-- 表格结束 -->'
    s = p.read_text('utf-8')
    cm = lambda q: f'{q * 100:.1f}'.rstrip('0').rstrip('.')
    rows = ['| 类别 | id | 名字 | 宽×高×深（厘米） | 面数 |', '|---|---|---|---|---|']
    rows += [f"| {q['cat']} | `{i}` | {q['name']} | {' × '.join(map(cm, q['size']))} | {q['tris']} |" for i, q in items.items()]
    p.write_text(s[:s.index(a) + len(a)] + '\n'.join(rows) + '\n' + s[s.index(b):], 'utf-8')


def run(o, settings):
    import bpy
    import pickle
    import build as BD
    B, M, P = BD.kit()
    from PIL import Image
    source = pickle.loads((o.tmp / 'arrays.pkl').read_bytes())
    mats = json.loads((o.game / 'materials.json').read_text('utf-8'))
    cat = json.loads((o.game / 'catalog.json').read_text('utf-8'))
    icon = json.loads((o.tmp / 'icons.json').read_text())
    items, bad = {}, []

    def need(c, id, msg):
        if not c:
            bad.append(f'{id}: {msg}')
        return bool(c)
    # 每段文字在图集里的位置（u0, v0, u1, v1），用来查镜像
    texts = json.loads((o.tmp / 'texts.json').read_text('utf-8'))
    rects = {pg: [(n, (x + b[0] * w) / BD.ATLAS, 1 - (y + b[3] * h) / BD.ATLAS, (x + b[2] * w) / BD.ATLAS, 1 - (y + b[1] * h) / BD.ATLAS)
                  for n, (x, y, w, h) in lay[1].items() for t in texts.get(n, ()) for b in t[2]] for pg, lay in BD.layout().items()}
    turned = []
    pack = {}
    for id, it in B.ITEMS.items():
        want = source[id]
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.fbx(filepath=str(o.game / f'{id}.fbx'), use_custom_normals=True)
        bpy.context.view_layer.update()
        obs = list(bpy.data.objects)
        roots = [q for q in obs if q.parent is None]
        need(len(roots) == 1 and roots[0].type == 'EMPTY' and roots[0].name == id, id, '根 Empty 不对')
        gs, rv, lcl = raw(o.game / f'{id}.fbx')
        inu = lambda q: np.stack([q[..., 0], q[..., 2], -q[..., 1]], -1)          # 文件里存的是 (x, z, -y)，进 Unity 再把 x 反号
        for n, q in lcl.items():
            at = inu(want[n]['pivot']) if n in want else np.zeros(3)
            need(np.abs(q - [at, (0,) * 3, (1,) * 3]).max() < 2e-6, id, f'节点 {n} 带变换 {q.tolist()}')
            need(n[:2] == 'A_' or not at.any(), id, f'{n} 不会动，原点却不在根上')
        # Blender 导入时把 Y 朝上转回 Z 朝上，会给根补一个绕 X 的 90°，别的都不该有
        need(np.abs(np.array(roots[0].matrix_world) - AXIS).max() < 1e-5, id, '根不在原点或带变换')
        need(gs.get('UnitScaleFactor') == 100.0 and gs.get('UpAxis') == 1, id, f"单位/朝上轴 {gs.get('UnitScaleFactor')} {gs.get('UpAxis')}")
        tris, info = 0, {}
        need({q.name for q in obs if q.type == 'MESH'} == set(want), id, '网格数量或名字不对')
        for ob in [q for q in obs if q.type == 'MESH']:
            a, me = want[ob.name], ob.data
            need(ob.parent is roots[0], id, '网格没有直接挂在根下')
            loc = np.eye(4)
            loc[:3, 3] = inu(a['pivot'])
            need(np.abs(np.array(ob.matrix_local) - loc).max() < 1e-5, id, '网格变换没应用')
            rot = np.array(ob.matrix_world)[:3, :3]
            v = np.zeros(len(me.vertices) * 3, np.float32)
            me.vertices.foreach_get('co', v)
            v = v.reshape(-1, 3) @ rot.T + np.array(ob.matrix_world)[:3, 3]
            need(v.shape == a['v'].shape and np.abs(v - a['v']).max() < 2e-6, id, '顶点坐标跟源数据不一致')
            need(all(len(p.vertices) == 3 for p in me.polygons), id, '有没三角化的面')
            f = np.zeros(len(me.loops), np.int32)
            me.loops.foreach_get('vertex_index', f)
            f = f.reshape(-1, 3)
            need((f == a['f']).all(), id, '面的顺序或朝向变了')
            tris += len(f)
            sl = [s.material.name.split('.')[0] if s.material else '' for s in ob.material_slots]
            need(sl and all(s in mats for s in sl), id, f'材质不在 materials.json：{sl}')
            mi = np.zeros(len(f), np.int32)
            me.polygons.foreach_get('material_index', mi)
            need([sl[i] for i in mi] == [a['slots'][i] for i in a['slot']], id, '材质分配变了')
            need(len(me.uv_layers) == 1, id, 'UV 层数不对')
            uv = np.zeros(len(me.loops) * 2, np.float32)
            me.uv_layers[0].data.foreach_get('uv', uv)
            uv = uv.reshape(-1, 3, 2)
            need(np.abs(uv - a['uv']).max() < 1e-5 and uv.min() >= 0 and uv.max() <= 1, id, 'UV 不对')
            col = me.color_attributes.get('Col')
            if need(col is not None and col.data_type == 'BYTE_COLOR' and col.domain == 'CORNER', id, '没有字节顶点色 Col'):
                c = np.zeros(len(me.loops) * 4, np.float32)
                col.data.foreach_get('color_srgb', c)
                c = c.reshape(-1, 4)
                need(np.abs(c[:, 0] - a['ao'].ravel()).max() < 0.0045 and c[:, 0].min() >= 0.545, id, f'Col.R 不对（最暗 {c[:, 0].min():.2f}）')
                need(c[:, 1].max() == 0 and np.ptp(c[:, 2]) < 1e-4 and c[:, 3].min() > 0.999, id, 'Col 的 G/B/A 不对')
            nn = np.zeros(len(me.loops) * 3, np.float32)
            me.corner_normals.foreach_get('vector', nn)
            nn = nn.reshape(-1, 3) @ rot.T
            dev = np.degrees(np.arccos(np.clip((nn * a['n'].reshape(-1, 3)).sum(1), -1, 1)))
            need(np.percentile(dev, 99.5) < 3, id, f'法线走样 {np.percentile(dev, 99.5):.1f}°')
            need(any(q.shape == v.shape and np.abs(q - inu(v - a['pivot'])).max() < 2e-6 for q in rv), id, 'FBX 里的轴向不对')
            info[ob.name] = dict(v=v * 100, f=f, n=nn.reshape(-1, 3, 3), uv=uv, ao=c[:, 0].reshape(-1, 3), mi=mi, sl=sl)
        allv = np.vstack([q['v'] for q in info.values()])
        body = merged([q for n, q in info.items() if not n.endswith('_steam')])
        lo, hi = body['v'].min(0), body['v'].max(0)
        need(abs(allv[:, 2].min()) < 1e-3, id, f'没贴地 {allv[:, 2].min():.3f}cm')
        need(np.abs((lo + hi)[:2] / 2).max() < 0.15, id, '底面中心不在原点')
        need(300 <= tris <= 3000, id, f'面数 {tris}')
        s = [round(float(q) / 100, 3) for q in (hi[0] - lo[0], hi[2] - lo[2], hi[1] - lo[1])]
        need(np.abs(np.array(s) - cat[id]['size']).max() < 0.002, id, 'catalog 尺寸不符')
        solid = np.array([mats[body['sl'][i]]['kind'] != 'glass' for i in body['mi']])
        uv = body['uv']
        d1, d2 = uv[:, 1] - uv[:, 0], uv[:, 2] - uv[:, 0]
        flipd = (d1[:, 0] * d2[:, 1] - d1[:, 1] * d2[:, 0]) * BD.ATLAS ** 2 < -6          # 正着贴的面，UV 也是逆时针
        a, b, hit = uv.min(1), uv.max(1), {}
        for pg, rs in rects.items():
            on = flipd & np.array([mats[s]['tex'] == f'sg_{pg}.png' for s in body['sl']])[body['mi']]
            for n, u0, v0, u1, v1 in rs:
                hit[n] = hit.get(n, False) | on & (b[:, 0] > u0) & (a[:, 0] < u1) & (b[:, 1] > v0) & (a[:, 1] < v1)
        hit = {n: m for n, m in hit.items() if m.any()}
        if hit:
            turned.append((id, np.array(body['v'][body['f']]), hit))
        back, loose, over = tree_checks(body['v'], body['f'], solid)
        need(len(back) <= 9, id, f'看得到反面 {len(back)}/900')
        need(not loose, id, f'悬空 {len(loose)} 块')
        need(len(over) <= 2, id, f'共面重叠 {len(over)} 面')
        im = Image.open(o.game / 'icons' / f'{id}.png')
        al = np.asarray(im)[..., 3]
        x0, y0, x1, y1 = icon[id]
        cover = max(x1 - x0, y1 - y0) / 512
        need(im.size == (512, 512) and im.mode == 'RGBA', id, '图标尺寸或格式不对')
        need(max(al[0].max(), al[-1].max(), al[:, 0].max(), al[:, -1].max()) == 0, id, '图标碰到画布边')
        need(0.72 <= cover <= 0.96, id, f'图标占画面 {cover:.0%}')
        items[id] = dict(name=it['name'], cat=it['cat'], tris=tris, size=s, materials=len({m for q in info.values() for m in q['sl']}), backface=round(len(back) / 900, 4),
                         icon_cover=round(cover, 2), icon_kb=round((o.game / 'icons' / f'{id}.png').stat().st_size / 1024))
        for n, q in info.items():
            for k, a in q.items():
                pack[f'{n}|{k}'] = np.array(a)
    np.savez(o.tmp / 'meshes.npz', **pack)
    with mp.get_context('fork').Pool(BD.CPU) as pool:
        for id, r in pool.imap(mirrored, turned):
            need(not r, id, f'看得见镜像的字：{r}')
        for id, r in zip(HOLD, pool.imap(pokes, HOLD)):
            need(not r, id, f'里面的东西从壁上冒出来：{sorted(r, key=lambda q: -q[1])[:3]}')
    tex = {}
    for p in sorted((o.game / 'tex').glob('*.png')):
        im = Image.open(p)
        tex[p.name] = dict(size=list(im.size), kb=round(p.stat().st_size / 1024))
        need(all(q <= 2048 and math.log2(q) % 1 == 0 for q in im.size), p.name, '贴图边长不合规')
    total = sum(t['kb'] for t in tex.values()) / 1024
    need(total <= 12, 'tex', f'贴图合计 {total:.1f} MB')
    need(set(m['tex'] for m in mats.values()) <= set(tex), 'materials', '引用了不存在的贴图')
    need({p.stem for p in o.game.glob('*.fbx')} == set(B.ITEMS) == set(cat) == {p.stem for p in (o.game / 'icons').glob('*.png')}, 'files', 'FBX、catalog、图标没有一一对应')
    # 字：每个字在所用字体里都有字形，再把全部文字列出来人工校对
    from fontTools.ttLib import TTFont
    cmaps = {n: set(TTFont(Path(P.HERE) / 'fonts' / f).getBestCmap()) for n, f in P.FONT.items()}
    for n, log in texts.items():
        for s, f, _ in log:
            miss = [c for c in s if c.strip() and ord(c) not in cmaps[f]]
            need(not miss, n, f'字体 {f} 缺字 {miss}')
    rep = dict(ok=not bad, problems=bad, checks=CHECKS, count=len(items), tris_total=sum(q['tris'] for q in items.values()), tex=tex, tex_mb=round(total, 2),
               icons_mb=round(sum(q['icon_kb'] for q in items.values()) / 1024, 2), materials=len(mats), mesh_hash=(o.tmp / 'mesh_hash.txt').read_text(),
               items=items, texts={n: [q[0] for q in log if q[0] not in '01'] for n, log in sorted(texts.items())})
    (o.art / 'report.json').write_text(json.dumps(rep, ensure_ascii=False, indent=1) + '\n', 'utf-8')
    readme(o, items)
    print('验收', '全部通过' if not bad else f'{len(bad)} 个问题')
    for b in bad:
        print('  -', b)
