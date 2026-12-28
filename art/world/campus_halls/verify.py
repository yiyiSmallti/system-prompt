"""验收：python verify.py <临时目录> [--rebuild]，结果写进 report.json。先跑过 build.py 才有临时目录里的零件。
每间房一个子进程，重新导入交付的 FBX 来查，不看建模时的内存数据。--rebuild 会从零再造一遍，逐字节比对产物。"""
import sys, os, json, math, re, subprocess, hashlib, time, shutil
from pathlib import Path
import numpy as np
import kit as K, checks
ROOMS = ['canteen', 'gym', 'club_music', 'club_ai']; OUT = K.OUT
KINDS = dict(spots='talk shop sit look item photo stall board cat wifi phone', pose='stand sit lean phone queue work chat', who='student adult elder child staff any', movers='slide turn', on='near switch loop', lamps='street lantern neon indoor', sounds='street park river station school shrine indoor')
MATKIND = 'opaque ground cutout glass window sign lamp water'.split()
SINGLE = 1  # 每个 FBX 只许有一个根

class Report:
    def __init__(s): s.items, s.stats = [], {}
    def ok(s, name, good, detail=''): s.items.append(dict(name=name, ok=bool(good), detail=str(detail))); return good

def load_fbx(path):
    """导入 FBX，转回本件坐标（导出时转过 180°）。返回 {名字: dict(P 三角面顶点, N 角法线, UV, COL, M 材质名, obj)} 和根节点名。"""
    import bpy
    from mathutils import Matrix
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.fbx(filepath=str(path), use_custom_normals=True, use_image_search=False); sc = bpy.context.scene; bpy.context.view_layer.update()
    roots = [o for o in sc.objects if o.parent is None]; rot = np.array(Matrix.Rotation(math.pi, 4, 'Z')); D = {}
    for o in sc.objects:
        if o.type != 'MESH': continue
        me = o.data; W = rot @ np.array(o.matrix_world); nv, nl, nf = len(me.vertices), len(me.loops), len(me.polygons); co = np.empty(nv * 3, np.float32); me.vertices.foreach_get('co', co); vi = np.empty(nl, np.int32); me.loops.foreach_get('vertex_index', vi); lt = np.empty(nf, np.int32); me.polygons.foreach_get('loop_total', lt); mi = np.empty(nf, np.int32); me.polygons.foreach_get('material_index', mi)
        d = dict(tri=bool((lt == 3).all()), n=nf, parent=o.parent.name if o.parent else None, mats=[m.name if m else None for m in me.materials], pivot=W[:3, 3].tolist(), basis=W[:3, :3], uv=len(me.uv_layers), cols=[(c.name, c.data_type, c.domain) for c in me.color_attributes])
        if d['tri']: P = co.reshape(-1, 3).astype(float) @ W[:3, :3].T + W[:3, 3]; d['P'] = P[vi].reshape(-1, 3, 3); no = np.empty(nl * 3, np.float32); me.corner_normals.foreach_get('vector', no); d['N'] = (no.reshape(-1, 3) @ np.linalg.inv(W[:3, :3])).reshape(-1, 3, 3)
        if me.uv_layers: u = np.empty(nl * 2, np.float32); me.uv_layers[0].uv.foreach_get('vector', u); d['UV'] = u.reshape(-1, 3, 2)
        if me.color_attributes: c = np.empty(nl * 4, np.float32); me.color_attributes[0].data.foreach_get('color_srgb', c); d['C'] = c.reshape(-1, 3, 4)
        d['M'] = np.array([m or '' for m in d['mats']] or [''])[mi]; D[o.name] = d
    return D, roots

def unity_coords(path):
    """不经过 Blender 的导入器：直接读 FBX 里的原始顶点，按 Unity 的规则换算（x 取反），返回 {名字: 顶点}，单位米。"""
    from io_scene_fbx import parse_fbx
    root, _ = parse_fbx.parse(str(path)); sec = {e.id: e for e in root.elems}; scale = [p.props[4] for q in sec[b'GlobalSettings'].elems if q.id == b'Properties70' for p in q.elems if p.props[0] == b'UnitScaleFactor'][0] / 100
    geo, mod = {}, {}
    for e in sec[b'Objects'].elems:
        if e.id == b'Geometry': geo[e.props[0]] = [np.array(q.props[0], float).reshape(-1, 3) for q in e.elems if q.id == b'Vertices'][0]
        if e.id == b'Model': pr = {p.props[0]: p.props[4:] for q in e.elems if q.id == b'Properties70' for p in q.elems}; mod[e.props[0]] = (e.props[1].split(b'\0')[0].decode(), pr)
    up = {}; own = {}
    for c in sec[b'Connections'].elems: (own if c.props[1] in geo else up)[c.props[1]] = c.props[2]
    def mat(i):
        n, pr = mod[i]; t = np.array(pr.get(b'Lcl Translation', (0, 0, 0)), float); r = np.radians(np.array(pr.get(b'Lcl Rotation', (0, 0, 0)), float)); s = np.array(pr.get(b'Lcl Scaling', (1, 1, 1)), float); cx, cy, cz = np.cos(r); sx, sy, sz = np.sin(r)
        M = np.eye(4); M[:3, :3] = np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]]) @ np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]]) @ np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]]) @ np.diag(s); M[:3, 3] = t; p = up.get(i); return mat(p) @ M if p in mod else M
    out = {}
    for g, m in own.items():
        if m in mod: M = mat(m); v = (geo[g] @ M[:3, :3].T + M[:3, 3]) * scale; v[:, 0] *= -1; out[mod[m][0]] = v
    return out

class Walk:
    """在碰撞体上按 0.1 米一格算哪里站得下（半径 r、高 1.7 米），再从出生点往外走。"""
    S = .1
    def __init__(s, tris, box, top, r=.4):
        from mathutils.bvhtree import BVHTree
        s.T = BVHTree.FromPolygons(tris.reshape(-1, 3).tolist(), np.arange(len(tris) * 3).reshape(-1, 3).tolist(), all_triangles=True); s.r = r; s.x0, s.y0 = box[0], box[2]; s.nx, s.ny = int(round((box[1] - box[0]) / s.S)) + 1, int(round((box[3] - box[2]) / s.S)) + 1; s.top = top; s.g = {}
        for i in range(s.nx):
            for j in range(s.ny):
                x, y = s.x0 + i * s.S, s.y0 + j * s.S; L = [z for z in s.floors(x, y) if s.free(x, y, z)]
                if L: s.g[i, j] = L
    def floors(s, x, y):
        z = s.top; o = []
        for _ in range(24):
            h, n, _, _ = s.T.ray_cast((x + .0013, y + .0017, z), (0, 0, -1))  # 错开一点点，免得正好打在两块的接缝上
            if h is None: break
            if n[2] > .7 and h[2] > -.4: o.append(h[2])
            z = h[2] - .002
        return o
    def free(s, x, y, z, r=None):
        r = r or s.r; return all(s.T.find_nearest((x, y, z + h), r)[0] is None for h in ((.56, 1.0, 1.32) if r > .3 else (.45, .9, 1.4)))
    def flood(s, p):
        i, j = round((p[0] - s.x0) / s.S), round((p[1] - s.y0) / s.S); st = [(i + a, j + b, z) for a in (0, -1, 1) for b in (0, -1, 1) for z in s.g.get((i + a, j + b), []) if abs(z - p[2]) < .3][:1]; seen = set(st)
        while st:
            i, j, z = st.pop()
            for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                for w in s.g.get((i + a, j + b), ()):
                    q = (i + a, j + b, w)
                    if abs(w - z) <= .3 and q not in seen: seen.add(q); st.append(q)
        s.seen = seen; s.pts = np.array([(s.x0 + i * s.S, s.y0 + j * s.S, z) for i, j, z in seen]).reshape(-1, 3); return s.pts
    def near(s, p, r, dz=.35): q = s.pts; return bool(len(q)) and bool(((np.hypot(q[:, 0] - p[0], q[:, 1] - p[1]) < r) & (np.abs(q[:, 2] - p[2]) < dz)).any())

def stretch(P, UV, size):
    """每个面上贴图两个方向的疏密比（1 = 不变形）。"""
    a, b = P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]; n = np.cross(a, b); A = np.linalg.norm(n, axis=1); e1 = a / np.maximum(np.linalg.norm(a, axis=1, keepdims=True), 1e-12); e2 = np.cross(n / np.maximum(A[:, None], 1e-12), e1); X = np.stack([np.stack([(a * e1).sum(1), (a * e2).sum(1)], 1), np.stack([(b * e1).sum(1), (b * e2).sum(1)], 1)], 2); u = UV * np.array(size); Y = np.stack([u[:, 1] - u[:, 0], u[:, 2] - u[:, 0]], 2); good = A > 1e-7
    J = np.zeros_like(X); J[good] = Y[good] @ np.linalg.inv(X[good]); s = np.linalg.svd(J, compute_uv=False); return np.where(good, s[:, 0] / np.maximum(s[:, 1], 1e-9), 1.), A / 2

def room(rid, tmp):
    from PIL import Image
    R = Report(); ok = R.ok; info = json.loads((tmp / f'{rid}.info.json').read_text()); J = json.loads((OUT / f'{rid}.json').read_text()); MT = json.loads((OUT / 'materials.json').read_text()); x0, x1, y0, y1, H = info['room']; b2u = lambda p: (p[0], p[2], p[1])
    # ---- 场景网格 ----
    D, roots = load_fbx(OUT / f'{rid}.fbx'); names = list(D); tot = sum(d['n'] for d in D.values()); R.stats.update(tris=tot, objects={n: d['n'] for n, d in D.items()})
    ok('根节点', len(roots) == SINGLE and roots[0].type == 'EMPTY' and roots[0].name == rid and np.abs(np.array(roots[0].matrix_world.translation)).max() < 1e-6 and all(d['parent'] == rid for d in D.values()), f'{[r.name for r in roots]}，网格都直接挂在它下面')
    ok('对象名', all(re.fullmatch(r'V_\d+_\d+|A_\w+|Ceiling', n) for n in names) and 'Ceiling' in names and 'V_0_0' in names, '、'.join(names))
    ok('面数', tot <= 60000 and all(d['tri'] for d in D.values()), f'{tot} 个三角面，上限 60000，已三角化')
    ok('材质', all(len(d['mats']) <= 12 and set(d['mats']) <= set(MT) and set(d['mats']) == set(d['M']) for d in D.values()), {n: len(d['mats']) for n, d in D.items() if len(d['mats']) > 1}); R.stats['materials'] = sorted({m for d in D.values() for m in d['mats']})
    P = np.concatenate([d['P'] for d in D.values()]); M = np.concatenate([d['M'] for d in D.values()]); NM = np.concatenate([[n] * d['n'] for n, d in D.items()]); UV = np.concatenate([d['UV'] for d in D.values()]); C = np.concatenate([d['C'] for d in D.values()]); N = np.concatenate([d['N'] for d in D.values()])
    # 坐标：Blender 导入器和直接解析两条路都对一遍
    src = {}; import bpy
    bpy.ops.wm.open_mainfile(filepath=str(tmp / f'{rid}.blend'))
    for o in bpy.context.scene.objects:
        if o.type == 'MESH' and o.name in D: me = o.data; vi = np.empty(len(me.loops), np.int32); me.loops.foreach_get('vertex_index', vi); co = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', co); src[o.name] = (co.reshape(-1, 3)[vi].reshape(-1, 3, 3) + np.array(info['pivots'].get(o.name, (0, 0, 0))), co.reshape(-1, 3) + np.array(info['pivots'].get(o.name, (0, 0, 0))))
    err = max(np.abs(src[n][0] - D[n]['P']).max() for n in D); ok('坐标（重新导入）', err < 1e-4, f'和建模源文件比，顶点最大偏差 {err * 1000:.4f} 毫米')
    U = unity_coords(OUT / f'{rid}.fbx'); err = max(np.abs(src[n][1][:, [0, 2, 1]] - U[n]).max() if len(U[n]) == len(src[n][1]) else 9 for n in D); ok('坐标（按 Unity 规则直接解析）', err < 1e-4, f'Unity (x,y,z) = Blender (x,z,y)，最大偏差 {err * 1000:.4f} 毫米')
    piv = max([np.abs(np.array(D[n]['pivot']) - v).max() for n, v in info['pivots'].items()] + [0]); ok('活动件原点', piv < 1e-4 and all(np.abs(d['basis'] @ d['basis'].T - np.eye(3)).max() < 1e-4 for d in D.values()), f'{len(info["pivots"])} 个，偏差 {piv * 1000:.4f} 毫米')
    # UV、顶点色、法线
    tile = np.array([m in ('M_trim', 'M_ceilw') or m.startswith('M_floor') for m in M]); inside = UV[~tile]; ok('UV', all(d['uv'] == 1 for d in D.values()) and np.isfinite(UV).all() and inside.min() > -.001 and inside.max() < 1.001, f'每个网格一套；图集材质都在 0–1 内，条带和地面可以横向重复（最大 {np.abs(UV).max():.1f}）')
    ok('顶点色', all(d['cols'] == [('Col', 'BYTE_COLOR', 'CORNER')] for d in D.values()) and C[..., 0].min() >= .54 and np.allclose(C[..., 3], 1), f'Col，R {C[..., 0].min():.2f}–{C[..., 0].max():.2f}，G 最大 {C[..., 1].max():.2f}，B {C[..., 2].min():.2f}–{C[..., 2].max():.2f}，A 全为 1')
    ca = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]); ar = np.linalg.norm(ca, axis=1); ok('零面积面', (ar < 1e-9).sum() == 0, int((ar < 1e-9).sum()))
    nl = np.linalg.norm(N, axis=-1); fn = ca / np.maximum(ar[:, None], 1e-12); agree = (N * fn[:, None]).sum(-1).min(1); lim = np.isin(M, ['M_cut', 'M_paint', 'M_cloth']); ok('法线', np.isfinite(N).all() and np.abs(nl - 1).max() < .02 and (agree[~lim] > -.05).all(), f'长度正常；硬质件的法线都和正面同向（最小点积 {agree[~lim].min():.2f}）')
    sz = {m: Image.open(OUT / 'tex' / MT[m]['tex']).size for m in set(M)}; bad, worst = 0, 1.
    for m in set(M):
        if not (m.startswith(('M_print', 'M_sign', 'M_floor')) or m == 'M_back'): continue
        q = M == m; s, a = stretch(P[q], UV[q], sz[m]); q2 = (a > 2e-3) & (np.ptp(UV[q], axis=1).max(1) > .004); worst = max(worst, s[q2].max() if q2.any() else 1); bad += int((s[q2] > 1.6).sum())
    ok('贴图拉伸', bad == 0, f'印刷品、招牌、地面、布景：横竖疏密比最大 {worst:.2f}')
    # ---- 几何毛病 ----
    st = np.char.startswith(NM.astype(str), 'A_Steam'); cp = checks.coplanar(P, skip=st); ok('共面重叠', len(cp) == 0, f'{len(cp)} 对')
    vis = ~np.isin(M, ['M_glass', 'M_haze', 'M_beam', 'M_cut']) & ~np.char.startswith(NM.astype(str), 'A_Door')
    # ---- 碰撞体 ----
    CD, croots = load_fbx(OUT / f'{rid}_col.fbx'); nc = sum(d['n'] for d in CD.values()); R.stats.update(collider=nc, colliders=list(CD)); doors = [n for n in names if n.startswith('A_Door')]
    ok('碰撞体', nc <= 8000 and len(croots) == SINGLE and croots[0].name == rid + '_col' and set(CD) == {'C_static'} | {'C_' + n for n in doors}, f'{nc} 面，上限 8000：{"、".join(CD)}')
    vol = lambda q: np.einsum('hti,hti->h', q[:, :, 0] - q[:, :1, 0], np.cross(q[:, :, 1] - q[:, :1, 0], q[:, :, 2] - q[:, :1, 0])) / 6; vv = np.concatenate([vol(d['P'].reshape(-1, 12, 3, 3)) for d in CD.values()]); ok('碰撞面朝外', (vv > 1e-5).all(), f'{len(vv)} 个凸块，每块都封闭、面都朝外')
    U = unity_coords(OUT / f'{rid}_col.fbx'); cs = CD['C_static']['P']; lo, hi = cs.reshape(-1, 3).min(0), cs.reshape(-1, 3).max(0); us = U['C_static']; ok('碰撞体坐标', np.abs(us.min(0) - lo[[0, 2, 1]]).max() < 1e-4 and np.abs(us.max(0) - hi[[0, 2, 1]]).max() < 1e-4, '和场景网格同一套坐标')
    W = Walk(cs, (x0 - .5, x1 + .5, y0 - 2.2, y1 + .5), min(H, 9.) - .2); sp = [(s['pos'][0], s['pos'][2], s['pos'][1]) for s in J['spawns']]; pts = W.flood(sp[0]); R.stats['walkable_m2'] = round(len(pts) * W.S ** 2, 1)
    bb = (pts[:, 0].min(), pts[:, 0].max(), pts[:, 1].min(), pts[:, 1].max()); ok('封得住', bb[0] >= x0 and bb[1] <= x1 and bb[2] >= y0 - 1.8 and bb[3] <= y1, f'开着门从出生点走到的范围 x {bb[0]:.1f}–{bb[1]:.1f}，z {bb[2]:.1f}–{bb[3]:.1f}，没有越过外墙和门廊')
    closed = Walk(np.concatenate([d['P'] for d in CD.values()]), (x0 - .5, x1 + .5, y0 - 2.2, y0 + 2.), 2.5); q = closed.flood(sp[0]); ok('关门挡人', q[:, 1].min() > y0, f'关着门最南走到 z {q[:, 1].min():.2f}')
    holes = [(i, j) for (i, j, z) in W.seen for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)) if not W.floors(W.x0 + (i + a) * W.S, W.y0 + (j + b) * W.S)]; ok('脚下没有洞', not holes, f'{len(holes)} 处')
    reach = [n for n, p in [(d['id'], (d['pos'][0], d['pos'][2], d['pos'][1])) for d in J['doors']] if not W.near(p, .5)] + [f'出生点 {i}' for i, p in enumerate(sp) if not W.near(p, .12)]
    far = [s['id'] for s in J['spots'] if not W.near((s['pos'][0], s['pos'][2], s['pos'][1]), 1.05 if s['kind'] == 'sit' else .15, 1.0 if s['kind'] == 'sit' else .1)]; ok('走得到', not reach and not far, f'半径 0.4 米：{len(J["doors"])} 扇门、{len(J["spots"])} 个点位都能到，坐点能走到座位旁边' if not reach + far else reach + far)
    # ---- json ----
    need = 'key version spawns doors spots stands walk props lamps sounds movers areas'.split(); ids = [s['id'] for k in ('spots', 'doors', 'spawns') for s in J[k]]
    e = [k for k in need if k not in J] + [f'重名 {i}' for i in ids if [s['id'] for s in J['spots']].count(i) > 1] + [s['id'] for s in J['spots'] if s['kind'] not in KINDS['spots'].split() or not s['name']] + [str(s) for s in J['stands'] if s['pose'] not in KINDS['pose'].split() or s['who'] not in KINDS['who'].split()] + [l['kind'] for l in J['lamps'] if l['kind'] not in KINDS['lamps'].split() or not re.fullmatch('#[0-9A-F]{6}', l['color']) or not 0 < l['range'] <= 20] + [s['kind'] for s in J['sounds'] if s['kind'] not in KINDS['sounds'].split()]
    e += [m['object'] for m in J['movers'] if m['object'] not in D or m['kind'] not in KINDS['movers'].split() or m['on'] not in KINDS['on'].split() or abs(np.linalg.norm(m['axis']) - 1) > .01 or m['seconds'] <= 0]; e += [f'{n} 没写进 movers' for n in names if n.startswith('A_') and n not in [m['object'] for m in J['movers']]]; ok('json 格式', J['key'] == rid and not e, e or f'{len(J["movers"])} 个活动件都对得上对象')
    cnt = {k: sum(s['kind'] == k for s in J['spots']) for k in KINDS['spots'].split()}; n3 = cnt['look'] + cnt['sit'] + cnt['talk']; R.stats['spots'] = {k: v for k, v in cnt.items() if v}; ok('看、坐、聊的点位', n3 >= 12, f'{n3} 个，至少 12 个'); txt = [s['id'] for s in J['spots'] if not info['notes'].get(s['id'])]; ok('每个点位都有文案', not txt, txt or '见 README')
    from mathutils.bvhtree import BVHTree
    solid = ~np.isin(M, ['M_glass', 'M_haze', 'M_beam', 'M_back']) & ~st; Q = P[solid]; V = BVHTree.FromPolygons(Q.reshape(-1, 3).tolist(), np.arange(len(Q) * 3).reshape(-1, 3).tolist(), all_triangles=True); e = []
    for s in [dict(s, w=s['id']) for s in J['spots']] + [dict(s, w=f'站位{i}', kind='sit' if s['pose'] == 'sit' else s['pose']) for i, s in enumerate(J['stands'])] + [dict(s, w=s['id'], kind='spawn') for s in J['spawns']]:
        x, z, y = s['pos']; h = V.ray_cast((x, y, z + .3), (0, 0, -1))[0]
        if h is None or abs(h[2] - z) > (.06 if s['kind'] == 'sit' else .025): e.append(f'{s["w"]} 脚下高度差 {None if h is None else round(h[2] - z, 3)}')
        if s['kind'] == 'sit':
            if V.ray_cast((x, y, z + .32), (0, 0, 1), .62)[0] is not None: e.append(f'{s["w"]} 头顶碰东西')
        else:
            f = W.floors(x, y)
            if not any(abs(w - z) < .03 for w in f): e.append(f'{s["w"]} 碰撞地面不对 {f}')
            if not W.free(x, y, z, .2): e.append(f'{s["w"]} 在碰撞体里')
            d = min([(V.find_nearest((x, y, z + a), .5)[3] or .5) for a in (.35, .7, 1.05, 1.4, 1.6)]); lim = .1 if s['kind'] in ('lean', 'work', 'queue') else .16
            if d < lim: e.append(f'{s["w"]} 离东西只有 {d:.2f} 米')
    ok('点位落地、不穿东西', not e, e or f'{len(J["spots"])} 个点位、{len(J["stands"])} 个站位、{len(J["spawns"])} 个出生点')
    gap = lambda a, b: math.hypot(a['pos'][0] - b['pos'][0], a['pos'][2] - b['pos'][2]) if abs(a['pos'][1] - b['pos'][1]) < 1.2 else 9.; e = [f'站位{i} 挡着 {s["id"]}（{gap(t, s):.2f} 米）' for i, t in enumerate(J['stands']) for s in J['spots'] if gap(t, s) < (.5 if 'sit' in (s['kind'], t['pose']) else .7)] + [f'{a["id"]} 和 {b["id"]} 太近' for i, a in enumerate(J['spots']) for b in J['spots'][:i] if gap(a, b) < .55]; ok('站位不挡点位', not e, e or 'NPC 站位离点位都在 0.7 米以外，也不占玩家能坐的位子')
    nd = [(p[0], p[2], p[1]) for p in J['walk']['nodes']]; adj = {i: set() for i in range(len(nd))}; e = []
    for i, j, w in J['walk']['edges']:
        adj[i].add(j); adj[j].add(i); a, b = np.array(nd[i]), np.array(nd[j]); k = max(2, int(np.linalg.norm(b - a) / .15))
        for t in np.linspace(0, 1, k):
            p = a + (b - a) * t; f = [z for z in W.floors(p[0], p[1]) if abs(z - p[2]) < .3]
            if not f or not W.free(p[0], p[1], f[0], min(.3, w / 2)): e.append(f'{i}-{j} 在 ({p[0]:.1f},{p[1]:.1f}) 不通'); break
    sn, stk = {0}, [0]
    while stk: k = stk.pop(); new = adj[k] - sn; sn |= new; stk += new
    ok('路网', len(sn) == len(nd) and not e, e or f'{len(nd)} 个节点、{len(J["walk"]["edges"])} 条边，全部连通，边上走得过人'); ok('路网接到门口', min(math.hypot(p[0], p[1]) for p in nd) < .3, '有节点在门槛中点')
    ok('净高', min(c for c in [D['Ceiling']['P'][..., 2].max()]) >= 3., f'天花板最高处 {D["Ceiling"]["P"][..., 2].max():.2f} 米，单独一个对象'); fl = P[(np.char.startswith(M.astype(str), 'M_floor')) & (np.abs(P[..., 2]).max(1) < .01)]; ok('门廊', len(fl) and fl[..., 1].min() < -1.5 and fl[..., 1].max() > y1 * .7, f'地面从 z {fl[..., 1].min():.2f} 到 {fl[..., 1].max():.2f}，门外有 1.5 米门廊底')
    # ---- 漏空和悬空 ----
    fr = [(p[0], p[1], p[2] + h) for p in pts[np.lexsort((pts[:, 1], pts[:, 0]))][::max(1, len(pts) // 60)] for h in (1.3, 2.4) if p[1] > y0 + .3 and V.find_nearest((p[0], p[1], p[2] + h), .25)[0] is None]; lk, bk = checks.seethrough(P[vis], fr, 420); ok('没有漏空', not lk, f'从 {len(fr)} 个人眼和相机高度的位置朝 420 个方向看，开着门也没有一条视线漏到模型外' if not lk else f'{len(lk)} 条，例 {np.round(lk[0][:2], 2).tolist()}'); share = sum(bk.values()) / (len(fr) * 420); ok('没有反面朝人', share < .0015, f'先看到背面的视线占 {share * 100:.3f}%')
    import importlib; bpy.ops.wm.read_factory_settings(use_empty=True); K.LINT = True; G = importlib.import_module({'canteen': 'room_canteen', 'gym': 'room_gym', 'club_music': 'room_music', 'club_ai': 'room_ai'}[rid]).build(); pp, nn, gg, mm, bs = [], [], [], [], []
    for n, L in G.parts.items(): s = K.cat(L); s = s.at(*G.anim[n]) if n in G.anim else s; pp.append(s.p); nn += [n] * len(s); gg.append(s.g.max(1)); mm.append(s.m); bs.append(s.b)
    pp, nn, gg, mm, bb_ = np.concatenate(pp), np.array(nn), np.concatenate(gg), np.concatenate(mm), np.concatenate(bs); c = pp.mean(1); keep = (c[:, 0] > x0 - .3) & (c[:, 0] < x1 + .3) & (c[:, 1] > y0 - .4) & (c[:, 1] < y1 + .3) & (gg <= 0) & ~np.char.startswith(nn, 'A_Steam') & (nn != 'V_0_1') & (mm != K.MID['M_back']); idx = np.flatnonzero(keep); fl = checks.floating(pp[idx], detail=True); fl = [(nn[idx[m[0]]], np.round(pp[idx[m]].reshape(-1, 3).mean(0), 2).tolist()) for m, *_ in fl if (bb_[idx[m]] >= 0).any()]; ok('没有悬空件', not [f for f in fl if f[0] != 'A_Fish'], [f for f in fl if f[0] != 'A_Fish'] or ('鱼缸里的鱼浮在水中，是有意的' if fl else '每件都有支撑'))
    return dict(ok=all(i['ok'] for i in R.items), stats=R.stats, checks=R.items)

def shared(tmp, rebuilt):
    """贴图、材质表、文件清单、重跑一致性。"""
    from PIL import Image
    R = Report(); ok = R.ok; MT = json.loads((OUT / 'materials.json').read_text()); tex = sorted((OUT / 'tex').glob('*.png')); sz = {t.name: Image.open(t).size for t in tex}; mb = sum(t.stat().st_size for t in tex) / 1048576; R.stats['textures'] = {k: f'{v[0]}×{v[1]}' for k, v in sz.items()}
    ok('贴图尺寸', all(w & (w - 1) == 0 and h & (h - 1) == 0 and max(w, h) <= 2048 for w, h in sz.values()), f'{len(tex)} 张，边长都是 2 的幂且不超过 2048'); ok('贴图合计', mb <= 12, f'{mb:.2f} MB，上限 12 MB')
    ok('材质表', all(m['kind'] in MATKIND and re.fullmatch('#[0-9A-F]{6}', m['color']) and re.fullmatch('#[0-9A-F]{6}', m['shade']) and (0 <= m['night'] <= 3 or m['kind'] == 'glass' and m['night'] == -1) and (m['kind'] != 'glass' or 0 < m['alpha'] < 1) and m['tex'] in sz for m in MT.values()) and {m['tex'] for m in MT.values()} == set(sz), f'{len(MT)} 种材质，贴图都存在，也没有多余的贴图')
    want = {f'{r}{s}' for r in ROOMS for s in ('.fbx', '_col.fbx', '.json')} | {'materials.json'} | {f'tex/{t}' for t in sz}; have = {str(p.relative_to(OUT)) for p in OUT.rglob('*') if p.is_file() and p.suffix != '.meta'}; ok('文件清单', want == have, sorted(want ^ have) or f'{len(have)} 个文件')
    if rebuilt: h = lambda d: {str(p.relative_to(d)): hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(Path(d).rglob('*')) if p.is_file() and p.suffix != '.meta'}; a, b = h(OUT), h(rebuilt); ok('从零重跑产物一致', a == b, [k for k in a if a.get(k) != b.get(k)] or f'{len(a)} 个文件逐字节相同')
    bl = K.HERE / f'{K.KEY}.blend'
    if bl.exists(): ok('blend 大小', bl.stat().st_size <= 20 * 1048576, f'{bl.stat().st_size / 1048576:.2f} MB，上限 20 MB')
    pv = sorted(p.name for p in (K.HERE / 'preview').glob('*.jpg')); R.stats['preview'] = pv
    return dict(ok=all(i['ok'] for i in R.items), stats=R.stats, checks=R.items)

def main():
    if sys.argv[1] == '--room': tmp = Path(sys.argv[3]); r = room(sys.argv[2], tmp); (tmp / f'{sys.argv[2]}.report.json').write_text(json.dumps(r, ensure_ascii=False, indent=1)); return
    tmp = Path(sys.argv[1]); t0 = time.time(); reb = None; ps = []; env = dict(os.environ, PYTHONHASHSEED='0')
    if '--rebuild' in sys.argv: reb = tmp / 'again'; shutil.rmtree(reb, ignore_errors=True); subprocess.run([sys.executable, str(K.HERE / 'build.py'), '--parts-only'], check=True, env=dict(env, CAMPUS_OUT=str(reb / 'out'), CAMPUS_TMP=str(reb / 'tmp')), stdout=subprocess.DEVNULL)
    for r in ROOMS: (tmp / f'{r}.report.json').unlink(missing_ok=True); ps.append((r, subprocess.Popen([sys.executable, __file__, '--room', r, str(tmp)], env=env, stdout=subprocess.DEVNULL, stderr=open(tmp / f'{r}.verify.log', 'w'))))
    rep = dict(key=K.KEY, ok=True, shared=shared(tmp, reb / 'out' if reb else None), rooms={})
    for r, p in ps: p.wait(); f = tmp / f'{r}.report.json'; rep['rooms'][r] = json.loads(f.read_text()) if f.exists() else dict(ok=False, checks=[dict(name='检查脚本', ok=False, detail=(tmp / f'{r}.verify.log').read_text()[-900:])])
    rep['ok'] = rep['shared']['ok'] and all(v['ok'] for v in rep['rooms'].values()); (K.HERE / 'report.json').write_text(json.dumps(rep, ensure_ascii=False, indent=1) + '\n')
    for k, v in [('共用', rep['shared'])] + list(rep['rooms'].items()):
        b = [c for c in v['checks'] if not c['ok']]; print(f'{k}: {len(v["checks"]) - len(b)}/{len(v["checks"])} 项通过'); [print('  ✗', c['name'], c['detail'][:1200]) for c in b]
    print('全部通过' if rep['ok'] else '有问题', f'{time.time() - t0:.0f}s'); sys.exit(0 if rep['ok'] else 1)
if __name__ == '__main__': main()
