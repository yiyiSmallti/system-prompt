# -*- coding: utf-8 -*-
"""验收：重新导入 FBX、核对 layout、可达性、贴图、重建一致性，结果写进 report.json。

    python check.py             除重建以外的全部检查
    python check.py --rebuild   另外从零重跑一遍 build.py，逐文件比对散列
"""
import argparse
import hashlib
import json
import math
import subprocess
import sys
import tempfile
import time
from collections import deque
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True

import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
from PIL import Image

KEY = 'shopping'
GROUND = .12
LIMIT = {'': 300000, '_col': 8000, '_far': 6000}
BACK = Matrix.Rotation(math.pi, 4, 'Z')
R = {'key': KEY, 'pass': False, 'checks': {}}


def put(name, ok, **info):
    R['checks'][name] = dict(ok=bool(ok), **info)
    print('通过' if ok else '不过', name, json.dumps(info, ensure_ascii=False)[:300], flush=True)


def snap(coll=None):
    """场景里每个网格的摘要：三角数、包围盒、原点、材质、颜色均值。"""
    out = {}
    for o in bpy.data.objects:
        if o.type != 'MESH' or o.name.startswith('PREVIEW'):
            continue
        me = o.data
        P = np.empty(len(me.vertices) * 3, np.float64)
        me.vertices.foreach_get('co', P)
        P = P.reshape(-1, 3)
        M = np.array(o.matrix_world if o.parent else o.matrix_basis)      # 隐藏的集合不更新世界矩阵
        W = P @ M[:3, :3].T + M[:3, 3]
        n = np.empty(len(me.polygons), int)
        me.polygons.foreach_get('loop_total', n)
        c = me.color_attributes.get('Col')
        C = None
        if c is not None:
            C = np.empty(len(c.data) * 4, np.float32)
            c.data.foreach_get('color_srgb', C)
            C = C.reshape(-1, 4)
        uv = None
        if me.uv_layers:
            uv = np.empty(len(me.loops) * 2, np.float32)
            me.uv_layers[0].uv.foreach_get('vector', uv)
        out[o.name] = dict(tris=int((n - 2).sum()), tri_only=bool((n == 3).all()), lo=W.min(0), hi=W.max(0), org=M[:3, 3].copy(), rot=M[:3, :3].copy(), mats=[m.name if m else None for m in me.materials],
                           col=None if C is None else (C.mean(0), C.min(0), C.max(0)), domain=None if c is None else (c.domain, c.data_type), uv=None if uv is None else (len(me.uv_layers), bool(np.isfinite(uv).all()), float(np.abs(uv).max())), parent=o.parent.name if o.parent else None)
    return out


def world_polys(names=None):
    V, F = [], []
    for o in bpy.data.objects:
        if o.type != 'MESH' or (names and not names(o.name)):
            continue
        M = BACK @ o.matrix_world
        b = len(V)
        V += [tuple(M @ v.co) for v in o.data.vertices]
        F += [tuple(b + i for i in p.vertices) for p in o.data.polygons]
    return V, F


def fbx_checks(art, res, mats):
    bpy.ops.wm.open_mainfile(filepath=str(art / f'{KEY}.blend'), load_ui=False)
    want = snap()
    groups = {'': [n for n in want if n.startswith(('V_', 'A_')) and n != 'V_far'], '_col': [n for n in want if n.startswith('C_')], '_far': ['V_far']}
    keep = {}
    for suf, lim in LIMIT.items():
        p = res / f'{KEY}{suf}.fbx'
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.fbx(filepath=str(p), use_custom_normals=True)
        roots = [o for o in bpy.data.objects if o.parent is None]
        got = snap()
        tri = sum(g['tris'] for g in got.values())
        put(f'fbx{suf}_面数', tri <= lim, 三角面=tri, 上限=lim, 对象=len(got), 兆=round(p.stat().st_size / 1e6, 2))
        put(f'fbx{suf}_结构', len(roots) == 1 and roots[0].type == 'EMPTY' and roots[0].location.length < 1e-6 and all(g['parent'] == roots[0].name for g in got.values()) and set(got) == set(groups[suf]) and all(g['tri_only'] for g in got.values()),
            根=roots[0].name if roots else None, 缺=sorted(set(groups[suf]) - set(got))[:5], 多=sorted(set(got) - set(groups[suf]))[:5])
        worst = 0.
        for n in groups[suf]:
            if n not in got:
                continue
            a, b = want[n], got[n]
            lo, hi = np.array([-a['hi'][0], -a['hi'][1], a['lo'][2]]), np.array([-a['lo'][0], -a['lo'][1], a['hi'][2]])
            worst = max(worst, np.abs(lo - b['lo']).max(), np.abs(hi - b['hi']).max(), np.abs(b['org'] - np.array([-a['org'][0], -a['org'][1], a['org'][2]])).max())
        rot = max(np.abs(g['rot'] @ g['rot'].T / max(1e-9, (g['rot'] @ g['rot'].T)[0, 0]) - np.eye(3)).max() for g in got.values())
        put(f'fbx{suf}_坐标', worst < 2e-3 and rot < 1e-4, 最大偏差米=round(float(worst), 5))
        bad = sorted({m for g in got.values() for m in g['mats'] if m not in mats})
        put(f'fbx{suf}_材质', not bad and max(len(g['mats']) for g in got.values()) <= 12, 不在表里=bad, 单块最多槽=max(len(g['mats']) for g in got.values()))
        uv = all(g['uv'] and g['uv'][1] for g in got.values())
        col = all(g['col'] is not None for g in got.values())
        dev = max((float(np.abs(got[n]['col'][0] - want[n]['col'][0]).max()) for n in groups[suf] if n in got and got[n]['col'] is not None), default=9)
        lo = min(float(g['col'][1][0]) for g in got.values()) if col else 0
        put(f'fbx{suf}_UV与顶点色', uv and col and dev < .004 and lo > .5 and all(g['col'][1][3] > .999 for g in got.values()), 颜色往返偏差=round(dev, 5), 遮蔽最低=round(lo, 3))
        if suf == '':
            allp = np.array([[g['lo'], g['hi']] for g in got.values()])
            lo, hi = allp[:, 0].min(0), allp[:, 1].max(0)
            put('街区范围', lo[0] >= -73.06 and lo[1] >= -73.06 and hi[0] <= 73.06 and hi[1] <= 73.06, 最小=[round(float(v), 2) for v in lo], 最大=[round(float(v), 2) for v in hi])
            keep['movers'] = {n for n in got if n.startswith('A_')}
            keep['pivot'] = {n: -got[n]['org'][:2] for n in got if n.startswith('A_')}
            keep['look'] = world_polys(lambda n: n.startswith('V_'))
        if suf == '_col':
            keep['static'] = world_polys(lambda n: n == 'C_static')
            keep['moving'] = {n for n in got if n != 'C_static'}
    return keep


def closed_check(V, F):
    """静态碰撞体四周封得住：贴着边界、楼与楼之间没有人能钻的缝，由可达性检查覆盖；这里只查退化面。"""
    a = np.array(V)
    f = np.array(F)
    s = np.linalg.norm(np.cross(a[f[:, 1]] - a[f[:, 0]], a[f[:, 2]] - a[f[:, 0]]), axis=1)
    return int((s < 1e-6).sum())


class Walk:
    """0.4 米半径的人能站在哪里：高度取脚下的碰撞面，身子三处取样离最近的碰撞面要够 0.4 米。"""
    S = .2

    def __init__(self, tree):
        self.tree, self.memo = tree, {}

    def floor(self, x, y, top=1.7):
        h = self.tree.ray_cast(Vector((x, y, GROUND + top)), Vector((0, 0, -1)), 3)
        return None if h[0] is None else h[0].z

    def free(self, x, y, z, r=.4):
        for q in (.46, .95, 1.5):
            n = self.tree.find_nearest(Vector((x, y, z + q)), r)
            if n[0] is not None:
                return False
        return True

    def cell(self, c):
        if c not in self.memo:
            x, y = c[0] * self.S, c[1] * self.S
            z = self.floor(x, y) if abs(x) <= 73 and abs(y) <= 73 else None
            self.memo[c] = z if z is not None and z < GROUND + .75 and self.free(x, y, z) else None
        return self.memo[c]

    def flood(self, x, y):
        s = (round(x / self.S), round(y / self.S))
        if self.cell(s) is None:
            return set()
        seen, q = {s}, deque([s])
        while q:
            c = q.popleft()
            z = self.memo[c]
            for d in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                n = (c[0] + d[0], c[1] + d[1])
                if n in seen:
                    continue
                w = self.cell(n)
                if w is not None and abs(w - z) <= .16:
                    seen.add(n)
                    q.append(n)
        return seen

    def near(self, seen, x, y, r):
        m = math.ceil(r / self.S)
        cx, cy = round(x / self.S), round(y / self.S)
        best = 9e9
        for i in range(-m, m + 1):
            for j in range(-m, m + 1):
                if (cx + i, cy + j) in seen:
                    best = min(best, math.hypot((cx + i) * self.S - x, (cy + j) * self.S - y))
        return best


def layout_checks(L, keep, mats):
    fields = ['key', 'version', 'spawns', 'doors', 'spots', 'stands', 'walk', 'props', 'lamps', 'sounds', 'movers', 'areas']
    put('layout_字段', [f for f in fields if f not in L] == [] and L['key'] == KEY, 数量={f: len(L[f]) for f in fields[2:] if f != 'walk'})
    wifi = [s for s in L['spots'] if s['kind'] == 'wifi']
    ids = [s['id'] for s in L['spots']] + [d['id'] for d in L['doors']] + [s['id'] for s in L['spawns']]
    need = {'conbini': '缓存便利店', 'bookshop': '断章书店', 'phone_shop': '满格通讯', 'homeware': '锅碗瓢盆生活馆', 'accessory': '星屑饰品', 'boutique': '换季 WARDROBE', 'arcade': '像素乐园 PIXEL LAND'}
    have = {d['id']: d['name'] for d in L['doors']}
    put('layout_数量', len(L['stands']) >= 25 and len(L['spots']) >= 12 and len(wifi) == 1 and len(ids) == len(set(ids)) and set(have) == set(need), 站位=len(L['stands']), 兴趣点=len(L['spots']), 门=have)
    ok = {'talk', 'shop', 'sit', 'look', 'item', 'photo', 'stall', 'board', 'cat', 'wifi', 'phone'}
    pose = {'stand', 'sit', 'lean', 'phone', 'queue', 'work', 'chat'}
    who = {'student', 'adult', 'elder', 'child', 'staff', 'any'}
    prop = set('vending_a vending_b bench_wood bench_stone bins mailbox phone_booth bike_a bike_b bike_rack bus_stop lamp_street lamp_retro utility_pole road_mirror guard_rail bollard planter pots a_board flag cone ac_unit notice_board fountain_drink crates boxes lantern_red string_lights cafe_set parasol_set gacha claw_machine wifi_beacon sakura_a sakura_b sakura_c sakura_young tree_green_a tree_green_b pine ginkgo bamboo bush_round hedge flowers_a flowers_b grass car_kei car_sedan car_taxi car_van truck_small bus_city scooter'.split())
    put('layout_枚举', {s['kind'] for s in L['spots']} <= ok and {s['pose'] for s in L['stands']} <= pose and {s['who'] for s in L['stands']} <= who and {p['id'] for p in L['props']} <= prop and {q['kind'] for q in L['lamps']} <= {'street', 'lantern', 'neon', 'indoor'} and {q['kind'] for q in L['movers']} <= {'slide', 'turn'} and {q['on'] for q in L['movers']} <= {'near', 'switch', 'loop'},
        未知道具=sorted({p['id'] for p in L['props']} - prop))
    put('活动件', {m['object'] for m in L['movers']} <= keep['movers'] and keep['movers'] <= {m['object'] for m in L['movers']} and keep['moving'] <= {'C_' + n for n in keep['movers']}, 活动件=len(keep['movers']), 活动碰撞体=sorted(keep['moving'])[:4])
    V, F = keep['static']
    tree = BVHTree.FromPolygons(V, F)
    put('碰撞体_退化面', closed_check(V, F) == 0, 三角=len(F))
    W = Walk(tree)
    look = BVHTree.FromPolygons(*keep['look'])               # 看得见的模型：点位和道具脚下要真有地面
    bad = []

    def pt(p):
        return p[0], p[2], p[1]
    for g in ('spawns', 'doors', 'spots', 'stands', 'props'):
        for s in L[g]:
            x, y, z = pt(s['pos'])
            f = W.floor(x, y, 2.4) if g != 'props' else None
            name = s.get('id', s.get('pose'))
            sit = s.get('kind') == 'sit' or s.get('pose') == 'sit'
            h = look.ray_cast(Vector((x, y, z + .09)), Vector((0, 0, -1)), 3)
            if h[0] is None or abs(h[0].z - z) > (.06 if sit else .035):
                bad.append(f'{g}:{name}({x:.1f},{y:.1f}) 高 {z} 看得见的面 {None if h[0] is None else round(h[0].z, 3)}')
            if g == 'props':
                continue
            if f is None or abs(f - z) > .035:
                bad.append(f'{g}:{name}({x:.1f},{y:.1f}) 高 {z} 地 {None if f is None else round(f, 3)}')
            if not sit and not W.free(x, y, z, .05 if s.get('pose') == 'lean' else .22):
                bad.append(f'{g}:{name}({x:.1f},{y:.1f}) 在碰撞体里')
    put('点都落地且不在碰撞体里', not bad, 问题=bad[:12], 问题数=len(bad))
    x, y, z = pt(wifi[0]['pos'])
    clear = min([tree.find_nearest(Vector((x, y, z + 1.1)))[3]] + [math.hypot(x - p['pos'][0], y - p['pos'][2]) - .5 for p in L['props']])
    put('信标空地', clear >= 1, 最近障碍米=round(clear, 2))
    # 路网
    N, E = L['walk']['nodes'], L['walk']['edges']
    g = {i: set() for i in range(len(N))}
    for a, b, _ in E:
        g[a].add(b)
        g[b].add(a)
    seen, q = {0}, [0]
    while q:
        for b in g[q.pop()]:
            if b not in seen:
                seen.add(b)
                q.append(b)
    tight, slim = [], 9.
    for a, b, w in E:
        p, r = np.array(pt(N[a])), np.array(pt(N[b]))
        m = max(2, int(np.linalg.norm(p - r) / .4))
        for i in range(m + 1):
            c = p + (r - p) * i / m
            d = tree.find_nearest(Vector((c[0], c[1], c[2] + .95)), 5)
            f = W.floor(c[0], c[1])
            d = 5 if d[0] is None else d[3]
            slim = min(slim, d - w / 2)
            if d < min(w / 2, .95) - .02 or f is None or abs(f - c[2]) > .03:
                tight.append(f'{a}-{b}@({c[0]:.1f},{c[1]:.1f}) {d:.2f}')
                break
    ports = [[0, 73], [0, -73], [73, 0], [-73, 0]]
    hit = [any(abs(n[0] - p[0]) < .01 and abs(n[2] - p[1]) < .01 for n in N) for p in ports]
    put('路网', len(seen) == len(N) and all(hit) and not tight, 节点=len(N), 边=len(E), 连通=len(seen) == len(N), 接到口子=hit, 太窄=tight[:8])
    # 可达性
    res, miss = {}, []
    for s in L['spawns']:
        x, y, _ = pt(s['pos'])
        S = W.flood(x, y)
        res[s['id']] = round(len(S) * W.S ** 2)
        for name, (px, py), r in [('口子', p, .5) for p in ports] + [(d['id'], (d['pos'][0], d['pos'][2]), .45) for d in L['doors']] + [(t['id'], (t['pos'][0], t['pos'][2]), .95 if t['kind'] == 'sit' else .5) for t in L['spots']]:
            if W.near(S, px, py, r) > r:
                miss.append(f'{s["id"]}→{name}({px:.1f},{py:.1f})')
    put('可达性', not miss, 可走面积平方米=res, 走不到=sorted(set(miss))[:12])
    mouth = {}
    for n, (dx, dy) in dict(北=(0, 1), 南=(0, -1), 东=(1, 0), 西=(-1, 0)).items():
        w = 0
        for sg in (-1, 1):
            t = 0
            while t < 12 and W.free(dx * 72.5 + dy * sg * t, dy * 72.5 + dx * sg * t, GROUND, .12):
                t += .1
            w += t
        mouth[n] = round(w, 1)
    put('口子净宽', min(mouth.values()) >= 6, 米=mouth)
    out = [n for n in N if abs(n[0]) > 73.01 or abs(n[2]) > 73.01]
    put('坐标在街区内', not out and all(abs(p['pos'][0]) <= 73 and abs(p['pos'][2]) <= 73 for g in ('spawns', 'doors', 'spots', 'stands', 'props', 'lamps') for p in L[g]))


def texture_checks(res, mats):
    tot, info, ok = 0, {}, True
    for p in sorted((res / 'tex').glob('*.png')):
        w, h = Image.open(p).size
        tot += p.stat().st_size
        info[p.name] = [w, h]
        ok &= w <= 2048 and h <= 2048 and w & (w - 1) == 0 and h & (h - 1) == 0
    used = {m['tex'] for m in mats.values() if m.get('tex')}
    put('贴图', ok and tot <= 12e6 and used == set(info), 尺寸=info, 合计兆=round(tot / 1e6, 2), 没用到=sorted(set(info) - used), 缺=sorted(used - set(info)))
    kinds = {'opaque', 'ground', 'cutout', 'glass', 'window', 'sign', 'lamp', 'water'}
    put('材质表', all(m['kind'] in kinds and 0 <= m['night'] <= 3 and len(m['color']) == 7 and len(m['shade']) == 7 for m in mats.values()) and all('alpha' in m for m in mats.values() if m['kind'] == 'glass'), 材质=len(mats))


def digest(root):
    d = root / 'game/Assets/SystemPrompt/Resources/World' / KEY
    return {str(p.relative_to(d)): hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(d.rglob('*')) if p.is_file() and p.suffix != '.meta'}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--root', type=Path, default=HERE.parents[2])
    ap.add_argument('--rebuild', action='store_true')
    a = ap.parse_args()
    art, res = a.root / 'art/world' / KEY, a.root / 'game/Assets/SystemPrompt/Resources/World' / KEY
    t = time.time()
    mats = json.loads((res / 'materials.json').read_text(encoding='utf-8'))
    L = json.loads((res / 'layout.json').read_text(encoding='utf-8'))
    texture_checks(res, mats)
    keep = fbx_checks(art, res, mats)
    layout_checks(L, keep, mats)
    size = (art / f'{KEY}.blend').stat().st_size / 1e6
    put('blend大小', size <= 20, 兆=round(size, 2))
    old = art / 'report.json'
    if a.rebuild:
        with tempfile.TemporaryDirectory() as tmp:
            subprocess.run([sys.executable, str(HERE / 'build.py'), '--out', tmp, '--no-shots', '--no-check'], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            x, y = digest(a.root), digest(Path(tmp))
        diff = sorted(n for n in x.keys() | y.keys() if x.get(n) != y.get(n))
        put('重建一致', not diff, 文件数=len(x), 不一致=diff)
    elif old.exists():
        prev = json.loads(old.read_text(encoding='utf-8')).get('checks', {}).get('重建一致')
        if prev and prev.get('散列') == hashlib.sha256(json.dumps(digest(a.root)).encode()).hexdigest():
            R['checks']['重建一致'] = prev
    if '重建一致' in R['checks']:
        R['checks']['重建一致']['散列'] = hashlib.sha256(json.dumps(digest(a.root)).encode()).hexdigest()
    R['pass'] = all(c['ok'] for c in R['checks'].values()) and '重建一致' in R['checks']
    old.write_text(json.dumps(R, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    print('全部通过' if R['pass'] else '还有没过的项（或还没跑重建比对）', f'{time.time() - t:.1f} 秒')


if __name__ == '__main__':
    main()
