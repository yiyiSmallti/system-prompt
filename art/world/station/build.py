# -*- coding: utf-8 -*-
"""镜原站和站前广场：一条命令从零重建全部产物。

    python build.py                  贴图 → 几何 → 烘环境遮蔽 → station.blend / 三个 FBX / layout.json / materials.json
    python build.py --out 目录        同上，但整套产物写到别的目录（重跑比对用）
    python build.py --draft 目录      只出 blend 和 layout 到指定目录，不导 FBX（改模型时用）
"""
import json
import math
import os
import sys
import time
from collections import Counter
from pathlib import Path

if os.environ.get('PYTHONHASHSEED') != '0':          # FBX 的对象编号来自 hash()，固定种子才能逐字节复现
    os.environ['PYTHONHASHSEED'] = '0'
    os.execv(sys.executable, [sys.executable] + sys.argv)

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
REPO = HERE.parents[2]
GAME = REPO / 'game/Assets/SystemPrompt/Resources/World/station'
KEY = 'station'

import bpy                                           # noqa: E402
import numpy as np                                   # noqa: E402

import art                                           # noqa: E402
import mesh                                          # noqa: E402
from kit import Col, Kit, Layout                     # noqa: E402
from mats import MATS, Mats                          # noqa: E402

LIMITS = dict(tris=300000, col=8000, far=6000, slots=12)


def geometry(cells, only=None):
    """跑一遍全部建模脚本，返回上下文。"""
    import importlib
    import plaza
    k = Kit(list(MATS))
    c, L = Col(k), Layout(k)
    b = plaza.Ctx(k, c, L, Mats(cells))
    b.only = only
    for name in ('plaza', 'hall', 'city'):
        if only and name not in only:
            continue
        t = time.time()
        importlib.import_module(name).build(b)
        print('  %-6s %.1f 秒' % (name, time.time() - t), flush=True)
    return b


def materials(texdir):
    out = {}
    for n, q in MATS.items():
        m = bpy.data.materials.new(n)
        m.use_nodes = True
        nt = m.node_tree
        p = next(x for x in nt.nodes if x.type == 'BSDF_PRINCIPLED')
        col = [((int(q['color'][i:i + 2], 16) / 255) + .055) ** 2.4 / 1.055 ** 2.4 for i in (1, 3, 5)]
        p.inputs['Roughness'].default_value = .9
        if q['tex']:
            im = bpy.data.images.load(str(texdir / q['tex']), check_existing=True)
            t = nt.nodes.new('ShaderNodeTexImage'); t.image = im
            x = nt.nodes.new('ShaderNodeMix'); x.data_type = 'RGBA'; x.blend_type = 'MULTIPLY'; x.inputs[0].default_value = 1.
            x.inputs[7].default_value = (*col, 1)
            nt.links.new(t.outputs['Color'], x.inputs[6]); nt.links.new(x.outputs[2], p.inputs['Base Color'])
            if q['kind'] == 'cutout':
                a = nt.nodes.new('ShaderNodeMath'); a.operation = 'MULTIPLY'; a.inputs[1].default_value = 1.        # 隔一个节点，导出 FBX 时就不会把本机贴图路径写进去
                nt.links.new(t.outputs['Alpha'], a.inputs[0]); nt.links.new(a.outputs[0], p.inputs['Alpha'])
        else:
            p.inputs['Base Color'].default_value = (*col, 1)
        if 'alpha' in q:
            p.inputs['Alpha'].default_value = q['alpha']; m.surface_render_method = 'BLENDED'
        m.diffuse_color = (*col, q.get('alpha', 1))
        out[n] = m
    return out


def dump(obj, path):
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=None, separators=(',', ':')).replace('],"', '],\n"').replace('},{', '},\n{') + '\n', encoding='utf-8')


def main():
    t0 = time.time()
    arg = lambda n: Path(sys.argv[sys.argv.index(n) + 1]).resolve() if n in sys.argv else None
    draft, alt = arg('--draft'), arg('--out')
    only = sys.argv[sys.argv.index('--only') + 1].split(',') if '--only' in sys.argv else None
    out = draft or alt or GAME
    home = draft or alt or HERE
    tex = out / 'tex'
    out.mkdir(parents=True, exist_ok=True)
    print('贴图'); cells = {k: v for k, v in sorted(art.paint_all(str(tex)).items())}
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system = 'METRIC'
    print('几何'); b = geometry(cells, only)
    k, c, L = b.k, b.c, b.L
    if k.bad:
        print('  法线和绕序相反的面：', k.bad)
    T = [mesh.Tris(s) for s in k.soups.values() if s.size]
    n = [len(t.f) for t in T]
    tags = Counter()
    for t in T:
        tags.update(t.tag.tolist())
    print('  三角面 %d（静态 %d，活动件 %d），丢掉退化面 %d' % (sum(n), n[0], sum(n[1:]), sum(t.dropped for t in T)))
    print('  ', '  '.join('%s %d' % q for q in tags.most_common(60)))
    print('环境遮蔽'); t = time.time(); q = mesh.bake_ao(T, list(MATS)); print('  %d 个点 %.1f 秒' % (q, time.time() - t))
    if draft or alt:                                 # 给 check.py 用
        pts = [(q['pos'][0], q['pos'][2], q['pos'][1]) for q in L.d['stands'] + L.d['spots']] + [(n[0], n[2], n[1]) for n in L.nodes]
        np.savez(out / 'tris.npz', pos=T[0].pos, mat=T[0].mat, tag=T[0].tag.astype(str), prim=T[0].prim, mats=np.array(list(MATS)), pts=np.array(pts))
    print('  沿分块线切开长面，多出 %d 面' % mesh.cut(T[0]))
    bmats = materials(tex)
    scene = bpy.context.scene
    root = bpy.data.objects.new('station', None); scene.collection.objects.link(root)
    vis = []
    ch = mesh.chunks(T[0])
    for i in np.unique(ch):
        vis.append(mesh.make('V_%d_%d' % (i // 10, i % 10), T[0], ch == i, list(MATS), bmats))
    for t in T[1:]:
        vis.append(mesh.make(t.name, t, np.ones(len(t.f), bool), list(MATS), bmats, t.pivot))
    for o in vis:
        scene.collection.objects.link(o); o.parent = root
    slots = {o.name: len(o.data.materials) for o in vis}
    print('  对象 %d 个，每块材质槽 %s' % (len(vis), slots))
    lay = dict(key=KEY, version=1, **L.d, walk=dict(nodes=L.nodes, edges=L.edges), bus_bays=getattr(b, 'bus_bays', []), taxi_bays=getattr(b, 'taxi_bays', []))
    lay.update(getattr(b, 'extra', {}))
    dump(lay, out / 'layout.json')
    dump({n: {a: v for a, v in q.items()} for n, q in MATS.items()}, out / 'materials.json')
    cols = [mesh.raw_mesh(n, tr, pv) for n, (tr, pv) in c.objs.items() if tr]
    print('  碰撞体 %d 面' % sum(len(o.data.polygons) for o in cols))
    import far as farmod
    far = farmod.build(b, T, mesh, bmats)
    print('  远景简模 %d 面，材质槽 %d' % (sum(len(o.data.polygons) for o in far), len(far[0].data.materials)))
    blend = home / 'station.blend'
    for im in bpy.data.images:
        im.filepath = '//' + os.path.relpath(bpy.path.abspath(im.filepath), home)
    if not draft:
        for name, objs in (('station', vis), ('station_col', cols), ('station_far', far)):
            r = root
            if name != 'station':
                r = bpy.data.objects.new(name, None); scene.collection.objects.link(r)
                for o in objs:
                    scene.collection.objects.link(o)
            mesh.export(out / (name + '.fbx'), r, objs)
            print('  %s.fbx %.1f MB' % (name, (out / (name + '.fbx')).stat().st_size / 1e6))
    for g, objs in (('碰撞体', cols), ('远景', far)):         # 都收进 blend，默认隐藏
        q = bpy.data.collections.new(g); scene.collection.children.link(q)
        for o in objs:
            for u in list(o.users_collection):
                u.objects.unlink(o)
            q.objects.link(o)
        q.hide_viewport = q.hide_render = True
    bpy.ops.wm.save_as_mainfile(filepath=str(blend), compress=True)
    print('完成 %.1f 秒，blend %.1f MB' % (time.time() - t0, blend.stat().st_size / 1e6))


if __name__ == '__main__':
    main()
