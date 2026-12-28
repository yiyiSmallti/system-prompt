# -*- coding: utf-8 -*-
"""渲染预览。

    python preview.py 场景.blend 输出目录 [--cams 名字,名字] [--size 960x540] [--samples 6] [--sheet 联系表.jpg]
每个镜头一个独立进程，四个并行，最后合成天空、拼联系表。"""
import math
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DAY = (142, 46)                                                    # 白天太阳的方位、仰角：东南
# 名字: (机位 x,y,z, 目标 x,y,z, 视角, 模式)。坐标是 Blender 世界；人眼高 1.6 米
CAMS = {
    'gate_in': ((-2.0, -81.0, 1.7), (1.5, -60, 3.0), 62, 'day'), 'avenue': ((1.2, -52, 1.72), (-4, -10, 3.0), 64, 'day'), 'west': ((-70.0, 0.8, 1.72), (-20, 2.5, 3.0), 62, 'day'), 'top': ((0, 0, 306), (0, .01, 0), 46, 'day'),
    'gym_front': ((-13.0, -17.4, 1.72), (-30, -13.0, 4.8), 74, 'day'), 'gym_far': ((-3, 3.0, 1.72), (-40, -16, 4.2), 62, 'day'), 'gym_back': ((-69.8, -2.5, 1.72), (-60, -20, 5.0), 70, 'day'),
    'canteen': ((-43.6, 2.4, 1.72), (-47.0, 14, 2.7), 70, 'day'), 'canteen_in': ((-49.4, 8.6, 1.72), (-44.8, 21, 2.0), 66, 'day'), 'canteen_back': ((-68.4, 31.4, 1.72), (-46, 28.4, 2.3), 66, 'day'),
    'club': ((-9.2, 9.6, 1.72), (-14.6, 27, 4.7), 70, 'day'), 'club_w': ((-26.9, 13.4, 1.72), (-11, 27.6, 4.6), 66, 'day'), 'club_e': ((5.4, 12.6, 1.72), (-8, 28, 5.0), 66, 'day'), 'club_n': ((-31, 42, 1.72), (-14, 33, 5.0), 66, 'day'),
    'gallery': ((-25.8, 24.9, 5.35), (-4, 25.0, 5.2), 70, 'day'), 'gallery3': ((-9.6, 25.35, 8.62), (24, -8, 3), 70, 'day'), 'stall1': ((-17.4, 14.6, 1.72), (-23.6, 21.5, 1.5), 62, 'day'), 'stall2': ((-10.0, 10.6, 1.72), (-1.0, 5.6, 1.2), 62, 'day'), 'stairs': ((2.0, 20.6, 1.72), (2.6, 30, 3.8), 70, 'day'),
    'stand_w': ((-2.0, -7.5, 1.72), (12, 2.0, 2.4), 66, 'day'), 'passage': ((-3.0, 0.3, 1.72), (40, 0.0, 2.7), 50, 'day'), 'stand_e': ((22.5, 9.5, 1.72), (10, -3, 2.4), 68, 'day'), 'stand_in': ((9.4, 16.2, 3.2), (24, -14, 1.2), 70, 'day'),
    'track': ((22.9, 64.6, 1.5), (20.0, 20, 1.7), 62, 'day'), 'field': ((29.5, -20, 1.72), (50, 14, 2.4), 64, 'day'), 'score': ((50, -8, 1.72), (70, 2, 4.6), 62, 'day'), 'jump': ((69.5, 54.0, 1.72), (52, 58, .6), 64, 'day'), 'hut': ((3.0, -17.0, 1.72), (10.6, -27, 1.4), 64, 'day'), 'vests': ((14.6, -18.6, 1.6), (7.5, -24.6, 1.3), 62, 'dusk'),
    'pool': ((-29.6, 47.0, 1.72), (-50, 56, 1.6), 64, 'day'), 'pool_gate': ((-33.4, 41.0, 1.72), (-37.4, 48, 1.5), 60, 'day'), 'pool_in': ((-34, 49, 2.0), (-58, 62, 1.2), 68, 'day'), 'tennis': ((-34.0, -34.6, 1.72), (-52, -46, 1.2), 62, 'day'), 'tennis_in': ((-64, -39.6, 1.72), (-46, -47, 1.0), 62, 'day'), 'basket': ((23.8, -57.2, 1.72), (14.6, -69, 2.0), 64, 'day'),
    'garden': ((-11.6, 38.0, 1.72), (-13.6, 58, 2.2), 64, 'day'), 'garden_in': ((-13.0, 57.8, 1.72), (-24, 65, 1.8), 66, 'day'), 'garden_e': ((-.2, 60.6, 1.72), (-14, 48, .9), 64, 'day'), 'pergola': ((-6.0, -18.0, 1.72), (-19, -23, 1.8), 66, 'day'), 'wash': ((-9.4, -13.4, 1.72), (-17.4, -6.6, 1.5), 62, 'day'), 'court': ((-24, -3.0, 1.72), (-9, -20, 1.8), 66, 'day'),
    'n_club': ((-26.9, 13.4, 1.72), (-11, 27.6, 4.6), 66, 'night'), 'n_club_e': ((5.4, 12.6, 1.72), (-8, 28, 5.0), 66, 'night'), 'n_canteen': ((-43.6, 2.4, 1.72), (-47.0, 14, 2.7), 70, 'night'), 'n_gym': ((-13.0, -17.4, 1.72), (-30, -13.0, 4.8), 74, 'night'), 'n_avenue': ((1.2, -30, 1.72), (-8, 10, 3.6), 64, 'night'), 'n_field': ((22.9, -24, 1.72), (52, 10, 5.0), 66, 'night'),
    'd_goal': ((47.0, -27.4, 1.5), (37.6, -34.4, 1.5), 62, 'dusk'), 'd_track': ((22.0, -30.0, 1.5), (30, 8, 2.2), 64, 'dusk'), 'd_club': ((5.4, 12.6, 1.72), (-8, 28, 5.0), 66, 'dusk'), 'c_bird': ((-86, -92, 52), (0, -2, 0), 58, 'clay'), 'c_club': ((5.4, 12.6, 1.72), (-8, 28, 5.0), 66, 'clay'),
    'bikes': ((-4.6, -61.0, 1.72), (-24, -68.4, 1.2), 62, 'day'), 'bars': ((30.2, -58.8, 1.72), (41, -66, 1.0), 64, 'day'), 'river': ((66.4, -23, 1.72), (74, 8, 1.6), 64, 'day'), 'grove': ((-48, -57.2, 1.72), (-64, -64, 1.6), 64, 'day'), 'bird_sw': ((-86, -92, 52), (0, -2, 0), 58, 'day'), 'bird_ne': ((88, 84, 50), (4, 4, 0), 60, 'day'),
}


def sky(W, H, cam, night, dusk):
    """按视线仰角画渐变，再摆几朵平涂的积云。"""
    import numpy as np
    from PIL import Image, ImageDraw, ImageFilter
    import random
    (x, y, z), (tx, ty, tz), fov, _ = cam
    d = np.array([tx - x, ty - y, tz - z], float); d /= np.linalg.norm(d); r = np.cross(d, [0, 0, 1.]); r /= np.linalg.norm(r); u = np.cross(r, d); f = .5 / math.tan(math.radians(fov) / 2)
    if abs(d[2]) > .95: return Image.new('RGB', (W, H), '#C9DDE6')
    X, Y = np.meshgrid((np.arange(W) + .5) / W - .5, (.5 * H - np.arange(H) - .5) / W)
    v = d[None, None] * f + r[None, None] * X[..., None] + u[None, None] * Y[..., None]; el = np.degrees(np.arctan2(v[..., 2], np.hypot(v[..., 0], v[..., 1])))
    stops = dict(day=[(-5, '#E4F3F6'), (3, '#D3ECF7'), (18, '#9BD0F2'), (45, '#5FA9E8')], dusk=[(-5, '#FFE6C4'), (3, '#FFD9B8'), (12, '#F9C4B9'), (26, '#C9B6DC'), (50, '#86A8E0')], night=[(-5, '#4A4F86'), (6, '#3A4279'), (25, '#252C5C'), (60, '#171C40')])['night' if night else 'dusk' if dusk else 'day']
    hx = lambda c: [int(c[i:i + 2], 16) for i in (1, 3, 5)]
    im = np.stack([np.interp(el, [s[0] for s in stops], [hx(s[1])[k] for s in stops]) for k in range(3)], -1).astype(np.uint8)
    im = Image.fromarray(im); rnd = random.Random(8)
    def proj(az, e):
        q = np.array([math.sin(az) * math.cos(e), math.cos(az) * math.cos(e), math.sin(e)]); k = q @ d
        return None if k < .1 else ((q @ r) / k * f + .5, .5 * H / W - (q @ u) / k * f)
    lay = Image.new('RGBA', (W, H), (255, 255, 255, 0)); D = ImageDraw.Draw(lay)
    if night:
        for _ in range(420):
            p = proj(rnd.uniform(0, 6.28), rnd.uniform(.08, 1.3))
            if p: s = rnd.choice([.6, .8, 1.3]) * W / 1280; D.ellipse((p[0] * W - s, p[1] * W - s, p[0] * W + s, p[1] * W + s), fill=(255, 248, 224, 220))
    else:
        for i in range(17):
            az, e, sz = i * .37 + rnd.uniform(-.1, .1), rnd.uniform(.12, .5), rnd.uniform(.05, .11)
            puffs = [(rnd.uniform(-1.6, 1.6), rnd.uniform(0, .5), rnd.uniform(.35, .75)) for _ in range(9)] + [(q * .5 - 1.75, 0, .38) for q in range(8)]
            for c, dy in (((225, 214, 236, 255) if not dusk else (240, 186, 190, 255), 0), ((255, 255, 255, 255) if not dusk else (255, 236, 214, 255), .11)):
                for a, b, k in puffs:
                    p = proj(az + a * sz * 1.2, e + (b + dy) * sz * .8)
                    if p: s = k * sz * f * W; D.ellipse((p[0] * W - s, p[1] * W - s * .8, p[0] * W + s, p[1] * W + s * (.8 if dy == 0 else .55)), fill=c)
    im.paste(lay, (0, 0), lay.filter(ImageFilter.GaussianBlur(W / 1800)))
    return im


def render(blend, outdir, names, size, samples):
    import bpy
    from mathutils import Vector
    bpy.ops.wm.open_mainfile(filepath=blend)
    sc = bpy.context.scene; R = sc.render; R.engine = 'BLENDER_EEVEE'; sc.eevee.taa_render_samples = samples; R.resolution_x, R.resolution_y = size; R.film_transparent = True
    sc.view_settings.view_transform = 'Raw'; sc.view_settings.look = 'None'; R.image_settings.file_format = 'PNG'; R.image_settings.color_mode = 'RGBA'; R.use_compositing = False; sc.eevee.use_shadows = True
    try: sc.eevee.shadow_ray_count = 1; sc.eevee.shadow_step_count = 4; sc.eevee.use_raytracing = False
    except Exception: pass
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[1].default_value = 0
    sw = bpy.data.node_groups['SW'].nodes; cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
    sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); sc.collection.objects.link(sun); sun.data.energy = 3.2; sun.data.angle = .004
    import json
    lamps = []
    for l in json.loads(sc['layout'])['lamps']:
        c = l['color']; d = bpy.data.lights.new('lp', 'POINT'); d.energy = l['range'] ** 2 * 1.6; d.color = [int(c[i:i + 2], 16) / 255 for i in (1, 3, 5)]; d.shadow_soft_size = .15; d.use_shadow = False
        try: d.use_custom_distance = True; d.cutoff_distance = l['range'] * 1.5
        except Exception: pass
        o = bpy.data.objects.new('lp', d); o.location = (l['pos'][0], l['pos'][2], l['pos'][1]); sc.collection.objects.link(o); lamps.append(o)
    for n in names:
        pos, tgt, fov, mode = CAMS[n]
        cam.location = pos; dr = Vector(tgt) - Vector(pos); cam.rotation_euler = dr.to_track_quat('-Z', 'Y').to_euler(); cam.data.lens_unit = 'FOV'; cam.data.sensor_fit = 'HORIZONTAL'; cam.data.angle = math.radians(fov); cam.data.clip_start = .05; cam.data.clip_end = 900
        night = mode == 'night'; sw['night'].outputs[0].default_value = float(night); sw['clay'].outputs[0].default_value = float(mode == 'clay')
        az, el = (262, 17) if mode == 'dusk' else DAY; v = Vector((math.sin(math.radians(az)) * math.cos(math.radians(el)), math.cos(math.radians(az)) * math.cos(math.radians(el)), math.sin(math.radians(el))))
        sun.rotation_euler = v.to_track_quat('Z', 'Y').to_euler(); sun.hide_render = night
        for o in lamps: o.hide_render = not night
        R.filepath = os.path.join(outdir, '_' + n + '.png'); bpy.ops.render.render(write_still=True)


def finish(outdir, n, size):
    from PIL import Image
    p = os.path.join(outdir, '_' + n + '.png'); im = Image.open(p).convert('RGBA'); mode = CAMS[n][3]
    bg = sky(*size, CAMS[n], mode == 'night', mode == 'dusk') if mode != 'clay' else Image.new('RGB', size, '#EDEBF0')
    if mode == 'dusk':                                                # 傍晚：整体偏暖
        import numpy as np
        a = np.asarray(im).astype(float); a[..., :3] = np.clip(a[..., :3] * [1.03, .955, .88] + [6, 1, 0], 0, 255); im = Image.fromarray(a.astype('uint8'))
    bg.paste(im, (0, 0), im); bg.save(os.path.join(outdir, n + '.jpg'), quality=91); os.remove(p)
    return bg


def run(blend, outdir, names, size=(960, 540), samples=6, sheet=None, procs=4, cols=2):
    from PIL import Image, ImageDraw
    os.makedirs(outdir, exist_ok=True); env = dict(os.environ, PYTHONDONTWRITEBYTECODE='1'); ps = []
    for i in range(min(procs, len(names))):
        ps.append(subprocess.Popen([sys.executable, os.path.abspath(__file__), blend, outdir, '--worker', ','.join(names[i::procs]), '--size', '%dx%d' % tuple(size), '--samples', str(samples)], env=env, stdout=subprocess.DEVNULL, stderr=open(os.path.join(outdir, '_err%d.txt' % i), 'w')))
    code = [p.wait() for p in ps]
    for i, c in enumerate(code):
        f = os.path.join(outdir, '_err%d.txt' % i); t = open(f).read(); os.remove(f)
        if c: print('渲染进程出错', t[-1500:])
    ims = [finish(outdir, n, size) for n in names]
    if sheet:
        w, h = size; rows = math.ceil(len(ims) / cols); S = Image.new('RGB', (cols * w, rows * h), 'white')
        for i, (im, n) in enumerate(zip(ims, names)): S.paste(im, (i % cols * w, i // cols * h)); ImageDraw.Draw(S).text((i % cols * w + 8, i // cols * h + 6), n, fill='#D0104C')
        S.save(sheet, quality=88)


# 交付的预览：白天人眼 8 张、夜景 2 张、俯视、白模，另加两张傍晚
FINAL = ['gate_in', 'club_w', 'stall1', 'gym_front', 'canteen', 'stand_in', 'garden', 'pool_gate', 'n_club', 'n_gym', 'top', 'c_club', 'vests', 'd_goal']


def final(here, procs=3):
    out = os.path.join(here, 'preview'); os.makedirs(out, exist_ok=True); run(os.path.join(here, 'campus_sports.blend'), out, FINAL, (1280, 720), 8, procs=procs)
    for i, n in enumerate(FINAL): os.replace(os.path.join(out, n + '.jpg'), os.path.join(out, '%02d_%s.jpg' % (i + 1, n)))


if __name__ == '__main__':
    a = sys.argv[1:]; opt = lambda k, d: a[a.index(k) + 1] if k in a else d
    size = tuple(int(q) for q in opt('--size', '960x540').split('x')); smp = int(opt('--samples', '6'))
    if '--worker' in a: render(a[0], a[1], a[a.index('--worker') + 1].split(','), size, smp)
    else: run(a[0], a[1], opt('--cams', ','.join(CAMS)).split(','), size, smp, opt('--sheet', None))
