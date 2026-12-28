"""一条命令从零重建 campus_halls：python build.py

贴图 → 四间房（几何、遮蔽、FBX、碰撞体、json）→ materials.json → campus_halls.blend → 预览 → 验收 report.json。
互不依赖的步骤并行跑，四核机器约两分钟。随机种子都写死在脚本里，重跑产物逐字节相同（.blend 除外，它带保存时间）。
  --parts-only   只出游戏要的文件，不做 .blend、预览和验收
  --no-check     不做验收
需要：Python 3.13 + bpy==5.2.3 numpy scipy pillow；字体 fonts-noto-cjk fonts-lxgw-wenkai fonts-smiley-sans。"""
import sys, os, json, math, subprocess, time
from concurrent.futures import ThreadPoolExecutor
import kit as K, tex
ROOMS = ['canteen', 'gym', 'club_music', 'club_ai']; HERE, OUT, TMP = K.HERE, K.OUT, K.TMP; PV = HERE / 'preview'
ENV = dict(os.environ, PYTHONHASHSEED='0', PYTHONDONTWRITEBYTECODE='1', CAMPUS_TMP=str(TMP), CAMPUS_OUT=str(OUT))
# 最终预览：白天 8 张、夜景 2 张、白模 1 张、俯视 1 张（四间拼在一起）
DAY = {'canteen': 'door,seat', 'gym': 'door,onstage', 'club_music': 'door,drums', 'club_ai': 'door,beanbag'}; NIGHT = {'canteen': 'door', 'club_ai': 'door'}; WHITE = {'gym': 'door'}

def run(*a):
    r = subprocess.run([sys.executable, *map(str, a)], cwd=HERE, env=ENV, capture_output=True, text=True)
    if r.returncode: raise SystemExit(f'失败：{" ".join(map(str, a))}\n{(r.stdout + r.stderr)[-2500:]}')
    return [l for l in r.stdout.splitlines() if l.startswith(('[', ' ', '全', '有', '共'))]
def pool(jobs, n=None):
    with ThreadPoolExecutor(n or min(4, os.cpu_count() or 2)) as ex: return [f.result() for f in [ex.submit(run, *j) for j in jobs]]

def parts():
    """游戏要的全部文件。先清掉自己上次的产物，Unity 生成的 .meta 不动。"""
    (OUT / 'tex').mkdir(parents=True, exist_ok=True); TMP.mkdir(parents=True, exist_ok=True)
    for f in [*OUT.glob('*.fbx'), *OUT.glob('*.json'), *(OUT / 'tex').glob('*.png'), *(TMP / 'uv').glob('*.json')]: f.unlink()
    pool([('tex.py', s, OUT / 'tex', TMP / 'uv') for s in sorted(tex.SHEETS, key=lambda s: s in ('floor_tile', 'cut', 'back'))])
    (OUT / 'materials.json').write_text(json.dumps(K.MATS, ensure_ascii=False, indent=1) + '\n')
    for l in pool([('build_room.py', r, TMP) for r in ROOMS]): print('\n'.join(l))

def merge():
    """四间房合成一个 .blend：每间一个场景，带预览用的卡通材质、机位和隐藏的碰撞体。贴图用相对路径引用，不打包。"""
    import bpy, preview as pv
    from mathutils import Vector
    bpy.ops.wm.read_factory_settings(use_empty=True); old = bpy.context.scene; first = {}
    for r in ROOMS:
        with bpy.data.libraries.load(str(TMP / f'{r}.blend')) as (src, dst): dst.scenes = [r]
        sc = dst.scenes[0]; sc.name = r
        for o in list(sc.objects):
            if o.type == 'MESH':
                for s in o.material_slots: n = s.material.name.split('.')[0]; s.material = first.setdefault(n, s.material)
                o.data.name = f'{r}.{o.name}'
                if o.name.startswith('C_'): o.hide_viewport = True; o.display_type = 'WIRE'
            o.name = f'{r}.{o.name.split(".")[0]}'
        for n, (p, t, fov) in pv.SHOTS[r].items():
            c = bpy.data.objects.new(f'{r}.cam_{n}', bpy.data.cameras.new(f'{r}.cam_{n}')); sc.collection.objects.link(c); c.location = p; c.rotation_euler = (0, 0, math.radians(t)) if n == 'top' else (Vector(t) - Vector(p)).to_track_quat('-Z', 'Y').to_euler(); c.data.angle = math.radians(fov); c.data.clip_start = .05; c.data.clip_end = 400
            if n == 'door': sc.camera = c
        sc.render.engine = 'CYCLES'; sc.cycles.samples = 12; sc.cycles.transparent_max_bounces = 32; sc.render.resolution_x, sc.render.resolution_y = 1280, 720; sc.view_settings.view_transform = 'Raw'
    bpy.context.window.scene = bpy.data.scenes[ROOMS[0]]; bpy.data.scenes.remove(old)
    for m in list(bpy.data.materials):
        n = m.name.split('.')[0]
        if first.get(n) is not m: bpy.data.materials.remove(m)
        elif n in K.MATS: m.name = n; pv.material(m, K.MATS[n], Vector((-.5, -.42, .75)).normalized(), False, False)
    dst = HERE / f'{K.KEY}.blend'; bpy.ops.wm.save_as_mainfile(filepath=str(dst), compress=True, relative_remap=True); dst.with_suffix('.blend1').unlink(missing_ok=True); print(f'  {dst.name} {dst.stat().st_size / 1048576:.1f} MB')

def previews():
    import preview as pv
    from PIL import Image
    raw = TMP / 'final'; raw.mkdir(exist_ok=True); PV.mkdir(exist_ok=True); c = ('--spp', '10', '--threads', '1')
    pool([('preview.py', r, raw, s, *c) for r, s in DAY.items()] + [('preview.py', r, raw, s, '--night', '--tag', '_night', *c) for r, s in NIGHT.items()] + [('preview.py', r, raw, s, '--white', '--tag', '_white', *c) for r, s in WHITE.items()] + [('preview.py', r, raw, 'top', '--size', '960x540', *c) for r in ROOMS])
    for f in PV.glob('*.jpg'): f.unlink()
    names = [f'{r}_{n}' for r, s in DAY.items() for n in s.split(',')] + [f'{r}_{n}_night' for r, s in NIGHT.items() for n in s.split(',')] + [f'{r}_{n}_white' for r, s in WHITE.items() for n in s.split(',')]
    for i, n in enumerate(names): Image.open(raw / f'{n}.jpg').convert('RGB').save(PV / f'{i + 1:02d}_{n}.jpg', quality=90, optimize=True)
    pv.sheet([raw / f'{r}_top.jpg' for r in ROOMS], PV / f'{len(names) + 1:02d}_top_all.jpg', 2, 960); print(f'  预览 {len(names) + 1} 张')

def readme():
    """把 README 里的数据表和点位文案换成这次的。"""
    A, B = [], []; cn = dict(canteen='食堂', gym='体育馆', club_music='轻音部', club_ai='电脑部'); kn = dict(shop='窗口和小卖部', photo='拍照', look='看', sit='坐', talk='聊')
    for r in ROOMS:
        i = json.loads((TMP / f'{r}.info.json').read_text()); J = json.loads((OUT / f'{r}.json').read_text()); x0, x1, y0, y1, h = i['room']; c = {k: sum(s['kind'] == k for s in J['spots']) for k in kn}
        A.append(f"| `{r}` {cn[r]} | {x1 - x0:g}×{y1 - y0:g}×{h:g} 米 | {i['total']:,} | {i['collider']} | {c['look']} / {c['sit']} / {c['talk']} | {'、'.join(f'{kn[k]} {c[k]}' for k in ('shop', 'photo') if c[k]) or '无'} |")
        B += [f'\n**{cn[r]}**\n', '| id | 类型 | 名字 | 文案 |', '|---|---|---|---|'] + [f"| `{s['id']}` | {s['kind']} | {s['name']} | {i['notes'].get(s['id'], '')} |" for s in J['spots']]
    f = HERE / 'README.md'; t = f.read_text()
    for k, L in (('数据', A), ('文案', B)): a, b = f'<!-- {k}开始 -->', f'<!-- {k}结束 -->'; t = t[:t.index(a) + len(a)] + '\n' + '\n'.join(L).strip('\n') + '\n' + t[t.index(b):]
    f.write_text(t)

if __name__ == '__main__':
    t = time.time(); step = lambda s: print(f'{s}（{time.time() - t:.0f}s）', flush=True); parts(); step('零件好了')
    if '--parts-only' not in sys.argv:
        readme(); merge(); step('blend 好了'); previews(); step('预览好了')
        if '--no-check' not in sys.argv: r = subprocess.run([sys.executable, 'verify.py', str(TMP), '--rebuild'], cwd=HERE, env=ENV); step('验收完了'); sys.exit(r.returncode)
