"""验收：重新导入 FBX、核对布局落点、可达性、路网、贴图、重建一致性，写 report.json。

    python check.py            验收仓库里的成品（含一次从零重建对比）
    python check.py --quick    跳过重建对比
    python check.py --src 目录  验收 build.py --out 目录 的产物
"""
import hashlib
import json
import math
import os
import subprocess
import sys
import tempfile
import time

if os.environ.get('PYTHONHASHSEED') != '0':
    os.environ['PYTHONHASHSEED'] = '0'
    os.execv(sys.executable, [sys.executable] + sys.argv)
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import numpy as np

# 公共道具的占地（宽、深）。树只算树干
FOOT = dict(vending_a=(1.15, .75), vending_b=(1.15, .75), bench_wood=(1.6, .6), bench_stone=(1.8, .5), bins=(1.2, .5), mailbox=(.5, .5), phone_booth=(.95, .95), bike_a=(.55, 1.7), bike_b=(.55, 1.7), bike_rack=(2.5, .8),
            lamp_retro=(.3, .3), planter=(1.2, .45), pots=(.9, .5), a_board=(.6, .6), notice_board=(1.8, .2), fountain_drink=(.4, .4), crates=(.9, .6), boxes=(1., .8), cafe_set=(1.6, 1.6), parasol_set=(2.2, 2.2), gacha=(1.2, .45),
            sakura_a=(.6, .6), sakura_b=(.6, .6), sakura_c=(.6, .6), sakura_young=(.35, .35), tree_green_a=(.6, .6), tree_green_b=(.6, .6), bush_round=(1., 1.))
STEP, CELL, REACH = .38, .1, .4


def load(path):
    """导入一个 FBX，返回 {对象名: (世界坐标三角面, 材质名, 有无 UV, 顶点色)}，坐标转回平面坐标（+y 北）"""
    import bpy
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=path)
    out, roots, bad = {}, [], []
    for o in bpy.data.objects:
        if o.type == 'EMPTY':
            roots.append(o)
            if o.matrix_world.translation.length > 1e-6:
                bad.append(f'{o.name} 根不在原点')
            continue
        me = o.data
        n = len(me.polygons)
        if any(len(p.vertices) != 3 for p in me.polygons):
            bad.append(f'{o.name} 有非三角面')
        if o.parent is None or o.parent.type != 'EMPTY':
            bad.append(f'{o.name} 没有直接挂在根下')
        M = np.array(o.matrix_world)
        if np.abs(np.array(o.matrix_local)[:3, :3] - np.eye(3)).max() > 1e-4:   # 轴向转换只在根上，网格自己不许再带旋转缩放
            bad.append(f'{o.name} 带旋转或缩放')
        if o.name != o.name.split('.')[0]:
            bad.append(f'{o.name} 名字带后缀')
        co = np.empty(len(me.vertices) * 3, np.float32)
        me.vertices.foreach_get('co', co)
        co = co.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]
        vi = np.empty(n * 3, np.int32)
        me.loops.foreach_get('vertex_index', vi)
        P = co[vi].reshape(-1, 3, 3)
        P[..., :2] *= -1                                       # 转回去
        c = None
        a = me.color_attributes.get('Col')
        if a:
            c = np.empty(len(a.data) * 4, np.float32)
            a.data.foreach_get('color_srgb', c)
            c = c.reshape(-1, 3, 4)
        mt = np.empty(n, np.int32)
        me.polygons.foreach_get('material_index', mt)
        out[o.name] = dict(P=P, mats=[m.name for m in me.materials], mt=mt, uv=len(me.uv_layers) > 0, uvname=[u.name for u in me.uv_layers], col=c, org=[float(-M[0, 3]), float(-M[1, 3]), float(M[2, 3])])
    return out, roots, bad


# ------------------------------------------------------------------ 可达性
class Walkable:
    """把碰撞体压成 10 厘米一格的高度图，再膨胀 0.4 米，得到人能站的地方"""
    def __init__(s, tri, props=()):
        from scipy import ndimage
        n = s.n = int(146 / CELL) + 1
        H = np.full((n, n), -9., np.float32)
        for t in tri:
            x0, y0, x1, y1 = t[:, 0].min(), t[:, 1].min(), t[:, 0].max(), t[:, 1].max()
            i0, i1 = max(0, math.ceil((x0 + 73) / CELL - 1e-6)), min(n - 1, math.floor((x1 + 73) / CELL + 1e-6))
            j0, j1 = max(0, math.ceil((y0 + 73) / CELL - 1e-6)), min(n - 1, math.floor((y1 + 73) / CELL + 1e-6))
            if i0 > i1 or j0 > j1:
                continue
            (ax, ay, az), (bx, by, bz), (cx, cy, cz) = t
            d = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
            if abs(d) < 1e-9:                                  # 竖直面：沿边记高度
                m = max(2, int(max(x1 - x0, y1 - y0) / CELL * 2) + 2)
                for p, q in ((t[0], t[1]), (t[1], t[2]), (t[2], t[0])):
                    k = np.linspace(0, 1, m)[:, None]
                    v = p + (q - p) * k
                    i = np.clip(np.round((v[:, 0] + 73) / CELL).astype(int), 0, n - 1)
                    j = np.clip(np.round((v[:, 1] + 73) / CELL).astype(int), 0, n - 1)
                    np.maximum.at(H, (j, i), v[:, 2].astype(np.float32))
                continue
            X, Y = np.meshgrid(np.arange(i0, i1 + 1) * CELL - 73, np.arange(j0, j1 + 1) * CELL - 73)
            u = ((by - cy) * (X - cx) + (cx - bx) * (Y - cy)) / d
            v = ((cy - ay) * (X - cx) + (ax - cx) * (Y - cy)) / d
            w = 1 - u - v
            ok = (u >= -1e-6) & (v >= -1e-6) & (w >= -1e-6)
            Z = np.where(ok, u * az + v * bz + w * cz, -9.)
            H[j0:j1 + 1, i0:i1 + 1] = np.maximum(H[j0:j1 + 1, i0:i1 + 1], Z)
        s.H0 = H.copy()
        for q in props:                                        # 公共道具也会挡路
            if q['id'] not in FOOT:
                continue
            w, d = [v * q['scale'] / 2 for v in FOOT[q['id']]]
            x, _, y = q['pos']
            a = math.radians(q['yaw'])
            r = math.hypot(w, d) + CELL
            i0, i1, j0, j1 = [int(np.clip(v, 0, n - 1)) for v in ((x - r + 73) / CELL, (x + r + 73) / CELL + 1, (y - r + 73) / CELL, (y + r + 73) / CELL + 1)]
            X, Y = np.meshgrid(np.arange(i0, i1 + 1) * CELL - 73 - x, np.arange(j0, j1 + 1) * CELL - 73 - y)
            u, v = X * math.cos(a) - Y * math.sin(a), X * math.sin(a) + Y * math.cos(a)
            H[j0:j1 + 1, i0:i1 + 1] = np.where((np.abs(u) <= w) & (np.abs(v) <= d), 5., H[j0:j1 + 1, i0:i1 + 1])
        k = int(REACH / CELL)
        yy, xx = np.mgrid[-k:k + 1, -k:k + 1]
        disk = xx * xx + yy * yy <= (REACH / CELL) ** 2 + .01
        hi = ndimage.maximum_filter(H, footprint=disk, mode='nearest')
        s.H = H
        s.ok = (hi <= H + STEP) & (H > -1.2)
        s.lab, _ = ndimage.label(s.ok, np.ones((3, 3)))

    def cell(s, x, y): return int(round((y + 73) / CELL)), int(round((x + 73) / CELL))

    def region(s, x, y, r=0.):
        """(x,y) 周围 r 米内能站的连通区编号"""
        j, i = s.cell(x, y)
        k = int(round(r / CELL))
        q = s.lab[max(0, j - k):j + k + 1, max(0, i - k):i + k + 1]
        return set(q[q > 0].tolist())


def reach(L, W):
    bad = []
    u = lambda p: (p[0], p[2])
    home = W.region(*u(L['spawns'][0]['pos']))
    if not home:
        return ['出生点站不住人'], 0
    home = home.pop()

    def need(what, x, y, r):
        if home not in W.region(x, y, r):
            bad.append(f'{what} ({x:.1f}, {y:.1f}) 走不到')
    for q in L['spawns']:
        need('出生点 ' + q['id'], *u(q['pos']), 0)
    for q in L['doors']:
        need('门 ' + q['id'], *u(q['pos']), .1)
    for x, y in ((0, 72.5), (0, -72.5), (72.5, 0), (-72.5, 0)):
        need('口子', x, y, .1)
    for q in L['spots']:
        need('互动点 ' + q['id'], *u(q['pos']), 1.1 if q['kind'] == 'sit' else .1)
    for q in L['stands']:
        need('站位', *u(q['pos']), 1.2 if q['pose'] == 'sit' else .3 if q['pose'] == 'lean' else .1)
    N = L['walk']['nodes']
    for i, j, w in L['walk']['edges']:
        a, b = np.array(u(N[i])), np.array(u(N[j]))
        m = max(2, int(np.linalg.norm(b - a) / .3))
        for t in np.linspace(0, 1, m):
            p = a + (b - a) * t
            if abs(p[0]) < 72.6 and abs(p[1]) < 72.6 and home not in W.region(*p, .1):
                bad.append(f'路网 {i}-{j} 在 ({p[0]:.1f}, {p[1]:.1f}) 被挡')
                break
    return bad, int((W.lab == home).sum() * CELL * CELL)


def seal(tri, W, home):
    """能走到的区域有没有漏洞：边上除了四个口子，不许到达街区边线；脚下必须有地"""
    bad = []
    R = W.lab == home
    n = W.n
    c = np.arange(n) * CELL - 73
    for name, line in (('南', R[1]), ('北', R[-2]), ('西', R[:, 1]), ('东', R[:, -2])):
        lim = (-10.9, 6.9) if name in '南北' else (-4.1, 4.1)
        q = c[line]
        if len(q) and (q.min() < lim[0] or q.max() > lim[1]):
            bad.append(f'{name}边在口子以外 {q.min():.1f}…{q.max():.1f} 能走出去')
        w = line.sum() * CELL
        if w < 6 - .8:
            bad.append(f'{name}口子净宽只有 {w + .8:.1f}')
    if (W.H0[R] < -1.).any():
        bad.append('能走进水渠')
    return bad


def points(L, tri, W):
    """布局点：在地面上，不在碰撞体里"""
    bad = []
    for k in ('spawns', 'doors', 'spots', 'stands'):
        for q in L[k]:
            x, z, y = q['pos']
            sit = q.get('pose') == 'sit' or q.get('kind') == 'sit'
            j, i = W.cell(x, y)
            h = W.H0[max(0, j - 1):j + 2, max(0, i - 1):i + 2]
            g = float(np.median(h))
            if not -.02 <= z - g <= (.62 if sit else .06):
                bad.append(f"{k} {q.get('id', q.get('pose'))} ({x:.1f}, {y:.1f}) 高 {z:.2f}，地面 {g:.2f}")
    for a, b, c in L['walk']['nodes']:
        j, i = W.cell(a, c)
        if abs(b - float(W.H0[j, i])) > .06:
            bad.append(f'路网节点 ({a:.1f}, {c:.1f}) 不在地面')
    return bad


def easel(L, tri, P3, W):
    """照相馆门外留给展架的空地：地面平、没有东西；真立上一只以后，门、互动点、站位、路网照样走得到"""
    from plan import EASEL, G
    x, y, w, d, yaw = EASEL
    a, bad = math.radians(yaw), []

    def inside(X, Y, m=0.):
        u, v = (X - x) * math.cos(a) - (Y - y) * math.sin(a), (X - x) * math.sin(a) + (Y - y) * math.cos(a)
        return (np.abs(u) <= w / 2 + m) & (np.abs(v) <= d / 2 + m)
    X, Y = np.meshgrid(np.arange(W.n) * CELL - 73, np.arange(W.n) * CELL - 73)
    h = W.H[inside(X, Y, .05)]
    if h.max() - h.min() > .02 or abs(float(np.median(h)) - G) > .02:
        bad.append(f'展架空地不平或有碰撞体：{h.min():.2f}…{h.max():.2f}')
    q = P3.reshape(-1, 3)
    n = int((inside(q[:, 0], q[:, 1], .05) & (q[:, 2] > G + .04) & (q[:, 2] < G + 2.2)).sum())
    if n:
        bad.append(f'展架空地上有模型：{n} 个顶点')
    FOOT['_easel'] = (w, d)
    far = [f'立上展架以后 {v}' for v in reach(L, Walkable(tri, L['props'] + [dict(id='_easel', pos=[x, G, y], yaw=yaw, scale=1.)]))[0]]
    return bad + far, dict(中心=[x, y], 朝向=yaw, 宽深=[w, d], 空地上的顶点=n, 立上以后走不到=far)


def graph(L):
    N, E = L['walk']['nodes'], L['walk']['edges']
    p = list(range(len(N)))

    def f(i):
        while p[i] != i:
            i = p[i]
        return i
    for a, b, _ in E:
        p[f(a)] = f(b)
    k = len({f(i) for i in range(len(N))})
    m = [min(math.hypot(x - a, z - c) for x, _, z in N) for a, c in ((0, 73), (0, -73), (73, 0), (-73, 0))]
    return k, m


def sha(p):
    return hashlib.sha256(open(p, 'rb').read()).hexdigest()[:16]


def main(res, art, extra=None, fresh=True):
    import png_size
    t0 = time.time()
    rep = dict(key='sakura', 通过=False)
    bad = []
    tmp = tempfile.mkdtemp(prefix='sakura_') if fresh else None
    again = subprocess.Popen([sys.executable, HERE + '/build.py', '--out', tmp, '--nocheck'], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True) if fresh else None
    M = json.load(open(res + '/materials.json'))
    L = json.load(open(res + '/layout.json'))
    # ---- 贴图
    tx, tot = {}, 0
    for f in sorted(os.listdir(res + '/tex')):
        p = f'{res}/tex/{f}'
        w, h = png_size.size(p)
        tot += os.path.getsize(p)
        tx[f] = [w, h, os.path.getsize(p) // 1024]
        if w & (w - 1) or h & (h - 1) or max(w, h) > 2048:
            bad.append(f'贴图 {f} 尺寸 {w}×{h}')
    for n, m in M.items():
        if m.get('tex') and m['tex'] not in tx:
            bad.append(f'{n} 的贴图 {m["tex"]} 不存在')
    if tot > 12 * 1024 * 1024:
        bad.append(f'贴图合计 {tot / 1048576:.2f} MB')
    rep['贴图'] = dict(文件=tx, 合计MB=round(tot / 1048576, 2))
    # ---- FBX
    import lint
    rep['FBX'] = {}
    cap = {'sakura': 300000, 'sakura_col': 8000, 'sakura_far': 6000}
    geo = {}
    for name in cap:
        q, roots, b = load(f'{res}/{name}.fbx')
        geo[name] = q
        bad += [f'{name}: {v}' for v in b]
        n = sum(len(v['P']) for v in q.values())
        P = np.concatenate([v['P'].reshape(-1, 3) for v in q.values()])
        r = dict(对象=len(q), 三角面=n, 范围=[[round(float(v), 2) for v in P.min(0)], [round(float(v), 2) for v in P.max(0)]])
        if len(roots) != 1:
            bad.append(f'{name}: 根 Empty 有 {len(roots)} 个')
        if n > cap[name]:
            bad.append(f'{name}: {n} 面，超过 {cap[name]}')
        if P[:, :2].min() < -73.01 or P[:, :2].max() > 73.01:
            bad.append(f'{name}: 越出街区边界')
        if name != 'sakura_col':
            used = set()
            for k, v in q.items():
                used |= set(v['mats'])
                if k[:2] == 'V_' and len(v['mats']) > 12:
                    bad.append(f'{k}: 材质槽 {len(v["mats"])}')
                if not v['uv'] or v['col'] is None:
                    bad.append(f'{k}: 缺 UV 或顶点色')
                elif not (.54 <= v['col'][..., 0].min() and v['col'][..., 3].min() > .99):
                    bad.append(f'{k}: 顶点色 R 最低 {v["col"][..., 0].min():.2f}')
                if not np.isfinite(v['P']).all():
                    bad.append(f'{k}: 坐标有坏值')
            miss = used - set(M)
            if miss:
                bad.append(f'{name}: 材质不在 materials.json：{sorted(miss)}')
            r['材质'] = sorted(used)
        if name == 'sakura':
            r['分块'] = {k: len(v['P']) for k, v in sorted(q.items()) if k[:2] == 'V_'}
            r['活动件'] = {k: [round(c, 3) for c in v['org']] for k, v in sorted(q.items()) if k[:2] == 'A_'}
            for mv in L['movers']:
                if mv['object'] not in q:
                    bad.append(f'movers 里的 {mv["object"]} 不在 FBX 里')
                elif np.linalg.norm(q[mv['object']]['P'].reshape(-1, 3) - np.array(q[mv['object']]['org']), axis=1).min() > .6:
                    bad.append(f'{mv["object"]} 的原点离模型太远')
            for k in q:
                if k[:2] == 'A_' and k not in {m['object'] for m in L['movers']}:
                    bad.append(f'{k} 没有登记到 movers')
        rep['FBX'][name] = r
    # 坐标：认几处已知位置
    q = geo['sakura']
    mark = {'A_cafe_door_l': (-12.7, -68.6), 'A_bakery_door_l': (-10.7, 61.7), 'A_swing_1': (42.4, 49.2)}
    for k, (x, y) in mark.items():
        o = q[k]['org']
        if math.hypot(o[0] - x, o[1] - y) > .35:
            bad.append(f'{k} 坐标不对：{o}')
    # ---- 网格体检
    names = sorted(q)
    P3 = np.concatenate([q[k]['P'] for k in names]).astype(np.float64)
    mats = sorted({m for k in names for m in q[k]['mats']})
    mi = np.concatenate([np.array([mats.index(m) for m in q[k]['mats']])[q[k]['mt']] for k in names])
    leaf = [mats.index(m) for m in ('M_Leaf', 'M_Blossom', 'M_Glass') if m in mats]
    cop = lint.coplanar(P3, mi, leaf)
    CROWN = dict(sakura_a=(3.4, 7.0), sakura_b=(3.4, 6.2), sakura_c=(3.1, 7.5), sakura_young=(1.35, 4.0), tree_green_a=(2.9, 7.0), tree_green_b=(2.9, 7.0))
    crowns = [(q['pos'][0], q['pos'][2], CROWN[q['id']][0] * q['scale'] * .9, q['pos'][1] + 1.2, q['pos'][1] + CROWN[q['id']][1] * q['scale']) for q in L['props'] if q['id'] in CROWN]
    fl = lint.floating(P3[np.isin(mi, leaf, invert=True)], crowns=crowns)
    rep['体检'] = dict(同向共面重叠=len(cop), 例=[[round(float(v), 2) for v in P3[a].mean(0)] + [mats[mi[a]], mats[mi[b]]] for a, b in cop[:12]], 悬空件=len(fl), 悬空例=fl[:12])
    if len(cop) > 0:
        bad.append(f'同向共面重叠 {len(cop)} 处')
    if len(fl) > 0:
        bad.append(f'悬空件 {len(fl)} 个')
    # ---- 布局
    tri = geo['sakura_col']['C_static']['P'].astype(np.float64)
    W = Walkable(tri, L['props'])
    b = points(L, tri, W)
    rb, area = reach(L, W)
    home = W.region(L['spawns'][0]['pos'][0], L['spawns'][0]['pos'][2])
    sb = seal(tri, W, home.pop()) if home else []
    k, mouth = graph(L)
    if k != 1:
        bad.append(f'路网分成 {k} 块')
    if max(mouth) > .05:
        bad.append('路网没有接到口子')
    if len(L['stands']) < 25 or len(L['spots']) < 12 or not any(q['kind'] == 'wifi' for q in L['spots']):
        bad.append('站位或互动点数量不够')
    for q_ in L['spots']:
        if q_['kind'] == 'wifi':
            x, _, y = q_['pos']
            j, i = W.cell(x, y)
            h = W.H[j - 10:j + 11, i - 10:i + 11]
            if h.max() - h.min() > .05:
                bad.append('信标位周围 2 米内有遮挡')
    eb, rep['展架空地'] = easel(L, tri, P3, W)
    bad += b + rb + sb + eb
    rep['布局'] = dict(出生点=len(L['spawns']), 门=len(L['doors']), 互动点=len(L['spots']), 站位=len(L['stands']), 道具=len(L['props']), 灯=len(L['lamps']), 活动件=len(L['movers']), 路网=dict(节点=len(L['walk']['nodes']), 边=len(L['walk']['edges']), 连通块=k),
                     可达面积平方米=area, 落点问题=b, 走不到=rb, 封边问题=sb)
    # ---- 重建一致性
    if fresh:
        log = again.communicate()[0]
        same = {}
        if again.returncode:
            bad.append('重建失败')
            print(log[-2000:])
        else:
            for base, _, fs in os.walk(tmp + '/res'):
                for f in fs:
                    r = os.path.relpath(os.path.join(base, f), tmp + '/res')
                    same[r] = os.path.exists(f'{res}/{r}') and sha(f'{res}/{r}') == sha(os.path.join(base, f))
            if not all(same.values()):
                bad.append('重建后不一致：' + '、'.join(k for k, v in same.items() if not v))
        rep['重建一致'] = dict(sorted(same.items()))
        subprocess.run(['rm', '-rf', tmp])
    p = f'{art}/sakura.blend'
    if os.path.exists(p):
        rep['blendMB'] = round(os.path.getsize(p) / 1048576, 2)
        if rep['blendMB'] > 20:
            bad.append('.blend 超过 20 MB')
    if extra and extra.get('parts'):
        rep['分项面数'] = extra['parts']
    rep['问题'] = bad
    rep['通过'] = not bad
    json.dump(rep, open(art + '/report.json', 'w'), ensure_ascii=False, indent=1)
    print('验收', '通过' if not bad else f'{len(bad)} 个问题', f'{time.time() - t0:.0f}s')
    for v in bad[:60]:
        print('  -', v)
    return bad


if __name__ == '__main__':
    from build import RES
    src = sys.argv[sys.argv.index('--src') + 1] if '--src' in sys.argv else None
    main(src + '/res' if src else RES, src + '/art' if src else HERE, fresh='--quick' not in sys.argv)
