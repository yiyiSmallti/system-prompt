"""预览渲染：python preview.py <场景.blend> <layout.json> <输出目录> [视角,视角…] [--size 宽x高] [--samples n] [--mode day|night|clay]

公共道具用同尺寸替身（树是树形，其余是简形），城外的街道、海和远山只是背景板，都不进成品。"""
import json
import math
import sys
import time
from pathlib import Path
import bpy
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
import kit
import paint
paint.layout()
import parts as P
import plants as L
import scene as SC
from kit import Geo
from parts import DARK, GOLD, IRON, PALE, PLANK, RED, ST, WHITE, WOOD

TREES = {'sakura_a': ('sakura', 6.6, 3.2), 'sakura_b': ('sakura', 7.2, 3.35), 'sakura_c': ('sakura', 6.2, 3.0), 'sakura_young': ('sakura', 4., 1.7), 'tree_green_a': ('broad', 7., 3.0), 'tree_green_b': ('light', 7., 2.9),
         'pine': ('pine', 8., 2.5), 'ginkgo': ('light', 7., 2.4), 'maple': ('maple', 5.6, 2.7)}


def standin(id):
    """公共道具的同尺寸替身，正面朝 -y。"""
    g = Geo(len(id) * 7 + ord(id[-1]))
    q = g.rng
    if id in TREES:
        k, h, r = TREES[id]
        s = len(id) * 3 + ord(id[-1])
        g.put(L.tree(k, h, r, s, 1.4))
        if k != 'pine':                                     # 替身叶子加密，别让大卡片抢戏
            leaf = {'broad': 'broad0', 'light': 'broad1', 'sakura': 'sakura', 'maple': 'maple'}[k]
            for i in range(7):
                a = i * 2.4 + s
                e = r * (.62 if i else 0)
                c = (e * math.cos(a), e * math.sin(a), h - r * (.86 + .16 * math.sin(a * 3)) - (0 if i else -r * .22))
                L.crown(g, c, (r * .52, r * .52, r * .44), 26, leaf, r * .46, s * 9 + i, .66, .3, zr=(h - 1.9 * r, h))
    elif id == 'bamboo':
        for i in range(5):
            g.put(L.stalk(40 + i, 6.4), *(q.normal(size=2) * .42), 0, i * 70)
    elif id == 'bush_round':
        L.crown(g, (0, 0, .38), (.5, .5, .44), 26, 'broad0', .62, 5, .62, .2)
    elif id == 'hedge':
        g.box('trim:verd', (0, 0, .4), (1.8, .5, .7), bev=.1)
        L.crown(g, (0, 0, .45), (1.05, .40, .48), 44, 'ever', .55, 6, .62, .15)
    elif id in ('flowers_a', 'flowers_b'):
        L.crown(g, (0, 0, .12), (.5, .5, .2), 18, 'hyd' if id[-1] == 'a' else 'petals', .4, 7, .8, .2)
    elif id == 'grass':
        L.tufts(g, q.uniform(-.2, .2, (5, 2)), np.zeros(5), q, ('tuft0',), (.25, .32))
    elif id.startswith('vending'):
        c = WHITE if id[-1] == 'a' else RED
        g.box(c, (0, 0, .94), (1.15, .72, 1.78), bev=.03)
        g.box('trim:navy', (0, -.35, 1.28), (.98, .04, .92), bev=.01)
        for i in range(3):
            for j in range(7):
                g.cyl(['trim:cloth', 'trim:verd', 'trim:gold', 'trim:red', 'trim:navy'][(i * 3 + j) % 5], (-.40 + .133 * j, -.385, .90 + .29 * i), (-.40 + .133 * j, -.385, 1.08 + .29 * i), .035, .035, 7)
        g.box('lamp:paper', (0, -.374, 1.80), (.98, .02, .10), bev=0)
        g.box(IRON, (0, -.36, .36), (.72, .03, .20), bev=.01)
    elif id == 'bench_wood':
        for i in range(3):
            g.box(PLANK, (0, -.16 + .17 * i, .43), (1.6, .15, .045), bev=.01)
        for i in range(2):
            g.box(PLANK, (0, .27, .60 + .15 * i), (1.6, .04, .12), bev=.01)
        for x in (-.62, .62):
            g.box(IRON, (x, .02, .2), (.06, .46, .42), bev=.01)
            g.box(IRON, (x, .29, .55), (.05, .04, .5), bev=.005)
    elif id == 'bench_stone':
        g.box(ST, (0, 0, .39), (1.8, .5, .12), bev=.03)
        for x in (-.58, .58):
            g.box(ST, (x, 0, .16), (.3, .38, .36), bev=.03)
    elif id == 'bins':
        for i, c in enumerate(('trim:verd', 'trim:navy', 'trim:gold')):
            g.box(c, (-.4 + .4 * i, 0, .48), (.37, .48, .96), bev=.03)
            g.box(IRON, (-.4 + .4 * i, -.24, .78), (.2, .02, .08), bev=0)
    elif id == 'notice_board':
        g.put(P.board('print:pano', 1.6, .9, .82, False, 1))
        for i, x in enumerate((-.5, .1, .6)):
            with g.at(x, -.05, .95, roll=[-3, 2, -1][i]):
                g.sheet('print:poster%d' % (i % 2), .42, .58, False)
    elif id == 'planter':
        g.box(ST, (0, 0, .16), (1.2, .45, .34), bev=.03)
        L.crown(g, (0, 0, .42), (.56, .2, .2), 16, 'hyd', .36, 8, .8, .2)
    elif id == 'pots':
        for i, (x, y, r) in enumerate(((-.28, 0, .17), (.08, .08, .13), (.33, -.06, .12))):
            with g.at(x, y, 0):
                g.lathe('trim:cloth' if i else ST, [(r * .7, 0), (r, r * 1.6), (r * .85, r * 1.6), (0, r * 1.4)], 9)
            L.crown(g, (x, y, r * 2.4), (r * 1.1,) * 3, 8, ['broad1', 'hyd', 'petals'][i], r * 1.8, 9 + i, .8, .2)
    elif id == 'a_board':
        for s in (-1, 1):
            g.beam(WOOD, (0, s * .26, .02), (0, s * .02, .88), .56, .04, up=(1, 0, 0), bev=.005)
    elif id == 'crates':
        for x, y, z in ((-.2, 0, 0), (.24, .05, 0), (0, .02, .42)):
            g.box(PLANK, (x, y, z + .21), (.42, .5, .4), bev=.015)
    elif id == 'boxes':
        for x, z, s in ((-.22, 0, .5), (.28, 0, .42), (-.15, .5, .34)):
            g.box(PALE, (x, 0, z + s / 2), (s, s, s), bev=.01)
    elif id == 'lantern_red':
        g.lathe('lamp:chochin', [(.09, -.46), (.155, -.38), (.17, -.25), (.155, -.12), (.09, -.05)], 10, ang=70, bake=False)
        g.lathe(DARK, [(.09, -.05), (.09, 0), (0, 0)], 8)
        g.lathe(DARK, [(0, -.50), (.09, -.50), (.09, -.46)], 8)
    elif id == 'string_lights':
        t = np.linspace(0, 1, 9)
        c = np.column_stack([np.zeros(9), -4 * t, -.38 * 4 * t * (1 - t)])
        g.tube(IRON, c, .008, 4, (False, False))
        for p in c[1:-1]:
            with g.at(*p):
                g.lathe('lamp:bulb', [(0, -.11), (.035, -.08), (.03, -.02), (0, -.01)], 7, ang=70, bake=False)
    else:
        g.box(PALE, (0, 0, .3), (.6, .6, .6))
    return g


def props(lay):
    col = bpy.data.collections.new('standins')
    bpy.context.scene.collection.children.link(col)
    lib = {}
    for p in lay['props']:
        i = p['id']
        if i not in lib:
            tri = kit.triangles(standin(i).b)
            o = SC.to_mesh('S_' + i, {m: v[:4] for (_, m), v in tri.items()}, col)
            lib[i] = o.data
            bpy.data.objects.remove(o)
        o = bpy.data.objects.new('S_' + i, lib[i])
        x, z, y = p['pos']
        o.location = (x, y, z)
        o.rotation_euler = (0, 0, math.pi - math.radians(p['yaw']))   # 替身正面朝 -y
        o.scale = (p['scale'],) * 3
        col.objects.link(o)


def box_mesh(name, B, mat, col):
    """一批盒子 (x, y, z0, w, d, h)。"""
    B = np.array(B, float)
    c = np.array([(-.5, -.5, 0), (.5, -.5, 0), (.5, .5, 0), (-.5, .5, 0), (-.5, -.5, 1), (.5, -.5, 1), (.5, .5, 1), (-.5, .5, 1)])
    V = (c[None] * B[:, None, 3:6] + B[:, None, :3]).reshape(-1, 3)
    F = np.array([(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7)])
    F = (F[None] + 8 * np.arange(len(B))[:, None, None]).reshape(-1, 4)
    me = bpy.data.meshes.new(name)
    me.from_pydata(V.tolist(), [], F.tolist())
    a = me.color_attributes.new(name='Col', type='BYTE_COLOR', domain='CORNER')
    a.data.foreach_set('color_srgb', np.ones(len(me.loops) * 4, np.float32))
    me.materials.append(mat)
    o = bpy.data.objects.new(name, me)
    col.objects.link(o)
    return o


def backdrop(mode):
    """城市、海、远山的背景板。局部坐标：镜原市在东南。"""
    col = bpy.data.collections.new('backdrop')
    bpy.context.scene.collection.children.link(col)
    q = np.random.default_rng(5)
    M = lambda n, c, s: SC.plain('bg_' + n, c, s, mode, cull=False)
    road, walk, sea = M('road', '#8E93A6', '#6F7594'), M('walk', '#DAD8DE', '#A6A3C2'), M('sea', '#6DB9DC', '#5C93C8')
    box_mesh('bg_ground', [(160, -160, -.06, 500, 500, .06)], road, col)
    cx = [0, 160, 320]
    B = [(x, y, 0, 146, 146, .12) for x in cx for y in (0, -160, -320) if (x, y) != (0, 0)]
    box_mesh('bg_blocks', B, walk, col)
    walls = [('#F3EADB', '#B5A6C6'), ('#E6EEF5', '#A7B0D2'), ('#F7DCD3', '#BC9DBE'), ('#DDE7DC', '#9FAEC2')]
    roofs = [('#4F6288', '#3D4674'), ('#C0705E', '#86507A'), ('#7E9C8C', '#5F7391'), ('#E9E4DE', '#A9A3C2')]
    wb, rb = [[] for _ in walls], [[] for _ in roofs]
    win = []
    for bx, by, *_ in B:
        for i in range(5):
            for j in range(5):
                if q.random() < .16:
                    continue
                x, y = bx - 56 + 28 * i + q.uniform(-3, 3), by - 56 + 28 * j + q.uniform(-3, 3)
                school = (bx, by) == (160, 0)
                w, d, h = q.uniform(12, 20), q.uniform(11, 18), q.uniform(6, 10) if by > -200 else q.uniform(5, 9)
                if school:
                    w, d, h = q.uniform(18, 25), q.uniform(11, 14), q.uniform(9, 14)
                k, m = int(q.integers(4)), int(q.integers(4))
                wb[k].append((x, y, 0, w, d, h))
                rb[m].append((x, y, h, w + .8, d + .8, .7))
                for z in np.arange(1.6, h - 1.2, 3.0):
                    win.append((x, y, z, w + .12, d * .8, 1.2))
                    win.append((x, y, z, w * .8, d + .12, 1.2))
    for i in range(4):
        box_mesh('bg_w%d' % i, wb[i], M('w%d' % i, *walls[i]), col)
        box_mesh('bg_r%d' % i, rb[i], M('r%d' % i, *roofs[i]), col)
    box_mesh('bg_win', win, SC.plain('bg_win', '#8FB4D6', '#7387B8', mode, 'opaque' if mode != 'night' else 'lamp', False) if mode != 'night' else SC.plain('bg_win', '#FFD9A0', '#FFD9A0', mode, 'lamp', False), col)
    box_mesh('bg_sea', [(300, -2320, -3, 9000, 4000, .5)], sea, col)
    for i, (cx_, cy_, r, h, c, s) in enumerate(((-190, 40, 90, 34, '#7DB595', '#6FA592'), (-60, 190, 110, 44, '#7DB595', '#6FA592'), (90, 230, 120, 40, '#86BC9C', '#77AC9A'), (-190, -150, 80, 16, '#8CC09F', '#7DB09D'),
                                              (1500, -900, 420, 70, '#8FB9C9', '#7D9CC4'), (-500, -2300, 600, 90, '#9CC3D6', '#89A6CC'), (-700, -900, 520, 110, '#93BBC8', '#7F9EC5'))):
        n, m = 40, 12
        a, t = np.meshgrid(np.linspace(0, 2 * math.pi, n, endpoint=False), np.linspace(0, 1, m), indexing='ij')
        w = 1 + .16 * np.sin(a * 3 + i) + .09 * np.sin(a * 7 + 2 * i)
        V = np.stack([cx_ + np.cos(a) * r * w * t, cy_ + np.sin(a) * r * w * t, -2 + h * np.cos(t * math.pi / 2) ** 1.3 * (1 + .14 * np.sin(a * 5 + t * 6))], -1).reshape(-1, 3)
        F = [(u * m + v, u * m + v + 1, (u + 1) % n * m + v + 1, (u + 1) % n * m + v) for u in range(n) for v in range(m - 1)]
        me = bpy.data.meshes.new('bg_hill')
        me.from_pydata(V.tolist(), [], F)
        c_ = me.color_attributes.new(name='Col', type='BYTE_COLOR', domain='CORNER')
        c_.data.foreach_set('color_srgb', np.ones(len(me.loops) * 4, np.float32))
        me.materials.append(M('hill%d' % i, c, s))
        col.objects.link(bpy.data.objects.new('bg_hill', me))


# 视角：眼睛 (x, y, 离地高)，目标 (x, y, z)，水平视角
VIEWS = {
    'gate': ((-3.2, -79.0, 1.6), (.6, -58, 4.6), 66),
    'sando': ((1.5, -65.2, 1.6), (-.6, -48, 5.6), 68),
    'tea': ((3.4, -43.9, 1.6), (13.5, -41.0, 6.0), 74),
    'stalls': ((4.0, -37.6, 1.6), (-12.5, -42.2, 5.6), 70),
    'tunnel': ((4.3, -31.3, 1.6), (3.2, -20, 8.6), 64),
    'landing': ((3.4, -17.4, 1.6), (-2.6, -8, 12.4), 70),
    'precinct': ((-1.6, -5.2, 1.5), (.3, 14, 16.8), 68),
    'haiden': ((3.0, 7.4, 1.6), (-1.2, 14.4, 16.2), 70),
    'sacred': ((-5.6, 2.6, 1.6), (-14.4, 10.4, 16.6), 70),
    'office': ((6.6, 1.4, 1.6), (18.4, 9.6, 15.3), 68),
    'ema': ((6.7, -2.1, 1.6), (12.6, .1, 15.2), 66),
    'garden': ((9.4, 22.3, 1.6), (15.4, 28.6, 13.9), 70),
    'chimes': ((-24.6, 1.5, 1.6), (-33, 1.3, 16.6), 66),
    'bamboo': ((-30.8, -29.0, 1.6), (-37.4, -18.6, 10.6), 68),
    'lookout': ((-55.6, 8.2, 1.6), (-44, -7.5, 19.6), 74),
    'view': ((-52.4, 2.0, 1.6), (0, -60, 8), 74),
    'pond': ((60.9, -3.2, 1.6), (49.6, 9.2, 2.2), 72),
    'pond2': ((50.4, 17.9, 1.6), (53.4, 3.0, 2.0), 72),
    'cascade': ((43.6, -6.8, 1.6), (38.2, 6.6, 4.2), 50),
    'east': ((79.6, -2.4, 1.6), (64, 1.4, 3.4), 64),
    'relay': ((-6.4, 50.8, 1.6), (1.0, 58.6, 15.6), 72),
    'relay2': ((.9, 51.6, 1.6), (3.4, 57.4, 14.2), 64),
    'keeper': ((-12.2, 23.2, 1.6), (-19.4, 27.0, 15.0), 72),
    'side': ((8.4, 13.0, 1.6), (18.5, 16.0, 15.2), 66),
    'south_e': ((26, -83, 1.6), (4, -62, 5.5), 62),
    'path': ((40.4, 24.6, 1.6), (30.6, 22.0, 11.2), 66),
    'lookout2': ((-51.9, 4.2, 1.6), (-57.6, 10.0, 21.6), 74),
    'whales': ((-1.2, 2.9, 1.6), (-4.4, 6.2, 15.55), 62),
    'temizu': ((-5.0, -39.2, 1.6), (-8.4, -36.2, 5.9), 66),
    'honden': ((9.6, 21.6, 1.6), (1.4, 30.4, 17.2), 66),
    'aerial': ((95, -150, 62), (-4, 0, 6), 50),
    'stairs3': ((1.6, -14.4, 1.6), (-.6, -3, 14.6), 66),
}
NIGHT = {'night_tunnel': 'tunnel', 'night_precinct': 'precinct', 'night_relay': 'relay', 'night_pond': 'pond', 'night_gate': 'gate'}


def ground_z(x, y):
    import ground as G
    if y < -73 or x > 73:
        return .0
    w = G.walk_z(x, y)
    return w if w == w else float(G.height(x, y))


def main():
    a = sys.argv[1:]
    opt = lambda k, d: a[a.index(k) + 1] if k in a else d
    blend, lay, out = Path(a[0]).resolve(), json.load(open(a[1], encoding='utf8')), Path(a[2]).resolve()
    names = a[3].split(',') if len(a) > 3 and not a[3].startswith('--') else list(VIEWS)
    mode = opt('--mode', 'day')
    tex = Path(opt('--tex', str(blend.parent.parent.parent.parent / 'game/Assets/SystemPrompt/Resources/World/shrine/tex')))
    w, h = map(int, opt('--size', '1280x720').split('x'))
    out.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.open_mainfile(filepath=str(blend))
    far = '--far' in a                                       # 只看远景简模
    for c in bpy.data.collections:
        if c.name in (('shrine_col', 'shrine') if far else ('shrine_col', 'shrine_far')):
            for o in list(c.objects):
                bpy.data.objects.remove(o)
        elif far:
            c.hide_render = c.hide_viewport = False
            for o in c.objects:
                o.hide_render = False
                o.hide_set(False)
    SC.CYCLES = True
    SC.cy_setup(w, h, int(opt('--samples', '8')), int(opt('--threads', '0')))
    props(lay)
    if mode != 'clay':
        backdrop(mode)
    for m, s in SC.MATS.items():
        SC.cy_material(m, s, tex, mode)
    SC.world(mode)
    SC.lights(mode, [((l['pos'][0], l['pos'][2], l['pos'][1]), l['color'], l['range'], l['kind']) for l in lay['lamps']])
    for n in names:
        if n == 'top':                                       # 俯视：去掉雾和城市背景
            SC.look((0, 0, 200), (0, .01, 0), ortho=152 * w / h)
            for o in bpy.data.objects:
                if o.name.startswith('bg_'):
                    o.hide_render = True
            for m in bpy.data.materials:
                for d in (m.node_tree.nodes if m.node_tree else ()):
                    if d.type == 'MAP_RANGE':
                        d.inputs[4].default_value = 0
        else:
            (x, y, e), t, f = VIEWS[NIGHT.get(n, n)]
            SC.look((x, y, ground_z(x, y) + e), t, f)
        t = time.time()
        SC.cy_shoot(out / (n + '.jpg'), mode)
        print('渲染', n, round(time.time() - t, 1), flush=True)


if __name__ == '__main__':
    main()
