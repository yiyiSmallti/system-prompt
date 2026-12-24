"""预览：把交付的 FBX 重新导入，按规格的两段平涂渲染（N·L 硬边，亮 = color×贴图，暗 = shade×贴图，再乘顶点色 R）。
python preview.py <房间id> <输出目录> [镜头名,镜头名…] [--night] [--white] [--size 1280x720] [--spp 12] [--threads 4] [--people]
背面剔除、镂空 0.5、玻璃按 alpha 混合都跟游戏里一样，所以反面和漏洞在这里就能看出来。"""
import sys, json, math
from pathlib import Path
import numpy as np
import bpy
from mathutils import Matrix, Vector
import kit as K, checks

# 镜头：相机位置 (x, y, z)，看向的点，水平视角
SHOTS = {
    'canteen': {
        'door': ((-.6, .7, 1.6), (.6, 12, 1.75), 82), 'window': ((3.2, 3.4, 1.6), (4.6, 12.5, 1.55), 78), 'seat': ((-6.9, 15.0, 1.6), (-4.3, 17.6, .95), 72), 'glass': ((2.9, 9.0, 1.6), (-8, 13.6, 1.75), 82),
        'slogan': ((-.2, 15.2, 1.6), (1.4, 24, 2.5), 80), 'kiosk': ((-2.0, 18.6, 1.6), (-6.6, 23.2, 1.5), 78), 'return': ((3.4, 19.3, 1.6), (8.2, 22.4, 1.35), 78), 'back': ((-.4, 20.6, 1.6), (.6, 6, 1.7), 82), 'corner': ((-2.4, 4.4, 1.6), (-6.6, .3, 1.5), 78), 'ticket': ((3.7, 1.0, 1.6), (7.0, 4.2, 1.4), 76), 'rice': ((3.3, 7.6, 1.6), (5.4, 5.7, 1.25), 66), 'kitchen': ((4.0, 11.4, 1.6), (7.8, 10.2, 1.4), 74),
        'top': ((0, 12.1, 46), 90, 38)},
    'gym': {
        'door': ((0, .8, 1.6), (0, 20, 3.4), 84), 'court': ((-6.2, 5.2, 1.6), (4, 25, 3.0), 82), 'stage': ((1.6, 18.6, 1.6), (-.4, 30, 2.7), 80), 'back': ((-.8, 25.6, 1.6), (.8, 3, 3.4), 84), 'west': ((-3.4, 15.6, 1.6), (-10.6, 9.4, 1.5), 78), 'east': ((3.4, 9.0, 1.6), (10.6, 15.4, 1.5), 78),
        'balcony': ((-9.0, 3.2, 4.95), (6, 22, 2.4), 84), 'stairs': ((-4.6, 21.8, 1.6), (-10.2, 25.8, 1.4), 80), 'vault': ((-6.1, 7.2, 1.6), (-10.8, 7.5, 1.05), 84), 'truss': ((3.4, 11.0, 1.6), (-5, 24, 8.4), 84), 'onstage': ((1.2, 30.0, 2.6), (-.6, 12, 2.2), 84), 'shoes': ((-3.2, 5.4, 1.6), (-6.2, .2, 1.4), 76), 'top': ((0, 15.6, 62), 90, 39)},
    'club_music': {
        'door': ((-.2, .4, 1.6), (2.0, 7.6, 1.15), 86), 'drums': ((2.5, 4.2, 1.55), (5.3, 6.8, .95), 72), 'window': ((2.7, 3.2, 1.6), (-.7, 8.0, 1.12), 78), 'tea': ((1.2, 5.0, 1.6), (-2.6, 6.2, 1.15), 74), 'score': ((1.6, 1.6, 1.6), (-2.6, 3.0, 1.4), 78), 'guitar': ((2.5, 3.9, 1.6), (6.8, 2.6, 1.15), 78), 'board': ((1.4, 5.0, 1.6), (3.7, 0, 1.3), 80), 'sofa': ((1.3, 5.4, 1.5), (-1.3, 7.5, .6), 66), 'photo': ((2.1, 6.35, 1.6), (2.5, 12, 1.55), 82), 'top': ((2.1, 4.1, 20), 0, 46)},
    'club_ai': {
        'door': ((.1, .35, 1.6), (-2.4, 7.4, 1.25), 84), 'pcs': ((-2.6, 6.4, 1.6), (-6.7, 2.8, 1.05), 78), 'rack': ((-1.6, 4.6, 1.6), (1.5, 8, 1.2), 74), 'board': ((-2.2, 3.4, 1.6), (2.5, 4.3, 1.5), 78), 'bench': ((-1.4, 4.2, 1.6), (-4.2, 8, 1.15), 74), 'noodle': ((-1.9, 3.8, 1.6), (1.6, .2, 1.05), 78), 'beanbag': ((-4.9, 2.2, 1.6), (-1.2, 5.6, .4), 80), 'ceiling': ((-5.2, 6.8, 1.6), (-.4, 1.6, 2.5), 84), 'top': ((-2.1, 4.1, 20), 0, 46)}}
SUN = {'canteen': (-.62, -.38, .69), 'gym': (-.55, -.45, .7), 'club_music': (.45, -.45, .77), 'club_ai': (.5, -.4, .77)}

def rgbf(h): return [int(h[i:i+2], 16) / 255 for i in (1, 3, 5)]
def material(m, d, sun, night, white):
    """在节点里照着游戏的卡通着色器算一遍。"""
    m.use_nodes = True; t = m.node_tree; N, L = t.nodes, t.links; N.clear(); out = N.new('ShaderNodeOutputMaterial')
    def node(kind, **kw):
        n = N.new(kind)
        for k, v in kw.items(): setattr(n, k, v)
        return n
    def math_(op, a, b=None, c=None):
        n = node('ShaderNodeMath', operation=op)
        for i, v in enumerate((a, b, c)):
            if v is None: continue
            if isinstance(v, (int, float)): n.inputs[i].default_value = v
            else: L.new(v, n.inputs[i])
        return n.outputs[0]
    def vm(op, a, b):
        n = node('ShaderNodeVectorMath', operation=op)
        for i, v in enumerate((a, b)):
            if isinstance(v, (tuple, list)): n.inputs[i].default_value = v
            else: L.new(v, n.inputs[i])
        return n.outputs['Value' if op == 'DOT_PRODUCT' else 'Vector']
    geo = node('ShaderNodeNewGeometry'); lit = math_('GREATER_THAN', vm('DOT_PRODUCT', geo.outputs['Normal'], tuple(sun)), 0.)
    col, sh = rgbf(d['color']), rgbf(d['shade']); alpha = None
    if white and d['kind'] not in ('glass',): col, sh = (.95, .95, .96), (.74, .73, .82)
    mx = node('ShaderNodeMix', data_type='VECTOR'); L.new(lit, mx.inputs['Factor']); mx.inputs['A'].default_value = sh; mx.inputs['B'].default_value = col; c = mx.outputs[1]
    if not white or d['kind'] in ('cutout', 'glass'):
        im = node('ShaderNodeTexImage'); im.image = bpy.data.images.load(str(K.OUT / 'tex' / d['tex']), check_existing=True); im.image.colorspace_settings.name = 'Non-Color'
        if not white: c = vm('MULTIPLY', c, im.outputs['Color'])
        if d['kind'] == 'cutout': alpha = math_('GREATER_THAN', im.outputs['Alpha'], .5)
    if d['kind'] == 'glass': alpha = float(d['alpha']) * (1. if not night or m.name.startswith('M_glass') else .45)
    a = node('ShaderNodeVertexColor', layer_name='Col'); sp = node('ShaderNodeSeparateColor'); L.new(a.outputs['Color'], sp.inputs[0]); ao = math_('SUBTRACT', math_('MULTIPLY', math_('POWER', sp.outputs[0], 1 / 2.4), 1.055), .055)
    cb = node('ShaderNodeCombineXYZ'); [L.new(ao, cb.inputs[i]) for i in range(3)]; c = vm('MULTIPLY', c, cb.outputs[0])
    if night and not white:
        q = node('ShaderNodeVertexColor', layer_name='NightLight'); nl = q.outputs['Color']; base = vm('MULTIPLY', c, nl)
        if m.name == 'M_back': base = vm('MULTIPLY', c, (.17, .20, .40))
        if d['night'] > 0: base = vm('MULTIPLY', c, tuple([min(1.12, .62 + d['night'] * .24)] * 3))
        c = base
    e = node('ShaderNodeEmission'); L.new(c, e.inputs[0]); tr = node('ShaderNodeBsdfTransparent'); mix = node('ShaderNodeMixShader'); L.new(tr.outputs[0], mix.inputs[1]); L.new(e.outputs[0], mix.inputs[2]); fr = math_('SUBTRACT', 1., geo.outputs['Backfacing'])
    if isinstance(alpha, float):  # 玻璃、热气、光束：直接相加，没有采样噪点
        w = math_('MULTIPLY', fr, alpha); L.new(w, e.inputs[1]); cc = node('ShaderNodeCombineColor'); iv = math_('SUBTRACT', 1., w); [L.new(iv, cc.inputs[i]) for i in range(3)]; L.new(cc.outputs[0], tr.inputs[0]); add = node('ShaderNodeAddShader'); L.new(tr.outputs[0], add.inputs[0]); L.new(e.outputs[0], add.inputs[1]); L.new(add.outputs[0], out.inputs[0]); return
    L.new(fr if alpha is None else math_('MULTIPLY', fr, alpha), mix.inputs[0])
    L.new(mix.outputs[0], out.inputs[0])

def night_light(objs, J):
    """夜里：很暗的蓝底，加上 json 里每盏灯的暖光，逐顶点算好写进一层预览专用的颜色。"""
    P = np.array([[l['pos'][0], l['pos'][2], l['pos'][1]] for l in J['lamps']], float).reshape(-1, 3); C = np.array([rgbf(l['color']) for l in J['lamps']]).reshape(-1, 3); R = np.array([l['range'] for l in J['lamps']], float)
    for o in objs:
        me = o.data; n = len(me.loops); vi = np.empty(n, np.int32); me.loops.foreach_get('vertex_index', vi); co = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', co); M = np.array(o.matrix_world); p = co.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]; no = np.empty(n * 3, np.float32); me.corner_normals.foreach_get('vector', no); nn = no.reshape(-1, 3) @ M[:3, :3].T; nn /= np.maximum(np.linalg.norm(nn, axis=1, keepdims=True), 1e-9); q = p[vi]; acc = np.tile(np.array([.30, .32, .50]), (n, 1))
        for lp, c, r in zip(P, C, R): d = lp - q; ln = np.linalg.norm(d, axis=1); f = np.clip(1 - ln / (r * 1.15), 0, 1) ** 1.4 * (.45 + .55 * np.clip((d * nn).sum(1) / np.maximum(ln, 1e-6) * 1.2 + .15, 0, 1)); acc += f[:, None] * c * .78
        acc = 1 - np.exp(-acc * 1.45); a = me.color_attributes.new('NightLight', 'FLOAT_COLOR', 'CORNER'); a.data.foreach_set('color', np.c_[acc, np.ones(n)].astype(np.float32).ravel())

def part_twins(o):
    """正反两片完全重合的面（树叶、布、热气）在光线追踪里会出噪点；预览时各沿法线让开 0.3 毫米。交付的模型不动。"""
    me = o.data; n = len(me.polygons); vi = np.empty(n * 3, np.int32); me.loops.foreach_get('vertex_index', vi); co = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', co); p = co.reshape(-1, 3)[vi].reshape(-1, 3, 3); tw = checks.two_sided(p)
    if not tw.any(): return
    c = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]); c /= np.maximum(np.linalg.norm(c, axis=1, keepdims=True), 1e-12); p[tw] += (c[tw] * .0003)[:, None]; no = np.empty(n * 9, np.float32); me.corner_normals.foreach_get('vector', no); uv = np.empty(n * 6, np.float32); me.uv_layers[0].uv.foreach_get('vector', uv); cl = np.empty(n * 12, np.float32); me.color_attributes['Col'].data.foreach_get('color', cl); mi = np.empty(n, np.int32); me.polygons.foreach_get('material_index', mi)
    q = bpy.data.meshes.new(me.name); q.vertices.add(n * 3); q.vertices.foreach_set('co', p.astype(np.float32).ravel()); q.loops.add(n * 3); q.loops.foreach_set('vertex_index', np.arange(n * 3, dtype=np.int32)); q.polygons.add(n); q.polygons.foreach_set('loop_start', np.arange(0, n * 3, 3, dtype=np.int32)); q.polygons.foreach_set('material_index', mi); q.polygons.foreach_set('use_smooth', np.ones(n, bool)); [q.materials.append(m) for m in me.materials]; q.update(calc_edges=True); q.uv_layers.new(name='UVMap').uv.foreach_set('vector', uv); q.color_attributes.new('Col', 'BYTE_COLOR', 'CORNER').data.foreach_set('color', cl); q.normals_split_custom_set(no.reshape(-1, 3).tolist()); o.data = q

def people(rid, J):
    """按 json 的站位和点位摆上假人（1.65 米，红鼻子朝前），只用来核对比例、座高和朝向。"""
    from kit import cat, tube, ball, puff
    K.setup(rid, 1); L = []; pos = [(s['pos'], s['yaw'], s['pose'] == 'sit', dict(staff='white', adult='slate').get(s['who'], 'azure')) for s in J['stands']] + [(s['pos'], s['yaw'], s['kind'] == 'sit', 'sakura') for s in J['spots']]
    for i, ((x, z, y), yaw, sit, m) in enumerate(pos):
        if any(math.dist((x, z, y), q[0]) < .3 for q in pos[:i]): continue
        t = 0. if sit else .82; o = [puff(.36, .2, .56, m, 3, 2.6).at(0, 0, t), ball(.115, 'peach', 10, 7, 1.12).at(0, 0, t + .7), ball(.12, 'umber', 10, 7, 1.05).at(0, .03, t + .73), ball(.02, 'red', 5, 4).at(0, -.125, t + .69)] + [tube([(q * .19, 0, t + .48), (q * .23, -.04, t + .24), (q * .2, -.2 if sit else -.06, t + .06)], .04, 6, m) for q in (-1, 1)]
        o += [tube([(q * .09, -.02, .06), (q * .1, -.42, .06), (q * .1, -.44, -.42)] if sit and z >= .4 else [(q * .09, -.02, .08), (q * .12, -.4, .14), (q * .12, -.78, .06 - z)] if sit else [(q * .09, 0, .86), (q * .09, 0, .04)], .065, 7, 'navy') for q in (-1, 1)]; L.append(cat(o).at(x, y, z, 180 - yaw))
    s = cat(L); return K.mesh_object('People', s, np.ones((len(s), 3)), {'M_paint': next(m for m in bpy.data.materials if m.name.startswith('M_paint'))})

def load(rid, night=False, white=False, hide=(), folk=False):
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.fbx(filepath=str(K.OUT / f'{rid}.fbx'), use_custom_normals=True, use_image_search=False); sc = bpy.context.scene; objs = [o for o in sc.objects if o.type == 'MESH']; roots = [o for o in sc.objects if o.parent is None]
    for r in roots: r.matrix_world = Matrix.Rotation(math.pi, 4, 'Z') @ r.matrix_world  # 场景件导出时转过 180°，这里转回来
    for o in objs: part_twins(o)
    bpy.context.view_layer.update(); MT = json.loads((K.OUT / 'materials.json').read_text()); J = json.loads((K.OUT / f'{rid}.json').read_text())
    if folk: o = people(rid, J); sc.collection.objects.link(o); objs.append(o)
    if night: night_light(objs, J)
    s = Vector(SUN[rid]).normalized()
    for m in bpy.data.materials: material(m, MT[m.name.split('.')[0]], s, night, white)
    for o in objs:
        if o.name in hide: o.hide_render = True
    return sc, objs, J

def setup_render(sc, w, h, spp, threads):
    sc.render.engine = 'CYCLES'; c = sc.cycles; c.device = 'CPU'; c.samples = spp; c.use_denoising = False; c.max_bounces = 0; c.transparent_max_bounces = 32; c.min_transparent_bounces = 32; c.use_adaptive_sampling = False; c.pixel_filter_type = 'BLACKMAN_HARRIS'; c.filter_width = 1.5; sc.render.resolution_x, sc.render.resolution_y = w, h; sc.render.threads_mode = 'FIXED'; sc.render.threads = threads; sc.view_settings.view_transform = 'Raw'; sc.view_settings.look = 'None'; sc.render.image_settings.file_format = 'JPEG'; sc.render.image_settings.quality = 91; sc.render.use_persistent_data = True
    w_ = bpy.data.worlds.new('w'); sc.world = w_; w_.use_nodes = True; w_.node_tree.nodes['Background'].inputs[0].default_value = (.62, .8, .95, 1)
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam; cam.data.sensor_width = 36; cam.data.clip_start = .05; cam.data.clip_end = 400; return cam

def shoot(rid, outdir, names=None, night=False, white=False, size=(1280, 720), spp=12, threads=4, tag='', folk=False):
    """渲一组镜头，返回文件列表。俯视镜头藏掉天花板。"""
    names = names or [n for n in SHOTS[rid] if n != 'top']; out = []; sc, objs, J = load(rid, night, white, folk=folk); cam = setup_render(sc, *size, spp, threads); outdir = Path(outdir); outdir.mkdir(parents=True, exist_ok=True); cl = [o for o in objs if o.name.startswith('Ceiling')]
    for n in names:
        p, t, fov = SHOTS[rid][n]; cam.location = p; cam.rotation_euler = (0, 0, math.radians(t)) if n == 'top' else (Vector(t) - Vector(p)).to_track_quat('-Z', 'Y').to_euler(); cam.data.angle = math.radians(fov)
        for o in cl + [o for o in objs if o.name.startswith(('A_Fan', 'V_0_1'))]: o.hide_render = n == 'top'
        if night or white:
            for o in objs:
                if o.name == 'V_0_1': o.hide_render = True
        f = outdir / f'{rid}_{n}{tag}.jpg'; sc.render.filepath = str(f); bpy.ops.render.render(write_still=True); out.append(f)
    return out

def sheet(files, dst, cols=3, w=640):
    from PIL import Image, ImageDraw, ImageFont
    ims = [Image.open(f).convert('RGB') for f in files]; h = round(w * ims[0].height / ims[0].width); rows = math.ceil(len(ims) / cols); S = Image.new('RGB', (cols * w, rows * h), 'white'); f = ImageFont.load_default(18)
    for i, im in enumerate(ims): x, y = i % cols * w, i // cols * h; S.paste(im.resize((w, h), Image.LANCZOS), (x, y)); d = ImageDraw.Draw(S); d.rectangle([x, y, x + 11 * len(Path(files[i]).stem) + 8, y + 24], fill='black'); d.text((x + 4, y + 2), Path(files[i]).stem, 'white', font=f)
    S.save(dst, quality=90)

if __name__ == '__main__':
    a = sys.argv[1:]; opt = lambda k, d: a[a.index(k) + 1] if k in a else d; pos = [v for i, v in enumerate(a) if not v.startswith('--') and not (i and a[i - 1] in ('--size', '--spp', '--threads', '--tag'))]
    shoot(pos[0], pos[1], pos[2].split(',') if len(pos) > 2 else None, '--night' in a, '--white' in a, tuple(map(int, opt('--size', '1280x720').split('x'))), int(opt('--spp', '12')), int(opt('--threads', '4')), opt('--tag', ''), '--people' in a)
