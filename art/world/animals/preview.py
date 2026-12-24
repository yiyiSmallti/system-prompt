# -*- coding: utf-8 -*-
"""预览：直接用成品（中间 .blend 里的网格、骨架、动作 + materials.json + 贴图）渲染，不走建模代码。
python preview.py [--only cat,dog] [--clips walk,run] [--what sheet,clips,steps,extra] [--out 目录] [--yaw 62]"""
import os, sys, json, math, time, subprocess
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE))
from build import OUT, TMP, IDS
arg = lambda k, d=None: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
PRE = Path(arg('--out', HERE / 'preview')); CN = dict(cat='猫', dog='柴犬', pigeon='鸽子', crow='乌鸦', sparrow='麻雀', gull='海鸥', duck='绿头鸭', koi='锦鲤', whale_sky='空中小鲸')
VN = dict(calico='三花', black='黑', orange='橘', white='白', red='赤', grey='灰', kohaku='红白', sanke='三色', ogon='黄金')
BG = '#E4EEF5'; NIGHT = '#3A4A8C'

class Pet:
    """一只成品动物：打开它的 .blend，给材质换成预览用的两段平涂。"""
    def __init__(s, id, line=True, append=False):
        import bpy, look; from mathutils import Matrix; s.id, s.bpy, s.look, s.Matrix = id, bpy, look, Matrix
        if append:
            with bpy.data.libraries.load(str(TMP / f'{id}.blend')) as (a, b): b.objects = a.objects; b.actions = a.actions
            obs = [o for o in b.objects if o]; [bpy.context.scene.collection.objects.link(o) for o in obs]; s.act = {x.name.split('.')[0]: x for x in b.actions}
        else: bpy.ops.wm.open_mainfile(filepath=str(TMP / f'{id}.blend')); look.setup(NIGHT if id == 'whale_sky' else BG); obs = list(bpy.data.objects); s.act = {x.name: x for x in bpy.data.actions}
        s.arm = [o for o in obs if o.type == 'ARMATURE'][0]; s.me = [o for o in obs if o.type == 'MESH']; s.cat = json.load(open(OUT / 'catalog.json'))[id]; s.mats = json.load(open(OUT / 'materials.json')); s.sc = json.load(open(TMP / f'{id}.json'))['sc']
        s.default = {o.name: [m.name.split('.')[0] for m in o.data.materials] for o in s.me}; s.line = line; s.far = 2. if id == 'whale_sky' else 1.; s.ink = (232, 240, 255) if id == 'whale_sky' else (64, 52, 78)
        for o in s.me: o.hide_render = True
        s.arm.hide_render = True
    def mat(s, n, night=False):
        d = s.mats[n]; k = d['kind']; c = d['color']; sh = d['shade']; L = s.look; nm = 'PV_' + n + ('_n' if night else '')
        if nm in s.bpy.data.materials: return s.bpy.data.materials[nm]
        img = str(OUT / 'tex' / d['tex']) if d.get('tex') else None
        if k == 'lamp': return L.toon(nm, c, image=None, flat=True)
        return L.toon(nm, c, sh, image=img, alpha=d.get('alpha') if k == 'glass' else None, rim=d.get('rim'))
    def pose(s, clip, f):
        a = s.arm.animation_data; a.action = s.act[clip]; a.action_slot = a.action.slots[0]; s.bpy.context.scene.frame_set(int(f)); s.bpy.context.view_layer.update()
    def put(s, M, variant=None, hide=(), white=False, wire=False, line=None):
        """把当前姿势固化一份，放到矩阵 M 处。"""
        out = []
        for o in s.me:
            base = o.name.split('.')[0]
            if base in hide: continue
            c = s.look.freeze(o, s.Matrix(np.asarray(M, float).tolist())); names = list(s.default[o.name])
            if variant and o is s.main: names = s.cat['variants'][variant]
            for i, n in enumerate(names): c.data.materials[i] = (s.bpy.data.materials.get('PV_white') or s.look.toon('PV_white', '#F6F2EE', '#C6BCD6')) if white else s.mat(n)
            glassy = any(s.mats[n]['kind'] in ('glass', 'lamp') for n in names)
            if wire: w = c.copy(); w.data = c.data.copy(); s.bpy.context.scene.collection.objects.link(w); w.data.materials.clear(); w.data.materials.append(s.look.line_mat('#5A4A66')); w.modifiers.new('w', 'WIREFRAME').thickness = wire; out.append(w)
            if s.line and not glassy and line is not False: s.look.outline(c, .0011 * s.sc if line is None else line, group='LINE')
            out.append(c)
        return out
    @property
    def main(s): return max(s.me, key=lambda o: len(o.data.vertices))
def xf(yaw=0, loc=(0, 0, 0), k=1., pitch=0):
    from kit import rot; M = np.eye(4); M[:3, :3] = rot('x', pitch) @ rot('z', yaw) * k; M[:3, 3] = loc; return M
def bound(cs): return np.concatenate([np.array([tuple(c.matrix_world @ v.co) for v in c.data.vertices]) for c in cs])
def floor(bpy, look, x0, x1, z, d, mat): bpy.ops.mesh.primitive_plane_add(size=1); p = bpy.context.object; p.scale = (x1 - x0, d, 1); p.location = ((x0 + x1) / 2, 0, z); p.data.materials.append(mat); return p

def water(P, x0, x1, z, d, bot, top='#A9DDF0', deep='#6FB4DA'):
    """剖开的一格水：上面一片水面，正面一块玻璃。"""
    bpy, L = P.bpy, P.look; m = L.toon('PV_water', top, top, alpha=.50, flat=True); n = L.toon('PV_deep', deep, deep, alpha=.38, flat=True); floor(bpy, L, x0, x1, z, d, m); f = floor(bpy, L, x0, x1, z, 1, n); f.rotation_euler = (math.pi / 2, 0, 0); f.scale = (x1 - x0, z - bot, 1); f.location = ((x0 + x1) / 2, -d / 2, (z + bot) / 2)
def clips(id):
    """每个动作一行，抽 4 帧；每行按画面里的实际高度排。"""
    P = Pet(id); bpy, look = P.bpy, P.look; t0 = time.time(); want = [c for c in P.cat['clips'] if not arg('--clips') or c in arg('--clips').split(',')]; nf = int(arg('--frames', 4)); e = math.radians({'koi': 40}.get(id, 14)); ce, se = math.cos(e), math.sin(e); vs = list(P.cat.get('variants', {})) or [None]; cols = 2 if len(want) > 5 else 1; per = math.ceil(len(want) / cols); items = []
    for r, c in enumerate(want):
        q = P.cat['clips'][c]; n = q['frames']; row = []; yaw = float(arg('--yaw', {'breach': 80, 'dive': 74}.get(c, 62)))
        for i in range(nf): f = round(n * i / nf) if q['loop'] else round((n - 1) * (i + .35) / (nf - .3)); P.pose(c, f); row.append(P.put(xf(yaw), vs[r % len(vs)]))
        items.append(row)
    B = [bound(sum(row, [])) for row in items]; w = max(np.ptp(bound(cs)[:, 0]) for row in items for cs in row) * 1.12; W = nf * w; gap = .10 * w; tot = cols * W + (cols - 1) * gap; pw = int(arg('--width', 1920 if cols == 2 else 1280)); lh = 30 / pw * tot; v = lambda b: b[:, 2] * ce + b[:, 1] * se; lab = []; cum = [0.] * cols
    gm = look.ground_mat('g', *(('#BFE0EE', '#93BBD8') if id == 'koi' else ('#F4ECDD', '#C9BDD0')))
    for r, row in enumerate(items):
        c, k = divmod(r, per); x0 = c * (W + gap); hi = float(v(B[r]).max()); lo = min(float(v(B[r]).min()), 0) - .06 * w; tp = -cum[c]; z = (tp - lh - hi) / ce; cum[c] += hi - lo + lh + .03 * w; q = P.cat['clips'][want[r]]
        for i, cs in enumerate(row):
            b = bound(cs); mid = (b[:, 0].max() + b[:, 0].min()) / 2
            for o in cs: o.matrix_world = P.Matrix(xf(0, (x0 + (i + .5) * w - mid, 0, z)).tolist()) @ o.matrix_world
        d = .5 * w
        if id == 'duck': water(P, x0, x0 + W, z, d, z + float(B[r][:, 2].min()) - .06 * w)
        elif want[r] == 'breach': water(P, x0, x0 + W, z, d, z + float(B[r][:, 2].min()) - .03 * w, '#B9C6FF', '#7C8FE8')
        elif id != 'whale_sky': floor(bpy, look, x0, x0 + W, z - .0006, w * (.95 if id == 'koi' else .55), gm)
        lab.append((x0, tp, f"{want[r]}  {q['frames']} 帧{'  循环' if q['loop'] else ''}" + (f"  {P.cat['pace'][want[r]]} m/s" if want[r] in P.cat.get('pace', {}) else '')))
    H = max(cum); ph = int(pw * H / tot); cz = -H / 2 / ce; look.camera((tot / 2, -20 * ce * P.far, cz + 20 * se * P.far), (tot / 2, 0, cz), ortho=max(tot, H)); p = str(PRE / f'{id}_clips.jpg'); look.shoot(p, pw, ph, 6)
    look.label(p, [(int(x / tot * pw) + 8, int(-t_ / H * ph) + 4, t) for x, t_, t in lab], 19, fill=P.ink); print(id, 'clips', f'{time.time() - t0:.0f}s', flush=True)

def sheet(id):
    """三视图 + 每种花色的 3/4 像。"""
    P = Pet(id); bpy, look = P.bpy, P.look; t0 = time.time(); vs = list(P.cat.get('variants', {})) or [None]; c0 = next(iter(P.cat['clips'])); P.pose(c0 if c0 in ('idle', 'swim') else 'idle', 0); top = id in ('koi', 'whale_sky')
    views = [('正面', 0, 0), ('侧面', 90, 0), ('背面', 180, 0)] + ([('俯视', 90, 90)] if top else []); up = [P.put(xf(y, pitch=p)) for _, y, p in views]; dn = [P.put(xf(-38, pitch=0), v) for v in vs]
    if P.id in ('cat', 'dog') or len(vs) < 3: dn += [P.put(xf(38), vs[0], white=True, wire=.0005 * P.sc, line=False)]
    A = [bound(c) for c in up]; D = [bound(c) for c in dn]; pad = .10 * max(np.ptp(b[:, 0]) for b in A + D); lab = []; e = math.radians(6)
    def lay(cs, B, z, names):
        w = [np.ptp(b[:, 0]) + pad for b in B]; x = -sum(w) / 2
        for c, b, k, t in zip(cs, B, w, names):
            for o in c: o.matrix_world = P.Matrix(xf(0, (x + k / 2 - (b[:, 0].max() + b[:, 0].min()) / 2, 0, z - b[:, 2].min())).tolist()) @ o.matrix_world
            lab.append((x + k / 2, z, t)); x += k
        return sum(w), max(np.ptp(b[:, 2]) for b in B)
    wd, hd = lay(dn, D, 0, [VN.get(v, '') for v in vs] + ['布线']); wu, hu = lay(up, A, hd + pad * 1.6, [n for n, _, _ in views]); W = max(wd, wu) + pad; H = hd + hu + pad * 3.6; pw = 1600; ph = int(pw * H / W)
    if ph > 1500: ph = 1500; pw = int(ph * W / H)
    cz = H / 2 - pad * 1.2; look.camera((0, -20 * P.far * math.cos(e), cz + 20 * P.far * math.sin(e)), (0, 0, cz), ortho=max(W, H)); p = str(PRE / f'{id}.jpg'); look.shoot(p, pw, ph, 10)
    S = P.cat['size']; look.label(p, [(int((x + W / 2) / W * pw) - 24, min(ph - 30, int((cz + H / 2 - z) / H * ph) + 6), t) for x, z, t in lab] + [(12, 8, f'{CN[id]} {id}   宽{S[0]} 高{S[1]} 长{S[2]} m   {json.load(open(TMP / f"{id}.json"))["tris"]} 面'.replace("{'", '').replace("'", '').replace('}', ''))], 20, fill=P.ink); print(id, 'sheet', f'{time.time() - t0:.0f}s', flush=True)

def main():
    what = arg('--what', 'sheet,clips,steps,extra').split(','); ids = arg('--only', ','.join(i for i in IDS if (TMP / f'{i}.blend').exists())).split(',')
    if '--job' in sys.argv: k, id = arg('--job').split(':'); globals()[k](id); return
    jobs = [f'{k}:{i}' for i in ids for k in what if k in ('sheet', 'clips')] + [f'{k}:all' for k in what if k in globals() and k not in ('sheet', 'clips')]; live = []; bad = 0
    while jobs or live:
        while jobs and len(live) < 4: live.append(subprocess.Popen([sys.executable, str(HERE / 'preview.py'), *sys.argv[1:], '--job', jobs.pop(0)], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True))
        p = live.pop(0); o = p.communicate()[0]; bad += p.returncode != 0; print('\n'.join(l for l in o.splitlines() if ' sheet ' in l or ' clips ' in l or l.startswith('预览')) if p.returncode == 0 else o[-1800:], flush=True)
    if bad: sys.exit('预览有失败')
if __name__ == '__main__': main()
