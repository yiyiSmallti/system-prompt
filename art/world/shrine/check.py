"""验收：重新导入交付的 FBX，照规格逐条核对，结果写进 report.json。

    python check.py            查仓库里的产物，并从零重跑一遍 build.py 比对
    python check.py --dir D    查 D 里的产物
    python check.py --quick    不重跑
"""
import hashlib
import json
import math
import os
import subprocess
import sys
import tempfile
import time
from collections import deque
from pathlib import Path
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

HERE = Path(__file__).resolve().parent
KEY = 'shrine'
A = sys.argv[1:]
DIR = Path(A[A.index('--dir') + 1]) if '--dir' in A else HERE.parents[2] / 'game/Assets/SystemPrompt/Resources/World' / KEY
BLEND = HERE / 'shrine.blend' if '--dir' not in A else DIR / 'shrine.blend'
T0 = time.time()
OUT, BAD = [], []
SPOT = {'talk', 'shop', 'sit', 'look', 'item', 'photo', 'stall', 'board', 'cat', 'wifi', 'phone'}
POSE, WHO = {'stand', 'sit', 'lean', 'phone', 'queue', 'work', 'chat'}, {'student', 'adult', 'elder', 'child', 'staff', 'any'}
LAMP, SOUND = {'street', 'lantern', 'neon', 'indoor'}, {'street', 'park', 'river', 'station', 'school', 'shrine', 'indoor'}
KIND = {'opaque', 'ground', 'cutout', 'glass', 'window', 'sign', 'lamp', 'water'}
# 公共道具的占地（宽, 深），游戏里会自动加碰撞；None = 不挡人
FOOT = dict(vending_a=(1.15, .75), vending_b=(1.15, .75), bench_wood=(1.6, .6), bench_stone=(1.8, .5), bins=(1.2, .5), notice_board=(1.8, .2), planter=(1.2, .45), pots=(.9, .5), a_board=(.6, .6),
            crates=(.9, .6), boxes=(1., .8), hedge=(2., .7), bush_round=(1., 1.), bamboo=(.7, .7), lantern_red=None, string_lights=None, flowers_a=None, flowers_b=None, grass=None)
REACH = {'whale_base', 'teahouse_bench'}                     # 放在石座上、长凳底下的东西：人站在旁边伸手拿
FOOT.update({k: (.5, .5) for k in ('sakura_a', 'sakura_b', 'sakura_c', 'tree_green_a', 'tree_green_b', 'pine', 'ginkgo', 'maple')}, sakura_young=(.25, .25))


def check(name, ok, value=''):
    OUT.append(dict(项=name, 通过=bool(ok), 值=value))
    print('%s %-28s %s' % ('  ok ' if ok else ' 不过', name, value), flush=True)
    if not ok:
        BAD.append(name)


def grab(ob, M=None):
    """世界坐标下的三角面。"""
    me = ob.data
    n = len(me.vertices)
    v = np.empty(n * 3, np.float32)
    me.vertices.foreach_get('co', v)
    M = np.array(ob.matrix_world if M is None else M)
    v = v.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]
    me.calc_loop_triangles()
    t = np.empty(len(me.loop_triangles) * 3, np.int32)
    me.loop_triangles.foreach_get('vertices', t)
    return v, t.reshape(-1, 3)


def digest(path):
    h = hashlib.sha256()
    if path.suffix != '.blend':
        h.update(path.read_bytes())
        return h.hexdigest()[:16]
    bpy.ops.wm.open_mainfile(filepath=str(path))              # .blend 里有内存地址，按内容比
    for o in sorted(bpy.data.objects, key=lambda o: o.name):
        if o.type == 'MESH':
            h.update(o.name.encode())
            v, t = grab(o)
            h.update(np.round(v, 4).tobytes() + t.tobytes())
            c = np.empty(len(o.data.loops) * 4, np.float32)
            o.data.color_attributes['Col'].data.foreach_get('color_srgb', c)
            h.update(np.round(c * 255).astype(np.uint8).tobytes())
    return h.hexdigest()[:16]


def main():
    lay = json.load(open(DIR / 'layout.json', encoding='utf8'))
    mats = json.load(open(DIR / 'materials.json', encoding='utf8'))
    job = None
    if '--quick' not in A:
        tmp = Path(tempfile.mkdtemp(prefix='shrine_'))
        job = subprocess.Popen([sys.executable, str(HERE / 'build.py'), '--out', str(tmp)], stdout=subprocess.DEVNULL, stderr=subprocess.STDOUT)
    # ---------- 交付文件里的原样（blend）----------
    bpy.ops.wm.open_mainfile(filepath=str(BLEND))
    ref = {}
    for c in bpy.data.collections:
        for o in c.objects:
            if o.type == 'MESH':
                v, t = grab(o)
                ref[o.name] = (v.min(0), v.max(0), len(t), np.array(o.matrix_world.translation), v.mean(0))
    # ---------- 逐个导回 FBX ----------
    Rz = np.diag([-1., -1., 1., 1.])
    mesh = {}
    for f, lim in ((KEY + '.fbx', 300000), (KEY + '_col.fbx', 8000), (KEY + '_far.fbx', 6000)):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.fbx(filepath=str(DIR / f), use_custom_normals=True)
        obs = [o for o in bpy.data.objects if o.type == 'MESH']
        roots = [o for o in bpy.data.objects if o.parent is None]
        check(f + ' 单根节点', len(roots) == 1 and roots[0].type == 'EMPTY' and all(o.parent == roots[0] for o in obs) and roots[0].matrix_world.translation.length < 1e-5, '%s，%d 个网格' % (roots[0].name, len(obs)))
        err, n, slots, miss, uv, colr, sc, dege, flipn = 0., 0, 0, set(), True, True, 0., 0, 0
        for o in obs:
            v, t = grab(o, Rz @ np.array(o.matrix_world))
            q = ref[o.name]
            err = max(err, np.abs(v.min(0) - q[0]).max(), np.abs(v.max(0) - q[1]).max(), np.abs(v.mean(0) - q[4]).max(), np.abs((Rz @ np.array(o.matrix_world))[:3, 3] - q[3]).max() if o.name.startswith('A_') else 0)
            n += len(t)
            slots = max(slots, len(o.data.materials))
            miss |= {m.name.split('.')[0] for m in o.data.materials} - set(mats)
            u = o.data.uv_layers
            uv &= len(u) >= 1
            if len(u):
                a = np.empty(len(o.data.loops) * 2, np.float32)
                u[0].data.foreach_get('uv', a)
                uv &= bool(np.isfinite(a).all() and np.ptp(a) > .01)
            ca = o.data.color_attributes
            if 'Col' in ca:
                a = np.empty(len(o.data.loops) * 4, np.float32)
                ca['Col'].data.foreach_get('color_srgb', a)
                a = a.reshape(-1, 4)
                colr &= bool(a[:, 0].min() >= .45 and a[:, 3].min() > .99)
                if f == KEY + '.fbx':                         # 只有叶子和布纸能摆
                    li = np.empty(len(o.data.loops), np.int32)
                    o.data.loops.foreach_get('vertex_index', li)
                    mi = np.empty(len(o.data.polygons), np.int32)
                    o.data.polygons.foreach_get('material_index', mi)
                    names = [m.name.split('.')[0] for m in o.data.materials]
                    k = np.array([names[i] in ('M_shrine_stone', 'M_shrine_rock', 'M_shrine_moss', 'M_shrine_dirt', 'M_shrine_gravel', 'M_shrine_roof') for i in mi])
                    sc = max(sc, float(a[:, 1].reshape(-1, 3)[k].max()) if k.any() else 0)
            else:
                colr = False
            P = v[t]
            dege += int((np.linalg.norm(np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]), axis=1) < 1e-9).sum())
            if f == KEY + '.fbx':
                mi = np.empty(len(o.data.loop_triangles), np.int32)
                o.data.loop_triangles.foreach_get('material_index', mi)
                hard = np.array([m.name.split('.')[0].split('_')[-1] in ('moss', 'dirt', 'rock', 'stone', 'gravel', 'trim') for m in o.data.materials])
                mesh[o.name] = (v, t[hard[mi]])               # 草叶不算地面
            else:
                mesh[f] = (v, t) if f not in mesh else mesh[f]
        check(f + ' 坐标与源文件一致', err < .002, '最大误差 %.4f 米' % err)
        check(f + ' 面数', n <= lim, '%d / %d' % (n, lim))
        check(f + ' 材质名都登记了', not miss, sorted(miss) or '每块最多 %d 个材质' % slots)
        if f == KEY + '.fbx':
            check('每块材质不超过 12', slots <= 12, slots)
            check('石头泥土不会摆动', sc == 0, sc)
            vs = [o.name for o in obs if o.name.startswith('V_')]
            check('分块', len(vs) == 9, vs)
            mv = {m['object'] for m in lay['movers']}
            an = {o.name for o in obs if o.name.startswith('A_')}
            check('活动件对得上 movers', mv <= an and an <= mv | {x['object'] for x in lay['movers']}, sorted(an))
        check(f + ' UV0', uv)
        check(f + ' 顶点色 Col', colr)
        check(f + ' 没有零面积面', dege == 0, dege)
    # ---------- 贴图 ----------
    from PIL import Image
    tot, badt = 0, []
    for p in sorted((DIR / 'tex').glob('*')):
        w, h = Image.open(p).size
        tot += p.stat().st_size
        if w > 2048 or h > 2048 or w & (w - 1) or h & (h - 1):
            badt.append(p.name)
    check('贴图尺寸为 2 的幂且不超过 2048', not badt, badt)
    check('贴图总量不超过 12 MB', tot <= 12e6, '%.1f MB' % (tot / 1e6))
    use = {m['tex'] for m in mats.values() if m['tex']}
    check('材质表', all(m['kind'] in KIND and 0 <= m['night'] <= 3 and (m['kind'] != 'glass' or 'alpha' in m) for m in mats.values()) and all((DIR / 'tex' / t).exists() for t in use), '%d 个材质，%d 张贴图' % (len(mats), len(use)))
    if BLEND.exists():
        check('blend 不超过 20 MB', BLEND.stat().st_size <= 20e6, '%.1f MB' % (BLEND.stat().st_size / 1e6))
    # ---------- 布局 ----------
    B = lambda p: np.array([p[0], p[2], p[1]], float)         # Unity → Blender
    ok = lay['key'] == KEY and all(s['kind'] in SPOT for s in lay['spots']) and all(s['pose'] in POSE and s['who'] in WHO for s in lay['stands']) and all(l['kind'] in LAMP for l in lay['lamps']) and all(s['kind'] in SOUND for s in lay['sounds'])
    check('layout 取值都合法', ok and all(p['id'] in FOOT for p in lay['props']) and all(m['kind'] in ('slide', 'turn') and m['on'] in ('near', 'switch', 'loop') for m in lay['movers']))
    ids = [s['id'] for s in lay['spots']]
    check('点位数量', len(lay['stands']) >= 25 and len(ids) >= 12 and len(set(ids)) == len(ids) and sum(s['kind'] == 'wifi' for s in lay['spots']) == 1, 'spots %d，stands %d，props %d，lamps %d' % (len(ids), len(lay['stands']), len(lay['props']), len(lay['lamps'])))
    check('通往迷宫的 relay', any(s['id'] == 'relay' and s['kind'] == 'phone' for s in lay['spots']))
    allp = [p['pos'] for k in ('spawns', 'spots', 'stands', 'props', 'lamps', 'sounds') for p in lay[k]] + lay['walk']['nodes']
    check('所有点都在街区内', all(abs(p[0]) <= 73.01 and abs(p[2]) <= 73.01 for p in allp), '最远 %.1f' % max(max(abs(p[0]), abs(p[2])) for p in allp))
    # ---------- 可达性：只用导回来的碰撞体 ----------
    v, t = mesh[KEY + '_col.fbx']
    P = v[t].astype(float)
    nz = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])
    nz = nz / np.maximum(np.linalg.norm(nz, axis=1, keepdims=True), 1e-9)
    up, side = nz[:, 2] > .5, np.abs(nz[:, 2]) < .3
    bvh = lambda m: BVHTree.FromPolygons(P[m].reshape(-1, 3).tolist(), np.arange(m.sum() * 3).reshape(-1, 3).tolist())
    GB, SB = bvh(up), bvh(side)
    check('碰撞体没有朝下的面', (nz[:, 2] > -.5).all(), int((nz[:, 2] <= -.5).sum()))
    S, R = .2, 73.
    c = np.arange(-R + S / 2, R, S)
    n = len(c)
    Z = np.full((n, n), np.nan)
    down = Vector((0, 0, -1))
    for j, y in enumerate(c):
        for i, x in enumerate(c):
            h = GB.ray_cast(Vector((x, y, 45.)), down, 60.)[0]
            if h is not None:
                Z[j, i] = h.z
    foot = []                                                 # 公共道具的占地也算障碍
    for p in lay['props']:
        f = FOOT[p['id']]
        if f:
            q, a = B(p['pos']), math.radians(p['yaw'])
            foot.append((q, np.array([math.cos(a), -math.sin(a)]), np.array([math.sin(a), math.cos(a)]), f[0] / 2 * p['scale'], f[1] / 2 * p['scale']))
    clear = ~np.isnan(Z)
    X, Y = np.meshgrid(c, c)
    for q, ex, ey, w, d in foot:
        k = (np.abs(X - q[0]) < 2.2) & (np.abs(Y - q[1]) < 2.2)
        rx, ry = X[k] - q[0], Y[k] - q[1]
        dx, dy = np.maximum(np.abs(rx * ex[0] + ry * ex[1]) - w, 0), np.maximum(np.abs(rx * ey[0] + ry * ey[1]) - d, 0)
        with np.errstate(invalid='ignore'):
            clear[k] &= ~((np.hypot(dx, dy) < .4) & (np.abs(Z[k] - q[2]) < 1.5))
    memo = {}

    def free(j, i):
        if (j, i) not in memo:
            memo[j, i] = bool(clear[j, i]) and all(SB.find_nearest(Vector((c[i], c[j], Z[j, i] + h)), .4)[0] is None for h in (.45, 1.1))
        return memo[j, i]
    cell = lambda x, y: (min(n - 1, max(0, int((y + R) / S))), min(n - 1, max(0, int((x + R) / S))))
    seen = np.zeros((n, n), bool)
    s0 = B(next(s for s in lay['spawns'] if s['id'] == 'south')['pos'])
    st = cell(s0[0], s0[1])
    seen[st] = free(*st)
    dq, steep = deque([st]), 0.
    while dq:
        j, i = dq.popleft()
        for dj, di in ((0, 1), (1, 0), (0, -1), (-1, 0), (1, 1), (1, -1), (-1, 1), (-1, -1)):
            a, b = j + dj, i + di
            if 0 <= a < n and 0 <= b < n and not seen[a, b] and not np.isnan(Z[a, b]) and abs(Z[a, b] - Z[j, i]) < .30 and free(a, b):
                seen[a, b] = True
                dq.append((a, b))
    jj, ii = np.where(seen)
    from scipy.spatial import cKDTree
    tree = cKDTree(np.stack([c[ii], c[jj]], 1))
    zz = Z[jj, ii]

    def near(p):
        d, k = tree.query(p[:2])
        return d, zz[k]
    check('出生点', all(near(B(s['pos']))[0] < .2 and abs(near(B(s['pos']))[1] - s['pos'][1]) < .12 for s in lay['spawns']), [s['id'] for s in lay['spawns']])
    far = []
    for s in lay['spots']:
        d, h = near(B(s['pos']))
        lim, dh = (1.0, .75) if s['kind'] == 'sit' or s['id'] in REACH else (.30, .12)
        if d > lim or abs(h - s['pos'][1]) > dh:
            far.append('%s 差 %.2f 米、高差 %.2f' % (s['id'], d, h - s['pos'][1]))
    check('每个 spot 都走得到', not far, far or '%d 个' % len(ids))
    far = []
    for k, s in enumerate(lay['stands']):
        d, h = near(B(s['pos']))
        lim, dh = (1.0, .75) if s['pose'] == 'sit' else (.30, .12)
        if d > lim or abs(h - s['pos'][1]) > dh:
            far.append('%d %s 差 %.2f 米、高差 %.2f' % (k, s['pose'], d, h - s['pos'][1]))
    check('每个站位都在地上、不在障碍里', not far, far or '%d 个' % len(lay['stands']))
    w = next(s for s in lay['spots'] if s['kind'] == 'wifi')
    p = B(w['pos'])
    k = (X - p[0]) ** 2 + (Y - p[1]) ** 2 < 1.
    check('wifi 点四周 2 米净空', seen[k].all(), '%d 格' % k.sum())

    def run(line):
        """一排格子里最长的连续可达宽度。"""
        best = cur = 0
        for v_ in line:
            cur = cur + 1 if v_ else 0
            best = max(best, cur)
        return best * S + .8
    m = np.abs(c) < 6.4
    so, ea = run(seen[0, m]), run(seen[np.abs(c) < 4.4, -1])
    check('南口净宽', so >= 6, '%.1f 米' % so)
    check('东口净宽', ea >= 6, '%.1f 米' % ea)
    nd, eg = [B(p) for p in lay['walk']['nodes']], lay['walk']['edges']
    comp = list(range(len(nd)))

    def find(a):
        while comp[a] != a:
            a = comp[a]
        return a
    for a, b, _ in eg:
        comp[find(a)] = find(b)
    check('路网连通', len({find(a) for a in range(len(nd))}) == 1, '%d 点 %d 边' % (len(nd), len(eg)))
    check('路网通到两个口子', all(min(math.hypot(p[0] - x, p[1] - y) for p in nd) < .05 for x, y in ((0, -73), (73, 0))))
    off, dz, at = 0., 0., None
    for a, b, _ in eg:
        for f in np.linspace(0, 1, max(2, int(np.linalg.norm(nd[a] - nd[b]) / .4))):
            p = nd[a] + (nd[b] - nd[a]) * f
            d, h = near(p)
            if d > off:
                off, at = d, (round(p[0], 1), round(p[1], 1))
        dz = max(dz, abs(near(nd[a])[1] - nd[a][2]), abs(near(nd[b])[1] - nd[b][2]))
    check('路网每条边都走得通', off < .35 and dz < .15, '最大偏出 %.2f 米（在 %s），高差 %.2f 米' % (off, at, dz))
    gy, gx = np.gradient(np.where(seen, Z, np.nan), S)
    sl = np.degrees(np.arctan(np.hypot(gx, gy)))
    sl = sl[np.isfinite(sl)]
    check('可走坡度不超过 35°', np.percentile(sl, 99.8) <= 35, '99.8%% 不超过 %.0f°' % np.percentile(sl, 99.8))
    check('可走面积', seen.sum() * S * S > 2500, '%.0f 平方米' % (seen.sum() * S * S))
    # 封得住：可达格子的邻格要么可达，要么被墙挡着，不会是空的
    gap = 0
    for j, i in zip(jj, ii):
        if 2 < i < n - 3 and 2 < j < n - 3:
            for dj, di in ((0, 2), (2, 0), (0, -2), (-2, 0)):
                if np.isnan(Z[j + dj, i + di]) and SB.ray_cast(Vector((c[i], c[j], Z[j, i] + .6)), Vector((di, dj, 0)).normalized(), 1.2)[0] is None:
                    gap += 1
                    print('      缺口', round(c[i], 1), round(c[j], 1), (di, dj))
    check('边界封死，掉不出去', gap == 0, gap)
    # ---------- 道具贴地 ----------
    vis = [mesh[k] for k in mesh if k.startswith('V_')]
    VP = np.concatenate([v_[t_] for v_, t_ in vis]).reshape(-1, 3)
    VB = BVHTree.FromPolygons(VP.tolist(), np.arange(len(VP)).reshape(-1, 3).tolist())
    fl = []

    def drop(x, y, z, r):
        for e in (0, .004, -.007):                            # 射线正好压在三角形边上会漏，挪一丝再试
            h = VB.ray_cast(Vector((x + e, y + e * .7, z)), down, r)[0]
            if h is not None:
                return h.z
    for p in lay['props']:
        if p['id'] in ('lantern_red', 'string_lights'):
            continue
        q = B(p['pos'])
        h = drop(q[0], q[1], q[2] + .9, 4.)
        if h is None or not -.12 < h - q[2] < .32:
            fl.append('%s (%.1f, %.1f) %s' % (p['id'], q[0], q[1], '下面没有地' if h is None else '差 %.2f' % (h - q[2])))
    check('公共道具都贴地', not fl, fl or '%d 件' % len(lay['props']))
    # ---------- 剧情用的几处 ----------
    bad = []
    for s in lay['spots']:
        if s['id'] in REACH:
            q = B(s['pos'])
            h = drop(q[0], q[1], q[2] + .15, .4)
            if h is None or abs(h - q[2]) > .012:
                bad.append('%s %s' % (s['id'], h if h is None else '%.3f' % (h - q[2])))
    check('手拿的东西贴着看得见的面', not bad, bad or sorted(REACH))
    coin = json.load(open((HERE if '--dir' not in A else DIR) / 'coin_wall.json', encoding='utf8'))
    a, q = math.radians(coin['yaw']), np.array(coin['points'], float)
    nb, rt = np.array([math.sin(a), math.cos(a), 0]), np.array([-math.cos(a), math.sin(a), 0])      # 墙面朝外；面对墙时的右手边
    q = q[:, [0, 2, 1]]
    ray = lambda p: (lambda h: None if h is None else (Vector(p + nb * .3) - h).length - .3)(VB.ray_cast(Vector(p + nb * .3), Vector(-nb), .6)[0])
    bot = [ray(p) for p in q]
    rim = [ray(p + rt * .044 * math.cos(t) + np.array([0, 0, .044 * math.sin(t)])) for p in q for t in np.arange(4) * math.pi / 2]
    row = np.round(-q[:, 2] / .05).astype(int)
    u = q @ rt
    order = all((row[i + 1], u[i + 1]) > (row[i], u[i]) for i in range(len(q) - 1))
    gap_ = min(np.linalg.norm(q[i] - q[j_]) for i in range(len(q)) for j_ in range(i))
    ok = len(q) == 50 and len(set(row)) == 3 and order and gap_ > .10 and all(b_ is not None and abs(b_) < .002 for b_ in bot) and all(b_ is not None and -.016 < b_ < -.008 for b_ in rim)
    check('石墙上五十个坑，三行，从左到右', ok, '%d 个，每行 %s，最近的两个相距 %.2f 米，坑深 %.3f 米' % (len(q), np.unique(row, return_counts=True)[1].tolist(), gap_, -np.mean([b_ for b_ in rim if b_ is not None])))
    # ---------- 看得见的地面和踩得到的地面 ----------
    dif = []
    for j, i in zip(jj, ii):
        h = drop(c[i] + .003, c[j] + .002, Z[j, i] + 1.2, 4.)
        dif.append(9. if h is None else h - Z[j, i])
    dif = np.array(dif)
    m = np.abs(dif) > .22
    u, w_ = np.unique(np.round(np.stack([c[ii[m]], c[jj[m]]], 1) / 2).astype(int) * 2, axis=0, return_counts=True)
    check('踩的和看见的一致', m.mean() < .004, '相差超过 0.22 米的占 %.2f%%，最多在 %s' % (m.mean() * 100, [(int(a), int(b), int(q)) for (a, b), q in sorted(zip(u, w_), key=lambda t: -t[1])[:6]]))
    # ---------- 从零重跑 ----------
    if job:
        print('   …等重跑结束（%.0f 秒）' % (time.time() - T0), flush=True)
        rc = job.wait()
        diff = []
        if rc == 0:
            for a in sorted(DIR.rglob('*')):
                if a.is_file() and a.suffix != '.meta' and a.suffix != '.blend':
                    b = tmp / a.relative_to(DIR)
                    if not b.exists() or digest(a) != digest(b):
                        diff.append(str(a.relative_to(DIR)))
            if '--dir' not in A and digest(HERE / 'coin_wall.json') != digest(tmp / 'coin_wall.json'):
                diff.append('coin_wall.json')
            if digest(BLEND) != digest(tmp / 'shrine.blend'):
                diff.append('shrine.blend（内容）')
        check('build.py 从零重跑，产物逐字节一致', rc == 0 and not diff, diff or '全部一致')
        import shutil
        shutil.rmtree(tmp, ignore_errors=True)                # 自己刚建的临时目录
    rep = dict(key=KEY, 通过=not BAD, 没过=BAD, 检查=OUT)
    path = (HERE if '--dir' not in A else DIR) / 'report.json'
    path.write_text(json.dumps(rep, ensure_ascii=False, indent=1) + '\n', encoding='utf8')
    print('%d 项，没过 %d 项；%.0f 秒' % (len(OUT), len(BAD), time.time() - T0))
    sys.exit(bool(BAD))


if __name__ == '__main__':
    main()
