"""预览用：两段平涂材质、天空、太阳、公共道具的同尺寸替身。只用来出图，不进交付的 FBX。"""
import math, random
from pathlib import Path
import bpy
import numpy as np
from mathutils import Vector, Matrix
from PIL import Image, ImageDraw, ImageFilter
from kit import *
import meshio

SUN = Vector((-.46, -.62, 1.05)).normalized()          # 太阳方向：下午，西南
HAZE = '#D3E8F6'


def lin(h):
    h = h.lstrip('#')
    return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)) + (1.,)


class N:
    """少写几行的节点搭建。"""
    def __init__(s, tree):
        s.t = tree
        tree.nodes.clear()

    def __call__(s, kind, *ins, **kw):
        n = s.t.nodes.new(kind)
        for k, v in kw.items():
            setattr(n, k, v)
        for i, v in enumerate(ins):
            if v is None:
                continue
            if hasattr(v, 'is_output'):
                s.t.links.new(v, n.inputs[i])
            else:
                n.inputs[i].default_value = v
        return n

    def math(s, op, a, b=None, c=None, clamp=False):
        n = s.t.nodes.new('ShaderNodeMath')
        n.operation, n.use_clamp = op, clamp
        for i, v in enumerate((a, b, c)):
            if v is None:
                continue
            if hasattr(v, 'is_output'):
                s.t.links.new(v, n.inputs[i])
            else:
                n.inputs[i].default_value = v
        return n.outputs[0]

    def mix(s, op, f, a, b):
        n = s.t.nodes.new('ShaderNodeMix')
        n.data_type, n.blend_type = 'RGBA', op
        for i, v in ((0, f), (6, a), (7, b)):
            if hasattr(v, 'is_output'):
                s.t.links.new(v, n.inputs[i])
            else:
                n.inputs[i].default_value = v
        return n.outputs[2]


NIGHT = (.36, .40, .66)


def toon(name, d, texdir, night=False, white=False, haze=True):
    """亮 = color×贴图，暗 = shade×贴图，乘顶点色 R；夜里窗按 B 随机亮、招牌和灯自发光。

    Cycles 只负责求交和一盏太阳的硬影，亮暗两套颜色写进 AOV，到 render() 里按阈值二选一。
    """
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    n = N(m.node_tree)
    kind = d['kind']
    attr = n('ShaderNodeVertexColor', layer_name='Col')
    rgb = n('ShaderNodeSeparateColor', attr.outputs[0])
    R = n.math('POWER', rgb.outputs[0], (1. if white else 1 / 2.2))      # 白模把遮蔽加深，看得清结构
    B = n.math('POWER', rgb.outputs[2], 1 / 2.2)
    col, sh = lin(d['color']), lin(d['shade'])
    if white:
        col, sh = (lin('#CFCBCA'), lin('#8784A8')) if kind == 'ground' else (lin('#DEDDE2'), lin('#9391B4')) if name.startswith('pv_') else (lin('#F5F2EE'), lin('#9A97BC'))
    if night:
        col = tuple(a * b for a, b in zip(col, NIGHT + (1.,)))
        sh = tuple(a * b * .66 for a, b in zip(sh, NIGHT + (1.,)))
    alpha = tex = None
    if d['tex']:
        im = bpy.data.images.load(str(Path(texdir) / d['tex']), check_existing=True)
        im.colorspace_settings.name = 'Non-Color'
        im.alpha_mode = 'CHANNEL_PACKED'
        tx = n('ShaderNodeTexImage', image=im)
        if kind == 'cutout':
            alpha = n.math('GREATER_THAN', tx.outputs[1], .5)
        if not white:
            tex = tx.outputs[0]
    Rc = n('ShaderNodeCombineColor', R, R, R).outputs[0]

    def full(c):
        o = n.mix('MULTIPLY', 1., c, tex) if tex is not None else c
        return n.mix('MULTIPLY', 1., o, Rc)
    lit, shd = full(col), full(sh)
    flag = 5. if name.startswith('pv_sea') else 1. if kind != 'cutout' or name == 'pv_clip' else 4. if name.startswith('pv_') else 2.
    if night and kind in ('window', 'sign', 'lamp'):
        flag = 3.
        if kind == 'window':
            on = n.math('GREATER_THAN', B, .5)
            glow = n.mix('ADD', .35, n.mix('MULTIPLY', 1., (1., .84, .58, 1), tex), (.5, .36, .16, 1))
            lit, shd = n.mix('MIX', on, lit, glow), n.mix('MIX', on, shd, glow)
        elif kind == 'sign':
            lit = shd = n.mix('MULTIPLY', 1., tex, (1., .97, .92, 1))
        else:
            lit = shd = n('ShaderNodeCombineColor', 1., .93, .72).outputs[0]
    geo = n('ShaderNodeNewGeometry')
    back = geo.outputs[6]
    if kind == 'cutout':
        a = alpha
    elif kind == 'glass':
        a = 0.
    else:                                                     # 单面材质：镜头看背面是空的，和引擎里一样
        a = n.math('SUBTRACT', 1., n.math('MULTIPLY', back, n('ShaderNodeLightPath').outputs[0]))
    # 叶片用外扩的法线自己算受光，翻面时把法线翻回来
    flip = n.math('SUBTRACT', 1., n.math('MULTIPLY', back, 2.))
    ndl = n.math('MULTIPLY', n('ShaderNodeVectorMath', geo.outputs[1], tuple(SUN), operation='DOT_PRODUCT').outputs[1], flip)

    def aov(tag, c):
        q = n('ShaderNodeOutputAOV')
        q.aov_name = tag
        n.t.links.new(n('ShaderNodeVectorMath', c, n('ShaderNodeCombineXYZ', a, a, a).outputs[0], operation='MULTIPLY').outputs[0], q.inputs[0])
    if kind == 'glass':
        g = float(d.get('alpha', .3))
        q = n('ShaderNodeOutputAOV')
        q.aov_name = 'gls'
        c = n.mix('MULTIPLY', 1., lit, (g, g, g, 1.))
        n.t.links.new(c, q.inputs[0])
        q = n('ShaderNodeOutputAOV')
        q.aov_name = 'gla'
        q.inputs[1].default_value = g
        sf = n('ShaderNodeBsdfTransparent').outputs[0]
    else:
        aov('lit', lit)
        aov('shd', shd)
        aov('aux', n('ShaderNodeCombineXYZ', ndl, flag, 1.).outputs[0])
        d1 = n('ShaderNodeBsdfDiffuse', (1, 1, 1, 1)).outputs[0]
        if kind == 'cutout':
            d1 = n('ShaderNodeMixShader', .5, d1, n('ShaderNodeBsdfTranslucent', (1, 1, 1, 1)).outputs[0]).outputs[0]
        sf = n('ShaderNodeMixShader', a, n('ShaderNodeBsdfTransparent').outputs[0], d1).outputs[0]
    n.t.links.new(sf, n('ShaderNodeOutputMaterial').inputs[0])
    return m


def flatmat(name, color, shade, night=False, tex=None, white=False):
    """替身用的纯色平涂。"""
    d = dict(kind='opaque' if tex is None else 'cutout', color=color, shade=shade, tex='', night=0)
    if tex:
        d['tex'] = tex[1]
        return toon(name, d, tex[0], night, white)
    return toon(name, d, '', night, white)


def sky(night=False):
    w = bpy.data.worlds.new('sky')
    bpy.context.scene.world = w
    w.use_nodes = True
    n = N(w.node_tree)
    tc = n('ShaderNodeTexCoord')
    z = n('ShaderNodeSeparateXYZ', tc.outputs[0]).outputs[2]
    f = n.math('POWER', n.math('MULTIPLY', z, 1.6, clamp=True), .62)
    a, b = (lin('#E3F3FC'), lin('#6FB2EA')) if not night else (lin('#5A5E96'), lin('#151B45'))
    c = n.mix('MIX', f, a, b)
    g = n('ShaderNodeGamma', c, 2.2).outputs[0]
    lp = n('ShaderNodeLightPath')
    w.cycles.sampling_method = 'NONE'
    bg = n('ShaderNodeBackground', g, 1.)
    dark = n('ShaderNodeBackground', (0, 0, 0, 1), 0.)
    mx = n('ShaderNodeMixShader', lp.outputs[0], dark.outputs[0], bg.outputs[0])
    n.t.links.new(mx.outputs[0], n('ShaderNodeOutputWorld').inputs[0])


def sun(night=False):
    l = bpy.data.lights.new('sun', 'SUN')
    l.energy = math.pi
    l.angle = 0.
    l.use_shadow = True
    o = bpy.data.objects.new('sun', l)
    d = SUN
    o.rotation_mode = 'QUATERNION'
    o.rotation_quaternion = d.to_track_quat('Z', 'Y')
    bpy.context.scene.collection.objects.link(o)


# ---------------------------------------------------------------- 替身贴图：花团、叶团、云
def blobtex(path, cols, seed, n=420, size=256, leaf=False):
    r = random.Random(seed)
    im = Image.new('RGBA', (size * 2, size * 2), hexa(cols[0], 0))
    d = ImageDraw.Draw(im)
    for i in range(n):
        t = i / n
        a, q = r.random() * TAU, math.sqrt(r.random()) * (.96 - .12 * t)
        q *= .84 + .16 * math.sin(a * 5 + seed)
        x, y = size + math.cos(a) * q * size * .86, size + math.sin(a) * q * size * .86
        c = cols[min(len(cols) - 1, int((t * .75 + r.random() * .25 + (-(y - size) / size) * .18) * len(cols)))] if t > .2 else cols[0]
        s = size * r.uniform(.05, .085)
        if leaf:
            an = r.random() * TAU
            p = [(x + math.cos(an) * s * 1.5, y + math.sin(an) * s * 1.5), (x + math.cos(an + 1.6) * s * .7, y + math.sin(an + 1.6) * s * .7), (x - math.cos(an) * s * 1.2, y - math.sin(an) * s * 1.2), (x + math.cos(an - 1.6) * s * .7, y + math.sin(an - 1.6) * s * .7)]
            d.polygon(p, fill=hexa(c))
        else:
            for k in range(5):
                an = TAU * k / 5 + i
                d.ellipse([x + math.cos(an) * s * .62 - s * .55, y + math.sin(an) * s * .62 - s * .55, x + math.cos(an) * s * .62 + s * .55, y + math.sin(an) * s * .62 + s * .55], fill=hexa(c))
            if i % 3 == 0:
                d.ellipse([x - s * .2, y - s * .2, x + s * .2, y + s * .2], fill=hexa('#F0A9BF'))
    im.resize((size, size), Image.LANCZOS).save(path)


def cliptex(path, size=256):
    """修剪过的绿篱：四方连续的叶子，留一点透空。"""
    r = random.Random(12)
    im = Image.new('RGBA', (size * 2, size * 2), hexa('#5E9E58', 0))
    d = ImageDraw.Draw(im)
    S = size * 2
    for i in range(1500):
        x, y, an, s = r.random() * S, r.random() * S, r.random() * TAU, S * r.uniform(.022, .036)
        c = ('#4F8B52', '#5E9E58', '#6DAE5A', '#7DBB62', '#93CB6E')[min(4, int(i / 1500 * 3.4 + r.random() * 1.6))]
        for dx in (-S, 0, S):
            for dy in (-S, 0, S):
                X, Y = x + dx, y + dy
                if -s * 2 < X < S + s * 2 and -s * 2 < Y < S + s * 2:
                    d.polygon([(X + math.cos(an) * s * 1.4, Y + math.sin(an) * s * 1.4), (X + math.cos(an + 1.6) * s * .75, Y + math.sin(an + 1.6) * s * .75), (X - math.cos(an) * s * 1.2, Y - math.sin(an) * s * 1.2), (X + math.cos(an - 1.6) * s * .75, Y + math.sin(an - 1.6) * s * .75)], fill=hexa(c))
    im.resize((size, size), Image.LANCZOS).save(path)


def hexa(h, a=255):
    h = h.lstrip('#')
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4)) + (a,)


def cloudtex(path, seed):
    r = random.Random(seed)
    W, H = 1024, 512
    m = Image.new('L', (W, H), 0)
    d = ImageDraw.Draw(m)
    L = []
    for i in range(26):
        x = r.uniform(.14, .86)
        h = (1 - abs(x - .5) * 2) ** .7
        L.append((x * W, H * .78 - r.random() * h * H * .5, r.uniform(.05, .13) * W * (.5 + .6 * h)))
    for x, y, s in L:
        d.ellipse([x - s, y - s, x + s, y + s], fill=255)
    d.rectangle([0, H * .8, W, H], fill=0)
    m = m.filter(ImageFilter.GaussianBlur(2))
    lo = Image.new('L', (W, H), 0)
    d = ImageDraw.Draw(lo)
    for x, y, s in L:
        d.ellipse([x - s * .86 - s * .16, y - s * .86 - s * .2, x + s * .86 - s * .16, y + s * .86 - s * .2], fill=255)
    lo = lo.filter(ImageFilter.GaussianBlur(9))
    a, b = np.array(hexa('#FFFFFF')[:3], float), np.array(hexa('#CFE0F4')[:3], float)
    q = np.array(lo, float)[..., None] / 255
    rgb = b + (a - b) * q
    Image.fromarray(np.concatenate([rgb, np.array(m, float)[..., None]], 2).round().astype(np.uint8), 'RGBA').save(path)


# ---------------------------------------------------------------- 替身
class Pv(Kit):
    """替身几何，材质名直接当颜色键。"""
    def __init__(k):
        reg = {}
        for n in PAL:
            reg[n] = dict(mat=n, kind='sw', u0=0., v0=0., u1=1., v1=1., w=.6, h=.6)
        reg['clip'] = dict(mat='clip', kind='sw', u0=0., v0=0., u1=1., v1=1., w=.6, h=.6)
        super().__init__(reg)


PAL = dict(bark=('#8C6A5C', '#5E4A62'), pk1=('#FAD9E3', '#D9A9CC'), pk2=('#F6C4D4', '#CE97BF'), gr1=('#9BCF6E', '#5F9A78'), gr2=('#7DBB62', '#4F8872'), pine=('#5F9E6C', '#3F6E6C'), gk=('#BFDB6B', '#7FA66E'),
           wh=('#F7F6F2', '#BDBAD8'), gy=('#C9CEDA', '#8F8FB5'), dg=('#6B7088', '#4A4B6E'), bl=('#6EA6E2', '#5272B5'), rd=('#E0695F', '#A4506F'), yl=('#F7CF5E', '#C49A72'), wd=('#C69A6B', '#8E6A74'), cr=('#F4E8CF', '#BFB0CC'), gn=('#5FBF86', '#3F8579'),
           sk=('#CDE8F7', '#93AED8'), bk=('#4B4F68', '#363857'), lp=('#FFF1C9', '#EBD8CF'), tr=('#D98A66', '#A06078'), sea=('#4FA9E0', '#4394D2'), sea2=('#7CCBEA', '#6DB4DC'), rf=('#5F77A3', '#46557F'), wf=('#F2ECE0', '#BDB2CF'), rl=('#B9BDCC', '#8285AC'))


def tree(k, H, R, bark, cards, seed, trunk=.2, lay=3):
    """树干加一圈圈朝外的花团卡片；返回卡片中心，用来做朝外的法线。"""
    r = random.Random(seed)
    h0 = H * .34
    lean = (r.uniform(-.25, .25), r.uniform(-.25, .25))
    top = (lean[0], lean[1], h0)
    k.tube([(0, 0, -.05), (lean[0] * .4, lean[1] * .4, h0 * .55), top], [trunk, trunk * .75, trunk * .62], 7, bark, caps=False)
    for i in range(5):
        a = TAU * i / 5 + r.random()
        q = R * r.uniform(.45, .65)
        k.tube([top, (top[0] + math.cos(a) * q * .5, top[1] + math.sin(a) * q * .5, h0 + (H - h0) * .28), (math.cos(a) * q, math.sin(a) * q, h0 + (H - h0) * r.uniform(.42, .7))], [trunk * .5, trunk * .32, trunk * .14], 5, bark, caps=False)
    cz, rz = (H + h0 * .86) / 2, (H - h0 * .86) / 2
    n = int(46 * R * R / 9) + 26
    C = []
    for i in range(n):
        z = 1 - 2 * (i + .5) / n
        a = i * 2.39996 + r.random() * .4
        q = math.sqrt(1 - z * z)
        s = .82 + .12 * math.sin(a * 3 + seed) + r.random() * .06
        if z < -.55:
            s *= .92
        c = (math.cos(a) * q * R * s * .84, math.sin(a) * q * R * s * .84, cz + z * rz * s * .86)
        C.append((c, a, z, r.random()))
    return C, (0, 0, cz - rz * .25)


def standins(texdir):
    """id -> (Pv, 花叶卡片列表或 None)。尺寸照规格里的宽×深×高。"""
    D = {}

    def new(id):
        k = Pv()
        D[id] = [k, None]
        return k
    F = Fr()
    for id, H, R, s in (('sakura_a', 6.6, 3.2, 1), ('sakura_b', 7.4, 3.5, 2), ('sakura_c', 6., 3., 3), ('sakura_young', 4., 1.7, 4), ('tree_green_a', 7., 2.7, 5), ('tree_green_b', 7., 2.9, 6), ('ginkgo', 7., 2.2, 7)):
        k = new(id)
        D[id][1] = tree(k, H, R, 'bark', None, s, .2 if H > 5 else .1) + ({'s': 'sakura', 't': 'leaf', 'g': 'ginkgo'}[id[0]], 1.25 if H > 5 else .8)
    k = new('pine')                                           # 几层压扁的松针团
    k.tube([(0, 0, -.05), (.25, .1, 2.6), (-.1, .2, 5), (.1, 0, 7.4)], [.2, .16, .11, .04], 7, 'bark', caps=False)
    r, C = random.Random(8), []
    for x, y, z, q in ((.95, .3, 3.5, 1.4), (-1., .1, 4.6, 1.3), (.5, -.6, 5.6, 1.2), (-.2, .4, 6.6, 1.05), (.1, 0, 7.5, .75)):
        k.tube([(x * .1, y * .1, z - .5), (x, y, z - .12)], [.07, .04], 5, 'bark', caps=False)
        n = int(26 * q * q)
        for i in range(n):
            a, t = i * 2.4 + r.random() * .3, math.sqrt((i + .5) / n)
            C.append(((x + math.cos(a) * t * q, y + math.sin(a) * t * q, z + .3 * q * math.sqrt(max(0., 1 - t * t)) - .12), a, .5, r.random()))
    D['pine'][1] = (C, (0, 0, 1.5), 'needle', .5)
    k = new('bamboo')
    r = random.Random(4)
    C = []
    for i in range(7):
        x, y = r.uniform(-.45, .45), r.uniform(-.45, .45)
        h = r.uniform(4.9, 6)
        k.tube([(x, y, 0), (x * 1.3, y * 1.3, h * .6), (x * 2.1, y * 2.1, h)], [.045, .04, .015], 6, 'gn', caps=False)
        for j in range(5):
            C.append(((x * (1.2 + j * .2) + r.uniform(-.5, .5), y * (1.2 + j * .2) + r.uniform(-.5, .5), h * (.45 + j * .12)), r.random() * TAU, .1, r.random()))
    D['bamboo'][1] = (C, (0, 0, 3.), 'leaf', .62)
    k = new('bush_round')
    k.ball(F.at(0, 0, .34), .42, 12, 6, 'gr2', 1.)
    r = random.Random(5)
    C = []
    for i in range(44):
        z = 1 - 1.75 * (i + .5) / 44
        a, q = i * 2.39996, math.sqrt(1 - z * z)
        C.append(((math.cos(a) * q * .42, math.sin(a) * q * .42, .36 + z * .4), a, z, r.random()))
    D['bush_round'][1] = (C, (0, 0, .2), 'leaf', .19)
    k = new('hedge')
    k.box(F, -1., -.31, 0, 1., .31, .84, 'gr2', skip='zxX')
    for z_, y0, y1, nm in ((0, -.35, None, 'f'), (0, .35, None, 'b')):       # 四面和顶上贴叶子
        s_ = 1 if nm == 'f' else -1
        for i in range(2):
            x0 = -1. * s_ + i * s_
            k.quad((x0, y0, 0), (x0 + s_, y0, 0), (x0 + s_, y0 - .02 * s_ * -1, .9), (x0, y0 - .02 * s_ * -1, .9), 'clip')
    for i in range(2):
        k.quad((-1. + i, -.35, .88), (i, -.35, .88), (i, .35, .88), (-1. + i, .35, .88), 'clip')
    for s_ in (-1, 1):
        k.quad((s_ * 1.0, -.35 * s_, 0), (s_ * 1.0, .35 * s_, 0), (s_ * 1.0, .35 * s_, .9), (s_ * 1.0, -.35 * s_, .9), 'clip')
    C = []
    r = random.Random(6)
    for i in range(18):
        C.append(((-.95 + (i % 9) * .238, -.3 + (i // 9) * .6, .86 + .02 * r.random()), r.random() * TAU, .4, r.random()))
    D['hedge'][1] = (C, (0, 0, .2), 'leaf', .13)
    for id, c in (('flowers_a', 'pk2'), ('flowers_b', 'yl')):
        k = new(id)
        for i in range(22):
            a, q = i * 2.4, math.sqrt(i / 22) * .46
            k.ball(F.at(math.cos(a) * q, math.sin(a) * q, .16 + .05 * (i % 3)), .07, 6, 3, c if i % 4 else 'wh', .7)
        k.ball(F, .48, 10, 3, 'gr2', .36, 0.)
    k = new('grass')
    for i in range(12):
        a = i * 2.4
        q = .05 + .02 * i
        k.tube([(math.cos(a) * q, math.sin(a) * q, 0), (math.cos(a) * q * 1.7, math.sin(a) * q * 1.7, .28)], [.03, .004], 4, 'gr1' if i % 2 else 'gr2', caps=False)
    for id, c in (('vending_a', 'rd'), ('vending_b', 'bl')):
        k = new(id)
        k.box(F, -.575, -.375, .06, .575, .375, 1.83, c, .03)
        k.box(F, -.5, -.39, .82, .5, -.37, 1.72, 'wh')
        for i in range(24):
            k.box(F, -.44 + (i % 8) * .115, -.41, .9 + (i // 8) * .27, -.36 + (i % 8) * .115, -.385, 1.07 + (i // 8) * .27, ('rd', 'gn', 'yl', 'bl', 'cr')[(i * 7) % 5])
        k.box(F, -.4, -.39, .2, .4, -.37, .42, 'bk')
    k = new('bench_wood')
    for y in (-.2, -.05, .1):
        k.box(F, -.8, y - .06, .4, .8, y + .07, .44, 'wd', .01)
    for z in (.55, .7):
        k.box(F, -.8, .22, z, .8, .26, z + .1, 'wd', .01)
    for x in (-.65, .65):
        k.box(F, x - .03, -.24, 0, x + .03, .2, .4, 'dg')
        k.box(F, x - .03, .2, 0, x + .03, .25, .8, 'dg')
    k = new('bench_stone')
    k.box(F, -.9, -.25, .3, .9, .25, .45, 'gy', .03)
    for x in (-.6, .6):
        k.box(F, x - .12, -.2, 0, x + .12, .2, .3, 'gy')
    k = new('bins')
    for i, c in enumerate(('bl', 'gn', 'yl')):
        k.box(F, -.6 + i * .4, -.25, 0, -.22 + i * .4, .25, .92, 'gy', .03)
        k.box(F, -.6 + i * .4, -.26, .7, -.22 + i * .4, .26, 1., c, .03)
    k = new('mailbox')
    k.cyl(F, .16, 0, .5, 10, 'rd')
    k.box(F, -.25, -.25, .5, .25, .25, 1.35, 'rd', .06)
    k.box(F, -.17, -.26, 1.05, .17, -.24, 1.1, 'bk')
    for id, c in (('bike_a', 'bl'), ('bike_b', 'rd')):
        k = new(id)
        for y in (-.53, .53):
            G = Fr((0, y, .32), (0, 1, 0), (0, 0, 1), (1, 0, 0))
            k.tube([G.p(math.cos(TAU * i / 16) * .31, math.sin(TAU * i / 16) * .31, 0) for i in range(16)], .02, 5, 'bk', closed=True)
        for a, b in (((0, .53, .32), (0, .1, .35)), ((0, .1, .35), (0, .2, .75)), ((0, .53, .32), (0, .2, .72)), ((0, .1, .35), (0, -.36, .72)), ((0, .2, .7), (0, -.38, .82)), ((0, -.53, .32), (0, -.38, .95))):
            k.tube([a, b], .018, 5, c)
        k.box(F, -.07, .06, .82, .07, .34, .88, 'bk', .02)
        k.tube([(-.26, -.28, 1.), (0, -.38, .98), (.26, -.28, 1.)], .014, 5, 'gy')
        k.box(F, -.16, -.68, .72, .16, -.42, .92, 'gy', .02)
    k = new('bike_rack')
    for x in (-1.2, 1.2):
        k.tube([(x, -.3, 0), (x, -.3, .85), (x, .3, .85), (x, .3, 0)], .025, 6, 'gy')
    for z in (.4, .85):
        k.tube([(-1.2, -.3, z), (1.2, -.3, z)], .02, 6, 'gy')
    k = new('lamp_street')
    k.tube([(0, 0, 0), (0, 0, 5.9), (0, -.35, 6.4), (0, -1.1, 6.5)], [.09, .06, .05, .045], 8, 'rl')
    k.box(F, -.13, -1.5, 6.4, .13, -.95, 6.5, 'gy', .02)
    k.quad((-.1, -1.45, 6.395), (-.1, -1., 6.395), (.1, -1., 6.395), (.1, -1.45, 6.395), 'lp')
    k = new('lamp_retro')
    k.tube([(0, 0, 0), (0, 0, .5), (0, 0, 3.2)], [.09, .05, .04], 8, 'dg')
    k.lathe(F, [(.12, 3.2), (.2, 3.5), (.17, 3.55)], 6, 'lp', False)
    k.lathe(F, [(.24, 3.55), (.06, 3.74), (.03, 3.8), (0, 3.81)], 6, 'dg', False)
    k = new('utility_pole')
    k.tube([(0, 0, -.05), (0, 0, 9)], [.165, .11], 10, 'gy')
    for i in range(9):
        k.beam((-.24 if i % 2 else 0, 0, 2.4 + i * .45), (0 if i % 2 else .24, 0, 2.4 + i * .45), .02, .02, 'rl')
    k = new('road_mirror')
    k.tube([(0, 0, 0), (0, 0, 2.5)], .04, 8, 'tr')
    G = Fr((0, -.06, 2.45), (1, 0, 0), (0, 0, 1), (0, -1, 0)).pitch(8)
    k.lathe(G, [(.4, 0), (.4, .05), (.36, .06)], 18, 'tr')
    k.lathe(G, [(.36, .05), (.26, .09), (.13, .11), (0, .115)], 18, 'sk')
    k = new('guard_rail')
    for x in (-.8, .8):
        k.box(F, x - .05, -.04, 0, x + .05, .04, .75, 'gy')
    k.box(F, -1., -.07, .5, 1., .0, .78, 'wh', .02)
    k = new('bollard')
    k.cyl(F, .06, 0, .78, 10, 'yl', b=.02)
    k.lathe(F, [(.063, .55), (.063, .66)], 10, 'wh')
    k = new('planter')
    k.box(F, -.6, -.225, 0, .6, .225, .36, 'cr', .03)
    for i in range(11):
        k.ball(F.at(-.5 + i * .1, .06 * (-1) ** i, .36), .13, 7, 4, 'gr1' if i % 2 else 'gr2', .8, 0.)
    r = random.Random(9)
    for i in range(34):
        k.ball(F.at(-.52 + i * .0315, r.uniform(-.17, .17), .44 + r.uniform(0, .07)), r.uniform(.034, .052), 6, 3, ('pk2', 'yl', 'wh', 'pk1', 'rd')[i % 5], .7)
    k.box(F, -.62, -.245, .3, .62, .245, .37, 'cr', .02, skip='')
    k = new('pots')
    for i, (x, y, r) in enumerate(((-.3, 0, .13), (0, .08, .15), (.3, -.03, .12), (-.12, -.16, .09))):
        k.lathe(F.at(x, y, 0), [(r * .7, 0), (r, r * 1.6), (0, r * 1.5)], 9, ('tr', 'wh', 'tr', 'bl')[i])
        k.ball(F.at(x, y, r * 2.2), r * 1.1, 7, 4, ('gr1', 'gr2', 'pk2', 'gr1')[i])
    k = new('a_board')
    k.box(F, -.3, -.28, 0, .3, -.24, .9, 'wd', .01)
    k = new('cone')
    k.lathe(F, [(.2, 0), (.2, .04), (.13, .04), (.03, .7), (0, .7)], 10, 'tr')
    k = new('ac_unit')
    k.box(F, -.4, -.175, .04, .4, .175, .6, 'wh', .02)
    G = Fr((-.1, -.176, .32), (1, 0, 0), (0, 0, 1), (0, -1, 0))
    k.lathe(G, [(.235, 0), (.235, .012), (.21, .012)], 14, 'gy')
    k.disc(G, .21, 14, 'dg', .004)
    k.lathe(G, [(.06, .012), (.05, .02), (0, .022)], 8, 'gy')
    k = new('notice_board')
    k.box(F, -.9, -.1, .8, .9, .1, 2., 'wd', .02)
    k = new('phone_booth')
    for x in (-.44, .44):
        for y in (-.44, .44):
            k.box(F, x - .035, y - .035, 0, x + .035, y + .035, 2.2, 'gn')
    k.box(F, -.475, -.475, 2.12, .475, .475, 2.3, 'gn', .03)
    for z in (.05, .9, 1.5):
        for a_ in range(4):
            G = F.at(0, 0, 0, 90 * a_)
            k.box(G, -.44, -.465, z, .44, -.44, z + .06, 'gn')
    k.box(F, -.2, .2, .9, .2, .42, 1.6, 'gy', .03)
    k = new('fountain_drink')
    k.box(F, -.2, -.2, 0, .2, .2, .9, 'gy', .04)
    k.cyl(F, .13, .9, .95, 10, 'sk')
    k = new('crates')
    for x, z, c in ((-.22, 0, 'yl'), (.22, 0, 'bl'), (-.05, .45, 'rd')):
        k.box(F, x - .22, -.28, z, x + .22, .28, z + .42, c, .02)
    k = new('boxes')
    k.box(F, -.5, -.35, 0, .1, .35, .45, 'wd', .01)
    k.box(F, .12, -.3, 0, .5, .3, .35, 'wd', .01)
    k.box(F, -.4, -.3, .45, .1, .25, .8, 'wd', .01)
    k = new('cafe_set')
    k.cyl(F, .4, .7, .74, 14, 'wh')
    k.cyl(F, .03, 0, .7, 6, 'dg')
    for x in (-.6, .6):
        k.box(F, x - .2, -.2, .4, x + .2, .2, .44, 'wd', .01)
        k.box(F, x - .02, -.02, 0, x + .02, .02, .4, 'dg')
    k = new('parasol_set')
    k.lathe(F, [(1.1, 1.95), (.6, 2.25), (0, 2.4)], 8, 'pk2', False)
    k.cyl(F, .03, 0, 2.3, 6, 'wh')
    k.cyl(F, .4, .7, .74, 14, 'wh')
    k = new('wifi_beacon')
    k.cyl(F, .4, 0, .3, 12, 'wh', b=.03)
    k.cyl(F, .12, .3, 2.6, 10, 'gn')
    k.ball(F.at(0, 0, 2.9), .28, 12, 6, 'lp')
    k = new('scooter')
    for y in (-.6, .55):
        G = Fr((-.05, y, .22), (0, 1, 0), (0, 0, 1), (1, 0, 0))
        k.lathe(G, [(.12, 0), (.22, .01), (.22, .09), (.12, .1)], 12, 'bk')
    k.box(F, -.16, -.02, .3, .16, .72, .74, 'sk', .08)
    k.box(F, -.13, 0, .74, .13, .65, .84, 'bk', .04)
    k.box(F, -.15, -.5, .2, .15, 0, .3, 'sk', .03)
    k.tube([(0, -.6, .25), (0, -.42, 1.)], .05, 8, 'sk')
    k.tube([(-.3, -.36, 1.), (.3, -.36, 1.)], .02, 6, 'bk')
    for id, c, L, H, W in (('car_kei', 'sk', 3.4, 1.7, 1.47), ('car_sedan', 'wh', 4.6, 1.45, 1.75), ('car_van', 'cr', 4.7, 1.95, 1.75), ('car_taxi', 'gn', 4.6, 1.5, 1.75), ('truck_small', 'wh', 4.7, 1.95, 1.7)):
        k = new(id)
        w, l = W / 2, L / 2
        hood = {'car_kei': .55, 'car_van': .5, 'car_sedan': 1.1, 'car_taxi': 1.1, 'truck_small': .3}[id]
        tail = {'car_sedan': .75, 'car_taxi': .75}.get(id, .08)
        b = .8
        G = Fr((0, 0, 0), (0, 1, 0), (0, 0, 1), (1, 0, 0))
        body = [(-l, .28), (l, .28), (l, b), (-l + hood * .6, b), (-l + .05, b - .16)]
        k.prism(G, body, -w, w, c, 'zZ')
        cab = [(-l + hood, b), (l - tail, b), (l - tail - .22, H), (-l + hood + .62, H)]
        if id != 'truck_small':
            k.prism(G, cab, -w + .06, w - .06, c, 'zZ')
            gl = [(-l + hood + .16, b + .05), (l - tail - .14, b + .05), (l - tail - .28, H - .12), (-l + hood + .62, H - .12)]
            for s in (-1, 1):
                Q = Fr(G.p(0, 0, s * (w - .05)), G.x if s > 0 else tuple(-q for q in G.x), G.y, tuple(q * s for q in G.z))
                k.flat(Q, gl if s > 0 else [(-x, y) for x, y in gl[::-1]], 'bk', 0.)
            a0, a1 = G.p(-l + hood + .03, b + .05, 0), G.p(-l + hood + .57, H - .08, 0)
            k.quad((-w + .16, a0[1] - .02, a0[2]), (w - .16, a0[1] - .02, a0[2]), (w - .2, a1[1] - .02, a1[2]), (-w + .2, a1[1] - .02, a1[2]), 'bk')
            a0, a1 = G.p(l - tail - .02, b + .06, 0), G.p(l - tail - .2, H - .1, 0)
            k.quad((w - .16, a0[1] + .02, a0[2]), (-w + .16, a0[1] + .02, a0[2]), (-w + .2, a1[1] + .02, a1[2]), (w - .2, a1[1] + .02, a1[2]), 'bk')
            for s in (-1, 1):
                e = s * (w + .004)
                for y in (-l + hood + .35, -l + hood + .35 + (L - hood - tail) * .42):           # 门缝和把手
                    k.box(F, min(e, s * w), y, .36, max(e, s * w), y + .015, b + .02, 'bk')
                    k.box(F, min(e, s * (w + .02)), y + .12, .7, max(e, s * (w + .02)), y + .26, .73, 'gy')
                k.box(F, min(s * (w - .06), s * (w + .16)), -l + hood + .3, b + .06, max(s * (w - .06), s * (w + .16)), -l + hood + .38, b + .2, c, .02)
        else:
            k.box(F, -w + .03, -l + .02, b, w - .03, -l + 1.5, H, c, .08)
            k.quad((-w + .16, -l - .004, b + .1), (w - .16, -l - .004, b + .1), (w - .2, -l - .004, H - .15), (-w + .2, -l - .004, H - .15), 'bk')
            k.box(F, -w, -l + 1.6, b, w, l, b + .35, 'bl')
        for x in (-w - .005, w - .175):
            for y in (-l + .72, l - .72):
                G2 = Fr((x, y, .3), (0, 1, 0), (0, 0, 1), (1, 0, 0))
                k.lathe(G2, [(0, 0), (.29, .0), (.3, .02), (.3, .16), (.29, .18), (0, .18)], 14, 'bk')
                k.disc(Fr(G2.p(0, 0, .182), G2.x, G2.y, G2.z), .16, 10, 'gy')
                k.disc(Fr(G2.p(0, 0, -.002), G2.y, G2.x, tuple(-q for q in G2.z)), .16, 10, 'gy')
        for x in (-w + .12, w - .38):
            k.box(F, x, -l - .015, .55, x + .26, -l + .02, .7, 'lp', .01)
            k.box(F, x, l - .02, .55, x + .26, l + .015, .7, 'rd', .01)
        k.box(F, -.2, -l - .055, .36, .2, -l, .48, 'wh')
        for y0, y1 in ((-l - .05, -l + .12), (l - .12, l + .05)):
            k.box(F, -w + .02, y0, .27, w - .02, y1, .46, 'gy', .03)
    k = new('cat')                                            # 动物别人做，这里只看比例
    k.ball(F.at(0, .05, .13), .12, 9, 6, 'cr', 1.25)
    k.ball(F.at(0, -.05, .32), .085, 9, 6, 'cr')
    for x in (-.05, .05):
        k.lathe(F.at(x, -.05, .38), [(.03, 0), (0, .06)], 4, 'cr', False)
    k.tube([(0, .15, .05), (.1, .22, .06), (.2, .16, .08)], .022, 6, 'cr')
    k = new('person')                                         # 一米六五的比例人
    k.tube([(0, 0, 0), (0, 0, .8)], [.09, .13], 8, 'dg')
    k.tube([(0, 0, .8), (0, 0, 1.35)], [.16, .17], 8, 'pk2')
    k.ball(F.at(0, 0, 1.52), .13, 10, 6, 'cr')
    return D


def place(props, texdir, tmp, night=False, white=False, extra=()):
    """把 layout 里的公共道具用替身摆出来。"""
    tmp = Path(tmp)
    blobtex(tmp / 'pv_sakura.png', ['#EFB4C8', '#F6C6D6', '#FAD5E0', '#FCE4EB', '#FFF3F6'], 3)
    blobtex(tmp / 'pv_leaf.png', ['#5E9E58', '#74B45C', '#8CC765', '#A6D873', '#C0E688'], 5, leaf=True)
    blobtex(tmp / 'pv_ginkgo.png', ['#86B455', '#A2CB5E', '#BCDC6C', '#D2E985'], 7, leaf=True)
    blobtex(tmp / 'pv_needle.png', ['#3F7A5E', '#4F8F68', '#62A374', '#78B684', '#8CC592'], 9, leaf=True)
    cliptex(tmp / 'pv_clip.png')
    M = {n: flatmat('pv_' + n, c, s, night, white=white) for n, (c, s) in PAL.items()}
    if night:
        bpy.data.materials.remove(M['lp'])
        M['lp'] = toon('pv_lp', dict(kind='lamp', color=PAL['lp'][0], shade=PAL['lp'][1], tex=''), '', night)
    M['sakura'] = flatmat('pv_sakura', '#FFFFFF', '#D3BCE0', night, (tmp, 'pv_sakura.png'), white)
    M['leaf'] = flatmat('pv_leaf', '#FFFFFF', '#8FB0B8', night, (tmp, 'pv_leaf.png'), white)
    M['ginkgo'] = flatmat('pv_ginkgo', '#FFFFFF', '#93B3AE', night, (tmp, 'pv_ginkgo.png'), white)
    M['needle'] = flatmat('pv_needle', '#FFFFFF', '#8FB0B8', night, (tmp, 'pv_needle.png'), white)
    M['clip'] = flatmat('pv_clip', '#FFFFFF', '#8FA8B4', night, (tmp, 'pv_clip.png'), white)
    coll = bpy.data.collections.new('standins')
    bpy.context.scene.collection.children.link(coll)
    D = standins(texdir)
    base = {}
    for id, (k, leaf) in D.items():
        names = sorted({f[0] for f in k.hi.F})
        me = bpy.data.meshes.new('pv_' + id)
        V, F, mi, sm, uvs, cn = list(k.hi.V), [], [], [], [], []
        for mat, s, idx, uv, *_ in k.hi.F:
            F.append(idx)
            mi.append(names.index(mat))
            sm.append(s)
            uvs += uv
        nf = len(F)
        if leaf:
            C, mid, tex, sz = leaf
            names.append(tex)
            for c, a, z, q in C:
                n = Vector(c) - Vector(mid)
                n.normalize()
                s = sz * (.85 + .5 * q)
                f = (n + Vector((math.sin(a * 7) * .5, math.cos(a * 5) * .5, .25))).normalized()
                t = f.cross(Vector((0, 0, 1)))
                t = t.normalized() if t.length > .1 else Vector((1, 0, 0))
                b = t.cross(f)
                t, b = t * math.cos(q * 6) + b * math.sin(q * 6), b * math.cos(q * 6) - t * math.sin(q * 6)
                i = len(V)
                V += [tuple(Vector(c) + t * x * s + b * y * s) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
                F.append((i, i + 1, i + 2, i + 3))
                mi.append(len(names) - 1)
                sm.append(True)
                uvs += [(0, 0), (1, 0), (1, 1), (0, 1)]
                for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                    cn.append((n + (t * x + b * y) * .3).normalized())
        me.from_pydata(V, [], F)
        for n in names:
            me.materials.append(M[n])
        me.polygons.foreach_set('material_index', mi)
        me.polygons.foreach_set('use_smooth', sm)
        uv = me.uv_layers.new(name='UVMap')
        uv.data.foreach_set('uv', [c for p in uvs for c in p])
        ca = me.color_attributes.new('Col', 'BYTE_COLOR', 'CORNER')
        ca.data.foreach_set('color_srgb', [1., 0., 0., 1.] * len(me.loops))
        me.update()
        if cn:
            nn = [tuple(l.vector) for l in me.corner_normals]
            st = sum(len(f) for f in F[:nf])
            nn[st:] = [tuple(c) for c in cn]
            me.normals_split_custom_set(nn)
        base[id] = me
    miss = set()
    for p in list(props) + list(extra):
        me = base.get(p['id'])
        if me is None:
            miss.add(p['id'])
            continue
        o = bpy.data.objects.new('pv_' + p['id'], me)
        x, y, z = p['pos']
        o.location = (x, y, z)
        o.rotation_euler = (0, 0, math.radians(180 - p['yaw']))
        s = p.get('scale', 1.)
        o.scale = (s, s, s)
        coll.objects.link(o)
    if miss:
        print('没有替身:', sorted(miss))
    return coll


def clouds(tmp, night=False):
    tmp = Path(tmp)
    r = random.Random(8)
    for i in range(3):
        cloudtex(tmp / ('pv_cloud%d.png' % i), 20 + i)
    ms = []
    for i in range(3):
        m = bpy.data.materials.new('cloud%d' % i)
        m.use_nodes = True
        n = N(m.node_tree)
        im = bpy.data.images.load(str(tmp / ('pv_cloud%d.png' % i)), check_existing=True)
        im.colorspace_settings.name = 'Non-Color'
        im.alpha_mode = 'CHANNEL_PACKED'
        tx = n('ShaderNodeTexImage', image=im)
        c = tx.outputs[0] if not night else n.mix('MULTIPLY', 1., tx.outputs[0], (.32, .36, .6, 1))
        em = n('ShaderNodeEmission', n('ShaderNodeGamma', c, 2.2).outputs[0], 1.)
        mx = n('ShaderNodeMixShader', n.math('MULTIPLY', tx.outputs[1], .94), n('ShaderNodeBsdfTransparent').outputs[0], em.outputs[0])
        n.t.links.new(mx.outputs[0], n('ShaderNodeOutputMaterial').inputs[0])
        m.cycles.emission_sampling = 'NONE'
        ms.append(m)
    coll = bpy.context.scene.collection
    for i in range(16):
        a = TAU * (i + r.random() * .5) / 16
        R = 900
        w = r.uniform(260, 460)
        h = w * .5
        z = r.uniform(70, 260)
        c = Vector((math.cos(a) * R, math.sin(a) * R, z))
        t = Vector((-math.sin(a), math.cos(a), 0))
        me = bpy.data.meshes.new('cloud')
        me.from_pydata([c + t * w / 2, c - t * w / 2, c - t * w / 2 + Vector((0, 0, h)), c + t * w / 2 + Vector((0, 0, h))], [], [(0, 1, 2, 3)])
        uv = me.uv_layers.new()
        uv.data.foreach_set('uv', [0, 0, 1, 0, 1, 1, 0, 1])
        me.materials.append(ms[i % 3])
        o = bpy.data.objects.new('cloud', me)
        o.visible_shadow = o.visible_diffuse = o.visible_glossy = o.visible_transmission = False      # 只给镜头看，别拿云去照亮暗面
        coll.objects.link(o)


def camera(pos, look, lens=24.):
    s = bpy.context.scene
    c = bpy.data.cameras.new('cam')
    c.lens, c.clip_start, c.clip_end = lens, .08, 3000.
    o = bpy.data.objects.new('cam', c)
    o.location = pos
    o.rotation_mode = 'QUATERNION'
    o.rotation_quaternion = (Vector(look) - Vector(pos)).to_track_quat('-Z', 'Y')
    s.collection.objects.link(o)
    s.camera = o
    return o


LAMPS = []                                                   # 夜里的点光：(位置, 半径)


def render(path, w=1280, h=720, samples=9, night=False, white=False, haze=1.):
    """samples 取 1、4、9、16：每像素 n×n 个采样点，各自定亮暗后再平均。"""
    import OpenEXR
    ss = max(1, round(math.sqrt(samples)))
    s = bpy.context.scene
    r, c, vl = s.render, s.cycles, s.view_layers[0]
    r.engine = 'CYCLES'
    c.device, c.samples, c.use_adaptive_sampling, c.use_denoising = 'CPU', 1, False, False
    c.max_bounces = 0
    c.transparent_max_bounces = 48
    c.pixel_filter_type, c.filter_width = 'BOX', .01
    r.use_persistent_data = True
    r.resolution_x, r.resolution_y, r.resolution_percentage = w * ss, h * ss, 100
    r.film_transparent = False
    if 'lit' not in vl.aovs:
        for t, k in (('lit', 'COLOR'), ('shd', 'COLOR'), ('aux', 'COLOR'), ('gls', 'COLOR'), ('gla', 'VALUE')):
            a = vl.aovs.add()
            a.name, a.type = t, k
    vl.use_pass_diffuse_direct = vl.use_pass_z = True
    vl.use_pass_position = vl.use_pass_normal = night or white
    f = r.image_settings
    f.media_type = 'MULTI_LAYER_IMAGE'
    f.file_format, f.color_depth, f.exr_codec = 'OPEN_EXR_MULTILAYER', '32', 'NONE'
    tmp = str(path).rsplit('.', 1)[0] + '_tmp.exr'
    r.filepath = tmp
    bpy.ops.render.render(write_still=True)
    ch = {}
    for q in OpenEXR.File(tmp, separate_channels=True).parts:
        for c_, v in q.channels.items():
            ch['.' + (c_ if c_.count('.') > 1 else '%s.%s' % (q.name(), c_))] = v.pixels
    Path(tmp).unlink()

    def get(tag, cs):
        o = []
        for q in cs:
            k = next(k for k in ch if k.endswith('.%s.%s' % (tag, q)))
            o.append(ch[k])
        return np.stack(o, -1).astype(np.float32)
    lit, shd = get('lit', 'RGB'), get('shd', 'RGB')
    aux = get('aux', 'RGB')
    sun_ = get('Diffuse Direct', 'RGB').max(-1)
    on = np.select([aux[..., 1] == 4, aux[..., 1] == 2], [aux[..., 0] > .12, sun_ > .03], sun_ > .16)     # 树冠只看外扩法线
    out = np.where(on[..., None], lit, shd)
    if night and LAMPS:
        P, Nn = get('Position', 'XYZ'), get('Normal', 'XYZ')
        E = np.zeros(sun_.shape, np.float32)
        ok = (aux[..., 1] > .5) & (aux[..., 1] != 3)
        cam = np.array(s.camera.location)
        for p, rng in LAMPS:
            d = np.array(p, np.float32) - P
            q = (d * d).sum(-1)
            m = ok & (q < rng * rng)
            if not m.any():
                continue
            L = np.sqrt(q[m])
            nl = np.clip((d[m] * Nn[m]).sum(-1) / np.maximum(L, 1e-4) * .8 + .2, 0, 1)
            E[m] += nl * (1 - L / rng) ** 1.3 * 2.7
        st = np.ceil(np.clip(E, 0, 1) * 4 - .15) / 4
        warm = lit / np.array(NIGHT, np.float32) * np.array((1., .85, .64), np.float32)
        warm = np.where(on[..., None], warm, shd / .66 / np.array(NIGHT, np.float32) * np.array((1., .85, .64), np.float32))
        out = out + (np.minimum(warm, 1) - out) * (np.clip(st, 0, 1) * .78)[..., None]
    if white:                                                 # 白模按法线和深度的断口勾线，结构看得清
        z, Nn = np.minimum(get('Depth', 'Z')[..., 0], 1e4), get('Normal', 'XYZ')
        e = np.zeros(z.shape, bool)
        for ax in (0, 1):
            a, b = np.roll(z, 1, ax), np.roll(z, -1, ax)
            e |= np.abs(a + b - 2 * z) > z * .012 + .02
            e |= (Nn * np.roll(Nn, 1, ax)).sum(-1) < .78
        for _ in range(max(0, ss - 2)):
            e |= np.roll(e, 1, 0) | np.roll(e, 1, 1)
        out = out * np.where(e & (aux[..., 2] > .5), .52, 1.)[..., None]
    if not white:
        z = get('Depth', 'Z')[..., 0]
        hz = (np.clip((z - 45.) / 520., 0, 1) ** .8 * .72 * haze)[..., None]
        hz = np.where(aux[..., 1:2] == 3, hz * .3, np.where(aux[..., 1:2] == 5, hz * .34, hz))              # 海面少蒙雾，远处仍是蓝的
        out = out + (np.array(lin(HAZE if not night else '#2E3866')[:3], np.float32) - out) * hz
    bg = get('Combined', 'RGB')
    out = np.where(aux[..., 2:3] > .5, out, np.clip(bg, 0, 1) ** (1 / 2.2))
    g = np.clip(get('gla', next(k for k in ch if '.gla.' in k)[-1]), 0, 1)
    out = out * (1 - g) + get('gls', 'RGB')
    out = np.clip(out, 0, 1)
    H, W = out.shape[:2]
    out = out.reshape(H // ss, ss, W // ss, ss, 3).mean((1, 3))
    Image.fromarray((out * 255 + .5).astype(np.uint8)).save(path, quality=92)


def sheet(paths, out, cols=3, w=640, labels=None):
    ims = []
    for i, p in enumerate(paths):
        im = Image.open(p).convert('RGB')
        im = im.resize((w, round(im.height * w / im.width)), Image.LANCZOS)
        if labels:
            ImageDraw.Draw(im).text((8, 6), str(labels[i]), fill=(255, 60, 60))
        ims.append(im)
    rows = [ims[i:i + cols] for i in range(0, len(ims), cols)]
    H = sum(max(i.height for i in r) for r in rows)
    o = Image.new('RGB', (w * cols, H), (255, 255, 255))
    y = 0
    for r in rows:
        for j, i in enumerate(r):
            o.paste(i, (j * w, y))
        y += max(i.height for i in r)
    o.save(out, quality=90)
