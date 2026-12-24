"""镜原市路网 roads：一条命令从零重建全部产物。

    python build.py              贴图、模型、FBX、layout.json、materials.json、roads.blend，最后跑验收
    python build.py --keep-tex   贴图不重画（只改模型时用）
    python build.py --no-check   不跑验收
    python build.py --out DIR    写到别的目录（复现检查用）

需要 bpy 5.2.3、numpy、scipy、pillow，以及 fonts-noto-cjk。
"""
import os
import sys

if os.environ.get('PYTHONHASHSEED') != '0':      # FBX 里的编号来自字符串哈希，固定下来才能逐字节复现
    os.environ['PYTHONHASHSEED'] = '0'
    os.execv(sys.executable, [sys.executable, *sys.argv])

import argparse
import datetime as _dt
import json
import math
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import bpy
import numpy as np
from mathutils import Matrix

import textures
from far import build_far
from ground import JUNC, Ground
from kit import Kit, assemble
from plan import Plan
from street import World

GAME = HERE.parents[2] / 'game/Assets/SystemPrompt/Resources/World/roads'
SCENE_ROTATION = Matrix.Rotation(math.pi, 4, 'Z')
# 原样照抄 assets/scenes/cache_sea_deep/export_fbx.py
SETTINGS = dict(axis_forward='-Z', axis_up='Y', apply_scale_options='FBX_SCALE_UNITS',
                bake_space_transform=True, mesh_smooth_type='FACE', object_types={'MESH', 'EMPTY'},
                use_selection=True, add_leaf_bones=False, bake_anim=False, use_mesh_modifiers=True,
                path_mode='STRIP', use_custom_props=True)

W_, S_ = '#FFFFFF', '#A9A3CC'
MATERIALS = {
    'M_asphalt': dict(kind='ground', color='#8F94A6', shade='#5F6283', tex='asphalt.png', night=0),
    'M_pave': dict(kind='ground', color=W_, shade='#A7A2CB', tex='pave.png', night=0),
    'M_trim': dict(kind='ground', color=W_, shade='#A7A2CB', tex='trim.png', night=0),
    'M_detail': dict(kind='ground', color=W_, shade='#A7A2CB', tex='detail.png', night=0),
    'M_props': dict(kind='opaque', color=W_, shade=S_, tex='props.png', night=0),
    'M_sign': dict(kind='sign', color=W_, shade='#B4AED4', tex='sign.png', night=.45),
    'M_cut': dict(kind='cutout', color=W_, shade='#B0A6CF', tex='cut.png', night=0),
    'M_window': dict(kind='window', color=W_, shade='#A9B0DA', tex='props.png', night=1.1),
    'M_beacon': dict(kind='lamp', color='#FFB23E', shade='#E08A3C', tex='signal.png', night=1.6),
    'M_lamp': dict(kind='lamp', color='#FFF0CC', shade='#F3DDB0', tex='signal.png', night=2.2),
    'M_lamp_red': dict(kind='lamp', color='#FF5A4C', shade='#C9414C', tex='signal.png', night=1.8),
    'M_signal_red': dict(kind='lamp', color='#FF5548', shade='#D9434A', tex='signal.png', night=2.0),
    'M_signal_yellow': dict(kind='lamp', color='#FFC93C', shade='#E3A236', tex='signal.png', night=2.0),
    'M_signal_green': dict(kind='lamp', color='#3FDC97', shade='#2FB38A', tex='signal.png', night=2.0),
}


# ---------------------------------------------------------------- 网格与材质
def linear(hexs):
    c = np.array([int(hexs[i:i + 2], 16) for i in (1, 3, 5)]) / 255
    return tuple(np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)) + (1.0,)


def make_materials(tex_dir):
    imgs, out = {}, {}
    for name, m in MATERIALS.items():
        mat = bpy.data.materials.new(name)
        mat.use_nodes = True
        nt = mat.node_tree
        nt.nodes.clear()
        o = nt.nodes.new('ShaderNodeOutputMaterial')
        b = nt.nodes.new('ShaderNodeBsdfPrincipled')
        b.inputs['Roughness'].default_value = 1.0
        b.inputs['Specular IOR Level'].default_value = 0.0
        t = nt.nodes.new('ShaderNodeTexImage')
        if m['tex'] not in imgs:
            imgs[m['tex']] = bpy.data.images.load(str(tex_dir / m['tex']))
        t.image = imgs[m['tex']]
        mul = nt.nodes.new('ShaderNodeMix')
        mul.data_type, mul.blend_type = 'RGBA', 'MULTIPLY'
        mul.inputs['Factor'].default_value = 1.0
        mul.inputs[7].default_value = linear(m['color'])
        nt.links.new(t.outputs['Color'], mul.inputs[6])
        nt.links.new(mul.outputs[2], b.inputs['Base Color'])
        if m['kind'] == 'lamp':
            nt.links.new(mul.outputs[2], b.inputs['Emission Color'])
            b.inputs['Emission Strength'].default_value = .6
        nt.links.new(b.outputs[0], o.inputs['Surface'])
        mat.diffuse_color = linear(m['color'])
        out[name] = mat
    return out


def link_alpha(mats):
    """镂空材质接上透明通道。要在导出 FBX 之后做：导出器会把直连的贴图连同本机绝对路径写进 FBX。"""
    for name, m in MATERIALS.items():
        if m['kind'] == 'cutout':
            nt = mats[name].node_tree
            node = {n.type: n for n in nt.nodes}
            nt.links.new(node['TEX_IMAGE'].outputs['Alpha'], node['BSDF_PRINCIPLED'].inputs['Alpha'])


def make_mesh(name, d, mats, coll, origin=(0, 0, 0), attrs=True):
    V, F = d['V'] - np.array(origin, float), d['F']
    n, m = len(V), len(F)
    me = bpy.data.meshes.new(name)
    me.vertices.add(n)
    me.vertices.foreach_set('co', V.astype(np.float32).ravel())
    me.loops.add(3 * m)
    me.loops.foreach_set('vertex_index', F.astype(np.int32).ravel())
    me.polygons.add(m)
    me.polygons.foreach_set('loop_start', np.arange(0, 3 * m, 3, dtype=np.int32))
    if attrs:
        for s in d['mats']:
            me.materials.append(mats[s])
        me.polygons.foreach_set('material_index', d['M'].astype(np.int32))
    me.update(calc_edges=True)
    if attrs:
        uv = me.uv_layers.new(name='UVMap')
        uv.uv.foreach_set('vector', d['UV'].astype(np.float32).ravel())
        c = np.ones((3 * m, 4), np.float32)
        c[:, :3] = np.round(d['C'].reshape(-1, 3) * 255) / 255
        col = me.color_attributes.new('Col', 'BYTE_COLOR', 'CORNER')
        col.data.foreach_set('color_srgb', c.ravel())
        me.color_attributes.active_color = col
        me.shade_smooth()
        me.normals_split_custom_set(d['N'].reshape(-1, 3).astype(np.float32))
    assert not me.validate(verbose=True), name
    ob = bpy.data.objects.new(name, me)
    ob.location = origin
    coll.objects.link(ob)
    return ob


def export(path, root_name, objects):
    """根 Empty 在原点，网格直接挂它下面，世界矩阵左乘绕 Z 转 180°。"""
    root = bpy.data.objects.new(root_name, None)
    bpy.context.scene.collection.objects.link(root)
    bpy.context.view_layer.update()          # 新建对象的 location 要刷新后才进 matrix_world
    keep = [(o, o.matrix_world.copy()) for o in objects]
    for o, m in keep:
        o.parent = root
        o.matrix_world = SCENE_ROTATION @ m
    bpy.context.view_layer.update()
    bpy.ops.object.select_all(action='DESELECT')
    for o in [root, *objects]:
        o.hide_set(False)
        o.select_set(True)
    bpy.context.view_layer.objects.active = root
    bpy.ops.export_scene.fbx(filepath=str(path), **SETTINGS)
    for o, m in keep:
        o.parent = None
        o.matrix_world = m
    bpy.data.objects.remove(root)
    bpy.context.view_layer.update()


def freeze_time():
    """FBX 头里写死时间，重跑才能逐字节一致。"""
    from io_scene_fbx import export_fbx_bin

    class Fixed(_dt.datetime):
        @classmethod
        def now(cls, tz=None):
            return cls(2026, 4, 1, 8, 0, 0)

    class Mod:
        datetime = Fixed
        timezone, timedelta = _dt.timezone, _dt.timedelta
    export_fbx_bin.datetime = Mod


def weld(d):
    """碰撞体：位置相同的顶点合并。"""
    q = np.round(d['V'] * 1e4).astype(np.int64)
    _, first, inv = np.unique(q, axis=0, return_index=True, return_inverse=True)
    F = inv.reshape(-1)[d['F']]
    ok = (F[:, 0] != F[:, 1]) & (F[:, 1] != F[:, 2]) & (F[:, 0] != F[:, 2])
    return dict(V=d['V'][first], F=F[ok])


# ---------------------------------------------------------------- 主流程
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--keep-tex', action='store_true')
    ap.add_argument('--no-check', action='store_true')
    ap.add_argument('--out', default=None)
    a = ap.parse_args()
    game = Path(a.out) / 'game' if a.out else GAME
    here = Path(a.out) / 'art' if a.out else HERE
    game.mkdir(parents=True, exist_ok=True)
    here.mkdir(parents=True, exist_ok=True)
    tex = game / 'tex'
    cache = here / '.rects.json'
    t0 = time.time()
    if a.keep_tex and cache.exists():
        rects = {s: {k: tuple(v) for k, v in r.items()} for s, r in json.loads(cache.read_text()).items()}
    else:
        rects = textures.build(tex)
        cache.write_text(json.dumps(rects))
    print(f'贴图 {time.time() - t0:.1f}s')

    w = World(rects)
    g = Ground(w.k, w.c)
    g.roads()
    g.markings()
    g.collision()
    n_ground = w.k.tris()
    pl = Plan(w, g.crossings)
    layout = pl.run()
    print(f'几何 {time.time() - t0:.1f}s  地面 {n_ground} 面，总计 {w.k.tris()} 面，碰撞 {w.c.tris()} 面，道具 {len(layout["props"])} 件')
    for s in pl.skipped:
        print('  跳过', *s)

    fk = Kit(rects)
    build_far(fk, g)
    near, far, col = assemble(w.k.parts), assemble(fk.parts), assemble(w.c.parts)
    cv = np.concatenate([d['V'] for d in col.values()])
    cf, off = [], 0
    for d in col.values():
        cf.append(d['F'] + off)
        off += len(d['V'])
    static = weld(dict(V=cv, F=np.concatenate(cf)))

    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.unit_settings.system, sc.unit_settings.scale_length = 'METRIC', 1.0
    mats = make_materials(tex)
    colls = {}
    for n in ('Roads', 'Far', 'Collision'):
        colls[n] = bpy.data.collections.new(n)
        sc.collection.children.link(colls[n])
    A = {}
    for n, d in near.items():
        org = (0, 0, 0)
        if n.startswith('A_'):
            j = '_'.join(n.split('_')[2:4])
            org = (*JUNC[j], 0)
        A[n] = make_mesh(n, d, mats, colls['Roads'], org)
    freeze_time()
    export(game / 'roads.fbx', 'roads', [A[n] for n in sorted(A)])
    C = make_mesh('C_static', static, mats, colls['Collision'], attrs=False)
    export(game / 'roads_col.fbx', 'roads_col', [C])
    for o in A.values():                      # 近景和远景的切块同名，先让出名字
        o.name = 'near.' + o.name
    B = [make_mesh(n, d, mats, colls['Far']) for n, d in far.items()]
    export(game / 'roads_far.fbx', 'roads_far', B)
    for o in B:
        o.name = 'Far_' + o.name
    for o in A.values():
        o.name = o.name.replace('near.', '')
    link_alpha(mats)
    print(f'导出 {time.time() - t0:.1f}s')

    dump = lambda o: json.dumps(o, ensure_ascii=False, separators=(',', ':'))
    lines = ['{']
    for i, (k, v) in enumerate(layout.items()):
        end = ',' if i < len(layout) - 1 else ''
        if isinstance(v, list) and v:
            lines.append(f'"{k}":[\n' + ',\n'.join(dump(x) for x in v) + ']' + end)
        else:
            lines.append(f'"{k}":{dump(v)}{end}')
    (game / 'layout.json').write_text('\n'.join(lines) + '\n}\n', encoding='utf-8')
    (game / 'materials.json').write_text('{\n' + ',\n'.join(f'  "{k}": {json.dumps(v, ensure_ascii=False)}' for k, v in MATERIALS.items()) + '\n}\n', encoding='utf-8')

    colls['Far'].hide_viewport = colls['Collision'].hide_viewport = True
    colls['Far'].hide_render = colls['Collision'].hide_render = True
    bpy.ops.file.pack_all()
    sc.render.engine = 'BLENDER_EEVEE'
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(here / 'roads.blend'), compress=True)
    tri = {n: len(d['F']) for n, d in near.items()}
    stats = dict(triangles=sum(tri.values()), chunks=len([n for n in near if n.startswith('V_')]), animated=len([n for n in near if n.startswith('A_')]),
                 max_slots=max(len(d['mats']) for d in near.values()), far=sum(len(d['F']) for d in far.values()), collision=len(static['F']), props=len(layout['props']))
    print(json.dumps(stats, ensure_ascii=False))
    for f in sorted(game.glob('*.fbx')) + [here / 'roads.blend']:
        print(f'  {f.name} {f.stat().st_size / 1e6:.2f} MB')
    print(f'完成 {time.time() - t0:.1f}s')
    if not a.no_check:
        import subprocess
        sys.exit(subprocess.call([sys.executable, str(HERE / 'check.py'), '--game', str(game), '--art', str(here)]))


if __name__ == '__main__':
    main()
