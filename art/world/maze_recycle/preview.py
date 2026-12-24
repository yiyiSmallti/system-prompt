"""预览渲染：两段平涂（N·L 硬边），亮=color×贴图，暗=shade×贴图，乘顶点色 R。雾和扫描线只用于预览。"""
import bpy, math, json
import numpy as np
from mathutils import Vector
import geo as G

SUN = Vector((-0.46, -0.58, 0.67)).normalized()
MATERIALS = {
 'M_Floor':  {'kind': 'ground', 'color': '#F2FAF4', 'shade': '#9CA9CE', 'tex': 'floor.png', 'night': 0},
 'M_Trim':   {'kind': 'opaque', 'color': '#F4FBF6', 'shade': '#A3AED6', 'tex': 'trim.png', 'night': 0},
 'M_Bale':   {'kind': 'opaque', 'color': '#FFFCF4', 'shade': '#9FA1D2', 'tex': 'bale.png', 'night': 0},
 'M_Junk':   {'kind': 'opaque', 'color': '#FFFCF4', 'shade': '#A0A2D2', 'tex': 'junk.png', 'night': 0},
 'M_Paint':  {'kind': 'opaque', 'color': '#FFFDF6', 'shade': '#9CA3D2', 'tex': 'paint.png', 'night': 0},
 'M_Screen': {'kind': 'sign', 'color': '#FFFFFF', 'shade': '#C9D2EE', 'tex': 'screen.png', 'night': 1.4},
 'M_Lamp':   {'kind': 'lamp', 'color': '#FFFFFF', 'shade': '#FFFFFF', 'tex': 'paint.png', 'night': 2.6},
 'M_Glass':  {'kind': 'glass', 'color': '#A9E8D8', 'shade': '#6FA9C4', 'alpha': 0.28, 'night': 0.2},
 'M_Bubble': {'kind': 'glass', 'color': '#C9E4FF', 'shade': '#B79BE8', 'alpha': 0.34, 'night': 0.5},
 'M_Decal':  {'kind': 'cutout', 'color': '#FFFFFF', 'shade': '#9CA3CE', 'tex': 'decal.png', 'night': 0},
 'M_Sludge': {'kind': 'water', 'color': '#7FEBB0', 'shade': '#3D9C86', 'alpha': 0.94, 'tex': 'sludge.png', 'night': 0.7},
}
def lin(c):
    c = np.array([int(c[i:i+2], 16) for i in (1, 3, 5)])/255; return tuple(np.where(c <= .04045, c/12.92, ((c+.055)/1.055)**2.4))+(1.0,)

def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True); s = bpy.context.scene; s.unit_settings.system = 'METRIC'; s.unit_settings.scale_length = 1; return s

def materials(texdir, night=False, clay=False, fog=1.0, fogc='#2F6468', dens=(26, 150), backface=False, tag=''):
    """给每个材质名建一套平涂节点。"""
    out = {}
    for name, d in MATERIALS.items():
        m = bpy.data.materials.get(name) or bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); N, L = nt.nodes.new, nt.links.new
        def node(t, **k):
            n = N(t)
            for a, b in k.items(): setattr(n, a, b)
            return n
        geo = N('ShaderNodeNewGeometry'); dot = node('ShaderNodeVectorMath', operation='DOT_PRODUCT'); dot.inputs[1].default_value = SUN; L(geo.outputs['Normal'], dot.inputs[0])
        step = node('ShaderNodeMath', operation='GREATER_THAN'); step.inputs[1].default_value = .06; L(dot.outputs['Value'], step.inputs[0])
        cs, ss = lin(d['color']), lin(d['shade'])
        if night: cs, ss = tuple(c*.30*q for c, q in zip(cs, (.62, .80, 1.0)))+(1,), tuple(c*.34*q for c, q in zip(ss, (.55, .72, 1.0)))+(1,); cs = cs[:3]+(1,); ss = ss[:3]+(1,)
        mx = node('ShaderNodeMix', data_type='RGBA'); mx.inputs[6].default_value = ss; mx.inputs[7].default_value = cs; L(step.outputs[0], mx.inputs[0]); col = mx.outputs[2]
        texn = None
        if d.get('tex') and not clay:
            texn = N('ShaderNodeTexImage'); texn.image = bpy.data.images.load(str(texdir/d['tex']), check_existing=True); mu = node('ShaderNodeMix', data_type='RGBA', blend_type='MULTIPLY'); mu.inputs[0].default_value = 1; L(col, mu.inputs[6]); L(texn.outputs['Color'], mu.inputs[7]); col = mu.outputs[2]
        if clay: mx.inputs[6].default_value = lin('#9AA3C0'); mx.inputs[7].default_value = lin('#F3F1EC')
        vc = node('ShaderNodeVertexColor', layer_name='Col'); sep = N('ShaderNodeSeparateColor'); L(vc.outputs['Color'], sep.inputs[0])
        if d['kind'] not in ('lamp', 'glass') or clay:
            ao = node('ShaderNodeMix', data_type='RGBA', blend_type='MULTIPLY'); ao.inputs[0].default_value = 1; L(col, ao.inputs[6]); L(sep.outputs[0], ao.inputs[7]); col = ao.outputs[2]   # 顶点色节点读出来已经是线性值，直接乘就等于游戏里的 Gamma 空间乘法
        if night and d.get('night') and not clay:
            em = node('ShaderNodeMix', data_type='RGBA', blend_type='ADD'); em.inputs[0].default_value = 1; L(col, em.inputs[6]); sc = node('ShaderNodeVectorMath', operation='SCALE'); k = min(1.15, .55+.28*d['night']); sc.inputs[3].default_value = k
            if texn: L(texn.outputs['Color'], sc.inputs[0])
            else: sc.inputs[0].default_value = lin(d['color'])[:3]
            if d['kind'] == 'sign':                            # B 随机：少数屏幕夜里是灭的
                th = node('ShaderNodeMath', operation='LESS_THAN'); th.inputs[1].default_value = .79; L(sep.outputs[2], th.inputs[0]); ml = node('ShaderNodeMath', operation='MULTIPLY'); ml.inputs[1].default_value = k; L(th.outputs[0], ml.inputs[0]); L(ml.outputs[0], sc.inputs[3])
            L(sc.outputs[0], em.inputs[7]); col = em.outputs[2]
        if fog:                                              # 距离雾，横向扫描线
            cam = N('ShaderNodeCameraData'); mr = node('ShaderNodeMapRange', interpolation_type='SMOOTHSTEP'); mr.inputs[1].default_value = dens[0]*.35; mr.inputs[2].default_value = dens[1]; mr.inputs[4].default_value = .86*fog; L(cam.outputs['View Distance'], mr.inputs[0])
            tc = N('ShaderNodeTexCoord'); sx = N('ShaderNodeSeparateXYZ'); L(tc.outputs['Window'], sx.inputs[0]); w = node('ShaderNodeMath', operation='MULTIPLY'); w.inputs[1].default_value = 2*math.pi*150; L(sx.outputs[1], w.inputs[0]); sn = node('ShaderNodeMath', operation='SINE'); L(w.outputs[0], sn.inputs[0])
            ma = node('ShaderNodeMath', operation='MULTIPLY_ADD'); ma.inputs[1].default_value = .10; ma.inputs[2].default_value = 1; L(sn.outputs[0], ma.inputs[0]); fm = node('ShaderNodeMath', operation='MULTIPLY', use_clamp=True); L(mr.outputs[0], fm.inputs[0]); L(ma.outputs[0], fm.inputs[1])
            fx = node('ShaderNodeMix', data_type='RGBA'); fc = lin(fogc); fx.inputs[7].default_value = tuple(v*(.4 if night else 1) for v in fc[:3])+(1,); L(fm.outputs[0], fx.inputs[0]); L(col, fx.inputs[6]); col = fx.outputs[2]
        if backface: bk = node('ShaderNodeMix', data_type='RGBA'); bk.inputs[7].default_value = (1, 0, 1, 1); L(geo.outputs['Backfacing'], bk.inputs[0]); L(col, bk.inputs[6]); col = bk.outputs[2]
        e = N('ShaderNodeEmission'); L(col, e.inputs[0]); sh = e.outputs[0]; o = N('ShaderNodeOutputMaterial')
        if not clay and (d['kind'] == 'glass' or d['kind'] == 'cutout'):
            tr = N('ShaderNodeBsdfTransparent'); ms = N('ShaderNodeMixShader'); L(tr.outputs[0], ms.inputs[1]); L(sh, ms.inputs[2])
            if d['kind'] == 'cutout': gt = node('ShaderNodeMath', operation='GREATER_THAN'); gt.inputs[1].default_value = .5; L(texn.outputs['Alpha'], gt.inputs[0]); L(gt.outputs[0], ms.inputs[0])
            else:                                            # 玻璃边缘更实一点
                lw = N('ShaderNodeLayerWeight'); lw.inputs[0].default_value = .35; ad = node('ShaderNodeMath', operation='MULTIPLY_ADD', use_clamp=True); ad.inputs[1].default_value = .55; ad.inputs[2].default_value = d['alpha']*.6; L(lw.outputs['Facing'], ad.inputs[0]); L(ad.outputs[0], ms.inputs[0])
            sh = ms.outputs[0]
        L(sh, o.inputs[0]); out[name] = m
    return out

def mesh(name, p, mats, origin=(0, 0, 0), ao=None):
    """Part → Blender 网格。只带用到的材质槽。"""
    used = sorted(set(p.m.tolist())); me = bpy.data.meshes.new(name); v = p.v-np.asarray(origin, float); n = len(p.f)
    me.vertices.add(len(v)); me.vertices.foreach_set('co', v.astype(np.float32).ravel()); me.loops.add(n*3); me.loops.foreach_set('vertex_index', p.f.astype(np.int32).ravel()); me.polygons.add(n); me.polygons.foreach_set('loop_start', np.arange(n, dtype=np.int32)*3)
    for u in used: me.materials.append(mats[G.MATS[u]])
    lut = np.zeros(len(G.MATS), np.int32); lut[used] = np.arange(len(used)); me.polygons.foreach_set('material_index', lut[p.m]); me.polygons.foreach_set('use_smooth', p.s)
    uv = me.uv_layers.new(name='UVMap'); uv.data.foreach_set('uv', p.uv.astype(np.float32).ravel()); me.update(calc_edges=True); me.validate()
    a = me.color_attributes.new('Col', 'BYTE_COLOR', 'CORNER'); c = np.ones((n*3, 4), np.float32); c[:, 0] = 1 if ao is None else ao; c[:, 1] = p.g[p.f.ravel()]; c[:, 2] = np.repeat(p.b, 3); a.data.foreach_set('color_srgb', c.ravel()); me.color_attributes.active_color = a
    me.set_sharp_from_angle(angle=math.radians(38)); o = bpy.data.objects.new(name, me); o.location = origin; bpy.context.scene.collection.objects.link(o); return o

def sky(top='#183640', low='#4C8C86', night=False):
    w = bpy.data.worlds.get('Sky') or bpy.data.worlds.new('Sky'); bpy.context.scene.world = w; w.use_nodes = True; nt = w.node_tree; nt.nodes.clear(); N, L = nt.nodes.new, nt.links.new
    tc = N('ShaderNodeTexCoord'); s = N('ShaderNodeSeparateXYZ'); L(tc.outputs['Generated'], s.inputs[0]); r = N('ShaderNodeValToRGB'); r.color_ramp.elements[0].position = .0; k = .35 if night else 1
    r.color_ramp.elements[0].color = tuple(v*k for v in lin(low)[:3])+(1,); r.color_ramp.elements[1].position = .62; r.color_ramp.elements[1].color = tuple(v*k for v in lin(top)[:3])+(1,); L(s.outputs[2], r.inputs[0])
    sx = N('ShaderNodeSeparateXYZ'); L(tc.outputs['Window'], sx.inputs[0]); m = N('ShaderNodeMath'); m.operation = 'MULTIPLY'; m.inputs[1].default_value = 2*math.pi*150; L(sx.outputs[1], m.inputs[0]); q = N('ShaderNodeMath'); q.operation = 'SINE'; L(m.outputs[0], q.inputs[0]); a = N('ShaderNodeMath'); a.operation = 'MULTIPLY_ADD'; a.inputs[1].default_value = .06; a.inputs[2].default_value = 1; L(q.outputs[0], a.inputs[0])
    b = N('ShaderNodeBackground'); L(r.outputs[0], b.inputs[0]); L(a.outputs[0], b.inputs[1]); o = N('ShaderNodeOutputWorld'); L(b.outputs[0], o.inputs[0])

def camera(pos, look, lens=24, ortho=None):
    s = bpy.context.scene; c = bpy.data.objects.get('Cam')
    if not c: c = bpy.data.objects.new('Cam', bpy.data.cameras.new('Cam')); s.collection.objects.link(c)
    c.location = pos; d = Vector(look)-Vector(pos); c.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler() if ortho is None else (0, 0, 0); c.data.lens = lens; c.data.clip_end = 600; c.data.clip_start = .05; c.data.type = 'PERSP' if ortho is None else 'ORTHO'
    if ortho: c.data.ortho_scale = ortho
    s.camera = c

def render(path, pos, look, lens=24, res=(1280, 720), samples=10, fog=None, backface=False, ortho=None):
    s = bpy.context.scene
    if not s.world: sky()
    camera(pos, look, lens, ortho); r = s.render; r.engine = 'CYCLES'; c = s.cycles; c.device = 'CPU'; c.samples = samples; c.use_denoising = False; c.use_adaptive_sampling = False; c.max_bounces = 0; c.transparent_max_bounces = 14; c.seed = 0
    r.resolution_x, r.resolution_y = res; r.film_transparent = False; r.image_settings.file_format = 'JPEG'; r.image_settings.quality = 91; s.view_settings.view_transform = 'Standard'; s.view_settings.look = 'None'; r.filepath = str(path); bpy.ops.render.render(write_still=True)

# ───────────────────────── 机位 ─────────────────────────
E = 1.6                                                          # 人眼高
SHOTS = {                                                        # 名字: (位置, 看向, 镜头, 活动件姿势)
 'entry':   ((-2.2, 1.0, E), (.3, 20, 5.6), 20, {}),
 'plaza':   ((9.6, 16.6, E), (-2.0, 29, 6.2), 18, {'A_GateS1': 1}),
 'yard':    ((-32.4, 12.2, E), (-30.6, 26, 3.6), 19, {}),
 'lookout': ((-51.8, 38.2, 4+E), (-26, 22, 4.4), 22, {}),
 'valley':  ((64.6, 38.0, E), (40, 32.6, 3.6), 20, {}),
 'canal':   ((-3.4, 44.2, E), (1.4, 60, 7.2), 18, {}),
 'sewer':   ((-37.5, 53.8, -4+E), (-6, 62, 1.6), 20, {}),
 'northup': ((49.5, 67.2, 4+E), (24, 60.6, 6.0), 20, {'A_Bridge2': 1, 'A_Bar2N': 1, 'A_Bar2S': 1}),
 'aisle':   ((49.4, 104.0, E), (48.6, 126, 3.0), 22, {}),
 'crt':     ((34.6, 100.4, E), (28.4, 110.5, 5.6), 18, {}),
 'phones':  ((-30.0, 131.4, E), (-52, 134.8, 2.8), 20, {}),
 'tree':    ((-41.0, 101.4, E), (-41.6, 117, 6.2), 18, {}),
 'tapes':   ((-65.6, 127.0, E), (-64.6, 104, 1.6), 22, {}),
 'ante':    ((3.8, 89.9, E), (-1.2, 104, 6.0), 18, {}),
 'boss':    ((-3.6, 104.4, E), (2.0, 122, 7.0), 17, {'A_JawUp': 1, 'A_JawDown': 1}),
}
IDLE = {'A_BinLid': .82, 'A_BossPlate': .3, 'A_Press1': .1, 'A_Press2': .85, 'A_Press3': .5, 'A_Crane': .55, 'A_Bubble404': .5}
PROP = dict(vending_a=(1.15, .75, 1.83), vending_b=(1.15, .75, 1.83), bench_wood=(1.6, .6, .8), bench_stone=(1.8, .5, .45), bins=(1.2, .5, 1), mailbox=(.5, .5, 1.35), phone_booth=(.95, .95, 2.3), a_board=(.6, .6, .9), cone=(.3, .3, .7), ac_unit=(.8, .35, .6), notice_board=(1.8, .2, 2), crates=(.9, .6, .9), boxes=(1, .8, .8), gacha=(1.2, .45, 1.3), claw_machine=(1, 1, 1.95))
PCOL = dict(cone='orange', crates='rust3', boxes='cream1', vending_a='sky', vending_b='coral', bench_wood='rust2', bench_stone='steel', bins='grn1', mailbox='red', phone_booth='coral', a_board='cream3', ac_unit='cream3', notice_board='rust2', gacha='pink', claw_machine='violet')

def stand_ins(layout, atlas, mats):
    """公共道具用同尺寸方块代替，只出现在预览里。"""
    import kit
    kit.init(atlas); q = []
    for p in layout['props']:
        w, d, h = PROP[p['id']]; x, z, y = p['pos']; q.append(G.box(w, d, h, kit.P(PCOL[p['id']]), kit.P('cream4'), b=.04).at(0, -d/2).at(x, y, z, 180-p['yaw']))
    return mesh('StandIns', G.join(q), mats)

def pose(rig, over):
    from mathutils import Matrix
    for n, m in rig.items():
        o = bpy.data.objects.get(n)
        if not o: continue
        t = over.get(n, IDLE.get(n, 0)); ax = Vector(m['axis']).normalized(); loc = Vector(m['o'])
        o.matrix_world = Matrix.Translation(loc+ax*m['amount']*t) if m['kind'] == 'slide' else Matrix.Translation(loc)@Matrix.Rotation(math.radians(m['amount']*t), 4, ax)

def sheet(files, out, cols=3, w=880):
    from PIL import Image
    ims = [Image.open(f).convert('RGB') for f in files]; ims = [i.resize((w, int(i.height*w/i.width)), Image.LANCZOS) for i in ims]; h = max(i.height for i in ims); rows = (len(ims)+cols-1)//cols; S = Image.new('RGB', (cols*w, rows*h), (20, 20, 20))
    for k, i in enumerate(ims): S.paste(i, ((k % cols)*w, (k//cols)*h))
    S.save(out, quality=90)

FINAL = [('01_entry', 'entry', ''), ('02_plaza', 'plaza', ''), ('03_valley', 'valley', ''), ('04_canal404', 'canal', ''), ('05_tapes', 'tapes', ''), ('06_crt', 'crt', ''), ('07_tree', 'tree', ''), ('08_boss', 'boss', ''),
         ('09_night_plaza', 'plaza', 'night'), ('10_night_crt', 'crt', 'night'), ('11_top', None, 'top'), ('12_clay', 'canal', 'clay')]
def final(here, out, dst, part=None):
    """终稿图：白天人眼高度 8 张、夜景 2 张、俯视 1 张、白模 1 张，再画平面图。分两个进程渲。"""
    import subprocess, sys
    if part is None:
        dst.mkdir(exist_ok=True); ps = [subprocess.Popen([sys.executable, str(here/'preview.py'), 'final', str(k)]) for k in (0, 1)]; bad = [p.wait() for p in ps]; assert not any(bad), bad
        import drawplan; drawplan.main(dst/'plan.png'); return
    bpy.ops.wm.open_mainfile(filepath=str(here/f'{here.name}.blend')); R = json.loads(bpy.context.scene['atlas']); rig = json.loads(bpy.context.scene['rig']); lay = json.loads((out/'layout.json').read_text()); bpy.context.scene.render.use_persistent_data = True; last = None
    for nm, shot, look in FINAL[part::2] if part < 2 else FINAL:
        if look != last or last is None: mats = materials(out/'tex', night=look == 'night', clay=look == 'clay', fog=0 if look == 'top' else 1.0)
        if last is None: stand_ins(lay, R, mats)
        last = look; sky(night=look == 'night')
        if look == 'top': pose(rig, {}); render(dst/f'{nm}.jpg', (0, 67.5, 200), (0, 67.5, 0), res=(1440, 1440), samples=16, ortho=143); continue
        p, l, f, ov = SHOTS[shot]; pose(rig, ov); render(dst/f'{nm}.jpg', p, l, f, (1280, 720), 24)

def main():
    import sys, pathlib, time
    a = sys.argv[1:]; here = pathlib.Path(__file__).resolve().parent
    if a[0] == 'final': return final(here, here.parents[2]/'game/Assets/SystemPrompt/Resources/World'/here.name, here/'preview', int(a[1]) if len(a) > 1 else None)
    if a[0] == 'draft':                                          # draft 目录 联系表名 机位,机位… [night] [back]
        d = pathlib.Path(a[1]); real = 'main' in a; bpy.ops.wm.open_mainfile(filepath=str(here/f'{here.name}.blend' if real else d/'draft.blend')); out = here.parents[2]/'game/Assets/SystemPrompt/Resources/World'/here.name if real else d/'out'; dst = d/('shots_'+a[2].split('.')[0]); dst.mkdir(parents=True, exist_ok=True); atlas = json.loads(bpy.context.scene['atlas'])      # main：看正式产物
        night = 'night' in a; mats = materials(out/'tex', night=night, clay='clay' in a, backface='back' in a); stand_ins(json.loads((out/'layout.json').read_text()), atlas, mats); rig = json.loads(bpy.context.scene['rig']); sky(night=night); fs = []; bpy.context.scene.render.use_persistent_data = True
        names = a[3].split(',')
        if names[0] == 'walk':                               # 沿主路线走一遍：walk 起始序号 张数
            import plan as PL
            path = PL.explore()['path']; legs = []; acc = 99
            for q0, q1 in zip(path, path[1:]):
                A, B = PL.N[q0], PL.N[q1]; L = math.dist(A[:2], B[:2]); acc += L
                if L < 6.5 or acc < 17: continue
                acc = 0; u = ((B[0]-A[0])/L, (B[1]-A[1])/L); k = len(legs); s = .9 if k % 2 else -.9; f = 1.2/L; legs.append('/'.join(f'{v:.2f}' for v in (A[0]+u[0]*1.2-u[1]*s, A[1]+u[1]*1.2+u[0]*s, A[2]+(B[2]-A[2])*f*(0 if abs(A[2]-B[2]) > .1 else 1)+E, A[0]+u[0]*14+u[1]*s*1.5, A[1]+u[1]*14-u[0]*s*1.5, (B[2] if abs(A[2]-B[2]) > .1 else A[2])+2.3, 19)))
            print('共', len(legs)); names = legs[int(names[1]):int(names[1])+int(names[2])]
        for n in names:
            if n in SHOTS: p, l, f, ov = SHOTS[n]
            else: v = [float(q) for q in n.split('/')]; p, l, f, ov = v[:3], v[3:6], v[6] if len(v) > 6 else 20, {}   # x/y/z/x/y/z/镜头
            t = time.time(); pose(rig, ov); fp = dst/f'{len(fs):02d}.jpg'; render(fp, p, l, f, tuple(int(q) for q in a[a.index('res')+1].split('x')) if 'res' in a else (1040, 585), 8); fs.append(fp)
        sheet(fs, d/a[2], 4 if len(fs) > 9 else 3 if len(fs) > 4 else 2, 640 if len(fs) > 9 else 880); print('ok', len(fs)); return

if __name__ == '__main__': main()
