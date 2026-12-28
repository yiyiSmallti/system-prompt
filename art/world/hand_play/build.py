#!/usr/bin/env python3
"""手里拿着玩的：乐器、运动、小玩意和路人的手机。一条命令从零重建。

    export SP_PROP_KIT=…/quest_items/art SP_SETS=…/sets      # 不设就用旁边的 quest_items 和游戏的 Resources/World
    python build.py                                          # 图集、FBX、目录、预览、重新导入检查
    python build.py --only mic_hand,drumstick --work /tmp/x  # 只做几件，写到别处

画图集、建模、AO、导出、软光栅都用 quest_items 那套工具，这里只管自己的图集、材质名、拿法和检查。
"""
import argparse
import json
import os
import sys
from pathlib import Path

if os.environ.get('PYTHONHASHSEED') != '0':          # FBX 里的编号从字符串哈希来，种子固定，重跑才逐字节一致
    os.execve(sys.executable, [sys.executable] + sys.argv, dict(os.environ, PYTHONHASHSEED='0'))
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
KIT = Path(os.environ.get('SP_PROP_KIT') or HERE.parent / 'quest_items')
sys.path[:0] = [str(HERE), str(KIT)]
import numpy as np
from PIL import Image

KEY = 'hand_play'
SETS = os.environ.get('SP_SETS')
OUT = Path(SETS) / KEY if SETS else None
TINT = {'乐器': ('#FFF1F5', '#E8547C'), '运动': ('#EBFAF1', '#2F9163'), '玩的': ('#FFF5E4', '#C9731F'), '手机': ('#EEF7FF', '#3A78C8')}
name = lambda m: m.replace('_Qi_', '_Hp_')           # 内存里沿用 M_Qi_（软光栅认它），写出去换成自己的名字
unity = lambda p: [round(float(v), 4) + 0. for v in (-p[0], p[2], -p[1])]


def textures(tex):
    """两张图集：hp_paint 放调色板、材质块和印花，hp_glow 放发光的。位置的记法同 paint.build，paint.Atlas 能直接查。"""
    import paint
    d, p = dict(pages={}, regs={}, cells={}, glows={}), paint.PAD
    tex.mkdir(parents=True, exist_ok=True)
    for f, side, pages, first, key, cells in (('hp_paint.png', 1024, ('paint', 'print'), '_palette', 'cells', [(c[0], [c[2]]) for c in paint.cells()]),
                                              ('hp_glow.png', 512, ('glow',), '_glows', 'glows', [(c, []) for c in paint.GLOW])):
        R = {n: r for n, r in paint.REG.items() if r['page'] in pages}
        pos = paint.pack([(n, r['w'], r['h']) for n, r in R.items()], side, side)
        if not pos:
            raise SystemExit(f'{f} 放不下了')
        A = np.full((side, side, 3), 200, np.uint8)
        for n, (x, y) in pos.items():
            w, h = R[n]['w'], R[n]['h']
            A[y - p:y + h + p, x - p:x + w + p] = np.pad(paint.draw(n), ((p, p), (p, p), (0, 0)), 'edge')
            d['regs'][n] = [R[n]['page'], x, y, w, h]
        Image.fromarray(A).save(tex / f, optimize=True)
        d['pages'].update({g: [f, side, side] for g in pages})
        for i, (c, more) in enumerate(cells):
            x, y = pos[first][0] + i % paint.CN * paint.CW, pos[first][1] + i // paint.CN * paint.CH
            d[key][c] = [(x + paint.CW / 2) / side, 1 - (y + paint.CH) / side, paint.CH / side] + more
    mats = paint.materials(dict(pages=dict.fromkeys(('paint', 'print'))))
    for m in mats.values():
        if 'tex' in m:
            m['tex'] = 'hp_glow.png' if 'glow' in m['tex'] else 'hp_paint.png'
    return paint.Atlas(d), mats


def make(it, atlas, mats, bmats, out):
    """建模、烘 AO、导出一件。返回网格和目录项。"""
    import bpy
    import kit
    r = it['fn']()
    r = r if isinstance(r, dict) else {it['id'] + '_mesh': (r, (0, 0, 0))}      # 会动的件单独成物体：名字 -> (部件, 转轴)
    ms = [kit.assemble(g, atlas) for g, _ in r.values()]
    M = [m.M for m in ms]
    for m in ms:          # ao=0 的（贴花、线）自己不变暗，也不往底下投暗斑
        m.M = ['' if k == 0 else x for k, x in zip(m.aok, m.M)]
    kit.bake(ms, {''} | {n for n, m in mats.items() if m['kind'] in ('glass', 'lamp')}, gnd=False)
    for m, x in zip(ms, M):
        m.M = x
    root = bpy.data.objects.new(it['id'], None)
    bpy.context.scene.collection.objects.link(root)
    obs = [kit.to_object(m, n, bmats, o) for m, (n, (_, o)) in zip(ms, r.items())]
    for o in obs:
        o.parent = root
    kit.export_fbx(out / (it['id'] + '.fbx'), root, obs)
    P = np.vstack([m.P for m in ms])
    lo, hi = P.min(0), P.max(0)
    for o in obs + [root]:
        bpy.data.objects.remove(o)
    cat = dict(name=it['zh'], size=[round(float(v), 4) for v in (hi - lo)[[0, 2, 1]]], center=unity((lo + hi) / 2), collider='none', sits=[], lamps=[],
               tris=sum(len(m.I) for m in ms), hold=it['hold'])
    return dict(id=it['id'], names=list(r), meshes=ms, lo=lo, hi=hi, mats=sorted({x for m in ms for x in m.M}), cat=cat)


def shot(it, info, lib, W, H, yaw=None, pitch=None, roll=None, frac=None, line=1.):
    """画一件，浅底不带地面，两段平涂同游戏。"""
    import kit
    import raster
    T = raster.Tris(info['meshes'], lib)
    A = np.eye(3)
    for ax, deg in it['pose']:
        A = kit.rotm(ax, deg) @ A
    T.P, T.N = T.P @ A.T, T.N @ A.T
    V = T.P.reshape(-1, 3)
    c = (V.min(0) + V.max(0)) / 2
    v = lambda a, k: it[k] if a is None else a
    cam = raster.Cam(c, np.linalg.norm(V - c, axis=1).max() * 9, v(yaw, 'yaw'), v(pitch, 'pitch'), 15, v(roll, 'roll'))
    cam.fit(V, v(frac, 'frac'), W, H)
    return raster.to_img(raster.render(T, lib, cam, W, H, ss=3, mode='game', sun=(-.62, -.75, .95), line=line, inner=.8, glow=.35))


def previews(ids, items, infos, lib, pre):
    """目录图：一件一格，写名字、面数、尺寸。另一张四面看。"""
    import finish
    from PIL import ImageDraw
    from paint import font
    pre.mkdir(parents=True, exist_ok=True)
    finish.TINT = TINT
    L = [(items[i]['group'], i) for i in ids]

    def card(im, d, zh, i, x, y):
        c = infos[i]['cat']
        a = shot(items[i], infos[i], lib, 400, 400)
        im.paste(a, (x, y), a)
        d.text((x + 16, y + 424), c['name'], fill=finish.INK, font=font('sb', 25), anchor='lm')
        d.text((x + 384, y + 424), f"{c['tris']} 面", fill=TINT[zh][1], font=font('sb', 19), anchor='rm')
        d.text((x + 16, y + 455), i, fill=finish.SUB, font=font('sr', 18), anchor='lm')
        d.text((x + 384, y + 455), '×'.join(f'{v * 100:.0f}' if v >= .1 else f'{v * 100:.1f}' for v in c['size']) + ' cm', fill=finish.SUB, font=font('sr', 17), anchor='rm')
    finish._cards(L, (400, 400), 76, min(6, len(L)), card, '手里拿着玩的 · 模型目录', '两段平涂 × 顶点色 AO，和游戏里同一套着色；尺寸为 宽×高×深', pre / 'catalog.jpg', 91)

    def round_(im, d, zh, i, x, y):
        for k, (yaw, pitch) in enumerate(((0, 6), (180, 6), (78, 6), (24, 64))):
            a = shot(items[i], infos[i], lib, 300, 300, yaw, pitch)
            im.paste(a, (x + k % 2 * 300, y + k // 2 * 300), a)
        d.text((x + 300, y + 616), i, fill=finish.INK, font=font('sb', 20), anchor='mm')
    finish._cards(L, (600, 600), 36, min(4, len(L)), round_, '四面看', '正面、背面、左侧、俯看：查反面、穿帮和贴图', pre / 'round.jpg', 88)


def check(i, info, out, known):
    """重新导入一件，和建模时的数组比；再查反面、自交、共面和悬空。"""
    import bpy
    import finish
    import kit
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=str(out / (i + '.fbx')))
    obs = {o.name: o for o in bpy.data.objects}
    if set(obs) != {i, *info['names']}:
        return [f'物体 {sorted(obs)}']
    bad, root = [], obs[i]
    if root.type != 'EMPTY' or root.parent or root.matrix_world.translation.length > 1e-6:
        bad.append('根不是原点上的空物体')
    for n, (_, d) in finish._lcl(out / (i + '.fbx')).items():
        if any(abs(v - q) > 1e-4 for k, q in (('Rotation', 0), ('Scaling', 1), ('Translation', 0)) if (k, n[:2]) != ('Translation', 'A_') for v in d.get(k, [q])):
            bad.append(f'{n} 的变换没应用 {d}')
    tris, V = 0, []
    for n, m in zip(info['names'], info['meshes']):
        o = obs[n]
        W, me = np.array(o.matrix_world), o.data
        P = np.array([v.co[:] for v in me.vertices]) @ W[:3, :3].T + W[:3, 3]
        V.append(P)
        tris += len(me.polygons)
        if o.parent != root or P.shape != m.P.shape or np.abs(P - m.P).max() > 2e-5:
            bad.append(n + ' 没挂在根下，或者坐标变了')
        if {s.name for s in me.materials} - set(known):
            bad.append(f'{n} 有表里没有的材质')
        if [u.name for u in me.uv_layers] != ['UVMap'] or [c.name for c in me.color_attributes] != ['Col']:
            bad.append(n + ' 贴图坐标或顶点色不对')
    V = np.vstack(V)
    if np.abs((V.max(0) - V.min(0))[[0, 2, 1]] - info['cat']['size']).max() > 2e-4:
        bad.append('尺寸和目录对不上')
    if tris != info['cat']['tris'] or not 300 <= tris <= 3000:
        bad.append(f'面数 {tris}')
    whole = kit.Mesh()
    ms = info['meshes']
    whole.P, whole.I = np.vstack([m.P for m in ms]), np.vstack([m.I + sum(len(q.P) for q in ms[:k]) for k, m in enumerate(ms)])
    whole.pid, whole.M = np.concatenate([m.pid + 500 * k for k, m in enumerate(ms)]), sum([list(m.M) for m in ms], [])
    b, st = finish.geometry(i, dict(meshes=[whole]))
    if st.get('hidden'):
        print(f'  {i} 完全看不见的部件（号，面数）：{st["hidden"]}')
    return bad + b


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--only', default='')
    ap.add_argument('--work', default='', help='写到这个文件夹，不碰产物')
    a = ap.parse_args()
    base = Path(a.work) if a.work else OUT
    out = base / 'World' if base else HERE.parents[2] / 'game/Assets/SystemPrompt/Resources/World' / KEY
    pre = base / 'preview' if base else HERE / 'preview'
    import bpy
    import finish
    import items as mine
    import raster
    from parts import ITEMS
    bpy.ops.wm.read_factory_settings(use_empty=True)
    atlas, mats = textures(out / 'tex')
    lib = raster.Lib(mats, out / 'tex')
    bmats = {n: bpy.data.materials.new(name(n)) for n in mats}
    ids = [i for i in mine.LIST if not a.only or i in a.only.split(',')]
    infos = {}
    for i in ids:
        infos[i] = make(ITEMS[i], atlas, mats, bmats, out)
        print(f"{i:16s} {infos[i]['cat']['tris']:5d} 面  {infos[i]['cat']['size']}", flush=True)
    used = sorted({m for v in infos.values() for m in v['mats']})
    dump = lambda f, d: (out / f).write_text('{\n' + ',\n'.join(f'  {json.dumps(k)}: {json.dumps(v, ensure_ascii=False)}' for k, v in d.items()) + '\n}\n', 'utf8')
    dump('materials.json', {name(m): mats[m] for m in used})
    dump('catalog.json', {i: infos[i]['cat'] for i in ids})
    previews(ids, ITEMS, infos, lib, pre)
    finish.FLOAT, finish.KNOT = mine.FLOAT, mine.KNOT
    bad = [f'{i}：{b}' for i in ids for b in check(i, infos[i], out, {name(m) for m in used})]
    sys.exit('有问题：\n  ' + '\n  '.join(bad) if bad else print('检查通过'))


if __name__ == '__main__':
    main()
