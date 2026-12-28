"""验收：把导出的 FBX 重新导入，逐项核对，结果写进 report.json。

用法：python verify.py [--game 产物目录] [--again 第二次构建的目录] [--report report.json]
"""
import argparse
import collections
import hashlib
import json
import math
import multiprocessing as mp
import re
import sys
import time
from pathlib import Path

import bpy
import numpy as np
from PIL import Image

import inspect_mesh as im
import nav as nv
import plan as pl

BASE = Path(__file__).resolve().parent; KEY = 'riverside'
GAME = BASE.parents[2] / f'game/Assets/SystemPrompt/Resources/World/{KEY}'
LIMIT = dict(main=300000, col=8000, far=6000, slots=12, tex_side=2048, tex_mb=12, blend_mb=20)
SIZE = dict(bench_wood=(1.6, .6), bench_stone=(1.8, .5), bins=(1.2, .5), planter=(1.2, .45), parasol_set=(2.2, 2.2), cafe_set=(1.6, 1.6), bike_rack=(2.5, .8), vending_a=(1.15, .75), vending_b=(1.15, .75), phone_booth=(.95, .95), notice_board=(1.8, .2), hedge=(2, .7), bush_round=(1, 1), flowers_a=(1, 1), flowers_b=(1, 1), crates=(.9, .6), boxes=(1, .8), lamp_retro=(.3, .3), bike_a=(.55, 1.7), bike_b=(.55, 1.7), a_board=(.6, .6), pots=(.9, .5), cone=(.35, .35), bollard=(.2, .2))
IDS = set('vending_a vending_b bench_wood bench_stone bins mailbox phone_booth bike_a bike_b bike_rack bus_stop lamp_street lamp_retro utility_pole road_mirror guard_rail bollard planter pots a_board flag cone ac_unit notice_board fountain_drink crates boxes lantern_red string_lights cafe_set parasol_set gacha claw_machine wifi_beacon sakura_a sakura_b sakura_c sakura_young tree_green_a tree_green_b pine ginkgo bamboo bush_round hedge flowers_a flowers_b grass willow car_kei car_sedan car_taxi car_van truck_small bus_city scooter train_car train_head'.split())
SPOT = set('talk shop sit look item photo stall board cat wifi phone'.split()); POSE = set('stand sit lean phone queue work chat'.split()); WHO = set('student adult elder child staff any'.split())
LAMP = set('street lantern neon indoor'.split()); SOUND = set('street park river station school shrine indoor'.split())
OPEN = dict(西=(-73, 0, .12), 北=(0, 73, .12), 南=(0, -73, .12), 东=(73, 0, pl.PLAT))
xyz = lambda p: (p[0], p[2], p[1])              # Unity → (东, 北, 高)
nav = None; D = {}


def raw(path):
    """直接读 FBX 里的节点变换和坐标轴，确认变换已经应用。"""
    from io_scene_fbx import parse_fbx
    root, ver = parse_fbx.parse(str(path)); out = {}; axis = {}

    def props(e): return {q.props[0].decode(): q.props[4:] for p in e.elems if p.id == b'Properties70' for q in p.elems}
    for e in root.elems:
        if e.id == b'GlobalSettings': g = props(e); axis = {k: g[k][0] for k in ('UpAxis', 'UpAxisSign', 'FrontAxis', 'FrontAxisSign', 'CoordAxis', 'UnitScaleFactor') if k in g}
        if e.id == b'Objects':
            for m in e.elems:
                if m.id == b'Model': p = props(m); out[m.props[1].split(b'\x00')[0].decode()] = (m.props[2].decode(), [round(float(v), 4) for v in p.get('Lcl Translation', (0, 0, 0))], [round(float(v), 4) for v in p.get('Lcl Rotation', (0, 0, 0))], [round(float(v), 4) for v in p.get('Lcl Scaling', (1, 1, 1))])
    return axis, out


def load(path):
    """导入一个 FBX，坐标换回 (东, 北, 高)。"""
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.fbx(filepath=str(path)); bpy.context.view_layer.update(); objs = []; mats = []; acc = collections.defaultdict(list)
    for o in sorted(bpy.data.objects, key=lambda o: o.name):
        if o.type != 'MESH': objs.append(dict(name=o.name, type=o.type, parent=o.parent.name if o.parent else None)); continue
        me = o.data; me.calc_loop_triangles(); n = len(me.loop_triangles); li = np.zeros(3 * n, np.int32); me.loop_triangles.foreach_get('loops', li); vi = np.zeros(3 * n, np.int32); me.loop_triangles.foreach_get('vertices', vi); mi = np.zeros(n, np.int32); me.loop_triangles.foreach_get('material_index', mi)
        v = np.zeros(3 * len(me.vertices)); me.vertices.foreach_get('co', v); M = np.array(o.matrix_world); v = v.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]; v[:, :2] *= -1; P = v[vi].reshape(-1, 3, 3)
        nr = np.zeros(3 * len(me.loops)); me.corner_normals.foreach_get('vector', nr); nr = nr.reshape(-1, 3) @ np.linalg.inv(M[:3, :3]); nr /= np.maximum(np.linalg.norm(nr, axis=1, keepdims=True), 1e-9); nr[:, :2] *= -1; N = nr[li].reshape(-1, 3, 3)
        uv = me.uv_layers[0].uv if me.uv_layers else None; U = np.zeros(2 * len(me.loops)); uv and uv.foreach_get('vector', U); ca = me.color_attributes.get('Col'); C = np.zeros(4 * len(me.loops)); ca and ca.data.foreach_get('color_srgb', C); names = [m.name for m in me.materials]
        for k in names: k in mats or mats.append(k)
        objs.append(dict(name=o.name, type='MESH', parent=o.parent.name if o.parent else None, tris=n, polys=len(me.polygons), slots=names, uv=len(me.uv_layers), col=(ca.data_type, ca.domain) if ca else None, loc=[round(float(q), 3) for q in (-M[0, 3], M[2, 3], -M[1, 3])], lo=np.round(P.reshape(-1, 3).min(0), 3).tolist(), hi=np.round(P.reshape(-1, 3).max(0), 3).tolist()))
        acc['P'].append(P); acc['N'].append(N); acc['UV'].append(U.reshape(-1, 2)[li].reshape(-1, 3, 2)); acc['C'].append(C.reshape(-1, 4)[li].reshape(-1, 3, 4)); acc['M'].append(np.array([mats.index(k) for k in names] or [0])[mi]); acc['O'].append(np.full(n, len(objs) - 1))
    return dict(objs=objs, mats=mats, **{k: np.concatenate(v) for k, v in acc.items()})


# ---------------------------------------------------------------- 各项检查，返回 [(项目, 是否通过, 说明)]
def check_fbx(name, limit, mats):
    p = D['game'] / f'{name}.fbx'; axis, nodes = raw(p); d = load(p); o = [q for q in d['objs'] if q['type'] == 'MESH']; n = sum(q['tris'] for q in o); r = []; sub = f'{name}.fbx '
    r.append((sub + '面数', n <= limit, f'{n} / {limit}')); root = [k for k, v in nodes.items() if v[0] == 'Null']; r.append((sub + '一个根节点、变换已应用', len(root) == 1 and all(v[2] == [0, 0, 0] and len(set(v[3])) == 1 for v in nodes.values()) and all(v[1] == [0, 0, 0] for k, v in nodes.items() if not k.startswith('A_')), f'根 {root}，{len(o)} 个网格，轴 {axis}'))
    r.append((sub + '已三角化', all(q['tris'] == q['polys'] for q in o), '')); miss = [m for m in d['mats'] if m not in mats]; name.endswith('_col') or r.append((sub + '材质都在 materials.json', not miss and all(q['slots'] for q in o), f'{len(d["mats"])} 种' + (f'，缺 {miss}' if miss else '')))
    if not name.endswith('_col'):
        bad = [q['name'] for q in o if q['uv'] < 1 or not q['col']]; C = d['C']; r.append((sub + 'UV 和顶点色 Col 齐全', not bad and np.isfinite(d['UV']).all() and abs(C[..., 3] - 1).max() < .01, f'R {C[..., 0].min():.2f}–{C[..., 0].max():.2f}（平均 {C[..., 0].mean():.2f}），G 最大 {C[..., 1].max():.2f}，B {C[..., 2].min():.2f}–{C[..., 2].max():.2f}' + (f'，缺 {bad}' if bad else '')))
        g = np.cross(d['P'][:, 1] - d['P'][:, 0], d['P'][:, 2] - d['P'][:, 0]); g /= np.maximum(np.linalg.norm(g, axis=1, keepdims=True), 1e-12); c = (g * d['N'].mean(1)).sum(1); lf = np.array([m.endswith('_leaf') for m in d['mats']])[d['M']] | (C[..., 1].max(1) > 0); r.append((sub + '法线朝向和面一致', (c[~lf] > -.05).mean() > .9999, f'{(c[~lf] <= -.05).sum()} 面相反（叶片和花瓣的法线故意朝上，不算）'))
    return d, r


def check_main(mats):
    d, r = check_fbx(KEY, LIMIT['main'], mats); o = [q for q in d['objs'] if q['type'] == 'MESH']; V = [q for q in o if q['name'].startswith('V_')]; A_ = [q for q in o if q['name'].startswith('A_')]; L = D['layout']
    r.append(('对象名', all(re.fullmatch(r'V_\d+_\d+|A_\w+', q['name']) for q in o), f'{len(V)} 块、{len(A_)} 个活动件')); r.append(('每块材质槽', max(len(q['slots']) for q in o) <= LIMIT['slots'], '最多 ' + str(max(len(q['slots']) for q in o)))); r.append(('活动件和 movers 对得上', sorted(q['name'] for q in A_) == sorted(m['object'] for m in L['movers']), ''))
    P = d['P'].reshape(-1, 3); lo, hi = P.min(0), P.max(0); r.append(('范围', lo[0] >= -73.02 and lo[1] >= -73.02 and hi[1] <= 73.02 and lo[2] > -6 and 17.5 < hi[2] < 19, f'东西 {lo[0]:.2f}…{hi[0]:.2f}（桥伸到对岸），南北 {lo[1]:.2f}…{hi[1]:.2f}，高 {lo[2]:.2f}…{hi[2]:.2f}'))
    T = P[(np.hypot(P[:, 0] - pl.LIGHT[0], P[:, 1] - pl.LIGHT[1]) < 1.)][:, 2].max(); r.append(('灯塔位置和高度', abs(T - pl.CREST - 14) < .5, f'({pl.LIGHT[0]}, {pl.LIGHT[1]}) 处最高 {T:.2f}，比堤顶高 {T - pl.CREST:.2f} 米')); lamp = next(q for q in A_ if q['name'] == 'A_lighthouse_lamp'); r.append(('灯头转轴在塔心', abs(lamp['loc'][0] - pl.LIGHT[0]) < .01 and abs(lamp['loc'][2] - pl.LIGHT[1]) < .01, str(lamp['loc'])))
    lf = np.array([m.endswith('_leaf') for m in d['mats']])[d['M']]; g = d['C'][..., 1]; sw = sorted({d['mats'][k] for k in np.unique(d['M'][g.max(1) > 0])}); r.append(('随风摆动只在植物和布料上', set(sw) <= {'M_rv_leaf', 'M_rv_paint'} and g[lf].max() > .3, f'叶片上最大 {g[lf].max():.2f}；叶片以外带摆动的 {(g[~lf].max(1) > 0).sum()} 面（荷花、风向袋、风车、伞边）'))
    return d, r


def check_seats(pts, props):
    """坐点底下要真有座面：模型里的（往下打一小片射线），或者公共长椅的（椅面高 0.45）。"""
    P = D['main']['P']; lo, hi = P.min(1), P.max(1); bad = []; own = 0
    for s in pts:
        x, y, z = xyz(s['pos']); k = (lo[:, 0] < x + .3) & (hi[:, 0] > x - .3) & (lo[:, 1] < y + .3) & (hi[:, 1] > y - .3) & (lo[:, 2] < z + .3) & (hi[:, 2] > z - .3); hit = 0
        if k.any():
            b = nv.bvh(P[k])
            for u in np.linspace(-.12, .12, 5):
                for v in np.linspace(-.12, .12, 5): h = b.ray_cast((x + u, y + v, z + .25), (0, 0, -1), .5); hit += h[0] is not None and h[1].z > .6 and abs(h[0].z - z) < .05
        on = False
        for p in props:
            if not p['id'].startswith('bench'): continue
            a, c, e = xyz(p['pos']); w, h = SIZE[p['id']]; t = math.radians(p['yaw']); dx, dy = x - a, y - c; on |= abs(dy * math.sin(t) - dx * math.cos(t)) < w / 2 - .1 and abs(dx * math.sin(t) + dy * math.cos(t)) < h / 2 and abs(z - e - .45) < .05
        own += hit >= 13
        if hit < 13 and not on: bad.append((s.get('id') or s['who'], round(x, 2), round(y, 2), round(z, 2), f'{hit}/25'))
    return '坐点底下都有座面', not bad, bad or f'{len(pts)} 个坐点：{own} 个坐在模型自己的座面上，其余在公共长椅上'


def check_layout():
    L = D['layout']; r = []; bad = []; sp, st = L['spots'], L['stands']; pr = L['props']
    r.append(('layout 字段', all(k in L for k in 'key version spawns doors spots stands walk props lamps sounds movers areas'.split()) and L['key'] == KEY and L['version'] == 1, {k: len(v) for k, v in L.items() if isinstance(v, list)}))
    r.append(('站位 ≥25、互动点 ≥12、wifi 一个', len(st) >= 25 and len(sp) >= 12 and sum(s['kind'] == 'wifi' for s in sp) == 1, f'{len(st)} / {len(sp)}')); r.append(('取值都在规格表里', all(s['kind'] in SPOT for s in sp) and all(s['pose'] in POSE and s['who'] in WHO for s in st) and all(p['id'] in IDS for p in pr) and all(q['kind'] in LAMP for q in L['lamps']) and all(q['kind'] in SOUND for q in L['sounds']) and len({s['id'] for s in sp}) == len(sp), ''))
    for s in L['spawns'] + sp + st:
        x, y, z = xyz(s['pos']); sit = s.get('kind') == 'sit' or s.get('pose') == 'sit'; nm = s.get('id') or f"{s['pose']}/{s['who']}({x}, {y})"; fl = nav.floor(x, y, z + .3)
        up = sit or s.get('kind') == 'item'          # 坐着的、搁在东西上面的，走到一米内就够得着
        if 'id' in s and not nav.near(x, y, z, 1. if up else .25, 1.1 if up else .3): bad.append(('走不到', nm))
        if not sit and nav.gap(x, y, z, (.7, 1.2)) < .22: bad.append(('在碰撞体里或贴墙', nm))
        if fl is None or not -.03 <= z - fl <= (.75 if sit else .06): bad.append(('不贴地', nm, z, fl))
    r.append(('出生点、互动点、站位都贴地、不在碰撞体里、走得到', not bad, bad or f'{len(L["spawns"]) + len(sp) + len(st)} 个点')); r.append(check_seats([s for s in sp if s['kind'] == 'sit'] + [s for s in st if s['pose'] == 'sit'], pr)); bad = []
    d = sorted((math.dist(xyz(a['pos'])[:2], xyz(b['pos'])[:2]), a['id'], b['id']) for i, a in enumerate(sp) for b in sp[:i]); r.append(('互动点两两隔开 ≥1.2 米', d[0][0] >= 1.2, f'最近的一对 {d[0][1]}、{d[0][2]} 隔 {d[0][0]:.2f} 米'))
    N = np.array([xyz(p) for p in L['walk']['nodes']]); E = L['walk']['edges']; nb = collections.defaultdict(set); [(nb[i].add(j), nb[j].add(i)) for i, j, _ in E]; seen, Q = {0}, [0]
    while Q: k = Q.pop(); new = nb[k] - seen; seen |= new; Q += list(new)
    r.append(('路网连通', len(seen) == len(N), f'{len(N)} 个节点、{len(E)} 条边')); r.append(('路网接到每个口子的边界中点', all(np.abs(N - np.array(v)).sum(1).min() < .06 for v in OPEN.values()), str({k: np.round(N[np.abs(N - np.array(v)).sum(1).argmin()], 2).tolist() for k, v in OPEN.items()})))
    for i, j, w in E:
        a, b = N[i], N[j]
        for t in np.linspace(0, 1, int(np.linalg.norm(b - a) / .25) + 2):
            p = a + (b - a) * t
            if max(abs(p[0]) - 72.6 if p[0] < 0 else 0, abs(p[1]) - 72.6) > 0: continue
            if not nav.near(p[0], p[1], p[2], .05, 1.3): bad.append((i, j, np.round(p, 2).tolist())); break
    r.append(('每条路都走得通', not bad, bad or '每 25 厘米量一次')); bad = []; box = []
    for k, p in enumerate(pr):
        x, y, z = xyz(p['pos']); w, h = SIZE.get(p['id'], (.5, .5)); t = math.radians(p['yaw']); fx, fy = math.sin(t), math.cos(t); box.append((x, y, min(w, h) / 2)); hit = 0; fl = nav.floor(x, y, z + .3)
        if fl is None or abs(fl - z) > .06: bad.append(('不贴地', p['id'], round(x, 1), round(y, 1), z, fl))
        for u, v in ((-1, -1), (0, -1), (1, -1), (1, 0), (1, 1), (0, 1), (-1, 1), (-1, 0)):
            dx, dy = -fy * u * w / 2 + fx * v * h / 2, fx * u * w / 2 + fy * v * h / 2; q = math.hypot(dx, dy)
            for hh in (.45, 1.): hit += nav.b.ray_cast((x, y, z + hh), (dx / q, dy / q, 0), q - .03)[0] is not None
        if hit: bad.append(('卡进墙里', p['id'], round(x, 1), round(y, 1)))
        if p['id'] in ('flowers_a', 'flowers_b'): continue
        a, b = N[[e[0] for e in E]], N[[e[1] for e in E]]; q = np.array([x, y]); ab = (b - a)[:, :2]; s = np.clip(((q - a[:, :2]) * ab).sum(1) / np.maximum((ab ** 2).sum(1), 1e-6), 0, 1); dd = np.linalg.norm(a[:, :2] + ab * s[:, None] - q, axis=1); m = (dd < min(w, h) / 2 + .55) & (np.abs(a[:, 2] - z) < 2.5)
        if m.any(): bad.append(('挡路', p['id'], round(x, 1), round(y, 1), E[int(np.where(m)[0][0])]))
    B = np.array(box)
    for i in range(len(B)):
        for j in np.where(np.hypot(*(B[:i, :2] - B[i, :2]).T) < B[:i, 2] + B[i, 2])[0]:
            if not (pr[i]['id'].startswith('bike') and pr[j]['id'].startswith('bike')): bad.append(('重叠', pr[i]['id'], pr[j]['id'], round(B[i, 0], 1), round(B[i, 1], 1)))
    r.append(('公共道具贴地、不卡墙、不挡路、不重叠', not bad, bad or f'{len(pr)} 件')); x, y, z = xyz(next(s for s in sp if s['kind'] == 'wifi')['pos']); q = [round(math.hypot(b[0] - x, b[1] - y) - b[2], 2) for b in B]; free = min([nav.b.ray_cast((x, y, z + h), (math.cos(a), math.sin(a), 0), 20.)[3] or 20. for a in np.linspace(0, 6.2, 48) for h in (.3, 1., 1.8, 2.8)]); hz = [nav.floor(x + math.cos(a) * k, y + math.sin(a) * k, z + 1) - z for a in np.linspace(0, 6.28, 17) for k in (.5, 1.)]
    r.append(('wifi 信标位直径 2 米内空着', free > 1. and min(q) > 1. and max(map(abs, hz)) < .05, f'四周 {free:.2f} 米内没有墙，离最近的道具 {min(q)} 米，地面起伏 {max(map(abs, hz)):.3f} 米')); return r


def check_walk():
    r = []; wide = {}
    for k, (x, y, z) in OPEN.items():
        ok = nav.near(np.clip(x, -72.5, 73), np.clip(y, -72.5, 72.5), z, .3, .3); u = 0
        for s in (1, -1):
            for t in np.arange(0, 12, .25):
                p = (np.clip(x, -72.5, 73) + (s * t if y else 0), np.clip(y, -72.5, 72.5) + (0 if y else s * t))
                if not nav.near(*p, z, .05, .3): break
                u += .25
        wide[k] = (bool(ok), round(u + .55, 1))
    r.append(('四个口子走得到、净宽 ≥6 米', all(a and b >= 6 for a, b in wide.values()), str({k: v[1] for k, v in wide.items()}))); f = nav.falls(); r.append(('封得住：走到边上不会掉出去，也不会落进出不来的缝', not f, f[:40] or f'走得到的面积约 {int(nav.reach.any(0).sum() * nv.S ** 2)} 平方米')); a = nav.slope(); r.append(('坡度 ≤35°', a <= 35, f'最陡 {a:.1f}°')); return r


def check_files(mats):
    r = []; tex = sorted((D['game'] / 'tex').glob('*')); info = {}; ok = True
    for p in tex: w, h = Image.open(p).size; info[p.name] = [w, h, p.stat().st_size]; ok &= p.suffix == '.png' and all(v & (v - 1) == 0 and v <= LIMIT['tex_side'] for v in (w, h))
    mb = sum(v[2] for v in info.values()) / 1e6; r.append(('贴图尺寸', ok, str({k: v[:2] for k, v in info.items()}))); r.append(('贴图合计 ≤12 MB', mb <= LIMIT['tex_mb'], f'{mb:.2f} MB')); used = {m['tex'] for m in mats.values() if m.get('tex')}; r.append(('贴图都有人用、材质引用的都在', used == set(info), str(sorted(used ^ set(info)) or '')))
    K = 'opaque ground cutout glass window sign lamp water'.split(); hexa = lambda v: bool(re.fullmatch(r'#[0-9A-Fa-f]{6}', v)); r.append(('materials.json 取值', all(m['kind'] in K and hexa(m['color']) and hexa(m['shade']) and 0 <= m['night'] <= 3 and (m['kind'] != 'glass' or 'alpha' in m) for m in mats.values()), f'{len(mats)} 种材质')); b = BASE / f'{KEY}.blend'
    if b.exists(): r.append(('blend ≤20 MB', b.stat().st_size <= LIMIT['blend_mb'] * 1e6, f'{b.stat().st_size / 1e6:.1f} MB'))
    return r


def check_again(other):
    h = lambda d: {str(p.relative_to(d)): hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(Path(d).rglob('*')) if p.is_file() and p.suffix != '.meta'}; a, b = h(D['game']), h(other); diff = sorted(k for k in a.keys() | b.keys() if a.get(k) != b.get(k)); return [('build.py 从零重跑，产物逐字节一致', not diff, diff or f'{len(a)} 个文件')]


def check_mesh(what):
    d = D['main']; P, M, mats = d['P'], d['M'], d['mats']; names = [q['name'] for q in d['objs']]
    if what == 'back':
        E = [im.eyepoints(nav, P, 3000, seed=k) for k in (3, 14)]; q = [v for e in E for v in im.backfaces(P, M, mats, e)]; big = [v for v in q if v[3] > .02 and not v[2].endswith('_print')]; return [('从走得到的地方看不见反面', not big, f'两组随机眼点共 {sum(map(len, E))} 个；露出反面合计 {sum(v[3] for v in q):.2f} 平方米（{len(q)} 处，大于 2 平方分米的 {len(big)} 处）' + (f'：{[v[:6] for v in big[:12]]}' if big else ''))]
    if what == 'float':
        n, q = im.floating(P, M, mats); s = [v for v in q if not names[d['O'][v[4]]].startswith('A_')]; hard = [v for v in s if not v[2].endswith('_leaf')]; return [('没有悬空件', not hard, f'{n} 个零件' + (f'；{[v[:4] for v in hard[:12]]}' if hard else f'，只有 {len(s)} 片藤叶草叶离着几厘米'))]
    n, q = im.fighting(P, M, mats); big = [v for v in q if v[4] > .13]; return [('没有会闪的共面重叠', not big, f'取样 {n} 点；重叠合计 {sum(v[4] for v in q):.2f} 平方米，大于 0.13 平方米的 {len(big)} 处' + (f'：{[v[:5] for v in big[:12]]}' if big else ''))]


def _run(q, i, fn, a):
    t = time.time()
    try: r = fn(*a)
    except Exception as e:
        import traceback; traceback.print_exc(); r = [(fn.__name__, False, repr(e))]
    print(f'  {fn.__name__}{a if a and isinstance(a[0], str) else ""} {time.time() - t:.1f}s', flush=True); q.put((i, [(k, bool(ok), v) for k, ok, v in r]))


def main(game=GAME, again=None, report=None):
    global nav
    t0 = time.time(); D['game'] = Path(game); mats = json.load(open(D['game'] / 'materials.json')); D['layout'] = json.load(open(D['game'] / 'layout.json')); res = []
    D['main'], r = check_main(mats); res += r; col, r = check_fbx(KEY + '_col', LIMIT['col'], mats); res += r; res.append(('碰撞体只有 C_static', [o['name'] for o in col['objs'] if o['type'] == 'MESH'] == ['C_static'], '没有会挡路的活动件')); fr, r = check_fbx(KEY + '_far', LIMIT['far'], mats); res += r; print(f'  导入三个 FBX {time.time() - t0:.1f}s', flush=True)
    nav = nv.Nav(col['P']); s = xyz(D['layout']['spawns'][0]['pos']); nav.seed(*s); jobs = [(check_layout, ()), (check_walk, ()), (check_files, (mats,)), (check_mesh, ('back',)), (check_mesh, ('float',)), (check_mesh, ('fight',))] + ([(check_again, (again,))] if again else [])
    cx = mp.get_context('fork'); q = cx.Queue(); ps = [cx.Process(target=_run, args=(q, i, f, a)) for i, (f, a) in enumerate(jobs)]; [p.start() for p in ps]; got = dict(q.get() for _ in ps); [p.join() for p in ps]
    for i in range(len(jobs)): res += got[i]
    ok = all(k[1] for k in res); o = [q for q in D['main']['objs'] if q['type'] == 'MESH']; rep = dict(key=KEY, passed=ok, checks=[dict(item=k, ok=bool(v), detail=w) for k, v, w in res], chunks={q['name']: dict(tris=q['tris'], slots=len(q['slots'])) for q in o})
    if report: json.dump(rep, open(report, 'w'), ensure_ascii=False, indent=1, default=lambda v: v.item() if hasattr(v, 'item') else str(v))
    for k, v, w in res: print('  ' + ('通过' if v else '没过'), k, str(w)[:700])
    print(f'验收{"通过" if ok else "没过"}，{len(res)} 项，{time.time() - t0:.0f}s'); return ok


if __name__ == '__main__':
    a = argparse.ArgumentParser(); a.add_argument('--game', default=GAME); a.add_argument('--again'); a.add_argument('--report'); k = a.parse_args(); sys.exit(0 if main(k.game, k.again, k.report) else 1)
