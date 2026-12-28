# -*- coding: utf-8 -*-
"""验收：重新导入 FBX 核对，查点位、路网、可达性、贴图，再从零重跑一遍比对。结果写进 report.json。

    python verify.py                 全部（约 1 分钟，各部分并行）
    python verify.py --dir 目录       验收别处的产物（build.py --out 的输出），报告也写到那里
    python verify.py --only layout   只跑一部分：fbx、layout、tex、rerun（逗号分隔），只打印不写报告
"""
import hashlib
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from collections import Counter, deque
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
GAME = HERE.parents[2] / 'game/Assets/SystemPrompt/Resources/World/station'
KEY = 'station'
LIMIT = dict(station=300000, station_col=8000, station_far=6000)
MOVE = re.compile(r'\.\d{3}$')
# 公共道具的占地：宽、深、高（规格里的尺寸；树只算树干）。没写的不挡路
PROPS = dict(vending_a=(1.15, .75, 1.83), vending_b=(1.15, .75, 1.83), bench_wood=(1.6, .6, .8), bench_stone=(1.8, .5, .45), bins=(1.2, .5, 1.), mailbox=(.5, .5, 1.35), phone_booth=(.95, .95, 2.3), bike_a=(.55, 1.7, 1.05), bike_b=(.55, 1.7, 1.05),
             bike_rack=(2.5, .8, .9), lamp_street=(.3, .3, 6.5), lamp_retro=(.3, .3, 3.8), bollard=(.25, .25, .8), planter=(1.2, .45, .6), pots=(.9, .5, .6), a_board=(.6, .6, .9), notice_board=(1.8, .2, 2.), fountain_drink=(.4, .4, .95),
             crates=(.9, .6, .9), boxes=(1., .8, .8), cafe_set=(1.6, 1.6, .75), parasol_set=(2.2, 2.2, .8), gacha=(1.2, .45, 1.3), wifi_beacon=(.8, .8, 3.2), bush_round=(1., 1., .8), hedge=(2., .7, .9), sakura_a=(.6, .6, 3.), sakura_b=(.6, .6, 3.), sakura_c=(.6, .6, 3.),
             sakura_young=(.4, .4, 2.), tree_green_a=(.6, .6, 3.), tree_green_b=(.6, .6, 3.), ginkgo=(.6, .6, 3.), scooter=(.7, 1.8, 1.1))
SPOT = 'talk shop sit look item photo stall board cat wifi phone'.split()
POSE = 'stand sit lean phone queue work chat'.split()


class Report(list):
    def ok(s, name, good, **detail):
        s.append(dict(name=name, ok=bool(good), **detail))
        print('  %s %s  %s' % ('✓' if good else '✗', name, json.dumps(detail, ensure_ascii=False)[:420]), flush=True)


def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()


# ---------------------------------------------------------------- FBX
def grab(o):
    """一个网格对象的逐角数据（世界坐标）。"""
    import numpy as np
    me, M = o.data, np.array(o.matrix_world)
    n, L = len(me.vertices), len(me.loops)
    v = np.empty(n * 3, np.float32); me.vertices.foreach_get('co', v)
    v = v.reshape(-1, 3).astype(np.float64) @ M[:3, :3].T + M[:3, 3]
    i = np.empty(L, np.int32); me.loops.foreach_get('vertex_index', i)
    w = np.empty(L * 3, np.float32); me.corner_normals.foreach_get('vector', w)
    w = w.reshape(-1, 3) @ M[:3, :3].T
    w /= np.maximum(np.linalg.norm(w, axis=1, keepdims=True), 1e-9)
    uv = np.zeros(L * 2, np.float32)
    if me.uv_layers:
        me.uv_layers[0].data.foreach_get('uv', uv)
    c, col = me.color_attributes.get('Col'), None
    if c is not None and c.data_type == 'BYTE_COLOR' and c.domain == 'CORNER':
        col = np.empty(L * 4, np.float32); c.data.foreach_get('color_srgb', col); col = col.reshape(-1, 4)
    mi = np.empty(len(me.polygons), np.int32); me.polygons.foreach_get('material_index', mi)
    names = [MOVE.sub('', m.name) for m in me.materials if m]
    return dict(P=v[i], N=w, UV=uv.reshape(-1, 2), uvs=len(me.uv_layers), C=col, faces=len(me.polygons), tri=L == len(me.polygons) * 3, names=names, mat=[names[k] for k in mi] if names else [],
                parent=o.parent.name if o.parent else None, local=[list(r) for r in o.matrix_local], pivot=np.array(M[:3, 3]))


def load_fbx(path):
    """重新导入，返回 (根的名字和位置, {对象名: 逐角数据，已转回「北朝 +Y」})。"""
    import bpy
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=str(path))
    bpy.context.view_layer.update()
    out = {o.name: grab(o) for o in bpy.data.objects if o.type == 'MESH'}
    for q in out.values():                           # 导出时绕 Z 转了半圈
        q['P'][:, :2] *= -1; q['N'][:, :2] *= -1; q['pivot'][:2] *= -1
    return [(o.name, list(o.matrix_world.translation)) for o in bpy.data.objects if o.type == 'EMPTY'], out


def show():
    """碰撞体和远景收在隐藏的集合里，不打开的话 matrix_world 不会刷新。"""
    import bpy
    for c in bpy.data.collections:
        c.hide_viewport = False
    bpy.context.view_layer.update()


def load_blend(path):
    import bpy
    bpy.ops.wm.open_mainfile(filepath=str(path))
    show()
    return {o.name: grab(o) for o in bpy.data.objects if o.type == 'MESH'}


def blend_digest(path):
    """blend 文件里带内存地址，逐字节比不了，比内容：网格、材质、变换。"""
    import bpy
    import numpy as np
    bpy.ops.wm.open_mainfile(filepath=str(path))
    show()
    h = hashlib.sha256()
    for o in sorted(bpy.data.objects, key=lambda o: o.name):
        h.update(('%s %s %s' % (o.name, o.type, [round(x, 6) for r in o.matrix_world for x in r])).encode())
        if o.type == 'MESH':
            q = grab(o)
            for a in ('P', 'N', 'UV', 'C'):
                if q[a] is not None:
                    h.update(np.ascontiguousarray(np.round(q[a], 6).astype(np.float32) + 0.).tobytes())
            h.update(str(q['mat']).encode())
    return h.hexdigest()


def raw_fbx(path):
    """不经过 Blender 的导入器，直接读 FBX 里的数，按 Unity 的规则（x 取反）换成 Unity 坐标的包围盒。"""
    from io_scene_fbx import parse_fbx
    import numpy as np
    root, ver = parse_fbx.parse(str(path))
    top = {e.id: e for e in root.elems}
    unit = [p.props[4] for e in top[b'GlobalSettings'].elems if e.id == b'Properties70' for p in e.elems if p.props[0] == b'UnitScaleFactor'][0]
    geo, mod, turned, paths = {}, {}, [], []
    for e in top[b'Objects'].elems:
        if e.id == b'Geometry':
            geo[e.props[0]] = np.array(next(q for q in e.elems if q.id == b'Vertices').props[0]).reshape(-1, 3)
        elif e.id == b'Model':
            t, name = np.zeros(3), e.props[1].split(b'\x00')[0].decode()
            for q in e.elems:
                if q.id == b'Properties70':
                    for p in q.elems:
                        if p.props[0] == b'Lcl Translation':
                            t = np.array(p.props[4:7])
                        if (p.props[0] == b'Lcl Rotation' and max(map(abs, p.props[4:7])) > 1e-5) or (p.props[0] == b'Lcl Scaling' and max(abs(x - 1) for x in p.props[4:7]) > 1e-6):
                            turned.append(name)
            mod[e.props[0]] = (name, t)
        elif e.id in (b'Texture', b'Video'):
            paths.append(e.props[1].split(b'\x00')[0].decode())
    out = {}
    for c in top[b'Connections'].elems:
        a, b = c.props[1], c.props[2]
        if a in geo and b in mod:
            v = (geo[a] + mod[b][1]) * unit / 100 * np.array([-1, 1, 1])
            out[mod[b][0]] = (v.min(0), v.max(0))
    return unit, out, turned, paths


def part_fbx(d, blend):
    import numpy as np
    R = Report()
    mats = json.loads((d / 'materials.json').read_text(encoding='utf-8'))
    lay = json.loads((d / 'layout.json').read_text(encoding='utf-8'))
    src = load_blend(blend)
    used, stat = set(), {}
    for f in (KEY, KEY + '_col', KEY + '_far'):
        root, obs = load_fbx(d / (f + '.fbx'))
        n = sum(q['faces'] for q in obs.values())
        R.ok(f + ' 面数在上限内，全是三角面', n <= LIMIT[f] and all(q['tri'] for q in obs.values()), 三角面=n, 上限=LIMIT[f], 对象=len(obs))
        eye = max(abs(q['local'][i][j] - (i == j)) for q in obs.values() for i in range(3) for j in range(3))
        R.ok(f + ' 只有一个原点处的根，网格直接挂在下面，旋转缩放已应用', len(root) == 1 and max(map(abs, root[0][1])) < 1e-6 and all(q['parent'] == root[0][0] for q in obs.values()) and eye < 1e-6, 根=root, 最大偏差=round(eye, 8))
        miss, e = sorted(n for n in obs if n not in src), dict(位置=0., 原点=0., 法线=0., UV=0., 顶点色=0.)
        order = True
        for name, q in obs.items():
            if name in miss:
                continue
            a = src[name]
            if len(a['P']) != len(q['P']):
                order = False; continue
            e['位置'] = max(e['位置'], float(np.abs(a['P'] - q['P']).max())); e['原点'] = max(e['原点'], float(np.abs(a['pivot'] - q['pivot']).max()))
            if f != KEY + '_col':
                e['法线'] = max(e['法线'], float(np.abs(a['N'] - q['N']).max())); e['UV'] = max(e['UV'], float(np.abs(a['UV'] - q['UV']).max())); e['顶点色'] = max(e['顶点色'], float(np.abs(a['C'] - q['C']).max()))
                order = order and a['mat'] == q['mat']
        R.ok(f + ' 重新导入后逐角比对 station.blend：位置、原点、法线、UV、顶点色、材质都一致', not miss and order and e['位置'] < 1e-4 and e['原点'] < 1e-4 and e['法线'] < .02 and e['UV'] < 1e-4 and e['顶点色'] < .003, 最大误差={k: round(v, 5) for k, v in e.items()}, 对不上的=miss)
        if f != KEY + '_col':
            slots = {n: len(q['names']) for n, q in obs.items()}
            names = {m for q in obs.values() for m in q['names']}
            used |= names
            R.ok(f + ' 材质都在 materials.json 里，每块不超过 12 槽', names <= set(mats) and max(slots.values()) <= 12, 材质数=len(names), 最多槽=max(slots.values()), 多出来的=sorted(names - set(mats)))
            R.ok(f + ' 都有 UV0 和顶点色 Col（byte，逐角）', all(q['uvs'] == 1 and q['C'] is not None for q in obs.values()), 缺=[n for n, q in obs.items() if q['uvs'] != 1 or q['C'] is None])
            C, P, W = (np.concatenate([q[a] for q in obs.values()]) for a in ('C', 'P', 'N'))
            p = P.reshape(-1, 3, 3); g = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]); w = W.reshape(-1, 3, 3).mean(1)
            leaf = np.array([m == 'M_Leaf' for q in obs.values() for m in q['mat']])      # 叶片的法线故意朝上，明暗才柔和
            zero, flip = int((np.linalg.norm(g, axis=1) < 1e-9).sum()), int((((g * w).sum(1) < -1e-9) & ~leaf).sum())
            R.ok(f + ' 顶点色 A 全是 1、R 不低于 0.5，没有零面积面，法线和绕序同向（叶片除外）', C[:, 3].min() > .99 and C[:, 0].min() >= .49 and zero == 0 and flip == 0, 零面积=zero, 法线反向=flip, RGBA最小=np.round(C.min(0), 2).tolist(), RGBA最大=np.round(C.max(0), 2).tolist())
        unit, box, turned, paths = raw_fbx(d / (f + '.fbx'))
        lo, hi = np.min([b[0] for b in box.values()], 0), np.max([b[1] for b in box.values()], 0)
        stat[f] = dict(三角面=n, 对象=len(obs), MB=round((d / (f + '.fbx')).stat().st_size / 1e6, 2), Unity范围=[np.round(lo, 2).tolist(), np.round(hi, 2).tolist()])
        R.ok(f + ' 直接读 FBX 原始数据：不出自己的地界（南边到 -85）、没有残留旋转、没写进贴图路径', unit == 100 and lo[0] >= -73.21 and hi[0] <= 73.21 and lo[2] >= -85.01 and hi[2] <= 73.01 and not turned and not paths, 单位系数=unit, 最小=np.round(lo, 2).tolist(), 最大=np.round(hi, 2).tolist(), 带旋转的=turned[:3], 贴图=paths[:3])
        if f == KEY:
            c, e, w = ((box[n][0] + box[n][1]) / 2 for n in ('A_ClockMinute', 'A_EggSign', 'A_FerrisWheel'))
            R.ok('换算到 Unity：大钟在南、摩天轮在东、煎蛋招牌在西南', abs(c[0]) < .5 and -43 < c[2] < -41 and w[0] > 50 and e[0] < -44 and -12 < e[2] < -8, 大钟=np.round(c, 2).tolist(), 摩天轮=np.round(w, 2).tolist(), 煎蛋=np.round(e, 2).tolist())
            size = {n: np.round((b[1] - b[0])[[0, 2]], 1).tolist() for n, b in box.items() if n.startswith('V_')}
            R.ok('切块约 48 米见方', all(max(s) <= 62 for s in size.values()), 各块东西南北=size)
            mv = {m['object'] for m in lay['movers']}; an = {n for n in obs if n.startswith('A_')}
            R.ok('活动件和 layout.movers 一一对应', mv == an and all(n.startswith(('V_', 'A_')) for n in obs), 数量=len(an), 对不上=sorted(mv ^ an))
        if f == KEY + '_col':
            want = {m['collider'] for m in lay['movers'] if 'collider' in m} | {'C_static'}
            R.ok('碰撞体名字对得上：C_static 加每个挡路活动件的 C_', set(obs) == want, 数量=len(obs), 对不上=sorted(set(obs) ^ want))
    R.ok('materials.json 里没有用不到的材质', set(mats) == used, 没用到=sorted(set(mats) - used))
    return dict(checks=R, models=stat)


# ---------------------------------------------------------------- 点位、路网、可达性
def prop_boxes(lay):
    """道具占地 → 三角形。"""
    out = []
    for q in lay['props']:
        if q['id'] in PROPS:
            w, dd, h = (v * q.get('scale', 1) for v in PROPS[q['id']])
            a = math.radians(q['yaw'])
            c, s = math.cos(a), math.sin(a)          # yaw 顺时针：正面朝 (sin, cos)
            x, z, y = q['pos']
            P = [(x + u * c + v * s, y - u * s + v * c) for u, v in ((-w / 2, -dd / 2), (w / 2, -dd / 2), (w / 2, dd / 2), (-w / 2, dd / 2))]
            for i in range(4):
                a_, b_ = P[i], P[(i + 1) % 4]
                out += [((*a_, z), (*b_, z), (*b_, z + h)), ((*a_, z), (*b_, z + h), (*a_, z + h))]
            out += [((*P[0], z + h), (*P[1], z + h), (*P[2], z + h)), ((*P[0], z + h), (*P[2], z + h), (*P[3], z + h))]
    return out


def opened(m, P, pivot):
    """活动件按 layout 里写的方向和幅度走到头。Unity 是左手系，换到 Blender 坐标转角要反号。"""
    import numpy as np
    from mathutils import Matrix, Vector
    x, y, z = m['axis']
    if m['kind'] == 'slide':
        return P + np.array([x, z, y]) * m['amount']
    M = np.array(Matrix.Rotation(-math.radians(m['amount']), 3, Vector((x, z, y))))
    return (P - pivot) @ M.T + pivot


def edge_clear(tree, a, b):
    """沿一条路网边，左右两侧到障碍的最近距离和位置。"""
    from mathutils import Vector
    L = math.dist(a[:2], b[:2]); n = max(2, int(L / .25)); ux, uy = (b[0] - a[0]) / L, (b[1] - a[1]) / L
    best, off = [(9., None), (9., None)], None
    for i in range(n + 1):
        t = i / n; x, y, z = (a[j] + (b[j] - a[j]) * t for j in range(3))
        x, y = max(-72.97, min(72.97, x)), min(72.97, y)     # 口子的节点正好在边界线上，往里收一点再打射线
        h = tree.ray_cast(Vector((x, y, z + .9)), Vector((0, 0, -1)), 2.4)
        if h[0] is None or abs(h[0].z - z) > .75:
            off = (round(x, 1), round(y, 1)); continue
        for s, v in enumerate(((-uy, ux, 0.), (uy, -ux, 0.))):
            for e in (.3, .6, .95, 1.4):
                r = tree.ray_cast(Vector((x, y, h[0].z + e)), Vector(v), 4.)
                if r[0] is not None and r[3] < best[s][0]:
                    best[s] = (r[3], (round(r[0].x, 2), round(r[0].y, 2), e))
    return best, off


def part_layout(d, blend):
    import numpy as np
    R = Report()
    lay = json.loads((d / 'layout.json').read_text(encoding='utf-8'))
    need = ('key', 'version', 'spawns', 'doors', 'spots', 'stands', 'walk', 'props', 'lamps', 'sounds', 'movers', 'areas', 'bus_bays', 'taxi_bays')
    R.ok('layout 字段齐全、kind 和 pose 都在规格里、id 不重复', all(k in lay for k in need) and lay['key'] == KEY and all(s['kind'] in SPOT for s in lay['spots']) and all(s['pose'] in POSE for s in lay['stands']) and len({s['id'] for s in lay['spots'] + lay['doors']}) == len(lay['spots'] + lay['doors']),
         spots=dict(Counter(s['kind'] for s in lay['spots'])), 其余={k: len(lay[k]) for k in need[2:] if k not in ('spots', 'walk')})
    R.ok('stands ≥ 25、spots ≥ 12、恰好一个 wifi 位、有 train_inside 和 train_stop、3 个公交泊位', len(lay['stands']) >= 25 and len(lay['spots']) >= 12 and sum(s['kind'] == 'wifi' for s in lay['spots']) == 1 and any(q['id'] == 'train_inside' for q in lay['doors'])
         and any(s['id'] == 'train_stop' and s['kind'] == 'look' for s in lay['spots']) and len(lay['bus_bays']) == 3 and len(lay['taxi_bays']) >= 1, stands=len(lay['stands']), spots=len(lay['spots']))
    _, obs = load_fbx(d / (KEY + '_col.fbx'))
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    near = {m['collider']: m for m in lay['movers'] if m['on'] == 'near' and 'collider' in m}
    tree = lambda T: BVHTree.FromPolygons(np.asarray(T, np.float64).reshape(-1, 3).tolist(), [(i, i + 1, i + 2) for i in range(0, len(T) * 3, 3)], all_triangles=True)
    st = np.concatenate([(opened(near[n], q['P'], q['pivot']) if n in near else q['P']).reshape(-1, 3, 3) for n, q in obs.items()])      # 自动门、闸机翻板按 layout 打开
    sh = np.concatenate([q['P'].reshape(-1, 3, 3) for q in obs.values()])
    boxes = {i: prop_boxes(dict(props=[q])) for i, q in enumerate(lay['props'])}
    pb = np.array([t for b in boxes.values() for t in b], np.float64)
    solid, full, shut = tree(st), tree(np.concatenate([st, pb])), tree(np.concatenate([sh, pb]))
    DN, UP = Vector((0, 0, -1)), Vector((0, 0, 1))
    B = lambda p: (p[0], p[2], p[1])
    ground = lambda t, x, y, z, up=.5: (lambda h: h[0].z if h[0] is not None else None)(t.ray_cast(Vector((x, y, z + up)), DN, up + 1.5))

    def gap(t, x, y, z, hs=(.5, .95, 1.4)): return min(t.find_nearest(Vector((x, y, z + h)))[3] for h in hs)

    def inside(t, x, y, z):
        """最近的面背对着它，又四面八方都是背面，才算在实体里。"""
        p = Vector((x, y, z)); q = t.find_nearest(p)
        if (p - q[0]).dot(q[1]) >= -1e-6:
            return False
        n = 0
        for i in range(8):
            v = Vector((math.cos(i * math.pi / 4 + .1), math.sin(i * math.pi / 4 + .1), .02))
            h = t.ray_cast(p, v, 80)
            n += h[0] is not None and h[1].dot(v) > 0
        return n >= 5
    # 每个点都要踩在地上、不在实体里
    bad = []
    for kind, L in (('spawn', lay['spawns']), ('door', lay['doors']), ('spot', lay['spots']), ('stand', lay['stands'])):
        for i, q in enumerate(L):
            x, y, z = B(q['pos']); name = '%s %s' % (kind, q.get('id', i))
            g = ground(solid, x, y, z, .3)
            if g is None:
                bad.append((name, '脚下没有地面')); continue
            if q.get('kind') == 'sit' or q.get('pose') == 'sit' or z - g > .2:
                if not -.02 <= z - g <= .75: bad.append((name, '坐面离地 %.2f' % (z - g)))
                if gap(solid, x, y, z, (.35, .7)) < .12 or inside(solid, x, y, z + .5): bad.append((name, '坐着会卡进东西'))
                a = math.radians(q['yaw']); u, v = x + math.sin(a) * .75, y + math.cos(a) * .75
                f = ground(solid, u, v, z, .3)
                if f is None or not .25 <= z - f <= .75: bad.append((name, '坐面前方的地离坐面 %s' % (None if f is None else round(z - f, 2))))
            else:
                if abs(z - g) > .05: bad.append((name, '离地 %.2f' % (z - g)))
                r = .2 if q.get('pose') in ('lean', 'work') else .3
                m = gap(full, x, y, z)
                if (kind != 'door' and m < r) or inside(full, x, y, z + .9): bad.append((name, '离障碍 %.2f' % m))
    R.ok('每个点都在地面上、不在碰撞体或道具里', not bad, 点数=sum(len(lay[k]) for k in ('spawns', 'doors', 'spots', 'stands')), 问题=bad[:30])
    soft = ('sakura', 'tree', 'ginkgo', 'bush', 'flowers', 'planter', 'hedge', 'grass')
    pq = [(q['id'], q['pos']) for q in lay['props'] if not q['id'].startswith(soft) and (lambda g, z: g is None or abs(g - z) > .06)(ground(solid, *B(q['pos']), .3), q['pos'][1])]
    R.ok('道具都落在地面上（种在花坛、屋顶花园里的花木除外）', not pq, 问题=pq[:20])
    hit = []
    for i, b in boxes.items():
        q = lay['props'][i]
        if not b or q['id'].startswith(soft):
            continue
        c = np.mean(np.array(b).reshape(-1, 3), 0); s = (np.array(b).reshape(-1, 3) - c) * .97 + c; s[:, 2] = np.maximum(s[:, 2], q['pos'][1] + .06)
        t = tree(s.reshape(-1, 3, 3))
        if t.overlap(solid): hit.append((q['id'], q['pos'], '插进墙或花坛'))
        near_ = [j for j in boxes if j > i and boxes[j] and math.dist(q['pos'], lay['props'][j]['pos']) < 3.6 and not ({q['id'][:4], lay['props'][j]['id'][:4]} == {'bike'})]
        for j in near_:
            if t.overlap(tree(np.array(boxes[j]))): hit.append((q['id'], q['pos'], '碰到 ' + lay['props'][j]['id']))
    R.ok('道具不互相穿插，不插进墙（自行车停在车架里除外）', not hit, 道具=len(lay['props']), 问题=hit[:20])
    w = next(s for s in lay['spots'] if s['kind'] == 'wifi'); x, y, z = B(w['pos'])
    m = min(full.find_nearest(Vector((x, y, z + h)))[3] for h in (1.3, 1.8, 2.4))
    R.ok('信标位直径 2 米内没有遮挡', m >= 1., 最近障碍=round(m, 2))
    # 路网
    N, E = [B(p) for p in lay['walk']['nodes']], lay['walk']['edges']
    adj = {i: set() for i in range(len(N))}
    for a, b, _w in E:
        adj[a].add(b); adj[b].add(a)
    seen, q = {0}, deque([0])
    while q:
        for j in adj[q.popleft()] - seen:
            seen.add(j); q.append(j)
    gates = {'北口': (0., 73.), '西口': (-73., 0.)}
    at = {n: any(math.dist(p, m[:2]) < .01 for m in N) for n, p in gates.items()}
    R.ok('路网连通，接到两个口子的边界中点', len(seen) == len(N) and all(at.values()), 节点=len(N), 边=len(E), 口子=at)
    off, tight, wide = [], [], []
    for a, b, wd in E:
        c, o = edge_clear(full, N[a], N[b])
        if o: off.append((a, b, o))
        m = min(c[0][0], c[1][0]) * 2
        wide.append(round(min(m, wd), 2))
        if m < wd - .05: tight.append((a, b, wd, round(m, 2), c[0][1] if c[0][0] < c[1][0] else c[1][1]))
    slim = [(a, b, wd) for a, b, wd in E if wd < 2]
    R.ok('路网的边都走在地面上，两侧净宽不小于标的宽度；除了闸机通道都 ≥ 2 米', not off and not tight and len(slim) <= 1, 离地的=off[:8], 太窄的=tight[:12], 窄于2米的=slim)
    # 可达性：0.2 米格子铺开走
    C = .2

    def flood(t, start, r, hs=(.5, .95, 1.4)):
        """从 start 出发，半径 r 的人能走到哪些格子 {(i,j): [z]}。"""
        x, y, z = start
        i, j = round(x / C), round(y / C)
        z = ground(t, x, y, z)
        got = {(i, j): [z]}; Q = deque([(i, j, z)]); dead = set()
        cast, close = t.ray_cast, t.find_nearest
        while Q:
            i, j, z = Q.popleft()
            for a, b in ((i + 1, j), (i - 1, j), (i, j + 1), (i, j - 1)):
                L = got.get((a, b))
                if L is not None and any(abs(v - z) < .4 for v in L): continue
                k = (a, b, round(z * 4))
                if k in dead: continue
                h = cast(Vector((a * C, b * C, z + .45)), DN, 1.2)
                if h[0] is None or abs(h[0].z - z) > .3 or h[1].z < .5: dead.add(k); continue
                v = h[0].z
                if any(close(Vector((a * C, b * C, v + e)), r)[0] is not None for e in hs): dead.add(k); continue
                got.setdefault((a, b), []).append(v); Q.append((a, b, v))
        return got

    def reach(got, x, y, z, r):
        n = int(r / C) + 1; i, j = round(x / C), round(y / C)
        return any(math.hypot(a * C - x, b * C - y) <= r and any(abs(v - z) < .5 for v in got.get((a, b), ())) for a in range(i - n, i + n + 1) for b in range(j - n, j + n + 1))
    s0 = next(s for s in lay['spawns'] if s['id'] == 'from_riverside')
    got = flood(full, B(s0['pos']), .4)
    miss = []
    for kind, L in (('spawn', lay['spawns']), ('door', lay['doors']), ('spot', lay['spots']), ('stand', [dict(q, id=i) for i, q in enumerate(lay['stands']) if q['pose'] != 'work'])):
        for q in L:
            x, y, z = B(q['pos']); g = ground(solid, x, y, z, .3)
            sit = q.get('kind') == 'sit' or q.get('pose') == 'sit'
            if sit:                                  # 坐的点看坐面前面站不站得到
                a = math.radians(q['yaw']); x, y = x + math.sin(a) * .8, y + math.cos(a) * .8
                z = ground(solid, x, y, z, .3) or z
            if not reach(got, x, y, z, .7 if sit else .9 if kind == 'door' else .6 if kind == 'stand' else .45): miss.append((kind, q['id'], q['pos']))
    for i, p in enumerate(N):
        if not reach(got, *p, .5): miss.append(('路网节点', i, [round(v, 1) for v in p]))
    R.ok('0.4 米半径从出生点能走到每扇门、每个 spot、每个站位和路网节点', not miss, 可走面积平方米=round(sum(len(v) for v in got.values()) * C * C), 走不到=miss[:20])
    for n, (gx, gy) in gates.items():                # 口子净宽：正中间往两边连续走得到的格子
        ok = lambda v: ((v, round((gy - .4) / C)) if gx == 0 else (round((gx + .4) / C), v)) in got
        a = b = 0
        while ok(a - 1): a -= 1
        while ok(b + 1): b += 1
        R.ok(n + '走得出去，中间连续净宽 ≥ 6 米', ok(0) and (b - a) * C + .8 >= 6., 净宽=round((b - a) * C + .8, 1) if ok(0) else 0)
    hall = [reach(got, x, y, .12, .5) for x, y in ((-12, -51), (12, -51))]; pf = [reach(got, x, -69.4, 1.4, .5) for x in (-55, 0, 55)]
    R.ok('大厅和站台都走得进去', all(hall) and all(pf), 大厅=hall, 站台=pf)
    ex = flood(shut, B(s0['pos']), .4)
    R.ok('自动门关着就进不了大厅，说明门的碰撞体真的挡在门洞里', not reach(ex, 0, -48, .12, 1.) and reach(ex, 0, -36, .12, 1.))
    # 封边：更瘦的人（0.2 米）、活动件都打开，也不能从东、南两边出去，不能下到轨道
    thin = flood(solid, B(s0['pos']), .2, (.45, .8, 1.15, 1.5))
    X = np.array([(i * C, j * C, z) for (i, j), L in thin.items() for z in L])
    rail, east, low = X[X[:, 1] < -73.45], X[X[:, 0] > 72.7], X[X[:, 2] < -.02]
    R.ok('东、南两边封得住：0.2 米的缝也钻不到轨道和边界外', len(rail) == 0 and len(east) == 0 and len(low) == 0, 轨道=len(rail), 东边界外=len(east), 掉下去=len(low))
    edge = X[(X[:, 1] > 72.7) | (X[:, 0] < -72.7)]
    R.ok('北、西边界上能走出去的地方都接着人行道（高 0.12 或环道口）', len(edge) > 0 and edge[:, 2].max() < .2, 边界格子=len(edge), 最高=round(float(edge[:, 2].max()), 2))
    # 大厅净高：拿看得见的模型量
    src = load_blend(blend)
    v = tree(np.concatenate([q['P'].reshape(-1, 3, 3) for n, q in src.items() if n.startswith(('V_', 'A_')) and n != 'V_far']))
    up = np.array([v.ray_cast(Vector((x, y, 1.9)), UP, 40)[3] or 40. for x in np.arange(-20, 20.1, .5) for y in np.arange(-51.4, -46.4, .5)]) + 1.9 - .12
    R.ok('大厅净高 6 米以上（最低处是吊着的玻璃球灯）', up.min() >= 6., 最低=round(float(up.min()), 2), 中位=round(float(np.median(up)), 2))
    # 看得见却能穿过去：0.3 米半径的人走得到的格子里，膝盖到肩膀的高度不该有实体模型（叶片和水花除外；活动件会让开）
    body = flood(full, B(s0['pos']), .3)
    P, name = [], []
    for n, q in src.items():
        if not n.startswith('V_') or n == 'V_far': continue
        t = q['P'].reshape(-1, 3, 3); s = np.array([m not in ('M_Leaf', 'M_Jet') for m in q['mat']]) & (t[:, :, 2].max(1) > .45) & (t[:, :, 2].min(1) < 3.1)
        P.append(t[s])
    P = np.concatenate(P); area = np.linalg.norm(np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]), axis=1) / 2
    ix = np.repeat(np.arange(len(P)), np.ceil(area / .008).astype(int) + 4); rng = np.random.default_rng(1); u, w = rng.random(len(ix)), rng.random(len(ix)); f = u + w > 1; u[f], w[f] = 1 - u[f], 1 - w[f]
    X = P[ix, 0] + (P[ix, 1] - P[ix, 0]) * u[:, None] + (P[ix, 2] - P[ix, 0]) * w[:, None]
    N = 500; F = np.full((2, 2 * N, 2 * N), np.nan)
    for (i, j), L in body.items():
        for z in L: F[int(z >= .75), i + N, j + N] = z
    i, j = np.rint(X[:, 0] / C).astype(int) + N, np.rint(X[:, 1] / C).astype(int) + N; k = (abs(i - N) < N) & (abs(j - N) < N); X, i, j = X[k], i[k], j[k]
    hit = np.zeros(len(X), bool)
    for g in F: h = X[:, 2] - g[i, j]; hit |= (h > .35) & (h < 1.6)
    where = sorted({(int(round(x)), int(round(y))) for x, y, _ in X[hit]})
    R.ok('人走得到的地方没有能直接穿过去的实体模型', len(where) == 0, 取样点=len(X), 穿得过的位置=where[:12])
    return dict(checks=R, reach=dict(格子米=C, 可走面积=round(len(body) * C * C)))


# ---------------------------------------------------------------- 贴图
def part_tex(d, _):
    from PIL import Image
    R = Report()
    mats = json.loads((d / 'materials.json').read_text(encoding='utf-8'))
    size, tot, bad = {}, 0, []
    for p in sorted((d / 'tex').glob('*')):
        w, h = Image.open(p).size
        tot += p.stat().st_size; size[p.name] = '%d×%d %.0fKB' % (w, h, p.stat().st_size / 1e3)
        if w & (w - 1) or h & (h - 1) or max(w, h) > 2048 or p.suffix != '.png': bad.append(p.name)
    R.ok('贴图边长是 2 的幂、不超过 2048、合计不超过 12 MB', not bad and tot <= 12e6, 合计MB=round(tot / 1e6, 2), 张数=len(size), 不合规=bad)
    want = {q['tex'] for q in mats.values() if q['tex']}
    R.ok('materials.json 引用的贴图和 tex 目录一一对应', want == set(size), 差异=sorted(want ^ set(size)))
    kinds = {'opaque', 'ground', 'cutout', 'glass', 'window', 'sign', 'lamp', 'water'}
    R.ok('材质字段合规', all(q['kind'] in kinds and re.fullmatch('#[0-9A-F]{6}', q['color']) and re.fullmatch('#[0-9A-F]{6}', q['shade']) and 0 <= q['night'] <= 3 and (q['kind'] != 'glass' or 'alpha' in q) for q in mats.values()), 材质=len(mats))
    return dict(checks=R, textures=size)


# ---------------------------------------------------------------- 从零重跑 + 几何查错
def part_rerun(d, blend):
    R = Report()
    tmp = Path(tempfile.mkdtemp(prefix='station_'))
    try:
        t = time.time()
        r = subprocess.run([sys.executable, str(HERE / 'build.py'), '--out', str(tmp)], capture_output=True, text=True)
        if r.returncode:
            R.ok('build.py 从零重跑', False, 输出=r.stderr[-600:]); return dict(checks=R)
        sec = round(time.time() - t, 1)
        f = lambda q: {str(p.relative_to(q)): sha(p) for p in sorted(q.rglob('*')) if p.is_file() and p.suffix in ('.fbx', '.json', '.png') and p.name != 'report.json'}
        a, b = f(d), f(tmp)
        R.ok('build.py 从零重跑，FBX、贴图、layout、materials 逐字节一致', a == b, 文件数=len(b), 秒=sec, 不一致=sorted(k for k in set(a) | set(b) if a.get(k) != b.get(k)))
        code = 'import sys; sys.path.insert(0, %r); import verify; print("SHA", verify.blend_digest(sys.argv[1]))' % str(HERE)
        ps = [subprocess.Popen([sys.executable, '-c', code, str(p)], stdout=subprocess.PIPE, text=True) for p in (blend, tmp / 'station.blend')]
        g = [subprocess.Popen([sys.executable, str(HERE / 'check.py'), str(tmp / 'tris.npz'), w, '--json'], stdout=subprocess.PIPE, text=True) for w in ('back', 'coplanar', 'float', 'hole')]
        h = [p.communicate()[0].split('SHA')[-1].strip() for p in ps]
        R.ok('station.blend 内容一致，不超过 20 MB', h[0] == h[1] and len(h[0]) == 64 and blend.stat().st_size < 20e6, MB=round(blend.stat().st_size / 1e6, 2))
        G = {}
        for p in g:
            G.update(json.loads(p.communicate()[0].split('JSON')[-1]))
        R.ok('地面没有洞：俯看整块地都有东西接住，平视没有视线漏到地下', G['地面洞'] == 0 and G['漏出视线'] <= 6, 俯查点=G['俯查点'], 地面洞=G['地面洞'], 洞位置=G['洞位置'], 漏出视线=G['漏出视线'], 漏出位置=G['漏出位置'])
        R.ok('没有悬空件', G['悬空组'] == 0, 悬空组=G['悬空组'], 例=G['悬空例'])
        R.ok('没有共面重叠（叶片不算）', G['共面对'] <= 12, 共面对=G['共面对'], 分布=G['共面分布'])
        R.ok('人眼和相机高度看不到反面', G['反面占比'] < .0006, 视点=G['视点'], 射线=G['射线'], 命中反面=G['反面'], 占比=G['反面占比'], 分布=G['反面分布'])
    finally:
        shutil.rmtree(tmp)
    return dict(checks=R)


PARTS = dict(fbx=part_fbx, layout=part_layout, tex=part_tex, rerun=part_rerun)


def main():
    A = sys.argv[1:]
    d = Path(A[A.index('--dir') + 1]).resolve() if '--dir' in A else GAME
    blend = d / 'station.blend' if '--dir' in A else HERE / 'station.blend'
    if '--part' in A:                                # 子进程入口
        n = A[A.index('--part') + 1]
        r = PARTS[n](d, blend)
        Path(A[A.index('--to') + 1]).write_text(json.dumps(r, ensure_ascii=False), encoding='utf-8')
        return 0
    names = A[A.index('--only') + 1].split(',') if '--only' in A else list(PARTS)
    t = time.time()
    tmp = Path(tempfile.mkdtemp(prefix='verify_'))
    ps = [(n, subprocess.Popen([sys.executable, __file__, *(['--dir', str(d)] if '--dir' in A else []), '--part', n, '--to', str(tmp / n)], stdout=open(tmp / (n + '.log'), 'w'), stderr=subprocess.STDOUT)) for n in names]
    rep = dict(key=KEY, ok=True, 秒=0, checks=[])
    for n, p in ps:
        p.wait()
        log = (tmp / (n + '.log')).read_text(encoding='utf-8')
        print('== ' + n); print('\n'.join(q for q in log.splitlines() if q.startswith('  ✓') or q.startswith('  ✗')) if p.returncode == 0 else log[-2500:])
        if p.returncode:
            rep['checks'].append(dict(name=n + ' 脚本出错', ok=False)); continue
        r = json.loads((tmp / n).read_text(encoding='utf-8'))
        rep['checks'] += [dict(part=n, **c) for c in r.pop('checks')]; rep.update(r)
    shutil.rmtree(tmp)
    rep['ok'] = all(c['ok'] for c in rep['checks']); rep['秒'] = round(time.time() - t, 1)
    print('%d 项，%d 项没过，%.0f 秒' % (len(rep['checks']), sum(not c['ok'] for c in rep['checks']), time.time() - t))
    if '--only' not in A:
        rep.pop('秒')                                # 报告里不留会变的数
        for c in rep['checks']:
            c.pop('秒', None)
        (d if '--dir' in A else HERE).joinpath('report.json').write_text(json.dumps(rep, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    return 0 if rep['ok'] else 1


if __name__ == '__main__':
    sys.exit(main())
