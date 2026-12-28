"""一条命令从零重建镜原神社的全部产物（随机种子固定，重跑逐字节一致）：

    python build.py            贴图、shrine.fbx、shrine_col.fbx、shrine_far.fbx、layout.json、materials.json、coin_wall.json、shrine.blend
    python build.py --draft D  只摆场景，存成 D/draft.blend 和 D/layout.json，给挑毛病的回合用
    python build.py --out D    产物写到 D，不动仓库里的（验收脚本用它核对重跑一致）
"""
import os
import sys
if os.environ.get('PYTHONHASHSEED') != '0':                 # FBX 导出器用 hash() 编对象号
    os.environ['PYTHONHASHSEED'] = '0'
    os.execv(sys.executable, [sys.executable] + sys.argv)
import datetime
import json
import math
import subprocess
import time
from pathlib import Path
import bpy
import numpy as np
from mathutils import Matrix

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import kit
import paint
paint.layout()
import collide
import far
import place
import scene as SC

KEY = 'shrine'
GAME = HERE.parents[2] / 'game/Assets/SystemPrompt/Resources/World' / KEY
CELL = 146 / 3
SETTINGS = dict(axis_forward='-Z', axis_up='Y', apply_scale_options='FBX_SCALE_UNITS', bake_space_transform=True, mesh_smooth_type='FACE',
                object_types={'MESH', 'EMPTY'}, use_selection=True, add_leaf_bones=False, bake_anim=False, use_mesh_modifiers=True, path_mode='STRIP', use_custom_props=True)
SCENE_ROTATION = Matrix.Rotation(math.pi, 4, 'Z')
T0 = time.time()


def say(*a):
    print('[%5.1fs]' % (time.time() - T0), *a, flush=True)


def fixed_clock():
    """导出器把当前时间写进文件头，换成固定时间，重跑才会一致。"""
    from io_scene_fbx import export_fbx_bin as X

    class Clock(datetime.datetime):
        @classmethod
        def now(cls, tz=None):
            return cls(2025, 1, 1, tzinfo=tz)

    from types import SimpleNamespace
    X.datetime = SimpleNamespace(datetime=Clock, timezone=datetime.timezone, timedelta=datetime.timedelta)


def objects(tri):
    """按 3×3 块合并静态面；A_* 单独成对象，原点放在转轴。"""
    out = {}
    for (o, m), (P, N, U, C, _) in tri.items():
        if o:
            out.setdefault(o, {})[m] = (P, N, U, C)
            continue
        c = P.mean(1)
        i = np.clip(((c[:, :2] + 73) / CELL).astype(int), 0, 2)
        k = i[:, 0] * 3 + i[:, 1]
        for v in np.unique(k):
            s = k == v
            out.setdefault('V_%d_%d' % (v // 3, v % 3), {})[m] = (P[s], N[s], U[s], C[s])
    return out


def meshes(g, tri, col):
    obs = {}
    for name, parts in sorted(objects(tri).items()):
        pv = np.array(g.pivots[name]) if name in g.pivots else np.zeros(3)
        ob = SC.to_mesh(name, {m: (np.round(P - pv, 4), N, np.round(U, 5), C) for m, (P, N, U, C) in parts.items()}, col)
        ob.location = pv
        obs[name] = ob
    return obs


def export(path, obs):
    """照抄 export_fbx.py：根在原点，网格直接挂根下，世界矩阵左乘绕 Z 转 180°。"""
    root = bpy.data.objects.new(path.stem, None)
    bpy.context.scene.collection.objects.link(root)
    keep = [(o, o.matrix_world.copy()) for o in obs]
    for o, m in keep:
        o.parent = root
        o.matrix_world = SCENE_ROTATION @ m
    bpy.context.view_layer.update()
    bpy.ops.object.select_all(action='DESELECT')
    for o in [root] + list(obs):
        o.hide_set(False)
        o.select_set(True)
    bpy.context.view_layer.objects.active = root
    bpy.ops.export_scene.fbx(filepath=str(path), **SETTINGS)
    for o, m in keep:
        o.parent = None
        o.matrix_world = m
    bpy.data.objects.remove(root)
    bpy.context.view_layer.update()
    say('导出', path.name, '%.2f MB' % (path.stat().st_size / 1e6), sum(len(o.data.polygons) for o in obs), '面')


# ---------- 数据文件 ----------
r3 = lambda v: round(float(v), 3) + 0.
U = lambda p: [r3(p[0]), r3(p[2]), r3(p[1])]                 # Blender → Unity
yaw = lambda a: round(float(a) % 360, 1) % 360


def walk_graph(g):
    nodes, edges = [], {}

    def node(p):
        for i, q in enumerate(nodes):
            if math.hypot(q[0] - p[0], q[1] - p[1]) < .30:
                return i
        nodes.append(p)
        return len(nodes) - 1
    for line, w in g.walk:
        k = [node(tuple(map(float, p))) for p in line]
        for a, b in zip(k[:-1], k[1:]):
            if a != b:
                e = (min(a, b), max(a, b))
                edges[e] = max(edges.get(e, 0), w)
    return dict(nodes=[U((x, y, place.top(g, x, y) if not collide.on_bridge(g, x, y) else collide.bridge_z(g, x, y))) for x, y in nodes], edges=[[a, b, r3(w)] for (a, b), w in sorted(edges.items())])


def layout(g):
    mv = []
    for m in g.movers:
        ax = np.array(m['axis'], float)
        if m['kind'] == 'turn':                              # 右手系 → Unity 左手系，转向要反过来
            ax = -ax
        mv.append(dict(object=m['object'], kind=m['kind'], axis=[r3(v) for v in ax], amount=r3(m['amount']), seconds=r3(m['seconds']), on=m['on']))
    sp = []
    for id, x, y, a in g.spawns:
        sp.append(dict(id=id, pos=U((x, y, place.top(g, x, y))), yaw=r3(a)))
    return dict(
        key=KEY, version=1, spawns=sp, doors=[],
        spots=[dict(id=s['id'], kind=s['kind'], name=s['name'], pos=U(s['pos']), yaw=yaw(s['yaw'])) for s in g.spots],
        stands=[dict(pos=U(s['pos']), yaw=yaw(s['yaw']), pose=s['pose'], who=s['who']) for s in g.stands],
        walk=walk_graph(g),
        props=[dict(id=p['id'], pos=U(p['pos']), yaw=yaw(p['yaw']), scale=r3(p['scale'])) for p in g.props],
        lamps=[dict(pos=U(p), color=c, range=r3(r), kind=k) for p, c, r, k in g.lamps],
        sounds=[dict(kind=s['kind'], pos=U(s['pos']), radius=r3(s['radius'])) for s in g.sounds],
        movers=mv, areas=[dict(name=n, center=[r3(v) for v in c], size=[r3(v) for v in s]) for n, c, s in g.areas])


def materials(used):
    out = {}
    for m, s in SC.MATS.items():
        if m in used:
            d = dict(kind=s['kind'], color=s['color'], shade=s['shade'], tex=s['tex'], night=s['night'])
            if 'alpha' in s:
                d['alpha'] = s['alpha']
            out[SC.PRE + m] = d
    return out


def dump(path, d, wide=()):
    """一条一行，方便看差异。"""
    f = lambda v: json.dumps(v, ensure_ascii=False, separators=(', ', ': '))
    L = []
    for k, v in d.items():
        if k == 'walk':
            L.append('"walk": {"nodes": [\n%s\n], "edges": %s}' % (',\n'.join('  ' + f(n) for n in v['nodes']), f(v['edges'])))
        elif isinstance(v, list) and v:
            L.append('%s: [\n%s\n]' % (f(k), ',\n'.join('  ' + f(e) for e in v)))
        else:
            L.append('%s: %s' % (f(k), f(v)))
    path.write_text('{\n%s\n}\n' % ',\n'.join(L), encoding='utf8')


def main():
    arg = sys.argv[1:]
    draft = Path(arg[arg.index('--draft') + 1]) if '--draft' in arg else None
    out = Path(arg[arg.index('--out') + 1]) if '--out' in arg else GAME
    blend = HERE / 'shrine.blend' if out == GAME else out / 'shrine.blend'
    bpy.ops.wm.read_factory_settings(use_empty=True)
    job = None
    if not draft:
        (out / 'tex').mkdir(parents=True, exist_ok=True)
        job = subprocess.Popen([sys.executable, str(HERE / 'paint.py'), str(out / 'tex')])
    g = place.compose()
    tri = kit.triangles(g.b)
    n = sum(len(v[0]) for v in tri.values())
    say('摆好', n, '面；', '，'.join('%s %d' % kv for kv in g.log.items()))
    if '--noao' not in arg:
        say('遮蔽', kit.bake_ao(tri, dist=1.7, rays=12 if draft else 20, procs=4), '点')
    col = bpy.data.collections.new('shrine')
    bpy.context.scene.collection.children.link(col)
    obs = meshes(g, tri, col)
    lay = layout(g)
    if draft:
        draft.mkdir(parents=True, exist_ok=True)
        dump(draft / 'layout.json', lay)
        bpy.ops.wm.save_as_mainfile(filepath=str(draft / 'draft.blend'), compress=False)
        say('草稿存好')
        return
    c2 = bpy.data.collections.new('shrine_col')
    bpy.context.scene.collection.children.link(c2)
    cob = collide.build(g, c2)
    c3 = bpy.data.collections.new('shrine_far')
    bpy.context.scene.collection.children.link(c3)
    fob = far.build(g, c3)
    fixed_clock()
    export(out / 'shrine.fbx', list(obs.values()))
    export(out / 'shrine_col.fbx', cob)
    export(out / 'shrine_far.fbx', fob)
    dump(out / 'layout.json', lay)
    dump((HERE if out == GAME else out) / 'coin_wall.json', dict(yaw=yaw(g.coins['yaw']), points=[U(p) for p in g.coins['points']]))
    dump(out / 'materials.json', materials({k[1] for k in tri}))
    for c in (c2, c3):
        c.hide_viewport = c.hide_render = True
    bpy.ops.wm.save_as_mainfile(filepath=str(blend), compress=True)
    if job.wait():
        raise SystemExit('贴图失败')
    say('完成；blend %.1f MB，贴图 %.1f MB' % (blend.stat().st_size / 1e6, sum(p.stat().st_size for p in (out / 'tex').glob('*.png')) / 1e6))


if __name__ == '__main__':
    main()
