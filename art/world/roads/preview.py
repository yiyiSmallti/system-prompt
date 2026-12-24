"""预览渲染：两段平涂，公共道具和街区用替身（standins.py）。

    python preview.py --views gate,junction --out DIR        渲指定机位
    python preview.py --sheet DIR/sheet.jpg a.jpg b.jpg ...   拼联系表
    python preview.py --final                                 渲 README 里用的全部成图到 preview/

明暗：N·L 硬边分两段，亮 = color×贴图，暗 = shade×贴图，再乘顶点色 R，和游戏里一致（Gamma 空间直接相乘）。
"""
import argparse
import json
import math
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
GAME = HERE.parents[2] / 'game/Assets/SystemPrompt/Resources/World/roads'

# 机位：Unity 坐标 x,z，眼高，朝向，俯仰，视角
VIEWS = {
    'gate': (2.4, 70.4, 1.6, 356, 1, 70),
    'gate_e': (13.6, 76.7, 1.6, 302, 1, 66),
    'avenue': (35.5, 80.2, 1.6, 270, 2, 62),
    'avenue_s': (30.0, 74.0, 1.6, 280, 2, 62),
    'avenue_w': (-37.5, 85.9, 1.6, 98, 2, 60),
    'school_text': (47.0, 78.4, 1.6, 276, -3, 56),
    'junction': (-69.4, -83.5, 1.6, 303, 5, 68),
    'bus': (-22.0, 79.4, 1.6, 301, 2, 60),
    'bus_jm': (21.4, -85.2, 1.6, 78, 2, 60),
    'jm_mid': (-10.6, -73.9, 1.6, 112, 2, 62),
    'jm_west': (-13.0, -83.6, 1.6, 293, 4, 62),
    'jm_poles': (-150.0, -75.2, 1.6, 246, 4, 60),
    'wires': (-74.6, -40.0, 1.6, 340, 5, 62),
    'jg_south': (-85.6, -98.0, 1.6, 170, 4, 62),
    'river_road': (76.6, -46.0, 1.6, 9, 3, 58),
    'tjunction': (78.0, 52.0, 1.6, 1, 4, 58),
    'station': (127.0, -85.6, 1.6, 66, 3, 60),
    'corner_low': (86.6, -70.4, 1.6, 222, -4, 66),
    'west_road': (-212.5, 77.4, 1.6, 279, 3, 62),
    'west_pipe': (-212.0, -76.2, 1.6, 257, 3, 62),
    'bridge': (214.2, 77.4, 1.6, 84, 3, 62),
    'rail': (-77.4, -215.6, 1.6, 190, 3, 60),
    'rail_side': (-76.4, -219.4, 1.6, 204, 4, 62),
    'south_east': (82.6, -214.0, 1.6, 176, 3, 62),
}
# 随手走到的地方：不挑机位，看节奏和空当
WALKS = {
    'w_xy_w': (-176.0, 74.3, 1.6, 86, 1, 66),
    'w_xy_e': (172.0, 85.8, 1.6, 266, 1, 66),
    'w_jg_s': (-74.3, -178.0, 1.6, 356, 1, 66),
    'w_qc_s': (85.7, -136.0, 1.6, 184, 1, 66),
    'w_jm_e': (190.0, -74.2, 1.6, 266, 1, 66),
    'w_jm_w': (-126.0, -74.2, 1.6, 262, 1, 66),
    'w_qc_n': (74.4, 8.0, 1.6, 4, 1, 66),
    'w_jg_n': (-85.8, 36.0, 1.6, 176, 1, 66),
    'w_cross_w': (-160.0, 71.5, 1.6, 10, 0, 70),
}
VIEWS.update(WALKS)
# 近景：专门看单件做工
CLOSE = {
    'c_signal': (-78.2, -95.0, 1.6, 2, 21, 40),
    'c_ped': (-73.4, -86.0, 1.6, 2, 9, 30),
    'c_roller': (-225.0, 79.5, 1.6, 308, -4, 60),
    'c_excavator': (-225.2, -81.4, 1.6, 306, 8, 64),
    'c_alarm': (-81.6, -222.0, 1.6, 212, 16, 62),
    'c_gate': (-80.6, -225.4, 1.5, 140, -4, 66),
    'c_curb': (12.0, -76.8, 1.0, 94, -9, 62),
    'c_ramp': (3.4, -81.6, 1.6, 222, -20, 62),
    'c_corner': (78.2, -78.4, 1.6, 316, -12, 62),
    'c_bus': (-24.0, 79.0, 1.6, 304, 0, 62),
    'c_tact': (-85.4, 17.5, 1.6, 176, -18, 62),
    'c_pipes': (-225.0, 79.8, 1.5, 230, -8, 60),
    'c_weight': (-82.6, -224.6, 1.6, 214, -8, 60),
    'c_wlight': (-225.6, 83.2, 1.6, 306, 2, 50),
    'c_head': (-94.0, -78.0, 1.6, 90, 30, 30),
    'c_joint': (225.0, 79.0, 1.6, 78, -14, 66),
    'c_street': (-5.5, -85.9, 2.2, 62, -3, 66),
}
VIEWS.update(CLOSE)


def parse():
    ap = argparse.ArgumentParser()
    ap.add_argument('--views', default='')
    ap.add_argument('--out', default=str(HERE / 'preview'))
    ap.add_argument('--samples', type=int, default=8)
    ap.add_argument('--size', default='1280x720')
    ap.add_argument('--night', action='store_true')
    ap.add_argument('--clay', action='store_true')
    ap.add_argument('--top', action='store_true')
    ap.add_argument('--cam', default='', help='临时机位 x,z,高,朝向,俯仰,视角')
    ap.add_argument('--name', default='')
    ap.add_argument('--sheet', default='')
    ap.add_argument('--cols', type=int, default=3)
    ap.add_argument('--cell', type=int, default=640, help='联系表每格的宽')
    ap.add_argument('--final', action='store_true')
    ap.add_argument('files', nargs='*')
    return ap.parse_args()


FINAL = (('01_gate', 'gate_e', []), ('02_avenue', 'avenue', []), ('03_junction', 'junction', []), ('04_bus', 'bus', []), ('05_jingmian', 'jm_west', []), ('06_closure', 'west_road', []),
         ('07_bridge', 'bridge', []), ('08_rail', 'rail', []), ('09_night_gate', 'gate_e', ['--night']), ('10_night_junction', 'junction', ['--night']), ('11_top', '', ['--top']),
         ('12_clay', 'rail', ['--clay']))


def final(a, jobs=3):
    """README 里的十二张成图。按白天、夜景、俯视、白模分组，几个进程同时渲。"""
    import subprocess
    import tempfile
    groups = [(FINAL[0:3], 1), (FINAL[3:6], 1), (FINAL[6:8], 1), (FINAL[8:10], 1), (FINAL[10:11], 0), (FINAL[11:12], 1)]
    with tempfile.TemporaryDirectory() as td:
        run, todo = [], list(groups)
        while todo or run:
            while todo and len(run) < jobs:
                g, v = todo.pop(0)
                d = Path(td) / g[0][0]
                cmd = [sys.executable, __file__, '--out', str(d), '--samples', str(a.samples), '--size', a.size, *g[0][2]]
                run.append((subprocess.Popen(cmd + (['--views', ','.join(q[1] for q in g)] if v else []), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL), g, d))
            p, g, d = run.pop(0)
            assert p.wait() == 0, g
            for name, view, _ in g:
                (Path(a.out) / f'{name}.jpg').write_bytes((d / f'{view or "top"}.jpg').read_bytes())


def sheet(out, files, cols=3, w=640):
    from PIL import Image, ImageDraw
    from textures import font
    ims = [Image.open(f).convert('RGB') for f in files]
    hs = [int(w * im.height / im.width) for im in ims]
    h = max(hs)
    rows = (len(ims) + cols - 1) // cols
    S = Image.new('RGB', (cols * w, rows * h), (30, 32, 44))
    d = ImageDraw.Draw(S)
    for i, (im, hh) in enumerate(zip(ims, hs)):
        x, y = i % cols * w, i // cols * h
        S.paste(im.resize((w, hh), Image.LANCZOS), (x, y))
        d.rectangle([x, y, x + 12 + 9 * len(Path(files[i]).stem), y + 20], fill=(30, 32, 44))
        d.text((x + 6, y + 2), Path(files[i]).stem, font=font(14), fill=(255, 255, 255))
    S.save(out, quality=86)


def srgb(h):
    return [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]


class Scene:
    def __init__(self, a):
        import bpy
        self.bpy, self.a = bpy, a
        bpy.ops.wm.open_mainfile(filepath=str(HERE / 'roads.blend'))
        self.sc = sc = bpy.context.scene
        self.L = json.loads((GAME / 'layout.json').read_text(encoding='utf-8'))
        self.mats = json.loads((GAME / 'materials.json').read_text(encoding='utf-8'))
        sc.render.engine = 'BLENDER_EEVEE'
        sc.eevee.taa_render_samples = a.samples
        sc.eevee.shadow_resolution_scale = .6
        sc.view_settings.view_transform = 'Standard'
        w, h = map(int, a.size.split('x'))
        sc.render.resolution_x, sc.render.resolution_y = w, h
        sc.render.image_settings.file_format = 'JPEG'
        sc.render.image_settings.quality = 92
        self.ref = bpy.data.collections.new('Reference')
        sc.collection.children.link(self.ref)
        self.sky()
        self.materials()
        self.place()
        cam = bpy.data.cameras.new('cam')
        self.cam = bpy.data.objects.new('cam', cam)
        sc.collection.objects.link(self.cam)
        sc.camera = self.cam
        cam.clip_end, cam.clip_start = 3000, .05

    # ---- 节点小工具
    def nodes(self, nt):
        def N(t, **kw):
            n = nt.nodes.new(t)
            for k, v in kw.items():
                setattr(n, k, v)
            return n

        def mix(a, b, f, mode='MIX'):
            n = N('ShaderNodeMix', data_type='RGBA', blend_type=mode)
            for i, v in ((0, f), (6, a), (7, b)):
                if hasattr(v, 'node'):
                    nt.links.new(v, n.inputs[i])
                else:
                    n.inputs[i].default_value = v if i == 0 else (*v, 1)
            return n.outputs[2]

        def math_(op, a, b=0.0, clamp=False):
            n = N('ShaderNodeMath', operation=op, use_clamp=clamp)
            for i, v in ((0, a), (1, b)):
                if hasattr(v, 'node'):
                    nt.links.new(v, n.inputs[i])
                else:
                    n.inputs[i].default_value = v
            return n.outputs[0]

        def gamma(c, g):
            n = N('ShaderNodeGamma')
            nt.links.new(c, n.inputs[0])
            n.inputs[1].default_value = g
            return n.outputs[0]
        return N, mix, math_, gamma

    def shade(self, nt, tex, color, shadec, col_r, emis=None, alpha=None, unlit=False):
        N, mix, m, gamma = self.nodes(nt)
        nt_out = N('ShaderNodeOutputMaterial')
        lit = mix(tex, color, 1.0, 'MULTIPLY')
        dark = mix(tex, shadec, 1.0, 'MULTIPLY')
        d = N('ShaderNodeBsdfDiffuse')
        s2r = N('ShaderNodeShaderToRGB')
        nt.links.new(d.outputs[0], s2r.inputs[0])
        night = self.a.night
        if unlit:
            c = lit
        elif not night:
            bw = N('ShaderNodeRGBToBW')
            nt.links.new(s2r.outputs[0], bw.inputs[0])
            f = m('MULTIPLY', m('SUBTRACT', bw.outputs[0], .11), 9.0, True)
            c = mix(dark, lit, f)
        else:
            amb = mix(dark, (.40, .44, .74), 1.0, 'MULTIPLY')
            c = mix(amb, mix(lit, mix(gamma(s2r.outputs[0], .8), (.86, .80, .70), 1.0, 'DARKEN'), 1.0, 'MULTIPLY'), 1.0, 'SCREEN')
        if col_r is not None:
            c = mix(c, col_r, 1.0, 'MULTIPLY')
        if emis is not None and night:
            c = mix(c, emis, 1.0, 'SCREEN')
        # 空气透视
        cd = N('ShaderNodeCameraData')
        fog = m('MULTIPLY', m('SUBTRACT', cd.outputs['View Distance'], 70), 1 / 620, True)
        fog = m('MULTIPLY', m('POWER', fog, .7), .62 if not night else .5)
        if not self.a.top:
            c = mix(c, (.80, .90, .97) if not night else (.17, .20, .38), fog)
        e = N('ShaderNodeEmission')
        nt.links.new(gamma(c, 2.2), e.inputs[0])
        sh = e.outputs[0]
        if alpha is not None:
            t = N('ShaderNodeBsdfTransparent')
            ms = N('ShaderNodeMixShader')
            nt.links.new(m('GREATER_THAN', alpha, .5), ms.inputs[0])
            nt.links.new(t.outputs[0], ms.inputs[1])
            nt.links.new(sh, ms.inputs[2])
            sh = ms.outputs[0]
        nt.links.new(sh, nt_out.inputs[0])

    def materials(self):
        bpy, night = self.bpy, self.a.night
        self.off = {}
        for name, m in self.mats.items():
            for var in ((name, name + '_off') if 'signal' in name else (name,)):
                mat = bpy.data.materials.get(var) or bpy.data.materials.new(var)
                mat.use_nodes = True
                nt = mat.node_tree
                nt.nodes.clear()
                N, mix, mt, gamma = self.nodes(nt)
                im = bpy.data.images[m['tex']]
                im.colorspace_settings.name = 'Non-Color'
                t = N('ShaderNodeTexImage', image=im)
                at = N('ShaderNodeAttribute', attribute_name='Col')
                sep = N('ShaderNodeSeparateColor')
                nt.links.new(gamma(at.outputs['Color'], 1 / 2.2), sep.inputs[0])
                r = N('ShaderNodeCombineColor')
                for i in range(3):
                    nt.links.new(sep.outputs[0], r.inputs[i])
                c, s = srgb(m['color']), srgb(m['shade'])
                lamp = m['kind'] == 'lamp'
                em = None
                if var.endswith('_off'):
                    c = [x * (.36 if not night else .18) for x in c]
                    self.off[name] = mat
                elif night and m['night'] > 0:
                    g = min(1.0, .35 + .45 * m['night'])
                    em = mix(t.outputs[0], [x * g for x in c], 1.0, 'MULTIPLY')
                self.shade(nt, t.outputs[0], c, s, None if lamp else r.outputs[0], em, t.outputs[1] if m['kind'] == 'cutout' else None, unlit=lamp and (not night or 'off' in var or em is not None))
        # 替身材质
        from standins import facade_image
        fp = Path(self.bpy.app.tempdir) / 'facade.png'
        facade_image(fp)
        self.rm = {}
        for name in ('R_ref', 'R_facade'):
            mat = bpy.data.materials.new(name)
            mat.use_nodes = True
            nt = mat.node_tree
            nt.nodes.clear()
            N, mix, mt, gamma = self.nodes(nt)
            a1 = N('ShaderNodeAttribute', attribute_name='RefCol')
            a2 = N('ShaderNodeAttribute', attribute_name='Col')
            base = gamma(a1.outputs['Color'], 1 / 2.2)
            sep = N('ShaderNodeSeparateColor')
            nt.links.new(gamma(a2.outputs['Color'], 1 / 2.2), sep.inputs[0])
            r = N('ShaderNodeCombineColor')
            for i in range(3):
                nt.links.new(sep.outputs[0], r.inputs[i])
            em = None
            if name == 'R_facade':
                im = bpy.data.images.load(str(fp))
                im.colorspace_settings.name = 'Non-Color'
                t = N('ShaderNodeTexImage', image=im)
                if night:
                    sc = N('ShaderNodeSeparateColor')
                    nt.links.new(t.outputs[0], sc.inputs[0])
                    glass = mt('GREATER_THAN', mt('SUBTRACT', sc.outputs[2], sc.outputs[0]), .10)
                    on = mt('GREATER_THAN', sep.outputs[2], .45)
                    em = mix((0, 0, 0), (1.0, .82, .52), mt('MULTIPLY', glass, on))
                base = mix(base, t.outputs[0], 1.0, 'MULTIPLY')
            elif night:       # 灯罩颜色当作发光
                sc = N('ShaderNodeSeparateColor')
                nt.links.new(base, sc.inputs[0])
                w = mt('MULTIPLY', mt('GREATER_THAN', sc.outputs[0], .985), mt('LESS_THAN', sc.outputs[2], .84))
                em = mix((0, 0, 0), (1.0, .93, .74), w)
            self.shade(nt, base, (1, 1, 1), srgb('#A9A3CC'), r.outputs[0], em)
            self.rm[name] = mat

    def sky(self):
        bpy, night = self.bpy, self.a.night
        wd = bpy.data.worlds.new('sky')
        self.sc.world = wd
        wd.use_nodes = True
        nt = wd.node_tree
        nt.nodes.clear()
        N, mix, m, gamma = self.nodes(nt)
        tc = N('ShaderNodeTexCoord')
        sp = N('ShaderNodeSeparateXYZ')
        nt.links.new(tc.outputs['Generated'], sp.inputs[0])
        z = sp.outputs[2]
        f = m('POWER', m('MULTIPLY', z, 1.6, True), .6)
        c = mix(srgb('#D9EEFA' if not night else '#3B4274'), srgb('#62AEEB' if not night else '#141A3C'), f)
        # 平涂云
        q = N('ShaderNodeVectorMath', operation='DIVIDE')
        nt.links.new(tc.outputs['Generated'], q.inputs[0])
        cz = N('ShaderNodeCombineXYZ')
        zz = m('MAXIMUM', z, .06)
        for i in range(3):
            nt.links.new(zz, cz.inputs[i])
        nt.links.new(cz.outputs[0], q.inputs[1])
        no = N('ShaderNodeTexNoise')
        no.inputs['Scale'].default_value = .55
        no.inputs['Detail'].default_value = 5
        nt.links.new(q.outputs[0], no.inputs['Vector'])
        cl = m('MULTIPLY', m('SUBTRACT', no.outputs[0], .545), 22, True)
        cl = m('MULTIPLY', cl, m('MULTIPLY', m('SUBTRACT', z, .05), 9, True))
        c = mix(c, (1, 1, 1) if not night else (.26, .29, .50), m('MULTIPLY', cl, .92))
        bg = N('ShaderNodeBackground')
        o = N('ShaderNodeOutputWorld')
        lp = N('ShaderNodeLightPath')
        nt.links.new(gamma(c, 2.2), bg.inputs[0])
        nt.links.new(lp.outputs['Is Camera Ray'], bg.inputs[1])     # 天空只给镜头看，不参与照明
        nt.links.new(bg.outputs[0], o.inputs[0])
        if self.a.clay:
            bg.inputs[1].default_value = .5
            nt.links.remove(bg.inputs[1].links[0])
            nt.links.new(m('ADD', m('MULTIPLY', lp.outputs['Is Camera Ray'], .55), .5), bg.inputs[1])
            nt.links.remove(bg.inputs[0].links[0])
            bg.inputs[0].default_value = (.80, .84, .92, 1)
        if not night:
            s = bpy.data.lights.new('sun', 'SUN')
            s.energy, s.angle = math.pi, math.radians(.4)
            if self.a.clay:
                s.energy = 3.4
            o = bpy.data.objects.new('sun', s)
            from mathutils import Vector
            o.rotation_euler = Vector((.52, -.62, .95)).to_track_quat('Z', 'Y').to_euler()
            self.sc.collection.objects.link(o)

    def add(self, me, x, z, y=0.0, yaw=0.0, s=1.0, single=True):
        o = self.bpy.data.objects.new(me.name, me)
        o.location = (x, z, y)
        o.rotation_euler = (0, 0, math.radians(180 - yaw) if single else 0)
        o.scale = (s, s, s)
        self.ref.objects.link(o)
        return o

    def place(self):
        import numpy as np
        from standins import Ref, build_props, car, figure, surroundings, to_mesh
        bpy = self.bpy
        # 信号灯：南北向绿灯、东西向红灯
        if not self.a.clay:
            for o in bpy.data.collections['Roads'].objects:
                if o.name.startswith(('A_signal', 'A_ped')):
                    on = 'green' if o.name.endswith('_ns') else 'red'
                    for sl in o.material_slots:
                        n = sl.material.name
                        if on not in n and n in self.off:
                            sl.link = 'OBJECT'
                            sl.material = self.off[n]
        K = {i: to_mesh(k, 'p_' + i, self.rm) for i, k in build_props(None).items()}
        trees = ('sakura', 'tree_', 'ginkgo')
        for p in self.L['props']:
            if self.a.top and p['id'].startswith(trees):
                continue
            x, y, z = p['pos']
            self.add(K[p['id']], x, z, y, p['yaw'], p['scale'])
        looks = {'student': ('#4A3B46', '#F6F4F0', '#3D4E78'), 'adult': ('#2F2A38', '#9CC8EE', '#5A6078'), 'elder': ('#C9C5CC', '#C9A98C', '#6E6A78'), 'child': ('#6B4A3C', '#F7D774', '#6FA8D6'),
                 'staff': ('#33384A', '#F2A33E', '#3D4E78'), 'any': ('#7A4F43', '#F6C6D6', '#6B7A9C')}
        F = {k: to_mesh(figure(*v, h=1.2 if k == 'child' else 1.62), 'f_' + k, self.rm) for k, v in looks.items()}
        for s in self.L['stands']:
            x, y, z = s['pos']
            self.add(F[s['who']], x, z, y, s['yaw'])
        cars = [to_mesh(car(c), 'car' + c[1:], self.rm) for c in ('#F6F4F0', '#9CC8EE', '#F6C6D6', '#F2C14E', '#8FC9A8')]
        ln = {q['id']: q for q in self.L['lanes']}
        spots = [('jm_w_e', -1, 2.4), ('jm_w_e', -1, 8.2), ('jm_m_w', -1, 2.4), ('xy_m_e', -1, 2.4), ('xy_e_w', -1, 2.4), ('jm_e_w', -1, 9.0), ('jg_m_n', -1, 34), ('qc_m_s', -1, 60), ('jm_m_e', -1, 58), ('xy_m_w', -1, 13), ('qc_s_n', -1, 40), ('jg_s_s', -1, 45)]
        for i, (lid, _, back) in enumerate(spots):
            P = ln[lid]['points']
            (x1, z1), (x0, z0) = P[-1], P[0]
            L = math.hypot(x1 - x0, z1 - z0)
            dx, dz = (x1 - x0) / L, (z1 - z0) / L
            self.add(cars[i % 5], x1 - dx * back, z1 - dz * back, 0, math.degrees(math.atan2(dx, dz)))
        k = Ref()
        surroundings(k)
        self.add(to_mesh(k, 'surroundings', self.rm), 0, 0, 0, 0, 1, single=False)
        if self.a.night:
            self.lamps = []
            for p in self.L['props']:
                x, y, z = p['pos']
                a = math.radians(p['yaw'])
                if p['id'] == 'lamp_street':
                    self.lamps.append((x + math.sin(a) * 1.75, z + math.cos(a) * 1.75, 6.25, '#FFE2B0', 1500))
                elif p['id'] == 'lamp_retro':
                    self.lamps.append((x, z, 3.25, '#FFD79A', 420))
                elif p['id'].startswith('vending'):
                    self.lamps.append((x + math.sin(a) * .8, z + math.cos(a) * .8, 1.4, '#DDEBFF', 70))
                elif p['id'] == 'bus_stop':
                    self.lamps.append((x, z, 2.35, '#F2F6FF', 90))
            for q in self.L['lamps']:
                x, y, z = q['pos']
                self.lamps.append((x, z, y - .15, q['color'], 7.6 * q['range'] ** 2))

    def lights_near(self, x, z, r=95):
        bpy = self.bpy
        for o in [o for o in bpy.data.objects if o.name.startswith('lp')]:
            bpy.data.objects.remove(o)
        for i, (lx, lz, h, c, e) in enumerate(self.lamps):
            if math.hypot(lx - x, lz - z) > r:
                continue
            li = bpy.data.lights.new('lp', 'POINT')
            li.energy, li.color, li.shadow_soft_size = e, [v ** 2.2 for v in srgb(c)], .12
            li.use_shadow = False            # 灯在替身灯罩里面，开投影会被自己挡住
            o = bpy.data.objects.new(f'lp{i}', li)
            o.location = (lx, lz, h)
            self.sc.collection.objects.link(o)

    def render(self, name, v):
        x, z, h, yaw, pitch, fov = v
        ground = .12
        self.cam.location = (x, z, h + ground)
        self.cam.rotation_euler = (math.radians(90 + pitch), 0, math.radians(-yaw))
        self.cam.data.angle = math.radians(fov)
        self.bpy.context.view_layer.update()
        if pitch > -80:
            self.cull(x, z, yaw, fov)
        if self.a.night:
            self.lights_near(x + 30 * math.sin(math.radians(yaw)), z + 30 * math.cos(math.radians(yaw)))
        self.sc.render.filepath = str(Path(self.a.out) / f'{name}.jpg')
        self.bpy.ops.render.render(write_still=True)

    def cull(self, x, z, yaw, fov, far=230, back=22):
        """镜头背后和太远的替身不参与渲染，软件渲染能快好几倍。"""
        from mathutils import Vector
        a = math.radians(yaw)
        f, r = (math.sin(a), math.cos(a)), (math.cos(a), -math.sin(a))
        t = math.tan(math.radians(fov / 2)) * 1.05
        for o in self.bpy.data.objects:
            if o.type != 'MESH' or o.name.startswith('surr'):
                continue
            bb = [o.matrix_world @ Vector(c) for c in o.bound_box]
            fs = [(p.x - x) * f[0] + (p.y - z) * f[1] for p in bb]
            rs = [(p.x - x) * r[0] + (p.y - z) * r[1] for p in bb]
            d, e, rd = max(fs), min(fs), min(abs(q) for q in rs)
            if min(rs) < 0 < max(rs):
                rd = 0
            ref = o.name[:2] in ('p_', 'f_') or o.name.startswith('car')
            o.hide_render = d < -back or rd > max(d, 0) * t + back or (ref and e > far) or o.name.startswith(('Far_', 'C_'))

    def render_top(self, name):
        c = self.cam.data
        c.type, c.ortho_scale = 'ORTHO', 480
        self.cam.location, self.cam.rotation_euler = (0, -73, 400), (0, 0, 0)
        self.sc.render.resolution_x, self.sc.render.resolution_y = 2048, 1440
        self.sc.render.filepath = str(Path(self.a.out) / f'{name}.jpg')
        self.bpy.ops.render.render(write_still=True)

    def clay(self):
        m = self.bpy.data.materials.new('clay')
        m.use_nodes = True
        b = m.node_tree.nodes['Principled BSDF']
        b.inputs['Base Color'].default_value = (.60, .60, .63, 1)
        b.inputs['Roughness'].default_value = 1
        nt = m.node_tree
        at, sp, mu = nt.nodes.new('ShaderNodeAttribute'), nt.nodes.new('ShaderNodeSeparateColor'), nt.nodes.new('ShaderNodeMath')
        at.attribute_name = 'Col'                      # 顶点色 R 就是烘进去的遮蔽，白模里一并看
        mu.operation, mu.inputs[1].default_value = 'MULTIPLY', .62
        nt.links.new(at.outputs['Color'], sp.inputs[0])
        nt.links.new(sp.outputs[0], mu.inputs[0])
        nt.links.new(mu.outputs[0], b.inputs['Base Color'])
        self.bpy.context.view_layer.material_override = m


def main():
    a = parse()
    if a.sheet:
        sheet(a.sheet, a.files, a.cols, a.cell)
        return
    Path(a.out).mkdir(parents=True, exist_ok=True)
    if a.final:
        final(a)
        return
    s = Scene(a)
    if a.clay:
        s.clay()
    if a.top:
        s.render_top(a.name or 'top')
        return
    if a.cam:
        s.render(a.name or 'cam', tuple(map(float, a.cam.split(','))))
    for v in [q for q in a.views.split(',') if q]:
        s.render((a.name + '_' if a.name else '') + v, VIEWS[v])


if __name__ == '__main__':
    main()
