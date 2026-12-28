#!/usr/bin/env python3
"""书本文具和包（hand_study）：一条命令从零重建。

    export SP_PROP_KIT=<quest_items 的 art 文件夹>      # 不设就找同级的 quest_items
    python build.py                    # 全部：图集、FBX、catalog、materials、预览、验收
    python build.py --only pen,chalk   # 调试：只重做几件，不动 catalog 里别的件

设了 SP_SETS 就写到 $SP_SETS/hand_study/，否则写进游戏的 Resources/World/hand_study。建模、上色、AO、导出、渲图全用参照那套的代码。
"""
import argparse, json, math, os, pickle, subprocess, sys, tempfile, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
KIT = Path(os.environ.get('SP_PROP_KIT') or HERE.parent / 'quest_items')
if __name__ == '__main__' and os.environ.get('PYTHONHASHSEED') != '0':
    os.environ.update(PYTHONHASHSEED='0', PYTHONDONTWRITEBYTECODE='1', OPENBLAS_NUM_THREADS='1', OMP_NUM_THREADS='1')
    os.execv(sys.executable, [sys.executable] + sys.argv)
sys.dont_write_bytecode = True
sys.path[:0] = [str(HERE), str(KIT)]
import numpy as np
from PIL import Image, ImageDraw, ImageFont

KEY = 'hand_study'
SETS = os.environ.get('SP_SETS')
OUT = Path(SETS) / KEY / 'World' if SETS else HERE.parents[2] / 'game/Assets/SystemPrompt/Resources/World' / KEY
PRE = Path(SETS) / KEY / 'preview' if SETS else HERE / 'preview'
SIZE = 1024
GLASS = dict(M_Hs_Glass=('#EAF6FF', '#C4CCF0', .28), M_Hs_GlassFilm=('#FBFCFF', '#CDD4F3', .50))


def atlas(tex):
    """两张图集。参照那套的 build() 会按 2048 分页、还要出自发光和镂空页，这里用不上，自己排。印刷品那页装不下就整页一起缩一点。"""
    import paint, prints
    tex.mkdir(parents=True, exist_ok=True)
    A, fx, P = dict(pages={}, regs={}, cells={}, glows={}), {}, paint.PAD
    for g, name in (('paint', 'paint'), ('print', 'print1')):
        rs, k = {n: r for n, r in paint.REG.items() if r['page'] == g}, 1.
        while not (pos := paint.pack([(n, int(r['w'] * k), int(r['h'] * k)) for n, r in rs.items()], SIZE, SIZE)):
            k -= .01
            if g == 'paint' or k < .7:
                raise SystemExit(f'{g} 页装不下')
        im, F = np.full((SIZE, SIZE, 3), 200, np.uint8), np.zeros((SIZE // 4, SIZE // 4, 2), np.uint8)
        for n, (x, y) in pos.items():
            r = rs[n]
            w, h = int(r['w'] * k), int(r['h'] * k)
            c = paint.Cv(r['w'], r['h'])
            r['fn'](c)
            im[y - P:y + h + P, x - P:x + w + P] = np.pad(np.asarray(c.im.resize((w, h), Image.LANCZOS)), ((P, P), (P, P), (0, 0)), 'edge')
            F[(y - P) // 4:(y + h + P) // 4, (x - P) // 4:(x + w + P) // 4] = [int(q * 255) for q in r['fx']]
            A['regs'][n] = [name, x, y, w, h]
        if g == 'paint':
            x0, y0 = pos['_palette']
            for i, (n, _, f, *_) in enumerate(paint.cells()):
                x, y = x0 + i % paint.CN * paint.CW, y0 + i // paint.CN * paint.CH
                A['cells'][n] = [(x + paint.CW / 2) / SIZE, 1 - (y + paint.CH) / SIZE, paint.CH / SIZE, f]
        Image.fromarray(im).save(tex / f'hs_{name}.png', optimize=True)
        A['pages'][name], fx[name] = [f'hs_{name}.png', SIZE, SIZE], F
        print(f'{name}：缩放 {k:.2f}，占 {sum(w * h for _, _, _, w, h in (A["regs"][n] for n in rs)) / SIZE ** 2:.0%}')
    return A, fx


def materials():
    import paint
    M = {n: dict(kind='opaque', color='#FFFFFF', shade=sh, tex='hs_paint.png', night=0) for n, sh in paint.FAMILY.values()}
    M['M_Hs_Paint'] = dict(kind='opaque', color='#FFFFFF', shade='#C2A4BE', tex='hs_paint.png', night=0)
    M['M_Hs_Print1'] = dict(kind='opaque', color='#FFFFFF', shade='#B9ACD8', tex='hs_print1.png', night=0)
    return M | {n: dict(kind='glass', color=c, shade=s, night=0, alpha=a) for n, (c, s, a) in GLASS.items()}


def load():
    """参照那套的 build.py 和 finish.py 当模块用；手里的东西没有地面，烘 AO 时不算地面。"""
    import functools, importlib.util
    import kit, items, parts
    sp = importlib.util.spec_from_file_location('ref_build', KIT / 'build.py')
    ref = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(ref)
    if not isinstance(kit.bake, functools.partial):
        kit.bake = functools.partial(kit.bake, gnd=False)
    return ref, parts.ITEMS


def posed(info, pose=()):
    """画目录和做几何检查用的副本：按 pose 转好，最低点落到 0。"""
    import copy, kit
    R = np.eye(3)
    for ax, deg in pose:
        R = kit.rotm(ax, deg) @ R
    ms = [copy.copy(m) for m in info['meshes']]
    z = min((m.P @ R.T)[:, 2].min() for m in ms)
    for m in ms:
        m.P, m.N = m.P @ R.T - [0, 0, z], m.N @ R.T
    P = np.vstack([m.P for m in ms])
    return dict(info, meshes=ms, lo=P.min(0).tolist(), hi=P.max(0).tolist())


def work(ids, tmp, look, check):
    import bpy, paint, raster
    st = pickle.loads((tmp / 'atlas.pkl').read_bytes())
    ref, items = load()

    class Atlas(paint.Atlas):      # 参照那套把材质名写死成 M_Qi_*
        def cell(s, name, q):
            return super().cell(name, q) if name in s.d['cells'] else (np.stack([np.full(len(q), .5), q], 1), name)

        def region(s, p, uv):
            w, m = super().region(p, uv)
            return w, m.replace('Qi', 'Hs')
    mats = st['mats']
    lib = raster.Lib(mats | {'_ground': dict(kind='ground', color='#E9EDF4', shade='#B7BCDA', night=0)}, OUT / 'tex', st['fx'])
    for i in ids:
        t, it = time.time(), items[i]
        bpy.ops.wm.read_factory_settings(use_empty=True)
        info = ref.make(it, Atlas(st['atlas']), mats, {n: bpy.data.materials.new(n) for n in mats}, OUT)
        info['cat'] = {**info['cat'], 'hold': it['hold']}
        if look:
            for k, (yaw, pitch) in dict(day=(it['yaw'], it['pitch']), back=(it['yaw'] + 180, it['pitch']), side=(it['yaw'] - 75, 38)).items():
                ref.draw_thumb(it, posed(info, it['pose']), lib, tmp / f'{i}_{k}.png', *((480, 480) if k == 'day' else (320, 320)), ss=3 if k == 'day' else 2, yaw=yaw, pitch=pitch)
        bad = verify(i, info, mats) if check else []
        (tmp / f'{i}.pkl').write_bytes(pickle.dumps(dict(cat=info['cat'], tris=info['tris'], mats=info['mats'], bad=bad)))
        print(f"{i:16s} {info['tris']:5d} 面  {' '.join(f'{v * 100:.1f}' for v in info['cat']['size'])} 厘米  {time.time() - t:.1f}s  {'；'.join(bad)}", flush=True)


def verify(i, info, mats):
    """重新导入核对，再查反面、自交、悬空、共面。参照那套要求贴地、原点在底面，这里改成原点离握的地方不远。"""
    import finish
    bad = [b for b in finish.check_one(i, OUT, info, mats)[0] if not b.startswith(('没贴地', '原点不在'))]
    bad += finish.geometry(i, posed(info))[0]
    return bad


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--only', default='', help='调试：只做这几件')
    ap.add_argument('--tmp', default='', help='调试：中间文件留在这里')
    ap.add_argument('--no', default='', help='调试：跳过 look（渲图）或 check（验收）')
    ap.add_argument('--jobs', type=int, default=1, help='同时开几个进程，机器空着再加')
    ap.add_argument('--worker', default='')
    a = ap.parse_args()
    hold = tempfile.TemporaryDirectory()
    tmp, t = Path(a.tmp or hold.name), time.time()
    tmp.mkdir(parents=True, exist_ok=True)
    if a.worker:
        return work(a.worker.split(','), tmp, 'look' not in a.no, 'check' not in a.no)
    A, fx = atlas(OUT / 'tex')
    (tmp / 'atlas.pkl').write_bytes(pickle.dumps(dict(atlas=A, fx=fx, mats=materials())))
    ref, items = load()
    ids = [i for i in items if not a.only or i in a.only.split(',')]
    n = min(a.jobs, len(ids))
    ps = [subprocess.Popen([sys.executable, str(HERE / 'build.py'), '--worker', ','.join(ids[k::n]), '--tmp', str(tmp), '--no', a.no]) for k in range(n)]
    if any([p.wait() for p in ps]):
        raise SystemExit('有几件没做成')
    R = {i: pickle.loads((tmp / f'{i}.pkl').read_bytes()) for i in ids}
    old = json.loads((OUT / 'catalog.json').read_text()) if a.only and (OUT / 'catalog.json').exists() else {}
    cat = {**{i: c for i, c in old.items() if i in items}, **{i: r['cat'] for i, r in R.items()}}
    ref.dump(OUT / 'catalog.json', {i: cat[i] for i in items if i in cat})
    ref.dump(OUT / 'materials.json', materials())
    if 'look' not in a.no:
        sheet(ids, items, R, tmp, PRE / ('only.jpg' if a.only else 'catalog.jpg'))
    bad = [f'{i}：{b}' for i, r in R.items() for b in r['bad']]
    print(f"{len(ids)} 件，{sum(r['tris'] for r in R.values())} 面，{time.time() - t:.0f} 秒；" + ('验收通过' if not bad else '有问题：\n  ' + '\n  '.join(bad)))


def sheet(ids, items, R, tmp, path, cols=5):
    """目录图：一格一件，大图旁边带背面和侧上方两张小图。"""
    f = lambda n: ImageFont.truetype('/System/Library/Fonts/Hiragino Sans GB.ttc' if Path('/System/Library/Fonts/Hiragino Sans GB.ttc').exists() else '/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc', n)
    path.parent.mkdir(parents=True, exist_ok=True)
    w, h, g = 480, 640, 14
    cols = min(cols, len(ids))
    im = Image.new('RGB', (g + cols * (w + g), g + -(-len(ids) // cols) * (h + 62 + g)), '#E9EDF5')
    d = ImageDraw.Draw(im)
    for k, i in enumerate(ids):
        x, y = g + k % cols * (w + g), g + k // cols * (h + 62 + g)
        d.rounded_rectangle((x, y, x + w, y + h + 62), 14, fill='#FFFFFF')
        im.paste(Image.open(tmp / f'{i}_day.png'), (x, y))
        for j, q in enumerate(('back', 'side')):
            im.paste(Image.open(tmp / f'{i}_{q}.png').resize((w // 2, 200), Image.LANCZOS, (0, 27, 320, 293)), (x + j * w // 2, y + 440))
        d.text((x + 14, y + h + 8), f"{items[i]['zh']}  {i}", fill='#343B68', font=f(21))
        d.text((x + 14, y + h + 36), f"{R[i]['tris']} 面   宽×高×深 {'×'.join(f'{v * 100:.3g}' for v in R[i]['cat']['size'])} 厘米", fill='#7480A8', font=f(16))
    im.save(path, quality=90)


if __name__ == '__main__':
    main()
