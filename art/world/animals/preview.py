# -*- coding: utf-8 -*-
"""预览：直接用成品（中间 .blend 里的网格、骨架、动作 + materials.json + 贴图）渲染，不走建模代码。
python preview.py [--only cat,dog] [--clips walk,run] [--what sheet,clips,steps,steps_night,sky,pond,family,white] [--out 目录] [--yaw 62]"""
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
        if night and k != 'lamp': g = min(1., d.get('night', 0) * 1.3); hx = lambda h: '#%02X%02X%02X' % tuple(int(round(255 * float(v * (t * (1 - g) + g)))) for v, t in zip(L.hexc(h), (.36, .43, .74))); c, sh = hx(c), hx(sh)
        if k == 'lamp': return L.toon(nm, c, image=None, flat=True)
        return L.toon(nm, c, sh, image=img, alpha=d.get('alpha') if k == 'glass' else None, rim=d.get('rim'))
    def pose(s, clip, f):
        a = s.arm.animation_data; a.action = s.act[clip]; a.action_slot = a.action.slots[0]; s.bpy.context.scene.frame_set(int(f)); s.bpy.context.view_layer.update()
    def put(s, M, variant=None, hide=(), white=False, wire=False, line=None, night=False):
        """把当前姿势固化一份，放到矩阵 M 处。"""
        out = []
        for o in s.me:
            base = o.name.split('.')[0]
            if base in hide: continue
            c = s.look.freeze(o, s.Matrix(np.asarray(M, float).tolist())); names = list(s.default[o.name])
            if variant and o is s.main: names = s.cat['variants'][variant]
            for i, n in enumerate(names): c.data.materials[i] = (s.bpy.data.materials.get('PV_white') or s.look.toon('PV_white', '#F6F2EE', '#C6BCD6')) if white else s.mat(n, night)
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
        q = P.cat['clips'][c]; n = q['frames']; row = []; yaw = float(arg('--yaw', {'breach': 80, 'dive': 74, 'sleep': -75, 'groom': -46}.get(c, 62)))
        for i in range(nf): f = round(n * i / nf) if q['loop'] else round((n - 1) * (i + .35) / (nf - .3)); P.pose(c, f); row.append(P.put(xf(yaw), vs[r % len(vs)]))
        items.append(row)
    B = [bound(sum(row, [])) for row in items]; w = max(np.ptp(bound(cs)[:, 0]) for row in items for cs in row) * 1.12; W = nf * w; gap = .10 * w; tot = cols * W + (cols - 1) * gap; pw = int(arg('--width', 2400 if cols == 2 else 1500)); lh = 34 / pw * tot; v = lambda b: b[:, 2] * ce + b[:, 1] * se; lab = []; cum = [0.] * cols
    gm = look.ground_mat('g', *(('#BFE0EE', '#93BBD8') if id == 'koi' else ('#F4ECDD', '#C9BDD0')))
    for r, row in enumerate(items):
        c, k = divmod(r, per); x0 = c * (W + gap); hi = float(v(B[r]).max()); lo = min(float(v(B[r]).min()), 0) - .06 * w; tp = -cum[c]; z = (tp - lh - hi) / ce; cum[c] += hi - lo + lh + .03 * w; q = P.cat['clips'][want[r]]
        for i, cs in enumerate(row):
            b = bound(cs); mid = (b[:, 0].max() + b[:, 0].min()) / 2
            for o in cs: o.matrix_world = P.Matrix(xf(0, (x0 + (i + .5) * w - mid, 0, z)).tolist()) @ o.matrix_world
        d = .5 * w
        if id == 'duck': water(P, x0, x0 + W, z, d, z + float(B[r][:, 2].min()) - .06 * w)
        elif want[r] == 'breach': water(P, x0, x0 + W, z, d, z + float(B[r][:, 2].min()) - .03 * w, '#B9C6FF', '#7C8FE8')
        elif id != 'whale_sky' and want[r] != 'fly': floor(bpy, look, x0, x0 + W, z - .0006, w * (.95 if id == 'koi' else .55), gm)
        lab.append((x0, tp, f"{want[r]}  {q['frames']} 帧{'  循环' if q['loop'] else ''}" + (f"  {P.cat['pace'][want[r]]} m/s" if want[r] in P.cat.get('pace', {}) else '')))
    H = max(cum); ph = int(pw * H / tot); cz = -H / 2 / ce; look.camera((tot / 2, -20 * ce * P.far, cz + 20 * se * P.far), (tot / 2, 0, cz), ortho=max(tot, H)); p = str(PRE / f'{id}_clips.jpg'); look.shoot(p, pw, ph, 6)
    look.label(p, [(int(x / tot * pw) + 8, int(-t_ / H * ph) + 4, t) for x, t_, t in lab], 22, fill=P.ink); print(id, 'clips', f'{time.time() - t0:.0f}s', flush=True)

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

# ------------------------------------------------------------------ 场景
def solid(bpy, name, V, F, mat, line=None, look=None):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(map(float, v)) for v in V], [], F); me.materials.append(mat); o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    if line: look.outline(o, *line)
    return o
def block(bpy, look, lo, hi, mat, rg, bev=.012, jit=.004, line=(.0022, '#7F7089')):
    """一块倒了角、手工凿得不太齐的石头。"""
    import bmesh; bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.); lo, hi = np.array(lo, float), np.array(hi, float)
    for v in bm.verts: v.co = tuple((lo + hi) / 2 + np.array(v.co) * (hi - lo) + rg.uniform(-jit, jit, 3))
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bev, segments=2, profile=.6, affect='EDGES'); me = bpy.data.meshes.new('stone'); bm.to_mesh(me); bm.free(); me.materials.append(mat); o = bpy.data.objects.new('stone', me); bpy.context.scene.collection.objects.link(o)
    if line: look.outline(o, *line)
    return o
def tuftgrass(bpy, look, at, h, rg, mats, n=9):
    V, F = [], []
    for i in range(n): a = rg.uniform(0, 2 * math.pi); d = np.array([math.cos(a), math.sin(a), 0]); w = np.array([-d[1], d[0], 0]) * h * .10; k = rg.uniform(.6, 1.1) * h; b = np.array(at) + d * h * .12; j = len(V); V += [b - w, b + w, b + d * k * .22 + w * .7 + [0, 0, k * .62], b + d * k * .22 - w * .7 + [0, 0, k * .62], b + d * k * .55 + [0, 0, k]]; F += [(j, j + 1, j + 2, j + 3), (j + 3, j + 2, j + 4)]
    return solid(bpy, 'grass', V, F, mats[int(rg.integers(len(mats)))])
def dim(look, h, night): return h if not night else '#%02X%02X%02X' % tuple(int(round(255 * float(v * t))) for v, t in zip(look.hexc(h), (.34, .40, .70)))
def steps(_, night=False):
    """六只猫在石阶上的合影：趴着睡的、舔爪的、坐着的、伸懒腰的、叫的、走过来的。"""
    P = Pet('cat'); bpy, look = P.bpy, P.look; t0 = time.time(); rg = np.random.default_rng(7); H, D, n, X = .165, .47, 4, 1.62; q = lambda h: dim(look, h, night)
    bpy.context.scene.world.node_tree.nodes['Background'].inputs[0].default_value = (*look.hexc('#2A3468' if night else '#CFE6F3'), 1)
    lx, ly, lz = -.60, 3 * D + .26, n * H; look.GLOW = ((lx, ly - .05, lz + .10), 1.30, (2.55, 1.86, .92)) if night else None
    st = [look.ground_mat(f's{i}', q(a), q(b), q(c)) for i, (a, b, c) in enumerate((('#F0E6D6', '#B6A9C8', '#D3C6C4'), ('#E8DDCF', '#AEA2C2', '#CABDC0'), ('#F6EDDF', '#BDB0CE', '#DACDCA'), ('#E1D8CF', '#A99EBF', '#C4B9BF')))]; gr = [look.toon(f'g{i}', q(a), q(b), ao=False) for i, (a, b) in enumerate((('#8FBF6B', '#5F8F7A'), ('#A9CE74', '#6E9C7C'), ('#76AE72', '#4F8278')))]
    floor(bpy, look, -6, 6, -.012, 8, look.ground_mat('pave', q('#D9CBC2'), q('#A99CBB')))
    for k in range(-1, n + 1):   # 每级由几块石头拼成；-1 是台阶前的铺地
        x = -X - rg.uniform(0, .2); z = (k + 1) * H
        while x < X:
            w = rg.uniform(.42, .72); lo, hi = ((x, k * D, z - H - .02), (x + w - .008, (k + 1) * D + .05, z)) if k >= 0 else ((x, -D * 1.9, -.05), (x + w - .008, -.01, .0))
            if k < n: block(bpy, look, lo, hi, st[int(rg.integers(4))], rg)
            x += w
        if 0 <= k < n:
            for _ in range(5): tuftgrass(bpy, look, (rg.uniform(-X, X), k * D - .012, z - H), rg.uniform(.05, .10), rg, gr)
    for sg in (-1, 1):   # 两侧的石栏
        for k in range(n + 1): block(bpy, look, (sg * (X + .13) - .13, (k - .55) * D, -.02), (sg * (X + .13) + .13, (k + .45) * D - .006, (k + .4) * H + .22), st[int(rg.integers(4))], rg, .02)
    wall = look.ground_mat('wall', q('#F9F1E4'), q('#C9BCD6')); block(bpy, look, (-6, n * D + .55, 0), (6, n * D + .75, 3.2), wall, rg, .01, 0, None); wd = [look.ground_mat(f'dado{i}', q(a), q(b)) for i, (a, b) in enumerate((('#C89A7C', '#8E6C80'), ('#BF9074', '#87667A'), ('#D1A587', '#957288')))]
    for i in range(26): block(bpy, look, (-3.9 + i * .3, n * D + .50, 0), (-3.9 + i * .3 + .292, n * D + .56, n * H + .36), wd[int(rg.integers(3))], rg, .006, .001, (.0018, '#7A5A62'))
    block(bpy, look, (-4, n * D + .47, n * H + .35), (4, n * D + .58, n * H + .40), wd[2], rg, .008, 0, (.0018, '#7A5A62')); block(bpy, look, (-X - .4, n * D - .02, 0), (X + .4, n * D + .6, n * H), st[2], rg)
    wood = look.ground_mat('wood', q('#8A6250'), q('#5E4458')); paper = look.toon('paper', '#FFE3A0' if night else '#FFF3D9', '#FFE3A0' if night else '#D9CBD6', flat=night, ao=False)   # 纸灯笼
    block(bpy, look, (lx - .062, ly - .062, lz + .03), (lx + .062, ly + .062, lz + .21), paper, rg, .004, 0, None)
    for z0, z1, w in ((0, .032, .078), (.205, .235, .086), (.235, .250, .050)): block(bpy, look, (lx - w, ly - w, lz + z0), (lx + w, ly + w, lz + z1), wood, rg, .005, 0, (.0018, '#5A4450'))
    for a, b in ((-1, -1), (1, -1), (-1, 1), (1, 1), (0, -1)): block(bpy, look, (lx + a * .064 - .005, ly + b * .064 - .005, lz + .02), (lx + a * .064 + .005, ly + b * .064 + .005, lz + .21), wood, rg, .002, 0, None)
    for clip, f, v, yaw, x, y, lv, col in (('sit', 26, 'calico', 14, .04, .24, 1, True), ('sleep', 20, 'orange', -80, -.66, .24 + 2 * D, 3, False), ('groom', 30, 'white', -38, .56, .22 + D, 2, False), ('walk', 5, 'orange', 34, -.62, -.30, 0, True), ('stretch', 42, 'calico', -50, .74, -.36, 0, False), ('sit', 70, 'black', 10, -.06, .24 + 2 * D, 3, True), ('meow', 17, 'white', -36, .62, .26 + 3 * D, 4, False)):
        P.pose(clip, f); P.put(xf(yaw, (x, y, lv * H)), v, hide=() if col else ('Collar',), night=night)
    look.camera((-.85, -4.6, 1.60), (.03, .60, .405), fov=27); look.shoot(str(PRE / ('steps_night.jpg' if night else 'steps.jpg')), 1600, 1000, 12); print('猫', 'sheet 合影', f'{time.time() - t0:.0f}s', flush=True)
def steps_night(_): steps(_, True)

def sky(_):
    """夜里的空中小鲸：发光边、体内的星座，一前一后两只加一只跃起的。"""
    P = Pet('whale_sky'); bpy, look = P.bpy, P.look; t0 = time.time(); rg = np.random.default_rng(5); bpy.context.scene.world.node_tree.nodes['Background'].inputs[0].default_value = (*look.hexc('#26306A'), 1); w = look.toon('star', '#F4F0FF', '#F4F0FF', flat=True); V, F = [], []
    for i in range(260): p = np.array([rg.uniform(-9, 9), 9, rg.uniform(-4.2, 5.2)]); r = rg.uniform(.008, .026); j = len(V); V += [p + [-r, 0, 0], p + [0, 0, -r], p + [r, 0, 0], p + [0, 0, r]]; F.append((j, j + 1, j + 2, j + 3))
    solid(bpy, 'stars', V, F, w)
    for clip, f, yaw, pitch, loc in (('swim', 14, -76, 0, (-1.70, 0, -.95)), ('swim', 60, 78, 0, (-.20, 5.2, 1.15)), ('breach', 44, 66, 0, (2.35, .4, -2.05))): P.pose(clip, f); P.put(xf(yaw, loc, pitch=pitch), night=True)
    look.camera((0, -13, .5), (0, 0, .25), fov=30); look.shoot(str(PRE / 'sky_night.jpg'), 1600, 900, 16); print('鲸', 'sheet 夜空', f'{time.time() - t0:.0f}s', flush=True)

def pond(_):
    """俯视：池子里的锦鲤和水面上的鸭子。"""
    P = Pet('koi'); bpy, look = P.bpy, P.look; t0 = time.time(); rg = np.random.default_rng(9); bpy.context.scene.world.node_tree.nodes['Background'].inputs[0].default_value = (*look.hexc('#8CC6D6'), 1); floor(bpy, look, -4, 4, -.62, 8, look.ground_mat('bed', '#7FBFC9', '#5B97B4')); st = [look.ground_mat(f'p{i}', a, b) for i, (a, b) in enumerate((('#A7CFC9', '#78A9B8'), ('#93C2C6', '#6B9DB3'), ('#B9D8CC', '#86B1BA')))]
    for i in range(46): r = rg.uniform(.05, .15); x, y = rg.uniform(-1.9, 1.9), rg.uniform(-1.3, 1.3); block(bpy, look, (x - r, y - r * .8, -.66), (x + r, y + r * .8, -.62 + r * .35), st[i % 3], rg, r * .45, r * .12, None)
    vs = ('kohaku', 'sanke', 'ogon')
    for i, (x, y, yaw, z) in enumerate(((-1.02, .22, 118, -.32), (-.46, -.30, 150, -.26), (.26, .30, 60, -.36), (.62, -.10, 205, -.28), (-1.10, -.46, 40, -.40), (.36, -.62, 95, -.34), (1.18, .52, 250, -.38))): P.pose('swim', int(i * 9.3) % 64); P.put(xf(yaw, (x, y, z)), vs[i % 3])
    m = look.toon('surf', '#BFE8F0', '#BFE8F0', alpha=.26, flat=True); floor(bpy, look, -4, 4, 0, 8, m); D = Pet('duck', append=True)
    for f, x, y, yaw, c in ((4, .98, -.52, 215, 'swim'), (34, -.46, .40, 128, 'idle')): D.pose(c, f); D.put(xf(yaw, (x, y, 0)))
    pad = [look.toon(f'pad{i}', a, b, ao=False) for i, (a, b) in enumerate((('#8CC98A', '#5E9A8C'), ('#A5D68F', '#74AB92')))]
    for i, (x, y, r) in enumerate(((-1.42, .62, .17), (-1.22, .80, .12), (1.42, -.10, .19), (1.62, .16, .13), (-1.55, -.10, .11), (.32, .84, .14), (1.36, .86, .16))): a = np.linspace(.32, 2 * math.pi - .02, 26) + rg.uniform(0, 6); solid(bpy, 'pad', [(x, y, .006)] + [(x + r * math.cos(q), y + r * math.sin(q), .010) for q in a], [(0, j + 1, j + 2) for j in range(25)], pad[i % 2], (.0022, '#4F7F72'), look)
    look.camera((0, -1.5, 5.2), (0, -.02, -.12), fov=30); look.shoot(str(PRE / 'pond_top.jpg'), 1600, 1000, 16); print('池', 'sheet 俯视', f'{time.time() - t0:.0f}s', flush=True)

def family(_, white=False):
    """全员按真实比例站在一起。"""
    kw = dict(white=True, line=False) if white else {}; P = Pet('dog'); bpy, look = P.bpy, P.look; t0 = time.time(); bpy.context.scene.world.node_tree.nodes['Background'].inputs[0].default_value = (*look.hexc('#E9EDF3' if white else '#CFE6F3'), 1); floor(bpy, look, -5, 5, -.001, 6, look.ground_mat('g', '#F4ECDD', '#C9BDD0'))
    def add(id, *rows):
        Q = P if id == 'dog' else Pet(id, append=True)
        for clip, f, v, yaw, x, y, z in rows: Q.pose(clip, f); [setattr(o, 'visible_shadow', id != 'whale_sky') for o in Q.put(xf(yaw, (x, y, z)), v, wire=.0006 * Q.sc if white else False, **kw)]
    add('dog', ('sit', 20, 'red', 24, -1.78, .10, 0), ('idle', 10, 'black', -42, 1.66, .34, 0)); add('cat', ('sit', 26, 'calico', 12, -1.16, .02, 0), ('idle', 44, 'orange', -52, -.52, .34, 0), ('groom', 30, 'white', -30, .10, .10, 0), ('walk', 5, 'black', -58, .86, .52, 0))
    add('pigeon', ('idle', 0, 'grey', 40, -.80, -.34, 0), ('peck', 26, 'white', -50, -.34, -.42, 0)); add('crow', ('idle', 40, None, -48, 1.12, -.24, 0)); add('sparrow', ('idle', 0, None, 25, -1.46, -.42, 0), ('hop', 5, None, -35, -1.28, -.50, 0), ('idle', 60, None, -10, .02, -.46, 0)); add('gull', ('idle', 0, None, -58, 1.72, -.40, 0), ('fly', 4, None, -60, 1.62, .5, 1.06))
    if white: add('koi', ('swim', 10, None, 70, -1.86, -.56, 0)); add('duck', ('swim', 4, None, -50, .52, -.46, .125))
    else: solid(bpy, 'puddle', [(.52 + .32 * math.cos(a), -.46 + .17 * math.sin(a), .0004) for a in np.linspace(0, 6.2832, 40)[:-1]], [tuple(range(39))], look.toon('pud', '#A9DDF0', '#A9DDF0', flat=True)); add('duck', ('idle', 30, None, -50, .52, -.46, .0012))
    add('whale_sky', ('swim', 20, None, -76, -.42, .9, .80)); look.camera((0, -20 * math.cos(math.radians(9)), 1.00 + 20 * math.sin(math.radians(9))), (0, 0, 1.00), ortho=4.30); look.shoot(str(PRE / ('white.jpg' if white else 'family.jpg')), 1920, 1180, 10); print('全员', 'sheet ' + ('白模' if white else '合影'), f'{time.time() - t0:.0f}s', flush=True)
def white(_): family(_, True)

def main():
    what = arg('--what', 'sheet,clips,steps,steps_night,sky,pond,family,white').split(','); ids = arg('--only', ','.join(i for i in IDS if (TMP / f'{i}.blend').exists())).split(',')
    if '--job' in sys.argv: k, id = arg('--job').split(':'); globals()[k](id); return
    jobs = [f'{k}:{i}' for i in ids for k in what if k in ('sheet', 'clips')] + [f'{k}:all' for k in what if k in globals() and k not in ('sheet', 'clips')]; live = []; bad = 0
    while jobs or live:
        while jobs and len(live) < 4: live.append(subprocess.Popen([sys.executable, str(HERE / 'preview.py'), *sys.argv[1:], '--job', jobs.pop(0)], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True))
        p = live.pop(0); o = p.communicate()[0]; bad += p.returncode != 0; print('\n'.join(l for l in o.splitlines() if ' sheet ' in l or ' clips ' in l or l.startswith('预览')) if p.returncode == 0 else o[-1800:], flush=True)
    if bad: sys.exit('预览有失败')
if __name__ == '__main__': main()
