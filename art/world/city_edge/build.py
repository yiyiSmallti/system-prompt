"""city_edge 一条命令重建：贴图、几何、可见性剔除、FBX、隐形边墙、materials.json、layout.json、city_edge.blend。

    python build.py              全部重建（四核约三分钟），随后自动跑 validate.py 写 report.json
    python build.py --out DIR    产物写到别处（validate.py 用它核对两次重建是否一致）
    python build.py --no-tex     贴图没改时跳过重画

坐标：几何代码里 X 东、Y 北、Z 上（Blender 场景约定）；导出前绕 Z 转 180 度并写进顶点，进 Unity 后 (x, y, z) = (x, z, y)。
"""
import argparse, datetime, json, math, multiprocessing as mp, os, sys, tempfile, time, types
from pathlib import Path

if os.environ.get('PYTHONHASHSEED') != '0':                  # FBX 里的编号来自字符串哈希，固定住才能逐字节重现
    os.environ['PYTHONHASHSEED'] = '0'
    os.execv(sys.executable, [sys.executable] + sys.argv)

import numpy as np

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
OUT = REPO / 'game/Assets/SystemPrompt/Resources/World/city_edge'
WORK = Path(tempfile.gettempdir()) / 'city_edge_work'         # 只放核对用的中间数据，不交付
WORK.mkdir(exist_ok=True)
sys.path.insert(0, str(HERE))
import lib, kit                                              # noqa: E402

KEY = 'city_edge'
SECTIONS = ('south', 'west', 'north', 'east', 'bay', 'skyline')
BUDGET = 200000
WANDER = 1500                                                # 固定机位之外再加这么多随机机位
SCENE_ROTATION = math.pi
# 照抄 assets/scenes/cache_sea_deep/export_fbx.py
SETTINGS = dict(axis_forward='-Z', axis_up='Y', apply_scale_options='FBX_SCALE_UNITS',
                bake_space_transform=True, mesh_smooth_type='FACE', object_types={'MESH', 'EMPTY'},
                use_selection=True, add_leaf_bones=False, bake_anim=False, use_mesh_modifiers=True,
                path_mode='STRIP', use_custom_props=True)
T0 = time.time()


def log(*a):
    print('[%6.1f s]' % (time.time() - T0), *a, flush=True)


# ---------------------------------------------------------------- 几何
def _section(name):
    m = __import__(name)
    return m.build()


def geometry():
    """六个分区各开一个进程，返回静态件 {名字: G} 和活动件 {名字: (G, 转轴位置, 'turn', 轴, 角度, 秒)}。"""
    with mp.get_context('fork').Pool(4) as p:
        R = p.map(_section, SECTIONS, chunksize=1)
    O, A = {}, {}
    for o, a in R:
        O.update(o)
        A.update(a)
    for k in O:
        O[k] = lib.clean(O[k])
    for k, v in A.items():
        A[k] = (lib.clean(v[0]),) + tuple(v[1:])
    return O, A


def cull(O, A, texdir):
    """去掉城内任何机位都看不到的三角形。活动件会转，只当遮挡物，不剔除自己。"""
    import cull as C
    kit_masks = C.masks_for(texdir)
    for k in O:
        O[k] = lib.hull_cull(O[k], C.X, C.Y, C.Z)
    names = list(O)
    g = lib.join([O[k] for k in names])
    cut = np.cumsum([0] + [len(O[k]) for k in names])
    grp, n = C.parts(g)
    tb, gb = C.pixels(g, C.viewpoints() + C.wander(np.random.default_rng(11), WANDER), kit_masks, grp, n)
    c = g.P.mean(1)
    d = np.maximum(np.maximum(C.X[0] - c[:, 0], c[:, 0] - C.X[1]), np.maximum(C.Y[0] - c[:, 1], c[:, 1] - C.Y[1]))
    keep = (tb > 0) & (gb[grp] >= np.where(d < 30, 3, 6))    # 整件加起来也只露几个像素的零碎，整件不要
    log('   %d 个三角形露过面，整件去掉零碎后留 %d 个' % (int((tb > 0).sum()), int(keep.sum())))
    return {k: O[k].sel(keep[cut[i]:cut[i + 1]]) for i, k in enumerate(names)}


# ---------------------------------------------------------------- Blender 网格
def to_mesh(bpy, name, g, mats, keep=None):
    """三角形汤焊接成网格：UV0、顶点色 Col、自定义法线；顶点里已经转过 180 度。keep 收下最终的数组，留给 validate.py 核对。"""
    g = lib.G(g.P * (-1, -1, 1), g.UV, g.N * (-1, -1, 1), g.C, g.M)
    o = np.argsort(g.M, kind='stable')
    g = g.sel(o)
    P = np.round(g.P.reshape(-1, 3), 4)
    V, ix = np.unique(P, axis=0, return_inverse=True)
    ix = ix.reshape(-1).astype(np.int32)
    t = ix.reshape(-1, 3)
    ok = (t[:, 0] != t[:, 1]) & (t[:, 1] != t[:, 2]) & (t[:, 0] != t[:, 2])
    if not ok.all():
        g = g.sel(ok)
        used, ix = np.unique(t[ok], return_inverse=True)
        V, ix = V[used], ix.reshape(-1).astype(np.int32)
    n = len(g)
    if keep is not None:
        keep[name] = lib.G(V[ix].reshape(-1, 3, 3), g.UV, g.N, g.C, g.M)
    me = bpy.data.meshes.new(name)
    me.vertices.add(len(V))
    me.vertices.foreach_set('co', V.astype(np.float32).ravel())
    me.loops.add(n * 3)
    me.loops.foreach_set('vertex_index', ix)
    me.polygons.add(n)
    me.polygons.foreach_set('loop_start', np.arange(0, n * 3, 3, dtype=np.int32))
    me.polygons.foreach_set('use_smooth', np.ones(n, bool))
    slots = sorted(set(g.M.tolist()))
    for s in slots:
        me.materials.append(mats[s])
    lut = {s: i for i, s in enumerate(slots)}
    me.polygons.foreach_set('material_index', np.array([lut[m] for m in g.M.tolist()], np.int32))
    me.update(calc_edges=True)
    uv = me.uv_layers.new(name='UVMap')
    uv.data.foreach_set('uv', g.UV.astype(np.float32).ravel())
    c = me.color_attributes.new('Col', 'BYTE_COLOR', 'CORNER')
    c.data.foreach_set('color_srgb', np.clip(g.C, 0, 1).astype(np.float32).ravel())
    me.color_attributes.active_color = c
    me.color_attributes.render_color_index = 0
    nn = g.N.reshape(-1, 3)
    a = me.attributes.new('custom_normal', 'FLOAT_VECTOR', 'CORNER')      # 自由法线：不经过扇形编码，原样写进 FBX
    a.data.foreach_set('vector', (nn / np.maximum(np.linalg.norm(nn, axis=1, keepdims=True), 1e-9)).astype(np.float32).ravel())
    return me


def wall_mesh(bpy):
    """一圈隐形边墙，内面贴规格给的线，顶高 6 米，往外厚 0.4 米：西、北 ±233，南 -233.6，东 248（|z|<=73）和 233（其余）。
    河堤那段地面低到水边，墙脚伸到 -4；其余墙脚在 0。"""
    p = [(-233, -233.6), (233, -233.6), (233, -73), (248, -73), (248, 73), (233, 73), (233, 233), (-233, 233)]
    q = [(-233.4, -234.0), (233.4, -234.0), (233.4, -73.4), (248.4, -73.4), (248.4, 73.4), (233.4, 73.4), (233.4, 233.4), (-233.4, 233.4)]
    lo = lambda i: -4.0 if 2 <= i <= 5 else 0.0
    n = len(p)
    v = [(-x, -y, lo(i)) for i, (x, y) in enumerate(p)] + [(-x, -y, 6.0) for x, y in p] + [(-x, -y, lo(i)) for i, (x, y) in enumerate(q)] + [(-x, -y, 6.0) for x, y in q]
    f = []
    for i in range(n):                                       # 逆时针走一圈，城里在左边
        j = (i + 1) % n
        for a, b, c, d in ((j, i, i + n, j + n), (i + 2 * n, j + 2 * n, j + 3 * n, i + 3 * n), (j + n, i + n, i + 3 * n, j + 3 * n), (i, j, j + 2 * n, i + 2 * n)):
            f += [(a, b, c), (a, c, d)]
    me = bpy.data.meshes.new('C_static')
    me.from_pydata(v, [], f)
    me.update()
    return me


def export(bpy, path, root, objs):
    """根是原点处的空物体，网格直接挂在它下面。时间戳固定，重跑逐字节一致。"""
    import io_scene_fbx.export_fbx_bin as X

    class _Fixed(datetime.datetime):
        @classmethod
        def now(cls, tz=None):
            return cls(2025, 4, 1, 9, 0, 0)

    old = X.datetime
    X.datetime = types.SimpleNamespace(datetime=_Fixed, timezone=datetime.timezone, timedelta=datetime.timedelta)
    try:
        bpy.ops.object.select_all(action='DESELECT')
        for o in [root] + objs:
            o.hide_set(False)
            o.select_set(True)
        bpy.context.view_layer.objects.active = root
        bpy.ops.export_scene.fbx(filepath=str(path), **SETTINGS)
    finally:
        X.datetime = old


# ---------------------------------------------------------------- layout.json
def lamps(O):
    """近处的路灯和灯笼：按发光面的位置聚成一盏一盏。"""
    mid = lib.MID['M_lamp_warm']
    pts = []
    for k in O:
        if '_near_' in k:
            q = O[k].P[O[k].M == mid]
            pts.append(q[np.linalg.norm(q - np.roll(q, 1, 1), axis=-1).max(1) < 1.0].mean(1))      # 桥上的长灯带只发光，不算一盏盏的灯
    p = np.concatenate([q for q in pts if len(q)])
    out = []
    while len(p):
        d = np.linalg.norm(p - p[0], axis=1) < 1.7
        c = p[d].mean(0)
        out.append(c)
        p = p[~d]
    out.sort(key=lambda c: (round(c[0], 1), round(c[1], 1)))
    res = []
    for x, y, z in out:
        if -262 < x < 262 and -262 < y < 246 and z < 9 and not (x < -238 and abs(x + 240) > 30):
            low = z < 2.6
            res.append(dict(pos=[round(float(x), 2), round(float(z), 2), round(float(y), 2)], color='#FFD9A0' if not low else '#FFC98A', range=4 if low else 8, kind='lantern' if low else 'street'))
    return res


def layout(O, A):
    mv = []
    for k, (g, p, kind, ax, amt, sec) in sorted(A.items()):  # 交换 Y、Z 是镜像，转角跟着变号
        mv.append(dict(object=k, kind=kind, axis=[round(float(ax[0]), 4), round(float(ax[2]), 4), round(float(ax[1]), 4)], amount=round(-float(amt), 2), seconds=float(sec), on='switch' if k.startswith('A_xing') else 'loop'))
    snd = [dict(kind='river', pos=[252, -2, z], radius=60) for z in (-190, -120, 0, 120, 190)] + [dict(kind='river', pos=[x, -2, -262], radius=70) for x in (-180, -60, 60, 180)] + \
          [dict(kind='park', pos=[x, 4, 246], radius=60) for x in (-190, -90, 60, 150)] + [dict(kind='street', pos=[-262, 1, z], radius=45) for z in (-80, 80)] + [dict(kind='shrine', pos=[-160, 6, 256], radius=40)]
    return dict(key=KEY, version=1, spawns=[], doors=[], spots=[], stands=[], walk=dict(nodes=[], edges=[]), props=[], lamps=lamps(O), sounds=snd, movers=mv, areas=[])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', default=str(OUT))
    ap.add_argument('--no-tex', action='store_true')
    ap.add_argument('--no-blend', action='store_true')
    ap.add_argument('--no-validate', action='store_true')
    a = ap.parse_args()
    out = Path(a.out)
    (out / 'tex').mkdir(parents=True, exist_ok=True)
    kit.register()
    import paint
    if not a.no_tex:
        paint.build(out / 'tex')
        log('贴图', len(list((out / 'tex').glob('*.png'))), '张，共 %.1f MB' % (sum(f.stat().st_size for f in (out / 'tex').glob('*.png')) / 1e6))
    O, A = geometry()
    log('几何', sum(len(g) for g in O.values()), '三角面（剔除前）')
    full = {k: len(g) for k, g in O.items()}
    lamp_src, fin = dict(O), {}
    O = cull(O, A, out / 'tex')
    total = sum(len(g) for g in O.values()) + sum(len(v[0]) for v in A.values())
    log('剔除后', total, '三角面')
    (out / 'layout.json').write_text(json.dumps(layout(lamp_src, A), ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    (out / 'materials.json').write_text(json.dumps(lib.MATS, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')

    import bpy
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system = 'METRIC'
    bpy.context.scene.unit_settings.scale_length = 1
    mats = []
    for n in lib.MATS:
        mats.append(bpy.data.materials.new(n))
    sc = bpy.context.scene.collection
    root = bpy.data.objects.new(KEY, None)
    sc.objects.link(root)
    objs, stat = [], {}
    for k in sorted(O):
        me = to_mesh(bpy, k, O[k], mats, fin)
        ob = bpy.data.objects.new(k, me)
        objs.append(ob)
        stat[k] = dict(tris=len(me.polygons), before_cull=full[k], verts=len(me.vertices), materials=[m.name for m in me.materials])
    for k in sorted(A):
        g, p = A[k][:2]
        me = to_mesh(bpy, k, g, mats, fin)
        fin[k] = fin[k].move(-p[0], -p[1], p[2])
        ob = bpy.data.objects.new(k, me)
        ob.location = (-p[0], -p[1], p[2])
        objs.append(ob)
        stat[k] = dict(tris=len(me.polygons), before_cull=len(g), verts=len(me.vertices), materials=[m.name for m in me.materials], pivot=[round(float(p[0]), 3), round(float(p[2]), 3), round(float(p[1]), 3)])
    for ob in objs:
        sc.objects.link(ob)
        ob.parent = root
    n = sum(s['tris'] for s in stat.values())
    assert n <= BUDGET, n
    assert max(len(s['materials']) for s in stat.values()) <= 12
    export(bpy, out / (KEY + '.fbx'), root, objs)
    log(KEY + '.fbx', n, '三角面', len(objs), '个对象 %.1f MB' % ((out / (KEY + '.fbx')).stat().st_size / 1e6))
    croot = bpy.data.objects.new(KEY + '_col', None)
    sc.objects.link(croot)
    c = bpy.data.objects.new('C_static', wall_mesh(bpy))
    sc.objects.link(c)
    c.parent = croot
    export(bpy, out / (KEY + '_col.fbx'), croot, [c])
    if a.out == str(OUT):                                    # 留给 validate.py 逐点核对
        for nm, D in (('authored', fin), ('full', {**lamp_src, **{k: v[0].move(*v[1]) for k, v in A.items()}})):
            np.savez(WORK / (nm + '.npz'), **{k + '|' + f: getattr(g, f).astype(np.float32 if f != 'M' else np.int16) for k, g in D.items() for f in ('P', 'UV', 'N', 'C', 'M')})
        json.dump(stat, open(WORK / 'stat.json', 'w'), ensure_ascii=False, indent=1)
    if not a.no_blend and a.out == str(OUT):
        import preview
        preview.dress(bpy, out / 'tex')
        bpy.ops.wm.save_as_mainfile(filepath=str(HERE / (KEY + '.blend')), compress=True, relative_remap=True)
        log('blend %.1f MB' % ((HERE / (KEY + '.blend')).stat().st_size / 1e6))
    log('完成')
    if a.out == str(OUT) and not a.no_validate:
        import subprocess
        subprocess.run([sys.executable, str(HERE / 'validate.py')], check=True)


if __name__ == '__main__':
    main()
