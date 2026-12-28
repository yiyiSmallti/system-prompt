#!/usr/bin/env python3
"""支线道具与收集品：一条命令从零重建全部产物。

    /path/to/venv/bin/python build.py              # 全部
    build.py --only bento_double,key_brass --out /tmp/x --cache /tmp/c   # 调试：只做几件，写到别处

流程：画图集 -> 每件（建模、AO、导出 FBX、渲图标和目录缩略图，四进程并行）-> catalog.json / materials.json
      -> quest_items.blend -> 预览图 -> 重新导入验收，写 report.json。
build.py --recheck 再从零做一遍到临时目录，和现有产物逐文件比对。
哈希种子和 FBX 时间戳都固定，重跑逐字节一致（.blend 除外，它含内存地址，按网格内容核对）。
"""
import argparse
import json
import math
import os
import pickle
import subprocess
import sys
import tempfile
import time
import traceback
from pathlib import Path

if __name__ == '__main__' and os.environ.get('PYTHONHASHSEED') != '0':
    os.environ.update(PYTHONHASHSEED='0', PYTHONDONTWRITEBYTECODE='1', OPENBLAS_NUM_THREADS='1', OMP_NUM_THREADS='1')      # 四个进程并行，各用一个线程
    os.execv(sys.executable, [sys.executable] + sys.argv)
sys.dont_write_bytecode = True
import numpy as np

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
KEY = 'quest_items'
OUT = REPO / 'game/Assets/SystemPrompt/Resources/World' / KEY
GROUPS = [      # 任务清单原文的分组和顺序
    ('天台和学校', 'items_school', 'bento_double chopsticks_pair student_id usb_drive recorder_pen glasses_case umbrella_lost armband_council lunch_ticket drumsticks guitar_pick sheet_music telescope_lens seed_bag watering_can shuttlecock trophy_small'),
    ('街上', 'items_street', 'cat_collar cat_teaser fish_can old_phone printed_post gpu_old vinyl_record film_roll old_camera camera_film tripod photo_print yeast_jar flour_bag delivery_bag teddy_bear toolbox cable_coil balloon kite poster_roll letter_sealed envelope_pink notebook_leather diary_lock flower_bouquet'),
    ('神社和秘密', 'items_shrine', 'wind_chime ema_board omikuji mask_fox paper_lantern bell_small stone_whale key_brass key_card ticket_zero beacon_core'),
    ('全城收集品', 'items_collect', 'coin_mirror sticky_note data_shard_a data_shard_b data_shard_c petal_glass'),
    ('宝箱', 'items_chest', 'chest_a chest_b chest_c'),
]


def load_items():
    """按清单顺序返回 [(组名, [id])] 和登记表；多一件少一件都报错。"""
    import importlib
    import parts
    groups = []
    for zh, mod, ids in GROUPS:
        before = set(parts.ITEMS)
        importlib.import_module(mod)
        ids = ids.split()
        if set(ids) != set(parts.ITEMS) - before:
            raise SystemExit(f'{mod} 和清单对不上：{set(ids) ^ (set(parts.ITEMS) - before)}')
        groups.append((zh, ids))
    return groups, parts.ITEMS


def unity(p):
    """单件的 Blender 坐标换成 Unity 坐标（正面 -Y 变成 +z）。"""
    return [round(float(-p[0]), 4) + 0., round(float(p[2]), 4) + 0., round(float(-p[1]), 4) + 0.]


def make(it, atlas, mats, bmats, out, icon=True, thumb=None, ss=3):
    """做一件：返回统计信息。"""
    import bpy
    import kit
    r = it['fn']()
    d = r if isinstance(r, dict) else dict(body=r)
    body = kit.assemble(d['body'], atlas)
    ms = [body]
    if 'lid' in d:
        ms.append(kit.assemble(d['lid'], atlas))
    glow = {n for n, m in mats.items() if m['kind'] in ('glass', 'lamp')}
    kit.bake(ms, glow)
    if 'lid' in d:          # 盖子关着时内壁全黑，打开后不能还黑着：箱内按打开的状态烘
        A, t = lid_pose(d, d['open'])
        keep = [m.Col.copy() for m in ms]
        P = ms[1].P.copy()
        N = ms[1].N.copy()
        ms[1].P, ms[1].N = P @ A.T + t, N @ A.T
        kit.bake(ms, glow)
        ms[1].P, ms[1].N = P, N
        for m, k in zip(ms, keep):
            m.Col[..., 0] = np.maximum(m.Col[..., 0], k[..., 0]) * .6 + m.Col[..., 0] * .4
    root = bpy.data.objects.new(it['id'], None)
    bpy.context.scene.collection.objects.link(root)
    obs = [kit.to_object(body, it['id'] + '_mesh', bmats)]
    if 'lid' in d:
        obs.append(kit.to_object(ms[1], 'A_lid', bmats, d['hinge']))
    for o in obs:
        o.parent = root
    out.mkdir(parents=True, exist_ok=True)
    kit.export_fbx(out / (it['id'] + '.fbx'), root, obs)
    P = np.vstack([m.P for m in ms])
    lo, hi = P.min(0), P.max(0)
    size = hi - lo
    info = dict(id=it['id'], zh=it['zh'], tris=int(sum(len(m.I) for m in ms)), lo=lo.tolist(), hi=hi.tolist(), parts=[len(d['body'])] + ([len(d['lid'])] if 'lid' in d else []),
                mats=sorted(set(sum((m.M for m in ms), []))))
    cat = dict(size=[round(float(size[0]), 4), round(float(size[2]), 4), round(float(size[1]), 4)], collider=it['collider'],
               sits=[dict(pos=unity(s[0]), yaw=s[1]) for s in it['sits']],
               lamps=[dict(pos=unity(p), color=c, range=g) for p, c, g in it['lamps']])
    if 'lid' in d:
        cat['movers'] = [dict(object='A_lid', kind='turn', axis=[1, 0, 0], amount=-d['open'], seconds=.9, on='switch')]
        cat['inside'] = dict(center=unity(d['inside'][0]), size=[round(d['inside'][1][0], 3), round(d['inside'][1][2], 3), round(d['inside'][1][1], 3)])
    if it.get('hang'):      # 挂着用的件，挂点在顶上
        cat['hang'] = [0, cat['size'][1], 0]
    info['cat'] = cat
    for o in obs + [root]:
        me = o.data
        bpy.data.objects.remove(o)
        if me:
            bpy.data.meshes.remove(me)
    for m in ms:
        del m.aok
    info['meshes'] = ms
    info['hinge'] = d.get('hinge')
    info['open'] = d.get('open')
    return info


def lid_pose(d, deg):
    import kit
    A = kit.rotm('x', -deg)
    h = np.asarray(d['hinge'], float)
    return A, h - A @ h


def draw_icon(it, info, lib, path, ss=3):
    import kit
    import raster
    ms = info['meshes']
    m4 = None
    if len(ms) > 1:
        a = it.get('icon_open', 0)
        m4 = [None, lid_pose(info, a)]
    T = raster.Tris(ms, lib, m4)
    c = (T.P.reshape(-1, 3).min(0) + T.P.reshape(-1, 3).max(0)) / 2
    A = np.eye(3)
    for ax, deg in it['pose']:
        A = kit.rotm(ax, deg) @ A
    T.P = (T.P - c) @ A.T
    T.N = T.N @ A.T
    V = T.P.reshape(-1, 3)
    R = np.linalg.norm(V, axis=1).max()
    cam = raster.Cam((0, 0, 0), R * 2 / math.tan(math.radians(it['fov'])) * 1.35, it['yaw'], it['pitch'], it['fov'], it['roll'])
    cam.fit(V, it['frac'] - .012, 512, 512)
    img = raster.render(T, lib, cam, 512, 512, ss=ss, mode='icon', glow=it.get('glow', 1.), shadow=it.get('shadow', True))
    raster.to_img(img).save(path, optimize=True)


def draw_thumb(it, info, lib, path, W=420, H=420, ss=2, night=False, clay=False, lid=0, yaw=28, pitch=22):
    """目录缩略图：游戏里的摆放和两段平涂，带地面投影。"""
    import raster
    import kit
    ms = list(info['meshes'])
    m4 = [None] * len(ms)
    if len(ms) > 1 and lid:
        m4[1] = lid_pose(info, lid)
    lo, hi = np.array(info['lo']), np.array(info['hi'])
    R = np.linalg.norm(hi - lo) / 2
    g = kit.Mesh()
    a = math.radians(yaw)           # 地面顺着镜头铺，近边不越过相机
    u, r = np.array([math.sin(a), -math.cos(a), 0]), np.array([math.cos(a), math.sin(a), 0])
    o = np.array([*(lo + hi)[:2] / 2, -R * .002])
    g.P = np.stack([o + R * (u * p + r * q) for p, q in ((4, -14), (4, 14), (-30, 14), (-30, -14))])
    g.I = np.array([[0, 1, 2], [0, 2, 3]])
    g.N = np.tile([0, 0, 1.], (2, 3, 1))
    g.UV = np.zeros((2, 3, 2))
    g.M = ['_ground'] * 2
    g.lg = np.zeros(2, int)
    g.Col = np.ones((2, 3, 4))
    T0 = raster.Tris(ms, lib, m4)
    V = T0.P.reshape(-1, 3)
    c = (V.min(0) + V.max(0)) / 2
    cam = raster.Cam(c, R * 8.2, yaw, pitch, 15)
    cam.fit(V, .72, W, H)
    T = raster.Tris(ms + [g], lib, m4 + [None])
    img = raster.render(T, lib, cam, W, H, ss=ss, mode='game', sun=(-.62, -.55, .95), line=0, inner=.8, bg=np.array([.9, .93, .97]) * ([.30, .34, .62] if night else [1, 1, 1]), night=night, clay=clay, glow=.9 if night else .5)
    raster.to_img(img).save(path, quality=93) if str(path).endswith('jpg') else raster.to_img(img).save(path)


def true_view(info):
    """原比例图：平放的件俯视，其余正视。返回 (是否俯视, 宽米, 高米, 每米像素)。"""
    s = np.array(info['hi']) - info['lo']
    flat = s[2] < .32 * s[1]
    w, h = float(s[0]), float(s[1] if flat else s[2])
    m = max(w, h)
    return flat, w, h, 420 if m >= .38 else 1300 if m >= .115 else 3900


def draw_true(info, lib, path, ss=2):
    import raster
    flat, w, h, s = true_view(info)
    T = raster.Tris(info['meshes'], lib)
    c = (np.array(info['lo']) + info['hi']) / 2
    W, H = int(w * s) + 24, int(h * s) + 24
    cam = raster.Cam(c, H / (2 * s * math.tan(math.radians(1.5))), 0, 90 if flat else 2, 3)
    img = raster.render(T, lib, cam, W, H, ss=ss, mode='game', sun=(-.62, -.55, .95), line=1.1, inner=.8, glow=0)
    raster.to_img(img).save(path)


def worker(ids, out, work, a):
    import bpy
    import paint
    import raster
    bpy.ops.wm.read_factory_settings(use_empty=True)
    st = pickle.loads((work / 'atlas.pkl').read_bytes())
    atlas, mats = paint.Atlas(st['atlas']), st['mats']
    lm = dict(mats)
    lm['_ground'] = dict(kind='ground', color='#E9EDF4', shade='#B7BCDA', night=0)
    lib = raster.Lib(lm, out / 'tex', st['fx'])
    bmats = {n: bpy.data.materials.new(n) for n in mats}
    _, items = load_items()
    (out / 'icons').mkdir(exist_ok=True)
    bad = []
    for i in ids:
        t0 = time.time()
        it = items[i]
        try:
            info = make(it, atlas, mats, bmats, out)
        except Exception:
            traceback.print_exc()
            print('做坏了：', i, flush=True)
            bad.append(i)
            continue
        t1 = time.time()
        if not a.noicon:
            draw_icon(it, info, lib, out / 'icons' / (i + '.png'), a.ss)
        if a.thumbs:
            draw_thumb(it, info, lib, work / (i + '_day.png'))
            draw_thumb(it, info, lib, work / (i + '_clay.png'), 300, 300, clay=True)
            if any(m in ('M_Qi_Glow', 'M_Qi_Screen') for m in info['mats']) or it['lamps']:
                draw_thumb(it, info, lib, work / (i + '_night.png'), night=True)
            draw_thumb(it, info, lib, work / (i + '_back.png'), 300, 300, yaw=205, pitch=20)
            draw_thumb(it, info, lib, work / (i + '_low.png'), 300, 300, yaw=-52, pitch=48)
            draw_true(info, lib, work / (i + '_true.png'))
            if info['open']:
                for n, lid, yaw, pitch in (('shut', 0, 26, 20), ('open', info['open'], 26, 20), ('top', info['open'], 12, 56)):
                    draw_thumb(it, info, lib, work / f'{i}_{n}.png', 640, 560, lid=lid, yaw=yaw, pitch=pitch)
        info['sec'] = [round(t1 - t0, 2), round(time.time() - t1, 2)]
        (work / (i + '.pkl')).write_bytes(pickle.dumps(info))
        print(f"{i:18s} {info['tris']:5d} 面  {info['sec']}", flush=True)
    sys.exit(1 if bad else 0)


def run_jobs(ids, out, work, a):
    """把道具分给几个进程，一个崩了不影响别的。"""
    n = min(a.jobs, len(ids))
    ps = []
    for k in range(n):
        cmd = [sys.executable, str(HERE / 'build.py'), '--worker', ','.join(ids[k::n]), '--out', str(out), '--work', str(work), '--ss', str(a.ss)]
        if a.noicon:
            cmd.append('--noicon')
        if a.thumbs:
            cmd.append('--thumbs')
        ps.append(subprocess.Popen(cmd))
    bad = [p.wait() for p in ps]
    return not any(bad)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--only', default='')
    ap.add_argument('--out', default=str(OUT))
    ap.add_argument('--work', default='')
    ap.add_argument('--cache', default='')
    ap.add_argument('--jobs', type=int, default=os.cpu_count() or 4)
    ap.add_argument('--ss', type=int, default=4)
    ap.add_argument('--worker', default='')
    ap.add_argument('--noicon', action='store_true')
    ap.add_argument('--thumbs', action='store_true')
    ap.add_argument('--sheet', default='', help='调试：把这次做的图标拼成一张')
    ap.add_argument('--skip', default='', help='调试：跳过 blend,preview,verify')
    ap.add_argument('--bare', action='store_true', help='只做交付目录，不出缩略图和收尾')
    ap.add_argument('--finish', action='store_true', help='调试：不重做道具，只跑收尾')
    ap.add_argument('--recheck', action='store_true', help='从零再做一遍到临时目录，逐文件比对，结果补进 report.json')
    a = ap.parse_args()
    out = Path(a.out)
    if a.worker:
        return worker(a.worker.split(','), out, Path(a.work), a)
    if a.recheck:
        import finish
        return finish.recheck(HERE, out, a)
    t0 = time.time()
    tmp = None
    if a.work:
        work = Path(a.work)
        work.mkdir(parents=True, exist_ok=True)
    else:
        tmp = tempfile.TemporaryDirectory()
        work = Path(tmp.name)
    import paint
    atlas, fx = paint.build(out / 'tex', a.cache or None)
    mats = paint.materials(atlas)
    (work / 'atlas.pkl').write_bytes(pickle.dumps(dict(atlas=atlas, fx=fx, mats=mats)))
    print(f'图集 {time.time() - t0:.1f}s', flush=True)
    groups, items = load_items()
    ids = [i for _, g in groups for i in g]
    if a.only:
        ids = [i for i in ids if i in a.only.split(',') or any(i in g for z, g in groups if z in a.only.split(','))]
    else:
        a.thumbs = not a.bare
    ok = a.finish or run_jobs(ids, out, work, a)
    print(f'道具 {time.time() - t0:.1f}s', flush=True)
    if a.sheet:
        sheet(ids, out, a.sheet)
    if not ok:
        sys.exit('有道具没做成')
    if a.only:
        return
    infos = {i: pickle.loads((work / (i + '.pkl')).read_bytes()) for i in ids}
    used = sorted({m for v in infos.values() for m in v['mats']})
    dump(out / 'materials.json', {m: mats[m] for m in mats if m in used})
    dump(out / 'catalog.json', {i: infos[i]['cat'] for i in ids})
    if a.bare:
        return
    skip = a.skip.split(',')
    import finish
    if 'preview' not in skip:
        finish.previews(HERE, out, work, groups, items, infos)
    if 'blend' not in skip:
        finish.blend(HERE, out, groups, infos, {m: mats[m] for m in used})
    if 'verify' not in skip:
        finish.verify(HERE, out, work, groups, items, infos, atlas)
    print(f'全部 {time.time() - t0:.1f}s', flush=True)


def dump(path, d):
    """每个 id 一行，方便看差异。"""
    body = ',\n'.join(f'  {json.dumps(k)}: {json.dumps(v, ensure_ascii=False)}' for k, v in d.items())
    path.write_text('{\n' + body + '\n}\n', encoding='utf8')


def sheet(ids, out, path, cell=300, cols=6, bg='#E9ECF2'):
    from PIL import Image, ImageDraw
    import paint
    ids = [i for i in ids if (out / 'icons' / (i + '.png')).exists()]
    rows = -(-len(ids) // cols)
    W = Image.new('RGB', (cols * cell, rows * (cell + 20)), bg)
    d = ImageDraw.Draw(W)
    for k, i in enumerate(ids):
        im = Image.open(out / 'icons' / (i + '.png')).resize((cell, cell), Image.LANCZOS)
        x, y = k % cols * cell, k // cols * (cell + 20)
        W.paste(im, (x, y), im)
        d.text((x + cell / 2, y + cell + 6), i, fill='#33344A', font=paint.font('sr', 15), anchor='mm')
    W.save(path, quality=91)


if __name__ == '__main__':
    main()
