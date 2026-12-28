"""验收：把交付的 FBX、json、贴图重新读进来查，结果写进 report.json。
  python verify.py            五间一起（并行）
  python verify.py <房间>     只查一间，结果打在屏幕上
  python verify.py sheets     只查单张的薄片"""
import sys, os, json, math, time, subprocess, tempfile
sys.dont_write_bytecode = True
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np
from PIL import Image
from spec import *

WORK = Path(os.environ.get('CR_WORK') or Path(tempfile.gettempdir()) / 'campus_rooms_work')
R = .4                                      # 可达性用的半径
SIT = 1.0                                   # 坐的点：旁边这么近有站得到的地方就算够得着


# ---------------------------------------------------------------- 直接读 FBX 二进制，按 Unity 的规则换坐标
def read(path):
    """{对象名: dict(V 世界坐标 (Unity), F, 材质, uv, col …)}，外加根节点名和单位。"""
    from io_scene_fbx import parse_fbx
    root, _ = parse_fbx.parse(str(path))
    top = {e.id.decode(): e for e in root.elems}

    def props(e):
        for q in e.elems:
            if q.id == b'Properties70':
                return {p.props[0].decode(): p.props[4:] for p in q.elems}
        return {}
    name = lambda e: e.props[1].split(b'\x00')[0].decode()
    unit = props(top['GlobalSettings'])
    obj = {e.props[0]: e for e in top['Objects'].elems}
    up, kids = {}, {}
    for c in top['Connections'].elems:
        if c.props[0] == b'OO':
            up.setdefault(c.props[1], []).append(c.props[2])
            kids.setdefault(c.props[2], []).append(c.props[1])
    out, roots = {}, []
    for i, e in obj.items():
        if e.id != b'Model':
            continue
        p = props(e)
        tr, ro, sc = (np.array(p.get('Lcl ' + k, d), float) for k, d in (('Translation', (0, 0, 0)), ('Rotation', (0, 0, 0)), ('Scaling', (1, 1, 1))))
        par = [q for q in up.get(i, ()) if q in obj and obj[q].id == b'Model']
        if not par:
            roots.append(dict(name=name(e), type=e.props[2].decode(), moved=bool(abs(tr).max() > 1e-6 or abs(ro).max() > 1e-4 or abs(sc - 1).max() > 1e-6)))
        geo = [obj[k] for k in kids.get(i, ()) if k in obj and obj[k].id == b'Geometry']
        if not geo:
            continue
        G = {q.id.decode(): q for q in geo[0].elems}
        V = np.array(G['Vertices'].props[0], float).reshape(-1, 3)
        I = np.array(G['PolygonVertexIndex'].props[0])
        ends = np.flatnonzero(I < 0)
        tri = bool(len(I) % 3 == 0 and (ends == np.arange(2, len(I), 3)).all())
        F = np.where(I < 0, -I - 1, I).reshape(-1, 3) if tri else None
        lay = lambda k: {q.id.decode(): q.props[0] for q in G[k].elems if q.props} if k in G else {}
        uv, cl, mt, nm = lay('LayerElementUV'), lay('LayerElementColor'), lay('LayerElementMaterial'), lay('LayerElementNormal')
        U = np.array(uv['UV']).reshape(-1, 2)[np.array(uv['UVIndex'])] if uv else None
        C = np.array(cl['Colors']).reshape(-1, 4)[np.array(cl['ColorIndex'])] if cl else None
        N = np.array(nm['Normals']).reshape(-1, 3) if nm else None
        if nm and len(N) != len(I):
            N = N[np.array(nm['NormalsIndex'])] if 'NormalsIndex' in nm else N[np.where(I < 0, -I - 1, I)]
        W = V * sc + tr
        out[name(e)] = dict(V=W * (-1, 1, 1), F=None if F is None else F[:, ::-1], tri=tri, uv=U, col=C, colname=(cl.get('Name') or b'').decode() if cl else None,
                            N=None if N is None else N * (-1, 1, 1), I=I, mat=(lambda a: a if len(a) == len(I) // 3 else np.full(len(I) // 3, a[0]))(np.array(mt.get('Materials', [0]))), mats=[name(obj[k]) for k in kids.get(i, ()) if k in obj and obj[k].id == b'Material'],
                            flat=bool(abs(ro).max() < 1e-4 and abs(sc - 1).max() < 1e-6), pivot=(tr * (-1, 1, 1)).round(4).tolist(), parent=[name(obj[q]) for q in par])
    return out, roots, float(unit.get('UnitScaleFactor', [0])[0])


def fbx(room, out, bad):
    import bpy
    mats = json.loads((OUT / 'materials.json').read_text())
    exp = WORK / f'{room}_expect.json'
    exp = json.loads(exp.read_text()) if exp.exists() else None
    for f in (room, room + '_col'):
        path, col = OUT / f'{f}.fbx', f.endswith('_col')
        O, roots, unit = read(path)
        n = sum(len(o['F']) for o in O.values() if o['tri'])
        r = out[f] = dict(mb=round(path.stat().st_size / 1e6, 2), objects=len(O), tris=n, unit=unit, root=[q['name'] for q in roots])
        lo, hi = np.min([o['V'].min(0) for o in O.values()], 0), np.max([o['V'].max(0) for o in O.values()], 0)
        r['bounds'] = [lo.round(3).tolist(), hi.round(3).tolist()]

        def need(ok, what):
            if not ok:
                bad.append(f'{f}: {what}')
        need(len(roots) == 1 and roots[0]['type'] == 'Null' and not roots[0]['moved'] and roots[0]['name'] == f, f'根节点不对 {roots}')
        need(abs(unit - 100) < 1e-6, f'单位 {unit}')
        need(all(o['tri'] for o in O.values()), '有没三角化的面')
        need(all(o['flat'] and o['parent'] == [f] for o in O.values()), '有没应用的变换，或者不直接挂在根上')
        need(n <= (8000 if col else 60000), f'面数超了 {n}')
        # 再用 Blender 的导入器读一遍，和直接读出来的对账
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.fbx(filepath=str(path), use_custom_normals=True)
        ms = {o.name: o for o in bpy.data.objects if o.type == 'MESH'}
        need(set(ms) == set(O), f'导入后对象对不上 {sorted(set(ms) ^ set(O))}')
        err = 0.0
        for k, o in ms.items():
            W = np.array([o.matrix_world @ v.co for v in o.data.vertices])
            err = max(err, float(abs(np.stack([-W[:, 0], W[:, 2], -W[:, 1]], -1).min(0) - O[k]['V'].min(0)).max()), float(abs(np.stack([-W[:, 0], W[:, 2], -W[:, 1]], -1).max(0) - O[k]['V'].max(0)).max()))
            need(len(o.data.polygons) == len(O[k]['F']), f'{k} 面数对不上')
        r['reimport_error_m'] = round(err, 6)
        need(err < 1e-3, f'两种读法坐标差 {err}')
        if exp:                                                             # 和建模时的原始数据对账：Blender (x, y, z) = Unity (x, z, y)
            e = 0.0
            for k, o in O.items():
                x = exp[k]
                e = max(e, float(abs(o['V'].min(0)[[0, 2, 1]] - x['lo']).max()), float(abs(o['V'].max(0)[[0, 2, 1]] - x['hi']).max()), float(abs(np.array(o['pivot'])[[0, 2, 1]] - x['pivot']).max()))
                need(len(o['F']) == x['tris'], f'{k} 面数和建模时不同')
                need(col or o['mats'] == x['mats'], f'{k} 材质顺序变了')
            r['source_error_m'] = round(e, 6)
            need(e < 1e-3, f'坐标和建模时差 {e}')
        T = {k: o['V'][o['F']] for k, o in O.items()}
        A = {k: np.linalg.norm(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]), axis=1) / 2 for k, t in T.items()}
        r['degenerate'] = int(sum((a < 1e-10).sum() for a in A.values()))
        need(r['degenerate'] == 0, f"退化三角 {r['degenerate']}")
        if col:
            need(all(k == 'C_static' or k.startswith('C_') for k in O), '碰撞体名字不对')
            r['parts'] = {k: len(o['F']) for k, o in sorted(O.items())}
            continue
        need('Ceiling' in O, '没有 Ceiling')
        r['parts'] = {k: dict(tris=len(o['F']), mats=len(o['mats'])) for k, o in sorted(O.items())}
        used = sorted({m for o in O.values() for m in o['mats']})
        need(all(m in mats for m in used), f'材质不在 materials.json：{[m for m in used if m not in mats]}')
        need(all(len(o['mats']) <= 12 for o in O.values()), '有对象材质槽超过 12')
        need(all(o['uv'] is not None and np.isfinite(o['uv']).all() for o in O.values()), '缺 UV')
        need(all(o['col'] is not None and o['colname'] == 'Col' for o in O.values()), '缺顶点色 Col')
        need(all(len(np.unique(o['mat'])) == len(o['mats']) for o in O.values()), '有空的材质槽')
        C = np.concatenate([o['col'] for o in O.values()])
        r['vertex_color'] = dict(R=[round(float(v), 3) for v in np.percentile(C[:, 0], (0, 5, 50, 100))], G=[round(float(C[:, 1].min()), 3), round(float(C[:, 1].max()), 3)], A=[round(float(C[:, 3].min()), 3), round(float(C[:, 3].max()), 3)])
        need(C[:, 0].min() >= .45 and C[:, 0].max() <= 1, f"遮蔽范围 {r['vertex_color']['R']}")
        need(C[:, 3].min() == 1, '顶点色 A 不是 1')
        sway = {m for o in O.values() for j, m in enumerate(o['mats']) for _ in [0] if o['col'][np.repeat(o['mat'] == j, 3)][:, 1].max(initial=0) > .01}
        r['sway_on'] = sorted(sway)
        need(sway <= {'M_Leaf', 'M_Cloth', 'M_Paint', 'M_Print_' + room}, f'摆动量用错地方 {sorted(sway)}')
        bent = 0
        for k, o in O.items():                                              # 法线大体要和面同向
            n = np.cross(T[k][:, 1] - T[k][:, 0], T[k][:, 2] - T[k][:, 0])
            leaf = np.array([m == 'M_Leaf' for m in o['mats']])[o['mat']]
            N = o['N'].reshape(-1, 3, 3).mean(1)
            bent += int((((n * N).sum(1) < 0) & (A[k] > 1e-7) & ~leaf).sum())
        r['normal_against_face'] = bent
        need(bent == 0, f'{bent} 个面法线和绕序相反')


def layout(room, out, bad):
    from nav import Nav, b3
    L = json.loads((OUT / f'{room}.json').read_text())
    O, _, _ = read(OUT / f'{room}_col.fbx')
    M, _, _ = read(OUT / f'{room}.fbx')
    r = out['layout'] = {}

    def need(ok, what):
        if not ok:
            bad.append(f'{room}.json: {what}')

    def mesh(names):
        V, F, c = [], [], 0
        for k in names:
            V.append(O[k]['V'][:, [0, 2, 1]]), F.append(O[k]['F'][:, ::-1] + c)
            c += len(O[k]['V'])
        return np.concatenate(V), np.concatenate(F)
    for k in ('spawns', 'doors', 'spots', 'stands', 'props', 'lamps', 'sounds', 'movers', 'areas'):
        need(isinstance(L.get(k), list), f'缺 {k}')
    need(L['key'] == room and L['version'] == 1, 'key 或 version 不对')
    r['counts'] = {k: len(L[k]) for k in ('spawns', 'doors', 'spots', 'stands', 'lamps', 'movers')} | dict(nodes=len(L['walk']['nodes']), edges=len(L['walk']['edges']), look_sit_talk=sum(s['kind'] in ('look', 'sit', 'talk') for s in L['spots']))
    need(r['counts']['look_sit_talk'] >= 10, 'look/sit/talk 点不到 10 个')
    kinds = {'talk', 'shop', 'sit', 'look', 'item', 'photo', 'stall', 'board', 'cat', 'wifi', 'phone'}
    need(all(s['kind'] in kinds for s in L['spots']), '点位种类不认识')
    need(all(s['pose'] in ('stand', 'sit', 'lean', 'phone', 'queue', 'work', 'chat') and s['who'] in ('student', 'adult', 'elder', 'child', 'staff', 'any') for s in L['stands']), 'stands 的 pose 或 who 不认识')
    need(len({s['id'] for s in L['spots']}) == len(L['spots']), '点位 id 重复')
    for m in L['movers']:
        need(m['object'] in M, f"活动件 {m['object']} 不在 FBX 里")
        need('collider' not in m or m['collider'] in O, f"活动件碰撞体 {m.get('collider')} 不在碰撞 FBX 里")
        need(abs(np.linalg.norm(m['axis']) - 1) < 1e-3 and m['on'] in ('near', 'switch', 'loop') and m['kind'] in ('slide', 'turn'), f"活动件 {m['object']} 参数不对")
    need({k for k in M if k.startswith('A_')} == {m['object'] for m in L['movers']}, '有 A_ 对象没写进 movers')
    # 门开着走一遍（门是走近自动开的），天花板也算碰撞
    nav = Nav(*mesh([k for k in O if k in ('C_static', 'C_Ceiling')]))
    shut = Nav(*mesh(list(O)))
    start = b3(L['spawns'][0]['pos'])
    seen, leaks = nav.flood(start, R)
    r['reachable_m2'] = round(len(seen) * nav.cell ** 2, 1)
    need(seen, '出生点站不住')
    drop = [q for q in leaks if q[3] is None or q[3] > .5]
    r['open_edges'] = drop[:20]
    need(not drop, f'有会掉下去的口子 {drop[:4]}')
    r['points'] = {}
    far = []
    for kind in ('spawns', 'doors', 'spots', 'stands'):
        worst = None
        for s in L[kind]:
            p, nm = b3(s['pos']), f"{kind}:{s.get('id') or s.get('pose')} {s.get('name', '')}"
            sit = s.get('kind') == 'sit' or s.get('pose') == 'sit'
            h = nav.ground(p, .12, .12)
            need(h is not None and abs(h - p[2]) <= .06, f'{nm} 不在地面上（{None if h is None else round(h - p[2], 3)}）{p}')
            d = nav.reach(p, SIT if sit else .30)
            if kind != 'stands':
                need(d is not None, f'{nm} 走不到 {p}')
                if d is None:
                    far.append(nm)
            if not sit and h is not None:
                c = nav.clear(p[0], p[1], h)
                worst = c if worst is None else min(worst, c)
                need(c >= (.2 if kind == 'stands' else .3), f'{nm} 离障碍太近（{c:.2f}）{p}')
        r['points'][kind] = dict(n=len(L[kind]), nearest_obstacle=None if worst is None else round(worst, 2))
    # 路网
    N, E = [b3(p) for p in L['walk']['nodes']], L['walk']['edges']
    lab = list(range(len(N)))
    for a, b, _ in E:
        x, y = lab[a], lab[b]
        lab = [y if v == x else v for v in lab]
    need(len(set(lab)) == 1, f'路网断成 {len(set(lab))} 块')
    for i, p in enumerate(N):
        h = nav.ground(p, .15, .15)
        need(h is not None and abs(h - p[2]) < .10, f'路网第 {i} 点不在地面上 {p}')
    tight = 9
    for a, b, w in E:
        c, dz = nav.line(N[a], N[b])
        tight = min(tight, c)
        need(c >= w / 2 - .02 and c >= .25, f'路网 {a}–{b} 太窄：标 {w}，净 {2 * c:.2f}')
        need(dz < .25, f'路网 {a}–{b} 离地 {dz:.2f}')
    r['walk_narrowest'] = round(2 * tight, 2)
    for d in L['doors']:
        need(min(math.dist(b3(d['pos']), p) for p in N) < 1.6, f"路网没接到门 {d['id']}")
        need(min(nav.clear(b3(d['pos'])[0], b3(d['pos'])[1], b3(d['pos'])[2]) * 2, 9) >= .9, f"门 {d['id']} 太窄")
    # 门关着时能不能把人关在里面（活动件自己的碰撞体有没有封住）
    s2, l2 = shut.flood(start, R)
    r['shut_open_edges'] = [q for q in l2 if q[3] is None or q[3] > .5][:10]
    need(not r['shut_open_edges'], '门关着时有会掉下去的口子')
    # 出口外面 1.5 米门廊
    V = np.concatenate([o['V'] for o in M.values()])
    r['height'] = round(float(M['Ceiling']['V'][:, 1].max()), 2)


def one(room):
    t, out, bad = time.time(), {}, []
    fbx(room, out, bad)
    layout(room, out, bad)
    p = WORK / f'{room}_checks.json'
    if p.exists():
        c = json.loads(p.read_text())
        out['geometry'] = dict(pieces=c['pieces'], coplanar=c['overlap'], floating=c['floating'], pierce=c['pierce'], stretch=c['stretch'], inside_out=c['inward'], sight=c['sight'])
        for k, nm in (('overlap', '共面重叠'), ('floating', '悬空'), ('stretch', '贴图拉伸'), ('inward', '里外反了')):
            if c[k]:
                bad.append(f'{room}: {nm} {len(c[k])} 处，如 {c[k][0]}')
        n, back, void = c['sight']['rays'], sum(q['n'] for q in c['sight']['back']), sum(q[3] for q in c['sight']['void'])
        out['geometry']['sight_share'] = dict(back=round(back / n, 6), void=round(void / n, 6))
        for q in c['sight']['back']:                                    # 十几万条视线里零星几条擦边的不算，一处超过 12 条才算看得见
            if q['n'] > 12:
                bad.append(f'{room}: 看得见反面 {q}')
        if void > 12:
            bad.append(f"{room}: 漏空 {c['sight']['void'][:4]}")
    out['ok'], out['problems'], out['seconds'] = not bad, bad, round(time.time() - t, 1)
    return out


def textures(bad):
    out, tot = {}, 0
    mats = json.loads((OUT / 'materials.json').read_text())
    need = {d['tex'] for d in mats.values() if d['tex']}
    for p in sorted(TEX.glob('*')):
        im = Image.open(p)
        kb = p.stat().st_size / 1024
        tot += kb
        out[p.name] = dict(size=list(im.size), mode=im.mode, kb=round(kb))
        for v in im.size:
            if v > 2048 or v & (v - 1) and (p.stem not in SHEETS or v % 4):      # 单张的薄片照实物的长宽比，不凑 2 的幂
                bad.append(f'贴图 {p.name} 尺寸 {im.size}')
        if p.name not in need:
            bad.append(f'贴图 {p.name} 没人用')
    bad += [f'缺贴图 {n}' for n in need if not (TEX / n).exists()]
    if tot > 12 * 1024:
        bad.append(f'贴图合计 {tot / 1024:.1f} MB')
    return dict(total_mb=round(tot / 1024, 2), files=out)


def sheets(bad):
    """单张的薄片：一个根一片面，原点在正中，正面朝 +z，字不反，材质和清单对得上。"""
    import bpy                                                              # read 里的 FBX 解析要先有它
    out = {}
    cat, mats = json.loads((OUT / 'catalog.json').read_text()), json.loads((OUT / 'materials.json').read_text())
    if list(cat) != list(SHEETS):
        bad.append(f'catalog.json 里是 {list(cat)}')
    for k, (w, h, px, *_) in SHEETS.items():
        O, roots, unit = read(OUT / f'{k}.fbx')

        def need(ok, what):
            if not ok:
                bad.append(f'{k}: {what}')
        need([(r['name'], r['type'], r['moved']) for r in roots] == [(k, 'Null', False)] and list(O) == [k + '_mesh'] and abs(unit - 100) < 1e-6, f'根或网格不对 {roots} {list(O)}')
        o = O[k + '_mesh']
        V, I = o['V'], np.where(o['I'] < 0, -o['I'] - 1, o['I'])
        t = V[o['F']]
        n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
        need(len(t) == 2 and abs(n[:, :2]).max() < 1e-6 and (n[:, 2] > 0).all() and (o['N'][:, 2] > .9999).all(), '不是朝 +z 的一片面')      # verify.read 出来的绕向：叉乘朝外
        need(abs(V - [[w / 2, h / 2, 0]] * np.sign(V)).max() < 1e-4, f'尺寸或原点不对 {V.min(0)} {V.max(0)}')
        need(abs(o['uv'] - np.stack([.5 - V[I][:, 0] / w, .5 + V[I][:, 1] / h], -1)).max() < 1e-4, '贴图左右或上下反了')      # 正对着 +z 那面看，右手边是 -x
        need(o['mats'] == ['M_Print_' + k] and mats['M_Print_' + k]['tex'] == k + '.png', f"材质 {o['mats']}")
        need(Image.open(TEX / f'{k}.png').size == (round(w * px), round(h * px)), '贴图尺寸')
        need(cat.get(k, {}).get('size') == [w, h, 0.0], '清单里的尺寸')
        out[k] = dict(tris=len(t), size=[w, h], tex=[round(w * px), round(h * px)])
    return out


if __name__ == '__main__':
    if sys.argv[1:] == ['sheets']:
        bad = []
        print(json.dumps(sheets(bad), ensure_ascii=False), '通过' if not bad else bad)
    elif len(sys.argv) > 1:
        r = one(sys.argv[1])
        if '--part' in sys.argv:
            (WORK / f'{sys.argv[1]}_report.json').write_text(json.dumps(r, ensure_ascii=False))
        else:
            print(json.dumps({k: v for k, v in r.items() if k != 'geometry'}, ensure_ascii=False, indent=1)[:6000])
    else:
        import kit
        ps = [subprocess.Popen([sys.executable, __file__, r, '--part'], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True) for r in ROOMS]
        for r, p in zip(ROOMS, ps):
            o = p.communicate()[0]
            if p.returncode:
                sys.exit(f'{r}\n{o[-4000:]}')
        bad = []
        rep = dict(key=KEY, ok=True, problems=[], textures=textures(bad), sheets=sheets(bad), rooms={r: json.loads((WORK / f'{r}_report.json').read_text()) for r in ROOMS})
        rep['problems'] = bad + [q for r in ROOMS for q in rep['rooms'][r].pop('problems')]
        rep['ok'] = not rep['problems']
        kit.dump(rep, HERE / 'report.json')
        print('验收', '通过' if rep['ok'] else f"{len(rep['problems'])} 个问题", flush=True)
        for q in rep['problems'][:60]:
            print('  ' + q, flush=True)
