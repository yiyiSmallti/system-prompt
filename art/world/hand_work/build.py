#!/usr/bin/env python3
"""店铺、神社、干活的家什、雨伞和怀表：33 件拿在手里的道具，一条命令从零重建图集、FBX、目录、预览，最后重新导入验收。

    export SP_PROP_KIT=<参照那套的源码> SP_SETS=<放成品的地方>      # 不写就用旁边的 quest_items 和游戏的 Resources/World
    python build.py                                             # 全部，约一分钟
    python build.py --only mug,kettle_drip --out /tmp/x         # 只做几件，写到别处看

建模、画图集、烘遮蔽、导出、验收都用参照那套（quest_items）的 kit、parts、paint、raster、finish。
"""
import argparse, copy, json, math, os, sys, time
from pathlib import Path

if __name__ == '__main__' and os.environ.get('PYTHONHASHSEED') != '0':      # 固定哈希种子，重跑逐字节一致
    os.environ.update(PYTHONHASHSEED='0', PYTHONDONTWRITEBYTECODE='1')
    os.execv(sys.executable, [sys.executable] + sys.argv)
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), os.environ.get('SP_PROP_KIT') or str(HERE.parent / 'quest_items')]
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import bpy
import kit, paint, raster
import items
from items import ITEMS

KEY = 'hand_work'
OUT = Path(os.environ.get('SP_SETS') or HERE.parents[2] / 'game/Assets/SystemPrompt/Resources/World') / KEY / 'World'
PAGES = dict(paint=1024, glow=512, print1=1024)
GLASS = dict(M_HW_Glass=('#CDE6F9', '#A9BCE8', .24, 0), M_HW_GlassViolet=('#D9C6FF', '#A893EA', .30, .8))
own = lambda m: m.replace('M_Qi_', 'M_HW_')          # 参照那套把材质名写死了，换成自己这组的


class Atlas(paint.Atlas):
    def cell(s, name, q):
        if name in GLASS:
            return np.stack([np.full(len(q), .5), q], 1), name
        uv, m = super().cell(name, q)
        return uv, own(m)

    def region(s, p, uv):
        uv, m = super().region(p, uv)
        return uv, own(m)


def draw_atlas(tex):
    """画两页图集：调色板和手绘块一页，发光的一页。"""
    tex.mkdir(parents=True, exist_ok=True)
    d = dict(pages={}, regs={}, cells={}, glows={})
    P, CW, CH = paint.PAD, paint.CW, paint.CH
    for g, W in PAGES.items():
        pos = paint.pack([(n, r['w'], r['h']) for n, r in paint.REG.items() if r['page'] == g], W, W)
        if not pos:
            raise SystemExit(f'{g} 这页图集放不下了')
        A = np.full((W, W, 3), 200, np.uint8)
        for n, (x, y) in pos.items():
            r = paint.REG[n]
            A[y - P:y + r['h'] + P, x - P:x + r['w'] + P] = np.pad(paint.draw(n), ((P, P), (P, P), (0, 0)), 'edge')
            d['regs'][n] = [g, x, y, r['w'], r['h']]
        Image.fromarray(A).save(tex / f'hw_{g}.png', optimize=True)
        d['pages'][g] = [f'hw_{g}.png', W, W]
        for k, (reg, L) in dict(paint=('_palette', items.CELLS), glow=('_glows', items.GLOWS)).items():
            if k == g:
                x0, y0 = pos[reg]
                for i, c in enumerate(L):
                    x, y = x0 + i % items.ROW * CW, y0 + i // items.ROW * CH
                    e = [(x + CW / 2) / W, 1 - (y + CH) / W, CH / W]
                    d['cells' if g == 'paint' else 'glows'][c[0]] = e + [c[2]] if g == 'paint' else e
    return Atlas(d)


def materials(atlas):
    M = {own(n): {k: v.replace('qi_', 'hw_') if k == 'tex' else v for k, v in m.items()} for n, m in paint.materials(atlas.d).items() if 'Glass' not in n and 'Cut' not in n}
    M['M_HW_Lining'] = {**M['M_HW_Print1'], 'shade': '#E4DDF4'}          # 伞里子：布透光，背光也不沉下去
    for n, (c, sh, a, night) in GLASS.items():
        M[n] = dict(kind='glass', color=c, shade=sh, night=night, alpha=a)
    return M


def unity(p):
    """Blender 坐标换成 Unity 坐标（正面 -Y 变成 +z）。"""
    return [round(float(v), 4) + 0. for v in (-p[0], p[2], -p[1])]


def make(it, atlas, mats, bmats, out):
    """做一件：建模、烘遮蔽、导出。原点就是手握的地方，不挪。"""
    m = kit.assemble(it['fn'](), atlas)
    kit.bake([m], {n for n, q in mats.items() if q['kind'] in ('glass', 'lamp')}, gnd=it['collider'] != 'none')      # 手里的东西底下没有地
    root = bpy.data.objects.new(it['id'], None)
    bpy.context.scene.collection.objects.link(root)
    ob = kit.to_object(m, it['id'] + '_mesh', bmats)
    ob.parent = root
    kit.export_fbx(out / (it['id'] + '.fbx'), root, [ob])
    for o in (ob, root):
        bpy.data.objects.remove(o)
    lo, hi = m.P.min(0), m.P.max(0)
    w, d, h = [round(float(v), 4) for v in hi - lo]
    cat = dict(size=[w, h, d], collider=it['collider'], sits=[], lamps=[dict(pos=unity(p), color=c, range=r) for p, c, r in it['lamps']], hold=it['hold'])
    return dict(id=it['id'], tris=len(m.I), lo=lo, hi=hi, mats=sorted(set(m.M)), meshes=[m], cat=cat)


# ---------------------------------------------------------------- 预览

INK, SUB, BG = '#343B68', '#7480A8', '#E9EDF5'
font = lambda n, bold=0: ImageFont.truetype(next(f for f in ('/System/Library/Fonts/Hiragino Sans GB.ttc', '/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc') if os.path.exists(f)), n, index=2 * bold)


def thumb(it, info, lib, W=400, ss=3, yaw=None, pitch=None, pose=None, frac=None):
    """一格：按 pose 摆好，底下铺一块地接影子。画法就是游戏里的两段平涂加描边。"""
    A = np.eye(3)
    for ax, deg in it['pose'] if pose is None else pose:
        A = kit.rotm(ax, deg) @ A
    V = info['meshes'][0].P @ A.T
    lo, hi = V.min(0), V.max(0)
    R, c = np.linalg.norm(hi - lo) / 2, (lo + hi) / 2
    yaw, pitch = it['yaw'] if yaw is None else yaw, it['pitch'] if pitch is None else pitch
    a = math.radians(yaw)
    u, r, o = np.array([math.sin(a), -math.cos(a), 0]), np.array([math.cos(a), math.sin(a), 0]), np.array([c[0], c[1], lo[2] - R * .002])
    g = kit.Mesh()
    g.P, g.I = np.stack([o + R * (u * p + r * q) for p, q in ((4, -14), (4, 14), (-30, 14), (-30, -14))]), np.array([[0, 1, 2], [0, 2, 3]])
    g.N, g.UV, g.Col, g.M, g.lg = np.tile([0, 0, 1.], (2, 3, 1)), np.zeros((2, 3, 2)), np.ones((2, 3, 4)), ['_ground'] * 2, np.zeros(2, int)
    cam = raster.Cam(c, R * 8, yaw, pitch, 15, it['roll']).fit(V, frac or it['frac'], W, W)
    T = raster.Tris(info['meshes'] + [g], lib, [(A, np.zeros(3)), None])
    return raster.to_img(raster.render(T, lib, cam, W, W, ss=ss, mode='game', sun=(-.62, -.55, .95), line=.9, inner=.8, bg=np.array([.914, .930, .961]), glow=.4))


def library(mats, tex):
    return raster.Lib({**mats, '_ground': dict(kind='ground', color='#E9EDF5', shade='#BFC4E0')}, tex)


def sheet(ids, infos, lib, path, W=400, cols=6):
    rows = -(-len(ids) // cols)
    im = Image.new('RGB', (cols * (W + 12) + 12, rows * (W + 70) + 84), BG)
    d = ImageDraw.Draw(im)
    d.text((24, 44), f'店铺、神社、干活的家什、雨伞 · {len(ids)} 件', INK, font(34, 1), 'lm')
    d.text((im.width - 24, 48), '两段平涂 × 顶点色遮蔽，和游戏里同一套着色', SUB, font(19), 'rm')
    for k, i in enumerate(ids):
        x, y, n = 12 + k % cols * (W + 12), 78 + k // cols * (W + 70), infos[i]
        d.rounded_rectangle((x, y, x + W, y + W + 58), 14, '#F4F7FC')
        t = thumb(ITEMS[i], n, lib, W)
        k_ = Image.new('L', t.size, 0)
        ImageDraw.Draw(k_).rounded_rectangle((0, 0, W, W + 20), 14, 255)
        im.paste(t, (x, y), k_)
        d.text((x + 12, y + W + 18), ITEMS[i]['zh'], INK, font(21, 1), 'lm')
        d.text((x + W - 12, y + W + 18), f'{n["tris"]} 面', '#E8547C', font(17, 1), 'rm')
        d.text((x + 12, y + W + 42), i, SUB, font(16), 'lm')
        d.text((x + W - 12, y + W + 42), '×'.join(f'{v * 100:.3g}' for v in n['cat']['size']) + ' cm', SUB, font(16), 'rm')
    im.save(path, quality=92, optimize=True)


# ---------------------------------------------------------------- 验收

def check(i, out, info, known):
    """重新导入逐项核对，再查反面、共面重叠、悬空、自交。原点在手里，所以不查贴地和居中；查悬空时先挪到地上。"""
    import finish
    finish.KNOT.update(items.KNOT)
    finish.FLOAT.update(items.FLOAT)
    bad = [b for b in finish.check_one(i, out, info, known)[0] if not b.startswith(('没贴地', '原点不在'))]
    m = copy.copy(info['meshes'][0])
    m.P = m.P - [0, 0, info['lo'][2]]
    more, st = finish.geometry(i, dict(info, meshes=[m]))
    if ITEMS[i]['collider'] != 'none' and abs(info['lo'][2]) > 1e-4:
        bad.append('摆桌上的件没贴地')
    return bad + more, st


def dump(path, d):
    path.write_text('{\n' + ',\n'.join(f'  {json.dumps(k)}: {json.dumps(v, ensure_ascii=False)}' for k, v in d.items()) + '\n}\n', encoding='utf8')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--only', default='')
    ap.add_argument('--out', type=Path, default=OUT)
    a = ap.parse_args()
    t0 = time.time()
    ids = a.only.split(',') if a.only else items.ORDER
    if a.only and a.out == OUT:
        ap.error('只做几件时要用 --out 写到别处，免得把整份目录盖成几件')
    if set(items.ORDER) != set(ITEMS):
        raise SystemExit(f'ORDER 和做出来的对不上：{set(items.ORDER) ^ set(ITEMS)}')
    bpy.ops.wm.read_factory_settings(use_empty=True)
    atlas = draw_atlas(a.out / 'tex')
    mats = materials(atlas)
    bmats = {n: bpy.data.materials.new(n) for n in mats}
    infos = {}
    for i in ids:
        infos[i] = make(ITEMS[i], atlas, mats, bmats, a.out)
        print(f'{i:18s}{infos[i]["tris"]:5d} 面  {time.time() - t0:5.1f}s', flush=True)
    used = {m for v in infos.values() for m in v['mats']}
    mats = {m: v for m, v in mats.items() if m in used}
    dump(a.out / 'materials.json', mats)
    dump(a.out / 'catalog.json', {i: infos[i]['cat'] for i in ids})
    pre = a.out.parent / 'preview'
    pre.mkdir(exist_ok=True)
    sheet(ids, infos, library(mats, a.out / 'tex'), pre / 'catalog.jpg')
    print(f'预览 {time.time() - t0:.1f}s', flush=True)
    bad = {i: b for i in ids if (b := check(i, a.out, infos[i], mats)[0])}
    print('验收通过' if not bad else '验收有问题：\n' + '\n'.join(f'  {i}：{"；".join(b)}' for i, b in bad.items()), f'{time.time() - t0:.1f}s')
    sys.exit(bool(bad))


if __name__ == '__main__':
    main()
