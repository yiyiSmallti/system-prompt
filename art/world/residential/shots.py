"""预览出图：街区 + 公共道具替身 + 周边示意体块。替身和体块只在这里用，不进交付文件。

python shots.py stage <贴图目录> <输出.blend> [night|white]     搭好场景存盘
python shots.py view <场景.blend> <输出目录> <机位,机位...> [宽 高 采样 后缀]
"""
import json, math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import numpy as np
import look, meshio
from look import Pv
from kit import *

LZ = 11.                                                    # 观景平台台面
# 机位：名字 -> (位置, 看向, 焦距)。都是 Blender 坐标，z 朝上；人眼高度离脚下 1.6 米左右
CAMS = dict(
    gate=((70.5, -.6, 1.72), (24., 1.6, 5.2), 24),
    apt=((26.6, -2.3, 1.72), (21.4, 24., 7.6), 19),
    aptyard=((29.4, 8.2, 1.72), (22.2, 34., 6.6), 20),
    front=((21., -3., 1.72), (20.4, 14., 5.6), 24),
    balc=((-1.2, 34., 1.72), (12.6, 26., 7.4), 26),
    lobby=((20.6, 14.2, 1.92), (14.4, 19.5, 1.5), 18),
    wash2=((36.5, -6.4, 1.72), (45., -11., 1.3), 18),
    corridor=((22.75, 15.6, 7.7), (22.5, 36., 7.0), 21),
    door=((23.2, 29.9, 7.6), (21.5, 26.4, 7.0), 20),
    foot=((4.2, -7.4, 1.72), (-9., 6.5, 4.4), 21),
    ns=((-.6, -14., 1.72), (-.8, 40., 5.2), 24),
    t1=((-23.4, -16., 4.3), (-23.6, 20., 5.4), 22),
    axis=((-10.4, .4, 4.3), (-40., -.6, 8.4), 22),
    zig=((-27.6, -4.2, 4.3), (-30.5, -20., 6.2), 20),
    t2=((-28.4, 7.6, 7.0), (-31.6, 34., 7.4), 21),
    well=((-31.2, 3.1, 7.0), (-39.5, 7.6, 7.2), 22),
    plaza=((-50.6, -5.0, 9.72), (-38., 7., 9.4), 22),
    t3=((-50.2, 21.0, 9.72), (-54.5, 44., 10.6), 22),
    obs=((-47.4, -4.4, 9.72), (-58.6, 2.4, 12.6), 20),
    view=((-41.9, -14.6, LZ + 1.6), (56., -74., 3.), 25),
    deck=((-45.6, -6.6, 9.72), (-40.6, -17.6, 10.6), 22),
    ondeck=((-44.2, -17.6, LZ + 1.6), (-30., -19.6, 11.2), 20),
    station=((-36.4, -19., LZ + 1.6), (300., -170., 0.), 55),
    park=((55.4, 5., 1.72), (52., 26., 1.9), 20),
    park2=((66.2, 14.2, 1.6), (50.6, 16.8, 2.2), 21),
    laundry=((44.4, .9, 1.72), (36.4, -7.4, 2.0), 21),
    wash=((40.1, -5.5, 1.72), (38.0, -11.4, 1.35), 18),
    clinic=((50.2, .4, 1.72), (58.2, -11., 3.2), 21),
    flower=((15.8, .8, 1.72), (8.6, -8.6, 2.4), 22),
    path=((33.0, -5.8, 1.72), (33.1, -21., 1.5), 22),
    cats=((33.6, -21.8, 1.72), (39.6, -29.6, 1.0), 20),
    bend=((33.6, -36.2, 1.72), (54., -43., 2.6), 22),
    lane_n=((24., 47.6, 1.72), (62., 48., 3.4), 22),
    garden=((34.2, -57.6, 1.72), (43., -66., 1.6), 20),
    south=((56., -78.6, 1.72), (62., -64., 2.6), 20),
    west=((-72.6, -1.2, 1.72), (-66., 9.5, 4.6), 19),
    west2=((-72.4, .6, 1.72), (-64., .2, 3.2), 20),
    t2s=((-30., -26.6, 7.0), (-31.6, -50., 6.8), 22),
    nstreet=((36.4, -1.6, 1.72), (0., 2.4, 4.2), 24),
    napt=((31.4, 6.2, 1.72), (19.4, 23., 6.), 18),
    nbalc=((-1.9, 6.4, 1.72), (12.6, 25., 5.4), 19),
    naxis=((-9.6, -.9, 4.3), (-40., .6, 9.2), 22),
    nplaza=((-39.4, 3.2, 9.72), (-57., -5.2, 12.4), 21),
    npath=((33.2, -25., 1.72), (33., -6., 2.2), 22),
    park3=((46.2, 9.3, 1.6), (54.8, 20.6, 1.4), 20),
    clay=((74., -66., 50.), (13., -6., 1.), 30),
    clay2=((66., 58., 40.), (14., 12., 3.), 28),
    aerial=((92., -92., 74.), (4., -2., 0.), 30),
    aerial2=((-20., -96., 62.), (-12., 4., 2.), 28),
)


def box(k, x0, y0, z0, x1, y1, z1, c, top=None):
    k.box(F0_, x0, y0, z0, x1, y1, z1, c, skip='z', top=top)


F0_ = Fr()


def context():
    """周边街区的示意：路、体块房子、樱花道、车站、铁路、海、远山。"""
    k = Pv()
    P = lambda x0, y0, x1, y1, z, c: k.quad((x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z), c)
    # 地面和路（只铺在本街区以外）
    for a, b, c, d in ((-700, 73, 700, 900), (-700, -245, 700, -73), (73, -73, 700, 73), (-700, -73, -73, 73)):
        P(a, b, c, d, .1, 'gr1')
    for y in (80, -80, 240):
        P(-90, y - 7, 330, y + 7, .115, 'gy')
    for x in (80, 240):
        P(x - 7, -230, x + 7, 240, .12, 'gy')
    P(-90, -73, -73, 73, .12, 'gr2')
    for i in range(40):
        P(76.4 + 0, -225 + i * 11.6, 76.7, -221 + i * 11.6, .13, 'wh')
        P(83.4, -225 + i * 11.6, 83.7, -221 + i * 11.6, .13, 'wh')
    for i in range(7):                                        # 斑马线
        P(74.5, -3. + i, 85.5, -2.55 + i, .135, 'wh')
        P(-3. + i, 74.5, -2.55 + i, 85.5, .135, 'wh')
        P(-3. + i, -85.5, -2.55 + i, -74.5, .135, 'wh')
    r = random.Random(3)
    trees = []
    # 樱花道
    P(88, -9, 232, 9, .14, 'cr')
    for i in range(13):
        for s in (-1, 1):
            trees.append(dict(id='sakura_a' if i % 2 else 'sakura_b', pos=(93 + i * 11.3, s * 11.5, .12), yaw=40 * i, scale=1.15))
            if i % 2:
                trees.append(dict(id='sakura_c', pos=(97 + i * 11.3, s * 20.5, .12), yaw=70 * i, scale=1.1))
    C = ('wf', 'cr', 'wh', 'sk', 'pk1', 'wf')
    R = ('rf', 'tr', 'rl', 'rf', 'gn')

    def house(x, y, w, d, h):
        box(k, x - w / 2, y - d / 2, .1, x + w / 2, y + d / 2, h, C[r.randrange(6)])
        c = R[r.randrange(5)]
        if r.random() < .7:
            a, b, q = w / 2 + .5, d / 2 + .5, h + w * .22
            k.quad((x - a, y - b, h), (x, y - b, q), (x, y + b, q), (x - a, y + b, h), c)
            k.quad((x, y - b, q), (x + a, y - b, h), (x + a, y + b, h), (x, y + b, q), c)
            for s in (-1, 1):
                T = [(x - w / 2, y + s * d / 2, h), (x + w / 2, y + s * d / 2, h), (x, y + s * d / 2, q - .15)]
                k.tri(*(T if s < 0 else T[::-1]), 'wf')
        else:
            box(k, x - w / 2 - .15, y - d / 2 - .15, h, x + w / 2 + .15, y + d / 2 + .15, h + .5, c)
    for x in range(98, 232, 13):                              # 樱花道两侧
        for y in (-62, -46, -31, 31, 46, 62):
            house(x + r.uniform(-1.5, 1.5), y + r.uniform(-1, 1), r.uniform(8, 11), r.uniform(8, 11), r.uniform(4.6, 6.6))
    for x in range(-68, 70, 11):                              # 老街
        for y in (-222, -205, -188, -170, -152, -135, -118, -100):
            house(x + r.uniform(-1, 1), y + r.uniform(-1, 1), r.uniform(7, 9.4), r.uniform(9, 13), r.uniform(3.2, 5.8))
    for x in range(96, 232, 17):                              # 商店街
        for y in (-214, -190, -166, -142, -118, -98):
            house(x, y, 13, 15, r.uniform(5.6, 9.))
    # 车站
    box(k, 262, -205, .1, 372, -176, 8, 'wh', 'rl')
    box(k, 296, -210, .1, 338, -172, 13, 'cr', 'gn')
    box(k, 250, -233.4, .1, 390, -222, 1.4, 'gy')
    box(k, 256, -231, 5.4, 384, -221, 5.8, 'gn')
    for i in range(12):
        box(k, 258 + i * 11, -227, 1.4, 258.4 + i * 11, -226.6, 5.4, 'wh')
    for i in range(4):
        box(k, 280 + i * 19.6, -236.6, .6, 298.6 + i * 19.6, -233.8, 4., 'wh')
        box(k, 280 + i * 19.6, -233.85, 1.7, 298.6 + i * 19.6, -233.7, 2.6, 'gn')
    # 铁路和海
    P(-700, -243, 700, -231, .13, 'bark')
    for y in (-234.3, -235.7, -238.3, -239.7):
        P(-700, y - .08, 700, y + .08, .3, 'gy')
    P(-700, -258, 700, -243, .11, 'cr')
    P(-3200, -5200, 4200, -300, -.6, 'sea')
    P(-3200, -300, 4200, -258, -.6, 'sea2')
    for i in range(60):
        x, y = r.uniform(-300, 600), r.uniform(-700, -275)
        P(x, y, x + r.uniform(8, 34), y + r.uniform(.5, 1.2), -.55, 'wh')
    for x, y, a, h in ((-420, -1500, 260, 60), (980, -1250, 170, 74), (1240, -1320, 130, 46)):          # 远处的岛，留出海平线
        k.ball(F0_.at(x, y, -2), a, 18, 5, 'gr2', h / a, 0.)
    for x, y, s in ((520, -560, 9.), (690, -640, 7.), (330, -700, 8.), (840, -520, 6.)):                 # 帆船
        box(k, x - s * .5, y - 1.2, -.6, x + s * .5, y + 1.2, 1.4, 'wh')
        k.quad((x, y, 1.4), (x + s * .5, y, 1.4), (x, y, s * 1.5), (x, y, s * 1.4), 'cr')
        k.quad((x + s * .5, y, 1.4), (x, y, 1.4), (x, y, s * 1.4), (x, y, s * 1.5), 'cr')
    box(k, 419, -262, .1, 424, -257, 17, 'wh', 'rd')            # 灯塔
    box(k, 420, -261, 17, 423, -258, 20, 'rd')
    # 北山和西边的坡
    for i in range(12):
        x = -640 + i * 120
        k.ball(F0_.at(x, 420 + 40 * (i % 3), 0), 130 + 30 * (i % 2), 14, 5, 'gr2' if i % 2 else 'pine', .72 + .2 * h01(i), 0.)
    for i in range(7):
        k.ball(F0_.at(-260 - 50 * (i % 2), -330 + i * 110, 0), 110, 14, 5, 'gr2' if i % 2 else 'pine', .5 + .2 * h01(i, 3), 0.)
    for i in range(30):                                       # 西侧和神社方向的树
        trees.append(dict(id='tree_green_a' if i % 3 else 'pine', pos=(-81 - 9 * h01(i), -70 + i * 4.9, .1), yaw=33 * i, scale=1.1 + .4 * h01(i, 1)))
    for i in range(26):
        trees.append(dict(id=('tree_green_b', 'pine', 'sakura_c')[i % 3], pos=(-70 + i * 5.6, 98 + 14 * h01(i, 5), .1), yaw=70 * i, scale=1.2 + .4 * h01(i, 2)))
    return k, trees


def lights(k):
    """夜里的点光：建模件自带的灯，加上公共道具里会亮的那些。"""
    L = [(l['pos'], l['range'], l['color']) for l in k.lamps]
    for p in k.props:
        x, y, z = p['pos']
        a = math.radians(p['yaw'])
        if p['id'] == 'lamp_street':
            L.append(((x + math.sin(a) * 1.2, y + math.cos(a) * 1.2, z + 6.2), 11, '#FFE2B0'))
        elif p['id'] == 'lamp_retro':
            L.append(((x, y, z + 3.3), 7, '#FFD9A0'))
        elif p['id'].startswith('vending'):
            L.append(((x + math.sin(a) * .9, y + math.cos(a) * .9, z + 1.3), 4, '#DDF0FF'))
    look.LAMPS[:] = [(tuple(p), r) for p, r, _ in L]
    bpy.context.scene['lamps'] = json.dumps(look.LAMPS)


def objects(k, M, coll, root=None, ao=True):
    """主模型切九块、活动件各自成对象，返回对象列表。"""
    d = meshio.arrays(k.hi)
    act = {n: (meshio.arrays(s), o) for n, (s, o) in k.objs.items()}
    if ao:
        d['R'] = meshio.bake_ao(d, [d])
        for n, (a, o) in act.items():
            a['R'] = meshio.bake_ao(a, [a, d], 2)
    c = d['V'][d['T']].mean(1)
    cx, cy = np.digitize(c[:, 0], (-73 + 146 / 3, 73 - 146 / 3)), np.digitize(c[:, 1], (-73 + 146 / 3, 73 - 146 / 3))
    out = []
    for i in range(3):
        for j in range(3):
            m = (cx == i) & (cy == j)
            if m.any():
                out.append(meshio.make('V_%d_%d' % (i, j), meshio.subset(d, m), M, coll, root=root))
    for n, (a, o) in act.items():
        out.append(meshio.make(n, a, M, coll, o, root))
    return out


def stage(tex, out, mode=''):
    from town import town
    night, white = mode == 'night', mode == 'white'
    tex = os.path.abspath(tex)
    reg = meshio.full_reg(json.load(open(os.path.join(tex, 'reg.json'))))
    k = town(reg)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    M = {n: look.toon(n, m, tex, night, white) for n, m in meshio.MATS.items()}
    objects(k, M, bpy.context.scene.collection)
    look.sky(night)
    look.sun(night)
    c, trees = context()
    tmp = os.path.dirname(os.path.abspath(out))
    look.place(k.props, tex, tmp, night, white, trees)
    cm = {n: bpy.data.materials['pv_' + n] for n in look.PAL}
    d = meshio_ctx(c, cm)
    bpy.context.scene.collection.objects.link(d)
    look.clouds(tmp, night)
    if night:
        lights(k)
    bpy.context.scene['mode'] = mode
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(out), compress=False)
    return k


def meshio_ctx(k, M):
    names = sorted({f[0] for f in k.hi.F})
    me = bpy.data.meshes.new('ctx')
    me.from_pydata(k.hi.V, [], [f[2] for f in k.hi.F])
    for n in names:
        me.materials.append(M[n])
    me.polygons.foreach_set('material_index', [names.index(f[0]) for f in k.hi.F])
    me.polygons.foreach_set('use_smooth', [f[1] for f in k.hi.F])
    ca = me.color_attributes.new('Col', 'BYTE_COLOR', 'CORNER')
    ca.data.foreach_set('color_srgb', [1., 0., 0., 1.] * len(me.loops))
    me.update()
    return bpy.data.objects.new('ctx', me)


def view(blend, out, names, w=960, h=540, samples=4, ext='png'):
    bpy.ops.wm.open_mainfile(filepath=os.path.abspath(blend))
    mode = bpy.context.scene.get('mode', '')
    look.LAMPS[:] = json.loads(bpy.context.scene.get('lamps', '[]'))
    for n in names:
        out_, n = (n.split('=') if '=' in n else (n, n))      # 可以写成 文件名=机位
        if n == 'top':
            o = look.camera((0, 0, 160.), (0, .001, 0), 30)
            o.rotation_quaternion = (1, 0, 0, 0)
            o.data.type, o.data.ortho_scale = 'ORTHO', 152 * w / h if w > h else 152
        else:
            p, q, l = CAMS[n]
            look.camera(p, q, l)
        look.render(os.path.join(out, '%s.%s' % (out_, ext)), w, h, samples, mode == 'night', mode == 'white', .3 if n in ('top', 'aerial', 'aerial2') else 1.)


if __name__ == '__main__':
    a = sys.argv[1:]
    if a[0] == 'stage':
        stage(a[1], a[2], a[3] if len(a) > 3 else '')
    else:
        view(a[1], a[2], a[3].split(','), *(int(x) for x in a[4:7]), *(a[7:8]))
