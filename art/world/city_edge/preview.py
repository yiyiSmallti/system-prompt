"""预览渲染（EEVEE，两段平涂）：读回交付的 city_edge.fbx 和 materials.json，再配占位城市与画出来的天空。

    python preview.py            渲最终 12 张到 preview/
    python preview.py 0 3 7      只渲其中几张（并行时分给几个进程）
"""
import json, math, os, sys, time
from pathlib import Path
import numpy as np

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
OUT = HERE.parents[2] / 'game/Assets/SystemPrompt/Resources/World/city_edge'
SUN_AZ, SUN_EL = 215.0, 48.0

#  文件名, 眼睛 (Unity x,y,z), 罗盘角, 俯仰, 视角, 模式
SHOTS = [
    ('01_sakura_south', (0, 1.6, -73), 180, 4, 52, 'day'),
    ('02_rooftop', (0, 17, 205), 160, 1, 52, 'day'),
    ('03_slope_top', (-215, 10, 0), 278, 4, 52, 'day'),
    ('04_embankment', (200, 5.6, 0), 124, 3, 52, 'day'),
    ('05_crossing_west', (-80, 1.6, -224), 188, 3, 52, 'day'),
    ('06_shrine_gate', (-160, 1.6, 226), 4, 9, 52, 'day'),
    ('07_rooftop_north', (0, 17, 214), 336, 6, 52, 'day'),
    ('08_west_road', (-227, 1.6, 80), 270, 4, 52, 'day'),
    ('09_night_rooftop', (0, 17, 205), 152, 2, 40, 'night'),
    ('10_night_embankment', (200, 5.6, 0), 128, 3, 52, 'night'),
    ('11_topdown', (0, 2600, -60), 0, -90, 40, 'top'),
    ('12_white_model', (200, 5.6, 0), 118, 4, 60, 'white'),
]


def srgb(h):
    h = h.lstrip('#')
    return [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]


def sun_dir():
    a, e = math.radians(SUN_AZ), math.radians(SUN_EL)
    return (math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), math.sin(e))


def shade(bpy, m, d, img, mode='day', flip=1):
    """一种材质的节点：亮 = color×贴图，暗 = shade×贴图，再乘顶点色 R；全部在 sRGB 数值里算，最后转线性发光。
    flip=-1 用于读回的 FBX（整体转过 180 度）。"""
    m.use_nodes = True
    t = m.node_tree
    N, K = t.nodes, t.links
    N.clear()

    def math_(op, a, b=None, c=None):
        n = N.new('ShaderNodeMath')
        n.operation = op
        for i, v in enumerate((a, b, c)):
            if v is None:
                continue
            if isinstance(v, (int, float)):
                n.inputs[i].default_value = v
            else:
                K.new(v, n.inputs[i])
        return n.outputs[0]

    def vec(op, a, b):
        n = N.new('ShaderNodeVectorMath')
        n.operation = op
        for i, v in enumerate((a, b)):
            if isinstance(v, (tuple, list)):
                n.inputs[i].default_value = v
            else:
                K.new(v, n.inputs[i])
        return n.outputs['Value'] if op == 'DOT_PRODUCT' else n.outputs['Vector']

    def mix(f, a, b):
        n = N.new('ShaderNodeMix')
        n.data_type = 'VECTOR'
        for s, v in ((n.inputs[0], f), (n.inputs[4], a), (n.inputs[5], b)):
            if isinstance(v, (int, float, tuple, list)):
                s.default_value = v
            else:
                K.new(v, s)
        return n.outputs[1]
    s = sun_dir()
    col = N.new('ShaderNodeVertexColor')
    col.layer_name = 'Col'
    sep = N.new('ShaderNodeSeparateColor')
    K.new(col.outputs['Color'], sep.inputs[0])
    R = math_('POWER', sep.outputs[0], 1 / 2.2)
    B = math_('POWER', sep.outputs[2], 1 / 2.2)
    geo = N.new('ShaderNodeNewGeometry')
    nl = vec('DOT_PRODUCT', geo.outputs['Normal'], (s[0] * flip, s[1] * flip, s[2]))
    lit = math_('MULTIPLY_ADD', nl, 60.0, -.7)
    lit.node.use_clamp = True
    kind = d['kind']
    alpha = None
    if mode == 'white':
        f = math_('MULTIPLY_ADD', nl, .30, .64)
        v = N.new('ShaderNodeCombineXYZ')
        w = math_('MULTIPLY', f, math_('MULTIPLY_ADD', R, .65, .35))
        for i in range(3):
            K.new(w, v.inputs[i])
        c = v.outputs[0]
    else:
        c = mix(1.0 if kind == 'lamp' else lit, tuple(srgb(d['shade'])), tuple(srgb(d['color'])))
    tc = None
    if img:
        n = N.new('ShaderNodeTexImage')
        n.image = img
        tc = n.outputs['Color']
        if kind == 'cutout':
            alpha = math_('GREATER_THAN', n.outputs['Alpha'], .5)
        if mode != 'white':
            c = vec('MULTIPLY', c, tc)
    if mode != 'white' and kind != 'lamp':
        r3 = N.new('ShaderNodeCombineXYZ')
        for i in range(3):
            K.new(R, r3.inputs[i])
        c = vec('MULTIPLY', c, r3.outputs[0])
    if mode == 'night':                                      # 环境压暗；窗按 B 亮灯，招牌和灯自发光
        dark = vec('MULTIPLY', c, (.20, .26, .46))
        k = float(d['night'])
        if kind == 'window':
            on = math_('GREATER_THAN', B, .52)
            cool = math_('GREATER_THAN', B, .9)
            e = vec('MULTIPLY', tc, mix(cool, (1.24, .92, .50), (.92, 1.10, 1.22)))
            em = math_('MULTIPLY', on, math_('MINIMUM', math_('MULTIPLY', math_('MULTIPLY_ADD', B, .55, .45), k), 1.0))
            sc = N.new('ShaderNodeVectorMath')
            sc.operation = 'SCALE'
            K.new(e, sc.inputs[0])
            K.new(em, sc.inputs[3])
            c = vec('ADD', dark, sc.outputs[0])
        elif kind == 'sign':
            c = mix(min(1.0, k * .75), dark, tc)
        elif kind == 'lamp':
            c = tuple(srgb(d['color']))
        else:
            c = dark
    if isinstance(c, tuple):
        n = N.new('ShaderNodeCombineXYZ')
        for i in range(3):
            n.inputs[i].default_value = c[i]
        c = n.outputs[0]
    a = N.new('ShaderNodeVectorMath')                        # sRGB → 线性
    a.operation = 'MULTIPLY_ADD'
    K.new(c, a.inputs[0])
    a.inputs[1].default_value = (1 / 1.055,) * 3
    a.inputs[2].default_value = (.055 / 1.055,) * 3
    g = N.new('ShaderNodeGamma')
    K.new(a.outputs[0], g.inputs[0])
    g.inputs[1].default_value = 2.4
    e = N.new('ShaderNodeEmission')
    K.new(g.outputs[0], e.inputs[0])
    o = N.new('ShaderNodeOutputMaterial')
    sh = e.outputs[0]
    if alpha is not None:
        tr = N.new('ShaderNodeBsdfTransparent')
        mx = N.new('ShaderNodeMixShader')
        K.new(alpha, mx.inputs[0])
        K.new(tr.outputs[0], mx.inputs[1])
        K.new(sh, mx.inputs[2])
        sh = mx.outputs[0]
    K.new(sh, o.inputs[0])
    m.use_backface_culling = True


def images(bpy, texdir, mats):
    im = {}
    for d in mats.values():
        n = d.get('tex')
        if n and n not in im:
            im[n] = bpy.data.images.load(str(Path(texdir) / n), check_existing=True)
            im[n].colorspace_settings.name = 'Non-Color'
            im[n].alpha_mode = 'CHANNEL_PACKED'
    return im


def dress(bpy, texdir, mode='day', flip=-1):
    """给场景里同名材质接上节点。build.py 存 .blend 时也用它。"""
    mats = json.loads((OUT / 'materials.json').read_text(encoding='utf-8'))
    im = images(bpy, texdir, mats)
    for n, d in mats.items():
        for m in [x for x in bpy.data.materials if x.name.split('.')[0] == n]:
            shade(bpy, m, d, im.get(d.get('tex')), mode, flip)
    sc = bpy.context.scene
    sc.view_settings.view_transform = 'Standard'
    w = sc.world or bpy.data.worlds.new('World')
    sc.world = w
    w.use_nodes = True
    bg = next((x for x in w.node_tree.nodes if x.type == 'BACKGROUND'), None)
    if bg:
        bg.inputs[0].default_value = (.33, .60, .93, 1)
    return mats


def sky_world(bpy, night=False, white=False):
    import sky, tempfile
    from PIL import Image
    a = sky.paint_sky()                                      # 仰角 90 到 -8 度；补成整球，再把方位角转到 Blender 环境贴图的约定
    H, W = a.shape[:2]
    el = np.linspace(90, -90, W // 2)
    a = np.roll(a[np.clip((sky.EL1 - el) / (sky.EL1 - sky.EL0) * H, 0, H - 1).astype(int)], W // 4, 1)
    if night:
        g = a.mean(-1, keepdims=True)
        a = np.array((.055, .085, .20)) + g * np.array((.05, .09, .20))
    p = os.path.join(tempfile.mkdtemp(), 'sky.png')
    Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)).save(p)
    w = bpy.data.worlds.new('Sky')
    bpy.context.scene.world = w
    w.use_nodes = True
    N, K = w.node_tree.nodes, w.node_tree.links
    N.clear()
    bg, o = N.new('ShaderNodeBackground'), N.new('ShaderNodeOutputWorld')
    if white:
        bg.inputs[0].default_value = (.72, .76, .82, 1)
    else:
        e = N.new('ShaderNodeTexEnvironment')
        e.image = bpy.data.images.load(p)
        e.image.colorspace_settings.name = 'Non-Color'
        a_ = N.new('ShaderNodeVectorMath')
        a_.operation = 'MULTIPLY_ADD'
        K.new(e.outputs[0], a_.inputs[0])
        a_.inputs[1].default_value = (1 / 1.055,) * 3
        a_.inputs[2].default_value = (.055 / 1.055,) * 3
        g = N.new('ShaderNodeGamma')
        K.new(a_.outputs[0], g.inputs[0])
        g.inputs[1].default_value = 2.4
        K.new(g.outputs[0], bg.inputs[0])
    K.new(bg.outputs[0], o.inputs[0])


T0 = time.time()


def main(ids):
    import bpy
    from mathutils import Matrix, Vector
    import kit, stage, build, lib
    from PIL import Image
    kit.register()
    g = stage.build()
    (HERE / 'preview').mkdir(exist_ok=True)
    for mode in ('day', 'night', 'white', 'top'):
        todo = [SHOTS[i] for i in ids if SHOTS[i][5] == mode]
        if not todo:
            continue
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.fbx(filepath=str(OUT / 'city_edge.fbx'), use_custom_normals=True)
        R = Matrix.Rotation(math.pi, 4, 'Z')                 # 转回 X 东 Y 北，机位好写
        for o in list(bpy.context.scene.objects):
            if o.parent is None:
                o.matrix_world = R @ o.matrix_world
        if mode != 'top':
            mt = []
            for n in lib.MATS:
                mt.append(bpy.data.materials.get(n) or bpy.data.materials.new(n))
            me = build.to_mesh(bpy, 'stage', g.xf(lib.rz(180)), mt)
            bpy.context.scene.collection.objects.link(bpy.data.objects.new('stage', me))
        dress(bpy, OUT / 'tex', 'day' if mode == 'top' else mode, 1)
        sky_world(bpy, mode == 'night', mode == 'white')
        sc = bpy.context.scene
        sc.render.engine = 'BLENDER_EEVEE' if 'BLENDER_EEVEE' in [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items] else 'BLENDER_EEVEE_NEXT'
        for k, v in dict(taa_render_samples=12, use_shadows=False, use_raytracing=False, use_fast_gi=False, use_volumetric_shadows=False,
                         gi_irradiance_pool_size='16', shadow_pool_size='16').items():
            if hasattr(sc.eevee, k):                         # 全是自发光材质，阴影、光追、探针都用不上，关掉快很多
                setattr(sc.eevee, k, v)
        if hasattr(sc.world, 'probe_resolution'):
            sc.world.probe_resolution = '128'
        sc.world.use_sun_shadow = False
        sc.view_settings.view_transform = 'Standard'
        sc.render.resolution_x, sc.render.resolution_y = (1280, 720) if mode != 'top' else (1280, 1280)
        sc.render.image_settings.file_format = 'PNG'
        cam = bpy.data.cameras.new('cam')
        co = bpy.data.objects.new('cam', cam)
        sc.collection.objects.link(co)
        sc.camera = co
        cam.sensor_fit = 'VERTICAL'
        cam.clip_start, cam.clip_end = .1 if mode != 'top' else 50, 4000
        for name, (x, y, z), yaw, pitch, fov, _ in todo:
            a, b = math.radians(yaw), math.radians(pitch)
            f = Vector((math.sin(a) * math.cos(b), math.cos(a) * math.cos(b), math.sin(b)))
            co.location = (x, z, y)
            co.rotation_euler = f.to_track_quat('-Z', 'Y').to_euler() if mode != 'top' else (0, 0, 0)
            cam.angle = math.radians(fov)
            t = HERE / 'preview' / ('.%s.png' % name)
            sc.render.filepath = str(t)
            bpy.ops.render.render(write_still=True)
            Image.open(t).convert('RGB').save(HERE / 'preview' / (name + '.jpg'), quality=90)
            t.unlink()
            print(name, '%.0f s' % (time.time() - T0), flush=True)


if __name__ == '__main__':
    main([int(i) for i in sys.argv[1:]] or range(len(SHOTS)))
