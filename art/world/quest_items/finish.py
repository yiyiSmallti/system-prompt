"""收尾：预览拼图、总的 .blend、重新导入验收。由 build.py 全量运行时调用。"""
import hashlib
import json
import math
import os
import pickle
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

sys.dont_write_bytecode = True
KEY = 'quest_items'
INK, SUB, BG = '#343B68', '#7480A8', '#E9EDF5'
TINT = {'天台和学校': ('#FFF1F5', '#E8547C'), '街上': ('#EEF7FF', '#3A78C8'), '神社和秘密': ('#FFF5E4', '#C9731F'), '全城收集品': ('#EBFAF1', '#2F9163'), '宝箱': ('#F3EEFF', '#7A62C9')}


# ---------------------------------------------------------------- 预览

def _cards(ids, cell, cap, cols, draw, title, sub, path, q=90, gap=12):
    """卡片网格。ids 是 [(组名, id)]，draw(图, 组名, id, x, y) 画一张卡的内容。"""
    from paint import font
    W = cols * (cell[0] + gap) + gap + 24
    rows = -(-len(ids) // cols)
    H = 104 + rows * (cell[1] + cap + gap) + 12
    im = Image.new('RGB', (W, H), BG)
    d = ImageDraw.Draw(im)
    d.text((24, 40), title, fill=INK, font=font('sb', 40), anchor='lm')
    d.text((26, 80), sub, fill=SUB, font=font('sr', 20), anchor='lm')
    x = W - 24
    for zh in reversed([z for z in TINT if any(g == z for g, _ in ids)]):
        w = d.textlength(zh, font=font('sb', 20)) + 28
        d.rounded_rectangle((x - w, 28, x, 62), 17, fill=TINT[zh][1])
        d.text((x - w / 2, 44), zh, fill='#FFFFFF', font=font('sb', 20), anchor='mm')
        x -= w + 10
    for k, (zh, i) in enumerate(ids):
        x, y = 18 + k % cols * (cell[0] + gap), 104 + k // cols * (cell[1] + cap + gap)
        d.rounded_rectangle((x, y, x + cell[0], y + cell[1] + cap), 14, fill=TINT[zh][0])
        draw(im, d, zh, i, x, y)
    im.save(path, quality=q, optimize=True)


def previews(HERE, out, work, groups, items, infos):
    from paint import font
    pre = HERE / 'preview'
    pre.mkdir(exist_ok=True)
    ids = [(zh, i) for zh, g in groups for i in g]
    load = lambda i, k: Image.open(work / f'{i}_{k}.png').convert('RGBA')

    def paste(im, a, x, y, w, h, r=0):
        a = a.resize((w, h), Image.LANCZOS) if a.size != (w, h) else a
        m = a.getchannel('A')
        if r:
            k = Image.new('L', (w * 2, h * 2), 0)
            ImageDraw.Draw(k).rounded_rectangle((0, 0, w * 2 - 1, h * 2 - 1), r * 2, fill=255)
            m = Image.fromarray(np.minimum(np.asarray(m), np.asarray(k.resize((w, h), Image.LANCZOS))))
        im.paste(a, (x, y), m)

    def cm(i):
        s = infos[i]['cat']['size']
        f = lambda v: f'{v * 100:.0f}' if v >= .1 else f'{v * 100:.1f}'
        return f'{f(s[0])}×{f(s[2])}×{f(s[1])} cm'

    def icon(im, d, zh, i, x, y):
        paste(im, Image.open(out / 'icons' / (i + '.png')), x, y, 232, 232)
        d.text((x + 116, y + 242), items[i]['zh'], fill=INK, font=font('sb', 21), anchor='mm')
        d.text((x + 116, y + 268), i, fill=SUB, font=font('mr' if ('mr' in FONTS()) else 'sr', 15), anchor='mm')
    _cards(ids, (232, 232), 284 - 232, 9, icon, '支线道具与收集品 · 图标总表', f'{len(ids)} 枚，原图 512×512 透明底，直接进背包界面', pre / 'icons.jpg', 91)

    def model(im, d, zh, i, x, y):
        paste(im, load(i, 'day'), x, y, 292, 292, 14)
        d.text((x + 14, y + 312), items[i]['zh'], fill=INK, font=font('sb', 22), anchor='lm')
        d.text((x + 278, y + 312), f"{infos[i]['tris']} 面", fill=TINT[zh][1], font=font('sb', 17), anchor='rm')
        d.text((x + 14, y + 338), i, fill=SUB, font=font('sr', 16), anchor='lm')
        d.text((x + 278, y + 338), cm(i), fill=SUB, font=font('sr', 16), anchor='rm')
    _cards(ids, (292, 292), 60, 8, model, '支线道具与收集品 · 模型目录', '两段平涂 × 顶点色 AO，和游戏里同一套着色；尺寸为 宽×深×高', pre / 'catalog.jpg', 90)

    small = lambda k: (lambda im, d, zh, i, x, y: (paste(im, load(i, k), x, y, 196, 196, 14), d.text((x + 98, y + 210), items[i]['zh'], fill=INK, font=font('sr', 16), anchor='mm')))
    _cards(ids, (196, 196), 26, 11, small('clay'), '白模', '只看形体和环境光遮蔽', pre / 'clay.jpg', 88)
    _cards(ids, (196, 196), 26, 11, small('back'), '背面', '绕到背后看，查反面、穿帮和贴图', pre / 'back.jpg', 88)
    _cards(ids, (196, 196), 26, 11, small('low'), '左侧俯看', '俯角 48 度，接近游戏里低头看地上的道具', pre / 'above.jpg', 88)
    lit = [(z, i) for z, i in ids if (work / f'{i}_night.png').exists()]
    _cards(lit, (292, 292), 40, 6, lambda im, d, zh, i, x, y: (paste(im, load(i, 'night'), x, y, 292, 292, 14), d.text((x + 146, y + 312), items[i]['zh'], fill=INK, font=font('sb', 20), anchor='mm')),
           '夜里发光的件', 'M_Qi_Glow、M_Qi_Screen 和彩色玻璃自发光', pre / 'night.jpg', 90)
    _chests(work, groups, items, infos, pre / 'chests.jpg', paste, load)
    _scale(work, ids, items, infos, pre / 'scale.jpg')


def FONTS():
    import paint
    return paint.FONT


def _chests(work, groups, items, infos, path, paste, load):
    from paint import font
    W, H, g = 640, 560, 16
    im = Image.new('RGB', (3 * W + 4 * g, 3 * H + 5 * g + 170), BG)
    d = ImageDraw.Draw(im)
    d.text((g + 8, 40), '三档宝箱 · 开合对比', fill=INK, font=font('sb', 40), anchor='lm')
    d.text((g + 10, 82), '盖子是单独的 A_lid，原点在背后转轴上，绕 X 转 -105 度打开；箱内净空放战利品', fill=SUB, font=font('sr', 21), anchor='lm')
    for c, i in enumerate(['chest_a', 'chest_b', 'chest_c']):
        x = g + c * (W + g)
        s, q = infos[i]['cat']['size'], infos[i]['cat']['inside']['size']
        d.text((x + W / 2, 122), f"{'一二三'[c]}档　{items[i]['zh']}", fill=TINT['宝箱'][1], font=font('sb', 28), anchor='mm')
        d.text((x + W / 2, 156), f"{i}　外 {s[0] * 100:.0f}×{s[2] * 100:.0f}×{s[1] * 100:.0f} cm　净空 {q[0] * 100:.0f}×{q[2] * 100:.0f}×{q[1] * 100:.0f} cm　{infos[i]['tris']} 面", fill=SUB, font=font('sr', 19), anchor='mm')
        for r, (k, t) in enumerate((('shut', '关'), ('open', '开'), ('top', '俯看内衬'))):
            y = 182 + r * (H + g)
            paste(im, load(i, k), x, y, W, H, 18)
            w = d.textlength(t, font=font('sb', 22)) + 30
            d.rounded_rectangle((x + 14, y + 14, x + 14 + w, y + 50), 18, fill=TINT['宝箱'][1])
            d.text((x + 14 + w / 2, y + 31), t, fill='#FFFFFF', font=font('sb', 22), anchor='mm')
    im.save(path, quality=91, optimize=True)


def _person(d, x, y, s, c='#C9CFE6'):
    """1.62 米的人影，x 是中线，y 是脚底。"""
    P = lambda a, b: (x + a * s, y - b * s)
    d.rounded_rectangle((*P(-.095, .80), *P(-.012, 0)), .035 * s, fill=c)
    d.rounded_rectangle((*P(.012, .80), *P(.095, 0)), .035 * s, fill=c)
    d.polygon([P(-.15, .74), P(.15, .74), P(.115, 1.02), P(-.115, 1.02)], fill=c)
    d.rounded_rectangle((*P(-.155, 1.34), *P(.155, .92)), .07 * s, fill=c)
    for q in (-1, 1):
        d.line([P(q * .150, 1.29), P(q * .195, 1.02), P(q * .185, .78)], fill=c, width=int(.062 * s), joint='curve')
        d.ellipse((*P(q * .185 - .034, .80), *P(q * .185 + .034, .72)), fill=c)
    d.rectangle((*P(-.035, 1.42), *P(.035, 1.30)), fill=c)
    d.ellipse((*P(-.092, 1.62), *P(.092, 1.385)), fill=c)


def _scale(work, ids, items, infos, path):
    """按真实比例排队：三种放大倍数，每种带尺子。"""
    from build import true_view
    from paint import font
    W, pad = 2400, 26
    shelves = []
    for s, t, tick, lab in ((420, '大件', .1, '10 cm'), (1300, '手掌大小', .05, '5 cm'), (3900, '指尖大小', .01, '1 cm')):
        L = [(i, *true_view(infos[i])) for _, i in ids if true_view(infos[i])[3] == s]
        L.sort(key=lambda q: -q[2])
        rows, row, x = [], [], 150 + (.46 * s if s == 420 else 0)
        for i, flat, w, h, _ in L:
            cw = max(w * s, 104) + pad
            if x + cw > W - 20:
                rows.append(row)
                row, x = [], 150
            row.append((i, flat, w, h, x + cw / 2))
            x += cw
        shelves.append((s, t, tick, lab, rows + [row]))
    H = 70 + sum(56 + sum(max([q[3] for q in r] + ([1.62] if s == 420 and k == 0 else [])) * s + 62 for k, r in enumerate(rows)) for s, _, _, _, rows in shelves)
    im = Image.new('RGB', (W, int(H) + 20), BG)
    d = ImageDraw.Draw(im)
    d.text((24, 38), '真实比例', fill=INK, font=font('sb', 38), anchor='lm')
    d.text((200, 42), '同一层里的东西用同一个比例；平放的件画俯视，其余画正视', fill=SUB, font=font('sr', 20), anchor='lm')
    y = 70
    for s, t, tick, lab, rows in shelves:
        d.text((24, y + 30), f'{t}（一格 {lab}）', fill='#2F9163', font=font('sb', 24), anchor='lm')
        y += 56
        for k, r in enumerate(rows):
            hm = max([q[3] for q in r] + ([1.62] if s == 420 and k == 0 else []))
            b = y + hm * s
            d.rounded_rectangle((20, y - 8, W - 20, b + 50), 16, fill='#F6F8FC')
            n = int(hm / tick + 1e-6)
            for j in range(n + 1):
                yy = b - j * tick * s
                d.line((60, yy, W - 40, yy), fill='#E3E8F3' if j else '#B9C2DC', width=1 if j else 3)
                d.rectangle((44, yy - tick * s, 56, yy) if j < n else (44, yy, 56, yy), fill=INK if j % 2 == 0 else '#FFFFFF', outline=INK)
            if s == 420 and k == 0:
                _person(d, 150 + .23 * s, b, s)
                d.text((150 + .23 * s, b + 22), '1.62 米', fill=SUB, font=font('sr', 17), anchor='mm')
            for i, flat, w, h, cx in r:
                a = Image.open(work / f'{i}_true.png')
                im.paste(a, (int(cx - a.width / 2), int(b - a.height / 2 - h * s / 2)), a)
                d.text((cx, b + 22), items[i]['zh'], fill=INK, font=font('sr', 17), anchor='mm')
                d.text((cx, b + 40), '俯视' if flat else '', fill=SUB, font=font('sr', 12), anchor='mm')
            y = b + 62
    im.save(path, quality=89, optimize=True)


# ---------------------------------------------------------------- 总的 .blend

def blend(HERE, out, groups, infos, mats):
    """全部道具按组排成几行，材质是两段平涂；贴图用相对路径指向交付目录，不打包。"""
    import bpy
    import kit
    from paint import rgb
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    lin = lambda h: [((v / 255 + .055) / 1.055) ** 2.4 if v > 10 else v / 255 / 12.92 for v in rgb(h)] + [1]
    img = {}
    B = {}
    for n, m in mats.items():
        b = B[n] = bpy.data.materials.new(n)
        b.use_nodes = True
        t = b.node_tree
        t.nodes.clear()
        N = lambda k, x, y, **a: (lambda q: ([setattr(q, u, v) for u, v in a.items()], setattr(q, 'location', (x, y)), q)[2])(t.nodes.new(k))
        L = t.links.new
        mix = lambda x, y: N('ShaderNodeMix', x, y, data_type='RGBA', blend_type='MULTIPLY')
        o = N('ShaderNodeOutputMaterial', 900, 0)
        e = N('ShaderNodeEmission', 700, 0)
        if m['kind'] == 'lamp':
            two = N('ShaderNodeRGB', 100, 100)
            two.outputs[0].default_value = lin(m['color'])
            src = two.outputs[0]
        else:
            r = N('ShaderNodeShaderToRGB', -300, 200)
            L(N('ShaderNodeBsdfDiffuse', -500, 200).outputs[0], r.inputs[0])
            c = N('ShaderNodeValToRGB', -100, 200)
            c.color_ramp.interpolation = 'CONSTANT'
            c.color_ramp.elements[0].color, c.color_ramp.elements[1].color = lin(m['shade']), lin(m['color'])
            c.color_ramp.elements[1].position = .12
            L(r.outputs[0], c.inputs[0])
            v = N('ShaderNodeVertexColor', -300, -200, layer_name='Col')
            p = N('ShaderNodeSeparateColor', -100, -200)
            L(v.outputs[0], p.inputs[0])
            q = mix(200, 100)
            q.inputs[0].default_value = 1
            L(c.outputs[0], q.inputs[6])
            L(p.outputs[0], q.inputs[7])
            src = q.outputs[2]
        if m.get('tex'):
            if m['tex'] not in img:
                im = img[m['tex']] = bpy.data.images.load(str(out / 'tex' / m['tex']))
                im.filepath = '//' + os.path.relpath(out / 'tex' / m['tex'], HERE)
            x = N('ShaderNodeTexImage', 200, -200)
            x.image = img[m['tex']]
            q = mix(450, 0)
            q.inputs[0].default_value = 1
            L(src, q.inputs[6])
            L(x.outputs[0], q.inputs[7])
            src = q.outputs[2]
        L(src, e.inputs[0])
        if m['kind'] in ('glass', 'cutout'):
            b.surface_render_method = 'BLENDED' if m['kind'] == 'glass' else 'DITHERED'
            s = N('ShaderNodeMixShader', 800, 0)
            L(N('ShaderNodeBsdfTransparent', 700, 150).outputs[0], s.inputs[1])
            L(e.outputs[0], s.inputs[2])
            if m['kind'] == 'glass':
                s.inputs[0].default_value = m['alpha']
            else:
                L(x.outputs[1], s.inputs[0])
            L(s.outputs[0], o.inputs[0])
        else:
            L(e.outputs[0], o.inputs[0])
    y = 0.
    for zh, ids in groups:
        x, deep = 0., 0.
        col = bpy.data.collections.new(zh)
        sc.collection.children.link(col)
        for i in ids:
            f = infos[i]
            lo, hi = np.array(f['lo']), np.array(f['hi'])
            root = bpy.data.objects.new(i, None)
            root.empty_display_size = .03
            root.show_name = True
            col.objects.link(root)
            for k, m in enumerate(f['meshes']):
                ob = kit.to_object(m, i + ('_A_lid' if k else '_mesh'), B, f['hinge'] if k else (0, 0, 0))
                sc.collection.objects.unlink(ob)
                col.objects.link(ob)
                ob.parent = root
            x -= lo[0]
            root.location = (x, y - lo[1], 0)
            x += hi[0] + .10
            deep = max(deep, hi[1] - lo[1])
        y += deep + .35
    sun = bpy.data.objects.new('Sun', bpy.data.lights.new('Sun', 'SUN'))
    sun.data.energy = 3
    sun.rotation_euler = (math.radians(42), math.radians(-24), 0)
    sc.collection.objects.link(sun)
    sc.view_settings.view_transform = 'Standard'
    sc.render.engine = 'BLENDER_EEVEE'
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(HERE / (KEY + '.blend')), compress=True)


# ---------------------------------------------------------------- 验收

FLOAT = {'data_shard_a': '水晶里的内核', 'beacon_core': '玻璃罩里悬浮的核心和光环', 'data_shard_b': '水晶里的内核', 'petal_glass': '玻璃里的发光瓣脉'}
KNOT = {'cable_coil': '线圈各匝互相压着', 'ema_board': '绳结', 'bell_small': '绳结', 'photo_print': '回形针', 'recorder_pen': '挂绳交叉'}      # 有意悬空的件


def _sub(T, h):
    """把长边大于 h 的三角形一分为二，直到都够小。"""
    done = []
    while len(T):
        e = np.linalg.norm(np.roll(T, -1, 1) - T, axis=2)
        k = e.argmax(1)
        big = e.max(1) > h
        done.append(T[~big])
        T, k = T[big], k[big]
        if not len(T):
            break
        r = np.arange(len(T))
        a, b, c = T[r, k], T[r, (k + 1) % 3], T[r, (k + 2) % 3]
        m = (a + b) / 2
        T = np.concatenate([np.stack([a, m, c], 1), np.stack([m, b, c], 1)])
    return np.concatenate(done)


def _tree(T):
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    V = T.reshape(-1, 3)
    return BVHTree.FromPolygons([Vector(v) for v in V], np.arange(len(V)).reshape(-1, 3).tolist(), epsilon=0)


def _rays(n):
    i = np.arange(n) + .5
    z = 1 - 2 * i / n
    r, t = np.sqrt(1 - z * z), i * math.pi * (3 - math.sqrt(5))
    return np.stack([r * np.cos(t), r * np.sin(t), z], 1)


def geometry(i, info):
    """几何体检：反面、共面重叠、悬空、废面、箱盖扫掠。返回问题列表和统计。"""
    from mathutils import Vector
    ms = info['meshes']
    bad, st = [], {}
    P = np.concatenate([m.P[m.I] for m in ms])
    pid = np.concatenate([m.pid + k * 1000 for k, m in enumerate(ms)])
    glass = np.concatenate([np.array(['Glass' in x for x in m.M]) for m in ms])
    size = float(np.linalg.norm(P.reshape(-1, 3).max(0) - P.reshape(-1, 3).min(0)))
    n = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])
    ar = np.linalg.norm(n, axis=1) / 2
    if not np.isfinite(P).all():
        bad.append('坐标里有 NaN')
    if (ar < 1e-12).any():
        bad.append(f'{int((ar < 1e-12).sum())} 个零面积面')
    poses = [P]
    if len(ms) > 1:          # 箱子关着、开着各查一遍
        import kit
        r, h = kit.rotm('x', -info['open']), np.array(info['hinge'])
        poses.append(np.where((pid >= 1000)[:, None, None], (P - h) @ r.T + h, P))
    R = _rays(60)
    D = np.array([v for v in np.stack(np.meshgrid([-1, 0, 1], [-1, 0, 1], [-1, 0, 1]), -1).reshape(-1, 3) if np.abs(v).sum() in (1, 3)], float)
    D /= np.linalg.norm(D, axis=1)[:, None]
    seen, back, cop = set(), {}, {}
    op, gl = np.flatnonzero(~glass), np.flatnonzero(glass)
    for P in poses:
        n = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])
        n /= np.maximum(np.linalg.norm(n, axis=1)[:, None], 1e-30)
        c = (P.reshape(-1, 3).max(0) + P.reshape(-1, 3).min(0)) / 2
        # 反面：从四面八方打平行光线，最先碰到的面必须朝外。有玻璃时把玻璃件拿掉再打一遍
        mixed = set(pid[gl].tolist())
        for sub in (np.arange(len(P)), op[~np.isin(pid[op], list(mixed))]) if len(gl) else (op,):
            tree = _tree(P[sub])
            for d in D:
                a = np.cross(d, (0, 0, 1.) if abs(d[2]) < .9 else (1., 0, 0))
                a /= np.linalg.norm(a)
                b = np.cross(d, a)
                q = P[sub].reshape(-1, 3) - c
                ua, ub = q @ a, q @ b
                for u in np.linspace(ua.min(), ua.max(), 44)[1:-1] + 1.3e-6:
                    for v in np.linspace(ub.min(), ub.max(), 44)[1:-1] + 1.7e-6:
                        h = tree.ray_cast(Vector(c + a * u + b * v - d * size * 2), Vector(d))
                        if h[0] is not None:
                            k = sub[h[2]]
                            seen.add(int(pid[k]))
                            if n[k] @ d > 1e-3:
                                back[int(pid[k])] = back.get(int(pid[k]), 0) + 1
        # 共面重叠：贴得比 0.02 毫米还近、朝向相同、又露在外面
        tree, opt = _tree(P), _tree(P[op])
        for t in np.flatnonzero(ar > 2e-9):
            for w in ((1 / 3, 1 / 3, 1 / 3), (.7, .15, .15), (.15, .7, .15), (.15, .15, .7)):
                p = np.array(w) @ P[t]
                hit = [h for h in tree.find_nearest_range(Vector(p), 2e-5) if h[2] != t and n[h[2]] @ n[t] > .9995 and pid[h[2]] != pid[t]]
                if hit:
                    e = p + n[t] * size * 1e-4
                    if sum(opt.ray_cast(Vector(e), Vector(r), size * .25)[0] is None for r in R[(R @ n[t]) > .1]) > 2:
                        k = tuple(sorted((int(pid[t]), int(pid[hit[0][2]]))))
                        cop[k] = cop.get(k, 0) + 1
    if {k for k, v in back.items() if v > 1}:
        bad.append(f'露出反面的部件 { {k: v for k, v in back.items() if v > 1} }')
    if cop:
        bad.append(f'共面重叠 { {f"{a}-{b}": v for (a, b), v in cop.items()} }')
    # 看不见的部件（完全埋在别的件里，白占面数）
    hidden = []
    for k in sorted(set(pid.tolist()) - seen):
        T = np.flatnonzero(pid == k)
        if not any(opt.ray_cast(Vector(P[t].mean(0) + n[t] * size * 1e-4), Vector(r))[0] is None for t in T[np.argsort(-ar[T])][:40] for r in R[(R @ n[t]) > .05]):
            hidden.append((int(k), len(T)))
    st['hidden'] = hidden
    P = poses[0]
    # 每个闭合部件自己的面都要朝外：从面心往外打光线，穿过自己偶数次
    flip = {}
    for k in sorted(set(pid.tolist())):
        T = np.flatnonzero(pid == k)
        key = np.round(P[T] / 1e-7).astype(np.int64).reshape(-1, 3)
        _, v = np.unique(key, axis=0, return_inverse=True)
        v = v.reshape(-1, 3)
        E = np.concatenate([v[:, [0, 1]], v[:, [1, 2]], v[:, [2, 0]]])
        one = set(map(tuple, E.tolist()))
        if len(one) != len(E) or any((y, x) not in one for x, y in one):
            st.setdefault('open', []).append(int(k))
            continue
        tr = _tree(P[T])
        area = 0.
        for j, t in enumerate(T):
            nt = np.cross(P[t][1] - P[t][0], P[t][2] - P[t][0])
            nt /= np.linalg.norm(nt)
            vote = 0
            for w in ((0, 0, 0), (.31, .17, -.23), (-.19, .29, .13)):
                d = nt + np.array(w)
                d /= np.linalg.norm(d)
                o, m = P[t].mean(0) + nt * size * 1e-6, 0
                while m < 40:
                    h = tr.ray_cast(Vector(o), Vector(d))
                    if h[0] is None:
                        break
                    m += 1
                    o = np.array(h[0]) + d * size * 2e-6
                vote += m % 2
            if vote >= 2:
                area += ar[t]
        if area > max(2e-7, ar[T].sum() * .002):
            flip[int(k)] = round(float(area) * 1e6, 2)
    if flip and i in KNOT:
        st['knot'] = KNOT[i]
    elif flip:
        bad.append(f'部件自交或翻面（平方毫米） {flip}')
    # 悬空：每个部件都要通过接触一路连到地面
    ids = sorted(set(pid.tolist()))
    T = {k: P[pid == k] for k in ids}
    box = {k: (v.reshape(-1, 3).min(0), v.reshape(-1, 3).max(0)) for k, v in T.items()}
    trs = {k: _tree(v) for k, v in T.items()}
    near = max(size * .004, 2e-4)
    par = {k: k for k in ids}

    def find(a):
        while par[a] != a:
            a = par[a]
        return a
    for x, a in enumerate(ids):
        for b in ids[x + 1:]:
            if find(a) == find(b) or (box[a][0] > box[b][1] + near).any() or (box[b][0] > box[a][1] + near).any():
                continue
            hit = bool(trs[a].overlap(trs[b]))
            if not hit:
                s, o = (a, b) if len(T[a]) < len(T[b]) else (b, a)
                V = np.unique(np.concatenate([T[s].reshape(-1, 3), T[s].mean(1)]), axis=0)
                hit = any(trs[o].find_nearest(Vector(v), near)[0] is not None for v in V)
                if not hit and len(T[o]) < 3000:
                    V = np.unique(T[o].reshape(-1, 3), axis=0)
                    V = V[((V > box[s][0] - near) & (V < box[s][1] + near)).all(1)]
                    hit = any(trs[s].find_nearest(Vector(v), near)[0] is not None for v in V)
            if hit:
                par[find(a)] = find(b)
    grounded = {find(k) for k in ids if box[k][0][2] < max(size * .012, 1.5e-3)}
    fl = {}
    for k in ids:
        if find(k) not in grounded:
            fl.setdefault(find(k), []).append(k)
    if fl:
        L = [dict(parts=v[:6], n=len(v), at=[round(float(q), 4) for q in np.mean([(box[k][0] + box[k][1]) / 2 for k in v], 0)]) for v in fl.values()]
        st['floating'] = L
        if i not in FLOAT:
            bad.append(f'悬空 {L}')
    # 箱盖：每 5 度扫一次，除了铰链附近不许相交；箱内净空里不许有东西
    if len(ms) > 1:
        import kit
        A, B = _sub(ms[0].P[ms[0].I], .02), _sub(ms[1].P[ms[1].I], .02)
        ta = _tree(A)
        hg = np.array(info['hinge'])
        worst = {}
        for deg in [0, 1, 3] + list(range(5, info['open'] + 1, 5)):
            r = kit.rotm('x', -deg)
            C = (B - hg) @ r.T + hg
            hit = [(p, q) for p, q in ta.overlap(_tree(C)) if np.hypot(*(A[p].mean(0) - hg)[1:]) > .034]
            if hit:
                worst[deg] = dict(n=len(hit), at=[round(float(v), 3) for v in A[hit[0][0]].mean(0)])
        st['sweep'] = worst or '0–105 度不相交'
        if worst:
            bad.append(f'盖子扫到箱体 {worst}')
        cc, ss = np.array(info['cat']['inside']['center']), np.array(info['cat']['inside']['size'])
        lo, hi = np.array([-cc[0], -cc[2], cc[1]]) - ss[[0, 2, 1]] / 2, np.array([-cc[0], -cc[2], cc[1]]) + ss[[0, 2, 1]] / 2
        X = np.concatenate([A, B]).mean(1)
        k = int(((X > lo + 5e-4) & (X < hi - 5e-4)).all(1).sum())
        if k:
            bad.append(f'箱内净空里有 {k} 个面')
    return bad, st


def _lcl(path):
    """读 FBX 原始节点：Model 名字、类型、平移旋转缩放。"""
    from io_scene_fbx import parse_fbx
    root, ver = parse_fbx.parse(str(path))
    res = {}
    for e in root.elems:
        if e.id == b'Objects':
            for m in e.elems:
                if m.id == b'Model':
                    name = m.props[1].split(b'\x00')[0].decode()
                    d = {}
                    for p in m.elems:
                        if p.id == b'Properties70':
                            for q in p.elems:
                                if q.props[0] in (b'Lcl Translation', b'Lcl Rotation', b'Lcl Scaling'):
                                    d[q.props[0].decode()[4:]] = [round(float(v), 6) for v in q.props[4:7]]
                    res[name] = (m.props[2].decode(), d)
    return res


def check_one(i, out, info, known):
    """重新导入一件，和建模时的数组逐项核对。"""
    import bpy
    from mathutils import Matrix
    bpy.ops.wm.read_factory_settings(use_empty=True)
    path = out / (i + '.fbx')
    bpy.ops.import_scene.fbx(filepath=str(path))
    bad, ms = [], info['meshes']
    names = [i + '_mesh', 'A_lid'][:len(ms)]
    obs = {o.name: o for o in bpy.data.objects}
    if set(obs) != {i, *names}:
        bad.append(f'对象名 {sorted(obs)}')
        return bad, {}
    root = obs[i]
    if root.type != 'EMPTY' or root.parent or root.matrix_world.translation.length > 1e-6:
        bad.append('根不是原点处的空物体')
    raw = _lcl(path)
    for n, (kind, d) in raw.items():
        ok = all(abs(v) < 1e-4 for v in d.get('Rotation', [0])) and all(abs(v - 1) < 1e-4 for v in d.get('Scaling', [1])) and (n == 'A_lid' or all(abs(v) < 1e-4 for v in d.get('Translation', [0])))
        if not ok:
            bad.append(f'{n} 的变换没应用 {d}')
    tris = 0
    P_all = []
    for k, (n, m) in enumerate(zip(names, ms)):
        o = obs[n]
        me = o.data
        if o.parent != root:
            bad.append(n + ' 没挂在根下')
        W = np.array(o.matrix_world)
        co = np.empty(len(me.vertices) * 3, np.float32)
        me.vertices.foreach_get('co', co)
        P = co.reshape(-1, 3) @ W[:3, :3].T + W[:3, 3]
        P_all.append(P)
        if any(len(p.vertices) != 3 for p in me.polygons):
            bad.append(n + ' 有非三角面')
        tris += len(me.polygons)
        if P.shape != m.P.shape or np.abs(P - m.P).max() > 2e-5:
            bad.append(n + ' 坐标和建模时不一致')
        if k and np.abs(np.array(o.matrix_world.translation) - info['hinge']).max() > 2e-5:
            bad.append('A_lid 的原点不在转轴上')
        vi = np.empty(len(me.loops), np.int32)
        me.loops.foreach_get('vertex_index', vi)
        if vi.shape[0] != m.I.size or (vi != m.I.reshape(-1)).any():
            bad.append(n + ' 面序不一致')
            continue
        # 材质
        mt = [s.name for s in me.materials]
        if set(mt) - set(known):
            bad.append(f'{n} 有 materials.json 里没有的材质 {set(mt) - set(known)}')
        idx = np.empty(len(me.polygons), np.int32)
        me.polygons.foreach_get('material_index', idx)
        if [mt[q] for q in idx] != m.M:
            bad.append(n + ' 材质分配不一致')
        # UV、顶点色、法线
        if [u.name for u in me.uv_layers] != ['UVMap']:
            bad.append(f'{n} UV 层 {[u.name for u in me.uv_layers]}')
        uv = np.empty(len(me.loops) * 2, np.float32)
        me.uv_layers[0].uv.foreach_get('vector', uv)
        uv = uv.reshape(-1, 2)
        if np.abs(uv - m.UV.reshape(-1, 2)).max() > 2e-5 or uv.min() < 0 or uv.max() > 1:
            bad.append(n + ' UV 不对')
        ca = [c for c in me.color_attributes]
        if [c.name for c in ca] != ['Col'] or ca[0].domain != 'CORNER' or ca[0].data_type != 'BYTE_COLOR':
            bad.append(f'{n} 顶点色 {[(c.name, c.domain, c.data_type) for c in ca]}')
        cl = np.empty(len(me.loops) * 4, np.float32)
        ca[0].data.foreach_get('color_srgb', cl)
        cl = cl.reshape(-1, 4)
        if np.abs(cl - m.Col.reshape(-1, 4)).max() > .012:
            bad.append(f'{n} 顶点色数值差 {np.abs(cl - m.Col.reshape(-1, 4)).max():.3f}')
        if cl[:, 0].min() < .5 or cl[:, 3].min() < .999:
            bad.append(n + ' 顶点色范围')
        nn = np.array([v.vector for v in me.corner_normals]) @ np.linalg.inv(W[:3, :3])
        nn /= np.linalg.norm(nn, axis=1)[:, None]
        d = (nn * m.N.reshape(-1, 3)).sum(1)
        if d.min() < .995:
            bad.append(f'{n} 法线偏差 {math.degrees(math.acos(max(-1, float(d.min())))):.1f} 度')
    P = np.vstack(P_all)
    lo, hi = P.min(0), P.max(0)
    s = info['cat']['size']
    if np.abs((hi - lo) - [s[0], s[2], s[1]]).max() > 2e-4:
        bad.append('catalog 的尺寸对不上')
    if abs(lo[2]) > 1.2e-4:
        bad.append(f'没贴地 z={lo[2]:.4f}')
    if max(abs(lo[0] + hi[0]), abs(lo[1] + hi[1])) / 2 > max(.02, .16 * max(hi[0] - lo[0], hi[1] - lo[1])):
        bad.append(f'原点不在底面中心 {((lo + hi) / 2).round(4).tolist()}')
    if tris != info['tris'] or not 300 <= tris <= 3000:
        bad.append(f'面数 {tris}')
    return bad, dict(tris=tris, bytes=path.stat().st_size)


def check_icon(path):
    im = Image.open(path)
    a = np.asarray(im.convert('RGBA'))[..., 3]
    bad = []
    if im.size != (512, 512) or im.mode != 'RGBA':
        bad.append(f'图标 {im.size} {im.mode}')
    if max(a[0].max(), a[-1].max(), a[:, 0].max(), a[:, -1].max()) > 8:
        bad.append('图标碰到边')
    y, x = np.nonzero(a > 128)
    w, h = np.ptp(x) + 1, np.ptp(y) + 1
    f = max(w, h) / 512
    if not .74 <= f <= .90:
        bad.append(f'图标主体占 {f:.2f}')
    if max(abs((x.min() + x.max()) / 2 - 255.5), abs((y.min() + y.max()) / 2 - 255.5)) > 14:
        bad.append('图标没居中')
    return bad, dict(frame=round(f, 3), cover=round(float((a > 128).mean()), 3), bytes=path.stat().st_size)


def verify(HERE, out, work, groups, items, infos, atlas=None):
    """四个进程分头查，再合成 report.json。"""
    ids = [i for _, g in groups for i in g]
    n = min(4, os.cpu_count() or 4)
    ps = [subprocess.Popen([sys.executable, str(Path(__file__)), str(out), str(work), *ids[k::n]]) for k in range(n)]
    crash = [p.wait() for p in ps]
    prob = ['验收进程崩了'] if any(crash) else []
    rep = {i: json.loads((work / f'{i}.chk.json').read_text()) for i in ids if (work / f'{i}.chk.json').exists()}
    prob += [f'{i}：{b}' for i in ids for b in rep.get(i, dict(bad=['没查到']))['bad']]
    mats = json.loads((out / 'materials.json').read_text())
    cat = json.loads((out / 'catalog.json').read_text())
    if list(cat) != ids:
        prob.append('catalog.json 的 id 和清单不一致')
    for i, c in cat.items():
        if not {'size', 'collider', 'sits', 'lamps'} <= set(c) or c['collider'] not in ('box', 'cylinder', 'none'):
            prob.append(i + '：catalog 字段不全')
    want = {i + '.fbx' for i in ids} | {'catalog.json', 'materials.json', 'icons', 'tex'}
    have = {p.name for p in out.iterdir()}
    if want != have:
        prob.append(f'交付目录多了或少了 {sorted(want ^ have)}')
    if {p.name for p in (out / 'icons').iterdir()} != {i + '.png' for i in ids}:
        prob.append('icons 目录和清单不一致')
    tex = {}
    for p in sorted((out / 'tex').iterdir()):
        w, h = Image.open(p).size
        tex[p.name] = [w, h, p.stat().st_size]
        if w & (w - 1) or h & (h - 1) or max(w, h) > 2048:
            prob.append(f'{p.name} 尺寸 {w}×{h}')
    tb = sum(t[2] for t in tex.values())
    if tb > 12e6:
        prob.append(f'贴图共 {tb / 1e6:.1f} MB')
    if {m['tex'] for m in mats.values() if m.get('tex')} != set(tex):
        prob.append('materials.json 引用的贴图和 tex 目录不一致')
    for m, v in mats.items():
        if v['kind'] not in ('opaque', 'cutout', 'glass', 'lamp') or (v['kind'] == 'glass') != ('alpha' in v):
            prob.append(f'材质 {m} 写法不对')
    b = HERE / (KEY + '.blend')
    if b.exists() and b.stat().st_size > 20e6:
        prob.append('.blend 超过 20 MB')
    fb = sum((out / (i + '.fbx')).stat().st_size for i in ids)
    r = dict(key=KEY, count=len(ids), ok=not prob, problems=prob,
             totals=dict(tris=sum(infos[i]['tris'] for i in ids), tris_min=min(infos[i]['tris'] for i in ids), tris_max=max(infos[i]['tris'] for i in ids),
                         fbx_mb=round(fb / 1e6, 2), tex_mb=round(tb / 1e6, 2), icons_mb=round(sum(p.stat().st_size for p in (out / 'icons').iterdir()) / 1e6, 2)),
             checks=['重新导入：根空物体、对象名、变换已应用、坐标、面序、材质、UV、顶点色、法线和建模数组逐项一致', '每件 300–3000 三角面，底面贴地，原点在底面中心，尺寸和 catalog 一致',
                     '14 个方向各 1764 条光线：看得见的面都朝外（有玻璃的拿掉玻璃再查一遍，箱子开着关着各查一遍）', '每个闭合部件没有翻面和自交（绳结、线圈除外，见 knots）', '露在外面的面之间没有共面重叠（0.02 毫米内）', '每个部件都能通过接触连到地面（有意悬浮的见 floating）',
                     '三个箱盖 0–105 度每 5 度扫一次不碰箱体，箱内净空是空的', '图标 512×512 透明底，不碰边、居中、主体占 74–90%', '贴图边长是 2 的幂且不超过 2048，总量不超过 12 MB'],
             floating={i: FLOAT.get(i, '没登记') for i in ids if rep.get(i, {}).get('geo', {}).get('floating')}, knots={i: rep[i]['geo']['knot'] for i in ids if rep.get(i, {}).get('geo', {}).get('knot')}, textures=tex,
             items={i: {k: v for k, v in rep[i].items() if k != 'geo'} | ({'hidden': rep[i]['geo']['hidden']} if rep[i]['geo'].get('hidden') else {}) | ({'sweep': rep[i]['geo']['sweep']} if 'sweep' in rep[i]['geo'] else {}) for i in rep})
    write_report(HERE, r)
    print(('验收通过' if not prob else '验收有问题：\n  ' + '\n  '.join(prob)), flush=True)
    hid = {i: rep[i]['geo']['hidden'] for i in rep if rep[i]['geo'].get('hidden')}
    if hid:
        print('完全看不见的部件（部件号, 面数）：', hid, flush=True)
    return not prob


def write_report(HERE, r):
    t = json.dumps({k: v for k, v in r.items() if k != 'items'}, ensure_ascii=False, indent=1)
    body = ',\n'.join(f'  {json.dumps(k)}: {json.dumps(v, ensure_ascii=False)}' for k, v in r['items'].items())
    (HERE / 'report.json').write_text(t[:-2] + ',\n "items": {\n' + body + '\n }\n}\n', encoding='utf8')


def recheck(HERE, out, a):
    """从零再做一遍（不用缓存），逐文件比对哈希。"""
    sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
    with tempfile.TemporaryDirectory() as t:
        t = Path(t)
        if subprocess.call([sys.executable, str(HERE / 'build.py'), '--out', str(t / 'out'), '--work', str(t / 'work'), '--ss', str(a.ss), '--jobs', str(a.jobs), '--bare']):
            sys.exit('重跑失败')
        A = {str(p.relative_to(out)): sha(p) for p in sorted(out.rglob('*')) if p.is_file()}
        B = {str(p.relative_to(t / 'out')): sha(p) for p in sorted((t / 'out').rglob('*')) if p.is_file()}
    diff = sorted(k for k in set(A) | set(B) if A.get(k) != B.get(k))
    r = json.loads((HERE / 'report.json').read_text())
    r['rebuild'] = dict(files=len(B), same=len(B) - len(diff), diff=diff)
    r['items'] = r.pop('items')
    if diff:
        r['ok'] = False
        r['problems'].append(f'重跑有 {len(diff)} 个文件不一致')
    write_report(HERE, r)
    print(f'重跑 {len(B)} 个文件，不一致 {len(diff)} 个 {diff[:8]}', flush=True)


if __name__ == '__main__':       # 验收子进程
    out, work = Path(sys.argv[1]), Path(sys.argv[2])
    known = json.loads((out / 'materials.json').read_text())
    for i in sys.argv[3:]:
        info = pickle.loads((work / (i + '.pkl')).read_bytes())
        bad, st = check_one(i, out, info, known)
        gb, geo = geometry(i, info)
        ib, ic = check_icon(out / 'icons' / (i + '.png'))
        (work / f'{i}.chk.json').write_text(json.dumps(dict(bad=bad + gb + ib, **st, icon=ic, geo=geo), ensure_ascii=False))
